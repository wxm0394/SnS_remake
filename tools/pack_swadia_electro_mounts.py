from pathlib import Path
#!/usr/bin/env python3
"""Pack green-arc electric weapons, riot gear & gas/armored steeds for Swadia overhaul.

Sources:
  - Barbed Wire (BW): plasma pistol/heavy/rifle, green blasterbolt ammo, batons, trench shield,
    tank_steed_1, trench_steed_1/2, entenaii_horse_3..5_gas, lightning_1 mesh + electric/plasma WAVs.
  - Paradigm Chronomancer (PC): plasma_cannon, plasma_shotgun, necro_blade_elven2,
    energy_lance_2_green, WPlatedCharger1/6/9/10 + plasma_blast.wav.

Outputs:
  - Resource/swadia_electro_mounts_mat.brf
  - Resource/swadia_electro_mounts_geo.brf
  - Sounds/*.wav (13 electric/plasma WAV files)
  - module_system/swadia_electro_mounts_items.py
  - module_system/module_items.py (spliced before ccoop_new_items_end)
  - module_system/module_sounds.py & module_particle_systems.py (isolated SWADIA markers)
  - module.ini (load_mod_resource entries)
  - tools/swadia_electro_mounts_manifest.json
"""

import json
import os
import re
import shutil
import struct
import sys

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

BW_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Barbed Wire"
PC_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Paradigm Chronomancer"

sys.path.insert(0, TOOLS_DIR)
from pack_innsmouth_gear import (
    build_brf,
    get_mesh_rig_and_tail,
    index_mod_brfs,
    load_core_shaders,
    md5_file,
    pack_tag,
    parse_item_kinds,
    safe_shader,
    scan_brf_file,
    sibling_bases,
)

TAG = "[SWAD/EL]"
PREFIX = "swad_"
OUTPUT_BRFS = ("swadia_electro_mounts_mat.brf", "swadia_electro_mounts_geo.brf")

# Sound WAV copies: (src_mod_dir, src_filename, dst_filename)
SOUND_COPIES = [
    (BW_DIR, "wpn_plasmapistol_fire_3d_01.wav", "swad_arc_pistol_01.wav"),
    (BW_DIR, "wpn_plasmapistol_fire_3d_02.wav", "swad_arc_pistol_02.wav"),
    (BW_DIR, "wpn_plasmarifle_fire_3d_01.wav", "swad_arc_rifle_01.wav"),
    (BW_DIR, "wpn_plasmarifle_fire_3d_02.wav", "swad_arc_rifle_02.wav"),
    (BW_DIR, "amb_electricarc_small_a_01.wav", "swad_arc_hum_01.wav"),
    (BW_DIR, "amb_electricarc_small_a_02.wav", "swad_arc_hum_02.wav"),
    (BW_DIR, "amb_electricarc_small_b_01.wav", "swad_arc_hum_03.wav"),
    (BW_DIR, "amb_electricarc_small_b_02.wav", "swad_arc_hum_04.wav"),
    (PC_DIR, "plasma_blast.wav", "swad_arc_cannon_01.wav"),
]

CUSTOM_SOUNDS_BLOCK = """# === BEGIN SWADIA ELECTRO SOUNDS ===
 ("swad_arc_pistol_fire", sf_priority_10|sf_vol_10, ["swad_arc_pistol_01.wav", "swad_arc_pistol_02.wav"]),
 ("swad_arc_rifle_fire", sf_priority_10|sf_vol_10, ["swad_arc_rifle_01.wav", "swad_arc_rifle_02.wav"]),
 ("swad_arc_cannon_fire", sf_priority_10|sf_vol_10, ["swad_arc_cannon_01.wav", "swad_arc_rifle_01.wav"]),
 ("swad_electric_hum", sf_priority_9|sf_vol_9, ["swad_arc_hum_01.wav", "swad_arc_hum_02.wav", "swad_arc_hum_03.wav", "swad_arc_hum_04.wav"]),
# === END SWADIA ELECTRO SOUNDS ===
"""

CUSTOM_PARTICLES_BLOCK = """    # === BEGIN SWADIA ELECTRO PARTICLES ===
    ("green_plasma_flare", psf_billboard_3d|psf_always_emit|psf_randomize_size, "prt_mesh_fire_1",
     28, 0.22, 0.25, 0.0, 12.0, 0.0,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.15), (0.6, 0.08),
     (0.0, 1.00), (0.6, 0.85),
     (0.0, 0.38), (0.6, 0.18),
     (0.0, 0.45), (1.0, 1.15),
     (0.04, 0.04, 0.02),
     (0.0, 3.5, 0.0),
     0.2,
     180.0,
     0.2,
    ),
    ("green_arc_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     220, 0.18, 1.5, 0.0, 0.0, 0.0,
     (0.0, 1.0), (1.0, 0.1),
     (0.0, 0.20), (1.0, 0.10),
     (0.0, 1.00), (1.0, 0.85),
     (0.0, 0.45), (1.0, 0.20),
     (0.0, 0.09), (1.0, 0.03),
     (0.14, 0.14, 0.14),
     (0.0, 14.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("green_lightning", psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_lightning_1",
     12, 0.24, 0.0, 0.0, 0.0, 0.0,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.25), (1.0, 0.12),
     (0.0, 1.00), (1.0, 0.85),
     (0.0, 0.48), (1.0, 0.22),
     (0.0, 0.95), (1.0, 1.40),
     (0.10, 0.10, 0.10),
     (0.0, 2.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    # === END SWADIA ELECTRO PARTICLES ===
"""

TRIG_PISTOL_ARC = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_swad_arc_pistol_fire"),'
    '(position_move_x, pos1, 14),(position_move_y, pos1, 40),'
    '(particle_system_burst, "psys_green_plasma_flare", pos1, 15),'
    '(particle_system_burst, "psys_green_arc_sparks", pos1, 18)'
    '])]'
)

TRIG_RIFLE_ARC = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_swad_arc_rifle_fire"),'
    '(position_move_y, pos1, 78),'
    '(particle_system_burst, "psys_green_plasma_flare", pos1, 20),'
    '(particle_system_burst, "psys_green_arc_sparks", pos1, 24),'
    '(particle_system_burst, "psys_green_lightning", pos1, 4)'
    '])]'
)

TRIG_CANNON_ARC = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_swad_arc_cannon_fire"),'
    '(position_move_y, pos1, 88),'
    '(particle_system_burst, "psys_green_plasma_flare", pos1, 32),'
    '(particle_system_burst, "psys_green_arc_sparks", pos1, 36),'
    '(particle_system_burst, "psys_green_lightning", pos1, 8)'
    '])]'
)

TRIG_MELEE_SHOCK = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_swad_electric_hum"),'
    '(position_move_y, pos1, 55),'
    '(particle_system_burst, "psys_green_arc_sparks", pos1, 10),'
    '(particle_system_burst, "psys_green_lightning", pos1, 2)'
    '])]'
)


def main():
    core_shaders = load_core_shaders()

    common_res = {"texture": set(), "material": set(), "mesh": set()}
    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in sorted(os.listdir(os.path.join(GAME_DIR, "CommonRes"))):
        if fn.lower().endswith(".brf"):
            sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
            for k in common_res:
                common_res[k].update(sc[k].keys())
    for fn in sorted(os.listdir(os.path.join(LAB_DIR, "Resource"))):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            sc = scan_brf_file(os.path.join(LAB_DIR, "Resource", fn), store_raw=False)
            for k in lab_existing:
                lab_existing[k].update(sc[k].keys())

    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    os.makedirs(lab_tex_dir, exist_ok=True)
    dds_files_low = {
        fn.lower(): fn
        for fn in sorted(os.listdir(lab_tex_dir))
        if fn.lower().endswith(".dds")
    }
    root_dds_low = {
        fn.lower(): fn
        for fn in os.listdir(os.path.join(GAME_DIR, "Textures"))
        if fn.lower().endswith(".dds")
    }
    dds_md5_cache = {}

    def get_lab_dds_md5(low_key):
        if low_key not in dds_md5_cache:
            fn = dds_files_low[low_key]
            dds_md5_cache[low_key] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))
        return dds_md5_cache[low_key]

    tex_raws = []
    seen_tex_names = set()
    mat_raws = []
    seen_mat_names = set()
    mesh_raws = []
    seen_mesh_names = set()
    shader_rewrites = {}

    sources = {
        "bw": {
            "dir": BW_DIR,
            "brf": index_mod_brfs(BW_DIR),
            "dds": {f.lower(): f for f in os.listdir(os.path.join(BW_DIR, "Textures")) if f.lower().endswith(".dds")},
            "itms": parse_item_kinds(os.path.join(BW_DIR, "item_kinds1.txt")),
        },
        "pc": {
            "dir": PC_DIR,
            "brf": index_mod_brfs(PC_DIR),
            "dds": {f.lower(): f for f in os.listdir(os.path.join(PC_DIR, "Textures")) if f.lower().endswith(".dds")},
            "itms": parse_item_kinds(os.path.join(PC_DIR, "item_kinds1.txt")),
        },
    }

    mesh_rename = {}  # (src_key, orig_base) -> new_base
    mat_rename = {}   # (src_key, orig_mat, is_rigged) -> new_mat
    tex_rename = {}   # (src_key, tref) -> mat_tex_ref

    def ensure_tex(src_key, tref, allow_missing=False):
        if not tref or tref.lower() in ("none", "invisible"):
            if tref and tref.lower() == "invisible" and not allow_missing:
                return "none"
            return "none"
        ckey = (src_key, tref)
        if ckey in tex_rename:
            return tex_rename[ckey]

        src = sources[src_key]
        brf_idx, _ = src["brf"]
        mod_tex_dir = os.path.join(src["dir"], "Textures")
        mod_dds_low = src["dds"]
        mod_tex_low = {k.lower(): k for k in brf_idx["texture"]}

        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in brf_idx["texture"]:
                cand = probe
                break
            if probe.lower() in mod_tex_low:
                cand = mod_tex_low[probe.lower()]
                break
        if cand is None:
            base_probe = tref[:-4].lower() if tref.lower().endswith(".dds") else tref.lower()
            dds_probe = base_probe + ".dds"
            if dds_probe in mod_dds_low:
                cand = base_probe
            elif tref in common_res["texture"] or (tref + ".dds") in common_res["texture"] or dds_probe in root_dds_low:
                tex_rename[ckey] = tref
                return tref
            elif allow_missing:
                print(f"  [WARN] ({src_key}) Clearing missing secondary texture {tref!r} -> 'none'")
                tex_rename[ckey] = "none"
                return "none"
            else:
                raise RuntimeError(f"[{TAG}] ({src_key}) Unresolved texture {tref!r}")

        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds_name = base_dds if os.path.isfile(os.path.join(mod_tex_dir, base_dds)) else mod_dds_low.get(base_dds.lower())
        if not src_dds_name:
            if base_dds in common_res["texture"] or tref in common_res["texture"] or base_dds.lower() in root_dds_low:
                tex_rename[ckey] = tref
                return tref
            if allow_missing:
                print(f"  [WARN] ({src_key}) Clearing missing secondary DDS {base_dds!r} -> 'none'")
                tex_rename[ckey] = "none"
                return "none"
            raise RuntimeError(f"[{TAG}] ({src_key}) Missing DDS {base_dds!r}")

        src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
        src_md5 = md5_file(src_dds_path)

        final_dds_name = base_dds
        final_tex_tag = cand
        need_copy = True

        if base_dds.lower() in dds_files_low:
            existing_fn, existing_md5 = get_lab_dds_md5(base_dds.lower())
            if existing_md5 == src_md5 and existing_fn == base_dds:
                need_copy = False
            else:
                stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                final_tex_tag = PREFIX + stem + ".dds"
                final_dds_name = final_tex_tag
        elif cand in common_res["texture"] or cand in lab_existing["texture"]:
            stem = cand[:-4] if cand.lower().endswith(".dds") else cand
            final_tex_tag = PREFIX + stem + ".dds"
            final_dds_name = final_tex_tag

        if need_copy:
            dst_path = os.path.join(lab_tex_dir, final_dds_name)
            shutil.copy2(src_dds_path, dst_path)
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, src_md5)

        if final_tex_tag not in seen_tex_names and final_tex_tag not in common_res["texture"] and final_tex_tag not in lab_existing["texture"]:
            tflags = brf_idx["texture"][cand][1] if cand in brf_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex_names.add(final_tex_tag)

        if final_tex_tag != cand:
            mat_tex_ref = final_tex_tag
        else:
            mat_tex_ref = cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand
        tex_rename[ckey] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(src_key, orig_mat, is_rigged, has_tangent, force_static_particle=False):
        key = (src_key, orig_mat, bool(is_rigged))
        if key in mat_rename:
            return mat_rename[key]
        brf_idx, _ = sources[src_key]["brf"]
        if orig_mat not in brf_idx["material"]:
            if orig_mat in common_res["material"] or orig_mat in lab_existing["material"]:
                mat_rename[key] = orig_mat
                return orig_mat
            raise RuntimeError(f"[{TAG}] ({src_key}) Missing material {orig_mat!r}")
        minfo = dict(brf_idx["material"][orig_mat])
        da = ensure_tex(src_key, minfo["da"], allow_missing=False)
        db = ensure_tex(src_key, minfo["db"], allow_missing=True)
        bu = ensure_tex(src_key, minfo["bu"], allow_missing=True)
        en = ensure_tex(src_key, minfo["en"], allow_missing=True)
        sp = ensure_tex(src_key, minfo["sp"], allow_missing=True)
        minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"] = da, db, bu, en, sp

        other_key = (src_key, orig_mat, not bool(is_rigged))
        base_mat_name = PREFIX + orig_mat
        if other_key in mat_rename or base_mat_name in seen_mat_names or base_mat_name in lab_existing["material"]:
            new_mat = base_mat_name + ("_rig" if is_rigged else "_stat")
            if new_mat in seen_mat_names:
                new_mat = f"{PREFIX}{src_key}_{orig_mat}_{'rig' if is_rigged else 'stat'}"
        else:
            new_mat = base_mat_name

        if force_static_particle and minfo["shader"] in core_shaders:
            new_sh = minfo["shader"]
        else:
            new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
            has_bu = bool(bu and bu.lower() != "none")
            has_sp = bool(sp and sp.lower() != "none")
            if is_rigged and "skin" not in new_sh:
                if has_bu and has_tangent:
                    new_sh = "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
                else:
                    new_sh = "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
            elif (not is_rigged) and ("_skin" in new_sh or new_sh.startswith("skin_")) and ("noskin" not in new_sh):
                if has_bu and has_tangent:
                    new_sh = "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
                else:
                    new_sh = "specular_shader" if has_sp else "standart_shader_nobump_nospec"

        if new_sh != minfo["shader"]:
            rk = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[rk] = shader_rewrites.get(rk, 0) + 1
        if new_mat not in seen_mat_names:
            rec = bytearray()
            rec.extend(pack_tag(new_mat))
            rec.extend(struct.pack("<I", minfo["flags"]))
            rec.extend(pack_tag(new_sh))
            for tf in (da, db, bu, en, sp):
                rec.extend(pack_tag(tf))
            rec.extend(minfo["tail16"])
            mat_raws.append(bytes(rec))
            seen_mat_names.add(new_mat)
        mat_rename[key] = new_mat
        return new_mat

    def ensure_mesh(src_key, orig_base, force_static_particle=False):
        if orig_base == "0":
            return "0"
        ckey = (src_key, orig_base)
        if ckey in mesh_rename:
            return mesh_rename[ckey]
        brf_idx, mesh_by_base = sources[src_key]["brf"]
        if orig_base not in brf_idx["mesh"]:
            raise RuntimeError(f"[{TAG}] ({src_key}) Missing mesh {orig_base!r}")

        new_base = PREFIX + orig_base
        bases_to_pack = [sb for sb in sibling_bases(orig_base) if sb in brf_idx["mesh"] or sb in mesh_by_base]
        for sb in bases_to_pack:
            new_sb = PREFIX + sb
            sub_names = sorted(mesh_by_base.get(sb, {sb}))
            for sm in sub_names:
                suffix = sm[len(sb):]
                new_sm = new_sb + suffix
                minfo = brf_idx["mesh"][sm]
                _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
                new_mat = ensure_material(src_key, orig_mat, is_rigged, minfo["has_tangent"], force_static_particle=force_static_particle)
                if new_sm not in seen_mesh_names:
                    rec = bytearray()
                    rec.extend(pack_tag(new_sm))
                    rec.extend(struct.pack("<I", mflags))
                    rec.extend(pack_tag(new_mat))
                    rec.extend(tail)
                    mesh_raws.append(bytes(rec))
                    seen_mesh_names.add(new_sm)
            mesh_rename[(src_key, sb)] = new_sb
        return new_base

    # Pack custom particle mesh first: BW lightning_1 -> swad_lightning_1
    ensure_mesh("bw", "lightning_1", force_static_particle=True)

    # Item definitions: clean stats aligned to Warband Lab balance + green arc FX
    # Using native header_items / header_triggers expressions directly for clarity and auditability.
    item_specs = [
        # 1. Green-Arc Ranged Weapons & Capacitors
        {
            "src": "bw", "id": "swad_pistol_plasma", "name": f"{TAG} Experimental Arc Pistol",
            "meshes": [("pistol_plasma", 0)],
            "iflags": "itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield",
            "cap": "itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right",
            "price": 1850,
            "stats": "weight(1.5)|abundance(40)|difficulty(0)|hit_points(50)|spd_rtng(58)|shoot_speed(155)|max_ammo(8)|thrust_damage(48, pierce)|accuracy(86)",
            "imods": "imodbits_crossbow", "trig": TRIG_PISTOL_ARC, "orig": "itm_pistol_plasma",
        },
        {
            "src": "bw", "id": "swad_pistol_plasma_heavy", "name": f"{TAG} Heavy Experimental Arc Pistol",
            "meshes": [("pistol_plasma_heavy", 0)],
            "iflags": "itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield",
            "cap": "itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right",
            "price": 2650,
            "stats": "weight(2.5)|abundance(25)|difficulty(0)|hit_points(50)|spd_rtng(48)|shoot_speed(160)|max_ammo(6)|thrust_damage(62, pierce)|accuracy(82)",
            "imods": "imodbits_crossbow", "trig": TRIG_PISTOL_ARC, "orig": "itm_pistol_plasma_heavy",
        },
        {
            "src": "bw", "id": "swad_rifle_plasma", "name": f"{TAG} Experimental Arc Rifle",
            "meshes": [("rifle_plasma", 0)],
            "iflags": "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
            "cap": "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back",
            "price": 4200,
            "stats": "weight(3.8)|abundance(20)|difficulty(0)|hit_points(60)|spd_rtng(44)|shoot_speed(165)|max_ammo(10)|thrust_damage(78, pierce)|accuracy(88)",
            "imods": "imodbits_crossbow", "trig": TRIG_RIFLE_ARC, "orig": "itm_rifle_plasma",
        },
        {
            "src": "pc", "id": "swad_plasma_shotgun", "name": f"{TAG} High-Voltage Arc Blunderbuss",
            "meshes": [("plasma_shotgun", 0), ("plasma_shotgun_inv", "ixmesh_inventory")],
            "iflags": "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
            "cap": "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back",
            "price": 3800,
            "stats": "weight(5.0)|abundance(20)|difficulty(10)|hit_points(60)|spd_rtng(42)|shoot_speed(150)|max_ammo(4)|thrust_damage(70, pierce)|accuracy(74)",
            "imods": "imodbits_crossbow", "trig": TRIG_RIFLE_ARC, "orig": "itm_plasma_shotgun",
        },
        {
            "src": "pc", "id": "swad_plasma_cannon", "name": f"{TAG} Heavy Tesla Capacitor Cannon",
            "meshes": [("plasma_cannon", 0)],
            "iflags": "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
            "cap": "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back",
            "price": 7500,
            "stats": "weight(10.0)|abundance(10)|difficulty(14)|hit_points(80)|spd_rtng(36)|shoot_speed(165)|max_ammo(6)|thrust_damage(95, pierce)|accuracy(82)",
            "imods": "imodbits_crossbow", "trig": TRIG_CANNON_ARC, "orig": "itm_techno_plasma_cannon",
        },
        {
            "src": "bw", "id": "swad_plasma_ammo", "name": f"{TAG} Green Arc Capacitor Cells",
            "meshes": [
                ("magazines_1", 0),
                ("swy_blasterbolt_green_alpha", "ixmesh_flying_ammo"),
                ("magazines_1", "ixmesh_inventory"),
                ("magazines_1", "ixmesh_carry"),
            ],
            "iflags": "itp_type_bullets|itp_merchandise|itp_can_penetrate_shield",
            "cap": "0",
            "price": 650,
            "stats": "weight(2.0)|abundance(60)|weapon_length(3)|max_ammo(45)|thrust_damage(5, pierce)",
            "imods": "imodbits_missile", "trig": None, "orig": "itm_plasma_ammo",
        },

        # 2. Batons, Riot Shield, Electro-Sword & Green Energy Lance
        {
            "src": "bw", "id": "swad_baton_short", "name": f"{TAG} Constable Short Baton",
            "meshes": [("baton_2", 0)],
            "iflags": "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_wooden_parry",
            "cap": "itc_scimitar|itcf_carry_mace_left_hip",
            "price": 120,
            "stats": "weight(1.8)|abundance(100)|difficulty(0)|hit_points(100)|spd_rtng(98)|weapon_length(69)|swing_damage(26, blunt)|thrust_damage(16, blunt)",
            "imods": "imodbits_mace", "trig": None, "orig": "itm_baton_2",
        },
        {
            "src": "bw", "id": "swad_baton_heavy", "name": f"{TAG} Ironbound Riot Baton",
            "meshes": [("baton_1", 0)],
            "iflags": "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_crush_through",
            "cap": "itc_scimitar|itcf_carry_mace_left_hip",
            "price": 280,
            "stats": "weight(2.8)|abundance(80)|difficulty(8)|hit_points(120)|spd_rtng(94)|weapon_length(95)|swing_damage(34, blunt)|thrust_damage(20, blunt)",
            "imods": "imodbits_mace", "trig": None, "orig": "itm_baton_1",
        },
        {
            "src": "bw", "id": "swad_baton_shock", "name": f"{TAG} Insulated Shock Baton",
            "meshes": [("baton_3", 0)],
            "iflags": "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_crush_through",
            "cap": "itc_longsword|itcf_carry_mace_left_hip",
            "price": 950,
            "stats": "weight(3.2)|abundance(40)|difficulty(10)|hit_points(120)|spd_rtng(95)|weapon_length(91)|swing_damage(42, blunt)|thrust_damage(24, blunt)",
            "imods": "imodbits_mace", "trig": TRIG_MELEE_SHOCK, "orig": "itm_baton_3",
        },
        {
            "src": "bw", "id": "swad_riot_shield", "name": f"{TAG} Trench Steel Riot Shield",
            "meshes": [("bal_shield_1", 0)],
            "iflags": "itp_type_shield|itp_merchandise",
            "cap": "itcf_carry_kite_shield",
            "price": 580,
            "stats": "weight(4.5)|abundance(80)|difficulty(0)|hit_points(520)|body_armor(14)|spd_rtng(80)|shield_width(48)|shield_height(90)",
            "imods": "imodbits_shield", "trig": None, "orig": "itm_bal_shield_1",
        },
        {
            "src": "pc", "id": "swad_electro_blade", "name": f"{TAG} High-Voltage Guard Sabre",
            "meshes": [("necro_blade_elven2", 0)],
            "iflags": "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary|itp_bonus_against_shield",
            "cap": "itc_longsword|itcf_carry_sword_left_hip",
            "price": 2400,
            "stats": "weight(2.2)|abundance(25)|difficulty(10)|hit_points(140)|spd_rtng(100)|weapon_length(106)|swing_damage(40, cut)|thrust_damage(32, pierce)",
            "imods": "imodbits_sword_high", "trig": TRIG_MELEE_SHOCK, "orig": "itm_necro_electro_blade",
        },
        {
            "src": "pc", "id": "swad_energy_lance_green", "name": f"{TAG} Green Arc Capacitor Lance",
            "meshes": [("energy_lance_2_green", 0)],
            "iflags": "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_couchable",
            "cap": "itc_greatlance|itcf_carry_spear",
            "price": 3200,
            "stats": "weight(4.5)|abundance(20)|difficulty(10)|hit_points(120)|spd_rtng(88)|weapon_length(195)|thrust_damage(44, pierce)|swing_damage(26, blunt)",
            "imods": "imodbits_polearm", "trig": TRIG_MELEE_SHOCK, "orig": "itm_necro_energy_lance_2_green_alt",
        },

        # 3. Gas-Mask & Mechanical/Armored Cavalry Mounts (22-28 bone standard skel_horse rigs)
        {
            "src": "bw", "id": "swad_gas_horse_3", "name": f"{TAG} Gasmask Bay Courser",
            "meshes": [("entenaii_horse_3_gas", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 950,
            "stats": "weight(0)|abundance(40)|difficulty(2)|body_armor(20)|hit_points(125)|horse_speed(44)|horse_maneuver(42)|horse_charge(14)|horse_scale(100)",
            "imods": "imodbits_horse_basic", "trig": None, "orig": "itm_entenaii_horse_3_gas",
        },
        {
            "src": "bw", "id": "swad_gas_horse_4", "name": f"{TAG} Gasmask Sorrel Charger",
            "meshes": [("entenaii_horse_4_gas", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 1350,
            "stats": "weight(0)|abundance(30)|difficulty(3)|body_armor(24)|hit_points(135)|horse_speed(45)|horse_maneuver(43)|horse_charge(16)|horse_scale(100)",
            "imods": "imodbits_horse_basic", "trig": None, "orig": "itm_entenaii_horse_4_gas",
        },
        {
            "src": "bw", "id": "swad_gas_horse_5", "name": f"{TAG} Gasmask Imperial Courser",
            "meshes": [("entenaii_horse_5_gas", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 1850,
            "stats": "weight(0)|abundance(25)|difficulty(4)|body_armor(28)|hit_points(145)|horse_speed(46)|horse_maneuver(47)|horse_charge(18)|horse_scale(100)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_entenaii_horse_5_gas",
        },
        {
            "src": "bw", "id": "swad_trench_steed_1", "name": f"{TAG} Trench Armored Hunter",
            "meshes": [("trench_steed_1", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 2400,
            "stats": "weight(0)|abundance(20)|difficulty(3)|body_armor(36)|hit_points(170)|horse_speed(40)|horse_maneuver(38)|horse_charge(25)|horse_scale(100)",
            "imods": "imodbits_horse_basic", "trig": None, "orig": "itm_trench_steed_1",
        },
        {
            "src": "bw", "id": "swad_trench_steed_2", "name": f"{TAG} Heavy Ironclad Trench Steed",
            "meshes": [("trench_steed_2", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 4600,
            "stats": "weight(0)|abundance(15)|difficulty(4)|body_armor(55)|hit_points(260)|horse_speed(36)|horse_maneuver(36)|horse_charge(32)|horse_scale(102)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_trench_steed_2",
        },
        {
            "src": "bw", "id": "swad_tank_steed_1", "name": f"{TAG} Steam-Clockwork Tank Steed",
            "meshes": [("tank_steed_1", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 9200,
            "stats": "weight(0)|abundance(8)|difficulty(5)|body_armor(85)|hit_points(340)|horse_speed(32)|horse_maneuver(30)|horse_charge(48)|horse_scale(104)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_tank_steed_1",
        },
        {
            "src": "pc", "id": "swad_plated_charger_steel", "name": f"{TAG} Steel Plated Grid Charger",
            "meshes": [("WPlatedCharger6", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 3800,
            "stats": "weight(0)|abundance(15)|difficulty(4)|body_armor(50)|hit_points(220)|horse_speed(38)|horse_maneuver(36)|horse_charge(30)|horse_scale(104)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_steel_weimear_plated_charger",
        },
        {
            "src": "pc", "id": "swad_plated_charger_black", "name": f"{TAG} Black Iron Dynamo Charger",
            "meshes": [("WPlatedCharger9", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 5600,
            "stats": "weight(0)|abundance(12)|difficulty(4)|body_armor(58)|hit_points(270)|horse_speed(40)|horse_maneuver(42)|horse_charge(36)|horse_scale(108)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_black_weimear_armored_horse",
        },
        {
            "src": "pc", "id": "swad_plated_charger_panzer", "name": f"{TAG} Valdemar Heavy Panzer Charger",
            "meshes": [("WPlatedCharger1", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 8400,
            "stats": "weight(0)|abundance(8)|difficulty(5)|body_armor(78)|hit_points(310)|horse_speed(36)|horse_maneuver(38)|horse_charge(44)|horse_scale(106)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_panzer_charger_weimear",
        },
        {
            "src": "pc", "id": "swad_plated_charger_gold", "name": f"{TAG} Guildmaster Brass-Plated Charger",
            "meshes": [("WPlatedCharger10", 0)],
            "iflags": "itp_type_horse|itp_merchandise",
            "cap": "0",
            "price": 7600,
            "stats": "weight(0)|abundance(10)|difficulty(5)|body_armor(68)|hit_points(300)|horse_speed(39)|horse_maneuver(42)|horse_charge(40)|horse_scale(112)",
            "imods": "imodbits_horse_good", "trig": None, "orig": "itm_weimear_deithwen_nashornhorse",
        },
    ]

    # Resolve original meshes cleanly: bal_shield_1 item actually uses 'trench_tower_shield' in BW item_kinds1
    manifest_entries = []
    generated_lines = [
        "# Auto-generated by tools/pack_swadia_electro_mounts.py",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "imodbits_missile = imodbit_bent | imodbit_large_bag",
        "imodbits_crossbow = imodbit_cracked | imodbit_bent | imodbit_masterwork",
        "imodbits_mace = imodbit_rusty | imodbit_chipped | imodbit_heavy",
        "imodbits_shield = imodbit_cracked | imodbit_battered | imodbit_thick | imodbit_reinforced",
        "imodbits_sword_high = imodbit_rusty | imodbit_chipped | imodbit_balanced | imodbit_tempered | imodbit_masterwork",
        "imodbits_polearm = imodbit_cracked | imodbit_bent | imodbit_balanced",
        "imodbits_horse_basic = imodbit_swaybacked | imodbit_lame | imodbit_spirited | imodbit_heavy | imodbit_stubborn",
        "imodbits_horse_good = imodbit_spirited | imodbit_heavy",
        "",
        "SWADIA_ELECTRO_MOUNTS_ITEMS = [",
    ]

    for spec in item_specs:
        src_key = spec["src"]
        orig_info = sources[src_key]["itms"].get(spec["orig"])
        # Use explicit meshes if defined, else fall back to item_kinds1 mesh list
        packed_meshes = []
        for mname, mbits in spec["meshes"]:
            if spec["orig"] == "itm_bal_shield_1" and orig_info:
                mname = orig_info["meshes"][0][0]
            new_m = ensure_mesh(src_key, mname)
            packed_meshes.append((new_m, mbits))
        mesh_str = ", ".join(f'("{m}", {b if isinstance(b, int) else b})' for m, b in packed_meshes)
        trig_part = f", {spec['trig']}" if spec["trig"] else ""
        generated_lines.append(
            f'  ["{spec["id"]}", {spec["name"]!r}, [{mesh_str}], '
            f'{spec["iflags"]}, {spec["cap"]}, {spec["price"]}, '
            f'{spec["stats"]}, {spec["imods"]}{trig_part}],'
        )
        manifest_entries.append({
            "source_mod": f"{TAG} ({src_key.upper()})",
            "orig_itm": spec["orig"],
            "new_itm": "itm_" + spec["id"],
            "display_name": spec["name"],
            "meshes": [m for m, _ in packed_meshes],
        })

    generated_lines.append("]")
    generated_lines.append("")

    # 1. Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # 2. Copy Sounds & update module.ini + module_sounds.py + module_particle_systems.py
    sounds_dir = os.path.join(LAB_DIR, "Sounds")
    os.makedirs(sounds_dir, exist_ok=True)
    copied_wavs = 0
    for src_mod_dir, src_fn, dst_fn in SOUND_COPIES:
        src_p = os.path.join(src_mod_dir, "Sounds", src_fn)
        dst_p = os.path.join(sounds_dir, dst_fn)
        assert os.path.isfile(src_p), f"Missing sound file: {src_p}"
        if not os.path.isfile(dst_p) or md5_file(src_p) != md5_file(dst_p):
            shutil.copy2(src_p, dst_p)
            copied_wavs += 1

    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini_txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    ini_txt = re.sub(r"^scan_module_sounds\s*=\s*0", "scan_module_sounds = 1", ini_txt, flags=re.M)
    if "load_mod_resource = swadia_electro_mounts_mat" not in ini_txt:
        anchor = "load_mod_resource = bw_steampunk_gear_geo"
        assert anchor in ini_txt
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = swadia_electro_mounts_mat\nload_mod_resource = swadia_electro_mounts_geo",
            1,
        )
    with open(ini_path, "w", encoding="utf-8") as f:
        f.write(ini_txt)

    snd_py = os.path.join(MS_DIR, "module_sounds.py")
    stxt = open(snd_py, "r", encoding="utf-8", errors="ignore").read()
    stxt = re.sub(r"# === BEGIN SWADIA ELECTRO SOUNDS ===.*?# === END SWADIA ELECTRO SOUNDS ===\n?", "", stxt, flags=re.S)
    snd_anchor = ' ("sounds_end", sf_2d|sf_priority_10|sf_vol_10, ["enemy_scored_a_point.ogg"]),'
    assert snd_anchor in stxt
    stxt = stxt.replace(snd_anchor, CUSTOM_SOUNDS_BLOCK + snd_anchor, 1)
    with open(snd_py, "w", encoding="utf-8") as f:
        f.write(stxt)

    psys_py = os.path.join(MS_DIR, "module_particle_systems.py")
    ptxt = open(psys_py, "r", encoding="utf-8", errors="ignore").read()
    ptxt = re.sub(r"\s*# === BEGIN SWADIA ELECTRO PARTICLES ===.*?# === END SWADIA ELECTRO PARTICLES ===\n?", "\n", ptxt, flags=re.S)
    idx_end = ptxt.rfind("]")
    assert idx_end > 0
    ptxt = ptxt[:idx_end] + CUSTOM_PARTICLES_BLOCK + "]\n"
    with open(psys_py, "w", encoding="utf-8") as f:
        f.write(ptxt)

    # 3. Write swadia_electro_mounts_items.py & wire into module_items.py
    py_path = os.path.join(MS_DIR, "swadia_electro_mounts_items.py")
    with open(py_path, "w", encoding="utf-8") as f:
        f.write("\n".join(generated_lines))

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN SWADIA ELECTRO MOUNTS IMPORT ==="
    end_mk = "# === END SWADIA ELECTRO MOUNTS IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?", "", mi, flags=re.DOTALL)
    if "from swadia_electro_mounts_items import SWADIA_ELECTRO_MOUNTS_ITEMS" not in mi:
        mi = "from swadia_electro_mounts_items import SWADIA_ELECTRO_MOUNTS_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + SWADIA_ELECTRO_MOUNTS_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi)

    # 4. Write manifest JSON
    man_path = os.path.join(TOOLS_DIR, "swadia_electro_mounts_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
            "copied_wavs": copied_wavs,
        },
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("=== Swadia Electro & Mounts Pack Done ===")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
