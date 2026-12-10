#!/usr/bin/env bash
set -euo pipefail

# Safe launcher for SnS_remake on Linux.
# Verifies all 6 mb_warband_linux binary patches + module.ini flags BEFORE booting.
# Usage:
#   ./launch_sns_remake.sh           # fail-fast if engine binary was reverted
#   ./launch_sns_remake.sh --heal    # auto-reapply missing patches before launch

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GAME_DIR="${SNS_GAME_DIR:-$(cd "$LAB_DIR/../.." && pwd)}"

AUTO_HEAL=0
LAUNCH_ARGS=()
for arg in "$@"; do
  if [[ "$arg" == "--heal" ]]; then
    AUTO_HEAL=1
  else
    LAUNCH_ARGS+=("$arg")
  fi
done

if [[ "$AUTO_HEAL" -eq 1 ]]; then
  python3 "$LAB_DIR/tools/verify_and_patch_engine.py" --apply --require-binary --game-dir "$GAME_DIR" --mod-dir "$LAB_DIR"
else
  if ! python3 "$LAB_DIR/tools/verify_and_patch_engine.py" --check --require-binary --game-dir "$GAME_DIR" --mod-dir "$LAB_DIR"; then
    echo ""
    echo "[ABORT] Refusing to launch unpatched mb_warband_linux (would trigger 0xe26388 heap overflow)."
    echo "        Re-run with: ./launch_sns_remake.sh --heal"
    exit 1
  fi
fi

cd "$GAME_DIR"
exec ./mb_warband.sh "${LAUNCH_ARGS[@]}"
