# -*- coding: utf-8 -*-
"""
Portable Path Resolver for SnS_remake Build & Scene Injection Tools
===================================================================
Eliminates hardcoded `/home/wxm/...` paths. Auto-detects `LAB_DIR` and `GAME_DIR`
relative to this repository, with environment variable overrides:
  - `SNS_LAB_DIR`
  - `SNS_GAME_DIR`
  - `SNS_BASELINE_MS_DIR`
"""
import os
import pathlib

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
LAB_DIR_PATH = pathlib.Path(os.environ.get("SNS_LAB_DIR", str(TOOLS_DIR.parent))).resolve()
MODULES_DIR_PATH = LAB_DIR_PATH.parent
GAME_DIR_PATH = pathlib.Path(os.environ.get("SNS_GAME_DIR", str(MODULES_DIR_PATH.parent))).resolve()

LAB_DIR = str(LAB_DIR_PATH)
GAME_DIR = str(GAME_DIR_PATH)
MS_ORIG_DIR = os.environ.get("SNS_BASELINE_MS_DIR", str(GAME_DIR_PATH.parent / "SnS_ModuleSystem" / "ID"))
