#!/usr/bin/env python3
"""Unit tests for K2 Curaw (town_11) injector fixes, siege auditor registration, and AI-Mesh auditor."""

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


def _make_synthetic_gp(pebbles_len: int = 2048, brown_len: int = 512) -> bytes:
    layers = [
        (0, b"gray_stone", b"\x01" * 64),
        (1, b"brown_stone", b"\x02" * brown_len),
        (2, b"turf", b"\x03" * 32),
        (3, b"steppe", b"\x04" * 32),
        (4, b"snow", struct.pack("<i", 0)),
        (5, b"earth", b"\x05" * 128),
        (6, b"desert", b"\x06" * 32),
        (7, b"forest", b"\x07" * 64),
        (8, b"pebbles", b"\x08" * pebbles_len),
        (9, b"village", b"\x09" * 64),
        (10, b"path", b"\x0a" * 64),
    ]
    body = bytearray()
    for lno, nm, payload in layers:
        body.extend(struct.pack("<ii", lno, len(nm)) + nm + payload)
    total_len = 20 + len(body)
    hdr = struct.pack("<5i", GP_MAGIC, total_len - 8, 11, 100, 100)
    return hdr + bytes(body)


def _make_synthetic_tail(invert_face: bool = False) -> bytes:
    verts = [(0.0, 0.0, 10.0), (10.0, 0.0, 10.0), (10.0, 10.0, 10.0), (0.0, 10.0, 10.0)]
    gp = _make_synthetic_gp()
    if not invert_face:
        tail, *_ = tsa.pack_tail_aimesh(verts, [([0, 1, 2, 3], 0, 0)], gp)
        return tail
    # Build raw AI-Mesh binary with an intentionally inverted (CW) quad face to test repair
    fvs = [0, 3, 2, 1]
    edges = [(0, 3, 0, 0xFFFFFFFF, 0), (3, 2, 0, 0xFFFFFFFF, 0), (2, 1, 0, 0xFFFFFFFF, 0), (1, 0, 0, 0xFFFFFFFF, 0)]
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


def test_repaint_sco_ground_to_snow_clears_brown_stone_and_is_idempotent():
    tail = _make_synthetic_tail(invert_face=False)
    tail_snow = inj.repaint_sco_ground_to_snow(tail)
    _, _, _, gp1 = tsa.parse_tail_aimesh(tail_snow)
    res1 = aca.audit_ground_paint_snow(gp1)
    assert res1["ok"] is True
    assert res1["sizes"]["snow"] == 2048
    assert res1["sizes"]["brown_stone"] == 4
    assert res1["sizes"]["pebbles"] == 4

    # 2nd pass must remain valid and byte-identical
    tail_snow_2 = inj.repaint_sco_ground_to_snow(tail_snow)
    assert tail_snow_2 == tail_snow


def test_repaint_sco_ground_to_snow_raises_on_bad_magic_or_incomplete_layers():
    bad_magic_tail = struct.pack("<I", 4) + b"\x00\x00\x00\x00" + struct.pack("<5i", 12345, 12, 11, 10, 10)
    with pytest.raises(RuntimeError):
        inj.repaint_sco_ground_to_snow(bad_magic_tail)

    incomplete_tail = struct.pack("<I", 4) + b"\x00\x00\x00\x00" + struct.pack("<5i", GP_MAGIC, 12, 11, 10, 10)
    with pytest.raises(RuntimeError):
        inj.repaint_sco_ground_to_snow(incomplete_tail)


def test_snap_eps_and_fix_aimesh_normals_flips_inverted_and_snaps_floating_ep():
    tail = _make_synthetic_tail(invert_face=True)
    v0, _e0, f0, _g0 = tsa.parse_tail_aimesh(tail)
    assert tsa.face_normal_z(v0, f0[0][0]) < 0.0

    eps_in = [(23, 5.0, 5.0, 12.99, 270.0)]
    snapped, fixed_tail = inj.snap_eps_and_fix_aimesh_normals(eps_in, tail)
    assert isinstance(fixed_tail, bytes)
    v1, _e1, f1, _g1 = tsa.parse_tail_aimesh(fixed_tail)
    assert tsa.face_normal_z(v1, f1[0][0]) > 0.0
    assert snapped[0][0] == 23
    assert snapped[0][3] == pytest.approx(10.15, abs=1e-2)


def test_parse_and_repack_aimesh_with_nonzero_face_keys():
    verts = [(0.0, 0.0, 10.0), (10.0, 0.0, 10.0), (10.0, 10.0, 10.0), (0.0, 10.0, 10.0)]
    gp = _make_synthetic_gp()
    fvs = [0, 3, 2, 1]  # inverted on purpose
    edges = [(0, 3, 0, 0xFFFFFFFF, 0), (3, 2, 0, 0xFFFFFFFF, 0), (2, 1, 0, 0xFFFFFFFF, 0), (1, 0, 0, 0xFFFFFFFF, 0)]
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
    # fu=0, fe=2 extra uint32 face keys (0x1111, 0x2222)
    ai.extend(struct.pack("<4I", 0, 2, 0x1111, 0x2222))
    raw_tail = struct.pack("<I", len(ai)) + bytes(ai) + gp

    snapped, fixed_tail = inj.snap_eps_and_fix_aimesh_normals([(10, 5.0, 5.0, 12.5, 0.0)], raw_tail)
    v1, _e1, f1, _g1 = tsa.parse_tail_aimesh(fixed_tail)
    assert tsa.face_normal_z(v1, f1[0][0]) > 0.0
    assert f1[0][2] == ("raw", struct.pack("<4I", 0, 2, 0x1111, 0x2222))
    assert snapped[0][3] == pytest.approx(10.15, abs=1e-2)
