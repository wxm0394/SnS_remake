#!/usr/bin/env python3
"""
Migrate castle_37 (达州 / Dazhou) from "108 heroes warband v0.984" into
SnS_remake castle_15 (切尔贝克堡 / Cherbek Castle).

Deploys 3 sub-scenes:
  castle_15_exterior  <- scn_castle_37_exterior  (1197 objs, 411 props, 19 EP, 2 passages)
  castle_15_interior  <- scn_castle_37_interior  (94 objs, 73 props, 20 EP, 1 passage)
  castle_15_prison    <- scn_castle_37_prison    (26 objs, 8 props, 17 EP, 1 passage)

SOP compliance (warband-scene-migration-sop):
  - Cross-mod ot==2 scene items are DROPPED (red-line #3).
  - All otype==0 props are remapped by NAME into module_system/ID_scene_props.py.
  - All EP (ot==1) and Passage (ot==5) data preserved byte-for-byte from source.
  - Original .sco files archived to SceneObj_Archive/ before overwrite (red-line #6).
  - module_scenes.py terrain_code / min_pos / max_pos / water_level synced from source.
  - Interior/prison passages already use v2=8 (castle_inspect) — correct for castle.
  - Exterior passages use v2=2 (town_castle) and v2=7 (town_dungeon) — correct.

Source mesh ST_shinei is already packaged in SnS_remake as h108_xiazhou_geo.brf
(registered in module.ini lines 530-531).
"""

import os
import re
import shutil
import struct
import sys
from pathlib import Path

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, MS_ORIG_DIR, LAB_DIR, GAME_DIR

LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
SRC_SCO_DIR = Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/108 heroes warband v0.984/SceneObj")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
SCENES_PY_PATH = os.path.join(LAB_DIR, "module_system", "module_scenes.py")

# ---------------------------------------------------------------------------
# ID map loader (format: spr_name = 123)
# ---------------------------------------------------------------------------
def load_id_map(path):
    exact = {}
    lower = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                name, idx = m.group(1), int(m.group(2))
                exact[name] = idx
                lower[name.lower()] = (name, idx)
    return exact, lower


# ---------------------------------------------------------------------------
# SCO binary parse / write (5-tuple: magic, ver, nobj, objs, tail)
# ---------------------------------------------------------------------------
def parse_sco(path):
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    m = struct.unpack_from("<i", data, pos)[0]
    pos += 4
    if m == -717:
        ver, nobj = struct.unpack_from("<ii", data, pos)
        pos += 8
    else:
        ver, nobj = 0, m
    objs = []
    for _ in range(nobj):
        ot, sid = struct.unpack_from("<ii", data, pos)
        pos += 8
        extra_and_mat = data[pos : pos + 52]
        pos += 52
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        sname = data[pos : pos + slen].decode("latin1", "replace")
        pos += slen
        var1 = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        var2 = 0
        scale = None
        if ver > 1:
            var2 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        if ver > 2:
            scale = data[pos : pos + 12]
            pos += 12
        objs.append([ot, sid, extra_and_mat, sname, var1, var2, scale])
    return m, ver, nobj, objs, data[pos:]


def write_sco(path, magic, ver, objs, tail):
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, extra_and_mat, sname, var1, var2, scale in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(extra_and_mat)
        sb = sname.encode("latin1")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", var1))
        if ver > 1:
            out.extend(struct.pack("<i", var2))
        if ver > 2:
            out.extend(scale if scale is not None else struct.pack("<fff", 1.0, 1.0, 1.0))
    out.extend(tail)
    with open(path, "wb") as f:
        f.write(out)


# ---------------------------------------------------------------------------
# Prop remap: source sname -> Lab ID_scene_props.py index
# ---------------------------------------------------------------------------
def remap_props(objs, lab_props_lower, scn_id=""):
    """Remap otype=0 props by name lookup. Returns (remapped_count, errors_list)."""
    remapped = 0
    errors = []
    for obj in objs:
        ot, sid, extra_and_mat, sname, var1, var2, scale = obj
        if ot != 0:
            continue
        # sname already has spr_ prefix from source SCO
        cand = sname.lower()
        if not cand.startswith("spr_"):
            cand = "spr_" + cand
        hit = lab_props_lower.get(cand)
        if not hit:
            errors.append(f"PROP_NOT_FOUND {scn_id}: sname={sname!r}")
            continue
        obj[1] = hit[1]          # remap sid to Lab index
        obj[3] = hit[0]          # update sname to Lab canonical form
        remapped += 1
    return remapped, errors


# ---------------------------------------------------------------------------
# Backup original .sco to SceneObj_Archive/ (only if backup doesn't exist)
# ---------------------------------------------------------------------------
def backup_original_sco(dst_id):
    archive_dir = Path(LAB_DIR) / "SceneObj_Archive" / "castle_37_to_15_migration"
    archive_dir.mkdir(parents=True, exist_ok=True)
    src_path = Path(LAB_SCO_DIR) / f"scn_{dst_id}.sco"
    bak_path = archive_dir / f"scn_{dst_id}.sco"
    if src_path.is_file() and not bak_path.is_file():
        shutil.copy2(str(src_path), str(bak_path))
        print(f"[BACKUP] {src_path.name} -> {bak_path}")
    elif not src_path.is_file():
        print(f"[BACKUP] {src_path.name} does not exist (fresh deploy)")
    else:
        print(f"[BACKUP] {bak_path.name} already exists (skip)")


# ---------------------------------------------------------------------------
# Sync module_scenes.py: update castle_15 terrain codes from source castle_37
# ---------------------------------------------------------------------------
# Source castle_37 scene definitions (from scenes.txt):
#   exterior: flags=256(sf_generate), mesh=none, body=none,
#             min=(0,0), max=(100,100), water=-100,
#             terrain=0x0000000030044e900003dd02000077b20000400100005697,
#             outer_terrain=outer_terrain_plain
#   interior: flags=1(sf_indoors), mesh=ST_shinei, body=bo_ST_shinei,
#             min=(-100,-100), max=(100,100), water=-100, terrain=0
#   prison:   flags=1(sf_indoors), mesh=interior_prison_l, body=bo_interior_prison_l,
#             min=(-100,-100), max=(100,100), water=-100, terrain=0

SOURCE_EXTERIOR_TERRAIN = "0x0000000030044e900003dd02000077b20000400100005697"
SOURCE_EXTERIOR_OUTER = "outer_terrain_plain"
SOURCE_INTERIOR_MESH = "ST_shinei"
SOURCE_INTERIOR_BODY = "bo_ST_shinei"
SOURCE_PRISON_MESH = "interior_prison_l"
SOURCE_PRISON_BODY = "bo_interior_prison_l"


def sync_module_scenes():
    """Update castle_15 entries in module_scenes.py to match source castle_37."""
    with open(SCENES_PY_PATH, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    original = content

    # --- castle_15_exterior: update terrain_code and outer_terrain ---
    # Current: ("castle_15_exterior",sf_generate,"none", "none", (0,0),(100,100),-100,"0x00000a0650001e9a00a505418000581f000028c800000143",[],[],"outer_terrain_desert"),
    # Target:  ("castle_15_exterior",sf_generate,"none", "none", (0,0),(100,100),-100,"0x0000000030044e900003dd02000077b20000400100005697",[],[],"outer_terrain_plain"),
    content = re.sub(
        r'("castle_15_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*")[^"]+("\))',
        lambda m: m.group(1) + SOURCE_EXTERIOR_TERRAIN + m.group(2) + SOURCE_EXTERIOR_OUTER + m.group(3),
        content,
    )

    # --- castle_15_interior: update mesh and body ---
    # Current: ("castle_15_interior",sf_indoors,"arabian_interior_keep_b", "bo_arabian_interior_keep_b", (-100,-100),(100,100),-100,"0",["exit"],["castle_15_seneschal"]),
    # Target:  ("castle_15_interior",sf_indoors,"ST_shinei", "bo_ST_shinei", (-100,-100),(100,100),-100,"0",["exit"],["castle_15_seneschal"]),
    content = re.sub(
        r'("castle_15_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\["castle_15_seneschal"\]\))',
        lambda m: m.group(1) + SOURCE_INTERIOR_MESH + m.group(2) + SOURCE_INTERIOR_BODY + m.group(3),
        content,
    )

    # --- castle_15_prison: update mesh and body ---
    # Current: ("castle_15_prison",sf_indoors,"interior_prison_n", "bo_interior_prison_n", (-100,-100),(100,100),-100,"0",["exit"],[]),
    # Target:  ("castle_15_prison",sf_indoors,"interior_prison_l", "bo_interior_prison_l", (-100,-100),(100,100),-100,"0",["exit"],[]),
    content = re.sub(
        r'("castle_15_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        lambda m: m.group(1) + SOURCE_PRISON_MESH + m.group(2) + SOURCE_PRISON_BODY + m.group(3),
        content,
    )

    if content != original:
        with open(SCENES_PY_PATH, "w", encoding="utf-8", errors="replace") as f:
            f.write(content)
        print("[SYNC] module_scenes.py castle_15 entries updated to match source castle_37")
    else:
        print("[SYNC] module_scenes.py castle_15 already matches source (no changes)")


# ---------------------------------------------------------------------------
# Main deployment
# ---------------------------------------------------------------------------
SCO_DEPLOY_MAP = {
    "castle_15_exterior": "castle_37_exterior",
    "castle_15_interior": "castle_37_interior",
    "castle_15_prison": "castle_37_prison",
}


def main():
    # 0. Load Lab ID maps
    lab_props_exact, lab_props_lower = load_id_map(ID_PROPS_PATH)
    print(f"[INIT] Loaded {len(lab_props_lower)} scene prop IDs from ID_scene_props.py")

    # 1. Backup existing destination .sco files
    print("\n=== STEP 1: Backup originals ===")
    for dst_id in SCO_DEPLOY_MAP:
        backup_original_sco(dst_id)

    # 2. Deploy each sub-scene
    print("\n=== STEP 2: Deploy & remap ===")
    total_props = 0
    total_dropped_items = 0
    all_errors = []

    for dst_id, src_id in SCO_DEPLOY_MAP.items():
        src_path = SRC_SCO_DIR / f"scn_{src_id}.sco"
        dst_path = Path(LAB_SCO_DIR) / f"scn_{dst_id}.sco"

        if not src_path.is_file():
            print(f"[ERROR] Missing source .sco: {src_path}")
            all_errors.append(f"MISSING_SOURCE: {src_path}")
            continue

        magic, ver, nobj, objs, tail = parse_sco(str(src_path))
        print(f"\n[{dst_id}] Source: {src_path.name} ver={ver} objs={nobj}")

        # --- Drop ot==2 items (cross-mod scene items, red-line #3) ---
        before = len(objs)
        objs[:] = [o for o in objs if o[0] != 2]
        dropped = before - len(objs)
        total_dropped_items += dropped
        if dropped:
            print(f"  [DROP] Removed {dropped} ot==2 cross-mod scene items")

        # --- Remap props (otype=0) ---
        props_remapped, errors = remap_props(objs, lab_props_lower, dst_id)
        total_props += props_remapped
        all_errors.extend(errors)
        print(f"  [REMAP] {props_remapped} props remapped to Lab IDs")

        # --- Ensure EP 0 exists ---
        has_ep0 = any(o[0] == 1 and o[4] == 0 for o in objs)
        if not has_ep0:
            eps = [o for o in objs if o[0] == 1]
            if eps:
                ep_tpl = eps[0]
                objs.append([1, 0, ep_tpl[2], ep_tpl[3], 0, ep_tpl[5], ep_tpl[6]])
                print(f"  [EP0] Injected EP 0 from template")
            else:
                objs.append([1, 0, struct.pack("<I12f", 0, 1,0,0, 0,1,0, 0,0,1, 0,0,0), "entry", 0, 0, struct.pack("<fff", 1.0, 1.0, 1.0)])
                print(f"  [EP0] Injected minimal EP 0 at origin")

        # --- Write destination .sco ---
        write_sco(str(dst_path), magic, ver, objs, tail)
        print(f"  [WRITE] {dst_path.name} ({len(objs)} objects)")

    # 3. Sync module_scenes.py
    print("\n=== STEP 3: Sync module_scenes.py ===")
    sync_module_scenes()

    # 4. Summary
    print(f"\n=== SUMMARY ===")
    print(f"  Sub-scenes deployed: {len(SCO_DEPLOY_MAP)}")
    print(f"  Props remapped: {total_props}")
    print(f"  Cross-mod items dropped: {total_dropped_items}")
    if all_errors:
        print(f"  ERRORS ({len(all_errors)}):")
        for e in all_errors:
            print(f"    - {e}")
        sys.exit(1)
    else:
        print(f"  Errors: 0")
        print(f"\n[NEXT] Run: bash build.sh")
        print(f"[NEXT] Run: python3 /home/wxm/.gemini/config/skills/warband-scene-migration-sop/scripts/sco_inspect.py audit-stronghold SceneObj castle_15")


if __name__ == "__main__":
    main()
