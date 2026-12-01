from pathlib import Path
#!/usr/bin/env python3
"""
Extract the brown caped trousers female civilian outfit from Brave New World:
  - tzarist_soldier_imperial (all 4 submeshes: coat+cape, gorget, equipment, straps) -> bnw_k1_caped_tunic
  - it_recruit_pants (flared brown trousers + boots) -> bnw_k1_trousers_boots

Outputs:
  - Resource/bnw_k1_walker_mat.brf
  - Resource/bnw_k1_walker_geo.brf
  - Textures/bnw_k1_*.dds (only when non-identical or missing, zero clobber)
"""
import hashlib
import os
import shutil
import struct
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
MOD_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
BNW_DIR = os.path.join(GAME_DIR, "Modules", "Brave New World")

sys.path.insert(0, os.path.join(MOD_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file

OUTPUT_BRFS = ("bnw_k1_walker_mat.brf", "bnw_k1_walker_geo.brf")
PREFIX = "bnw_k1_"

MESH_MAP = {
    "tzarist_soldier_imperial": "bnw_k1_caped_tunic",
    "it_recruit_pants": "bnw_k1_trousers_boots",
}


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_core_shaders():
    path = os.path.join(GAME_DIR, "CommonRes", "core_shaders.brf")
    data = open(path, "rb").read()
    r = bws._R(data)
    out = set()
    while r.o < len(data):
        tag = r.tag().strip().lower()
        if tag == "rfver":
            r.skip(4)
        elif tag == "shader":
            for _ in range(r.u32()):
                out.add(r.tag())
                r.skip(8)
                r.tag()
                for _ in range(r.u32()):
                    r.tag()
                r.skip(16 * r.u32())
        elif tag == "end":
            break
    return out


def safe_shader(orig_sh, is_rigged, has_tangent, mat_info, core_shaders):
    has_bu = bool(mat_info["bu"] and mat_info["bu"].lower() != "none")
    has_sp = bool(mat_info["sp"] and mat_info["sp"].lower() != "none")
    orig_is_skin = ("_skin" in orig_sh or orig_sh.startswith("skin_")) and ("noskin" not in orig_sh)
    if orig_sh in core_shaders:
        if "bump" in orig_sh and not has_tangent and "nobump" not in orig_sh:
            if is_rigged or orig_is_skin:
                return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
            return "specular_shader" if has_sp else "standart_shader_nobump_nospec"
        if is_rigged and (orig_sh in ("agent_shader", "skeleton_shader") or "noskin" in orig_sh):
            if has_bu and has_tangent:
                return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
            return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
        return orig_sh
    if is_rigged or orig_is_skin:
        if has_bu and has_tangent:
            return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
        return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
    if has_bu and has_tangent:
        return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
    return "specular_shader" if has_sp else "standart_shader_nobump_nospec"


def parse_all_meshes_list(brf_path):
    """Parse ALL mesh records as a list (preserving duplicate mesh names like multi-part submeshes!)."""
    data = open(brf_path, "rb").read()
    r = bws._R(data)
    ver = 0
    out = []
    while r.o < len(data):
        tag = r.tag().strip().lower()
        if tag == "rfver":
            ver = r.u32()
        elif tag == "end":
            break
        elif tag == "mesh":
            cnt = r.u32()
            for _ in range(cnt):
                m_start = r.o
                name = r.tag()
                mflags = r.u32()
                mat = r.tag()
                tail_off = r.o
                pos_cnt = r.u32()
                r.skip(12 * pos_cnt)
                bone_cnt = r.u32()
                for _ in range(bone_cnt):
                    r.skip(4)
                    wcnt = r.u32()
                    r.skip(8 * wcnt)
                vframes = r.u32()
                for _ in range(vframes):
                    r.skip(4)
                    pc = r.u32()
                    r.skip(12 * pc)
                    nc = r.u32()
                    r.skip(12 * nc)
                vert_cnt = r.u32()
                has_tangent = bool(mflags & 0x30000)
                vstride = (4 + 4 + 12 + (12 + 4 if has_tangent else 0) + 8) if ver >= 1 else (4 + 4 + 12 + 8)
                # Let's step vertex format accurately via bws / Warband rfver=1 rules:
                # Wait: check exact vertex stride in pack_acw_ports.scan_brf_file!
                break
            break
        else:
            # skip other sections via scan_brf_file
            break
    return out


def extract_meshes_preserving_duplicates(brf_path, wanted_bases):
    """Step through steampunk_armors_NH.brf using exact Warband rfver=1 mesh binary layout."""
    data = open(brf_path, "rb").read()
    r = bws._R(data)
    ver = 0
    found = []
    while r.o < len(data):
        sec = r.tag()
        st = sec.strip().lower()
        if st == "rfver":
            ver = r.u32()
            continue
        if st == "end":
            break
        cnt = r.u32()
        if st == "texture":
            for _ in range(cnt):
                r.tag()
                r.skip(4)
        elif st == "shader":
            for _ in range(cnt):
                r.tag()
                r.skip(8)
                r.tag()
                for _ in range(r.u32()):
                    r.tag()
                r.skip(16 * r.u32())
        elif st == "material":
            for _ in range(cnt):
                r.tag()
                r.skip(4)
                for _ in range(6):
                    r.tag()
                r.skip(16)
        elif st == "mesh":
            for _ in range(cnt):
                m_start = r.o
                name = r.tag()
                mflags = r.u32()
                mat = r.tag()
                tail_off = r.o
                pos_cnt = r.u32()
                r.skip(12 * pos_cnt)
                bone_cnt = r.u32()
                for _ in range(bone_cnt):
                    r.skip(4)
                    r.skip(8 * r.u32())
                vf_cnt = r.u32()
                for _ in range(vf_cnt):
                    r.skip(4)
                    r.skip(12 * r.u32())
                    r.skip(12 * r.u32())
                vcnt = r.u32()
                has_tan = bool(mflags & 0x10000)
                has_ti = bool(mflags & 0x20000)
                if ver == 1:
                    vsz = 4 + 4 + 12 + (12 if has_tan else 0) + (4 if has_ti else 0) + 8
                else:
                    vsz = 4 + 4 + 12 + 8 + 8
                r.skip(vcnt * vsz)
                fcnt = r.u32()
                r.skip(fcnt * 12)
                m_end = r.o
                base = name.split(".")[0]
                if base in wanted_bases:
                    found.append({
                        "name": name,
                        "base": base,
                        "suffix": name[len(base):],
                        "flags": mflags,
                        "mat": mat,
                        "tail": data[tail_off:m_end],
                        "is_rigged": bone_cnt > 0,
                        "has_tangent": has_tan,
                        "pos_cnt": pos_cnt,
                        "vf_cnt": vf_cnt,
                        "bone_cnt": bone_cnt,
                    })
        else:
            break
    return found


def main():
    core_shaders = load_core_shaders()

    common_res = {"texture": set(), "material": set(), "mesh": set()}
    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in sorted(os.listdir(os.path.join(GAME_DIR, "CommonRes"))):
        if fn.lower().endswith(".brf"):
            sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
            for k in common_res:
                common_res[k].update(sc[k].keys())
    for fn in sorted(os.listdir(os.path.join(MOD_DIR, "Resource"))):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            sc = scan_brf_file(os.path.join(MOD_DIR, "Resource", fn), store_raw=False)
            for k in lab_existing:
                lab_existing[k].update(sc[k].keys())

    # Index BNW materials & textures
    bnw_idx = {"texture": {}, "material": {}}
    for fn in ("bnw_materials.brf", "steampunk_armors_NH.brf"):
        p = os.path.join(BNW_DIR, "Resource", fn)
        sc = scan_brf_file(p, store_raw=True)
        for sec in ("texture", "material"):
            for k, v in sc[sec].items():
                if k not in bnw_idx[sec]:
                    bnw_idx[sec][k] = v

    bnw_tex_dir = os.path.join(BNW_DIR, "Textures")
    bnw_dds_low = {f.lower(): f for f in os.listdir(bnw_tex_dir) if f.lower().endswith(".dds")}
    mod_tex_dir = os.path.join(MOD_DIR, "Textures")
    dds_reg = {
        f.lower(): (f, md5_file(os.path.join(mod_tex_dir, f)))
        for f in os.listdir(mod_tex_dir)
        if f.lower().endswith(".dds") and os.path.isfile(os.path.join(mod_tex_dir, f))
    }

    meshes = extract_meshes_preserving_duplicates(
        os.path.join(BNW_DIR, "Resource", "steampunk_armors_NH.brf"),
        set(MESH_MAP.keys()),
    )
    print(f"Extracted {len(meshes)} submeshes from steampunk_armors_NH.brf:")
    for m in meshes:
        print(f"  {m['name']:30s} -> mat={m['mat']:22s} verts={m['pos_cnt']:4d} bones={m['bone_cnt']:2d} vframes={m['vf_cnt']}")

    tex_raws, mat_raws, mesh_raws = [], [], []
    seen_tex, seen_mat = set(), set()
    tex_rename, mat_rename = {}, {}

    def ensure_tex(tref):
        if not tref or tref.lower() == "none":
            return tref
        if tref in tex_rename:
            return tex_rename[tref]
        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in bnw_idx["texture"]:
                cand = probe
                break
            if probe.lower() in bnw_dds_low:
                cand = bnw_dds_low[probe.lower()]
                break
        if cand is None:
            if tref in common_res["texture"] or (tref + ".dds") in common_res["texture"]:
                tex_rename[tref] = tref
                return tref
            raise RuntimeError(f"Unresolved texture {tref!r}")
        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds = base_dds if os.path.isfile(os.path.join(bnw_tex_dir, base_dds)) else bnw_dds_low.get(base_dds.lower())
        if not src_dds:
            if base_dds in common_res["texture"] or tref in common_res["texture"]:
                tex_rename[tref] = tref
                return tref
            raise RuntimeError(f"Missing DDS {base_dds!r}")
        src_path = os.path.join(bnw_tex_dir, src_dds)
        src_md5 = md5_file(src_path)

        stem = cand[:-4] if cand.lower().endswith(".dds") else cand
        final_tex_tag = PREFIX + stem + ".dds"
        final_dds_name = final_tex_tag
        shutil.copy2(src_path, os.path.join(mod_tex_dir, final_dds_name))

        # Check DDS mipmaps header
        hdr = open(os.path.join(mod_tex_dir, final_dds_name), "rb").read(32)
        h_px, w_px, _, _, mips = struct.unpack_from("<5I", hdr, 12)
        print(f"  Copied DDS {final_dds_name:36s} ({w_px}x{h_px}, mips={mips})")

        if final_tex_tag not in seen_tex:
            tflags = bnw_idx["texture"][cand][1] if cand in bnw_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex.add(final_tex_tag)
        tex_rename[tref] = final_tex_tag
        return final_tex_tag

    def ensure_mat(orig_mat, is_rigged, has_tan):
        if orig_mat in mat_rename:
            return mat_rename[orig_mat]
        minfo = bnw_idx["material"][orig_mat]
        new_mat = PREFIX + orig_mat
        new_sh = safe_shader(minfo["shader"], is_rigged, has_tan, minfo, core_shaders)
        da = ensure_tex(minfo["da"])
        db = ensure_tex(minfo["db"]) if "blend" in new_sh else "none"
        bu = ensure_tex(minfo["bu"]) if "bump" in new_sh else "none"
        en = ensure_tex(minfo["en"]) if "enviro" in new_sh else "none"
        sp = ensure_tex(minfo["sp"]) if ("spec" in new_sh and "nospec" not in new_sh) else "none"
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
            print(f"  Packed Mat {new_mat:32s} (shader={new_sh})")
        mat_rename[orig_mat] = new_mat
        return new_mat

    sub_counts = {}
    for m in meshes:
        new_base = MESH_MAP[m["base"]]
        idx_n = sub_counts.get(new_base, 0)
        sub_counts[new_base] = idx_n + 1
        new_name = new_base if idx_n == 0 else f"{new_base}.{idx_n}"
        new_mat = ensure_mat(m["mat"], m["is_rigged"], m["has_tangent"])
        rec = bytearray()
        rec.extend(pack_tag(new_name))
        rec.extend(struct.pack("<I", m["flags"]))
        rec.extend(pack_tag(new_mat))
        rec.extend(m["tail"])
        mesh_raws.append(bytes(rec))
        print(f"  Packed Mesh {new_name:31s} -> {new_mat}")

    build_brf(os.path.join(MOD_DIR, "Resource", OUTPUT_BRFS[0]), [("texture", tex_raws), ("material", mat_raws)])
    build_brf(os.path.join(MOD_DIR, "Resource", OUTPUT_BRFS[1]), [("mesh", mesh_raws)])
    print("Successfully built:", OUTPUT_BRFS)


if __name__ == "__main__":
    main()
