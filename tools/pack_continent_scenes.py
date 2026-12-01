from pathlib import Path
#!/usr/bin/env python3
"""
Continent-Wide City & Fortress Scene Pack Harvester & Scene Entry Updater.

Executes Stage A (archive + Tulga->Reyvadin + Curaw->Salt Mine + Yalen->Zendar),
Stage B (1866 4 K3 Western Cities + Co-located Saloon support), and
Stage C (RCW Gulyay-Pole -> Rivacheg + BNW 3 Main Towns + 29 BNW Castles with City->Castle downgrade).

Strict engineering invariants:
- Non-destructive: archives overwritten Lab .sco files + pre-overhaul scenes.txt metadata to SceneObj_Archive/
  (NEVER deletes existing BRFs, textures, or scene_props!).
- On-demand surgical harvesting: only extracts meshes/bodies/materials/DDS actually referenced by the 151 target .sco files
  and their scene shells/outer_terrains, deduplicated against CommonRes & existing Lab BRFs.
- Linux OpenGL shader sanitization: validates every material against CommonRes/core_shaders.brf + mesh tangent flags,
  clears missing texture slots, and registers *_mat.brf strictly BEFORE *_geo.brf in module.ini.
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
MODS_DIR = os.path.join(GAME_DIR, "Modules")
LAB_DIR = os.path.join(MODS_DIR, "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive")

W1866_DIR = os.path.join(MODS_DIR, "1866_for_Warband-master")
RCW_DIR = os.path.join(MODS_DIR, "Civil War in Russia v0.26 by Newoh")
BNW_DIR = os.path.join(MODS_DIR, "Brave New World")

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, TOOLS_DIR)
import blender_warband_sco as bws
import pack_acw_ports as pap
import pack_innsmouth_gear as pig
from pack_srml_strongholds import (
    parse_sco,
    parse_srml_scene_props,
    rewrite_material_static,
    safe_scene_shader,
    sanitize_prop_id,
)

TOWN_SUFS = ("center", "castle", "tavern", "store", "arena", "prison", "walls", "alley")
CASTLE_SUFS = ("exterior", "interior", "prison")
DOWNGRADE_MAP = (("exterior", "walls"), ("interior", "castle"), ("prison", "prison"))

# === STAGE B: 1866 -> K3 4 Western Cities ===
W1866_TOWN_MAP = {
    10: (2, "Bishop's Lodge", "主教城 -> 图尔加 (K3)"),
    14: (1, "El Paso",        "艾尔帕索 -> 哈尔玛 (K3)"),
    17: (3, "Cottonwood",     "棉木镇 -> 艾车莫尔 (K3)"),
    18: (4, "San Casteabro",  "墨西哥圣卡斯 -> 拉那 (K3)"),
}

# === STAGE C1: RCW -> Rivacheg (town_13) ===
RCW_TOWN_MAP = {
    13: (5, "Gulyay-Pole", "俄国内战 Gulyay-Pole -> 日瓦车则 (K2)"),
}

# === STAGE C2: BNW -> 3 Main Towns ===
BNW_TOWN_MAP = {
    5:  (4, "Bordeaux",  "波尔多 -> 杰尔喀拉 (K5)"),
    15: (8, "Frankfurt", "法兰克福 -> 亚伦 (K5)"),
    3:  (7, "Vienna",    "维也纳 -> 维鲁加 (K5)"),
}

# === STAGE C3: BNW -> 29 Human Castles (City->Castle downgrade where src_kind=='town') ===
# Untouched non-duplicate castles preserved:
#   K1: castle_13, castle_25, castle_26 (Burgundian fortresses)
#   K2: castle_3, castle_4 (Albazin Fort), castle_6
#   K3: castle_2, castle_7
#   K4: castle_5
#   K5: castle_16 (Almerra), castle_28 (Grunwalder) — 2 hardest classic K5 castles!
BNW_CASTLE_MAP = {
    # K1 (6)
    20: ("town",   1,  "London"),
    23: ("castle", 2,  "Bristol"),
    24: ("town",   5,  "Seville"),
    27: ("castle", 11, "Madrid"),
    31: ("castle", 95, "Dijon"),
    35: ("castle", 22, "Hamburg"),
    # K2 (6)
    8:  ("castle", 30, "Leref"),
    18: ("town",   37, "Smolensk"),
    19: ("town",   10, "Moskova"),
    29: ("castle", 31, "Saratov"),
    37: ("castle", 44, "Ryazan"),
    39: ("castle", 28, "Kiev"),
    # K3 (5; Tiran skipped -> 2 classic castles kept)
    17: ("castle", 8,  "Rouen"),
    22: ("castle", 89, "Houston"),
    30: ("town",   27, "Blackfoot"),
    38: ("castle", 66, "Washington DC"),
    40: ("castle", 65, "New York City"),
    # K4 (6)
    10: ("town",   25, "Astrakhan"),
    11: ("town",   26, "Bukhara"),
    12: ("town",   38, "Kabul"),
    32: ("town",   39, "Lhasa"),
    34: ("town",   42, "Kashgar"),
    36: ("town",   43, "Kroonstaad"),
    # K5 (6; Town 7 Vienna went to Veluca; Almerra castle_16 & Grunwalder castle_28 kept)
    1:  ("town",   34, "lvbeike"),
    9:  ("town",   31, "Marseilles"),
    14: ("town",   11, "Venice"),
    15: ("town",   21, "Athens"),
    21: ("town",   12, "Rome"),
    33: ("town",   29, "Barcelona"),
}

OUR_BRFS = {
    "w1866_towns_mat.brf", "w1866_towns_geo.brf",
    "rcw_gulyay_mat.brf", "rcw_gulyay_geo.brf",
    "bnw_strongholds_mat.brf", "bnw_strongholds_geo.brf",
}


def parse_all_scenes_txt(path):
    lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    out = {}
    i = 2
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("scn_"):
            toks = s.split()
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("scn_"):
                j += 1
            blk = [x.strip() for x in lines[i + 1 : j] if x.strip()]
            out[toks[0]] = {
                "flags": int(toks[2]),
                "mesh": toks[3],
                "body": toks[4],
                "min_pos": (int(round(float(toks[5]))), int(round(float(toks[6])))),
                "max_pos": (int(round(float(toks[7]))), int(round(float(toks[8])))),
                "water": int(round(float(toks[9]))),
                "terrain": toks[10],
                "outer_terrain": blk[-1] if blk else "0",
            }
            i = j
        else:
            i += 1
    return out


def archive_originals():
    """One-time non-destructive snapshot of all overwritten Lab .sco files & pre-overhaul scenes.txt."""
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    snap_json = os.path.join(ARCHIVE_DIR, "pre_continent_scenes.json")
    if not os.path.isfile(snap_json):
        sc = parse_all_scenes_txt(os.path.join(LAB_DIR, "scenes.txt"))
        with open(snap_json, "w", encoding="utf-8") as f:
            json.dump(sc, f, indent=2)
        print(f"[ARCHIVE] Saved pre-overhaul scenes.txt metadata ({len(sc)} scenes) -> {snap_json}")

    to_archive = set()
    for t in (3, 5, 8, 10, 11, 13, 14, 15, 17, 18, 20):
        for suf in TOWN_SUFS:
            to_archive.add(f"scn_town_{t}_{suf}.sco")
    for c in sorted(BNW_CASTLE_MAP.keys()) + [46]:
        for suf in CASTLE_SUFS:
            to_archive.add(f"scn_castle_{c}_{suf}.sco")
    to_archive.update(["scn_salt_mine.sco", "scn_zendar_center.sco"])

    archived = 0
    for fn in sorted(to_archive):
        src = os.path.join(LAB_DIR, "SceneObj", fn)
        dst = os.path.join(ARCHIVE_DIR, fn)
        if os.path.isfile(src) and not os.path.isfile(dst):
            shutil.copy2(src, dst)
            archived += 1
    print(f"[ARCHIVE] Preserved {archived} newly archived original .sco files in SceneObj_Archive/ (existing untouched)")
    return json.load(open(snap_json, encoding="utf-8"))


def load_lab_base_ms():
    """Load Lab module_scene_props & module_items with continent_scene_* stubbed empty."""
    orig_sys_path = list(sys.path)
    if str(Path.home() / "Downloads") in sys.path:
        sys.path.remove(str(Path.home() / "Downloads"))
    sys.path.insert(0, MS_DIR)

    sp_stub = types.ModuleType("continent_scene_props")
    sp_stub.CONTINENT_SCENE_PROPS = []
    sys.modules["continent_scene_props"] = sp_stub
    it_stub = types.ModuleType("continent_scene_items")
    it_stub.CONTINENT_SCENE_ITEMS = []
    sys.modules["continent_scene_items"] = it_stub

    for mn in ("module_scene_props", "module_items", "module_info", "module_constants"):
        if mn in sys.modules:
            del sys.modules[mn]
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


def index_mod_brfs(mod_dir):
    res_dir = os.path.join(mod_dir, "Resource")
    disk = {
        fn.lower(): os.path.join(res_dir, fn)
        for fn in sorted(os.listdir(res_dir))
        if fn.lower().endswith(".brf")
    }
    ordered, seen = [], set()
    ini = os.path.join(mod_dir, "module.ini")
    if os.path.isfile(ini):
        for line in open(ini, encoding="utf-8", errors="replace"):
            s = line.strip()
            if s.startswith("load_mod_resource") or s.startswith("load_module_resource"):
                key = (s.split("=", 1)[1].strip() + ".brf").lower()
                if key in disk and disk[key] not in seen:
                    seen.add(disk[key])
                    ordered.append(disk[key])
    for k in sorted(disk):
        if disk[k] not in seen:
            ordered.append(disk[k])

    idx = {"texture": {}, "material": {}, "mesh_by_base": {}, "body": {}}
    for p in ordered:
        try:
            r = pap.scan_brf_file(p, store_raw=True)
        except Exception as e:
            print(f"  [WARN] Skipping unreadable BRF {os.path.basename(p)}: {e}")
            continue
        for tn, tv in r["texture"].items():
            idx["texture"].setdefault(tn.lower(), (tn, tv))
        for mn, mv in r["material"].items():
            idx["material"].setdefault(mn.lower(), (mn, mv))
        for bn, bv in r["body"].items():
            idx["body"].setdefault(bn.lower(), (bn, bv))
        for msn, msv in r["mesh"].items():
            base = msn.lower().split(".")[0]
            idx["mesh_by_base"].setdefault(base, []).append((msn, msv))
    return idx


def safe_parse_item_kinds(path):
    """Resilient item_kinds1.txt parser (handles malformed/float abundance lines in older mods)."""
    lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    out = {}
    order = []
    for line in lines:
        s = line.strip()
        if not s.startswith("itm_"):
            continue
        p = s.split()
        iid = p[0]
        order.append(iid)
        try:
            disp = p[1].replace("_", " ")
            nmesh = int(p[3])
            meshes = []
            pos = 4
            for _ in range(nmesh):
                meshes.append((p[pos], int(p[pos + 1])))
                pos += 2
            iflags = int(p[pos])
            cap = int(p[pos + 1])
            price = int(p[pos + 2])
            imods = int(p[pos + 3])
            weight_v = float(p[pos + 4])
            abnd = int(round(float(p[pos + 5])))
            head_a = int(round(float(p[pos + 6])))
            body_a = int(round(float(p[pos + 7])))
            leg_a = int(round(float(p[pos + 8])))
            diff = int(round(float(p[pos + 9])))
            hp = int(round(float(p[pos + 10])))
            spd = int(round(float(p[pos + 11])))
            sspd = int(round(float(p[pos + 12])))
            wlen = int(round(float(p[pos + 13])))
            max_a = int(round(float(p[pos + 14])))
            tdmg = int(round(float(p[pos + 15])))
            sdmg = int(round(float(p[pos + 16])))
            out[iid] = {
                "disp": disp,
                "meshes": meshes,
                "iflags": iflags,
                "cap": cap,
                "price": price,
                "imods": imods,
                "stats": (weight_v, abnd, head_a, body_a, leg_a, diff, hp, spd, sspd, wlen, max_a, tdmg, sdmg),
            }
        except Exception:
            out[iid] = {
                "disp": iid[4:].replace("_", " "),
                "meshes": [("invalid_item", 0)],
                "iflags": 0,
                "cap": 0,
                "price": 10,
                "imods": 0,
                "stats": (1.0, 100, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            }
    return out, order


def harvest_source_pack(
    pack_key,
    prefix,
    mod_dir,
    sco_pairs,  # list of (dst_scn_name, src_scn_name)
    core_shaders,
    common_res,
    lab_existing,
    lab_props,
    lab_items,
    used_prop_ids_l,
    used_item_ids_l,
    root_dds_l,
):
    print(f"\n=== Harvesting Pack [{pack_key}] from {os.path.basename(mod_dir)} ({len(sco_pairs)} scenes) ===")
    mod_props = parse_srml_scene_props(os.path.join(mod_dir, "scene_props.txt"))
    mod_pmap = {p["name"].lower(): p["idx"] for p in mod_props}
    mod_scenes = parse_all_scenes_txt(os.path.join(mod_dir, "scenes.txt"))

    mod_items_path = os.path.join(mod_dir, "item_kinds1.txt")
    mod_items_raw, mod_item_order = safe_parse_item_kinds(mod_items_path)
    mod_imap = {}
    for idx, k in enumerate(mod_item_order):
        mod_imap.setdefault(k.lower(), idx)

    mod_brfs = index_mod_brfs(mod_dir)

    resolved_prop_idxs = set()
    prop_lookup_map = {}
    item_lookup_map = {}
    new_items = {}

    for dst_scn, src_scn in sco_pairs:
        p = os.path.join(mod_dir, "SceneObj", f"scn_{src_scn}.sco")
        assert os.path.isfile(p), f"Missing source .sco: {p}"
        ver, _, objs, _ = parse_sco(p)
        for ot, sid, _, sname, _, _, _ in objs:
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                if norm.lower() in mod_pmap:
                    ridx = mod_pmap[norm.lower()]
                elif 0 <= sid < len(mod_props):
                    ridx = sid
                else:
                    ridx = 0
                resolved_prop_idxs.add(ridx)
                prop_lookup_map[f"{norm.lower()}@{sid}"] = ridx
            elif ot == 2:
                ridx = -1
                cand = sname.lower() if sname.lower().startswith("itm_") else ("itm_" + sname.lower())
                if cand in mod_imap:
                    ridx = mod_imap[cand]
                elif sname.lower() in mod_imap:
                    ridx = mod_imap[sname.lower()]
                elif 0 <= sid < len(mod_item_order) and mod_item_order[sid].lower() in (cand, sname.lower()):
                    ridx = sid
                if ridx >= 0:
                    iid = mod_item_order[ridx]
                    il = iid.lower()
                    wmesh = mod_items_raw[iid]["meshes"][0][0] if mod_items_raw[iid]["meshes"] else "0"
                    if wmesh.lower() in ("0", "none", "nothing"):
                        item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"
                    elif il in lab_items and lab_items[il][1].lower() == wmesh.lower():
                        item_lookup_map[f"{sname.lower()}@{sid}"] = lab_items[il][0]
                    else:
                        new_iid = f"itm_{prefix}_" + sanitize_prop_id(iid[4:])
                        if new_iid.lower() in used_item_ids_l and new_iid not in new_items:
                            new_iid = f"{new_iid}_{ridx}"
                        new_items[new_iid] = iid
                        used_item_ids_l.add(new_iid.lower())
                        item_lookup_map[f"{sname.lower()}@{sid}"] = new_iid
                else:
                    item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"

    # Build new scene_props entries
    new_prop_entries = []
    resolved_idx_to_lab_prop = {}
    for ridx in sorted(resolved_prop_idxs):
        sp = mod_props[ridx]
        sname_l = sp["name"].lower()
        if ridx == 0:
            resolved_idx_to_lab_prop[ridx] = "spr_invalid_object"
            continue
        pflags, pmesh, pbody = sp["flags"], sp["mesh"], sp["body"]

        base_match = lab_props.get(sname_l)
        if base_match:
            if pmesh.lower() == base_match["mesh"].lower() and pbody.lower() == base_match["body"].lower():
                resolved_idx_to_lab_prop[ridx] = base_match["name"]
                continue
            new_id_raw = f"{prefix}_" + sp["name"][4:]
        else:
            new_id_raw = sp["name"][4:]

        new_id = sanitize_prop_id(new_id_raw)
        if new_id.lower() in used_prop_ids_l:
            new_id = sanitize_prop_id(f"{prefix}_{new_id}")
        while new_id.lower() in used_prop_ids_l:
            new_id = f"{new_id}_{ridx}"
        used_prop_ids_l.add(new_id.lower())

        # Validate mesh & body existence
        if pmesh.lower() not in ("0", "none"):
            bl = pmesh.lower().split(".")[0]
            if bl not in mod_brfs["mesh_by_base"] and bl not in common_res["mesh_base"] and bl not in lab_existing["mesh_base"]:
                pmesh = "0"
        if pbody.lower() not in ("0", "none"):
            bl = pbody.lower()
            if bl not in mod_brfs["body"] and bl not in common_res["body"] and bl not in lab_existing["body"]:
                pbody = "0"

        new_prop_entries.append((new_id, pflags, pmesh, pbody, None))
        lab_props[("spr_" + new_id).lower()] = {
            "idx": -1,
            "name": "spr_" + new_id,
            "flags": pflags,
            "mesh": pmesh,
            "body": pbody,
        }
        resolved_idx_to_lab_prop[ridx] = "spr_" + new_id

    final_prop_map = {k: resolved_idx_to_lab_prop[ridx] for k, ridx in prop_lookup_map.items()}

    # Build scene-only decorative items (non-merchandise)
    new_item_defs = []
    for final_iid in sorted(new_items):
        src_iid = new_items[final_iid]
        info = mod_items_raw[src_iid]
        valid_meshes = []
        for mname, mod_bits in info["meshes"]:
            base_l = mname.lower().split(".")[0]
            if base_l in mod_brfs["mesh_by_base"] or base_l in common_res["mesh_base"] or base_l in lab_existing["mesh_base"]:
                valid_meshes.append((mname, mod_bits))
        if not valid_meshes:
            valid_meshes = [("invalid_item", 0)]
        iflags = info["iflags"] & ~0x10000
        new_item_defs.append({
            "id": final_iid[4:],
            "disp": info["disp"],
            "meshes": valid_meshes,
            "iflags": iflags,
            "cap": info["cap"],
            "price": info["price"],
            "imods": info["imods"],
            "stats_expr": "weight(1.0)|abundance(0)",
        })
        lab_items[final_iid.lower()] = (final_iid, valid_meshes[0][0])

    # Collect required meshes & bodies (props + scene shells + outer terrains + items)
    need_mesh_bases = set()
    need_bodies = set()
    for _, _, mesh_n, body_n, _ in new_prop_entries:
        if mesh_n and mesh_n.lower() not in ("0", "none"):
            need_mesh_bases.add(mesh_n.lower().split(".")[0])
        if body_n and body_n.lower() not in ("0", "none"):
            need_bodies.add(body_n.lower())

    scene_meta_out = {}
    for dst_scn, src_scn in sco_pairs:
        sc = mod_scenes[f"scn_{src_scn}"]
        scene_meta_out[dst_scn] = sc
        for k in ("mesh", "outer_terrain"):
            v = sc[k]
            if v and v.lower() not in ("0", "none"):
                need_mesh_bases.add(v.lower().split(".")[0])
        if sc["body"] and sc["body"].lower() not in ("0", "none"):
            need_bodies.add(sc["body"].lower())

    for it in new_item_defs:
        for mname, _ in it["meshes"]:
            if mname and mname.lower() not in ("0", "none", "invalid_item"):
                for sib in pig.sibling_bases(mname):
                    sib_l = sib.lower().split(".")[0]
                    if sib == mname or sib_l in mod_brfs["mesh_by_base"]:
                        need_mesh_bases.add(sib_l)

    export_meshes = []
    seen_mesh_names = set()
    mats_tangent_reqs = {}
    for base_l in sorted(need_mesh_bases):
        if base_l in common_res["mesh_base"] or base_l in lab_existing["mesh_base"]:
            continue
        parts = mod_brfs["mesh_by_base"].get(base_l, [])
        if not parts:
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
        lab_existing["mesh_base"].add(base_l)

    export_bodies = []
    seen_body_names = set()
    for bl in sorted(need_bodies):
        if bl in common_res["body"] or bl in lab_existing["body"]:
            continue
        entry = mod_brfs["body"].get(bl)
        if not entry:
            continue
        bn, bv = entry
        if bn.lower() not in seen_body_names:
            seen_body_names.add(bn.lower())
            export_bodies.append(bv["raw"])
            lab_existing["body"].add(bl)

    export_mats = []
    shader_rewrites = {}
    need_tex_names = {}
    lab_dds_l = {f.lower(): f for f in os.listdir(os.path.join(LAB_DIR, "Textures"))}
    mod_tex_dir = os.path.join(mod_dir, "Textures")
    mod_dds_l = {f.lower(): f for f in os.listdir(mod_tex_dir)} if os.path.isdir(mod_tex_dir) else {}
    all_known_dds = set(root_dds_l.keys()) | set(lab_dds_l.keys()) | set(mod_dds_l.keys())

    for mat_l, tlist in sorted(mats_tangent_reqs.items()):
        if mat_l in common_res["material"] or mat_l in lab_existing["material"]:
            continue
        entry = mod_brfs["material"].get(mat_l)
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
        lab_existing["material"].add(mat_l)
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
        entry = mod_brfs["texture"].get(tl) or mod_brfs["texture"].get(base_tl) or mod_brfs["texture"].get(dds_key)
        if entry:
            tn, tv = entry
            if tn.lower() not in seen_tex:
                seen_tex.add(tn.lower())
                export_texs.append(tv[2])
                lab_existing["texture"].add(tn.lower())
        if dds_key in mod_dds_l and dds_key not in protected_dds:
            src_dds = os.path.join(mod_tex_dir, mod_dds_l[dds_key])
            dst_dds = os.path.join(LAB_DIR, "Textures", mod_dds_l[dds_key])
            if not os.path.isfile(dst_dds) and os.path.getsize(src_dds) > 0:
                shutil.copy2(src_dds, dst_dds)
                copied_dds += 1

    mat_brf = os.path.join(LAB_DIR, "Resource", f"{pack_key}_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", f"{pack_key}_geo.brf")
    pap.build_brf(mat_brf, [("texture", export_texs), ("material", export_mats)])
    pap.build_brf(geo_brf, [("mesh", [x[0] for x in export_meshes]), ("body", export_bodies)])

    print(f"  [{pack_key}] props=+{len(new_prop_entries)}, items=+{len(new_item_defs)}, "
          f"tex={len(export_texs)}, mat={len(export_mats)}, mesh={len(export_meshes)}, "
          f"body={len(export_bodies)}, dds_copied={copied_dds}, shader_rewrites={sum(shader_rewrites.values())}")

    return {
        "source_dir": mod_dir,
        "sco_pairs": sco_pairs,
        "new_prop_entries": new_prop_entries,
        "new_item_defs": new_item_defs,
        "prop_map": final_prop_map,
        "item_map": item_lookup_map,
        "scene_meta": scene_meta_out,
    }


def update_module_scenes(all_scene_meta):
    scenes_py = os.path.join(MS_DIR, "module_scenes.py")
    text = open(scenes_py, "r", encoding="utf-8").read()
    updated = 0

    for dst_scn, sc in sorted(all_scene_meta.items()):
        # Match BOTH single-quoted & double-quoted scene entries, multiline or single-line
        pat = re.compile(
            rf'(^\s*\(\s*["\']{re.escape(dst_scn)}["\']\s*,\s*)'
            rf'([^,]+),\s*["\']([^"\']*)["\']\s*,\s*["\']([^"\']*)["\']\s*,\s*'
            rf'\(\s*-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?\s*\)\s*,\s*\(\s*-?\d+(?:\.\d+)?\s*,\s*-?\d+(?:\.\d+)?\s*\)\s*,\s*'
            rf'-?\d+(?:\.\d+)?\s*,\s*["\']([^"\']*)["\']\s*,\s*(\r?\n\s*|\s*)'
            rf'(\[[^\]]*\])\s*,\s*(\[[^\]]*\])'
            rf'(?:\s*,\s*["\']([^"\']*)["\'])?\s*\)\s*,',
            re.MULTILINE,
        )
        m = pat.search(text)
        if not m:
            raise RuntimeError(f"Could not locate scene {dst_scn!r} in module_scenes.py")

        prefix = m.group(1)
        nl_indent = m.group(6)
        passages_str = m.group(7)
        chests_str = m.group(8)

        # Ensure interior/prison exits work properly
        if any(dst_scn.endswith(s) for s in ("_castle", "_tavern", "_store", "_prison", "_interior")):
            if passages_str.strip() == "[]":
                passages_str = '["exit"]'

        fval = sc["flags"]
        if fval == 0x100:
            flags_expr = "sf_generate"
        elif fval == 0x1:
            flags_expr = "sf_indoors"
        else:
            flags_expr = f"0x{fval:x}" if fval > 0 else "0"

        outer_part = f',"{sc["outer_terrain"]}"' if sc["outer_terrain"] not in ("0", "none", "") else ""
        replacement = (
            f'{prefix}{flags_expr},"{sc["mesh"]}", "{sc["body"]}", '
            f'({sc["min_pos"][0]},{sc["min_pos"][1]}),({sc["max_pos"][0]},{sc["max_pos"][1]}),'
            f'{sc["water"]},"{sc["terrain"]}",{nl_indent}'
            f'{passages_str},{chests_str}{outer_part}),'
        )
        text = text[: m.start()] + replacement + text[m.end() :]
        updated += 1

    with open(scenes_py, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"[SCENES] Updated {updated} scene entries in module_scenes.py")
    return updated


def register_module_ini():
    ini_path = os.path.join(LAB_DIR, "module.ini")
    txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    order = [
        "w1866_towns_mat", "w1866_towns_geo",
        "rcw_gulyay_mat", "rcw_gulyay_geo",
        "bnw_strongholds_mat", "bnw_strongholds_geo",
    ]
    missing = [r for r in order if f"load_mod_resource = {r}" not in txt]
    if missing:
        block = "\n".join(f"load_mod_resource = {r}" for r in missing)
        anchor = "load_mod_resource = k1_be_adv_female_geo"
        if anchor in txt:
            txt = txt.replace(anchor, anchor + "\n" + block, 1)
        else:
            txt += "\n" + block + "\n"
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(txt)
        print(f"[INI] Registered {len(missing)} new BRFs in strict _mat->_geo order")
    else:
        print("[INI] All 6 continent BRFs already registered")


def main():
    pre_scenes = archive_originals()
    core_shaders = pig.load_core_shaders()
    lab_props, lab_items = load_lab_base_ms()

    # Index CommonRes & existing Lab BRFs (excluding our 6 new pack BRFs)
    common_res = {"texture": set(), "material": set(), "mesh_base": set(), "body": set()}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "CommonRes", "*.brf"))):
        r = pap.scan_brf_file(p, store_raw=False)
        common_res["texture"].update(t.lower() for t in r["texture"])
        common_res["material"].update(m.lower() for m in r["material"])
        common_res["mesh_base"].update(mn.lower().split(".")[0] for mn in r["mesh"])
        common_res["body"].update(b.lower() for b in r["body"])

    lab_existing = {"texture": set(), "material": set(), "mesh_base": set(), "body": set()}
    for p in sorted(glob.glob(os.path.join(LAB_DIR, "Resource", "*.brf"))):
        if os.path.basename(p) in OUR_BRFS:
            continue
        r = pap.scan_brf_file(p, store_raw=False)
        lab_existing["texture"].update(t.lower() for t in r["texture"])
        lab_existing["material"].update(m.lower() for m in r["material"])
        lab_existing["mesh_base"].update(mn.lower().split(".")[0] for mn in r["mesh"])
        lab_existing["body"].update(b.lower() for b in r["body"])

    used_prop_ids_l = set(k[4:] for k in lab_props)
    used_item_ids_l = set(lab_items.keys())
    root_dds_l = {f.lower(): f for f in os.listdir(os.path.join(GAME_DIR, "Textures"))}

    # Build SCO pair lists for all 3 external packs
    w1866_pairs = [
        (f"town_{dst}_{suf}", f"town_{src}_{suf}")
        for dst, (src, _, _) in sorted(W1866_TOWN_MAP.items())
        for suf in TOWN_SUFS
    ]
    rcw_pairs = [
        (f"town_{dst}_{suf}", f"town_{src}_{suf}")
        for dst, (src, _, _) in sorted(RCW_TOWN_MAP.items())
        for suf in TOWN_SUFS
    ]
    bnw_pairs = [
        (f"town_{dst}_{suf}", f"town_{src}_{suf}")
        for dst, (src, _, _) in sorted(BNW_TOWN_MAP.items())
        for suf in TOWN_SUFS
    ]
    for dst_c, (src_kind, src_num, _) in sorted(BNW_CASTLE_MAP.items()):
        if src_kind == "town":
            # City -> Castle downgrade: keep ONLY walls->exterior, castle->interior, prison->prison
            for c_suf, t_suf in DOWNGRADE_MAP:
                bnw_pairs.append((f"castle_{dst_c}_{c_suf}", f"town_{src_num}_{t_suf}"))
        else:
            for c_suf in CASTLE_SUFS:
                bnw_pairs.append((f"castle_{dst_c}_{c_suf}", f"castle_{src_num}_{c_suf}"))

    p_1866 = harvest_source_pack(
        "w1866_towns", "w1866", W1866_DIR, w1866_pairs,
        core_shaders, common_res, lab_existing, lab_props, lab_items,
        used_prop_ids_l, used_item_ids_l, root_dds_l,
    )
    p_rcw = harvest_source_pack(
        "rcw_gulyay", "rcw", RCW_DIR, rcw_pairs,
        core_shaders, common_res, lab_existing, lab_props, lab_items,
        used_prop_ids_l, used_item_ids_l, root_dds_l,
    )
    p_bnw = harvest_source_pack(
        "bnw_strongholds", "bnw", BNW_DIR, bnw_pairs,
        core_shaders, common_res, lab_existing, lab_props, lab_items,
        used_prop_ids_l, used_item_ids_l, root_dds_l,
    )

    # Write module_system/continent_scene_props.py (+ salt_mine_shop_smoke)
    all_props = p_1866["new_prop_entries"] + p_rcw["new_prop_entries"] + p_bnw["new_prop_entries"]
    smoke_trig = """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_avfx_wsc_arrow_smoke"),
      (particle_system_add_new, "psys_gas_leak"),
    ]),
  ]"""
    if "salt_mine_shop_smoke" not in used_prop_ids_l:
        all_props.append(("salt_mine_shop_smoke", 0x4000, "0", "0", smoke_trig))

    props_py = os.path.join(MS_DIR, "continent_scene_props.py")
    with open(props_py, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_continent_scenes.py\n")
        f.write("from header_common import *\n")
        f.write("from header_scene_props import *\n")
        f.write("from header_operations import *\n")
        f.write("from header_triggers import *\n\n")
        f.write("CONTINENT_SCENE_PROPS = [\n")
        for pid, pflags, pmesh, pbody, ptrig in all_props:
            tstr = ptrig if ptrig else "[]"
            f.write(f"  ({pid!r}, {pflags}, {pmesh!r}, {pbody!r}, {tstr}),\n")
        f.write("]\n")
    print(f"\n[PY] Wrote {props_py} ({len(all_props)} props)")

    # Write module_system/continent_scene_items.py
    all_items = p_1866["new_item_defs"] + p_rcw["new_item_defs"] + p_bnw["new_item_defs"]
    items_py = os.path.join(MS_DIR, "continent_scene_items.py")
    with open(items_py, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_continent_scenes.py\n")
        f.write("from header_items import *\n\n")
        f.write("CONTINENT_SCENE_ITEMS = [\n")
        for it in all_items:
            f.write(
                f"  [{it['id']!r}, {it['disp']!r}, {repr(it['meshes'])}, "
                f"0x{it['iflags']:x}, 0x{it['cap']:x}, {it['price']}, "
                f"{it['stats_expr']}, 0x{it['imods']:x}],\n"
            )
        f.write("]\n")
    print(f"[PY] Wrote {items_py} ({len(all_items)} decorative scene items)")

    # Combine ALL scene metadata updates (Stage A + Stage B + Stage C)
    all_scene_meta = {}
    # Stage A1: Tulga (archived town_10) -> Reyvadin (town_8)
    for suf in TOWN_SUFS:
        all_scene_meta[f"town_8_{suf}"] = pre_scenes[f"scn_town_10_{suf}"]
    # Stage A2: Curaw (archived town_11_center) -> Salt Mine (salt_mine + castle_46_exterior)
    all_scene_meta["salt_mine"] = pre_scenes["scn_town_11_center"]
    all_scene_meta["castle_46_exterior"] = pre_scenes["scn_town_11_center"]
    # Stage A3: Yalen (archived town_15_center) -> Zendar (zendar_center + town_20_center)
    all_scene_meta["zendar_center"] = pre_scenes["scn_town_15_center"]
    all_scene_meta["town_20_center"] = pre_scenes["scn_town_15_center"]
    # Stage B + Stage C
    all_scene_meta.update(p_1866["scene_meta"])
    all_scene_meta.update(p_rcw["scene_meta"])
    all_scene_meta.update(p_bnw["scene_meta"])

    update_module_scenes(all_scene_meta)
    register_module_ini()

    # Save manifest for tools/inject_continent_scenes.py
    manifest = {
        "packs": {
            "w1866_towns": {
                "source_dir": W1866_DIR,
                "sco_pairs": p_1866["sco_pairs"],
                "prop_map": p_1866["prop_map"],
                "item_map": p_1866["item_map"],
            },
            "rcw_gulyay": {
                "source_dir": RCW_DIR,
                "sco_pairs": p_rcw["sco_pairs"],
                "prop_map": p_rcw["prop_map"],
                "item_map": p_rcw["item_map"],
            },
            "bnw_strongholds": {
                "source_dir": BNW_DIR,
                "sco_pairs": p_bnw["sco_pairs"],
                "prop_map": p_bnw["prop_map"],
                "item_map": p_bnw["item_map"],
            },
        },
        "stage_a": {
            "tulga_to_reyvadin": [(f"town_8_{s}", f"town_10_{s}") for s in TOWN_SUFS],
            "curaw_to_salt_mine": ["salt_mine", "castle_46_exterior"],
            "yalen_to_zendar": ["zendar_center", "town_20_center"],
        },
        "k3_saloon_towns": [10, 14, 17, 18],
    }
    mpath = os.path.join(TOOLS_DIR, "continent_scenes_manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"[MANIFEST] Saved {mpath}")


if __name__ == "__main__":
    main()
