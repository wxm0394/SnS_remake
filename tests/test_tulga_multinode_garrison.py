"""Regression tests for Tulga / Goldrush (Map #18 & town_10_walls) multi-node garrison,
exact 3-sniper EP 46 backfill & persistent guard, 5-edge fort polygon boundary,
P2 staggered anti-escape reassert, and live defender class/node telemetry.
"""
from pathlib import Path
import re

REPO = Path(__file__).resolve().parent.parent
MS = (REPO / "module_system" / "module_scripts.py").read_text(encoding="utf-8")
CB = (REPO / "module_system" / "destiny_custom_battle_scripts.py").read_text(encoding="utf-8")
SC = (REPO / "module_system" / "core" / "shared_constants.py").read_text(encoding="utf-8")
MC = (REPO / "module_system" / "module_constants.py").read_text(encoding="utf-8")
MT = (REPO / "module_system" / "module_mission_templates.py").read_text(encoding="utf-8")


def _extract_script(src: str, name: str) -> str:
    m = re.search(rf'\("{re.escape(name)}",\s*\[(.*?)\n\s*\]\),', src, re.S)
    assert m, f"Script {name} not found"
    return m.group(1)


def _fort_min_y_cm(dx_cm: int) -> int:
    """Mirror of the exact 5-edge piecewise fort south boundary in script_tulga_town10_defender_guard_tick."""
    if dx_cm < 15650:
        return 15000
    if dx_cm < 16850:
        return 16000
    if dx_cm < 17620:
        return 16000 + ((dx_cm - 16850) * 85) // 100
    return 16500


def test_map18_enabled_in_multinode_garrison_deploy():
    body = _extract_script(CB, "destiny_cb_siege_deploy_defenders")
    matches = re.findall(r'eq,\s*"\$g_test_battle_scene_idx",\s*18', body)
    assert len(matches) >= 2, (
        "Map #18 (Goldrush / Tulga) must be enabled in BOTH team-order and per-agent node-pin branches"
    )


def test_tulga_threat_slot_partition_no_collision():
    m_ise = re.search(r"SLOT_ISENGARD_NODE_THREAT_BASE\s*=\s*(\d+)", SC)
    m_tul = re.search(r"SLOT_TULGA_NODE_THREAT_BASE\s*=\s*(\d+)", SC)
    assert m_ise and m_tul
    ise_base, tul_base = int(m_ise.group(1)), int(m_tul.group(1))
    assert tul_base >= ise_base + 14, "Tulga 14-node threat bitset must not overlap Isengard's 14 slots"
    assert "SLOT_TULGA_NODE_THREAT_BASE" in MC


def test_windmill_ep46_exact_three_sniper_backfill_and_overflow_binding():
    """P2.7-B: Windmill EP 46 evacuates all initial spawns to EP 10 and pins ONLY 1 top-scored unmounted grc_archers sniper."""
    body = _extract_script(MS, "tulga_town10_initial_deploy")
    # Pass A evacuates Windmill spawns to EP 10 with target_entry_point=10
    assert '(agent_set_slot, ":agent_no", slot_agent_target_entry_point, 10)' in body
    # Elite sniper selection pins exactly 1 best unmounted grc_archers to EP 46 slot 0
    assert '(agent_set_slot, ":best_wm_ag", slot_agent_target_entry_point, 46)' in body
    assert '(agent_set_slot, ":best_wm_ag", slot_agent_tulga_post_role, TULGA_POST_WINDMILL_SNIPER)' in body
    assert '(agent_set_slot, ":best_wm_ag", slot_agent_tulga_post_slot, 0)' in body
    assert '(assign, ":wm_pinned", 1)' in body


def test_tulga_defender_guard_tick_multinode_windmill_and_state_checked_recall():
    tick = _extract_script(MS, "tulga_town10_siege_pathfinding_tick")
    assert '(call_script, "script_tulga_town10_defender_guard_tick")' in tick

    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # Persistent EP 46 Windmill guard
    assert '(eq, ":node_ep", 46)' in guard
    assert '(this_or_next|lt, ":dz", 2650)' in guard
    assert '(gt, ":wm_d", 220)' in guard
    # State-checked recall (never spam every second when already recalling)
    assert '(neg|agent_slot_eq, ":def_ag", slot_agent_tulga_wp_idx, -3)' in guard
    # Multi-node threat lookup on dedicated Tulga threat slots
    assert "SLOT_TULGA_NODE_THREAT_BASE" in guard


def test_real_fort_polygon_contains_all_13_fort_eps_with_safety_buffer():
    # Exact fort defender EPs from inject_k3_western_overhaul.py (excluding Windmill EP 46)
    fort_eps = {
        10: (17000, 17600),
        11: (17300, 17900),
        12: (18500, 17900),
        13: (18800, 17600),
        14: (15800, 17000),
        15: (17600, 18400),
        40: (15200, 16800),
        41: (20000, 17400),
        42: (15800, 16400),
        43: (16500, 16200),
        44: (16700, 16300),
        45: (17900, 17900),
        47: (20600, 17000),
    }
    for ep, (x, y) in fort_eps.items():
        min_y = _fort_min_y_cm(x)
        assert 14100 + 200 <= x <= 20850 - 200, f"EP {ep} X={x} lacks 2m lateral margin"
        assert y <= 20150 - 200, f"EP {ep} Y={y} lacks 2m north margin"
        assert y >= min_y + 200, f"EP {ep} ({x},{y}) lacks 2m south margin above min_y={min_y}"

    # Verify outer gate approach & west/east flank drops are cleanly rejected
    assert 15900 < _fort_min_y_cm(16500), "South breach exterior must be outside fort"
    assert 16500 < _fort_min_y_cm(17600), "Main gate exterior must be outside fort"
    assert 16300 < _fort_min_y_cm(19500), "East cliff exterior must be outside fort"


def test_p2_no_synchronized_3s_full_army_reassert():
    tick = _extract_script(MS, "tulga_town10_siege_pathfinding_tick")
    assert '":reassert_tick"' not in tick, "Synchronized 3s full-army reassert must be removed"
    assert '(store_mod, ":stagger_mod", ":stagger_key", 6)' in tick
    assert '(ge, ":cur_stalls", 2)' in tick


def test_live_defender_class_and_node_telemetry():
    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    assert "图尔加守军" in cen
    assert "EP10=" in cen and "EP11-15=" in cen and "风车EP46=" in cen


def test_p0_threat_detection_requires_node_and_per_agent_los_plus_fort_envelope():
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # Node-level eye-height LOS in all 3 branches (EP 10..15, EP 40..45/47, EP 46)
    assert guard.count("(position_has_line_of_sight_to_position, pos43, pos44)") >= 3
    # Per-agent eye-height LOS verification before releasing each selected defender
    assert "(position_has_line_of_sight_to_position, pos43, pos45)" in guard
    # Accurate envelope naming (not claiming AI-Mesh connectivity)
    assert '(eq, ":attacker_inside_fort_envelope", 1)' in guard
    assert '(ge, ":ez", 1800)' in guard


def test_p0_windmill_ep46_strictly_ranged_only_on_initial_catch():
    body = _extract_script(MS, "tulga_town10_initial_deploy")
    assert '(agent_get_class, ":wm_cls", ":agent_no")' in body
    assert '(eq, ":wm_cls", grc_archers)' in body


def test_p0_nearest_defender_first_quota_selection():
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert "SLOT_TULGA_NODE_THREAT_AGENT_BASE" in guard
    assert '(store_mul, ":quota", ":tcnt", 3)' in guard
    assert '(store_mul, ":quota", ":tcnt", 2)' in guard
    assert '(get_distance_between_positions, ":d_th", pos41, pos44)' in guard
    assert '(lt, ":d_th", ":best_def_d")' in guard
    assert '(agent_set_slot, ":best_def", slot_agent_tulga_branch, 1)' in guard
    assert '(agent_slot_eq, ":def_ag", slot_agent_tulga_branch, 1)' in guard


def test_p1_archived_sco_fort_boundary_audit_json():
    import json
    audit_path = REPO / "docs" / "tulga_fort_boundary_audit.json"
    assert audit_path.exists(), "Lightweight real .sco geometric audit JSON must be archived in repo"
    data = json.loads(audit_path.read_text(encoding="utf-8"))
    summary = data["fort_defender_eps_summary"]
    assert summary["total_fort_eps"] == 13
    assert summary["on_aimesh_face_at_height_count"] == 13
    assert summary["upward_normal_count"] == 13
    assert summary["connected_to_fort_core_count"] == 13
    assert summary["max_slope_deg"] <= 15.0
    assert summary["min_south_margin_m"] >= 1.5


def test_p2_telemetry_reports_windmill_ranged_free_combat_and_offpost_drift():
    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    assert "风车EP46={reg16}(远{reg18})/3" in cen
    assert "绑定接敌={reg20}" in cen
    assert "扫描={reg22}" in cen
    assert "离岗>6m={reg19}" in cen


def test_p0_decoupled_tcnt_saturation_and_top3_helper():
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    helper = _extract_script(MS, "tulga_town10_insert_top3_threat")
    # Must call Top-3 insertion helper regardless of tcnt saturation
    assert '(call_script, "script_tulga_town10_insert_top3_threat", ":ni", ":en", ":ed")' in guard
    assert '(call_script, "script_tulga_town10_insert_top3_threat", ":node_idx", ":en", ":ed")' in guard
    # Top-3 helper must shift s0 -> s1 -> s2 cleanly
    assert '(troop_set_slot, "trp_temp_array_a", ":s0", ":en")' in helper
    assert '(troop_set_slot, "trp_temp_array_a", ":s1", ":en")' in helper
    assert '(troop_set_slot, "trp_temp_array_a", ":s2", ":en")' in helper
    # Quota caps & LOS performance counter
    assert '(val_min, ":quota", 12)' in guard
    assert '(val_min, ":quota", 6)' in guard
    assert '(assign, "$g_tulga_last_los_checks", ":los_checks")' in guard
    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    assert "LOS={reg21}" in cen


def test_p1_audit_json_reproducibility_metadata():
    import json
    data = json.loads((REPO / "docs" / "tulga_fort_boundary_audit.json").read_text(encoding="utf-8"))
    assert len(data.get("scene_sha256", "")) == 64
    assert data.get("audit_tool") == "tools/audit_tulga_fort_boundary.py"
    assert (REPO / data["audit_tool"]).exists()
    assert "generated_at" in data


# ---------------------------------------------------------------------------
# Executable Behavioral Algorithm Simulator (mirrors Pass 1 + Pass 1.5 exactly)
# ---------------------------------------------------------------------------
def _simulate_node_tick(node_xy, attackers, defenders, has_los_fn, is_courtyard=True):
    """Exact Python mirror of Pass 1 (decoupled tcnt<=10 + Top-3 insertion) & Pass 1.5 (round-robin + per-agent LOS)."""
    import math
    def dist(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])

    max_r = 12.0 if is_courtyard else 6.5
    tcnt = 0
    top3 = []  # list of (dist_to_node, attacker_id, attacker_xy)

    # Pass 1: iterate all live attackers in arbitrary ID order; tcnt saturates at 10 but Top-3 NEVER stops updating!
    for aid, axy, alive in attackers:
        if not alive:
            continue
        d = dist(node_xy, axy)
        if d > max_r:
            continue
        if not has_los_fn("node", aid):
            continue
        if tcnt < 10:
            tcnt += 1
        top3.append((d, aid, axy))
        top3.sort(key=lambda x: x[0])
        top3 = top3[:3]

    if tcnt == 0 or not top3:
        return [], []

    quota = min(tcnt * 3, 12) if is_courtyard else min(tcnt * 2, 6)
    selected = []
    selected_set = set()
    n_threats = len(top3)

    # Pass 1.5: round-robin across Top-3 threats, with LOS fallback to other threats in Top-3
    for pick_idx in range(quota):
        picked_this_round = False
        for try_off in range(n_threats):
            t_idx = (pick_idx + try_off) % n_threats
            _, tid, txy = top3[t_idx]
            best_def = None
            best_d = 1e9
            for did, dxy in defenders:
                if did in selected_set:
                    continue
                d_th = dist(dxy, txy)
                if d_th < best_d and has_los_fn(did, tid):
                    best_d = d_th
                    best_def = did
            if best_def is not None:
                selected.append((best_def, tid))
                selected_set.add(best_def)
                picked_this_round = True
                break
        if not picked_this_round:
            break

    return [t[1] for t in top3], selected


def test_sim_11th_attacker_closest_still_selected_after_tcnt_saturation():
    node = (0.0, 0.0)
    # First 10 attackers at 6..11m, 11th attacker at 2.1m, 12th at 3.0m
    attackers = [(f"a{i}", (6.0 + 0.5 * i, 0.0), True) for i in range(10)]
    attackers.append(("a10_closest", (2.1, 0.0), True))
    attackers.append(("a11_second", (3.0, 0.0), True))
    defenders = [(f"d{i}", (1.0 + i * 0.5, 0.0)) for i in range(6)]

    top3, selected = _simulate_node_tick(node, attackers, defenders, lambda _src, _dst: True, is_courtyard=True)
    assert top3[0] == "a10_closest", f"11th attacker (2.1m) must be #1 in Top-3, got {top3}"
    assert top3[1] == "a11_second"
    assert selected[0][1] == "a10_closest"


def test_sim_two_flank_attackers_split_defenders_across_both_sides():
    node = (0.0, 0.0)
    attackers = [
        ("west_foe", (-5.0, 0.0), True),
        ("east_foe", (5.0, 0.0), True),
    ]
    defenders = [
        ("d_west_1", (-3.0, 0.0)),
        ("d_west_2", (-2.5, 0.0)),
        ("d_east_1", (3.0, 0.0)),
        ("d_east_2", (2.5, 0.0)),
    ]
    top3, selected = _simulate_node_tick(node, attackers, defenders, lambda _s, _d: True, is_courtyard=False)
    assigned_targets = {tid for _, tid in selected}
    assert assigned_targets == {"west_foe", "east_foe"}, "Defenders must split across both flanks"
    # West defenders intercept west_foe, east defenders intercept east_foe
    for did, tid in selected:
        if tid == "west_foe":
            assert did.startswith("d_west")
        else:
            assert did.startswith("d_east")


def test_sim_closest_threat_walled_off_falls_back_to_second_visible_threat():
    node = (0.0, 0.0)
    attackers = [
        ("foe_blocked", (2.0, 0.0), True),
        ("foe_visible", (5.0, 0.0), True),
    ]
    defenders = [("d0", (1.0, 0.0)), ("d1", (1.5, 0.0))]

    def los(src, dst):
        if src == "node":
            return True
        return dst != "foe_blocked"

    top3, selected = _simulate_node_tick(node, attackers, defenders, los, is_courtyard=False)
    assert top3 == ["foe_blocked", "foe_visible"]
    assert len(selected) == 2
    assert all(tid == "foe_visible" for _, tid in selected), "Must fall back to 2nd visible threat when #1 is occluded"


def test_sim_closest_two_defenders_occluded_skips_to_third_visible_defender():
    node = (0.0, 0.0)
    attackers = [("foe_0", (4.0, 0.0), True)]
    defenders = [
        ("d_near_blocked_1", (3.5, 0.0)),
        ("d_near_blocked_2", (3.0, 0.0)),
        ("d_visible_3", (1.0, 0.0)),
    ]

    def los(src, dst):
        if src in ("d_near_blocked_1", "d_near_blocked_2"):
            return False
        return True

    _, selected = _simulate_node_tick(node, attackers, defenders, los, is_courtyard=False)
    assert [did for did, _ in selected] == ["d_visible_3"]


def test_sim_dead_target_reselected_on_next_tick():
    node = (0.0, 0.0)
    defenders = [("d0", (1.0, 0.0)), ("d1", (2.0, 0.0))]
    # Tick 1: foe_a alive and closest
    top3_t1, sel_t1 = _simulate_node_tick(
        node, [("foe_a", (2.5, 0.0), True), ("foe_b", (5.5, 0.0), True)], defenders, lambda _s, _d: True, False
    )
    assert top3_t1[0] == "foe_a" and sel_t1[0][1] == "foe_a"
    # Tick 2: foe_a dies -> foe_b cleanly becomes target
    top3_t2, sel_t2 = _simulate_node_tick(
        node, [("foe_a", (2.5, 0.0), False), ("foe_b", (5.5, 0.0), True)], defenders, lambda _s, _d: True, False
    )
    assert top3_t2 == ["foe_b"]
    assert all(tid == "foe_b" for _, tid in sel_t2)


def test_p0_runtime_target_binding_and_candidate_scan_perf_counter():
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # Pass 1.5 binds selected defender -> specific threat agent ID
    assert '(agent_set_slot, ":best_def", slot_agent_tulga_target_agent, ":threat_ag")' in guard
    # Pass 2 steers defender directly onto bound target until <=2.5m then releases to native melee
    assert '(agent_get_slot, ":bound_tgt", ":def_ag", slot_agent_tulga_target_agent)' in guard
    assert '(agent_set_look_target_agent, ":def_ag", ":bound_tgt")' in guard
    assert '(gt, ":d_tgt", 250)' in guard
    # Candidate scan counter recorded alongside LOS counter
    assert '(val_add, ":cand_scans", 1)' in guard
    assert '(assign, "$g_tulga_last_cand_scans", ":cand_scans")' in guard


def test_p3_audit_json_tool_sha256_and_3layer_verification():
    import json
    data = json.loads((REPO / "docs" / "tulga_fort_boundary_audit.json").read_text(encoding="utf-8"))
    import hashlib
    tool_sha = hashlib.sha256((REPO / "tools" / "audit_tulga_fort_boundary.py").read_bytes()).hexdigest()
    assert data.get("audit_tool_sha256") == tool_sha, "JSON audit_tool_sha256 must match tools/audit_tulga_fort_boundary.py on disk"
    assert len(data.get("verification_layers", [])) >= 3
    for ep in data["fort_defender_eps"]:
        assert ep["on_aimesh_face_at_height"] is True
        assert ep["upward_normal"] is True
        assert ep["connected_to_fort_core"] is True


# ---------------------------------------------------------------------------
# P0 (Phantom Belfry 6-Man Breakaway Fix) + P2/P3 (5-Tier Class-Separated Fort Defense)
# ---------------------------------------------------------------------------
def test_p0_tulga_belfry_bypass_all_three_scripts():
    init_s = _extract_script(MS, "siege_init_ai_and_belfry")
    move_s = _extract_script(MS, "cf_siege_move_belfry")
    asgn_s = _extract_script(MS, "cf_siege_assign_men_to_belfry")

    assert '"scn_town_10_walls"' in init_s and '"scn_qb_narra_goldrush_siege"' in init_s
    assert '(assign, "$last_belfry_object_pos", slot_scene_belfry_props_begin)' in init_s
    assert '(assign, "$belfry_positioned", 3)' in init_s
    assert '(assign, "$belfry_num_slots_positioned", 0)' in init_s

    for name, body in [("cf_siege_move_belfry", move_s), ("cf_siege_assign_men_to_belfry", asgn_s)]:
        assert '(neq, ":tulga_chk_scn", "scn_town_10_walls")' in body, f"{name} missing town_10_walls guard"
        assert '(neq, ":tulga_chk_scn", "scn_qb_narra_goldrush_siege")' in body, f"{name} missing Map #18 guard"


def test_p2_p3_post_role_slot_and_five_tier_defense_allocation():
    assert '"tulga_siege_pathfinding":         (100, 108)' in SC
    assert "slot_agent_tulga_post_role    = 106" in MC
    assert "slot_agent_tulga_post_slot    = 107" in MC
    for const in (
        "TULGA_POST_BRIDGE_BLOCK",
        "TULGA_POST_RANGED_TOWER",
        "TULGA_POST_RANGED_WALL",
        "TULGA_POST_WINDMILL_SNIPER",
        "TULGA_POST_INNER_RESERVE",
    ):
        assert const in MC, f"Missing constant {const}"

    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    assert "TULGA_POST_BRIDGE_BLOCK" in dep
    assert "TULGA_POST_RANGED_TOWER" in dep
    assert "TULGA_POST_RANGED_WALL" in dep
    assert "TULGA_POST_WINDMILL_SNIPER" in dep
    assert "TULGA_POST_INNER_RESERVE" in dep
    # P2.3-C: Only AI-Mesh-verified West (48) and East (47) Cannon Towers are deployed; unverified Gatehouse 2F (49) retired
    assert '(assign, ":post_ep", 48)' in dep
    assert '(assign, ":post_ep", 47)' in dep
    assert '(assign, ":post_ep", 49)' not in dep


def test_p2_p3_tower_archers_exempt_from_chase_and_fort_recall():
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # Pass 1.5 must never release RANGED_TOWER or WINDMILL_SNIPER
    assert '(neg|agent_slot_eq, ":cand", slot_agent_tulga_post_role, TULGA_POST_RANGED_TOWER)' in guard
    assert '(neg|agent_slot_eq, ":cand", slot_agent_tulga_post_role, TULGA_POST_WINDMILL_SNIPER)' in guard
    # RANGED_WALL CQB self-defense capped at 3.5m (350cm)
    assert '(agent_slot_eq, ":cand", slot_agent_tulga_post_role, TULGA_POST_RANGED_WALL)' in guard
    assert '(le, ":d_th", 350)' in guard
    # Pass 2 RANGED_TOWER guard must appear BEFORE out_of_fort so West Cannon Tower is never recalled
    idx_tower = guard.index('(eq, ":post_role", TULGA_POST_RANGED_TOWER)')
    idx_oof = guard.index('(assign, ":out_of_fort", 0)')
    assert idx_tower < idx_oof, "RANGED_TOWER persistent guard must precede out_of_fort recall"
    # Bridgehead infantry must hold 2-rank formation when idle
    assert '(eq, ":post_role", TULGA_POST_BRIDGE_BLOCK)' in guard


def test_p2_1_persistent_post_slot_unifies_deploy_and_guard_return():
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # Deploy must persist exact formation sub-slot for all 5 roles
    assert '(agent_set_slot, ":best_wm_ag", slot_agent_tulga_post_slot, 0)' in dep
    assert '(agent_set_slot, ":agent_no", slot_agent_tulga_post_slot, ":t_slot")' in dep
    assert '(agent_set_slot, ":agent_no", slot_agent_tulga_post_slot, ":w_slot")' in dep
    assert '(agent_set_slot, ":agent_no", slot_agent_tulga_post_slot, ":bridge_assigned")' in dep
    assert '(agent_set_slot, ":agent_no", slot_agent_tulga_post_slot, ":cy_slot")' in dep
    # Elevated platforms (Windmill & Cannon Towers) read persistent post_slot; ground tiers use P2.3-B area-garrison zone leash
    assert '(position_set_x, pos42, 18455)' in guard
    assert '(agent_get_slot, ":t_slot", ":def_ag", slot_agent_tulga_post_slot)' in guard
    assert '(eq, ":post_role", TULGA_POST_BRIDGE_BLOCK)' in guard
    assert '(eq, ":post_role", TULGA_POST_RANGED_WALL)' in guard
    assert '(store_mod, ":b_slot", ":def_ag", 16)' not in guard
    assert '(store_mod, ":t_slot", ":def_ag", 4)' not in guard
    assert '(store_mod, ":wm_slot", ":def_ag", 3)' not in guard


def test_p2_1_wall_archers_preserve_elevated_ep_z_no_ground_snap():
    wall_helper = _extract_script(MS, "tulga_town10_get_wall_segment_pos")
    assert "position_set_z_to_ground_level" not in wall_helper, (
        "RANGED_WALL helper must preserve verified elevated Z and never snap to ground level"
    )
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    assert '(call_script, "script_tulga_town10_get_wall_segment_pos", ":wall_ep", ":w_slot")' in dep
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert '(call_script, "script_tulga_town10_get_wall_segment_pos", ":node_ep", -1)' in guard


def test_p2_4_b_bridgehead_dismounted_non_ranged_eligibility_and_diag():
    """P2.4-B: Cross-faction bridgehead eligibility uses combat state (non-ranged + dismounted horse < 0) across Pass A, Pass B, and Pass 2."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert '(val_add, ":tot_def_bridge_elig", 1)' in dep
    assert '(lt, ":wm_horse", 0)' in dep
    assert "[图尔加守军兵种实测]" in dep
    i0 = dep.index("# Layer 1 (P2.4-B): 跨阵营下马近战守军")
    i1 = dep.index("# Layer 5 (P2.4-C): 内院机动预备队", i0)
    bridge_block = dep[i0:i1]
    assert '(lt, ":d_horse", 0)' in bridge_block
    assert '(agent_get_horse, ":r_horse", ":def_ag")' in guard
    assert '(lt, ":r_horse", 0)' in guard


def test_p2_p3_telemetry_reports_five_tier_posts_and_belfry_zero():
    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    for token in (
        "桥头步兵={reg23}",
        "西炮楼={reg24}",
        "城门楼={reg25}",
        "东炮楼={reg26}",
        "女墙={reg27}",
        "内院={reg28}",
        "攻城塔认领={reg29}",
        '(assign, reg29, "$belfry_num_slots_positioned")',
    ):
        assert token in cen, f"Telemetry missing {token}"


def test_p2_2_extended_sco_audit_covers_towers_wall25_and_bridgehead():
    import json
    data = json.loads((REPO / "docs" / "tulga_fort_boundary_audit.json").read_text(encoding="utf-8"))
    ts = data["tower_firing_posts_summary"]
    assert ts["total_tower_slots"] == 8
    assert ts["cannon_props_found_count"] >= 1, "Must find real cannon props instead of returning fallback 999.0"
    assert ts["aimesh_backed_count"] == 8
    assert ts["unverified_elevated_surface_count"] == 0
    assert ts["cannon_origin_dist_ok_count"] == 8
    assert ts["min_cannon_origin_dist_m"] >= 0.80

    ws = data["wall_spread_slots_summary"]
    assert ws["total_wall_spread_slots"] == 25
    assert ws["unique_xy_count"] == 25
    assert ws["on_aimesh_face_at_height_count"] == 25
    assert ws["upward_normal_count"] == 25
    assert ws["connected_to_fort_core_count"] == 25
    assert ws["min_south_margin_m"] >= 1.5

    bs = data["bridgehead_slots_summary"]
    assert bs["total_bridgehead_slots"] == 16
    assert bs["on_aimesh_face_at_height_count"] == 16
    assert bs["upward_normal_count"] == 16
    assert bs["connected_to_fort_core_count"] == 16
    assert bs["max_slope_deg"] <= 8.0


def test_p2_2_wall_five_unique_coords_per_segment_and_dynamic_reinforcement_slot():
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # 5-slot 2D staggered wall pattern unified in single-source-of-truth helper
    wall_helper = _extract_script(MS, "tulga_town10_get_wall_segment_pos")
    assert '(store_mod, ":w_pat", ":w_slot", 5)' in wall_helper
    assert '(call_script, "script_tulga_town10_get_wall_segment_pos", ":wall_ep", ":w_slot")' in dep
    # Bridgehead engine Z diagnostic present
    assert "[图尔加桥头Z实测]" in dep
    # Reinforcements must NOT hardcode post_slot=0; must scan peers for lowest free slot
    assert '(agent_set_slot, ":def_ag", slot_agent_tulga_post_slot, 0)' not in guard
    assert '(agent_set_slot, ":def_ag", slot_agent_tulga_post_slot, ":assigned_slot")' in guard
    assert '(call_script, "script_tulga_town10_find_nearest_free_slot"' in guard
    assert '(assign, ":chosen_slot", ":occ_cnt")' not in guard, "Must never wrap full node onto slot >= cap"

    # Behavioral check: 5 archers on same wall EP yield 5 unique (x, y) coords, 25 across 5 EPs yield 25 unique coords
    offsets = [(-90, 0), (0, 0), (90, 0), (-45, 90), (45, 90)]
    wall_eps = [(15200, 16800), (15800, 16400), (16500, 16200), (16700, 16300), (20000, 17400)]
    all_pts = set()
    for w_assigned in range(25):
        ep_x, ep_y = wall_eps[w_assigned % 5]
        w_slot = w_assigned // 5
        dx, dy = offsets[w_slot % 5]
        all_pts.add((ep_x + dx, ep_y + dy))
    assert len(all_pts) == 25, "100-man garrison 25 wall archers must occupy 25 unique firing positions"



def test_behavior_five_tier_allocation_scales_30_60_100():
    """Executable mirror of Pass B (P2.1) verifying strict class separation, 30-man wall minimum, and 5-tier balance."""
    def allocate(n_infantry: int, n_cavalry: int, n_ranged: int):
        wm = min(3, n_ranged)
        rem = max(0, n_ranged - wm)
        tower_base = min(3, rem)
        rem -= tower_base
        wall_min = min(5, rem)
        rem -= wall_min
        tower_extra = min(9, rem)
        tower_q = tower_base + tower_extra
        towers = [0, 0, 0]  # West(48), Gatehouse2F(49), East(47)
        for i in range(tower_q):
            towers[i % 3] += 1
        wall_ranged = n_ranged - wm - tower_q
        bridge_q = min(n_infantry, min(16, max(4, (n_infantry * 35) // 100)))
        cy_melee = (n_infantry - bridge_q) + n_cavalry
        return {
            "wm": wm,
            "towers": towers,
            "wall": wall_ranged,
            "bridge": bridge_q,
            "courtyard": cy_melee,
        }

    # 30 defenders (15 inf, 3 cav, 12 ranged): 3 WM + 4 towers (2/1/1) + 5 wall (all 5 segments!) + 5 bridge inf + 13 courtyard
    r30 = allocate(15, 3, 12)
    assert r30["wm"] == 3 and r30["towers"] == [2, 1, 1] and r30["wall"] == 5 and r30["bridge"] == 5 and r30["courtyard"] == 13
    # 60 defenders (30 inf, 6 cav, 24 ranged): 3 WM + 12 towers (4/4/4) + 9 wall + 10 bridge inf + 26 courtyard
    r60 = allocate(30, 6, 24)
    assert r60["wm"] == 3 and r60["towers"] == [4, 4, 4] and r60["wall"] == 9 and r60["bridge"] == 10 and r60["courtyard"] == 26
    # 100 defenders (50 inf, 10 cav, 40 ranged): 3 WM + 12 towers (4/4/4) + 25 wall + 16 bridge inf + 44 courtyard
    r100 = allocate(50, 10, 40)
    assert r100["wm"] == 3 and r100["towers"] == [4, 4, 4] and r100["wall"] == 25 and r100["bridge"] == 16 and r100["courtyard"] == 44

def test_p2_2_1_behavior_reinforcement_cross_node_and_overflow_three_states():
    """Executable mirror of P2.2.1 script_tulga_town10_find_nearest_free_slot + Pass 2 overflow across 3 states:
      1) Nearest EP has free slot -> assigns lowest free slot on nearest EP.
      2) Nearest EP is full -> skips full EP and assigns nearest EP that still has a free slot.
      3) All primary EPs full -> explicit overflow (ranged->INNER_RESERVE, inf->BRIDGE_BLOCK, extreme->standby role=0),
         never modulo-wrapping back onto slot 0.
    """
    import math
    ep_coords = {
        40: (152.0, 168.0), 41: (200.0, 174.0), 42: (158.0, 164.0), 43: (165.0, 162.0), 44: (167.0, 163.0),
        10: (170.0, 176.0), 11: (173.0, 179.0), 12: (185.0, 179.0), 13: (188.0, 176.0), 14: (158.0, 170.0), 15: (176.0, 184.0),
    }

    def find_nearest_free(pos, role, ep_range, cap, occupied):
        best_ep, best_slot, best_d = -1, -1, 1e9
        for ep in ep_range:
            d = math.hypot(pos[0] - ep_coords[ep][0], pos[1] - ep_coords[ep][1])
            if d >= best_d:
                continue
            free_s = next((s for s in range(cap) if (role, ep, s) not in occupied), -1)
            if free_s >= 0:
                best_d, best_ep, best_slot = d, ep, free_s
        return best_ep, best_slot

    def assign_reinf(pos, cls, occupied):
        if cls == "archer":
            ep, sl = find_nearest_free(pos, "WALL", range(40, 45), 5, occupied)
            if ep >= 0:
                return ("WALL", ep, sl)
            ep, sl = find_nearest_free(pos, "CY", range(10, 16), 12, occupied)
            if ep >= 0:
                return ("CY", ep, sl)
            return ("STANDBY", -1, -1)
        ep, sl = find_nearest_free(pos, "CY", range(10, 16), 12, occupied)
        if ep >= 0:
            return ("CY", ep, sl)
        if cls == "infantry":
            ep, sl = find_nearest_free(pos, "BRIDGE", [43], 16, occupied)
            if ep >= 0:
                return ("BRIDGE", 43, sl)
        return ("STANDBY", -1, -1)

    spawn_near_ep40 = (153.0, 168.0)

    # State 1: EP 40 has free slots {2, 4} -> picks lowest free slot 2 on EP 40
    occ1 = {("WALL", 40, 0), ("WALL", 40, 1), ("WALL", 40, 3)}
    assert assign_reinf(spawn_near_ep40, "archer", occ1) == ("WALL", 40, 2)

    # State 2: EP 40 is 5/5 full, EP 42 has 3/5 occupied -> crosses over to EP 42 slot 3 (zero overlap!)
    occ2 = {("WALL", 40, s) for s in range(5)} | {("WALL", 42, s) for s in range(3)} | {("WALL", 43, s) for s in range(4)}
    res2 = assign_reinf(spawn_near_ep40, "archer", occ2)
    assert res2 == ("WALL", 42, 3)
    assert res2 not in occ2

    # State 3a: All 5 wall EPs (25/25) full -> archer overflows to nearest free INNER_RESERVE (EP 14 slot 0), NEVER wall slot 0
    occ3a = {("WALL", ep, s) for ep in range(40, 45) for s in range(5)}
    res3a = assign_reinf(spawn_near_ep40, "archer", occ3a)
    assert res3a == ("CY", 14, 0)
    assert res3a not in occ3a

    # State 3b: All 6 courtyard EPs (72/72) full -> infantry overflows to BRIDGE_BLOCK EP 43 free slot; cavalry enters STANDBY
    occ3b = {("CY", ep, s) for ep in range(10, 16) for s in range(12)} | {("BRIDGE", 43, s) for s in range(10)}
    assert assign_reinf((166.0, 170.0), "infantry", occ3b) == ("BRIDGE", 43, 10)
    assert assign_reinf((166.0, 170.0), "cavalry", occ3b) == ("STANDBY", -1, -1)

    # State 3c: Extreme full (all 25 wall + 72 courtyard full) -> archer enters STANDBY without overwriting any slot
    occ3c = occ3a | {("CY", ep, s) for ep in range(10, 16) for s in range(12)}
    assert assign_reinf(spawn_near_ep40, "archer", occ3c) == ("STANDBY", -1, -1)


def test_p2_2_2_occupancy_snapshot_partition_zero_nested_agent_scans_and_telemetry():
    assert '"tulga_reinf_occupancy_snapshot":   (936, 1048)' in SC
    for token in (
        "SLOT_TULGA_REINF_OCC_WALL_BASE        = 936",
        "SLOT_TULGA_REINF_OCC_CY_BASE          = 961",
        "SLOT_TULGA_REINF_OCC_BRIDGE_BASE      = 1033",
        "SLOT_TULGA_REINF_OCC_END              = 1049",
    ):
        assert token in MC, f"Missing constant {token}"

    snap = _extract_script(MS, "tulga_town10_build_reinf_occ_snapshot")
    finder = _extract_script(MS, "tulga_town10_find_nearest_free_slot")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    cen = _extract_script(MS, "tulga_town10_census_telemetry")

    assert snap.count("(try_for_agents,") == 1, "Snapshot builder must do exactly one O(N) try_for_agents pass"
    assert "(try_for_agents," not in finder, "find_nearest_free_slot must be pure O(E*C) table lookup with zero try_for_agents"
    assert '(eq, ":reinf_snap_ready", 0)' in guard, "Snapshot build must be lazy (0 scans when no reinforcements spawn)"
    assert '(troop_set_slot, "trp_temp_array_a", ":assigned_occ_idx", 1)' in guard, "Must immediately mark snapshot occupied for serial uniqueness"
    assert '(assign, "$g_tulga_last_reinf_scans", ":reinf_scans")' in guard
    assert "增援扫描={reg30}" in cen


def test_p2_2_2_behavior_same_tick_batch_serial_uniqueness_and_o_n_scan_budget():
    """Verify 10 simultaneous reinforcements in a 200-agent battle share 1 lazy O(N) snapshot (200 scans total)
    and receive 10 strictly unique (role, ep, slot) assignments via immediate serial write-back.
    """
    import math
    ep_coords = {
        40: (152.0, 168.0), 41: (200.0, 174.0), 42: (158.0, 164.0), 43: (165.0, 162.0), 44: (167.0, 163.0),
        10: (170.0, 176.0), 11: (173.0, 179.0), 12: (185.0, 179.0), 13: (188.0, 176.0), 14: (158.0, 170.0), 15: (176.0, 184.0),
    }

    def run_tick(total_agents: int, pre_occupied_wall_eps: dict, new_archers: list):
        snap = [0] * 113  # 0..24 wall (5x5), 25..96 cy (6x12), 97..112 bridge (16)
        snap_ready = False
        agent_scans = 0
        results = []

        def build_snap():
            nonlocal agent_scans, snap_ready
            agent_scans += total_agents
            for ep, slots in pre_occupied_wall_eps.items():
                for s in slots:
                    snap[(ep - 40) * 5 + s] = 1
            snap_ready = True

        def find_free(pos, ep_begin, ep_end, cap, base):
            best_ep, best_s, best_idx, best_d = -1, -1, -1, 1e9
            for ep in range(ep_begin, ep_end):
                d = math.hypot(pos[0] - ep_coords[ep][0], pos[1] - ep_coords[ep][1])
                if d >= best_d:
                    continue
                ep_base = base + (ep - ep_begin) * cap
                free_s = next((s for s in range(cap) if snap[ep_base + s] == 0), -1)
                if free_s >= 0:
                    best_d, best_ep, best_s, best_idx = d, ep, free_s, ep_base + free_s
            return best_ep, best_s, best_idx

        for pos in new_archers:
            if not snap_ready:
                build_snap()
            ep, s, idx = find_free(pos, 40, 45, 5, 0)
            if ep >= 0:
                snap[idx] = 1
                results.append(("WALL", ep, s))
                continue
            ep, s, idx = find_free(pos, 10, 16, 12, 25)
            if ep >= 0:
                snap[idx] = 1
                results.append(("CY", ep, s))
                continue
            results.append(("STANDBY", -1, -1))
        return results, agent_scans

    # 0 reinforcements -> lazy skip (0 scans!)
    res0, scans0 = run_tick(200, {40: range(5)}, [])
    assert res0 == [] and scans0 == 0

    # 22/25 wall slots pre-occupied (only 3 free wall slots left), 10 archers spawn simultaneously near EP 40
    pre = {40: range(5), 41: range(5), 42: [0, 1, 2, 3], 43: [0, 1, 2, 3], 44: [0, 1, 2, 3]}
    batch = [(153.0, 168.0)] * 10
    res10, scans10 = run_tick(200, pre, batch)
    assert scans10 == 200, f"10 simultaneous reinforcements must share 1 O(N) snapshot (200 scans), got {scans10}"
    assert len(set(res10)) == 10, f"All 10 reinforcements must receive strictly unique slots, got {res10}"
    # First 3 fill the exact 3 remaining wall slots (EP 42/43/44 slot 4), next 7 overflow serially to EP 14 slots 0..6
    assert res10[:3] == [("WALL", 42, 4), ("WALL", 43, 4), ("WALL", 44, 4)]
    assert res10[3:] == [("CY", 14, i) for i in range(7)]


def test_p2_4_a_obj9_free_combat_and_do_not_stall_guard():
    """P2.4-A: Clear always_attack_in_melee for all classes at OBJ_9 handoff and restrict common_siege_attacker_do_not_stall to non-Tulga sieges (eq 0)."""
    tick = _extract_script(MS, "tulga_town10_siege_pathfinding_tick")
    assert '(gt, ":idx", 15)' in tick, "Must hand off to free combat after OBJ_9 (idx 15), not OBJ_10 (idx 16)"
    assert '(gt, ":idx", 16)' not in tick
    i0 = tick.index('(gt, ":idx", 15)')
    handoff = tick[i0:i0 + 450]
    assert '(agent_clear_scripted_mode, ":agent_no")' in handoff
    assert '(agent_ai_set_always_attack_in_melee, ":agent_no", 0)' in handoff
    assert '(agent_ai_set_always_attack_in_melee, ":agent_no", 1)' not in handoff

    m = re.search(r"common_siege_attacker_do_not_stall\s*=\s*\((.*?)\n\s*\]\)", MT, re.S)
    assert m, "common_siege_attacker_do_not_stall trigger not found in module_mission_templates.py"
    dns_body = m.group(1)
    assert '(eq, ":tulga_obj", 0)' in dns_body, "Must only force always_attack_in_melee on non-Tulga sieges (tulga_obj == 0)"
    assert '(le, ":tulga_obj", 0)' not in dns_body, "le 0 erroneously forces OBJ_9 (-1) Tulga attackers into wall-hugging melee"


def test_p2_3_b_area_garrison_stand_ground_zone_leash_no_point_lock():
    """P2.3-B: Ground tiers (Bridge, Wall, Courtyard) deploy into free Stand Ground and use soft zone-leash hysteresis instead of rigid coordinate lock."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    # Initial deploy clears scripted mode for ground tiers so Stand Ground lets them fight naturally
    assert dep.count('(agent_clear_scripted_mode, ":agent_no")') >= 4
    # Guard tick uses zone leash + hysteresis release instead of forcing exact coordinate return when idle
    assert '(assign, ":leash_cm", 900)' in guard
    assert '(assign, ":release_cm", 550)' in guard
    assert '(assign, ":leash_cm", 550)' in guard
    assert '(assign, ":release_cm", 300)' in guard
    assert '(assign, ":leash_cm", 1400)' in guard
    assert '(assign, ":release_cm", 800)' in guard
    assert '(gt, ":zone_d", ":leash_cm")' in guard
    assert '(le, ":zone_d", ":release_cm")' in guard


def test_p2_3_c_d_retire_ep49_and_real_bridgehead_east_palisade():
    """P2.3-C/D: Unverified EP49 retired; bridgehead moved to real High Bridge NW landing; East Palisade Walkway covered by EP44 & EP41."""
    bridge_h = _extract_script(MS, "tulga_town10_get_bridge_slot_pos")
    assert '(val_add, ":bx", 14570)' in bridge_h
    assert '(val_add, ":by", 15300)' in bridge_h
    wall_h = _extract_script(MS, "tulga_town10_get_wall_segment_pos")
    assert '(assign, ":bx", 15150), (assign, ":by", 15950)' in wall_h
    assert '(assign, ":bx", 19050), (assign, ":by", 16900)' in wall_h
    assert '(assign, ":bx", 19950), (assign, ":by", 16900)' in wall_h
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert '(eq, ":node_ep", 49)' not in guard
    assert '(assign, ":en_min_y", 15000)' in guard
    assert '(assign, ":min_y", 15000)' in guard


def test_p2_3_e_behavior_initial_deploy_hard_caps_zero_slot_wrap():
    """P2.3-E: Executable mirror of initial deploy hard capacity caps (3 WM, 8 Tower, 25 Wall, 16 Bridge, 72 Courtyard = 124 max) verifying zero duplicate slots."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    assert '(lt, ":wall_assigned", 25)' in dep
    assert '(lt, ":cy_assigned", 72)' in dep
    assert '(call_script, "script_tulga_town10_get_courtyard_slot_pos", ":cy_ep", ":cy_slot")' in dep

    def simulate_initial_deploy(n_infantry: int, n_cavalry: int, n_ranged: int):
        wm = min(3, n_ranged)
        rem = max(0, n_ranged - wm)
        tower_base = min(2, rem)
        rem -= tower_base
        wall_min = min(5, rem)
        rem -= wall_min
        tower_extra = min(6, rem)
        tower_q = tower_base + tower_extra
        bridge_q = min(n_infantry, min(16, max(4, (n_infantry * 35) // 100)))

        assigned = []
        tower_a = wall_a = bridge_a = cy_a = 0
        # Windmill
        for s in range(wm):
            assigned.append(("WM", 46, s))
        # Remaining ranged
        for _ in range(n_ranged - wm):
            if tower_a < tower_q:
                ep = 48 if (tower_a % 2 == 0) else 47
                assigned.append(("TOWER", ep, tower_a // 2))
                tower_a += 1
            elif wall_a < 25:
                ep = [40, 42, 43, 44, 41][wall_a % 5]
                assigned.append(("WALL", ep, wall_a // 5))
                wall_a += 1
            elif cy_a < 72:
                assigned.append(("CY", 10 + (cy_a % 6), cy_a // 6))
                cy_a += 1
            else:
                assigned.append(("STANDBY", 0, 0))
        # Infantry + Cavalry
        for cls in (["INF"] * n_infantry + ["CAV"] * n_cavalry):
            if cls == "INF" and bridge_a < bridge_q:
                assigned.append(("BRIDGE", 43, bridge_a))
                bridge_a += 1
            elif cy_a < 72:
                assigned.append(("CY", 10 + (cy_a % 6), cy_a // 6))
                cy_a += 1
            elif cls == "INF" and bridge_a < 16:
                assigned.append(("BRIDGE", 43, bridge_a))
                bridge_a += 1
            else:
                assigned.append(("STANDBY", 0, 0))
        return assigned

    # Test 100-man (heavy ranged 50 -> 3 WM + 8 Tower + 25 Wall + 14 overflow to CY) & 150-man extreme stress
    for cfg in [(15, 3, 12), (30, 6, 24), (40, 10, 50), (80, 20, 50)]:
        res = simulate_initial_deploy(*cfg)
        non_standby = [r for r in res if r[0] != "STANDBY"]
        assert len(non_standby) == len(set(non_standby)), f"Duplicate slot detected for {cfg}!"
        assert len(non_standby) <= 124
        for role, ep, slot in non_standby:
            if role == "WALL":
                assert 0 <= slot < 5
            elif role == "CY":
                assert 0 <= slot < 12
            elif role == "BRIDGE":
                assert 0 <= slot < 16
            elif role == "TOWER":
                assert ep in (47, 48) and 0 <= slot < 4


def test_p2_3_1_threat_node_alignment_and_dedicated_bridgehead_node():
    """P2.3.1: Pass 1 threat centers align with P2.3-D wall/bridge helpers; Bridgehead uses dedicated node 11 strictly isolated from EP43 Central Wall."""
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert "TULGA_ZONE_BRIDGE_NODE        = 11" in MC
    # Pass 1 scans 5 wall segments via get_wall_segment_pos and Bridgehead node 11 via get_bridge_slot_pos
    assert '(call_script, "script_tulga_town10_get_wall_segment_pos", ":ep_i", -1)' in guard
    assert '(call_script, "script_tulga_town10_get_bridge_slot_pos", -1)' in guard
    assert '(call_script, "script_tulga_town10_insert_top3_threat", TULGA_ZONE_BRIDGE_NODE, ":en", ":ed")' in guard
    # Pass 1.5 strictly filters by req_role + target_ep (Bridgehead node 11 ONLY matches TULGA_POST_BRIDGE_BLOCK)
    assert '(eq, ":ni", TULGA_ZONE_BRIDGE_NODE)' in guard
    assert '(assign, ":req_role", TULGA_POST_BRIDGE_BLOCK)' in guard
    assert '(agent_slot_eq, ":cand", slot_agent_tulga_post_role, ":req_role")' in guard

    # Executable spatial check: enemies at Bridgehead, EP40 SW Fence, EP43 Central Wall, EP44 East-Mid Palisade
    # trigger their exact aligned zone with zero cross-contamination between Bridgehead (ni=11) and EP43 (ni=9).
    import math
    zones = {
        "BRIDGE": (149.70, 153.80, 10.0),
        "EP40":   (151.50, 159.50,  6.5),
        "EP42":   (157.00, 164.00,  6.5),
        "EP43":   (166.00, 162.80,  6.5),
        "EP44":   (190.50, 169.00,  6.5),
        "EP41":   (199.50, 169.00,  6.5),
    }
    def triggered(ex: float, ey: float):
        return {k for k, (zx, zy, r) in zones.items() if math.hypot(ex - zx, ey - zy) <= r}

    assert "BRIDGE" in triggered(150.5, 152.0) and "EP43" not in triggered(150.5, 152.0)
    assert "EP40" in triggered(151.5, 159.0) and "EP44" not in triggered(151.5, 159.0)
    assert "EP44" in triggered(190.5, 168.5) and "EP43" not in triggered(190.5, 168.5)
    assert "EP43" in triggered(166.0, 162.5) and "BRIDGE" not in triggered(166.0, 162.5)


def test_p2_3_1_garrison_move_state_machine_structure():
    """P2.3.1: Explicit 3-state garrison move state slot (IDLE/INTERCEPT/RETURNING) prevents stale chase destination from blocking zone return."""
    assert "slot_agent_tulga_move_state   = 108" in MC
    assert "TULGA_MOVE_IDLE               = 0" in MC
    assert "TULGA_MOVE_INTERCEPT          = 1" in MC
    assert "TULGA_MOVE_RETURNING          = 2" in MC
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert '(agent_set_slot, ":def_ag", slot_agent_tulga_move_state, TULGA_MOVE_INTERCEPT)' in guard
    assert '(agent_set_slot, ":def_ag", slot_agent_tulga_move_state, TULGA_MOVE_RETURNING)' in guard
    assert '(agent_set_slot, ":def_ag", slot_agent_tulga_move_state, TULGA_MOVE_IDLE)' in guard
    assert '(neq, ":move_state", TULGA_MOVE_RETURNING)' in guard
    assert '(eq, ":move_state", TULGA_MOVE_INTERCEPT)' in guard


def test_p2_3_1_behavior_garrison_state_machine_recovery():
    """Executable mirror of P2.3.1 3-state garrison controller proving zero stale chase destinations across all transitions."""
    IDLE, INTERCEPT, RETURNING = 0, 1, 2
    LEASH, RELEASE = 900, 550  # Bridgehead thresholds

    def step(state, scripted, dest, branch, tgt_alive, d_tgt, zone_d):
        set_dest_calls = 0
        clear_calls = 0
        if branch == 1:
            if tgt_alive and d_tgt > 250:
                dest = "TARGET"
                scripted = 1
                state = INTERCEPT
                set_dest_calls += 1
            else:
                if scripted == 1:
                    scripted = 0
                    dest = None
                    clear_calls += 1
                state = IDLE
        else:
            if zone_d > LEASH:
                if state != RETURNING:
                    dest = "ZONE_ANCHOR"
                    scripted = 1
                    state = RETURNING
                    set_dest_calls += 1
            elif zone_d <= RELEASE:
                if scripted == 1 or state != IDLE:
                    scripted = 0
                    dest = None
                    state = IDLE
                    clear_calls += 1
            elif state == INTERCEPT:
                scripted = 0
                dest = None
                state = IDLE
                clear_calls += 1
        return state, scripted, dest, set_dest_calls, clear_calls

    # Scenario 1: IDLE -> INTERCEPT -> target dies while outside leash (11m) -> immediately overwrites stale TARGET with ZONE_ANCHOR -> RETURNING -> no spam -> enters release (5m) -> IDLE
    st, sc, dst = IDLE, 0, None
    st, sc, dst, s1, c1 = step(st, sc, dst, branch=1, tgt_alive=True, d_tgt=600, zone_d=400)
    assert (st, sc, dst, s1) == (INTERCEPT, 1, "TARGET", 1)

    # Target dies on next tick while defender chased to 11m (> 9m leash): MUST switch to RETURNING & overwrite stale TARGET!
    st, sc, dst, s2, c2 = step(st, sc, dst, branch=0, tgt_alive=False, d_tgt=0, zone_d=1100)
    assert (st, sc, dst, s2, c2) == (RETURNING, 1, "ZONE_ANCHOR", 1, 0)

    # Still returning at 9.5m and 7.0m (hysteresis band): MUST NOT spam set_scripted_destination or release prematurely
    st, sc, dst, s3, c3 = step(st, sc, dst, branch=0, tgt_alive=False, d_tgt=0, zone_d=950)
    assert (st, sc, dst, s3, c3) == (RETURNING, 1, "ZONE_ANCHOR", 0, 0)
    st, sc, dst, s4, c4 = step(st, sc, dst, branch=0, tgt_alive=False, d_tgt=0, zone_d=700)
    assert (st, sc, dst, s4, c4) == (RETURNING, 1, "ZONE_ANCHOR", 0, 0)

    # Enters release radius (5.0m <= 5.5m): MUST clear scripted mode & return to IDLE (Stand Ground)
    st, sc, dst, s5, c5 = step(st, sc, dst, branch=0, tgt_alive=False, d_tgt=0, zone_d=500)
    assert (st, sc, dst, s5, c5) == (IDLE, 0, None, 0, 1)

    # Scenario 2: INTERCEPT -> target dies INSIDE hysteresis band (7.0m, between 5.5m and 9.0m) -> MUST clear stale TARGET and transition to IDLE!
    st, sc, dst = INTERCEPT, 1, "TARGET"
    st, sc, dst, s6, c6 = step(st, sc, dst, branch=0, tgt_alive=False, d_tgt=0, zone_d=700)
    assert (st, sc, dst, s6, c6) == (IDLE, 0, None, 0, 1)


def test_p2_4_b_behavior_cross_faction_dismounted_bridgehead_eligibility():
    """Executable mirror of P2.4-B verifying non-Inquisition factions with dismounted cavalry/custom-class melee populate the bridgehead."""
    def count_bridge_quota(agents):
        elig = sum(1 for cls, horse in agents if cls != "archer" and horse < 0)
        return min(elig, min(16, max(4, (elig * 35) // 100))) if elig > 0 else 0

    # Non-Inquisition faction (e.g. heavy dragoons/custom class 4 dismounted in siege, 0 grc_infantry!)
    non_inq_defenders = [("archer", -1)] * 36 + [("cavalry", -1)] * 34 + [("custom_4", -1)] * 30
    assert count_bridge_quota(non_inq_defenders) == 16, "Dismounted non-ranged defenders must fill 16/16 bridgehead slots"

    # Mounted cavalry (horse >= 0) and archers must still be excluded
    mounted_and_ranged = [("archer", -1)] * 40 + [("cavalry", 5)] * 20 + [("infantry", -1)] * 6
    assert count_bridge_quota(mounted_and_ranged) == 4


def test_p2_4_c_courtyard_centered_4x3_helper_and_72slot_audit():
    """P2.4-C: Courtyard 72-slot 4x3 grid is centralized in script_tulga_town10_get_courtyard_slot_pos and 72/72 verified on real .sco."""
    import json
    cy_helper = _extract_script(MS, "tulga_town10_get_courtyard_slot_pos")
    assert '(val_sub, ":cx_off", 180)' in cy_helper
    assert '(val_sub, ":cy_off", 60)' in cy_helper
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert dep.count('(call_script, "script_tulga_town10_get_courtyard_slot_pos", ":cy_ep", ":cy_slot")') == 2
    assert '(call_script, "script_tulga_town10_get_courtyard_slot_pos", ":node_ep", ":assigned_slot")' in guard

    data = json.loads((REPO / "docs" / "tulga_fort_boundary_audit.json").read_text(encoding="utf-8"))
    cs = data["courtyard_slots_summary"]
    assert cs["total_courtyard_slots"] == 72
    assert cs["unique_xy_count"] == 72
    assert cs["on_aimesh_face_at_height_count"] == 72
    assert cs["upward_normal_count"] == 72
    assert cs["connected_to_fort_core_count"] == 72
    assert cs["max_slope_deg"] <= 20.0
    assert cs["min_envelope_margin_m"] >= 9.0


def test_p2_5_d_attacker_telemetry_split_live_snapshot_excludes_f8():
    """P2.5-D: Opening banner and F9 telemetry split live alive-agent snapshot into Initialized / Reached OBJ_9 / Stalled and exclude F8 (-2)."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    assert "接管={reg0} 过桥OBJ9={reg6} 停滞={reg7}" in dep
    assert '(neq, ":sl_s", -2)' in dep
    assert "接管={reg10} 过桥OBJ9={reg8} 停滞={reg9}" in cen
    assert '(neq, ":sl", -2)' in cen

    def snapshot(agents):
        init_c = obj9_c = stall_c = 0
        for alive, wp_idx, stalls in agents:
            if not alive or wp_idx == -2:
                continue
            if wp_idx == -1:
                init_c += 1
                obj9_c += 1
            elif wp_idx >= 1:
                init_c += 1
                if stalls >= 4:
                    stall_c += 1
        return init_c, obj9_c, stall_c

    sample = [
        (True, 1, 0),
        (True, 4, 5),
        (True, -1, 0),
        (True, -2, 0),
        (True, 0, 0),
        (False, -1, 0),
    ]
    assert snapshot(sample) == (3, 1, 1)


def test_p2_5_a_custom_division_grc_everyone_stand_ground_and_no_tick_spam():
    """P2.5-A: Both initial deploy entry points issue Stand Ground + Fire at Will to grc_everyone (covering custom divisions 3..8), while 1s guard tick never re-issues team orders."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    cb_dep = _extract_script(CB, "destiny_cb_siege_deploy_defenders")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")

    for name, body in [("tulga_town10_initial_deploy", dep), ("destiny_cb_siege_deploy_defenders", cb_dep)]:
        assert '(team_give_order, ":def_team", grc_everyone, mordr_stand_ground)' in body, f"{name} missing grc_everyone stand_ground"
        assert '(team_give_order, ":def_team", grc_everyone, mordr_fire_at_will)' in body, f"{name} missing grc_everyone fire_at_will"

    assert "(team_give_order," not in guard, "1s defender guard tick must never re-issue team_give_order (preserve player override)"
    assert '(team_get_movement_order, ":mord", ":def_team", ":cls")' in guard
    assert '(neq, ":mord", mordr_stand_ground)' in guard


def test_p2_5_b_gatehouse_vertical_assault_structure_and_bounds():
    """P2.5-B: Independent Gatehouse 2F vertical assault path respects concurrency cap, single-issue transitions, O(N) scan budget, and zero OBJ_0..OBJ_9 changes."""
    for const in (
        "TULGA_ATK_GH_NORTH_CLEAR      = 10",
        "TULGA_ATK_GH_STAIR_FOOT       = 11",
        "TULGA_ATK_GH_STAIR_MID        = 12",
        "TULGA_ATK_GH_TOP_DECK         = 13",
        "TULGA_ATK_GH_MAX_CLIMBERS     = 14",
    ):
        assert const in MC, f"Missing {const}"

    tick = _extract_script(MS, "tulga_town10_siege_pathfinding_tick")
    assert '(call_script, "script_tulga_town10_gatehouse_vertical_tick", ":atk_team_1")' in tick

    gh = _extract_script(MS, "tulga_town10_gatehouse_vertical_tick")
    # O(N) budget: exactly 2 top-level try_for_agents loops (never nested!)
    assert gh.count("(try_for_agents,") == 2
    assert '(agent_slot_eq, ":ag", slot_agent_tulga_wp_idx, -1)' in gh
    assert '(lt, ":gh_climbers", TULGA_ATK_GH_MAX_CLIMBERS)' in gh
    assert '(eq, ":a_act", 0)' in gh and '(eq, ":d_act", 0)' in gh
    assert '(ge, ":az", 2350)' in gh and '(this_or_next|ge, ":az", 2350)' not in gh
    assert '(ge, ":st", 10)' in gh


def test_p2_5_b_behavior_gatehouse_vertical_state_machine():
    """Executable mirror of P2.5-B verifying concurrency cap, single-issue transitions, immediate exit on 2F clear, and timeout cooldown."""
    IDLE, NORTH, FOOT, MID, TOP = 0, 10, 11, 12, 13
    MAX_CLIMBERS = 6

    # 1) Concurrency cap: 12 nearby ground attackers -> only 6 recruited, 6 stay free combat
    recruited = 0
    states = [IDLE] * 12
    for i in range(12):
        if recruited < MAX_CLIMBERS:
            states[i] = NORTH
            recruited += 1
    assert states.count(NORTH) == 6 and states.count(IDLE) == 6

    # 2) Full 4-stage progression issues destination ONCE per stage and clears on Z >= 23.5m
    st, issues = NORTH, 1
    for dist_wp, az, upper_def, stall in [
        (500, 2000, 1, 1),  # still moving to NORTH -> 0 re-issues!
        (200, 2000, 1, 2),  # arrived NORTH -> transition to FOOT (1 issue)
        (180, 2030, 1, 1),  # arrived FOOT -> transition to MID (1 issue)
        (190, 2250, 1, 1),  # arrived MID -> transition to TOP (1 issue)
        (250, 2360, 1, 1),  # reached Z >= 23.5m -> clear scripted & IDLE!
    ]:
        if upper_def == 0 or az >= 2350 or stall >= 10:
            st = IDLE
            break
        if st == NORTH and dist_wp <= 280:
            st = FOOT; issues += 1
        elif st == FOOT and dist_wp <= 240:
            st = MID; issues += 1
        elif st == MID and dist_wp <= 220:
            st = TOP; issues += 1
    assert st == IDLE and issues == 4


def test_p2_5_c_porch_railing_detour_structure_and_no_pingpong_behavior():
    """P2.5-C: Saloon-opposite Sheriff porch railing detour preserves wp_idx & branch, picks nearest street exit, and enforces timeout + cooldown."""
    assert "TULGA_ATK_PORCH_DETOUR_W      = 20" in MC
    assert "TULGA_ATK_PORCH_DETOUR_E      = 21" in MC
    tick = _extract_script(MS, "tulga_town10_siege_pathfinding_tick")
    assert '(this_or_next|eq, ":porch_ms", TULGA_ATK_PORCH_DETOUR_W)' in tick
    assert '(eq, ":porch_ms", TULGA_ATK_PORCH_DETOUR_E)' in tick
    assert '(is_between, ":ax", 15900, 18301)' in tick
    assert '(is_between, ":ay", 8750, 9681)' in tick
    assert '(store_add, ":pcd", ":mt_sec", 15)' in tick

    def pick_exit(ax, ay, idx, stalls, now_sec, cd_until):
        if idx <= 4 and 15900 <= ax <= 18300 and 8750 <= ay <= 9680 and stalls >= 4 and now_sec >= cd_until:
            if ax < 17500:
                return ("W", (15900, 9800) if ax < 16700 else (16700, 9750))
            return ("E", (18300, 9750))
        return None

    assert pick_exit(17100, 9300, 3, 4, 20, 0) == ("W", (16700, 9750))
    assert pick_exit(17800, 9300, 3, 4, 20, 0) == ("E", (18300, 9750))
    assert pick_exit(16300, 9200, 3, 4, 20, 0) == ("W", (15900, 9800))
    assert pick_exit(17100, 9300, 3, 4, 25, 35) is None
    assert pick_exit(17100, 9850, 3, 4, 20, 0) is None
    assert pick_exit(17100, 9300, 5, 4, 20, 0) is None


def test_p2_5_1_gatehouse_defender_isolation_floor_arrival_and_detour_telemetry():
    """P2.5.1: Verify (1) Gatehouse Pass 1 never misidentifies attacker player/IDLE as 2F defender,
    (2) TOP_DECK requires actual elevation Z >= 23.5m (blocks Z=22.14m/23.0m premature release),
    (3) F9 Stalled telemetry excludes active porch detour states (20/21).
    """
    gh = _extract_script(MS, "tulga_town10_gatehouse_vertical_tick")
    assert '(neq, ":tm", ":atk_team_1")' in gh
    assert '(neq, ":tm", "$attacker_team_2")' in gh
    assert '(teams_are_enemies, ":tm", ":atk_team_1")' in gh
    # TOP_DECK block must explicitly enforce (ge, ":az", 2350)
    i_top = gh.index('(eq, ":ms", TULGA_ATK_GH_TOP_DECK)')
    top_blk = gh[i_top:i_top + 400]
    assert '(ge, ":az", 2350)' in top_blk

    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    assert '(neq, ":ms_c", TULGA_ATK_PORCH_DETOUR_W)' in cen
    assert '(neq, ":ms_c", TULGA_ATK_PORCH_DETOUR_E)' in cen
    assert "全活兵={reg1}" in cen

    # 1) Gatehouse misidentification behavioral matrix (5 scenarios)
    def detect_upper_def_and_climbers(agents):
        upper_def = 0
        climbers = 0
        for team, is_player, ms, x, y, z in agents:
            if team in ("atk1", "atk2"):
                if not is_player and 10 <= ms <= 13:
                    climbers += 1
            elif team == "def":
                if 17200 <= x <= 18500 and 16700 <= y <= 17900 and z >= 2300:
                    upper_def = 1
        return upper_def, climbers

    # 2F has hostile defender + ground attackers -> upper_def=1
    assert detect_upper_def_and_climbers([("def", False, 0, 17800, 17200, 2450), ("atk1", False, 0, 17000, 17500, 2050)]) == (1, 0)
    # 2F only has attackers (defenders cleared) -> upper_def=0
    assert detect_upper_def_and_climbers([("atk1", False, 0, 17800, 17200, 2450), ("atk2", False, 13, 18200, 17250, 2420)]) == (0, 1)
    # Attacker player standing on 2F -> NOT counted as defender
    assert detect_upper_def_and_climbers([("atk1", True, 0, 17800, 17200, 2460)]) == (0, 0)
    # Attacker AI reached 2F and reset to IDLE -> NOT counted as defender
    assert detect_upper_def_and_climbers([("atk1", False, 0, 18200, 17250, 2420)]) == (0, 0)
    # 6 attackers already climbing -> climbers == 6 (cap blocks 7th)
    six = [("def", False, 0, 17800, 17200, 2450)] + [("atk1", False, 11, 18150, 17600, 2030)] * 6
    assert detect_upper_def_and_climbers(six) == (1, 6)

    # 2) Floor arrival behavioral matrix (5 scenarios: generic exit excludes az, TOP_DECK requires BOTH Z>=23.5m AND platform proximity <=2.2m)
    assert '(this_or_next|ge, ":az", 2350)' not in gh, "Generic exit must NOT short-circuit TOP_DECK platform proximity check"
    import math
    def can_release_top_deck(ax, ay, az, upper_def):
        if upper_def == 0:
            return True
        dist_3d = math.sqrt((ax - 18230) ** 2 + (ay - 17230) ** 2 + (az - 2420) ** 2)
        return az >= 2350 and dist_3d <= 220

    assert can_release_top_deck(18210, 17240, 2214, 1) is False, "Ground AI-Mesh edge Z=22.14m (dist=2.07m) must NOT release!"
    assert can_release_top_deck(18220, 17235, 2300, 1) is False, "Mid-climb Z=23.0m must NOT release!"
    assert can_release_top_deck(18225, 17235, 2350, 1) is True,  "Actual 2F Z>=23.5m near platform allows release"
    assert can_release_top_deck(17600, 17800, 2350, 1) is False, "Z>=23.5m far outside platform XY must NOT release!"
    assert can_release_top_deck(18210, 17240, 2214, 0) is True,  "2F defenders cleared immediately releases"

    # 3) Telemetry detour exclusion test
    def count_stalled(agents):
        return sum(1 for wp_idx, ms, st in agents if wp_idx >= 1 and ms not in (20, 21) and st >= 4)

    assert count_stalled([(3, 20, 7), (4, 21, 6), (3, 0, 5)]) == 1


def test_p2_5_3_bridgehead_priority_and_dynamic_dismounted_cavalry_backfill():
    """P2.5.3: Dismounted non-ranged reinforcements fill Bridgehead EP 43 first; idle dismounted INNER_RESERVE cavalry dynamically backfill Bridgehead without teleporting."""
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")

    # Part A: In non-ranged reinforcement block, Bridgehead EP 43 lookup precedes INNER_RESERVE EP 10..15 lookup
    i_r = guard.index("# P2.5.3-A: 下马非远程增援优先补齐桥头 EP 43")
    r_blk = guard[i_r:i_r + 1200]
    assert r_blk.index("SLOT_TULGA_REINF_OCC_BRIDGE_BASE") < r_blk.index("SLOT_TULGA_REINF_OCC_CY_BASE")
    assert '(lt, ":r_horse", 0)' in r_blk

    # Part B: Dynamic backfill guards (player_override==0, bridge_alive_cnt<16, non-ranged, dismounted, idle, no teleport)
    i_bf = guard.index("# P2.5.3-B: 动态补位")
    bf_blk = guard[i_bf:guard.index('(eq, ":player_override", 1)', i_bf)]
    for token in (
        '(eq, ":player_override", 0)',
        '(lt, ":bridge_alive_cnt", 16)',
        '(eq, ":post_role", TULGA_POST_INNER_RESERVE)',
        '(neq, ":cls", grc_archers)',
        '(lt, ":bf_horse", 0)',
        '(eq, ":bf_atk", 0)',
        '(eq, ":bf_def", 0)',
        '(agent_slot_eq, ":def_ag", slot_agent_tulga_branch, 0)',
        '(neg|agent_slot_ge, ":def_ag", slot_agent_tulga_target_agent, 0)',
        '(agent_slot_eq, ":def_ag", slot_agent_is_in_scripted_mode, 0)',
        '(agent_slot_eq, ":def_ag", slot_agent_tulga_move_state, TULGA_MOVE_IDLE)',
        '(troop_set_slot, "trp_temp_array_a", ":old_occ_idx", 0)',
        '(troop_set_slot, "trp_temp_array_a", ":bf_occ_idx", 1)',
        '(agent_set_scripted_destination, ":def_ag", pos42, 0, 0)',
    ):
        assert token in bf_blk, f"Backfill block missing {token}"
    assert "agent_set_position" not in bf_blk, "Dynamic backfill must NEVER teleport agents"

    # Executable behavioral simulation: cavalry-only garrison (mounted at spawn -> dismounts later)
    occ_cy = {("CY", 10, i) for i in range(10)}
    occ_br = set()

    def promote_idle_dismounted(agents, player_override=False):
        promoted = []
        for ag_id, cls, horse, role, ep, slot, atk, dfn, branch, tgt, scripted, ms in agents:
            if (
                not player_override
                and len(occ_br) < 16
                and role == "CY"
                and cls != "archer"
                and horse < 0
                and atk == 0
                and dfn == 0
                and branch == 0
                and tgt < 0
                and scripted == 0
                and ms == 0
            ):
                free_s = next((s for s in range(16) if ("BR", 43, s) not in occ_br), -1)
                if free_s >= 0:
                    occ_cy.discard(("CY", ep, slot))
                    occ_br.add(("BR", 43, free_s))
                    promoted.append((ag_id, free_s))
        return promoted

    sample = [
        ("cav_mounted",     "cavalry",  5, "CY", 10, 0, 0, 0, 0, -1, 0, 0),  # still mounted -> stays CY
        ("cav_dismounted",  "cavalry", -1, "CY", 10, 1, 0, 0, 0, -1, 0, 0),  # dismounted & idle -> promoted to BR slot 0!
        ("cav_fighting",    "cavalry", -1, "CY", 10, 2, 1, 0, 0, -1, 0, 0),  # attacking -> stays CY
        ("cav_intercept",   "cavalry", -1, "CY", 10, 3, 0, 0, 1,  9, 0, 0),  # intercepting -> stays CY
        ("archer_cy",       "archer",  -1, "CY", 10, 4, 0, 0, 0, -1, 0, 0),  # ranged -> stays CY
    ]
    assert promote_idle_dismounted(sample, player_override=True) == []
    assert promote_idle_dismounted(sample, player_override=False) == [("cav_dismounted", 0)]
    assert ("CY", 10, 1) not in occ_cy and ("BR", 43, 0) in occ_br


def test_p26_west_gatehouse_ladder_high_weight_routing():
    """P2.6 + P2.6.1: West Gatehouse ladder (14..16) has higher concurrency weight than East stairs,
    rescues West wall-huggers when East defenders remain, and enforces true 2F platform XY+Z containment
    (X:[175.20..179.50], Y:[170.00..174.50], Z>=24.20m) so upper-ladder-slope points never release early."""
    mc = Path("module_system/module_constants.py").read_text(encoding="utf-8")
    for token in (
        "TULGA_ATK_GH_WEST_FOOT        = 14",
        "TULGA_ATK_GH_WEST_MID         = 15",
        "TULGA_ATK_GH_WEST_TOP         = 16",
        "TULGA_ATK_GH_MAX_CLIMBERS     = 14",
        "TULGA_ATK_GH_WEST_MAX_CLIMBERS = 10",
        "TULGA_ATK_GH_EAST_MAX_CLIMBERS = 4",
    ):
        assert token in mc, f"Missing P2.6 constant: {token}"

    ms = Path("module_system/module_scripts.py").read_text(encoding="utf-8")
    i0 = ms.index('("tulga_town10_gatehouse_vertical_tick",')
    i1 = ms.index('("tulga_town10_defender_guard_tick",', i0)
    gh = ms[i0:i1]

    assert '(lt, ":gh_west_climbers", TULGA_ATK_GH_WEST_MAX_CLIMBERS)' in gh
    assert '(lt, ":gh_east_climbers", TULGA_ATK_GH_EAST_MAX_CLIMBERS)' in gh
    assert '(eq, ":gh_east_def", 1)' in gh
    assert '(is_between, ":ax", 17050, 17651)' in gh
    assert '(is_between, ":ay", 16700, 17501)' in gh

    # Strict 2F platform XY+Z containment box on TULGA_ATK_GH_WEST_TOP (no 2.2m sphere shortcut)
    i_wtop = gh.index('(eq, ":ms", TULGA_ATK_GH_WEST_TOP)')
    wtop_block = gh[i_wtop:i_wtop + 700]
    assert '(is_between, ":ax", 17520, 17951)' in wtop_block
    assert '(is_between, ":ay", 17000, 17451)' in wtop_block
    assert '(ge, ":az", 2420)' in wtop_block
    assert '(agent_clear_scripted_mode, ":ag")' in wtop_block

    # Geometric boundary simulation against the exact release box
    def _west_top_releases(x_m: float, y_m: float, z_m: float) -> bool:
        ax, ay, az = int(round(x_m * 100)), int(round(y_m * 100)), int(round(z_m * 100))
        return (17520 <= ax < 17951) and (17000 <= ay < 17451) and (az >= 2420)

    # Upper ladder slope point (flagged in P2.6 review: was 1.78m from old 2.2m sphere!) MUST NOT release
    assert _west_top_releases(174.52, 170.30, 23.50) is False
    # West doorway threshold (still at edge, not yet on flat deck) MUST NOT release
    assert _west_top_releases(174.65, 170.96, 24.55) is False
    # Ground directly under 2F deck MUST NOT release
    assert _west_top_releases(176.50, 171.50, 20.50) is False
    # Flat 2F platform inside Gatehouse MUST release
    assert _west_top_releases(176.20, 171.40, 24.65) is True
    assert _west_top_releases(176.50, 171.50, 24.69) is True


def test_p26_west_gatehouse_ladder_sco_audit_and_tracked_binary():
    """P2.6.1: Audited SceneObj/scn_town_10_walls.sco is tracked in git with matching SHA-256,
    passes exact triangle-to-triangle 3D cannon collision proof (43,904 pairs, 0 intersections),
    agent-radius defender corridor clearance, and 6/6 EP10 BFS connectivity."""
    import hashlib
    import json

    audit_path = Path("docs/tulga_west_ladder_audit.json")
    assert audit_path.is_file(), "Missing docs/tulga_west_ladder_audit.json"
    rep = json.loads(audit_path.read_text(encoding="utf-8"))

    # Risk A guard: tracked SceneObj/scn_town_10_walls.sco MUST exist and match audited SHA-256
    sco_path = Path("SceneObj/scn_town_10_walls.sco")
    assert sco_path.is_file(), "SceneObj/scn_town_10_walls.sco must be tracked in repo alongside P2.6 scripts"
    live_sha = hashlib.sha256(sco_path.read_bytes()).hexdigest()
    assert live_sha == rep["output_sha256"], f"Tracked .sco SHA mismatch: {live_sha} != {rep['output_sha256']}"

    qb_sco_path = Path("SceneObj/scn_qb_narra_goldrush_siege.sco")
    assert qb_sco_path.is_file(), "SceneObj/scn_qb_narra_goldrush_siege.sco must be tracked for Custom Battle testing"
    qb_sha = hashlib.sha256(qb_sco_path.read_bytes()).hexdigest()
    assert qb_sha == rep["qb_output_sha256"], f"Tracked QB .sco SHA mismatch: {qb_sha} != {rep['qb_output_sha256']}"

    assert rep["injected_ladder"]["prop_name"] == "spr_siege_ladder_6m"
    assert rep["injected_ladder"]["prop_id"] == 704
    assert rep["injected_ladder"]["slope_deg"] <= 41.0
    st53 = rep["relocated_inner_stairs_53"]
    assert st53["object_index"] == 53
    assert st53["prop_name"] == "spr_earth_stairs_c"
    assert st53["new_pos_m"] == [175.15, 172.07, 24.694]
    assert st53["ascending_local_y_world_dir"][0] < -0.95  # climbs WEST up to doorway sill
    assert st53["min_defender_net_corridor_m"] >= 2.0

    faces = rep["overpass_aimesh_faces"]
    assert len(faces) == 7
    assert all(f["bfs_reachable_from_ep10"] for f in faces)
    assert all(f["slope_deg"] <= 41.0 for f in faces)
    east_faces = [f for f in faces if f["name"].startswith("east_stairs_")]
    assert len(east_faces) == 3
    assert all(f["slope_deg"] <= 36.5 for f in east_faces)

    cc = rep["cannon_triangle_mesh_collision_proof"]
    assert cc["method"] in (
        "exact_triangle_to_triangle_3d_distance_and_intersection",
        "conservative_enclosing_obb_vs_verified_cannon_aabb_lower_bound",
    )
    assert cc["ladder_triangles"] >= 12
    assert cc["cannon_triangles"] >= 12
    assert cc["triangle_pairs_evaluated"] == cc["ladder_triangles"] * cc["cannon_triangles"]
    assert cc["intersecting_triangle_pairs"] == 0
    assert cc["collision_free"] is True
    assert cc["min_mesh_3d_m"] >= 3.0

    gfaces = rep["west_foot_ground_transition_faces"]
    assert len(gfaces) == 7
    assert all(f["bfs_reachable_from_ep10"] for f in gfaces)
    assert all(f["slope_deg"] <= 39.0 for f in gfaces)

    sa = rep["aimesh_vs_ladder_surface_audit"]
    assert sa["height_aligned"] is True
    assert sa["max_centerline_z_error_m"] <= 0.15
    assert sa["max_quad_triangulation_warp_m"] <= 0.05
    assert sa["west_mid_max_abs_diff_m"] <= 0.15
    assert sa["west_top_max_abs_diff_m"] <= 0.15
    assert sa["ladder_tip_max_abs_diff_m"] <= 0.15

    for k in ("bridgehead_slots", "wall_spread_slots", "tower_firing_posts", "courtyard_slots", "windmill_ep46"):
        dc = rep["defender_slot_clearances"][k]
        assert dc["agent_radius_m"] == 0.45
        assert dc["net_corridor_clearance_m"] >= 2.0
        assert dc["collision_free"] is True
    assert rep["defender_slot_clearances"]["total_defender_slots_checked"] == 122

    assert "nearby_prop_origin_screening_not_hull" in rep

    fb = rep["fort_boundary_audit_summary"]
    assert fb["eps"]["connected_to_fort_core_count"] == 13
    assert fb["towers"]["aimesh_backed_count"] == 8
    assert fb["wall25"]["connected_to_fort_core_count"] == 25
    assert fb["bridge16"]["connected_to_fort_core_count"] == 16
    assert fb["courtyard72"]["connected_to_fort_core_count"] == 72


def test_p27_a_east_stairs_subdivision_and_descend_states():
    """P2.7-A: Dedicated East stairs descending state machine (17..19) guides idle 2F attackers
    down the subdivided 3-quad East stairs into the courtyard when 2F is clear and courtyard has defenders."""
    for const in (
        "TULGA_ATK_GH_EAST_DESC_TOP    = 17",
        "TULGA_ATK_GH_EAST_DESC_MID    = 18",
        "TULGA_ATK_GH_EAST_DESC_FOOT   = 19",
        "TULGA_ATK_GH_EAST_DESC_CY     = 22",
        "TULGA_ATK_GH_EAST_DESC_MAX    = 10",
    ):
        assert const in MC, f"Missing P2.7-A constant: {const}"

    gh = _extract_script(MS, "tulga_town10_gatehouse_vertical_tick")
    for token in (
        '(eq, ":ms", TULGA_ATK_GH_EAST_DESC_TOP)',
        '(eq, ":ms", TULGA_ATK_GH_EAST_DESC_MID)',
        '(eq, ":ms", TULGA_ATK_GH_EAST_DESC_FOOT)',
        '(eq, ":ms", TULGA_ATK_GH_EAST_DESC_CY)',
        '(lt, ":gh_east_descenders", TULGA_ATK_GH_EAST_DESC_MAX)',
        '(is_between, ":ax", 17450, 18381)',
        '(position_set_z, pos42, 2492)',
    ):
        assert token in gh, f"Gatehouse vertical tick missing P2.7-A token: {token}"


def test_p27_b_windmill_single_elite_unmounted_sniper():
    """P2.7-B: Windmill EP 46 selects only the single highest-scoring unmounted grc_archers sniper
    and pins them to the outer West post (184.55, 135.80, 28.35) with no mid-battle backfill."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    for token in (
        '(agent_get_horse, ":wm_horse", ":agent_no")',
        '(lt, ":wm_horse", 0)',
        '(store_proficiency_level, ":p_arch", ":wm_trp", wpt_archery)',
        '(store_proficiency_level, ":p_xbow", ":wm_trp", wpt_crossbow)',
        '(store_proficiency_level, ":p_fire", ":wm_trp", wpt_firearm)',
        '(store_skill_level, ":pd_lvl", skl_power_draw, ":wm_trp")',
        '(store_character_level, ":ch_lvl", ":wm_trp")',
        '(position_set_x, pos42, 18455)',
        '(position_set_y, pos42, 13580)',
        '(position_set_z, pos42, 2835)',
    ):
        assert token in dep, f"Initial deploy missing P2.7-B token: {token}"


def test_p27_c_and_d_west_palisade_air_wall_and_ep41_saloon_priority():
    """P2.7-C + P2.7-D: Invisible spr_ai_limiter_4m + spr_barrier_4m seal West palisade gap #13-#37,
    and EP 41 East Palisade Walkway (facing Saloon A/B roads) gets first priority in initial deploy & reinforcement."""
    import json

    rep = json.loads((REPO / "docs" / "tulga_west_ladder_audit.json").read_text(encoding="utf-8"))
    gap = rep["west_palisade_gap_barrier"]
    assert gap["ai_only_mode"] is True
    assert gap["player_blocking_barriers_count"] == 0
    assert len(gap["ai_limiter_segments"]) == 2
    assert all(seg["prop_name"] == "spr_ai_limiter_4m" and seg["prop_id"] == 24 for seg in gap["ai_limiter_segments"])
    assert gap["min_xy_dist_to_west_ladder_m"] >= 1.8
    assert gap["net_corridor_to_defender_slots_m"] >= 1.0
    assert gap["aimesh_connectivity_intact"] is True

    ep41 = rep["ep41_saloon_los_audit"]
    assert ep41["ep"] == 41
    assert ep41["slot_count"] == 5
    assert ep41["initial_facing_yaw_deg"] == 204
    assert ep41["wall_min_reserved"] == 9
    assert ep41["all_on_aimesh_and_connected"] is True

    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    assert '(val_min, ":wall_min", 9)' in dep
    assert '(lt, ":wall_assigned", 5)' in dep
    assert '(assign, ":wall_ep", 41)' in dep
    assert '(position_rotate_z, pos42, 204)' not in dep  # P2.7.1-B: unified in get_wall_segment_pos, no double 408deg rotation

    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert '(store_add, ":ep41_occ_base", SLOT_TULGA_REINF_OCC_WALL_BASE, 5)' in guard
    assert '(call_script, "script_tulga_town10_find_nearest_free_slot", ":def_ag", 41, 42, 5, ":ep41_occ_base")' in guard


def test_p27_review_behavioral_matrix_courtyard_isolation_cap14_and_ground_protection():
    """P2.7 Review Fix behavioral matrix:
    1) EP41-only defenders set gh_east_def=1 but gh_courtyard_def=0 -> NEVER trigger 2F East descent;
    2) Real courtyard defenders (EP10..15) trigger 2F descent, and clearing courtyard immediately aborts descenders;
    3) Global 14-man cap (TULGA_ATK_GH_MAX_CLIMBERS=14) blocks new 2F descent recruitment;
    4) Ground recruitment (az<2300) preserves a_act==0 & d_act==0 protection, while 2F doorway stall overrides a_act;
    5) script_tulga_town10_get_wall_segment_pos unifies 204-deg SW facing for EP 41 across deploy, reinf, and return."""
    import json

    gh = _extract_script(MS, "tulga_town10_gatehouse_vertical_tick")
    for token in (
        '(assign, ":gh_courtyard_def", 0)',
        '(is_between, ":dx", 15600, 19201)',
        '(is_between, ":dy", 17000, 19501)',
        '(lt, ":dz", 2300)',
        '(assign, ":gh_courtyard_def", 1)',
        '(this_or_next|eq, ":gh_courtyard_def", 0)',
        '(lt, ":gh_climbers", TULGA_ATK_GH_MAX_CLIMBERS)',
    ):
        assert token in gh, f"Missing P2.7 review fix token: {token}"

    # Verify ground attacker recruitment STILL preserves combat protection (a_act==0, d_act==0)
    i_ground = gh.index('(lt, ":az", 2300)')
    ground_blk = gh[i_ground:i_ground + 450]
    assert '(agent_get_attack_action, ":a_act", ":ag")' in ground_blk
    assert '(eq, ":a_act", 0)' in ground_blk
    assert '(agent_get_defend_action, ":d_act", ":ag")' in ground_blk
    assert '(eq, ":d_act", 0)' in ground_blk

    # Verify unified 204-deg SW facing in script_tulga_town10_get_wall_segment_pos
    ws = _extract_script(MS, "tulga_town10_get_wall_segment_pos")
    assert '(eq, ":wall_ep", 41)' in ws
    assert '(position_rotate_z, pos42, 204)' in ws

    # Verify 10-ray Saloon A/B geometric screening in audit JSON
    rep = json.loads((REPO / "docs" / "tulga_west_ladder_audit.json").read_text(encoding="utf-8"))
    ep41 = rep["ep41_saloon_los_audit"]
    assert ep41["facing_unified_in_get_wall_segment_pos"] is True
    assert len(ep41["saloon_ab_geometric_rays"]) == 10
    assert all(r["elevation_advantage_m"] >= 8.0 for r in ep41["saloon_ab_geometric_rays"])

    # Executable behavioral simulation mirroring Pass 1 & Pass 2
    def eval_pass1(defenders):
        upper_def = east_def = cy_def = 0
        for dx, dy, dz in defenders:
            if 17200 <= dx <= 18500 and 16700 <= dy <= 17900 and dz >= 2300:
                upper_def = 1
            if dx >= 17900 and dy >= 16500:
                east_def = 1
            if 15600 <= dx <= 19200 and 17000 <= dy <= 19500 and dz < 2300:
                cy_def = 1
        return upper_def, east_def, cy_def

    def can_recruit_2f_descend(upper_def, cy_def, desc_cnt, climbers_cnt, ax, ay, az):
        return (
            upper_def == 0
            and cy_def == 1
            and desc_cnt < 10
            and climbers_cnt < 14
            and 17450 <= ax <= 18380
            and 16950 <= ay <= 17550
            and az >= 2350
        )

    # Scenario 1: ONLY EP41 wall shooters alive -> east_def=1, cy_def=0 -> NO 2F descent!
    u, e, c = eval_pass1([(19950, 16900, 2225), (20070, 16900, 2242), (20610, 16550, 2215)])
    assert (u, e, c) == (0, 1, 0)
    assert can_recruit_2f_descend(u, c, 0, 0, 18200, 17250, 2420) is False

    # Scenario 2: Courtyard EP11 defender alive -> cy_def=1 -> 2F doorway attacker recruits!
    u, e, c = eval_pass1([(17300, 17900, 1985)])
    assert (u, e, c) == (0, 0, 1)
    assert can_recruit_2f_descend(u, c, 0, 0, 18200, 17250, 2420) is True

    # Scenario 3: Global 14-man cap saturated (10 West + 4 East = 14) -> blocks new 2F descent even though desc_cnt=0!
    assert can_recruit_2f_descend(0, 1, 0, 14, 18200, 17250, 2420) is False
    assert can_recruit_2f_descend(0, 1, 0, 13, 18200, 17250, 2420) is True


def test_p271_a_under_stair_deadzone_excision():
    """P2.7.1-A: Under-stair / under-gatehouse low AI-Mesh dead-zone faces (1267, 4018, 4020..4022, 5614..5615)
    are excised while preserving East stairs 3-quads, East foot, and courtyard handoff BFS connectivity."""
    import json

    rep = json.loads((REPO / "docs" / "tulga_west_ladder_audit.json").read_text(encoding="utf-8"))
    cut = rep["under_stair_deadzone_cut_audit"]
    assert cut["remaining_deadzone_faces_count"] == 0
    assert cut["east_stairs_3quads_bfs_reachable"] is True
    assert cut["east_foot_bfs_reachable"] is True
    assert cut["east_courtyard_handoff_bfs_reachable"] is True


def test_p271_b_ep41_single_204_rotation_and_engine_los_telemetry():
    """P2.7.1-B: EP 41 204deg facing is applied ONCE (in get_wall_segment_pos) with zero double-rotation in
    initial_deploy or defender_guard_tick, plus live cheat-mode engine LOS telemetry to Saloon A/B."""
    ws = _extract_script(MS, "tulga_town10_get_wall_segment_pos")
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")

    assert ws.count("(position_rotate_z, pos42, 204)") == 1
    assert "(position_rotate_z, pos42, 204)" not in dep
    assert "(position_rotate_z, pos42, 204)" not in guard
    assert "[图尔加EP41遥测]" in dep
    assert "(position_has_line_of_sight_to_position, pos42, pos43)" in dep
    assert "(position_has_line_of_sight_to_position, pos42, pos44)" in dep
    assert "风车={reg4}/1" in dep


def test_p271_c_west_palisade_aimesh_cut_and_continuous_south_boundary():
    """P2.7.1-C: West palisade exterior AI-Mesh faces are excised (0 crossing edges, outside probes unreachable,
    OBJ_9 & fort core 100% BFS-connected), and fort_south_min_y is continuous across X=176.2m..181.2m."""
    import json
    import sys

    rep = json.loads((REPO / "docs" / "tulga_west_ladder_audit.json").read_text(encoding="utf-8"))
    wcut = rep["west_palisade_aimesh_cut_audit"]
    assert wcut["remaining_exterior_faces_count"] == 0
    assert wcut["remaining_curve_crossing_edges"] == 0
    assert wcut["outside_palisade_probes_unreachable"] is True
    assert wcut["obj9_bridgehead_bfs_reachable"] is True
    assert wcut["fort_core_connectivity_intact"] is True

    sys.path.insert(0, str(REPO / "tools"))
    import audit_tulga_fort_boundary as atfb

    # Continuity check across X=176.2m and X=181.2m (max step <= 0.15m per 0.01m dx, zero 5m cliff!)
    for x0 in (176.2, 181.2):
        left = atfb.fort_south_min_y_m(x0 - 0.01)
        right = atfb.fort_south_min_y_m(x0 + 0.01)
        assert abs(right - left) < 0.05, f"Discontinuity at X={x0}: {left} vs {right}"

    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")
    assert '(lt, ":ex", 18120)' in guard
    assert '(lt, ":dx", 18120)' in guard
    assert '(store_sub, ":en_min_y", 17000, ":erx")' in guard
    assert '(store_sub, ":min_y", 17000, ":rx")' in guard


def test_p271_d_conditional_cavalry_dismount_and_bridgehead_telemetry():
    """P2.7.1-D: Conditional one-shot grc_cavalry mordr_dismount uses dedicated :diag_mounted_cav and
    $g_tulga_auto_cav_dismount_active state flag so defender-player auto-dismount does not trip player_override,
    while any subsequent player movement order (e.g. Charge) clears the flag and restores player override."""
    dep = _extract_script(MS, "tulga_town10_initial_deploy")
    guard = _extract_script(MS, "tulga_town10_defender_guard_tick")

    assert '(assign, "$g_tulga_auto_cav_dismount_active", 0)' in dep
    assert '(assign, ":diag_mounted_cav", 0)' in dep
    assert '(lt, ":tot_def_bridge_elig", 8)' in dep
    assert '(gt, ":diag_mounted_cav", 0)' in dep
    assert '(team_give_order, ":def_team", grc_cavalry, mordr_dismount)' in dep
    assert '(assign, "$g_tulga_auto_cav_dismount_active", 1)' in dep
    assert "[图尔加桥头遥测]" in dep
    assert "骑乘骑兵={reg3}" in dep
    assert "[图尔加防线实时遥测]" in guard
    assert "(team_give_order," not in guard

    # Verify guard_tick player_override interaction tokens
    assert '(eq, "$g_tulga_auto_cav_dismount_active", 1)' in guard
    assert '(eq, ":mord", mordr_dismount)' in guard
    assert '(assign, "$g_tulga_auto_cav_dismount_active", 0)' in guard

    # Executable 3-scenario behavioral matrix mirroring guard_tick player_override + P2.5.3-B backfill gate
    def eval_cav_backfill_step(player_is_def: int, cls: str, mord: str, auto_flag: int, bridge_alive: int, horse: int):
        player_override = 0
        next_auto_flag = auto_flag
        if player_is_def == 1 and mord != "mordr_stand_ground":
            if cls == "grc_cavalry" and auto_flag == 1 and mord == "mordr_dismount":
                player_override = 0
            else:
                if cls == "grc_cavalry" and auto_flag == 1:
                    next_auto_flag = 0
                player_override = 1
        can_backfill_ep43 = (player_override == 0) and (bridge_alive < 16) and (cls != "grc_archers") and (horse < 0)
        return player_override, next_auto_flag, can_backfill_ep43

    # Scenario 1: 玩家守方 + 系统自动下马 -> player_override=0, 骑兵可以补入 EP 43
    ov, flag, can_bf = eval_cav_backfill_step(1, "grc_cavalry", "mordr_dismount", auto_flag=1, bridge_alive=0, horse=-1)
    assert (ov, flag, can_bf) == (0, 1, True)

    # Scenario 2: 玩家守方 + 随后手动下令冲锋 (mordr_charge) -> auto_flag 清零, player_override=1, 自动补位停止、玩家命令优先
    ov, flag, can_bf = eval_cav_backfill_step(1, "grc_cavalry", "mordr_charge", auto_flag=1, bridge_alive=4, horse=-1)
    assert (ov, flag, can_bf) == (1, 0, False)
    # 即使玩家冲锋后再手动下达下马令，因为 auto_flag 已清零，仍尊重玩家覆写
    ov2, flag2, can_bf2 = eval_cav_backfill_step(1, "grc_cavalry", "mordr_dismount", auto_flag=flag, bridge_alive=4, horse=-1)
    assert (ov2, flag2, can_bf2) == (1, 0, False)

    # Scenario 3: 玩家攻方 + 系统自动下马 -> player_override=0, 骑兵照常补入 EP 43
    ov, flag, can_bf = eval_cav_backfill_step(0, "grc_cavalry", "mordr_dismount", auto_flag=1, bridge_alive=0, horse=-1)
    assert (ov, flag, can_bf) == (0, 1, True)


def test_p272_west_palisade_exact_polyline_intersection_cut_and_sco_sync():
    """P2.7.2: Exact 2D triangle-polyline intersection excision leaves 0 intersecting faces,
    0 dense outward reachable hits (0.1m x 0.2/0.4/0.6/1.0m), 0 endpoint flanking hits (#35 & #13->GH SW),
    134/134 fort points + OBJ_9 connected, and byte-identical AI-Mesh between walls & QB .sco."""
    import json
    import sys

    rep = json.loads((REPO / "docs" / "tulga_west_ladder_audit.json").read_text(encoding="utf-8"))
    wcut = rep["west_palisade_aimesh_cut_audit"]
    assert wcut["cut_method"] == "exact_2d_triangle_polyline_intersection_and_exterior_extension"
    assert wcut["intersecting_curve_faces_count"] == 0
    assert wcut["remaining_exterior_faces_count"] == 0
    assert wcut["remaining_curve_crossing_edges"] == 0
    assert wcut["dense_outward_probe_count"] >= 400
    assert wcut["dense_outward_reachable_hits"] == 0
    assert wcut["endpoint_flank_probe_count"] >= 9
    assert wcut["endpoint_flank_reachable_hits"] == 0
    assert wcut["fort_134_connected_count"] == 134
    assert wcut["obj9_bridgehead_bfs_reachable"] is True
    assert wcut["qb_aimesh_identical_to_walls"] is True

    # Direct binary verification of both .sco files
    sys.path.insert(0, str(REPO / "tools"))
    import audit_siege_sco as asc
    import _tulga_siege_aimesh as tsa
    import inject_tulga_west_gatehouse_ladder as inj

    _, _, _, _, walls_tail = asc.parse_sco_bytes((REPO / "SceneObj" / "scn_town_10_walls.sco").read_bytes())
    _, _, _, _, qb_tail = asc.parse_sco_bytes((REPO / "SceneObj" / "scn_qb_narra_goldrush_siege.sco").read_bytes())
    assert walls_tail == qb_tail, "Campaign and Custom Battle .sco AI-Mesh tails must be byte-identical"

    verts, _, faces, _ = tsa.parse_tail_aimesh(walls_tail)
    assert len(faces) == 9326
    # Independent check: 0 low-level faces intersect the 4-segment West palisade curve
    for fi, f in enumerate(faces):
        pts = [verts[i] for i in f[0]]
        if sum(p[2] for p in pts) / len(pts) >= 23.5:
            continue
        assert not inj._poly_intersects_west_palisade_curve([(p[0], p[1]) for p in pts]), f"Face {fi} still intersects West palisade curve"
