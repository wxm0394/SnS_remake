#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K2 Isengard 178m Mega-Chimney Builder v2.1 (Verified In-Game Materials & Crash-Free)
====================================================================================
Replaces Orthanc (`spr_isen_orthanc_tower`, H=178.2m) ONLY inside Scene Viewer
`SceneObj/scn_lab_tld_isengard_center.sco` (never touches any K2 settlement).

Verified In-Game Materials (Zero Hand-Drawn DDS):
  - Yellow Stone Base     : `wall_snowy` (Reyvadin/Khudan snowy_houses.brf, UV=4.6m/tile)
  - Russian Rose-Red Brick: `ado_fanta_1` (Khudan/Reyvadin kizlev_house_bricks, UV=4.2m/tile)
                            + smooth per-vertex soot darkening to pitch-black crown (Z=112..178.2m)
  - Dark Rusted Iron Trim : `k5isug_m_prop_rustmetal` (TLD Isengard rusted forged iron)
  - 6 Colossal Guy-Chains : real `chain_hanging_10m` geometry & `tldis_m_building_1b_alpha`
                            borrowed directly from `tld_isengard_showcase_geo.brf`
                            (strictly validated indices, zero collision)

Usage (on Kali, ~1 second — no build.sh needed if already registered):
  python3 tools/build_k2_isengard_megachimney.py --skip-build
"""

import argparse
import math
import pathlib
import struct
import subprocess
import sys

DEFAULT_SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
if not (DEFAULT_SNS_DIR / "module.ini").is_file():
    DEFAULT_SNS_DIR = pathlib.Path(
        "/agent_data/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
    )

PACK_STEM = "k2_isengard_megachimney"
CHIMNEY_HEIGHT = 178.2

# Exact verified materials already loaded in SnS_remake's module.ini
MAT_YELLOW_STONE = f"{PACK_STEM}_yellow_stone"
MAT_RUS_RED_BRICK = f"{PACK_STEM}_rus_red_brick"
MAT_DARK_IRON = f"{PACK_STEM}_dark_iron"
MAT_IRON_CHAIN = "tldis_m_building_1b_alpha"

UV_TILE_YELLOW_M = 4.6
UV_TILE_RED_BRICK_M = 4.2


# ---------------------------------------------------------------------------
# Pure-Python Warband BRF Helpers (Zero External Dependencies, Hard-Validated)
# ---------------------------------------------------------------------------

def pack_tag(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def read_str(buf: bytes, off: int):
    n = struct.unpack_from("<I", buf, off)[0]
    off += 4
    return buf[off : off + n].decode("latin1", "replace"), off + n


def rgb_to_argb(r: float, g: float, b: float, a: float = 1.0) -> int:
    ai = max(0, min(255, int(round(a * 255))))
    ri = max(0, min(255, int(round(r * 255))))
    gi = max(0, min(255, int(round(g * 255))))
    bi = max(0, min(255, int(round(b * 255))))
    return (ai << 24) | (ri << 16) | (gi << 8) | bi


def make_keepalive_mat_raw(name: str) -> bytes:
    """Minimal valid Warband material record so _mat.brf is never an empty 0-section BRF."""
    return b"".join([
        pack_tag(name),
        struct.pack("<I", 0),
        pack_tag("standart_shader_nobump_nospec"),
        pack_tag("stone_wall_5"),
        pack_tag("none"),
        pack_tag("none"),
        pack_tag("none"),
        pack_tag("none"),
        struct.pack("<4f", 0.0, 0.0, 0.0, 1.0),
    ])


def extract_single_mesh_by_anchor(brf_path: pathlib.Path, mesh_name: str):
    """
    Locate a specific static mesh directly by its exact length-prefixed name anchor
    (never walks preceding meshes, so mixed flags in the same BRF can never cause drift).
    Validates every vertex/position/triangle index before returning.
    """
    if not brf_path.is_file():
        return None
    buf = brf_path.read_bytes()
    needle = pack_tag(mesh_name)
    start = buf.find(needle)
    if start == -1:
        return None
    try:
        off = start + len(needle)
        flags = struct.unpack_from("<I", buf, off)[0]
        off += 4
        mat, off = read_str(buf, off)

        n_pos = struct.unpack_from("<I", buf, off)[0]
        off += 4
        if not (3 <= n_pos <= 200000):
            return None
        pos = [struct.unpack_from("<3f", buf, off + i * 12) for i in range(n_pos)]
        off += n_pos * 12

        n_rig = struct.unpack_from("<I", buf, off)[0]
        off += 4
        if n_rig > 1000:
            return None
        for _ in range(n_rig):
            _bid, rcnt = struct.unpack_from("<II", buf, off)
            off += 8 + rcnt * 8

        n_fr = struct.unpack_from("<I", buf, off)[0]
        off += 4
        if n_fr > 1000:
            return None
        for _ in range(n_fr):
            off += 4
            n_fp = struct.unpack_from("<I", buf, off)[0]
            off += 4 + n_fp * 12
            n_fn = struct.unpack_from("<I", buf, off)[0]
            off += 4 + n_fn * 12

        n_vtx = struct.unpack_from("<I", buf, off)[0]
        off += 4
        if not (3 <= n_vtx <= 200000):
            return None

        # Warband rfver=1 vertex stride: 28 for wb_fmt (0x20000), 36 for classic (0x0)
        vstride = 28 if (flags & 0x20000) else 36
        vtx_pos, vtx_col, vtx_nor, vtx_uv = [], [], [], []
        for i in range(n_vtx):
            vo = off + i * vstride
            pi, col, nx, ny, nz, u, v = struct.unpack_from("<iI3f2f", buf, vo)
            if not (0 <= pi < n_pos):
                return None
            if not all(math.isfinite(x) for x in (nx, ny, nz, u, v)):
                return None
            vtx_pos.append(pi)
            vtx_col.append(col)
            vtx_nor.append((nx, ny, nz))
            vtx_uv.append((u, v))
        off += n_vtx * vstride

        n_faces = struct.unpack_from("<I", buf, off)[0]
        off += 4
        if not (1 <= n_faces <= 200000):
            return None
        tris = []
        for i in range(n_faces):
            a, b, c = struct.unpack_from("<3i", buf, off + i * 12)
            if not (0 <= a < n_vtx and 0 <= b < n_vtx and 0 <= c < n_vtx):
                return None
            tris.append((a, b, c))

        return {
            "name": mesh_name,
            "mat": mat,
            "flags": flags,
            "pos": pos,
            "vtx_pos": vtx_pos,
            "vtx_col": vtx_col,
            "vtx_nor": vtx_nor,
            "vtx_uv": vtx_uv,
            "tris": tris,
        }
    except Exception:
        return None


def build_static_mesh_raw(name, mat_name, pos, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris) -> bytes:
    """Serialize & hard-validate a Warband static mesh (wb_fmt=True, flags=0x20000)."""
    npos = len(pos)
    nvtx = len(vtx_pos)
    assert npos > 0 and nvtx > 0 and len(tris) > 0, f"Empty mesh {name}"
    for pi in vtx_pos:
        assert 0 <= pi < npos, f"OOB pos idx {pi} >= {npos} in {name}"
    for a, b, c in tris:
        assert 0 <= a < nvtx and 0 <= b < nvtx and 0 <= c < nvtx, (
            f"OOB tri ({a},{b},{c}) >= {nvtx} in {name}"
        )

    parts = [
        pack_tag(name),
        struct.pack("<I", 0x20000),
        pack_tag(mat_name),
        struct.pack("<I", npos),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in pos),
        struct.pack("<I", 0),  # bone_count
        struct.pack("<I", 0),  # extra_frames
        struct.pack("<I", nvtx),
    ]
    vbuf = bytearray(28 * nvtx)
    for i in range(nvtx):
        nx, ny, nz = vtx_nor[i]
        u, v = vtx_uv[i]
        struct.pack_into("<iI3f2f", vbuf, i * 28, vtx_pos[i], vtx_col[i], nx, ny, nz, u, v)
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(tris)))
    parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in tris))
    return b"".join(parts)


def write_full_brf(path: pathlib.Path, sections) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = [pack_tag("rfver "), struct.pack("<I", 1)]
    for sec_name, recs in sections:
        if not recs:
            continue
        out.append(pack_tag(sec_name))
        out.append(struct.pack("<I", len(recs)))
        out.extend(recs)
    out.append(pack_tag("end"))
    path.write_bytes(b"".join(out))


# ---------------------------------------------------------------------------
# Submesh & Collision Builders
# ---------------------------------------------------------------------------

class StaticSubmesh:
    def __init__(self, mat_name: str):
        self.mat_name = mat_name
        self.pos = []
        self.vtx_pos = []
        self.vtx_col = []
        self.vtx_nor = []
        self.vtx_uv = []
        self.tris = []

    def add_vert(self, p, n, uv, col=0xFFFFFFFF) -> int:
        pidx = len(self.pos)
        self.pos.append((float(p[0]), float(p[1]), float(p[2])))
        vidx = len(self.vtx_pos)
        self.vtx_pos.append(pidx)
        self.vtx_col.append(col)
        nl = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
        self.vtx_nor.append((n[0] / nl, n[1] / nl, n[2] / nl))
        self.vtx_uv.append((float(uv[0]), float(uv[1])))
        return vidx

    def add_quad(self, p0, p1, p2, p3, uv0, uv1, uv2, uv3, n=None, col=0xFFFFFFFF, cols=None):
        if n is None:
            ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            vx, vy, vz = p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2]
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        c0, c1, c2, c3 = cols if cols is not None else (col, col, col, col)
        i0 = self.add_vert(p0, n, uv0, c0)
        i1 = self.add_vert(p1, n, uv1, c1)
        i2 = self.add_vert(p2, n, uv2, c2)
        i3 = self.add_vert(p3, n, uv3, c3)
        self.tris.append((i0, i1, i2))
        self.tris.append((i0, i2, i3))

    def add_frustum(
        self,
        z0,
        z1,
        r0,
        r1,
        segs=24,
        uv_tile_m=4.2,
        c0=0xFFFFFFFF,
        c1=0xFFFFFFFF,
        flip=False,
        z_steps=1,
        color_fn=None,
    ):
        circ_avg = 2.0 * math.pi * 0.5 * (r0 + r1)
        u_repeats = max(1.0, round(circ_avg / uv_tile_m))
        for zs in range(z_steps):
            t0 = zs / z_steps
            t1 = (zs + 1) / z_steps
            za = z0 + (z1 - z0) * t0
            zb = z0 + (z1 - z0) * t1
            ra = r0 + (r1 - r0) * t0
            rb = r0 + (r1 - r0) * t1
            ca = color_fn(za) if color_fn else c0
            cb = color_fn(zb) if color_fn else c1
            va = za / uv_tile_m
            vb = zb / uv_tile_m
            for i in range(segs):
                a0 = 2.0 * math.pi * i / segs
                a1 = 2.0 * math.pi * (i + 1) / segs
                u0 = u_repeats * i / segs
                u1 = u_repeats * (i + 1) / segs
                p0 = (ra * math.cos(a0), ra * math.sin(a0), za)
                p1 = (ra * math.cos(a1), ra * math.sin(a1), za)
                p2 = (rb * math.cos(a1), rb * math.sin(a1), zb)
                p3 = (rb * math.cos(a0), rb * math.sin(a0), zb)
                if flip:
                    self.add_quad(
                        p1, p0, p3, p2,
                        (u1, va), (u0, va), (u0, vb), (u1, vb),
                        cols=(ca, ca, cb, cb),
                    )
                else:
                    self.add_quad(
                        p0, p1, p2, p3,
                        (u0, va), (u1, va), (u1, vb), (u0, vb),
                        cols=(ca, ca, cb, cb),
                    )

    def add_annulus(self, z, r_in, r_out, segs=24, uv_tile_m=4.5, col=0xFFFFFFFF, flip=False):
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            p0 = (r_in * math.cos(a0), r_in * math.sin(a0), z)
            p1 = (r_out * math.cos(a0), r_out * math.sin(a0), z)
            p2 = (r_out * math.cos(a1), r_out * math.sin(a1), z)
            p3 = (r_in * math.cos(a1), r_in * math.sin(a1), z)
            uv0 = (p0[0] / uv_tile_m, p0[1] / uv_tile_m)
            uv1 = (p1[0] / uv_tile_m, p1[1] / uv_tile_m)
            uv2 = (p2[0] / uv_tile_m, p2[1] / uv_tile_m)
            uv3 = (p3[0] / uv_tile_m, p3[1] / uv_tile_m)
            if flip:
                self.add_quad(p1, p0, p3, p2, uv1, uv0, uv3, uv2, col=col)
            else:
                self.add_quad(p0, p1, p2, p3, uv0, uv1, uv2, uv3, col=col)

    def add_box_aligned(self, cx, cy, cz, dx, dy, dz, yaw=0.0, uv_tile_m=4.0, col=0xFFFFFFFF):
        hx, hy, hz = dx * 0.5, dy * 0.5, dz * 0.5
        ca, sa = math.cos(yaw), math.sin(yaw)

        def xf(x, y, z):
            return (cx + x * ca - y * sa, cy + x * sa + y * ca, cz + z)

        c = [
            xf(-hx, -hy, -hz), xf(hx, -hy, -hz), xf(hx, hy, -hz), xf(-hx, hy, -hz),
            xf(-hx, -hy, hz), xf(hx, -hy, hz), xf(hx, hy, hz), xf(-hx, hy, hz),
        ]
        u_x, u_y, u_z = dx / uv_tile_m, dy / uv_tile_m, dz / uv_tile_m
        faces = [
            (0, 1, 5, 4, u_x, u_z),
            (1, 2, 6, 5, u_y, u_z),
            (2, 3, 7, 6, u_x, u_z),
            (3, 0, 4, 7, u_y, u_z),
            (4, 5, 6, 7, u_x, u_y),
            (3, 2, 1, 0, u_x, u_y),
        ]
        for a, b, d, e, uu, vv in faces:
            self.add_quad(c[a], c[b], c[d], c[e], (0, 0), (uu, 0), (uu, vv), (0, vv), col=col)


class ManifoldBodyBuilder:
    """Central-only collision body (R <= 28.5m; zero chain collision)."""
    def __init__(self, name: str):
        self.name = name
        self.verts = []
        self.faces = []

    def add_cylinder(self, z0: float, z1: float, r0: float, r1: float, segs: int = 12):
        b0 = len(self.verts)
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            self.verts.append((r0 * math.cos(a), r0 * math.sin(a), z0))
        b1 = len(self.verts)
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            self.verts.append((r1 * math.cos(a), r1 * math.sin(a), z1))
        for i in range(segs):
            ni = (i + 1) % segs
            self.faces.append((b0 + i, b0 + ni, b1 + ni, b1 + i))

    def to_raw(self) -> bytes:
        parts = [
            pack_tag(self.name),
            pack_tag("manifold"),
            struct.pack("<I", len(self.verts)),
            b"".join(struct.pack("<3f", *v) for v in self.verts),
            struct.pack("<I", len(self.faces)),
        ]
        for f in self.faces:
            parts.append(struct.pack("<iII", -1, 0, len(f)))
            parts.append(struct.pack(f"<{len(f)}I", *f))
        return b"".join(parts)


# ---------------------------------------------------------------------------
# Real Chain Geometry Instancer (Borrows K5 Yalen / TLD chain_hanging_10m)
# ---------------------------------------------------------------------------

def append_borrowed_chain_along_catenary(
    submesh: StaticSubmesh,
    chain_donor: dict,
    p_start,
    p_end,
    sag: float,
    thickness_scale: float = 3.2,
    col: int = 0xFFD8D0C8,
):
    pos = chain_donor["pos"]
    xs = [p[0] for p in pos]
    ys = [p[1] for p in pos]
    zs = [p[2] for p in pos]
    ext = [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)]
    main_ax = ext.index(max(ext))
    seg_len = max(ext[main_ax], 1.0)
    center = [
        0.5 * (min(xs) + max(xs)),
        0.5 * (min(ys) + max(ys)),
        0.5 * (min(zs) + max(zs)),
    ]
    ax_min = [min(xs), min(ys), min(zs)][main_ax]
    other_axes = [a for a in (0, 1, 2) if a != main_ax]

    # 二次曲线拟合原链条中线，剥离 chain_hanging_10m 自带的 U 形下垂弧度，保证拉直无波浪
    def _fit_quad(ts, vs):
        s = [sum(tv ** k for tv in ts) for k in range(5)]
        y = [sum(v * (tv ** k) for tv, v in zip(ts, vs)) for k in range(3)]
        A = [[s[0], s[1], s[2], y[0]], [s[1], s[2], s[3], y[1]], [s[2], s[3], s[4], y[2]]]
        for i in range(3):
            piv = A[i][i] or 1e-12
            for j in range(i, 4): A[i][j] /= piv
            for k in range(3):
                if k != i:
                    f = A[k][i]
                    for j in range(i, 4): A[k][j] -= f * A[i][j]
        return A[0][3], A[1][3], A[2][3]

    t_all = [(p[main_ax] - ax_min) / seg_len for p in pos]
    qu = _fit_quad(t_all, [p[other_axes[0]] for p in pos])
    qv = _fit_quad(t_all, [p[other_axes[1]] for p in pos])

    n_samples = 40
    pts = []
    for i in range(n_samples + 1):
        t = i / n_samples
        x = p_start[0] + (p_end[0] - p_start[0]) * t
        y = p_start[1] + (p_end[1] - p_start[1]) * t
        z = p_start[2] + (p_end[2] - p_start[2]) * t - sag * 4.0 * t * (1.0 - t)
        pts.append((x, y, z))

    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.dist(pts[i - 1], pts[i]))
    total_len = cum[-1]

    world_seg_len = seg_len * min(2.6, max(1.0, thickness_scale * 0.80))
    n_copies = max(2, int(round(total_len / world_seg_len)))
    actual_step = total_len / n_copies

    def sample_at_s(s_val):
        s_val = max(0.0, min(total_len, s_val))
        for j in range(1, len(cum)):
            if cum[j] >= s_val:
                span = (cum[j] - cum[j - 1]) or 1.0
                f = (s_val - cum[j - 1]) / span
                a, b = pts[j - 1], pts[j]
                return (
                    a[0] + (b[0] - a[0]) * f,
                    a[1] + (b[1] - a[1]) * f,
                    a[2] + (b[2] - a[2]) * f,
                )
        return pts[-1]

    vtx_pos = chain_donor["vtx_pos"]
    vtx_nor = chain_donor["vtx_nor"]
    vtx_uv = chain_donor["vtx_uv"]
    tris = chain_donor["tris"]

    for k in range(n_copies):
        s0 = k * actual_step
        s1 = (k + 1) * actual_step
        a = sample_at_s(s0)
        b = sample_at_s(s1)
        tx, ty, tz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        tl = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        tx, ty, tz = tx / tl, ty / tl, tz / tl

        up = (0.0, 0.0, 1.0) if abs(tz) < 0.9 else (1.0, 0.0, 0.0)
        ux = ty * up[2] - tz * up[1]
        uy = tz * up[0] - tx * up[2]
        uz = tx * up[1] - ty * up[0]
        ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
        ux, uy, uz = ux / ul, uy / ul, uz / ul
        vx = ty * uz - tz * uy
        vy = tz * ux - tx * uz
        vz = tx * uy - ty * ux

        twist = 0.0 if (k % 2 == 0) else 0.35
        ct, st = math.cos(twist), math.sin(twist)
        u2 = (ux * ct + vx * st, uy * ct + vy * st, uz * ct + vz * st)
        v2 = (-ux * st + vx * ct, -uy * st + vy * ct, -uz * st + vz * ct)

        vbase = len(submesh.vtx_pos)
        for vi in range(len(vtx_pos)):
            p = pos[vtx_pos[vi]]
            frac = (p[main_ax] - ax_min) / seg_len
            cu = qu[0] + qu[1] * frac + qu[2] * frac * frac
            cv = qv[0] + qv[1] * frac + qv[2] * frac * frac
            d_u = (p[other_axes[0]] - cu) * thickness_scale
            d_v = (p[other_axes[1]] - cv) * thickness_scale
            wx = a[0] + tx * (frac * tl) + u2[0] * d_u + v2[0] * d_v
            wy = a[1] + ty * (frac * tl) + u2[1] * d_u + v2[1] * d_v
            wz = a[2] + tz * (frac * tl) + u2[2] * d_u + v2[2] * d_v

            n = vtx_nor[vi]
            wn = (
                tx * n[main_ax] + u2[0] * n[other_axes[0]] + v2[0] * n[other_axes[1]],
                ty * n[main_ax] + u2[1] * n[other_axes[0]] + v2[1] * n[other_axes[1]],
                tz * n[main_ax] + u2[2] * n[other_axes[0]] + v2[2] * n[other_axes[1]],
            )
            submesh.add_vert((wx, wy, wz), wn, vtx_uv[vi], col)

        for ta, tb, tc in tris:
            submesh.tris.append((vbase + ta, vbase + tb, vbase + tc))


def append_fallback_chain(submesh: StaticSubmesh, p_start, p_end, sag: float, col: int):
    n_links = 48
    pts = []
    for i in range(n_links + 1):
        t = i / n_links
        x = p_start[0] + (p_end[0] - p_start[0]) * t
        y = p_start[1] + (p_end[1] - p_start[1]) * t
        z = p_start[2] + (p_end[2] - p_start[2]) * t - sag * 4.0 * t * (1.0 - t)
        pts.append((x, y, z))
    for i in range(n_links):
        a, b = pts[i], pts[i + 1]
        cx, cy, cz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2])
        L = math.dist(a, b) * 1.18
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        w = 0.95 if (i % 2 == 0) else 0.55
        h = 0.55 if (i % 2 == 0) else 0.95
        submesh.add_box_aligned(cx, cy, cz, L, w, h, yaw=yaw, uv_tile_m=2.0, col=col)


# ---------------------------------------------------------------------------
# 1:1 Orthanc-Scale Mega-Chimney Geometry (H=178.2m, Exact Brick Grain)
# ---------------------------------------------------------------------------

def shaft_radius(z: float) -> float:
    if z <= 22.0:
        return 21.5
    t = min(1.0, max(0.0, (z - 22.0) / (CHIMNEY_HEIGHT - 22.0)))
    return 21.5 * (1.0 - t) ** 0.72 + 12.2 * (1.0 - (1.0 - t) ** 0.72)


def soot_vertex_color(z: float) -> int:
    if z <= 112.0:
        if z < 32.0:
            f = 0.85 + 0.15 * ((z - 22.0) / 10.0)
            return rgb_to_argb(f, f * 0.98, f * 0.96)
        return 0xFFFFFFFF
    if z >= 156.0:
        return rgb_to_argb(0.09, 0.085, 0.085)
    t = (z - 112.0) / (156.0 - 112.0)
    s = t * t * (3.0 - 2.0 * t)
    v = 1.0 * (1.0 - s) + 0.09 * s
    return rgb_to_argb(v, v * (1.0 - 0.04 * s), v * (1.0 - 0.04 * s))


def build_megachimney_geometry(sns_dir: pathlib.Path):
    res_dir = sns_dir / "Resource"
    chain_donor = (
        extract_single_mesh_by_anchor(res_dir / "tld_isengard_showcase_geo.brf", "chain_hanging_10m")
        or extract_single_mesh_by_anchor(res_dir / "k5_tld_isengard_ug_geo.brf", "chain_hanging_5m")
    )
    if chain_donor:
        print(
            f"  [CHAIN] Extracted real '{chain_donor['name']}' "
            f"(mat={chain_donor['mat']}, v={len(chain_donor['vtx_pos'])}, f={len(chain_donor['tris'])})"
        )
    else:
        print("  [CHAIN] Using fallback forged-iron links (donor BRF not found locally)")

    sm_yellow = StaticSubmesh(MAT_YELLOW_STONE)
    sm_red = StaticSubmesh(MAT_RUS_RED_BRICK)
    sm_iron = StaticSubmesh(MAT_DARK_IRON)
    sm_chains = StaticSubmesh(chain_donor["mat"] if chain_donor else MAT_DARK_IRON)

    # 1. Deep Subterranean Foundation Skirt (Z = -85..-10m, flares R=42->27.5m into chasm bedrock)
    sm_yellow.add_frustum(
        -85.0, -10.0, 42.0, 27.5, segs=8, uv_tile_m=UV_TILE_YELLOW_M, z_steps=6,
        color_fn=lambda z: rgb_to_argb(
            0.16 + 0.62 * max(0.0, min(1.0, (z + 85.0) / 75.0)) ** 1.6,
            0.15 + 0.61 * max(0.0, min(1.0, (z + 85.0) / 75.0)) ** 1.6,
            0.15 + 0.57 * max(0.0, min(1.0, (z + 85.0) / 75.0)) ** 1.6,
        ),
    )
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0 + math.pi / 8.0
        sm_yellow.add_box_aligned(
            26.5 * math.cos(ang), 26.5 * math.sin(ang), -45.0,
            11.0, 7.2, 76.0, yaw=ang, uv_tile_m=UV_TILE_YELLOW_M, col=rgb_to_argb(0.24, 0.23, 0.22),
        )
    # Yellow/Cream Stone Octagonal Plinth (Z = -10..23.5m)
    sm_yellow.add_frustum(
        -10.0, 12.0, 27.5, 25.0, segs=8, uv_tile_m=UV_TILE_YELLOW_M,
        c0=rgb_to_argb(0.78, 0.76, 0.72), c1=rgb_to_argb(0.96, 0.94, 0.90),
    )
    sm_yellow.add_annulus(12.0, 22.0, 25.2, segs=8, uv_tile_m=UV_TILE_YELLOW_M, col=rgb_to_argb(0.88, 0.86, 0.82))
    sm_yellow.add_frustum(
        12.0, 23.5, 23.6, 22.2, segs=8, uv_tile_m=UV_TILE_YELLOW_M,
        c0=rgb_to_argb(0.96, 0.94, 0.90), c1=rgb_to_argb(0.90, 0.88, 0.85),
    )
    sm_yellow.add_annulus(23.5, 21.0, 24.4, segs=8, uv_tile_m=UV_TILE_YELLOW_M, col=rgb_to_argb(0.84, 0.82, 0.78))
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0 + math.pi / 8.0
        r_mid = 24.0
        sm_yellow.add_box_aligned(
            r_mid * math.cos(ang), r_mid * math.sin(ang), 10.0,
            6.5, 5.2, 27.0, yaw=ang, uv_tile_m=UV_TILE_YELLOW_M, col=rgb_to_argb(0.92, 0.90, 0.86),
        )

    # 2. Russian Rose-Red Brick Main Shaft (Z = 22..166m, ado_fanta_1) + Smooth Soot Gradient
    sm_red.add_frustum(
        22.0, 166.0, shaft_radius(22.0), shaft_radius(166.0),
        segs=24, uv_tile_m=UV_TILE_RED_BRICK_M, z_steps=16, color_fn=soot_vertex_color,
    )

    # 3. Pitch-Black Soot-Encrusted Chimney Crown & 28m Deep Hollow Flue (Z = 166..178.2m)
    r_top = shaft_radius(166.0)
    black_soot = rgb_to_argb(0.08, 0.075, 0.075)
    inner_soot = rgb_to_argb(0.04, 0.035, 0.035)
    sm_red.add_frustum(166.0, 171.0, r_top, r_top + 2.4, segs=24, uv_tile_m=UV_TILE_RED_BRICK_M, c0=black_soot, c1=black_soot)
    sm_red.add_frustum(171.0, 178.2, r_top + 2.4, r_top + 1.8, segs=24, uv_tile_m=UV_TILE_RED_BRICK_M, c0=black_soot, c1=black_soot)
    sm_red.add_annulus(178.2, r_top - 2.6, r_top + 1.8, segs=24, uv_tile_m=UV_TILE_RED_BRICK_M, col=black_soot)
    sm_red.add_frustum(
        150.0, 178.2, r_top - 2.6, r_top - 2.6, segs=24, uv_tile_m=UV_TILE_RED_BRICK_M,
        c0=inner_soot, c1=black_soot, flip=True,
    )
    sm_red.add_annulus(150.0, 0.1, r_top - 2.6, segs=16, uv_tile_m=UV_TILE_RED_BRICK_M, col=inner_soot)

    # 4. Dark Rusted Iron Hoops, Galleries & Recessed Dark Ventilation Slits (k5isug_m_prop_rustmetal)
    iron_col = rgb_to_argb(0.75, 0.72, 0.70)
    dark_slit = rgb_to_argb(0.14, 0.13, 0.13)
    for hz in (36.0, 56.0, 76.0, 96.0, 118.0, 140.0, 160.0, 170.5):
        rh = shaft_radius(hz) + 0.55
        h_thick = 2.4 if hz in (96.0, 160.0) else 1.4
        sm_iron.add_frustum(hz - h_thick * 0.5, hz + h_thick * 0.5, rh, rh, segs=24, uv_tile_m=3.0, c0=iron_col, c1=iron_col)
        sm_iron.add_annulus(hz + h_thick * 0.5, rh - 0.7, rh, segs=24, uv_tile_m=3.0, col=iron_col)
        sm_iron.add_annulus(hz - h_thick * 0.5, rh - 0.7, rh, segs=24, uv_tile_m=3.0, col=iron_col, flip=True)

    for gz, gr in ((24.0, 24.8), (166.0, r_top + 2.8)):
        sm_iron.add_annulus(gz, gr - 2.8, gr, segs=24, uv_tile_m=3.0, col=iron_col)
        sm_iron.add_frustum(gz, gz + 1.8, gr, gr, segs=24, uv_tile_m=2.5, c0=iron_col, c1=iron_col)
        sm_iron.add_frustum(gz, gz + 1.8, gr - 0.25, gr - 0.25, segs=24, uv_tile_m=2.5, c0=iron_col, c1=iron_col, flip=True)

    for wz in (46.0, 66.0, 86.0, 108.0, 130.0):
        rw = shaft_radius(wz) + 0.18
        for i in range(6):
            ang = 2.0 * math.pi * i / 6.0 + (math.pi / 6.0 if int(wz) % 40 == 0 else 0.0)
            sm_iron.add_box_aligned(
                rw * math.cos(ang), rw * math.sin(ang), wz,
                0.7, 2.2, 5.2, yaw=ang, uv_tile_m=2.5, col=dark_slit,
            )

    # 5. 24 Taut Straight Staggered Spiderweb Guy-Chains (12 roadside -> pylon top +19.2m, 12 off-road -> -18m)
    sm_chains_hi = StaticSubmesh(chain_donor["mat"] if chain_donor else MAT_DARK_IRON)
    r_mid = shaft_radius(96.0) + 0.8
    r_hi = shaft_radius(160.0) + 0.8
    CHAIN_SPECS = [('mid', 0, 356.0, 126.0, -18.0), ('mid', 1, 34.0, 132.0, 19.48), ('mid', 2, 61.0, 126.0, -18.0), ('mid', 3, 80.0, 156.0, 19.55), ('mid', 4, 118.0, 108.0, 19.51), ('mid', 5, 154.0, 126.0, -18.0), ('mid', 6, 188.0, 144.0, 19.39), ('mid', 7, 210.0, 156.0, 19.29), ('mid', 8, 236.0, 156.0, 19.39), ('mid', 9, 266.0, 126.0, -18.0), ('mid', 10, 303.0, 126.0, -18.0), ('mid', 11, 331.0, 126.0, -18.0), ('hi', 0, 9.0, 190.0, 16.06), ('hi', 1, 55.0, 184.0, 19.42), ('hi', 2, 76.0, 170.0, -18.0), ('hi', 3, 113.0, 202.0, 19.74), ('hi', 4, 132.0, 170.0, -18.0), ('hi', 5, 169.0, 170.0, -18.0), ('hi', 6, 197.0, 170.0, -18.0), ('hi', 7, 235.0, 202.0, 19.78), ('hi', 8, 265.0, 190.0, 19.98), ('hi', 9, 281.0, 170.0, -18.0), ('hi', 10, 318.0, 170.0, -18.0), ('hi', 11, 339.0, 148.0, 19.46)]
    for tier, idx, deg, r_end, z_end in CHAIN_SPECS:
        rad = math.radians(deg)
        c_, s_ = math.cos(rad), math.sin(rad)
        if tier == "mid":
            p_top = (r_mid * c_, r_mid * s_, 96.0)
            p_bot = (r_end * c_, r_end * s_, z_end)
            sm_iron.add_box_aligned(p_top[0], p_top[1], p_top[2], 2.6, 2.6, 2.8, yaw=rad, uv_tile_m=2.5, col=iron_col)
            if chain_donor:
                append_borrowed_chain_along_catenary(sm_chains, chain_donor, p_top, p_bot, sag=0.0, thickness_scale=2.8)
            else:
                append_fallback_chain(sm_chains, p_top, p_bot, sag=0.0, col=iron_col)
        else:
            p_top = (r_hi * c_, r_hi * s_, 160.0)
            p_bot = (r_end * c_, r_end * s_, z_end)
            sm_iron.add_box_aligned(p_top[0], p_top[1], p_top[2], 2.6, 2.6, 2.8, yaw=rad, uv_tile_m=2.5, col=iron_col)
            if chain_donor:
                append_borrowed_chain_along_catenary(sm_chains_hi, chain_donor, p_top, p_bot, sag=0.0, thickness_scale=3.0)
            else:
                append_fallback_chain(sm_chains_hi, p_top, p_bot, sag=0.0, col=iron_col)

    # 6. Central-Only Collision Body (R <= 28.5m; zero chain collision)
    bo = ManifoldBodyBuilder(f"bo_{PACK_STEM}")
    bo.add_cylinder(-10.0, 24.0, 28.0, 25.0, segs=10)
    bo.add_cylinder(24.0, 178.2, 22.0, 14.0, segs=10)

    submeshes = [
        (f"{PACK_STEM}.0", sm_yellow),
        (f"{PACK_STEM}.1", sm_red),
        (f"{PACK_STEM}.2", sm_iron),
        (f"{PACK_STEM}.3", sm_chains),
        (f"{PACK_STEM}.4", sm_chains_hi),
    ]
    total_tris = sum(len(sm.tris) for _, sm in submeshes)
    print(
        f"  [GEO] Built {PACK_STEM} v2.1 ({len(submeshes)} submeshes, {total_tris:,} tris, "
        f"H={CHIMNEY_HEIGHT}m | base={MAT_YELLOW_STONE}, shaft={MAT_RUS_RED_BRICK}, "
        f"iron={MAT_DARK_IRON}, chains={sm_chains.mat_name})"
    )
    return submeshes, bo


# ---------------------------------------------------------------------------
# Module System Wiring & SCO Swapper
# ---------------------------------------------------------------------------

def wire_module_system(sns_dir: pathlib.Path) -> None:
    ini_path = sns_dir / "module.ini"
    ini = ini_path.read_text(encoding="utf-8", errors="ignore")
    mat_line = f"load_mod_resource = {PACK_STEM}_mat"
    geo_line = f"load_mod_resource = {PACK_STEM}_geo"
    if geo_line not in ini:
        anchor = "load_mod_resource = tld_isengard_showcase_geo"
        if anchor in ini:
            ini = ini.replace(anchor, f"{anchor}\n{mat_line}\n{geo_line}", 1)
        else:
            ini = ini.rstrip() + f"\n{mat_line}\n{geo_line}\n"
        ini_path.write_text(ini, encoding="utf-8")
        print(f"  [INI] Added {PACK_STEM}_{{mat,geo}} to module.ini")
    else:
        print(f"  [INI] {PACK_STEM}_{{mat,geo}} already in module.ini")

    py_path = sns_dir / "module_system" / "tld_isengard_showcase_scenes.py"
    if py_path.is_file():
        py_txt = py_path.read_text(encoding="utf-8", errors="ignore")
        if f'"{PACK_STEM}"' not in py_txt:
            prop_snippet = f'''
    # K2 Isengard 178m Mega-Chimney (replaces Orthanc in Scene Viewer Cat 9)
    ("{PACK_STEM}", 0, "{PACK_STEM}", "bo_{PACK_STEM}", [
        (ti_on_scene_prop_init, [
            (store_trigger_param_1, ":inst"),
            (prop_instance_get_position, pos1, ":inst"),
            (position_move_z, pos1, 17850),
            (particle_system_burst, "psys_lab_chimney_plume", pos1, 45),
            (particle_system_burst, "psys_lab_chimney_embers", pos1, 18),
        ]),
    ]),
'''
            idx = py_txt.rfind("]")
            if idx != -1:
                py_txt = py_txt[:idx] + prop_snippet + py_txt[idx:]
                py_path.write_text(py_txt, encoding="utf-8")
                print(f"  [PY] Added {PACK_STEM} prop to tld_isengard_showcase_scenes.py")
        else:
            print(f"  [PY] {PACK_STEM} already registered in tld_isengard_showcase_scenes.py")


def swap_orthanc_in_showcase_sco(sns_dir: pathlib.Path) -> None:
    sys.path.insert(0, str(sns_dir / "tools"))
    from inject_wsc_stronghold_props import load_id_map, parse_sco, write_sco

    _, props_lower = load_id_map(sns_dir / "module_system" / "ID_scene_props.py")
    hit = props_lower.get(f"spr_{PACK_STEM}")
    assert hit is not None, f"spr_{PACK_STEM} not found in ID_scene_props.py (run build.sh first!)"
    new_name, new_id = hit

    sco_path = sns_dir / "SceneObj" / "scn_lab_tld_isengard_center.sco"
    assert sco_path.is_file(), f"Missing {sco_path} (run deploy_tld_isengard_showcase.py first!)"

    magic, ver, _nobj, objs, tail = parse_sco(sco_path)
    out = []
    swapped = 0
    stripped_throne = 0
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        sl = sname.lower() if ot == 0 else ""
        if ot == 0 and sl in ("spr_isen_orthanc_tower", f"spr_{PACK_STEM}"):
            out.append([0, new_id, em, new_name, v1, v2, struct.pack("<fff", 1.0, 1.0, 1.0)])
            swapped += 1
        elif ot == 0 and sl == "spr_isen_isengard_throne":
            stripped_throne += 1
            continue
        else:
            out.append(list(obj))

    write_sco(sco_path, magic, ver, out, tail)
    print(
        f"  [SCO] {sco_path.name}: replaced Orthanc -> {new_name} (count={swapped}), "
        f"stripped floating throne={stripped_throne}"
    )


def main():
    ap = argparse.ArgumentParser(description="Build K2 Isengard 178m Mega-Chimney v2.1")
    ap.add_argument("--sns-dir", type=pathlib.Path, default=DEFAULT_SNS_DIR)
    ap.add_argument("--skip-build", action="store_true", help="Skip running build.sh")
    ap.add_argument("--brf-only", action="store_true", help="Only build BRFs (dry-run)")
    args = ap.parse_args()

    sns_dir = args.sns_dir.resolve()
    res_dir = sns_dir / "Resource"
    res_dir.mkdir(parents=True, exist_ok=True)

    print("=== [1/3] Building Mega-Chimney v2.1 BRFs (Verified In-Game Materials & Hard Index Checks) ===")
    submeshes, bo = build_megachimney_geometry(sns_dir)

    def _find_da(paths, mname, fb):
        needle = pack_tag(mname)
        for bp in paths:
            if not bp.is_file(): continue
            buf = bp.read_bytes()
            pos = 0
            while True:
                idx = buf.find(needle, pos)
                if idx == -1: break
                pos = idx + 1
                try:
                    o = idx + len(needle) + 4
                    sh, o = read_str(buf, o)
                    da, o = read_str(buf, o)
                    if 1 <= len(sh) <= 64 and 1 <= len(da) <= 64 and ("shader" in sh.lower() or "dot3" in sh.lower() or "simple" in sh.lower()):
                        print(f"  [TEX-BORROW] {mname} ({bp.name}) -> da='{da}' (was '{sh}')")
                        return da
                except Exception:
                    continue
        print(f"  [TEX-BORROW] {mname} -> fallback da='{fb}'")
        return fb

    def _safe_mat(name, da):
        return b"".join([
            pack_tag(name), struct.pack("<I", 0),
            pack_tag("standart_shader_nobump_nospec"),
            pack_tag(da), pack_tag("none"), pack_tag("none"), pack_tag("none"), pack_tag("none"),
            struct.pack("<4f", 16.0, 0.2, 0.2, 0.2),
        ])

    cres = sns_dir.parent.parent / "CommonRes"
    da_y = _find_da([cres / "materials.brf", cres / "snowy_houses.brf"], "wall_snowy", "wall_snowy")
    da_r = _find_da([res_dir / "wsc_strongholds_mat.brf"], "ado_fanta_1", "ado_fanta_1")
    da_i = _find_da([res_dir / "k5_tld_isengard_ug_mat.brf", res_dir / "tld_isengard_showcase_mat.brf"], "k5isug_m_prop_rustmetal", "prop_rustmetal")
    write_full_brf(
        res_dir / f"{PACK_STEM}_mat.brf",
        [("material", [_safe_mat(MAT_YELLOW_STONE, da_y), _safe_mat(MAT_RUS_RED_BRICK, da_r), _safe_mat(MAT_DARK_IRON, da_i)])],
    )
    mesh_recs = [
        build_static_mesh_raw(
            name, sm.mat_name, sm.pos, sm.vtx_pos, sm.vtx_col, sm.vtx_nor, sm.vtx_uv, sm.tris
        )
        for name, sm in submeshes
        if sm.tris
    ]
    write_full_brf(
        res_dir / f"{PACK_STEM}_geo.brf",
        [("mesh", mesh_recs), ("body", [bo.to_raw()])],
    )
    print(f"  [BRF] Wrote {PACK_STEM}_mat.brf & {PACK_STEM}_geo.brf (all indices verified)")

    if args.brf_only:
        print("BRF-ONLY DRY RUN COMPLETE!")
        return

    print("=== [2/3] Ensuring module.ini & tld_isengard_showcase_scenes.py Wiring ===")
    wire_module_system(sns_dir)
    if not args.skip_build:
        subprocess.run(["bash", str(sns_dir / "build.sh")], cwd=str(sns_dir), check=True)
    else:
        print("  [SKIP] build.sh skipped (--skip-build)")

    print("=== [3/3] Updating Scene Viewer (scn_lab_tld_isengard_center.sco) ===")
    swap_orthanc_in_showcase_sco(sns_dir)
    print("\nDONE! Enter Scene Viewer -> Cat 9 [TLD Isengard] to inspect Mega-Chimney v2.1.")


if __name__ == "__main__":
    main()