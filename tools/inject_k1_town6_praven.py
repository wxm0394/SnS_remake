#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K1 Collegium Town 6 (Praven / 帕拉汶) Scene Injector (v3 - Seamless Shifted VE London + West End + NW Garden Context)
=======================================================================================================================
Architecture:
  - Canvas: 1020m x 1020m (`0x0000000730000000000fffff000000008000000000000000`, `water_level = -0.5`,
    `outer_terrain_steam`) with engine procedural terrain sunk to -85m via 205x205 `ground_elevation` ->
    ZERO X=16m engine air wall, ZERO white outer-terrain snow edges, and ONE unbroken animated
    Warband water plane at Z=-0.5m filling BOTH VE London's Thames canyon AND the new West End river!
  - Ground: 20 locally-centered 136m x 140m 3D heightfield chunks (`spr_k1_lon_t_0_0`..`spr_k1_lon_t_4_3`)
    with exact 2-pass RBF reconstructed VE London topography (median error 5cm!), exact VE ground_paint
    surface materials (`k1lon_m_ve_cobble`, `k1lon_m_park_grass`, `k1lon_m_park_earth`, `k1wash_m_sidewalk`),
    and exact 1:1 triangle-manifold collision bodies.
  - VE London Core shifted (+240m East, +80m North) -> X in [240..616], Y in [80..460]:
      100% authentic VE London streets, bridges, plazas, buildings, and NW Public Garden preserved!
      Strips VE's 2 floating out-of-bounds western facade props (X_ve < -15) & opens a North Park Gate.
  - Thames River Mouth Transition (`X in [160..244]`):
      C1-continuous cubic Hermite river channel curving smoothly from VE's exact mouth (X=240, Y=98,
      slope +0.25, width 24m) into the West End channel (X<=160, Y=84, width 28m) lined with curved
      stone quay parapets, Victorian gas lamps, benches, and riverside wharf props.
  - BNW West End (`X in [48..236], Y in [20..268]`):
      North Embankment Promenade, Westminster Extension Bridge #4 (X=130, spanning Y=64..104),
      Whitehall Grand Avenue (aligned with VE's west street mouth at Y=192) & Whitehall Civic Core
      (Horse Guards closing West terminus, Banqueting House, No. 10 & No. 12, City Hall),
      High Street Retail Row, and South Bank Industrial Quarter (brick factories & dock warehouses).
  - NW Public Garden Exterior Municipal Enclosure (`X in [176..445], Y in [274..486]`):
      West Parkside wrought-iron fence (with 2 wide open entrances) + paved West Promenade + setback
      Bloomsbury Victorian terrace row; North Parkside Crescent avenue + gas lamps/trees/benches +
      setback Kensington Victorian terrace row replacing the abrupt white wasteland with authentic
      urban edge hierarchy while letting `outer_terrain_steam` skyline spires rise behind the roofs!
  - Contiguous Merged AI Mesh: shifts VE London's full 3,183-vertex AI Mesh (+240, +80) and appends
    a connected West End + Bridge #4 + Parkside Crescent AI Mesh grid.
  - Complete Verified EPs & Passages: preserves VE's Passages (0, 2, 4, 7), adds Store (v2=5, v1=0)
    & Arena (v2=6, v1=50 per SOP!) and missing EPs (5, 6, 9) + West End walker EPs (41..44) at exact
    heightfield Z.
  - All 7 sub-scenes (`castle`, `tavern`, `store`, `arena`, `prison`, `walls`, `alley`) deployed from VE London.
"""

import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _k1_london_terrain import (
    CHUNK_COLS,
    CHUNK_QX,
    CHUNK_QY,
    CHUNK_ROWS,
    HF_STEP,
    LONDON_DX,
    LONDON_DY,
    compute_london_heightfield,
    thames_west_channel,
)
from _k1_scene_helpers import (
    GAME_DIR,
    ID_PROPS_PATH,
    LAB_SCO_DIR,
    deploy_direct_pair,
    ensure_alley_eps,
    get_pos,
    load_id_map,
    make_ep_obj,
    make_passage_obj,
    make_prop_obj,
)
from inject_k1_town4_suno import build_sunk_ground_paint
from inject_tihr_carrier import AIMeshBuilder

VE_SCO_DIR = os.path.join(GAME_DIR, "Modules", "Victorian Era 0.7", "SceneObj")

SCO_PAIRS = [
    ("town_6_center", "town_18_center"),
    ("town_6_castle", "town_18_castle"),
    ("town_6_tavern", "town_18_tavern"),
    ("town_6_store", "town_18_store"),
    ("town_6_arena", "town_18_arena"),
    ("town_6_prison", "town_18_prison"),
    ("town_6_walls", "town_18_walls"),
    ("town_6_alley", "town_18_alley"),
]


def shift_obj_xy(obj, dx: float, dy: float, dz: float = 0.0):
    """Translate any SCO object (ot=0,1,4,5) rigidly by (dx, dy, dz)."""
    em = obj[2]
    ox, oy, oz = struct.unpack_from("<3f", em, 40)
    new_em = em[:40] + struct.pack("<3f", float(ox + dx), float(oy + dy), float(oz + dz))
    out = list(obj)
    out[2] = new_em
    return out


def parse_and_merge_aimesh(ve_tail: bytes, dx: float, dy: float, extra_ai: AIMeshBuilder) -> bytes:
    """
    Parse VE London's native AI mesh from `ve_tail`, shift all vertices by (+dx, +dy, 0),
    and merge `extra_ai` (verts, edges, faces with rebased indices) into one valid Warband AI mesh!
    """
    ai_sz = struct.unpack_from("<I", ve_tail, 0)[0]
    ai = ve_tail[4 : 4 + ai_sz]
    p = 0

    nv = struct.unpack_from("<I", ai, p)[0]
    p += 4
    verts = []
    for _ in range(nv):
        x, y, z = struct.unpack_from("<3f", ai, p)
        p += 12
        verts.append((x + dx, y + dy, z))

    ne = struct.unpack_from("<I", ai, p)[0]
    p += 4
    edges = []
    for _ in range(ne):
        e = struct.unpack_from("<5I", ai, p)
        p += 20
        edges.append(e)

    nf = struct.unpack_from("<I", ai, p)[0]
    p += 4
    faces = []
    for _ in range(nf):
        n = struct.unpack_from("<I", ai, p)[0]
        p += 4
        vs = struct.unpack_from(f"<{n}I", ai, p)
        p += 4 * n
        es = struct.unpack_from(f"<{n}I", ai, p)
        p += 4 * n
        f_unk, f_extra = struct.unpack_from("<2I", ai, p)
        p += 8
        faces.append((n, vs, es, f_unk, f_extra))

    # Append extra_ai with rebased indices
    v_off = len(verts)
    e_off = len(edges)
    verts.extend(extra_ai.verts)
    for e_unk, v0, v1, f0, f1 in extra_ai.edges:
        edges.append((e_unk, v0 + v_off, v1 + v_off, f0, f1))
    for n, vs, es, f_unk, f_extra in extra_ai.faces:
        faces.append((
            n,
            tuple(v + v_off for v in vs),
            tuple(e + e_off for e in es),
            f_unk,
            f_extra,
        ))

    out = bytearray()
    out.extend(struct.pack("<I", len(verts)))
    for x, y, z in verts:
        out.extend(struct.pack("<3f", float(x), float(y), float(z)))
    out.extend(struct.pack("<I", len(edges)))
    for e in edges:
        out.extend(struct.pack("<5I", *e))
    out.extend(struct.pack("<I", len(faces)))
    for n, vs, es, f_unk, f_extra in faces:
        out.extend(struct.pack("<I", n))
        out.extend(struct.pack(f"<{n}I", *vs))
        out.extend(struct.pack(f"<{n}I", *es))
        out.extend(struct.pack("<2I", f_unk, f_extra))
    return bytes(out)


def build_west_and_parkside_aimesh(hf) -> AIMeshBuilder:
    """
    Build a walkable AI Mesh covering the entire BNW West End (North & South banks, excluding
    deep Thames water), Westminster Extension Bridge #4, and Parkside West/North Promenades,
    meeting VE London's shifted western AI mesh border at X=256!
    """
    ai = AIMeshBuilder()

    # 1. West End North Bank + Whitehall + Parkside West Promenade (X in [56..260], Y in [112..468])
    step = 12.0
    xs_w = [56.0 + i * step for i in range(18)]   # 56 .. 260 (overlaps VE west AI edge at X=256!)
    ys_n = [108.0 + j * step for j in range(31)]  # 108 .. 468
    for j in range(len(ys_n) - 1):
        y0, y1 = ys_n[j], ys_n[j + 1]
        for i in range(len(xs_w) - 1):
            x0, x1 = xs_w[i], xs_w[i + 1]
            # Skip quads dipping into the Thames River channel
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            zs = [hf.sample(px, py) for px, py in pts]
            if min(zs) < 2.5:
                continue
            ai.add_quad(
                (x0, y0, zs[0] + 0.15),
                (x1, y0, zs[1] + 0.15),
                (x1, y1, zs[2] + 0.15),
                (x0, y1, zs[3] + 0.15),
            )

    # 2. West End South Bank Industrial Quarter (X in [56..260], Y in [24..72])
    ys_s = [24.0 + j * step for j in range(5)]  # 24 .. 72
    for j in range(len(ys_s) - 1):
        y0, y1 = ys_s[j], ys_s[j + 1]
        for i in range(len(xs_w) - 1):
            x0, x1 = xs_w[i], xs_w[i + 1]
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            zs = [hf.sample(px, py) for px, py in pts]
            if min(zs) < 2.5:
                continue
            ai.add_quad(
                (x0, y0, zs[0] + 0.15),
                (x1, y0, zs[1] + 0.15),
                (x1, y1, zs[2] + 0.15),
                (x0, y1, zs[3] + 0.15),
            )

    # 3. Westminster Extension Bridge #4 walkable AI strip (X in [126..134], Y in [60..112])
    bridge_ys = [60.0, 68.0, 76.0, 84.0, 92.0, 100.0, 112.0]
    for j in range(len(bridge_ys) - 1):
        y0, y1 = bridge_ys[j], bridge_ys[j + 1]
        z0 = 6.65 + 0.55 * max(0.0, min(1.0, (y0 - 60.0) / 52.0))
        z1 = 6.65 + 0.55 * max(0.0, min(1.0, (y1 - 60.0) / 52.0))
        ai.add_quad((126.0, y0, z0), (134.0, y0, z0), (134.0, y1, z1), (126.0, y1, z1))

    # 4. Parkside North Crescent Avenue (X in [248..440], Y in [432..468])
    xs_nc = [248.0 + i * 16.0 for i in range(13)]  # 248 .. 440
    ys_nc = [432.0, 444.0, 456.0, 468.0]
    for j in range(len(ys_nc) - 1):
        y0, y1 = ys_nc[j], ys_nc[j + 1]
        for i in range(len(xs_nc) - 1):
            x0, x1 = xs_nc[i], xs_nc[i + 1]
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            zs = [hf.sample(px, py) for px, py in pts]
            ai.add_quad(
                (x0, y0, zs[0] + 0.15),
                (x1, y0, zs[1] + 0.15),
                (x1, y1, zs[2] + 0.15),
                (x0, y1, zs[3] + 0.15),
            )

    return ai


def expand_london_westward(dst_scn, out_objs, tail, ver, props_lower):
    """
    Shift VE London (+240, +80) onto a 1020m x 1020m air-wall-free canvas, lay the 20 unified
    3D London terrain chunks, connect the curved Thames River mouth & West End, enclose the NW
    Public Garden with Parkside West & North Victorian terrace neighborhoods, and rebuild AI Mesh!
    """
    if dst_scn == "town_6_center":
        hf = compute_london_heightfield()

        # 0. Filter & shift all native VE London objects by (+240, +80)
        shifted = []
        ve_dropped = 0
        for obj in out_objs:
            ot = obj[0]
            vx, vy, vz = get_pos(obj)
            if ot == 0:
                nm = obj[3].lower()
                # Drop VE's 2 old out-of-bounds western facade blockers (X_ve = -27.7, -34.0)
                if vx < -15.0:
                    ve_dropped += 1
                    continue
                # Open a welcoming North Park Gate in VE's northern park fence around X_ve in [40..50], Y_ve ~ 358
                if "fenceb" in nm and 354.0 <= vy <= 363.0 and 38.0 <= vx <= 52.0:
                    ve_dropped += 1
                    continue
            shifted.append(shift_obj_xy(obj, LONDON_DX, LONDON_DY, 0.0))

        added = []

        # 1. Place all 20 locally-centered 3D unified London terrain chunks (`spr_k1_lon_t_{c}_{r}`)
        for cr in range(CHUNK_ROWS):
            cy = 0.5 * (cr * CHUNK_QY + (cr + 1) * CHUNK_QY) * HF_STEP
            for cc in range(CHUNK_COLS):
                cx = 0.5 * (cc * CHUNK_QX + (cc + 1) * CHUNK_QX) * HF_STEP
                added.append(
                    make_prop_obj(props_lower, f"spr_k1_lon_t_{cc}_{cr}", cx, cy, 0.0, yaw_deg=0.0, ver=ver)
                )

        def P(sp: str, x: float, y: float, dz: float = 0.0, yaw: float = 0.0, sc=(1.0, 1.0, 1.0)):
            return make_prop_obj(props_lower, sp, x, y, hf.sample(x, y) + dz, yaw_deg=yaw, scale=sc, ver=ver)

        # 2. Curved Thames River Mouth Wharf / Quay Transition (X = 164 .. 244)
        #    Follows exact C1-continuous river centerline `thames_west_channel(x)` on BOTH banks!
        #    (ZERO benches on the new Thames riverside; clean bollards + gas lamps on North, work barriers on South!)
        for qx in range(164, 245, 8):
            yc, hw = thames_west_channel(float(qx))
            yc_next, _ = thames_west_channel(float(qx + 4))
            tangent_deg = math.degrees(math.atan2(yc_next - yc, 4.0))
            # North quay stone bollards & lamps
            ny = yc + hw + 6.8
            added.append(P("spr_napo_streetbarrier", float(qx), ny, 0.05, yaw=tangent_deg))
            if qx % 16 == 4:
                added.append(P("spr_eu_street_lamp", float(qx), ny + 1.5, 0.0, yaw=tangent_deg + 90.0))
            # South construction quay barriers & timber/barrels
            sy = yc - hw - 6.8
            added.append(P("spr_napo_streetbarrier", float(qx), sy, 0.05, yaw=tangent_deg))
            if qx % 24 == 12:
                added.append(P("spr_eu_street_lamp", float(qx), sy - 1.5, 0.0, yaw=tangent_deg - 90.0))
                added.append(P("spr_barrel", float(qx + 3.0), sy - 3.0, 0.0, yaw=0.0))
                added.append(P("spr_box_a", float(qx + 4.5), sy - 3.2, 0.0, yaw=18.0))

        # 3. Straight West End North & South Embankments (X = 62 .. 158, Y_river = 84, hw = 14)
        #    Removed protruding `spr_napo_sidewalk_straight` slabs & ALL riverside benches -> clean stone quay!
        for rx in range(62, 159, 16):
            if abs(rx - 130) < 12:
                continue  # Leave clean approach for Bridge #4 at X=130!
            # North Embankment (Y ~ 105..112, Z = 7.20): bollards + gas lamps only
            added.append(P("spr_napo_streetbarrier", float(rx), 105.5, 0.05, yaw=0.0))
            added.append(P("spr_napo_streetbarrier", float(rx + 8.0), 105.5, 0.05, yaw=0.0))
            added.append(P("spr_eu_street_lamp", float(rx), 107.2, 0.0, yaw=90.0))
            # South Construction Embankment (Y ~ 60..63, Z = 6.50): wooden work fences + bollards + site lamps
            added.append(P("spr_napo_streetbarrier", float(rx), 62.5, 0.05, yaw=0.0))
            added.append(P("spr_crude_fence_small", float(rx + 8.0), 61.5, 0.0, yaw=0.0))
            added.append(P("spr_eu_street_lamp", float(rx), 60.8, 0.0, yaw=270.0))

        # 4. Westminster Extension Bridge #4 at X = 130.0 (spanning Y = 62 .. 104 over Y_river = 84!)
        #    NOTE: `bridge_modular_a/b` long axis is LOCAL +X (verified against VE Bridge #3 yaw=+96/-83 deg!),
        #    deck surface sits at +1.09m above pivot! Using yaw=+90/-90 deg + scale=(1.0, 1.55, 1.0) -> 4.6m wide
        #    smoothly rideable Victorian arched stone bridge flush with North (7.20m) & South (6.50m) banks!
        br_sc = (1.0, 1.55, 1.0)
        # Note: make_prop_obj stores (cos,-sin; sin,cos) so yaw_deg=-90 matches VE Bridge #3 South/Mid (+96 deg)
        # and yaw_deg=+90 matches VE Bridge #3 North abutment (-83 deg), putting both ramps facing outward onto banks!
        added.append(make_prop_obj(props_lower, "spr_bridge_modular_b", 130.0, 62.5, 5.75, yaw_deg=-90.0, scale=br_sc, ver=ver))
        for by in (71.0, 76.7, 82.4, 88.1, 93.8):
            added.append(make_prop_obj(props_lower, "spr_bridge_modular_a", 130.0, by, 6.05, yaw_deg=-90.0, scale=br_sc, ver=ver))
        added.append(make_prop_obj(props_lower, "spr_bridge_modular_b", 130.0, 102.5, 6.12, yaw_deg=90.0, scale=br_sc, ver=ver))
        for by in (69.5, 82.4, 95.5):
            added.append(make_prop_obj(props_lower, "spr_eu_street_lamp", 127.7, by, 7.55, yaw_deg=0.0, ver=ver))
            added.append(make_prop_obj(props_lower, "spr_eu_street_lamp", 132.3, by, 7.55, yaw_deg=180.0, ver=ver))

        # 5. Whitehall Grand Avenue (Star 41/42 Area: Y = 192.0, X = 66 .. 238)
        #    Center Marble Boulevard + Dual Raised Curbed Green Lawn Strips along BOTH gas-lamp lines!
        added.append(
            make_prop_obj(props_lower, "spr_k1_london_whitehall_blvd", 152.0, 192.0, 7.20, yaw_deg=0.0, ver=ver)
        )
        # Gas lamps & manicured flowerbeds/shrubs planted neatly along both raised green strips (Y=183.0 & Y=201.0, Z=7.38)
        for rx in (74.0, 92.0, 114.0, 132.0, 152.0, 170.0, 190.0, 208.0, 228.0):
            added.append(make_prop_obj(props_lower, "spr_eu_street_lamp", rx, 201.0, 7.38, yaw_deg=270.0, ver=ver))
            added.append(make_prop_obj(props_lower, "spr_eu_street_lamp", rx, 183.0, 7.38, yaw_deg=90.0, ver=ver))
            # Ornamental shrubs & flowers flanking each lamp inside the raised green turf islands
            if abs(rx - 103.0) > 6.0 and abs(rx - 141.0) > 6.0 and abs(rx - 179.0) > 6.0 and abs(rx - 217.0) > 6.0:
                added.append(make_prop_obj(props_lower, "spr_int_bushpersicum1", rx + 4.5, 201.0, 7.38, yaw_deg=float((rx * 13) % 360), scale=(0.55, 0.55, 0.55), ver=ver))
                added.append(make_prop_obj(props_lower, "spr_int_bushpersicum1", rx - 4.5, 183.0, 7.38, yaw_deg=float((rx * 19) % 360), scale=(0.55, 0.55, 0.55), ver=ver))
                added.append(make_prop_obj(props_lower, "spr_flora_flower1_1", rx - 3.0, 201.0, 7.38, yaw_deg=0.0, ver=ver))
                added.append(make_prop_obj(props_lower, "spr_flora_flower2_1", rx + 3.0, 183.0, 7.38, yaw_deg=45.0, ver=ver))
        for tx in (78.0, 118.0, 158.0, 198.0):
            added.append(P("spr_telegraphline1", tx, 205.5, 0.0, yaw=90.0))
        added.append(P("spr_telegraphline2", 228.0, 205.5, 0.0, yaw=90.0))

        # 6. Whitehall Civic Core (South side of Whitehall Ave, Y = 152, facing North + West terminus arch!)
        civic_specs = [
            ("spr_napo_english_horseguards",  54.0, 192.0,  90.0),  # Monumental western closing facade!
            ("spr_napo_english_banqueting",   86.0, 152.0,   0.0),
            ("spr_napo_english_number10",    122.0, 152.0,   0.0),
            ("spr_napo_english_number12",    158.0, 152.0,   0.0),
            ("spr_napo_city_cityhall2",      194.0, 152.0,   0.0),
        ]
        for sp, x, y, yaw in civic_specs:
            added.append(P(sp, x, y, 0.0, yaw=yaw))

        # 7. High Street Retail Block (North side of Whitehall Ave, Y = 228, facing South)
        #    Leaves open carriage corridor Y in [248..272] connecting VE's Street Mouth #2 straight West to the Railway Station!
        retail_specs = [
            ("spr_napo_english_house",   76.0, 228.0, 180.0),
            ("spr_napo_english_shop2",   98.0, 228.0, 180.0),
            ("spr_napo_english_shop3",  120.0, 228.0, 180.0),
            ("spr_napo_english_shop4",  142.0, 228.0, 180.0),
            ("spr_napo_english_house2", 164.0, 228.0, 180.0),
            ("spr_napo_english_shop6",  186.0, 228.0, 180.0),
            ("spr_napo_english_shop7",  208.0, 228.0, 180.0),
        ]
        for sp, x, y, yaw in retail_specs:
            added.append(P(sp, x, y, 0.0, yaw=yaw))

        # 8. SOUTHWEST THAMES SOUTH BANK — ACTIVE CONSTRUCTION SITE (`GangsOfGlasgow Remastered` Building Site!)
        #    Replaces residential houses with towering green-tarp steel scaffolding facades (`spr_k1gog_appartment20`),
        #    unfinished shells (`21/23/26`), elevated scaffolding catwalks, ramps, ladders, sheds, wheelbarrows & rubble!
        const_facades = [
            # West Scaffolding Complex (X ~ 56..114, Y ~ 20..50): U-shaped under-construction block!
            ("spr_k1gog_appartment20",  84.0, 44.0,   0.0, (0.85, 1.0, 0.88)),  # River-facing green scaffolding front
            ("spr_k1gog_appartment20",  58.0, 32.0,  90.0, (0.72, 1.0, 0.88)),  # West wing scaffolding
            ("spr_k1gog_appartment21",  84.0, 22.0, 180.0, (0.85, 1.0, 0.88)),  # Back unfinished masonry shell
            ("spr_k1gog_appartment20", 110.0, 32.0, -90.0, (0.72, 1.0, 0.88)),  # East wing green scaffolding
            # East Scaffolding Complex (X ~ 148..224, Y ~ 20..52): Large riverside redevelopment site!
            ("spr_k1gog_appartment20", 168.0, 46.0,   0.0, (0.90, 1.0, 0.90)),  # River-facing green scaffolding
            ("spr_k1gog_appartment20", 204.0, 48.0,  10.0, (0.82, 1.0, 0.86)),  # Curved river-mouth scaffolding block
            ("spr_k1gog_appartment23", 150.0, 32.0,  90.0, (0.76, 1.0, 0.88)),  # West return facade
            ("spr_k1gog_appartment26", 186.0, 22.0, 180.0, (0.95, 1.0, 0.88)),  # Rear unfinished block
            ("spr_k1gog_appartment20", 220.0, 34.0, -90.0, (0.76, 1.0, 0.88)),  # East scaffolding screen
        ]
        for sp, x, y, yaw, sc in const_facades:
            added.append(P(sp, x, y, 0.5, yaw=yaw, sc=sc))

        # Scaffolding catwalks, ramps, ladders, site sheds, stone heaps, wheelbarrows, timber planks & barrels
        const_props = [
            # Elevated construction catwalks bridging between scaffolding blocks (GOG Building Site signature!)
            ("spr_castle_f_wall_way_a",  84.0, 46.5, 4.5,   0.0),
            ("spr_castle_f_wall_way_a",  84.0, 46.5, 9.0,   0.0),
            ("spr_castle_f_wall_way_a", 168.0, 48.5, 4.5,   0.0),
            ("spr_castle_f_wall_way_b", 168.0, 48.5, 9.0,   0.0),
            ("spr_castle_f_wall_way_a", 198.0, 50.5, 5.0,  10.0),
            # Construction access ramps & ladders
            ("spr_ramp_14m",             72.0, 51.0, 0.0,  15.0),
            ("spr_ramp_14m",            158.0, 52.0, 0.0, -12.0),
            ("spr_siege_ladder_12m",     96.0, 46.2, 0.0,   0.0),
            ("spr_siege_ladder_12m",    178.0, 48.2, 0.0,   0.0),
            ("spr_siege_ladder_12m",    208.0, 50.2, 0.0,  10.0),
            # Site offices/sheds, rubble/stone heaps, wheelbarrows, timber & crates
            ("spr_village_shed_a",      121.0, 44.0, 0.0,  90.0),
            ("spr_village_shed_a",      140.0, 44.0, 0.0, -90.0),
            ("spr_stone_heap",           76.0, 55.0, 0.0,  20.0),
            ("spr_stone_heap",          116.0, 53.0, 0.0, 110.0),
            ("spr_stone_heap",          164.0, 55.0, 0.0,  60.0),
            ("spr_stone_heap",          194.0, 56.0, 0.0,  15.0),
            ("spr_wheelbarrow",          82.0, 54.5, 0.0,  40.0),
            ("spr_wheelbarrow",         118.0, 51.0, 0.0, -35.0),
            ("spr_wheelbarrow",         172.0, 54.0, 0.0,  75.0),
            ("spr_wheelbarrow",         200.0, 55.5, 0.0, 145.0),
            ("spr_napo_woodplank",       88.0, 53.0, 0.1,   5.0),
            ("spr_napo_woodplank",       89.5, 53.4, 0.1,  12.0),
            ("spr_napo_woodplank",      152.0, 54.0, 0.1,  -8.0),
            ("spr_napo_woodplank",      153.5, 54.5, 0.1,   4.0),
            ("spr_barrel",              114.0, 48.0, 0.0,   0.0),
            ("spr_box_a",               115.5, 48.2, 0.0,  25.0),
            ("spr_barrel",              145.0, 49.0, 0.0,   0.0),
            ("spr_box_a",               146.5, 48.6, 0.0, -15.0),
            ("spr_telegraphline1",       84.0, 57.0, 0.0,  90.0),
            ("spr_telegraphline1",      174.0, 57.0, 0.0,  90.0),
        ]
        for sp, x, y, dz, yaw in const_props:
            added.append(P(sp, x, y, dz, yaw=yaw))

        # 8b. NORTHWEST GRAND RAILWAY TERMINUS STATION (`The Red Wars 1.6 Rework`, X in [48..180], Y ~ 280..455)
        #     Placed perpendicular & flush behind the Bloomsbury West Terrace (X=186) to fill & visually seal
        #     the entire NW open lot behind the park terraces (Paddington / King's Cross style terminal!).
        #     - `spr_k1rw_station_new`: 39.7m long (local Y) x 22.5m deep (local X) x 19.8m tall -> yaw=90 deg runs East-West!
        #     - `spr_k1rw_station_platform`: 88.4m long (local Y) x 22.5m wide -> yaw=90 deg runs X=56..144!
        #     - `spr_k1rw_rail_20` & `spr_k1rw_loco`: local X long axis -> yaw=0 deg runs East-West!
        added.append(P("spr_k1rw_station_new", 150.0, 316.0, 0.0, yaw=90.0))   # Main Terminus Headhouse (X=130..170, Y=302..325)
        added.append(P("spr_k1rw_station_new", 150.0, 372.0, 0.0, yaw=90.0))   # North Station Concourse Wing (X=130..170, Y=358..381)
        added.append(P("spr_k1rw_station_platform", 100.0, 306.0, 0.0, yaw=90.0))  # South 88m Platform (X=56..144)
        added.append(P("spr_k1rw_station_platform", 100.0, 344.0, 0.0, yaw=90.0))  # North 88m Platform (X=56..144)
        # 3 Parallel East-West Railway Lines (X = 48 .. 168)
        for ty in (290.0, 325.0, 360.0):
            for rx in (58.0, 78.0, 98.0, 118.0, 138.0, 158.0):
                added.append(P("spr_k1rw_rail_20", rx, ty, 0.02, yaw=0.0))
            # Western Masonry Tunnel Portals cleanly explaining where the railway exits London!
            added.append(P("spr_k1rw_tunnel", 48.0, ty, 0.0, yaw=0.0))
        # 3 Detailed Steam Locomotives parked in the terminus with rising steam plumes!
        for lx, ly, lyaw in ((114.0, 290.0, 0.0), (86.0, 325.0, 180.0), (118.0, 360.0, 0.0)):
            added.append(P("spr_k1rw_loco", lx, ly, 0.35, yaw=lyaw))
            added.append(P("spr_battle_field_smoke", lx + (4.5 if lyaw == 0.0 else -4.5), ly, 5.4, yaw=0.0))
        # Railway Freight Depot, Yard Lamps, Perimeter Fence & Coal/Cargo Crates filling Y = 395 .. 462!
        yard_specs = [
            ("spr_eu_factory",          78.0, 412.0, 0.0,   0.0),
            ("spr_eu_factory",         132.0, 414.0, 0.0,   0.0),
            ("spr_napo_english_house",  54.0, 392.0, 0.0,  90.0),
            ("spr_napo_english_shop2",  54.0, 424.0, 0.0,  90.0),
            ("spr_napo_english_house2", 62.0, 460.0, 0.0, 180.0),
            ("spr_napo_english_shop4",  92.0, 460.0, 0.0, 180.0),
            ("spr_napo_english_house3",122.0, 460.0, 0.0, 180.0),
            ("spr_napo_english_shop6", 152.0, 460.0, 0.0, 180.0),
            ("spr_vic_pollution",       78.0, 412.0, 15.0,  0.0),
            ("spr_vic_pollution",      132.0, 414.0, 15.0, 35.0),
        ]
        for sp, x, y, dz, yaw in yard_specs:
            added.append(P(sp, x, y, dz, yaw=yaw))
        # Station Forecourt Lamps & South Rail-Yard Iron Fence (Y = 274, X = 54 .. 176, open gate at X=118..140!)
        for fx in range(56, 177, 8):
            if 118 <= fx <= 142:
                continue  # Wide station entrance plaza from High Street!
            added.append(P("spr_fenceB", float(fx), 274.0, 0.0, yaw=0.0))
        for lx in (66.0, 94.0, 116.0, 144.0, 168.0):
            added.append(P("spr_eu_street_lamp", lx, 276.5, 0.0, yaw=0.0))
            added.append(P("spr_eu_street_lamp", lx, 384.0, 0.0, yaw=180.0))
        for cx, cy in ((72.0, 282.0), (75.0, 282.5), (156.0, 283.0), (160.0, 283.5), (96.0, 392.0), (100.0, 392.5)):
            added.append(P("spr_box_a", cx, cy, 0.0, yaw=15.0))
            added.append(P("spr_barrel", cx + 1.5, cy + 0.5, 0.0, yaw=0.0))

        # 9. NORTHWEST PUBLIC GARDEN EXTERIOR MUNICIPAL ENCLOSURE
        #    9a. Parkside West Fence (X = 234, Y = 278..438) with TWO wide open carriage entrances
        #        at Y in [306..326] and Y in [384..404], flanked by lamps & benches!
        for fy in range(280, 439, 8):
            if (306 <= fy <= 326) or (384 <= fy <= 404):
                continue
            added.append(P("spr_fenceB", 234.0, float(fy), 0.0, yaw=90.0))
        for gy in (304.0, 328.0, 382.0, 406.0):
            added.append(P("spr_eu_street_lamp", 231.0, gy, 0.0, yaw=0.0))
        #    9b. Parkside West Promenade (X = 212..228, Y = 278..444): lamps, benches, shade trees
        for py in range(286, 442, 22):
            added.append(P("spr_eu_street_lamp", 214.0, float(py), 0.0, yaw=180.0))
            added.append(P("spr_eu_bench_town", 229.0, float(py + 6.0), 0.0, yaw=90.0))
            added.append(P("spr_flora_ash1", 226.0, float(py - 5.0), 0.0, yaw=float((py * 17) % 360)))
        #    9c. Bloomsbury West Terrace Townhouse Row (X = 186, Y = 284..446, facing East onto the park!)
        west_terrace_props = [
            "spr_napo_english_house3",
            "spr_napo_english_shop6",
            "spr_napo_english_house2",
            "spr_napo_english_number10",
            "spr_napo_english_shop3",
            "spr_napo_english_house",
            "spr_napo_english_shop7",
            "spr_napo_english_house2",
        ]
        for idx, sp in enumerate(west_terrace_props):
            wy = 286.0 + idx * 22.0
            added.append(P(sp, 186.0, wy, 0.0, yaw=90.0))

        #    9d. Parkside North Crescent Avenue (Y = 446..464, X = 188..440) outside VE's northern park fence!
        #        Flanks the new North Park Gate at X=285 with lamps & trees
        added.append(P("spr_eu_street_lamp", 277.0, 441.5, 0.0, yaw=270.0))
        added.append(P("spr_eu_street_lamp", 293.0, 441.5, 0.0, yaw=270.0))
        for nx in range(194, 440, 24):
            added.append(P("spr_eu_street_lamp", float(nx), 446.5, 0.0, yaw=270.0))
            added.append(P("spr_eu_bench_town", float(nx + 8.0), 444.5, 0.0, yaw=180.0))
            if abs(nx - 285) > 16:
                added.append(P("spr_flora_ash1", float(nx + 14.0), 449.0, 0.0, yaw=float((nx * 23) % 360)))

        #    9e. Kensington North Terrace Row (Y = 478, X = 188..444, facing South onto the park!)
        #        Skips X in [238..276] where VE's 2 existing north-edge houses sit at Y=457!
        north_terrace_specs = [
            ("spr_napo_english_house",  192.0, 474.0, 180.0),
            ("spr_napo_english_shop2",  216.0, 474.0, 180.0),
            ("spr_napo_english_house2", 292.0, 476.0, 180.0),
            ("spr_napo_english_shop3",  314.0, 476.0, 180.0),
            ("spr_napo_english_number12", 338.0, 476.0, 180.0),
            ("spr_napo_english_shop4",  364.0, 476.0, 180.0),
            ("spr_napo_city_cityhall2", 392.0, 476.0, 180.0),
            ("spr_napo_english_shop6",  418.0, 476.0, 180.0),
            ("spr_napo_english_house3", 440.0, 476.0, 180.0),
        ]
        for sp, x, y, yaw in north_terrace_specs:
            added.append(P(sp, x, y, 0.0, yaw=yaw))

        # 10. London's EXCLUSIVE BNW 3D Airship Fleet (`spr_k1_bnw_airship`) high over the skyline!
        added.append(
            make_prop_obj(props_lower, "spr_k1_bnw_airship", 450.0, 325.0, 64.0, yaw_deg=35.0, scale=(4.2, 4.2, 4.2), ver=ver)
        )
        added.append(
            make_prop_obj(props_lower, "spr_k1_bnw_airship", 145.0, 225.0, 76.0, yaw_deg=-140.0, scale=(3.8, 3.8, 3.8), ver=ver)
        )

        shifted.extend(added)

        # 11. Complete & Height-Verified Town Center EPs + ALL 5 mnu_town Passages!
        #     (VE already provides Passages v2=0, 2=Castle, 4=Tavern, 7=Prison; we add 5=Store & 6=Arena [v1=50]!)
        have_eps = {o[4] for o in shifted if o[0] == 1}
        have_pass = {o[5] for o in shifted if o[0] == 5}
        for eno, x, y, z_off in [
            (5,  158.5 + LONDON_DX, 155.0 + LONDON_DY, 0.10),  # Store entry near VE Merchant EP 10
            (6,  121.2 + LONDON_DX, 156.5 + LONDON_DY, 0.10),  # Arena entry near VE EP 12
            (9,  156.0 + LONDON_DX, 158.5 + LONDON_DY, 0.10),  # Merchant
            (41, 180.0, 192.0, 0.15),                          # West End Whitehall Ave walker
            (42, 110.0, 192.0, 0.15),                          # West End Whitehall West walker
            (43, 130.0,  84.0, 0.10),                          # Westminster Bridge #4 walker
            (44, 285.0, 454.0, 0.15),                          # Parkside North Crescent walker
        ]:
            if eno not in have_eps:
                z_ep = 7.15 if eno == 43 else (hf.sample(x, y) + z_off)
                shifted.append(make_ep_obj(eno, x, y, z_ep))

        if 5 not in have_pass:
            px, py = 159.5 + LONDON_DX, 154.0 + LONDON_DY
            shifted.append(make_passage_obj(5, px, py, hf.sample(px, py) + 0.70, v1=0))
        if 6 not in have_pass:
            px, py = 120.2 + LONDON_DX, 155.5 + LONDON_DY
            shifted.append(make_passage_obj(6, px, py, hf.sample(px, py) + 0.70, v1=50))

        # 12. Rebuild contiguous merged AI Mesh (VE shifted + West End + Bridge #4 + Parkside) + sunk 205x205 GP!
        extra_ai = build_west_and_parkside_aimesh(hf)
        merged_ai = parse_and_merge_aimesh(tail, LONDON_DX, LONDON_DY, extra_ai)
        sunk_gp = build_sunk_ground_paint(205, 205, -85.0)
        new_tail = struct.pack("<I", len(merged_ai)) + merged_ai + sunk_gp

        print(
            f"    [{dst_scn}] SHIFTED VE London (+{LONDON_DX:.0f},+{LONDON_DY:.0f}) [-{ve_dropped} blockers] "
            f"+ 20 terrain chunks + {len(added)-20} West End / Wharf / NW Garden props "
            f"(AI={len(merged_ai)}B, GP_sunk={len(sunk_gp)}B)"
        )
        return shifted, new_tail

    elif dst_scn == "town_6_castle":
        have_eps = {o[4] for o in out_objs if o[0] == 1}
        if 8 not in have_eps:
            out_objs.append(make_ep_obj(8, -2.8, 1.3, 0.0))

    elif dst_scn == "town_6_tavern":
        have_eps = {o[4] for o in out_objs if o[0] == 1}
        have_pass = {o[5] for o in out_objs if o[0] == 5}
        if 16 not in have_eps:
            out_objs.append(make_ep_obj(16, 2.8, 3.5, 0.0))
        if 3 not in have_pass:
            out_objs.append(make_passage_obj(3, -5.6, 5.4, 0.9))

    elif dst_scn == "town_6_alley":
        ensure_alley_eps(out_objs, (1, 2, 9))

    elif dst_scn == "town_6_walls":
        wall_added = [
            make_prop_obj(props_lower, "spr_k1_bnw_airship", 230.0, 250.0, 68.0, yaw_deg=40.0, scale=(4.4, 4.4, 4.4), ver=ver),
            make_prop_obj(props_lower, "spr_vic_pollution",  350.0, 290.0, 18.0, yaw_deg=0.0, scale=(1.2, 1.2, 1.2), ver=ver),
        ]
        out_objs.extend(wall_added)
        print(f"    [{dst_scn}] added={len(wall_added)} London siege airship/smog props")

    return out_objs, tail


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print("[SKIP] inject_k1_town6_praven.py: SceneObj/ not present.")
        return
    if not os.path.isdir(VE_SCO_DIR):
        print(f"[SKIP] inject_k1_town6_praven.py: donor {VE_SCO_DIR} missing.")
        return

    _, props_lower = load_id_map(ID_PROPS_PATH)
    total, total_props, total_items = 0, 0, 0
    for dst_scn, src_scn in SCO_PAIRS:
        done, props, items = deploy_direct_pair(
            VE_SCO_DIR,
            dst_scn,
            src_scn,
            props_lower,
            tag="K1-Praven",
            post_transform=expand_london_westward,
        )
        total += done
        total_props += props
        total_items += items

    print(
        f"[K1-Praven (town_6 <- Unified Shifted VE London + Curved Thames West End + NW Garden Terraces)] "
        f"deployed {total} .sco files ({total_props} props remapped, {total_items} items dropped)."
    )


if __name__ == "__main__":
    main()
