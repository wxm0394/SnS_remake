#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack missing 3D meshes, collision bodies, sanitized materials, and exact-case DDS
textures for the Sargoth Full Overhaul + 1860s Orizaba Mountain Hamlet into:
  - Resource/sargoth_overhaul_mat.brf
  - Resource/sargoth_overhaul_geo.brf

Includes physical double-siding for 1866 El Paso Hotel thin partition walls
(interior_wall_01, interior_wall_door_01, interior_wall_windows_01, sgo_interior_ground_01)
using 1866_Ultimate_WB's authentic 1024x1024 interior_01.dds so no wall or ceiling
segment ever turns transparent from backface culling.
"""
import pathlib
import shutil
import struct
import sys

SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
GAME_DIR = SNS_DIR.parent.parent
MODS_DIR = SNS_DIR.parent
RES_DIR = SNS_DIR / "Resource"
TEX_DIR = SNS_DIR / "Textures"
WB_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

U1866_DIR = MODS_DIR / "1866_Ultimate_WB"
RVR_DIR = MODS_DIR / "Roverside"
ACW_DIR = MODS_DIR / "The American Civil War Mod Revived"

sys.path.insert(0, str(SNS_DIR / "tools"))
import build_naval_showcase_pack as bnp
from build_toledo_landmarks import pack_tag, write_full_brf
from import_tihr_naval_interiors import find_dds_file, parse_all_materials, sanitize_shader
from k4_upgrade_assets import make_tex_raw


def make_mesh_double_sided(flags4: bytes, rest: bytes) -> bytes:
    """
    Physically duplicate every vertex (with negated normal) and every triangle
    (with reversed winding) in a static BRF mesh body (`rest` starting at n_pos).
    Guarantees 100% solid double-sided rendering and proper front-face lighting
    on both sides of thin interior partition walls.
    """
    mf = struct.unpack("<I", flags4)[0]
    wb = bool(mf & 0x20000)
    tan = bool(mf & 0x10000)
    vstride = (28 + (13 if tan else 0)) if wb else 36

    o = 0
    pc = struct.unpack_from("<I", rest, o)[0]
    o += 4 + 12 * pc
    bc = struct.unpack_from("<I", rest, o)[0]
    if bc != 0:
        raise ValueError("make_mesh_double_sided only supports unrigged static meshes (bc==0)")
    o += 4
    ef = struct.unpack_from("<I", rest, o)[0]
    if ef != 0:
        raise ValueError("make_mesh_double_sided only supports single-frame static meshes (ef==0)")
    o += 4
    prefix = rest[:o]

    vc = struct.unpack_from("<I", rest, o)[0]
    o += 4
    verts_raw = rest[o : o + vstride * vc]
    o += vstride * vc

    tc = struct.unpack_from("<I", rest, o)[0]
    o += 4
    tris_raw = rest[o : o + 12 * tc]
    o += 12 * tc
    assert o == len(rest), f"Unexpected trailing bytes in static mesh: {o} vs {len(rest)}"

    # Build flipped vertices (negate normal nx, ny, nz at byte offset 8..20 in each vertex)
    flipped_verts = bytearray()
    for i in range(vc):
        vb = bytearray(verts_raw[i * vstride : (i + 1) * vstride])
        nx, ny, nz = struct.unpack_from("<3f", vb, 8)
        struct.pack_into("<3f", vb, 8, -nx, -ny, -nz)
        flipped_verts.extend(vb)

    # Build reversed-winding triangles referencing flipped vertices [vc .. 2*vc-1]
    rev_tris = bytearray()
    for i in range(tc):
        a, b, c = struct.unpack_from("<3I", tris_raw, i * 12)
        rev_tris.extend(struct.pack("<3I", a + vc, c + vc, b + vc))

    out = bytearray(prefix)
    out.extend(struct.pack("<I", vc * 2))
    out.extend(verts_raw)
    out.extend(flipped_verts)
    out.extend(struct.pack("<I", tc * 2))
    out.extend(tris_raw)
    out.extend(rev_tris)
    return bytes(out)


def main():
    print("[Sargoth Pack] Indexing existing SnS_remake + CommonRes...")
    existing_meshes, existing_bodies = bnp.index_source_brfs([WB_RES, RES_DIR])
    existing_mats = parse_all_materials([WB_RES, RES_DIR])
    existing_mats_lower = {k.lower(): k for k in existing_mats}

    for k in list(existing_bodies.keys()):
        if existing_bodies[k][0].name == "sargoth_overhaul_geo.brf":
            del existing_bodies[k]
    for k in list(existing_meshes.keys()):
        if existing_meshes[k][0].name == "sargoth_overhaul_geo.brf":
            del existing_meshes[k]

    # Tuple format: (src_mesh_base, out_mesh_base, body_name, double_sided, force_donor_mat)
    donor_specs = [
        (
            "1866",
            [U1866_DIR / "Resource", RVR_DIR / "Resource"],
            [U1866_DIR / "Textures", RVR_DIR / "Textures", TEX_DIR, WB_TEX],
            [
                ("rvr_city_basement_01", "rvr_city_basement_01", "bo_rvr_city_basement_01", False, False),
                ("rvr_city_storehouse_01", "rvr_city_storehouse_01", "bo_rvr_city_storehouse_01", False, False),
                ("interior_wall_01", "interior_wall_01", "bo_interior_wall_01", True, True),
                ("interior_wall_door_01", "interior_wall_door_01", "bo_interior_wall_door_01", True, True),
                ("interior_wall_windows_01", "interior_wall_windows_01", "bo_interior_wall_windows_01", True, True),
                ("interior_ground_01", "sgo_interior_ground_01", None, True, True),
                ("poster_5", "poster_5", None, False, True),
                ("steamboat", "steamboat", "bo_steamboat", False, True),
            ],
        ),
        (
            "acw",
            [ACW_DIR / "Resource"],
            [ACW_DIR / "Textures", TEX_DIR, WB_TEX],
            [
                ("boxing_ring_1", "boxing_ring_1", "bo_boxing_ring_1", False, False),
                (None, None, "bo_paddle_steamer", False, False),
                (None, None, "bo_clipper_steamer", False, False),
                (None, None, "bo_paddle_steam_ship", False, False),
            ],
        ),
    ]

    tex_recs = {}
    mat_recs = {}
    mesh_recs = []
    body_recs = {}
    copied_dds = []
    missing_dds = []

    def ensure_tex(src_tag: str, orig_stem: str, tex_dirs) -> str:
        clean = orig_stem.strip()
        if clean.lower().endswith(".dds"):
            clean = clean[:-4]
        if not clean or clean.lower() == "none":
            return "none"
        src_path = find_dds_file(clean, tex_dirs)
        if src_path is None:
            missing_dds.append((src_tag, orig_stem))
            return "none"
        new_stem = f"sgo_{src_tag}_{bnp.clean_id(clean)}"
        dst_path = TEX_DIR / f"{new_stem}.dds"
        # Always sync if missing or source differs in size (e.g. 1866 interior_01.dds 1024x1024)
        if not dst_path.is_file() or dst_path.stat().st_size != src_path.stat().st_size:
            shutil.copy2(src_path, dst_path)
            copied_dds.append(dst_path.name)
        if new_stem not in tex_recs:
            tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
        return new_stem

    for src_tag, res_dirs, tex_dirs, targets in donor_specs:
        print(f"\n[Sargoth Pack] Scanning donor: {src_tag}...")
        m_idx, b_idx = bnp.index_source_brfs(res_dirs)
        donor_mats = parse_all_materials(res_dirs)
        donor_mats_lower = {k.lower(): v for k, v in donor_mats.items()}

        def resolve_mat(orig_mat: str, force_donor: bool = False) -> str:
            ol = orig_mat.lower()
            if not force_donor and ol in existing_mats_lower and not ol.startswith("sgo_"):
                return existing_mats_lower[ol]
            new_mname = f"sgo_m_{src_tag}_{bnp.clean_id(orig_mat)}"
            if new_mname in mat_recs:
                return new_mname
            info = donor_mats.get(orig_mat) or donor_mats_lower.get(ol)
            if info is None:
                if ol in existing_mats_lower:
                    return existing_mats_lower[ol]
                raise RuntimeError(f"Material {orig_mat!r} not found in {src_tag} or SnS_remake!")
            da = ensure_tex(src_tag, info["d1"], tex_dirs)
            bp = ensure_tex(src_tag, info["bp"], tex_dirs)
            sp = ensure_tex(src_tag, info["sp"], tex_dirs)
            sh = sanitize_shader(info["shader"], has_bump=(bp != "none"), has_spec=(sp != "none"))
            if da == "none":
                sh = "simple_shader"
            if "nobump" in sh:
                bp = "none"
            if "nospec" in sh or sh in ("simple_shader", "bump_static"):
                sp = "none"
            mat_recs[new_mname] = (
                pack_tag(new_mname)
                + struct.pack("<I", info["flags"])
                + pack_tag(sh)
                + pack_tag(da)
                + pack_tag("none")
                + pack_tag(bp)
                + pack_tag("none")
                + pack_tag(sp)
                + info["tail16"]
            )
            print(f"    + Mat {new_mname} (from {orig_mat}: {info['shader']} -> {sh}, d1={da})")
            return new_mname

        for src_base, out_base, body_name, double_sided, force_donor_mat in targets:
            if src_base:
                bl = src_base.lower()
                if bl not in m_idx:
                    raise RuntimeError(f"Mesh {src_base} not found in {src_tag}")
                brf_p, exact_base = m_idx[bl]
                subs = bnp.extract_single_mesh_group(brf_p, bl)
                if not subs:
                    raise RuntimeError(f"Empty mesh extraction for {src_base}")
                ds_tag = " [DOUBLE-SIDED]" if double_sided else ""
                print(f"  + Mesh {out_base} <- {exact_base} ({len(subs)} submeshes from {brf_p.name}){ds_tag}")
                for idx, (old_sub, old_mat, flags4, rest) in enumerate(subs):
                    sub_nm = out_base if idx == 0 else f"{out_base}.{idx}"
                    final_mat = resolve_mat(old_mat, force_donor=force_donor_mat)
                    out_rest = make_mesh_double_sided(flags4, rest) if double_sided else rest
                    mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(final_mat) + out_rest)

            if body_name:
                b_low = body_name.lower()
                if b_low in existing_bodies:
                    print(f"  = Body {body_name} already in SnS_remake ({existing_bodies[b_low][0].name}), skipping")
                elif b_low not in b_idx:
                    print(f"  ! WARN: Body {body_name} not found in {src_tag}")
                else:
                    brf_p, exact_bn = b_idx[b_low]
                    raw_b = bnp.extract_single_body(brf_p, b_low)
                    if raw_b is not None:
                        body_recs[body_name] = pack_tag(body_name) + raw_b
                        existing_bodies[b_low] = (RES_DIR / "sargoth_overhaul_geo.brf", body_name)
                        print(f"  + Body {body_name} ({len(raw_b)}B from {brf_p.name})")

    mat_brf = RES_DIR / "sargoth_overhaul_mat.brf"
    geo_brf = RES_DIR / "sargoth_overhaul_geo.brf"
    write_full_brf(mat_brf, [("texture", list(tex_recs.values())), ("material", list(mat_recs.values()))])
    write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", list(body_recs.values()))])

    print("\n=== Sargoth Pack Summary ===")
    print(f"  {mat_brf.name}: {len(tex_recs)} textures, {len(mat_recs)} materials")
    print(f"  {geo_brf.name}: {len(mesh_recs)} submeshes, {len(body_recs)} bodies")
    print(f"  Synced DDS ({len(copied_dds)}): {copied_dds}")
    if missing_dds:
        print(f"  ! MISSING DDS ({len(missing_dds)}): {missing_dds}")


if __name__ == "__main__":
    main()
