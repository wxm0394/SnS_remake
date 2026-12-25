# -*- coding: utf-8 -*-
"""
Unit & true VM behavioral tests for K5 Yalen / Isengard Underground
(scn_town_15_walls & scn_qb_yalen_orctown_siege) 3-Branch Attacker Route Optimization.

Directly imports the real Module System script tuples from destiny_custom_battle_scripts
and executes them inside a deterministic Warband opcode VM (zero regex execution mirrors):
1. Slot partition registration & ownership (AGENT_SLOT_PARTITIONS 109..114).
2. All 24 waypoints in script_yalen_town15_get_waypoint_pos match committed CSV vertices
   (<= 1cm) AND preserve strict monotonic order along R1 / R2A / R2B.
3. Real VM execution of script_yalen_town15_next_waypoint produces exact 3-branch DAG & WP22 merge.
4. Real VM execution of script_yalen_town15_attacker_spawn_init verifies interleaved 8:7:5
   scheduling stays within +/-1 of 40%/35%/25% across EVERY prefix k=3..20, 30, 50, 100.
5. Real VM behavioral simulation of script_yalen_town15_attacker_route_tick +
   common_yalen_town15_siege_player_order covering:
   - WP17 stair entry (low-floor unit stalled 8s cannot skip to WP18)
   - WP18/WP19 adjacent landings (requires 3.5m 2D & |dz|<=3.0m)
   - WP20 stair exit (directly beneath in XY on lower floor cannot cross floors)
   - WP23-24 bridge (soft nudge strictly bounded to +/-45cm XY, exact Z preserved)
   - Belfry template periodic mordr_stand_ground NEVER triggers player override, while
     explicit player ti_on_order_issued(mordr_hold/stand_ground) overrides and
     ti_on_order_issued(mordr_charge) resumes 3-branch routing.
6. Four siege mission templates wired & BOTH EP 0..3 and EP 16..31 in inject script verified.
"""

import csv
import json
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "module_system"))

from core.shared_constants import AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP
from header_operations import *
from header_mission_templates import *
from module_constants import (
    slot_agent_is_in_scripted_mode,
    slot_agent_yalen_wp_idx,
    slot_agent_yalen_branch,
    slot_agent_yalen_stall_ticks,
    slot_agent_yalen_last_x_cm,
    slot_agent_yalen_last_y_cm,
    slot_agent_yalen_last_z_cm,
    YALEN_BRANCH_R1_WATERWHEEL,
    YALEN_BRANCH_R2A_FORGE_REAR,
    YALEN_BRANCH_R2B_RIGHT_TOWER,
)
import destiny_custom_battle_scripts as dcbs
import module_mission_templates as mmt

TOPOLOGY_JSON = ROOT / "docs" / "yalen_routes" / "yalen_attack_route_topology_corrected_v2.json"
WAYPOINTS_CSV = ROOT / "docs" / "yalen_routes" / "yalen_attack_route_waypoints_corrected_v2.csv"

WP_TO_VERTEX = {
    1: 170, 2: 30,
    3: 26, 4: 20, 5: 218, 6: 222, 7: 225, 8: 231, 9: 237,
    10: 42, 11: 52, 12: 68, 13: 72,
    14: 444,
    15: 80, 16: 87,
    17: 334, 18: 330, 19: 306, 20: 280, 21: 261,
    22: 245, 23: 378, 24: 382,
}


# ---------------------------------------------------------------------------
# Minimal deterministic Warband MS VM executing real script tuples directly
# ---------------------------------------------------------------------------
class WarbandMiniVM:
    def __init__(self, scripts_by_name, scene="scn_town_15_walls", seed=42):
        self.scripts = scripts_by_name
        self.scene = scene
        self.rng = random.Random(seed)
        self.globals = {
            "$attacker_team": 1,
            "$attacker_team_2": -1,
            "$g_yalen_branch_cursor": 0,
            "$g_yalen_player_cmd_override_mask": 0,
        }
        self.regs = {i: 0 for i in range(64)}
        self.pos = {i: [0, 0, 0] for i in range(64)}
        self.agents = {}
        self.player_agent = 0
        self.team_orders = {}  # (team, cls) -> mordr
        self.listening_classes = set()  # (team, cls)
        self.mission_timer_a = 10
        self.scripted_dest_log = []  # (ag, (x, y, z), auto_set_z)

    def add_agent(self, ag_id, team, xyz_cm, cls=0, alive=True, human=True):
        self.agents[ag_id] = {
            "team": team,
            "pos": list(xyz_cm),
            "cls": cls,
            "alive": alive,
            "human": human,
            "slots": {},
            "scripted_dest": None,
        }

    def _get(self, operand, locals_map):
        if isinstance(operand, str):
            if operand.startswith(":"):
                return locals_map.get(operand, 0)
            if operand.startswith("$"):
                return self.globals.get(operand, 0)
            return operand
        if operand in (reg0,):
            return self.regs[0]
        return operand

    def _set(self, operand, val, locals_map):
        if isinstance(operand, str):
            if operand.startswith(":"):
                locals_map[operand] = val
                return
            if operand.startswith("$"):
                self.globals[operand] = val
                return
        if operand == reg0:
            self.regs[0] = val
            return
        raise AssertionError(f"Unsupported write target: {operand!r}")

    def _eval_cond(self, op, args, locals_map):
        is_neg = bool(op & neg)
        base = op & ~(neg | this_or_next)
        res = False
        if base == eq:
            res = self._get(args[0], locals_map) == self._get(args[1], locals_map)
        elif base == neq:
            res = self._get(args[0], locals_map) != self._get(args[1], locals_map)
        elif base == lt:
            res = self._get(args[0], locals_map) < self._get(args[1], locals_map)
        elif base == le:
            res = self._get(args[0], locals_map) <= self._get(args[1], locals_map)
        elif base == gt:
            res = self._get(args[0], locals_map) > self._get(args[1], locals_map)
        elif base == ge:
            res = self._get(args[0], locals_map) >= self._get(args[1], locals_map)
        elif base == is_between:
            v = self._get(args[0], locals_map)
            res = self._get(args[1], locals_map) <= v < self._get(args[2], locals_map)
        elif base == agent_is_alive:
            ag = self._get(args[0], locals_map)
            res = ag in self.agents and self.agents[ag]["alive"]
        elif base == agent_is_human:
            ag = self._get(args[0], locals_map)
            res = ag in self.agents and self.agents[ag]["human"]
        elif base == agent_slot_eq:
            ag = self._get(args[0], locals_map)
            sl = self._get(args[1], locals_map)
            res = self.agents[ag]["slots"].get(sl, 0) == self._get(args[2], locals_map)
        elif base == class_is_listening_order:
            tm = self._get(args[0], locals_map)
            cls = self._get(args[1], locals_map)
            res = (tm, cls) in self.listening_classes
        else:
            raise AssertionError(f"Unsupported condition opcode: {base}")
        return (not res) if is_neg else res

    def _is_cond_op(self, op):
        base = op & ~(neg | this_or_next)
        return base in (eq, neq, lt, le, gt, ge, is_between, agent_is_alive, agent_is_human, agent_slot_eq, class_is_listening_order)

    def _find_block_structure(self, ops, start_idx):
        """Return (branches_list, end_idx) for try_begin or (body, end_idx) for try_for_agents."""
        depth = 0
        branches = []
        cur = []
        i = start_idx + 1
        while i < len(ops):
            stmt = ops[i]
            opc = stmt if isinstance(stmt, int) else stmt[0]
            if opc in (try_begin, try_for_agents, try_for_range):
                depth += 1
                cur.append(stmt)
            elif opc == else_try and depth == 0:
                branches.append(cur)
                cur = []
            elif opc == try_end:
                if depth == 0:
                    branches.append(cur)
                    return branches, i
                depth -= 1
                cur.append(stmt)
            else:
                cur.append(stmt)
            i += 1
        raise AssertionError("Unclosed try block")

    def exec_block(self, ops, locals_map, params=()):
        i = 0
        or_acc = False
        in_or = False
        while i < len(ops):
            stmt = ops[i]
            opc, args = (stmt, ()) if isinstance(stmt, int) else (stmt[0], stmt[1:])

            if opc == try_begin:
                branches, end_i = self._find_block_structure(ops, i)
                for br in branches:
                    if self.exec_block(br, locals_map, params):
                        break
                i = end_i + 1
                continue

            if opc == try_for_agents:
                branches, end_i = self._find_block_structure(ops, i)
                var_name = args[0]
                for ag_id in sorted(self.agents.keys()):
                    locals_map[var_name] = ag_id
                    self.exec_block(branches[0], locals_map, params)
                i = end_i + 1
                continue

            if opc == try_for_range:
                branches, end_i = self._find_block_structure(ops, i)
                var_name = args[0]
                lo = self._get(args[1], locals_map)
                hi = self._get(args[2], locals_map)
                for val in range(lo, hi):
                    locals_map[var_name] = val
                    self.exec_block(branches[0], locals_map, params)
                i = end_i + 1
                continue

            if self._is_cond_op(opc):
                cval = self._eval_cond(opc, args, locals_map)
                if opc & this_or_next:
                    or_acc = or_acc or cval
                    in_or = True
                else:
                    final = (or_acc or cval) if in_or else cval
                    or_acc = False
                    in_or = False
                    if not final:
                        return False
                i += 1
                continue

            # Action opcodes
            if opc == store_script_param:
                self._set(args[0], params[args[1] - 1], locals_map)
            elif opc == store_trigger_param_1:
                self._set(args[0], params[0], locals_map)
            elif opc == store_trigger_param_2:
                self._set(args[0], params[1], locals_map)
            elif opc == store_current_scene:
                self._set(args[0], self.scene, locals_map)
            elif opc == set_fixed_point_multiplier:
                pass
            elif opc == init_position:
                self.pos[args[0]] = [0, 0, 0]
            elif opc == assign:
                self._set(args[0], self._get(args[1], locals_map), locals_map)
            elif opc == store_add:
                self._set(args[0], self._get(args[1], locals_map) + self._get(args[2], locals_map), locals_map)
            elif opc == store_sub:
                self._set(args[0], self._get(args[1], locals_map) - self._get(args[2], locals_map), locals_map)
            elif opc == store_mod:
                self._set(args[0], self._get(args[1], locals_map) % self._get(args[2], locals_map), locals_map)
            elif opc == val_add:
                self._set(args[0], self._get(args[0], locals_map) + self._get(args[1], locals_map), locals_map)
            elif opc == val_sub:
                self._set(args[0], self._get(args[0], locals_map) - self._get(args[1], locals_map), locals_map)
            elif opc == val_abs:
                self._set(args[0], abs(self._get(args[0], locals_map)), locals_map)
            elif opc == val_lshift:
                self._set(args[0], self._get(args[0], locals_map) << self._get(args[1], locals_map), locals_map)
            elif opc == val_or:
                self._set(args[0], self._get(args[0], locals_map) | self._get(args[1], locals_map), locals_map)
            elif opc == val_and:
                self._set(args[0], self._get(args[0], locals_map) & self._get(args[1], locals_map), locals_map)
            elif opc == store_and:
                self._set(args[0], self._get(args[1], locals_map) & self._get(args[2], locals_map), locals_map)
            elif opc == store_random_in_range:
                lo = self._get(args[1], locals_map)
                hi = self._get(args[2], locals_map)
                self._set(args[0], self.rng.randrange(lo, hi), locals_map)
            elif opc == store_mission_timer_a:
                self._set(args[0], self.mission_timer_a, locals_map)
            elif opc == position_set_x:
                self.pos[args[0]][0] = self._get(args[1], locals_map)
            elif opc == position_set_y:
                self.pos[args[0]][1] = self._get(args[1], locals_map)
            elif opc == position_set_z:
                self.pos[args[0]][2] = self._get(args[1], locals_map)
            elif opc == position_get_x:
                self._set(args[0], self.pos[args[1]][0], locals_map)
            elif opc == position_get_y:
                self._set(args[0], self.pos[args[1]][1], locals_map)
            elif opc == position_get_z:
                self._set(args[0], self.pos[args[1]][2], locals_map)
            elif opc == get_distance_between_positions:
                p1 = self.pos[args[1]]
                p2 = self.pos[args[2]]
                # Warband get_distance_between_positions returns 2D horizontal distance in cm
                d = int(round(math.hypot(p1[0] - p2[0], p1[1] - p2[1])))
                self._set(args[0], d, locals_map)
            elif opc == get_player_agent_no:
                self._set(args[0], self.player_agent, locals_map)
            elif opc == agent_get_team:
                self._set(args[0], self.agents[self._get(args[1], locals_map)]["team"], locals_map)
            elif opc == agent_get_class:
                self._set(args[0], self.agents[self._get(args[1], locals_map)]["cls"], locals_map)
            elif opc == agent_get_position:
                self.pos[args[0]] = list(self.agents[self._get(args[1], locals_map)]["pos"])
            elif opc == agent_set_position:
                self.agents[self._get(args[0], locals_map)]["pos"] = list(self.pos[args[1]])
            elif opc == agent_get_slot:
                ag = self._get(args[1], locals_map)
                sl = self._get(args[2], locals_map)
                self._set(args[0], self.agents[ag]["slots"].get(sl, 0), locals_map)
            elif opc == agent_set_slot:
                ag = self._get(args[0], locals_map)
                sl = self._get(args[1], locals_map)
                self.agents[ag]["slots"][sl] = self._get(args[2], locals_map)
            elif opc == agent_set_scripted_destination:
                ag = self._get(args[0], locals_map)
                p = tuple(self.pos[args[1]])
                auto_z = self._get(args[2], locals_map)
                self.agents[ag]["scripted_dest"] = (p, auto_z)
                self.scripted_dest_log.append((ag, p, auto_z))
            elif opc == agent_clear_scripted_mode:
                ag = self._get(args[0], locals_map)
                self.agents[ag]["scripted_dest"] = None
            elif opc == team_get_movement_order:
                tm = self._get(args[1], locals_map)
                cls = self._get(args[2], locals_map)
                self._set(args[0], self.team_orders.get((tm, cls), mordr_charge), locals_map)
            elif opc == call_script:
                sname = args[0]
                if sname.startswith("script_"):
                    sname = sname[len("script_"):]
                c_params = tuple(self._get(a, locals_map) for a in args[1:])
                self.call(sname, *c_params)
            else:
                raise AssertionError(f"Unsupported action opcode: {opc} ({stmt})")
            i += 1
        return True

    def call(self, script_name, *params):
        ops = self.scripts[script_name]
        self.exec_block(ops, {}, params)

    def fire_trigger(self, trigger_tuple, *params):
        _ti, _delay, _rearm, conds, conseqs = trigger_tuple
        locs = {}
        if self.exec_block(conds, locs, params):
            self.exec_block(conseqs, locs, params)


def _get_yalen_scripts():
    return {name: body for name, body in dcbs.DESTINY_CUSTOM_BATTLE_SCRIPTS if name.startswith("yalen_town15_")}


def _load_csv_vertices():
    vert_cm = {}
    route_seqs = {}
    with WAYPOINTS_CSV.open("r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            r = row["route"]
            v = int(row["mesh_vertex"])
            vert_cm[v] = (
                int(round(float(row["x_m"]) * 100)),
                int(round(float(row["y_m"]) * 100)),
                int(round(float(row["z_m"]) * 100)),
            )
            route_seqs.setdefault(r, []).append(v)
    return vert_cm, route_seqs


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def test_committed_ground_truth_topology_present():
    assert TOPOLOGY_JSON.is_file()
    assert WAYPOINTS_CSV.is_file()
    topo = json.loads(TOPOLOGY_JSON.read_text(encoding="utf-8"))
    assert topo["corrected_topology"]["first_split"]["vertex"] == 30
    assert topo["corrected_topology"]["second_split"]["vertex"] == 72
    assert topo["corrected_topology"]["A_B_rejoin"]["vertex"] == 334
    assert topo["corrected_topology"]["all_three_graph_merge"]["vertex"] == 245


def test_yalen_slot_partition_registered():
    assert AGENT_SLOT_PARTITIONS.get("yalen_siege_pathfinding") == (109, 114)
    assert AGENT_SLOT_PREFIX_OWNERSHIP.get("slot_agent_yalen_") == "yalen_siege_pathfinding"


def test_vm_all_24_waypoints_match_csv_and_monotonic_order():
    vert_cm, route_seqs = _load_csv_vertices()
    vm = WarbandMiniVM(_get_yalen_scripts())

    for wp, vid in WP_TO_VERTEX.items():
        vm.call("yalen_town15_get_waypoint_pos", wp)
        got = tuple(vm.pos[pos1])
        exp = vert_cm[vid]
        for axis in range(3):
            assert abs(got[axis] - exp[axis]) <= 1, f"WP {wp} (node {vid}): got {got}, csv {exp}"

    for branch_id, route_name in [
        (YALEN_BRANCH_R1_WATERWHEEL, "R1_outer_waterwheel"),
        (YALEN_BRANCH_R2A_FORGE_REAR, "R2A_forge_rear_door"),
        (YALEN_BRANCH_R2B_RIGHT_TOWER, "R2B_right_tower"),
    ]:
        seq_verts = route_seqs[route_name]
        cur, last_pos = 1, -1
        for _ in range(30):
            vid = WP_TO_VERTEX[cur]
            pos_idx = seq_verts.index(vid, last_pos + 1)
            assert pos_idx > last_pos
            last_pos = pos_idx
            vm.call("yalen_town15_next_waypoint", cur, branch_id)
            nxt = vm.regs[0]
            if nxt == -1:
                break
            cur = nxt


def test_vm_three_branch_dag_and_interleaved_40_35_25_schedule():
    vm = WarbandMiniVM(_get_yalen_scripts())

    def trace(branch):
        seq, cur = [1], 1
        for _ in range(30):
            vm.call("yalen_town15_next_waypoint", cur, branch)
            nxt = vm.regs[0]
            seq.append(nxt)
            if nxt == -1:
                break
            cur = nxt
        return seq

    assert trace(1) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 22, 23, 24, -1]
    assert trace(2) == [1, 2, 10, 11, 12, 13, 14, 17, 18, 19, 20, 21, 22, 23, 24, -1]
    assert trace(3) == [1, 2, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, -1]

    # Spawn 100 real attackers via VM and check EVERY prefix k=3..20, 30, 50, 100
    vm.add_agent(0, team=0, xyz_cm=(20239, 24850, 11440))  # defender player
    assigned = []
    for i in range(1, 101):
        vm.add_agent(i, team=1, xyz_cm=(12097, 32770, 9600))
        vm.call("yalen_town15_attacker_spawn_init", i)
        assigned.append(vm.agents[i]["slots"][slot_agent_yalen_branch])

    assert set(assigned[:3]) == {1, 2, 3}
    targets = {1: 0.40, 2: 0.35, 3: 0.25}
    for k in list(range(3, 21)) + [30, 50, 100]:
        counts = {b: assigned[:k].count(b) for b in (1, 2, 3)}
        for b, r in targets.items():
            assert abs(counts[b] - k * r) <= 1.0 + 1e-9, f"k={k} branch {b}: {counts}"
        if k % 20 == 0:
            assert counts == {1: int(k * 0.40), 2: int(k * 0.35), 3: int(k * 0.25)}


def test_vm_behavioral_spiral_stairs_never_skip_floors_wp17_to_wp20():
    vm = WarbandMiniVM(_get_yalen_scripts())
    vm.add_agent(0, team=0, xyz_cm=(20239, 24850, 11440))

    # Scenario A: WP17 stair entry -> low-floor unit stalled 8s below WP18 cannot skip floor
    vm.add_agent(1, team=1, xyz_cm=(16226, 22303, 9607))
    vm.agents[1]["slots"].update({
        slot_agent_yalen_branch: YALEN_BRANCH_R2A_FORGE_REAR,
        slot_agent_yalen_wp_idx: 18,  # targeting WP18 (16271, 21073, 10512), |dz|=905cm > 250cm
        slot_agent_yalen_stall_ticks: 0,
        slot_agent_yalen_last_x_cm: 16226,
        slot_agent_yalen_last_y_cm: 22303,
        slot_agent_yalen_last_z_cm: 9607,
        slot_agent_is_in_scripted_mode: 1,
    })
    for tick in range(1, 10):
        vm.call("yalen_town15_attacker_route_tick")
        # Must NEVER advance to WP19 while still on Z=9607cm!
        assert vm.agents[1]["slots"][slot_agent_yalen_wp_idx] == 18, f"Skipped floor on tick {tick}"
    # Verify stall counter reset back to 2 on tick 8 rather than skipping
    assert vm.agents[1]["slots"][slot_agent_yalen_stall_ticks] < 8

    # Scenario B: WP18 -> WP19 adjacent landings (10512 vs 10720) requires <=3.5m 2D & |dz|<=3.0m
    vm.agents[1]["pos"] = [16271, 21073, 10512]  # exact WP18
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.agents[1]["slots"][slot_agent_yalen_wp_idx] == 19
    # Still at WP18 (distance to WP19 is ~6.1m > 3.5m) -> must NOT prematurely advance to WP20
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.agents[1]["slots"][slot_agent_yalen_wp_idx] == 19

    # Scenario C: WP20 stair exit -> unit directly beneath WP20 in XY (d_xy=50cm) on lower floor (Z=10512, |dz|=825cm)
    vm.agents[1]["slots"][slot_agent_yalen_wp_idx] = 20
    vm.agents[1]["slots"][slot_agent_yalen_stall_ticks] = 0
    vm.agents[1]["pos"] = [15573, 21100, 10512]
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.agents[1]["slots"][slot_agent_yalen_wp_idx] == 20, "Crossed floor on WP20 due to XY proximity!"


def test_vm_behavioral_bridge_wp23_24_soft_nudge_bounded():
    vm = WarbandMiniVM(_get_yalen_scripts(), seed=123)
    vm.add_agent(0, team=0, xyz_cm=(20239, 24850, 11440))
    # Unit stuck 8m before WP23 (19496, 20381, 11396) on same bridge deck
    vm.add_agent(1, team=1, xyz_cm=(19496, 21181, 11396))
    vm.agents[1]["slots"].update({
        slot_agent_yalen_branch: YALEN_BRANCH_R1_WATERWHEEL,
        slot_agent_yalen_wp_idx: 23,
        slot_agent_yalen_stall_ticks: 3,  # next tick triggers Stage-1 soft_nudge (stalls==4)
        slot_agent_yalen_last_x_cm: 19496,
        slot_agent_yalen_last_y_cm: 21181,
        slot_agent_yalen_last_z_cm: 11396,
        slot_agent_is_in_scripted_mode: 1,
    })
    vm.scripted_dest_log.clear()
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.agents[1]["slots"][slot_agent_yalen_wp_idx] == 23
    assert len(vm.scripted_dest_log) == 1
    _, (nx, ny, nz), auto_z = vm.scripted_dest_log[0]
    assert auto_z == 0
    assert abs(nx - 19496) <= 45 and abs(ny - 20381) <= 45, f"Bridge nudge exceeded +/-45cm: {(nx, ny)}"
    assert nz == 11396, f"Bridge nudge altered Z: {nz}"


def test_vm_behavioral_belfry_cross_class_isolation_via_real_order_trigger():
    vm = WarbandMiniVM(_get_yalen_scripts())
    # Execute REAL common_yalen_town15_siege_reset & common_yalen_town15_siege_player_order from module_mission_templates
    vm.fire_trigger(mmt.common_yalen_town15_siege_reset)

    # Player (ag 0) is attacker (team 1); soldier #1 = Infantry (cls=0), soldier #2 = Archers (cls=1)
    vm.add_agent(0, team=1, xyz_cm=(12097, 32770, 9600), cls=0)
    vm.add_agent(1, team=1, xyz_cm=(12097, 32770, 9600), cls=0)
    vm.add_agent(2, team=1, xyz_cm=(12097, 32770, 9600), cls=1)
    vm.call("yalen_town15_attacker_spawn_init", 1)
    vm.call("yalen_town15_attacker_spawn_init", 2)

    # 1. Belfry push guard periodically sets BOTH Infantry & Archers to mordr_stand_ground.
    #    Even if a non-player issuer (e.g. agent -1 or AI lord 99) ever triggered ti_on_order_issued,
    #    issuer_ag != player_ag must ignore it completely!
    vm.team_orders[(1, 0)] = mordr_stand_ground
    vm.team_orders[(1, 1)] = mordr_stand_ground
    vm.listening_classes = {(1, 0), (1, 1)}
    vm.fire_trigger(mmt.common_yalen_town15_siege_player_order, mordr_stand_ground, 99)
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.globals["$g_yalen_player_cmd_override_mask"] == 0
    assert vm.agents[1]["slots"][slot_agent_is_in_scripted_mode] == 1
    assert vm.agents[2]["slots"][slot_agent_is_in_scripted_mode] == 1

    # 2. Exact cross-class counterexample: Archers REMAIN on Belfry auto mordr_stand_ground!
    #    Human player selects ONLY Infantry (cls=0 listening) and issues mordr_hold.
    vm.team_orders[(1, 0)] = mordr_hold
    # Note: vm.team_orders[(1, 1)] is STILL mordr_stand_ground from Belfry!
    vm.listening_classes = {(1, 0)}
    vm.fire_trigger(mmt.common_yalen_town15_siege_player_order, mordr_hold, 0)
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.globals["$g_yalen_player_cmd_override_mask"] == 0b001
    assert vm.agents[1]["slots"][slot_agent_is_in_scripted_mode] == 0  # Infantry yielded to player Hold!
    assert vm.agents[2]["slots"][slot_agent_is_in_scripted_mode] == 1  # Archers NOT leaked despite Belfry Stand Ground!

    # 3. Reverse cross-class counterexample: Player selects ONLY Archers (cls=1) and issues mordr_charge.
    #    Infantry MUST stay on player Hold (bit 0 preserved)!
    vm.team_orders[(1, 1)] = mordr_charge
    vm.listening_classes = {(1, 1)}
    vm.fire_trigger(mmt.common_yalen_town15_siege_player_order, mordr_charge, 0)
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.globals["$g_yalen_player_cmd_override_mask"] == 0b001
    assert vm.agents[1]["slots"][slot_agent_is_in_scripted_mode] == 0  # Infantry Hold preserved!
    assert vm.agents[2]["slots"][slot_agent_is_in_scripted_mode] == 1  # Archers still on 3-branch route!

    # 4. Player selects Infantry (cls=0) and issues mordr_charge -> bit 0 cleared -> Infantry resumes 3-branch route!
    vm.team_orders[(1, 0)] = mordr_charge
    vm.listening_classes = {(1, 0)}
    vm.fire_trigger(mmt.common_yalen_town15_siege_player_order, mordr_charge, 0)
    vm.call("yalen_town15_attacker_route_tick")
    assert vm.globals["$g_yalen_player_cmd_override_mask"] == 0
    assert vm.agents[1]["slots"][slot_agent_is_in_scripted_mode] == 1


def test_mission_templates_wired_with_player_order_trigger_and_both_scenes():
    mt_src = (ROOT / "module_system" / "module_mission_templates.py").read_text(encoding="utf-8")
    assert "ti_on_order_issued" in mt_src[mt_src.index("common_yalen_town15_siege_player_order") : mt_src.index("common_yalen_town15_siege_deploy")]
    assert '(agent_slot_eq, ":agent_no", slot_agent_yalen_wp_idx, 0),' in mt_src
    for trig in [
        "common_yalen_town15_siege_reset,",
        "common_yalen_town15_siege_player_order,",
        "common_yalen_town15_siege_deploy,",
        "common_yalen_town15_siege_spawn,",
        "common_yalen_town15_siege_pathfinding,",
    ]:
        assert mt_src.count(trig) == 4, f"Expected 4 mounts for {trig}, got {mt_src.count(trig)}"


def test_inject_script_attacker_eps_0_to_3_and_16_to_31_in_spawn_corridor():
    inj_src = (ROOT / "tools" / "inject_k5_inquisition_towns.py").read_text(encoding="utf-8")

    atk_block = inj_src[inj_src.index("attacker_eps = [") : inj_src.index('archive_once("scn_town_15_walls.sco")')]
    coords_16_31 = re.findall(r"\((\d+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*split_r1_r2\)", atk_block)
    assert len(coords_16_31) == 16
    for eid_s, xs, ys, zs in coords_16_31:
        eid, x, y, z = int(eid_s), float(xs), float(ys), float(zs)
        assert 16 <= eid <= 31 and 120.0 <= x <= 140.5 and 317.0 <= y <= 328.5 and 95.5 <= z <= 96.5

    walls_block = inj_src[inj_src.index("walls_eps = [") : inj_src.index("for eid, x, y, z, fxy in walls_eps:")]
    coords_0_3 = re.findall(r"\((\d+),\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*split_r1_r2\)", walls_block)
    assert len(coords_0_3) == 4
    for eid_s, xs, ys, zs in coords_0_3:
        eid, x, y, z = int(eid_s), float(xs), float(ys), float(zs)
        assert 0 <= eid <= 3 and 120.0 <= x <= 140.5 and 317.0 <= y <= 328.5 and 95.5 <= z <= 96.5
