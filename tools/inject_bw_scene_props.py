#!/usr/bin/env python3
"""
Deploy & remap all 14 Barbed Wire P1 showcase scenes (`scn_bw_*.sco`) into SnS_remake.

For each of the 14 target BW scenes in `bw_strongholds_manifest.json`:
  - Remaps every otype==0 prop (via `prop_map`) -> sets BOTH sub_id & sname to Lab ID.
  - Remaps every otype==2 item (via `item_map`) -> sets BOTH sub_id & sname to Lab ID.
  - Preserves every otype==1 entry point, otype==4 flora, otype==5/6 passage, transform matrix,
    var1/var2, scale, and trailing terrain/AI mesh byte-for-byte from Barbed Wire.
"""

import json
import os
import re
import struct

GAME_DIR = os.environ.get("SNS_GAME_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LAB_DIR = os.environ.get("SNS_LAB_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BW_DIR = os.path.join(GAME_DIR, "Modules", "Barbed Wire")
_DONOR_CHECK_BW_SCO_DIR = True
BW_SCO_DIR = os.path.join(BW_DIR, "SceneObj")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "bw_strongholds_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
ID_ITEMS_PATH = os.path.join(LAB_DIR, "module_system", "ID_items.py")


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
    if not os.path.isdir(BW_SCO_DIR) or not os.path.isdir(os.path.join(LAB_DIR, "SceneObj")):
        print(f"[SKIP] inject_bw_scene_props.py: external donor directory {BW_SCO_DIR} not present; keeping existing SceneObj/ intact.")
        return
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    scenes = manifest["scenes"]
    prop_map = manifest["prop_map"]
    item_map = manifest["item_map"]

    _, props_lower = load_id_map(ID_PROPS_PATH)
    _, items_lower = load_id_map(ID_ITEMS_PATH)

    bw_done = 0
    bw_props_remapped = 0
    bw_items_remapped = 0

    for sinfo in scenes:
        dst_scn = sinfo["dst_scn"]
        src_scn = sinfo["src_scn"]
        src_path = os.path.join(BW_SCO_DIR, f"{src_scn}.sco")
        dst_path = os.path.join(LAB_SCO_DIR, f"{dst_scn}.sco")
        assert os.path.isfile(src_path), f"Missing source BW .sco: {src_path}"

        magic, ver, _, objs, tail = parse_sco(src_path)
        for obj in objs:
            ot, sid, _, sname, _, _, _ = obj
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                key = f"{norm.lower()}@{sid}"
                target_spr = prop_map.get(key)
                if not target_spr:
                    raise KeyError(f"Unmapped BW prop key {key!r} in {src_path}")
                if target_spr.lower() not in props_lower:
                    raise KeyError(f"Target Lab prop {target_spr!r} missing from ID_scene_props.py")
                canon_name, canon_idx = props_lower[target_spr.lower()]
                obj[1] = canon_idx
                obj[3] = canon_name if ver > 3 else canon_name[4:]
                bw_props_remapped += 1
            elif ot == 2:
                key = f"{sname.lower()}@{sid}"
                target_itm = item_map.get(key, "itm_no_item")
                if target_itm.lower() not in items_lower:
                    raise KeyError(f"Target Lab item {target_itm!r} missing from ID_items.py")
                canon_name, canon_idx = items_lower[target_itm.lower()]
                obj[1] = canon_idx
                obj[3] = canon_name
                bw_items_remapped += 1

        if not any(o[0] == 1 and o[4] == 0 for o in objs):
            ep1 = next((o for o in objs if o[0] == 1 and o[4] == 1), None)
            if ep1 is not None:
                objs.append([1, 0, ep1[2], ep1[3], 0, ep1[5], ep1[6]])

        write_sco(dst_path, magic, ver, objs, tail)
        bw_done += 1

    print(
        f"Deployed & remapped {bw_done} Barbed Wire P1 showcase .sco files "
        f"({bw_props_remapped} props, {bw_items_remapped} scene items)."
    )


if __name__ == "__main__":
    main()
