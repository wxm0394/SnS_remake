#!/usr/bin/env python3
"""Regression tests for peacetime Tulga (scn_town_10_center.sco) Batch-2 calibration."""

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
import calibrate_tulga_town_center_p1 as p1  # noqa: E402
import calibrate_tulga_town_center_p2 as p2  # noqa: E402

SCO_PATH = REPO_ROOT / "SceneObj" / "scn_town_10_center.sco"
AUDIT_JSON = REPO_ROOT / "docs" / "tulga_town_center_p2_audit.json"


@pytest.fixture(scope="module")
def scene_p2():
    raw = SCO_PATH.read_bytes()
    magic, ver, _nobj, objs, tail = asc.parse_sco_bytes(raw)
    verts, _edges, faces, _gp = tsa.parse_tail_aimesh(tail)
    eps = {o[4]: (idx, o) for idx, o in enumerate(objs) if o[0] == 1}
    passages_by_menu = {o[5]: (idx, o) for idx, o in enumerate(objs) if o[0] == 5}
    return {
        "raw": raw,
        "ver": ver,
        "objs": objs,
        "verts": verts,
        "faces": faces,
        "eps": eps,
        "passages_by_menu": passages_by_menu,
    }


def test_batch2_exterior_eps_grounded_and_clear(scene_p2):
    objs = scene_p2["objs"]
    verts, faces = scene_p2["verts"], scene_p2["faces"]
    eps = scene_p2["eps"]

    for ep_no in sorted(p2.BATCH2_EXTERIOR_EP_TARGETS.keys()):
        x, y, z = asc.get_origin(eps[ep_no][1][2])
        hit = p1.query_mesh_at_xy(verts, faces, x, y)[0]
        assert abs(z - hit["z"]) <= 0.01, f"EP {ep_no} dz={z - hit['z']:+.4f}m"
        assert hit["slope_deg"] <= 15.0, f"EP {ep_no} slope={hit['slope_deg']:.1f}deg"

    # Specific prop-clearance checks
    # EP 33 >= 2.0m from #135 spr_piano01
    x33, y33, _ = asc.get_origin(eps[33][1][2])
    px, py, _ = asc.get_origin(objs[135][2])
    assert objs[135][3] == "spr_piano01"
    assert math.hypot(x33 - px, y33 - py) >= 2.0

    # EP 9 >= 2.0m from #237 spr_casket_open_top
    x9, y9, _ = asc.get_origin(eps[9][1][2])
    cx, cy, _ = asc.get_origin(objs[237][2])
    assert math.hypot(x9 - cx, y9 - cy) >= 2.0

    # EP 24 >= 2.0m from #409 spr_barrel
    x24, y24, _ = asc.get_origin(eps[24][1][2])
    bx, by, _ = asc.get_origin(objs[409][2])
    assert math.hypot(x24 - bx, y24 - by) >= 2.0


def test_saloon_1f_eps_floor_preserved_and_furniture_clear(scene_p2):
    objs = scene_p2["objs"]
    eps = scene_p2["eps"]
    sal_furn = [
        (idx, o[3], asc.get_origin(o[2]))
        for idx, o in enumerate(objs)
        if o[0] == 0
        and 168 <= asc.get_origin(o[2])[0] <= 182
        and 109 <= asc.get_origin(o[2])[1] <= 121
        and 5.2 <= asc.get_origin(o[2])[2] <= 6.6
        and not any(k in o[3] for k in p2.NON_SOLID_KEYWORDS + ("saloon_c",))
    ]
    for ep_no in (50, 57, 58, 59):
        x, y, z = asc.get_origin(eps[ep_no][1][2])
        assert math.isclose(z, 5.90, abs_tol=1e-2), f"Saloon 1F EP {ep_no} Z={z} drifted from 5.90m floor"
        min_d = min(math.hypot(x - fx, y - fy) for _i, _n, (fx, fy, _fz) in sal_furn)
        assert min_d >= 1.40, f"Saloon 1F EP {ep_no} too close to furniture ({min_d:.2f}m)"


def test_lords_hall_passage_and_ep2_added(scene_p2):
    assert 2 in scene_p2["passages_by_menu"], "Missing Lord's Hall Passage (menu=2)"
    assert 2 in scene_p2["eps"], "Missing paired return EP 2"
    px, py, pz = asc.get_origin(scene_p2["passages_by_menu"][2][1][2])
    ex, ey, ez = asc.get_origin(scene_p2["eps"][2][1][2])
    assert 1.2 <= math.hypot(px - ex, py - ey) <= 3.0
    hit_ep2 = p1.query_mesh_at_xy(scene_p2["verts"], scene_p2["faces"], ex, ey)[0]
    assert abs(ez - hit_ep2["z"]) <= 0.01
    assert hit_ep2["slope_deg"] <= 10.0


def test_walker_ring_and_all_passages_reachable(scene_p2):
    pv = p2.verify_paths(scene_p2["objs"], scene_p2["verts"], scene_p2["faces"])
    assert len(pv["walker_ring"]) == 8
    for leg in pv["walker_ring"]:
        assert leg["reachable"], f"Walker leg broken: {leg}"
        assert leg["max_slope_deg"] <= 20.0
        assert not leg["tight_solid_props_lt_1_2m"], f"Tight prop on walker leg: {leg}"
    assert len(pv["player_access"]) == 6  # 5 passages + Saloon EP 50
    assert all(leg["reachable"] for leg in pv["player_access"])


def test_batch2_idempotent_and_audit_json_valid(scene_p2):
    out_bytes, report = p2.calibrate_batch2_bytes(scene_p2["raw"])
    assert out_bytes == scene_p2["raw"]
    assert report["sha256_before"] == report["sha256_after"]
    assert AUDIT_JSON.exists()
    data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    assert data["idempotent_2pass_byte_identical"] is True
    assert data["header"]["object_count"] == 457
