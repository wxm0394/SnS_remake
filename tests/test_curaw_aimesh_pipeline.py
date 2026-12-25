#!/usr/bin/env python3
"""Unit tests for K2 Curaw (town_11) injector fixes, edge adjacency, sequential RLE ground_paint, and AI-Mesh auditor."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import _tulga_siege_aimesh as tsa  # noqa: E402
import audit_curaw_aimesh as aca  # noqa: E402
import audit_siege_sco as asc  # noqa: E402
import inject_k2_curaw_gulag as inj  # noqa: E402

GP_MAGIC = -11873882


def _make_rle_payload(ncells: int, is_float: bool = False, active_run: int = 0) -> bytes:
    if active_run <= 0:
        return struct.pack("<I", 0)
    out = bytearray(struct.pack("<I", 1))
    # skip=0, run=active_run, values, skip=(ncells-active_run)
    out.extend(struct.pack("<II", 0, active_run))
    if is_float:
        out.extend(struct.pack(f"<{active_run}f", *([1.25] * active_run)))
    else:
        out.extend(bytes([0x80] * active_run))
    rem = ncells - active_run
    if rem > 0:
        out.extend(struct.pack("<I", rem))
    return bytes(out)


def _make_synthetic_gp(sx: int = 10, sy: int = 10, pebbles_run: int = 40, brown_run: int = 20) -> bytes:
    ncells = sx * sy
    layers = [
        (0, b"gray_stone", _make_rle_payload(ncells, False, 10)),
        (1, b"brown_stone", _make_rle_payload(ncells, False, brown_run)),
        (2, b"turf", _make_rle_payload(ncells, False, 5)),
        (3, b"steppe", _make_rle_payload(ncells, False, 5)),
        (4, b"snow", _make_rle_payload(ncells, False, 0)),
        (5, b"earth", _make_rle_payload(ncells, False, 15)),
        (6, b"desert", _make_rle_payload(ncells, False, 5)),
        (7, b"forest", _make_rle_payload(ncells, False, 10)),
        (8, b"pebbles", _make_rle_payload(ncells, False, pebbles_run)),
        (9, b"village", _make_rle_payload(ncells, False, 10)),
        (10, b"path", _make_rle_payload(ncells, False, 10)),
        (-7793, b"ground_elevation", _make_rle_payload(ncells, True, 12)),
        (-12565, b"ground_leveling", _make_rle_payload(ncells, True, 8)),
    ]
    body = bytearray()
    for lno, nm, payload in layers:
        body.extend(struct.pack("<ii", lno, len(nm)) + nm + payload)
    total_len = 20 + len(body)
    hdr = struct.pack("<5i", GP_MAGIC, total_len - 8, len(layers), sx, sy)
    return hdr + bytes(body)


def _make_synthetic_tail(invert_face: bool = False) -> bytes:
    verts = [(0.0, 0.0, 10.0), (10.0, 0.0, 10.0), (10.0, 10.0, 10.0), (0.0, 10.0, 10.0)]
    gp = _make_synthetic_gp()
    if not invert_face:
        tail, *_ = tsa.pack_tail_aimesh(verts, [([0, 1, 2, 3], 0, 0)], gp)
        return tail
    fvs = [0, 3, 2, 1]
    edges = [(1, 0, 3, 0, 0xFFFFFFFF), (1, 3, 2, 0, 0xFFFFFFFF), (1, 2, 1, 0, 0xFFFFFFFF), (1, 1, 0, 0, 0xFFFFFFFF)]
    ai = bytearray()
    ai.extend(struct.pack("<I", len(verts)))
    for v in verts:
        ai.extend(struct.pack("<3f", *v))
    ai.extend(struct.pack("<I", len(edges)))
    for e in edges:
        ai.extend(struct.pack("<5I", *e))
    ai.extend(struct.pack("<I", 1))
    ai.extend(struct.pack("<I", 4))
    ai.extend(struct.pack("<4I", *fvs))
    ai.extend(struct.pack("<4I", 0, 1, 2, 3))
    ai.extend(struct.pack("<2I", 0, 0))
    return struct.pack("<I", len(ai)) + bytes(ai) + gp


def test_town_11_walls_in_siege_sco_names():
    assert "scn_town_11_walls.sco" in asc.SIEGE_SCO_NAMES


def test_palisade_3_sets_reset_scale_in_both_modes():
    src = (REPO_ROOT / "tools" / "inject_k2_curaw_gulag.py").read_text(encoding="utf-8")
    expected = (
        '        elif nm == "spr_orc_palisade_3":\n'
        '            new_nm = "spr_ado_wood_palisade_long_decay"\n'
        '            reset_scale = True\n'
    )
    assert src.count(expected) == 2


def test_pack_tail_aimesh_writes_real_edge_adjacency():
    # Two adjacent quads sharing edge (1, 2)
    verts = [
        (0.0, 0.0, 10.0), (10.0, 0.0, 10.0), (10.0, 10.0, 10.0), (0.0, 10.0, 10.0),
        (20.0, 0.0, 10.0), (20.0, 10.0, 10.0),
    ]
    faces = [([0, 1, 2, 3], 0, 0), ([1, 4, 5, 2], 0, 0)]
    tail, *_ = tsa.pack_tail_aimesh(verts, faces, _make_synthetic_gp())
    _v, edges, _f, _gp = tsa.parse_tail_aimesh(tail)
    assert len(edges) == 7
    nf_counts = sorted(e[0] for e in edges)
    assert nf_counts == [1, 1, 1, 1, 1, 1, 2]
    for nf_e, _a, _b, f0, f1 in edges:
        assert nf_e in (1, 2)
        if nf_e == 1:
            assert f0 in (0, 1) and f1 == 0xFFFFFFFF
        else:
            assert (f0, f1) == (0, 1)


def test_repaint_sco_ground_to_snow_sequential_rle_and_idempotent():
    tail = _make_synthetic_tail(invert_face=False)
    tail_snow = inj.repaint_sco_ground_to_snow(tail)
    _, _, _, gp1 = tsa.parse_tail_aimesh(tail_snow)
    res1 = aca.audit_ground_paint_snow(gp1)
    assert res1["ok"] is True
    assert res1["exact_eof"] is True
    assert res1["layers_found"] == 13
    assert res1["sizes"]["snow"] > 40
    assert res1["sizes"]["brown_stone"] == 4
    assert res1["sizes"]["pebbles"] == 4
    assert res1["sizes"]["ground_elevation"] > 4
    assert res1["sizes"]["ground_leveling"] > 4

    # 2nd pass must remain valid and byte-identical
    tail_snow_2 = inj.repaint_sco_ground_to_snow(tail_snow)
    assert tail_snow_2 == tail_snow


def test_repaint_sco_ground_to_snow_raises_on_bad_magic_or_truncated_rle():
    bad_magic_tail = struct.pack("<I", 4) + b"\x00\x00\x00\x00" + struct.pack("<5i", 12345, 12, 11, 10, 10)
    with pytest.raises(RuntimeError):
        inj.repaint_sco_ground_to_snow(bad_magic_tail)

    bad_eof_tail = struct.pack("<I", 4) + b"\x00\x00\x00\x00" + struct.pack("<5i", GP_MAGIC, 12, 0, 10, 10) + b"\x00\x00"
    with pytest.raises(RuntimeError):
        inj.repaint_sco_ground_to_snow(bad_eof_tail)


def test_env_guards_skip_repaint_and_aimesh_fix(monkeypatch):
    tail = _make_synthetic_tail(invert_face=True)
    monkeypatch.setenv("CURAW_SKIP_REPAINT", "1")
    assert inj.repaint_sco_ground_to_snow(tail) == tail

    monkeypatch.setenv("CURAW_SKIP_AIMESH_FIX", "1")
    snapped, out_tail = inj.snap_eps_and_fix_aimesh_normals([(10, 5.0, 5.0, 12.5, 0.0)], tail)
    assert out_tail == tail
    assert snapped[0][3] == pytest.approx(10.15, abs=1e-2)


def test_snap_eps_and_fix_aimesh_normals_flips_inverted_and_snaps_floating_ep():
    tail = _make_synthetic_tail(invert_face=True)
    v0, _e0, f0, _g0 = tsa.parse_tail_aimesh(tail)
    assert tsa.face_normal_z(v0, f0[0][0]) < 0.0

    eps_in = [(23, 5.0, 5.0, 12.99, 270.0)]
    snapped, fixed_tail = inj.snap_eps_and_fix_aimesh_normals(eps_in, tail)
    assert isinstance(fixed_tail, bytes)
    v1, e1, f1, _g1 = tsa.parse_tail_aimesh(fixed_tail)
    assert tsa.face_normal_z(v1, f1[0][0]) > 0.0
    assert all(e[0] == 1 and e[3] == 0 and e[4] == 0xFFFFFFFF for e in e1)
    assert snapped[0][0] == 23
    assert snapped[0][3] == pytest.approx(10.15, abs=1e-2)


def test_parse_and_repack_aimesh_with_nonzero_face_keys():
    verts = [(0.0, 0.0, 10.0), (10.0, 0.0, 10.0), (10.0, 10.0, 10.0), (0.0, 10.0, 10.0)]
    gp = _make_synthetic_gp()
    fvs = [0, 3, 2, 1]
    edges = [(1, 0, 3, 0, 0xFFFFFFFF), (1, 3, 2, 0, 0xFFFFFFFF), (1, 2, 1, 0, 0xFFFFFFFF), (1, 1, 0, 0, 0xFFFFFFFF)]
    ai = bytearray()
    ai.extend(struct.pack("<I", len(verts)))
    for v in verts:
        ai.extend(struct.pack("<3f", *v))
    ai.extend(struct.pack("<I", len(edges)))
    for e in edges:
        ai.extend(struct.pack("<5I", *e))
    ai.extend(struct.pack("<I", 1))
    ai.extend(struct.pack("<I", 4))
    ai.extend(struct.pack("<4I", *fvs))
    ai.extend(struct.pack("<4I", 0, 1, 2, 3))
    ai.extend(struct.pack("<4I", 0, 2, 0x1111, 0x2222))
    raw_tail = struct.pack("<I", len(ai)) + bytes(ai) + gp

    snapped, fixed_tail = inj.snap_eps_and_fix_aimesh_normals([(10, 5.0, 5.0, 12.5, 0.0)], raw_tail)
    v1, _e1, f1, _g1 = tsa.parse_tail_aimesh(fixed_tail)
    assert tsa.face_normal_z(v1, f1[0][0]) > 0.0
    assert f1[0][2] == ("raw", struct.pack("<4I", 0, 2, 0x1111, 0x2222))
    assert snapped[0][3] == pytest.approx(10.15, abs=1e-2)
