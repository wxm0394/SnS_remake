#!/usr/bin/env python3
"""
Deploy & remap all 13 WSC_mistletoe towns (104 .sco files across 8 sub-scenes each) into SnS_Gothic_Lab.

Strictly excludes town_4 (Lasalle / 拉萨尔, SRML town_15) and town_19 (Shariz / 沙瑞兹).
For each of the 104 target WSC town_{src}_{center,castle,tavern,store,arena,prison,walls,alley}.sco files:
  - Remaps every otype==0 prop (via wsc_strongholds_manifest.json prop_map) -> sets BOTH sub_id & sname to Lab ID.
  - Remaps every otype==2 item (via wsc_strongholds_manifest.json item_map) -> sets BOTH sub_id & sname to Lab ID.
  - Preserves every otype==1 entry point, otype==4 flora, otype==5/6 passage, transform matrix,
    var1/var2, scale, and trailing terrain/AI mesh byte-for-byte from WSC_mistletoe.
"""

import json
import os
import re
import struct

GAME_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game"
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_Gothic_Lab")
WSC_DIR = os.path.join(GAME_DIR, "Modules", "WSC_mistletoe")
WSC_SCO_DIR = os.path.join(WSC_DIR, "SceneObj")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "wsc_strongholds_manifest.json")
K1H_MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "k1_herrerian_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
ID_ITEMS_PATH = os.path.join(LAB_DIR, "module_system", "ID_items.py")

WSC_SUFFIXES = ("center", "castle", "tavern", "store", "arena", "prison", "walls", "alley")


def load_id_map(path):
    exact = {}
    lower = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                name, idx = m.group(1), int(m.group(2))
                exact[name] = idx
                lower[name.lower()] = (name, idx)
    return exact, lower


def parse_sco(path):
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    m = struct.unpack_from("<i", data, pos)[0]
    pos += 4
    if m == -717:
        ver, nobj = struct.unpack_from("<ii", data, pos)
        pos += 8
    else:
        ver, nobj = 0, m
    objs = []
    for _ in range(nobj):
        ot, sid = struct.unpack_from("<ii", data, pos)
        pos += 8
        extra_and_mat = data[pos : pos + 52]
        pos += 52
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        sname = data[pos : pos + slen].decode("latin1", "replace")
        pos += slen
        var1 = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        var2 = 0
        scale = None
        if ver > 1:
            var2 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        if ver > 2:
            scale = data[pos : pos + 12]
            pos += 12
        objs.append([ot, sid, extra_and_mat, sname, var1, var2, scale])
    return m, ver, nobj, objs, data[pos:]


def write_sco(path, magic, ver, objs, tail):
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, extra_and_mat, sname, var1, var2, scale in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(extra_and_mat)
        sb = sname.encode("latin1")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", var1))
        if ver > 1:
            out.extend(struct.pack("<i", var2))
        if ver > 2:
            out.extend(scale if scale is not None else struct.pack("<fff", 1.0, 1.0, 1.0))
    out.extend(tail)
    with open(path, "wb") as f:
        f.write(out)


def make_sco_prop(spr_name, sid, x, y, z, yaw_deg=0.0, sx=1.0, sy=1.0, sz=1.0):
    import math
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    em = struct.pack("<I12f", 0, ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, x, y, z)
    sc = struct.pack("<3f", sx, sy, sz)
    return [0, sid, em, spr_name, 0, 0, sc]


def apply_toledo_landmarks(dst_fn, objs, props_lower):
    """
    Inject Toledo (town_6) monumental landmarks into BOTH town_6_center & town_6_walls:
      - Dead-center Main Axis (X=249.5): Alcazar de Toledo at (249.5, -52.0, 64.7) [spire Z=110.7m, +75.4m above street]
      - Main Axis Grand Ceremonial Stairs at (249.5, -2.5, 43.0) leading directly up to Alcazar terrace
      - West High Plateau: Toledo Cathedral (K1 meaux) at (168.0, -34.0, 54.8) [towers Z=122.0m, +86.7m above street]
      - North Gate parapet: Wrought-Iron Green Cross replacing Warhammer statue_sigmar2
      - Plaza center (town_6_center only): 6.8x6.8m Stone Fire-Stake Platform + spr_fire_big replacing mt_horse_statue
        (fits 100% inside 7.7x9.0m AI-mesh cutout, leaving >= 6.1m clear passage on all 4 sides)
      - Keeps all existing dynamic Lord spr_banner_a intact + adds 2 flanking dynamic Lord banners on Alcazar terrace.
    """
    if dst_fn not in ("scn_town_6_center.sco", "scn_town_6_walls.sco"):
        return objs, 0

    def add_prop(out_list, name, x, y, z, yaw=0.0, sx=1.0, sy=1.0, sz=1.0):
        hit = props_lower.get(name.lower())
        if not hit:
            raise KeyError(f"Toledo landmark prop {name!r} missing from ID_scene_props.py")
        out_list.append(make_sco_prop(hit[0], hit[1], x, y, z, yaw, sx, sy, sz))

    cleaned = []
    removed = 0
    for o in objs:
        if o[0] == 0:
            nm = o[3].lower()
            px, py, pz = struct.unpack_from("<fff", o[2], 40)
            # Remove Warhammer Sigmar statues & temples everywhere in Toledo
            if nm in (
                "spr_k1h_statue_sigmar2",
                "spr_k1h_statue_sigmar",
                "spr_k1h_empire_sigmarite_temple",
                "spr_k1h_empire_church_of_sigmar",
            ):
                removed += 1
                continue
            # Remove far-south background Empire gate/tower silhouettes behind the Alcazar
            if py < -100.0 and nm in ("spr_k1h_empire_altdorf_gate", "spr_k1h_empire_tower", "spr_k1h_empire_watchtower"):
                removed += 1
                continue
            if dst_fn == "scn_town_6_center.sco":
                # Replace central plaza horse statue with Fire-Stake Platform
                if nm == "spr_k1h_mt_horse_statue":
                    removed += 1
                    continue
                # Clear upper-terrace buildings & deco props replaced by Alcazar + Grand Stairs + Cathedral
                if py < 5.0 and pz > 50.0 and nm in (
                    "spr_k1h_whit_late_keep_fake",
                    "spr_k1h_empire_stone_official_building",
                    "spr_k1h_empire_stone_house_5",
                    "spr_k1h_empire_stone_large_house_3",
                    "spr_k1h_empire_fake_building",
                    "spr_empire_stone_stable",
                    "spr_k1h_empire_small_city_gatehouse",
                    "spr_k1h_empire_watchtower",
                    "spr_k1h_door_a",
                    "spr_k1h_empire_deco_a",
                ):
                    removed += 1
                    continue
                # Nudge the 2 plaza guard spawners 1.1m outward so they flank the stone pyre steps cleanly
                if nm == "spr_extra_town_guard_spawner_special" and abs(px - 249.4) < 1.0 and abs(py - 115.3) < 1.0:
                    em = bytearray(o[2])
                    struct.pack_into("<fff", em, 40, px, 114.1, pz)
                    o[2] = bytes(em)
                elif nm == "spr_extra_town_guard_spawner_elite" and abs(px - 249.5) < 1.0 and abs(py - 123.6) < 1.0:
                    em = bytearray(o[2])
                    struct.pack_into("<fff", em, 40, px, 124.7, pz)
                    o[2] = bytes(em)
        cleaned.append(o)

    # Shared skyline landmarks (BOTH town_6_center & town_6_walls!)
    # 1. Alcazar de Toledo centered DEAD ON Main Axis X = 249.5
    add_prop(cleaned, "spr_k1h_toledo_alcazar", 249.5, -52.0, 64.7)
    # 2. Grand Ceremonial Stone Staircase centered on Main Axis X = 249.5 leading straight up to Alcazar
    add_prop(cleaned, "spr_k1h_toledo_grand_stairs", 249.5, -2.5, 43.0)
    # 3. Toledo Cathedral on West High Plateau (29m sky gap from Alcazar, highest skyline peak +86.7m)
    add_prop(cleaned, "spr_k1h_toledo_cathedral", 168.0, -34.0, 54.8)
    # 4. Wrought-Iron Green Cross crowning North Double Gate parapet
    add_prop(cleaned, "spr_k1h_toledo_iron_green_cross", 250.6, 177.5, 136.0)
    # 5. Two dynamic Lord Heraldry banners flanking the Alcazar entrance terrace (updates with town owner!)
    add_prop(cleaned, "spr_banner_a", 231.0, -24.5, 65.0, sx=2.2, sy=2.2, sz=2.2)
    add_prop(cleaned, "spr_banner_a", 268.0, -24.5, 65.0, sx=2.2, sy=2.2, sz=2.2)

    if dst_fn == "scn_town_6_center.sco":
        # 6. Permanent Herrerian Stone Fire-Stake Platform + roaring engine flame at Plaza center
        add_prop(cleaned, "spr_k1h_toledo_pyre", 249.5, 119.3, 35.3)
        add_prop(cleaned, "spr_fire_big", 249.5, 119.3, 37.35, sx=1.35, sy=1.35, sz=1.35)
    elif dst_fn == "scn_town_6_walls.sco":
        # Solid Herrerian terrace masonry substructure beneath Alcazar & Cathedral for siege-field sightlines
        add_prop(cleaned, "spr_k1h_empire_plaza_ground_a", 249.5, -52.0, 35.0, sx=3.0, sy=3.0, sz=3.0)
        add_prop(cleaned, "spr_k1h_empire_plaza_ground_a", 168.0, -34.0, 35.0, sx=2.6, sy=3.0, sz=2.0)

    return cleaned, removed


def main():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    town_map = manifest["town_map"]
    prop_map = manifest["prop_map"]
    item_map = manifest["item_map"]

    assert "4" not in town_map and "19" not in town_map, "town_4 (Lasalle) & town_19 (Shariz) must remain SRML!"

    _, props_lower = load_id_map(ID_PROPS_PATH)
    _, items_lower = load_id_map(ID_ITEMS_PATH)

    k1h_towns = set()
    k1h_prop_remap = {}
    k1h_drop_boxes = {}
    if os.path.isfile(K1H_MANIFEST_PATH):
        with open(K1H_MANIFEST_PATH, "r", encoding="utf-8") as kf:
            k1m = json.load(kf)
        k1h_towns = set(k1m.get("k1_towns", []))
        k1h_prop_remap = {k.lower(): v for k, v in k1m.get("prop_spr_remap", {}).items()}
        k1h_drop_boxes = k1m.get("awning_drop_boxes", {})

    wsc_done = 0
    wsc_props_remapped = 0
    wsc_items_remapped = 0
    k1h_remapped = 0
    k1h_dropped = 0

    for dst_str, tinfo in sorted(town_map.items(), key=lambda kv: int(kv[0])):
        dst_t = int(dst_str)
        src_t = int(tinfo["wsc_town"])
        is_k1 = dst_t in k1h_towns
        for suf in WSC_SUFFIXES:
            src_fn = f"scn_town_{src_t}_{suf}.sco"
            dst_fn = f"scn_town_{dst_t}_{suf}.sco"
            src = os.path.join(WSC_SCO_DIR, src_fn)
            dst = os.path.join(LAB_SCO_DIR, dst_fn)
            magic, ver, _, objs, tail = parse_sco(src)
            drop_rules = k1h_drop_boxes.get(dst_fn, []) if is_k1 else []
            filtered_objs = []
            for obj in objs:
                ot, sid, em, sname, _, _, _ = obj
                if ot == 0:
                    norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                    if not norm.lower().startswith("spr_"):
                        norm = "spr_" + norm
                    key = f"{norm.lower()}@{sid}"
                    if key not in prop_map:
                        raise KeyError(f"{src_fn}: unmapped WSC prop {key!r}")
                    target_name = prop_map[key]
                    if is_k1 and drop_rules:
                        px, py, _pz = struct.unpack_from("<fff", em, 40)
                        if any(
                            target_name.lower() in [p.lower() for p in r["props"]]
                            and r["x"][0] <= px <= r["x"][1]
                            and r["y"][0] <= py <= r["y"][1]
                            for r in drop_rules
                        ):
                            k1h_dropped += 1
                            continue
                    if is_k1 and target_name.lower() in k1h_prop_remap:
                        k1_target = k1h_prop_remap[target_name.lower()]
                        if k1_target.lower() in props_lower:
                            target_name = k1_target
                            k1h_remapped += 1
                    hit = props_lower.get(target_name.lower())
                    if not hit:
                        raise KeyError(f"{src_fn}: {target_name!r} missing from ID_scene_props.py")
                    obj[1] = hit[1]
                    obj[3] = hit[0]
                    wsc_props_remapped += 1
                elif ot == 2:
                    key = f"{sname.lower()}@{sid}"
                    if key not in item_map:
                        raise KeyError(f"{src_fn}: unmapped WSC item {key!r}")
                    target_item = item_map[key]
                    hit = items_lower.get(target_item.lower())
                    if not hit:
                        raise KeyError(f"{src_fn}: {target_item!r} missing from ID_items.py")
                    obj[1] = hit[1]
                    obj[3] = hit[0]
                    wsc_items_remapped += 1
                filtered_objs.append(obj)
            if dst_fn in ("scn_town_6_center.sco", "scn_town_6_walls.sco"):
                filtered_objs, _tol_rm = apply_toledo_landmarks(dst_fn, filtered_objs, props_lower)
                print(f"  [Toledo landmarks -> {dst_fn}] removed {_tol_rm} Sigmar/old props, placed Alcazar + Cathedral + Stairs + Gate Cross" + (" + Plaza Pyre" if "center" in dst_fn else " + Siege Plinths"))
            elif dst_fn in ("scn_town_6_castle.sco", "scn_town_6_arena.sco"):
                before_n = len(filtered_objs)
                filtered_objs = [
                    o for o in filtered_objs
                    if not (o[0] == 0 and o[3].lower() in ("spr_k1h_statue_sigmar", "spr_k1h_statue_sigmar2", "spr_k1h_empire_church_of_sigmar"))
                ]
                if len(filtered_objs) < before_n:
                    print(f"  [Toledo cleanup -> {dst_fn}] removed {before_n - len(filtered_objs)} Sigmar statue/temple remnants")
            write_sco(dst, magic, ver, filtered_objs, tail)
            wsc_done += 1

    print(
        f"Injected {wsc_done} WSC town .sco files across {len(town_map)} towns "
        f"({wsc_props_remapped} props, {wsc_items_remapped} items remapped; "
        f"K1 Herrerian: {k1h_remapped} arch props recolored, {k1h_dropped} main-axis awnings removed; "
        f"town_4 & town_19 untouched)."
    )


if __name__ == "__main__":
    main()
