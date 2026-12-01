from pathlib import Path
#!/usr/bin/env python3
"""
Surgical kangxi_v0.35 Gothic Cathedral asset extractor & packer for SnS_remake:
  - Extracts ONLY textures, materials, meshes (including multi-meshes), and collision bodies
    needed by town_50 scenes (Gothic Cathedral), skipping anything already provided by CommonRes
    or existing SnS_remake Resource BRFs.
  - Rewrites unsafe/skinned shaders to Linux OpenGL Warband-safe static shaders.
  - Writes clean Resource/kangxi_cathedral_mat.brf and Resource/kangxi_cathedral_geo.brf.
  - Copies matching .dds files into Textures/ with exact case matching BRF texture entries.
"""
import json
import os
import shutil
import struct
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
KANGXI_DIR = os.path.join(GAME_DIR, "Modules", "kangxi_v0.35")

OUTPUT_BRFS = ("kangxi_cathedral_mat.brf", "kangxi_cathedral_geo.brf")

# Meshes directly required by town_50 missing props and interior scenes
NEEDED_MESHES = [
    "rus_ratusha_b", "ewropa_gothic_cathedral",
    "euro_fort_wall", "euro_fort_wall_half", "euro_fort_wall_out",
    "euro_fort_wall_in", "euro_fort_stairs", "euro_fort_wall_corner",
    "euro_fort_gate_house", "euro_fort_tower_ugol",
    "tzar_palata_krasniy_ugol", "bench_rus", "bench_rus_ugol_b",
    "big_table", "candlestick_gold", "rus_throne", "lustra_big",
    "ukr_krasniy_ugol", "rus_tavern_krasniy_ugol", "weapons_a",
    "book_a", "candlestick_med", "inkpot_big",
    "rus_izba_b", "rus_izba_c", "rus_izba_e", "ewro_maniken",
    "rus_tzar_palaty", "oim_interier_ukr_taverna", "interior_prison_f",
    # Scene items
    "blackhat2", "cheapsword2", "goodrapier1", "goodrapier2", "goodrapier3",
    "goodsword2", "evr_musket_udarniy_a_melee", "evr_musket_udarniy_b_melee",
    "pistol_pure_c", "pistol_2stwol",
]

NEEDED_BODIES = [
    "bo_rus_ratusha_b", "bo_ewropa_gothic_cathedral",
    "bo_euro_fort_wall", "bo_euro_fort_wall_half", "bo_euro_fort_wall_out",
    "bo_euro_fort_wall_in", "bo_euro_fort_stairs", "bo_euro_fort_wall_corner",
    "bo_euro_fort_gate_house", "bo_euro_fort_tower_ugol",
    "bo_tzar_palata_krasniy_ugol", "bo_bench_rus", "bo_bench_rus_ugol_b",
    "bo_big_table", "bo_rus_throne", "bo_lustra",
    "bo_ukr_krasniy_ugol", "bo_rus_tavern_krasniy_ugol", "bo_weapons_a",
    "bo_rus_izba_b", "bo_rus_izba_c", "bo_rus_izba_e", "bo_ewro_maniken",
    "bo_rus_tzar_palaty", "bo_oim_interier_ukr_taverna", "bo_interior_prison_f",
]


def pack_tag(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def scan_brf_file(path, store_raw=False):
    with open(path, "rb") as f:
        data = f.read()
    r = bws._R(data)
    size = len(data)
    fn = os.path.basename(path)
    out = {"texture": {}, "material": {}, "mesh": {}, "body": {}}
    while r.o < size:
        tag = r.tag().strip().lower()
        if tag == "":
            break
        if tag == "rfver":
            r.skip(4)
        elif tag == "texture":
            for _ in range(r.u32()):
                s = r.o
                tn = r.tag()
                flags = r.u32()
                out["texture"][tn] = (fn, flags, data[s:r.o] if store_raw else None)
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
                s = r.o
                mn = r.tag()
                flags = r.u32()
                sh = r.tag()
                da = r.tag()
                db = r.tag()
                bu = r.tag()
                en = r.tag()
                sp = r.tag()
                tail16 = data[r.o:r.o + 16]
                r.skip(16)
                out["material"][mn] = {
                    "fn": fn,
                    "flags": flags,
                    "shader": sh,
                    "da": da,
                    "db": db,
                    "bu": bu,
                    "en": en,
                    "sp": sp,
                    "tail16": tail16 if store_raw else None,
                    "raw": data[s:r.o] if store_raw else None,
                }
        elif tag == "mesh":
            for _ in range(r.u32()):
                s = r.o
                mn = r.tag()
                mflags = r.u32()
                mat = r.tag()
                bws._parse_mesh_body(r, mflags, False)
                out["mesh"][mn] = {
                    "fn": fn,
                    "flags": mflags,
                    "mat": mat,
                    "has_tangent": bool(mflags & bws.BRF_WB_TANGENT_SPACE),
                    "raw": data[s:r.o] if store_raw else None,
                }
        elif tag == "body":
            for _ in range(r.u32()):
                s = r.o
                bn = r.tag()
                bws._skip_body_type(r)
                out["body"][bn] = {
                    "fn": fn,
                    "raw": data[s:r.o] if store_raw else None,
                }
        elif tag == "skeleton":
            for _ in range(r.u32()):
                r.tag()
                for _ in range(r.u32()):
                    r.skip(4)
                    r.tag()
                    r.skip(52)
        elif tag == "skeleton_anim":
            for _ in range(r.u32()):
                r.tag()
                for _ in range(r.u32()):
                    r.skip(r.u32() * 20)
                r.skip(r.u32() * 16)
        elif tag == "physics_material":
            for _ in range(r.u32()):
                r.tag()
                r.skip(8)
        elif tag == "end":
            pass
        else:
            raise bws.BRFError(f"Unknown tag {tag!r} in {path}")
    return out


def rewrite_material_record(mat_info, has_tangent):
    sh = mat_info["shader"]
    sp = mat_info["sp"]
    has_spec = bool(sp and sp.lower() != "none")
    new_sh = sh

    if sh in ("skeleton_shader", "specular_shader_skin_bump_high"):
        if has_tangent and mat_info["bu"] and mat_info["bu"].lower() != "none":
            new_sh = "specular_shader_noskin_bump_high" if has_spec else "standart_shader_bump_nospec"
        else:
            new_sh = "specular_shader" if has_spec else "standart_shader_nobump_nospec"
    elif sh == "standart_shader_skin_bump_nospec_high":
        new_sh = "standart_shader_bump_nospec" if has_tangent else "standart_shader_nobump_nospec"
    elif sh == "agent_shader":
        new_sh = "specular_shader" if has_spec else "standart_shader_nobump_nospec"
    elif sh == "bump_static" and not has_tangent:
        new_sh = "specular_shader" if has_spec else "standart_shader_nobump_nospec"

    if new_sh == sh:
        return mat_info["raw"], None

    rebuilt = bytearray()
    r = bws._R(mat_info["raw"])
    mname = r.tag()
    rebuilt.extend(pack_tag(mname))
    rebuilt.extend(struct.pack("<I", mat_info["flags"]))
    rebuilt.extend(pack_tag(new_sh))
    rebuilt.extend(pack_tag(mat_info["da"]))
    rebuilt.extend(pack_tag(mat_info["db"]))
    rebuilt.extend(pack_tag(mat_info["bu"]))
    rebuilt.extend(pack_tag(mat_info["en"]))
    rebuilt.extend(pack_tag(mat_info["sp"]))
    rebuilt.extend(mat_info["tail16"])
    return bytes(rebuilt), (sh, new_sh)


def build_brf(path, sections):
    buf = bytearray()
    buf.extend(pack_tag("rfver "))
    buf.extend(struct.pack("<I", 1))
    for sec_name, raw_records in sections:
        if not raw_records:
            continue
        buf.extend(pack_tag(sec_name))
        buf.extend(struct.pack("<I", len(raw_records)))
        for rec in raw_records:
            buf.extend(rec)
    buf.extend(pack_tag("end"))
    with open(path, "wb") as f:
        f.write(buf)
    bws.parse_brf(path, wanted=set())


def main():
    # 1. Existing resources in CommonRes + Lab Resource
    existing = {"texture": set(), "material": set(), "mesh": set(), "body": set()}
    for d in (os.path.join(GAME_DIR, "CommonRes"), os.path.join(LAB_DIR, "Resource")):
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".brf") or fn in OUTPUT_BRFS:
                continue
            parsed = scan_brf_file(os.path.join(d, fn), store_raw=False)
            for k in existing:
                existing[k].update(parsed[k].keys())

    # 2. Index kangxi BRFs
    kx_tex, kx_mat, kx_mesh, kx_body = {}, {}, {}, {}
    mesh_by_base = {}
    for brf_path in bws._iter_brf_files(KANGXI_DIR):
        parsed = scan_brf_file(brf_path, store_raw=True)
        for k, v in parsed["texture"].items():
            kx_tex.setdefault(k, v)
        for k, v in parsed["material"].items():
            kx_mat.setdefault(k, v)
        for k, v in parsed["mesh"].items():
            kx_mesh.setdefault(k, v)
            mesh_by_base.setdefault(k.split(".")[0], set()).add(k)
        for k, v in parsed["body"].items():
            kx_body.setdefault(k, v)

    # 3. Collect needed meshes (with multi-mesh suffixes) and bodies
    extract_mesh_names = set()
    for base in NEEDED_MESHES:
        if base in kx_mesh:
            extract_mesh_names.add(base)
        for sub in mesh_by_base.get(base, ()):
            extract_mesh_names.add(sub)
    extract_mesh_names = sorted(m for m in extract_mesh_names if m not in existing["mesh"])
    extract_body_names = sorted(b for b in NEEDED_BODIES if b in kx_body and b not in existing["body"])

    # Determine materials & tangent usage
    mat_tangent = {}
    extract_mat_names = set()
    for m in extract_mesh_names:
        info = kx_mesh[m]
        mt = info["mat"]
        if mt not in existing["material"]:
            extract_mat_names.add(mt)
            mat_tangent[mt] = mat_tangent.get(mt, True) and info["has_tangent"]
    extract_mat_names = sorted(extract_mat_names)

    # 4. Collect needed textures
    need_tex_refs = set()
    shader_changes = {}
    mat_raws = []
    for mt in extract_mat_names:
        minfo = kx_mat[mt]
        raw_mat, change = rewrite_material_record(minfo, mat_tangent.get(mt, False))
        mat_raws.append(raw_mat)
        if change:
            shader_changes[change] = shader_changes.get(change, 0) + 1
        for tf in (minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"]):
            if tf and tf.lower() != "none":
                need_tex_refs.add(tf)

    kx_tex_low = {k.lower(): k for k in kx_tex}
    extract_tex_keys = []
    unresolved_tex = []
    for tref in sorted(need_tex_refs):
        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in kx_tex:
                cand = probe
                break
            if probe.lower() in kx_tex_low:
                cand = kx_tex_low[probe.lower()]
                break
        if cand is None:
            if tref not in existing["texture"] and (tref + ".dds") not in existing["texture"]:
                unresolved_tex.append(tref)
        elif cand not in existing["texture"]:
            extract_tex_keys.append(cand)

    extract_tex_keys = sorted(set(extract_tex_keys))
    if unresolved_tex:
        print(f"Warning: Unresolved texture definitions: {unresolved_tex}")

    tex_raws = [kx_tex[k][2] for k in extract_tex_keys if k in kx_tex]
    mesh_raws = [kx_mesh[m]["raw"] for m in extract_mesh_names if m in kx_mesh]
    body_raws = [kx_body[b]["raw"] for b in extract_body_names if b in kx_body]

    # 5. Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", "kangxi_cathedral_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", "kangxi_cathedral_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws), ("body", body_raws)])

    # 6. Copy exact DDS files into Lab Textures/
    kx_tex_dir = os.path.join(KANGXI_DIR, "Textures")
    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    kx_disk_low = {f.lower(): f for f in os.listdir(kx_tex_dir)} if os.path.isdir(kx_tex_dir) else {}
    copied_dds = 0
    missing_dds = []
    for tk in extract_tex_keys:
        target_name = tk if tk.lower().endswith(".dds") else tk + ".dds"
        src_disk = target_name if os.path.isfile(os.path.join(kx_tex_dir, target_name)) else kx_disk_low.get(target_name.lower())
        if not src_disk:
            missing_dds.append(target_name)
            continue
        dst_path = os.path.join(lab_tex_dir, target_name)
        shutil.copy2(os.path.join(kx_tex_dir, src_disk), dst_path)
        copied_dds += 1

    print("Packed kangxi cathedral BRFs successfully:")
    print(f"  {mat_brf}: textures={len(tex_raws)}, materials={len(mat_raws)}, size={os.path.getsize(mat_brf)}")
    print(f"  {geo_brf}: meshes={len(mesh_raws)}, bodies={len(body_raws)}, size={os.path.getsize(geo_brf)}")
    print(f"  copied DDS to Textures/: {copied_dds}")
    if missing_dds:
        print(f"  missing DDS files on disk ({len(missing_dds)}): {missing_dds[:10]}")


if __name__ == "__main__":
    main()
