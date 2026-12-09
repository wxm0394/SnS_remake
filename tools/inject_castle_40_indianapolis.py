#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ACW Indianapolis Union Station Railway Fortress -> castle_40 (阿乎恩堡) Injector
================================================================================
Downgrades ACW `scn_town_7_center.sco` (Indianapolis Union Station + Steam Locomotive
+ 9 Passenger/Freight Cars + 20 Railroad Tracks + 6,104-vert AI-mesh) to Castle
Exterior `scn_castle_40_exterior.sco` (阿乎恩堡), centered on a Railway Station Siege:
  - Preserves ALL 441 architectural/train/rail props (re-indexed by name against live ID_scene_props.py)
  - Preserves FULL 6,104-vertex AI-mesh and original ground_paint untouched
  - Strips 75 foreign ACW ot==2 scene items & caps flora ID <= 60 (Linux safe)
  - Places Peace & Siege EPs on verified AI-mesh vertices (Z=0.25m):
      * EP 0 (212.0, 44.0): South Plaza peace arrival & Siege Attacker staging facing Union Station & Locomotive
      * EP 1 (212.0, 146.0): North Avenue secondary spawn
      * Passages v2=2 (Lord Hall -> 1860s Chapultepec) & v2=7 (Prison -> Brick Basement) + EP 2/7/23/24 at Union Station North Facade
      * Defenders EP 10/11/15 (Union Station North Forecourt) + Ranged EP 40..46 (Train Cars, Station Portals, Locomotive Flank)
  - Preserves `castle_40_interior` untouched (1860s Castillo de Chapultepec hall!)
  - Upgrades medieval stone dungeon `castle_40_prison` -> non-medieval brick/wood `rvr_city_basement_01`
    with castle exit passage `(7, 8)` (castle_inspect).
"""
import math
import pathlib
import re
import shutil
import struct
import sys

SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
MODS_DIR = SNS_DIR.parent
SCENEOBJ_DIR = SNS_DIR / "SceneObj"
ARCHIVE_DIR = SNS_DIR / "SceneObj_Archive" / "castle_40_pre_indianapolis"
ACW_SCO_DIR = MODS_DIR / "The American Civil War Mod Revived" / "SceneObj"

sys.path.insert(0, str(SNS_DIR / "tools"))
import audit_siege_sco as asc


def load_spr_ids():
    out = {}
    p = SNS_DIR / "module_system" / "ID_scene_props.py"
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^(spr_\w+)\s*=\s*(\d+)", line.strip())
        if m:
            out[m.group(1).lower()] = (m.group(1), int(m.group(2)))
    return out


def make_raw52(x: float, y: float, z: float, yaw_deg: float = 0.0) -> bytes:
    ry = math.radians(yaw_deg)
    cy, sy = math.cos(ry), math.sin(ry)
    return struct.pack(
        "<I9f3f",
        0,
        cy, sy, 0.0,
        -sy, cy, 0.0,
        0.0, 0.0, 1.0,
        float(x), float(y), float(z),
    )


def make_ep_obj(ep_no: int, x: float, y: float, z: float, yaw_deg: float = 0.0):
    return [1, 0, make_raw52(x, y, z, yaw_deg), "entry_point", int(ep_no), 0, struct.pack("<3f", 1.0, 1.0, 1.0)]


def make_passage_obj(v1: int, v2: int, x: float, y: float, z: float, sx: float = 3.2, sy: float = 3.2, sz: float = 3.0):
    return [5, 0, make_raw52(x, y, z, 0.0), "passage", int(v1), int(v2), struct.pack("<3f", sx, sy, sz)]


def archive_originals():
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    for nm in ("scn_castle_40_exterior.sco", "scn_castle_40_prison.sco"):
        src = SCENEOBJ_DIR / nm
        dst = ARCHIVE_DIR / nm
        if src.is_file() and not dst.is_file():
            shutil.copy2(src, dst)
            print(f"  [Archive] Backed up original {nm} -> {dst}")


def build_castle_40_exterior(spr_ids):
    src = ACW_SCO_DIR / "scn_town_7_center.sco"
    if not src.is_file():
        raise FileNotFoundError(f"ACW Indianapolis town_7_center missing: {src}")
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())

    filtered = []
    missing = []
    stripped_items = 0
    stripped_flora = 0

    for o in objs:
        t, oid, raw52, nm, v1, v2, sc12 = o
        if t == 0:
            key = nm if nm.startswith("spr_") else f"spr_{nm}"
            hit = spr_ids.get(key.lower())
            if hit is None:
                missing.append(key)
                continue
            exact_name, new_id = hit
            filtered.append([0, new_id, raw52, exact_name, v1, v2, sc12])
        elif t == 2:
            stripped_items += 1
            continue
        elif t == 4:
            if oid < 0 or oid > 60:
                stripped_flora += 1
                continue
            filtered.append(list(o))
        elif t in (1, 5):
            continue  # rebuild clean castle peace + railway station siege EPs & passages
        else:
            filtered.append(list(o))

    if missing:
        raise RuntimeError(f"Unmapped scene props in ACW town_7_center: {sorted(set(missing))}")

    # Castle Exterior Passages at Union Station North Facade (accessible right from Railway Yard!)
    #   v2=2 -> Lord's Hall (1860s Castillo de Chapultepec)
    #   v2=7 -> Prison (1920s Brick Cellblock)
    filtered.append(make_passage_obj(0, 2, 213.70, 103.50, 1.40, sx=3.4, sy=3.4, sz=3.0))
    filtered.append(make_passage_obj(0, 7, 184.00, 103.50, 1.40, sx=3.4, sy=3.4, sz=3.0))

    # Castle Peace + Union Station Railway Siege Entry Points (all on verified AI-mesh Z=0.25m!)
    eps = [
        # Peace Arrival & Siege Attacker Staging: South Plaza facing North straight at Union Station & Locomotive!
        (0,  212.00,  44.00, 0.25,   0.0),
        # Peace Secondary / Courtyard North Avenue
        (1,  212.00, 146.00, 0.25, 180.0),
        # Return EPs & Castle Guards right outside Union Station North Main Entrance & West Wing
        (2,  213.70, 106.50, 0.25,   0.0),  # Lord's Hall return
        (23, 210.50, 105.50, 0.25,   0.0),  # Lord's Hall Guard
        (7,  184.00, 106.50, 0.25,   0.0),  # Prison return
        (24, 181.20, 105.50, 0.25,   0.0),  # Prison Guard
        # Railway Yard Patrol / Station Perimeter Guards (Peace)
        (25, 248.00, 104.00, 0.25, 180.0),
        (26, 266.00, 104.00, 0.25, 180.0),
        # Siege Defender Core (Union Station North Forecourt & Platforms, Z=0.25m)
        (10, 212.00, 116.00, 0.25, 180.0),  # Center Forecourt Main Reserve
        (11, 194.00, 116.00, 0.25, 180.0),  # West Forecourt Reserve
        (15, 236.00, 116.00, 0.25, 180.0),  # East Forecourt Reserve
        # Siege Defender Ranged / Railway Yard Line (EP 40..46 wrapping Train Cars, Station Portals & Locomotive)
        (40, 164.00, 104.00, 0.25, 180.0),  # West Passenger Carriage & Boxcars Flank
        (41, 182.00, 104.00, 0.25, 180.0),  # Union Station West Portal
        (42, 206.00, 110.00, 0.25, 180.0),  # Union Station North-West Platform
        (43, 224.00, 110.00, 0.25, 180.0),  # Union Station North-East Platform
        (44, 248.00, 104.00, 0.25, 180.0),  # Union Station East Portal
        (45, 266.00, 104.00, 0.25, 180.0),  # Steam Locomotive North Flank
        (46, 284.00,  98.00, 0.25, 195.0),  # East Railway Yard Overlook
    ]
    for ep_no, x, y, z, yaw in eps:
        filtered.append(make_ep_obj(ep_no, x, y, z, yaw))

    dst = SCENEOBJ_DIR / "scn_castle_40_exterior.sco"
    blob = asc.verify_and_atomic_write_sco(dst, magic, ver, filtered, tail, create_backup=False)
    print(
        f"  [Ahun Castle Exterior] scn_castle_40_exterior.sco <- ACW town_7_center (Union Station): "
        f"{len(filtered)} objs, {len(blob):,} B (stripped {stripped_items} itm, {stripped_flora} oob flora; 6104v AI-mesh preserved)"
    )


def build_box_aimesh_tail(xs, ys, z: float) -> bytes:
    """Build a valid Warband AI-mesh quad grid tail (with empty 4-byte ground_paint) for indoor prisons."""
    verts = []
    vmap = {}
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            vmap[(i, j)] = len(verts)
            verts.append((float(x), float(y), float(z)))

    faces = []
    edge_map = {}
    edges = []

    def get_edge(a: int, b: int, fi: int) -> int:
        key = (min(a, b), max(a, b))
        if key not in edge_map:
            edge_map[key] = len(edges)
            edges.append([0, a, b, fi, 0xFFFFFFFF])
        else:
            ei = edge_map[key]
            edges[ei][4] = fi
        return edge_map[key]

    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            fi = len(faces)
            v0 = vmap[(i, j)]
            v1 = vmap[(i + 1, j)]
            v2 = vmap[(i + 1, j + 1)]
            v3 = vmap[(i, j + 1)]
            e0 = get_edge(v0, v1, fi)
            e1 = get_edge(v1, v2, fi)
            e2 = get_edge(v2, v3, fi)
            e3 = get_edge(v3, v0, fi)
            faces.append((v0, v1, v2, v3, e0, e1, e2, e3))

    ai = bytearray()
    ai.extend(struct.pack("<I", len(verts)))
    for x, y, zv in verts:
        ai.extend(struct.pack("<3f", x, y, zv))
    ai.extend(struct.pack("<I", len(edges)))
    for e in edges:
        ai.extend(struct.pack("<5I", *e))
    ai.extend(struct.pack("<I", len(faces)))
    for v0, v1, v2, v3, e0, e1, e2, e3 in faces:
        ai.extend(struct.pack("<I4I4I2I", 4, v0, v1, v2, v3, e0, e1, e2, e3, 0, 0))
    return struct.pack("<I", len(ai)) + bytes(ai) + struct.pack("<I", 0)


def build_castle_40_prison(spr_ids):
    """Replace medieval stone dungeon castle_40_prison with non-medieval brick/wood rvr_city_basement_01 (exit v2=8 + AI-mesh)."""
    src = SCENEOBJ_DIR / "scn_town_1_prison.sco"
    if not src.is_file():
        raise FileNotFoundError(f"Missing rvr_city_basement_01 template scn_town_1_prison.sco: {src}")
    magic, ver, _, objs, _ = asc.parse_sco_bytes(src.read_bytes())

    out = []
    for o in objs:
        t, oid, raw52, nm, v1, v2, sc12 = o
        if t == 0:
            key = nm if nm.startswith("spr_") else f"spr_{nm}"
            exact_name, new_id = spr_ids[key.lower()]
            out.append([0, new_id, raw52, exact_name, v1, v2, sc12])
        elif t == 5:
            # Castle prison exit MUST target castle_inspect (v2=8), NOT town_center (v2=3)!
            out.append([5, 0, raw52, "passage", 7, 8, sc12])
        else:
            out.append(list(o))

    prison_tail = build_box_aimesh_tail([-1.4, 0.5, 2.5, 4.6], [-2.8, -1.0, 0.8, 2.6], 0.05)
    dst = SCENEOBJ_DIR / "scn_castle_40_prison.sco"
    blob = asc.verify_and_atomic_write_sco(dst, magic, ver, out, prison_tail, create_backup=False)
    print(f"  [Ahun Castle Prison] scn_castle_40_prison.sco (rvr_city_basement_01, exit=(7,8), ai={len(prison_tail)-8}B): {len(out)} objs, {len(blob):,} B")


def main():
    spr_ids = load_spr_ids()
    print(f"=== ACW Indianapolis Union Station -> castle_40 (阿乎恩堡) ({len(spr_ids)} props) ===")
    archive_originals()
    build_castle_40_exterior(spr_ids)
    build_castle_40_prison(spr_ids)
    print("=== castle_40 (阿乎恩堡) Railway Fortress Migration COMPLETE (castle_40_interior preserved!) ===")


if __name__ == "__main__":
    main()
