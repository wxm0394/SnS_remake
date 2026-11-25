# 03. All 361 SnS Scripts Verdict Table

Summary: {'A_PORT': 5, 'B_HOOK': 30, 'C_ECON_LAB': 8, 'D_OLD_SKIP': 22, 'SAME_LAB': 296}
| Script | In Lab? | Jaccard | SnS Lines | Lab Lines | Class | Verdict |
|---|---|---:|---:|---:|---|---|
| `abort_quest` | yes | 0.42 | 208 | 455 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `activate_deactivate_player_faction` | **NO** | 0.00 | 40 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `add_log_entry` | yes | 0.45 | 71 | 106 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `add_notification_menu` | yes | 0.68 | 18 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `add_tournament_participant` | yes | 0.65 | 12 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `add_troop_to_cur_tableau` | yes | 0.56 | 52 | 83 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `add_troop_to_cur_tableau_for_character` | yes | 0.64 | 38 | 54 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `add_troop_to_cur_tableau_for_inventory` | yes | 0.58 | 41 | 56 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `add_troop_to_cur_tableau_for_party` | yes | 0.63 | 53 | 68 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `agent_get_town_walker_details` | yes | 0.95 | 14 | 13 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `agent_reassign_team` | yes | 0.61 | 34 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `appoint_faction_marshall` | yes | 0.07 | 14 | 104 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `assign_lords_to_empty_centers` | yes | 0.30 | 48 | 187 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `average_trade_good_productions` | yes | 0.48 | 29 | 38 | `C_ECON_LAB` | KEEP LAB (economy) |
| `battle_tactic_apply` | yes | 0.75 | 11 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `battle_tactic_apply_aux` | yes | 0.48 | 58 | 112 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `battle_tactic_init` | yes | 0.42 | 9 | 16 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `battle_tactic_init_aux` | yes | 0.58 | 27 | 31 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `buy_cattle_from_village` | yes | 0.68 | 37 | 44 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_amount_of_cattle_can_be_stolen` | yes | 0.33 | 15 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_battle_advantage` | yes | 0.79 | 32 | 44 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_hero_weekly_net_income_and_add_to_wealth` | yes | 0.40 | 26 | 53 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_main_party_shares` | yes | 0.54 | 17 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_player_faction_wage` | yes | 0.74 | 36 | 38 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_ransom_amount_for_troop` | yes | 0.47 | 35 | 46 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_renown_value` | yes | 0.61 | 25 | 50 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_troop_ai` | yes | 0.25 | 40 | 19 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `calculate_troop_ai_under_command` | **NO** | 0.00 | 14 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `calculate_troop_score_for_center` | yes | 0.70 | 45 | 50 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `calculate_weekly_party_wage` | yes | 0.81 | 16 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cancel_quest` | yes | 0.29 | 20 | 44 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `center_ambiance_sounds` | yes | 0.62 | 54 | 57 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `center_change_trade_good_production` | **NO** | 0.00 | 21 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `center_get_food_consumption` | yes | 0.61 | 14 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `center_get_food_store_limit` | yes | 0.74 | 14 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `center_remove_walker_type_from_walkers` | yes | 0.79 | 10 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `center_set_walker_to_type` | yes | 0.59 | 69 | 71 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_center_get_free_walker` | yes | 0.63 | 21 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_check_color_visibility` | yes | 0.70 | 27 | 30 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_check_enemies_nearby` | yes | 0.71 | 20 | 22 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_check_hero_can_escape_from_player` | yes | 0.43 | 15 | 37 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_create_kingdom_party` | yes | 0.48 | 54 | 134 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `cf_enter_center_location_bandit_check` | yes | 0.75 | 72 | 78 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_faction_get_random_enemy_faction` | yes | 0.74 | 26 | 31 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_faction_get_random_friendly_faction` | yes | 0.73 | 28 | 33 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_first_agent_with_troop_id` | yes | 0.34 | 14 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_random_active_faction_except_player_faction_and_faction` | yes | 0.68 | 25 | 28 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_random_enemy_center` | yes | 0.47 | 27 | 72 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_random_enemy_center_within_range` | yes | 0.64 | 31 | 35 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_random_kingdom_hero_as_lover` | **NO** | 0.00 | 23 | 0 | `A_PORT` | PORT SnS-only script (remapped slots + resolved IDs) |
| `cf_get_random_lord_except_king_with_faction` | yes | 0.78 | 34 | 40 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_random_lord_from_another_faction_in_a_center` | yes | 0.67 | 44 | 49 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_get_random_lord_in_a_center_with_faction` | yes | 0.64 | 36 | 41 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_is_quest_troop` | yes | 0.39 | 17 | 46 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_party_remove_random_regular_troop` | yes | 0.80 | 26 | 28 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_player_has_item_without_modifier` | yes | 0.56 | 18 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_player_kingdom_has_vassals` | **NO** | 0.00 | 12 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `cf_reinforce_party` | yes | 0.67 | 53 | 64 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_town_at_peace_with_faction` | yes | 0.44 | 26 | 37 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_town_at_peace_with_faction_in_trade_route` | yes | 0.27 | 30 | 39 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_town_with_faction` | yes | 0.30 | 24 | 34 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_village_with_faction` | yes | 0.28 | 24 | 36 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_walled_center_with_faction` | yes | 0.38 | 30 | 39 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_walled_center_with_faction_and_less_strength_priority` | yes | 0.32 | 34 | 59 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_select_random_walled_center_with_faction_and_owner_priority_no_siege` | yes | 0.21 | 32 | 72 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_siege_assign_men_to_belfry` | yes | 0.90 | 205 | 208 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_siege_move_belfry` | yes | 0.82 | 73 | 78 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_siege_rotate_belfry_platform` | yes | 0.60 | 10 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_team_get_average_position_of_agents_with_type_to_pos1` | yes | 0.77 | 36 | 39 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_troop_agent_is_alive` | yes | 0.83 | 13 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_troop_check_troop_is_enemy` | yes | 0.16 | 12 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_troop_get_random_enemy_troop_with_occupation` | yes | 0.21 | 27 | 248 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_troop_get_random_leaded_town_or_village_except_center` | yes | 0.67 | 26 | 31 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_troop_get_random_leaded_walled_center_with_less_strength_priority` | yes | 0.54 | 32 | 50 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_troop_is_kingdom_lord` | **NO** | 0.00 | 15 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `cf_turn_windmill_fans` | yes | 0.54 | 12 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `cf_village_recruit_volunteers_cond` | yes | 0.70 | 20 | 59 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_banners_and_chest` | yes | 0.64 | 17 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_center_prosperity` | yes | 0.36 | 23 | 68 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_debt_to_troop` | yes | 0.71 | 13 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_player_honor` | yes | 0.50 | 13 | 42 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_player_party_morale` | yes | 0.65 | 18 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_player_relation_with_center` | yes | 0.68 | 30 | 43 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_player_relation_with_faction` | yes | 0.68 | 21 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_player_relation_with_faction_ex` | yes | 0.78 | 38 | 44 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_player_relation_with_troop` | yes | 0.67 | 38 | 49 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_troop_faction` | yes | 0.21 | 57 | 237 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `change_troop_renown` | yes | 0.60 | 24 | 58 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `check_and_finish_active_army_quests_for_faction` | yes | 0.56 | 32 | 38 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `check_friendly_kills` | yes | 0.46 | 12 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `clear_party_group` | yes | 0.36 | 11 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `collect_friendly_parties` | yes | 0.74 | 11 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `collect_prisoners_from_empty_parties` | yes | 0.62 | 21 | 25 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `combat_music_set_situation_with_culture` | yes | 0.64 | 28 | 31 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `complete_family_relations` | **NO** | 0.00 | 218 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `conclude_quest` | yes | 0.83 | 9 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `consume_food` | yes | 0.59 | 20 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `convert_3d_pos_to_map_pos` | yes | 0.88 | 17 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `count_mission_casualties_from_agents` | yes | 0.27 | 40 | 104 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `count_parties_of_faction_and_party_type` | yes | 0.83 | 15 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `create_cattle_herd` | yes | 0.62 | 27 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `create_fac_6_hero_party` | **NO** | 0.00 | 29 | 0 | `A_PORT` | PORT SnS-only script (remapped slots + resolved IDs) |
| `create_kingdom_hero_party` | yes | 0.41 | 55 | 92 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `create_kingdom_party_if_below_limit` | yes | 0.43 | 18 | 54 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `create_village_farmer_party` | yes | 0.61 | 25 | 53 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `custom_battle_end` | yes | 0.36 | 17 | 56 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `decide_faction_ai` | yes | 0.13 | 503 | 694 | `D_OLD_SKIP` | KEEP LAB (1.174 AI/diplomacy) |
| `decide_kingdom_party_ais` | **NO** | 0.00 | 53 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `describe_center_relation_to_s3` | yes | 0.61 | 11 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `describe_relation_to_s63` | yes | 0.78 | 11 | 13 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `diplomacy_start_peace_between_kingdoms` | yes | 0.36 | 36 | 85 | `D_OLD_SKIP` | KEEP LAB (1.174 AI/diplomacy) |
| `diplomacy_start_war_between_kingdoms` | yes | 0.31 | 39 | 118 | `D_OLD_SKIP` | KEEP LAB (1.174 AI/diplomacy) |
| `do_merchant_town_trade` | yes | 0.29 | 24 | 63 | `C_ECON_LAB` | KEEP LAB (economy) |
| `do_party_center_trade` | yes | 0.31 | 28 | 60 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `draw_banner_to_region` | yes | 0.79 | 223 | 240 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `encounter_calculate_fit` | yes | 0.62 | 23 | 34 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `encounter_init_variables` | yes | 0.32 | 25 | 88 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `end_quest` | yes | 0.62 | 24 | 31 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `end_tournament_fight` | yes | 0.48 | 62 | 67 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `enter_court` | yes | 0.22 | 37 | 184 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `enter_dungeon` | yes | 0.43 | 23 | 61 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `event_hero_taken_prisoner_by_player` | yes | 0.77 | 24 | 27 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `event_kingdom_make_peace_with_kingdom` | yes | 0.23 | 18 | 76 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `event_player_captured_as_prisoner` | yes | 0.46 | 20 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `event_player_defeated_enemy_party` | yes | 0.91 | 23 | 26 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `exchange_prisoners_between_factions` | yes | 0.64 | 36 | 55 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `faction_get_number_of_armies` | yes | 0.68 | 21 | 27 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `faction_recalculate_strength` | yes | 0.37 | 23 | 61 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `fail_quest` | yes | 0.70 | 9 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `fill_tournament_participants_troop` | yes | 0.61 | 66 | 72 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `find_high_ground_around_pos1` | yes | 0.81 | 48 | 59 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `find_rival_from_faction` | **NO** | 0.00 | 43 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `find_travel_location` | yes | 0.67 | 39 | 49 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `finish_quest` | yes | 0.40 | 28 | 37 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_check_prisoner_can_be_sold` | yes | 0.37 | 11 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_context_menu_get_buttons` | yes | 0.31 | 19 | 37 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_event_battle_end` | yes | 0.56 | 86 | 103 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_event_buy_item` | yes | 0.52 | 20 | 34 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_event_context_menu_button_clicked` | yes | 0.35 | 14 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_event_detect_party` | yes | 0.53 | 20 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_event_party_encounter` | yes | 0.38 | 129 | 128 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_event_sell_item` | yes | 0.61 | 20 | 33 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_event_simulate_battle` | yes | 0.35 | 209 | 500 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_event_undetect_party` | yes | 0.41 | 11 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_center_note` | yes | 0.03 | 5 | 75 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_date_text` | yes | 0.27 | 372 | 93 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_get_faction_note` | yes | 0.02 | 5 | 240 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_info_page_note` | yes | 0.05 | 4 | 11 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_item_buy_price_factor` | yes | 0.28 | 22 | 45 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_item_extra_text` | yes | 0.11 | 901 | 67 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_get_item_sell_price_factor` | yes | 0.55 | 24 | 36 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_join_cost` | yes | 0.40 | 22 | 28 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_money_text` | yes | 0.42 | 13 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_party_companion_limit` | yes | 0.56 | 16 | 24 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_get_party_prisoner_limit` | yes | 0.22 | 10 | 16 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_prisoner_price` | yes | 0.40 | 15 | 27 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_quest_note` | yes | 0.08 | 5 | 11 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_skill_modifier_for_troop` | yes | 0.09 | 1292 | 53 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_get_statistics_line` | yes | 0.42 | 26 | 30 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_total_wage` | yes | 0.51 | 15 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_troop_note` | yes | 0.02 | 5 | 273 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_get_troop_wage` | yes | 0.48 | 46 | 59 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `game_on_disembark` | yes | 0.13 | 5 | 9 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_reset_player_party_name` | yes | 0.20 | 6 | 9 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `game_start` | yes | 0.27 | 1171 | 865 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `get_center_faction_relation_including_player` | yes | 0.74 | 13 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_center_ideal_prosperity` | yes | 0.33 | 27 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_closest3_distance_of_enemies_at_pos1` | yes | 0.79 | 55 | 61 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_closest_center` | yes | 0.48 | 13 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_closest_center_of_faction` | yes | 0.60 | 17 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_closest_walled_center` | yes | 0.52 | 13 | 16 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_closest_walled_center_of_faction` | yes | 0.47 | 17 | 43 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_culture_with_party_faction_for_music` | yes | 0.37 | 43 | 21 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `get_custom_banner_charge_type_position_scale_color` | yes | 0.89 | 141 | 146 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_custom_banner_color_from_index` | yes | 0.54 | 52 | 56 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_heroes_attached_to_center` | yes | 0.46 | 13 | 28 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_heroes_attached_to_center_as_prisoner` | yes | 0.29 | 8 | 25 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_heroes_attached_to_center_as_prisoner_aux` | yes | 0.69 | 17 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_heroes_attached_to_center_aux` | yes | 0.69 | 17 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_improvement_details` | yes | 0.95 | 36 | 37 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_information_about_troops_position` | yes | 0.86 | 63 | 67 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_max_skill_of_player_party` | yes | 0.80 | 19 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_name_from_dna_to_s50` | yes | 0.52 | 16 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_next_active_kingdom` | yes | 0.35 | 17 | 39 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_nonempty_party_in_group` | yes | 0.44 | 18 | 25 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_num_tournament_participants` | yes | 0.73 | 10 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_number_of_hero_centers` | yes | 0.21 | 11 | 78 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_number_of_unclaimed_centers_by_player` | yes | 0.43 | 16 | 34 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_percentage_with_randomized_round` | yes | 0.65 | 19 | 23 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_player_party_morale_values` | yes | 0.63 | 48 | 71 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `get_poorest_village_of_faction` | yes | 0.55 | 16 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_prosperity_text_to_s50` | yes | 0.86 | 22 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_random_custom_banner` | yes | 0.78 | 51 | 54 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_random_melee_training_weapon` | yes | 0.52 | 19 | 22 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_random_quest` | **NO** | 0.00 | 785 | 0 | `A_PORT` | PORT SnS-only script (remapped slots + resolved IDs) |
| `get_random_tournament_participant` | yes | 0.74 | 18 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_random_tournament_team_amount_and_size` | yes | 0.79 | 37 | 40 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_relation_between_parties` | yes | 0.74 | 15 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_relevant_comment_for_log_entry` | yes | 0.54 | 939 | 1388 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `get_relevant_comment_to_s42` | yes | 0.40 | 92 | 135 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `get_rumor_to_s61` | yes | 0.73 | 102 | 104 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_stack_with_rank` | yes | 0.35 | 22 | 33 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_trade_penalty` | yes | 0.38 | 42 | 81 | `C_ECON_LAB` | KEEP LAB (economy) |
| `get_troop_attached_party` | yes | 0.58 | 12 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_troop_custom_banner_num_positionings` | yes | 0.33 | 19 | 33 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_troop_item_amount` | yes | 0.74 | 14 | 16 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_troop_priority_point_for_tournament` | yes | 0.55 | 31 | 33 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `get_win_amount_for_tournament_bet` | yes | 0.61 | 27 | 30 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `give_center_to_faction` | yes | 0.62 | 42 | 73 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `give_center_to_faction_aux` | yes | 0.37 | 30 | 45 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `give_center_to_lord` | yes | 0.21 | 80 | 301 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `hire_men_to_kingdom_hero_party` | yes | 0.53 | 66 | 106 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `inflict_casualties_to_party` | yes | 0.38 | 42 | 51 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `init_ai_calculation` | yes | 0.36 | 23 | 36 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `init_companion_vassal_slots` | **NO** | 0.00 | 12 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `init_town_agent` | yes | 0.54 | 36 | 38 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `init_town_walker_agents` | yes | 0.46 | 18 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `init_town_walkers` | yes | 0.86 | 13 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `initialize_npcs` | yes | 0.40 | 344 | 309 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `kill_cattle_from_herd` | yes | 0.54 | 16 | 28 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `kingdom_hero_decide_next_ai_state` | **NO** | 0.00 | 474 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `kingdom_hero_decide_next_ai_state_follow_or_not` | **NO** | 0.00 | 254 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `let_nearby_parties_join_current_battle` | yes | 0.47 | 74 | 144 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `lift_siege` | yes | 0.69 | 17 | 22 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `loot_player_items` | yes | 0.47 | 47 | 57 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `lord_comment_to_s43` | yes | 0.18 | 9 | 34 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `make_kingdom_hostile_to_player` | yes | 0.65 | 13 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `map_get_random_position_around_position_within_range` | yes | 0.63 | 15 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `move_members_with_ratio` | yes | 0.59 | 26 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `music_set_situation_with_culture` | yes | 0.77 | 50 | 60 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `normalize_trade_good_productions` | yes | 0.55 | 28 | 30 | `C_ECON_LAB` | KEEP LAB (economy) |
| `npc_get_troop_wage` | yes | 0.84 | 18 | 20 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `npc_morale` | yes | 0.60 | 71 | 90 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `objectionable_action` | yes | 0.64 | 73 | 86 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `offer_ransom_amount_to_player_for_prisoners_in_party` | yes | 0.73 | 26 | 29 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `order_best_besieger_party_to_guard_center` | yes | 0.51 | 40 | 48 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_add_party` | yes | 0.32 | 8 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_add_party_companions` | yes | 0.51 | 16 | 22 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_add_party_prisoners` | yes | 0.48 | 14 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_calculate_and_set_nearby_friend_strength` | **NO** | 0.00 | 44 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `party_calculate_loot` | yes | 0.68 | 98 | 106 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_calculate_regular_strength` | yes | 0.74 | 20 | 28 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_calculate_strength` | yes | 0.70 | 32 | 39 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_copy` | yes | 0.32 | 9 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_count_fit_for_battle` | yes | 0.52 | 23 | 29 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_count_fit_regulars` | yes | 0.58 | 15 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_count_members_with_full_health` | yes | 0.44 | 26 | 64 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_decide_next_ai_state_under_command` | **NO** | 0.00 | 58 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `party_get_ideal_size` | yes | 0.36 | 29 | 63 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_give_xp_and_gold` | yes | 0.66 | 45 | 58 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `party_prisoners_add_party_companions` | yes | 0.48 | 14 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_prisoners_add_party_prisoners` | yes | 0.48 | 14 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_remove_all_companions` | yes | 0.16 | 13 | 80 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_remove_all_prisoners` | yes | 0.46 | 13 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_set_ai_state` | yes | 0.30 | 127 | 305 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_wound_all_members` | yes | 0.60 | 6 | 11 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `party_wound_all_members_aux` | yes | 0.93 | 21 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `place_player_banner_near_inventory` | yes | 0.69 | 38 | 50 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `place_player_banner_near_inventory_bms` | yes | 0.42 | 9 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `play_victorious_sound` | yes | 0.13 | 5 | 10 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `player_join_faction` | yes | 0.34 | 42 | 122 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `player_leave_faction` | yes | 0.31 | 38 | 88 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `post_battle_personality_clash_check` | yes | 0.75 | 37 | 73 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `print_casualties_to_s0` | yes | 0.44 | 78 | 162 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `print_party_members` | yes | 0.59 | 26 | 30 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `print_troop_owned_centers_in_numbers_to_s0` | yes | 0.79 | 57 | 60 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `process_alarms` | yes | 0.22 | 48 | 212 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `process_hero_ai` | yes | 0.57 | 176 | 138 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `process_kingdom_parties_ai` | yes | 0.36 | 11 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `process_sieges` | yes | 0.42 | 68 | 100 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `process_village_raids` | yes | 0.44 | 99 | 164 | `C_ECON_LAB` | KEEP LAB (economy) |
| `randomly_make_prisoner_heroes_escape_from_party` | yes | 0.79 | 44 | 47 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `randomly_start_war_peace` | **NO** | 0.00 | 163 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `rebellion_arguments` | yes | 0.14 | 115 | 341 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `recalculate_ai_for_troop` | **NO** | 0.00 | 8 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `recalculate_ais` | yes | 0.44 | 17 | 22 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `recruit_troop_as_companion` | yes | 0.40 | 11 | 35 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `reduce_companion_morale_for_clash` | yes | 0.69 | 23 | 29 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `refresh_village_defenders` | yes | 0.43 | 11 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `refresh_village_merchant_inventory` | yes | 0.44 | 34 | 61 | `C_ECON_LAB` | KEEP LAB (economy) |
| `remove_cattles_if_herd_is_close_to_party` | yes | 0.63 | 40 | 55 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `remove_fit_party_member_from_stack_selection` | yes | 0.60 | 29 | 36 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `remove_random_fit_party_member_from_stack_selection` | yes | 0.70 | 16 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `remove_siege_objects` | yes | 0.74 | 22 | 30 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `remove_tournament_participants_randomly` | yes | 0.76 | 30 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `remove_troop_from_prison` | yes | 0.39 | 16 | 26 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `report_quest_troop_positions` | yes | 0.83 | 11 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `retire_companion` | yes | 0.50 | 13 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `round_value` | yes | 0.65 | 26 | 30 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `search_troop_prisoner_of_party` | yes | 0.52 | 15 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `select_battle_tactic` | yes | 0.56 | 32 | 40 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `select_battle_tactic_aux` | yes | 0.51 | 44 | 71 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `select_faction_marshall` | yes | 0.38 | 112 | 191 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `set_items_for_tournament` | yes | 0.64 | 172 | 104 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `set_parties_around_player_ignore_player` | yes | 0.59 | 12 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `set_player_relation_with_faction` | yes | 0.43 | 9 | 16 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `set_town_walker_destination` | yes | 0.66 | 76 | 78 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `set_trade_route_between_centers` | yes | 0.48 | 32 | 61 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `setup_party_meeting` | yes | 0.45 | 17 | 22 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `setup_random_scene` | yes | 0.51 | 32 | 41 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `setup_talk_info` | yes | 0.80 | 13 | 15 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `setup_talk_info_companions` | yes | 0.74 | 14 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `setup_troop_meeting` | yes | 0.37 | 13 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `shield_item_set_banner` | yes | 0.10 | 80 | 13 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `shuffle_troop_slots` | yes | 0.26 | 14 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `siege_init_ai_and_belfry` | yes | 0.61 | 53 | 67 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `siege_move_archers_to_archer_positions` | yes | 0.59 | 49 | 56 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `simulate_battle_with_agents_aux` | yes | 0.68 | 103 | 116 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `simulate_retreat` | yes | 0.71 | 98 | 118 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `sort_tournament_participant_troops` | yes | 0.80 | 18 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `spawn_bandits` | yes | 0.34 | 82 | 196 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `start_kingdom_counsel_conversation` | **NO** | 0.00 | 44 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `start_quest` | yes | 0.63 | 31 | 51 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `stay_captive_for_hours` | yes | 0.59 | 10 | 13 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `store_average_center_value_per_faction` | **NO** | 0.00 | 16 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `store_movement_order_name_to_s1` | yes | 0.87 | 34 | 36 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `store_riding_order_name_to_s1` | yes | 0.81 | 19 | 21 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `store_weapon_usage_order_name_to_s1` | yes | 0.82 | 27 | 29 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `succeed_quest` | yes | 0.84 | 9 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `team_get_average_position_of_enemies` | yes | 0.63 | 31 | 46 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `team_get_class_percentages` | yes | 0.78 | 50 | 57 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `team_give_order_from_order_panel` | yes | 0.47 | 37 | 89 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `tick_town_walkers` | yes | 0.65 | 26 | 29 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `tournament_place_bet` | yes | 0.79 | 14 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `town_init_doors` | yes | 0.72 | 53 | 55 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `troop_add_gold` | yes | 0.60 | 11 | 13 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `troop_count_number_of_enemy_troops` | **NO** | 0.00 | 11 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `troop_get_leaded_center_with_index` | yes | 0.62 | 16 | 19 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `troop_get_player_relation` | yes | 0.71 | 33 | 37 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `troop_write_family_relations_to_s1` | yes | 0.08 | 41 | 12 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `troop_write_owned_centers_to_s2` | yes | 0.97 | 33 | 36 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_agent_position_on_map` | yes | 0.61 | 61 | 85 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_all_notes` | yes | 0.47 | 16 | 20 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_booksellers` | yes | 0.38 | 18 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_center_notes` | yes | 0.88 | 64 | 68 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_center_recon_notes` | yes | 0.77 | 16 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_companion_candidates_in_taverns` | yes | 0.63 | 20 | 32 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_faction_notes` | yes | 0.43 | 95 | 196 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `update_faction_traveler_notes` | yes | 0.87 | 15 | 18 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_mercenary_units_of_towns` | yes | 0.50 | 10 | 12 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_npc_volunteer_troops_in_village` | yes | 0.81 | 27 | 33 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_order_flags_on_map` | yes | 0.73 | 68 | 42 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_order_panel` | yes | 0.22 | 75 | 193 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `update_order_panel_checked_classes` | yes | 0.20 | 36 | 117 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_order_panel_statistics_and_map` | yes | 0.34 | 189 | 252 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_party_creation_random_limits` | yes | 0.75 | 10 | 14 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_ransom_brokers` | yes | 0.46 | 12 | 16 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_tavern_minstels` | **NO** | 0.00 | 11 | 0 | `A_PORT` | PORT SnS-only script (remapped slots + resolved IDs) |
| `update_tavern_travelers` | **NO** | 0.00 | 20 | 0 | `A_PORT` | PORT SnS-only script (remapped slots + resolved IDs) |
| `update_trade_good_price_for_party` | yes | 0.24 | 32 | 104 | `C_ECON_LAB` | KEEP LAB (economy) |
| `update_trade_good_prices` | yes | 0.17 | 9 | 54 | `C_ECON_LAB` | KEEP LAB (economy) |
| `update_troop_location_notes` | yes | 0.71 | 19 | 24 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_troop_notes` | yes | 0.62 | 96 | 137 | `B_HOOK` | LAB BASE + `sns_*` hook / surgical merge |
| `update_village_market_towns` | yes | 0.53 | 19 | 40 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_villages_infested_by_bandits` | yes | 0.58 | 56 | 67 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `update_volunteer_troops_in_village` | yes | 0.71 | 39 | 54 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `upgrade_hero_party` | yes | 0.50 | 7 | 10 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `village_recruit_volunteers_recruit` | yes | 0.67 | 15 | 17 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `village_set_state` | yes | 0.23 | 23 | 61 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
| `write_family_relation_as_s3s_s2_to_s4` | **NO** | 0.00 | 56 | 0 | `D_OLD_SKIP` | SKIP (1.011 AI/diplomacy/family/economy; use Lab) |
| `write_fit_party_members_to_stack_selection` | yes | 0.65 | 36 | 43 | `SAME_LAB` | KEEP LAB (near-identical or 1.174 upgraded) |
