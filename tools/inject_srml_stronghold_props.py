#!/usr/bin/env python3
"""
Deploy & remap all 22 SRML 0.76 RTS NC1.7 towns (138 .sco files) + Lab store/prison .sco files.

For all 138 valid SRML town_1..22_{center,castle,tavern,arena,walls,alley,room}.sco files:
  - Preserves original Lab pre-SRML .sco once as *.orig_pre_srml.
  - Remaps every otype==0 prop (via manifest prop_map) -> sets BOTH sub_id & sname to Lab ID.
  - Remaps every otype==2 item (via manifest item_map) -> sets BOTH sub_id & sname to Lab ID.
  - Preserves every otype==1 entry point, otype==4 flora, otype==5 object, transform matrix,
    var1/var2, scale, and trailing terrain/AI mesh byte-for-byte from SRML.

For Lab's own 22 store + 22 prison .sco files (scn_town_1..22_{store,prison}.sco):
  - Reindexes existing Lab scene_prop & item sub_ids to exact compiled ID_scene_props.py &
    ID_items.py indices (eliminating legacy Native vs Lab sub_id drifts).
"""

import json
import os
import re
import shutil
import struct

GAME_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game"
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_Gothic_Lab")
SRML_DIR = os.path.join(GAME_DIR, "Modules", "SRML 0.76 RTS NC1.7")
SRML_SCO_DIR = os.path.join(SRML_DIR, "SceneObj")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "srml_strongholds_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
ID_ITEMS_PATH = os.path.join(LAB_DIR, "module_system", "ID_items.py")

SRML_SUFFIXES = ("center", "castle", "tavern", "arena", "walls", "alley", "room")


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


def ensure_orig_backup(lab_path):
    bak = lab_path + ".orig_pre_srml"
    if not os.path.exists(bak) and os.path.exists(lab_path):
        shutil.copy2(lab_path, bak)


def main():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    prop_map = manifest["prop_map"]
    item_map = manifest["item_map"]

    props_exact, props_lower = load_id_map(ID_PROPS_PATH)
    items_exact, items_lower = load_id_map(ID_ITEMS_PATH)

    # 1. Transform all 138 SRML town_*.sco scenes + curated showcase extra_scenes
    srml_done = 0
    srml_props_remapped = 0
    srml_items_remapped = 0
    target_scos = []
    for t in range(1, 23):
        for suf in SRML_SUFFIXES:
            fn = f"scn_town_{t}_{suf}.sco"
            if os.path.isfile(os.path.join(SRML_SCO_DIR, fn)):
                target_scos.append(fn)
    seen_targets = set(target_scos)
    for fn in manifest.get("extra_scenes", []):
        if fn not in seen_targets and os.path.isfile(os.path.join(SRML_SCO_DIR, fn)):
            seen_targets.add(fn)
            target_scos.append(fn)

    for fn in target_scos:
        src = os.path.join(SRML_SCO_DIR, fn)
        dst = os.path.join(LAB_SCO_DIR, fn)
        ensure_orig_backup(dst)
        magic, ver, _, objs, tail = parse_sco(src)
        for obj in objs:
            ot, sid, _, sname, _, _, _ = obj
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                key = f"{norm.lower()}@{sid}"
                if key not in prop_map:
                    raise KeyError(f"{fn}: unmapped SRML prop {key!r}")
                target_name = prop_map[key]
                hit = props_lower.get(target_name.lower())
                if not hit:
                    raise KeyError(f"{fn}: {target_name!r} missing from ID_scene_props.py")
                obj[1] = hit[1]
                obj[3] = hit[0]
                srml_props_remapped += 1
            elif ot == 2:
                key = f"{sname.lower()}@{sid}"
                if key not in item_map:
                    raise KeyError(f"{fn}: unmapped SRML item {key!r}")
                target_item = item_map[key]
                hit = items_lower.get(target_item.lower())
                if not hit:
                    raise KeyError(f"{fn}: {target_item!r} missing from ID_items.py")
                obj[1] = hit[1]
                obj[3] = hit[0]
                srml_items_remapped += 1

        # Fix missing/underwater Entry Point 0 in SRML showcase scenes
        if fn == "scn_jing_kong_xuan_chuan.sco":
            # Clone an existing entry point and place EP 0 on the Maijiate fortress deck (93.7, -136.0, 43.0)
            ep_template = next((o for o in objs if o[0] == 1 and o[4] == 28), None)
            if ep_template and not any(o[0] == 1 and o[4] == 0 for o in objs):
                new_extra = bytearray(ep_template[2])
                struct.pack_into("<fff", new_extra, 40, 93.7, -136.0, 43.0)
                objs.append([1, 0, bytes(new_extra), ep_template[3], 0, ep_template[5], ep_template[6]])
        elif fn == "scn_jing_kong_ru_qing.sco":
            # Move underwater EP 0 (0, 0, -5.3) to EP 2's elevated Sea Citadel deck position (64.0, 26.1, 5.2)
            ep2 = next((o for o in objs if o[0] == 1 and o[4] == 2), None)
            for o in objs:
                if o[0] == 1 and o[4] == 0 and ep2 is not None:
                    new_extra = bytearray(ep2[2])
                    struct.pack_into("<fff", new_extra, 40, 64.0, 26.1, 5.2)
                    o[2] = bytes(new_extra)

        write_sco(dst, magic, ver, objs, tail)
        srml_done += 1

    # 2. Reindex Lab store & prison .sco files so sub_id matches Lab ID_scene_props / ID_items
    lab_extra_done = 0
    lab_extra_fixed = 0
    for t in range(1, 23):
        for suf in ("store", "prison"):
            fn = f"scn_town_{t}_{suf}.sco"
            dst = os.path.join(LAB_SCO_DIR, fn)
            bak = dst + ".orig_pre_srml"
            src = bak if os.path.isfile(bak) else dst
            if not os.path.isfile(src):
                continue
            ensure_orig_backup(dst)
            magic, ver, _, objs, tail = parse_sco(src)
            for obj in objs:
                ot, sid, _, sname, _, _, _ = obj
                if ot == 0:
                    norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                    if not norm.lower().startswith("spr_"):
                        norm = "spr_" + norm
                    hit = props_lower.get(norm.lower())
                    if hit:
                        if obj[1] != hit[1] or obj[3] != hit[0]:
                            lab_extra_fixed += 1
                        obj[1] = hit[1]
                        obj[3] = hit[0]
                    elif not (0 <= sid < len(props_exact)):
                        obj[1] = 0
                        obj[3] = "spr_invalid_object"
                        lab_extra_fixed += 1
                elif ot == 2:
                    cand = sname.lower() if sname.lower().startswith("itm_") else ("itm_" + sname.lower())
                    hit = items_lower.get(cand) or items_lower.get(sname.lower())
                    if hit:
                        if obj[1] != hit[1] or obj[3] != hit[0]:
                            lab_extra_fixed += 1
                        obj[1] = hit[1]
                        obj[3] = hit[0]
                    else:
                        obj[1] = 0
                        obj[3] = "itm_no_item"
                        lab_extra_fixed += 1
            write_sco(dst, magic, ver, objs, tail)
            lab_extra_done += 1

    print(
        f"Injected {srml_done} SRML town .sco files "
        f"({srml_props_remapped} props, {srml_items_remapped} items remapped) "
        f"+ synced {lab_extra_done} Lab store/prison .sco files ({lab_extra_fixed} ID fixes)."
    )


if __name__ == "__main__":
    main()
