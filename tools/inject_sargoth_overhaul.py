#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sargoth Full Overhaul + 1860s Orizaba Mountain Hamlet Scene Injector (v2)
=========================================================================
Builds & atomically writes all 6 Sargoth scenes + Orizaba Mountain Hamlet:
  1. scn_town_1_center.sco       <- BW town_12_center:
       - Strips 26 modern BW items & removes 136 container-top AI-mesh faces (Z > 6.5m)
       - Grounds floating spr_village_straw_house_a (243.9, 208.1, +9.79 -> +5.30) & removes old prison door
       - Moves Prison entrance (passage v2=7, EP 7, Guard EP 24) to old Castle Quonset bunker (241.97, 240.92)
       - Moves Lord Hall entrance (passage v2=4, EP 4, Mayor EP 11, Guard EP 23) to Red Warehouse spr_prop_building6 (245.0, 76.0)
       - Moves Merchants (Armorer EP 9, Weaponsmith EP 10, Horse Merchant EP 12) to rear plaza striped tents (168..171, 99..112)
       - Places iconic giant Whaler Anchor (scale=3.84) dead center in rear plaza + prominent Flensed Sperm Whale in plaza + marine gear
       - Places 4 keel-calibrated steamships on open sea
       - Redistributes Town Walkers (EP 32..39) & Guard EP 25 across the rear plaza (5 walkers) + waterfront (3 walkers)
  2. scn_town_1_tavern.sco       <- BGC Tavern I (scn_lab_nav_bgc_tavern_1):
       - Strips BGC helper dummy spr_nsc_bgc_caribbean_capsule (fixes transparent font.dds Latin letters bug!)
       - Adds EP 9 behind bar counter + visitor EPs 16..19 + exit passage (4, 3)
  3. scn_town_1_prison.sco       <- Roverside 1920s Basement (rvr_city_basement_01 sf_indoors) + cellar lighting + EPs 0, 16..31 + exit
  4. scn_town_1_arena.sco        <- ACW Washington Union Boxing Ring (scn_town_8_arena) + EP 51 + exit passage (6, 3)
  5. scn_town_1_castle.sco       <- 1866 El Paso Hotel Command Post (scn_town_10_castle):
       - Uses double-sided 1866 walls & ceiling/floor (spr_sgo_interior_ground_01) -> ZERO transparent walls!
       - Strips 36 foreign 1866 items & 3 flora + adds exit passage (2, 3)
  6. scn_town_1_store.sco        <- [SRML:ju_qing_1] Sky-Naval Academy & Ironclads (scn_ju_qing_1):
       - Moves EP 9 Goods Merchant right inside EP 0 spawn room + adds exit passage (5, 3) + seafood trade props
  7. scn_lab_oa_orizaba_hamlet.sco <- 1866_Ultimate_WB fixed Orizaba Mountain Hamlet (scn_oa_village_4: flora 71->60, word4=0, outer=0)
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
ARCHIVE_DIR = SNS_DIR / "SceneObj_Archive" / "sargoth_pre_overhaul"

BW_SCO_DIR = MODS_DIR / "Barbed Wire" / "SceneObj"
ACW_SCO_DIR = MODS_DIR / "The American Civil War Mod Revived" / "SceneObj"
U1866_SCO_DIR = MODS_DIR / "1866_Ultimate_WB" / "SceneObj"

sys.path.insert(0, str(SNS_DIR / "tools"))
import audit_siege_sco as asc


def load_spr_ids():
    out = {}
    p = SNS_DIR / "module_system" / "ID_scene_props.py"
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^(spr_\w+)\s*=\s*(\d+)", line.strip())
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def make_raw52(x: float, y: float, z: float, yaw_deg: float = 0.0, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> bytes:
    ry = math.radians(yaw_deg)
    rp = math.radians(pitch_deg)
    rr = math.radians(roll_deg)
    cy, sy = math.cos(ry), math.sin(ry)
    cp, sp = math.cos(rp), math.sin(rp)
    cr, sr = math.cos(rr), math.sin(rr)
    r00 = cy * cr - sy * sp * sr
    r01 = -sy * cp
    r02 = cy * sr + sy * sp * cr
    r10 = sy * cr + cy * sp * sr
    r11 = cy * cp
    r12 = sy * sr - cy * sp * cr
    r20 = -cp * sr
    r21 = sp
    r22 = cp * cr
    return struct.pack(
        "<I9f3f",
        0,
        r00, r10, r20,
        r01, r11, r21,
        r02, r12, r22,
        float(x), float(y), float(z),
    )


def make_prop_obj(spr_ids, spr_name: str, x: float, y: float, z: float, yaw_deg: float = 0.0,
                  sx: float = 1.0, sy: float = 1.0, sz: float = 1.0,
                  pitch_deg: float = 0.0, roll_deg: float = 0.0, v1: int = 0, v2: int = 0):
    key = spr_name if spr_name.startswith("spr_") else f"spr_{spr_name}"
    if key not in spr_ids:
        raise KeyError(f"Scene prop {key!r} missing from ID_scene_props.py!")
    raw52 = make_raw52(x, y, z, yaw_deg=yaw_deg, pitch_deg=pitch_deg, roll_deg=roll_deg)
    sc12 = struct.pack("<3f", float(sx), float(sy), float(sz))
    return [0, spr_ids[key], raw52, key, v1, v2, sc12]


def make_ep_obj(ep_no: int, x: float, y: float, z: float, yaw_deg: float = 0.0):
    raw52 = make_raw52(x, y, z, yaw_deg=yaw_deg)
    sc12 = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, raw52, "entry_point", int(ep_no), 0, sc12]


def make_passage_obj(v1: int, v2: int, x: float, y: float, z: float):
    raw52 = make_raw52(x, y, z, yaw_deg=0.0)
    sc12 = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [5, 0, raw52, "passage", int(v1), int(v2), sc12]


def strip_high_aimesh_faces(tail: bytes, max_z: float = 6.5):
    """
    Parse Warband SCO AI-mesh in `tail`, remove all faces with any vertex at Z > max_z
    (e.g. shipping container tops & roofs), compact vertex/edge/face tables, and preserve
    the exact ground_paint suffix untouched.
    """
    ai_sz = struct.unpack_from("<I", tail, 0)[0]
    suffix = tail[4 + ai_sz :]

    off = 4
    nv = struct.unpack_from("<I", tail, off)[0]
    off += 4
    verts = [struct.unpack_from("<3f", tail, off + 12 * i) for i in range(nv)]
    off += 12 * nv

    ne = struct.unpack_from("<I", tail, off)[0]
    off += 4
    edges = [struct.unpack_from("<5I", tail, off + 20 * i) for i in range(ne)]
    off += 20 * ne

    nf = struct.unpack_from("<I", tail, off)[0]
    off += 4
    faces = []
    for _ in range(nf):
        n = struct.unpack_from("<I", tail, off)[0]
        off += 4
        vs = struct.unpack_from(f"<{n}I", tail, off)
        off += 4 * n
        es = struct.unpack_from(f"<{n}I", tail, off)
        off += 4 * n
        f_unk, f_extra = struct.unpack_from("<2I", tail, off)
        off += 8
        faces.append((n, vs, es, f_unk, f_extra))
    assert off == 4 + ai_sz, f"AI-mesh parse mismatch: {off} vs {4 + ai_sz}"

    kept_faces = [f for f in faces if all(verts[v][2] <= max_z for v in f[1])]
    removed_faces = len(faces) - len(kept_faces)

    # Compact vertices & edges referenced by surviving faces
    v_remap = {}
    new_verts = []
    e_remap = {}
    new_edges = []
    new_faces = []

    def get_v(old_v: int) -> int:
        if old_v not in v_remap:
            v_remap[old_v] = len(new_verts)
            new_verts.append(verts[old_v])
        return v_remap[old_v]

    def get_e(old_e: int) -> int:
        if old_e not in e_remap:
            fl, v0, v1, f0, f1 = edges[old_e]
            e_remap[old_e] = len(new_edges)
            new_edges.append((fl, get_v(v0), get_v(v1), 0xFFFFFFFF, 0xFFFFFFFF))
        return e_remap[old_e]

    for n, vs, es, f_unk, f_extra in kept_faces:
        nvs = tuple(get_v(v) for v in vs)
        nes = tuple(get_e(e) for e in es)
        new_faces.append((n, nvs, nes, f_unk, f_extra))

    ai_out = bytearray()
    ai_out.extend(struct.pack("<I", len(new_verts)))
    for x, y, z in new_verts:
        ai_out.extend(struct.pack("<3f", x, y, z))
    ai_out.extend(struct.pack("<I", len(new_edges)))
    for e in new_edges:
        ai_out.extend(struct.pack("<5I", *e))
    ai_out.extend(struct.pack("<I", len(new_faces)))
    for n, nvs, nes, f_unk, f_extra in new_faces:
        ai_out.extend(struct.pack("<I", n))
        ai_out.extend(struct.pack(f"<{n}I", *nvs))
        ai_out.extend(struct.pack(f"<{n}I", *nes))
        ai_out.extend(struct.pack("<2I", f_unk, f_extra))

    new_tail = struct.pack("<I", len(ai_out)) + bytes(ai_out) + suffix
    return new_tail, removed_faces, len(new_faces)


def remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=81,
                         prop_remap=None, strip_props=None):
    out = []
    dropped_props = []
    stripped_items = 0
    stripped_flora = 0
    stripped_custom = 0
    prop_remap = prop_remap or {}
    strip_props = strip_props or set()
    for o in objs:
        t, oid, raw52, nm, v1, v2, sc12 = o
        if t == 0:
            key = nm if nm.startswith("spr_") else f"spr_{nm}"
            if key in strip_props:
                stripped_custom += 1
                continue
            if key in prop_remap:
                key = prop_remap[key]
            if key not in spr_ids:
                dropped_props.append(key)
                continue
            out.append([0, spr_ids[key], raw52, key, v1, v2, sc12])
        elif t == 2 and strip_items:
            stripped_items += 1
            continue
        elif t == 4:
            if strip_flora or oid < 0 or oid > max_flora_id:
                stripped_flora += 1
                continue
            out.append(list(o))
        else:
            out.append(list(o))
    if dropped_props:
        raise RuntimeError(f"Unmapped scene_props found: {sorted(set(dropped_props))}")
    return out, stripped_items, stripped_flora, stripped_custom


def archive_originals():
    if ARCHIVE_DIR.is_dir():
        return
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    for nm in [
        "scn_town_1_center.sco",
        "scn_town_1_castle.sco",
        "scn_town_1_tavern.sco",
        "scn_town_1_store.sco",
        "scn_town_1_arena.sco",
        "scn_town_1_prison.sco",
    ]:
        src = SCENEOBJ_DIR / nm
        if src.is_file():
            shutil.copy2(src, ARCHIVE_DIR / nm)
    print(f"  [Archive] Backed up original Sargoth scenes to {ARCHIVE_DIR}")


def write_sco(dst_name: str, magic: int, ver: int, objs, tail: bytes, spr_ids):
    dst = SCENEOBJ_DIR / dst_name
    blob = asc.verify_and_atomic_write_sco(dst, magic, ver, objs, tail, create_backup=False)
    return len(objs), len(blob)


def build_town_1_center(spr_ids):
    """BW town_12_center + fixed floating building + swapped castle/prison + plaza anchor/whale/merchants/walkers + 4 steamships."""
    src = BW_SCO_DIR / "scn_town_12_center.sco"
    magic, ver, cnt, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, _, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False)

    # 1. Strip container-top/roof AI-mesh faces (Z > 6.5m) so walkers NEVER climb containers!
    tail, rm_ai_faces, kept_ai_faces = strip_high_aimesh_faces(tail, max_z=6.5)

    # 2. Fix props & relocate passages/EPs cleanly
    #    - Ground floating spr_village_straw_house_a at (243.9, 208.1, +9.79) -> Z=+5.30 (fixes transparent foundation!)
    #    - Remove old misplaced spr_dungeon_door_entry_a at (240.0, 210.6)
    #    - Replace passages v2=4 (Castle -> Red Warehouse) and v2=7 (Prison -> old Castle Quonset bunker)
    #    - Replace relocated EPs (4, 7, 9, 10, 11, 12, 23, 24, 25, 32..39)
    relocated_eps = {4, 7, 9, 10, 11, 12, 23, 24, 25, 32, 33, 34, 35, 36, 37, 38, 39}
    filtered = []
    for o in clean:
        t, oid, raw52, nm, v1, v2, sc12 = o
        x, y, z = asc.get_origin(raw52)
        if t == 0:
            # Ground the floating wooden house near old prison (243.9, 208.1, +9.79 -> +5.30)
            if nm == "spr_village_straw_house_a" and abs(x - 243.9) < 2.0 and abs(y - 208.1) < 2.0 and z > 7.5:
                o[2] = asc.set_origin(raw52, x, y, 5.30)
            # Remove old prison door prop at old floating-house spot
            elif nm == "spr_dungeon_door_entry_a" and abs(x - 240.0) < 2.0 and abs(y - 210.6) < 2.0:
                continue
            filtered.append(o)
        elif t == 1 and v1 in relocated_eps:
            continue
        elif t == 5 and v2 in (4, 6, 7):
            continue
        else:
            filtered.append(o)

    # 3. Relocated Passages:
    #    - Prison (v2=7): old Castle Quonset metal bunker + guard watchtower at (241.97, 240.92, 5.80)
    #    - Castle / Lord Hall (v2=4): Red Warehouse spr_prop_building6 ("WOOD...") blue front door at (245.0, 76.0, 5.80)
    #    - Arena (v2=6): town square street at (224.5, 215.0, 5.80)
    filtered.append(make_passage_obj(0, 7, 241.97, 240.92, 5.80))
    filtered.append(make_passage_obj(0, 4, 245.00, 76.00, 5.80))
    filtered.append(make_passage_obj(0, 6, 224.50, 215.00, 5.80))

    # 4. Relocated Functional EPs (all grounded cleanly at Z=4.88..4.92, ZERO on containers!):
    new_eps = [
        # Prison exit spawn & Prison Guard outside Quonset bunker (241.97, 240.92)
        (7, 241.00, 240.80, 4.88, 90.0),
        (24, 239.40, 239.50, 4.88, 120.0),
        # Lord Hall exit spawn, Guild Master (Town Mayor 镇长, EP 11) & Castle Guard (EP 23) at Red Warehouse front door!
        (4, 242.50, 76.00, 4.92, 90.0),
        (11, 242.80, 80.50, 4.92, 65.0),
        (23, 243.40, 73.20, 4.92, 90.0),
        # Town Merchants at the Rear Plaza Striped Red-and-White Tents (spr_arabian_tent at 162.3,111.7 & 165.1,99.0)!
        (9, 168.80, 112.00, 4.90, -90.0),    # Armorer
        (10, 168.80, 107.20, 4.90, -90.0),   # Weaponsmith
        (12, 171.60, 99.00, 4.90, -90.0),    # Horse Merchant (grounded from container roof!)
        # Town Guard EP 25 grounded from container roof -> guarding Giant Anchor Plaza!
        (25, 207.50, 114.00, 4.90, 0.0),
        # Town Walkers (EP 32..39): 5 in the big Rear Plaza + 3 on the Harbor/Waterfront Street!
        (32, 194.00, 108.00, 4.90, -45.0),   # Rear Plaza West (between striped merchant tents & giant anchor)
        (33, 225.00, 94.00, 4.90, 45.0),     # Rear Plaza South-East (between giant anchor & red warehouse)
        (34, 214.00, 127.00, 4.90, 180.0),   # Rear Plaza North (between player spawn & giant anchor / whale)
        (35, 184.00, 93.00, 4.90, -70.0),    # Rear Plaza South-West near merchant tents (was Z=12.89 on container!)
        (36, 256.00, 112.00, 4.90, 110.0),   # Rear Plaza East side
        (37, 226.00, 178.00, 4.90, 0.0),     # Harbor street south
        (38, 232.00, 214.00, 4.89, 180.0),   # Harbor street mid
        (39, 234.00, 236.00, 4.88, 90.0),    # Harbor street north
    ]
    for ep_no, ex, ey, ez, eyaw in new_eps:
        filtered.append(make_ep_obj(ep_no, ex, ey, ez, yaw_deg=eyaw))

    # 5. Preserved Sargoth Whaling / Maritime Landmarks — PROMINENT in Rear Plaza + Harbor!
    #    NOTE: spr_pirates_anchor mesh bbox Z:[+0.65, +1.70], so flush ground Z = ground_z - 0.65 * scale!
    whaling_additions = [
        # === GRAND REAR PLAZA CENTERPIECE (immediately visible in Screenshot #2!) ===
        # Iconic Giant Whaler Anchor (exact original Sargoth scale=3.84!) dead center in Rear Plaza:
        ("spr_pirates_anchor", 212.0, 104.0, 4.90 - 0.65 * 3.84, 35.0, 3.84, 3.84, 3.84),
        # Whale-oil casks, ale barrel, fishing nets & fish crates framing the Giant Anchor monument:
        ("spr_winery_huge_barrel", 207.2, 101.5, 4.90, 15.0, 1.0, 1.0, 1.0),
        ("spr_winery_huge_barrel", 206.5, 104.2, 4.90, 45.0, 1.0, 1.0, 1.0),
        ("spr_bugmans_ale_barrel", 216.2, 101.8, 4.90, 20.0, 1.0, 1.0, 1.0),
        ("spr_net_a", 215.5, 106.5, 6.45, 50.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", 214.5, 100.5, 4.90, 25.0, 1.1, 1.1, 1.1),
        ("spr_boxfish_01", 215.8, 100.2, 4.90, 10.0, 1.1, 1.1, 1.1),
        # Market stalls / fish crates right beside the Striped Merchant Tents (162..165, 99..112):
        ("spr_boxfish_01", 168.0, 114.2, 4.90, 85.0, 1.05, 1.05, 1.05),
        ("spr_boxfish_01", 168.2, 104.5, 4.90, 92.0, 1.05, 1.05, 1.05),
        ("spr_boxfish_01", 170.5, 96.5, 4.90, 75.0, 1.05, 1.05, 1.05),
        ("spr_barrel", 167.2, 115.2, 4.90, 0.0, 1.0, 1.0, 1.0),
        ("spr_barrel", 169.5, 95.8, 4.90, 30.0, 1.0, 1.0, 1.0),
        ("spr_net_a", 167.5, 103.0, 6.45, 90.0, 1.0, 1.0, 1.0),
        # PROMINENT Flensed Sperm Whale right in the Grand Rear Plaza / Main Axis (visible immediately from EP 0 & Plaza!):
        ("spr_k4_flensed_sperm_whale", 236.0, 118.0, 4.92, 120.0, 1.0, 1.0, 1.0),

        # === HARBOR & WATERFRONT WHALING STATION (Original Sargoth marine gear preserved) ===
        # Large Whaler Anchors at main harbor entrance, crane quay & wooden fishing pier (properly Z-grounded!):
        ("spr_pirates_anchor", 236.0, 152.0, 4.90 - 0.65 * 2.20, 115.0, 2.20, 2.20, 2.20),
        ("spr_pirates_anchor", 274.5, 304.0, 4.95 - 0.65 * 2.00, 35.0, 2.00, 2.00, 2.00),
        ("spr_pirates_anchor", 205.5, 303.0, 3.77 - 0.65 * 1.60, 210.0, 1.60, 1.60, 1.60),
        # 4 Original Sargoth Whaling Smallboats floating at exact sea waterline (Z = -0.25):
        ("spr_pirates_smallboat", 185.0, 314.5, -0.25, 20.0, 1.0, 1.0, 1.0),
        ("spr_pirates_smallboat", 206.5, 316.0, -0.25, 160.0, 1.0, 1.0, 1.0),
        ("spr_pirates_smallboat", 175.5, 232.0, -0.25, 85.0, 1.0, 1.0, 1.0),
        ("spr_pirates_smallboat", 265.0, 256.0, -0.25, 260.0, 1.0, 1.0, 1.0),
        # 2 Original Smallboat Oars resting cleanly on the low fishing landing (Z = +0.32):
        ("spr_pirates_smallboatoar", 193.8, 308.4, 0.38, 18.0, 1.0, 1.0, 1.0),
        ("spr_pirates_smallboatoar", 194.4, 308.7, 0.38, 25.0, 1.0, 1.0, 1.0),
        # Additional crane-dock whaling nets & barrels:
        ("spr_net_a", 198.5, 301.5, 5.30, 130.0, 1.0, 1.0, 1.0),
        ("spr_winery_huge_barrel", 286.0, 302.0, 4.95, 0.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", 197.2, 307.5, 0.33, 15.0, 1.0, 1.0, 1.0),
        # Shipwrecked hull in the outer northwest shoals:
        ("spr_pirates_shipwrecked", 78.0, 278.0, -0.50, 35.0, 0.55, 0.55, 0.55),
    ]
    for nm, x, y, z, yaw, sx, sy, sz in whaling_additions:
        filtered.append(make_prop_obj(spr_ids, nm, x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz))

    # 6. 4 Steamships from ACW & 1866 on the open sea surface (34m..97m clear of all docks!)
    steamships = [
        ("spr_paddle_steamer", 282.0, 218.0, 0.20, 15.0, 1.0, 1.0, 1.0),
        ("spr_steamboat", 238.0, 358.0, -2.95, 72.0, 0.85, 0.85, 0.85),
        ("spr_paddle_steam_ship", 140.0, 348.0, -0.45, 112.0, 0.72, 0.72, 0.72),
        ("spr_clipper_steamer", 336.0, 376.0, -0.35, 245.0, 0.68, 0.68, 0.68),
    ]
    for nm, x, y, z, yaw, sx, sy, sz in steamships:
        filtered.append(make_prop_obj(spr_ids, nm, x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz))

    n_obj, n_bytes = write_sco("scn_town_1_center.sco", magic, ver, filtered, tail, spr_ids)
    print(
        f"  [OK] scn_town_1_center.sco: {n_obj} objs ({n_bytes}B), stripped {s_itm} BW items & "
        f"{rm_ai_faces} container-top AI-mesh faces (kept {kept_ai_faces}), +{len(whaling_additions)} whaling props, +{len(steamships)} steamships"
    )


def build_town_1_tavern(spr_ids):
    """BGC Caribbean Port Tavern I + strip font.dds dummy spr_nsc_bgc_caribbean_capsule + EP 9 behind bar + EPs 16..19 + exit."""
    src = SCENEOBJ_DIR / "scn_lab_nav_bgc_tavern_1.sco"
    magic, ver, cnt, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, _, _, s_cap = remap_and_clean_objs(
        objs,
        spr_ids,
        strip_items=True,
        strip_flora=False,
        strip_props={"spr_nsc_bgc_caribbean_capsule"},
    )

    existing_eps = {o[4] for o in clean if o[0] == 1}
    if 9 not in existing_eps:
        clean.append(make_ep_obj(9, 45.07, 50.18, 2.46, yaw_deg=-90.0))

    extra_visitor_eps = [
        (16, 45.60, 51.66, 2.46, -90.0),
        (17, 45.95, 47.59, 2.46, -45.0),
        (18, 54.42, 53.14, 2.47, 180.0),
        (19, 48.06, 47.91, 2.46, 45.0),
    ]
    for ep_no, x, y, z, yaw in extra_visitor_eps:
        if ep_no not in existing_eps:
            clean.append(make_ep_obj(ep_no, x, y, z, yaw_deg=yaw))

    if not any(o[0] == 5 for o in clean):
        clean.append(make_passage_obj(4, 3, 53.19, 56.60, 3.20))

    n_obj, n_bytes = write_sco("scn_town_1_tavern.sco", magic, ver, clean, tail, spr_ids)
    print(f"  [OK] scn_town_1_tavern.sco: {n_obj} objs ({n_bytes}B), stripped {s_cap} BGC font-capsule dummy [BGC Tavern I]")


def build_town_1_prison(spr_ids):
    """Roverside 1920s Basement (rvr_city_basement_01 sf_indoors) + cellar lighting + prison EPs + exit."""
    objs = []
    props = [
        ("spr_tihr_nav_lantern_wall", -1.82, 0.20, 2.25, -90.0, 1.0, 1.0, 1.0),
        ("spr_tihr_nav_lantern_wall", 5.42, 0.40, 2.25, 90.0, 1.0, 1.0, 1.0),
        ("spr_tihr_nav_lantern_wall", 1.50, -3.55, 2.25, 0.0, 1.0, 1.0, 1.0),
        ("spr_light_red", 0.50, -0.50, 2.60, 0.0, 1.0, 1.0, 1.0),
        ("spr_light_red", 3.60, 1.60, 2.60, 0.0, 1.0, 1.0, 1.0),
        ("spr_tavern_barrel", -1.45, 2.75, 0.01, 15.0, 1.0, 1.0, 1.0),
        ("spr_tavern_barrel", -1.45, 1.80, 0.01, 60.0, 1.0, 1.0, 1.0),
        ("spr_tavern_barrel", 4.95, 2.55, 0.01, 120.0, 1.0, 1.0, 1.0),
        ("spr_candle_b", -1.45, 2.75, 0.96, 0.0, 1.0, 1.0, 1.0),
        ("spr_candle_b", 4.95, 2.55, 0.96, 0.0, 1.0, 1.0, 1.0),
        ("spr_box_a", 1.25, 2.85, 0.01, 10.0, 0.85, 0.85, 0.85),
        ("spr_box_a", -1.40, -3.10, 0.01, 40.0, 0.85, 0.85, 0.85),
        ("spr_bucket_b", 0.35, -3.15, 0.01, 0.0, 1.0, 1.0, 1.0),
        ("spr_bucket_b", 2.75, -3.10, 0.01, 30.0, 1.0, 1.0, 1.0),
        ("spr_straw_a", -0.95, -2.10, 0.01, 20.0, 0.85, 0.85, 0.85),
        ("spr_straw_a", 1.95, -2.50, 0.01, 100.0, 0.85, 0.85, 0.85),
    ]
    for nm, x, y, z, yaw, sx, sy, sz in props:
        objs.append(make_prop_obj(spr_ids, nm, x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz))

    objs.append(make_ep_obj(0, 3.65, 2.15, 0.05, yaw_deg=180.0))
    objs.append(make_passage_obj(7, 3, 3.65, 3.25, 1.05))

    prisoner_coords = [
        (-0.85, 1.20), (0.40, 1.25), (1.75, 1.15), (4.20, 1.00),
        (-0.85, 0.00), (0.45, 0.05), (1.80, 0.00), (3.10, 0.15),
        (-0.85, -1.20), (0.45, -1.15), (1.80, -1.20), (3.10, -1.10),
        (-0.55, -2.35), (0.85, -2.40), (2.25, -2.35), (3.40, -2.20),
    ]
    for idx, (px, py) in enumerate(prisoner_coords):
        yaw = math.degrees(math.atan2(3.65 - px, 2.15 - py))
        objs.append(make_ep_obj(16 + idx, px, py, 0.05, yaw_deg=-yaw))

    tail = struct.pack("<4I", 12, 0, 0, 0)
    n_obj, n_bytes = write_sco("scn_town_1_prison.sco", -717, 4, objs, tail, spr_ids)
    print(f"  [OK] scn_town_1_prison.sco: {n_obj} objs ({n_bytes}B) [Roverside 1920s Basement]")


def build_town_1_arena(spr_ids):
    """ACW Washington Union Arena (scn_town_8_arena) + EP 51 + exit passage."""
    src = ACW_SCO_DIR / "scn_town_8_arena.sco"
    magic, ver, cnt, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, _, _, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False)

    existing_eps = {o[4] for o in clean if o[0] == 1}
    if 51 not in existing_eps:
        clean.append(make_ep_obj(51, 102.5, 75.6, 2.51, yaw_deg=180.0))
    if not any(o[0] == 5 for o in clean):
        clean.append(make_passage_obj(6, 3, 103.5, 76.5, 2.60))

    n_obj, n_bytes = write_sco("scn_town_1_arena.sco", magic, ver, clean, tail, spr_ids)
    print(f"  [OK] scn_town_1_arena.sco: {n_obj} objs ({n_bytes}B) [ACW Washington USA Boxing Ring]")


def build_town_1_castle(spr_ids):
    """1866 El Paso Hotel Command Post (scn_town_10_castle) with double-sided walls/ceilings + exit passage."""
    src = U1866_SCO_DIR / "scn_town_10_castle.sco"
    magic, ver, cnt, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, s_flo, _ = remap_and_clean_objs(
        objs,
        spr_ids,
        strip_items=True,
        strip_flora=True,
        prop_remap={"spr_interior_ground_01": "spr_sgo_interior_ground_01"},
    )

    if not any(o[0] == 5 for o in clean):
        clean.append(make_passage_obj(2, 3, 9.45, -20.89, 1.30))

    n_obj, n_bytes = write_sco("scn_town_1_castle.sco", magic, ver, clean, tail, spr_ids)
    print(
        f"  [OK] scn_town_1_castle.sco: {n_obj} objs ({n_bytes}B), stripped {s_itm} 1866 items & {s_flo} flora "
        f"[El Paso Hotel HQ, double-sided walls+ceilings]"
    )


def build_town_1_store(spr_ids):
    """Roverside 1920s Storehouse (rvr_city_storehouse_01 sf_indoors) + EP 9 merchant + seafood & whaling trade props."""
    # Interior floor: X:[-4.58, +4.59], Y:[-3.10, +3.10], Z:0.00; Roof Z:5.17..6.75; East door at (4.65, -1.72)
    # Open corridors verified at 0.5m grid:
    #   - South door corridor:  Y in [-2.2, -1.5], X in [-4.2, +4.4]
    #   - Center main corridor: Y in [-0.7, +0.4], X in [-4.2, +4.4]
    #   - East front junction:  X in [+3.0, +4.4], Y in [-2.5, +2.5]
    objs = []

    # Warm warehouse lighting + seafood & maritime trade goods (100% clear of walkways!)
    props = [
        # Warm lighting along walls & overhead timber loft
        ("spr_tihr_nav_lantern_wall", 4.42, -0.20, 2.35, 90.0, 1.0, 1.0, 1.0),
        ("spr_tihr_nav_lantern_wall", -4.42, -0.20, 2.35, -90.0, 1.0, 1.0, 1.0),
        ("spr_tihr_nav_lantern_wall", 0.50, 2.95, 2.45, 180.0, 1.0, 1.0, 1.0),
        ("spr_light_red", 2.00, -0.50, 3.60, 0.0, 1.0, 1.0, 1.0),
        ("spr_light_red", -1.80, -0.50, 3.60, 0.0, 1.0, 1.0, 1.0),
        # Fish crates (spr_boxfish_01, top Z = +0.71) beside merchant & alcoves
        ("spr_boxfish_01", 2.15, -0.95, 0.01, 10.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", 2.15, 0.75, 0.01, -10.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", -2.40, -0.95, 0.01, 5.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", -3.65, -2.45, 0.01, 80.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", -3.65, 0.85, 0.01, 90.0, 1.0, 1.0, 1.0),
        ("spr_boxfish_01", 1.55, 1.55, 0.01, 0.0, 1.0, 1.0, 1.0),
        # Fresh & smoked fish arrayed on the front fish crates right beside Merchant EP 9 (Z = 0.74)
        ("spr_fish_a", 2.00, -0.95, 0.74, 25.0, 1.35, 1.35, 1.35),
        ("spr_fish_a", 2.30, -0.90, 0.74, -15.0, 1.35, 1.35, 1.35),
        ("spr_fish_roasted_a", 2.15, -1.05, 0.74, 40.0, 1.35, 1.35, 1.35),
        ("spr_fish_a", 2.00, 0.72, 0.74, -20.0, 1.35, 1.35, 1.35),
        ("spr_fish_roasted_a", 2.30, 0.78, 0.74, 15.0, 1.35, 1.35, 1.35),
        ("spr_fish_a", 1.55, 1.55, 0.74, 10.0, 1.35, 1.35, 1.35),
        # Salted provisions, whale-oil barrels, fishing nets & corner maritime anchor
        ("spr_salt_pork", 2.85, 1.75, 0.53, 20.0, 1.0, 1.0, 1.0),
        ("spr_salt_pork", -3.70, 1.80, 0.53, -25.0, 1.0, 1.0, 1.0),
        ("spr_salt_pork", -1.00, -2.55, 0.53, 45.0, 1.0, 1.0, 1.0),
        ("spr_tavern_barrel", 3.75, 2.35, 0.01, 15.0, 1.0, 1.0, 1.0),
        ("spr_tavern_barrel", 2.85, 2.45, 0.01, 60.0, 1.0, 1.0, 1.0),
        ("spr_tavern_barrel", -3.85, -1.20, 0.01, 30.0, 1.0, 1.0, 1.0),
        ("spr_net_a", -4.42, -0.25, 1.60, 90.0, 1.0, 1.0, 1.0),
        ("spr_net_a", 4.42, 1.15, 1.60, -90.0, 1.0, 1.0, 1.0),
        ("spr_pirates_anchor", 4.05, 2.05, 0.01 - 0.65 * 1.10, -40.0, 1.10, 1.10, 1.10),
    ]
    for nm, x, y, z, yaw, sx, sy, sz in props:
        objs.append(make_prop_obj(spr_ids, nm, x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz))

    # EP 0: Player enters just inside the east storehouse door facing west (+90 deg)
    objs.append(make_ep_obj(0, 3.85, -1.72, 0.05, yaw_deg=90.0))
    # Exit Passage (v1=5, v2=3) right at the east storehouse door
    objs.append(make_passage_obj(5, 3, 4.55, -1.72, 1.05))
    # EP 9: Sargoth Seafood Merchant standing in the wide center corridor facing east toward the player
    objs.append(make_ep_obj(9, 1.25, -0.15, 0.05, yaw_deg=-75.0))

    tail = struct.pack("<4I", 12, 0, 0, 0)
    n_obj, n_bytes = write_sco("scn_town_1_store.sco", -717, 4, objs, tail, spr_ids)
    print(f"  [OK] scn_town_1_store.sco: {n_obj} objs ({n_bytes}B) [Roverside 1920s Storehouse + EP 9 + {len(props)} seafood/lighting props]")


def build_orizaba_hamlet(spr_ids):
    """1866_Ultimate_WB fixed Orizaba Mountain Hamlet (scn_oa_village_4: flora 71->60) -> scn_lab_oa_orizaba_hamlet.sco."""
    src = U1866_SCO_DIR / "scn_oa_village_4.sco"
    magic, ver, cnt, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, _, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=81)

    n_obj, n_bytes = write_sco("scn_lab_oa_orizaba_hamlet.sco", magic, ver, clean, tail, spr_ids)
    print(
        f"  [OK] scn_lab_oa_orizaba_hamlet.sco: {n_obj} objs ({n_bytes}B), stripped {s_itm} 1860s items "
        f"[Orizaba Mountain Hamlet, flora 71->60 + safe terrain seed]"
    )


def main():
    print("[Sargoth Overhaul Injector v2] Starting...")
    spr_ids = load_spr_ids()
    archive_originals()
    build_town_1_center(spr_ids)
    build_town_1_tavern(spr_ids)
    build_town_1_prison(spr_ids)
    build_town_1_arena(spr_ids)
    build_town_1_castle(spr_ids)
    build_town_1_store(spr_ids)
    build_orizaba_hamlet(spr_ids)
    print("[Sargoth Overhaul Injector v2] All 7 scenes built & verified!")


if __name__ == "__main__":
    main()
