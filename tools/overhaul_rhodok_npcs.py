#!/usr/bin/env python3
"""
Overhaul K5 (fac_kingdom_5 -> The Salem Puritan Inquisition / 塞勒姆清教徒审判庭)
Phase 2 NPCs (98 fixed NPCs + dynamic town/village civilians) for SnS_Gothic_Lab:
  - Tier 1: 22 K5 Heroes (King Graveth, Pretender Kastor, knight_5_1..20)
      * 100% ALL ON-FOOT (`mounted=False`, ZERO horses, `riding=0`!).
      * High foot-commander stats: STR 24..30, Ironflesh 6..8, Power Strike 6..7,
        Shield 5..6, Athletics 4..5, Pathfinding 5..6.
      * 22 UNIQUE non-repeating `(battle_armor, battle_helm)` pairs across 3 tactical streams:
          - Stream A (8 Heroes, incl. King Graveth): Pit & Pendulum Grand Executioners
            (A5/A10 Heavy Plate + H4/H3 + P1 Pendulum Greataxe / P7 Exec Axe + S12 Shield + Six-Barrel Carbine)
          - Stream B (7 Heroes, incl. Pretender Kastor w/ open-face H7 Master Hat): Van Helsing Grand Marksmen
            (A4/A9/A2 + H7/H3/H1 + Van Helsing Rotary Crossbow+Mithril Bolts OR Silver Rifle+Silver Shot + S8/S10 Pavise + Witch Rapier)
          - Stream C (7 Heroes): Mountain Bastion Protector Elders
            (A5/A10/A4 + H4/Vitzland Sallets + S12/S8/S5 Heavy Pavise + P8 Partisan / P5 Polehammer / P6 Halberd + Flanged Mace)
      * Strict Dual-Hero assertions on all 22 Heroes (battle B/H/L > civ B/H/L, civ=0 vs civ=1).
  - Tier 2: All 20 active fac_kingdom_5 Ladies dressed as Salem Convent Discipline Sisters & Cloister Scholars
            + `script_add_lady_items` protection in `module_scripts.py`.
  - Tier 3: 27 Town NPCs (town_3 Veluca, town_5 Jelkala, town_15 Yalen x 9 roles incl. master_craftsman,
            exact tf_female matching), 8 K5 Castle Seneschals, 19 K5 Village Elders,
            `rhodok_merchant`, and `rhodok_messenger` (sole K5 courier retaining 1 black horse `itm_wf_morgan_black`).
  - Tier 4: `common_enforce_rhodok_civilians` trigger in `module_mission_templates.py` for all K5 centers.
"""
import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_OUT = os.path.join(LAB_DIR, "tools", "rhodok_npc_overhaul_spec.json")

sys.path.insert(0, MS_DIR)
from header_items import (  # noqa: E402
    get_body_armor,
    get_head_armor,
    get_leg_armor,
    itp_civilian,
    itp_type_body_armor,
    itp_type_foot_armor,
    itp_type_head_armor,
    itp_type_horse,
)
from header_troops import tf_female  # noqa: E402
from module_items import items as ALL_ITEMS  # noqa: E402
from module_troops import troops as ALL_TROOPS  # noqa: E402

ITEM_MAP = {"itm_" + row[0]: row for row in ALL_ITEMS}
TROOP_MAP = {row[0]: row for row in ALL_TROOPS}


def item_meta(iid: str) -> dict:
    assert iid in ITEM_MAP, f"Missing item in module_items.py: {iid}"
    row = ITEM_MAP[iid]
    fl = row[3]
    stats = row[6]
    return {
        "type": fl & 0xFF,
        "civ": 1 if (fl & itp_civilian) else 0,
        "B": get_body_armor(stats),
        "H": get_head_armor(stats),
        "L": get_leg_armor(stats),
    }


def assert_dual_hero(tid: str, ba_id: str, ca_id: str, bh_id: str, ch_id: str, bb_id: str, cb_id: str):
    ba, ca = item_meta(ba_id), item_meta(ca_id)
    bh, ch = item_meta(bh_id), item_meta(ch_id)
    bb, cb = item_meta(bb_id), item_meta(cb_id)
    assert ba["type"] == itp_type_body_armor and ba["civ"] == 0, f"{tid}: {ba_id} not battle body"
    assert ca["type"] == itp_type_body_armor and ca["civ"] == 1, f"{tid}: {ca_id} not civ body"
    assert ba["B"] > ca["B"], f"{tid}: battle B({ba['B']}) <= civ B({ca['B']})"
    assert bh["type"] == itp_type_head_armor and bh["civ"] == 0, f"{tid}: {bh_id} not battle helm"
    assert ch["type"] == itp_type_head_armor and ch["civ"] == 1, f"{tid}: {ch_id} not civ hat"
    assert bh["H"] > ch["H"], f"{tid}: battle H({bh['H']}) <= civ H({ch['H']})"
    assert bb["type"] == itp_type_foot_armor and bb["civ"] == 0, f"{tid}: {bb_id} not battle boots"
    assert cb["type"] == itp_type_foot_armor and cb["civ"] == 1, f"{tid}: {cb_id} not civ boots"
    assert bb["L"] > cb["L"], f"{tid}: battle L({bb['L']}) <= civ L({cb['L']})"


def assert_no_cross_faction_overlap(k5_npc_items: set, k5_civ_items: set):
    forbidden = set()
    for sp in (
        "swadia_overhaul_spec.json",
        "swadia_npc_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "vaegir_npc_overhaul_spec.json",
        "khergit_overhaul_spec.json",
        "khergit_npc_overhaul_spec.json",
        "nord_overhaul_spec.json",
        "nord_npc_overhaul_spec.json",
    ):
        p = os.path.join(LAB_DIR, "tools", sp)
        if os.path.exists(p):
            data = json.load(open(p, "r", encoding="utf-8"))
            for v in data["troops"].values():
                forbidden.update(v.get("items", []))
    for pyf in ("overhaul_swadia_npcs.py", "overhaul_vaegir_npcs.py", "overhaul_khergit_npcs.py", "overhaul_nord_npcs.py"):
        p = os.path.join(LAB_DIR, "tools", pyf)
        if os.path.exists(p):
            forbidden.update(re.findall(r'"(itm_[a-zA-Z0-9_]+)"', open(p, encoding="utf-8").read()))

    k5_reg = set()
    k5_data = json.load(open(os.path.join(LAB_DIR, "tools", "rhodok_overhaul_spec.json"), "r", encoding="utf-8"))
    for v in k5_data["troops"].values():
        k5_reg.update(v.get("items", []))

    all_k5 = k5_npc_items | k5_civ_items | k5_reg
    overlap = sorted(forbidden & all_k5)
    assert not overlap, f"(K1..K4) & K5 overlap detected: {overlap}"


def build_spec():
    troops = {}

    # =========================================================================
    # TIER 1: 22 K5 HEROES (King Graveth + Pretender Kastor + 20 Inquisitor Lords)
    # 100% ALL ON-FOOT (ZERO HORSES!), 22 UNIQUE (battle_armor, battle_helm) PAIRS!
    # =========================================================================
    # Format: (tid, ba, ca, bh, ch, bb, cb, gloves, weapons, wp_expr, has_shield, has_ranged)
    hero_specs = [
        # --- Stream A: Pit & Pendulum Grand Executioners (8 Heroes, incl. King Graveth) ---
        ("kingdom_5_lord",
         "itm_k5_inq_solomon_inquisitor_plate", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_inq_winged_iron_sallet", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_pendulum_greataxe", "itm_k5_inq_solomon_cross_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(260) | wp_two_handed(280) | wp_polearm(310) | wp_crossbow(250) | wp_firearm(280)",
         True, True),
        ("knight_5_1",
         "itm_k5_inq_solomon_inquisitor_plate", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_npc_battle_masked_hat_b", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_pendulum_greataxe", "itm_k5_inq_solomon_cross_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(235) | wp_two_handed(255) | wp_polearm(280) | wp_firearm(245)",
         True, True),
        ("knight_5_2",
         "itm_k5_npc_battle_church_guard_3", "itm_k5_inq_ascetic_black_garb",
         "itm_k5_inq_winged_iron_sallet", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_pendulum_greataxe", "itm_k5_inq_solomon_cross_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(235) | wp_two_handed(250) | wp_polearm(275) | wp_firearm(240)",
         True, True),
        ("knight_5_3",
         "itm_k5_npc_battle_church_guard_3", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_npc_battle_masked_hat_b", "itm_k5_npc_civ_inquisitor_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_inquisitor_execution_axe", "itm_k5_inq_solomon_cross_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(230) | wp_two_handed(250) | wp_polearm(275) | wp_firearm(235)",
         True, True),
        ("knight_5_4",
         "itm_k5_npc_battle_church_guard_2", "itm_k5_inq_ascetic_black_garb",
         "itm_k5_inq_winged_iron_sallet", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_inquisitor_execution_axe", "itm_k5_inq_solomon_cross_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(230) | wp_two_handed(245) | wp_polearm(270) | wp_firearm(235)",
         True, True),
        ("knight_5_5",
         "itm_k5_npc_battle_church_guard_2", "itm_k5_npc_civ_hunter_frock",
         "itm_k5_npc_battle_masked_hat_b", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_pendulum_greataxe", "itm_k5_inq_silver_engraved_pavise", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(225) | wp_two_handed(245) | wp_polearm(270) | wp_firearm(230)",
         True, True),
        ("knight_5_6",
         "itm_k5_npc_battle_church_guard_1", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_inq_winged_iron_sallet", "itm_k5_npc_civ_inquisitor_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_inquisitor_execution_axe", "itm_k5_inq_solomon_cross_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(225) | wp_two_handed(245) | wp_polearm(265) | wp_firearm(230)",
         True, True),
        ("knight_5_7",
         "itm_k5_npc_battle_church_guard_1", "itm_k5_inq_ascetic_black_garb",
         "itm_k5_npc_battle_masked_hat_b", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_pendulum_greataxe", "itm_k5_inq_st_raban_tower_shield", "itm_k5_inq_six_barrel_carbine", "itm_k5_inq_silver_bullets"],
         "wp_one_handed(225) | wp_two_handed(245) | wp_polearm(265) | wp_firearm(230)",
         True, True),

        # --- Stream B: Van Helsing Grand Marksmen (7 Heroes, incl. Pretender Kastor w/ open-face H7!) ---
        ("kingdom_5_pretender",
         "itm_k5_inq_nitre_halfplate", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_npc_battle_master_hat", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_gauntlet",
         ["itm_k5_inq_van_helsing_xbow", "itm_k5_inq_master_silver_bolts", "itm_k5_inq_silver_engraved_pavise", "itm_gothic_hv_witch_rapier"],
         "wp_one_handed(255) | wp_polearm(220) | wp_crossbow(300) | wp_firearm(260)",
         True, True),
        ("knight_5_8",
         "itm_k5_inq_nitre_halfplate", "itm_k5_npc_civ_hunter_frock",
         "itm_k5_npc_battle_masked_hat_b", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_van_helsing_xbow", "itm_k5_inq_master_silver_bolts", "itm_k5_inq_relief_steel_pavise", "itm_gothic_hv_witch_rapier"],
         "wp_one_handed(230) | wp_polearm(205) | wp_crossbow(280)",
         True, True),
        ("knight_5_9",
         "itm_k5_inq_nitre_halfplate", "itm_k5_inq_ascetic_black_garb",
         "itm_k5_npc_battle_masked_hat_a", "itm_k5_npc_civ_inquisitor_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_gauntlet",
         ["itm_k5_inq_silver_moon_rifle", "itm_k5_inq_silver_bullets", "itm_k5_inq_silver_engraved_pavise", "itm_winged_mace"],
         "wp_one_handed(225) | wp_polearm(200) | wp_firearm(275)",
         True, True),
        ("knight_5_10",
         "itm_k5_npc_battle_armored_robe_2", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_npc_battle_master_hat", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_van_helsing_xbow", "itm_k5_inq_master_silver_bolts", "itm_k5_inq_relief_steel_pavise", "itm_gothic_hv_witch_rapier"],
         "wp_one_handed(225) | wp_polearm(200) | wp_crossbow(275)",
         True, True),
        ("knight_5_11",
         "itm_k5_npc_battle_armored_robe_2", "itm_k5_npc_civ_hunter_frock",
         "itm_k5_npc_battle_masked_hat_b", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_gauntlet",
         ["itm_k5_inq_silver_moon_rifle", "itm_k5_inq_silver_bullets", "itm_k5_inq_silver_engraved_pavise", "itm_gothic_hv_witch_rapier"],
         "wp_one_handed(225) | wp_polearm(200) | wp_firearm(270)",
         True, True),
        ("knight_5_12",
         "itm_k5_npc_battle_armored_robe_1", "itm_k5_inq_ascetic_black_garb",
         "itm_k5_npc_battle_master_hat", "itm_k5_npc_civ_inquisitor_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_mail_mittens",
         ["itm_k5_inq_van_helsing_xbow", "itm_k5_inq_silver_bolts", "itm_k5_inq_relief_steel_pavise", "itm_winged_mace"],
         "wp_one_handed(220) | wp_polearm(195) | wp_crossbow(270)",
         True, True),
        ("knight_5_13",
         "itm_k5_npc_battle_armored_robe_1", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_npc_battle_masked_hat_a", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_gauntlet",
         ["itm_k5_inq_theocracy_sniper", "itm_k5_inq_silver_bullets", "itm_k5_inq_silver_engraved_pavise", "itm_gothic_hv_witch_rapier"],
         "wp_one_handed(220) | wp_polearm(195) | wp_firearm(270)",
         True, True),

        # --- Stream C: Mountain Bastion Protector Elders (7 Heroes) ---
        ("knight_5_14",
         "itm_k5_inq_solomon_inquisitor_plate", "itm_k5_npc_civ_hunter_frock",
         "itm_bw_sp_vitzland_salet_heavy_2", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_solomon_cross_shield", "itm_k5_inq_silver_wing_partisan", "itm_winged_mace"],
         "wp_one_handed(250) | wp_two_handed(235) | wp_polearm(285)",
         True, False),
        ("knight_5_15",
         "itm_k5_inq_solomon_inquisitor_plate", "itm_k5_inq_ascetic_black_garb",
         "itm_bw_sp_vitzland_salet_guard_2", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_silver_engraved_pavise", "itm_k5_inq_nitre_lucerne_hammer", "itm_winged_mace"],
         "wp_one_handed(245) | wp_two_handed(240) | wp_polearm(280)",
         True, False),
        ("knight_5_16",
         "itm_k5_npc_battle_church_guard_3", "itm_k5_npc_civ_executioner_coat",
         "itm_bw_sp_vitzland_salet_heavy_2", "itm_k5_npc_civ_inquisitor_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_solomon_cross_shield", "itm_k5_inq_silver_wing_partisan", "itm_winged_mace"],
         "wp_one_handed(245) | wp_two_handed(230) | wp_polearm(280)",
         True, False),
        ("knight_5_17",
         "itm_k5_npc_battle_church_guard_2", "itm_k5_npc_civ_hunter_frock",
         "itm_bw_sp_vitzland_salet_guard", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_h_gauntlet",
         ["itm_k5_inq_silver_engraved_pavise", "itm_k5_inq_nitre_lucerne_hammer", "itm_winged_mace"],
         "wp_one_handed(240) | wp_two_handed(235) | wp_polearm(275)",
         True, False),
        ("knight_5_18",
         "itm_k5_npc_battle_church_guard_1", "itm_k5_inq_ascetic_black_garb",
         "itm_bw_sp_vitzland_salet_heavy_2", "itm_k5_npc_civ_buckle_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_solomon_cross_shield", "itm_k5_inq_blackwood_heavy_halberd", "itm_winged_mace"],
         "wp_one_handed(240) | wp_two_handed(230) | wp_polearm(275)",
         True, False),
        ("knight_5_19",
         "itm_k5_inq_nitre_halfplate", "itm_k5_npc_civ_executioner_coat",
         "itm_k5_inq_winged_iron_sallet", "itm_k5_npc_civ_inquisitor_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_inns_pc_zona_engineer_gauntlet",
         ["itm_k5_inq_st_raban_tower_shield", "itm_k5_inq_silver_wing_partisan", "itm_winged_mace"],
         "wp_one_handed(235) | wp_two_handed(225) | wp_polearm(270)",
         True, False),
        ("knight_5_20",
         "itm_k5_inq_nitre_halfplate", "itm_k5_npc_civ_hunter_frock",
         "itm_bw_sp_vitzland_salet_guard_2", "itm_k5_npc_civ_master_hat",
         "itm_k5_npc_battle_iron_greaves", "itm_hunter_boots",
         "itm_scale_gauntlets",
         ["itm_k5_inq_silver_engraved_pavise", "itm_k5_inq_nitre_lucerne_hammer", "itm_winged_mace"],
         "wp_one_handed(235) | wp_two_handed(230) | wp_polearm(270)",
         True, False),
    ]

    seen_pairs = set()
    for tid, ba, ca, bh, ch, bb, cb, glv, wpns, wpe, has_sh, has_rng in hero_specs:
        assert tid in TROOP_MAP, f"Hero {tid} missing in module_troops.py"
        assert (ba, bh) not in seen_pairs, f"Duplicate K5 Hero (battle_armor, battle_helm): {(ba, bh)} on {tid}"
        seen_pairs.add((ba, bh))
        assert_dual_hero(tid, ba, ca, bh, ch, bb, cb)
        # Ensure ZERO horses on any of the 22 K5 Heroes!
        for it in [ba, ca, bh, ch, bb, cb, glv] + wpns:
            assert (ITEM_MAP[it][3] & 0xFF) != itp_type_horse, f"Horse forbidden on K5 Hero {tid}: {it}"
        guar = ["boots", "armor", "helmet", "gloves"]
        clr = ["horse"]
        if has_sh:
            guar.append("shield")
        else:
            clr.append("shield")
        if has_rng:
            guar.append("ranged")
        else:
            clr.append("ranged")
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": guar,
            "clear_guarantee": clr,
            "wp_expr": wpe,
            "items": [ba, ca, bh, ch, bb, cb, glv] + wpns,
        }
    assert len(seen_pairs) == 22, f"Expected 22 unique K5 Hero silhouettes, got {len(seen_pairs)}"

    # =========================================================================
    # TIER 2: ALL 20 ACTIVE K5 LADIES (Salem Convent Sisters & Cloister Scholars)
    # =========================================================================
    k5_ladies = [
        "kingdom_5_lady_1", "kingdom_5_lady_2", "kingdom_5_lady_3", "kingdom_5_lady_4",
        "kingdom_5_5_wife", "kingdom_5_2b_wife_1", "kingdom_5_1c_daughter_1", "kingdom_5_2c_daughter_1",
        "kingdom_5_1c_wife_1", "kingdom_5_2c_wife_1", "kingdom_5_1c_daughter_2", "kingdom_5_2c_daughter_2",
        "kingdom_5_1b_wife", "kingdom_5_2b_wife_2", "kingdom_5_1c_daughter_3", "kingdom_5_lady_16",
        "kingdom_5_1c_wife_2", "kingdom_5_2c_wife_2", "kingdom_5_1c_daughter_4", "kingdom_5_lady_20",
    ]
    lady_ensembles = [
        ("itm_k5_lady_abbess_black_gown", "itm_k5_lady_sister_veil_a"),
        ("itm_k5_lady_battle_sister_habit", "itm_k5_lady_monastic_veil"),
        ("itm_k5_lady_convent_scholar_gown", "itm_k5_lady_monastic_veil"),
        ("itm_k5_lady_puritan_dress_a", "itm_k5_lady_sister_veil_a"),
        ("itm_k5_lady_abbess_black_gown", "itm_k5_lady_monastic_veil"),
        ("itm_k5_lady_battle_sister_habit", "itm_k5_lady_sister_veil_a"),
        ("itm_k5_lady_convent_scholar_gown", "itm_dac_black_hood"),
        ("itm_k5_lady_puritan_dress_a", "itm_dac_black_hood"),
        ("itm_k5_lady_puritan_dress_c", "itm_k5_lady_monastic_veil"),
        ("itm_k5_inq_ascetic_black_garb", "itm_k5_lady_sister_veil_a"),
    ]
    for idx, ltid in enumerate(k5_ladies):
        assert ltid in TROOP_MAP, f"Missing lady troop {ltid}"
        gown, veil = lady_ensembles[idx % len(lady_ensembles)]
        troops[ltid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
            "items": [gown, veil, "itm_hunter_boots"],
        }

    # =========================================================================
    # TIER 3: 27 TOWN NPCs (town_3 Veluca, town_5 Jelkala, town_15 Yalen x 9 roles)
    #         + 8 CASTLE SENESCHALS + 19 VILLAGE ELDERS + rhodok_merchant + rhodok_messenger
    # =========================================================================
    male_role_kits = {
        "mayor":            ["itm_k5_npc_civ_executioner_coat", "itm_k5_npc_civ_master_hat", "itm_hunter_boots"],
        "seneschal":        ["itm_k5_npc_civ_hunter_frock", "itm_k5_npc_civ_inquisitor_hat", "itm_hunter_boots"],
        "weaponsmith":      ["itm_k5_inq_ascetic_black_garb", "itm_k5_npc_civ_buckle_hat", "itm_hunter_boots"],
        "armorer":          ["itm_k5_inq_ascetic_black_garb", "itm_k5_inq_puritan_masked_hat_a", "itm_hunter_boots"],
        "merchant":         ["itm_k5_npc_civ_hunter_frock", "itm_k5_npc_civ_buckle_hat", "itm_hunter_boots"],
        "horse_merchant":   ["itm_k5_inq_ascetic_black_garb", "itm_k5_npc_civ_inquisitor_hat", "itm_hunter_boots"],
        "tavernkeeper":     ["itm_bw_sp_throd_robe_theocracy", "itm_k5_npc_civ_buckle_hat", "itm_hunter_boots"],
        "arena_master":     ["itm_k5_npc_civ_executioner_coat", "itm_k5_inq_puritan_masked_hat_b", "itm_hunter_boots"],
        "master_craftsman": ["itm_k5_npc_civ_hunter_frock", "itm_k5_npc_civ_master_hat", "itm_hunter_boots"],
    }
    female_role_kits = {
        "merchant":       ["itm_k5_lady_puritan_dress_a", "itm_dac_black_hood", "itm_hunter_boots"],
        "horse_merchant": ["itm_k5_lady_puritan_dress_c", "itm_dac_black_hood", "itm_hunter_boots"],
        "tavernkeeper":   ["itm_k5_lady_puritan_dress_c", "itm_k5_lady_sister_veil_a", "itm_hunter_boots"],
        "default":        ["itm_k5_lady_convent_scholar_gown", "itm_k5_lady_monastic_veil", "itm_hunter_boots"],
    }

    for tid in ("town_3", "town_5", "town_15"):
        for role in ("mayor", "seneschal", "weaponsmith", "armorer", "merchant", "horse_merchant", "tavernkeeper", "arena_master", "master_craftsman"):
            ntid = f"{tid}_{role}"
            assert ntid in TROOP_MAP, f"Missing town NPC {ntid}"
            is_fem = bool(TROOP_MAP[ntid][3] & tf_female)
            kit = female_role_kits.get(role, female_role_kits["default"]) if is_fem else male_role_kits[role]
            troops[ntid] = {
                "mode": "replace_all",
                "auto_fix_stats": False,
                "mounted": False,
                "guarantee": ["boots", "armor", "helmet"],
                "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
                "items": list(kit),
            }

    # 8 K5 Castle Seneschals
    for cid in ("castle_1", "castle_9", "castle_14", "castle_15", "castle_16", "castle_21", "castle_28", "castle_33"):
        stid = f"{cid}_seneschal"
        assert stid in TROOP_MAP, f"Missing castle seneschal {stid}"
        troops[stid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
            "items": ["itm_k5_npc_civ_executioner_coat", "itm_k5_npc_civ_inquisitor_hat", "itm_hunter_boots"],
        }

    # 19 K5 Village Elders
    k5_villages = [
        "village_9", "village_12", "village_23", "village_24", "village_26", "village_27",
        "village_39", "village_40", "village_46", "village_47", "village_59", "village_64",
        "village_68", "village_70", "village_73", "village_78", "village_79", "village_84", "village_90",
    ]
    elder_kits = [
        ["itm_k5_inq_ascetic_black_garb", "itm_k5_npc_civ_buckle_hat", "itm_hunter_boots"],
        ["itm_bw_sp_throd_robe_theocracy", "itm_k5_npc_civ_inquisitor_hat", "itm_hunter_boots"],
        ["itm_k5_npc_civ_hunter_frock", "itm_k5_npc_civ_master_hat", "itm_hunter_boots"],
        ["itm_bw_sp_throd_robe_black", "itm_k5_inq_puritan_masked_hat_a", "itm_hunter_boots"],
    ]
    for idx, vid in enumerate(k5_villages):
        etid = f"{vid}_elder"
        assert etid in TROOP_MAP, f"Missing village elder {etid}"
        troops[etid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
            "items": list(elder_kits[idx % len(elder_kits)]),
        }

    # Opening Quest Merchant (rhodok_merchant)
    troops["rhodok_merchant"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": False,
        "guarantee": ["boots", "armor", "helmet"],
        "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
        "items": [
            "itm_k5_npc_civ_executioner_coat",
            "itm_k5_npc_civ_master_hat",
            "itm_hunter_boots",
            "itm_gothic_hv_witch_rapier",
        ],
    }

    # Inquisition Mounted Courier (rhodok_messenger — SOLE mounted K5 NPC with free black horse!)
    troops["rhodok_messenger"] = {
        "mode": "replace_all",
        "auto_fix_stats": True,
        "mounted": True,
        "guarantee": ["boots", "armor", "helmet", "horse"],
        "clear_guarantee": ["gloves", "shield", "ranged"],
        "wp_expr": "wp_one_handed(100) | wp_crossbow(95)",
        "items": [
            "itm_k5_npc_civ_hunter_frock",
            "itm_k5_inq_puritan_masked_hat_a",
            "itm_hunter_boots",
            "itm_wf_morgan_black",
            "itm_gothic_hv_witch_rapier",
        ],
    }

    # Dynamic civilian pool used by common_enforce_rhodok_civilians
    k5_civ_items = {
        "itm_k5_inq_ascetic_black_garb", "itm_bw_sp_throd_robe_black", "itm_bw_sp_throd_robe_theocracy",
        "itm_k5_npc_civ_hunter_frock", "itm_k5_npc_civ_executioner_coat",
        "itm_k5_npc_civ_buckle_hat", "itm_k5_npc_civ_inquisitor_hat", "itm_k5_npc_civ_master_hat",
        "itm_k5_inq_puritan_masked_hat_a", "itm_dac_black_hood",
        "itm_hunter_boots",
        "itm_k5_lady_puritan_dress_a", "itm_k5_lady_puritan_dress_c",
        "itm_k5_lady_convent_scholar_gown", "itm_k5_lady_abbess_black_gown",
        "itm_k5_lady_sister_veil_a", "itm_k5_lady_monastic_veil",
    }
    k5_npc_items = set()
    for v in troops.values():
        k5_npc_items.update(v["items"])

    assert_no_cross_faction_overlap(k5_npc_items, k5_civ_items)

    with open(SPEC_OUT, "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": troops}, f, indent=2, ensure_ascii=False)
    print(f"Wrote K5 Phase 2 NPC spec ({len(troops)} troops: 22 foot Dual-Hero Lords + 20 Ladies + 27 Town + 8 Castle + 19 Village + 2 Special, 0 K1-K4 overlap) -> {SPEC_OUT}")


def patch_scripts_and_mission_templates():
    # 1. Protect fac_kingdom_5 Ladies inside script_add_lady_items in module_scripts.py
    scripts_path = os.path.join(MS_DIR, "module_scripts.py")
    ssrc = open(scripts_path, "r", encoding="utf-8").read()
    nl_s = "\r\n" if "\r\n" in ssrc else "\n"
    if "[K5_NPC_OVERHAUL]" not in ssrc:
        old_guard = (
            '\t(try_begin),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_1"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_2"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_3"),\n'
            '\t\t(eq, ":faction_no", "fac_kingdom_4"),\n'
            '\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits\n'
            '\t\t# [K2_NPC_OVERHAUL] fac_kingdom_2 ladies use curated outfits\n'
            '\t\t# [K3_NPC_OVERHAUL] fac_kingdom_3 ladies use curated outfits\n'
            '\t\t# [K4_NPC_OVERHAUL] fac_kingdom_4 ladies use curated outfits'
        )
        new_guard = (
            '\t(try_begin),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_1"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_2"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_3"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_4"),\n'
            '\t\t(eq, ":faction_no", "fac_kingdom_5"),\n'
            '\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits\n'
            '\t\t# [K2_NPC_OVERHAUL] fac_kingdom_2 ladies use curated outfits\n'
            '\t\t# [K3_NPC_OVERHAUL] fac_kingdom_3 ladies use curated outfits\n'
            '\t\t# [K4_NPC_OVERHAUL] fac_kingdom_4 ladies use curated outfits\n'
            '\t\t# [K5_NPC_OVERHAUL] fac_kingdom_5 ladies use curated outfits'
        )
        old_nl = old_guard.replace("\n", nl_s)
        new_nl = new_guard.replace("\n", nl_s)
        assert old_nl in ssrc, "Could not locate script_add_lady_items K1-K4 guard"
        ssrc = ssrc.replace(old_nl, new_nl, 1)
        with open(scripts_path, "w", encoding="utf-8") as f:
            f.write(ssrc)
        print("Patched script_add_lady_items in module_scripts.py to preserve fac_kingdom_5 lady outfits")
    else:
        print("script_add_lady_items already preserves fac_kingdom_5")

    # 2. Inject common_enforce_rhodok_civilians into module_mission_templates.py
    mt_path = os.path.join(MS_DIR, "module_mission_templates.py")
    src = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in src else "\n"

    trig_name = "common_enforce_rhodok_civilians"
    block = """common_enforce_rhodok_civilians = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (is_between, "$current_town", centers_begin, centers_end),
    (party_slot_eq, "$current_town", slot_center_original_faction, "fac_kingdom_5"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      (this_or_next|eq, ":troop_no", "trp_town_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_village_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_spy_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_farmer"),
      (this_or_next|eq, ":troop_no", "trp_farmer_from_bandit_village"),
      (eq, ":troop_no", "trp_townsman"),
      (try_for_range, ":slot", 0, 9),
        (agent_get_item_slot, ":cur_item", ":agent_no", ":slot"),
        (gt, ":cur_item", 0),
        (agent_unequip_item, ":agent_no", ":cur_item"),
      (try_end),
      (store_random_in_range, ":roll", 0, 5),
      (try_begin),
        (eq, ":roll", 0),
        (agent_equip_item, ":agent_no", "itm_k5_inq_ascetic_black_garb"),
        (agent_equip_item, ":agent_no", "itm_k5_npc_civ_buckle_hat"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_bw_sp_throd_robe_black"),
        (agent_equip_item, ":agent_no", "itm_dac_black_hood"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_k5_npc_civ_hunter_frock"),
        (agent_equip_item, ":agent_no", "itm_k5_npc_civ_inquisitor_hat"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_bw_sp_throd_robe_theocracy"),
        (agent_equip_item, ":agent_no", "itm_k5_inq_puritan_masked_hat_a"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 4),
        (agent_equip_item, ":agent_no", "itm_k5_npc_civ_executioner_coat"),
        (agent_equip_item, ":agent_no", "itm_k5_npc_civ_master_hat"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (try_end),
    (else_try),
      (this_or_next|eq, ":troop_no", "trp_town_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_village_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_spy_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_peasant_woman"),
      (eq, ":troop_no", "trp_follower_woman"),
      (try_for_range, ":slot", 0, 9),
        (agent_get_item_slot, ":cur_item", ":agent_no", ":slot"),
        (gt, ":cur_item", 0),
        (agent_unequip_item, ":agent_no", ":cur_item"),
      (try_end),
      (store_random_in_range, ":roll", 0, 5),
      (try_begin),
        (eq, ":roll", 0),
        (agent_equip_item, ":agent_no", "itm_k5_lady_puritan_dress_c"),
        (agent_equip_item, ":agent_no", "itm_dac_black_hood"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_k5_lady_puritan_dress_c"),
        (agent_equip_item, ":agent_no", "itm_k5_lady_sister_veil_a"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_k5_lady_puritan_dress_a"),
        (agent_equip_item, ":agent_no", "itm_k5_lady_monastic_veil"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_k5_lady_convent_scholar_gown"),
        (agent_equip_item, ":agent_no", "itm_dac_black_hood"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_k5_lady_abbess_black_gown"),
        (agent_equip_item, ":agent_no", "itm_k5_lady_sister_veil_a"),
        (agent_equip_item, ":agent_no", "itm_hunter_boots"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor_mt = "common_enforce_nord_civilians = ("
        assert anchor_mt in src, f"Missing {anchor_mt}"
        src = src.replace(anchor_mt, block + anchor_mt, 1)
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
        if line.strip() == "common_enforce_nord_civilians,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_nord_civilians ({attached} new templates)")


def patch_k5_lord_stats():
    """
    Apply All-On-Foot High-Commander stats to all 22 K5 Heroes in module_troops.py:
      - STR 24..30, Ironflesh 6..8, Power Strike 6..7, Shield 5..6,
        Athletics 4..5, Pathfinding 5..6, and ZERO Riding!
    """
    mt_path = os.path.join(MS_DIR, "module_troops.py")
    text = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in text else "\n"

    targets = {
        "kingdom_5_lord": (
            "str_30|agi_16|int_18|cha_24|level(42)",
            "knows_lord_1|knows_ironflesh_8|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_6|knows_leadership_9|knows_tactics_7|knows_weapon_master_6",
        ),
        "kingdom_5_pretender": (
            "str_27|agi_18|int_16|cha_22|level(38)",
            "knows_lord_1|knows_ironflesh_7|knows_power_strike_6|knows_shield_5|knows_athletics_5|knows_pathfinding_6|knows_leadership_8|knows_tactics_6|knows_weapon_master_6",
        ),
    }
    for i in range(1, 21):
        # High-tier foot commander spread across Stream A (1-7), B (8-13), C (14-20)
        s = 28 if i <= 7 else (24 if i <= 13 else 27)
        ir = 7 if i <= 7 or i >= 14 else 6
        ps = 7 if i <= 7 or i >= 14 else 6
        sh = 6 if i >= 14 or i <= 4 else 5
        ath = 5 if i % 2 == 1 else 4
        pf = 6 if i % 3 == 0 else 5
        lv = 36 if i <= 5 else (34 if i <= 12 else 32)
        targets[f"knight_5_{i}"] = (
            f"str_{s}|agi_15|int_14|cha_16|level({lv})",
            f"knows_ironflesh_{ir}|knows_power_strike_{ps}|knows_shield_{sh}|knows_athletics_{ath}|knows_pathfinding_{pf}|knows_leadership_6|knows_tactics_5|knows_weapon_master_5",
        )

    lines = text.splitlines()
    updated = 0
    attr_pat = r"(?:knight_attrib_\d+|lord_attrib|def_attrib|str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+)(?:\s*\|\s*level\(\d+\))?"
    sk_pat = r"(?:knight_skills_\d+(?:\|knows_[a-z0-9_|]+)?|knows_[a-z0-9_|]+)"

    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        for tid, (attr_rep, sk_rep) in targets.items():
            if stripped.startswith(f'["{tid}",'):
                # Locate the line carrying attributes/skills (same line or +1/+2)
                found_l = None
                for off in (0, 1, 2, 3):
                    if idx + off < len(lines) and re.search(sk_pat, lines[idx + off]):
                        found_l = idx + off
                        break
                assert found_l is not None, f"Could not find skill line for {tid}"
                new_line = lines[found_l]
                new_line, n1 = re.subn(attr_pat, attr_rep, new_line, count=1)
                if n1 == 0 and found_l > idx:
                    # Sometimes attrib is on previous line
                    prev_new, np = re.subn(attr_pat, attr_rep, lines[found_l - 1], count=1)
                    assert np == 1, f"Failed to patch attrib on {tid}: {lines[found_l-1]} / {lines[found_l]}"
                    lines[found_l - 1] = prev_new
                new_line, n2 = re.subn(sk_pat, sk_rep, new_line, count=1)
                assert n2 == 1, f"Failed to patch skills on {tid}: {lines[found_l]}"
                # Verify zero riding skill leaked via knows_lord_1 (check: knows_lord_1 has riding_4! Strip knows_lord_1!)
                new_line = new_line.replace("knows_lord_1|", "")
                lines[found_l] = new_line
                updated += 1
                break

    assert updated == len(targets), f"Expected {len(targets)} K5 hero stat patches, got {updated}"
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(lines) + nl)
    print(f"Patched K5 all-on-foot high-commander stats (ZERO riding!) on {updated} heroes in module_troops.py")


if __name__ == "__main__":
    if "--apply-stats" in sys.argv:
        patch_k5_lord_stats()
    else:
        build_spec()
        patch_scripts_and_mission_templates()
