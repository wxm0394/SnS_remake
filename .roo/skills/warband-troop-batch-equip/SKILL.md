---
name: warband-troop-batch-equip
description: Safe batch re-equipping and renaming of SnS_Gothic_Lab (and portable SolidAndShade_Rebuilt) troops using tools/batch_equip_troops.py. Keeps all original Calradia item IDs intact (safe for scenes/quests/NPCs), supports soldier renaming + Rebuilt portability checks, prevents 1866-crossbow ammo mismatch, missing-mesh items, and module_troops.py syntax corruption.
Warband Batch Troop Re-Equip & Rename Workflow (Roo-Safe)
Architectural Strategy (READ FIRST)
NEVER mutate or overwrite original Calradia medieval itm_* IDs in-place (module_items.py)!
All 259 .sco scene props/displays (ot == 2), troops_02_heroes_lords.py, troops_03_npcs_centers.py, tavern/arena setups, and scripts depend on original itm_* semantics.
Instead, keep original itm_* IDs intact and assign the 851 imported new items (itm_inns_*, itm_wf_*, itm_steam_*, itm_gothic_hv_*, itm_ve_*, itm_dac_*, itm_dz_*, itm_whn_*) to troops via JSON loadout specs in tools/loadouts/<faction>.json.
Both old and new item
modeSlugs:
  - code
---

# Warband Troop Batch Equip

## Instructions

Add your skill instructions here.
