#!/usr/bin/env python3
"""
Phase 1 (K5 Fac_Kingdom_5): Overhaul Rhodok regular 9-troop tree + guards/deserters (12 troops total)
for SnS_Gothic_Lab.

Theme: The Salem Puritan Inquisition (塞勒姆清教徒审判庭 / 猎魔神权国)
  - Poe's "The Pit and the Pendulum" & "The Cask of Amontillado" x Solomon Kane x Van Helsing x Bloodborne Healing Church.
  - Palette: Puritan Charcoal Black + Dark Mithril Silver + Pyre Crimson.
  - Strict Rules Enforced:
      1. ZERO mounted troops / ZERO horses on K5 combat roster.
      2. ZERO overlap with K1 (Swadia), K2 (Vaegir), K3 (Khergit), or K4 (Nord) regular + NPC specs.
      3. ZERO SolidAndShadeWB assets, ZERO medieval Native wood shields/crossbows, ZERO P11 road-sign lance.
      4. Strict ti_on_agent_spawn tactical splits (`common_enforce_rhodok_kits`):
           - T4-M (银盐矿山重装护教军): 65% Giant Pavise + 185-210cm Pike/Halberd wall, 35% 2H Nitre Polehammer / Twin-Edge Executioner Poleaxe (Pavise slung on back!).
           - T5-M (所罗门狂热审判军士): 60% Giant Pavise + 185-210cm Pike/Partisan/Halberd wall, 40% 2H Pendulum Executioner Greataxe / Twin-Edge Poleaxe / Pyre Glaive (Pavise slung on back!).
           - T5-R (所罗门宗师审判神射手): 65% Solomon Rotary-Drum Hunter Crossbow + Mithril Bolts (default), 35% cleanly swapped (weapon+ammo both!) to Salem Saint-Silver Long Rifle / Solomon Six-Barrel Carbine + Consecrated Silver Shot (still retaining Giant Pavise + 1H Witch Rapier/Flanged Mace!).
"""

import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_PATH = os.path.join(LAB_DIR, "tools", "rhodok_overhaul_spec.json")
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
        # T1: 清教徒矿山苦修士 (Lv4)
        "rhodok_tribesman": {
            "name": "Puritan Nitre-Mine Ascetic",
            "plural": "Puritan Nitre-Mine Ascetics",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 4,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "ranged", "shield"],
            "wp_expr": "wp_one_handed(65) | wp_two_handed(65) | wp_polearm(75) | wp_crossbow(60)",
            "items": [
                "itm_k5_inq_ascetic_black_garb",
                "itm_bw_sp_throd_robe_black",
                "itm_k5_inq_puritan_masked_hat_a",
                "itm_gothic_hv_witchhunt",
                "itm_dac_black_hood",
                "itm_light_leather_boots",
                "itm_hunter_boots",
                "itm_k5_inq_puritan_billhook",
                "itm_ashwood_pike",
                "itm_spiked_mace",
                "itm_military_hammer",
            ],
        },
        # T2-M: 塞勒姆持矛守夜人 (Lv9)
        "rhodok_spearman": {
            "name": "Salem Pike Watchman",
            "plural": "Salem Pike Watchmen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 9,
            "guarantee": ["boots", "armor", "helmet", "shield"],
            "clear_guarantee": ["horse", "gloves", "ranged"],
            "wp_expr": "wp_one_handed(85) | wp_two_handed(85) | wp_polearm(100) | wp_crossbow(65)",
            "items": [
                "itm_k5_inq_ascetic_black_garb",
                "itm_bw_sp_throd_robe_theocracy",
                "itm_gothic_hv_huntercoat2",
                "itm_k5_inq_puritan_masked_hat_a",
                "itm_gothic_hv_witchhunt",
                "itm_gothic_hv_witchhunt2",
                "itm_kettle_hat",
                "itm_hunter_boots",
                "itm_light_leather_boots",
                "itm_k5_inq_chapel_board_shield",
                "itm_k5_inq_blackwood_pavise",
                "itm_k5_inq_puritan_billhook",
                "itm_k5_inq_salem_halberd_a",
                "itm_ashwood_pike",
                "itm_spiked_mace",
                "itm_military_hammer",
            ],
        },
        # T3-M: 黑木教堂戒律长戟兵 (Lv14)
        "rhodok_trained_spearman": {
            "name": "Blackwood Abbey Discipline Halberdier",
            "plural": "Blackwood Abbey Discipline Halberdiers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(105) | wp_two_handed(110) | wp_polearm(130) | wp_crossbow(70)",
            "items": [
                "itm_k5_inq_executioner_coat",
                "itm_bw_sp_throd_robe_armoured",
                "itm_bw_sp_throd_robe_armoured_2",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_gothic_hv_master_witchhunt",
                "itm_bw_sp_vitzland_salet_heavy_2",
                "itm_mail_mittens",
                "itm_scale_gauntlets",
                "itm_hunter_boots",
                "itm_inns_pc_zona_engineer_boots",
                "itm_k5_inq_blackwood_pavise",
                "itm_k5_inq_cross_board_shield",
                "itm_k5_inq_black_iron_shield",
                "itm_k5_inq_salem_halberd_a",
                "itm_k5_inq_salem_halberd_b",
                "itm_k5_inq_blackwood_heavy_halberd",
                "itm_winged_mace",
                "itm_sword_medieval_c",
            ],
        },
        # T4-M: 银盐矿山重装护教军 (Lv19)
        "rhodok_veteran_spearman": {
            "name": "Nitre-Mine Heavy Protector",
            "plural": "Nitre-Mine Heavy Protectors",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 19,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(125) | wp_two_handed(135) | wp_polearm(160) | wp_crossbow(75)",
            # 65% Giant Pavise + Anti-Cav Pike/Partisan/Halberd; 35% 2H Nitre Polehammer / Twin-Edge Exec Axe at spawn
            "items": [
                "itm_k5_inq_nitre_halfplate",
                "itm_bw_sp_throd_robe_armoured_heavy_1",
                "itm_bw_sp_throd_robe_armoured_heavy_2",
                "itm_k5_inq_winged_iron_sallet",
                "itm_bw_sp_vitzland_salet_guard",
                "itm_bw_sp_vitzland_salet_guard_2",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_scale_gauntlets",
                "itm_inns_pc_zona_engineer_gauntlet",
                "itm_inns_pc_zona_engineer_boots",
                "itm_inns_pc_zona_engineer_h_boots",
                "itm_k5_inq_st_raban_tower_shield",
                "itm_k5_inq_black_iron_shield",
                "itm_k5_inq_silver_engraved_pavise",
                "itm_k5_inq_anti_cavalry_pike",
                "itm_k5_inq_silver_wing_partisan",
                "itm_k5_inq_salem_halberd_b",
                "itm_winged_mace",
                "itm_whn_lotd_arming_sword",
            ],
        },
        # T5-M: 所罗门狂热审判军士 (Lv25)
        "rhodok_sergeant": {
            "name": "Solomon Zealot Inquisitor Sergeant",
            "plural": "Solomon Zealot Inquisitor Sergeants",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 25,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(150) | wp_two_handed(165) | wp_polearm(185) | wp_crossbow(80)",
            # 60% Heavy Pavise + Pike/Partisan/Heavy Halberd; 40% 2H Pendulum Greataxe / Executioner Axe / Pyre Glaive
            "items": [
                "itm_k5_inq_solomon_inquisitor_plate",
                "itm_bw_sp_throd_church_guard_1",
                "itm_bw_sp_throd_church_guard_2",
                "itm_bw_sp_throd_church_guard_3",
                "itm_k5_inq_winged_iron_sallet",
                "itm_bw_sp_vitzland_salet_guard_2",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_scale_gauntlets",
                "itm_inns_pc_zona_engineer_h_gauntlet",
                "itm_inns_pc_zona_engineer_h_boots",
                "itm_inns_pc_zona_engineer_boots",
                "itm_k5_inq_solomon_cross_shield",
                "itm_k5_inq_silver_engraved_pavise",
                "itm_k5_inq_st_raban_tower_shield",
                "itm_k5_inq_anti_cavalry_pike",
                "itm_k5_inq_silver_wing_partisan",
                "itm_k5_inq_blackwood_heavy_halberd",
                "itm_winged_mace",
                "itm_whn_lotd_sword_b",
            ],
        },

        # === RANGED LINE (Pavise-Shielded Crossbowmen & Saint-Silver Witch Hunters) ===
        # T2-R: 审判庭淬盐轻弩手 (Lv10)
        "rhodok_crossbowman": {
            "name": "Inquisition Salt-Bolt Crossbowman",
            "plural": "Inquisition Salt-Bolt Crossbowmen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 10,
            "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
            "clear_guarantee": ["horse", "gloves"],
            "wp_expr": "wp_one_handed(85) | wp_two_handed(75) | wp_polearm(75) | wp_crossbow(110)",
            "items": [
                "itm_k5_inq_ascetic_black_garb",
                "itm_gothic_hv_huntercoat2",
                "itm_bw_sp_throd_robe_theocracy",
                "itm_k5_inq_puritan_masked_hat_a",
                "itm_gothic_hv_witchhunt",
                "itm_gothic_hv_witchhunt2",
                "itm_hunter_boots",
                "itm_light_leather_boots",
                "itm_k5_inq_chapel_board_shield",
                "itm_k5_inq_blackwood_pavise",
                "itm_k5_inq_crusader_xbow",
                "itm_k5_inq_iron_crossbow",
                "itm_k5_inq_salt_bolts",
                "itm_spiked_mace",
                "itm_military_hammer",
            ],
        },
        # T3-R: 黑木教会银矢重弩手 (Lv15)
        "rhodok_trained_crossbowman": {
            "name": "Blackwood Silver-Bolt Arbalest",
            "plural": "Blackwood Silver-Bolt Arbalests",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 15,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
            "clear_guarantee": ["horse"],
            "wp_expr": "wp_one_handed(100) | wp_two_handed(85) | wp_polearm(85) | wp_crossbow(135)",
            "items": [
                "itm_k5_inq_executioner_coat",
                "itm_bw_sp_throd_robe_armoured",
                "itm_gothic_hv_huntercoat2",
                "itm_k5_inq_puritan_masked_hat_a",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_gothic_hv_master_witchhunt",
                "itm_mail_mittens",
                "itm_hunter_boots",
                "itm_inns_pc_zona_engineer_boots",
                "itm_k5_inq_blackwood_pavise",
                "itm_k5_inq_cross_board_shield",
                "itm_k5_inq_black_iron_shield",
                "itm_k5_inq_death_warden_xbow",
                "itm_k5_inq_vh_arbalest",
                "itm_k5_inq_mettenheim_arbalest",
                "itm_k5_inq_heavy_salt_bolts",
                "itm_k5_inq_silver_bolts",
                "itm_winged_mace",
                "itm_sword_medieval_c",
            ],
        },
        # T4-R: 塞勒姆圣银猎魔枪手 (Lv20 — Pure Firearm + Giant Pavise + 1H Self-Defense!)
        "rhodok_veteran_crossbowman": {
            "name": "Salem Saint-Silver Witch-Hunter Rifleman",
            "plural": "Salem Saint-Silver Witch-Hunter Riflemen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 20,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
            "clear_guarantee": ["horse"],
            "wp_expr": "wp_one_handed(115) | wp_two_handed(95) | wp_polearm(95) | wp_crossbow(130) | wp_firearm(160)",
            "items": [
                "itm_k5_inq_executioner_coat",
                "itm_k5_inq_nitre_halfplate",
                "itm_bw_sp_throd_robe_armoured_heavy_1",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_k5_inq_puritan_masked_hat_a",
                "itm_gothic_hv_master_witchhunt",
                "itm_mail_mittens",
                "itm_scale_gauntlets",
                "itm_inns_pc_zona_engineer_boots",
                "itm_inns_pc_zona_engineer_h_boots",
                "itm_k5_inq_st_raban_tower_shield",
                "itm_k5_inq_relief_steel_pavise",
                "itm_k5_inq_black_iron_shield",
                "itm_k5_inq_silver_moon_rifle",
                "itm_k5_inq_theocracy_sniper",
                "itm_k5_inq_silver_bullets",
                "itm_gothic_hv_witch_rapier",
                "itm_winged_mace",
            ],
        },
        # T5-R: 所罗门宗师审判神射手 (Lv25 — 65% Rotary Hunter Crossbow + Mithril Bolts / 35% Silver Rifle & Six-Barrel at spawn!)
        "rhodok_sharpshooter": {
            "name": "Solomon Grand Inquisitor Marksman",
            "plural": "Solomon Grand Inquisitor Marksmen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 25,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
            "clear_guarantee": ["horse"],
            "wp_expr": "wp_one_handed(125) | wp_two_handed(105) | wp_polearm(105) | wp_crossbow(185) | wp_firearm(185)",
            "items": [
                "itm_k5_inq_solomon_inquisitor_plate",
                "itm_k5_inq_nitre_halfplate",
                "itm_bw_sp_throd_robe_armoured_heavy_2",
                "itm_bw_sp_throd_church_guard_1",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_gothic_hv_master_witchhunt",
                "itm_k5_inq_winged_iron_sallet",
                "itm_scale_gauntlets",
                "itm_inns_pc_zona_engineer_h_gauntlet",
                "itm_inns_pc_zona_engineer_h_boots",
                "itm_inns_pc_zona_engineer_boots",
                "itm_k5_inq_silver_engraved_pavise",
                "itm_k5_inq_relief_steel_pavise",
                "itm_k5_inq_solomon_cross_shield",
                "itm_k5_inq_van_helsing_xbow",
                "itm_k5_inq_mettenheim_arbalest",
                "itm_k5_inq_master_silver_bolts",
                "itm_k5_inq_silver_bolts",
                "itm_gothic_hv_witch_rapier",
                "itm_winged_mace",
            ],
        },

        # === AUXILIARY FACTION GUARDS & DESERTER (3 troops) ===
        "rhodok_deserter": {
            "name": "Apostate Inquisition Deserter",
            "plural": "Apostate Inquisition Deserters",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
            "clear_guarantee": ["horse", "gloves"],
            "wp_expr": "wp_one_handed(95) | wp_polearm(100) | wp_crossbow(120)",
            "items": [
                "itm_k5_inq_ascetic_black_garb",
                "itm_gothic_hv_huntercoat2",
                "itm_k5_inq_puritan_masked_hat_a",
                "itm_gothic_hv_witchhunt",
                "itm_hunter_boots",
                "itm_k5_inq_chapel_board_shield",
                "itm_k5_inq_crusader_xbow",
                "itm_k5_inq_salt_bolts",
                "itm_spiked_mace",
            ],
        },
        "rhodok_prison_guard": {
            "name": "Salem Pit & Pendulum Jailer",
            "plural": "Salem Pit & Pendulum Jailers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(140) | wp_two_handed(150) | wp_polearm(160)",
            "items": [
                "itm_k5_inq_nitre_halfplate",
                "itm_bw_sp_throd_church_guard_1",
                "itm_k5_inq_winged_iron_sallet",
                "itm_k5_inq_puritan_masked_hat_b",
                "itm_scale_gauntlets",
                "itm_inns_pc_zona_engineer_h_boots",
                "itm_k5_inq_st_raban_tower_shield",
                "itm_k5_inq_salem_halberd_b",
                "itm_winged_mace",
            ],
        },
        "rhodok_castle_guard": {
            "name": "High Citadel Inquisitor Guard",
            "plural": "High Citadel Inquisitor Guards",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 25,
            "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
            "clear_guarantee": ["horse", "ranged"],
            "wp_expr": "wp_one_handed(150) | wp_two_handed(165) | wp_polearm(180)",
            "items": [
                "itm_k5_inq_solomon_inquisitor_plate",
                "itm_bw_sp_throd_church_guard_3",
                "itm_k5_inq_winged_iron_sallet",
                "itm_bw_sp_vitzland_salet_guard_2",
                "itm_inns_pc_zona_engineer_h_gauntlet",
                "itm_inns_pc_zona_engineer_h_boots",
                "itm_k5_inq_solomon_cross_shield",
                "itm_k5_inq_silver_engraved_pavise",
                "itm_k5_inq_silver_wing_partisan",
                "itm_k5_inq_blackwood_heavy_halberd",
                "itm_winged_mace",
            ],
        },
    }

    # Strict zero-overlap check against ALL K1, K2, K3, K4 regular & NPC specs!
    other_used = set()
    for fn in (
        "swadia_overhaul_spec.json",
        "swadia_npc_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "vaegir_npc_overhaul_spec.json",
        "khergit_overhaul_spec.json",
        "khergit_npc_overhaul_spec.json",
        "nord_overhaul_spec.json",
        "nord_npc_overhaul_spec.json",
    ):
        other_used |= collect_used_items(os.path.join(LAB_DIR, "tools", fn))

    k5_used = set()
    for t in troops.values():
        k5_used.update(t["items"])
    # Include spawn-time dynamic items too!
    k5_used.update([
        "itm_k5_inq_nitre_lucerne_hammer",
        "itm_k5_inq_inquisitor_execution_axe",
        "itm_k5_inq_pendulum_greataxe",
        "itm_k5_inq_salem_glaive_halberd",
        "itm_k5_inq_silver_moon_rifle",
        "itm_k5_inq_six_barrel_carbine",
        "itm_k5_inq_silver_bullets",
    ])

    overlap = sorted(other_used & k5_used)
    assert not overlap, f"K5 vs K1-K4 overlap detected: {overlap}"

    banned = [
        x for x in k5_used
        if any(b in x for b in [
            "horse", "steed", "charger", "tab_shield_pavise", "throd_lance",
            "throd_shield", "throd_hood", "metford_sniper_fancy",
        ])
    ]
    assert not banned, f"Banned item found in K5 roster: {banned}"

    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": troops}, f, indent=2, ensure_ascii=False)
    print(f"Wrote K5 troop spec ({len(troops)} troops, 0 K1-K4 overlap, 0 banned) -> {SPEC_PATH}")


def patch_cns_troops_csv():
    cns_map = {
        "trp_rhodok_tribesman": "清教徒矿山苦修士",
        "trp_rhodok_tribesman_pl": "清教徒矿山苦修士",
        "trp_rhodok_spearman": "塞勒姆持矛守夜人",
        "trp_rhodok_spearman_pl": "塞勒姆持矛守夜人",
        "trp_rhodok_trained_spearman": "黑木教堂戒律长戟兵",
        "trp_rhodok_trained_spearman_pl": "黑木教堂戒律长戟兵",
        "trp_rhodok_veteran_spearman": "银盐矿山重装护教军",
        "trp_rhodok_veteran_spearman_pl": "银盐矿山重装护教军",
        "trp_rhodok_sergeant": "所罗门狂热审判军士",
        "trp_rhodok_sergeant_pl": "所罗门狂热审判军士",
        "trp_rhodok_crossbowman": "审判庭淬盐轻弩手",
        "trp_rhodok_crossbowman_pl": "审判庭淬盐轻弩手",
        "trp_rhodok_trained_crossbowman": "黑木教会银矢重弩手",
        "trp_rhodok_trained_crossbowman_pl": "黑木教会银矢重弩手",
        "trp_rhodok_veteran_crossbowman": "塞勒姆圣银猎魔枪手",
        "trp_rhodok_veteran_crossbowman_pl": "塞勒姆圣银猎魔枪手",
        "trp_rhodok_sharpshooter": "所罗门宗师审判神射手",
        "trp_rhodok_sharpshooter_pl": "所罗门宗师审判神射手",
        "trp_rhodok_deserter": "审判庭叛教逃兵",
        "trp_rhodok_deserter_pl": "审判庭叛教逃兵",
        "trp_rhodok_prison_guard": "深坑钟摆地牢狱卒",
        "trp_rhodok_prison_guard_pl": "深坑钟摆地牢狱卒",
        "trp_rhodok_castle_guard": "圣山大教堂护教卫士",
        "trp_rhodok_castle_guard_pl": "圣山大教堂护教卫士",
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

    trig_name = "common_enforce_rhodok_kits"
    block = f"""{trig_name} = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # T4-M Nitre-Mine Heavy Protector: 65% Giant Pavise + Pike/Partisan/Halberd wall, 35% 2H Nitre Polehammer / Executioner Poleaxe (Pavise stays on back!)
      (eq, ":troop_no", "trp_rhodok_veteran_spearman"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 35),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_anti_cavalry_pike"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_anti_cavalry_pike"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_silver_wing_partisan"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_silver_wing_partisan"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_salem_halberd_b"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_salem_halberd_b"),
      (try_end),
      (try_begin),
        (lt, ":roll", 18),
        (agent_equip_item, ":agent_no", "itm_k5_inq_nitre_lucerne_hammer"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_nitre_lucerne_hammer"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_k5_inq_inquisitor_execution_axe"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_inquisitor_execution_axe"),
      (try_end),
    (else_try),
      # T5-M Solomon Zealot Inquisitor Sergeant: 60% Heavy Pavise + Pike/Partisan/Halberd, 40% 2H Pendulum Greataxe / Executioner Axe / Pyre Glaive
      (eq, ":troop_no", "trp_rhodok_sergeant"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 40),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_anti_cavalry_pike"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_anti_cavalry_pike"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_silver_wing_partisan"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_silver_wing_partisan"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_blackwood_heavy_halberd"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_blackwood_heavy_halberd"),
      (try_end),
      (try_begin),
        (lt, ":roll", 18),
        (agent_equip_item, ":agent_no", "itm_k5_inq_pendulum_greataxe"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_pendulum_greataxe"),
      (else_try),
        (lt, ":roll", 30),
        (agent_equip_item, ":agent_no", "itm_k5_inq_inquisitor_execution_axe"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_inquisitor_execution_axe"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_k5_inq_salem_glaive_halberd"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_salem_glaive_halberd"),
      (try_end),
    (else_try),
      # T5-R Solomon Grand Inquisitor Marksman: 65% Rotary/Cranequin Crossbow + Mithril Bolts (default), 35% Saint-Silver Rifle / Six-Barrel Carbine + Silver Shot
      (eq, ":troop_no", "trp_rhodok_sharpshooter"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 35),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_van_helsing_xbow"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_van_helsing_xbow"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_mettenheim_arbalest"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_mettenheim_arbalest"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_master_silver_bolts"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_master_silver_bolts"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_silver_bolts"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_silver_bolts"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_k5_inq_silver_bullets"),
      (try_begin),
        (lt, ":roll", 18),
        (agent_equip_item, ":agent_no", "itm_k5_inq_six_barrel_carbine"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_six_barrel_carbine"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_k5_inq_silver_moon_rifle"),
        (agent_set_wielded_item, ":agent_no", "itm_k5_inq_silver_moon_rifle"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor = "common_enforce_nord_kits = ("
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
        if line.strip() == "common_enforce_nord_kits,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_nord_kits ({attached} new templates)")


def patch_k5_stats():
    """Apply K5 Salem Puritan Inquisition attributes & skills (high Shield + Polearm wall; tough Ironflesh 3-4 shielded marksmen)."""
    mt_path = os.path.join(MS_DIR, "module_troops.py")
    text = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in text else "\n"

    targets = {
        "rhodok_tribesman": (
            "str_8|agi_5|int_4|cha_4|level(4)",
            "knows_common|knows_ironflesh_1|knows_power_strike_1|knows_shield_1|knows_athletics_2",
        ),
        "rhodok_spearman": (
            "str_11|agi_6|int_4|cha_4|level(9)",
            "knows_common|knows_ironflesh_2|knows_power_strike_2|knows_shield_3|knows_athletics_3",
        ),
        "rhodok_trained_spearman": (
            "str_14|agi_7|int_4|cha_4|level(14)",
            "knows_common|knows_ironflesh_3|knows_power_strike_3|knows_shield_4|knows_athletics_3",
        ),
        "rhodok_veteran_spearman": (
            "str_18|agi_7|int_4|cha_4|level(19)",
            "knows_common|knows_ironflesh_4|knows_power_strike_4|knows_shield_5|knows_athletics_3",
        ),
        "rhodok_sergeant": (
            "str_22|agi_8|int_4|cha_4|level(25)",
            "knows_common|knows_ironflesh_5|knows_power_strike_5|knows_shield_6|knows_athletics_3",
        ),
        "rhodok_crossbowman": (
            "str_10|agi_6|int_4|cha_4|level(10)",
            "knows_common|knows_ironflesh_2|knows_power_strike_1|knows_shield_2|knows_athletics_2",
        ),
        "rhodok_trained_crossbowman": (
            "str_13|agi_7|int_4|cha_4|level(15)",
            "knows_common|knows_ironflesh_3|knows_power_strike_2|knows_shield_3|knows_athletics_3",
        ),
        "rhodok_veteran_crossbowman": (
            "str_15|agi_8|int_4|cha_4|level(20)",
            "knows_common|knows_ironflesh_3|knows_power_strike_3|knows_shield_4|knows_athletics_3",
        ),
        "rhodok_sharpshooter": (
            "str_18|agi_9|int_4|cha_4|level(25)",
            "knows_common|knows_ironflesh_4|knows_power_strike_4|knows_shield_5|knows_athletics_3",
        ),
        "rhodok_deserter": (
            "str_12|agi_7|int_4|cha_4|level(14)",
            "knows_common|knows_ironflesh_2|knows_power_strike_2|knows_shield_2|knows_athletics_3",
        ),
        "rhodok_prison_guard": (
            "str_20|agi_7|int_4|cha_4|level(24)",
            "knows_common|knows_ironflesh_4|knows_power_strike_4|knows_shield_5|knows_athletics_3",
        ),
        "rhodok_castle_guard": (
            "str_22|agi_8|int_4|cha_4|level(25)",
            "knows_common|knows_ironflesh_5|knows_power_strike_5|knows_shield_6|knows_athletics_3",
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

    assert updated == len(targets), f"Expected {len(targets)} K5 stat patches, got {updated}"
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(lines) + nl)
    print(f"Patched K5 Puritan Inquisition stats/skills on {updated} troops in module_troops.py")


if __name__ == "__main__":
    if "--apply-stats" in sys.argv:
        patch_k5_stats()
    else:
        build_spec()
        patch_cns_troops_csv()
        patch_mission_templates()
