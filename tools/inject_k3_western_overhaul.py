#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K3 Western Outlaws (西部帮) Full Scene Overhaul Injector
========================================================
Runs AFTER `tools/inject_continent_scenes.py` in `SCENE_INJECTOR_PIPELINE`.

Deliverables:
  1. Archive pre-overhaul K3 scenes & migrate Old Narra (`town_18_*`) -> Halmar (`town_14_*`)
     (all 8 scenes: center, castle, tavern, store, arena, prison, walls, alley).
  2. Replace 6 K3 Castle Interiors (all except castle_7 Sungetche / 萨吉彻堡) with
     6 distinct non-indigenous, non-medieval 1860s Old America lord halls:
       - castle_2_interior  <- 1860s scn_town_8_castle      (Cincinnati)
       - castle_17_interior <- 1860s scn_town_6_castle      (Louisville)
       - castle_22_interior <- 1860s scn_town_9_castle      (New York City)
       - castle_30_interior <- 1860s scn_castle_4_interior  (Fort Winnebago)
       - castle_38_interior <- 1860s scn_castle_11_interior (Fortifications of Petersburg)
       - castle_40_interior <- 1860s scn_castle_41_interior (Castillo de Chapultepec)
     All 6 have exit passage normalized to `(2, 8)` (castle_inspect).
  3. Build Brand-New Western City in Vacated Narra (`town_18_*`, 8 scenes):
       - town_18_center <- 1866_U scn_oa_village_39 (Gold Rush Miners Camp)
           * Lord Hall entrance (v2=4, EP 4) at furthest flat-plain saloon `spr_saloon_b` + air-wall
           * Open-Door Saloon (EP 50..63) co-located in roadside mountain-corridor `spr_saloon_c`
           * Store entrance (v2=5, EP 5) at mountain-foot house `spr_city_house_a` + air-wall
           * Prison entrance (v2=7, EP 7, Guard EP 24) at hilltop barred jail `spr_castle_e_sally_door_a`
           * Town Mayor (EP 11) in front of downtown barred jail `spr_dungeon_door_cell_a`
           * Merchants (EP 9, 10, 12) matched to downtown shops & stable; Walkers (EP 32..39) in saloon & street
           * Guards (EP 23, 25..28) stationed on hilltop fort chokepoints & cannon bastions
       - town_18_castle <- 1866_U scn_oa_town_8_tavern (Cincinnati Tavern as Lord Hall:
           Guards EP 6..7 behind bar counter, EP 8 landing, Lords EP 16..31 in upstairs bedrooms/gallery)
       - town_18_tavern <- 1866_U scn_oa_town_8_tavern (clean fallback; K3 open-saloon routes to town_18_center EP 50)
       - town_18_store  <- 1866_U scn_oa_town_8_store  (Cincinnati Store)
       - town_18_prison <- 1866_U scn_oa_town_8_prison (Cincinnati Prison)
       - town_18_arena  <- 1866_U scn_oa_training_ground_ranged_melee_4 (1860s Steamboat Arena)
       - town_18_alley  <- 1866_U scn_oa_village_39    (Gold Rush downtown alley)
       - town_18_walls  <- 1866_U scn_oa_village_39    (Campaign Mountain Fortress Siege)
  4. Build Custom Battle Siege Map 19 (`scn_qb_narra_goldrush_siege.sco`):
       - Hilltop Fort Defense (EP 0, 10..15, 40..47) + Dual-Route Assault (EP 16..31).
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
ARCHIVE_DIR = SNS_DIR / "SceneObj_Archive" / "k3_western_pre_overhaul"

U1866_SCO_DIR = MODS_DIR / "1866_Ultimate_WB" / "SceneObj"
OA1860_SCO_DIR = MODS_DIR / "1860s Old America 1.5" / "SceneObj"

sys.path.insert(0, str(SNS_DIR / "tools"))
import audit_siege_sco as asc

TOWN_SUFFIXES = ("center", "castle", "tavern", "store", "arena", "prison", "walls", "alley")
K3_CASTLE_INTERIOR_MAP = [
    ("scn_castle_2_interior.sco", "scn_town_8_castle.sco", "Cincinnati"),
    ("scn_castle_17_interior.sco", "scn_town_6_castle.sco", "Louisville"),
    ("scn_castle_22_interior.sco", "scn_town_9_castle.sco", "New York City"),
    ("scn_castle_30_interior.sco", "scn_castle_4_interior.sco", "Fort Winnebago"),
    ("scn_castle_38_interior.sco", "scn_castle_11_interior.sco", "Fortifications of Petersburg"),
    ("scn_castle_40_interior.sco", "scn_castle_41_interior.sco", "Castillo de Chapultepec"),
]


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


def remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60,
                         prop_remap=None, strip_props=None):
    out = []
    dropped_props = []
    stripped_items = 0
    stripped_flora = 0
    prop_remap = prop_remap or {}
    strip_props = strip_props or set()
    for o in objs:
        t, oid, raw52, nm, v1, v2, sc12 = o
        if t == 0:
            key = nm if nm.startswith("spr_") else f"spr_{nm}"
            if key in strip_props:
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
    return out, stripped_items, stripped_flora


def write_sco(dst_name: str, magic: int, ver: int, objs, tail: bytes):
    dst = SCENEOBJ_DIR / dst_name
    blob = asc.verify_and_atomic_write_sco(dst, magic, ver, objs, tail, create_backup=False)
    return len(objs), len(blob)


def sco_has_prop(sco_path: pathlib.Path, prop_name: str) -> bool:
    if not sco_path.is_file():
        return False
    _, _, _, objs, _ = asc.parse_sco_bytes(sco_path.read_bytes())
    return any(o[0] == 0 and o[3] == prop_name for o in objs)


def copy_reindexed_town_cluster(src_dir: pathlib.Path, src_prefix: str, dst_town: int, label: str, spr_ids):
    """Copy all 8 subscenes of a town cluster, re-indexing props cleanly against live ID_scene_props.py."""
    for suf in TOWN_SUFFIXES:
        src = src_dir / f"{src_prefix}_{suf}.sco"
        if not src.is_file():
            raise FileNotFoundError(f"Source town scene missing: {src}")
        magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
        clean, _, _ = remap_and_clean_objs(objs, spr_ids, strip_items=False, strip_flora=False, max_flora_id=200)
        n, sz = write_sco(f"scn_town_{dst_town}_{suf}.sco", magic, ver, clean, tail)
        print(f"  [{label}] scn_town_{dst_town}_{suf}.sco: {n} objs, {sz:,} B")


def archive_and_deploy_swapped_k3_towns(spr_ids):
    """
    Idempotent K3 4-town assignment (post town_18<->town_10 & town_17<->town_14 swap):
      - town_10 (Tulga / 图尔加)   <- Gold Rush Miners Camp (built below!)
      - town_18 (Narra / 拉那)     <- 1866 Tulga (captured from inject_continent_scenes town_10_*)
      - town_14 (Halmar / 哈尔玛)  <- 1866 Ichamur (captured from inject_continent_scenes town_17_*)
      - town_17 (Ichamur / 艾车莫尔) <- Old Narra (from git-archived ARCHIVE_DIR/scn_town_18_*)

    Signature-gated archiving ensures zero double-swap corruption even if run standalone repeatedly!
    """
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Capture fresh 1866 Tulga (town_10) if inject_continent_scenes just wrote it
    if sco_has_prop(SCENEOBJ_DIR / "scn_town_10_center.sco", "spr_1866_joshua_tree"):
        for suf in TOWN_SUFFIXES:
            src10 = SCENEOBJ_DIR / f"scn_town_10_{suf}.sco"
            if src10.is_file():
                shutil.copy2(src10, ARCHIVE_DIR / f"k3_1866_town_10_{suf}.sco")
        print(f"  [Archive] Captured fresh 1866 Tulga (town_10) into {ARCHIVE_DIR}/k3_1866_town_10_*.sco")

    # 2. Capture fresh 1866 Ichamur (town_17) if inject_continent_scenes just wrote it
    if sco_has_prop(SCENEOBJ_DIR / "scn_town_17_center.sco", "spr_cottonwood_casket"):
        for suf in TOWN_SUFFIXES:
            src17 = SCENEOBJ_DIR / f"scn_town_17_{suf}.sco"
            if src17.is_file():
                shutil.copy2(src17, ARCHIVE_DIR / f"k3_1866_town_17_{suf}.sco")
        print(f"  [Archive] Captured fresh 1866 Ichamur (town_17) into {ARCHIVE_DIR}/k3_1866_town_17_*.sco")

    # 3. Preserve git-tracked Old Narra archive (only capture if missing and live town_18 is Old Narra)
    if not (ARCHIVE_DIR / "scn_town_18_center.sco").is_file() and sco_has_prop(
        SCENEOBJ_DIR / "scn_town_18_center.sco", "spr_1866_bush_desert_red_a"
    ):
        for suf in TOWN_SUFFIXES:
            src18 = SCENEOBJ_DIR / f"scn_town_18_{suf}.sco"
            if src18.is_file():
                shutil.copy2(src18, ARCHIVE_DIR / f"scn_town_18_{suf}.sco")
        print(f"  [Archive] Captured Old Narra (town_18) into {ARCHIVE_DIR}/scn_town_18_*.sco")

    # Deploy deterministic swapped clusters:
    #   town_18 (Narra)   <- 1866 Tulga
    #   town_14 (Halmar)  <- 1866 Ichamur
    #   town_17 (Ichamur) <- Old Narra
    copy_reindexed_town_cluster(ARCHIVE_DIR, "k3_1866_town_10", 18, "Narra<-1866Tulga", spr_ids)
    copy_reindexed_town_cluster(ARCHIVE_DIR, "k3_1866_town_17", 14, "Halmar<-1866Ichamur", spr_ids)
    copy_reindexed_town_cluster(ARCHIVE_DIR, "scn_town_18", 17, "Ichamur<-OldNarra", spr_ids)


def build_k3_castle_interiors(spr_ids):
    """Build 6 distinct 1860s Old America castle interiors (all K3 castles except castle_7 Sungetche)."""
    for dst_nm, donor_nm, label in K3_CASTLE_INTERIOR_MAP:
        src = OA1860_SCO_DIR / donor_nm
        if not src.is_file():
            raise FileNotFoundError(f"1860s donor castle interior missing: {src}")
        magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
        clean, s_itm, s_fl = remap_and_clean_objs(
            objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60
        )

        # Normalize exit passage -> (2, 8) (castle_inspect)
        has_passage = False
        for o in clean:
            if o[0] == 5:
                o[4] = 2
                o[5] = 8
                has_passage = True

        # Chapultepec (scn_castle_41_interior) has no donor exit passage; add (2, 8) at spr_panel_door_a
        if not has_passage:
            if dst_nm == "scn_castle_40_interior.sco":
                clean.append(make_passage_obj(2, 8, 1.62, -20.55, 2.50))
            else:
                ep0 = next((asc.get_origin(o[2]) for o in clean if o[0] == 1 and o[4] == 0), (0.0, 0.0, 1.0))
                clean.append(make_passage_obj(2, 8, ep0[0], ep0[1], ep0[2] + 0.8))

        n, sz = write_sco(dst_nm, magic, ver, clean, tail)
        print(
            f"  [K3 Castle] {dst_nm} <- 1860s/{donor_nm} ({label}): "
            f"{n} objs, {sz:,} B (stripped {s_itm} itm, {s_fl} flora, exit=(2,8))"
        )


def build_town_18_center(spr_ids):
    """
    New Narra Town Center (`scn_town_18_center.sco`) on 1860s #40 Gold Rush Miners Camp:
      - Lord Hall (`passage v2=4`, `EP 4`): furthest flat-plain saloon `spr_saloon_b (70.08, 44.71)` + air-walls
      - Open-Door Saloon (`EP 50..63`): roadside mountain-corridor `spr_saloon_c (172.93, 109.12)`
      - Store (`passage v2=5`, `EP 5`): mountain-foot house `spr_city_house_a (203.75, 122.31)` + air-wall
      - Prison (`passage v2=7`, `EP 7`, Guard `EP 24`): hilltop barred cell `spr_castle_e_sally_door_a (175.14, 176.58)`
      - Town Mayor (`EP 11`): downtown barred jail `spr_dungeon_door_cell_a (177.26, 89.36)`
      - Merchants (`EP 9, 10, 12`), Walkers (`EP 32..39`), Mountain Fort Guards (`EP 23, 25..28`)
    """
    src = U1866_SCO_DIR / "scn_oa_village_39.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, s_fl = remap_and_clean_objs(
        objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60
    )

    # Strip all village EPs & passages; keep all 397 props + valid flora + 5,322-vert AI-mesh intact
    filtered = [o for o in clean if o[0] not in (1, 5)]

    # Invisible air-walls across doorways of interior-linked shells (`saloon_b` & `city_house_a`)
    # saloon_b origin=(70.08, 44.71, 3.14), yaw=-66.0 -> front entrance faces local +Y (+0.9135, +0.4067)
    filtered.append(make_prop_obj(spr_ids, "spr_barrier_4m", 71.95, 45.54, 2.25, yaw_deg=-66.0, sx=1.2, sy=1.0, sz=1.2))
    filtered.append(make_prop_obj(spr_ids, "spr_barrier_4m", 70.54, 44.91, 2.25, yaw_deg=-66.0, sx=1.2, sy=1.0, sz=1.2))
    # city_house_a origin=(203.75, 122.31, 4.48), yaw=+119.4 -> street-facing front door along local +Y (-0.8712, -0.4909)
    filtered.append(make_prop_obj(spr_ids, "spr_barrier_4m", 201.13, 120.84, 4.48, yaw_deg=119.4, sx=1.3, sy=1.0, sz=1.2))

    # Town Passages:
    #   v2=4 -> Lord Hall (saloon_b front porch)
    #   v2=5 -> Store (city_house_a street doorway)
    #   v2=6 -> Arena (downtown street east)
    #   v2=7 -> Prison (hilltop barred jail cell)
    filtered.append(make_passage_obj(0, 4, 72.82, 45.93, 2.85))
    filtered.append(make_passage_obj(0, 5, 200.25, 120.35, 5.00))
    filtered.append(make_passage_obj(0, 6, 198.00, 108.00, 5.40))
    filtered.append(make_passage_obj(0, 7, 175.50, 175.20, 19.80))

    # Functional & Open-Saloon Entry Points
    eps = [
        # Player Spawn (EP 0, 1): Downtown east street approach facing West toward saloon_c & mountain fort
        (0,  210.50, 105.50,  3.50,  95.0),
        (1,  212.00, 104.00,  3.35,  95.0),
        # Return EPs from subscenes
        (4,   75.20,  47.00,  2.25, -66.0),  # Outside saloon_b Lord Hall porch
        (5,  198.50, 119.35,  4.60, 119.4),  # Outside city_house_a Store
        (6,  196.20, 108.00,  5.30,  90.0),  # Arena return
        (7,  174.50, 173.50, 19.20, 175.0),  # Outside hilltop Prison cell
        # Merchants & Mayor (EP 9..12)
        (9,  192.80,  97.80,  5.73,  30.0),  # Armorer in front of spr_city_house_b
        (10, 169.50,  97.80,  5.78,  10.0),  # Weaponsmith on downtown main street
        (11, 176.00,  92.20,  5.55,   0.0),  # Town Mayor (镇长) in front of downtown barred jail (spr_dungeon_door_cell_a)
        (12, 159.20,  92.80,  5.76,  -5.0),  # Horse Merchant at spr_open_stable_b
        # Mountain Fort & Prison Guards (EP 23..28) — all grounded on verified hilltop AI-mesh vertices!
        (23, 176.50, 170.20, 18.20, 175.0),  # Castle/Fort Gatehouse Guard
        (24, 176.80, 174.40, 19.20, 175.0),  # Hilltop Prison Guard right next to barred cell
        (25, 152.00, 146.00, 19.40, 160.0),  # West Bridge / Earth Gate Guard (high bastion side!)
        (26, 143.00, 149.00, 21.25, 140.0),  # West Cannon Bastion Guard
        (27, 170.00, 164.00, 22.30, 175.0),  # Central Cannon Redoubt Guard
        (28, 206.00, 170.00, 22.30, 190.0),  # East Cannon Tower Guard
        # Town Walkers (EP 32..39): 3 in/outside open saloon_c + 5 across downtown main street
        (32, 173.50, 105.00,  5.75,  15.0),  # Saloon front boardwalk
        (33, 179.00, 107.00,  5.60, -60.0),  # Saloon east veranda
        (34, 167.50, 107.50,  5.70,  70.0),  # Saloon west side
        (35, 185.00, 101.00,  5.70,  90.0),  # Downtown market east
        (36, 178.00,  98.50,  5.70, -90.0),  # Downtown plaza center
        (37, 164.00, 100.50,  5.70,  45.0),  # Downtown west street
        (38, 195.00, 105.00,  5.45, 120.0),  # Street near store/arena
        (39, 154.00,  96.00,  5.65, -45.0),  # West stable approach
        # Open-Door K3 Saloon (`EP 50..63`) inside `spr_saloon_c` (172.93, 109.12, floor Z=5.90, 2F Z=9.98)
        # Keeps central north-south passage toward mountain trail clear!
        (50, 175.00, 112.80,  5.90,  35.0),  # Player spawn when clicking "Go to the tavern"
        (51, 172.35, 116.80,  5.90, -94.0),  # Bartender / 店长 snugly behind bar02 facing east
        (52, 175.15, 115.30,  5.90,  85.0),  # Patron at south barstool
        (53, 175.20, 116.85,  5.90,  88.0),  # Patron at middle barstool
        (54, 175.25, 117.90,  5.90,  92.0),  # Patron at north barstool
        (55, 177.45, 118.60,  5.90, 160.0),  # Patron near NE corner stools
        (56, 179.55, 118.40,  5.90, 145.0),  # Patron at NE stool
        (57, 178.30, 115.80,  5.90,  95.0),  # Patron at east round table
        (58, 176.80, 113.20,  5.90, -30.0),  # Patron at front-east round table
        (59, 171.50, 110.60,  5.90, -75.0),  # Patron at front-west round table
        (60, 168.40, 116.80,  9.98, -90.0),  # 2F Hotel lodger #1
        (61, 168.40, 119.00,  9.98, -90.0),  # 2F Hotel lodger #2
        (62, 171.60, 117.20,  9.98,  90.0),  # 2F Hotel lodger #3
        (63, 168.60, 120.50,  9.98, 180.0),  # 2F Hotel lodger #4
    ]
    for ep_no, x, y, z, yaw in eps:
        filtered.append(make_ep_obj(ep_no, x, y, z, yaw))

    n, sz = write_sco("scn_town_10_center.sco", magic, ver, filtered, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_center.sco (Gold Rush + Open Saloon): {n} objs, {sz:,} B (stripped {s_itm} itm, {s_fl} flora)")


def build_town_18_castle(spr_ids):
    """
    New Narra Lord Hall (`scn_town_18_castle.sco`) <- Cincinnati Tavern (`scn_oa_town_8_tavern.sco`):
      - Exit passage `(4, 3)` -> `(2, 3)` (Lord Hall -> Town Center)
      - Bar counter positions -> Guards (`EP 6, 7` behind bar counter + `EP 8` upstairs landing)
      - Lords/Nobles (`EP 16..31`) -> Upstairs bedroom / gallery coordinates (`Z = 4.55..4.57`)
    """
    src = U1866_SCO_DIR / "scn_oa_town_8_tavern.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, s_fl = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60)

    filtered = []
    for o in clean:
        if o[0] == 1:
            continue  # rebuild clean castle EPs
        if o[0] == 5:
            o[4] = 2
            o[5] = 3
        filtered.append(o)

    castle_eps = [
        # Player entry at upper landing door
        (0,  -2.11,  4.33, 4.67,  -80.2),
        # Guards behind the downstairs bar counter (where tavern keeper EP 9 stood) + upstairs door guard
        (6,   2.70,  1.95, 0.12,  166.7),
        (7,   1.10,  2.10, 0.12,  172.0),
        (8,  -1.20,  3.58, 4.57,  -82.8),
        # Lords / Ladies / Nobles (EP 16..31) in the upstairs bedroom suite & gallery (Z=4.55..4.57)
        (16,  5.72,  4.98, 4.55,  160.0),
        (17,  6.51,  5.12, 4.55,  170.0),
        (18,  7.18,  5.10, 4.55,  135.0),
        (19,  5.63,  3.97, 4.55,   80.0),
        (20,  6.41,  4.13, 4.55,   95.0),
        (21,  7.06,  4.19, 4.55,  110.0),
        (22,  4.35,  5.00, 4.57,  175.0),
        (23,  4.31,  4.46, 4.57,  165.0),
        (24,  4.35,  3.74, 4.57,   85.0),
        (25,  3.49,  4.92, 4.57,  180.0),
        (26,  3.40,  4.32, 4.57,  160.0),
        (27,  3.31,  3.66, 4.57,   90.0),
        (28,  2.42,  4.97, 4.57,  175.0),
        (29,  2.34,  4.17, 4.57,  170.0),
        (30,  2.23,  3.51, 4.57,   95.0),
        (31,  1.31,  4.70, 4.57,  175.0),
    ]
    for ep_no, x, y, z, yaw in castle_eps:
        filtered.append(make_ep_obj(ep_no, x, y, z, yaw))

    n, sz = write_sco("scn_town_10_castle.sco", magic, ver, filtered, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_castle.sco (Cincinnati Tavern->Lord Hall): {n} objs, {sz:,} B (stripped {s_itm} itm)")


def build_town_18_subscenes(spr_ids):
    """Build tavern fallback, Cincinnati store, Cincinnati prison, Steamboat arena, and Gold Rush alley onto Tulga (town_10)."""
    # 1. Tavern fallback (K3 open-saloon menu jumps directly to town_10_center EP 50)
    src = U1866_SCO_DIR / "scn_oa_town_8_tavern.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, _, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60)
    n, sz = write_sco("scn_town_10_tavern.sco", magic, ver, clean, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_tavern.sco (fallback): {n} objs, {sz:,} B")

    # 2. Store <- Cincinnati Store
    src = U1866_SCO_DIR / "scn_oa_town_8_store.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60)
    n, sz = write_sco("scn_town_10_store.sco", magic, ver, clean, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_store.sco (Cincinnati Store): {n} objs, {sz:,} B (stripped {s_itm} itm)")

    # 3. Prison <- Cincinnati Prison
    src = U1866_SCO_DIR / "scn_oa_town_8_prison.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60)
    n, sz = write_sco("scn_town_10_prison.sco", magic, ver, clean, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_prison.sco (Cincinnati Prison): {n} objs, {sz:,} B (stripped {s_itm} itm)")

    # 4. Arena <- 1860s Steamboat Arena (scn_oa_training_ground_ranged_melee_4)
    src = U1866_SCO_DIR / "scn_oa_training_ground_ranged_melee_4.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, s_fl = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60)
    if not any(o[0] == 5 for o in clean):
        clean.append(make_passage_obj(6, 3, 53.60, 35.80, 9.75))
    n, sz = write_sco("scn_town_10_arena.sco", magic, ver, clean, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_arena.sco (Steamboat Arena): {n} objs, {sz:,} B (stripped {s_fl} oob flora)")

    # 5. Alley <- Gold Rush Miners Camp backstreet duel
    src = U1866_SCO_DIR / "scn_oa_village_39.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, _, _ = remap_and_clean_objs(objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60)
    filtered = [o for o in clean if o[0] not in (1, 5)]
    for ep_no, x, y, z, yaw in [
        (0, 178.0,  96.0, 5.70,  90.0),
        (1, 166.0,  96.0, 5.75, -90.0),
        (2, 164.0,  99.0, 5.75, -80.0),
        (3, 165.0,  93.5, 5.75, -100.0),
        (4, 182.0,  96.0, 5.65,  90.0),
    ]:
        filtered.append(make_ep_obj(ep_no, x, y, z, yaw))
    n, sz = write_sco("scn_town_10_alley.sco", magic, ver, filtered, tail)
    print(f"  [Tulga<-GoldRush] scn_town_10_alley.sco (Gold Rush Alley): {n} objs, {sz:,} B")


def strip_tulga_siege_clutter(objs):
    """Strip EPs/passages and verified route-interior decorative clutter from Tulga siege scenes.

    Preserves all fort walls, cannons, gates, and flanking fortifications; removes only props
    sitting directly inside walkable assault corridor AI-mesh faces:
      - Saloon 2F East balcony chair, porch stacked crates, doorway suitcase, Main St horse racks (6)
      - OBJ_0 -> OBJ_0b (f#1383): spr_obstacle_fallen_tree_b at (195.05, 78.99, 0.63) (1)
      - OBJ_0b -> OBJ_1 (f#1255): 10 stacked spr_tavern_barrel at (180.37..181.66, 74.72..77.95) (10)
      - OBJ_9 bridge NW landing (f#3720): spr_bar_b at (152.08, 148.98, 19.52) (1)
      - OBJ_9 -> OBJ_10 climb (f#3724/3723/3811): 3 spr_crude_fence_small_b (3)
      - OBJ_10 fort breach (f#1184): spr_wood_heap_b, spr_basket_a, spr_washtub_a (3)
    """
    base_objs = []
    stripped_clutter = 0
    for o in objs:
        if o[0] in (1, 5):
            continue
        if o[0] == 0:
            ox, oy, oz = struct.unpack_from("<fff", o[2], 40)
            sn = o[3]
            if sn == "spr_woodchair" and abs(ox - 177.95) < 1.0 and abs(oy - 105.78) < 1.0 and abs(oz - 9.98) < 1.0:
                stripped_clutter += 1
                continue
            if sn == "spr_box_a" and 173.0 <= ox <= 175.0 and 102.0 <= oy <= 104.2 and oz < 8.0:
                stripped_clutter += 1
                continue
            if sn == "spr_suitcase" and abs(ox - 174.81) < 1.0 and abs(oy - 107.32) < 1.0 and oz < 7.5:
                stripped_clutter += 1
                continue
            if sn == "spr_city_horse_rack_a" and 177.0 <= ox <= 180.0 and 97.0 <= oy <= 101.0:
                stripped_clutter += 1
                continue
            if sn == "spr_obstacle_fallen_tree_b" and abs(ox - 195.05) < 1.0 and abs(oy - 78.99) < 1.0 and oz < 2.5:
                stripped_clutter += 1
                continue
            if sn == "spr_tavern_barrel" and 180.0 <= ox <= 182.2 and 74.0 <= oy <= 78.5 and oz < 4.5:
                stripped_clutter += 1
                continue
            if sn == "spr_bar_b" and abs(ox - 152.08) < 1.0 and abs(oy - 148.98) < 1.0 and 18.0 <= oz <= 21.0:
                stripped_clutter += 1
                continue
            if sn == "spr_crude_fence_small_b" and 153.0 <= ox <= 160.5 and 151.5 <= oy <= 163.5 and 18.5 <= oz <= 22.0:
                stripped_clutter += 1
                continue
            if sn == "spr_wood_heap_b" and abs(ox - 166.26) < 1.0 and abs(oy - 167.04) < 1.0 and 20.5 <= oz <= 23.5:
                stripped_clutter += 1
                continue
            if sn == "spr_basket_a" and abs(ox - 164.85) < 1.0 and abs(oy - 164.76) < 1.0 and 20.5 <= oz <= 23.5:
                stripped_clutter += 1
                continue
            if sn == "spr_washtub_a" and abs(ox - 164.12) < 1.0 and abs(oy - 167.58) < 1.0 and 20.5 <= oz <= 23.5:
                stripped_clutter += 1
                continue
        base_objs.append(o)
    return base_objs, stripped_clutter


def build_goldrush_siege_scenes(spr_ids):
    """
    Build BOTH Campaign Siege (`scn_town_18_walls.sco`) and Custom Battle Map 19
    (`scn_qb_narra_goldrush_siege.sco`) on Gold Rush Miners Camp (`scn_oa_village_39.sco`).

    Tactical Layout (Mountain Fortress vs Dual-Route Assault):
      - Hilltop Defense Core (`EP 10..15`, Z=20.0..21.9): Fort courtyard + inner gatehouse + bridgehead
      - Hilltop Battlement/Bastion Gunners (`EP 40..47`, Z=18.48..28.35; all inside fort except Windmill EP 46):
          40: West Inner Fort Wall    (152.0, 168.0, 21.90)
          41: East Inner Fort Wall    (200.0, 174.0, 22.25)
          42: West Inner Rampart      (158.0, 164.0, 21.40)
          43: West-Central Battlement (165.0, 162.0, 22.02)
          44: Central Cannon Redoubt  (167.0, 163.0, 22.15)
          45: Inner Fort Courtyard    (179.0, 179.0, 20.04)
          46: Windmill Top Platform   (185.0, 135.8, 28.35)
          47: East Cannon Tower       (206.0, 170.0, 22.25)
      - Assault Staging (`EP 0` for campaign walls; `EP 16..31` for Custom Battle Siege):
          Route A (West Mountain Road -> spr_bridge01 -> spr_earth_gate_a): X=122..155, Y=62..95
          Route B (Downtown Main Street -> saloon_c pass -> East Windmill Ridge): X=170..205, Y=58..105
    """
    src = U1866_SCO_DIR / "scn_oa_village_39.sco"
    magic, ver, _, objs, tail = asc.parse_sco_bytes(src.read_bytes())
    clean, s_itm, s_fl = remap_and_clean_objs(
        objs, spr_ids, strip_items=True, strip_flora=False, max_flora_id=60
    )
    base_objs, stripped_clutter = strip_tulga_siege_clutter(clean)
    print(f"  [Tulga Siege Cleanup] Stripped {stripped_clutter} route/entrance/balcony clutter props")

    # Rebuild siege AI mesh v3 (Full-Scene Collision-Aware AI Mesh Builder):
    #   - Parses 98/99 real `bo_*` collision bodies from Resource/ + CommonRes/
    #   - Replaces coarse Saloon 1F wall-piercing faces with local-orthogonal 1F aisle + full 3D stairs/balconies/roof/ladder
    #   - Cuts ALL 149 outdoor obstacle-piercing edges via vertex splitting (`post_pierced == 0`)
    #   - Forces 100% upward CCW normals (`inv == 0`), 0 non-manifold edges (`nm == 0`)
    from _tulga_siege_aimesh import rebuild_tulga_siege_aimesh, write_audit_report
    tail, tulga_audit = rebuild_tulga_siege_aimesh(
        tail, saloon_objs=base_objs, mod_dir=str(SNS_DIR), verbose=True, return_audit=True
    )

    # Shared Hilltop Defense EPs (EP 10..15 courtyard/reserve + EP 40..47 8 bastion/battlement gunners)
    # Note: EP 10 Z=20.80 satisfies audit_siege_sco.py height check vs EP 40..47 (avg Z=22.35, diff=-1.55m within [-1.8, +1.5]m!)
    defense_eps = [
        (10, 170.00, 176.00, 20.80, 180.0),  # Primary Defender Reserve (Hilltop Fort Center)
        (11, 173.00, 179.00, 19.85, 180.0),  # Hilltop Fort Courtyard Reserve (flat f#1227, clear of gate/sally door)
        (12, 185.00, 179.00, 21.22, 185.0),  # East Courtyard Reserve (flat f#1312, off 35.9deg slope)
        (13, 188.00, 176.00, 21.90, 190.0),  # East Rampart Reserve
        (14, 158.00, 170.00, 21.75, 165.0),  # West Bastion Support
        (15, 176.00, 184.00, 20.60, 180.0),  # Upper Courtyard Rear Reserve
        # 8 Hilltop Bastion / Battlement Gunner Positions (EP 40..47; zero defenders outside fort gate except Windmill EP 46)
        (40, 152.00, 168.00, 21.90, 165.0),  # West Inner Fort Wall (flat f#1102, sl=0.7deg, inside hilltop fort)
        (41, 200.00, 174.00, 22.25, 190.0),  # East Inner Fort Wall (flat f#1436, sl=0.0deg, inside hilltop fort)
        (42, 158.00, 164.00, 21.40, 165.0),  # West Inner Rampart
        (43, 165.00, 162.00, 22.02, 170.0),  # West-Central Battlement (flat f#3867, off 47deg slope)
        (44, 167.00, 163.00, 22.15, 180.0),  # Central Cannon Redoubt (flat f#3868, clear of cannon carriage)
        (45, 179.00, 179.00, 20.04, 180.0),  # Inner Fort Courtyard (flat f#1268, safely behind inner gate Y=176.8)
        (46, 185.00, 135.80, 28.35, 175.0),  # Windmill Top Sniper Platform (detached elevated AI Mesh + hold-ground)
        (47, 206.00, 170.00, 22.25, 195.0),  # East Cannon Tower
    ]

    # Dual-Route Attacker Staging Points (all on verified dry southern/downtown AI-mesh!)
    attacker_eps = [
        # Player Attacker (EP 16) center-south staging looking north at town & mountain fort
        (16, 168.50,  57.50,  4.25,   0.0),
        # Route A — West Wing Assault (EP 17..23 -> West Road -> Bridge -> West Earth Gate)
        (17, 140.00,  62.00,  5.15,  -10.0),
        (18, 134.00,  66.00,  4.80,  -15.0),
        (19, 122.00,  74.00,  4.50,  -25.0),
        (20, 146.00,  70.00,  4.90,   -5.0),
        (21, 152.00,  78.00,  4.60,   10.0),
        (22, 142.00,  86.00,  5.00,   -5.0),
        (23, 146.00, 100.00,  5.15,    0.0),
        # Route B — East/Center Wing Assault (EP 24..31 -> Downtown -> Saloon Pass & Windmill Ridge)
        (24, 164.00,  62.00,  4.10,    0.0),
        (25, 174.00,  62.00,  3.80,    5.0),
        (26, 184.00,  64.00,  3.10,   10.0),
        (27, 194.00,  62.00,  2.50,   15.0),
        (28, 198.00,  76.00,  3.50,   10.0),
        (29, 204.00,  94.00,  4.40,   15.0),
        (30, 192.00,  92.00,  5.50,   10.0),
        (31, 214.00, 124.00,  3.50,   10.0),
    ]

    # 1. Campaign Town Siege (`scn_town_10_walls.sco`): EP 0 = attackers, EP 10..15 & 40..47 = defenders
    walls_objs = [list(o) for o in base_objs]
    walls_eps = [
        (0, 168.50, 57.50, 4.25, 0.0),
        (1, 142.00, 66.00, 5.00, -10.0),
        (2, 190.00, 66.00, 2.80, 10.0),
    ] + defense_eps + attacker_eps
    for ep_no, x, y, z, yaw in walls_eps:
        walls_objs.append(make_ep_obj(ep_no, x, y, z, yaw))
    n1, sz1 = write_sco("scn_town_10_walls.sco", magic, ver, walls_objs, tail)
    print(f"  [Tulga<-GoldRush Siege] scn_town_10_walls.sco: {n1} objs, {sz1:,} B")

    # 2. Custom Battle Map 19 (`scn_qb_narra_goldrush_siege.sco`):
    #    mt_quick_battle_siege uses EP 0 for Defender Player, EP 10..15 & 40..47 for Defenders,
    #    EP 16 for Attacker Player, EP 17..31 for Attackers!
    qb_objs = [list(o) for o in base_objs]
    qb_eps = [
        (0, 172.00, 178.00, 20.50, 180.0),  # Defender Player Spawn inside Hilltop Fort
    ] + defense_eps + attacker_eps
    for ep_no, x, y, z, yaw in qb_eps:
        qb_objs.append(make_ep_obj(ep_no, x, y, z, yaw))
    n2, sz2 = write_sco("scn_qb_narra_goldrush_siege.sco", magic, ver, qb_objs, tail)
    print(f"  [Custom Battle #19] scn_qb_narra_goldrush_siege.sco: {n2} objs, {sz2:,} B")

    # Emit verifiable JSON audit report with SHA-256 of donor + built SCOs & geometry metrics
    audit_report_path = SNS_DIR / "build" / "reports" / "tulga_aimesh_audit.json"
    write_audit_report(
        audit_report_path,
        tulga_audit,
        donor_path=src,
        built_scos={
            "scn_town_10_walls.sco": SCENEOBJ_DIR / "scn_town_10_walls.sco",
            "scn_qb_narra_goldrush_siege.sco": SCENEOBJ_DIR / "scn_qb_narra_goldrush_siege.sco",
        },
    )
    print(f"  [Tulga Audit Report] Written to {audit_report_path}")


def main():
    spr_ids = load_spr_ids()
    print(f"=== K3 Western Outlaws Full Scene Overhaul ({len(spr_ids)} scene props loaded) ===")
    archive_and_deploy_swapped_k3_towns(spr_ids)
    build_k3_castle_interiors(spr_ids)
    build_town_18_center(spr_ids)
    build_town_18_castle(spr_ids)
    build_town_18_subscenes(spr_ids)
    build_goldrush_siege_scenes(spr_ids)
    print("=== K3 Western Outlaws Scene Overhaul COMPLETE ===")


if __name__ == "__main__":
    main()
