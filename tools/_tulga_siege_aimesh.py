#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tulga (town_10) & Custom Battle #19 (scn_qb_narra_goldrush_siege) Collision-Aware AI-Mesh Builder (v3)
======================================================================================================
Replaces blind terrain-grid AI Mesh with a physics-consistent navigation mesh driven by ALL real
`bo_*` collision bodies parsed from Warband BRFs (`Resource/*.brf` + `CommonRes/*.brf`):

  1. Parses 98/99 unique `bo_*` collision bodies in `scn_town_10_walls.sco` (41,798 blocking wall /
     capsule / sphere primitives in the assault & downtown zone X=[115..275], Y=[40..165]).
  2. Completely replaces the wall-piercing coarse 6x6m terrain faces inside `spr_saloon_c`'s 1F
     footprint with a local-orthogonal 1F hall mesh stitched ONLY through the 2.4m south front
     doorway (`lX=[-1.0..+1.0], lY=2.6`) and strictly avoiding all 1F furniture (round tables,
     sofa, bar, piano, boxes) and all 4 solid exterior walls.
  3. Edge-stitches the full multi-level Saloon + 10m Cliff Ladder 3D AI mesh in `spr_saloon_c`'s
     live SCO transform frame (100% CCW upward normals `nz > 0`, 0 non-manifold edges).
  4. Disconnects ALL remaining outdoor AI-Mesh face-to-face edges in the assault zone that pierce
     any solid `bo_*` obstacle (fences, fallen trees, buildings, carriages, horse racks, barrels,
     cacti, tents) via clean vertex-splitting (so walkable ground on both sides stays intact while
     Warband's A* can NEVER path straight through a static obstacle!).
  5. Hard-asserts post-pack:
       - `inverted_faces == 0`
       - `non_manifold_edges == 0`
       - `wall_piercing_transitions == 0` (down from 150 in raw donor SCO!)
       - Full collision-free, slope-constrained Dijkstra connectivity from N01 -> South Ford ->
         Main St (185,101) -> Saloon 1F Door -> 1F Hall -> Stair Foot -> 2F Top -> 2F Balcony ->
         A/B Exterior Wings -> Solid Roof -> 10m Ladder -> Cliff Top -> Windmill.
"""

import glob
import hashlib
import heapq
import json
import math
import os
import pathlib
import struct
from collections import defaultdict


_FALLBACK_ORIGIN = (172.9338836669922, 109.11556243896484, 6.865653991699219)
_FALLBACK_SCALE = (0.9000000357627869, 0.9000000357627869, 0.9000000357627869)
_FALLBACK_YAW_DEG = 176.0772705078125

# Shared spatial bounds covering the full assault corridor from N01 (Y=64) through
# High Bridge NW (OBJ_9, Y=150.5) and the Fort Approach (Y=151..164), stopping cleanly
# south of OBJ_10 (f#1184, Y=167) and the inner fort gatehouse (Y=170.4..176.8) so
# OBJ_10 -> OBJ_11 inside the hilltop fort courtyard is never severed by gatehouse props.
COLLISION_INDEX_ZONE = (115.0, 275.0, 40.0, 182.0)
OUTDOOR_CUT_ZONE = (125.0, 268.0, 45.0, 165.0)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _obj_world_xform(o):
    """Extract (origin, col_major_3x3, scale) from parsed SCO object [ot, sid, em, sname, v1, v2, sc]."""
    vals = struct.unpack_from("<12f", o[2], 4)
    m = vals[:9]
    origin = vals[9:12]
    scale = struct.unpack_from("<3f", o[6], 0)
    return origin, m, scale


def extract_saloon_transform(objs):
    if objs is not None:
        for o in objs:
            if o[0] == 0 and o[3] == "spr_saloon_c":
                origin, m, scale = _obj_world_xform(o)
                yaw_deg = math.degrees(math.atan2(m[1], m[0]))
                return origin, m, scale, yaw_deg
    rad = math.radians(_FALLBACK_YAW_DEG)
    c, s = math.cos(rad), math.sin(rad)
    m = (c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0)
    return _FALLBACK_ORIGIN, m, _FALLBACK_SCALE, _FALLBACK_YAW_DEG


def make_to_world(origin, m, scale):
    ox, oy, oz = origin
    sx, sy, sz = scale

    def to_world(lx, ly, lz):
        x, y, z = lx * sx, ly * sy, lz * sz
        return (
            m[0] * x + m[3] * y + m[6] * z + ox,
            m[1] * x + m[4] * y + m[7] * z + oy,
            m[2] * x + m[5] * y + m[8] * z + oz,
        )

    return to_world


def make_to_local(origin, m, scale):
    ox, oy, oz = origin
    sx, sy, sz = scale

    def to_local(wx, wy, wz):
        dx, dy, dz = wx - ox, wy - oy, wz - oz
        return (
            (m[0] * dx + m[1] * dy + m[2] * dz) / sx,
            (m[3] * dx + m[4] * dy + m[5] * dz) / sy,
            (m[6] * dx + m[7] * dy + m[8] * dz) / sz,
        )

    return to_local


def _try_parse_faces(ai: bytes, start_p: int, nv: int, nf: int, mode: str):
    """Parse AI-Mesh faces under a specific Warband face-trailer layout.

    Modes:
      - 'fe_u32': <2I (fu, fe) + fe * 4 bytes (Warband v4 standard; fe=0 -> 8B)
      - 'fe_u64': <2I (fu, fe) + fe * 8 bytes (64-bit face keys variant)
      - 'fu_u32': <2I (fu, fe) + fu * 4 bytes (reversed count/flags variant)
      - 'fu_only': <I (fu) only (4B legacy trailer)
    """
    p = start_p
    end = len(ai)
    faces = []
    for _ in range(nf):
        if p + 4 > end:
            return None
        n = struct.unpack_from("<I", ai, p)[0]
        if n < 3 or n > 16:
            return None
        p += 4
        need = 8 * n
        if p + need > end:
            return None
        vs = list(struct.unpack_from(f"<{n}I", ai, p))
        if any(v >= nv for v in vs):
            return None
        p += 4 * n
        # skip es (n * uint32)
        p += 4 * n
        if mode == "fu_only":
            if p + 4 > end:
                return None
            raw_tr = ai[p : p + 4]
            fu = struct.unpack_from("<I", raw_tr, 0)[0]
            p += 4
            faces.append((vs, fu, ("raw", raw_tr)))
        else:
            if p + 8 > end:
                return None
            fu, fe = struct.unpack_from("<2I", ai, p)
            tr_start = p
            p += 8
            if mode == "fe_u32":
                extra = fe * 4
            elif mode == "fe_u64":
                extra = fe * 8
            elif mode == "fu_u32":
                extra = fu * 4
            else:
                return None
            if extra < 0 or p + extra > end:
                return None
            p += extra
            if extra == 0:
                faces.append((vs, fu, fe))
            else:
                faces.append((vs, fu, ("raw", ai[tr_start:p])))
    if p != end:
        return None
    return faces


def parse_tail_aimesh(tail: bytes):
    ai_sz = struct.unpack_from("<I", tail, 0)[0]
    ai = tail[4 : 4 + ai_sz]
    gp_rest = tail[4 + ai_sz :]

    p = 0
    nv = struct.unpack_from("<I", ai, p)[0]
    p += 4
    verts = [struct.unpack_from("<3f", ai, p + 12 * i) for i in range(nv)]
    p += 12 * nv

    ne = struct.unpack_from("<I", ai, p)[0]
    p += 4
    edges = [struct.unpack_from("<5I", ai, p + 20 * i) for i in range(ne)]
    p += 20 * ne

    nf = struct.unpack_from("<I", ai, p)[0]
    p += 4
    for mode in ("fe_u32", "fe_u64", "fu_u32", "fu_only"):
        faces = _try_parse_faces(ai, p, nv, nf, mode)
        if faces is not None:
            return verts, edges, faces, gp_rest
    raise ValueError(
        f"AI mesh parse mismatch: nv={nv} ne={ne} nf={nf} face_start={p} ai_len={len(ai)} "
        f"first_face_hex={ai[p:p+48].hex()}"
    )


def face_normal_z(verts, vs) -> float:
    nx = ny = nz = 0.0
    n = len(vs)
    for i in range(n):
        p0 = verts[vs[i]]
        p1 = verts[vs[(i + 1) % n]]
        nx += (p0[1] - p1[1]) * (p0[2] + p1[2])
        ny += (p0[2] - p1[2]) * (p0[0] + p1[0])
        nz += (p0[0] - p1[0]) * (p0[1] + p1[1])
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nz / ln) if ln > 1e-8 else 0.0


def face_slope_deg(verts, vs) -> float:
    nz = face_normal_z(verts, vs)
    return math.degrees(math.acos(max(-1.0, min(1.0, nz))))


def ensure_ccw_up(verts, vs):
    if face_normal_z(verts, vs) < 0.0:
        return list(reversed(vs))
    return list(vs)


def face_center(verts, vs):
    n = len(vs)
    return (
        sum(verts[v][0] for v in vs) / n,
        sum(verts[v][1] for v in vs) / n,
        sum(verts[v][2] for v in vs) / n,
    )


def point_in_poly_2d(px, py, poly) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i][0], poly[i][1]
        x2, y2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / ((y2 - y1) or 1e-12) + x1):
            inside = not inside
    return inside


def dist_point_to_poly_2d(px, py, poly) -> float:
    if point_in_poly_2d(px, py, poly):
        return 0.0
    best = 1e18
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i][0], poly[i][1]
        x2, y2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            d = math.hypot(px - x1, py - y1)
        else:
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
            d = math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))
        if d < best:
            best = d
    return best


def face_z_at_xy(verts, vs, px, py) -> float:
    p0, p1, p2 = verts[vs[0]], verts[vs[1]], verts[vs[2]]
    ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    if abs(nz) < 1e-6:
        return sum(verts[v][2] for v in vs) / len(vs)
    return p0[2] - (nx * (px - p0[0]) + ny * (py - p0[1])) / nz


# -----------------------------------------------------------------------------
# Full-Scene Real `bo_*` Physical Collision Indexer
# -----------------------------------------------------------------------------
def _parse_bodies_from_brf(brf_path: str, targets: set):
    data = open(brf_path, "rb").read()
    idx = data.find(b"\x04\x00\x00\x00body")
    if idx < 0:
        return {}
    found = {}
    for tname in targets:
        needle = struct.pack("<I", len(tname)) + tname.encode("latin1")
        bidx = data.find(needle, idx)
        if bidx < 0:
            continue
        pos = bidx + len(needle)

        def rd_str():
            nonlocal pos
            n = struct.unpack_from("<I", data, pos)[0]
            pos += 4
            s = data[pos : pos + n].decode("latin1")
            pos += n
            return s

        parts = []
        try:
            def parse_part():
                nonlocal pos
                pt = rd_str()
                if pt == "composite":
                    cnt = struct.unpack_from("<I", data, pos)[0]
                    pos += 4
                    for _ in range(cnt):
                        parse_part()
                elif pt == "manifold":
                    nv = struct.unpack_from("<I", data, pos)[0]
                    pos += 4
                    vs = [struct.unpack_from("<3f", data, pos + 12 * i) for i in range(nv)]
                    pos += 12 * nv
                    nf = struct.unpack_from("<I", data, pos)[0]
                    pos += 4
                    fs = []
                    for _ in range(nf):
                        _, _, fn = struct.unpack_from("<3i", data, pos)
                        pos += 12
                        fs.append(struct.unpack_from(f"<{fn}I", data, pos))
                        pos += 4 * fn
                    parts.append(("manifold", vs, fs))
                elif pt == "capsule":
                    r, x1, y1, z1, x2, y2, z2, _ = struct.unpack_from("<7fI", data, pos)
                    pos += 32
                    parts.append(("capsule", r, (x1, y1, z1), (x2, y2, z2)))
                elif pt == "sphere":
                    r, x, y, z, _ = struct.unpack_from("<4fI", data, pos)
                    pos += 20
                    parts.append(("sphere", r, (x, y, z)))
                elif pt == "face":
                    fn = struct.unpack_from("<I", data, pos)[0]
                    pos += 4
                    vs = [struct.unpack_from("<3f", data, pos + 12 * i) for i in range(fn)]
                    pos += 12 * fn + 4
                    parts.append(("face", vs))
                else:
                    raise ValueError(pt)

            parse_part()
            found[tname] = parts
        except Exception:
            pass
    return found


class SceneCollisionIndex:
    """Spatial hash over all real `bo_*` blocking collision primitives in the assault & town zone."""

    def __init__(self, mod_dir: str, objs, zone=COLLISION_INDEX_ZONE):
        self.mod_dir = mod_dir
        self.zone = zone
        self.walls = []
        self.grid = defaultdict(list)
        self.stats = {"bodies_needed": 0, "bodies_parsed": 0, "primitives": 0, "missing": []}

        if not mod_dir or not objs:
            return
        sp_txt = os.path.join(mod_dir, "scene_props.txt")
        if not os.path.isfile(sp_txt):
            return

        spr_to_body = {}
        with open(sp_txt, encoding="utf-8", errors="ignore") as f:
            for line in f:
                p = line.strip().split()
                if len(p) >= 5 and p[0].startswith("spr_"):
                    spr_to_body[p[0]] = p[4]

        prop_objs = [o for o in objs if o[0] == 0]
        needed = {spr_to_body.get(o[3], "0") for o in prop_objs} - {"0", ""}
        self.stats["bodies_needed"] = len(needed)

        common_dir = os.path.normpath(os.path.join(mod_dir, "..", "..", "CommonRes"))
        brfs = sorted(glob.glob(os.path.join(mod_dir, "Resource", "*.brf")))
        if os.path.isdir(common_dir):
            brfs += sorted(glob.glob(os.path.join(common_dir, "*.brf")))

        body_db = {}
        rem = set(needed)
        for brf in brfs:
            if not rem:
                break
            for k, v in _parse_bodies_from_brf(brf, rem).items():
                body_db[k] = v
                rem.discard(k)

        self.stats["bodies_parsed"] = len(body_db)
        self.stats["missing"] = sorted(rem)

        x0, x1, y0, y1 = zone
        for o in prop_objs:
            sn = o[3]
            bn = spr_to_body.get(sn, "0")
            if bn not in body_db:
                continue
            origin, m, scale = _obj_world_xform(o)
            if not (x0 <= origin[0] <= x1 and y0 <= origin[1] <= y1):
                continue
            tw = make_to_world(origin, m, scale)
            sx, sy = scale[0], scale[1]
            for p in body_db[bn]:
                if p[0] == "manifold":
                    wvs = [tw(v[0], v[1], v[2]) for v in p[1]]
                    for fvs in p[2]:
                        for k in range(1, len(fvs) - 1):
                            a, b, c = wvs[fvs[0]], wvs[fvs[k]], wvs[fvs[k + 1]]
                            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                            e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
                            nx = e1[1] * e2[2] - e1[2] * e2[1]
                            ny = e1[2] * e2[0] - e1[0] * e2[2]
                            nz = e1[0] * e2[1] - e1[1] * e2[0]
                            L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                            # Only steep/vertical faces (|nz| < 0.65) block horizontal movement
                            if abs(nz / L) < 0.65:
                                self.walls.append((
                                    min(a[0], b[0], c[0]), max(a[0], b[0], c[0]),
                                    min(a[1], b[1], c[1]), max(a[1], b[1], c[1]),
                                    min(a[2], b[2], c[2]), max(a[2], b[2], c[2]),
                                    sn, ("tri", a, b, c),
                                ))
                elif p[0] == "capsule":
                    r = p[1] * max(sx, sy)
                    p1, p2 = tw(*p[2]), tw(*p[3])
                    self.walls.append((
                        min(p1[0], p2[0]) - r, max(p1[0], p2[0]) + r,
                        min(p1[1], p2[1]) - r, max(p1[1], p2[1]) + r,
                        min(p1[2], p2[2]) - r, max(p1[2], p2[2]) + r,
                        sn, ("cap", r, p1, p2),
                    ))
                elif p[0] == "sphere":
                    r = p[1] * max(sx, sy)
                    c0 = tw(*p[2])
                    self.walls.append((
                        c0[0] - r, c0[0] + r, c0[1] - r, c0[1] + r, c0[2] - r, c0[2] + r,
                        sn, ("sph", r, c0),
                    ))
                elif p[0] == "face":
                    wvs = [tw(v[0], v[1], v[2]) for v in p[1]]
                    for k in range(1, len(wvs) - 1):
                        a, b, c = wvs[0], wvs[k], wvs[k + 1]
                        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
                        nx = e1[1] * e2[2] - e1[2] * e2[1]
                        ny = e1[2] * e2[0] - e1[0] * e2[2]
                        nz = e1[0] * e2[1] - e1[1] * e2[0]
                        L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                        if abs(nz / L) < 0.65:
                            self.walls.append((
                                min(a[0], b[0], c[0]), max(a[0], b[0], c[0]),
                                min(a[1], b[1], c[1]), max(a[1], b[1], c[1]),
                                min(a[2], b[2], c[2]), max(a[2], b[2], c[2]),
                                sn, ("tri", a, b, c),
                            ))

        self.stats["primitives"] = len(self.walls)
        for wi, w in enumerate(self.walls):
            for gx in range(int(w[0] // 4), int(w[1] // 4) + 1):
                for gy in range(int(w[2] // 4), int(w[3] // 4) + 1):
                    self.grid[(gx, gy)].append(wi)

    @staticmethod
    def _seg_hits_tri(p0, p1, a, b, c) -> bool:
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        e1x, e1y, e1z = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        e2x, e2y, e2z = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        px, py, pz = dy * e2z - dz * e2y, dz * e2x - dx * e2z, dx * e2y - dy * e2x
        det = e1x * px + e1y * py + e1z * pz
        if abs(det) < 1e-8:
            return False
        inv = 1.0 / det
        tx, ty, tz = p0[0] - a[0], p0[1] - a[1], p0[2] - a[2]
        u = (tx * px + ty * py + tz * pz) * inv
        if u < -1e-4 or u > 1.0 + 1e-4:
            return False
        qx, qy, qz = ty * e1z - tz * e1y, tz * e1x - tx * e1z, tx * e1y - ty * e1x
        v = (dx * qx + dy * qy + dz * qz) * inv
        if v < -1e-4 or u + v > 1.0 + 1e-4:
            return False
        t = (e2x * qx + e2y * qy + e2z * qz) * inv
        return 0.0 <= t <= 1.0

    @staticmethod
    def _seg_hits_sphere(p0, p1, center, r: float) -> bool:
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        l2 = dx * dx + dy * dy + dz * dz
        if l2 < 1e-12:
            qx, qy, qz = p0
        else:
            t = ((center[0] - p0[0]) * dx + (center[1] - p0[1]) * dy + (center[2] - p0[2]) * dz) / l2
            t = max(0.0, min(1.0, t))
            qx, qy, qz = p0[0] + t * dx, p0[1] + t * dy, p0[2] + t * dz
        ex, ey, ez = center[0] - qx, center[1] - qy, center[2] - qz
        return (ex * ex + ey * ey + ez * ez) <= (r * r + 1e-9)

    @staticmethod
    def _seg_seg_dist_sq(p1, q1, p2, q2) -> float:
        """Exact 3D closest squared distance between segments p1-q1 and p2-q2 (Ericson §5.1.9)."""
        d1x, d1y, d1z = q1[0] - p1[0], q1[1] - p1[1], q1[2] - p1[2]
        d2x, d2y, d2z = q2[0] - p2[0], q2[1] - p2[1], q2[2] - p2[2]
        rx, ry, rz = p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2]
        a = d1x * d1x + d1y * d1y + d1z * d1z
        e = d2x * d2x + d2y * d2y + d2z * d2z
        f = d2x * rx + d2y * ry + d2z * rz
        eps = 1e-12
        if a <= eps and e <= eps:
            return rx * rx + ry * ry + rz * rz
        if a <= eps:
            s = 0.0
            t = max(0.0, min(1.0, f / e))
        else:
            c = d1x * rx + d1y * ry + d1z * rz
            if e <= eps:
                t = 0.0
                s = max(0.0, min(1.0, -c / a))
            else:
                b = d1x * d2x + d1y * d2y + d1z * d2z
                denom = a * e - b * b
                if denom > eps:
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
        cx = (p1[0] + d1x * s) - (p2[0] + d2x * t)
        cy = (p1[1] + d1y * s) - (p2[1] + d2y * t)
        cz = (p1[2] + d1z * s) - (p2[2] + d2z * t)
        return cx * cx + cy * cy + cz * cz

    @classmethod
    def _seg_hits_capsule(cls, p0, p1, a, b, r: float) -> bool:
        return cls._seg_seg_dist_sq(p0, p1, a, b) <= (r * r + 1e-9)

    def seg_blocked_by(self, p0, p1, ignore_props=()):
        minx, maxx = min(p0[0], p1[0]), max(p0[0], p1[0])
        miny, maxy = min(p0[1], p1[1]), max(p0[1], p1[1])
        minz, maxz = min(p0[2], p1[2]), max(p0[2], p1[2])
        cands = set()
        for gx in range(int(minx // 4), int(maxx // 4) + 1):
            for gy in range(int(miny // 4), int(maxy // 4) + 1):
                cands.update(self.grid.get((gx, gy), ()))
        for wi in cands:
            w = self.walls[wi]
            if w[6] in ignore_props:
                continue
            if w[1] < minx or w[0] > maxx or w[3] < miny or w[2] > maxy or w[5] < minz or w[4] > maxz:
                continue
            g = w[7]
            if g[0] == "tri":
                if self._seg_hits_tri(p0, p1, g[1], g[2], g[3]):
                    return w[6]
            elif g[0] == "cap":
                if self._seg_hits_capsule(p0, p1, g[2], g[3], g[1]):
                    return w[6]
            elif g[0] == "sph":
                if self._seg_hits_sphere(p0, p1, g[2], g[1]):
                    return w[6]
        return None

    def transition_blocked_by(self, c0, c1, lateral_offsets=(0.0, 0.32, -0.32), heights=(0.55, 1.10, 1.60), ignore_props=()):
        """Test agent-sized corridor sweep from c0 -> c1 across shin/chest/head heights & shoulder width."""
        dx, dy = c1[0] - c0[0], c1[1] - c0[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        for off in lateral_offsets:
            for h in heights:
                p0 = (c0[0] + nx * off, c0[1] + ny * off, c0[2] + h)
                p1 = (c1[0] + nx * off, c1[1] + ny * off, c1[2] + h)
                hit = self.seg_blocked_by(p0, p1, ignore_props=ignore_props)
                if hit:
                    return hit
        return None


def pack_tail_aimesh(verts, faces, gp_rest: bytes):
    used_v = sorted({v for vs, _, _ in faces for v in vs})
    v_remap = {old: new for new, old in enumerate(used_v)}
    new_verts = [verts[old] for old in used_v]

    edge_map = {}
    edge_list = []
    edge_faces = []
    face_records = []

    inverted = 0
    for vs, fu, fe in faces:
        nvs = [v_remap[v] for v in vs]
        if face_normal_z(new_verts, nvs) <= 0.0:
            inverted += 1
        n = len(nvs)
        es = []
        fi_new = len(face_records)
        for k in range(n):
            a, b = nvs[k], nvs[(k + 1) % n]
            key = (a, b) if a < b else (b, a)
            ei = edge_map.get(key)
            if ei is None:
                ei = len(edge_list)
                edge_map[key] = ei
                edge_list.append(key)
                edge_faces.append([fi_new])
            else:
                edge_faces[ei].append(fi_new)
            es.append(ei)
        face_records.append((nvs, es, fu, fe))

    assert inverted == 0, f"Detected {inverted} inverted/degenerate (nz <= 0) AI mesh faces!"
    bad_edges = [(ei, edge_list[ei], fids) for ei, fids in enumerate(edge_faces) if len(fids) > 2]
    assert not bad_edges, f"Non-manifold AI mesh edges detected ({len(bad_edges)}): {bad_edges[:5]}"

    ai = bytearray()
    ai.extend(struct.pack("<I", len(new_verts)))
    for x, y, z in new_verts:
        ai.extend(struct.pack("<3f", x, y, z))
    ai.extend(struct.pack("<I", len(edge_list)))
    for (a, b), fids in zip(edge_list, edge_faces):
        nf_e = len(fids)
        f0 = fids[0] if nf_e >= 1 else 0xFFFFFFFF
        f1 = fids[1] if nf_e >= 2 else 0xFFFFFFFF
        ai.extend(struct.pack("<5I", nf_e, a, b, f0, f1))
    ai.extend(struct.pack("<I", len(face_records)))
    for nvs, es, fu, fe in face_records:
        n = len(nvs)
        ai.extend(struct.pack("<I", n))
        ai.extend(struct.pack(f"<{n}I", *nvs))
        ai.extend(struct.pack(f"<{n}I", *es))
        if isinstance(fe, tuple) and len(fe) == 2 and fe[0] == "raw":
            ai.extend(fe[1])
        else:
            ai.extend(struct.pack("<2I", fu, fe))

    out = bytearray()
    out.extend(struct.pack("<I", len(ai)))
    out.extend(ai)
    out.extend(gp_rest)
    return bytes(out), new_verts, edge_list, face_records, edge_faces


def get_objective_world_coords(to_world):
    """Canonical world coordinates for Tulga Navigation Architecture v4 (widened saloon + exact ladder + high bridge to fort)."""
    return {
        "OBJ_0_south_ford":       (221.00,  69.00,  1.13, True),
        "OBJ_0b_west_shallows":   (191.00,  71.00,  0.18, True),
        "OBJ_1_main_st_east":     (185.00, 101.00,  6.01, True),
        "OBJ_1a_saloon_street":   (172.60, 100.80,  5.95, True),
        "OBJ_1b_saloon_porch":    (*to_world(  0.00,  4.00, -1.07), False),
        "OBJ_2_saloon_1f_hall":   (*to_world(  0.00, -0.80, -1.07), False),
        "OBJ_3_stair_foot":       (*to_world(  4.80, -5.30, -1.07), False),
        "OBJ_4_2f_stair_top":     (*to_world(  8.30,  1.70,  3.46), False),
        "OBJ_5_2f_balcony_hub":   (*to_world(  0.00,  3.60,  3.46), False),
        "OBJ_5A_west_nw_foot":    (*to_world( 10.60,-15.30,  3.46), False),
        "OBJ_5B_east_ne_foot":    (*to_world(-10.60,-15.30,  3.46), False),
        "OBJ_6A_west_roof_top":   (*to_world(  5.10,-14.20,  7.35), False),
        "OBJ_6B_east_roof_top":   (*to_world( -4.80,-13.40,  7.35), False),
        "OBJ_6_roof_ladder_ft":   (171.86, 121.92, 13.62, False),
        "OBJ_6b_ladder_mid":      (172.22, 126.82, 17.95, False),
        "OBJ_7_cliff_top_exit":   (172.50, 132.20, 21.40, False),
        "OBJ_8_bridge_se":        (165.50, 137.50, 21.90, False),
        "OBJ_9_bridge_nw":        (153.50, 150.50, 20.15, False),
        "OBJ_10_fort_breach":     (166.00, 166.00, 21.90, True),
        "OBJ_11_fort_center":     (176.00, 176.00, 19.80, True),
    }


def _disconnect_blocked_outdoor_edges(verts, faces, col_idx: SceneCollisionIndex, protected_face_start: int):
    """
    For every pair of adjacent outdoor faces (both < protected_face_start) inside the assault zone
    whose center-to-center agent-width sweep pierces ANY solid `bo_*` obstacle, split the shared
    edge by duplicating its vertices on one side so Warband A* can NEVER path through the obstacle!
    Preserves strict 2-manifoldness and keeps open ground on both sides walkable.
    """
    if col_idx is None or not col_idx.walls:
        return verts, faces, 0, 0, protected_face_start

    verts = list(verts)
    faces = [(list(vs), fu, fe) for vs, fu, fe in faces]

    # Build edge -> faces map for outdoor faces only
    e_to_f = defaultdict(list)
    centers = [face_center(verts, vs) for vs, _, _ in faces]
    for fi in range(protected_face_start):
        vs = faces[fi][0]
        n = len(vs)
        for k in range(n):
            a, b = vs[k], vs[(k + 1) % n]
            e_to_f[(a, b) if a < b else (b, a)].append(fi)

    # Identify all outdoor shared edges that pierce any real `bo_*` obstacle
    blocked_pairs = set()
    x0, x1, y0, y1 = OUTDOOR_CUT_ZONE
    for ek, fs in e_to_f.items():
        if len(fs) != 2:
            continue
        f0, f1 = fs
        c0, c1 = centers[f0], centers[f1]
        if not (x0 <= c0[0] <= x1 and y0 <= c0[1] <= y1):
            continue
        hit = col_idx.transition_blocked_by(c0, c1)
        if hit:
            blocked_pairs.add((min(f0, f1), max(f0, f1)))

    if not blocked_pairs:
        return verts, faces, 0, 0, protected_face_start

    # Connected components of outdoor faces per vertex using ONLY unblocked edges:
    # For each vertex v touched by any blocked edge, partition its incident outdoor faces
    # into maximal components connected by unblocked edges; give each extra component a
    # fresh duplicate vertex with identical (x, y, z) coordinates!
    # This cleanly cuts every blocked edge with ZERO non-manifold artifacts and ZERO holes!
    v_to_faces = defaultdict(list)
    for fi in range(len(faces)):
        for v in faces[fi][0]:
            v_to_faces[v].append(fi)

    # Build unblocked face adjacency around each vertex
    v_affected = set()
    for f0, f1 in blocked_pairs:
        shared_vs = set(faces[f0][0]) & set(faces[f1][0])
        v_affected.update(shared_vs)

    # Precompute all face-to-face unblocked adjacency
    unblocked_adj = defaultdict(set)
    all_e_to_f = defaultdict(list)
    for fi, (vs, _, _) in enumerate(faces):
        n = len(vs)
        for k in range(n):
            a, b = vs[k], vs[(k + 1) % n]
            all_e_to_f[(a, b) if a < b else (b, a)].append(fi)
    for ek, fs in all_e_to_f.items():
        if len(fs) == 2:
            p = (min(fs[0], fs[1]), max(fs[0], fs[1]))
            if p not in blocked_pairs:
                unblocked_adj[fs[0]].add(fs[1])
                unblocked_adj[fs[1]].add(fs[0])

    # Split each affected vertex into local unblocked fan components
    for v in sorted(v_affected):
        inc = set(v_to_faces[v])
        if len(inc) <= 1:
            continue
        visited = set()
        comps = []
        for f_seed in sorted(inc):
            if f_seed in visited:
                continue
            comp = []
            stack = [f_seed]
            visited.add(f_seed)
            while stack:
                u = stack.pop()
                comp.append(u)
                for nb in unblocked_adj[u]:
                    if nb in inc and nb not in visited:
                        visited.add(nb)
                        stack.append(nb)
            comps.append(comp)
        if len(comps) > 1:
            vx, vy, vz = verts[v]
            # Keep original vertex index on the largest component (or component containing protected faces)
            comps.sort(key=lambda c: (any(fi >= protected_face_start for fi in c), len(c)), reverse=True)
            for comp in comps[1:]:
                new_v = len(verts)
                verts.append((vx, vy, vz))
                for fi in comp:
                    faces[fi][0][:] = [new_v if x == v else x for x in faces[fi][0]]

    # Clean up any remaining isolated interior slit edges (where a small obstacle like a cactus/barrel
    # straddles a single edge whose two endpoints loop around in the unblocked fan): greedily drop
    # whichever incident face has the higher blocked-edge degree (tie-break: steeper slope, smaller area),
    # never touching protected faces >= protected_face_start.
    def _poly_area_2d(vs_idx):
        area2 = 0.0
        n = len(vs_idx)
        for k in range(n):
            x1, y1 = verts[vs_idx[k]][0], verts[vs_idx[k]][1]
            x2, y2 = verts[vs_idx[(k + 1) % n]][0], verts[vs_idx[(k + 1) % n]][1]
            area2 += x1 * y2 - x2 * y1
        return 0.5 * abs(area2)

    removed_slit_faces = 0
    for _pass in range(3):
        cur_e = defaultdict(list)
        for fi, (vs, _, _) in enumerate(faces):
            if vs is None:
                continue
            n = len(vs)
            for k in range(n):
                a, b = vs[k], vs[(k + 1) % n]
                cur_e[(a, b) if a < b else (b, a)].append(fi)
        slit_pairs = []
        blocked_deg = defaultdict(int)
        for ek, fs in cur_e.items():
            if len(fs) != 2:
                continue
            f0, f1 = fs
            if f0 >= protected_face_start or f1 >= protected_face_start:
                continue
            c0, c1 = face_center(verts, faces[f0][0]), face_center(verts, faces[f1][0])
            if not (x0 <= c0[0] <= x1 and y0 <= c0[1] <= y1):
                continue
            if col_idx.transition_blocked_by(c0, c1):
                slit_pairs.append((f0, f1))
                blocked_deg[f0] += 1
                blocked_deg[f1] += 1
        if not slit_pairs:
            break
        to_drop = set()
        for f0, f1 in slit_pairs:
            if f0 in to_drop or f1 in to_drop:
                continue
            k0 = (blocked_deg[f0], round(face_slope_deg(verts, faces[f0][0]), 2), -round(_poly_area_2d(faces[f0][0]), 4))
            k1 = (blocked_deg[f1], round(face_slope_deg(verts, faces[f1][0]), 2), -round(_poly_area_2d(faces[f1][0]), 4))
            to_drop.add(f0 if k0 >= k1 else f1)
        for fi in to_drop:
            faces[fi] = (None, 0, 0)
            removed_slit_faces += 1

    # Re-index kept faces while returning updated protected_face_start
    final_faces = []
    new_protected_start = 0
    for fi, rec in enumerate(faces):
        if fi == protected_face_start:
            new_protected_start = len(final_faces)
        if rec[0] is not None:
            final_faces.append(rec)

    return verts, final_faces, len(blocked_pairs), removed_slit_faces, new_protected_start


def rebuild_tulga_siege_aimesh(
    tail: bytes,
    saloon_objs=None,
    mod_dir=None,
    verbose: bool = True,
    return_audit: bool = False,
):
    verts, _edges, orig_faces, gp_rest = parse_tail_aimesh(tail)
    verts = list(verts)

    origin, m, scale, yaw_deg = extract_saloon_transform(saloon_objs)
    tw = make_to_world(origin, m, scale)
    tl = make_to_local(origin, m, scale)

    col_idx = SceneCollisionIndex(mod_dir, saloon_objs) if (mod_dir and saloon_objs) else None

    def add_v(x, y, z):
        idx = len(verts)
        verts.append((float(x), float(y), float(z)))
        return idx

    def add_lv(lx, ly, lz):
        wx, wy, wz = tw(lx, ly, lz)
        return add_v(wx, wy, wz)

    # Locate flat cliff-top face (df#3990 at 171,132, sl=17.7deg), bridge anchors, and street face south of Saloon 1F door
    cliff_top_fi = None
    door_south_fi = None
    bridge_se_fi = None
    bridge_nw_fi = None
    for fi, (vs, fu, fe) in enumerate(orig_faces):
        cx, cy, cz = face_center(verts, vs)
        if abs(cx - 171.0) < 0.8 and abs(cy - 132.0) < 0.8 and 20.5 < cz < 22.5:
            cliff_top_fi = fi
        # Street face immediately south of Saloon front porch: X=[170..176], Y=[98..104] -> center (173, 101)
        if abs(cx - 173.0) < 0.8 and abs(cy - 101.0) < 0.8 and 5.0 < cz < 6.8:
            door_south_fi = fi
        # Windmill Hilltop SE anchor of High Bridge (df#3918 at 165.5, 137.5, Z=22.02)
        if abs(cx - 165.5) < 0.8 and abs(cy - 137.5) < 0.8 and cz > 20.5:
            bridge_se_fi = fi
        # Fort West Ridge NW anchor of High Bridge (df#3765 at 153.0, 149.0, Z=19.74)
        if abs(cx - 153.0) < 0.8 and abs(cy - 149.0) < 0.8 and cz > 18.5:
            bridge_nw_fi = fi
    assert cliff_top_fi is not None, "Could not locate flat Cliff Top AI face (df#3990 at 171,132)"
    assert door_south_fi is not None, "Could not locate street face south of Saloon front door (173,101)"
    assert bridge_se_fi is not None, "Could not locate High Bridge SE hilltop anchor face (df#3918 at 165.5,137.5)"
    assert bridge_nw_fi is not None, "Could not locate High Bridge NW fort-ridge anchor face (df#3765 at 153.0,149.0)"

    protected_top = set()
    for fi, (vs, fu, fe) in enumerate(orig_faces):
        cx, cy, cz = face_center(verts, vs)
        sl = face_slope_deg(verts, vs)
        if 164.0 <= cx <= 182.0 and 131.0 <= cy <= 142.0 and cz >= 20.0 and sl < 40.0:
            protected_top.add(fi)
    protected_top.update({cliff_top_fi, bridge_se_fi, bridge_nw_fi})

    # 1. Carve dead-zones, steep cliff lip directly below ladder top (df#8433 sl=51.3 / df#8435 sl=44.7),
    #    steep ravine faces underneath spr_bridge01, and ALL coarse terrain faces overlapping Saloon 1F!
    kept_faces = []
    removed_house = 0
    removed_cliff = 0
    removed_bank = 0
    removed_saloon_coarse = 0
    removed_ravine = 0
    for fi, (vs, fu, fe) in enumerate(orig_faces):
        vs_up = ensure_ccw_up(verts, vs)
        if fi in protected_top:
            kept_faces.append((vs_up, fu, fe))
            continue
        cx, cy, cz = face_center(verts, vs_up)
        sl = face_slope_deg(verts, vs_up)
        # Carve coarse 6x6m terrain faces overlapping Saloon 1F shell
        lcx, lcy, _ = tl(cx, cy, cz)
        if -11.0 <= lcx <= 11.0 and -15.0 <= lcy <= 5.5 and cz < 8.5:
            removed_saloon_coarse += 1
            continue
        if 197.0 <= cx <= 209.5 and 116.5 <= cy <= 127.0 and cz < 8.5:
            removed_house += 1
            continue
        # Carve steep cliff faces & steep lip directly below 10m ladder top (exposing flat df#3990 south edge at Y=131!)
        if 169.5 <= cx <= 174.0 and 129.0 <= cy <= 130.9 and sl > 40.0:
            removed_cliff += 1
            continue
        if 160.0 <= cx <= 212.0 and 122.0 <= cy <= 146.0 and 6.5 <= cz <= 19.5 and sl > 42.0:
            removed_cliff += 1
            continue
        if 169.0 <= cx <= 176.0 and 127.5 <= cy <= 130.0 and cz < 19.2:
            removed_cliff += 1
            continue
        # Carve steep ravine faces directly between High Bridge SE (165.5,138.5) and NW (153.5,147.5)
        if 152.0 <= cx <= 166.5 and 137.0 <= cy <= 149.0 and (sl > 38.0 or cz < 19.0):
            removed_ravine += 1
            continue
        if 226.0 <= cx <= 242.0 and 102.0 <= cy <= 134.0 and sl > 42.0:
            removed_bank += 1
            continue
        kept_faces.append((vs_up, fu, fe))

    # Find the exact north boundary edge of `door_south_fi` (X=[170..176], Y=104) to stitch Saloon 1F entrance cleanly!
    ds_vs = ensure_ccw_up(verts, orig_faces[door_south_fi][0])
    # North edge vertices of street face (170, 104) and (176, 104)
    v_st_nw = min(ds_vs, key=lambda v: (verts[v][0] - 170.0) ** 2 + (verts[v][1] - 104.0) ** 2)
    v_st_ne = min(ds_vs, key=lambda v: (verts[v][0] - 176.0) ** 2 + (verts[v][1] - 104.0) ** 2)

    protected_face_start = len(kept_faces)
    new_faces = []

    def add_quad(a, b, c, d):
        new_faces.append((ensure_ccw_up(verts, [a, b, c, d]), 1, 0))

    def build_strip(start_pair, pairs):
        cur_a, cur_b = start_pair
        for nxt_a, nxt_b in pairs:
            add_quad(cur_a, cur_b, nxt_b, nxt_a)
            cur_a, cur_b = nxt_a, nxt_b
        return cur_a, cur_b

    # -------------------------------------------------------------------------
    # 2. Brand-New Widened Collision-Free Saloon 1F Entrance + Interior Hall Mesh
    #    - Physical doorway in bo_saloon_c is lX=[-1.34..+1.34] (2.41m) & porch bay lX=[-1.22..+1.22] (2.20m)
    #    - Porch, doorway, and front hall widened from 0.99m -> 1.89m (lX=[-1.05..+1.05], 2x capacity!)
    #    - Cleanly funnels west past the single interior post (lX=[0.09..0.26], lY=[-4.41..-4.22])
    #      via lX=[+0.60..+2.05] (1.31m wide, zero furniture collision) straight into the 1F indoor stairs!
    # -------------------------------------------------------------------------
    porch_w = add_lv( 1.05,  4.80, -1.07)
    porch_e = add_lv(-1.05,  4.80, -1.07)
    add_quad(v_st_nw, v_st_ne, porch_e, porch_w)

    door_w = add_lv( 1.05,  2.60, -1.07)
    door_e = add_lv(-1.05,  2.60, -1.07)
    hall1_w = add_lv( 1.05,  0.00, -1.07)
    hall1_e = add_lv(-1.05,  0.00, -1.07)
    hall2_w = add_lv( 1.50, -2.60, -1.07)
    hall2_e = add_lv(-0.30, -2.60, -1.07)
    hall3_sw = add_lv( 2.00, -4.85, -1.07)
    hall3_se = add_lv( 0.65, -4.85, -1.07)
    hall3_nw = add_lv( 2.00, -5.75, -1.07)
    hall3_ne = add_lv( 0.65, -5.75, -1.07)

    build_strip(
        (porch_w, porch_e),
        [
            (door_w, door_e),
            (hall1_w, hall1_e),
            (hall2_w, hall2_e),
            (hall3_sw, hall3_se),
            (hall3_nw, hall3_ne),
        ],
    )

    # Turn West (+lX) from (hall3_sw, hall3_nw) along clear corridor lY=[-5.75..-4.85] to Stair Foot (lX=4.8)
    pre_st1_s = add_lv(3.4, -4.85, -1.07)
    pre_st1_n = add_lv(3.4, -5.75, -1.07)
    slot_se = add_lv(4.8, -4.85, -1.07)
    slot_ne = add_lv(4.8, -5.75, -1.07)
    build_strip((hall3_sw, hall3_nw), [(pre_st1_s, pre_st1_n), (slot_se, slot_ne)])

    # 3. Indoor L-shaped Staircase (local orthogonal, bo_saloon_c 0-collision verified)
    st_w1_s = add_lv(6.0, -4.95, -0.48)
    st_w1_n = add_lv(6.0, -5.75, -0.48)
    land_se = add_lv(7.6, -4.95,  0.08)
    land_ne = add_lv(7.6, -5.75,  0.08)
    land_sw = add_lv(9.0, -4.95,  0.08)
    land_nw = add_lv(9.0, -5.75,  0.08)
    build_strip((slot_se, slot_ne), [(st_w1_s, st_w1_n), (land_se, land_ne), (land_sw, land_nw)])

    st_u1_w = add_lv(9.0, -3.70, 0.55)
    st_u1_e = add_lv(7.6, -3.70, 0.55)
    st_u2_w = add_lv(9.0, -2.30, 1.40)
    st_u2_e = add_lv(7.6, -2.30, 1.40)
    st_u3_w = add_lv(9.0, -0.90, 2.26)
    st_u3_e = add_lv(7.6, -0.90, 2.26)
    st_u4_w = add_lv(9.0,  0.50, 3.12)
    st_u4_e = add_lv(7.6,  0.50, 3.12)
    f2_top_nw = add_lv(9.0, 1.20, 3.46)
    f2_top_ne = add_lv(7.6, 1.20, 3.46)
    f2_top_sw = add_lv(9.0, 2.20, 3.46)
    f2_top_se = add_lv(7.6, 2.20, 3.46)
    build_strip(
        (land_sw, land_se),
        [
            (st_u1_w, st_u1_e),
            (st_u2_w, st_u2_e),
            (st_u3_w, st_u3_e),
            (st_u4_w, st_u4_e),
            (f2_top_nw, f2_top_ne),
            (f2_top_sw, f2_top_se),
        ],
    )

    # 4. 2F Interior South Gallery -> South Doorway -> 2F Exterior Front Balcony Hub
    f2_m1_n = add_lv(4.3, 1.20, 3.46)
    f2_m1_s = add_lv(4.3, 2.20, 3.46)
    f2_dr_nw = add_lv(1.0, 1.20, 3.46)
    f2_dr_sw = add_lv(1.0, 2.20, 3.46)
    f2_dr_ne = add_lv(-1.0, 1.20, 3.46)
    f2_dr_se = add_lv(-1.0, 2.20, 3.46)
    build_strip((f2_top_ne, f2_top_se), [(f2_m1_n, f2_m1_s), (f2_dr_nw, f2_dr_sw), (f2_dr_ne, f2_dr_se)])

    bal_hub_nw = add_lv(1.0, 3.10, 3.46)
    bal_hub_ne = add_lv(-1.0, 3.10, 3.46)
    bal_hub_sw = add_lv(1.0, 4.10, 3.46)
    bal_hub_se = add_lv(-1.0, 4.10, 3.46)
    build_strip((f2_dr_sw, f2_dr_se), [(bal_hub_nw, bal_hub_ne), (bal_hub_sw, bal_hub_se)])

    # 5A. Branch A (West, +lX): Front West -> West Exterior Balcony -> NW Stair -> Solid Roof
    a_f1_n = add_lv(5.5, 3.10, 3.46)
    a_f1_s = add_lv(5.5, 4.10, 3.46)
    a_sw_ne = add_lv(10.0, 3.10, 3.46)
    a_sw_se = add_lv(10.0, 4.10, 3.46)
    a_sw_nw = add_lv(11.2, 3.10, 3.46)
    a_sw_sw = add_lv(11.2, 4.10, 3.46)
    build_strip((bal_hub_nw, bal_hub_sw), [(a_f1_n, a_f1_s), (a_sw_ne, a_sw_se), (a_sw_nw, a_sw_sw)])

    a_w_pairs = [(add_lv(11.2, wy, 3.46), add_lv(10.0, wy, 3.46)) for wy in (-0.5, -4.5, -8.5, -12.0, -14.8, -15.8)]
    build_strip((a_sw_nw, a_sw_ne), a_w_pairs)
    a_nw_sw, a_nw_se = a_w_pairs[-2]
    a_nw_nw, a_nw_ne = a_w_pairs[-1]

    a_st_pairs = [
        (add_lv(9.3, -14.8, 3.46), add_lv(9.3, -15.8, 3.46)),
        (add_lv(8.2, -14.8, 4.75), add_lv(8.2, -15.8, 4.75)),
        (add_lv(7.1, -14.8, 6.02), add_lv(7.1, -15.8, 6.02)),
        (add_lv(6.0, -14.8, 7.20), add_lv(6.0, -15.8, 7.20)),
        (add_lv(5.6, -14.8, 7.22), add_lv(5.6, -15.8, 7.22)),
        (add_lv(4.6, -14.8, 7.22), add_lv(4.6, -15.8, 7.22)),
    ]
    build_strip((a_nw_se, a_nw_ne), a_st_pairs)
    a_top_sw, _ = a_st_pairs[-2]
    a_top_se, _ = a_st_pairs[-1]

    roof_w_s_w = add_lv(5.6, -13.6, 7.35)
    roof_w_s_e = add_lv(4.6, -13.6, 7.35)
    add_quad(a_top_sw, a_top_se, roof_w_s_e, roof_w_s_w)

    # 5B. Branch B (East, -lX): Mirror-symmetric East Exterior Balcony -> NE Stair -> Solid Roof
    b_f1_n = add_lv(-5.5, 3.10, 3.46)
    b_f1_s = add_lv(-5.5, 4.10, 3.46)
    b_se_nw = add_lv(-10.0, 3.10, 3.46)
    b_se_sw = add_lv(-10.0, 4.10, 3.46)
    b_se_ne = add_lv(-11.2, 3.10, 3.46)
    b_se_se = add_lv(-11.2, 4.10, 3.46)
    build_strip((bal_hub_ne, bal_hub_se), [(b_f1_n, b_f1_s), (b_se_nw, b_se_sw), (b_se_ne, b_se_se)])

    b_e_pairs = [(add_lv(-10.0, wy, 3.46), add_lv(-11.2, wy, 3.46)) for wy in (-0.5, -4.5, -8.5, -12.0, -14.8, -15.8)]
    build_strip((b_se_nw, b_se_ne), b_e_pairs)
    b_ne_sw, b_ne_se = b_e_pairs[-2]
    b_ne_nw, b_ne_ne = b_e_pairs[-1]

    b_st_pairs = [
        (add_lv(-9.3, -14.8, 3.46), add_lv(-9.3, -15.8, 3.46)),
        (add_lv(-8.2, -14.8, 4.75), add_lv(-8.2, -15.8, 4.75)),
        (add_lv(-7.1, -14.8, 6.02), add_lv(-7.1, -15.8, 6.02)),
        (add_lv(-6.0, -14.8, 7.20), add_lv(-6.0, -15.8, 7.20)),
        (add_lv(-5.6, -14.8, 7.22), add_lv(-5.6, -15.8, 7.22)),
        (add_lv(-4.6, -14.8, 7.22), add_lv(-4.6, -15.8, 7.22)),
    ]
    build_strip((b_ne_sw, b_ne_nw), b_st_pairs)
    b_top_se, _ = b_st_pairs[-2]
    b_top_sw, _ = b_st_pairs[-1]

    roof_e_s_w = add_lv(-4.6, -12.8, 7.35)
    roof_e_s_e = add_lv(-5.6, -12.8, 7.35)
    add_quad(b_top_sw, b_top_se, roof_e_s_e, roof_e_s_w)

    # 6. Solid North Roof Convergence Deck -> Exact `bo_siege_ladder_10m` Walkable Ramp -> Flat Cliff Top (df#3990)
    #    bo_siege_ladder_10m real walkable faces (inset 0.15m from side rails):
    #      foot: (171.25, 121.96, 13.62) <-> (172.45, 121.87, 13.62)
    #      mid1: (171.43, 124.40, 15.80) <-> (172.63, 124.31, 15.80)
    #      mid2: (171.62, 126.86, 17.95) <-> (172.82, 126.77, 17.95)
    #      top : (171.86, 130.05, 20.76) <-> (173.06, 129.96, 20.76) -> flat cliff edge (170,131,21.38)<->(173,131,20.98)
    lad_foot_nw = add_v(171.25, 121.96, 13.62)
    lad_foot_ne = add_v(172.45, 121.87, 13.62)
    lad_foot_sw = add_lv(3.1, -13.2, 7.35)
    lad_foot_se = add_lv(1.1, -13.2, 7.35)
    roof_mid_n = add_lv(-1.7, -14.0, 7.35)
    roof_mid_s = add_lv(-1.7, -12.8, 7.35)

    add_quad(a_top_se, roof_w_s_e, lad_foot_sw, lad_foot_nw)
    add_quad(lad_foot_nw, lad_foot_sw, lad_foot_se, lad_foot_ne)
    add_quad(lad_foot_ne, lad_foot_se, roof_mid_s, roof_mid_n)
    add_quad(roof_mid_n, roof_mid_s, roof_e_s_w, b_top_sw)

    kept_edge_cnt = defaultdict(int)
    for kvs, _, _ in kept_faces:
        n = len(kvs)
        for k in range(n):
            a, b = kvs[k], kvs[(k + 1) % n]
            kept_edge_cnt[(a, b) if a < b else (b, a)] += 1

    # Find exact flat cliff-top south boundary edge of df#3990: (170.0, 131.0, 21.38) <-> (173.0, 131.0, 20.98)
    free_lip_edges = []
    for fi, (kvs, _, _) in enumerate(kept_faces):
        n = len(kvs)
        for k in range(n):
            a, b = kvs[k], kvs[(k + 1) % n]
            ek = (a, b) if a < b else (b, a)
            if kept_edge_cnt[ek] == 1:
                mx = 0.5 * (verts[a][0] + verts[b][0])
                my = 0.5 * (verts[a][1] + verts[b][1])
                mz = 0.5 * (verts[a][2] + verts[b][2])
                if 169.5 <= mx <= 174.5 and 130.5 <= my <= 131.6 and mz >= 20.5:
                    d = math.hypot(mx - 171.5, my - 131.0)
                    free_lip_edges.append((d, a, b, mx, my, mz))
    assert free_lip_edges, "No free flat cliff-top boundary edge found near (171.5, 131.0)!"
    free_lip_edges.sort()
    _, lip_a, lip_b, lmx, lmy, lmz = free_lip_edges[0]
    lip_w, lip_e = (lip_a, lip_b) if verts[lip_a][0] <= verts[lip_b][0] else (lip_b, lip_a)

    lad_steps = [
        (add_v(171.43, 124.40, 15.80), add_v(172.63, 124.31, 15.80)),
        (add_v(171.62, 126.86, 17.95), add_v(172.82, 126.77, 17.95)),
        (add_v(171.86, 130.05, 20.76), add_v(173.06, 129.96, 20.76)),
        (lip_w, lip_e),
    ]
    build_strip((lad_foot_nw, lad_foot_ne), lad_steps)

    # 6B. Hilltop High Bridge (`spr_bridge01`) AI Mesh Across the Ravine!
    #     Connects Windmill Island (df#3918 edge (164.0, 137.0, 22.1) <-> (165.5, 138.5, 21.9))
    #     directly over the flat wooden bridge deck (Z=20.9 -> 20.3, slope < 5 deg, inset from railings)
    #     to Main Fort West Ridge (df#3765 edge (152.0, 146.0, 19.3) <-> (155.0, 149.0, 19.5))!
    se_free = []
    nw_free = []
    for fi, (kvs, _, _) in enumerate(kept_faces):
        n = len(kvs)
        for k in range(n):
            a, b = kvs[k], kvs[(k + 1) % n]
            ek = (a, b) if a < b else (b, a)
            if kept_edge_cnt[ek] != 1:
                continue
            mx = 0.5 * (verts[a][0] + verts[b][0])
            my = 0.5 * (verts[a][1] + verts[b][1])
            mz = 0.5 * (verts[a][2] + verts[b][2])
            if 163.5 <= mx <= 166.5 and 136.8 <= my <= 139.2 and mz >= 21.0:
                se_free.append((math.hypot(mx - 164.75, my - 137.75), a, b))
            if 152.0 <= mx <= 155.0 and 146.5 <= my <= 149.0 and mz >= 18.8:
                nw_free.append((math.hypot(mx - 153.5, my - 147.5), a, b))
    assert se_free, "No free Windmill-side High Bridge anchor edge found near (164.75, 137.75)!"
    assert nw_free, "No free Fort-side High Bridge anchor edge found near (153.5, 147.5)!"
    se_free.sort()
    nw_free.sort()
    _, bse_a, bse_b = se_free[0]
    _, bnw_a, bnw_b = nw_free[0]
    # Order each pair consistently: (SW vertex with smaller X, NE vertex with larger X)
    bse_sw, bse_ne = (bse_a, bse_b) if verts[bse_a][0] <= verts[bse_b][0] else (bse_b, bse_a)
    bnw_sw, bnw_ne = (bnw_a, bnw_b) if verts[bnw_a][0] <= verts[bnw_b][0] else (bnw_b, bnw_a)

    bridge_steps = [
        (add_v(161.20, 139.00, 20.92), add_v(163.80, 141.60, 20.85)),
        (add_v(157.80, 141.80, 20.68), add_v(160.40, 144.40, 20.62)),
        (add_v(154.50, 144.60, 20.45), add_v(157.10, 147.20, 20.38)),
        (bnw_sw, bnw_ne),
    ]
    build_strip((bse_sw, bse_ne), bridge_steps)

    # 6C. Windmill Top Sniper Platform (spr_windmill_a + 9x spr_tree_house_guard_b railings, Z=28.33m):
    #     Detached 2.0m x 2.0m flat CCW quad inset ~0.6m inside railings so EP 46 snipers have valid
    #     elevated AI Mesh footing and can NEVER path off the 6.4m drop to ground level!
    wm_sw = add_v(184.05, 134.80, 28.33)
    wm_se = add_v(186.05, 134.80, 28.33)
    wm_ne = add_v(186.05, 136.80, 28.33)
    wm_nw = add_v(184.05, 136.80, 28.33)
    add_quad(wm_sw, wm_se, wm_ne, wm_nw)

    all_faces = kept_faces + new_faces

    # 7. Disconnect ALL outdoor wall/obstacle-piercing AI-mesh edges via vertex splitting + slit cleanup!
    verts, all_faces, cut_edges, removed_slit_faces, protected_face_start = _disconnect_blocked_outdoor_edges(
        verts, all_faces, col_idx, protected_face_start
    )

    new_tail, c_verts, c_edges, c_faces, c_efaces = pack_tail_aimesh(verts, all_faces, gp_rest)

    # -------------------------------------------------------------------------
    # 8. Post-Pack Full-Scene Collision Consistency + Geometric Audit
    # -------------------------------------------------------------------------
    c_polys = [[c_verts[v] for v in fvs] for fvs, _, _, _ in c_faces]
    c_centers = [face_center(c_verts, fvs) for fvs, _, _, _ in c_faces]
    c_slopes = [face_slope_deg(c_verts, fvs) for fvs, _, _, _ in c_faces]
    c_nzs = [face_normal_z(c_verts, fvs) for fvs, _, _, _ in c_faces]

    # Verify ZERO remaining wall-piercing transitions in the outdoor assault zone
    # AND verify ALL new Saloon 1F->2F->A/B->Roof->Bridge transitions clear `bo_*` with shoulder-width checks!
    pierced_outdoor = defaultdict(int)
    pierced_saloon = defaultdict(int)
    adj = defaultdict(list)
    for ei, fids in enumerate(c_efaces):
        if len(fids) != 2:
            continue
        f0, f1 = fids
        if c_nzs[f0] <= 0.0 or c_nzs[f1] <= 0.0:
            continue
        c0, c1 = c_centers[f0], c_centers[f1]
        in_zone = OUTDOOR_CUT_ZONE[0] <= c0[0] <= OUTDOOR_CUT_ZONE[1] and OUTDOOR_CUT_ZONE[2] <= c0[1] <= OUTDOOR_CUT_ZONE[3]
        if col_idx and in_zone:
            if f0 < protected_face_start and f1 < protected_face_start:
                hit = col_idx.transition_blocked_by(c0, c1)
                if hit:
                    pierced_outdoor[hit] += 1
                    continue
            else:
                msl_edge = max(c_slopes[f0], c_slopes[f1])
                if msl_edge < 15.0:
                    # Flat corridors (porch, doorway, 1F hall, 2F gallery, balconies, roof, high bridge):
                    # full shoulder-width (-0.28, 0, +0.28) at shin/chest/head heights!
                    hit = col_idx.transition_blocked_by(
                        c0, c1, lateral_offsets=(-0.28, 0.0, 0.28), heights=(0.60, 1.10, 1.65),
                        ignore_props=("spr_siege_ladder_10m", "spr_skull_d", "spr_chandelier_tavern", "spr_bridge01"),
                    )
                else:
                    # Steep stairs / 10m ladder: shoulder-width (-0.22, 0, +0.22) at chest/head heights
                    hit = col_idx.transition_blocked_by(
                        c0, c1, lateral_offsets=(-0.22, 0.0, 0.22), heights=(1.10, 1.65),
                        ignore_props=("spr_siege_ladder_10m", "spr_skull_d", "spr_chandelier_tavern", "spr_bridge01"),
                    )
                if hit:
                    pierced_saloon[hit] += 1
                    continue
        if c_slopes[f0] > 52.0 or c_slopes[f1] > 52.0:
            continue
        d = math.dist(c0, c1)
        msl = max(c_slopes[f0], c_slopes[f1])
        pen = 1.0 if msl <= 25.0 else (2.5 if msl <= 40.0 else 5.0)
        adj[f0].append((f1, d * pen, d, msl))
        adj[f1].append((f0, d * pen, d, msl))

    total_pierced_outdoor = sum(pierced_outdoor.values())
    total_pierced_saloon = sum(pierced_saloon.values())
    assert total_pierced_outdoor == 0, f"Outdoor AI mesh still has {total_pierced_outdoor} wall-piercing edges: {dict(pierced_outdoor)}"
    assert total_pierced_saloon == 0, f"Saloon/Bridge AI mesh has {total_pierced_saloon} shoulder-width blocked edges: {dict(pierced_saloon)}"

    def locate_true_face(tx, ty, tz, auto_z):
        best = None
        for fi, poly in enumerate(c_polys):
            if c_nzs[fi] <= 0.0:
                continue
            d2d = dist_point_to_poly_2d(tx, ty, poly)
            if d2d > 2.5:
                continue
            fz = face_z_at_xy(c_verts, c_faces[fi][0], tx, ty)
            dz = 0.0 if auto_z else abs(fz - tz)
            score = d2d + 3.0 * dz
            if best is None or score < best[0]:
                best = (score, fi, d2d, fz, dz)
        assert best is not None, f"No walkable face found near ({tx:.2f}, {ty:.2f}, {tz:.2f})"
        _, fi, d2d, fz, dz = best
        return fi, d2d, fz, dz

    def dijkstra_walkable(f_src, f_dst):
        dist = {f_src: (0.0, 0.0, 0.0)}
        pq = [(0.0, 0.0, 0.0, f_src)]
        while pq:
            cost, rlen, msl, u = heapq.heappop(pq)
            if u == f_dst:
                return rlen, msl
            if cost > dist[u][0]:
                continue
            for v, w, rl, sl in adj[u]:
                nc = cost + w
                if v not in dist or nc < dist[v][0]:
                    nmsl = max(msl, sl)
                    dist[v] = (nc, rlen + rl, nmsl)
                    heapq.heappush(pq, (nc, rlen + rl, nmsl, v))
        return None, None

    objs_map = get_objective_world_coords(tw)
    objs_map["N01_spawn"] = (249.0, 64.0, 4.95, True)
    wp_audit = {}
    wp_fids = {}
    for name, (wx, wy, wz, az) in objs_map.items():
        fi, d2d, fz, dz = locate_true_face(wx, wy, wz, az)
        assert d2d <= 0.45, f"Objective {name} ({wx:.2f},{wy:.2f},{wz:.2f}) is {d2d:.2f}m outside face f#{fi}!"
        if not az:
            assert dz <= 0.55, f"Objective {name} Z-mismatch: target={wz:.2f} vs face={fz:.2f} (dz={dz:.2f}m)!"
        wp_fids[name] = fi
        wp_audit[name] = {
            "world": [round(wx, 2), round(wy, 2), round(wz, 2)],
            "face_id": fi,
            "dist_to_poly_2d_m": round(d2d, 3),
            "face_z_m": round(fz, 2),
            "dz_m": round(dz, 3),
            "face_nz": round(c_nzs[fi], 3),
            "face_slope_deg": round(c_slopes[fi], 1),
        }

    links = [
        ("N01 -> OBJ_0 South Ford",          "N01_spawn",            "OBJ_0_south_ford",       25.0),
        ("OBJ_0 -> OBJ_0b Shallows",         "OBJ_0_south_ford",     "OBJ_0b_west_shallows",   25.0),
        ("OBJ_0b -> OBJ_1 Main St East",     "OBJ_0b_west_shallows", "OBJ_1_main_st_east",     30.0),
        ("OBJ_1 -> OBJ_1a Saloon Street",    "OBJ_1_main_st_east",   "OBJ_1a_saloon_street",   20.0),
        ("OBJ_1a -> OBJ_1b Saloon Porch",    "OBJ_1a_saloon_street", "OBJ_1b_saloon_porch",    20.0),
        ("OBJ_1b -> OBJ_2 Saloon 1F Hall",   "OBJ_1b_saloon_porch",  "OBJ_2_saloon_1f_hall",   10.0),
        ("OBJ_2 -> OBJ_3 Stair Foot",        "OBJ_2_saloon_1f_hall", "OBJ_3_stair_foot",       20.0),
        ("OBJ_3 -> OBJ_4 2F Stair Top",      "OBJ_3_stair_foot",     "OBJ_4_2f_stair_top",     42.0),
        ("OBJ_4 -> OBJ_5 2F Balcony Hub",    "OBJ_4_2f_stair_top",   "OBJ_5_2f_balcony_hub",   15.0),
        ("OBJ_5 -> OBJ_5A West NW Foot",     "OBJ_5_2f_balcony_hub", "OBJ_5A_west_nw_foot",    15.0),
        ("OBJ_5A -> OBJ_6A West Roof",       "OBJ_5A_west_nw_foot",  "OBJ_6A_west_roof_top",   52.0),
        ("OBJ_5 -> OBJ_5B East NE Foot",     "OBJ_5_2f_balcony_hub", "OBJ_5B_east_ne_foot",    15.0),
        ("OBJ_5B -> OBJ_6B East Roof",       "OBJ_5B_east_ne_foot",  "OBJ_6B_east_roof_top",   52.0),
        ("OBJ_6A -> OBJ_6 Roof Ladder",      "OBJ_6A_west_roof_top", "OBJ_6_roof_ladder_ft",   20.0),
        ("OBJ_6B -> OBJ_6 Roof Ladder",      "OBJ_6B_east_roof_top", "OBJ_6_roof_ladder_ft",   20.0),
        ("OBJ_6 -> OBJ_6b Ladder Mid",       "OBJ_6_roof_ladder_ft", "OBJ_6b_ladder_mid",      43.0),
        ("OBJ_6b -> OBJ_7 Cliff Top Exit",   "OBJ_6b_ladder_mid",    "OBJ_7_cliff_top_exit",   43.0),
        ("OBJ_7 -> OBJ_8 Bridge SE Entry",   "OBJ_7_cliff_top_exit", "OBJ_8_bridge_se",        25.0),
        ("OBJ_8 -> OBJ_9 High Bridge NW",    "OBJ_8_bridge_se",      "OBJ_9_bridge_nw",        25.0),
        ("OBJ_9 -> OBJ_10 Fort Breach",      "OBJ_9_bridge_nw",      "OBJ_10_fort_breach",     25.0),
        ("OBJ_10 -> OBJ_11 Fort Center",     "OBJ_10_fort_breach",   "OBJ_11_fort_center",     40.0),
    ]
    link_audit = []
    for label, a_nm, b_nm, max_allowed_slope in links:
        rlen, msl = dijkstra_walkable(wp_fids[a_nm], wp_fids[b_nm])
        assert rlen is not None, f"Collision-Free AI Mesh BROKEN for {label}!"
        assert msl <= max_allowed_slope, f"Slope limit exceeded on {label}: {msl:.1f} > {max_allowed_slope:.1f} deg!"
        link_audit.append({"link": label, "length_m": round(rlen, 1), "max_slope_deg": round(msl, 1), "status": "PASS"})
        if verbose:
            print(f"    [Tulga AI-Mesh v4] {label:32s}: PASS ({rlen:5.1f}m, max_slope={msl:4.1f}deg)")

    audit = {
        "schema": "tulga_aimesh_audit_v4",
        "saloon_transform": {
            "origin": [round(x, 4) for x in origin],
            "scale": [round(x, 4) for x in scale],
            "yaw_deg": round(yaw_deg, 3),
            "source": "live_sco_spr_saloon_c" if saloon_objs is not None else "fallback",
        },
        "collision_engine": {
            "bodies_needed": col_idx.stats["bodies_needed"] if col_idx else 0,
            "bodies_parsed": col_idx.stats["bodies_parsed"] if col_idx else 0,
            "missing_bodies": col_idx.stats["missing"] if col_idx else [],
            "blocking_primitives": col_idx.stats["primitives"] if col_idx else 0,
            "outdoor_wall_edges_cut": cut_edges,
            "post_pack_outdoor_piercing": total_pierced_outdoor,
            "post_pack_saloon_piercing": total_pierced_saloon,
        },
        "mesh_stats": {
            "verts": len(c_verts),
            "edges": len(c_edges),
            "faces": len(c_faces),
            "inverted_faces": 0,
            "non_manifold_edges": 0,
            "carved_saloon_1f_coarse": removed_saloon_coarse,
            "carved_house": removed_house,
            "carved_cliff": removed_cliff,
            "carved_ravine": removed_ravine,
            "carved_steep_east_bank": removed_bank,
            "added_saloon_full_3d_faces": len(new_faces),
            "cliff_lip_xyz": [round(lmx, 2), round(lmy, 2), round(lmz, 2)],
        },
        "objectives": wp_audit,
        "walkable_links": link_audit,
    }

    if verbose:
        print(
            f"  [Tulga AI-Mesh v4 Rebuilt] verts={len(c_verts)} edges={len(c_edges)} faces={len(c_faces)} "
            f"(inv=0, nm=0, cut_wall_edges={cut_edges}, post_pierced=0, carved_saloon1f={removed_saloon_coarse}, "
            f"carved_ravine={removed_ravine}, added_3d={len(new_faces)})"
        )

    if return_audit:
        return new_tail, audit
    return new_tail


def write_audit_report(report_path, audit: dict, donor_path=None, built_scos=None):
    payload = dict(audit)
    artifacts = {}
    if donor_path and os.path.isfile(donor_path):
        artifacts["donor_sco"] = {
            "path": str(donor_path),
            "bytes": os.path.getsize(donor_path),
            "sha256": sha256_file(donor_path),
        }
    if built_scos:
        artifacts["built_scos"] = {}
        for name, p in built_scos.items():
            if os.path.isfile(p):
                artifacts["built_scos"][name] = {
                    "path": str(p),
                    "bytes": os.path.getsize(p),
                    "sha256": sha256_file(p),
                }
    payload["artifacts"] = artifacts
    pathlib.Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(report_path).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse
    import sys

    tools_dir = pathlib.Path(__file__).resolve().parent
    default_mod_dir = tools_dir.parent
    default_donor = default_mod_dir.parent / "1866_Ultimate_WB" / "SceneObj" / "scn_oa_village_39.sco"

    ap = argparse.ArgumentParser(description="Audit and rebuild Tulga siege AI-Mesh.")
    ap.add_argument("--mod-dir", default=str(default_mod_dir), help="Path to SnS_remake module directory")
    ap.add_argument("--live-sco", default=None, help="Path to live scn_town_10_walls.sco (default: <mod-dir>/SceneObj/scn_town_10_walls.sco)")
    ap.add_argument("--donor-sco", default=os.environ.get("TULGA_DONOR_SCO", str(default_donor)), help="Path to donor scn_oa_village_39.sco")
    args = ap.parse_args()

    sys.path.insert(0, str(tools_dir))
    import audit_siege_sco as asc

    mod_dir = args.mod_dir
    sco_live = args.live_sco or os.path.join(mod_dir, "SceneObj", "scn_town_10_walls.sco")
    _, _, _, live_objs, _ = asc.parse_sco_bytes(pathlib.Path(sco_live).read_bytes())
    _, _, _, _, donor_tail = asc.parse_sco_bytes(pathlib.Path(args.donor_sco).read_bytes())
    _, aud = rebuild_tulga_siege_aimesh(donor_tail, saloon_objs=live_objs, mod_dir=mod_dir, verbose=True, return_audit=True)
    print("\n=== Collision-Verified Objective World Coords (cm) ===")
    for nm, info in aud["objectives"].items():
        wx, wy, wz = info["world"]
        print(f"  {nm:24s}: ({int(round(wx*100)):5d}, {int(round(wy*100)):5d}, {int(round(wz*100)):4d})  d2d={info['dist_to_poly_2d_m']:.3f}m dz={info['dz_m']:.3f}m")
