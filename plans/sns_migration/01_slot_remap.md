# 01. SnS -> SnS_remake Slot Remap Table (incl. `formations_v5`)

Safe start bases (strictly above Lab `module_constants.py` + `formations_v5` max):
- `troop >= 200` (Lab max 161)
- `party >= 700` (Lab max 500 + 92 goods = 592; reserve 500..699)
- `faction >= 250` (formations_v5 occupies 200..227)
- `item >= 110` (formations_v5 occupies 90; `110` reserved for `slot_item_sns_group`)
- `agent >= 80` (formations_v5 occupies 50..64)
- `team >= 350` (formations_v5 occupies 1..320)

| SnS Slot | Obj Type | SnS ID | Collides in Lab? | Refs in SnS | Action | New Lab ID |
|---|---|---:|---|---:|---|---:|
| `slot_agent_initial_entry_point` | agent | 0 | no | 4 (scripts/scripts_04_town_quests.py(4)) | REMAP | **80** |
| `slot_town_belongs_to_kingdom` | party | 6 | YES | 0 () | REMAP | **700** |
| `slot_village_land_quality` | party | 44 | no | 2 (scripts/scripts_01_game_hooks.py(1), scripts/scripts_05_companions_notes.py(1)) | REMAP | **701** |
| `slot_troop_loyalty` | troop | 15 | no | 3 (scripts/scripts_01_game_hooks.py(2), scripts/scripts_05_companions_notes.py(1)) | REMAP | **200** |
| `slot_troop_family_begin` | troop | 30 | YES | 3 (scripts/scripts_03_combat_ai.py(3)) | REMAP | **201** |
| `slot_troop_daughter` | troop | 33 | YES | 17 (dialogs/dialogs_04_lords_quests.py(1), scripts/scripts_01_game_hooks.py(1), scripts/scripts_02_world_economy.py(1), scripts/scripts_03_combat_ai.py(14)) | REMAP | **202** |
| `slot_troop_son` | troop | 34 | YES | 15 (scripts/scripts_01_game_hooks.py(1), scripts/scripts_03_combat_ai.py(14)) | REMAP | **203** |
| `slot_troop_sibling` | troop | 35 | YES | 12 (scripts/scripts_01_game_hooks.py(1), scripts/scripts_03_combat_ai.py(11)) | REMAP | **204** |
| `slot_troop_family_end` | troop | 36 | YES | 2 (scripts/scripts_03_combat_ai.py(2)) | REMAP | **205** |
| `slot_troop_lover` | troop | 36 | YES | 5 (scripts/scripts_01_game_hooks.py(3), scripts/scripts_02_world_economy.py(2)) | REMAP | **205** |
| `slot_troop_enemies_begin` | troop | 40 | no | 13 (dialogs/dialogs_05_ladies_town_bandits.py(1), scripts/scripts_01_game_hooks.py(8), scripts/scripts_02_world_economy.py(2), scripts/scripts_03_combat_ai.py(2)) | REMAP | **206** |
| `slot_troop_enemy_1` | troop | 40 | no | 2 (dialogs/dialogs_05_ladies_town_bandits.py(2)) | REMAP | **206** |
| `slot_troop_enemy_2` | troop | 41 | no | 0 () | REMAP (unused) | **207** |
| `slot_troop_enemy_3` | troop | 42 | no | 0 () | REMAP (unused) | **208** |
| `slot_troop_enemy_4` | troop | 43 | no | 0 () | REMAP (unused) | **209** |
| `slot_troop_enemy_5` | troop | 44 | no | 0 () | REMAP (unused) | **210** |
| `slot_troop_enemies_end` | troop | 45 | YES | 10 (scripts/scripts_01_game_hooks.py(6), scripts/scripts_02_world_economy.py(2), scripts/scripts_03_combat_ai.py(2)) | REMAP | **211** |
| `slot_troop_honorable` | troop | 50 | YES | 0 () | REMAP | **212** |
| `slot_troop_readiness_to_join_army` | troop | 57 | no | 5 (module_simple_triggers.py(2), scripts/scripts_01_game_hooks.py(1), scripts/scripts_02_world_economy.py(1), scripts/scripts_05_companions_notes.py(1)) | REMAP | **213** |
| `slot_troop_readiness_to_follow_orders` | troop | 58 | no | 7 (dialogs/dialogs_04_lords_quests.py(2), module_simple_triggers.py(2), scripts/scripts_01_game_hooks.py(1), scripts/scripts_03_combat_ai.py(1)) | REMAP | **214** |
| `slot_troop_support_base` | troop | 141 | YES | 8 (dialogs/dialogs_04_lords_quests.py(2), scripts/scripts_05_companions_notes.py(6)) | REMAP | **215** |
| `slot_troop_sns_khanfist_dropped` | troop | 142 | YES | 4 (module_mission_templates.py(2), scripts/scripts_02_world_economy.py(2)) | REMAP | **216** |
| `slot_troop_sns_hadesrobe_dropped` | troop | 143 | YES | 4 (module_mission_templates.py(2), scripts/scripts_02_world_economy.py(2)) | REMAP | **217** |
| `slot_troop_sns_infinitystone_dropped` | troop | 144 | YES | 4 (module_mission_templates.py(2), scripts/scripts_02_world_economy.py(2)) | REMAP | **218** |
| `slot_troop_sns_mummydagger_dropped` | troop | 145 | YES | 4 (module_mission_templates.py(2), scripts/scripts_02_world_economy.py(2)) | REMAP | **219** |

## Same-Name Different-Value Slots (Use Lab value automatically by symbol name)

| Slot Name | Obj Type | SnS ID | Lab ID | Source |
|---|---|---:|---:|---|
| `slot_center_faction_when_oath_renounced` | party | 155 | 159 | `module_constants.py` |
| `slot_center_has_bandits` | party | 149 | 155 | `module_constants.py` |
| `slot_faction_ai_last_offensive_time` | faction | 6 | 95 | `module_constants.py` |
| `slot_faction_ai_offensive_max_followers` | faction | 8 | 9 | `module_constants.py` |
| `slot_faction_culture` | faction | 9 | 10 | `module_constants.py` |
| `slot_faction_leader` | faction | 10 | 11 | `module_constants.py` |
| `slot_faction_marshall` | faction | 7 | 8 | `module_constants.py` |
| `slot_town_has_tournament` | party | 150 | 156 | `module_constants.py` |
| `slot_town_tournament_max_team_size` | party | 152 | 158 | `module_constants.py` |
| `slot_town_tournament_max_teams` | party | 151 | 157 | `module_constants.py` |
| `slot_town_trade_good_productions_begin` | party | 205 | 500 | `module_constants.py` |
| `slot_troop_discussed_rebellion` | troop | 140 | 78 | `module_constants.py` |
| `slot_troop_payment_request` | troop | 132 | 141 | `module_constants.py` |
| `slot_troop_present_at_event` | troop | 19 | 9 | `module_constants.py` |
| `slot_troop_strings_end` | troop | 131 | 141 | `module_constants.py` |
| `slot_village_number_of_cattle` | party | 45 | 205 | `module_constants.py` |
