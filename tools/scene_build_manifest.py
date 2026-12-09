#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake Incremental Scene & ID Fingerprint Build Manifest (`scene_build_manifest.py`)
========================================================================================
Eliminates redundant scene re-injection when ALL `ID_*.py` files in `module_system/` and
`tools/baseline_sns_id/` as well as injector scripts are unchanged, while automatically
triggering full scene re-injection & `.sco` auditing whenever any `ID_*.py` table or
injector script changes (or when `--force` is passed).
"""

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Dict, List


def detect_lab_dir() -> pathlib.Path:
    cwd = pathlib.Path.cwd().resolve()
    if (cwd / "module_system" / "ID_scene_props.py").is_file():
        return cwd
    if cwd.name in ("module_system", "tools") and (cwd.parent / "module_system" / "ID_scene_props.py").is_file():
        return cwd.parent
    script_dir = pathlib.Path(__file__).resolve().parent
    if (script_dir / "module_system" / "ID_scene_props.py").is_file():
        return script_dir
    if (script_dir.parent / "module_system" / "ID_scene_props.py").is_file():
        return script_dir.parent
    raise RuntimeError(f"Cannot locate SnS_remake root from {cwd}")


def sha256_file(path: pathlib.Path) -> str:
    if not path.is_file():
        return "MISSING"
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


SCENE_INJECTOR_PIPELINE: List[dict] = [
    {"script": "tools/inject_srml_stronghold_props.py", "required_donor": None},
    {"script": "tools/inject_wsc_stronghold_props.py", "required_donor": None},
    {"script": "tools/inject_bw_scene_props.py", "required_donor": None},
    {"script": "tools/inject_sns_k6_scenes.py", "required_donor": "SolidAndShadeWB/SceneObj"},
    {"script": "tools/inject_burgundian_castle_13.py", "required_donor": "[TEST] Deeds of Arms and Chivalry 21 March.7z/SceneObj"},
    {"script": "tools/inject_burgundian_castle_13_to_26.py", "required_donor": "[TEST] Deeds of Arms and Chivalry 21 March.7z/SceneObj"},
    {"script": "tools/inject_burgundian_castle_8.py", "required_donor": "[TEST] Deeds of Arms and Chivalry 21 March.7z/SceneObj"},
    {"script": "tools/inject_continent_scenes.py", "required_donor": "1866_for_Warband-master/SceneObj"},
    {"script": "tools/inject_naval_showcase_scenes.py", "required_donor": None},
    {"script": "tools/inject_tihr_carrier.py", "required_donor": None},
    {"script": "tools/inject_sargoth_overhaul.py", "required_donor": "Barbed Wire/SceneObj"},
    {"script": "tools/inject_k3_western_overhaul.py", "required_donor": "1866_Ultimate_WB/SceneObj"},
    {"script": "tools/inject_wsc_castle_106_to_38.py", "required_donor": None},
    {"script": "tools/inject_castle_10_to_4.py", "required_donor": None},
    {"script": "tools/inject_warsaw_to_town13.py", "required_donor": "Brave New World/SceneObj"},
    {"script": "tools/inject_town_11_castle.py", "required_donor": "1812 Russian Campaign v.1.0/SceneObj"},
    {"script": "tools/inject_town_11_subscenes.py", "required_donor": "1812 Russian Campaign v.1.0/SceneObj"},
    {"script": "tools/inject_castle_31_to_39.py", "required_donor": None},
    {"script": "tools/inject_castle_40_indianapolis.py", "required_donor": "The American Civil War Mod Revived/SceneObj"},
    {"script": "tools/inject_k1_town7_uxkhal.py", "required_donor": "Sayazn（美化脸）/SceneObj"},
    {"script": "tools/inject_k1_town16_dhirim.py", "required_donor": "The American Civil War Mod Revived/SceneObj"},
    {"script": "tools/inject_k1_town6_praven.py", "required_donor": "Victorian Era 0.7/SceneObj"},
    {"script": "tools/inject_k1_town4_suno.py", "required_donor": "L'aigle (Garde Client Edition) V.1.1 Hotfix/SceneObj"},
    {"script": "tools/inject_k5_inquisition_towns.py", "required_donor": "TLD/SceneObj"},
]


def compute_source_fingerprints(lab_dir: pathlib.Path) -> Dict[str, str]:
    tracked_rel_paths = [entry["script"] for entry in SCENE_INJECTOR_PIPELINE] + [
        "tools/audit_siege_sco.py",
    ]
    for id_file in sorted((lab_dir / "module_system").glob("ID_*.py")):
        tracked_rel_paths.append(str(id_file.relative_to(lab_dir)))
    baseline_dir = lab_dir / "tools" / "baseline_sns_id"
    if baseline_dir.is_dir():
        for b_file in sorted(baseline_dir.glob("ID_*.py")):
            tracked_rel_paths.append(str(b_file.relative_to(lab_dir)))
    return {rel: sha256_file(lab_dir / rel) for rel in tracked_rel_paths}


def run_scene_pipeline(
    lab_dir: pathlib.Path,
    force: bool = False,
    dry_run: bool = False,
    audit_all: bool = False,
    mode: str = "auto",
) -> dict:
    manifest_path = lab_dir / "tools" / "scene_build_manifest.json"
    reports_dir = lab_dir / "build" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "scene_build_manifest_report.json"

    current_hashes = compute_source_fingerprints(lab_dir)
    sco_dir = lab_dir / "SceneObj"
    has_sceneobj = sco_dir.is_dir()
    effective_mode = (mode or os.environ.get("SNS_BUILD_MODE", "auto")).strip().lower()
    if effective_mode == "auto":
        effective_mode = "full-build" if has_sceneobj else "source-only"

    prev_manifest = {}
    if manifest_path.is_file():
        try:
            prev_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            prev_manifest = {}

    prev_hashes = prev_manifest.get("source_fingerprints", {})
    changed_inputs = [
        k for k, v in current_hashes.items() if prev_hashes.get(k) != v
    ]

    if effective_mode == "source-only" or not has_sceneobj:
        summary = {
            "check": "scene_build_manifest",
            "status": "SKIP",
            "mode": effective_mode,
            "checked": len(current_hashes),
            "failed": 0,
            "skipped": len(SCENE_INJECTOR_PIPELINE),
            "changed_inputs": changed_inputs,
            "source_fingerprints": current_hashes,
            "note": "SceneObj/ skipped in source-only mode",
        }
        report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[SceneManifest] status=SKIP (mode={effective_mode})", flush=True)
        return summary

    if not force and not changed_inputs and prev_manifest.get("last_result") == "PASS":
        print(
            "[SceneManifest] status=PASS (All ID_*.py & injector SHA-256 fingerprints unchanged; "
            "skipping redundant scene re-injection, running fast .sco verification only)",
            flush=True,
        )
        executed_steps = []
        skipped_steps = [e["script"] for e in SCENE_INJECTOR_PIPELINE]
    else:
        reason = "--force requested" if force else f"changed inputs: {', '.join(changed_inputs[:6])}"
        print(f"[SceneManifest] Running scene injection pipeline ({reason})...", flush=True)
        executed_steps = []
        skipped_steps = []
        modules_parent = lab_dir.parent

        for step in SCENE_INJECTOR_PIPELINE:
            rel_script = step["script"]
            donor_rel = step["required_donor"]
            script_path = lab_dir / rel_script
            if not script_path.is_file():
                raise RuntimeError(f"Required scene injector script missing: {rel_script}")

            if donor_rel is not None and not (modules_parent / donor_rel).is_dir():
                print(
                    f"[SceneManifest] SKIP optional external donor injector {rel_script} "
                    f"(donor '{donor_rel}' not present in {modules_parent})",
                    flush=True,
                )
                skipped_steps.append(rel_script)
                continue

            if dry_run:
                print(f"[SceneManifest] [DRY-RUN] Would execute: python3 {rel_script}", flush=True)
                executed_steps.append(rel_script)
                continue

            proc = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(lab_dir),
                text=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Scene injector {rel_script} failed with exit code {proc.returncode}")
            executed_steps.append(rel_script)

    audit_cmd = [sys.executable, str(lab_dir / "tools" / "audit_siege_sco.py")]
    if audit_all:
        audit_cmd.append("--all")
    if dry_run:
        audit_cmd.append("--dry-run")
    audit_proc = subprocess.run(audit_cmd, cwd=str(lab_dir), text=True)
    if audit_proc.returncode != 0:
        raise RuntimeError(f"audit_siege_sco.py failed with exit code {audit_proc.returncode}")

    manifest_payload = {
        "check": "scene_build_manifest",
        "status": "PASS",
        "last_result": "PASS",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dry_run": dry_run,
        "forced": force,
        "checked": len(current_hashes),
        "failed": 0,
        "skipped": len(skipped_steps),
        "executed_injectors": executed_steps,
        "skipped_injectors": skipped_steps,
        "changed_inputs": changed_inputs,
        "source_fingerprints": current_hashes,
    }
    if not dry_run:
        manifest_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report_path.write_text(json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[SceneManifest] status=PASS | executed={len(executed_steps)}, "
        f"skipped_optional={len(skipped_steps)}, tracked_files={len(current_hashes)}",
        flush=True,
    )
    return manifest_payload


def main():
    parser = argparse.ArgumentParser(description="SnS_remake Incremental Scene & ID Fingerprint Build Coordinator")
    parser.add_argument("--force", action="store_true", help="Force full scene re-injection regardless of manifest hashes")
    parser.add_argument("--dry-run", action="store_true", help="Run in dry-run mode without modifying .sco files or manifest")
    parser.add_argument("--all", action="store_true", help="Pass --all to audit_siege_sco.py to audit all SceneObj/*.sco files")
    parser.add_argument("--mode", choices=("auto", "source-only", "full-build"), default="auto", help="Execution mode (auto, source-only, full-build)")
    args = parser.parse_args()

    lab = detect_lab_dir()
    try:
        run_scene_pipeline(lab, force=args.force, dry_run=args.dry_run, audit_all=args.all, mode=args.mode)
    except Exception as exc:
        print(f"SCENE MANIFEST ERROR: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
