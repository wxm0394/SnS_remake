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


def _extract_script(src: str, name: str) -> str:
    m = re.search(rf'\("{re.escape(name)}",\s*\[(.*?)\n\s*\]\),', src, re.S)
    assert m, f"Script {name} not found"
    return m.group(1)


def _fort_min_y_cm(dx_cm: int) -> int:
    """Mirror of the exact 5-edge piecewise fort south boundary in script_tulga_town10_defender_guard_tick."""
    if dx_cm < 15650:
        return 16500 - ((dx_cm - 14150) * 3) // 10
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
    body = _extract_script(MS, "tulga_town10_initial_deploy")
    # Must backfill whenever wm_pinned < 3 (not only == 0)
    assert '(eq, ":wm_pinned", 0)' not in body, "Backfill must not be restricted to wm_pinned == 0"
    assert body.count('(lt, ":wm_pinned", 3)') >= 3, "Must cap at 3 AND backfill up to 3"
    # Overflow to EP 10 must explicitly bind slot_agent_target_entry_point = 10
    assert '(agent_set_slot, ":agent_no", slot_agent_target_entry_point, 10)' in body
    assert '(agent_set_slot, ":agent_no", slot_agent_target_entry_point, 46)' in body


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
    assert summary["on_walkable_aimesh_count"] == 13
    assert summary["max_slope_deg"] <= 15.0
    assert summary["min_south_margin_m"] >= 2.0


def test_p2_telemetry_reports_windmill_ranged_free_combat_and_offpost_drift():
    cen = _extract_script(MS, "tulga_town10_census_telemetry")
    assert "风车EP46={reg16}(远{reg18})/3" in cen
    assert "自由接敌={reg20}" in cen
    assert "离岗>6m={reg19}" in cen
