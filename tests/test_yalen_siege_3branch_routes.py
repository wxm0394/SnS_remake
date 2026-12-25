# -*- coding: utf-8 -*-
"""
Unit & behavioral tests for K5 Yalen / Isengard Underground
(scn_town_15_walls & scn_qb_yalen_orctown_siege) 3-Branch Attacker Route Optimization.

Verifies directly against committed ground-truth geometry (docs/yalen_routes/*.csv & *.json)
and parses actual Module System script ASTs (no hand-written mirrors):
1. Slot partition registration & ownership (AGENT_SLOT_PARTITIONS 109..114).
2. All 24 waypoints in script_yalen_town15_get_waypoint_pos match verified CSV AI-Mesh vertices
   (<= 1cm) AND preserve strict monotonic order along R1 / R2A / R2B.
3. Actual script_yalen_town15_next_waypoint AST transitions produce exact 3-branch DAG & WP22 merge.
4. Actual 20-slot interleaved scheduler in script_yalen_town15_attacker_spawn_init maintains
   within +/-1 of 40%/35%/25% across EVERY prefix k=3..20, 30, 50, 100 (all 3 active by unit #3).
5. Two-stage stair-safe stall recovery & mission_timer_a>=3 player override decoupling.
6. Four siege mission templates wired, both scenes gated, and BOTH EP 0..3 & EP 16..31 in
   tools/inject_k5_inquisition_towns.py staged inside the node 423..170 common spawn corridor.
"""

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "module_system"))

from core.shared_constants import AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP

TOPOLOGY_JSON = ROOT / "docs" / "yalen_routes" / "yalen_attack_route_topology_corrected_v2.json"
WAYPOINTS_CSV = ROOT / "docs" / "yalen_routes" / "yalen_attack_route_waypoints_corrected_v2.csv"

# Map WP index (1..24) -> expected AI-Mesh vertex ID in the committed CSV/JSON
WP_TO_VERTEX = {
    1: 170, 2: 30,
    3: 26, 4: 20, 5: 218, 6: 222, 7: 225, 8: 231, 9: 237,
    10: 42, 11: 52, 12: 68, 13: 72,
    14: 444,
    15: 80, 16: 87,
    17: 334, 18: 330, 19: 306, 20: 280, 21: 261,
    22: 245, 23: 378, 24: 382,
}


def _load_csv_vertices():
    """Load ground-truth vertex XYZ (in cm) and per-route ordered vertex lists from committed CSV."""
    vert_cm = {}
    route_seqs = {}
    with WAYPOINTS_CSV.open("r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            r = row["route"]
            v = int(row["mesh_vertex"])
            xyz_cm = (
                int(round(float(row["x_m"]) * 100)),
                int(round(float(row["y_m"]) * 100)),
                int(round(float(row["z_m"]) * 100)),
            )
            vert_cm[v] = xyz_cm
            route_seqs.setdefault(r, []).append(v)
    return vert_cm, route_seqs


def _extract_script_block(script_name: str, next_script_name: str) -> str:
    dbs_src = (ROOT / "module_system" / "destiny_custom_battle_scripts.py").read_text(encoding="utf-8")
    m = re.search(
        rf'\("{re.escape(script_name)}",(.*?)\("{re.escape(next_script_name)}",',
        dbs_src,
        re.DOTALL,
    )
    assert m, f"Could not extract script block {script_name}..{next_script_name}"
    return m.group(1)


def _eval_actual_next_waypoint_script(cur_wp: int, branch: int) -> int:
    """
    Parse and evaluate the ACTUAL try_begin/else_try branches inside
    script_yalen_town15_next_waypoint directly from destiny_custom_battle_scripts.py.
    """
    body = _extract_script_block("yalen_town15_next_waypoint", "yalen_town15_attacker_spawn_init")
    # Split top-level (try_begin) .. (else_try) .. (try_end) inside the script
    # Parse each top-level case sequentially
    branches_raw = re.split(r"\n    \(else_try\),\n", body.split("(try_begin),\n", 1)[1].rsplit("\n    (try_end),", 1)[0])
    for blk in branches_raw:
        # Match condition on :cur_wp
        m_eq = re.search(r'\(eq, ":cur_wp", (\d+)\)', blk)
        m_bet = re.search(r'\(is_between, ":cur_wp", (\d+), (\d+)\)', blk)
        matched = False
        if m_eq:
            matched = (cur_wp == int(m_eq.group(1)))
        elif m_bet:
            matched = (int(m_bet.group(1)) <= cur_wp < int(m_bet.group(2)))
        else:
            # Final fallback else_try
            matched = True

        if not matched:
            continue

        # Nested branch split check?
        if "(try_begin)," in blk:
            nested = blk.split("(try_begin),", 1)[1].rsplit("(try_end),", 1)[0]
            sub_a, sub_b = nested.split("(else_try),", 1)
            if "YALEN_BRANCH_R1_WATERWHEEL" in sub_a:
                chosen = sub_a if branch == 1 else sub_b
            elif "YALEN_BRANCH_R2B_RIGHT_TOWER" in sub_a:
                chosen = sub_a if branch == 3 else sub_b
            else:
                raise AssertionError(f"Unexpected nested branch condition in: {blk}")
            m_asg = re.search(r"\(assign, reg0, (-?\d+)\)", chosen)
            assert m_asg
            return int(m_asg.group(1))

        m_add = re.search(r'\(store_add, reg0, ":cur_wp", 1\)', blk)
        if m_add:
            return cur_wp + 1
        m_asg = re.search(r"\(assign, reg0, (-?\d+)\)", blk)
        assert m_asg, f"Unrecognized action in block: {blk}"
        return int(m_asg.group(1))
    raise AssertionError(f"No branch matched cur_wp={cur_wp}, branch={branch}")


def _parse_actual_interleaved_schedule():
    """Parse actual b_slot -> branch mapping directly from script_yalen_town15_attacker_spawn_init."""
    body = _extract_script_block("yalen_town15_attacker_spawn_init", "yalen_town15_initial_deploy")
    m = re.search(
        r'\(store_mod, ":b_slot", "\$g_yalen_branch_cursor", 20\),\s*'
        r'\(val_add, "\$g_yalen_branch_cursor", 1\),\s*'
        r'\(try_begin\)(.*?)\(try_end\),',
        body,
        re.DOTALL,
    )
    assert m, "Could not locate 20-slot branch scheduler in script_yalen_town15_attacker_spawn_init"
    sched_block = m.group(1)
    parts = sched_block.split("(else_try)")
    assert len(parts) == 3, f"Expected 3 branch clauses, got {len(parts)}"

    r2b_slots = {int(x) for x in re.findall(r'eq, ":b_slot", (\d+)', parts[0])}
    r2a_slots = {int(x) for x in re.findall(r'eq, ":b_slot", (\d+)', parts[1])}
    assert "YALEN_BRANCH_R2B_RIGHT_TOWER" in parts[0]
    assert "YALEN_BRANCH_R2A_FORGE_REAR" in parts[1]
    assert "YALEN_BRANCH_R1_WATERWHEEL" in parts[2]
    assert r2b_slots.isdisjoint(r2a_slots)

    mapping = {}
    for s in range(20):
        if s in r2b_slots:
            mapping[s] = 3
        elif s in r2a_slots:
            mapping[s] = 2
        else:
            mapping[s] = 1
    return mapping


def test_committed_ground_truth_topology_present():
    assert TOPOLOGY_JSON.is_file(), "Missing committed docs/yalen_routes topology JSON"
    assert WAYPOINTS_CSV.is_file(), "Missing committed docs/yalen_routes waypoints CSV"
    topo = json.loads(TOPOLOGY_JSON.read_text(encoding="utf-8"))
    assert topo["corrected_topology"]["first_split"]["vertex"] == 30
    assert topo["corrected_topology"]["second_split"]["vertex"] == 72
    assert topo["corrected_topology"]["A_B_rejoin"]["vertex"] == 334
    assert topo["corrected_topology"]["all_three_graph_merge"]["vertex"] == 245


def test_yalen_slot_partition_registered():
    assert "yalen_siege_pathfinding" in AGENT_SLOT_PARTITIONS
    assert AGENT_SLOT_PARTITIONS["yalen_siege_pathfinding"] == (109, 114)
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


def test_all_24_waypoints_match_committed_csv_and_route_order():
    vert_cm, route_seqs = _load_csv_vertices()
    body = _extract_script_block("yalen_town15_get_waypoint_pos", "yalen_town15_next_waypoint")

    parsed = {}
    for wp_m in re.finditer(
        r'\(eq, ":wp_idx", (\d+)\),\s*'
        r'\(assign, ":wx", (\d+)\),\s*\(assign, ":wy", (\d+)\),\s*\(assign, ":wz", (\d+)\),',
        body,
    ):
        parsed[int(wp_m.group(1))] = (int(wp_m.group(2)), int(wp_m.group(3)), int(wp_m.group(4)))

    assert len(parsed) == 24, f"Expected 24 waypoints, parsed {len(parsed)}"
    for wp, vid in WP_TO_VERTEX.items():
        got = parsed[wp]
        exp = vert_cm[vid]
        for axis in range(3):
            assert abs(got[axis] - exp[axis]) <= 1, f"WP {wp} (node {vid}) mismatch: got {got}, csv {exp}"

    # Verify each branch's actual DAG sequence appears monotonically in the committed CSV route
    route_map = {
        1: "R1_outer_waterwheel",
        2: "R2A_forge_rear_door",
        3: "R2B_right_tower",
    }
    for branch_id, route_name in route_map.items():
        seq_verts = route_seqs[route_name]
        cur = 1
        last_pos = -1
        for _ in range(30):
            vid = WP_TO_VERTEX[cur]
            # Find next occurrence of vid after last_pos
            pos = seq_verts.index(vid, last_pos + 1)
            assert pos > last_pos
            last_pos = pos
            nxt = _eval_actual_next_waypoint_script(cur, branch_id)
            if nxt == -1:
                break
            cur = nxt


def test_actual_next_waypoint_ast_dag_and_merge():
    def trace(branch: int):
        seq = [1]
        cur = 1
        for _ in range(30):
            nxt = _eval_actual_next_waypoint_script(cur, branch)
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

    common_after_split = set(r1[2:]) & set(r2a[2:]) & set(r2b[2:])
    assert min(x for x in common_after_split if x > 0) == 22


def test_interleaved_40_35_25_schedule_small_waves_and_full_cycle():
    mapping = _parse_actual_interleaved_schedule()
    targets = {1: 0.40, 2: 0.35, 3: 0.25}

    # First 3 units must activate ALL THREE routes immediately (zero first-wave skew)
    first_three = [mapping[0], mapping[1], mapping[2]]
    assert set(first_three) == {1, 2, 3}, f"First 3 units did not cover all 3 routes: {first_three}"

    # Every prefix k in 3..20, 30, 50, 100 must stay within +/-1 of exact target ratio
    for k in list(range(3, 21)) + [30, 50, 100]:
        counts = {1: 0, 2: 0, 3: 0}
        for i in range(k):
            counts[mapping[i % 20]] += 1
        for b, ratio in targets.items():
            expected = k * ratio
            assert abs(counts[b] - expected) <= 1.0 + 1e-9, (
                f"Prefix k={k} branch {b} skewed: got {counts[b]}, expected {expected:.2f}"
            )
        if k % 20 == 0:
            assert counts == {1: int(k * 0.40), 2: int(k * 0.35), 3: int(k * 0.25)}


def test_two_stage_stair_safe_stall_and_player_override_decoupling():
    tick_body = _extract_script_block("yalen_town15_attacker_route_tick", "cb_prepare_selected_battle")

    # Player override must gate on mission_timer_a >= 3 and explicit hold/follow/stand_ground
    assert '(store_mission_timer_a, ":m_sec"),' in tick_body
    assert '(ge, ":m_sec", 3),' in tick_body
    assert '(this_or_next|eq, ":mord", mordr_hold),' in tick_body
    assert '(this_or_next|eq, ":mord", mordr_follow),' in tick_body
    assert '(eq, ":mord", mordr_stand_ground),' in tick_body

    # Two-stage stall recovery: soft nudge at 4s, floor-gated conditional advance at 8s
    assert '(eq, ":stalls", 4),' in tick_body
    assert '(ge, ":stalls", 8),' in tick_body
    assert '(is_between, ":wp_idx", 17, 21),' in tick_body
    assert '(le, ":wp_dz", 250),' in tick_body
    assert '(eq, ":soft_nudge", 1),' in tick_body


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
    yalen_block = dbs_src[
        dbs_src.index('("yalen_town15_get_waypoint_pos",') : dbs_src.index('("cb_prepare_selected_battle",')
    ]
    assert '(agent_set_scripted_destination, ":ag", pos1, 1)' not in yalen_block
    assert '(agent_set_scripted_destination, ":ag", pos1, 0)' in yalen_block

    mt_src = (ROOT / "module_system" / "module_mission_templates.py").read_text(encoding="utf-8")
    assert '(agent_slot_eq, ":agent_no", slot_agent_yalen_wp_idx, 0),' in mt_src
    assert mt_src.count("common_yalen_town15_siege_pathfinding,") == 4
    assert mt_src.count("common_yalen_town15_siege_spawn,") == 4
    assert mt_src.count("common_yalen_town15_siege_deploy,") == 4
    assert mt_src.count("common_yalen_town15_siege_reset,") == 4


def test_inject_script_attacker_eps_0_to_3_and_16_to_31_in_spawn_corridor():
    inj_src = (ROOT / "tools" / "inject_k5_inquisition_towns.py").read_text(encoding="utf-8")

    # Custom battle / shared attacker EPs 16..31
    atk_block = inj_src[inj_src.index("attacker_eps = [") : inj_src.index('archive_once("scn_town_15_walls.sco")')]
    coords_16_31 = re.findall(r"\((\d+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*split_r1_r2\)", atk_block)
    assert len(coords_16_31) == 16, f"Expected 16 attacker EPs (16..31), found {len(coords_16_31)}"
    for eid_s, xs, ys, zs in coords_16_31:
        eid, x, y, z = int(eid_s), float(xs), float(ys), float(zs)
        assert 16 <= eid <= 31
        assert 120.0 <= x <= 140.5 and 317.0 <= y <= 328.5 and 95.5 <= z <= 96.5

    # Campaign walls EPs 0..3
    walls_block = inj_src[inj_src.index("walls_eps = [") : inj_src.index("for eid, x, y, z, fxy in walls_eps:")]
    coords_0_3 = re.findall(r"\((\d+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*split_r1_r2\)", walls_block)
    assert len(coords_0_3) == 4, f"Expected 4 campaign attacker EPs (0..3), found {len(coords_0_3)}"
    for eid_s, xs, ys, zs in coords_0_3:
        eid, x, y, z = int(eid_s), float(xs), float(ys), float(zs)
        assert 0 <= eid <= 3
        assert 120.0 <= x <= 140.5 and 317.0 <= y <= 328.5 and 95.5 <= z <= 96.5
