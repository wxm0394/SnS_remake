#!/usr/bin/env python3
"""Fix all 3 visual issues + K4 0-duplication overhaul:
1. K5 galvanic scholar coat: strip clipping bright cyan hat + built-in goggles (comp 0..5),
   darken blinding neon cyan in step1_tesla_blue_atlas.dds, add itp_doesnt_cover_hair to
   itm_k5_arkham_silver_halide_goggles.
2. K4 Dunwall Hydro-Pressure Guard (T5 nord_veteran):
   - Fix inns_pc_steam_diving_armor_hv LOD0 material (inns_pc_vine -> inns_pc_steam_samurai)
   - Copy valid UVs from inns_pc_steam_diving_armor_hv (+LOD1..4) onto inns_pc_steam_diving_armor (+LOD1..4)
   - Fix innsmouth_gear_mat.brf diffuse suffixes & unlit tex_mul_color_alpha on steam helmets
   - Enforce 100% 0-copy-paste across ALL 34 K4 units (12 combat/guard/messenger + 22 lords/king/pretender)
     and de-duplicate K5 rhodok_castle_guard.
3. K4 Conch Helmets (k4_wh_nautilus_helm, k4_wh_abyssal_helm_a, k4_wh_abyssal_helm_b):
   - Strip undead glow_eyes / undeadface submeshes from k4_deep_guardian_helmet & _2
   - Replace itp_covers_head with itp_covers_beard so real human eyes/face render inside visor.
"""
import os, re, struct, json, math, shutil, subprocess, tempfile
import numpy as np
from PIL import Image

MOD = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
RES = f"{MOD}/Resource"
TEX = f"{MOD}/Textures"
MS  = f"{MOD}/module_system"
TOOLS = f"{MOD}/tools"

def read_str(buf, o):
    l = struct.unpack_from("<I", buf, o)[0]
    return buf[o+4:o+4+l].decode("latin1"), o+4+l

def pack_str(s):
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b

def parse_brf_sections(path):
    """Parse BRF into ordered list of (tag, items_list) preserving raw records cleanly."""
    buf = open(path, "rb").read()
    o = 0
    sections = []
    while o < len(buf):
        tag, o = read_str(buf, o)
        if tag == "end":
            break
        elif tag == "rfver ":
            ver = struct.unpack_from("<I", buf, o)[0]; o += 4
            sections.append(("rfver ", ver))
        elif tag == "texture":
            cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                fl = struct.unpack_from("<I", buf, o)[0]; o += 4
                items.append({"name": name, "flags": fl, "raw": buf[st:o]})
            sections.append(("texture", items))
        elif tag == "material":
            cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                fl = struct.unpack_from("<I", buf, o)[0]; o += 4
                sh, o = read_str(buf, o)
                d, o = read_str(buf, o)
                d2, o = read_str(buf, o)
                b, o = read_str(buf, o)
                e, o = read_str(buf, o)
                s, o = read_str(buf, o)
                spec = struct.unpack_from("<4f", buf, o); o += 16
                items.append({
                    "name": name, "flags": fl, "shader": sh,
                    "diff": d, "diff2": d2, "bump": b, "env": e, "spec_tex": s,
                    "spec_rgba": spec, "raw": buf[st:o]
                })
            sections.append(("material", items))
        elif tag == "mesh":
            cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                mflags = struct.unpack_from("<I", buf, o)[0]; o += 4
                mat, o = read_str(buf, o)
                pos_cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                pos_off = o
                o += 12 * pos_cnt
                bone_cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                bone_off = o
                for _b in range(bone_cnt):
                    bc = struct.unpack_from("<I", buf, o + 4)[0]
                    o += 8 + 8 * bc
                extra_frames = struct.unpack_from("<I", buf, o)[0]; o += 4
                ef_off = o
                for _f in range(extra_frames):
                    o += 4
                    pc = struct.unpack_from("<I", buf, o)[0]; o += 4 + 12 * pc
                    nc = struct.unpack_from("<I", buf, o)[0]; o += 4 + 12 * nc
                vtx_cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                wb = bool(mflags & 0x20000); tan = bool(mflags & 0x10000)
                stride = (28 + (13 if tan else 0)) if wb else 36
                vtx_off = o
                o += stride * vtx_cnt
                tri_cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                tri_off = o
                o += 12 * tri_cnt
                items.append({
                    "name": name, "flags": mflags, "mat": mat,
                    "pos_cnt": pos_cnt, "bone_cnt": bone_cnt,
                    "extra_frames": extra_frames, "vtx_cnt": vtx_cnt, "tri_cnt": tri_cnt,
                    "raw": buf[st:o]
                })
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
                if "raw" in it and it["raw"] is not None:
                    out += it["raw"]
                elif tag == "material":
                    out += pack_str(it["name"]) + struct.pack("<I", it["flags"])
                    for k in ("shader", "diff", "diff2", "bump", "env", "spec_tex"):
                        out += pack_str(it[k])
                    out += struct.pack("<4f", *it["spec_rgba"])
                else:
                    raise ValueError(f"Missing raw for {tag} {it['name']}")
    out += pack_str("end")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)

def unpack_mesh_full(raw):
    o = 0
    name, o = read_str(raw, o)
    mflags = struct.unpack_from("<I", raw, o)[0]; o += 4
    mat, o = read_str(raw, o)
    pos_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    pos = [struct.unpack_from("<3f", raw, o + 12*i) for i in range(pos_cnt)]; o += 12 * pos_cnt
    bone_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    bones = []
    for _ in range(bone_cnt):
        bid = struct.unpack_from("<i", raw, o)[0]
        bc = struct.unpack_from("<I", raw, o + 4)[0]; o += 8
        entries = [struct.unpack_from("<if", raw, o + 8*i) for i in range(bc)]; o += 8 * bc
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
    vtx_raw = [raw[o + stride*i : o + stride*(i+1)] for i in range(vtx_cnt)]
    o += stride * vtx_cnt
    tri_cnt = struct.unpack_from("<I", raw, o)[0]; o += 4
    tris = [struct.unpack_from("<3I", raw, o + 12*i) for i in range(tri_cnt)]; o += 12 * tri_cnt
    assert o == len(raw), f"Trailing bytes in {name}: {o} vs {len(raw)}"
    return {
        "name": name, "flags": mflags, "mat": mat, "pos": pos, "bones": bones,
        "ef_cnt": ef_cnt, "ef_bytes": ef_bytes, "vtx_raw": vtx_raw, "tris": tris,
        "wb": wb, "tan": tan, "stride": stride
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

# ==============================================================================
# PART 1A: Strip hat + built-in goggles from k5_arkham_galvanic_scholar_coat.3
# ==============================================================================
print("=== [1A] Stripping hat & built-in goggles from k5_arkham_galvanic_scholar_coat.3 ===")
p_step1 = f"{RES}/step1_kitbash_geo.brf"
secs = parse_brf_sections(p_step1)
for tag, items in secs:
    if tag != "mesh": continue
    for it in items:
        if it["name"] == "k5_arkham_galvanic_scholar_coat.3":
            m = unpack_mesh_full(it["raw"])
            assert m["ef_cnt"] == 0
            # Keep ONLY triangles where ALL 3 vertices belong to back Leyden pack (y <= -0.075 and z <= 1.70)
            keep_tris = []
            for a, b, c in m["tris"]:
                pa = m["pos"][struct.unpack_from("<I", m["vtx_raw"][a], 0)[0]]
                pb = m["pos"][struct.unpack_from("<I", m["vtx_raw"][b], 0)[0]]
                pc = m["pos"][struct.unpack_from("<I", m["vtx_raw"][c], 0)[0]]
                if all(p[1] <= -0.075 and p[2] <= 1.700 for p in (pa, pb, pc)):
                    keep_tris.append((a, b, c))
            # Compact vertices and positions cleanly
            used_v = sorted(set(x for t in keep_tris for x in t))
            v_map = {old: new for new, old in enumerate(used_v)}
            used_p = sorted(set(struct.unpack_from("<I", m["vtx_raw"][old_v], 0)[0] for old_v in used_v))
            p_map = {old: new for new, old in enumerate(used_p)}
            new_pos = [m["pos"][old_p] for old_p in used_p]
            new_vtx = []
            for old_v in used_v:
                vr = bytearray(m["vtx_raw"][old_v])
                old_pi = struct.unpack_from("<I", vr, 0)[0]
                struct.pack_into("<I", vr, 0, p_map[old_pi])
                new_vtx.append(bytes(vr))
            new_tris = [(v_map[a], v_map[b], v_map[c]) for a, b, c in keep_tris]
            new_bones = []
            for bid, entries in m["bones"]:
                ne = [(p_map[vi], wt) for vi, wt in entries if vi in p_map]
                if ne:
                    new_bones.append((bid, ne))
            print(f"  k5_arkham_galvanic_scholar_coat.3: pos {len(m['pos'])}->{len(new_pos)}, vtx {len(m['vtx_raw'])}->{len(new_vtx)}, tris {len(m['tris'])}->{len(new_tris)}")
            print(f"  New bbox: Y[{min(p[1] for p in new_pos):.3f},{max(p[1] for p in new_pos):.3f}] Z[{min(p[2] for p in new_pos):.3f},{max(p[2] for p in new_pos):.3f}]")
            m["pos"] = new_pos; m["vtx_raw"] = new_vtx; m["tris"] = new_tris; m["bones"] = new_bones
            it["raw"] = pack_mesh_full(m)
write_brf_sections(p_step1, secs)

# ==============================================================================
# PART 1B: Tone down neon cyan in step1_tesla_blue_atlas.dds (full 10/10 mips!)
# ==============================================================================
print("=== [1B] Toning down blinding neon cyan in step1_tesla_blue_atlas.dds ===")
p_tesla = f"{TEX}/step1_tesla_blue_atlas.dds"
with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf1, tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf2:
    png_in, png_out = tf1.name, tf2.name
try:
    subprocess.check_call(["convert", f"{p_tesla}[0]", png_in])
    im = Image.open(png_in).convert("RGB")
    arr = np.array(im, dtype=np.float32)
    h, w, _ = arr.shape
    # Band 3 (y in [h//2, 3*h//4]): stark bright silver -> weathered dark pewter steel
    arr[h//2:3*h//4, :, :] *= 0.68
    # Band 4 (y >= 3*h//4): blinding neon cyan -> deep dark Victorian cobalt glass
    band4 = arr[3*h//4:, :, :]
    band4[:, :, 0] *= 0.35   # R
    band4[:, :, 1] *= 0.42   # G
    band4[:, :, 2] *= 0.62   # B
    arr[3*h//4:, :, :] = band4
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(png_out)
    tmp_dds = p_tesla + ".tmp.dds"
    subprocess.check_call([
        "convert", png_out,
        "-define", "dds:compression=dxt1",
        "-define", "dds:mipmaps=10",
        tmp_dds
    ])
    os.replace(tmp_dds, p_tesla)
    print(f"  Updated {p_tesla} (DXT1, full 10/10 mips)")
finally:
    for p in (png_in, png_out):
        if os.path.exists(p): os.unlink(p)

# ==============================================================================
# PART 1C: Fix innsmouth_gear_geo.brf & innsmouth_gear_mat.brf
#   - inns_pc_steam_diving_armor_hv LOD0 mat: inns_pc_vine -> inns_pc_steam_samurai
#   - inns_pc_steam_diving_armor (+LOD1..4): copy UVs from _hv (+LOD1..4)
#   - innsmouth_gear_mat.brf: fix unlit tex_mul_color_alpha on steam helmets & .dds suffix
# ==============================================================================
print("=== [1C] Fixing innsmouth_gear_geo.brf & innsmouth_gear_mat.brf ===")
p_inns_geo = f"{RES}/innsmouth_gear_geo.brf"
secs = parse_brf_sections(p_inns_geo)
mesh_by_name = {}
for tag, items in secs:
    if tag == "mesh":
        for it in items:
            mesh_by_name[it["name"]] = it

# 1. Fix hv LOD0 material (inns_pc_vine -> inns_pc_steam_samurai)
hv0 = unpack_mesh_full(mesh_by_name["inns_pc_steam_diving_armor_hv"]["raw"])
print(f"  inns_pc_steam_diving_armor_hv mat: {hv0['mat']} -> inns_pc_steam_samurai")
hv0["mat"] = "inns_pc_steam_samurai"
mesh_by_name["inns_pc_steam_diving_armor_hv"]["raw"] = pack_mesh_full(hv0)

# 2. Copy UVs from _hv to std across LOD0..LOD4 wherever std UVs are zeroed!
for suf in ["", ".lod1", ".lod2", ".lod3", ".lod4"]:
    k_std = "inns_pc_steam_diving_armor" + suf
    k_hv  = "inns_pc_steam_diving_armor_hv" + suf
    if k_std not in mesh_by_name or k_hv not in mesh_by_name:
        continue
    ms = unpack_mesh_full(mesh_by_name[k_std]["raw"])
    mh = unpack_mesh_full(mesh_by_name[k_hv]["raw"])
    uv_off_s = 20 if ms["wb"] else 28
    uv_off_h = 20 if mh["wb"] else 28
    max_uv_s = max(max(abs(struct.unpack_from("<2f", vr, uv_off_s)[0]), abs(struct.unpack_from("<2f", vr, uv_off_s)[1])) for vr in ms["vtx_raw"])
    if max_uv_s < 1e-4 and len(ms["vtx_raw"]) == len(mh["vtx_raw"]):
        new_vtx = []
        for vrs, vrh in zip(ms["vtx_raw"], mh["vtx_raw"]):
            ba = bytearray(vrs)
            u, v = struct.unpack_from("<2f", vrh, uv_off_h)
            struct.pack_into("<2f", ba, uv_off_s, u, v)
            new_vtx.append(bytes(ba))
        ms["vtx_raw"] = new_vtx
        mesh_by_name[k_std]["raw"] = pack_mesh_full(ms)
        print(f"  Copied {len(new_vtx)} UVs: {k_hv} -> {k_std}")
    else:
        print(f"  Skipped UV copy on {k_std} (max_uv={max_uv_s:.3f}, len_s={len(ms['vtx_raw'])}, len_h={len(mh['vtx_raw'])})")

write_brf_sections(p_inns_geo, secs)

p_inns_mat = f"{RES}/innsmouth_gear_mat.brf"
msecs = parse_brf_sections(p_inns_mat)
tex_set = set()
for tag, items in msecs:
    if tag == "texture":
        for it in items: tex_set.add(it["name"])
for tag, items in msecs:
    if tag != "material": continue
    for it in items:
        changed = False
        if it["name"] in ("inns_pc_steam_helmets", "inns_pc_steam_punk_hat", "inns_pc_steam_punk_hat_five"):
            if it["shader"] == "tex_mul_color_alpha":
                it["shader"] = "standart_shader_nobump_nospec"
                changed = True
        # Ensure .dds suffix matches texture table on key steam/diving materials
        if it["name"] in ("inns_pc_steam_samurai", "inns_pc_steam_helmets", "inns_pc_steam_punk_clothes_four", "inns_pc_steam_punk_clothes_two"):
            if not it["diff"].lower().endswith(".dds") and (it["diff"] + ".dds") in tex_set:
                it["diff"] = it["diff"] + ".dds"
                changed = True
        if changed:
            it["raw"] = None
            print(f"  Updated mat {it['name']}: shader={it['shader']} diff={it['diff']}")
write_brf_sections(p_inns_mat, msecs)

# ==============================================================================
# PART 1D: Strip undead glow_eyes & undeadface from k4_deep_guardian_helmet & _2
# ==============================================================================
print("=== [1D] Stripping undead eyes/face submeshes from k4_deep_guardian_helmet & _2 ===")
p_k4_geo = f"{RES}/k4_whaler_gear_geo.brf"
k4secs = parse_brf_sections(p_k4_geo)
strip_names = {
    "k4_deep_guardian_helmet.1",
    "k4_deep_guardian_helmet.2",
    "k4_deep_guardian_helmet_2.1",
    "k4_deep_guardian_helmet_2.2",
}
for tag, items in k4secs:
    if tag == "mesh":
        before = len(items)
        items[:] = [it for it in items if it["name"] not in strip_names]
        print(f"  k4_whaler_gear_geo.brf: removed {before - len(items)} undead submeshes ({sorted(strip_names)})")
write_brf_sections(p_k4_geo, k4secs)

# ==============================================================================
# PART 2: Fix Item Flags (goggles hair + conch helmets face + T5 diving armor stat)
# ==============================================================================
print("=== [2] Patching item flags in step2_punk_items.py, k4_whaler_gear_items.py, innsmouth_gear_items.py ===")

# 2A: k5_arkham_silver_halide_goggles -> add itp_doesnt_cover_hair
p_s2 = f"{MS}/step2_punk_items.py"
txt = open(p_s2, encoding="utf-8").read()
old_gogg = '''  ["k5_arkham_silver_halide_goggles", "[K5/ARKHAM] Arkham Silver-Halide Aether-Spectrum Goggles", [("k5_arkham_silver_halide_goggles", 0)],
   itp_type_head_armor|itp_merchandise, 0, 1280,'''
new_gogg = '''  ["k5_arkham_silver_halide_goggles", "[K5/ARKHAM] Arkham Silver-Halide Aether-Spectrum Goggles", [("k5_arkham_silver_halide_goggles", 0)],
   itp_type_head_armor|itp_merchandise|itp_doesnt_cover_hair, 0, 1280,'''
if new_gogg not in txt:
    assert old_gogg in txt, "Could not find k5_arkham_silver_halide_goggles block"
    txt = txt.replace(old_gogg, new_gogg, 1)
    open(p_s2, "w", encoding="utf-8").write(txt)
    print("  Added itp_doesnt_cover_hair to itm_k5_arkham_silver_halide_goggles")

# 2B: k4_wh_nautilus_helm, k4_wh_abyssal_helm_a, k4_wh_abyssal_helm_b -> replace itp_covers_head with itp_covers_beard
p_k4i = f"{MS}/k4_whaler_gear_items.py"
txt = open(p_k4i, encoding="utf-8").read()
for old_h, new_h in [
    (
        '["k4_wh_nautilus_helm", \'[K4/WHALE] Forged Nautilus-Shell Barbute\', [("k4_deep_cultist_helmet", 0)], itp_type_head_armor|itp_merchandise|itp_covers_head,',
        '["k4_wh_nautilus_helm", \'[K4/WHALE] Forged Nautilus-Shell Barbute\', [("k4_deep_cultist_helmet", 0)], itp_type_head_armor|itp_merchandise|itp_covers_beard,'
    ),
    (
        '["k4_wh_abyssal_helm_a", \'[K4/WHALE] Abyssal Nautilus Visored Helm\', [("k4_deep_guardian_helmet", 0)], itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature,',
        '["k4_wh_abyssal_helm_a", \'[K4/WHALE] Abyssal Nautilus Visored Helm\', [("k4_deep_guardian_helmet", 0)], itp_type_head_armor|itp_merchandise|itp_covers_beard|itp_attach_armature,'
    ),
    (
        '["k4_wh_abyssal_helm_b", \'[K4/WHALE] Horned Reef-Lord Nautilus Helm\', [("k4_deep_guardian_helmet_2", 0)], itp_type_head_armor|itp_merchandise|itp_covers_head|itp_attach_armature,',
        '["k4_wh_abyssal_helm_b", \'[K4/WHALE] Horned Reef-Lord Nautilus Helm\', [("k4_deep_guardian_helmet_2", 0)], itp_type_head_armor|itp_merchandise|itp_covers_beard|itp_attach_armature,'
    ),
]:
    if new_h not in txt:
        assert old_h in txt, f"Missing helmet line: {old_h[:60]}"
        txt = txt.replace(old_h, new_h, 1)
        print(f"  Fixed face flag on {old_h[2:26]}")
open(p_k4i, "w", encoding="utf-8").write(txt)

# 2C: Tune inns_pc_mlk_div_armor_vangard (T5 Dunwall Hydro-Pressure Guard armor) body_armor 44->56, leg_armor 14->28
p_inns_i = f"{MS}/innsmouth_gear_items.py"
txt = open(p_inns_i, encoding="utf-8").read()
old_v = '["inns_pc_mlk_div_armor_vangard", \'[INNS/PC] Morlok Vanguard Suit\', [("inns_pc_steam_diving_armor", 0)], 0x101000d, 0x0, 3020, weight(15.00) | abundance(100) | head_armor(10) | body_armor(44) | leg_armor(14)'
new_v = '["inns_pc_mlk_div_armor_vangard", \'[INNS/PC] Morlok Vanguard Suit\', [("inns_pc_steam_diving_armor", 0)], 0x101000d, 0x0, 4800, weight(18.00) | abundance(100) | head_armor(10) | body_armor(56) | leg_armor(28)'
if new_v not in txt and old_v in txt:
    txt = txt.replace(old_v, new_v, 1)
    open(p_inns_i, "w", encoding="utf-8").write(txt)
    print("  Tuned itm_inns_pc_mlk_div_armor_vangard to T5 stats (body=56, leg=28)")

# ==============================================================================
# PART 3: 0-Copy-Paste Roster Update across ALL 34 K4 units + K5 castle guard
# ==============================================================================
print("=== [3] Updating nord_overhaul_spec.json, nord_npc_overhaul_spec.json, rhodok_overhaul_spec.json ===")

# 3A: nord_overhaul_spec.json (12 combat/guard/messenger units — 12/12 UNIQUE body armors!)
p_ns = f"{TOOLS}/nord_overhaul_spec.json"
ns = json.load(open(p_ns, encoding="utf-8"))

k4_combat_body_plan = {
    "nord_recruit":         ["itm_inns_bw_tavern_apron"],
    "nord_footman":         ["itm_k4_wh_oilskin_apron_dark"],
    "nord_trained_footman": ["itm_inns_bw_fisher_2"],
    "nord_warrior":         ["itm_inns_pc_mlk_coat_br"],
    "nord_veteran":         ["itm_inns_pc_mlk_div_armor_vangard"],       # FIXED Art-Deco Black Whale-Oil Hydraulic Suit!
    "nord_champion":        ["itm_k4_wh_diving_suit"],                   # EXCLUSIVE Siebe-Gorman Heavy Brass Diving Suit!
    "nord_huntsman":        ["itm_k4_wh_oilskin_apron_yellow"],
    "nord_archer":          ["itm_inns_bw_fisher_3"],
    "nord_veteran_archer":  ["itm_inns_pc_corsair_armor_ensign"],
    "nord_prison_guard":    ["itm_k4_wh_dagon_cultist_knight"],          # Dark-blue ribbed scale cuirass (Image 1)!
    "nord_castle_guard":    ["itm_k4_wh_abyssal_knight_plate"],          # Deep-Reef Nautilus Plate!
    "nord_messenger":       ["itm_inns_pc_corsair_armor_midshipman"],
}

# Identify all body armor item IDs from item_kinds1.txt so we cleanly replace ONLY body armor slots
body_set = set()
for l in open(f"{MOD}/item_kinds1.txt", encoding="utf-8", errors="ignore").read().splitlines()[2:]:
    s = l.strip()
    if s.startswith("itm_"):
        p = s.split()
        nm = int(p[3])
        if (int(p[4 + 2*nm]) & 0xFF) == 13:
            body_set.add(p[0])

for tid, new_bodies in k4_combat_body_plan.items():
    assert tid in ns["troops"], f"Missing {tid} in nord_overhaul_spec.json"
    old_items = ns["troops"][tid]["items"]
    non_bodies = [x for x in old_items if x not in body_set]
    # Also ensure nord_prison_guard & nord_castle_guard helmets are distinct and fixed
    if tid == "nord_prison_guard":
        non_bodies = [x for x in non_bodies if x != "itm_inns_pc_mlk_div_helm_horned"]
    elif tid == "nord_castle_guard":
        non_bodies = [x for x in non_bodies if x not in ("itm_k4_wh_diving_helmet", "itm_inns_pc_mlk_div_helm_div")]
        non_bodies.insert(0, "itm_k4_wh_abyssal_helm_b")
    elif tid == "nord_veteran":
        # T5 gets caged copper diving helmet + horned diving helmet (NOT T6's 12-bolt diving helmet!)
        non_bodies = [x for x in non_bodies if x != "itm_k4_wh_hazard_helmet"]
    elif tid == "nord_champion":
        # T6 gets EXCLUSIVE 12-bolt brass diving helmet (no sharing with T5 or guards!)
        non_bodies = [x for x in non_bodies if x not in ("itm_k4_wh_hazard_helmet", "itm_k4_wh_abyssal_helm_b")]
    ns["troops"][tid]["items"] = new_bodies + non_bodies

json.dump(ns, open(p_ns, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"  Updated {p_ns}: all 12 K4 combat/guard/messenger units now have 100% unique body armors")

# 3B: nord_npc_overhaul_spec.json (22 K4 Lords + King + Pretender — 22/22 UNIQUE battle armors, 0 overlap with combat!)
p_nns = f"{TOOLS}/nord_npc_overhaul_spec.json"
nns = json.load(open(p_nns, encoding="utf-8"))

k4_lord_battle_body_plan = {
    "kingdom_4_lord":      "itm_inns_pc_mlk_div_armor_hv_vangard",  # FIXED Rusted Bronze/Copper Heavy Hydraulic Suit (King exclusive!)
    "kingdom_4_pretender": "itm_k4_npc_black_admiral_coat",
    "knight_4_1":          "itm_k4_wh_skaab_diver_suit",
    "knight_4_2":          "itm_k4_wh_abyssal_guardian_mail",
    "knight_4_3":          "itm_k4_npc_navy_captain_coat",
    "knight_4_4":          "itm_k4_npc_slate_captain_coat",
    "knight_4_5":          "itm_k4_npc_mahogany_captain_coat",
    "knight_4_6":          "itm_k4_npc_baron_frock_coat",
    "knight_4_7":          "itm_bw_sp_union_uniform_guard",
    "knight_4_8":          "itm_bw_sp_union_uniform_raider",
    "knight_4_9":          "itm_bw_sp_union_uniform_rifleman",
    "knight_4_10":         "itm_pirate_duel",
    "knight_4_11":         "itm_inns_be_pru_torso_infantry9",
    "knight_4_12":         "itm_inns_pc_mlk_leather_uniform_br",
    "knight_4_13":         "itm_bw_scn_sloppy_trench_coat",
    "knight_4_14":         "itm_empire_armour_pistolier3",
    "knight_4_15":         "itm_empire_eliteknight",
    "knight_4_16":         "itm_gothic_hv_vampire_plate_armour_black",
    "knight_4_17":         "itm_gothic_hv_vampire_armour31",
    "knight_4_18":         "itm_gothic_hv_vampire_armour32",
    "knight_4_19":         "itm_gothic_hv_vampire_armour37",
    "knight_4_20":         "itm_gothic_hv_vampire_armour38",
}

# Verify 34/34 uniqueness before writing!
all_34 = [v[0] for v in k4_combat_body_plan.values()] + list(k4_lord_battle_body_plan.values())
assert len(all_34) == len(set(all_34)) == 34, f"Duplicate detected in K4 34-unit plan! {len(all_34)} vs {len(set(all_34))}"

for tid, new_battle_body in k4_lord_battle_body_plan.items():
    assert tid in nns["troops"], f"Missing {tid} in nord_npc_overhaul_spec.json"
    items = nns["troops"][tid]["items"]
    # Replace first body armor (battle armor) while preserving civilian coat (2nd body armor if itp_civilian)
    replaced = False
    new_items = []
    for x in items:
        if x in body_set and not replaced:
            new_items.append(new_battle_body)
            replaced = True
        else:
            new_items.append(x)
    if not replaced:
        new_items.insert(0, new_battle_body)
    # Give kingdom_4_lord hazard_helmet instead of duplicating T6's diving_helmet
    if tid == "kingdom_4_lord":
        new_items = ["itm_k4_wh_hazard_helmet" if x == "itm_k4_wh_diving_helmet" else x for x in new_items]
    nns["troops"][tid]["items"] = new_items

json.dump(nns, open(p_nns, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"  Updated {p_nns}: all 22 K4 Lords/King/Pretender + 12 K4 combat/guard units = 34/34 UNIQUE body armors!")

# 3C: rhodok_overhaul_spec.json: de-duplicate rhodok_castle_guard off itm_k5_arkham_galvanic_scholar_coat
p_rs = f"{TOOLS}/rhodok_overhaul_spec.json"
rs = json.load(open(p_rs, encoding="utf-8"))
if "rhodok_castle_guard" in rs["troops"]:
    old = rs["troops"]["rhodok_castle_guard"]["items"]
    rs["troops"]["rhodok_castle_guard"]["items"] = [x for x in old if x != "itm_k5_arkham_galvanic_scholar_coat"]
    json.dump(rs, open(p_rs, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("  De-duplicated rhodok_castle_guard off itm_k5_arkham_galvanic_scholar_coat")

# Apply all 3 updated specs to module_troops.py
for spec in [p_ns, p_nns, p_rs]:
    subprocess.check_call(["python3", f"{TOOLS}/batch_equip_troops.py", "apply", "--spec", spec])

print("\n=== ALL PART 1-3 FIXES APPLIED SUCCESSFULLY ===")
