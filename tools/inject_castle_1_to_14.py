#!/usr/bin/env python3
"""
Migrate castle_1 (Culmarr Castle / 库尔玛堡 - currently Maizhou scene) into
SnS_remake castle_14 (Maras Castle / 马拉斯堡).

Deploys 3 sub-scenes within SnS_remake:
  castle_14_exterior <- scn_castle_1_exterior
  castle_14_interior <- scn_castle_1_interior
  castle_14_prison   <- scn_castle_1_prison

SOP compliance (warband-scene-migration-sop):
  - Same-mod migration: prop IDs and object formats are identical.
  - All EP (ot==1) and Passage (ot==5) data preserved byte-for-byte from source.
  - Original .sco files archived to SceneObj_Archive/ before overwrite (red-line #6).
  - module_scenes.py metadata synced from castle_1 (terrain_code, outer_terrain, interior meshes).
"""

import os
import re
import shutil
import struct
import sys
from pathlib import Path

from _path_config import LAB_DIR

LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
SCENES_PY_PATH = os.path.join(LAB_DIR, "module_system", "module_scenes.py")

ARCHIVE_TAG = "castle_1_culmarr_to_castle_14_maras"


def backup_original_sco(dst_id):
    """Backup original .sco to SceneObj_Archive/ (only if backup doesn't exist)."""
    archive_dir = Path(LAB_DIR) / "SceneObj_Archive" / ARCHIVE_TAG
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
# Sync module_scenes.py: update castle_14 metadata from castle_1
# ---------------------------------------------------------------------------
SOURCE_EXTERIOR_TERRAIN = "0x00000002b007b232000715c50000084c00001b5b00006580"
SOURCE_EXTERIOR_OUTER = "outer_terrain_plain"
SOURCE_INTERIOR_MESH = "ST_shinei"
SOURCE_INTERIOR_BODY = "bo_ST_shinei"
SOURCE_PRISON_MESH = "interior_prison_f"
SOURCE_PRISON_BODY = "bo_interior_prison_f"


def sync_module_scenes():
    """Update castle_14 entries in module_scenes.py to match source castle_1."""
    with open(SCENES_PY_PATH, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    original = content

    # --- castle_14_exterior: update terrain_code and outer_terrain ---
    content = re.sub(
        r'("castle_14_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*")[^"]+("\))',
        lambda m: m.group(1) + SOURCE_EXTERIOR_TERRAIN + m.group(2) + SOURCE_EXTERIOR_OUTER + m.group(3),
        content,
    )

    # --- castle_14_interior: update mesh and body, terrain_code -> "0" ---
    content = re.sub(
        r'("castle_14_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\["exit"\]\s*,\s*\["castle_14_seneschal"\]\))',
        lambda m: m.group(1) + SOURCE_INTERIOR_MESH + m.group(2) + SOURCE_INTERIOR_BODY + m.group(3) + "0" + m.group(4),
        content,
    )

    # --- castle_14_prison: update mesh and body ---
    content = re.sub(
        r'("castle_14_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        lambda m: m.group(1) + SOURCE_PRISON_MESH + m.group(2) + SOURCE_PRISON_BODY + m.group(3),
        content,
    )

    if content != original:
        with open(SCENES_PY_PATH, "w", encoding="utf-8", errors="replace") as f:
            f.write(content)
        print("[SYNC] module_scenes.py castle_14 entries updated to match castle_1")
    else:
        print("[SYNC] module_scenes.py castle_14 already matches castle_1 (no changes)")


# ---------------------------------------------------------------------------
# Main deployment
# ---------------------------------------------------------------------------
SCO_DEPLOY_MAP = {
    "castle_14_exterior": "castle_1_exterior",
    "castle_14_interior": "castle_1_interior",
    "castle_14_prison": "castle_1_prison",
}


def main():
    # 1. Backup existing destination .sco files
    print("\n=== STEP 1: Backup originals ===")
    for dst_id in SCO_DEPLOY_MAP:
        backup_original_sco(dst_id)

    # 2. Deploy each sub-scene (direct copy as both are within SnS_remake)
    print("\n=== STEP 2: Deploy .sco files ===")
    for dst_id, src_id in SCO_DEPLOY_MAP.items():
        src_path = Path(LAB_SCO_DIR) / f"scn_{src_id}.sco"
        dst_path = Path(LAB_SCO_DIR) / f"scn_{dst_id}.sco"

        if not src_path.is_file():
            print(f"[ERROR] Missing source .sco: {src_path}")
            sys.exit(1)

        shutil.copy2(str(src_path), str(dst_path))
        print(f"  [DEPLOY] {src_path.name} -> {dst_path.name}")

    # 3. Sync module_scenes.py
    print("\n=== STEP 3: Sync module_scenes.py ===")
    sync_module_scenes()

    print(f"\n=== SUMMARY ===")
    print(f"  Sub-scenes deployed: {len(SCO_DEPLOY_MAP)}")
    print(f"  Errors: 0")


if __name__ == "__main__":
    main()
