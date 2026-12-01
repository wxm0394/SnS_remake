from pathlib import Path
#!/usr/bin/env python3
"""
Upgrade Swadia (Gaslight Collegium & Electrical Syndicate) electric-arc VFX
using high-resolution fractal lightning textures and 3D branched bolt geometry
ported from Skilled Magic Calradia, re-tinted to emerald-white high-voltage arcs
with full DXT5 mipmaps, centered billboard quads, additive soft_particle_add shaders,
and high-dispersion directional sparks.
"""
import os
import re
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
SMC_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Skilled Magic Calradia"
TEX_DIR = os.path.join(LAB_DIR, "Textures")
MAT_BRF = os.path.join(LAB_DIR, "Resource", "swadia_electro_mounts_mat.brf")
GEO_BRF = os.path.join(LAB_DIR, "Resource", "swadia_electro_mounts_geo.brf")
PSYS_PY = os.path.join(LAB_DIR, "module_system", "module_particle_systems.py")
ITEMS_PY = os.path.join(LAB_DIR, "module_system", "swadia_electro_mounts_items.py")
SCRATCH_PREVIEW = str(Path(__file__).resolve().parent.parent / "build" / "qa") + "/scratch/swadia_arc_vfx_preview.png"

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
import blender_warband_sco as bws
from pack_acw_ports import build_brf, pack_tag, scan_brf_file


def save_dxt5_mipmapped(rgba_img: Image.Image, out_dds: str):
    """Save RGBA image as PoT DXT5 DDS with full mipmap chain via ImageMagick convert."""
    w, h = rgba_img.size
    mips = int(np.log2(max(w, h))) + 1
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = tmp.name
    try:
        rgba_img.save(tmp_png)
        subprocess.check_call([
            "convert", tmp_png,
            "-define", "dds:compression=dxt5",
            "-define", f"dds:mipmaps={mips}",
            out_dds,
        ])
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)


def tint_emerald_arc(src_path: str, out_size=(512, 512), trim_l=0.0, trim_r=0.0, radial_fade=0.88, keep_rgb_green=False):
    """
    Convert an SMC lightning DDS into an emerald-white self-luminous premultiplied-on-black
    RGBA texture with soft circular border fade and zero horizontal/vertical hard seams.
    """
    im = Image.open(src_path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32) / 255.0

    # Optional left/right electrode trim for SMC thunder2/5 side bars
    if trim_l > 0.0 or trim_r > 0.0:
        w = arr.shape[1]
        c0 = int(w * trim_l)
        c1 = w - int(w * trim_r)
        arr = arr[:, c0:c1, :]

    # If the texture has an alpha cutout (e.g. thunder*, lightning_ball), apply alpha first
    alpha = arr[:, :, 3]
    lum = np.max(arr[:, :, :3], axis=2) * alpha

    # Center-fit square canvas without distortion if aspect != 1
    h0, w0 = lum.shape
    if w0 != h0:
        side = max(w0, h0)
        pad_rgb = np.zeros((side, side, 3), dtype=np.float32)
        pad_l = np.zeros((side, side), dtype=np.float32)
        y0 = (side - h0) // 2
        x0 = (side - w0) // 2
        pad_rgb[y0 : y0 + h0, x0 : x0 + w0] = arr[:, :, :3] * alpha[:, :, None]
        pad_l[y0 : y0 + h0, x0 : x0 + w0] = lum
        rgb_src = pad_rgb
        lum = pad_l
    else:
        rgb_src = arr[:, :, :3] * alpha[:, :, None]

    # Soft radial vignette so additive quads never show square edges
    side = lum.shape[0]
    yy, xx = np.mgrid[0:side, 0:side].astype(np.float32)
    nx = (xx + 0.5) / side * 2.0 - 1.0
    ny = (yy + 0.5) / side * 2.0 - 1.0
    rad = np.sqrt(nx * nx + ny * ny)
    fade = np.clip((1.0 - rad) / max(1e-4, 1.0 - radial_fade), 0.0, 1.0)
    fade = fade * fade * (3.0 - 2.0 * fade)
    lum *= fade

    if keep_rgb_green:
        out_rgb = rgb_src * fade[:, :, None]
        out_a = np.clip(np.max(out_rgb, axis=2) * 1.15, 0.0, 1.0)
    else:
        # Map luminance to bright electric emerald outer glow + crisp white-mint core
        core = np.clip((lum - 0.55) / 0.45, 0.0, 1.0)
        glow = np.power(np.clip(lum, 0.0, 1.0), 0.72)
        r = glow * 0.14 + core * 0.84
        g = glow * 0.98 + core * 0.02
        b = glow * 0.42 + core * 0.52
        out_rgb = np.stack([r, g, b], axis=2)
        out_a = np.clip(glow * 1.05, 0.0, 1.0)

    rgba = np.concatenate([np.clip(out_rgb, 0, 1), out_a[:, :, None]], axis=2)
    out_im = Image.fromarray((rgba * 255.0).astype(np.uint8), mode="RGBA")
    if out_im.size != out_size:
        out_im = out_im.resize(out_size, Image.Resampling.LANCZOS)
    return out_im


def build_emerald_beam_dds(src_path: str):
    """Re-tint SMC lightning.dds (512x256) to emerald-white for the 3D projectile bolt mesh."""
    im = Image.open(src_path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    lum = np.max(arr[:, :, :3], axis=2)
    # Soften top/bottom UV seam slightly
    h = lum.shape[0]
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    vfade = np.clip(1.0 - np.power(np.abs(yy), 6.0), 0.0, 1.0)
    lum = lum * vfade
    core = np.clip((lum - 0.48) / 0.52, 0.0, 1.0)
    glow = np.power(np.clip(lum, 0.0, 1.0), 0.75)
    r = glow * 0.16 + core * 0.84
    g = glow * 1.00
    b = glow * 0.44 + core * 0.54
    alpha = np.clip(glow * 1.2, 0.0, 1.0)
    rgba = np.concatenate([np.stack([r, g, b], axis=2), alpha[:, :, None]], axis=2)
    out_im = Image.fromarray((np.clip(rgba, 0, 1) * 255.0).astype(np.uint8), mode="RGBA")
    if out_im.size != (512, 256):
        out_im = out_im.resize((512, 256), Image.Resampling.LANCZOS)
    return out_im


def make_material_raw(name, flags, shader, da, db="none", bu="none", en="none", sp="none", spec4=(0.0, 0.0, 0.0, 0.0)):
    buf = bytearray()
    buf.extend(pack_tag(name))
    buf.extend(struct.pack("<I", flags))
    buf.extend(pack_tag(shader))
    buf.extend(pack_tag(da))
    buf.extend(pack_tag(db))
    buf.extend(pack_tag(bu))
    buf.extend(pack_tag(en))
    buf.extend(pack_tag(sp))
    buf.extend(struct.pack("<4f", *spec4))
    return bytes(buf)


def make_centered_quad_from_smc(template_raw: bytes, new_name: str, new_mat: str) -> bytes:
    """
    Use SMC's double-sided 4-vertex billboard quad (`lightning_ball`), rewire name/mat,
    and replace its 4 vertex coordinates with a clean centered unit square [-0.5,+0.5]^2.
    """
    r = bws._R(template_raw)
    _old_nm = r.tag()
    mflags = r.u32()
    _old_mt = r.tag()
    npos = r.u32()
    assert npos == 4, f"Expected 4 vertices in billboard quad, got {npos}"
    # Original SMC lightning_ball verts: 0:(+x,-z), 1:(-x,-z), 2:(+x,+z), 3:(-x,+z)
    centered_pts = np.array([
        [+0.5, 0.0, -0.5],
        [-0.5, 0.0, -0.5],
        [+0.5, 0.0, +0.5],
        [-0.5, 0.0, +0.5],
    ], dtype="<f4")
    rest = template_raw[r.o + 4 * 12 :]
    return pack_tag(new_name) + struct.pack("<I", mflags) + pack_tag(new_mat) + struct.pack("<I", 4) + centered_pts.tobytes() + rest


def make_projectile_bolt_from_smc(template_raw: bytes, new_name: str, new_mat: str) -> bytes:
    """
    Center SMC's 102-vertex 3D branched `lightning` mesh and scale it into a razor-sharp
    ~3.0m flying electric arc bolt along +Y (matching Warband flying missile orientation).
    """
    r = bws._R(template_raw)
    _old_nm = r.tag()
    mflags = r.u32()
    _old_mt = r.tag()
    npos = r.u32()
    pts = np.frombuffer(template_raw, dtype="<f4", count=npos * 3, offset=r.o).reshape(npos, 3).copy()
    # Center XYZ around bounding box midpoint, then scale (~3.0m along Y, ~0.34m X/Z jitter radius)
    mid = (pts.min(axis=0) + pts.max(axis=0)) * 0.5
    pts -= mid
    pts[:, 0] *= 0.34
    pts[:, 1] *= 0.34
    pts[:, 2] *= 0.34
    rest = template_raw[r.o + npos * 12 :]
    return pack_tag(new_name) + struct.pack("<I", mflags) + pack_tag(new_mat) + struct.pack("<I", npos) + pts.astype("<f4").tobytes() + rest


def generate_textures():
    specs = [
        ("lightning_ball.dds", "swad_arc_web.dds", dict(trim_l=0.0, trim_r=0.0, radial_fade=0.80, keep_rgb_green=False)),
        ("thunder2.dds", "swad_arc_bolt_a.dds", dict(trim_l=0.055, trim_r=0.085, radial_fade=0.72, keep_rgb_green=False)),
        ("thunder5.dds", "swad_arc_bolt_b.dds", dict(trim_l=0.055, trim_r=0.085, radial_fade=0.72, keep_rgb_green=False)),
        ("green_strike_massive.dds", "swad_arc_core.dds", dict(trim_l=0.0, trim_r=0.0, radial_fade=0.82, keep_rgb_green=True)),
    ]
    previews = []
    for src_fn, dst_fn, kw in specs:
        im = tint_emerald_arc(os.path.join(SMC_DIR, "Textures", src_fn), out_size=(512, 512), **kw)
        save_dxt5_mipmapped(im, os.path.join(TEX_DIR, dst_fn))
        previews.append((dst_fn, im))

    beam_im = build_emerald_beam_dds(os.path.join(SMC_DIR, "Textures", "lightning.dds"))
    save_dxt5_mipmapped(beam_im, os.path.join(TEX_DIR, "swad_arc_beam.dds"))
    previews.append(("swad_arc_beam.dds", beam_im))
    print(f"Generated 5 emerald arc DDS textures in {TEX_DIR}")
    return previews


def update_brfs():
    d_smc = scan_brf_file(os.path.join(SMC_DIR, "Resource", "smc_II.brf"), store_raw=True)
    quad_tpl = d_smc["mesh"]["lightning_ball"]["raw"]
    bolt_tpl = d_smc["mesh"]["lightning"]["raw"]

    dm = scan_brf_file(MAT_BRF, store_raw=True)
    dg = scan_brf_file(GEO_BRF, store_raw=True)

    new_tex_names = (
        "swad_arc_web.dds",
        "swad_arc_bolt_a.dds",
        "swad_arc_bolt_b.dds",
        "swad_arc_core.dds",
        "swad_arc_beam.dds",
    )
    tex_raws = [v[2] for k, v in dm["texture"].items() if k not in set(new_tex_names)]
    for tn in new_tex_names:
        tex_raws.append(pack_tag(tn) + struct.pack("<I", 0))

    drop_mats = {"swad_lightning", "swad_arc_web", "swad_arc_bolt_a", "swad_arc_bolt_b", "swad_arc_core", "swad_arc_bolt_proj_mat"}
    mat_raws = [v["raw"] for k, v in dm["material"].items() if k not in drop_mats]
    # Native additive soft particle shader (matches CoreRes prt_shd_fire_1 / particle_add 0x6000209)
    for mname, tname in (
        ("swad_lightning", "swad_arc_web"),
        ("swad_arc_web", "swad_arc_web"),
        ("swad_arc_bolt_a", "swad_arc_bolt_a"),
        ("swad_arc_bolt_b", "swad_arc_bolt_b"),
        ("swad_arc_core", "swad_arc_core"),
    ):
        mat_raws.append(make_material_raw(mname, 0x6000209, "soft_particle_add", tname))
    # 3D projectile mesh uses double-sided additive simple_shader (matches 0x600020b)
    mat_raws.append(make_material_raw("swad_arc_bolt_proj_mat", 0x600020b, "simple_shader", "swad_arc_beam"))

    drop_meshes = {"swad_lightning_1", "swad_arc_web", "swad_arc_bolt_a", "swad_arc_bolt_b", "swad_arc_core", "swad_arc_bolt_proj"}
    mesh_raws = [v["raw"] for k, v in dg["mesh"].items() if k not in drop_meshes]
    mesh_raws.append(make_centered_quad_from_smc(quad_tpl, "swad_lightning_1", "swad_arc_web"))
    mesh_raws.append(make_centered_quad_from_smc(quad_tpl, "swad_arc_web", "swad_arc_web"))
    mesh_raws.append(make_centered_quad_from_smc(quad_tpl, "swad_arc_bolt_a", "swad_arc_bolt_a"))
    mesh_raws.append(make_centered_quad_from_smc(quad_tpl, "swad_arc_bolt_b", "swad_arc_bolt_b"))
    mesh_raws.append(make_centered_quad_from_smc(quad_tpl, "swad_arc_core", "swad_arc_core"))
    mesh_raws.append(make_projectile_bolt_from_smc(bolt_tpl, "swad_arc_bolt_proj", "swad_arc_bolt_proj_mat"))

    build_brf(MAT_BRF, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(GEO_BRF, [("mesh", mesh_raws)])
    print(f"Updated BRFs: tex={len(tex_raws)} mat={len(mat_raws)} mesh={len(mesh_raws)}")


def update_particle_systems_py():
    src = open(PSYS_PY, "r", encoding="utf-8").read()
    new_block = """# === BEGIN SWADIA ELECTRO PARTICLES ===
    ("green_plasma_flare", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_core",
     24, 0.10, 0.10, 0.0, 4.0, 0.0,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 1.80), (1.0, 0.45),
     (0.0, 3.60), (1.0, 1.25),
     (0.0, 1.40), (1.0, 0.45),
     (0.0, 0.42), (1.0, 1.15),
     (0.02, 0.02, 0.02),
     (0.0, 1.5, 0.0),
     0.15,
     220.0,
     0.15,
    ),
    ("green_arc_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     240, 0.22, 1.2, 2.2, 8.0, 0.4,
     (0.0, 1.00), (1.0, 0.05),
     (0.0, 1.90), (1.0, 0.35),
     (0.0, 4.20), (1.0, 1.10),
     (0.0, 1.60), (1.0, 0.35),
     (0.0, 0.085), (1.0, 0.025),
     (0.08, 0.08, 0.08),
     (0.0, 16.0, 0.0),
     0.85,
     0.0,
     0.0,
    ),
    ("green_lightning", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_web",
     14, 0.13, 0.4, 0.0, 6.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 2.20), (1.0, 0.35),
     (0.0, 4.20), (1.0, 1.10),
     (0.0, 1.80), (1.0, 0.40),
     (0.0, 0.48), (1.0, 1.18),
     (0.05, 0.05, 0.05),
     (0.0, 1.2, 0.0),
     0.35,
     240.0,
     0.1,
    ),
    ("green_arc_bolt", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_bolt_a",
     16, 0.11, 0.3, 0.0, 4.0, 0.1,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 2.40), (1.0, 0.40),
     (0.0, 4.60), (1.0, 1.20),
     (0.0, 1.90), (1.0, 0.45),
     (0.0, 0.55), (1.0, 1.45),
     (0.04, 0.04, 0.04),
     (0.0, 3.2, 0.0),
     0.25,
     300.0,
     0.1,
    ),
    ("green_arc_bolt_branch", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_bolt_b",
     14, 0.12, 0.3, 0.0, 5.0, 0.2,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 2.10), (1.0, 0.35),
     (0.0, 4.30), (1.0, 1.15),
     (0.0, 1.75), (1.0, 0.40),
     (0.0, 0.62), (1.0, 1.60),
     (0.06, 0.06, 0.06),
     (0.0, 2.6, 0.0),
     0.45,
     360.0,
     0.1,
    ),
    # === END SWADIA ELECTRO PARTICLES ==="""

    pat = re.compile(r"# === BEGIN SWADIA ELECTRO PARTICLES ===.*?# === END SWADIA ELECTRO PARTICLES ===", re.S)
    assert pat.search(src), "Could not locate SWADIA ELECTRO PARTICLES block"
    out = pat.sub(new_block, src)
    with open(PSYS_PY, "w", encoding="utf-8") as f:
        f.write(out)
    print("Updated", PSYS_PY)


def update_swadia_items_py():
    src = open(ITEMS_PY, "r", encoding="utf-8").read()
    # Replace blasterbolt projectile with 3D branched electric bolt
    src = src.replace('"swad_swy_blasterbolt_green_alpha"', '"swad_arc_bolt_proj"')

    repls = {
        '"swad_pistol_plasma"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_pistol_fire"),(position_move_x, pos1, 16),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_plasma_flare", pos1, 8),(particle_system_burst, "psys_green_arc_bolt", pos1, 6),(particle_system_burst, "psys_green_arc_sparks", pos1, 18)])]',
        '"swad_pistol_plasma_heavy"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_pistol_fire"),(position_move_x, pos1, 16),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_plasma_flare", pos1, 10),(particle_system_burst, "psys_green_arc_bolt", pos1, 8),(particle_system_burst, "psys_green_arc_sparks", pos1, 22)])]',
        '"swad_rifle_plasma"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_rifle_fire"),(position_move_x, pos1, 20),(position_move_y, pos1, 88),(particle_system_burst, "psys_green_plasma_flare", pos1, 10),(particle_system_burst, "psys_green_arc_bolt", pos1, 8),(particle_system_burst, "psys_green_arc_bolt_branch", pos1, 6),(particle_system_burst, "psys_green_lightning", pos1, 6),(particle_system_burst, "psys_green_arc_sparks", pos1, 22)])]',
        '"swad_arc_metford"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_rifle_fire"),(position_move_y, pos1, 105),(particle_system_burst, "psys_green_plasma_flare", pos1, 10),(particle_system_burst, "psys_green_arc_bolt", pos1, 8),(particle_system_burst, "psys_green_arc_bolt_branch", pos1, 6),(particle_system_burst, "psys_green_lightning", pos1, 5),(particle_system_burst, "psys_green_arc_sparks", pos1, 20)])]',
        '"swad_plasma_shotgun"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_rifle_fire"),(position_move_x, pos1, 27),(position_move_y, pos1, 42),(particle_system_burst, "psys_green_plasma_flare", pos1, 12),(particle_system_burst, "psys_green_arc_bolt", pos1, 10),(particle_system_burst, "psys_green_arc_bolt_branch", pos1, 8),(particle_system_burst, "psys_green_lightning", pos1, 7),(particle_system_burst, "psys_green_arc_sparks", pos1, 26)])]',
        '"swad_plasma_cannon"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_arc_cannon_fire"),(position_move_y, pos1, 112),(particle_system_burst, "psys_green_plasma_flare", pos1, 16),(particle_system_burst, "psys_green_arc_bolt", pos1, 14),(particle_system_burst, "psys_green_arc_bolt_branch", pos1, 12),(particle_system_burst, "psys_green_lightning", pos1, 10),(particle_system_burst, "psys_green_arc_sparks", pos1, 34)])]',
        '"swad_baton_shock"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_electric_hum"),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_lightning", pos1, 6),(particle_system_burst, "psys_green_arc_bolt", pos1, 5),(particle_system_burst, "psys_green_arc_sparks", pos1, 12)])]',
        '"swad_electro_blade"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_electric_hum"),(position_move_y, pos1, 55),(particle_system_burst, "psys_green_lightning", pos1, 6),(particle_system_burst, "psys_green_arc_bolt", pos1, 5),(particle_system_burst, "psys_green_arc_sparks", pos1, 12)])]',
        '"swad_energy_lance_green"': '[(ti_on_weapon_attack, [(play_sound, "snd_swad_electric_hum"),(position_move_y, pos1, 85),(particle_system_burst, "psys_green_lightning", pos1, 7),(particle_system_burst, "psys_green_arc_bolt_branch", pos1, 6),(particle_system_burst, "psys_green_arc_sparks", pos1, 14)])]',
    }

    lines = src.splitlines(keepends=True)
    updated_count = 0
    for i, line in enumerate(lines):
        for key, new_trig in repls.items():
            if line.strip().startswith(f"[{key},"):
                new_line, n = re.subn(r"\[\(ti_on_weapon_attack,.*(?=\],\s*$)", new_trig, line)
                assert n == 1, f"Failed trigger replace on {key}"
                lines[i] = new_line
                updated_count += 1
                break
    assert updated_count == len(repls), f"Expected {len(repls)} trigger updates, got {updated_count}"

    with open(ITEMS_PY, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"Updated {ITEMS_PY} ({updated_count} weapon arc triggers)")


def render_preview(previews):
    cols, rows = 3, 2
    cw, ch = 300, 320
    canvas = Image.new("RGB", (cols * cw, rows * ch), (12, 16, 18))
    draw = ImageDraw.Draw(canvas)
    for idx, (label, im) in enumerate(previews):
        r, c = divmod(idx, cols)
        x0, y0 = c * cw, r * ch
        bg = Image.new("RGBA", im.size, (10, 14, 16, 255))
        comp = Image.alpha_composite(bg, im).convert("RGB")
        # preserve aspect inside 280x280
        comp.thumbnail((280, 280), Image.Resampling.LANCZOS)
        canvas.paste(comp, (x0 + (cw - comp.width) // 2, y0 + 10 + (280 - comp.height) // 2))
        draw.text((x0 + 12, y0 + 296), label, fill=(180, 245, 200))

    # Last cell (slot 5): composite render of centered web + bolt_a + core (additive simulation!)
    c_bg = np.zeros((280, 280, 3), dtype=np.float32)
    for _, im in previews[:4]:
        arr = np.asarray(im.resize((280, 280), Image.Resampling.LANCZOS).convert("RGB"), dtype=np.float32) / 255.0
        c_bg += arr * 0.85
    c_im = Image.fromarray((np.clip(c_bg, 0, 1) * 255).astype(np.uint8))
    x0, y0 = 2 * cw, 1 * ch
    canvas.paste(c_im, (x0 + 10, y0 + 10))
    draw.text((x0 + 12, y0 + 296), "Composite Additive Burst", fill=(180, 245, 200))

    os.makedirs(os.path.dirname(SCRATCH_PREVIEW), exist_ok=True)
    canvas.save(SCRATCH_PREVIEW)
    print("Saved VFX preview:", SCRATCH_PREVIEW)


def main():
    previews = generate_textures()
    update_brfs()
    update_particle_systems_py()
    update_swadia_items_py()
    render_preview(previews)


if __name__ == "__main__":
    main()
