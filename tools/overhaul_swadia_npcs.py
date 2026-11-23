#!/usr/bin/env python3
"""
Overhaul all 4 tiers of fac_kingdom_1 (Swadia) NPCs in SnS_Gothic_Lab:
  Tier 1: King (kingdom_1_lord), Pretender (kingdom_1_pretender),
          20 unique Lords (knight_1_1..20), 20 unique Ladies
  Tier 2: swadian_castle_guard, swadian_prison_guard, swadian_messenger, swadian_deserter
  Tier 3: 36 town NPCs across town_4, town_6, town_7, town_16 (including master_craftsman),
          trp_swadian_merchant, and 22 fac_kingdom_1 village elders
  Tier 4: Dynamic ti_on_agent_spawn civilian swap (common_enforce_swadia_civilians)
          in town_center, village_center, bandits_at_night, alley_fight, town_fight
          ONLY when $current_town's slot_center_original_faction == fac_kingdom_1.

Also updates script_add_lady_items in module_scripts.py so fac_kingdom_1 ladies
keep their curated Victorian outfits instead of getting medieval dresses/wimples.
"""

import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_PATH = os.path.join(LAB_DIR, "tools", "swadia_npc_overhaul_spec.json")

sys.path.insert(0, MS_DIR)
import module_items as mi
from header_items import get_body_armor, get_difficulty, get_head_armor, get_leg_armor, itp_civilian


def build_item_lookup():
    out = {}
    for rec in mi.items:
        iid = "itm_" + rec[0]
        flags = rec[3]
        stats = rec[6]
        out[iid] = {
            "type": flags & 0xFF,
            "civ": bool(flags & itp_civilian),
            "diff": get_difficulty(stats),
            "H": get_head_armor(stats),
            "B": get_body_armor(stats),
            "L": get_leg_armor(stats),
        }
    return out


def build_spec():
    items = build_item_lookup()
    troops = {}

    def assert_dual_hero(tid, battle_armor, civ_armor, battle_helm, civ_hat, battle_boots, civ_boots):
        ba, ca = items[battle_armor], items[civ_armor]
        bh, ch = items[battle_helm], items[civ_hat]
        bb, cb = items[battle_boots], items[civ_boots]
        assert not ba["civ"], f"{tid}: battle_armor {battle_armor} must have civ=0"
        assert ca["civ"], f"{tid}: civ_armor {civ_armor} must have civ=1"
        assert not bh["civ"], f"{tid}: battle_helm {battle_helm} must have civ=0"
        assert ch["civ"], f"{tid}: civ_hat {civ_hat} must have civ=1"
        assert ba["B"] > ca["B"], f"{tid}: battle B ({ba['B']}) <= civ B ({ca['B']})"
        assert bh["H"] > ch["H"], f"{tid}: battle H ({bh['H']}) <= civ H ({ch['H']})"
        assert bb["L"] > cb["L"], f"{tid}: battle boots L ({bb['L']}) <= civ boots L ({cb['L']})"

    # ------------------------------------------------------------------
    # TIER 1: King & Pretender
    # ------------------------------------------------------------------
    king_items = [
        "itm_bw_sp_entenaii_armour_emperor",
        "itm_bw_sp_entenaii_uniform_noble",
        "itm_bw_sp_entenaii_helmet_emperor",
        "itm_ve_baf_hat1",
        "itm_mail_boots",
        "itm_gothic_hv_vampire_shoes",
        "itm_bw_sp_entenaii_gauntlets",
        "itm_swad_tank_steed_1",
        "itm_swad_pistol_plasma_heavy",
        "itm_swad_plasma_ammo",
        "itm_swad_electro_blade",
        "itm_swad_energy_lance_green",
    ]
    assert_dual_hero(
        "kingdom_1_lord",
        "itm_bw_sp_entenaii_armour_emperor",
        "itm_bw_sp_entenaii_uniform_noble",
        "itm_bw_sp_entenaii_helmet_emperor",
        "itm_ve_baf_hat1",
        "itm_mail_boots",
        "itm_gothic_hv_vampire_shoes",
    )
    troops["kingdom_1_lord"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield", "polearm"],
        "items": king_items,
    }

    # Lady Isolla (Pretender): Light-armed commander coat + open-face hat in battle,
    # court dress + dress hat in feasts/halls
    pretender_items = [
        "itm_swad_fusilier_greatcoat",
        "itm_ve_court_dress1",
        "itm_gothic_hv_general_witchhunt",
        "itm_ve_urban_dress_hat1",
        "itm_gothic_hv_witchhuntboots",
        "itm_gothic_hv_vampire_shoes",
        "itm_gothic_hv_vampire_gloves",
        "itm_swad_plated_charger_black",
        "itm_swad_pistol_plasma_heavy",
        "itm_swad_plasma_ammo",
        "itm_swad_electro_blade",
    ]
    assert_dual_hero(
        "kingdom_1_pretender",
        "itm_swad_fusilier_greatcoat",
        "itm_ve_court_dress1",
        "itm_gothic_hv_general_witchhunt",
        "itm_ve_urban_dress_hat1",
        "itm_gothic_hv_witchhuntboots",
        "itm_gothic_hv_vampire_shoes",
    )
    troops["kingdom_1_pretender"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield", "polearm"],
        "items": pretender_items,
    }

    # ------------------------------------------------------------------
    # TIER 1: 20 Unique Lords (knight_1_1 .. knight_1_20)
    # Every lord has a unique Battle Armor, unique Battle Helm, unique Civ Outfit.
    # Ordered by STR/Riding compatibility.
    # ------------------------------------------------------------------
    lord_battle_armors = [
        "itm_bw_sp_entenaii_sun_armour",               # 1  diff=18 B=75 (str=20)
        "itm_bw_sp_republican_armour_doge",            # 2  diff=18 B=85 (str=20)
        "itm_bw_sp_vitzland_armour_kaiser",            # 3  diff=15 B=80 (str=20)
        "itm_bw_sp_union_armour_tzar",                 # 4  diff=15 B=78 (str=20)
        "itm_bw_sp_dominion_armour_governer_general",  # 5  diff=15 B=75 (str=19)
        "itm_bw_sp_republican_armour_officer",         # 6  diff=15 B=70 (str=20)
        "itm_bw_sp_vitzland_armour_officer",           # 7  diff=15 B=67 (str=20)
        "itm_bw_sp_union_armour_officer",              # 8  diff=15 B=64 (str=19)
        "itm_bw_sp_vitzland_armour_cavalry",           # 9  diff=12 B=66 (str=18)
        "itm_bw_sp_republican_armour",                 # 10 diff=12 B=68 (str=18)
        "itm_bw_sp_union_armour_brotherhood",          # 11 diff=12 B=60 (str=18)
        "itm_bw_sp_entenaii_armour",                   # 12 diff=12 B=58 (str=18)
        "itm_bw_sp_vitzland_armour",                   # 13 diff=12 B=58 (str=16)
        "itm_bw_sp_union_armour",                      # 14 diff=12 B=56 (str=16)
        "itm_bw_sp_dominion_armour",                   # 15 diff=12 B=48 (str=19)
        "itm_bw_sp_union_uniform_cavalry_vet_cuirass",  # 16 diff=8  B=50 (reclaimed div_armor_hv for K4)
        "itm_bw_sp_union_uniform_cavalry_cuirass",      # 17 diff=8  B=45 (reclaimed div_armor for K4)
        "itm_swad_armature_cuirass",                   # 18 diff=10 B=36 (str=18)
        "itm_swad_fusilier_greatcoat",                 # 19 diff=8  B=32 (str=15)
        "itm_swad_collegium_greatcoat",                # 20 diff=6  B=26 (str=16)
    ]
    lord_battle_helms = [
        "itm_bw_sp_republican_doge_helmet",            # 1
        "itm_bw_sp_vitzland_kaiser_salet",             # 2
        "itm_bw_sp_union_tzar_helmet",                 # 3
        "itm_bw_sp_republican_mastri_helmet",          # 4
        "itm_bw_sp_republican_notte_helmet",           # 5
        "itm_bw_sp_republican_noble_helmet_2",         # 6
        "itm_bw_sp_republican_noble_helmet",           # 7
        "itm_bw_sp_entenaii_helmet_lord_full",         # 8
        "itm_bw_sp_entenaii_helmet_lord",              # 9
        "itm_bw_sp_entenaii_helmet_lord_gas",          # 10
        "itm_bw_sp_entenaii_helmet_4",                 # 11
        "itm_bw_sp_entenaii_helmet_5",                 # 12
        "itm_bw_sp_union_helmet_brotherhood",          # 13
        "itm_bw_sp_union_veteran_culsar_helmet_1",     # 14
        "itm_bw_sp_vitzland_helmet_landansquet_3",     # 15
        "itm_bw_sp_vitzland_salet_ubersto",            # 16
        "itm_bw_sp_dominion_castle_guard_helmet",      # 17
        "itm_bw_sp_dominion_officer_helmet_gasmask",   # 18
        "itm_gothic_hv_vampire_lord_helm_black",       # 19
        "itm_bw_sp_entenaii_helmet_3_gas",             # 20
    ]
    lord_civ_armors = [
        "itm_inns_pc_mlk_pyro_aristocracy",            # 1  B=46 (vs 75)
        "itm_inns_pc_mlk_trench_br",                   # 2  B=39 (vs 85)
        "itm_inns_pc_mlk_leather_uniform_re",          # 3  B=38 (vs 80)
        "itm_inns_pc_mlk_trench",                      # 4  B=30 (vs 78)
        "itm_bw_sp_union_uniform_marine",              # 5  B=28 (vs 75)
        "itm_bw_sp_union_uniform_sniper",              # 6  B=25 (vs 70)
        "itm_bw_sp_union_uniform_cavalry",             # 7  B=25 (vs 67)
        "itm_inns_pc_mlk_pyro_suit_male",              # 8  B=24 (vs 64)
        "itm_inns_pc_mlk_coat",                        # 9  B=23 (vs 66)
        "itm_gothic_hv_vampire_suit",                  # 10 B=22 (vs 68)
        "itm_inns_pc_mlk_leather_uniform",             # 11 B=22 (vs 60)
        "itm_bw_sp_entenaii_uniform_officer",          # 12 B=20 (vs 58)
        "itm_bw_sp_entenaii_uniform_officer_2",        # 13 B=20 (vs 58)
        "itm_bw_sp_union_uniform_officer",             # 14 B=20 (vs 56)
        "itm_bw_sp_union_uniform_sergeant",            # 15 B=20 (vs 48)
        "itm_bw_sp_union_uniform_yeoman",              # 16 B=20 (vs 64)
        "itm_bw_sp_union_uniform_light_infantry",      # 17 B=18 (vs 44)
        "itm_inns_pc_mlk_coat_gr",                     # 18 B=16 (vs 36)
        "itm_bw_sp_union_uniform_regular",             # 19 B=15 (vs 32)
        "itm_ve_srb_infantry3",                        # 20 B=2  (vs 26)
    ]
    lord_civ_hats = [
        "itm_ve_baf_hat6", "itm_ve_ria_hat5", "itm_ve_civilian_hat1", "itm_ve_civilian_hat2",
        "itm_ve_civilian_hat3", "itm_ve_civilian_hat3b", "itm_ve_civilian_hat4", "itm_ve_civilian_hat4b",
        "itm_ve_civilian_hat4c", "itm_ve_civilian_hat4d", "itm_inns_be_civilian_hat1", "itm_inns_be_civilian_hat2",
        "itm_inns_be_civilian_hat3", "itm_inns_be_civilian_hat4", "itm_court_hat", "itm_ve_baf_hat1",
        "itm_felt_hat", "itm_bw_sp_upgrade_sand_goggle", "itm_inns_bw_upgrade_goggle", "itm_ve_civilian_hat2",
    ]
    lord_gloves = [
        "itm_bw_sp_entenaii_gauntlets",
        "itm_bw_sp_republican_gloves",
        "itm_bw_sp_vitzland_gauntlets",
        "itm_bw_sp_union_gauntlets",
        "itm_bw_sp_dominion_gauntlets",
        "itm_bw_sp_republican_gloves_2",
        "itm_bw_sp_servo_cav_gauntlets",
        "itm_bw_sp_union_demi_gauntlets",
        "itm_gothic_hv_vampire_gauntlets",
        "itm_gothic_hv_vampire_gauntlets2",
    ]
    lord_horses_rd4 = [
        "itm_swad_plated_charger_panzer",
        "itm_swad_plated_charger_black",
        "itm_swad_plated_charger_steel",
        "itm_swad_trench_steed_2",
        "itm_gothic_hv_vampire_hunter3",
    ]
    lord_horses_rd3 = [
        "itm_swad_trench_steed_1",
        "itm_swad_gas_horse_4",
        "itm_swad_gas_horse_5",
        "itm_gothic_hv_vampire_hunter2",
    ]
    lord_weapons = [
        ["itm_swad_pistol_plasma_heavy", "itm_swad_plasma_ammo", "itm_swad_electro_blade", "itm_swad_energy_lance_green"],
        ["itm_swad_pistol_plasma_heavy", "itm_swad_plasma_ammo", "itm_swad_electro_blade", "itm_swad_baton_shock"],
        ["itm_swad_pistol_plasma", "itm_swad_plasma_ammo", "itm_swad_electro_blade", "itm_swad_energy_lance_green"],
        ["itm_swad_rifle_plasma", "itm_swad_plasma_ammo", "itm_swad_electro_blade"],
    ]

    assert len(set(lord_battle_armors)) == 20
    assert len(set(lord_battle_helms)) == 20
    assert len(set(lord_civ_armors)) == 20

    for idx in range(20):
        tid = f"knight_1_{idx + 1}"
        b_armor = lord_battle_armors[idx]
        c_armor = lord_civ_armors[idx]
        b_helm = lord_battle_helms[idx]
        c_hat = lord_civ_hats[idx]
        b_boots = "itm_mail_boots"
        c_boots = "itm_gothic_hv_vampire_shoes" if idx % 2 == 0 else "itm_leather_boots"
        assert_dual_hero(tid, b_armor, c_armor, b_helm, c_hat, b_boots, c_boots)
        if tid == "knight_1_4":
            horse = "itm_swad_tank_steed_blue"
        elif tid == "knight_1_10":
            horse = "itm_lab_veh_servo_spider"
        else:
            horse = lord_horses_rd3[idx - 16] if idx >= 16 else lord_horses_rd4[idx % len(lord_horses_rd4)]
        gloves = lord_gloves[idx % len(lord_gloves)]
        wpns = lord_weapons[idx % len(lord_weapons)]
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
            "clear_guarantee": ["shield", "polearm"],
            "items": [b_armor, c_armor, b_helm, c_hat, b_boots, c_boots, gloves, horse] + wpns,
        }

    # ------------------------------------------------------------------
    # TIER 1: 20 Ladies (unique (outfit, hat) pairing across 12 dresses x 20 hats)
    # ------------------------------------------------------------------
    lady_ids = (
        ["kingdom_1_lady_1", "kingdom_1_lady_2", "knight_1_lady_3", "knight_1_lady_4", "kingdom_l_lady_5"]
        + [f"kingdom_1_lady_{i}" for i in range(6, 13)]
        + ["kingdom_l_lady_13"]
        + [f"kingdom_1_lady_{i}" for i in range(14, 21)]
    )
    lady_dresses = [
        "itm_ve_court_dress1",
        "itm_ve_urban_dress1",
        "itm_ve_urban_dress2",
        "itm_inns_pc_mlk_pyro_suit_female",
        "itm_court_dress",
        "itm_bride_dress",
        "itm_lady_dress_blue",
        "itm_lady_dress_ruby",
        "itm_lady_dress_green",
        "itm_blue_dress",
        "itm_dress",
        "itm_woolen_dress",
        "itm_ve_court_dress1",
        "itm_ve_urban_dress1",
        "itm_ve_urban_dress2",
        "itm_inns_pc_mlk_pyro_suit_female",
        "itm_court_dress",
        "itm_lady_dress_blue",
        "itm_lady_dress_ruby",
        "itm_lady_dress_green",
    ]
    lady_hats = [
        "itm_ve_urban_dress_hat1",
        "itm_ve_urban_dress_hat2",
        "itm_ve_civilian_hat1",
        "itm_ve_civilian_hat2",
        "itm_ve_civilian_hat3",
        "itm_ve_civilian_hat3b",
        "itm_ve_civilian_hat4",
        "itm_ve_civilian_hat4b",
        "itm_ve_civilian_hat4c",
        "itm_ve_civilian_hat4d",
        "itm_inns_be_civilian_hat1",
        "itm_inns_be_civilian_hat2",
        "itm_inns_be_civilian_hat3",
        "itm_inns_be_civilian_hat4",
        "itm_court_hat",
        "itm_turret_hat_blue",
        "itm_turret_hat_ruby",
        "itm_turret_hat_green",
        "itm_dac_female_hood",
        "itm_wimple_with_veil",
    ]
    lady_shoes = ["itm_gothic_hv_vampire_shoes", "itm_leather_boots", "itm_ankle_boots", "itm_woolen_hose", "itm_blue_hose"]
    assert len(set(zip(lady_dresses, lady_hats))) == 20
    for i, tid in enumerate(lady_ids):
        d = lady_dresses[i]
        h = lady_hats[i]
        s = lady_shoes[i % len(lady_shoes)]
        assert items[d]["civ"] and items[h]["civ"] and items[s]["civ"]
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "guarantee": ["armor", "boots", "helmet"],
            "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
            "items": [d, h, s],
        }

    # ------------------------------------------------------------------
    # TIER 2: Swadia Enforcers & Garrison (4 troops)
    # ------------------------------------------------------------------
    troops["swadian_castle_guard"] = {
        "mode": "replace_all",
        "min_level": 25,
        "min_wp_firearm": 130,
        "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
        "clear_guarantee": ["horse", "shield", "polearm"],
        "items": [
            "itm_bw_sp_dominion_armour",
            "itm_bw_sp_entenaii_armour",
            "itm_bw_sp_dominion_castle_guard_helmet",
            "itm_bw_sp_entenaii_helmet_3",
            "itm_mail_boots",
            "itm_bw_sp_dominion_gauntlets",
            "itm_swad_rifle_plasma",
            "itm_swad_plasma_ammo",
            "itm_swad_baton_shock",
            "itm_swad_electro_blade",
        ],
    }
    troops["swadian_prison_guard"] = {
        "mode": "replace_all",
        "min_level": 25,
        "min_wp_firearm": 120,
        "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
        "clear_guarantee": ["horse", "shield", "polearm"],
        "items": [
            "itm_swad_fusilier_greatcoat",
            "itm_inns_bw_vitzland_salet_1_gasmask",
            "itm_bw_sp_dominion_trench_helmet_veiled",
            "itm_gothic_hv_witchhuntboots",
            "itm_leather_gloves",
            "itm_swad_pistol_plasma",
            "itm_swad_plasma_ammo",
            "itm_swad_baton_shock",
            "itm_swad_baton_heavy",
        ],
    }
    troops["swadian_messenger"] = {
        "mode": "replace_all",
        "min_level": 25,
        "min_wp_firearm": 120,
        "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
        "clear_guarantee": ["shield", "polearm", "gloves"],
        "items": [
            "itm_swad_collegium_greatcoat",
            "itm_bw_sp_goggles_1",
            "itm_ve_civilian_hat3",
            "itm_gothic_hv_witchhuntboots",
            "itm_swad_trench_steed_1",
            "itm_swad_gas_horse_5",
            "itm_swad_pistol_plasma",
            "itm_swad_plasma_ammo",
            "itm_swad_baton_short",
        ],
    }
    troops["swadian_deserter"] = {
        "mode": "replace_all",
        "min_level": 14,
        "min_wp_firearm": 95,
        "guarantee": ["boots", "armor", "ranged"],
        "clear_guarantee": ["horse", "shield", "helmet", "polearm", "gloves"],
        "items": [
            "itm_inns_bw_sloppy_trench_coat",
            "itm_bw_sp_union_uniform_regular",
            "itm_inns_bw_gas_mask_ww",
            "itm_ve_civilian_hat4",
            "itm_leather_boots",
            "itm_ankle_boots",
            "itm_inns_be_sidearm_colt_m1851_navy",
            "itm_inns_be_ammo_pistol",
            "itm_swad_baton_short",
            "itm_inns_bw_trench_knife",
        ],
    }

    # ------------------------------------------------------------------
    # TIER 3: 4 Towns (town_4, 6, 7, 16) x 9 roles + trp_swadian_merchant + 22 Village Elders
    # ------------------------------------------------------------------
    towns = ["town_4", "town_6", "town_7", "town_16"]
    female_town_npcs = {"town_6_tavernkeeper", "town_7_tavernkeeper", "town_6_merchant", "town_16_merchant"}

    male_role_pools = {
        "seneschal": [
            ("itm_bw_sp_entenaii_uniform_officer_2", "itm_ve_civilian_hat1", "itm_leather_boots"),
            ("itm_ve_srb_infantry3", "itm_ve_civilian_hat2", "itm_leather_boots"),
            ("itm_bw_sp_entenaii_uniform_officer", "itm_ve_baf_hat1", "itm_gothic_hv_vampire_shoes"),
            ("itm_inns_pc_mlk_coat", "itm_ve_civilian_hat3", "itm_leather_boots"),
        ],
        "arena_master": [
            ("itm_inns_pc_mlk_leather_uniform", "itm_inns_be_civilian_hat1", "itm_leather_boots"),
            ("itm_bw_sp_union_uniform_sergeant", "itm_inns_be_civilian_hat2", "itm_leather_boots"),
            ("itm_bw_sp_union_uniform_yeoman", "itm_ve_civilian_hat4", "itm_ankle_boots"),
            ("itm_inns_pc_mlk_leather_uniform_re", "itm_inns_be_civilian_hat3", "itm_leather_boots"),
        ],
        "armorer": [
            ("itm_bw_sp_mechanic_red", "itm_inns_bw_upgrade_goggle", "itm_ankle_boots"),
            ("itm_inns_bw_mechanic_blue", "itm_bw_sp_upgrade_sand_goggle", "itm_ankle_boots"),
            ("itm_inns_bw_mechanic_brown", "itm_inns_bw_upgrade_goggle", "itm_leather_boots"),
            ("itm_inns_bw_mechanic_green", "itm_bw_sp_upgrade_sand_goggle", "itm_ankle_boots"),
        ],
        "weaponsmith": [
            ("itm_inns_bw_mechanic", "itm_inns_bw_upgrade_goggle", "itm_ankle_boots"),
            ("itm_inns_bw_mechanic_green", "itm_bw_sp_upgrade_sand_goggle", "itm_leather_boots"),
            ("itm_bw_sp_mechanic_red", "itm_inns_bw_upgrade_goggle", "itm_ankle_boots"),
            ("itm_inns_bw_mechanic_blue", "itm_bw_sp_upgrade_sand_goggle", "itm_leather_boots"),
        ],
        "tavernkeeper": [
            ("itm_ve_clothes_urban_male2", "itm_inns_be_civilian_hat3", "itm_ankle_boots"),
            ("itm_bw_sp_doctor", "itm_inns_be_civilian_hat4", "itm_leather_boots"),
            ("itm_ve_clothes_urban_male2", "itm_felt_hat", "itm_ankle_boots"),
            ("itm_bw_sp_doctor", "itm_ve_civilian_hat4c", "itm_ankle_boots"),
        ],
        "merchant": [
            ("itm_inns_pc_mlk_coat_gr", "itm_ve_civilian_hat3b", "itm_leather_boots"),
            ("itm_inns_pc_mlk_coat", "itm_ve_civilian_hat4b", "itm_gothic_hv_vampire_shoes"),
            ("itm_bw_sp_union_uniform_officer", "itm_ve_civilian_hat2", "itm_leather_boots"),
            ("itm_gothic_hv_vampire_suit", "itm_ve_civilian_hat1", "itm_gothic_hv_vampire_shoes"),
        ],
        "horse_merchant": [
            ("itm_bw_sp_union_uniform_cavalry", "itm_ve_civilian_hat4c", "itm_leather_boots"),
            ("itm_inns_pc_mlk_leather_uniform", "itm_ve_civilian_hat4d", "itm_leather_boots"),
            ("itm_inns_pc_mlk_trench", "itm_inns_be_civilian_hat2", "itm_ankle_boots"),
            ("itm_bw_sp_union_uniform_sniper", "itm_inns_be_civilian_hat1", "itm_leather_boots"),
        ],
        "mayor": [
            ("itm_bw_sp_entenaii_uniform_noble", "itm_ve_civilian_hat1", "itm_gothic_hv_vampire_shoes"),
            ("itm_bw_sp_entenaii_uniform_officer", "itm_ve_civilian_hat2", "itm_leather_boots"),
            ("itm_gothic_hv_vampire_suit", "itm_court_hat", "itm_gothic_hv_vampire_shoes"),
            ("itm_inns_pc_mlk_trench_br", "itm_ve_civilian_hat3", "itm_leather_boots"),
        ],
        "master_craftsman": [
            ("itm_inns_pc_mlk_pyro_suit_male", "itm_bw_sp_upgrade_sand_goggle", "itm_leather_boots"),
            ("itm_inns_bw_mechanic_blue", "itm_inns_bw_upgrade_goggle", "itm_ankle_boots"),
            ("itm_bw_sp_union_uniform_light_infantry", "itm_ve_civilian_hat4b", "itm_leather_boots"),
            ("itm_inns_pc_mlk_coat_gr", "itm_bw_sp_upgrade_sand_goggle", "itm_ankle_boots"),
        ],
    }
    female_town_outfits = {
        "town_6_tavernkeeper": ("itm_ve_urban_dress1", "itm_ve_urban_dress_hat2", "itm_gothic_hv_vampire_shoes"),
        "town_7_tavernkeeper": ("itm_ve_urban_dress2", "itm_dac_female_hood", "itm_ankle_boots"),
        "town_6_merchant": ("itm_ve_urban_dress2", "itm_ve_urban_dress_hat1", "itm_gothic_hv_vampire_shoes"),
        "town_16_merchant": ("itm_ve_court_dress1", "itm_ve_civilian_hat4", "itm_gothic_hv_vampire_shoes"),
    }

    for ti, town in enumerate(towns):
        for role, pool in male_role_pools.items():
            tid = f"{town}_{role}"
            if tid in female_town_npcs:
                armor, hat, boots = female_town_outfits[tid]
            else:
                armor, hat, boots = pool[ti]
            assert items[armor]["civ"] and items[hat]["civ"] and items[boots]["civ"], tid
            troops[tid] = {
                "mode": "replace_all",
                "auto_fix_stats": False,
                "guarantee": ["armor", "boots", "helmet"],
                "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
                "items": [armor, hat, boots],
            }

    # trp_swadian_merchant (Praven startup quest merchant; str=7 -> diff<=5 gear)
    troops["swadian_merchant"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "min_wp_firearm": 90,
        "guarantee": ["armor", "boots", "helmet"],
        "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
        "items": [
            "itm_inns_pc_mlk_coat",
            "itm_ve_civilian_hat2",
            "itm_leather_boots",
            "itm_inns_be_sidearm_colt_m1851_navy",
            "itm_inns_be_ammo_pistol",
            "itm_swad_baton_short",
        ],
    }

    # 22 K1 Village Elders
    k1_villages = [1, 2, 3, 4, 6, 7, 13, 15, 33, 34, 38, 48, 53, 54, 55, 57, 60, 63, 65, 71, 72, 82]
    elder_coats = [
        "itm_inns_bw_sloppy_trench_coat",
        "itm_ve_clothes_urban_male1",
        "itm_ve_clothes_urban_male2",
        "itm_inns_bw_mechanic_blue",
        "itm_inns_bw_mechanic",
        "itm_bw_sp_union_uniform_levy",
        "itm_bw_sp_union_uniform_regular",
        "itm_bw_sp_throd_robe_grey",
    ]
    elder_hats = [
        "itm_ve_civilian_hat1", "itm_ve_civilian_hat2", "itm_ve_civilian_hat3", "itm_ve_civilian_hat4",
        "itm_inns_be_civilian_hat1", "itm_inns_be_civilian_hat2", "itm_inns_be_civilian_hat3", "itm_inns_be_civilian_hat4",
        "itm_felt_hat",
    ]
    for vi, vno in enumerate(k1_villages):
        tid = f"village_{vno}_elder"
        coat = elder_coats[vi % len(elder_coats)]
        hat = elder_hats[vi % len(elder_hats)]
        boots = "itm_ankle_boots" if vi % 2 == 0 else "itm_leather_boots"
        assert items[coat]["civ"] and items[hat]["civ"] and items[boots]["civ"], tid
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "guarantee": ["armor", "boots", "helmet"],
            "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
            "items": [coat, hat, boots],
        }

    spec = {
        "portable_rebuilt": True,
        "troops": troops,
    }
    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
    print(f"Wrote spec: {len(troops)} troops -> {SPEC_PATH}")
    return troops


def patch_module_scripts():
    path = os.path.join(MS_DIR, "module_scripts.py")
    src = open(path, "r", encoding="utf-8").read()
    marker = "# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits"
    if marker in src:
        print("module_scripts.py already patched for K1 lady outfits")
        return

    anchor = (
        '\t("add_lady_items",\n'
        '\t[\n'
        '\t(store_script_param, ":lady_no", 1),\n'
        '\t(troop_equip_items, ":lady_no"),\n'
        '\t\n'
        '\t(store_faction_of_troop, ":faction_no", ":lady_no"),\n'
    )
    crlf = "\r\n" in src
    if crlf and anchor.replace("\n", "\r\n") in src:
        anchor_use = anchor.replace("\n", "\r\n")
        nl = "\r\n"
    elif anchor in src:
        anchor_use = anchor
        nl = "\n"
    else:
        raise RuntimeError("Could not locate add_lady_items header in module_scripts.py")

    # Search generically for closing "\t]" of script body right before ("init_troop_age",
    idx_start = src.index(anchor_use)
    idx_next = src.index('("init_troop_age",', idx_start)
    idx_close = src.rfind(f"\t]", idx_start, idx_next)
    if idx_close < 0:
        raise RuntimeError("Could not find end of add_lady_items before init_troop_age")

    body_start = idx_start + len(anchor_use)
    body = src[body_start:idx_close]
    wrapped_open = (
        f"\t(try_begin),{nl}"
        f'\t\t(eq, ":faction_no", "fac_kingdom_1"),{nl}'
        f"\t\t{marker}{nl}"
        f"\t(else_try),{nl}"
    )
    wrapped_close = f"{nl}\t(try_end),{nl}"
    new_src = src[:body_start] + wrapped_open + body + wrapped_close + src[idx_close:]
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_src)
    print("Patched module_scripts.py: script_add_lady_items preserves K1 lady outfits")


def patch_mission_templates():
    path = os.path.join(MS_DIR, "module_mission_templates.py")
    src = open(path, "r", encoding="utf-8").read()
    crlf = "\r\n" in src
    nl = "\r\n" if crlf else "\n"

    trig_name = "common_enforce_swadia_civilians"
    if trig_name not in src:
        anchor_mt = "common_arena_fight_tab_press = ("
        idx = src.index(anchor_mt)
        block = f"""{trig_name} = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (is_between, "$current_town", centers_begin, centers_end),
    (party_slot_eq, "$current_town", slot_center_original_faction, "fac_kingdom_1"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      (this_or_next|eq, ":troop_no", "trp_town_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_village_walker_1"),
      (eq, ":troop_no", "trp_spy_walker_1"),
      (try_for_range, ":slot", ek_head, 7),
        (agent_get_item_slot, ":cur_item", ":agent_no", ":slot"),
        (gt, ":cur_item", 0),
        (agent_unequip_item, ":agent_no", ":cur_item"),
      (try_end),
      (store_random_in_range, ":roll", 0, 4),
      (try_begin),
        (eq, ":roll", 0),
        (agent_equip_item, ":agent_no", "itm_inns_bw_mechanic_blue"),
        (agent_equip_item, ":agent_no", "itm_ve_civilian_hat1"),
        (agent_equip_item, ":agent_no", "itm_leather_boots"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_bw_sp_union_uniform_levy"),
        (agent_equip_item, ":agent_no", "itm_inns_be_civilian_hat2"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_inns_bw_sloppy_trench_coat"),
        (agent_equip_item, ":agent_no", "itm_ve_civilian_hat3"),
        (agent_equip_item, ":agent_no", "itm_leather_boots"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_ve_clothes_urban_male2"),
        (agent_equip_item, ":agent_no", "itm_inns_be_civilian_hat4"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (try_end),
    (else_try),
      (this_or_next|eq, ":troop_no", "trp_town_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_village_walker_2"),
      (eq, ":troop_no", "trp_spy_walker_2"),
      (try_for_range, ":slot", ek_head, 7),
        (agent_get_item_slot, ":cur_item", ":agent_no", ":slot"),
        (gt, ":cur_item", 0),
        (agent_unequip_item, ":agent_no", ":cur_item"),
      (try_end),
      (store_random_in_range, ":roll", 0, 4),
      (try_begin),
        (eq, ":roll", 0),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress1"),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress_hat1"),
        (agent_equip_item, ":agent_no", "itm_gothic_hv_vampire_shoes"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress2"),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress_hat2"),
        (agent_equip_item, ":agent_no", "itm_gothic_hv_vampire_shoes"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_blue_dress"),
        (agent_equip_item, ":agent_no", "itm_dac_female_hood"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_woolen_dress"),
        (agent_equip_item, ":agent_no", "itm_inns_be_civilian_hat3"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)
        src = src[:idx] + block + src[idx:]
        print("Inserted common_enforce_swadia_civilians trigger definition")

    # Attach to town_center, village_center, bandits_at_night, alley_fight, town_fight
    templates_to_attach = ["town_center", "village_center", "bandits_at_night", "alley_fight", "town_fight"]
    for tname in templates_to_attach:
        m = re.search(rf'^\s*"{tname}"\s*,', src, re.M)
        if not m:
            raise RuntimeError(f"Could not find mission template {tname!r}")
        t_start = m.start()
        # Next top-level mission template starts with `\n  (\n    "` (handle CRLF and tabs)
        m_next = re.search(r'\r?\n  \(\s*\r?\n\s*"[a-z0-9_]+"', src[t_start + 20:])
        t_end = t_start + 20 + m_next.start() if m_next else len(src)
        chunk = src[t_start:t_end]
        if trig_name in chunk:
            print(f"Mission template {tname} already has {trig_name}")
            continue
        # Insert right after trigger list opening `    ],` + `\n    [`
        m_trig_open = re.search(r'^\s*\],\s*\r?\n\s*\[\s*\r?\n', chunk, re.M)
        if not m_trig_open:
            raise RuntimeError(f"Could not locate triggers '[' in {tname}")
        ins_pos = t_start + m_trig_open.end()
        src = src[:ins_pos] + f"      {trig_name},{nl}" + src[ins_pos:]
        print(f"Attached {trig_name} to {tname}")

    with open(path, "w", encoding="utf-8") as f:
        f.write(src)


if __name__ == "__main__":
    build_spec()
    patch_module_scripts()
    patch_mission_templates()
