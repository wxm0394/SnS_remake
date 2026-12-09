#!/usr/bin/env python3
"""
Migrate/Swap all sub-scenes between castle_36 (Jelbegi/杰尔泊堡) and castle_39 (Slezkh/色雷兹克).

Follows warband-scene-migration-sop Section 2.2 for 100% idempotent A <-> B swapping:
1. Archives initial un-swapped .sco files into SceneObj_Archive/swap_castle_36_39_backup/orig_36 and orig_39.
2. Deploys orig_36 -> SceneObj/scn_castle_39_*.sco and orig_39 -> SceneObj/scn_castle_36_*.sco.
3. Updates module_system/module_scenes.py metadata (terrain code, mesh, body) while preserving seneschal/passages.
"""

import os
import shutil
import pathlib
import re

LAB_DIR = pathlib.Path(__file__).resolve().parent.parent
SCENEOBJ_DIR = LAB_DIR / "SceneObj"
ARCHIVE_DIR = LAB_DIR / "SceneObj_Archive" / "swap_castle_36_39_backup"
SCENES_PY_PATH = LAB_DIR / "module_system" / "module_scenes.py"

ORIG_36_DIR = ARCHIVE_DIR / "orig_36"
ORIG_39_DIR = ARCHIVE_DIR / "orig_39"

SUB_SCENES = ["exterior", "interior", "prison"]


def setup_archive():
    """Ensure original un-swapped files are archived (only once, never overwrite backups)."""
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    ORIG_36_DIR.mkdir(parents=True, exist_ok=True)
    ORIG_39_DIR.mkdir(parents=True, exist_ok=True)

    # Backup castle_36 original files if not present
    for sub in SUB_SCENES:
        src = SCENEOBJ_DIR / f"scn_castle_36_{sub}.sco"
        dst = ORIG_36_DIR / f"scn_castle_36_{sub}.sco"
        if not dst.is_file() and src.is_file():
            shutil.copy2(src, dst)
            print(f"[BACKUP] Saved {src.name} -> {dst}")

    # Backup castle_39 original files if not present
    for sub in SUB_SCENES:
        src = SCENEOBJ_DIR / f"scn_castle_39_{sub}.sco"
        dst = ORIG_39_DIR / f"scn_castle_39_{sub}.sco"
        if not dst.is_file() and src.is_file():
            shutil.copy2(src, dst)
            print(f"[BACKUP] Saved {src.name} -> {dst}")


def deploy_sco_swap():
    """Deploy archived orig_36 to castle_39 and orig_39 to castle_36."""
    for sub in SUB_SCENES:
        src_36 = ORIG_36_DIR / f"scn_castle_36_{sub}.sco"
        dst_39 = SCENEOBJ_DIR / f"scn_castle_39_{sub}.sco"
        shutil.copy2(src_36, dst_39)
        print(f"[DEPLOY] {src_36.name} -> {dst_39.name}")

        src_39 = ORIG_39_DIR / f"scn_castle_39_{sub}.sco"
        dst_36 = SCENEOBJ_DIR / f"scn_castle_36_{sub}.sco"
        shutil.copy2(src_39, dst_36)
        print(f"[DEPLOY] {src_39.name} -> {dst_36.name}")


def sync_module_scenes():
    """Update module_scenes.py entries for castle_36 and castle_39."""
    with open(SCENES_PY_PATH, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    # Original metadata values before swap:
    # castle_36_exterior terrain: 0x00000001300010c800054d5c00004af000005d3f00002ca0
    # castle_39_exterior terrain: 0x0000000130025cb20006097f00005b1400000e2f00005fd9
    TERRAIN_36 = "0x00000001300010c800054d5c00004af000005d3f00002ca0"
    TERRAIN_39 = "0x0000000130025cb20006097f00005b1400000e2f00005fd9"

    # castle_36_interior mesh/body: interior_castle_q / bo_interior_castle_q
    # castle_39_interior mesh/body: castle_h_interior_a / bo_castle_h_interior_a
    # castle_36_prison mesh/body: interior_prison_g / bo_interior_prison_g
    # castle_39_prison mesh/body: interior_prison_j / bo_interior_prison_j

    # Swap exterior terrain_codes
    # castle_36_exterior receives TERRAIN_39
    content = re.sub(
        r'("castle_36_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*"outer_terrain_plain"\))',
        r'\g<1>' + TERRAIN_39 + r'\g<2>',
        content
    )
    # castle_39_exterior receives TERRAIN_36
    content = re.sub(
        r'("castle_39_exterior",\s*sf_generate,\s*"none",\s*"none",\s*\(0,0\),\(100,100\),-100,\s*")[^"]+("\s*,\s*\[\]\s*,\s*\[\]\s*,\s*"outer_terrain_plain"\))',
        r'\g<1>' + TERRAIN_36 + r'\g<2>',
        content
    )

    # Swap interior mesh & body
    # castle_36_interior receives castle_h_interior_a / bo_castle_h_interior_a
    content = re.sub(
        r'("castle_36_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\["castle_36_seneschal"\]\))',
        r'\g<1>castle_h_interior_a\g<2>bo_castle_h_interior_a\g<3>',
        content
    )
    # castle_39_interior receives interior_castle_q / bo_interior_castle_q
    content = re.sub(
        r'("castle_39_interior",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\["castle_39_seneschal"\]\))',
        r'\g<1>interior_castle_q\g<2>bo_interior_castle_q\g<3>',
        content
    )

    # Swap prison mesh & body
    # castle_36_prison receives interior_prison_j / bo_interior_prison_j
    content = re.sub(
        r'("castle_36_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        r'\g<1>interior_prison_j\g<2>bo_interior_prison_j\g<3>',
        content
    )
    # castle_39_prison receives interior_prison_g / bo_interior_prison_g
    content = re.sub(
        r'("castle_39_prison",\s*sf_indoors,\s*")[^"]+("\s*,\s*")[^"]+("\s*,\s*\(-100,-100\),\(100,100\),-100,\s*"0"\s*,\s*\["exit"\]\s*,\s*\[\]\))',
        r'\g<1>interior_prison_g\g<2>bo_interior_prison_g\g<3>',
        content
    )

    with open(SCENES_PY_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    print("[SYNC] module_scenes.py entries updated for castle_36 <-> castle_39 swap.")


def main():
    print("=== Swapping castle_36 (Jelbegi) and castle_39 (Slezkh) ===")
    setup_archive()
    deploy_sco_swap()
    sync_module_scenes()
    print("=== Swap Completed Successfully ===")


if __name__ == "__main__":
    main()
