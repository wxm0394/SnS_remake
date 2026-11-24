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
