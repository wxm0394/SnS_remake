#!/usr/bin/env python3
"""Transform 3 ACW coastal port .sco scenes into SnS_Gothic_Lab town centers.

Idempotently preserves original pre-ACW SnS .sco files as *.orig_pre_acw,
caches untouched ACW source .sco files as *.orig_acw_base, remaps aliased props
and ACW-only items, synthesizes missing entry points, and injects gothic
chimney/smog/gaslight props at verified open coordinates.
"""

import json
import os
import shutil
import struct

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
SCENE_DIR = os.path.join(LAB_DIR, "SceneObj")
ACW_SCENE_DIR = (
    "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/"
    "The American Civil War Mod Revived/SceneObj"
)
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "acw_ports_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
ID_ITEMS_PATH = os.path.join(LAB_DIR, "module_system", "ID_items.py")

INJECTED_LAB_PROPS = {
    "spr_da_yan_cong",
    "spr_lab_street_smog_emitter",
    "spr_lab_gaslight_amber",
    "spr_lab_gaslight_whaleoil",
}

# All 80 ACW-only otype==2 scene items across Boston, Baltimore, and Pensacola
# mapped to valid Lab items in module_items.py / ID_items.py.
ITEM_REMAP = {
    # Revolvers / Pistols -> flintlock pistol
    "itm_colt_army_1861_revolver": "itm_flintlock_pistol",
    "itm_colt_dragoon_revolver": "itm_flintlock_pistol",
    "itm_colt_navy_1861_revolver": "itm_flintlock_pistol",
    "itm_colt_pocket_revolver": "itm_flintlock_pistol",
    "itm_colt_police_revolver": "itm_flintlock_pistol",
    "itm_colt_walker": "itm_flintlock_pistol",
    "itm_lefaucheux_revolver": "itm_flintlock_pistol",
    "itm_lemat_revolver": "itm_flintlock_pistol",
    "itm_moore_revolver": "itm_flintlock_pistol",
    "itm_remington_new_model_army_revolver": "itm_flintlock_pistol",
    "itm_savage_revolver": "itm_flintlock_pistol",
    "itm_starr_revolver": "itm_flintlock_pistol",
    "itm_whitney_revolver": "itm_flintlock_pistol",
    # Long guns / carbines -> harpoon gun & heavy/sniper crossbows
    "itm_belgian_liege_1842": "itm_heavy_crossbow",
    "itm_burnside_carbine": "itm_sniper_crossbow",
    "itm_colt_revolving_carbine": "itm_lab_mini_harpoon_gun",
    "itm_colt_revolving_rifle": "itm_lab_mini_harpoon_gun",
    "itm_enfield_rifle_musket": "itm_sniper_crossbow",
    "itm_enfield_rifle_musket_bayonet": "itm_sniper_crossbow",
    "itm_fayetteville_rifle": "itm_heavy_crossbow",
    "itm_fayetteville_rifle_lug": "itm_heavy_crossbow",
    "itm_hall_rifle": "itm_sniper_crossbow",
    "itm_hawken_rifle": "itm_lab_mini_harpoon_gun",
    "itm_lorenz": "itm_heavy_crossbow",
    "itm_richmond_rifle": "itm_sniper_crossbow",
    "itm_sharps_carbine": "itm_lab_mini_harpoon_gun",
    "itm_sharps_rifle": "itm_sniper_crossbow",
    "itm_shotgun": "itm_lab_mini_harpoon_gun",
    "itm_springfield1855_m": "itm_heavy_crossbow",
    "itm_springfield_1822": "itm_heavy_crossbow",
    "itm_springfield_1835": "itm_heavy_crossbow",
    "itm_springfield_1842": "itm_heavy_crossbow",
    "itm_springfield_1855": "itm_heavy_crossbow",
    "itm_springfield_1855_type1": "itm_heavy_crossbow",
    "itm_springfield_1861": "itm_sniper_crossbow",
    "itm_springfield_1861_m": "itm_sniper_crossbow",
    "itm_springfield_1863": "itm_sniper_crossbow",
    # Knives
    "itm_arkansas_toothpick": "itm_butchering_knife",
    "itm_bowie_knife": "itm_butchering_knife",
    "itm_bowie_knife_guard": "itm_knife",
    # Swords / Sabers
    "itm_british_infantry_sword": "itm_sword_medieval_b",
    "itm_epee_du_soldat": "itm_sword_medieval_a",
    "itm_infantry_officers_saber": "itm_scimitar",
    "itm_infantry_sword": "itm_sword_medieval_b",
    "itm_m1840_cavalry_saber": "itm_scimitar",
    "itm_m1860_officer_sword": "itm_sword_medieval_c",
    "itm_m1862_sabre": "itm_scimitar",
    "itm_non_regulation_sword": "itm_sword_medieval_a",
    "itm_officer_saber": "itm_scimitar",
    "itm_officer_saber_1850": "itm_scimitar",
    "itm_officer_saber_inf": "itm_sword_medieval_c",
    "itm_roman_pattern_sword": "itm_sword_medieval_b",
    # Hats / Kepis
    "itm_black_hat": "itm_felt_hat",
    "itm_black_top_hat": "itm_felt_hat_b",
    "itm_bowler_3": "itm_leather_cap",
    "itm_civilian_hat_farmer": "itm_straw_hat",
    "itm_farm_hat_black_alt": "itm_felt_hat",
    "itm_grey_confederate_hat": "itm_felt_hat_b",
    "itm_grey_confederate_hat2": "itm_felt_hat_b",
    "itm_infantry_officer_hat": "itm_kettle_hat",
    "itm_infantry_officer_hat_iron_skullcap": "itm_kettle_hat",
    "itm_stovepipe_hat_black": "itm_felt_hat_b",
    "itm_stovepipe_hat_white_band": "itm_felt_hat",
    "itm_tan_confederate_hat": "itm_fur_hat",
    "itm_union_infanty_kepi": "itm_woolen_cap",
    "itm_union_kepi_plain": "itm_leather_cap",
    "itm_zouave_officers_kepi": "itm_woolen_cap",
    # Boots / Shoes
    "itm_black_boots": "itm_leather_boots",
    "itm_brown_boots": "itm_hunter_boots",
    "itm_brown_female_boots": "itm_bride_shoes",
    "itm_cavalry_boots": "itm_leather_boots",
    "itm_civ_shoes": "itm_ankle_boots",
    "itm_western_boots": "itm_hide_boots",
    "itm_white_boots": "itm_bride_shoes",
    # Horses
    "itm_morgan_horse1": "itm_saddle_horse",
    "itm_palomino": "itm_courser",
    "itm_quarter_horse4": "itm_hunter",
    "itm_race_horse": "itm_courser",
    "itm_spanish_horse_alt": "itm_steppe_horse",
    "itm_tennessee_walker_horse2": "itm_saddle_horse",
}

PORT_CONFIGS = [
    {
        "dst_sco": "scn_town_1_center.sco",
        "src_sco": "scn_town_11_center.sco",
        "label": "Sargoth <- ACW Boston",
        # Synthesize missing town_center entry points relative to adjacent EPs
        "synth_eps": [
            (4, 5, (1.5, 1.5, 0.0)),
            (6, 7, (1.5, 1.5, 0.0)),
            (35, 34, (1.5, 1.5, 0.0)),
        ],
        "inject_props": [
            ("spr_da_yan_cong", (301.4, 379.2, 0.0), (1.0, 1.0, 1.0)),
            ("spr_da_yan_cong", (356.4, 369.2, 0.0), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (301.4, 379.2, 0.0), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (356.4, 369.2, 0.0), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (336.0, 366.0, 0.0), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_amber", (329.36, 352.21, 0.0), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_whaleoil", (313.36, 336.21, 0.0), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_whaleoil", (332.0, 358.0, 0.0), (1.0, 1.0, 1.0)),
        ],
    },
    {
        "dst_sco": "scn_town_2_center.sco",
        "src_sco": "scn_town_35_center.sco",
        "label": "Tihr <- ACW Baltimore",
        "synth_eps": [
            (6, 7, (0.0, -2.0, 0.0)),
        ],
        "inject_props": [
            ("spr_da_yan_cong", (219.2, 252.3, 2.53), (1.0, 1.0, 1.0)),
            ("spr_da_yan_cong", (159.2, 257.3, 2.53), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (174.2, 297.3, 2.53), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (144.2, 227.3, 2.53), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (213.0, 252.0, 2.53), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_amber", (197.22, 263.26, 2.53), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_whaleoil", (181.22, 259.26, 2.53), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_whaleoil", (209.0, 260.0, 2.53), (1.0, 1.0, 1.0)),
        ],
    },
    {
        "dst_sco": "scn_town_12_center.sco",
        "src_sco": "scn_town_22_center.sco",
        "label": "Wercheg <- ACW Pensacola",
        "synth_eps": [
            (6, 7, (1.5, 1.5, 0.0)),
        ],
        "inject_props": [
            ("spr_da_yan_cong", (286.4, 255.5, 0.23), (1.0, 1.0, 1.0)),
            ("spr_da_yan_cong", (286.4, 175.5, 0.23), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (241.4, 255.5, 0.23), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (286.4, 190.5, 0.23), (1.0, 1.0, 1.0)),
            ("spr_lab_street_smog_emitter", (266.0, 243.0, 0.23), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_amber", (249.4, 228.46, 0.23), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_whaleoil", (249.4, 212.46, 0.23), (1.0, 1.0, 1.0)),
            ("spr_lab_gaslight_whaleoil", (266.0, 227.0, 0.23), (1.0, 1.0, 1.0)),
        ],
    },
]


def load_id_map(path):
    mapping = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip()
                if k and v.lstrip("-").isdigit():
                    mapping[k] = int(v)
    return mapping


def parse_sco(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, count = struct.unpack_from("<iii", data, 0)
    pos = 12
    records = []
    for _ in range(count):
        otype, sub_id, unused = struct.unpack_from("<iii", data, pos)
        pos += 12
        mat = list(struct.unpack_from("<12f", data, pos))
        pos += 48
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        sname = data[pos : pos + slen].decode("latin1")
        pos += slen
        var = struct.unpack_from("<Q", data, pos)[0]
        pos += 8
        scale = list(struct.unpack_from("<3f", data, pos))
        pos += 12
        records.append([otype, sub_id, unused, mat, sname, var, scale])
    tail = data[pos:]
    return magic, ver, records, tail


def pack_sco(magic, ver, records, tail):
    out = bytearray(struct.pack("<iii", magic, ver, len(records)))
    for otype, sub_id, unused, mat, sname, var, scale in records:
        name_bytes = sname.encode("latin1")
        out += struct.pack("<iii", otype, sub_id, unused)
        out += struct.pack("<12f", *mat)
        out += struct.pack("<i", len(name_bytes))
        out += name_bytes
        out += struct.pack("<Q", var)
        out += struct.pack("<3f", *scale)
    out += tail
    return bytes(out)


def make_prop_record(prop_name, prop_id, xyz, scale):
    x, y, z = xyz
    mat = [
        1.0, 0.0, 0.0,
        0.0, 1.0, 0.0,
        0.0, 0.0, 1.0,
        float(x), float(y), float(z),
    ]
    return [0, prop_id, 0, mat, prop_name, 0, [float(scale[0]), float(scale[1]), float(scale[2])]]


def prepare_backups(dst_path, src_path):
    pre_acw = dst_path + ".orig_pre_acw"
    pre_lab = dst_path + ".orig_pre_lab"
    acw_base = dst_path + ".orig_acw_base"

    if not os.path.exists(pre_acw):
        if os.path.exists(pre_lab):
            os.rename(pre_lab, pre_acw)
        elif os.path.exists(dst_path) and not os.path.exists(acw_base):
            shutil.copy2(dst_path, pre_acw)
    if not os.path.exists(acw_base):
        shutil.copy2(src_path, acw_base)
    return acw_base


def transform_port(cfg, prop_ids, item_ids, prop_aliases):
    dst_path = os.path.join(SCENE_DIR, cfg["dst_sco"])
    src_path = os.path.join(ACW_SCENE_DIR, cfg["src_sco"])
    base_path = prepare_backups(dst_path, src_path)

    magic, ver, records, tail = parse_sco(base_path)
    out_records = []
    prop_alias_count = 0
    item_remap_count = 0
    existing_eps = {}

    for otype, sub_id, unused, mat, sname, var, scale in records:
        if otype == 0:
            if sname in INJECTED_LAB_PROPS:
                continue
            if sname in prop_aliases:
                sname = prop_aliases[sname]
                prop_alias_count += 1
            if sname not in prop_ids:
                raise ValueError(f"[{cfg['dst_sco']}] Unknown scene prop: {sname!r}")
            sub_id = prop_ids[sname]
        elif otype == 1:
            existing_eps.setdefault(var & 0xFF, (unused, mat, sname, var, scale))
        elif otype == 2:
            if sname in ITEM_REMAP:
                sname = ITEM_REMAP[sname]
                item_remap_count += 1
            if sname not in item_ids:
                raise ValueError(f"[{cfg['dst_sco']}] Unmapped scene item: {sname!r}")
            sub_id = item_ids[sname]
        out_records.append([otype, sub_id, unused, mat, sname, var, scale])

    synth_count = 0
    for target_ep, template_ep, offset in cfg["synth_eps"]:
        if target_ep in existing_eps:
            continue
        if template_ep not in existing_eps:
            raise ValueError(f"[{cfg['dst_sco']}] Template EP {template_ep} missing")
        t_unused, t_mat, t_sname, _, t_scale = existing_eps[template_ep]
        new_mat = list(t_mat)
        new_mat[9] += offset[0]
        new_mat[10] += offset[1]
        new_mat[11] += offset[2]
        out_records.append([1, 0, t_unused, new_mat, t_sname, target_ep, list(t_scale)])
        synth_count += 1

    inject_count = 0
    for prop_name, xyz, scale in cfg["inject_props"]:
        if prop_name not in prop_ids:
            raise ValueError(f"[{cfg['dst_sco']}] Unknown injected prop: {prop_name!r}")
        out_records.append(make_prop_record(prop_name, prop_ids[prop_name], xyz, scale))
        inject_count += 1

    with open(dst_path, "wb") as f:
        f.write(pack_sco(magic, ver, out_records, tail))

    print(
        f"[{cfg['label']}] {cfg['dst_sco']}: total={len(out_records)} "
        f"(prop_aliases={prop_alias_count}, item_remaps={item_remap_count}, "
        f"synth_eps={synth_count}, injected={inject_count})"
    )


def main():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    prop_aliases = {k: v["alias"] for k, v in manifest["alias_props"].items()}
    prop_ids = load_id_map(ID_PROPS_PATH)
    item_ids = load_id_map(ID_ITEMS_PATH)

    for cfg in PORT_CONFIGS:
        transform_port(cfg, prop_ids, item_ids, prop_aliases)


if __name__ == "__main__":
    main()
