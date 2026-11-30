#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="${SNS_LAB_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
MS_DIR="$LAB_DIR/module_system"
export SNS_LAB_DIR="$LAB_DIR"
export SNS_GAME_DIR="${SNS_GAME_DIR:-$(cd "$LAB_DIR/../.." && pwd)}"

cd "$MS_DIR"
echo "=== [1/2] Compiling SnS_remake Module System & Running 8-Layer Build Validation (Python 3) ==="
python3 -B process_all.py
rm -rf *.pyc __pycache__

# Scene injection & .sco audit: NEVER mask errors with '|| true' and ONLY write .sco_id_hash if every step succeeds!
echo "=== [2/2] Verifying SceneObj/ .sco Prop/Item Indices & Siege Entry Points ==="
if [[ ! -d "$LAB_DIR/SceneObj" ]]; then
  echo "[SKIP] SceneObj/ directory not present in git-only checkout; skipping .sco binary pass."
else
  ID_HASH="$(sha256sum "$MS_DIR/ID_scene_props.py" "$MS_DIR/ID_items.py" | sha256sum | awk '{print $1}')"
  STAMP_FILE="$LAB_DIR/SceneObj/.sco_id_hash"
  if [[ ! -f "$STAMP_FILE" ]] || [[ "$(cat "$STAMP_FILE" 2>/dev/null || true)" != "$ID_HASH" ]]; then
    echo "=== ID_scene_props / ID_items changed: Running .sco scene prop injectors & full .sco auditor (strict mode) ==="
    python3 "$LAB_DIR/tools/inject_srml_stronghold_props.py"
    python3 "$LAB_DIR/tools/inject_wsc_stronghold_props.py"
    python3 "$LAB_DIR/tools/inject_bw_scene_props.py"
    python3 "$LAB_DIR/tools/inject_sns_k6_scenes.py"
    python3 "$LAB_DIR/tools/inject_burgundian_castle_13.py"
    python3 "$LAB_DIR/tools/inject_burgundian_castle_13_to_26.py"
    python3 "$LAB_DIR/tools/inject_burgundian_castle_8.py"
    python3 "$LAB_DIR/tools/inject_continent_scenes.py"
    python3 "$LAB_DIR/tools/audit_siege_sco.py" --all
    # Only write stamp hash AFTER all injectors and audit_siege_sco.py succeed with exit code 0!
    echo "$ID_HASH" > "$STAMP_FILE"
  else
    echo "=== ID_scene_props & ID_items unchanged: Auditing 18 Custom Battle & Siege .sco files (strict mode) ==="
    python3 "$LAB_DIR/tools/audit_siege_sco.py"
  fi
fi
echo "=== Build, Modular Validation & .sco Verification Complete (0 errors) ==="
