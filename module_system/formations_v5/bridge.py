"""Pure Python-3 merger bridge for Motomataru Formations AI v5 (zero modmerger dependency)."""
from header_operations import *
from header_mission_templates import mtf_battle_mode


def _merge_unique(target_list, add_list):
    existing = {x[0] for x in target_list if isinstance(x, (list, tuple)) and len(x) > 0}
    for item in add_list:
        if item[0] not in existing:
            target_list.append(item)
            existing.add(item[0])


def merge_strings(orig_strings):
    from formations_v5.formations_strings_wb import formations_strings
    _merge_unique(orig_strings, formations_strings)


def merge_meshes(orig_meshes):
    from formations_v5.formations_meshes_wb import formations_meshes
    _merge_unique(orig_meshes, formations_meshes)


def merge_troops(orig_troops):
    from formations_v5.formations_troops import troops as f_troops
    _merge_unique(orig_troops, f_troops)


def merge_presentations(orig_presentations):
    from formations_v5.formations_presentations_wb import formations_presentations
    _merge_unique(orig_presentations, formations_presentations)


def merge_scripts(orig_scripts):
    from formations_v5.formations_scripts_wb import scripts_rename
    from formations_v5.formAI_scripts_wb import formAI_scripts
    from formations_v5.tld_tactics_wb import tld_tactics_scripts
    from formations_v5.tld_morale_wb import tld_morale_scripts

    # 1. Rename native battle_tactic_init_aux / apply_aux so Formations wrapper can delegate
    for i, sc in enumerate(orig_scripts):
        if sc[0] == "battle_tactic_init_aux":
            orig_scripts[i] = ("orig_battle_tactic_init_aux", sc[1])
        elif sc[0] == "battle_tactic_apply_aux":
            orig_scripts[i] = ("orig_battle_tactic_apply_aux", sc[1])
        elif sc[0] == "team_give_order_from_order_panel":
            ops = list(sc[1])
            ops.append((call_script, "script_player_order_formations", ":order"))
            orig_scripts[i] = (sc[0], ops)
        elif sc[0] == "game_start":
            ops = list(sc[1])
            ops.append((assign, "$first_time", 0))
            ops.append((assign, "$tld_option_morale", 1))
            ops.append((assign, "$field_ai_archer_aim", 1))
            ops.append((assign, "$field_ai_lord", 1))
            ops.append((assign, "$batching_check_period", 1000))
            orig_scripts[i] = (sc[0], ops)
        elif sc[0] == "decide_run_away_or_not":
            # Hand over battlefield routing completely to TLD Morale & Cohesion system (prevents double-routing conflicts)
            orig_scripts[i] = (sc[0], [
                (store_script_param, ":unused_agent", 1),
                (store_script_param, ":unused_time", 2),
            ])
        elif sc[0] == "apply_effect_of_other_people_on_courage_scores":
            # Dead Native O(N^2) courage loop (slot_agent_courage_score is never read once decide_run_away_or_not is replaced)
            orig_scripts[i] = (sc[0], [])
        elif sc[0] == "apply_death_effect_on_courage_scores":
            # Dead Native O(2N)-per-death courage loop (slot_agent_courage_score is never read once TLD Morale owns routing)
            orig_scripts[i] = (sc[0], [
                (store_script_param, ":unused_dead", 1),
                (store_script_param, ":unused_killer", 2),
            ])
        elif sc[0] in ("select_battle_tactic", "battle_tactic_init", "battle_tactic_apply"):
            # FormAI v5 replaces native dumb battle_tactic scripts cleanly
            orig_scripts[i] = (sc[0], [])

    _merge_unique(orig_scripts, scripts_rename)
    _merge_unique(orig_scripts, formAI_scripts)
    _merge_unique(orig_scripts, tld_tactics_scripts)
    _merge_unique(orig_scripts, tld_morale_scripts)


def merge_mission_templates(orig_mission_templates):
    from formations_v5.formations_mission_templates_wb import (
        utility_triggers,
        battle_panel_triggers,
        extended_battle_menu,
        common_division_data,
        division_order_processing,
        real_deployment,
        formations_triggers,
    )
    from formations_v5.formAI_mission_templates_wb import AI_triggers
    from formations_v5.tld_tactics_wb import tld_tactics_triggers
    from formations_v5.tld_morale_wb import tld_morale_triggers

    # CRITICAL FIX: Only inject field-battle Formations v5 & Real Deployment into OPEN-FIELD templates!
    # NEVER inject real_deployment, division_order_processing, or formations_triggers into siege templates
    # (quick_battle_siege, castle_attack_walls_*, besiege_inner_battle_*), otherwise real_deployment and
    # field wedge/rank formations pull castle defenders off the walls into the inner courtyard!
    field_formations_mt_names = {
        "lead_charge",
        "quick_battle_battle",
        "test_battle_01",
        "village_attack_bandits",
        "village_raid",
        "bandit_lair",
        "alley_fight",
        "back_alley_kill_local_merchant",
        "back_alley_revolt",
        "sneak_caught_fight",
        "lab_skirmish",
    }
    ai_mt_names = {"lead_charge", "quick_battle_battle", "test_battle_01"}
    siege_morale_mt_names = {
        "quick_battle_siege",
        "quick_battle_siege_offense",
        "castle_attack_walls_defenders_sally",
        "castle_attack_walls_belfry",
        "castle_attack_walls_ladder",
        "besiege_inner_battle_castle",
        "besiege_inner_battle_town_center",
    }

    for idx, mt in enumerate(orig_mission_templates):
        mt_name = mt[0]
        mt_flags = mt[1]
        if not (mt_flags & mtf_battle_mode):
            continue
        trigs = list(mt[5])

        if mt_name in field_formations_mt_names:
            # Replace native prsnt_battle trigger with formations battle_panel_triggers where present
            has_panel = False
            new_trigs = []
            for tr in trigs:
                if isinstance(tr, tuple) and len(tr) == 5:
                    conseq = tr[4]
                    if any(isinstance(op, tuple) and len(op) >= 2 and op[0] == start_presentation and op[1] == "prsnt_battle" for op in conseq):
                        new_conseq = [op for op in conseq if not (isinstance(op, tuple) and len(op) >= 2 and op[0] == start_presentation and op[1] == "prsnt_battle")]
                        new_trigs.append((tr[0], tr[1], tr[2], tr[3], new_conseq))
                        has_panel = True
                        continue
                new_trigs.append(tr)
            if has_panel:
                new_trigs.extend(battle_panel_triggers)

            new_trigs.extend(utility_triggers)
            new_trigs.extend(extended_battle_menu)
            new_trigs.extend(common_division_data)
            new_trigs.extend(division_order_processing)
            new_trigs.extend(real_deployment)
            new_trigs.extend(formations_triggers)
            if mt_name in ai_mt_names:
                new_trigs.extend(AI_triggers)
                new_trigs.extend(tld_tactics_triggers)
                new_trigs.extend(tld_morale_triggers)
            orig_mission_templates[idx] = (mt[0], mt[1], mt[2], mt[3], mt[4], new_trigs)
        elif mt_name in siege_morale_mt_names:
            trigs.extend(utility_triggers)
            trigs.extend(tld_morale_triggers)
            orig_mission_templates[idx] = (mt[0], mt[1], mt[2], mt[3], mt[4], trigs)
