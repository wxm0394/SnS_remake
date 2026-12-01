from pathlib import Path
#!/usr/bin/env python3
"""
Permanent fix for two regressed visual bugs in SnS_remake:
1. Miskatonic Galvanic Arc Marksman (itm_k5_arkham_galvanic_scholar_coat):
   - Ensure built-in cyan hat & goggles are completely stripped from k5_arkham_galvanic_scholar_coat.3
     (strictly rear Leyden battery pack: Y <= -0.075, Z <= 1.70, 390 pos / 628 tris).
   - Recolor the rear battery pack to authentic matte Napoleonic French Imperial Uniform Blue
     (Bleu National / Prussian dark navy) via dedicated Textures/step1_galvanic_pack_frblue.dds
     + material step1_galvanic_pack_frblue_skin (standart_shader_skin_nobump_nospec) in step1_kitbash_mat.brf.
   - Fix step1_kitbash_mat.brf texture .dds suffixes & Linux-safe matte shaders.
   - Permanently patch tools/build_step2_punk_assets.py so hat & neon battery never return.
2. Sister of the Lantern (trp_sword_sister / itm_dac_plate_falcon_hood) headless bug:
   - Extract all 10 rigged meshes (LOD0..LOD4, hood + sculpted falcon mask) of plate_falcon_hood
     from Light & Darkness new_items_gaolu.brf, rename to dac_plate_falcon_hood*, rebind to
     dac_femaleplatearmor_falcon_hood_mtl / dac_femaleplatearmor_falcon_mask_mtl, and pack into
     Resource/dac_hoods_geo.brf.
   - Switch dac_femaleplatearmor_falcon_hood_mtl (spec=none) in dac_hoods_mat.brf to Linux-safe
     standart_shader_skin_bump_nospec_high so the cloth hood never blows out white.
   - Also remove bogus itp_covers_head (0x80000000) from dac_black_hood_ex (open hood_black)
     in module_system/dac_hoods_items.py.
"""

import math
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
MOD_DIR = GAME_DIR / "Modules" / "SnS_remake"
LAD_DIR = GAME_DIR / "Modules" / "V2.946完整安装解压Light and Darkness - Specials intaller0.127_2.946"
RES_DIR = MOD_DIR / "Resource"
TEX_DIR = MOD_DIR / "Textures"
MS_DIR = MOD_DIR / "module_system"
TOOLS_DIR = MOD_DIR / "tools"

sys.path.insert(0, str(TOOLS_DIR))
from pack_innsmouth_gear import build_brf, pack_tag
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def read_str(buf, o):
    l = struct.unpack_from("<I", buf, o)[0]
    return buf[o + 4 : o + 4 + l].decode("latin1"), o + 4 + l


def pack_str(s):
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def parse_brf_sections(path):
    buf = pathlib.Path(path).read_bytes()
    o = 0
    sections = []
    while o < len(buf):
        tag, o = read_str(buf, o)
        if tag == "end":
            break
        elif tag == "rfver ":
            ver = struct.unpack_from("<I", buf, o)[0]
            o += 4
            sections.append(("rfver ", ver))
        elif tag == "texture":
            cnt = struct.unpack_from("<I", buf, o)[0]
            o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                fl = struct.unpack_from("<I", buf, o)[0]
                o += 4
                items.append({"name": name, "flags": fl, "raw": buf[st:o]})
            sections.append(("texture", items))
        elif tag == "material":
            cnt = struct.unpack_from("<I", buf, o)[0]
            o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                fl = struct.unpack_from("<I", buf, o)[0]
                o += 4
                sh, o = read_str(buf, o)
                d, o = read_str(buf, o)
                d2, o = read_str(buf, o)
                b, o = read_str(buf, o)
                e, o = read_str(buf, o)
                s, o = read_str(buf, o)
                sp = struct.unpack_from("<4f", buf, o)
                o += 16
                items.append({
                    "name": name, "flags": fl, "shader": sh,
                    "diff": d, "diff2": d2, "bump": b, "env": e, "spec_tex": s,
                    "spec_rgba": sp, "raw": buf[st:o],
                })
            sections.append(("material", items))
        elif tag == "mesh":
            cnt = struct.unpack_from("<I", buf, o)[0]
            o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                mf = struct.unpack_from("<I", buf, o)[0]
                o += 4
                mat, o = read_str(buf, o)
                pc = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * pc
                bc = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _b in range(bc):
                    cnt_b = struct.unpack_from("<I", buf, o + 4)[0]
                    o += 8 + 8 * cnt_b
                ef = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _f in range(ef):
                    o += 4
                    p2 = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 12 * p2
                    n2 = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 12 * n2
                vc = struct.unpack_from("<I", buf, o)[0]
                o += 4
                wb = bool(mf & 0x20000)
                tan = bool(mf & 0x10000)
                stride = (28 + (13 if tan else 0)) if wb else 36
                o += stride * vc
                tc = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * tc
                items.append({"name": name, "flags": mf, "mat": mat, "raw": buf[st:o]})
            sections.append(("mesh", items))
        else:
            raise ValueError(f"Unsupported BRF tag {tag!r} in {path}")
    return sections


def write_brf_sections(path, sections):
    out = bytearray()
    for tag, data in sections:
        out += pack_str(tag)
        if tag == "rfver ":
            out += struct.pack("<I", data)
        elif tag in ("texture", "material", "mesh"):
            out += struct.pack("<I", len(data))
            for it in data:
                out += it["raw"]
    out += pack_str("end")
    tmp = str(path) + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)


def unpack_mesh_full(raw):
    o = 0
    name, o = read_str(raw, o)
    mflags = struct.unpack_from("<I", raw, o)[0]; o += 4
    mat, o = read_str(raw, o)
    pos_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    pos = [struct.unpack_from("<3f", raw, o + 12 * i) for i in range(pos_cnt)]; o += 12 * pos_cnt
    bone_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    bones = []
    for _ in range(bone_cnt):
        bid = struct.unpack_from("<i", raw, o)[0]
        bc = struct.unpack_from("<I", raw, o + 4)[0]; o += 8
        entries = [struct.unpack_from("<if", raw, o + 8 * i) for i in range(bc)]; o += 8 * bc
        bones.append((bid, entries))
    ef_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    ef_start = o
    for _ in range(ef_cnt):
        o += 4
        pc = struct.unpack_from("<I", raw, o)[0]; o += 4 + 12 * pc
        nc = struct.unpack_from("<I", raw, o)[0]; o += 4 + 12 * nc
    ef_bytes = raw[ef_start:o]
    vtx_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    wb = bool(mflags & 0x20000); tan = bool(mflags & 0x10000)
    stride = (28 + (13 if tan else 0)) if wb else 36
    vtx_raw = [raw[o + stride * i : o + stride * (i + 1)] for i in range(vtx_cnt)]
    o += stride * vtx_cnt
    tri_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    tris = [struct.unpack_from("<3I", raw, o + 12 * i) for i in range(tri_cnt)]; o += 12 * tri_cnt
    assert o == len(raw), f"Trailing bytes in {name}: {o} vs {len(raw)}"
    return {
        "name": name, "flags": mflags, "mat": mat, "pos": pos, "bones": bones,
        "ef_cnt": ef_cnt, "ef_bytes": ef_bytes, "vtx_raw": vtx_raw, "tris": tris,
    }


def pack_mesh_full(m):
    out = bytearray()
    out += pack_str(m["name"])
    out += struct.pack("<I", m["flags"])
    out += pack_str(m["mat"])
    out += struct.pack("<I", len(m["pos"]))
    for p in m["pos"]:
        out += struct.pack("<3f", *p)
    out += struct.pack("<I", len(m["bones"]))
    for bid, entries in m["bones"]:
        out += struct.pack("<iI", bid, len(entries))
        for vi, wt in entries:
            out += struct.pack("<if", vi, wt)
    out += struct.pack("<I", m["ef_cnt"])
    out += m["ef_bytes"]
    out += struct.pack("<I", len(m["vtx_raw"]))
    for vr in m["vtx_raw"]:
        out += vr
    out += struct.pack("<I", len(m["tris"]))
    for a, b, c in m["tris"]:
        out += struct.pack("<3I", a, b, c)
    return bytes(out)


def rename_mesh_and_mat_raw(raw, new_name, new_mat):
    o = 0
    _, o = read_str(raw, o)
    flags = raw[o : o + 4]; o += 4
    _, o = read_str(raw, o)
    return pack_str(new_name) + flags + pack_str(new_mat) + raw[o:]


# ==============================================================================
# 1. NAPOLEONIC FRENCH UNIFORM BLUE BATTERY ATLAS (step1_galvanic_pack_frblue.dds)
# ==============================================================================
def build_french_blue_battery_dds():
    """
    Remember OpenGL/Warband V-flip in GeoBuilder:
      band=0 (v in [0.00, 0.25], main battery chassis box) -> DDS rows y in [384, 512]
      band=1 (v in [0.25, 0.50], mounting straps/caps/bar) -> DDS rows y in [256, 384]
      band=2 (v in [0.50, 0.75], insulator rings)          -> DDS rows y in [128, 256]
      band=3 (v in [0.75, 1.00], twin Leyden cylinders)    -> DDS rows y in [  0, 128]
    Authentic Napoleonic French Imperial Infantry Uniform Blue (Bleu National):
      RGB ~(24, 40, 72) to (30, 48, 84) — matte, dark, zero neon glow!
    """
    W, H = 512, 512
    im = Image.new("RGB", (W, H), (24, 40, 72))
    px = im.load()
    for y in range(H):
        v = y / float(H)
        for x in range(W):
            n = ((x * 37 + y * 91) ^ (x * 13 - y * 29)) & 31
            d = (n - 16) * 0.50
            weave = math.sin(x * 0.35) * math.cos(y * 0.35) * 3.5
            stripe = math.sin(x * 0.14) * 5.0
            if v < 0.25:
                # row-band 0 (sampled by band=3: twin Leyden battery cylinders) -> Napoleonic French Navy Blue
                r = int(max(12, min(255, 28 + d * 0.6 + stripe * 0.5)))
                g = int(max(18, min(255, 45 + d * 0.7 + stripe * 0.6)))
                b = int(max(36, min(255, 80 + d * 0.9 + stripe * 0.8)))
            elif v < 0.50:
                # row-band 1 (sampled by band=2: insulator rings) -> Dark Gunmetal Slate
                r = int(max(22, min(255, 56 + d * 0.7 + stripe * 0.4)))
                g = int(max(24, min(255, 60 + d * 0.7 + stripe * 0.4)))
                b = int(max(28, min(255, 68 + d * 0.7 + stripe * 0.4)))
            elif v < 0.75:
                # row-band 2 (sampled by band=1: mounting straps, end-caps, terminals) -> Aged Dark Antique Brass
                r = int(max(35, min(255, 102 + d + stripe * 0.8)))
                g = int(max(28, min(255, 78 + d * 0.8 + stripe * 0.6)))
                b = int(max(18, min(255, 44 + d * 0.5 + stripe * 0.3)))
            else:
                # row-band 3 (sampled by band=0: main chassis box) -> Napoleonic French Infantry Bleu National
                r = int(max(12, min(255, 23 + d * 0.5 + weave)))
                g = int(max(18, min(255, 38 + d * 0.6 + weave)))
                b = int(max(34, min(255, 68 + d * 0.8 + weave)))
            px[x, y] = (r, g, b)

    draw = ImageDraw.Draw(im)
    # Subtle dark rivets on main chassis (row-band 3) & straps (row-band 2)
    for ry in (274, 310, 356, 404, 446, 490):
        for rx in range(20, W, 40):
            draw.ellipse((rx - 3, ry - 3, rx + 3, ry + 3), fill=(16, 22, 34), outline=(52, 64, 86))

    dst = TEX_DIR / "step1_galvanic_pack_frblue.dds"
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = tf.name
    try:
        im.save(tmp_png, "PNG")
        subprocess.check_call([
            "convert", tmp_png,
            "-define", "dds:compression=dxt1",
            "-define", "dds:mipmaps=10",
            str(dst),
        ])
    finally:
        if os.path.exists(tmp_png):
            os.unlink(tmp_png)
    print(f"[1/4] Generated Napoleonic French Uniform Blue battery DDS -> {dst.name}")


# ==============================================================================
# 2. UPDATE step1_kitbash_mat.brf & step1_kitbash_geo.brf & build_step2_punk_assets.py
# ==============================================================================
def fix_galvanic_coat_brfs():
    # 2a. step1_kitbash_mat.brf: ensure all .dds suffixes + Linux-safe matte shaders + add step1_galvanic_pack_frblue_skin
    p_mat = RES_DIR / "step1_kitbash_mat.brf"
    secs = parse_brf_sections(p_mat)
    new_texs = []
    seen_tex = set()
    new_mats = []
    seen_mat = set()
    for tag, items in secs:
        if tag == "texture":
            for it in items:
                nm = it["name"] if it["name"].lower().endswith(".dds") else (it["name"] + ".dds")
                if nm.lower() not in seen_tex:
                    seen_tex.add(nm.lower())
                    new_texs.append({"name": nm, "raw": make_tex_raw(nm)})
        elif tag == "material":
            for it in items:
                mn = it["name"]
                if mn.lower() in seen_mat:
                    continue
                seen_mat.add(mn.lower())
                is_skin = ("skin" in it["shader"].lower()) or mn.endswith("_skin") or any(
                    k in mn for k in ("horse", "barding", "roks_pack", "mechwarg", "mechwolf", "spider", "mech2", "automaton4")
                )
                sh = "standart_shader_skin_nobump_nospec" if is_skin else "standart_shader_nobump_nospec"
                new_mats.append({
                    "name": mn,
                    "raw": make_mat_raw(mn, 0, sh, it["diff"], "none", "none", "none", "none", spec_coef=6.0, sr=0.2, sg=0.2, sb=0.2),
                })

    if "step1_galvanic_pack_frblue.dds" not in seen_tex:
        new_texs.append({"name": "step1_galvanic_pack_frblue.dds", "raw": make_tex_raw("step1_galvanic_pack_frblue.dds")})
    if "step1_galvanic_pack_frblue_skin" not in seen_mat:
        new_mats.append({
            "name": "step1_galvanic_pack_frblue_skin",
            "raw": make_mat_raw(
                "step1_galvanic_pack_frblue_skin", 0,
                "standart_shader_skin_nobump_nospec", "step1_galvanic_pack_frblue",
                "none", "none", "none", "none", spec_coef=4.0, sr=0.15, sg=0.15, sb=0.18,
            ),
        })

    out_secs = [("rfver ", 1), ("texture", new_texs), ("material", new_mats)]
    write_brf_sections(p_mat, out_secs)
    print(f"[2a/4] Rebuilt step1_kitbash_mat.brf: {len(new_texs)} textures, {len(new_mats)} matte Linux-safe materials (+step1_galvanic_pack_frblue_skin)")

    # 2b. step1_kitbash_geo.brf: guarantee hat/goggles stripped + bind step1_galvanic_pack_frblue_skin
    p_geo = RES_DIR / "step1_kitbash_geo.brf"
    gsecs = parse_brf_sections(p_geo)
    found = False
    for tag, items in gsecs:
        if tag != "mesh":
            continue
        for it in items:
            if it["name"] == "k5_arkham_galvanic_scholar_coat.3":
                found = True
                m = unpack_mesh_full(it["raw"])
                keep_tris = []
                for a, b, c in m["tris"]:
                    pa = m["pos"][struct.unpack_from("<I", m["vtx_raw"][a], 0)[0]]
                    pb = m["pos"][struct.unpack_from("<I", m["vtx_raw"][b], 0)[0]]
                    pc = m["pos"][struct.unpack_from("<I", m["vtx_raw"][c], 0)[0]]
                    if all(p[1] <= -0.075 and p[2] <= 1.700 for p in (pa, pb, pc)):
                        keep_tris.append((a, b, c))
                used_v = sorted({x for t in keep_tris for x in t})
                v_map = {old: new for new, old in enumerate(used_v)}
                used_p = sorted({struct.unpack_from("<I", m["vtx_raw"][ov], 0)[0] for ov in used_v})
                p_map = {old: new for new, old in enumerate(used_p)}
                new_pos = [m["pos"][op] for op in used_p]
                new_vtx = []
                for ov in used_v:
                    vr = bytearray(m["vtx_raw"][ov])
                    opi = struct.unpack_from("<I", vr, 0)[0]
                    struct.pack_into("<I", vr, 0, p_map[opi])
                    new_vtx.append(bytes(vr))
                new_tris = [(v_map[a], v_map[b], v_map[c]) for a, b, c in keep_tris]
                new_bones = []
                for bid, entries in m["bones"]:
                    ne = [(p_map[vi], wt) for vi, wt in entries if vi in p_map]
                    if ne:
                        new_bones.append((bid, ne))
                m["mat"] = "step1_galvanic_pack_frblue_skin"
                m["pos"] = new_pos
                m["vtx_raw"] = new_vtx
                m["tris"] = new_tris
                m["bones"] = new_bones
                it["raw"] = pack_mesh_full(m)
                print(
                    f"[2b/4] Updated k5_arkham_galvanic_scholar_coat.3 -> mat={m['mat']} "
                    f"pos={len(new_pos)} tris={len(new_tris)} "
                    f"Y[{min(p[1] for p in new_pos):.3f},{max(p[1] for p in new_pos):.3f}] "
                    f"Z[{min(p[2] for p in new_pos):.3f},{max(p[2] for p in new_pos):.3f}]"
                )
    assert found, "k5_arkham_galvanic_scholar_coat.3 not found in step1_kitbash_geo.brf!"
    write_brf_sections(p_geo, gsecs)

    # 2c. Permanently patch tools/build_step2_punk_assets.py so hat & neon battery never return on rebuild
    b2 = TOOLS_DIR / "build_step2_punk_assets.py"
    txt = b2.read_text(encoding="utf-8")
    old_hat_block = """    gb.add_cylinder((-0.095, -0.25, 1.65), (0.095, -0.25, 1.65), 0.015, 0.015, segs=8, band=1)
    gb.add_cylinder((0.0, 0.0, 1.72), (0.0, 0.0, 1.84), 0.125, 0.115, segs=16, band=0)
    gb.add_cylinder((0.0, 0.0, 1.71), (0.0, 0.0, 1.73), 0.175, 0.175, segs=16, band=0)
    for gx in (-0.048, 0.048):
        gb.add_cylinder((gx, 0.10, 1.67), (gx, 0.145, 1.67), 0.034, 0.032, segs=14, band=1)
        gb.add_cylinder((gx, 0.142, 1.67), (gx, 0.150, 1.67), 0.026, 0.026, segs=14, band=3)
    mesh_entries.append(("k5_arkham_galvanic_scholar_coat.3", gb.to_raw_mesh("k5_arkham_galvanic_scholar_coat.3", "step1_tesla_blue_atlas_skin", rigid_bone_idx=7)))"""
    new_clean_block = """    gb.add_cylinder((-0.095, -0.25, 1.65), (0.095, -0.25, 1.65), 0.015, 0.015, segs=8, band=1)
    # Built-in hat & goggles permanently removed; rear Leyden battery uses matte Napoleonic French Uniform Blue
    mesh_entries.append(("k5_arkham_galvanic_scholar_coat.3", gb.to_raw_mesh("k5_arkham_galvanic_scholar_coat.3", "step1_galvanic_pack_frblue_skin", rigid_bone_idx=7)))"""
    if old_hat_block in txt:
        txt = txt.replace(old_hat_block, new_clean_block, 1)
        b2.write_text(txt, encoding="utf-8")
        print("[2c/4] Permanently stripped built-in hat/goggles from tools/build_step2_punk_assets.py")


# ==============================================================================
# 3. RESTORE MISSING dac_plate_falcon_hood* (HOOD + MASK, LOD0..LOD4) + FIX SHADER/FLAGS
# ==============================================================================
def fix_falcon_hood_and_dac_hoods():
    lad_brf = LAD_DIR / "Resource" / "new_items_gaolu.brf"
    assert lad_brf.is_file(), f"Missing LAD source BRF: {lad_brf}"
    lad_secs = parse_brf_sections(lad_brf)
    lad_meshes = {}
    for tag, items in lad_secs:
        if tag == "mesh":
            for it in items:
                lad_meshes[it["name"]] = it

    # Extract all 10 rigged meshes of plate_falcon_hood (LOD0..LOD4, .0 hood + .1 sculpted falcon mask)
    wanted_map = [
        ("plate_falcon_hood",        "dac_plate_falcon_hood",        "dac_femaleplatearmor_falcon_hood_mtl"),
        ("plate_falcon_hood.1",      "dac_plate_falcon_hood.1",      "dac_femaleplatearmor_falcon_mask_mtl"),
        ("plate_falcon_hood.lod1",   "dac_plate_falcon_hood.lod1",   "dac_femaleplatearmor_falcon_hood_mtl"),
        ("plate_falcon_hood.lod1.1", "dac_plate_falcon_hood.lod1.1", "dac_femaleplatearmor_falcon_mask_mtl"),
        ("plate_falcon_hood.lod2",   "dac_plate_falcon_hood.lod2",   "dac_femaleplatearmor_falcon_hood_mtl"),
        ("plate_falcon_hood.lod2.1", "dac_plate_falcon_hood.lod2.1", "dac_femaleplatearmor_falcon_mask_mtl"),
        ("plate_falcon_hood.lod3",   "dac_plate_falcon_hood.lod3",   "dac_femaleplatearmor_falcon_hood_mtl"),
        ("plate_falcon_hood.lod3.1", "dac_plate_falcon_hood.lod3.1", "dac_femaleplatearmor_falcon_mask_mtl"),
        ("plate_falcon_hood.lod4",   "dac_plate_falcon_hood.lod4",   "dac_femaleplatearmor_falcon_hood_mtl"),
        ("plate_falcon_hood.lod4.1", "dac_plate_falcon_hood.lod4.1", "dac_femaleplatearmor_falcon_mask_mtl"),
    ]
    added_items = []
    for src_nm, dst_nm, dst_mat in wanted_map:
        assert src_nm in lad_meshes, f"Missing {src_nm} in {lad_brf}"
        raw = rename_mesh_and_mat_raw(lad_meshes[src_nm]["raw"], dst_nm, dst_mat)
        added_items.append({"name": dst_nm, "raw": raw})

    # Splice into dac_hoods_geo.brf (idempotent: replace if already present)
    p_dac_geo = RES_DIR / "dac_hoods_geo.brf"
    dsecs = parse_brf_sections(p_dac_geo)
    dst_names = {x["name"] for x in added_items}
    for tag, items in dsecs:
        if tag == "mesh":
            items[:] = [it for it in items if it["name"] not in dst_names]
            items.extend(added_items)
    write_brf_sections(p_dac_geo, dsecs)
    print(f"[3a/4] Packed {len(added_items)} rigged dac_plate_falcon_hood* (hood+mask LOD0..LOD4) meshes into dac_hoods_geo.brf")

    # Fix dac_femaleplatearmor_falcon_hood_mtl shader in dac_hoods_mat.brf (spec=none -> standart_shader_skin_bump_nospec_high)
    p_dac_mat = RES_DIR / "dac_hoods_mat.brf"
    msecs = parse_brf_sections(p_dac_mat)
    patched_mat = False
    for tag, items in msecs:
        if tag != "material":
            continue
        for it in items:
            if it["name"] == "dac_femaleplatearmor_falcon_hood_mtl" and it["shader"] != "standart_shader_skin_bump_nospec_high":
                it["raw"] = make_mat_raw(
                    it["name"], it["flags"],
                    "standart_shader_skin_bump_nospec_high",
                    it["diff"], it["diff2"], it["bump"], it["env"], "none",
                    spec_coef=it["spec_rgba"][0], sr=it["spec_rgba"][1], sg=it["spec_rgba"][2], sb=it["spec_rgba"][3],
                )
                patched_mat = True
    write_brf_sections(p_dac_mat, msecs)
    print(f"[3b/4] Patched dac_femaleplatearmor_falcon_hood_mtl shader in dac_hoods_mat.brf (patched={patched_mat})")

    # Fix dac_black_hood_ex in module_system/dac_hoods_items.py (remove bogus itp_covers_head on open hood_black)
    p_items = MS_DIR / "dac_hoods_items.py"
    itxt = p_items.read_text(encoding="utf-8")
    old_bh = '["dac_black_hood_ex", \'[DAC/LAD] hood black\', [("hood_black", 0)], 0x8000000c,'
    new_bh = '["dac_black_hood_ex", \'[DAC/LAD] hood black\', [("hood_black", 0)], 0x1000c,'
    if old_bh in itxt:
        itxt = itxt.replace(old_bh, new_bh, 1)
        p_items.write_text(itxt, encoding="utf-8")
        print("[3c/4] Removed bogus itp_covers_head from dac_black_hood_ex in module_system/dac_hoods_items.py")


def main():
    build_french_blue_battery_dds()
    fix_galvanic_coat_brfs()
    fix_falcon_hood_and_dac_hoods()
    print("[4/4] All BRF, DDS, and MS fixes applied cleanly!")


if __name__ == "__main__":
    main()
