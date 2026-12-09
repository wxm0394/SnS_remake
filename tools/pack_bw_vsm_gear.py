#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Barbed Wire Vitzland Felhremann & Hired Sniper Gear Packer for SnS_remake Lab Item Viewer.

Extracts 20 curated items missing from `bw_steampunk_gear_items.py` (tag: [BW/VSM], prefix: bw_vsm_):
  - Vitzland Felhremann / Landansquet Core Armor & Weapons (5):
      * itm_vitzland_landansquet_1, _2, _3 (Cuirass / Light / Heavy Armour worn by Felhremann)
      * itm_vitzland_assault_rifle (FG42), itm_flamberge (Flamberge Greatsword)
      (Note: Helmet `bw_sp_vitzland_helmet_landansquet_3` & Gauntlets `bw_sp_vitzland_gauntlets` already exist in [BW/SP])
  - Hired Sniper Full Outfit & Rifles (15):
      * itm_mercenary_coat_1, _2, _3 (Mercenary Coats)
      * itm_hooded_cloak_1..5 (Hooded Cloaks, helmet slot)
      * itm_camouflage_helmet, itm_ach_full (Camo Helmets)
      * itm_black_gloves, itm_handwraps_black (Gloves / Handwraps)
      * itm_ammo_belt_5 (Outlaw Bandolier, boot-slot attachment)
      * itm_sniper_old (Remington Sniper), itm_sniper_m24 (M1903 R3 Sniper)

Outputs:
  - Resource/bw_vsm_gear_mat.brf (textures + Linux OpenGL core_shaders-verified materials)
  - Resource/bw_vsm_gear_geo.brf (prefixed meshes + LOD/L-R siblings)
  - Textures/<matched>.dds
  - module_system/bw_vsm_gear_items.py (BW_VSM_GEAR_ITEMS)
  - tools/bw_vsm_gear_manifest.json
"""
import json
import os
import re
import shutil
import struct
import sys
from pathlib import Path

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
BW_DIR = os.path.join(GAME_DIR, "Modules", "Barbed Wire")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from pack_innsmouth_gear import (
    encode_stats_expr,
    get_mesh_rig_and_tail,
    index_mod_brfs,
    load_core_shaders,
    md5_file,
    parse_item_kinds,
    safe_shader,
    sibling_bases,
)

TAG = "[BW/VSM]"
PREFIX = "bw_vsm_"
OUTPUT_BRFS = ("bw_vsm_gear_mat.brf", "bw_vsm_gear_geo.brf")

BW_VSM_ITEMS = [
    # 1. Vitzland Felhremann / Landansquet Missing Armor & Weapons (5)
    "itm_vitzland_landansquet_1",
    "itm_vitzland_landansquet_2",
    "itm_vitzland_landansquet_3",
    "itm_vitzland_assault_rifle",
    "itm_flamberge",
    # 2. Hired Sniper Complete Set (15)
    "itm_mercenary_coat_1",
    "itm_mercenary_coat_2",
    "itm_mercenary_coat_3",
    "itm_hooded_cloak_1",
    "itm_hooded_cloak_2",
    "itm_hooded_cloak_3",
    "itm_hooded_cloak_4",
    "itm_hooded_cloak_5",
    "itm_camouflage_helmet",
    "itm_ach_full",
    "itm_black_gloves",
    "itm_handwraps_black",
    "itm_ammo_belt_5",
    "itm_sniper_old",
    "itm_sniper_m24",
]

# 3. Giant Bipedal Steam Walkers retargeted from BW skel_human_high -> native skel_horse mounts!
#    (id_suffix, display_name, src_mesh_name, price, armor, hp, speed, maneuver, charge)
BW_VSM_WALKER_MOUNTS = [
    (
        "mech_walker_overton",
        "[BW/VSM] Overton-Class Heavy Steam Walker",
        "mech_walker_2",
        28000, 95, 420, 29, 34, 62,
    ),
    (
        "mech_walker_sovern",
        "[BW/VSM] Sovern-Class Knight Steam Walker",
        "mech_walker_imperial",
        42000, 110, 520, 31, 36, 72,
    ),
]


def rebind_walker_tail_to_skel_horse(tail: bytes) -> bytes:
    """
    Retarget a bipedal mech mesh's BRF rigging (originally skel_human_high bones 0..8)
    onto native Warband `skel_horse` (28 bones) for zero-tear stomping mount animation:
      - Upper hull/cockpit/turret (orig bones 0, 8) -> skel_horse bone 2 (hrse_spine_1, 100% rigid)
      - Left leg (orig bones 1, 2, 3)  -> smooth blend across hip Z=[1.55..2.15] between
          skel_horse bone 19 (hrse_L_hind_thigh, up to 0.70) and bone 2 (hrse_spine_1)
      - Right leg (orig bones 4, 5, 6) -> exact symmetric blend between
          skel_horse bone 23 (hrse_R_hind_thigh, up to 0.70) and bone 2 (hrse_spine_1)
    Preserves positions, frames, vertices/UVs/normals/tangents, and faces byte-for-byte.
    """
    off = 0
    npos = struct.unpack_from("<I", tail, off)[0]
    off += 4
    pos_end = off + 12 * npos
    pts = [struct.unpack_from("<3f", tail, off + 12 * i) for i in range(npos)]
    pos_chunk = tail[:pos_end]
    off = pos_end

    nrig = struct.unpack_from("<I", tail, off)[0]
    off += 4
    vert_side = {}  # vi -> ("L" | "R" | "C")
    for _ in range(nrig):
        bid, nw = struct.unpack_from("<2I", tail, off)
        off += 8
        for k in range(nw):
            vi, w = struct.unpack_from("<If", tail, off + 8 * k)
            if w > 0.25:
                if bid in (1, 2, 3):
                    vert_side[vi] = "L"
                elif bid in (4, 5, 6):
                    vert_side[vi] = "R"
                elif vi not in vert_side:
                    vert_side[vi] = "C"
        off += 8 * nw
    after_rig = tail[off:]

    # Build clean normalized weights per vertex -> transpose to Warband bone groups
    b_spine = []   # skel_horse bone 2
    b_lleg = []    # skel_horse bone 19 (hrse_L_hind_thigh)
    b_rleg = []    # skel_horse bone 23 (hrse_R_hind_thigh)

    for vi in range(npos):
        x, y, z = pts[vi]
        side = vert_side.get(vi, "C")
        if side in ("L", "R") and z < 2.15:
            # Smooth hip transition Z=[1.55..2.15] -> leg weight 0.00..0.70
            t = max(0.0, min(1.0, (2.15 - z) / 0.60))
            w_leg = 0.70 * t
            w_sp = 1.0 - w_leg
            if w_sp > 1e-4:
                b_spine.append((vi, w_sp))
            if w_leg > 1e-4:
                if side == "L":
                    b_lleg.append((vi, w_leg))
                else:
                    b_rleg.append((vi, w_leg))
        else:
            b_spine.append((vi, 1.0))

    groups = [(2, b_spine), (19, b_lleg), (23, b_rleg)]
    groups = [(bid, lst) for bid, lst in groups if lst]

    rig_out = bytearray()
    rig_out.extend(struct.pack("<I", len(groups)))
    for bid, lst in groups:
        rig_out.extend(struct.pack("<2I", bid, len(lst)))
        for vi, w in lst:
            rig_out.extend(struct.pack("<If", vi, float(w)))

    return pos_chunk + bytes(rig_out) + after_rig


def main():
    core_shaders = load_core_shaders()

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

    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    os.makedirs(lab_tex_dir, exist_ok=True)
    dds_files_low = {
        fn.lower(): fn for fn in sorted(os.listdir(lab_tex_dir)) if fn.lower().endswith(".dds")
    }
    dds_md5_cache = {}

    def get_lab_dds_md5(low_key):
        if low_key not in dds_md5_cache:
            fn = dds_files_low[low_key]
            dds_md5_cache[low_key] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))
        return dds_md5_cache[low_key]

    tex_raws = []
    seen_tex_names = set()
    mat_raws = []
    seen_mat_names = set()
    mesh_raws = []
    seen_mesh_names = set()
    shader_rewrites = {}

    itms = parse_item_kinds(os.path.join(BW_DIR, "item_kinds1.txt"))
    brf_idx, mesh_by_base = index_mod_brfs(BW_DIR)
    mod_tex_dir = os.path.join(BW_DIR, "Textures")
    mod_dds_low = {f.lower(): f for f in os.listdir(mod_tex_dir) if f.lower().endswith(".dds")}
    root_dds_low = {
        f.lower(): f for f in os.listdir(os.path.join(GAME_DIR, "Textures")) if f.lower().endswith(".dds")
    }

    mesh_rename = {}
    mat_rename = {}
    tex_rename = {}

    def ensure_tex(tref, allow_missing=False):
        if not tref or tref.lower() == "none":
            return "none"
        if tref in tex_rename:
            return tex_rename[tref]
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
            base_probe = tref[:-4].lower() if tref.lower().endswith(".dds") else tref.lower()
            dds_probe = base_probe + ".dds"
            if dds_probe in mod_dds_low:
                cand = base_probe
            elif tref in common_res["texture"] or (tref + ".dds") in common_res["texture"] or dds_probe in root_dds_low:
                tex_rename[tref] = tref
                return tref
            elif allow_missing:
                tex_rename[tref] = "none"
                return "none"
            else:
                raise RuntimeError(f"{TAG} Unresolved texture {tref!r}")

        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds_name = base_dds if os.path.isfile(os.path.join(mod_tex_dir, base_dds)) else mod_dds_low.get(base_dds.lower())
        if not src_dds_name:
            if base_dds in common_res["texture"] or tref in common_res["texture"] or base_dds.lower() in root_dds_low:
                tex_rename[tref] = tref
                return tref
            if allow_missing:
                tex_rename[tref] = "none"
                return "none"
            raise RuntimeError(f"{TAG} Missing DDS {base_dds!r} in {mod_tex_dir}")

        src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
        src_md5 = md5_file(src_dds_path)

        final_dds_name = base_dds
        final_tex_tag = cand
        need_copy = True

        if base_dds.lower() in dds_files_low:
            existing_fn, existing_md5 = get_lab_dds_md5(base_dds.lower())
            if existing_md5 == src_md5 and existing_fn == base_dds:
                need_copy = False
            else:
                stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                final_tex_tag = PREFIX + stem + ".dds"
                final_dds_name = final_tex_tag
        elif cand in common_res["texture"] or cand in lab_existing["texture"]:
            stem = cand[:-4] if cand.lower().endswith(".dds") else cand
            final_tex_tag = PREFIX + stem + ".dds"
            final_dds_name = final_tex_tag

        if need_copy:
            dst_path = os.path.join(lab_tex_dir, final_dds_name)
            shutil.copy2(src_dds_path, dst_path)
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, src_md5)

        if final_tex_tag not in seen_tex_names and final_tex_tag not in common_res["texture"] and final_tex_tag not in lab_existing["texture"]:
            tflags = brf_idx["texture"][cand][1] if cand in brf_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex_names.add(final_tex_tag)

        if final_tex_tag != cand:
            mat_tex_ref = final_tex_tag
        else:
            mat_tex_ref = cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand
        tex_rename[tref] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(orig_mat, is_rigged, has_tangent):
        key = (orig_mat, bool(is_rigged))
        if key in mat_rename:
            return mat_rename[key]
        if orig_mat not in brf_idx["material"]:
            if orig_mat in common_res["material"] or orig_mat in lab_existing["material"]:
                mat_rename[key] = orig_mat
                return orig_mat
            raise RuntimeError(f"{TAG} Missing material {orig_mat!r}")
        minfo = dict(brf_idx["material"][orig_mat])
        da = ensure_tex(minfo["da"], allow_missing=False)
        db = ensure_tex(minfo["db"], allow_missing=True)
        bu = ensure_tex(minfo["bu"], allow_missing=True)
        en = ensure_tex(minfo["en"], allow_missing=True)
        sp = ensure_tex(minfo["sp"], allow_missing=True)
        minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"] = da, db, bu, en, sp

        other_key = (orig_mat, not bool(is_rigged))
        if other_key in mat_rename:
            new_mat = PREFIX + orig_mat + ("_rig" if is_rigged else "_stat")
        else:
            new_mat = PREFIX + orig_mat

        new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        has_bu = bool(bu and bu.lower() != "none")
        has_sp = bool(sp and sp.lower() != "none")
        if is_rigged and "skin" not in new_sh:
            if has_bu and has_tangent:
                new_sh = "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
            else:
                new_sh = "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
        elif (not is_rigged) and ("_skin" in new_sh or new_sh.startswith("skin_")) and ("noskin" not in new_sh):
            if has_bu and has_tangent:
                new_sh = "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
            else:
                new_sh = "specular_shader" if has_sp else "standart_shader_nobump_nospec"

        if new_sh not in core_shaders:
            new_sh = "standart_shader_skin_nobump_nospec" if is_rigged else "standart_shader_nobump_nospec"
        assert new_sh in core_shaders, f"Shader {new_sh!r} not in core_shaders.brf!"

        if new_sh != minfo["shader"]:
            k = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[k] = shader_rewrites.get(k, 0) + 1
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
        mat_rename[key] = new_mat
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
            raise RuntimeError(f"{TAG} Missing mesh {orig_base!r}")

        new_base = PREFIX + orig_base
        bases_to_pack = []
        for sb in sibling_bases(orig_base):
            if sb in brf_idx["mesh"] or sb in mesh_by_base:
                bases_to_pack.append(sb)
        for sb in bases_to_pack:
            new_sb = PREFIX + sb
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

    generated_items = []
    manifest_entries = []

    for orig_iid in BW_VSM_ITEMS:
        info = itms[orig_iid]
        new_id = PREFIX + orig_iid[4:]
        disp = f"{TAG} {info['disp']}"
        iflags = info["iflags"]
        cap = info["cap"]
        itype = iflags & 0xFF
        meshes = list(info["meshes"])

        packed_meshes = []
        for mname, mbits in meshes:
            if mname in ("dummy_mesh", "0", "nothing"):
                continue
            new_mname = ensure_mesh(mname)
            packed_meshes.append((new_mname, mbits))
        if not packed_meshes:
            raise RuntimeError(f"{TAG} {orig_iid} ended up with 0 meshes!")

        trig_expr = None
        if itype in (16, 17):
            if "sniper" in orig_iid.lower():
                trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_003"), (position_move_y, pos1, 105), (particle_system_burst, "psys_rifle_sparks", pos1, 14), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 8)])]'
            else:
                trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_019"), (position_move_y, pos1, 95), (particle_system_burst, "psys_rifle_sparks", pos1, 16), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 8)])]'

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
            "orig_itm": orig_iid,
            "itype": itype,
        })
        manifest_entries.append({
            "source_mod": TAG,
            "orig_itm": orig_iid,
            "new_itm": "itm_" + new_id,
            "display_name": disp,
            "type": itype,
            "meshes": [m for m, _ in packed_meshes],
        })

    # 3. Retarget & pack Giant Bipedal Steam Walkers onto native skel_horse mounts!
    for id_suf, disp_nm, src_mesh, price, armor, hp, spd, man, chg in BW_VSM_WALKER_MOUNTS:
        new_id = PREFIX + id_suf
        new_mname = PREFIX + id_suf
        sub_names = sorted(mesh_by_base.get(src_mesh, {src_mesh}))
        if not sub_names:
            raise RuntimeError(f"{TAG} Walker mesh {src_mesh!r} missing in BW Resource/")
        for sm in sub_names:
            suffix = sm[len(src_mesh):]
            out_sm = new_mname + suffix
            minfo = brf_idx["mesh"][sm]
            _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
            rebound_tail = rebind_walker_tail_to_skel_horse(tail)
            new_mat = ensure_material(orig_mat, True, minfo["has_tangent"])
            if out_sm not in seen_mesh_names:
                rec = bytearray()
                rec.extend(pack_tag(out_sm))
                rec.extend(struct.pack("<I", mflags))
                rec.extend(pack_tag(new_mat))
                rec.extend(rebound_tail)
                mesh_raws.append(bytes(rec))
                seen_mesh_names.add(out_sm)
        stats_expr = (
            f"weight(0) | abundance(15) | difficulty(4) | body_armor({armor}) | "
            f"hit_points({hp}) | horse_speed({spd}) | horse_maneuver({man}) | "
            f"horse_charge({chg}) | horse_scale(100)"
        )
        generated_items.append({
            "id": new_id,
            "name": disp_nm,
            "meshes": [(new_mname, 0)],
            "iflags": 0x0040000000000001,  # itp_type_horse | itp_disable_agent_sounds
            "cap": 0,
            "price": price,
            "stats_expr": stats_expr,
            "imods": 0x0000000000000000,
            "trig_expr": None,
            "orig_itm": f"rebind:{src_mesh}",
            "itype": 1,
        })
        manifest_entries.append({
            "source_mod": TAG,
            "orig_itm": f"rebind:{src_mesh}",
            "new_itm": "itm_" + new_id,
            "display_name": disp_nm,
            "type": 1,
            "meshes": [new_mname],
        })

    # Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # Write module_system/bw_vsm_gear_items.py
    py_path = os.path.join(LAB_DIR, "module_system", "bw_vsm_gear_items.py")
    lines = [
        "# Auto-generated by tools/pack_bw_vsm_gear.py",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "BW_VSM_GEAR_ITEMS = [",
    ]
    for gi in generated_items:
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

    # Splice import into module_items.py right before ccoop_new_items_end
    mi_path = os.path.join(LAB_DIR, "module_system", "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN BW VSM GEAR IMPORT ==="
    end_mk = "# === END BW VSM GEAR IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(
            re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?",
            "",
            mi,
            flags=re.DOTALL,
        )
    if "from bw_vsm_gear_items import BW_VSM_GEAR_ITEMS" not in mi:
        mi = "from bw_vsm_gear_items import BW_VSM_GEAR_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f"{begin_mk}\n] + BW_VSM_GEAR_ITEMS + [\n{end_mk}\n"
    mi = mi.replace(target_end, block + target_end, 1)
    open(mi_path, "w", encoding="utf-8").write(mi)

    # Register BRFs in module.ini strictly _mat before _geo
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    changed = False
    if "load_mod_resource = bw_vsm_gear_mat" not in ini:
        ini = ini.rstrip() + "\nload_mod_resource = bw_vsm_gear_mat\n"
        changed = True
    if "load_mod_resource = bw_vsm_gear_geo" not in ini:
        ini = ini.rstrip() + "\nload_mod_resource = bw_vsm_gear_geo\n"
        changed = True
    if changed:
        open(ini_path, "w", encoding="utf-8").write(ini)

    man_path = os.path.join(LAB_DIR, "tools", "bw_vsm_gear_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    open(man_path, "w", encoding="utf-8").write(json.dumps(manifest, indent=2, ensure_ascii=False))

    print("=== Barbed Wire Vitzland Felhremann & Hired Sniper Gear Packed Successfully ===")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
