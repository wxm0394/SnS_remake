#!/usr/bin/env python3
"""
Pack K1 17th-Century Plague Doctor Beak Mask (glove-slot _L/_R/_Lx + full hat/hood/robe set from World of Vasnar)
AND Burker's Chloroform-Soaked Rag + Amber CHCl3 Vial (itm_burker_chloroform_rag) into:
  - Resource/k1_plague_doctor_mat.brf
  - Resource/k1_plague_doctor_geo.brf
  - Textures/k1_pd_*.dds & Textures/burker_chloroform_rag*.dds (all with full DDS mipmaps)
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/wxm/Downloads")
import blender_warband_sco as bws

GAME_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game"
MOD_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
WOV_DIR = os.path.join(GAME_DIR, "Modules", "World of Vasnar")

sys.path.insert(0, os.path.join(MOD_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from pack_bnw_k1_female_walker import load_core_shaders, safe_shader


def save_uncompressed_rgba_dds_with_mips(pil_img, dst_dds):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "tmp.png")
        pil_img.save(p)
        subprocess.run(["convert", p, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=9", dst_dds], check=True)

OUTPUT_BRFS = ("k1_plague_doctor_mat.brf", "k1_plague_doctor_geo.brf")
PREFIX = "k1_pd_"

MESH_MAP = {
    "plague_doctor_hat_a": "k1_plague_doctor_hat_a",
    "plague_doctor_hat_b": "k1_plague_doctor_hat_b",
    "plague_doctor_hat_c": "k1_plague_doctor_hat_c",
    "plague_doctor_robe_a": "k1_plague_doctor_robe_a",
    "plague_doctor_robe_brown_a": "k1_plague_doctor_robe_brown",
}


def extract_wov_meshes(brf_path, wanted_bases):
    data = open(brf_path, "rb").read()
    r = bws._R(data)
    found = []
    while r.o < len(data):
        tag = r.tag().strip().lower()
        if not tag or tag == "end":
            break
        if tag == "rfver":
            r.skip(4)
        elif tag == "texture":
            for _ in range(r.u32()):
                r.tag()
                r.skip(4)
        elif tag == "shader":
            for _ in range(r.u32()):
                r.tag()
                r.skip(8)
                r.tag()
                for _ in range(r.u32()):
                    r.tag()
                r.skip(16 * r.u32())
        elif tag == "material":
            for _ in range(r.u32()):
                r.tag()
                r.skip(4)
                for _ in range(6):
                    r.tag()
                r.skip(16)
        elif tag == "mesh":
            for _ in range(r.u32()):
                name = r.tag()
                mflags = r.u32()
                mat = r.tag()
                tail_start = r.o
                pos_cnt = r.u32()
                r.skip(12 * pos_cnt)
                bone_cnt = r.u32()
                r.o = tail_start
                base = name.split(".")[0]
                want_geom = (name == "plague_doctor_hat_a.2")
                geom = bws._parse_mesh_body(r, mflags, want_geom)
                tail_end = r.o
                if base in wanted_bases:
                    found.append({
                        "name": name,
                        "base": base,
                        "flags": mflags,
                        "mat": mat,
                        "tail": data[tail_start:tail_end],
                        "is_rigged": bone_cnt > 0,
                        "has_tangent": bool(mflags & bws.BRF_WB_TANGENT_SPACE),
                        "pos_cnt": pos_cnt,
                        "bone_cnt": bone_cnt,
                        "geom": geom if want_geom else None,
                    })
        else:
            break
    return found


def extract_hand_meshes_from_innsmouth():
    """Extract inns_be_gasmask_german_L and inns_be_gasmask_german_R raw mesh tails."""
    brf_path = os.path.join(MOD_DIR, "Resource", "innsmouth_gear_geo.brf")
    data = open(brf_path, "rb").read()
    r = bws._R(data)
    out = {}
    while r.o < len(data):
        tag = r.tag().strip().lower()
        if not tag or tag == "end":
            break
        if tag == "rfver":
            r.skip(4)
        elif tag == "mesh":
            for _ in range(r.u32()):
                name = r.tag()
                mflags = r.u32()
                mat = r.tag()
                tail_start = r.o
                bws._parse_mesh_body(r, mflags, False)
                tail_end = r.o
                if name in ("inns_be_gasmask_german_L", "inns_be_gasmask_german_R"):
                    out[name] = (mflags, mat, data[tail_start:tail_end])
        else:
            break
    return out


def pack_beak_mask_lx_record(mesh_name, mat_name, geom):
    """
    Build k1_inq_plague_beak_gauntlet_Lx from plague_doctor_hat_a.2 geometry:
    Transform from full-skeleton head armature coordinates (X[-0.10,0.10], Y[0.06,0.29], Z[1.53,1.75])
    into Warband glove-slot Bone-9 (_Lx) coordinates matching inns_be_gasmask_german_Lx:
      new_x = old_y - 0.02
      new_y = -0.4847 - old_x
      new_z = old_z - 1.48
      (nx, ny, nz) -> (ny, -nx, nz)
    All vertices bound 100% to Bone 9 (hb_head).
    """
    pos = geom["pos"]
    vtx_pos = geom["vtx_pos"]
    vtx_col = geom["vtx_col"]
    vtx_nor = geom["vtx_nor"]
    vtx_uv = geom["vtx_uv"]
    tris = geom["tris"]

    rec = bytearray()
    rec.extend(pack_tag(mesh_name))
    # Use standard rfver=1 flags=0x30000 (BRF_WB_MODEL_FORMAT=0x20000 without tangent) -> flags=0x20000
    rec.extend(struct.pack("<I", 0x20000))
    rec.extend(pack_tag(mat_name))

    # 1. Positions
    rec.extend(struct.pack("<I", len(pos)))
    for x, y, z in pos:
        nx = y - 0.02
        ny = -0.4847 - x
        nz = z - 1.48
        rec.extend(struct.pack("<3f", nx, ny, nz))

    # 2. Rigging: 1 bone (bone_id = 9, hb_head), all pos_cnt vertices weight 1.0
    rec.extend(struct.pack("<I", 1))
    rec.extend(struct.pack("<II", 9, len(pos)))
    for vi in range(len(pos)):
        rec.extend(struct.pack("<If", vi, 1.0))

    # 3. Vertex animation frames: 0
    rec.extend(struct.pack("<I", 0))

    # 4. Vertices (wb_fmt=True, tangent=False -> pi:i32, col:u32, norm:3f, u:f32, v:f32)
    rec.extend(struct.pack("<I", len(vtx_pos)))
    for pi, col, (nx, ny, nz), (u, v) in zip(vtx_pos, vtx_col, vtx_nor, vtx_uv):
        rnx = ny
        rny = -nx
        rnz = nz
        rec.extend(struct.pack("<iI3f2f", pi, col, rnx, rny, rnz, u, v))

    # 5. Triangles
    rec.extend(struct.pack("<I", len(tris)))
    for i0, i1, i2 in tris:
        rec.extend(struct.pack("<3i", i0, i1, i2))

    return bytes(rec)


def build_chloroform_rag_geometry_and_textures():
    """
    Procedurally generate the 3D mesh + 512x512 diffuse/specular textures for
    itm_burker_chloroform_rag (闷杀者的氯仿手帕):
      - Part 1 (UV V in [0.02, 0.48]): crumpled, folded, chloroform-dampened off-white linen handkerchief pad
        held in the fighter's palm at Y in [-0.03, 0.14], Z in [-0.04, 0.13], X in [-0.045, 0.045].
      - Part 2 (UV V in [0.52, 0.98]): small dark-amber apothecary CHCl3 chloroform bottle with cork stopper
        clutched alongside the cloth pad at X=-0.028, Y in [-0.02, 0.06], Z in [-0.06, 0.08].
    """
    pos = []
    vtx_pos = []
    vtx_nor = []
    vtx_uv = []
    tris = []

    def add_grid_patch(nx_grid, nz_grid, eval_fn):
        base_pi = len(pos)
        base_vi = len(vtx_pos)
        pts = np.zeros((nz_grid, nx_grid, 3), dtype=np.float64)
        uvs = np.zeros((nz_grid, nx_grid, 2), dtype=np.float64)
        for j in range(nz_grid):
            v_t = j / (nz_grid - 1)
            for i in range(nx_grid):
                u_t = i / (nx_grid - 1)
                p, uv = eval_fn(u_t, v_t)
                pts[j, i] = p
                uvs[j, i] = uv
                pos.append(tuple(p))

        # Compute smooth normals
        norms = np.zeros_like(pts)
        for j in range(nz_grid):
            j0, j1 = max(0, j - 1), min(nz_grid - 1, j + 1)
            for i in range(nx_grid):
                i0, i1 = max(0, i - 1), min(nx_grid - 1, i + 1)
                du = pts[j, i1] - pts[j, i0]
                dv = pts[j1, i] - pts[j0, i]
                n = np.cross(du, dv)
                ln = np.linalg.norm(n)
                norms[j, i] = n / ln if ln > 1e-8 else (0.0, 1.0, 0.0)

        # Front side + back side of folded cloth pad
        for side in (1.0, -1.0):
            s_base_vi = len(vtx_pos)
            s_base_pi = len(pos) if side < 0 else base_pi
            if side < 0:
                for j in range(nz_grid):
                    for i in range(nx_grid):
                        p_back = pts[j, i] - norms[j, i] * 0.012
                        pos.append(tuple(p_back))
            for j in range(nz_grid):
                for i in range(nx_grid):
                    pi = s_base_pi + j * nx_grid + i
                    vtx_pos.append(pi)
                    vtx_nor.append(tuple(norms[j, i] * side))
                    vtx_uv.append(tuple(uvs[j, i]))
            for j in range(nz_grid - 1):
                for i in range(nx_grid - 1):
                    v00 = s_base_vi + j * nx_grid + i
                    v10 = v00 + 1
                    v01 = v00 + nx_grid
                    v11 = v01 + 1
                    if side > 0:
                        tris.append((v00, v10, v11))
                        tris.append((v00, v11, v01))
                    else:
                        tris.append((v00, v11, v10))
                        tris.append((v00, v01, v11))

    # 1. Outer crumpled cloth pad (billowing forward in the palm)
    def cloth_main(u, v):
        # u in [0, 1] -> across width/wrap, v in [0, 1] -> height + corner drape
        ang = (u - 0.5) * 2.2
        r_base = 0.055 + 0.020 * math.sin(v * math.pi)
        fold1 = 0.009 * math.sin(u * 5.0 * math.pi + v * 2.0)
        fold2 = 0.007 * math.cos(v * 4.0 * math.pi - u * 3.0)
        drape = 0.022 * (1.0 - v) * math.sin(u * 3.0 * math.pi)
        x = math.sin(ang) * (r_base + fold1)
        y = 0.025 + math.cos(ang) * (r_base + fold2) + 0.035 * math.sin(v * math.pi)
        z = -0.055 + v * 0.195 + drape
        return (x, y, z), (0.06 + 0.88 * u, 0.04 + 0.42 * v)

    add_grid_patch(16, 16, cloth_main)

    # 2. Inner folded cloth layer (gives thick multi-layered handkerchief bulk)
    def cloth_inner(u, v):
        ang = (u - 0.5) * 1.8
        r_base = 0.042 + 0.015 * math.sin(v * math.pi)
        fold = 0.008 * math.cos(u * 6.0 * math.pi + 1.1)
        x = 0.006 + math.sin(ang) * (r_base + fold)
        y = 0.040 + math.cos(ang) * (r_base + fold)
        z = -0.035 + v * 0.165 - 0.015 * math.cos(u * 4.0 * math.pi)
        return (x, y, z), (0.10 + 0.80 * u, 0.06 + 0.38 * v)

    add_grid_patch(12, 12, cloth_inner)

    # 3. Small dark-amber apothecary CHCl3 vial clutched beside the cloth pad
    profile = [
        # (z_local, radius, v_uv)
        (-0.065, 0.002, 0.97),
        (-0.064, 0.019, 0.95),
        (-0.010, 0.019, 0.82),
        ( 0.025, 0.019, 0.70),
        ( 0.038, 0.010, 0.63),
        ( 0.052, 0.010, 0.59),
        ( 0.055, 0.012, 0.57),
        ( 0.060, 0.009, 0.55),
        ( 0.072, 0.008, 0.52),
        ( 0.073, 0.001, 0.51),
    ]
    n_seg = 14
    tilt_x = math.radians(-14.0)
    cx_off, cy_off, cz_off = -0.026, 0.008, 0.005

    ring_vis = []
    for rz, rad, v_uv in profile:
        ring = []
        for s in range(n_seg + 1):
            th = (s / n_seg) * 2.0 * math.pi
            lx = math.cos(th) * rad
            ly = math.sin(th) * rad
            lz = rz
            # tilt slightly in hand
            ty = ly * math.cos(tilt_x) - lz * math.sin(tilt_x)
            tz = ly * math.sin(tilt_x) + lz * math.cos(tilt_x)
            px, py, pz = cx_off + lx, cy_off + ty, cz_off + tz
            nx = math.cos(th)
            ny = math.sin(th) * math.cos(tilt_x)
            nz = math.sin(th) * math.sin(tilt_x)
            pi = len(pos)
            pos.append((px, py, pz))
            vi = len(vtx_pos)
            vtx_pos.append(pi)
            vtx_nor.append((nx, ny, nz))
            vtx_uv.append((0.05 + 0.90 * (s / n_seg), v_uv))
            ring.append(vi)
        ring_vis.append(ring)

    for r_i in range(len(ring_vis) - 1):
        r0 = ring_vis[r_i]
        r1 = ring_vis[r_i + 1]
        for s in range(n_seg):
            tris.append((r0[s], r0[s + 1], r1[s + 1]))
            tris.append((r0[s], r1[s + 1], r1[s]))

    # Pack into BRF mesh record
    rec = bytearray()
    rec.extend(pack_tag("burker_chloroform_rag"))
    rec.extend(struct.pack("<I", 0x20000))
    rec.extend(pack_tag("burker_chloroform_rag_mat"))
    rec.extend(struct.pack("<I", len(pos)))
    for x, y, z in pos:
        rec.extend(struct.pack("<3f", x, y, z))
    rec.extend(struct.pack("<I", 0))  # 0 bones (held weapon)
    rec.extend(struct.pack("<I", 0))  # 0 vertex frames
    rec.extend(struct.pack("<I", len(vtx_pos)))
    for pi, (nx, ny, nz), (u, v) in zip(vtx_pos, vtx_nor, vtx_uv):
        rec.extend(struct.pack("<iI3f2f", pi, 0xFFFFFFFF, nx, ny, nz, u, v))
    rec.extend(struct.pack("<I", len(tris)))
    for i0, i1, i2 in tris:
        rec.extend(struct.pack("<3i", i0, i1, i2))

    # Paint 512x512 diffuse & specular textures
    W, H = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    u = xx / float(W)
    v = yy / float(H)
    rng = np.random.default_rng(1847)
    noise = rng.normal(0.0, 1.0, (H, W))

    rgb = np.zeros((H, W, 3), dtype=np.float32)
    spec = np.zeros((H, W, 3), dtype=np.float32)

    # Top half (v < 0.50): Off-white coarse linen handkerchief with yellowish-grey chloroform wet stain in center
    weave = 0.04 * np.sin(xx * 1.4) + 0.04 * np.sin(yy * 1.4)
    dist_center = np.sqrt(((u - 0.5) * 1.3) ** 2 + ((v - 0.24) * 2.2) ** 2)
    wet_stain = np.clip(1.0 - dist_center * 1.45, 0.0, 1.0) ** 1.5
    linen_r = 0.78 - 0.22 * wet_stain + weave + 0.02 * noise
    linen_g = 0.75 - 0.18 * wet_stain + weave + 0.02 * noise
    linen_b = 0.67 - 0.24 * wet_stain + weave + 0.02 * noise
    cloth_mask = v < 0.50
    rgb[cloth_mask, 0] = linen_r[cloth_mask]
    rgb[cloth_mask, 1] = linen_g[cloth_mask]
    rgb[cloth_mask, 2] = linen_b[cloth_mask]
    # Wet center has slight sheen; dry cloth is matte
    spec[cloth_mask, 0] = (0.08 + 0.22 * wet_stain)[cloth_mask]
    spec[cloth_mask, 1] = (0.08 + 0.22 * wet_stain)[cloth_mask]
    spec[cloth_mask, 2] = (0.07 + 0.18 * wet_stain)[cloth_mask]

    # Bottom half (v >= 0.50): Dark amber apothecary glass bottle + cork stopper (v in 0.50..0.56) + cream label (v in 0.70..0.84)
    glass_mask = v >= 0.50
    hl = 0.18 * np.exp(-((u - 0.35) / 0.08) ** 2) + 0.10 * np.exp(-((u - 0.72) / 0.06) ** 2)
    rgb[glass_mask, 0] = (0.34 + hl + 0.01 * noise)[glass_mask]
    rgb[glass_mask, 1] = (0.17 + 0.65 * hl + 0.01 * noise)[glass_mask]
    rgb[glass_mask, 2] = (0.05 + 0.25 * hl)[glass_mask]
    spec[glass_mask] = 0.75

    # Cork stopper at v in [0.50, 0.56]
    cork_mask = (v >= 0.50) & (v < 0.56)
    rgb[cork_mask, 0] = (0.56 + 0.05 * noise)[cork_mask]
    rgb[cork_mask, 1] = (0.41 + 0.04 * noise)[cork_mask]
    rgb[cork_mask, 2] = (0.25 + 0.03 * noise)[cork_mask]
    spec[cork_mask] = 0.10

    img = Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    draw = ImageDraw.Draw(img)
    # Apothecary label on front of bottle
    lx0, ly0, lx1, ly1 = int(0.18 * W), int(0.70 * H), int(0.82 * W), int(0.85 * H)
    draw.rectangle([lx0, ly0, lx1, ly1], fill=(228, 214, 184, 255), outline=(72, 42, 24, 255), width=3)
    draw.rectangle([lx0 + 6, ly0 + 6, lx1 - 6, ly1 - 6], outline=(120, 35, 25, 255), width=2)
    # Crossbones / skull warning bar & "CHCl3" lettering lines
    draw.line([(lx0 + 18, ly0 + 22), (lx1 - 18, ly0 + 22)], fill=(135, 28, 22, 255), width=4)
    draw.line([(lx0 + 30, ly0 + 40), (lx1 - 30, ly0 + 40)], fill=(38, 30, 24, 255), width=5)
    draw.line([(lx0 + 45, ly0 + 56), (lx1 - 45, ly0 + 56)], fill=(65, 50, 40, 255), width=3)

    spec_arr = np.clip(spec * 255.0, 0, 255).astype(np.uint8)
    spec_arr[ly0:ly1, lx0:lx1, :] = 35
    spec_img = Image.fromarray(spec_arr, mode="RGB").convert("RGBA")

    mod_tex_dir = os.path.join(MOD_DIR, "Textures")
    save_uncompressed_rgba_dds_with_mips(img, os.path.join(mod_tex_dir, "burker_chloroform_rag.dds"))
    save_uncompressed_rgba_dds_with_mips(spec_img, os.path.join(mod_tex_dir, "burker_chloroform_rag_s.dds"))
    print(f"  Built burker_chloroform_rag mesh (verts={len(pos)}, tris={len(tris)}) + 512x512 DDS textures")
    return bytes(rec)


def main():
    core_shaders = load_core_shaders()
    common_res = {"texture": set(), "material": set(), "mesh": set()}
    for fn in sorted(os.listdir(os.path.join(GAME_DIR, "CommonRes"))):
        if fn.lower().endswith(".brf"):
            sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
            for k in common_res:
                common_res[k].update(sc[k].keys())

    # Index World of Vasnar materials & textures
    wov_idx = {"texture": {}, "material": {}}
    wov_res_dir = os.path.join(WOV_DIR, "Resource")
    for fn in sorted(os.listdir(wov_res_dir)):
        if fn.lower().endswith(".brf"):
            try:
                sc = scan_brf_file(os.path.join(wov_res_dir, fn), store_raw=True)
                for sec in ("texture", "material"):
                    for k, v in sc[sec].items():
                        if k not in wov_idx[sec]:
                            wov_idx[sec][k] = v
            except Exception:
                pass

    wov_tex_dir = os.path.join(WOV_DIR, "Textures")
    wov_dds_low = {f.lower(): f for f in os.listdir(wov_tex_dir) if f.lower().endswith(".dds")}
    mod_tex_dir = os.path.join(MOD_DIR, "Textures")

    meshes = extract_wov_meshes(
        os.path.join(wov_res_dir, "Innistrad_Mercenary_Armors.brf"),
        set(MESH_MAP.keys()),
    )
    print(f"Extracted {len(meshes)} submeshes from Innistrad_Mercenary_Armors.brf")

    tex_raws, mat_raws, mesh_raws = [], [], []
    seen_tex, seen_mat = set(), set()
    tex_rename, mat_rename = {}, {}

    def ensure_tex(tref):
        if not tref or tref.lower() == "none":
            return "none"
        if tref in tex_rename:
            return tex_rename[tref]
        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in wov_idx["texture"]:
                cand = probe
                break
            if probe.lower() in wov_dds_low:
                cand = wov_dds_low[probe.lower()]
                break
        if cand is None:
            if tref in common_res["texture"] or (tref + ".dds") in common_res["texture"]:
                tex_rename[tref] = tref
                return tref
            return "none"
        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds = base_dds if os.path.isfile(os.path.join(wov_tex_dir, base_dds)) else wov_dds_low.get(base_dds.lower())
        if not src_dds:
            return "none"
        src_path = os.path.join(wov_tex_dir, src_dds)
        stem = cand[:-4] if cand.lower().endswith(".dds") else cand
        final_tex_tag = PREFIX + stem + ".dds"
        shutil.copy2(src_path, os.path.join(mod_tex_dir, final_tex_tag))
        if final_tex_tag not in seen_tex:
            tflags = wov_idx["texture"][cand][1] if cand in wov_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex.add(final_tex_tag)
        tex_rename[tref] = final_tex_tag
        return final_tex_tag

    def ensure_mat(orig_mat, is_rigged, has_tan):
        key = (orig_mat, is_rigged, has_tan)
        if key in mat_rename:
            return mat_rename[key]
        minfo = dict(wov_idx["material"][orig_mat])
        # Verify bump/spec textures actually exist before picking shader
        da = ensure_tex(minfo["da"])
        bu_check = ensure_tex(minfo["bu"]) if has_tan else "none"
        sp_check = ensure_tex(minfo["sp"])
        minfo["bu"] = bu_check
        minfo["sp"] = sp_check
        new_sh = safe_shader(minfo["shader"], is_rigged, has_tan, minfo, core_shaders)
        db = ensure_tex(minfo["db"]) if "blend" in new_sh else "none"
        bu = bu_check if "bump" in new_sh else "none"
        en = ensure_tex(minfo["en"]) if "enviro" in new_sh else "none"
        sp = sp_check if ("spec" in new_sh and "nospec" not in new_sh) else "none"
        suf = ("_skin" if is_rigged else "_stat") + ("_tan" if has_tan else "_notan")
        new_mat = PREFIX + orig_mat + suf
        if new_mat not in seen_mat:
            rec = bytearray()
            rec.extend(pack_tag(new_mat))
            rec.extend(struct.pack("<I", minfo["flags"]))
            rec.extend(pack_tag(new_sh))
            for tf in (da, db, bu, en, sp):
                rec.extend(pack_tag(tf))
            rec.extend(minfo["tail16"])
            mat_raws.append(bytes(rec))
            seen_mat.add(new_mat)
            print(f"  Packed Mat {new_mat:38s} (shader={new_sh}, da={da}, bu={bu}, sp={sp})")
        mat_rename[key] = new_mat
        return new_mat

    beak_geom = None
    for m in meshes:
        if m["name"] == "plague_doctor_hat_a.2":
            beak_geom = m["geom"]
        new_base = MESH_MAP[m["base"]]
        orig_suffix = m["name"][len(m["base"]):]
        new_name = new_base + orig_suffix
        new_mat = ensure_mat(m["mat"], m["is_rigged"], m["has_tangent"])
        rec = bytearray()
        rec.extend(pack_tag(new_name))
        rec.extend(struct.pack("<I", m["flags"]))
        rec.extend(pack_tag(new_mat))
        rec.extend(m["tail"])
        mesh_raws.append(bytes(rec))
        print(f"  Packed Mesh {new_name:32s} -> {new_mat}")

    # Pack Glove-Slot K1 Plague Beak Mask + Gauntlets (_L, _R, _Lx)
    hands = extract_hand_meshes_from_innsmouth()
    for suf, src_key in [("_L", "inns_be_gasmask_german_L"), ("_R", "inns_be_gasmask_german_R")]:
        mflags, mat, tail = hands[src_key]
        mname = "k1_inq_plague_beak_gauntlet" + suf
        rec = bytearray()
        rec.extend(pack_tag(mname))
        rec.extend(struct.pack("<I", mflags))
        rec.extend(pack_tag(mat))
        rec.extend(tail)
        mesh_raws.append(bytes(rec))
        print(f"  Packed Hand Mesh {mname:27s} -> {mat}")

    beak_skin_mat = ensure_mat("hats_11_white", is_rigged=True, has_tan=False)
    lx_rec = pack_beak_mask_lx_record("k1_inq_plague_beak_gauntlet_Lx", beak_skin_mat, beak_geom)
    mesh_raws.append(lx_rec)
    print(f"  Packed Head-Rigged Glove-Slot Beak Mask k1_inq_plague_beak_gauntlet_Lx -> {beak_skin_mat}")

    # Pack Burker's Chloroform Rag texture, material, and mesh
    for tname in ("burker_chloroform_rag.dds", "burker_chloroform_rag_s.dds"):
        tex_raws.append(pack_tag(tname) + struct.pack("<I", 0))
    rag_mat = bytearray()
    rag_mat.extend(pack_tag("burker_chloroform_rag_mat"))
    rag_mat.extend(struct.pack("<I", 0))
    rag_mat.extend(pack_tag("specular_shader"))
    for tf in ("burker_chloroform_rag.dds", "none", "none", "none", "burker_chloroform_rag_s.dds"):
        rag_mat.extend(pack_tag(tf))
    rag_mat.extend(struct.pack("<4f", 8.0, 0.85, 0.82, 0.78))
    mat_raws.append(bytes(rag_mat))
    mesh_raws.append(build_chloroform_rag_geometry_and_textures())

    build_brf(os.path.join(MOD_DIR, "Resource", OUTPUT_BRFS[0]), [("texture", tex_raws), ("material", mat_raws)])
    build_brf(os.path.join(MOD_DIR, "Resource", OUTPUT_BRFS[1]), [("mesh", mesh_raws)])
    print("Successfully built:", OUTPUT_BRFS)


if __name__ == "__main__":
    main()
