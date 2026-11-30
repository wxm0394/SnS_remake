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
import math
import os
import re
import shutil
import struct

GAME_DIR = os.environ.get("SNS_GAME_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LAB_DIR = os.environ.get("SNS_LAB_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRML_DIR = os.path.join(GAME_DIR, "Modules", "SRML 0.76 RTS NC1.7")
_DONOR_CHECK_SRML_SCO_DIR = True
SRML_SCO_DIR = os.path.join(SRML_DIR, "SceneObj")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "srml_strongholds_manifest.json")
K1H_MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "k1_herrerian_manifest.json")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
ID_ITEMS_PATH = os.path.join(LAB_DIR, "module_system", "ID_items.py")

SRML_SUFFIXES = ("center", "castle", "tavern", "arena", "walls", "alley", "room")
# Swapped town_6 (Toledo -> WSC Altdorf) <-> town_8 (Reyvadin <- SRML town_6)
# Swapped town_4 (Lasalle <- SRML town_15) <-> town_15 (Yalen -> WSC Mousillon)
SRML_TOWN_REMAP = {6: 8, 15: 4}
SRML_TOWN_SKIP_SRC = {8, 4}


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


def _make_ep_extra(template_extra, x, y, z, target_x, target_y):
    dx = target_x - x
    dy = target_y - y
    norm = math.hypot(dx, dy)
    fx, fy = (dx / norm, dy / norm) if norm > 1e-6 else (0.0, 1.0)
    # Right-handed Warband SCO basis: row0 = right (+X), row1 = forward (+Y), row2 = up (+Z)
    rx, ry = fy, -fx
    buf = bytearray(template_extra)
    struct.pack_into("<9f", buf, 4, rx, ry, 0.0, fx, fy, 0.0, 0.0, 0.0, 1.0)
    struct.pack_into("<fff", buf, 40, x, y, z)
    return bytes(buf)


def fix_town_4_lasalle_center(objs):
    """Fix SRML town_15_center (now town_4 Fort Lasalle) for peacetime town_center play:
    1. Remove 96 siege-mode barricades, invisible Z=46m street/gate barriers, closed archway
       doors, and gatehouse AI limiters that block player movement & AI walker pathing.
    2. Delete duplicate off-mesh cliff EP 0s and place EP 0/1 cleanly in the Z=46.2m main plaza.
    3. Relocate stranded merchants (EP 9,10,12), Guild Master (EP 11), guards (EP 23,24,25),
       and walkers (EP 34,36..39) onto verified connected Comp-2 AI-mesh faces with clear
       outward facing (+2.5m walker browse spots strictly inside AI mesh).
    """
    cleaned = []
    ep_template = None
    removed_props = 0
    removed_ep0 = 0

    for obj in objs:
        ot, sid, em, sname, var1, var2, scale = obj
        x, y, z = struct.unpack_from("<fff", em, 40)
        if ot == 1:
            if ep_template is None and var1 != 0:
                ep_template = obj
            if var1 == 0:
                removed_ep0 += 1
                continue
        elif ot == 0:
            low = sname.lower()
            drop = False
            if low in ("spr_gong_1239_guang", "spr_gong_1659_counter_tavern", "spr_gong_1261_door_a"):
                drop = False
            elif low == "spr_gong_1221_siege_wall_a" and 114.0 <= x <= 126.0 and 94.0 <= y <= 114.0:
                # Preserve the two structural timber support towers beneath the elevated Z=59.6m wooden platform & bridge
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

    # Target placements: ep_id -> (x, y, z, face_tx, face_ty)
    ep_fixes = {
        0:  (137.0, 112.5, 46.2, 124.0, 108.0),  # Player repeat/night spawn (Main Plaza)
        1:  (141.5, 112.5, 46.2, 130.0, 105.0),  # Player first daytime spawn (Inside North Gate)
        9:  ( 93.8, 106.5, 46.2, 105.0, 104.0),  # Armorer (West Market stalls)
        10: (103.5, 108.5, 46.2, 112.0, 110.5),  # Weaponsmith (Market Row)
        11: (124.0, 113.5, 46.2, 135.0, 108.0),  # Guild Master (Main Plaza)
        12: (107.5,  93.5, 46.2, 118.0,  94.5),  # Horse Merchant (By Stable)
        23: (146.5, 114.5, 46.2, 138.0, 108.0),  # Castle Guard (Gatehouse East)
        24: (147.0, 104.5, 46.2, 138.0, 105.0),  # Prison Guard (East Plaza, grounded)
        25: (154.0,  82.5, 46.2, 146.0,  86.0),  # Town Guard 1 (SE Plaza)
        34: (139.0, 103.5, 46.2, 131.0, 103.0),  # Walker 3 (Plaza Center)
        36: (148.58, 143.19, 46.2, 146.0, 128.0),  # Walker 5 (North Gate Approach)
        37: (151.86, 167.11, 46.2, 149.0, 150.0),  # Walker 6 (North Bridge)
        38: ( 91.15,  89.89, 46.2,  95.0, 100.0),  # Walker 7 (SW Market Street)
        39: ( 74.63,  76.42, 46.2,  82.0,  84.0),  # Walker 8 (SW Avenue)
    }

    updated = set()
    for obj in cleaned:
        if obj[0] == 1 and obj[4] in ep_fixes:
            x, y, z, tx, ty = ep_fixes[obj[4]]
            obj[2] = _make_ep_extra(obj[2], x, y, z, tx, ty)
            updated.add(obj[4])

    # Insert clean single EP 0 (and any missing target EP)
    if ep_template is not None:
        for ep_id, (x, y, z, tx, ty) in sorted(ep_fixes.items()):
            if ep_id not in updated:
                new_em = _make_ep_extra(ep_template[2], x, y, z, tx, ty)
                cleaned.append([1, 0, new_em, ep_template[3], ep_id, ep_template[5], ep_template[6]])

    print(
        f"  [town_4_center Fort Lasalle fix] removed {removed_props} siege/blocker props "
        f"& {removed_ep0} broken EP0s; placed {len(ep_fixes)} grounded AI-mesh EPs."
    )
    return cleaned


def _make_prop_obj(props_lower, spr_name, x, y, z, yaw_deg=0.0, sx=1.0, sy=1.0, sz=1.0, fwd_xy=None):
    """Build a right-handed Warband SCO prop record [0, sid, extra52, sname, 0, 0, scale12]."""
    hit = props_lower.get(spr_name.lower())
    if not hit:
        raise KeyError(f"Lasalle landmark prop {spr_name!r} missing from ID_scene_props.py")
    if fwd_xy is not None:
        fx, fy = fwd_xy
        n = math.hypot(fx, fy)
        fx, fy = (fx / n, fy / n) if n > 1e-6 else (0.0, 1.0)
    else:
        rad = math.radians(yaw_deg)
        fx, fy = math.sin(rad), math.cos(rad)
    # Right-handed Warband basis: right = (fy, -fx, 0), forward = (fx, fy, 0), up = (0, 0, 1)
    rx, ry = fy, -fx
    extra = struct.pack("<I9f3f", 0, rx, ry, 0.0, fx, fy, 0.0, 0.0, 0.0, 1.0, x, y, z)
    scale = struct.pack("<3f", sx, sy, sz)
    return [0, hit[1], extra, hit[0], 0, 0, scale]


def decorate_town_4_lasalle_center(objs, props_lower):
    """Transform town_4_center (Fort Lasalle) into K1's 1808 Napoleonic occupation fortress:
      1. Extinguish 24 leftover SRML siege fires & 9 smoke plumes + strip fantasy brazier/rubble.
      2. Swap 3 courtyard houses in-place to French 1808 Stone Garrison Barracks (k1l_french_barracks).
      3. Place Goya 'Third of May 1808' bullet-pocked Execution Wall + glowing Ground Box Lantern.
      4. Place Lower Parade Ground 12lb/6lb Field Artillery Park, Hospital Tent, Soldier Tents, Gunracks.
      5. Mount 10 heavy Fortress Guns (k1l_fortress_cannon) on the Upper Citadel Battlements.
    """
    out = []
    removed = 0
    swapped_barracks = 0
    upper_bats = []
    bar_hit = props_lower["spr_k1l_french_barracks"]

    # Courtyard perimeter houses to swap in-place to French Stone Barracks (East flank ONLY —
    # preserve North-West houses (119.3, 121.8) & (104.9, 119.3) which visually support the Z=64m overhead ladder/platform!)
    barracks_targets = [
        (163.9,  97.0, -82.0),  # East-South Flank Barracks facing West onto plaza
        (168.2, 109.1, -68.0),  # East-North Flank Barracks facing West onto plaza
    ]

    for obj in objs:
        ot, sid, em, sname, var1, var2, scale = obj
        if ot == 0:
            low = sname.lower()
            x, y, z = struct.unpack_from("<fff", em, 40)
            # 1. Strip leftover SRML burning siege fires, smoke & fantasy brazier-statue
            # (NOTE: Keep spr_k1h_destroy_castle_a & spr_k1h_destroy_heap at (116.8,108.9)/(121.3,105.2) —
            #  they are the original stone tower base supporting the elevated wooden platform at Z=59.6m!)
            if low in ("spr_village_fire_big", "spr_battle_field_smoke", "spr_k1h_kai_shan_zhe_hao_hua_diao_xiang", "spr_huo_peng_1"):
                removed += 1
                continue
            if low == "spr_light_red" and 134.0 <= x <= 142.0 and 88.0 <= y <= 96.0:
                removed += 1
                continue
            if low == "spr_barrier_4m" and 132.0 <= x <= 143.0 and 87.0 <= y <= 93.0 and abs(z - 46.0) < 2.0:
                removed += 1
                continue

            # 2. Swap 3 courtyard perimeter houses in-place to French Stone Barracks
            swapped = False
            if ("house_" in low or "houses_" in low) and 44.0 <= z <= 48.0:
                for tx, ty, nyaw in barracks_targets:
                    if math.hypot(x - tx, y - ty) < 2.2:
                        out.append(_make_prop_obj(props_lower, "spr_k1l_french_barracks", x, y, 46.0, yaw_deg=nyaw))
                        swapped_barracks += 1
                        swapped = True
                        break
            if swapped:
                continue

            # Record Upper Citadel battlements for Fortress Cannon mounting
            if low == "spr_k1h_castle_h_battlement_a" and 70.0 <= z <= 74.0 and 85.0 <= x <= 210.0 and 42.0 <= y <= 135.0:
                r00, r01, r02, r10, r11, r12, r20, r21, r22 = struct.unpack_from("<9f", em, 4)
                upper_bats.append((x, y, z, r00, r01, r10, r11))

        out.append(obj)

    added = 0
    def add(spr, x, y, z, yaw=0.0, sx=1.0, sy=1.0, sz=1.0, fwd_xy=None):
        nonlocal added
        out.append(_make_prop_obj(props_lower, spr, x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz, fwd_xy=fwd_xy))
        added += 1

    # 3. Goya "Third of May 1808" Execution Wall + Glowing Ground Box Lantern (dead-ahead from North Gate!)
    add("spr_k1l_execution_wall", 137.5, 90.6, 46.0, yaw=0.0)
    add("spr_k1l_goya_lantern",   137.5, 93.7, 46.0, yaw=18.0)
    add("spr_light",              137.5, 93.7, 46.60, yaw=0.0)

    # 4. Lower Parade Ground Napoleonic Field Artillery Park (12-lb & 6-lb) + Ammo + Musket Racks
    # West Parade 12-Pounder Battery (3 guns in clear open courtyard West of restored platform structure)
    add("spr_k1l_cannon_12lb",  96.0,  99.0, 46.0, yaw=26.0)
    add("spr_k1l_cannon_12lb", 100.5, 100.0, 46.0, yaw=24.0)
    add("spr_k1l_cannon_12lb", 105.0, 101.0, 46.0, yaw=22.0)
    add("spr_usa_ammo_stack",   98.2,  96.2, 46.0, yaw=18.0)
    add("spr_usa_ammo_box",    102.8,  97.2, 46.0, yaw=35.0)
    # East Parade 6-Pounder Battery (2 light guns flanking East Barracks)
    add("spr_k1l_cannon_6lb",  153.2, 106.8, 46.0, yaw=-48.0)
    add("spr_k1l_cannon_6lb",  155.2, 100.2, 46.0, yaw=-60.0)
    add("spr_usa_ammo_stack",  156.8, 103.5, 46.0, yaw=-52.0)
    add("spr_usa_ammo_box",    155.5, 108.2, 46.0, yaw=-35.0)

    # Military Field Hospital Tent (moved from Itras!) in West Garrison Courtyard (verified 8.9m clear radius!)
    add("spr_hospital_tent",   77.0, 111.0, 46.0, yaw=115.0, sx=0.78, sy=0.78, sz=0.78)

    # Tidy French Garrison Bivouac Tent Rows + Stacked Enfield Musket Racks
    add("spr_tent_soldier",    82.5, 119.5, 46.0, yaw=165.0)
    add("spr_tent_soldier",    88.2, 120.4, 46.0, yaw=165.0)
    add("spr_tent_soldier",   148.5,  76.2, 46.0, yaw=-20.0)
    add("spr_tent_soldier",   156.8,  73.5, 46.0, yaw=-25.0)

    for gx, gy, gyaw in [
        ( 98.5, 103.8, 168.0),
        (128.0, 115.0, 172.0),
        (108.5, 112.6, 168.0),
        (156.5,  95.5, -82.0),
        ( 85.2, 113.5, 165.0),
        (126.8, 101.2,  20.0),
    ]:
        add("spr_gunrack_enfield", gx, gy, 46.0, yaw=gyaw)

    # 5. Upper Citadel Ramparts: mount 2 heavy Fortress Guns per upper battlement (10 guns overlooking city!)
    rampart_guns = 0
    for bx, by, bz, r00, r01, r10, r11 in upper_bats[:5]:
        for x_off in (-4.2, 4.2):
            # Local walkway deck: Z_local = +9.65m, Y_local = -0.15m behind parapet; muzzle aims outward (-r10, -r11)
            gx = bx + r00 * x_off + r10 * (-0.15)
            gy = by + r01 * x_off + r11 * (-0.15)
            gz = bz + 9.65
            add("spr_k1l_fortress_cannon", gx, gy, gz, fwd_xy=(-r10, -r11))
            rampart_guns += 1

    # 6. 5 French Tethered Hydrogen Observation Balloons (Compagnie d'Aérostiers) irregularly arrayed
    #    300-500m directly above the East French Garrison Barracks ((163.9, 97.0, 46.0) & (168.2, 109.1, 46.0))
    balloon_specs = [
        (152.0, 124.5, 46.0 + 312.0,  37.0, 1.22),  # +312m above barracks (Z=358.0m)
        (194.5,  88.0, 46.0 + 354.0, 143.0, 1.18),  # +354m above barracks (Z=400.0m)
        (134.5,  82.5, 46.0 + 398.0, -67.0, 1.30),  # +398m above barracks (Z=444.0m)
        (202.0, 128.0, 46.0 + 444.0, 214.0, 1.25),  # +444m above barracks (Z=490.0m)
        (166.5,  98.5, 46.0 + 488.0,  19.0, 1.35),  # +488m above barracks (Z=534.0m)
    ]
    balloons_placed = 0
    if "spr_k1l_french_balloon" in props_lower:
        for bx, by, bz, byaw, bsc in balloon_specs:
            add("spr_k1l_french_balloon", bx, by, bz, yaw=byaw, sx=bsc, sy=bsc, sz=bsc)
            balloons_placed += 1

    print(
        f"  [Lasalle town_4_center] stripped {removed} siege fires/rubble, swapped {swapped_barracks} French Barracks, "
        f"placed Goya Execution Wall + Lantern, 5 Field Guns, Hospital Tent, 4 Tents, 6 Gunracks, "
        f"{rampart_guns} Upper Rampart Guns, {balloons_placed} French Observation Balloons (+312..488m)."
    )
    return out


def decorate_town_4_lasalle_walls(objs, props_lower):
    """Mount heavy Fortress Guns along town_4_walls front siege ramparts + 2 field guns + 5 sky observation balloons."""
    out = list(objs)
    added = 0
    bat_count = 0
    for obj in objs:
        if obj[0] != 0 or obj[3].lower() != "spr_k1h_castle_h_battlement_a":
            continue
        x, y, z = struct.unpack_from("<fff", obj[2], 40)
        if 3.8 <= z <= 5.8 and 85.0 <= x <= 180.0 and 145.0 <= y <= 215.0 and bat_count < 4:
            r00, r01, _, r10, r11, _, _, _, _ = struct.unpack_from("<9f", obj[2], 4)
            gx = x + r10 * (-0.15)
            gy = y + r11 * (-0.15)
            out.append(_make_prop_obj(props_lower, "spr_k1l_fortress_cannon", gx, gy, z + 9.65, fwd_xy=(-r10, -r11)))
            bat_count += 1
            added += 1
    # 2x 12-lb field guns & ammo in inner courtyard behind gate
    out.append(_make_prop_obj(props_lower, "spr_k1l_cannon_12lb", 136.0, 122.0, 2.7, yaw_deg=-40.0))
    out.append(_make_prop_obj(props_lower, "spr_k1l_cannon_12lb", 142.0, 118.0, 2.7, yaw_deg=-45.0))
    out.append(_make_prop_obj(props_lower, "spr_usa_ammo_stack",  139.0, 116.5, 2.7, yaw_deg=-42.0))
    added += 3
    # 5 French Tethered Hydrogen Observation Balloons 312-488m above inner East garrison quarter (ground Z=2.7m)
    wall_balloons = 0
    if "spr_k1l_french_balloon" in props_lower:
        for bx, by, bz, byaw, bsc in [
            (152.0, 144.5, 2.7 + 312.0,  37.0, 1.22),
            (194.5, 108.0, 2.7 + 354.0, 143.0, 1.18),
            (134.5, 102.5, 2.7 + 398.0, -67.0, 1.30),
            (202.0, 148.0, 2.7 + 444.0, 214.0, 1.25),
            (166.5, 118.5, 2.7 + 488.0,  19.0, 1.35),
        ]:
            out.append(_make_prop_obj(props_lower, "spr_k1l_french_balloon", bx, by, bz, yaw_deg=byaw, sx=bsc, sy=bsc, sz=bsc))
            wall_balloons += 1
    print(f"  [Lasalle town_4_walls] mounted {bat_count} Fortress Rampart Guns + 2 inner 12-lb Field Guns + {wall_balloons} Observation Balloons.")
    return out


def decorate_town_4_lasalle_prison(objs, props_lower):
    """Dress town_4_prison into Lasalle's unique Napoleonic Fortress Artillery Casemate Dungeon."""
    out = list(objs)
    casemate_props = [
        ("spr_gunrack_enfield",   2.35,  9.85, 0.0, -90.0),
        ("spr_usa_ammo_stack",   -4.35,  8.10, 0.0,  15.0),
        ("spr_usa_ammo_box",     -4.45,  6.20, 0.0, -10.0),
        ("spr_usa_ammo_stack",    3.45,  3.85, 0.0, -85.0),
        ("spr_usa_ammo_box",     -7.20,  9.15, 0.0,  20.0),
        ("spr_k1l_goya_lantern", -0.25,  6.00, 0.0,  22.0),
        ("spr_light",            -0.25,  6.00, 0.58,  0.0),
        ("spr_k1l_goya_lantern", -11.40, 8.75, 0.0, -15.0),
        ("spr_light",            -11.40, 8.75, 0.58,  0.0),
    ]
    for spr, x, y, z, yaw in casemate_props:
        out.append(_make_prop_obj(props_lower, spr, x, y, z, yaw_deg=yaw))
    print(f"  [Lasalle town_4_prison] dressed unique Napoleonic Fortress Casemate Dungeon (+{len(casemate_props)} props).")
    return out


def decorate_town_16_bamberg_prison(objs, props_lower):
    """Dress town_16_prison into Bamberg's unique Drudenhaus Witch-Trial Interrogation Chamber."""
    out = list(objs)
    druden_props = [
        ("spr_k1b_interrogation_table",  0.30,  5.70, 0.0, 180.0),
        ("spr_light",                    0.30,  5.70, 1.35,  0.0),
        ("spr_k1b_gutenberg_press",     -5.15,  8.65, 0.0,  90.0),
        ("spr_chair_trunk_b",            0.30,  6.75, 0.0,   0.0),
        ("spr_chair_trunk_b",            0.30,  4.45, 0.0, 180.0),
        ("spr_k1b_interrogation_table", -12.10, 8.65, 0.0,  90.0),
        ("spr_light",                   -12.10, 8.65, 1.35,  0.0),
    ]
    for spr, x, y, z, yaw in druden_props:
        out.append(_make_prop_obj(props_lower, spr, x, y, z, yaw_deg=yaw))
    print(f"  [Bamberg town_16_prison] dressed unique Drudenhaus Interrogation Cell (+{len(druden_props)} props).")
    return out


def main():
    if not os.path.isdir(SRML_SCO_DIR) or not os.path.isdir(os.path.join(LAB_DIR, "SceneObj")):
        print(f"[SKIP] inject_srml_stronghold_props.py: external donor directory {SRML_SCO_DIR} not present; keeping existing SceneObj/ intact.")
        return
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    prop_map = manifest["prop_map"]
    item_map = manifest["item_map"]

    props_exact, props_lower = load_id_map(ID_PROPS_PATH)
    items_exact, items_lower = load_id_map(ID_ITEMS_PATH)

    k1h_prop_remap = {}
    if os.path.isfile(K1H_MANIFEST_PATH):
        with open(K1H_MANIFEST_PATH, "r", encoding="utf-8") as kf:
            k1m = json.load(kf)
        k1h_prop_remap = {k.lower(): v for k, v in k1m.get("prop_spr_remap", {}).items()}
    k1h_srml_remapped = 0

    # 1. Transform all 138 SRML town_*.sco scenes + curated showcase extra_scenes
    srml_done = 0
    srml_props_remapped = 0
    srml_items_remapped = 0
    target_scos = []  # (src_fn, dst_fn)
    for t in range(1, 23):
        if t in SRML_TOWN_SKIP_SRC:
            continue
        dst_t = SRML_TOWN_REMAP.get(t, t)
        for suf in SRML_SUFFIXES:
            src_fn = f"scn_town_{t}_{suf}.sco"
            dst_fn = f"scn_town_{dst_t}_{suf}.sco"
            if os.path.isfile(os.path.join(SRML_SCO_DIR, src_fn)):
                target_scos.append((src_fn, dst_fn))
    seen_targets = {d for _, d in target_scos}
    for fn in manifest.get("extra_scenes", []):
        if fn not in seen_targets and os.path.isfile(os.path.join(SRML_SCO_DIR, fn)):
            seen_targets.add(fn)
            target_scos.append((fn, fn))

    for src_fn, fn in target_scos:
        src = os.path.join(SRML_SCO_DIR, src_fn)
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

        # Fix missing/underwater Entry Point 0 in SRML showcase scenes & Fort Lasalle (town_4_center)
        if fn == "scn_town_4_center.sco":
            objs = fix_town_4_lasalle_center(objs)
        elif fn == "scn_jing_kong_xuan_chuan.sco":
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

        # Apply K1 Herrerian arch recolor remap to town_4 (Lasalle) across all SRML sub-scenes
        if fn.startswith("scn_town_4_") and k1h_prop_remap:
            for o in objs:
                if o[0] == 0:
                    k1_t = k1h_prop_remap.get(o[3].lower())
                    if k1_t:
                        hit = props_lower.get(k1_t.lower())
                        if hit:
                            o[1] = hit[1]
                            o[3] = hit[0]
                            k1h_srml_remapped += 1

        # Apply Lasalle (town_4) Napoleonic Fortress landmarks & artillery park
        if fn == "scn_town_4_center.sco" and "spr_k1l_execution_wall" in props_lower:
            objs = decorate_town_4_lasalle_center(objs, props_lower)
        elif fn == "scn_town_4_walls.sco" and "spr_k1l_fortress_cannon" in props_lower:
            objs = decorate_town_4_lasalle_walls(objs, props_lower)

        write_sco(dst, magic, ver, objs, tail)
        srml_done += 1

    # 2. Reindex Lab store & prison .sco files so sub_id matches Lab ID_scene_props / ID_items
    lab_extra_done = 0
    lab_extra_fixed = 0
    rev_remap = {v: k for k, v in SRML_TOWN_REMAP.items()}
    for t in range(1, 23):
        src_t = rev_remap.get(t, t)
        for suf in ("store", "prison"):
            fn = f"scn_town_{t}_{suf}.sco"
            src_fn = f"scn_town_{src_t}_{suf}.sco"
            dst = os.path.join(LAB_SCO_DIR, fn)
            src_base = os.path.join(LAB_SCO_DIR, src_fn)
            bak = src_base + ".orig_pre_srml"
            src = bak if os.path.isfile(bak) else src_base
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
                        if t == 4 and hit[0].lower() in k1h_prop_remap:
                            k1_hit = props_lower.get(k1h_prop_remap[hit[0].lower()].lower())
                            if k1_hit:
                                hit = k1_hit
                                k1h_srml_remapped += 1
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
            if fn == "scn_town_4_prison.sco" and "spr_k1l_goya_lantern" in props_lower:
                objs = decorate_town_4_lasalle_prison(objs, props_lower)
            write_sco(dst, magic, ver, objs, tail)
            lab_extra_done += 1

    print(
        f"Injected {srml_done} SRML town .sco files "
        f"({srml_props_remapped} props, {srml_items_remapped} items remapped; "
        f"K1 Lasalle arch recolored: {k1h_srml_remapped}) "
        f"+ synced {lab_extra_done} Lab store/prison .sco files ({lab_extra_fixed} ID fixes)."
    )


if __name__ == "__main__":
    main()
