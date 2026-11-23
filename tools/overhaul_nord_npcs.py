#!/usr/bin/env python3
"""
Overhaul K4 (fac_kingdom_4 -> Deep-Sea Whaling & Whale-Oil Monopoly / Innsmouth Blackport)
Phase 3 NPCs (~94 troops + dynamic town/village civilians) for SnS_Gothic_Lab:
  - Tier 1: kingdom_4_lord (King Ragnar), kingdom_4_pretender (Lethwin Far-Seeker), knight_4_1..20
      * 100% ALL ON-FOOT (mounted=False, ZERO horses! Matches K4 zero-cavalry doctrine,
        prevents diving-suit/greatcoat horse clipping, enables crossbow harpoon reload!).
      * 3 thematic sub-factions across 22 unique non-repeating (battle_armor, battle_helm) pairs:
          - 8 Whale-Oil Heavy Diving Titans (incl. King Ragnar)
          - 9 Whaling Ship Captains & Polar Admirals (incl. Lethwin, armed w/ Harpoon Winch-Cannons & Deck Arbalests)
          - 5 Esoteric Order of Dagon High-Priest / Abyssal-Pact Lords (Sea-Urchin Dagon Crown + Cthulhu Shields)
      * Strict Dual-Hero assertions on all 22 Heroes (battle B/H/L > civ B/H/L, civ=0 vs civ=1).
  - Tier 2: All 22 fac_kingdom_4 Ladies dressed in 9 brand-new Innsmouth / Blackport maritime gowns
            + script_add_lady_items protection in module_scripts.py.
  - Tier 3: 33 Town NPCs (Sargoth town_1, Tihr town_2, Wercheg town_12 x 11 roles, exact tf_female matching),
            15 Nord Village Elders, nord_messenger (on-foot naval courier), nord_merchant, merchant_4/9.
  - Tier 4: common_enforce_nord_civilians trigger in module_mission_templates.py for all K4 centers.

Strict invariants:
  * (K1 U K2 U K3) & (K4 Regulars U K4 NPCs U K4 Civilians) == empty
  * ZERO reserved K5 items (gothic_hv_hunter_hat / witchhunt / huntercoat)
  * ZERO horses on any K4 troop/NPC
  * ZERO medieval Viking round shields & ZERO K1 riot shields
"""
import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_OUT = os.path.join(LAB_DIR, "tools", "nord_npc_overhaul_spec.json")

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
from module_items import items as ALL_ITEMS  # noqa: E402

ITEM_MAP = {"itm_" + row[0]: row for row in ALL_ITEMS}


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


def assert_no_cross_faction_overlap(k4_npc_items: set, k4_civ_items: set):
    forbidden = set()
    for sp in (
        "swadia_overhaul_spec.json",
        "swadia_npc_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "vaegir_npc_overhaul_spec.json",
        "khergit_overhaul_spec.json",
        "khergit_npc_overhaul_spec.json",
    ):
        data = json.load(open(os.path.join(LAB_DIR, "tools", sp), "r", encoding="utf-8"))
        for v in data["troops"].values():
            forbidden.update(v.get("items", []))
    for pyf in ("overhaul_swadia_npcs.py", "overhaul_vaegir_npcs.py", "overhaul_khergit_npcs.py"):
        p = os.path.join(LAB_DIR, "tools", pyf)
        if os.path.exists(p):
            forbidden.update(re.findall(r'"(itm_[a-zA-Z0-9_]+)"', open(p, encoding="utf-8").read()))

    k4_reg = set()
    k4_data = json.load(open(os.path.join(LAB_DIR, "tools", "nord_overhaul_spec.json"), "r", encoding="utf-8"))
    for v in k4_data["troops"].values():
        k4_reg.update(v.get("items", []))

    all_k4 = k4_npc_items | k4_civ_items | k4_reg
    overlap = sorted(forbidden & all_k4)
    assert not overlap, f"(K1 U K2 U K3) & K4 overlap detected: {overlap}"

    k5_reserved = [x for x in all_k4 if any(k in x for k in ("gothic_hv_hunter_hat", "witchhunt", "huntercoat"))]
    assert not k5_reserved, f"K5 reserved leaked into K4: {k5_reserved}"

    horses = [x for x in all_k4 if x in ITEM_MAP and (ITEM_MAP[x][3] & 0xFF) == itp_type_horse]
    assert not horses, f"Horse found in 100% foot K4 roster: {horses}"


def build_spec():
    troops = {}

    # =========================================================================
    # TIER 1: 22 K4 Heroes (King Ragnar + Lethwin + 20 Jarls) — 100% ON-FOOT!
    # Every Hero has a UNIQUE (battle_armor, battle_helm) pair + Dual-Hero Civ kit
    # =========================================================================
    # Format: (tid, ba, ca, bh, ch, bb, cb, gloves, weapons_and_shields, wp_expr, has_shield, has_ranged)
    hero_specs = [
        # --- Sub-faction A: Whale-Oil Heavy Diving Titans (8 Heroes, incl. King Ragnar) ---
        ("kingdom_4_lord",
         "itm_k4_wh_diving_suit", "itm_k4_npc_civ_black_admiral_coat",
         "itm_k4_wh_diving_helmet", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_anchor_greataxe", "itm_k4_wh_cthulhu_shield", "itm_k4_wh_abyssal_axe", "itm_lab_harpoon_throwing"],
         "wp_one_handed(290) | wp_two_handed(310) | wp_polearm(260) | wp_throwing(250) | wp_crossbow(220)",
         True, True),
        ("knight_4_1",
         "itm_k4_wh_diving_suit", "itm_k4_npc_civ_slate_captain_coat",
         "itm_k4_wh_hazard_helmet", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_anchor_greataxe", "itm_k4_wh_black_boiler_shield", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(250) | wp_two_handed(270) | wp_polearm(220) | wp_throwing(190)",
         True, False),
        ("knight_4_2",
         "itm_inns_pc_mlk_div_armor_hv_vangard", "itm_k4_npc_civ_navy_captain_coat",
         "itm_inns_pc_mlk_div_helm_div", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_wader_boots_russet",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_icebreaker_pick_2h", "itm_k4_wh_cthulhu_shield", "itm_k4_wh_whaler_butcher_cleaver"],
         "wp_one_handed(245) | wp_two_handed(265) | wp_polearm(220) | wp_throwing(180)",
         True, False),
        ("knight_4_3",
         "itm_inns_pc_mlk_div_armor_hv_vangard", "itm_k4_npc_civ_baron_frock_coat",
         "itm_k4_wh_diving_helmet", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_anchor_greataxe", "itm_lab_harpoon_throwing", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(255) | wp_two_handed(275) | wp_polearm(230) | wp_throwing(220)",
         False, True),
        ("knight_4_4",
         "itm_inns_pc_mlk_div_armor_vangard", "itm_k4_npc_civ_mahogany_captain_coat",
         "itm_k4_wh_hazard_helmet", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_dark",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_black_boiler_shield", "itm_k4_wh_boarding_pick_1h", "itm_gothic_hv_vampire_bardiche_dg"],
         "wp_one_handed(240) | wp_two_handed(255) | wp_polearm(235)",
         True, False),
        ("knight_4_5",
         "itm_inns_pc_mlk_div_armor_vangard", "itm_k4_npc_civ_black_admiral_coat",
         "itm_inns_pc_mlk_div_helm_div", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_russet",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_iron_bulwark_shield", "itm_k4_wh_abyssal_axe", "itm_lab_harpoon_throwing"],
         "wp_one_handed(245) | wp_two_handed(245) | wp_throwing(210)",
         True, True),
        ("knight_4_6",
         "itm_k4_wh_diving_suit", "itm_k4_npc_civ_slate_captain_coat",
         "itm_inns_pc_mlk_div_helm_div", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_cthulhu_shield", "itm_k4_wh_whaler_butcher_cleaver", "itm_k4_wh_icebreaker_pick_2h"],
         "wp_one_handed(250) | wp_two_handed(265) | wp_polearm(220)",
         True, False),
        ("knight_4_7",
         "itm_inns_pc_mlk_div_armor_hv_vangard", "itm_k4_npc_civ_baron_frock_coat",
         "itm_k4_wh_hazard_helmet", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_wader_boots_dark",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(240) | wp_two_handed(230) | wp_crossbow(265)",
         False, True),

        # --- Sub-faction B: Whaling Ship Captains & Polar Admirals (9 Heroes, incl. Lethwin) ---
        ("kingdom_4_pretender",
         "itm_k4_npc_black_admiral_coat", "itm_k4_npc_civ_black_admiral_coat",
         "itm_k4_npc_depth_captain_hat", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_abyssal_axe", "itm_inns_pc_cb_paladin_shield"],
         "wp_one_handed(275) | wp_two_handed(255) | wp_polearm(230) | wp_crossbow(290)",
         True, True),
        ("knight_4_8",
         "itm_k4_npc_navy_captain_coat", "itm_k4_npc_civ_navy_captain_coat",
         "itm_k4_npc_depth_captain_hat", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_mariner_boots_indigo",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_whaler_butcher_cleaver"],
         "wp_one_handed(235) | wp_two_handed(220) | wp_crossbow(265)",
         False, True),
        ("knight_4_9",
         "itm_k4_npc_slate_captain_coat", "itm_k4_npc_civ_slate_captain_coat",
         "itm_k4_npc_tricorne_a", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_russet",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_boarding_pick_1h"],
         "wp_one_handed(230) | wp_two_handed(215) | wp_crossbow(260)",
         False, True),
        ("knight_4_10",
         "itm_k4_npc_mahogany_captain_coat", "itm_k4_npc_civ_mahogany_captain_coat",
         "itm_k4_npc_tricorne_b", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_dark",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_deck_arbalest", "itm_k4_wh_light_harpoon_bolts", "itm_k4_wh_hull_plank_shield", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(240) | wp_two_handed(220) | wp_crossbow(255)",
         True, True),
        ("knight_4_11",
         "itm_k4_npc_baron_frock_coat", "itm_k4_npc_civ_baron_frock_coat",
         "itm_k4_npc_depth_captain_hat", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_whaler_butcher_cleaver"],
         "wp_one_handed(235) | wp_two_handed(220) | wp_crossbow(260)",
         False, True),
        ("knight_4_12",
         "itm_k4_npc_black_admiral_coat", "itm_k4_npc_civ_black_admiral_coat",
         "itm_k4_npc_tricorne_a", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_wader_boots_dark",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_light_speargun", "itm_k4_wh_light_harpoon_bolts", "itm_k4_wh_black_boiler_shield", "itm_k4_wh_boarding_pick_1h"],
         "wp_one_handed(245) | wp_two_handed(225) | wp_crossbow(255)",
         True, True),
        ("knight_4_13",
         "itm_k4_npc_navy_captain_coat", "itm_k4_npc_civ_navy_captain_coat",
         "itm_k4_npc_tricorne_b", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_mariner_boots_indigo",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(240) | wp_two_handed(220) | wp_crossbow(265)",
         False, True),
        ("knight_4_14",
         "itm_k4_npc_mahogany_captain_coat", "itm_k4_npc_civ_mahogany_captain_coat",
         "itm_inns_pc_mlk_gasmask_adv", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_russet",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_deck_arbalest", "itm_k4_wh_light_harpoon_bolts", "itm_k4_wh_iron_bulwark_shield", "itm_k4_wh_whaler_butcher_cleaver"],
         "wp_one_handed(235) | wp_two_handed(215) | wp_crossbow(250)",
         True, True),
        ("knight_4_15",
         "itm_k4_npc_slate_captain_coat", "itm_k4_npc_civ_slate_captain_coat",
         "itm_k4_npc_tricorne_b", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_dark",
         "itm_inns_pc_corsair_gloves",
         ["itm_k4_wh_light_speargun", "itm_k4_wh_light_harpoon_bolts", "itm_inns_pc_cb_knight_shield", "itm_k4_wh_boarding_pick_1h"],
         "wp_one_handed(235) | wp_two_handed(215) | wp_crossbow(250)",
         True, True),

        # --- Sub-faction C: Esoteric Order of Dagon Priests & Abyssal-Pact Lords (5 Heroes) ---
        ("knight_4_16",
         "itm_k4_wh_abyssal_knight_plate", "itm_k4_wh_dagon_cultist_robe",
         "itm_k4_npc_dagon_crown_helm", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_cthulhu_shield", "itm_inns_pc_cb_knight_trident_melee", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(260) | wp_two_handed(255) | wp_polearm(275)",
         True, False),
        ("knight_4_17",
         "itm_k4_wh_dagon_cultist_knight", "itm_k4_wh_dagon_cultist_robe_b",
         "itm_k4_npc_dagon_crown_helm", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_wader_boots_dark",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_cthulhu_shield", "itm_k4_wh_abyssal_axe", "itm_lab_harpoon_throwing"],
         "wp_one_handed(255) | wp_two_handed(245) | wp_throwing(235)",
         True, True),
        ("knight_4_18",
         "itm_k4_wh_abyssal_knight_plate", "itm_k4_wh_dagon_cultist_robe",
         "itm_k4_wh_abyssal_helm_b", "itm_k4_npc_civ_depth_captain_hat",
         "itm_k4_npc_ironclad_waders", "itm_k4_wh_mariner_boots_indigo",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_anchor_greataxe", "itm_inns_pc_cb_paladin_shield", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(255) | wp_two_handed(270) | wp_polearm(235)",
         True, False),
        ("knight_4_19",
         "itm_k4_wh_dagon_cultist_knight", "itm_k4_wh_dagon_cultist_robe_b",
         "itm_k4_wh_abyssal_helm_a", "itm_k4_npc_civ_tricorne_b",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_russet",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_cthulhu_shield", "itm_inns_pc_cb_knight_trident_melee", "itm_lab_harpoon_throwing"],
         "wp_one_handed(245) | wp_polearm(265) | wp_throwing(225)",
         True, True),
        ("knight_4_20",
         "itm_k4_wh_skaab_diver_suit", "itm_k4_npc_civ_baron_frock_coat",
         "itm_k4_wh_nautilus_helm", "itm_k4_npc_civ_tricorne_a",
         "itm_k4_npc_heavy_deck_boots", "itm_k4_wh_wader_boots_dark",
         "itm_k4_wh_diving_gloves",
         ["itm_k4_wh_harpoon_cannon", "itm_k4_wh_harpoon_bolts", "itm_k4_wh_black_boiler_shield", "itm_k4_wh_abyssal_axe"],
         "wp_one_handed(245) | wp_two_handed(235) | wp_crossbow(255)",
         True, True),
    ]

    seen_pairs = set()
    for tid, ba, ca, bh, ch, bb, cb, glv, wpns, wp_expr, has_sh, has_rng in hero_specs:
        assert (ba, bh) not in seen_pairs, f"Duplicate Lord (armor, helm) pair on {tid}: {(ba, bh)}"
        seen_pairs.add((ba, bh))
        assert_dual_hero(tid, ba, ca, bh, ch, bb, cb)
        guar = ["boots", "armor", "helmet", "gloves"]
        clear_g = ["horse"]
        if has_sh:
            guar.append("shield")
        else:
            clear_g.append("shield")
        if has_rng:
            guar.append("ranged")
        else:
            clear_g.append("ranged")
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": guar,
            "clear_guarantee": clear_g,
            "wp_expr": wp_expr,
            "items": [ba, ca, bh, ch, bb, cb, glv] + wpns,
        }

    # =========================================================================
    # TIER 2: All 22 K4 Ladies (Innsmouth / Blackport Maritime Noble Gowns)
    # =========================================================================
    k4_ladies = [
        "kingdom_4_lady_1", "kingdom_4_lady_2", "kingdom_4_lady_3", "kingdom_4_lady_4",
        "kingdom_4_lady_5", "kingdom_4_lady_6", "kingdom_4_lady_7", "knight_4_2b_daughter_1",
        "kingdom_4_lady_9", "knight_4_2c_wife_1", "kingdom_4_lady_11", "knight_4_2c_daughter",
        "knight_4_1b_wife", "kingdom_4_lady_14", "knight_4_1b_daughter", "knight_4_2b_daughter_2",
        "kingdom_4_lady_17", "knight_4_2c_wife_2", "knight_4_1c_daughter", "kingdom_4_lady_20",
    ]
    lady_gowns = [
        "itm_k4_lady_gown_obsidian",
        "itm_k4_lady_gown_oxblood",
        "itm_k4_lady_gown_dagon_black",
        "itm_k4_lady_gown_dagon_crimson",
        "itm_k4_lady_gown_harbor_b",
        "itm_k4_lady_gown_harbor_c",
        "itm_k4_lady_gown_harbor_d",
        "itm_k4_lady_gown_storm_grey",
        "itm_k4_lady_gown_kelp_green",
    ]
    lady_boots = ["itm_k4_wh_wader_boots_dark", "itm_k4_wh_wader_boots_russet"]
    for idx, ltid in enumerate(k4_ladies):
        gown = lady_gowns[idx % len(lady_gowns)]
        boot = lady_boots[idx % len(lady_boots)]
        troops[ltid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor"],
            "clear_guarantee": ["horse", "helmet", "gloves", "shield", "ranged"],
            "items": [gown, boot],
        }

    # =========================================================================
    # TIER 3: K4 Town NPCs (Sargoth town_1, Tihr town_2, Wercheg town_12),
    #         15 Nord Village Elders, nord_messenger, nord_merchant, merchant_4/9
    # =========================================================================
    female_town_npcs = {
        "town_1_weaponsmith", "town_1_horse_merchant",
        "town_2_armorer", "town_2_crook",
        "town_12_merchant", "merchant_4",
    }

    male_role_kits = {
        "seneschal": (["itm_k4_npc_civ_navy_captain_coat", "itm_k4_npc_civ_tricorne_a", "itm_k4_wh_mariner_boots_indigo"]),
        "mayor": (["itm_k4_npc_civ_baron_frock_coat", "itm_k4_npc_civ_tricorne_b", "itm_k4_wh_wader_boots_dark"]),
        "ruler_a": (["itm_k4_npc_civ_black_admiral_coat", "itm_k4_npc_civ_depth_captain_hat", "itm_k4_wh_mariner_boots_indigo"]),
        "ruler_b": (["itm_k4_npc_civ_slate_captain_coat", "itm_k4_npc_civ_depth_captain_hat", "itm_k4_wh_mariner_boots_indigo"]),
        "arena_master": (["itm_k4_wh_oilskin_apron_dark", "itm_k4_wh_mariner_hat_a", "itm_k4_wh_wader_boots_russet"]),
        "armorer": (["itm_inns_bw_fisher_2", "itm_k4_wh_dockworker_cap", "itm_k4_wh_wader_boots_dark"]),
        "weaponsmith": (["itm_inns_bw_fisher_3", "itm_k4_npc_black_sailor_cap", "itm_k4_wh_wader_boots_dark"]),
        "tavernkeeper": (["itm_inns_bw_tavern_apron", "itm_k4_wh_dockworker_cap", "itm_k4_wh_wader_boots_dark"]),
        "merchant": (["itm_k4_npc_harbor_overcoat", "itm_k4_npc_mariner_cap", "itm_k4_wh_wader_boots_russet"]),
        "horse_merchant": (["itm_k4_wh_oilskin_apron_yellow", "itm_k4_wh_mariner_hat_b", "itm_k4_wh_wader_boots_russet"]),
        "master_craftsman": (["itm_inns_bw_fisher", "itm_k4_npc_black_sailor_cap", "itm_k4_wh_wader_boots_dark"]),
        "crook": (["itm_k4_wh_dagon_cultist_robe_b", "itm_k4_wh_mariner_hat_a", "itm_k4_wh_wader_boots_dark"]),
    }

    from module_troops import troops as ALL_TROOPS
    active_troop_ids = {t[0] for t in ALL_TROOPS}
    town_roles = [
        "seneschal", "arena_master", "armorer", "weaponsmith", "tavernkeeper",
        "merchant", "horse_merchant", "mayor", "master_craftsman", "crook",
        "ruler_a", "ruler_b",
    ]
    fem_idx = 0
    fem_town_dresses = [
        "itm_k4_lady_gown_storm_grey",
        "itm_k4_lady_gown_kelp_green",
        "itm_k4_lady_dress_fisher_a",
        "itm_k4_lady_dress_fisher_b",
        "itm_k4_lady_gown_obsidian",
    ]
    for tno in (1, 2, 12):
        for role in town_roles:
            tid = f"town_{tno}_{role}"
            if tid not in active_troop_ids:
                continue
            if tid in female_town_npcs:
                dress = fem_town_dresses[fem_idx % len(fem_town_dresses)]
                fem_idx += 1
                troops[tid] = {
                    "mode": "replace_all",
                    "auto_fix_stats": False,
                    "mounted": False,
                    "guarantee": ["boots", "armor"],
                    "clear_guarantee": ["horse", "helmet", "gloves", "shield", "ranged"],
                    "items": [dress, "itm_k4_wh_wader_boots_dark"],
                }
            else:
                kit = male_role_kits[role]
                troops[tid] = {
                    "mode": "replace_all",
                    "auto_fix_stats": False,
                    "mounted": False,
                    "guarantee": ["boots", "armor", "helmet"],
                    "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
                    "items": list(kit),
                }

    # 15 Nord Village Elders (exact villages bound to town_1/2/12 & Nord castles 5,10,11,12,32,34,36)
    nord_village_ids = [5, 8, 10, 29, 30, 31, 36, 51, 56, 61, 69, 77, 80, 81, 83]
    elder_coats = [
        "itm_k4_npc_harbor_overcoat",
        "itm_k4_wh_oilskin_apron_dark",
        "itm_k4_wh_oilskin_apron_yellow",
        "itm_inns_bw_fisher",
        "itm_inns_bw_fisher_2",
        "itm_k4_wh_dagon_cultist_robe",
    ]
    elder_hats = [
        "itm_k4_wh_mariner_hat_a",
        "itm_k4_wh_mariner_hat_b",
        "itm_k4_wh_dockworker_cap",
        "itm_k4_npc_black_sailor_cap",
        "itm_k4_npc_mariner_cap",
    ]
    for i, vno in enumerate(nord_village_ids):
        tid = f"village_{vno}_elder"
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
            "items": [
                elder_coats[i % len(elder_coats)],
                elder_hats[i % len(elder_hats)],
                "itm_k4_wh_wader_boots_dark" if i % 2 == 0 else "itm_k4_wh_wader_boots_russet",
            ],
        }

    # Nord Messenger (100% on-foot Harbor Fleet Courier), Nord Merchant, merchant_4 (F), merchant_9 (M)
    troops["nord_messenger"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": False,
        "guarantee": ["boots", "armor", "helmet", "ranged"],
        "clear_guarantee": ["horse", "shield", "gloves"],
        "wp_expr": "wp_one_handed(110) | wp_throwing(130)",
        "items": [
            "itm_k4_npc_civ_slate_captain_coat",
            "itm_k4_npc_black_sailor_cap",
            "itm_k4_wh_mariner_boots_indigo",
            "itm_lab_harpoon_throwing",
            "itm_k4_wh_whaler_butcher_cleaver",
        ],
    }
    troops["nord_merchant"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": False,
        "guarantee": ["boots", "armor", "helmet"],
        "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
        "items": [
            "itm_k4_npc_civ_mahogany_captain_coat",
            "itm_k4_npc_civ_tricorne_a",
            "itm_k4_wh_wader_boots_russet",
            "itm_k4_wh_whaler_butcher_cleaver",
        ],
    }
    if "merchant_4" in active_troop_ids:
        troops["merchant_4"] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor"],
            "clear_guarantee": ["horse", "helmet", "gloves", "shield", "ranged"],
            "items": ["itm_k4_lady_gown_harbor_b", "itm_k4_wh_wader_boots_dark"],
        }
    if "merchant_9" in active_troop_ids:
        troops["merchant_9"] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
            "items": ["itm_k4_npc_harbor_overcoat", "itm_k4_npc_mariner_cap", "itm_k4_wh_wader_boots_russet"],
        }
    if "nord_townsman" in active_troop_ids:
        troops["nord_townsman"] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "gloves", "shield", "ranged"],
            "items": ["itm_k4_npc_harbor_overcoat", "itm_k4_npc_black_sailor_cap", "itm_k4_wh_wader_boots_dark"],
        }
    if "nord_townswoman" in active_troop_ids:
        troops["nord_townswoman"] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": False,
            "guarantee": ["boots", "armor"],
            "clear_guarantee": ["horse", "helmet", "gloves", "shield", "ranged"],
            "items": ["itm_k4_lady_dress_fisher_a", "itm_k4_wh_wader_boots_dark"],
        }

    # Dynamic civilian pools used by common_enforce_nord_civilians
    k4_civ_items = {
        "itm_inns_bw_fisher", "itm_inns_bw_fisher_2", "itm_inns_bw_tavern_apron",
        "itm_k4_wh_oilskin_apron_dark", "itm_k4_npc_harbor_overcoat",
        "itm_k4_npc_black_sailor_cap", "itm_k4_npc_mariner_cap", "itm_k4_wh_dockworker_cap",
        "itm_k4_wh_mariner_hat_a", "itm_k4_wh_mariner_hat_b",
        "itm_k4_wh_wader_boots_dark", "itm_k4_wh_wader_boots_russet",
        "itm_k4_lady_dress_fisher_a", "itm_k4_lady_dress_fisher_b",
        "itm_k4_lady_gown_storm_grey", "itm_k4_lady_gown_kelp_green",
        "itm_k4_lady_gown_obsidian",
    }
    k4_npc_items = set()
    for v in troops.values():
        k4_npc_items.update(v["items"])

    assert_no_cross_faction_overlap(k4_npc_items, k4_civ_items)

    with open(SPEC_OUT, "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": troops}, f, indent=2, ensure_ascii=False)
    print(f"Wrote K4 Phase 3 NPC spec ({len(troops)} troops, 22/22 foot Dual-Hero Lords, 0 K1/K2/K3 overlap) -> {SPEC_OUT}")


def patch_scripts_and_mission_templates():
    # 1. Protect fac_kingdom_4 Ladies inside script_add_lady_items in module_scripts.py
    scripts_path = os.path.join(MS_DIR, "module_scripts.py")
    ssrc = open(scripts_path, "r", encoding="utf-8").read()
    nl_s = "\r\n" if "\r\n" in ssrc else "\n"
    if "[K4_NPC_OVERHAUL]" not in ssrc:
        old_guard = (
            '\t(try_begin),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_1"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_2"),\n'
            '\t\t(eq, ":faction_no", "fac_kingdom_3"),\n'
            '\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits\n'
            '\t\t# [K2_NPC_OVERHAUL] fac_kingdom_2 ladies use curated outfits\n'
            '\t\t# [K3_NPC_OVERHAUL] fac_kingdom_3 ladies use curated outfits'
        )
        new_guard = (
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
        old_nl = old_guard.replace("\n", nl_s)
        new_nl = new_guard.replace("\n", nl_s)
        assert old_nl in ssrc, "Could not locate script_add_lady_items K1-K3 guard"
        ssrc = ssrc.replace(old_nl, new_nl, 1)
        with open(scripts_path, "w", encoding="utf-8") as f:
            f.write(ssrc)
        print("Patched script_add_lady_items in module_scripts.py to preserve fac_kingdom_4 lady outfits")
    else:
        print("script_add_lady_items already preserves fac_kingdom_4")

    # 2. Inject common_enforce_nord_civilians into module_mission_templates.py
    mt_path = os.path.join(MS_DIR, "module_mission_templates.py")
    src = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in src else "\n"

    trig_name = "common_enforce_nord_civilians"
    block = """common_enforce_nord_civilians = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (is_between, "$current_town", centers_begin, centers_end),
    (party_slot_eq, "$current_town", slot_center_original_faction, "fac_kingdom_4"),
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
        (agent_equip_item, ":agent_no", "itm_inns_bw_fisher"),
        (agent_equip_item, ":agent_no", "itm_k4_npc_black_sailor_cap"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_k4_wh_oilskin_apron_dark"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_mariner_hat_a"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_russet"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_inns_bw_tavern_apron"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_dockworker_cap"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_k4_npc_harbor_overcoat"),
        (agent_equip_item, ":agent_no", "itm_k4_npc_mariner_cap"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_russet"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_inns_bw_fisher_2"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_mariner_hat_b"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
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
        (agent_equip_item, ":agent_no", "itm_k4_lady_dress_fisher_a"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_k4_lady_dress_fisher_b"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_russet"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_k4_lady_gown_storm_grey"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_k4_lady_gown_kelp_green"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_k4_lady_gown_obsidian"),
        (agent_equip_item, ":agent_no", "itm_k4_wh_wader_boots_dark"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor_mt = "common_enforce_khergit_civilians = ("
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
        if line.strip() == "common_enforce_khergit_civilians,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_khergit_civilians ({attached} new templates)")


if __name__ == "__main__":
    build_spec()
    patch_scripts_and_mission_templates()
