#!/usr/bin/env python3
"""
Phase 3: Overhaul all 4 tiers of fac_kingdom_2 (Vaegir) NPCs in SnS_Gothic_Lab:
Theme: 1919-1923 White-Guard Warlords x Carpathian Boyars x Poe's Red Death / Metzengerstein.

  Tier 1: Tsar Yaroglek (kingdom_2_lord), Pretender Prince Valdym (kingdom_2_pretender),
          20 unique Boyar Lords (knight_2_1..20), 20 unique Ladies (kingdom_2_lady_1..20)
  Tier 2: vaegir_castle_guard, vaegir_prison_guard, vaegir_messenger, vaegir_deserter
  Tier 3: 36 town NPCs across town_8 (Reyvadin), town_9 (Khudan), town_11 (Curaw), town_13 (Rivacheg)
          (including master_craftsman & female NPC gender matching),
          trp_vaegir_merchant, and 19 fac_kingdom_2 village elders
  Tier 4: Dynamic ti_on_agent_spawn civilian swap (common_enforce_vaegir_civilians)
          in town_center, village_center, bandits_at_night, alley_fight, town_fight
          ONLY when $current_town's slot_center_original_faction == fac_kingdom_2.

Also extends script_add_lady_items in module_scripts.py so fac_kingdom_2 ladies keep
their curated Carpathian / White-Guard outfits instead of getting medieval dresses/wimples.
Strict guarantees:
  - ZERO gear overlap with fac_kingdom_1 (troops + NPCs).
  - ZERO undead/skeleton/skull/vampire_lord_helm items.
  - ZERO mechanical mounts on K2 human troops/NPCs.
"""

import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_PATH = os.path.join(LAB_DIR, "tools", "vaegir_npc_overhaul_spec.json")

sys.path.insert(0, MS_DIR)
import module_items as mi
from header_items import get_body_armor, get_difficulty, get_head_armor, get_leg_armor, itp_civilian


def collect_used_items(spec_path):
    data = json.load(open(spec_path, "r", encoding="utf-8"))
    used = set()
    for t in data.get("troops", {}).values():
        used.update(t.get("items", []))
    return used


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
    # TIER 1: Tsar Yaroglek (kingdom_2_lord) & Pretender (kingdom_2_pretender)
    # ------------------------------------------------------------------
    assert_dual_hero(
        "kingdom_2_lord",
        "itm_bw_sp_blackgod_knight",   # B=59, civ=0, diff=19 (str=20)
        "itm_ve_ria_leader1",          # B=2,  civ=1 (Russian Tsar Torso)
        "itm_bw_sp_throd_helmet_black",# H=56, civ=0 (Black-Iron Crowned War Mask)
        "itm_vaeg_hetman_papakha",     # H=20, civ=1 (Boyar Hetman Fur Papakha)
        "itm_black_greaves",           # L=35, civ=0
        "itm_vaeg_black_cav_boots",    # L=22, civ=1
    )
    troops["kingdom_2_lord"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "items": [
            "itm_bw_sp_blackgod_knight",
            "itm_ve_ria_leader1",
            "itm_bw_sp_throd_helmet_black",
            "itm_vaeg_hetman_papakha",
            "itm_black_greaves",
            "itm_vaeg_black_cav_boots",
            "itm_bw_sp_blackgod_knight_gauntlets",
            "itm_vaeg_metz_charger_3",
            "itm_vaeg_metford_heavy",
            "itm_vaeg_nagant_revolver",
            "itm_vaeg_rifle_ammo",
            "itm_vaeg_shashka_1881",
            "itm_vaeg_cossack_pike",
        ],
    }

    assert_dual_hero(
        "kingdom_2_pretender",
        "itm_plate_armor",             # B=55, civ=0, diff=9 (str=20)
        "itm_vaeg_wg_kolchak_coat",    # B=38, civ=1 (Supreme Ruler Overcoat)
        "itm_vaeg_litchina_helm",      # H=54, civ=0
        "itm_vaeg_papakha_colonel",    # H=18, civ=1
        "itm_iron_greaves",            # L=33, civ=0
        "itm_vaeg_cossack_boots",      # L=18, civ=1
    )
    troops["kingdom_2_pretender"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "items": [
            "itm_plate_armor",
            "itm_vaeg_wg_kolchak_coat",
            "itm_vaeg_litchina_helm",
            "itm_vaeg_papakha_colonel",
            "itm_iron_greaves",
            "itm_vaeg_cossack_boots",
            "itm_gothic_hv_vampire_gauntlets6",
            "itm_vaeg_metz_charger_2",
            "itm_vaeg_nagant_revolver",
            "itm_vaeg_rifle_ammo",
            "itm_vaeg_shashka_1881",
            "itm_vaeg_cossack_pike",
        ],
    }

    # ------------------------------------------------------------------
    # TIER 1: 20 Unique Boyar Lords (knight_2_1 .. knight_2_20)
    # Note: knight_2_{1,6,11,16} have str=15, riding=3
    #       knight_2_{2,7,12,17} have str=16, riding=4
    #       knight_2_{3,8,13,18} have str=18, riding=5
    #       knight_2_{4,9,14,19} have str=19, riding=6
    #       knight_2_{5,10,15,20} have str=20, riding=7
    # All selected battle armors have diff <= 10 (<= min str=15) and B >= 41 (> paired civ coat).
    # ------------------------------------------------------------------
    lord_battle_armors = [
        "itm_dac_njrobe",                       # 1  B=50 diff=0 (vs general_coat B=38)
        "itm_black_armor",                      # 2  B=57 diff=10
        "itm_vaeg_boyar_lamellar",              # 3  B=54 diff=8
        "itm_heraldic_mail_with_tabard",        # 4  B=51 diff=7
        "itm_bw_sp_throd_robe_god",             # 5  B=75 diff=0 (Chief Red-Death Arch-Boyar)
        "itm_coat_of_plates",                   # 6  B=52 diff=8
        "itm_cuir_bouilli",                     # 7  B=50 diff=8
        "itm_khergit_guard_armor",              # 8  B=50 diff=0
        "itm_vaeg_boyar_heavy_mail",            # 9  B=49 diff=7
        "itm_heraldic_mail_with_surcoat",       # 10 B=49 diff=7
        "itm_gothic_hv_master_huntercoat",      # 11 B=49 diff=9
        "itm_banded_armor",                     # 12 B=49 diff=8
        "itm_lamellar_armor",                   # 13 B=48 diff=0
        "itm_gothic_hv_general_huntercoat",     # 14 B=44 diff=7
        "itm_surcoat_over_mail",                # 15 B=43 diff=7
        "itm_mail_with_surcoat",                # 16 B=42 diff=7
        "itm_haubergeon",                       # 17 B=41 diff=6
        "itm_mail_hauberk",                     # 18 B=40 diff=7
        "itm_gothic_hv_huntercoat",             # 19 B=37 diff=5 (vs ve_lou_general B=2)
        "itm_bw_sp_ashmaker_robe",              # 20 B=36 diff=8 (vs gala_male1 B=2)
    ]
    lord_battle_helms = [
        "itm_great_helmet",                     # 1  H=53 diff=10
        "itm_bw_sp_blackgod_knight_helmet",     # 2  H=52 diff=0
        "itm_bw_sp_throd_helmet",               # 3  H=51 diff=0
        "itm_vaeg_boyar_mask_helm",             # 4  H=50 diff=7
        "itm_black_helmet",                     # 5  H=50 diff=9
        "itm_bw_sp_vitzland_salet_heavy",         # 6  H=40 diff=0 (reclaimed div_helm_div for K4)
        "itm_guard_helmet",                     # 7  H=47 diff=9
        "itm_bascinet",                         # 8  H=45 diff=8
        "itm_bw_sp_union_culsar_helmet_4",      # 9  H=45 diff=0
        "itm_strange_helmet",                   # 10 H=44 diff=7
        "itm_bw_sp_union_culsar_helmet_3",      # 11 H=43 diff=0
        "itm_bw_sp_union_culsar_helmet_2",      # 12 H=41 diff=0
        "itm_nordic_helmet",                    # 13 H=40 diff=7
        "itm_khergit_guard_helmet",             # 14 H=40 diff=0
        "itm_spiked_helmet",                    # 15 H=38 diff=7
        "itm_bw_sp_union_young_culsar_helmet_2",# 16 H=38 diff=0
        "itm_khergit_cavalry_helmet",           # 17 H=36 diff=0
        "itm_bw_sp_union_young_culsar_helmet_1",# 18 H=35 diff=0
        "itm_flat_topped_helmet",               # 19 H=33 diff=7
        "itm_bw_sp_ashmaker_gas_mask",          # 20 H=32 diff=0
    ]
    lord_civ_armors = [
        "itm_vaeg_wg_general_coat",             # 1  B=38
        "itm_vaeg_hetman_cherkeska",            # 2  B=33
        "itm_vaeg_wg_kornilov_coat",            # 3  B=32
        "itm_vaeg_wg_markov_coat",              # 4  B=32
        "itm_vaeg_wg_colonel_coat",             # 5  B=29
        "itm_vaeg_black_cossack",               # 6  B=28
        "itm_vaeg_wg_rotm_coat",                # 7  B=27
        "itm_vaeg_wg_wrangel_coat",             # 8  B=26
        "itm_vaeg_wg_trench_black",             # 9  B=26
        "itm_vaeg_wg_kornilov_sgt",             # 10 B=24
        "itm_vaeg_cossack_uryadnik",            # 11 B=24
        "itm_vaeg_wg_drozd_coat",               # 12 B=22
        "itm_vaeg_wg_dragoon_coat",             # 13 B=22
        "itm_gothic_hv_vampire_suit1",          # 14 B=22
        "itm_vaeg_cossack_tunic",               # 15 B=20
        "itm_vaeg_wg_veteran_coat",             # 16 B=18
        "itm_nobleman_outfit",                  # 17 B=15
        "itm_courtly_outfit",                   # 18 B=14
        "itm_ve_lou_general",                   # 19 B=2
        "itm_ve_clothes_gala_male1",            # 20 B=2
    ]
    lord_civ_hats = [
        "itm_leather_cap",                      # 1  H=18
        "itm_vaeg_kuchma_fur",                  # 2  H=18
        "itm_vaeg_papakha_black_fur",           # 3  H=16
        "itm_vaeg_markov_cap",                  # 4  H=16
        "itm_vaeg_rotm_cap",                    # 5  H=16
        "itm_vaeg_kubanka_white",               # 6  H=14
        "itm_vaeg_kubanka_black",               # 7  H=14
        "itm_vaeg_kubanka_gray",                # 8  H=13
        "itm_vaeg_papakha_black",               # 9  H=13
        "itm_vaeg_cossack_cap",                 # 10 H=12
        "itm_leather_warrior_cap",              # 11 H=18
        "itm_arming_cap",                       # 12 H=7
        "itm_steppe_cap",                       # 13 H=14
        "itm_pilgrim_hood",                     # 14 H=14
        "itm_nomad_cap",                        # 15 H=10
        "itm_inns_pc_mlk_pyro_off4",            # 16 H=24 (<38)
        "itm_inns_pc_mlk_pyro_off2",            # 17 H=17
        "itm_inns_pc_mlk_hat_scarf_gry",        # 18 H=14
        "itm_inns_pc_mlk_hat_scarf",            # 19 H=12
        "itm_fur_hat",                          # 20 H=8
    ]
    lord_boot_pairs = [
        ("itm_black_greaves", "itm_vaeg_black_cav_boots"),          # 35 vs 22
        ("itm_iron_greaves", "itm_vaeg_cossack_boots"),             # 33 vs 18
        ("itm_splinted_greaves", "itm_vaeg_infantry_boots"),        # 28 vs 15
        ("itm_mail_chausses", "itm_nomad_boots"),                   # 24 vs 14
        ("itm_splinted_leather_greaves", "itm_vaeg_serf_puttees"),  # 21 vs 11
    ]
    lord_gloves = [
        "itm_bw_sp_blackgod_knight_gauntlets",
        "itm_bw_sp_throd_gauntlets",
        "itm_gothic_hv_vampire_gauntlets6",
        "itm_gothic_hv_vampire_gauntlets4",
        "itm_gothic_hv_vampire_gauntlets3",
        "itm_gauntlets",
    ]
    lord_horses_rd3 = [
        "itm_gothic_hv_vampire_hunter",         # diff=3 (Sylvanian Stallion)
        "itm_vaeg_cossack_horse_2",             # diff=3
        "itm_hunter",                           # diff=3
        "itm_courser",                          # diff=2
    ]
    lord_horses_rd4 = [
        "itm_vaeg_metz_charger_3",              # diff=4
        "itm_vaeg_metz_charger_2",              # diff=4
        "itm_vaeg_metz_charger_1",              # diff=4
        "itm_charger",                          # diff=4
        "itm_warhorse",                         # diff=4
    ]
    lord_weapons = [
        ["itm_vaeg_nagant_revolver", "itm_vaeg_rifle_ammo", "itm_vaeg_shashka_1881", "itm_vaeg_cossack_pike"],
        ["itm_vaeg_mosin_carbine", "itm_vaeg_rifle_ammo", "itm_gothic_hv_vampire_bardiche", "itm_vaeg_shashka_1881"],
        ["itm_vaeg_trench_shotgun", "itm_vaeg_rifle_ammo", "itm_bw_sp_sledgehammer", "itm_vaeg_cossack_pike"],
        ["itm_vaeg_nagant_revolver", "itm_vaeg_rifle_ammo", "itm_gothic_hv_witch_sword", "itm_gothic_hv_vampire_bardiche3"],
        ["itm_vaeg_red_death_flamer", "itm_vaeg_flame_ammo", "itm_gothic_hv_vampire_bardiche2", "itm_vaeg_shashka_1881"],
    ]

    assert len(set(lord_battle_armors)) == 20
    assert len(set(lord_battle_helms)) == 20
    assert len(set(lord_civ_armors)) == 20
    assert len(set(lord_civ_hats)) == 20

    rd3_idx = 0
    for idx in range(20):
        tid = f"knight_2_{idx + 1}"
        b_armor = lord_battle_armors[idx]
        c_armor = lord_civ_armors[idx]
        b_helm = lord_battle_helms[idx]
        c_hat = lord_civ_hats[idx]
        b_boots, c_boots = lord_boot_pairs[idx % len(lord_boot_pairs)]
        assert_dual_hero(tid, b_armor, c_armor, b_helm, c_hat, b_boots, c_boots)
        if (idx + 1) % 5 == 1:
            # riding == 3
            horse = lord_horses_rd3[rd3_idx % len(lord_horses_rd3)]
            rd3_idx += 1
        else:
            horse = lord_horses_rd4[idx % len(lord_horses_rd4)]
        gloves = lord_gloves[idx % len(lord_gloves)]
        wpns = lord_weapons[idx % len(lord_weapons)]
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
            "clear_guarantee": ["shield"],
            "items": [b_armor, c_armor, b_helm, c_hat, b_boots, c_boots, gloves, horse] + wpns,
        }

    # ------------------------------------------------------------------
    # TIER 1: 20 Unique Carpathian / White-Guard Ladies (kingdom_2_lady_1..20)
    # 1..15: Curated Gothic Female Vampire Evening/Noble Dresses (auto_fix_stats=True for STR 9..14)
    # 16..20: Native K2 / Steppe / Fur winter dresses (diff=0, auto_fix_stats=False)
    # Every lady gets a distinct (dress, hat) pair -> ZERO clones!
    # ------------------------------------------------------------------
    lady_dresses = [
        "itm_gothic_hv_vampire_evening_armour4",
        "itm_gothic_hv_vampire_evening_armour5",
        "itm_gothic_hv_vampire_evening_armour6",
        "itm_gothic_hv_vampire_armour4",
        "itm_gothic_hv_vampire_armour5",
        "itm_gothic_hv_vampire_armour6",
        "itm_gothic_hv_vampire_armour10",
        "itm_gothic_hv_vampire_armour11",
        "itm_gothic_hv_vampire_armour12",
        "itm_gothic_hv_vampire_armour22",
        "itm_gothic_hv_vampire_armour23",
        "itm_gothic_hv_vampire_armour24",
        "itm_gothic_hv_vampire_armour34",
        "itm_gothic_hv_vampire_armour35",
        "itm_gothic_hv_vampire_armour36",
        "itm_vaeg_fem_noble_blue",
        "itm_vaeg_fem_noble_brown",
        "itm_vaeg_fem_dress_red",
        "itm_vaeg_fem_dress_black",
        "itm_vaeg_fem_komissar_dress",
    ]
    lady_hats = [
        "itm_vaeg_fem_hat_a",
        "itm_vaeg_fem_hat_black",
        "itm_vaeg_fem_hat_blue",
        "itm_vaeg_fem_hat_brown",
        "itm_vaeg_fem_hat_green",
        "itm_vaeg_fem_kerchief",
        "itm_dac_pilgrim_hood",
        "itm_dac_common_hood",
        "itm_dac_hood_b",
        "itm_dac_hood_c",
        "itm_dac_hood_d",
        "itm_dac_woolen_hood",
        "itm_vaeg_kubanka_white",
        "itm_vaeg_kubanka_black",
        "itm_vaeg_kubanka_gray",
        "itm_vaeg_papakha_black",
        "itm_vaeg_papakha_colonel",
        "itm_vaeg_kuchma_fur",
        "itm_vaeg_hetman_papakha",
        "itm_vaeg_papakha_black_fur",
    ]
    lady_shoes = [
        "itm_vaeg_fem_shoes",
        "itm_vaeg_cossack_boots",
        "itm_vaeg_black_cav_boots",
        "itm_vaeg_civ_boots",
        "itm_vaeg_infantry_boots",
    ]
    assert len(set(lady_dresses)) == 20
    assert len(set(lady_hats)) == 20
    for i in range(20):
        tid = f"kingdom_2_lady_{i + 1}"
        d, h, s = lady_dresses[i], lady_hats[i], lady_shoes[i % len(lady_shoes)]
        assert items[d]["civ"] and items[h]["civ"] and items[s]["civ"], tid
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": i < 18,
            "guarantee": ["armor", "boots", "helmet"],
            "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
            "items": [d, h, s],
        }

    # ------------------------------------------------------------------
    # TIER 2: K2 Garrison, Messenger & Deserter (4 troops)
    # ------------------------------------------------------------------
    troops["vaegir_castle_guard"] = {
        "mode": "replace_all",
        "min_level": 24,
        "min_wp_firearm": 120,
        "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
        "clear_guarantee": ["horse", "shield"],
        "items": [
            "itm_vaeg_boyar_lamellar",
            "itm_vaeg_boyar_heavy_mail",
            "itm_vaeg_litchina_helm",
            "itm_vaeg_boyar_mask_helm",
            "itm_iron_greaves",
            "itm_vaeg_black_cav_boots",
            "itm_gothic_hv_vampire_gauntlets4",
            "itm_vaeg_trench_shotgun",
            "itm_vaeg_mosin_bayonet",
            "itm_vaeg_rifle_ammo",
            "itm_gothic_hv_vampire_bardiche",
        ],
    }
    troops["vaegir_prison_guard"] = {
        "mode": "replace_all",
        "min_level": 22,
        "min_wp_firearm": 105,
        "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
        "clear_guarantee": ["horse", "shield"],
        "items": [
            "itm_vaeg_wg_kornilov_coat",
            "itm_vaeg_wg_trench_black",
            "itm_vaeg_adrian_helm",
            "itm_bw_sp_ashmaker_gas_mask",
            "itm_vaeg_infantry_boots",
            "itm_vaeg_cossack_gloves",
            "itm_vaeg_mosin_carbine",
            "itm_vaeg_nagant_revolver",
            "itm_vaeg_rifle_ammo",
            "itm_bw_sp_sledgehammer_small",
            "itm_bw_sp_ashmaker_war_club",
        ],
    }
    troops["vaegir_messenger"] = {
        "mode": "replace_all",
        "min_level": 22,
        "min_riding": 4,
        "min_wp_firearm": 110,
        "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
        "clear_guarantee": ["shield", "polearm", "gloves"],
        "items": [
            "itm_vaeg_cossack_tunic",
            "itm_vaeg_wg_dragoon_coat",
            "itm_vaeg_cossack_cap",
            "itm_vaeg_papakha_black",
            "itm_vaeg_cossack_boots",
            "itm_vaeg_cossack_horse_2",
            "itm_vaeg_mosin_carbine",
            "itm_vaeg_rifle_ammo",
            "itm_vaeg_shashka_1881",
        ],
    }
    troops["vaegir_deserter"] = {
        "mode": "replace_all",
        "min_level": 12,
        "min_wp_firearm": 80,
        "guarantee": ["boots", "armor", "ranged"],
        "clear_guarantee": ["horse", "shield", "helmet", "polearm", "gloves"],
        "items": [
            "itm_vaeg_wg_volunteer",
            "itm_vaeg_wg_pvt_coat",
            "itm_vaeg_kubanka_gray",
            "itm_vaeg_papakha_black_fur",
            "itm_vaeg_serf_puttees",
            "itm_vaeg_mosin_rifle",
            "itm_vaeg_rifle_ammo",
            "itm_vaeg_mosin_bayonet_melee",
            "itm_inns_bw_pickaxe",
        ],
    }

    # ------------------------------------------------------------------
    # TIER 3: 4 Towns (town_8, 9, 11, 13) x 9 roles + trp_vaegir_merchant + 19 K2 Village Elders
    # ------------------------------------------------------------------
    towns = ["town_8", "town_9", "town_11", "town_13"]
    female_town_npcs = {
        "town_8_weaponsmith",
        "town_9_tavernkeeper",
        "town_11_tavernkeeper",
        "town_13_tavernkeeper",
        "town_13_merchant",
    }

    # All town NPC role pools strictly use civ=1, diff<=7 items (str=7 on town NPCs)
    male_role_pools = {
        "seneschal": [
            ("itm_vaeg_wg_colonel_coat", "itm_vaeg_papakha_colonel", "itm_vaeg_black_cav_boots"),
            ("itm_vaeg_hetman_cherkeska", "itm_vaeg_hetman_papakha", "itm_vaeg_cossack_boots"),
            ("itm_ve_lou_general", "itm_vaeg_rotm_cap", "itm_vaeg_black_cav_boots"),
            ("itm_gothic_hv_vampire_suit1", "itm_leather_cap", "itm_vaeg_cossack_boots"),
        ],
        "arena_master": [
            ("itm_vaeg_cossack_uryadnik", "itm_vaeg_papakha_black", "itm_vaeg_cossack_boots"),
            ("itm_vaeg_wg_dragoon_coat", "itm_vaeg_cossack_cap", "itm_vaeg_cossack_boots"),
            ("itm_vaeg_black_cossack", "itm_vaeg_kuchma_fur", "itm_vaeg_black_cav_boots"),
            ("itm_vaeg_wg_rotm_coat", "itm_vaeg_rotm_cap", "itm_vaeg_cossack_boots"),
        ],
        "armorer": [
            ("itm_vaeg_wg_veteran_coat", "itm_vaeg_kubanka_black", "itm_vaeg_infantry_boots"),
            ("itm_vaeg_civ_blouse_b", "itm_vaeg_kubanka_gray", "itm_vaeg_civ_boots"),
            ("itm_vaeg_wg_pvt_coat", "itm_vaeg_papakha_black_fur", "itm_vaeg_infantry_boots"),
            ("itm_vaeg_cossack_tunic", "itm_inns_pc_mlk_pyro_off1", "itm_vaeg_cossack_boots"),
        ],
        "weaponsmith": [
            ("itm_vaeg_wg_pvt_coat", "itm_vaeg_kubanka_black", "itm_vaeg_infantry_boots"),
            ("itm_vaeg_wg_veteran_coat", "itm_vaeg_papakha_black_fur", "itm_vaeg_infantry_boots"),
            ("itm_vaeg_civ_coat_b", "itm_vaeg_cossack_cap", "itm_vaeg_cossack_boots"),
            ("itm_vaeg_cossack_tunic", "itm_inns_pc_mlk_pyro_off2", "itm_vaeg_infantry_boots"),
        ],
        "tavernkeeper": [
            ("itm_vaeg_civ_coat_a", "itm_vaeg_civ_fura_b", "itm_vaeg_civ_boots"),
            ("itm_vaeg_civ_coat_b", "itm_vaeg_kubanka_gray", "itm_vaeg_serf_puttees"),
            ("itm_vaeg_civ_blouse_a", "itm_vaeg_civ_fura", "itm_vaeg_civ_boots"),
            ("itm_vaeg_civ_coat_c", "itm_vaeg_civ_bowler", "itm_vaeg_serf_puttees"),
        ],
        "merchant": [
            ("itm_vaeg_civ_coat_c", "itm_vaeg_civ_bowler", "itm_vaeg_cossack_boots"),
            ("itm_ve_clothes_gala_male1", "itm_vaeg_civ_fura", "itm_vaeg_black_cav_boots"),
            ("itm_vaeg_civ_coat_b", "itm_vaeg_kuchma_fur", "itm_vaeg_cossack_boots"),
            ("itm_vaeg_civ_coat_a", "itm_vaeg_papakha_colonel", "itm_vaeg_cossack_boots"),
        ],
        "horse_merchant": [
            ("itm_vaeg_wg_dragoon_coat", "itm_vaeg_papakha_black_fur", "itm_vaeg_cossack_boots"),
            ("itm_vaeg_cossack_tunic", "itm_vaeg_kuchma_fur", "itm_vaeg_cossack_boots"),
            ("itm_vaeg_wg_wrangel_coat", "itm_vaeg_rotm_cap", "itm_vaeg_black_cav_boots"),
            ("itm_vaeg_cossack_uryadnik", "itm_vaeg_civ_fura_b", "itm_vaeg_civ_boots"),
        ],
        "mayor": [
            ("itm_ve_ria_leader1", "itm_vaeg_hetman_papakha", "itm_vaeg_black_cav_boots"),
            ("itm_vaeg_wg_drozd_coat", "itm_vaeg_papakha_colonel", "itm_vaeg_cossack_boots"),
            ("itm_gothic_hv_vampire_suit1", "itm_vaeg_kuchma_fur", "itm_vaeg_black_cav_boots"),
            ("itm_vaeg_wg_colonel_coat", "itm_vaeg_markov_cap", "itm_vaeg_cossack_boots"),
        ],
        "master_craftsman": [
            ("itm_vaeg_wg_trench_black", "itm_inns_pc_mlk_pyro_off3", "itm_vaeg_cossack_boots"),
            ("itm_inns_pc_mlk_leather_uniform_br", "itm_inns_pc_mlk_hat_scarf_gry", "itm_vaeg_infantry_boots"),
            ("itm_vaeg_civ_blouse_b", "itm_vaeg_civ_fura_b", "itm_vaeg_civ_boots"),
            ("itm_vaeg_wg_kornilov_sgt", "itm_vaeg_markov_cap", "itm_vaeg_infantry_boots"),
        ],
    }
    female_town_outfits = {
        "town_8_weaponsmith": ("itm_vaeg_fem_komissar_grey", "itm_vaeg_fem_hat_brown", "itm_vaeg_fem_shoes"),
        "town_9_tavernkeeper": ("itm_vaeg_fem_dress_brown", "itm_vaeg_fem_kerchief", "itm_vaeg_fem_shoes"),
        "town_11_tavernkeeper": ("itm_vaeg_fem_dress_green", "itm_vaeg_fem_hat_green", "itm_vaeg_fem_shoes"),
        "town_13_tavernkeeper": ("itm_vaeg_fem_dress_blue", "itm_vaeg_fem_kerchief", "itm_vaeg_fem_shoes"),
        "town_13_merchant": ("itm_vaeg_fem_noble_brown", "itm_vaeg_fem_hat_a", "itm_vaeg_fem_shoes"),
    }

    for ti, town in enumerate(towns):
        for role, pool in male_role_pools.items():
            tid = f"{town}_{role}"
            if tid in female_town_npcs:
                armor, hat, boots = female_town_outfits[tid]
            else:
                armor, hat, boots = pool[ti]
            assert items[armor]["civ"] and items[hat]["civ"] and items[boots]["civ"], tid
            assert items[armor]["diff"] <= 7 and items[hat]["diff"] <= 7 and items[boots]["diff"] <= 7, tid
            troops[tid] = {
                "mode": "replace_all",
                "auto_fix_stats": False,
                "guarantee": ["armor", "boots", "helmet"],
                "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
                "items": [armor, hat, boots],
            }

    # trp_vaegir_merchant (Reyvadin startup quest merchant; str=7 -> diff<=7)
    troops["vaegir_merchant"] = {
        "mode": "replace_all",
        "auto_fix_stats": False,
        "min_wp_firearm": 90,
        "guarantee": ["armor", "boots", "helmet"],
        "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
        "items": [
            "itm_vaeg_wg_colonel_coat",
            "itm_vaeg_papakha_colonel",
            "itm_vaeg_cossack_boots",
            "itm_vaeg_nagant_revolver",
            "itm_vaeg_rifle_ammo",
            "itm_vaeg_shashka_1881",
        ],
    }

    # 18 fac_kingdom_2 Village Elders (verified 2-pass bound centers from game_start)
    k2_villages = [14, 16, 17, 18, 19, 20, 21, 22, 49, 50, 58, 62, 66, 67, 74, 85, 86, 87]
    elder_coats = [
        "itm_vaeg_peasant_a",
        "itm_vaeg_peasant_b",
        "itm_vaeg_peasant_c",
        "itm_vaeg_civ_blouse_a",
        "itm_vaeg_civ_blouse_b",
        "itm_vaeg_civ_coat_a",
        "itm_vaeg_wg_volunteer",
        "itm_vaeg_cossack_tunic",
    ]
    elder_hats = [
        "itm_vaeg_kubanka_gray",
        "itm_vaeg_kubanka_black",
        "itm_vaeg_kubanka_white",
        "itm_vaeg_papakha_black",
        "itm_vaeg_papakha_black_fur",
        "itm_vaeg_civ_fura_b",
        "itm_vaeg_civ_fura",
        "itm_vaeg_civ_bowler",
    ]
    for vi, vno in enumerate(k2_villages):
        tid = f"village_{vno}_elder"
        coat = elder_coats[vi % len(elder_coats)]
        hat = elder_hats[vi % len(elder_hats)]
        boots = "itm_vaeg_serf_puttees" if vi % 2 == 0 else "itm_vaeg_civ_boots"
        assert items[coat]["civ"] and items[hat]["civ"] and items[boots]["civ"], tid
        assert items[coat]["diff"] <= 7, tid
        troops[tid] = {
            "mode": "replace_all",
            "auto_fix_stats": False,
            "guarantee": ["armor", "boots", "helmet"],
            "clear_guarantee": ["horse", "shield", "ranged", "gloves", "polearm"],
            "items": [coat, hat, boots],
        }

    # ------------------------------------------------------------------
    # STRICT ZERO-OVERLAP & ZERO-UNDEAD & ZERO-MECH-MOUNT VALIDATION
    # ------------------------------------------------------------------
    k1_used = collect_used_items(os.path.join(LAB_DIR, "tools", "swadia_overhaul_spec.json")) | collect_used_items(
        os.path.join(LAB_DIR, "tools", "swadia_npc_overhaul_spec.json")
    )
    k2_npc_used = set()
    for t in troops.values():
        k2_npc_used.update(t["items"])
    # Include civilian trigger items as well
    k2_civ_items = {
        "itm_vaeg_peasant_a", "itm_vaeg_peasant_b", "itm_vaeg_peasant_c",
        "itm_vaeg_civ_coat_a", "itm_vaeg_civ_coat_b", "itm_vaeg_civ_blouse_a",
        "itm_vaeg_kubanka_gray", "itm_vaeg_civ_fura_b", "itm_vaeg_civ_fura", "itm_vaeg_civ_bowler",
        "itm_vaeg_serf_puttees", "itm_vaeg_civ_boots",
        "itm_vaeg_fem_dress_blue", "itm_vaeg_fem_dress_brown", "itm_vaeg_fem_dress_green",
        "itm_vaeg_fem_dress_red", "itm_vaeg_fem_nurse_dress",
        "itm_vaeg_fem_kerchief", "itm_vaeg_fem_hat_brown", "itm_vaeg_fem_hat_green", "itm_vaeg_fem_hat_a",
        "itm_vaeg_fem_shoes",
    }
    k2_all_npc_and_civ = k2_npc_used | k2_civ_items

    overlap = sorted(k1_used & k2_all_npc_and_civ)
    assert not overlap, f"K1 vs K2 NPC/Civ item overlap detected: {overlap}"

    undead_banned = [
        x
        for x in k2_all_npc_and_civ
        if x.startswith("itm_whn_")
        or "skeleton" in x
        or "skull" in x
        or "vampire_lord_helm" in x
    ]
    assert not undead_banned, f"Undead/skeleton items banned in K2 human NPCs: {undead_banned}"

    mech_banned = [
        x
        for x in k2_all_npc_and_civ
        if x.startswith("itm_lab_veh_") or x.startswith("itm_swad_tank_steed_")
    ]
    assert not mech_banned, f"Mechanical mounts banned on K2 NPCs: {mech_banned}"

    spec = {
        "portable_rebuilt": True,
        "troops": troops,
    }
    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
    print(f"Wrote K2 NPC spec: {len(troops)} troops (0 K1 overlap, 0 undead, 0 mech mounts) -> {SPEC_PATH}")
    return troops


def patch_module_scripts():
    path = os.path.join(MS_DIR, "module_scripts.py")
    src = open(path, "r", encoding="utf-8").read()
    marker_k2 = "# [K2_NPC_OVERHAUL] fac_kingdom_2 ladies use curated outfits"
    if marker_k2 in src:
        print("module_scripts.py already patched for K2 lady outfits")
        return

    nl = "\r\n" if "\r\n" in src else "\n"
    target = (
        f"\t(try_begin),{nl}"
        f'\t\t(eq, ":faction_no", "fac_kingdom_1"),{nl}'
        f"\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits{nl}"
        f"\t(else_try),{nl}"
    )
    replacement = (
        f"\t(try_begin),{nl}"
        f'\t\t(this_or_next|eq, ":faction_no", "fac_kingdom_1"),{nl}'
        f'\t\t(eq, ":faction_no", "fac_kingdom_2"),{nl}'
        f"\t\t# [K1_NPC_OVERHAUL] fac_kingdom_1 ladies use curated outfits{nl}"
        f"\t\t{marker_k2}{nl}"
        f"\t(else_try),{nl}"
    )
    if target not in src:
        raise RuntimeError("Could not locate K1 add_lady_items guard in module_scripts.py")
    src = src.replace(target, replacement, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(src)
    print("Patched module_scripts.py: script_add_lady_items preserves K1 & K2 lady outfits")


def patch_mission_templates():
    path = os.path.join(MS_DIR, "module_mission_templates.py")
    src = open(path, "r", encoding="utf-8").read()
    crlf = "\r\n" in src
    nl = "\r\n" if crlf else "\n"

    trig_name = "common_enforce_vaegir_civilians"
    block = f"""{trig_name} = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (is_between, "$current_town", centers_begin, centers_end),
    (party_slot_eq, "$current_town", slot_center_original_faction, "fac_kingdom_2"),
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
        (agent_equip_item, ":agent_no", "itm_vaeg_peasant_a"),
        (agent_equip_item, ":agent_no", "itm_vaeg_kubanka_gray"),
        (agent_equip_item, ":agent_no", "itm_vaeg_serf_puttees"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_vaeg_peasant_b"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_fura_b"),
        (agent_equip_item, ":agent_no", "itm_vaeg_serf_puttees"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_vaeg_peasant_c"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_fura"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_blouse_a"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_fura_b"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_boots"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_coat_a"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_bowler"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_boots"),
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
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_dress_blue"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_kerchief"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_shoes"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_dress_brown"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_kerchief"),
        (agent_equip_item, ":agent_no", "itm_vaeg_civ_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_dress_green"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_hat_green"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_shoes"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_dress_red"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_hat_brown"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_shoes"),
      (else_try),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_nurse_dress"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_hat_a"),
        (agent_equip_item, ":agent_no", "itm_vaeg_fem_shoes"),
      (try_end),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor_mt = "common_enforce_swadia_civilians = ("
        idx = src.index(anchor_mt)
        src = src[:idx] + block + src[idx:]
        print("Inserted common_enforce_vaegir_civilians trigger definition")
    else:
        src = re.sub(
            rf"{trig_name}\s*=\s*\(\s*\r?\n.*?^\s*\]\)\s*\r?\n\s*\r?\n",
            block,
            src,
            count=1,
            flags=re.M | re.S,
        )
        print("Updated existing common_enforce_vaegir_civilians trigger definition")

    templates_to_attach = [
        "town_center",
        "town_default",
        "village_center",
        "village_attack_bandits",
        "village_raid",
        "village_training",
        "bandits_at_night",
        "alley_fight",
        "town_fight",
        "back_alley_kill_local_merchant",
        "back_alley_revolt",
        "castle_visit",
    ]
    for tname in templates_to_attach:
        m = re.search(rf'^\s*"{tname}"\s*,', src, re.M)
        if not m:
            raise RuntimeError(f"Could not find mission template {tname!r}")
        t_start = m.start()
        m_next = re.search(r'\r?\n  \(\s*\r?\n\s*"[a-z0-9_]+"', src[t_start + 20:])
        t_end = t_start + 20 + m_next.start() if m_next else len(src)
        chunk = src[t_start:t_end]
        if trig_name in chunk:
            print(f"Mission template {tname} already has {trig_name}")
            continue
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
