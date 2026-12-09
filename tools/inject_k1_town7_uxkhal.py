#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K1 Collegium Town 7 (Uxkhal / 乌克斯豪尔) Scene Injector
=======================================================
Migrates Sayazn Khalahar (`Sayazn（美化脸）/SceneObj/scn_town_6_*.sco`, identical to
Carpathian Solid & Shade's Salonika) across all 8 sub-scenes into `town_7_*` (Uxkhal).
Idempotent, archives originals to SceneObj_Archive/, drops ot==2 items, remaps ot==0 by sname.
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
)

SAYAZN_SCO_DIR = os.path.join(GAME_DIR, "Modules", "Sayazn（美化脸）", "SceneObj")

SCO_PAIRS = [
    ("town_7_center", "town_6_center"),
    ("town_7_castle", "town_6_castle"),
    ("town_7_tavern", "town_6_tavern"),
    ("town_7_store", "town_6_store"),
    ("town_7_arena", "town_6_arena"),
    ("town_7_prison", "town_6_prison"),
    ("town_7_walls", "town_6_walls"),
    ("town_7_alley", "town_6_alley"),
]


def fix_khalahar_eps_and_passages(dst_scn, out_objs, tail, ver, props_lower):
    """Ensure Khalahar has full Warband town passages (2,4,5,6,7), merchant EPs (9,10,12), and siege/alley EPs."""
    have_eps = {o[4] for o in out_objs if o[0] == 1}
    have_pass = {o[5] for o in out_objs if o[0] == 5}

    if dst_scn == "town_7_center":
        # Anchor missing doors & merchants cleanly along Khalahar's main plaza/harbor (near EP 0 at 435.2, 450.0, 2.3)
        ep_specs = [
            (2,  438.5, 444.0, 2.3),  # Castle keep exit EP
            (4,  428.0, 452.0, 2.3),  # Tavern exit EP
            (5,  424.0, 446.0, 2.2),  # Store exit EP
            (6,  441.0, 456.0, 2.4),  # Arena exit EP
            (7,  432.0, 458.0, 2.4),  # Prison exit EP
            (9,  426.5, 443.0, 2.2),  # Weapon merchant
            (10, 429.5, 443.0, 2.2),  # Armor merchant
            (12, 439.5, 449.5, 2.3),  # Horse merchant
        ]
        for eno, x, y, z in ep_specs:
            if eno not in have_eps:
                out_objs.append(make_ep_obj(eno, x, y, z))
        pass_specs = [
            (2, 439.5, 443.0, 3.0),  # Castle door passage
            (4, 427.0, 453.0, 3.0),  # Tavern door passage
            (5, 423.0, 445.0, 2.9),  # Store door passage
            (6, 442.0, 457.0, 3.1),  # Arena door passage
            (7, 431.0, 459.0, 3.1),  # Prison door passage
        ]
        for v2, x, y, z in pass_specs:
            if v2 not in have_pass:
                out_objs.append(make_passage_obj(v2, x, y, z))

    elif dst_scn == "town_7_walls":
        if 3 not in have_eps:
            ref = next((o for o in out_objs if o[0] == 1 and o[4] in (10, 11, 0)), None)
            rx, ry, rz = get_pos(ref) if ref else (435.0, 450.0, 2.5)
            out_objs.append(make_ep_obj(3, rx + 3.0, ry, rz))

    elif dst_scn == "town_7_alley":
        ensure_alley_eps(out_objs, (1, 2, 9))

    return out_objs, tail


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print("[SKIP] inject_k1_town7_uxkhal.py: SceneObj/ not present.")
        return
    if not os.path.isdir(SAYAZN_SCO_DIR):
        print(f"[SKIP] inject_k1_town7_uxkhal.py: donor {SAYAZN_SCO_DIR} missing.")
        return

    _, props_lower = load_id_map(ID_PROPS_PATH)
    total, total_props, total_items = 0, 0, 0
    for dst_scn, src_scn in SCO_PAIRS:
        done, props, items = deploy_direct_pair(
            SAYAZN_SCO_DIR,
            dst_scn,
            src_scn,
            props_lower,
            tag="K1-Uxkhal",
            post_transform=fix_khalahar_eps_and_passages,
        )
        total += done
        total_props += props
        total_items += items

    print(
        f"[K1-Uxkhal (town_7 <- Sayazn Khalahar)] deployed {total} .sco files "
        f"({total_props} props remapped, {total_items} items dropped)."
    )


if __name__ == "__main__":
    main()
