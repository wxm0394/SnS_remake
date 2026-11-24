#!/usr/bin/env python3
"""
Build & pack 9 upgraded Aidenn Trade Goods v1.2 meshes + pixel-accurate full-mipmap DDS textures:
  1. aidenn_good_clockwork_parts -> itm_clockwork_parts (open walnut crate + 4 toothed brass gears + spiral mainspring)
  2. aidenn_good_baleen          -> itm_baleen          (cloned raw_silk_bundle recolored charcoal-slate keratin plates)
  3. aidenn_good_copper          -> itm_copper          (cloned Gold2 recolored burnished orange-red copper ingot)
  4. aidenn_good_gunpowder       -> itm_gunpowder       (0.72x compact dark charred oak keg + iron hoops)
  5. aidenn_good_tobacco         -> itm_tobacco         (cloned raw_flax sheaf recolored cured amber-brown tobacco leaf)
  6. aidenn_good_silk            -> itm_silk            (rolled champagne-ivory satin silk bolt w/ crimson-gold ribbon; ID/order untouched!)
  7. aidenn_good_saltpeter       -> itm_raw_date_fruit  (cloned salt_sack w/ grey-yellow crystalline saltpeter mouth)
  8. aidenn_good_paper           -> itm_paper           (thick neat ream of cream rag paper cross-tied with hemp rope)
  9. aidenn_good_blubber         -> itm_raw_olives      (cloned wine_barrel darkened to deep oiled whaling cask)

Outputs:
  - Textures/aidenn_good_*.dds (9 full-mipmap DXT1 DDS textures)
  - Resource/aidenn_goods_v12_mat.brf
  - Resource/aidenn_goods_v12_geo.brf
"""
import math
import os
import pathlib
import struct
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

GAME_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game")
LAB_DIR = GAME_DIR / "Modules" / "SnS_Gothic_Lab"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(LAB_DIR / "tools"))
import fix_rigging_and_skin_shaders as frs
from build_toledo_landmarks import ArchMesh, pack_tag, save_dds_full_mips, write_full_brf
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def clone_and_transform_brf_mesh(
    brf_path: pathlib.Path,
    src_name: str,
    new_name: str,
    new_mat: str,
    scale: float = 1.0,
    reset_vcol: bool = False,
):
    """Clone a single mesh from BRF, remap material, optionally uniform-scale & reset baked vertex color to white."""
    secs = frs.parse_brf(str(brf_path), stop_on_unknown=True)
    raw = None
    for st, items in secs:
        if st == "mesh":
            for it in items:
                if it["name"] == src_name or it["name"].split(".")[0] == src_name:
                    if ".lod" in it["name"].lower():
                        continue
                    raw = it["raw"]
                    break
        if raw is not None:
            break
    assert raw is not None, f"Mesh {src_name!r} not found in {brf_path}"

    o = 0
    nl = struct.unpack_from("<I", raw, o)[0]
    o += 4 + nl
    flags = struct.unpack_from("<I", raw, o)[0]
    flags_bytes = raw[o : o + 4]
    o += 4
    ml = struct.unpack_from("<I", raw, o)[0]
    o += 4 + ml
    npos = struct.unpack_from("<I", raw, o)[0]
    o += 4
    pos_buf = bytearray(npos * 12)
    for i in range(npos):
        x, y, z = struct.unpack_from("<3f", raw, o + i * 12)
        struct.pack_into("<3f", pos_buf, i * 12, x * scale, y * scale, z * scale)
    tail_rest = bytearray(raw[o + npos * 12 :])

    if reset_vcol:
        # Advance past rigging + extra frames to vertex buffer and set all vertex colors to 0xFFFFFFFF
        t = 0
        nrig = struct.unpack_from("<I", tail_rest, t)[0]
        t += 4
        for _ in range(nrig):
            t += 4
            nw = struct.unpack_from("<I", tail_rest, t)[0]
            t += 4 + nw * 8
        nfr = struct.unpack_from("<I", tail_rest, t)[0]
        t += 4
        for _ in range(nfr):
            t += 4
            nfv = struct.unpack_from("<I", tail_rest, t)[0]
            t += 4 + nfv * 12
            nfn = struct.unpack_from("<I", tail_rest, t)[0]
            t += 4 + nfn * 12
        nv = struct.unpack_from("<I", tail_rest, t)[0]
        t += 4
        wb = bool(flags & 0x20000)
        tan = bool(flags & 0x10000)
        stride = (28 + (13 if tan else 0)) if wb else 36
        for i in range(nv):
            struct.pack_into("<I", tail_rest, t + i * stride + 4, 0xFFFFFFFF)

    return pack_tag(new_name) + flags_bytes + pack_tag(new_mat) + struct.pack("<I", npos) + bytes(pos_buf) + bytes(tail_rest)


# ===========================================================================
# 1. Pixel-accurate recolored donor textures (verified against UV wireframes!)
# ===========================================================================
def make_donor_textures():
    raw_mat_im = Image.open(GAME_DIR / "Textures" / "raw_materials.dds").convert("RGB")
    raw_mat_arr = np.asarray(raw_mat_im, dtype=np.float32)

    obj_im = Image.open(GAME_DIR / "Textures" / "objects.dds").convert("RGB")
    obj_arr = np.asarray(obj_im, dtype=np.float32)

    bez_im = Image.open(LAB_DIR / "Textures" / "Bezoar.dds").convert("RGB")
    bez_arr = np.asarray(bez_im, dtype=np.float32)

    H, W = raw_mat_arr.shape[:2]
    yy_r = np.arange(H)[:, None] / float(H)
    xx_r = np.arange(W)[None, :] / float(W)

    oH, oW = obj_arr.shape[:2]
    yy_o = np.arange(oH)[:, None] / float(oH)
    xx_o = np.arange(oW)[None, :] / float(oW)

    # --- A. Baleen (cloned raw_silk_bundle on raw_materials.dds) ---
    # Verified exact UV regions:
    #   - Keratin plate bundle body: u in [0.42..0.62], y_img in [0.55..0.95] (originally warm orange-tan!)
    #   - Rope tie bands:            u >= 0.93,         y_img in [0.16..0.38] (keep warm pale hemp tan!)
    baleen = raw_mat_arr.copy()
    lum = 0.299 * baleen[..., 0] + 0.587 * baleen[..., 1] + 0.114 * baleen[..., 2]
    is_rope = (xx_r >= 0.92) & (yy_r >= 0.14) & (yy_r <= 0.42)
    # Deep glossy blue-charcoal / slate whalebone keratin with crisp striations (ZERO orange!)
    kr = np.clip((lum - 25.0) * 0.52 + 24.0, 18, 86)
    kg = np.clip((lum - 25.0) * 0.56 + 26.0, 20, 92)
    kb = np.clip((lum - 25.0) * 0.64 + 30.0, 24, 108)
    baleen[..., 0] = np.where(is_rope, np.clip(lum * 1.15 + 16, 65, 220), kr)
    baleen[..., 1] = np.where(is_rope, np.clip(lum * 1.00 + 10, 55, 196), kg)
    baleen[..., 2] = np.where(is_rope, np.clip(lum * 0.72 + 4, 38, 148), kb)
    save_dds_full_mips(Image.fromarray(baleen.astype(np.uint8), "RGB"), TEX_DIR / "aidenn_good_baleen.dds")

    # --- C. Copper Ingot (cloned Gold2 on Bezoar.dds) ---
    cop = bez_arr.copy()
    clum = 0.299 * cop[..., 0] + 0.587 * cop[..., 1] + 0.114 * cop[..., 2]
    cop[..., 0] = np.clip(clum * 1.24 + 22, 28, 248)
    cop[..., 1] = np.clip(clum * 0.58 + 6, 14, 142)
    cop[..., 2] = np.clip(clum * 0.34 + 2, 8, 88)
    save_dds_full_mips(Image.fromarray(cop.astype(np.uint8), "RGB"), TEX_DIR / "aidenn_good_copper.dds")

    # --- D. Saltpeter (cloned salt_sack.24 on objects.dds) ---
    # Verified exact UV box: u in [0.20..0.29], y_img in [0.85..1.00]:
    #   - Crystal pile at sack mouth: y_img in [0.85..0.928] -> dusty sulphur-yellow/grey saltpeter crystals!
    #   - Coarse cloth sack below:    y_img >= 0.928         -> weathered dark olive-tan burlap!
    sp = obj_arr.copy()
    slum = 0.299 * sp[..., 0] + 0.587 * sp[..., 1] + 0.114 * sp[..., 2]
    is_crystal = (xx_o >= 0.19) & (xx_o <= 0.30) & (yy_o >= 0.845) & (yy_o <= 0.928)
    # Distinct pale sulphur-ochre / dusty grey-yellow saltpeter crystals (clearly NOT snow-white salt/flour!)
    cr = np.clip(slum * 0.96 + 10, 108, 232)
    cg = np.clip(slum * 0.90 + 6, 98, 218)
    cb = np.clip(slum * 0.46, 48, 122)
    # Warm weathered olive-tan burlap sack
    br = np.clip(slum * 0.82 + 12, 24, 178)
    bg = np.clip(slum * 0.74 + 8, 20, 162)
    bb = np.clip(slum * 0.54 + 4, 14, 124)
    sp[..., 0] = np.where(is_crystal, cr, br)
    sp[..., 1] = np.where(is_crystal, cg, bg)
    sp[..., 2] = np.where(is_crystal, cb, bb)
    save_dds_full_mips(Image.fromarray(sp.astype(np.uint8), "RGB"), TEX_DIR / "aidenn_good_saltpeter.dds")

    # --- E. Gunpowder Keg (ported HD 434v blackpowder_barrel from 1860s Old America 1.5!) ---
    MODS_DIR = GAME_DIR / "Modules"
    bp_tex = MODS_DIR / "1860s Old America 1.5" / "Textures" / "black_powder_barrel.dds"
    save_dds_full_mips(Image.open(bp_tex).convert("RGB"), TEX_DIR / "aidenn_good_gunpowder.dds")

    # --- F. Tobacco (ported HD 182v wooden bowl of shredded tobacco from Nova Aetas v5.0!) ---
    tob_tex = MODS_DIR / "Nova Aetas - v5.0" / "Textures" / "tobacco.dds"
    save_dds_full_mips(Image.open(tob_tex).convert("RGB"), TEX_DIR / "aidenn_good_tobacco.dds")

    # --- G. Coal Sack (ported HD 114v photorealistic coal-lump burlap sack from Paradigm Chronomancer!) ---
    coal_tex = MODS_DIR / "Paradigm Chronomancer" / "Textures" / "new_goods_objects.dds"
    save_dds_full_mips(Image.open(coal_tex).convert("RGB"), TEX_DIR / "aidenn_good_coal.dds")

    # --- H. Beeswax Crate & Flour Sack (ported HD 134v beeswax crate + 82v stamped flour sack from ACW Revived!) ---
    acw_tex = MODS_DIR / "The American Civil War Mod Revived" / "Textures" / "objects2.dds"
    save_dds_full_mips(Image.open(acw_tex).convert("RGB"), TEX_DIR / "aidenn_good_acw_goods.dds")

    # --- I. Fresh Green Table Grapes (cloned HD grapes_inventory on raw_materials.dds, RGBA DXT5 alpha preserved!) ---
    raw_rgba = Image.open(GAME_DIR / "Textures" / "raw_materials.dds").convert("RGBA")
    tg = np.asarray(raw_rgba, dtype=np.float32)
    r_c, g_c, b_c = tg[..., 0], tg[..., 1], tg[..., 2]
    tlum = 0.299 * r_c + 0.587 * g_c + 0.114 * b_c
    # Purple grape berries sit in u in [0.05..0.46], y_img in [0.35..0.60] with purple hue (B >= G or R > G+3)
    in_grape_zone = (xx_r >= 0.04) & (xx_r <= 0.48) & (yy_r >= 0.34) & (yy_r <= 0.62)
    is_purple = in_grape_zone & ((b_c > g_c + 2.0) | ((r_c > g_c + 4.0) & (b_c > 24.0)))
    # Luminous pale golden-green Muscat table grapes (distinct from purple Wine Grapes!)
    tg[..., 0] = np.where(is_purple, np.clip(tlum * 1.18 + 38.0, 52, 212), r_c)
    tg[..., 1] = np.where(is_purple, np.clip(tlum * 1.42 + 54.0, 68, 236), g_c)
    tg[..., 2] = np.where(is_purple, np.clip(tlum * 0.62 + 12.0, 22, 126), b_c)
    save_dds_full_mips(Image.fromarray(tg.astype(np.uint8), "RGBA"), TEX_DIR / "aidenn_good_table_grapes.dds", comp="dxt5")

    # --- J. Whale Blubber Cask (cloned wine_barrel.24 w/ reset_vcol=True on objects.dds) ---
    # Rich dark oiled whale-blubber mahogany-umber staves + dark rusted iron hoops (heavier/darker than wine/ale casks)
    is_hoop = (xx_o <= 0.10) & (yy_o >= 0.15) & (yy_o <= 0.42)
    bl = obj_arr.copy()
    blum = 0.299 * bl[..., 0] + 0.587 * bl[..., 1] + 0.114 * bl[..., 2]
    bl_wr = np.clip(blum * 0.72 + 14.0, 26, 128)
    bl_wg = np.clip(blum * 0.48 + 6.0, 18, 88)
    bl_wb = np.clip(blum * 0.30 + 3.0, 12, 58)
    bl_hr = np.clip(blum * 0.62 + 16.0, 36, 118)
    bl_hg = np.clip(blum * 0.56 + 12.0, 32, 108)
    bl_hb = np.clip(blum * 0.52 + 10.0, 30, 102)
    bl[..., 0] = np.where(is_hoop, bl_hr, bl_wr)
    bl[..., 1] = np.where(is_hoop, bl_hg, bl_wg)
    bl[..., 2] = np.where(is_hoop, bl_hb, bl_wb)
    save_dds_full_mips(Image.fromarray(bl.astype(np.uint8), "RGB"), TEX_DIR / "aidenn_good_blubber.dds")
    print("  Built 9 donor/HD-ported goods DDS textures (baleen/copper/saltpeter/blubber/gunpowder/tobacco/coal/acw_goods/table_grapes)")


# ===========================================================================
# 2. Custom Handcrafted 3D Goods + Procedural Textures
# ===========================================================================
def build_clockwork_parts():
    """
    Open dark-walnut wooden crate with forged-iron corner brackets, filled with:
      - 4 real-toothed gleaming brass cogwheels (2 stacked inside + 2 leaning upright proud above rim!)
      - 1 tightly wound blued-steel spiral mainspring coil (4 concentric turns)
      - Brass pinion shafts
    """
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(1889)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Dark walnut crate planks
    plank = ((yy % 32) < 2.5)
    g0 = np.sin(xx * 0.18 + np.sin(yy * 0.08) * 2.0) * 9 + rng.normal(0, 4, (bh, W))
    r0 = np.clip(84 + g0, 38, 122); g0c = np.clip(58 + g0 * 0.8, 24, 88); b0 = np.clip(38 + g0 * 0.6, 16, 62)
    r0[plank] *= 0.45; g0c[plank] *= 0.45; b0[plank] *= 0.45
    arr[0:bh] = np.stack([r0, g0c, b0], axis=-1).astype(np.uint8)

    # Band 1: Polished gleaming antique brass (gears & pinions!)
    g1 = np.sin(xx * 0.06) * 14 + np.cos(yy * 0.12) * 8 + rng.normal(0, 5, (bh, W))
    arr[bh : 2 * bh] = np.stack(
        [np.clip(218 + g1, 155, 250), np.clip(174 + g1 * 0.85, 118, 215), np.clip(78 + g1 * 0.5, 42, 122)],
        axis=-1,
    ).astype(np.uint8)

    # Band 2: Tempered blued-steel mainspring ribbon
    g2 = np.sin(xx * 0.09) * 12 + rng.normal(0, 4, (bh, W))
    arr[2 * bh : 3 * bh] = np.stack(
        [np.clip(74 + g2, 42, 118), np.clip(92 + g2, 54, 142), np.clip(124 + g2 * 1.1, 76, 178)],
        axis=-1,
    ).astype(np.uint8)

    # Band 3: Forged dark iron crate straps & corner brackets
    g3 = rng.normal(0, 5, (bh, W))
    arr[3 * bh : 4 * bh] = np.stack(
        [np.clip(50 + g3, 28, 82), np.clip(52 + g3, 30, 84), np.clip(56 + g3, 32, 90)],
        axis=-1,
    ).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "aidenn_good_clockwork_parts.dds")

    m = ArchMesh(tile_m=1.0)
    # Open walnut crate: outer 0.56 x 0.40 x 0.19m (centered XY=0, bottom Z=0)
    hx, hy, hz, wt = 0.28, 0.20, 0.18, 0.025
    # Bottom slab
    m.add_box(-hx, hx, -hy, hy, 0.0, 0.028, band=0, bottom=True)
    # 4 side walls
    m.add_box(-hx, hx, hy - wt, hy, 0.028, hz, band=0)
    m.add_box(-hx, hx, -hy, -hy + wt, 0.028, hz, band=0)
    m.add_box(-hx, -hx + wt, -hy + wt, hy - wt, 0.028, hz, band=0)
    m.add_box(hx - wt, hx, -hy + wt, hy - wt, 0.028, hz, band=0)
    # Iron corner straps (band 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add_box(sx * hx - (0.045 if sx > 0 else 0.004), sx * hx + (0.004 if sx > 0 else 0.045),
                      sy * hy - (0.045 if sy > 0 else 0.004), sy * hy + (0.004 if sy > 0 else 0.045),
                      0.0, hz + 0.004, band=3)

    def add_toothed_gear(center, r_outer, r_root, r_hub, thickness, n_teeth, rot_x=0.0, rot_y=0.0, rot_z=0.0, band=1):
        """True toothed brass cogwheel with real protruding teeth & center hub ring."""
        cx, cy, cz = center
        rx, ry, rz = math.radians(rot_x), math.radians(rot_y), math.radians(rot_z)
        cxr, sxr = math.cos(rx), math.sin(rx)
        cyr, syr = math.cos(ry), math.sin(ry)
        czr, szr = math.cos(rz), math.sin(rz)

        def xf(x, y, z):
            # Rx -> Ry -> Rz -> translate
            y1, z1 = y * cxr - z * sxr, y * sxr + z * cxr
            x2, z2 = x * cyr + z1 * syr, -x * syr + z1 * cyr
            x3, y3 = x2 * czr - y1 * szr, x2 * szr + y1 * czr
            return (cx + x3, cy + y3, cz + z2)

        v0 = band * 0.25 + 0.03
        v1 = (band + 1) * 0.25 - 0.03
        uvq = ((0.08, v1), (0.92, v1), (0.92, v0), (0.08, v0))
        uvt = ((0.5, (v0 + v1) * 0.5), (0.1, v1), (0.9, v1))
        hz_g = thickness * 0.5

        # Main disc ring (from r_hub to r_root) with 2*n_teeth angular segments
        segs = n_teeth * 2
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            # Top & bottom annular faces
            p_in0_t, p_in1_t = xf(r_hub * c0, r_hub * s0, hz_g), xf(r_hub * c1, r_hub * s1, hz_g)
            p_out0_t, p_out1_t = xf(r_root * c0, r_root * s0, hz_g), xf(r_root * c1, r_root * s1, hz_g)
            p_in0_b, p_in1_b = xf(r_hub * c0, r_hub * s0, -hz_g), xf(r_hub * c1, r_hub * s1, -hz_g)
            p_out0_b, p_out1_b = xf(r_root * c0, r_root * s0, -hz_g), xf(r_root * c1, r_root * s1, -hz_g)
            m.add_quad_uv(p_in0_t, p_out0_t, p_out1_t, p_in1_t, *uvq)
            m.add_quad_uv(p_in1_b, p_out1_b, p_out0_b, p_in0_b, *uvq)
            # Inner bore wall
            m.add_quad_uv(p_in0_b, p_in0_t, p_in1_t, p_in1_b, *uvq)
            # Outer rim wall
            m.add_quad_uv(p_out1_b, p_out1_t, p_out0_t, p_out0_b, *uvq)

            # Protruding square/trapezoidal gear tooth on every EVEN segment!
            if i % 2 == 0:
                at0 = a0 + (a1 - a0) * 0.12
                at1 = a1 - (a1 - a0) * 0.12
                ct0, st0 = math.cos(at0), math.sin(at0)
                ct1, st1 = math.cos(at1), math.sin(at1)
                q0_t = xf(r_root * c0, r_root * s0, hz_g)
                q1_t = xf(r_root * c1, r_root * s1, hz_g)
                q2_t = xf(r_outer * ct1, r_outer * st1, hz_g)
                q3_t = xf(r_outer * ct0, r_outer * st0, hz_g)
                q0_b = xf(r_root * c0, r_root * s0, -hz_g)
                q1_b = xf(r_root * c1, r_root * s1, -hz_g)
                q2_b = xf(r_outer * ct1, r_outer * st1, -hz_g)
                q3_b = xf(r_outer * ct0, r_outer * st0, -hz_g)
                m.add_quad_uv(q0_t, q3_t, q2_t, q1_t, *uvq)
                m.add_quad_uv(q1_b, q2_b, q3_b, q0_b, *uvq)
                m.add_quad_uv(q3_b, q3_t, q2_t, q2_b, *uvq)  # tip
                m.add_quad_uv(q0_b, q0_t, q3_t, q3_b, *uvq)  # flank 0
                m.add_quad_uv(q2_b, q2_t, q1_t, q1_b, *uvq)  # flank 1

        # Raised center axle boss + 4 spokes (band 1)
        for si in range(4):
            ang = si * math.pi / 2.0
            ca, sa = math.cos(ang), math.sin(ang)
            nx, ny = -sa * 0.014, ca * 0.014
            s0 = xf(-nx, -ny, hz_g * 0.6); s1 = xf(nx, ny, hz_g * 0.6)
            s2 = xf(r_hub * ca + nx, r_hub * sa + ny, hz_g * 0.6)
            s3 = xf(r_hub * ca - nx, r_hub * sa - ny, hz_g * 0.6)
            m.add_quad_uv(s0, s1, s2, s3, *uvq)

    # 1. Large brass cogwheel leaning upright at back-left — rises boldly above crate rim!
    add_toothed_gear((-0.09, 0.06, 0.20), r_outer=0.175, r_root=0.145, r_hub=0.055, thickness=0.032, n_teeth=14, rot_x=64, rot_y=-12, rot_z=10, band=1)
    # 2. Medium brass cogwheel leaning upright at right-rear intersecting nicely!
    add_toothed_gear((0.12, 0.04, 0.17), r_outer=0.130, r_root=0.106, r_hub=0.040, thickness=0.028, n_teeth=12, rot_x=54, rot_y=22, rot_z=-18, band=1)
    # 3. Flat medium brass gear resting inside front-left
    add_toothed_gear((-0.11, -0.06, 0.09), r_outer=0.115, r_root=0.094, r_hub=0.035, thickness=0.028, n_teeth=12, rot_x=14, rot_y=8, rot_z=0, band=1)
    # 4. Small dark-iron/steel pinion gear tucked center-front
    add_toothed_gear((0.02, -0.07, 0.11), r_outer=0.078, r_root=0.060, r_hub=0.022, thickness=0.032, n_teeth=10, rot_x=25, rot_y=-18, rot_z=15, band=2)

    # 5. Tightly coiled blued-steel spiral mainspring (发条卷簧 — 3.5 turns) sitting proud on right-front!
    sp_cx, sp_cy, sp_z0, sp_z1 = 0.13, -0.05, 0.05, 0.175
    n_seg = 48
    turns = 3.2
    v0, v1 = 0.53, 0.72
    uvq = ((0.06, v1), (0.94, v1), (0.94, v0), (0.06, v0))
    thick = 0.011
    for i in range(n_seg):
        t0 = i / n_seg
        t1 = (i + 1) / n_seg
        a0, a1 = t0 * turns * 2 * math.pi, t1 * turns * 2 * math.pi
        r0 = 0.025 + t0 * 0.078
        r1 = 0.025 + t1 * 0.078
        p0_o = (sp_cx + (r0 + thick) * math.cos(a0), sp_cy + (r0 + thick) * math.sin(a0), sp_z0)
        p1_o = (sp_cx + (r1 + thick) * math.cos(a1), sp_cy + (r1 + thick) * math.sin(a1), sp_z0)
        p2_o = (sp_cx + (r1 + thick) * math.cos(a1), sp_cy + (r1 + thick) * math.sin(a1), sp_z1)
        p3_o = (sp_cx + (r0 + thick) * math.cos(a0), sp_cy + (r0 + thick) * math.sin(a0), sp_z1)
        p0_i = (sp_cx + r0 * math.cos(a0), sp_cy + r0 * math.sin(a0), sp_z0)
        p1_i = (sp_cx + r1 * math.cos(a1), sp_cy + r1 * math.sin(a1), sp_z0)
        p2_i = (sp_cx + r1 * math.cos(a1), sp_cy + r1 * math.sin(a1), sp_z1)
        p3_i = (sp_cx + r0 * math.cos(a0), sp_cy + r0 * math.sin(a0), sp_z1)
        m.add_quad_uv(p0_o, p1_o, p2_o, p3_o, *uvq)  # outer ribbon wall
        m.add_quad_uv(p1_i, p0_i, p3_i, p2_i, *uvq)  # inner ribbon wall
        m.add_quad_uv(p3_i, p3_o, p2_o, p2_i, *uvq)  # top ribbon edge (vivid spiral silhouette!)

    print(f"  Built aidenn_good_clockwork_parts ({len(m.tris)} tris: walnut crate + 4 toothed gears + spiral mainspring)")
    return m.to_raw("aidenn_good_clockwork_parts", "aidenn_mat_clockwork_parts")


def build_paper_ream():
    """
    Thick neat ream bundle of cream-ivory handmade cotton-rag paper (0.48 x 0.36 x 0.26m)
    with crisp layered sheet striations on all 4 sides, cross-bound tightly with tan hemp twine & top knot!
    """
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(1455)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Smooth cream-ivory rag paper top sheet
    n0 = rng.normal(0, 4.0, (bh, W)) + np.sin(xx * 0.04) * 3.0
    arr[0:bh] = np.stack(
        [np.clip(236 + n0, 210, 248), np.clip(228 + n0, 200, 242), np.clip(206 + n0, 178, 224)],
        axis=-1,
    ).astype(np.uint8)

    # Band 1: Stacked horizontal paper sheet edges (dense crisp page-edge lines!)
    lines = np.sin(yy * 1.45) * 20.0 + np.sin(yy * 0.42) * 8.0 + rng.normal(0, 5.0, (bh, W))
    arr[bh : 2 * bh] = np.stack(
        [np.clip(218 + lines, 148, 246), np.clip(208 + lines, 138, 238), np.clip(184 + lines, 118, 216)],
        axis=-1,
    ).astype(np.uint8)

    # Band 2: Twisted tan hemp binding twine
    twist = np.sin((xx + yy * 1.6) * 0.45) * 16.0 + rng.normal(0, 6.0, (bh, W))
    arr[2 * bh : 3 * bh] = np.stack(
        [np.clip(146 + twist, 86, 188), np.clip(116 + twist * 0.85, 68, 154), np.clip(76 + twist * 0.65, 42, 108)],
        axis=-1,
    ).astype(np.uint8)

    # Band 3: Kraft wrapper belly-band (muted warm ochre-brown paper label strip)
    n3 = rng.normal(0, 4.5, (bh, W))
    arr[3 * bh : 4 * bh] = np.stack(
        [np.clip(182 + n3, 145, 210), np.clip(162 + n3, 128, 190), np.clip(128 + n3, 98, 156)],
        axis=-1,
    ).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "aidenn_good_paper.dds")

    m = ArchMesh(tile_m=1.0)
    # 3 slightly offset stacked ream sub-packs (total 0.50 x 0.36 x 0.27m) so it reads unmistakably as stacked paper sheets!
    packs = [
        (-0.25, 0.25, -0.18, 0.18, 0.00, 0.090),
        (-0.246, 0.254, -0.182, 0.178, 0.090, 0.180),
        (-0.252, 0.248, -0.178, 0.182, 0.180, 0.265),
    ]
    for x0, x1, y0, y1, z0, z1 in packs:
        # 4 vertical sides use Band 1 (horizontal page-edge striations!)
        m.add_box(x0, x1, y0, y1, z0, z1, band=1, top=False, bottom=False)
    # Top & bottom smooth cream sheet (Band 0)
    m.add_box(-0.252, 0.248, -0.178, 0.182, 0.262, 0.268, band=0, top=True, bottom=False)
    m.add_box(-0.250, 0.250, -0.180, 0.180, -0.002, 0.003, band=0, top=False, bottom=True)

    # Kraft belly wrapper strip around the middle ream (Band 3)
    m.add_box(-0.07, 0.07, -0.186, 0.186, -0.004, 0.271, band=3, top=True, bottom=True)

    # Cross-tied hemp twine ropes (Band 2) wrapping tightly along X and Y + central tied knot on top!
    m.add_box(-0.016, 0.016, -0.192, 0.192, -0.009, 0.277, band=2, top=True, bottom=True)
    m.add_box(-0.260, 0.260, -0.016, 0.016, -0.009, 0.277, band=2, top=True, bottom=True)
    # Raised hemp twine knot + two loose cord ends on top
    m.add_sphere(0.0, 0.0, 0.285, 0.026, rings=5, segs=8, band=2)
    m.add_box(0.01, 0.09, 0.01, 0.03, 0.270, 0.286, band=2)
    m.add_box(-0.08, -0.01, -0.03, -0.01, 0.270, 0.286, band=2)

    print(f"  Built aidenn_good_paper ({len(m.tris)} tris: 3-pack cream rag paper ream + cross hemp twine)")
    return m.to_raw("aidenn_good_paper", "aidenn_mat_paper")


def build_silk_bolt():
    """
    Lustrous rolled bolt of luxury champagne-ivory satin silk (0.68 x 0.24 x 0.24m)
    with concentric rolled-cloth ends + crimson-and-gold brocade tie ribbon!
    (Replaces SnS's white powder mound mesh while keeping itm_silk ID & slot 100% untouched!)
    """
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(1642)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Lustrous pearl-ivory / warm champagne-gold satin silk weave (diagonal sheen!)
    sheen = np.sin((xx * 0.05 + yy * 0.12)) * 18.0 + np.sin(xx * 0.45) * 4.0 + rng.normal(0, 2.5, (bh, W))
    arr[0:bh] = np.stack(
        [np.clip(226 + sheen, 178, 252), np.clip(212 + sheen * 0.92, 162, 240), np.clip(182 + sheen * 0.78, 130, 214)],
        axis=-1,
    ).astype(np.uint8)

    # Band 1: Rolled fabric spiral end-cap shading (concentric rings!)
    ring = np.sin(yy * 0.85) * 24.0 + rng.normal(0, 3.0, (bh, W))
    arr[bh : 2 * bh] = np.stack(
        [np.clip(208 + ring, 145, 242), np.clip(192 + ring * 0.9, 130, 228), np.clip(164 + ring * 0.75, 108, 200)],
        axis=-1,
    ).astype(np.uint8)

    # Band 2: Deep crimson-burgundy silk binding ribbon with gold edge thread
    gold_edge = (yy < 16) | (yy > bh - 16)
    g2 = np.sin(xx * 0.08) * 10 + rng.normal(0, 3, (bh, W))
    r2 = np.where(gold_edge, np.clip(218 + g2, 165, 248), np.clip(138 + g2, 86, 174))
    g2c = np.where(gold_edge, np.clip(178 + g2 * 0.8, 132, 212), np.clip(30 + g2 * 0.3, 14, 52))
    b2 = np.where(gold_edge, np.clip(82 + g2 * 0.5, 48, 118), np.clip(38 + g2 * 0.3, 18, 62))
    arr[2 * bh : 3 * bh] = np.stack([r2, g2c, b2], axis=-1).astype(np.uint8)

    # Band 3: Wooden inner roller core end
    g3 = rng.normal(0, 5, (bh, W))
    arr[3 * bh : 4 * bh] = np.stack(
        [np.clip(96 + g3, 54, 132), np.clip(68 + g3, 38, 98), np.clip(44 + g3, 24, 68)],
        axis=-1,
    ).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "aidenn_good_silk.dds")

    m = ArchMesh(tile_m=1.0)
    # Main horizontal rolled silk cylinder lying along X (-0.34 .. +0.34, R = 0.115m) + second tucked roll behind it!
    def add_horiz_roll(y0, z0, x_half, rad, segs=20, band_body=0, band_end=1):
        v0, v1 = band_body * 0.25 + 0.02, (band_body + 1) * 0.25 - 0.02
        ve0, ve1 = band_end * 0.25 + 0.02, (band_end + 1) * 0.25 - 0.02
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            # Slight oval squash for soft textile gravity feel
            ry0, rz0 = rad * 1.06 * math.cos(a0), rad * 0.94 * math.sin(a0)
            ry1, rz1 = rad * 1.06 * math.cos(a1), rad * 0.94 * math.sin(a1)
            p0 = (-x_half, y0 + ry0, z0 + rz0)
            p1 = ( x_half, y0 + ry0, z0 + rz0)
            p2 = ( x_half, y0 + ry1, z0 + rz1)
            p3 = (-x_half, y0 + ry1, z0 + rz1)
            m.add_quad_uv(p0, p1, p2, p3, (0.04, v1), (0.96, v1), (0.96, v0), (0.04, v0))
            # End caps (+X and -X)
            m.add_tri_uv((x_half, y0, z0), p1, p2, (0.5, (ve0 + ve1) * 0.5), (0.1, ve1), (0.9, ve1))
            m.add_tri_uv((-x_half, y0, z0), p3, p0, (0.5, (ve0 + ve1) * 0.5), (0.1, ve1), (0.9, ve1))

    # Three bundled luxury silk bolts stacked neatly together + wooden cores protruding slightly
    rolls = [
        (-0.075, 0.11, 0.34, 0.112),
        ( 0.095, 0.11, 0.32, 0.105),
        ( 0.010, 0.26, 0.33, 0.102),
    ]
    for ry, rz, xh, rad in rolls:
        add_horiz_roll(ry, rz, xh, rad, segs=22, band_body=0, band_end=1)
        # Wooden roller core poking cleanly out both ends
        add_horiz_roll(ry, rz, xh + 0.032, 0.026, segs=10, band_body=3, band_end=3)
        # Conformal crimson-and-gold brocade silk tie sleeves wrapped tightly around EACH silk roll!
        v2_0, v2_1 = 2 * 0.25 + 0.02, 3 * 0.25 - 0.02
        segs = 22
        r_band = rad + 0.0055
        for bx in (-0.15, 0.15):
            bw = 0.034
            for i in range(segs):
                a0 = 2 * math.pi * i / segs
                a1 = 2 * math.pi * (i + 1) / segs
                y0_b, z0_b = ry + r_band * 1.06 * math.cos(a0), rz + r_band * 0.94 * math.sin(a0)
                y1_b, z1_b = ry + r_band * 1.06 * math.cos(a1), rz + r_band * 0.94 * math.sin(a1)
                p0 = (bx - bw, y0_b, z0_b)
                p1 = (bx + bw, y0_b, z0_b)
                p2 = (bx + bw, y1_b, z1_b)
                p3 = (bx - bw, y1_b, z1_b)
                # Map u across ribbon width (x) and v across ribbon edge->gold-trim!
                m.add_quad_uv(p0, p1, p2, p3, (0.04, v2_0), (0.04, v2_1), (0.96, v2_1), (0.96, v2_0))
    # Soft knotted crimson-gold silk bow knot resting atop center-top roll
    for bx in (-0.15, 0.15):
        m.add_sphere(bx, 0.010, 0.26 + 0.102 * 0.94 + 0.014, 0.024, rings=5, segs=8, band=2)

    print(f"  Built aidenn_good_silk ({len(m.tris)} tris: triple rolled champagne silk bolts + conformal crimson-gold bands)")
    return m.to_raw("aidenn_good_silk", "aidenn_mat_silk")


def main():
    print("=== [1/3] Generating donor & HD-ported goods DDS textures ===")
    make_donor_textures()

    MODS_DIR = GAME_DIR / "Modules"
    print("=== [2/3] Building 3 custom handcrafted goods + cloning/porting 10 HD trade goods meshes ===")
    meshes = [
        build_clockwork_parts(),
        clone_and_transform_brf_mesh(GAME_DIR / "CommonRes" / "raw_materials.brf", "raw_silk_bundle", "aidenn_good_baleen", "aidenn_mat_baleen", scale=1.0),
        clone_and_transform_brf_mesh(RES_DIR / "solidandshade.brf", "Gold2", "aidenn_good_copper", "aidenn_mat_copper", scale=1.0),
        clone_and_transform_brf_mesh(MODS_DIR / "1860s Old America 1.5" / "Resource" / "misc_a.brf", "blackpowder_barrel", "aidenn_good_gunpowder", "aidenn_mat_gunpowder", scale=1.0),
        clone_and_transform_brf_mesh(MODS_DIR / "Nova Aetas - v5.0" / "Resource" / "Items.brf", "tobacco", "aidenn_good_tobacco", "aidenn_mat_tobacco", scale=1.0),
        build_silk_bolt(),
        clone_and_transform_brf_mesh(GAME_DIR / "CommonRes" / "goods_meshes.brf", "salt_sack.24", "aidenn_good_saltpeter", "aidenn_mat_saltpeter", scale=1.0),
        build_paper_ream(),
        clone_and_transform_brf_mesh(GAME_DIR / "CommonRes" / "goods_meshes.brf", "wine_barrel.24", "aidenn_good_blubber", "aidenn_mat_blubber", scale=0.95, reset_vcol=True),
        clone_and_transform_brf_mesh(MODS_DIR / "Paradigm Chronomancer" / "Resource" / "new_goods_meshes.brf", "gunpowder", "aidenn_good_coal", "aidenn_mat_coal", scale=1.0),
        clone_and_transform_brf_mesh(MODS_DIR / "The American Civil War Mod Revived" / "Resource" / "misc_e.brf", "beeswax", "aidenn_good_wax", "aidenn_mat_acw_goods", scale=1.0),
        clone_and_transform_brf_mesh(MODS_DIR / "The American Civil War Mod Revived" / "Resource" / "misc_e.brf", "flour", "aidenn_good_flour", "aidenn_mat_acw_goods", scale=1.0),
        clone_and_transform_brf_mesh(GAME_DIR / "CommonRes" / "raw_materials.brf", "grapes_inventory", "aidenn_good_table_grapes", "aidenn_mat_table_grapes", scale=1.0),
    ]

    print("=== [3/3] Packing aidenn_goods_v12_mat.brf & aidenn_goods_v12_geo.brf ===")
    tex_names = [
        "aidenn_good_clockwork_parts.dds",
        "aidenn_good_baleen.dds",
        "aidenn_good_copper.dds",
        "aidenn_good_gunpowder.dds",
        "aidenn_good_tobacco.dds",
        "aidenn_good_silk.dds",
        "aidenn_good_saltpeter.dds",
        "aidenn_good_paper.dds",
        "aidenn_good_blubber.dds",
        "aidenn_good_coal.dds",
        "aidenn_good_acw_goods.dds",
        "aidenn_good_table_grapes.dds",
    ]
    tex_recs = [make_tex_raw(t) for t in tex_names]
    mat_recs = [
        make_mat_raw("aidenn_mat_clockwork_parts", 0, "standart_shader_nobump_nospec", "aidenn_good_clockwork_parts", spec_coef=24.0, sr=0.72, sg=0.62, sb=0.38),
        make_mat_raw("aidenn_mat_baleen", 0, "standart_shader_nobump_nospec", "aidenn_good_baleen", spec_coef=14.0, sr=0.38, sg=0.40, sb=0.44),
        make_mat_raw("aidenn_mat_copper", 0, "standart_shader_nobump_nospec", "aidenn_good_copper", spec_coef=28.0, sr=0.85, sg=0.48, sb=0.32),
        make_mat_raw("aidenn_mat_gunpowder", 0, "standart_shader_nobump_nospec", "aidenn_good_gunpowder", spec_coef=10.0, sr=0.32, sg=0.32, sb=0.34),
        make_mat_raw("aidenn_mat_tobacco", 0, "standart_shader_nobump_nospec", "aidenn_good_tobacco", spec_coef=4.0, sr=0.22, sg=0.18, sb=0.12),
        make_mat_raw("aidenn_mat_silk", 0, "standart_shader_nobump_nospec", "aidenn_good_silk", spec_coef=32.0, sr=0.88, sg=0.82, sb=0.70),
        make_mat_raw("aidenn_mat_saltpeter", 0, "standart_shader_nobump_nospec", "aidenn_good_saltpeter", spec_coef=8.0, sr=0.36, sg=0.35, sb=0.24),
        make_mat_raw("aidenn_mat_paper", 0, "standart_shader_nobump_nospec", "aidenn_good_paper", spec_coef=6.0, sr=0.32, sg=0.30, sb=0.26),
        make_mat_raw("aidenn_mat_blubber", 0, "standart_shader_nobump_nospec", "aidenn_good_blubber", spec_coef=12.0, sr=0.40, sg=0.35, sb=0.28),
        make_mat_raw("aidenn_mat_coal", 0, "standart_shader_nobump_nospec", "aidenn_good_coal", spec_coef=10.0, sr=0.30, sg=0.30, sb=0.32),
        make_mat_raw("aidenn_mat_acw_goods", 0, "standart_shader_nobump_nospec", "aidenn_good_acw_goods", spec_coef=6.0, sr=0.26, sg=0.24, sb=0.20),
        make_mat_raw("aidenn_mat_table_grapes", 0x720, "standart_shader_nobump_nospec", "aidenn_good_table_grapes", spec_coef=16.0, sr=0.42, sg=0.48, sb=0.32),
    ]
    write_full_brf(RES_DIR / "aidenn_goods_v12_mat.brf", [("texture", tex_recs), ("material", mat_recs)])
    write_full_brf(RES_DIR / "aidenn_goods_v12_geo.brf", [("mesh", meshes)])
    print(f"  Wrote aidenn_goods_v12_mat.brf ({len(tex_recs)} tex, {len(mat_recs)} mat) & aidenn_goods_v12_geo.brf ({len(meshes)} meshes)")
    print("=== Aidenn Goods Visual Overhaul Build Complete! ===")


if __name__ == "__main__":
    main()
