from pathlib import Path
#!/usr/bin/env python3
"""
Surgical ACW 3-port asset extractor & packer for SnS_remake:
  - Extracts ONLY textures, materials, meshes (including multi-meshes), and collision bodies
    needed by ACW scenes scn_town_11_center, scn_town_35_center, scn_town_22_center + outer_terrain_beach_3,
    skipping anything already provided by CommonRes or existing SnS_remake Resource BRFs.
  - Rewrites unsafe/skinned shaders (skeleton_shader, agent_shader, *_skin_*, tangent-less bump_static)
    to Linux OpenGL Warband-safe static shaders.
  - Writes clean Resource/acw_ports_mat.brf and Resource/acw_ports_geo.brf.
  - Copies matching .dds files into Textures/ with exact case matching BRF texture entries.
  - Outputs missing scene_props metadata (and non-colliding spr_acw_* aliases) as JSON.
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
ACW_DIR = os.path.join(GAME_DIR, "Modules", "The American Civil War Mod Revived")

TARGET_SCENES = (
    "scn_town_11_center.sco",
    "scn_town_35_center.sco",
    "scn_town_22_center.sco",
)
EXTRA_MESHES = ("outer_terrain_beach_3",)
OUTPUT_BRFS = ("acw_ports_mat.brf", "acw_ports_geo.brf")


def pack_tag(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def parse_scene_props_txt(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    props = {}
    i = 2
    while i < len(lines):
        s = lines[i].strip()
        i += 1
        if not s.startswith("spr_"):
            continue
        toks = s.split()
        name = toks[0]
        flags = int(toks[1])
        mesh = toks[3]
        body = toks[4]
        ntrig = int(toks[5]) if len(toks) > 5 else 0
        trigs = []
        while len(trigs) < ntrig and i < len(lines):
            t = lines[i].strip()
            i += 1
            if t:
                trigs.append(t)
        props[name] = {
            "flags": flags,
            "mesh": mesh,
            "body": body,
            "trigs": trigs,
        }
    return props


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


def ordered_acw_brfs():
    ini_path = os.path.join(ACW_DIR, "module.ini")
    res_dir = os.path.join(ACW_DIR, "Resource")
    disk = {fn.lower(): os.path.join(res_dir, fn) for fn in sorted(os.listdir(res_dir)) if fn.lower().endswith(".brf")}
    ordered = []
    seen = set()
    with open(ini_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("load_mod_resource"):
                name = s.split("=", 1)[1].strip()
                key = (name + ".brf").lower()
                if key in disk and disk[key] not in seen:
                    seen.add(disk[key])
                    ordered.append(disk[key])
    for k in sorted(disk):
        if disk[k] not in seen:
            ordered.append(disk[k])
    return ordered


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
    # raw starts with name tag, flags, shader_name tag... easier to rebuild all fields cleanly
    # Actually we captured every field explicitly!
    # Wait: retrieve exact material name by unpacking first tag from raw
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
    # Self-verify using blender_warband_sco
    bws.parse_brf(path, wanted=set())


def main():
    # 1. Existing resources in CommonRes + Lab Resource (excluding our own outputs)
    existing = {"texture": set(), "material": set(), "mesh": set(), "body": set()}
    for d in (os.path.join(GAME_DIR, "CommonRes"), os.path.join(LAB_DIR, "Resource")):
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".brf") or fn in OUTPUT_BRFS:
                continue
            parsed = scan_brf_file(os.path.join(d, fn), store_raw=False)
            for k in existing:
                existing[k].update(parsed[k].keys())

    # 2. Scan ACW scene_props & 3 target scenes
    acw_sp = parse_scene_props_txt(os.path.join(ACW_DIR, "scene_props.txt"))
    lab_sp = parse_scene_props_txt(os.path.join(LAB_DIR, "scene_props.txt"))

    used_props = set()
    for sname in TARGET_SCENES:
        with open(os.path.join(ACW_DIR, "SceneObj", sname), "rb") as f:
            data = f.read()
        _, _, count = struct.unpack("<iii", data[:12])
        pos = 12
        for _ in range(count):
            ot, _, _ = struct.unpack("<iii", data[pos:pos + 12])
            pos += 60
            sl = struct.unpack("<i", data[pos:pos + 4])[0]
            pos += 4
            nm = data[pos:pos + sl].decode("latin1")
            pos += sl + 20
            if ot == 0:
                used_props.add(nm)

    need_meshes = set(EXTRA_MESHES)
    need_bodies = set()
    missing_props = []
    alias_props = {}  # old spr -> new spr_acw_* when differing from Lab Native prop

    for p in sorted(used_props):
        info = acw_sp[p]
        if p not in lab_sp:
            missing_props.append((p, info))
            if info["mesh"] != "0":
                need_meshes.add(info["mesh"])
            if info["body"] != "0":
                need_bodies.add(info["body"])
        else:
            li = lab_sp[p]
            if info["mesh"] != li["mesh"] or info["body"] != li["body"]:
                # e.g. fake_house_* -> *_new, town_house_s -> *_new, awning_d, straw_a..c
                # If ACW uses *_new mesh (not in existing) or different collision, alias as spr_acw_* so Native scenes stay safe
                if info["mesh"] != li["mesh"]:
                    alias_name = "spr_acw_" + p[len("spr_"):]
                    alias_props[p] = (alias_name, info)
                    if info["mesh"] != "0":
                        need_meshes.add(info["mesh"])
                    if info["body"] != "0":
                        need_bodies.add(info["body"])

    # 3. Index ACW BRFs in load order
    acw_tex, acw_mat, acw_mesh, acw_body = {}, {}, {}, {}
    mesh_by_base = {}
    for brf_path in ordered_acw_brfs():
        parsed = scan_brf_file(brf_path, store_raw=True)
        for k, v in parsed["texture"].items():
            acw_tex.setdefault(k, v)
        for k, v in parsed["material"].items():
            acw_mat.setdefault(k, v)
        for k, v in parsed["mesh"].items():
            acw_mesh.setdefault(k, v)
            mesh_by_base.setdefault(k.split(".")[0], set()).add(k)
        for k, v in parsed["body"].items():
            acw_body.setdefault(k, v)

    # 4. Collect needed meshes (with multi-mesh suffixes) and bodies
    extract_mesh_names = set()
    for base in need_meshes:
        if base in acw_mesh:
            extract_mesh_names.add(base)
        for sub in mesh_by_base.get(base, ()):
            extract_mesh_names.add(sub)
    extract_mesh_names = sorted(m for m in extract_mesh_names if m not in existing["mesh"])
    extract_body_names = sorted(b for b in need_bodies if b not in existing["body"])

    # Determine materials & tangent usage
    mat_tangent = {}
    extract_mat_names = set()
    for m in extract_mesh_names:
        info = acw_mesh[m]
        mt = info["mat"]
        if mt not in existing["material"]:
            extract_mat_names.add(mt)
            mat_tangent[mt] = mat_tangent.get(mt, True) and info["has_tangent"]
    extract_mat_names = sorted(extract_mat_names)

    # 5. Collect needed textures & resolve exact DDS files
    need_tex_refs = set()
    shader_changes = {}
    mat_raws = []
    for mt in extract_mat_names:
        minfo = acw_mat[mt]
        raw_mat, change = rewrite_material_record(minfo, mat_tangent.get(mt, False))
        mat_raws.append(raw_mat)
        if change:
            shader_changes[change] = shader_changes.get(change, 0) + 1
        for tf in (minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"]):
            if tf and tf.lower() != "none":
                need_tex_refs.add(tf)

    acw_tex_low = {k.lower(): k for k in acw_tex}
    extract_tex_keys = []
    unresolved_tex = []
    for tref in sorted(need_tex_refs):
        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in acw_tex:
                cand = probe
                break
            if probe.lower() in acw_tex_low:
                cand = acw_tex_low[probe.lower()]
                break
        if cand is None:
            if tref not in existing["texture"] and (tref + ".dds") not in existing["texture"]:
                unresolved_tex.append(tref)
        elif cand not in existing["texture"]:
            extract_tex_keys.append(cand)

    extract_tex_keys = sorted(set(extract_tex_keys))
    if unresolved_tex:
        raise RuntimeError(f"Unresolved texture definitions: {unresolved_tex}")

    tex_raws = [acw_tex[k][2] for k in extract_tex_keys]
    mesh_raws = [acw_mesh[m]["raw"] for m in extract_mesh_names]
    body_raws = [acw_body[b]["raw"] for b in extract_body_names]

    # 6. Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", "acw_ports_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", "acw_ports_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws), ("body", body_raws)])

    # 7. Copy exact DDS files into Lab Textures/
    acw_tex_dir = os.path.join(ACW_DIR, "Textures")
    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    acw_disk_low = {f.lower(): f for f in os.listdir(acw_tex_dir)}
    copied_dds = 0
    missing_dds = []
    for tk in extract_tex_keys:
        target_name = tk if tk.lower().endswith(".dds") else tk + ".dds"
        src_disk = target_name if os.path.isfile(os.path.join(acw_tex_dir, target_name)) else acw_disk_low.get(target_name.lower())
        if not src_disk:
            missing_dds.append(target_name)
            continue
        dst_path = os.path.join(lab_tex_dir, target_name)
        shutil.copy2(os.path.join(acw_tex_dir, src_disk), dst_path)
        copied_dds += 1

    if missing_dds:
        raise RuntimeError(f"Missing DDS files on disk: {missing_dds}")

    # 8. Write manifest for Step 2 (module_scene_props + .sco remapping)
    manifest = {
        "missing_props": [{"name": p, **info} for p, info in missing_props],
        "alias_props": {k: {"alias": v[0], **v[1]} for k, v in alias_props.items()},
        "counts": {
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
            "bodies": len(body_raws),
            "copied_dds": copied_dds,
        },
        "shader_changes": {f"{k[0]} -> {k[1]}": v for k, v in sorted(shader_changes.items())},
    }
    manifest_path = os.path.join(LAB_DIR, "tools", "acw_ports_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("Packed BRFs successfully:")
    print(f"  {mat_brf}: textures={len(tex_raws)}, materials={len(mat_raws)}, size={os.path.getsize(mat_brf)}")
    print(f"  {geo_brf}: meshes={len(mesh_raws)}, bodies={len(body_raws)}, size={os.path.getsize(geo_brf)}")
    print(f"  copied DDS to Textures/: {copied_dds}")
    print(f"  shader rewrites: {shader_changes}")
    print(f"  missing_props={len(missing_props)}, alias_props={len(alias_props)}")
    print(f"  manifest={manifest_path}")


if __name__ == "__main__":
    main()
