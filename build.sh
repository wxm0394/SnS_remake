#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MS_DIR="$LAB_DIR/module_system"

cd "$MS_DIR"
echo "=== Bootstrapping ID headers & Compiling SnS_remake Module System (Python 3) ==="
python3 -B process_all.py

rm -rf *.pyc __pycache__
echo "=== Transforming SRML strongholds & showcase .sco ==="
python3 "$LAB_DIR/tools/inject_srml_stronghold_props.py"
echo "=== Transforming WSC 13 Gothic/Industrial strongholds (104 .sco) ==="
python3 "$LAB_DIR/tools/inject_wsc_stronghold_props.py"
echo "=== Transforming Barbed Wire 14 P1 Industrial/Port showcase scenes ==="
python3 "$LAB_DIR/tools/inject_bw_scene_props.py"
echo "=== Deploying Solid & Shade K6 Strongholds & Otherworld Scenes (45 .sco) ==="
python3 "$LAB_DIR/tools/inject_sns_k6_scenes.py"
echo "=== Deploying Burgundian castle_13 Fortress (3 .sco) ==="
python3 "$LAB_DIR/tools/inject_burgundian_castle_13.py"
echo "=== Deploying Burgundian castle_13 Fortress -> castle_26 Senuzgda (3 .sco) ==="
python3 "$LAB_DIR/tools/inject_burgundian_castle_13_to_26.py"
echo "=== Deploying Burgundian castle_8 Fortress -> castle_25 Ryibelet (3 .sco) ==="
python3 "$LAB_DIR/tools/inject_burgundian_castle_8.py"
echo "=== Deploying Continent City & Fortress Scenes (Stage A+B+C: 163 .sco) ==="
python3 "$LAB_DIR/tools/inject_continent_scenes.py"
echo "=== Build & SCO transforms complete ==="
