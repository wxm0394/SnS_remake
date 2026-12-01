from pathlib import Path
#!/usr/bin/env python3
"""
WSC_mistletoe 13-Town Lossless Migrator (Assets, Props, Items, Scenes & Manifest).

Migrates all 8 sub-scenes (center, castle, tavern, store, arena, prison, walls, alley = 104 scenes)
of the 13 selected Warhammer / Gothic / Industrial towns from WSC_mistletoe into SnS_remake,
strictly preserving town_15 (Yalen / 亚伦) and town_19 (Shariz / 沙瑞兹) untouched:
  - Resource/wsc_strongholds_mat.brf  (Linux-safe OpenGL shaders, deduped vs CommonRes/Lab/SRML)
  - Resource/wsc_strongholds_geo.brf  (all needed WSC meshes/LODs/collision bodies)
  - Textures/<name>.dds               (needed WSC textures without clobbering Root/other packs)
  - module_system/wsc_town_props.py   (WSC_TOWN_PROPS spliced into module_scene_props.py)
  - module_system/wsc_town_items.py   (WSC_TOWN_ITEMS spliced into module_items.py after SRML_TOWN_ITEMS)
  - module_system/module_scenes.py    (updates the 104 target town_{dst}_{suf} scene entries)
  - tools/wsc_strongholds_manifest.json (town_map, prop_map, item_map, audit stats)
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
WSC_DIR = os.path.join(GAME_DIR, "Modules", "WSC_mistletoe")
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

WSC_SUFFIXES = ("center", "castle", "tavern", "store", "arena", "prison", "walls", "alley")

# Target Lab town -> (Source WSC town, WSC town ID/name, Description)
# Strictly excludes town_15 (Yalen / 亚伦) and town_19 (Shariz / 沙瑞兹)!
WSC_TOWN_MAP = {
    1:  (1,  "Sartosa",       "萨图沙 (海盗火炮大帆船港)"),
    2:  (2,  "Karond_Kar",    "卡隆德·卡尔 (暗精生锈铁笼奴隶港)"),
    3:  (48, "Bechafen",      "贝查芬 (帝国东境奥斯特马克红堡巨城)"),
    4:  (6,  "Mousillon",     "穆席隆 (巴托尼亚诅咒瘟疫乱葬死城)"),
    5:  (45, "Waldenhof",     "瓦登霍夫 (希尔瓦尼亚吸血鬼黑雾巨城)"),
    7:  (44, "Drakenhof",     "邓肯霍夫 (希尔瓦尼亚吸血鬼古堡主城)"),
    8:  (24, "Altdorf",       "阿尔道夫 (帝国火炮重工首都)"),
    9:  (37, "Praag",         "普拉格 (基斯里夫混沌冻土诅咒要塞)"),
    10: (34, "Kislev",        "基斯里夫 (沙皇国首都)"),
    11: (18, "Skavenblight",  "魔鼠废都 (64巨柱+49门大炮地下工业废都)"),
    12: (50, "The_Doomship",  "末日舰 (巨型蒸汽铁甲战舰机械城)"),
    14: (9,  "Karaz_A_Karak", "卡拉兹·阿·卡拉克 (矮人永恒峰深坑岩石矿城)"),
    16: (36, "Naggarond",     "纳迦隆德 (暗精巫王黑塔弩炮要塞)"),
    17: (54, "Swamp_Town",    "盐沼镇 (绞刑架吊笼干尸沼泽刑场镇)"),
}
assert 15 not in WSC_TOWN_MAP and 19 not in WSC_TOWN_MAP, "Yalen (15) & Shariz (19) must never be overwritten!"
assert len(WSC_TOWN_MAP) == 14

# WSC props that are editor helpers, spawner markers, sound cubes, or spell dummy objects:
# Force mesh="0" and sokf_invisible (0x4000) so zero ugly helper meshes ever render even in Edit Mode.
INVISIBLE_HELPER_PREFIXES = (
    "spr_extra_town_",
    "spr_sound_",
    "spr_fog_spawner_",
    "spr_beam_emitter_",
    "spr_candle_forcefield",
    "spr_stench",
    "spr_barrier_cylinder",
    "spr_light_green",
    "spr_light_pink",
    "spr_light_red_deep",
)

WSC_PROP_TRIGGERS = {
    "light_green": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":prop_instance_no"),
      (set_fixed_point_multiplier, 100),
      (prop_instance_get_scale, pos5, ":prop_instance_no"),
      (position_get_scale_x, ":scale", pos5),
      (store_mul, ":red", 200, ":scale"),
      (store_mul, ":green", 340, ":scale"),
      (store_mul, ":blue", 60, ":scale"),
      (val_div, ":red", 100),
      (val_div, ":green", 100),
      (val_div, ":blue", 100),
      (set_current_color, ":red", ":green", ":blue"),
      (add_point_light_to_entity, 20, 30),
    ]),
  ]""",
    "light_pink": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":prop_instance_no"),
      (set_fixed_point_multiplier, 100),
      (prop_instance_get_scale, pos5, ":prop_instance_no"),
      (position_get_scale_x, ":scale", pos5),
      (store_mul, ":red", 360, ":scale"),
      (store_mul, ":green", 60, ":scale"),
      (store_mul, ":blue", 100, ":scale"),
      (val_div, ":red", 100),
      (val_div, ":green", 100),
      (val_div, ":blue", 100),
      (set_current_color, ":red", ":green", ":blue"),
      (add_point_light_to_entity, 20, 30),
    ]),
  ]""",
    "light_red_deep": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":prop_instance_no"),
      (set_fixed_point_multiplier, 100),
      (prop_instance_get_scale, pos5, ":prop_instance_no"),
      (position_get_scale_x, ":scale", pos5),
      (store_mul, ":red", 510, ":scale"),
      (val_div, ":red", 100),
      (set_current_color, ":red", 0, 0),
      (add_point_light_to_entity, 20, 30),
    ]),
  ]""",
    "large_fire_pit": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 65),
      (particle_system_add_new, "psys_brazier_fire_1"),
      (particle_system_add_new, "psys_fire_sparks_1"),
      (set_position_delta, 0, 0, 95),
      (particle_system_add_new, "psys_fire_glow_1"),
      (particle_system_emit, "psys_fire_glow_1", 9000000),
    ]),
  ]""",
    "orc_iron_brazier": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 85),
      (particle_system_add_new, "psys_brazier_fire_1"),
      (particle_system_add_new, "psys_fire_sparks_1"),
      (set_position_delta, 0, 0, 105),
      (particle_system_add_new, "psys_fire_glow_1"),
      (particle_system_emit, "psys_fire_glow_1", 9000000),
    ]),
  ]""",
    "dw_brazier01": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 85),
      (particle_system_add_new, "psys_brazier_fire_1"),
      (particle_system_add_new, "psys_fire_sparks_1"),
      (set_position_delta, 0, 0, 105),
      (particle_system_add_new, "psys_fire_glow_1"),
      (particle_system_emit, "psys_fire_glow_1", 9000000),
    ]),
  ]""",
    "fog_spawner_black": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_yan_cong_yan_wu_1"),
    ]),
  ]""",
    "fog_spawner_green": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_lab_whaleoil_halo"),
    ]),
  ]""",
    "fog_spawner_white": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
    ]),
  ]""",
    "snow_fall_01": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
    ]),
  ]""",
    "snow_fall_02": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
    ]),
  ]""",
}


def load_lab_with_srml_ms():
    """Import Lab module_scene_props & module_items (including SRML, with WSC stubbed empty)."""
    orig_sys_path = list(sys.path)
    if str(Path.home() / "Downloads") in sys.path:
        sys.path.remove(str(Path.home() / "Downloads"))
    sys.path.insert(0, MS_DIR)

    stub_props = types.ModuleType("wsc_town_props")
    stub_props.WSC_TOWN_PROPS = []
    sys.modules["wsc_town_props"] = stub_props
    stub_items = types.ModuleType("wsc_town_items")
    stub_items.WSC_TOWN_ITEMS = []
    sys.modules["wsc_town_items"] = stub_items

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


def update_module_scenes_for_wsc(wsc_scenes):
    """Update the 104 target town_{dst}_{suf} lines in module_system/module_scenes.py."""
    scenes_py = os.path.join(MS_DIR, "module_scenes.py")
    with open(scenes_py, "r", encoding="utf-8") as f:
        text = f.read()

    updated = 0
    for dst_t, (src_t, _, _) in sorted(WSC_TOWN_MAP.items()):
        for suf in WSC_SUFFIXES:
            dst_scn = f"town_{dst_t}_{suf}"
            src_scn = f"scn_town_{src_t}_{suf}"
            sc = wsc_scenes[src_scn]

            # Match existing scene tuple in module_scenes.py while preserving passages & chest_troops
            pat = re.compile(
                rf'(^\s*\(\s*"{re.escape(dst_scn)}"\s*,\s*)'
                rf'([^,]+),\s*"([^"]*)"\s*,\s*"([^"]*)"\s*,\s*'
                rf'\(\s*-?\d+\s*,\s*-?\d+\s*\)\s*,\s*\(\s*-?\d+\s*,\s*-?\d+\s*\)\s*,\s*'
                rf'-?\d+(?:\.\d+)?\s*,\s*"([^"]*)"\s*,\s*(\r?\n\s*)'
                rf'(\[[^\]]*\])\s*,\s*(\[[^\]]*\])'
                rf'(?:\s*,\s*"([^"]*)")?\s*\)\s*,',
                re.MULTILINE,
            )
            m = pat.search(text)
            if not m:
                raise RuntimeError(f"Could not find scene entry {dst_scn!r} in module_scenes.py")

            prefix = m.group(1)
            nl_indent = m.group(6)
            passages_str = m.group(7)
            chests_str = m.group(8)

            # Ensure interior/prison exit passages work if WSC or Lab uses ["exit"]
            if suf in ("castle", "tavern", "store", "prison") and passages_str.strip() == "[]":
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

    expected_scns = len(WSC_TOWN_MAP) * len(WSC_SUFFIXES)
    assert updated == expected_scns, f"Expected {expected_scns} updated scene entries, got {updated}"
    with open(scenes_py, "w", encoding="utf-8") as f:
        f.write(text)
    return updated


def main():
    core_shaders = pig.load_core_shaders()
    wsc_props = parse_srml_scene_props(os.path.join(WSC_DIR, "scene_props.txt"))
    wsc_pmap = {p["name"].lower(): p["idx"] for p in wsc_props}
    wsc_scenes = parse_srml_town_scenes(os.path.join(WSC_DIR, "scenes.txt"))

    wsc_items_path = os.path.join(WSC_DIR, "item_kinds1.txt")
    wsc_items_raw = pig.parse_item_kinds(wsc_items_path)
    with open(wsc_items_path, "r", encoding="utf-8", errors="ignore") as f:
        wsc_item_order = [line.strip().split()[0] for line in f if line.strip().startswith("itm_")]
    wsc_imap = {}
    for idx, k in enumerate(wsc_item_order):
        wsc_imap.setdefault(k.lower(), idx)

    lab_props, lab_items = load_lab_with_srml_ms()

    # 1. Index CommonRes & existing Lab BRFs (including srml_strongholds_*.brf, excluding wsc_strongholds_*.brf)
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
        if bn in ("wsc_strongholds_mat.brf", "wsc_strongholds_geo.brf"):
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

    # 2. Index WSC Resource BRFs in WSC module.ini load order
    wsc_res_dir = os.path.join(WSC_DIR, "Resource")
    disk_brfs = {
        fn.lower(): os.path.join(wsc_res_dir, fn)
        for fn in sorted(os.listdir(wsc_res_dir))
        if fn.lower().endswith(".brf")
    }
    ordered_paths = []
    seen_paths = set()
    with open(os.path.join(WSC_DIR, "module.ini"), "r", encoding="utf-8", errors="replace") as f:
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

    wsc_brfs = {"texture": {}, "material": {}, "mesh_by_base": {}, "body": {}}
    for p in ordered_paths:
        r = pap.scan_brf_file(p, store_raw=True)
        for tn, tv in r["texture"].items():
            wsc_brfs["texture"].setdefault(tn.lower(), (tn, tv))
        for mn, mv in r["material"].items():
            wsc_brfs["material"].setdefault(mn.lower(), (mn, mv))
        for bn, bv in r["body"].items():
            wsc_brfs["body"].setdefault(bn.lower(), (bn, bv))
        for msn, msv in r["mesh"].items():
            base = msn.lower().split(".")[0]
            wsc_brfs["mesh_by_base"].setdefault(base, []).append((msn, msv))

    # 3. Scan all 104 WSC .sco files for the 13 selected towns
    resolved_prop_idxs = set()
    prop_lookup_map = {}   # "spr_name_l@sid" -> ridx
    item_lookup_map = {}   # "sname_l@sid" -> final "itm_..." name
    new_wsc_items = {}     # final_itm_id -> (src_wsc_iid, final_itm_id)
    used_item_ids_lower = set(lab_items.keys())

    sco_pairs = []  # (dst_lab_town, src_wsc_town, suf, src_sco_path)
    for dst_t, (src_t, _, _) in sorted(WSC_TOWN_MAP.items()):
        for suf in WSC_SUFFIXES:
            p = os.path.join(WSC_DIR, "SceneObj", f"scn_town_{src_t}_{suf}.sco")
            assert os.path.isfile(p), f"Missing WSC .sco: {p}"
            sco_pairs.append((dst_t, src_t, suf, p))
    assert len(sco_pairs) == len(WSC_TOWN_MAP) * len(WSC_SUFFIXES)

    for _, _, _, p in sco_pairs:
        ver, _, objs, _ = parse_sco(p)
        for ot, sid, _, sname, _, _, _ in objs:
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                if norm.lower() in wsc_pmap:
                    ridx = wsc_pmap[norm.lower()]
                elif 0 <= sid < len(wsc_props):
                    ridx = sid
                else:
                    ridx = 0
                resolved_prop_idxs.add(ridx)
                prop_lookup_map[f"{norm.lower()}@{sid}"] = ridx
            elif ot == 2:
                ridx = -1
                cand = sname.lower() if sname.lower().startswith("itm_") else ("itm_" + sname.lower())
                if cand in wsc_imap:
                    ridx = wsc_imap[cand]
                elif sname.lower() in wsc_imap:
                    ridx = wsc_imap[sname.lower()]
                elif 0 <= sid < len(wsc_item_order) and wsc_item_order[sid].lower() in (cand, sname.lower()):
                    ridx = sid

                if ridx >= 0:
                    iid = wsc_item_order[ridx]
                    il = iid.lower()
                    wmesh = wsc_items_raw[iid]["meshes"][0][0] if wsc_items_raw[iid]["meshes"] else "0"
                    if wmesh.lower() in ("0", "none", "nothing"):
                        item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"
                    elif il in lab_items:
                        lab_iid, lab_pmesh = lab_items[il]
                        if lab_pmesh.lower() == wmesh.lower():
                            item_lookup_map[f"{sname.lower()}@{sid}"] = lab_iid
                        else:
                            # WSC repurposed a shared item ID with a different mesh -> dedicated itm_wsc_ copy
                            wsc_iid = "itm_wsc_" + iid[4:]
                            new_wsc_items[wsc_iid] = iid
                            used_item_ids_lower.add(wsc_iid.lower())
                            item_lookup_map[f"{sname.lower()}@{sid}"] = wsc_iid
                    else:
                        new_wsc_items[iid] = iid
                        used_item_ids_lower.add(il)
                        item_lookup_map[f"{sname.lower()}@{sid}"] = iid
                else:
                    item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"

    # 4. Build WSC_TOWN_PROPS & prop_idx -> lab_prop_name map
    wsc_town_props_entries = []  # (id_no_spr, flags, mesh, body, trig_src_or_None)
    resolved_idx_to_lab_prop = {}
    used_sanitized_ids = set(k[4:] for k in lab_props)

    for ridx in sorted(resolved_prop_idxs):
        sp = wsc_props[ridx]
        sname_l = sp["name"].lower()

        if ridx == 0:
            resolved_idx_to_lab_prop[ridx] = "spr_invalid_object"
            continue
        if sname_l == "spr_light_red":
            resolved_idx_to_lab_prop[ridx] = "spr_light_red"
            continue

        is_helper = any(sname_l.startswith(pfx) for pfx in INVISIBLE_HELPER_PREFIXES)
        pflags = sp["flags"]
        pmesh = sp["mesh"]
        pbody = sp["body"]

        if is_helper:
            pflags = (pflags | 0x4000) & ~(0x20000 | 0x10000 | 0x8000)
            pmesh = "0"
            if sname_l != "spr_barrier_cylinder":
                pbody = "0"
        elif sname_l == "spr_klabautermann_ship1":
            pflags = 0

        base_match = lab_props.get(sname_l)
        if base_match and not is_helper:
            same_mesh = pmesh.lower() == base_match["mesh"].lower()
            same_body = pbody.lower() == base_match["body"].lower()
            if same_mesh and same_body:
                resolved_idx_to_lab_prop[ridx] = base_match["name"]
                continue
            new_id_raw = "wsc_" + sp["name"][4:]
        elif base_match and is_helper:
            new_id_raw = "wsc_" + sp["name"][4:]
        else:
            new_id_raw = sp["name"][4:]

        new_id = sanitize_prop_id(new_id_raw)
        while new_id.lower() in used_sanitized_ids:
            new_id = f"{new_id}_{ridx}"
        used_sanitized_ids.add(new_id.lower())

        if pmesh != "0" and (
            pmesh.lower().split(".")[0] not in wsc_brfs["mesh_by_base"]
            and pmesh.lower().split(".")[0] not in common_res["mesh_base"]
            and pmesh.lower().split(".")[0] not in lab_existing["mesh_base"]
        ):
            print(f"  [WARN] Non-existent mesh '{pmesh}' on {sp['name']} -> setting mesh='0'")
            pmesh = "0"

        if pbody != "0" and (
            pbody.lower() not in wsc_brfs["body"]
            and pbody.lower() not in common_res["body"]
            and pbody.lower() not in lab_existing["body"]
        ):
            print(f"  [WARN] Non-existent body '{pbody}' on {sp['name']} -> setting body='0'")
            pbody = "0"

        raw_key = sp["name"][4:].lower()
        trig_src = WSC_PROP_TRIGGERS.get(raw_key)
        wsc_town_props_entries.append((new_id, pflags, pmesh, pbody, trig_src))
        resolved_idx_to_lab_prop[ridx] = "spr_" + new_id

    final_prop_map = {k: resolved_idx_to_lab_prop[ridx] for k, ridx in prop_lookup_map.items()}

    # 5. Build WSC_TOWN_ITEMS (scene-only ot==2 items missing from Lab)
    wsc_town_item_defs = []
    for final_iid in sorted(new_wsc_items):
        src_iid = new_wsc_items[final_iid]
        info = wsc_items_raw[src_iid]
        valid_meshes = []
        for mname, mod_bits in info["meshes"]:
            base_l = mname.lower().split(".")[0]
            if (
                base_l in wsc_brfs["mesh_by_base"]
                or base_l in common_res["mesh_base"]
                or base_l in lab_existing["mesh_base"]
            ):
                valid_meshes.append((mname, mod_bits))
            else:
                print(f"  [WARN] Dropping missing secondary mesh '{mname}' on {src_iid}")
        if not valid_meshes:
            valid_meshes = [("invalid_item", 0)]
        # Non-merchandise flags so scene-prop items never pollute merchants
        iflags = info["iflags"] & ~0x10000
        wsc_town_item_defs.append(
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

    # 6. Collect all required meshes, bodies, materials, textures for wsc_strongholds BRFs
    need_mesh_bases = set()
    need_bodies = set()
    for _, _, mesh_n, body_n, _ in wsc_town_props_entries:
        if mesh_n and mesh_n.lower() not in ("0", "none"):
            need_mesh_bases.add(mesh_n.lower().split(".")[0])
        if body_n and body_n.lower() not in ("0", "none"):
            need_bodies.add(body_n.lower())

    for _, (src_t, _, _) in sorted(WSC_TOWN_MAP.items()):
        for suf in WSC_SUFFIXES:
            sc = wsc_scenes[f"scn_town_{src_t}_{suf}"]
            for k in ("mesh", "outer_terrain"):
                v = sc[k]
                if v and v.lower() not in ("0", "none"):
                    need_mesh_bases.add(v.lower().split(".")[0])
            if sc["body"] and sc["body"].lower() not in ("0", "none"):
                need_bodies.add(sc["body"].lower())

    for it in wsc_town_item_defs:
        for mname, _ in it["meshes"]:
            if mname and mname.lower() not in ("0", "none", "invalid_item"):
                for sib in pig.sibling_bases(mname):
                    sib_l = sib.lower().split(".")[0]
                    if sib == mname or sib_l in wsc_brfs["mesh_by_base"]:
                        need_mesh_bases.add(sib_l)

    export_meshes = []
    seen_mesh_names = set()
    mats_tangent_reqs = {}
    for base_l in sorted(need_mesh_bases):
        if base_l in common_res["mesh_base"] or base_l in lab_existing["mesh_base"]:
            continue
        parts = wsc_brfs["mesh_by_base"].get(base_l, [])
        if not parts:
            print(f"  [WARN] Needed mesh base not found in WSC BRFs: {base_l}")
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
        entry = wsc_brfs["body"].get(bl)
        if not entry:
            print(f"  [WARN] Needed body not found in WSC BRFs: {bl}")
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
    wsc_dds_l = {f.lower(): f for f in os.listdir(os.path.join(WSC_DIR, "Textures"))}
    all_known_dds = set(root_dds_l.keys()) | set(lab_dds_l.keys()) | set(wsc_dds_l.keys())

    for mat_l, tlist in sorted(mats_tangent_reqs.items()):
        if mat_l in common_res["material"] or mat_l in lab_existing["material"]:
            continue
        entry = wsc_brfs["material"].get(mat_l)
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
            # Force rebuild of material bytes when a slot was cleared to 'none'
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
        entry = wsc_brfs["texture"].get(tl) or wsc_brfs["texture"].get(base_tl) or wsc_brfs["texture"].get(dds_key)
        if entry:
            tn, tv = entry
            if tn.lower() not in seen_tex:
                seen_tex.add(tn.lower())
                export_texs.append(tv[2])
        if dds_key in wsc_dds_l and dds_key not in protected_dds:
            src_dds = os.path.join(WSC_DIR, "Textures", wsc_dds_l[dds_key])
            dst_dds = os.path.join(LAB_DIR, "Textures", wsc_dds_l[dds_key])
            if not os.path.isfile(dst_dds):
                shutil.copy2(src_dds, dst_dds)
                copied_dds += 1

    # Write BRF files cleanly (_mat before _geo)
    mat_brf_path = os.path.join(LAB_DIR, "Resource", "wsc_strongholds_mat.brf")
    geo_brf_path = os.path.join(LAB_DIR, "Resource", "wsc_strongholds_geo.brf")
    pap.build_brf(mat_brf_path, [("texture", export_texs), ("material", export_mats)])
    pap.build_brf(geo_brf_path, [("mesh", [x[0] for x in export_meshes]), ("body", export_bodies)])

    # 7. Write module_system/wsc_town_props.py
    props_py_path = os.path.join(MS_DIR, "wsc_town_props.py")
    with open(props_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_wsc_strongholds.py\n")
        f.write("from header_common import *\n")
        f.write("from header_scene_props import *\n")
        f.write("from header_operations import *\n")
        f.write("from header_triggers import *\n\n")
        f.write("WSC_TOWN_PROPS = [\n")
        for pid, pflags, pmesh, pbody, ptrig in wsc_town_props_entries:
            trig_str = ptrig if ptrig else "[]"
            f.write(f"  ({pid!r}, {pflags}, {pmesh!r}, {pbody!r}, {trig_str}),\n")
        f.write("]\n")

    # 8. Write module_system/wsc_town_items.py
    items_py_path = os.path.join(MS_DIR, "wsc_town_items.py")
    with open(items_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_wsc_strongholds.py\n")
        f.write("from header_items import *\n\n")
        f.write("WSC_TOWN_ITEMS = [\n")
        for it in wsc_town_item_defs:
            meshes_repr = repr(it["meshes"])
            f.write(
                f"  [{it['id']!r}, {it['disp']!r}, {meshes_repr}, "
                f"0x{it['iflags']:x}, 0x{it['cap']:x}, {it['price']}, "
                f"{it['stats_expr']}, 0x{it['imods']:x}],\n"
            )
        f.write("]\n")

    # 9. Update module_system/module_scenes.py for all 104 target town_{dst}_{suf} scenes
    updated_scenes = update_module_scenes_for_wsc(wsc_scenes)

    # 10. Write tools/wsc_strongholds_manifest.json
    manifest_path = os.path.join(TOOLS_DIR, "wsc_strongholds_manifest.json")
    manifest = {
        "source_dir": WSC_DIR,
        "town_map": {
            str(dst_t): {"wsc_town": src_t, "wsc_name": wname, "desc": wdesc}
            for dst_t, (src_t, wname, wdesc) in sorted(WSC_TOWN_MAP.items())
        },
        "sco_count": len(sco_pairs),
        "updated_scene_entries": updated_scenes,
        "resolved_wsc_props": len(resolved_prop_idxs),
        "added_wsc_town_props": len(wsc_town_props_entries),
        "added_wsc_town_items": len(wsc_town_item_defs),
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

    print("=== WSC 13 Strongholds Pack Summary ===")
    print(f"  WSC towns migrated       : {len(WSC_TOWN_MAP)} towns ({len(sco_pairs)} .sco sub-scenes)")
    print(f"  Protected SRML towns     : town_15 (Yalen), town_19 (Shariz) + 7 other SRML towns")
    print(f"  Added wsc_town_props     : {len(wsc_town_props_entries)}")
    print(f"  Added wsc_town_items     : {len(wsc_town_item_defs)}")
    print(f"  wsc_strongholds_mat.brf  : {len(export_texs)} tex, {len(export_mats)} mat")
    print(f"  wsc_strongholds_geo.brf  : {len(export_meshes)} submeshes, {len(export_bodies)} bodies")
    print(f"  Copied new .dds          : {copied_dds}")
    print(f"  Linux shader rewrites    : {sum(shader_rewrites.values())} mats")


if __name__ == "__main__":
    main()
