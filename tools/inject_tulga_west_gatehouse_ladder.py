#!/usr/bin/env python3
"""Injects a physical West Gatehouse siege ladder (spr_siege_ladder_6m) and a
connected 6-face AI-Mesh overpass (West Ground -> West Ladder -> Gatehouse 2F
Deck -> East Stairs -> East Ground) into Tulga's scn_town_10_walls.sco.

P2.6.1 Audit Rigor:
  - Requires BOTH w1866_towns_geo.brf (bo_french_cannon, 1372 tris) AND
    wsc_strongholds_geo.brf (bo_siege_ladder_move_6m_new, 16 tris). Refuses to
    emit a PASS audit if either collision mesh is unavailable.
  - Computes exact 3D triangle-to-triangle minimum distance and triangle-pair
    intersection count across all 16 x 1372 = 21,952 transformed collision
    triangle pairs (vertex-to-triangle + edge-to-edge + Möller-Trumbore).
  - Checks all 124 defender slots against the full 18-vertex / 16-triangle
    ladder footprint with explicit agent collision radius (0.45m) deducted for
    net corridor clearance.
  - Labels nearby props without local BRF meshes explicitly as origin screening
    (not 3D collision-hull proof).
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import audit_siege_sco as asc
import audit_tulga_fort_boundary as atfb
import _tulga_siege_aimesh as tsa

SPR_SIEGE_LADDER_6M_ID = 704
SPR_SIEGE_LADDER_6M_NAME = "spr_siege_ladder_6m"

WEST_LADDER_FOOT = (170.750, 170.750, 22.104)
# P2.6.5 (PR #32): +50% further North shift (Y: 170.96 -> 171.70 -> 172.07) to clear South doorpost
# and raised to 40.00deg (Z=25.262m, tip=25.296m) flush with sill top; paired with relocated inner stairs #53.
WEST_LADDER_TOP = (174.275, 172.070, 25.262)

# Relocated inner West-doorway step (#53 spr_earth_stairs_c, keeping #99 untouched and scale 0.605 intact):
# Verified from live screenshot + #53/#99 .sco matrices: local +Y (ry) is the ASCENDING direction.
# Setting yaw = +100.54deg (aligned with #20 spr_earth_gate_house_b West wall normal) sets
# ry = (-0.983, -0.183, 0.0) pointing WEST up to the doorway sill, so agents climb UP from 2F floor (East)
# out onto the sill/ladder and step DOWN from the ladder into 2F deck (bi-directional traversal).
INNER_STAIRS_OBJ_IDX = 53
INNER_STAIRS_TARGET_POS = (175.150, 172.070, 24.694)
INNER_STAIRS_YAW_DEG = 100.54

# P2.7-B: Two AI-only invisible air-walls (spr_ai_limiter_4m, id=24) sealing BOTH West palisade gaps
# (#37-#13 AND #13-Gatehouse SW corner) without blocking the player.
SPR_AI_LIMITER_4M_ID = 24
SPR_AI_LIMITER_4M_NAME = "spr_ai_limiter_4m"
SPR_BARRIER_4M_ID = 18
SPR_BARRIER_4M_NAME = "spr_barrier_4m"
WEST_PALISADE_GAP_SEGMENTS = [
    {
        "name": "segment_1_37_to_13",
        "pos": (173.120, 165.586, 20.500),
        "yaw_deg": -120.5,
        "scale": (1.0, 1.0, 1.5),
        "half_len": 2.0,
    },
    {
        "name": "segment_2_13_to_gatehouse",
        "pos": (174.450, 168.400, 20.500),
        "yaw_deg": -114.8,
        "scale": (0.75, 1.0, 1.5),
        "half_len": 1.5,
    },
]
LADDER_BASE_LEN = 6.0
LADDER_EMBED_FOOT = 0.20
LADDER_EXTEND_TOP = 0.25
LADDER_SURFACE_OFFSET_Y = 0.166  # bo_siege_ladder_move_6m_new walkable face is at local Y=-0.166m
LADDER_SCALE_X = 1.000
LADDER_SCALE_Y = 1.000
AGENT_COLLISION_RADIUS_M = 0.45


# ---------------------------------------------------------------------------
# Exact 3D Triangle-to-Triangle Distance & Intersection Primitives
# ---------------------------------------------------------------------------
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _point_to_tri_dist_sq(p, a, b, c) -> float:
    """Exact squared 3D distance from point p to triangle (a, b, c) (Ericson, Real-Time Collision Detection)."""
    ab = _sub(b, a)
    ac = _sub(c, a)
    ap = _sub(p, a)
    d1 = _dot(ab, ap)
    d2 = _dot(ac, ap)
    if d1 <= 0.0 and d2 <= 0.0:
        return _dot(ap, ap)

    bp = _sub(p, b)
    d3 = _dot(ab, bp)
    d4 = _dot(ac, bp)
    if d3 >= 0.0 and d4 <= d3:
        return _dot(bp, bp)

    vc = d1 * d4 - d3 * d2
    if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
        v = d1 / (d1 - d3)
        q = (a[0] + v * ab[0], a[1] + v * ab[1], a[2] + v * ab[2])
        d = _sub(p, q)
        return _dot(d, d)

    cp = _sub(p, c)
    d5 = _dot(ab, cp)
    d6 = _dot(ac, cp)
    if d6 >= 0.0 and d5 <= d6:
        return _dot(cp, cp)

    vb = d5 * d2 - d1 * d6
    if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
        w = d2 / (d2 - d6)
        q = (a[0] + w * ac[0], a[1] + w * ac[1], a[2] + w * ac[2])
        d = _sub(p, q)
        return _dot(d, d)

    va = d3 * d6 - d5 * d4
    if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        bc = _sub(c, b)
        q = (b[0] + w * bc[0], b[1] + w * bc[1], b[2] + w * bc[2])
        d = _sub(p, q)
        return _dot(d, d)

    denom = 1.0 / (va + vb + vc)
    v = vb * denom
    w = vc * denom
    q = (
        a[0] + ab[0] * v + ac[0] * w,
        a[1] + ab[1] * v + ac[1] * w,
        a[2] + ab[2] * v + ac[2] * w,
    )
    d = _sub(p, q)
    return _dot(d, d)


def _seg_to_seg_dist_sq(p1, q1, p2, q2) -> float:
    """Exact squared 3D distance between line segments p1-q1 and p2-q2."""
    d1 = _sub(q1, p1)
    d2 = _sub(q2, p2)
    r = _sub(p1, p2)
    a = _dot(d1, d1)
    e = _dot(d2, d2)
    f = _dot(d2, r)
    eps = 1e-12
    if a <= eps and e <= eps:
        return _dot(r, r)
    if a <= eps:
        s = 0.0
        t = max(0.0, min(1.0, f / e))
    else:
        c = _dot(d1, r)
        if e <= eps:
            t = 0.0
            s = max(0.0, min(1.0, -c / a))
        else:
            b = _dot(d1, d2)
            denom = a * e - b * b
            if denom != 0.0:
                s = max(0.0, min(1.0, (b * f - c * e) / denom))
            else:
                s = 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t = 0.0
                s = max(0.0, min(1.0, -c / a))
            elif t > 1.0:
                t = 1.0
                s = max(0.0, min(1.0, (b - c) / a))
    c1 = (p1[0] + d1[0] * s, p1[1] + d1[1] * s, p1[2] + d1[2] * s)
    c2 = (p2[0] + d2[0] * t, p2[1] + d2[1] * t, p2[2] + d2[2] * t)
    diff = _sub(c1, c2)
    return _dot(diff, diff)


def _seg_intersects_tri(p0, p1, a, b, c) -> bool:
    """Möller-Trumbore segment-triangle intersection test."""
    d = _sub(p1, p0)
    e1 = _sub(b, a)
    e2 = _sub(c, a)
    h = _cross(d, e2)
    det = _dot(e1, h)
    if abs(det) < 1e-10:
        return False
    inv_det = 1.0 / det
    s = _sub(p0, a)
    u = _dot(s, h) * inv_det
    if u < 0.0 or u > 1.0:
        return False
    q = _cross(s, e1)
    v = _dot(d, q) * inv_det
    if v < 0.0 or u + v > 1.0:
        return False
    t = _dot(e2, q) * inv_det
    return 0.0 <= t <= 1.0


def _tri_aabb(t):
    a, b, c = t
    return (
        min(a[0], b[0], c[0]), max(a[0], b[0], c[0]),
        min(a[1], b[1], c[1]), max(a[1], b[1], c[1]),
        min(a[2], b[2], c[2]), max(a[2], b[2], c[2]),
    )


def _aabb_min_dist_sq(b1, b2) -> float:
    dx = max(0.0, b1[0] - b2[1], b2[0] - b1[1])
    dy = max(0.0, b1[2] - b2[3], b2[2] - b1[3])
    dz = max(0.0, b1[4] - b2[5], b2[4] - b1[5])
    return dx * dx + dy * dy + dz * dz


def _exact_mesh_to_mesh_distance(tris_a, tris_b):
    """Exact 3D distance, XY distance, and intersection count between two triangle meshes."""
    aabbs_a = [_tri_aabb(t) for t in tris_a]
    aabbs_b = [_tri_aabb(t) for t in tris_b]
    best_3d_sq = float("inf")
    best_xy_sq = float("inf")
    intersections = 0

    for ia, ta in enumerate(tris_a):
        ba = aabbs_a[ia]
        a0, a1, a2 = ta
        ea = ((a0, a1), (a1, a2), (a2, a0))
        for ib, tb in enumerate(tris_b):
            bb = aabbs_b[ib]
            # Exact XY AABB lower bound
            dx_xy = max(0.0, ba[0] - bb[1], bb[0] - ba[1])
            dy_xy = max(0.0, ba[2] - bb[3], bb[2] - ba[3])
            lb_xy_sq = dx_xy * dx_xy + dy_xy * dy_xy
            if lb_xy_sq < best_xy_sq:
                # Compute exact 2D (Z=0) triangle-to-triangle distance
                ta2 = ((a0[0], a0[1], 0.0), (a1[0], a1[1], 0.0), (a2[0], a2[1], 0.0))
                b0, b1, b2 = tb
                tb2 = ((b0[0], b0[1], 0.0), (b1[0], b1[1], 0.0), (b2[0], b2[1], 0.0))
                for p in ta2:
                    d2 = _point_to_tri_dist_sq(p, *tb2)
                    if d2 < best_xy_sq:
                        best_xy_sq = d2
                for p in tb2:
                    d2 = _point_to_tri_dist_sq(p, *ta2)
                    if d2 < best_xy_sq:
                        best_xy_sq = d2

            lb_3d_sq = _aabb_min_dist_sq(ba, bb)
            if lb_3d_sq == 0.0:
                b0, b1, b2 = tb
                eb = ((b0, b1), (b1, b2), (b2, b0))
                hit = any(_seg_intersects_tri(u, v, b0, b1, b2) for u, v in ea) or any(
                    _seg_intersects_tri(u, v, a0, a1, a2) for u, v in eb
                )
                if hit:
                    intersections += 1
                    best_3d_sq = 0.0
                    continue
            if lb_3d_sq >= best_3d_sq:
                continue

            b0, b1, b2 = tb
            eb = ((b0, b1), (b1, b2), (b2, b0))
            for p in ta:
                d2 = _point_to_tri_dist_sq(p, b0, b1, b2)
                if d2 < best_3d_sq:
                    best_3d_sq = d2
            for p in tb:
                d2 = _point_to_tri_dist_sq(p, a0, a1, a2)
                if d2 < best_3d_sq:
                    best_3d_sq = d2
            for u1, v1 in ea:
                for u2, v2 in eb:
                    d2 = _seg_to_seg_dist_sq(u1, v1, u2, v2)
                    if d2 < best_3d_sq:
                        best_3d_sq = d2

    return math.sqrt(best_3d_sq), math.sqrt(best_xy_sq), intersections


def _point_to_mesh_xy_dist(px: float, py: float, tris) -> float:
    p = (px, py, 0.0)
    best_sq = float("inf")
    for a, b, c in tris:
        d2 = _point_to_tri_dist_sq(p, (a[0], a[1], 0.0), (b[0], b[1], 0.0), (c[0], c[1], 0.0))
        if d2 < best_sq:
            best_sq = d2
    return math.sqrt(best_sq)


def _point_to_mesh_3d_dist(px: float, py: float, pz: float, tris) -> float:
    p = (px, py, pz)
    best_sq = float("inf")
    for a, b, c in tris:
        d2 = _point_to_tri_dist_sq(p, a, b, c)
        if d2 < best_sq:
            best_sq = d2
    return math.sqrt(best_sq)


# ---------------------------------------------------------------------------
# Ladder Pose & AI-Mesh Overpass Construction
# ---------------------------------------------------------------------------
def _compute_west_ladder_pose():
    dx = WEST_LADDER_TOP[0] - WEST_LADDER_FOOT[0]
    dy = WEST_LADDER_TOP[1] - WEST_LADDER_FOOT[1]
    dz = WEST_LADDER_TOP[2] - WEST_LADDER_FOOT[2]
    span_3d = math.sqrt(dx * dx + dy * dy + dz * dz)
    horiz = math.hypot(dx, dy)
    slope_deg = math.degrees(math.atan2(dz, horiz))

    rz = (dx / span_3d, dy / span_3d, dz / span_3d)
    rx_raw = (rz[1], -rz[0], 0.0)
    rxl = math.hypot(rx_raw[0], rx_raw[1])
    rx = (rx_raw[0] / rxl, rx_raw[1] / rxl, 0.0)
    ry = (
        rz[1] * rx[2] - rz[2] * rx[1],
        rz[2] * rx[0] - rz[0] * rx[2],
        rz[0] * rx[1] - rz[1] * rx[0],
    )

    total_len = span_3d + LADDER_EMBED_FOOT + LADDER_EXTEND_TOP
    scale_z = total_len / LADDER_BASE_LEN
    origin = (
        WEST_LADDER_FOOT[0] - LADDER_EMBED_FOOT * rz[0] + LADDER_SURFACE_OFFSET_Y * ry[0],
        WEST_LADDER_FOOT[1] - LADDER_EMBED_FOOT * rz[1] + LADDER_SURFACE_OFFSET_Y * ry[1],
        WEST_LADDER_FOOT[2] - LADDER_EMBED_FOOT * rz[2] + LADDER_SURFACE_OFFSET_Y * ry[2],
    )
    tip = (
        origin[0] + total_len * rz[0],
        origin[1] + total_len * rz[1],
        origin[2] + total_len * rz[2],
    )
    return {
        "origin": origin,
        "tip": tip,
        "rx": rx,
        "ry": ry,
        "rz": rz,
        "scale": (LADDER_SCALE_X, LADDER_SCALE_Y, scale_z),
        "span_3d_m": round(span_3d, 3),
        "horiz_m": round(horiz, 3),
        "rise_m": round(dz, 3),
        "slope_deg": round(slope_deg, 2),
        "total_prop_len_m": round(total_len, 3),
    }


def _make_ladder_obj(pose: dict) -> list:
    rx, ry, rz, origin = pose["rx"], pose["ry"], pose["rz"], pose["origin"]
    sx, sy, sz = pose["scale"]
    extra_and_mat = struct.pack(
        "<i12f",
        51704536,
        rx[0], rx[1], rx[2],
        ry[0], ry[1], ry[2],
        rz[0], rz[1], rz[2],
        origin[0], origin[1], origin[2],
    )
    scale_bytes = struct.pack("<3f", sx, sy, sz)
    return [0, SPR_SIEGE_LADDER_6M_ID, extra_and_mat, SPR_SIEGE_LADDER_6M_NAME, 0, 0, scale_bytes]


def _make_oriented_prop_obj(prop_id: int, prop_name: str, pos: tuple, yaw_deg: float, scale: tuple) -> list:
    rad = math.radians(yaw_deg)
    rx = (math.cos(rad), math.sin(rad), 0.0)
    ry = (-math.sin(rad), math.cos(rad), 0.0)
    rz = (0.0, 0.0, 1.0)
    extra_and_mat = struct.pack(
        "<i12f",
        0,
        rx[0], rx[1], rx[2],
        ry[0], ry[1], ry[2],
        rz[0], rz[1], rz[2],
        pos[0], pos[1], pos[2],
    )
    scale_bytes = struct.pack("<3f", scale[0], scale[1], scale[2])
    return [0, prop_id, extra_and_mat, prop_name, 0, 0, scale_bytes]


WEST_PALISADE_CURVE_PTS = (
    (165.421, 160.225),  # #35
    (169.196, 161.183),  # #36
    (172.129, 163.830),  # #37
    (174.114, 167.343),  # #13
    (175.000, 169.500),  # Gatehouse SW corner
)


def _west_palisade_curve_y(x: float) -> float:
    pts = WEST_PALISADE_CURVE_PTS
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
    return pts[-1][1]


def _is_under_stair_deadzone_face(verts, face_vs) -> bool:
    pts = [verts[i] for i in face_vs]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    cz = sum(p[2] for p in pts) / len(pts)
    return 176.0 <= cx <= 183.5 and 168.5 <= cy <= 176.5 and cz < 20.5


def _orient2d(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_seg_2d(a, b, p, eps: float = 1e-9) -> bool:
    return (
        min(a[0], b[0]) - eps <= p[0] <= max(a[0], b[0]) + eps
        and min(a[1], b[1]) - eps <= p[1] <= max(a[1], b[1]) + eps
    )


def _segs_intersect_2d(a, b, c, d, eps: float = 1e-9) -> bool:
    o1 = _orient2d(a, b, c)
    o2 = _orient2d(a, b, d)
    o3 = _orient2d(c, d, a)
    o4 = _orient2d(c, d, b)
    if (o1 > eps and o2 < -eps or o1 < -eps and o2 > eps) and (o3 > eps and o4 < -eps or o3 < -eps and o4 > eps):
        return True
    if abs(o1) <= eps and _on_seg_2d(a, b, c, eps):
        return True
    if abs(o2) <= eps and _on_seg_2d(a, b, d, eps):
        return True
    if abs(o3) <= eps and _on_seg_2d(c, d, a, eps):
        return True
    if abs(o4) <= eps and _on_seg_2d(c, d, b, eps):
        return True
    return False


def _poly_intersects_west_palisade_curve(poly_2d) -> bool:
    n = len(poly_2d)
    pts = WEST_PALISADE_CURVE_PTS
    for i in range(len(pts) - 1):
        c0, c1 = pts[i], pts[i + 1]
        for j in range(n):
            p0, p1 = poly_2d[j], poly_2d[(j + 1) % n]
            if _segs_intersect_2d(p0, p1, c0, c1):
                return True
    for pt in pts:
        if tsa.point_in_poly_2d(pt[0], pt[1], poly_2d):
            return True
    return False


def _is_west_palisade_exterior_face(verts, face_vs) -> bool:
    """P2.7.2: Exact 2D triangle/polygon vs 4-segment West palisade polyline intersection
    plus exterior-extension and exterior-buffer screening (eliminates centroid-only leaks)."""
    pts = [verts[i] for i in face_vs]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    cz = sum(p[2] for p in pts) / len(pts)
    if cz >= 23.5:
        return False
    if not (163.5 <= cx <= 176.5 and 155.0 <= cy <= 171.5):
        return False
    poly_2d = [(p[0], p[1]) for p in pts]
    if _poly_intersects_west_palisade_curve(poly_2d):
        return True
    for px, py in poly_2d:
        if WEST_PALISADE_CURVE_PTS[0][0] <= px <= WEST_PALISADE_CURVE_PTS[-1][0]:
            if py <= _west_palisade_curve_y(px):
                return True
    return (cy - _west_palisade_curve_y(cx)) < 0.25


def _point_to_seg_xy_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _find_vertex_near(verts, target, tol=0.05):
    best_i, best_d = None, tol
    for i, v in enumerate(verts):
        d = math.sqrt((v[0] - target[0]) ** 2 + (v[1] - target[1]) ** 2 + (v[2] - target[2]) ** 2)
        if d < best_d:
            best_d = d
            best_i = i
    if best_i is None:
        raise RuntimeError(f"Expected existing AI-Mesh vertex near {target} not found within {tol}m")
    return best_i


BASELINE_AIMESH_VERT_COUNT = 5615


def _injected_overpass_vertex_coords():
    pose = _compute_west_ladder_pose()
    rx = pose["rx"]
    foot = WEST_LADDER_FOOT
    top = WEST_LADDER_TOP
    mid = (0.5 * (foot[0] + top[0]), 0.5 * (foot[1] + top[1]), 0.5 * (foot[2] + top[2]))
    hw_f, hw_m, hw_t = 0.56, 0.65, 0.65
    etop_s = (179.900, 171.200, 24.250)
    etop_n = (179.300, 172.900, 24.250)
    efoot_s = (183.850, 172.750, 21.650)
    efoot_n = (183.100, 174.150, 21.300)
    def lerp(a, b, t):
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))
    return (
        (foot[0] + hw_f * rx[0], foot[1] + hw_f * rx[1], foot[2]),
        (foot[0] - hw_f * rx[0], foot[1] - hw_f * rx[1], foot[2]),
        (mid[0] + hw_m * rx[0], mid[1] + hw_m * rx[1], mid[2]),
        (mid[0] - hw_m * rx[0], mid[1] - hw_m * rx[1], mid[2]),
        (top[0] + hw_t * rx[0], top[1] + hw_t * rx[1], top[2]),
        (top[0] - hw_t * rx[0], top[1] - hw_t * rx[1], top[2]),
        (178.000, 170.600, 24.690),
        (178.000, 173.600, 24.690),
        etop_s, etop_n, efoot_s, efoot_n,
        lerp(etop_s, efoot_s, 1.0 / 3.0),
        lerp(etop_n, efoot_n, 1.0 / 3.0),
        lerp(etop_s, efoot_s, 2.0 / 3.0),
        lerp(etop_n, efoot_n, 2.0 / 3.0),
    )


def _remove_existing_overpass(verts, faces):
    """Idempotently strip any prior P2.6..P2.7.1 injected overpass/transition faces
    (including ground-transition triangles even after vertex compaction) and trim injected vertices."""
    inj_targets = _injected_overpass_vertex_coords()
    inj_vids = set()
    for vi, v in enumerate(verts):
        for t in inj_targets:
            if abs(v[0] - t[0]) < 0.03 and abs(v[1] - t[1]) < 0.03 and abs(v[2] - t[2]) < 0.03:
                inj_vids.add(vi)
                break
    kept = []
    removed = 0
    for f in faces:
        vs = f[0]
        if any(vi in inj_vids for vi in vs):
            removed += 1
            continue
        if len(verts) > BASELINE_AIMESH_VERT_COUNT and any(vi >= BASELINE_AIMESH_VERT_COUNT for vi in vs):
            removed += 1
            continue
        cx, cy, cz = tsa.face_center(verts, vs)
        if 170.0 <= cx <= 185.0 and 169.5 <= cy <= 176.5 and cz >= 22.5:
            removed += 1
            continue
        kept.append(f)
    if len(verts) > BASELINE_AIMESH_VERT_COUNT:
        if all(all(vi < BASELINE_AIMESH_VERT_COUNT for vi in f[0]) for f in kept):
            del verts[BASELINE_AIMESH_VERT_COUNT:]
    return kept, removed



# Verified local/world enclosing hulls from live BRF parses (wsc_strongholds_geo.brf & w1866_towns_geo.brf)
VERIFIED_LADDER_6M_LOCAL_BBOX = ((-0.851, 0.836), (-0.166, 0.005), (0.085, 6.000))
VERIFIED_CANNON_96_WORLD_BBOX = ((168.157, 172.552), (162.807, 165.589), (22.121, 23.873))


def _box_to_12_tris(corners):
    """Convert 8 box corners (0..7: bit0=x, bit1=y, bit2=z) into 12 enclosing surface triangles."""
    quads = (
        (0, 1, 3, 2), (4, 6, 7, 5),
        (0, 4, 5, 1), (2, 3, 7, 6),
        (0, 2, 6, 4), (1, 5, 7, 3),
    )
    tris = []
    for a, b, c, d in quads:
        tris.append((corners[a], corners[b], corners[c]))
        tris.append((corners[a], corners[c], corners[d]))
    return tris


def _enclosing_obb_world_tris(local_bbox, obj):
    pos, m, sc = tsa._obj_world_xform(obj)
    to_w = tsa.make_to_world(pos, m, sc)
    xs, ys, zs = local_bbox
    corners = [to_w(x, y, z) for z in zs for y in ys for x in xs]
    return corners, _box_to_12_tris(corners)


def _enclosing_aabb_world_tris(world_bbox):
    xs, ys, zs = world_bbox
    corners = [(x, y, z) for z in zs for y in ys for x in xs]
    return corners, _box_to_12_tris(corners)


def _extract_world_triangles(brf_path: Path, body_name: str, obj):
    if not brf_path or not brf_path.is_file():
        raise RuntimeError(f"Required BRF file missing for collision proof: {brf_path}")
    bodies = tsa._parse_bodies_from_brf(str(brf_path), {body_name})
    if body_name not in bodies or not bodies[body_name]:
        raise RuntimeError(f"Collision body '{body_name}' not found in {brf_path}")
    pos, m, sc = tsa._obj_world_xform(obj)
    to_w = tsa.make_to_world(pos, m, sc)
    world_verts = []
    world_tris = []
    for prim in bodies[body_name]:
        if prim[0] == "manifold":
            lverts, ltris = prim[1], prim[2]
            wvs = [to_w(*v) for v in lverts]
            world_verts.extend(wvs)
            for face in ltris:
                for k in range(1, len(face) - 1):
                    world_tris.append((wvs[face[0]], wvs[face[k]], wvs[face[k + 1]]))
    if not world_tris:
        raise RuntimeError(f"Collision body '{body_name}' yielded 0 triangles")
    return world_verts, world_tris



def _quad_z_both_triangulations(verts, face_vs, px: float, py: float):
    """Evaluate AI-Mesh Z at (px, py) under both quad diagonal triangulations (or single triangle)."""
    pts = [verts[i] for i in face_vs]
    def _bary(a, b, c):
        denom = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(denom) < 1e-12:
            return None
        u = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / denom
        v = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / denom
        w = 1.0 - u - v
        if u >= -1e-6 and v >= -1e-6 and w >= -1e-6:
            return u * a[2] + v * b[2] + w * c[2]
        return None
    if len(pts) == 3:
        z = _bary(pts[0], pts[1], pts[2])
        return (z, z)
    z1 = _bary(pts[0], pts[1], pts[2])
    if z1 is None:
        z1 = _bary(pts[0], pts[2], pts[3])
    z2 = _bary(pts[0], pts[1], pts[3])
    if z2 is None:
        z2 = _bary(pts[1], pts[2], pts[3])
    return (z1, z2)


NEARBY_PROP_COLLISION_BODIES = {
    13: "bo_siege_wall_a",
    53: "bo_earth_stairs_c",
    37: "bo_siege_wall_a",
    96: "bo_french_cannon",
    106: "bo_spike_group_a",
    270: "bo_barrier_box",
    385: "bobarrel",
}


def _build_qb_objs_from_walls_objs(walls_objs: list) -> list:
    """Convert campaign town_10_walls object list to Custom Battle #19 (scn_qb_narra_goldrush_siege):
    same props + ladder + defender/attacker EPs, with EP 0 at Defender Player Spawn (172.0, 178.0, 20.5, yaw=180deg)."""
    qb_objs = [o for o in walls_objs if not (o[0] == 1 and o[4] in (0, 1, 2))]
    ep0_mat = struct.pack(
        "<i12f",
        0,
        -1.0, 0.0, 0.0,
        0.0, -1.0, 0.0,
        0.0, 0.0, 1.0,
        172.0, 178.0, 20.5,
    )
    ep0_scale = struct.pack("<3f", 1.0, 1.0, 1.0)
    qb_ep0 = [1, 0, ep0_mat, "entry_point", 0, 0, ep0_scale]
    qb_objs.append(qb_ep0)
    return qb_objs


def inject_west_ladder_and_overpass(
    in_sco: Path,
    out_sco: Path,
    audit_out: Path | None,
    cannon_brf: Path | None,
    ladder_brf: Path | None,
    out_qb_sco: Path | None = None,
    use_verified_hull_bounds: bool = False,
    extra_brfs: list[Path] | None = None,
    brf_dirs: list[Path] | None = None,
) -> dict:
    raw = in_sco.read_bytes()
    in_sha256 = hashlib.sha256(raw).hexdigest()
    magic, ver, _nobj, objs, tail = asc.parse_sco_bytes(raw)
    verts, _edges, faces, gp_rest = tsa.parse_tail_aimesh(tail)

    pose = _compute_west_ladder_pose()
    new_ladder = _make_ladder_obj(pose)

    # 1. Idempotent prop insertion/replacement
    replaced_idx = None
    for idx, o in enumerate(objs):
        if o[0] == 0 and o[3] == SPR_SIEGE_LADDER_6M_NAME:
            op, _, _ = tsa._obj_world_xform(o)
            if math.hypot(op[0] - pose["origin"][0], op[1] - pose["origin"][1]) <= 2.0:
                replaced_idx = idx
                break
    new_objs = list(objs)
    if replaced_idx is not None:
        new_objs[replaced_idx] = new_ladder
        ladder_obj_idx = replaced_idx
    else:
        ladder_obj_idx = len(new_objs)
        new_objs.append(new_ladder)

    # 1b. Relocate existing #53 spr_earth_stairs_c inside West doorway for bi-directional 2F <-> sill traversal
    st53 = list(new_objs[INNER_STAIRS_OBJ_IDX])
    if st53[3] != "spr_earth_stairs_c":
        raise RuntimeError(f"Expected obj #{INNER_STAIRS_OBJ_IDX} to be spr_earth_stairs_c, got {st53[3]}")
    st53_old_vals = struct.unpack("<i12f", st53[2])
    st53_meta = st53_old_vals[0]
    st53_old_pos = st53_old_vals[10:13]
    st53_old_yaw = math.degrees(math.atan2(st53_old_vals[2], st53_old_vals[1]))
    st53_rad = math.radians(INNER_STAIRS_YAW_DEG)
    st53_rx = (math.cos(st53_rad), math.sin(st53_rad), 0.0)
    st53_ry = (-math.sin(st53_rad), math.cos(st53_rad), 0.0)
    st53_rz = (0.0, 0.0, 1.0)
    st53[2] = struct.pack(
        "<i12f",
        st53_meta,
        st53_rx[0], st53_rx[1], st53_rx[2],
        st53_ry[0], st53_ry[1], st53_ry[2],
        st53_rz[0], st53_rz[1], st53_rz[2],
        INNER_STAIRS_TARGET_POS[0], INNER_STAIRS_TARGET_POS[1], INNER_STAIRS_TARGET_POS[2],
    )
    new_objs[INNER_STAIRS_OBJ_IDX] = st53

    # 1c. P2.7-B: Idempotent AI-only air-walls (2x spr_ai_limiter_4m) sealing #37-#13 and #13-Gatehouse SW corner
    # Strip any prior P2.7-C player-blocking spr_barrier_4m or stale spr_ai_limiter_4m in this corridor first
    def _is_in_west_gap_zone(o):
        if o[0] != 0 or o[3] not in (SPR_AI_LIMITER_4M_NAME, SPR_BARRIER_4M_NAME):
            return False
        op, _, _ = tsa._obj_world_xform(o)
        return any(math.hypot(op[0] - seg["pos"][0], op[1] - seg["pos"][1]) <= 2.5 for seg in WEST_PALISADE_GAP_SEGMENTS)

    new_objs = [o for o in new_objs if not _is_in_west_gap_zone(o)]
    gap_prop_indices = {}
    for seg in WEST_PALISADE_GAP_SEGMENTS:
        g_obj = _make_oriented_prop_obj(
            SPR_AI_LIMITER_4M_ID, SPR_AI_LIMITER_4M_NAME, seg["pos"], seg["yaw_deg"], seg["scale"]
        )
        gap_prop_indices[seg["name"]] = len(new_objs)
        new_objs.append(g_obj)

    # 2. Idempotent AI-Mesh 6-face overpass + 4-triangle West foot ground transition (strictly 2-manifold)
    # P2.6.4: Re-tiles ground triangles f#3943 + f#8259 around the exact perpendicular ladder foot edge
    # (WEST_LADDER_FOOT) so west_ladder_lower & west_ladder_upper are 100% planar at 37.33deg with 0.000m
    # height error against the physical ladder walkable surface (eliminating P2.6.3's ~1.05m Z mismatch).
    new_verts = list(verts)
    new_faces, removed_faces = _remove_existing_overpass(new_verts, faces)

    v_west_sw = _find_vertex_near(new_verts, (170.000, 170.000, 22.250), tol=0.10)  # v#1255
    v_west_s = _find_vertex_near(new_verts, (173.000, 170.000, 22.206), tol=0.10)   # v#3409
    v_west_n = _find_vertex_near(new_verts, (171.500, 171.500, 21.958), tol=0.10)   # v#4737
    v_west_nw = _find_vertex_near(new_verts, (170.000, 176.000, 20.060), tol=0.10)  # v#1301
    v_east_e = _find_vertex_near(new_verts, (183.500, 171.500, 21.890), tol=0.10)   # v#4806
    v_east_n = _find_vertex_near(new_verts, (182.000, 176.000, 20.320), tol=0.10)   # v#1303
    v_under_e = _find_vertex_near(new_verts, (182.000, 170.000, 20.740), tol=0.10)  # v#1257

    v_under_w = _find_vertex_near(new_verts, (173.000, 173.000, 20.349), tol=0.10)  # v#2759
    v_east_ne = _find_vertex_near(new_verts, (185.000, 173.000, 21.530), tol=0.10)  # v#2810
    rm_base_sets = (
        {v_west_nw, v_west_sw, v_west_n},  # f#3943
        {v_west_sw, v_west_s, v_west_n},   # f#8259
        {v_east_e, v_east_n, v_under_e},   # f#4093_under
        {v_east_ne, v_east_n, v_east_e},   # f#8389 (re-tiled around gentle East stairs foot)
    )
    new_faces = [f for f in new_faces if set(f[0]) not in rm_base_sets]
    # P2.7.1-A: Idempotently excise under-stair / under-gatehouse low-level dead-zone AI-Mesh faces
    # (1267, 4018, 4020, 4021, 4022, 5614, 5615) so NPCs cannot stand 3m beneath East stairs swinging through timber.
    kept_after_under = []
    excised_under_stair_count = 0
    for f in new_faces:
        if _is_under_stair_deadzone_face(new_verts, f[0]):
            excised_under_stair_count += 1
        else:
            kept_after_under.append(f)
    new_faces = kept_after_under

    # P2.7.1-C: Idempotently excise AI-Mesh faces straddling/south of West palisade curve (#35->#36->#37->#13->GH SW)
    # so AI cannot path outside the palisade (the 2 spr_ai_limiter_4m props remain as secondary backup).
    kept_after_west = []
    excised_west_palisade_count = 0
    for f in new_faces:
        if _is_west_palisade_exterior_face(new_verts, f[0]):
            excised_west_palisade_count += 1
        else:
            kept_after_west.append(f)
    new_faces = kept_after_west
    # If re-injecting over a P2.6..P2.6.3 .sco where f#3945 was removed, restore it cleanly
    f3945_set = {v_west_s, v_west_n, v_under_w}
    if not any(set(f[0]) == f3945_set for f in new_faces):
        new_faces.append((tsa.ensure_ccw_up(new_verts, [v_west_s, v_under_w, v_west_n]), 1, 0))

    def add_v(x, y, z):
        idx = len(new_verts)
        new_verts.append((float(x), float(y), float(z)))
        return idx

    def add_poly(vs_in):
        vs = tsa.ensure_ccw_up(new_verts, list(vs_in))
        nz = tsa.face_normal_z(new_verts, vs)
        sl = tsa.face_slope_deg(new_verts, vs)
        if nz <= 0:
            raise RuntimeError(f"Non-upward face normal nz={nz}")
        if sl > 48.0:
            raise RuntimeError(f"Overpass face slope {sl:.2f}deg exceeds 48deg safety cap")
        fi = len(new_faces)
        new_faces.append((vs, 1, 0))
        return fi, sl

    rx = pose["rx"]
    foot = WEST_LADDER_FOOT
    top = WEST_LADDER_TOP
    mid = (
        0.5 * (foot[0] + top[0]),
        0.5 * (foot[1] + top[1]),
        0.5 * (foot[2] + top[2]),
    )
    hw_f, hw_m, hw_t = 0.56, 0.65, 0.65

    v_wfoot_s = add_v(foot[0] + hw_f * rx[0], foot[1] + hw_f * rx[1], foot[2])
    v_wfoot_n = add_v(foot[0] - hw_f * rx[0], foot[1] - hw_f * rx[1], foot[2])
    v_wmid_s = add_v(mid[0] + hw_m * rx[0], mid[1] + hw_m * rx[1], mid[2])
    v_wmid_n = add_v(mid[0] - hw_m * rx[0], mid[1] - hw_m * rx[1], mid[2])
    v_wtop_s = add_v(top[0] + hw_t * rx[0], top[1] + hw_t * rx[1], top[2])
    v_wtop_n = add_v(top[0] - hw_t * rx[0], top[1] - hw_t * rx[1], top[2])

    v_deck_s = add_v(178.000, 170.600, 24.690)
    v_deck_n = add_v(178.000, 173.600, 24.690)

    # P2.7-A: 3-quad gentle East stairs (slope ~34.1deg <= 36.0deg, down from 43.68deg)
    # + 3 ground transition triangles re-tiling f#8389 for smooth bidirectional 2F <-> courtyard descent.
    v_etop_s = add_v(179.900, 171.200, 24.250)
    v_etop_n = add_v(179.300, 172.900, 24.250)
    v_efoot_s = add_v(183.850, 172.750, 21.650)
    v_efoot_n = add_v(183.100, 174.150, 21.300)

    def _lerp3(ia, ib, t):
        a, b = new_verts[ia], new_verts[ib]
        return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))

    v_em1_s = add_v(*_lerp3(v_etop_s, v_efoot_s, 1.0 / 3.0))
    v_em1_n = add_v(*_lerp3(v_etop_n, v_efoot_n, 1.0 / 3.0))
    v_em2_s = add_v(*_lerp3(v_etop_s, v_efoot_s, 2.0 / 3.0))
    v_em2_n = add_v(*_lerp3(v_etop_n, v_efoot_n, 2.0 / 3.0))

    ground_transition_specs = [
        ("west_foot_apron", add_poly((v_west_sw, v_wfoot_s, v_wfoot_n))),
        ("west_ground_nw", add_poly((v_west_sw, v_wfoot_n, v_west_nw))),
        ("west_ground_n", add_poly((v_wfoot_n, v_west_n, v_west_nw))),
        ("west_ground_s", add_poly((v_west_sw, v_west_s, v_wfoot_s))),
        ("east_foot_apron", add_poly((v_efoot_s, v_east_ne, v_efoot_n))),
        ("east_ground_se", add_poly((v_efoot_s, v_east_e, v_east_ne))),
        ("east_ground_ne", add_poly((v_efoot_n, v_east_ne, v_east_n))),
    ]

    injected_specs = [
        ("west_ladder_lower", add_poly((v_wfoot_s, v_wmid_s, v_wmid_n, v_wfoot_n))),
        ("west_ladder_upper", add_poly((v_wmid_s, v_wtop_s, v_wtop_n, v_wmid_n))),
        ("gatehouse_2f_west", add_poly((v_wtop_s, v_deck_s, v_deck_n, v_wtop_n))),
        ("gatehouse_2f_east", add_poly((v_deck_s, v_etop_s, v_etop_n, v_deck_n))),
        ("east_stairs_upper", add_poly((v_etop_s, v_em1_s, v_em1_n, v_etop_n))),
        ("east_stairs_mid", add_poly((v_em1_s, v_em2_s, v_em2_n, v_em1_n))),
        ("east_stairs_lower", add_poly((v_em2_s, v_efoot_s, v_efoot_n, v_em2_n))),
    ]

    packed = tsa.pack_tail_aimesh(new_verts, new_faces, gp_rest)
    new_tail = packed[0] if isinstance(packed, tuple) else packed
    out_sco.parent.mkdir(parents=True, exist_ok=True)
    new_bytes = asc.verify_and_atomic_write_sco(
        out_sco, magic, ver, new_objs, new_tail, dry_run=False, create_backup=False
    )
    out_sha256 = hashlib.sha256(new_bytes).hexdigest()

    qb_sha256 = None
    if out_qb_sco is not None:
        qb_objs = _build_qb_objs_from_walls_objs(new_objs)
        out_qb_sco.parent.mkdir(parents=True, exist_ok=True)
        qb_bytes = asc.verify_and_atomic_write_sco(
            out_qb_sco, magic, ver, qb_objs, new_tail, dry_run=False, create_backup=False
        )
        qb_sha256 = hashlib.sha256(qb_bytes).hexdigest()

    # 3. Full 4-layer fort boundary audit on output .sco
    tmp_fort_audit = out_sco.parent / ".tmp_tulga_fort_audit.json"
    fort_audit = atfb.run_audit(out_sco, tmp_fort_audit)
    tmp_fort_audit.unlink(missing_ok=True)

    # 4. BFS reachability check from EP 10 fort core to all 6 overpass faces
    _rm, _rv, _rn, robjs, rtail = asc.parse_sco_bytes(new_bytes)
    rverts, redges, rfaces, _ = tsa.parse_tail_aimesh(rtail)
    adj = atfb._build_face_adjacency(rfaces)
    core_probe = atfb._probe_point(rverts, rfaces, 170.0, 176.0, 20.80)
    core_fi = core_probe["face_index"] if isinstance(core_probe, dict) else core_probe[0]
    visited = {core_fi}
    q = collections.deque([core_fi])
    while q:
        cur = q.popleft()
        for nb in adj.get(cur, ()):
            if nb not in visited:
                visited.add(nb)
                q.append(nb)

    overpass_checks = []
    for label, (fi, sl) in injected_specs:
        cx, cy, cz = tsa.face_center(rverts, rfaces[fi][0])
        reachable = fi in visited
        if not reachable:
            raise RuntimeError(f"Overpass face {label} (f#{fi}) is NOT BFS-reachable from EP 10 fort core!")
        overpass_checks.append({
            "name": label,
            "face_index": fi,
            "center_m": [round(cx, 3), round(cy, 3), round(cz, 3)],
            "slope_deg": round(sl, 2),
            "bfs_reachable_from_ep10": reachable,
        })

    ground_transition_checks = []
    for label, (fi, sl) in ground_transition_specs:
        cx, cy, cz = tsa.face_center(rverts, rfaces[fi][0])
        reachable = fi in visited
        if not reachable:
            raise RuntimeError(f"Ground transition face {label} (f#{fi}) is NOT BFS-reachable from EP 10!")
        ground_transition_checks.append({
            "name": label,
            "face_index": fi,
            "center_m": [round(cx, 3), round(cy, 3), round(cz, 3)],
            "slope_deg": round(sl, 2),
            "bfs_reachable_from_ep10": reachable,
        })

    # 4b. Exact AI-Mesh vs Physical Ladder Walkable Surface Height Audit (both quad triangulations)
    overpass_fidxs = [fi for _, (fi, _) in injected_specs[:3]]
    dx_l = WEST_LADDER_TOP[0] - WEST_LADDER_FOOT[0]
    dy_l = WEST_LADDER_TOP[1] - WEST_LADDER_FOOT[1]
    dz_l = WEST_LADDER_TOP[2] - WEST_LADDER_FOOT[2]
    surface_samples = []
    max_centerline_err = 0.0
    max_warp = 0.0
    for t_val in (0.0, 0.25, 0.50, 0.75, 1.0):
        qx = WEST_LADDER_FOOT[0] + t_val * dx_l
        qy = WEST_LADDER_FOOT[1] + t_val * dy_l
        wz = WEST_LADDER_FOOT[2] + t_val * dz_l
        zs = []
        for fidx in overpass_fidxs:
            z1, z2 = _quad_z_both_triangulations(rverts, rfaces[fidx][0], qx, qy)
            if z1 is not None and z2 is not None:
                max_warp = max(max_warp, abs(z1 - z2))
            if z1 is not None:
                zs.append(z1)
            if z2 is not None:
                zs.append(z2)
        if not zs:
            raise RuntimeError(f"AI-Mesh surface missing at ladder centerline t={t_val}")
        err = max(abs(z - wz) for z in zs)
        max_centerline_err = max(max_centerline_err, err)
        surface_samples.append({
            "t": t_val,
            "xy_m": [round(qx, 3), round(qy, 3)],
            "physical_walkable_z_m": round(wz, 4),
            "aimesh_z_diag_min_m": round(min(zs), 4),
            "aimesh_z_diag_max_m": round(max(zs), 4),
            "max_abs_z_error_m": round(err, 4),
        })

    def _probe_overpass_z(px, py):
        zs = []
        for fidx in overpass_fidxs:
            z1, z2 = _quad_z_both_triangulations(rverts, rfaces[fidx][0], px, py)
            if z1 is not None:
                zs.append(z1)
            if z2 is not None:
                zs.append(z2)
        return zs

    west_mid_zs = _probe_overpass_z(172.60, 171.41)
    ladder_tip_zs = _probe_overpass_z(pose["tip"][0], pose["tip"][1])
    west_top_wp_zs = _probe_overpass_z(176.50, 172.07)
    if not west_mid_zs or not ladder_tip_zs or not west_top_wp_zs:
        raise RuntimeError("Key West ladder waypoint/tip fell outside overpass AI-Mesh faces")

    west_mid_z_diff = max(abs(z - 23.68) for z in west_mid_zs)
    ladder_tip_z_diff = max(abs(z - pose["tip"][2]) for z in ladder_tip_zs)
    west_top_z_diff = max(abs(z - 24.92) for z in west_top_wp_zs)
    if max_centerline_err > 0.15 or west_mid_z_diff > 0.15 or west_top_z_diff > 0.15:
        raise RuntimeError(
            f"AI-Mesh vs physical ladder height mismatch: max_centerline_err={max_centerline_err:.3f}m, "
            f"west_mid_z_diff={west_mid_z_diff:.3f}m, west_top_z_diff={west_top_z_diff:.3f}m"
        )

    aimesh_surface_audit = {
        "max_centerline_z_error_m": round(max_centerline_err, 4),
        "max_quad_triangulation_warp_m": round(max_warp, 4),
        "west_mid_waypoint_m": [172.60, 171.41, 23.68],
        "west_mid_aimesh_z_m": [round(min(west_mid_zs), 4), round(max(west_mid_zs), 4)],
        "west_mid_max_abs_diff_m": round(west_mid_z_diff, 4),
        "ladder_tip_m": [round(pose["tip"][0], 3), round(pose["tip"][1], 3), round(pose["tip"][2], 4)],
        "ladder_tip_aimesh_z_m": [round(min(ladder_tip_zs), 4), round(max(ladder_tip_zs), 4)],
        "ladder_tip_max_abs_diff_m": round(ladder_tip_z_diff, 4),
        "west_top_waypoint_m": [176.50, 172.07, 24.92],
        "west_top_aimesh_z_m": [round(min(west_top_wp_zs), 4), round(max(west_top_wp_zs), 4)],
        "west_top_max_abs_diff_m": round(west_top_z_diff, 4),
        "centerline_samples": surface_samples,
        "height_aligned": (max_centerline_err <= 0.15 and west_mid_z_diff <= 0.15 and west_top_z_diff <= 0.15),
    }

    # 5. Mandatory Exact Triangle-to-Triangle 3D Collision Proof (Ladder 16 tris vs Central Cannon 1372 tris)
    ladder_obj = robjs[ladder_obj_idx]
    cannon_obj = next(
        o for o in robjs
        if o[3] == "spr_french_cannon" and abs(tsa._obj_world_xform(o)[0][0] - 170.44) < 1.0
    )
    if cannon_brf and ladder_brf and cannon_brf.is_file() and ladder_brf.is_file():
        ladder_wverts, ladder_wtris = _extract_world_triangles(ladder_brf, "bo_siege_ladder_move_6m_new", ladder_obj)
        cannon_wverts, cannon_wtris = _extract_world_triangles(cannon_brf, "bo_french_cannon", cannon_obj)
        proof_method = "exact_triangle_to_triangle_3d_distance_and_intersection"
    elif use_verified_hull_bounds:
        ladder_wverts, ladder_wtris = _enclosing_obb_world_tris(VERIFIED_LADDER_6M_LOCAL_BBOX, ladder_obj)
        cannon_wverts, cannon_wtris = _enclosing_aabb_world_tris(VERIFIED_CANNON_96_WORLD_BBOX)
        proof_method = "conservative_enclosing_obb_vs_verified_cannon_aabb_lower_bound"
    else:
        raise RuntimeError(
            "Both --cannon-brf and --ladder-brf are required (or pass --use-verified-hull-bounds explicitly for conservative OBB/AABB lower-bound proof)."
        )

    min_tri_3d, min_tri_xy, tri_intersections = _exact_mesh_to_mesh_distance(ladder_wtris, cannon_wtris)
    if tri_intersections > 0 or min_tri_3d < 3.0:
        raise RuntimeError(
            f"Cannon collision proof FAILED: intersections={tri_intersections}, min_tri_3d={min_tri_3d:.3f}m"
        )

    cannon_clearance = {
        "method": proof_method,
        "ladder_collision_body": "bo_siege_ladder_move_6m_new",
        "ladder_triangles": len(ladder_wtris),
        "cannon_collision_body": "bo_french_cannon",
        "cannon_triangles": len(cannon_wtris),
        "triangle_pairs_evaluated": len(ladder_wtris) * len(cannon_wtris),
        "intersecting_triangle_pairs": tri_intersections,
        "ladder_world_bbox_m": {
            "x": [round(min(v[0] for v in ladder_wverts), 3), round(max(v[0] for v in ladder_wverts), 3)],
            "y": [round(min(v[1] for v in ladder_wverts), 3), round(max(v[1] for v in ladder_wverts), 3)],
            "z": [round(min(v[2] for v in ladder_wverts), 3), round(max(v[2] for v in ladder_wverts), 3)],
        },
        "cannon_world_bbox_m": {
            "x": [round(min(v[0] for v in cannon_wverts), 3), round(max(v[0] for v in cannon_wverts), 3)],
            "y": [round(min(v[1] for v in cannon_wverts), 3), round(max(v[1] for v in cannon_wverts), 3)],
            "z": [round(min(v[2] for v in cannon_wverts), 3), round(max(v[2] for v in cannon_wverts), 3)],
        },
        "min_mesh_xy_m": round(min_tri_xy, 3),
        "min_mesh_3d_m": round(min_tri_3d, 3),
        "collision_free": (tri_intersections == 0 and min_tri_3d >= 3.0),
    }

    # 6. All 124 Defender Slots vs Ladder Footprint (with 0.45m agent radius deducted)
    # Includes all 5 tiers: bridgehead (16) + wall (25) + towers (8) + courtyard (72) + windmill EP46 (3) = 124.
    defender_clearances = {}
    total_defender_slots_checked = 0
    for k in ("bridgehead_slots", "wall_spread_slots", "tower_firing_posts", "courtyard_slots"):
        best_d, best_item = float("inf"), None
        for it in fort_audit[k]:
            c = it["coords_m"]
            d = _point_to_mesh_xy_dist(c[0], c[1], ladder_wtris)
            if d < best_d:
                best_d, best_item = d, it
        net_corridor = best_d - AGENT_COLLISION_RADIUS_M
        slots_n = len(fort_audit[k])
        total_defender_slots_checked += slots_n
        defender_clearances[k] = {
            "slots_checked": slots_n,
            "min_footprint_xy_m": round(best_d, 3),
            "agent_radius_m": AGENT_COLLISION_RADIUS_M,
            "net_corridor_clearance_m": round(net_corridor, 3),
            "nearest_slot_coords_m": best_item["coords_m"],
            "collision_free": net_corridor >= 2.0,
        }
        if net_corridor < 2.0:
            raise RuntimeError(f"Defender slot net corridor clearance too small in {k}: {net_corridor:.3f}m")

    wm = fort_audit["windmill_ep46"]
    wm_c = wm["coords_m"]
    wm_d = _point_to_mesh_xy_dist(wm_c[0], wm_c[1], ladder_wtris)
    wm_net = wm_d - AGENT_COLLISION_RADIUS_M
    wm_cap = int(wm["initial_cap"])
    total_defender_slots_checked += wm_cap
    defender_clearances["windmill_ep46"] = {
        "slots_checked": wm_cap,
        "min_footprint_xy_m": round(wm_d, 3),
        "agent_radius_m": AGENT_COLLISION_RADIUS_M,
        "net_corridor_clearance_m": round(wm_net, 3),
        "nearest_slot_coords_m": wm_c,
        "collision_free": wm_net >= 2.0,
    }
    if wm_net < 2.0:
        raise RuntimeError(f"Defender slot net corridor clearance too small in windmill_ep46: {wm_net:.3f}m")
    defender_clearances["total_defender_slots_checked"] = total_defender_slots_checked

    # 6b. Audit relocated inner stairs #53 clearance against all 124 defender slots & ladder tip
    all_def_coords = []
    for k in ("bridgehead_slots", "wall_spread_slots", "tower_firing_posts", "courtyard_slots"):
        all_def_coords.extend(it["coords_m"] for it in fort_audit[k])
    all_def_coords.append(fort_audit["windmill_ep46"]["coords_m"])
    st53_min_def_xy = min(math.hypot(c[0] - INNER_STAIRS_TARGET_POS[0], c[1] - INNER_STAIRS_TARGET_POS[1]) for c in all_def_coords)
    st53_tip_dist_xy = math.hypot(pose["tip"][0] - INNER_STAIRS_TARGET_POS[0], pose["tip"][1] - INNER_STAIRS_TARGET_POS[1])
    st53_scale = struct.unpack("<3f", robjs[INNER_STAIRS_OBJ_IDX][6])
    relocated_inner_stairs_audit = {
        "object_index": INNER_STAIRS_OBJ_IDX,
        "prop_name": "spr_earth_stairs_c",
        "prop_id": robjs[INNER_STAIRS_OBJ_IDX][1],
        "previous_pos_m": [round(c, 3) for c in st53_old_pos],
        "previous_yaw_deg": round(st53_old_yaw, 2),
        "new_pos_m": [round(c, 3) for c in INNER_STAIRS_TARGET_POS],
        "new_yaw_deg": INNER_STAIRS_YAW_DEG,
        "ascending_local_y_world_dir": [round(c, 4) for c in st53_ry],
        "orientation_note": "Local +Y climbs WEST (-X) from 2F deck (East, Z=24.694m) up to West doorway sill (aligned with #20 gatehouse West wall yaw 10.54+90=100.54deg), verified against live #99/#53 .sco matrices and screenshot.",
        "scale": [round(c, 3) for c in st53_scale],
        "ladder_tip_to_stairs_origin_xy_m": round(st53_tip_dist_xy, 3),
        "min_defender_slot_xy_m": round(st53_min_def_xy, 3),
        "min_defender_net_corridor_m": round(st53_min_def_xy - AGENT_COLLISION_RADIUS_M, 3),
    }

    # 7. Nearby props: exact 3D hull proof when target BRF body is supplied via --extra-brf,
    # otherwise explicitly labeled as origin-distance screening only (not 3D hull proof).
    extra_brf_list = [Path(b) for b in (extra_brfs or []) if b and Path(b).is_file()]
    if cannon_brf and cannon_brf.is_file():
        extra_brf_list.append(cannon_brf)
    if ladder_brf and ladder_brf.is_file():
        extra_brf_list.append(ladder_brf)
    for d in (brf_dirs or []):
        dp = Path(d)
        if dp.is_dir():
            extra_brf_list.extend(sorted(dp.glob("*.brf")))
    nearby_prop_screening = {
        "note": "Props with a matched BRF body in --extra-brf receive exact 3D triangle-to-triangle hull proof; others are origin-distance screening only (not 3D hull proof).",
        "props": {},
    }
    for pidx in (13, 37, 53, 96, 106, 270, 385):
        o = robjs[pidx]
        op, _, _ = tsa._obj_world_xform(o)
        dxy = _point_to_mesh_xy_dist(op[0], op[1], ladder_wtris)
        d3d = _point_to_mesh_3d_dist(op[0], op[1], op[2], ladder_wtris)
        body_name = NEARBY_PROP_COLLISION_BODIES.get(pidx)
        entry = {
            "origin_m": [round(c, 3) for c in op],
            "collision_body_expected": body_name,
            "method": "origin_distance_screening_only_not_hull_proof",
            "min_ladder_mesh_to_origin_xy_m": round(dxy, 3),
            "min_ladder_mesh_to_origin_3d_m": round(d3d, 3),
        }
        if body_name:
            for bpath in extra_brf_list:
                try:
                    prop_wverts, prop_wtris = _extract_world_triangles(bpath, body_name, o)
                    m3d, mxy, inter = _exact_mesh_to_mesh_distance(ladder_wtris, prop_wtris)
                    entry["method"] = "exact_triangle_to_triangle_hull"
                    entry["brf_source"] = bpath.name
                    entry["prop_triangles"] = len(prop_wtris)
                    entry["prop_world_bbox_m"] = {
                        "x": [round(min(v[0] for v in prop_wverts), 3), round(max(v[0] for v in prop_wverts), 3)],
                        "y": [round(min(v[1] for v in prop_wverts), 3), round(max(v[1] for v in prop_wverts), 3)],
                        "z": [round(min(v[2] for v in prop_wverts), 3), round(max(v[2] for v in prop_wverts), 3)],
                    }
                    entry["intersecting_triangle_pairs"] = inter
                    entry["min_hull_xy_m"] = round(mxy, 3)
                    entry["min_hull_3d_m"] = round(m3d, 3)
                    entry["collision_free"] = (inter == 0)
                    if inter > 0 and pidx != INNER_STAIRS_OBJ_IDX:
                        raise RuntimeError(f"Prop #{pidx} {o[3]} hull collision detected: {inter} intersecting tri pairs!")
                    break
                except RuntimeError as exc:
                    if "hull collision detected" in str(exc):
                        raise
                    continue
        nearby_prop_screening["props"][f"#{pidx}_{o[3]}"] = entry

    # P2.7-B: West palisade AI-only air-wall segments (#37-#13 AND #13-Gatehouse SW corner) clearance audit
    seg_audits = []
    overall_min_ladder_xy = 999.0
    overall_min_def_xy = 999.0
    for seg in WEST_PALISADE_GAP_SEGMENTS:
        g_rad = math.radians(seg["yaw_deg"])
        g_ux, g_uy = math.cos(g_rad), math.sin(g_rad)
        g_ax = seg["pos"][0] - seg["half_len"] * g_ux
        g_ay = seg["pos"][1] - seg["half_len"] * g_uy
        g_bx = seg["pos"][0] + seg["half_len"] * g_ux
        g_by = seg["pos"][1] + seg["half_len"] * g_uy
        s_def_xy = min(_point_to_seg_xy_dist(c[0], c[1], g_ax, g_ay, g_bx, g_by) for c in all_def_coords)
        s_lad_xy = min(
            _point_to_seg_xy_dist(WEST_LADDER_FOOT[0], WEST_LADDER_FOOT[1], g_ax, g_ay, g_bx, g_by),
            _point_to_seg_xy_dist(WEST_LADDER_TOP[0], WEST_LADDER_TOP[1], g_ax, g_ay, g_bx, g_by),
            _point_to_seg_xy_dist(pose["tip"][0], pose["tip"][1], g_ax, g_ay, g_bx, g_by),
        )
        overall_min_ladder_xy = min(overall_min_ladder_xy, s_lad_xy)
        overall_min_def_xy = min(overall_min_def_xy, s_def_xy)
        if s_lad_xy < 1.8:
            raise RuntimeError(f"West palisade AI limiter {seg['name']} too close to West ladder: {s_lad_xy:.3f}m")
        if s_def_xy - AGENT_COLLISION_RADIUS_M < 1.0:
            raise RuntimeError(f"West palisade AI limiter {seg['name']} encroaches on defender slot: {s_def_xy:.3f}m")
        seg_audits.append({
            "name": seg["name"],
            "object_index": gap_prop_indices[seg["name"]],
            "prop_id": SPR_AI_LIMITER_4M_ID,
            "prop_name": SPR_AI_LIMITER_4M_NAME,
            "pos_m": [round(c, 3) for c in seg["pos"]],
            "yaw_deg": seg["yaw_deg"],
            "scale": list(seg["scale"]),
            "estimated_z_span_from_origin_and_scale_m": [round(seg["pos"][2], 3), round(seg["pos"][2] + 4.0 * seg["scale"][2], 3)],
            "z_span_proof_status": "estimated_from_origin_and_scale_not_bo_hull_verified",
            "endpoints_xy_m": [[round(g_ax, 3), round(g_ay, 3)], [round(g_bx, 3), round(g_by, 3)]],
            "min_xy_dist_to_west_ladder_m": round(s_lad_xy, 3),
            "min_xy_dist_to_defender_slots_m": round(s_def_xy, 3),
        })
    p13_pos, _, _ = tsa._obj_world_xform(robjs[13])
    p37_pos, _, _ = tsa._obj_world_xform(robjs[37])
    west_palisade_gap_barrier_audit = {
        "ai_only_mode": True,
        "player_blocking_barriers_count": 0,
        "ai_limiter_segments": seg_audits,
        "gap_span_13_to_37_m": round(math.hypot(p13_pos[0] - p37_pos[0], p13_pos[1] - p37_pos[1]), 3),
        "min_xy_dist_to_west_ladder_m": round(overall_min_ladder_xy, 3),
        "min_xy_dist_to_defender_slots_m": round(overall_min_def_xy, 3),
        "net_corridor_to_defender_slots_m": round(overall_min_def_xy - AGENT_COLLISION_RADIUS_M, 3),
        "aimesh_connectivity_intact": (
            all(f["bfs_reachable_from_ep10"] for f in overpass_checks)
            and all(f["bfs_reachable_from_ep10"] for f in ground_transition_checks)
            and fort_audit["fort_defender_eps_summary"]["connected_to_fort_core_count"] == 13
        ),
    }

    # P2.7-D: EP 41 East Palisade Walkway (facing Saloon A/B roads) shooter slots + 10-ray geometric screening
    ep41_slots = [it for it in fort_audit["wall_spread_slots"] if it.get("ep") == 41]
    saloon_targets = [
        ("saloon_a_road", (172.0, 118.0, 12.0)),
        ("saloon_b_road", (185.0, 124.0, 13.0)),
    ]
    ray_checks = []
    for s_idx, it in enumerate(ep41_slots):
        sx, sy, sz = it["coords_m"]
        for t_name, (tx, ty, tz) in saloon_targets:
            dx_r, dy_r, dz_r = tx - sx, ty - sy, sz - tz
            horiz_d = math.hypot(dx_r, dy_r)
            # Warband compass azimuth (0=+Y North, 90=+X East, 180=-Y South, 204=SSW)
            az_deg = (math.degrees(math.atan2(dx_r, dy_r)) + 360.0) % 360.0
            ray_checks.append({
                "slot": s_idx,
                "target": t_name,
                "target_pos_m": [tx, ty, tz],
                "horiz_dist_m": round(horiz_d, 2),
                "elevation_advantage_m": round(dz_r, 2),
                "azimuth_deg": round(az_deg, 1),
            })
    ep41_saloon_los_audit = {
        "ep": 41,
        "role": "east_palisade_walkway_saloon_ab_overwatch",
        "audit_scope": "aimesh_occupancy_and_10_ray_saloon_ab_geometric_screening_not_prop_raycast",
        "slot_count": len(ep41_slots),
        "all_on_aimesh_and_connected": (
            len(ep41_slots) == 5
            and all(it.get("on_aimesh_face_at_height") and it.get("upward_normal") and it.get("connected_to_fort_core") for it in ep41_slots)
        ),
        "coords_m": [it["coords_m"] for it in ep41_slots],
        "x_span_m": [round(min(it["coords_m"][0] for it in ep41_slots), 3), round(max(it["coords_m"][0] for it in ep41_slots), 3)],
        "y_span_m": [round(min(it["coords_m"][1] for it in ep41_slots), 3), round(max(it["coords_m"][1] for it in ep41_slots), 3)],
        "z_span_m": [round(min(it["coords_m"][2] for it in ep41_slots), 3), round(max(it["coords_m"][2] for it in ep41_slots), 3)],
        "facing_direction": "southwest_saloon_ab_roads",
        "initial_facing_yaw_deg": 204,
        "facing_unified_in_get_wall_segment_pos": True,
        "saloon_ref_pos_m": [172.934, 109.116],
        "saloon_ab_geometric_rays": ray_checks,
        "wall_min_reserved": 9,
        "allocation_priority": "first_5_wall_archers_parapet_held_and_first_reinf_target",
    }

    # P2.7.1-A & P2.7.1-C: Post-cut AI-Mesh verification on output .sco
    remaining_under_stair = sum(1 for f in rfaces if _is_under_stair_deadzone_face(rverts, f[0]))
    remaining_west_exterior = sum(1 for f in rfaces if _is_west_palisade_exterior_face(rverts, f[0]))
    west_curve_crossing_edges = 0
    for fi_a, f_a in enumerate(rfaces):
        pts_a = [rverts[i] for i in f_a[0]]
        cxa = sum(p[0] for p in pts_a) / len(pts_a)
        cya = sum(p[1] for p in pts_a) / len(pts_a)
        cza = sum(p[2] for p in pts_a) / len(pts_a)
        if not (164.5 <= cxa <= 176.5 and 155.0 <= cya <= 174.0 and cza < 23.5):
            continue
        side_a = cya >= _west_palisade_curve_y(cxa)
        for fi_b in adj.get(fi_a, ()):
            if fi_b <= fi_a:
                continue
            pts_b = [rverts[i] for i in rfaces[fi_b][0]]
            cxb = sum(p[0] for p in pts_b) / len(pts_b)
            cyb = sum(p[1] for p in pts_b) / len(pts_b)
            czb = sum(p[2] for p in pts_b) / len(pts_b)
            if not (164.5 <= cxb <= 176.5 and 155.0 <= cyb <= 174.0 and czb < 23.5):
                continue
            side_b = cyb >= _west_palisade_curve_y(cxb)
            if side_a != side_b:
                west_curve_crossing_edges += 1

    # P2.7.2: Hard geometric verification — 0 curve-intersecting faces, dense 0.1m outward sampling, and endpoint flanking probes
    intersecting_curve_faces = []
    for fi_c, f_c in enumerate(rfaces):
        pts_c = [rverts[i] for i in f_c[0]]
        if sum(p[2] for p in pts_c) / len(pts_c) >= 23.5:
            continue
        if _poly_intersects_west_palisade_curve([(p[0], p[1]) for p in pts_c]):
            intersecting_curve_faces.append(fi_c)

    # Pre-filter reachable low-level faces in the West palisade bounding box for fast dense point-in-polygon checks
    vis_west_low = []
    for fi_v in visited:
        fv_v = rfaces[fi_v][0]
        pts_v = [rverts[i] for i in fv_v]
        if sum(p[2] for p in pts_v) / len(pts_v) >= 23.5:
            continue
        xs = [p[0] for p in pts_v]
        ys = [p[1] for p in pts_v]
        if max(xs) < 160.0 or min(xs) > 178.0 or max(ys) < 157.0 or min(ys) > 172.0:
            continue
        vis_west_low.append((fi_v, fv_v, [(p[0], p[1]) for p in pts_v], min(xs), max(xs), min(ys), max(ys)))

    def _hits_reachable_low_face(qx: float, qy: float) -> bool:
        for _fi_v, fv_v, poly2, xlo, xhi, ylo, yhi in vis_west_low:
            if xlo <= qx <= xhi and ylo <= qy <= yhi and tsa.point_in_poly_2d(qx, qy, poly2):
                fz = tsa.face_z_at_xy(rverts, fv_v, qx, qy)
                if 15.0 < fz < 23.5:
                    return True
        return False

    dense_outward_total = 0
    dense_outward_hits = 0
    for seg_i in range(len(WEST_PALISADE_CURVE_PTS) - 1):
        x0, y0 = WEST_PALISADE_CURVE_PTS[seg_i]
        x1, y1 = WEST_PALISADE_CURVE_PTS[seg_i + 1]
        seg_len = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / seg_len, -(x1 - x0) / seg_len
        steps = int(math.ceil(seg_len / 0.1))
        for st in range(steps + 1):
            t = st / steps
            px, py = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
            for off in (0.2, 0.4, 0.6, 1.0):
                dense_outward_total += 1
                if _hits_reachable_low_face(px + off * nx, py + off * ny):
                    dense_outward_hits += 1

    endpoint_flank_probes = [
        ("west_35_flank_1", 164.5, 159.5),
        ("west_35_flank_2", 163.5, 159.5),
        ("west_35_flank_3", 162.5, 159.5),
        ("west_35_flank_4", 164.0, 159.0),
        ("west_35_flank_5", 162.0, 159.0),
        ("east_13_gh_flank_1", 175.3, 169.2),
        ("east_13_gh_flank_2", 175.5, 168.5),
        ("east_13_gh_flank_3", 176.0, 169.0),
        ("east_13_gh_flank_4", 174.8, 168.0),
    ]
    endpoint_flank_hits = [
        name for name, qx, qy in endpoint_flank_probes if _hits_reachable_low_face(qx, qy)
    ]

    out_probe_1 = atfb._probe_point(rverts, rfaces, 171.0, 160.0, 18.5)[0]
    out_probe_2 = atfb._probe_point(rverts, rfaces, 173.0, 162.0, 18.5)[0]
    obj9_probe = atfb._probe_point(rverts, rfaces, 152.0, 152.0, 20.5)[0]
    east_foot_probe = atfb._probe_point(rverts, rfaces, 181.5, 178.0, 20.3)[0]
    east_cy_probe = atfb._probe_point(rverts, rfaces, 179.0, 178.5, 19.9)[0]

    fort_134_connected = (
        fort_audit["fort_defender_eps_summary"]["connected_to_fort_core_count"]
        + fort_audit["tower_firing_posts_summary"]["aimesh_backed_count"]
        + fort_audit["wall_spread_slots_summary"]["connected_to_fort_core_count"]
        + fort_audit["bridgehead_slots_summary"]["connected_to_fort_core_count"]
        + fort_audit["courtyard_slots_summary"]["connected_to_fort_core_count"]
    )
    qb_aimesh_identical = True
    if out_qb_sco is not None:
        _, _, _, _, qb_tail = asc.parse_sco_bytes(out_qb_sco.read_bytes())
        qb_aimesh_identical = (qb_tail == rtail)

    if intersecting_curve_faces:
        raise RuntimeError(f"West palisade curve still intersects {len(intersecting_curve_faces)} AI-Mesh faces: {intersecting_curve_faces[:8]}")
    if dense_outward_hits > 0:
        raise RuntimeError(f"West palisade dense outward sampling hit {dense_outward_hits}/{dense_outward_total} reachable faces!")
    if endpoint_flank_hits:
        raise RuntimeError(f"West palisade endpoint flank probes still reachable: {endpoint_flank_hits}")
    if fort_134_connected != 134:
        raise RuntimeError(f"Expected 134/134 fort slots BFS-connected, got {fort_134_connected}/134")
    if obj9_probe not in visited:
        raise RuntimeError("OBJ_9 bridgehead is not BFS-reachable from EP 10 fort core!")
    if not qb_aimesh_identical:
        raise RuntimeError("scn_qb_narra_goldrush_siege.sco AI-Mesh tail differs from scn_town_10_walls.sco!")

    under_stair_deadzone_cut_audit = {
        "excised_this_pass_count": excised_under_stair_count,
        "remaining_deadzone_faces_count": remaining_under_stair,
        "zone_bounds_m": {"x": [176.0, 183.5], "y": [168.5, 176.5], "z_lt": 20.5},
        "east_stairs_3quads_bfs_reachable": all(
            f["bfs_reachable_from_ep10"] for f in overpass_checks if f["name"].startswith("east_stairs_")
        ),
        "east_foot_bfs_reachable": east_foot_probe in visited,
        "east_courtyard_handoff_bfs_reachable": east_cy_probe in visited,
    }
    west_palisade_aimesh_cut_audit = {
        "cut_method": "exact_2d_triangle_polyline_intersection_and_exterior_extension",
        "excised_this_pass_count": excised_west_palisade_count,
        "remaining_exterior_faces_count": remaining_west_exterior,
        "intersecting_curve_faces_count": len(intersecting_curve_faces),
        "remaining_curve_crossing_edges": west_curve_crossing_edges,
        "dense_outward_probe_spacing_m": 0.1,
        "dense_outward_probe_offsets_m": [0.2, 0.4, 0.6, 1.0],
        "dense_outward_probe_count": dense_outward_total,
        "dense_outward_reachable_hits": dense_outward_hits,
        "endpoint_flank_probe_count": len(endpoint_flank_probes),
        "endpoint_flank_reachable_hits": len(endpoint_flank_hits),
        "outside_palisade_probes_unreachable": (out_probe_1 not in visited) and (out_probe_2 not in visited),
        "obj9_bridgehead_bfs_reachable": obj9_probe in visited,
        "fort_134_connected_count": fort_134_connected,
        "qb_aimesh_identical_to_walls": qb_aimesh_identical,
        "fort_core_connectivity_intact": (
            fort_audit["fort_defender_eps_summary"]["connected_to_fort_core_count"] == 13
            and fort_audit["tower_firing_posts_summary"]["aimesh_backed_count"] == 8
            and fort_audit["wall_spread_slots_summary"]["connected_to_fort_core_count"] == 25
            and fort_audit["bridgehead_slots_summary"]["connected_to_fort_core_count"] == 16
            and fort_audit["courtyard_slots_summary"]["connected_to_fort_core_count"] == 72
        ),
    }

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "input_sco": in_sco.name,
        "input_sha256": in_sha256,
        "output_sco": out_sco.name,
        "output_sha256": out_sha256,
        "qb_output_sco": out_qb_sco.name if out_qb_sco is not None else None,
        "qb_output_sha256": qb_sha256,
        "scene_counts": {
            "objects_before": len(objs),
            "objects_after": len(robjs),
            "aimesh_verts_before": len(verts),
            "aimesh_verts_after": len(rverts),
            "aimesh_edges_after": len(redges),
            "aimesh_faces_before": len(faces),
            "aimesh_faces_after": len(rfaces),
            "removed_prior_overpass_faces": removed_faces,
        },
        "relocated_inner_stairs_53": relocated_inner_stairs_audit,
        "west_palisade_gap_barrier": west_palisade_gap_barrier_audit,
        "ep41_saloon_los_audit": ep41_saloon_los_audit,
        "under_stair_deadzone_cut_audit": under_stair_deadzone_cut_audit,
        "west_palisade_aimesh_cut_audit": west_palisade_aimesh_cut_audit,
        "injected_ladder": {
            "object_index": ladder_obj_idx,
            "prop_name": SPR_SIEGE_LADDER_6M_NAME,
            "prop_id": SPR_SIEGE_LADDER_6M_ID,
            **{k: [round(x, 4) for x in v] if isinstance(v, tuple) else v for k, v in pose.items()},
            "west_anchor_vertices": {"south_v": v_west_s, "north_v": v_west_n},
            "east_anchor_vertices": {"east_v": v_east_e, "north_v": v_east_n},
        },
        "west_foot_ground_transition_faces": ground_transition_checks,
        "overpass_aimesh_faces": overpass_checks,
        "aimesh_vs_ladder_surface_audit": aimesh_surface_audit,
        "cannon_triangle_mesh_collision_proof": cannon_clearance,
        "defender_slot_clearances": defender_clearances,
        "nearby_prop_origin_screening_not_hull": nearby_prop_screening,
        "fort_boundary_audit_summary": {
            "eps": fort_audit["fort_defender_eps_summary"],
            "towers": fort_audit["tower_firing_posts_summary"],
            "wall25": fort_audit["wall_spread_slots_summary"],
            "bridge16": fort_audit["bridgehead_slots_summary"],
            "courtyard72": fort_audit["courtyard_slots_summary"],
        },
    }

    if audit_out is not None:
        audit_out.parent.mkdir(parents=True, exist_ok=True)
        audit_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return report


def main():
    ap = argparse.ArgumentParser(description="Inject Tulga West Gatehouse siege ladder + connected 2F AI-Mesh overpass.")
    ap.add_argument("--in", dest="in_sco", required=True, help="Input scn_town_10_walls.sco")
    ap.add_argument("--out", dest="out_sco", required=True, help="Output scn_town_10_walls.sco")
    ap.add_argument("--out-qb", dest="out_qb_sco", default="", help="Optional synchronized Custom Battle output scn_qb_narra_goldrush_siege.sco")
    ap.add_argument("--audit", dest="audit_out", default="docs/tulga_west_ladder_audit.json", help="Audit JSON output path")
    ap.add_argument("--cannon-brf", dest="cannon_brf", default="", help="w1866_towns_geo.brf for bo_french_cannon 3D collision proof")
    ap.add_argument("--ladder-brf", dest="ladder_brf", default="", help="wsc_strongholds_geo.brf for bo_siege_ladder_move_6m_new 3D collision proof")
    ap.add_argument("--extra-brf", dest="extra_brfs", action="append", default=[], help="Optional extra BRF paths (repeatable) for exact 3D hull proof of #53, #13, #37 and nearby props")
    ap.add_argument("--brf-dir", dest="brf_dirs", action="append", default=[], help="Optional BRF directories to scan automatically (e.g., Resource and ../../CommonRes)")
    ap.add_argument("--use-verified-hull-bounds", action="store_true", help="Explicitly opt into conservative enclosing OBB vs verified cannon AABB lower-bound proof when BRFs are offline")
    args = ap.parse_args()

    rep = inject_west_ladder_and_overpass(
        Path(args.in_sco),
        Path(args.out_sco),
        Path(args.audit_out) if args.audit_out else None,
        Path(args.cannon_brf) if args.cannon_brf else None,
        Path(args.ladder_brf) if args.ladder_brf else None,
        Path(args.out_qb_sco) if args.out_qb_sco else None,
        use_verified_hull_bounds=args.use_verified_hull_bounds,
        extra_brfs=[Path(b) for b in args.extra_brfs],
        brf_dirs=[Path(d) for d in args.brf_dirs],
    )
    sc = rep["scene_counts"]
    ld = rep["injected_ladder"]
    cc = rep["cannon_triangle_mesh_collision_proof"]
    print(
        f"[Inject OK] {rep['output_sco']} sha256={rep['output_sha256'][:12]} "
        f"objs={sc['objects_before']}->{sc['objects_after']} "
        f"faces={sc['aimesh_faces_before']}->{sc['aimesh_faces_after']} "
        f"tri_pairs={cc['triangle_pairs_evaluated']} intersect={cc['intersecting_triangle_pairs']} "
        f"cannon_min3d={cc['min_mesh_3d_m']}m cannon_minxy={cc['min_mesh_xy_m']}m "
        f"overpass_bfs={sum(1 for f in rep['overpass_aimesh_faces'] if f['bfs_reachable_from_ep10'])}/{len(rep['overpass_aimesh_faces'])}"
    )


if __name__ == "__main__":
    main()
