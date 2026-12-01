#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake SceneObj Build Fingerprinting & Strict Scene Build Orchestrator
==========================================================================
Replaces the single-file `.sco_id_hash` stamp with a comprehensive, schema-v2
`SceneObj/scene_build_manifest.json` build fingerprint:
  {
    "schema_version": 2,
    "id_scene_props_sha256": "...",
    "id_items_sha256": "...",
    "injector_version": "...",
    "donor_manifests": {},
    "donor_scene_hashes": {},
    "source_scene_hashes": {},
    "audit_version": "...",
    "last_result": "PASS" | "PARTIAL_SKIPPED" | "FAIL"
  }

Enforcement Rules:
  1. Every component (`ID_scene_props.py`, `ID_items.py`, all 8 injector scripts,
     all donor mapping JSON manifests, external donor `.sco` directories,
     `SceneObj_Archive/*.sco`, and `audit_siege_sco.py`) contributes to the fingerprint.
  2. Required assets (`ID_scene_props.py`, `ID_items.py`, donor mapping JSON manifests,
     and in `full-build` mode `SceneObj/`) missing -> immediate `FAIL` (exit 1).
  3. Optional external donor directories (`SRML`, `WSC`, `Barbed Wire`, `SolidAndShadeWB`,
     `DoAC`) missing -> explicitly recorded in `skipped_donors` as `"SKIPPED"`, and
     `last_result` is marked `"PARTIAL_SKIPPED"` (never writes a `"PASS"` stamp that
     pretends external donor scenes were freshly injected!).
  4. When the fingerprint matches AND `last_result == "PASS"`, runs `audit_siege_sco.py --all`
     as the final reproducibility gate. When any fingerprint input changes (or
     `last_result != "PASS"`), executes all scene injectors and then runs the full
     `audit_siege_sco.py --all` verification gate.
"""

import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
from typing import Dict, List, Tuple

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, detect_build_mode


REQUIRED_MANIFEST_FILES = (
    "tools/srml_strongholds_manifest.json",
    "tools/wsc_strongholds_manifest.json",
    "tools/bw_strongholds_manifest.json",
    "tools/continent_scenes_manifest.json",
    "tools/k1_herrerian_manifest.json",
    "tools/acw_ports_manifest.json",
)

INJECTOR_PIPELINE: Tuple[Tuple[str, str, bool], ...] = (
    # (script_rel_path, donor_module_rel_path_under_GAME_DIR_or_LAB_DIR, is_optional_external_donor)
    ("tools/inject_srml_stronghold_props.py", "Modules/SRML 0.76 RTS NC1.7/SceneObj", True),
    ("tools/inject_wsc_stronghold_props.py", "Modules/WSC_mistletoe/SceneObj", True),
    ("tools/inject_bw_scene_props.py", "Modules/Barbed Wire/SceneObj", True),
    ("tools/inject_sns_k6_scenes.py", "Modules/SolidAndShadeWB/SceneObj", True),
    ("tools/inject_burgundian_castle_13.py", "Modules/[TEST] Deeds of Arms and Chivalry 21 March.7z/SceneObj", True),
    ("tools/inject_burgundian_castle_13_to_26.py", "Modules/[TEST] Deeds of Arms and Chivalry 21 March.7z/SceneObj", True),
    ("tools/inject_burgundian_castle_8.py", "Modules/[TEST] Deeds of Arms and Chivalry 21 March.7z/SceneObj", True),
    ("tools/inject_continent_scenes.py", "SceneObj_Archive", True),
)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def sha256_directory_scos(dir_path: pathlib.Path) -> str:
    if not dir_path.is_dir():
        return "MISSING"
    h = hashlib.sha256()
    scos = sorted(p for p in dir_path.iterdir() if p.is_file() and p.suffix.lower() in (".sco", ".orig_pre_srml"))
    for p in scos:
        st = p.stat()
        h.update(f"{p.name}:{st.st_size}:".encode("utf-8"))
        # Hash first 4KB + last 4KB of each .sco for sub-second fingerprinting across 600+ scenes
        raw = p.read_bytes()
        if len(raw) <= 8192:
            h.update(raw)
        else:
            h.update(raw[:4096])
            h.update(raw[-4096:])
    return h.hexdigest()


def compute_current_fingerprint(lab_dir: pathlib.Path, game_dir: pathlib.Path) -> dict:
    ms_dir = lab_dir / "module_system"
    id_props = ms_dir / "ID_scene_props.py"
    id_items = ms_dir / "ID_items.py"
    auditor = lab_dir / "tools" / "audit_siege_sco.py"

    if not id_props.is_file() or not id_items.is_file():
        raise FileNotFoundError("Required ID_scene_props.py or ID_items.py is missing")

    # 1. Hash all injector scripts
    inj_hash = hashlib.sha256()
    for rel_script, _, _ in INJECTOR_PIPELINE:
        sp = lab_dir / rel_script
        if not sp.is_file():
            raise FileNotFoundError(f"Required injector script missing: {rel_script}")
        inj_hash.update(f"{rel_script}:{sha256_file(sp)}\n".encode("utf-8"))

    # 2. Hash all donor mapping JSON manifests (Required!)
    donor_manifests: Dict[str, str] = {}
    for rel_man in REQUIRED_MANIFEST_FILES:
        mp = lab_dir / rel_man
        if not mp.is_file():
            raise FileNotFoundError(f"Required scene mapping manifest missing: {rel_man}")
        donor_manifests[rel_man] = sha256_file(mp)

    # 3. Hash external donor .sco directories
    donor_scene_hashes: Dict[str, str] = {}
    for _, donor_rel, _ in INJECTOR_PIPELINE:
        if donor_rel in donor_scene_hashes:
            continue
        donor_dir = (lab_dir / donor_rel) if donor_rel == "SceneObj_Archive" else (game_dir / donor_rel)
        donor_scene_hashes[donor_rel] = sha256_directory_scos(donor_dir)

    # 4. Hash source/archive scenes inside SnS_remake
    source_scene_hashes = {
        "SceneObj_Archive": sha256_directory_scos(lab_dir / "SceneObj_Archive"),
        "Native_SceneObj": sha256_directory_scos(lab_dir.parent / "Native" / "SceneObj"),
    }

    return {
        "schema_version": 2,
        "id_scene_props_sha256": sha256_file(id_props),
        "id_items_sha256": sha256_file(id_items),
        "injector_version": inj_hash.hexdigest(),
        "donor_manifests": donor_manifests,
        "donor_scene_hashes": donor_scene_hashes,
        "source_scene_hashes": source_scene_hashes,
        "audit_version": sha256_file(auditor),
    }


def fingerprint_matches(cached: dict, current: dict) -> bool:
    if cached.get("schema_version") != 2 or cached.get("last_result") != "PASS":
        return False
    for key in (
        "id_scene_props_sha256",
        "id_items_sha256",
        "injector_version",
        "donor_manifests",
        "donor_scene_hashes",
        "source_scene_hashes",
        "audit_version",
    ):
        if cached.get(key) != current.get(key):
            return False
    return True


def run_scene_build_pipeline(lab_dir: pathlib.Path, game_dir: pathlib.Path, mode: str = None) -> dict:
    build_mode = mode or detect_build_mode()
    sco_dir = lab_dir / "SceneObj"
    reports_dir = lab_dir / "build" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    # Even in source-only mode, verify that all required injector scripts and donor JSON manifests exist!
    current_fp = compute_current_fingerprint(lab_dir, game_dir)

    if build_mode == "source-only" and not sco_dir.is_dir():
        res = {
            "check": "scene_build_manifest",
            "status": "SKIP",
            "build_mode": build_mode,
            "checked": len(REQUIRED_MANIFEST_FILES) + len(INJECTOR_PIPELINE),
            "failed": 0,
            "skipped": len(INJECTOR_PIPELINE),
            "warnings": 0,
            "errors": [],
            "fingerprint": current_fp,
        }
        (reports_dir / "scene_build_manifest_report.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(
            f"[Scene Build Manifest] status=SKIP [mode={build_mode}] | "
            f"Verified {len(REQUIRED_MANIFEST_FILES)} donor manifests & {len(INJECTOR_PIPELINE)} injector scripts "
            f"(SceneObj/ binary pass skipped in source-only mode)",
            flush=True,
        )
        return res

    if not sco_dir.is_dir():
        err = "[Scene Build Manifest] FAIL: full-build mode requires SceneObj/ directory to exist"
        print(err, file=sys.stderr, flush=True)
        raise SystemExit(1)

    manifest_path = sco_dir / "scene_build_manifest.json"
    cached_fp = {}
    if manifest_path.is_file():
        try:
            cached_fp = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            cached_fp = {}

    skipped_donors: List[str] = []
    executed_injectors: List[str] = []

    if fingerprint_matches(cached_fp, current_fp):
        print(
            "[Scene Build Manifest] Cache HIT (schema_version=2, all 7 fingerprint hashes & donor manifests match): "
            "Running full .sco audit gate (--all)...",
            flush=True,
        )
    else:
        print(
            "[Scene Build Manifest] Cache MISS or partial previous build: "
            "Running scene prop injectors & full .sco audit gate (--all)...",
            flush=True,
        )
        for rel_script, donor_rel, is_optional in INJECTOR_PIPELINE:
            donor_dir = (lab_dir / donor_rel) if donor_rel == "SceneObj_Archive" else (game_dir / donor_rel)
            if not donor_dir.is_dir():
                if is_optional:
                    skipped_donors.append(f"{rel_script} -> {donor_rel} (SKIPPED: donor directory absent)")
                    print(f"  [SKIPPED] {rel_script}: optional donor '{donor_rel}' not present", flush=True)
                    continue
                else:
                    print(f"  [FAIL] {rel_script}: required donor '{donor_rel}' missing", file=sys.stderr, flush=True)
                    raise SystemExit(1)
            subprocess.run([sys.executable, str(lab_dir / rel_script)], cwd=str(lab_dir), check=True)
            executed_injectors.append(rel_script)

    # Always run full scene audit (`audit_siege_sco.py --all`) as the final reproducibility gate!
    subprocess.run([sys.executable, str(lab_dir / "tools" / "audit_siege_sco.py"), "--all"], cwd=str(lab_dir), check=True)

    # Recompute source_scene_hashes after audit and write manifest ONLY if everything succeeded
    final_fp = compute_current_fingerprint(lab_dir, game_dir)
    final_fp["executed_injectors"] = executed_injectors
    final_fp["skipped_donors"] = skipped_donors
    # If any optional external donor was missing, mark PARTIAL_SKIPPED rather than pretending full PASS!
    final_fp["last_result"] = "PARTIAL_SKIPPED" if skipped_donors else "PASS"

    manifest_path.write_text(json.dumps(final_fp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (reports_dir / "scene_build_manifest_report.json").write_text(
        json.dumps(final_fp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"[Scene Build Manifest] Wrote {manifest_path.name} (last_result={final_fp['last_result']}, "
        f"executed={len(executed_injectors)}, skipped_optional={len(skipped_donors)})",
        flush=True,
    )
    return final_fp


def main():
    parser = argparse.ArgumentParser(description="SnS_remake SceneObj Build Fingerprinting & Orchestrator")
    parser.add_argument("--mode", choices=["source-only", "full-build"], default=None, help="Explicit build mode")
    args = parser.parse_args()
    run_scene_build_pipeline(LAB_DIR_PATH, GAME_DIR_PATH, mode=args.mode)


if __name__ == "__main__":
    main()
