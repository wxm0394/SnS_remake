#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake 33-Stronghold Overhaul Idempotent Injector (`inject_33_stronghold_overhaul.py`)
==========================================================================================
Migrates and sanitizes all 33 target settlements (2 towns + 31 castles) from 10 donor Mods
+ SceneObj_Archive into SnS_remake.

Supports:
  - `--only castle_14,castle_15`  (per-settlement execution & self-check)
  - `--all` or no args            (full idempotent pipeline run via scene_build_manifest.py)

SOP Compliance:
  - Archives original .sco into SceneObj_Archive/pre_33_overhaul/ once before overwrite.
  - Remaps every ot==0 prop by name into module_system/ID_scene_props.py (0 UNVERIFIED).
  - Drops all cross-mod ot==2 scene items.
  - Preserves ground_paint byte-for-byte; injects/repairs AI Mesh whenever ai_size <= 12.
  - Enforces castle interior/prison exit passages v2=8 (castle_inspect).
  - Strips town-only passages (v2=4,5,6) on downgraded town->castle exteriors (e.g. castle_28).
  - Snaps town_5_center walker EPs (32..39) onto verified AI Mesh vertices.
"""
import argparse
import json
import math
import os
import pathlib
import re
import shutil
import struct
import sys

from _path_config import GAME_DIR, LAB_DIR

MODS_DIR = os.path.join(GAME_DIR, "Modules")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive", "pre_33_overhaul")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
PROP_MAP_PATH = os.path.join(LAB_DIR, "tools", "overhaul_33_prop_map.json")

MOD_DIRS = {
    "archive": os.path.join(LAB_DIR, "SceneObj_Archive"),
    "bnw": os.path.join(MODS_DIR, "Brave New World", "SceneObj"),
    "cwr": os.path.join(MODS_DIR, "Civil War in Russia v0.26 by Newoh", "SceneObj"),
    "srml": os.path.join(MODS_DIR, "SRML 0.76 RTS NC1.7", "SceneObj"),
    "sayazn": os.path.join(MODS_DIR, "Sayazn", "SceneObj"),
    "acw": os.path.join(MODS_DIR, "The American Civil War Mod Revived", "SceneObj"),
    "nwe": os.path.join(MODS_DIR, "Napoleonic Wars Extended", "SceneObj"),
    "bw": os.path.join(MODS_DIR, "Barbed Wire", "SceneObj"),
    "wsc": os.path.join(MODS_DIR, "WSC_mistletoe", "SceneObj"),
    "wov": os.path.join(MODS_DIR, "World of Vasnar", "SceneObj"),
    "108": os.path.join(MODS_DIR, "108 heroes warband v0.984", "SceneObj"),
}

# Each entry: target_party -> list of (dst_scene_id, mod_tag, src_sco_filename, role)
# role in: "town_center", "town_walls", "town_sub", "castle_ext", "castle_ext_from_town_center",
#          "castle_ext_custom_battle", "castle_int", "castle_prison"
OVERHAUL_33_SPECS = {
    # === K1 (9 castles, BNW) ===
    "castle_23": [
        ("castle_23_exterior", "bnw", "scn_castle_104_exterior.sco", "castle_ext"),
        ("castle_23_interior", "bnw", "scn_castle_104_interior.sco", "castle_int"),
        ("castle_23_prison",   "bnw", "scn_castle_104_prison.sco",   "castle_prison"),
    ],
    "castle_27": [
        ("castle_27_exterior", "bnw", "scn_town_30_walls.sco",  "castle_ext"),
        ("castle_27_interior", "bnw", "scn_town_30_castle.sco", "castle_int"),
        ("castle_27_prison",   "bnw", "scn_town_30_prison.sco", "castle_prison"),
    ],
    "castle_24": [
        ("castle_24_exterior", "bnw", "scn_castle_2_exterior.sco", "castle_ext"),
        ("castle_24_interior", "bnw", "scn_castle_2_interior.sco", "castle_int"),
        ("castle_24_prison",   "bnw", "scn_castle_2_prison.sco",   "castle_prison"),
    ],
    "castle_26": [
        ("castle_26_exterior", "bnw", "scn_town_4_walls.sco",  "castle_ext"),
        ("castle_26_interior", "bnw", "scn_town_4_castle.sco", "castle_int"),
        ("castle_26_prison",   "bnw", "scn_town_4_prison.sco", "castle_prison"),
    ],
    "castle_35": [
        ("castle_35_exterior", "bnw", "scn_castle_8_exterior.sco", "castle_ext"),
        ("castle_35_interior", "bnw", "scn_castle_8_interior.sco", "castle_int"),
        ("castle_35_prison",   "bnw", "scn_castle_8_prison.sco",   "castle_prison"),
    ],
    "castle_31": [
        ("castle_31_exterior", "bnw", "scn_town_8_walls.sco",  "castle_ext"),
        ("castle_31_interior", "bnw", "scn_town_8_castle.sco", "castle_int"),
        ("castle_31_prison",   "bnw", "scn_town_8_prison.sco", "castle_prison"),
    ],
    "castle_20": [
        ("castle_20_exterior", "bnw", "scn_castle_24_exterior.sco", "castle_ext"),
        ("castle_20_interior", "bnw", "scn_castle_24_interior.sco", "castle_int"),
        ("castle_20_prison",   "bnw", "scn_castle_24_prison.sco",   "castle_prison"),
    ],
    "castle_13": [
        ("castle_13_exterior", "bnw", "scn_town_34_walls.sco",  "castle_ext"),
        ("castle_13_interior", "bnw", "scn_town_34_castle.sco", "castle_int"),
        ("castle_13_prison",   "bnw", "scn_town_34_prison.sco", "castle_prison"),
    ],
    "castle_25": [
        ("castle_25_exterior", "bnw", "scn_town_7_walls.sco",  "castle_ext"),
        ("castle_25_interior", "bnw", "scn_town_7_castle.sco", "castle_int"),
        ("castle_25_prison",   "bnw", "scn_town_7_prison.sco", "castle_prison"),
    ],

    # === K2 (1 town + 6 castles) ===
    "town_13": [
        ("town_13_center", "cwr", "scn_town_6_center.sco", "town_center"),
        ("town_13_walls",  "cwr", "scn_town_6_walls.sco",  "town_walls"),
        ("town_13_castle", "cwr", "scn_town_6_castle.sco", "town_sub"),
        ("town_13_tavern", "cwr", "scn_town_6_tavern.sco", "town_sub"),
        ("town_13_store",  "cwr", "scn_town_6_store.sco",  "town_sub"),
        ("town_13_arena",  "cwr", "scn_town_6_arena.sco",  "town_sub"),
        ("town_13_prison", "cwr", "scn_town_6_prison.sco", "town_sub"),
        ("town_13_alley",  "cwr", "scn_town_6_alley.sco",  "town_sub"),
    ],
    "castle_4": [
        ("castle_4_exterior", "bnw", "scn_town_33_walls.sco",  "castle_ext"),
        ("castle_4_interior", "bnw", "scn_town_33_castle.sco", "castle_int"),
        ("castle_4_prison",   "bnw", "scn_town_33_prison.sco", "castle_prison"),
    ],
    "castle_3": [
        ("castle_3_exterior", "cwr", "scn_town_3_walls.sco",  "castle_ext"),
        ("castle_3_interior", "cwr", "scn_town_3_castle.sco", "castle_int"),
        ("castle_3_prison",   "cwr", "scn_town_3_prison.sco", "castle_prison"),
    ],
    "castle_37": [
        ("castle_37_exterior", "bnw", "scn_town_25_walls.sco",  "castle_ext"),
        # castle_37_interior intentionally preserved (BNW town_25_castle is outdoor)
        ("castle_37_prison",   "bnw", "scn_town_25_prison.sco", "castle_prison"),
    ],
    "castle_6": [
        ("castle_6_exterior", "srml", "scn_zi_yuan_dian_12.sco", "castle_ext_from_town_center"),
    ],
    "castle_8": [
        ("castle_8_exterior", "bnw", "scn_castle_31_exterior.sco", "castle_ext"),
        ("castle_8_interior", "bnw", "scn_castle_31_interior.sco", "castle_int"),
        ("castle_8_prison",   "bnw", "scn_castle_31_prison.sco",   "castle_prison"),
    ],
    "castle_29": [
        ("castle_29_exterior", "sayazn", "scn_castle_20_exterior.sco", "castle_ext"),
        ("castle_29_interior", "sayazn", "scn_castle_20_interior.sco", "castle_int"),
        ("castle_29_prison",   "sayazn", "scn_castle_20_prison.sco",   "castle_prison"),
    ],

    # === K3 (2 castles) ===
    "castle_40": [
        ("castle_40_exterior", "acw", "scn_civ_custom_battle_monocacy.sco", "castle_ext_custom_battle"),
    ],
    "castle_17": [
        ("castle_17_exterior", "bnw", "scn_castle_126_exterior.sco", "castle_ext"),
        ("castle_17_interior", "bnw", "scn_castle_126_interior.sco", "castle_int"),
        ("castle_17_prison",   "bnw", "scn_castle_126_prison.sco",   "castle_prison"),
    ],

    # === K4 (6 castles) ===
    "castle_11": [
        ("castle_11_exterior", "nwe", "scn_mp_sjotofta.sco", "castle_ext_custom_battle"),
    ],
    "castle_36": [
        ("castle_36_exterior", "bw", "Prefix_scn_town_1_center.sco",    "castle_ext_from_town_center"),
        ("castle_36_interior", "bw", "Prefix_scn_castle_4_interior.sco", "castle_int"),
    ],
    "castle_34": [
        ("castle_34_exterior", "bw", "Prefix_scn_town_20_center.sco", "castle_ext_from_town_center"),
        ("castle_34_interior", "bw", "Prefix_scn_town_20_castle.sco", "castle_int"),
    ],
    "castle_32": [
        ("castle_32_exterior", "srml", "scn_zi_yuan_dian_2.sco", "castle_ext_from_town_center"),
    ],
    "castle_10": [
        ("castle_10_exterior", "srml", "scn_shao_ta_4.sco", "castle_ext_from_town_center"),
    ],
    "castle_5": [
        ("castle_5_exterior", "srml", "scn_zi_yuan_dian_5.sco", "castle_ext_from_town_center"),
    ],

    # === K5 (1 town + 8 castles) ===
    "town_5": [
        ("town_5_center", "archive", "scn_town_6_center.sco", "town_center"),
        ("town_5_walls",  "archive", "scn_town_6_walls.sco",  "town_walls"),
    ],
    "castle_28": [
        ("castle_28_exterior", "wsc", "scn_town_44_walls.sco",  "castle_ext_from_town_center"),
        ("castle_28_interior", "wsc", "scn_town_44_castle.sco", "castle_int"),
        ("castle_28_prison",   "wsc", "scn_town_44_prison.sco", "castle_prison"),
    ],
    "castle_16": [
        ("castle_16_exterior", "wov", "scn_castle_46_exterior.sco", "castle_ext"),
        ("castle_16_interior", "wov", "scn_castle_46_interior.sco", "castle_int"),
        ("castle_16_prison",   "wov", "scn_castle_46_prison.sco",   "castle_prison"),
    ],
    "castle_9": [
        ("castle_9_exterior", "wov", "scn_dungeon_edelgraf.sco", "castle_ext_custom_battle"),
        ("castle_9_interior", "wov", "scn_moon_cathedral.sco",   "castle_int"),
    ],
    "castle_14": [
        ("castle_14_exterior", "108", "scn_castle_41_exterior.sco", "castle_ext"),
        ("castle_14_interior", "108", "scn_castle_41_interior.sco", "castle_int"),
        ("castle_14_prison",   "108", "scn_castle_41_prison.sco",   "castle_prison"),
    ],
    "castle_15": [
        ("castle_15_exterior", "108", "scn_castle_12_exterior.sco", "castle_ext"),
        ("castle_15_interior", "108", "scn_castle_12_interior.sco", "castle_int"),
        ("castle_15_prison",   "108", "scn_castle_12_prison.sco",   "castle_prison"),
    ],
    "castle_21": [
        ("castle_21_exterior", "108", "scn_castle_34_exterior.sco", "castle_ext"),
        ("castle_21_interior", "108", "scn_castle_34_interior.sco", "castle_int"),
        ("castle_21_prison",   "108", "scn_castle_34_prison.sco",   "castle_prison"),
    ],
    "castle_33": [
        ("castle_33_exterior", "srml", "scn_castle_6_exterior.sco", "castle_ext"),
        ("castle_33_interior", "srml", "scn_castle_6_interior.sco", "castle_int"),
    ],
    "castle_1": [
        ("castle_1_exterior", "108", "scn_castle_79_exterior.sco", "castle_ext"),
        ("castle_1_interior", "108", "scn_castle_79_interior.sco", "castle_int"),
        ("castle_1_prison",   "108", "scn_castle_79_prison.sco",   "castle_prison"),
    ],
}


def load_id_map(path):
    exact, lower = {}, {}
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
        em = data[pos:pos + 52]
        pos += 52
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        sname = data[pos:pos + slen].decode("latin1", "replace")
        pos += slen
        v1 = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        v2 = 0
        sc = None
        if ver > 1:
            v2 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        if ver > 2:
            sc = data[pos:pos + 12]
            pos += 12
        objs.append([ot, sid, em, sname, v1, v2, sc])
    return m, ver, nobj, objs, data[pos:]


def write_sco(path, magic, ver, objs, tail):
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, em, sname, v1, v2, sc in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(em)
        sb = sname.encode("latin1")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", v1))
        if ver > 1:
            out.extend(struct.pack("<i", v2))
        if ver > 2:
            out.extend(sc if sc is not None else struct.pack("<fff", 1.0, 1.0, 1.0))
    out.extend(tail)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)


def get_origin(em):
    return struct.unpack_from("<fff", em, 40)


def make_transform(x, y, z, yaw_deg=0.0):
    rad = math.radians(yaw_deg)
    fx, fy = -math.sin(rad), math.cos(rad)
    rx, ry = fy, -fx
    buf = bytearray(52)
    struct.pack_into("<I", buf, 0, 0)
    struct.pack_into("<9f", buf, 4, rx, ry, 0.0, fx, fy, 0.0, 0.0, 0.0, 1.0)
    struct.pack_into("<fff", buf, 40, x, y, z)
    return bytes(buf)


def make_ep(ep_id, x, y, z, yaw_deg=0.0):
    return [1, 0, make_transform(x, y, z, yaw_deg), "", ep_id, 0, struct.pack("<fff", 1.0, 1.0, 1.0)]


def make_passage(v1, v2, x, y, z, sx=3.0, sy=3.0, sz=2.6):
    return [5, 0, make_transform(x, y, z, 0.0), "", v1, v2, struct.pack("<fff", sx, sy, sz)]


def parse_aimesh_vertices(tail):
    """Extract (x, y, z) vertices from Warband AI Mesh block in tail."""
    if len(tail) < 16:
        return []
    ai_sz = struct.unpack_from("<I", tail, 0)[0]
    if ai_sz <= 12 or 4 + ai_sz > len(tail):
        return []
    ai = tail[4:4 + ai_sz]
    n_verts = struct.unpack_from("<I", ai, 0)[0]
    if n_verts == 0 or n_verts > 200000:
        return []
    if 4 + n_verts * 12 > len(ai):
        return []
    verts = []
    for i in range(n_verts):
        verts.append(struct.unpack_from("<fff", ai, 4 + i * 12))
    return verts


def build_grid_aimesh(cx, cy, z, half_w=24.0, half_h=24.0, nx=8, ny=8):
    """Build a valid Warband AI Mesh binary block (nx*ny quads) centered at (cx, cy, z)."""
    verts = []
    for j in range(ny + 1):
        y = cy - half_h + (2.0 * half_h * j / ny)
        for i in range(nx + 1):
            x = cx - half_w + (2.0 * half_w * i / nx)
            verts.append((x, y, z))
    edges = {}
    edge_list = []
    faces = []

    def get_edge(u, v):
        key = (min(u, v), max(u, v))
        if key not in edges:
            edges[key] = len(edge_list)
            edge_list.append([u, v, -1, -1])
        return edges[key]

    for j in range(ny):
        for i in range(nx):
            v0 = j * (nx + 1) + i
            v1 = v0 + 1
            v2 = v0 + (nx + 1) + 1
            v3 = v0 + (nx + 1)
            fidx = len(faces)
            e0 = get_edge(v0, v1)
            e1 = get_edge(v1, v2)
            e2 = get_edge(v2, v3)
            e3 = get_edge(v3, v0)
            for e in (e0, e1, e2, e3):
                if edge_list[e][2] == -1:
                    edge_list[e][2] = fidx
                else:
                    edge_list[e][3] = fidx
            faces.append(([v0, v1, v2, v3], [e0, e1, e2, e3]))

    buf = bytearray()
    buf.extend(struct.pack("<I", len(verts)))
    for x, y, zv in verts:
        buf.extend(struct.pack("<fff", x, y, zv))
    buf.extend(struct.pack("<I", len(edge_list)))
    for u, v, f0, f1 in edge_list:
        num_faces = (1 if f0 >= 0 else 0) + (1 if f1 >= 0 else 0)
        f0_u32 = f0 if f0 >= 0 else 0xFFFFFFFF
        f1_u32 = f1 if f1 >= 0 else 0xFFFFFFFF
        buf.extend(struct.pack("<5I", num_faces, u, v, f0_u32, f1_u32))
    buf.extend(struct.pack("<I", len(faces)))
    for fv, fe in faces:
        buf.extend(struct.pack("<I", len(fv)))
        for idx in fv:
            buf.extend(struct.pack("<I", idx))
        for idx in fe:
            buf.extend(struct.pack("<I", idx))
        buf.extend(struct.pack("<2I", 0, 0))
    return bytes(buf)


def replace_tail_aimesh(orig_tail, new_ai_bytes):
    if len(orig_tail) >= 4:
        old_sz = struct.unpack_from("<I", orig_tail, 0)[0]
        rest = orig_tail[4 + old_sz:] if 4 + old_sz <= len(orig_tail) else b""
    else:
        rest = b""
    return struct.pack("<I", len(new_ai_bytes)) + new_ai_bytes + rest


def backup_once(dst_fn):
    src = os.path.join(LAB_SCO_DIR, dst_fn)
    if not os.path.isfile(src):
        return
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    bak = os.path.join(ARCHIVE_DIR, dst_fn)
    if not os.path.exists(bak):
        shutil.copy2(src, bak)


def resolve_prop(mod_tag, sname, sid, lab_props, ov33_map):
    cand = sname.lower() if sname.lower().startswith("spr_") else "spr_" + sname.lower()
    # 1. Explicit overhaul_33_prop_map.json (check sname@sid first for BW!)
    mod_map = ov33_map.get(mod_tag, {})
    key_at = f"{cand}@{sid}"
    if key_at in mod_map:
        target = mod_map[key_at].lower()
        if target in lab_props:
            return lab_props[target]
    if cand in mod_map:
        target = mod_map[cand].lower()
        if target in lab_props:
            return lab_props[target]
    # 2. Direct canonical match in SnS_remake
    if cand in lab_props:
        return lab_props[cand]
    # 3. SRML numeric suffix fallback (e.g. spr_light_10 -> spr_light, spr_xxx-1448 -> spr_xxx_1448 or spr_xxx)
    if mod_tag == "srml":
        c_us = cand.replace("-", "_")
        if c_us in lab_props:
            return lab_props[c_us]
        stripped = re.sub(r"[-_]\d+$", "", cand)
        if stripped in lab_props:
            return lab_props[stripped]
    return None


def snap_town5_walkers(objs, tail):
    """Snap town_5_center walker EPs (32..39) onto distinct verified AI Mesh vertices."""
    verts = parse_aimesh_vertices(tail)
    if len(verts) < 8:
        return
    # Compute centroid of existing walker EPs (or EP 0)
    ep_pos = {o[4]: get_origin(o[2]) for o in objs if o[0] == 1}
    anchor = ep_pos.get(0, verts[len(verts) // 2])
    # Filter vertices within reasonable town street radius and near anchor Z
    candidates = [v for v in verts if abs(v[2] - anchor[2]) < 18.0]
    if len(candidates) < 8:
        candidates = verts
    # Sort by distance to anchor and pick well-spaced vertices
    used = []
    for o in objs:
        if o[0] == 1 and 32 <= o[4] <= 39:
            ox, oy, oz = get_origin(o[2])
            best = min(candidates, key=lambda v: (v[0] - ox) ** 2 + (v[1] - oy) ** 2 + (v[2] - oz) ** 2)
            # Avoid stacking on exact same vertex
            if any((best[0] - u[0]) ** 2 + (best[1] - u[1]) ** 2 < 2.25 for u in used):
                far = [v for v in candidates if all((v[0] - u[0]) ** 2 + (v[1] - u[1]) ** 2 >= 4.0 for u in used)]
                if far:
                    best = min(far, key=lambda v: (v[0] - ox) ** 2 + (v[1] - oy) ** 2)
            used.append(best)
            o[2] = make_transform(best[0], best[1], best[2] + 0.12, 0.0)


def sanitize_scene(dst_id, role, objs, tail):
    """Apply role-specific EP, Passage, and AI Mesh sanitization."""
    ep_map = {o[4]: get_origin(o[2]) for o in objs if o[0] == 1}
    ai_verts = parse_aimesh_vertices(tail)

    def pick_anchor(preferred_eps):
        for ep in preferred_eps:
            if ep in ep_map:
                return ep_map[ep]
        if ai_verts:
            return ai_verts[len(ai_verts) // 2]
        if ep_map:
            return next(iter(ep_map.values()))
        return (0.0, 0.0, 0.0)

    # 1. Town center (town_5_center: snap walkers to AI Mesh + ensure standard passages v2=2,4,5,6,7)
    if role == "town_center":
        if dst_id == "town_5_center":
            snap_town5_walkers(objs, tail)
        p_v2s = {o[5] for o in objs if o[0] == 5}
        for req_v2, ep_ref, req_v1 in [(2, 2, 0), (4, 4, 0), (5, 5, 0), (6, 6, 50), (7, 7, 0)]:
            if req_v2 not in p_v2s:
                pos = ep_map.get(ep_ref) or pick_anchor([0, 1])
                objs.append(make_passage(req_v1, req_v2, pos[0], pos[1] + 1.2, pos[2] + 1.0))
        return objs, tail

    # 1b. Town sub-scenes (store, prison, arena, alley, etc.)
    if role == "town_sub":
        ax, ay, az = pick_anchor([0, 50, 1, 16])
        if dst_id.endswith("_alley"):
            # Ensure alley ambush EPs 0..9 at strictly distinct distances from EP 0 (SOP 4.1)
            for ep in range(0, 10):
                if ep not in ep_map:
                    dist = 0.0 if ep == 0 else (4.0 + ep * 1.5)
                    ang = (ep * 2.0 * math.pi) / 10.0
                    objs.append(make_ep(ep, ax + dist * math.cos(ang), ay + dist * math.sin(ang), az + 0.12))
                    ep_map[ep] = (ax + dist * math.cos(ang), ay + dist * math.sin(ang), az + 0.12)
        if len(ai_verts) == 0:
            hw = 28.0 if dst_id.endswith("_arena") else 10.0
            tail = replace_tail_aimesh(tail, build_grid_aimesh(ax, ay, az, half_w=hw, half_h=hw, nx=6, ny=6))
        return objs, tail

    # 2. Castle interior
    if role == "castle_int":
        # Convert any town-return passage (v2==3) or arbitrary exit to castle_inspect (v2==8, v1=2)
        has_exit = False
        for o in objs:
            if o[0] == 5:
                o[4] = 2
                o[5] = 8
                has_exit = True
        ax, ay, az = pick_anchor([0, 1, 6, 7, 8])
        if not has_exit:
            objs.append(make_passage(2, 8, ax, ay - 2.0, az + 1.0))
        # Ensure standard castle interior EPs: 0, 6, 7, 8, 16..23
        needed = [0, 6, 7, 8] + list(range(16, 24))
        for idx, ep in enumerate(needed):
            if ep not in ep_map:
                ang = (idx * 2.0 * math.pi) / len(needed)
                r = 0.0 if ep == 0 else (2.5 if ep in (6, 7, 8) else 4.0)
                objs.append(make_ep(ep, ax + r * math.cos(ang), ay + r * math.sin(ang), az + 0.12))
                ep_map[ep] = (ax + r * math.cos(ang), ay + r * math.sin(ang), az + 0.12)
        if len(ai_verts) == 0:
            tail = replace_tail_aimesh(tail, build_grid_aimesh(ax, ay, az, half_w=12.0, half_h=12.0, nx=4, ny=4))
        return objs, tail

    # 3. Castle prison
    if role == "castle_prison":
        has_exit = False
        for o in objs:
            if o[0] == 5:
                o[4] = 7
                o[5] = 8
                has_exit = True
        ax, ay, az = pick_anchor([0, 1, 16])
        if not has_exit:
            objs.append(make_passage(7, 8, ax, ay - 1.5, az + 1.0))
        for ep in [0, 16, 17, 18, 19]:
            if ep not in ep_map:
                objs.append(make_ep(ep, ax + (ep % 4) * 1.2, ay + 1.5, az + 0.12))
        if len(ai_verts) == 0:
            tail = replace_tail_aimesh(tail, build_grid_aimesh(ax, ay, az, half_w=10.0, half_h=10.0, nx=4, ny=4))
        return objs, tail

    # 4. Castle exteriors (standard, downgraded town, or custom battle)
    if role in ("castle_ext", "castle_ext_from_town_center", "castle_ext_custom_battle"):
        # Strip town-only passages (return=3, tavern=4, store=5, arena=6) on ALL castle exteriors
        objs = [o for o in objs if not (o[0] == 5 and o[5] in (3, 4, 5, 6))]
        if dst_id == "castle_28_exterior":
            # Explicitly remove merchant EPs (9, 12) so Drakenhof has no merchants/tavern
            objs = [o for o in objs if not (o[0] == 1 and o[4] in (9, 12))]

        ep_map = {o[4]: get_origin(o[2]) for o in objs if o[0] == 1}
        # Determine attacker & defender anchors
        atk = pick_anchor([0, 1, 32, 33])

        def _dist2_xy(a, b):
            return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2

        if role in ("castle_ext_custom_battle", "castle_ext_from_town_center"):
            # Enforce >= 10m separation between attacker and defender anchors
            preferred = [40, 10] if role == "castle_ext_custom_battle" else [10, 11, 40, 41, 15, 2]
            dfn = None
            for cand_ep in preferred:
                if cand_ep in ep_map and _dist2_xy(ep_map[cand_ep], atk) > 100.0:
                    dfn = ep_map[cand_ep]
                    break
            if dfn is None:
                far_eps = sorted(ep_map.values(), key=lambda p: _dist2_xy(p, atk), reverse=True)
                if far_eps and _dist2_xy(far_eps[0], atk) > 100.0:
                    dfn = far_eps[0]
            if dfn is None and ai_verts:
                far_ai = [v for v in ai_verts if 100.0 < _dist2_xy(v, atk) <= 14400.0]
                if far_ai:
                    dfn = max(far_ai, key=lambda v: _dist2_xy(v, atk))
            if dfn is None:
                dfn = (atk[0] + 30.0, atk[1] + 30.0, atk[2])
        else:
            dfn = pick_anchor([10, 11, 40, 41, 15, 2, 0])

        # Ensure essential castle exterior EPs: 0, 1, 2, 7, 10, 11, 15, 23, 24, 40..46
        used_synth_pos = list(ep_map.values())

        def ensure_ep(ep, pos, snap_ai=False):
            if ep not in ep_map:
                final_pos = pos
                if snap_ai and ai_verts:
                    near = [v for v in ai_verts if _dist2_xy(v, pos) <= 625.0]
                    pool = near if near else ai_verts
                    spaced = [v for v in pool if all(_dist2_xy(v, u) >= 2.25 for u in used_synth_pos)]
                    cand_pool = spaced if spaced else pool
                    final_pos = min(cand_pool, key=lambda v: _dist2_xy(v, pos) + (v[2] - pos[2]) ** 2)
                used_synth_pos.append(final_pos)
                objs.append(make_ep(ep, final_pos[0], final_pos[1], final_pos[2] + 0.12))
                ep_map[ep] = final_pos

        ensure_ep(0, atk)
        ensure_ep(1, (atk[0] + 2.0, atk[1], atk[2]), snap_ai=True)
        ensure_ep(2, (dfn[0], dfn[1] - 2.0, dfn[2]), snap_ai=True)
        ensure_ep(7, (dfn[0] + 3.0, dfn[1] - 2.0, dfn[2]), snap_ai=True)
        ensure_ep(10, dfn, snap_ai=True)
        ensure_ep(11, (dfn[0] + 2.5, dfn[1], dfn[2]), snap_ai=True)
        ensure_ep(15, (dfn[0] - 2.5, dfn[1], dfn[2]), snap_ai=True)
        ensure_ep(23, (dfn[0] - 1.5, dfn[1] - 2.0, dfn[2]), snap_ai=True)
        ensure_ep(24, (dfn[0] + 4.0, dfn[1] - 2.0, dfn[2]), snap_ai=True)
        for idx, ep in enumerate(range(40, 47)):
            ang = (idx * math.pi) / 6.0
            ensure_ep(ep, (dfn[0] + 5.0 * math.cos(ang), dfn[1] + 5.0 * math.sin(ang), dfn[2]), snap_ai=True)

        # Ensure hall (v2=2) and prison (v2=7) passages exist
        p_v2s = {o[5] for o in objs if o[0] == 5}
        if 2 not in p_v2s:
            p2 = ep_map[2]
            objs.append(make_passage(0, 2, p2[0], p2[1] + 1.5, p2[2] + 1.0))
        if 7 not in p_v2s:
            p7 = ep_map[7]
            objs.append(make_passage(0, 7, p7[0], p7[1] + 1.5, p7[2] + 1.0))

        # Ensure non-empty AI Mesh
        if len(ai_verts) == 0:
            mx = 0.5 * (atk[0] + dfn[0])
            my = 0.5 * (atk[1] + dfn[1])
            mz = 0.5 * (atk[2] + dfn[2])
            hw = max(35.0, abs(dfn[0] - atk[0]) * 0.7 + 15.0)
            hh = max(35.0, abs(dfn[1] - atk[1]) * 0.7 + 15.0)
            tail = replace_tail_aimesh(tail, build_grid_aimesh(mx, my, mz, half_w=hw, half_h=hh, nx=12, ny=12))

    return objs, tail


def migrate_settlement(party_id, lab_props, ov33_map, strict_donors=False):
    specs = OVERHAUL_33_SPECS[party_id]
    stats = []
    skipped = 0
    for dst_id, mod_tag, src_fn, role in specs:
        donor_dir = MOD_DIRS[mod_tag]
        if mod_tag != "archive" and not os.path.isdir(donor_dir) and not strict_donors:
            print(
                f"[OV33] SKIP {party_id}/{dst_id}: external donor '{mod_tag}' dir not present "
                f"({donor_dir}); keeping existing SceneObj/ intact."
            )
            skipped += 1
            continue
        src_path = os.path.join(donor_dir, src_fn)
        if not os.path.isfile(src_path):
            raise FileNotFoundError(f"[{party_id}] Missing source SCO: {src_path}")
        dst_fn = f"scn_{dst_id}.sco"
        dst_path = os.path.join(LAB_SCO_DIR, dst_fn)
        backup_once(dst_fn)

        magic, ver, _, objs, tail = parse_sco(src_path)
        new_objs = []
        remapped = 0
        dropped_ot2 = 0
        unresolved = []
        for obj in objs:
            ot = obj[0]
            if ot == 2:
                dropped_ot2 += 1
                continue
            if ot == 0:
                hit = resolve_prop(mod_tag, obj[3], obj[1], lab_props, ov33_map)
                if hit is None:
                    unresolved.append(obj[3])
                    continue
                obj[3] = hit[0]
                obj[1] = hit[1]
                remapped += 1
            new_objs.append(obj)

        if unresolved:
            uniq = sorted(set(unresolved))
            raise RuntimeError(f"[{party_id}/{dst_id}] {len(uniq)} UNRESOLVED props from {mod_tag}: {uniq[:15]}")

        new_objs, tail = sanitize_scene(dst_id, role, new_objs, tail)
        write_sco(dst_path, magic, ver, new_objs, tail)
        ai_sz = struct.unpack_from("<I", tail, 0)[0] if len(tail) >= 4 else 0
        stats.append(f"{dst_id}({remapped}p,drop2={dropped_ot2},ai={ai_sz}B)")
    if stats:
        print(f"[OV33] {party_id:10s} OK -> " + ", ".join(stats))
    elif skipped:
        print(f"[OV33] {party_id:10s} SKIPPED ({skipped} scene(s), external donor absent)")
    return {"processed": len(stats), "skipped": skipped}


def main():
    parser = argparse.ArgumentParser(description="33-Stronghold Overhaul Injector")
    parser.add_argument("--only", type=str, default="", help="Comma-separated party_ids to process")
    parser.add_argument(
        "--strict-donors",
        action="store_true",
        help="Fail instead of skipping when an external donor mod directory is absent",
    )
    args = parser.parse_args()

    _, lab_props = load_id_map(ID_PROPS_PATH)
    ov33_map = json.loads(pathlib.Path(PROP_MAP_PATH).read_text(encoding="utf-8")) if os.path.isfile(PROP_MAP_PATH) else {}

    if args.only:
        targets = [t.strip() for t in args.only.split(",") if t.strip()]
        for t in targets:
            if t not in OVERHAUL_33_SPECS:
                raise SystemExit(f"Unknown target party_id: {t}")
    else:
        targets = list(OVERHAUL_33_SPECS.keys())

    total_proc = 0
    total_skip = 0
    for pid in targets:
        res = migrate_settlement(pid, lab_props, ov33_map, strict_donors=args.strict_donors)
        total_proc += res["processed"]
        total_skip += res["skipped"]
    print(f"[OV33] Completed {len(targets)} settlement(s) cleanly (processed={total_proc}, skipped_missing_donor={total_skip}).")


if __name__ == "__main__":
    main()
