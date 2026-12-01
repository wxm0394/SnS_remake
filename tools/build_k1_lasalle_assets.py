from pathlib import Path
#!/usr/bin/env python3
"""
Build & pack K1 City 1: Fort Lasalle (town_4 / 拉萨尔堡) dedicated assets:
  1. k1l_french_barracks  (ported Sayazn 1792_building_b: stripped CAFE shopfronts -> grim Herrerian grey
                           limestone 1808 French stone garrison barracks w/ 'CASERNE N° 2' stone lintel)
  2. k1l_cannon_12lb      (ported Carpathian 12-pounder Napoleonic field cannon + bo_ collision)
  3. k1l_cannon_6lb       (ported Carpathian 6-pounder Napoleonic field cannon + bo_ collision)
  4. k1l_fortress_cannon  (cloned WSC cannon_prop_01 heavy upper-rampart siege gun + bo_ collision)
  5. k1l_execution_wall   (Goya 'Third of May 1808' bullet-pocked scarred limestone Execution Wall + stakes)
  6. k1l_goya_lantern     (Goya square sheet-iron Napoleonic ground box lantern w/ warm glowing panes)

Outputs:
  - Textures/k1l_*.dds (full-mipmap DXT1/DXT5 DDS textures)
  - Resource/k1_lasalle_mat.brf
  - Resource/k1_lasalle_geo.brf
"""
import math
import os
import pathlib
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
MODS_DIR = GAME_DIR / "Modules"
LAB_DIR = MODS_DIR / "SnS_remake"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(LAB_DIR / "tools"))
import fix_rigging_and_skin_shaders as frs
from build_toledo_landmarks import ArchMesh, ManifoldBodyBuilder, pack_tag, save_dds_full_mips, write_full_brf
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def build_box_body_raw(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bytes:
    bb = ManifoldBodyBuilder()
    bb.add_box(x0, x1, y0, y1, z0, z1)
    return bb.to_raw(name)


def remap_mesh_raw(raw: bytes, new_name: str, new_mat: str, scale: float = 1.0) -> bytes:
    """Rename mesh, remap material name, optionally uniform-scale positions."""
    o = 0
    nl = struct.unpack_from("<I", raw, o)[0]
    o += 4 + nl
    flags_bytes = raw[o : o + 4]
    o += 4
    ml = struct.unpack_from("<I", raw, o)[0]
    o += 4 + ml
    npos = struct.unpack_from("<I", raw, o)[0]
    o += 4
    if abs(scale - 1.0) < 1e-6:
        pos_bytes = raw[o : o + npos * 12]
    else:
        buf = bytearray(npos * 12)
        for i in range(npos):
            x, y, z = struct.unpack_from("<3f", raw, o + i * 12)
            struct.pack_into("<3f", buf, i * 12, x * scale, y * scale, z * scale)
        pos_bytes = bytes(buf)
    tail = raw[o + npos * 12 :]
    return pack_tag(new_name) + flags_bytes + pack_tag(new_mat) + struct.pack("<I", npos) + pos_bytes + tail


def desaturate_herrerian(im: Image.Image, target_tint=(0.98, 0.99, 1.00), lum_scale=0.88, lum_bias=4.0, keep_sat=0.18) -> Image.Image:
    """Convert warm stucco/brick into cool weathered Guadarrama/French limestone grey."""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    out = np.zeros_like(arr)
    for c in range(3):
        gray = lum * target_tint[c]
        blended = gray * (1.0 - keep_sat) + arr[..., c] * keep_sat
        out[..., c] = np.clip(blended * lum_scale + lum_bias, 16, 232)
    return Image.fromarray(out.astype(np.uint8), "RGB")


# ===========================================================================
# 1. French Stone Garrison Barracks (ported & sanitized Sayazn 1792_building_b)
# ===========================================================================
def build_french_barracks():
    say_tex = MODS_DIR / "Sayazn（美化脸）" / "Textures"
    say_brf = MODS_DIR / "Sayazn（美化脸）" / "Resource" / "1792_scene.brf"

    tex_recs = []
    mat_recs = []

    def emit_mat(suffix: str, im: Image.Image, comp: str = "dxt1", flags: int = 0):
        tname = f"k1l_bar_{suffix}.dds"
        mname = f"k1l_mat_bar_{suffix}"
        save_dds_full_mips(im, TEX_DIR / tname, comp=comp)
        tex_recs.append(make_tex_raw(tname))
        mat_recs.append(make_mat_raw(mname, flags, "standart_shader_nobump_nospec", f"k1l_bar_{suffix}", spec_coef=8.0, sr=0.28, sg=0.28, sb=0.30))
        return mname

    # Process every cafe_bar_* texture cleanly into grim Napoleonic military barracks materials!
    # a: stone plinth -> cool dark grey ashlar
    emit_mat("a", desaturate_herrerian(Image.open(say_tex / "cafe_bar_a.dds"), lum_scale=0.82, keep_sat=0.12))
    # c: WAS "CHOCOLAT / CAFE ANTOINE" shopfront -> REPLACE with grim barred stone barracks windows!
    win_j = desaturate_herrerian(Image.open(say_tex / "cafe_bar_j.dds"), lum_scale=0.88, keep_sat=0.22).resize((128, 128))
    shut_o = desaturate_herrerian(Image.open(say_tex / "cafe_bar_o.dds"), lum_scale=0.82, keep_sat=0.28).resize((128, 128))
    stone_l = desaturate_herrerian(Image.open(say_tex / "cafe_bar_l.dds"), lum_scale=0.78, keep_sat=0.10).resize((256, 128))
    bar_c = stone_l.copy()
    # Tile 3 military barred windows across the ground-floor arcade bays!
    for wx in (14, 96, 178):
        w_tile = win_j.resize((64, 96))
        bar_c.paste(w_tile, (wx, 18))
        dr = ImageDraw.Draw(bar_c)
        dr.rectangle([wx - 2, 16, wx + 66, 114], outline=(48, 50, 52), width=3)
        # Iron security bars across barracks ground windows
        for bx in range(wx + 12, wx + 60, 14):
            dr.line([(bx, 18), (bx, 114)], fill=(30, 32, 35), width=2)
    emit_mat("c", bar_c)

    # d: Grand arched stone doorway -> weathered limestone grey portal
    emit_mat("d", desaturate_herrerian(Image.open(say_tex / "cafe_bar_d.dds"), lum_scale=0.86, keep_sat=0.25))

    # e: WAS "CAFE BAR" neon/painted sign -> REPLACE with sober carved limestone lintel plaque "CASERNE N° 2"!
    plaque = Image.new("RGB", (256, 64), (82, 84, 82))
    rng = np.random.default_rng(1808)
    parr = np.asarray(plaque, dtype=np.float32) + rng.normal(0, 6.0, (64, 256, 3))
    plaque = Image.fromarray(np.clip(parr, 24, 160).astype(np.uint8), "RGB")
    drp = ImageDraw.Draw(plaque)
    drp.rectangle([4, 4, 251, 59], outline=(46, 48, 48), width=3)
    drp.rectangle([9, 9, 246, 54], outline=(112, 114, 110), width=1)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    txt = "CASERNE  N° 2"
    bbox = drp.textbbox((0, 0), txt, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    drp.text(((256 - tw) // 2 + 1, (64 - th) // 2 - 2 + 1), txt, fill=(28, 30, 32), font=font)
    drp.text(((256 - tw) // 2, (64 - th) // 2 - 2), txt, fill=(196, 194, 184), font=font)
    emit_mat("e", plaque)

    # f, g, h, i, j, k, l, m, n, o: preserve architecture, harmonize into cool grim 1808 French stone & dark slate!
    emit_mat("f", desaturate_herrerian(Image.open(say_tex / "cafe_bar_f.dds"), lum_scale=0.80, keep_sat=0.15))
    emit_mat("g", Image.open(say_tex / "cafe_bar_g.dds").convert("RGBA"), comp="dxt5", flags=0x720)
    emit_mat("h", desaturate_herrerian(Image.open(say_tex / "cafe_bar_h.dds"), lum_scale=0.82, keep_sat=0.14))
    emit_mat("i", desaturate_herrerian(Image.open(say_tex / "cafe_bar_i.dds"), lum_scale=0.78, keep_sat=0.18))
    emit_mat("j", desaturate_herrerian(Image.open(say_tex / "cafe_bar_j.dds"), lum_scale=0.90, keep_sat=0.24))
    emit_mat("k", desaturate_herrerian(Image.open(say_tex / "cafe_bar_k.dds"), lum_scale=0.84, keep_sat=0.14))
    emit_mat("l", desaturate_herrerian(Image.open(say_tex / "cafe_bar_l.dds"), lum_scale=0.88, keep_sat=0.12))
    # m: Mansard slate roof -> deep dark Herrerian slate grey!
    emit_mat("m", desaturate_herrerian(Image.open(say_tex / "cafe_bar_m.dds"), target_tint=(0.94, 0.96, 1.00), lum_scale=0.66, keep_sat=0.10))
    emit_mat("n", Image.open(say_tex / "cafe_bar_n.dds").convert("RGBA"), comp="dxt5", flags=0x720)
    emit_mat("o", desaturate_herrerian(Image.open(say_tex / "cafe_bar_o.dds"), lum_scale=0.84, keep_sat=0.28))

    # Extract all 17 submeshes of 1792_building_b and remap their materials!
    secs = frs.parse_brf(str(say_brf), stop_on_unknown=True)
    meshes = []
    for st, recs in secs:
        if st != "mesh":
            continue
        for r in recs:
            nm = r["name"]
            if nm == "1792_building_b" or nm.startswith("1792_building_b."):
                if ".lod" in nm.lower():
                    continue
                raw = r["raw"]
                o = 4 + struct.unpack_from("<I", raw, 0)[0] + 4
                ml = struct.unpack_from("<I", raw, o)[0]
                old_mat = raw[o + 4 : o + 4 + ml].decode("latin1")
                suf = old_mat.split("_")[-1]  # cafe_bar_x -> x
                new_nm = nm.replace("1792_building_b", "k1l_french_barracks", 1)
                new_mat = f"k1l_mat_bar_{suf}"
                meshes.append(remap_mesh_raw(raw, new_nm, new_mat, scale=1.0))

    body = build_box_body_raw("bo_k1l_french_barracks", -6.0, 5.7, -5.2, 4.7, -0.1, 10.0)
    print(f"  Built k1l_french_barracks ({len(meshes)} submeshes, sanitized CAFE -> CASERNE N° 2, cool limestone & dark slate)")
    return tex_recs, mat_recs, meshes, [body]


# ===========================================================================
# 2. Napoleonic Field Artillery (12-lb & 6-lb) + Upper Rampart Fortress Gun
# ===========================================================================
def build_lasalle_artillery():
    car_brf = MODS_DIR / "Carpathian Solid & Shade" / "Resource" / "Innistrad_architecture_2.brf"
    car_tex = MODS_DIR / "Carpathian Solid & Shade" / "Textures" / "cannon_a.dds"
    wsc_brf = RES_DIR / "wsc_strongholds_geo.brf"

    # Slightly deepen & polish cannon_a.dds for crisp bronze-and-olive Gribeauval field carriage under nospec
    im_c = Image.open(car_tex).convert("RGB")
    save_dds_full_mips(im_c, TEX_DIR / "k1l_cannon_a.dds", comp="dxt1")
    tex_recs = [make_tex_raw("k1l_cannon_a.dds")]
    mat_recs = [
        make_mat_raw("k1l_mat_cannon_a", 0, "standart_shader_nobump_nospec", "k1l_cannon_a", spec_coef=22.0, sr=0.62, sg=0.56, sb=0.40),
    ]

    meshes = []
    bodies = []
    secs = frs.parse_brf(str(car_brf), stop_on_unknown=True)
    for st, recs in secs:
        if st != "mesh":
            continue
        for r in recs:
            if r["name"] in ("cannon_12lb", "cannon_6lb"):
                new_nm = "k1l_" + r["name"]
                meshes.append(remap_mesh_raw(r["raw"], new_nm, "k1l_mat_cannon_a", scale=1.0))
                bodies.append(build_box_body_raw("bo_" + new_nm, -0.82, 0.82, -2.18, 1.65, 0.0, 1.25))

    # Clone heavy upper-rampart fortress gun (cannon_prop_01 + .1) from wsc_strongholds_geo.brf
    # Repackage with 100% Linux-safe standart_shader_nobump_nospec materials!
    save_dds_full_mips(Image.open(TEX_DIR / "krag_leadbelcher_DIFF.dds").convert("RGB"), TEX_DIR / "k1l_fortress_barrel.dds", comp="dxt1")
    save_dds_full_mips(Image.open(TEX_DIR / "krag_cannon_base_DIFF.dds").convert("RGB"), TEX_DIR / "k1l_fortress_base.dds", comp="dxt1")
    tex_recs.extend([make_tex_raw("k1l_fortress_barrel.dds"), make_tex_raw("k1l_fortress_base.dds")])
    mat_recs.extend([
        make_mat_raw("k1l_mat_fortress_barrel", 0, "standart_shader_nobump_nospec", "k1l_fortress_barrel", spec_coef=20.0, sr=0.45, sg=0.45, sb=0.48),
        make_mat_raw("k1l_mat_fortress_base", 0, "standart_shader_nobump_nospec", "k1l_fortress_base", spec_coef=8.0, sr=0.25, sg=0.22, sb=0.20),
    ])
    wsecs = frs.parse_brf(str(wsc_brf), stop_on_unknown=True)
    for st, recs in wsecs:
        if st != "mesh":
            continue
        for r in recs:
            nm = r["name"]
            if nm in ("cannon_prop_01", "cannon_prop_01.1"):
                new_nm = nm.replace("cannon_prop_01", "k1l_fortress_cannon", 1)
                new_mat = "k1l_mat_fortress_barrel" if nm == "cannon_prop_01" else "k1l_mat_fortress_base"
                meshes.append(remap_mesh_raw(r["raw"], new_nm, new_mat, scale=1.18))
    bodies.append(build_box_body_raw("bo_k1l_fortress_cannon", -0.68, 0.68, -1.50, 1.96, 0.0, 1.60))

    print(f"  Built Lasalle artillery: k1l_cannon_12lb, k1l_cannon_6lb, k1l_fortress_cannon (1.18x) + 3 bo_ bodies")
    return tex_recs, mat_recs, meshes, bodies


# ===========================================================================
# 3. Goya "Third of May 1808" Execution Wall (bullet-pocked retaining wall + stakes)
# ===========================================================================
def build_execution_wall():
    """
    8.6m wide x 4.1m tall scarred weathered limestone/plaster execution retaining wall:
      - Band 0 (top half, 1024x512): Main scarred plaster-over-ashlar execution wall face with
        dense chest-height (Z=1.1..1.85m) musket-ball impact craters, powder-burn halos,
        weathered vertical damp/soot/dark dried-rust streaks along base!
      - Band 1 (bottom-left, 512x256): Heavy rough granite plinth & cornice blocks
      - Band 2 (bottom-right, 512x256): Splintered charred oak execution stakes & iron rings
    """
    W, H = 1024, 1024
    rng = np.random.default_rng(18080503)
    arr = np.zeros((H, W, 3), dtype=np.float32)

    # --- Top Half (y=0..511): Bullet-pocked weathered lime-plaster & stone execution wall ---
    wH = 512
    yy, xx = np.mgrid[0:wH, 0:W].astype(np.float32)
    # Base cold weathered Madrid/Lasalle ochre-grey plaster & faint ashlar mortar joints
    mortar_h = ((yy % 64) < 3.0)
    mortar_v = (((xx + (np.floor(yy / 64) % 2) * 64) % 128) < 3.0)
    noise = rng.normal(0, 8.0, (wH, W)) + np.sin(xx * 0.025) * 10.0 + np.cos(yy * 0.03) * 8.0
    # Damp darkening toward bottom (y -> 511) and subtle top eaves shadow (y -> 0)
    damp = np.clip((yy - 320.0) / 192.0, 0.0, 1.0) * 34.0 + np.clip((50.0 - yy) / 50.0, 0.0, 1.0) * 26.0
    wr = np.clip(144.0 + noise - damp, 48, 198)
    wg = np.clip(140.0 + noise - damp, 46, 194)
    wb = np.clip(132.0 + noise - damp, 44, 184)
    wr[mortar_h | mortar_v] *= 0.82
    wg[mortar_h | mortar_v] *= 0.82
    wb[mortar_h | mortar_v] *= 0.82

    # 3 dense firing-squad bullet-impact clusters at chest/head height (y = 240..360 = Z=1.15..1.95m!)
    centers_x = [235, 512, 790]
    for cx0 in centers_x:
        # 26 jagged musket craters per execution bay
        for _ in range(28):
            bx = cx0 + float(rng.normal(0, 56.0))
            by = 295.0 + float(rng.normal(0, 38.0))
            rad = float(rng.uniform(4.5, 11.5))
            d2 = (xx - bx) ** 2 + (yy - by) ** 2
            # Outer chipped light plaster rim
            rim = np.exp(-((np.sqrt(d2) - rad * 1.15) / (rad * 0.45)) ** 2)
            # Inner deep dark cavity & gunpowder scorch
            hole = np.exp(-d2 / (2.0 * (rad * 0.55) ** 2))
            scorch = np.exp(-d2 / (2.0 * (rad * 2.1) ** 2)) * 0.28
            wr = wr * (1.0 - scorch) + rim * 24.0 - hole * 115.0
            wg = wg * (1.0 - scorch) + rim * 22.0 - hole * 112.0
            wb = wb * (1.0 - scorch) + rim * 18.0 - hole * 106.0
        # Muted grim dark dried-rust / soot seepage stains streaking down from craters to base (never garish red!)
        for _ in range(9):
            sx = cx0 + float(rng.normal(0, 44.0))
            sy0 = 310.0 + float(rng.uniform(-25, 35))
            sw = float(rng.uniform(3.0, 9.0))
            streak = (yy > sy0) * np.exp(-((xx - sx) / sw) ** 2) * np.exp(-(yy - sy0) / 115.0) * 0.52
            wr = wr * (1.0 - streak * 0.55) + 46.0 * streak * 0.55
            wg = wg * (1.0 - streak * 0.80) + 22.0 * streak * 0.80
            wb = wb * (1.0 - streak * 0.84) + 18.0 * streak * 0.84

    arr[0:512, :, 0] = np.clip(wr, 18, 224)
    arr[0:512, :, 1] = np.clip(wg, 16, 218)
    arr[0:512, :, 2] = np.clip(wb, 16, 208)

    # --- Bottom-Left (y=512..1023, x=0..511): Dark weathered Herrerian granite plinth & coping ---
    bH, bW = 512, 512
    by2, bx2 = np.mgrid[0:bH, 0:bW].astype(np.float32)
    gm = ((by2 % 64) < 3.5) | (((bx2 + (np.floor(by2 / 64) % 2) * 64) % 128) < 3.5)
    gn = rng.normal(0, 9.0, (bH, bW)) + np.sin(bx2 * 0.06) * 8.0
    gr = np.clip(92 + gn, 38, 138); gg = np.clip(94 + gn, 40, 140); gb = np.clip(96 + gn, 42, 144)
    gr[gm] *= 0.55; gg[gm] *= 0.55; gb[gm] *= 0.55
    arr[512:1024, 0:512] = np.stack([gr, gg, gb], axis=-1)

    # --- Bottom-Right (y=512..1023, x=512..1023): Splintered dark oak firing-squad stakes & wrought iron ---
    wn = np.sin(bx2 * 0.35 + np.sin(by2 * 0.04) * 2.5) * 14.0 + rng.normal(0, 6.0, (bH, bW))
    # Bullet notches across mid-height of oak stake!
    notch = np.exp(-((by2 - 256.0) / 55.0) ** 2) * (rng.random((bH, bW)) < 0.08).astype(np.float32) * 35.0
    arr[512:1024, 512:1024, 0] = np.clip(74 + wn + notch * 0.6, 22, 128)
    arr[512:1024, 512:1024, 1] = np.clip(56 + wn * 0.8 + notch * 0.4, 18, 98)
    arr[512:1024, 512:1024, 2] = np.clip(42 + wn * 0.6 + notch * 0.2, 14, 76)

    save_dds_full_mips(Image.fromarray(arr.astype(np.uint8), "RGB"), TEX_DIR / "k1l_execution_wall.dds", comp="dxt1")

    m = ArchMesh(tile_m=1.0)
    # Local coords: X in [-4.3, +4.3] (width 8.6m), Y in [-0.6, +0.6] (front face at +Y = +0.55m!), Z in [0, 4.15m]
    # 1. Heavy granite base plinth (Z=0.0..0.42, Y=-0.60..+0.62) -> Bottom-Left UV (u=0.02..0.48, v=0.52..0.98)
    def add_uv_box(x0, x1, y0, y1, z0, z1, u0, u1, v0, v1, col=0xFFFFFFFF):
        uvq = ((u0, v1), (u1, v1), (u1, v0), (u0, v0))
        # Front (+Y)
        m.add_quad_uv((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), *uvq, col=col)
        # Back (-Y)
        m.add_quad_uv((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), *uvq, col=col)
        # Left (-X)
        m.add_quad_uv((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), *uvq, col=col)
        # Right (+X)
        m.add_quad_uv((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), *uvq, col=col)
        # Top (+Z)
        m.add_quad_uv((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), *uvq, col=col)

    add_uv_box(-4.40, 4.40, -0.60, 0.62, -0.15, 0.42, 0.02, 0.48, 0.52, 0.98)
    # 2. Main scarred bullet-pocked wall panel (Z=0.42..3.78, Y=-0.55..+0.55) -> Top Half UV (u=0.01..0.99, v=0.01..0.49)
    # Front (+Y) mapped 1:1 across the 3 firing-squad crater bays!
    m.add_quad_uv(
        (4.25, 0.55, 0.42), (-4.25, 0.55, 0.42), (-4.25, 0.55, 3.78), (4.25, 0.55, 3.78),
        (0.99, 0.49), (0.01, 0.49), (0.01, 0.01), (0.99, 0.01),
    )
    # Back & ends of wall panel (granite)
    add_uv_box(-4.25, 4.25, -0.55, 0.54, 0.42, 3.78, 0.02, 0.48, 0.52, 0.98)
    # 3. Flanking heavy Herrerian granite pilasters at X=-4.30 and X=+4.30 + projecting stone cornice coping!
    add_uv_box(-4.48, -3.98, -0.62, 0.68, 0.40, 4.05, 0.02, 0.48, 0.52, 0.98)
    add_uv_box( 3.98,  4.48, -0.62, 0.68, 0.40, 4.05, 0.02, 0.48, 0.52, 0.98)
    add_uv_box(-4.58,  4.58, -0.68, 0.74, 3.78, 4.16, 0.02, 0.48, 0.52, 0.98)
    # 4. 3 splintered oak execution stakes planted just in front of the 3 bullet-riddled bays!
    for sx in (-2.25, 0.0, 2.25):
        add_uv_box(sx - 0.085, sx + 0.085, 0.64, 0.81, -0.05, 1.98, 0.52, 0.98, 0.52, 0.98)
        # Small dark stone rubble chunks at base of wall
        add_uv_box(sx - 0.55, sx - 0.32, 0.62, 0.85, 0.0, 0.14, 0.05, 0.25, 0.55, 0.75)

    body = build_box_body_raw("bo_k1l_execution_wall", -4.55, 4.55, -0.65, 0.82, -0.1, 4.16)
    tex_recs = [make_tex_raw("k1l_execution_wall.dds")]
    mat_recs = [make_mat_raw("k1l_mat_execution_wall", 0, "standart_shader_nobump_nospec", "k1l_execution_wall", spec_coef=6.0, sr=0.22, sg=0.22, sb=0.22)]
    print(f"  Built k1l_execution_wall ({len(m.tris)} tris: 8.6m Goya bullet-pocked execution wall + 3 oak stakes)")
    return tex_recs, mat_recs, [m.to_raw("k1l_execution_wall", "k1l_mat_execution_wall")], [body]


# ===========================================================================
# 4. Goya Ground Box Lantern (地上铁皮方灯 — square Napoleonic sheet-iron floor lantern)
# ===========================================================================
def build_goya_lantern():
    """
    Signature square sheet-iron Napoleonic box lantern resting directly on the paving stones
    (0.46m x 0.46m x 0.72m): dark riveted iron frame + vented pyramidal tin hood + warm glowing
    amber-gold candle-lit glass panes (baked luminous gradient so unmistakable day & night!).
    """
    W, H = 512, 512
    bh = H // 2
    rng = np.random.default_rng(18080502)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Top Half (v=0.0..0.5): Dark soot-blackened sheet-iron & tinplate frame
    n0 = rng.normal(0, 5.0, (bh, W)) + np.sin(xx * 0.05) * 6.0
    arr[0:bh] = np.stack([np.clip(40 + n0, 18, 72), np.clip(41 + n0, 18, 74), np.clip(44 + n0, 20, 78)], axis=-1).astype(np.uint8)

    # Bottom Half (v=0.5..1.0): Luminous warm amber-gold candle flame behind frosted lantern glass!
    u_n = (xx / float(W)) * 2.0 - 1.0  # -1..+1
    v_n = (yy / float(bh)) * 2.0 - 1.0
    rad = np.sqrt(u_n ** 2 + (v_n * 0.9) ** 2)
    glow = np.exp(-(rad ** 2) * 1.35)
    # Warm bright incandescent core fading to deep amber-orange at iron mullion edges
    r1 = np.clip(175 + glow * 80, 110, 255)
    g1 = np.clip(112 + glow * 135, 62, 248)
    b1 = np.clip(36 + glow * 145, 16, 196)
    arr[bh:H] = np.stack([r1, g1, b1], axis=-1).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "k1l_goya_lantern.dds", comp="dxt1")

    m = ArchMesh(tile_m=1.0)
    def box_half(x0, x1, y0, y1, z0, z1, is_glass=False):
        v0, v1 = (0.54, 0.96) if is_glass else (0.04, 0.46)
        uvq = ((0.06, v1), (0.94, v1), (0.94, v0), (0.06, v0))
        col = 0xFFFFFFFF
        m.add_quad_uv((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), *uvq, col=col)
        m.add_quad_uv((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), *uvq, col=col)
        m.add_quad_uv((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), *uvq, col=col)
        m.add_quad_uv((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), *uvq, col=col)
        m.add_quad_uv((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), *uvq, col=col)

    # Heavy square iron base plinth (Z=0.0..0.09)
    box_half(-0.24, 0.24, -0.24, 0.24, 0.00, 0.09, is_glass=False)
    # Glowing square amber glass core (Z=0.09..0.50)
    box_half(-0.19, 0.19, -0.19, 0.19, 0.09, 0.50, is_glass=True)
    # 4 corner iron frame stanchions + middle cross-bars
    for sx in (-0.21, 0.21):
        for sy in (-0.21, 0.21):
            box_half(sx - 0.028, sx + 0.028, sy - 0.028, sy + 0.028, 0.08, 0.52, is_glass=False)
    # Upper eaves rim (Z=0.50..0.55)
    box_half(-0.25, 0.25, -0.25, 0.25, 0.50, 0.55, is_glass=False)
    # Stepped pyramidal sheet-iron hood + chimney vent cap (Z=0.55..0.72)
    box_half(-0.19, 0.19, -0.19, 0.19, 0.55, 0.62, is_glass=False)
    box_half(-0.11, 0.11, -0.11, 0.11, 0.62, 0.69, is_glass=False)
    box_half(-0.04, 0.04, -0.04, 0.04, 0.69, 0.75, is_glass=False)

    body = build_box_body_raw("bo_k1l_goya_lantern", -0.25, 0.25, -0.25, 0.25, 0.0, 0.75)
    tex_recs = [make_tex_raw("k1l_goya_lantern.dds")]
    # Unlit/bright-friendly diffuse shader (standart_shader_nobump_nospec w/ warm high specular/diffuse)
    mat_recs = [make_mat_raw("k1l_mat_goya_lantern", 0, "standart_shader_nobump_nospec", "k1l_goya_lantern", spec_coef=16.0, sr=1.0, sg=0.85, sb=0.45)]
    print(f"  Built k1l_goya_lantern ({len(m.tris)} tris: Goya square sheet-iron Napoleonic box lantern)")
    return tex_recs, mat_recs, [m.to_raw("k1l_goya_lantern", "k1l_mat_goya_lantern")], [body]


# ===========================================================================
# 5. SRML French Tethered Hydrogen Observation Balloon (Compagnie d'Aérostiers)
# ===========================================================================
def build_french_balloon():
    """
    Port SRML's netted aerostat (jing_kong_re_qi_qiu from srml_strongholds_geo.brf, 1,712 tris,
    0 hand-modeled geometry) into an authentic 1808 French Military Hydrogen Observation Balloon:
      - Erase the fantasy white spider decal on the netted canvas panel (x=1470..2048, y=740..1610)
        while preserving 100% of the warm brown hemp/wood netting struts.
      - Neutralize the tiny neon-purple collar detail (x=310..395, y=620..710) into weathered brass.
      - Registered as static prop without hot-air fire/steam emitters (hydrogen aerostat).
    """
    im_src = Image.open(TEX_DIR / "jing_kong_re_qi_qiu.dds").convert("RGB")
    arr = np.asarray(im_src, dtype=np.float32).copy()
    rng = np.random.default_rng(17940626)  # Battle of Fleurus (first French military hydrogen balloon!)

    # 1. Erase white fantasy spider emblem in netted dark-canvas panel (x=1470..2048, y=740..1610)
    sub = arr[740:1610, 1470:2048]
    lum = 0.299 * sub[..., 0] + 0.587 * sub[..., 1] + 0.114 * sub[..., 2]
    warm = sub[..., 0] - sub[..., 2]
    # Catch both bright core (lum > 82 even if DXT1-tinted) and faint DXT1 dithered grey edges (lum > 51.5 & low warmth)
    base_spider = (lum > 82.0) | ((lum > 51.5) & (warm < 15.5))
    dilated = base_spider.copy()
    h_s, w_s = base_spider.shape
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dy == 0 and dx == 0:
                continue
            y0_s = max(0, dy); y1_s = min(h_s, h_s + dy)
            x0_s = max(0, dx); x1_s = min(w_s, w_s + dx)
            dilated[y0_s:y1_s, x0_s:x1_s] |= base_spider[y0_s - dy : y1_s - dy, x0_s - dx : x1_s - dx]
    # Protect genuine warm brown hemp/wooden netting bars (warm >= 13.5 and moderate wood luminance < 84)
    is_wood_strut = (warm >= 13.5) & (lum < 84.0)
    mask = dilated & (~is_wood_strut)
    grain = rng.normal(0.0, 3.2, (h_s, w_s, 1)).astype(np.float32)
    canvas_fill = np.clip(np.array([[[45.5, 45.2, 43.4]]], dtype=np.float32) + grain, 32.0, 56.0)
    sub[mask] = canvas_fill[mask]
    arr[740:1610, 1470:2048] = sub

    # 2. Neutralize tiny neon-purple band on burner/valve cylinder (x=310..395, y=620..710) -> tarnished brass
    cyl = arr[620:710, 310:395]
    pmask = (cyl[..., 2] > cyl[..., 1] + 28.0) & (cyl[..., 0] > cyl[..., 1] + 20.0)
    clum = 0.299 * cyl[..., 0] + 0.587 * cyl[..., 1] + 0.114 * cyl[..., 2]
    brass = np.stack([clum * 0.92, clum * 0.84, clum * 0.68], axis=-1)
    cyl[pmask] = brass[pmask]
    arr[620:710, 310:395] = cyl

    save_dds_full_mips(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB"), TEX_DIR / "k1l_french_balloon.dds", comp="dxt1")
    tex_recs = [make_tex_raw("k1l_french_balloon.dds")]
    mat_recs = [make_mat_raw("k1l_mat_french_balloon", 0, "standart_shader_nobump_nospec", "k1l_french_balloon", spec_coef=8.0, sr=0.25, sg=0.25, sb=0.26)]

    srml_brf = RES_DIR / "srml_strongholds_geo.brf"
    secs = frs.parse_brf(str(srml_brf), stop_on_unknown=True)
    meshes = []
    for st, recs in secs:
        if st != "mesh":
            continue
        for r in recs:
            if r["name"] == "jing_kong_re_qi_qiu":
                meshes.append(remap_mesh_raw(r["raw"], "k1l_french_balloon", "k1l_mat_french_balloon", scale=1.0))
                break

    if not meshes:
        raise RuntimeError("jing_kong_re_qi_qiu not found in srml_strongholds_geo.brf!")
    print("  Built k1l_french_balloon (ported SRML jing_kong_re_qi_qiu, spider decal erased, 0 fire emitters)")
    return tex_recs, mat_recs, meshes, []


def main():
    print("=== Building K1 City 1: Fort Lasalle (town_4) Landmarks & Military Assets ===")
    all_tex, all_mat, all_mesh, all_body = [], [], [], []
    for builder in (build_french_barracks, build_lasalle_artillery, build_execution_wall, build_goya_lantern, build_french_balloon):
        t, ma, me, bo = builder()
        all_tex.extend(t); all_mat.extend(ma); all_mesh.extend(me); all_body.extend(bo)

    write_full_brf(RES_DIR / "k1_lasalle_mat.brf", [("texture", all_tex), ("material", all_mat)])
    write_full_brf(RES_DIR / "k1_lasalle_geo.brf", [("mesh", all_mesh), ("body", all_body)])
    print(f"Wrote k1_lasalle_mat.brf ({len(all_tex)} tex, {len(all_mat)} mat) & k1_lasalle_geo.brf ({len(all_mesh)} meshes, {len(all_body)} bodies)")


if __name__ == "__main__":
    main()
