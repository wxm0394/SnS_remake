#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K1 Collegium Town 16 (Dhirim / 德赫瑞姆) Scene Injector (v2 - Exact Washington Ground)
====================================================================================
Base      : ACW Revived New York (`scn_town_9_*.sco`, all 8 sub-scenes:
            center, castle [Hall of Justice], tavern [McSorley's], store,
            arena, prison [The Tombs], walls [urban siege], alley)
Ground    :
  1. Follows ACW NYC's EXACT original 251x251 ground_paint grid (ZERO misalignment,
     even on all 5 diagonal Five Points streets!):
       - `spr_k1_nyc_wash_road` (Z=+0.05m): every ACW stone-road cell textured with
         BNW Washington's `tile_cobblestone`!
       - `spr_k1_nyc_wash_sidewalk` (Z=+0.16m with stone curbs): every rowhouse-frontage
         green cell textured with BNW Washington's `tile_sidewalk_euro`, while STRICTLY
         preserving all fenced/picket enclosures (green grass & dirt untouched)!
  2. Every urban tree (`ot==4` flora + `spr_tree_a01`) gets Napoleonic Wars Extended's
     carved stone tree-planter base (`spr_arabian_parterre_a`) flush around its trunk!
  3. Subtle `+0.14m` elevation adjustment on downtown buildings/EPs/Passages touching
     the `+0.16m` raised sidewalk strip so zero doorways or NPC feet clip the curb.
  4. BNW Washington/New York distant high-rise skyline (`spr_amer_skyscraper`,
     `spr_ne_capitol`, `spr_amer_factory`, `spr_shanghai_hotel`, `spr_vic_pollution`)
     + Dhirim's EXCLUSIVE BNW sky airships (`spr_sayazn_airship_3` x2) +
     `outer_terrain_nyc_metro`.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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
    shift_pos,
)

ACW_SCO_DIR = os.path.join(GAME_DIR, "Modules", "The American Civil War Mod Revived", "SceneObj")

SCO_PAIRS = [
    ("town_16_center", "town_9_center"),
    ("town_16_castle", "town_9_castle"),
    ("town_16_tavern", "town_9_tavern"),
    ("town_16_store", "town_9_store"),
    ("town_16_arena", "town_9_arena"),
    ("town_16_prison", "town_9_prison"),
    ("town_16_walls", "town_9_walls"),
    ("town_16_alley", "town_9_alley"),
]

FRONTAGE_LIFT_Z = 0.14


def is_in_fenced_yard(x: float, y: float) -> bool:
    return (282.0 <= x <= 368.0 and 428.0 <= y <= 502.0) or (318.0 <= x <= 368.0 and 392.0 <= y <= 434.0)


def retrofit_nyc_urban(dst_scn, out_objs, tail, ver, props_lower):
    """Apply exact ground_paint-conforming BNW Washington roads/sidewalks + NWE tree planters + BNW NYC skyline."""
    is_center_or_alley = dst_scn in ("town_16_center", "town_16_alley")
    is_walls = dst_scn == "town_16_walls"

    if is_center_or_alley:
        # 1. Subtle +0.14m lift for downtown buildings/props/EPs/Passages outside fenced yards
        #    so doorways & NPC feet sit cleanly flush on the +0.16m raised stone sidewalks.
        lifted = 0
        tree_positions = []
        for obj in out_objs:
            x, y, z = get_pos(obj)
            if obj[0] == 4:
                # Record all urban trees (ot==4 flora) inside the city footprint
                if 200.0 <= x <= 480.0 and 50.0 <= y <= 495.0:
                    tree_positions.append((x, y, z))
                continue
            if obj[0] == 0 and obj[3].lower() == "spr_tree_a01":
                tree_positions.append((x, y, max(0.0, z)))
            if 10.0 <= x <= 510.0 and 0.0 <= y <= 520.0 and not is_in_fenced_yard(x, y):
                if obj[0] == 0 and any(k in obj[3].lower() for k in ("fence", "picket")):
                    continue
                shift_pos(obj, 0.0, 0.0, FRONTAGE_LIFT_Z)
                lifted += 1

        added = []

        # 2. Exact 1:1 ground_paint-derived BNW Washington cobblestone roads & raised stone sidewalks!
        #    Centered on downtown pivot (320, 260, 0) so Warband never frustum-culls them!
        added.append(
            make_prop_obj(props_lower, "spr_k1_nyc_wash_road", 320.0, 260.0, 0.0, yaw_deg=0.0, scale=(1.0, 1.0, 1.0), ver=ver)
        )
        added.append(
            make_prop_obj(props_lower, "spr_k1_nyc_wash_sidewalk", 320.0, 260.0, 0.0, yaw_deg=0.0, scale=(1.0, 1.0, 1.0), ver=ver)
        )

        # 3. NWE carved stone tree-planter bases (`spr_arabian_parterre_a`) around every urban street tree!
        for tx, ty, tz in tree_positions:
            pz = 0.02 if is_in_fenced_yard(tx, ty) else 0.14
            added.append(
                make_prop_obj(props_lower, "spr_arabian_parterre_a", tx, ty, pz, yaw_deg=0.0, scale=(0.85, 0.85, 0.90), ver=ver)
            )

        # 4. BNW Washington / New York Distant High-Rise Skyline (OUTSIDE playable perimeter!)
        skyline_specs = [
            ("spr_amer_skyscraper", 230.0, 610.0, -1.0,  15.0, (0.72, 0.72, 0.75)),
            ("spr_amer_skyscraper", 345.0, 645.0, -1.0,   0.0, (0.82, 0.82, 0.88)),
            ("spr_amer_skyscraper", 465.0, 615.0, -1.0, -12.0, (0.68, 0.68, 0.72)),
            ("spr_ne_capitol",      290.0, 585.0,  0.0,  90.0, (1.15, 1.15, 1.15)),
            ("spr_shanghai_hotel",  405.0, 575.0,  0.0, 180.0, (1.15, 1.15, 1.20)),
            ("spr_amer_skyscraper", 595.0, 390.0, -1.0,  88.0, (0.65, 0.65, 0.68)),
            ("spr_shanghai_hotel",  565.0, 265.0,  0.0,  90.0, (1.10, 1.10, 1.15)),
            ("spr_amer_factory",    550.0, 155.0,  0.0,  90.0, (1.25, 1.25, 1.25)),
            ("spr_amer_skyscraper", 115.0, 495.0, -1.0, -25.0, (0.62, 0.62, 0.64)),
            ("spr_amer_factory",    135.0, 220.0,  0.0,   0.0, (1.25, 1.25, 1.25)),
            ("spr_vic_pollution",   545.0, 155.0, 18.0,   0.0, (1.10, 1.10, 1.10)),
            ("spr_vic_pollution",   140.0, 220.0, 18.0,   0.0, (1.10, 1.10, 1.10)),
        ]
        for sp, x, y, z, yaw, scl in skyline_specs:
            added.append(make_prop_obj(props_lower, sp, x, y, z, yaw_deg=yaw, scale=scl, ver=ver))

        # 5. Dhirim's EXCLUSIVE BNW Sky Airships (`spr_sayazn_airship_3` x2)
        added.append(
            make_prop_obj(props_lower, "spr_sayazn_airship_3", 285.0, 465.0, 72.0, yaw_deg=28.0, scale=(1.25, 1.25, 1.25), ver=ver)
        )
        added.append(
            make_prop_obj(props_lower, "spr_sayazn_airship_3", 445.0, 295.0, 92.0, yaw_deg=-145.0, scale=(1.10, 1.10, 1.10), ver=ver)
        )

        out_objs.extend(added)
        have_eps = {o[4] for o in out_objs if o[0] == 1}
        have_pass = {o[5] for o in out_objs if o[0] == 5}
        if dst_scn == "town_16_center":
            if 6 not in have_eps:
                out_objs.append(make_ep_obj(6, 396.0, 325.0, 0.30))
            if 23 not in have_eps:
                out_objs.append(make_ep_obj(23, 328.5, 95.0, 1.40))
            if 6 not in have_pass:
                out_objs.append(make_passage_obj(6, 397.5, 325.0, 1.05))
        elif dst_scn == "town_16_alley":
            ensure_alley_eps(out_objs, (3,))
        print(
            f"    [{dst_scn}] exact Wash road/sidewalk overlays + {len(tree_positions)} NWE tree planters "
            f"+ lifted={lifted} (+{FRONTAGE_LIFT_Z}m) + NYC skyline/airship_3"
        )

    elif dst_scn == "town_16_tavern":
        have_eps = {o[4] for o in out_objs if o[0] == 1}
        if 16 not in have_eps:
            out_objs.append(make_ep_obj(16, 1.8, 3.5, 0.6))

    elif dst_scn == "town_16_arena":
        have_pass = {o[5] for o in out_objs if o[0] == 5}
        if 3 not in have_pass:
            out_objs.append(make_passage_obj(3, 205.7, 100.5, 5.2))

    elif is_walls:
        wall_added = [
            make_prop_obj(props_lower, "spr_amer_skyscraper", 340.0, 625.0, -1.0, yaw_deg=0.0, scale=(0.80, 0.80, 0.85), ver=ver),
            make_prop_obj(props_lower, "spr_amer_skyscraper", 475.0, 600.0, -1.0, yaw_deg=-15.0, scale=(0.68, 0.68, 0.72), ver=ver),
            make_prop_obj(props_lower, "spr_ne_capitol",      255.0, 585.0,  0.0, yaw_deg=90.0, scale=(1.15, 1.15, 1.15), ver=ver),
            make_prop_obj(props_lower, "spr_sayazn_airship_3", 310.0, 440.0, 78.0, yaw_deg=22.0, scale=(1.25, 1.25, 1.25), ver=ver),
        ]
        out_objs.extend(wall_added)
        print(f"    [{dst_scn}] added={len(wall_added)} NYC siege skyline/airship_3 props")

    return out_objs, tail


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print("[SKIP] inject_k1_town16_dhirim.py: SceneObj/ not present.")
        return
    if not os.path.isdir(ACW_SCO_DIR):
        print(f"[SKIP] inject_k1_town16_dhirim.py: donor {ACW_SCO_DIR} missing.")
        return

    _, props_lower = load_id_map(ID_PROPS_PATH)
    total, total_props, total_items = 0, 0, 0
    for dst_scn, src_scn in SCO_PAIRS:
        done, props, items = deploy_direct_pair(
            ACW_SCO_DIR,
            dst_scn,
            src_scn,
            props_lower,
            tag="K1-Dhirim",
            post_transform=retrofit_nyc_urban,
        )
        total += done
        total_props += props
        total_items += items

    print(
        f"[K1-Dhirim (town_16 <- ACW NYC + Exact Washington Ground + NWE Tree Planters)] "
        f"deployed {total} .sco files ({total_props} props remapped, {total_items} items dropped)."
    )


if __name__ == "__main__":
    main()
