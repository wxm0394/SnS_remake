---
name: roo-warband-dispatcher
description: ---
name: roo-warband-dispatcher
description: Task router and strict guardrails for low-context agents modifying Warband modules (SnS_Gothic_Lab). Always load this first before touching Warband files.
---

# Warband Low-Context Dispatcher

## Hard Prohibitions (NEVER BREAK)
1. NEVER read full `module_items.py`, `module_scripts.py`, `module_scenes.py`, `item_kinds1.txt`, or `scenes.txt` (they are 1,000–50,000+ lines). Use `rg -n` or targeted Python scripts only.
2. NEVER write binary BRF or SCO parsers from scratch. Always import `/home/wxm/Downloads/blender_warband_sco.py` (`_R`, `parse_brf`, `BRF_WB_TANGENT_SPACE`) and helpers from `/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab/tools/`.
3. NEVER modify `.txt` files directly for items, scenes, or scene_props when `module_system/` exists—always edit `module_system/*.py` then run `build_lab.sh`.
4. NEVER overwrite existing Native/SnS `spr_*` definitions when importing conflicting props from another mod; always alias them with a prefix (`sp
---

# Roo Warband Dispatcher

## Instructions

Add your skill instructions here.
