from pathlib import Path
#!/usr/bin/env python3
"""
Build & pack K1 City 3: Bamberg (town_16 / 班贝格) dedicated landmarks:
  1. k1b_four_tower_cathedral (ewropa_gothic_cathedral + Twin East Choir Towers -> Bamberg 4-Tower skyline,
                               cold Franconian limestone + dark slate roof, trimmed apse clutter)
  2. k1b_bridge_town_hall     (Altes Rathaus: 3 open stone river arches + steep black-slate roof + octagonal
                               cupola lantern + cantilevered half-timbered wing, austere grey plaster, NO murals)
  3. k1b_little_venice_house  (Non-Calradia grey-plaster half-timbered fisherman's house w/ cantilevered
                               riverside balcony & timber boat shed at water level; NO small_timber_frame_house_a)
  4. k1b_drudenhaus           (Windowless grim grey-stone Witch Prison w/ carved Latin lintel
                               "DISCITE JUSTITIAM MONITI")
  5. k1b_lady_justice         (Exclusive statue_female_marble + blindfold + raised right arm w/ Sword of Justice
                               + left arm w/ balanced Bronze Scales on human-height 1.65m granite plinth)
  6. k1b_gutenberg_press      (Bespoke 15th/16th-c. vertical twin-post oak Gutenberg printing press w/ central
                               wooden screw, pull-bar, sliding coffin/tympan & printed broadsheets)
  7. k1b_interrogation_table  (Drudenhaus prison clerk table w/ stacked witch-trial dossiers & tall wax candles)

Outputs:
  - Textures/k1b_*.dds (100% full-mipmap DXT1 DDS)
  - Resource/k1_bamberg_mat.brf
  - Resource/k1_bamberg_geo.brf
"""
import math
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
from build_k1_lasalle_assets import build_box_body_raw, desaturate_herrerian
from build_k1_itras_assets import make_granite_dds, transform_mesh_raw
from build_toledo_landmarks import ArchMesh, ManifoldBodyBuilder, pack_tag, save_dds_full_mips, write_full_brf
from k4_upgrade_assets import make_mat_raw, make_tex_raw


# ===========================================================================
# 1. 4-Tower Bamberg Cathedral (ewropa_gothic_cathedral + Twin East Choir Towers)
# ===========================================================================
def build_four_tower_cathedral():
    car_res = MODS_DIR / "Carpathian Solid & Shade" / "Resource"
    car_tex = MODS_DIR / "Carpathian Solid & Shade" / "Textures"

    tex_recs, mat_recs, meshes = [], [], []

    def emit(short: str, im: Image.Image):
        tname = f"k1b_cath_{short}.dds"
        mname = f"k1b_mat_cath_{short}"
        save_dds_full_mips(im, TEX_DIR / tname, comp="dxt1")
        tex_recs.append(make_tex_raw(tname))
        mat_recs.append(make_mat_raw(mname, 0, "standart_shader_nobump_nospec", f"k1b_cath_{short}", spec_coef=8.0, sr=0.26, sg=0.26, sb=0.28))
        return mname

    # Recolor Carpathian gothic cathedral into grim Herrerian/Franconian limestone & deep dark slate roof!
    emit("stone2", desaturate_herrerian(Image.open(car_tex / "stone_wall_2.dds"), lum_scale=0.86, keep_sat=0.10))
    emit("stone5", desaturate_herrerian(Image.open(car_tex / "stone_wall_5.dds"), lum_scale=0.80, keep_sat=0.10))
    emit("fronton", desaturate_herrerian(Image.open(car_tex / "details_fronton_b.dds"), lum_scale=0.86, keep_sat=0.12))
    emit("roof", desaturate_herrerian(Image.open(car_tex / "copper_roof.dds"), target_tint=(0.92, 0.96, 1.00), lum_scale=0.38, lum_bias=4.0, keep_sat=0.05))
    emit("win", desaturate_herrerian(Image.open(car_tex / "details_windows.dds"), lum_scale=0.72, keep_sat=0.22))
    emit("wood", desaturate_herrerian(Image.open(car_tex / "planks_2.dds"), lum_scale=0.68, keep_sat=0.24))
    emit("gate", desaturate_herrerian(Image.open(car_tex / "met_gold_gate.dds"), lum_scale=0.48, keep_sat=0.15))

    mat_map = {
        "stone_wall_2": "k1b_mat_cath_stone2",
        "stone_wall_5": "k1b_mat_cath_stone5",
        "details_fronton_b": "k1b_mat_cath_fronton",
        "copper_roof": "k1b_mat_cath_roof",
        "details_windows": "k1b_mat_cath_win",
        "planks_2": "k1b_mat_cath_wood",
        "met_gold_gate": "k1b_mat_cath_gate",
    }

    secs = frs.parse_brf(str(car_res / "Innistrad_architecture.brf"), stop_on_unknown=True)
    sub_idx = 0
    for st, recs in secs:
        if st != "mesh":
            continue
        for r in recs:
            nm = r["name"]
            if (nm == "ewropa_gothic_cathedral" or nm.startswith("ewropa_gothic_cathedral.")) and ".lod" not in nm.lower():
                raw = r["raw"]
                o = 4 + struct.unpack_from("<I", raw, 0)[0] + 4
                ml = struct.unpack_from("<I", raw, o)[0]
                old_mat = raw[o + 4 : o + 4 + ml].decode("latin1")
                new_mat = mat_map.get(old_mat, "k1b_mat_cath_stone2")
                # Trim overcrowded apse pinnacle spikes (in .7 fronton: vertices at Y < -44.5 & Z > 24.0 -> clamp Z to 24.0 cleanly!)
                if nm == "ewropa_gothic_cathedral.7":
                    o0 = 0
                    nl = struct.unpack_from("<I", raw, o0)[0]; o0 += 4 + nl
                    fb = raw[o0 : o0 + 4]; o0 += 4
                    o0 += 4 + struct.unpack_from("<I", raw, o0)[0]
                    npos = struct.unpack_from("<I", raw, o0)[0]; o0 += 4
                    pbuf = bytearray(npos * 12)
                    for i in range(npos):
                        x, y, z = struct.unpack_from("<3f", raw, o0 + i * 12)
                        if y < -44.2 and z > 23.5 and abs(x) < 6.0:
                            z = 23.5
                        struct.pack_into("<3f", pbuf, i * 12, x, y, z)
                    sub_nm = "k1b_four_tower_cathedral" if sub_idx == 0 else f"k1b_four_tower_cathedral.{sub_idx}"
                    meshes.append(pack_tag(sub_nm) + fb + pack_tag(new_mat) + struct.pack("<I", npos) + bytes(pbuf) + raw[o0 + npos * 12 :])
                else:
                    sub_nm = "k1b_four_tower_cathedral" if sub_idx == 0 else f"k1b_four_tower_cathedral.{sub_idx}"
                    meshes.append(transform_mesh_raw(raw, sub_nm, new_mat, scale=1.0))
                sub_idx += 1

    # Add Twin East Choir Towers at X = +-8.8, Y = -41.5 matching the West Twin Towers (Z = 44.0m!) -> 4-Tower Skyline!
    mt_stone = ArchMesh(tile_m=4.0)
    mt_roof = ArchMesh(tile_m=3.0)
    for tx in (-8.8, 8.8):
        ty = -41.5
        # Lower massive square sandstone tower shaft (Z=-4..24)
        mt_stone.add_box(tx - 3.6, tx + 3.6, ty - 3.6, ty + 3.6, -4.0, 24.0)
        # Corner stepped buttresses
        for sx in (-1, 1):
            for sy in (-1, 1):
                mt_stone.add_box(tx + sx * 3.1 - 0.65, tx + sx * 3.1 + 0.65, ty + sy * 3.1 - 0.65, ty + sy * 3.1 + 0.65, -4.0, 21.0)
        # Upper belfry stage (slightly narrower, Z=24..34.5) w/ cornice belt
        mt_stone.add_box(tx - 3.9, tx + 3.9, ty - 3.9, ty + 3.9, 23.6, 24.6)
        mt_stone.add_box(tx - 3.1, tx + 3.1, ty - 3.1, ty + 3.1, 24.6, 34.4)
        mt_stone.add_box(tx - 3.4, tx + 3.4, ty - 3.4, ty + 3.4, 34.0, 35.0)
        # Steep octagonal dark-slate Bamberg Gothic spire rising cleanly to Z=44.6m!
        mt_roof.add_cylinder(tx, ty, 35.0, 44.6, 3.25, 0.14, segs=8)

    meshes.append(mt_stone.to_raw(f"k1b_four_tower_cathedral.{sub_idx}", "k1b_mat_cath_stone2"))
    meshes.append(mt_roof.to_raw(f"k1b_four_tower_cathedral.{sub_idx + 1}", "k1b_mat_cath_roof"))

    body = build_box_body_raw("bo_k1b_four_tower_cathedral", -13.5, 13.5, -48.5, 1.5, -2.0, 44.5)
    print(f"  Built k1b_four_tower_cathedral ({len(meshes)} submeshes: ewropa_gothic_cathedral + Twin East Choir Towers -> 4-Tower skyline)")
    return tex_recs, mat_recs, meshes, [body]


# ===========================================================================
# 2. Shared Bamberg Civic/Riverfront Atlas + Bridge Town Hall, Little Venice,
#    Drudenhaus Witch Prison, Gutenberg Press & Interrogation Table
# ===========================================================================
def build_bamberg_civic_landmarks():
    # --- A. 1024x1024 4-band Architectural Atlas (k1b_civic_arch.dds) ---
    W, H = 1024, 1024
    bh = H // 4
    rng = np.random.default_rng(1462)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Cold weathered Franconian grey stone ashlar (bridge piers, Drudenhaus walls, river quays)
    mh = (yy % 48) < 3.0
    mv = ((xx + (np.floor(yy / 48) % 2) * 48) % 96) < 3.0
    n0 = rng.normal(0, 7.5, (bh, W)) + np.sin(xx * 0.05) * 6.0
    r0 = np.clip(116 + n0, 44, 168); g0 = np.clip(118 + n0, 46, 170); b0 = np.clip(120 + n0, 48, 174)
    r0[mh | mv] *= 0.56; g0[mh | mv] *= 0.56; b0[mh | mv] *= 0.56
    arr[0:bh] = np.stack([r0, g0, b0], axis=-1).astype(np.uint8)

    # Band 1: Franconian Grey-Plaster & Dark-Oak Half-Timbering (Fachwerk — ZERO bright paint/murals!)
    n1 = rng.normal(0, 5.5, (bh, W))
    pr = np.clip(162 + n1, 118, 198); pg = np.clip(160 + n1, 116, 196); pb = np.clip(154 + n1, 112, 190)
    # Dark oak horizontal sill/header beams + vertical studs + diagonal X-braces!
    beam_h = (yy < 18) | (yy > bh - 18) | ((yy > bh * 0.48) & (yy < bh * 0.56))
    beam_v = ((xx % 128) < 16)
    cell_x = (xx % 128) / 128.0
    cell_y = (yy / float(bh))
    diag1 = (np.abs(cell_x - cell_y) < 0.065) & (yy > 18) & (yy < bh * 0.50)
    diag2 = (np.abs((1.0 - cell_x) - cell_y) < 0.065) & (yy > 18) & (yy < bh * 0.50)
    is_wood = beam_h | beam_v | diag1 | diag2
    # Small dark leaded mullion windows tucked cleanly in upper plaster bays!
    is_win = (cell_x > 0.32) & (cell_x < 0.72) & (yy > bh * 0.62) & (yy < bh * 0.88) & (~is_wood)
    win_grid = is_win & (((xx % 16) < 2.2) | ((yy % 16) < 2.2))
    r1 = np.where(is_wood, np.clip(58 + n1, 28, 86), np.where(is_win, np.where(win_grid, 32, 68), pr))
    g1 = np.where(is_wood, np.clip(45 + n1, 20, 68), np.where(is_win, np.where(win_grid, 34, 76), pg))
    b1 = np.where(is_wood, np.clip(35 + n1, 16, 54), np.where(is_win, np.where(win_grid, 38, 84), pb))
    arr[bh : 2 * bh] = np.stack([r1, g1, b1], axis=-1).astype(np.uint8)

    # Band 2: Steep Dark Black-Slate Roof Tiles (Herrerian/Bamberg charcoal slate)
    sh_h = (yy % 28) < 2.5
    sh_v = ((xx + (np.floor(yy / 28) % 2) * 20) % 40) < 2.0
    n2 = rng.normal(0, 5.5, (bh, W)) + np.sin(yy * 0.22) * 5.0
    r2 = np.clip(50 + n2, 22, 82); g2 = np.clip(52 + n2, 24, 86); b2 = np.clip(57 + n2, 26, 94)
    r2[sh_h | sh_v] *= 0.58; g2[sh_h | sh_v] *= 0.58; b2[sh_h | sh_v] *= 0.58
    arr[2 * bh : 3 * bh] = np.stack([r2, g2, b2], axis=-1).astype(np.uint8)

    # Band 3: Wet Dark Seasoned Timber & Iron-Studded Oak Doors (boat sheds, cantilevered balconies, press beams)
    grain = np.sin(xx * 0.16 + np.sin(yy * 0.05) * 2.0) * 12.0 + rng.normal(0, 5.0, (bh, W))
    plank = (yy % 32) < 2.5
    r3 = np.clip(74 + grain, 28, 114); g3 = np.clip(54 + grain * 0.8, 20, 86); b3 = np.clip(38 + grain * 0.6, 14, 62)
    r3[plank] *= 0.48; g3[plank] *= 0.48; b3[plank] *= 0.48
    arr[3 * bh : 4 * bh] = np.stack([r3, g3, b3], axis=-1).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "k1b_civic_arch.dds", comp="dxt1")
    tex_recs = [make_tex_raw("k1b_civic_arch.dds")]
    mat_recs = [make_mat_raw("k1b_mat_civic_arch", 0, "standart_shader_nobump_nospec", "k1b_civic_arch", spec_coef=8.0, sr=0.26, sg=0.26, sb=0.28)]

    # --- B. Carved Latin Drudenhaus Lintel Plaque ("DISCITE JUSTITIAM MONITI") ---
    pl_im = Image.new("RGB", (512, 128), (94, 96, 98))
    parr = np.asarray(pl_im, dtype=np.float32) + rng.normal(0, 6.5, (128, 512, 3))
    pl_im = Image.fromarray(np.clip(parr, 32, 160).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(pl_im)
    dr.rectangle([6, 6, 505, 121], outline=(42, 44, 46), width=4)
    dr.rectangle([14, 14, 497, 113], outline=(128, 130, 128), width=2)
    try:
        f_lat = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 28)
    except Exception:
        f_lat = ImageFont.load_default()
    txt = "DISCITE JUSTITIAM MONITI"
    bb = dr.textbbox((0, 0), txt, font=f_lat)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((512 - tw) // 2 + 2, (128 - th) // 2 - 4 + 2), txt, fill=(24, 26, 28), font=f_lat)
    dr.text(((512 - tw) // 2, (128 - th) // 2 - 4), txt, fill=(208, 206, 198), font=f_lat)
    save_dds_full_mips(pl_im, TEX_DIR / "k1b_drudenhaus_lintel.dds", comp="dxt1")
    tex_recs.append(make_tex_raw("k1b_drudenhaus_lintel.dds"))
    mat_recs.append(make_mat_raw("k1b_mat_drudenhaus_lintel", 0, "standart_shader_nobump_nospec", "k1b_drudenhaus_lintel", spec_coef=6.0, sr=0.24, sg=0.24, sb=0.24))

    meshes, bodies = [], []

    # -----------------------------------------------------------------------
    # 2A. Old Bridge Town Hall (Altes Rathaus: 3 open river arches + steep black-slate roof
    #     + octagonal cupola spire + cantilevered half-timbered Rottmeisterhäuschen wing, NO murals!)
    # -----------------------------------------------------------------------
    mbh = ArchMesh(tile_m=1.0)
    # 4 heavy cutwater granite river piers rising from riverbed (Z=-3.5..+3.8m) creating 3 OPEN river arches!
    pier_xs = [-12.0, -4.0, 4.0, 12.0]
    for px in pier_xs:
        mbh.add_box(px - 1.35, px + 1.35, -4.4, 4.4, -3.5, 4.0, band=0)
        # Triangular river cutwaters facing upstream (+Y) and downstream (-Y)
        mbh.add_frustum(px,  4.4, -3.5, 3.6, 1.3, 1.4, 0.2, 0.2, band=0)
        mbh.add_frustum(px, -4.4, -3.5, 3.6, 1.3, 1.4, 0.2, 0.2, band=0)
    # 3 stone arch deck spans (leaving 3 bold open arched openings below Z=3.8m for the Regnitz River!)
    for ax0, ax1 in [(-10.65, -5.35), (-2.65, 2.65), (5.35, 10.65)]:
        mbh.add_box(ax0, ax1, -4.3, 4.3, 3.3, 4.3, band=0)  # Bridge roadway deck
        # Haunched arch spandrel blocks at ends of each span
        mbh.add_box(ax0, ax0 + 1.1, -4.3, 4.3, 2.1, 3.3, band=0)
        mbh.add_box(ax1 - 1.1, ax1, -4.3, 4.3, 2.1, 3.3, band=0)
    # Stone bridge parapets flanking left & right bridge spans
    for ax0, ax1 in [(-13.3, -6.4), (6.4, 13.3)]:
        mbh.add_box(ax0, ax1,  3.8, 4.35, 4.3, 5.4, band=0)
        mbh.add_box(ax0, ax1, -4.35, -3.8, 4.3, 5.4, band=0)
    # Central Austere Grey-Stone Civic Town Hall straddling the middle river piers (X=-6.6..+6.6, Z=4.3..11.2m)
    mbh.add_box(-6.6, 6.6, -4.1, 4.1, 4.3, 11.2, band=0)
    # Steep black-slate double-hipped Baroque roof (Z=11.2..16.2m)
    mbh.add_frustum(0.0, 0.0, 11.2, 16.0, 7.1, 4.6, 3.8, 0.5, band=2)
    # Central Octagonal Bell Cupola Lantern & Steep Slate Spire (Z=15.4..21.8m!)
    mbh.add_cylinder(0.0, 0.0, 15.4, 17.8, 1.45, 1.45, segs=8, band=0)
    mbh.add_cylinder(0.0, 0.0, 17.8, 19.2, 1.60, 1.30, segs=8, band=2)
    mbh.add_cylinder(0.0, 0.0, 19.2, 22.0, 1.25, 0.12, segs=8, band=2)
    # Signature Cantilevered Half-Timbered Wing ("Rottmeisterhäuschen") jutting over the West River Pier!
    # Angled dark-oak cantilever support struts underneath (Z=3.4..5.2)
    mbh.add_box(-9.8, -6.5, -3.0, -2.5, 3.4, 5.2, band=3)
    mbh.add_box(-9.8, -6.5,  2.5,  3.0, 3.4, 5.2, band=3)
    # Overhanging half-timbered upper chamber (Band 1 grey-plaster Fachwerk, X=-10.2..-6.4, Z=5.0..9.8m)
    mbh.add_box(-10.2, -6.4, -3.4, 3.4, 5.0, 9.8, band=1)
    mbh.add_frustum(-8.3, 0.0, 9.8, 13.4, 2.2, 3.8, 0.25, 1.6, band=2)

    meshes.append(mbh.to_raw("k1b_bridge_town_hall", "k1b_mat_civic_arch"))
    bodies.append(build_box_body_raw("bo_k1b_bridge_town_hall", -13.2, 13.2, -4.4, 4.4, -3.0, 16.0))

    # -----------------------------------------------------------------------
    # 2B. Little Venice Fisherman's Half-Timbered House (k1b_little_venice_house)
    #     Non-Calradia grey-plaster Fachwerk + cantilevered riverside balcony + wet timber boat shed!
    # -----------------------------------------------------------------------
    mlv = ArchMesh(tile_m=1.0)
    # Wet stone river basement & pier foundation (Z=-2.5..+2.2m)
    mlv.add_box(-3.6, 3.6, -3.8, 1.8, -2.5, 2.2, band=0)
    # Open-sided dark timber Boat Shed (木船棚) jutting out over the river water (+Y = +1.8..+4.4m, Z=-2.0..+2.3m)!
    for bx in (-3.2, 3.2):
        mlv.add_box(bx - 0.18, bx + 0.18, 3.9, 4.25, -2.2, 2.3, band=3)  # Wet river pilings
        mlv.add_box(bx - 0.16, bx + 0.16, 1.8, 4.25, 2.0, 2.35, band=3)  # Side roof beams
    # Sloped dark-slate boat-shed roof & wooden mooring deck
    mlv.add_box(-3.4, 3.4, 1.8, 4.4, 0.35, 0.55, band=3)
    mlv.add_frustum(0.0, 3.1, 2.25, 3.15, 3.55, 1.35, 3.55, 0.2, band=2)
    # Two-story Grey-Plaster & Dark-Oak Half-Timbered House rising above stone base (Z=2.2..8.0m)
    mlv.add_box(-3.8, 3.8, -4.0, 2.2, 2.2, 5.1, band=1)
    # Slightly cantilevered upper jetty story (traditional German Fachwerk overhang!)
    mlv.add_box(-4.05, 4.05, -4.2, 2.6, 5.1, 8.1, band=1)
    # Cantilevered overhanging wooden riverside balcony overlooking the water (+Y = +2.6..+3.95, Z=5.0..6.2m!)
    mlv.add_box(-3.4, 3.4, 2.55, 3.95, 4.95, 5.20, band=3)  # Balcony deck
    mlv.add_box(-3.4, 3.4, 3.78, 3.95, 5.20, 6.20, band=3)  # Front railing
    mlv.add_box(-3.4, -3.22, 2.55, 3.95, 5.20, 6.20, band=3)
    mlv.add_box( 3.22, 3.4, 2.55, 3.95, 5.20, 6.20, band=3)
    # Steep black-slate Franconian gabled roof (Z=8.1..12.2m)
    mlv.add_frustum(0.0, -0.8, 8.1, 12.2, 4.35, 3.75, 4.35, 0.18, band=2)

    meshes.append(mlv.to_raw("k1b_little_venice_house", "k1b_mat_civic_arch"))
    bodies.append(build_box_body_raw("bo_k1b_little_venice_house", -4.0, 4.0, -4.1, 4.2, -2.0, 12.0))

    # -----------------------------------------------------------------------
    # 2C. Drudenhaus Witch Prison (Windowless grim stone fortress + "DISCITE JUSTITIAM MONITI" lintel!)
    # -----------------------------------------------------------------------
    mdr = ArchMesh(tile_m=1.0)
    # Massive windowless weathered granite block (11.2m x 8.4m x 7.4m, Band 0 — ZERO windows!)
    mdr.add_box(-5.6, 5.6, -4.2, 4.2, -0.4, 7.4, band=0)
    # Corner stone quoins & heavy projecting eaves cornice
    for sx in (-1, 1):
        for sy in (-1, 1):
            mdr.add_box(sx * 5.35 - 0.45, sx * 5.35 + 0.45, sy * 3.95 - 0.45, sy * 3.95 + 0.45, -0.4, 7.5, band=0)
    mdr.add_box(-5.9, 5.9, -4.5, 4.5, 7.15, 7.55, band=0)
    # Recessed forbidding iron-studded dark-oak prison doorway on front face (+Y = +4.2m)
    mdr.add_box(-1.55, 1.55, 4.10, 4.45, 0.0, 3.35, band=0)  # Stone door surround
    mdr.add_box(-1.10, 1.10, 4.25, 4.36, 0.0, 2.85, band=3)  # Heavy studded prison door
    # Steep black-slate hipped roof (Z=7.55..11.6m)
    mdr.add_frustum(0.0, 0.0, 7.55, 11.6, 6.0, 4.6, 2.6, 0.5, band=2)
    meshes.append(mdr.to_raw("k1b_drudenhaus", "k1b_mat_civic_arch"))

    # Separate crisp Latin Lintel submesh ("DISCITE JUSTITIAM MONITI") mounted directly above doorway!
    # Looking at +Y face from outside: +X is viewer's LEFT (u=0.01), -X is viewer's RIGHT (u=0.99)!
    mlin = ArchMesh(tile_m=1.0)
    mlin.add_quad_uv(
        (2.45, 4.48, 3.45), (-2.45, 4.48, 3.45), (-2.45, 4.48, 4.42), (2.45, 4.48, 4.42),
        (0.01, 0.98), (0.99, 0.98), (0.99, 0.02), (0.01, 0.02),
    )
    mlin.add_box(-2.50, 2.50, 4.20, 4.46, 3.40, 4.47, band=0)  # Stone backing slab
    meshes.append(mlin.to_raw("k1b_drudenhaus.1", "k1b_mat_drudenhaus_lintel"))
    bodies.append(build_box_body_raw("bo_k1b_drudenhaus", -5.8, 5.8, -4.4, 4.5, -0.3, 11.4))

    # -----------------------------------------------------------------------
    # 2D. Bespoke 15th/16th-c. Gutenberg Printing Press (Vertical Twin-Post + Central Wooden Screw!)
    # -----------------------------------------------------------------------
    # Dedicated 2-band wood+parchment+iron texture for press & interrogation table
    pw, ph = 512, 512
    pbh = ph // 4
    pyy, pxx = np.mgrid[0:pbh, 0:pw].astype(np.float32)
    parr2 = np.zeros((ph, pw, 3), dtype=np.uint8)
    # Band 0: Aged dark seasoned oak press timbers
    og = np.sin(pxx * 0.22 + np.sin(pyy * 0.08) * 1.8) * 12.0 + rng.normal(0, 4.5, (pbh, pw))
    parr2[0:pbh] = np.stack([np.clip(92 + og, 38, 134), np.clip(64 + og * 0.8, 26, 98), np.clip(40 + og * 0.6, 16, 66)], axis=-1).astype(np.uint8)
    # Band 1: Carved pale-boxwood screw spiral threads (diagonal helical groove pattern!)
    helix = np.sin((pxx * 0.14 + pyy * 0.55)) * 28.0 + rng.normal(0, 4.0, (pbh, pw))
    parr2[pbh : 2 * pbh] = np.stack([np.clip(148 + helix, 74, 198), np.clip(116 + helix * 0.85, 56, 164), np.clip(78 + helix * 0.65, 36, 118)], axis=-1).astype(np.uint8)
    # Band 2: Printed cream broadsheet parchment w/ blackletter Gothic type columns!
    p2 = np.full((pbh, pw, 3), [228, 220, 198], dtype=np.float32) + rng.normal(0, 4.0, (pbh, pw, 1))
    # Horizontal blackletter text lines in 2 columns!
    text_row = ((pyy % 10) < 4.5) & (pyy > 14) & (pyy < pbh - 14)
    col_mask = ((pxx > 36) & (pxx < 235)) | ((pxx > 276) & (pxx < 475))
    ink = text_row & col_mask & (rng.random((pbh, pw)) < 0.72)
    p2[ink] = [34, 30, 28]
    parr2[2 * pbh : 3 * pbh] = np.clip(p2, 18, 246).astype(np.uint8)
    # Band 3: Dark forged iron lever bar, screw spindle nut & wax candles
    ig = rng.normal(0, 5.0, (pbh, pw))
    wax_zone = pyy > (pbh * 0.55)
    parr2[3 * pbh : 4 * pbh, :, 0] = np.where(wax_zone, np.clip(236 + ig, 200, 250), np.clip(46 + ig, 20, 78)).astype(np.uint8)
    parr2[3 * pbh : 4 * pbh, :, 1] = np.where(wax_zone, np.clip(228 + ig, 192, 244), np.clip(48 + ig, 22, 80)).astype(np.uint8)
    parr2[3 * pbh : 4 * pbh, :, 2] = np.where(wax_zone, np.clip(206 + ig, 170, 226), np.clip(52 + ig, 24, 86)).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(parr2, "RGB"), TEX_DIR / "k1b_press_wood.dds", comp="dxt1")
    tex_recs.append(make_tex_raw("k1b_press_wood.dds"))
    mat_recs.append(make_mat_raw("k1b_mat_press_wood", 0, "standart_shader_nobump_nospec", "k1b_press_wood", spec_coef=8.0, sr=0.28, sg=0.26, sb=0.22))

    mgp = ArchMesh(tile_m=1.0)
    # Heavy oak floor feet / sled runners (X=-0.62..+0.62, Y=-0.55..+0.55, Z=0..0.18)
    for fx in (-0.54, 0.54):
        mgp.add_box(fx - 0.11, fx + 0.11, -0.56, 0.56, 0.0, 0.18, band=0)
        # Signature TALL VERTICAL TWIN POSTS ("cheeks", Z=0.18..2.32m!)
        mgp.add_box(fx - 0.095, fx + 0.095, -0.13, 0.13, 0.18, 2.32, band=0)
    # Heavy horizontal Cap Beam ("head", Z=2.06..2.34), Till Shelf (Z=1.35..1.48), & Winter Beam (Z=0.72..0.90)
    mgp.add_box(-0.74, 0.74, -0.16, 0.16, 2.06, 2.34, band=0)
    mgp.add_box(-0.56, 0.56, -0.14, 0.14, 1.38, 1.50, band=0)
    mgp.add_box(-0.62, 0.62, -0.16, 0.16, 0.72, 0.90, band=0)
    # Signature CENTRAL CARVED WOODEN SCREW SPINDLE (Band 1 spiral threads, Z=1.12..2.12m!)
    mgp.add_cylinder(0.0, 0.0, 1.12, 2.12, 0.095, 0.095, segs=12, band=1)
    # Iron-bound platen block pressed down onto the type form (Z=0.98..1.14)
    mgp.add_box(-0.34, 0.34, -0.26, 0.26, 0.98, 1.14, band=0)
    # Iconic horizontal IRON-TIPPED PULL-BAR / CRANK LEVER jutting boldly out from the central screw (Z=1.56..1.64)!
    mgp.add_box(0.0, 0.96, -0.035, 0.035, 1.56, 1.63, band=3)
    mgp.add_cylinder(0.96, 0.0, 1.55, 1.66, 0.045, 0.045, segs=8, band=0)  # Wooden grip handle
    # Sliding carriage rails & wooden press bed ("coffin") extending forward (+Y = +0.16..+1.05, Z=0.84..0.96)!
    mgp.add_box(-0.42, 0.42, -0.24, 1.08, 0.84, 0.93, band=0)
    mgp.add_box(-0.36, -0.28, 0.88, 1.04, 0.0, 0.86, band=0)  # Front support leg
    mgp.add_box( 0.28,  0.36, 0.88, 1.04, 0.0, 0.86, band=0)
    # Freshly printed Gothic blackletter broadsheet resting on the sliding carriage (Band 2!)
    mgp.add_box(-0.32, 0.32, 0.24, 0.94, 0.93, 0.965, band=2)
    # Angled hinged tympan frame raised behind carriage + stack of printed pamphlets on side!
    mgp.add_box(-0.34, 0.34, 0.96, 1.02, 0.94, 1.56, band=0)
    mgp.add_box(-0.30, 0.30, 0.95, 0.98, 0.98, 1.50, band=2)
    # Stack of finished broadsheets & twin leather ink-balls on adjacent oak side-stool
    mgp.add_box(-1.12, -0.74, -0.24, 0.24, 0.0, 0.66, band=0)
    mgp.add_box(-1.08, -0.78, -0.18, 0.18, 0.66, 0.82, band=2)

    meshes.append(mgp.to_raw("k1b_gutenberg_press", "k1b_mat_press_wood"))
    bodies.append(build_box_body_raw("bo_k1b_gutenberg_press", -1.15, 0.98, -0.58, 1.10, 0.0, 2.35))

    # -----------------------------------------------------------------------
    # 2E. Drudenhaus Interrogation Clerk Table (unique to town_16_prison!)
    # -----------------------------------------------------------------------
    mit = ArchMesh(tile_m=1.0)
    # Heavy dark-oak inquisitor's table (1.8m x 0.88m x 0.78m)
    mit.add_box(-0.90, 0.90, -0.44, 0.44, 0.72, 0.79, band=0)
    for lx in (-0.82, 0.82):
        for ly in (-0.36, 0.36):
            mit.add_box(lx - 0.05, lx + 0.05, ly - 0.05, ly + 0.05, 0.0, 0.73, band=0)
    mit.add_box(-0.82, 0.82, -0.05, 0.05, 0.20, 0.28, band=0)  # Stretcher bar
    # Stacked witch-trial parchment ledgers & confession sheets (Band 2)
    mit.add_box(-0.62, -0.18, -0.24, 0.20, 0.79, 0.96, band=2)
    mit.add_box( 0.04,  0.46, -0.20, 0.22, 0.79, 0.84, band=2)
    # 3 tall wax candles in dark-iron holders (Band 3)
    for cx, cy, ch in [(0.66, 0.22, 0.32), (0.58, 0.14, 0.24), (-0.70, 0.24, 0.28)]:
        mit.add_cylinder(cx, cy, 0.79, 0.79 + ch, 0.028, 0.025, segs=8, band=3)
    meshes.append(mit.to_raw("k1b_interrogation_table", "k1b_mat_press_wood"))
    bodies.append(build_box_body_raw("bo_k1b_interrogation_table", -0.92, 0.92, -0.46, 0.46, 0.0, 0.98))

    print("  Built Bamberg civic landmarks: Bridge Town Hall, Little Venice House, Drudenhaus (+ Latin lintel), Gutenberg Press, Interrogation Table")
    return tex_recs, mat_recs, meshes, bodies


# ===========================================================================
# 3. Exclusive Bamberg Lady Justice (statue_female_marble + Sword + Balanced Scales + Human-Height Plinth)
# ===========================================================================
def build_lady_justice():
    """
    Exclusive to Bamberg Drudenhaus:
      - Base statue: statue_female_marble (from wsc_strongholds_geo.brf), normalized to 2.20m heroic scale
        atop a human-height (1.65m) weathered granite plinth (total 3.85m).
      - Sculpted marble blindfold band across eyes.
      - Raised right arm (-X side in statue local space) gripping an upright forged-iron Sword of Justice!
      - Outstretched left arm (+X side) suspending a dark-bronze Crossbeam & Twin Balanced Scales!
    """
    # 4-band statue + bronze scales + iron sword texture
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(1628)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Weathered cool Franconian grey-ivory carved marble/limestone (Lady Justice figure)
    n0 = rng.normal(0, 5.5, (bh, W)) + np.sin(xx * 0.06 + yy * 0.05) * 7.0
    arr[0:bh] = np.stack([np.clip(174 + n0, 126, 212), np.clip(173 + n0, 125, 210), np.clip(168 + n0, 120, 206)], axis=-1).astype(np.uint8)

    # Band 1: Dark weathered Franconian granite plinth
    mh = (yy % 48) < 2.5
    n1 = rng.normal(0, 7.0, (bh, W))
    r1 = np.clip(112 + n1, 56, 154); g1 = np.clip(114 + n1, 58, 156); b1 = np.clip(116 + n1, 60, 160)
    r1[mh] *= 0.62; g1[mh] *= 0.62; b1[mh] *= 0.62
    arr[bh : 2 * bh] = np.stack([r1, g1, b1], axis=-1).astype(np.uint8)

    # Band 2: Aged dark-burnished bronze (Balanced Scales of Justice & crossguard)
    n2 = np.sin(xx * 0.14) * 14.0 + rng.normal(0, 4.5, (bh, W))
    arr[2 * bh : 3 * bh] = np.stack([np.clip(138 + n2, 74, 186), np.clip(104 + n2 * 0.85, 52, 146), np.clip(52 + n2 * 0.5, 22, 84)], axis=-1).astype(np.uint8)

    # Band 3: Dark forged steel/iron blade (Sword of Justice)
    n3 = np.sin(xx * 0.08) * 14.0 + rng.normal(0, 4.0, (bh, W))
    arr[3 * bh : 4 * bh] = np.stack([np.clip(82 + n3, 42, 134), np.clip(86 + n3, 44, 140), np.clip(94 + n3, 48, 152)], axis=-1).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "k1b_lady_justice.dds", comp="dxt1")
    # Also a dedicated seamless marble texture for the cloned statue mesh (since its UVs span [0..1])
    make_granite_dds(TEX_DIR / "k1b_justice_marble.dds", seed=16280, base_rgb=(172, 171, 166), block_mode=False)

    tex_recs = [make_tex_raw("k1b_lady_justice.dds"), make_tex_raw("k1b_justice_marble.dds")]
    mat_recs = [
        make_mat_raw("k1b_mat_lady_justice", 0, "standart_shader_nobump_nospec", "k1b_lady_justice", spec_coef=14.0, sr=0.38, sg=0.36, sb=0.32),
        make_mat_raw("k1b_mat_justice_marble", 0, "standart_shader_nobump_nospec", "k1b_justice_marble", spec_coef=12.0, sr=0.32, sg=0.32, sb=0.32),
    ]

    # Load statue_female_marble from wsc_strongholds_geo.brf
    wsecs = frs.parse_brf(str(RES_DIR / "wsc_strongholds_geo.brf"), stop_on_unknown=True)
    raw_sf = None
    for st, recs in wsecs:
        if st == "mesh":
            for r in recs:
                if r["name"] == "statue_female_marble":
                    raw_sf = r["raw"]
                    break
    assert raw_sf is not None, "statue_female_marble missing from wsc_strongholds_geo.brf"

    # Compute exact zmin, zmax to scale figure to 2.25m seated cleanly atop 1.65m human-height granite plinth!
    o = 4 + struct.unpack_from("<I", raw_sf, 0)[0] + 4
    o += 4 + struct.unpack_from("<I", raw_sf, o)[0]
    npos = struct.unpack_from("<I", raw_sf, o)[0]; o += 4
    pts = [struct.unpack_from("<3f", raw_sf, o + i * 12) for i in range(npos)]
    zmin, zmax = min(p[2] for p in pts), max(p[2] for p in pts)
    sc = 2.25 / (zmax - zmin)  # ~0.405
    plinth_h = 1.65
    dz = plinth_h - zmin * sc

    statue_mesh = transform_mesh_raw(raw_sf, "k1b_lady_justice", "k1b_mat_justice_marble", scale=sc, dz=dz)

    # Build Plinth + Blindfold + Classical Resting Sword of Justice (clutched in actual right hand)
    # + Balanced Bronze Scales of Justice (suspended cleanly from actual outstretched left hand — ZERO extra boxy arms!)
    ma = ArchMesh(tile_m=1.0)
    # 1. Human-height (1.65m) stepped weathered granite plinth (Band 1)
    ma.add_box(-0.68, 0.68, -0.68, 0.68, -0.15, 0.24, band=1)
    ma.add_box(-0.52, 0.52, -0.52, 0.52,  0.24, 1.46, band=1)
    ma.add_box(-0.62, 0.62, -0.62, 0.62,  1.46, 1.66, band=1)

    z_head = plinth_h + 2.02
    yc = -0.14

    # 2. Sculpted marble blindfold wrapped snugly around brow/eyes (Band 0)
    ma.add_cylinder(-0.02, yc - 0.02, z_head - 0.035, z_head + 0.035, 0.135, 0.135, segs=12, band=0)

    # 3. Classical Justitia Forged-Iron Sword of Justice held naturally in her ACTUAL right hand (-X = -0.32)!
    #    Blade point rests firmly on the granite plinth beside her robe hem (Z=1.66..2.66m), bronze crossguard & pommel
    #    nestled seamlessly inside her hanging right hand at Z = plinth_h + 1.12m (ZERO extra arm geometry!)
    sx, sy = -0.33, -0.08
    ma.add_frustum(sx, sy, plinth_h + 0.02, plinth_h + 1.02, 0.012, 0.008, 0.052, 0.018, band=3)  # Tapered steel blade (tip down on plinth)
    ma.add_box(sx - 0.18, sx + 0.18, sy - 0.03, sy + 0.03, plinth_h + 1.00, plinth_h + 1.06, band=2)  # Bronze crossguard
    ma.add_cylinder(sx, sy, plinth_h + 1.06, plinth_h + 1.28, 0.024, 0.024, segs=8, band=2)  # Bronze grip
    ma.add_sphere(sx, sy, plinth_h + 1.31, 0.042, rings=5, segs=8, band=2)  # Bronze pommel

    # 4. Balanced Dark-Bronze Scales of Justice suspended naturally from her ACTUAL outstretched left hand (+X = +0.34, Y = -0.26)!
    bx, by = 0.36, -0.26
    z_hand = plinth_h + 1.36
    # Bronze holding ring & vertical suspension pin held by her actual outstretched hand
    ma.add_cylinder(bx, by, z_hand - 0.04, z_hand + 0.14, 0.020, 0.020, segs=8, band=2)
    # Horizontal balance crossbeam extending along X/Y diagonal cleanly outside her robe!
    ma.add_box(bx - 0.02, bx + 0.56, by - 0.022, by + 0.022, z_hand + 0.10, z_hand + 0.145, band=2)
    # Twin suspended bronze scale pans hanging level at inner (bx+0.02) and outer (bx+0.52) beam tips!
    for px_pan in (bx + 0.04, bx + 0.52):
        # 2 thin bronze suspension chains/rods forming a triangle down to each weighing pan
        ma.add_box(px_pan - 0.010, px_pan + 0.010, by - 0.010, by + 0.010, z_hand - 0.34, z_hand + 0.11, band=2)
        # Shallow flared bronze scale pan
        ma.add_cylinder(px_pan, by, z_hand - 0.40, z_hand - 0.32, 0.10, 0.155, segs=12, band=2)

    acc_mesh = ma.to_raw("k1b_lady_justice.1", "k1b_mat_lady_justice")
    body = build_box_body_raw("bo_k1b_lady_justice", -0.75, 0.90, -0.70, 0.70, 0.0, 4.00)
    print("  Built k1b_lady_justice (exclusive statue_female_marble + blindfold + classical resting Sword + hand-held Scales on 1.65m plinth)")
    return tex_recs, mat_recs, [statue_mesh, acc_mesh], [body]


def main():
    print("=== Building K1 City 3: Bamberg (town_16) Landmarks ===")
    all_tex, all_mat, all_mesh, all_body = [], [], [], []
    for builder in (build_four_tower_cathedral, build_bamberg_civic_landmarks, build_lady_justice):
        t, ma, me, bo = builder()
        all_tex.extend(t); all_mat.extend(ma); all_mesh.extend(me); all_body.extend(bo)

    write_full_brf(RES_DIR / "k1_bamberg_mat.brf", [("texture", all_tex), ("material", all_mat)])
    write_full_brf(RES_DIR / "k1_bamberg_geo.brf", [("mesh", all_mesh), ("body", all_body)])
    print(f"Wrote k1_bamberg_mat.brf ({len(all_tex)} tex, {len(all_mat)} mat) & k1_bamberg_geo.brf ({len(all_mesh)} meshes, {len(all_body)} bodies)")


if __name__ == "__main__":
    main()
