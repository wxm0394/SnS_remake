from pathlib import Path
#!/usr/bin/env python3
"""
Barbed Wire Steampunk, Gas-Mask Knight, Automaton & Inquisitor Soldier Gear Packer for SnS_remake.

Extracts 212 curated, deduplicated steampunk/dieselpunk soldier gear items from Barbed Wire
(tag: [BW/SP], prefix: bw_sp_), excluding diving suits and zombies/ghouls/mutants:
  - Automatons, Powerfist & Engineer Gear (6)
  - Entenaii Empire Gothic Plate + Gas-Mask Helmets, Sun/Emperor Armor & Coats (25)
  - Entenaii Dominion Trench/Raider/Officer Gas-Mask Helmets & Armor (17)
  - Vitzland Territories Gothic Salets, Landsknecht, Pickelhaubes & Kaiser Plate (29)
  - Molvat-Berchav Union Shanna Gas-Mask Helmets, Sturmhaubes, Tzar & Cuirassiers (33)
  - Trezzo Republic Servo-Spider Cavalry Uniform, Slit-Visor Helmets & Doge Armor (28)
  - Theocracy of Throd, Ashmaker & Inquisitor Gear (53)
  - Steampunk / Industrial Weapons & Heavy Ordnance (21)

Outputs:
  - Resource/bw_steampunk_gear_mat.brf (textures + Linux OpenGL-safe materials, split static vs rigged)
  - Resource/bw_steampunk_gear_geo.brf (prefixed meshes + LOD/L-R siblings)
  - Textures/<matched>.dds
  - module_system/bw_steampunk_gear_items.py (BW_STEAMPUNK_GEAR_ITEMS)
  - tools/bw_steampunk_gear_manifest.json
"""
import hashlib
import json
import os
import re
import shutil
import struct
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
BW_DIR = os.path.join(GAME_DIR, "Modules", "Barbed Wire")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from pack_innsmouth_gear import (
    encode_stats_expr,
    get_mesh_rig_and_tail,
    index_mod_brfs,
    load_core_shaders,
    md5_file,
    parse_item_kinds,
    safe_shader,
    sibling_bases,
)

TAG = "[BW/SP]"
PREFIX = "bw_sp_"
OUTPUT_BRFS = ("bw_steampunk_gear_mat.brf", "bw_steampunk_gear_geo.brf")

BW_STEAMPUNK_ITEMS = [
    # 1. Automatons, Powerfist & Engineer / Hazard Gear (6)
    "itm_entenaii_automaton_body",
    "itm_entenaii_automaton_heavy_body",
    "itm_powerfist",
    "itm_mechanic_red",
    "itm_hazard_gloves",
    "itm_doctor",

    # 2. Entenaii Empire (Gothic Plate + Gas-Mask Helmets, Sun/Emperor Armor, Greatcoats) (25)
    "itm_entenaii_gasmask",
    "itm_entenaii_helmet",
    "itm_entenaii_helmet_2",
    "itm_entenaii_helmet_3",
    "itm_entenaii_helmet_3_full",
    "itm_entenaii_helmet_4",
    "itm_entenaii_helmet_5",
    "itm_entenaii_helmet_5_open",
    "itm_entenaii_helmet_lord",
    "itm_entenaii_helmet_lord_full",
    "itm_entenaii_helmet_gas",
    "itm_entenaii_helmet_2_gas",
    "itm_entenaii_helmet_3_gas",
    "itm_entenaii_helmet_lord_gas",
    "itm_entenaii_helmet_emperor",
    "itm_entenaii_uniform_officer",
    "itm_entenaii_uniform_officer_2",
    "itm_entenaii_uniform_noble",
    "itm_entenaii_armour",
    "itm_entenaii_armour_officer",
    "itm_entenaii_sun_armour",
    "itm_entenaii_armour_emperor",
    "itm_entenaii_gauntlets",
    "itm_extra_armour_entenaii",
    "itm_extra_armour_entenaii_special",

    # 3. Entenaii Dominion (Raider/Trench/Officer Gas-Mask Helmets & Militia/Officer Armor) (17)
    "itm_dominion_gasmask",
    "itm_dominion_recruit_helmet",
    "itm_dominion_infantry_helmet",
    "itm_dominion_sergeant_helmet",
    "itm_dominion_raider_helmet",
    "itm_dominion_raider_helmet_gasmask",
    "itm_dominion_trench_helmet",
    "itm_dominion_trench_helmet_veiled",
    "itm_dominion_cavalry_helmet",
    "itm_dominion_officer_helmet",
    "itm_dominion_officer_helmet_gasmask",
    "itm_dominion_castle_guard_helmet",
    "itm_dominion_armour",
    "itm_dominion_armour_officer",
    "itm_dominion_armour_governer_general",
    "itm_dominion_gauntlets",
    "itm_extra_armour_dominion",

    # 4. Vitzland Territories (Gothic Salets, Landsknecht, Pickelhaubes & Kaiser Plate) (29)
    "itm_vitzland_pickelhaube",
    "itm_vitzland_pickelhaube_1",
    "itm_vitzland_pickelhaube_2",
    "itm_vitzland_pickelhaube_3",
    "itm_vitzland_pickelhaube_4",
    "itm_vitzland_pickelhaube_snake",
    "itm_vitzland_helmet",
    "itm_vitzland_helmet_2",
    "itm_vitzland_salet_1",
    "itm_vitzland_salet_2",
    "itm_vitzland_salet_3",
    "itm_vitzland_salet_heavy",
    "itm_vitzland_salet_heavy_2",
    "itm_vitzland_salet_guard",
    "itm_vitzland_salet_guard_2",
    "itm_vitzland_salet_ubersto",
    "itm_vitzland_salet_ubersto_2",
    "itm_vitzland_salet_nolte",
    "itm_vitzland_kaiser_salet",
    "itm_vitzland_helmet_landansquet_1",
    "itm_vitzland_helmet_landansquet_2",
    "itm_vitzland_helmet_landansquet_3",
    "itm_vitzland_armour",
    "itm_vitzland_armour_officer",
    "itm_vitzland_armour_cavalry",
    "itm_vitzland_armour_kaiser",
    "itm_vitzland_gauntlets",
    "itm_extra_armour_vitzland_1",
    "itm_extra_armour_vitzland_2",

    # 5. Molvat-Berchav Union (Shanna Gas-Mask Helmets, Sturmhaubes, Tzar & Cuirassiers) (33)
    "itm_union_shanna_w_gasmask_1",
    "itm_union_shanna_w_gasmask_2",
    "itm_union_young_culsar_helmet_1",
    "itm_union_young_culsar_helmet_2",
    "itm_union_culsar_helmet_1",
    "itm_union_culsar_helmet_2",
    "itm_union_culsar_helmet_3",
    "itm_union_culsar_helmet_4",
    "itm_union_veteran_culsar_helmet_1",
    "itm_union_helmet_brotherhood",
    "itm_union_tzar_helmet",
    "itm_union_uniform_levy",
    "itm_union_uniform_regular",
    "itm_union_uniform_yeoman",
    "itm_union_uniform_light_infantry",
    "itm_union_uniform_rifleman",
    "itm_union_uniform_sergeant",
    "itm_union_uniform_cavalry",
    "itm_union_uniform_raider",
    "itm_union_uniform_sniper",
    "itm_union_uniform_officer",
    "itm_union_uniform_guard",
    "itm_union_uniform_cavalry_cuirass",
    "itm_union_uniform_cavalry_vet_cuirass",
    "itm_union_armour",
    "itm_union_armour_brotherhood",
    "itm_union_armour_officer",
    "itm_union_uniform_marine",
    "itm_union_uniform_marine_cuirass",
    "itm_union_armour_tzar",
    "itm_union_demi_gauntlets",
    "itm_union_gauntlets",
    "itm_extra_armour_union",

    # 6. Trezzo Republic (Servo-Spider Cavalry Uniform, Slit-Visor Helmets & Doge Armor) (28)
    "itm_republican_recruit_helmet",
    "itm_republican_infantry_helmet",
    "itm_republican_sergeant_helmet",
    "itm_republican_raider_helmet",
    "itm_republican_syldati_helmet",
    "itm_republican_servente_helmet",
    "itm_republican_mastri_helmet",
    "itm_republican_guard_helmet",
    "itm_republican_guard_helmet_2",
    "itm_republican_castle_guard_helmet",
    "itm_republican_hall_guard_helmet",
    "itm_republican_notte_helmet",
    "itm_republican_cavalry_helmet",
    "itm_republican_officer_helmet",
    "itm_republican_aux_helmet_1",
    "itm_republican_aux_helmet_2",
    "itm_republican_aux_helmet_3",
    "itm_republican_noble_helmet",
    "itm_republican_noble_helmet_2",
    "itm_republican_doge_helmet",
    "itm_republican_armour",
    "itm_republican_armour_officer",
    "itm_republican_armour_doge",
    "itm_republican_servo_spider_uniform",
    "itm_republican_gloves",
    "itm_republican_gloves_2",
    "itm_servo_cav_gauntlets",
    "itm_extra_armour_republican",

    # 7. Theocracy of Throd, Ashmaker & Inquisitor Gear (53)
    "itm_throd_helmet",
    "itm_throd_helmet_black",
    "itm_throd_pickelhaube",
    "itm_empty_one_pickelhaube",
    "itm_throd_hood",
    "itm_throd_hood_2",
    "itm_throd_hood_3",
    "itm_throd_hood_theocracy",
    "itm_throd_hood_god",
    "itm_throd_church_guard_1",
    "itm_throd_church_guard_2",
    "itm_throd_church_guard_3",
    "itm_throd_robe_black",
    "itm_throd_robe_grey",
    "itm_throd_robe_purple",
    "itm_throd_robe_armoured",
    "itm_throd_robe_armoured_2",
    "itm_throd_robe_armoured_heavy_1",
    "itm_throd_robe_armoured_heavy_2",
    "itm_throd_robe_theocracy",
    "itm_throd_robe_skull",
    "itm_throd_robe_cornucopia",
    "itm_throd_robe_god",
    "itm_throd_gauntlets",
    "itm_rucksack_throd",
    "itm_extra_armour_throd",
    "itm_extra_armour_cult",
    "itm_nomen_robe_1",
    "itm_nomen_robe_2",
    "itm_nomen_robe_3",
    "itm_nomen_robe_4",
    "itm_nomen_robe_5",
    "itm_nomen_robe_6",
    "itm_ashmaker_gas_mask",
    "itm_ashmaker_robe",
    "itm_flamethrower_backpack_ashmaker",
    "itm_candle_bandana_red",
    "itm_candle_bandana_blue",
    "itm_candle_bandana_black",
    "itm_candle_outfit_red",
    "itm_candle_outfit_blue",
    "itm_candle_outfit_black",
    "itm_candle_outfit_black_2",
    "itm_candle_armour_black",
    "itm_blackgod_knight_helmet",
    "itm_blackgod_knight",
    "itm_blackgod_knight_gauntlets",
    "itm_gas_mask",
    "itm_goggles_1",
    "itm_goggles_2",
    "itm_upgrade_sand_goggle",
    "itm_jackal_helm_1b",
    "itm_vintage_helm",

    # 8. Steampunk / Industrial Weapons & Heavy Ordnance (21)
    "itm_galvae_revolver",
    "itm_common_revolver_4",
    "itm_common_revolver_18",
    "itm_special_revolver_2",
    "itm_throd_sniper",
    "itm_throd_sniper_blessed",
    "itm_mg_gatling_cannon",
    "itm_mg_auto_cannon",
    "itm_flamethrower_ashmaker",
    "itm_grenade_dyna",
    "itm_grenade_molotov_ashmaker",
    "itm_hammer_big",
    "itm_sledgehammer_small",
    "itm_sledgehammer",
    "itm_giant_hammer",
    "itm_throd_dagger_1",
    "itm_miasma_pick",
    "itm_ashmaker_war_club",
    "itm_lance_throd",
    "itm_throd_flag",
    "itm_throd_shield",
]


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
    dds_files_low = {}
    for fn in sorted(os.listdir(lab_tex_dir)):
        if fn.lower().endswith(".dds"):
            dds_files_low[fn.lower()] = fn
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

    itms = parse_item_kinds(os.path.join(BW_DIR, "item_kinds1.txt"))
    brf_idx, mesh_by_base = index_mod_brfs(BW_DIR)
    mod_tex_dir = os.path.join(BW_DIR, "Textures")
    mod_dds_low = {f.lower(): f for f in os.listdir(mod_tex_dir) if f.lower().endswith(".dds")}
    root_dds_low = {f.lower(): f for f in os.listdir(os.path.join(GAME_DIR, "Textures")) if f.lower().endswith(".dds")}

    mesh_rename = {}
    mat_rename = {}  # (orig_mat, is_rigged) -> new_mat
    tex_rename = {}

    def ensure_tex(tref, allow_missing=False):
        if not tref or tref.lower() == "none":
            return "none"
        if tref in tex_rename:
            return tex_rename[tref]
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
                tex_rename[tref] = tref
                return tref
            elif allow_missing:
                print(f"  [WARN] Clearing missing secondary texture {tref!r} -> 'none'")
                tex_rename[tref] = "none"
                return "none"
            else:
                raise RuntimeError(f"[BW/SP] Unresolved texture {tref!r}")

        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds_name = base_dds if os.path.isfile(os.path.join(mod_tex_dir, base_dds)) else mod_dds_low.get(base_dds.lower())
        if not src_dds_name:
            if base_dds in common_res["texture"] or tref in common_res["texture"] or base_dds.lower() in root_dds_low:
                tex_rename[tref] = tref
                return tref
            if allow_missing:
                print(f"  [WARN] Clearing missing secondary DDS {base_dds!r} -> 'none'")
                tex_rename[tref] = "none"
                return "none"
            raise RuntimeError(f"[BW/SP] Missing DDS {base_dds!r} in {mod_tex_dir}")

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
        tex_rename[tref] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(orig_mat, is_rigged, has_tangent):
        key = (orig_mat, bool(is_rigged))
        if key in mat_rename:
            return mat_rename[key]
        if orig_mat not in brf_idx["material"]:
            if orig_mat in common_res["material"] or orig_mat in lab_existing["material"]:
                mat_rename[key] = orig_mat
                return orig_mat
            raise RuntimeError(f"[BW/SP] Missing material {orig_mat!r}")
        minfo = dict(brf_idx["material"][orig_mat])
        da = ensure_tex(minfo["da"], allow_missing=False)
        db = ensure_tex(minfo["db"], allow_missing=True)
        bu = ensure_tex(minfo["bu"], allow_missing=True)
        en = ensure_tex(minfo["en"], allow_missing=True)
        sp = ensure_tex(minfo["sp"], allow_missing=True)
        minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"] = da, db, bu, en, sp

        # Separate static vs rigged material names if both states occur
        other_key = (orig_mat, not bool(is_rigged))
        if other_key in mat_rename:
            new_mat = PREFIX + orig_mat + ("_rig" if is_rigged else "_stat")
        else:
            new_mat = PREFIX + orig_mat
        new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        # Strict check: static mesh must NEVER use _skin shader, rigged mesh must ALWAYS use _skin shader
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
            k = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[k] = shader_rewrites.get(k, 0) + 1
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

    def ensure_mesh(orig_base):
        if orig_base == "0":
            return "0"
        if orig_base in mesh_rename:
            return mesh_rename[orig_base]
        if orig_base not in brf_idx["mesh"]:
            if orig_base in common_res["mesh"] or orig_base in lab_existing["mesh"]:
                mesh_rename[orig_base] = orig_base
                return orig_base
            raise RuntimeError(f"[BW/SP] Missing mesh {orig_base!r}")

        new_base = PREFIX + orig_base
        bases_to_pack = []
        for sb in sibling_bases(orig_base):
            if sb in brf_idx["mesh"] or sb in mesh_by_base:
                bases_to_pack.append(sb)
        for sb in bases_to_pack:
            new_sb = PREFIX + sb
            sub_names = sorted(mesh_by_base.get(sb, {sb}))
            for sm in sub_names:
                suffix = sm[len(sb):]
                new_sm = new_sb + suffix
                minfo = brf_idx["mesh"][sm]
                _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
                new_mat = ensure_material(orig_mat, is_rigged, minfo["has_tangent"])
                if new_sm not in seen_mesh_names:
                    rec = bytearray()
                    rec.extend(pack_tag(new_sm))
                    rec.extend(struct.pack("<I", mflags))
                    rec.extend(pack_tag(new_mat))
                    rec.extend(tail)
                    mesh_raws.append(bytes(rec))
                    seen_mesh_names.add(new_sm)
            mesh_rename[sb] = new_sb
        return new_base

    generated_items = []
    manifest_entries = []

    for orig_iid in BW_STEAMPUNK_ITEMS:
        info = itms[orig_iid]
        new_id = PREFIX + orig_iid[4:]
        disp = f"{TAG} {info['disp']}"
        iflags = info["iflags"]
        cap = info["cap"]
        itype = iflags & 0xFF
        meshes = list(info["meshes"])

        packed_meshes = []
        for mname, mbits in meshes:
            if mname in ("dummy_mesh", "0", "nothing"):
                continue
            new_mname = ensure_mesh(mname)
            packed_meshes.append((new_mname, mbits))
        if not packed_meshes:
            raise RuntimeError(f"[BW/SP] {orig_iid} ended up with 0 meshes!")

        # Ensure thrown weapons (itype == 10) have flying & carry meshes if single-mesh
        if itype == 10 and len(packed_meshes) == 1:
            m0 = packed_meshes[0][0]
            packed_meshes = [
                (m0, 0),
                (m0, 0x2000000000000000),  # ixmesh_flying_ammo
                (m0, 0x1000000000000000),  # ixmesh_carry
            ]

        trig_expr = None
        if itype in (16, 17):
            if "flame" in orig_iid.lower() or "ashmaker" in orig_iid.lower():
                trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_bw_flamer_fire"), (position_move_y, pos1, 95), (particle_system_burst, "psys_flamer_fire", pos1, 85), (particle_system_burst, "psys_pistol_flare", pos1, 20)])]'
            elif "gatling" in orig_iid.lower() or "auto_cannon" in orig_iid.lower():
                trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_019"), (position_move_x, pos1, 20), (position_move_y, pos1, 95), (particle_system_burst, "psys_rifle_sparks", pos1, 18), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 9)])]'
            elif "sniper" in orig_iid.lower():
                trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_003"), (position_move_y, pos1, 105), (particle_system_burst, "psys_rifle_sparks", pos1, 14), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 8)])]'
            else:
                trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_revolver_shot_001"), (position_move_x, pos1, 16), (position_move_y, pos1, 55), (particle_system_burst, "psys_pistol_flare", pos1, 16), (particle_system_burst, "psys_pistol_smoke", pos1, 12)])]'

        generated_items.append({
            "id": new_id,
            "name": disp,
            "meshes": packed_meshes,
            "iflags": iflags,
            "cap": cap,
            "price": info["price"],
            "stats_expr": encode_stats_expr(info["stats"]),
            "imods": info["imods"],
            "trig_expr": trig_expr,
            "orig_itm": orig_iid,
            "itype": itype,
        })
        manifest_entries.append({
            "source_mod": TAG,
            "orig_itm": orig_iid,
            "new_itm": "itm_" + new_id,
            "display_name": disp,
            "type": itype,
            "meshes": [m for m, _ in packed_meshes],
        })

    # Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", "bw_steampunk_gear_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", "bw_steampunk_gear_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # Write module_system/bw_steampunk_gear_items.py
    py_path = os.path.join(LAB_DIR, "module_system", "bw_steampunk_gear_items.py")
    lines = [
        "# Auto-generated by tools/pack_bw_steampunk_gear.py -- DO NOT EDIT HAND-MADE STATS HERE",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "BW_STEAMPUNK_GEAR_ITEMS = [",
    ]
    for gi in generated_items:
        mesh_str = ", ".join(f'("{m}", {b})' for m, b in gi["meshes"])
        trig_part = f", {gi['trig_expr']}" if gi["trig_expr"] else ""
        lines.append(
            f'  ["{gi["id"]}", {gi["name"]!r}, [{mesh_str}], '
            f'0x{gi["iflags"]:x}, 0x{gi["cap"]:x}, {gi["price"]}, '
            f'{gi["stats_expr"]}, 0x{gi["imods"]:x}{trig_part}],'
        )
    lines.append("]")
    lines.append("")
    open(py_path, "w", encoding="utf-8").write("\n".join(lines))

    # Splice import into module_items.py right before ccoop_new_items_end
    mi_path = os.path.join(LAB_DIR, "module_system", "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN BW STEAMPUNK GEAR IMPORT ==="
    end_mk = "# === END BW STEAMPUNK GEAR IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(
            re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?",
            "",
            mi,
            flags=re.DOTALL,
        )
    if "from bw_steampunk_gear_items import BW_STEAMPUNK_GEAR_ITEMS" not in mi:
        mi = "from bw_steampunk_gear_items import BW_STEAMPUNK_GEAR_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + BW_STEAMPUNK_GEAR_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    open(mi_path, "w", encoding="utf-8").write(mi)

    # Register BRFs in module.ini if missing
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    if "load_mod_resource = bw_steampunk_gear_mat" not in ini:
        anchor = "load_mod_resource = victorian_clothing_geo"
        assert anchor in ini
        ini = ini.replace(
            anchor,
            anchor + "\nload_mod_resource = bw_steampunk_gear_mat\nload_mod_resource = bw_steampunk_gear_geo",
            1,
        )
        open(ini_path, "w", encoding="utf-8").write(ini)

    # Write manifest JSON
    man_path = os.path.join(LAB_DIR, "tools", "bw_steampunk_gear_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    open(man_path, "w", encoding="utf-8").write(json.dumps(manifest, indent=2, ensure_ascii=False))

    print("=== Barbed Wire Steampunk Soldier Gear Packed Successfully ===")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
