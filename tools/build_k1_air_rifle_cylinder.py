from pathlib import Path
#!/usr/bin/env python3
"""
Kitbash a 100% external-mod pneumatic cylinder assembly (ZERO hand-modeled triangles)
onto `k1_girandoni_air_rifle` inside Resource/aidenn_batch1_wpn_{mat,geo}.brf.

External donor components:
  1. TLD (TLD_objects.brf :: khazad_dwarf_flask)
     -> Under-breech forged-steel high-pressure air reservoir flask (`k1_girandoni_air_rifle.1`)
  2. 1860s Old America 1.5 (1866_items.brf :: scope)
     -> Forward under-barrel heavy compressed-air cylinder (`k1_girandoni_air_rifle.2`)
     -> Right-side parallel Girandoni tubular ball-magazine / air-transfer pipe (`k1_girandoni_air_rifle.3`)
  3. 1860s Old America 1.5 (1866_items.brf :: spare_cylinder, largest connected component only)
     -> Breech fluted steel pressure-regulator valve drum (`k1_girandoni_air_rifle.4`)
  4. The American Civil War Mod Revived (user_interface_b.brf :: compass)
     -> Left-receiver antique brass pressure gauge (`k1_girandoni_air_rifle.5`)

Also strips old `k1_girandoni_air_rifle.lod1..4` so submeshes never vanish at medium/far distance.
Idempotent: preserves base `k1_girandoni_air_rifle` and all other weapons in `aidenn_batch1_wpn_*.brf`.
"""
import math
import pathlib
import shutil
import struct
import sys

import numpy as np
from PIL import Image

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
MODS_DIR = GAME_DIR / "Modules"
LAB_DIR = MODS_DIR / "SnS_remake"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(LAB_DIR / "tools"))
sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws
import fix_rigging_and_skin_shaders as frs
from build_toledo_landmarks import pack_tag, save_dds_full_mips, write_full_brf
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def keep_largest_component(md: dict) -> dict:
    """Keep only the largest connected triangle component (drops stray tiny floating fragments)."""
    tris = md["tris"]
    v2p = md["vtx_pos"]
    npos = len(md["pos"])
    adj = {i: set() for i in range(npos)}
    for a, b, c in tris:
        pa, pb, pc = v2p[a], v2p[b], v2p[c]
        adj[pa].update((pb, pc))
        adj[pb].update((pa, pc))
        adj[pc].update((pa, pb))
    seen = set()
    best = set()
    for i in range(npos):
        if i in seen or not adj[i]:
            continue
        comp = set()
        stack = [i]
        while stack:
            u = stack.pop()
            if u in comp:
                continue
            comp.add(u)
            for v in adj[u]:
                if v not in comp:
                    stack.append(v)
        seen |= comp
        if len(comp) > len(best):
            best = comp
    new_tris = [t for t in tris if v2p[t[0]] in best and v2p[t[1]] in best and v2p[t[2]] in best]
    out = dict(md)
    out["tris"] = new_tris
    return out


def pack_transformed_brf_mesh(md: dict, new_name: str, new_mat: str, M: np.ndarray, t: np.ndarray) -> bytes:
    """
    Transform a parsed BRF mesh dict (positions + normals, det(M) > 0) and serialize to
    standard Warband static mesh binary (flags=0x30000, stride=28, 100% Linux OpenGL safe).
    """
    assert np.linalg.det(M) > 0.0, f"Transform matrix for {new_name} must have positive determinant!"
    pos_arr = np.asarray(md["pos"], dtype=np.float64)
    pos_new = (pos_arr @ M.T) + t[None, :]

    inv_MT = np.linalg.inv(M).T
    n_arr = np.asarray(md["vtx_nor"], dtype=np.float64)
    n_new = n_arr @ inv_MT.T
    norms = np.linalg.norm(n_new, axis=1, keepdims=True)
    norms = np.where(norms < 1e-8, 1.0, norms)
    n_new = n_new / norms

    out = bytearray()
    out += pack_tag(new_name)
    out += struct.pack("<I", 0x20000)  # BRF_WB_MODEL_FORMAT (no tangent -> stride=28)
    out += pack_tag(new_mat)

    # Positions
    out += struct.pack("<I", len(pos_new))
    for p in pos_new:
        out += struct.pack("<3f", float(p[0]), float(p[1]), float(p[2]))

    # 0 rigging, 0 extra frames
    out += struct.pack("<II", 0, 0)

    # Vertices (stride 28: pos_idx(i32), col(u32), normal(3f), uv(2f))
    vtx_pos = md["vtx_pos"]
    vtx_col = md["vtx_col"]
    vtx_uv = md["vtx_uv"]
    out += struct.pack("<I", len(vtx_pos))
    for i in range(len(vtx_pos)):
        nx, ny, nz = n_new[i]
        u, v = vtx_uv[i]
        out += struct.pack("<iI3f2f", int(vtx_pos[i]), int(vtx_col[i]), float(nx), float(ny), float(nz), float(u), float(v))

    # Triangles
    tris = md["tris"]
    out += struct.pack("<I", len(tris))
    for a, b, c in tris:
        out += struct.pack("<3I", int(a), int(b), int(c))

    return bytes(out)


def build_pneumatic_submeshes():
    # 1. Copy & convert donor textures into full-mipmap Linux-safe DDS files
    tex_sources = [
        ("k1_airgun_flask.dds", "k1_airgun_flask_mat", MODS_DIR / "TLD" / "Textures" / "dwarf_flask.dds"),
        ("k1_airgun_tube.dds",  "k1_airgun_tube_mat",  MODS_DIR / "1860s Old America 1.5" / "Textures" / "enfield.dds"),
        ("k1_airgun_valve.dds", "k1_airgun_valve_mat", MODS_DIR / "1860s Old America 1.5" / "Textures" / "bacon.dds"),
        ("k1_airgun_gauge.dds", "k1_airgun_gauge_mat", MODS_DIR / "The American Civil War Mod Revived" / "Textures" / "acw_compass.dds"),
    ]
    new_tex_names = {t for t, _, _ in tex_sources}
    new_mat_names = {m for _, m, _ in tex_sources}
    new_tex_recs = []
    new_mat_recs = []
    for dst_dds, mat_name, src_path in tex_sources:
        im = Image.open(src_path).convert("RGB")
        if dst_dds == "k1_airgun_flask.dds":
            # Convert warm tan cork/leather accents on TLD dwarf flask into dark tarnished brass/iron
            arr = np.asarray(im, dtype=np.float32)
            warm = arr[..., 0] - arr[..., 2]
            cork = (warm > 32.0) & (arr[..., 0] > 95.0)
            lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
            arr[cork, 0] = np.clip(lum[cork] * 0.62, 32, 118)
            arr[cork, 1] = np.clip(lum[cork] * 0.56, 30, 106)
            arr[cork, 2] = np.clip(lum[cork] * 0.44, 24, 86)
            im = Image.fromarray(arr.astype(np.uint8), "RGB")
        save_dds_full_mips(im, TEX_DIR / dst_dds, comp="dxt1")
        new_tex_recs.append(make_tex_raw(dst_dds))
        new_mat_recs.append(
            make_mat_raw(
                mat_name,
                0,
                "standart_shader_nobump_nospec",
                dst_dds[:-4],
                spec_coef=18.0,
                sr=0.45,
                sg=0.45,
                sb=0.42,
            )
        )

    # Also ensure base rifle texture has full Linux-safe mipmaps (was mips=1)
    base_dds = TEX_DIR / "k1_girandoni_air_rifle.dds"
    if base_dds.exists():
        with open(base_dds, "rb") as _f:
            _mips = struct.unpack_from("<I", _f.read(32), 28)[0]
        if _mips <= 1:
            save_dds_full_mips(Image.open(base_dds).convert("RGB"), base_dds, comp="dxt1")

    # 2. Load donor meshes via bws.parse_brf (handles both M&B 1.011 & Warband BRFs cleanly)
    tld_ms = bws.parse_brf(str(MODS_DIR / "TLD" / "Resource" / "TLD_objects.brf"))[0]
    o1860_ms = bws.parse_brf(str(MODS_DIR / "1860s Old America 1.5" / "Resource" / "1866_items.brf"))[0]
    acw_ms = bws.parse_brf(str(MODS_DIR / "The American Civil War Mod Revived" / "Resource" / "user_interface_b.brf"))[0]

    flask_md = tld_ms["khazad_dwarf_flask"]
    scope_md = o1860_ms["scope"]
    valve_md = keep_largest_component(o1860_ms["spare_cylinder"])
    gauge_md = acw_ms["compass"]

    submeshes = []

    # Helper to center a donor mesh before linear transform
    def make_affine(md, M_lin, target_center):
        P = np.asarray(md["pos"], dtype=np.float64)
        c0 = 0.5 * (P.min(axis=0) + P.max(axis=0))
        t = np.asarray(target_center, dtype=np.float64) - (M_lin @ c0)
        return M_lin, t

    # .1: Under-breech forged-steel high-pressure reservoir flask (TLD khazad_dwarf_flask)
    # Donor: X=[-0.012,0.012] (0.024m flat thickness), Y=[-0.065,0.080] (0.145m engraved face width), Z=[-0.013,0.193] (+Z neck)
    # Orient smooth engraved Y-face vertically (rifle X) and thickness X horizontally (rifle Z), +Z neck pointing forward (+Y)!
    # Matrix [[0, sy, 0], [0, 0, sz], [sx, 0, 0]] has det = +sx*sy*sz > 0 (right-handed, smooth forged sides facing left/right!).
    M_flask = np.array([
        [0.00, 0.44, 0.00],
        [0.00, 0.00, 1.06],
        [2.45, 0.00, 0.00],
    ], dtype=np.float64)
    M1, t1 = make_affine(flask_md, M_flask, target_center=(+0.003, +0.270, 0.000))
    submeshes.append(pack_transformed_brf_mesh(flask_md, "k1_girandoni_air_rifle.1", "k1_airgun_flask_mat", M1, t1))

    # .2: Forward under-barrel heavy compressed-air cylinder (1860s scope)
    # Circular ~0.048m dia x 0.51m long, coaxial with flask neck & tucked dead-flush under fore-end (X=+0.006, Y=+0.30..+0.81m)!
    M_cyl = np.diag([1.40, 0.90, 1.96])
    M2, t2 = make_affine(scope_md, M_cyl, target_center=(+0.006, +0.555, 0.000))
    submeshes.append(pack_transformed_brf_mesh(scope_md, "k1_girandoni_air_rifle.2", "k1_airgun_tube_mat", M2, t2))

    # .3: Right-side parallel Girandoni tubular ball-magazine / air-transfer pipe (1860s scope)
    # Slim ~0.022m dia x 0.67m long hugging right barrel flank (X=-0.046, Z=+0.023, Y=+0.11..+0.78m)
    M_pipe = np.diag([0.62, 1.18, 0.88])
    M3, t3 = make_affine(scope_md, M_pipe, target_center=(-0.046, +0.445, +0.023))
    submeshes.append(pack_transformed_brf_mesh(scope_md, "k1_girandoni_air_rifle.3", "k1_airgun_tube_mat", M3, t3))

    # .4: Breech fluted steel pressure-regulator valve drum (1860s spare_cylinder, cleaned)
    # Aligned straight inline with the right-side Girandoni transfer pipe (X=-0.042, Y=+0.155, Z=+0.020)
    ang = math.radians(-38.0)  # level revolver cylinder axis parallel to rifle Y barrel axis
    ca, sa = math.cos(ang), math.sin(ang)
    R_val = np.array([
        [ ca, -sa, 0.0],
        [ sa,  ca, 0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    M_val = R_val @ np.diag([0.62, 0.72, 0.78])
    M4, t4 = make_affine(valve_md, M_val, target_center=(-0.042, +0.165, +0.020))
    submeshes.append(pack_transformed_brf_mesh(valve_md, "k1_girandoni_air_rifle.4", "k1_airgun_valve_mat", M4, t4))

    # .5: Left-receiver antique brass pressure gauge (ACW Revived compass)
    # Donor: X=[-0.066,0.066], Y=[-0.085,0.066] (ring loop at -Y), Z=[-0.002,0.014] (+Z is dial face)
    # Rotate so dial faces -Z (left flank) AND ring loop tucks upward (-X) cleanly inside receiver wood!
    M_gauge = np.array([
        [0.00,  0.34,  0.00],
        [0.34,  0.00,  0.00],
        [0.00,  0.00, -0.34],
    ], dtype=np.float64)
    # Note: det([[0,1,0],[1,0,0],[0,0,-1]]) = +1 > 0! Dial faces -Z, ring loop (-Y) goes to -X (up into wood)!
    M5, t5 = make_affine(gauge_md, M_gauge, target_center=(-0.036, +0.128, -0.023))
    submeshes.append(pack_transformed_brf_mesh(gauge_md, "k1_girandoni_air_rifle.5", "k1_airgun_gauge_mat", M5, t5))

    return new_tex_names, new_mat_names, new_tex_recs, new_mat_recs, submeshes


def main():
    mat_brf = RES_DIR / "aidenn_batch1_wpn_mat.brf"
    geo_brf = RES_DIR / "aidenn_batch1_wpn_geo.brf"

    # One-time safety backup before first modification
    for p in (mat_brf, geo_brf):
        bak = p.with_suffix(".brf.pre_airgun_cyl")
        if not bak.exists():
            shutil.copy2(p, bak)

    new_tex_names, new_mat_names, new_tex_recs, new_mat_recs, submeshes = build_pneumatic_submeshes()

    # Update aidenn_batch1_wpn_mat.brf idempotently
    mat_secs = frs.parse_brf(str(mat_brf), stop_on_unknown=True)
    kept_tex = []
    kept_mat = []
    for st, recs in mat_secs:
        if st == "texture":
            kept_tex.extend(r["raw"] for r in recs if r["name"] not in new_tex_names)
        elif st == "material":
            kept_mat.extend(r["raw"] for r in recs if r["name"] not in new_mat_names)
    kept_tex.extend(new_tex_recs)
    kept_mat.extend(new_mat_recs)
    write_full_brf(mat_brf, [("texture", kept_tex), ("material", kept_mat)])

    # Update aidenn_batch1_wpn_geo.brf idempotently (keep base k1_girandoni_air_rifle, replace .1..5, strip old .lod*)
    geo_secs = frs.parse_brf(str(geo_brf), stop_on_unknown=True)
    kept_meshes = []
    inserted = False
    for st, recs in geo_secs:
        if st != "mesh":
            continue
        for r in recs:
            nm = r["name"]
            if nm.startswith("k1_girandoni_air_rifle."):
                # Drop old .lod1..4 and any previous .1..5 from earlier runs
                continue
            kept_meshes.append(r["raw"])
            if nm == "k1_girandoni_air_rifle":
                kept_meshes.extend(submeshes)
                inserted = True
    assert inserted, "Base mesh k1_girandoni_air_rifle not found in aidenn_batch1_wpn_geo.brf!"
    write_full_brf(geo_brf, [("mesh", kept_meshes)])
    print(f"Updated {mat_brf.name} ({len(kept_tex)} tex, {len(kept_mat)} mat) & {geo_brf.name} ({len(kept_meshes)} meshes; +5 external pneumatic submeshes, old LODs stripped).")


if __name__ == "__main__":
    main()
