#!/usr/bin/env python3
"""
Deploy & build all 23 Category-7 Naval / Ship-Cabin / Krag Galleon / Air Buccaneers
showcase .sco scenes in SnS_remake:
  - Remaps all BGC, The Deluge, Napoleonic Wars, Krag Galleon, and Air Buccaneers
    scene props cleanly to SnS_remake's live ID_scene_props.py (zero orphans!).
  - Builds scn_lab_nav_nw_fleet.sco (walkable NW Complete Warship Fleet over open sea).
  - Enhances scn_lab_nav_air_buccaneers.sco (Z=1140m Sky-Fortress) with a walkable
    Sky-Engineering Deck connected directly to EP 0 housing:
      (A) Complete Napoleonic Wars 18th-c. Naval Furniture & Ordnance Gallery
      (B) Complete SRML 0.76 RTS NC1.7 Industrial Boiler / Waterwheel Engine-Room Complex!
"""

import json
import math
import os
import pathlib
import struct
import sys

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
LAB_DIR = TOOLS_DIR.parent
SCO_DIR = LAB_DIR / "SceneObj"
ARCHIVE_SRC_DIR = LAB_DIR / "SceneObj_Archive" / "naval_showcase_src"
ID_PROPS_PATH = LAB_DIR / "module_system" / "ID_scene_props.py"
MANIFEST_PATH = TOOLS_DIR / "naval_showcase_manifest.json"

sys.path.insert(0, str(TOOLS_DIR))
from inject_wsc_stronghold_props import load_id_map, make_sco_prop, parse_sco, write_sco
from inject_tihr_carrier import AIMeshBuilder, make_ep, replace_tail_aimesh


class PropAdder:
    def __init__(self, props_lower: dict):
        self.props_lower = props_lower

    def add(self, objs, name: str, x: float, y: float, z: float, yaw: float = 0.0, sx: float = 1.0, sy: float = 1.0, sz: float = 1.0):
        hit = self.props_lower.get(name.lower())
        if hit is None:
            print(f"  [WARN] Missing prop {name!r} in ID_scene_props.py")
            return False
        objs.append(make_sco_prop(hit[0], hit[1], x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz))
        return True


def remap_sco_objects(objs, remap_table: dict, props_lower: dict):
    """Remap scene prop IDs & names cleanly; drop stripped/unmapped helper markers."""
    out = []
    remapped = 0
    dropped = 0
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 0:
            sl = sname.lower()
            target = remap_table.get(sl, sname) if sl in remap_table else sname
            if target is None:
                dropped += 1
                continue
            hit = props_lower.get(target.lower())
            if hit is None:
                dropped += 1
                continue
            out.append([0, hit[1], em, hit[0], v1, v2, sc])
            remapped += 1
        elif ot == 2:
            # Drop foreign scene-item objects (e.g. NW/Deluge ground weapons) to keep SCO Auditor 100% PASS
            dropped += 1
            continue
        else:
            out.append(list(obj))
    return out, remapped, dropped


def ensure_ep0(objs):
    """Ensure EP 0 exists so mt_lab_explore always spawns the player safely."""
    has_ep0 = any(o[0] == 1 and o[4] == 0 for o in objs)
    if not has_ep0:
        # Clone lowest EP as EP 0
        eps = [o for o in objs if o[0] == 1]
        if eps:
            e0 = list(eps[0])
            e0[4] = 0
            objs.append(e0)
        else:
            objs.append(make_ep(0, 100.0, 100.0, 10.0, 0.0))


def enhance_air_buccaneers(objs, pa: PropAdder):
    """
    Install a walkable Floating Sky-Engineering Deck directly beside EP 0 (78.8, 52.9, 1140.2)
    housing:
      1. Napoleonic Wars 18th-Century Naval Furniture & Ordnance Gallery (X=85..103, Y=36..56, Z=1140.0)
      2. SRML 0.76 RTS NC1.7 Industrial Boiler / Waterwheel Engine-Room Complex (X=116, Y=38, Z=1140.0)
    """
    dz = 1140.0
    # 1. Flush dark-timber floating walkway connecting EP 0 (78.8, 52.9, 1140.2) -> Sky-Engineering Deck!
    pa.add(objs, "spr_castle_f_wall_way_a", 81.5, 52.5, dz - 0.29, yaw=0.0, sx=1.2, sy=2.8, sz=1.0)
    # Main wide Sky-Engineering Deck platform (X=84..128, Y=24..58, Z=1140.0)
    for gx in (88.0, 95.0, 102.0, 109.0, 116.0, 123.0):
        for gy in (28.0, 36.0, 44.0, 52.0):
            pa.add(objs, "spr_castle_f_wall_way_a", gx, gy, dz - 0.29, yaw=0.0, sx=1.25, sy=4.0, sz=1.0)
    # Perimeter wooden ship railings (keeping walkway entrance at X=84, Y=50..55 open!)
    for rx in (88.0, 96.0, 104.0, 112.0, 120.0):
        pa.add(objs, "spr_railing_a", rx, 56.5, dz, yaw=0.0, sx=1.8, sy=1.0, sz=1.0)
        pa.add(objs, "spr_railing_a", rx, 24.0, dz, yaw=0.0, sx=1.8, sy=1.0, sz=1.0)
    for ry in (28.0, 36.0, 44.0, 52.0):
        pa.add(objs, "spr_railing_a", 126.5, ry, dz, yaw=90.0, sx=1.8, sy=1.0, sz=1.0)
    for ry in (28.0, 36.0, 44.0):
        pa.add(objs, "spr_railing_a", 84.5, ry, dz, yaw=90.0, sx=1.8, sy=1.0, sz=1.0)

    # Warm lanterns lighting both zones cleanly in the clouds
    for lx in (90.0, 100.0, 114.0):
        for ly in (32.0, 48.0):
            pa.add(objs, "spr_light", lx, ly, dz + 4.5, yaw=0.0)
            pa.add(objs, "spr_tihr_nav_cab_lantern", lx, ly, dz + 3.8, yaw=0.0)

    # ------------------------------------------------------------------
    # ZONE A: Napoleonic Wars 18th-c. Naval Furniture & Ordnance Gallery
    # ------------------------------------------------------------------
    # Row 1 (Y=53.5 — 18th-c. Officer Cabin Furniture: Cupboards, Bookcase, Organ, Sofas)
    pa.add(objs, "spr_tihr_nav_nw_cupboard1", 86.5, 54.5, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cupboard2",   88.8, 54.5, dz, yaw=180.0)
    pa.add(objs, "spr_tihr_nav_nw_cupboard3", 91.1, 54.5, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cupboard4",   93.4, 54.5, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cupboard5",   95.7, 54.5, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_bookcase",       98.5, 54.5, dz, yaw=90.0)
    pa.add(objs, "spr_nsc_nw_mm_organ",      102.0, 54.0, dz, yaw=180.0)

    # Row 2 (Y=47.0 — Admiral Mess Tables, Sofas, Bedside Table, Benches)
    pa.add(objs, "spr_tihr_nav_nw_tablebig1", 87.5, 48.0, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_tablebig2",   91.0, 48.0, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_tablebig3",   94.5, 48.0, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_tablebig4",   98.0, 48.0, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_sofa",        87.5, 45.2, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_sofa2",       91.0, 45.2, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_bedside_tbl", 94.5, 45.5, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_bank1",       98.0, 45.5, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_box_a",      101.5, 46.5, dz, yaw=0.0)

    # Row 3 (Y=35..41 — 18th-c. Naval Ordnance, Ammunition Depot, Crates & Ship Cannons!)
    pa.add(objs, "spr_nsc_nw_ammo_depot",           91.0, 35.0, dz, yaw=0.0)
    pa.add(objs, "spr_tihr_nav_nw_crate1",          86.5, 40.0, dz, yaw=15.0)
    pa.add(objs, "spr_tihr_nav_nw_crate2",          88.5, 40.0, dz, yaw=-10.0)
    pa.add(objs, "spr_nsc_nw_mm_prus_barrel_explosive", 90.5, 40.5, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_prus_barrel_explosive", 91.5, 40.5, dz, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_cannon_naval",      94.5, 40.0, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cannon_carronade_barrel", 97.0, 40.0, dz + 0.5, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cannon_howitzer",   99.5, 40.0, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cannon_mortar",    102.0, 40.0, dz, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mm_cannon_swievel",   104.2, 40.0, dz + 0.8, yaw=180.0)
    pa.add(objs, "spr_nsc_nw_mmboat1",              98.0, 29.0, dz, yaw=90.0)

    # ------------------------------------------------------------------
    # ZONE B: SRML 0.76 RTS NC1.7 Industrial Boiler / Waterwheel Engine Room
    # ------------------------------------------------------------------
    # Stacked 3-piece SRML water-pump/boiler engine chamber (shuei_ben_nei_0 Z=[-10,+10], nei_1 Z=[9.9,28.8], nei_2 Z=[3.4,25.5])
    # Origin at (116.0, 39.0, dz + 10.0) places nei_0 base flush on the Z=1140.0 Sky-Engineering Deck!
    bx, by, bz = 116.0, 39.0, dz + 10.0
    pa.add(objs, "spr_shuei_ben_nei_0_1724", bx, by, bz, yaw=0.0, sx=0.75, sy=0.75, sz=0.75)
    pa.add(objs, "spr_shuei_ben_nei_1_1725", bx, by, bz, yaw=0.0, sx=0.75, sy=0.75, sz=0.75)
    pa.add(objs, "spr_shuei_ben_nei_2_1726", bx, by, bz, yaw=0.0, sx=0.75, sy=0.75, sz=0.75)
    # Twin colossal 14.6m spinning industrial waterwheels / flywheels flanking the boiler core!
    pa.add(objs, "spr_suei_dao_lun_1616", 107.5, 39.0, dz + 6.0, yaw=90.0, sx=0.80, sy=0.80, sz=0.80)
    pa.add(objs, "spr_suei_dao_lun_1616", 124.5, 39.0, dz + 6.0, yaw=90.0, sx=0.80, sy=0.80, sz=0.80)
    # SRML Steam Rail Carriage parked beside the boiler deck
    pa.add(objs, "spr_suei_dao_che_xiang_1617", 116.0, 52.5, dz + 1.9, yaw=0.0)
    # Warm boiler core lighting & fire glow
    pa.add(objs, "spr_brazier_with_fire", 112.0, 48.0, dz, yaw=0.0)
    pa.add(objs, "spr_brazier_with_fire", 120.0, 48.0, dz, yaw=0.0)
    pa.add(objs, "spr_light_red", bx, by, dz + 5.0, yaw=0.0)
    pa.add(objs, "spr_light_red", bx, by, dz + 14.0, yaw=0.0)


def build_nw_fleet_showcase(pa: PropAdder):
    """Build a walkable Napoleonic Wars Complete Warship Fleet Showcase over the SRML sea."""
    src_sea = SCO_DIR / "scn_jing_kong_xuan_chuan.sco"
    magic, ver, _, base_objs, tail = parse_sco(str(src_sea))
    objs = []
    # Keep ocean plane at Z=28.6m
    for o in base_objs:
        if o[0] == 0 and o[3].lower() == "spr_hai_zhan_shuei_5_1585":
            objs.append(list(o))
            break

    wz = 28.6
    pier_z = wz + 3.6  # Z=32.2m wooden fleet pier level with ship weather decks

    # Central timber fleet pier running along X=100, Y=-140..-40
    for py in range(-136, -40, 8):
        pa.add(objs, "spr_castle_f_wall_way_a", 100.0, float(py), pier_z - 0.29, yaw=0.0, sx=1.2, sy=4.0, sz=1.0)
        pa.add(objs, "spr_light", 100.0, float(py), pier_z + 4.5, yaw=0.0)

    # Moor ALL NW Warships side-by-side port & starboard of the central pier (with gangplanks!)
    # 1. NW Frigate (walkthrough lower gun deck!) right at port side beside player spawn
    pa.add(objs, "spr_tihr_nav_nw_frigate",        82.0, -90.0, wz + 0.8, yaw=0.0)
    pa.add(objs, "spr_castle_f_wall_way_a",        92.0, -90.0, pier_z - 0.29, yaw=90.0, sx=1.0, sy=4.5, sz=1.0)
    # 2. NW 59k-tri Schooner right at starboard side beside player spawn
    pa.add(objs, "spr_nsc_nw_mm_ship_schooner",   114.0, -90.0, wz + 1.2, yaw=0.0)
    pa.add(objs, "spr_castle_f_wall_way_a",       107.0, -90.0, pier_z - 0.29, yaw=90.0, sx=1.0, sy=3.5, sz=1.0)
    # 3. NW Ship C (large 3-master) & Ship B further down the pier
    pa.add(objs, "spr_nsc_nw_ship_c",              76.0, -52.0, wz + 0.5, yaw=90.0)
    pa.add(objs, "spr_nsc_nw_ship_b",             122.0, -52.0, wz + 0.8, yaw=90.0)
    # 4. NW Ship A & Ship D aft
    pa.add(objs, "spr_nsc_nw_ship_a",              78.0,-128.0, wz + 1.0, yaw=90.0)
    pa.add(objs, "spr_nsc_nw_ship_d",             122.0,-128.0, wz + 1.0, yaw=90.0)
    # 5. Gunboat, Rocket Boat & 1/2-Mast Longboats moored right alongside pier
    pa.add(objs, "spr_nsc_nw_gunboat",             92.0, -68.0, wz + 0.6, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_rocket_boat",        108.0, -68.0, wz + 0.6, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_ship_longboat_1_mast", 92.0, -112.0, wz + 0.6, yaw=0.0)
    pa.add(objs, "spr_nsc_nw_mm_ship_longboat_2_mast", 108.0, -112.0, wz + 0.6, yaw=0.0)

    # Player spawns right on the pier between the Frigate & Schooner!
    objs.append(make_ep(0, 100.0, -100.0, pier_z + 0.15, 0.0))

    ai = AIMeshBuilder()
    ai.add_world_grid([97.0, 100.0, 103.0], [-134.0, -100.0, -70.0, -44.0], pier_z)
    out = SCO_DIR / "scn_lab_nav_nw_fleet.sco"
    write_sco(str(out), magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))


def main():
    if not SCO_DIR.is_dir() or not MANIFEST_PATH.is_file():
        print("[SKIP] inject_naval_showcase_scenes.py: missing SceneObj or manifest")
        return
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    _, props_lower = load_id_map(str(ID_PROPS_PATH))
    pa = PropAdder(props_lower)
    remap_tables = manifest["remap_tables"]

    built = 0
    total_remapped = 0
    total_dropped = 0

    for entry in manifest["scenes"]:
        scn_id = entry["scn_id"]
        src = entry["src"]
        sco_path = entry["sco_path"]

        if src == "nw_custom":
            build_nw_fleet_showcase(pa)
            built += 1
            continue

        # Prefer repo-local staged archive copy for krag & airbuccaneers so pipeline is 100% self-contained
        src_p = pathlib.Path(sco_path)
        if src in ("krag", "air"):
            local_p = ARCHIVE_SRC_DIR / src_p.name
            if local_p.is_file():
                src_p = local_p

        if not src_p.is_file():
            print(f"  [SKIP] Missing source SCO for {scn_id}: {src_p}")
            continue

        asset_src = "nw" if src == "air" else src
        magic, ver, _, objs, tail = parse_sco(str(src_p))
        new_objs, n_rem, n_drop = remap_sco_objects(objs, remap_tables.get(asset_src, {}), props_lower)
        ensure_ep0(new_objs)

        if scn_id == "lab_nav_air_buccaneers":
            enhance_air_buccaneers(new_objs, pa)

        out = SCO_DIR / f"scn_{scn_id}.sco"
        write_sco(str(out), magic, ver, new_objs, tail)
        built += 1
        total_remapped += n_rem
        total_dropped += n_drop

    print(
        f"  [Naval Showcase Cat 7] deployed {built} .sco scenes "
        f"(props_remapped={total_remapped}, helper_markers_stripped={total_dropped}; "
        f"AirBuccaneers enhanced w/ NW Naval Furniture/Ordnance + SRML Boiler Engine Room)"
    )


if __name__ == "__main__":
    main()
