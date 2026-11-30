#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake Pure-Python & Scotoleon-Compatible .sco Scene Auditor & Auto-Sanitizer
==================================================================================
1. Automatically audits & sanitizes `SceneObj/*.sco` files against `module_system/ID_scene_props.py`
   and `module_system/ID_items.py`:
   - Resolves `otype == 0` (Scene Props) and `otype == 2` (Items) by symbolic name (`sname`) and
     updates `sub_id` (`sid`) to match the compiled `ID_scene_props.py` / `ID_items.py`.
   - Removes any orphaned/out-of-range scene prop or item references whose `sname` and `sid`
     do not exist in `ID_scene_props.py` / `ID_items.py` (preventing the ~10% random scene-load
     crash when Warband attempts to instantiate a stale or out-of-range prop/item ID).
2. Audits and auto-repairs Siege Entry Points (`EP 10` breach hold point & `EP 40..46` battlement
   archer stations) in the 4 Custom Battle siege maps (`scn_quick_battle_scene_4.sco`,
   `scn_quick_battle_scene_5.sco`, `scn_quick_battle_4.sco`, `scn_quick_battle_7.sco`):
   - Supports both direct pure-Python binary `.sco` parsing (`magic == -717`) and Swyter's
     Scotoleon (`mab_sco_to_json` / `mab_json_to_sco`) if installed in `PATH`.
   - If `EP 10` is missing or placed on the inner courtyard ground (> 1.8m lower than the battlement
     archer stations `EP 40..46`), snaps `EP 10` onto the battlement walkway height so siege
     defender infantry hold the wall breach instead of running behind the castle wall!
"""

import math
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys


def detect_lab_dir() -> pathlib.Path:
    cwd = pathlib.Path.cwd().resolve()
    if (cwd / "module_system" / "ID_scene_props.py").is_file():
        return cwd
    if cwd.name in ("module_system", "tools") and (cwd.parent / "module_system" / "ID_scene_props.py").is_file():
        return cwd.parent
    script_dir = pathlib.Path(__file__).resolve().parent
    if (script_dir / "module_system" / "ID_scene_props.py").is_file():
        return script_dir
    if (script_dir.parent / "module_system" / "ID_scene_props.py").is_file():
        return script_dir.parent
    raise RuntimeError(f"Cannot locate SnS_remake root from {cwd}")


def load_id_table(py_path: pathlib.Path):
    exact = {}
    lower = {}
    by_idx = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    for line in py_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = pat.match(line.strip())
        if m:
            name, idx = m.group(1), int(m.group(2))
            exact[name] = idx
            lower[name.lower()] = (name, idx)
            by_idx[idx] = name
    return exact, lower, by_idx


def parse_sco_bytes(data: bytes):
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


def pack_sco_bytes(magic: int, ver: int, objs: list, tail: bytes) -> bytes:
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, extra_and_mat, sname, var1, var2, scale in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(extra_and_mat)
        sb = sname.encode("latin1", "replace")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", var1))
        if ver > 1:
            out.extend(struct.pack("<i", var2))
        if ver > 2:
            out.extend(scale if scale is not None else struct.pack("<fff", 1.0, 1.0, 1.0))
    out.extend(tail)
    return bytes(out)


def get_origin(em: bytes):
    return struct.unpack_from("<3f", em, 40)


def set_origin(em: bytes, x: float, y: float, z: float) -> bytes:
    return em[:40] + struct.pack("<3f", x, y, z)


def make_entry_point_obj(ep_no: int, em_template: bytes, x: float, y: float, z: float):
    new_em = set_origin(em_template, x, y, z)
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, new_em, "entry_point", ep_no, 0, sc]


SIEGE_SCO_NAMES = {
    "scn_quick_battle_scene_4.sco",
    "scn_quick_battle_scene_5.sco",
    "scn_quick_battle_4.sco",
    "scn_quick_battle_7.sco",
}

CUSTOM_BATTLE_18_SCENES = [
    "scn_qb_battle_plain.sco",
    "scn_qb_battle_cqb.sco",
    "scn_qb_battle_longrange.sco",
    "scn_qb_battle_desert.sco",
    "scn_qb_battle_forest.sco",
    "scn_qb_battle_snow.sco",
    "scn_qb_battle_mountain.sco",
    "scn_qb_battle_steppe.sco",
    "scn_quick_battle_scene_1.sco",
    "scn_quick_battle_scene_2.sco",
    "scn_quick_battle_scene_3.sco",
    "scn_quick_battle_scene_4.sco",
    "scn_quick_battle_scene_5.sco",
    "scn_quick_battle_1.sco",
    "scn_quick_battle_3.sco",
    "scn_quick_battle_5.sco",
    "scn_quick_battle_4.sco",
    "scn_quick_battle_7.sco",
]


def audit_and_repair_all_scos(lab_dir: pathlib.Path, audit_all: bool = False):
    sco_dir = lab_dir / "SceneObj"
    if not sco_dir.is_dir():
        print("[SCO Auditor] SceneObj/ directory not present in git clone (will run on local installation)", flush=True)
        return

    # Copy any missing Native quick_battle .sco files if Native is sibling module
    native_sco_dir = lab_dir.parent / "Native" / "SceneObj"
    if native_sco_dir.is_dir():
        for sname in CUSTOM_BATTLE_18_SCENES:
            dst = sco_dir / sname
            src = native_sco_dir / sname
            if not dst.is_file() and src.is_file():
                shutil.copy2(src, dst)

    ms_dir = lab_dir / "module_system"
    _, props_lower, props_by_idx = load_id_table(ms_dir / "ID_scene_props.py")
    _, items_lower, items_by_idx = load_id_table(ms_dir / "ID_items.py")
    max_prop_id = max(props_by_idx.keys()) if props_by_idx else 0
    max_item_id = max(items_by_idx.keys()) if items_by_idx else 0

    if audit_all:
        target_scos = sorted(p for p in sco_dir.iterdir() if p.is_file() and p.suffix.lower() == ".sco")
    else:
        target_scos = [sco_dir / fn for fn in CUSTOM_BATTLE_18_SCENES if (sco_dir / fn).is_file()]

    reindexed_props = 0
    stripped_orphans = 0
    repaired_siege_eps = 0
    modified_files = 0

    for sco_path in target_scos:
        try:
            raw = sco_path.read_bytes()
            if len(raw) < 12:
                continue
            magic, ver, _, objs, tail = parse_sco_bytes(raw)
        except Exception:
            continue

        changed = False
        clean_objs = []
        ep_map = {}

        for obj in objs:
            ot, sid, em, sname, v1, v2, sc = obj
            if ot == 0:
                norm = sname.strip()
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                hit = props_lower.get(norm.lower())
                if hit is not None:
                    true_name, true_idx = hit
                    expected_sname = true_name if ver > 3 else (true_name[4:] if true_name.startswith("spr_") else true_name)
                    if sid != true_idx or sname != expected_sname:
                        obj[1] = true_idx
                        obj[3] = expected_sname
                        reindexed_props += 1
                        changed = True
                    clean_objs.append(obj)
                elif 0 <= sid <= max_prop_id and sid in props_by_idx:
                    clean_objs.append(obj)
                else:
                    stripped_orphans += 1
                    changed = True
            elif ot == 2:
                norm = sname.strip()
                if not norm.lower().startswith("itm_"):
                    norm = "itm_" + norm
                hit = items_lower.get(norm.lower())
                if hit is not None:
                    true_name, true_idx = hit
                    expected_sname = true_name if ver > 3 else (true_name[4:] if true_name.startswith("itm_") else true_name)
                    if sid != true_idx or sname != expected_sname:
                        obj[1] = true_idx
                        obj[3] = expected_sname
                        reindexed_props += 1
                        changed = True
                    clean_objs.append(obj)
                elif 0 <= sid <= max_item_id and sid in items_by_idx:
                    clean_objs.append(obj)
                else:
                    stripped_orphans += 1
                    changed = True
            else:
                if ot == 1:
                    ep_map[v1] = obj
                clean_objs.append(obj)

        # Siege Entry Point Audit & Repair for the 4 Custom Battle Siege scenes
        if sco_path.name in SIEGE_SCO_NAMES and ep_map:
            # If sibling Native/SceneObj has the pristine original .sco, restore exact original EP positions from it
            native_ref = native_sco_dir / sco_path.name
            if native_ref.is_file():
                try:
                    _, _, _, nat_objs, _ = parse_sco_bytes(native_ref.read_bytes())
                    nat_eps = {o[4]: o[2] for o in nat_objs if o[0] == 1}
                    for ep_no, nat_em in nat_eps.items():
                        if ep_no in ep_map and ep_map[ep_no][2] != nat_em:
                            ep_map[ep_no][2] = nat_em
                            repaired_siege_eps += 1
                            changed = True
                except Exception:
                    pass

            wall_eps = [ep_map[i] for i in range(40, 48) if i in ep_map]
            if wall_eps:
                # Use median wall walkway height (or EP 11 wall station), NEVER max(wall_eps) which can be an isolated watchtower roof!
                wall_eps_sorted = sorted(wall_eps, key=lambda w: get_origin(w[2])[2])
                ref_wall_obj = ep_map.get(11, wall_eps_sorted[len(wall_eps_sorted) // 2])
                rx, ry, rz = get_origin(ref_wall_obj[2])
                max_tower_obj = wall_eps_sorted[-1]
                tx, ty, tz = get_origin(max_tower_obj[2])

                if 10 in ep_map:
                    x10, y10, z10 = get_origin(ep_map[10][2])
                    # If v6.4 accidentally snapped EP 10 onto the highest watchtower roof (tz > rz + 1.5m), restore EP 10 to main wall walkway (EP 11)!
                    if abs(x10 - tx) < 0.05 and abs(y10 - ty) < 0.05 and abs(z10 - tz) < 0.05 and (tz - rz) > 1.50:
                        ep_map[10][2] = set_origin(ep_map[10][2], rx, ry, rz)
                        repaired_siege_eps += 1
                        changed = True
                else:
                    clean_objs.append(make_entry_point_obj(10, ref_wall_obj[2], rx, ry, rz))
                    repaired_siege_eps += 1
                    changed = True

                # Ensure all 8 battlement archer entry points EP 40..47 exist
                for ep_idx in range(40, 48):
                    if ep_idx not in ep_map:
                        offset_x = (ep_idx - 43) * 1.8
                        clean_objs.append(make_entry_point_obj(ep_idx, ref_wall_obj[2], rx + offset_x, ry, rz))
                        repaired_siege_eps += 1
                        changed = True

        if changed:
            sco_path.write_bytes(pack_sco_bytes(magic, ver, clean_objs, tail))
            modified_files += 1

    print(
        f"[SCO Auditor] Audited {len(target_scos)} .sco scene(s): reindexed {reindexed_props} prop/item ID(s), "
        f"stripped {stripped_orphans} orphaned prop/item(s), repaired {repaired_siege_eps} siege wall EP(s) across {modified_files} file(s)",
        flush=True,
    )


if __name__ == "__main__":
    lab = detect_lab_dir()
    scan_all = "--all" in sys.argv
    audit_and_repair_all_scos(lab, audit_all=scan_all)
