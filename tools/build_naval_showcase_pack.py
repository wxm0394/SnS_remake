#!/usr/bin/env python3
"""
Harvest, sanitize, and package ALL ship-cabin / naval warship / sky-ship showcase scenes
and their missing scene_prop assets for Category 7 of the SnS_remake Lab Scene Viewer:

  - Blood & Gold: Caribbean! (11 scenes: Captain's Cabin, Ship of the Line, Frigate,
    Large/Small Galleon, Schooner+Frigate, All-5-Warship Shipyard, 3x Caribbean Taverns,
    Ship Window Backdrop)
  - The Deluge (7 scenes: 4-Deck Galleon, 3-Deck Pinasa, Lion Pinnace, Pinnace, Sloop,
    Full Fleet Galleon vs 4 Ships, Coastal Fort vs Galleon v2)
  - Napoleonic Wars (2 scenes: MP Naval Harbor + All-NW-Warship Fleet & Gun-Deck Showcase)
  - Archive #1: krag_galleon (1).7z (2 scenes: scn_sea_4 & scn_sea_5 Dual Galleon Boarding)
  - Archive #2: airbuccaneers.zip (1 scene: scn_mp_air_buccaneers Sky-Fortress at Z=1140m,
    100% restored NW props + NW 18th-c. Naval Furniture & Ordnance Gallery + SRML
    Industrial Boiler / Waterwheel Engine-Room Complex!)

Outputs:
  - Textures/nsc_*.dds                 (Linux case-safe unique DDS copies)
  - Resource/naval_showcase_mat.brf    (Linux OpenGL Warband 1.174 sanitized materials)
  - Resource/naval_showcase_geo.brf    (exact visual meshes + original bo_* collision bodies)
  - module_system/naval_showcase_scenes.py (NAVAL_SHOWCASE_PROPS, SCENES, MENUS)
  - tools/naval_showcase_manifest.json (deterministic prop-remap table for inject_naval_showcase_scenes.py)
"""

import glob
import json
import os
import pathlib
import re
import shutil
import struct
import sys

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
LAB_DIR = TOOLS_DIR.parent
MODS_DIR = LAB_DIR.parent
GAME_DIR = MODS_DIR.parent
GOG_DIR = GAME_DIR.parent.parent

RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"
MS_DIR = LAB_DIR / "module_system"

BGC_DIR = GOG_DIR / "Blood Gold Caribbean"
BGC_MOD = BGC_DIR / "Modules" / "BG_Caribbean!_singleplayer"
BGC_RES = BGC_MOD / "Resource"
BGC_COM = BGC_DIR / "CommonRes"
BGC_TEX = BGC_DIR / "Textures"

TD_MOD = MODS_DIR / "The Deluge"
TD_RES = TD_MOD / "Resource"
TD_TEX = TD_MOD / "Textures"

NW_MOD = MODS_DIR / "Napoleonic Wars"
NW_RES = NW_MOD / "Resource"
NW_TEX = NW_MOD / "Textures"

WB_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

SCRATCH_ARCH = pathlib.Path(
    "/home/wxm/.gemini/antigravity/brain/74a46d3a-3905-4412-96ec-ed39724067cc/scratch/ship_archives"
)

sys.path.insert(0, str(TOOLS_DIR))
import fix_galvanic_and_falcon_hood as brf
from build_toledo_landmarks import pack_tag, write_full_brf
from import_tihr_naval_interiors import find_dds_file, parse_all_materials, sanitize_shader
from inject_wsc_stronghold_props import load_id_map, parse_sco
from k4_upgrade_assets import make_tex_raw


def clean_id(s: str) -> str:
    s2 = re.sub(r"[^a-zA-Z0-9_]+", "_", s.lower()).strip("_")
    s2 = re.sub(r"_+", "_", s2)
    return s2 or "prop"


def parse_scene_props_txt(path: pathlib.Path):
    out = {}
    for ln in path.read_text(errors="ignore").splitlines():
        if ln.startswith("spr_"):
            toks = ln.split()
            if len(toks) >= 4:
                out[toks[0]] = (int(toks[1]), toks[3], toks[4] if len(toks) > 4 else "0")
    return out


def parse_scenes_txt(path: pathlib.Path):
    out = {}
    for ln in path.read_text(errors="ignore").splitlines():
        if ln.startswith("scn_"):
            toks = ln.split()
            if len(toks) >= 11:
                out[toks[0]] = {
                    "flags": int(toks[2]),
                    "mesh": toks[3],
                    "body": toks[4],
                    "min_pos": (float(toks[5]), float(toks[6])),
                    "max_pos": (float(toks[7]), float(toks[8])),
                    "water_level": float(toks[9]),
                    "terrain_code": toks[10],
                }
    return out


def index_source_brfs(search_dirs):
    """
    Build fast indices across all BRFs in search_dirs:
      mesh_index[base_lower] -> (brf_path, exact_base_name)
      body_index[body_lower] -> (brf_path, exact_body_name)
    """
    mesh_index = {}
    body_index = {}
    for d in search_dirs:
        if not d.is_dir():
            continue
        for fp in sorted(glob.glob(str(d / "*.brf"))):
            p = pathlib.Path(fp)
            buf = p.read_bytes()
            # Index meshes
            pm = buf.find(b"\x04\x00\x00\x00mesh")
            if pm >= 0:
                o = pm + 8
                try:
                    cnt = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    for _ in range(cnt):
                        nm, o = brf.read_str(buf, o)
                        mf = struct.unpack_from("<I", buf, o)[0]
                        o += 4
                        _, o = brf.read_str(buf, o)
                        pc = struct.unpack_from("<I", buf, o)[0]
                        o += 4 + 12 * pc
                        bc = struct.unpack_from("<I", buf, o)[0]
                        o += 4
                        for _b in range(bc):
                            ec = struct.unpack_from("<I", buf, o + 4)[0]
                            o += 8 + 8 * ec
                        ef = struct.unpack_from("<I", buf, o)[0]
                        o += 4
                        for _e in range(ef):
                            o += 4
                            epc = struct.unpack_from("<I", buf, o)[0]
                            o += 4 + 12 * epc
                            enc = struct.unpack_from("<I", buf, o)[0]
                            o += 4 + 12 * enc
                        vc = struct.unpack_from("<I", buf, o)[0]
                        o += 4
                        wb = bool(mf & 0x20000)
                        tan = bool(mf & 0x10000)
                        o += ((28 + (13 if tan else 0)) if wb else 36) * vc
                        tc = struct.unpack_from("<I", buf, o)[0]
                        o += 4 + 12 * tc
                        if ".lod" in nm.lower():
                            continue
                        base = nm.split(".")[0]
                        bl = base.lower()
                        if bl not in mesh_index:
                            mesh_index[bl] = (p, base)
                except Exception:
                    pass
            # Index bodies
            pb = buf.find(b"\x04\x00\x00\x00body")
            if pb >= 0:
                o = pb + 8
                try:
                    cnt = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    for _ in range(cnt):
                        bn, o = brf.read_str(buf, o)
                        tag, o = brf.read_str(buf, o)
                        if tag == "composite":
                            nsub = struct.unpack_from("<I", buf, o)[0]
                            o += 4
                        else:
                            nsub = 1
                            o -= 4 + len(tag)
                        for _s in range(nsub):
                            st, o = brf.read_str(buf, o)
                            if st == "manifold":
                                np_ = struct.unpack_from("<I", buf, o)[0]
                                o += 4 + 12 * np_
                                nf = struct.unpack_from("<I", buf, o)[0]
                                o += 4
                                for _f in range(nf):
                                    o += 8
                                    nv = struct.unpack_from("<I", buf, o)[0]
                                    o += 4 + 4 * nv
                            elif st == "face":
                                nv = struct.unpack_from("<I", buf, o)[0]
                                o += 4 + 12 * nv + 4
                            elif st == "capsule":
                                o += 32
                            elif st == "sphere":
                                o += 20
                            else:
                                raise ValueError(st)
                        bl = bn.lower()
                        if bl not in body_index:
                            body_index[bl] = (p, bn)
                except Exception:
                    pass
    return mesh_index, body_index


def extract_single_mesh_group(brf_path: pathlib.Path, exact_base_lower: str):
    """Extract all non-LOD submeshes of exact_base_lower from brf_path."""
    buf = brf_path.read_bytes()
    pm = buf.find(b"\x04\x00\x00\x00mesh")
    if pm < 0:
        return []
    o = pm + 8
    cnt = struct.unpack_from("<I", buf, o)[0]
    o += 4
    subs = []
    for _ in range(cnt):
        nm, o = brf.read_str(buf, o)
        flags_off = o
        mf = struct.unpack_from("<I", buf, o)[0]
        o += 4
        mat, o = brf.read_str(buf, o)
        after_mat = o
        pc = struct.unpack_from("<I", buf, o)[0]
        o += 4 + 12 * pc
        bc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        for _b in range(bc):
            ec = struct.unpack_from("<I", buf, o + 4)[0]
            o += 8 + 8 * ec
        ef = struct.unpack_from("<I", buf, o)[0]
        o += 4
        for _e in range(ef):
            o += 4
            epc = struct.unpack_from("<I", buf, o)[0]
            o += 4 + 12 * epc
            enc = struct.unpack_from("<I", buf, o)[0]
            o += 4 + 12 * enc
        vc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        wb = bool(mf & 0x20000)
        tan = bool(mf & 0x10000)
        o += ((28 + (13 if tan else 0)) if wb else 36) * vc
        tc = struct.unpack_from("<I", buf, o)[0]
        o += 4 + 12 * tc
        end = o
        if ".lod" in nm.lower():
            continue
        if nm.split(".")[0].lower() == exact_base_lower:
            subs.append((nm, mat, buf[flags_off : flags_off + 4], buf[after_mat:end]))
    return subs


def extract_single_body(brf_path: pathlib.Path, exact_body_lower: str):
    buf = brf_path.read_bytes()
    pb = buf.find(b"\x04\x00\x00\x00body")
    if pb < 0:
        return None
    o = pb + 8
    cnt = struct.unpack_from("<I", buf, o)[0]
    o += 4
    for _ in range(cnt):
        bn, o = brf.read_str(buf, o)
        p_start = o
        tag, o = brf.read_str(buf, o)
        if tag == "composite":
            nsub = struct.unpack_from("<I", buf, o)[0]
            o += 4
        else:
            nsub = 1
            o -= 4 + len(tag)
        for _s in range(nsub):
            st, o = brf.read_str(buf, o)
            if st == "manifold":
                np_ = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * np_
                nf = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _f in range(nf):
                    o += 8
                    nv = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 4 * nv
            elif st == "face":
                nv = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * nv + 4
            elif st == "capsule":
                o += 32
            elif st == "sphere":
                o += 20
            else:
                raise ValueError(st)
        p_end = o
        if bn.lower() == exact_body_lower:
            return buf[p_start:p_end]
    return None


# Props already imported cleanly into SnS_remake via tihr_naval_geo.brf -> reuse directly!
REUSE_EXISTING_MAP = {
    # BGC
    "spr_shipoftheline_assault_a": "spr_tihr_nav_sotl",
    "spr_frigate_assault_model_a": "spr_tihr_nav_frigate",
    "spr_caribbean_interior_cabin": "spr_tihr_nav_cabin",
    "spr_caribbean_interior_cabin_obj_armchair": "spr_tihr_nav_cab_armchair",
    "spr_caribbean_interior_cabin_obj_candelabrum": "spr_tihr_nav_cab_candelabrum",
    "spr_caribbean_interior_cabin_obj_hourglass": "spr_tihr_nav_cab_hourglass",
    "spr_caribbean_interior_cabin_obj_inkwell": "spr_tihr_nav_cab_inkwell",
    "spr_caribbean_interior_cabin_obj_lantern": "spr_tihr_nav_cab_lantern",
    "spr_caribbean_interior_cabin_obj_map_01": "spr_tihr_nav_cab_map_01",
    "spr_caribbean_interior_cabin_obj_map_02": "spr_tihr_nav_cab_map_02",
    "spr_caribbean_interior_cabin_obj_map_03": "spr_tihr_nav_cab_map_03",
    "spr_caribbean_interior_cabin_obj_scroll": "spr_tihr_nav_cab_scroll",
    "spr_caribbean_interior_cabin_obj_skull": "spr_tihr_nav_cab_skull",
    "spr_caribbean_interior_room_obj_bed": "spr_tihr_nav_room_bed",
    "spr_caribbean_interior_room_obj_bed_to_sleep": "spr_tihr_nav_room_bed",
    "spr_caribbean_interior_room_obj_carpet": "spr_tihr_nav_room_carpet",
    "spr_caribbean_interior_room_obj_chest": "spr_tihr_nav_room_chest",
    "spr_caribbean_interior_room_obj_chest_openable": "spr_tihr_nav_room_chest",
    "spr_caribbean_interior_room_obj_nightstand": "spr_tihr_nav_room_nightstand",
    "spr_caribbean_tavern_table_general": "spr_tihr_nav_tav_table_general",
    "spr_caribbean_tavern_table_l": "spr_tihr_nav_tav_table_l",
    "spr_caribbean_tavern_table_l_a": "spr_tihr_nav_tav_table_la",
    "spr_caribbean_tavern_table_s": "spr_tihr_nav_tav_table_s",
    "spr_caribbean_tavern_table_round": "spr_tihr_nav_tav_table_round",
    "spr_caribbean_tavern_bank": "spr_tihr_nav_tav_bank",
    "spr_caribbean_tavern_bank_a": "spr_tihr_nav_tav_bank_a",
    "spr_caribbean_tavern_dresser": "spr_tihr_nav_tav_dresser",
    "spr_caribbean_tavern_chandelier": "spr_tihr_nav_tav_chandelier",
    "spr_caribbean_lantern_wall": "spr_tihr_nav_lantern_wall",
    "spr_caribbean_tavern_stool": "spr_tihr_nav_tav_stool",
    "spr_caribbean_tavern_stool_round": "spr_tihr_nav_tav_stool_round",
    "spr_caribbean_tavern_bottle": "spr_tihr_nav_tav_bottle",
    "spr_caribbean_tavern_candle": "spr_tihr_nav_tav_candle",
    "spr_caribbean_tavern_mug": "spr_tihr_nav_tav_mug",
    "spr_caribbean_tavern_jug": "spr_tihr_nav_tav_jug",
    # Deluge
    "spr_ship~~~galeon": "spr_tihr_nav_galeon",
    "spr_ship~~~pinasa": "spr_tihr_nav_pinasa",
    # NW
    "spr_mm_frigate": "spr_tihr_nav_nw_frigate",
    "spr_mm_crate2": "spr_tihr_nav_nw_crate2",
    "spr_mm_tablebig1": "spr_tihr_nav_nw_tablebig1",
    "spr_mm_cupboard1": "spr_tihr_nav_nw_cupboard1",
    "spr_mm_cupboard3": "spr_tihr_nav_nw_cupboard3",
}

# Pure script/helper/invisible trigger props that should be stripped cleanly
STRIP_PATTERNS = (
    "spr_mm_weather_",
    "spr_effects~~~",
    "spr_cannon~~~positioner",
    "spr_assault_control_",
    "spr_caribbean_barrier",
    "spr_caribbean_lift",
    "spr_caribbean_tavern_shadow",
    "spr_ship_barrier",
    "spr_bg_dummy_",
    "spr_particle",
)

# All 24 Showcase Scenes for Category 7!
SHOWCASE_SPECS = [
    # --- Blood & Gold: Caribbean! (11 scenes) ---
    ("lab_nav_bgc_cabin",            "bgc", BGC_MOD / "SceneObj/scn_caribbean_cabin.sco",                  "scn_caribbean_cabin",                "[BGC] 17th-c. Oak Captain's Cabin (Curved Hull & Maps)"),
    ("lab_nav_bgc_sotl",             "bgc", BGC_MOD / "SceneObj/scn_oim_p_shipoftheline_assault.sco",      "scn_oim_p_shipoftheline_assault",    "[BGC] Twin 1st-Rate Ships of the Line (54m Gun Decks)"),
    ("lab_nav_bgc_frigate",          "bgc", BGC_MOD / "SceneObj/scn_oim_p_frigate_assault.sco",            "scn_oim_p_frigate_assault",          "[BGC] Twin Warship Frigates Boarding (40m Gun Decks)"),
    ("lab_nav_bgc_lgalleon",         "bgc", BGC_MOD / "SceneObj/scn_oim_p_large_galleon_assault.sco",      "scn_oim_p_large_galleon_assault",    "[BGC] Twin Large Spanish Galleons (134k-Tri Decks)"),
    ("lab_nav_bgc_sgalleon",         "bgc", BGC_MOD / "SceneObj/scn_oim_p_small_galleon_assault.sco",      "scn_oim_p_small_galleon_assault",    "[BGC] Twin Small Galleons Boarding Action"),
    ("lab_nav_bgc_schooner",         "bgc", BGC_MOD / "SceneObj/scn_oim_p_schooner_frigate_assault.sco",   "scn_oim_p_schooner_frigate_assault", "[BGC] Schooner vs Frigate Sea Boarding"),
    ("lab_nav_bgc_shipyard",         "bgc", BGC_MOD / "SceneObj/scn__city__shipyard.sco",                  "scn__city__shipyard",                "[BGC] Grand Naval Shipyard (All 5 Warships Docked)"),
    ("lab_nav_bgc_tavern_1",         "bgc", BGC_MOD / "SceneObj/scn_caribbean_tavern_01.sco",              "scn_caribbean_tavern_01",            "[BGC] Caribbean Port Tavern I (Wooden Hall)"),
    ("lab_nav_bgc_tavern_2",         "bgc", BGC_MOD / "SceneObj/scn_caribbean_tavern_02.sco",              "scn_caribbean_tavern_02",            "[BGC] Caribbean Port Tavern II (Multi-Story)"),
    ("lab_nav_bgc_tavern_3",         "bgc", BGC_MOD / "SceneObj/scn_caribbean_tavern_03.sco",              "scn_caribbean_tavern_03",            "[BGC] Caribbean Port Tavern III (Full Dressed)"),
    ("lab_nav_bgc_ship_window",      "bgc", BGC_MOD / "SceneObj/scn_ship_window_scene.sco",                "scn_ship_window_scene",              "[BGC] Ship Cabin Window Tropical Cove View"),
    # --- The Deluge (7 scenes) ---
    ("lab_nav_td_galeon",            "td",  TD_MOD / "SceneObj/scn_sea_battle_galeon.sco",                 "scn_sea_battle_galeon",              "[Deluge] 4-Deck 17th-c. Galleon (Gun Deck & Cabins)"),
    ("lab_nav_td_pinasa",            "td",  TD_MOD / "SceneObj/scn_sea_battle_big_pinnace.sco",            "scn_sea_battle_big_pinnace",         "[Deluge] 3-Deck Big Pinnace (Furnished Stern Cabin)"),
    ("lab_nav_td_lion_pinnace",      "td",  TD_MOD / "SceneObj/scn_sea_battle_lion_pinnace_1v1.sco",       "scn_sea_battle_lion_pinnace_1v1",    "[Deluge] Lion Pinnace 1v1 (Furnished Cabins)"),
    ("lab_nav_td_pinnace",           "td",  TD_MOD / "SceneObj/scn_sea_battle_pinnace_1v1.sco",            "scn_sea_battle_pinnace_1v1",         "[Deluge] Dutch Pinnace 1v1 Sea Duel"),
    ("lab_nav_td_sloop",             "td",  TD_MOD / "SceneObj/scn_sea_battle_sloop_2v2.sco",              "scn_sea_battle_sloop_2v2",           "[Deluge] Sloop 2v2 Coastal Squadron"),
    ("lab_nav_td_fleet_all",         "td",  TD_MOD / "SceneObj/scn_sea_battle_galeon_vs_4_small.sco",      "scn_sea_battle_galeon_vs_4_small",   "[Deluge] Full Armada (Galleon + Pinka + Lion + Sloop)"),
    ("lab_nav_td_fort_galeon",       "td",  TD_MOD / "SceneObj/scn_sea_battle_fort_vs_galeon_v2.sco",      "scn_sea_battle_fort_vs_galeon_v2",   "[Deluge] Coastal Sea Fortress vs Galleon Fleet"),
    # --- Napoleonic Wars (2 scenes) ---
    ("lab_nav_nw_naval",             "nw",  NW_MOD / "SceneObj/scn_mp_naval.sco",                          "scn_mp_naval",                       "[NW] Naval Harbor (Twin 59k Schooners & Longboats)"),
    ("lab_nav_nw_fleet",             "nw_custom", None,                                                     None,                                 "[NW] Complete Warship Fleet Showcase (Frigate + Ships A-D)"),
    # --- Krag Galleon Archive (2 scenes) ---
    ("lab_nav_krag_sea_4",           "krag", SCRATCH_ARCH / "krag/scn_sea_4.sco",                          None,                                 "[Krag] Dual Galleon Boarding Scene A (scn_sea_4)"),
    ("lab_nav_krag_sea_5",           "krag", SCRATCH_ARCH / "krag/scn_sea_5.sco",                          None,                                 "[Krag] Dual Galleon Boarding Scene B (scn_sea_5)"),
    # --- Air Buccaneers + NW Naval Furniture/Ordnance + SRML Boiler/Waterwheel Engine Room (1 scene) ---
    ("lab_nav_air_buccaneers",       "air",  SCRATCH_ARCH / "airbuc/scn_mp_air_buccaneers.sco",            "scn_mp_air_buccaneers",              "[AirBuccaneers] Sky-Fortress + NW Naval Props + SRML Boiler"),
]

# Extra NW 18th-c. naval furniture, ordnance & fleet ship meshes to ALWAYS import for AirBuccaneers & NW Fleet!
EXTRA_NW_PROPS = [
    # (target_spr_no_prefix, source_mesh, source_body)
    ("nsc_nw_ship_a",          "ship",          "bo_ship"),
    ("nsc_nw_ship_b",          "ship_b",        "bo_ship_b"),
    ("nsc_nw_ship_c",          "ship_c",        "bo_ship_c"),
    ("nsc_nw_ship_d",          "ship_d",        "bo_ship_d"),
    ("nsc_nw_gunboat",         "gunboat",       "bo_longboat"),
    ("nsc_nw_rocket_boat",     "rocket_boat",   "bo_longboat"),
    ("nsc_nw_mm_sofa2",        "mm_sofa2",      "bo_mm_sofa2"),
    ("nsc_nw_mm_tablebig3",    "mm_tablebig3",  "bo_mm_tablebig3"),
    ("nsc_nw_mm_tablebig4",    "mm_tablebig4",  "bo_mm_tablebig4"),
    ("nsc_nw_mm_cupboard2",    "mm_cupboard2",  "bo_mm_cupboard2"),
    ("nsc_nw_mm_cupboard4",    "mm_cupboard4",  "bo_mm_cupboard4"),
    ("nsc_nw_mm_cupboard5",    "mm_cupboard5",  "bo_mm_cupboard5"),
    ("nsc_nw_mm_bedside_tbl",  "mm_bedside_table", "bo_mm_bedside_table"),
    ("nsc_nw_bookcase",        "bookcase",      "bo_bookcase"),
    ("nsc_nw_ammo_depot",      "ammunition_depot", "bo_ammunition_depot"),
    ("nsc_nw_mmboat1",         "mmboat1",       "bo_mmboat1"),
]


def main():
    _, sns_props_lower = load_id_map(str(MS_DIR / "ID_scene_props.py"))

    # Parse source catalogs
    print("[1/5] Indexing source BRFs & scene_props across BGC, The Deluge, and Napoleonic Wars...")
    sp_dbs = {
        "bgc": parse_scene_props_txt(BGC_MOD / "scene_props.txt"),
        "td":  parse_scene_props_txt(TD_MOD / "scene_props.txt"),
        "nw":  parse_scene_props_txt(NW_MOD / "scene_props.txt"),
    }
    sc_dbs = {
        "bgc": parse_scenes_txt(BGC_MOD / "scenes.txt"),
        "td":  parse_scenes_txt(TD_MOD / "scenes.txt"),
        "nw":  parse_scenes_txt(NW_MOD / "scenes.txt"),
        "air": parse_scenes_txt(SCRATCH_ARCH / "airbuc/scenes.txt"),
    }
    mat_dbs = {
        "bgc": parse_all_materials([BGC_RES, BGC_COM]),
        "td":  parse_all_materials([TD_RES, WB_RES]),
        "nw":  parse_all_materials([NW_RES, WB_RES]),
    }
    tex_dirs_map = {
        "bgc": [BGC_TEX, WB_TEX, TEX_DIR],
        "td":  [TD_TEX, WB_TEX, TEX_DIR],
        "nw":  [NW_TEX, WB_TEX, TEX_DIR],
    }
    mesh_idx = {}
    body_idx = {}
    for tag, dirs in [
        ("bgc", [BGC_RES, BGC_COM, WB_RES]),
        ("td",  [TD_RES, WB_RES]),
        ("nw",  [NW_RES, WB_RES]),
    ]:
        mesh_idx[tag], body_idx[tag] = index_source_brfs(dirs)
        print(f"  [{tag}] indexed {len(mesh_idx[tag])} meshes, {len(body_idx[tag])} bodies, {len(mat_dbs[tag])} materials")

    # Scan all showcase SCO files to discover missing props per source
    print("[2/5] Scanning all 23 showcase scenes for missing props...")
    # remap_tables[src_tag][old_spr_lower] -> new_spr_name (or None to strip)
    remap_tables = {"bgc": {}, "td": {}, "nw": {}, "krag": {}}
    # new_props_list: list of (prop_name_no_spr, mesh_name, body_name, flags)
    new_props_map = {}  # prop_name_no_spr -> (src_tag, src_mesh_lower, src_body_lower)

    for scn_id, src, sco_path, orig_scn, title in SHOWCASE_SPECS:
        if sco_path is None:
            continue
        asset_src = "nw" if src == "air" else src
        _, _, _, objs, _ = parse_sco(str(sco_path))
        for o in objs:
            if o[0] != 0:
                continue
            sp = o[3]
            spl = sp.lower()
            if spl in sns_props_lower:
                continue
            if spl in REUSE_EXISTING_MAP:
                remap_tables[asset_src][spl] = REUSE_EXISTING_MAP[spl]
                continue
            if any(spl.startswith(pat) for pat in STRIP_PATTERNS):
                remap_tables[asset_src][spl] = None
                continue
            if spl in remap_tables[asset_src]:
                continue
            # Look up in source scene_props.txt
            info = sp_dbs.get(asset_src, {}).get(sp)
            if info is None:
                # Case-insensitive fallback
                for k, v in sp_dbs.get(asset_src, {}).items():
                    if k.lower() == spl:
                        info = v
                        break
            if info is None:
                remap_tables[asset_src][spl] = None
                continue
            _, mname, bname = info
            if mname == "0" or not mname:
                remap_tables[asset_src][spl] = None
                continue
            if mname.lower() not in mesh_idx[asset_src]:
                print(f"  [SKIP] {asset_src} {sp} -> mesh {mname!r} not found in BRFs")
                remap_tables[asset_src][spl] = None
                continue
            cid = f"nsc_{asset_src}_{clean_id(sp[4:] if spl.startswith('spr_') else sp)}"
            # Avoid overly long identifier names (>56 chars)
            if len(cid) > 54:
                cid = cid[:48] + f"_{abs(hash(sp)) % 9999:04d}"
            remap_tables[asset_src][spl] = f"spr_{cid}"
            new_props_map[cid] = (asset_src, mname.lower(), bname.lower() if bname and bname != "0" else "")

    # Also add EXTRA_NW_PROPS for AirBuccaneers showroom & NW Fleet Showcase
    for cid, mname, bname in EXTRA_NW_PROPS:
        if mname.lower() in mesh_idx["nw"]:
            new_props_map[cid] = ("nw", mname.lower(), bname.lower())
        else:
            print(f"  [WARN] Extra NW mesh {mname!r} not found")

    print(f"[3/5] Extracting {len(new_props_map)} unique visual meshes + collision bodies + sanitized DDS/materials...")
    tex_recs = {}
    mat_recs = {}
    mesh_recs = []
    body_recs = {}
    exported_props = []  # (cid, mesh_name, body_name)

    def ensure_tex(src_tag: str, orig_stem: str) -> str:
        clean = orig_stem.strip()
        if clean.lower().endswith(".dds"):
            clean = clean[:-4]
        if not clean or clean.lower() == "none":
            return "none"
        src_path = find_dds_file(clean, tex_dirs_map[src_tag])
        if src_path is None:
            return "none"
        new_stem = f"nsc_{src_tag}_{clean_id(clean)}"
        dst_path = TEX_DIR / f"{new_stem}.dds"
        if not dst_path.is_file():
            shutil.copy2(src_path, dst_path)
        if new_stem not in tex_recs:
            tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
        return new_stem

    def ensure_mat(src_tag: str, orig_mat: str) -> str:
        new_mname = f"nsc_m_{src_tag}_{clean_id(orig_mat)}"
        if new_mname in mat_recs:
            return new_mname
        info = mat_dbs[src_tag].get(orig_mat)
        if info is None:
            for k, v in mat_dbs[src_tag].items():
                if k.lower() == orig_mat.lower():
                    info = v
                    break
        if info is None:
            da = ensure_tex(src_tag, "planks")
            if da == "none":
                da = ensure_tex("td", "planks")
            mat_recs[new_mname] = (
                pack_tag(new_mname)
                + struct.pack("<I", 0)
                + pack_tag("standart_shader_nobump_nospec")
                + pack_tag(da) + pack_tag("none") + pack_tag("none") + pack_tag("none") + pack_tag("none")
                + struct.pack("<4f", 16.0, 0.3, 0.3, 0.3)
            )
            return new_mname

        da = ensure_tex(src_tag, info["d1"])
        db = "none"
        bp = ensure_tex(src_tag, info["bp"])
        ev = "none"
        sp = ensure_tex(src_tag, info["sp"])
        sh = sanitize_shader(info["shader"], has_bump=(bp != "none"), has_spec=(sp != "none"))
        if da == "none":
            da = ensure_tex("td", "planks")
            sh = "simple_shader"
        if "nobump" in sh:
            bp = "none"
        if "nospec" in sh or sh in ("simple_shader", "bump_static"):
            sp = "none"
        mat_recs[new_mname] = (
            pack_tag(new_mname)
            + struct.pack("<I", info["flags"])
            + pack_tag(sh)
            + pack_tag(da) + pack_tag(db) + pack_tag(bp) + pack_tag(ev) + pack_tag(sp)
            + info["tail16"]
        )
        return new_mname

    # Deduplicate geometry if two props reference the exact same (src_tag, mesh_lower)
    mesh_exported_name = {}
    body_exported_name = {}

    for cid, (src_tag, mlow, blow) in sorted(new_props_map.items()):
        mkey = (src_tag, mlow)
        if mkey not in mesh_exported_name:
            brf_p, exact_b = mesh_idx[src_tag][mlow]
            subs = extract_single_mesh_group(brf_p, mlow)
            if not subs:
                print(f"  [WARN] Empty mesh extract for {cid} ({mlow} in {brf_p.name})")
                continue
            for idx, (old_sub, old_mat, flags4, rest) in enumerate(subs):
                sub_nm = cid if idx == 0 else f"{cid}.{idx}"
                new_mat = ensure_mat(src_tag, old_mat)
                mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(new_mat) + rest)
            mesh_exported_name[mkey] = cid
        final_mesh = mesh_exported_name[mkey]

        final_body = "0"
        if blow and blow in body_idx[src_tag]:
            bkey = (src_tag, blow)
            if bkey not in body_exported_name:
                b_brf_p, _ = body_idx[src_tag][blow]
                raw_b = extract_single_body(b_brf_p, blow)
                if raw_b is not None:
                    bname_out = f"bo_{cid}"
                    body_recs[bname_out] = pack_tag(bname_out) + raw_b
                    body_exported_name[bkey] = bname_out
            if bkey in body_exported_name:
                final_body = body_exported_name[bkey]

        exported_props.append((cid, final_mesh, final_body))

    mat_brf = RES_DIR / "naval_showcase_mat.brf"
    geo_brf = RES_DIR / "naval_showcase_geo.brf"
    write_full_brf(mat_brf, [("texture", list(tex_recs.values())), ("material", list(mat_recs.values()))])
    write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", list(body_recs.values()))])
    print(
        f"  [OK] Wrote {mat_brf.name} ({len(tex_recs)} tex, {len(mat_recs)} mat) & "
        f"{geo_brf.name} ({len(mesh_recs)} submeshes, {len(body_recs)} bodies, {len(exported_props)} props)"
    )

    # [4/5] Generate module_system/naval_showcase_scenes.py (PROPS + SCENES + MENUS)
    print("[4/5] Writing module_system/naval_showcase_scenes.py...")
    scene_defs = []
    manifest_scenes = []
    for scn_id, src, sco_path, orig_scn, title in SHOWCASE_SPECS:
        if src == "nw_custom":
            sinfo = {
                "flags": 0x100, "mesh": "none", "body": "none",
                "min_pos": (-200.0, -200.0), "max_pos": (200.0, 200.0),
                "water_level": -100.0,
                "terrain_code": "0xb00005000000c83200001c0d0000401000003455",
            }
        elif src == "krag":
            # Flat sea terrain matching Krag sea_4 / sea_5 (ships at X~375, Y~245, Z~0..12)
            sinfo = {
                "flags": 0x100, "mesh": "none", "body": "none",
                "min_pos": (-100.0, -100.0), "max_pos": (500.0, 500.0),
                "water_level": 0.0,
                "terrain_code": "0x0000000300000500000f4240000000000000000000000000",
            }
        else:
            sinfo = sc_dbs[src].get(orig_scn)
            if sinfo is None:
                sinfo = {
                    "flags": 0x100, "mesh": "none", "body": "none",
                    "min_pos": (-100.0, -100.0), "max_pos": (100.0, 100.0),
                    "water_level": -100.0,
                    "terrain_code": "0x0000000300000500000f4240000000000000000000000000",
                }
        # Always use standard safe flags (sf_generate = 0x100) and none/none terrain mesh
        fl = 0x100
        scene_defs.append((
            scn_id, fl, "none", "none",
            sinfo["min_pos"], sinfo["max_pos"], sinfo["water_level"], sinfo["terrain_code"]
        ))
        manifest_scenes.append({
            "scn_id": scn_id,
            "src": src,
            "sco_path": str(sco_path) if sco_path else None,
            "title": title,
        })

    # Paginate Category 7 menus (8 scenes per page -> 3 pages for 23 scenes!)
    per_page = 8
    pages = [SHOWCASE_SPECS[i : i + per_page] for i in range(0, len(SHOWCASE_SPECS), per_page)]
    num_pages = len(pages)

    py_lines = [
        "# Auto-generated by tools/build_naval_showcase_pack.py",
        "from header_scenes import *",
        "from header_operations import *",
        "from header_game_menus import *",
        "",
        "NAVAL_SHOWCASE_PROPS = [",
    ]
    for cid, mnm, bnm in exported_props:
        py_lines.append(f"  ({cid!r}, 0, {mnm!r}, {bnm!r}, []),")
    py_lines.append("]")
    py_lines.append("")
    py_lines.append("NAVAL_SHOWCASE_SCENES = [")
    for scn_id, fl, mn, bn, pmin, pmax, wl, tc in scene_defs:
        py_lines.append(
            f"  ({scn_id!r}, {hex(fl)}, {mn!r}, {bn!r}, {pmin!r}, {pmax!r}, {wl!r}, {tc!r}, [], []),"
        )
    py_lines.append("]")
    py_lines.append("")
    py_lines.append("NAVAL_SHOWCASE_MENUS = [")
    for pi, chunk in enumerate(pages):
        mname = f"lab_scn_cat7_{pi}"
        py_lines.append(f"  ({mname!r}, 0,")
        py_lines.append(
            f'   "Ship Cabins, Warships, Krag Galleon & Air Buccaneers  (Page {pi + 1}/{num_pages})^Click any scene to enter:",'
        )
        py_lines.append('   "none", [],')
        py_lines.append("   [")
        for idx_in_page, (scn_id, src, sco_path, orig_scn, title) in enumerate(chunk, start=1):
            opt_id = f"lab_go_{scn_id}"
            py_lines.append(f"     ({opt_id!r}, [], {f'{idx_in_page}. {title}'!r}, [")
            py_lines.append('       (set_jump_mission, "mt_lab_explore"),')
            py_lines.append(f"       (jump_to_scene, {'scn_' + scn_id!r}),")
            py_lines.append("       (change_screen_mission),")
            py_lines.append("     ]),")
        if pi > 0:
            py_lines.append(
                f'     ("lab_prev_cat7_{pi}", [], "<< Previous Page ({pi}/{num_pages})", [(jump_to_menu, "mnu_lab_scn_cat7_{pi - 1}")]),'
            )
        if pi < num_pages - 1:
            py_lines.append(
                f'     ("lab_next_cat7_{pi}", [], ">> Next Page ({pi + 2}/{num_pages})", [(jump_to_menu, "mnu_lab_scn_cat7_{pi + 1}")]),'
            )
        py_lines.append(
            f'     ("lab_back_cat7_{pi}", [], "Return to Scene Categories", [(jump_to_menu, "mnu_lab_scene_viewer")]),'
        )
        py_lines.append("   ]")
        py_lines.append("  ),")
    py_lines.append("]")
    py_lines.append("")

    (MS_DIR / "naval_showcase_scenes.py").write_text("\n".join(py_lines), encoding="utf-8")

    # [5/5] Write deterministic manifest for tools/inject_naval_showcase_scenes.py
    manifest = {
        "scenes": manifest_scenes,
        "remap_tables": remap_tables,
    }
    (TOOLS_DIR / "naval_showcase_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"[5/5] Done! Exported {len(SHOWCASE_SPECS)} scenes across {num_pages} menu pages & manifest JSON.")


if __name__ == "__main__":
    main()
