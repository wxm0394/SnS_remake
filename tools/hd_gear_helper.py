#!/usr/bin/env python3
"""Shared helper to stamp real HD gear_16 cast-bronze cogwheels into Warband BRF sub-meshes."""
import json
import math
import pathlib
import struct

UNIT_GEAR_JSON = pathlib.Path(__file__).resolve().parent / "sp_hd_gear_16_unit.json"


def _pack_tag(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def build_hd_gear_cluster_raw(mesh_name: str, mat_name: str, gear_specs, rigid_bone_idx=None) -> bytes:
    """
    Build a Warband BRF raw mesh containing one or more real HD `gear_16` cogwheels.
    Each item in `gear_specs` is (cx, cy, cz, radius, width[, rot_x_deg]).
    `sp_hd_gear_16_unit.json` has radius=1.0 in YZ plane, axle along X in [-0.156, +0.156].
    """
    g = json.loads(UNIT_GEAR_JSON.read_text(encoding="utf-8"))
    base_pos = g["positions"]
    base_verts = g["verts"]
    base_tris = g["tris"]
    unit_half_w = max(abs(p[0]) for p in base_pos) or 0.156

    all_pos = []
    all_verts = []
    all_tris = []

    for spec in gear_specs:
        cx, cy, cz, rad, width = spec[:5]
        rot_deg = spec[5] if len(spec) > 5 else 0.0
        ca = math.cos(math.radians(rot_deg))
        sa = math.sin(math.radians(rot_deg))
        sx = (width * 0.5) / unit_half_w

        p_off = len(all_pos)
        v_off = len(all_verts)

        for px, py, pz in base_pos:
            ry = py * ca - pz * sa
            rz = py * sa + pz * ca
            all_pos.append((cx + px * sx, cy + ry * rad, cz + rz * rad))

        for pi, nx, ny, nz, u, v_uv in base_verts:
            rny = ny * ca - nz * sa
            rnz = ny * sa + nz * ca
            nl = math.sqrt(nx * nx + rny * rny + rnz * rnz) or 1.0
            all_verts.append((pi + p_off, nx / nl, rny / nl, rnz / nl, u, v_uv))

        for a, b, c in base_tris:
            all_tris.append((a + v_off, b + v_off, c + v_off))

    parts = [
        _pack_tag(mesh_name),
        struct.pack("<I", 0x20000),
        _pack_tag(mat_name),
        struct.pack("<I", len(all_pos)),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in all_pos),
    ]
    if rigid_bone_idx is None:
        parts.append(struct.pack("<I", 0))
    else:
        parts.append(struct.pack("<I", 1))
        parts.append(struct.pack("<2I", rigid_bone_idx, len(all_pos)))
        parts.append(b"".join(struct.pack("<If", i, 1.0) for i in range(len(all_pos))))
    parts.append(struct.pack("<I", 0))  # 0 extra frames
    parts.append(struct.pack("<I", len(all_verts)))
    vbuf = bytearray(28 * len(all_verts))
    for i, (pi, nx, ny, nz, u, v_uv) in enumerate(all_verts):
        struct.pack_into("<iI3f2f", vbuf, i * 28, pi, 0xFFFFFFFF, nx, ny, nz, u, v_uv)
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(all_tris)))
    parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in all_tris))
    return b"".join(parts)
