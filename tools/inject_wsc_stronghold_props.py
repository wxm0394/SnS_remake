#!/usr/bin/env python3
"""
Deploy & remap all 13 WSC_mistletoe towns (104 .sco files across 8 sub-scenes each) into SnS_remake.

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

GAME_DIR = os.environ.get("SNS_GAME_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LAB_DIR = os.environ.get("SNS_LAB_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WSC_DIR = os.path.join(GAME_DIR, "Modules", "WSC_mistletoe")
_DONOR_CHECK_WSC_SCO_DIR = True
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


def make_sco_prop(spr_name, sid, x, y, z, yaw_deg=0.0, sx=1.0, sy=1.0, sz=1.0):
    import math
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    em = struct.pack("<I12f", 0, ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, x, y, z)
    sc = struct.pack("<3f", sx, sy, sz)
    return [0, sid, em, spr_name, 0, 0, sc]


def make_sco_prop_mat(spr_name, sid, r0, r1, r2, x, y, z, sx=1.0, sy=1.0, sz=1.0):
    em = struct.pack("<I12f", 0, r0[0], r0[1], r0[2], r1[0], r1[1], r1[2], r2[0], r2[1], r2[2], x, y, z)
    sc = struct.pack("<3f", sx, sy, sz)
    return [0, sid, em, spr_name, 0, 0, sc]


# Exact 17-object Carpathian Bucharest burning pyre cluster (relative to stone hearth surface Z=0)
BUCHAREST_PYRE_CLUSTER = [
    ("spr_village_fire_big",         (+0.04, -0.01, +0.55), (0.94, -0.34, 0.00), (0.34,  0.94,  0.00), ( 0.00,  0.00, 1.00)),
    ("spr_light_red",                (+0.28, +0.11, +2.75), (0.96, -0.28, 0.00), (0.28,  0.96,  0.00), ( 0.00,  0.00, 1.00)),
    ("spr_k1h_toledo_pyre_heretic",  (-0.56, +0.83, +1.55), (0.51, -0.86, 0.00), (0.86,  0.51,  0.00), ( 0.00,  0.00, 1.00)),
    ("spr_k1h_toledo_pyre_heretic",  (-0.50, -0.49, +1.42), (0.90, -0.43, 0.00), (0.43,  0.90,  0.00), ( 0.00,  0.00, 1.00)),
    ("spr_k1h_toledo_pyre_heretic",  (+1.56, -0.40, +1.42), (0.99,  0.11, 0.00), (-0.11, 0.99,  0.00), ( 0.00,  0.00, 1.00)),
    ("spr_k1h_toledo_pyre_heretic",  (+0.53, +0.07, +2.10), (0.99, -0.10, 0.00), (0.10,  0.99,  0.00), ( 0.00,  0.00, 1.00)),
    ("spr_wood_heap_b",              (+1.13, +0.25, +0.65), (-0.01,-0.10, 0.99), (0.11,  0.99,  0.10), (-0.99,  0.11, 0.00)),
    ("spr_wood_heap_b",              (+0.22, +0.39, +0.65), (-0.01,-0.10, 0.99), (0.11,  0.99,  0.10), (-0.99,  0.11, 0.00)),
    ("spr_wood_heap_b",              (-1.44, +0.52, -0.05), (0.54, -0.01, 0.84), (0.08,  1.00, -0.03), (-0.84,  0.09, 0.54)),
    ("spr_wood_heap_b",              (-1.19, +1.25, -0.05), (0.31, -0.44, 0.84), (0.85,  0.52, -0.03), (-0.43,  0.73, 0.54)),
    ("spr_wood_heap_b",              (-0.23, +1.76, -0.05), (0.14, -0.52, 0.84), (0.98,  0.21, -0.03), (-0.16,  0.83, 0.54)),
    ("spr_wood_heap_b",              (+0.98, +1.79, -0.05), (-0.11,-0.53, 0.84), (0.96, -0.26, -0.03), ( 0.24,  0.81, 0.54)),
    ("spr_wood_heap_b",              (+1.67, +1.57, -0.05), (-0.47,-0.26, 0.84), (0.43, -0.90, -0.03), ( 0.77,  0.34, 0.54)),
    ("spr_wood_heap_b",              (+2.24, +0.27, -0.05), (-0.53, 0.06, 0.84), (-0.16,-0.99, -0.03), ( 0.83, -0.15, 0.54)),
    ("spr_wood_heap_b",              (+1.59, -0.64, -0.05), (-0.33, 0.42, 0.84), (-0.82,-0.58, -0.03), ( 0.47, -0.70, 0.54)),
    ("spr_wood_heap_b",              (-1.06, -0.83, -0.05), (0.33,  0.43, 0.84), (-0.76, 0.65, -0.03), (-0.56, -0.63, 0.54)),
    ("spr_wood_heap_b",              (+0.20, -1.38, -0.05), (0.08,  0.71, 0.70), (-0.99, 0.11,  0.00), (-0.08, -0.69, 0.72)),
]


def apply_toledo_landmarks(dst_fn, objs, props_lower):
    """
    Inject Toledo (town_6) monumental landmarks into BOTH town_6_center & town_6_walls:
      - Dead-center Main Axis (X=249.5): Alcazar de Toledo at (249.5, -52.0, 64.7) [spire Z=110.7m, +75.4m above street]
      - Main Axis Grand Ceremonial Stairs at (249.5, -2.5, 43.0) leading directly up to Alcazar terrace
      - West High Plateau: Toledo Cathedral (K1 meaux) at (168.0, -34.0, 54.8) [towers Z=122.0m, +86.7m above street]
      - North Gate parapet: Wrought-Iron Green Cross replacing Warhammer statue_sigmar2
      - Plaza center (town_6_center only): Auto-da-fe Judgment Tribunal (granite dais + green cross + 12 white candles,
        NO fire, 6.8x6.8m inside 7.7x9.0m AI-mesh cutout -> >=6.1m 4-side walkways!) + East Plaza tiered granite stands
      - West Cemetery Execution Yard (77.5, 35.5, 35.0): Permanent Seville-Tablada Quemadero granite base (8.4x8.4m,
        0 AI-mesh verts inside) + 4 corner granite Prophet Statues + exact Carpathian Bucharest burning pyre cluster
        (11x wood_heap_b + 4x impaled heretics + spr_Village_fire_big + spr_light_red — ONLY orange-red fire in Toledo!)
      - Keeps all existing dynamic Lord spr_banner_a intact + adds 2 flanking dynamic Lord banners on Alcazar terrace.
    """
    if dst_fn not in ("scn_town_6_center.sco", "scn_town_6_walls.sco"):
        return objs, 0

    def add_prop(out_list, name, x, y, z, yaw=0.0, sx=1.0, sy=1.0, sz=1.0):
        hit = props_lower.get(name.lower())
        if not hit:
            raise KeyError(f"Toledo landmark prop {name!r} missing from ID_scene_props.py")
        out_list.append(make_sco_prop(hit[0], hit[1], x, y, z, yaw, sx, sy, sz))

    def add_prop_mat(out_list, name, r0, r1, r2, x, y, z, sx=1.0, sy=1.0, sz=1.0):
        hit = props_lower.get(name.lower())
        if not hit:
            raise KeyError(f"Toledo landmark prop {name!r} missing from ID_scene_props.py")
        out_list.append(make_sco_prop_mat(hit[0], hit[1], r0, r1, r2, x, y, z, sx, sy, sz))

    cleaned = []
    removed = 0
    for o in objs:
        if o[0] == 0:
            nm = o[3].lower()
            px, py, pz = struct.unpack_from("<fff", o[2], 40)
            # Remove Warhammer Sigmar statues & temples everywhere in Toledo
            if nm in (
                "spr_k1h_statue_sigmar2",
                "spr_k1h_statue_sigmar",
                "spr_k1h_empire_sigmarite_temple",
                "spr_k1h_empire_church_of_sigmar",
            ):
                removed += 1
                continue
            # Remove far-south background Empire gate/tower silhouettes behind the Alcazar
            if py < -100.0 and nm in ("spr_k1h_empire_altdorf_gate", "spr_k1h_empire_tower", "spr_k1h_empire_watchtower"):
                removed += 1
                continue
            if dst_fn == "scn_town_6_center.sco":
                # Replace central plaza horse statue with Judgment Tribunal (NO fire!)
                if nm == "spr_k1h_mt_horse_statue":
                    removed += 1
                    continue
                # Remove ALL pre-existing open-air fires & red fire-lights so West Cemetery Quemadero is the SOLE orange-red flame in Toledo
                if nm in ("spr_fire_big", "spr_brazier_with_fire", "spr_cooking_fire", "spr_light_red"):
                    removed += 1
                    continue
                # Clear upper-terrace buildings & deco props replaced by Alcazar + Grand Stairs + Cathedral
                if py < 5.0 and pz > 50.0 and nm in (
                    "spr_k1h_whit_late_keep_fake",
                    "spr_k1h_empire_stone_official_building",
                    "spr_k1h_empire_stone_house_5",
                    "spr_k1h_empire_stone_large_house_3",
                    "spr_k1h_empire_fake_building",
                    "spr_empire_stone_stable",
                    "spr_k1h_empire_small_city_gatehouse",
                    "spr_k1h_empire_watchtower",
                    "spr_k1h_door_a",
                    "spr_k1h_empire_deco_a",
                ):
                    removed += 1
                    continue
                # Nudge the 2 plaza guard spawners 1.1m outward so they flank the Tribunal steps cleanly
                if nm == "spr_extra_town_guard_spawner_special" and abs(px - 249.4) < 1.0 and abs(py - 115.3) < 1.0:
                    em = bytearray(o[2])
                    struct.pack_into("<fff", em, 40, px, 114.1, pz)
                    o[2] = bytes(em)
                elif nm == "spr_extra_town_guard_spawner_elite" and abs(px - 249.5) < 1.0 and abs(py - 123.6) < 1.0:
                    em = bytearray(o[2])
                    struct.pack_into("<fff", em, 40, px, 124.7, pz)
                    o[2] = bytes(em)
        cleaned.append(o)

    # Shared skyline landmarks (BOTH town_6_center & town_6_walls!)
    add_prop(cleaned, "spr_k1h_toledo_alcazar", 249.5, -52.0, 64.7)
    add_prop(cleaned, "spr_k1h_toledo_grand_stairs", 249.5, -2.5, 43.0)
    add_prop(cleaned, "spr_k1h_toledo_cathedral", 168.0, -34.0, 54.8)
    add_prop(cleaned, "spr_k1h_toledo_iron_green_cross", 250.6, 177.5, 136.0)
    # Two dynamic Lord Heraldry banners flanking the Alcazar entrance terrace (updates with town owner!)
    add_prop(cleaned, "spr_banner_a", 231.0, -24.5, 65.0, sx=2.2, sy=2.2, sz=2.2)
    add_prop(cleaned, "spr_banner_a", 268.0, -24.5, 65.0, sx=2.2, sy=2.2, sz=2.2)

    if dst_fn == "scn_town_6_center.sco":
        # 1. Plaza Center: Auto-da-fe Judgment Tribunal (granite dais + green cross + 12 white candles, ZERO fire!)
        add_prop(cleaned, "spr_k1h_toledo_tribunal", 249.5, 119.3, 35.3)
        # 2. East Plaza Flank: Stepped Granite Spectators' Bleacher facing West toward Tribunal (100% outside AI-mesh!)
        add_prop(cleaned, "spr_k1h_toledo_tribunal_stands", 263.8, 119.3, 35.3)
        # 3. West Cemetery Execution Yard (77.5, 35.5, 35.0): Permanent Tablada Quemadero + 4 Corner Prophets + Bucharest Pyre!
        qx, qy, qz = 77.5, 35.5, 35.0
        add_prop(cleaned, "spr_k1h_toledo_quemadero_base", qx, qy, qz)
        # 4 Seville-Tablada Corner Prophet Statues atop the 4 granite pedestals (Z = qz + 2.85), facing diagonally OUTWARD
        for sx, sy, yaw in [(-1, 1, 45.0), (1, 1, 315.0), (1, -1, 225.0), (-1, -1, 135.0)]:
            add_prop(cleaned, "spr_k1h_toledo_prophet_statue", qx + sx * 3.05, qy + sy * 3.05, qz + 2.85, yaw=yaw)
        # Exact 17-object Carpathian Bucharest burning pyre mounted dead-center atop Z = qz + 1.65 hearth deck!
        # Scale the 11x wood_heap_b log cone by 0.72x so it nests 100% INSIDE the 6.6x6.6m granite hearth
        # with ZERO clipping into the 4 corner Prophet pedestals, while keeping the 4 impaled heretics 1:1 human scale!
        for pnm, (dx, dy, dz), r0, r1, r2 in BUCHAREST_PYRE_CLUSTER:
            cx, cy = (dx - 0.30) * 0.72, (dy - 0.25) * 0.72
            if pnm == "spr_wood_heap_b":
                add_prop_mat(cleaned, pnm, r0, r1, r2, qx + cx, qy + cy, qz + 1.68 + dz * 0.72, sx=0.72, sy=0.72, sz=0.72)
            elif pnm == "spr_k1h_toledo_pyre_heretic":
                # Seat stakes firmly INSIDE the scaled conical log pile (Z_base ~ +1.05..+1.50 above hearth, logs peak at +1.85!)
                add_prop_mat(cleaned, pnm, r0, r1, r2, qx + cx, qy + cy, qz + 1.68 + dz * 0.70, sx=1.0, sy=1.0, sz=1.0)
            else:
                add_prop_mat(cleaned, pnm, r0, r1, r2, qx + cx, qy + cy, qz + 1.68 + dz * 0.80, sx=1.0, sy=1.0, sz=1.0)
    elif dst_fn == "scn_town_6_walls.sco":
        # Solid Herrerian terrace masonry substructure beneath Alcazar & Cathedral for siege-field sightlines
        add_prop(cleaned, "spr_k1h_empire_plaza_ground_a", 249.5, -52.0, 35.0, sx=3.0, sy=3.0, sz=3.0)
        add_prop(cleaned, "spr_k1h_empire_plaza_ground_a", 168.0, -34.0, 35.0, sx=2.6, sy=3.0, sz=2.0)

    return cleaned, removed


def apply_itras_landmarks(dst_fn, objs, props_lower):
    """
    Inject Itras (town_7 / Würzburg Marienberg + Old Main Bridge + 1576 Juliusspital) landmarks:
      - Strip Warhammer fantasy props (man_ruined_statue, ruined_horse_statue, 7 torture_tool_a,
        skull_rock_a, spiderwebs, red lights) & replace generic castle_gaillard/empire_palace_tower.
      - Summit Bishop's Fortress: non-Calradia Sayazn pr_castle_keep_a + pr_castle_tower_a in cold
        Herrerian grey granite + steep black slate roof crowning the skyline.
      - Entry Saint Bridge: Old-Main-Bridge carved granite parapets + 8 robed Franconian granite
        Saints (S7 bishop, S8 scholar, S5 monarch, S2 lady, strictly max 1x S6 sentinel; ZERO
        statue_female_marble, ZERO ruined_man_statue).
      - 14-Station Via Crucis: 14 Franconian granite Bildstock shrines climbing the 4-flight
        mountain stone stairway from the Saint Bridge straight up to the Upper Gatehouse & Square.
      - Bare Penance Square (NO bleachers): single austere 5.8m Dark-Iron & Granite Processional Cross.
      - 1576 Juliusspital Stone Hospital (NO 19th-century tents): 3-wing grey stone cloister arcade
        (gondor_colonnade_1) sheltering 6 dark-oak monastic wooden plague beds.
    """
    if dst_fn not in ("scn_town_7_center.sco", "scn_town_7_walls.sco"):
        return objs, 0

    def add_p(out_list, name, x, y, z, yaw=0.0, sx=1.0, sy=1.0, sz=1.0):
        hit = props_lower.get(name.lower())
        if not hit:
            raise KeyError(f"Itras landmark prop {name!r} missing from ID_scene_props.py")
        out_list.append(make_sco_prop(hit[0], hit[1], x, y, z, yaw, sx, sy, sz))

    drop_set = {
        "spr_k1h_man_ruined_statue",
        "spr_k1h_ruined_horse_statue",
        "spr_torture_tool_a",
        "spr_tunnel_spiderweb1",
        "spr_skull_rock_a",
        "spr_skull_rock_a_jaw",
        "spr_light_red",
        "spr_brazier_with_fire",
        "spr_k1h_castle_gaillard",
        "spr_k1h_empire_palace_tower",
    }
    out = []
    removed = 0
    for obj in objs:
        if obj[0] == 0 and obj[3].lower() in drop_set:
            removed += 1
            continue
        out.append(obj)

    # 1. Summit Bishop's Fortress (crowning the highest mountain citadel — both center & walls!)
    add_p(out, "spr_k1i_bishop_keep",  211.5, 206.5, 51.0, yaw=-28.0)
    add_p(out, "spr_k1i_bishop_tower", 224.2, 185.0, 55.5, yaw=0.0)

    if dst_fn == "scn_town_7_center.sco":
        # 2. Old-Main-Bridge Entry Parapets flanking the player's entry road (EP31 -> EP0 -> Stairway Foot)
        for bx, by, bz in [
            (134.8, 231.2, 19.0),
            (144.6, 228.8, 20.1),
            (133.0, 223.0, 18.8),
            (142.8, 220.4, 19.9),
        ]:
            add_p(out, "spr_k1i_bridge_parapet", bx, by, bz, yaw=-14.0)

        # 3. 8 Robed Franconian Granite Saints lining BOTH sides of the Saint Bridge (strictly 1x sentinel!)
        bridge_saints = [
            ("spr_k1i_saint_bishop",   131.6, 232.0, 19.0, 166.0),
            ("spr_k1i_saint_scholar",  130.0, 223.8, 18.8, -14.0),
            ("spr_k1i_saint_monarch",  137.8, 230.5, 19.6, 166.0),
            ("spr_k1i_saint_lady",     136.4, 222.2, 19.4, -14.0),
            ("spr_k1i_saint_bishop",   144.2, 229.0, 20.2, 166.0),
            ("spr_k1i_saint_scholar",  142.8, 220.6, 20.0, -14.0),
            ("spr_k1i_saint_monarch",  149.8, 227.2, 20.2, 166.0),
            ("spr_k1i_saint_sentinel", 148.5, 219.0, 20.2, -14.0),  # Strictly MAX 1 knight/sentinel!
        ]
        for snm, sx, sy, sz, syaw in bridge_saints:
            add_p(out, snm, sx, sy, sz, yaw=syaw)

        # 4. 14-Station Via Crucis Granite Wayside Shrines (climbing the 4-flight mountain stairway!)
        via_crucis_14 = [
            (150.2, 218.2, 20.3,  35.0),  # I   - Stairway Foot West
            (155.4, 217.0, 20.3, -145.0), # II  - Stairway Foot East
            (150.4, 212.5, 23.4,  45.0),  # III - Flight 1 Mid
            (154.6, 209.4, 26.2, -135.0), # IV  - Landing 1 Approach
            (150.2, 206.4, 26.4,  55.0),  # V   - Landing 1 Outer Rim
            (156.8, 205.5, 29.6, -125.0), # VI  - Flight 2 Mid
            (159.2, 200.2, 32.7,  60.0),  # VII - Landing 2 West
            (163.8, 202.2, 32.9, -120.0), # VIII- Landing 2 East
            (165.4, 197.4, 36.0,  70.0),  # IX  - Flight 3 Mid
            (169.8, 198.4, 39.0, -110.0), # X   - Landing 3 North
            (171.2, 193.6, 39.2,  80.0),  # XI  - Flight 4 Base
            (174.6, 198.0, 42.5, -100.0), # XII - Upper Gate Approach
            (179.4, 197.2, 45.3, -155.0), # XIII- Inside Upper Gate North
            (184.6, 191.2, 46.2,  15.0),  # XIV - Penance Square Threshold
        ]
        for vx, vy, vz, vyaw in via_crucis_14:
            add_p(out, "spr_k1i_via_crucis_shrine", vx, vy, vz, yaw=vyaw)

        # 5. Bare Penance Square (NO bleachers): single austere 5.8m Dark-Iron & Granite Processional Cross
        add_p(out, "spr_k1i_penance_cross", 193.8, 188.0, 46.5, yaw=-15.0)

        # 6. 1576 Juliusspital Stone Hospital & Cloister Courtyard (NO 19th-century tents!)
        add_p(out, "spr_k1i_julius_cloister", 162.5, 174.2, 45.1, yaw=176.0)  # North wing (opens South)
        add_p(out, "spr_k1i_julius_cloister", 154.0, 164.0, 45.1, yaw=86.0)   # West wing (opens East)
        add_p(out, "spr_k1i_julius_cloister", 172.0, 165.0, 45.1, yaw=-94.0)  # East wing (opens West)
        for px, py, pyaw in [
            (159.2, 173.0, -94.0),
            (162.5, 173.2, -94.0),
            (165.8, 173.4, -94.0),
            (155.2, 167.2, 176.0),
            (155.0, 164.0, 176.0),
            (154.8, 160.8, 176.0),
        ]:
            add_p(out, "spr_k1i_plague_bed", px, py, 45.1, yaw=pyaw)

    return out, removed


def apply_bamberg_landmarks(dst_fn, objs, props_lower):
    """
    Inject Bamberg (town_16) monumental landmarks into BOTH town_16_center & town_16_walls:
      - East Hill (Z=44m): 4-Tower Bamberg Cathedral (k1b_four_tower_cathedral, ewropa_gothic_cathedral
        + Twin East Choir Towers, cold limestone + dark slate roof) crowning the entire skyline.
      - South Riverfront (Z=0m water): Old Bridge Town Hall (3 open arches + steep black-slate roof
        + octagonal cupola + cantilevered half-timbered wing, NO murals) + 5 Little Venice grey-plaster
        half-timbered fishermen's houses w/ cantilevered balconies & timber boat sheds (NO small_timber_frame_house_a).
      - Civic Square: Windowless grey-stone Drudenhaus Witch Prison ("DISCITE JUSTITIAM MONITI")
        + Exclusive Lady Justice (statue_female_marble + blindfold + Sword + balanced Scales on 1.65m plinth)
        + 2 Bespoke Vertical Twin-Post Central-Screw Gutenberg Printing Presses.
      - Strip Warhammer clutter (16 light_red, 10 gourd_spike, 6 skeleton_a) & displaced hill/dock generic blocks.
    """
    if dst_fn not in ("scn_town_16_center.sco", "scn_town_16_walls.sco"):
        return objs, 0

    def add_p(out_list, name, x, y, z, yaw=0.0, sx=1.0, sy=1.0, sz=1.0):
        hit = props_lower.get(name.lower())
        if not hit:
            raise KeyError(f"Bamberg landmark prop {name!r} missing from ID_scene_props.py")
        out_list.append(make_sco_prop(hit[0], hit[1], x, y, z, yaw, sx, sy, sz))

    drop_names = {"spr_light_red", "spr_gourd_spike", "spr_skeleton_a"}
    out = []
    removed = 0
    for obj in objs:
        if obj[0] == 0:
            low = obj[3].lower()
            x, y, z = struct.unpack_from("<fff", obj[2], 40)
            if low in drop_names:
                removed += 1
                continue
            # Clear displaced East Hill square_keep/round_tower stack where 4-Tower Cathedral rises
            if low in ("spr_k1h_square_keep_a", "spr_k1h_square_keep_e") and x > 300.0 and 215.0 <= y <= 245.0:
                removed += 1
                continue
            if low in ("spr_k1h_small_round_tower_a", "spr_k1h_small_round_tower_roof_a") and 304.0 <= x <= 314.0 and 236.0 <= y <= 246.0:
                removed += 1
                continue
            # Clear generic riverfront houses replaced by Little Venice fishermen's houses
            if dst_fn == "scn_town_16_center.sco" and low in ("spr_k1h_town_house_e", "spr_k1h_town_house_j") and y < 120.0:
                removed += 1
                continue
        out.append(obj)

    # 1. East Hill 4-Tower Bamberg Cathedral (dominates skyline in BOTH center & walls!)
    add_p(out, "spr_k1b_four_tower_cathedral", 308.0, 236.0, 44.0, yaw=95.0)

    # 2. South Riverfront Old Bridge Town Hall (spanning the real Z=0 water channel!)
    add_p(out, "spr_k1b_bridge_town_hall", 183.0, 108.0, 0.0, yaw=-12.0)

    if dst_fn == "scn_town_16_center.sco":
        # 3. South Riverfront Little Venice (5 grey-plaster Fachwerk houses w/ balconies & water-level boat sheds)
        for lx, ly, lz, lyaw in [
            (158.5, 114.5, 0.2, -82.0),
            (156.5, 104.5, 0.2, -85.0),
            (154.5,  94.5, 0.2, -88.0),
            (147.0,  83.5, 0.2, -78.0),
            (166.0,  61.5, 0.2,  12.0),
        ]:
            add_p(out, "spr_k1b_little_venice_house", lx, ly, lz, yaw=lyaw)

        # 4. Drudenhaus Witch Prison + Exclusive Lady Justice in Civic Square
        add_p(out, "spr_k1b_drudenhaus",   224.2, 205.5, 10.2, yaw=135.0)
        add_p(out, "spr_k1b_lady_justice", 219.2, 210.5, 10.2, yaw=135.0)

        # 5. Bespoke Gutenberg Vertical Twin-Post Printing Workshop (2 presses in Guild Market Courtyard)
        add_p(out, "spr_k1b_gutenberg_press", 209.5, 208.2, 10.2, yaw=-35.0)
        add_p(out, "spr_k1b_gutenberg_press", 206.4, 209.6, 10.2, yaw=-15.0)

    return out, removed


def main():
    if not os.path.isdir(WSC_SCO_DIR) or not os.path.isdir(os.path.join(LAB_DIR, "SceneObj")):
        print(f"[SKIP] inject_wsc_stronghold_props.py: external donor directory {WSC_SCO_DIR} not present; keeping existing SceneObj/ intact.")
        return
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
            if dst_fn in ("scn_town_1_center.sco", "scn_town_1_walls.sco") and "spr_k4_flensed_sperm_whale" in props_lower:
                # Clear WSC's small placeholder fish/cart/baskets on the Z=2.89m harbor pier (X=124..136, Y=119..124)
                before_k4 = len(filtered_objs)
                kept_k4 = []
                for o in filtered_objs:
                    if o[0] == 0:
                        nm_l = o[3].lower()
                        px, py, pz = struct.unpack_from("<fff", o[2], 40)
                        if (
                            nm_l in ("spr_fish_a", "spr_cart", "spr_basket_big", "spr_basket_a", "spr_basket_big_green")
                            and 124.0 <= px <= 135.5
                            and 119.5 <= py <= 123.5
                            and pz < 5.0
                        ):
                            continue
                    kept_k4.append(o)
                wh_hit = props_lower["spr_k4_flensed_sperm_whale"]
                # Place 14.6m Flensed Dead Sperm Whale on the Z=2.89m pier dead-ahead of EP0/EP1=(113.9, 125.3, 11.7)
                # at yaw=44 deg: snout front-left (NW), tail rear-right (SE), flensed flank/jaw facing viewer, derrick behind!
                kept_k4.append(make_sco_prop(wh_hit[0], wh_hit[1], 132.6, 123.8, 2.89, 44.0))
                print(
                    f"  [Whaling Capital -> {dst_fn}] cleared {before_k4 - (len(kept_k4) - 1)} placeholder fish/baskets, "
                    f"placed spr_k4_flensed_sperm_whale at (132.6, 123.8, 2.89) dead-ahead of player spawn"
                )
                filtered_objs = kept_k4
            elif dst_fn in ("scn_town_6_center.sco", "scn_town_6_walls.sco"):
                filtered_objs, _tol_rm = apply_toledo_landmarks(dst_fn, filtered_objs, props_lower)
                print(f"  [Toledo landmarks -> {dst_fn}] removed {_tol_rm} Sigmar/old props, placed Alcazar + Cathedral + Stairs + Gate Cross" + (" + Plaza Tribunal/Stands + West Quemadero (Bucharest Pyre)" if "center" in dst_fn else " + Siege Plinths"))
            elif dst_fn in ("scn_town_7_center.sco", "scn_town_7_walls.sco") and "spr_k1i_bishop_keep" in props_lower:
                filtered_objs, _itr_rm = apply_itras_landmarks(dst_fn, filtered_objs, props_lower)
                print(f"  [Itras landmarks -> {dst_fn}] stripped {_itr_rm} fantasy props, placed Summit Bishop Fortress" + (" + 8 Saint Bridge + 14 Via Crucis Shrines + Penance Cross + 1576 Juliusspital Cloister/Beds" if "center" in dst_fn else ""))
            elif dst_fn in ("scn_town_16_center.sco", "scn_town_16_walls.sco") and "spr_k1b_four_tower_cathedral" in props_lower:
                filtered_objs, _bam_rm = apply_bamberg_landmarks(dst_fn, filtered_objs, props_lower)
                print(f"  [Bamberg landmarks -> {dst_fn}] stripped {_bam_rm} clutter/displaced props, placed 4-Tower Cathedral + Bridge Town Hall" + (" + 5 Little Venice Houses + Drudenhaus + Exclusive Lady Justice + 2 Gutenberg Presses" if "center" in dst_fn else ""))
            elif dst_fn == "scn_town_16_prison.sco" and "spr_k1b_interrogation_table" in props_lower:
                for pnm, px, py, pz, pyaw in [
                    ("spr_k1b_interrogation_table",  0.30,  5.70, 0.0, 180.0),
                    ("spr_light",                    0.30,  5.70, 1.35,  0.0),
                    ("spr_k1b_gutenberg_press",     -5.15,  8.65, 0.0,  90.0),
                    ("spr_chair_trunk_b",            0.30,  6.75, 0.0,   0.0),
                    ("spr_chair_trunk_b",            0.30,  4.45, 0.0, 180.0),
                    ("spr_k1b_interrogation_table", -12.10, 8.65, 0.0,  90.0),
                    ("spr_light",                   -12.10, 8.65, 1.35,  0.0),
                ]:
                    hit = props_lower[pnm.lower()]
                    filtered_objs.append(make_sco_prop(hit[0], hit[1], px, py, pz, pyaw))
                print("  [Bamberg Drudenhaus -> scn_town_16_prison.sco] dressed unique Witch-Trial Interrogation Cell (+7 props)")
            elif dst_fn in ("scn_town_6_castle.sco", "scn_town_6_arena.sco"):
                before_n = len(filtered_objs)
                filtered_objs = [
                    o for o in filtered_objs
                    if not (o[0] == 0 and o[3].lower() in ("spr_k1h_statue_sigmar", "spr_k1h_statue_sigmar2", "spr_k1h_empire_church_of_sigmar"))
                ]
                if len(filtered_objs) < before_n:
                    print(f"  [Toledo cleanup -> {dst_fn}] removed {before_n - len(filtered_objs)} Sigmar statue/temple remnants")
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
