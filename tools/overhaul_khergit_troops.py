#!/usr/bin/env python3
"""
Phase 1 (K3 Fac_Kingdom_3): Overhaul Khergit regular troop tree + guards/deserters
for SnS_Gothic_Lab.

Theme: Weird West Frontier x Gold-Mine Blasting x Ancient Tomb Claims (100% Dismounted).
Strict Rules Enforced:
  1. ZERO mounted troops / ZERO horses on K3 combat roster (all skills shifted to Athletics + Firearms).
  2. ZERO overlap with fac_kingdom_1 (Swadia) or fac_kingdom_2 (Vaegir).
  3. ZERO gothic_hv_hunter_hat*/witchhunt*/huntercoat* (reserved for K5 Salem Inquisition).
  4. ZERO welder masks, xm17 hoods, or upgrade_goggles.
  5. Strict ti_on_agent_spawn loadout splitting on T3, T5-R, T5-M so no agent carries
     musket + pistol + thrown dynamite simultaneously.
"""

import json
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
SPEC_PATH = os.path.join(LAB_DIR, "tools", "khergit_overhaul_spec.json")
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
        "khergit_tribesman": {
            "name": "Redrock Prospector",
            "plural": "Redrock Prospectors",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 4,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "shield", "gloves"],
            "wp_expr": "wp_one_handed(60) | wp_two_handed(60) | wp_polearm(60) | wp_firearm(60) | wp_throwing(70)",
            "items": [
                "itm_kherg_t1_shirt_a",
                "itm_kherg_t1_shirt_d",
                "itm_kherg_t1_shirt_c",
                "itm_kherg_t1_straw_hat",
                "itm_kherg_t1_brown_hat",
                "itm_kherg_t1_small_sombrero",
                "itm_kherg_prospector_boots",
                "itm_kherg_boot_pistol",
                "itm_kherg_cartridges_ammo",
                "itm_pickaxe",
                "itm_inns_bw_shovel_short",
                "itm_inns_bw_flashlight",
            ],
        },
        "khergit_skirmisher": {
            "name": "Badlands Outrider",
            "plural": "Badlands Outriders",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 9,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "shield", "gloves"],
            "wp_expr": "wp_one_handed(75) | wp_two_handed(75) | wp_polearm(70) | wp_firearm(90) | wp_throwing(80)",
            "items": [
                "itm_kherg_t2_shirt_b",
                "itm_kherg_t2_poncho_b",
                "itm_kherg_t2_apache_vest",
                "itm_kherg_t2_shirt_e",
                "itm_kherg_t2_straw_bandana",
                "itm_kherg_t2_brown_bandana",
                "itm_kherg_t2_banded_hat",
                "itm_kherg_prospector_boots",
                "itm_kherg_cowboy_boots",
                "itm_kherg_winchester_shorty",
                "itm_kherg_cartridges_ammo",
                "itm_wf_bowie",
                "itm_wf_iron_tomahawk",
            ],
        },
        "khergit_horseman": {
            "name": "Tomb-Claim Rifleman",
            "plural": "Tomb-Claim Riflemen",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(85) | wp_two_handed(85) | wp_polearm(80) | wp_firearm(120) | wp_throwing(95)",
            # A-group default (70%): Carbines only; B-group (30%) swapped at spawn to ONLY Dynamite + Shovel (forces AI throw!)
            "items": [
                "itm_kherg_t3_open_coat_br",
                "itm_kherg_t3_open_coat_blk",
                "itm_kherg_t3_closed_coat_br",
                "itm_kherg_t3_mechanic_br",
                "itm_kherg_tomb_slouch_hat",
                "itm_kherg_tomb_sq_sombrero",
                "itm_kherg_tomb_sombrero",
                "itm_inns_bw_brassknuckles",
                "itm_kherg_cowboy_boots",
                "itm_kherg_winchester_carbine",
                "itm_kherg_spencer_carbine",
                "itm_kherg_cartridges_ammo",
                "itm_military_pick",
                "itm_wf_machete",
            ],
        },
        "khergit_horse_archer": {
            "name": "Comanche Plains Archer",
            "plural": "Comanche Plains Archers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 19,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "shield", "gloves"],
            "wp_expr": "wp_one_handed(115) | wp_two_handed(95) | wp_polearm(105) | wp_archery(150) | wp_throwing(120)",
            "items": [
                "itm_kherg_ind_warpaint_body",
                "itm_kherg_ind_apache_shirt_a",
                "itm_kherg_ind_apache_shirt_b",
                "itm_kherg_ind_feather_hat",
                "itm_kherg_ind_redband",
                "itm_kherg_ind_bandana_brown",
                "itm_kherg_prospector_boots",
                "itm_kherg_ind_moccasins",
                "itm_kherg_plains_bow",
                "itm_kherg_flint_arrows",
                "itm_wf_iron_tomahawk",
                "itm_wf_ball_warclub",
            ],
        },
        "khergit_veteran_horse_archer": {
            "name": "Ghost-Dance Warbringer",
            "plural": "Ghost-Dance Warbringers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "gloves"],
            "wp_expr": "wp_one_handed(140) | wp_two_handed(115) | wp_polearm(130) | wp_archery(185) | wp_throwing(145)",
            # A-group default (60%): Ghost-Dance Comanche Bow + Venom Arrows + Gunstock Club
            # B-group (40%) swapped at spawn: Shield + 7x Iron Throwing Tomahawks + War Tomahawk + Buffalo Lance (NO bow!)
            "items": [
                "itm_kherg_ind_boneplate_brown",
                "itm_kherg_ind_boneplate_buckskin",
                "itm_kherg_ind_chief_outfit",
                "itm_kherg_ind_chieftain_hat",
                "itm_kherg_ind_bandana_red",
                "itm_kherg_ind_redband",
                "itm_kherg_ind_moccasins",
                "itm_kherg_comanche_bow",
                "itm_kherg_poison_arrows",
                "itm_kherg_gunstock_club",
                "itm_kherg_war_tomahawk",
            ],
        },
        "khergit_lancer": {
            "name": "Tombstone Ironclad Marshal",
            "plural": "Tombstone Ironclad Marshals",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(120) | wp_two_handed(115) | wp_polearm(110) | wp_firearm(125) | wp_throwing(105)",
            # A-group default (80%): Shotguns only; B-group (20%) Heavy Blasting Bundle (1 bundle, 35% dmg!)
            "items": [
                "itm_kherg_marshal_black_coat",
                "itm_kherg_marshal_armored_coat",
                "itm_kherg_marshal_iron_poncho",
                "itm_kherg_marshal_duster_blk",
                "itm_kherg_marshal_black_hat",
                "itm_kherg_marshal_iron_bandana",
                "itm_kherg_marshal_cowboy_mask",
                "itm_gothic_hv_vampire_gauntlets5",
                "itm_gothic_hv_hunter_boots",
                "itm_kherg_outlaw_boots",
                "itm_kherg_m1897_shotgun",
                "itm_kherg_shotgun8",
                "itm_kherg_cartridges_ammo",
                "itm_fighting_pick",
                "itm_wf_machete3",
            ],
        },
        "khergit_deserter": {
            "name": "Weird-West Deserter",
            "plural": "Weird-West Deserters",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 14,
            "guarantee": ["boots", "armor", "helmet", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(85) | wp_two_handed(85) | wp_firearm(115)",
            "items": [
                "itm_kherg_t2_shirt_b",
                "itm_kherg_t3_open_coat_br",
                "itm_kherg_tomb_slouch_hat",
                "itm_kherg_t2_brown_bandana",
                "itm_kherg_cowboy_boots",
                "itm_kherg_winchester_shorty",
                "itm_kherg_colt_dragoon",
                "itm_kherg_cartridges_ammo",
                "itm_wf_bowie",
                "itm_wf_machete",
            ],
        },
        "khergit_prison_guard": {
            "name": "Marshal Jailer",
            "plural": "Marshal Jailers",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 24,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(120) | wp_two_handed(115) | wp_firearm(125)",
            "items": [
                "itm_kherg_marshal_black_coat",
                "itm_kherg_marshal_armored_coat",
                "itm_kherg_outlaw_sheriff_coat",
                "itm_kherg_marshal_black_hat",
                "itm_kherg_marshal_cowboy_mask",
                "itm_gothic_hv_vampire_gauntlets5",
                "itm_kherg_outlaw_boots",
                "itm_kherg_m1897_shotgun",
                "itm_kherg_cartridges_ammo",
                "itm_fighting_pick",
            ],
        },
        "khergit_castle_guard": {
            "name": "Tombstone Bastion Marshal",
            "plural": "Tombstone Bastion Marshals",
            "mode": "replace_all",
            "mounted": False,
            "min_level": 25,
            "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
            "clear_guarantee": ["horse", "shield"],
            "wp_expr": "wp_one_handed(125) | wp_two_handed(120) | wp_firearm(145)",
            # Default: Twin Revolvers + Nickel Winchester split in common_enforce_khergit_kits
            "items": [
                "itm_kherg_marshal_black_coat",
                "itm_kherg_marshal_armored_coat",
                "itm_kherg_marshal_iron_poncho",
                "itm_kherg_marshal_black_hat",
                "itm_kherg_marshal_iron_bandana",
                "itm_gothic_hv_vampire_gauntlets5",
                "itm_gothic_hv_hunter_boots",
                "itm_kherg_golden_dual_revolvers",
                "itm_kherg_lemat_revolver",
                "itm_kherg_cartridges_ammo",
                "itm_wf_cavalry_sabre_b",
            ],
        },
    }

    # Strict validation against K1 and K2 + banned K5 puritan items + welder/xm17/goggle
    k1_used = collect_used_items(os.path.join(LAB_DIR, "tools", "swadia_overhaul_spec.json")) | collect_used_items(
        os.path.join(LAB_DIR, "tools", "swadia_npc_overhaul_spec.json")
    )
    k2_used = collect_used_items(os.path.join(LAB_DIR, "tools", "vaegir_overhaul_spec.json")) | collect_used_items(
        os.path.join(LAB_DIR, "tools", "vaegir_npc_overhaul_spec.json")
    )

    k3_used = set()
    for t in troops.values():
        k3_used.update(t["items"])
    k3_used.update([
        "itm_kherg_dynamite",
        "itm_inns_bw_shovel",
        "itm_wf_native_shield_a",
        "itm_wf_iron_throwing_tomahawks",
        "itm_wf_spear_a",
        "itm_kherg_winchester_nickel",
        "itm_kherg_shotgun8",
        "itm_wf_machete3",
        "itm_kherg_dynamite_big",
    ])

    overlap_k1 = sorted(k1_used & k3_used)
    overlap_k2 = sorted(k2_used & k3_used)
    assert not overlap_k1, f"K1 vs K3 overlap detected: {overlap_k1}"
    assert not overlap_k2, f"K2 vs K3 overlap detected: {overlap_k2}"

    banned = [
        x for x in k3_used
        if any(b in x for b in [
            "gothic_hv_hunter_hat", "gothic_hv_witchhunt", "gothic_hv_huntercoat",
            "welder_mask", "xm17", "upgrade_goggle", "sloppy_trench_coat",
            "skeleton", "skull", "horse", "steed", "charger",
        ])
    ]
    assert not banned, f"Banned item found in K3 roster: {banned}"

    with open(SPEC_PATH, "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": troops}, f, indent=2, ensure_ascii=False)
    print(f"Wrote K3 troop spec ({len(troops)} troops, 0 K1/K2 overlap, 0 banned items) -> {SPEC_PATH}")


def patch_cns_troops_csv():
    cns_map = {
        "trp_khergit_tribesman": "红石矿坑淘金客",
        "trp_khergit_tribesman_pl": "红石矿坑淘金客",
        "trp_khergit_skirmisher": "罗德曼荒原斥候",
        "trp_khergit_skirmisher_pl": "罗德曼荒原斥候",
        "trp_khergit_horseman": "古墓禁区护矿枪手",
        "trp_khergit_horseman_pl": "古墓禁区护矿枪手",
        "trp_khergit_lancer": "死地铁甲赏金警长",
        "trp_khergit_lancer_pl": "死地铁甲赏金警长",
        "trp_khergit_horse_archer": "科曼奇荒原弓手",
        "trp_khergit_horse_archer_pl": "科曼奇荒原弓手",
        "trp_khergit_veteran_horse_archer": "幽灵舞印第安战鬼",
        "trp_khergit_veteran_horse_archer_pl": "幽灵舞印第安战鬼",
        "trp_khergit_deserter": "荒原逃兵",
        "trp_khergit_deserter_pl": "荒原逃兵",
        "trp_khergit_castle_guard": "死地黄金双枪堡垒警长",
        "trp_khergit_castle_guard_pl": "死地黄金双枪堡垒警长",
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

    trig_name = "common_enforce_khergit_kits"
    block = f"""{trig_name} = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # T3 Tomb-Claim Rifleman: 70% Carbine riflemen (default), 30% Dedicated Dynamite Sapper (NO gun -> AI always throws dynamite!)
      (eq, ":troop_no", "trp_khergit_horseman"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 3),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_winchester_carbine"),
        (agent_unequip_item, ":agent_no", "itm_kherg_winchester_carbine"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_spencer_carbine"),
        (agent_unequip_item, ":agent_no", "itm_kherg_spencer_carbine"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_cartridges_ammo"),
        (agent_unequip_item, ":agent_no", "itm_kherg_cartridges_ammo"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_military_pick"),
        (agent_unequip_item, ":agent_no", "itm_military_pick"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_wf_machete"),
        (agent_unequip_item, ":agent_no", "itm_wf_machete"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_kherg_dynamite"),
      (agent_equip_item, ":agent_no", "itm_inns_bw_shovel"),
      (agent_set_wielded_item, ":agent_no", "itm_kherg_dynamite"),
    (else_try),
      # T5-N Ghost-Dance Warbringer: 60% Comanche Bow + Venom Arrows (default), 40% Shield + 7x Iron Throwing Tomahawks + Buffalo Lance
      (eq, ":troop_no", "trp_khergit_veteran_horse_archer"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 4),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_comanche_bow"),
        (agent_unequip_item, ":agent_no", "itm_kherg_comanche_bow"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_poison_arrows"),
        (agent_unequip_item, ":agent_no", "itm_kherg_poison_arrows"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_gunstock_club"),
        (agent_unequip_item, ":agent_no", "itm_kherg_gunstock_club"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_wf_native_shield_a"),
      (agent_equip_item, ":agent_no", "itm_wf_iron_throwing_tomahawks"),
      (agent_equip_item, ":agent_no", "itm_wf_spear_a"),
      (agent_set_wielded_item, ":agent_no", "itm_wf_iron_throwing_tomahawks"),
    (else_try),
      # K3 Bastion Marshal Guard: 50% Twin Revolvers (default), 50% Nickel Winchester + 8-Gauge
      (eq, ":troop_no", "trp_khergit_castle_guard"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 5),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_golden_dual_revolvers"),
        (agent_unequip_item, ":agent_no", "itm_kherg_golden_dual_revolvers"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_lemat_revolver"),
        (agent_unequip_item, ":agent_no", "itm_kherg_lemat_revolver"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_kherg_winchester_nickel"),
      (agent_set_wielded_item, ":agent_no", "itm_kherg_winchester_nickel"),
    (else_try),
      # T5-M Tombstone Ironclad Marshal: 80% Shotguns (default), 20% Heavy Blasting Bundle (1 bundle, 35% dmg)
      (eq, ":troop_no", "trp_khergit_lancer"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 2),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_m1897_shotgun"),
        (agent_unequip_item, ":agent_no", "itm_kherg_m1897_shotgun"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_shotgun8"),
        (agent_unequip_item, ":agent_no", "itm_kherg_shotgun8"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_cartridges_ammo"),
        (agent_unequip_item, ":agent_no", "itm_kherg_cartridges_ammo"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_kherg_dynamite_big"),
      (agent_set_wielded_item, ":agent_no", "itm_kherg_dynamite_big"),
    (try_end),
  ])

""".replace("\n", nl)

    if trig_name not in src:
        anchor = "common_enforce_vaegir_civilians = ("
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
        if line.strip() == "common_enforce_vaegir_kits,":
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt != f"{trig_name},":
                indent = line[: len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}{trig_name},")
                attached += 1
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(new_lines) + nl)
    print(f"Attached {trig_name} alongside common_enforce_vaegir_kits ({attached} new templates)")


def patch_k3_stats():
    """Apply K3 Weird-West high-Athletics / high-Firearms dismounted attributes & skills."""
    mt_path = os.path.join(MS_DIR, "module_troops.py")
    text = open(mt_path, "r", encoding="utf-8").read()
    nl = "\r\n" if "\r\n" in text else "\n"

    targets = {
        "khergit_tribesman": (
            "str_8|agi_8|int_4|cha_4|level(4)",
            "knows_common|knows_athletics_3|knows_power_throw_1",
        ),
        "khergit_skirmisher": (
            "str_9|agi_10|int_4|cha_4|level(9)",
            "knows_common|knows_athletics_4|knows_ironflesh_1|knows_power_throw_1",
        ),
        "khergit_horseman": (
            "str_11|agi_12|int_4|cha_4|level(14)",
            "knows_common|knows_athletics_4|knows_ironflesh_2|knows_power_strike_1|knows_power_throw_2",
        ),
        "khergit_horse_archer": (
            "str_13|agi_17|int_4|cha_4|level(19)",
            "knows_common|knows_athletics_6|knows_ironflesh_2|knows_power_strike_3|knows_power_draw_5|knows_power_throw_4",
        ),
        "khergit_veteran_horse_archer": (
            "str_15|agi_21|int_4|cha_4|level(24)",
            "knows_common|knows_athletics_7|knows_ironflesh_3|knows_power_strike_4|knows_power_draw_7|knows_power_throw_5|knows_shield_3",
        ),
        "khergit_lancer": (
            "str_15|agi_12|int_4|cha_4|level(24)",
            "knows_common|knows_athletics_4|knows_ironflesh_3|knows_power_strike_2|knows_power_throw_3",
        ),
        "khergit_deserter": (
            "str_10|agi_12|int_4|cha_4|level(14)",
            "knows_common|knows_athletics_4|knows_ironflesh_1|knows_power_strike_1",
        ),
        "khergit_prison_guard": (
            "str_15|agi_12|int_4|cha_4|level(24)",
            "knows_common|knows_athletics_4|knows_ironflesh_3|knows_power_strike_2",
        ),
        "khergit_castle_guard": (
            "str_16|agi_12|int_4|cha_4|level(25)",
            "knows_common|knows_athletics_4|knows_ironflesh_3|knows_power_strike_3",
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

    assert updated == len(targets), f"Expected {len(targets)} K3 stat patches, got {updated}"
    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(nl.join(lines) + nl)
    print(f"Patched K3 dismounted stats/skills on {updated} troops in module_troops.py")


if __name__ == "__main__":
    if "--apply-stats" in sys.argv:
        patch_k3_stats()
    else:
        build_spec()
        patch_cns_troops_csv()
        patch_mission_templates()
