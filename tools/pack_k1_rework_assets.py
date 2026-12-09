#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack additional assets & procedural terrain/road/sidewalk/deck meshes for the
K1 Collegium 3-City Rework (New York, Paris 3-Scene Merge, London Westward Extension):

  1. Resource/k1_nwe_paris_{mat,geo}.brf:
       All 35 missing spr_mm_* props from Napoleonic Wars Extended (scn_mp_champs_elysees)
  2. Resource/k1_bnw_rework_{mat,geo}.brf:
       Missing 3 BNW London West End props (napo_english_horseguards, telegraphline2,
       napo_bridge_mid) + BNW Washington road/sidewalk Linux-sanitized materials
       (k1wash_m_road = tile_cobblestone, k1wash_m_sidewalk = tile_sidewalk_euro,
       k1wash_m_water = Thames dark water)
  3. Resource/k1_ground_overlays_geo.brf:
       - k1_nyc_wash_road (+ bo_k1_nyc_wash_road):
           100% conforming 3D road overlay built directly from ACW NYC scn_town_9_center.sco
           251x251 ground_paint stone-road mask (village/gray_stone/path) textured with
           BNW Washington tile_cobblestone!
       - k1_nyc_wash_sidewalk (+ bo_k1_nyc_wash_sidewalk):
           100% conforming 3D raised stone sidewalk (+0.16m with stone curbs) built from
           ACW NYC rowhouse-frontage grass cells while STRICTLY preserving fenced yards!
       - k1_london_west_deck (+ bo_k1_london_west_deck):
           Solid 3D Westward Extension ground + Thames embankments + river water deck
           spanning X[-230..-22], Y[-40..240] flush-joined to VE London's West Edge!
       - k1_paris_metro_deck (+ bo_k1_paris_metro_deck):
           Solid continuous flat ground & Champs-Elysees cobblestone spine deck spanning
           all 3 merged Paris scenes (X[-40..920], Y[-40..560], Z=5.00m)!
  4. module_system/k1_collegium_rework_props.py + module.ini registration.
"""

import math
import os
import pathlib
import shutil
import struct
import sys

from PIL import Image

SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
GAME_DIR = SNS_DIR.parent.parent
MODS_DIR = SNS_DIR.parent
RES_DIR = SNS_DIR / "Resource"
TEX_DIR = SNS_DIR / "Textures"
WB_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

NWE_DIR = MODS_DIR / "Napoleonic Wars Extended"
BNW_DIR = MODS_DIR / "Brave New World"
ACW_DIR = MODS_DIR / "The American Civil War Mod Revived"
VE_DIR = MODS_DIR / "Victorian Era 0.7"
GOG_DIR = MODS_DIR / "GangsOfGlasgow Remastered"
RW_DIR = MODS_DIR / "The Red Wars 1.6 Rework"

sys.path.insert(0, str(SNS_DIR / "tools"))
sys.path.insert(0, "/home/wxm/.gemini/config/skills/warband-scene-migration-sop/scripts")
import build_naval_showcase_pack as bnp
import sco_inspect
from _k1_london_terrain import (
    CHUNK_COLS,
    CHUNK_QX,
    CHUNK_QY,
    CHUNK_ROWS,
    HF_NX,
    HF_STEP,
    compute_london_heightfield,
)
from build_toledo_landmarks import ArchMesh, ManifoldBodyBuilder, pack_tag, write_full_brf
from import_tihr_naval_interiors import find_dds_file, parse_all_materials, sanitize_shader
from inject_wsc_stronghold_props import parse_sco
from k4_upgrade_assets import make_tex_raw
from pack_k1_collegium_town_assets import (
    get_loaded_brf_basenames,
    load_scene_props_txt,
    pack_donor_bundle,
    save_pil_as_dds_dxt5,
)

OUR_REWORK_BRFS = {
    "k1_nwe_paris_mat.brf", "k1_nwe_paris_geo.brf",
    "k1_bnw_rework_mat.brf", "k1_bnw_rework_geo.brf",
    "k1_gog_const_mat.brf", "k1_gog_const_geo.brf",
    "k1_rw_station_mat.brf", "k1_rw_station_geo.brf",
    "k1_ground_overlays_geo.brf",
}


def decode_sco_ground_paint(sco_path: pathlib.Path):
    _, _, _, objs, tail = parse_sco(str(sco_path))
    ai_sz = struct.unpack_from("<I", tail, 0)[0]
    gp = tail[4 + ai_sz:]
    magic, total_sz, n_layers, sx, sy = struct.unpack_from("<5I", gp, 0)
    ncells = sx * sy
    off = 20
    layers = {}
    for _ in range(n_layers):
        lno, nlen = struct.unpack_from("<ii", gp, off); off += 8
        lname = gp[off:off + nlen].decode("latin1"); off += nlen
        has_d = struct.unpack_from("<I", gp, off)[0]; off += 4
        if not has_d:
            layers[lname] = None
            continue
        is_float = (lno == -7793 or lno == -12565)
        arr = [0.0 if is_float else 0] * ncells
        pos = 0
        while pos < ncells:
            skip = struct.unpack_from("<I", gp, off)[0]; off += 4
            pos += skip
            if pos >= ncells:
                break
            run = struct.unpack_from("<I", gp, off)[0]; off += 4
            if is_float:
                vals = struct.unpack_from(f"<{run}f", gp, off); off += 4 * run
            else:
                vals = gp[off:off + run]; off += run
            arr[pos:pos + run] = vals
            pos += run
        layers[lname] = arr
    return sx, sy, layers, objs


def build_nyc_ground_meshes():
    """
    Build two 100%-conforming 3D overlay meshes directly from ACW NYC scn_town_9_center.sco
    ground_paint (251x251 grid, 2.0m/cell):
      1. k1_nyc_wash_road     (Z = +0.05m, mat = k1wash_m_road [BNW tile_cobblestone])
      2. k1_nyc_wash_sidewalk (Z = +0.16m + curbs, mat = k1wash_m_sidewalk [BNW tile_sidewalk_euro])
         - Covers rowhouse-frontage green cells near roads & buildings
         - Strictly EXCLUDES fenced/picket yard enclosures (retains original green grass/dirt!)
    """
    nyc_sco = ACW_DIR / "SceneObj" / "scn_town_9_center.sco"
    sx, sy, layers, objs = decode_sco_ground_paint(nyc_sco)
    cell = 2.0

    vil = layers["village"] or [0] * (sx * sy)
    gst = layers["gray_stone"] or [0] * (sx * sy)
    pth = layers["path"] or [0] * (sx * sy)
    ear = layers["earth"] or [0] * (sx * sy)

    # 1. Road mask: every cell painted village, gray_stone, or path (> 40)
    road = [[False] * sx for _ in range(sy)]
    for iy in range(sy):
        row_off = iy * sx
        for ix in range(sx):
            idx = row_off + ix
            if vil[idx] > 40 or gst[idx] > 40 or pth[idx] > 40:
                road[iy][ix] = True

    # 2. Extract buildings and fenced-yard polygons/points from ACW NYC
    bldg_pts = []
    fence_pts = []
    for o in objs:
        if o[0] != 0:
            continue
        x, y, z = struct.unpack_from("<3f", o[2], 40)
        nm = o[3].lower()
        if any(k in nm for k in ("fence", "picket", "palisade")):
            fence_pts.append((x, y))
        elif any(k in nm for k in (
            "tenement", "townhouse", "store", "chapel", "tombs", "mission",
            "ale_house", "worker_house", "depot", "foundry", "house", "hotel",
        )):
            bldg_pts.append((x, y))

    # Build building proximity grid (within 20m of a building) and fence exclusion grid
    # Notice ACW NYC's 20 fences enclose the two northern yards:
    #   Yard 1 (picket enclosure): X in [284..366], Y in [430..500]
    #   Yard 2 (straight fence enclosure): X in [320..366], Y in [394..432]
    #   Plus any cell within 10m of any fence prop!
    near_bldg = [[False] * sx for _ in range(sy)]
    for bx, by in bldg_pts:
        gx0 = max(0, int((bx - 20.0) / cell))
        gx1 = min(sx - 1, int((bx + 20.0) / cell))
        gy0 = max(0, int((by - 20.0) / cell))
        gy1 = min(sy - 1, int((by + 20.0) / cell))
        for iy in range(gy0, gy1 + 1):
            cy = (iy + 0.5) * cell
            dy2 = (cy - by) ** 2
            for ix in range(gx0, gx1 + 1):
                cx = (ix + 0.5) * cell
                if (cx - bx) ** 2 + dy2 <= 20.0 ** 2:
                    near_bldg[iy][ix] = True

    fenced = [[False] * sx for _ in range(sy)]
    for iy in range(sy):
        cy = (iy + 0.5) * cell
        for ix in range(sx):
            cx = (ix + 0.5) * cell
            # Northern fenced yard enclosures (both picket & straight-fence lots)
            if (282.0 <= cx <= 368.0 and 428.0 <= cy <= 502.0) or (318.0 <= cx <= 368.0 and 392.0 <= cy <= 434.0):
                fenced[iy][ix] = True
    for fx, fy in fence_pts:
        gx0 = max(0, int((fx - 10.0) / cell))
        gx1 = min(sx - 1, int((fx + 10.0) / cell))
        gy0 = max(0, int((fy - 10.0) / cell))
        gy1 = min(sy - 1, int((fy + 10.0) / cell))
        for iy in range(gy0, gy1 + 1):
            cy = (iy + 0.5) * cell
            dy2 = (cy - fy) ** 2
            for ix in range(gx0, gx1 + 1):
                cx = (ix + 0.5) * cell
                if (cx - fx) ** 2 + dy2 <= 10.0 ** 2:
                    fenced[iy][ix] = True

    # 3. Sidewalk mask: non-road cell within 5 cells (10m) of a road cell AND near a building
    #    AND NOT fenced AND NOT earth-painted yard!
    near_road = [[False] * sx for _ in range(sy)]
    for iy in range(sy):
        for ix in range(sx):
            if not road[iy][ix]:
                continue
            for dy in range(-5, 6):
                ny = iy + dy
                if 0 <= ny < sy:
                    for dx in range(-5, 6):
                        nx = ix + dx
                        if 0 <= nx < sx and dx * dx + dy * dy <= 25:
                            near_road[ny][nx] = True

    sidewalk = [[False] * sx for _ in range(sy)]
    for iy in range(sy):
        row_off = iy * sx
        for ix in range(sx):
            if not road[iy][ix] and near_road[iy][ix] and near_bldg[iy][ix] and not fenced[iy][ix]:
                if ear[row_off + ix] <= 40:
                    sidewalk[iy][ix] = True

    # Greedy 2D rectangle merger to keep triangle & collision box counts super compact and fast!
    def merge_mask_to_rects(mask):
        used = [[False] * sx for _ in range(sy)]
        rects = []
        for iy in range(sy):
            for ix in range(sx):
                if mask[iy][ix] and not used[iy][ix]:
                    # Expand max width in X
                    x1 = ix
                    while x1 + 1 < sx and mask[iy][x1 + 1] and not used[iy][x1 + 1]:
                        x1 += 1
                    # Expand max height in Y
                    y1 = iy
                    while y1 + 1 < sy:
                        ok = True
                        for tx in range(ix, x1 + 1):
                            if not mask[y1 + 1][tx] or used[y1 + 1][tx]:
                                ok = False
                                break
                        if not ok:
                            break
                        y1 += 1
                    for ty in range(iy, y1 + 1):
                        for tx in range(ix, x1 + 1):
                            used[ty][tx] = True
                    rects.append((ix, iy, x1 + 1, y1 + 1))
        return rects

    road_rects = merge_mask_to_rects(road)
    sw_rects = merge_mask_to_rects(sidewalk)

    # Center NYC overlay vertices around downtown (320, 260, 0) so Warband never frustum-culls them when (0,0,0) is behind camera!
    NYC_PIVOT_X, NYC_PIVOT_Y = 320.0, 260.0

    # Emit Road Mesh (Z_top = +0.05m, thin skirt down to -0.05m)
    m_road = ArchMesh(tile_m=4.0)
    b_road = ManifoldBodyBuilder()
    z_road = 0.05
    for ix0, iy0, ix1, iy1 in road_rects:
        x0, x1 = ix0 * cell - NYC_PIVOT_X, ix1 * cell - NYC_PIVOT_X
        y0, y1 = iy0 * cell - NYC_PIVOT_Y, iy1 * cell - NYC_PIVOT_Y
        wx0, wx1 = ix0 * cell, ix1 * cell
        wy0, wy1 = iy0 * cell, iy1 * cell
        m_road.add_quad_uv(
            (x0, y0, z_road), (x1, y0, z_road), (x1, y1, z_road), (x0, y1, z_road),
            (wx0 / 4.0, wy0 / 4.0), (wx1 / 4.0, wy0 / 4.0), (wx1 / 4.0, wy1 / 4.0), (wx0 / 4.0, wy1 / 4.0),
        )
        b_road.add_box(x0, x1, y0, y1, -0.15, z_road)

    # Emit Sidewalk Mesh (Z_top = +0.16m, curb sides down to +0.02m)
    m_sw = ArchMesh(tile_m=3.5)
    b_sw = ManifoldBodyBuilder()
    z_sw_top = 0.16
    z_sw_bot = 0.02
    for ix0, iy0, ix1, iy1 in sw_rects:
        x0, x1 = ix0 * cell - NYC_PIVOT_X, ix1 * cell - NYC_PIVOT_X
        y0, y1 = iy0 * cell - NYC_PIVOT_Y, iy1 * cell - NYC_PIVOT_Y
        wx0, wx1 = ix0 * cell, ix1 * cell
        wy0, wy1 = iy0 * cell, iy1 * cell
        m_sw.add_quad_uv(
            (x0, y0, z_sw_top), (x1, y0, z_sw_top), (x1, y1, z_sw_top), (x0, y1, z_sw_top),
            (wx0 / 3.5, wy0 / 3.5), (wx1 / 3.5, wy0 / 3.5), (wx1 / 3.5, wy1 / 3.5), (wx0 / 3.5, wy1 / 3.5),
        )
        m_sw.add_quad_tiled((x0, y0, z_sw_bot), (x1, y0, z_sw_bot), (x1, y0, z_sw_top), (x0, y0, z_sw_top), tile=2.0)
        m_sw.add_quad_tiled((x1, y1, z_sw_bot), (x0, y1, z_sw_bot), (x0, y1, z_sw_top), (x1, y1, z_sw_top), tile=2.0)
        m_sw.add_quad_tiled((x0, y1, z_sw_bot), (x0, y0, z_sw_bot), (x0, y0, z_sw_top), (x0, y1, z_sw_top), tile=2.0)
        m_sw.add_quad_tiled((x1, y0, z_sw_bot), (x1, y1, z_sw_bot), (x1, y1, z_sw_top), (x1, y0, z_sw_top), tile=2.0)
        b_sw.add_box(x0, x1, y0, y1, -0.10, z_sw_top)

    print(
        f"  + Built NYC Washington ground meshes: "
        f"road={len(road_rects)} rects ({len(m_road.tris)} tris), "
        f"sidewalk={len(sw_rects)} rects ({len(m_sw.tris)} tris, fenced yards preserved!)"
    )
    return (
        m_road.to_raw("k1_nyc_wash_road", "k1wash_m_road"),
        b_road.to_raw("bo_k1_nyc_wash_road"),
        m_sw.to_raw("k1_nyc_wash_sidewalk", "k1wash_m_sidewalk"),
        b_sw.to_raw("bo_k1_nyc_wash_sidewalk"),
    )


def build_london_west_deck():
    """
    Solid 3D ground, stone Thames embankment walls, and river water deck for VE London's
    Westward BNW Extension (world X in [-235, +20], Y in [-40, 240]), centered on local
    pivot (-110.0, 100.0, 0.0) so Warband never frustum-culls it!
    """
    m_cobble = ArchMesh(tile_m=4.5)
    m_stone = ArchMesh(tile_m=4.0)
    m_water = ArchMesh(tile_m=8.0)
    col = ManifoldBodyBuilder()

    PX, PY = -110.0, 100.0
    def L(x, y, z):
        return (x - PX, y - PY, z)

    x0, x1 = -235.0, -22.0
    # North Bank deck (Z = 6.95m)
    m_cobble.add_quad_uv(
        L(x0, 76.0, 6.95), L(x1, 76.0, 6.95), L(x1, 240.0, 6.95), L(x0, 240.0, 6.95),
        (x0 / 4.5, 76.0 / 4.5), (x1 / 4.5, 76.0 / 4.5), (x1 / 4.5, 240.0 / 4.5), (x0 / 4.5, 240.0 / 4.5),
    )
    col.add_box(x0 - PX, x1 - PX, 76.0 - PY, 240.0 - PY, 0.0, 6.95)
    m_stone.add_quad_tiled(L(x0, 76.0, 1.0), L(x1, 76.0, 1.0), L(x1, 76.0, 6.95), L(x0, 76.0, 6.95), tile=3.5)
    m_stone.add_box(x0 - PX, x1 - PX, 76.0 - PY, 77.2 - PY, 6.95, 7.55)

    # South Bank deck (Z = 6.40m)
    m_cobble.add_quad_uv(
        L(x0, -40.0, 6.40), L(x1, -40.0, 6.40), L(x1, 40.0, 6.40), L(x0, 40.0, 6.40),
        (x0 / 4.5, -40.0 / 4.5), (x1 / 4.5, -40.0 / 4.5), (x1 / 4.5, 40.0 / 4.5), (x0 / 4.5, 40.0 / 4.5),
    )
    col.add_box(x0 - PX, x1 - PX, -40.0 - PY, 40.0 - PY, 0.0, 6.40)
    m_stone.add_quad_tiled(L(x1, 40.0, 1.0), L(x0, 40.0, 1.0), L(x0, 40.0, 6.40), L(x1, 40.0, 6.40), tile=3.5)
    m_stone.add_box(x0 - PX, x1 - PX, 38.8 - PY, 40.0 - PY, 6.40, 7.00)

    # East seam bridge apron (X in [-22, +8])
    m_cobble.add_quad_uv(
        L(-22.0, 76.0, 6.95), L(8.0, 76.0, 6.90), L(8.0, 225.0, 6.75), L(-22.0, 225.0, 6.95),
        (-22.0 / 4.5, 76.0 / 4.5), (8.0 / 4.5, 76.0 / 4.5), (8.0 / 4.5, 225.0 / 4.5), (-22.0 / 4.5, 225.0 / 4.5),
    )
    col.add_box(-22.0 - PX, 8.0 - PX, 76.0 - PY, 225.0 - PY, 0.0, 6.88)
    m_cobble.add_quad_uv(
        L(-22.0, -25.0, 6.40), L(8.0, -25.0, 6.35), L(8.0, 40.0, 6.30), L(-22.0, 40.0, 6.40),
        (-22.0 / 4.5, -25.0 / 4.5), (8.0 / 4.5, -25.0 / 4.5), (8.0 / 4.5, 40.0 / 4.5), (-22.0 / 4.5, 40.0 / 4.5),
    )
    col.add_box(-22.0 - PX, 8.0 - PX, -25.0 - PY, 40.0 - PY, 0.0, 6.35)

    # Thames Water Surface (Y in [40, 76])
    m_water.add_quad_uv(
        L(x0, 40.0, 2.20), L(20.0, 40.0, 2.20), L(20.0, 76.0, 2.20), L(x0, 76.0, 2.20),
        (x0 / 8.0, 40.0 / 8.0), (20.0 / 8.0, 40.0 / 8.0), (20.0 / 8.0, 76.0 / 8.0), (x0 / 8.0, 76.0 / 8.0),
    )
    col.add_box(x0 - PX, 20.0 - PX, 40.0 - PY, 76.0 - PY, -2.0, 1.40)

    print("  + Built London Westward Extension solid 3D deck (centered at -110, 100)")
    return [
        m_cobble.to_raw("k1_london_west_deck", "k1wash_m_road"),
        m_stone.to_raw("k1_london_west_deck.1", "k1wash_m_sidewalk"),
        m_water.to_raw("k1_london_west_deck.2", "k1wash_m_water"),
    ], col.to_raw("bo_k1_london_west_deck")


def build_paris_metro_deck():
    """
    Compact locally-centered 40m x 36m Champs-Elysees cobblestone boulevard tile
    (`k1_paris_metro_deck` + `bo_k1_paris_metro_deck`, local X in [-20..20], Y in [-18..18]):
      - Center 26m cobblestone carriageway (Y in [-13..13], Z=+0.05m)
      - Dual 5m raised stone sidewalks (Y in [-18..-13] & [13..18], Z=+0.18m)
    Modular tiling along the real 840m x 840m flat L'aigle engine terrain at Z=21.10m
    prevents Warband octree frustum-culling and guarantees 100% solid ground everywhere!
    """
    m_road = ArchMesh(tile_m=4.0)
    m_sw = ArchMesh(tile_m=3.5)
    col = ManifoldBodyBuilder()

    # Road carriageway (-20..20, -13..13, Z=+0.05m)
    m_road.add_quad_uv(
        (-20.0, -13.0, 0.05), (20.0, -13.0, 0.05), (20.0, 13.0, 0.05), (-20.0, 13.0, 0.05),
        (-5.0, -3.25), (5.0, -3.25), (5.0, 3.25), (-5.0, 3.25),
    )
    col.add_box(-20.0, 20.0, -13.0, 13.0, -0.30, 0.05)

    # North & South raised stone sidewalks (-20..20, 13..18 & -18..-13, Z=+0.18m)
    for y0, y1 in ((-18.0, -13.0), (13.0, 18.0)):
        m_sw.add_quad_uv(
            (-20.0, y0, 0.18), (20.0, y0, 0.18), (20.0, y1, 0.18), (-20.0, y1, 0.18),
            (-5.7, y0 / 3.5), (5.7, y0 / 3.5), (5.7, y1 / 3.5), (-5.7, y1 / 3.5),
        )
        m_sw.add_quad_tiled((-20.0, y0, 0.02), (20.0, y0, 0.02), (20.0, y0, 0.18), (-20.0, y0, 0.18), tile=2.0)
        m_sw.add_quad_tiled((20.0, y1, 0.02), (-20.0, y1, 0.02), (-20.0, y1, 0.18), (20.0, y1, 0.18), tile=2.0)
        col.add_box(-20.0, 20.0, y0, y1, -0.30, 0.18)

    print("  + Built Paris modular 40m x 36m Champs-Elysees avenue tile (locally centered, zero culling)")
    return [
        m_road.to_raw("k1_paris_metro_deck", "k1wash_m_road"),
        m_sw.to_raw("k1_paris_metro_deck.1", "k1wash_m_sidewalk"),
    ], col.to_raw("bo_k1_paris_metro_deck")


def build_paris_city_floor():
    """
    Compact locally-centered 80m x 80m Parisian cobblestone plaza/ground slab
    (`k1_paris_city_floor` + `bo_k1_paris_city_floor`, local X in [-40..40], Y in [-40..40],
    top face at Z=0.00m, solid collision box Z in [-1.0..0.0]).
    Tiled across the full 3-scene merged Paris metropolis (X in [-80..1040], Y in [-40..600])
    while the engine's procedural terrain is sunk to Z=-85m via ground_elevation ->
    100% dead-flat Parisian cobblestone everywhere, ZERO hills, ZERO terrain slicing,
    and ZERO skybox void in side streets or courtyards!
    """
    m_floor = ArchMesh(tile_m=4.5)
    col = ManifoldBodyBuilder()

    # Subdivide into 4x4 quads (20m each) for crisp vertex lighting/shadows across the 80m tile
    step = 20.0
    for iy in range(4):
        y0 = -40.0 + iy * step
        y1 = y0 + step
        for ix in range(4):
            x0 = -40.0 + ix * step
            x1 = x0 + step
            m_floor.add_quad_uv(
                (x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0),
                (x0 / 4.5, y0 / 4.5), (x1 / 4.5, y0 / 4.5), (x1 / 4.5, y1 / 4.5), (x0 / 4.5, y1 / 4.5),
            )
    col.add_box(-40.0, 40.0, -40.0, 40.0, -1.0, 0.0)

    print("  + Built Paris modular 80m x 80m city-wide cobblestone floor slab (Z=0.00m, zero culling)")
    return m_floor.to_raw("k1_paris_city_floor", "k1wash_m_road"), col.to_raw("bo_k1_paris_city_floor")


def build_london_metro_terrain_chunks():
    """
    Build 5 x 4 = 20 locally-centered 136m x 140m 3D heightfield chunks + exact triangle collision
    bodies (`k1_lon_t_{c}_{r}` + `bo_k1_lon_t_{c}_{r}`) covering the ENTIRE 680m x 560m unified
    Praven (London) metropolis:
      - VE London core shifted (+240, +80) -> X in [240..616], Y in [80..460]
      - Curved C1-continuous Thames River mouth & West End channel (water plane Z=-0.5m)
      - Whitehall / High Street / South Bank West End (X in [0..240])
      - NW Public Garden Parkside West & North Crescent terrace neighborhoods (Y up to 560)
    Every quad is triangulated 1:1 in both the visual mesh (per VE ground_paint material) and the
    ManifoldBodyBuilder collision mesh -> ZERO stair-stepping, ZERO X=16m air walls, ZERO snow voids!
    """
    hf = compute_london_heightfield()
    qnx = HF_NX - 1
    mat_map = {
        "cobble": ("k1lon_m_ve_cobble", 6.0),
        "grass": ("k1lon_m_park_grass", 8.0),
        "earth": ("k1lon_m_park_earth", 6.0),
        "sidewalk": ("k1wash_m_sidewalk", 4.0),
    }

    all_meshes = []
    all_bodies = []
    prop_entries = []

    for cr in range(CHUNK_ROWS):
        iy0 = cr * CHUNK_QY
        iy1 = iy0 + CHUNK_QY
        cy = 0.5 * (iy0 + iy1) * HF_STEP
        for cc in range(CHUNK_COLS):
            ix0 = cc * CHUNK_QX
            ix1 = ix0 + CHUNK_QX
            cx = 0.5 * (ix0 + ix1) * HF_STEP

            tag = f"k1_lon_t_{cc}_{cr}"
            by_mat = {k: ArchMesh(tile_m=t) for k, (_, t) in mat_map.items()}
            col = ManifoldBodyBuilder()

            # Build local vertex grid for collision (shared vertices across quads -> super compact!)
            loc_nx = CHUNK_QX + 1
            loc_ny = CHUNK_QY + 1
            for ly in range(loc_ny):
                wy = (iy0 + ly) * HF_STEP
                for lx in range(loc_nx):
                    wx = (ix0 + lx) * HF_STEP
                    wz = hf.z[(iy0 + ly) * HF_NX + (ix0 + lx)]
                    col.verts.append((wx - cx, wy - cy, wz))

            for ly in range(CHUNK_QY):
                iy = iy0 + ly
                wy0 = iy * HF_STEP
                wy1 = (iy + 1) * HF_STEP
                for lx in range(CHUNK_QX):
                    ix = ix0 + lx
                    wx0 = ix * HF_STEP
                    wx1 = (ix + 1) * HF_STEP

                    z00 = hf.z[iy * HF_NX + ix]
                    z10 = hf.z[iy * HF_NX + ix + 1]
                    z01 = hf.z[(iy + 1) * HF_NX + ix]
                    z11 = hf.z[(iy + 1) * HF_NX + ix + 1]

                    p00 = (wx0 - cx, wy0 - cy, z00)
                    p10 = (wx1 - cx, wy0 - cy, z10)
                    p11 = (wx1 - cx, wy1 - cy, z11)
                    p01 = (wx0 - cx, wy1 - cy, z01)

                    mk = hf.mat[iy * qnx + ix]
                    _, tile = mat_map[mk]
                    by_mat[mk].add_quad_uv(
                        p00, p10, p11, p01,
                        (wx0 / tile, wy0 / tile),
                        (wx1 / tile, wy0 / tile),
                        (wx1 / tile, wy1 / tile),
                        (wx0 / tile, wy1 / tile),
                    )

                    # Exact 2-triangle collision surface (CCW from +Z, matches ArchMesh.add_quad_uv!)
                    v00 = ly * loc_nx + lx
                    v10 = v00 + 1
                    v01 = (ly + 1) * loc_nx + lx
                    v11 = v01 + 1
                    col.faces.append((v00, v10, v11))
                    col.faces.append((v00, v11, v01))

            # Emit non-empty material submeshes for this chunk (`tag`, `tag.1`, `tag.2`, ...)
            sub_idx = 0
            for mk, (mname, _) in mat_map.items():
                am = by_mat[mk]
                if not am.tris:
                    continue
                sname = tag if sub_idx == 0 else f"{tag}.{sub_idx}"
                all_meshes.append(am.to_raw(sname, mname))
                sub_idx += 1

            all_bodies.append(col.to_raw(f"bo_{tag}"))
            prop_entries.append((tag, tag, f"bo_{tag}"))

    print(
        f"  + Built London unified 680m x 560m 3D terrain: "
        f"{len(prop_entries)} chunks ({len(all_meshes)} submeshes, {len(all_bodies)} triangle collision bodies)"
    )
    return all_meshes, all_bodies, prop_entries


def build_london_whitehall_blvd():
    """
    Locally-centered 172m x 34m ceremonial Whitehall Grand Boulevard deck
    (`k1_london_whitehall_blvd` + `bo_k1_london_whitehall_blvd`), placed at (152.0, 192.0, 7.20):
      - Center marble carriageway (Y_local in [-7.2, +7.2], Z_local = +0.06m): `k1lon_m_marble`
      - Dual raised green lawn/flowerbed strips right along BOTH gas-lamp rows
        (Y_local in [-10.8, -7.2] and [+7.2, +10.8], Z_local = +0.18m with marble stone curbs!): `k1lon_m_park_grass`
      - Outer stone sidewalks (Y_local in [-16.0, -10.8] and [+10.8, +16.0], Z_local = +0.08m): `k1wash_m_sidewalk`
    """
    m_marble = ArchMesh(tile_m=3.5)
    m_grass = ArchMesh(tile_m=4.0)
    m_sw = ArchMesh(tile_m=3.5)
    col = ManifoldBodyBuilder()

    x0, x1 = -86.0, 86.0
    # 1. Center Marble Carriageway (-7.2 .. +7.2, Z=+0.06m) subdivided along X for clean vertex lighting
    nseg = 12
    dx = (x1 - x0) / nseg
    for i in range(nseg):
        xa, xb = x0 + i * dx, x0 + (i + 1) * dx
        m_marble.add_quad_uv(
            (xa, -7.2, 0.06), (xb, -7.2, 0.06), (xb, 7.2, 0.06), (xa, 7.2, 0.06),
            (xa / 3.5, -7.2 / 3.5), (xb / 3.5, -7.2 / 3.5), (xb / 3.5, 7.2 / 3.5), (xa / 3.5, 7.2 / 3.5),
        )
    # Gentle East/West entry apron ramps (2m long down to 0.0m)
    m_marble.add_quad_uv((x0 - 2.0, -7.2, 0.0), (x0, -7.2, 0.06), (x0, 7.2, 0.06), (x0 - 2.0, 7.2, 0.0),
                         (0.0, 0.0), (0.6, 0.0), (0.6, 4.1), (0.0, 4.1))
    m_marble.add_quad_uv((x1, -7.2, 0.06), (x1 + 2.0, -7.2, 0.0), (x1 + 2.0, 7.2, 0.0), (x1, 7.2, 0.06),
                         (0.0, 0.0), (0.6, 0.0), (0.6, 4.1), (0.0, 4.1))
    col.add_box(x0 - 2.0, x1 + 2.0, -7.2, 7.2, -0.30, 0.06)

    # 2. Dual Raised Green Lawn Strips along BOTH gas-lamp lines (-10.8..-7.2 and +7.2..+10.8, Z=+0.18m)
    #    with crisp marble curbing (height +0.04..+0.18m) and pedestrian crosswalk breaks every 34m!
    strip_spans = [(-84.0, -52.0), (-46.0, -14.0), (-8.0, 24.0), (30.0, 62.0), (68.0, 84.0)]
    for ya, yb in ((-10.8, -7.2), (7.2, 10.8)):
        for sx0, sx1 in strip_spans:
            # Green grass top (+0.18m)
            m_grass.add_quad_uv(
                (sx0, ya, 0.18), (sx1, ya, 0.18), (sx1, yb, 0.18), (sx0, yb, 0.18),
                (sx0 / 4.0, ya / 4.0), (sx1 / 4.0, ya / 4.0), (sx1 / 4.0, yb / 4.0), (sx0 / 4.0, yb / 4.0),
            )
            # Marble curb edging on all 4 sides of each planter island
            m_marble.add_quad_tiled((sx0, ya, 0.03), (sx1, ya, 0.03), (sx1, ya, 0.18), (sx0, ya, 0.18), tile=2.0)
            m_marble.add_quad_tiled((sx1, yb, 0.03), (sx0, yb, 0.03), (sx0, yb, 0.18), (sx1, yb, 0.18), tile=2.0)
            m_marble.add_quad_tiled((sx0, yb, 0.03), (sx0, ya, 0.03), (sx0, ya, 0.18), (sx0, yb, 0.18), tile=2.0)
            m_marble.add_quad_tiled((sx1, ya, 0.03), (sx1, yb, 0.03), (sx1, yb, 0.18), (sx1, ya, 0.18), tile=2.0)
            col.add_box(sx0, sx1, ya, yb, -0.20, 0.18)
        # Fill crosswalk gaps between planter islands with marble paving at Z=+0.06m
        for k in range(len(strip_spans) - 1):
            gx0, gx1 = strip_spans[k][1], strip_spans[k + 1][0]
            m_marble.add_quad_uv(
                (gx0, ya, 0.06), (gx1, ya, 0.06), (gx1, yb, 0.06), (gx0, yb, 0.06),
                (gx0 / 3.5, ya / 3.5), (gx1 / 3.5, ya / 3.5), (gx1 / 3.5, yb / 3.5), (gx0 / 3.5, yb / 3.5),
            )
            col.add_box(gx0, gx1, ya, yb, -0.20, 0.06)

    # 3. Outer Stone Sidewalks (-16.0..-10.8 and +10.8..+16.0, Z=+0.08m)
    for ya, yb in ((-16.0, -10.8), (10.8, 16.0)):
        for i in range(nseg):
            xa, xb = x0 + i * dx, x0 + (i + 1) * dx
            m_sw.add_quad_uv(
                (xa, ya, 0.08), (xb, ya, 0.08), (xb, yb, 0.08), (xa, yb, 0.08),
                (xa / 3.5, ya / 3.5), (xb / 3.5, ya / 3.5), (xb / 3.5, yb / 3.5), (xa / 3.5, yb / 3.5),
            )
        col.add_box(x0, x1, ya, yb, -0.25, 0.08)

    print("  + Built Whitehall Ceremonial Marble Boulevard + Dual Curbed Green Strips (172m x 34m)")
    return [
        m_marble.to_raw("k1_london_whitehall_blvd", "k1lon_m_marble"),
        m_grass.to_raw("k1_london_whitehall_blvd.1", "k1lon_m_park_grass"),
        m_sw.to_raw("k1_london_whitehall_blvd.2", "k1wash_m_sidewalk"),
    ], col.to_raw("bo_k1_london_whitehall_blvd")


def main():
    print("[K1 3-City Rework Asset Packer] Indexing loaded SnS_remake + CommonRes...")
    loaded_brfs = get_loaded_brf_basenames()
    existing_meshes, existing_bodies = bnp.index_source_brfs([WB_RES, RES_DIR])
    existing_mats = parse_all_materials([WB_RES, RES_DIR])

    for k in list(existing_meshes.keys()):
        fn = existing_meshes[k][0].name
        if fn in OUR_REWORK_BRFS or fn.lower() not in loaded_brfs:
            del existing_meshes[k]
    for k in list(existing_bodies.keys()):
        fn = existing_bodies[k][0].name
        if fn in OUR_REWORK_BRFS or fn.lower() not in loaded_brfs:
            del existing_bodies[k]
    existing_mats_lower = {
        k.lower(): k
        for k in existing_mats
        if not k.lower().startswith(("k1nwe_", "k1bnwr_", "k1wash_", "k1lon_", "k1gog_", "k1rw_"))
    }

    # Existing compiled SnS props minus k1_collegium_rework_props.py (idempotent)
    existing_props_lower = {
        l.split()[0].lower()
        for l in open(SNS_DIR / "scene_props.txt", encoding="utf-8", errors="ignore")
        if l.startswith("spr_")
    }
    rework_py = SNS_DIR / "module_system" / "k1_collegium_rework_props.py"
    if rework_py.is_file():
        ns = {}
        try:
            exec(rework_py.read_text(encoding="utf-8"), ns)
            for row in ns.get("K1_COLLEGIUM_REWORK_PROPS", []):
                existing_props_lower.discard(("spr_" + row[0]).lower())
        except Exception:
            pass

    registered = {}

    def gather(mod_dir: pathlib.Path, needed_sprs: set):
        sp_map = load_scene_props_txt(mod_dir)
        specs = []
        for raw in sorted(needed_sprs):
            low = raw.lower()
            if low in existing_props_lower:
                continue
            no_spr = low[4:] if low.startswith("spr_") else low
            if no_spr in registered:
                continue
            entry = sp_map.get(low)
            if not entry:
                print(f"  ! WARN: {raw} missing in {mod_dir.name}/scene_props.txt")
                continue
            orig_spr, _, mname, bname = entry
            pid = orig_spr[4:] if orig_spr.startswith("spr_") else orig_spr
            registered[no_spr] = (pid, 0, mname, bname)
            specs.append((pid, 0, mname, bname))
        return specs

    # 1. NWE Champs-Elysees props
    _, _, nwe_objs, _ = sco_inspect.parse_sco(str(NWE_DIR / "SceneObj" / "scn_mp_champs_elysees.sco"))
    nwe_needed = {o[3] if o[3].lower().startswith("spr_") else ("spr_" + o[3]) for o in nwe_objs if o[0] == 0 and o[3]}
    nwe_specs = gather(NWE_DIR, nwe_needed)

    # 2. BNW missing 3 London West End props
    bnw_needed = {
        "spr_napo_english_horseguards",
        "spr_telegraphline2",
        "spr_napo_bridge_mid",
    }
    bnw_specs = gather(BNW_DIR, bnw_needed)

    # Custom post-hook on k1_bnw_rework to emit Washington road/sidewalk/water materials
    def bnw_wash_mats_post(m_idx, b_idx, tex_recs, mat_recs, mesh_recs, body_recs, resolve_mat, existing_meshes):
        bnw_tex_dirs = [BNW_DIR / "Textures", VE_DIR / "Textures", TEX_DIR, WB_TEX]

        def copy_wash_tex(src_stem: str, new_stem: str) -> str:
            p = find_dds_file(src_stem, bnw_tex_dirs)
            if p is None:
                return "none"
            dst = TEX_DIR / f"{new_stem}.dds"
            if not dst.is_file() or dst.stat().st_size != p.stat().st_size:
                shutil.copy2(p, dst)
            tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
            return new_stem

        d_road = copy_wash_tex("tile_cobblestone", "k1wash_cobblestone")
        n_road = copy_wash_tex("tile_cobblestone_n", "k1wash_cobblestone_n")
        d_sw = copy_wash_tex("tile_sidewalk_euro", "k1wash_sidewalk")
        n_sw = copy_wash_tex("tile_sidewalk_euro_n", "k1wash_sidewalk_n")
        d_ve_cob = copy_wash_tex("ground_village", "k1lon_ve_cobble")
        d_park_g = copy_wash_tex("plain", "k1lon_park_grass")
        d_park_e = copy_wash_tex("ground_earth", "k1lon_park_earth")
        d_marble = copy_wash_tex("marble_tiled", "k1lon_marble")
        n_marble = copy_wash_tex("marble_tiled_bp", "k1lon_marble_n")

        # Generate dark Thames water texture (128x128 subtle rippled teal-slate)
        w_im = Image.new("RGBA", (128, 128), (32, 54, 62, 255))
        wp = w_im.load()
        for y in range(128):
            for x in range(128):
                wave = int(9 * math.sin(x * 0.25 + math.sin(y * 0.15) * 2.0) + 6 * math.cos(y * 0.35))
                wp[x, y] = (
                    max(0, min(255, 32 + wave)),
                    max(0, min(255, 56 + wave)),
                    max(0, min(255, 66 + wave)),
                    255,
                )
        save_pil_as_dds_dxt5(w_im, TEX_DIR / "k1wash_thames_water.dds")
        tex_recs["k1wash_thames_water"] = make_tex_raw("k1wash_thames_water.dds")

        tail16 = b"\x00\x00\x00\x00\x00\x00\x80?\x00\x00\x80?\x00\x00\x80?"
        for mname, sh, d1, bp in [
            ("k1wash_m_road", "standart_shader_bump_nospec" if n_road != "none" else "standart_shader_nobump_nospec", d_road, n_road),
            ("k1wash_m_sidewalk", "standart_shader_bump_nospec" if n_sw != "none" else "standart_shader_nobump_nospec", d_sw, n_sw),
            ("k1wash_m_water", "standart_shader_nobump_nospec", "k1wash_thames_water", "none"),
            ("k1lon_m_ve_cobble", "standart_shader_nobump_nospec", d_ve_cob, "none"),
            ("k1lon_m_park_grass", "standart_shader_nobump_nospec", d_park_g, "none"),
            ("k1lon_m_park_earth", "standart_shader_nobump_nospec", d_park_e, "none"),
            ("k1lon_m_marble", "standart_shader_bump_nospec" if n_marble != "none" else "standart_shader_nobump_nospec", d_marble, n_marble),
        ]:
            mat_recs[mname] = (
                pack_tag(mname)
                + struct.pack("<I", 0)
                + pack_tag(sh)
                + pack_tag(d1)
                + pack_tag("none")
                + pack_tag(bp)
                + pack_tag("none")
                + pack_tag("none")
                + tail16
            )
            print(f"  + Washington/Thames Mat {mname}: d1={d1}, bp={bp}, sh={sh}")

    created_packs = []
    if pack_donor_bundle(
        "k1_nwe_paris", "k1nwe", NWE_DIR, nwe_specs, [],
        existing_meshes, existing_bodies, existing_mats_lower,
    ):
        created_packs.append("k1_nwe_paris")
    for pid, fl, mname, bname in nwe_specs:
        registered[pid.lower()] = (pid, fl, mname, bname)

    if pack_donor_bundle(
        "k1_bnw_rework", "k1bnwr", BNW_DIR, bnw_specs, [],
        existing_meshes, existing_bodies, existing_mats_lower,
        custom_post_fn=bnw_wash_mats_post,
    ):
        created_packs.append("k1_bnw_rework")
    for pid, fl, mname, bname in bnw_specs:
        registered[pid.lower()] = (pid, fl, mname, bname)

    # 2b. GangsOfGlasgow Remastered Building Site scaffolding props (`k1_gog_const_{mat,geo}.brf`)
    #     Force dedicated `k1gog_m_*` materials so GOG's bright green-tarp scaffolding (`appartment20.dds`)
    #     is NOT shadowed by SnS_remake's older dark `appartment20b.dds` material!
    gog_specs = [
        ("k1gog_appartment20", 0, "appartment20", "bo_k1gog_scaff_wall"),
        ("k1gog_appartment21", 0, "appartment21", "bo_k1gog_scaff_wall"),
        ("k1gog_appartment23", 0, "appartment23", "bo_k1gog_scaff_wall"),
        ("k1gog_appartment26", 0, "appartment26", "bo_k1gog_scaff_wall"),
        ("k1gog_apptrails",    0, "apptrails",    "0"),
    ]
    gog_existing_mats = {k: v for k, v in existing_mats_lower.items() if "appartment" not in k}
    if GOG_DIR.is_dir() and pack_donor_bundle(
        "k1_gog_const", "k1gog", GOG_DIR, gog_specs, [],
        existing_meshes, existing_bodies, gog_existing_mats,
    ):
        created_packs.append("k1_gog_const")
    for pid, fl, mname, bname in gog_specs:
        registered[pid.lower()] = (pid, fl, mname, bname)

    # 2c. The Red Wars 1.6 Rework Grand Railway Station props (`k1_rw_station_{mat,geo}.brf`)
    rw_specs = [
        ("k1rw_station_new",      0, "rw_station_new",   "rw_station_new_col"),
        ("k1rw_station_platform", 0, "station_platform", "station_platform_col"),
        ("k1rw_loco",             0, "loco",             "loco_col"),
        ("k1rw_rail_20",          0, "rail_20",          "raild_20_col"),
        ("k1rw_tunnel",           0, "rw_tunnel",        "rw_tunnel"),
    ]
    if RW_DIR.is_dir() and pack_donor_bundle(
        "k1_rw_station", "k1rw", RW_DIR, rw_specs, [],
        existing_meshes, existing_bodies, existing_mats_lower,
    ):
        created_packs.append("k1_rw_station")
    for pid, fl, mname, bname in rw_specs:
        registered[pid.lower()] = (pid, fl, mname, bname)

    # 3. Build custom procedural 3D ground/road/sidewalk/deck meshes + manifold collision bodies
    print("\n=== Building procedural 3D terrain/road/sidewalk/deck BRF ===")
    road_m, road_b, sw_m, sw_b = build_nyc_ground_meshes()
    lon_ms, lon_b = build_london_west_deck()
    par_ms, par_b = build_paris_metro_deck()
    pfl_m, pfl_b = build_paris_city_floor()
    lon_t_ms, lon_t_bs, lon_t_props = build_london_metro_terrain_chunks()
    wh_ms, wh_b = build_london_whitehall_blvd()

    # Exact solid manifold collision box for GOG scaffolding building facades (X=[-17.03,17.29], Y=[-1.62,1.70], Z=[-1.98,15.34])
    scaff_col = ManifoldBodyBuilder()
    scaff_col.add_box(-17.03, 17.29, -1.62, 1.70, -1.98, 15.34)
    scaff_b = scaff_col.to_raw("bo_k1gog_scaff_wall")

    overlay_meshes = [road_m, sw_m] + lon_ms + par_ms + [pfl_m] + lon_t_ms + wh_ms
    overlay_bodies = [road_b, sw_b, lon_b, par_b, pfl_b] + lon_t_bs + [wh_b, scaff_b]
    overlay_brf = RES_DIR / "k1_ground_overlays_geo.brf"
    write_full_brf(overlay_brf, [("mesh", overlay_meshes), ("body", overlay_bodies)])
    print(f"  -> {overlay_brf.name}: {len(overlay_meshes)} submeshes, {len(overlay_bodies)} collision bodies")
    existing_bodies["bo_k1gog_scaff_wall"] = (overlay_brf, "bo_k1gog_scaff_wall")

    for pname, mname, bname in [
        ("k1_nyc_wash_road", "k1_nyc_wash_road", "bo_k1_nyc_wash_road"),
        ("k1_nyc_wash_sidewalk", "k1_nyc_wash_sidewalk", "bo_k1_nyc_wash_sidewalk"),
        ("k1_london_west_deck", "k1_london_west_deck", "bo_k1_london_west_deck"),
        ("k1_paris_metro_deck", "k1_paris_metro_deck", "bo_k1_paris_metro_deck"),
        ("k1_paris_city_floor", "k1_paris_city_floor", "bo_k1_paris_city_floor"),
        ("k1_london_whitehall_blvd", "k1_london_whitehall_blvd", "bo_k1_london_whitehall_blvd"),
    ] + lon_t_props:
        registered[pname] = (pname, 0, mname, bname)
        existing_meshes[mname.lower()] = (overlay_brf, mname)
        existing_bodies[bname.lower()] = (overlay_brf, bname)

    # Write module_system/k1_collegium_rework_props.py
    lines = [
        "# -*- coding: utf-8 -*-",
        "# Auto-generated by tools/pack_k1_rework_assets.py",
        "# NWE Champs-Elysees + BNW West End + Procedural Washington/London/Paris Ground Meshes",
        "",
        "K1_COLLEGIUM_REWORK_PROPS = [",
    ]
    for key in sorted(registered.keys()):
        pid, fl, mname, bname = registered[key]
        if bname != "0" and bname.lower() not in existing_bodies:
            bname = "0"
        if mname != "0" and mname.lower() not in existing_meshes:
            print(f"  ! WARN: Prop {pid} mesh {mname!r} missing -> '0'")
            mname = "0"
        lines.append(f'    ("{pid}", {fl}, "{mname}", "{bname}", []),')
    lines.append("]")
    lines.append("")
    rework_py.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {rework_py} ({len(registered)} scene props).")

    # Update module.ini strictly _mat before _geo (and k1_bnw_rework_mat before k1_ground_overlays_geo!)
    ini_path = SNS_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    ordered_res = []
    for pstem in created_packs:
        ordered_res.append(f"{pstem}_mat")
        ordered_res.append(f"{pstem}_geo")
    ordered_res.append("k1_ground_overlays_geo")
    changed = False
    for r in ordered_res:
        line_str = f"load_mod_resource = {r}"
        if line_str not in ini_txt:
            ini_txt = ini_txt.rstrip() + f"\n{line_str}\n"
            changed = True
    if changed:
        ini_path.write_text(ini_txt, encoding="utf-8")
        print(f"Updated module.ini cleanly with: {ordered_res}")


if __name__ == "__main__":
    main()
