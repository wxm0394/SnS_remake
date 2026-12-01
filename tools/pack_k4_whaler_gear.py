from pathlib import Path
#!/usr/bin/env python3
"""
Pre-Phase 1 Asset Packer for fac_kingdom_4 (Nord -> Deep-Sea Whaling & Whale-Oil Monopoly).

Sources:
  - Barbed Wire (BW):
      * diving_suit (weight tuned 50 -> 32), diving_helmet (rigged head+collar, itp_attach_armature),
        hazard_unit_helmet (rigged copper-iron hood, itp_attach_armature), hazard_unit_gloves_L/R
      * boot8, boot13, boot15 (rigged Z=0..0.50 high waders & mariner boots)
      * butcher + butcher_scab (wavy-steel heavy whaling cleaver)
  - Brave New World (BNW):
      * gr_mariner_hat_01, gr_mariner_hat_02, cap_recruit (static shaders fixed off _skin!)
  - World of Vasnar (WOV):
      * alchemist_robe_apron, alchemist_robe_apron_yellow (Z=0.43..1.62 coats + leather aprons)
      * diver_skaab, deep_cultist_robe, deep_cultist_robe_2, deep_fanatic,
        deep_guardian, deep_knight, deep_cultist_knight,
        deep_cultist_helmet, deep_guardian_helmet, deep_guardian_helmet_2, deep_guardian_axe
      * civilian_pickaxe (long icebreaker pick), war_pick_1 (1H boarding pick)
  - Gothic (GO):
      * argaan_orc_anchor (flipped 180° so anchor flukes face +Y, scaled 1.35x -> 115cm)
      * gothicpickaxe_2h (heavy 2H icebreaker pick)

Outputs:
  - Resource/k4_whaler_gear_mat.brf
  - Resource/k4_whaler_gear_geo.brf
  - Textures/* (deduplicated by MD5; POT/mipmap checked)
  - module_system/k4_whaler_gear_items.py
  - module_system/module_items.py (spliced before ccoop_new_items_end)
  - module.ini (load_mod_resource entries)
  - tools/k4_whaler_gear_manifest.json
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

SOURCES_DIRS = {
    "bw": os.path.join(GAME_DIR, "Modules", "Barbed Wire"),
    "bnw": os.path.join(GAME_DIR, "Modules", "Brave New World"),
    "wov": os.path.join(GAME_DIR, "Modules", "World of Vasnar"),
    "go": os.path.join(GAME_DIR, "Modules", "Gothic"),
    "ve": os.path.join(GAME_DIR, "Modules", "Victorian Era 0.7"),
}

sys.path.insert(0, TOOLS_DIR)
import pack_innsmouth_gear as pig
from pack_vaegir_whiteguard_gear import (
    build_ci_index,
    parse_mesh_counts_and_fix_weights,
    preserve_lr_case,
)
from k4_upgrade_assets import append_k4_upgrade_assets

bws = pig.bws

TAG_K4 = "[K4/WHALE]"
PREFIX = "k4_"
OUTPUT_BRFS = ("k4_whaler_gear_mat.brf", "k4_whaler_gear_geo.brf")


def strict_safe_shader(orig_sh, is_rigged, has_tangent, minfo, core_shaders):
    """Force _skin shaders on rigged meshes and non-skin shaders on static meshes."""
    has_bu = bool(minfo["bu"] and minfo["bu"].lower() != "none")
    has_sp = bool(minfo["sp"] and minfo["sp"].lower() != "none")
    sh = orig_sh.lower()

    if is_rigged:
        if orig_sh in core_shaders and ("_skin" in sh or sh.startswith("skin_")) and "noskin" not in sh:
            if "bump" in sh and not has_tangent and "nobump" not in sh:
                return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
            return orig_sh
        if has_bu and has_tangent:
            return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
        return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"

    # Static mesh (is_rigged == False): NEVER leave a _skin or faceshader-skin mismatch
    if orig_sh in core_shaders and "_skin" not in sh and not sh.startswith("skin_") and sh not in (
        "agent_shader",
        "skeleton_shader",
        "tex_mul_color_alpha",
    ):
        if "bump" in sh and not has_tangent and "nobump" not in sh:
            return "specular_shader" if has_sp else "standart_shader_nobump_nospec"
        return orig_sh

    if has_bu and has_tangent:
        return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
    return "specular_shader" if has_sp else "standart_shader_nobump_nospec"


def transform_static_mesh_tail(mflags, tail, scale=1.0, flip_yz=False, shift_y=0.0):
    """Transform vertices, normals & optional tangents on a static (bone_cnt==0) mesh tail."""
    o = 0
    pos_cnt = struct.unpack_from("<I", tail, o)[0]
    o += 4
    buf = bytearray(tail)
    for i in range(pos_cnt):
        x, y, z = struct.unpack_from("<3f", tail, o + 12 * i)
        if flip_yz:
            y, z = -y, -z
        x, y, z = x * scale, y * scale + shift_y, z * scale
        struct.pack_into("<3f", buf, o + 12 * i, x, y, z)
    o += 12 * pos_cnt
    bone_cnt = struct.unpack_from("<I", tail, o)[0]
    assert bone_cnt == 0, "transform_static_mesh_tail only supports static meshes"
    o += 4
    extra_frames = struct.unpack_from("<I", tail, o)[0]
    o += 4
    for _ in range(extra_frames):
        o += 4
        pc = struct.unpack_from("<I", tail, o)[0]
        o += 4 + 12 * pc
        nc = struct.unpack_from("<I", tail, o)[0]
        o += 4 + 12 * nc
    vtx_cnt = struct.unpack_from("<I", tail, o)[0]
    o += 4
    wb = bool(mflags & 0x20000)
    tan = bool(mflags & 0x10000)
    stride = (28 + (13 if tan else 0)) if wb else 36
    if flip_yz:
        for i in range(vtx_cnt):
            voff = o + i * stride
            nx, ny, nz = struct.unpack_from("<3f", buf, voff + 8)
            struct.pack_into("<3f", buf, voff + 8, nx, -ny, -nz)
            if wb and tan:
                tx, ty, tz = struct.unpack_from("<3f", buf, voff + 20)
                struct.pack_into("<3f", buf, voff + 20, tx, -ty, -tz)
    return bytes(buf)


def main():
    core_shaders = pig.load_core_shaders()

    common_res = {"texture": set(), "material": set(), "mesh": set()}
    for fn in os.listdir(os.path.join(GAME_DIR, "CommonRes")):
        if fn.lower().endswith(".brf"):
            try:
                sc = pig.scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
                for sec in common_res:
                    common_res[sec].update(k.lower() for k in sc[sec])
            except Exception:
                pass

    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in os.listdir(os.path.join(LAB_DIR, "Resource")):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            try:
                sc = pig.scan_brf_file(os.path.join(LAB_DIR, "Resource", fn), store_raw=False)
                for sec in lab_existing:
                    lab_existing[sec].update(k.lower() for k in sc[sec])
            except Exception:
                pass

    sources = {}
    for key, mdir in SOURCES_DIRS.items():
        tex_dir = os.path.join(mdir, "Textures")
        dds_low = {f.lower(): f for f in os.listdir(tex_dir) if f.lower().endswith(".dds")}
        brf_idx, mbb, ci_sec, ci_mbb = build_ci_index(mdir)
        sources[key] = {
            "dir": mdir,
            "tex_dir": tex_dir,
            "dds_low": dds_low,
            "brf_idx": brf_idx,
            "mbb": mbb,
            "ci_sec": ci_sec,
            "ci_mbb": ci_mbb,
        }

    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    dds_files_low = {f.lower(): f for f in os.listdir(lab_tex_dir) if f.lower().endswith(".dds")}
    root_tex_dir = os.path.join(GAME_DIR, "Textures")
    root_dds_low = {f.lower(): f for f in os.listdir(root_tex_dir) if f.lower().endswith(".dds")}

    dds_md5_cache = {}

    def get_lab_dds_md5(low_name):
        if low_name not in dds_md5_cache:
            fn = dds_files_low[low_name]
            dds_md5_cache[low_name] = (fn, pig.md5_file(os.path.join(lab_tex_dir, fn)))
        return dds_md5_cache[low_name]

    tex_raws = []
    mat_raws = []
    mesh_raws = []
    seen_tex = set()
    seen_mat = set()
    seen_mesh = set()

    tex_rename = {}
    mat_rename = {}
    mesh_rename = {}
    shader_rewrites = {}

    def ensure_tex(src_key, tref):
        if not tref or tref.lower() == "none":
            return "none"
        ckey = (src_key, tref.lower())
        if ckey in tex_rename:
            return tex_rename[ckey]

        src = sources[src_key]
        brf_idx = src["brf_idx"]
        ci_tex = src["ci_sec"]["texture"]
        mod_tex_dir = src["tex_dir"]
        mod_dds_low = src["dds_low"]

        stem = tref[:-4] if tref.lower().endswith(".dds") else tref
        real_tex_key = ci_tex.get(tref.lower()) or ci_tex.get(stem.lower()) or ci_tex.get((stem + ".dds").lower())
        cand = real_tex_key if real_tex_key else tref
        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds_name = mod_dds_low.get(base_dds.lower())

        if not src_dds_name:
            if base_dds.lower() in dds_files_low or cand.lower() in common_res["texture"] or base_dds.lower() in common_res["texture"] or cand.lower() in root_dds_low or base_dds.lower() in root_dds_low:
                tex_rename[ckey] = tref
                return tref
            raise RuntimeError(f"[{TAG_K4}] ({src_key}) Missing DDS for texture {tref!r}")

        src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
        src_md5 = pig.md5_file(src_dds_path)

        final_dds_name = base_dds
        final_tex_tag = cand if cand.lower().endswith(".dds") else cand + ".dds"
        need_copy = True

        if base_dds.lower() in dds_files_low:
            existing_fn, existing_md5 = get_lab_dds_md5(base_dds.lower())
            if existing_md5 == src_md5:
                need_copy = False
                final_dds_name = existing_fn
                final_tex_tag = existing_fn
            else:
                final_dds_name = f"{PREFIX}{src_key}_{stem}.dds"
                final_tex_tag = final_dds_name
        elif cand.lower() in common_res["texture"] or base_dds.lower() in common_res["texture"] or cand.lower() in lab_existing["texture"] or base_dds.lower() in lab_existing["texture"]:
            final_dds_name = f"{PREFIX}{src_key}_{stem}.dds"
            final_tex_tag = final_dds_name

        if need_copy:
            dst_path = os.path.join(lab_tex_dir, final_dds_name)
            shutil.copy2(src_dds_path, dst_path)
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, src_md5)

        if (
            final_tex_tag.lower() not in seen_tex
            and final_tex_tag.lower() not in common_res["texture"]
            and final_tex_tag.lower() not in lab_existing["texture"]
            and final_tex_tag[:-4].lower() not in common_res["texture"]
            and final_tex_tag[:-4].lower() not in lab_existing["texture"]
        ):
            tflags = brf_idx["texture"][real_tex_key][1] if real_tex_key in brf_idx["texture"] else 0
            tex_raws.append(pig.pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex.add(final_tex_tag.lower())

        mat_tex_ref = final_tex_tag[:-4] if (final_tex_tag == base_dds and not tref.lower().endswith(".dds")) else final_tex_tag
        tex_rename[ckey] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(src_key, orig_mat, is_rigged, has_tangent):
        ckey = (src_key, orig_mat.lower(), bool(is_rigged))
        if ckey in mat_rename:
            return mat_rename[ckey]
        src = sources[src_key]
        real_mat = src["ci_sec"]["material"].get(orig_mat.lower())
        if not real_mat:
            if orig_mat.lower() in common_res["material"] or orig_mat.lower() in lab_existing["material"]:
                mat_rename[ckey] = orig_mat
                return orig_mat
            raise RuntimeError(f"[{TAG_K4}] ({src_key}) Missing material {orig_mat!r}")
        minfo = src["brf_idx"]["material"][real_mat]
        suf = "" if is_rigged else "_stat"
        new_mat = f"{PREFIX}{real_mat.lower()}{suf}"
        if new_mat in lab_existing["material"]:
            new_mat = f"{PREFIX}{src_key}_{real_mat.lower()}{suf}"

        new_sh = strict_safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        if new_sh != minfo["shader"]:
            k = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[k] = shader_rewrites.get(k, 0) + 1

        da = ensure_tex(src_key, minfo["da"])
        db = ensure_tex(src_key, minfo["db"])
        bu = ensure_tex(src_key, minfo["bu"])
        en = ensure_tex(src_key, minfo["en"])
        sp = ensure_tex(src_key, minfo["sp"])

        if new_mat.lower() not in seen_mat:
            rec = bytearray()
            rec.extend(pig.pack_tag(new_mat))
            rec.extend(struct.pack("<I", minfo["flags"]))
            rec.extend(pig.pack_tag(new_sh))
            for tf in (da, db, bu, en, sp):
                rec.extend(pig.pack_tag(tf))
            rec.extend(minfo["tail16"])
            mat_raws.append(bytes(rec))
            seen_mat.add(new_mat.lower())
        mat_rename[ckey] = new_mat
        return new_mat

    def ensure_mesh(src_key, orig_base, transform_fn=None):
        if orig_base == "0":
            return "0"
        ckey = (src_key, orig_base.lower())
        if ckey in mesh_rename:
            return mesh_rename[ckey]
        src = sources[src_key]
        brf_idx = src["brf_idx"]
        ci_mbb = src["ci_mbb"]
        real_base = src["ci_sec"]["mesh"].get(orig_base.lower())
        if not real_base:
            raise RuntimeError(f"[{TAG_K4}] ({src_key}) Missing mesh {orig_base!r}")

        target_base = preserve_lr_case(real_base, PREFIX + real_base.lower())
        bases_to_pack = []
        for sb_orig in pig.sibling_bases(real_base):
            sb_low = sb_orig.lower()
            if sb_low in ci_mbb:
                bases_to_pack.append((sb_orig, sb_low))

        for sb_orig, sb in bases_to_pack:
            new_sb = preserve_lr_case(sb_orig, PREFIX + sb)
            for sm in ci_mbb[sb]:
                suffix = sm[len(sb):]
                new_sm = new_sb + suffix
                minfo = brf_idx["mesh"][sm]
                _, mflags, orig_mat, tail, is_rigged = pig.get_mesh_rig_and_tail(minfo["raw"])
                pos_cnt, vtx_cnt, tri_cnt, tail, fixed_w = parse_mesh_counts_and_fix_weights(mflags, tail)
                if pos_cnt == 0 or vtx_cnt == 0 or tri_cnt <= 0:
                    continue
                if fixed_w:
                    print(f"  [{TAG_K4}] Fixed {fixed_w} unweighted vertices on {new_sm}")
                if transform_fn is not None:
                    tail = transform_fn(mflags, tail)
                new_mat = ensure_material(src_key, orig_mat, is_rigged, minfo["has_tangent"])
                if new_sm.lower() not in seen_mesh:
                    rec = bytearray()
                    rec.extend(pig.pack_tag(new_sm))
                    rec.extend(struct.pack("<I", mflags))
                    rec.extend(pig.pack_tag(new_mat))
                    rec.extend(tail)
                    mesh_raws.append(bytes(rec))
                    seen_mesh.add(new_sm.lower())
            mesh_rename[(src_key, sb)] = new_sb
        mesh_rename[ckey] = target_base
        return target_base

    def anchor_transform(mflags, tail):
        return transform_static_mesh_tail(mflags, tail, scale=1.35, flip_yz=True, shift_y=0.08)

    # Item definitions (id, src_key, disp, mesh_arg, transform_fn, iflags, cap, price, stats, imods)
    item_specs = [
        # --- 1. T6 Siebe Gorman Brass Deep-Sea Diving Suit (Barbed Wire) ---
        ("k4_wh_diving_suit", "bw", f"{TAG_K4} Siebe-Gorman Heavy Brass Diving Suit", "diving_suit", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 7800,
         "weight(32.0)|abundance(25)|difficulty(14)|head_armor(10)|body_armor(68)|leg_armor(54)", "imodbits_armor"),
        ("k4_wh_diving_helmet", "bw", f"{TAG_K4} 12-Bolt Caged Brass Diving Helmet", "diving_helmet", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature", "0", 3200,
         "weight(6.5)|abundance(30)|difficulty(12)|head_armor(58)|body_armor(8)", "imodbits_armor"),
        ("k4_wh_hazard_helmet", "bw", f"{TAG_K4} Sealed Copper-Iron Diving Hood", "hazard_unit_helmet", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature", "0", 2600,
         "weight(5.5)|abundance(35)|difficulty(12)|head_armor(54)|body_armor(6)", "imodbits_armor"),
        ("k4_wh_diving_gloves", "bw", f"{TAG_K4} Lead-Riveted Diving Gauntlets", "hazard_unit_gloves_L", None,
         "itp_type_hand_armor|itp_merchandise", "0", 650,
         "weight(2.0)|abundance(50)|difficulty(10)|body_armor(10)", "imodbits_armor"),

        # --- 2. High Waterproof Sea Waders & Mariner Boots (Barbed Wire, rigged Z=0..0.50 -> itp_attach_armature) ---
        ("k4_wh_wader_boots_dark", "bw", f"{TAG_K4} Tarred Rubber Sea Waders", "boot8", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian|itp_attach_armature", "0", 480,
         "weight(2.2)|abundance(75)|difficulty(0)|leg_armor(24)", "imodbits_armor"),
        ("k4_wh_wader_boots_russet", "bw", f"{TAG_K4} Oiled Russet Deck Boots", "boot13", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian|itp_attach_armature", "0", 560,
         "weight(2.4)|abundance(65)|difficulty(0)|leg_armor(27)", "imodbits_armor"),
        ("k4_wh_mariner_boots_indigo", "bw", f"{TAG_K4} Indigo Strapped Whaler Waders", "boot15", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian|itp_attach_armature", "0", 680,
         "weight(2.6)|abundance(60)|difficulty(0)|leg_armor(30)", "imodbits_armor"),

        # --- 3. Mariner Lacquered Hats & Dockworker Caps (Brave New World) ---
        ("k4_wh_mariner_hat_a", "bnw", f"{TAG_K4} Lacquered Oilskin Mariner Hat", "gr_mariner_hat_01", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 220,
         "weight(1.0)|abundance(80)|difficulty(0)|head_armor(18)", "imodbits_cloth"),
        ("k4_wh_mariner_hat_b", "bnw", f"{TAG_K4} Flared Brim Sou'wester Mariner Hat", "gr_mariner_hat_02", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 240,
         "weight(1.0)|abundance(80)|difficulty(0)|head_armor(20)", "imodbits_cloth"),
        ("k4_wh_dockworker_cap", "bnw", f"{TAG_K4} Blackport Dockworker Peaked Cap", "cap_recruit", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 140,
         "weight(0.8)|abundance(90)|difficulty(0)|head_armor(14)", "imodbits_cloth"),

        # --- 4. Rothwild Slaughterhouse Oilskin Coats & Innsmouth / Dagon Cultist Variants (WoV) ---
        ("k4_wh_oilskin_apron_dark", "wov", f"{TAG_K4} Rothwild Dark Oilskin & Flensing Apron", "alchemist_robe_apron", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 540,
         "weight(5.5)|abundance(75)|difficulty(0)|body_armor(24)|leg_armor(14)", "imodbits_cloth"),
        ("k4_wh_oilskin_apron_yellow", "wov", f"{TAG_K4} Rothwild Yellow Waxcoat & Apron", "alchemist_robe_apron_yellow", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 560,
         "weight(5.5)|abundance(75)|difficulty(0)|body_armor(24)|leg_armor(14)", "imodbits_cloth"),
        ("k4_wh_skaab_diver_suit", "wov", f"{TAG_K4} Stitched Abyssal-Pact Diver Suit", "diver_skaab", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 2400,
         "weight(18.0)|abundance(30)|difficulty(9)|body_armor(46)|leg_armor(26)", "imodbits_armor"),
        ("k4_wh_dagon_cultist_robe", "wov", f"{TAG_K4} Esoteric Order of Dagon Robe", "deep_cultist_robe", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 980,
         "weight(10.0)|abundance(40)|difficulty(0)|body_armor(32)|leg_armor(16)", "imodbits_cloth"),
        ("k4_wh_dagon_cultist_robe_b", "wov", f"{TAG_K4} Deep-Tide Covenant Robe", "deep_cultist_robe_2", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 940,
         "weight(10.0)|abundance(40)|difficulty(0)|body_armor(30)|leg_armor(15)", "imodbits_cloth"),
        ("k4_wh_dagon_fanatic", "wov", f"{TAG_K4} Blood-Covenant Saltwater Fanatic Vestments", "deep_fanatic", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 920,
         "weight(9.0)|abundance(35)|difficulty(0)|body_armor(30)|leg_armor(15)", "imodbits_cloth"),
        ("k4_wh_abyssal_guardian_mail", "wov", f"{TAG_K4} Innsmouth Barnacle-Mail Tunic", "deep_guardian", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 1950,
         "weight(16.0)|abundance(35)|difficulty(8)|body_armor(42)|leg_armor(22)", "imodbits_armor"),
        ("k4_wh_dagon_cultist_knight", "wov", f"{TAG_K4} Dagon Ritual Scale-Armor", "deep_cultist_knight", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 4900,
         "weight(24.0)|abundance(20)|difficulty(12)|head_armor(8)|body_armor(58)|leg_armor(24)", "imodbits_armor"),
        ("k4_wh_abyssal_knight_plate", "wov", f"{TAG_K4} Deep-Reef Nautilus Plate Armor", "deep_knight", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 6200,
         "weight(25.0)|abundance(15)|difficulty(12)|body_armor(62)|leg_armor(26)", "imodbits_armor"),
        ("k4_wh_nautilus_helm", "wov", f"{TAG_K4} Forged Nautilus-Shell Barbute", "deep_cultist_helmet", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head", "0", 1600,
         "weight(3.2)|abundance(35)|difficulty(8)|head_armor(42)", "imodbits_armor"),
        ("k4_wh_abyssal_helm_a", "wov", f"{TAG_K4} Abyssal Nautilus Visored Helm", "deep_guardian_helmet", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature", "0", 2200,
         "weight(3.5)|abundance(25)|difficulty(9)|head_armor(48)", "imodbits_armor"),
        ("k4_wh_abyssal_helm_b", "wov", f"{TAG_K4} Horned Reef-Lord Nautilus Helm", "deep_guardian_helmet_2", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature", "0", 2400,
         "weight(3.6)|abundance(20)|difficulty(9)|head_armor(50)", "imodbits_armor"),

        # --- 5. Giant Ship-Anchor Greataxe (Gothic, flipped +Y & 1.35x) & Flensing Cleaver (BW) ---
        ("k4_wh_anchor_greataxe", "go", f"{TAG_K4} Heavy Iron Ship-Anchor Greataxe", "argaan_orc_anchor", anchor_transform,
         "itp_type_two_handed_wpn|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_can_knock_down|itp_crush_through",
         "itc_nodachi|itcf_carry_axe_back", 1650,
         "weight(7.5)|abundance(40)|difficulty(13)|hit_points(140)|spd_rtng(78)|weapon_length(112)|swing_damage(54, cut)|thrust_damage(24, blunt)",
         "imodbits_axe"),
        ("k4_wh_whaler_butcher_cleaver", "bw", f"{TAG_K4} Ripple-Steel Whale Flensing Cleaver", [("butcher", 0), ("butcher_scab", "ixmesh_carry")], None,
         "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_bonus_against_shield",
         "itc_scimitar|itcf_carry_sword_left_hip", 480,
         "weight(2.8)|abundance(80)|difficulty(6)|hit_points(100)|spd_rtng(93)|weapon_length(92)|swing_damage(37, cut)",
         "imodbits_axe"),
        ("k4_wh_abyssal_axe", "wov", f"{TAG_K4} Serrated Deep-Reef Boarding Axe", "deep_guardian_axe", None,
         "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_bonus_against_shield",
         "itc_cleaver|itcf_carry_axe_left_hip", 620,
         "weight(2.2)|abundance(60)|difficulty(8)|hit_points(100)|spd_rtng(96)|weapon_length(74)|swing_damage(38, cut)",
         "imodbits_axe"),

        # --- 6. Heavy Armor-Piercing Icebreaker Picks (Gothic & World of Vasnar) ---
        ("k4_wh_icebreaker_pick_2h", "go", f"{TAG_K4} Iron-Banded Two-Handed Icebreaker Pick", "gothicpickaxe_2h", None,
         "itp_type_two_handed_wpn|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_wooden_parry",
         "itc_nodachi|itcf_carry_axe_back", 920,
         "weight(4.5)|abundance(65)|difficulty(10)|hit_points(110)|spd_rtng(88)|weapon_length(93)|swing_damage(44, pierce)",
         "imodbits_pick"),
        ("k4_wh_flensing_pick_long", "wov", f"{TAG_K4} Long-Hafted Whaler Ice-Pick", "civilian_pickaxe", None,
         "itp_type_two_handed_wpn|itp_merchandise|itp_two_handed|itp_primary|itp_wooden_parry",
         "itc_nodachi|itcf_carry_axe_back", 760,
         "weight(4.0)|abundance(70)|difficulty(8)|hit_points(100)|spd_rtng(90)|weapon_length(108)|swing_damage(40, pierce)",
         "imodbits_pick"),
        ("k4_wh_boarding_pick_1h", "wov", f"{TAG_K4} Forged Whale-Bone Boarding Pick", "war_pick_1", None,
         "itp_type_one_handed_wpn|itp_merchandise|itp_primary",
         "itc_cleaver|itcf_carry_axe_left_hip", 440,
         "weight(1.8)|abundance(80)|difficulty(6)|hit_points(95)|spd_rtng(95)|weapon_length(68)|swing_damage(33, pierce)",
         "imodbits_pick"),

        # --- 7. K4 Phase 3 NPC/Lord Captain & Admiral Coats (Battle civ=0 & Hall Civilian civ=1 pairs) ---
        ("k4_npc_black_admiral_coat", "wov", f"{TAG_K4} Blackport Grand Admiral Armored Coat", "pirate_captain_coat", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", 0, 5600,
         "weight(18.0)|abundance(15)|difficulty(10)|head_armor(0)|body_armor(58)|leg_armor(24)", "imodbits_armor"),
        ("k4_npc_civ_black_admiral_coat", "wov", f"{TAG_K4} Blackport Grand Admiral Greatcoat", "pirate_captain_coat", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1450,
         "weight(4.5)|abundance(30)|difficulty(0)|head_armor(0)|body_armor(18)|leg_armor(10)", "imodbits_cloth"),
        ("k4_npc_slate_captain_coat", "wov", f"{TAG_K4} Storm-Slate Whaling Captain Mail-Coat", "captain_coat_2", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", 0, 4800,
         "weight(16.0)|abundance(20)|difficulty(9)|head_armor(0)|body_armor(54)|leg_armor(22)", "imodbits_armor"),
        ("k4_npc_civ_slate_captain_coat", "wov", f"{TAG_K4} Storm-Slate Admiralty Dress Coat", "captain_coat_2", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1200,
         "weight(4.0)|abundance(35)|difficulty(0)|head_armor(0)|body_armor(16)|leg_armor(8)", "imodbits_cloth"),
        ("k4_npc_navy_captain_coat", "wov", f"{TAG_K4} Deep-Navy Fleet Captain Brigandine Coat", "captain_coat_3", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", 0, 5100,
         "weight(16.5)|abundance(20)|difficulty(9)|head_armor(0)|body_armor(56)|leg_armor(22)", "imodbits_armor"),
        ("k4_npc_civ_navy_captain_coat", "wov", f"{TAG_K4} Deep-Navy Fleet Officer Coat", "captain_coat_3", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1250,
         "weight(4.0)|abundance(35)|difficulty(0)|head_armor(0)|body_armor(16)|leg_armor(8)", "imodbits_cloth"),
        ("k4_npc_mahogany_captain_coat", "wov", f"{TAG_K4} Oiled Mahogany Sea-Captain Trenchcoat", "parish_captain", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", 0, 4950,
         "weight(16.5)|abundance(20)|difficulty(9)|head_armor(0)|body_armor(55)|leg_armor(22)", "imodbits_armor"),
        ("k4_npc_civ_mahogany_captain_coat", "wov", f"{TAG_K4} Oiled Mahogany Harbor-Captain Coat", "parish_captain", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1180,
         "weight(4.0)|abundance(35)|difficulty(0)|head_armor(0)|body_armor(16)|leg_armor(8)", "imodbits_cloth"),
        ("k4_npc_baron_frock_coat", "bnw", f"{TAG_K4} Whale-Oil Syndicate Armored Frock Coat", "boer_capt", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", 0, 4400,
         "weight(15.0)|abundance(25)|difficulty(8)|head_armor(0)|body_armor(52)|leg_armor(20)", "imodbits_armor"),
        ("k4_npc_civ_baron_frock_coat", "bnw", f"{TAG_K4} Whale-Oil Syndicate Charcoal Frock Coat", "boer_capt", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1100,
         "weight(3.8)|abundance(40)|difficulty(0)|head_armor(0)|body_armor(15)|leg_armor(8)", "imodbits_cloth"),
        ("k4_npc_harbor_overcoat", "bnw", f"{TAG_K4} Weathered Harbor-Master Wool Overcoat", "civ_03", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 680,
         "weight(3.5)|abundance(65)|difficulty(0)|head_armor(0)|body_armor(14)|leg_armor(8)", "imodbits_cloth"),

        # --- 8. K4 Phase 3 Captain Tricornes, Dagon Crown Helm, Sailor Caps & Battle Waders ---
        ("k4_npc_dagon_crown_helm", "wov", f"{TAG_K4} Abyssal Sea-Urchin Dagon Crown Helm", "deep_cultist_knight_helmet", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature", 0, 3400,
         "weight(3.8)|abundance(10)|difficulty(10)|head_armor(56)", "imodbits_armor"),
        ("k4_npc_depth_captain_hat", "wov", f"{TAG_K4} Steel-Lined Depth-Born Captain Tricorne", "depth_born_captain_hat", None,
         "itp_type_head_armor|itp_merchandise|itp_attach_armature", 0, 1950,
         "weight(2.2)|abundance(20)|difficulty(6)|head_armor(46)", "imodbits_armor"),
        ("k4_npc_civ_depth_captain_hat", "wov", f"{TAG_K4} Salt-Tattered Whaling Captain Tricorne", "depth_born_captain_hat", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_attach_armature", 0, 420,
         "weight(0.8)|abundance(40)|difficulty(0)|head_armor(14)", "imodbits_cloth"),
        ("k4_npc_tricorne_a", "wov", f"{TAG_K4} Reinforced Obsidian Admiral Tricorne", "cultist_tricorne_1", None,
         "itp_type_head_armor|itp_merchandise|itp_attach_armature", 0, 1750,
         "weight(2.0)|abundance(25)|difficulty(6)|head_armor(44)", "imodbits_armor"),
        ("k4_npc_civ_tricorne_a", "wov", f"{TAG_K4} Obsidian Admiralty Felt Tricorne", "cultist_tricorne_1", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_attach_armature", 0, 360,
         "weight(0.7)|abundance(45)|difficulty(0)|head_armor(12)", "imodbits_cloth"),
        ("k4_npc_tricorne_b", "wov", f"{TAG_K4} Iron-Crowned Innsmouth Sea-Captain Hat", "cultist_tricorne_2", None,
         "itp_type_head_armor|itp_merchandise|itp_attach_armature", 0, 1850,
         "weight(2.1)|abundance(25)|difficulty(6)|head_armor(45)", "imodbits_armor"),
        ("k4_npc_civ_tricorne_b", "wov", f"{TAG_K4} Innsmouth High-Crown Sea-Captain Hat", "cultist_tricorne_2", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_attach_armature", 0, 380,
         "weight(0.7)|abundance(45)|difficulty(0)|head_armor(13)", "imodbits_cloth"),
        ("k4_npc_black_sailor_cap", "bnw", f"{TAG_K4} Blackport Tarred Ribbon Sailor Cap", "bolsh_sailor_hat", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", 0, 160,
         "weight(0.6)|abundance(80)|difficulty(0)|head_armor(12)", "imodbits_cloth"),
        ("k4_npc_mariner_cap", "bnw", f"{TAG_K4} Northern Fleet Merchant-Mariner Cap", "tzar_sailor", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", 0, 160,
         "weight(0.6)|abundance(80)|difficulty(0)|head_armor(12)", "imodbits_cloth"),
        ("k4_npc_ironclad_waders", "bw", f"{TAG_K4} Iron-Shod Deep-Sea Captain Waders", "boot15", None,
         "itp_type_foot_armor|itp_merchandise|itp_attach_armature", 0, 1950,
         "weight(4.2)|abundance(25)|difficulty(8)|leg_armor(42)", "imodbits_armor"),
        ("k4_npc_heavy_deck_boots", "bw", f"{TAG_K4} Lead-Soled Boarding Deck Boots", "boot8", None,
         "itp_type_foot_armor|itp_merchandise|itp_attach_armature", 0, 1550,
         "weight(3.8)|abundance(30)|difficulty(7)|leg_armor(38)", "imodbits_armor"),

        # --- 9. K4 Phase 3 Innsmouth / Blackport Ladies' Gowns & Coastal Fisherwoman Dresses (11 brand-new!) ---
        ("k4_lady_gown_obsidian", "wov", f"{TAG_K4} Innsmouth Sea-Widow Obsidian Gown", "vampire_dress_1", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1850,
         "weight(2.2)|abundance(25)|body_armor(12)|leg_armor(6)", "imodbits_cloth"),
        ("k4_lady_gown_oxblood", "wov", f"{TAG_K4} Blackport Velvet Oxblood Gown", "vampire_dress_2", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1850,
         "weight(2.2)|abundance(25)|body_armor(12)|leg_armor(6)", "imodbits_cloth"),
        ("k4_lady_gown_dagon_black", "wov", f"{TAG_K4} Esoteric Order Silver-Black Ceremonial Gown", "vampire_dress_3", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 2100,
         "weight(2.4)|abundance(20)|body_armor(14)|leg_armor(6)", "imodbits_cloth"),
        ("k4_lady_gown_dagon_crimson", "wov", f"{TAG_K4} Deep-Tide Priestess Crimson Gown", "vampire_dress_4", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 2100,
         "weight(2.4)|abundance(20)|body_armor(14)|leg_armor(6)", "imodbits_cloth"),
        ("k4_lady_gown_harbor_b", "ve", f"{TAG_K4} Tihr Admiralty Salon Silk Gown", "court_dress2", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1750,
         "weight(2.0)|abundance(30)|body_armor(10)|leg_armor(5)", "imodbits_cloth"),
        ("k4_lady_gown_harbor_c", "ve", f"{TAG_K4} Sargoth Whale-Oil Baroness Gown", "court_dress3", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1750,
         "weight(2.0)|abundance(30)|body_armor(10)|leg_armor(5)", "imodbits_cloth"),
        ("k4_lady_gown_harbor_d", "ve", f"{TAG_K4} Wercheg Fog-Coast Noble Gown", "court_dress4", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1750,
         "weight(2.0)|abundance(30)|body_armor(10)|leg_armor(5)", "imodbits_cloth"),
        ("k4_lady_gown_storm_grey", "ve", f"{TAG_K4} Storm-Grey Harbor Merchant Lady Dress", "urban_dress3", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1100,
         "weight(1.8)|abundance(50)|body_armor(9)|leg_armor(4)", "imodbits_cloth"),
        ("k4_lady_gown_kelp_green", "ve", f"{TAG_K4} Kelp-Green Coastal Promenade Dress", "urban_dress4", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 1100,
         "weight(1.8)|abundance(50)|body_armor(9)|leg_armor(4)", "imodbits_cloth"),
        ("k4_lady_dress_fisher_a", "ve", f"{TAG_K4} Sea-Sage Port Fisherwoman Dress", "rural_dress1", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 420,
         "weight(1.5)|abundance(80)|body_armor(7)|leg_armor(4)", "imodbits_cloth"),
        ("k4_lady_dress_fisher_b", "ve", f"{TAG_K4} Salt-Mist Dockside Wool Dress", "rural_dress2", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", 0, 420,
         "weight(1.5)|abundance(80)|body_armor(7)|leg_armor(4)", "imodbits_cloth"),
    ]

    generated_lines = [
        "# Auto-generated by tools/pack_k4_whaler_gear.py",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "imodbits_none = 0",
        "imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened",
        "imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly",
        "imodbits_axe = imodbit_rusty | imodbit_chipped | imodbit_heavy | imodbit_balanced | imodbit_tempered",
        "imodbits_pick = imodbit_rusty | imodbit_chipped | imodbit_balanced | imodbit_tempered",
        "imodbits_shield = imodbit_cracked | imodbit_battered | imodbit_thick | imodbit_reinforced",
        "",
        "K4_WHALER_GEAR_ITEMS = [",
    ]
    manifest_entries = []

    for entry in item_specs:
        item_id, src_key, disp, mesh_arg, tfn, iflags, cap, price, stats, imods = entry
        packed_meshes = []
        if isinstance(mesh_arg, list):
            for mname, mbits in mesh_arg:
                new_m = ensure_mesh(src_key, mname, transform_fn=tfn)
                packed_meshes.append((new_m, mbits))
        else:
            new_m = ensure_mesh(src_key, mesh_arg, transform_fn=tfn)
            packed_meshes.append((new_m, 0))

        mesh_str = ", ".join(f'("{m}", {b if isinstance(b, int) else b})' for m, b in packed_meshes)
        generated_lines.append(
            f'  ["{item_id}", {disp!r}, [{mesh_str}], {iflags}, {cap}, {price}, {stats}, {imods}],'
        )
        manifest_entries.append({
            "source_mod": src_key.upper(),
            "new_itm": "itm_" + item_id,
            "display_name": disp,
            "meshes": [m for m, _ in packed_meshes],
        })

    append_k4_upgrade_assets(tex_raws, mat_raws, mesh_raws, generated_lines, manifest_entries, LAB_DIR)

    generated_lines.append("]")
    generated_lines.append("")

    # 1. Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    pig.build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    pig.build_brf(geo_brf, [("mesh", mesh_raws)])

    # 2. Update module.ini
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini_txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    if "load_mod_resource = k4_whaler_gear_mat" not in ini_txt:
        anchor = "load_mod_resource = khergit_west_geo"
        assert anchor in ini_txt, f"Missing anchor {anchor} in module.ini"
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = k4_whaler_gear_mat\nload_mod_resource = k4_whaler_gear_geo",
            1,
        )
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(ini_txt)

    # 3. Write k4_whaler_gear_items.py & wire into module_items.py
    py_path = os.path.join(MS_DIR, "k4_whaler_gear_items.py")
    with open(py_path, "w", encoding="utf-8") as f:
        f.write("\n".join(generated_lines))

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN K4 WHALER GEAR IMPORT ==="
    end_mk = "# === END K4 WHALER GEAR IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?", "", mi, flags=re.DOTALL)
    if "from k4_whaler_gear_items import K4_WHALER_GEAR_ITEMS" not in mi:
        mi = "from k4_whaler_gear_items import K4_WHALER_GEAR_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + K4_WHALER_GEAR_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi)

    # 4. Write manifest JSON
    man_path = os.path.join(TOOLS_DIR, "k4_whaler_gear_manifest.json")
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
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("=== K4 Whaler & Deep-Sea Diving Gear Pack Done ===")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))

    # 5. Ensure all newly referenced DDS textures >= 64px have full mipmaps & PoT dimensions
    sc = pig.scan_brf_file(mat_brf, store_raw=False)
    dds_cur_low = {f.lower(): f for f in os.listdir(lab_tex_dir) if f.lower().endswith(".dds")}
    repaired = 0
    for tn in sorted(sc["texture"]):
        fn = tn if tn.lower().endswith(".dds") else tn + ".dds"
        real_fn = dds_cur_low.get(fn.lower())
        if not real_fn:
            continue
        p = os.path.join(lab_tex_dir, real_fn)
        hdr = open(p, "rb").read(128)
        if len(hdr) < 128 or hdr[:4] != b"DDS ":
            continue
        h, w, _, _, mip = struct.unpack_from("<5I", hdr, 12)
        fcc = hdr[84:88]
        if max(w, h) < 64:
            continue
        nw = 1 << (w - 1).bit_length() if (w & (w - 1)) else w
        nh = 1 << (h - 1).bit_length() if (h & (h - 1)) else h
        if mip <= 1 or nw != w or nh != h:
            comp = "dxt5" if fcc in (b"DXT5", b"DXT3") else "dxt1"
            tmp = p + ".tmp.dds"
            cmd = ["magick", p]
            if (nw, nh) != (w, h):
                cmd += ["-resize", f"{nw}x{nh}!"]
            cmd += ["-define", f"dds:compression={comp}", "-define", "dds:mipmaps=12", tmp]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0 and os.path.isfile(tmp):
                os.replace(tmp, p)
                repaired += 1
            elif os.path.isfile(tmp):
                os.unlink(tmp)
    print("  Mipmap/PoT DDS repaired:", repaired)


if __name__ == "__main__":
    main()
