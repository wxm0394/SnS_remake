from pathlib import Path
#!/usr/bin/env python3
"""
K4 Phase 2 Upgrade Asset Builder (v3):
  1. Heavy Whaling Harpoon Winch-Cannon (`k4_harpoon_cannon` + `.1` protruding barbed harpoon
     + `.2` 3D Rear Mechanical Winch w/ coiled cable drum, dual flanges, 12-tooth brass ratchet gear,
     crank arm & guide cable; rear barrel extended +20%!).
     Converted to `itp_type_crossbow` (`itcf_shoot_crossbow|itcf_carry_crossbow_back`) so bolts
     physically impale chests & shields using `corsair_harpoon` (`itp_type_bolts`, `ixmesh_flying_ammo`)!
     Firing emits a single crisp pressurized white steam/vapor burst (NO awkward water bubbles!).
  2. TLD Umbar Corsair Back-Carry Harpoon Bundle (`k4_umbar_harpoon_quiver` from TLD `corsair_harpoon_quiver`).
  3. Five Pure Nautical / Boilerplate / Cthulhu Non-Riot Shields (`k4_plank_buckler`,
     `k4_hull_plank_shield`, `k4_iron_bulwark_shield`, `k4_black_boiler_shield`, `k4_cthulhu_shield`).
"""

import math
import os
import struct
import subprocess
import sys

from PIL import Image, ImageDraw, ImageEnhance

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
MODS_DIR = os.path.join(GAME_DIR, "Modules")
LAB_DIR = os.path.join(MODS_DIR, "SnS_remake")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_acw_ports import pack_tag


def make_tex_raw(name, flags=0):
    return pack_tag(name) + struct.pack("<I", flags)


def make_mat_raw(name, flags, shader, da, db="none", bu="none", en="none", sp="none",
                 spec_coef=16.0, sr=0.6, sg=0.6, sb=0.6):
    tail16 = struct.pack("<4f", spec_coef, sr, sg, sb)
    return (
        pack_tag(name)
        + struct.pack("<I", flags)
        + pack_tag(shader)
        + pack_tag(da)
        + pack_tag(db)
        + pack_tag(bu)
        + pack_tag(en)
        + pack_tag(sp)
        + tail16
    )


def build_static_mesh_raw(name, mat_name, pos, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris):
    """Serialize a Warband static mesh (wb_fmt=True, tangent=False, flags=0x20000)."""
    parts = [
        pack_tag(name),
        struct.pack("<I", 0x20000),
        pack_tag(mat_name),
        struct.pack("<I", len(pos)),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in pos),
        struct.pack("<I", 0),  # bone_count
        struct.pack("<I", 0),  # extra_frames
        struct.pack("<I", len(vtx_pos)),
    ]
    vbuf = bytearray(28 * len(vtx_pos))
    for i in range(len(vtx_pos)):
        nx, ny, nz = vtx_nor[i]
        u, v = vtx_uv[i]
        struct.pack_into("<iI3f2f", vbuf, i * 28, vtx_pos[i], vtx_col[i], nx, ny, nz, u, v)
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(tris)))
    parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in tris))
    return b"".join(parts)


def transform_mesh_dict(m, sx=1.0, sy=1.0, sz=1.0, dx=0.0, dy=0.0, dz=0.0, rear_extend_factor=1.0):
    pos = []
    for x, y, z in m["pos"]:
        nx = x * sx + dx
        ny = y * sy + dy
        nz = z * sz + dz
        if rear_extend_factor != 1.0 and ny < 0.0:
            ny = ny * rear_extend_factor
        pos.append((nx, ny, nz))
    isx, isy, isz = 1.0 / sx, 1.0 / sy, 1.0 / sz
    vtx_nor = []
    for nx, ny, nz in m["vtx_nor"]:
        tx, ty, tz = nx * isx, ny * isy, nz * isz
        ln = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        vtx_nor.append((tx / ln, ty / ln, tz / ln))
    return pos, list(m["vtx_pos"]), list(m["vtx_col"]), vtx_nor, list(m["vtx_uv"]), list(m["tris"])


def create_winch_dds(dst_path):
    """
    Synthesize a 512x512 multi-band industrial winch atlas (DXT1 + mipmaps):
      - v in [0.00, 0.34]: Dark weathered cast-iron mounting plates & rivets
      - v in [0.34, 0.68]: Tarnished maritime brass flanges & ratchet gear teeth
      - v in [0.68, 1.00]: Braided tarred hemp / oiled steel whaling winch cable coils
    """
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (45, 48, 52))
    px = im.load()
    for y in range(H):
        v = y / float(H)
        for x in range(W):
            # Subtle brushed metal / weathered noise
            n = ((x * 37 + y * 91) ^ (x * 13 - y * 29)) & 31
            d = (n - 16) * 0.55
            if v < 0.34:
                # Dark cast iron plate
                r = int(max(18, min(255, 58 + d)))
                g = int(max(18, min(255, 62 + d)))
                b = int(max(20, min(255, 67 + d)))
            elif v < 0.68:
                # Weathered tarnished brass/bronze
                band = 8.0 * math.sin(x * 0.08 + y * 0.05)
                r = int(max(40, min(255, 148 + band + d)))
                g = int(max(30, min(255, 116 + band * 0.8 + d)))
                b = int(max(20, min(255, 62 + band * 0.5 + d)))
            else:
                # Braided dark steel/hemp whaling rope coils
                coil = math.sin(y * 0.55) * 26.0
                braid = math.sin((x + y * 1.4) * 0.35) * 14.0
                r = int(max(18, min(255, 84 + coil + braid + d * 0.5)))
                g = int(max(16, min(255, 74 + coil + braid + d * 0.5)))
                b = int(max(14, min(255, 58 + coil + braid + d * 0.5)))
            px[x, y] = (r, g, b)

    draw = ImageDraw.Draw(im)
    # Add dark seams & rivet dots on iron & brass bands
    for ry in (28, 86, 144):
        for rx in range(24, W, 48):
            draw.ellipse((rx - 5, ry - 5, rx + 5, ry + 5), fill=(32, 34, 38), outline=(92, 96, 102))
    for ry in (210, 270, 325):
        for rx in range(28, W, 56):
            draw.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=(95, 72, 36), outline=(196, 162, 96))

    tmp_png = dst_path + ".tmp.png"
    im.save(tmp_png)
    subprocess.run(
        ["magick", tmp_png, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=10", dst_path],
        check=True,
    )
    os.remove(tmp_png)


def build_mechanical_winch_mesh_raw(name, mat_name):
    """
    Build a crisp 3D Rear Mechanical Whaling Winch (`k4_harpoon_cannon.2`) mounted cleanly
    on the +20% extended rear section of `k4_harpoon_cannon` (barrel axis: x=-0.058, z=-0.0345,
    rear y=-0.78..-0.28). Includes:
      1. Twin cast-iron mounting brackets straddling the extended rear tube
      2. Coiled whaling cable drum (horizontal Z axis, ribbed grooves)
      3. Twin heavy beveled brass spool end-flanges
      4. 12-tooth brass ratchet gear wheel on +Z side
      5. Side crank arm + turned grip handle on +Z side
      6. Taut steel harpoon guide cable running from drum forward to front muzzle collar
    """
    pos, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris = [], [], [], [], [], []

    def add_quad(p0, p1, p2, p3, u0, v0, u1, v1):
        # Compute flat face normal
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / ln, ny / ln, nz / ln)
        bp = len(pos)
        pos.extend([p0, p1, p2, p3])
        bv = len(vtx_pos)
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for k in range(4):
            vtx_pos.append(bp + k)
            vtx_col.append(0xFFFFFFFF)
            vtx_nor.append(n)
            vtx_uv.append(uvs[k])
        tris.append((bv, bv + 1, bv + 2))
        tris.append((bv, bv + 2, bv + 3))

    def add_box(x0, x1, y0, y1, z0, z1, uv_band):
        v0, v1 = uv_band
        # 6 outward faces
        add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), 0.1, v0, 0.9, v1)  # +Z
        add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), 0.1, v0, 0.9, v1)  # -Z
        add_quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), 0.1, v0, 0.9, v1)  # +X
        add_quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), 0.1, v0, 0.9, v1)  # -X
        add_quad((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), 0.1, v0, 0.9, v1)  # +Y
        add_quad((x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1), 0.1, v0, 0.9, v1)  # -Y

    def add_cyl_z(cx, cy, z0, z1, r0, r1, segs, uv_band, cap0=True, cap1=True):
        v0, v1 = uv_band
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            p0 = (cx + r0 * c0, cy + r0 * s0, z0)
            p1 = (cx + r0 * c1, cy + r0 * s1, z0)
            p2 = (cx + r1 * c1, cy + r1 * s1, z1)
            p3 = (cx + r1 * c0, cy + r1 * s0, z1)
            add_quad(p0, p1, p2, p3, i / segs, v0, (i + 1) / segs, v1)
            if cap0 and r0 > 1e-4:
                pc = (cx, cy, z0)
                add_quad(pc, p1, p0, pc, 0.5, v0, 0.9, v1)
            if cap1 and r1 > 1e-4:
                pc = (cx, cy, z1)
                add_quad(pc, p3, p2, pc, 0.5, v0, 0.9, v1)

    def add_cyl_y(cx, cz, y0, y1, r, segs, uv_band):
        v0, v1 = uv_band
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            p0 = (cx + r * c0, y0, cz + r * s0)
            p1 = (cx + r * c0, y1, cz + r * s0)
            p2 = (cx + r * c1, y1, cz + r * s1)
            p3 = (cx + r * c1, y0, cz + r * s1)
            add_quad(p0, p1, p2, p3, i / segs, v0, (i + 1) / segs, v1)

    IRON = (0.04, 0.30)
    BRASS = (0.38, 0.64)
    ROPE = (0.72, 0.96)

    # Barrel rear centerline aligned coaxially with Warband crossbow bolt axis (X=0.000, Z=+0.021)
    # Previous (tx, tz) was (-0.058, -0.0345); shifted by (+0.058, +0.0555) so loaded Mesh 0 bolt
    # (`k4_t4_harpoon_bolt`) sits dead-center inside the barrel bore with ZERO offset!
    tx, tz = 0.000, 0.021
    wx, wy = -0.097, -0.54

    # 1. Rear brass reinforcing collar bands on the +20% extended tube
    add_cyl_y(tx, tz, -0.76, -0.71, 0.068, 16, BRASS)
    add_cyl_y(tx, tz, -0.40, -0.36, 0.058, 16, BRASS)

    # 2. Twin heavy cast-iron side mounting brackets connecting tube to winch axle
    add_box(-0.127, 0.028, -0.60, -0.48, tz - 0.095, tz - 0.078, IRON)
    add_box(-0.127, 0.028, -0.60, -0.48, tz + 0.078, tz + 0.095, IRON)

    # 3. Coiled whaling cable drum (ribbed across Z = tz - 0.068 .. tz + 0.068)
    n_coils = 6
    z_start, z_end = tz - 0.068, tz + 0.068
    dz_c = (z_end - z_start) / n_coils
    for c in range(n_coils):
        za = z_start + c * dz_c
        zm = za + dz_c * 0.5
        zb = za + dz_c
        add_cyl_z(wx, wy, za, zm, 0.054, 0.064, 16, ROPE, cap0=(c == 0), cap1=False)
        add_cyl_z(wx, wy, zm, zb, 0.064, 0.054, 16, ROPE, cap0=False, cap1=(c == n_coils - 1))

    # 4. Twin beveled brass spool flanges
    add_cyl_z(wx, wy, z_start - 0.014, z_start, 0.096, 0.096, 18, BRASS, cap0=True, cap1=True)
    add_cyl_z(wx, wy, z_end, z_end + 0.014, 0.096, 0.096, 18, BRASS, cap0=True, cap1=True)

    # 5. Central iron winch axle + 12-tooth brass ratchet gear wheel on +Z side
    add_cyl_z(wx, wy, tz - 0.112, tz + 0.118, 0.022, 0.022, 12, IRON, cap0=True, cap1=True)
    zg0, zg1 = tz + 0.095, tz + 0.112
    add_cyl_z(wx, wy, zg0, zg1, 0.070, 0.070, 18, BRASS, cap0=True, cap1=True)
    # 12 ratchet teeth around perimeter
    for t in range(12):
        ang = 2.0 * math.pi * t / 12.0
        a_l = ang - 0.11
        a_r = ang + 0.11
        r_in, r_out = 0.066, 0.090
        p0 = (wx + r_in * math.cos(a_l), wy + r_in * math.sin(a_l), zg0)
        p1 = (wx + r_out * math.cos(a_l), wy + r_out * math.sin(a_l), zg0)
        p2 = (wx + r_out * math.cos(a_r), wy + r_out * math.sin(a_r), zg0)
        p3 = (wx + r_in * math.cos(a_r), wy + r_in * math.sin(a_r), zg0)
        q0 = (p0[0], p0[1], zg1)
        q1 = (p1[0], p1[1], zg1)
        q2 = (p2[0], p2[1], zg1)
        q3 = (p3[0], p3[1], zg1)
        add_quad(p1, p2, q2, q1, 0.2, BRASS[0], 0.8, BRASS[1])
        add_quad(p0, p1, q1, q0, 0.2, BRASS[0], 0.8, BRASS[1])
        add_quad(p2, p3, q3, q2, 0.2, BRASS[0], 0.8, BRASS[1])
        add_quad(q0, q1, q2, q3, 0.2, BRASS[0], 0.8, BRASS[1])
        add_quad(p3, p2, p1, p0, 0.2, BRASS[0], 0.8, BRASS[1])

    # 6. Side crank arm + protruding cylindrical crank handle (+Z side)
    add_box(wx - 0.115, wx + 0.015, wy - 0.016, wy + 0.016, tz + 0.115, tz + 0.132, IRON)
    add_cyl_z(wx - 0.100, wy, tz + 0.130, tz + 0.205, 0.016, 0.018, 12, BRASS, cap0=True, cap1=True)

    # 7. Taut whaling steel guide cable running from winch drum forward to front muzzle collar
    add_cyl_y(tx - 0.068, tz, -0.50, 0.68, 0.008, 8, ROPE)
    # Front cable fairlead eyelet under muzzle
    add_box(tx - 0.088, tx - 0.042, 0.62, 0.69, tz - 0.022, tz + 0.022, BRASS)

    return build_static_mesh_raw(name, mat_name, pos, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris)


def ensure_dds_with_mipmaps(src_path, dst_path, comp="dxt1", tint_bronze=False):
    tmp_png = dst_path + ".tmp.png"
    subprocess.run(["magick", src_path, tmp_png], check=True)
    if tint_bronze:
        im = Image.open(tmp_png).convert("RGB")
        r, g, b = im.split()
        r = r.point(lambda p: min(255, int(p * 1.04)))
        g = g.point(lambda p: int(p * 0.94))
        b = b.point(lambda p: int(p * 0.80))
        im = Image.merge("RGB", (r, g, b))
        im = ImageEnhance.Contrast(im).enhance(1.12)
        im.save(tmp_png)
    im_check = Image.open(tmp_png)
    w, h = im_check.size
    nw = 1 << (w - 1).bit_length()
    nh = 1 << (h - 1).bit_length()
    cmd = ["magick", tmp_png]
    if (nw, nh) != (w, h):
        cmd += ["-resize", f"{nw}x{nh}!"]
    cmd += ["-define", f"dds:compression={comp}", "-define", "dds:mipmaps=12", dst_path]
    subprocess.run(cmd, check=True)
    if os.path.exists(tmp_png):
        os.remove(tmp_png)


def append_k4_upgrade_assets(tex_raws, mat_raws, mesh_raws, generated_lines, manifest_entries, lab_dir=LAB_DIR):
    tex_dir = os.path.join(lab_dir, "Textures")
    os.makedirs(tex_dir, exist_ok=True)

    # 1. Textures (all k4_-prefixed, mipmapped)
    tex_jobs = [
        ("k4_harpoon_cannon.dds", f"{MODS_DIR}/Barbed Wire/Textures/firearms_3.dds", "dxt1", True),
        ("k4_weapons_corsair.dds", f"{LAB_DIR}/Textures/corsair_sword.dds", "dxt5", False),
        ("k4_planks.dds", f"{MODS_DIR}/Barbed Wire/Textures/planks_copy.dds", "dxt1", False),
        ("k4_hull_shield_diff.dds", f"{MODS_DIR}/WSC_mistletoe/Textures/dicey_orc_shield_t2_diffuse.dds", "dxt1", False),
        ("k4_hull_shield_spec.dds", f"{MODS_DIR}/WSC_mistletoe/Textures/dicey_orc_shield_t2_spec.dds", "dxt1", False),
        ("k4_cd_shield_diff.dds", f"{LAB_DIR}/Textures/CD_infernal_shield_plain_DIFF.dds", "dxt1", False),
        ("k4_cd_shield_spec.dds", f"{LAB_DIR}/Textures/CD_infernal_shield_plain_SPEC.dds", "dxt1", False),
        ("k4_cd_black_diff.dds", f"{MODS_DIR}/WSC_mistletoe/Textures/CD_infernal_shield_black_DIFF.dds", "dxt1", False),
        ("k4_cd_black_spec.dds", f"{MODS_DIR}/WSC_mistletoe/Textures/CD_infernal_shield_paint_SPEC.dds", "dxt1", False),
        ("k4_cthulhu_diff.dds", f"{MODS_DIR}/World of Vasnar/Textures/xenoargh_cthlulu_shield.dds", "dxt1", False),
        ("k4_cthulhu_spec.dds", f"{MODS_DIR}/World of Vasnar/Textures/xenoargh_cthlulu_shield_specular.dds", "dxt1", False),
        ("k4_deck_arbalest_diff.dds", f"{MODS_DIR}/WSC_mistletoe/Textures/Dw_Ranged_Base.dds", "dxt1", False),
        ("k4_deck_arbalest_spec.dds", f"{MODS_DIR}/WSC_mistletoe/Textures/Dw_Ranged_Specular.dds", "dxt1", False),
    ]
    for dst_name, src_path, comp, tint in tex_jobs:
        assert os.path.exists(src_path), f"Missing source texture: {src_path}"
        ensure_dds_with_mipmaps(src_path, os.path.join(tex_dir, dst_name), comp=comp, tint_bronze=tint)
        tex_raws.append(make_tex_raw(dst_name, flags=0))

    create_winch_dds(os.path.join(tex_dir, "k4_winch.dds"))
    tex_raws.append(make_tex_raw("k4_winch.dds", flags=0))

    # 2. Materials (Linux OpenGL-safe, zero _skin or agent_shader)
    mat_raws.extend([
        make_mat_raw("k4_harpoon_cannon_mat", 32, "specular_shader", "k4_harpoon_cannon", sp="k4_harpoon_cannon", spec_coef=24.0, sr=0.65, sg=0.60, sb=0.50),
        make_mat_raw("k4_winch_mat", 32, "specular_shader", "k4_winch", sp="k4_winch", spec_coef=28.0, sr=0.72, sg=0.65, sb=0.52),
        make_mat_raw("k4_weapons_corsair_mat", 32, "iron_shader", "k4_weapons_corsair", spec_coef=32.0, sr=0.80, sg=0.80, sb=0.82),
        make_mat_raw("k4_planks_mat", 0, "standart_shader_nobump_nospec", "k4_planks", spec_coef=4.0, sr=0.1, sg=0.1, sb=0.1),
        make_mat_raw("k4_hull_shield_mat", 32, "specular_shader", "k4_hull_shield_diff", sp="k4_hull_shield_spec", spec_coef=14.0, sr=0.45, sg=0.45, sb=0.45),
        make_mat_raw("k4_cd_shield_mat", 32, "specular_shader", "k4_cd_shield_diff", sp="k4_cd_shield_spec", spec_coef=22.0, sr=0.60, sg=0.60, sb=0.62),
        make_mat_raw("k4_cd_black_mat", 32, "specular_shader", "k4_cd_black_diff", sp="k4_cd_black_spec", spec_coef=24.0, sr=0.62, sg=0.62, sb=0.65),
        make_mat_raw("k4_cthulhu_shield_mat", 32, "specular_shader", "k4_cthulhu_diff", sp="k4_cthulhu_spec", spec_coef=26.0, sr=0.68, sg=0.72, sb=0.72),
        make_mat_raw("k4_deck_arbalest_mat", 32, "specular_shader", "k4_deck_arbalest_diff", sp="k4_deck_arbalest_spec", spec_coef=22.0, sr=0.65, sg=0.60, sb=0.48),
    ])

    # 3. Parse source meshes & construct kitbashed / scaled geometries
    bw_ranged, _, _ = bws.parse_brf(f"{MODS_DIR}/Barbed Wire/Resource/a.items.ranged.brf", wanted={"rpg_1"})
    bw_melee, _, _ = bws.parse_brf(f"{MODS_DIR}/Barbed Wire/Resource/a.items.melee.brf", wanted={"plank_shield"})
    lab_umbar, _, _ = bws.parse_brf(f"{LAB_DIR}/Resource/umbar.brf", wanted={"corsair_harpoon", "corsair_pike"})
    lab_wsc, _, _ = bws.parse_brf(f"{LAB_DIR}/Resource/wsc_strongholds_geo.brf", wanted={"CD_infernal_shield_02"})
    wsc_cd, _, _ = bws.parse_brf(f"{MODS_DIR}/WSC_mistletoe/Resource/CD_items_01.brf", wanted={"CD_infernal_shield_01_black"})
    wsc_orc, _, _ = bws.parse_brf(f"{MODS_DIR}/WSC_mistletoe/Resource/dicey_orcs.brf", wanted={"dicey_orc_shield_t2_square_1"})
    wsc_dw, _, _ = bws.parse_brf(f"{MODS_DIR}/WSC_mistletoe/Resource/THDDwarfs.brf", wanted={"Dw_Ranged_Crossbow"})
    wov_str, _, _ = bws.parse_brf(f"{MODS_DIR}/World of Vasnar/Resource/Innistrad_stromkirk.brf", wanted={"xenoargh_cthulhu_shield"})
    tld_aaa, _, _ = bws.parse_brf(f"{MODS_DIR}/TLD/Resource/aaa_new_assets.brf", wanted={"corsair_harpoon_quiver"})

    def align_bolt_mesh(m, y_min_target, y_max_target, sxz=1.0, z_center=0.021):
        """Normalize a polearm/throwing weapon mesh onto Warband's crossbow bolt axis (X=0, Z=z_center, Y=[y0, y1])."""
        pts = m["pos"]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        cx = 0.5 * (min(xs) + max(xs))
        cz = 0.5 * (min(zs) + max(zs))
        ymin, ymax = min(ys), max(ys)
        sy = (y_max_target - y_min_target) / max(1e-5, ymax - ymin)
        dx = -cx * sxz
        dy = y_min_target - ymin * sy
        dz = z_center - cz * sxz
        return transform_mesh_dict(m, sx=sxz, sy=sy, sz=sxz, dx=dx, dy=dy, dz=dz)

    # 3a. Harpoon Winch-Cannon (barrel bore centered coaxially on Warband bolt axis X=0.000, Z=+0.021):
    #   Base tube (`rpg_1`) thickened (1.65, 1.04, 1.65) + rear extended +20% (rear_extend_factor=1.46)
    #   Note: static protruding harpoon submesh `.1` removed because Warband now renders loaded
    #   `k4_t4_harpoon_bolt` (Mesh 0) dynamically inside the bore when loaded & empties on fire!
    tube_data = transform_mesh_dict(
        bw_ranged["rpg_1"], sx=1.65, sy=1.04, sz=1.65, dx=0.113, dy=0.16, dz=0.0705, rear_extend_factor=1.46
    )
    mesh_raws.append(build_static_mesh_raw("k4_harpoon_cannon", "k4_harpoon_cannon_mat", *tube_data))

    # Submesh .1: 3D Rear Mechanical Winch (coiled drum, dual brass flanges, 12-tooth ratchet gear, crank & cable)
    mesh_raws.append(build_mechanical_winch_mesh_raw("k4_harpoon_cannon.1", "k4_winch_mat"))

    # T3-R Deck Arbalest
    mesh_raws.append(build_static_mesh_raw(
        "k4_deck_arbalest", "k4_deck_arbalest_mat",
        *transform_mesh_dict(wsc_dw["Dw_Ranged_Crossbow"], sx=1.0, sy=1.0, sz=1.0)
    ))

    # T4-R Heavy Bolt (`k4_t4_harpoon_bolt`) from Polearm (`corsair_pike` — heavy double-barbed iron whaling spear!)
    # Y=[+0.16, +1.18] (1.02m): rear nock strictly ahead of hand/stock (ZERO reload clipping), barbed head protrudes past muzzle!
    mesh_raws.append(build_static_mesh_raw(
        "k4_t4_harpoon_bolt", "k4_weapons_corsair_mat",
        *align_bolt_mesh(lab_umbar["corsair_pike"], y_min_target=0.16, y_max_target=1.18, sxz=1.05, z_center=0.021)
    ))

    # T3-R Light Bolt (`k4_t3_harpoon_bolt`) from Throwing weapon (`corsair_harpoon` — barbed throwing harpoon!)
    # Y=[+0.24, +0.92] (0.68m): fits both k4_deck_arbalest & mini_harpoon_launcher_orig with ZERO reload clipping!
    mesh_raws.append(build_static_mesh_raw(
        "k4_t3_harpoon_bolt", "k4_weapons_corsair_mat",
        *align_bolt_mesh(lab_umbar["corsair_harpoon"], y_min_target=0.24, y_max_target=0.92, sxz=1.10, z_center=0.021)
    ))

    # 3b. TLD Umbar Corsair Back-Carry Harpoon Bundles (`itcf_carry_quiver_back`)
    #   Full-size bundle for T4-R heavy harpoons & thrown harpoons; 0.82x compact bundle for T3-R light deck harpoons
    uq_data = transform_mesh_dict(tld_aaa["corsair_harpoon_quiver"], sx=1.0, sy=1.0, sz=1.0)
    mesh_raws.append(build_static_mesh_raw("k4_umbar_harpoon_quiver", "k4_weapons_corsair_mat", *uq_data))
    uq_light_data = transform_mesh_dict(tld_aaa["corsair_harpoon_quiver"], sx=0.92, sy=0.82, sz=0.92)
    mesh_raws.append(build_static_mesh_raw("k4_umbar_light_quiver", "k4_weapons_corsair_mat", *uq_light_data))

    # 3c. Five Pure Nautical / Boilerplate / Cthulhu Non-Riot Shields
    mesh_raws.append(build_static_mesh_raw(
        "k4_plank_buckler", "k4_planks_mat",
        *transform_mesh_dict(bw_melee["plank_shield"], sx=1.0, sy=1.0, sz=1.0)
    ))
    mesh_raws.append(build_static_mesh_raw(
        "k4_hull_plank_shield", "k4_hull_shield_mat",
        *transform_mesh_dict(wsc_orc["dicey_orc_shield_t2_square_1"], sx=0.86, sy=0.86, sz=0.86)
    ))
    mesh_raws.append(build_static_mesh_raw(
        "k4_iron_bulwark_shield", "k4_cd_shield_mat",
        *transform_mesh_dict(lab_wsc["CD_infernal_shield_02"], sx=0.95, sy=0.95, sz=0.95)
    ))
    mesh_raws.append(build_static_mesh_raw(
        "k4_black_boiler_shield", "k4_cd_black_mat",
        *transform_mesh_dict(wsc_cd["CD_infernal_shield_01_black"], sx=0.95, sy=0.95, sz=0.95)
    ))
    mesh_raws.append(build_static_mesh_raw(
        "k4_cthulhu_shield", "k4_cthulhu_shield_mat",
        *transform_mesh_dict(wov_str["xenoargh_cthulhu_shield"], sx=0.96, sy=0.96, sz=0.96)
    ))

    # 4. Item Tuple Definitions for K4_WHALER_GEAR_ITEMS
    # Crossbow-type Pneumatic Winch Harpoon Cannon: single crisp pressurized white steam/water-vapor cloud on fire!
    cannon_trig = (
        '[(ti_on_weapon_attack, ['
        '(play_sound, "snd_bw_steamburst"),'
        '(position_move_x, pos1, 18),'
        '(position_move_y, pos1, 72),'
        '(particle_system_burst, "psys_k4_harpoon_steam", pos1, 26),'
        '(particle_system_burst, "psys_k4_harpoon_vapor_jet", pos1, 20)'
        '])]'
    )

    light_speargun_trig = (
        '[(ti_on_weapon_attack, ['
        '(play_sound, "snd_bw_steamburst"),'
        '(position_move_x, pos1, 16),'
        '(position_move_y, pos1, 56),'
        '(particle_system_burst, "psys_k4_harpoon_vapor_jet", pos1, 14)'
        '])]'
    )

    new_items = [
        ("k4_wh_light_speargun", "[K4/WHALE] Light Pneumatic Deck Speargun",
         '[("mini_harpoon_launcher_orig", 0)]',
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 1650,
         "weight(4.2)|difficulty(8)|spd_rtng(37)|shoot_speed(72)|thrust_damage(48, pierce)|max_ammo(2)|accuracy(86)",
         "imodbits_none", light_speargun_trig, ["mini_harpoon_launcher_orig"]),
        ("k4_wh_deck_arbalest", "[K4/WHALE] Brass-Plated Whaler Deck Arbalest",
         '[("k4_deck_arbalest", 0)]',
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_bonus_against_shield",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 1950,
         "weight(4.6)|difficulty(8)|spd_rtng(33)|shoot_speed(76)|thrust_damage(55, pierce)|max_ammo(1)|accuracy(90)",
         "imodbits_none", None, ["k4_deck_arbalest"]),
        ("k4_wh_light_harpoon_bolts", "[K4/WHALE] Barbed Deck-Harpoon Bolts",
         '[("k4_t3_harpoon_bolt", 0), ("k4_t3_harpoon_bolt", ixmesh_flying_ammo), ("k4_umbar_light_quiver", ixmesh_carry), ("k4_umbar_light_quiver", ixmesh_inventory)]',
         "itp_type_bolts|itp_merchandise|itp_bonus_against_shield|itp_default_ammo",
         "itcf_carry_quiver_back", 480,
         "weight(2.0)|abundance(95)|weapon_length(68)|thrust_damage(8, pierce)|max_ammo(24)",
         "imodbits_none", None, ["k4_t3_harpoon_bolt", "k4_umbar_light_quiver"]),
        ("k4_wh_harpoon_cannon", "[K4/WHALE] Pneumatic Winch Whaling Harpoon Cannon",
         '[("k4_harpoon_cannon", 0)]',
         "itp_type_crossbow|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield|itp_extra_penetration",
         "itcf_shoot_crossbow|itcf_carry_crossbow_back", 3600,
         "weight(6.2)|difficulty(10)|spd_rtng(27)|shoot_speed(78)|thrust_damage(68, pierce)|max_ammo(1)|accuracy(92)",
         "imodbits_none", cannon_trig, ["k4_harpoon_cannon"]),
        ("k4_wh_harpoon_bolts", "[K4/WHALE] Heavy Barbed Whaling Harpoon Bolts",
         '[("k4_t4_harpoon_bolt", 0), ("k4_t4_harpoon_bolt", ixmesh_flying_ammo), ("k4_umbar_harpoon_quiver", ixmesh_carry), ("k4_umbar_harpoon_quiver", ixmesh_inventory)]',
         "itp_type_bolts|itp_merchandise|itp_can_penetrate_shield|itp_bonus_against_shield|itp_default_ammo",
         "itcf_carry_quiver_back", 720,
         "weight(2.6)|abundance(90)|weapon_length(105)|thrust_damage(10, pierce)|max_ammo(20)",
         "imodbits_none", None, ["k4_t4_harpoon_bolt", "k4_umbar_harpoon_quiver"]),
        ("k4_wh_plank_buckler", "[K4/WHALE] Tarred Hull-Plank Dock Buckler",
         '[("k4_plank_buckler", 0)]',
         "itp_type_shield|itp_merchandise|itp_wooden_parry",
         "itcf_carry_round_shield", 220,
         "weight(2.8)|abundance(85)|hit_points(340)|body_armor(12)|spd_rtng(96)|shield_width(46)|shield_height(46)",
         "imodbits_shield", None, ["k4_plank_buckler"]),
        ("k4_wh_hull_plank_shield", "[K4/WHALE] Iron-Strapped Ship-Hull Board Shield",
         '[("k4_hull_plank_shield", 0)]',
         "itp_type_shield|itp_merchandise|itp_wooden_parry",
         "itcf_carry_board_shield", 640,
         "weight(4.4)|abundance(70)|difficulty(3)|hit_points(520)|body_armor(18)|spd_rtng(90)|shield_width(54)|shield_height(56)",
         "imodbits_shield", None, ["k4_hull_plank_shield"]),
        ("k4_wh_iron_bulwark_shield", "[K4/WHALE] Notched Ironclad Whaler Bulwark",
         '[("k4_iron_bulwark_shield", 0)]',
         "itp_type_shield|itp_merchandise",
         "itcf_carry_board_shield", 1150,
         "weight(5.5)|abundance(50)|difficulty(4)|hit_points(640)|body_armor(22)|spd_rtng(86)|shield_width(58)|shield_height(62)",
         "imodbits_shield", None, ["k4_iron_bulwark_shield"]),
        ("k4_wh_black_boiler_shield", "[K4/WHALE] Blackened Riveted Boilerplate Shield",
         '[("k4_black_boiler_shield", 0)]',
         "itp_type_shield|itp_merchandise",
         "itcf_carry_board_shield", 1420,
         "weight(6.0)|abundance(40)|difficulty(4)|hit_points(700)|body_armor(24)|spd_rtng(84)|shield_width(58)|shield_height(64)",
         "imodbits_shield", None, ["k4_black_boiler_shield"]),
        ("k4_wh_cthulhu_shield", "[K4/WHALE] Abyssal Kraken-Iron Relief Shield",
         '[("k4_cthulhu_shield", 0)]',
         "itp_type_shield|itp_merchandise",
         "itcf_carry_kite_shield", 1850,
         "weight(6.4)|abundance(25)|difficulty(5)|hit_points(780)|body_armor(26)|spd_rtng(83)|shield_width(56)|shield_height(68)",
         "imodbits_shield", None, ["k4_cthulhu_shield"]),
    ]

    for iid, disp, mesh_expr, iflags, cap, price, stats, imods, trig, mlist in new_items:
        trig_part = f", {trig}" if trig else ""
        generated_lines.append(
            f'  ["{iid}", {disp!r}, {mesh_expr}, {iflags}, {cap}, {price}, {stats}, {imods}{trig_part}],'
        )
        manifest_entries.append({
            "source_mod": "K4_UPGRADE",
            "new_itm": "itm_" + iid,
            "display_name": disp,
            "meshes": mlist,
        })
