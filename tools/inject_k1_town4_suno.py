#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K1 Collegium Town 4 (Suno / 苏诺) Scene Injector (v2 - True 3-Scene Merged Paris Metropolis!)
============================================================================================
Merges ALL THREE Paris scenes into ONE continuous West->East Grand Boulevard Metropolis
(`scn_town_4_center.sco`) aligned along a single main road spine (`Y_spine = 260.0m`,
unified flat ground `Z = 5.00m` on `spr_k1_paris_metro_deck` + `bo_k1_paris_metro_deck`):

  LEFT   (X ~  20..348): L'aigle Paris (`scn_town_6_center`, rotated +90 deg CCW so its
                         184m streetbarrier boulevard runs West->East into Junction 1!)
                         - Preserves Arc de Triomphe, Tuileries Base, French 12-lb cannon,
                           Haussmann terrace blocks, gas street lanterns, night lighting,
                           and all Warband Town Center EPs & Passages (v2=1,2,4,5,6,7).
                         - Strips boundary air-walls & southern junction-blocking edge houses.
  CENTER (X ~ 348..626): NWE Champs-Elysees (`scn_mp_champs_elysees`, rotated +90 deg CCW
                         so its 278m Champs-Elysees avenue runs West->East right between
                         Junction 1 and Junction 2!)
                         - Full 600+ NWE props: `spr_mm_sp_rich_house*`, `spr_mm_sp_rich_street*`,
                           `spr_mm_arc`, 100 stone-planter trees (`spr_arabian_parterre_a` +
                           `spr_mm_tree_vegetation8_15`). Strips invisible `barrier_20m` & edge blockers.
  RIGHT  (X ~ 626..865): BNW Paris (`scn_town_3_center`, rotated +90 deg CCW so its main
                         street continues straight East from Junction 2!)
                         - Keeps `napo_tuileries`, `ne_capitol`, `napo_city_cityhall*`,
                           `napo_sidewalk_*`, `vic_pollution`, and Paris's OWN BNW airships
                           (`spr_sayazn_airship` + `spr_sayazn_airship_2` x2).
                         - Strips Tibetan/Chinese/Russian oddities, `barrier_20m`, floating ship/flags.

  Junction 1 (X=348, Y=260) & Junction 2 (X=626, Y=260): seamless sidewalk/streetbarrier bridges.
  AI Mesh: Full contiguous AIMeshBuilder grid spanning all 3 merged Paris districts!
  Sub-scenes (`castle`, `tavern`, `store`, `arena`, `prison`, `walls`, `alley`):
    Full L'aigle Paris interiors (velvet salon, piano bistro, barricade siege) + Paris BNW airships!
"""

import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _k1_scene_helpers import (
    GAME_DIR,
    ID_PROPS_PATH,
    LAB_SCO_DIR,
    archive_original,
    deploy_direct_pair,
    ensure_alley_eps,
    get_pos,
    load_id_map,
    make_prop_obj,
    parse_sco,
    remap_donor_objs,
    write_sco,
)
from inject_tihr_carrier import AIMeshBuilder, replace_tail_aimesh

LAIGLE_SCO_DIR = os.path.join(
    GAME_DIR, "Modules", "L'aigle (Garde Client Edition) V.1.1 Hotfix", "SceneObj"
)
NWE_SCO_DIR = os.path.join(GAME_DIR, "Modules", "Napoleonic Wars Extended", "SceneObj")
BNW_SCO_DIR = os.path.join(GAME_DIR, "Modules", "Brave New World", "SceneObj")

SUB_PAIRS = [
    ("town_4_castle", "town_6_castle"),
    ("town_4_tavern", "town_6_tavern"),
    ("town_4_store", "town_6_store"),
    ("town_4_arena", "town_6_arena"),
    ("town_4_prison", "town_6_prison"),
    ("town_4_walls", "town_6_walls"),
    ("town_4_alley", "town_6_alley"),
]

Z_FLAT = 0.00    # City-wide solid cobblestone slab (`spr_k1_paris_city_floor`, Z=0.00m) over terrain sunk to Z=-85m!
Z_ROAD = 0.05    # Champs-Elysees carriageway surface (`spr_k1_paris_metro_deck` road top = +0.05m, sidewalks = +0.18m)
Y_SPINE = 300.0  # Centered cleanly inside (0,0)..(1000,1000)

# Junction X coordinates along the West->East Champs-Elysees spine (all 3 districts strictly inside X in [27..872]!)
X_JUNC1 = 380.0  # L'aigle Paris (LEFT, X~27..413) <-> NWE Champs-Elysees (CENTER, 90 deg, X~376..658)
X_JUNC2 = 658.0  # NWE Champs-Elysees (CENTER) <-> BNW Paris (RIGHT, X~648..872)

BNW_DROP_PROPS = {
    "spr_tibet_house_01",
    "spr_tibet_external_extras_02",
    "spr_tibet_external_extras_07",
    "spr_fysg_cb_changjin_fanzi01",
    "spr_rus_izba_a",
    "spr_z_dou_morituti_k_large",
    "spr_ship_iron_frigate",
    "spr_barrier_20m",
    "spr_barrier_16m",
    "spr_barrier_8m",
    "spr_barrier_4m",
    "spr_exit_16m",
    "spr_exit_8m",
    "spr_exit_4m",
    "spr_tutorial_flag_red",
    "spr_tutorial_flag_blue",
    "spr_tutorial_flag_yellow",
}

NWE_DROP_PROPS = {
    "spr_barrier_20m",
    "spr_barrier_16m",
    "spr_barrier_8m",
    "spr_barrier_4m",
    "spr_exit_16m",
    "spr_ambience_sound_global_city_empty",
    "spr_headquarters_flag_gray",
}


def transform_obj_rigid(obj, pivot_x: float, pivot_y: float, rot_deg: float, dst_x: float, dst_y: float, dz: float):
    """Rigidly rotate an SCO object around Z by rot_deg about (pivot_x, pivot_y), translate to (dst_x, dst_y), shift Z by dz."""
    em = obj[2]
    meta = struct.unpack_from("<I", em, 0)[0]
    r = struct.unpack_from("<9f", em, 4)
    ox, oy, oz = struct.unpack_from("<3f", em, 40)

    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)

    # New position: R_z(rot) * (p - pivot) + dst
    dx = ox - pivot_x
    dy = oy - pivot_y
    nx = c * dx - s * dy + dst_x
    ny = s * dx + c * dy + dst_y
    nz = oz + dz

    # Warband SCO stores the 3x3 orientation as 3 ROW basis vectors [basis_x, basis_y, basis_z] in world space!
    # Rotating each row basis vector (vx, vy, vz) by +rot_deg around Z:
    #   (vx', vy', vz') = (c*vx - s*vy, s*vx + c*vy, vz)   [i.e. M_new = M_old @ R_z(rot)^T]
    nr0, nr1, nr2 = c * r[0] - s * r[1], s * r[0] + c * r[1], r[2]
    nr3, nr4, nr5 = c * r[3] - s * r[4], s * r[3] + c * r[4], r[5]
    nr6, nr7, nr8 = c * r[6] - s * r[7], s * r[6] + c * r[7], r[8]

    new_em = struct.pack(
        "<I9f3f",
        meta,
        nr0, nr1, nr2,
        nr3, nr4, nr5,
        nr6, nr7, nr8,
        float(nx), float(ny), float(nz),
    )
    out = list(obj)
    out[2] = new_em
    return out


def build_paris_aimesh():
    """Build a contiguous walkable AI Mesh spanning all 3 merged Paris districts (X=40..880, Y=110..450) on Z=Z_ROAD+0.02."""
    ai = AIMeshBuilder()
    xs = [40.0 + i * 20.0 for i in range(43)]   # 40 .. 880
    ys = [110.0 + j * 20.0 for j in range(18)]  # 110 .. 450
    ai.add_world_grid(xs, ys, Z_ROAD + 0.02)
    return ai.pack()


def build_sunk_ground_paint(gx: int = 205, gy: int = 205, elev_delta: float = -85.0) -> bytes:
    """
    Build a Warband-native 13-layer ground_paint block matching the 205x205 (5m quad = 1020m x 1020m)
    terrain code `0x0000000730000000000fffff000000008000000000000000`, setting `ground_elevation`
    (layer 11, id 0xffffe18f) to `elev_delta` (-85.0m) across every cell.
    This guarantees Warband's procedural terrain sits 35-75m underground everywhere across the
    entire 1020m x 1020m scene so it can NEVER poke through, slice the camera, or bury any street,
    while preserving full outdoor skybox, sun lighting, and `outer_terrain_steam_paris` skyline!
    """
    layers = [
        (0x00000000, b"gray_stone"),
        (0x00000001, b"brown_stone"),
        (0x00000002, b"turf"),
        (0x00000003, b"steppe"),
        (0x00000004, b"snow"),
        (0x00000005, b"earth"),
        (0x00000006, b"desert"),
        (0x00000007, b"forest"),
        (0x00000008, b"pebbles"),
        (0x00000009, b"village"),
        (0x0000000a, b"path"),
        (0xffffe18f, b"ground_elevation"),
        (0xffffceeb, b"ground_leveling"),
    ]
    total = gx * gy
    body = bytearray()
    body += struct.pack("<III", len(layers), gx, gy)
    for lid, name_b in layers:
        body += struct.pack("<II", lid, len(name_b)) + name_b
        if lid == 0xffffe18f:
            # has_data=1, empty_cnt=0, fill_cnt=total, followed by `total` float32 deltas
            body += struct.pack("<III", 1, 0, total)
            body += struct.pack(f"<{total}f", *([elev_delta] * total))
        else:
            body += struct.pack("<I", 0)
    return struct.pack("<II", 0xff4ad1a6, len(body)) + bytes(body)


def deploy_merged_paris_center(props_lower):
    """Build the 3-scene merged Paris Metropolis into scn_town_4_center.sco."""
    laigle_src = os.path.join(LAIGLE_SCO_DIR, "scn_town_6_center.sco")
    nwe_src = os.path.join(NWE_SCO_DIR, "scn_mp_champs_elysees.sco")
    bnw_src = os.path.join(BNW_SCO_DIR, "scn_town_3_center.sco")
    dst = os.path.join(LAB_SCO_DIR, "scn_town_4_center.sco")

    magic, ver, _, laigle_raw, _ = parse_sco(laigle_src)
    _, nwe_ver, _, nwe_raw, _ = parse_sco(nwe_src)
    _, bnw_ver, _, bnw_raw, _ = parse_sco(bnw_src)

    archive_original(dst)

    laigle_objs, l_remap, l_drop = remap_donor_objs(laigle_raw, ver, props_lower, tag="K1-Paris-Laigle")
    nwe_objs, n_remap, n_drop = remap_donor_objs(nwe_raw, nwe_ver, props_lower, tag="K1-Paris-NWE", drop_props=NWE_DROP_PROPS)
    bnw_objs, b_remap, b_drop = remap_donor_objs(bnw_raw, bnw_ver, props_lower, tag="K1-Paris-BNW", drop_props=BNW_DROP_PROPS)

    merged = []

    # 0a. City-wide locally-centered 80m x 80m solid Parisian cobblestone floor tiles (`Z=0.00m`)
    #     spanning X in [-80..1040] x Y in [-40..600] (14 x 8 = 112 lightweight tiles, zero frustum culling!)
    #     -> 100% solid walkable cobblestone under ALL 3 districts, side streets, courtyards, and plazas!
    for fx in range(-40, 1001, 80):
        for fy in range(0, 561, 80):
            merged.append(
                make_prop_obj(props_lower, "spr_k1_paris_city_floor", float(fx), float(fy), Z_FLAT, yaw_deg=0.0, scale=(1.0, 1.0, 1.0), ver=ver)
            )

    # 0b. Compact locally-centered 40m x 36m Champs-Elysees grand boulevard tiles along Y_SPINE=300
    #     (carriageway at Z=+0.05m, raised flanking stone sidewalks at Z=+0.18m -> 5cm above city floor, zero Z-fighting!)
    for tx in range(120, 881, 40):
        merged.append(
            make_prop_obj(props_lower, "spr_k1_paris_metro_deck", float(tx), Y_SPINE, Z_FLAT, yaw_deg=0.0, scale=(1.0, 1.0, 1.0), ver=ver)
        )

    # 1. LEFT SECTION: L'aigle Paris rotated +90 deg CCW
    #    Pivot at boulevard mouth (378.0, 173.0, native mode Z=21.10) -> Junction 1 (X=380.0, Y=300.0, Z=0.05)
    l_kept, l_cleaned = 0, 0
    for obj in laigle_objs:
        ot = obj[0]
        x, y, z = get_pos(obj)
        if ot == 4 and z > 28.0:
            # Drop L'aigle's 4 outer hill-ridge flora trees (Z=34..40m) that belonged to L'aigle's sloped rim
            l_cleaned += 1
            continue
        if ot == 0:
            nm = obj[3].lower()
            # Phase 4 cleanup: drop boundary air-walls (floating corner smokestacks/high awnings)
            if "smokestack" in nm and z > 42.0:
                l_cleaned += 1
                continue
            if "awning" in nm and y > 480.0 and z > 24.0:
                l_cleaned += 1
                continue
            # Remove southern edge facade row blocking Junction 1 mouth (Y < 168)
            if y < 168.0 and 330.0 <= x <= 440.0:
                l_cleaned += 1
                continue
            # Drop invisible exit barriers at southern edge so player walks seamlessly into NWE!
            if "exit" in nm or "barrier_20m" in nm:
                l_cleaned += 1
                continue
            # Drop dirtpile decals that clip through cobblestone deck
            if "decals_dirtpile" in nm:
                l_cleaned += 1
                continue
        t_obj = transform_obj_rigid(obj, 378.0, 173.0, 90.0, X_JUNC1, Y_SPINE, Z_ROAD - 21.10)
        # Position player spawn EP 0 right on the main Champs-Elysees spine facing East through all 3 Paris districts!
        if ot == 1 and t_obj[4] == 0:
            # yaw = -90 deg (+X forward in Warband, facing East down the Champs-Elysees!)
            em0 = struct.pack(
                "<I9f3f", 0,
                0.0, -1.0, 0.0,
                1.0,  0.0, 0.0,
                0.0,  0.0, 1.0,
                280.0, Y_SPINE, Z_ROAD + 0.25,
            )
            t_obj[2] = em0
        merged.append(t_obj)
        l_kept += 1

    # 2. CENTER SECTION: NWE Champs-Elysees rotated +90 deg CCW (90-degree centered!)
    #    Pivot at northern boulevard mouth (132.0, 278.0, native mode Z=5.00) -> Junction 1 (X=380.0, Y=300.0, Z=0.05)
    #    => NWE Y=278..0 maps cleanly to X=380..658 (Junction 1 -> Junction 2); spine X=132 maps to Y=300!
    n_kept, n_cleaned = 0, 0
    for obj in nwe_objs:
        if obj[0] != 0:
            # Drop NWE multiplayer EPs (68 MP spawn points) so singleplayer town EPs stay purely L'aigle's!
            continue
        x, y, z = get_pos(obj)
        nm = obj[3].lower()
        # Strip edge blockers right in the Junction 1 or Junction 2 road mouths
        if (y > 268.0 or y < 6.0) and abs(x - 132.0) < 18.0 and "house" in nm:
            n_cleaned += 1
            continue
        if "church1" in nm and z > 8.5:
            # Lower NWE elevated edge church to road level
            z_adj = Z_ROAD - z
        elif "rich_street" in nm and z > 8.0:
            # Clamp elevated street1 props back down to road level
            z_adj = Z_ROAD - z
        else:
            # Exact native mode Z of NWE houses/streets/stone tree planters = 5.00m -> lands cleanly at Z_ROAD=0.05m!
            z_adj = Z_ROAD - 5.00
        t_obj = transform_obj_rigid(obj, 132.0, 278.0, 90.0, X_JUNC1, Y_SPINE, z_adj)
        merged.append(t_obj)
        n_kept += 1

    # 3. RIGHT SECTION: BNW Paris rotated +90 deg CCW
    #    Pivot at BNW northern street mouth (182.0, 232.0, native mode Z=1.20) -> Junction 2 (X=658.0, Y=300.0, Z=0.05)
    #    => BNW Y=232..-26 maps cleanly to X=658..916; spine X=182 maps straight to Y=300!
    b_kept, b_cleaned = 0, 0
    for obj in bnw_objs:
        if obj[0] != 0:
            continue
        x, y, z = get_pos(obj)
        nm = obj[3].lower()
        # Skip raw BNW low-altitude airships (origin sat atop dropped ship_iron_frigate); Paris's 3 sky airships are placed below
        if "airship" in nm and z > 15.0:
            continue
        # Clamp oversized napo_tuileries (427m raw mesh) cleanly to 0.24x grand palace scale closing the eastern vista!
        if "napo_tuileries" in nm:
            merged.append(
                make_prop_obj(props_lower, "spr_napo_tuileries", 870.0, Y_SPINE, Z_ROAD, yaw_deg=90.0, scale=(0.24, 0.24, 0.34), ver=ver)
            )
            b_kept += 1
            continue
        # Remove edge ne_capitol at southern edge (y < -15) and place it neatly on BNW plaza!
        if "ne_capitol" in nm and y < -15.0:
            merged.append(
                make_prop_obj(props_lower, "spr_ne_capitol", 805.0, 230.0, Z_ROAD, yaw_deg=0.0, scale=(0.95, 0.95, 0.95), ver=ver)
            )
            b_kept += 1
            continue
        # Drop any floating stray clutter > 7.5m off BNW ground (except pollution/buildings)
        if z > 7.5 and not any(k in nm for k in ("pollution", "tower", "castle", "house", "cityhall", "hotel", "clock")):
            b_cleaned += 1
            continue
        t_obj = transform_obj_rigid(obj, 182.0, 232.0, 90.0, X_JUNC2, Y_SPINE, Z_ROAD - 1.20)
        merged.append(t_obj)
        b_kept += 1

    # 4. Seamless Bridge Connectors at Junction 1 (X=380, Y=300) & Junction 2 (X=658, Y=300)
    #    Wide 18m open boulevard down the center + flanking sidewalks & Parisian streetbarriers + gas lamps!
    for jx in (X_JUNC1, X_JUNC2):
        for dx in (-10.0, 0.0, 10.0):
            merged.append(make_prop_obj(props_lower, "spr_napo_sidewalk_straight", jx + dx, Y_SPINE + 13.0, Z_ROAD, yaw_deg=90.0, ver=ver))
            merged.append(make_prop_obj(props_lower, "spr_napo_sidewalk_straight", jx + dx, Y_SPINE - 13.0, Z_ROAD, yaw_deg=270.0, ver=ver))
        for dx in (-8.0, 8.0):
            merged.append(make_prop_obj(props_lower, "spr_napo_streetbarrier", jx + dx, Y_SPINE + 11.0, Z_ROAD, yaw_deg=90.0, ver=ver))
            merged.append(make_prop_obj(props_lower, "spr_napo_streetbarrier", jx + dx, Y_SPINE - 11.0, Z_ROAD, yaw_deg=90.0, ver=ver))
            merged.append(make_prop_obj(props_lower, "spr_eu_street_lamp", jx + dx, Y_SPINE + 12.2, Z_ROAD + 0.05, yaw_deg=270.0, ver=ver))
            merged.append(make_prop_obj(props_lower, "spr_eu_street_lamp", jx + dx, Y_SPINE - 12.2, Z_ROAD + 0.05, yaw_deg=90.0, ver=ver))

    # 5. Paris's OWN BNW 3D Airship Fleet (`spr_sayazn_airship` + `spr_sayazn_airship_2` x2)
    #    spanning across the merged L'aigle -> NWE Champs-Elysees -> BNW Paris skyline!
    merged.append(
        make_prop_obj(props_lower, "spr_sayazn_airship",   325.0, 310.0, Z_FLAT + 58.0, yaw_deg=12.0,   scale=(1.45, 1.45, 1.45), ver=ver)
    )
    merged.append(
        make_prop_obj(props_lower, "spr_sayazn_airship_2", 575.0, 220.0, Z_FLAT + 52.0, yaw_deg=-165.0, scale=(1.45, 1.45, 1.45), ver=ver)
    )
    merged.append(
        make_prop_obj(props_lower, "spr_sayazn_airship_2", 810.0, 295.0, Z_FLAT + 64.0, yaw_deg=24.0,   scale=(1.40, 1.40, 1.40), ver=ver)
    )

    # Assemble SCO tail: contiguous 3-district AI mesh + 205x205 sunk (-85m) ground_paint!
    new_ai = build_paris_aimesh()
    sunk_gp = build_sunk_ground_paint(205, 205, -85.0)
    new_tail = struct.pack("<I", len(new_ai)) + new_ai + sunk_gp
    write_sco(dst, magic, ver, merged, new_tail)

    print(
        f"    [town_4_center 3-SCENE PARIS MERGE] total={len(merged)} objs "
        f"(L'aigle LEFT={l_kept} [-{l_cleaned}], NWE 90deg CENTER={n_kept} [-{n_cleaned}], "
        f"BNW RIGHT={b_kept} [-{b_cleaned}], AI={len(new_ai)}B, GP_sunk={len(sunk_gp)}B)"
    )
    return 1, l_remap + n_remap + b_remap, l_drop + n_drop + b_drop


def patch_paris_subscenes(dst_scn, out_objs, tail, ver, props_lower):
    if dst_scn == "town_4_walls":
        wall_added = [
            make_prop_obj(props_lower, "spr_sayazn_airship",   260.0, 280.0, 74.0, yaw_deg=20.0,   scale=(1.50, 1.50, 1.50), ver=ver),
            make_prop_obj(props_lower, "spr_sayazn_airship_2", 360.0, 210.0, 62.0, yaw_deg=-140.0, scale=(1.40, 1.40, 1.40), ver=ver),
            make_prop_obj(props_lower, "spr_vic_pollution",    310.0, 320.0, 26.0, yaw_deg=0.0,    scale=(1.15, 1.15, 1.15), ver=ver),
        ]
        out_objs.extend(wall_added)
        print(f"    [{dst_scn}] added={len(wall_added)} Paris siege airship/smog props")
    elif dst_scn == "town_4_alley":
        ensure_alley_eps(out_objs, (1, 2, 9))
    return out_objs, tail


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print("[SKIP] inject_k1_town4_suno.py: SceneObj/ not present.")
        return
    for d in (LAIGLE_SCO_DIR, NWE_SCO_DIR, BNW_SCO_DIR):
        if not os.path.isdir(d):
            print(f"[SKIP] inject_k1_town4_suno.py: donor {d} missing.")
            return

    _, props_lower = load_id_map(ID_PROPS_PATH)
    total, total_props, total_items = deploy_merged_paris_center(props_lower)

    for dst_scn, src_scn in SUB_PAIRS:
        done, props, items = deploy_direct_pair(
            LAIGLE_SCO_DIR,
            dst_scn,
            src_scn,
            props_lower,
            tag="K1-Suno",
            post_transform=patch_paris_subscenes,
        )
        total += done
        total_props += props
        total_items += items

    print(
        f"[K1-Suno (town_4 <- 3-Scene Merged Paris: L'aigle LEFT + NWE 90deg CENTER + BNW RIGHT)] "
        f"deployed {total} .sco files ({total_props} props remapped, {total_items} items dropped)."
    )


if __name__ == "__main__":
    main()
