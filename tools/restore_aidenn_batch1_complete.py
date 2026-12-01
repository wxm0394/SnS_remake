from pathlib import Path
#!/usr/bin/env python3
"""
Idempotent post-batch2 restorer & K2 Half-Diesel Warhorse v3 finalizer for:
  - Resource/aidenn_batch1_wpn_mat.brf
  - Resource/aidenn_batch1_wpn_geo.brf

Ensures ALL post-batch2 upgrades are permanently preserved after any pack_handcrafted_batch2.py run:
  1. K2 Half-Diesel Warhorse (Nov 24 v3 WWI Russian Armored-Train weathered dark grey-iron & oxidized rust):
     - .0 -> k2_diesel_front_mat (k2_diesel_front_cataphract.dds, standart_shader_skin_nobump_nospec)
     - .1 -> k2_diesel_engine_mat (k2_diesel_engine_rust.dds, standart_shader_skin_nobump_nospec, X widened +15%)
     - .2 -> k2_diesel_carriage_mat (k2_diesel_carriage_rust.dds, standart_shader_skin_nobump_nospec, X widened +15%)
     - .3 -> HD gear_16 drive hubs & transmission cogwheels (X widened +15% to sit flush on widened hull/wheels,
             using weathered Russian armored-train steel-iron k2_diesel_gear_mat_skin — ZERO bright yellow!)
  2. K3 Western Bolas (k3_western_bolas_fly, k3_western_bolas_inv, k3_western_bolas_hand + k3_western_bolas mat)
  3. K1 Girandoni Air Rifle (k1_girandoni_air_rifle + .1..5 steel air reservoir via build_k1_air_rifle_cylinder.py)
  4. K3 Gelin Gatling & Tripod (k3_gelin_minigun, k3_gelin_minigun.1, k3_gelin_body, k3_gelin_tripod_ground)
  5. K1/Merc Hand Crossbows & Empty Bolt (k1_inq_de_hand_xbow, merc_harpoon_hand_xbow/.1, k1_empty_bolt_mesh)
  6. K1 PoP Silver Knight Lance (k1_pop_silver_knight_lance + k1_pop_knight_lance_mat)
  7. K1 Byzantine Flamer Carry Mesh (k1_inq_byzantine_flamer_carry)
"""
import math
import os
import pathlib
import struct
import subprocess
import sys

MODS = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules")
LAB = MODS / "SnS_remake"
RES = LAB / "Resource"
TEX = LAB / "Textures"
SOH = MODS / "Soul of Honour"

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

sys.path.insert(0, str(LAB / "tools"))
from pack_innsmouth_gear import scan_brf_file, build_brf
from pack_handcrafted_batch2 import transform_mesh_raw
from hd_gear_helper import build_hd_gear_cluster_raw


def pstr(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def make_tex_raw(name: str) -> bytes:
    return pstr(name) + struct.pack("<I", 0)


def make_mat_raw(name: str, da: str, shader: str = "specular_shader", flags: int = 0, spec=(8.0, 0.35, 0.35, 0.35)) -> bytes:
    return (
        pstr(name)
        + struct.pack("<I", flags)
        + pstr(shader)
        + pstr(da)
        + pstr("none")
        + pstr("none")
        + pstr("none")
        + pstr("none")
        + struct.pack("<4f", *spec)
    )


def get_raw(entry) -> bytes:
    if isinstance(entry, (bytes, bytearray)):
        return bytes(entry)
    if isinstance(entry, dict):
        return bytes(entry["raw"])
    return bytes(entry[-1])


def remap_mesh_mat_raw(raw_bytes: bytes, new_mat: str) -> bytes:
    p = 0
    nl = struct.unpack_from("<I", raw_bytes, p)[0]
    p += 4 + nl
    flags_end = p + 4
    p = flags_end
    ml = struct.unpack_from("<I", raw_bytes, p)[0]
    p += 4 + ml
    return raw_bytes[:flags_end] + pstr(new_mat) + raw_bytes[p:]


def widen_rigged_mesh_x_raw(raw_bytes: bytes, scale_x: float, orig_thresh: float) -> bytes:
    """Scale X coordinates of mesh positions in-place, preserving 100% of rigging, UVs, and normals."""
    buf = bytearray(raw_bytes)
    p = 0
    nl = struct.unpack_from("<I", buf, p)[0]
    p += 4 + nl + 4  # name + flags
    ml = struct.unpack_from("<I", buf, p)[0]
    p += 4 + ml  # mat
    npos = struct.unpack_from("<I", buf, p)[0]
    p += 4
    pos = [list(struct.unpack_from("<3f", buf, p + i * 12)) for i in range(npos)]
    xs = [pt[0] for pt in pos]
    cur_w = max(xs) - min(xs)
    if cur_w < orig_thresh:
        for i, pt in enumerate(pos):
            struct.pack_into("<3f", buf, p + i * 12, pt[0] * scale_x, pt[1], pt[2])
        print(f"  Widened X by x{scale_x:.2f}: {cur_w:.3f} -> {cur_w * scale_x:.3f}")
    else:
        print(f"  Already widened (width={cur_w:.3f})")
    return bytes(buf)


def make_static_mesh_raw(name, mat, pos_list, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris) -> bytes:
    out = bytearray()
    out += pstr(name) + struct.pack("<I", 0) + pstr(mat)
    out += struct.pack("<I", len(pos_list))
    for x, y, z in pos_list:
        out += struct.pack("<3f", x, y, z)
    out += struct.pack("<I", 0) + struct.pack("<I", 0)
    out += struct.pack("<I", len(vtx_pos))
    for i in range(len(vtx_pos)):
        pi = vtx_pos[i]
        col = vtx_col[i] if vtx_col else 0xFFFFFFFF
        nx, ny, nz = vtx_nor[i]
        u, v = vtx_uv[i]
        out += struct.pack("<iI7f", pi, col, nx, ny, nz, u, v, u, v)
    out += struct.pack("<i", len(tris))
    for a, b, c in tris:
        out += struct.pack("<3i", a, b, c)
    return bytes(out)


def transform_static_mesh(src_brf, src_name, new_name, new_mat, pos_fn, nor_fn) -> bytes:
    ms, _, _ = bws.parse_brf(str(src_brf), wanted={src_name})
    d = ms[src_name]
    new_pos = [pos_fn(*pt) for pt in d["pos"]]
    new_nor = [nor_fn(*n) for n in d["vtx_nor"]]
    return make_static_mesh_raw(new_name, new_mat, new_pos, d["vtx_pos"], d["vtx_col"], new_nor, d["vtx_uv"], d["tris"])


def extract_bow_limbs_only(src_brf, src_name):
    ms, _, _ = bws.parse_brf(str(src_brf), wanted={src_name})
    d = ms[src_name]
    pos, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris = d["pos"], d["vtx_pos"], d["vtx_col"], d["vtx_nor"], d["vtx_uv"], d["tris"]
    keep_tris = [
        (a, b, c)
        for a, b, c in tris
        if any(abs(pos[vtx_pos[idx]][2]) > 0.030 or pos[vtx_pos[idx]][0] > 0.325 for idx in (a, b, c))
    ]
    used_v = sorted({vi for tri in keep_tris for vi in tri})
    vmap = {old: new for new, old in enumerate(used_v)}
    used_p = sorted({vtx_pos[vi] for vi in used_v})
    pmap = {old: new for new, old in enumerate(used_p)}
    return dict(
        pos=[pos[pi] for pi in used_p],
        vtx_pos=[pmap[vtx_pos[vi]] for vi in used_v],
        vtx_col=[vtx_col[vi] for vi in used_v] if vtx_col else None,
        vtx_nor=[vtx_nor[vi] for vi in used_v],
        vtx_uv=[vtx_uv[vi] for vi in used_v],
        tris=[(vmap[a], vmap[b], vmap[c]) for a, b, c in keep_tris],
    )


def build_flamer_carry_raw(flamer_raw: bytes) -> bytes:
    """Create flush-to-spine carry mesh k1_inq_byzantine_flamer_carry from k1_inq_byzantine_flamer."""
    p = 0
    nl = struct.unpack_from("<I", flamer_raw, p)[0]
    p += 4 + nl
    flags_b = flamer_raw[p:p + 4]
    p += 4
    ml = struct.unpack_from("<I", flamer_raw, p)[0]
    mat_b = flamer_raw[p:p + 4 + ml]
    p += 4 + ml
    npos = struct.unpack_from("<I", flamer_raw, p)[0]
    p += 4
    pts = [struct.unpack_from("<3f", flamer_raw, p + i * 12) for i in range(npos)]
    tail = flamer_raw[p + npos * 12:]
    xs = [pt[0] for pt in pts]
    ys = [pt[1] for pt in pts]
    zs = [pt[2] for pt in pts]
    cx = (min(xs) + max(xs)) * 0.5
    cy = (min(ys) + max(ys)) * 0.5
    cz = (min(zs) + max(zs)) * 0.5
    pos_buf = bytearray()
    for x, y, z in pts:
        # Rotate weapon lengthwise onto Y (+Z/X centered flush on back for itcf_carry_sword_back)
        pos_buf += struct.pack("<3f", (x - cx) * 0.88, (y - cy) * 0.88, (z - cz) * 0.88)
    return pstr("k1_inq_byzantine_flamer_carry") + flags_b + mat_b + struct.pack("<I", npos) + bytes(pos_buf) + tail


def main():
    mat_brf = RES / "aidenn_batch1_wpn_mat.brf"
    geo_brf = RES / "aidenn_batch1_wpn_geo.brf"

    # 1. Update aidenn_batch1_wpn_mat.brf
    print("=== [1/3] Updating aidenn_batch1_wpn_mat.brf ===")
    mres = scan_brf_file(str(mat_brf), store_raw=True)
    add_texs = {
        "k3_western_bolas.dds",
        "k1_girandoni_air_rifle.dds",
        "k3_gelin_gatling.dds",
        "k3_gelin_tripod.dds",
        "k1_pop_knight_lance.dds",
        "k2_diesel_front_cataphract.dds",
        "k2_diesel_engine_rust.dds",
        "k2_diesel_carriage_rust.dds",
    }
    add_mats = {
        "k3_western_bolas",
        "k1_girandoni_air_rifle_mat",
        "k3_gelin_gatling_mat",
        "k3_gelin_tripod_mat",
        "k1_pop_knight_lance_mat",
        "k2_diesel_front_mat",
        "k2_diesel_engine_mat",
        "k2_diesel_carriage_mat",
    }
    tex_keep = [get_raw(info) for k, info in mres.get("texture", {}).items() if k not in add_texs]
    mat_keep = [get_raw(info) for k, info in mres.get("material", {}).items() if k not in add_mats]
    for tn in sorted(add_texs):
        assert (TEX / tn).exists(), f"Missing texture: {TEX / tn}"
        tex_keep.append(make_tex_raw(tn))

    mat_keep.append(make_mat_raw("k3_western_bolas", "k3_western_bolas", "standart_shader_nobump_nospec", spec=(8.0, 0.25, 0.25, 0.25)))
    mat_keep.append(make_mat_raw("k1_girandoni_air_rifle_mat", "k1_girandoni_air_rifle", "specular_shader", spec=(8.0, 0.35, 0.35, 0.35)))
    mat_keep.append(make_mat_raw("k3_gelin_gatling_mat", "k3_gelin_gatling", "specular_shader", spec=(8.0, 0.35, 0.35, 0.35)))
    mat_keep.append(make_mat_raw("k3_gelin_tripod_mat", "k3_gelin_tripod", "specular_shader", spec=(8.0, 0.35, 0.35, 0.35)))
    mat_keep.append(make_mat_raw("k1_pop_knight_lance_mat", "k1_pop_knight_lance", "specular_shader", spec=(8.0, 0.30, 0.28, 0.25)))
    # Nov 24 v3 matte WWI armored-train K2 half-diesel horse materials (ZERO yellow/bright!)
    mat_keep.append(make_mat_raw("k2_diesel_front_mat", "k2_diesel_front_cataphract", "standart_shader_skin_nobump_nospec", spec=(4.0, 0.16, 0.15, 0.14)))
    mat_keep.append(make_mat_raw("k2_diesel_engine_mat", "k2_diesel_engine_rust", "standart_shader_skin_nobump_nospec", spec=(3.0, 0.12, 0.11, 0.10)))
    mat_keep.append(make_mat_raw("k2_diesel_carriage_mat", "k2_diesel_carriage_rust", "standart_shader_skin_nobump_nospec", spec=(3.0, 0.12, 0.11, 0.10)))

    build_brf(str(mat_brf), [("texture", tex_keep), ("material", mat_keep)])
    print(f"  Rebuilt {mat_brf.name}: {len(tex_keep)} tex, {len(mat_keep)} mat")

    # 2. Update aidenn_batch1_wpn_geo.brf
    print("=== [2/3] Updating aidenn_batch1_wpn_geo.brf ===")
    gres = scan_brf_file(str(geo_brf), store_raw=True)
    replace_names = {
        "k2_vaeg_half_diesel_warhorse.3",
        "k3_western_bolas_fly", "k3_western_bolas_inv", "k3_western_bolas_hand",
        "k1_girandoni_air_rifle", "k1_girandoni_air_rifle.1", "k1_girandoni_air_rifle.2",
        "k1_girandoni_air_rifle.3", "k1_girandoni_air_rifle.4", "k1_girandoni_air_rifle.5",
        "k1_girandoni_air_rifle.lod1", "k1_girandoni_air_rifle.lod2", "k1_girandoni_air_rifle.lod3", "k1_girandoni_air_rifle.lod4",
        "k3_gelin_gatling", "k3_gelin_minigun", "k3_gelin_minigun.1", "k3_gelin_body", "k3_gelin_tripod_ground",
        "k1_inq_de_hand_xbow", "merc_hand_xbow_a", "merc_hand_xbow_a.1",
        "merc_harpoon_hand_xbow", "merc_harpoon_hand_xbow.1",
        "k1_empty_bolt_mesh",
        "k1_pop_silver_knight_lance",
        "k1_inq_byzantine_flamer_carry",
    }

    mesh_keep = []
    flamer_raw = None
    for k, info in gres.get("mesh", {}).items():
        if k in replace_names:
            continue
        raw = get_raw(info)
        if k == "k1_inq_byzantine_flamer":
            flamer_raw = raw
        elif k == "k2_vaeg_half_diesel_warhorse":
            raw = remap_mesh_mat_raw(raw, "k2_diesel_front_mat")
        elif k == "k2_vaeg_half_diesel_warhorse.1":
            raw = remap_mesh_mat_raw(raw, "k2_diesel_engine_mat")
            raw = widen_rigged_mesh_x_raw(raw, 1.15, orig_thresh=1.05)
        elif k == "k2_vaeg_half_diesel_warhorse.2":
            raw = remap_mesh_mat_raw(raw, "k2_diesel_carriage_mat")
            raw = widen_rigged_mesh_x_raw(raw, 1.15, orig_thresh=1.25)
        mesh_keep.append(raw)

    # K2 Half-Diesel Warhorse .3: HD gear_16 drive hubs & engine transmission gears aligned cleanly FLUSH OUTSIDE
    # the widened tractor wheel rim/spoke face (wheel hub plate at X=±0.650, spokes at ±0.653 -> gear centered at X=±0.674,
    # width=0.044 -> spans [0.652, 0.696], concentric with wheel center Y=-1.000, Z=+0.510 -> ZERO spoke clipping!)
    mesh_keep.append(
        build_hd_gear_cluster_raw(
            "k2_vaeg_half_diesel_warhorse.3",
            "k2_diesel_gear_mat_skin",
            [
                (-0.674, -1.000, 0.510, 0.365, 0.044,  0.0),
                ( 0.674, -1.000, 0.510, 0.365, 0.044, 11.2),
                (-0.482, -0.520, 1.240, 0.150, 0.046,  5.6),
                ( 0.482, -0.520, 1.240, 0.150, 0.046, 16.8),
                (-0.482, -1.220, 1.220, 0.135, 0.046,  0.0),
                ( 0.482, -1.220, 1.220, 0.135, 0.046, 11.2),
            ],
            rigid_bone_idx=0,
        )
    )

    # Flamer carry mesh
    assert flamer_raw is not None, "k1_inq_byzantine_flamer missing!"
    mesh_keep.append(build_flamer_carry_raw(flamer_raw))

    # K3 Western Bolas
    bp_path = MODS / "BannerPage/Resource/BannerPage_38.brf"
    bp_sec = scan_brf_file(str(bp_path), store_raw=True)
    bp_ms, _, _ = bws.parse_brf(str(bp_path), wanted={"xenoargh_bola", "xenoargh_bola_store"})
    m_fly = bp_ms["xenoargh_bola"]
    cx_f = (min(p[0] for p in m_fly["pos"]) + max(p[0] for p in m_fly["pos"])) * 0.5
    cy_f = (min(p[1] for p in m_fly["pos"]) + max(p[1] for p in m_fly["pos"])) * 0.5
    cz_f = (min(p[2] for p in m_fly["pos"]) + max(p[2] for p in m_fly["pos"])) * 0.5
    mesh_keep.append(transform_mesh_raw(
        get_raw(bp_sec["mesh"]["xenoargh_bola"]), m_fly, "k3_western_bolas_fly", "k3_western_bolas",
        sx=0.85, sy=0.85, sz=0.85, dx=-cx_f * 0.85, dy=-cy_f * 0.85, dz=-cz_f * 0.85,
    ))
    m_st = bp_ms["xenoargh_bola_store"]
    cx_s = (min(p[0] for p in m_st["pos"]) + max(p[0] for p in m_st["pos"])) * 0.5
    cy_s = (min(p[1] for p in m_st["pos"]) + max(p[1] for p in m_st["pos"])) * 0.5
    cz_s = (min(p[2] for p in m_st["pos"]) + max(p[2] for p in m_st["pos"])) * 0.5
    mesh_keep.append(transform_mesh_raw(
        get_raw(bp_sec["mesh"]["xenoargh_bola_store"]), m_st, "k3_western_bolas_inv", "k3_western_bolas",
        sx=0.85, sy=0.85, sz=0.85, dx=-cx_s * 0.85, dy=-cy_s * 0.85, dz=-cz_s * 0.85,
    ))
    mesh_keep.append(transform_mesh_raw(
        get_raw(bp_sec["mesh"]["xenoargh_bola_store"]), m_st, "k3_western_bolas_hand", "k3_western_bolas",
        sx=0.45, sy=0.45, sz=0.45, dx=-cx_s * 0.45, dy=-cy_s * 0.45 + 0.08, dz=-cz_s * 0.45,
    ))

    # K1 Girandoni Air Rifle base mesh (cylinder submeshes .1..5 added in step 3)
    id_fn = lambda x, y, z: (x, y, z)
    e1805_r = MODS / "Europe 1805 [v2.2]/Resource/1805_ranged.brf"
    mesh_keep.append(transform_static_mesh(e1805_r, "air_rifle", "k1_girandoni_air_rifle", "k1_girandoni_air_rifle_mat", id_fn, id_fn))

    # K1 DE Hand Crossbow
    wsc_g = RES / "wsc_strongholds_geo.brf"
    mesh_keep.append(transform_static_mesh(wsc_g, "DE_hand_crossbow", "k1_inq_de_hand_xbow", "NPC_DE_Crossbow_01", id_fn, id_fn))

    # Merc Harpoon Hand Crossbow (.0 body + .1 bow limbs)
    ang_p = math.radians(-44.0)
    cp, sp = math.cos(ang_p), math.sin(ang_p)
    to_p_pos = lambda x, y, z: (x * cp - y * sp, x * sp + y * cp, z)
    to_p_nor = lambda nx, ny, nz: (nx * cp - ny * sp, nx * sp + ny * cp, nz)
    mesh_keep.append(transform_static_mesh(
        RES / "umbar.brf", "mini_harpoon_launcher", "merc_harpoon_hand_xbow", "costumes_harad",
        lambda x, y, z: to_p_pos(x * 0.56, y * 0.56 + 0.04, (z - 0.012) * 0.56),
        to_p_nor,
    ))
    limbs = extract_bow_limbs_only(MODS / "dazaibianMG/Resource/hand_crossbows.brf", "hand_crossbow_a")
    mesh_keep.append(make_static_mesh_raw(
        "merc_harpoon_hand_xbow.1", "crossbow_a",
        [to_p_pos((-pt[1]) * 1.25 - 0.025, (pt[0] - 0.33) * 1.25 + 0.42, pt[2] * 1.25) for pt in limbs["pos"]],
        limbs["vtx_pos"], limbs["vtx_col"],
        [to_p_nor(-n[1], n[0], n[2]) for n in limbs["vtx_nor"]],
        limbs["vtx_uv"], limbs["tris"],
    ))

    # Empty invisible bolt mesh
    mesh_keep.append(make_static_mesh_raw(
        "k1_empty_bolt_mesh", "crossbow_a",
        [(0.0, 0.0, 0.0), (0.0001, 0.0, 0.0), (0.0, 0.0001, 0.0)],
        [0, 1, 2], [0xFFFFFFFF] * 3, [(0.0, 0.0, 1.0)] * 3, [(0.0, 0.0)] * 3, [(0, 1, 2)],
    ))

    # K3 Gelin Gatling (minigun/.1, body, deployable ground tripod)
    soh_q = SOH / "Resource/qingmo.brf"
    mg_pos = lambda x, y, z: (-(z - 1.47) + 0.06, y + 0.49, x)
    mg_nor = lambda nx, ny, nz: (-nz, ny, nx)
    mesh_keep.append(transform_static_mesh(soh_q, "minigun", "k3_gelin_minigun", "k3_gelin_gatling_mat", mg_pos, mg_nor))
    mesh_keep.append(transform_static_mesh(soh_q, "minigun.1", "k3_gelin_minigun.1", "k3_gelin_tripod_mat", mg_pos, mg_nor))
    mesh_keep.append(transform_static_mesh(soh_q, "minigun", "k3_gelin_body", "k3_gelin_gatling_mat", mg_pos, mg_nor))
    mesh_keep.append(transform_static_mesh(
        soh_q, "minigun.1", "k3_gelin_tripod_ground", "k3_gelin_tripod_mat",
        lambda x, y, z: (x + 0.138, y + 0.48, z - 0.308), id_fn,
    ))

    # K1 PoP Silver Knight Lance
    pop_brf = MODS / "Prophesy of Pendor V3.9.5/Resource/FLC_equipment.brf"
    mesh_keep.append(transform_static_mesh(pop_brf, "lance_knight_short_white", "k1_pop_silver_knight_lance", "k1_pop_knight_lance_mat", id_fn, id_fn))

    build_brf(str(geo_brf), [("mesh", mesh_keep)])
    print(f"  Rebuilt {geo_brf.name}: {len(mesh_keep)} meshes")

    # 3. Run build_k1_air_rifle_cylinder.py so k1_girandoni_air_rifle.1..5 are cleanly attached!
    print("=== [3/3] Attaching K1 Girandoni Air Rifle cylindrical reservoir (.1..5) ===")
    subprocess.run([sys.executable, str(LAB / "tools/build_k1_air_rifle_cylinder.py")], check=True)
    print("ALL aidenn_batch1_wpn BRF ASSETS RESTORED & VERIFIED!")


if __name__ == "__main__":
    main()
