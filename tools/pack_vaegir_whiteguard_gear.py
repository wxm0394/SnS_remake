from pathlib import Path
#!/usr/bin/env python3
"""
Pack 1919-1923 White-Guard, Cossack & Metzengerstein assets for fac_kingdom_2 (Vaegir) overhaul.

Sources:
  - Civil War in Russia v0.26 by Newoh (CWR):
      13 White-Guard / Cossack uniforms (with .1/.2 built-in trouser submeshes),
      9 Papakha / Kubanka / White-Guard peaked caps,
      5 firearms & melee weapons (Mosin M1891/1910, Mosin Bayoneted, Mosin Dragoon Carbine,
      Nagant M1895 7-shot Revolver, Cossack M1881 Shashka).
  - Between Empires v1.0 (BE): 7.62x54mmR cartridge belt + projectile mesh for vaeg_rifle_ammo.
  - Barbed Wire (BW): 2 Coldblood Cossack/Tundra steeds (vitzland_horse_1, vitzland_horse_2).
  - Paradigm Chronomancer (PC): 3 Metzengerstein Black-Iron Chargers
      (mordor_warhorse01, mordor_warhorse02, and crimson-gunmetal recolored WPlatedCharger2Panzer).

Outputs:
  - Resource/vaegir_whiteguard_mat.brf
  - Resource/vaegir_whiteguard_geo.brf
  - Textures/*.dds (incl. vaeg_metz_panzer.dds)
  - module_system/vaegir_whiteguard_items.py
  - module_system/module_items.py (spliced before ccoop_new_items_end)
  - module.ini (load_mod_resource entries)
  - tools/vaegir_whiteguard_manifest.json
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

CWR_DIR = os.path.join(GAME_DIR, "Modules", "Civil War in Russia v0.26 by Newoh")
BE_DIR = os.path.join(GAME_DIR, "Modules", "Between Empires v1.0")
BW_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Barbed Wire"
PC_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Paradigm Chronomancer"
IT_DIR = os.path.join(GAME_DIR, "Modules", "In the Name of Jerusalem v1.6")

sys.path.insert(0, TOOLS_DIR)
from pack_innsmouth_gear import (
    build_brf,
    get_mesh_rig_and_tail,
    index_mod_brfs,
    load_core_shaders,
    md5_file,
    pack_tag,
    safe_shader,
    scan_brf_file,
    sibling_bases,
)

TAG_WG = "[VAEG/WG]"
TAG_MZ = "[VAEG/MZ]"
PREFIX = "vaeg_"
OUTPUT_BRFS = ("vaegir_whiteguard_mat.brf", "vaegir_whiteguard_geo.brf")

TRIG_RIFLE_SHOT = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_rifle_shot_003"),'
    '(position_move_y, pos1, 95),'
    '(particle_system_burst, "psys_rifle_sparks", pos1, 14),'
    '(particle_system_burst, "psys_muzzle_flash", pos1, 2),'
    '(particle_system_burst, "psys_rifle_smoke", pos1, 14)'
    '])]'
)

TRIG_CARBINE_SHOT = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_rifle_shot_003"),'
    '(position_move_y, pos1, 72),'
    '(particle_system_burst, "psys_rifle_sparks", pos1, 10),'
    '(particle_system_burst, "psys_muzzle_flash", pos1, 1),'
    '(particle_system_burst, "psys_rifle_smoke", pos1, 12)'
    '])]'
)

TRIG_NAGANT_SHOT = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_pistol_shot"),'
    '(position_move_x, pos1, 22),(position_move_y, pos1, 36),'
    '(particle_system_burst, "psys_pistol_smoke", pos1, 22)'
    '])]'
)

TRIG_SHOTGUN_SHOT = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_pistol_shot"),'
    '(position_move_y, pos1, 78),'
    '(particle_system_burst, "psys_muzzle_flash", pos1, 2),'
    '(particle_system_burst, "psys_pistol_smoke", pos1, 26)'
    '])]'
)

TRIG_FLAMER_SHOT = (
    '[(ti_on_weapon_attack, ['
    '(play_sound, "snd_bw_flamer_fire"),'
    '(position_move_y, pos1, 95),'
    '(particle_system_burst, "psys_flamer_fire", pos1, 85),'
    '(particle_system_burst, "psys_pistol_flare", pos1, 20)'
    '])]'
)

TRIG_BOTTLE_HIT = (
    '[(ti_on_missile_hit, ['
    '(play_sound, "snd_gourd_destroyed"),'
    '(play_sound, "snd_blunt_hit"),'
    '(particle_system_burst, "psys_gourd_smoke", pos1, 14)'
    '])]'
)


def save_dxt5_mipmapped(rgba_img: Image.Image, out_dds: str):
    w, h = rgba_img.size
    mips = int(np.log2(max(w, h))) + 1
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = tmp.name
    try:
        rgba_img.save(tmp_png)
        subprocess.check_call(
            [
                "convert",
                tmp_png,
                "-define",
                "dds:compression=dxt5",
                "-define",
                f"dds:mipmaps={mips}",
                out_dds,
            ]
        )
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)


def make_metzengerstein_panzer_dds(src_dds: str, out_dds: str):
    """Recolor bright silver WPlatedCharger2panzer.dds into blackened forged iron + subtle crimson-ember trim."""
    im = Image.open(src_dds).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    rgb = arr[:, :, :3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    # Deep smoked iron armor body; only sharpest highlight rivets/borders (>0.86) pick up dark blood-crimson trim
    edge_mask = np.clip((lum - 0.86) / 0.14, 0.0, 1.0)
    dark_iron = np.stack([lum * 0.22 + 0.02, lum * 0.19 + 0.02, lum * 0.20 + 0.02], axis=2)
    crimson_trim = np.stack([lum * 0.42 + 0.08, lum * 0.10, lum * 0.08], axis=2)
    out_rgb = dark_iron * (1.0 - 0.70 * edge_mask[:, :, None]) + crimson_trim * (0.70 * edge_mask[:, :, None])
    out_rgb = np.clip(out_rgb * 255.0, 0, 255).astype(np.uint8)
    out_rgba = np.dstack([out_rgb, np.full(lum.shape, 255, dtype=np.uint8)])
    save_dxt5_mipmapped(Image.fromarray(out_rgba, mode="RGBA"), out_dds)


def parse_mesh_counts_and_fix_weights(mflags, tail):
    """Inspect pos/vtx/tri counts; if rigged has 0-weight vertices, bind each to nearest weighted vertex."""
    o = 0
    pos_cnt = struct.unpack_from("<I", tail, o)[0]
    o += 4
    if pos_cnt == 0:
        return 0, 0, 0, tail, 0
    pos = [struct.unpack_from("<3f", tail, o + 12 * i) for i in range(pos_cnt)]
    o += 12 * pos_cnt
    bone_cnt = struct.unpack_from("<I", tail, o)[0]
    o += 4
    bones_start = o
    bones = []
    vw = [0.0] * pos_cnt
    vert_weights = [[] for _ in range(pos_cnt)]
    for _ in range(bone_cnt):
        bid = struct.unpack_from("<i", tail, o)[0]
        bc = struct.unpack_from("<I", tail, o + 4)[0]
        o += 8
        entries = []
        for _k in range(bc):
            vi, wt = struct.unpack_from("<if", tail, o)
            o += 8
            entries.append((vi, wt))
            if 0 <= vi < pos_cnt:
                vw[vi] += wt
                vert_weights[vi].append((bid, wt))
        bones.append((bid, entries))
    bones_end = o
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
    o += stride * vtx_cnt
    tri_cnt = struct.unpack_from("<i", tail, o)[0]
    if pos_cnt == 0 or vtx_cnt == 0 or tri_cnt <= 0:
        return pos_cnt, vtx_cnt, tri_cnt, tail, 0

    fixed = 0
    if bone_cnt > 0:
        unweighted = [i for i, w in enumerate(vw) if w < 0.01]
        if unweighted:
            weighted = [i for i, w in enumerate(vw) if w >= 0.01]
            assert weighted, "Mesh has bones but 0 weighted vertices!"
            bone_map = {bid: list(ents) for bid, ents in bones}
            for ui in unweighted:
                ux, uy, uz = pos[ui]
                best_wi = min(
                    weighted,
                    key=lambda wi: (pos[wi][0] - ux) ** 2 + (pos[wi][1] - uy) ** 2 + (pos[wi][2] - uz) ** 2,
                )
                for bid, wt in vert_weights[best_wi]:
                    bone_map.setdefault(bid, []).append((ui, wt))
                fixed += 1
            new_bones_buf = bytearray()
            for bid, _ in bones:
                ents = bone_map[bid]
                new_bones_buf.extend(struct.pack("<iI", bid, len(ents)))
                for vi, wt in ents:
                    new_bones_buf.extend(struct.pack("<if", vi, wt))
            tail = tail[:bones_start] + bytes(new_bones_buf) + tail[bones_end:]
    return pos_cnt, vtx_cnt, tri_cnt, tail, fixed


def preserve_lr_case(src_name: str, out_lower: str) -> str:
    """Keep uppercase _L / _R suffixes required by Warband static paired boots/gloves."""
    if src_name.endswith("_L") and out_lower.endswith("_l"):
        return out_lower[:-2] + "_L"
    if src_name.endswith("_R") and out_lower.endswith("_r"):
        return out_lower[:-2] + "_R"
    if src_name.endswith("_Lx") and out_lower.endswith("_lx"):
        return out_lower[:-3] + "_Lx"
    if src_name.endswith("_Rx") and out_lower.endswith("_rx"):
        return out_lower[:-3] + "_Rx"
    return out_lower


def build_ci_index(mod_dir):
    brf_idx, mbb = index_mod_brfs(mod_dir)
    ci_sec = {}
    for sec in ("texture", "material", "mesh"):
        ci_sec[sec] = {k.lower(): k for k in brf_idx[sec]}
    ci_mbb = {k.lower(): sorted(v) for k, v in mbb.items()}
    return brf_idx, mbb, ci_sec, ci_mbb


def main():
    core_shaders = load_core_shaders()

    common_res = {"texture": set(), "material": set(), "mesh": set()}
    for fn in os.listdir(os.path.join(GAME_DIR, "CommonRes")):
        if fn.lower().endswith(".brf"):
            try:
                sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
                for sec in common_res:
                    common_res[sec].update(k.lower() for k in sc[sec])
            except Exception:
                pass

    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in os.listdir(os.path.join(LAB_DIR, "Resource")):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            try:
                sc = scan_brf_file(os.path.join(LAB_DIR, "Resource", fn), store_raw=False)
                for sec in lab_existing:
                    lab_existing[sec].update(k.lower() for k in sc[sec])
            except Exception:
                pass

    sources = {}
    for key, mdir in (("cwr", CWR_DIR), ("be", BE_DIR), ("bw", BW_DIR), ("pc", PC_DIR), ("it", IT_DIR)):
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
            dds_md5_cache[low_name] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))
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

    # Pre-generate custom Metzengerstein recolored panzer texture
    metz_panzer_src = os.path.join(PC_DIR, "Textures", sources["pc"]["dds_low"]["wplatedcharger2panzer.dds"])
    metz_panzer_dds = "vaeg_metz_panzer.dds"
    make_metzengerstein_panzer_dds(metz_panzer_src, os.path.join(lab_tex_dir, metz_panzer_dds))
    dds_files_low[metz_panzer_dds.lower()] = metz_panzer_dds
    tex_raws.append(pack_tag(metz_panzer_dds) + struct.pack("<I", 0))
    seen_tex.add(metz_panzer_dds.lower())

    def ensure_tex(src_key, tref, allow_missing=True):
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
            if base_dds.lower() in common_res["texture"] or tref.lower() in common_res["texture"] or base_dds.lower() in root_dds_low or base_dds.lower() in lab_existing["texture"]:
                tex_rename[ckey] = tref
                return tref
            if allow_missing:
                tex_rename[ckey] = "none"
                return "none"
            raise RuntimeError(f"[{TAG_WG}] ({src_key}) Missing DDS {base_dds!r} (from {tref!r})")

        src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
        src_md5 = md5_file(src_dds_path)

        final_dds_name = base_dds
        final_tex_tag = cand
        need_copy = True

        if base_dds.lower() in dds_files_low:
            existing_fn, existing_md5 = get_lab_dds_md5(base_dds.lower())
            if existing_md5 == src_md5:
                need_copy = False
                final_dds_name = existing_fn
                final_tex_tag = existing_fn
            else:
                final_tex_tag = PREFIX + stem + ".dds"
                final_dds_name = final_tex_tag
        elif cand.lower() in common_res["texture"] or cand.lower() in lab_existing["texture"]:
            final_tex_tag = PREFIX + stem + ".dds"
            final_dds_name = final_tex_tag

        if need_copy:
            shutil.copy2(src_dds_path, os.path.join(lab_tex_dir, final_dds_name))
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, src_md5)

        if final_tex_tag.lower() not in seen_tex and final_tex_tag.lower() not in common_res["texture"] and final_tex_tag.lower() not in lab_existing["texture"]:
            tflags = brf_idx["texture"][real_tex_key][1] if real_tex_key in brf_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex.add(final_tex_tag.lower())

        mat_tex_ref = final_tex_tag if final_tex_tag != cand else (cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand)
        tex_rename[ckey] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(src_key, orig_mat, is_rigged, has_tangent, override_da=None):
        key = (src_key, orig_mat.lower(), bool(is_rigged), override_da or "")
        if key in mat_rename:
            return mat_rename[key]
        src = sources[src_key]
        brf_idx = src["brf_idx"]
        real_mat = src["ci_sec"]["material"].get(orig_mat.lower())
        if not real_mat:
            if orig_mat.lower() in common_res["material"] or orig_mat.lower() in lab_existing["material"]:
                mat_rename[key] = orig_mat
                return orig_mat
            raise RuntimeError(f"[{TAG_WG}] ({src_key}) Missing material {orig_mat!r}")

        minfo = dict(brf_idx["material"][real_mat])
        if override_da:
            da = override_da
            db, bu, en, sp = "none", "none", "none", "none"
        else:
            da = ensure_tex(src_key, minfo["da"], allow_missing=False)
            db = ensure_tex(src_key, minfo["db"], allow_missing=True)
            bu = ensure_tex(src_key, minfo["bu"], allow_missing=True)
            en = ensure_tex(src_key, minfo["en"], allow_missing=True)
            sp = ensure_tex(src_key, minfo["sp"], allow_missing=True)

        base_mat_name = PREFIX + real_mat + ("_crimson" if override_da else "")
        other_key = (src_key, orig_mat.lower(), not bool(is_rigged), override_da or "")
        if other_key in mat_rename or base_mat_name.lower() in seen_mat or base_mat_name.lower() in lab_existing["material"]:
            new_mat = base_mat_name + ("_rig" if is_rigged else "_stat")
            if new_mat.lower() in seen_mat:
                new_mat = f"{PREFIX}{src_key}_{real_mat}_{'rig' if is_rigged else 'stat'}"
        else:
            new_mat = base_mat_name

        minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"] = da, db, bu, en, sp
        new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        has_bu = bool(bu and bu.lower() != "none")
        has_sp = bool(sp and sp.lower() != "none")
        if new_sh == "tex_mul_color_alpha":
            new_sh = "specular_shader_skin" if (is_rigged and has_sp) else ("standart_shader_skin_nobump_nospec" if is_rigged else ("specular_shader" if has_sp else "standart_shader_nobump_nospec"))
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

        if new_mat.lower() not in seen_mat:
            rec = bytearray()
            rec.extend(pack_tag(new_mat))
            rec.extend(struct.pack("<I", minfo["flags"]))
            rec.extend(pack_tag(new_sh))
            for tf in (da, db, bu, en, sp):
                rec.extend(pack_tag(tf))
            rec.extend(minfo["tail16"])
            mat_raws.append(bytes(rec))
            seen_mat.add(new_mat.lower())
        mat_rename[key] = new_mat
        return new_mat

    def ensure_mesh(src_key, orig_base, new_base_override=None, override_da=None):
        if orig_base == "0":
            return "0"
        ckey = (src_key, orig_base.lower(), new_base_override or "", override_da or "")
        if ckey in mesh_rename:
            return mesh_rename[ckey]
        src = sources[src_key]
        brf_idx = src["brf_idx"]
        ci_mbb = src["ci_mbb"]
        real_base = src["ci_sec"]["mesh"].get(orig_base.lower())
        if not real_base:
            raise RuntimeError(f"[{TAG_WG}] ({src_key}) Missing mesh {orig_base!r}")

        target_base = new_base_override if new_base_override else preserve_lr_case(real_base, PREFIX + real_base.lower())
        bases_to_pack = []
        for sb_orig in sibling_bases(real_base):
            sb_low = sb_orig.lower()
            if sb_low in ci_mbb:
                bases_to_pack.append((sb_orig, sb_low))

        for sb_orig, sb in bases_to_pack:
            if new_base_override and sb == orig_base.lower():
                new_sb = preserve_lr_case(sb_orig, new_base_override)
            elif new_base_override:
                suf = sb[len(orig_base.lower()):]
                new_sb = preserve_lr_case(sb_orig, new_base_override + suf)
            else:
                new_sb = preserve_lr_case(sb_orig, PREFIX + sb)
            for sm in ci_mbb[sb]:
                suffix = sm[len(sb):]
                new_sm = new_sb + suffix
                minfo = brf_idx["mesh"][sm]
                _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
                pos_cnt, vtx_cnt, tri_cnt, tail, fixed_w = parse_mesh_counts_and_fix_weights(mflags, tail)
                if pos_cnt == 0 or vtx_cnt == 0 or tri_cnt <= 0:
                    continue
                if fixed_w:
                    print(f"  [{TAG_WG}] Fixed {fixed_w} unweighted vertices on rigged mesh {new_sm}")
                new_mat = ensure_material(src_key, orig_mat, is_rigged, minfo["has_tangent"], override_da=override_da)
                if new_sm.lower() not in seen_mesh:
                    rec = bytearray()
                    rec.extend(pack_tag(new_sm))
                    rec.extend(struct.pack("<I", mflags))
                    rec.extend(pack_tag(new_mat))
                    rec.extend(tail)
                    mesh_raws.append(bytes(rec))
                    seen_mesh.add(new_sm.lower())
            mesh_rename[(src_key, sb, new_base_override or "", override_da or "")] = new_sb
        mesh_rename[ckey] = target_base
        return target_base

    # Item Specifications
    item_specs = [
        # --- 1. 1919-1923 White-Guard & Cossack Uniforms (all full-leg via built-in .1/.2 pants or long coat) ---
        ("cwr", "vaeg_wg_volunteer", f"{TAG_WG} White Volunteer Tunic", "wa_volunteer", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 320,
         "weight(2.5)|abundance(80)|difficulty(0)|head_armor(0)|body_armor(13)|leg_armor(7)", "imodbits_cloth", None),
        ("cwr", "vaeg_wg_pvt_coat", f"{TAG_WG} White-Guard Soldier Coat", "wa_inf_pvt", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 440,
         "weight(3.0)|abundance(80)|difficulty(0)|head_armor(0)|body_armor(15)|leg_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_wg_veteran_coat", f"{TAG_WG} White-Guard Veteran Coat", "wa_veteran", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 620,
         "weight(3.2)|abundance(60)|difficulty(0)|head_armor(0)|body_armor(18)|leg_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_wg_kornilov_sgt", f"{TAG_WG} Kornilov Shock-Regiment Coat", "wa_inf_fw_kornil", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 980,
         "weight(3.8)|abundance(40)|difficulty(7)|head_armor(0)|body_armor(24)|leg_armor(11)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_kornilov_coat", f"{TAG_WG} Kornilov Officer Greatcoat", "gen_kornilov", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1650,
         "weight(4.0)|abundance(30)|difficulty(8)|head_armor(0)|body_armor(32)|leg_armor(16)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_markov_coat", f"{TAG_WG} Markov Black-Coat Uniform", "gen_markov", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1650,
         "weight(4.0)|abundance(30)|difficulty(8)|head_armor(0)|body_armor(32)|leg_armor(16)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_drozd_coat", f"{TAG_WG} Drozdovsky Crimson-Trim Uniform", "gen_drozd", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1250,
         "weight(3.5)|abundance(35)|difficulty(7)|head_armor(0)|body_armor(22)|leg_armor(10)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_wrangel_coat", f"{TAG_WG} Black Baron Cossack Greatcoat", "gen_wrangel", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1800,
         "weight(4.2)|abundance(25)|difficulty(7)|head_armor(0)|body_armor(26)|leg_armor(12)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_kolchak_coat", f"{TAG_WG} Supreme Ruler Winter Overcoat", "wa_kolchak", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 2600,
         "weight(4.5)|abundance(20)|difficulty(8)|head_armor(0)|body_armor(38)|leg_armor(18)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_dragoon_coat", f"{TAG_WG} Cossack Dragoon Tunic", "wa_cav_dragoon", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 780,
         "weight(3.5)|abundance(50)|difficulty(6)|head_armor(0)|body_armor(22)|leg_armor(10)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_rotm_coat", f"{TAG_WG} Rittmeister Cavalry Uniform", "wa_cav_s_rotm", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1300,
         "weight(3.8)|abundance(35)|difficulty(7)|head_armor(0)|body_armor(27)|leg_armor(12)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_colonel_coat", f"{TAG_WG} Carpathian Cherkeska Coat", "wa_cav_colonel", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1700,
         "weight(4.0)|abundance(30)|difficulty(7)|head_armor(0)|body_armor(29)|leg_armor(13)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_general_coat", f"{TAG_WG} White-Guard General Uniform", "wa_general", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 2400,
         "weight(4.0)|abundance(20)|difficulty(8)|head_armor(0)|body_armor(38)|leg_armor(18)", "imodbits_armor", None),

        # --- 2. Cossack Papakha / Kubanka / Peaked Caps ---
        ("cwr", "vaeg_papakha_black", f"{TAG_WG} Black Cossack Papakha", "wa_papakha", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 220,
         "weight(1.0)|abundance(80)|difficulty(0)|head_armor(13)", "imodbits_cloth", None),
        ("cwr", "vaeg_papakha_colonel", f"{TAG_WG} Officer White-Crown Papakha", "wa_papakha_white", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 420,
         "weight(1.2)|abundance(50)|difficulty(0)|head_armor(18)", "imodbits_cloth", None),
        ("cwr", "vaeg_kubanka_white", f"{TAG_WG} White-Guard Kubanka", "kubanka_white", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 280,
         "weight(1.0)|abundance(60)|difficulty(0)|head_armor(14)", "imodbits_cloth", None),
        ("cwr", "vaeg_kubanka_black", f"{TAG_WG} Black-Astrakhan Kubanka", "kubanka_01", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 280,
         "weight(1.0)|abundance(60)|difficulty(0)|head_armor(14)", "imodbits_cloth", None),
        ("cwr", "vaeg_kubanka_gray", f"{TAG_WG} Tundra Grey Kubanka", "kubanka", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 240,
         "weight(1.0)|abundance(70)|difficulty(0)|head_armor(13)", "imodbits_cloth", None),
        ("cwr", "vaeg_hetman_papakha", f"{TAG_WG} Boyar Hetman Fur Papakha", "hetman_papakha", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 480,
         "weight(1.2)|abundance(40)|difficulty(0)|head_armor(20)", "imodbits_cloth", None),
        ("cwr", "vaeg_markov_cap", f"{TAG_WG} Markov Black-Crown Peaked Cap", "wa_fura_markov", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 380,
         "weight(0.8)|abundance(50)|difficulty(0)|head_armor(16)", "imodbits_cloth", None),
        ("cwr", "vaeg_rotm_cap", f"{TAG_WG} White-Guard Cavalry Peaked Cap", "wa_fura_rotm", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 350,
         "weight(0.8)|abundance(55)|difficulty(0)|head_armor(16)", "imodbits_cloth", None),
        ("cwr", "vaeg_cossack_cap", f"{TAG_WG} Cossack Field Visor Cap", "merc_kazak_fura", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 240,
         "weight(0.8)|abundance(70)|difficulty(0)|head_armor(12)", "imodbits_cloth", None),

        # --- 3. Real 1919 Weapons: Mosin-Nagant, Nagant M1895, M1881 Shashka & 7.62x54mmR Ammo ---
        ("cwr", "vaeg_mosin_rifle", f"{TAG_WG} Mosin-Nagant M1891/1910 Rifle", [("mosin_a", 0), ("mosin_a_inv", "ixmesh_inventory")], None,
         "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back", 1350,
         "weight(4.0)|abundance(60)|difficulty(0)|hit_points(60)|spd_rtng(40)|shoot_speed(170)|max_ammo(5)|thrust_damage(56, pierce)|accuracy(88)",
         "imodbits_crossbow", TRIG_RIFLE_SHOT),
        ("cwr", "vaeg_mosin_bayonet", f"{TAG_WG} Mosin M1891/1910 Bayoneted Rifle", [("mos_bay_1910", 0)], None,
         "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back", 1950,
         "weight(4.3)|abundance(40)|difficulty(0)|hit_points(70)|spd_rtng(39)|shoot_speed(178)|max_ammo(5)|thrust_damage(60, pierce)|accuracy(90)",
         "imodbits_crossbow", TRIG_RIFLE_SHOT),
        ("cwr", "vaeg_mosin_carbine", f"{TAG_WG} Mosin M1907 Dragoon Carbine", [("mosin_cav", 0), ("mosin_cav_inv", "ixmesh_inventory")], None,
         "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back", 1150,
         "weight(3.5)|abundance(55)|difficulty(0)|hit_points(60)|spd_rtng(44)|shoot_speed(155)|max_ammo(5)|thrust_damage(46, pierce)|accuracy(80)",
         "imodbits_crossbow", TRIG_CARBINE_SHOT),
        ("cwr", "vaeg_nagant_revolver", f"{TAG_WG} Nagant M1895 7-Shot Revolver", [("nagant", 0)], None,
         "itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield",
         "itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right", 820,
         "weight(1.2)|abundance(70)|difficulty(0)|hit_points(50)|spd_rtng(54)|shoot_speed(165)|max_ammo(7)|thrust_damage(40, pierce)|accuracy(86)",
         "imodbits_crossbow", TRIG_NAGANT_SHOT),
        ("cwr", "vaeg_shashka_1881", f"{TAG_WG} Cossack M1881 Shashka Sabre", [("shashka_1881", 0)], None,
         "itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_secondary",
         "itc_scimitar|itcf_carry_sword_left_hip", 720,
         "weight(1.8)|abundance(65)|difficulty(7)|hit_points(130)|spd_rtng(96)|weapon_length(94)|swing_damage(28, cut)|thrust_damage(18, pierce)",
         "imodbits_sword_high", None),
        ("be", "vaeg_rifle_ammo", f"{TAG_WG} 7.62x54mmR Brass Cartridges",
         [("belt_ammo", 0), ("bullet_projectile", "ixmesh_flying_ammo"), ("belt_ammo", "ixmesh_inventory"), ("belt_ammo", "ixmesh_carry")], None,
         "itp_type_bullets|itp_merchandise|itp_can_penetrate_shield", "0", 210,
         "weight(1.5)|abundance(80)|weapon_length(3)|max_ammo(35)|thrust_damage(2, pierce)",
         "imodbits_missile", None),

        # --- 4. Tundra Cossack Steeds & Metzengerstein Black-Iron Chargers ---
        ("bw", "vaeg_cossack_horse_1", f"{TAG_WG} Tundra Don Bay Charger", "entenaii_horse_1", None,
         "itp_type_horse|itp_merchandise", "0", 950,
         "weight(0)|abundance(40)|difficulty(2)|body_armor(10)|hit_points(95)|horse_speed(40)|horse_maneuver(40)|horse_charge(13)|horse_scale(100)",
         "imodbits_horse_basic", None),
        ("bw", "vaeg_cossack_horse_2", f"{TAG_WG} Steppe Black-Mane Courser", "trezzo_horse_2", None,
         "itp_type_horse|itp_merchandise", "0", 1100,
         "weight(0)|abundance(35)|difficulty(3)|body_armor(12)|hit_points(105)|horse_speed(41)|horse_maneuver(42)|horse_charge(14)|horse_scale(100)",
         "imodbits_horse_basic", None),
        ("pc", "vaeg_metz_charger_1", f"{TAG_MZ} Metzengerstein Coal-Iron Steed", "mordor_warhorse01", None,
         "itp_type_horse|itp_merchandise", "0", 2400,
         "weight(0)|abundance(20)|difficulty(4)|body_armor(20)|hit_points(125)|horse_speed(39)|horse_maneuver(38)|horse_charge(20)|horse_scale(105)",
         "imodbits_horse_good", None),
        ("pc", "vaeg_metz_charger_2", f"{TAG_MZ} Metzengerstein Hellfire Demon Steed", "mordor_warhorse02", None,
         "itp_type_horse|itp_merchandise", "0", 3100,
         "weight(0)|abundance(15)|difficulty(4)|body_armor(24)|hit_points(135)|horse_speed(38)|horse_maneuver(37)|horse_charge(22)|horse_scale(106)",
         "imodbits_horse_good", None),
        ("pc", "vaeg_metz_charger_3", f"{TAG_MZ} Metzengerstein Crimson-Iron Panzer", "WPlatedCharger2Panzer", ("vaeg_metz_panzer_charger", metz_panzer_dds),
         "itp_type_horse|itp_merchandise", "0", 3600,
         "weight(0)|abundance(12)|difficulty(4)|body_armor(28)|hit_points(142)|horse_speed(37)|horse_maneuver(36)|horse_charge(24)|horse_scale(107)",
         "imodbits_horse_good", None),

        # --- 5. Cossack Cavalry & White-Guard Non-Swadian Coats / Boyar Coats ---
        ("cwr", "vaeg_cossack_tunic", f"{TAG_WG} Don Cossack Field Gymnasterka", "merc_kazak", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 620,
         "weight(3.2)|abundance(70)|difficulty(0)|head_armor(0)|body_armor(20)|leg_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_cossack_uryadnik", f"{TAG_WG} Cossack Uryadnik Coat", "wa_cav_j_uryad", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 880,
         "weight(3.5)|abundance(55)|difficulty(6)|head_armor(0)|body_armor(24)|leg_armor(11)", "imodbits_armor", None),
        ("cwr", "vaeg_black_cossack", f"{TAG_WG} Black-Cherkeska Cossack Coat", "unr_black_kozak", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1120,
         "weight(3.8)|abundance(50)|difficulty(7)|head_armor(0)|body_armor(28)|leg_armor(12)", "imodbits_armor", None),
        ("cwr", "vaeg_hetman_cherkeska", f"{TAG_WG} Black-Guard Hetman Cherkeska", "hetman_uniform", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1750,
         "weight(4.2)|abundance(30)|difficulty(7)|head_armor(0)|body_armor(33)|leg_armor(14)", "imodbits_armor", None),
        ("cwr", "vaeg_wg_trench_black", f"{TAG_WG} White-Guard Storm Trench Coat", "trench_coat_black", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1320,
         "weight(4.5)|abundance(40)|difficulty(7)|head_armor(0)|body_armor(26)|leg_armor(12)", "imodbits_armor", None),
        ("it", "vaeg_boyar_lamellar", f"{TAG_MZ} Carpathian Boyar Lamellar Coat", "rus_lamellar_a", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 2950,
         "weight(18.0)|abundance(25)|difficulty(8)|head_armor(0)|body_armor(54)|leg_armor(20)", "imodbits_armor", None),
        ("it", "vaeg_boyar_heavy_mail", f"{TAG_MZ} Boyar Heavy Hauberk Coat", "rus_heavy_mail", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 2500,
         "weight(16.0)|abundance(30)|difficulty(7)|head_armor(0)|body_armor(49)|leg_armor(18)", "imodbits_armor", None),

        # --- 6. Carpathian Boyar Iron Masks, Russian Adrian Steel Helms & Tall Kuchmas ---
        ("it", "vaeg_litchina_helm", f"{TAG_MZ} Carpathian Litchina Iron-Mask Shishak", "litchina_helm", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature", "0", 1850,
         "weight(3.2)|abundance(30)|difficulty(8)|head_armor(54)", "imodbits_armor", None),
        ("it", "vaeg_boyar_mask_helm", f"{TAG_MZ} Boyar Visored Iron-Mask Helm", "byz_helmet_mask", None,
         "itp_type_head_armor|itp_merchandise|itp_covers_head", "0", 1450,
         "weight(2.8)|abundance(35)|difficulty(7)|head_armor(50)", "imodbits_armor", None),
        ("cwr", "vaeg_adrian_helm", f"{TAG_WG} White-Guard M1916 Steel Adrian", "adrian_helm", None,
         "itp_type_head_armor|itp_merchandise|itp_fit_to_head", "0", 620,
         "weight(1.8)|abundance(65)|difficulty(0)|head_armor(28)", "imodbits_armor", None),
        ("cwr", "vaeg_kuchma_fur", f"{TAG_WG} Cossack Tall Astrakhan Kuchma", "unr_kuchma", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 340,
         "weight(1.1)|abundance(60)|difficulty(0)|head_armor(18)", "imodbits_cloth", None),
        ("cwr", "vaeg_papakha_black_fur", f"{TAG_WG} Steppe Cossack Rough Papakha", "papakha_bas", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 290,
         "weight(1.1)|abundance(65)|difficulty(0)|head_armor(16)", "imodbits_cloth", None),

        # --- 7. Authentic Russian Puttees, Marching Boots & Cossack Jackboots (STATIC _L/_R -> NO itp_attach_armature!) ---
        ("cwr", "vaeg_serf_puttees", f"{TAG_WG} Tundra Felt Puttees", "wrap_boot_L", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian", "0", 110,
         "weight(0.9)|abundance(90)|difficulty(0)|leg_armor(11)", "imodbits_cloth", None),
        ("cwr", "vaeg_infantry_boots", f"{TAG_WG} White-Guard Marching Boots", "inf_boot_L", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian", "0", 260,
         "weight(1.2)|abundance(80)|difficulty(0)|leg_armor(15)", "imodbits_cloth", None),
        ("cwr", "vaeg_cossack_boots", f"{TAG_WG} Cossack Leather Riding Boots", "cav_boot_a_L", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian", "0", 390,
         "weight(1.4)|abundance(70)|difficulty(0)|leg_armor(18)", "imodbits_armor", None),
        ("cwr", "vaeg_black_cav_boots", f"{TAG_WG} Black-Guard Officer Jackboots", "bc_boot_L", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian", "0", 540,
         "weight(1.6)|abundance(50)|difficulty(0)|leg_armor(22)", "imodbits_armor", None),
        ("lab_ref", "vaeg_cossack_gloves", f"{TAG_WG} Cossack Leather Riding Gloves", [("leather_gloves_L", 0)], None,
         "itp_type_hand_armor|itp_merchandise|itp_civilian", "0", 180,
         "weight(0.4)|abundance(85)|difficulty(0)|body_armor(4)", "imodbits_cloth", None),

        # --- 8. Pure-Melee Bayonet-Charge Mosin ("Grey Cattle"), Cossack Pike & Fixed Shootable Firearms ---
        ("cwr", "vaeg_mosin_bayonet_melee", f"{TAG_WG} Bayoneted Mosin (Bayonet Charge)", [("mos_bay_1910", 0)], None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_two_handed|itp_wooden_parry",
         "itc_staff|itcf_carry_spear", 780,
         "weight(4.3)|abundance(60)|difficulty(0)|hit_points(110)|spd_rtng(94)|weapon_length(155)|swing_damage(27, blunt)|thrust_damage(36, pierce)",
         "imodbits_polearm", None),
        ("cwr", "vaeg_cossack_pike", f"{TAG_WG} Cossack 2.7m Cavalry Pike", [("pike_cav", 0)], None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_couchable",
         "itc_greatlance|itcf_carry_spear", 680,
         "weight(2.8)|abundance(55)|difficulty(7)|hit_points(95)|spd_rtng(76)|weapon_length(255)|thrust_damage(25, pierce)",
         "imodbits_polearm", None),
        ("lab_ref", "vaeg_trench_shotgun", f"{TAG_WG} Carpathian M1882 Trench Shotgun", [("inns_bw_spencer_m1882", 0)], None,
         "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back", 1750,
         "weight(4.0)|abundance(50)|difficulty(0)|hit_points(70)|spd_rtng(62)|shoot_speed(155)|max_ammo(6)|thrust_damage(54, pierce)|accuracy(72)",
         "imodbits_crossbow", TRIG_SHOTGUN_SHOT),
        ("lab_ref", "vaeg_metford_heavy", f"{TAG_MZ} Boyar Engraved Metford Heavy Rifle", [("bw_sp_metford_sniper_fancy", 0)], None,
         "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back", 3400,
         "weight(5.0)|abundance(20)|difficulty(0)|hit_points(80)|spd_rtng(36)|shoot_speed(185)|max_ammo(8)|thrust_damage(70, pierce)|accuracy(93)",
         "imodbits_crossbow", TRIG_RIFLE_SHOT),
        ("lab_ref", "vaeg_red_death_flamer", f"{TAG_MZ} Red-Death Brass Napalm Projector", [("bw_sp_ash_flamethrower", 0)], None,
         "itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back", 3400,
         "weight(5.0)|abundance(20)|difficulty(0)|hit_points(100)|spd_rtng(66)|shoot_speed(55)|max_ammo(25)|thrust_damage(44, cut)|accuracy(65)",
         "imodbits_crossbow", TRIG_FLAMER_SHOT),
        ("lab_ref", "vaeg_flame_ammo", f"{TAG_MZ} Alchemical Napalm Canisters", [("inns_bw_ammobelt", 0), ("inns_bw_buckshot_missile", "ixmesh_flying_ammo"), ("inns_bw_ammobelt", "ixmesh_inventory"), ("inns_bw_ammobelt", "ixmesh_carry")], None,
         "itp_type_bullets|itp_merchandise|itp_can_penetrate_shield", "0", 480,
         "weight(2.2)|abundance(40)|weapon_length(3)|max_ammo(20)|thrust_damage(12, cut)",
         "imodbits_missile", None),
        ("lab_ref", "vaeg_vodka_bottle", f"{TAG_WG} Empty Vodka Bottle", [("ale_bottle", 0)], None,
         "itp_type_thrown|itp_merchandise|itp_primary",
         "itcf_throw_stone", 120,
         "weight(2.0)|abundance(90)|difficulty(0)|spd_rtng(98)|shoot_speed(28)|weapon_length(12)|max_ammo(5)|thrust_damage(26, blunt)",
         "imodbits_missile", TRIG_BOTTLE_HIT),

        # --- 9. 1919 Russian Civilian Women, Men & Peasant Wear (replaces all Calradian medieval villagers) ---
        ("cwr", "vaeg_fem_dress_blue", f"{TAG_WG} Blue Russian Winter Dress", "cwr_blue_dress_young", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 360,
         "weight(2.5)|abundance(70)|difficulty(0)|head_armor(0)|body_armor(12)|leg_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_dress_brown", f"{TAG_WG} Brown Wool Townswoman Dress", "cwr_brown_dress", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 360,
         "weight(2.5)|abundance(70)|difficulty(0)|head_armor(0)|body_armor(12)|leg_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_dress_red", f"{TAG_WG} Crimson Velvet Parlor Dress", "cwr_red_dress", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 480,
         "weight(2.8)|abundance(60)|difficulty(0)|head_armor(0)|body_armor(14)|leg_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_dress_black", f"{TAG_WG} Black Mourning Winter Gown", "female_dress_black", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 520,
         "weight(2.8)|abundance(60)|difficulty(0)|head_armor(0)|body_armor(15)|leg_armor(10)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_dress_green", f"{TAG_WG} Forest-Green City Skirt", "female_dress_green", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 420,
         "weight(2.6)|abundance(65)|difficulty(0)|head_armor(0)|body_armor(13)|leg_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_komissar_dress", f"{TAG_WG} Black Leather Overcoat Dress", "cwr_komissar_dress", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 680,
         "weight(3.2)|abundance(45)|difficulty(0)|head_armor(0)|body_armor(18)|leg_armor(10)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_komissar_grey", f"{TAG_WG} Grey Wool Commissar Coat-Dress", "cwr_komissar_dress_grey", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 620,
         "weight(3.2)|abundance(50)|difficulty(0)|head_armor(0)|body_armor(17)|leg_armor(10)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_nurse_dress", f"{TAG_WG} Sisters-of-Mercy Winter Habit", "sister_cross_dress", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 380,
         "weight(2.5)|abundance(60)|difficulty(0)|head_armor(0)|body_armor(12)|leg_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_noble_blue", f"{TAG_WG} Boyar Lady Sapphire Salon Coat", "female_cloth_noble", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 920,
         "weight(3.0)|abundance(35)|difficulty(0)|head_armor(0)|body_armor(18)|leg_armor(12)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_noble_brown", f"{TAG_WG} Boyar Lady Fur-Trim Salon Coat", "female_cloth_noble_brown", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 920,
         "weight(3.0)|abundance(35)|difficulty(0)|head_armor(0)|body_armor(18)|leg_armor(12)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_kerchief", f"{TAG_WG} Russian Peasant Babushka Kerchief", "female_kerchief", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian", "0", 90,
         "weight(0.4)|abundance(90)|difficulty(0)|head_armor(6)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_hat_black", f"{TAG_WG} Black Velvet Ladies Hat", "female_hat_black", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian", "0", 240,
         "weight(0.6)|abundance(60)|difficulty(0)|head_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_hat_brown", f"{TAG_WG} Brown Felt Ladies Cloche", "female_hat_brown", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian", "0", 220,
         "weight(0.6)|abundance(65)|difficulty(0)|head_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_hat_green", f"{TAG_WG} Emerald Feather Ladies Hat", "female_hat_green", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian", "0", 240,
         "weight(0.6)|abundance(60)|difficulty(0)|head_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_hat_blue", f"{TAG_WG} Navy Feather Ladies Hat", "female_hat_blue", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian", "0", 240,
         "weight(0.6)|abundance(60)|difficulty(0)|head_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_hat_a", f"{TAG_WG} Silver-Brooch Noblewoman Hat", "cwr_female_hat_a", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian", "0", 310,
         "weight(0.6)|abundance(45)|difficulty(0)|head_armor(10)", "imodbits_cloth", None),
        ("cwr", "vaeg_fem_shoes", f"{TAG_WG} Ladies Buttoned Ankle Shoes", "female_shoes", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian|itp_attach_armature", "0", 180,
         "weight(0.8)|abundance(80)|difficulty(0)|leg_armor(10)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_coat_a", f"{TAG_WG} Russian Burgher Heavy Overcoat", "civilian_a", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 280,
         "weight(2.8)|abundance(80)|difficulty(0)|head_armor(0)|body_armor(12)|leg_armor(7)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_coat_b", f"{TAG_WG} Petrograd Waistcoat & Jacket", "civilian_b", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 340,
         "weight(2.8)|abundance(75)|difficulty(0)|head_armor(0)|body_armor(13)|leg_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_coat_c", f"{TAG_WG} Boyar City Bourgeois Frock", "civilian_c", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 420,
         "weight(2.8)|abundance(65)|difficulty(0)|head_armor(0)|body_armor(14)|leg_armor(9)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_blouse_a", f"{TAG_WG} Grey Kosovorotka Worker Shirt", "civilian_blouse_a", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 160,
         "weight(2.0)|abundance(90)|difficulty(0)|head_armor(0)|body_armor(10)|leg_armor(6)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_blouse_b", f"{TAG_WG} Dark Kosovorotka Artisan Shirt", "civilian_blouse_b", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 160,
         "weight(2.0)|abundance(90)|difficulty(0)|head_armor(0)|body_armor(10)|leg_armor(6)", "imodbits_cloth", None),
        ("cwr", "vaeg_peasant_a", f"{TAG_WG} Siberian Peasant Tulup Coat", "peasant_costume_a", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 140,
         "weight(2.4)|abundance(95)|difficulty(0)|head_armor(0)|body_armor(10)|leg_armor(6)", "imodbits_cloth", None),
        ("cwr", "vaeg_peasant_b", f"{TAG_WG} White-Linen Villager Rubakha", "peasant_costume_b", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 120,
         "weight(2.0)|abundance(95)|difficulty(0)|head_armor(0)|body_armor(9)|leg_armor(5)", "imodbits_cloth", None),
        ("cwr", "vaeg_peasant_c", f"{TAG_WG} Brown Muzhik Winter Kaftan", "peasant_costume_c", None,
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 150,
         "weight(2.4)|abundance(95)|difficulty(0)|head_armor(0)|body_armor(11)|leg_armor(6)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_fura", f"{TAG_WG} Petrograd Fedora Brim Hat", "civilian_fura", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 150,
         "weight(0.6)|abundance(85)|difficulty(0)|head_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_fura_b", f"{TAG_WG} Russian Worker Flat Cap", "civilian_fura_b", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 130,
         "weight(0.5)|abundance(90)|difficulty(0)|head_armor(7)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_bowler", f"{TAG_WG} Merchant Derby Bowler Hat", "cwr_bowl_hat", None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 180,
         "weight(0.6)|abundance(80)|difficulty(0)|head_armor(8)", "imodbits_cloth", None),
        ("cwr", "vaeg_civ_boots", f"{TAG_WG} Russian Burgher Leather Shoes", "civ_boots_L", None,
         "itp_type_foot_armor|itp_merchandise|itp_civilian", "0", 190,
         "weight(1.0)|abundance(90)|difficulty(0)|leg_armor(10)", "imodbits_cloth", None),
    ]

    generated_lines = [
        "# Auto-generated by tools/pack_vaegir_whiteguard_gear.py",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened",
        "imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly",
        "imodbits_missile = imodbit_bent | imodbit_large_bag",
        "imodbits_polearm = imodbit_cracked | imodbit_bent | imodbit_balanced",
        "imodbits_crossbow = imodbit_cracked | imodbit_bent | imodbit_masterwork",
        "imodbits_sword_high = imodbit_rusty | imodbit_chipped | imodbit_balanced | imodbit_tempered | imodbit_masterwork",
        "imodbits_horse_basic = imodbit_swaybacked | imodbit_lame | imodbit_spirited | imodbit_heavy | imodbit_stubborn",
        "imodbits_horse_good = imodbit_spirited | imodbit_heavy",
        "",
        "VAEGIR_WHITEGUARD_ITEMS = [",
    ]
    manifest_entries = []

    for entry in item_specs:
        src_key, item_id, disp, mesh_or_list, custom_override, iflags, cap, price, stats, imods, trig = entry
        packed_meshes = []
        if src_key == "lab_ref":
            for mname, mbits in mesh_or_list:
                packed_meshes.append((mname, mbits))
        elif isinstance(mesh_or_list, list):
            for mname, mbits in mesh_or_list:
                # Only pack inventory mesh if present in source BRFs, else fallback to primary
                ci_m = sources[src_key]["ci_sec"]["mesh"]
                if mname.lower() not in ci_m:
                    mname = mesh_or_list[0][0]
                new_m = ensure_mesh(src_key, mname)
                packed_meshes.append((new_m, mbits))
        else:
            if custom_override:
                new_m_name, override_da = custom_override
                new_m = ensure_mesh(src_key, mesh_or_list, new_base_override=new_m_name, override_da=override_da)
            else:
                new_m = ensure_mesh(src_key, mesh_or_list)
            packed_meshes.append((new_m, 0))

        mesh_str = ", ".join(f'("{m}", {b if isinstance(b, int) else b})' for m, b in packed_meshes)
        trig_part = f", {trig}" if trig else ""
        generated_lines.append(
            f'  ["{item_id}", {disp!r}, [{mesh_str}], {iflags}, {cap}, {price}, {stats}, {imods}{trig_part}],'
        )
        manifest_entries.append({
            "source_mod": src_key.upper(),
            "new_itm": "itm_" + item_id,
            "display_name": disp,
            "meshes": [m for m, _ in packed_meshes],
        })

    generated_lines.append("]")
    generated_lines.append("")

    # 1. Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # 2. Update module.ini
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini_txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    if "load_mod_resource = vaegir_whiteguard_mat" not in ini_txt:
        anchor = "load_mod_resource = swadia_electro_mounts_geo"
        assert anchor in ini_txt, f"Missing anchor {anchor} in module.ini"
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = vaegir_whiteguard_mat\nload_mod_resource = vaegir_whiteguard_geo",
            1,
        )
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(ini_txt)

    # 3. Write vaegir_whiteguard_items.py & wire into module_items.py
    py_path = os.path.join(MS_DIR, "vaegir_whiteguard_items.py")
    with open(py_path, "w", encoding="utf-8") as f:
        f.write("\n".join(generated_lines))

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN VAEGIR WHITEGUARD IMPORT ==="
    end_mk = "# === END VAEGIR WHITEGUARD IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?", "", mi, flags=re.DOTALL)
    if "from vaegir_whiteguard_items import VAEGIR_WHITEGUARD_ITEMS" not in mi:
        mi = "from vaegir_whiteguard_items import VAEGIR_WHITEGUARD_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + VAEGIR_WHITEGUARD_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi)

    # 4. Write manifest JSON
    man_path = os.path.join(TOOLS_DIR, "vaegir_whiteguard_manifest.json")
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

    print("=== Vaegir White-Guard & Metzengerstein Pack Done ===")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
