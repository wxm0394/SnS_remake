#!/usr/bin/env python3
"""
Step 1 (v2 Punk Overhaul):
Build exposed-mechanics Steampunk / Dieselpunk 3D assets inspired directly by the user's
concept art and Barbed Wire's `a.mechs.brf` (`mech_2`, `war_mech_spider.1`, `tank_steed_1`):
  - K2-1: Half-Diesel-Locomotive Tractor-Wheel Skeletal Warhorse (1.20x oversized thickened
    cast-iron front skeleton w/ glowing eyes, serrated neck spine, exposed leg/neck hydraulic
    pistons & ribcage furnace; biological rear legs removed and replaced by a massive boxy
    `mech_2` diesel tractor engine trunk, front radiator grille, 4 vertical perforated
    smokestacks, 2 rear exhausts, & TWIN WIDE SPIKED TRACTOR DRIVE WHEELS!).
  - K3-1 & K3-2: Oversized thickened cast-iron skeletal clockwork steeds grafted with
    Barbed Wire `tank_steed_1` mechanical joints, external leg/neck hydraulic rams, dorsal
    spine gears, exposed ribcage furnace & `mech_2` boiler pack!
  - K1-1 & K1-2: Sanctified Silver & Brass Steam-Mech Crusaders combining `tank_steed_1`
    mechanical leg joints, gothic plate barding, external hydraulic drive rods, & `mech_2`
    armored steam boiler trunks with organ-pipe exhaust stacks!
"""
import math
import os
import pathlib
import shutil
import struct
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, "/home/wxm/Downloads")
import blender_warband_sco as bws
from hd_gear_helper import build_hd_gear_cluster_raw

GAME_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game")
MODS_DIR = GAME_DIR / "Modules"
LAB_DIR = MODS_DIR / "SnS_remake"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(LAB_DIR / "tools"))
from pack_innsmouth_gear import build_brf, pack_tag, scan_brf_file
from k4_upgrade_assets import build_static_mesh_raw, make_mat_raw, make_tex_raw


def save_dds(im: Image.Image, dst_path: pathlib.Path):
    tmp_png = str(dst_path) + ".tmp.png"
    im.save(tmp_png, "PNG")
    subprocess.run(
        ["convert", tmp_png, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=6", str(dst_path)],
        check=True,
    )
    if os.path.exists(tmp_png):
        os.remove(tmp_png)


def make_industrial_atlas_dds(dst_path: pathlib.Path, mode="brass_iron"):
    """
    512x512 4-band procedural industrial texture atlas:
      v in [0.00, 0.25]: Dark weathered cast-iron / charcoal steel with rivet seams & soot
      v in [0.25, 0.50]: Weathered antique brass / copper pistons, gears & pipes
      v in [0.50, 0.75]: Brushed steel / mahogany / crimson-rust armor plate (by mode)
      v in [0.75, 1.00]: Emissive core (fiery orange furnace / holy gold-white / electric blue)
    """
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (36, 38, 42))
    px = im.load()
    for y in range(H):
        v = y / float(H)
        for x in range(W):
            n = ((x * 37 + y * 91) ^ (x * 13 - y * 29)) & 31
            d = (n - 16) * 0.75
            stripe = math.sin(x * 0.14) * 9.0
            if v < 0.25:
                # Band 0: Dark heavy cast-iron / soot gunmetal
                r = int(max(14, min(255, 42 + d + stripe * 0.4)))
                g = int(max(14, min(255, 44 + d + stripe * 0.4)))
                b = int(max(16, min(255, 48 + d + stripe * 0.4)))
            elif v < 0.50:
                # Band 1: Weathered oil-stained copper/brass pistons & gears
                r = int(max(35, min(255, 162 + d + stripe)))
                g = int(max(25, min(255, 114 + d + stripe * 0.75)))
                b = int(max(12, min(255, 54 + d + stripe * 0.4)))
            elif v < 0.75:
                if mode == "mahogany_brass":
                    grain = math.sin(y * 0.45 + math.sin(x * 0.05) * 4.0) * 14.0
                    r = int(max(25, min(255, 112 + grain + d * 0.4)))
                    g = int(max(12, min(255, 48 + grain * 0.5 + d * 0.3)))
                    b = int(max(8, min(255, 28 + grain * 0.3 + d * 0.2)))
                elif mode == "crimson_diesel":
                    # Dark rusted crimson-iron & gunmetal steel
                    r = int(max(28, min(255, 92 + d + stripe * 0.5)))
                    g = int(max(20, min(255, 54 + d * 0.5)))
                    b = int(max(20, min(255, 48 + d * 0.5)))
                else:
                    # Brushed sanctified silver / mithril steel
                    r = int(max(70, min(255, 168 + d + stripe * 0.6)))
                    g = int(max(75, min(255, 174 + d + stripe * 0.6)))
                    b = int(max(85, min(255, 188 + d + stripe * 0.6)))
            else:
                pulse = math.sin(x * 0.09) * math.cos(y * 0.09) * 24.0
                if mode == "tesla_blue":
                    r = int(max(20, min(255, 55 + pulse)))
                    g = int(max(140, min(255, 205 + pulse)))
                    b = int(max(220, min(255, 255)))
                elif mode == "holy_gold":
                    r = int(max(200, min(255, 248)))
                    g = int(max(180, min(255, 224 + pulse * 0.5)))
                    b = int(max(120, min(255, 165 + pulse)))
                else:
                    # Blazing furnace orange-amber glow
                    r = int(max(200, min(255, 248)))
                    g = int(max(85, min(255, 132 + pulse)))
                    b = int(max(15, min(255, 32)))
            px[x, y] = (r, g, b)

    draw = ImageDraw.Draw(im)
    for ry in (18, 52, 88, 118, 148, 208, 242):
        for rx in range(18, W, 36):
            draw.ellipse((rx - 4, ry - 4, rx + 4, ry + 4), fill=(22, 24, 28), outline=(115, 118, 124))
    save_dds(im, dst_path)


def wash_dds_texture(src_dds: pathlib.Path, dst_dds: pathlib.Path, mode: str):
    tmp_png = str(dst_dds) + ".src.png"
    subprocess.run(["convert", str(src_dds), tmp_png], check=True)
    im = Image.open(tmp_png).convert("RGB")
    os.remove(tmp_png)
    px = im.load()
    W, H = im.size
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if mode == "dark_cast_iron_bone":
                # Turn white bone into heavy dark soot-blackened cast iron w/ bronze-steel highlights
                nr = int(min(255, lum * 0.36 + 22))
                ng = int(min(255, lum * 0.35 + 22))
                nb = int(min(255, lum * 0.37 + 25))
                px[x, y] = (nr, ng, nb)
            elif mode == "clockwork_iron_brass":
                # Dark gunmetal iron & warm tarnished brass
                nr = int(min(255, lum * 0.48 + 26))
                ng = int(min(255, lum * 0.40 + 20))
                nb = int(min(255, lum * 0.30 + 16))
                px[x, y] = (nr, ng, nb)
            elif mode == "sanctified_silver_brass":
                sc_lum = lum * 0.52 + 22 if lum > 175 else lum * 0.68 + 20
                nr = int(min(255, sc_lum * 0.96))
                ng = int(min(255, sc_lum * 0.99))
                nb = int(min(255, sc_lum * 1.06 + 8))
                px[x, y] = (nr, ng, nb)
    save_dds(im, dst_dds)


class GeoBuilder:
    def __init__(self):
        self.pos = []
        self.vtx_pos = []
        self.vtx_col = []
        self.vtx_nor = []
        self.vtx_uv = []
        self.tris = []

    def _add_v(self, p, n, uv, col=0xFFFFFFFF):
        pi = len(self.pos)
        self.pos.append(p)
        vi = len(self.vtx_pos)
        self.vtx_pos.append(pi)
        self.vtx_col.append(col)
        self.vtx_nor.append(n)
        self.vtx_uv.append(uv)
        return vi

    def add_Map_uv(self, band: int, u: float, v_local: float):
        v0 = band * 0.25 + 0.02
        v1 = (band + 1) * 0.25 - 0.02
        return (u, v0 + (v1 - v0) * max(0.0, min(1.0, v_local)))

    def add_cylinder(self, p0, p1, r0, r1=None, segs=14, band=0, cap=True):
        if r1 is None:
            r1 = r0
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz) or 1e-6
        ax, ay, az = dx / ln, dy / ln, dz / ln
        if abs(ax) < 0.8:
            ux, uy, uz = 0.0, -az, ay
        else:
            ux, uy, uz = -az, 0.0, ax
        ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
        ux, uy, uz = ux / ul, uy / ul, uz / ul
        vx = ay * uz - az * uy
        vy = az * ux - ax * uz
        vz = ax * uy - ay * ux

        ring0, ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            nx = ca * ux + sa * vx
            ny = ca * uy + sa * vy
            nz = ca * uz + sa * vz
            q0 = (p0[0] + r0 * nx, p0[1] + r0 * ny, p0[2] + r0 * nz)
            q1 = (p1[0] + r1 * nx, p1[1] + r1 * ny, p1[2] + r1 * nz)
            u_coord = i / float(segs)
            ring0.append(self._add_v(q0, (nx, ny, nz), self.add_Map_uv(band, u_coord, 0.1)))
            ring1.append(self._add_v(q1, (nx, ny, nz), self.add_Map_uv(band, u_coord, 0.9)))

        for i in range(segs):
            ni = (i + 1) % segs
            self.tris.append((ring0[i], ring1[i], ring1[ni]))
            self.tris.append((ring0[i], ring1[ni], ring0[ni]))

        if cap:
            c0 = self._add_v(p0, (-ax, -ay, -az), self.add_Map_uv(band, 0.5, 0.5))
            c1 = self._add_v(p1, (ax, ay, az), self.add_Map_uv(band, 0.5, 0.5))
            for i in range(segs):
                ni = (i + 1) % segs
                self.tris.append((c0, ring0[ni], ring0[i]))
                self.tris.append((c1, ring1[i], ring1[ni]))

    def add_hydraulic_piston(self, p0, p1, r_outer=0.042, band_cyl=1, band_rod=2, band_joint=1):
        """Build a 3-part exposed hydraulic ram: ball-joint + brass outer cylinder + inner piston rod + end ball-joint."""
        mx = p0[0] * 0.42 + p1[0] * 0.58
        my = p0[1] * 0.42 + p1[1] * 0.58
        mz = p0[2] * 0.42 + p1[2] * 0.58
        # End joint hubs
        self.add_cylinder((p0[0] - 0.025, p0[1], p0[2]), (p0[0] + 0.025, p0[1], p0[2]), r_outer * 1.35, r_outer * 1.35, segs=10, band=band_joint)
        self.add_cylinder((p1[0] - 0.025, p1[1], p1[2]), (p1[0] + 0.025, p1[1], p1[2]), r_outer * 1.25, r_outer * 1.25, segs=10, band=band_joint)
        # Outer brass cylinder sleeve + collar
        self.add_cylinder(p0, (mx, my, mz), r_outer, r_outer, segs=12, band=band_cyl)
        cx = p0[0] * 0.48 + p1[0] * 0.52
        cy = p0[1] * 0.48 + p1[1] * 0.52
        cz = p0[2] * 0.48 + p1[2] * 0.52
        self.add_cylinder((cx, cy, cz), (mx, my, mz), r_outer * 1.22, r_outer * 1.22, segs=12, band=0)
        # Inner steel piston rod
        self.add_cylinder((mx, my, mz), p1, r_outer * 0.56, r_outer * 0.56, segs=10, band=band_rod)

    def add_gear_x(self, cx, cy, cz, r_in, r_out, width, teeth=12, band=1):
        segs = teeth * 2
        x0, x1 = cx - width * 0.5, cx + width * 0.5
        r_ring0, r_ring1 = [], []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            r = r_out if (i % 2 == 0) else r_in
            py = cy + r * math.cos(ang)
            pz = cz + r * math.sin(ang)
            ny, nz = math.cos(ang), math.sin(ang)
            u = i / float(segs)
            r_ring0.append(self._add_v((x0, py, pz), (-0.4, ny * 0.9, nz * 0.9), self.add_Map_uv(band, u, 0.15)))
            r_ring1.append(self._add_v((x1, py, pz), (0.4, ny * 0.9, nz * 0.9), self.add_Map_uv(band, u, 0.85)))
        c0 = self._add_v((x0, cy, cz), (-1.0, 0.0, 0.0), self.add_Map_uv(band, 0.5, 0.5))
        c1 = self._add_v((x1, cy, cz), (1.0, 0.0, 0.0), self.add_Map_uv(band, 0.5, 0.5))
        for i in range(segs):
            ni = (i + 1) % segs
            self.tris.append((r_ring0[i], r_ring1[i], r_ring1[ni]))
            self.tris.append((r_ring0[i], r_ring1[ni], r_ring0[ni]))
            self.tris.append((c0, r_ring0[ni], r_ring0[i]))
            self.tris.append((c1, r_ring1[i], r_ring1[ni]))

    def add_spiked_tractor_wheel(self, cx, cy, cz, radius=0.52, width=0.25, num_spikes=16):
        """
        Build a massive, heavy dieselpunk spiked tractor wheel matching the user's concept art:
          - Wide dark iron/rubber tire tread + raised side rim flanges
          - 6 heavy cast-iron spokes & brass axle hub
          - 2 staggered rows of large conical iron spikes around the circumference
          - Arched riveted mudguard fender over top-front of the wheel
        """
        x0, x1 = cx - width * 0.5, cx + width * 0.5
        # Main wide wheel drum (Band 0 dark iron)
        self.add_cylinder((x0, cy, cz), (x1, cy, cz), radius, radius, segs=24, band=0)
        # Raised outer rim flanges & central brass hub (Band 1 brass)
        self.add_cylinder((x0 - 0.015, cy, cz), (x1 + 0.015, cy, cz), radius * 0.76, radius * 0.76, segs=20, band=1)
        self.add_cylinder((x0 - 0.035, cy, cz), (x1 + 0.035, cy, cz), radius * 0.28, radius * 0.28, segs=14, band=1)
        # 6 heavy radial spokes on outer face
        s_out = cx + (width * 0.52 if cx > 0 else -width * 0.52)
        for si in range(6):
            ang = 2.0 * math.pi * si / 6.0
            sy, sz = cy + radius * 0.74 * math.cos(ang), cz + radius * 0.74 * math.sin(ang)
            self.add_cylinder((s_out, cy, cz), (s_out, sy, sz), 0.036, 0.032, segs=8, band=1)
        # 2 staggered rows of heavy conical iron spikes + cross-cleat bars around the tread
        for i in range(num_spikes):
            ang = 2.0 * math.pi * i / num_spikes
            ca, sa = math.cos(ang), math.sin(ang)
            by, bz = cy + (radius - 0.01) * ca, cz + (radius - 0.01) * sa
            ty, tz = cy + (radius + 0.115) * ca, cz + (radius + 0.115) * sa
            # Cleat bar across tire width
            self.add_cylinder((x0 + 0.01, by, bz), (x1 - 0.01, by, bz), 0.028, 0.028, segs=6, band=0)
            # Twin conical spikes per cleat
            for sx in (cx - width * 0.26, cx + width * 0.26):
                self.add_cylinder((sx, by, bz), (sx, ty, tz), 0.038, 0.004, segs=6, band=2)

    def add_box(self, xmin, xmax, ymin, ymax, zmin, zmax, band=0):
        faces = [
            ((1, 0, 0), [(xmax, ymin, zmin), (xmax, ymax, zmin), (xmax, ymax, zmax), (xmax, ymin, zmax)]),
            ((-1, 0, 0), [(xmin, ymax, zmin), (xmin, ymin, zmin), (xmin, ymin, zmax), (xmin, ymax, zmax)]),
            ((0, 1, 0), [(xmax, ymax, zmin), (xmin, ymax, zmin), (xmin, ymax, zmax), (xmax, ymax, zmax)]),
            ((0, -1, 0), [(xmin, ymin, zmin), (xmax, ymin, zmin), (xmax, ymin, zmax), (xmin, ymin, zmax)]),
            ((0, 0, 1), [(xmin, ymin, zmax), (xmax, ymin, zmax), (xmax, ymax, zmax), (xmin, ymax, zmax)]),
            ((0, 0, -1), [(xmin, ymax, zmin), (xmax, ymax, zmin), (xmax, ymin, zmin), (xmin, ymin, zmin)]),
        ]
        uvs = [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)]
        for n, pts in faces:
            vis = [self._add_v(pts[k], n, self.add_Map_uv(band, uvs[k][0], uvs[k][1])) for k in range(4)]
            self.tris.append((vis[0], vis[1], vis[2]))
            self.tris.append((vis[0], vis[2], vis[3]))

    def append_parsed_mesh(self, m, sx=1.0, sy=1.0, sz=1.0, dx=0.0, dy=0.0, dz=0.0, force_band=None):
        p_off = len(self.pos)
        v_off = len(self.vtx_pos)
        for x, y, z in m["pos"]:
            self.pos.append((x * sx + dx, y * sy + dy, z * sz + dz))
        for i in range(len(m["vtx_pos"])):
            self.vtx_pos.append(m["vtx_pos"][i] + p_off)
            self.vtx_col.append(m["vtx_col"][i])
            self.vtx_nor.append(m["vtx_nor"][i])
            u, v = m["vtx_uv"][i]
            if force_band is not None:
                u, v = self.add_Map_uv(force_band, u % 1.0, v % 1.0)
            self.vtx_uv.append((u, v))
        for a, b, c in m["tris"]:
            self.tris.append((a + v_off, b + v_off, c + v_off))

    def to_raw_mesh(self, name: str, mat_name: str, rigid_bone_idx=None, multi_bone_fn=None):
        if multi_bone_fn is not None:
            bone_map = {}
            for vi, (x, y, z) in enumerate(self.pos):
                for bidx, w in multi_bone_fn(x, y, z):
                    if w > 0.001:
                        bone_map.setdefault(bidx, []).append((vi, float(w)))
            parts = [
                pack_tag(name),
                struct.pack("<I", 0x20000),
                pack_tag(mat_name),
                struct.pack("<I", len(self.pos)),
                b"".join(struct.pack("<3f", x, y, z) for x, y, z in self.pos),
                struct.pack("<I", len(bone_map)),
            ]
            for bidx, pairs in sorted(bone_map.items()):
                parts.append(struct.pack("<2I", bidx, len(pairs)))
                parts.append(b"".join(struct.pack("<If", vi, w) for vi, w in pairs))
            parts.append(struct.pack("<I", 0))
            parts.append(struct.pack("<I", len(self.vtx_pos)))
            vbuf = bytearray(28 * len(self.vtx_pos))
            for i in range(len(self.vtx_pos)):
                nx, ny, nz = self.vtx_nor[i]
                u, v = self.vtx_uv[i]
                struct.pack_into("<iI3f2f", vbuf, i * 28, self.vtx_pos[i], self.vtx_col[i], nx, ny, nz, u, v)
            parts.append(bytes(vbuf))
            parts.append(struct.pack("<i", len(self.tris)))
            parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in self.tris))
            return b"".join(parts)
        if rigid_bone_idx is None:
            return build_static_mesh_raw(name, mat_name, self.pos, self.vtx_pos, self.vtx_col, self.vtx_nor, self.vtx_uv, self.tris)
        parts = [
            pack_tag(name),
            struct.pack("<I", 0x20000),
            pack_tag(mat_name),
            struct.pack("<I", len(self.pos)),
            b"".join(struct.pack("<3f", x, y, z) for x, y, z in self.pos),
            struct.pack("<I", 1),
            struct.pack("<2I", rigid_bone_idx, len(self.pos)),
            b"".join(struct.pack("<If", i, 1.0) for i in range(len(self.pos))),
            struct.pack("<I", 0),
            struct.pack("<I", len(self.vtx_pos)),
        ]
        vbuf = bytearray(28 * len(self.vtx_pos))
        for i in range(len(self.vtx_pos)):
            nx, ny, nz = self.vtx_nor[i]
            u, v = self.vtx_uv[i]
            struct.pack_into("<iI3f2f", vbuf, i * 28, self.vtx_pos[i], self.vtx_col[i], nx, ny, nz, u, v)
        parts.append(bytes(vbuf))
        parts.append(struct.pack("<i", len(self.tris)))
        parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in self.tris))
        return b"".join(parts)


def clone_raw_mesh_with_new_name_mat(raw: bytes, new_name: str, new_mat: str) -> bytes:
    r = bws._R(raw)
    _ = r.tag()
    mflags = r.u32()
    _ = r.tag()
    return pack_tag(new_name) + struct.pack("<I", mflags) + pack_tag(new_mat) + raw[r.o:]


def transform_and_inflate_rigged_horse_raw(
    raw: bytes,
    parsed_m: dict,
    new_name: str,
    new_mat: str,
    sx=1.0,
    sy=1.0,
    sz=1.0,
    inflate=0.0,
    cut_bones=None,
) -> bytes:
    """
    Scale a rigged skel_horse mesh (e.g. 1.18x larger bones), thicken/inflate every bone strut
    outward along its average vertex normal (`inflate` meters) so bones look chunky & heavy,
    and optionally strip all rear-leg/tail triangles (`cut_bones = set(range(18, 28))`)!
    """
    r = bws._R(raw)
    _ = r.tag()
    _ = r.u32()
    _ = r.tag()
    pos_cnt = r.u32()
    orig_pos = [struct.unpack_from("<3f", raw, r.o + i * 12) for i in range(pos_cnt)]
    r.skip(12 * pos_cnt)
    bcnt = r.u32()

    vtx_bone_weights = [{} for _ in range(pos_cnt)]
    kept_bones = []
    for _ in range(bcnt):
        bidx = r.u32()
        cnt = r.u32()
        pairs = []
        for _ in range(cnt):
            vi = r.u32()
            w = struct.unpack_from("<f", raw, r.o)[0]
            r.skip(4)
            if vi < pos_cnt:
                vtx_bone_weights[vi][bidx] = vtx_bone_weights[vi].get(bidx, 0.0) + w
            pairs.append((vi, w))
        if cut_bones and bidx in cut_bones:
            kept_bones.append((1, pairs))
        else:
            kept_bones.append((bidx, pairs))

    # Compute average outward normal per position index for bone thickening
    pos_nors = [[0.0, 0.0, 0.0] for _ in range(pos_cnt)]
    vtx_pos = parsed_m["vtx_pos"]
    vtx_nor = parsed_m["vtx_nor"]
    for vi, pi in enumerate(vtx_pos):
        if pi < pos_cnt:
            nx, ny, nz = vtx_nor[vi]
            pos_nors[pi][0] += nx
            pos_nors[pi][1] += ny
            pos_nors[pi][2] += nz

    new_pos = []
    for pi, (x, y, z) in enumerate(orig_pos):
        nx, ny, nz = pos_nors[pi]
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx, ny, nz = nx / nl, ny / nl, nz / nl
        new_pos.append((x * sx + nx * inflate, y * sy + ny * inflate, z * sz + nz * inflate))

    bad_pos = set()
    if cut_bones:
        for pi, bw in enumerate(vtx_bone_weights):
            cut_w = sum(w for b, w in bw.items() if b in cut_bones)
            # Also cut pelvis/rear-haunch bones behind Y < -0.22 so the rear trunk replaces it cleanly
            if cut_w > 0.35 or orig_pos[pi][1] < -0.26:
                bad_pos.add(pi)

    kept_tris = [
        (a, b, c)
        for (a, b, c) in parsed_m["tris"]
        if vtx_pos[a] not in bad_pos and vtx_pos[b] not in bad_pos and vtx_pos[c] not in bad_pos
    ]

    merged_bones = {}
    for bidx, pairs in kept_bones:
        lst = merged_bones.setdefault(bidx, {})
        for vi, w in pairs:
            lst[vi] = min(1.0, lst.get(vi, 0.0) + w)

    parts = [
        pack_tag(new_name),
        struct.pack("<I", 0x20000),
        pack_tag(new_mat),
        struct.pack("<I", pos_cnt),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in new_pos),
        struct.pack("<I", len(merged_bones)),
    ]
    for bidx, vmap in sorted(merged_bones.items()):
        parts.append(struct.pack("<2I", bidx, len(vmap)))
        parts.append(b"".join(struct.pack("<If", vi, w) for vi, w in sorted(vmap.items())))
    parts.append(struct.pack("<I", 0))
    parts.append(struct.pack("<I", len(vtx_pos)))
    vbuf = bytearray(28 * len(vtx_pos))
    for i in range(len(vtx_pos)):
        nx, ny, nz = parsed_m["vtx_nor"][i]
        u, v = parsed_m["vtx_uv"][i]
        struct.pack_into("<iI3f2f", vbuf, i * 28, vtx_pos[i], parsed_m["vtx_col"][i], nx, ny, nz, u, v)
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(kept_tris)))
    parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in kept_tris))
    return b"".join(parts)


def add_exposed_skeleton_punk_exoskeleton(gb: GeoBuilder, front_only=False, scale=1.18):
    """
    Add exposed hydraulic pistons, ball-joints, glowing eye sockets, serrated neck spine plates,
    exposed ribcage furnace core, hanging chain struts, and external gear linkages onto a skeletal steed
    (matching the user's concept art!).
    """
    # 1. Glowing Furnace Eye Sockets inside skull (Y ~ 1.12*scale, Z ~ 1.88*scale)
    for sx in (-1.0, 1.0):
        gb.add_cylinder(
            (sx * 0.075 * scale, 1.08 * scale, 1.88 * scale),
            (sx * 0.125 * scale, 1.10 * scale, 1.88 * scale),
            0.036, 0.028, segs=10, band=3,
        )
        # Jaw & Cheek hydraulic piston ram
        gb.add_hydraulic_piston(
            (sx * 0.11 * scale, 0.94 * scale, 1.82 * scale),
            (sx * 0.09 * scale, 1.22 * scale, 1.66 * scale),
            r_outer=0.026,
        )
    # 2. Serrated Cast-Iron Neck Spine Crest Plates (7 articulated dorsal teeth along neck)
    for ni in range(7):
        t = ni / 6.0
        ny = (0.42 + t * 0.56) * scale
        nz = (1.56 + t * 0.44) * scale
        gb.add_box(-0.028, 0.028, ny - 0.038, ny + 0.038, nz, nz + 0.095, band=0)
        gb.add_cylinder((-0.038, ny, nz + 0.02), (0.038, ny, nz + 0.02), 0.022, 0.022, segs=8, band=1)

    # 3. Exposed Dual Neck Hydraulic Rams & Copper Steam Conduits (left & right of neck)
    for sx in (-1.0, 1.0):
        gb.add_hydraulic_piston(
            (sx * 0.16 * scale, 0.36 * scale, 1.38 * scale),
            (sx * 0.13 * scale, 0.88 * scale, 1.78 * scale),
            r_outer=0.044,
        )
        gb.add_hydraulic_piston(
            (sx * 0.19 * scale, 0.22 * scale, 1.18 * scale),
            (sx * 0.15 * scale, 0.72 * scale, 1.62 * scale),
            r_outer=0.038,
        )

    # 4. Exposed Front Shoulder & Front-Leg Exoskeleton Hydraulic Rams + Brass Ball-Joint Hubs
    for sx in (-1.0, 1.0):
        # Massive shoulder gear & ball-joint hub
        gb.add_gear_x(sx * 0.24 * scale, 0.46 * scale, 1.14 * scale, 0.11, 0.15, 0.05, teeth=12, band=1)
        # Upper front leg hydraulic ram (shoulder -> knee)
        gb.add_hydraulic_piston(
            (sx * 0.24 * scale, 0.46 * scale, 1.14 * scale),
            (sx * 0.21 * scale, 0.50 * scale, 0.58 * scale),
            r_outer=0.045,
        )
        # Knee brass joint hub
        gb.add_cylinder(
            (sx * 0.15 * scale, 0.50 * scale, 0.56 * scale),
            (sx * 0.26 * scale, 0.50 * scale, 0.56 * scale),
            0.058, 0.058, segs=12, band=1,
        )
        # Lower front leg hydraulic strut (knee -> fetlock/hoof)
        gb.add_hydraulic_piston(
            (sx * 0.21 * scale, 0.50 * scale, 0.56 * scale),
            (sx * 0.19 * scale, 0.54 * scale, 0.14 * scale),
            r_outer=0.036,
        )

    # 5. Glowing Ribcage Furnace Boiler & External Ribcage Piston Braces
    gb.add_cylinder((0.0, -0.14 * scale, 1.24 * scale), (0.0, 0.48 * scale, 1.24 * scale), 0.145 * scale, 0.135 * scale, segs=16, band=3)
    gb.add_cylinder((0.0, -0.18 * scale, 1.24 * scale), (0.0, 0.52 * scale, 1.24 * scale), 0.158 * scale, 0.148 * scale, segs=8, band=0, cap=False)
    for sx in (-1.0, 1.0):
        # Diagonal ribcage hydraulic cross-piston (exactly like the concept art!)
        gb.add_hydraulic_piston(
            (sx * 0.25 * scale, 0.42 * scale, 1.05 * scale),
            (sx * 0.27 * scale, -0.08 * scale, 1.36 * scale),
            r_outer=0.044,
        )
        gb.add_gear_x(sx * 0.24 * scale, 0.02 * scale, 1.26 * scale, 0.13, 0.175, 0.045, teeth=14, band=1)

    if not front_only:
        # Rear leg hydraulic exoskeleton rams for 4-legged clockwork steeds (K3-1 & K3-2)
        for sx in (-1.0, 1.0):
            gb.add_gear_x(sx * 0.23 * scale, -0.58 * scale, 1.22 * scale, 0.12, 0.165, 0.045, teeth=12, band=1)
            gb.add_hydraulic_piston(
                (sx * 0.24 * scale, 0.02 * scale, 1.26 * scale),
                (sx * 0.23 * scale, -0.58 * scale, 1.22 * scale),
                r_outer=0.042,
            )
            gb.add_hydraulic_piston(
                (sx * 0.23 * scale, -0.58 * scale, 1.18 * scale),
                (sx * 0.20 * scale, -0.78 * scale, 0.58 * scale),
                r_outer=0.042,
            )
            gb.add_hydraulic_piston(
                (sx * 0.20 * scale, -0.78 * scale, 0.56 * scale),
                (sx * 0.18 * scale, -0.74 * scale, 0.14 * scale),
                r_outer=0.034,
            )


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(RES_DIR, exist_ok=True)

    print("1. Generating Step 1 (v2 Punk Overhaul) DDS textures...")
    make_industrial_atlas_dds(TEX_DIR / "step1_holy_steam_atlas.dds", mode="holy_gold")
    make_industrial_atlas_dds(TEX_DIR / "step1_tesla_blue_atlas.dds", mode="tesla_blue")
    make_industrial_atlas_dds(TEX_DIR / "step1_mahogany_musicbox_atlas.dds", mode="mahogany_brass")
    make_industrial_atlas_dds(TEX_DIR / "step1_crimson_diesel_atlas.dds", mode="crimson_diesel")
    make_industrial_atlas_dds(TEX_DIR / "step1_clockwork_west_atlas.dds", mode="brass_iron")

    # K2 Armored-Train Weathered Industrial Grey Exhaust Pipe texture & Weathered Iron-Rust HD Gear texture
    def make_k2_pipe_grey_dds(dst_path: pathlib.Path):
        W, H = 512, 512
        im = Image.new("RGB", (W, H), (118, 122, 126))
        px = im.load()
        for y in range(H):
            v = y / float(H)  # v=0 bottom, v=1 top exhaust lip (or mapped via band=0..1)
            # Subtle brushed steel streaks + gentle soot darkening near upper lip
            soot = max(0.0, (v - 0.65) / 0.35) * 28.0
            for x in range(W):
                n = ((x * 37 + y * 91) ^ (x * 13 - y * 29)) & 31
                d = (n - 16) * 0.65
                seam = -14.0 if (y in (128, 129, 256, 257, 384, 385)) else 0.0
                grain = math.sin(x * 0.22) * 5.0
                base = 122.0 + d + grain + seam - soot
                r = int(max(45, min(195, base + 2)))
                g = int(max(45, min(195, base + 3)))
                b = int(max(48, min(200, base + 6)))
                px[x, y] = (r, g, b)
        save_dds(im, dst_path)

    def make_k2_diesel_gear_rust_dds(dst_path: pathlib.Path):
        # Derive K2 weathered armored-train dark steel-grey + subtle oxidized rust gear from sp_hd_gear_16.dds
        src_dds = TEX_DIR / "sp_hd_gear_16.dds"
        tmp_p = str(dst_path) + ".src.png"
        subprocess.run(["convert", str(src_dds), tmp_p], check=True)
        im = Image.open(tmp_p).convert("RGB")
        os.remove(tmp_p)
        px = im.load()
        W, H = im.size
        for y in range(H):
            for x in range(W):
                r, g, b = px[x, y]
                lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                # Shift yellow-bronze -> dark battleship grey-iron (RGB ~ 42..118) with subtle rust warmth
                n = ((x * 29 + y * 67) ^ (x * 11 + y * 19)) & 31
                rust = 0.22 if n > 23 else 0.0
                base = 0.10 + (lum ** 1.15) * 0.34
                nr = int(max(18, min(165, (base * 1.00 * (1.0 - rust) + 0.34 * rust) * 255.0)))
                ng = int(max(18, min(165, (base * 0.96 * (1.0 - rust) + 0.20 * rust) * 255.0)))
                nb = int(max(18, min(165, (base * 0.92 * (1.0 - rust) + 0.13 * rust) * 255.0)))
                px[x, y] = (nr, ng, nb)
        save_dds(im, dst_path)

    make_k2_pipe_grey_dds(TEX_DIR / "k2_diesel_pipe_grey.dds")
    make_k2_diesel_gear_rust_dds(TEX_DIR / "k2_diesel_gear_rust.dds")

    wov_tex = MODS_DIR / "World of Vasnar/Textures"
    pc_tex = MODS_DIR / "Paradigm Chronomancer/Textures"
    awoiaf_tex = MODS_DIR / "A World of Ice and Fire/Textures"
    bw_tex = MODS_DIR / "Barbed Wire/Textures"

    wash_dds_texture(awoiaf_tex / "barf_horse_skeleton.dds", TEX_DIR / "step1_dark_iron_skel_horse.dds", "dark_cast_iron_bone")
    wash_dds_texture(awoiaf_tex / "barf_horse_skeleton.dds", TEX_DIR / "step1_clockwork_skel_horse.dds", "clockwork_iron_brass")
    wash_dds_texture(LAB_DIR / "Textures/WPlatedCharger6.dds", TEX_DIR / "step1_inq_silver_barding.dds", "sanctified_silver_brass")
    wash_dds_texture(wov_tex / "horse4a.dds", TEX_DIR / "step1_solomon_paladin_horse.dds", "sanctified_silver_brass")
    wash_dds_texture(wov_tex / "xenoargh_byzantine_flamethrower.dds", TEX_DIR / "step1_holy_flamer.dds", "sanctified_silver_brass")
    wash_dds_texture(LAB_DIR / "Textures/roks.dds", TEX_DIR / "step1_holy_roks_pack.dds", "sanctified_silver_brass")
    wash_dds_texture(bw_tex / "mech_2.dds", TEX_DIR / "step1_holy_mech2.dds", "sanctified_silver_brass")

    for src_dir, fn, dst_fn in [
        (wov_tex, "holy_bible.dds", "step1_holy_bible.dds"),
        (wov_tex, "mackie_swordcane_blade.dds", "step1_swordcane_blade.dds"),
        (wov_tex, "mackie_swordcane_scabbard.dds", "step1_swordcane_scabbard.dds"),
        (pc_tex, "weapons_roma.dds", "step1_pc_mechwarg.dds"),
        (pc_tex, "mechanical_bear.dds", "step1_pc_mechwolf.dds"),
        (bw_tex, "sheet_metal_2.dds", "step1_bw_mech_spider.dds"),
        (bw_tex, "mech_2.dds", "step1_bw_mech2.dds"),
        (bw_tex, "spider5.dds", "step1_bw_spider5.dds"),
        (bw_tex, "automaton4.dds", "step1_bw_automaton4.dds"),
    ]:
        shutil.copy2(src_dir / fn, TEX_DIR / dst_fn)

    tex_entries = []
    mat_entries = []
    mesh_entries = []

    def reg_tex_mat(tname, shader="specular_shader"):
        tex_entries.append((tname, make_tex_raw(tname + ".dds")))
        mat_entries.append((tname, make_mat_raw(tname, 0, shader, tname)))

    for tn in [
        "step1_holy_steam_atlas",
        "step1_tesla_blue_atlas",
        "step1_mahogany_musicbox_atlas",
        "step1_crimson_diesel_atlas",
        "step1_clockwork_west_atlas",
        "step1_holy_flamer",
        "step1_holy_bible",
        "step1_swordcane_blade",
        "step1_swordcane_scabbard",
    ]:
        reg_tex_mat(tn, "specular_shader")

    for tn in [
        "step1_dark_iron_skel_horse",
        "step1_clockwork_skel_horse",
        "step1_inq_silver_barding",
        "step1_solomon_paladin_horse",
        "step1_holy_roks_pack",
        "step1_pc_mechwarg",
        "step1_pc_mechwolf",
        "step1_bw_mech_spider",
        "step1_bw_mech2",
        "step1_holy_mech2",
        "step1_bw_spider5",
        "step1_bw_automaton4",
        "step1_holy_steam_atlas_skin",
        "step1_tesla_blue_atlas_skin",
        "step1_crimson_diesel_atlas_skin",
        "step1_clockwork_west_atlas_skin",
    ]:
        base_tex = tn[:-5] if tn.endswith("_skin") else tn
        if not tn.endswith("_skin"):
            tex_entries.append((tn, make_tex_raw(tn + ".dds")))
        mat_entries.append((tn, make_mat_raw(tn, 0, "specular_shader_skin", base_tex)))

    # Matte WWI Russian Armored-Train grey exhaust pipe & weathered iron-rust HD gear materials (shared with K2 half-diesel horse!)
    tex_entries.append(("k2_diesel_pipe_grey", make_tex_raw("k2_diesel_pipe_grey.dds")))
    mat_entries.append(("k2_diesel_pipe_grey_mat_skin", make_mat_raw("k2_diesel_pipe_grey_mat_skin", 0, "standart_shader_skin_nobump_nospec", "k2_diesel_pipe_grey", spec_coef=4.0, sr=0.14, sg=0.14, sb=0.15)))
    tex_entries.append(("k2_diesel_gear_rust", make_tex_raw("k2_diesel_gear_rust.dds")))
    mat_entries.append(("k2_diesel_gear_mat_skin", make_mat_raw("k2_diesel_gear_mat_skin", 0, "standart_shader_skin_nobump_nospec", "k2_diesel_gear_rust", spec_coef=3.0, sr=0.12, sg=0.11, sb=0.10)))

    print("2. Building Punk Overhaul 3D kitbashed meshes...")

    sc_bw_mech = scan_brf_file(str(MODS_DIR / "Barbed Wire/Resource/a.mechs.brf"), store_raw=True)
    ms_bw_mech, _, _ = bws.parse_brf(str(MODS_DIR / "Barbed Wire/Resource/a.mechs.brf"), wanted={"war_mech_spider.1", "war_mech_spider", "mech_spider", "mech_walker_upright.1"})
    sc_bw_anim = scan_brf_file(str(MODS_DIR / "Barbed Wire/Resource/a.animals.brf"), store_raw=True)
    sc_barf = scan_brf_file(str(MODS_DIR / "A World of Ice and Fire/Resource/barf_skeletal_horse.brf"), store_raw=True)
    ms_barf, _, _ = bws.parse_brf(str(MODS_DIR / "A World of Ice and Fire/Resource/barf_skeletal_horse.brf"), wanted={"barf_skeletal_horse"})

    # -------------------------------------------------------------------------
    # A. NEW K1 (SWADIA = INQUISITION STEAM-MECH CRUSADERS)
    # -------------------------------------------------------------------------
    # A1. k1_inq_steam_courser_t4: Barbed Wire `tank_steed_1` mechanical automaton steed + exposed leg hydraulic rams & rear boiler pack!
    mesh_entries.append((
        "k1_inq_steam_courser_t4",
        clone_raw_mesh_with_new_name_mat(
            sc_bw_anim["mesh"]["tank_steed_1"]["raw"],
            "k1_inq_steam_courser_t4",
            "step1_bw_automaton4",
        ),
    ))
    gb = GeoBuilder()
    # Add exposed hydraulic pistons on front & rear legs + rear twin-stack steam boiler (crude gears replaced by HD gear_16 in .2!)
    for sx in (-1.0, 1.0):
        gb.add_hydraulic_piston((sx * 0.32, 0.46, 1.18), (sx * 0.26, 0.50, 0.52), r_outer=0.042)
        gb.add_hydraulic_piston((sx * 0.34, 0.38, 1.24), (sx * 0.35, -0.48, 1.26), r_outer=0.046)
        gb.add_hydraulic_piston((sx * 0.34, -0.52, 1.20), (sx * 0.26, -0.74, 0.52), r_outer=0.042)
        # Tall brass steam smokestacks
        gb.add_cylinder((sx * 0.18, -0.58, 1.54), (sx * 0.22, -0.70, 2.16), 0.042, 0.054, segs=12, band=1)
    # Rear horizontal boiler & glowing firebox grate
    gb.add_cylinder((-0.30, -0.56, 1.54), (0.30, -0.56, 1.54), 0.16, 0.16, segs=16, band=2)
    gb.add_cylinder((0.0, -0.70, 1.54), (0.0, -0.76, 1.54), 0.09, 0.09, segs=12, band=3)
    mesh_entries.append(("k1_inq_steam_courser_t4.1", gb.to_raw_mesh("k1_inq_steam_courser_t4.1", "step1_holy_steam_atlas_skin", rigid_bone_idx=1)))
    mesh_entries.append((
        "k1_inq_steam_courser_t4.2",
        build_hd_gear_cluster_raw(
            "k1_inq_steam_courser_t4.2",
            "sp_hd_gear_16_mat_skin",
            [
                (-0.390,  0.46, 1.22, 0.165, 0.048,  0.0),
                ( 0.390,  0.46, 1.22, 0.165, 0.048, 11.2),
                (-0.405, -0.48, 1.26, 0.180, 0.050,  5.6),
                ( 0.405, -0.48, 1.26, 0.180, 0.050, 16.8),
            ],
            rigid_bone_idx=1,
        ),
    ))

    # A2. k1_inq_solomon_steam_destrier_t5: Heavy Crusade Barding + Barbed Wire `mech_2` Rear Steam-Engine Hull + Exposed Pistons & 4 Organ-Pipe Stacks!
    sc_wov_ch = scan_brf_file(str(MODS_DIR / "World of Vasnar/Resource/Innistrad_Church.brf"), store_raw=True)
    mesh_entries.append((
        "k1_inq_solomon_steam_destrier_t5",
        clone_raw_mesh_with_new_name_mat(
            sc_wov_ch["mesh"]["paladin_horse"]["raw"],
            "k1_inq_solomon_steam_destrier_t5",
            "step1_solomon_paladin_horse",
        ),
    ))
    gb_m2 = GeoBuilder()
    # Graft Barbed Wire's `war_mech_spider.1` (`mech_2` steam-mech engine hull) onto the rear haunches!
    gb_m2.append_parsed_mesh(ms_bw_mech["war_mech_spider.1"], sx=0.38, sy=0.32, sz=0.36, dx=0.0, dy=-0.62, dz=0.82)
    mesh_entries.append(("k1_inq_solomon_steam_destrier_t5.1", gb_m2.to_raw_mesh("k1_inq_solomon_steam_destrier_t5.1", "step1_holy_mech2", rigid_bone_idx=1)))

    gb = GeoBuilder()
    for sx in (-1.0, 1.0):
        # Exposed external hydraulic pistons outside armor barding (crude gears replaced by HD gear_16 in .3!)
        gb.add_hydraulic_piston((sx * 0.43, 0.38, 1.24), (sx * 0.43, -0.48, 1.26), r_outer=0.055)
        gb.add_hydraulic_piston((sx * 0.32, 0.48, 1.08), (sx * 0.26, 0.52, 0.44), r_outer=0.045)
        gb.add_hydraulic_piston((sx * 0.32, -0.58, 1.08), (sx * 0.26, -0.74, 0.44), r_outer=0.045)
        # Quad tall organ-pipe brass steam exhausts
        gb.add_cylinder((sx * 0.18, -0.62, 1.62), (sx * 0.22, -0.76, 2.26), 0.045, 0.058, segs=12, band=1)
        gb.add_cylinder((sx * 0.28, -0.74, 1.54), (sx * 0.32, -0.88, 2.12), 0.038, 0.048, segs=12, band=2)
    mesh_entries.append(("k1_inq_solomon_steam_destrier_t5.2", gb.to_raw_mesh("k1_inq_solomon_steam_destrier_t5.2", "step1_holy_steam_atlas_skin", rigid_bone_idx=1)))
    mesh_entries.append((
        "k1_inq_solomon_steam_destrier_t5.3",
        build_hd_gear_cluster_raw(
            "k1_inq_solomon_steam_destrier_t5.3",
            "sp_hd_gear_16_mat_skin",
            [
                (-0.44,  0.38, 1.24, 0.195, 0.060,  0.0),
                ( 0.44,  0.38, 1.24, 0.195, 0.060, 11.2),
                (-0.44, -0.48, 1.26, 0.225, 0.062,  5.6),
                ( 0.44, -0.48, 1.26, 0.225, 0.062, 16.8),
            ],
            rigid_bone_idx=1,
        ),
    ))

    # A3. k1_inq_steam_chainsaw_halberd (Chunky Exposed Steam Engine + HD gear_16 Flywheel Gears + Exhaust Stack + Serrated Chainsaw Blade)
    sc_k5 = scan_brf_file(str(RES_DIR / "k5_inquisition_gear_geo.brf"), store_raw=True)
    ms_inns, _, _ = bws.parse_brf(str(RES_DIR / "innsmouth_gear_geo.brf"), wanted={"inns_pc_necro_chain_saw2"})
    mesh_entries.append((
        "k1_inq_steam_chainsaw_halberd",
        clone_raw_mesh_with_new_name_mat(
            sc_k5["mesh"]["k5_rrr_halberd3"]["raw"],
            "k1_inq_steam_chainsaw_halberd",
            "k5_rrr_blunttex_stat",
        ),
    ))
    gb = GeoBuilder()
    gb.append_parsed_mesh(ms_inns["inns_pc_necro_chain_saw2"], sx=0.88, sy=0.82, sz=1.10, dx=0.05, dy=1.18, dz=0.0, force_band=2)
    gb.add_box(-0.075, 0.045, 0.42, 0.86, -0.055, 0.055, band=0)
    gb.add_cylinder((-0.055, 0.46, 0.0), (-0.055, 0.82, 0.0), 0.062, 0.062, segs=14, band=1)
    gb.add_cylinder((-0.055, 0.56, 0.0), (-0.055, 0.72, 0.0), 0.066, 0.066, segs=12, band=3, cap=False)
    gb.add_hydraulic_piston((-0.055, 0.64, 0.04), (0.04, 0.96, 0.04), r_outer=0.028)
    gb.add_cylinder((-0.06, 0.52, 0.03), (-0.16, 0.46, 0.08), 0.024, 0.034, segs=10, band=1)
    mesh_entries.append(("k1_inq_steam_chainsaw_halberd.1", gb.to_raw_mesh("k1_inq_steam_chainsaw_halberd.1", "step1_holy_steam_atlas")))
    mesh_entries.append((
        "k1_inq_steam_chainsaw_halberd.2",
        build_hd_gear_cluster_raw(
            "k1_inq_steam_chainsaw_halberd.2",
            "sp_hd_gear_16_mat",
            [
                ( 0.055, 0.96, 0.0, 0.130, 0.044,  0.0),
                (-0.055, 0.84, 0.0, 0.100, 0.040, 11.2),
            ],
            rigid_bone_idx=None,
        ),
    ))

    # A4. k1_inq_holy_phosphorus_flamer
    sc_wov_alc = scan_brf_file(str(MODS_DIR / "World of Vasnar/Resource/Innistrad_Alchemist.brf"), store_raw=True)
    mesh_entries.append((
        "k1_inq_holy_phosphorus_flamer",
        clone_raw_mesh_with_new_name_mat(
            sc_wov_alc["mesh"]["xenoargh_byzantine_flamethrower"]["raw"],
            "k1_inq_holy_phosphorus_flamer",
            "step1_holy_flamer",
        ),
    ))
    gb = GeoBuilder()
    gb.add_cylinder((0.0, 0.56, 0.02), (0.0, 0.76, 0.02), 0.048, 0.062, segs=8, band=1)
    gb.add_cylinder((0.0, 0.76, 0.02), (0.0, 0.83, 0.02), 0.035, 0.025, segs=8, band=3)
    gb.add_cylinder((-0.24, 0.05, -0.08), (-0.24, 0.52, -0.08), 0.075, 0.075, segs=16, band=2)
    gb.add_cylinder((-0.39, 0.05, -0.08), (-0.39, 0.52, -0.08), 0.075, 0.075, segs=16, band=2)
    gb.add_cylinder((-0.315, 0.52, -0.08), (-0.315, 0.60, -0.08), 0.045, 0.025, segs=12, band=1)
    gb.add_box(-0.33, -0.30, 0.16, 0.44, -0.01, 0.01, band=1)
    gb.add_box(-0.40, -0.23, 0.30, 0.35, -0.01, 0.01, band=1)
    mesh_entries.append(("k1_inq_holy_phosphorus_flamer.1", gb.to_raw_mesh("k1_inq_holy_phosphorus_flamer.1", "step1_holy_steam_atlas")))

    # A5. k1_inq_brass_censer_flail & Scripture Tome
    gb = GeoBuilder()
    gb.add_cylinder((0.0, -0.18, 0.0), (0.0, -0.14, 0.0), 0.028, 0.018, segs=10, band=1)
    gb.add_cylinder((0.0, -0.14, 0.0), (0.0, 0.32, 0.0), 0.018, 0.020, segs=12, band=0)
    gb.add_cylinder((0.0, 0.32, 0.0), (0.0, 0.37, 0.0), 0.038, 0.022, segs=12, band=1)
    for ci, cy in enumerate([0.39, 0.44, 0.49, 0.54]):
        rx = 0.018 if ci % 2 == 0 else 0.010
        rz = 0.010 if ci % 2 == 0 else 0.018
        gb.add_box(-rx, rx, cy - 0.028, cy + 0.028, -rz, rz, band=1)
    gb.add_cylinder((0.0, 0.56, 0.0), (0.0, 0.63, 0.0), 0.032, 0.105, segs=8, band=1)
    gb.add_cylinder((0.0, 0.63, 0.0), (0.0, 0.72, 0.0), 0.105, 0.115, segs=8, band=0)
    gb.add_cylinder((0.0, 0.72, 0.0), (0.0, 0.81, 0.0), 0.092, 0.092, segs=8, band=3)
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        px, pz = 0.106 * math.cos(ang), 0.106 * math.sin(ang)
        gb.add_cylinder((px, 0.71, pz), (px * 0.85, 0.83, pz * 0.85), 0.014, 0.012, segs=6, band=1)
    gb.add_cylinder((0.0, 0.81, 0.0), (0.0, 0.90, 0.0), 0.098, 0.025, segs=8, band=1)
    gb.add_box(-0.008, 0.008, 0.89, 0.98, -0.008, 0.008, band=1)
    gb.add_box(-0.032, 0.032, 0.93, 0.95, -0.008, 0.008, band=1)
    mesh_entries.append(("k1_inq_brass_censer_flail", gb.to_raw_mesh("k1_inq_brass_censer_flail", "step1_holy_steam_atlas")))

    ms_book, _, _ = bws.parse_brf(str(MODS_DIR / "World of Vasnar/Resource/Innistrad_Church.brf"), wanted={"holy_book"})
    gb_book = GeoBuilder()
    gb_book.append_parsed_mesh(ms_book["holy_book"], sx=1.65, sy=1.65, sz=1.65, dx=-0.28, dy=0.22, dz=0.04)
    mesh_entries.append(("k1_inq_brass_censer_flail.1", gb_book.to_raw_mesh("k1_inq_brass_censer_flail.1", "step1_holy_bible")))
    gb_book_solo = GeoBuilder()
    gb_book_solo.append_parsed_mesh(ms_book["holy_book"], sx=1.65, sy=1.65, sz=1.65, dx=0.0, dy=0.0, dz=0.0)
    mesh_entries.append(("k1_inq_scripture_tome", gb_book_solo.to_raw_mesh("k1_inq_scripture_tome", "step1_holy_bible")))

    # -------------------------------------------------------------------------
    # B. NEW K5 (RHODOK = ARKHAM-BALTIMORE GASLIGHT COLLEGIUM)
    # -------------------------------------------------------------------------
    sc_wov_wp = scan_brf_file(str(MODS_DIR / "World of Vasnar/Resource/Innistrad_Weapons.brf"), store_raw=True)
    mesh_entries.append((
        "k5_arkham_cane_sword_sheathed",
        clone_raw_mesh_with_new_name_mat(
            sc_wov_wp["mesh"]["mackie_swordcane_scabbard"]["raw"],
            "k5_arkham_cane_sword_sheathed",
            "step1_swordcane_scabbard",
        ),
    ))
    mesh_entries.append((
        "k5_arkham_cane_sword_sheathed.1",
        clone_raw_mesh_with_new_name_mat(
            sc_wov_wp["mesh"]["mackie_swordcane_scabbard.1"]["raw"],
            "k5_arkham_cane_sword_sheathed.1",
            "step1_swordcane_blade",
        ),
    ))
    mesh_entries.append((
        "k5_arkham_cane_sword_drawn",
        clone_raw_mesh_with_new_name_mat(
            sc_wov_wp["mesh"]["mackie_swordcane_blade"]["raw"],
            "k5_arkham_cane_sword_drawn",
            "step1_swordcane_blade",
        ),
    ))
    ms_scab, _, _ = bws.parse_brf(str(MODS_DIR / "World of Vasnar/Resource/Innistrad_Weapons.brf"), wanted={"mackie_swordcane_scabbard"})
    gb_scab = GeoBuilder()
    gb_scab.append_parsed_mesh(ms_scab["mackie_swordcane_scabbard"], sx=1.0, sy=1.0, sz=1.0, dx=0.14, dy=-0.05, dz=0.0)
    mesh_entries.append(("k5_arkham_cane_sword_drawn.1", gb_scab.to_raw_mesh("k5_arkham_cane_sword_drawn.1", "step1_swordcane_scabbard")))

    # B3. k5_arkham_clockwork_music_box (More exposed punk clockwork gears, external governor flywheel & acoustic horn)
    gb = GeoBuilder()
    gb.add_box(-0.14, 0.14, -0.10, 0.18, -0.06, 0.07, band=2)
    gb.add_box(-0.148, 0.148, -0.108, 0.188, -0.066, -0.045, band=1)
    gb.add_box(-0.148, 0.148, -0.108, 0.188, 0.055, 0.074, band=1)
    gb.add_box(-0.125, 0.125, -0.085, 0.165, 0.065, 0.076, band=0)
    gb.add_cylinder((-0.095, 0.05, 0.102), (0.095, 0.05, 0.102), 0.040, 0.040, segs=18, band=1)
    gb.add_box(-0.092, 0.092, -0.055, 0.005, 0.076, 0.095, band=0)
    gb.add_cylinder((-0.085, 0.05, 0.102), (0.085, 0.05, 0.102), 0.042, 0.042, segs=12, band=3, cap=False)
    # Big exposed external clockwork gears on both sides of the box!
    gb.add_gear_x(-0.155, 0.04, 0.04, 0.065, 0.092, 0.024, teeth=12, band=1)
    gb.add_gear_x(-0.155, 0.14, 0.08, 0.042, 0.062, 0.024, teeth=10, band=1)
    gb.add_gear_x(0.155, 0.08, 0.05, 0.055, 0.082, 0.024, teeth=12, band=1)
    gb.add_box(-0.14, 0.14, -0.125, -0.095, 0.07, 0.24, band=2)
    gb.add_box(-0.146, 0.146, -0.130, -0.092, 0.225, 0.248, band=1)
    gb.add_cylinder((0.14, -0.02, 0.01), (0.22, -0.02, 0.01), 0.014, 0.014, segs=10, band=1)
    gb.add_box(0.215, 0.235, -0.07, 0.03, -0.035, 0.055, band=1)
    gb.add_cylinder((0.0, 0.18, 0.02), (0.0, 0.26, 0.04), 0.035, 0.062, segs=14, band=1)
    gb.add_cylinder((0.0, 0.26, 0.04), (0.0, 0.36, 0.06), 0.062, 0.118, segs=16, band=1, cap=False)
    gb.add_cylinder((0.0, 0.25, 0.04), (0.0, 0.27, 0.04), 0.052, 0.052, segs=12, band=3)
    mesh_entries.append(("k5_arkham_clockwork_music_box", gb.to_raw_mesh("k5_arkham_clockwork_music_box", "step1_mahogany_musicbox_atlas")))

    # B4. k5_arkham_blue_tesla_rifle
    sc_swad = scan_brf_file(str(RES_DIR / "swadia_electro_mounts_geo.brf"), store_raw=True)
    mesh_entries.append((
        "k5_arkham_blue_tesla_rifle",
        clone_raw_mesh_with_new_name_mat(
            sc_swad["mesh"]["swad_metford_sniper"]["raw"],
            "k5_arkham_blue_tesla_rifle",
            "swad_metford_wood",
        ),
    ))
    gb = GeoBuilder()
    gb.add_cylinder((0.0, 0.08, 0.025), (0.0, 0.68, 0.025), 0.026, 0.024, segs=14, band=3)
    for ty in (0.14, 0.24, 0.34, 0.44, 0.54, 0.64, 0.74):
        gb.add_cylinder((0.0, ty - 0.012, 0.025), (0.0, ty + 0.012, 0.025), 0.042, 0.042, segs=14, band=1)
    gb.add_cylinder((0.0, 0.12, -0.038), (0.0, 0.44, -0.038), 0.032, 0.032, segs=12, band=3)
    gb.add_cylinder((0.0, 0.10, -0.038), (0.0, 0.14, -0.038), 0.038, 0.038, segs=12, band=1)
    gb.add_cylinder((0.0, 0.42, -0.038), (0.0, 0.46, -0.038), 0.038, 0.038, segs=12, band=1)
    mesh_entries.append(("k5_arkham_blue_tesla_rifle.1", gb.to_raw_mesh("k5_arkham_blue_tesla_rifle.1", "step1_tesla_blue_atlas")))

    # B5. k5_arkham_galvanic_scholar_coat
    sc_bw_sp = scan_brf_file(str(RES_DIR / "bw_steampunk_gear_geo.brf"), store_raw=True)
    for sub in ["bw_sp_entenaii_coat_2", "bw_sp_entenaii_coat_2.1", "bw_sp_entenaii_coat_2.2"]:
        if sub in sc_bw_sp["mesh"]:
            suf = "" if sub == "bw_sp_entenaii_coat_2" else sub[len("bw_sp_entenaii_coat_2"):]
            orig_mat = bws.parse_brf(str(RES_DIR / "bw_steampunk_gear_geo.brf"), wanted={sub})[0][sub]["mat"]
            mesh_entries.append((
                f"k5_arkham_galvanic_scholar_coat{suf}",
                clone_raw_mesh_with_new_name_mat(
                    sc_bw_sp["mesh"][sub]["raw"],
                    f"k5_arkham_galvanic_scholar_coat{suf}",
                    orig_mat,
                ),
            ))
    gb = GeoBuilder()
    gb.add_box(-0.18, 0.18, -0.25, -0.09, 1.06, 1.54, band=0)
    gb.add_box(-0.19, 0.19, -0.26, -0.08, 1.05, 1.11, band=1)
    gb.add_box(-0.19, 0.19, -0.26, -0.08, 1.49, 1.55, band=1)
    for lx in (-0.095, 0.095):
        gb.add_cylinder((lx, -0.25, 1.10), (lx, -0.25, 1.50), 0.068, 0.068, segs=16, band=3)
        gb.add_cylinder((lx, -0.25, 1.09), (lx, -0.25, 1.15), 0.074, 0.074, segs=16, band=1)
        gb.add_cylinder((lx, -0.25, 1.45), (lx, -0.25, 1.52), 0.074, 0.074, segs=16, band=1)
        gb.add_cylinder((lx, -0.25, 1.52), (lx, -0.25, 1.68), 0.025, 0.018, segs=10, band=1)
        gb.add_cylinder((lx, -0.25, 1.56), (lx, -0.25, 1.63), 0.042, 0.042, segs=12, band=2)
    gb.add_cylinder((-0.095, -0.25, 1.65), (0.095, -0.25, 1.65), 0.015, 0.015, segs=8, band=1)
    gb.add_cylinder((0.0, 0.0, 1.72), (0.0, 0.0, 1.84), 0.125, 0.115, segs=16, band=0)
    gb.add_cylinder((0.0, 0.0, 1.71), (0.0, 0.0, 1.73), 0.175, 0.175, segs=16, band=0)
    for gx in (-0.048, 0.048):
        gb.add_cylinder((gx, 0.10, 1.67), (gx, 0.145, 1.67), 0.034, 0.032, segs=14, band=1)
        gb.add_cylinder((gx, 0.142, 1.67), (gx, 0.150, 1.67), 0.026, 0.026, segs=14, band=3)
    mesh_entries.append(("k5_arkham_galvanic_scholar_coat.3", gb.to_raw_mesh("k5_arkham_galvanic_scholar_coat.3", "step1_tesla_blue_atlas_skin", rigid_bone_idx=7)))

    gb_gog = GeoBuilder()
    ms_gog, _, _ = bws.parse_brf(str(RES_DIR / "bw_steampunk_gear_geo.brf"), wanted={"bw_sp_goggles_1"})
    gb_gog.append_parsed_mesh(ms_gog["bw_sp_goggles_1"])
    mesh_entries.append(("k5_arkham_silver_halide_goggles", gb_gog.to_raw_mesh("k5_arkham_silver_halide_goggles", "bw_sp_sas_helm")))

    def clockwork_exo_bone_fn(x, y, z):
        if y > 0.85 and z > 1.55:
            return [(7, 1.0)]
        if y > 0.35 and z > 1.32:
            return [(5, 0.72), (3, 0.28)]
        if y > 0.25 and z < 1.18:
            if x < 0:
                return [(10, 0.65), (11, 0.35)] if z > 0.45 else [(11, 0.75), (12, 0.25)]
            else:
                return [(15, 0.65), (16, 0.35)] if z > 0.45 else [(16, 0.75), (17, 0.25)]
        if y < -0.35 and z < 1.18:
            if x < 0:
                return [(19, 0.65), (20, 0.35)] if z > 0.45 else [(20, 0.75), (21, 0.25)]
            else:
                return [(23, 0.65), (24, 0.35)] if z > 0.45 else [(24, 0.75), (25, 0.25)]
        if y < -0.30:
            return [(1, 0.82), (0, 0.18)]
        return [(2, 0.65), (3, 0.35)]

    def diesel_trunk_bone_fn(x, y, z):
        # Heavy diesel trunk physical inertia & vibration: blend pelvis (1), root heave (0), and tail-root pitch (26)
        if y > 0.85 and z > 1.55:
            return [(7, 1.0)]
        if y > 0.35 and z > 1.32:
            return [(5, 0.72), (3, 0.28)]
        if y > 0.25 and z < 1.18:
            if x < 0:
                return [(10, 0.65), (11, 0.35)] if z > 0.45 else [(11, 0.75), (12, 0.25)]
            else:
                return [(15, 0.65), (16, 0.35)] if z > 0.45 else [(16, 0.75), (17, 0.25)]
        if y >= -0.22:
            return [(2, 0.60), (3, 0.40)]
        # Spiked tractor wheels & lower axle: suspension bounce via bone 1 + upper suspension bones 19/23
        if z < 0.88 and y < -0.50:
            b_susp = 19 if x < 0 else 23
            return [(1, 0.84), (b_susp, 0.16)]
        # Heavy upper trunk & smokestacks: physical pitch/heave/vibration on gallop & sudden stops!
        w26 = min(0.22, max(0.04, (-y - 0.25) * 0.10 + max(0.0, z - 0.85) * 0.08))
        w0 = 0.20
        w1 = 1.0 - w0 - w26
        return [(1, w1), (0, w0), (26, w26)]

    # -------------------------------------------------------------------------
    # C. WEIRD WEST (K3 = OVERSIZED EXPOSED-PISTON CLOCKWORK SKELETON STEEDS)
    # -------------------------------------------------------------------------
    # C1. k3_clockwork_skel_steed_t3 (1.16x Oversized + Thickened Cast-Iron Bone Frame + Full Exposed Hydraulic Leg/Neck Pistons & Furnace Core!)
    mesh_entries.append((
        "k3_clockwork_skel_steed_t3",
        transform_and_inflate_rigged_horse_raw(
            sc_barf["mesh"]["barf_skeletal_horse"]["raw"],
            ms_barf["barf_skeletal_horse"],
            "k3_clockwork_skel_steed_t3",
            "step1_clockwork_skel_horse",
            sx=1.16, sy=1.16, sz=1.16, inflate=0.011,
        ),
    ))
    gb = GeoBuilder()
    add_exposed_skeleton_punk_exoskeleton(gb, front_only=False, scale=1.16)
    mesh_entries.append(("k3_clockwork_skel_steed_t3.1", gb.to_raw_mesh("k3_clockwork_skel_steed_t3.1", "step1_clockwork_west_atlas_skin", multi_bone_fn=clockwork_exo_bone_fn)))

    # C2. k3_chronomancer_mech_steed_t4 (1.20x Oversized Thickened Iron Frame + Exposed Hydraulic Exoskeleton + Barbed Wire `mech_2` Rear Boiler Trunk!)
    mesh_entries.append((
        "k3_chronomancer_mech_steed_t4",
        transform_and_inflate_rigged_horse_raw(
            sc_barf["mesh"]["barf_skeletal_horse"]["raw"],
            ms_barf["barf_skeletal_horse"],
            "k3_chronomancer_mech_steed_t4",
            "step1_dark_iron_skel_horse",
            sx=1.20, sy=1.20, sz=1.20, inflate=0.013,
        ),
    ))
    gb = GeoBuilder()
    add_exposed_skeleton_punk_exoskeleton(gb, front_only=False, scale=1.20)
    for sx in (-1.0, 1.0):
        # Twin perforated vertical smokestacks on rear boiler
        gb.add_cylinder((sx * 0.22, -0.58, 1.54), (sx * 0.26, -0.70, 2.25), 0.046, 0.056, segs=12, band=1)
    mesh_entries.append(("k3_chronomancer_mech_steed_t4.1", gb.to_raw_mesh("k3_chronomancer_mech_steed_t4.1", "step1_clockwork_west_atlas_skin", multi_bone_fn=clockwork_exo_bone_fn)))

    gb_m2_k3 = GeoBuilder()
    gb_m2_k3.append_parsed_mesh(ms_bw_mech["war_mech_spider.1"], sx=0.36, sy=0.30, sz=0.34, dx=0.0, dy=-0.68, dz=0.88)
    mesh_entries.append(("k3_chronomancer_mech_steed_t4.2", gb_m2_k3.to_raw_mesh("k3_chronomancer_mech_steed_t4.2", "step1_bw_mech2", multi_bone_fn=diesel_trunk_bone_fn)))

    # C3. Barbed Wire `war_mech_spider` (with `mech_2` hull) & Paradigm `mechwarg_ll_commander`
    sc_pc_rome = scan_brf_file(str(MODS_DIR / "Paradigm Chronomancer/Resource/OSP_RGCoTL_Rome.brf"), store_raw=True)
    mesh_entries.append((
        "k3_pc_mechwarg_ref",
        clone_raw_mesh_with_new_name_mat(
            sc_pc_rome["mesh"]["mechwarg_ll_commander"]["raw"],
            "k3_pc_mechwarg_ref",
            "step1_pc_mechwarg",
        ),
    ))
    mesh_entries.append((
        "k3_bw_mech_spider_ref",
        clone_raw_mesh_with_new_name_mat(
            sc_bw_mech["mesh"]["war_mech_spider"]["raw"],
            "k3_bw_mech_spider_ref",
            "step1_bw_spider5",
        ),
    ))
    mesh_entries.append((
        "k3_bw_mech_spider_ref.1",
        clone_raw_mesh_with_new_name_mat(
            sc_bw_mech["mesh"]["war_mech_spider.1"]["raw"],
            "k3_bw_mech_spider_ref.1",
            "step1_bw_mech2",
        ),
    ))

    # -------------------------------------------------------------------------
    # D. RED-DEATH WHITE GUARD (K2 = 1:1 CONCEPT-ART HALF-DIESEL TRACTOR-WHEEL SKELETAL WARHORSE)
    # -------------------------------------------------------------------------
    # .0: Front 1.20x Oversized & Thickened Dark Cast-Iron Skeletal Warhorse (rear legs/pelvis cut!)
    mesh_entries.append((
        "k2_vaeg_metz_diesel_bike_steed",
        transform_and_inflate_rigged_horse_raw(
            sc_barf["mesh"]["barf_skeletal_horse"]["raw"],
            ms_barf["barf_skeletal_horse"],
            "k2_vaeg_metz_diesel_bike_steed",
            "step1_dark_iron_skel_horse",
            sx=1.20, sy=1.20, sz=1.20, inflate=0.014,
            cut_bones=set(range(18, 28)),
        ),
    ))
    # .1: Barbed Wire `war_mech_spider.1` (`mech_2`) Heavy Riveted Diesel Engine Trunk behind the saddle!
    gb_trunk = GeoBuilder()
    gb_trunk.append_parsed_mesh(ms_bw_mech["war_mech_spider.1"], sx=0.52, sy=0.45, sz=0.48, dx=0.0, dy=-0.92, dz=0.48)
    mesh_entries.append(("k2_vaeg_metz_diesel_bike_steed.1", gb_trunk.to_raw_mesh("k2_vaeg_metz_diesel_bike_steed.1", "step1_bw_mech2", multi_bone_fn=diesel_trunk_bone_fn)))

    # .2: Full Exposed Front Hydraulic Exoskeleton + Boxy Radiator Grille + 4 Vertical Smokestacks + Twin Wide Spiked Tractor Wheels!
    gb = GeoBuilder()
    add_exposed_skeleton_punk_exoskeleton(gb, front_only=True, scale=1.20)

    # Heavy Iron Saddle Frame & Backrest Bar (Y = -0.25..0.15, Z = 1.38..1.68)
    gb.add_box(-0.24, 0.24, -0.26, 0.14, 1.36, 1.46, band=0)
    gb.add_cylinder((-0.24, -0.24, 1.44), (-0.24, -0.24, 1.72), 0.024, 0.024, segs=8, band=1)
    gb.add_cylinder((0.24, -0.24, 1.44), (0.24, -0.24, 1.72), 0.024, 0.024, segs=8, band=1)
    gb.add_cylinder((-0.24, -0.24, 1.72), (0.24, -0.24, 1.72), 0.024, 0.024, segs=8, band=1)

    # Bulky Cast-Iron Lower Engine Chassis & Front Louvered Radiator Grille Housing (Y = -1.55..-0.24, Z = 0.72..1.72)
    gb.add_box(-0.44, 0.44, -1.52, -0.24, 0.74, 1.62, band=0)
    # Front Radiator Grille Frame & Vertical Bars right behind saddle (Y = -0.26..-0.20, Z = 1.15..1.66)
    gb.add_box(-0.38, 0.38, -0.28, -0.20, 1.12, 1.68, band=2)
    for gx in (-0.30, -0.20, -0.10, 0.0, 0.10, 0.20, 0.30):
        gb.add_box(gx - 0.022, gx + 0.022, -0.21, -0.18, 1.16, 1.64, band=0)

    # Glowing Furnace Grates on Both Sides & Rear of the Trunk (just like the concept art!)
    gb.add_box(-0.46, 0.46, -1.42, -0.82, 1.05, 1.24, band=3)
    gb.add_box(-0.34, 0.34, -1.55, -1.50, 0.92, 1.18, band=3)

    for sx in (-1.0, 1.0):
        # Massive Diagonal Hydraulic Rams & Big Spur Gears connecting Ribcage to Rear Tractor Chassis
        gb.add_gear_x(sx * 0.38, -0.28, 1.22, 0.16, 0.22, 0.055, teeth=14, band=1)
        gb.add_hydraulic_piston((sx * 0.28, 0.08, 1.14), (sx * 0.42, -0.58, 0.84), r_outer=0.056)
        gb.add_hydraulic_piston((sx * 0.26, -0.14, 1.38), (sx * 0.42, -0.68, 1.12), r_outer=0.048)

        # Twin Vertical Perforated Smokestack Mufflers on each side (4 vertical stacks total!)
        for sy in (-0.68, -0.88):
            # L-bend exhaust header coming out of side of trunk
            gb.add_cylinder((sx * 0.44, sy, 1.18), (sx * 0.52, sy, 1.18), 0.048, 0.048, segs=10, band=0)
            # Perforated brass heat-shield sleeve
            gb.add_cylinder((sx * 0.52, sy, 1.15), (sx * 0.52, sy, 1.72), 0.058, 0.058, segs=12, band=1)
            # Tall soot-black vertical smokestack pipe + glowing ember throat
            gb.add_cylinder((sx * 0.52, sy, 1.72), (sx * 0.52, sy, 2.22), 0.046, 0.052, segs=12, band=0)
            gb.add_cylinder((sx * 0.52, sy, 2.20), (sx * 0.52, sy, 2.24), 0.042, 0.042, segs=10, band=3)

        # Rear-angled secondary exhaust pipe at back corner of trunk (Y = -1.46..-1.74)
        gb.add_cylinder((sx * 0.38, -1.42, 1.22), (sx * 0.42, -1.74, 1.44), 0.048, 0.054, segs=10, band=1)
        gb.add_cylinder((sx * 0.42, -1.72, 1.42), (sx * 0.42, -1.76, 1.45), 0.044, 0.044, segs=10, band=3)

        # Arched Riveted Mudguard Fender over each rear wheel
        for fi in range(8):
            a0 = 0.05 + (math.pi - 0.10) * (fi / 8.0)
            a1 = 0.05 + (math.pi - 0.10) * ((fi + 1) / 8.0)
            y0, z0 = -1.02 - 0.62 * math.cos(a0), 0.56 + 0.62 * math.sin(a0)
            y1, z1 = -1.02 - 0.62 * math.cos(a1), 0.56 + 0.62 * math.sin(a1)
            gb.add_cylinder((sx * 0.34, y0, z0), (sx * 0.64, y1, z1), 0.036, 0.036, segs=8, band=2)

        # MASSIVE WIDE SPIKED TRACTOR DRIVE WHEEL (left at X=-0.48, right at X=+0.48, Y=-1.02, Z=0.56, R=0.54)
        gb.add_spiked_tractor_wheel(sx * 0.48, -1.02, 0.56, radius=0.54, width=0.28, num_spikes=16)

    # Heavy Solid Rear Axle connecting the twin spiked tractor wheels
    gb.add_cylinder((-0.64, -1.02, 0.56), (0.64, -1.02, 0.56), 0.085, 0.085, segs=14, band=0)
    mesh_entries.append(("k2_vaeg_metz_diesel_bike_steed.2", gb.to_raw_mesh("k2_vaeg_metz_diesel_bike_steed.2", "step1_crimson_diesel_atlas_skin", multi_bone_fn=diesel_trunk_bone_fn)))

    # D2. k2_vaeg_diesel_generator_armor
    sc_vaeg = scan_brf_file(str(RES_DIR / "vaegir_whiteguard_geo.brf"), store_raw=True)
    mesh_entries.append((
        "k2_vaeg_diesel_generator_armor",
        clone_raw_mesh_with_new_name_mat(
            sc_vaeg["mesh"]["vaeg_unr_black_kozak"]["raw"],
            "k2_vaeg_diesel_generator_armor",
            "vaeg_unr_black_kozak",
        ),
    ))
    mesh_entries.append((
        "k2_vaeg_diesel_generator_armor.1",
        clone_raw_mesh_with_new_name_mat(
            sc_bw_sp["mesh"]["bw_sp_ashmaker_backpack"]["raw"],
            "k2_vaeg_diesel_generator_armor.1",
            "bw_sp_ash_flamethrower",
        ),
    ))
    # .2: Horizontal diesel drum & rear gauge cap (matte dark cast-iron + rusted iron, NO bright neon orange!)
    gb = GeoBuilder()
    gb.add_cylinder((-0.20, -0.24, 1.34), (0.20, -0.24, 1.34), 0.105, 0.105, segs=16, band=2)
    gb.add_cylinder((0.0, -0.32, 1.34), (0.0, -0.36, 1.34), 0.062, 0.062, segs=12, band=0)
    mesh_entries.append(("k2_vaeg_diesel_generator_armor.2", gb.to_raw_mesh("k2_vaeg_diesel_generator_armor.2", "step1_crimson_diesel_atlas_skin", rigid_bone_idx=7)))
    # .3: Twin tall vertical exhaust pipes behind cavalry diesel tank backpack -> clean matte industrial steel GREY!
    gb_pipe = GeoBuilder()
    gb_pipe.add_cylinder((-0.15, -0.26, 1.48), (-0.15, -0.30, 1.78), 0.032, 0.040, segs=12, band=0)
    gb_pipe.add_cylinder((0.15, -0.26, 1.48), (0.15, -0.30, 1.78), 0.032, 0.040, segs=12, band=0)
    mesh_entries.append(("k2_vaeg_diesel_generator_armor.3", gb_pipe.to_raw_mesh("k2_vaeg_diesel_generator_armor.3", "k2_diesel_pipe_grey_mat_skin", rigid_bone_idx=7)))
    # .4: Twin HD gear_16 side flywheels in weathered Russian armored-train dark iron-steel (NO bright yellow!)
    mesh_entries.append((
        "k2_vaeg_diesel_generator_armor.4",
        build_hd_gear_cluster_raw(
            "k2_vaeg_diesel_generator_armor.4",
            "k2_diesel_gear_mat_skin",
            [
                ( 0.22, -0.24, 1.34, 0.145, 0.045,  0.0),
                (-0.22, -0.24, 1.34, 0.120, 0.045, 11.2),
            ],
            rigid_bone_idx=7,
        ),
    ))

    build_brf(
        str(RES_DIR / "step1_kitbash_mat.brf"),
        [("texture", [r for _, r in tex_entries]), ("material", [r for _, r in mat_entries])],
    )
    build_brf(
        str(RES_DIR / "step1_kitbash_geo.brf"),
        [("mesh", [r for _, r in mesh_entries])],
    )
    print(f"3. Successfully built Punk Overhaul step1_kitbash_mat.brf ({len(tex_entries)} tex, {len(mat_entries)} mat) & step1_kitbash_geo.brf ({len(mesh_entries)} mesh parts).")


if __name__ == "__main__":
    main()
