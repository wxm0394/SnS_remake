#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sync module_system/module_scenes.py metadata (flags, mesh, body, min_pos, max_pos,
water_level, terrain_code, outer_terrain) for all 33 Overhaul settlements directly
from donor scenes.txt files while STRICTLY PRESERVING passages and chest_troops
(bonus_chest_1, bonus_chest_2, castle_N_seneschal, town_N_seneschal).
"""
import argparse
import os
import pathlib
import re
import sys

from _path_config import GAME_DIR, LAB_DIR
from inject_33_stronghold_overhaul import OVERHAUL_33_SPECS

MODS_DIR = pathlib.Path(GAME_DIR) / "Modules"
SCENES_PY = pathlib.Path(LAB_DIR) / "module_system" / "module_scenes.py"

MOD_SCENES_TXT = {
    "bnw": MODS_DIR / "Brave New World" / "scenes.txt",
    "cwr": MODS_DIR / "Civil War in Russia v0.26 by Newoh" / "scenes.txt",
    "srml": MODS_DIR / "SRML 0.76 RTS NC1.7" / "scenes.txt",
    "sayazn": MODS_DIR / "Sayazn" / "scenes.txt",
    "acw": MODS_DIR / "The American Civil War Mod Revived" / "scenes.txt",
    "nwe": MODS_DIR / "Napoleonic Wars Extended" / "scenes.txt",
    "bw": MODS_DIR / "Barbed Wire" / "scenes.txt",
    "wsc": MODS_DIR / "WSC_mistletoe" / "scenes.txt",
    "wov": MODS_DIR / "World of Vasnar" / "scenes.txt",
    "108": MODS_DIR / "108 heroes warband v0.984" / "scenes.txt",
}

OUTER_TERRAIN_MAP = {
    "outer_terrain_beach_b": "outer_terrain_beach",
    "outer_terrain_empty": "outer_terrain_plain",
    "outer_terrain_tirith_1": "outer_terrain_plain",
    "outer_terrain_plainB": "outer_terrain_plain",
    "outer_terrain_plain_3": "outer_terrain_plain",
    "0": "0",
}

# Verified archive town_6 (old Praven) terrain codes from git commit b3396305
ARCHIVE_META = {
    "scn_town_6_center.sco": {
        "flags": "sf_generate", "mesh": "none", "body": "none",
        "min_pos": (0, 0), "max_pos": (100, 100), "water": -100,
        "terrain": "0x00000002300491830004a529000036230000312a00003653",
        "outer": "outer_terrain_plain",
    },
    "scn_town_6_walls.sco": {
        "flags": "sf_generate", "mesh": "none", "body": "none",
        "min_pos": (0, 0), "max_pos": (100, 100), "water": -100,
        "terrain": "0x00000002300015e300063d8800002757000055df00001b08",
        "outer": "outer_terrain_plain",
    },
}


def parse_donor_scenes_txt(path: pathlib.Path):
    out = {}
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    i = 0
    while i < len(lines):
        l = lines[i].strip()
        if l.startswith("scn_"):
            parts = l.split()
            if len(parts) >= 11:
                scn_id = parts[0]
                flags_int = int(parts[2])
                mesh = parts[3]
                body = parts[4]
                min_x, min_y = float(parts[5]), float(parts[6])
                max_x, max_y = float(parts[7]), float(parts[8])
                water = float(parts[9])
                terrain = parts[10]
                outer = ""
                if i + 3 < len(lines):
                    outer = lines[i + 3].strip()
                flags_str = "sf_indoors" if flags_int == 1 else ("sf_generate" if flags_int == 256 else str(flags_int))
                outer = OUTER_TERRAIN_MAP.get(outer, outer)
                out[scn_id] = {
                    "flags": flags_str,
                    "mesh": mesh,
                    "body": body,
                    "min_pos": (int(min_x) if min_x.is_integer() else min_x, int(min_y) if min_y.is_integer() else min_y),
                    "max_pos": (int(max_x) if max_x.is_integer() else max_x, int(max_y) if max_y.is_integer() else max_y),
                    "water": int(water) if water.is_integer() else water,
                    "terrain": terrain,
                    "outer": outer,
                }
        i += 1
    return out


def sco_to_scn_id(src_fn: str) -> str:
    s = src_fn
    if s.startswith("Prefix_"):
        s = s[len("Prefix_"):]
    if s.endswith(".sco"):
        s = s[:-4]
    return s


def update_scene_tuple_in_text(text: str, dst_id: str, meta: dict) -> str:
    """Locate tuple starting with ("dst_id", ...) and replace metadata while preserving passages & chest_troops."""
    pat = re.compile(rf'(\(\s*["\']{re.escape(dst_id)}["\']\s*,)')
    m = pat.search(text)
    if not m:
        raise RuntimeError(f"Scene {dst_id!r} not found in module_scenes.py!")
    start = m.start()
    # Find matching closing paren of this scene tuple
    depth = 0
    in_str = None
    end = -1
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_str:
            if ch == in_str and text[idx - 1] != "\\":
                in_str = None
            continue
        if ch in ('"', "'"):
            in_str = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                end = idx + 1
                break
    if end == -1:
        raise RuntimeError(f"Unmatched paren for scene {dst_id!r}")

    orig_tuple = text[start:end]
    # Extract the two list literals [...] (passages and chest_troops) from orig_tuple
    lists = re.findall(r"\[[^\]]*\]", orig_tuple)
    passages_str = lists[0] if len(lists) >= 1 else "[]"
    chests_str = lists[1] if len(lists) >= 2 else "[]"

    # Build clean replacement tuple
    outer_part = ""
    if meta["outer"] and meta["outer"] not in ("0", "none"):
        outer_part = f', "{meta["outer"]}"'
    new_tuple = (
        f'("{dst_id}", {meta["flags"]}, "{meta["mesh"]}", "{meta["body"]}", '
        f'{meta["min_pos"]}, {meta["max_pos"]}, {meta["water"]}, "{meta["terrain"]}", '
        f'{passages_str}, {chests_str}{outer_part})'
    )
    return text[:start] + new_tuple + text[end:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", type=str, default="")
    args = parser.parse_args()

    cache = {}
    for tag, p in MOD_SCENES_TXT.items():
        cache[tag] = parse_donor_scenes_txt(p)

    targets = [t.strip() for t in args.only.split(",") if t.strip()] if args.only else list(OVERHAUL_33_SPECS.keys())
    text = SCENES_PY.read_text(encoding="utf-8")
    updated = 0
    for pid in targets:
        for dst_id, mod_tag, src_fn, role in OVERHAUL_33_SPECS[pid]:
            if mod_tag == "archive":
                meta = ARCHIVE_META[src_fn]
            else:
                scn_id = sco_to_scn_id(src_fn)
                meta = cache[mod_tag].get(scn_id)
                if meta is None:
                    raise RuntimeError(f"Donor scene {scn_id} not found in {mod_tag}/scenes.txt")
            text = update_scene_tuple_in_text(text, dst_id, meta)
            updated += 1

    SCENES_PY.write_text(text, encoding="utf-8")
    print(f"[SyncScenes] Updated {updated} scene entries across {len(targets)} settlements in module_scenes.py.")


if __name__ == "__main__":
    main()
