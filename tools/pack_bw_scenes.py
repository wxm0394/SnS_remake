from pathlib import Path
#!/usr/bin/env python3
"""
Barbed Wire P1 Industrial / Innsmouth Port / Sewer / Quarry Scenes & Props Packer for SnS_remake.

Migrates 14 high-value Barbed Wire P1 scenes into the Lab Scene Viewer (Category 5: Barbed Wire
Industrial Ports, Factories & Sewers) under non-colliding `scn_bw_*` IDs, AND packs all required
scene props + extra standalone P1 industrial props (146m cargo_ship_1, train, train_rail, zeppelin*,
factory_interior, clocks, etc.):
  - Resource/bw_strongholds_mat.brf  (Linux-safe OpenGL static shaders, deduped vs CommonRes/Lab)
  - Resource/bw_strongholds_geo.brf  (all needed BW meshes/LODs/collision bodies)
  - Textures/<name>.dds               (needed BW textures without clobbering Root/Lab)
  - module_system/bw_town_props.py   (BW_TOWN_PROPS spliced into module_scene_props.py)
  - module_system/bw_town_items.py   (BW_TOWN_ITEMS spliced into module_items.py after WSC_TOWN_ITEMS)
  - module_system/bw_showcase_scenes.py (BW_SHOWCASE_SCENES + BW_SHOWCASE_MENUS wired into Scene Viewer)
  - tools/bw_strongholds_manifest.json (scene_map, prop_map, item_map, audit stats)
"""

import glob
import json
import os
import re
import shutil
import struct
import sys
import types

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
BW_DIR = os.path.join(GAME_DIR, "Modules", "Barbed Wire")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, TOOLS_DIR)
import blender_warband_sco as bws
import pack_acw_ports as pap
import pack_innsmouth_gear as pig
from pack_srml_strongholds import (
    parse_sco,
    parse_srml_scene_props,
    parse_srml_town_scenes,
    rewrite_material_static,
    safe_scene_shader,
    sanitize_prop_id,
)

OUTPUT_BRFS = ("bw_strongholds_mat.brf", "bw_strongholds_geo.brf")

# (dst_sid_no_scn, src_sid_with_scn, title, highlight)
BW_P1_SCENES = [
    ("bw_town_12_center", "scn_town_12_center", "Murlayfield Industrial Harbor", "2 Ships + 9 Factories + Crane + Tanks"),
    ("bw_town_11_center", "scn_town_11_center", "Gerarissa Mining & Fishing Port", "27 Mines + 22 Fish + 8 Factories"),
    ("bw_town_20_center", "scn_town_20_center", "Altenkirchen Fishery & Mine Port", "27 Mines + 22 Fish + 8 Factories"),
    ("bw_town_15_center", "scn_town_15_center", "Domhan Geal Rail & Radio Port", "8 Factories + Water Tower + Rail Container"),
    ("bw_town_18_center", "scn_town_18_center", "Gammonguard Sewer & Pipe District", "4 Sewer Hatches + Rusty Pipe Network"),
    ("bw_town_2_center",  "scn_town_2_center",  "Ivorstead Heavy Crane & Sewer Hub", "2 Cranes + 7 Sewers + Water Tower"),
    ("bw_town_3_center",  "scn_town_3_center",  "Bracklewhyte Industrial Yard", "11 Factories + Crane + 4 Trucks"),
    ("bw_town_5_center",  "scn_town_5_center",  "Todmorden Smog & Crane Depot", "Crane + City Smoke + Scaffolds"),
    ("bw_town_9_center",  "scn_town_9_center",  "Tir an Tsioraiocht Quarry Town", "391m Bigfaena Quarry Machine"),
    ("bw_town_10_center", "scn_town_10_center", "Sely Powerline & Pipe District", "3 Powerline Towers + Rusty Pipes"),
    ("bw_town_17_center", "scn_town_17_center", "Stastok Industrial Crane Quarter", "Crane + City Smoke + Bunkers"),
    ("bw_town_22_center", "scn_town_22_center", "Kreuzbach Factory Complex", "11 Factories + Spotlight Tower + Scaffolds"),
    ("bw_town_new3",      "scn_town_new3",      "Outlaw Mine & Gallows Stronghold", "Mine + Boat Wreck + Bunker + Gallows"),
    ("bw_town_13_tavern", "scn_town_13_tavern", "Bolorence Sewer & Pipe Tavern", "Indoor Rusty Pipes + Sewer Hatch + Steam"),
]

# Extra standalone P1 props from Barbed Wire/scene_props.txt to pack into the Lab prop library
EXTRA_P1_PROP_NAMES = [
    "spr_prop_vehicle_cargo_ship",
    "spr_ship",
    "spr_prop_boat",
    "spr_boat_destroy",
    "spr_prop_crane",
    "spr_prop_bigfaena",
    "spr_prop_taverna",
    "spr_prop_taverna_brick",
    "spr_prop_taverna_2",
    "spr_prop_building_industrial_a",
    "spr_prop_building_industrial_b",
    "spr_train",
    "spr_train_rail",
    "spr_train_rail_ground",
    "spr_old_railway_container",
    "spr_prop_zepp",
    "spr_zeppelin",
    "spr_zeppelin_2",
    "spr_prop_rusty_pipe_1",
    "spr_prop_rusty_pipe_2",
    "spr_prop_rusty_pipe_3",
    "spr_prop_rusty_pipe_4",
    "spr_prop_corrugatedpipe_long",
    "spr_prop_corrugatedpipe_short",
    "spr_prop_pipe_barrier",
    "spr_prop_sewer_access",
    "spr_prop_water_tower",
    "spr_prop_windpump",
    "spr_prop_powerline_tower",
    "spr_prop_radiotower",
    "spr_prop_transmitting_tower",
    "spr_guard_tower_spotlight",
    "spr_guard_tower_spotlight_lit",
    "spr_prop_berlin_clock_lod01",
    "spr_prop_clock_1",
    "spr_prop_clock_2",
    "spr_prop_clock_3",
    "spr_prop_pr_church_stairs",
]

BW_PROP_TRIGGERS = {
    "city_smoke": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_flue_smoke_tall"),
    ]),
  ]""",
    "flue_smoke_tall": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_flue_smoke_tall"),
    ]),
  ]""",
    "flue_smoke_short": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_flue_smoke_short"),
    ]),
  ]""",
    "food_steam": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_food_steam"),
    ]),
  ]""",
    "ambient_steam": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_food_steam"),
    ]),
  ]""",
    "guard_tower_spotlight_lit": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 450),
      (set_current_color, 260, 245, 200),
      (add_point_light_to_entity, 30, 40),
    ]),
  ]""",
}


def load_lab_existing_ms():
    """Import Lab module_scene_props & module_items (including SRML & WSC, with BW stubbed empty)."""
    orig_sys_path = list(sys.path)
    if str(Path.home() / "Downloads") in sys.path:
        sys.path.remove(str(Path.home() / "Downloads"))
    sys.path.insert(0, MS_DIR)

    stub_props = types.ModuleType("bw_town_props")
    stub_props.BW_TOWN_PROPS = []
    sys.modules["bw_town_props"] = stub_props
    stub_items = types.ModuleType("bw_town_items")
    stub_items.BW_TOWN_ITEMS = []
    sys.modules["bw_town_items"] = stub_items

    for modname in ("module_scene_props", "module_items", "module_info", "module_constants"):
        if modname in sys.modules:
            del sys.modules[modname]
    import module_scene_props
    import module_items

    lab_props = {}
    for idx, rec in enumerate(module_scene_props.scene_props):
        lab_props[("spr_" + rec[0]).lower()] = {
            "idx": idx,
            "name": "spr_" + rec[0],
            "flags": rec[1],
            "mesh": str(rec[2]),
            "body": str(rec[3]),
        }
    lab_items = {}
    for rec in module_items.items:
        iid = "itm_" + rec[0]
        pmesh = rec[2][0][0] if rec[2] else "0"
        lab_items[iid.lower()] = (iid, str(pmesh))
    sys.path = orig_sys_path
    return lab_props, lab_items


def parse_bw_scenes(path):
    """Parse all scenes in Barbed Wire/scenes.txt."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = [l.strip() for l in f if l.strip()]
    out = {}
    i = 2
    while i < len(lines):
        s = lines[i]
        if s.startswith("scn_"):
            toks = s.split()
            sid = toks[0]
            flags = int(toks[2])
            mesh = toks[3]
            body = toks[4]
            min_x, min_y = float(toks[5]), float(toks[6])
            max_x, max_y = float(toks[7]), float(toks[8])
            water = float(toks[9])
            terrain = toks[10]
            # Next lines: passages, chests, outer_terrain
            i += 1
            if i < len(lines):
                i += 1  # passages line
            if i < len(lines):
                i += 1  # chests line
            outer = "0"
            if i < len(lines) and not lines[i].startswith("scn_"):
                outer = lines[i].split()[0]
                i += 1
            out[sid] = {
                "flags": flags,
                "mesh": mesh,
                "body": body,
                "min_pos": (int(round(min_x)), int(round(min_y))),
                "max_pos": (int(round(max_x)), int(round(max_y))),
                "water": int(round(water)) if abs(water - round(water)) < 1e-4 else water,
                "terrain": terrain,
                "outer_terrain": outer,
            }
        else:
            i += 1
    return out


def main():
    core_shaders = pig.load_core_shaders()
    bw_props = parse_srml_scene_props(os.path.join(BW_DIR, "scene_props.txt"))
    bw_pmap = {p["name"].lower(): p["idx"] for p in bw_props}
    bw_scenes = parse_bw_scenes(os.path.join(BW_DIR, "scenes.txt"))

    bw_items_path = os.path.join(BW_DIR, "item_kinds1.txt")
    bw_items_raw = pig.parse_item_kinds(bw_items_path)
    with open(bw_items_path, "r", encoding="utf-8", errors="ignore") as f:
        bw_item_order = [line.strip().split()[0] for line in f if line.strip().startswith("itm_")]
    bw_imap = {}
    for idx, k in enumerate(bw_item_order):
        bw_imap.setdefault(k.lower(), idx)

    lab_props, lab_items = load_lab_existing_ms()

    # 1. Index CommonRes & existing Lab BRFs (excluding bw_strongholds_*.brf)
    common_res = {"texture": set(), "material": set(), "mesh_base": set(), "body": set()}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "CommonRes", "*.brf"))):
        r = pap.scan_brf_file(p, store_raw=False)
        for t in r["texture"]:
            common_res["texture"].add(t.lower())
        for m in r["material"]:
            common_res["material"].add(m.lower())
        for mn in r["mesh"]:
            common_res["mesh_base"].add(mn.lower().split(".")[0])
        for b in r["body"]:
            common_res["body"].add(b.lower())

    lab_existing = {"texture": set(), "material": set(), "mesh_base": set(), "body": set()}
    for p in sorted(glob.glob(os.path.join(LAB_DIR, "Resource", "*.brf"))):
        bn = os.path.basename(p)
        if bn in OUTPUT_BRFS:
            continue
        r = pap.scan_brf_file(p, store_raw=False)
        for t in r["texture"]:
            lab_existing["texture"].add(t.lower())
        for m in r["material"]:
            lab_existing["material"].add(m.lower())
        for mn in r["mesh"]:
            lab_existing["mesh_base"].add(mn.lower().split(".")[0])
        for b in r["body"]:
            lab_existing["body"].add(b.lower())

    # 2. Index Barbed Wire Resource BRFs in module.ini load order
    bw_res_dir = os.path.join(BW_DIR, "Resource")
    disk_brfs = {
        fn.lower(): os.path.join(bw_res_dir, fn)
        for fn in sorted(os.listdir(bw_res_dir))
        if fn.lower().endswith(".brf")
    }
    ordered_paths = []
    seen_paths = set()
    with open(os.path.join(BW_DIR, "module.ini"), "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("load_mod_resource") or s.startswith("load_module_resource"):
                key = (s.split("=", 1)[1].strip() + ".brf").lower()
                if key in disk_brfs and disk_brfs[key] not in seen_paths:
                    seen_paths.add(disk_brfs[key])
                    ordered_paths.append(disk_brfs[key])
    for k in sorted(disk_brfs):
        if disk_brfs[k] not in seen_paths:
            ordered_paths.append(disk_brfs[k])

    bw_brfs = {"texture": {}, "material": {}, "mesh_by_base": {}, "body": {}}
    for p in ordered_paths:
        try:
            r = pap.scan_brf_file(p, store_raw=True)
        except Exception:
            continue
        for tn, tv in r["texture"].items():
            bw_brfs["texture"].setdefault(tn.lower(), (tn, tv))
        for mn, mv in r["material"].items():
            bw_brfs["material"].setdefault(mn.lower(), (mn, mv))
        for bn, bv in r["body"].items():
            bw_brfs["body"].setdefault(bn.lower(), (bn, bv))
        for msn, msv in r["mesh"].items():
            base = msn.lower().split(".")[0]
            bw_brfs["mesh_by_base"].setdefault(base, []).append((msn, msv))

    # 3. Scan all 14 P1 Barbed Wire .sco files + extra standalone P1 props
    resolved_prop_idxs = set()
    prop_lookup_map = {}   # "spr_name_l@sid" -> ridx
    item_lookup_map = {}   # "sname_l@sid" -> final "itm_..." name
    new_bw_items = {}      # final_itm_id -> src_bw_iid
    used_item_ids_lower = set(lab_items.keys())

    for ep_name in EXTRA_P1_PROP_NAMES:
        if ep_name.lower() in bw_pmap:
            ridx = bw_pmap[ep_name.lower()]
            resolved_prop_idxs.add(ridx)
            prop_lookup_map[f"{ep_name.lower()}@{ridx}"] = ridx

    for dst_sid, src_sid, _, _ in BW_P1_SCENES:
        p = os.path.join(BW_DIR, "SceneObj", f"{src_sid}.sco")
        assert os.path.isfile(p), f"Missing BW .sco: {p}"
        ver, _, objs, _ = parse_sco(p)
        for ot, sid, _, sname, _, _, _ in objs:
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                if norm.lower() in bw_pmap:
                    ridx = bw_pmap[norm.lower()]
                elif 0 <= sid < len(bw_props):
                    ridx = sid
                else:
                    ridx = 0
                resolved_prop_idxs.add(ridx)
                prop_lookup_map[f"{norm.lower()}@{sid}"] = ridx
            elif ot == 2:
                ridx = -1
                cand = sname.lower() if sname.lower().startswith("itm_") else ("itm_" + sname.lower())
                if cand in bw_imap:
                    ridx = bw_imap[cand]
                elif sname.lower() in bw_imap:
                    ridx = bw_imap[sname.lower()]
                elif 0 <= sid < len(bw_item_order) and bw_item_order[sid].lower() in (cand, sname.lower()):
                    ridx = sid

                if ridx >= 0:
                    iid = bw_item_order[ridx]
                    il = iid.lower()
                    wmesh = bw_items_raw[iid]["meshes"][0][0] if bw_items_raw[iid]["meshes"] else "0"
                    if wmesh.lower() in ("0", "none", "nothing", "dummy_mesh"):
                        item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"
                    elif il in lab_items:
                        lab_iid, lab_pmesh = lab_items[il]
                        if lab_pmesh.lower() == wmesh.lower():
                            item_lookup_map[f"{sname.lower()}@{sid}"] = lab_iid
                        else:
                            bw_iid = "itm_bw_scn_" + iid[4:]
                            new_bw_items[bw_iid] = iid
                            used_item_ids_lower.add(bw_iid.lower())
                            item_lookup_map[f"{sname.lower()}@{sid}"] = bw_iid
                    else:
                        bw_iid = "itm_bw_scn_" + iid[4:]
                        new_bw_items[bw_iid] = iid
                        used_item_ids_lower.add(bw_iid.lower())
                        item_lookup_map[f"{sname.lower()}@{sid}"] = bw_iid
                else:
                    item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"

    # 4. Build BW_TOWN_PROPS & prop_idx -> lab_prop_name map
    bw_town_props_entries = []  # (id_no_spr, flags, mesh, body, trig_src_or_None)
    resolved_idx_to_lab_prop = {}
    used_sanitized_ids = set(k[4:] for k in lab_props)

    for ridx in sorted(resolved_prop_idxs):
        sp = bw_props[ridx]
        sname_l = sp["name"].lower()

        if ridx == 0:
            resolved_idx_to_lab_prop[ridx] = "spr_invalid_object"
            continue

        pflags = sp["flags"]
        pmesh = sp["mesh"]
        pbody = sp["body"]

        # Hide editor/NPC cover helper cubes if any
        if sname_l.startswith("spr_prop_npc_") or pmesh.lower() == "prop_cover":
            pflags = (pflags | 0x4000) & ~(0x20000 | 0x10000 | 0x8000)
            pmesh = "0"
            pbody = "0"

        base_match = lab_props.get(sname_l)
        if base_match and not sname_l.startswith("spr_prop_npc_"):
            same_mesh = pmesh.lower() == base_match["mesh"].lower()
            same_body = pbody.lower() == base_match["body"].lower()
            if same_mesh and same_body:
                resolved_idx_to_lab_prop[ridx] = base_match["name"]
                continue
            new_id_raw = "bw_" + sp["name"][4:]
        else:
            new_id_raw = sp["name"][4:]

        new_id = sanitize_prop_id(new_id_raw)
        while new_id.lower() in used_sanitized_ids:
            new_id = f"bw_{new_id}"
            if new_id.lower() in used_sanitized_ids:
                new_id = f"{new_id}_{ridx}"
        used_sanitized_ids.add(new_id.lower())

        if pmesh != "0" and (
            pmesh.lower().split(".")[0] not in bw_brfs["mesh_by_base"]
            and pmesh.lower().split(".")[0] not in common_res["mesh_base"]
            and pmesh.lower().split(".")[0] not in lab_existing["mesh_base"]
        ):
            print(f"  [WARN] Non-existent mesh '{pmesh}' on {sp['name']} -> setting mesh='0'")
            pmesh = "0"

        if pbody != "0" and (
            pbody.lower() not in bw_brfs["body"]
            and pbody.lower() not in common_res["body"]
            and pbody.lower() not in lab_existing["body"]
        ):
            print(f"  [WARN] Non-existent body '{pbody}' on {sp['name']} -> setting body='0'")
            pbody = "0"

        raw_key = sp["name"][4:].lower()
        trig_src = BW_PROP_TRIGGERS.get(raw_key)
        bw_town_props_entries.append((new_id, pflags, pmesh, pbody, trig_src))
        resolved_idx_to_lab_prop[ridx] = "spr_" + new_id

    # Also add standalone spr_bw_factory_interior so factory_interior mesh is available in Edit Mode
    if "bw_factory_interior" not in used_sanitized_ids and "factory_interior" in bw_brfs["mesh_by_base"]:
        fbody = "bo_factory_interior" if "bo_factory_interior" in bw_brfs["body"] else "0"
        bw_town_props_entries.append(("bw_factory_interior", 0, "factory_interior", fbody, None))
        used_sanitized_ids.add("bw_factory_interior")

    final_prop_map = {k: resolved_idx_to_lab_prop[ridx] for k, ridx in prop_lookup_map.items()}

    # 5. Build BW_TOWN_ITEMS (scene-only ot==2 items missing from Lab)
    bw_town_item_defs = []
    for final_iid in sorted(new_bw_items):
        src_iid = new_bw_items[final_iid]
        info = bw_items_raw[src_iid]
        valid_meshes = []
        for mname, mod_bits in info["meshes"]:
            base_l = mname.lower().split(".")[0]
            if (
                base_l in bw_brfs["mesh_by_base"]
                or base_l in common_res["mesh_base"]
                or base_l in lab_existing["mesh_base"]
            ):
                valid_meshes.append((mname, mod_bits))
            else:
                print(f"  [WARN] Dropping missing secondary mesh '{mname}' on {src_iid}")
        if not valid_meshes:
            valid_meshes = [("invalid_item", 0)]
        iflags = info["iflags"] & ~0x10000
        bw_town_item_defs.append(
            {
                "id": final_iid[4:],
                "disp": info["disp"],
                "meshes": valid_meshes,
                "iflags": iflags,
                "cap": info["cap"],
                "price": info["price"],
                "imods": info["imods"],
                "stats_expr": pig.encode_stats_expr(info["stats"]),
            }
        )

    # 6. Collect all required meshes, bodies, materials, textures for bw_strongholds BRFs
    need_mesh_bases = set()
    need_bodies = set()
    for _, _, mesh_n, body_n, _ in bw_town_props_entries:
        if mesh_n and mesh_n.lower() not in ("0", "none"):
            need_mesh_bases.add(mesh_n.lower().split(".")[0])
        if body_n and body_n.lower() not in ("0", "none"):
            need_bodies.add(body_n.lower())

    for _, src_sid, _, _ in BW_P1_SCENES:
        sc = bw_scenes[src_sid]
        for k in ("mesh", "outer_terrain"):
            v = sc[k]
            if v and v.lower() not in ("0", "none"):
                need_mesh_bases.add(v.lower().split(".")[0])
        if sc["body"] and sc["body"].lower() not in ("0", "none"):
            need_bodies.add(sc["body"].lower())

    for it in bw_town_item_defs:
        for mname, _ in it["meshes"]:
            if mname and mname.lower() not in ("0", "none", "invalid_item"):
                for sib in pig.sibling_bases(mname):
                    sib_l = sib.lower().split(".")[0]
                    if sib == mname or sib_l in bw_brfs["mesh_by_base"]:
                        need_mesh_bases.add(sib_l)

    export_meshes = []
    seen_mesh_names = set()
    mats_tangent_reqs = {}
    for base_l in sorted(need_mesh_bases):
        if base_l in common_res["mesh_base"] or base_l in lab_existing["mesh_base"]:
            continue
        parts = bw_brfs["mesh_by_base"].get(base_l, [])
        if not parts:
            print(f"  [WARN] Needed mesh base not found in BW BRFs: {base_l}")
            continue
        primary_fn = parts[0][1]["fn"]
        for msn, msv in parts:
            if msv["fn"] != primary_fn:
                continue
            if msn.lower() in seen_mesh_names:
                continue
            seen_mesh_names.add(msn.lower())
            export_meshes.append((msv["raw"], msn, msv["mat"], msv["has_tangent"]))
            if msv["mat"] and msv["mat"].lower() != "none":
                mats_tangent_reqs.setdefault(msv["mat"].lower(), []).append(msv["has_tangent"])

    export_bodies = []
    seen_body_names = set()
    for bl in sorted(need_bodies):
        if bl in common_res["body"] or bl in lab_existing["body"]:
            continue
        entry = bw_brfs["body"].get(bl)
        if not entry:
            print(f"  [WARN] Needed body not found in BW BRFs: {bl}")
            continue
        bn, bv = entry
        if bn.lower() not in seen_body_names:
            seen_body_names.add(bn.lower())
            export_bodies.append(bv["raw"])

    export_mats = []
    shader_rewrites = {}
    need_tex_names = {}
    root_dds_l = {f.lower(): f for f in os.listdir(os.path.join(GAME_DIR, "Textures"))}
    lab_dds_l = {f.lower(): f for f in os.listdir(os.path.join(LAB_DIR, "Textures"))}
    bw_dds_l = {f.lower(): f for f in os.listdir(os.path.join(BW_DIR, "Textures"))}
    all_known_dds = set(root_dds_l.keys()) | set(lab_dds_l.keys()) | set(bw_dds_l.keys())

    for mat_l, tlist in sorted(mats_tangent_reqs.items()):
        if mat_l in common_res["material"] or mat_l in lab_existing["material"]:
            continue
        entry = bw_brfs["material"].get(mat_l)
        if not entry:
            continue
        mn, mv = entry
        mv = dict(mv)
        sanitized_slot = False
        for field in ("db", "bu", "en", "sp"):
            tv = mv[field]
            if tv and tv.lower() != "none":
                tl = tv.lower()
                dk = tl if tl.endswith(".dds") else (tl + ".dds")
                if dk not in all_known_dds:
                    print(f"  [WARN] Clearing nonexistent {field} texture '{tv}' on material {mn}")
                    mv[field] = "none"
                    sanitized_slot = True
        all_tan = all(tlist)
        new_sh = safe_scene_shader(mv["shader"], all_tan, mv, core_shaders)
        if sanitized_slot and new_sh == mv["shader"]:
            r = bws._R(mv["raw"])
            mname = r.tag()
            rebuilt = bytearray()
            rebuilt.extend(pap.pack_tag(mname))
            rebuilt.extend(struct.pack("<I", mv["flags"]))
            rebuilt.extend(pap.pack_tag(new_sh))
            for fld in ("da", "db", "bu", "en", "sp"):
                rebuilt.extend(pap.pack_tag(mv[fld]))
            rebuilt.extend(mv["tail16"])
            raw_m, rew = bytes(rebuilt), None
        else:
            raw_m, rew = rewrite_material_static(mv, new_sh)
        if rew:
            shader_rewrites[rew] = shader_rewrites.get(rew, 0) + 1
        export_mats.append(raw_m)
        for field in ("da", "db", "bu", "en", "sp"):
            tv = mv[field]
            if tv and tv.lower() != "none":
                need_tex_names.setdefault(tv.lower(), tv)

    export_texs = []
    seen_tex = set()
    protected_dds = set(root_dds_l.keys())
    copied_dds = 0
    for tl in sorted(need_tex_names):
        if tl in common_res["texture"] or tl in lab_existing["texture"]:
            continue
        base_tl = tl[:-4] if tl.endswith(".dds") else tl
        dds_key = base_tl + ".dds"
        entry = bw_brfs["texture"].get(tl) or bw_brfs["texture"].get(base_tl) or bw_brfs["texture"].get(dds_key)
        if entry:
            tn, tv = entry
            if tn.lower() not in seen_tex:
                seen_tex.add(tn.lower())
                export_texs.append(tv[2])
        if dds_key in bw_dds_l and dds_key not in protected_dds:
            src_dds = os.path.join(BW_DIR, "Textures", bw_dds_l[dds_key])
            dst_dds = os.path.join(LAB_DIR, "Textures", bw_dds_l[dds_key])
            if not os.path.isfile(dst_dds):
                shutil.copy2(src_dds, dst_dds)
                copied_dds += 1

    # Write BRF files cleanly (_mat before _geo)
    mat_brf_path = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf_path = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    pap.build_brf(mat_brf_path, [("texture", export_texs), ("material", export_mats)])
    pap.build_brf(geo_brf_path, [("mesh", [x[0] for x in export_meshes]), ("body", export_bodies)])

    # Register BRFs in module.ini if missing
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    if "load_mod_resource = bw_strongholds_mat" not in ini:
        anchor = "load_mod_resource = wsc_strongholds_geo"
        assert anchor in ini
        ini = ini.replace(
            anchor,
            anchor + "\nload_mod_resource = bw_strongholds_mat\nload_mod_resource = bw_strongholds_geo",
            1,
        )
        open(ini_path, "w", encoding="utf-8").write(ini)

    # 7. Write module_system/bw_town_props.py & splice into module_scene_props.py
    props_py_path = os.path.join(MS_DIR, "bw_town_props.py")
    with open(props_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_bw_scenes.py\n")
        f.write("from header_common import *\n")
        f.write("from header_scene_props import *\n")
        f.write("from header_operations import *\n")
        f.write("from header_triggers import *\n\n")
        f.write("BW_TOWN_PROPS = [\n")
        for pid, pflags, pmesh, pbody, ptrig in bw_town_props_entries:
            trig_str = ptrig if ptrig else "[]"
            f.write(f"  ({pid!r}, {pflags}, {pmesh!r}, {pbody!r}, {trig_str}),\n")
        f.write("]\n")

    msp_path = os.path.join(MS_DIR, "module_scene_props.py")
    msp = open(msp_path, "r", encoding="utf-8").read()
    if "from bw_town_props import BW_TOWN_PROPS" not in msp:
        msp = msp.replace(
            "from wsc_town_props import WSC_TOWN_PROPS\n",
            "from wsc_town_props import WSC_TOWN_PROPS\nfrom bw_town_props import BW_TOWN_PROPS\n",
            1,
        )
    if "# === BEGIN BW TOWN PROPS ===" not in msp:
        anchor = "# === END WSC TOWN PROPS ===\n]"
        assert anchor in msp
        msp = msp.replace(
            anchor,
            "# === END WSC TOWN PROPS ===\n# === BEGIN BW TOWN PROPS ===\n] + BW_TOWN_PROPS + [\n# === END BW TOWN PROPS ===\n]",
            1,
        )
    open(msp_path, "w", encoding="utf-8").write(msp)

    # 8. Write module_system/bw_town_items.py & splice into module_items.py
    items_py_path = os.path.join(MS_DIR, "bw_town_items.py")
    with open(items_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_bw_scenes.py\n")
        f.write("from header_items import *\n\n")
        f.write("BW_TOWN_ITEMS = [\n")
        for it in bw_town_item_defs:
            meshes_repr = repr(it["meshes"])
            f.write(
                f"  [{it['id']!r}, {it['disp']!r}, {meshes_repr}, "
                f"0x{it['iflags']:x}, 0x{it['cap']:x}, {it['price']}, "
                f"{it['stats_expr']}, 0x{it['imods']:x}],\n"
            )
        f.write("]\n")

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    if "from bw_town_items import BW_TOWN_ITEMS" not in mi:
        mi = "from bw_town_items import BW_TOWN_ITEMS\n" + mi
    if "# === BEGIN BW TOWN ITEMS IMPORT ===" not in mi:
        anchor = "# === END WSC TOWN ITEMS IMPORT ===\n]"
        assert anchor in mi
        mi = mi.replace(
            anchor,
            "# === END WSC TOWN ITEMS IMPORT ===\n# === BEGIN BW TOWN ITEMS IMPORT ===\n] + BW_TOWN_ITEMS + [\n# === END BW TOWN ITEMS IMPORT ===\n]",
            1,
        )
    open(mi_path, "w", encoding="utf-8").write(mi)

    # 9. Write module_system/bw_showcase_scenes.py & wire into module_scenes.py, srml_showcase_scenes.py, module_game_menus.py
    bw_scn_py = os.path.join(MS_DIR, "bw_showcase_scenes.py")
    lines = [
        "# Auto-generated by tools/pack_bw_scenes.py",
        "from header_scenes import *",
        "from header_operations import *",
        "from header_game_menus import *",
        "",
        "BW_SHOWCASE_SCENES = [",
    ]
    for dst_sid, src_sid, _, _ in BW_P1_SCENES:
        sc = bw_scenes[src_sid]
        outer = sc["outer_terrain"]
        if outer and outer.lower() not in ("0", "none"):
            lines.append(
                f"  ({dst_sid!r}, 0x{sc['flags']:x}, {sc['mesh']!r}, {sc['body']!r}, "
                f"{sc['min_pos']!r}, {sc['max_pos']!r}, {sc['water']}, {sc['terrain']!r}, [], [], {outer!r}),"
            )
        else:
            lines.append(
                f"  ({dst_sid!r}, 0x{sc['flags']:x}, {sc['mesh']!r}, {sc['body']!r}, "
                f"{sc['min_pos']!r}, {sc['max_pos']!r}, {sc['water']}, {sc['terrain']!r}, [], []),"
            )
    lines.append("]")
    lines.append("")
    lines.append("BW_SHOWCASE_MENUS = [")
    # Page 1 (items 1..12) and Page 2 (items 13..14)
    page_size = 12
    total_pages = (len(BW_P1_SCENES) + page_size - 1) // page_size
    for pg in range(total_pages):
        chunk = BW_P1_SCENES[pg * page_size : (pg + 1) * page_size]
        lines.append(f'  ("lab_scn_cat5_{pg}", 0,')
        lines.append(f'   "Barbed Wire Ports, Factories & Sewers  (Page {pg+1}/{total_pages})^Click any scene to enter:",')
        lines.append('   "none", [],')
        lines.append("   [")
        for i_in_pg, (dst_sid, src_sid, title, hi) in enumerate(chunk):
            num = pg * page_size + i_in_pg + 1
            short_src = src_sid.replace("scn_", "")
            label = f"{num}. [BW:{short_src}] {title} ({hi})"
            lines.append(f'     ("lab_go_{dst_sid}", [], {label!r}, [')
            lines.append('       (set_jump_mission, "mt_lab_explore"),')
            lines.append(f"       (jump_to_scene, 'scn_{dst_sid}'),")
            lines.append("       (change_screen_mission),")
            lines.append("     ]),")
        if pg + 1 < total_pages:
            lines.append(f'     ("lab_scn_next_cat5_{pg}", [], "Next Page ->", [(jump_to_menu, "mnu_lab_scn_cat5_{pg+1}")]),')
        if pg > 0:
            lines.append(f'     ("lab_scn_prev_cat5_{pg}", [], "<- Prev Page", [(jump_to_menu, "mnu_lab_scn_cat5_{pg-1}")]),')
        lines.append(f'     ("lab_scn_back_cat5_{pg}", [], "Back to Categories", [(jump_to_menu, "mnu_lab_scene_viewer")]),')
        lines.append("   ]")
        lines.append("  ),")
    lines.append("]")
    lines.append("")
    open(bw_scn_py, "w", encoding="utf-8").write("\n".join(lines))

    # Wire into module_scenes.py
    msc_path = os.path.join(MS_DIR, "module_scenes.py")
    msc = open(msc_path, "r", encoding="utf-8").read()
    if "from bw_showcase_scenes import BW_SHOWCASE_SCENES" not in msc:
        msc += "\nfrom bw_showcase_scenes import BW_SHOWCASE_SCENES\nscenes.extend(BW_SHOWCASE_SCENES)\n"
        open(msc_path, "w", encoding="utf-8").write(msc)

    # Wire Category 5 into srml_showcase_scenes.py mnu_lab_scene_viewer and module_game_menus.py
    sss_path = os.path.join(MS_DIR, "srml_showcase_scenes.py")
    sss = open(sss_path, "r", encoding="utf-8").read()
    sss = sss.replace(
        "SRML Steampunk & Exploration Scene Viewer (77 Scenes)",
        "Steampunk, Innsmouth Port & Exploration Scene Viewer (91 Scenes)",
    )
    if '"lab_scn_open_cat5"' not in sss:
        sss = sss.replace(
            '("lab_scn_open_cat4", [], "4. Story, Cathedrals & Exploration (19)", [(jump_to_menu, "mnu_lab_scn_cat4_0")]),',
            '("lab_scn_open_cat4", [], "4. Story, Cathedrals & Exploration (19)", [(jump_to_menu, "mnu_lab_scn_cat4_0")]),\n     ("lab_scn_open_cat5", [], "5. [Barbed Wire] Ports, Factories & Sewers (14)", [(jump_to_menu, "mnu_lab_scn_cat5_0")]),',
            1,
        )
    open(sss_path, "w", encoding="utf-8").write(sss)

    mgm_path = os.path.join(MS_DIR, "module_game_menus.py")
    mgm = open(mgm_path, "r", encoding="utf-8").read()
    mgm = mgm.replace(
        "1. Open Scene Viewer (77 SRML Steampunk & Exploration Scenes)",
        "1. Open Scene Viewer (91 Steampunk, Port & Exploration Scenes)",
    )
    if "from bw_showcase_scenes import BW_SHOWCASE_MENUS" not in mgm:
        mgm += "\nfrom bw_showcase_scenes import BW_SHOWCASE_MENUS\ngame_menus.extend(BW_SHOWCASE_MENUS)\n"
    open(mgm_path, "w", encoding="utf-8").write(mgm)

    # 10. Write tools/bw_strongholds_manifest.json
    manifest_path = os.path.join(TOOLS_DIR, "bw_strongholds_manifest.json")
    manifest = {
        "source_dir": BW_DIR,
        "scenes": [
            {"dst_scn": "scn_" + d, "src_scn": s, "title": t, "highlight": h}
            for d, s, t, h in BW_P1_SCENES
        ],
        "extra_p1_props": EXTRA_P1_PROP_NAMES,
        "resolved_bw_props": len(resolved_prop_idxs),
        "added_bw_town_props": len(bw_town_props_entries),
        "added_bw_town_items": len(bw_town_item_defs),
        "exported_textures": len(export_texs),
        "exported_materials": len(export_mats),
        "exported_meshes": len(export_meshes),
        "exported_bodies": len(export_bodies),
        "copied_dds": copied_dds,
        "shader_rewrites": {f"{k[0]}->{k[1]}": v for k, v in sorted(shader_rewrites.items())},
        "prop_map": final_prop_map,
        "item_map": item_lookup_map,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("=== Barbed Wire P1 Scenes & Props Pack Summary ===")
    print(f"  BW P1 showcase scenes    : {len(BW_P1_SCENES)}")
    print(f"  Added bw_town_props      : {len(bw_town_props_entries)}")
    print(f"  Added bw_town_items      : {len(bw_town_item_defs)}")
    print(f"  bw_strongholds_mat.brf   : {len(export_texs)} tex, {len(export_mats)} mat")
    print(f"  bw_strongholds_geo.brf   : {len(export_meshes)} submeshes, {len(export_bodies)} bodies")
    print(f"  Copied new .dds          : {copied_dds}")
    print(f"  Linux shader rewrites    : {sum(shader_rewrites.values())} mats")


if __name__ == "__main__":
    main()
