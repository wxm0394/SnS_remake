#!/usr/bin/env python3
"""
Phase 2 (K4 Fac_Kingdom_4): Overhaul Nord regular troop tree + guards/deserters/sea_raiders
for SnS_Gothic_Lab.

Theme: 19c Deep-Sea Whaling & Whale-Oil Monopoly x Poe's Grampus x Innsmouth Blood-Pact x Siebe-Gorman Brass Diving Titans.
Strict Rules Enforced:
  1. ZERO mounted troops / ZERO horses on K4 combat roster.
  2. ZERO overlap with K1 (Swadia), K2 (Vaegir), or K3 (Khergit) regular + NPC specs.
  3. ZERO K1-occupied items (inns_pc_mlk_gasmask_black, inns_pc_mlk_diving_boots, etc.) or forbidden pickaxes.
  4. Strict ti_on_agent_spawn splits:
       - T3/T4 infantry: 65% shield+melee line, 35% throwing harpoons (shield stripped so AI throws cleanly).
       - T4/T5 infantry: 15% Innsmouth blood-pact mutant armor/helm variants (diver_skaab / dagon_fanatic).
       - T5/T6 elite infantry: 50% heavy round shield + 1H boarding axe/cleaver, 50% 2H anchor greataxe / icebreaker pick / depth guard axe.
       - T3-R/T4-R ranged: pure blunderbuss / harpoon-gun + melee backup ONLY (zero throwing harpoons).
"""

import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_PATH = os.path.join(LAB_DIR, "tools", "nord_overhaul_spec.json")
CNS_TROOPS = os.path.join(LAB_DIR, "languages", "cns", "troops.csv")


def collect_used_items(spec_path):
    if not os.path.exists(spec_path):
        return set()
    data = json.load(open(spec_path, "r", encoding="utf-8"))
    used = set()

    def rec(obj):
        if isinstance(obj, dict):
            for v in obj.values():
                rec(v)
        elif isinstance(obj, list):
            for x in obj:
                if isinstance(x, str) and x.startswith("itm_"):
                    used.add(x)
                else:
                    rec(x)

    rec(data)
    return used


def build_spec():
    troops = {
        "nord_recruit": {
            "name": "Blackport Dock-Hauler",
            "plural": "Blackport Dock-Haulers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 4,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "ranged"],
            "wp_expr": "wp_one_handed(70) | wp_two_handed(70) | wp_polearm(70) | wp_throwing(70)",
            "items": [
                "itm_inns_bw_tavern_apron",
                "itm_leather_apron",
                "itm_k4_wh_dockworker_cap",
                "itm_k4_wh_mariner_hat_a",
                "itm_k4_wh_wader_boots_dark",
                "itm_k4_wh_plank_buckler",
                "itm_inns_bw_butchering_knife",
                "itm_inns_bw_hand_saw",
                "itm_inns_bw_shovel",
            ],
        },
        "nord_footman": {
            "name": "Rubber-Apron Flenser",
            "plural": "Rubber-Apron Flensers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 9,
            "guarantee": ["boots", "armor", "helmet", "shield"],
            "clear_guarantee": ["horse", "gloves", "ranged"],
            "wp_expr": "wp_one_handed(90) | wp_two_handed(90) | wp_polearm(90) | wp_throwing(85)",
            "items": [
                "itm_inns_bw_fisher",
                "itm_k4_wh_oilskin_apron_dark",
                "itm_k4_wh_oilskin_apron_yellow",
                "itm_k4_wh_mariner_hat_a",
                "itm_k4_wh_dockworker_cap",
                "itm_inns_bw_gas_mask_brown_01",
                "itm_k4_wh_wader_boots_dark",
                "itm_k4_wh_wader_boots_russet",
                "itm_k4_wh_plank_buckler",
                "itm_inns_pc_cb_knight_shield",
                "itm_k4_wh_whaler_butcher_cleaver",
                "itm_inns_bw_cleaver",
                "itm_inns_bw_hand_saw",
            ],
        },
        "nord_trained_footman": {
            "name": "Innsmouth Oilskin Seaman",
            "plural": "Innsmouth Oilskin Seamen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(115) | wp_two_handed(115) | wp_polearm(115) | wp_throwing(105)",
            # Default 65% shield+melee line; 35% swapped at spawn to itm_lab_harpoon_throwing (shield stripped)
            "items": [
                "itm_inns_bw_fisher_2",
                "itm_inns_bw_fisher_3",
                "itm_k4_wh_oilskin_apron_dark",
                "itm_k4_wh_oilskin_apron_yellow",
                "itm_k4_wh_mariner_hat_b",
                "itm_inns_pc_mlk_gasmask",
                "itm_inns_bw_gas_mask_ww_e",
                "itm_inns_pc_mlk_helmet_skull",
                "itm_inns_pc_corsair_gloves",
                "itm_k4_wh_wader_boots_russet",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_inns_pc_cb_knight_shield",
                "itm_k4_wh_hull_plank_shield",
                "itm_k4_wh_whaler_butcher_cleaver",
                "itm_k4_wh_boarding_pick_1h",
                "itm_inns_bw_monkeywrench",
                "itm_test_harpoon",
            ],
        },
        "nord_warrior": {
            "name": "Grampus Icebreaker Boarder",
            "plural": "Grampus Icebreaker Boarders",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 19,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(140) | wp_two_handed(140) | wp_polearm(135) | wp_throwing(125)",
            # 15% mutant armor/fanatic variant + 35% harpoon-thrower split handled in common_enforce_nord_kits
            "items": [
                "itm_k4_wh_abyssal_guardian_mail",
                "itm_inns_pc_mlk_coat_br",
                "itm_inns_be_pru_torso_infantry9",
                "itm_inns_pc_mlk_gasmask_adv",
                "itm_inns_pc_mlk_gasmask",
                "itm_k4_wh_nautilus_helm",
                "itm_inns_pc_mlk_helmet_skull",
                "itm_inns_pc_corsair_gloves",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_wader_boots_russet",
                "itm_k4_wh_hull_plank_shield",
                "itm_k4_wh_iron_bulwark_shield",
                "itm_k4_wh_abyssal_axe",
                "itm_k4_wh_boarding_pick_1h",
                "itm_k4_wh_flensing_pick_long",
            ],
        },
        "nord_veteran": {
            "name": "Dunwall Hydro-Pressure Guard",
            "plural": "Dunwall Hydro-Pressure Guards",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(165) | wp_two_handed(165) | wp_polearm(160) | wp_throwing(135)",
            # 50% shield+1H frontline (default), 50% 2H icebreaker_pick_2h / vampire_bardiche_dg; 15% skaab mutant variant
            "items": [
                "itm_inns_pc_mlk_div_armor_vangard",
                "itm_inns_pc_mlk_div_armor_hv_vangard",
                "itm_inns_pc_mlk_div_helm_horned",
                "itm_inns_pc_mlk_div_helm_div",
                "itm_k4_wh_hazard_helmet",
                "itm_k4_wh_diving_gloves",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_black_boiler_shield",
                "itm_inns_pc_cb_paladin_shield",
                "itm_k4_wh_abyssal_axe",
                "itm_k4_wh_boarding_pick_1h",
            ],
        },
        "nord_champion": {
            "name": "Abyssal Brass Diving Titan",
            "plural": "Abyssal Brass Diving Titans",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 28,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(195) | wp_two_handed(200) | wp_polearm(190) | wp_throwing(145)",
            # 50% shield+1H juggernaut (default), 50% anchor_greataxe / icebreaker_pick_2h at spawn
            "items": [
                "itm_k4_wh_diving_suit",
                "itm_k4_wh_abyssal_knight_plate",
                "itm_k4_wh_diving_helmet",
                "itm_k4_wh_hazard_helmet",
                "itm_k4_wh_abyssal_helm_b",
                "itm_k4_wh_diving_gloves",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_cthulhu_shield",
                "itm_k4_wh_black_boiler_shield",
                "itm_k4_wh_abyssal_axe",
                "itm_k4_wh_whaler_butcher_cleaver",
            ],
        },
        "nord_huntsman": {
            "name": "Blackreef Deck Harpooner",
            "plural": "Blackreef Deck Harpooners",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 10,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "shield", "gloves"],
            "wp_expr": "wp_one_handed(80) | wp_two_handed(80) | wp_polearm(90) | wp_throwing(125)",
            # Pure throwing harpoon + melee harpoon/saw (zero firearms)
            "items": [
                "itm_inns_bw_fisher",
                "itm_k4_wh_oilskin_apron_dark",
                "itm_k4_wh_oilskin_apron_yellow",
                "itm_k4_wh_mariner_hat_a",
                "itm_k4_wh_dockworker_cap",
                "itm_inns_bw_gas_mask_brown_01",
                "itm_k4_wh_wader_boots_dark",
                "itm_k4_wh_wader_boots_russet",
                "itm_lab_harpoon_throwing",
                "itm_test_harpoon",
                "itm_inns_bw_hand_saw",
            ],
        },
        "nord_archer": {
            "name": "Fog-Deck Harpoon-Arbalest",
            "plural": "Fog-Deck Harpoon-Arbalests",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 15,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(95) | wp_two_handed(95) | wp_polearm(90) | wp_crossbow(135)",
            # Pure Crossbow-class Light Pneumatic Speargun + Brass Deck Arbalest + Impaling Bolts
            "items": [
                "itm_inns_bw_fisher_2",
                "itm_inns_bw_fisher_3",
                "itm_k4_wh_oilskin_apron_dark",
                "itm_k4_wh_mariner_hat_b",
                "itm_inns_pc_mlk_gasmask",
                "itm_inns_bw_gas_mask_ww_e",
                "itm_inns_pc_corsair_gloves",
                "itm_k4_wh_wader_boots_russet",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_light_speargun",
                "itm_k4_wh_deck_arbalest",
                "itm_k4_wh_light_harpoon_bolts",
                "itm_k4_wh_whaler_butcher_cleaver",
                "itm_inns_bw_spanner_alt",
            ],
        },
        "nord_veteran_archer": {
            "name": "Heavy Whaling Harpoon-Gunner",
            "plural": "Heavy Whaling Harpoon-Gunners",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 22,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(115) | wp_two_handed(115) | wp_polearm(115) | wp_crossbow(165)",
            # Dedicated Heavy Pneumatic Winch Harpoon Cannon (Crossbow class) + Impaling Harpoon Bolts
            "items": [
                "itm_k4_wh_abyssal_guardian_mail",
                "itm_inns_pc_mlk_coat_br",
                "itm_inns_be_pru_torso_infantry9",
                "itm_k4_wh_dagon_cultist_robe",
                "itm_k4_wh_mariner_hat_b",
                "itm_inns_pc_mlk_gasmask_adv",
                "itm_k4_wh_nautilus_helm",
                "itm_inns_pc_corsair_gloves",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_harpoon_cannon",
                "itm_k4_wh_harpoon_bolts",
                "itm_k4_wh_abyssal_axe",
                "itm_k4_wh_boarding_pick_1h",
            ],
        },
        "nord_deserter": {
            "name": "Blackport Mutineer",
            "plural": "Blackport Mutineers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "shield", "gloves"],
            "wp_expr": "wp_one_handed(100) | wp_two_handed(100) | wp_crossbow(115)",
            "items": [
                "itm_inns_bw_fisher",
                "itm_inns_bw_fisher_2",
                "itm_k4_wh_mariner_hat_a",
                "itm_k4_wh_dockworker_cap",
                "itm_k4_wh_wader_boots_dark",
                "itm_k4_wh_light_speargun",
                "itm_k4_wh_light_harpoon_bolts",
                "itm_inns_bw_cleaver",
            ],
        },
        "nord_prison_guard": {
            "name": "Blackport Bilge Jailer",
            "plural": "Blackport Bilge Jailers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(145) | wp_two_handed(145) | wp_polearm(145)",
            "items": [
                "itm_inns_pc_mlk_div_armor_vangard",
                "itm_k4_wh_dagon_cultist_knight",
                "itm_inns_pc_mlk_div_helm_horned",
                "itm_k4_wh_nautilus_helm",
                "itm_k4_wh_diving_gloves",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_hull_plank_shield",
                "itm_k4_wh_abyssal_axe",
                "itm_gothic_hv_vampire_bardiche_dg",
            ],
        },
        "nord_castle_guard": {
            "name": "Abyssal Bastion Titan",
            "plural": "Abyssal Bastion Titans",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 25,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(165) | wp_two_handed(175) | wp_polearm(170)",
            "items": [
                "itm_k4_wh_diving_suit",
                "itm_inns_pc_mlk_div_armor_hv_vangard",
                "itm_k4_wh_diving_helmet",
                "itm_inns_pc_mlk_div_helm_div",
                "itm_k4_wh_diving_gloves",
                "itm_k4_wh_mariner_boots_indigo",
                "itm_k4_wh_cthulhu_shield",
                "itm_k4_wh_abyssal_axe",
                "itm_k4_wh_anchor_greataxe",
            ],
        },
        "sea_raider": {
            "name": "Innsmouth Sea Raider",
            "plural": "Innsmouth Sea Raiders",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 12,
            "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
            "clear_guarantee": ["horse", "gloves"],
            "wp_expr": "wp_one_handed(110) | wp_two_handed(105) | wp_polearm(105) | wp_throwing(115)",
            "items": [
                "itm_inns_bw_fisher_3",
                "itm_k4_wh_oilskin_apron_dark",
                "itm_k4_wh_dagon_fanatic",
                "itm_k4_wh_mariner_hat_a",
                "itm_k4_wh_mariner_hat_b",
                "itm_inns_bw_gas_mask_brown_01",
                "itm_k4_wh_wader_boots_russet",
                "itm_k4_wh_plank_buckler",
                "itm_inns_pc_cb_knight_shield",
                "itm_lab_harpoon_throwing",
                "itm_k4_wh_whaler_butcher_cleaver",
                "itm_test_harpoon",
            ],
        },
    }

    # Strict zero-overlap check against ALL K1, K2, K3 specs + dynamic spawn items
    other_used = set()
    for fn in (
        "swadia_overhaul_spec.json",
        "swadia_npc_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "vaegir_npc_overhaul_spec.json",
        "khergit_overhaul_spec.json",
        "khergit_npc_overhaul_spec.json",
    ):
        other_used |= collect_used_items(os.path.join(LAB_DIR, "tools", fn))

    k4_used = set()
    for t in troops.values():
        k4_used.update(t["items"])
    k4_used.update([
        "itm_lab_harpoon_throwing",
        "itm_k4_wh_skaab_diver_suit",
        "itm_k4_wh_dagon_fanatic",
        "itm_k4_wh_abyssal_helm_a",
        "itm_k4_wh_icebreaker_pick_2h",
        "itm_gothic_hv_vampire_bardiche_dg",
        "itm_k4_wh_anchor_greataxe",
    ])

    overlap = sorted(other_used & k4_used)
    assert not overlap, f"K4 vs K1/K2/K3 overlap detected: {overlap}"

    banned = [
        x for x in k4_used
        if any(b in x for b in [
            "gasmask_black", "diving_boots", "bw_pickaxe", "itm_pickaxe",
            "blunderbus_penta", "zona_engineer", "corsair_captain_hat",
            "demon_cleaver", "horse", "steed", "charger",
        ])
    ]
    assert not banned, f"Banned item found in K4 roster: {banned}"

    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": troops}, f, indent=2, ensure_ascii=False)
    print(f"Wrote K4 troop spec ({len(troops)} troops, 0 K1/K2/K3 overlap, 0 banned) -> {SPEC_PATH}")


def patch_cns_troops_csv():
    cns_map = {
        "trp_nord_recruit": "黑港船坞纤夫",
        "trp_nord_recruit_pl": "黑港船坞纤夫",
        "trp_nord_footman": "橡胶围裙分肉工",
        "trp_nord_footman_pl": "橡胶围裙分肉工",
        "trp_nord_trained_footman": "印斯茅斯油布水手",
        "trp_nord_trained_footman_pl": "印斯茅斯油布水手",
        "trp_nord_warrior": "虎鲸号破冰跳帮手",
        "trp_nord_warrior_pl": "虎鲸号破冰跳帮手",
        "trp_nord_veteran": "顿沃鲸油水压卫士",
        "trp_nord_veteran_pl": "顿沃鲸油水压卫士",
        "trp_nord_champion": "深渊黄铜深潜重装泰坦",
        "trp_nord_champion_pl": "深渊黄铜深潜重装泰坦",
        "trp_nord_huntsman": "黑礁甲板鱼叉手",
        "trp_nord_huntsman_pl": "黑礁甲板鱼叉手",
        "trp_nord_archer": "迷雾船舷鱼叉弩手",
        "trp_nord_archer_pl": "迷雾船舷鱼叉弩手",
        "trp_nord_veteran_archer": "重型猎鲸鱼叉炮手",
        "trp_nord_veteran_archer_pl": "重型猎鲸鱼叉炮手",
        "trp_nord_deserter": "黑港叛逃水手",
        "trp_nord_deserter_pl": "黑港叛逃水手",
        "trp_nord_prison_guard": "黑港水牢守卫",
        "trp_nord_prison_guard_pl": "黑港水牢守卫",
        "trp_nord_castle_guard": "深潜重装堡垒守卫",
        "trp_nord_castle_guard_pl": "深潜重装堡垒守卫",
        "trp_sea_raider": "印斯茅斯近海劫掠水手",
        "trp_sea_raider_pl": "印斯茅斯近海劫掠水手",
    }
    raw = open(CNS_TROOPS, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.splitlines()
    changed = 0
    for i, line in enumerate(lines):
        if "|" in line:
            key = line.split("|", 1)[0].strip()
            if key in cns_map:
                lines[i] = f"{key}|{cns_map[key]}"
                changed += 1
    with open(CNS_TROOPS, "w", encoding="utf-8") as f:
        f.write(nl.join(lines) + nl)
    print(f"Updated languages/cns/troops.csv ({changed} lines)")


def patch_mission_templates():
    mt_path = os.path.join(MS_DIR, "module_mission_templates.py")
    src = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in src else "\n"

    trig_name = "common_enforce_nord_kits"
    block = f"""{trig_name} = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # T3 Innsmouth Oilskin Seaman: 65% shield+melee line (default), 35% Throwing Harpoon boarder (shield stripped)
      (eq, ":troop_no", "trp_nord_trained_footman"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 35),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_pc_cb_knight_shield"),
        (agent_unequip_item, ":agent_no", "itm_inns_pc_cb_knight_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_hull_plank_shield"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_hull_plank_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_test_harpoon"),
        (agent_unequip_item, ":agent_no", "itm_test_harpoon"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_lab_harpoon_throwing"),
      (agent_set_wielded_item, ":agent_no", "itm_lab_harpoon_throwing"),
    (else_try),
      # T4 Grampus Icebreaker Boarder: 15% mutant armor variant; 35% throwing harpoons (shield stripped)
      (eq, ":troop_no", "trp_nord_warrior"),
      (store_random_in_range, ":roll_m", 0, 100),
      (try_begin),
        (lt, ":roll_m", 15),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_k4_wh_abyssal_guardian_mail"),
          (agent_unequip_item, ":agent_no", "itm_k4_wh_abyssal_guardian_mail"),
        (try_end),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_inns_pc_mlk_coat_br"),
          (agent_unequip_item, ":agent_no", "itm_inns_pc_mlk_coat_br"),
        (try_end),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_inns_be_pru_torso_infantry9"),
          (agent_unequip_item, ":agent_no", "itm_inns_be_pru_torso_infantry9"),
        (try_end),
        (try_begin),
          (lt, ":roll_m", 8),
          (agent_equip_item, ":agent_no", "itm_k4_wh_skaab_diver_suit"),
        (else_try),
          (agent_equip_item, ":agent_no", "itm_k4_wh_dagon_fanatic"),
        (try_end),
      (try_end),
      (store_random_in_range, ":roll_w", 0, 100),
      (lt, ":roll_w", 35),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_hull_plank_shield"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_hull_plank_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_iron_bulwark_shield"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_iron_bulwark_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_flensing_pick_long"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_flensing_pick_long"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_lab_harpoon_throwing"),
      (agent_set_wielded_item, ":agent_no", "itm_lab_harpoon_throwing"),
    (else_try),
      # T5 Dunwall Hydro-Pressure Guard: 15% skaab mutant variant; 50% 2H Icebreaker / Depth Guard Axe
      (eq, ":troop_no", "trp_nord_veteran"),
      (store_random_in_range, ":roll_m", 0, 100),
      (try_begin),
        (lt, ":roll_m", 15),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_inns_pc_mlk_div_armor_vangard"),
          (agent_unequip_item, ":agent_no", "itm_inns_pc_mlk_div_armor_vangard"),
        (try_end),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_inns_pc_mlk_div_armor_hv_vangard"),
          (agent_unequip_item, ":agent_no", "itm_inns_pc_mlk_div_armor_hv_vangard"),
        (try_end),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_inns_pc_mlk_div_helm_horned"),
          (agent_unequip_item, ":agent_no", "itm_inns_pc_mlk_div_helm_horned"),
        (try_end),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_inns_pc_mlk_div_helm_div"),
          (agent_unequip_item, ":agent_no", "itm_inns_pc_mlk_div_helm_div"),
        (try_end),
        (try_begin),
          (agent_has_item_equipped, ":agent_no", "itm_k4_wh_hazard_helmet"),
          (agent_unequip_item, ":agent_no", "itm_k4_wh_hazard_helmet"),
        (try_end),
        (agent_equip_item, ":agent_no", "itm_k4_wh_skaab_diver_suit"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_abyssal_helm_a"),
      (try_end),
      (store_random_in_range, ":roll_w", 0, 100),
      (lt, ":roll_w", 50),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_black_boiler_shield"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_black_boiler_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_pc_cb_paladin_shield"),
        (agent_unequip_item, ":agent_no", "itm_inns_pc_cb_paladin_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_abyssal_axe"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_abyssal_axe"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_boarding_pick_1h"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_boarding_pick_1h"),
      (try_end),
      (try_begin),
        (lt, ":roll_w", 25),
        (agent_equip_item, ":agent_no", "itm_k4_wh_icebreaker_pick_2h"),
        (agent_set_wielded_item, ":agent_no", "itm_k4_wh_icebreaker_pick_2h"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_gothic_hv_vampire_bardiche_dg"),
        (agent_set_wielded_item, ":agent_no", "itm_gothic_hv_vampire_bardiche_dg"),
      (try_end),
    (else_try),
      # T6 Abyssal Brass Diving Titan: 50% Cthulhu/Boilerplate Shield + 1H (default), 50% Ship-Anchor Greataxe / 2H Icebreaker Pick
      (eq, ":troop_no", "trp_nord_champion"),
      (store_random_in_range, ":roll_w", 0, 100),
      (lt, ":roll_w", 50),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_cthulhu_shield"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_cthulhu_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_black_boiler_shield"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_black_boiler_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_abyssal_axe"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_abyssal_axe"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k4_wh_whaler_butcher_cleaver"),
        (agent_unequip_item, ":agent_no", "itm_k4_wh_whaler_butcher_cleaver"),
      (try_end),
      (try_begin),
        (lt, ":roll_w", 30),
        (agent_equip_item, ":agent_no", "itm_k4_wh_anchor_greataxe"),
        (agent_set_wielded_item, ":agent_no", "itm_k4_wh_anchor_greataxe"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_k4_wh_icebreaker_pick_2h"),
        (agent_set_wielded_item, ":agent_no", "itm_k4_wh_icebreaker_pick_2h"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor = "common_enforce_khergit_kits = ("
        assert anchor in src, f"Missing {anchor}"
        src = src.replace(anchor, block + anchor, 1)
        print(f"Inserted {trig_name} definition")
    else:
        src = re.sub(
            rf"{trig_name}\s*=\s*\(\s*\r?\n.*?^\s*\]\)\s*\r?\n\s*\r?\n",
            block,
            src,
            count=1,
            flags=re.M | re.S,
        )
        print(f"Updated existing {trig_name} definition")

    lines = src.splitlines()
    new_lines = []
    attached = 0
    for i, line in enumerate(lines):
        new_lines.append(line)
        if line.strip() == "common_enforce_khergit_kits,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_khergit_kits ({attached} new templates)")


def patch_k4_stats():
    """Apply K4 Deep-Sea Whaling attributes & skills (T5/T6 high STR/Ironflesh, capped Athletics 2-3; T4-R Lv22)."""
    mt_path = os.path.join(MS_DIR, "module_troops.py")
    text = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in text else "\n"

    targets = {
        "nord_recruit": (
            "str_8|agi_5|int_4|cha_4|level(4)",
            "knows_common|knows_ironflesh_1|knows_power_strike_1|knows_power_throw_1|knows_athletics_2",
        ),
        "nord_footman": (
            "str_11|agi_6|int_4|cha_4|level(9)",
            "knows_common|knows_ironflesh_2|knows_power_strike_2|knows_power_throw_2|knows_shield_2|knows_athletics_3",
        ),
        "nord_trained_footman": (
            "str_14|agi_7|int_4|cha_4|level(14)",
            "knows_common|knows_ironflesh_3|knows_power_strike_3|knows_power_throw_3|knows_shield_3|knows_athletics_3",
        ),
        "nord_warrior": (
            "str_18|agi_7|int_4|cha_4|level(19)",
            "knows_common|knows_ironflesh_4|knows_power_strike_4|knows_power_throw_4|knows_shield_4|knows_athletics_3",
        ),
        "nord_veteran": (
            "str_22|agi_7|int_4|cha_4|level(24)",
            "knows_common|knows_ironflesh_5|knows_power_strike_5|knows_power_throw_3|knows_shield_5|knows_athletics_3",
        ),
        "nord_champion": (
            "str_27|agi_7|int_4|cha_4|level(28)",
            "knows_common|knows_ironflesh_6|knows_power_strike_6|knows_power_throw_3|knows_shield_6|knows_athletics_2",
        ),
        "nord_huntsman": (
            "str_11|agi_7|int_4|cha_4|level(10)",
            "knows_common|knows_ironflesh_2|knows_power_strike_1|knows_power_throw_4|knows_athletics_3",
        ),
        "nord_archer": (
            "str_13|agi_8|int_4|cha_4|level(15)",
            "knows_common|knows_ironflesh_2|knows_power_strike_2|knows_athletics_3",
        ),
        "nord_veteran_archer": (
            "str_16|agi_9|int_4|cha_4|level(22)",
            "knows_common|knows_ironflesh_3|knows_power_strike_3|knows_athletics_3",
        ),
        "nord_deserter": (
            "str_13|agi_7|int_4|cha_4|level(14)",
            "knows_common|knows_ironflesh_2|knows_power_strike_2|knows_athletics_3",
        ),
        "nord_prison_guard": (
            "str_20|agi_7|int_4|cha_4|level(24)",
            "knows_common|knows_ironflesh_4|knows_power_strike_4|knows_shield_4|knows_athletics_3",
        ),
        "nord_castle_guard": (
            "str_24|agi_7|int_4|cha_4|level(25)",
            "knows_common|knows_ironflesh_5|knows_power_strike_5|knows_shield_5|knows_athletics_2",
        ),
        "sea_raider": (
            "str_13|agi_7|int_4|cha_4|level(12)",
            "knows_common|knows_ironflesh_2|knows_power_strike_2|knows_power_throw_3|knows_shield_2|knows_athletics_3",
        ),
    }

    lines = text.splitlines()
    updated = 0
    attr_pat = r"(?:def_attrib|str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+)(?:\s*\|\s*level\(\d+\))?"
    sk_pat = r"knows_[a-z0-9_|]+"

    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        for tid, (attr_rep, sk_rep) in targets.items():
            if stripped.startswith(f'["{tid}",'):
                t_idx = idx if "level(" in line else idx + 1
                if "level(" not in lines[t_idx] and idx + 2 < len(lines):
                    t_idx = idx + 2
                new_line, n1 = re.subn(attr_pat, attr_rep, lines[t_idx], count=1)
                new_line, n2 = re.subn(sk_pat, sk_rep, new_line, count=1)
                assert n1 == 1 and n2 == 1, f"Failed to patch stats/skills on {tid}: {lines[t_idx]}"
                lines[t_idx] = new_line
                updated += 1
                break

    assert updated == len(targets), f"Expected {len(targets)} K4 stat patches, got {updated}"
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(lines) + nl)
    print(f"Patched K4 heavy-whaler stats/skills on {updated} troops in module_troops.py")


if __name__ == "__main__":
    if "--apply-stats" in sys.argv:
        patch_k4_stats()
    else:
        build_spec()
        patch_cns_troops_csv()
        patch_mission_templates()
