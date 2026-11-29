#!/usr/bin/env bash
set -euo pipefail

LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MS_DIR="$LAB_DIR/module_system"

cd "$MS_DIR"
echo "=== Bootstrapping ID headers & Compiling SnS_remake Module System (Python 3) ==="
python3 - <<'PY'
from process_common import convert_to_identifier
from module_items import items
with open("./ID_items.py", "w", encoding="utf-8") as f:
    for idx, itm in enumerate(items):
        f.write(f"itm_{convert_to_identifier(itm[0])} = {idx}\n")
from module_troops import troops
with open("./ID_troops.py", "w", encoding="utf-8") as f:
    for idx, trp in enumerate(troops):
        f.write(f"trp_{convert_to_identifier(trp[0])} = {idx}\n")
PY
for script in \
  process_init.py \
  process_global_variables.py \
  process_strings.py \
  process_skills.py \
  process_music.py \
  process_animations.py \
  process_meshes.py \
  process_sounds.py \
  process_particle_sys.py \
  process_skins.py \
  process_map_icons.py \
  process_factions.py \
  process_items.py \
  process_scenes.py \
  process_troops.py \
  process_scene_props.py \
  process_tableau_materials.py \
  process_presentations.py \
  process_party_tmps.py \
  process_parties.py \
  process_quests.py \
  process_info_pages.py \
  process_scripts.py \
  process_mission_tmps.py \
  process_game_menus.py \
  process_simple_triggers.py \
  process_dialogs.py \
  process_global_variables_unused.py \
  process_postfx.py
do
  python3 "$script"
done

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
