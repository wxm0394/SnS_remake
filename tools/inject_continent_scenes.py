#!/usr/bin/env python3
"""
Deploy & remap ALL Continent City & Fortress Scenes (Stage A + Stage B + Stage C = 163 .sco):
  Stage A (12 .sco, from SceneObj_Archive/):
    - Tulga (archived town_10_*) -> Reyvadin (town_8_*), 8 sub-scenes
    - Curaw (archived town_11_center) -> Meltzer Salt Mine (salt_mine + castle_46_exterior):
        keep ONLY shop passage (v2=5 at 346.3, 244.3, 7.5), remap to v2=2 (entering original SnS salt_cave),
        move EP 3 right outside shop entrance, add smoke props (spr_salt_mine_shop_smoke,
        spr_battle_field_smoke, spr_city_smoke) at shop entrance.
    - Old Yalen (archived town_15_center) -> Old Zendar (zendar_center + town_20_center):
        keep Yalen architecture/EPs (move far-outskirts EP 8 onto central plaza),
        keep passages v2 in {2, 5} for zendar_center (and full town passages for town_20_center),
        transplant all SnS quest/occult props (spr_bloodfountain, spr_katrina, spr_thirteen,
        spr_container_chest_c, spr_light_red, spr_fire_big, spr_battle_field_smoke, spr_skeleton_a)
        + pickup item (itm_book_necronomicon) onto Yalen's central plaza around EP 3 (508.5, 498.4, 1.5),
        and place spr_tavern_sign at the v2=2 Happy Boar doorway.
  Stage B (32 .sco, from 1866_for_Warband-master):
    - 4 K3 Western cities (town_10, town_14, town_17, town_18) preserving EP 50..63 co-located Saloon.
  Stage C (119 .sco, from Civil War in Russia + Brave New World):
    - town_13 Rivacheg <- RCW Gulyay-Pole (8 .sco)
    - town_5 Jelkala <- BNW Bordeaux, town_15 Yalen <- BNW Frankfurt, town_3 Veluca <- BNW Vienna (24 .sco)
    - 29 BNW Castles (87 .sco, City->Castle downgrade keeping exterior/interior/prison only)

Runs at the VERY END of build.sh so it always wins cleanly over earlier WSC/SRML/BW/SnS injectors.
"""

import json
import math
import os
import shutil
import struct
import sys

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, MS_ORIG_DIR, LAB_DIR, GAME_DIR
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive")
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "continent_scenes_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
ID_ITEMS_PATH = os.path.join(LAB_DIR, "module_system", "ID_items.py")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_wsc_stronghold_props import load_id_map, parse_sco, write_sco, make_sco_prop


def get_origin(em):
    return struct.unpack_from("<3f", em, 40)


def set_origin(em, x, y, z):
    return em[:40] + struct.pack("<3f", x, y, z)


def make_sco_ep(ep_no, x, y, z, yaw_deg=0.0):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    em = struct.pack("<I12f", 0, ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, x, y, z)
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, em, "", ep_no, 0, sc]


def make_sco_passage(v1, v2, x, y, z, sx=2.0, sy=2.0, sz=2.0):
    em = struct.pack("<I12f", 0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, x, y, z)
    sc = struct.pack("<3f", sx, sy, sz)
    return [5, 0, em, "", v1, v2, sc]


def fix_castle_2_spawns_and_passages():
    """
    Fix old Asugan (BNW town_27_walls/castle/prison -> now castle_2 Malayurg) spawns & passages:
      - town_27_walls lacked EP 1 (castle_inspect courtyard spawn), EP 2/7/23/24, and keep/prison
        passages, causing Warband to spawn the player inside the outer wall at (0,0,z).
      - town_27_castle & town_27_prison had exit passages pointing to v2=3 (town_center) instead of
        v2=8 (castle_inspect).
    """
    ext_path = os.path.join(LAB_SCO_DIR, "scn_castle_2_exterior.sco")
    if os.path.isfile(ext_path):
        magic, ver, _, objs, tail = parse_sco(ext_path)
        existing_eps = {obj[4] for obj in objs if obj[0] == 1}
        existing_passages = {obj[5] for obj in objs if obj[0] == 5}
        added_eps = []
        # Ground-verified open coordinates cross-checked against BNW town_27_center & castle_30_topdown:
        ep_specs = [
            (1,  89.53,  98.50,  0.40,   0.0),  # Courtyard player spawn (10m clear of nearest house)
            (2,  90.26, 162.53, 30.51, -90.0),  # Return from keep (outside spr_castle_g_square_keep_a)
            (7,  47.22, 163.55, 16.85,  90.0),  # Return from prison (outside spr_door_a)
            (23, 79.89, 155.76, 32.80,   0.0),  # Castle guard on upper citadel terrace
            (24, 53.97, 164.18, 21.54,   0.0),  # Prison guard beside northwest compound
        ]
        for ep_no, x, y, z, yaw in ep_specs:
            if ep_no not in existing_eps:
                objs.append(make_sco_ep(ep_no, x, y, z, yaw_deg=yaw))
                added_eps.append(ep_no)
        added_passages = []
        passage_specs = [
            (0, 2, 91.50, 162.50, 31.20),  # Keep doorway -> town_castle (v2=2)
            (0, 7, 39.40, 164.70, 18.20),  # Prison doorway -> town_dungeon (v2=7)
        ]
        for v1, v2, x, y, z in passage_specs:
            if v2 not in existing_passages:
                objs.append(make_sco_passage(v1, v2, x, y, z))
                added_passages.append(v2)
        if added_eps or added_passages:
            write_sco(ext_path, magic, ver, objs, tail)
            print(f"  [PostFix] castle_2_exterior (old Asugan): injected EPs {added_eps} & passages v2={added_passages}")

    for suf in ("interior", "prison"):
        p = os.path.join(LAB_SCO_DIR, f"scn_castle_2_{suf}.sco")
        if not os.path.isfile(p):
            continue
        magic, ver, _, objs, tail = parse_sco(p)
        fixed = 0
        for obj in objs:
            if obj[0] == 5 and obj[5] == 3:
                obj[5] = 8  # Remap town_center (3) -> castle_inspect courtyard (8)
                fixed += 1
        if fixed:
            write_sco(p, magic, ver, objs, tail)
            print(f"  [PostFix] castle_2_{suf}: remapped {fixed} exit passage(s) v2=3 -> v2=8 (castle_inspect)")


def deploy_stage_a(stage_a, props_lower, items_lower):
    count = 0

    # --- A1: Tulga (archived town_10_*) -> Reyvadin (town_8_*) ---
    for dst_scn, src_scn in stage_a["tulga_to_reyvadin"]:
        src = os.path.join(ARCHIVE_DIR, f"scn_{src_scn}.sco")
        dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
        assert os.path.isfile(src), f"Missing archived {src}"
        shutil.copy2(src, dst)
        count += 1
    print(f"  [Stage A1] Tulga -> Reyvadin: copied {len(stage_a['tulga_to_reyvadin'])} .sco files")

    # --- A2: Curaw (archived town_11_center) -> Salt Mine (salt_mine + castle_46_exterior) ---
    curaw_src = os.path.join(ARCHIVE_DIR, "scn_town_11_center.sco")
    assert os.path.isfile(curaw_src), f"Missing archived {curaw_src}"
    magic, ver, _, objs, tail = parse_sco(curaw_src)

    shop_xyz = (346.3, 244.3, 7.5)
    salt_objs = []
    shop_passage_found = False
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 5:
            # Keep ONLY Curaw's shop entrance passage (v2==5) and remap to v2=2 (entering SnS salt_cave)
            if v2 == 5 and not shop_passage_found:
                shop_xyz = get_origin(em)
                salt_objs.append([ot, sid, em, sname, 0, 2, sc])
                shop_passage_found = True
            continue
        elif ot == 1 and v1 == 3:
            # Move EP 3 right outside the smoking shop entrance so exiting salt_cave returns here cleanly
            new_em = set_origin(em, 351.2, 245.5, 5.6)
            salt_objs.append([ot, sid, new_em, sname, v1, v2, sc])
            continue
        salt_objs.append(obj)

    assert shop_passage_found, "Curaw shop passage (v2=5) not found in archived scn_town_11_center.sco!"

    sx, sy, sz = shop_xyz
    smoke_specs = [
        ("spr_salt_mine_shop_smoke", sx, sy, sz - 0.8),
        ("spr_battle_field_smoke",   sx + 1.2, sy + 0.5, sz - 1.2),
        ("spr_city_smoke",           sx - 0.8, sy - 0.6, sz - 0.5),
    ]
    for pname, px, py, pz in smoke_specs:
        hit = props_lower.get(pname.lower())
        assert hit is not None, f"Missing Salt Mine smoke prop {pname} in ID_scene_props.py"
        salt_objs.append(make_sco_prop(hit[0], hit[1], px, py, pz, yaw_deg=0.0))

    for dst_scn in stage_a["curaw_to_salt_mine"]:
        dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
        write_sco(dst, magic, ver, salt_objs, tail)
        count += 1
    print(
        f"  [Stage A2] Curaw -> Salt Mine ({', '.join(stage_a['curaw_to_salt_mine'])}): "
        f"shop passage v2=5->2 at ({sx:.1f},{sy:.1f},{sz:.1f}) + 3 smoke props"
    )

    # --- A3: Old Yalen (archived town_15_center) -> Old Zendar (zendar_center + town_20_center) ---
    yalen_src = os.path.join(ARCHIVE_DIR, "scn_town_15_center.sco")
    zendar_src = os.path.join(ARCHIVE_DIR, "scn_zendar_center.sco")
    assert os.path.isfile(yalen_src), f"Missing archived {yalen_src}"
    assert os.path.isfile(zendar_src), f"Missing archived {zendar_src}"

    ymagic, yver, _, yobjs, ytail = parse_sco(yalen_src)
    _, _, _, zobjs, _ = parse_sco(zendar_src)

    # Extract all SnS quest/occult props + pickup item from original Zendar
    sns_occult_names = {
        "spr_bloodfountain",
        "spr_katrina",
        "spr_thirteen",
        "spr_container_chest_c",
        "spr_light_red",
        "spr_fire_big",
        "spr_battle_field_smoke",
        "spr_skeleton_a",
    }
    # Anchor: Zendar bloodfountain/EP5 plaza (52.2, 52.3, ground Z=2.2) -> Yalen EP 3 plaza (508.5, 498.4, ground Z=1.5)
    dx = 508.5 - 52.2
    dy = 498.4 - 52.3
    dz = 1.5 - 2.2

    transplanted = []
    tavern_sign_obj = None
    for obj in zobjs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 0 and sname.lower() == "spr_tavern_sign":
            tavern_sign_obj = obj
            continue
        if ot == 0 and sname.lower() in sns_occult_names:
            hit = props_lower.get(sname.lower())
            assert hit is not None, f"Missing Zendar prop {sname} in ID_scene_props.py"
            ox, oy, oz = get_origin(em)
            nx, ny = ox + dx, oy + dy
            # Keep giant looming spr_katrina high, ground-clamp plaza props onto Yalen's Z=1.5 terrace
            if sname.lower() == "spr_katrina":
                nz = oz + dz
            elif sname.lower() == "spr_container_chest_c":
                nz = 1.50
            elif sname.lower() == "spr_thirteen" and oy > 65.0:
                nz = 2.40
            else:
                nz = max(oz + dz, 1.50)
            transplanted.append([0, hit[1], set_origin(em, nx, ny, nz), hit[0], v1, v2, sc])
        elif ot == 2:
            # Pickup item (itm_book_necronomicon)
            hit = items_lower.get(sname.lower())
            assert hit is not None, f"Missing Zendar item {sname} in ID_items.py"
            ox, oy, oz = get_origin(em)
            nx, ny, nz = ox + dx, oy + dy, max(oz + dz, 2.20)
            transplanted.append([2, hit[1], set_origin(em, nx, ny, nz), hit[0], v1, v2, sc])

    # Place Zendar tavern sign over Yalen's Happy Boar (v2=2) passage at (454.9, 495.0, 7.6)
    if tavern_sign_obj is not None:
        hit = props_lower["spr_tavern_sign"]
        transplanted.append(make_sco_prop(hit[0], hit[1], 454.9, 495.0, 7.6, yaw_deg=0.0))

    for dst_scn in stage_a["yalen_to_zendar"]:
        is_classic_zendar = (dst_scn == "zendar_center")
        out_objs = []
        for obj in yobjs:
            ot, sid, em, sname, v1, v2, sc = obj
            if ot == 5 and is_classic_zendar and v2 not in (2, 5):
                # Classic mnu_zendar only uses v2=2 (Happy Boar) & v2=5 (Merchant);
                # town_20_center (mnu_town) keeps all town passages (2,4,5,6,7).
                continue
            if ot == 1 and v1 == 8:
                # Pull outskirts EP 8 (780.3, 557.0) onto central plaza beside Blood Fountain
                out_objs.append([ot, sid, set_origin(em, 504.0, 502.0, 1.5), sname, v1, v2, sc])
                continue
            out_objs.append(obj)
        out_objs.extend(transplanted)
        dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
        write_sco(dst, ymagic, yver, out_objs, ytail)
        count += 1

    print(
        f"  [Stage A3] Old Yalen -> Old Zendar ({', '.join(stage_a['yalen_to_zendar'])}): "
        f"transplanted {len(transplanted)} SnS quest/occult props+items onto plaza (508.5, 498.4, 1.5)"
    )

    # --- A4: Archived Sungetche (castle_7_*) -> Dramug (castle_37_*) ---
    if "sungetche_to_dramug" in stage_a:
        for dst_scn, src_scn in stage_a["sungetche_to_dramug"]:
            src = os.path.join(ARCHIVE_DIR, f"scn_{src_scn}.sco")
            dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
            assert os.path.isfile(src), f"Missing archived {src}"
            magic, ver, _, objs, tail = parse_sco(src)
            for obj in objs:
                ot, sid, _, sname, _, _, _ = obj
                if ot == 0 and sname:
                    norm = sname if sname.lower().startswith("spr_") else ("spr_" + sname)
                    hit = props_lower.get(norm.lower())
                    if hit:
                        obj[1] = hit[1]
                        obj[3] = hit[0] if ver > 3 else (hit[0][4:] if hit[0].startswith("spr_") else hit[0])
                elif ot == 2 and sname:
                    norm = sname if sname.lower().startswith("itm_") else ("itm_" + sname)
                    hit = items_lower.get(norm.lower())
                    if hit:
                        obj[1] = hit[1]
                        obj[3] = hit[0] if ver > 3 else (hit[0][4:] if hit[0].startswith("itm_") else hit[0])
            write_sco(dst, magic, ver, objs, tail)
            count += 1
        print(f"  [Stage A4] Sungetche (castle_7) -> Dramug (castle_37): deployed {len(stage_a['sungetche_to_dramug'])} .sco files")

    return count


def deploy_pack(pack_name, pack, props_lower, items_lower):
    raw_src_dir = pack["source_dir"]
    mod_basename = os.path.basename(raw_src_dir.rstrip("/"))
    cand_dir = os.path.join(GAME_DIR, "Modules", mod_basename)
    resolved_src_dir = cand_dir if os.path.isdir(cand_dir) else raw_src_dir
    src_sco_dir = os.path.join(resolved_src_dir, "SceneObj")
    if not os.path.isdir(src_sco_dir):
        print(f"  [SKIP] [{pack_name}] external donor directory {src_sco_dir} not present; keeping existing SceneObj/ intact.")
        return 0
    prop_map = pack["prop_map"]
    item_map = pack["item_map"]
    sco_pairs = pack["sco_pairs"]

    props_remapped = 0
    items_remapped = 0
    done = 0

    for dst_scn, src_scn in sco_pairs:
        src = os.path.join(src_sco_dir, f"scn_{src_scn}.sco")
        dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
        assert os.path.isfile(src), f"[{pack_name}] Missing source .sco: {src}"
        magic, ver, _, objs, tail = parse_sco(src)

        out_objs = []
        for obj in objs:
            ot, sid, em, sname, v1, v2, sc = obj
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                key = f"{norm.lower()}@{sid}"
                if key not in prop_map:
                    raise KeyError(f"[{pack_name}] {src_scn}: unmapped prop {key!r}")
                target_name = prop_map[key]
                hit = props_lower.get(target_name.lower())
                if not hit:
                    raise KeyError(f"[{pack_name}] {src_scn}: {target_name!r} missing from ID_scene_props.py")
                obj[1] = hit[1]
                obj[3] = hit[0] if ver > 3 else (hit[0][4:] if hit[0].startswith("spr_") else hit[0])
                props_remapped += 1
            elif ot == 2:
                key = f"{sname.lower()}@{sid}"
                if key not in item_map:
                    raise KeyError(f"[{pack_name}] {src_scn}: unmapped item {key!r}")
                target_item = item_map[key]
                hit = items_lower.get(target_item.lower())
                if not hit:
                    raise KeyError(f"[{pack_name}] {src_scn}: {target_item!r} missing from ID_items.py")
                obj[1] = hit[1]
                obj[3] = hit[0] if ver > 3 else (hit[0][4:] if hit[0].startswith("itm_") else hit[0])
                items_remapped += 1
            out_objs.append(obj)

        write_sco(dst, magic, ver, out_objs, tail)
        done += 1

    print(
        f"  [{pack_name}] deployed {done} .sco files "
        f"({props_remapped} props, {items_remapped} items remapped)"
    )
    return done


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print(f"[SKIP] inject_continent_scenes.py: {LAB_SCO_DIR} not present; skipping.")
        return
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    _, props_lower = load_id_map(ID_PROPS_PATH)
    _, items_lower = load_id_map(ID_ITEMS_PATH)

    total = 0
    total += deploy_stage_a(manifest["stage_a"], props_lower, items_lower)
    for pack_name, pack in manifest["packs"].items():
        total += deploy_pack(pack_name, pack, props_lower, items_lower)
    fix_castle_2_spawns_and_passages()

    print(f"Continent scenes deployment complete: {total} .sco files written cleanly.")


if __name__ == "__main__":
    main()
