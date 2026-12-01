#!/usr/bin/env python3
"""
Deploy & remap all SolidAndShadeWB K6 strongholds (3 towns + 6 castles + 4 villages = 40 .sco)
and 5 Pure Otherworld Scene Viewer scenes (5 .sco) into SnS_remake/SceneObj/.

Runs at the end of build_lab.sh (after SRML/WSC/BW injectors) so K6 SnS .sco files
always stay intact with exact compiled Lab ID_scene_props.py & ID_items.py indices.
"""
import os
import pathlib
import re
import struct
import sys

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, MS_ORIG_DIR, LAB_DIR, GAME_DIR
_DONOR_CHECK_SNS_SCO_DIR = True
SNS_SCO_DIR = os.path.join(GAME_DIR, "Modules", "SolidAndShadeWB", "SceneObj")
if not os.path.isdir(SNS_SCO_DIR) or not os.path.isdir(os.path.join(LAB_DIR, "SceneObj")):
    print(f"[SKIP] inject_sns_k6_scenes.py: external donor directory {SNS_SCO_DIR} not present; keeping existing SceneObj/ intact.")
    raise SystemExit(0)
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
# MS_ORIG_DIR imported from _path_config

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_srml_stronghold_props import load_id_map, parse_sco, write_sco

# Mapping: dst_lab_scn_id -> src_sns_scn_id
SCO_DEPLOY_MAP = {
    # === Town 19 (The Unknown / 韦尔, SnS 1.011 native K6 capital) ===
    "town_19_center": "town_19_center",
    "town_19_castle": "town_19_castle",
    "town_19_tavern": "town_19_tavern",
    "town_19_store":  "town_19_store",
    "town_19_arena":  "town_19_arena",
    "town_19_prison": "town_19_prison",
    "town_19_walls":  "town_19_walls",
    "town_19_alley":  "town_19_alley",

    # === Town 21 (kept as Scene Viewer alias for The Unknown) ===
    "town_21_center": "town_19_center",
    "town_21_castle": "town_19_castle",
    "town_21_tavern": "town_19_tavern",
    "town_21_store":  "town_19_store",
    "town_21_arena":  "town_19_arena",
    "town_21_prison": "town_19_prison",
    "town_21_walls":  "town_19_walls",
    "town_21_alley":  "town_19_alley",

    # === Town 20 (Durquba -> Old Zendar / 老禅达) ===
    "town_20_center": "zendar_center",
    "town_20_castle": "zendar_reliquary",
    "town_20_tavern": "the_happy_boar",
    "town_20_store":  "zendar_merchant",
    "town_20_arena":  "zendar_arena",
    "town_20_prison": "town_19_prison",
    "town_20_walls":  "town_19_walls",
    "town_20_alley":  "zendar_center",

    # === Town 22 (Bariyye -> Four Ways Inn / 四路客栈遗址) ===
    "town_22_center": "four_ways_inn",
    "town_22_castle": "four_ways_inn_cellar",
    "town_22_tavern": "museum",
    "town_22_store":  "town_19_store",
    "town_22_arena":  "town_19_arena",
    "town_22_prison": "cretanlabyrinth",
    "town_22_walls":  "town_19_walls",
    "town_22_alley":  "four_ways_inn",

    # === 6 K6 Castles (exterior + interior) ===
    "castle_41_exterior": "barter_town",
    "castle_41_interior": "barter_town_cellar",
    "castle_42_exterior": "ivory_temple",
    "castle_42_interior": "town_14_reliquary_nikola",
    "castle_43_exterior": "sherwood",
    "castle_43_interior": "village_4_mansion",
    "castle_44_exterior": "sherwood2",
    "castle_44_interior": "town_6_catacombs",
    "castle_45_exterior": "homestead",
    "castle_45_interior": "interior_homestead",
    "castle_46_exterior": "salt_mine",
    "castle_46_interior": "salt_cave",

    # === 4 K6 Villages ===
    "village_91": "greenmeteorite",
    "village_92": "fallenantihero",
    "village_93": "village_4_usherwood",
    "village_94": "village_67_cave",

    # === 5 Pure Otherworld / Special-Trigger Scenes (Lab Scene Viewer Category 6) ===
    "sns_necropolis_fates": "necropolis_fates",
    "sns_nightmarerealm":   "nightmarerealm",
    "sns_fairyrealm":       "fairyrealm",
    "sns_whalebelly":       "whalebelly",
    "sns_museum":           "museum",

    # === M5: Direct SnS Quest, Hidden-Site & Classic-Location Scenes (27 SnS-only + 6 classic SnS) ===
    "town_6_catacombs":         "town_6_catacombs",
    "town_9_basement":          "town_9_basement",
    "town_14_reliquary":        "town_14_reliquary",
    "town_14_reliquary_nikola": "town_14_reliquary_nikola",
    "village_67_cave":          "village_67_cave",
    "salt_cave":                "salt_cave",
    "zendar_reliquary":         "zendar_reliquary",
    "village_43_tomb":          "village_43_tomb",
    "necropolis_fates":         "necropolis_fates",
    "museum":                   "museum",
    "cretanlabyrinth":          "cretanlabyrinth",
    "nightmarerealm":           "nightmarerealm",
    "whalebelly":               "whalebelly",
    "greenmeteorite":           "greenmeteorite",
    "four_ways_inn_cellar":     "four_ways_inn_cellar",
    "fairyrealm":               "fairyrealm",
    "sherwood":                 "sherwood",
    "sherwood2":                "sherwood2",
    "village_4_usherwood":      "village_4_usherwood",
    "village_4_mansion":        "village_4_mansion",
    "barter_town":              "barter_town",
    "barter_town_cellar":       "barter_town_cellar",
    "fallenantihero":           "fallenantihero",
    "heartbearer_tomb":         "heartbearer_tomb",
    "homestead":                "homestead",
    "interior_homestead":       "interior_homestead",
    "ivory_temple":             "ivory_temple",
    "zendar_center":            "zendar_center",
    "the_happy_boar":           "the_happy_boar",
    "zendar_merchant":          "zendar_merchant",
    "zendar_arena":             "zendar_arena",
    "four_ways_inn":            "four_ways_inn",
    "salt_mine":                "salt_mine",
}


def load_idx_to_name(path):
    idx2name = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                idx2name[int(m.group(2))] = m.group(1)
    return idx2name


def main():
    lab_props_exact, lab_props_lower = load_id_map(os.path.join(LAB_DIR, "module_system", "ID_scene_props.py"))
    lab_items_exact, lab_items_lower = load_id_map(os.path.join(LAB_DIR, "module_system", "ID_items.py"))

    orig_props_path = os.path.join(MS_ORIG_DIR, "ID_scene_props.py")
    orig_items_path = os.path.join(MS_ORIG_DIR, "ID_items.py")
    if not os.path.isfile(orig_props_path) or not os.path.isfile(orig_items_path):
        bundled_dir = os.path.join(LAB_DIR, "tools", "baseline_sns_id")
        orig_props_path = os.path.join(bundled_dir, "ID_scene_props.py")
        orig_items_path = os.path.join(bundled_dir, "ID_items.py")
    sns_prop_idx2name = load_idx_to_name(orig_props_path)
    sns_item_idx2name = load_idx_to_name(orig_items_path)

    done = 0
    props_remapped = 0
    items_remapped = 0

    for dst_id, src_id in SCO_DEPLOY_MAP.items():
        src_path = os.path.join(SNS_SCO_DIR, f"scn_{src_id}.sco")
        dst_path = os.path.join(LAB_SCO_DIR, f"scn_{dst_id}.sco")
        assert os.path.isfile(src_path), f"Missing SnS .sco: {src_path}"

        magic, ver, _, objs, tail = parse_sco(src_path)
        for obj in objs:
            ot, sid, _, sname, _, _, _ = obj
            if ot == 0:
                # Try sname first, then fallback to MS_ORIG ID_scene_props[sid]
                cand = sname if sname.lower().startswith("spr_") else ("spr_" + sname)
                hit = lab_props_lower.get(cand.lower())
                if not hit:
                    orig_nm = sns_prop_idx2name.get(sid, "")
                    hit = lab_props_lower.get(orig_nm.lower())
                if not hit:
                    raise KeyError(f"scn_{src_id}.sco: unmapped SnS scene prop sname={sname!r} sid={sid}")
                obj[1] = hit[1]
                obj[3] = hit[0] if (ver > 3 and sname.lower().startswith("spr_")) else hit[0][4:]
                props_remapped += 1
            elif ot == 2:
                cand = sname if sname.lower().startswith("itm_") else ("itm_" + sname)
                hit = lab_items_lower.get(cand.lower())
                if not hit:
                    orig_nm = sns_item_idx2name.get(sid, "")
                    hit = lab_items_lower.get(orig_nm.lower())
                if not hit:
                    raise KeyError(f"scn_{src_id}.sco: unmapped SnS item sname={sname!r} sid={sid}")
                obj[1] = hit[1]
                obj[3] = hit[0] if sname.lower().startswith("itm_") else hit[0][4:]
                items_remapped += 1

        # Ensure Scene Viewer scenes (and any scene missing EP 0) have a valid EP 0
        has_ep0 = any(o[0] == 1 and o[4] == 0 for o in objs)
        if not has_ep0:
            eps = [o for o in objs if o[0] == 1]
            if eps:
                ep_tpl = eps[0]
                objs.append([1, 0, ep_tpl[2], ep_tpl[3], 0, ep_tpl[5], ep_tpl[6]])

        write_sco(dst_path, magic, ver, objs, tail)
        done += 1

    print(
        f"Injected {done} SolidAndShadeWB K6 & Otherworld .sco scenes "
        f"({props_remapped} props, {items_remapped} items remapped)."
    )


if __name__ == "__main__":
    main()
