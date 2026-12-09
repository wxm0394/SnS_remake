#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shared SOP-compliant helpers for the 4 K1 Collegium Town scene injectors:
  - Archive original target .sco into SceneObj_Archive/ (never overwrite archive)
  - Remap ot==0 props by sname via SnS_remake's compiled ID_scene_props.py
  - Drop ot==2 items (donor item IDs are invalid in SnS_remake)
  - Preserve ot==1 (EP), ot==5 (Passage), tail (AI mesh + ground paint)
  - Exact Warband v4 SCO transform/scale matrix constructors & position helpers
"""

import math
import os
import shutil
import struct
import sys

from _path_config import LAB_DIR, GAME_DIR

LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_wsc_stronghold_props import load_id_map, parse_sco, write_sco  # noqa: E402


def archive_original(dst_path: str) -> bool:
    """Archive original target .sco once into SceneObj_Archive/ (SOP red line)."""
    if not os.path.isfile(dst_path):
        return False
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    base = os.path.basename(dst_path)
    arch = os.path.join(ARCHIVE_DIR, base)
    if not os.path.isfile(arch):
        shutil.copy2(dst_path, arch)
        print(f"  [Archive] {base} -> SceneObj_Archive/{base}")
        return True
    return False


def get_pos(obj) -> tuple:
    return struct.unpack_from("<3f", obj[2], 40)


def set_pos(obj, x: float, y: float, z: float):
    em = bytearray(obj[2])
    struct.pack_into("<3f", em, 40, float(x), float(y), float(z))
    obj[2] = bytes(em)


def shift_pos(obj, dx: float, dy: float, dz: float):
    x, y, z = get_pos(obj)
    set_pos(obj, x + dx, y + dy, z + dz)


def get_scale(obj) -> tuple:
    if obj[6] and len(obj[6]) == 12:
        return struct.unpack_from("<3f", obj[6], 0)
    return (1.0, 1.0, 1.0)


def set_scale(obj, sx: float, sy: float, sz: float):
    obj[6] = struct.pack("<3f", float(sx), float(sy), float(sz))


def make_prop_obj(
    props_lower: dict,
    spr_name: str,
    x: float,
    y: float,
    z: float,
    yaw_deg: float = 0.0,
    scale=(1.0, 1.0, 1.0),
    ver: int = 4,
    meta: int = 0,
):
    """Build a valid Warband v4 SCO ot==0 prop record."""
    norm = spr_name if spr_name.lower().startswith("spr_") else ("spr_" + spr_name)
    hit = props_lower.get(norm.lower())
    if not hit:
        raise KeyError(f"make_prop_obj: {norm!r} missing from ID_scene_props.py")
    canon_name, sid = hit
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    em = struct.pack(
        "<I9f3f",
        meta,
        c, -s, 0.0,
        s, c, 0.0,
        0.0, 0.0, 1.0,
        float(x), float(y), float(z),
    )
    sc = struct.pack("<3f", float(scale[0]), float(scale[1]), float(scale[2]))
    stored_name = canon_name if ver > 3 else (canon_name[4:] if canon_name.startswith("spr_") else canon_name)
    return [0, sid, em, stored_name, 0, 0, sc]


def make_ep_obj(ep_no: int, x: float, y: float, z: float, yaw_deg: float = 0.0):
    """Build a valid Warband SCO ot==1 Entry Point record."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    em = struct.pack(
        "<I9f3f",
        0,
        c, -s, 0.0,
        s, c, 0.0,
        0.0, 0.0, 1.0,
        float(x), float(y), float(z),
    )
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, em, "", int(ep_no), 0, sc]


def make_passage_obj(menu_idx: int, x: float, y: float, z: float, yaw_deg: float = 0.0, v1: int = 0):
    """Build a valid Warband SCO ot==5 Passage record (v1 = dest_ep, v2 = menu_item_no)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    em = struct.pack(
        "<I9f3f",
        0,
        c, -s, 0.0,
        s, c, 0.0,
        0.0, 0.0, 1.0,
        float(x), float(y), float(z),
    )
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [5, 0, em, "", int(v1), int(menu_idx), sc]


def ensure_alley_eps(out_objs: list, req_eps=(1, 2, 3, 9)):
    """Ensure ambush alley has all required EPs anchored near EP 0."""
    have = {o[4] for o in out_objs if o[0] == 1}
    ep0 = next((o for o in out_objs if o[0] == 1 and o[4] == 0), None)
    bx, by, bz = get_pos(ep0) if ep0 else (50.0, 50.0, 1.0)
    offsets = {1: (4.0, 2.0), 2: (-4.0, 2.0), 3: (2.0, -4.0), 9: (0.0, 6.0)}
    for eno in req_eps:
        if eno not in have:
            dx, dy = offsets.get(eno, (2.0, 2.0))
            out_objs.append(make_ep_obj(eno, bx + dx, by + dy, bz))


def remap_donor_objs(
    objs: list,
    ver: int,
    props_lower: dict,
    tag: str,
    alias_map: dict = None,
    drop_props: set = None,
):
    """
    Remap all ot==0 props by sname, drop ot==2 items, preserve EP (ot==1) & Passage (ot==5).
    Returns (out_objs, props_remapped, items_dropped).
    """
    alias_lower = {k.lower(): v for k, v in (alias_map or {}).items()}
    drop_lower = {k.lower() for k in (drop_props or set())}
    out_objs = []
    props_remapped = 0
    items_dropped = 0
    for raw_obj in objs:
        obj = list(raw_obj)
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 0:
            norm = sname if sname.lower().startswith("spr_") else ("spr_" + sname)
            nl = norm.lower()
            if nl in drop_lower:
                continue
            if nl in alias_lower:
                norm = alias_lower[nl]
                nl = norm.lower()
            hit = props_lower.get(nl)
            if not hit:
                raise KeyError(
                    f"[{tag}] prop {norm!r} missing from ID_scene_props.py. "
                    f"Run tools/pack_k1_collegium_town_assets.py & build.sh first."
                )
            obj[1] = hit[1]
            obj[3] = hit[0] if ver > 3 else (hit[0][4:] if hit[0].startswith("spr_") else hit[0])
            props_remapped += 1
            out_objs.append(obj)
        elif ot == 2:
            items_dropped += 1
            continue
        else:
            out_objs.append(obj)
    return out_objs, props_remapped, items_dropped


def deploy_direct_pair(
    donor_sco_dir: str,
    dst_scn: str,
    src_scn: str,
    props_lower: dict,
    tag: str,
    post_transform=None,
    alias_map: dict = None,
    drop_props: set = None,
):
    src = os.path.join(donor_sco_dir, f"scn_{src_scn}.sco")
    dst = os.path.join(LAB_SCO_DIR, f"scn_{dst_scn}.sco")
    if not os.path.isfile(src):
        print(f"  [SKIP] {src_scn}: source .sco missing at {src}")
        return 0, 0, 0

    magic, ver, _, objs, tail = parse_sco(src)
    archive_original(dst)
    out_objs, remapped, dropped = remap_donor_objs(
        objs, ver, props_lower, tag=f"{tag}:{src_scn}", alias_map=alias_map, drop_props=drop_props
    )
    if post_transform is not None:
        out_objs, tail = post_transform(dst_scn, out_objs, tail, ver, props_lower)

    write_sco(dst, magic, ver, out_objs, tail)
    return 1, remapped, dropped
