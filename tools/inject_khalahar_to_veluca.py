#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Khalahar (Sayazn town_6) -> Veluca (SnS town_3) Scene Migration Injector
=========================================================================
Idempotent cross-mod .sco migration following the warband-scene-migration-sop:

  Source : Sayazn（美化脸）/SceneObj/scn_town_6_*.sco  (Khalahar, ver=4)
  Target : SnS_remake/SceneObj/scn_town_3_*.sco       (Veluca)

Rules enforced (SOP red lines):
  - No direct .sco editing without this injector; no cross-mod `cp *.sco`.
  - Drop `ot==2` items (Sayazn item IDs are meaningless in SnS_remake).
  - Remap `ot==0` props by NAME via SnS_remake's compiled ID_scene_props.py.
  - Preserve EP (ot==1), Passage (ot==5), and the tail (AI mesh + ground paint).
  - Archive the original target .sco before overwriting (SceneObj_Archive/).
  - Idempotent: re-running yields the same result (source is never mutated).

Scene mapping (Sayazn town_6 -> SnS town_3):
  center, castle, tavern, store, arena, prison, walls, alley
  (town_6_room is skipped: SnS town_3 has no `room` sub-scene.)

Runs at the VERY END of build.sh (registered in SCENE_INJECTOR_PIPELINE AFTER
inject_continent_scenes.py) so it always wins cleanly over the BNW Vienna
town_3 overwrite.
"""

import os
import shutil
import sys

from _path_config import LAB_DIR, GAME_DIR
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")

# Sayazn module basename (compiled mod, no module_system/).
SAYAZN_MOD = "Sayazn（美化脸）"
SAYAZN_SCO_DIR = os.path.join(GAME_DIR, "Modules", SAYAZN_MOD, "SceneObj")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_wsc_stronghold_props import load_id_map, parse_sco, write_sco

# (dst_scn, src_scn) pairs. town_6_room intentionally omitted.
SCO_PAIRS = [
    ("town_3_center", "town_6_center"),
    ("town_3_castle", "town_6_castle"),
    ("town_3_tavern", "town_6_tavern"),
    ("town_3_store", "town_6_store"),
    ("town_3_arena", "town_6_arena"),
    ("town_3_prison", "town_6_prison"),
    ("town_3_walls", "town_6_walls"),
    ("town_3_alley", "town_6_alley"),
]


def archive_original(dst_path):
    """Archive the current target .sco before overwriting (SOP red line)."""
    if not os.path.isfile(dst_path):
        return False
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    base = os.path.basename(dst_path)
    arch = os.path.join(ARCHIVE_DIR, base)
    if not os.path.isfile(arch):
        shutil.copy2(dst_path, arch)
        print(f"  [Archive] {base} -> SceneObj_Archive/{base}")
        return True
    return False


def deploy_one(dst_scn, src_scn, props_lower):
    src = os.path.join(SAYAZN_SCO_DIR, f"scn_{src_scn}.sco")
    dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
    if not os.path.isfile(src):
        print(f"  [SKIP] {src_scn}: source .sco not present at {src}; keeping existing {dst_scn} intact.")
        return 0, 0, 0

    magic, ver, _, objs, tail = parse_sco(src)
    archive_original(dst)

    out_objs = []
    props_remapped = 0
    items_dropped = 0
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 0:
            # Remap prop by name. Sayazn stores names without the spr_ prefix in ver=4.
            norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
            if not norm.lower().startswith("spr_"):
                norm = "spr_" + norm
            hit = props_lower.get(norm.lower())
            if not hit:
                raise KeyError(
                    f"[Khalahar->Veluca] {src_scn}: prop {norm!r} missing from ID_scene_props.py. "
                    f"Register it in module_scene_props.py first."
                )
            obj[1] = hit[1]
            obj[3] = hit[0] if ver > 3 else (hit[0][4:] if hit[0].startswith("spr_") else hit[0])
            props_remapped += 1
            out_objs.append(obj)
        elif ot == 2:
            # SOP red line: drop all ot==2 items (Sayazn item IDs are meaningless here).
            items_dropped += 1
            continue
        else:
            # Preserve EP (ot==1), Passage (ot==5), ground paint (ot==4), etc.
            out_objs.append(obj)

    write_sco(dst, magic, ver, out_objs, tail)
    return 1, props_remapped, items_dropped


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print(f"[SKIP] inject_khalahar_to_veluca.py: {LAB_SCO_DIR} not present; skipping.")
        return
    if not os.path.isdir(SAYAZN_SCO_DIR):
        print(f"[SKIP] inject_khalahar_to_veluca.py: donor {SAYAZN_SCO_DIR} not present; keeping existing town_3 intact.")
        return

    _, props_lower = load_id_map(ID_PROPS_PATH)

    total = 0
    total_props = 0
    total_items = 0
    for dst_scn, src_scn in SCO_PAIRS:
        done, props, items = deploy_one(dst_scn, src_scn, props_lower)
        total += done
        total_props += props
        total_items += items

    print(
        f"[Khalahar->Veluca] deployed {total} .sco files "
        f"({total_props} props remapped, {total_items} items dropped)."
    )


if __name__ == "__main__":
    main()
