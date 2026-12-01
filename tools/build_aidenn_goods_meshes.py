from pathlib import Path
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

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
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

    # --- C. Copper Ingot (cloned Gold2 on Bezoar.dds) ---
    cop = bez_arr.copy()
    clum = 0.299 * cop[..., 0] + 0.587 * cop[..., 1] + 0.114 * cop[..., 2]
    cop[..., 0] = np.clip(clum * 1.24 + 22, 28, 248)
    cop[..., 1] = np.clip(clum * 0.58 + 6, 14, 142)
    cop[..., 2] = np.clip(clum * 0.34 + 2, 8, 88)
    save_dds_full_mips(Image.fromarray(cop.astype(np.uint8), "RGB"), TEX_DIR / "aidenn_good_copper.dds")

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
    # Deep oiled dark mahogany-umber staves + oil-soaked dark rim/lid drips + crisp white-chalk whale-fluke brand!
    is_hoop = (xx_o <= 0.10) & (yy_o >= 0.15) & (yy_o <= 0.42)
    is_lid_only = (xx_o >= 0.49) & (xx_o <= 0.59) & (yy_o >= 0.84)
    is_wood_strip = (xx_o > 0.59) & (yy_o >= 0.84)
    bl = obj_arr.copy()
    blum = 0.299 * bl[..., 0] + 0.587 * bl[..., 1] + 0.114 * bl[..., 2]
    # Base dark oiled staves (deep warm whaler's tar-mahogany, much darker & richer than pale ale_barrel)
    bl_wr = np.clip(blum * 0.64 + 12.0, 22, 118)
    bl_wg = np.clip(blum * 0.42 + 5.0, 14, 78)
    bl_wb = np.clip(blum * 0.27 + 2.0, 10, 52)
    # Oil-soaked dark glistening lid & top seepage
    lid_r = np.clip(blum * 0.36 + 6.0, 14, 62)
    lid_g = np.clip(blum * 0.25 + 4.0, 10, 46)
    lid_b = np.clip(blum * 0.18 + 3.0, 8, 34)
    # Dark vertical whale-oil drip stains running down from top rim of staves (y_img ~ 0.84..0.90)
    drip_wave = 0.882 + 0.028 * np.sin(xx_o * 92.0) + 0.016 * np.cos(xx_o * 175.0)
    oil_drip = is_wood_strip & (yy_o < drip_wave)
    bl_wr = np.where(oil_drip, bl_wr * 0.50, bl_wr)
    bl_wg = np.where(oil_drip, bl_wg * 0.48, bl_wg)
    bl_wb = np.where(oil_drip, bl_wb * 0.46, bl_wb)
    # Dark aged iron hoops
    bl_hr = np.clip(blum * 0.52 + 14.0, 30, 98)
    bl_hg = np.clip(blum * 0.48 + 11.0, 26, 92)
    bl_hb = np.clip(blum * 0.46 + 10.0, 24, 88)
    bl[..., 0] = np.where(is_hoop, bl_hr, np.where(is_lid_only, lid_r, bl_wr))
    bl[..., 1] = np.where(is_hoop, bl_hg, np.where(is_lid_only, lid_g, bl_wg))
    bl[..., 2] = np.where(is_hoop, bl_hb, np.where(is_lid_only, lid_b, bl_wb))
    bl_im = Image.fromarray(bl.astype(np.uint8), "RGB")
    # Paint crisp chalk-white Whale Fluke & Crossed Harpoon brand stencil across front & back barrel faces (u=0.655 front-facing & u=0.845 back)!
    dr_bl = ImageDraw.Draw(bl_im)
    for cx_u in (0.655, 0.845):
        cx_p = int(cx_u * oW)
        cy_p = int(0.928 * oH)
        chalk = (232, 226, 206)
        # Bold iconic whale tail fluke (flukes sweep cleanly up & outward!)
        dr_bl.polygon([
            (cx_p - 5, cy_p + 20), (cx_p + 5, cy_p + 20),
            (cx_p + 7, cy_p + 1), (cx_p + 30, cy_p - 12), (cx_p + 25, cy_p - 23),
            (cx_p + 6, cy_p - 13), (cx_p, cy_p - 5), (cx_p - 6, cy_p - 13),
            (cx_p - 25, cy_p - 23), (cx_p - 30, cy_p - 12), (cx_p - 7, cy_p + 1),
        ], fill=chalk)
        # White chalk stencil band ring & harpoon line
        dr_bl.line([(cx_p - 24, cy_p + 18), (cx_p + 24, cy_p - 22)], fill=(214, 204, 180), width=3)
        dr_bl.ellipse([cx_p - 34, cy_p - 29, cx_p + 34, cy_p + 27], outline=(202, 194, 172), width=3)
    save_dds_full_mips(bl_im, TEX_DIR / "aidenn_good_blubber.dds")
    print("  Built 7 donor/HD-ported goods DDS textures (copper/gunpowder/tobacco/coal/acw_goods/table_grapes/blubber)")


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

    # Band 1: High-contrast burnished antique golden brass (baked metallic sheen + deep bronze shadows for nospec shader!)
    # Anisotropic brushed specular highlight bands along U + dark oiled bevel shadows along V edges!
    u_n = xx / float(W)
    v_n = yy / float(bh)
    aniso = (
        np.exp(-((u_n - 0.26) / 0.11) ** 2) * 86.0
        + np.exp(-((u_n - 0.74) / 0.09) ** 2) * 72.0
        - np.exp(-((u_n - 0.50) / 0.13) ** 2) * 58.0
    )
    bevel_edge = np.exp(-((v_n - 0.16) / 0.08) ** 2) * 38.0 - (1.0 - np.sin(v_n * math.pi)) * 46.0
    brush = np.sin(yy * 0.9) * 7.0 + rng.normal(0, 4.0, (bh, W))
    sh1 = aniso + bevel_edge + brush
    arr[bh : 2 * bh] = np.stack(
        [
            np.clip(186 + sh1 * 1.05, 86, 255),
            np.clip(134 + sh1 * 0.88, 54, 224),
            np.clip(28 + sh1 * 0.36, 8, 92),
        ],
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
        # Baked vertex-color metallic lighting: blazing gold tips, rich brass faces, deep bronze bore shadows!
        c_tip = 0xFFFFFFFF
        c_face = 0xFFEAD4A8
        c_flank = 0xFFBC9B68
        c_bore = 0xFF7D623C
        segs = n_teeth * 2
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            # Anisotropic angle-based metallic sheen across gear disc!
            u_a = 0.08 + 0.84 * ((i % 8) / 8.0)
            u_b = 0.08 + 0.84 * (((i % 8) + 1) / 8.0)
            uv_face = ((u_a, v1), (u_b, v1), (u_b, v0), (u_a, v0))
            # Top & bottom annular faces
            p_in0_t, p_in1_t = xf(r_hub * c0, r_hub * s0, hz_g), xf(r_hub * c1, r_hub * s1, hz_g)
            p_out0_t, p_out1_t = xf(r_root * c0, r_root * s0, hz_g), xf(r_root * c1, r_root * s1, hz_g)
            p_in0_b, p_in1_b = xf(r_hub * c0, r_hub * s0, -hz_g), xf(r_hub * c1, r_hub * s1, -hz_g)
            p_out0_b, p_out1_b = xf(r_root * c0, r_root * s0, -hz_g), xf(r_root * c1, r_root * s1, -hz_g)
            m.add_quad_uv(p_in0_t, p_out0_t, p_out1_t, p_in1_t, *uv_face, col=c_face)
            m.add_quad_uv(p_in1_b, p_out1_b, p_out0_b, p_in0_b, *uv_face, col=c_flank)
            # Inner bore wall (deep recessed shadow!)
            m.add_quad_uv(p_in0_b, p_in0_t, p_in1_t, p_in1_b, *uvq, col=c_bore)
            # Outer rim wall
            m.add_quad_uv(p_out1_b, p_out1_t, p_out0_t, p_out0_b, *uvq, col=c_flank)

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
                # Bright golden gleam UV centered on Band 1 highlight band (u=0.26)!
                uv_gleam = ((0.18, v0 + 0.04), (0.34, v0 + 0.04), (0.34, v0 + 0.08), (0.18, v0 + 0.08))
                m.add_quad_uv(q0_t, q3_t, q2_t, q1_t, *uv_gleam, col=c_tip)
                m.add_quad_uv(q1_b, q2_b, q3_b, q0_b, *uvq, col=c_flank)
                m.add_quad_uv(q3_b, q3_t, q2_t, q2_b, *uv_gleam, col=c_tip)   # blazing specular tooth tip!
                m.add_quad_uv(q0_b, q0_t, q3_t, q3_b, *uvq, col=c_bore)        # dark bronze tooth flank 0
                m.add_quad_uv(q2_b, q2_t, q1_t, q1_b, *uvq, col=c_flank)       # medium flank 1

        # Raised center axle boss + 4 spokes
        for si in range(4):
            ang = si * math.pi / 2.0
            ca, sa = math.cos(ang), math.sin(ang)
            nx, ny = -sa * 0.014, ca * 0.014
            s0 = xf(-nx, -ny, hz_g * 0.6); s1 = xf(nx, ny, hz_g * 0.6)
            s2 = xf(r_hub * ca + nx, r_hub * sa + ny, hz_g * 0.6)
            s3 = xf(r_hub * ca - nx, r_hub * sa - ny, hz_g * 0.6)
            m.add_quad_uv(s0, s1, s2, s3, *uvq, col=c_flank)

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


def build_saltpeter_tub():
    """
    Open-topped coopered weathered-ash wooden tub brimming with frosted ash-white / pale silver-grey
    crystalline potassium nitrate (saltpeter / 硝石) — ZERO yellow tint (never collides with sulphur!)
    and 100% distinct silhouette from coal/salt burlap sacks!
    """
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(1776)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Cool frosted ash-white / pale silver-grey potassium nitrate crystals (ZERO yellow!)
    facet = np.sin(xx * 0.35 + yy * 0.25) * 14.0 + np.cos(xx * 0.7 - yy * 0.6) * 10.0
    sparkle = (rng.random((bh, W)) < 0.14).astype(np.float32) * 28.0
    grain = rng.normal(0, 9.0, (bh, W))
    base0 = 204.0 + facet + sparkle + grain
    arr[0:bh] = np.stack(
        [np.clip(base0 - 2.0, 148, 246), np.clip(base0, 152, 248), np.clip(base0 + 5.0, 158, 252)],
        axis=-1,
    ).astype(np.uint8)

    # Band 1: Weathered pale-greyish aged ash wooden tub staves (distinct from brown blubber & oak barrels)
    seam = ((xx % 32) < 2.2)
    wood_g = np.sin(yy * 0.12 + np.sin(xx * 0.08) * 1.6) * 10.0 + rng.normal(0, 5.0, (bh, W))
    r1 = np.clip(114 + wood_g, 58, 150)
    g1 = np.clip(108 + wood_g, 54, 144)
    b1 = np.clip(98 + wood_g, 48, 134)
    r1[seam] *= 0.42; g1[seam] *= 0.42; b1[seam] *= 0.42
    arr[bh : 2 * bh] = np.stack([r1, g1, b1], axis=-1).astype(np.uint8)

    # Band 2: Dark forged iron tub hoops
    g2 = np.sin(xx * 0.10) * 10.0 + rng.normal(0, 4.5, (bh, W))
    arr[2 * bh : 3 * bh] = np.stack(
        [np.clip(64 + g2, 34, 102), np.clip(66 + g2, 36, 104), np.clip(70 + g2, 38, 110)],
        axis=-1,
    ).astype(np.uint8)

    # Band 3: Frost-dusted upper rim wood (ash wood dusted with cool white nitrate powder)
    frost = np.clip((1.0 - yy / float(bh)) * 78.0 + rng.normal(0, 12.0, (bh, W)), 0, 96)
    arr[3 * bh : 4 * bh] = np.stack(
        [np.clip(124 + frost, 82, 232), np.clip(122 + frost, 80, 234), np.clip(118 + frost * 1.05, 78, 238)],
        axis=-1,
    ).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "aidenn_good_saltpeter.dds")

    m = ArchMesh(tile_m=1.0)
    segs = 16
    r_bot, r_top, h_tub = 0.23, 0.28, 0.40
    # Outer tapered wooden tub staves (Band 1)
    m.add_cylinder(0.0, 0.0, 0.0, h_tub, r_bot, r_top, segs=segs, band=1, cap_top=False)
    # Upper wooden rim lip dusted with frost-white saltpeter (Band 3)
    v3_0, v3_1 = 3 * 0.25 + 0.02, 4 * 0.25 - 0.02
    r_in = r_top - 0.032
    for i in range(segs):
        a0 = 2 * math.pi * i / segs
        a1 = 2 * math.pi * (i + 1) / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        m.add_quad_uv(
            (r_in * c0, r_in * s0, h_tub), (r_top * c0, r_top * s0, h_tub),
            (r_top * c1, r_top * s1, h_tub), (r_in * c1, r_in * s1, h_tub),
            (0.1, v3_1), (0.9, v3_1), (0.9, v3_0), (0.1, v3_0),
        )
        # Inner upper wall down to crystal fill line
        m.add_quad_uv(
            (r_in * c1, r_in * s1, h_tub - 0.08), (r_in * c0, r_in * s0, h_tub - 0.08),
            (r_in * c0, r_in * s0, h_tub), (r_in * c1, r_in * s1, h_tub),
            (0.1, v3_1), (0.9, v3_1), (0.9, v3_0), (0.1, v3_0),
        )
    # 2 heavy iron tub hoops (Band 2)
    for hz, hr in [(0.08, 0.244), (0.31, 0.273)]:
        m.add_cylinder(0.0, 0.0, hz, hz + 0.042, hr, hr + 0.005, segs=segs, band=2, cap_top=False)
    # Heaped crystalline ash-white potassium nitrate mound rising proudly out of tub! (Band 0)
    rings = [
        (0.35, 0.245, 0.00),
        (0.41, 0.215, 0.015),
        (0.47, 0.145, 0.018),
        (0.52, 0.055, 0.012),
    ]
    v0_0, v0_1 = 0.02, 0.23
    rng_m = np.random.default_rng(77)
    ring_pts = []
    for rz, rr, jit in rings:
        pts = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            dr = float(rng_m.uniform(-jit, jit))
            dz = float(rng_m.uniform(-jit * 0.5, jit * 0.7))
            pts.append(((rr + dr) * math.cos(a), (rr + dr) * math.sin(a), rz + dz))
        ring_pts.append(pts)
    for ri in range(len(ring_pts) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            col_c = 0xFFFFFFFF if (i + ri) % 2 == 0 else 0xFFE2E6EC
            m.add_quad_uv(
                ring_pts[ri][i], ring_pts[ri][ni], ring_pts[ri + 1][ni], ring_pts[ri + 1][i],
                (i / segs, v0_1), ((i + 1) / segs, v0_1), ((i + 1) / segs, v0_0), (i / segs, v0_0),
                col=col_c,
            )
    apex = (0.0, 0.0, 0.545)
    for i in range(segs):
        ni = (i + 1) % segs
        m.add_tri_uv(apex, ring_pts[-1][i], ring_pts[-1][ni], (0.5, 0.12), (0.1, v0_1), (0.9, v0_1))

    print(f"  Built aidenn_good_saltpeter ({len(m.tris)} tris: coopered wooden tub + frosted ash-white nitrate crystals)")
    return m.to_raw("aidenn_good_saltpeter", "aidenn_mat_saltpeter")


def build_baleen_bundle():
    """
    Authentic whaler's bundle of 6 stacked thin flat dark-brown whalebone baleen plates (鲸须板束):
      - 6 gently arched, tapered flat keratin blades (0.78m long, dark chocolate-brown to charcoal-umber)
      - Signature fine hair-like comb bristle fringe (毛刷状须缘) via RGBA DXT5 alpha-cutout (flags=0x720)
        running continuously along the concave inner edge of EVERY plate!
      - Bound tightly by 2 twisted natural tan hemp cord straps w/ top knots!
    """
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(1851)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[..., 3] = 255
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Dark chocolate-brown to charcoal-umber keratin baleen plates (longitudinal growth ridges!)
    ridge = np.sin(xx * 0.14) * 14.0 + np.sin(yy * 0.55) * 9.0 + rng.normal(0, 4.5, (bh, W))
    arr[0:bh, :, 0] = np.clip(62 + ridge, 24, 108).astype(np.uint8)
    arr[0:bh, :, 1] = np.clip(44 + ridge * 0.80, 17, 80).astype(np.uint8)
    arr[0:bh, :, 2] = np.clip(33 + ridge * 0.65, 13, 62).astype(np.uint8)

    # Band 1: Fine whalebone comb-hair bristle fringe (毛刷状须缘 — DXT5 alpha-cutout fine individual strands!)
    # yy=0 -> root along plate edge (solid dark umber); yy=bh-1 -> ragged separated horsehair tips (dusty warm taupe!)
    vn = yy / float(bh - 1)
    # Gently wavy strand phase across X (~128 individual bristles across 512px = 4px pitch!)
    wave_x = xx + np.sin(vn * math.pi * 1.4 + xx * 0.04) * 2.4
    strand_id = np.floor(wave_x / 3.8).astype(np.int32)
    strand_frac = (wave_x / 3.8) - strand_id  # 0..1 inside each bristle slot
    # Deterministic per-strand length & shade variation (organic frayed broom/comb silhouette!)
    strand_hash = np.sin(strand_id.astype(np.float32) * 12.9898 + 4.1414) * 43758.5453
    strand_r1 = strand_hash - np.floor(strand_hash)
    strand_hash2 = np.sin(strand_id.astype(np.float32) * 78.233 + 1.618) * 19341.123
    strand_r2 = strand_hash2 - np.floor(strand_hash2)
    strand_len = 0.56 + 0.42 * strand_r1
    # Tapered hair bristle width: thick & solid near root (vn < 0.24), fine separated hairs toward tip!
    half_w = np.clip(0.46 - 0.22 * vn, 0.16, 0.48)
    in_strand = (np.abs(strand_frac - 0.5) <= half_w) & (vn <= strand_len)
    solid_root = vn < (0.18 + 0.08 * strand_r2)
    alpha1 = np.where(solid_root | in_strand, 255, 0).astype(np.uint8)
    # Warm dark umber roots fading to dusty bone-taupe tips so fine hairs read cleanly against dark UI!
    shade = (strand_r2 - 0.5) * 32.0 + rng.normal(0, 6.0, (bh, W))
    tip_bright = vn * 48.0
    arr[bh : 2 * bh, :, 0] = np.clip(78 + tip_bright + shade, 28, 174).astype(np.uint8)
    arr[bh : 2 * bh, :, 1] = np.clip(62 + tip_bright * 0.86 + shade * 0.85, 22, 148).astype(np.uint8)
    arr[bh : 2 * bh, :, 2] = np.clip(46 + tip_bright * 0.70 + shade * 0.70, 16, 118).astype(np.uint8)
    arr[bh : 2 * bh, :, 3] = alpha1

    # Band 2: Twisted natural pale-tan hemp binding rope
    tw = np.sin((xx + yy * 1.5) * 0.45) * 18.0 + rng.normal(0, 5.5, (bh, W))
    arr[2 * bh : 3 * bh, :, 0] = np.clip(166 + tw, 96, 210).astype(np.uint8)
    arr[2 * bh : 3 * bh, :, 1] = np.clip(136 + tw * 0.85, 76, 176).astype(np.uint8)
    arr[2 * bh : 3 * bh, :, 2] = np.clip(90 + tw * 0.65, 48, 124).astype(np.uint8)

    # Band 3: Cut cross-section end-grain of dark keratin plate
    g3 = rng.normal(0, 6.0, (bh, W))
    arr[3 * bh : 4 * bh, :, 0] = np.clip(50 + g3, 20, 82).astype(np.uint8)
    arr[3 * bh : 4 * bh, :, 1] = np.clip(37 + g3, 15, 64).astype(np.uint8)
    arr[3 * bh : 4 * bh, :, 2] = np.clip(28 + g3, 12, 50).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGBA"), TEX_DIR / "aidenn_good_baleen.dds", comp="dxt5")

    m = ArchMesh(tile_m=1.0)
    n_plates = 6
    n_len = 10
    x_len = 0.78
    v0_0, v0_1 = 0.02, 0.23
    v1_0, v1_1 = 0.255, 0.495
    v3_0, v3_1 = 0.77, 0.98

    for pi in range(n_plates):
        z_base = 0.015 + pi * 0.024
        th = 0.0135
        # Subtle fan/stagger so each stacked flat blade & its hair fringe layer reads clearly!
        y_off = (pi - 2.5) * 0.0045
        col_pl = 0xFFFFFFFF if pi % 2 == 0 else 0xFFE2D8CE
        for s in range(n_len):
            t0 = s / float(n_len)
            t1 = (s + 1) / float(n_len)
            x0, x1 = -x_len * 0.5 + t0 * x_len, -x_len * 0.5 + t1 * x_len
            # Natural graceful saber taper & gentle upward arch of real whale baleen!
            w0 = 0.185 - 0.068 * t0
            w1 = 0.185 - 0.068 * t1
            arch0 = 0.028 * math.sin(t0 * math.pi)
            arch1 = 0.028 * math.sin(t1 * math.pi)
            y_bk0, y_fr0 = y_off + w0 * 0.55, y_off - w0 * 0.45
            y_bk1, y_fr1 = y_off + w1 * 0.55, y_off - w1 * 0.45
            zb0, zt0 = z_base + arch0, z_base + arch0 + th
            zb1, zt1 = z_base + arch1, z_base + arch1 + th
            # Top & bottom flat keratin plate faces (Band 0)
            m.add_quad_uv((x0, y_fr0, zt0), (x1, y_fr1, zt1), (x1, y_bk1, zt1), (x0, y_bk0, zt0), (t0, v0_1), (t1, v0_1), (t1, v0_0), (t0, v0_0), col=col_pl)
            m.add_quad_uv((x0, y_bk0, zb0), (x1, y_bk1, zb1), (x1, y_fr1, zb1), (x0, y_fr0, zb0), (t0, v0_1), (t1, v0_1), (t1, v0_0), (t0, v0_0), col=0xFFB8ACA0)
            # Smooth outer spine edge (+Y)
            m.add_quad_uv((x1, y_bk1, zb1), (x0, y_bk0, zb0), (x0, y_bk0, zt0), (x1, y_bk1, zt1), (t1, v0_1), (t0, v0_1), (t0, v0_0), (t1, v0_0), col=col_pl)
            # Thin front plate edge (-Y) where bristles emerge
            m.add_quad_uv((x0, y_fr0, zb0), (x1, y_fr1, zb1), (x1, y_fr1, zt1), (x0, y_fr0, zt0), (t0, v0_1), (t1, v0_1), (t1, v0_0), (t0, v0_0), col=0xFFD0C4B8)
            # Continuous double-sided fine hair-bristle fringe skirt along concave front edge (-Y, Band 1 alpha-cutout!)
            f_len0 = 0.068 - 0.018 * t0
            f_len1 = 0.068 - 0.018 * t1
            y_tip0, y_tip1 = y_fr0 - f_len0, y_fr1 - f_len1
            z_root0, z_root1 = zb0 + th * 0.55, zb1 + th * 0.55
            z_tip0, z_tip1 = z_root0 - 0.014, z_root1 - 0.014
            u0_f = t0 * 2.0 + pi * 0.17
            u1_f = t1 * 2.0 + pi * 0.17
            # Top & underside of fine bristled fringe skirt (v1_0=root, v1_1=ragged hair tips!)
            m.add_quad_uv(
                (x0, y_tip0, z_tip0), (x1, y_tip1, z_tip1), (x1, y_fr1, z_root1), (x0, y_fr0, z_root0),
                (u0_f, v1_1), (u1_f, v1_1), (u1_f, v1_0), (u0_f, v1_0), col=0xFFF0E6DA,
            )
            m.add_quad_uv(
                (x0, y_fr0, z_root0 - 0.002), (x1, y_fr1, z_root1 - 0.002), (x1, y_tip1, z_tip1 - 0.002), (x0, y_tip0, z_tip0 - 0.002),
                (u0_f, v1_0), (u1_f, v1_0), (u1_f, v1_1), (u0_f, v1_1), col=0xFFC2B4A4,
            )
            # End caps at s=0 and s=n_len-1 (Band 3)
            if s == 0:
                m.add_quad_uv((x0, y_bk0, zb0), (x0, y_fr0, zb0), (x0, y_fr0, zt0), (x0, y_bk0, zt0), (0.1, v3_1), (0.9, v3_1), (0.9, v3_0), (0.1, v3_0))
            if s == n_len - 1:
                m.add_quad_uv((x1, y_fr1, zb1), (x1, y_bk1, zb1), (x1, y_bk1, zt1), (x1, y_fr1, zt1), (0.1, v3_1), (0.9, v3_1), (0.9, v3_0), (0.1, v3_0))

    # Two tight twisted tan hemp binding cord straps + top knots (Band 2)
    for rx in (-0.17, 0.17):
        t_r = (rx + x_len * 0.5) / x_len
        w_r = 0.185 - 0.068 * t_r
        arch_r = 0.028 * math.sin(t_r * math.pi)
        z_lo = 0.010 + arch_r
        z_hi = 0.015 + (n_plates - 1) * 0.024 + 0.018 + arch_r
        m.add_box(rx - 0.014, rx + 0.014, -w_r * 0.48, w_r * 0.58, z_lo, z_hi, band=2, top=True, bottom=True)
        m.add_sphere(rx, 0.01, z_hi + 0.012, 0.020, rings=5, segs=8, band=2)

    print(f"  Built aidenn_good_baleen ({len(m.tris)} tris: 6 flat dark-brown keratin plates + alpha-cutout fine bristle fringe + hemp ties)")
    return m.to_raw("aidenn_good_baleen", "aidenn_mat_baleen")


def fix_acw_coffee_collision():
    """Rename duplicate mesh `coffee` in acw_ports_geo.brf -> `acw_prop_coffee` so 0 cross-BRF collisions exist across all 92 trade goods."""
    brf_path = RES_DIR / "acw_ports_geo.brf"
    secs = frs.parse_brf(str(brf_path), stop_on_unknown=True)
    changed = False
    new_secs = []
    for st, recs in secs:
        if not isinstance(recs, list):
            continue
        if st != "mesh":
            new_secs.append((st, [r["raw"] for r in recs]))
            continue
        out_recs = []
        for r in recs:
            raw = r["raw"]
            if r["name"] == "coffee":
                nl = struct.unpack_from("<I", raw, 0)[0]
                raw = pack_tag("acw_prop_coffee") + raw[4 + nl :]
                changed = True
            out_recs.append(raw)
        new_secs.append((st, out_recs))
    if changed:
        write_full_brf(brf_path, new_secs)
        print("  Renamed duplicate `coffee` -> `acw_prop_coffee` in Resource/acw_ports_geo.brf (0 collisions!)")


def main():
    print("=== [1/3] Generating donor & HD-ported goods DDS textures ===")
    make_donor_textures()
    fix_acw_coffee_collision()

    MODS_DIR = GAME_DIR / "Modules"
    print("=== [2/3] Building 5 custom handcrafted goods + cloning/porting 8 HD trade goods meshes ===")
    meshes = [
        build_clockwork_parts(),
        build_baleen_bundle(),
        clone_and_transform_brf_mesh(RES_DIR / "solidandshade.brf", "Gold2", "aidenn_good_copper", "aidenn_mat_copper", scale=1.0),
        clone_and_transform_brf_mesh(MODS_DIR / "1860s Old America 1.5" / "Resource" / "misc_a.brf", "blackpowder_barrel", "aidenn_good_gunpowder", "aidenn_mat_gunpowder", scale=1.0),
        clone_and_transform_brf_mesh(MODS_DIR / "Nova Aetas - v5.0" / "Resource" / "Items.brf", "tobacco", "aidenn_good_tobacco", "aidenn_mat_tobacco", scale=1.0),
        build_silk_bolt(),
        build_saltpeter_tub(),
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
        make_mat_raw("aidenn_mat_baleen", 0x720, "standart_shader_nobump_nospec", "aidenn_good_baleen", spec_coef=14.0, sr=0.38, sg=0.40, sb=0.44),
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
