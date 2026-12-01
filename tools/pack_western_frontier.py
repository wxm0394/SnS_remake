from pathlib import Path
#!/usr/bin/env python3
"""
Western Frontier Gear Extractor for SnS_remake.

Curates thematic equipment from:
  - 1866_for_Warband-master  (tag: [WF], prefix: wf_)

The curated item list lives in tools/western_frontier_manifest.json
(itm / disp / iflags / itype / meshes); exact stats (weight, armor,
damage, price, imods, ...) are parsed from the source module's
item_kinds1.txt at pack time.

Outputs:
  - Resource/wf_mat.brf (textures + Linux OpenGL-safe materials)
  - Resource/wf_geo.brf (prefixed meshes + LOD/L-R siblings)
  - Textures/<matched>.dds
  - module_system/western_frontier_items.py (exact stats preserved from item_kinds1.txt)
  - tools/western_frontier_manifest.json (regenerated with real counts)
"""
import hashlib
import json
import os
import re
import shutil
import struct
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file

SOURCES = {
    "frontier": {
        "dir": os.path.join(GAME_DIR, "Modules", "1866_for_Warband-master"),
        "tag": "[WF]",
        "prefix": "wf_",
    },
}

# Mesh name overrides for items with broken references in source item_kinds1.txt
# Maps broken mesh names to valid BRF mesh names
MESH_OVERRIDES = {
    "warhorse_black": "ridinghorse_black",
    "warhorse_lightgrey": "warhorse_grulla",
    "warhorse_palomino": "warhorse_russet",
}

# Curated item list (from tools/western_frontier_manifest.json "items")
MANIFEST_IN = os.path.join(LAB_DIR, "tools", "western_frontier_manifest.json")

OUTPUT_BRFS = ("wf_mat.brf", "wf_geo.brf")


def load_core_shaders():
    path = os.path.join(GAME_DIR, "CommonRes", "core_shaders.brf")
    with open(path, "rb") as f:
        data = f.read()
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


def parse_item_kinds(path):
    lines = open(path, "r", encoding="utf-8", errors="replace").read().splitlines()
    out = {}
    for line in lines[2:]:
        s = line.strip()
        if not s.startswith("itm_"):
            continue
        p = s.split()
        iid = p[0]
        disp = p[1].replace("_", " ")
        nm = int(p[3])
        meshes = [(p[4 + 2 * k], int(p[4 + 2 * k + 1])) for k in range(nm)]
        pos = 4 + 2 * nm
        iflags = int(p[pos])
        cap = int(p[pos + 1])
        price = int(p[pos + 2])
        imods = int(p[pos + 3])
        w = float(p[pos + 4])
        abnd = int(p[pos + 5])
        ha = int(p[pos + 6])
        ba = int(p[pos + 7])
        la = int(p[pos + 8])
        diff = int(p[pos + 9])
        hp = int(p[pos + 10])
        spd = int(p[pos + 11])
        ms = int(p[pos + 12])
        wl = int(p[pos + 13])
        ma = int(p[pos + 14])
        td = int(p[pos + 15])
        sd = int(p[pos + 16])
        out[iid] = {
            "disp": disp,
            "meshes": meshes,
            "iflags": iflags,
            "cap": cap,
            "price": price,
            "imods": imods,
            "stats": {
                "weight": w,
                "abundance": abnd,
                "head_armor": ha,
                "body_armor": ba,
                "leg_armor": la,
                "difficulty": diff,
                "hit_points": hp,
                "spd_rtng": spd,
                "shoot_speed": ms,
                "weapon_length": wl,
                "max_ammo": ma,
                "thrust_raw": td,
                "swing_raw": sd,
            },
        }
    return out


def parse_manifest(path):
    """Load the curated item list from the manifest JSON.

    Returns a list of original itm_ ids in curated order.
    """
    with open(path, "r", encoding="utf-8") as f:
        man = json.load(f)
    items = man.get("items", [])
    out = []
    for ent in items:
        iid = ent["itm"]
        if not iid.startswith("itm_"):
            raise RuntimeError(f"Manifest entry {iid!r} does not start with itm_")
        out.append(iid)
    if not out:
        raise RuntimeError(f"Manifest {path!r} contains no items")
    return out


def index_mod_brfs(mod_dir):
    ini_path = os.path.join(mod_dir, "module.ini")
    res_dir = os.path.join(mod_dir, "Resource")
    disk = {
        fn.lower(): os.path.join(res_dir, fn)
        for fn in sorted(os.listdir(res_dir))
        if fn.lower().endswith(".brf")
    }
    ordered = []
    seen = set()
    if os.path.isfile(ini_path):
        with open(ini_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if s.startswith("load_mod_resource"):
                    key = (s.split("=", 1)[1].strip() + ".brf").lower()
                    if key in disk and disk[key] not in seen:
                        seen.add(disk[key])
                        ordered.append(disk[key])
    for k in sorted(disk):
        if disk[k] not in seen:
            ordered.append(disk[k])

    idx = {"texture": {}, "material": {}, "mesh": {}}
    mesh_by_base = {}
    for bp in ordered:
        try:
            sc = scan_brf_file(bp, store_raw=True)
        except Exception:
            continue
        for sec in idx:
            for k, v in sc[sec].items():
                if k not in idx[sec]:
                    idx[sec][k] = v
                    if sec == "mesh":
                        mesh_by_base.setdefault(k.split(".")[0], set()).add(k)
    return idx, mesh_by_base


def get_mesh_rig_and_tail(raw):
    r = bws._R(raw)
    name = r.tag()
    mflags = r.u32()
    mat = r.tag()
    tail_off = r.o
    pos_cnt = r.u32()
    r.skip(12 * pos_cnt)
    bone_count = r.u32()
    return name, mflags, mat, raw[tail_off:], bone_count > 0


def sibling_bases(base):
    out = [base]
    if base.endswith("_L"):
        stem = base[:-2]
        out.extend([stem + "_R", stem + "_Lx", stem + "_Rx"])
    elif base.endswith("_R"):
        stem = base[:-2]
        out.extend([stem + "_L", stem + "_Rx", stem + "_Lx"])
    elif base.endswith("L") and any(k in base.lower() for k in ("hand", "gauntlet", "glove")):
        stem = base[:-1]
        out.extend([stem + "R", stem + "Lx", stem + "Rx"])
    elif base.endswith("R") and any(k in base.lower() for k in ("hand", "gauntlet", "glove")):
        stem = base[:-1]
        out.extend([stem + "L", stem + "Rx", stem + "Lx"])
    return out


def safe_shader(orig_sh, is_rigged, has_tangent, mat_info, core_shaders):
    has_bu = bool(mat_info["bu"] and mat_info["bu"].lower() != "none")
    has_sp = bool(mat_info["sp"] and mat_info["sp"].lower() != "none")
    orig_is_skin = ("_skin" in orig_sh or orig_sh.startswith("skin_")) and ("noskin" not in orig_sh)

    if orig_sh in core_shaders:
        # Guard against tangentless bump shaders on Linux OpenGL
        if "bump" in orig_sh and not has_tangent and "nobump" not in orig_sh:
            if is_rigged or orig_is_skin:
                return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
            return "specular_shader" if has_sp else "standart_shader_nobump_nospec"
        # Ensure rigged armors never stay on noskin/agent_shader if mismatched
        if is_rigged and (orig_sh in ("agent_shader", "skeleton_shader") or "noskin" in orig_sh):
            if has_bu and has_tangent:
                return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
            return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
        return orig_sh

    # Map custom shaders onto Native core_shaders.brf
    if is_rigged or orig_is_skin:
        if has_bu and has_tangent:
            return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
        return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
    if has_bu and has_tangent:
        return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
    return "specular_shader" if has_sp else "standart_shader_nobump_nospec"


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def encode_stats_expr(st):
    td = st["thrust_raw"]
    sd = st["swing_raw"]
    td_dmg = td & 0xFF
    td_type = (td >> 8) & 0x3
    sd_dmg = sd & 0xFF
    sd_type = (sd >> 8) & 0x3
    parts = [
        f"weight({st['weight']:.2f})",
        f"abundance({st['abundance']})",
        f"head_armor({st['head_armor']})",
        f"body_armor({st['body_armor']})",
        f"leg_armor({st['leg_armor']})",
        f"difficulty({st['difficulty']})",
        f"hit_points({st['hit_points']})",
        f"spd_rtng({st['spd_rtng']})",
        f"shoot_speed({st['shoot_speed']})",
        f"weapon_length({st['weapon_length']})",
        f"max_ammo({st['max_ammo']})",
        f"thrust_damage({td_dmg}, {td_type})",
        f"swing_damage({sd_dmg}, {sd_type})",
    ]
    return " | ".join(parts)


def main():
    core_shaders = load_core_shaders()

    # Curated item list from the manifest (stats come from item_kinds1.txt)
    curated_items = parse_manifest(MANIFEST_IN)

    # Existing resources in CommonRes + Lab Resource (excluding our own outputs)
    common_res = {"texture": set(), "material": set(), "mesh": set()}
    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in sorted(os.listdir(os.path.join(GAME_DIR, "CommonRes"))):
        if fn.lower().endswith(".brf"):
            sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
            for k in common_res:
                common_res[k].update(sc[k].keys())
    for fn in sorted(os.listdir(os.path.join(LAB_DIR, "Resource"))):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            sc = scan_brf_file(os.path.join(LAB_DIR, "Resource", fn), store_raw=False)
            for k in lab_existing:
                lab_existing[k].update(sc[k].keys())

    # Include Lab Textures in DDS hash table to prevent clobbering
    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    os.makedirs(lab_tex_dir, exist_ok=True)
    dds_registry = {}  # lower_name -> (exact_name, md5)
    for fn in sorted(os.listdir(lab_tex_dir)):
        if fn.lower().endswith(".dds"):
            dds_registry[fn.lower()] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))

    tex_raws = []
    seen_tex_names = set()
    mat_raws = []
    seen_mat_names = set()
    mesh_raws = []
    seen_mesh_names = set()
    shader_rewrites = {}

    generated_items = []
    manifest_entries = []

    for mod_key, cfg in SOURCES.items():
        mdir = cfg["dir"]
        prefix = cfg["prefix"]
        tag = cfg["tag"]
        itms = parse_item_kinds(os.path.join(mdir, "item_kinds1.txt"))
        brf_idx, mesh_by_base = index_mod_brfs(mdir)
        mod_tex_dir = os.path.join(mdir, "Textures")
        mod_dds_low = {f.lower(): f for f in os.listdir(mod_tex_dir) if f.lower().endswith(".dds")}

        # Map original mesh/material/texture name -> extracted name for this mod
        mesh_rename = {}
        mat_rename = {}
        tex_rename = {}

        def ensure_tex(tref):
            if not tref or tref.lower() == "none":
                return tref
            if tref in tex_rename:
                return tex_rename[tref]
            # Check if provided purely by CommonRes
            mod_tex_low = {k.lower(): k for k in brf_idx["texture"]}
            cand = None
            for probe in (tref, tref + ".dds"):
                if probe in brf_idx["texture"]:
                    cand = probe
                    break
                if probe.lower() in mod_tex_low:
                    cand = mod_tex_low[probe.lower()]
                    break
            if cand is None:
                if tref in common_res["texture"] or (tref + ".dds") in common_res["texture"]:
                    tex_rename[tref] = tref
                    return tref
                raise RuntimeError(f"[{mod_key}] Unresolved texture {tref!r}")

            base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
            src_dds_name = base_dds if os.path.isfile(os.path.join(mod_tex_dir, base_dds)) else mod_dds_low.get(base_dds.lower())
            if not src_dds_name:
                if base_dds in common_res["texture"] or tref in common_res["texture"]:
                    tex_rename[tref] = tref
                    return tref
                raise RuntimeError(f"[{mod_key}] Missing DDS {base_dds!r} in {mod_tex_dir}")

            src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
            src_md5 = md5_file(src_dds_path)

            # Check collision in dds_registry or common_res/lab_existing
            final_dds_name = base_dds
            final_tex_tag = cand
            need_copy = True

            reg = dds_registry.get(base_dds.lower())
            if reg is not None:
                existing_fn, existing_md5 = reg
                if existing_md5 == src_md5 and existing_fn == base_dds:
                    need_copy = False
                else:
                    # Rename cleanly to wf_<base>.dds to avoid overwriting or case mismatch!
                    stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                    final_tex_tag = prefix + stem + ".dds"
                    final_dds_name = final_tex_tag
            elif cand in common_res["texture"] or cand in lab_existing["texture"]:
                # Even if not in Lab/Textures, CommonRes already defines this texture name -> namespace if custom DDS!
                stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                final_tex_tag = prefix + stem + ".dds"
                final_dds_name = final_tex_tag

            if need_copy:
                dst_path = os.path.join(lab_tex_dir, final_dds_name)
                shutil.copy2(src_dds_path, dst_path)
                dds_registry[final_dds_name.lower()] = (final_dds_name, src_md5)

            if final_tex_tag not in seen_tex_names and final_tex_tag not in common_res["texture"] and final_tex_tag not in lab_existing["texture"]:
                _, tflags, _ = brf_idx["texture"][cand]
                tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
                seen_tex_names.add(final_tex_tag)

            # In materials, refs usually omit .dds OR include it; using exact final_tex_tag works in Warband!
            if final_tex_tag != cand:
                mat_tex_ref = final_tex_tag
            else:
                mat_tex_ref = cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand
            tex_rename[tref] = mat_tex_ref
            return mat_tex_ref

        def ensure_material(orig_mat, is_rigged, has_tangent):
            if orig_mat in mat_rename:
                return mat_rename[orig_mat]
            if orig_mat not in brf_idx["material"]:
                if orig_mat in common_res["material"] or orig_mat in lab_existing["material"]:
                    mat_rename[orig_mat] = orig_mat
                    return orig_mat
                raise RuntimeError(f"[{mod_key}] Missing material {orig_mat!r}")
            minfo = brf_idx["material"][orig_mat]
            new_mat = prefix + orig_mat
            new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
            if new_sh != minfo["shader"]:
                k = f"{minfo['shader']} -> {new_sh}"
                shader_rewrites[k] = shader_rewrites.get(k, 0) + 1
            da = ensure_tex(minfo["da"])
            db = ensure_tex(minfo["db"])
            bu = ensure_tex(minfo["bu"])
            en = ensure_tex(minfo["en"])
            sp = ensure_tex(minfo["sp"])
            if new_mat not in seen_mat_names:
                rec = bytearray()
                rec.extend(pack_tag(new_mat))
                rec.extend(struct.pack("<I", minfo["flags"]))
                rec.extend(pack_tag(new_sh))
                for tf in (da, db, bu, en, sp):
                    rec.extend(pack_tag(tf))
                rec.extend(minfo["tail16"])
                mat_raws.append(bytes(rec))
                seen_mat_names.add(new_mat)
            mat_rename[orig_mat] = new_mat
            return new_mat

        def ensure_mesh(orig_base):
            if orig_base == "0":
                return "0"
            if orig_base in mesh_rename:
                return mesh_rename[orig_base]
            if orig_base not in brf_idx["mesh"]:
                if orig_base in common_res["mesh"] or orig_base in lab_existing["mesh"]:
                    mesh_rename[orig_base] = orig_base
                    return orig_base
                raise RuntimeError(f"[{mod_key}] Missing mesh {orig_base!r}")

            new_base = prefix + orig_base
            # Collect exact base + sibling base (_L/_R/_Lx/_Rx) + their .lod* / .1.. sub-meshes
            bases_to_pack = []
            for sb in sibling_bases(orig_base):
                if sb in brf_idx["mesh"] or sb in mesh_by_base:
                    bases_to_pack.append(sb)
            for sb in bases_to_pack:
                new_sb = prefix + sb
                sub_names = sorted(mesh_by_base.get(sb, {sb}))
                for sm in sub_names:
                    suffix = sm[len(sb):]
                    new_sm = new_sb + suffix
                    minfo = brf_idx["mesh"][sm]
                    _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
                    new_mat = ensure_material(orig_mat, is_rigged, minfo["has_tangent"])
                    if new_sm not in seen_mesh_names:
                        rec = bytearray()
                        rec.extend(pack_tag(new_sm))
                        rec.extend(struct.pack("<I", mflags))
                        rec.extend(pack_tag(new_mat))
                        rec.extend(tail)
                        mesh_raws.append(bytes(rec))
                        seen_mesh_names.add(new_sm)
                mesh_rename[sb] = new_sb
            return new_base

        for orig_iid in curated_items:
            if orig_iid not in itms:
                raise RuntimeError(f"[{mod_key}] Curated item {orig_iid!r} not found in item_kinds1.txt")
            info = itms[orig_iid]
            new_id = prefix + orig_iid[4:]  # strip "itm_"
            disp = f"{tag} {info['disp']}"
            iflags = info["iflags"]
            cap = info["cap"]
            itype = iflags & 0xFF
            meshes = list(info["meshes"])

            # Apply mesh overrides for broken references in source item_kinds1.txt
            meshes = [(MESH_OVERRIDES.get(mname, mname), mbits) for mname, mbits in meshes]

            # Extract & rename meshes
            packed_meshes = []
            for mname, mbits in meshes:
                if mname == "dummy_mesh":
                    continue
                new_mname = ensure_mesh(mname)
                packed_meshes.append((new_mname, mbits))
            if not packed_meshes:
                raise RuntimeError(f"[{mod_key}] {orig_iid} ended up with 0 meshes!")

            # Native-safe triggers for firearms
            trig_expr = None
            if itype in (16, 17):
                trig_expr = '[(ti_on_weapon_attack, [(play_sound,"snd_pistol_shot"),(position_move_x, pos1,27),(position_move_y, pos1,42),(particle_system_burst, "psys_pistol_smoke", pos1, 16)])]'

            generated_items.append({
                "id": new_id,
                "name": disp,
                "meshes": packed_meshes,
                "iflags": iflags,
                "cap": cap,
                "price": info["price"],
                "stats_expr": encode_stats_expr(info["stats"]),
                "imods": info["imods"],
                "trig_expr": trig_expr,
                "source_mod": mod_key.upper(),
                "orig_itm": orig_iid,
                "itype": itype,
            })
            manifest_entries.append({
                "source_mod": cfg["tag"],
                "orig_itm": orig_iid,
                "new_itm": "itm_" + new_id,
                "display_name": disp,
                "type": itype,
                "meshes": [m for m, _ in packed_meshes],
            })

    # Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", "wf_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", "wf_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # Write module_system/western_frontier_items.py
    py_path = os.path.join(LAB_DIR, "module_system", "western_frontier_items.py")
    lines = [
        "# Auto-generated by tools/pack_western_frontier.py -- DO NOT EDIT HAND-MADE STATS HERE",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "WESTERN_FRONTIER_ITEMS = [",
    ]
    cur_src = None
    for gi in generated_items:
        if gi["source_mod"] != cur_src:
            cur_src = gi["source_mod"]
            lines.append(f"  # ---- Source: {cur_src} ----")
        mesh_str = ", ".join(f'("{m}", {b})' for m, b in gi["meshes"])
        trig_part = f", {gi['trig_expr']}" if gi["trig_expr"] else ""
        lines.append(
            f'  ["{gi["id"]}", {gi["name"]!r}, [{mesh_str}], '
            f'0x{gi["iflags"]:x}, 0x{gi["cap"]:x}, {gi["price"]}, '
            f'{gi["stats_expr"]}, 0x{gi["imods"]:x}{trig_part}],'
        )
    lines.append("]")
    lines.append("")
    open(py_path, "w", encoding="utf-8").write("\n".join(lines))

    # Splice import into module_items.py cleanly before ccoop_new_items_end
    mi_path = os.path.join(LAB_DIR, "module_system", "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN WESTERN FRONTIER IMPORT ==="
    end_mk = "# === END WESTERN FRONTIER IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(
            re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?",
            "",
            mi,
            flags=re.DOTALL,
        )
    # Put import at top + extend right before ccoop_new_items_end
    if "from western_frontier_items import WESTERN_FRONTIER_ITEMS" not in mi:
        mi = "from western_frontier_items import WESTERN_FRONTIER_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f'{begin_mk}\n] + WESTERN_FRONTIER_ITEMS + [\n{end_mk}\n'
    mi = mi.replace(target_end, block + target_end, 1)
    open(mi_path, "w", encoding="utf-8").write(mi)

    # Register BRFs in module.ini if missing
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    if "load_mod_resource = wf_mat" not in ini:
        anchor = "load_mod_resource = umbar"
        assert anchor in ini
        ini = ini.replace(
            anchor,
            anchor + "\nload_mod_resource = wf_mat\nload_mod_resource = wf_geo",
            1,
        )
        open(ini_path, "w", encoding="utf-8").write(ini)

    # Write manifest JSON (regenerated with real counts)
    man_path = os.path.join(LAB_DIR, "tools", "western_frontier_manifest.json")
    by_type = {}
    for x in manifest_entries:
        by_type[f"{x['type']}"] = by_type.get(f"{x['type']}", 0) + 1
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "by_type": by_type,
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    open(man_path, "w", encoding="utf-8").write(json.dumps(manifest, indent=2, ensure_ascii=False))

    print("Western Frontier Packed Successfully!")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
