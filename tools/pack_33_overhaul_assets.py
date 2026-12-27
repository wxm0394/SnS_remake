#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Incremental BRF + DDS + scene_prop packer for the 33-Stronghold Overhaul.

Packs ONLY the missing meshes, collision bodies, Linux-sanitized materials, and
lowercase DDS textures required by the 33 overhaul target scenes across:
  - BNW (Brave New World)
  - CWR (Civil War in Russia v0.26 by Newoh)
  - BW  (Barbed Wire)
  - WOV (World of Vasnar)
  - ACW (The American Civil War Mod Revived)
  - NWE (Napoleonic Wars Extended + NW fallback)

Reuses existing SnS_remake / CommonRes / bw_strongholds / srml_strongholds props
whenever already present. Outputs:
  - Resource/ov33_<tag>_mat.brf + Resource/ov33_<tag>_geo.brf
  - module_system/overhaul_33_props.py
  - tools/overhaul_33_prop_map.json
  - Updates module.ini (_mat before _geo)
"""
import json
import os
import pathlib
import re
import shutil
import struct
import sys

SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
GAME_DIR = SNS_DIR.parent.parent
MODS_DIR = SNS_DIR.parent
RES_DIR = SNS_DIR / "Resource"
TEX_DIR = SNS_DIR / "Textures"
WB_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

sys.path.insert(0, str(SNS_DIR / "tools"))
import build_naval_showcase_pack as bnp
from build_toledo_landmarks import pack_tag, write_full_brf
from import_tihr_naval_interiors import find_dds_file, parse_all_materials, sanitize_shader
from inject_wsc_stronghold_props import load_id_map, parse_sco
from k4_upgrade_assets import make_tex_raw


def parse_scene_props_txt(mod_path: pathlib.Path):
    p = mod_path / "scene_props.txt"
    res = {}
    by_idx = []
    if not p.is_file():
        return res, by_idx
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("spr_"):
            parts = line.split()
            if len(parts) >= 4:
                name = parts[0]
                mesh = parts[3]
                body = parts[4] if len(parts) > 4 else "0"
                tup = (name, mesh, body)
                res[name.lower()] = tup
                by_idx.append(tup)
    return res, by_idx


def load_json_prop_map(path: pathlib.Path):
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    pm = data.get("prop_map", {})
    return {k.lower(): v for k, v in pm.items()}


MOD_SPECS = [
    {
        "tag": "bnw",
        "mod_dir": "Brave New World",
        "extra_res": [],
        "extra_tex": [],
        "scos": [
            "scn_castle_104_exterior.sco", "scn_castle_104_interior.sco", "scn_castle_104_prison.sco",
            "scn_town_30_walls.sco", "scn_town_30_castle.sco", "scn_town_30_prison.sco",
            "scn_castle_2_exterior.sco", "scn_castle_2_interior.sco", "scn_castle_2_prison.sco",
            "scn_town_4_walls.sco", "scn_town_4_castle.sco", "scn_town_4_prison.sco",
            "scn_castle_8_exterior.sco", "scn_castle_8_interior.sco", "scn_castle_8_prison.sco",
            "scn_town_8_walls.sco", "scn_town_8_castle.sco", "scn_town_8_prison.sco",
            "scn_castle_24_exterior.sco", "scn_castle_24_interior.sco", "scn_castle_24_prison.sco",
            "scn_town_34_walls.sco", "scn_town_34_castle.sco", "scn_town_34_prison.sco",
            "scn_town_7_walls.sco", "scn_town_7_castle.sco", "scn_town_7_prison.sco",
            "scn_town_33_walls.sco", "scn_town_33_castle.sco", "scn_town_33_prison.sco",
            "scn_town_25_walls.sco", "scn_town_25_prison.sco",
            "scn_castle_31_exterior.sco", "scn_castle_31_interior.sco", "scn_castle_31_prison.sco",
            "scn_castle_126_exterior.sco", "scn_castle_126_interior.sco", "scn_castle_126_prison.sco",
        ],
        "extra_shells": [],
    },
    {
        "tag": "cwr",
        "mod_dir": "Civil War in Russia v0.26 by Newoh",
        "extra_res": [],
        "extra_tex": [],
        "scos": [
            "scn_town_6_center.sco", "scn_town_6_walls.sco", "scn_town_6_castle.sco",
            "scn_town_6_tavern.sco", "scn_town_6_store.sco", "scn_town_6_arena.sco",
            "scn_town_6_prison.sco", "scn_town_6_alley.sco",
            "scn_town_3_walls.sco", "scn_town_4_walls.sco", "scn_town_3_castle.sco", "scn_town_3_prison.sco",
        ],
        "extra_shells": [
            ("cwr_interior_odessa", "cwr_interior_odessa_col"),
            ("cwr_tavern_moscow", "cwr_tavern_moscow_col"),
            ("cwr_interior_ekaterinoslav", "cwr_interior_ekaterinoslav_col"),
        ],
    },
    {
        "tag": "bw",
        "mod_dir": "Barbed Wire",
        "extra_res": [],
        "extra_tex": [],
        "scos": [
            "Prefix_scn_town_1_center.sco",
            "Prefix_scn_castle_4_interior.sco",
            "Prefix_scn_town_20_center.sco",
            "Prefix_scn_town_20_castle.sco",
        ],
        "extra_shells": [
            ("bfy_bunker_underground_a", "bo_bfy_bunker_underground_a"),
        ],
    },
    {
        "tag": "wov",
        "mod_dir": "World of Vasnar",
        "extra_res": [],
        "extra_tex": [],
        "scos": [
            "scn_castle_46_exterior.sco", "scn_castle_46_interior.sco", "scn_castle_46_prison.sco",
            "scn_dungeon_edelgraf.sco",
            "scn_moon_cathedral.sco",
        ],
        "extra_shells": [
            ("moon_cathedral_inside", "bo_pr_it_cathedral"),
        ],
    },
    {
        "tag": "acw",
        "mod_dir": "The American Civil War Mod Revived",
        "extra_res": [],
        "extra_tex": [],
        "scos": [
            "scn_civ_custom_battle_monocacy.sco",
        ],
        "extra_shells": [],
    },
    {
        "tag": "nwe",
        "mod_dir": "Napoleonic Wars Extended",
        "extra_res": ["Napoleonic Wars/Resource"],
        "extra_tex": ["Napoleonic Wars/Textures"],
        "scos": [
            "scn_mp_sjotofta.sco",
        ],
        "extra_shells": [],
    },
]


def main():
    print("[OV33 Pack] Indexing SnS_remake + CommonRes...")
    _, lab_props = load_id_map(str(SNS_DIR / "module_system" / "ID_scene_props.py"))
    bw_pm = load_json_prop_map(SNS_DIR / "tools" / "bw_strongholds_manifest.json")
    srml_pm = load_json_prop_map(SNS_DIR / "tools" / "srml_strongholds_manifest.json")

    existing_meshes, existing_bodies = bnp.index_source_brfs([WB_RES, RES_DIR])
    existing_mats = parse_all_materials([WB_RES, RES_DIR])
    existing_mats_lower = {k.lower(): k for k in existing_mats}

    # Remove previous ov33_* BRFs from index so re-runs are 100% idempotent
    for k in list(existing_meshes.keys()):
        if existing_meshes[k][0].name.startswith("ov33_"):
            del existing_meshes[k]
    for k in list(existing_bodies.keys()):
        if existing_bodies[k][0].name.startswith("ov33_"):
            del existing_bodies[k]
    for k in list(existing_mats_lower.keys()):
        if k.startswith("ov33_"):
            del existing_mats_lower[k]

    generated_props = {}  # prop_id_no_spr -> (mesh, body)
    prop_map_out = {}     # tag -> {src_spr_lower: target_spr_name}
    ini_entries = []

    # Pre-populate SRML alias map from srml_strongholds_manifest.json + numeric suffix stripping
    prop_map_out["srml"] = {}
    for k, v in srml_pm.items():
        vk = v.lower() if v.lower().startswith("spr_") else "spr_" + v.lower()
        if vk in lab_props:
            prop_map_out["srml"][k if k.startswith("spr_") else "spr_" + k] = lab_props[vk][0]

    for spec in MOD_SPECS:
        tag = spec["tag"]
        mod_path = MODS_DIR / spec["mod_dir"]
        prop_map_out[tag] = {}
        print(f"\n=== [{tag.upper()}] Scanning {spec['mod_dir']} ===")

        sp_txt, sp_by_idx = parse_scene_props_txt(mod_path)
        # Also index without 'prop_' prefix for BW compatibility
        sp_txt_noprefix = {}
        for k, val in sp_txt.items():
            if k.startswith("spr_prop_"):
                sp_txt_noprefix["spr_" + k[len("spr_prop_"):]] = val

        missing_sprs = {}  # key -> (cand, sid)
        for fn in spec["scos"]:
            p = mod_path / "SceneObj" / fn
            if not p.is_file():
                print(f"  ! Missing SCO: {p}")
                continue
            _, _, _, objs, _ = parse_sco(str(p))
            for ot, sid, em, sname, v1, v2, sc in objs:
                if ot != 0:
                    continue
                cand = sname.lower() if sname.lower().startswith("spr_") else "spr_" + sname.lower()
                if tag == "bw":
                    # Barbed Wire SCOs use sid-indexed prop names; check bw_strongholds_manifest.json first!
                    key_at = f"{sname.lower()}@{sid}"
                    key_at2 = f"{cand}@{sid}"
                    hit_bw = bw_pm.get(key_at) or bw_pm.get(key_at2) or bw_pm.get(cand) or bw_pm.get(cand[4:])
                    if hit_bw:
                        hl = hit_bw.lower() if hit_bw.lower().startswith("spr_") else "spr_" + hit_bw.lower()
                        if hl in lab_props:
                            prop_map_out[tag][key_at2] = lab_props[hl][0]
                            continue
                    # Fallback to BW scene_props.txt[sid]
                    if 0 <= sid < len(sp_by_idx):
                        real_name = sp_by_idx[sid][0].lower()
                        if real_name in lab_props:
                            prop_map_out[tag][key_at2] = lab_props[real_name][0]
                            continue
                    if cand in lab_props:
                        continue
                    missing_sprs[key_at2] = (cand, sid)
                    continue
                if cand in lab_props:
                    continue
                missing_sprs[cand] = (cand, sid)

        print(f"  Need to resolve {len(missing_sprs)} missing props + {len(spec['extra_shells'])} extra shells")

        res_dirs = [mod_path / "Resource"] + [MODS_DIR / r for r in spec["extra_res"]]
        tex_dirs = [mod_path / "Textures"] + [MODS_DIR / t for t in spec["extra_tex"]] + [TEX_DIR, WB_TEX]
        m_idx, b_idx = bnp.index_source_brfs(res_dirs)
        donor_mats = parse_all_materials(res_dirs)
        donor_mats_lower = {k.lower(): v for k, v in donor_mats.items()}

        tex_recs = {}
        mat_recs = {}
        mesh_recs = []
        body_recs = {}
        packed_meshes = set()
        packed_bodies = set()
        missing_dds = []

        def ensure_tex(orig_stem: str) -> str:
            clean = orig_stem.strip()
            if clean.lower().endswith(".dds"):
                clean = clean[:-4]
            if not clean or clean.lower() == "none":
                return "none"
            src_path = find_dds_file(clean, tex_dirs)
            if src_path is None:
                missing_dds.append(orig_stem)
                return "none"
            # If already in WB_TEX or TEX_DIR with exact lowercase name, still copy under ov33_ prefix to isolate
            new_stem = f"ov33_{tag}_{bnp.clean_id(clean)}"
            dst_path = TEX_DIR / f"{new_stem}.dds"
            if not dst_path.is_file() or dst_path.stat().st_size != src_path.stat().st_size:
                shutil.copy2(src_path, dst_path)
            if new_stem not in tex_recs:
                tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
            return new_stem

        def resolve_mat(orig_mat: str) -> str:
            ol = orig_mat.lower()
            # Reuse existing material ONLY if donor doesn't override it, OR isolate donor materials under ov33_<tag>_m_
            info = donor_mats.get(orig_mat) or donor_mats_lower.get(ol)
            if info is None:
                if ol in existing_mats_lower:
                    return existing_mats_lower[ol]
                # Fallback to a safe existing default material
                return existing_mats_lower.get("default", next(iter(existing_mats_lower.values())))
            new_mname = f"ov33_{tag}_m_{bnp.clean_id(orig_mat)}"
            if new_mname in mat_recs:
                return new_mname
            da = ensure_tex(info["d1"])
            bp = ensure_tex(info["bp"])
            sp = ensure_tex(info["sp"])
            sh = sanitize_shader(info["shader"], has_bump=(bp != "none"), has_spec=(sp != "none"))
            if da == "none":
                sh = "simple_shader"
            if "nobump" in sh:
                bp = "none"
            if "nospec" in sh or sh in ("simple_shader", "bump_static"):
                sp = "none"
            mat_recs[new_mname] = (
                pack_tag(new_mname)
                + struct.pack("<I", info["flags"])
                + pack_tag(sh)
                + pack_tag(da)
                + pack_tag("none")
                + pack_tag(bp)
                + pack_tag("none")
                + pack_tag(sp)
                + info["tail16"]
            )
            return new_mname

        def pack_mesh_and_body(src_mesh: str, src_body: str, keep_exact_name: bool = False):
            # Mesh
            final_mesh = "0"
            if src_mesh and src_mesh.lower() not in ("0", "none"):
                ml = src_mesh.lower()
                if not keep_exact_name and ml in existing_meshes:
                    final_mesh = existing_meshes[ml][1]
                elif ml in m_idx:
                    out_m = src_mesh if keep_exact_name else f"ov33_{tag}_{bnp.clean_id(src_mesh)}"
                    if out_m.lower() not in packed_meshes:
                        brf_p, _ = m_idx[ml]
                        subs = bnp.extract_single_mesh_group(brf_p, ml)
                        if subs:
                            for idx, (old_sub, old_mat, flags4, rest) in enumerate(subs):
                                sub_nm = out_m if idx == 0 else f"{out_m}.{idx}"
                                final_mat = resolve_mat(old_mat)
                                mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(final_mat) + rest)
                            packed_meshes.add(out_m.lower())
                            existing_meshes[out_m.lower()] = (RES_DIR / f"ov33_{tag}_geo.brf", out_m)
                            final_mesh = out_m
                    else:
                        final_mesh = out_m
                elif ml in existing_meshes:
                    final_mesh = existing_meshes[ml][1]

            # Body
            final_body = "0"
            if src_body and src_body.lower() not in ("0", "none"):
                bl = src_body.lower()
                if not keep_exact_name and bl in existing_bodies:
                    final_body = existing_bodies[bl][1]
                elif bl in b_idx:
                    out_b = src_body if keep_exact_name else f"bo_ov33_{tag}_{bnp.clean_id(src_body)}"
                    if out_b.lower() not in packed_bodies:
                        brf_p, _ = b_idx[bl]
                        raw_b = bnp.extract_single_body(brf_p, bl)
                        if raw_b is not None:
                            body_recs[out_b] = pack_tag(out_b) + raw_b
                            packed_bodies.add(out_b.lower())
                            existing_bodies[out_b.lower()] = (RES_DIR / f"ov33_{tag}_geo.brf", out_b)
                            final_body = out_b
                    else:
                        final_body = out_b
                elif bl in existing_bodies:
                    final_body = existing_bodies[bl][1]
            return final_mesh, final_body

        # 1. Pack extra indoor shells with exact names
        for sm, sb in spec["extra_shells"]:
            fm, fb = pack_mesh_and_body(sm, sb, keep_exact_name=True)
            print(f"  [Shell] {sm}/{sb} -> {fm}/{fb}")

        # 2. Pack missing scene props
        for map_key, (cand, sid) in sorted(missing_sprs.items()):
            info = None
            if tag == "bw" and 0 <= sid < len(sp_by_idx):
                info = sp_by_idx[sid]
            if info is None:
                info = sp_txt.get(cand) or sp_txt_noprefix.get(cand)
            if info is None:
                # Try matching mesh directly by prop name without spr_
                bare = cand[4:]
                fm, fb = pack_mesh_and_body(bare, "bo_" + bare, keep_exact_name=False)
                new_id = f"ov33_{tag}_{bnp.clean_id(bare)}"
                generated_props[new_id] = (fm, fb)
                prop_map_out[tag][map_key] = f"spr_{new_id}"
                continue
            orig_spr, src_mesh, src_body = info
            fm, fb = pack_mesh_and_body(src_mesh, src_body, keep_exact_name=False)
            bare = orig_spr[4:] if orig_spr.lower().startswith("spr_") else orig_spr
            new_id = f"ov33_{tag}_{bnp.clean_id(bare)}"
            generated_props[new_id] = (fm, fb)
            prop_map_out[tag][map_key] = f"spr_{new_id}"

        if tex_recs or mat_recs or mesh_recs or body_recs:
            mat_brf = RES_DIR / f"ov33_{tag}_mat.brf"
            geo_brf = RES_DIR / f"ov33_{tag}_geo.brf"
            write_full_brf(mat_brf, [("texture", list(tex_recs.values())), ("material", list(mat_recs.values()))])
            write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", list(body_recs.values()))])
            ini_entries.append(f"ov33_{tag}_mat")
            ini_entries.append(f"ov33_{tag}_geo")
            print(f"  Wrote {mat_brf.name} ({len(tex_recs)} tex, {len(mat_recs)} mat) & {geo_brf.name} ({len(mesh_recs)} submesh, {len(body_recs)} body), missing_dds={len(missing_dds)}")
            if missing_dds:
                print(f"    missing_dds sample: {sorted(set(missing_dds))[:10]}")

    # Write module_system/overhaul_33_props.py
    props_py = SNS_DIR / "module_system" / "overhaul_33_props.py"
    lines = [
        "# -*- coding: utf-8 -*-",
        "# Auto-generated by tools/pack_33_overhaul_assets.py",
        "OVERHAUL_33_SCENE_PROPS = [",
    ]
    for pid in sorted(generated_props.keys()):
        fm, fb = generated_props[pid]
        lines.append(f'    ("{pid}", 0, "{fm}", "{fb}", []),')
    lines.append("]")
    props_py.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {props_py} ({len(generated_props)} props)")

    # Write tools/overhaul_33_prop_map.json
    pm_path = SNS_DIR / "tools" / "overhaul_33_prop_map.json"
    pm_path.write_text(json.dumps(prop_map_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {pm_path}")

    # Register in module.ini (_mat before _geo)
    ini_path = SNS_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    added_ini = []
    for entry in ini_entries:
        line = f"load_mod_resource = {entry}"
        if line not in ini_txt:
            ini_txt = ini_txt.rstrip() + "\n" + line + "\n"
            added_ini.append(entry)
    if added_ini:
        ini_path.write_text(ini_txt, encoding="utf-8")
        print(f"Registered in module.ini: {added_ini}")


if __name__ == "__main__":
    main()
