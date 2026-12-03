#!/usr/bin/env python3
"""
K1 Solomon Inquisition Gear Overhaul Asset Packager:
1. Fuses brimless black plague hood + beak mask (k1_plague_doctor_hat_c + .1) into a single
   Bone-9 (_Lx) mesh `k1_inq_plague_beak_gauntlet_Lx` paired with `k1_inq_plague_beak_gauntlet_L/_R`
   inside Resource/k1_plague_doctor_geo.brf + Resource/k1_plague_doctor_mat.brf +
   Textures/k1_pd_hood_beak_atlas.dds (1024x512 DXT1, 10 mipmaps, matte Linux-safe skin shader).
2. Extracts Brave New World ornate steampunk heavy cavalry set:
     - Body Armor: gr_jugger (+ submeshes) -> k1_bnw_gr_jugger*
     - Helmet 1:   gc_conq_mask (+ submeshes) -> k1_bnw_gc_conq_mask*
     - Helmet 2:   gr_grenadier_3 (+ submeshes) -> k1_bnw_gr_grenadier_3*
   Packages all required textures (copied lowercase with verified DDS), Linux-safe core_shaders
   materials, and rigged/static meshes into:
     - Resource/k1_bnw_juggernaut_mat.brf
     - Resource/k1_bnw_juggernaut_geo.brf
   And registers `_mat` strictly before `_geo` in module.ini.
"""

import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
from PIL import Image

GAME_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game")
MOD_DIR = GAME_DIR / "Modules" / "SnS_remake"
BNW_DIR = GAME_DIR / "Modules" / "Brave New World"
RES_DIR = MOD_DIR / "Resource"
TEX_DIR = MOD_DIR / "Textures"
TOOLS_DIR = MOD_DIR / "tools"

sys.path.insert(0, "/home/wxm/Downloads")
sys.path.insert(0, str(TOOLS_DIR))
import blender_warband_sco as bws
from fix_galvanic_and_falcon_hood import (
    parse_brf_sections,
    write_brf_sections,
    unpack_mesh_full,
    pack_str,
    read_str,
)
from k4_upgrade_assets import make_mat_raw, make_tex_raw
from pack_acw_ports import build_brf, scan_brf_file


def load_core_shaders():
    data = (GAME_DIR / "CommonRes" / "core_shaders.brf").read_bytes()
    r = bws._R(data)
    out = set()
    while r.o < len(data):
        t = r.tag().strip().lower()
        if t == "rfver":
            r.skip(4)
        elif t == "shader":
            for _ in range(r.u32()):
                out.add(r.tag())
                r.skip(8)
                r.tag()
                for _ in range(r.u32()):
                    r.tag()
                r.skip(16 * r.u32())
        elif t == "end":
            break
    return out


def save_dds_dxt1(im: Image.Image, dst_path: pathlib.Path, mipmaps=10):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tp = tf.name
    try:
        im.save(tp, "PNG")
        subprocess.check_call([
            "convert", tp,
            "-define", "dds:compression=dxt1",
            "-define", f"dds:mipmaps={mipmaps}",
            str(dst_path),
        ])
    finally:
        if os.path.exists(tp):
            os.unlink(tp)


def load_dds_image(path: pathlib.Path, size=(512, 512)):
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tp = tf.name
    try:
        subprocess.check_call(["convert", f"{path}[0]", "-resize", f"{size[0]}x{size[1]}!", tp], stderr=subprocess.DEVNULL)
        return Image.open(tp).convert("RGB")
    finally:
        if os.path.exists(tp):
            os.unlink(tp)


# ==============================================================================
# 1. FUSE BRIMLESS PLAGUE HOOD + BEAK INTO GLOVE-SLOT _Lx MESH
# ==============================================================================
def build_fused_plague_hood_beak_gauntlet_lx():
    # 1a. Bake 1024x512 atlas: left [0..512] = k1_pd_robe_9.dds (black hood), right [512..1024] = k1_pd_hats_11_white.dds (beak)
    im_hood = load_dds_image(TEX_DIR / "k1_pd_robe_9.dds", (512, 512))
    im_beak = load_dds_image(TEX_DIR / "k1_pd_hats_11_white.dds", (512, 512))
    atlas = Image.new("RGB", (1024, 512))
    atlas.paste(im_hood, (0, 0))
    atlas.paste(im_beak, (512, 0))
    atlas_dds = TEX_DIR / "k1_pd_hood_beak_atlas.dds"
    save_dds_dxt1(atlas, atlas_dds, mipmaps=10)
    print(f"[1a] Generated combined hood+beak atlas -> {atlas_dds.name} (1024x512 DXT1)")

    # 1b. Add texture & matte Linux-safe skin material to k1_plague_doctor_mat.brf
    p_mat = RES_DIR / "k1_plague_doctor_mat.brf"
    msecs = parse_brf_sections(p_mat)
    for tag, items in msecs:
        if tag == "texture":
            items[:] = [it for it in items if it["name"].lower() != "k1_pd_hood_beak_atlas.dds"]
            items.append({"name": "k1_pd_hood_beak_atlas.dds", "raw": make_tex_raw("k1_pd_hood_beak_atlas.dds")})
        elif tag == "material":
            items[:] = [it for it in items if it["name"].lower() != "k1_pd_hood_beak_atlas_skin"]
            items.append({
                "name": "k1_pd_hood_beak_atlas_skin",
                "raw": make_mat_raw(
                    "k1_pd_hood_beak_atlas_skin", 0,
                    "standart_shader_skin_nobump_nospec",
                    "k1_pd_hood_beak_atlas", "none", "none", "none", "none",
                    spec_coef=4.0, sr=0.15, sg=0.15, sb=0.15,
                ),
            })
    write_brf_sections(p_mat, msecs)
    print("[1b] Registered k1_pd_hood_beak_atlas_skin in k1_plague_doctor_mat.brf")

    # 1c. Parse k1_plague_doctor_hat_c (hood) + k1_plague_doctor_hat_c.1 (beak) and merge into ONE Bone-9 _Lx mesh
    p_geo = RES_DIR / "k1_plague_doctor_geo.brf"
    parsed_pd = bws.parse_brf(str(p_geo))[0]
    m_hood = parsed_pd["k1_plague_doctor_hat_c"]
    m_beak = parsed_pd["k1_plague_doctor_hat_c.1"]

    merged_pos = []
    merged_vtx = []  # (pi, col, nx, ny, nz, u, v)
    merged_tris = []

    # Part 1: Hood (m_hood, u in [0, 0.5]) — exact Bone-9 alignment (+0.030 X, -1.465 Z) matching
    # working inns_be_gasmask_german_Lx; keeps face/cheeks clear while gently tucking crown inside helmets.
    p_base = len(merged_pos)
    v_base = len(merged_vtx)
    cy = -0.4847
    for x, y, z in m_hood["pos"]:
        nx = y + 0.030
        ny = cy - x
        nz = z - 1.465
        w_top = max(0.0, min(1.0, (nz - 0.245) / 0.085))
        ny = cy + (ny - cy) * (1.00 - 0.12 * w_top)
        if nz > 0.250:
            nz = 0.250 + (nz - 0.250) * 0.88
        if nx < 0.0:
            nx = nx * (1.0 - 0.08 * w_top)
        merged_pos.append((nx, ny, nz))
    for pi, col, (nx, ny, nz), (u, v) in zip(m_hood["vtx_pos"], m_hood["vtx_col"], m_hood["vtx_nor"], m_hood["vtx_uv"]):
        uu = (u % 1.0) * 0.496 + 0.002
        merged_vtx.append((p_base + pi, col, ny, -nx, nz, uu, v))
    for a, b, c in m_hood["tris"]:
        merged_tris.append((v_base + a, v_base + b, v_base + c))

    # Part 2: Beak + Goggles Mask (m_beak, u in [0.5, 1.0]) — aligned to working gasmask eye lenses
    # (X=+0.145, Z=+0.215) with generous width/forward clearance so zero face/nose/cheeks ever clip.
    p_base = len(merged_pos)
    v_base = len(merged_vtx)
    fx, fy, fz = 0.135, -0.4847, 0.200
    for x, y, z in m_beak["pos"]:
        nx = y + 0.036
        ny = fy - x
        nz = z - 1.462
        nx = fx + (nx - fx) * 1.05
        ny = fy + (ny - fy) * 1.09
        nz = fz + (nz - fz) * 1.05
        merged_pos.append((nx, ny, nz))
    for pi, col, (nx, ny, nz), (u, v) in zip(m_beak["vtx_pos"], m_beak["vtx_col"], m_beak["vtx_nor"], m_beak["vtx_uv"]):
        uu = (u % 1.0) * 0.496 + 0.002 + 0.5
        merged_vtx.append((p_base + pi, col, ny, -nx, nz, uu, v))
    for a, b, c in m_beak["tris"]:
        merged_tris.append((v_base + a, v_base + b, v_base + c))

    # Pack Bone-9 rigged mesh record (flags=0x20000 wb format, no tangent needed for nobump shader)
    rec = bytearray()
    rec.extend(pack_str("k1_inq_plague_beak_gauntlet_Lx"))
    rec.extend(struct.pack("<I", 0x20000))
    rec.extend(pack_str("k1_pd_hood_beak_atlas_skin"))
    rec.extend(struct.pack("<I", len(merged_pos)))
    for px, py, pz in merged_pos:
        rec.extend(struct.pack("<3f", px, py, pz))
    # 1 bone (Bone 9 = hb_head), all vertices weight 1.0
    rec.extend(struct.pack("<I", 1))
    rec.extend(struct.pack("<II", 9, len(merged_pos)))
    for vi in range(len(merged_pos)):
        rec.extend(struct.pack("<If", vi, 1.0))
    # 0 extra frames
    rec.extend(struct.pack("<I", 0))
    # Vertices
    rec.extend(struct.pack("<I", len(merged_vtx)))
    for pi, col, rnx, rny, rnz, uu, vv in merged_vtx:
        rec.extend(struct.pack("<iI3f2f", pi, col, rnx, rny, rnz, uu, vv))
    # Triangles
    rec.extend(struct.pack("<I", len(merged_tris)))
    for a, b, c in merged_tris:
        rec.extend(struct.pack("<3i", a, b, c))

    gsecs = parse_brf_sections(p_geo)
    for tag, items in gsecs:
        if tag == "mesh":
            items[:] = [it for it in items if it["name"] != "k1_inq_plague_beak_gauntlet_Lx"]
            items.append({"name": "k1_inq_plague_beak_gauntlet_Lx", "raw": bytes(rec)})
    write_brf_sections(p_geo, gsecs)
    print(
        f"[1c] Packed fused k1_inq_plague_beak_gauntlet_Lx into k1_plague_doctor_geo.brf "
        f"(pos={len(merged_pos)}, tris={len(merged_tris)}, Bone=9)"
    )


# ==============================================================================
# 2. EXTRACT BNW ORNATE STEAMPUNK CAVALRY SET (gr_jugger, gc_conq_mask, gr_grenadier_3)
# ==============================================================================
def pack_bnw_juggernaut_set():
    core_shaders = load_core_shaders()
    core_shaders_l = {s.lower(): s for s in core_shaders}

    # Index BNW materials across all Resource/*.brf
    bnw_mats = {}
    for p in sorted((BNW_DIR / "Resource").glob("*.brf")):
        try:
            r = scan_brf_file(str(p), store_raw=True)
        except Exception:
            continue
        for mn, info in r.get("material", {}).items():
            bnw_mats.setdefault(mn.lower(), (mn, info))

    # Index BNW + game root textures on disk (case-insensitive stem -> path)
    disk_tex_bnw = {}
    for d in [BNW_DIR / "Textures", GAME_DIR / "Textures", TEX_DIR]:
        if d.is_dir():
            for fp in d.iterdir():
                if fp.suffix.lower() == ".dds":
                    disk_tex_bnw.setdefault(fp.stem.lower(), fp)

    # Extract target mesh families from steampunk_armors_NH.brf & steampunk_helms_NH.brf
    targets = [
        (BNW_DIR / "Resource" / "steampunk_armors_NH.brf", "gr_jugger",      "k1_bnw_gr_jugger",      True),
        (BNW_DIR / "Resource" / "steampunk_helms_NH.brf",  "gc_conq_mask",   "k1_bnw_gc_conq_mask",   False),
        (BNW_DIR / "Resource" / "steampunk_helms_NH.brf",  "gr_grenadier_3", "k1_bnw_gr_grenadier_3", False),
    ]

    packed_meshes = []
    needed_mats = {}  # (orig_mat_l, is_rigged) -> (new_mat_name, has_tan)

    for src_brf, src_base, dst_base, expect_rigged in targets:
        secs = parse_brf_sections(src_brf)
        matched = 0
        for tag, items in secs:
            if tag != "mesh":
                continue
            for it in items:
                nm = it["name"]
                if nm == src_base or nm.startswith(src_base + "."):
                    suf = nm[len(src_base):]
                    new_nm = dst_base + suf
                    m = unpack_mesh_full(it["raw"])
                    is_rig = len(m["bones"]) > 0
                    has_tan = bool(m["flags"] & 0x10000)
                    orig_mat = m["mat"]
                    # Prefix material cleanly to guarantee zero collision with any existing Lab material
                    new_mat = "k1_bnw_" + orig_mat.lower() + ("_skin" if is_rig else "")
                    needed_mats[new_mat] = (orig_mat.lower(), is_rig, has_tan)
                    # Rewrite name + mat preserving exact vertices, bones, frames, UVs, tris
                    o = 0
                    _, o = read_str(it["raw"], o)
                    flags_b = it["raw"][o : o + 4]; o += 4
                    _, o = read_str(it["raw"], o)
                    new_raw = pack_str(new_nm) + flags_b + pack_str(new_mat) + it["raw"][o:]
                    packed_meshes.append(new_raw)
                    matched += 1
                    print(f"  mesh {nm:28s} -> {new_nm:30s} (mat={new_mat}, bones={len(m['bones'])}, tan={has_tan})")
        assert matched > 0, f"No meshes found for {src_base} in {src_brf}"

    # Build texture & material entries + copy DDS lowercase to SnS_remake/Textures/
    tex_raws = []
    seen_tex = set()
    mat_raws = []

    def resolve_and_copy_dds(tex_ref):
        if not tex_ref or tex_ref.lower() in ("none", "0", ""):
            return "none"
        stem = tex_ref[:-4].lower() if tex_ref.lower().endswith(".dds") else tex_ref.lower()
        src_fp = disk_tex_bnw.get(stem)
        if not src_fp:
            print(f"  [WARN] Missing BNW texture {tex_ref!r} -> cleared to 'none'")
            return "none"
        dst_name = f"k1_bnw_{stem}.dds"
        dst_fp = TEX_DIR / dst_name
        if not dst_fp.exists():
            shutil.copy2(src_fp, dst_fp)
        if dst_name not in seen_tex:
            seen_tex.add(dst_name)
            tex_raws.append(make_tex_raw(dst_name))
        return f"k1_bnw_{stem}"

    for new_mat, (orig_l, is_rig, has_tan) in sorted(needed_mats.items()):
        assert orig_l in bnw_mats, f"Material {orig_l!r} not found in BNW Resource/*.brf!"
        _, info = bnw_mats[orig_l]
        da = resolve_and_copy_dds(info.get("diff") or info.get("da") or "none")
        db = resolve_and_copy_dds(info.get("diff2") or info.get("db") or "none")
        bm = resolve_and_copy_dds(info.get("bump") or "none")
        ev = resolve_and_copy_dds(info.get("env") or "none")
        sp = resolve_and_copy_dds(info.get("spec") or info.get("spec_tex") or "none")

        # Choose 100% Linux OpenGL-safe shader from core_shaders.brf matching rigging, bump, spec, and tangent flags
        use_bump = (bm != "none") and has_tan
        use_spec = (sp != "none")
        if not use_bump:
            bm = "none"
        if is_rig:
            if use_bump and use_spec:
                sh = "specular_shader_skin_bump_high"
            elif use_bump:
                sh = "standart_shader_skin_bump_nospec_high"
            elif use_spec:
                sh = "specular_shader_skin"
            else:
                sh = "standart_shader_skin_nobump_nospec"
        else:
            if use_bump and use_spec:
                sh = "specular_shader_noskin_bump_high"
            elif use_bump:
                sh = "standart_shader_bump_nospec"
            elif use_spec:
                sh = "specular_shader"
            else:
                sh = "standart_shader_nobump_nospec"
        assert sh.lower() in core_shaders_l, f"Invalid shader {sh}"
        mat_raws.append(make_mat_raw(new_mat, 0, sh, da, db, bm, ev, sp, spec_coef=12.0, sr=0.45, sg=0.45, sb=0.45))
        print(f"  mat {new_mat:38s}: shader={sh:38s} da={da} bm={bm} sp={sp}")

    mat_brf = RES_DIR / "k1_bnw_juggernaut_mat.brf"
    geo_brf = RES_DIR / "k1_bnw_juggernaut_geo.brf"
    build_brf(str(mat_brf), [("texture", tex_raws), ("material", mat_raws)])
    build_brf(str(geo_brf), [("mesh", packed_meshes)])
    print(f"[2a] Built {mat_brf.name} ({len(tex_raws)} tex, {len(mat_raws)} mat) + {geo_brf.name} ({len(packed_meshes)} meshes)")

    # Register in module.ini strictly _mat before _geo
    ini_path = MOD_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    if "load_mod_resource = k1_bnw_juggernaut_mat" not in ini_txt:
        anchor = "load_mod_resource = k1_plague_doctor_geo"
        assert anchor in ini_txt, f"Anchor {anchor!r} missing in module.ini"
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = k1_bnw_juggernaut_mat\nload_mod_resource = k1_bnw_juggernaut_geo",
            1,
        )
        ini_path.write_text(ini_txt, encoding="utf-8")
        print("[2b] Registered k1_bnw_juggernaut_mat -> k1_bnw_juggernaut_geo in module.ini")


def main():
    build_fused_plague_hood_beak_gauntlet_lx()
    pack_bnw_juggernaut_set()
    print("K1 assets packaging complete!")


if __name__ == "__main__":
    main()
