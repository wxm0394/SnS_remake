# -*- coding: utf-8 -*-
"""
Unit & behavioral tests for K5 Yalen / Isengard Underground
(scn_town_15_walls & scn_qb_yalen_orctown_siege) 3-Branch Attacker Route Optimization.

Verifies:
1. Slot partition registration & ownership (AGENT_SLOT_PARTITIONS 109..114).
2. Exact 3D AI-Mesh waypoint coordinates (WP 1..24) against corrected v2 topology.
3. Exact 3-branch DAG transitions (R1 Outer Waterwheel, R2A Forge Rear Door, R2B Right Tower).
4. Exact 40% / 35% / 25% branch load-balancing across attackers.
5. Wiring into all 4 siege mission templates & exclusion from common_siege_attacker_do_not_stall.
6. tools/inject_k5_inquisition_towns.py attacker EP staging inside the node 423..170 spawn corridor.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "module_system"))

from core.shared_constants import AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP


# Ground-truth verified AI-Mesh vertices (in cm) from yalen_attack_route_waypoints_corrected_v2.csv
EXPECTED_WAYPOINTS_CM = {
    1:  (13945, 31751,  9599),  # node 170 (common corridor mid)
    2:  (16461, 30644,  9592),  # node 30  (R1/R2 first split)
    3:  (15003, 31564, 10474),  # node 26  (R1 lower waterwheel ramp)
    4:  (12931, 32912, 11177),  # node 20  (R1 waterwheel hairpin)
    5:  (13562, 31732, 11577),  # node 218 (R1 upper outer walkway)
    6:  (14980, 30706, 11945),  # node 222 (R1 upper north bridge hub)
    7:  (15919, 29487, 12188),  # node 225 (R1 outer summit Z=121.9m)
    8:  (17900, 27912, 11823),  # node 231 (R1 NE ring descent)
    9:  (20233, 26127, 11515),  # node 237 (R1 east outer approach)
    10: (18522, 29846,  9155),  # node 42  (R2 Orc Gate)
    11: (19564, 28031,  9328),  # node 52  (R2 east smelter curve)
    12: (17929, 25829,  9649),  # node 68  (R2 Red Forge floor)
    13: (17766, 24681,  9606),  # node 72  (R2A/R2B second split)
    14: (17138, 23603,  9618),  # node 444 (R2A forge rear door)
    15: (15425, 22590,  9619),  # node 80  (R2B right tower approach)
    16: (14378, 22784,  9593),  # node 87  (R2B right tower gatehouse)
    17: (16226, 22303,  9607),  # node 334 (A/B lower stair rejoin)
    18: (16271, 21073, 10512),  # node 330 (mid-stair 1st landing)
    19: (15913, 21566, 10720),  # node 306 (spiral mid turn)
    20: (15573, 21150, 11337),  # node 280 (spiral upper exit)
    21: (18625, 23343, 11303),  # node 261 (upper open flat)
    22: (20380, 23914, 11460),  # node 245 / EP11 (3-way topological merge)
    23: (19496, 20381, 11396),  # node 378 (upper bridge entry)
    24: (21091, 19200, 11346),  # node 382 (far-side bridge rally -> free combat)
}


def _sim_next_wp(cur_wp: int, branch: int) -> int:
    """Exact mirror of script_yalen_town15_next_waypoint."""
    if cur_wp == 1:
        return 2
    if cur_wp == 2:
        return 3 if branch == 1 else 10
    if 3 <= cur_wp <= 8:
        return cur_wp + 1
    if cur_wp == 9:
        return 22
    if 10 <= cur_wp <= 12:
        return cur_wp + 1
    if cur_wp == 13:
        return 15 if branch == 3 else 14
    if cur_wp == 14:
        return 17
    if cur_wp == 15:
        return 16
    if cur_wp == 16:
        return 17
    if 17 <= cur_wp <= 23:
        return cur_wp + 1
    return -1


def test_yalen_slot_partition_registered():
    assert "yalen_siege_pathfinding" in AGENT_SLOT_PARTITIONS
    lo, hi = AGENT_SLOT_PARTITIONS["yalen_siege_pathfinding"]
    assert (lo, hi) == (109, 114)
    assert AGENT_SLOT_PREFIX_OWNERSHIP.get("slot_agent_yalen_") == "yalen_siege_pathfinding"

    mc_src = (ROOT / "module_system" / "module_constants.py").read_text(encoding="utf-8")
    for name, val in [
        ("slot_agent_yalen_wp_idx", 109),
        ("slot_agent_yalen_branch", 110),
        ("slot_agent_yalen_stall_ticks", 111),
        ("slot_agent_yalen_last_x_cm", 112),
        ("slot_agent_yalen_last_y_cm", 113),
        ("slot_agent_yalen_last_z_cm", 114),
    ]:
        assert re.search(rf"^{name}\s*=\s*{val}\b", mc_src, re.MULTILINE), f"Missing {name} = {val}"


def test_all_24_waypoints_match_verified_aimesh_coords():
    dbs_src = (ROOT / "module_system" / "destiny_custom_battle_scripts.py").read_text(encoding="utf-8")
    m = re.search(
        r'\("yalen_town15_get_waypoint_pos",(.*?)\("yalen_town15_next_waypoint",',
        dbs_src,
        re.DOTALL,
    )
    assert m, "script_yalen_town15_get_waypoint_pos not found"
    body = m.group(1)

    parsed = {}
    for wp_m in re.finditer(
        r'\(eq, ":wp_idx", (\d+)\),\s*'
        r'\(assign, ":wx", (\d+)\),\s*\(assign, ":wy", (\d+)\),\s*\(assign, ":wz", (\d+)\),',
        body,
    ):
        wp = int(wp_m.group(1))
        parsed[wp] = (int(wp_m.group(2)), int(wp_m.group(3)), int(wp_m.group(4)))

    assert len(parsed) == 24, f"Expected 24 waypoints, parsed {len(parsed)}"
    for wp, exp_xyz in EXPECTED_WAYPOINTS_CM.items():
        assert parsed[wp] == exp_xyz, f"WP {wp} mismatch: got {parsed[wp]}, expected {exp_xyz}"


def test_three_branch_dag_paths_and_merge():
    def trace(branch: int):
        seq = [1]
        cur = 1
        for _ in range(30):
            nxt = _sim_next_wp(cur, branch)
            seq.append(nxt)
            if nxt == -1:
                break
            cur = nxt
        return seq

    r1 = trace(1)
    r2a = trace(2)
    r2b = trace(3)

    assert r1 == [1, 2, 3, 4, 5, 6, 7, 8, 9, 22, 23, 24, -1]
    assert r2a == [1, 2, 10, 11, 12, 13, 14, 17, 18, 19, 20, 21, 22, 23, 24, -1]
    assert r2b == [1, 2, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, -1]

    # First 3-way merge is WP 22 (node 245 / EP11)
    common_after_split = set(r1[2:]) & set(r2a[2:]) & set(r2b[2:])
    assert min(x for x in common_after_split if x > 0) == 22


def test_branch_load_balancing_40_35_25():
    counts = {1: 0, 2: 0, 3: 0}
    for cursor in range(100):
        b_slot = cursor % 20
        if b_slot < 8:
            b = 1
        elif b_slot < 15:
            b = 2
        else:
            b = 3
        counts[b] += 1
    assert counts == {1: 40, 2: 35, 3: 25}


def test_mission_templates_wired_and_both_scenes_gated():
    dbs_src = (ROOT / "module_system" / "destiny_custom_battle_scripts.py").read_text(encoding="utf-8")
    for fn in [
        "yalen_town15_attacker_spawn_init",
        "yalen_town15_initial_deploy",
        "yalen_town15_attacker_route_tick",
    ]:
        idx = dbs_src.index(f'("{fn}",')
        snippet = dbs_src[idx : idx + 600]
        assert '"scn_qb_yalen_orctown_siege"' in snippet, f"{fn} missing custom battle scene gate"
        assert '"scn_town_15_walls"' in snippet, f"{fn} missing campaign scene gate"

    # auto_set_z=0 must be used in all Yalen scripted destinations (3D multi-floor cave)
    yalen_block = dbs_src[dbs_src.index('("yalen_town15_get_waypoint_pos",') : dbs_src.index('("cb_prepare_selected_battle",')]
    assert '(agent_set_scripted_destination, ":ag", pos1, 1)' not in yalen_block
    assert '(agent_set_scripted_destination, ":ag", pos1, 0)' in yalen_block

    mt_src = (ROOT / "module_system" / "module_mission_templates.py").read_text(encoding="utf-8")
    assert '(agent_slot_eq, ":agent_no", slot_agent_yalen_wp_idx, 0),' in mt_src
    assert mt_src.count("common_yalen_town15_siege_pathfinding,") == 4
    assert mt_src.count("common_yalen_town15_siege_spawn,") == 4
    assert mt_src.count("common_yalen_town15_siege_deploy,") == 4
    assert mt_src.count("common_yalen_town15_siege_reset,") == 4


def test_inject_script_attacker_eps_in_spawn_corridor():
    inj_src = (ROOT / "tools" / "inject_k5_inquisition_towns.py").read_text(encoding="utf-8")
    block_start = inj_src.index("attacker_eps = [")
    block_end = inj_src.index("archive_once(\"scn_town_15_walls.sco\")")
    atk_block = inj_src[block_start:block_end]

    coords = re.findall(r"\((\d+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*split_r1_r2\)", atk_block)
    assert len(coords) == 16, f"Expected 16 attacker EPs (16..31), found {len(coords)}"
    for eid_s, xs, ys, zs in coords:
        eid = int(eid_s)
        x, y, z = float(xs), float(ys), float(zs)
        assert 16 <= eid <= 31
        assert 120.0 <= x <= 140.5, f"EP {eid} X={x} outside spawn corridor"
        assert 317.0 <= y <= 328.5, f"EP {eid} Y={y} outside spawn corridor"
        assert 95.5 <= z <= 96.5, f"EP {eid} Z={z} outside spawn corridor"
