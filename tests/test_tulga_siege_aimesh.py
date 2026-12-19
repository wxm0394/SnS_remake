#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for Tulga siege collision-aware AI-Mesh builder & Module System navigation guards."""

import pathlib
import re
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import _tulga_siege_aimesh as tsa


def _make_dummy_collision_index(walls):
    idx = tsa.SceneCollisionIndex("", [])
    idx.walls = list(walls)
    for wi, w in enumerate(idx.walls):
        for gx in range(int(w[0] // 4), int(w[1] // 4) + 1):
            for gy in range(int(w[2] // 4), int(w[3] // 4) + 1):
                idx.grid[(gx, gy)].append(wi)
    return idx


def _make_flat_grid_mesh(x0=150.0, y0=100.0, nx=2, ny=2, step=4.0, z=5.0):
    verts = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            verts.append((x0 + i * step, y0 + j * step, z))
    faces = []
    stride = nx + 1
    for j in range(ny):
        for i in range(nx):
            v00 = j * stride + i
            v10 = v00 + 1
            v11 = v00 + stride + 1
            v01 = v00 + stride
            faces.append(([v00, v10, v11, v01], 1, 0))
    return verts, faces


def test_disconnect_early_returns_always_five_tuple():
    verts, faces = _make_flat_grid_mesh()
    prot = len(faces) - 1

    # Case 1: col_idx is None
    res1 = tsa._disconnect_blocked_outdoor_edges(verts, faces, None, prot)
    assert len(res1) == 5
    _, _, cut1, slit1, prot1 = res1
    assert (cut1, slit1, prot1) == (0, 0, prot)

    # Case 2: empty walls
    empty_idx = _make_dummy_collision_index([])
    res2 = tsa._disconnect_blocked_outdoor_edges(verts, faces, empty_idx, prot)
    assert len(res2) == 5
    _, _, cut2, slit2, prot2 = res2
    assert (cut2, slit2, prot2) == (0, 0, prot)

    # Case 3: walls exist, but far outside mesh (0 blocked_pairs)
    far_wall = (0.0, 2.0, 0.0, 2.0, 0.0, 2.0, "spr_far_rock", ("sph", 1.0, (1.0, 1.0, 1.0)))
    far_idx = _make_dummy_collision_index([far_wall])
    res3 = tsa._disconnect_blocked_outdoor_edges(verts, faces, far_idx, prot)
    assert len(res3) == 5
    _, _, cut3, slit3, prot3 = res3
    assert (cut3, slit3, prot3) == (0, 0, prot)


def test_exact_sphere_collision_rejects_aabb_corner_near_miss():
    # Sphere at (10, 10, 10) with radius 1.0 -> AABB is [9..11]^3.
    # Segment grazing corner (9.05, 9.05, 9.05) -> (9.05, 9.05, 10.95) is INSIDE AABB
    # at XY distance sqrt(0.95^2 + 0.95^2) = 1.3435 > 1.0 (must NOT hit!).
    assert not tsa.SceneCollisionIndex._seg_hits_sphere(
        (9.05, 9.05, 9.05), (9.05, 9.05, 10.95), (10.0, 10.0, 10.0), 1.0
    )
    # Segment passing through center must hit.
    assert tsa.SceneCollisionIndex._seg_hits_sphere(
        (8.0, 10.0, 10.0), (12.0, 10.0, 10.0), (10.0, 10.0, 10.0), 1.0
    )
    # Degenerate point segment inside vs outside.
    assert tsa.SceneCollisionIndex._seg_hits_sphere(
        (10.5, 10.0, 10.0), (10.5, 10.0, 10.0), (10.0, 10.0, 10.0), 1.0
    )
    assert not tsa.SceneCollisionIndex._seg_hits_sphere(
        (11.5, 10.0, 10.0), (11.5, 10.0, 10.0), (10.0, 10.0, 10.0), 1.0
    )


def test_exact_capsule_collision_and_seg_blocked_by():
    # Diagonal capsule from (10, 10, 0) to (14, 14, 0) with r=0.5.
    # AABB is X=[9.5..14.5], Y=[9.5..14.5], Z=[-0.5..0.5].
    # Segment at (10, 14, 0) -> (10.2, 13.8, 0) is well inside AABB, distance ~2.6m > 0.5m -> MUST NOT HIT!
    assert not tsa.SceneCollisionIndex._seg_hits_capsule(
        (10.0, 14.0, 0.0), (10.2, 13.8, 0.0), (10.0, 10.0, 0.0), (14.0, 14.0, 0.0), 0.5
    )
    # Perpendicular segment crossing midpoint (12, 12, 0) at Z=0.3 -> dist 0.3 <= 0.5 -> MUST HIT!
    assert tsa.SceneCollisionIndex._seg_hits_capsule(
        (10.0, 14.0, 0.3), (14.0, 10.0, 0.3), (10.0, 10.0, 0.0), (14.0, 14.0, 0.0), 0.5
    )
    # Parallel segment at lateral offset 0.8 > 0.5 -> MUST NOT HIT!
    assert not tsa.SceneCollisionIndex._seg_hits_capsule(
        (10.0, 10.0, 0.8), (14.0, 14.0, 0.8), (10.0, 10.0, 0.0), (14.0, 14.0, 0.0), 0.5
    )

    cap_wall = (
        9.5, 14.5, 9.5, 14.5, -0.5, 0.5,
        "spr_test_capsule",
        ("cap", 0.5, (10.0, 10.0, 0.0), (14.0, 14.0, 0.0)),
    )
    idx = _make_dummy_collision_index([cap_wall])
    assert idx.seg_blocked_by((10.0, 14.0, 0.0), (10.2, 13.8, 0.0)) is None
    assert idx.seg_blocked_by((10.0, 14.0, 0.3), (14.0, 10.0, 0.3)) == "spr_test_capsule"
    assert idx.seg_blocked_by((10.0, 14.0, 0.3), (14.0, 10.0, 0.3), ignore_props=("spr_test_capsule",)) is None


def test_pack_and_parse_aimesh_roundtrip_and_invariants():
    verts, faces = _make_flat_grid_mesh(nx=2, ny=1)
    # Reverse one face deliberately and verify ensure_ccw_up fixes winding.
    bad_vs = list(reversed(faces[0][0]))
    assert tsa.face_normal_z(verts, bad_vs) < 0.0
    fixed_vs = tsa.ensure_ccw_up(verts, bad_vs)
    assert tsa.face_normal_z(verts, fixed_vs) > 0.99

    gp_dummy = b"\x00\x00\x00\x00"
    tail, c_verts, c_edges, c_faces, c_efaces = tsa.pack_tail_aimesh(verts, faces, gp_dummy)
    p_verts, p_edges, p_faces, p_gp = tsa.parse_tail_aimesh(tail)
    assert len(p_verts) == len(c_verts) == 6
    assert len(p_edges) == len(c_edges) == 7
    assert len(p_faces) == len(c_faces) == 2
    assert p_gp == gp_dummy

    # Inverted face must trigger AssertionError in pack_tail_aimesh.
    with pytest.raises(AssertionError, match="inverted"):
        tsa.pack_tail_aimesh(verts, [(bad_vs, 1, 0)], gp_dummy)

    # Non-manifold edge (3 faces sharing edge (0, 1)) must trigger AssertionError.
    nm_verts = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (1.0, 2.0, 0.0), (1.0, 2.0, 0.5), (1.0, 2.0, 1.0)]
    nm_faces = [([0, 1, 2], 1, 0), ([0, 1, 3], 1, 0), ([0, 1, 4], 1, 0)]
    with pytest.raises(AssertionError, match="Non-manifold"):
        tsa.pack_tail_aimesh(nm_verts, nm_faces, gp_dummy)


def test_slit_face_cleanup_prefers_higher_blocked_degree_and_preserves_protected():
    # 3x3 grid inside assault zone X=[150..162], Y=[100..112], Z=5.0.
    # Center face (f4, center=(156,106)) has 4 adjacent neighbors (f1, f3, f5, f7).
    # Place a small sphere centered at (156, 106, 6.1) with radius 1.2m so ALL transitions
    # into/out of f4 are blocked, while outer ring remains connected around it.
    # After vertex splitting + slit cleanup, zero outdoor blocked transitions may remain
    # and the appended protected face index must stay valid.
    verts, faces = _make_flat_grid_mesh(x0=150.0, y0=100.0, nx=3, ny=3, step=4.0, z=5.0)
    # Add 1 protected face detached far from the sphere
    pv0 = len(verts)
    verts.extend([(170.0, 100.0, 5.0), (174.0, 100.0, 5.0), (174.0, 104.0, 5.0), (170.0, 104.0, 5.0)])
    protected_start = len(faces)
    faces.append(([pv0, pv0 + 1, pv0 + 2, pv0 + 3], 1, 0))

    sph = (154.8, 157.2, 104.8, 107.2, 4.9, 7.3, "spr_test_barrel", ("sph", 1.2, (156.0, 106.0, 6.1)))
    col_idx = _make_dummy_collision_index([sph])

    new_v, new_f, cut_edges, removed_slits, new_prot = tsa._disconnect_blocked_outdoor_edges(
        verts, faces, col_idx, protected_start
    )
    assert cut_edges >= 4
    assert new_prot == len(new_f) - 1
    # Verify protected face is untouched and no blocked transitions remain among outdoor faces.
    _, c_verts, _, c_faces, c_efaces = tsa.pack_tail_aimesh(new_v, new_f, b"\x00\x00\x00\x00")
    centers = [tsa.face_center(c_verts, fvs) for fvs, _, _, _ in c_faces]
    for fids in c_efaces:
        if len(fids) == 2 and fids[0] < new_prot and fids[1] < new_prot:
            assert col_idx.transition_blocked_by(centers[fids[0]], centers[fids[1]]) is None


def test_tulga_module_system_v4_safety_invariants():
    scripts_txt = (REPO_ROOT / "module_system" / "module_scripts.py").read_text(encoding="utf-8")
    consts_txt = (REPO_ROOT / "module_system" / "module_constants.py").read_text(encoding="utf-8")
    mt_txt = (REPO_ROOT / "module_system" / "module_mission_templates.py").read_text(encoding="utf-8")
    aimesh_txt = (TOOLS_DIR / "_tulga_siege_aimesh.py").read_text(encoding="utf-8")

    # 1. OBJ_8 (idx 14) & OBJ_9 (idx 15) must use narrow_3d = 1 so lateral spread never pushes off canyon lip
    m14 = re.search(r'\(eq,\s*":idx",\s*14\)[\s\S]{0,260}\(assign,\s*":narrow_3d",\s*1\)', scripts_txt)
    m15 = re.search(r'\(eq,\s*":idx",\s*15\)[\s\S]{0,260}\(assign,\s*":narrow_3d",\s*1\)', scripts_txt)
    assert m14 is not None, "OBJ_8 (idx 14) must set narrow_3d = 1"
    assert m15 is not None, "OBJ_9 (idx 15) must set narrow_3d = 1"

    # 2. F8 probe hotkey must be gated by $cheat_mode / TULGA_ENABLE_PROBE_HOTKEY
    m_f8 = re.search(r'common_tulga_town10_probe_hotkey\s*=\s*\([\s\S]{0,400}\)', mt_txt)
    assert m_f8 is not None
    assert '"$cheat_mode"' in m_f8.group(0)
    assert "TULGA_ENABLE_PROBE_HOTKEY" in m_f8.group(0)

    # 3. Dead constant removed & slot comment synced to 1..17
    assert "TULGA_ENABLE_ELEVATED_GAP_NUDGE" not in consts_txt
    assert "TULGA_ENABLE_PROBE_HOTKEY" in consts_txt
    assert "1..17=" in consts_txt

    # 4. No hardcoded personal home path in _tulga_siege_aimesh.py
    assert "/home/wxm" not in aimesh_txt


def test_outdoor_cut_zone_covers_obj9_to_obj10_fort_approach():
    assert tsa.COLLISION_INDEX_ZONE[3] >= 180.0
    assert 164.0 <= tsa.OUTDOOR_CUT_ZONE[3] <= 166.0

    # 2x2 grid at Y=[156..164] (north of the old Y=155 blind spot) with a fence capsule blocking center edges.
    verts, faces = _make_flat_grid_mesh(x0=152.0, y0=156.0, nx=2, ny=2, step=4.0, z=20.0)
    fence = (
        155.5, 156.5, 156.0, 164.0, 19.5, 22.5,
        "spr_crude_fence_small_b",
        ("cap", 0.4, (156.0, 156.0, 21.1), (156.0, 164.0, 21.1)),
    )
    col_idx = _make_dummy_collision_index([fence])
    new_v, new_f, cut_edges, _, _ = tsa._disconnect_blocked_outdoor_edges(
        verts, faces, col_idx, len(faces)
    )
    assert cut_edges >= 2, "Expected fence north of Y=155 (OBJ_9->OBJ_10) to be disconnected"
    _, c_verts, _, c_faces, c_efaces = tsa.pack_tail_aimesh(new_v, new_f, b"\x00\x00\x00\x00")
    centers = [tsa.face_center(c_verts, fvs) for fvs, _, _, _ in c_faces]
    for fids in c_efaces:
        if len(fids) == 2:
            assert col_idx.transition_blocked_by(centers[fids[0]], centers[fids[1]]) is None


def test_strip_tulga_siege_clutter_removes_route_obstacles_preserves_fort():
    import struct
    import inject_k3_western_overhaul as inj

    def _mk_prop(name, x, y, z):
        em = bytearray(52)
        struct.pack_into("<fff", em, 40, x, y, z)
        return [0, 1, bytes(em), name, 0, 0, struct.pack("<3f", 1.0, 1.0, 1.0)]

    sample_objs = [
        _mk_prop("spr_obstacle_fallen_tree_b", 195.05, 78.99, 0.63),
        _mk_prop("spr_tavern_barrel", 181.20, 76.19, 2.09),
        _mk_prop("spr_bar_b", 152.08, 148.98, 19.52),
        _mk_prop("spr_crude_fence_small_b", 153.69, 152.17, 19.28),
        _mk_prop("spr_crude_fence_small_b", 155.95, 157.74, 20.68),
        _mk_prop("spr_crude_fence_small_b", 159.59, 162.74, 19.87),
        _mk_prop("spr_wood_heap_b", 166.26, 167.04, 21.89),
        _mk_prop("spr_basket_a", 164.85, 164.76, 22.06),
        _mk_prop("spr_washtub_a", 164.12, 167.58, 21.88),
        # Fortifications that MUST be preserved
        _mk_prop("spr_siege_wall_a", 165.42, 160.22, 20.34),
        _mk_prop("spr_french_cannon", 170.44, 164.31, 22.00),
        _mk_prop("spr_earth_gate_a", 175.15, 176.61, 21.28),
    ]
    kept, stripped = inj.strip_tulga_siege_clutter(sample_objs)
    assert stripped == 9
    kept_names = [o[3] for o in kept]
    assert kept_names == ["spr_siege_wall_a", "spr_french_cannon", "spr_earth_gate_a"]


def test_tulga_census_telemetry_cheat_mode_gated_and_mounted():
    scripts_txt = (REPO_ROOT / "module_system" / "module_scripts.py").read_text(encoding="utf-8")
    mt_txt = (REPO_ROOT / "module_system" / "module_mission_templates.py").read_text(encoding="utf-8")

    assert '("tulga_town10_census_telemetry",' in scripts_txt
    m_def = re.search(r'common_tulga_town10_census_telemetry\s*=\s*\([\s\S]{0,300}\)', mt_txt)
    assert m_def is not None, "common_tulga_town10_census_telemetry trigger missing"
    body = m_def.group(0)
    assert "5.0," in body
    assert '(eq, "$cheat_mode", 1)' in body
    assert '(eq, "$g_tulga_deploy_done", 1)' in body
    assert mt_txt.count("      common_tulga_town10_census_telemetry,") == 4


def test_windmill_top_platform_aimesh_ep46_and_hold_ground():
    aimesh_txt = (TOOLS_DIR / "_tulga_siege_aimesh.py").read_text(encoding="utf-8")
    inj_txt = (TOOLS_DIR / "inject_k3_western_overhaul.py").read_text(encoding="utf-8")
    scripts_txt = (REPO_ROOT / "module_system" / "module_scripts.py").read_text(encoding="utf-8")

    # 1. Detached elevated AI Mesh quad at Z=28.33m exists in builder
    assert "wm_sw = add_v(184.05, 134.80, 28.33)" in aimesh_txt

    # 2. EP 46 placed on Windmill top platform (Z=28.35m) & EP 45 no longer floating at Z=20.00
    assert "(46, 185.00, 135.80, 28.35, 175.0)" in inj_txt
    assert "(45, 179.00, 179.00, 20.04, 180.0)" in inj_txt

    # 3. Initial deploy pins defending snipers on Windmill platform (auto_z=0, no_rethink=1)
    assert '(position_set_z, pos42, 2835)' in scripts_txt
    assert '(agent_set_scripted_destination, ":agent_no", pos42, 0, 1)' in scripts_txt
def test_tulga_defenders_strictly_inside_fort_except_windmill():
    inj_txt = (TOOLS_DIR / "inject_k3_western_overhaul.py").read_text(encoding="utf-8")
    m = re.search(r"defense_eps\s*=\s*\[([\s\S]*?)\n    \]", inj_txt)
    assert m is not None, "defense_eps block missing"
    eps = {}
    for ep_s, x_s, y_s, z_s, yaw_s in re.findall(
        r"\(\s*(\d+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.-]+)\s*\)",
        m.group(1),
    ):
        eps[int(ep_s)] = (float(x_s), float(y_s), float(z_s), float(yaw_s))

    assert set(eps.keys()) == {10, 11, 12, 13, 14, 15, 40, 41, 42, 43, 44, 45, 46, 47}
    for ep_no, (x, y, z, _) in eps.items():
        if ep_no == 46:
            assert 184.0 <= x <= 186.0 and 134.8 <= y <= 136.8 and z >= 28.0
        else:
            assert y >= 162.0, f"Defender EP {ep_no} at Y={y} is outside the hilltop fort perimeter!"
    assert eps[40][1] >= 166.0 and eps[41][1] >= 166.0
    avg_archer_z = sum(eps[k][2] for k in range(40, 48)) / 8.0
    assert -1.8 <= (eps[10][2] - avg_archer_z) <= 1.5
def test_tulga_live_playtest_5_fixes_invariants():
    scripts_txt = (REPO_ROOT / "module_system" / "module_scripts.py").read_text(encoding="utf-8")
    # 1. Nearest-to-door Saloon priority queue (cap 16)
    assert '(store_sub, ":slots_free", 16, ":in_saloon")' in scripts_txt
    assert '(get_distance_between_positions, ":d_door", pos47, pos46)' in scripts_txt
    # 2. East roof OBJ_6B shifted onto solid shingles + widened 280cm radius
    assert '(assign, ":x", 17807), (assign, ":y", 12085), (assign, ":z", 1348)' in scripts_txt
    assert '(assign, ":radius_cm", 280)' in scripts_txt
    # 3. Anti-escape staggered re-assertion (P2) & north-drift guard
    assert '(gt, ":cur_ay", 10700)' in scripts_txt
    assert '(store_mod, ":stagger_mod", ":stagger_key", 6)' in scripts_txt
    # 4. P2.7-B: Windmill top reduced to 1 elite unmounted grc_archers sniper at outer West post (184.55, 135.80, 28.35)
    assert '(agent_set_slot, ":best_wm_ag", slot_agent_target_entry_point, 46)' in scripts_txt
    assert '(assign, ":wm_pinned", 1)' in scripts_txt
    # 5. Defender multi-node guard + real 5-edge fort polygon boundary with state-checked recall
    assert '(call_script, "script_tulga_town10_defender_guard_tick")' in scripts_txt
    assert '(lt, ":dy", ":min_y")' in scripts_txt
    assert '(agent_set_slot, ":def_ag", slot_agent_tulga_wp_idx, -3)' in scripts_txt
