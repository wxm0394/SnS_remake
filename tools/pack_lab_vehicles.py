from pathlib import Path
#!/usr/bin/env python3
"""
Pack & industrially repaint mechanical mounts, clockwork beasts, Kégresse snowmobiles,
and vintage motorcycles into SnS_remake.

Repaint rules applied deterministically to DDS textures (DXT5 mipmapped):
  1. Moto97 (WW2CW): Strip rising-sun flags & green/white camo ->
       - Police Charcoal / Black-Iron (K1 patrols & couriers)
       - Wasteland Oxide-Rust & Brass (K3 Wild West bikers)
  2. Snowmobiles (PC): Strip hazard yellow-black stripes & bright plastic ->
       - 1919 White-Guard Kégresse Chipped Winter White / Soot Black / Armored Crimson-Iron
  3. Clockwork Beasts & Arachnid (PC): Strip neon rainbow / cyan circuit hues ->
       - Weathered Brass + Cast-Iron Black + Dark Oxide Rust
  4. Mecha-Wargs (PC): Black cast-iron & brass with Molten Red-Ember furnace eyes/cores
  5. Tank Steed (BW): Add K1 Cast-Iron Black & Collegium Steel-Blue variants alongside Brass
  6. Remove 5 pure sci-fi vehicles (pc_scooter_a/b/c, pc_mech_elephant, pc_gyro_sphere)
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

PC_DIR = os.path.join(GAME_DIR, "Modules", "Paradigm Chronomancer")
BW_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Barbed Wire"
TP12_DIR = os.path.join(GAME_DIR, "Modules", "The Parabellum v1.2")
WW2_DIR = "${GAME_ROOT:-.}/m&b mod/WW II China War v3.526"

sys.path.insert(0, TOOLS_DIR)
from pack_innsmouth_gear import (
    build_brf,
    get_mesh_rig_and_tail,
    index_mod_brfs,
    load_core_shaders,
    md5_file,
    pack_tag,
    safe_shader,
    scan_brf_file,
)

PREFIX = "lab_veh_"
OUTPUT_BRFS = ("lab_vehicles_mat.brf", "lab_vehicles_geo.brf")


def save_dxt5_mipmapped(rgba_img: Image.Image, out_dds: str):
    w, h = rgba_img.size
    mips = int(np.log2(max(w, h))) + 1
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_png = tmp.name
    try:
        rgba_img.save(tmp_png)
        subprocess.check_call(
            [
                "convert",
                tmp_png,
                "-define",
                "dds:compression=dxt5",
                "-define",
                f"dds:mipmaps={mips}",
                out_dds,
            ]
        )
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)


def _load_rgb_lum(src_dds: str):
    im = Image.open(src_dds).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    mx = np.max(rgb, axis=2)
    mn = np.min(rgb, axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / mx, 0.0)
    return rgb, alpha, lum, sat


def _write_rgb_alpha(rgb: np.ndarray, alpha: np.ndarray, out_dds: str):
    out_rgb = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    out_a = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    out_rgba = np.dstack([out_rgb, out_a])
    save_dxt5_mipmapped(Image.fromarray(out_rgba, mode="RGBA"), out_dds)


def repaint_97_police(src_dds: str, out_dds: str):
    """Strip Japanese flags & bright camo -> K1 Charcoal / Black-Iron Police finish."""
    rgb, alpha, lum, sat = _load_rgb_lum(src_dds)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    # Knock down bright white/flag decals & red sun circle to uniform dark charcoal grain
    decal_mask = (lum > 0.36) | ((r > g * 1.35) & (r > 0.22)) | (sat > 0.22)
    clean_lum = np.where(decal_mask, np.clip(lum * 0.38 + 0.06, 0.08, 0.22), np.clip(lum * 0.85, 0.04, 0.26))
    # Cold charcoal cast-iron + subtle dull brass highlights on very sharp metal ridges
    out = np.stack([clean_lum * 0.88 + 0.02, clean_lum * 0.90 + 0.02, clean_lum * 0.96 + 0.03], axis=2)
    _write_rgb_alpha(out, alpha, out_dds)


def repaint_97_rust(src_dds: str, out_dds: str):
    """Strip Japanese flags & camo -> K3 Wasteland Oxide-Rust & Brass finish."""
    rgb, alpha, lum, sat = _load_rgb_lum(src_dds)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    decal_mask = (lum > 0.36) | ((r > g * 1.35) & (r > 0.22)) | (sat > 0.22)
    clean_lum = np.where(decal_mask, np.clip(lum * 0.42 + 0.09, 0.10, 0.28), np.clip(lum * 0.95 + 0.03, 0.06, 0.34))
    brass_mask = np.clip((clean_lum - 0.22) / 0.12, 0.0, 1.0)[:, :, None]
    rust_rgb = np.stack([clean_lum * 1.32 + 0.06, clean_lum * 0.68 + 0.02, clean_lum * 0.40 + 0.01], axis=2)
    brass_rgb = np.stack([clean_lum * 1.35 + 0.06, clean_lum * 1.05 + 0.04, clean_lum * 0.48 + 0.02], axis=2)
    out = rust_rgb * (1.0 - 0.55 * brass_mask) + brass_rgb * (0.55 * brass_mask)
    _write_rgb_alpha(out, alpha, out_dds)


def repaint_snowmobile_kegresse(src_dds: str, out_dds: str, mode: str):
    """Strip hazard yellow-black stripes & plastic gloss -> 1919 Kégresse winter/soot/rust iron."""
    rgb, alpha, lum, sat = _load_rgb_lum(src_dds)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    # Detect yellow/red warning stripes & high-chroma sci-fi decals
    hazard_mask = (sat > 0.22) | ((r > 0.45) & (g > 0.35) & (b < 0.28)) | ((r > 0.40) & (r > g * 1.4))
    # Deterministic fine weathering grain (no external noise seed needed)
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    grime = 0.04 * np.sin(xx * 0.17) * np.cos(yy * 0.13) + 0.03 * np.sin((xx + yy) * 0.41)

    if mode == "white":
        # Chipped 1919 winter whitewash: hazard stripes become dark soot iron; white becomes dirty frost/rust
        base_l = np.where(hazard_mask, np.clip(lum * 0.25 + 0.08, 0.08, 0.20), np.clip(lum * 0.64 + 0.12 + grime, 0.10, 0.66))
        rust_band = np.clip(1.0 - np.abs(base_l - 0.30) / 0.14, 0.0, 1.0)[:, :, None]
        frost = np.stack([base_l * 0.94, base_l * 0.92, base_l * 0.88], axis=2)
        rust = np.stack([base_l * 1.08 + 0.06, base_l * 0.64 + 0.02, base_l * 0.44 + 0.01], axis=2)
        out = frost * (1.0 - 0.45 * rust_band) + rust * (0.45 * rust_band)
    elif mode == "black":
        base_l = np.where(hazard_mask, np.clip(lum * 0.30 + 0.05, 0.06, 0.18), np.clip(lum * 0.72 + 0.04 + grime * 0.5, 0.05, 0.26))
        out = np.stack([base_l * 0.96 + 0.01, base_l * 0.92 + 0.01, base_l * 0.92 + 0.01], axis=2)
    elif mode == "armored":
        base_l = np.where(hazard_mask, np.clip(lum * 0.35 + 0.07, 0.08, 0.22), np.clip(lum * 0.80 + 0.05 + grime * 0.5, 0.07, 0.34))
        edge = np.clip((base_l - 0.20) / 0.14, 0.0, 1.0)[:, :, None]
        iron = np.stack([base_l * 0.90, base_l * 0.88, base_l * 0.92], axis=2)
        oxide = np.stack([base_l * 1.25 + 0.05, base_l * 0.58 + 0.01, base_l * 0.42 + 0.01], axis=2)
        out = iron * (1.0 - 0.60 * edge) + oxide * (0.60 * edge)
    else:  # majesty: weathered slate-iron & peeling frost
        base_l = np.where(hazard_mask, np.clip(lum * 0.28 + 0.07, 0.07, 0.19), np.clip(lum * 0.56 + 0.09 + grime, 0.09, 0.52))
        out = np.stack([base_l * 0.92 + 0.02, base_l * 0.88 + 0.02, base_l * 0.84 + 0.01], axis=2)
    _write_rgb_alpha(out, alpha, out_dds)


def repaint_industrial_brass_iron_rust(src_dds: str, out_dds: str, dark_mode: bool = False):
    """Strip neon/blue/green/magenta circuit hues -> Cast-Iron Black + Weathered Brass + Oxide Rust."""
    _, alpha, lum, _ = _load_rgb_lum(src_dds)
    # Normalize extreme white spots & keep crisp riveted panel definition
    l = np.clip(lum * (0.78 if dark_mode else 0.90) + 0.03, 0.03, 0.72)

    # Three-tone industrial blend driven cleanly by luminance
    brass_w = np.clip((l - 0.36) / 0.28, 0.0, 1.0)[:, :, None]
    rust_w = np.clip(1.0 - np.abs(l - 0.26) / 0.14, 0.0, 1.0)[:, :, None] * 0.65

    iron_rgb = np.stack([l * 0.68 + 0.02, l * 0.66 + 0.02, l * 0.68 + 0.025], axis=2)
    rust_rgb = np.stack([l * 1.08 + 0.06, l * 0.54 + 0.02, l * 0.34 + 0.01], axis=2)
    brass_rgb = np.stack([l * 1.12 + 0.06, l * 0.86 + 0.04, l * 0.40 + 0.01], axis=2)

    out = iron_rgb * (1.0 - rust_w) + rust_rgb * rust_w
    out = out * (1.0 - brass_w) + brass_rgb * brass_w
    _write_rgb_alpha(out, alpha, out_dds)


def repaint_mechwarg_ember(src_dds: str, out_dds: str, cmd_brass: bool = False):
    """Convert weapons_roma.dds neon cyan/colors -> Black Cast-Iron + Brass, keeping Molten Ember eyes/cores."""
    rgb, alpha, lum, sat = _load_rgb_lum(src_dds)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    ember_mask = ((r > 0.42) & (r > g * 1.35) & (r > b * 1.35))[:, :, None]

    l = np.clip(lum * 0.72 + 0.02, 0.03, 0.58)
    brass_w = np.clip((l - 0.34) / 0.22, 0.0, 1.0)[:, :, None] * (0.85 if cmd_brass else 0.45)
    iron_rgb = np.stack([l * 0.55 + 0.02, l * 0.54 + 0.02, l * 0.58 + 0.025], axis=2)
    brass_rgb = np.stack([l * 1.18 + 0.06, l * 0.86 + 0.03, l * 0.38 + 0.01], axis=2)
    hull = iron_rgb * (1.0 - brass_w) + brass_rgb * brass_w

    ember_rgb = np.stack([np.clip(lum * 0.9 + 0.50, 0.5, 0.92), lum * 0.22 + 0.04, lum * 0.08], axis=2)
    out = np.where(ember_mask, ember_rgb, hull)
    _write_rgb_alpha(out, alpha, out_dds)


def repaint_tank_steed_variant(src_dds: str, out_dds: str, mode: str):
    """Derive Black Cast-Iron & Collegium Steel-Blue Tank Steed skins from automaton4.dds."""
    _, alpha, lum, _ = _load_rgb_lum(src_dds)
    trim = np.clip((lum - 0.36) / 0.30, 0.0, 1.0)[:, :, None]
    if mode == "black":
        body = np.stack([lum * 0.42 + 0.02, lum * 0.42 + 0.02, lum * 0.45 + 0.025], axis=2)
        brass = np.stack([lum * 1.05 + 0.06, lum * 0.82 + 0.04, lum * 0.42 + 0.01], axis=2)
        out = body * (1.0 - 0.55 * trim) + brass * (0.55 * trim)
    else:  # steel-blue Collegium variant
        body = np.stack([lum * 0.52 + 0.03, lum * 0.70 + 0.04, lum * 0.96 + 0.07], axis=2)
        brass = np.stack([lum * 1.10 + 0.06, lum * 0.88 + 0.04, lum * 0.46 + 0.01], axis=2)
        out = body * (1.0 - 0.45 * trim) + brass * (0.45 * trim)
    _write_rgb_alpha(out, alpha, out_dds)


def build_ci_index(mod_dir):
    brf_idx, mbb = index_mod_brfs(mod_dir)
    ci_sec = {}
    for sec in ("texture", "material", "mesh"):
        ci_sec[sec] = {k.lower(): k for k in brf_idx[sec]}
    ci_mbb = {k.lower(): sorted(v) for k, v in mbb.items()}
    return brf_idx, mbb, ci_sec, ci_mbb


def main():
    core_shaders = load_core_shaders()

    common_res = {"texture": set(), "material": set(), "mesh": set()}
    for fn in os.listdir(os.path.join(GAME_DIR, "CommonRes")):
        if fn.lower().endswith(".brf"):
            try:
                sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
                for sec in common_res:
                    common_res[sec].update(k.lower() for k in sc[sec])
            except Exception:
                pass

    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in os.listdir(os.path.join(LAB_DIR, "Resource")):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            try:
                sc = scan_brf_file(os.path.join(LAB_DIR, "Resource", fn), store_raw=False)
                for sec in lab_existing:
                    lab_existing[sec].update(k.lower() for k in sc[sec])
            except Exception:
                pass

    sources = {}
    for key, mdir in (("pc", PC_DIR), ("bw", BW_DIR), ("tp12", TP12_DIR), ("ww2", WW2_DIR)):
        tex_dir = os.path.join(mdir, "Textures")
        dds_low = {f.lower(): f for f in os.listdir(tex_dir) if f.lower().endswith(".dds")}
        brf_idx, mbb, ci_sec, ci_mbb = build_ci_index(mdir)
        sources[key] = {
            "dir": mdir,
            "tex_dir": tex_dir,
            "dds_low": dds_low,
            "brf_idx": brf_idx,
            "mbb": mbb,
            "ci_sec": ci_sec,
            "ci_mbb": ci_mbb,
        }

    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    dds_files_low = {f.lower(): f for f in os.listdir(lab_tex_dir) if f.lower().endswith(".dds")}
    root_tex_dir = os.path.join(GAME_DIR, "Textures")
    root_dds_low = {f.lower(): f for f in os.listdir(root_tex_dir) if f.lower().endswith(".dds")}

    tex_raws = []
    mat_raws = []
    mesh_raws = []
    seen_tex = set()
    seen_mat = set()
    seen_mesh = set()

    tex_rename = {}
    mat_rename = {}
    mesh_rename = {}
    shader_rewrites = {}

    def register_custom_dds(filename: str):
        dds_files_low[filename.lower()] = filename
        if filename.lower() not in seen_tex and filename.lower() not in lab_existing["texture"]:
            tex_raws.append(pack_tag(filename) + struct.pack("<I", 0))
            seen_tex.add(filename.lower())

    def src_dds_path(src_key: str, dds_name: str):
        fn = sources[src_key]["dds_low"][dds_name.lower()]
        return os.path.join(sources[src_key]["tex_dir"], fn)

    # --- Pre-generate all custom industrial repainted DDS textures ---
    custom_textures = {}

    def gen(src_key, orig_dds, out_dds, fn, *args, **kwargs):
        out_path = os.path.join(lab_tex_dir, out_dds)
        fn(src_dds_path(src_key, orig_dds), out_path, *args, **kwargs)
        register_custom_dds(out_dds)
        custom_textures[out_dds] = out_dds
        return out_dds

    tex_97_police = gen("ww2", "97_bike.dds", "lab_veh_97_police.dds", repaint_97_police)
    tex_97_rust = gen("ww2", "97_bike.dds", "lab_veh_97_rust.dds", repaint_97_rust)

    tex_snow_white = gen("pc", "gibson_hover.dds", "lab_veh_snow_white.dds", repaint_snowmobile_kegresse, "white")
    tex_snow_black = gen("pc", "m16a2.dds", "lab_veh_snow_black.dds", repaint_snowmobile_kegresse, "black")
    tex_snow_armored = gen("pc", "m16a2.dds", "lab_veh_snow_armored.dds", repaint_snowmobile_kegresse, "armored")
    tex_snow_majesty = gen("pc", "cube2_auv.dds", "lab_veh_snow_majesty.dds", repaint_snowmobile_kegresse, "majesty")

    tex_brass_wolf = gen("pc", "mechanical_bear.dds", "lab_veh_brass_wolf.dds", repaint_industrial_brass_iron_rust, True)
    tex_brass_bear = gen("pc", "mechanical_bear.dds", "lab_veh_brass_bear.dds", repaint_industrial_brass_iron_rust, False)
    tex_brass_goat = gen("pc", "itm_mechanical_goat.dds", "lab_veh_brass_goat.dds", repaint_industrial_brass_iron_rust, False)
    tex_brass_spider = gen("pc", "cyborg_armor_vehicle.dds", "lab_veh_brass_spider.dds", repaint_industrial_brass_iron_rust, False)
    tex_brass_camel = gen("pc", "inquisitor_camel.dds", "lab_veh_brass_camel.dds", repaint_industrial_brass_iron_rust, False)
    tex_rust_camel = gen("pc", "inquisitor_camel_green.dds", "lab_veh_rust_camel.dds", repaint_industrial_brass_iron_rust, True)
    tex_mechwarg_off = gen("pc", "weapons_roma.dds", "lab_veh_mechwarg_off.dds", repaint_mechwarg_ember, False)
    tex_mechwarg_cmd = gen("pc", "weapons_roma.dds", "lab_veh_mechwarg_cmd.dds", repaint_mechwarg_ember, True)

    tex_tank_black = gen("bw", "automaton4.dds", "swad_automaton4_black.dds", repaint_tank_steed_variant, "black")
    tex_tank_blue = gen("bw", "automaton4.dds", "swad_automaton4_blue.dds", repaint_tank_steed_variant, "blue")

    dds_md5_cache = {}

    def get_lab_dds_md5(low_name):
        if low_name not in dds_md5_cache:
            fn = dds_files_low[low_name]
            dds_md5_cache[low_name] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))
        return dds_md5_cache[low_name]

    def ensure_tex(src_key, tref, allow_missing=True):
        if not tref or tref.lower() == "none":
            return "none"
        ckey = (src_key, tref.lower())
        if ckey in tex_rename:
            return tex_rename[ckey]

        src = sources[src_key]
        brf_idx = src["brf_idx"]
        ci_tex = src["ci_sec"]["texture"]
        mod_tex_dir = src["tex_dir"]
        mod_dds_low = src["dds_low"]

        stem = tref[:-4] if tref.lower().endswith(".dds") else tref
        real_tex_key = ci_tex.get(tref.lower()) or ci_tex.get(stem.lower()) or ci_tex.get((stem + ".dds").lower())
        cand = real_tex_key if real_tex_key else tref

        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds_path_str = mod_dds_low.get(base_dds.lower())
        if not src_dds_path_str:
            if (
                base_dds.lower() in common_res["texture"]
                or tref.lower() in common_res["texture"]
                or base_dds.lower() in root_dds_low
                or base_dds.lower() in lab_existing["texture"]
            ):
                tex_rename[ckey] = tref
                return tref
            if allow_missing:
                tex_rename[ckey] = "none"
                return "none"
            raise RuntimeError(f"[{src_key}] Missing DDS {base_dds!r} (from {tref!r})")

        full_src_dds = os.path.join(mod_tex_dir, src_dds_path_str)
        src_md5 = md5_file(full_src_dds)

        final_dds_name = base_dds
        final_tex_tag = cand
        need_copy = True

        if base_dds.lower() in dds_files_low:
            existing_fn, existing_md5 = get_lab_dds_md5(base_dds.lower())
            if existing_md5 == src_md5:
                need_copy = False
                final_dds_name = existing_fn
                final_tex_tag = existing_fn
            else:
                final_tex_tag = PREFIX + stem + ".dds"
                final_dds_name = final_tex_tag
        elif cand.lower() in common_res["texture"] or cand.lower() in lab_existing["texture"]:
            final_tex_tag = PREFIX + stem + ".dds"
            final_dds_name = final_tex_tag

        if need_copy:
            shutil.copy2(full_src_dds, os.path.join(lab_tex_dir, final_dds_name))
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, src_md5)

        if (
            final_tex_tag.lower() not in seen_tex
            and final_tex_tag.lower() not in common_res["texture"]
            and final_tex_tag.lower() not in lab_existing["texture"]
        ):
            tflags = brf_idx["texture"][real_tex_key][1] if real_tex_key in brf_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex.add(final_tex_tag.lower())

        mat_tex_ref = (
            final_tex_tag
            if final_tex_tag != cand
            else (cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand)
        )
        tex_rename[ckey] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(src_key, orig_mat, is_rigged, has_tangent, override_da=None, mat_tag=None):
        key = (src_key, orig_mat.lower(), bool(is_rigged), override_da or "", mat_tag or "")
        if key in mat_rename:
            return mat_rename[key]
        src = sources[src_key]
        brf_idx = src["brf_idx"]
        real_mat = src["ci_sec"]["material"].get(orig_mat.lower())
        if not real_mat:
            if orig_mat.lower() in common_res["material"] or orig_mat.lower() in lab_existing["material"]:
                mat_rename[key] = orig_mat
                return orig_mat
            raise RuntimeError(f"[{src_key}] Missing material {orig_mat!r}")

        minfo = dict(brf_idx["material"][real_mat])
        if override_da:
            da = override_da
            db = "none"
            bu = ensure_tex(src_key, minfo["bu"], allow_missing=True)
            en = "none"
            sp = ensure_tex(src_key, minfo["sp"], allow_missing=True)
        else:
            da = ensure_tex(src_key, minfo["da"], allow_missing=False)
            db = ensure_tex(src_key, minfo["db"], allow_missing=True)
            bu = ensure_tex(src_key, minfo["bu"], allow_missing=True)
            en = ensure_tex(src_key, minfo["en"], allow_missing=True)
            sp = ensure_tex(src_key, minfo["sp"], allow_missing=True)

        suf = f"_{mat_tag}" if mat_tag else ""
        base_mat_name = f"{PREFIX}{src_key}_{real_mat}{suf}"
        if base_mat_name.lower() in seen_mat or base_mat_name.lower() in lab_existing["material"]:
            new_mat = base_mat_name + ("_rig" if is_rigged else "_stat")
        else:
            new_mat = base_mat_name

        minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"] = da, db, bu, en, sp
        new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        has_bu = bool(bu and bu.lower() != "none")
        has_sp = bool(sp and sp.lower() != "none")
        if is_rigged and "skin" not in new_sh:
            if has_bu and has_tangent:
                new_sh = "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
            else:
                new_sh = "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
        elif (not is_rigged) and ("_skin" in new_sh or new_sh.startswith("skin_")) and ("noskin" not in new_sh):
            if has_bu and has_tangent:
                new_sh = "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
            else:
                new_sh = "specular_shader" if has_sp else "standart_shader_nobump_nospec"

        if new_sh != minfo["shader"]:
            rk = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[rk] = shader_rewrites.get(rk, 0) + 1

        if new_mat.lower() not in seen_mat:
            rec = bytearray()
            rec.extend(pack_tag(new_mat))
            rec.extend(struct.pack("<I", minfo["flags"]))
            rec.extend(pack_tag(new_sh))
            for tf in (da, db, bu, en, sp):
                rec.extend(pack_tag(tf))
            rec.extend(minfo["tail16"])
            mat_raws.append(bytes(rec))
            seen_mat.add(new_mat.lower())

        mat_rename[key] = new_mat
        return new_mat

    def ensure_mesh(src_key, orig_base, new_base_override=None, override_da=None, mat_tag=None):
        ckey = (src_key, orig_base.lower(), new_base_override or "", override_da or "")
        if ckey in mesh_rename:
            return mesh_rename[ckey]
        src = sources[src_key]
        brf_idx = src["brf_idx"]
        ci_mbb = src["ci_mbb"]
        real_base = src["ci_sec"]["mesh"].get(orig_base.lower())
        if not real_base and orig_base.lower() in ci_mbb:
            real_base = orig_base.lower()
        if not real_base:
            raise RuntimeError(f"[{src_key}] Missing mesh {orig_base!r}")

        target_base = new_base_override if new_base_override else f"{PREFIX}{src_key}_{orig_base.lower()}"
        submeshes = [sm for sm in ci_mbb.get(orig_base.lower(), []) if ".lod" not in sm.lower()]
        if not submeshes:
            submeshes = [real_base]

        for sm in submeshes:
            suffix = sm[len(orig_base):] if sm.lower().startswith(orig_base.lower() + ".") else ""
            new_sm = target_base + suffix
            minfo = brf_idx["mesh"][sm]
            _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
            new_mat = ensure_material(
                src_key, orig_mat, is_rigged, minfo["has_tangent"], override_da=override_da, mat_tag=mat_tag
            )
            if new_sm.lower() not in seen_mesh:
                rec = bytearray()
                rec.extend(pack_tag(new_sm))
                rec.extend(struct.pack("<I", mflags))
                rec.extend(pack_tag(new_mat))
                rec.extend(tail)
                mesh_raws.append(bytes(rec))
                seen_mesh.add(new_sm.lower())

        mesh_rename[ckey] = target_base
        return target_base

    veh_flags = "itp_type_horse|itp_disable_agent_sounds"
    quad_flags = "itp_type_horse|itp_merchandise|itp_disable_agent_sounds"
    specs = [
        # --- 1. K1 Swadia Motorcycles (1916 Powerplus + Police Black-Iron 97s) ---
        ("tp12", "lab_veh_powerplus_bike", "[MOTO/K1] Powerplus M1916 Big Twin Motorcycle", "bike1",
         None, None, None, veh_flags, "0", 3800,
         "weight(0)|abundance(30)|difficulty(3)|body_armor(20)|hit_points(165)|horse_speed(54)|horse_maneuver(48)|horse_charge(18)|horse_scale(100)",
         "imodbits_horse_good"),
        ("ww2", "lab_veh_moto97", "[MOTO/K1] Grid-Patrol Charcoal Motorcycle", "motto_97",
         "lab_veh_ww2_motto_97_police", tex_97_police, "police", veh_flags, "0", 4100,
         "weight(0)|abundance(25)|difficulty(3)|body_armor(24)|hit_points(180)|horse_speed(53)|horse_maneuver(46)|horse_charge(20)|horse_scale(100)",
         "imodbits_horse_good"),
        ("ww2", "lab_veh_moto97_sidecar", "[MOTO/K1] Grid-Patrol Charcoal Sidecar", "motto_97_2",
         "lab_veh_ww2_motto_97_2_police", tex_97_police, "police", veh_flags, "0", 4800,
         "weight(0)|abundance(20)|difficulty(3)|body_armor(30)|hit_points(215)|horse_speed(49)|horse_maneuver(42)|horse_charge(24)|horse_scale(100)",
         "imodbits_horse_good"),

        # --- 2. K3 Wild West Oxide-Rust & Brass Motorcycles (for upcoming K3) ---
        ("ww2", "lab_veh_moto97_rust", "[MOTO/K3] Badlands Oxide-Rust Motorcycle", "motto_97",
         "lab_veh_ww2_motto_97_rust", tex_97_rust, "rust", veh_flags, "0", 3900,
         "weight(0)|abundance(25)|difficulty(3)|body_armor(22)|hit_points(175)|horse_speed(55)|horse_maneuver(47)|horse_charge(20)|horse_scale(100)",
         "imodbits_horse_good"),
        ("ww2", "lab_veh_moto97_sidecar_rust", "[MOTO/K3] Badlands Rust-Brass Sidecar", "motto_97_2",
         "lab_veh_ww2_motto_97_2_rust", tex_97_rust, "rust", veh_flags, "0", 4600,
         "weight(0)|abundance(20)|difficulty(3)|body_armor(28)|hit_points(210)|horse_speed(50)|horse_maneuver(41)|horse_charge(25)|horse_scale(100)",
         "imodbits_horse_good"),

        # --- 3. K1 Valdemar Tank-Steed Variants + Servo-Spider (Quadruped/Octoped Clockwork) ---
        ("bw", "swad_tank_steed_black", "[SWAD/EL] Black-Iron Automaton Tank Steed", "tank_steed_1",
         "swad_tank_steed_black", tex_tank_black, "tank_black", quad_flags, "0", 9200,
         "weight(0)|abundance(10)|difficulty(3)|body_armor(82)|hit_points(330)|horse_speed(34)|horse_maneuver(34)|horse_charge(44)|horse_scale(104)",
         "imodbits_horse_good"),
        ("bw", "swad_tank_steed_blue", "[SWAD/EL] Collegium Steel-Blue Tank Steed", "tank_steed_1",
         "swad_tank_steed_blue", tex_tank_blue, "tank_blue", quad_flags, "0", 9500,
         "weight(0)|abundance(10)|difficulty(3)|body_armor(82)|hit_points(330)|horse_speed(35)|horse_maneuver(36)|horse_charge(42)|horse_scale(104)",
         "imodbits_horse_good"),
        ("bw", "lab_veh_servo_spider", "[MECH/K1] Brass-Iron Clockwork Servo-Spider", "mech_spider",
         None, None, None, quad_flags, "0", 5600,
         "weight(0)|abundance(20)|difficulty(3)|body_armor(42)|hit_points(240)|horse_speed(44)|horse_maneuver(52)|horse_charge(26)|horse_scale(100)",
         "imodbits_horse_good"),

        # --- 4. K2 Imperial Russian 1919 Kégresse Half-Track Snowmobiles (Repainted!) ---
        ("pc", "lab_veh_pc_snowmobile_white", "[MECH/K2] Kégresse 1919 Winter-White Half-Track", "gibson_hovercraftkarabine2",
         "lab_veh_pc_snow_white", tex_snow_white, "snow_white", veh_flags, "0", 5200,
         "weight(0)|abundance(25)|difficulty(4)|body_armor(36)|hit_points(230)|horse_speed(48)|horse_maneuver(42)|horse_charge(28)|horse_scale(106)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_snowmobile_black", "[MECH/K2] Kégresse Coal-Iron Steam Sled", "blade_runner_hovers",
         "lab_veh_pc_snow_black", tex_snow_black, "snow_black", veh_flags, "0", 5400,
         "weight(0)|abundance(25)|difficulty(4)|body_armor(38)|hit_points(240)|horse_speed(47)|horse_maneuver(42)|horse_charge(30)|horse_scale(106)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_snowmobile_armored", "[MECH/K2] Kégresse Crimson-Iron Armored Sled", "punisher_ride",
         "lab_veh_pc_snow_armored", tex_snow_armored, "snow_armored", veh_flags, "0", 6200,
         "weight(0)|abundance(15)|difficulty(4)|body_armor(44)|hit_points(260)|horse_speed(45)|horse_maneuver(40)|horse_charge(34)|horse_scale(104)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_snowmobile_majesty", "[MECH/K2] Kégresse Frost-Slate Scout Sled", "hovercraft_majesty",
         "lab_veh_pc_snow_majesty", tex_snow_majesty, "snow_majesty", veh_flags, "0", 5800,
         "weight(0)|abundance(15)|difficulty(4)|body_armor(40)|hit_points(250)|horse_speed(47)|horse_maneuver(42)|horse_charge(32)|horse_scale(104)",
         "imodbits_horse_good"),

        # --- 5. Clockwork / Heavy Iron Beasts (Repainted Brass + Cast Iron + Oxide Rust!) ---
        ("pc", "lab_veh_pc_mech_wolf", "[MECH/K2] Black-Iron Clockwork Wolf", "mechanical_wolf",
         "lab_veh_pc_brass_wolf", tex_brass_wolf, "brass_wolf", veh_flags, "0", 3400,
         "weight(0)|abundance(35)|difficulty(3)|body_armor(32)|hit_points(195)|horse_speed(47)|horse_maneuver(50)|horse_charge(22)|horse_scale(125)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mech_bear", "[MECH/K2] Tsar Heavy Iron-Brass Steam Bear", "mechanical_bear",
         "lab_veh_pc_brass_bear", tex_brass_bear, "brass_bear", veh_flags, "0", 6200,
         "weight(0)|abundance(15)|difficulty(5)|body_armor(48)|hit_points(275)|horse_speed(39)|horse_maneuver(38)|horse_charge(38)|horse_scale(120)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mechwarg_std", "[MECH/K2] Black-Iron Automaton Hound", "mechwarg_ll",
         None, None, None, veh_flags, "0", 4600,
         "weight(0)|abundance(25)|difficulty(4)|body_armor(38)|hit_points(225)|horse_speed(45)|horse_maneuver(48)|horse_charge(28)|horse_scale(106)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mechwarg_off", "[MECH/K2] Red-Ember Core Black-Iron Hound", "mechwarg_ll_officer",
         "lab_veh_pc_mechwarg_off", tex_mechwarg_off, "mw_off", veh_flags, "0", 6600,
         "weight(0)|abundance(18)|difficulty(5)|body_armor(46)|hit_points(265)|horse_speed(44)|horse_maneuver(46)|horse_charge(34)|horse_scale(110)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mechwarg_cmd", "[MECH/K2] Metzengerstein Furnace-Core Hound", "mechwarg_ll_commander",
         "lab_veh_pc_mechwarg_cmd", tex_mechwarg_cmd, "mw_cmd", veh_flags, "0", 7400,
         "weight(0)|abundance(12)|difficulty(5)|body_armor(50)|hit_points(285)|horse_speed(44)|horse_maneuver(46)|horse_charge(36)|horse_scale(112)",
         "imodbits_horse_good"),

        # --- 6. Reserved Repainted Clockwork Pool for K3/K4/K5 ---
        ("pc", "lab_veh_pc_mech_goat", "[MECH/RES] Clockwork Engineer Goat (Brass-Iron)", "mechanical_goat",
         "lab_veh_pc_brass_goat", tex_brass_goat, "brass_goat", veh_flags, "0", 3500,
         "weight(0)|abundance(30)|difficulty(2)|body_armor(28)|hit_points(175)|horse_speed(49)|horse_maneuver(54)|horse_charge(20)|horse_scale(96)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mech_megadoton", "[MECH/RES] Clockwork Brass-Iron Ram", "mechanical_sheep",
         "lab_veh_pc_brass_ram", tex_brass_goat, "brass_goat", veh_flags, "0", 5400,
         "weight(0)|abundance(15)|difficulty(4)|body_armor(40)|hit_points(260)|horse_speed(41)|horse_maneuver(45)|horse_charge(36)|horse_scale(110)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_techno_spider", "[MECH/RES] Cast-Iron & Brass Clockwork Arachnid", "techno_spider",
         "lab_veh_pc_brass_spider", tex_brass_spider, "brass_spider", veh_flags, "0", 5600,
         "weight(0)|abundance(20)|difficulty(3)|body_armor(36)|hit_points(230)|horse_speed(50)|horse_maneuver(54)|horse_charge(25)|horse_scale(122)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mech_camel_blue", "[MECH/RES] Brass-Iron Mechanical Camel", "inquisitor_camel",
         "lab_veh_pc_brass_camel", tex_brass_camel, "brass_camel", veh_flags, "0", 3800,
         "weight(0)|abundance(20)|difficulty(3)|body_armor(30)|hit_points(205)|horse_speed(43)|horse_maneuver(44)|horse_charge(26)|horse_scale(100)",
         "imodbits_horse_good"),
        ("pc", "lab_veh_pc_mech_camel_green", "[MECH/RES] Rust-Iron Mechanical Camel", "inquisitor_camel_green",
         "lab_veh_pc_rust_camel", tex_rust_camel, "rust_camel", veh_flags, "0", 3800,
         "weight(0)|abundance(20)|difficulty(3)|body_armor(30)|hit_points(205)|horse_speed(43)|horse_maneuver(44)|horse_charge(26)|horse_scale(100)",
         "imodbits_horse_good"),
    ]

    generated_lines = [
        "# Auto-generated by tools/pack_lab_vehicles.py",
        "from header_items import *",
        "",
        "imodbits_horse_good = imodbit_spirited | imodbit_heavy",
        "",
        "LAB_VEHICLES_ITEMS = [",
    ]
    manifest_entries = []

    for src_key, item_id, disp, mesh_base, m_ov, da_ov, mtag, iflags, cap, price, stats, imods in specs:
        new_m = ensure_mesh(src_key, mesh_base, new_base_override=m_ov, override_da=da_ov, mat_tag=mtag)
        generated_lines.append(
            f'  ["{item_id}", {disp!r}, [("{new_m}", 0)], {iflags}, {cap}, {price}, {stats}, {imods}],'
        )
        manifest_entries.append({
            "source_mod": src_key.upper(),
            "new_itm": "itm_" + item_id,
            "display_name": disp,
            "mesh": new_m,
            "repainted_da": da_ov,
        })

    generated_lines.append("]")
    generated_lines.append("")

    mat_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini_txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    if "load_mod_resource = lab_vehicles_mat" not in ini_txt:
        anchor = "load_mod_resource = vaegir_whiteguard_geo"
        assert anchor in ini_txt, f"Missing anchor {anchor} in module.ini"
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = lab_vehicles_mat\nload_mod_resource = lab_vehicles_geo",
            1,
        )
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(ini_txt)

    py_path = os.path.join(MS_DIR, "lab_vehicles_items.py")
    with open(py_path, "w", encoding="utf-8") as f:
        f.write("\n".join(generated_lines))

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN LAB VEHICLES IMPORT ==="
    end_mk = "# === END LAB VEHICLES IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?", "", mi, flags=re.DOTALL)
    if "from lab_vehicles_items import LAB_VEHICLES_ITEMS" not in mi:
        mi = "from lab_vehicles_items import LAB_VEHICLES_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + LAB_VEHICLES_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi)

    man_path = os.path.join(TOOLS_DIR, "lab_vehicles_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("=== Lab Vehicles Repaint & Pack Done ===")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
