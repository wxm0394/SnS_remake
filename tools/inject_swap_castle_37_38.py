#!/usr/bin/env python3
"""
Migrate/Swap all sub-scenes between castle_37 (Dramug/德瑞玛格堡) and castle_38 (Tulbuk/图尔布克堡).

Follows warband-scene-migration-sop Section 2.2 for 100% idempotent A <-> B swapping:
1. Archives initial un-swapped .sco files into SceneObj_Archive/swap_castle_37_38_backup/orig_37 and orig_38.
2. Deploys orig_37 -> SceneObj/scn_castle_38_*.sco and orig_38 -> SceneObj/scn_castle_37_*.sco.
3. Updates module_system/module_scenes.py metadata (terrain code, mesh, body) while preserving seneschal/passages.
"""

import os
import shutil
import pathlib
import re

LAB_DIR = pathlib.Path(__file__).resolve().parent.parent
SCENEOBJ_DIR = LAB_DIR / "SceneObj"
ARCHIVE_DIR = LAB_DIR / "SceneObj_Archive" / "swap_castle_37_38_backup"
SCENES_PY_PATH = LAB_DIR / "module_system" / "module_scenes.py"

ORIG_37_DIR = ARCHIVE_DIR / "orig_37"
ORIG_38_DIR = ARCHIVE_DIR / "orig_38"

SUB_SCENES = ["exterior", "interior", "prison"]


def setup_archive():
    """Ensure original un-swapped files are archived (only once, never overwrite backups)."""
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    ORIG_37_DIR.mkdir(parents=True, exist_ok=True)
    ORIG_38_DIR.mkdir(parents=True, exist_ok=True)

    # Backup castle_37 original files if not present
    for sub in SUB_SCENES:
        src = SCENEOBJ_DIR / f"scn_castle_37_{sub}.sco"
        dst = ORIG_37_DIR / f"scn_castle_37_{sub}.sco"
        if not dst.is_file() and src.is_file():
            shutil.copy2(src, dst)
            print(f"[BACKUP] Saved {src.name} -> {dst}")

    # Backup castle_38 original files if not present
    for sub in SUB_SCENES:
        src = SCENEOBJ_DIR / f"scn_castle_38_{sub}.sco"
        dst = ORIG_38_DIR / f"scn_castle_38_{sub}.sco"
        if not dst.is_file() and src.is_file():
            shutil.copy2(src, dst)
            print(f"[BACKUP] Saved {src.name} -> {dst}")


def deploy_sco_swap():
    """Deploy archived orig_37 to castle_38 and orig_38 to castle_37."""
    for sub in SUB_SCENES:
        src_37 = ORIG_37_DIR / f"scn_castle_37_{sub}.sco"
        dst_38 = SCENEOBJ_DIR / f"scn_castle_38_{sub}.sco"
        shutil.copy2(src_37, dst_38)
        print(f"[DEPLOY] {src_37.name} -> {dst_38.name}")

        src_38 = ORIG_38_DIR / f"scn_castle_38_{sub}.sco"
        dst_37 = SCENEOBJ_DIR / f"scn_castle_37_{sub}.sco"
        shutil.copy2(src_38, dst_37)
        print(f"[DEPLOY] {src_38.name} -> {dst_37.name}")


def sync_module_scenes():
    """Update module_scenes.py entries for castle_37 and castle_38."""
    with open(SCENES_PY_PATH, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    # Original metadata values before swap:
    # castle_37_exterior terrain: 0x00000000c007a56300047d1e00006c9100002859000028bc
    # castle_38_exterior terrain: 0x00000001300389800003a4ea000058340000637a0000399b
    TERRAIN_37 = "0x00000000c007a56300047d1e00006c9100002859000028bc"
    TERRAIN_38 = "0x00000001300389800003a4ea000058340000637a0000399b"

    # castle_37_interior mesh/body: interior_castle_o / bo_interior_castle_o
    # castle_38_interior mesh/body: interior_castle_l / bo_interior_castle_l
    # castle_37_prison mesh/body: interior_prison_i / bo_interior_prison_i
    # castle_38_prison mesh/body: interior_prison_a / bo_interior_prison_a

    # Swap exterior terrain_codes
    # castle_37_exterior receives TERRAIN_38
    content = re.sub(
        r'("castle_37_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*"outer_terrain_snow"\))',
        r'\g<1>' + TERRAIN_38 + r'\g<2>',
        content
    )
    # castle_38_exterior receives TERRAIN_37
    content = re.sub(
        r'("castle_38_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*"outer_terrain_plain"\))',
        r'\g<1>' + TERRAIN_37 + r'\g<2>',
        content
    )

    # Swap interior mesh & body
    # castle_37_interior receives castle_l / bo_castle_l
    content = re.sub(
        r'("castle_37_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\["castle_37_seneschal"\]\))',
        r'\g<1>interior_castle_l\g<2>bo_interior_castle_l\g<3>',
        content
    )
    # castle_38_interior receives interior_castle_o / bo_interior_castle_o
    content = re.sub(
        r'("castle_38_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\["castle_38_seneschal"\]\))',
        r'\g<1>interior_castle_o\g<2>bo_interior_castle_o\g<3>',
        content
    )

    # Swap prison mesh & body
    # castle_37_prison receives interior_prison_a / bo_interior_prison_a
    content = re.sub(
        r'("castle_37_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        r'\g<1>interior_prison_a\g<2>bo_interior_prison_a\g<3>',
        content
    )
    # castle_38_prison receives interior_prison_i / bo_interior_prison_i
    content = re.sub(
        r'("castle_38_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        r'\g<1>interior_prison_i\g<2>bo_interior_prison_i\g<3>',
        content
    )

    with open(SCENES_PY_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    print("[SYNC] module_scenes.py entries updated for castle_37 <-> castle_38 swap.")


def main():
    print("=== Swapping castle_37 (Dramug) and castle_38 (Tulbuk) ===")
    setup_archive()
    deploy_sco_swap()
    sync_module_scenes()
    print("=== Swap Completed Successfully ===")


if __name__ == "__main__":
    main()
