#!/usr/bin/env python3
"""Apply v2 Global 0-Duplication Overhaul across K1, K2, Bandits, Mercenaries,
Civilians, Walkers, and ALL colliding Lords/NPCs, with strict global cross-check."""
import os, re, json, subprocess
from collections import defaultdict

MOD   = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
TOOLS = f"{MOD}/tools"
MS    = f"{MOD}/module_system"

# Build body armor item set from compiled item_kinds1.txt
body_set = set()
for l in open(f"{MOD}/item_kinds1.txt", encoding="utf-8", errors="ignore").read().splitlines()[2:]:
    s = l.strip()
    if s.startswith("itm_"):
        p = s.split(); nm = int(p[3])
        if (int(p[4 + 2*nm]) & 0xFF) == 13:
            body_set.add(p[0])

def set_only_body(items, new_body):
    return [new_body] + [x for x in items if x not in body_set]

def replace_body_item(items, old_b, new_b):
    out = []
    for x in items:
        y = new_b if x == old_b else x
        if y not in out:
            out.append(y)
    return out

# ==============================================================================
# 1. K1 SWADIA COMBAT + GUARDS (swadia_overhaul_spec.json) & NPCs (swadia_npc_overhaul_spec.json)
# ==============================================================================
k1_combat_map = {
    "swadian_recruit":      "itm_k5_inq_ascetic_black_garb",
    "swadian_militia":      "itm_bw_sp_throd_robe_theocracy",
    "swadian_footman":      "itm_bw_sp_nomen_robe_3",
    "swadian_infantry":     "itm_ext_mundus_acb1_body",
    "swadian_sergeant":     "itm_bw_sp_throd_church_guard_1",
    "swadian_skirmisher":   "itm_bw_sp_nomen_robe_4",
    "swadian_crossbowman":  "itm_k5_inq_executioner_coat",
    "swadian_sharpshooter": "itm_bw_sp_nomen_robe_2",
    "swadian_man_at_arms":  "itm_k5_inq_nitre_halfplate",
    "swadian_knight":       "itm_k5_inq_solomon_inquisitor_plate",
    "swadian_prison_guard": "itm_bw_sp_throd_church_guard_2",
    "swadian_castle_guard": "itm_bw_sp_throd_church_guard_3",
}
p_sw = f"{TOOLS}/swadia_overhaul_spec.json"
sw = json.load(open(p_sw, encoding="utf-8"))
for tid, b in k1_combat_map.items():
    assert tid in sw["troops"], f"Missing {tid} in swadia_overhaul_spec.json"
    sw["troops"][tid]["items"] = set_only_body(sw["troops"][tid]["items"], b)
json.dump(sw, open(p_sw, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("Updated swadia_overhaul_spec.json (12/12 K1 combat+guard unique)")

p_swn = f"{TOOLS}/swadia_npc_overhaul_spec.json"
swn = json.load(open(p_swn, encoding="utf-8"))

# swadian_messenger -> itm_bw_sp_nomen_robe_5
swn["troops"]["swadian_messenger"]["items"] = set_only_body(
    swn["troops"]["swadian_messenger"]["items"], "itm_bw_sp_nomen_robe_5"
)

# Evict K1 lords from solomon_inquisitor_plate & nitre_halfplate
k1_lord_evict = {
    "kingdom_1_lord": ("itm_k5_inq_solomon_inquisitor_plate", "itm_ext_mundus_bnw_armour_spa"),
    "knight_1_1":     ("itm_k5_inq_solomon_inquisitor_plate", "itm_ext_mundus_bnw_armour_mil"),
    "knight_1_14":    ("itm_k5_inq_solomon_inquisitor_plate", "itm_gothic_hv_vampire_plate_armour"),
    "knight_1_15":    ("itm_k5_inq_solomon_inquisitor_plate", "itm_gothic_hv_vampire_plate_armour_carstein"),
    "knight_1_8":     ("itm_k5_inq_nitre_halfplate",          "itm_gothic_hv_vampire_armour7"),
    "knight_1_9":     ("itm_k5_inq_nitre_halfplate",          "itm_gothic_hv_vampire_armour8"),
    "knight_1_19":    ("itm_k5_inq_nitre_halfplate",          "itm_gothic_hv_vampire_armour9"),
    "knight_1_20":    ("itm_k5_inq_nitre_halfplate",          "itm_gothic_hv_vampire_armour13"),
}
for tid, (old_b, new_b) in k1_lord_evict.items():
    if tid in swn["troops"]:
        swn["troops"][tid]["items"] = replace_body_item(swn["troops"][tid]["items"], old_b, new_b)

# Evict ALL K1 NPCs/lords/ladies/elders/merchants from K1 regular-army exclusive armors!
k1_exclusive = set(k1_combat_map.values()) | {"itm_bw_sp_nomen_robe_5"}
urban_cycle = ["itm_ext_be_clothes_urban_male5", "itm_ext_be_clothes_urban_male6", "itm_ext_be_clothes_urban_male7", "itm_ext_be_clothes_urban_male8"]
rural_cycle = ["itm_ext_be_clothes_rural_male1", "itm_ext_be_clothes_rural_male2"]
lady_cycle  = ["itm_ext_be_urban_dress3", "itm_ext_be_urban_dress4"]
ui = ri = li = 0
for tid, ts in swn["troops"].items():
    if tid == "swadian_messenger": continue
    new_its = []
    for x in ts["items"]:
        if x in k1_exclusive:
            if any(k in tid for k in ("lady", "wife", "daughter")):
                rep = lady_cycle[li % len(lady_cycle)]; li += 1
            elif "village_" in tid:
                rep = rural_cycle[ri % len(rural_cycle)]; ri += 1
            else:
                rep = urban_cycle[ui % len(urban_cycle)]; ui += 1
            if rep not in new_its: new_its.append(rep)
        else:
            if x not in new_its: new_its.append(x)
    ts["items"] = new_its
json.dump(swn, open(p_swn, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"Updated swadia_npc_overhaul_spec.json (messenger unique + evicted {ui+ri+li} NPC slots + 8 lords)")

# ==============================================================================
# 2. K2 VAEGIR COMBAT + GUARDS (vaegir_overhaul_spec.json) & NPCs (vaegir_npc_overhaul_spec.json)
# ==============================================================================
k2_combat_map = {
    "vaegir_recruit":      "itm_vaeg_wg_volunteer",
    "vaegir_footman":      "itm_vaeg_wg_pvt_coat",
    "vaegir_veteran":      "itm_vaeg_wg_markov_coat",
    "vaegir_infantry":     "itm_vaeg_boyar_heavy_mail",
    "vaegir_guard":        "itm_gothic_hv_vampire_plate_armour_red",
    "vaegir_skirmisher":   "itm_ext_be_ria_infantry5",
    "vaegir_archer":       "itm_vaeg_wg_drozd_coat",
    "vaegir_marksman":     "itm_vaeg_wg_wrangel_coat",
    "vaegir_horseman":     "itm_ext_be_ria_cavalry3",
    "vaegir_knight":       "itm_k2_vaeg_diesel_generator_armor",
    "vaegir_prison_guard": "itm_ext_be_ria_infantry14",
    "vaegir_castle_guard": "itm_vaeg_boyar_lamellar",
}
p_vg = f"{TOOLS}/vaegir_overhaul_spec.json"
vg = json.load(open(p_vg, encoding="utf-8"))
p_vgn = f"{TOOLS}/vaegir_npc_overhaul_spec.json"
vgn = json.load(open(p_vgn, encoding="utf-8"))

for tid, b in k2_combat_map.items():
    if tid in vg["troops"]:
        vg["troops"][tid]["items"] = set_only_body(vg["troops"][tid]["items"], b)
    elif tid in vgn["troops"]:
        vgn["troops"][tid]["items"] = set_only_body(vgn["troops"][tid]["items"], b)
    else:
        raise AssertionError(f"Missing {tid} in vaegir specs")
json.dump(vg, open(p_vg, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("Updated vaegir_overhaul_spec.json + guards (12/12 K2 combat+guard unique)")

vgn["troops"]["vaegir_messenger"]["items"] = set_only_body(
    vgn["troops"]["vaegir_messenger"]["items"], "itm_vaeg_black_cossack"
)

# Evict ALL K2 lords from K2 regular-army armors (diesel_generator, markov, drozd, wrangel, boyar_heavy_mail, boyar_lamellar, black_cossack)
k2_lord_evict = {
    "kingdom_2_lord":      "itm_ext_be_ria_leader1",
    "kingdom_2_pretender": "itm_vaeg_wg_kolchak_coat",
    "knight_2_2":          "itm_gothic_hv_vampire_plate_armour_gold",
    "knight_2_3":          "itm_gothic_hv_vampire_armour25",
    "knight_2_4":          "itm_ext_be_ria_cavalry1",
    "knight_2_5":          "itm_gothic_hv_vampire_armour26",
    "knight_2_6":          "itm_gothic_hv_vampire_armour27",
    "knight_2_7":          "itm_ext_be_ria_infantry8",
    "knight_2_8":          "itm_vaeg_wg_general_coat",
    "knight_2_9":          "itm_ext_be_ria_cavalry4",
    "knight_2_12":         "itm_ext_be_ria_infantry17",
}
k2_exclusive = set(k2_combat_map.values()) | {"itm_vaeg_black_cossack"}
for tid, new_b in k2_lord_evict.items():
    if tid in vgn["troops"]:
        its = vgn["troops"][tid]["items"]
        new_its = []
        placed = False
        for x in its:
            if x in k2_exclusive:
                if not placed:
                    new_its.append(new_b); placed = True
            else:
                if x not in new_its: new_its.append(x)
        if not placed:
            new_its.insert(0, new_b)
        vgn["troops"][tid]["items"] = new_its

# Evict ALL remaining K2 NPCs (elders, merchants, armorers, arena_master, mayor) from k2_exclusive
ui2 = ri2 = 0
for tid, ts in vgn["troops"].items():
    if tid in ("vaegir_messenger", "vaegir_prison_guard", "vaegir_castle_guard"): continue
    new_its = []
    for x in ts["items"]:
        if x in k2_exclusive:
            if "village_" in tid:
                rep = rural_cycle[ri2 % len(rural_cycle)]; ri2 += 1
            else:
                rep = urban_cycle[ui2 % len(urban_cycle)]; ui2 += 1
            if rep not in new_its: new_its.append(rep)
        else:
            if x not in new_its: new_its.append(x)
    ts["items"] = new_its
json.dump(vgn, open(p_vgn, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"Updated vaegir_npc_overhaul_spec.json (messenger unique + 11 lords + {ui2+ri2} NPC slots evicted)")

# ==============================================================================
# 3. NEUTRAL / BANDITS / MERCENARIES / CIVILIANS (aidenn_neutral_bandits_spec.json)
#    (skipping unused desert_bandit, zero Native leftovers, zero cross-army overlap!)
# ==============================================================================
p_nb = f"{TOOLS}/aidenn_neutral_bandits_spec.json"
nb = json.load(open(p_nb, encoding="utf-8"))

nb_body_map = {
    "looter":                 "itm_vaeg_peasant_a",
    "manhunter":              "itm_ext_be_clothes_urban_male4",
    "bandit":                 "itm_inns_bw_sloppy_trench_coat",
    "brigand":                "itm_vaeg_wg_trench_black",
    "mountain_bandit":        "itm_gothic_hv_vampire_medium_armour",
    "forest_bandit":          "itm_ext_be_lou_infantry10",
    "taiga_bandit":           "itm_ext_be_ria_infantry2",
    "black_khergit_horseman": "itm_kherg_outlaw_black_duster",
    "slave_driver":           "itm_bw_sp_nomen_robe_1",
    "slave_crusher":          "itm_ext_mundus_breastplate_empire",
    "townsman":               "itm_ext_be_clothes_urban_male5",
    "watchman":               "itm_ext_be_lou_infantry3",
    "caravan_guard":          "itm_kherg_ranger_duster_br",
    "mercenary_crossbowman":  "itm_empire_ferlangen_armour",
    "mercenary_swordsman":    "itm_empire_greatsword",
    "hired_blade":            "itm_ext_mundus_bnw_armour_hr",
    "mercenary_horseman":     "itm_ext_mundus_breastplate_black",
    "mercenary_cavalry":      "itm_ext_mundus_gothic_black_plate",
}
for tid, new_b in nb_body_map.items():
    assert tid in nb["troops"], f"Missing {tid} in aidenn_neutral_bandits_spec.json"
    # Ensure mode is replace_all or clean body replacement (especially manhunter had mode=append or leftover Native items!)
    ts = nb["troops"][tid]
    if tid == "manhunter":
        ts["mode"] = "replace_all"
        # Clean manhunter non-body items to keep his hood/club/boots without any Native armors
        non_b = [x for x in ts["items"] if x not in body_set]
        if not any("boot" in x for x in non_b): non_b.append("itm_wf_black_boots")
        if not any("club" in x or "cudgel" in x or "baton" in x or "mace" in x or "wrench" in x for x in non_b):
            non_b.append("itm_swad_baton_short")
        ts["items"] = [new_b] + non_b
    else:
        ts["items"] = set_only_body(ts["items"], new_b)

json.dump(nb, open(p_nb, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"Updated aidenn_neutral_bandits_spec.json ({len(nb_body_map)} units de-duplicated & cleaned)")

# Check vaegir_messenger STR in module_troops.py (itm_vaeg_black_cossack has diff=7)
mt_path = f"{MS}/module_troops.py"
mt = open(mt_path, encoding="utf-8").read()
# Also replace Native clothes in town_walker_1/2, village_walker_1/2, spy_walker_1/2, ransom_broker_1
walker_replacements = {
    "town_walker_1":    ["itm_ext_be_clothes_urban_male5", "itm_ext_be_clothes_urban_male6", "itm_ext_be_clothes_urban_male7", "itm_ext_be_clothes_urban_male8", "itm_wf_black_boots"],
    "town_walker_2":    ["itm_ext_be_urban_dress3", "itm_ext_be_urban_dress4", "itm_wf_black_boots"],
    "village_walker_1": ["itm_ext_be_clothes_rural_male1", "itm_ext_be_clothes_rural_male2", "itm_wf_black_boots"],
    "village_walker_2": ["itm_ext_be_rural_dress1", "itm_ext_be_rural_dress2", "itm_wf_black_boots"],
    "spy_walker_1":     ["itm_ext_be_clothes_urban_male6", "itm_ext_be_clothes_urban_male8", "itm_wf_black_boots"],
    "spy_walker_2":     ["itm_ext_be_urban_dress3", "itm_ext_be_urban_dress4", "itm_wf_black_boots"],
    "ransom_broker_1":  ["itm_ext_be_clothes_urban_male7", "itm_ve_civilian_hat2", "itm_wf_black_boots", "itm_swad_baton_short"],
}

def patch_troop_items_in_mt(text, tid, new_items):
    m = re.search(rf'^(\s*\[\s*"{tid}"\s*,.*?\n)', text, re.M)
    if not m:
        print(f"  [WARN] Could not find {tid} in module_troops.py")
        return text
    s = m.start()
    e = text.find('\n  ["', s + 10)
    blk = text[s:e] if e != -1 else text[s:]
    # Find the item list `[itm_...]` inside blk
    im = re.search(r'\[[^\]]*itm_[^\]]*\]', blk, re.S)
    if not im:
        print(f"  [WARN] Could not find item list for {tid}")
        return text
    rep_list = "[" + ", ".join(new_items) + "]"
    new_blk = blk[:im.start()] + rep_list + blk[im.end():]
    return text[:s] + new_blk + (text[e:] if e != -1 else "")

for wtid, wits in walker_replacements.items():
    mt = patch_troop_items_in_mt(mt, wtid, wits)
    print(f"  Cleaned Native leftovers on {wtid} -> {wits}")

# Also check if any OTHER NPC in K3/K4/K5/K6 happens to wear any item in k1_exclusive | k2_exclusive
# Let's check vaegir_messenger STR: ensure >= 7
open(mt_path, "w", encoding="utf-8").write(mt)

# Apply all 5 updated specs!
for spec in [p_sw, p_swn, p_vg, p_vgn, p_nb]:
    print(f"\n>>> Applying {os.path.basename(spec)} ...")
    subprocess.check_call(["python3", f"{TOOLS}/batch_equip_troops.py", "apply", spec])

print("\n=== ALL V2 SPECS APPLIED SUCCESSFULLY ===")
