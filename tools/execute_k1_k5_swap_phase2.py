#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase 2 Full K1 (Swadia) <-> K5 (Rhodoks) Overhaul Script for SnS_remake.

Executes atomically & idempotently (guarded by sentinel marker):
  1. Full K1 <-> K5 Troop Tree Swap in module_system/module_troops.py:
       - K1 (Swadia) = Collegium (Infantry + Nerfed Ranged + NEW T4 Apprentice Dragoon & T5 Punk Mechanist Cavalry!)
       - K5 (Rhodoks) = Theocratic Inquisition (Pure Infantry + Crossbow/Firearm, ZERO Cavalry, stats untouched!)
  2. Full K1 <-> K5 Character & NPC Wardrobe Swap:
       - Kings: Harlaus (K1 Collegium King w/ Crowned Burgonet + Brunton Traveller + Steam Polehammer + Tear-Gas!)
                Graveth (K5 Inquisition High Sovereign on foot, no horse!)
       - Pretenders: Isolla (female Collegium noble w/ gas horse) <-> Kastor (male Inquisition noble on foot)
       - 20 K1 Lords <-> 20 K5 Lords (K1 mounted on Brunton / Gasmask / Plated Chargers; K5 all on foot!)
       - 20 K1 Ladies <-> 20 K5 Ladies (K1 Victorian court dresses; K5 convent/monastic habits)
       - Startup Merchants (`swadian_merchant` <-> `rhodok_merchant`)
       - ALL 9 Town NPC roles across K1 towns (4,6,7,16) <-> K5 towns (3,5,15)
       - ALL Castle Seneschals across K1 castles <-> K5 castles
       - ALL 22 K1 Village Elders <-> 20 K5 Village Elders
  3. Mission Templates & Custom Battle Sync:
       - Swaps `common_enforce_swadia_lowtier_kits` <-> `common_enforce_rhodok_kits` + adds K1 T5 Mechanist weapon guarantee
       - Swaps `common_enforce_swadia_civilians` (`fac_kingdom_1`) & `common_enforce_rhodok_civilians` (`fac_kingdom_5`)
       - Syncs `cf_destiny_cb_troop_is_ranged` in destiny_custom_battle_scripts.py
  4. Collegium Balance Nerf (agreed gentle package):
       - Collegium firearms: -12% accuracy, -20% reload speed (spd_rtng)
       - Collegium heavy infantry armor: -12% body/leg armor
  5. Restore 4 Swadian Town Names to Classic Calradian Names (Suno/Praven/Uxkhal/Dhirim) + Full CNS CSV Sync!
"""
import os
import re
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
MS_DIR = os.path.join(LAB_DIR, "module_system")
CNS_DIR = os.path.join(LAB_DIR, "languages", "cns")

SENTINEL = "# [PHASE2_K1_K5_SWAP_APPLIED]"

HORSE_ITEM_PAT = re.compile(
    r'\bitm_(?:[a-z0-9_]*(?:horse|steed|charger|courser|destrier|rouncey|sumpter|hunter|warhorse|traveller|walker|mancatcher)[a-z0-9_]*)\b'
)

K1_TOWNS = [4, 6, 7, 16]
K5_TOWNS = [3, 5, 15]
TOWN_ROLES = [
    "seneschal", "arena_master", "armorer", "weaponsmith",
    "tavernkeeper", "merchant", "horse_merchant", "mayor", "master_craftsman",
]
K1_CASTLES = [13, 20, 23, 24, 25, 26, 27, 31, 35]
K5_CASTLES = [1, 9, 14, 15, 16, 21, 28, 33]
K1_VILLAGES = [1, 2, 3, 4, 6, 7, 13, 15, 32, 33, 34, 38, 53, 54, 57, 60, 63, 65, 71, 72, 74, 82]
K5_VILLAGES = [9, 12, 23, 24, 26, 27, 39, 40, 46, 47, 48, 59, 64, 68, 70, 73, 78, 79, 84, 90]


def parse_troop_block(lines, tid):
    """Locate a troop entry starting with `["<tid>",` and return (start_idx, end_idx_excl, joined_text)."""
    pat = f'["{tid}",'
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith(pat):
            # Most troop blocks span 1 or 2 lines ending with `],`
            j = i
            while j < len(lines):
                if lines[j].rstrip().endswith("],") or lines[j].rstrip().endswith("]"):
                    return i, j + 1, lines[i:j + 1]
                j += 1
    raise KeyError(f"Troop {tid!r} not found in module_troops.py")


def extract_inv_list(block_lines):
    """Extract the first `[...]` inventory item list from line 2 (or line 1) of a troop block."""
    joined = "\n".join(block_lines)
    # Find `[` after the faction token `fac_...,\n` or `fac_...,`
    m = re.search(r'(fac_[a-z0-9_]+\s*,\s*\n?\s*)\[([^\]]*)\]', joined)
    if not m:
        raise ValueError(f"Could not locate inventory list in troop block:\n{joined[:200]}")
    items = [x.strip() for x in m.group(2).split(",") if x.strip()]
    return items, m.start(2), m.end(2)


def replace_inv_list(block_lines, new_items):
    joined = "\n".join(block_lines)
    _, s, e = extract_inv_list(block_lines)
    new_joined = joined[:s] + ", ".join(new_items) + joined[e:]
    return new_joined.splitlines()


def extract_troop_fields(block_lines):
    """Parse a 2-line standard troop entry into (header_parts, inv_items, stats_tail)."""
    joined = "\n".join(block_lines)
    m = re.match(
        r'^(\s*)\["([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*(fac_[a-z0-9_]+)\s*,\s*\n(\s*)\[([^\]]*)\]\s*,(.*)$',
        joined,
        flags=re.DOTALL,
    )
    if not m:
        raise ValueError(f"Unexpected troop entry shape:\n{joined[:240]}")
    return {
        "indent1": m.group(1),
        "tid": m.group(2),
        "name": m.group(3),
        "plural": m.group(4),
        "flags": m.group(5).strip(),
        "scene": m.group(6).strip(),
        "reserved": m.group(7).strip(),
        "faction": m.group(8).strip(),
        "indent2": m.group(9),
        "inv": [x.strip() for x in m.group(10).split(",") if x.strip()],
        "tail": m.group(11),  # attrib, wp, skills, face1, face2],
    }


def split_tail_faces(tail):
    """Split `attrib, wp, skills, face1, face2],` into (stats_part, faces_part)."""
    # Faces are the last 2 comma-separated tokens before `],` (or 1 hex facecode + face2)
    m = re.search(r'(,\s*(?:swadian_face|rhodok_face|vaegir_face|nord_face|khergit_face|man_face|mercenary_face|0x[0-9a-fA-F]+).*)$', tail)
    if not m:
        raise ValueError(f"Cannot split faces from tail: {tail[:160]}")
    return tail[:m.start(1)], m.group(1)


def format_troop_block(f):
    inv_str = ", ".join(f["inv"])
    return [
        f'{f["indent1"]}["{f["tid"]}","{f["name"]}","{f["plural"]}",{f["flags"]},{f["scene"]},{f["reserved"]},{f["faction"]},',
        f'{f["indent2"]}[{inv_str}],{f["tail"]}',
    ]


def strip_mounted_flags(flag_str):
    parts = [p.strip() for p in flag_str.split("|") if p.strip()]
    parts = [p for p in parts if p not in ("tf_mounted", "tf_guarantee_horse")]
    return "|".join(parts) if parts else "0"


def add_mounted_flags(flag_str):
    parts = [p.strip() for p in flag_str.split("|") if p.strip() and p.strip() != "0"]
    for add in ("tf_mounted", "tf_guarantee_horse"):
        if add not in parts:
            parts.append(add)
    return "|".join(parts)


def strip_horses_from_inv(inv):
    out = []
    for itm in inv:
        if HORSE_ITEM_PAT.search(itm):
            continue
        out.append(itm)
    return out


def apply_troops_swap():
    path = os.path.join(MS_DIR, "module_troops.py")
    raw = open(path, "r", encoding="utf-8").read()
    if SENTINEL in raw:
        print("[SKIP] module_troops.py already has Phase 2 K1<->K5 swap applied.")
        return

    lines = raw.splitlines()

    def get_f(tid):
        s, e, blk = parse_troop_block(lines, tid)
        return s, e, extract_troop_fields(blk)

    # Snapshot all old swadian_* & rhodok_* troops BEFORE modifying
    swad_ids = [
        "swadian_recruit", "swadian_militia", "swadian_footman", "swadian_infantry", "swadian_sergeant",
        "swadian_skirmisher", "swadian_crossbowman", "swadian_sharpshooter",
        "swadian_man_at_arms", "swadian_knight",
        "swadian_messenger", "swadian_deserter", "swadian_prison_guard", "swadian_castle_guard",
    ]
    rhod_ids = [
        "rhodok_tribesman", "rhodok_spearman", "rhodok_trained_spearman", "rhodok_veteran_spearman", "rhodok_sergeant",
        "rhodok_crossbowman", "rhodok_trained_crossbowman", "rhodok_veteran_crossbowman", "rhodok_sharpshooter",
        "rhodok_messenger", "rhodok_deserter", "rhodok_prison_guard", "rhodok_castle_guard",
    ]
    old = {}
    for tid in swad_ids + rhod_ids:
        _, _, f = get_f(tid)
        old[tid] = f

    replacements = {}  # tid -> new_block_lines

    def copy_template(dst_tid, src_tid, override_name=None, override_plural=None, extra_inv=None, strip_mount=False, add_mount=False):
        dst_orig = old[dst_tid]
        src = old[src_tid]
        src_stats, _ = split_tail_faces(src["tail"])
        _, dst_faces = split_tail_faces(dst_orig["tail"])
        flags = src["flags"]
        inv = list(src["inv"])
        if strip_mount:
            flags = strip_mounted_flags(flags)
            inv = strip_horses_from_inv(inv)
        if add_mount:
            flags = add_mounted_flags(flags)
        if extra_inv:
            for x in extra_inv:
                if x not in inv:
                    inv.append(x)
        new_f = dict(dst_orig)
        new_f["name"] = override_name or src["name"]
        new_f["plural"] = override_plural or src["plural"]
        new_f["flags"] = flags
        new_f["inv"] = inv
        new_f["tail"] = src_stats + dst_faces
        replacements[dst_tid] = format_troop_block(new_f)

    # --- 1A. NEW K1 (Swadia = Collegium, Inf + Ranged + NEW T4/T5 Cavalry!) ---
    copy_template("swadian_recruit",      "rhodok_tribesman")
    copy_template("swadian_militia",      "rhodok_spearman")
    copy_template("swadian_footman",      "rhodok_trained_spearman")
    copy_template("swadian_infantry",     "rhodok_veteran_spearman")
    copy_template("swadian_sergeant",     "rhodok_sergeant")
    copy_template("swadian_skirmisher",   "rhodok_trained_crossbowman")
    copy_template("swadian_crossbowman",  "rhodok_veteran_crossbowman")
    copy_template("swadian_sharpshooter", "rhodok_sharpshooter")
    copy_template("swadian_messenger",    "rhodok_messenger",
                  override_name="Collegium Dispatch Courier",
                  override_plural="Collegium Dispatch Couriers",
                  extra_inv=["itm_swad_gas_horse_3"], add_mount=True)
    copy_template("swadian_deserter",     "rhodok_deserter")
    copy_template("swadian_prison_guard", "rhodok_prison_guard")
    copy_template("swadian_castle_guard", "rhodok_castle_guard")

    # NEW K1 T4 Cavalry: Collegium Apprentice Scout Dragoon (K2 vaegir_horseman parity!)
    f_t4 = dict(old["swadian_man_at_arms"])
    _, t4_faces = split_tail_faces(f_t4["tail"])
    f_t4["name"] = "Collegium Apprentice Scout Dragoon"
    f_t4["plural"] = "Collegium Apprentice Scout Dragoons"
    f_t4["flags"] = "tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_ranged"
    f_t4["inv"] = [
        "itm_k1_col_rebel_coat_sapper",
        "itm_k1_col_accessory_5", "itm_k1_col_accessory_7", "itm_k1_col_sayazn_tophat_mask",
        "itm_bw_sp_republican_gloves_2",
        "itm_k1_col_leather_boots",
        "itm_swad_gas_horse_3", "itm_swad_gas_horse_4", "itm_swad_gas_horse_5",
        "itm_swad_electro_blade", "itm_k5_arkham_cane_sword_sheathed",
        "itm_swad_pistol_plasma", "itm_swad_plasma_ammo",
    ]
    f_t4["tail"] = (
        "str_10|agi_7|int_4|cha_4|level(18),"
        "wp_one_handed(95) | wp_two_handed(85) | wp_polearm(95) | wp_firearm(85),"
        "knows_common|knows_riding_4|knows_ironflesh_1|knows_power_strike_2"
        + t4_faces
    )
    replacements["swadian_man_at_arms"] = format_troop_block(f_t4)

    # NEW K1 T5 Cavalry: Collegium Punk Mechanist Rider (K2 vaegir_knight parity!)
    f_t5 = dict(old["swadian_knight"])
    _, t5_faces = split_tail_faces(f_t5["tail"])
    f_t5["name"] = "Collegium Punk Mechanist Rider"
    f_t5["plural"] = "Collegium Punk Mechanist Riders"
    f_t5["flags"] = "tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged"
    f_t5["inv"] = [
        "itm_k1_col_geienhoff_alchemist", "itm_k1_col_micolash",
        "itm_k1_col_sayazn_tophat_mask", "itm_k1_col_accessory_5", "itm_k1_col_accessory_7",
        "itm_bw_sp_hazard_gloves",
        "itm_k1_col_leather_boots",
        "itm_k1_col_brunton_traveller",
        "itm_k1_col_steam_polehammer",
        "itm_k1_col_tear_gas_bomb",
        "itm_swad_pistol_plasma", "itm_swad_plasma_ammo",
    ]
    f_t5["tail"] = (
        "str_14|agi_7|int_4|cha_4|level(24),"
        "wp_one_handed(120) | wp_two_handed(110) | wp_polearm(125) | wp_firearm(110) | wp_throwing(120),"
        "knows_common|knows_riding_5|knows_ironflesh_2|knows_power_strike_3|knows_power_throw_3"
        + t5_faces
    )
    replacements["swadian_knight"] = format_troop_block(f_t5)

    # --- 1B. NEW K5 (Rhodoks = Theocratic Inquisition, Pure Infantry + Crossbow/Rifle, ZERO Cavalry!) ---
    copy_template("rhodok_tribesman",            "swadian_recruit")
    copy_template("rhodok_spearman",             "swadian_militia")
    copy_template("rhodok_trained_spearman",     "swadian_footman")
    copy_template("rhodok_veteran_spearman",     "swadian_infantry")
    copy_template("rhodok_sergeant",             "swadian_sergeant")
    copy_template("rhodok_trained_crossbowman",  "swadian_skirmisher")
    copy_template("rhodok_veteran_crossbowman",  "swadian_crossbowman")
    copy_template("rhodok_sharpshooter",         "swadian_sharpshooter")
    copy_template("rhodok_messenger",            "swadian_messenger", strip_mount=True)
    copy_template("rhodok_deserter",             "swadian_deserter")
    copy_template("rhodok_prison_guard",         "swadian_prison_guard")
    copy_template("rhodok_castle_guard",         "swadian_castle_guard")

    # T2 Ranged entry Inquisition Crossbowman (`rhodok_crossbowman` -> upgrades to `rhodok_trained_crossbowman`)
    f_r2 = dict(old["rhodok_crossbowman"])
    _, r2_faces = split_tail_faces(f_r2["tail"])
    f_r2["name"] = "Inquisition Salt-Bolt Skirmisher"
    f_r2["plural"] = "Inquisition Salt-Bolt Skirmishers"
    f_r2["flags"] = "tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_shield"
    f_r2["inv"] = [
        "itm_bw_sp_throd_robe_theocracy", "itm_k5_inq_ascetic_black_garb",
        "itm_k5_inq_puritan_masked_hat_a", "itm_gothic_hv_witchhunt",
        "itm_gothic_hv_witchhuntboots",
        "itm_k5_inq_chapel_board_shield", "itm_k5_inq_blackwood_pavise",
        "itm_k5_inq_death_warden_xbow", "itm_k5_inq_heavy_salt_bolts",
        "itm_gothic_hv_witch_rapier",
    ]
    f_r2["tail"] = (
        "str_9|agi_5|int_4|cha_4|level(10),"
        "wp_one_handed(85) | wp_two_handed(70) | wp_polearm(70) | wp_crossbow(110),"
        "knows_common|knows_ironflesh_1|knows_athletics_1"
        + r2_faces
    )
    replacements["rhodok_crossbowman"] = format_troop_block(f_r2)

    # --- 2. KINGS, PRETENDERS, LORDS, LADIES, MERCHANTS, TOWN NPCs, CASTLE SENESCHALS, VILLAGE ELDERS ---
    def swap_pair_invs(tid_a, tid_b, mount_a=None, mount_b=None, extra_a=None, extra_b=None, strip_b_mount=False, strip_a_mount=False):
        _, _, fa = get_f(tid_a)
        _, _, fb = get_f(tid_b)
        inv_a_new = list(fb["inv"])
        inv_b_new = list(fa["inv"])
        fl_a = fa["flags"]
        fl_b = fb["flags"]
        if strip_a_mount:
            fl_a = strip_mounted_flags(fl_a)
            inv_a_new = strip_horses_from_inv(inv_a_new)
        if strip_b_mount:
            fl_b = strip_mounted_flags(fl_b)
            inv_b_new = strip_horses_from_inv(inv_b_new)
        if mount_a:
            fl_a = add_mounted_flags(fl_a)
            inv_a_new = strip_horses_from_inv(inv_a_new) + [mount_a]
        if mount_b:
            fl_b = add_mounted_flags(fl_b)
            inv_b_new = strip_horses_from_inv(inv_b_new) + [mount_b]
        if extra_a:
            for x in extra_a:
                if x not in inv_a_new:
                    inv_a_new.append(x)
        if extra_b:
            for x in extra_b:
                if x not in inv_b_new:
                    inv_b_new.append(x)
        fa["flags"], fa["inv"] = fl_a, inv_a_new
        fb["flags"], fb["inv"] = fl_b, inv_b_new
        replacements[tid_a] = format_troop_block(fa)
        replacements[tid_b] = format_troop_block(fb)

    # Kings: Harlaus (K1 Collegium King w/ Crowned Helmet + Brunton Traveller + Steam Polehammer + Tear-Gas!)
    #        Graveth (K5 Inquisition High Sovereign, unmounted!)
    _, _, f_k1 = get_f("kingdom_1_lord")
    _, _, f_k5 = get_f("kingdom_5_lord")
    old_k1_inv = list(f_k1["inv"])
    old_k5_inv = list(f_k5["inv"])

    # New K1 King Harlaus: Emperor Collegium gear + NEW Royal Clockwork Crowned Burgonet + Brunton Traveller + Steam Polehammer!
    new_k1_king_inv = [
        "itm_bw_sp_entenaii_armour_emperor", "itm_bw_sp_entenaii_uniform_noble",
        "itm_k1_col_king_crown_helm", "itm_ve_baf_hat1",
        "itm_k1_col_leather_boots", "itm_gothic_hv_vampire_shoes",
        "itm_bw_sp_entenaii_gauntlets",
        "itm_k1_col_brunton_traveller",
        "itm_k1_col_steam_polehammer",
        "itm_k1_col_tear_gas_bomb",
        "itm_swad_pistol_plasma_heavy", "itm_swad_plasma_ammo",
        "itm_swad_electro_blade",
    ]
    f_k1["flags"] = add_mounted_flags(f_k1["flags"])
    f_k1["inv"] = new_k1_king_inv
    replacements["kingdom_1_lord"] = format_troop_block(f_k1)

    # New K5 King Graveth: Inquisition Sovereign gear on foot (no horse!)
    f_k5["flags"] = strip_mounted_flags(f_k5["flags"])
    f_k5["inv"] = strip_horses_from_inv(old_k1_inv)
    replacements["kingdom_5_lord"] = format_troop_block(f_k5)

    # Pretenders: Isolla (K1 female Collegium noble w/ gas horse) <-> Kastor (K5 male Inquisition noble on foot)
    swap_pair_invs("kingdom_1_pretender", "kingdom_5_pretender",
                   mount_a="itm_swad_gas_horse_5",
                   extra_a=["itm_k1_col_leather_boots", "itm_swad_pistol_plasma_heavy", "itm_swad_plasma_ammo"],
                   strip_b_mount=True)

    # 20 K1 Lords <-> 20 K5 Lords (K1 mounted on Brunton / Plated / Gasmask steeds; K5 strictly on foot!)
    k1_lord_mounts = [
        "itm_k1_col_brunton_traveller", "itm_k1_col_brunton_traveller",
        "itm_k1_col_brunton_traveller", "itm_k1_col_brunton_traveller",
        "itm_k1_col_brunton_traveller",
        "itm_swad_plated_charger_gold", "itm_swad_plated_charger_panzer",
        "itm_swad_plated_charger_black", "itm_swad_plated_charger_steel",
        "itm_swad_gas_horse_5",
    ]
    for idx in range(1, 21):
        mnt = k1_lord_mounts[(idx - 1) % len(k1_lord_mounts)]
        extra_wpn = ["itm_k1_col_steam_polehammer", "itm_k1_col_tear_gas_bomb"] if idx <= 6 else ["itm_swad_electro_blade"]
        swap_pair_invs(f"knight_1_{idx}", f"knight_5_{idx}",
                       mount_a=mnt, extra_a=extra_wpn, strip_b_mount=True)

    # Discover ALL 20 K1 Ladies & ALL 20 K5 Ladies dynamically (handles native typos like kingdom_l_lady_5 / kingdom_5_5_wife!)
    k1_ladies, k5_ladies = [], []
    for ln in lines:
        m = re.match(r'\s*\["([^"]+)",\s*"([^"]+)",.*?,\s*(fac_kingdom_[15])\s*,', ln)
        if m and "tf_female" in ln and "tf_hero" in ln:
            tid, fac = m.group(1), m.group(3)
            if any(skip in tid for skip in ("pretender", "quick_battle", "coop_")):
                continue
            if fac == "fac_kingdom_1":
                k1_ladies.append(tid)
            else:
                k5_ladies.append(tid)
    assert len(k1_ladies) == 20 and len(k5_ladies) == 20, f"Unexpected lady counts: K1={len(k1_ladies)}, K5={len(k5_ladies)}"
    for la, lb in zip(k1_ladies, k5_ladies):
        swap_pair_invs(la, lb)

    # Startup Merchants (`swadian_merchant` <-> `rhodok_merchant`)
    swap_pair_invs("swadian_merchant", "rhodok_merchant")

    # Town NPCs across ALL 9 roles: K1 towns (4,6,7,16) <-> K5 towns (3,5,15)
    # Snapshot inventories first!
    for role in TOWN_ROLES:
        k1_invs = {}
        k5_invs = {}
        for t in K1_TOWNS:
            _, _, blk = parse_troop_block(lines, f"town_{t}_{role}")
            try:
                inv, _, _ = extract_inv_list(blk)
                k1_invs[t] = (blk, inv)
            except ValueError:
                pass
        for t in K5_TOWNS:
            _, _, blk = parse_troop_block(lines, f"town_{t}_{role}")
            try:
                inv, _, _ = extract_inv_list(blk)
                k5_invs[t] = (blk, inv)
            except ValueError:
                pass
        if not k1_invs or not k5_invs:
            continue
        k1_pool = [k1_invs[t][1] for t in K1_TOWNS if t in k1_invs]
        k5_pool = [k5_invs[t][1] for t in K5_TOWNS if t in k5_invs]
        for i, t in enumerate(K1_TOWNS):
            if t in k1_invs:
                replacements[f"town_{t}_{role}"] = replace_inv_list(k1_invs[t][0], k5_pool[i % len(k5_pool)])
        for i, t in enumerate(K5_TOWNS):
            if t in k5_invs:
                replacements[f"town_{t}_{role}"] = replace_inv_list(k5_invs[t][0], k1_pool[i % len(k1_pool)])

    # Castle Seneschals: K1 castles <-> K5 castles
    c1_invs, c5_invs = {}, {}
    for c in K1_CASTLES:
        try:
            _, _, blk = parse_troop_block(lines, f"castle_{c}_seneschal")
            inv, _, _ = extract_inv_list(blk)
            if inv:
                c1_invs[c] = (blk, inv)
        except (KeyError, ValueError):
            pass
    for c in K5_CASTLES:
        try:
            _, _, blk = parse_troop_block(lines, f"castle_{c}_seneschal")
            inv, _, _ = extract_inv_list(blk)
            if inv:
                c5_invs[c] = (blk, inv)
        except (KeyError, ValueError):
            pass
    if c1_invs and c5_invs:
        c1_pool = [c1_invs[c][1] for c in K1_CASTLES if c in c1_invs]
        c5_pool = [c5_invs[c][1] for c in K5_CASTLES if c in c5_invs]
        for i, c in enumerate(K1_CASTLES):
            if c in c1_invs:
                replacements[f"castle_{c}_seneschal"] = replace_inv_list(c1_invs[c][0], c5_pool[i % len(c5_pool)])
        for i, c in enumerate(K5_CASTLES):
            if c in c5_invs:
                replacements[f"castle_{c}_seneschal"] = replace_inv_list(c5_invs[c][0], c1_pool[i % len(c1_pool)])

    # Village Elders: 22 K1 villages <-> 20 K5 villages
    v1_invs, v5_invs = {}, {}
    for v in K1_VILLAGES:
        _, _, blk = parse_troop_block(lines, f"village_{v}_elder")
        inv, _, _ = extract_inv_list(blk)
        v1_invs[v] = (blk, inv)
    for v in K5_VILLAGES:
        _, _, blk = parse_troop_block(lines, f"village_{v}_elder")
        inv, _, _ = extract_inv_list(blk)
        v5_invs[v] = (blk, inv)
    v1_pool = [v1_invs[v][1] for v in K1_VILLAGES]
    v5_pool = [v5_invs[v][1] for v in K5_VILLAGES]
    for i, v in enumerate(K1_VILLAGES):
        replacements[f"village_{v}_elder"] = replace_inv_list(v1_invs[v][0], v5_pool[i % len(v5_pool)])
    for i, v in enumerate(K5_VILLAGES):
        replacements[f"village_{v}_elder"] = replace_inv_list(v5_invs[v][0], v1_pool[i % len(v1_pool)])

    # Apply all line replacements cleanly from bottom to top so indices never drift!
    spans = []
    for tid, new_blk in replacements.items():
        s, e, _ = parse_troop_block(lines, tid)
        spans.append((s, e, tid, new_blk))
    spans.sort(key=lambda x: -x[0])
    for s, e, tid, new_blk in spans:
        lines[s:e] = new_blk

    out_txt = SENTINEL + "\n" + "\n".join(lines) + "\n"
    open(path, "w", encoding="utf-8").write(out_txt)
    print(f"[OK] module_troops.py swapped cleanly ({len(spans)} troops/lords/ladies/NPCs updated!)")


def apply_mission_templates_swap():
    path = os.path.join(MS_DIR, "module_mission_templates.py")
    mt = open(path, "r", encoding="utf-8").read()
    if SENTINEL in mt:
        print("[SKIP] module_mission_templates.py already has Phase 2 K1<->K5 swap applied.")
        return

    # 1. Swap `common_enforce_swadia_lowtier_kits` (L671..740) <-> `common_enforce_rhodok_kits` (L842..938)
    #    Keep exact trigger variable names so all 19 mission template references work untouched!
    m_sw = re.search(r'(common_enforce_swadia_lowtier_kits = \(\n.*?^\s*\]\))', mt, flags=re.MULTILINE | re.DOTALL)
    m_rh = re.search(r'(common_enforce_rhodok_kits = \(\n.*?^\s*\]\))', mt, flags=re.MULTILINE | re.DOTALL)
    assert m_sw and m_rh, "Could not find common_enforce_swadia_lowtier_kits / common_enforce_rhodok_kits"

    old_sw = m_sw.group(1)
    old_rh = m_rh.group(1)

    # New `common_enforce_swadia_lowtier_kits`: enforces K1 Collegium kits + NEW K1 T5 Punk Mechanist Polehammer/Tear-Gas + universal hand-xbow bolt guard!
    # Take old_rh body and remap rhodok_* -> swadian_*
    sw_body = old_rh.replace("common_enforce_rhodok_kits =", "common_enforce_swadia_lowtier_kits =", 1)
    for src_t, dst_t in [
        ("trp_rhodok_tribesman", "trp_swadian_recruit"),
        ("trp_rhodok_spearman", "trp_swadian_militia"),
        ("trp_rhodok_veteran_spearman", "trp_swadian_infantry"),
        ("trp_rhodok_prison_guard", "trp_swadian_prison_guard"),
        ("trp_rhodok_sergeant", "trp_swadian_sergeant"),
        ("trp_rhodok_sharpshooter", "trp_swadian_sharpshooter"),
    ]:
        sw_body = sw_body.replace(src_t, dst_t)

    # Inject K1 T5 Punk Mechanist (`trp_swadian_knight`) guarantee for Steam Polehammer & Tear-Gas Canister right before closing `(try_end),`
    mech_branch = (
        '    (else_try),\n'
        '      # K1 T5 Collegium Punk Mechanist Rider: guarantee Steam-Piston Polehammer + Tear-Gas Stagger Canister\n'
        '      (eq, ":troop_no", "trp_swadian_knight"),\n'
        '      (try_begin),\n'
        '        (neg|agent_has_item_equipped, ":agent_no", "itm_k1_col_steam_polehammer"),\n'
        '        (agent_equip_item, ":agent_no", "itm_k1_col_steam_polehammer"),\n'
        '      (try_end),\n'
        '      (try_begin),\n'
        '        (neg|agent_has_item_equipped, ":agent_no", "itm_k1_col_tear_gas_bomb"),\n'
        '        (agent_equip_item, ":agent_no", "itm_k1_col_tear_gas_bomb"),\n'
        '      (try_end),\n'
        '    (try_end),\n  ])'
    )
    assert sw_body.rstrip().endswith("(try_end),\n  ])"), f"Unexpected sw_body ending:\n{sw_body[-120:]}"
    sw_body = re.sub(r'    \(try_end\),\n  \]\)\s*$', mech_branch, sw_body)

    # New `common_enforce_rhodok_kits`: enforces K5 Inquisition kits (remapped from old_sw swadian_* -> rhodok_*) + preserves universal hand-xbow bolt guard!
    rh_body = old_sw.replace("common_enforce_swadia_lowtier_kits =", "common_enforce_rhodok_kits =", 1)
    for src_t, dst_t in [
        ("trp_swadian_infantry", "trp_rhodok_veteran_spearman"),
        ("trp_swadian_sergeant", "trp_rhodok_sergeant"),
        ("trp_swadian_skirmisher", "trp_rhodok_trained_crossbowman"),
    ]:
        rh_body = rh_body.replace(src_t, dst_t)

    mt = mt.replace(old_sw, sw_body, 1)
    mt = mt.replace(old_rh, rh_body, 1)

    # 2. Swap civilian enforcer faction checks:
    #    - `common_enforce_rhodok_civilians` (Inquisition robes/plague doctors) -> `fac_kingdom_5`!
    #    - `common_enforce_swadia_civilians` (Collegium Victorian coats/dresses) -> `fac_kingdom_1`!
    m_rc = re.search(r'(common_enforce_rhodok_civilians = \(\n.*?slot_center_original_faction, )"fac_kingdom_1"', mt, flags=re.DOTALL)
    m_sc = re.search(r'(common_enforce_swadia_civilians = \(\n.*?slot_center_original_faction, )"fac_kingdom_5"', mt, flags=re.DOTALL)
    assert m_rc and m_sc, "Could not find civilian enforcer faction checks"
    mt = mt[:m_rc.start()] + m_rc.group(1) + '"fac_kingdom_5"' + mt[m_rc.end():]
    # Re-locate m_sc after edit
    m_sc = re.search(r'(common_enforce_swadia_civilians = \(\n.*?slot_center_original_faction, )"fac_kingdom_5"', mt, flags=re.DOTALL)
    mt = mt[:m_sc.start()] + m_sc.group(1) + '"fac_kingdom_1"' + mt[m_sc.end():]

    mt = SENTINEL + "\n" + mt
    open(path, "w", encoding="utf-8").write(mt)
    print("[OK] module_mission_templates.py swapped cleanly (kit enforcers + civilian enforcers + T5 Mechanist kit!)")


def apply_custom_battle_sync():
    path = os.path.join(MS_DIR, "destiny_custom_battle_scripts.py")
    txt = open(path, "r", encoding="utf-8").read()
    if SENTINEL in txt:
        print("[SKIP] destiny_custom_battle_scripts.py already synced.")
        return

    old_blk = (
        '      (this_or_next|eq, ":troop_no", "trp_swadian_sergeant"),\n'
        '      (this_or_next|eq, ":troop_no", "trp_rhodok_veteran_spearman"),\n'
        '      (this_or_next|eq, ":troop_no", "trp_rhodok_sergeant"),\n'
    )
    new_blk = (
        '      (this_or_next|eq, ":troop_no", "trp_rhodok_sergeant"),\n'
        '      (this_or_next|eq, ":troop_no", "trp_swadian_infantry"),\n'
        '      (this_or_next|eq, ":troop_no", "trp_swadian_sergeant"),\n'
    )
    assert old_blk in txt, "Could not find cf_destiny_cb_troop_is_ranged block"
    txt = SENTINEL + "\n" + txt.replace(old_blk, new_blk, 1)
    open(path, "w", encoding="utf-8").write(txt)
    print("[OK] destiny_custom_battle_scripts.py synced cleanly.")


def apply_collegium_balance_nerf():
    """Apply agreed gentle Collegium nerf: -12% accuracy, -20% reload speed (spd_rtng), -12% heavy infantry armor."""
    def patch_item_line(fn, item_id, replacements_list):
        p = os.path.join(MS_DIR, fn)
        lines = open(p, "r", encoding="utf-8").read().splitlines()
        hit = False
        for i, ln in enumerate(lines):
            if f'["{item_id}"' in ln or f"['{item_id}'" in ln:
                # Some items span 2-3 lines (step2_punk_items.py), check up to 4 lines
                for j in range(i, min(len(lines), i + 5)):
                    for old_s, new_s in replacements_list:
                        if old_s in lines[j]:
                            lines[j] = lines[j].replace(old_s, new_s, 1)
                            hit = True
                break
        if hit:
            open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
            print(f"  [BAL] {fn}: {item_id} -> {replacements_list}")

    # 1. swadia_electro_mounts_items.py (-12% accuracy, -20% spd_rtng)
    patch_item_line("swadia_electro_mounts_items.py", "swad_pistol_plasma",       [("spd_rtng(62)", "spd_rtng(50)"), ("accuracy(86)", "accuracy(76)")])
    patch_item_line("swadia_electro_mounts_items.py", "swad_pistol_plasma_heavy", [("spd_rtng(48)", "spd_rtng(39)"), ("accuracy(80)", "accuracy(70)")])
    patch_item_line("swadia_electro_mounts_items.py", "swad_rifle_plasma",        [("spd_rtng(44)", "spd_rtng(35)"), ("accuracy(88)", "accuracy(77)")])
    patch_item_line("swadia_electro_mounts_items.py", "swad_arc_metford",         [("spd_rtng(46)", "spd_rtng(37)"), ("accuracy(94)", "accuracy(83)")])
    patch_item_line("swadia_electro_mounts_items.py", "swad_plasma_shotgun",      [("spd_rtng(44)", "spd_rtng(35)"), ("accuracy(76)", "accuracy(67)")])

    # 2. step2_punk_items.py (Cobalt Tesla Rifle & Gramophone Acoustic Pistol)
    patch_item_line("step2_punk_items.py", "k5_arkham_blue_tesla_rifle",          [("spd_rtng(46)", "spd_rtng(37)"), ("accuracy(97)", "accuracy(85)")])
    patch_item_line("step2_punk_items.py", "k5_arkham_clockwork_music_box",       [("spd_rtng(68)", "spd_rtng(54)"), ("accuracy(68)", "accuracy(60)")])

    # 3. innsmouth_gear_items.py (Collegium-exclusive Winchester Lee & Entenaii Shotgun)
    patch_item_line("innsmouth_gear_items.py", "inns_be_rifle_winchester_lee",    [("spd_rtng(49)", "spd_rtng(39)"), ("leg_armor(99)", "leg_armor(87)")])
    patch_item_line("innsmouth_gear_items.py", "inns_bw_entenaii_shotgun",        [("spd_rtng(65)", "spd_rtng(52)"), ("leg_armor(50)", "leg_armor(44)")])

    # 4. bw_steampunk_gear_items.py (surgical stat-only edit on 5 Collegium-exclusive heavy armors, -12% armor)
    patch_item_line("bw_steampunk_gear_items.py", "bw_sp_dominion_armour",        [("body_armor(48)", "body_armor(42)"), ("leg_armor(48)", "leg_armor(42)")])
    patch_item_line("bw_steampunk_gear_items.py", "bw_sp_entenaii_armour",        [("body_armor(58)", "body_armor(50)"), ("leg_armor(52)", "leg_armor(46)")])
    patch_item_line("bw_steampunk_gear_items.py", "bw_sp_dominion_armour_officer",[("body_armor(56)", "body_armor(49)"), ("leg_armor(56)", "leg_armor(49)")])
    patch_item_line("bw_steampunk_gear_items.py", "bw_sp_entenaii_armour_officer",[("body_armor(65)", "body_armor(56)"), ("leg_armor(60)", "leg_armor(52)")])
    patch_item_line("bw_steampunk_gear_items.py", "bw_sp_entenaii_sun_armour",    [("body_armor(75)", "body_armor(64)"), ("leg_armor(75)", "leg_armor(64)")])


def apply_swadian_town_names_and_cns():
    # 1. module_parties.py: restore Swadia 4 towns to classic Calradian names
    mp_path = os.path.join(MS_DIR, "module_parties.py")
    mp = open(mp_path, "r", encoding="utf-8").read()
    for tid, old_nm, new_nm in [
        ("town_4",  "Lasalle", "Suno"),
        ("town_6",  "Toledo",  "Praven"),
        ("town_7",  "Itras",   "Uxkhal"),
        ("town_16", "Bamberg", "Dhirim"),
    ]:
        mp = mp.replace(f'("{tid}","{old_nm}"', f'("{tid}","{new_nm}"')
    open(mp_path, "w", encoding="utf-8").write(mp)

    # 2. module_game_menus.py: startup caravan string Toledo -> Praven
    gm_path = os.path.join(MS_DIR, "module_game_menus.py")
    gm = open(gm_path, "r", encoding="utf-8").read()
    gm = gm.replace("join a caravan to Toledo, in the Kingdom of Swadia.", "join a caravan to Praven, in the Kingdom of Swadia.")
    open(gm_path, "w", encoding="utf-8").write(gm)

    # 3. languages/cns/parties.csv
    p_csv = os.path.join(CNS_DIR, "parties.csv")
    if os.path.exists(p_csv):
        txt = open(p_csv, "r", encoding="utf-8").read()
        for key, new_val in [
            ("p_town_4",  "苏 诺　"),
            ("p_town_6",  "帕 拉 汶　"),
            ("p_town_7",  "乌 克 斯 豪 尔　"),
            ("p_town_16", "德 赫 瑞 姆　"),
        ]:
            txt = re.sub(rf'^{key}\|.*$', f'{key}|{new_val}', txt, flags=re.MULTILINE)
        open(p_csv, "w", encoding="utf-8").write(txt)

    # 4. languages/cns/game_menus.csv
    gm_csv = os.path.join(CNS_DIR, "game_menus.csv")
    if os.path.exists(gm_csv):
        txt = open(gm_csv, "r", encoding="utf-8").read()
        txt = txt.replace("斯 瓦 迪 亚 王 国 的 托 莱 多", "斯 瓦 迪 亚 王 国 的 帕 拉 汶")
        open(gm_csv, "w", encoding="utf-8").write(txt)

    # 5. languages/cns/troops.csv: sync ALL K1 (Collegium) & K5 (Inquisition) Chinese troop names!
    t_csv = os.path.join(CNS_DIR, "troops.csv")
    if os.path.exists(t_csv):
        txt = open(t_csv, "r", encoding="utf-8").read()
        cns_map = {
            # K1 Swadia = Collegium (学院派 + 新 T4/T5 骑兵线!)
            "trp_swadian_recruit":       "阿 卡 姆 煤 气 灯 街 区 协 警",
            "trp_swadian_militia":       "阿 卡 姆 煤 气 灯 提 灯 巡 警",
            "trp_swadian_footman":       "塔 尔 疯 人 院 异 常 收 容 警 卫",
            "trp_swadian_infantry":      "密 斯 卡 托 尼 克 声 波 战 地 学 者",
            "trp_swadian_sergeant":      "特 别 科 伽 伐 尼 电 弧 总 督 察",
            "trp_swadian_skirmisher":    "煤 气 灯 学 院 特 种 弹 调 查 员",
            "trp_swadian_crossbowman":   "密 斯 卡 托 尼 克 伽 伐 尼 电 弧 射 手",
            "trp_swadian_sharpshooter":  "蔚 蓝 特 斯 拉 电 弧 实 验 枪 兵",
            "trp_swadian_man_at_arms":   "学 院 派 见 习 工 侦 查 龙 骑 兵",
            "trp_swadian_knight":        "学 院 派 蒸 汽 朋 克 机 械 骑 师",
            "trp_swadian_messenger":     "学 院 派 蒸 汽 信 使",
            "trp_swadian_deserter":      "平 克 顿 叛 逃 调 查 员",
            "trp_swadian_prison_guard":  "塔 尔 疯 人 院 重 症 收 容 狱 警",
            "trp_swadian_castle_guard":  "密 斯 卡 托 尼 克 特 别 科 警 卫",
            # K5 Rhodoks = Theocratic Inquisition (审判所，纯步+弩/火枪，无骑兵!)
            "trp_rhodok_tribesman":           "清 教 徒 硝 矿 苦 修 民 兵",
            "trp_rhodok_spearman":            "塞 勒 姆 长 戟 守 望 兵",
            "trp_rhodok_trained_spearman":    "黑 木 修 道 院 惩 戒 戟 兵",
            "trp_rhodok_veteran_spearman":    "硝 矿 链 锯 重 装 护 卫",
            "trp_rhodok_sergeant":            "所 罗 门 圣 火 净 化 审 判 官",
            "trp_rhodok_crossbowman":         "审 判 庭 岩 盐 轻 弩 兵",
            "trp_rhodok_trained_crossbowman": "审 判 庭 岩 盐 重 弩 手",
            "trp_rhodok_veteran_crossbowman": "塞 勒 姆 圣 银 猎 魔 火 枪 手",
            "trp_rhodok_sharpshooter":        "所 罗 门 星 芒 大 审 判 长 神 射 手",
            "trp_rhodok_messenger":           "审 判 庭 瘟 疫 驿 站 传 令 医 官",
            "trp_rhodok_deserter":            "背 教 审 判 庭 逃 兵",
            "trp_rhodok_prison_guard":        "塞 勒 姆 深 坑 钟 摆 典 狱 官",
            "trp_rhodok_castle_guard":        "至 高 圣 殿 审 判 禁 卫",
        }
        for key, val in cns_map.items():
            for suf in ("", "_pl"):
                k = key + suf
                if re.search(rf'^{k}\|', txt, flags=re.MULTILINE):
                    txt = re.sub(rf'^{k}\|.*$', f'{k}|{val}', txt, flags=re.MULTILINE)
                else:
                    txt = txt.rstrip() + f"\n{k}|{val}\n"
        open(t_csv, "w", encoding="utf-8").write(txt)
    print("[OK] Restored 4 Swadian classic town names (Suno/Praven/Uxkhal/Dhirim) & synced all CNS CSVs!")


def main():
    print("=== Executing Phase 2: Full K1 <-> K5 Swap + Collegium Cavalry + Balance Nerf + Town Names ===")
    apply_troops_swap()
    apply_mission_templates_swap()
    apply_custom_battle_sync()
    apply_collegium_balance_nerf()
    apply_swadian_town_names_and_cns()
    print("=== Phase 2 Complete! Run `bash build.sh` and `pytest -q tests` next. ===")


if __name__ == "__main__":
    main()
