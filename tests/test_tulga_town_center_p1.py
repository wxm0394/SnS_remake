#!/usr/bin/env python3
"""Regression tests for peacetime Tulga (scn_town_10_center.sco) Batch-1 EP calibration."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import _tulga_siege_aimesh as tsa  # noqa: E402
import audit_siege_sco as asc  # noqa: E402
import calibrate_tulga_town_center_p1 as cal  # noqa: E402

SCO_PATH = REPO_ROOT / "SceneObj" / "scn_town_10_center.sco"
AUDIT_JSON = REPO_ROOT / "docs" / "tulga_town_center_p1_audit.json"


@pytest.fixture(scope="module")
def scene_state():
    raw = SCO_PATH.read_bytes()
    magic, ver, _nobj, objs, tail = asc.parse_sco_bytes(raw)
    verts, edges, faces, _gp = tsa.parse_tail_aimesh(tail)
    eps = {o[4]: (idx, o) for idx, o in enumerate(objs) if o[0] == 1}
    passages = {idx: o for idx, o in enumerate(objs) if o[0] == 5}
    return {
        "raw": raw,
        "magic": magic,
        "ver": ver,
        "objs": objs,
        "tail": tail,
        "verts": verts,
        "edges": edges,
        "faces": faces,
        "eps": eps,
        "passages": passages,
    }


def test_header_and_aimesh_health(scene_state):
    assert scene_state["ver"] == 4
    assert len(scene_state["objs"]) >= 455
    health = cal.audit_aimesh_health(scene_state["verts"], scene_state["faces"])
    assert health["verts"] == 5322
    assert health["faces"] == 9534
    assert health["connected_components"] == 1
    assert health["largest_component_faces"] == 9534
    assert health["inverted_normal_faces"] == 0
    assert health["non_manifold_edges"] == 0


def test_all_batch1_eps_grounded_and_walkable(scene_state):
    verts = scene_state["verts"]
    faces = scene_state["faces"]
    for ep_no in sorted(cal.BATCH1_EP_TARGETS.keys()):
        assert ep_no in scene_state["eps"], f"EP {ep_no} missing"
        _idx, o = scene_state["eps"][ep_no]
        x, y, z = asc.get_origin(o[2])
        hits = cal.query_mesh_at_xy(verts, faces, x, y)
        assert hits, f"EP {ep_no} ({x:.2f}, {y:.2f}) not on AI-Mesh"
        hit = hits[0]
        assert abs(z - hit["z"]) <= 0.01, f"EP {ep_no} dz={z - hit['z']:+.4f}m exceeds 1cm"
        assert hit["slope_deg"] <= 20.0, f"EP {ep_no} slope={hit['slope_deg']:.1f}deg exceeds 20deg"


def test_relocated_eps_clearance_invariants(scene_state):
    objs = scene_state["objs"]
    eps = scene_state["eps"]

    # EP 36: clear of both spr_city_horse_rack_a (#313 & #314) by >= 3.0m
    ep36_x, ep36_y, _ = asc.get_origin(eps[36][1][2])
    for rack_idx in (313, 314):
        assert objs[rack_idx][3] == "spr_city_horse_rack_a"
        rx, ry, _ = asc.get_origin(objs[rack_idx][2])
        assert math.hypot(ep36_x - rx, ep36_y - ry) >= 3.0

    # EP 7: clear of #409 spr_barrel by >= 2.0m, on courtyard side of sally door (#351), within 3.0m of Passage #416
    ep7_x, ep7_y, _ = asc.get_origin(eps[7][1][2])
    bx, by, _ = asc.get_origin(objs[409][2])
    dx_door, dy_door, _ = asc.get_origin(objs[351][2])
    px, py, _ = asc.get_origin(objs[416][2])
    assert math.hypot(ep7_x - bx, ep7_y - by) >= 2.0
    assert ep7_y < dy_door - 1.5, "EP 7 must stay on south/courtyard side of sally door"
    assert math.hypot(ep7_x - px, ep7_y - py) <= 3.0

    # EP 25: moved off 51deg steep slope onto walkable face (<= 15deg), >= 2.0m from nearest prop
    ep25_x, ep25_y, ep25_z = asc.get_origin(eps[25][1][2])
    hit25 = cal.query_mesh_at_xy(scene_state["verts"], scene_state["faces"], ep25_x, ep25_y)[0]
    assert hit25["slope_deg"] <= 15.0
    near25 = cal.nearest_props(objs, ep25_x, ep25_y, ep25_z, radius=5.0, limit=1)
    assert not near25 or near25[0]["dxy_m"] >= 2.0

    # EP 27: clear of #105 spr_french_cannon by >= 2.0m, flat slope <= 5deg
    ep27_x, ep27_y, _ = asc.get_origin(eps[27][1][2])
    cx, cy, _ = asc.get_origin(objs[105][2])
    assert objs[105][3] == "spr_french_cannon"
    assert math.hypot(ep27_x - cx, ep27_y - cy) >= 2.0
    hit27 = cal.query_mesh_at_xy(scene_state["verts"], scene_state["faces"], ep27_x, ep27_y)[0]
    assert hit27["slope_deg"] <= 5.0


def test_passages_preserved_for_live_verification(scene_state):
    expected_passages = {
        413: (4, (72.82, 45.93, 2.85)),
        414: (5, (200.25, 120.35, 5.00)),
        415: (6, (198.00, 108.00, 5.40)),
        416: (7, (175.50, 175.20, 19.80)),
    }
    for idx, (menu_no, exp_xyz) in expected_passages.items():
        o = scene_state["passages"][idx]
        assert o[5] == menu_no
        x, y, z = asc.get_origin(o[2])
        assert math.isclose(x, exp_xyz[0], abs_tol=1e-2)
        assert math.isclose(y, exp_xyz[1], abs_tol=1e-2)
        assert math.isclose(z, exp_xyz[2], abs_tol=1e-2)


def test_calibration_is_byte_identical_idempotent(scene_state):
    out_bytes, report = cal.calibrate_sco_bytes(scene_state["raw"])
    assert out_bytes == scene_state["raw"], "Re-running calibration on committed .sco must be byte-identical"
    assert report["sha256_before"] == report["sha256_after"]


def test_audit_json_matches_committed_scene(scene_state):
    assert AUDIT_JSON.exists()
    data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    assert data["idempotent_2pass_byte_identical"] is True
    assert len(data["calibrated_entry_points"]) == len(cal.BATCH1_EP_TARGETS)
    assert len(data["passages_live_check"]) == 4
    assert all(p["modified_in_batch1"] is False for p in data["passages_live_check"])
