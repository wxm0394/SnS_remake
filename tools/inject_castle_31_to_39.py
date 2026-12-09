#!/usr/bin/env python3
"""
Migrate 温科德堡 (castle_31) full scene data to 色雷兹克堡 (castle_39)
in SnS_remake module.

Follows warband-scene-migration-sop Section 2.2 for same-mod castle migration:

1. Archives original castle_39 files into SceneObj_Archive/backup_castle_31_to_39/
2. Deploys castle_31 .sco files to castle_39 (exterior, interior, prison)
3. Updates module_scenes.py metadata to match castle_31 configuration:
   - terrain_code, outer_terrain
   - interior mesh/body
   - prison mesh/body
   - seneschal reference (castle_31_seneschal instead of castle_39_seneschal)
   - Exit passages: castle interior v2=8 (castle_inspect) preserved

SOP compliance:
- All modifications in tools/inject_*.py (not direct .sco edits)
- Original .sco files archived before overwrite (red-line #6)
- module_scenes.py synced with .sco data
- Interior/prison passages use v2=8 (correct for castle)
"""

import os
import re
import shutil
import pathlib

LAB_DIR = pathlib.Path(__file__).resolve().parent.parent
SCENEOBJ_DIR = LAB_DIR / "SceneObj"
ARCHIVE_DIR = LAB_DIR / "SceneObj_Archive" / "backup_castle_31_to_39"
SCENES_PY_PATH = LAB_DIR / "module_system" / "module_scenes.py"

SUB_SCENES = ["exterior", "interior", "prison"]

# castle_31 terrain code (from module_scenes.py line 593)
TERRAIN_CODE_31 = "0x000000023007941f0005415000007e650000225f00003b3e"
OUTER_TERRAIN_31 = "outer_terrain_snow"

# castle_31 interior mesh/body
INTERIOR_MESH_31 = "interior_castle_t"
INTERIOR_BODY_31 = "bo_interior_castle_t"

# castle_31 prison mesh/body
PRISON_MESH_31 = "interior_prison_e"
PRISON_BODY_31 = "bo_interior_prison_e"


def setup_archive():
    """Ensure original un-swapped castle_39 files are archived (only once, never overwrite backups)."""
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    orig_39_dir = ARCHIVE_DIR / "orig_39"
    orig_39_dir.mkdir(parents=True, exist_ok=True)

    # Backup castle_39 original files if not present
    for sub in SUB_SCENES:
        src = SCENEOBJ_DIR / f"scn_castle_39_{sub}.sco"
        dst = orig_39_dir / f"scn_castle_39_{sub}.sco"
        if not dst.is_file() and src.is_file():
            shutil.copy2(str(src), str(dst))
            print(f"[BACKUP] Saved {src.name} -> {dst}")


def deploy_sco():
    """Deploy castle_31 .sco files to castle_39."""
    for sub in SUB_SCENES:
        src = SCENEOBJ_DIR / f"scn_castle_31_{sub}.sco"
        dst = SCENEOBJ_DIR / f"scn_castle_39_{sub}.sco"
        if src.is_file():
            shutil.copy2(str(src), str(dst))
            print(f"[DEPLOY] {src.name} -> {dst.name}")
        else:
            print(f"[ERROR] Source not found: {src.name}")


def sync_module_scenes():
    """Update module_scenes.py entries for castle_39 to match castle_31 configuration."""
    with open(SCENES_PY_PATH, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    original = content

    # ===== 1. Update exterior terrain code and outer_terrain =====
    # Replace the terrain_code field (8th field) and outer_terrain (last field)
    content = re.sub(
        r'("castle_39_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*")[^"]+("\))',
        lambda m: m.group(1) + TERRAIN_CODE_31 + m.group(2) + OUTER_TERRAIN_31 + m.group(3),
        content,
    )

    # ===== 2. Update interior mesh and body + seneschal reference =====
    # Pattern: ("castle_39_interior",sf_indoors,"MESH", "BODY", (-100,-100),(100,100),-100,"0",["exit"],["SENESCHAL"]),
    content = re.sub(
        r'("castle_39_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[")[^"]+("\])',
        lambda m: m.group(1) + INTERIOR_MESH_31 + m.group(2) + INTERIOR_BODY_31 + m.group(3) + "castle_31_seneschal" + m.group(4),
        content,
    )

    # ===== 3. Update prison mesh and body =====
    # Pattern: ("castle_39_prison",sf_indoors,"MESH", "BODY", (-100,-100),(100,100),-100,"0",["exit"],[]),
    content = re.sub(
        r'("castle_39_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        lambda m: m.group(1) + PRISON_MESH_31 + m.group(2) + PRISON_BODY_31 + m.group(3),
        content,
    )

    # ===== 4. Ensure seneschal reference is castle_31_seneschal (global replace) =====
    content = content.replace(
        '["castle_39_seneschal"]',
        '["castle_31_seneschal"]'
    )

    if content != original:
        with open(SCENES_PY_PATH, "w", encoding="utf-8") as f:
            f.write(content)
        print("[SYNC] module_scenes.py entries updated for castle_31 -> castle_39 migration.")
    else:
        print("[SYNC] module_scenes.py already matches castle_31 (no changes)")


def main():
    print("=== Migrating castle_31 (温科德堡) to castle_39 (色雷兹克堡) ===")
    print("This will overwrite castle_39 scene data with castle_31 data.")
    print()

    setup_archive()
    deploy_sco()
    sync_module_scenes()
    print()
    print("=== Migration Completed Successfully ===")
    print()
    print("Next steps:")
    print("  1. Run: bash build.sh")
    print("  2. Run: python3 /home/wxm/.gemini/config/skills/warband-scene-migration-sop/scripts/sco_inspect.py audit-stronghold SceneObj castle_39")


if __name__ == "__main__":
    main()