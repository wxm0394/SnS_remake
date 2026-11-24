#!/usr/bin/env python3
"""
Fix remaining rigging & Linux skin-shader defects across SnS_Gothic_Lab BRFs:
1. Rig `bw_sp_union_shanna_w_gasmask_2.1` (b=0 submesh inside an itp_attach_armature
   headgear whose .0 submesh is rigged to head bone 9) 100% to bone 9 and bind it to
   cloned skin material `bw_sp_wb_mortars_stat_skin` (leaving static `bw_sp_wb_mortars_stat` untouched).
2. In `wsc_strongholds_mat.brf`, `srml_strongholds_mat.brf`, and `khergit_west_mat.brf`,
   upgrade purely-rigged (`rigged > 0 and static == 0`) armor/boot/horse materials from
   non-skin / 2D UI shaders (`tex_mul_color_alpha`, `standart_shader_nobump_nospec`,
   `standart_shader_bump_nospec`, `standart_shader_bump_nospec_high`,
   `specular_shader_noskin_bump_high`, `specular_shader`) to their exact verified
   Linux-safe `*_skin_*` shader counterparts in CommonRes/core_shaders.brf.
"""
import os
import struct

MOD = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
RES = f"{MOD}/Resource"

SKIN_UPGRADE = {
    "tex_mul_color_alpha": "standart_shader_skin_nobump_nospec",
    "standart_shader_nobump_nospec": "standart_shader_skin_nobump_nospec",
    "standart_shader_bump_nospec": "standart_shader_skin_bump_nospec",
    "standart_shader_bump_nospec_high": "standart_shader_skin_bump_nospec_high",
    "specular_shader_noskin_bump_high": "specular_shader_skin_bump_high",
    "specular_shader": "specular_shader_skin",
}


def read_str(buf, o):
    l = struct.unpack_from("<I", buf, o)[0]
    return buf[o + 4 : o + 4 + l].decode("latin1"), o + 4 + l


def pack_str(s):
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def parse_brf(path, stop_on_unknown=False):
    buf = open(path, "rb").read()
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
                spec = struct.unpack_from("<4f", buf, o)
                o += 16
                items.append({
                    "name": name, "flags": fl, "shader": sh,
                    "diff": d, "diff2": d2, "bump": b, "env": e, "spec_tex": s,
                    "spec_rgba": spec, "raw": buf[st:o],
                })
            sections.append(("material", items))
        elif tag == "mesh":
            cnt = struct.unpack_from("<I", buf, o)[0]
            o += 4
            items = []
            for _ in range(cnt):
                st = o
                name, o = read_str(buf, o)
                mflags = struct.unpack_from("<I", buf, o)[0]
                o += 4
                mat, o = read_str(buf, o)
                pos_cnt = struct.unpack_from("<I", buf, o)[0]
                pos_off = o + 4
                o += 4 + 12 * pos_cnt
                bone_cnt = struct.unpack_from("<I", buf, o)[0]
                bone_off = o
                o += 4
                for _b in range(bone_cnt):
                    bc = struct.unpack_from("<I", buf, o + 4)[0]
                    o += 8 + 8 * bc
                ef_off = o
                ef_cnt = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _f in range(ef_cnt):
                    o += 4
                    pc = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 12 * pc
                    nc = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 12 * nc
                vtx_cnt = struct.unpack_from("<I", buf, o)[0]
                o += 4
                wb = bool(mflags & 0x20000)
                tan = bool(mflags & 0x10000)
                stride = (28 + (13 if tan else 0)) if wb else 36
                o += stride * vtx_cnt
                tri_cnt = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * tri_cnt
                items.append({
                    "name": name, "flags": mflags, "mat": mat,
                    "pos_cnt": pos_cnt, "bone_cnt": bone_cnt,
                    "pos_end_rel": bone_off - st,
                    "tail_rel": ef_off - st,
                    "raw": buf[st:o],
                })
            sections.append(("mesh", items))
        elif stop_on_unknown:
            break
        else:
            raise ValueError(f"Unsupported section {tag!r} in {path}")
    return sections


def write_brf(path, sections):
    out = bytearray()
    for tag, data in sections:
        out += pack_str(tag)
        if tag == "rfver ":
            out += struct.pack("<I", data)
        elif tag == "texture":
            out += struct.pack("<I", len(data))
            for it in data:
                out += it["raw"]
        elif tag == "material":
            out += struct.pack("<I", len(data))
            for it in data:
                if it.get("raw") is not None:
                    out += it["raw"]
                else:
                    out += pack_str(it["name"]) + struct.pack("<I", it["flags"])
                    for k in ("shader", "diff", "diff2", "bump", "env", "spec_tex"):
                        out += pack_str(it[k])
                    out += struct.pack("<4f", *it["spec_rgba"])
        elif tag == "mesh":
            out += struct.pack("<I", len(data))
            for it in data:
                out += it["raw"]
    out += pack_str("end")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)


def fix_bw_gasmask():
    mat_path = f"{RES}/bw_steampunk_gear_mat.brf"
    geo_path = f"{RES}/bw_steampunk_gear_geo.brf"

    mat_secs = parse_brf(mat_path)
    mat_changed = False
    for tag, items in mat_secs:
        if tag == "material":
            names = {it["name"] for it in items}
            if "bw_sp_wb_mortars_stat_skin" not in names:
                src = next(it for it in items if it["name"] == "bw_sp_wb_mortars_stat")
                cloned = dict(src)
                cloned["name"] = "bw_sp_wb_mortars_stat_skin"
                cloned["shader"] = "standart_shader_skin_nobump_nospec"
                cloned["raw"] = None
                items.append(cloned)
                mat_changed = True
    if mat_changed:
        write_brf(mat_path, mat_secs)
        print("[FIX] Cloned bw_sp_wb_mortars_stat_skin (standart_shader_skin_nobump_nospec) in bw_steampunk_gear_mat.brf")

    geo_secs = parse_brf(geo_path)
    geo_changed = False
    for tag, items in geo_secs:
        if tag == "mesh":
            for it in items:
                if it["name"] == "bw_sp_union_shanna_w_gasmask_2.1" and it["bone_cnt"] == 0:
                    raw = it["raw"]
                    # Replace material name + insert bone 9 weighting for all pos_cnt vertices
                    o = 0
                    mname, o = read_str(raw, o)
                    mflags = struct.unpack_from("<I", raw, o)[0]
                    o += 4
                    old_mat, o = read_str(raw, o)
                    pos_block = raw[o : it["pos_end_rel"]]
                    tail_block = raw[it["tail_rel"] :]
                    bone_block = bytearray()
                    bone_block += struct.pack("<I", 1)  # 1 bone (head = 9)
                    bone_block += struct.pack("<iI", 9, it["pos_cnt"])
                    for vi in range(it["pos_cnt"]):
                        bone_block += struct.pack("<if", vi, 1.0)
                    it["raw"] = (
                        pack_str(mname)
                        + struct.pack("<I", mflags)
                        + pack_str("bw_sp_wb_mortars_stat_skin")
                        + pos_block
                        + bytes(bone_block)
                        + tail_block
                    )
                    it["bone_cnt"] = 1
                    geo_changed = True
    if geo_changed:
        write_brf(geo_path, geo_secs)
        print("[FIX] Rigged bw_sp_union_shanna_w_gasmask_2.1 (464 verts -> head bone 9) in bw_steampunk_gear_geo.brf")


def collect_global_mat_usage():
    usage = {}
    for fn in sorted(os.listdir(RES)):
        if not fn.endswith(".brf"):
            continue
        try:
            secs = parse_brf(f"{RES}/{fn}", stop_on_unknown=True)
        except Exception:
            continue
        for tag, items in secs:
            if tag == "mesh":
                for it in items:
                    u = usage.setdefault(it["mat"], [0, 0])
                    if it["bone_cnt"] > 0:
                        u[0] += 1
                    else:
                        u[1] += 1
    return usage


def fix_purely_rigged_shaders():
    usage = collect_global_mat_usage()
    for bname in ("wsc_strongholds_mat.brf", "srml_strongholds_mat.brf", "khergit_west_mat.brf"):
        bp = f"{RES}/{bname}"
        secs = parse_brf(bp)
        upgraded = []
        for tag, items in secs:
            if tag == "material":
                for it in items:
                    rig, sta = usage.get(it["name"], (0, 0))
                    if rig > 0 and sta == 0 and it["shader"] in SKIN_UPGRADE:
                        old_sh = it["shader"]
                        new_sh = SKIN_UPGRADE[old_sh]
                        it["shader"] = new_sh
                        it["raw"] = None
                        upgraded.append((it["name"], old_sh, new_sh))
        if upgraded:
            write_brf(bp, secs)
            print(f"[FIX] {bname}: upgraded {len(upgraded)} purely-rigged materials to Linux skin shaders:")
            for mn, osh, nsh in upgraded[:15]:
                print(f"      {mn:42s}: {osh} -> {nsh}")
            if len(upgraded) > 15:
                print(f"      ... and {len(upgraded) - 15} more")


if __name__ == "__main__":
    fix_bw_gasmask()
    fix_purely_rigged_shaders()
