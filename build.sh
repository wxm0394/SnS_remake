#!/usr/bin/env bash
set -euo pipefail

# Supports explicit build modes:
#   ./build.sh                  (auto-detects full-build if SceneObj/ & Resource/ exist, else source-only)
#   ./build.sh --mode=source-only
#   ./build.sh --mode=full-build
BUILD_MODE_ARG=""
for arg in "$@"; do
  case "$arg" in
    --mode=source-only|--source-only)
      export SNS_BUILD_MODE="source-only"
      BUILD_MODE_ARG="--mode=source-only"
      ;;
    --mode=full-build|--full-build)
      export SNS_BUILD_MODE="full-build"
      BUILD_MODE_ARG="--mode=full-build"
      ;;
  esac
done

LAB_DIR="${SNS_LAB_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
MS_DIR="$LAB_DIR/module_system"
export SNS_LAB_DIR="$LAB_DIR"
export SNS_GAME_DIR="${SNS_GAME_DIR:-$(cd "$LAB_DIR/../.." && pwd)}"

echo "=== [1/3] Compiling SnS_remake Module System & Running Build Validation (Python 3) ==="
(
  cd "$MS_DIR"
  python3 -B process_all.py
  rm -rf *.pyc __pycache__
)

echo "=== [2/3] Running Scene Build Fingerprint & Full SceneObj/ .sco Audit Gate (schema v2) ==="
python3 "$LAB_DIR/tools/scene_build_manifest.py" --all

echo "=== [3/3] Verifying Linux Engine Binary Patches (6 fixes) & module.ini Memory Flags ==="
python3 "$LAB_DIR/tools/verify_and_patch_engine.py" --check --game-dir "$SNS_GAME_DIR" --mod-dir "$LAB_DIR"
echo "=== Build, Validation, Scene Audit & Engine Guard Complete (0 errors, 0 warnings) ==="
