#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MS_DIR="$LAB_DIR/module_system"

cd "$MS_DIR"
echo "=== Bootstrapping ID headers & Compiling SnS_remake Module System (Python 3) ==="
python3 -B process_all.py
rm -rf *.pyc __pycache__

# Only re-run heavy .sco prop/item index remappers if ID_scene_props.py or ID_items.py changed
ID_HASH="$(sha256sum "$MS_DIR/ID_scene_props.py" "$MS_DIR/ID_items.py" | sha256sum | awk '{print $1}')"
STAMP_FILE="$LAB_DIR/SceneObj/.sco_id_hash"
if [[ ! -f "$STAMP_FILE" ]] || [[ "$(cat "$STAMP_FILE" 2>/dev/null || true)" != "$ID_HASH" ]]; then
  if [[ -d "/home/wxm/GOG Games/Mount Blade Warband/game/Modules" ]] || [[ -d "/agent_data/GOG Games/Mount Blade Warband/game/Modules" ]]; then
    echo "=== ID_scene_props / ID_items changed: Running .sco scene prop remappers ==="
    python3 "$LAB_DIR/tools/inject_srml_stronghold_props.py" || true
    python3 "$LAB_DIR/tools/inject_wsc_stronghold_props.py" || true
    python3 "$LAB_DIR/tools/inject_bw_scene_props.py" || true
    python3 "$LAB_DIR/tools/inject_sns_k6_scenes.py" || true
    python3 "$LAB_DIR/tools/inject_burgundian_castle_13.py" || true
    python3 "$LAB_DIR/tools/inject_burgundian_castle_13_to_26.py" || true
    python3 "$LAB_DIR/tools/inject_burgundian_castle_8.py" || true
    python3 "$LAB_DIR/tools/inject_continent_scenes.py" || true
    python3 "$LAB_DIR/tools/audit_siege_sco.py" --all || true
    echo "$ID_HASH" > "$STAMP_FILE"
  fi
else
  echo "=== ID_scene_props & ID_items unchanged: Auditing 18 Custom Battle & Siege .sco files ==="
  python3 "$LAB_DIR/tools/audit_siege_sco.py" || true
fi
echo "=== Build & Performance Optimization complete ==="
