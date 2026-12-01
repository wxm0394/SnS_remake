from pathlib import Path
#!/usr/bin/env python3
"""
Pre-Phase 1 Asset Packer for fac_kingdom_5 (Rhodok -> The Salem Puritan Inquisition).

Strict Rules:
  - ZERO SolidAndShadeWB assets.
  - ZERO K1-K4 mesh overlap & ZERO modification to K1-K4 troops/lords.
  - Dedicated `k5_`-prefixed DDS textures, materials, and meshes in:
      Resource/k5_inquisition_gear_mat.brf
      Resource/k5_inquisition_gear_geo.brf
      module_system/k5_inquisition_gear_items.py
  - Custom Charcoal-Black & Dark-Mithril texture recoloring applied to:
      * S2 (cultist_shield_hvy): desaturate bright yellow cross -> antique dark silver/pewter
      * S4 (church_shield): darken glaring white field -30%
      * A2 (church_executioner), A4 (inquisition_guard),
        A5 (church_paladin), A6 (church_novice_2):
          bright yellow trims -> cold dark mithril/steel;
          glaring #FFFFFF white robes/cloaks -> darkened 45-50% smoky charcoal/dark silver-ash.
  - Physical 3D reach scaling on P1 (pendulum_axe), P5 (rrr_polehammer1), P7 (executioner_axe)
    so ALL 10 K5 polearms physically match 165-210cm reach.
  - Linux OpenGL-safe shaders (strict rigged=_skin / static=non-skin) + PoT mipmapped DDS.
"""

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys

from PIL import Image

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

SOURCES_DIRS = {
    "wov": os.path.join(GAME_DIR, "Modules", "World of Vasnar"),
    "per": os.path.join(GAME_DIR, "Modules", "Perisno_1.3.6"),
    "pop": os.path.join(GAME_DIR, "Modules", "Prophesy of Pendor V3.9.5"),
    "srml": os.path.join(GAME_DIR, "Modules", "SRML 0.76 RTS NC1.7"),
    "tld": os.path.join(GAME_DIR, "Modules", "TLD"),
}

sys.path.insert(0, TOOLS_DIR)
import pack_innsmouth_gear as pig
from pack_vaegir_whiteguard_gear import (
    build_ci_index,
    parse_mesh_counts_and_fix_weights,
    preserve_lr_case,
)
from pack_k4_whaler_gear import strict_safe_shader

TAG_K5 = "[K5/SALEM]"
PREFIX = "k5_"
OUTPUT_BRFS = ("k5_inquisition_gear_mat.brf", "k5_inquisition_gear_geo.brf")


def transform_static_mesh_aniso(mflags, tail, sx=1.0, sy=1.0, sz=1.0, dx=0.0, dy=0.0, dz=0.0):
    """Scale & shift vertices (and renormalize normals) on a static (bone_cnt==0) mesh tail."""
    o = 0
    pos_cnt = struct.unpack_from("<I", tail, o)[0]
    o += 4
    buf = bytearray(tail)
    for i in range(pos_cnt):
        x, y, z = struct.unpack_from("<3f", tail, o + 12 * i)
        struct.pack_into("<3f", buf, o + 12 * i, x * sx + dx, y * sy + dy, z * sz + dz)
    o += 12 * pos_cnt
    bone_cnt = struct.unpack_from("<I", tail, o)[0]
    assert bone_cnt == 0, "transform_static_mesh_aniso only supports static meshes"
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
    isx, isy, isz = 1.0 / sx, 1.0 / sy, 1.0 / sz
    for i in range(vtx_cnt):
        voff = o + i * stride
        nx, ny, nz = struct.unpack_from("<3f", buf, voff + 8)
        tx, ty, tz = nx * isx, ny * isy, nz * isz
        ln = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        struct.pack_into("<3f", buf, voff + 8, tx / ln, ty / ln, tz / ln)
    return bytes(buf)


def recolor_dds_file(src_dds, dst_dds, mode):
    """
    Decode DDS via ImageMagick, apply pixel-accurate Puritan Charcoal-Black / Dark-Mithril
    wash in Python PIL, then re-encode to PoT mipmapped DDS.
    Modes:
      - 's2_cross': Desaturate bright yellow cross on cultist_shield_hvy -> antique dark silver / pewter-bronze.
      - 's4_darken_white': Darken glaring white field on church_shield by ~30%.
      - 'armor_charcoal_mithril': For A2, A4, A5, A6:
          * Bright yellow/gold trims -> cold dark mithril/steel (desaturated cool silver-grey)
          * Glaring white/near-white cloth -> darkened 45-50% into smoky charcoal-grey / dark silver-ash
    """
    tmp_in = dst_dds + ".in.png"
    tmp_out = dst_dds + ".out.png"
    subprocess.run(["magick", src_dds, tmp_in], check=True)
    im = Image.open(tmp_in).convert("RGBA")
    w, h = im.size
    px = im.load()

    if mode == "s2_cross":
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                # Bright yellow/gold cross pixels: high R & G, low B
                if r > 95 and g > 70 and (r - b) > 28 and (g - b) > 15:
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
                    # Antique dark silver / subtle cold bronze-pewter
                    nr = int(min(255, lum * 0.62))
                    ng = int(min(255, lum * 0.61))
                    nb = int(min(255, lum * 0.60))
                    px[x, y] = (nr, ng, nb, a)
    elif mode == "s4_darken_white":
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                mx = max(r, g, b)
                mn = min(r, g, b)
                sat = (mx - mn) / float(mx) if mx > 0 else 0.0
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                if lum > 115 and sat < 0.28:
                    # Smoothly darken white/light-grey by 30-34%
                    t = min(1.0, (lum - 115.0) / 80.0)
                    f = 1.0 - 0.33 * t
                    px[x, y] = (int(r * f * 0.97), int(g * f * 0.98), int(b * f * 1.01), a)
    elif mode == "armor_charcoal_mithril":
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                mx = max(r, g, b)
                mn = min(r, g, b)
                sat = (mx - mn) / float(mx) if mx > 0 else 0.0
                lum = 0.299 * r + 0.587 * g + 0.114 * b

                # 1. Yellow / gold / ochre shoulders & trims -> cold dark mithril steel
                is_yellow = (r > 85 and g > 62 and (r - b) > 24 and (g - b) > 14 and r >= g * 0.85)
                if is_yellow:
                    # Smooth blend based on yellowness strength
                    yw = min(1.0, ((r - b) - 24.0) / 45.0)
                    # Cold dark mithril target: cool blue-silver steel, darkened ~36%
                    mr = lum * 0.60
                    mg = lum * 0.64
                    mb = lum * 0.71
                    nr = int(r * (1.0 - yw) + mr * yw)
                    ng = int(g * (1.0 - yw) + mg * yw)
                    nb = int(b * (1.0 - yw) + mb * yw)
                    px[x, y] = (max(0, min(255, nr)), max(0, min(255, ng)), max(0, min(255, nb)), a)
                # 2. Glaring pure white / off-white cloth -> smoky charcoal / dark silver-ash (-46% to -50%)
                elif lum > 105 and sat < 0.30:
                    t = min(1.0, (lum - 105.0) / 95.0)
                    # At pure white (lum=255), multiplier = 0.50 (~#7C8088 smoky charcoal silver)
                    f = 1.0 - 0.49 * t
                    # Slight desaturation & cool charcoal tint
                    nr = (r * 0.55 + lum * 0.45) * f * 0.96
                    ng = (g * 0.55 + lum * 0.45) * f * 0.98
                    nb = (b * 0.55 + lum * 0.45) * f * 1.03
                    px[x, y] = (max(0, min(255, int(nr))), max(0, min(255, int(ng))), max(0, min(255, int(nb))), a)
                # 3. Also slightly mute overly bright warm creams/beiges if any remain
                elif lum > 140 and sat < 0.45 and r > b:
                    t = min(1.0, (lum - 140.0) / 80.0)
                    f = 1.0 - 0.40 * t
                    nr = (r * 0.45 + lum * 0.55) * f * 0.96
                    ng = (g * 0.45 + lum * 0.55) * f * 0.98
                    nb = (b * 0.45 + lum * 0.55) * f * 1.03
                    px[x, y] = (max(0, min(255, int(nr))), max(0, min(255, int(ng))), max(0, min(255, int(nb))), a)

    im.save(tmp_out)
    # Check original DDS compression
    hdr = open(src_dds, "rb").read(128)
    fcc = hdr[84:88] if len(hdr) >= 128 else b"DXT1"
    comp = "dxt5" if fcc in (b"DXT5", b"DXT3") else "dxt1"
    nw = 1 << (w - 1).bit_length() if (w & (w - 1)) else w
    nh = 1 << (h - 1).bit_length() if (h & (h - 1)) else h
    cmd = ["magick", tmp_out]
    if (nw, nh) != (w, h):
        cmd += ["-resize", f"{nw}x{nh}!"]
    cmd += ["-define", f"dds:compression={comp}", "-define", "dds:mipmaps=12", dst_dds]
    subprocess.run(cmd, check=True)
    for ftmp in (tmp_in, tmp_out):
        if os.path.exists(ftmp):
            os.remove(ftmp)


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
    recolored_log = []

    def ensure_tex(src_key, tref, recol_mode=None):
        if not tref or tref.lower() == "none":
            return "none"
        ckey = (src_key, tref.lower(), recol_mode or "")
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
            if cand.lower() in common_res["texture"] or base_dds.lower() in common_res["texture"]:
                tex_rename[ckey] = tref
                return tref
            if base_dds.lower() in dds_files_low or base_dds.lower() in root_dds_low:
                final_tex_tag = dds_files_low.get(base_dds.lower()) or root_dds_low.get(base_dds.lower())
                if final_tex_tag.lower() not in seen_tex:
                    tex_raws.append(pig.pack_tag(final_tex_tag) + struct.pack("<I", 0))
                    seen_tex.add(final_tex_tag.lower())
                tex_rename[ckey] = final_tex_tag
                return final_tex_tag
            raise RuntimeError(f"[{TAG_K5}] ({src_key}) Missing DDS for texture {tref!r}")

        src_dds_path = os.path.join(mod_tex_dir, src_dds_name)

        if recol_mode:
            # Always emit a dedicated k5_-prefixed recolored DDS so we NEVER mutate shared/original textures!
            final_dds_name = f"{PREFIX}recol_{recol_mode}_{stem.lower()}.dds"
            final_tex_tag = final_dds_name
            dst_path = os.path.join(lab_tex_dir, final_dds_name)
            recolor_dds_file(src_dds_path, dst_path, recol_mode)
            recolored_log.append((src_dds_name, final_dds_name, recol_mode))
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, pig.md5_file(dst_path))
            if final_tex_tag.lower() not in seen_tex:
                tflags = brf_idx["texture"][real_tex_key][1] if real_tex_key in brf_idx["texture"] else 0
                tex_raws.append(pig.pack_tag(final_tex_tag) + struct.pack("<I", tflags))
                seen_tex.add(final_tex_tag.lower())
            tex_rename[ckey] = final_tex_tag
            return final_tex_tag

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
            and final_tex_tag[:-4].lower() not in common_res["texture"]
        ):
            tflags = brf_idx["texture"][real_tex_key][1] if real_tex_key in brf_idx["texture"] else 0
            tex_raws.append(pig.pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex.add(final_tex_tag.lower())

        mat_tex_ref = final_tex_tag
        tex_rename[ckey] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(src_key, orig_mat, is_rigged, has_tangent, recol_mode=None):
        ckey = (src_key, orig_mat.lower(), bool(is_rigged), recol_mode or "")
        if ckey in mat_rename:
            return mat_rename[ckey]
        src = sources[src_key]
        real_mat = src["ci_sec"]["material"].get(orig_mat.lower())
        if not real_mat:
            if orig_mat.lower() in common_res["material"] or orig_mat.lower() in lab_existing["material"]:
                mat_rename[ckey] = orig_mat
                return orig_mat
            raise RuntimeError(f"[{TAG_K5}] ({src_key}) Missing material {orig_mat!r}")
        minfo = src["brf_idx"]["material"][real_mat]
        suf = "" if is_rigged else "_stat"
        rsuf = f"_{recol_mode}" if recol_mode else ""
        new_mat = f"{PREFIX}{real_mat.lower()}{suf}{rsuf}"
        if new_mat in lab_existing["material"]:
            new_mat = f"{PREFIX}{src_key}_{real_mat.lower()}{suf}{rsuf}"

        new_sh = strict_safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        if new_sh != minfo["shader"]:
            k = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[k] = shader_rewrites.get(k, 0) + 1

        # Apply recolor ONLY to diffuseA (never corrupt bump/spec/env maps!)
        da = ensure_tex(src_key, minfo["da"], recol_mode=recol_mode)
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

    def ensure_mesh(src_key, orig_base, transform_fn=None, recol_mode=None):
        if orig_base == "0":
            return "0"
        ckey = (src_key, orig_base.lower(), recol_mode or "")
        if ckey in mesh_rename:
            return mesh_rename[ckey]
        src = sources[src_key]
        brf_idx = src["brf_idx"]
        ci_mbb = src["ci_mbb"]
        real_base = src["ci_sec"]["mesh"].get(orig_base.lower())
        if not real_base:
            raise RuntimeError(f"[{TAG_K5}] ({src_key}) Missing mesh {orig_base!r}")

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
                    print(f"  [{TAG_K5}] Fixed {fixed_w} unweighted vertices on {new_sm}")
                if transform_fn is not None:
                    tail = transform_fn(mflags, tail)
                new_mat = ensure_material(src_key, orig_mat, is_rigged, minfo["has_tangent"], recol_mode=recol_mode)
                if new_sm.lower() not in seen_mesh:
                    rec = bytearray()
                    rec.extend(pig.pack_tag(new_sm))
                    rec.extend(struct.pack("<I", mflags))
                    rec.extend(pig.pack_tag(new_mat))
                    rec.extend(tail)
                    mesh_raws.append(bytes(rec))
                    seen_mesh.add(new_sm.lower())
            mesh_rename[(src_key, sb, recol_mode or "")] = new_sb
        mesh_rename[ckey] = target_base
        return target_base

    # Polearm 3D reach transforms (so P1, P5, P7 physically match 165-168cm reach!)
    def pendulum_tf(mflags, tail):
        return transform_static_mesh_aniso(mflags, tail, sx=1.22, sy=1.80, sz=1.22, dy=0.15)

    def polehammer_tf(mflags, tail):
        return transform_static_mesh_aniso(mflags, tail, sx=1.10, sy=1.35, sz=1.10)

    def exec_axe_tf(mflags, tail):
        return transform_static_mesh_aniso(mflags, tail, sx=1.12, sy=1.38, sz=1.12)

    # Firearm muzzle smoke + crisp crack trigger for Saint-Silver Rifles
    rifle_trig = (
        '[(ti_on_weapon_attack, ['
        '(play_sound, "snd_pistol_shot"),'
        '(position_move_y, pos1, 68),'
        '(position_move_x, pos1, 14),'
        '(particle_system_burst, "psys_pistol_smoke", pos1, 16)'
        '])]'
    )

    # Item definitions:
    # (item_id, src_key, disp, mesh_arg, transform_fn, recol_mode, iflags, cap, price, stats, imods, trig)
    item_specs = [
        # === 1. CROSSBOWS, SILVER RIFLES & 4 SALT/SILVER BOLTS + SILVER BULLETS ===
        ("k5_inq_crusader_xbow", "wov", f"{TAG_K5} Salem Salt-Quenched Light Crossbow", "crusaders_crossbows_b", None, None,
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 420,
         "weight(3.2)|abundance(95)|difficulty(8)|spd_rtng(44)|shoot_speed(68)|thrust_damage(52, pierce)|max_ammo(1)|accuracy(88)",
         "imodbits_crossbow", None),
        ("k5_inq_iron_crossbow", "pop", f"{TAG_K5} Blackwood Steel-Prod Crossbow", "snouz_crossbow_a", None, None,
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 560,
         "weight(3.4)|abundance(90)|difficulty(8)|spd_rtng(43)|shoot_speed(70)|thrust_damage(56, pierce)|max_ammo(1)|accuracy(89)",
         "imodbits_crossbow", None),
        ("k5_inq_death_warden_xbow", "wov", f"{TAG_K5} Death-Warden Heavy Steel Crossbow", "death_warden_crossbow", None, None,
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 980,
         "weight(4.0)|abundance(75)|difficulty(9)|spd_rtng(39)|shoot_speed(74)|thrust_damage(64, pierce)|max_ammo(1)|accuracy(91)",
         "imodbits_crossbow", None),
        ("k5_inq_vh_arbalest", "wov", f"{TAG_K5} Silver-Limb Witch-Hunter Arbalest", "vampire_hunter_arbalest", None, None,
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 1250,
         "weight(4.2)|abundance(70)|difficulty(10)|spd_rtng(38)|shoot_speed(76)|thrust_damage(68, pierce)|max_ammo(1)|accuracy(92)",
         "imodbits_crossbow", None),
        ("k5_inq_mettenheim_arbalest", "pop", f"{TAG_K5} Inquisition Cranequin Siege Arbalest", "xenoargh_arbalest", None, None,
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 1680,
         "weight(4.6)|abundance(55)|difficulty(10)|spd_rtng(35)|shoot_speed(80)|thrust_damage(74, pierce)|max_ammo(1)|accuracy(94)",
         "imodbits_crossbow", None),
        ("k5_inq_van_helsing_xbow", "per", f"{TAG_K5} Solomon Rotary-Drum Hunter Crossbow", "van_helsing_crossbow_01", None, None,
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 3200,
         "weight(4.8)|abundance(35)|difficulty(10)|spd_rtng(37)|shoot_speed(82)|thrust_damage(66, pierce)|max_ammo(3)|accuracy(93)",
         "imodbits_crossbow", None),
        ("k5_inq_silver_moon_rifle", "wov", f"{TAG_K5} Salem Saint-Silver Long Hunter Rifle", "wight_rifle", None, None,
         "itp_type_musket|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield",
         "itcf_shoot_musket|itcf_reload_musket|itcf_carry_spear", 2450,
         "weight(4.4)|abundance(50)|difficulty(0)|spd_rtng(34)|shoot_speed(152)|thrust_damage(78, pierce)|max_ammo(1)|accuracy(93)",
         "imodbits_none", rifle_trig),

        # 4 Salt / Silver Bolts + Silver Bullets
        ("k5_inq_salt_bolts", "wov", f"{TAG_K5} Salt-Quenched Inquisition Bolts",
         [("crusade_bolt", 0), ("crusade_bolt", "ixmesh_flying_ammo"), ("crusade_bolt_bag", "ixmesh_carry"), ("crusade_bolt_bag", "ixmesh_inventory")],
         None, None,
         "itp_type_bolts|itp_merchandise|itp_default_ammo",
         "itcf_carry_quiver_right_vertical", 180,
         "weight(2.0)|abundance(100)|weapon_length(63)|thrust_damage(4, pierce)|max_ammo(30)",
         "imodbits_missile", None),
        ("k5_inq_heavy_salt_bolts", "wov", f"{TAG_K5} Blackwood Nitre-Piercing Heavy Bolts",
         [("crusade_bolt_heavy", 0), ("crusade_bolt_heavy", "ixmesh_flying_ammo"), ("crusade_bolt_bag_heavy", "ixmesh_carry"), ("crusade_bolt_bag_heavy", "ixmesh_inventory")],
         None, None,
         "itp_type_bolts|itp_merchandise|itp_bonus_against_shield",
         "itcf_carry_quiver_right_vertical", 320,
         "weight(2.4)|abundance(85)|weapon_length(63)|thrust_damage(7, pierce)|max_ammo(28)",
         "imodbits_missile", None),
        ("k5_inq_silver_bolts", "wov", f"{TAG_K5} Consecrated Pure-Silver Hunter Bolts",
         [("silver_bolt", 0), ("silver_bolt", "ixmesh_flying_ammo"), ("silver_bolts_bag", "ixmesh_carry"), ("silver_bolts_bag", "ixmesh_inventory")],
         None, None,
         "itp_type_bolts|itp_merchandise|itp_can_penetrate_shield|itp_bonus_against_shield",
         "itcf_carry_quiver_right_vertical", 520,
         "weight(2.5)|abundance(65)|weapon_length(63)|thrust_damage(9, pierce)|max_ammo(26)",
         "imodbits_missile", None),
        ("k5_inq_master_silver_bolts", "wov", f"{TAG_K5} Solomon Master Mithril-Tipped Bolts",
         [("crusade_bolt_heavy_pierce", 0), ("crusade_bolt_heavy_pierce", "ixmesh_flying_ammo"), ("crusade_bolt_bag_heavy_pierce", "ixmesh_carry"), ("crusade_bolt_bag_heavy_pierce", "ixmesh_inventory")],
         None, None,
         "itp_type_bolts|itp_merchandise|itp_can_penetrate_shield|itp_bonus_against_shield",
         "itcf_carry_quiver_right_vertical", 740,
         "weight(2.6)|abundance(50)|weapon_length(63)|thrust_damage(11, pierce)|max_ammo(24)",
         "imodbits_missile", None),
        ("k5_inq_silver_bullets", "wov", f"{TAG_K5} Consecrated Pure-Silver Rifle Shot",
         [("bullet_bag_silver", 0)], None, None,
         "itp_type_bullets|itp_merchandise|itp_can_penetrate_shield|itp_default_ammo",
         "0", 420,
         "weight(2.0)|abundance(80)|weapon_length(3)|thrust_damage(6, pierce)|max_ammo(36)",
         "imodbits_none", None),

        # === 2. EIGHT CHURCH / PAVISE / TOWER SHIELDS (S2, S3, S4, S5, S6, S8, S10, S12) ===
        ("k5_inq_chapel_board_shield", "wov", f"{TAG_K5} Blackwood Chapel Board Shield", "church_shield", None, "s4_darken_white",
         "itp_type_shield|itp_merchandise|itp_wooden_parry", "itcf_carry_board_shield", 480,
         "weight(4.2)|abundance(90)|difficulty(2)|hit_points(560)|body_armor(14)|spd_rtng(86)|shield_width(48)|shield_height(68)",
         "imodbits_shield", None),
        ("k5_inq_blackwood_pavise", "wov", f"{TAG_K5} Iron-Rimmed Blackwood Pavise", "drakenheir_haunt_shield", None, None,
         "itp_type_shield|itp_merchandise|itp_wooden_parry", "itcf_carry_board_shield", 740,
         "weight(5.0)|abundance(80)|difficulty(2)|hit_points(650)|body_armor(16)|spd_rtng(84)|shield_width(54)|shield_height(86)",
         "imodbits_shield", None),
        ("k5_inq_cross_board_shield", "wov", f"{TAG_K5} Silver-Cross Inquisition Board Shield", "cultist_shield_hvy", None, "s2_cross",
         "itp_type_shield|itp_merchandise|itp_wooden_parry", "itcf_carry_board_shield", 890,
         "weight(5.2)|abundance(75)|difficulty(3)|hit_points(700)|body_armor(18)|spd_rtng(83)|shield_width(52)|shield_height(76)",
         "imodbits_shield", None),
        ("k5_inq_black_iron_shield", "wov", f"{TAG_K5} Nitre-Forged Black Steel Shield", "ralia_steel_shield_black", None, None,
         "itp_type_shield|itp_merchandise", "itcf_carry_board_shield", 1080,
         "weight(5.4)|abundance(65)|difficulty(3)|hit_points(740)|body_armor(20)|spd_rtng(83)|shield_width(50)|shield_height(72)",
         "imodbits_shield", None),
        ("k5_inq_st_raban_tower_shield", "wov", f"{TAG_K5} Saint-Raban Obsidian Tower Pavise", "gondor_tower_shield", None, None,
         "itp_type_shield|itp_merchandise", "itcf_carry_board_shield", 1420,
         "weight(6.0)|abundance(55)|difficulty(4)|hit_points(820)|body_armor(22)|spd_rtng(81)|shield_width(54)|shield_height(92)",
         "imodbits_shield", None),
        ("k5_inq_relief_steel_pavise", "per", f"{TAG_K5} Silver-Relief Cathedral Steel Pavise", "spak_pavise_1", None, None,
         "itp_type_shield|itp_merchandise", "itcf_carry_board_shield", 1560,
         "weight(6.2)|abundance(50)|difficulty(4)|hit_points(840)|body_armor(22)|spd_rtng(80)|shield_width(54)|shield_height(88)",
         "imodbits_shield", None),
        ("k5_inq_silver_engraved_pavise", "srml", f"{TAG_K5} Engraved Iron-Frame Fortress Pavise", "ai_ding_gang_qiang_dun", None, None,
         "itp_type_shield|itp_merchandise", "itcf_carry_board_shield", 1780,
         "weight(6.6)|abundance(40)|difficulty(4)|hit_points(880)|body_armor(24)|spd_rtng(79)|shield_width(56)|shield_height(94)",
         "imodbits_shield", None),
        ("k5_inq_solomon_cross_shield", "per", f"{TAG_K5} Solomon Black-Mithril Cross Shield", "spak_knightsh", None, None,
         "itp_type_shield|itp_merchandise", "itcf_carry_board_shield", 1980,
         "weight(6.4)|abundance(35)|difficulty(5)|hit_points(920)|body_armor(25)|spd_rtng(81)|shield_width(54)|shield_height(82)",
         "imodbits_shield", None),

        # === 3. TEN 165-210cm EXECUTIONER HALBERDS, PIKES & PENDULUM AXE (P1 ~ P10) ===
        ("k5_inq_pendulum_greataxe", "wov", f"{TAG_K5} The Pendulum Executioner Greataxe", "mackie_pendulum_axe", pendulum_tf, None,
         "itp_type_polearm|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_thrust_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_axe_back",
         2850,
         "weight(4.6)|abundance(30)|difficulty(12)|spd_rtng(88)|weapon_length(168)|swing_damage(54, cut)|thrust_damage(26, pierce)",
         "imodbits_axe", None),
        ("k5_inq_salem_halberd_a", "wov", f"{TAG_K5} Salem Crimson-Haft Discipline Halberd", "rrr_halberd1", None, None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_thrust_polearm|itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         760,
         "weight(3.2)|abundance(85)|difficulty(9)|spd_rtng(91)|weapon_length(175)|swing_damage(38, cut)|thrust_damage(30, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_salem_halberd_b", "wov", f"{TAG_K5} Inquisition Spiked Long Halberd", "rrr_halberd3", None, None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_thrust_polearm|itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         980,
         "weight(3.5)|abundance(75)|difficulty(10)|spd_rtng(89)|weapon_length(190)|swing_damage(42, cut)|thrust_damage(34, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_salem_glaive_halberd", "wov", f"{TAG_K5} Pyre-Iron Heavy Execution Glaive", "rrr_halberd5", None, None,
         "itp_type_polearm|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_thrust_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         1280,
         "weight(3.8)|abundance(60)|difficulty(11)|spd_rtng(89)|weapon_length(180)|swing_damage(48, cut)|thrust_damage(32, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_nitre_lucerne_hammer", "wov", f"{TAG_K5} Nitre-Mine Armor-Piercing Polehammer", "rrr_polehammer1", polehammer_tf, None,
         "itp_type_polearm|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_thrust_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         1320,
         "weight(4.0)|abundance(55)|difficulty(11)|spd_rtng(88)|weapon_length(168)|swing_damage(44, pierce)|thrust_damage(36, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_blackwood_heavy_halberd", "wov", f"{TAG_K5} Blackwood Abbey Swiss Halberd", "luc_swiss_halberd", None, None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_thrust_polearm|itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         1120,
         "weight(3.6)|abundance(65)|difficulty(10)|spd_rtng(90)|weapon_length(185)|swing_damage(44, cut)|thrust_damage(33, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_inquisitor_execution_axe", "wov", f"{TAG_K5} Twin-Edge Silver Executioner Poleaxe", "executioner_axe", exec_axe_tf, None,
         "itp_type_polearm|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_thrust_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_axe_back",
         1950,
         "weight(4.2)|abundance(40)|difficulty(11)|spd_rtng(89)|weapon_length(165)|swing_damage(51, cut)|thrust_damage(30, pierce)",
         "imodbits_axe", None),
        ("k5_inq_silver_wing_partisan", "per", f"{TAG_K5} Consecrated Silver-Wing Partisan", "partisan_no1", None, None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_thrust_polearm|itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         1180,
         "weight(3.3)|abundance(65)|difficulty(10)|spd_rtng(92)|weapon_length(190)|swing_damage(34, cut)|thrust_damage(38, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_anti_cavalry_pike", "per", f"{TAG_K5} Salem Anti-Cavalry Obsidian Pike", "swiss_pike_1", None, None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_thrust_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         960,
         "weight(3.4)|abundance(75)|difficulty(9)|spd_rtng(92)|weapon_length(210)|thrust_damage(40, pierce)",
         "imodbits_polearm", None),
        ("k5_inq_puritan_billhook", "tld", f"{TAG_K5} Watchman's Hooked Discipline Bill", "dale_billhook", None, None,
         "itp_type_polearm|itp_merchandise|itp_primary|itp_penalty_with_shield|itp_wooden_parry|itp_cant_use_on_horseback",
         "itcf_thrust_polearm|itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear",
         620,
         "weight(3.0)|abundance(90)|difficulty(8)|spd_rtng(91)|weapon_length(185)|swing_damage(35, cut)|thrust_damage(31, pierce)",
         "imodbits_polearm", None),

        # === 4. PURITAN MASKED HATS (H1, H3, H4) & CHARCOAL-MITHRIL CHURCH ARMORS (A2, A4, A5, A6) ===
        ("k5_inq_puritan_masked_hat_a", "wov", f"{TAG_K5} Salem Masked Puritan Buckle Hat",
         [("blackhat1_mask", 0), ("blackhat1_mask_inv", "ixmesh_inventory")], None, None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_attach_armature|itp_covers_beard", "0", 540,
         "weight(1.4)|abundance(85)|difficulty(0)|head_armor(28)", "imodbits_cloth", None),
        ("k5_inq_puritan_masked_hat_b", "wov", f"{TAG_K5} Tall-Crown Masked Witch-Hunter Hat",
         [("witch_hunter_hat", 0), ("witch_hunter_hat_inv", "ixmesh_inventory")], None, None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_attach_armature|itp_covers_beard", "0", 720,
         "weight(1.6)|abundance(75)|difficulty(0)|head_armor(32)", "imodbits_cloth", None),
        ("k5_inq_winged_iron_sallet", "wov", f"{TAG_K5} Silver-Winged Inquisition Sallet",
         "inquisition_guard_sallet", None, None,
         "itp_type_head_armor|itp_merchandise|itp_attach_armature|itp_covers_beard", "0", 1950,
         "weight(3.2)|abundance(45)|difficulty(9)|head_armor(48)", "imodbits_armor", None),

        ("k5_inq_ascetic_black_garb", "wov", f"{TAG_K5} Charcoal Ascetic Salt-Miner Habit",
         "church_novice_2", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 480,
         "weight(6.5)|abundance(95)|difficulty(0)|body_armor(26)|leg_armor(12)", "imodbits_cloth", None),
        ("k5_inq_executioner_coat", "wov", f"{TAG_K5} Smoky-Ash Church Executioner Coat",
         "church_executioner", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 1680,
         "weight(13.5)|abundance(70)|difficulty(7)|body_armor(40)|leg_armor(18)", "imodbits_armor", None),
        ("k5_inq_nitre_halfplate", "wov", f"{TAG_K5} Charcoal-Steel Inquisition Half-Plate",
         "inquisition_guard", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 3450,
         "weight(21.0)|abundance(50)|difficulty(9)|body_armor(52)|leg_armor(22)", "imodbits_armor", None),
        ("k5_inq_solomon_inquisitor_plate", "wov", f"{TAG_K5} Solomon Dark-Mithril Templar Plate",
         "church_paladin", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs", "0", 5800,
         "weight(25.5)|abundance(30)|difficulty(11)|head_armor(6)|body_armor(60)|leg_armor(28)", "imodbits_armor", None),

        # === 5. K5 PHASE 2 LADIES (SALEM CONVENT SISTERS & PURITAN ABBESSES — CHARCOAL-MITHRIL WASHED) ===
        ("k5_lady_battle_sister_habit", "wov", f"{TAG_K5} Salem Convent Discipline Sister Habit",
         "battle_sister", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1450,
         "weight(4.5)|abundance(40)|difficulty(0)|body_armor(18)|leg_armor(8)", "imodbits_cloth", None),
        ("k5_lady_abbess_black_gown", "wov", f"{TAG_K5} Blackwood Abbey Abbess Black Habit",
         "church_hunter_black_female", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1650,
         "weight(3.8)|abundance(35)|difficulty(0)|body_armor(16)|leg_armor(8)", "imodbits_cloth", None),
        ("k5_lady_convent_scholar_gown", "wov", f"{TAG_K5} Smoky-Ash Cloister Scholar Gown",
         "church_hunter_white_female", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1550,
         "weight(3.6)|abundance(35)|difficulty(0)|body_armor(15)|leg_armor(7)", "imodbits_cloth", None),
        ("k5_lady_puritan_dress_a", "wov", f"{TAG_K5} Salem Austere Charcoal Noble Gown",
         "rich_dress_3", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 1350,
         "weight(3.0)|abundance(45)|difficulty(0)|body_armor(14)|leg_armor(6)", "imodbits_cloth", None),
        ("k5_lady_puritan_dress_b", "wov", f"{TAG_K5} Veluca Puritan Matron Dark Dress",
         "dress_1", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 680,
         "weight(2.4)|abundance(60)|difficulty(0)|body_armor(12)|leg_armor(6)", "imodbits_cloth", None),
        ("k5_lady_puritan_dress_c", "wov", f"{TAG_K5} Jelkala Convent Devout Wool Dress",
         "dress_2", None, "armor_charcoal_mithril",
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian", "0", 620,
         "weight(2.4)|abundance(65)|difficulty(0)|body_armor(12)|leg_armor(6)", "imodbits_cloth", None),
        ("k5_lady_sister_veil_a", "wov", f"{TAG_K5} Salem Convent Black Nun Wimple",
         "battle_sister_hairdress", None, "armor_charcoal_mithril",
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head|itp_attach_armature|itp_covers_beard", "0", 380,
         "weight(0.6)|abundance(50)|difficulty(0)|head_armor(12)", "imodbits_cloth", None),
        ("k5_lady_convent_hood_black", "wov", f"{TAG_K5} Blackwood Abbey Mourning Hood",
         "church_hunter_hood_black", None, None,
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head", "0", 320,
         "weight(0.5)|abundance(60)|difficulty(0)|head_armor(10)", "imodbits_cloth", None),
        ("k5_lady_monastic_veil", "wov", f"{TAG_K5} Cloister Scholar Dark Monastic Veil",
         "spearsage_hood", None, "armor_charcoal_mithril",
         "itp_type_head_armor|itp_merchandise|itp_civilian|itp_fit_to_head|itp_attach_armature", "0", 420,
         "weight(0.6)|abundance(45)|difficulty(0)|head_armor(12)", "imodbits_cloth", None),
    ]

    generated_lines = [
        "# Auto-generated by tools/pack_k5_inquisition_gear.py",
        "from header_common import *",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "imodbits_none = 0",
        "imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened",
        "imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly",
        "imodbits_axe = imodbit_rusty | imodbit_chipped | imodbit_heavy | imodbit_balanced | imodbit_tempered",
        "imodbits_polearm = imodbit_cracked | imodbit_bent | imodbit_balanced",
        "imodbits_shield = imodbit_cracked | imodbit_battered | imodbit_thick | imodbit_reinforced",
        "imodbits_crossbow = imodbit_cracked | imodbit_bent | imodbit_masterwork",
        "imodbits_missile = imodbit_bent | imodbit_large_bag",
        "",
        "K5_INQUISITION_GEAR_ITEMS = [",
    ]
    manifest_entries = []

    for entry in item_specs:
        item_id, src_key, disp, mesh_arg, tfn, rmode, iflags, cap, price, stats, imods, trig = entry
        packed_meshes = []
        if isinstance(mesh_arg, list):
            for mname, mbits in mesh_arg:
                new_m = ensure_mesh(src_key, mname, transform_fn=tfn, recol_mode=rmode)
                packed_meshes.append((new_m, mbits))
        else:
            new_m = ensure_mesh(src_key, mesh_arg, transform_fn=tfn, recol_mode=rmode)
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
            "recolor": rmode or "none",
            "meshes": [m for m, _ in packed_meshes],
        })

    # Balanced K5 version of Lab FREE Theocracy Sniper (`bw_sp_metford_sniper_throd`, 0 K1-K4 overlap)
    generated_lines.append(
        f'  ["k5_inq_theocracy_sniper", "{TAG_K5} Salem Theocracy Sanctified Rifle", '
        f'[("bw_sp_metford_sniper_throd", 0)], '
        f'itp_type_musket|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield, '
        f'itcf_shoot_musket|itcf_reload_musket|itcf_carry_spear, 2750, '
        f'weight(4.5)|abundance(45)|difficulty(0)|spd_rtng(35)|shoot_speed(156)|thrust_damage(74, pierce)|max_ammo(2)|accuracy(94), '
        f'imodbits_none, {rifle_trig}],'
    )
    manifest_entries.append({
        "source_mod": "LAB_FREE",
        "new_itm": "itm_k5_inq_theocracy_sniper",
        "display_name": f"{TAG_K5} Salem Theocracy Sanctified Rifle",
        "recolor": "none",
        "meshes": ["bw_sp_metford_sniper_throd"],
    })

    # Balanced K5 version of Lab FREE Witch Hunter Six-Barrel (`gothic_hv_EM_Repeater_Handgun`, 0 K1-K4 overlap)
    generated_lines.append(
        f'  ["k5_inq_six_barrel_carbine", "{TAG_K5} Solomon Six-Barrel Silver Carbine", '
        f'[("gothic_hv_EM_Repeater_Handgun", 0)], '
        f'itp_type_musket|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_bonus_against_shield, '
        f'itcf_shoot_musket|itcf_reload_musket|itcf_carry_spear, 3600, '
        f'weight(5.2)|abundance(25)|difficulty(0)|spd_rtng(24)|shoot_speed(135)|thrust_damage(66, pierce)|max_ammo(4)|accuracy(86), '
        f'imodbits_none, {rifle_trig}],'
    )
    manifest_entries.append({
        "source_mod": "LAB_FREE",
        "new_itm": "itm_k5_inq_six_barrel_carbine",
        "display_name": f"{TAG_K5} Solomon Six-Barrel Silver Carbine",
        "recolor": "none",
        "meshes": ["gothic_hv_EM_Repeater_Handgun"],
    })

    # === 6. K5 PHASE 2 DUAL-HERO BATTLE (civ=0) & CIVILIAN HALL (civ=1) VARIANTS (0 extra textures!) ===
    dual_hero_clones = [
        # Battle armors (civ=0, B=48..64) so Dual-Hero Lords NEVER wear battle plate in halls and ALWAYS upgrade in battle!
        ("k5_npc_battle_church_guard_1", f"{TAG_K5} High Inquisitor Cathedral Plate I",
         '[("bw_sp_throd_church_guard_1", 0)]', "itp_type_body_armor|itp_merchandise|itp_covers_legs",
         5400, "weight(24.0)|abundance(20)|difficulty(10)|body_armor(58)|leg_armor(44)", "imodbits_armor"),
        ("k5_npc_battle_church_guard_2", f"{TAG_K5} High Inquisitor Cathedral Plate II",
         '[("bw_sp_throd_church_guard_2", 0)]', "itp_type_body_armor|itp_merchandise|itp_covers_legs",
         5900, "weight(25.0)|abundance(15)|difficulty(11)|body_armor(61)|leg_armor(46)", "imodbits_armor"),
        ("k5_npc_battle_church_guard_3", f"{TAG_K5} Grand Inquisitor Relic Plate",
         '[("bw_sp_throd_church_guard_3", 0)]', "itp_type_body_armor|itp_merchandise|itp_covers_legs",
         6800, "weight(26.0)|abundance(10)|difficulty(12)|body_armor(64)|leg_armor(50)", "imodbits_armor"),
        ("k5_npc_battle_armored_robe_1", f"{TAG_K5} Witch-Hunter Armored Cassock I",
         '[("bw_sp_throd_robe_armoured_heavy_1", 0)]', "itp_type_body_armor|itp_merchandise|itp_covers_legs",
         3600, "weight(19.0)|abundance(30)|difficulty(9)|body_armor(48)|leg_armor(28)", "imodbits_armor"),
        ("k5_npc_battle_armored_robe_2", f"{TAG_K5} Witch-Hunter Armored Cassock II",
         '[("bw_sp_throd_robe_armoured_heavy_2", 0)]', "itp_type_body_armor|itp_merchandise|itp_covers_legs",
         4200, "weight(20.5)|abundance(25)|difficulty(10)|body_armor(54)|leg_armor(34)", "imodbits_armor"),
        # Battle headpieces (civ=0, H=34..38) for Lords
        ("k5_npc_battle_masked_hat_a", f"{TAG_K5} Steel-Lined Masked Puritan Hat",
         '[("k5_blackhat1_mask", 0), ("k5_blackhat1_mask_inv", ixmesh_inventory)]',
         "itp_type_head_armor|itp_merchandise|itp_attach_armature|itp_covers_beard",
         1250, "weight(2.2)|abundance(40)|difficulty(8)|head_armor(36)", "imodbits_armor"),
        ("k5_npc_battle_masked_hat_b", f"{TAG_K5} Steel-Lined Tall Masked Witch-Hunter Hat",
         '[("k5_witch_hunter_hat", 0), ("k5_witch_hunter_hat_inv", ixmesh_inventory)]',
         "itp_type_head_armor|itp_merchandise|itp_attach_armature|itp_covers_beard",
         1480, "weight(2.4)|abundance(35)|difficulty(8)|head_armor(39)", "imodbits_armor"),
        ("k5_npc_battle_master_hat", f"{TAG_K5} Iron-Brimmed Grand Witch-Hunter Hat",
         '[("gothic_hv_EM_witchhunterhat", 0)]',
         "itp_type_head_armor|itp_merchandise",
         1350, "weight(2.0)|abundance(35)|difficulty(8)|head_armor(37)", "imodbits_armor"),
        # Battle heavy boots (civ=0, L=42)
        ("k5_npc_battle_iron_greaves", f"{TAG_K5} Iron-Shod Inquisitor Heavy Greaves",
         '[("inns_pc_zona_engineer_h_boots", 0)]',
         "itp_type_foot_armor|itp_merchandise|itp_attach_armature",
         1680, "weight(3.8)|abundance(40)|difficulty(10)|leg_armor(42)", "imodbits_armor"),
        # Civilian / Hall Coats & Open-Face Hats (civ=1, B=18..24, H=15..18)
        ("k5_npc_civ_executioner_coat", f"{TAG_K5} Salem Hall Executioner Cassock",
         '[("k5_church_executioner", 0)]',
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian",
         920, "weight(4.5)|abundance(40)|difficulty(0)|body_armor(22)|leg_armor(10)", "imodbits_cloth"),
        ("k5_npc_civ_hunter_frock", f"{TAG_K5} Puritan Magistrate Long Frock",
         '[("gothic_hv_Marshal_cazabruja", 0)]',
         "itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian",
         860, "weight(4.0)|abundance(45)|difficulty(0)|body_armor(20)|leg_armor(8)", "imodbits_cloth"),
        ("k5_npc_civ_master_hat", f"{TAG_K5} Grand Magistrate High-Crown Hat",
         '[("gothic_hv_EM_witchhunterhat", 0)]',
         "itp_type_head_armor|itp_merchandise|itp_civilian",
         420, "weight(0.9)|abundance(50)|difficulty(0)|head_armor(16)", "imodbits_cloth"),
        ("k5_npc_civ_buckle_hat", f"{TAG_K5} Salem Council Puritan Buckle Hat",
         '[("gothic_hv_witchhunt", 0)]',
         "itp_type_head_armor|itp_merchandise|itp_civilian",
         360, "weight(0.9)|abundance(55)|difficulty(0)|head_armor(15)", "imodbits_cloth"),
        ("k5_npc_civ_inquisitor_hat", f"{TAG_K5} Blackwood Elder Wide-Brim Hat",
         '[("gothic_hv_Marshal_cazagorro", 0)]',
         "itp_type_head_armor|itp_merchandise|itp_civilian",
         380, "weight(0.9)|abundance(55)|difficulty(0)|head_armor(16)", "imodbits_cloth"),
    ]
    for cid, cdisp, cmesh_expr, cflags, cprice, cstats, cimods in dual_hero_clones:
        generated_lines.append(
            f'  ["{cid}", {cdisp!r}, {cmesh_expr}, {cflags}, 0, {cprice}, {cstats}, {cimods}],'
        )
        manifest_entries.append({
            "source_mod": "K5_NPC_CLONE",
            "new_itm": "itm_" + cid,
            "display_name": cdisp,
            "recolor": "reused",
            "meshes": re.findall(r'"([^"]+)"', cmesh_expr),
        })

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
    if "load_mod_resource = k5_inquisition_gear_mat" not in ini_txt:
        anchor = "load_mod_resource = k4_whaler_gear_geo"
        assert anchor in ini_txt, f"Missing anchor {anchor} in module.ini"
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = k5_inquisition_gear_mat\nload_mod_resource = k5_inquisition_gear_geo",
            1,
        )
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(ini_txt)

    # 3. Write k5_inquisition_gear_items.py & wire into module_items.py
    py_path = os.path.join(MS_DIR, "k5_inquisition_gear_items.py")
    with open(py_path, "w", encoding="utf-8") as f:
        f.write("\n".join(generated_lines))

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN K5 INQUISITION GEAR IMPORT ==="
    end_mk = "# === END K5 INQUISITION GEAR IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?", "", mi, flags=re.DOTALL)
    if "from k5_inquisition_gear_items import K5_INQUISITION_GEAR_ITEMS" not in mi:
        mi = "from k5_inquisition_gear_items import K5_INQUISITION_GEAR_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + K5_INQUISITION_GEAR_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi)

    # 4. Repair mipmaps & PoT on all newly referenced DDS textures >= 64px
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

    # 5. Write manifest JSON
    man_path = os.path.join(TOOLS_DIR, "k5_inquisition_gear_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "recolored_textures": recolored_log,
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("=== K5 Salem Puritan Inquisition Gear Pack Done ===")
    print("  Counts:", manifest["counts"])
    print(f"  Recolored DDS textures ({len(recolored_log)}):")
    for s, d, m in recolored_log:
        print(f"    {s:36s} -> {d:46s} [{m}]")
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))
    print("  Mipmap/PoT DDS repaired:", repaired)


if __name__ == "__main__":
    main()
