# -*- coding: utf-8 -*-
"""
Unified Path Resolver & Build-Mode Configuration for SnS_remake (`tools/_path_config.py`)
=========================================================================================
Single entry point for all scripts in `tools/`:
  from _path_config import (
      LAB_DIR_PATH,
      GAME_DIR_PATH,
      MS_ORIG_DIR,
      LAB_DIR,
      GAME_DIR,
      BUILD_MODE,
      is_full_build_mode,
  )

Supports two explicit build modes (`SNS_BUILD_MODE` or CLI `--mode`):
  - `source-only`: Standalone Git repository checkout (compiles `module_system/*.py` and runs
    8-layer static/opcode/slot/reference/provenance validation without pretending binary
    `SceneObj/*.sco` or `Resource/*.brf` assets were verified).
  - `full-build`: Full Warband installation directory (runs `SceneObj/*.sco` injection,
    `scene_build_manifest.json` fingerprinting, `audit_siege_sco.py --all`, and strict
    `Resource/*.brf` binary verification).
"""

import os
import pathlib

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
LAB_DIR_PATH = pathlib.Path(os.environ.get("SNS_LAB_DIR", str(TOOLS_DIR.parent))).resolve()
MODULES_DIR_PATH = LAB_DIR_PATH.parent

# Determine whether LAB_DIR_PATH sits inside a Warband installation (Warband/game/Modules/SnS_remake)
_CANDIDATE_GAME_DIR = MODULES_DIR_PATH.parent
_Explicit_Game_Env = os.environ.get("SNS_GAME_DIR", "").strip()

if _Explicit_Game_Env:
    GAME_DIR_PATH = pathlib.Path(_Explicit_Game_Env).resolve()
elif MODULES_DIR_PATH.name == "Modules" and (_CANDIDATE_GAME_DIR / "CommonRes").is_dir():
    GAME_DIR_PATH = _CANDIDATE_GAME_DIR.resolve()
else:
    GAME_DIR_PATH = _CANDIDATE_GAME_DIR.resolve()


def _resolve_ms_orig_dir() -> pathlib.Path:
    """
    Resolves the baseline Solid & Shade 1.011 ID directory (`ID_scene_props.py`, `ID_items.py`).
    Priority:
      1. `SNS_BASELINE_MS_DIR` environment variable (if it exists and contains `ID_scene_props.py`).
      2. Bundled `tools/baseline_sns_id/` inside `SnS_remake` (self-contained, always present!).
      3. Sibling `SnS_ModuleSystem/ID/` next to `GAME_DIR_PATH`.
    """
    env_ms = os.environ.get("SNS_BASELINE_MS_DIR", "").strip()
    if env_ms:
        cand = pathlib.Path(env_ms).resolve()
        if (cand / "ID_scene_props.py").is_file():
            return cand
    bundled = (TOOLS_DIR / "baseline_sns_id").resolve()
    if (bundled / "ID_scene_props.py").is_file():
        return bundled
    return (GAME_DIR_PATH.parent / "SnS_ModuleSystem" / "ID").resolve()


MS_ORIG_DIR_PATH = _resolve_ms_orig_dir()

LAB_DIR = str(LAB_DIR_PATH)
GAME_DIR = str(GAME_DIR_PATH)
MS_ORIG_DIR = str(MS_ORIG_DIR_PATH)


def detect_build_mode() -> str:
    env_mode = os.environ.get("SNS_BUILD_MODE", "").strip().lower()
    if env_mode in ("source-only", "full-build"):
        return env_mode
    if (LAB_DIR_PATH / "SceneObj").is_dir() and (LAB_DIR_PATH / "Resource").is_dir():
        return "full-build"
    return "source-only"


BUILD_MODE = detect_build_mode()


def is_full_build_mode() -> bool:
    return detect_build_mode() == "full-build"
