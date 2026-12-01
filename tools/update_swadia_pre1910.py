from pathlib import Path
#!/usr/bin/env python3
"""
Replace post-1910 / sci-fi Swadia weapons & modern tactical gear with
pre-1910 (late-Victorian / Edwardian / Steampunk) green-arc gear, AND:
  - Attach dark Victorian trousers (`ve_clothes_gala_male1_trousers`) onto legless
    Victorian coat meshes (`ve_clothes_urban_male1..3`, `ve_clothes_gala_male1`,
    `ve_clothes_adventurer_male1`, `ve_srb_infantry3` + LODs) so detectives/civilians/
    collegium riflemen never show invisible lower bodies.
  - Replace brown/yellow Western Frontier coats in Swadia with dark navy / charcoal /
    steel-blue urban & collegium coats (reserving brown cowboy vests for Khergit).
  - Remove shields from cavalry (T4-C & T5-C) and rebalance Swadian horses, cavalry armor,
    and attributes/skills to an auxiliary flank/pursuit role (and keep ranged melee modest).
"""
import json
import os
import re
import shutil
import struct
import sys

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
BW_DIR = os.path.join(GAME_DIR, "Modules", "Barbed Wire")

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
import blender_warband_sco as bws
from pack_acw_ports import build_brf, pack_tag, scan_brf_file

MAT_BRF = os.path.join(LAB_DIR, "Resource", "swadia_electro_mounts_mat.brf")
GEO_BRF = os.path.join(LAB_DIR, "Resource", "swadia_electro_mounts_geo.brf")
VC_GEO_BRF = os.path.join(LAB_DIR, "Resource", "victorian_clothing_geo.brf")
ITEMS_PY = os.path.join(LAB_DIR, "module_system", "swadia_electro_mounts_items.py")
TROOPS_PY = os.path.join(LAB_DIR, "module_system", "module_troops.py")
SPEC_JSON = os.path.join(LAB_DIR, "tools", "swadia_overhaul_spec.json")
MANIFEST_JSON = os.path.join(LAB_DIR, "tools", "swadia_electro_mounts_manifest.json")

DROP_MESH_PREFIXES = (
    "swad_pistol_plasma",
    "swad_rifle_plasma",
    "swad_plasma_shotgun",
    "swad_plasma_cannon",
    "swad_magazines_1",
    "swad_necro_blade_elven2",
)
DROP_MATS = {
    "swad_plasma_pistol",
    "swad_red_dot",
    "swad_plasma_rifle",
    "swad_glass_red_plasma",
    "swad_plasma_cannon",
    "swad_ranged_3",
    "swad_necrocorp_elite",
}
DROP_TEXS = {
    "plasma_cannon.dds",
    "glass_reb_plasma.dds",
    "ranged_3.dds",
    "necro_elite_p.dds",
}


def make_material_raw(name, flags, shader, da, db, bu, en, sp, spec4):
    buf = bytearray()
    buf.extend(pack_tag(name))
    buf.extend(struct.pack("<I", flags))
    buf.extend(pack_tag(shader))
    buf.extend(pack_tag(da))
    buf.extend(pack_tag(db))
    buf.extend(pack_tag(bu))
    buf.extend(pack_tag(en))
    buf.extend(pack_tag(sp))
    buf.extend(struct.pack("<4f", *spec4))
    return bytes(buf)


def rename_and_rewire_mesh(raw_mesh, new_name, new_mat=None):
    r = bws._R(raw_mesh)
    _old_name = r.tag()
    mflags = r.u32()
    old_mat = r.tag()
    rest = raw_mesh[r.o:]
    mat = new_mat if new_mat is not None else old_mat
    return pack_tag(new_name) + struct.pack("<I", mflags) + pack_tag(mat) + rest


def find_ci(folder, target):
    low = target.lower()
    for fn in os.listdir(folder):
        if fn.lower() == low:
            return os.path.join(folder, fn)
    return None


def fix_victorian_clothing_trousers():
    """Attach rigged dark Victorian trousers submesh onto hip/knee-length coats in victorian_clothing_geo.brf."""
    d_vc = scan_brf_file(VC_GEO_BRF, store_raw=True)
    meshes = d_vc["mesh"]

    t_base = meshes.get("ve_clothes_gala_male1_trousers")
    t_lod1 = meshes.get("ve_clothes_gala_male1_trousers.lod1")
    t_lod3 = meshes.get("ve_clothes_gala_male1_trousers.lod3")
    if not t_base:
        raise RuntimeError("Missing ve_clothes_gala_male1_trousers in victorian_clothing_geo.brf")

    coats = [
        ("ve_clothes_urban_male1", 5),
        ("ve_clothes_urban_male2", 5),
        ("ve_clothes_urban_male3", 5),
        ("ve_clothes_gala_male1", 5),
        ("ve_clothes_adventurer_male1", 3),
        ("ve_srb_infantry3", 8),
    ]

    mesh_map = {k: v["raw"] for k, v in meshes.items()}
    added = 0
    for base, part_num in coats:
        # Check if trousers already attached under any subpart of this base
        already = any(
            (k == base or k.startswith(base + "."))
            and ".lod" not in k
            and meshes[k]["mat"] == "ve_adventurer_male_trousers1"
            for k in meshes
        )
        if already:
            continue

        new_sub = f"{base}.{part_num}"
        mesh_map[new_sub] = rename_and_rewire_mesh(t_base["raw"], new_sub)
        added += 1

        # Also attach onto matching LOD levels where the coat has LODs (e.g. ve_srb_infantry3.lod1..4)
        for lod_idx, src_lod in ((1, t_lod1 or t_base), (2, t_lod1 or t_base), (3, t_lod3 or t_base), (4, t_lod3 or t_base)):
            lod_prefix = f"{base}.lod{lod_idx}."
            if any(k.startswith(lod_prefix) for k in meshes):
                lod_sub = f"{base}.lod{lod_idx}.{part_num}"
                if lod_sub not in mesh_map:
                    mesh_map[lod_sub] = rename_and_rewire_mesh(src_lod["raw"], lod_sub)
                    added += 1

    if added > 0:
        # Preserve original mesh ordering + newly attached submeshes
        ordered = [mesh_map[k] for k in sorted(mesh_map.keys())]
        build_brf(VC_GEO_BRF, [("mesh", ordered)])
    print(f"Victorian clothing trousers submeshes added: {added} (total meshes={len(mesh_map)})")


def update_brfs():
    for fn in ("metford.dds", "metford_n.dds", "metford_s.dds"):
        src = find_ci(os.path.join(BW_DIR, "Textures"), fn)
        if not src:
            raise FileNotFoundError(f"Missing {fn} in {BW_DIR}/Textures")
        dst = os.path.join(LAB_DIR, "Textures", fn)
        shutil.copy2(src, dst)

    dm = scan_brf_file(MAT_BRF, store_raw=True)
    dg = scan_brf_file(GEO_BRF, store_raw=True)
    dbw_g = scan_brf_file(os.path.join(LAB_DIR, "Resource", "bw_steampunk_gear_geo.brf"), store_raw=True)

    tex_raws = [v[2] for k, v in dm["texture"].items() if k not in DROP_TEXS]
    existing_tex_keys = set(dm["texture"].keys())
    for fn in ("metford.dds", "metford_n.dds", "metford_s.dds"):
        if fn not in existing_tex_keys:
            tex_raws.append(pack_tag(fn) + struct.pack("<I", 0))

    mat_raws = [
        v["raw"]
        for k, v in dm["material"].items()
        if k not in DROP_MATS and k not in ("swad_metford_wood", "swad_sas_helm")
    ]
    mat_raws.append(
        make_material_raw(
            "swad_metford_wood",
            0x720,
            "specular_shader",
            "metford",
            "none",
            "none",
            "none",
            "metford_s",
            (14.0, 1.5, 1.5, 1.5),
        )
    )
    mat_raws.append(
        make_material_raw(
            "swad_sas_helm",
            0x720,
            "standart_shader_skin_nobump_nospec",
            "sas_helm",
            "none",
            "sas_helm_nrm",
            "none",
            "none",
            (16.0, 1.5, 1.5, 1.5),
        )
    )

    mesh_raws = [
        v["raw"]
        for k, v in dg["mesh"].items()
        if not any(k == p or k.startswith(p + ".") for p in DROP_MESH_PREFIXES)
        and k not in ("swad_metford_sniper", "swad_metford_sniper.1")
    ]

    base_metford = dbw_g["mesh"].get("bw_sp_metford_sniper_throd")
    scope_metford = dbw_g["mesh"].get("bw_sp_metford_sniper_throd.1")
    if not base_metford or not scope_metford:
        raise RuntimeError("Missing bw_sp_metford_sniper_throd in bw_steampunk_gear_geo.brf")
    mesh_raws.append(rename_and_rewire_mesh(base_metford["raw"], "swad_metford_sniper", "swad_metford_wood"))
    mesh_raws.append(rename_and_rewire_mesh(scope_metford["raw"], "swad_metford_sniper.1", "bw_sp_ie_scopes"))

    build_brf(MAT_BRF, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(GEO_BRF, [("mesh", mesh_raws)])
    print(f"Updated BRFs: tex={len(tex_raws)} mat={len(mat_raws)} mesh={len(mesh_raws)}")


def write_items_py():
    content = '''# Auto-generated by tools/update_swadia_pre1910.py
from header_items import *
from header_operations import *
from header_triggers import *

imodbits_missile = imodbit_bent | imodbit_large_bag
imodbits_crossbow = imodbit_cracked | imodbit_bent | imodbit_masterwork
imodbits_mace = imodbit_rusty | imodbit_chipped | imodbit_heavy
imodbits_shield = imodbit_cracked | imodbit_battered | imodbit_thick | imodbit_reinforced
imodbits_sword_high = imodbit_rusty | imodbit_chipped | imodbit_balanced | imodbit_tempered | imodbit_masterwork
imodbits_polearm = imodbit_cracked | imodbit_bent | imodbit_balanced
imodbits_horse_basic = imodbit_swaybacked | imodbit_lame | imodbit_spirited | imodbit_heavy | imodbit_stubborn
imodbits_horse_good = imodbit_spirited | imodbit_heavy
imodbits_armor = imodbit_rusty | imodbit_chipped | imodbit_battered | imodbit_thick | imodbit_hardened | imodbit_reinforced | imodbit_lordly
imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened

SWADIA_ELECTRO_MOUNTS_ITEMS = [
  ["swad_pistol_plasma", '[SWAD/EL] Brass Arc-Cylinder Revolver', [("bw_sp_colt1892_heirloom", 0), ("bw_sp_pistol_holster1", ixmesh_carry)], itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 1850, weight(1.5)|abundance(40)|difficulty(0)|hit_points(50)|spd_rtng(62)|shoot_speed(155)|max_ammo(6)|thrust_damage(48, pierce)|accuracy(86), imodbits_crossbow, [(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_pistol_fire"),(position_move_x, pos1, 16),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_plasma_flare", pos1, 15),(particle_system_burst, "psys_green_arc_sparks", pos1, 18)])]],
  ["swad_pistol_plasma_heavy", '[SWAD/EL] Heavy Brass Arc-Walker', [("bw_sp_colt_walker", 0), ("bw_sp_pistol_holster1", ixmesh_carry)], itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 2650, weight(2.4)|abundance(25)|difficulty(0)|hit_points(50)|spd_rtng(48)|shoot_speed(155)|max_ammo(6)|thrust_damage(52, pierce)|accuracy(80), imodbits_crossbow, [(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_pistol_fire"),(position_move_x, pos1, 16),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_plasma_flare", pos1, 18),(particle_system_burst, "psys_green_arc_sparks", pos1, 22)])]],
  ["swad_rifle_plasma", '[SWAD/EL] Winged Brass Arc-Coil Rifle', [("steam_jing_long_chong", 0)], itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 4200, weight(4.2)|abundance(20)|difficulty(0)|hit_points(60)|spd_rtng(44)|shoot_speed(165)|max_ammo(8)|thrust_damage(78, pierce)|accuracy(88), imodbits_crossbow, [(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_rifle_fire"),(position_move_x, pos1, 20),(position_move_y, pos1, 88),(particle_system_burst, "psys_green_plasma_flare", pos1, 20),(particle_system_burst, "psys_green_arc_sparks", pos1, 24),(particle_system_burst, "psys_green_lightning", pos1, 4)])]],
  ["swad_arc_metford", '[SWAD/EL] M1888 Arc-Condenser Marksman Rifle', [("swad_metford_sniper", 0)], itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 4600, weight(4.6)|abundance(20)|difficulty(0)|hit_points(70)|spd_rtng(46)|shoot_speed(170)|max_ammo(6)|thrust_damage(76, pierce)|accuracy(94), imodbits_crossbow, [(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_rifle_fire"),(position_move_y, pos1, 105),(particle_system_burst, "psys_green_plasma_flare", pos1, 18),(particle_system_burst, "psys_green_arc_sparks", pos1, 22),(particle_system_burst, "psys_green_lightning", pos1, 4)])]],
  ["swad_plasma_shotgun", '[SWAD/EL] Pentashot Arc Blunderbuss', [("inns_pc_blunderbus_penta", 0)], itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 3800, weight(5.5)|abundance(20)|difficulty(10)|hit_points(60)|spd_rtng(44)|shoot_speed(148)|max_ammo(5)|thrust_damage(74, pierce)|accuracy(76), imodbits_crossbow, [(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_rifle_fire"),(position_move_x, pos1, 27),(position_move_y, pos1, 42),(particle_system_burst, "psys_green_plasma_flare", pos1, 22),(particle_system_burst, "psys_green_arc_sparks", pos1, 26),(particle_system_burst, "psys_green_lightning", pos1, 4)])]],
  ["swad_plasma_cannon", '[SWAD/EL] Heavy Voltaic Coil Cannon', [("steam_chu_mo_chong_pao", 0)], itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 7500, weight(10.0)|abundance(10)|difficulty(14)|hit_points(80)|spd_rtng(36)|shoot_speed(165)|max_ammo(6)|thrust_damage(95, pierce)|accuracy(82), imodbits_crossbow, [(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_cannon_fire"),(position_move_y, pos1, 112),(particle_system_burst, "psys_green_plasma_flare", pos1, 32),(particle_system_burst, "psys_green_arc_sparks", pos1, 36),(particle_system_burst, "psys_green_lightning", pos1, 8)])]],
  ["swad_plasma_ammo", '[SWAD/EL] Brass Leyden Arc Cartridges', [("inns_be_belt_ammo", 0), ("swad_swy_blasterbolt_green_alpha", ixmesh_flying_ammo), ("inns_be_belt_ammo", ixmesh_inventory), ("inns_be_belt_ammo", ixmesh_carry)], itp_type_bullets|itp_merchandise|itp_can_penetrate_shield, 0, 650, weight(2.0)|abundance(60)|weapon_length(3)|max_ammo(45)|thrust_damage(5, pierce), imodbits_missile],
  ["swad_baton_short", '[SWAD/EL] Constable Short Baton', [("swad_baton_2", 0)], itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_wooden_parry, itc_scimitar|itcf_carry_mace_left_hip, 120, weight(1.8)|abundance(100)|difficulty(0)|hit_points(100)|spd_rtng(98)|weapon_length(69)|swing_damage(26, blunt)|thrust_damage(16, blunt), imodbits_mace],
  ["swad_baton_heavy", '[SWAD/EL] Ironbound Riot Baton', [("swad_baton_1", 0)], itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_crush_through, itc_scimitar|itcf_carry_mace_left_hip, 280, weight(2.8)|abundance(80)|difficulty(8)|hit_points(120)|spd_rtng(94)|weapon_length(95)|swing_damage(34, blunt)|thrust_damage(20, blunt), imodbits_mace],
  ["swad_baton_shock", '[SWAD/EL] Insulated Shock Baton', [("swad_baton_3", 0)], itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_crush_through, itc_longsword|itcf_carry_mace_left_hip, 950, weight(3.2)|abundance(40)|difficulty(10)|hit_points(120)|spd_rtng(95)|weapon_length(91)|swing_damage(42, blunt)|thrust_damage(24, blunt), imodbits_mace, [(ti_on_weapon_attack, [(play_sound, "snd_swad_electric_hum"),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_arc_sparks", pos1, 10),(particle_system_burst, "psys_green_lightning", pos1, 2)])]],
  ["swad_riot_shield", '[SWAD/EL] Trench Steel Riot Shield', [("swad_trench_tower_shield", 0)], itp_type_shield|itp_merchandise, itcf_carry_kite_shield, 580, weight(4.5)|abundance(80)|difficulty(0)|hit_points(520)|body_armor(14)|spd_rtng(80)|shield_width(48)|shield_height(90), imodbits_shield],
  ["swad_electro_blade", '[SWAD/EL] M1862 Voltaic Cavalry Sabre', [("wf_m1862_sabre", 0), ("wf_scab_m1862_sabre", ixmesh_carry)], itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_bonus_against_shield, itc_longsword|itcf_carry_sword_left_hip, 2100, weight(2.2)|abundance(25)|difficulty(9)|hit_points(130)|spd_rtng(96)|weapon_length(100)|swing_damage(34, cut)|thrust_damage(26, pierce), imodbits_sword_high, [(ti_on_weapon_attack, [(play_sound, "snd_swad_electric_hum"),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_arc_sparks", pos1, 10),(particle_system_burst, "psys_green_lightning", pos1, 2)])]],
  ["swad_energy_lance_green", '[SWAD/EL] Green Arc Capacitor Lance', [("swad_energy_lance_2_green", 0)], itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_couchable, itc_greatlance|itcf_carry_spear, 2400, weight(4.2)|abundance(20)|difficulty(9)|hit_points(110)|spd_rtng(82)|weapon_length(175)|thrust_damage(32, pierce)|swing_damage(20, blunt), imodbits_polearm, [(ti_on_weapon_attack, [(play_sound, "snd_swad_electric_hum"),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_arc_sparks", pos1, 10),(particle_system_burst, "psys_green_lightning", pos1, 2)])]],
  ["swad_sleuth_coat", '[SWAD/EL] Private Sleuth Charcoal Coat', [("ve_clothes_urban_male3", 0)], itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 620, weight(5.5)|abundance(80)|head_armor(0)|body_armor(18)|leg_armor(14)|difficulty(0), imodbits_cloth],
  ["swad_sleuth_gala_coat", '[SWAD/EL] Private Sleuth Frock Suit', [("ve_clothes_gala_male1", 0)], itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 740, weight(6.0)|abundance(80)|head_armor(0)|body_armor(20)|leg_armor(15)|difficulty(0), imodbits_cloth],
  ["swad_collegium_greatcoat", '[SWAD/EL] Collegium Steel-Blue Greatcoat', [("ve_srb_infantry3", 0)], itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1180, weight(8.0)|abundance(70)|head_armor(0)|body_armor(26)|leg_armor(18)|difficulty(6), imodbits_armor],
  ["swad_fusilier_greatcoat", '[SWAD/EL] High-Arc Fusilier Dark Greatcoat', [("bw_sp_entenaii_coat_2", 0)], itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1750, weight(10.5)|abundance(60)|head_armor(0)|body_armor(32)|leg_armor(22)|difficulty(8), imodbits_armor],
  ["swad_armature_cuirass", '[SWAD/EL] Valdemar Auxiliary Cuirass', [("bw_sp_dominion_armour", 0)], itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2400, weight(15.0)|abundance(50)|head_armor(0)|body_armor(36)|leg_armor(22)|difficulty(10), imodbits_armor],
  ["swad_gas_horse_3", '[SWAD/EL] Gasmask Bay Courser', [("swad_entenaii_horse_3_gas", 0)], itp_type_horse|itp_merchandise, 0, 820, weight(0)|abundance(40)|difficulty(2)|body_armor(14)|hit_points(105)|horse_speed(44)|horse_maneuver(44)|horse_charge(12)|horse_scale(100), imodbits_horse_basic],
  ["swad_gas_horse_4", '[SWAD/EL] Gasmask Sorrel Charger', [("swad_entenaii_horse_4_gas", 0)], itp_type_horse|itp_merchandise, 0, 1050, weight(0)|abundance(30)|difficulty(3)|body_armor(16)|hit_points(115)|horse_speed(45)|horse_maneuver(44)|horse_charge(14)|horse_scale(100), imodbits_horse_basic],
  ["swad_gas_horse_5", '[SWAD/EL] Gasmask Imperial Courser', [("swad_entenaii_horse_5_gas", 0)], itp_type_horse|itp_merchandise, 0, 1280, weight(0)|abundance(25)|difficulty(3)|body_armor(18)|hit_points(120)|horse_speed(46)|horse_maneuver(46)|horse_charge(15)|horse_scale(100), imodbits_horse_good],
  ["swad_trench_steed_1", '[SWAD/EL] Trench Armored Hunter', [("swad_trench_steed_1", 0)], itp_type_horse|itp_merchandise, 0, 1450, weight(0)|abundance(25)|difficulty(3)|body_armor(24)|hit_points(130)|horse_speed(40)|horse_maneuver(38)|horse_charge(18)|horse_scale(100), imodbits_horse_basic],
  ["swad_trench_steed_2", '[SWAD/EL] Heavy Ironclad Trench Steed', [("swad_trench_steed_2", 0)], itp_type_horse|itp_merchandise, 0, 2100, weight(0)|abundance(20)|difficulty(4)|body_armor(30)|hit_points(145)|horse_speed(37)|horse_maneuver(36)|horse_charge(22)|horse_scale(102), imodbits_horse_good],
  ["swad_tank_steed_1", '[SWAD/EL] Steam-Clockwork Tank Steed', [("swad_tank_steed_1", 0)], itp_type_horse|itp_merchandise, 0, 3900, weight(0)|abundance(10)|difficulty(4)|body_armor(44)|hit_points(175)|horse_speed(34)|horse_maneuver(32)|horse_charge(28)|horse_scale(104), imodbits_horse_good],
  ["swad_plated_charger_steel", '[SWAD/EL] Steel Plated Grid Charger', [("swad_WPlatedCharger6", 0)], itp_type_horse|itp_merchandise, 0, 2400, weight(0)|abundance(15)|difficulty(4)|body_armor(34)|hit_points(150)|horse_speed(38)|horse_maneuver(37)|horse_charge(23)|horse_scale(104), imodbits_horse_good],
  ["swad_plated_charger_black", '[SWAD/EL] Black Iron Dynamo Charger', [("swad_WPlatedCharger9", 0)], itp_type_horse|itp_merchandise, 0, 2900, weight(0)|abundance(12)|difficulty(4)|body_armor(38)|hit_points(160)|horse_speed(39)|horse_maneuver(40)|horse_charge(25)|horse_scale(108), imodbits_horse_good],
  ["swad_plated_charger_panzer", '[SWAD/EL] Valdemar Heavy Panzer Charger', [("swad_WPlatedCharger1", 0)], itp_type_horse|itp_merchandise, 0, 3400, weight(0)|abundance(10)|difficulty(4)|body_armor(42)|hit_points(170)|horse_speed(36)|horse_maneuver(38)|horse_charge(27)|horse_scale(106), imodbits_horse_good],
  ["swad_plated_charger_gold", '[SWAD/EL] Guildmaster Brass-Plated Charger', [("swad_WPlatedCharger10", 0)], itp_type_horse|itp_merchandise, 0, 3200, weight(0)|abundance(10)|difficulty(4)|body_armor(40)|hit_points(165)|horse_speed(38)|horse_maneuver(40)|horse_charge(26)|horse_scale(112), imodbits_horse_good],
]
'''
    with open(ITEMS_PY, "w", encoding="utf-8") as f:
        f.write(content)
    print("Wrote", ITEMS_PY)


def update_spec_json():
    with open(SPEC_JSON, "r", encoding="utf-8") as f:
        spec = json.load(f)

    t = spec["troops"]

    # T1 Vagabond: dark urban suits (with full trousers), zero WF brown shirts
    t["swadian_recruit"]["items"] = [
        "itm_ve_clothes_urban_male1",
        "itm_ve_clothes_urban_male2",
        "itm_ve_clothes_urban_male3",
        "itm_ve_civilian_hat2",
        "itm_ve_civilian_hat4",
        "itm_ve_civilian_hat4b",
        "itm_wf_black_boots",
        "itm_ankle_boots",
        "itm_swad_baton_short",
        "itm_inns_bw_wrench",
    ]

    # T2 Apprentice Constable: navy industrial overalls & dark frock coat (zero terracotta/WF waistcoat)
    t["swadian_militia"]["items"] = [
        "itm_inns_bw_mechanic_blue",
        "itm_swad_sleuth_gala_coat",
        "itm_ve_civilian_hat4",
        "itm_ve_baf_hat1",
        "itm_inns_pc_mlk_gasmask_black",
        "itm_bw_sp_republican_gloves_2",
        "itm_wf_black_boots",
        "itm_inns_pc_mlk_diving_boots",
        "itm_inns_be_sidearm_colt_m1851_navy",
        "itm_inns_be_ammo_pistol",
        "itm_swad_baton_short",
    ]

    # T3-R Private Sleuth: dark charcoal/navy 3pc & frock suits (WITH full trousers!), zero brown/WF waistcoats, no white neck wrap
    t["swadian_skirmisher"]["wp_expr"] = "wp_one_handed(75) | wp_two_handed(70) | wp_polearm(70) | wp_firearm(110)"
    t["swadian_skirmisher"]["items"] = [
        "itm_swad_sleuth_coat",
        "itm_swad_sleuth_gala_coat",
        "itm_bw_sp_entenaii_uniform_noble",
        "itm_ve_civilian_hat1",
        "itm_ve_civilian_hat3",
        "itm_ve_civilian_hat4",
        "itm_inns_pc_mlk_hat_scarf_bck",
        "itm_bw_sp_republican_gloves_2",
        "itm_wf_black_boots",
        "itm_gothic_hv_witchhuntboots",
        "itm_inns_be_sidearm_rastgasser",
        "itm_inns_be_sidearm_gasser",
        "itm_inns_bw_double_barrel_shotgun_short",
        "itm_inns_be_ammo_pistol",
        "itm_swad_baton_short",
    ]

    # T4-R Collegium Rifleman: steel-blue wool greatcoat (w/ trousers!) + black officer greatcoat
    t["swadian_crossbowman"]["wp_expr"] = "wp_one_handed(80) | wp_two_handed(75) | wp_polearm(75) | wp_firearm(135)"
    t["swadian_crossbowman"]["items"] = [
        "itm_swad_collegium_greatcoat",
        "itm_bw_sp_entenaii_uniform_officer_2",
        "itm_ve_baf_hat1",
        "itm_bw_sp_goggles_1",
        "itm_bw_sp_union_shanna_w_gasmask_1",
        "itm_bw_sp_republican_gloves_2",
        "itm_wf_black_boots",
        "itm_inns_pc_mlk_diving_boots",
        "itm_inns_be_rifle_winchester_lee",
        "itm_inns_bw_entenaii_shotgun",
        "itm_inns_be_ammo_pistol",
        "itm_swad_baton_short",
    ]

    # T5-R Green-Arc Fusilier: obsidian black / steel-blue greatcoats, strong guns, weak melee (short baton only)
    t["swadian_sharpshooter"]["wp_expr"] = "wp_one_handed(75) | wp_two_handed(75) | wp_polearm(75) | wp_firearm(160)"
    t["swadian_sharpshooter"]["items"] = [
        "itm_swad_fusilier_greatcoat",
        "itm_swad_collegium_greatcoat",
        "itm_bw_sp_entenaii_uniform_officer_2",
        "itm_bw_sp_dominion_officer_helmet_gasmask",
        "itm_bw_sp_entenaii_helmet_3_gas",
        "itm_bw_sp_hazard_gloves",
        "itm_inns_pc_mlk_diving_boots",
        "itm_gothic_hv_witchhuntboots",
        "itm_swad_rifle_plasma",
        "itm_swad_arc_metford",
        "itm_swad_plasma_shotgun",
        "itm_swad_plasma_ammo",
        "itm_swad_baton_short",
    ]

    # T4-C Auxiliary Outrider: NO shield, light/medium uniform, light gasmask mounts, sabre + revolver
    t["swadian_man_at_arms"]["min_level"] = 17
    t["swadian_man_at_arms"]["min_riding"] = 4
    t["swadian_man_at_arms"]["guarantee"] = ["boots", "armor", "helmet", "gloves", "horse", "ranged"]
    t["swadian_man_at_arms"]["clear_guarantee"] = ["shield"]
    t["swadian_man_at_arms"]["wp_expr"] = "wp_one_handed(95) | wp_two_handed(85) | wp_polearm(85) | wp_firearm(105)"
    t["swadian_man_at_arms"]["items"] = [
        "itm_swad_gas_horse_3",
        "itm_swad_gas_horse_4",
        "itm_swad_trench_steed_1",
        "itm_bw_sp_union_uniform_cavalry",
        "itm_swad_fusilier_greatcoat",
        "itm_bw_sp_union_culsar_helmet_1",
        "itm_bw_sp_goggles_1",
        "itm_bw_sp_entenaii_gauntlets",
        "itm_inns_pc_mlk_diving_boots",
        "itm_gothic_hv_witchhuntboots",
        "itm_wf_m1862_sabre",
        "itm_swad_pistol_plasma",
        "itm_inns_be_sidearm_savage_revolver",
        "itm_swad_plasma_ammo",
    ]

    # T5-C Auxiliary Shock-Escort Chevalier: NO shield, NO 80/80 Kaiser plate, 145-175 HP mounts
    t["swadian_knight"]["min_level"] = 22
    t["swadian_knight"]["min_riding"] = 5
    t["swadian_knight"]["guarantee"] = ["boots", "armor", "helmet", "gloves", "horse", "ranged"]
    t["swadian_knight"]["clear_guarantee"] = ["shield"]
    t["swadian_knight"]["wp_expr"] = "wp_one_handed(115) | wp_two_handed(105) | wp_polearm(110) | wp_firearm(115)"
    t["swadian_knight"]["items"] = [
        "itm_swad_trench_steed_2",
        "itm_swad_plated_charger_steel",
        "itm_swad_plated_charger_black",
        "itm_swad_tank_steed_1",
        "itm_swad_armature_cuirass",
        "itm_bw_sp_union_uniform_cavalry",
        "itm_bw_sp_dominion_officer_helmet_gasmask",
        "itm_bw_sp_entenaii_helmet_lord_gas",
        "itm_bw_sp_vitzland_gauntlets",
        "itm_inns_pc_mlk_diving_boots",
        "itm_gothic_hv_witchhuntboots",
        "itm_swad_energy_lance_green",
        "itm_swad_electro_blade",
        "itm_swad_pistol_plasma_heavy",
        "itm_swad_plasma_ammo",
    ]

    with open(SPEC_JSON, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=2, ensure_ascii=False)
    print("Updated", SPEC_JSON)


def tune_troop_skills():
    """Calibrate Swadia cavalry to auxiliary skills/level & keep ranged melee vulnerable."""
    with open(TROOPS_PY, "r", encoding="utf-8") as f:
        text = f.read()

    repls = {
        "swadian_skirmisher": (
            "def_attrib|level(14)",
            "knows_common|knows_riding_2|knows_athletics_1",
        ),
        "swadian_crossbowman": (
            "def_attrib|level(19)",
            "knows_common|knows_riding_2|knows_ironflesh_1|knows_athletics_1",
        ),
        "swadian_sharpshooter": (
            "str_14 | agi_10 | int_4 | cha_4|level(24)",
            "knows_common|knows_power_draw_3|knows_ironflesh_1|knows_athletics_2",
        ),
        "swadian_man_at_arms": (
            "str_8 | agi_5 | int_4 | cha_4 | level(17)",
            "knows_common|knows_riding_4|knows_ironflesh_1|knows_power_strike_2",
        ),
        "swadian_knight": (
            "str_10 | agi_5 | int_4 | cha_4 | level(22)",
            "knows_common|knows_riding_5|knows_ironflesh_2|knows_power_strike_3",
        ),
    }

    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = re.match(r'\s*\["([^"]+)"', line)
        if m and m.group(1) in repls:
            tid = m.group(1)
            new_attr, new_knows = repls[tid]
            # The stats sit on the next line(s) before the face code ending '],'
            # In Swadia block each troop is 2 lines: header line i and body line i+1
            body = lines[i + 1]
            # Clean exact replacement via known pattern ],<attr>,<wp>,<knows>,<face1>,<face2>],
            body_m = re.match(r'^(\s*\[[^\]]*\],)([^,]+)(,\s*wp_[^,]+,)(knows_[^,]+)(,.*)$', body, re.S)
            if not body_m:
                raise RuntimeError(f"Unexpected troop format on {tid}: {body}")
            lines[i + 1] = f"{body_m.group(1)}{new_attr}{body_m.group(3)}{new_knows}{body_m.group(5)}"

    with open(TROOPS_PY, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print("Tuned Swadia skills/attributes in", TROOPS_PY)


def main():
    fix_victorian_clothing_trousers()
    update_brfs()
    write_items_py()
    update_spec_json()
    tune_troop_skills()


if __name__ == "__main__":
    main()
