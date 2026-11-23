#!/usr/bin/env python3
"""
Overhaul K3 (fac_kingdom_3 -> Weird-West Rail Syndicate, Frontier Marshals & Plains Allies)
Phase 2 NPCs (96 troops + dynamic town/village civilians) for SnS_Gothic_Lab:
  - Tier 1: kingdom_3_lord (Sanjar Khan), kingdom_3_pretender (Dustum Khan), knight_3_1..20 (ALL 22 mounted!)
      * Strictly 2 Native American Warlords: knight_3_9 (Apache) & knight_3_10 (Comanche)
      * Other 18 Lords + 2 Khans: non-repetitive Frontier Mining Marshals / Rail Barons (ZERO medieval/Calradian armor!)
      * Handheld Cranked Gatling (itm_kherg_hand_gatling) on Khans + senior Barons; all primary firearms horseback-legal!
  - Tier 2: kingdom_3_lady_1..20 (lady_17 Apache sister of knight_3_9, lady_18 Comanche sister of knight_3_10, + 18 distinct Frontier/Salon gowns)
  - Tier 3: khergit_messenger (mounted), khergit_merchant, khergit_townsman, khergit_townswoman,
            36 Town NPCs (town_10/14/17/18 x 9 roles, exact tf_female matching), 14 Village Elders
  - Tier 4: common_enforce_khergit_civilians trigger in module_mission_templates.py + script_add_lady_items patch in module_scripts.py

Strict invariants:
  * (K1 U K2) & (K3 Regulars U K3 NPCs U K3 Civilians) == empty
  * ZERO reserved gothic_hv_hunter* / witchhunt* / huntercoat* (reserved for K5)
  * Dual-Hero assertions on all 22 Lords (battle armor/hat/boots > civ armor/hat/boots, civ=1 vs civ=0)
"""
import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_OUT = os.path.join(LAB_DIR, "tools", "khergit_npc_overhaul_spec.json")

sys.path.insert(0, MS_DIR)
from header_items import (  # noqa: E402
    get_body_armor,
    get_head_armor,
    get_leg_armor,
    itp_cant_use_on_horseback,
    itp_civilian,
    itp_type_body_armor,
    itp_type_foot_armor,
    itp_type_head_armor,
    itp_type_horse,
    itp_type_musket,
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
        "cant_horse": bool(fl & itp_cant_use_on_horseback),
        "B": get_body_armor(stats),
        "H": get_head_armor(stats),
        "L": get_leg_armor(stats),
    }


def assert_dual_hero(tid: str, battle_armor: str, civ_armor: str, battle_helm: str, civ_hat: str, battle_boots: str, civ_boots: str):
    ba, ca = item_meta(battle_armor), item_meta(civ_armor)
    bh, ch = item_meta(battle_helm), item_meta(civ_hat)
    bb, cb = item_meta(battle_boots), item_meta(civ_boots)
    assert ba["type"] == itp_type_body_armor and ba["civ"] == 0, f"{tid}: {battle_armor} not battle body armor"
    assert ca["type"] == itp_type_body_armor and ca["civ"] == 1, f"{tid}: {civ_armor} not civilian body armor"
    assert ba["B"] > ca["B"], f"{tid}: battle B({ba['B']}) <= civ B({ca['B']})"
    assert bh["type"] == itp_type_head_armor and bh["civ"] == 0, f"{tid}: {battle_helm} not battle helm"
    assert ch["type"] == itp_type_head_armor and ch["civ"] == 1, f"{tid}: {civ_hat} not civ hat"
    assert bh["H"] > ch["H"], f"{tid}: battle H({bh['H']}) <= civ H({ch['H']})"
    assert bb["type"] == itp_type_foot_armor and bb["civ"] == 0, f"{tid}: {battle_boots} not battle boots"
    assert cb["type"] == itp_type_foot_armor and cb["civ"] == 1, f"{tid}: {civ_boots} not civ boots"
    assert bb["L"] > cb["L"], f"{tid}: battle L({bb['L']}) <= civ L({cb['L']})"


def assert_no_k1_k2_overlap(k3_npc_items: set, k3_civ_items: set):
    forbidden_other = set()
    for sp in [
        "swadia_overhaul_spec.json",
        "swadia_npc_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "vaegir_npc_overhaul_spec.json",
    ]:
        data = json.load(open(os.path.join(LAB_DIR, "tools", sp), "r", encoding="utf-8"))
        for v in data["troops"].values():
            forbidden_other.update(v.get("items", []))
    # Also check K3 regular spec stays disjoint from K1 & K2
    k3_reg = set()
    k3_data = json.load(open(os.path.join(LAB_DIR, "tools", "khergit_overhaul_spec.json"), "r", encoding="utf-8"))
    for v in k3_data["troops"].values():
        k3_reg.update(v.get("items", []))

    all_k3 = k3_npc_items | k3_civ_items | k3_reg
    overlap = sorted(forbidden_other & all_k3)
    assert not overlap, f"K1/K2 vs K3 overlap detected: {overlap}"

    k5_reserved = [x for x in all_k3 if any(k in x for k in ("gothic_hv_hunter_hat", "witchhunt", "huntercoat"))]
    assert not k5_reserved, f"K5 reserved items leaked into K3: {k5_reserved}"


def build_spec():
    troops = {}

    # ------------------------------------------------------------------
    # TIER 1: Khans & 20 Lords (ALL 22 Mounted!)
    #  - Sanjar Khan & Dustum Khan: Gatling Barons
    #  - Strictly 2 Native American Warlords: knight_3_9 (Apache) & knight_3_10 (Comanche)
    #  - 18 Mining Marshals / Rail Barons: non-repetitive (battle_coat, battle_hat) & (civ_coat, civ_hat)
    # ------------------------------------------------------------------
    assert_dual_hero(
        "kingdom_3_lord",
        "itm_kherg_baron_marshal",
        "itm_kherg_civ_marshal",
        "itm_kherg_baron_tophat_blk",
        "itm_kherg_civ_tophat_blk",
        "itm_kherg_outlaw_boots",
        "itm_kherg_cowboy_boots",
    )
    troops["kingdom_3_lord"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": True,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "wp_expr": "wp_one_handed(260) | wp_two_handed(220) | wp_polearm(180) | wp_archery(60) | wp_crossbow(60) | wp_throwing(160) | wp_firearm(360)",
        "items": [
            "itm_kherg_baron_marshal",
            "itm_kherg_civ_marshal",
            "itm_kherg_baron_tophat_blk",
            "itm_kherg_civ_tophat_blk",
            "itm_kherg_outlaw_boots",
            "itm_kherg_cowboy_boots",
            "itm_kherg_marshal_gloves",
            "itm_kherg_cavalry_gloves",
            "itm_wf_thouroughbred_black",
            "itm_kherg_hand_gatling",
            "itm_kherg_golden_dual_revolvers",
            "itm_kherg_cartridges_ammo",
            "itm_kherg_eaglehead_sabre",
        ],
    }

    assert_dual_hero(
        "kingdom_3_pretender",
        "itm_kherg_baron_gunslinger_blk",
        "itm_kherg_civ_gunslinger_blk",
        "itm_kherg_baron_tophat_wht",
        "itm_kherg_civ_tophat_wht",
        "itm_kherg_outlaw_boots",
        "itm_kherg_cowboy_boots",
    )
    troops["kingdom_3_pretender"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": True,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "wp_expr": "wp_one_handed(250) | wp_two_handed(210) | wp_polearm(170) | wp_archery(60) | wp_crossbow(60) | wp_throwing(160) | wp_firearm(350)",
        "items": [
            "itm_kherg_baron_gunslinger_blk",
            "itm_kherg_civ_gunslinger_blk",
            "itm_kherg_baron_tophat_wht",
            "itm_kherg_civ_tophat_wht",
            "itm_kherg_outlaw_boots",
            "itm_kherg_cowboy_boots",
            "itm_kherg_marshal_gloves",
            "itm_kherg_cavalry_gloves",
            "itm_wf_thouroughbred_white",
            "itm_kherg_hand_gatling",
            "itm_kherg_lemat_revolver",
            "itm_kherg_cartridges_ammo",
            "itm_kherg_cavalry_sabre",
        ],
    }

    # 18 Western Frontier Marshal / Rail-Baron Lords: knight_3_1..8, knight_3_11..20
    # 18 completely distinct battle coats, 18 completely distinct civ coats, zero repeating pairs!
    western_lords_ids = [f"knight_3_{i}" for i in range(1, 21) if i not in (9, 10)]
    western_battle_armors = [
        "itm_kherg_baron_slate_trench",     # 1  knight_3_1 (Alagur - Gatling Senior Baron)
        "itm_kherg_baron_plaid_trench",     # 2  knight_3_2
        "itm_kherg_baron_tailcoat_blk",     # 3  knight_3_3
        "itm_kherg_baron_tailcoat_brn",     # 4  knight_3_4
        "itm_kherg_baron_vestcoat_blk",     # 5  knight_3_5 (Brula - Gatling Senior Baron)
        "itm_kherg_baron_tailcoat_gry",     # 6  knight_3_6
        "itm_kherg_baron_vestcoat_brn",     # 7  knight_3_7
        "itm_kherg_baron_vestcoat_tan",     # 8  knight_3_8
        "itm_kherg_baron_gunslinger_red",   # 9  knight_3_11
        "itm_kherg_baron_gunslinger_bst",   # 10 knight_3_12
        "itm_kherg_baron_gunslinger_wht",   # 11 knight_3_13
        "itm_kherg_baron_vaquero_red",      # 12 knight_3_14
        "itm_kherg_marshal_black_coat",     # 13 knight_3_15
        "itm_kherg_marshal_armored_coat",   # 14 knight_3_16
        "itm_kherg_marshal_iron_poncho",    # 15 knight_3_17
        "itm_kherg_marshal_duster_blk",     # 16 knight_3_18
        "itm_kherg_baron_marshal",          # 17 knight_3_19
        "itm_kherg_baron_gunslinger_blk",   # 18 knight_3_20 (Dundush - Gatling Senior Baron)
    ]
    western_civ_armors = [
        "itm_kherg_civ_slate_trench",
        "itm_kherg_civ_plaid_trench",
        "itm_kherg_civ_tailcoat_blk",
        "itm_kherg_civ_tailcoat_brn",
        "itm_kherg_civ_vestcoat_blk",
        "itm_kherg_civ_tailcoat_gry",
        "itm_kherg_civ_vestcoat_brn",
        "itm_kherg_civ_vestcoat_tan",
        "itm_kherg_civ_gunslinger_red",
        "itm_kherg_civ_gunslinger_bst",
        "itm_kherg_civ_gunslinger_wht",
        "itm_kherg_civ_vaquero_red",
        "itm_wf_sheriff_jacket_a",
        "itm_wf_waistcoat_a",
        "itm_wf_waistcoat_ab",
        "itm_wf_waistcoat_b",
        "itm_wf_waistcoat_bb",
        "itm_wf_waistcoat_cb",
    ]
    western_battle_hats = [
        "itm_kherg_baron_hat_blk",          # 1
        "itm_kherg_baron_hat_brn",          # 2
        "itm_kherg_baron_hat_grey",         # 3
        "itm_kherg_baron_hat_bandit",       # 4
        "itm_kherg_baron_undertaker",       # 5
        "itm_kherg_baron_campaign_blk",     # 6
        "itm_kherg_baron_campaign_brn",     # 7
        "itm_kherg_baron_campaign_gry",     # 8
        "itm_kherg_baron_sombrero_gold",    # 9
        "itm_kherg_baron_sombrero_wht",     # 10
        "itm_kherg_marshal_black_hat",      # 11
        "itm_kherg_marshal_iron_bandana",   # 12
        "itm_kherg_marshal_cowboy_mask",    # 13
        "itm_kherg_outlaw_sombrero_blk",    # 14
        "itm_kherg_outlaw_sombrero_wht",    # 15
        "itm_kherg_outlaw_sombrero_mask",   # 16
        "itm_kherg_baron_tophat_wht",       # 17
        "itm_kherg_baron_tophat_blk",       # 18
    ]
    western_civ_hats = [
        "itm_kherg_civ_hat_blk",
        "itm_kherg_civ_hat_brn",
        "itm_kherg_civ_hat_grey",
        "itm_kherg_civ_hat_bandit",
        "itm_kherg_civ_undertaker",
        "itm_kherg_civ_campaign_blk",
        "itm_kherg_civ_campaign_brn",
        "itm_kherg_civ_campaign_gry",
        "itm_wf_sombrero_c",
        "itm_wf_sombrero_d",
        "itm_kherg_t1_straw_hat",
        "itm_kherg_t1_brown_hat",
        "itm_kherg_t1_small_sombrero",
        "itm_wf_hat_a",
        "itm_wf_hat_d",
        "itm_wf_hat_banded",
        "itm_kherg_civ_tophat_wht",
        "itm_kherg_civ_tophat_blk",
    ]
    western_horses = [
        "itm_wf_standardbred_black",        # 1
        "itm_wf_mustang_dark_bay",          # 2
        "itm_wf_quarter_black",             # 3
        "itm_wf_morgan_chestnut",           # 4
        "itm_wf_thouroughbred_bay",         # 5
        "itm_wf_mustang_steel_grey",        # 6
        "itm_wf_mustang_buckskin",          # 7
        "itm_wf_quarter_grulla",            # 8
        "itm_wf_appaloosa_blue_roan",       # 11
        "itm_wf_paint_sabino",              # 12
        "itm_wf_mustang_silver_dapple",     # 13
        "itm_wf_standardbred_dapple_grey",  # 14
        "itm_wf_thouroughbred_chestnut",    # 15
        "itm_wf_morgan_bay",                # 16
        "itm_wf_mustang_white",             # 17
        "itm_wf_quarter_strawberry_roan",   # 18
        "itm_wf_standardbred_red_roan",     # 19
        "itm_wf_thouroughbred_brown",       # 20
    ]
    western_primaries = [
        "itm_kherg_hand_gatling",           # 1  knight_3_1
        "itm_kherg_lord_colt1855",          # 2
        "itm_kherg_lord_colt1855_alt",      # 3
        "itm_kherg_lord_winchester_horse",  # 4
        "itm_kherg_hand_gatling",           # 5  knight_3_5
        "itm_kherg_lord_coach_shotgun",     # 6
        "itm_kherg_lord_colt_carbine",      # 7
        "itm_kherg_winchester_shorty",      # 8
        "itm_kherg_lord_colt1855",          # 11
        "itm_kherg_lord_winchester_horse",  # 12
        "itm_kherg_lord_coach_shotgun",     # 13
        "itm_kherg_lord_colt_carbine",      # 14
        "itm_kherg_lord_colt1855_alt",      # 15
        "itm_kherg_lord_winchester_horse",  # 16
        "itm_kherg_lord_colt1855",          # 17
        "itm_kherg_lord_coach_shotgun",     # 18
        "itm_kherg_lord_colt_carbine",      # 19
        "itm_kherg_hand_gatling",           # 20 knight_3_20
    ]
    western_sidearms = [
        "itm_kherg_golden_dual_revolvers",
        "itm_kherg_lemat_revolver",
        "itm_kherg_colt_dragoon",
    ]

    assert len({(a, h) for a, h in zip(western_battle_armors, western_battle_hats)}) == 18
    assert len({(a, h) for a, h in zip(western_civ_armors, western_civ_hats)}) == 18

    for idx, tid in enumerate(western_lords_ids):
        ba, ca = western_battle_armors[idx], western_civ_armors[idx]
        bh, ch = western_battle_hats[idx], western_civ_hats[idx]
        bb, cb = "itm_kherg_outlaw_boots", ("itm_kherg_cowboy_boots" if idx % 2 == 0 else "itm_kherg_prospector_boots")
        assert_dual_hero(tid, ba, ca, bh, ch, bb, cb)
        pri = western_primaries[idx]
        pri_meta = item_meta(pri)
        assert not pri_meta["cant_horse"], f"{tid}: {pri} has itp_cant_use_on_horseback!"
        sidearm = western_sidearms[idx % len(western_sidearms)]
        sabre = "itm_kherg_eaglehead_sabre" if idx % 3 == 0 else "itm_kherg_cavalry_sabre"
        horse = western_horses[idx]
        assert item_meta(horse)["type"] == itp_type_horse
        wp_fr = 340 if pri == "itm_kherg_hand_gatling" else (260 + (idx % 5) * 18)
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "mounted": True,
            "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
            "clear_guarantee": ["shield"],
            "wp_expr": f"wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm({wp_fr})",
            "items": [
                ba,
                ca,
                bh,
                ch,
                bb,
                cb,
                "itm_kherg_marshal_gloves",
                "itm_kherg_cavalry_gloves",
                horse,
                pri,
                sidearm,
                "itm_kherg_cartridges_ammo",
                sabre,
            ],
        }

    # Strictly 2 Native American Warlords:
    #   knight_3_9  (Chaurka -> Apache Warlord; sister lady_17 Atjahan)
    #   knight_3_10 (Sebula -> Comanche Warlord; sister lady_18 Qutala)
    assert_dual_hero(
        "knight_3_9",
        "itm_kherg_ind_lord_boneplate",
        "itm_kherg_ind_civ_shirt_a",
        "itm_kherg_apache_warbonnet",
        "itm_kherg_ind_redband_civ",
        "itm_kherg_ind_lord_moccasins",
        "itm_kherg_ind_moccasins_civ",
    )
    troops["knight_3_9"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": True,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged", "shield"],
        "items": [
            "itm_kherg_ind_lord_boneplate",
            "itm_kherg_ind_civ_shirt_a",
            "itm_kherg_apache_warbonnet",
            "itm_kherg_ind_redband_civ",
            "itm_kherg_ind_lord_moccasins",
            "itm_kherg_ind_moccasins_civ",
            "itm_kherg_cavalry_gloves",
            "itm_kherg_apache_warhorse",
            "itm_kherg_comanche_bow",
            "itm_kherg_poison_arrows",
            "itm_kherg_war_tomahawk",
            "itm_wf_spear_a",
            "itm_wf_native_shield_a",
        ],
    }

    assert_dual_hero(
        "knight_3_10",
        "itm_kherg_ind_lord_chief_coat",
        "itm_kherg_ind_civ_shirt_b",
        "itm_kherg_comanche_warbonnet",
        "itm_kherg_ind_bandana_civ",
        "itm_kherg_ind_lord_moccasins",
        "itm_kherg_ind_moccasins_civ",
    )
    troops["knight_3_10"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": True,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged", "shield"],
        "items": [
            "itm_kherg_ind_lord_chief_coat",
            "itm_kherg_ind_civ_shirt_b",
            "itm_kherg_comanche_warbonnet",
            "itm_kherg_ind_bandana_civ",
            "itm_kherg_ind_lord_moccasins",
            "itm_kherg_ind_moccasins_civ",
            "itm_kherg_cavalry_gloves",
            "itm_kherg_comanche_warhorse",
            "itm_kherg_comanche_bow",
            "itm_kherg_poison_arrows",
            "itm_kherg_gunstock_club",
            "itm_wf_spear_b",
            "itm_wf_native_shield_b",
        ],
    }

    # ------------------------------------------------------------------
    # TIER 2: 20 Ladies (kingdom_3_lady_1..20)
    #   lady_17 = Apache sister of knight_3_9; lady_18 = Comanche sister of knight_3_10
    # ------------------------------------------------------------------
    frontier_lady_dresses = [
        "itm_kherg_lady_col_crimson",       # 1
        "itm_kherg_lady_court_sapphire",    # 2
        "itm_kherg_lady_col_navy",          # 3
        "itm_kherg_lady_court_amber",       # 4
        "itm_kherg_lady_col_emerald",       # 5
        "itm_kherg_lady_court_teal",        # 6
        "itm_kherg_lady_col_plum",          # 7
        "itm_kherg_lady_court_ruby",        # 8
        "itm_kherg_lady_col_ochre",         # 9
        "itm_kherg_lady_court_violet",      # 10
        "itm_kherg_lady_urban_ivory",       # 11
        "itm_kherg_lady_ranch_plaid",       # 12
        "itm_kherg_lady_urban_sage",        # 13
        "itm_kherg_lady_ranch_tan",         # 14
        "itm_kherg_lady_rural_olive",       # 15
        "itm_kherg_lady_outlaw_denim",      # 16
        # 17 -> Apache lady_17; 18 -> Comanche lady_18
        "itm_kherg_lady_rural_burgundy",    # 19
        "itm_kherg_lady_rural_slate",       # 20
    ]
    lady_hats = [
        "itm_kherg_lady_hat1_crimson",
        "itm_kherg_lady_hat2_navy",
        "itm_kherg_lady_hat1_cream",
        "itm_kherg_lady_hat2_cream",
        None,
    ]
    f_idx = 0
    for i in range(1, 21):
        tid = f"kingdom_3_lady_{i}"
        if i == 17:
            troops[tid] = {
                "mode": "replace_all",
                "mounted": False,
                "guarantee": ["boots", "armor", "helmet"],
                "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
                "items": [
                    "itm_kherg_lady_ind_white",
                    "itm_kherg_ind_moccasins_civ",
                    "itm_kherg_ind_redband_civ",
                ],
            }
        elif i == 18:
            troops[tid] = {
                "mode": "replace_all",
                "mounted": False,
                "guarantee": ["boots", "armor", "helmet"],
                "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
                "items": [
                    "itm_kherg_lady_ind_buff",
                    "itm_kherg_ind_moccasins_civ",
                    "itm_kherg_ind_bandana_civ",
                ],
            }
        else:
            dress = frontier_lady_dresses[f_idx]
            hat = lady_hats[f_idx % len(lady_hats)]
            boots = "itm_kherg_cowboy_boots" if f_idx % 2 == 0 else "itm_kherg_prospector_boots"
            items = [dress, boots]
            guar = ["boots", "armor"]
            if hat:
                items.append(hat)
                guar.append("helmet")
            troops[tid] = {
                "mode": "replace_all",
                "mounted": False,
                "guarantee": guar,
                "clear_guarantee": ["horse", "shield", "gloves", "ranged"] + ([] if hat else ["helmet"]),
                "items": items,
            }
            f_idx += 1

    # ------------------------------------------------------------------
    # TIER 3A: Special K3 Troops (messenger, merchant, townsman, townswoman)
    # ------------------------------------------------------------------
    troops["khergit_messenger"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "mounted": True,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "wp_expr": "wp_one_handed(115) | wp_two_handed(90) | wp_polearm(90) | wp_firearm(150)",
        "items": [
            "itm_kherg_t2_poncho_b",
            "itm_kherg_t2_brown_bandana",
            "itm_kherg_cowboy_boots",
            "itm_kherg_cavalry_gloves",
            "itm_wf_quarter_bay",
            "itm_kherg_winchester_shorty",
            "itm_kherg_cartridges_ammo",
            "itm_wf_bowie",
        ],
    }

    troops["khergit_merchant"] = {
        "mode": "replace_all",
        "mounted": False,
        "guarantee": ["boots", "armor", "helmet"],
        "clear_guarantee": ["horse", "shield", "gloves"],
        "wp_expr": "wp_one_handed(120) | wp_firearm(150)",
        "items": [
            "itm_kherg_civ_marshal",
            "itm_kherg_civ_tophat_blk",
            "itm_kherg_cowboy_boots",
            "itm_kherg_colt_dragoon",
            "itm_kherg_cartridges_ammo",
            "itm_kherg_cavalry_sabre",
        ],
    }

    troops["khergit_townsman"] = {
        "mode": "replace_all",
        "mounted": False,
        "guarantee": ["boots", "armor", "helmet"],
        "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
        "items": [
            "itm_wf_cowboy_shirt",
            "itm_wf_cowboy_shirt_b",
            "itm_wf_cowboy_shirt_d",
            "itm_kherg_t1_straw_hat",
            "itm_kherg_t1_brown_hat",
            "itm_kherg_prospector_boots",
        ],
    }

    troops["khergit_townswoman"] = {
        "mode": "replace_all",
        "mounted": False,
        "guarantee": ["boots", "armor", "helmet"],
        "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
        "items": [
            "itm_kherg_lady_rural_olive",
            "itm_kherg_lady_rural_slate",
            "itm_kherg_lady_col_crimson",
            "itm_kherg_lady_hat1_cream",
            "itm_kherg_prospector_boots",
        ],
    }

    # ------------------------------------------------------------------
    # TIER 3B: 36 Town NPCs (town_10, town_14, town_17, town_18 x 9 roles)
    # ------------------------------------------------------------------
    female_town_npcs = {
        "town_10_tavernkeeper",
        "town_10_horse_merchant",
        "town_14_armorer",
        "town_14_horse_merchant",
        "town_17_tavernkeeper",
        "town_17_merchant",
        "town_18_armorer",
        "town_18_horse_merchant",
    }
    fem_town_kits = [
        ("itm_kherg_lady_ranch_plaid", "itm_kherg_lady_hat1_cream"),
        ("itm_kherg_lady_outlaw_denim", "itm_kherg_lady_hat2_cream"),
        ("itm_kherg_lady_col_crimson", "itm_kherg_lady_hat1_crimson"),
        ("itm_kherg_lady_ranch_tan", "itm_kherg_lady_hat2_navy"),
        ("itm_kherg_lady_urban_ivory", "itm_kherg_lady_hat1_cream"),
        ("itm_kherg_lady_col_navy", "itm_kherg_lady_hat2_navy"),
        ("itm_kherg_lady_urban_sage", "itm_kherg_lady_hat1_crimson"),
        ("itm_kherg_lady_col_ochre", "itm_kherg_lady_hat2_cream"),
    ]
    male_role_kits = {
        "seneschal": ("itm_kherg_civ_tailcoat_blk", "itm_kherg_civ_tophat_blk"),
        "mayor": ("itm_kherg_civ_tailcoat_gry", "itm_kherg_civ_tophat_wht"),
        "merchant": ("itm_kherg_civ_tailcoat_brn", "itm_kherg_civ_hat_blk"),
        "master_craftsman": ("itm_kherg_civ_plaid_trench", "itm_kherg_civ_undertaker"),
        "armorer": ("itm_wf_waistcoat_ab", "itm_kherg_civ_campaign_blk"),
        "weaponsmith": ("itm_wf_sheriff_jacket_a", "itm_kherg_civ_hat_brn"),
        "tavernkeeper": ("itm_kherg_civ_gunslinger_wht", "itm_kherg_civ_campaign_brn"),
        "horse_merchant": ("itm_kherg_civ_gunslinger_bst", "itm_kherg_civ_hat_grey"),
        "arena_master": ("itm_kherg_civ_gunslinger_red", "itm_kherg_civ_hat_bandit"),
    }
    fem_i = 0
    for tn in ("town_10", "town_14", "town_17", "town_18"):
        for role in (
            "seneschal",
            "arena_master",
            "armorer",
            "weaponsmith",
            "tavernkeeper",
            "merchant",
            "horse_merchant",
            "mayor",
            "master_craftsman",
        ):
            tid = f"{tn}_{role}"
            if tid in female_town_npcs:
                dress, hat = fem_town_kits[fem_i]
                fem_i += 1
                troops[tid] = {
                    "mode": "replace_all",
                    "mounted": False,
                    "guarantee": ["boots", "armor", "helmet"],
                    "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
                    "items": [dress, hat, "itm_kherg_cowboy_boots"],
                }
            else:
                coat, hat = male_role_kits[role]
                troops[tid] = {
                    "mode": "replace_all",
                    "mounted": False,
                    "guarantee": ["boots", "armor", "helmet"],
                    "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
                    "items": [coat, hat, "itm_kherg_cowboy_boots"],
                }

    # ------------------------------------------------------------------
    # TIER 3C: 14 K3 Village Elders (verified 2-pass game_start IDs)
    # ------------------------------------------------------------------
    elder_coats = [
        "itm_wf_waistcoat_a",
        "itm_wf_waistcoat_b",
        "itm_wf_waistcoat_bb",
        "itm_wf_waistcoat_c",
        "itm_kherg_civ_vestcoat_tan",
        "itm_kherg_civ_vestcoat_brn",
        "itm_wf_cowboy_shirt_c",
    ]
    elder_hats = [
        "itm_kherg_t1_straw_hat",
        "itm_kherg_t1_brown_hat",
        "itm_kherg_t1_small_sombrero",
        "itm_kherg_civ_campaign_gry",
        "itm_kherg_civ_hat_brn",
        "itm_wf_hat_banded",
        "itm_wf_hat_d",
    ]
    k3_villages = [11, 25, 28, 37, 41, 42, 43, 44, 45, 52, 75, 76, 88, 89]
    for idx, vid in enumerate(k3_villages):
        tid = f"village_{vid}_elder"
        troops[tid] = {
            "mode": "replace_all",
            "mounted": False,
            "guarantee": ["boots", "armor", "helmet"],
            "clear_guarantee": ["horse", "shield", "gloves", "ranged"],
            "items": [
                elder_coats[idx % len(elder_coats)],
                elder_hats[idx % len(elder_hats)],
                "itm_kherg_prospector_boots",
            ],
        }

    # Collect items used by NPCs + civilians & run global zero-overlap check
    k3_npc_items = set()
    for v in troops.values():
        k3_npc_items.update(v["items"])

    k3_civ_items = {
        "itm_wf_cowboy_shirt",
        "itm_wf_cowboy_shirt_b",
        "itm_wf_cowboy_shirt_c",
        "itm_wf_cowboy_shirt_d",
        "itm_wf_cowboy_shirt_e",
        "itm_wf_waistcoat_a",
        "itm_wf_waistcoat_c",
        "itm_kherg_t1_straw_hat",
        "itm_kherg_t1_brown_hat",
        "itm_kherg_t1_small_sombrero",
        "itm_wf_hat_banded",
        "itm_kherg_prospector_boots",
        "itm_kherg_cowboy_boots",
        "itm_kherg_lady_rural_olive",
        "itm_kherg_lady_rural_burgundy",
        "itm_kherg_lady_rural_slate",
        "itm_kherg_lady_col_crimson",
        "itm_kherg_lady_col_ochre",
        "itm_kherg_lady_hat1_cream",
        "itm_kherg_lady_hat2_cream",
    }
    assert_no_k1_k2_overlap(k3_npc_items, k3_civ_items)

    os.makedirs(os.path.dirname(SPEC_OUT), exist_ok=True)
    spec_doc = {"portable_rebuilt": True, "troops": troops}
    with open(SPEC_OUT, "w", encoding="utf-8") as f:
        json.dump(spec_doc, f, indent=2, ensure_ascii=False)
    print(f"Wrote {SPEC_OUT} ({len(troops)} K3 Phase 2 NPCs, ZERO K1/K2/K5 overlap)")


def patch_troop_skills_and_scripts():
    # 1. Bump Power Draw >= 6 on Native American Warlords knight_3_9 & knight_3_10
    troops_path = os.path.join(MS_DIR, "module_troops.py")
    tsrc = open(troops_path, "r", encoding="utf-8").read()
    nl_t = "\r\n" if "\r\n" in tsrc else "\n"
    t_lines = tsrc.splitlines()
    for tid in ("knight_3_9", "knight_3_10"):
        found = False
        for i, line in enumerate(t_lines):
            if line.lstrip().startswith(f'["{tid}",'):
                if "knows_power_draw_6" not in line:
                    new_line, n = re.subn(r"knows_power_draw_\d+", "knows_power_draw_6", line, count=1)
                    assert n == 1, f"Failed to bump knows_power_draw on {tid}"
                    t_lines[i] = new_line
                found = True
                break
        assert found, f"Missing {tid} in module_troops.py"
    with open(troops_path, "w", encoding="utf-8") as f:
        f.write(nl_t.join(t_lines) + nl_t)
    print("Ensured knows_power_draw_6 on knight_3_9 (Apache) & knight_3_10 (Comanche)")

    # 2. Protect fac_kingdom_3 Ladies inside script_add_lady_items in module_scripts.py
    scripts_path = os.path.join(MS_DIR, "module_scripts.py")
    ssrc = open(scripts_path, "r", encoding="utf-8").read()
    nl_s = "\r\n" if "\r\n" in ssrc else "\n"
    if '[K3_NPC_OVERHAUL]' not in ssrc:
        old_guard = (
            '\t(try_begin),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_1"),\n'
            '\t\t(eq, ":faction_no", "fac_kingdom_2"),\n'
            '\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits\n'
            '\t\t# [K2_NPC_OVERHAUL] fac_kingdom_2 ladies use curated outfits'
        )
        new_guard = (
            '\t(try_begin),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_1"),\n'
            '\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_2"),\n'
            '\t\t(eq, ":faction_no", "fac_kingdom_3"),\n'
            '\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits\n'
            '\t\t# [K2_NPC_OVERHAUL] fac_kingdom_2 ladies use curated outfits\n'
            '\t\t# [K3_NPC_OVERHAUL] fac_kingdom_3 ladies use curated outfits'
        )
        old_guard_nl = old_guard.replace("\n", nl_s)
        new_guard_nl = new_guard.replace("\n", nl_s)
        assert old_guard_nl in ssrc, "Could not locate script_add_lady_items faction guard"
        ssrc = ssrc.replace(old_guard_nl, new_guard_nl, 1)
        with open(scripts_path, "w", encoding="utf-8") as f:
            f.write(ssrc)
        print("Patched script_add_lady_items in module_scripts.py to preserve fac_kingdom_3 lady outfits")
    else:
        print("script_add_lady_items already preserves fac_kingdom_3")


def patch_mission_templates():
    path = os.path.join(MS_DIR, "module_mission_templates.py")
    src = open(path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in src else "\n"

    trig_name = "common_enforce_khergit_civilians"
    block = """common_enforce_khergit_civilians = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (is_between, "$current_town", centers_begin, centers_end),
    (party_slot_eq, "$current_town", slot_center_original_faction, "fac_kingdom_3"),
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
        (agent_equip_item, ":agent_no", "itm_wf_cowboy_shirt"),
        (agent_equip_item, ":agent_no", "itm_kherg_t1_straw_hat"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_wf_cowboy_shirt_b"),
        (agent_equip_item, ":agent_no", "itm_kherg_t1_brown_hat"),
        (agent_equip_item, ":agent_no", "itm_kherg_cowboy_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_wf_cowboy_shirt_d"),
        (agent_equip_item, ":agent_no", "itm_kherg_t1_small_sombrero"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_wf_waistcoat_a"),
        (agent_equip_item, ":agent_no", "itm_wf_hat_banded"),
        (agent_equip_item, ":agent_no", "itm_kherg_cowboy_boots"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_wf_cowboy_shirt_c"),
        (agent_equip_item, ":agent_no", "itm_kherg_t1_brown_hat"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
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
        (agent_equip_item, ":agent_no", "itm_kherg_lady_rural_olive"),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_hat1_cream"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_rural_burgundy"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_rural_slate"),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_hat2_cream"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_col_crimson"),
        (agent_equip_item, ":agent_no", "itm_kherg_cowboy_boots"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_col_ochre"),
        (agent_equip_item, ":agent_no", "itm_kherg_lady_hat1_cream"),
        (agent_equip_item, ":agent_no", "itm_kherg_prospector_boots"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor_mt = "common_enforce_vaegir_civilians = ("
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
        if line.strip() == "common_enforce_vaegir_civilians,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_vaegir_civilians ({attached} new templates)")


if __name__ == "__main__":
    build_spec()
    patch_troop_skills_and_scripts()
    patch_mission_templates()
