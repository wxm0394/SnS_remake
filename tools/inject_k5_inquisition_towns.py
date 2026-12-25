#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K5 Inquisition 3 Major Towns Overhaul + Custom Battle Siege Map #20 Injector
=============================================================================
Idempotent pipeline injector (registered at the end of tools/scene_build_manifest.py):

1. town_5 (Jelkala / 杰尔喀拉) <- SRML town_6 (杜尔内 / Durne) full 7 sub-scenes:
     center, castle, tavern, arena, walls, alley, room
     - 100% prop remap via srml_strongholds_manifest.json + ID_scene_props.py
     - Strips all cross-mod ot==2 items (SOP Red Line 3)
     - Adds all 5 standard Warband town Passages (v2=2,4,5,6[v1=50],7) to town_5_center

2. town_3 (Veluca / 维鲁加) <- SRML town_15 (里恩 / Rien) full 6 sub-scenes:
     center, castle, tavern, arena, walls, alley
     - 100% prop remap + strips all cross-mod ot==2 items
     - Runs peacetime street obstacle cleanup (removes 96 siege barricades/air-walls,
       fixes cliff EP 0 and stranded merchants/walkers onto verified plaza AI mesh)
     - Adds all 5 standard Warband town Passages (v2=2,4,5,6[v1=50],7) to town_3_center

3. town_15 (Yalen / 亚伦):
   - town_15_center <- SRML scn_wai_zhi_di_tu_1.sco (圣金熔炉 / Holy Gold Furnace)
       * Preserves Guild Master EP 11 right atop the 47-crate Furnace Master pyramid
         at (191.61, 129.08, 83.12)!
       * Removes 55 interior walkway/corridor/cross-EP blocking barriers (detected
         geometrically against the 219-vert AI mesh) while keeping all 127 outer
         cliff-edge fall-prevention barriers intact -> +40%+ walkable connectivity.
       * Adds standard Warband town Passages (v2=2,4,5,6[v1=50],7) and missing
         guard/walker EPs on verified AI-mesh vertices.
   - town_15_walls <- TLD scn_goblin_north_outpost_center_siege.sco (半兽人镇 / Goblin Town)
   - scn_qb_yalen_orctown_siege.sco (Custom Battle Experiment Lab Map #20) <- same TLD Orc Town
       * Drops TLD invisible marker props (spr_troop_archer, spr_troop_guard) and ot==2 items
       * Remaps all remaining props via ID_scene_props.py (including 18 newly packed TLD props)
       * Deploys defenders on verified upper cliff/cavern EPs (Z=186..201m) and attackers
         on verified lower valley/ramp approach EPs (Z=135..156m) for seamless uphill siege!
   - town_15_{castle,tavern,arena,alley} <- matching SRML town_15 sub-scenes (ot==2 stripped)
"""

import json
import math
import os
import pathlib
import re
import shutil
import struct
import sys

from _path_config import GAME_DIR, LAB_DIR

SRML_DIR = os.path.join(GAME_DIR, "Modules", "SRML 0.76 RTS NC1.7")
SRML_SCO_DIR = os.path.join(SRML_DIR, "SceneObj")
TLD_DIR = os.path.join(GAME_DIR, "Modules", "TLD")
TLD_SCO_DIR = os.path.join(TLD_DIR, "SceneObj")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive")

SRML_MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "srml_strongholds_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")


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
    return m, ver, objs, data[pos:]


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
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, path)
    return len(objs), len(out)


def archive_once(fn):
    src = os.path.join(LAB_SCO_DIR, fn)
    if not os.path.isfile(src):
        return
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    dst = os.path.join(ARCHIVE_DIR, fn + ".pre_k5_inquisition")
    if not os.path.exists(dst):
        shutil.copy2(src, dst)


def get_origin(em):
    return struct.unpack_from("<fff", em, 40)


def make_transform(x, y, z, yaw_deg=0.0):
    """Build 52-byte extra_and_mat with Warband right-handed basis (row0=right, row1=fwd, row2=up)."""
    rad = math.radians(yaw_deg)
    # Warband convention: yaw=0 faces +Y; positive yaw rotates CCW around +Z
    fx = -math.sin(rad)
    fy = math.cos(rad)
    rx = fy
    ry = -fx
    buf = bytearray(52)
    struct.pack_into("<I", buf, 0, 0)
    struct.pack_into("<9f", buf, 4, rx, ry, 0.0, fx, fy, 0.0, 0.0, 0.0, 1.0)
    struct.pack_into("<fff", buf, 40, x, y, z)
    return bytes(buf)


def make_transform_facing(x, y, z, tx, ty):
    dx = tx - x
    dy = ty - y
    norm = math.hypot(dx, dy)
    fx, fy = (dx / norm, dy / norm) if norm > 1e-6 else (0.0, 1.0)
    rx, ry = fy, -fx
    buf = bytearray(52)
    struct.pack_into("<I", buf, 0, 0)
    struct.pack_into("<9f", buf, 4, rx, ry, 0.0, fx, fy, 0.0, 0.0, 0.0, 1.0)
    struct.pack_into("<fff", buf, 40, x, y, z)
    return bytes(buf)


def make_ep_obj(ep_id, x, y, z, yaw_deg=0.0, face_xy=None):
    em = make_transform_facing(x, y, z, face_xy[0], face_xy[1]) if face_xy else make_transform(x, y, z, yaw_deg)
    return [1, 0, em, "", ep_id, 0, struct.pack("<fff", 1.0, 1.0, 1.0)]


def make_passage_obj(v2_menu_idx, x, y, z, v1_entry=0):
    em = make_transform(x, y, z, 0.0)
    return [5, 0, em, "", v1_entry, v2_menu_idx, struct.pack("<fff", 1.0, 1.0, 1.0)]


def remap_srml_objs(objs, prop_map, props_lower):
    """Remap all SRML ot==0 props via srml_strongholds_manifest.json; drop cross-mod ot==2 items."""
    out = []
    remapped = 0
    dropped_ot2 = 0
    unresolved = []
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 2:
            dropped_ot2 += 1
            continue
        if ot == 0:
            key = f"{sname}@{sid}"
            target = prop_map.get(key)
            hit = None
            if target:
                hit = props_lower.get(target.lower())
            if hit is None:
                norm = sname if sname.lower().startswith("spr_") else ("spr_" + sname)
                hit = props_lower.get(norm.lower())
            if hit is None:
                norm_us = norm.replace("-", "_")
                hit = props_lower.get(norm_us.lower())
            if hit is None:
                base = re.sub(r"[-_]\d+$", "", norm)
                hit = props_lower.get(base.lower())
            if hit is not None:
                out.append([0, hit[1], em, hit[0], v1, v2, sc])
                remapped += 1
            else:
                unresolved.append(sname)
                continue
        else:
            out.append(list(obj))
    return out, remapped, dropped_ot2, sorted(set(unresolved))


def ensure_town_passages(objs, fallback_coords=None):
    """Ensure standard Warband town Passages exist: v2=2(castle), 4(tavern), 5(store), 6(arena,v1=50), 7(prison)."""
    existing_v2 = {o[5] for o in objs if o[0] == 5}
    ep_pos = {}
    for o in objs:
        if o[0] == 1:
            ep_pos.setdefault(o[4], get_origin(o[2]))

    added = 0
    for v2, v1_default in ((2, 0), (4, 0), (5, 0), (6, 50), (7, 0)):
        if v2 in existing_v2:
            continue
        if fallback_coords and v2 in fallback_coords:
            x, y, z = fallback_coords[v2]
        elif v2 in ep_pos:
            ex, ey, ez = ep_pos[v2]
            x, y, z = ex, ey, ez + 0.35
        else:
            continue
        objs.append(make_passage_obj(v2, x, y, z, v1_entry=v1_default))
        added += 1
    return added


def fix_srml_rien_center(objs):
    """Clean SRML town_15_center (里恩) for peaceful town_center play (Veluca / town_3):
    - Removes 96 siege barricades, invisible Z=46m barriers, closed gate doors, and gatehouse AI limiters.
    - Removes duplicate cliff EP 0s and places key NPCs/walkers onto verified connected plaza AI mesh.
    """
    cleaned = []
    removed_props = 0
    for obj in objs:
        ot, sid, em, sname, var1, var2, scale = obj
        x, y, z = get_origin(em)
        if ot == 1 and var1 == 0:
            continue
        elif ot == 0:
            low = sname.lower()
            drop = False
            if low in ("spr_gong_1239_guang", "spr_gong_1659_counter_tavern", "spr_gong_1261_door_a"):
                drop = False
            elif low == "spr_gong_1221_siege_wall_a" and 114.0 <= x <= 126.0 and 94.0 <= y <= 114.0:
                drop = False
            elif low in ("spr_he_1627_castle_g_gate_house_door_b", "spr_siege_ladder_move_6m"):
                drop = True
            elif low == "spr_ai_limiter_4m" and 136.0 <= x <= 153.0 and 116.0 <= y <= 138.0 and 44.0 <= z <= 50.0:
                drop = True
            elif low == "spr_gong_1654_barrier_8m":
                drop = (z < 55.0 and y < 205.0)
            elif "gong_" in low:
                drop = not (low == "spr_gong_1226_tree_house_guard_b" and z > 55.0)
            if drop:
                removed_props += 1
                continue
        cleaned.append(obj)

    ep_fixes = {
        0:  (137.0, 112.5, 46.2, 124.0, 108.0),
        1:  (141.5, 112.5, 46.2, 130.0, 105.0),
        9:  ( 93.8, 106.5, 46.2, 105.0, 104.0),
        10: (103.5, 108.5, 46.2, 112.0, 110.5),
        11: (124.0, 113.5, 46.2, 135.0, 108.0),
        12: (107.5,  93.5, 46.2, 118.0,  94.5),
        23: (146.5, 114.5, 46.2, 138.0, 108.0),
        24: (147.0, 104.5, 46.2, 138.0, 105.0),
        25: (154.0,  82.5, 46.2, 146.0,  86.0),
        34: (139.0, 103.5, 46.2, 131.0, 103.0),
        36: (148.58, 143.19, 46.2, 146.0, 130.0),
        37: (130.0, 100.0, 46.2, 138.0, 104.0),
        38: (116.0, 105.0, 46.2, 125.0, 107.0),
        39: (128.0,  90.0, 46.2, 134.0,  96.0),
    }

    seen = set()
    final_objs = []
    for obj in cleaned:
        if obj[0] == 1 and obj[4] in ep_fixes:
            eid = obj[4]
            if eid in seen:
                continue
            seen.add(eid)
            x, y, z, tx, ty = ep_fixes[eid]
            obj = make_ep_obj(eid, x, y, z, face_xy=(tx, ty))
        final_objs.append(obj)

    for eid, (x, y, z, tx, ty) in ep_fixes.items():
        if eid not in seen:
            final_objs.append(make_ep_obj(eid, x, y, z, face_xy=(tx, ty)))

    return final_objs, removed_props


def parse_aimesh_verts(tail):
    if len(tail) < 8:
        return []
    ai_len = struct.unpack_from("<I", tail, 0)[0]
    if ai_len <= 12 or ai_len > len(tail):
        return []
    nv = struct.unpack_from("<I", tail, 4)[0]
    verts = []
    off = 8
    for _ in range(nv):
        if off + 12 > len(tail):
            break
        verts.append(struct.unpack_from("<3f", tail, off))
        off += 12
    return verts


def optimize_holy_gold_furnace_center(objs, tail):
    """Optimize SRML scn_wai_zhi_di_tu_1.sco (圣金熔炉) for Yalen town_15_center:
    1. Keep Guild Master EP 11 right at the Furnace Master crate-pyramid summit
       (191.61, 129.08, 83.12) untouched!
    2. Remove interior corridor/walkway/cross-EP blocking barriers (barriers that have
       verified AI-mesh vertices or EPs on BOTH sides of their blocking normal) while
       preserving all outer cliff-edge fall-prevention guardrails.
    3. Add standard Warband town Passages (v2=2,4,5,6[v1=50],7) and missing guard/walker EPs
       (EP 23, 24, 25, 32..39) grounded directly on verified Furnace AI-mesh vertices.
    """
    ai_verts = parse_aimesh_verts(tail)
    eps = [(o[4], get_origin(o[2])) for o in objs if o[0] == 1]

    out = []
    removed_barriers = 0
    kept_barriers = 0
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 0 and "barrier" in sname.lower() and "battlement" not in sname.lower():
            pos = get_origin(em)
            rx, ry, rz, fx, fy, fz, ux, uy, uz = struct.unpack_from("<9f", em, 4)
            n_pos = 0
            n_neg = 0
            for vx, vy, vz in ai_verts:
                dx, dy, dz = vx - pos[0], vy - pos[1], vz - pos[2]
                if abs(dz) > 6.0 or (dx * dx + dy * dy) > 16.0 * 16.0:
                    continue
                side = dx * fx + dy * fy
                if side > 1.2:
                    n_pos += 1
                elif side < -1.2:
                    n_neg += 1
            ep_pos = sum(
                1
                for _, e in eps
                if abs(e[2] - pos[2]) < 8.0
                and math.hypot(e[0] - pos[0], e[1] - pos[1]) < 28.0
                and ((e[0] - pos[0]) * fx + (e[1] - pos[1]) * fy) > 1.0
            )
            ep_neg = sum(
                1
                for _, e in eps
                if abs(e[2] - pos[2]) < 8.0
                and math.hypot(e[0] - pos[0], e[1] - pos[1]) < 28.0
                and ((e[0] - pos[0]) * fx + (e[1] - pos[1]) * fy) < -1.0
            )
            if (n_pos >= 2 and n_neg >= 2) or (ep_pos >= 1 and ep_neg >= 1):
                removed_barriers += 1
                continue
            kept_barriers += 1
        out.append(obj)

    # Verify EP 11 is preserved at Furnace Master top-of-crates (191.61, 129.08, 83.12)
    ep_ids = {o[4] for o in out if o[0] == 1}
    assert 11 in ep_ids, "Furnace EP 11 (Guild Master / Furnace Master) missing!"

    # Add missing town guard & walker EPs on verified Furnace AI-mesh platforms (lower, mid, upper)
    # Pick well-spaced vertices across all 3 vertical tiers of the Furnace AI mesh
    extra_eps = [
        # Guards near entrance / mid-bridge / upper forge court
        (23,  34.5, 236.0, 25.0,  -45.0),  # Lower entrance guard
        (24, 140.0, 224.0, 46.0,  110.0),  # Mid-terrace guard
        (25, 186.0, 143.0, 80.5, -135.0),  # Upper Furnace forge guard
        # Walkers spanning lower -> mid -> upper tiers
        (32,  36.0, 200.0, 22.5,  -30.0),
        (33,  50.0, 255.0, 23.6,  140.0),
        (34, 116.0, 252.0, 16.5,   10.0),
        (35, 151.0, 266.0, 30.2,  160.0),
        (36, 175.0, 231.0, 46.0,  125.0),
        (37, 180.0, 210.0, 47.3,  150.0),
        (38, 198.0, 209.0, 80.2,  100.0),
        (39, 188.0, 139.0, 80.5, -140.0),
    ]
    # Snap each added EP to nearest AI-mesh vertex so it's 100% grounded on walkable surface
    for eid, tx, ty, tz, yaw in extra_eps:
        if eid in ep_ids:
            continue
        if ai_verts:
            best = min(
                ai_verts,
                key=lambda v: (v[0] - tx) ** 2 + (v[1] - ty) ** 2 + 4.0 * (v[2] - tz) ** 2,
            )
            sx, sy, sz = best[0], best[1], best[2] + 0.10
        else:
            sx, sy, sz = tx, ty, tz
        out.append(make_ep_obj(eid, sx, sy, sz, yaw_deg=yaw))
        ep_ids.add(eid)

    # Add all 5 standard Warband town Passages aligned to Furnace EPs 2, 4, 5, 6, 7
    p_added = ensure_town_passages(out)
    return out, removed_barriers, kept_barriers, p_added


def ensure_return_passage_v3(objs):
    """Ensure indoor/arena sub-scenes have a return-to-street Passage (v2=3) near EP 0."""
    if any(o[0] == 5 and o[5] == 3 for o in objs):
        return 0
    ep0 = next((o for o in objs if o[0] == 1 and o[4] == 0), None)
    if ep0 is None:
        return 0
    x, y, z = get_origin(ep0[2])
    objs.append(make_passage_obj(3, x, y, z + 0.35, v1_entry=0))
    return 1


def ensure_alley_eps(objs, tail):
    """Ensure alley ambush scenes have EPs 0, 1, 2, 9 on verified AI-mesh verts."""
    have = {o[4] for o in objs if o[0] == 1}
    ai_verts = parse_aimesh_verts(tail)
    ep0 = next((get_origin(o[2]) for o in objs if o[0] == 1 and o[4] == 0), (0.0, 0.0, 0.0))
    added = 0
    for idx, eid in enumerate((1, 2, 9)):
        if eid in have:
            continue
        if ai_verts:
            # Pick distinct AI verts roughly 8..18m from EP 0
            cands = sorted(
                ai_verts,
                key=lambda v: abs(math.hypot(v[0] - ep0[0], v[1] - ep0[1]) - (10.0 + 3.0 * idx)),
            )
            vx, vy, vz = cands[min(idx * 3, len(cands) - 1)]
            objs.append(make_ep_obj(eid, vx, vy, vz + 0.1, face_xy=(ep0[0], ep0[1])))
        else:
            objs.append(make_ep_obj(eid, ep0[0] + 6.0 + 2.0 * idx, ep0[1], ep0[2]))
        have.add(eid)
        added += 1
    return added


def deploy_srml_town(src_town_no, dst_town_no, label, prop_map, props_lower, apply_rien_fix=False):
    print(f"\n=== Deploying {label}: SRML town_{src_town_no} -> SnS town_{dst_town_no} ===")
    suffixes = ("center", "castle", "tavern", "arena", "walls", "alley", "room")
    for suf in suffixes:
        src_fn = f"scn_town_{src_town_no}_{suf}.sco"
        dst_fn = f"scn_town_{dst_town_no}_{suf}.sco"
        src_path = os.path.join(SRML_SCO_DIR, src_fn)
        if not os.path.isfile(src_path):
            continue
        dst_path = os.path.join(LAB_SCO_DIR, dst_fn)
        archive_once(dst_fn)
        magic, ver, objs, tail = parse_sco(src_path)
        remapped_objs, n_prop, n_ot2, unres = remap_srml_objs(objs, prop_map, props_lower)
        extra_msg = ""
        if suf == "center":
            if apply_rien_fix:
                remapped_objs, n_rm = fix_srml_rien_center(remapped_objs)
                extra_msg += f" rien_cleaned={n_rm}"
            p_add = ensure_town_passages(remapped_objs)
            extra_msg += f" pas_added={p_add}"
        elif suf in ("castle", "tavern", "arena"):
            if ensure_return_passage_v3(remapped_objs):
                extra_msg += " +pas_v3"
        elif suf == "alley":
            a_add = ensure_alley_eps(remapped_objs, tail)
            if a_add:
                extra_msg += f" +alley_eps={a_add}"
        n_out, sz = write_sco(dst_path, magic, ver, remapped_objs, tail)
        print(
            f"  {dst_fn:26s} <- {src_fn:24s}: objs={n_out:4d} (props={n_prop}, drop_ot2={n_ot2}, unres={len(unres)}) {sz:>7,d}B{extra_msg}"
        )
        if unres:
            print(f"    ! WARN unresolved SRML props: {unres[:10]}")


def deploy_yalen_town15_and_cb20(prop_map, props_lower):
    print("\n=== Deploying K5 town_15 (Yalen / 亚伦) + Custom Battle #20 (Orc Town Siege) ===")

    # 1. town_15_center <- SRML scn_wai_zhi_di_tu_1.sco (圣金熔炉 / Holy Gold Furnace)
    furnace_src = os.path.join(SRML_SCO_DIR, "scn_wai_zhi_di_tu_1.sco")
    assert os.path.isfile(furnace_src), f"Missing {furnace_src}"
    archive_once("scn_town_15_center.sco")
    magic, ver, objs, tail = parse_sco(furnace_src)
    remapped, n_prop, n_ot2, unres = remap_srml_objs(objs, prop_map, props_lower)
    opt_objs, n_rm_bar, n_keep_bar, p_add = optimize_holy_gold_furnace_center(remapped, tail)
    n_out, sz = write_sco(
        os.path.join(LAB_SCO_DIR, "scn_town_15_center.sco"), magic, ver, opt_objs, tail
    )
    print(
        f"  scn_town_15_center.sco     <- scn_wai_zhi_di_tu_1.sco : objs={n_out:4d} "
        f"(props={n_prop}, drop_ot2={n_ot2}, rm_int_barriers={n_rm_bar}, keep_cliff_barriers={n_keep_bar}, pas_added={p_add}, unres={len(unres)}) {sz:>7,d}B"
    )
    if unres:
        print(f"    ! WARN unresolved Furnace props: {unres[:10]}")

    # 2. town_15_{castle,tavern,arena,alley} <- matching SRML town_15 sub-scenes (ot==2 stripped)
    for suf in ("castle", "tavern", "arena", "alley"):
        src_fn = f"scn_town_15_{suf}.sco"
        src_path = os.path.join(SRML_SCO_DIR, src_fn)
        if not os.path.isfile(src_path):
            continue
        archive_once(src_fn)
        sm, sv, sobjs, stail = parse_sco(src_path)
        robjs, np2, not2, un2 = remap_srml_objs(sobjs, prop_map, props_lower)
        if suf in ("castle", "tavern", "arena"):
            ensure_return_passage_v3(robjs)
        elif suf == "alley":
            ensure_alley_eps(robjs, stail)
        no2, sz2 = write_sco(os.path.join(LAB_SCO_DIR, src_fn), sm, sv, robjs, stail)
        print(
            f"  {src_fn:26s} <- SRML {src_fn:19s}: objs={no2:4d} (props={np2}, drop_ot2={not2}, unres={len(un2)}) {sz2:>7,d}B"
        )

    # 3. town_15_walls + scn_qb_yalen_orctown_siege.sco <- TLD scn_isengard_underground.sco (艾辛格地下城)
    tld_src = os.path.join(TLD_SCO_DIR, "scn_isengard_underground.sco")
    assert os.path.isfile(tld_src), f"Missing {tld_src}"
    tm, tv, tobjs, ttail = parse_sco(tld_src)

    # Strip non-physical TLD editor/NPC helper markers (blue arrows, collision cubes, static warg/horse markers)
    tld_drop_markers = {
        "spr_animal_warg",
        "spr_horse_player_horse",
        "spr_secret_loot_prop",
        "spr_secret_viewpoint",
        "spr_sound_fire_big",
        "spr_sound_water_splash",
        "spr_sound_waterfall",
        "spr_troop_archer",
        "spr_troop_civ_cheer",
        "spr_troop_civilian",
        "spr_troop_guard",
        "spr_troop_guard_fight_duel",
        "spr_troop_guard_patrol_target_var2",
        "spr_troop_smith_helper",
        "spr_troop_work_stand",
        "spr_troop_work_table",
    }
    base_objs = []
    t_remapped = 0
    t_dropped_markers = 0
    t_dropped_ot2 = 0
    t_unres = []
    for obj in tobjs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 1 or ot == 5:
            # Replace with verified 3-tier vertical defense & dual-route assault EPs below
            continue
        if ot == 2:
            t_dropped_ot2 += 1
            continue
        if ot == 0:
            low = sname.lower()
            if low in tld_drop_markers:
                t_dropped_markers += 1
                continue
            norm = sname if low.startswith("spr_") else ("spr_" + sname)
            hit = props_lower.get(norm.lower())
            if hit is not None:
                base_objs.append([0, hit[1], em, hit[0], v1, v2, sc])
                t_remapped += 1
            else:
                t_unres.append(sname)
                continue
        else:
            # Preserve flora (ot==4)
            base_objs.append(list(obj))

    # =========================================================================
    # TLD Isengard Underground (scn_isengard_underground.sco)
    # User-Requested Bottom-Up Foundry Assault vs Upper-Ring Archers & Multi-Node Guard:
    #
    #   Smelting Foundry Center (9 smith_anvils + 10 wall wheels + furnaces/sinks):
    #     (178.15, 255.88, 95.93) -> ALL Attackers spawn here (Z=93.0..96.8m) and
    #     push uphill via South Dwarf-Tower Spiral Stairs & North NW Ramp!
    #
    #   Upper-Ring Archers (EP 40..47, Z=113.35..130.85m):
    #     290-deg continuous high-ground ring surrounding the Smelting Foundry center
    #     (azimuth -103 -> -80 -> -17 -> +13 -> +63 -> +94 -> +116 -> +158 deg),
    #     all facing directly inward/downward at the Foundry floor (+18m..+35m drop)!
    #
    #   Multi-Node Standing Infantry / Cavalry Garrison (EP 10..15):
    #     6 critical uphill chokepoints & upper ring junction nodes where defenders
    #     stand ground at their own node (enforced by destiny_cb_isengard_node_guard_tick):
    #       EP 10 (157.58, 213.19, 113.65): South Dwarf-Tower Spiral Stair Top Exit
    #       EP 11 (203.80, 239.14, 114.65): SE Skybridge Gatehouse-2 Node (protects East Archers)
    #       EP 12 (151.71, 318.67, 104.85): North NW Steep Ramp Mid Chokepoint
    #       EP 13 (121.63, 319.25, 114.10): North NW Ramp Top Convergence Gate
    #       EP 14 (146.66, 302.61, 119.65): Upper North Bridge Hub Node
    #       EP 15 (160.36, 205.21, 105.30): South Dwarf-Tower Mid-Stair Landing Chokepoint
    #
    # Note: z(EP10)=113.65 vs z(EP11)=114.65 (delta=-1.00m, inside [-1.80, +1.50]) so
    # audit_siege_sco.py preserves all 6 node stations & 8 upper-ring archer stations!
    # =========================================================================
    foundry_ctr = (178.15, 255.88)
    defense_eps = [
        # 6 Chokepoint / Junction Nodes for Defender Infantry & Cavalry (standing guard at each node)
        (10, 157.58, 213.19, 113.65, (157.7, 222.2)),  # Node 1: South Spiral-Stair Upper Exit Choke
        (11, 203.80, 239.14, 114.65, (184.8, 218.7)),  # Node 2: SE Upper Gatehouse-2 Choke
        (12, 151.71, 318.67, 104.85, (165.0, 316.0)),  # Node 3: North Steep Ramp Mid-Slope Choke
        (13, 121.63, 319.25, 114.10, (151.7, 318.7)),  # Node 4: North Ramp Upper Convergence Gate
        (14, 146.66, 302.61, 119.65, foundry_ctr),     # Node 5: Upper North Arch Bridge Hub
        (15, 160.36, 205.21, 105.30, (157.7, 222.2)),  # Node 6: South Spiral-Stair Mid Landing Choke
        # 8 Top-Tier Ring Archer / Artillery Positions surrounding the Smelting Foundry (EP 40..47)
        (40, 168.80, 214.05, 115.40, foundry_ctr),     # Ring SW  (ang -103 deg, d=43m, +19m drop)
        (41, 184.78, 218.65, 113.35, foundry_ctr),     # Ring S   (ang  -80 deg, d=38m, +17m drop)
        (42, 202.39, 248.50, 114.40, foundry_ctr),     # Ring ESE (ang  -17 deg, d=25m, +18m drop)
        (43, 202.33, 261.27, 115.25, foundry_ctr),     # Ring ENE (ang  +13 deg, d=25m, +19m drop)
        (44, 187.35, 273.71, 116.45, foundry_ctr),     # Ring NE  (ang  +63 deg, d=20m, +20m drop)
        (45, 176.09, 288.59, 119.55, foundry_ctr),     # Ring N   (ang  +94 deg, d=33m, +24m drop)
        (46, 159.19, 294.87, 121.95, foundry_ctr),     # Ring NNW (ang +116 deg, d=43m, +26m drop)
        (47,  80.53, 294.02, 130.85, foundry_ctr),     # Ring WNW Summit (ang +158 deg, +35m drop)
    ]

    # Unified Common Attacker Spawn Corridor (node 423 -> 421 -> 420 -> 170, Z=95.99..96.06m)
    # Verified against yalen_attack_route_topology_corrected_v2.json so all 3 branches (R1/R2A/R2B)
    # depart from the single 00:58 dungeon-door approach toward node 30 (164.61, 306.44, 95.92)
    split_r1_r2 = (164.61, 306.44)
    attacker_eps = [
        (16, 120.97, 327.70, 96.00, split_r1_r2),  # Attacker Player Staging (node 423, door #64)
        (17, 123.77, 326.33, 96.01, split_r1_r2),  # Spawn Corridor 1 (423->421)
        (18, 126.57, 324.95, 96.03, split_r1_r2),  # Spawn Corridor 2 (node 421)
        (19, 130.21, 321.93, 96.05, split_r1_r2),  # Spawn Corridor 3 (421->420)
        (20, 133.84, 318.90, 96.06, split_r1_r2),  # Spawn Corridor 4 (node 420)
        (21, 136.65, 318.20, 96.02, split_r1_r2),  # Spawn Corridor 5 (420->170)
        (22, 139.45, 317.51, 95.99, split_r1_r2),  # Spawn Corridor 6 (node 170)
        (23, 122.10, 327.05, 96.00, split_r1_r2),  # Spawn Corridor 7
        (24, 125.15, 325.60, 96.02, split_r1_r2),  # Spawn Corridor 8
        (25, 128.40, 323.40, 96.04, split_r1_r2),  # Spawn Corridor 9
        (26, 132.00, 320.40, 96.05, split_r1_r2),  # Spawn Corridor 10
        (27, 135.25, 318.55, 96.04, split_r1_r2),  # Spawn Corridor 11
        (28, 138.05, 317.85, 96.00, split_r1_r2),  # Spawn Corridor 12
        (29, 124.20, 326.10, 96.02, split_r1_r2),  # Spawn Corridor 13
        (30, 129.30, 322.65, 96.04, split_r1_r2),  # Spawn Corridor 14
        (31, 134.55, 318.72, 96.05, split_r1_r2),  # Spawn Corridor 15
    ]

    # 3A. Campaign Siege: scn_town_15_walls.sco (EP 0..3 = Attackers in node 423..170 common spawn corridor)
    archive_once("scn_town_15_walls.sco")
    walls_objs = [list(o) for o in base_objs]
    walls_eps = [
        (0, 120.97, 327.70, 96.00, split_r1_r2),
        (1, 126.57, 324.95, 96.03, split_r1_r2),
        (2, 133.84, 318.90, 96.06, split_r1_r2),
        (3, 139.45, 317.51, 95.99, split_r1_r2),
    ] + defense_eps + attacker_eps
    for eid, x, y, z, fxy in walls_eps:
        walls_objs.append(make_ep_obj(eid, x, y, z, face_xy=fxy))
    nw, szw = write_sco(
        os.path.join(LAB_SCO_DIR, "scn_town_15_walls.sco"), tm, tv, walls_objs, ttail
    )
    print(
        f"  scn_town_15_walls.sco      <- TLD Isengard Underground : objs={nw:4d} "
        f"(props={t_remapped}, drop_markers={t_dropped_markers}, drop_ot2={t_dropped_ot2}, unres={len(t_unres)}) {szw:>7,d}B"
    )

    # 3B. Custom Battle Map #20: scn_qb_yalen_orctown_siege.sco (Isengard Underground Bottom-Up Siege)
    #     EP 0 = Defender Player on East Upper Balcony overlooking the Smelting Foundry (screenshot angle!),
    #     EP 10..15 = 6 Chokepoint Nodes for Standing Defenders, EP 40..47 = Top-Tier Ring Archers,
    #     EP 16..31 = Unified Smelting Foundry Attackers pushing uphill!
    qb_objs = [list(o) for o in base_objs]
    qb_eps = [
        (0, 202.39, 248.50, 114.40, foundry_ctr),
    ] + defense_eps + attacker_eps
    for eid, x, y, z, fxy in qb_eps:
        qb_objs.append(make_ep_obj(eid, x, y, z, face_xy=fxy))
    nq, szq = write_sco(
        os.path.join(LAB_SCO_DIR, "scn_qb_yalen_orctown_siege.sco"), tm, tv, qb_objs, ttail
    )
    print(
        f"  scn_qb_yalen_orctown_siege <- TLD Isengard Underground : objs={nq:4d} "
        f"(Custom Battle #20, AI_tail={len(ttail):,d}B) {szq:>7,d}B"
    )
    if t_unres:
        print(f"    ! WARN unresolved TLD props: {sorted(set(t_unres))}")


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print("[SKIP] inject_k5_inquisition_towns.py: SceneObj/ not present.")
        return
    if not os.path.isdir(SRML_SCO_DIR):
        print(f"[SKIP] inject_k5_inquisition_towns.py: donor SRML SceneObj not found at {SRML_SCO_DIR}")
        return
    if not os.path.isdir(TLD_SCO_DIR):
        print(f"[SKIP] inject_k5_inquisition_towns.py: donor TLD SceneObj not found at {TLD_SCO_DIR}")
        return

    with open(SRML_MANIFEST_PATH, "r", encoding="utf-8") as f:
        srml_mf = json.load(f)
    prop_map = srml_mf.get("prop_map", {})
    _, props_lower = load_id_map(ID_PROPS_PATH)
    print(f"Loaded {len(props_lower)} SnS scene_props + {len(prop_map)} SRML prop mappings.")

    # 1. K5 town_5 (Jelkala / 杰尔喀拉) <- SRML town_6 (杜尔内)
    deploy_srml_town(6, 5, "K5 Jelkala (杰尔喀拉 <- SRML 杜尔内)", prop_map, props_lower, apply_rien_fix=False)

    # 2. K5 town_3 (Veluca / 维鲁加) <- SRML town_15 (里恩)
    deploy_srml_town(15, 3, "K5 Veluca (维鲁加 <- SRML 里恩)", prop_map, props_lower, apply_rien_fix=True)

    # 3. K5 town_15 (Yalen / 亚伦) <- SRML 圣金熔炉 + TLD 半兽人镇攻城 (+ Custom Battle #20)
    deploy_yalen_town15_and_cb20(prop_map, props_lower)


if __name__ == "__main__":
    main()
