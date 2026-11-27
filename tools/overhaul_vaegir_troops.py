#!/usr/bin/env python3
"""
Phase 2 (Revised): Overhaul the 10 fac_kingdom_2 (Vaegir) regular troop tree units in SnS_remake.

Theme: 1919-1923 White-Guard Warlords x Carpathian Boyars x Poe's Red Death / Metzengerstein.
Strict Rules Enforced:
  1. ZERO gear overlap with fac_kingdom_1 (Swadia troops + NPCs).
  2. ZERO undead / skeleton / vampire-bat helmets in K2 human roster.
  3. True Cossack cavalry silhouettes for T4-C & T5-C.
  4. Pure-melee bayoneted rifle (itp_type_polearm, NO ranged flags) for bayonet-charge infantry,
     and 100% shootable itcf_shoot_musket firearms for all ranged troops & trench shotguns/flamers.
"""

import json
import os
import re
import sys

LAB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_PATH = os.path.join(LAB_DIR, "tools", "vaegir_overhaul_spec.json")
CNS_TROOPS = os.path.join(LAB_DIR, "languages", "cns", "troops.csv")


def collect_used_items(spec_path):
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
        "vaegir_recruit": {
            "name": "Tundra Serf Conscript",
            "plural": "Tundra Serf Conscripts",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 4,
            "guarantee": ["boots", "armor"],
            "clear_guarantee": ["helmet", "shield", "ranged", "horse"],
            "wp_expr": "wp_one_handed(65) | wp_two_handed(70) | wp_polearm(60) | wp_firearm(45)",
            "items": [
                "itm_vaeg_wg_volunteer",
                "itm_vaeg_wg_pvt_coat",
                "itm_inns_bw_hood_brown_gasmask",
                "itm_inns_bw_gas_mask_ca_90",
                "itm_vaeg_kubanka_gray",
                "itm_vaeg_serf_puttees",
                "itm_inns_bw_pickaxe",
                "itm_inns_bw_crowbar",
            ],
        },
        "vaegir_footman": {
            "name": "White-Guard Railway Militia",
            "plural": "White-Guard Railway Militias",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 9,
            "guarantee": ["boots", "armor", "helmet", "gloves"],
            "clear_guarantee": ["shield", "horse", "ranged"],
            "wp_expr": "wp_one_handed(80) | wp_two_handed(85) | wp_polearm(95) | wp_firearm(60) | wp_throwing(90)",
            "items": [
                "itm_vaeg_wg_pvt_coat",
                "itm_vaeg_wg_veteran_coat",
                "itm_vaeg_kubanka_black",
                "itm_vaeg_cossack_cap",
                "itm_vaeg_papakha_black_fur",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_serf_puttees",
                "itm_vaeg_infantry_boots",
                "itm_vaeg_mosin_bayonet_melee",
                "itm_bw_sp_ashmaker_war_club",
            ],
        },
        "vaegir_veteran": {
            "name": "Markov Shock-Infantry",
            "plural": "Markov Shock-Infantries",
            "mode": "replace_all",
            "mounted": True,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
            "clear_guarantee": ["shield"],
            "wp_expr": "wp_one_handed(95) | wp_two_handed(110) | wp_polearm(110) | wp_firearm(90)",
            "items": [
                "itm_vaeg_wg_kornilov_sgt",
                "itm_vaeg_wg_markov_coat",
                "itm_vaeg_wg_trench_black",
                "itm_vaeg_cossack_horse_1",
                "itm_vaeg_cossack_horse_2",
                "itm_vaeg_markov_cap",
                "itm_vaeg_adrian_helm",
                "itm_vaeg_papakha_black",
                "itm_inns_bw_vitzland_helmet_gasmask",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_infantry_boots",
                "itm_bw_sp_sledgehammer",
                "itm_bw_sp_miasma_pick",
                "itm_gothic_hv_vampire_bardiche",
                "itm_vaeg_nagant_revolver",
                "itm_vaeg_rifle_ammo",
            ],
        },
        "vaegir_infantry": {
            "name": "Carpathian Ironclad Breacher",
            "plural": "Carpathian Ironclad Breachers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 19,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["shield", "horse"],
            "wp_expr": "wp_one_handed(110) | wp_two_handed(125) | wp_polearm(125) | wp_firearm(110)",
            "items": [
                "itm_vaeg_boyar_heavy_mail",
                "itm_vaeg_boyar_lamellar",
                "itm_gothic_hv_vampire_armour",
                "itm_vaeg_wg_kornilov_coat",
                "itm_vaeg_boyar_mask_helm",
                "itm_inns_bw_vitzland_salet_3_gasmask",
                "itm_vaeg_adrian_helm",
                "itm_inns_bw_upgrade_iron_mask_3",
                "itm_gothic_hv_vampire_gauntlets3",
                "itm_gothic_hv_vampire_greaves5",
                "itm_vaeg_infantry_boots",
                "itm_gothic_hv_vampire_bardiche",
                "itm_gothic_hv_vampire_bardiche2",
                "itm_bw_sp_sledgehammer",
                "itm_vaeg_trench_shotgun",
                "itm_vaeg_rifle_ammo",
            ],
        },
        "vaegir_guard": {
            "name": "Red-Death Furnace Immortal",
            "plural": "Red-Death Furnace Immortals",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["shield", "horse"],
            "wp_expr": "wp_one_handed(130) | wp_two_handed(150) | wp_polearm(145) | wp_firearm(130)",
            "items": [
                "itm_gothic_hv_vampire_plate_armour_red",
                "itm_vaeg_boyar_lamellar",
                "itm_vaeg_litchina_helm",
                "itm_vaeg_boyar_mask_helm",
                "itm_inns_bw_vitzland_salet_3_gasmask",
                "itm_gothic_hv_vampire_gauntlets4",
                "itm_gothic_hv_vampire_greaves4",
                "itm_gothic_hv_vampire_greaves6",
                "itm_gothic_hv_vampire_bardiche",
                "itm_gothic_hv_vampire_bardiche3",
                "itm_bw_sp_giant_hammer",
                "itm_vaeg_trench_shotgun",
                "itm_vaeg_rifle_ammo",
            ],
        },
        "vaegir_skirmisher": {
            "name": "Siberian Snow Jaeger",
            "plural": "Siberian Snow Jaegers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["shield", "horse"],
            "wp_expr": "wp_one_handed(65) | wp_two_handed(60) | wp_polearm(60) | wp_firearm(85)",
            "items": [
                "itm_vaeg_wg_volunteer",
                "itm_vaeg_wg_pvt_coat",
                "itm_vaeg_wg_veteran_coat",
                "itm_vaeg_kubanka_white",
                "itm_vaeg_papakha_black_fur",
                "itm_inns_bw_hood_brown_gasmask",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_serf_puttees",
                "itm_vaeg_infantry_boots",
                "itm_vaeg_mosin_rifle",
                "itm_vaeg_rifle_ammo",
                "itm_inns_bw_pickaxe",
            ],
        },
        "vaegir_archer": {
            "name": "White-Guard Line Sharpshooter",
            "plural": "White-Guard Line Sharpshooters",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 19,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["shield", "horse"],
            "wp_expr": "wp_one_handed(70) | wp_two_handed(65) | wp_polearm(65) | wp_firearm(105)",
            "items": [
                "itm_vaeg_wg_veteran_coat",
                "itm_vaeg_wg_drozd_coat",
                "itm_vaeg_wg_kornilov_sgt",
                "itm_vaeg_adrian_helm",
                "itm_vaeg_papakha_black",
                "itm_vaeg_kuchma_fur",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_infantry_boots",
                "itm_vaeg_cossack_boots",
                "itm_vaeg_mosin_rifle",
                "itm_vaeg_mosin_bayonet",
                "itm_vaeg_rifle_ammo",
                "itm_inns_bw_pickaxe",
            ],
        },
        "vaegir_marksman": {
            "name": "Carpathian Frost-Marksman",
            "plural": "Carpathian Frost-Marksmen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["shield", "horse"],
            "wp_expr": "wp_one_handed(70) | wp_two_handed(65) | wp_polearm(65) | wp_firearm(125)",
            "items": [
                "itm_vaeg_wg_drozd_coat",
                "itm_vaeg_wg_wrangel_coat",
                "itm_vaeg_wg_trench_black",
                "itm_vaeg_papakha_colonel",
                "itm_vaeg_kuchma_fur",
                "itm_vaeg_adrian_helm",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_infantry_boots",
                "itm_vaeg_cossack_boots",
                "itm_vaeg_mosin_bayonet",
                "itm_vaeg_rifle_ammo",
                "itm_inns_bw_pickaxe",
            ],
        },
        "vaegir_horseman": {
            "name": "Cossack Papakha Dragoon",
            "plural": "Cossack Papakha Dragoons",
            "mode": "replace_all",
            "mounted": True,
            "min_level": 18,
            "min_riding": 3,
            "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
            "clear_guarantee": ["shield"],
            "wp_expr": "wp_one_handed(80) | wp_two_handed(70) | wp_polearm(80) | wp_firearm(75)",
            "items": [
                "itm_vaeg_cossack_horse_1",
                "itm_vaeg_cossack_horse_2",
                "itm_vaeg_cossack_tunic",
                "itm_vaeg_wg_dragoon_coat",
                "itm_vaeg_cossack_uryadnik",
                "itm_vaeg_papakha_black",
                "itm_vaeg_kuchma_fur",
                "itm_vaeg_cossack_cap",
                "itm_vaeg_papakha_black_fur",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_infantry_boots",
                "itm_vaeg_cossack_boots",
                "itm_vaeg_cossack_pike",
                "itm_vaeg_shashka_1881",
                "itm_vaeg_mosin_carbine",
                "itm_vaeg_rifle_ammo",
            ],
        },
        "vaegir_knight": {
            "name": "Metzengerstein Black-Iron Chevalier",
            "plural": "Metzengerstein Black-Iron Chevaliers",
            "mode": "replace_all",
            "mounted": True,
            "min_level": 23,
            "min_riding": 4,
            "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
            "clear_guarantee": ["shield"],
            "wp_expr": "wp_one_handed(105) | wp_two_handed(90) | wp_polearm(105) | wp_firearm(85)",
            "items": [
                "itm_vaeg_metz_charger_1",
                "itm_vaeg_metz_charger_2",
                "itm_vaeg_metz_charger_3",
                "itm_vaeg_black_cossack",
                "itm_vaeg_wg_colonel_coat",
                "itm_vaeg_hetman_cherkeska",
                "itm_vaeg_hetman_papakha",
                "itm_vaeg_papakha_colonel",
                "itm_vaeg_adrian_helm",
                "itm_vaeg_cossack_gloves",
                "itm_vaeg_cossack_boots",
                "itm_vaeg_black_cav_boots",
                "itm_vaeg_cossack_pike",
                "itm_vaeg_shashka_1881",
                "itm_vaeg_nagant_revolver",
                "itm_vaeg_rifle_ammo",
            ],
        },
    }

    # Strict zero-overlap + zero-undead validation
    k1_used = collect_used_items(os.path.join(LAB_DIR, "tools", "swadia_overhaul_spec.json")) | collect_used_items(
        os.path.join(LAB_DIR, "tools", "swadia_npc_overhaul_spec.json")
    )
    k2_used = set()
    for t in troops.values():
        k2_used.update(t["items"])
    # Also check trigger-swapped items
    k2_used.update(
        [
            "itm_inns_bw_shovel",
            "itm_vaeg_vodka_bottle",
            "itm_vaeg_mosin_bayonet_melee",
            "itm_vaeg_red_death_flamer",
            "itm_vaeg_flame_ammo",
            "itm_vaeg_metford_heavy",
        ]
    )

    overlap = sorted(k1_used & k2_used)
    assert not overlap, f"K1 vs K2 item overlap detected: {overlap}"

    undead_banned = [
        x
        for x in k2_used
        if x.startswith("itm_whn_")
        or "skeleton" in x
        or "skull" in x
        or "vampire_lord_helm" in x
    ]
    assert not undead_banned, f"Undead/skeleton items banned in K2 human troops: {undead_banned}"

    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": troops}, f, indent=2, ensure_ascii=False)
    print(f"Wrote K2 troop spec ({len(troops)} troops, 0 K1 overlap, 0 undead) -> {SPEC_PATH}")


def patch_cns_troops_csv():
    cns_map = {
        "trp_vaegir_recruit": "冻土农奴征召兵",
        "trp_vaegir_recruit_pl": "冻土农奴征召兵",
        "trp_vaegir_footman": "白卫铁道巡警",
        "trp_vaegir_footman_pl": "白卫铁道巡警",
        "trp_vaegir_veteran": "马尔科夫重装冲击兵",
        "trp_vaegir_veteran_pl": "马尔科夫重装冲击兵",
        "trp_vaegir_infantry": "喀尔巴阡铁炉破甲兵",
        "trp_vaegir_infantry_pl": "喀尔巴阡铁炉破甲兵",
        "trp_vaegir_guard": "红死病熔炉禁卫",
        "trp_vaegir_guard_pl": "红死病熔炉禁卫",
        "trp_vaegir_skirmisher": "西伯利亚雪原猎兵",
        "trp_vaegir_skirmisher_pl": "西伯利亚雪原猎兵",
        "trp_vaegir_archer": "白卫近卫线列猎兵",
        "trp_vaegir_archer_pl": "白卫近卫线列猎兵",
        "trp_vaegir_marksman": "喀尔巴阡寒霜神射手",
        "trp_vaegir_marksman_pl": "喀尔巴阡寒霜神射手",
        "trp_vaegir_horseman": "哥萨克护耳龙骑兵",
        "trp_vaegir_horseman_pl": "哥萨克护耳龙骑兵",
        "trp_vaegir_knight": "梅岑格施泰因黑铁重骑",
        "trp_vaegir_knight_pl": "梅岑格施泰因黑铁重骑",
    }
    raw = open(CNS_TROOPS, "r", encoding="utf-8").read()
    crlf = "\r\n" in raw
    nl = "\r\n" if crlf else "\n"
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
    crlf = "\r\n" in src
    nl = "\r\n" if crlf else "\n"

    trig_name = "common_enforce_vaegir_kits"
    block = f"""{trig_name} = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # T1 Tundra Serf Conscript: 50% swap pickaxe/crowbar to 2H engineer shovel
      (eq, ":troop_no", "trp_vaegir_recruit"),
      (store_random_in_range, ":roll", 0, 2),
      (eq, ":roll", 1),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_bw_pickaxe"),
        (agent_unequip_item, ":agent_no", "itm_inns_bw_pickaxe"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_bw_crowbar"),
        (agent_unequip_item, ":agent_no", "itm_inns_bw_crowbar"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_inns_bw_shovel"),
      (agent_set_wielded_item, ":agent_no", "itm_inns_bw_shovel"),
    (else_try),
      # T2 White-Guard Railway Militia: pure-melee bayonet-charge grey cattle, 25% throw empty vodka bottles
      (eq, ":troop_no", "trp_vaegir_footman"),
      (store_random_in_range, ":roll", 0, 4),
      (try_begin),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_vaeg_vodka_bottle"),
        (agent_set_wielded_item, ":agent_no", "itm_vaeg_vodka_bottle"),
      (else_try),
        (agent_has_item_equipped, ":agent_no", "itm_vaeg_mosin_bayonet_melee"),
        (agent_set_wielded_item, ":agent_no", "itm_vaeg_mosin_bayonet_melee"),
      (try_end),
    (else_try),
      # T3-M Markov Shock-Infantry: 50% charge with pure-melee bayoneted Mosin
      (eq, ":troop_no", "trp_vaegir_veteran"),
      (store_random_in_range, ":roll", 0, 2),
      (eq, ":roll", 1),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_bw_sp_sledgehammer"),
        (agent_unequip_item, ":agent_no", "itm_bw_sp_sledgehammer"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_bw_sp_miasma_pick"),
        (agent_unequip_item, ":agent_no", "itm_bw_sp_miasma_pick"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_gothic_hv_vampire_bardiche"),
        (agent_unequip_item, ":agent_no", "itm_gothic_hv_vampire_bardiche"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_vaeg_mosin_bayonet_melee"),
      (agent_set_wielded_item, ":agent_no", "itm_vaeg_mosin_bayonet_melee"),
    (else_try),
      # T5-M Red-Death Furnace Immortal: 25% swap trench shotgun for working Ashmaker napalm flamer
      (eq, ":troop_no", "trp_vaegir_guard"),
      (store_random_in_range, ":roll", 0, 4),
      (eq, ":roll", 1),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_vaeg_trench_shotgun"),
        (agent_unequip_item, ":agent_no", "itm_vaeg_trench_shotgun"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_vaeg_rifle_ammo"),
        (agent_unequip_item, ":agent_no", "itm_vaeg_rifle_ammo"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_vaeg_red_death_flamer"),
      (agent_equip_item, ":agent_no", "itm_vaeg_flame_ammo"),
      (agent_set_wielded_item, ":agent_no", "itm_vaeg_red_death_flamer"),
    (else_try),
      # T5-R Carpathian Frost-Marksman: 20% swap Mosin bayonet for working Metford heavy anti-armor rifle
      (eq, ":troop_no", "trp_vaegir_marksman"),
      (store_random_in_range, ":roll", 0, 5),
      (eq, ":roll", 1),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_vaeg_mosin_bayonet"),
        (agent_unequip_item, ":agent_no", "itm_vaeg_mosin_bayonet"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_vaeg_metford_heavy"),
      (agent_set_wielded_item, ":agent_no", "itm_vaeg_metford_heavy"),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor = "common_enforce_swadia_civilians = ("
        assert anchor in src, f"Missing {anchor}"
        src = src.replace(anchor, block + anchor, 1)
        print("Inserted common_enforce_vaegir_kits definition")
    else:
        src = re.sub(
            rf"{trig_name}\s*=\s*\(\s*\r?\n.*?^\s*\]\)\s*\r?\n\s*\r?\n",
            block,
            src,
            count=1,
            flags=re.M | re.S,
        )
        print("Updated existing common_enforce_vaegir_kits definition")

    lines = src.splitlines()
    new_lines = []
    attached = 0
    for i, line in enumerate(lines):
        new_lines.append(line)
        if line.strip() == "common_enforce_swadia_lowtier_kits,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_swadia_lowtier_kits ({attached} new templates)")


def patch_k2_nerfed_stats():
    """Post-apply stat nerf on K2 shooters (-25%) and cavalry (-50%, esp. defense/skills/level)."""
    mt_path = os.path.join(MS_DIR, "module_troops.py")
    with open(mt_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Preserve exact line endings and update attribute/skill segments on each K2 troop line
    targets = {
        "vaegir_skirmisher": (
            r"str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+\s*\|\s*level\(\d+\)",
            "str_9 | agi_5 | int_4 | cha_4|level(14)",
            r"knows_[a-z0-9_|]+",
            "knows_power_draw_1|knows_power_throw_1",
        ),
        "vaegir_archer": (
            r"str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+\s*\|\s*level\(\d+\)",
            "str_10 | agi_5 | int_4 | cha_4|level(19)",
            r"knows_[a-z0-9_|]+",
            "knows_ironflesh_1|knows_power_draw_2|knows_athletics_1|knows_power_throw_1",
        ),
        "vaegir_marksman": (
            r"str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+\s*\|\s*level\(\d+\)",
            "str_12 | agi_5 | int_4 | cha_4|level(24)",
            r"knows_[a-z0-9_|]+",
            "knows_ironflesh_1|knows_power_draw_3|knows_athletics_2|knows_power_throw_1",
        ),
        "vaegir_horseman": (
            r"str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+\s*\|\s*level\(\d+\)",
            "str_8|agi_5|int_4|cha_4|level(18)",
            r"knows_[a-z0-9_|]+",
            "knows_riding_3|knows_ironflesh_1|knows_power_strike_1",
        ),
        "vaegir_knight": (
            r"str_\d+\s*\|\s*agi_\d+\s*\|\s*int_\d+\s*\|\s*cha_\d+\s*\|\s*level\(\d+\)",
            "str_12|agi_5|int_4|cha_4|level(23)",
            r"knows_[a-z0-9_|]+",
            "knows_riding_4|knows_ironflesh_2|knows_power_strike_2",
        ),
    }

    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    updated = 0
    for idx, line in enumerate(lines):
        stripped = line.lstrip()
        for tid, (attr_pat, attr_rep, sk_pat, sk_rep) in targets.items():
            if stripped.startswith(f'["{tid}",'):
                t_idx = idx if "level(" in line else idx + 1
                new_line, n1 = re.subn(attr_pat, attr_rep, lines[t_idx], count=1)
                new_line, n2 = re.subn(sk_pat, sk_rep, new_line, count=1)
                assert n1 == 1 and n2 == 1, f"Failed to patch stats/skills on {tid}: {lines[t_idx]}"
                lines[t_idx] = new_line
                updated += 1
                break

    assert updated == len(targets), f"Expected {len(targets)} K2 stat patches, got {updated}"
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(lines) + nl)
    print(f"Patched K2 nerfed stats/skills on {updated} troops in module_troops.py")


if __name__ == "__main__":
    if "--apply-stats" in sys.argv:
        patch_k2_nerfed_stats()
    else:
        build_spec()
        patch_cns_troops_csv()
        patch_mission_templates()
