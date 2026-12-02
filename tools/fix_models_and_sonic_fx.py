#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake Visual Asset & Model Fix Pipeline
=============================================
1. Repaints steam/semi-diesel horse big-gear textures to eliminate irregular
   pitch-black baking blotches:
   - `Textures/sp_hd_gear_16.dds` + `sp_hd_gear_16_s.dds` (K1 T4/T5 steam horses):
     aged brushed antique brass + authentic verdigris patina in tooth roots/recesses.
   - `Textures/k2_diesel_gear_rust.dds` (K2 White Guard semi-diesel horse):
     weathered dark cast-iron/gunmetal + subtle warm bronze-rust wear.
2. Imports `it_preatorian` (gilded Pickelhaube spike + dark riveted iron +
   crimson trim + full chainmail face coif) from `Brave New World` into
   `Resource/k1_bnw_juggernaut_geo.brf` as `k1_bnw_it_preatorian` (with Linux-safe
   `noskin` shaders & prefixed `k1_bnw_prea_*` textures) to match K1 T5 cavalry's
   `k1_bnw_gr_jugger` armor cleanly.
3. Tightens the hood skullcap vertices `[0:188]` inside
   `k1_inq_plague_beak_gauntlet_Lx` (`Resource/k1_plague_doctor_geo.brf`) so
   K1 T5 infantry wearing the beak-gauntlet alongside `bw_sp_vitzland_salet_guard_2`
   or `gothic_hv_EM_witchhunterhat` have zero hood-through-helmet clipping.
4. Generates bespoke concentric sonic shockwave VFX assets for Academy T4
   infantry's sonic orb (`itm_k5_arkham_acoustic_grenade`):
   - `Textures/arkham_sonic_wave_ring.dds` (512x512 DXT5 crisp double concentric cyan-white wave)
   - `Textures/arkham_sonic_core.dds` (256x256 DXT5 luminous acoustic pulse core)
   - `Resource/arkham_sonic_wave_fx.brf` (`prt_arkham_sonic_ring_flat`,
     `prt_arkham_sonic_ring_billboard`, `prt_arkham_sonic_core`)
"""

import math
import pathlib
import shutil
import struct
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw

MOD = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake")
BNW = MOD.parent / "Brave New World"
QA_OUT = pathlib.Path("/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e")


def read_str(data: bytes, off: int):
    ln = struct.unpack_from("<I", data, off)[0]
    off += 4
    return data[off : off + ln].decode("latin1"), off + ln


def pack_str(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def save_dds(img: Image.Image, out_path: pathlib.Path, compression: str = "dxt5"):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = pathlib.Path(tf.name)
    try:
        img.save(tmp_png)
        subprocess.run(
            [
                "magick",
                str(tmp_png),
                "-define",
                f"dds:compression={compression}",
                "-define",
                "dds:mipmaps=6",
                str(out_path),
            ],
            check=True,
        )
    finally:
        tmp_png.unlink(missing_ok=True)


# ==============================================================================
# 1. REPAINT HORSE BIG GEARS (K1 Antique Brass + Verdigris; K2 Worn Gunmetal)
# ==============================================================================
def fix_horse_gear_textures():
    tex_dir = MOD / "Textures"
    src_brass = tex_dir / "sp_hd_gear_16.dds"
    bak_brass = tex_dir / "sp_hd_gear_16.dds.bak_blotch"
    if not bak_brass.exists():
        shutil.copy2(src_brass, bak_brass)

    src_diesel = tex_dir / "k2_diesel_gear_rust.dds"
    bak_diesel = tex_dir / "k2_diesel_gear_rust.dds.bak_blotch"
    if not bak_diesel.exists():
        shutil.copy2(src_diesel, bak_diesel)

    base = np.array(Image.open(bak_brass).convert("RGB"), dtype=np.float32) / 255.0
    h, w, _ = base.shape
    lum = 0.299 * base[:, :, 0] + 0.587 * base[:, :, 1] + 0.114 * base[:, :, 2]

    # Build deterministic fine brushed-metal & subtle patina micro-noise
    rng = np.random.default_rng(1899)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Two gear centers in the 512x512 atlas (~(328, 198) and (136, 372))
    d1 = np.hypot(xx - 328.0, yy - 198.0)
    d2 = np.hypot(xx - 136.0, yy - 372.0)
    dmin = np.minimum(d1, d2)
    radial_brush = 0.5 + 0.5 * np.sin(dmin * 0.85 + rng.normal(0, 0.25, (h, w)))
    fine_grain = rng.normal(0.0, 0.032, (h, w)).astype(np.float32)

    # Identify the ugly pitch-black baking smudges (lum < 0.34)
    # Smoothly map dark crevices into authentic verdigris patina (K1) / worn bronze-rust steel (K2),
    # and lift mid/high tones into clean brushed antique brass / cast gunmetal.
    crevice_t = np.clip((0.36 - lum) / 0.28, 0.0, 1.0) ** 1.15
    wear_t = np.clip((lum - 0.32) / 0.42, 0.0, 1.0)

    # --- K1 Antique Brass + Verdigris Patina (sp_hd_gear_16.dds) ---
    brass_mid = np.array([0.66, 0.51, 0.28], dtype=np.float32)
    brass_hi = np.array([0.84, 0.70, 0.43], dtype=np.float32)
    verdigris = np.array([0.29, 0.43, 0.37], dtype=np.float32)   # authentic aged copper-oxide patina
    dark_bronze = np.array([0.38, 0.30, 0.19], dtype=np.float32)

    # Blend subtle patina variation so crevices look organically oxidized (not flat green)
    patina_mix = np.clip(0.45 + 0.40 * np.sin(xx * 0.06 + yy * 0.05) * np.cos(dmin * 0.08), 0.15, 0.85)
    crevice_col = dark_bronze * (1.0 - patina_mix[:, :, None]) + verdigris * patina_mix[:, :, None]
    face_col = brass_mid * (1.0 - wear_t[:, :, None]) + brass_hi * wear_t[:, :, None]
    k1_rgb = face_col * (1.0 - crevice_t[:, :, None]) + crevice_col * crevice_t[:, :, None]
    k1_rgb += (radial_brush[:, :, None] - 0.5) * 0.055 + fine_grain[:, :, None]
    k1_rgb = np.clip(k1_rgb, 0.16, 0.94)
    k1_img = Image.fromarray((k1_rgb * 255).astype(np.uint8), "RGB")
    save_dds(k1_img, src_brass, compression="dxt1")

    # Matching clean specular map for K1 brass gears (bright on worn brass, matte on verdigris patina)
    spec_val = np.clip(0.22 + 0.55 * wear_t * (1.0 - 0.85 * crevice_t) + 0.08 * radial_brush, 0.12, 0.85)
    k1_spec = Image.fromarray((spec_val * 255).astype(np.uint8), "L").convert("RGB")
    save_dds(k1_spec, tex_dir / "sp_hd_gear_16_s.dds", compression="dxt1")

    # --- K2 White Guard Weathered Gunmetal + Warm Iron-Rust Wear (k2_diesel_gear_rust.dds) ---
    steel_mid = np.array([0.40, 0.42, 0.44], dtype=np.float32)
    steel_hi = np.array([0.60, 0.62, 0.64], dtype=np.float32)
    iron_rust = np.array([0.36, 0.27, 0.21], dtype=np.float32)
    oil_steel = np.array([0.28, 0.29, 0.30], dtype=np.float32)

    rust_mix = np.clip(0.45 + 0.35 * np.cos(xx * 0.05 - yy * 0.06), 0.2, 0.8)
    k2_crevice = oil_steel * (1.0 - rust_mix[:, :, None]) + iron_rust * rust_mix[:, :, None]
    k2_face = steel_mid * (1.0 - wear_t[:, :, None]) + steel_hi * wear_t[:, :, None]
    k2_rgb = k2_face * (1.0 - crevice_t[:, :, None]) + k2_crevice * crevice_t[:, :, None]
    k2_rgb += (radial_brush[:, :, None] - 0.5) * 0.05 + fine_grain[:, :, None]
    k2_rgb = np.clip(k2_rgb, 0.18, 0.82)
    k2_img = Image.fromarray((k2_rgb * 255).astype(np.uint8), "RGB")
    save_dds(k2_img, src_diesel, compression="dxt1")

    print("[1/4] Repainted sp_hd_gear_16.dds (+_s) & k2_diesel_gear_rust.dds cleanly.")
    return k1_img, k2_img


# ==============================================================================
# 2. EXTRACT `it_preatorian` FROM BRAVE NEW WORLD -> `k1_bnw_juggernaut_geo.brf`
# ==============================================================================
def parse_brf_sections(path: pathlib.Path):
    data = path.read_bytes()
    off = 0
    sections = []
    rfver = 1
    while off + 4 <= len(data):
        sec, off = read_str(data, off)
        if sec == "end":
            break
        if sec == "rfver ":
            rfver = struct.unpack_from("<I", data, off)[0]
            off += 4
            continue
        cnt = struct.unpack_from("<I", data, off)[0]
        off += 4
        entries = []
        for _ in range(cnt):
            start = off
            if sec == "texture":
                n, off = read_str(data, off)
                off += 4
            elif sec == "material":
                n, off = read_str(data, off)
                off += 4
                for _k in range(6):
                    _, off = read_str(data, off)
                off += 16
            elif sec == "mesh":
                n, off = read_str(data, off)
                fl = struct.unpack_from("<I", data, off)[0]
                off += 4
                _, off = read_str(data, off)
                n_pos = struct.unpack_from("<I", data, off)[0]
                off += 4 + n_pos * 12
                n_rig = struct.unpack_from("<I", data, off)[0]
                off += 4
                for _r in range(n_rig):
                    _, rc = struct.unpack_from("<II", data, off)
                    off += 8 + rc * 8
                n_fr = struct.unpack_from("<I", data, off)[0]
                off += 4
                for _f in range(n_fr):
                    off += 4
                    nfp = struct.unpack_from("<I", data, off)[0]
                    off += 4 + nfp * 12
                    nfn = struct.unpack_from("<I", data, off)[0]
                    off += 4 + nfn * 12
                n_vtx = struct.unpack_from("<I", data, off)[0]
                off += 4
                tbits = fl & 0x30000
                vstride = 41 if tbits == 0x30000 else (28 if tbits == 0x20000 else 36)
                off += n_vtx * vstride
                n_faces = struct.unpack_from("<I", data, off)[0]
                off += 4 + n_faces * 12
            else:
                raise ValueError(f"Unsupported BRF section {sec!r} in {path.name}")
            entries.append((n, data[start:off]))
        sections.append((sec, entries))
    return rfver, sections


def write_brf_sections(path: pathlib.Path, rfver: int, sections):
    parts = [pack_str("rfver "), struct.pack("<I", rfver)]
    for sec, entries in sections:
        if not entries:
            continue
        parts.append(pack_str(sec))
        parts.append(struct.pack("<I", len(entries)))
        for _, raw in entries:
            parts.append(raw)
    parts.append(pack_str("end"))
    tmp = path.with_suffix(".brf.tmp")
    tmp.write_bytes(b"".join(parts))
    tmp.replace(path)


def rename_mesh_and_mat(raw_mesh: bytes, new_name: str, new_mat: str) -> bytes:
    old_name, off = read_str(raw_mesh, 0)
    fl = raw_mesh[off : off + 4]
    off += 4
    old_mat, off2 = read_str(raw_mesh, off)
    return pack_str(new_name) + fl + pack_str(new_mat) + raw_mesh[off2:]


def make_texture_entry(tex_name: str, flags: int = 0) -> bytes:
    return pack_str(tex_name) + struct.pack("<I", flags)


def make_material_entry(
    name: str,
    flags: int,
    shader: str,
    diff: str,
    diff2: str = "none",
    bump: str = "none",
    env: str = "none",
    spec: str = "none",
    spec_rgb=(0.6, 0.6, 0.6),
    coeff: float = 16.0,
) -> bytes:
    # Warband BRF material tail order is strictly: (spec_coeff, spec_r, spec_g, spec_b)!
    return (
        pack_str(name)
        + struct.pack("<I", flags)
        + pack_str(shader)
        + pack_str(diff)
        + pack_str(diff2)
        + pack_str(bump)
        + pack_str(env)
        + pack_str(spec)
        + struct.pack("<4f", coeff, spec_rgb[0], spec_rgb[1], spec_rgb[2])
    )


def import_bnw_it_preatorian():
    # 1. Copy 8 textures with clean k1_bnw_prea_* prefixes
    tex_map = {
        "roman_helmat.dds": "k1_bnw_prea_helm.dds",
        "roman_helmat_n.dds": "k1_bnw_prea_helm_n.dds",
        "roman_helmat_spec.dds": "k1_bnw_prea_helm_s.dds",
        "coifred.dds": "k1_bnw_prea_coif.dds",
        "coif_norm.dds": "k1_bnw_prea_coif_n.dds",
        "spike.dds": "k1_bnw_prea_spike.dds",
        "spike_n.dds": "k1_bnw_prea_spike_n.dds",
        "spike_s.dds": "k1_bnw_prea_spike_s.dds",
    }
    bnw_tex = BNW / "Textures"
    sns_tex = MOD / "Textures"
    bnw_lower = {p.name.lower(): p for p in bnw_tex.iterdir() if p.is_file()}
    for src_fn, dst_fn in tex_map.items():
        sp = bnw_lower.get(src_fn.lower())
        if sp is None:
            raise FileNotFoundError(f"Missing {src_fn} in {bnw_tex}")
        shutil.copy2(sp, sns_tex / dst_fn)

    # 2. Extract it_preatorian, .1, .2 from BNW steampunk_helms_NH.brf
    _, bnw_secs = parse_brf_sections(BNW / "Resource" / "steampunk_helms_NH.brf")
    mesh_map = {}
    for sec, entries in bnw_secs:
        if sec == "mesh":
            for n, raw in entries:
                if n in ("it_preatorian", "it_preatorian.1", "it_preatorian.2"):
                    mesh_map[n] = raw
    assert len(mesh_map) == 3, f"Expected 3 submeshes of it_preatorian, found {list(mesh_map)}"

    new_tex_entries = [(dst_fn, make_texture_entry(dst_fn, 0)) for dst_fn in tex_map.values()]
    # Use valid core_shaders.brf unrigged (noskin) shaders because it_preatorian is unrigged (rig=0)
    new_mat_entries = [
        (
            "k1_bnw_prea_helm_mat",
            make_material_entry(
                "k1_bnw_prea_helm_mat",
                0x720,
                "specular_shader_noskin_bump_high",
                "k1_bnw_prea_helm",
                bump="k1_bnw_prea_helm_n",
                spec="k1_bnw_prea_helm_s",
                spec_rgb=(0.75, 0.72, 0.65),
                coeff=16.0,
            ),
        ),
        (
            "k1_bnw_prea_coif_mat",
            make_material_entry(
                "k1_bnw_prea_coif_mat",
                0x0,
                "standart_shader_bump_nospec_high",
                "k1_bnw_prea_coif",
                bump="k1_bnw_prea_coif_n",
                spec_rgb=(0.45, 0.45, 0.45),
                coeff=12.0,
            ),
        ),
        (
            "k1_bnw_prea_spike_mat",
            make_material_entry(
                "k1_bnw_prea_spike_mat",
                0x720,
                "specular_shader_noskin_bump_high",
                "k1_bnw_prea_spike",
                bump="k1_bnw_prea_spike_n",
                spec="k1_bnw_prea_spike_s",
                spec_rgb=(0.85, 0.78, 0.52),
                coeff=20.0,
            ),
        ),
    ]
    new_mesh_entries = [
        ("k1_bnw_it_preatorian", rename_mesh_and_mat(mesh_map["it_preatorian"], "k1_bnw_it_preatorian", "k1_bnw_prea_helm_mat")),
        ("k1_bnw_it_preatorian.1", rename_mesh_and_mat(mesh_map["it_preatorian.1"], "k1_bnw_it_preatorian.1", "k1_bnw_prea_coif_mat")),
        ("k1_bnw_it_preatorian.2", rename_mesh_and_mat(mesh_map["it_preatorian.2"], "k1_bnw_it_preatorian.2", "k1_bnw_prea_spike_mat")),
    ]

    # 3. Merge idempotently into Resource/k1_bnw_juggernaut_geo.brf
    target_brf = MOD / "Resource" / "k1_bnw_juggernaut_geo.brf"
    rfver, secs = parse_brf_sections(target_brf)
    sec_dict = {"texture": [], "material": [], "mesh": []}
    for sec, entries in secs:
        sec_dict.setdefault(sec, []).extend(entries)

    def upsert(lst, new_items):
        new_names = {n for n, _ in new_items}
        kept = [(n, raw) for n, raw in lst if n not in new_names]
        return kept + list(new_items)

    sec_dict["texture"] = upsert(sec_dict["texture"], new_tex_entries)
    sec_dict["material"] = upsert(sec_dict["material"], new_mat_entries)
    sec_dict["mesh"] = upsert(sec_dict["mesh"], new_mesh_entries)

    ordered = [(s, sec_dict[s]) for s in ("texture", "material", "mesh") if sec_dict.get(s)]
    write_brf_sections(target_brf, rfver, ordered)
    print("[2/4] Imported k1_bnw_it_preatorian (3 submeshes, 3 noskin mats, 8 textures) into k1_bnw_juggernaut_geo.brf.")


# ==============================================================================
# 3. FIX CLIPPING ON `k1_inq_plague_beak_gauntlet_Lx` (T5 INFANTRY HOOD+HELMET)
# ==============================================================================
def fix_plague_beak_gauntlet_clipping():
    brf_path = MOD / "Resource" / "k1_plague_doctor_geo.brf"
    bak_path = brf_path.with_name(brf_path.name + ".bak_pre_clipfix")
    if not bak_path.exists():
        shutil.copy2(brf_path, bak_path)

    rfver, secs = parse_brf_sections(bak_path)
    out_secs = []
    for sec, entries in secs:
        if sec != "mesh":
            out_secs.append((sec, entries))
            continue
        new_entries = []
        for n, raw in entries:
            if n == "k1_inq_plague_beak_gauntlet_Lx":
                buf = bytearray(raw)
                _, off = read_str(raw, 0)
                off += 4  # flags
                _, off = read_str(raw, off)  # mat
                n_pos = struct.unpack_from("<I", raw, off)[0]
                pos_off = off + 4
                assert n_pos == 412, f"Expected 412 positions in {n}, got {n_pos}"
                pos = np.frombuffer(raw, dtype="<f4", count=n_pos * 3, offset=pos_off).reshape(-1, 3).copy()
                # Indices [0:188] are the hood shell; [188:412] are the beak + goggles mask.
                # Center of hood cranium in head-bone local frame:
                # X=[-0.137..+0.096] (back..front), Y=[-0.601..-0.365] (side..side), Z=[+0.011..+0.360] (neck..crown).
                hood = pos[:188]
                cx, cy, cz = -0.020, -0.483, 0.165
                for i in range(188):
                    x, y, z = hood[i]
                    # Smooth weight: 0 at lower neck collar (z <= 0.08), 1.0 on skull/temples/crown (z >= 0.15)
                    w_z = float(np.clip((z - 0.08) / 0.07, 0.0, 1.0))
                    # Pull skullcap vertices inward by 20% in X/Y and 17% in upper Z so the hood sits
                    # cleanly INSIDE bw_sp_vitzland_salet_guard_2 & gothic_hv_EM_witchhunterhat with zero poke-through!
                    sx = 1.0 - 0.20 * w_z
                    sy = 1.0 - 0.21 * w_z
                    sz = 1.0 - 0.17 * w_z if z > cz else 1.0
                    hood[i, 0] = cx + (x - cx) * sx
                    hood[i, 1] = cy + (y - cy) * sy
                    hood[i, 2] = cz + (z - cz) * sz
                pos[:188] = hood
                buf[pos_off : pos_off + n_pos * 12] = pos.astype("<f4").tobytes()
                new_entries.append((n, bytes(buf)))
                print(
                    f"[3/4] Tightened hood skullcap [0:188] of {n}: "
                    f"hood X=[{hood[:,0].min():.3f},{hood[:,0].max():.3f}] "
                    f"Y=[{hood[:,1].min():.3f},{hood[:,1].max():.3f}] "
                    f"Z=[{hood[:,2].min():.3f},{hood[:,2].max():.3f}] (beak [188:412] untouched)."
                )
            else:
                new_entries.append((n, raw))
        out_secs.append((sec, new_entries))
    write_brf_sections(brf_path, rfver, out_secs)


# ==============================================================================
# 4. HAND-CRAFT CONCENTRIC SONIC SHOCKWAVE VFX (`arkham_sonic_wave_fx.brf`)
# ==============================================================================
def build_quad_mesh(name: str, mat_name: str, double_sided: bool = True) -> bytes:
    """Create a centered XY-plane unit quad ([-0.5..0.5, -0.5..0.5, 0.0]) in Warband BRF vstride=28 format."""
    positions = [
        (-0.5, -0.5, 0.0),
        (0.5, -0.5, 0.0),
        (0.5, 0.5, 0.0),
        (-0.5, 0.5, 0.0),
    ]
    uvs = [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)]
    if double_sided:
        # 8 vertices: 4 facing +Z, 4 facing -Z
        verts = []
        for idx, (u, v) in enumerate(uvs):
            verts.append((idx, 0xFFFFFFFF, 0.0, 0.0, 1.0, u, v))
        for idx, (u, v) in enumerate(uvs):
            verts.append((idx, 0xFFFFFFFF, 0.0, 0.0, -1.0, u, v))
        faces = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)]
    else:
        verts = [(idx, 0xFFFFFFFF, 0.0, 0.0, 1.0, u, v) for idx, (u, v) in enumerate(uvs)]
        faces = [(0, 1, 2), (0, 2, 3)]

    flags = 0x20000  # vstride = 28 (index, color, normal[3f], uv[2f])
    out = [
        pack_str(name),
        struct.pack("<I", flags),
        pack_str(mat_name),
        struct.pack("<I", len(positions)),
    ]
    for p in positions:
        out.append(struct.pack("<3f", *p))
    out.append(struct.pack("<I", 0))  # n_rig
    out.append(struct.pack("<I", 0))  # n_frames
    out.append(struct.pack("<I", len(verts)))
    for v in verts:
        out.append(struct.pack("<II3f2f", *v))
    out.append(struct.pack("<I", len(faces)))
    for f in faces:
        out.append(struct.pack("<3I", *f))
    return b"".join(out)


def build_inverted_cone_mesh(name: str, mat_name: str, half_angle_deg: float = 35.0, segments: int = 24) -> bytes:
    """Create a double-sided open 35-degree inverted cone frustum (apex at z=0, flaring outward up to z=1.0)."""
    r0 = 0.06
    r1 = r0 + 1.0 * math.tan(math.radians(half_angle_deg))  # exact 35 deg half-angle (~0.7602)
    positions = []
    for k in range(segments):
        ang = 2.0 * math.pi * k / segments
        ca, sa = math.cos(ang), math.sin(ang)
        positions.append((r0 * ca, r0 * sa, 0.0))
        positions.append((r1 * ca, r1 * sa, 1.0))

    # Build vertex & face list (outer + inner surface for visibility from any angle)
    verts = []
    faces = []
    cos_a = math.cos(math.radians(half_angle_deg))
    sin_a = math.sin(math.radians(half_angle_deg))
    for side in (1.0, -1.0):
        base_v = len(verts)
        for k in range(segments + 1):
            ki = k % segments
            u = k / segments
            ang = 2.0 * math.pi * ki / segments
            nx = side * cos_a * math.cos(ang)
            ny = side * cos_a * math.sin(ang)
            nz = -side * sin_a
            verts.append((ki * 2, 0xFFFFFFFF, nx, ny, nz, u, 1.0))      # bottom apex (v=1)
            verts.append((ki * 2 + 1, 0xFFFFFFFF, nx, ny, nz, u, 0.0))  # top flared rim (v=0)
        for k in range(segments):
            v00 = base_v + k * 2
            v01 = base_v + k * 2 + 1
            v10 = base_v + (k + 1) * 2
            v11 = base_v + (k + 1) * 2 + 1
            if side > 0:
                faces.append((v00, v10, v11))
                faces.append((v00, v11, v01))
            else:
                faces.append((v00, v11, v10))
                faces.append((v00, v01, v11))

    flags = 0x20000
    out = [
        pack_str(name),
        struct.pack("<I", flags),
        pack_str(mat_name),
        struct.pack("<I", len(positions)),
    ]
    for p in positions:
        out.append(struct.pack("<3f", *p))
    out.append(struct.pack("<I", 0))
    out.append(struct.pack("<I", 0))
    out.append(struct.pack("<I", len(verts)))
    for v in verts:
        out.append(struct.pack("<II3f2f", *v))
    out.append(struct.pack("<I", len(faces)))
    for f in faces:
        out.append(struct.pack("<3I", *f))
    return b"".join(out)


def build_sonic_wave_assets():
    tex_dir = MOD / "Textures"

    # 1) 512x512 crisp light-blue (淡蓝色) multi-ring concentric sonic shockwave texture (DXT5 RGBA)
    sz = 512
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    nx = (xx - (sz - 1) * 0.5) / (sz * 0.5)
    ny = (yy - (sz - 1) * 0.5) / (sz * 0.5)
    r = np.hypot(nx, ny)
    theta = np.arctan2(ny, nx)

    w_outer = np.exp(-((r - 0.84) / 0.048) ** 2)
    w_outer_glow = 0.45 * np.exp(-((r - 0.82) / 0.11) ** 2)
    w_mid = 0.72 * np.exp(-((r - 0.58) / 0.036) ** 2)
    w_inner = 0.42 * np.exp(-((r - 0.34) / 0.028) ** 2)
    harm = 0.88 + 0.12 * np.sin(theta * 16.0 + r * 12.0) * np.cos(theta * 6.0)
    edge_mask = np.clip((0.97 - r) / 0.07, 0.0, 1.0)
    intensity = np.clip((w_outer + w_outer_glow + w_mid + w_inner) * harm * edge_mask, 0.0, 1.0)

    # Pure luminous pale sky-blue / ice-blue (淡蓝色, zero green-cyan shift)
    crest = np.clip(w_outer * 1.05 + w_mid * 0.65, 0.0, 1.0)
    R = np.clip(0.56 * intensity + 0.40 * crest * intensity, 0.0, 1.0)
    G = np.clip(0.80 * intensity + 0.18 * crest * intensity, 0.0, 1.0)
    B = np.clip(1.00 * intensity, 0.0, 1.0)
    A = np.clip(intensity ** 0.85, 0.0, 1.0)

    ring_rgba = np.stack([R, G, B, A], axis=-1)
    ring_img = Image.fromarray((ring_rgba * 255).astype(np.uint8), "RGBA")
    save_dds(ring_img, tex_dir / "arkham_sonic_wave_ring.dds", compression="dxt5")

    # 2) 512x512 light-blue acoustic wave-band texture for 35-deg inverted cone shell (DXT5 RGBA)
    # v=0 is flared top rim, v=1 is ground/wall apex; 3 ascending light-blue compression bands + soft vertical fade
    vy = yy / (sz - 1)
    ux = xx / (sz - 1)
    b1 = np.exp(-((vy - 0.22) / 0.065) ** 2)
    b2 = 0.82 * np.exp(-((vy - 0.52) / 0.055) ** 2)
    b3 = 0.58 * np.exp(-((vy - 0.78) / 0.048) ** 2)
    cone_wash = 0.20 * np.exp(-((vy - 0.50) / 0.34) ** 2)
    rip = 0.86 + 0.14 * np.sin(ux * 2.0 * math.pi * 12.0 + vy * 10.0)
    v_fade = np.clip(vy / 0.12, 0.0, 1.0) * np.clip((1.0 - vy) / 0.10, 0.0, 1.0)
    ci_cone = np.clip((b1 + b2 + b3 + cone_wash) * rip * v_fade, 0.0, 1.0)
    cone_crest = np.clip(b1 + b2 * 0.7, 0.0, 1.0)
    kR = np.clip(0.55 * ci_cone + 0.42 * cone_crest * ci_cone, 0.0, 1.0)
    kG = np.clip(0.80 * ci_cone + 0.18 * cone_crest * ci_cone, 0.0, 1.0)
    kB = np.clip(1.00 * ci_cone, 0.0, 1.0)
    kA = np.clip(ci_cone ** 0.90, 0.0, 1.0)
    cone_img = Image.fromarray((np.stack([kR, kG, kB, kA], axis=-1) * 255).astype(np.uint8), "RGBA")
    save_dds(cone_img, tex_dir / "arkham_sonic_cone_band.dds", compression="dxt5")

    # 3) 256x256 light-blue central harmonic resonance pulse spark/core (DXT5 RGBA)
    csz = 256
    cyy, cxx = np.mgrid[0:csz, 0:csz].astype(np.float32)
    cr = np.hypot((cxx - 127.5) / 128.0, (cyy - 127.5) / 128.0)
    cth = np.arctan2(cyy - 127.5, cxx - 127.5)
    core_g = np.exp(-(cr / 0.28) ** 2)
    core_ring = 0.62 * np.exp(-((cr - 0.56) / 0.075) ** 2) * (0.85 + 0.15 * np.cos(cth * 12.0))
    cmask = np.clip((0.95 - cr) / 0.10, 0.0, 1.0)
    ci = np.clip((core_g + core_ring) * cmask, 0.0, 1.0)
    cR = np.clip(0.60 * ci + 0.38 * core_g, 0.0, 1.0)
    cG = np.clip(0.82 * ci + 0.16 * core_g, 0.0, 1.0)
    cB = np.clip(1.00 * ci, 0.0, 1.0)
    cA = np.clip(ci ** 0.9, 0.0, 1.0)
    core_img = Image.fromarray((np.stack([cR, cG, cB, cA], axis=-1) * 255).astype(np.uint8), "RGBA")
    save_dds(core_img, tex_dir / "arkham_sonic_core.dds", compression="dxt5")

    # 4) Pack Resource/arkham_sonic_wave_fx.brf with additive soft_particle_add materials
    tex_entries = [
        ("arkham_sonic_wave_ring.dds", make_texture_entry("arkham_sonic_wave_ring.dds", 0)),
        ("arkham_sonic_cone_band.dds", make_texture_entry("arkham_sonic_cone_band.dds", 0)),
        ("arkham_sonic_core.dds", make_texture_entry("arkham_sonic_core.dds", 0)),
    ]
    mat_entries = [
        (
            "mat_arkham_sonic_ring",
            make_material_entry(
                "mat_arkham_sonic_ring",
                0x6000209,
                "soft_particle_add",
                "arkham_sonic_wave_ring",
                spec_rgb=(0.0, 0.0, 0.0),
                coeff=1.0,
            ),
        ),
        (
            "mat_arkham_sonic_cone",
            make_material_entry(
                "mat_arkham_sonic_cone",
                0x6000209,
                "soft_particle_add",
                "arkham_sonic_cone_band",
                spec_rgb=(0.0, 0.0, 0.0),
                coeff=1.0,
            ),
        ),
        (
            "mat_arkham_sonic_core",
            make_material_entry(
                "mat_arkham_sonic_core",
                0x6000209,
                "soft_particle_add",
                "arkham_sonic_core",
                spec_rgb=(0.0, 0.0, 0.0),
                coeff=1.0,
            ),
        ),
    ]
    mesh_entries = [
        ("prt_arkham_sonic_ring_flat", build_quad_mesh("prt_arkham_sonic_ring_flat", "mat_arkham_sonic_ring", double_sided=True)),
        ("prt_arkham_sonic_ring_billboard", build_quad_mesh("prt_arkham_sonic_ring_billboard", "mat_arkham_sonic_ring", double_sided=False)),
        ("prt_arkham_sonic_cone_35", build_inverted_cone_mesh("prt_arkham_sonic_cone_35", "mat_arkham_sonic_cone", half_angle_deg=35.0, segments=24)),
        ("prt_arkham_sonic_core", build_quad_mesh("prt_arkham_sonic_core", "mat_arkham_sonic_core", double_sided=False)),
    ]
    write_brf_sections(
        MOD / "Resource" / "arkham_sonic_wave_fx.brf",
        1,
        [("texture", tex_entries), ("material", mat_entries), ("mesh", mesh_entries)],
    )
    print("[4/4] Built light-blue 35-deg inverted-cone Resource/arkham_sonic_wave_fx.brf + 3 DXT5 textures.")
    return ring_img, core_img


def main():
    k1_gear, k2_gear = fix_horse_gear_textures()
    import_bnw_it_preatorian()
    fix_plague_beak_gauntlet_clipping()
    ring_img, core_img = build_sonic_wave_assets()

    # Save visual QA sheet of the new textures (gears + sonic ring + sonic core)
    qa = Image.new("RGB", (512 * 2, 512 * 2 + 48), (18, 20, 24))
    draw = ImageDraw.Draw(qa)
    qa.paste(k1_gear.resize((512, 512)), (0, 0))
    draw.text((12, 516), "K1 Steam Horse Gear (Aged Brass + Verdigris)", fill=(235, 215, 140))
    qa.paste(k2_gear.resize((512, 512)), (512, 0))
    draw.text((524, 516), "K2 Semi-Diesel Horse Gear (Worn Gunmetal + Rust)", fill=(235, 215, 140))
    bg1 = Image.new("RGB", (512, 512), (10, 14, 22))
    bg1.paste(ring_img, (0, 0), ring_img)
    qa.paste(bg1, (0, 536))
    draw.text((12, 1052), "Academy T4 Sonic Orb Expanding Wave Ring (DXT5)", fill=(130, 235, 255))
    bg2 = Image.new("RGB", (512, 512), (10, 14, 22))
    bg2.paste(core_img.resize((512, 512)), (0, 0), core_img.resize((512, 512)))
    qa.paste(bg2, (512, 536))
    draw.text((524, 1052), "Academy T4 Sonic Orb Harmonic Core (DXT5)", fill=(130, 235, 255))
    qa_path = QA_OUT / "models_and_sonic_textures_qa.png"
    qa.save(qa_path)
    print(f"Saved QA sheet: {qa_path}")


if __name__ == "__main__":
    main()
