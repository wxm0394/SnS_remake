from pathlib import Path
#!/usr/bin/env python3
"""
Full SRML 0.76 RTS NC1.7 22-Town Lossless Migrator (Assets, Props, Items & Manifest).

Extracts every scene prop, scene shell, outer terrain, and ot==2 scene item used across
all 22 towns (156 town scenes in scenes.txt, 138 valid .sco files in SceneObj/) from
SRML 0.76 RTS NC1.7 into SnS_remake:
  - Resource/srml_strongholds_mat.brf  (Linux-safe OpenGL shaders, deduped vs Lab/CommonRes)
  - Resource/srml_strongholds_geo.brf  (all needed SRML meshes/LODs/collision bodies)
  - Textures/<name>.dds                (needed SRML textures without clobbering Root/other packs)
  - module_system/srml_town_props.py   (SRML_TOWN_PROPS spliced into module_scene_props.py)
  - module_system/srml_town_items.py   (SRML_TOWN_ITEMS spliced after ccoop_new_items_end)
  - tools/srml_strongholds_manifest.json (complete sco prop_map + item_map + audit stats)
"""

import glob
import json
import os
import pprint
import re
import shutil
import struct
import sys
import types

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
SRML_DIR = os.path.join(GAME_DIR, "Modules", "SRML 0.76 RTS NC1.7")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, TOOLS_DIR)
import blender_warband_sco as bws
import pack_acw_ports as pap
import pack_innsmouth_gear as pig

TOWN_SUFFIXES = ("center", "castle", "tavern", "arena", "walls", "alley", "room", "prison")

# Curated 77 non-town SRML Steampunk / Chimneys / Airships / Mines / Resources / Ports / Story scenes
# Tuple format: (cat, sid, label, highlight, add_scene_entry)
#   cat: 1=Steam & Airships, 2=Mines & Resources, 3=Ports & Docks, 4=Story & Exploration
#   add_scene_entry=False means scene already exists in base Lab module_scenes.py (sync .sco only)
SHOWCASE_SCENES = [
    # ---- Cat 1: Steam, Chimneys, Airships & Rail (13) ----
    (1, "wai_zhi_di_tu_1", "Sky-Invasion Chimneys & Cable Car", "5x Cloud Chimneys + Cable Car", True),
    (1, "jing_kong_xuan_chuan", "Sky Armada Hot Air Balloons", "14x Hot Air Balloons + 61 Airships", True),
    (1, "kai_ju_guo_chang", "Opening Balloon Squadron", "5x Hot Air Balloons Formation", True),
    (1, "ge_cao_wu_shuang7", "Steampunk Balloon Overlook", "5x Hot Air Balloons + Beacon", True),
    (1, "ge_cao_wu_shuang8", "Steam Rail Tunnel & Train Car", "Train Carriage + Spinning Wheel", True),
    (1, "ju_qing_2", "Clocktower & 14-Workshop Quarter", "Giant Chimney + 14 Workshops", True),
    (1, "ge_cao_wu_shuang1", "Swadian Garage & Twin Clocktowers", "Train Shed + 6 Workshops + 37 Fires", True),
    (1, "ge_cao_wu_shuang2", "Dockside Clocktower Workshops", "7 Workshops + Cathedral + Clocktower", True),
    (1, "ge_cao_wu_shuang6", "Riverside Foundry Workshops", "2 Workshops + Smoke Plumes", True),
    (1, "enterprise_tannery", "Smoking Tannery Factory", "16x Flue Smoke Vents", False),
    (1, "cufangdagong", "Ironworks Foundry Interior", "Industrial Hall Interior", True),
    (1, "famuchang", "Steam-Plume Timber Mill", "Logging Mill + Tall Flue Smoke", True),
    (1, "ge_cao_wu_shuang", "Boundary Wall Test Arena", "Steampunk Barrier Wall", True),

    # ---- Cat 2: Mines, Quarries & Resource Points (31) ----
    (2, "zi_yuan_dian_9", "Crown Ore Pit Mine", "2x Twin Chimneys + 3x Kova Factory", True),
    (2, "zi_yuan_dian_3", "Ebrad Heavy Foundry Pit", "6x Kova Factory + 6x Smoke Plumes", True),
    (2, "dxkd_kd", "Underground Cavern Deep Mine", "Cavern Shell + 4x Kova Factory", True),
    (2, "dxkd_wj", "Frozen Northern Extraction Mine", "2x Kova Factory in Snow", True),
    (2, "ks", "Alpine Deep Extraction Mine", "3x Kova Factory Quarry", True),
    (2, "ks1", "Highland Ore Extraction Pit", "3x Kova Factory Pit", True),
    (2, "zi_yuan_dian_22", "Xidao Mechanized Mill", "2x Kova Factory (1268 objs)", True),
    (2, "zi_yuan_dian_10", "Antibes Extraction Quarry", "Kova Factory + Crane Camp", True),
    (2, "zi_yuan_dian_16", "Sandwind Desert Quarry", "Desert Kova Factory", True),
    (2, "zi_yuan_dian_17", "Dromech Canyon Mine", "Canyon Kova Factory", True),
    (2, "zi_yuan_dian_21", "Xishui Steam Granary", "2x Tall Flue Smoke (1081 objs)", True),
    (2, "zi_yuan_dian_24", "Hawkskin Furnace Outpost", "Steppe Pasture + Flue Smoke", True),
    (2, "ju_dian_14", "Split-Pass Refinery Camp", "Kova Factory + Fortified Pass", True),
    (2, "fu_ke_si_qun_dao", "Fox Archipelago Mine Island", "Kova Factory + 6 Warships", True),
    (2, "xiang_dun_zhan_you_tuan", "Island Foundry Naval Base", "Kova Factory + 5 Ships (818 objs)", True),
    (2, "zi_yuan_dian_1", "Northwatch Timber Resource Node", "Forestry Outpost (1180 objs)", True),
    (2, "zi_yuan_dian_2", "Bluewater Fishery Resource Node", "Coastal Fishery Dock", True),
    (2, "zi_yuan_dian_4", "Silverbay Small Quarry Node", "Coastal Quarry Outpost", True),
    (2, "zi_yuan_dian_5", "Dafuen Grand Fishery Node", "Whaling/Fishing Cove", True),
    (2, "zi_yuan_dian_6", "Little Fuen Coastal Camp", "Shipwreck & Coastal Resource", True),
    (2, "zi_yuan_dian_7", "Mozambis Ore Ridge Node", "Highland Ore Outpost", True),
    (2, "zi_yuan_dian_8", "Gemstone Quarry & Woodland", "Deep Wood Quarry (1022 objs)", True),
    (2, "zi_yuan_dian_11", "Miugubo Frozen Timber Node", "Snowy Timber Port + Ship", True),
    (2, "zi_yuan_dian_12", "Sharparrow Mine Woodland", "Rocky Forest Resource", True),
    (2, "zi_yuan_dian_13", "Quimilos Breeding Ranch", "Pastoral Ranch Outpost", True),
    (2, "zi_yuan_dian_14", "Greenisle Lumber Camp", "Island Logging Camp (1392 objs)", True),
    (2, "zi_yuan_dian_15", "Dozo Stone & Ore Basin", "Basin Quarry Outpost", True),
    (2, "zi_yuan_dian_18", "Laimlin Desert Oasis Mine", "Arid Mining Camp", True),
    (2, "zi_yuan_dian_19", "Mier Steppe Logging Camp", "Steppe Timber Mill (1037 objs)", True),
    (2, "zi_yuan_dian_20", "Little Roderin Estuary Mill", "River Lumber/Fishery (1479 objs)", True),
    (2, "zi_yuan_dian_23", "Westbeza Nomad Camp", "Mountain Steppe Node (1839 objs)", True),

    # ---- Cat 3: Industrial Ports & Naval Docks (14) ----
    (3, "gang_kou_4", "Port Passel Steam Shipyard", "Garage + 7 Workshops + 22 Ships", True),
    (3, "gang_kou_4_da_ting", "Passel Shipyard Command Hall", "Clocktower + 2 Workshops Interior", True),
    (3, "gang_kou_5", "Saint-Vaz Artillery Harbor", "Self-Propelled Gun + 6 Ships", True),
    (3, "gang_kou_1", "Farranste Grand Naval Port", "Harbor Docks + Ships", True),
    (3, "gang_kou_2", "Gugion Grand Wharf", "7 Warships + Harbor Town", True),
    (3, "gang_kou_3", "Inlanz Fleet Anchorage", "11 Steam Vessels in Bay", True),
    (3, "gang_kou_6", "Muzta Desert Admiralty Port", "12 Warships + Desert Docks", True),
    (3, "xiao_gang_kou_2", "Bluewater Bay Industrial Dock", "Shipyard Harbor (763 objs)", True),
    (3, "xiao_gang_kou_3", "Paradise Bay Dockyard", "Steam Clocktower Harbor", True),
    (3, "xiao_gang_kou_4", "Lionsbeard Clocktower Harbor", "Clocktower Workshop Wharf", True),
    (3, "xiao_gang_kou_11", "Silent Harbor Smog Docks", "Battle Smoke + Port Ruins", True),
    (3, "xiao_gang_kou_1", "Wilg Coastal Harbor", "6 Ships + Pier", True),
    (3, "xiao_gang_kou_6", "Wangsha Sea-Gate Port", "Fortified Sea Harbor", True),
    (3, "hai_dao_yao_sai", "Corsair Cannon Sea Fortress", "Coastal Artillery Bastion", True),

    # ---- Cat 4: Story, Cathedrals & Exploration (19) ----
    (4, "ju_qing_1", "Sky-Naval Academy & Ironclads", "Naval Academy + 12 Ships (1426 objs)", True),
    (4, "ju_qing_3", "Sky-Naval Story Dockyard", "Story Encounter Harbor", True),
    (4, "de_he_ruei_mu_gu_er_yuan", "Dhirim Gothic Cathedral & Orphanage", "Cathedral + Items Exploration", True),
    (4, "wang_ze_zi_jian_shou_hu_ta", "Cathedral Watchtower & Workshops", "Cathedral + 2 Workshops", True),
    (4, "jingkongjudian", "Sky Citadel Outpost", "Aerial Fortress Outpost (328 objs)", True),
    (4, "jing_kong_ru_qing", "Invasion Armada Sea Citadel", "62 Warships + Naval Citadel", True),
    (4, "jing_kong_yao_sai", "Floating Bastion Armada", "Sky Platform + 6 Warships", True),
    (4, "yuan_wang_jiao", "Cape Hope Coastal Battery", "Twin Cannons + Fleet (703 objs)", True),
    (4, "dan_suei_huan_xing_dao", "Freshwater Ring Mega-Atoll", "Massive Island Exploration (2735 objs)", True),
    (4, "long_gu_shan_mai", "Dragonbone Range Expedition", "Massive Mountain Map (3348 objs)", True),
    (4, "hua_yuan", "Imperial Steampunk Gardens", "Grand Citadel & Gardens (2634 objs)", True),
    (4, "cun_zhuang_3", "Six-Cathedral Grand Settlement", "Massive City-Village (3304 objs)", True),
    (4, "zhuangyuan", "Steampunk Manor Estate", "Manor Grounds + Foundry (872 objs)", True),
    (4, "xiudaoyuan", "Whispering Gothic Monastery", "Monastery Ruin Exploration", True),
    (4, "bing_yuan_lei_sou_ju_ji_chu", "Frostbeast Great Cavern Hall", "Giant Ice Hall + Loot (701 objs)", True),
    (4, "shao_ta_12", "Grand Cliffside Watchtower", "Massive Bastion Exploration (1121 objs)", True),
    (4, "shao_ta_19", "Smoldering Frontier Citadel", "Smoke + Ruins Bastion (904 objs)", True),
    (4, "ju_dian_18", "Running Wolf Steppe Stronghold", "Fortified Camp (1069 objs)", True),
    (4, "chao_yuan_ying_di", "Steppe Artillery Outpost", "Heavy Gun Emplacement Camp", True),
]

# Renamed native props in SRML scene_props.txt whose mesh/triggers match built-in Lab Native props
NATIVE_PROP_ALIASES = {
    "spr_light_sun_9": "spr_light_sun",
    "spr_light_10": "spr_light",
    "spr_torch_13": "spr_torch",
    "spr_torch_night_14": "spr_torch_night",
    "spr_city_fire_fly_night_819": "spr_city_fire_fly_night",
    "spr_flue_smoke_tall_821": "spr_flue_smoke_tall",
    "spr_moon_beam_823": "spr_moon_beam",
    "spr_fire_big_825": "spr_fire_big",
    "spr_village_fire_big_827": "spr_Village_fire_big",
    "spr_siege_ladder_move_6m_709": "spr_siege_ladder_move_6m",
    "spr_siege_ladder_move_8m_710": "spr_siege_ladder_move_8m",
    "spr_siege_ladder_move_10m_711": "spr_siege_ladder_move_10m",
    "spr_siege_ladder_move_12m_712": "spr_siege_ladder_move_12m",
    "spr_siege_ladder_move_14m_713": "spr_siege_ladder_move_14m",
    "spr_bed_f_720": "spr_bed_f",
    "spr_tripod_cauldron_b_760": "spr_tripod_cauldron_b",
    "spr_dummy_a_undestructable_z1057": "spr_dummy_a_undestructable",
}

PROP_TRIGGERS_BY_ID = {
    "huo_peng_1": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 85),
      (particle_system_add_new, "psys_brazier_fire_1"),
      (particle_system_add_new, "psys_fire_sparks_1"),
      (set_position_delta, 0, 0, 100),
      (particle_system_add_new, "psys_fire_glow_1"),
      (particle_system_emit, "psys_fire_glow_1", 9000000),
    ]),
  ]""",
    "gong_1230_huo_peng_1": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 85),
      (particle_system_add_new, "psys_brazier_fire_1"),
      (particle_system_add_new, "psys_fire_sparks_1"),
      (set_position_delta, 0, 0, 100),
      (particle_system_add_new, "psys_fire_glow_1"),
      (particle_system_emit, "psys_fire_glow_1", 9000000),
    ]),
  ]""",
    "srml_candle_b": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 25),
      (particle_system_add_new, "psys_candle_light"),
    ]),
  ]""",
    "gong_1239_guang": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":prop_instance_no"),
      (set_fixed_point_multiplier, 100),
      (prop_instance_get_scale, pos5, ":prop_instance_no"),
      (position_get_scale_x, ":scale", pos5),
      (store_mul, ":red", 600, ":scale"),
      (store_mul, ":green", 435, ":scale"),
      (store_mul, ":blue", 135, ":scale"),
      (val_div, ":red", 100),
      (val_div, ":green", 100),
      (val_div, ":blue", 100),
      (set_current_color, ":red", ":green", ":blue"),
      (add_point_light_to_entity, 10, 30),
    ]),
  ]""",
    "gong_1240_hong_guang": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":prop_instance_no"),
      (set_fixed_point_multiplier, 100),
      (prop_instance_get_scale, pos5, ":prop_instance_no"),
      (position_get_scale_x, ":scale", pos5),
      (store_mul, ":red", 340, ":scale"),
      (store_mul, ":green", 200, ":scale"),
      (store_mul, ":blue", 60, ":scale"),
      (val_div, ":red", 100),
      (val_div, ":green", 100),
      (val_div, ":blue", 100),
      (set_current_color, ":red", ":green", ":blue"),
      (add_point_light_to_entity, 20, 30),
    ]),
  ]""",
    "gong_1273_cooking_fire": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 12),
      (particle_system_add_new, "psys_cooking_fire_1"),
      (particle_system_add_new, "psys_huo_xing_1"),
      (particle_system_add_new, "psys_cooking_smoke"),
      (set_position_delta, 0, 0, 50),
      (particle_system_add_new, "psys_fire_glow_1"),
      (particle_system_emit, "psys_fire_glow_1", 9000000),
    ]),
  ]""",
    "jing_kong_re_qi_qiu_1438": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 376),
      (particle_system_add_new, "psys_re_qi_qiu_huo_yan"),
      (particle_system_add_new, "psys_torch_smoke"),
      (particle_system_add_new, "psys_torch_fire_sparks"),
      (set_position_delta, 145, 68, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, -145, 68, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, 145, -68, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, -145, -68, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, -68, -145, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, 68, -145, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, -68, 145, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
      (set_position_delta, 68, 145, 80),
      (particle_system_add_new, "psys_xiao_shuei_zheng_qi"),
    ]),
  ]""",
    "xuan_ran_yan_wu_1562": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_xuan_ran_yan_wu"),
    ]),
  ]""",
    "xuan_ran_yan_wu_1741": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 85),
      (particle_system_add_new, "psys_yan_cong_yan_wu"),
    ]),
  ]""",
    "xuan_ran_yan_wu_1742": """[
    (ti_on_scene_prop_init, [
      (set_position_delta, 0, 0, 85),
      (particle_system_add_new, "psys_yan_cong_yan_wu_1"),
    ]),
  ]""",
    "huo_xing_1743": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_huo_xing_2"),
    ]),
  ]""",
    "pu_bu_1744": """[
    (ti_on_scene_prop_init, [
      (particle_system_add_new, "psys_pu_bu"),
    ]),
  ]""",
    "zhuan_windmill_fan_turning_1730": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 450),
    ]),
    (ti_on_scene_prop_animation_finished, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 450),
    ]),
  ]""",
    "zhuan_wheel_1731": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 450),
    ]),
    (ti_on_scene_prop_animation_finished, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 450),
    ]),
  ]""",
    "zhuan_chain_1732": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 450),
    ]),
    (ti_on_scene_prop_animation_finished, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 450),
    ]),
  ]""",
    "suei_dao_lun_1616": """[
    (ti_on_scene_prop_init, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 45),
    ]),
    (ti_on_scene_prop_animation_finished, [
      (store_trigger_param_1, ":inst"),
      (prop_instance_get_position, pos1, ":inst"),
      (position_rotate_y, pos1, 170),
      (prop_instance_animate_to_position, ":inst", pos1, 45),
    ]),
  ]""",
}


def sanitize_prop_id(name_no_spr: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name_no_spr)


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
            scale = struct.unpack_from("<fff", data, pos)
            pos += 12
        objs.append((ot, sid, extra_and_mat, sname, var1, var2, scale))
    return ver, nobj, objs, data[pos:]


def parse_srml_scene_props(path):
    lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    n = int(lines[1].split()[0])
    props = []
    i = 2
    while len(props) < n and i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        toks = s.split()
        i += 1
        while i < len(lines) and not lines[i].strip().startswith("spr_"):
            i += 1
        props.append(
            {
                "idx": len(props),
                "name": toks[0],
                "flags": int(toks[1]),
                "mesh": toks[3],
                "body": toks[4],
                "ntrig": int(toks[5]),
            }
        )
    assert len(props) == n, f"Expected {n} props, got {len(props)}"
    return props


def parse_srml_town_scenes(path, extra_scn_ids=()):
    lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    extra_set = set(extra_scn_ids)
    out = {}
    i = 2
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("scn_"):
            toks = s.split()
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("scn_"):
                j += 1
            blk = [x.strip() for x in lines[i + 1 : j] if x.strip()]
            scn_id = toks[0]
            if scn_id.startswith("scn_town_") or scn_id in extra_set:
                out[scn_id] = {
                    "flags": int(toks[2]),
                    "mesh": toks[3],
                    "body": toks[4],
                    "min_pos": (int(round(float(toks[5]))), int(round(float(toks[6])))),
                    "max_pos": (int(round(float(toks[7]))), int(round(float(toks[8])))),
                    "water": int(round(float(toks[9]))),
                    "terrain": toks[10],
                    "outer_terrain": blk[-1] if blk else "0",
                }
            i = j
        else:
            i += 1
    return out


def load_base_lab_ms():
    """Import Lab module_scene_props & module_items with SRML stubs empty."""
    orig_sys_path = list(sys.path)
    sys.path.insert(0, MS_DIR)
    # Stub out SRML modules in sys.modules so repeated runs stay pure-base
    stub_props = types.ModuleType("srml_town_props")
    stub_props.SRML_TOWN_PROPS = []
    sys.modules["srml_town_props"] = stub_props
    stub_items = types.ModuleType("srml_town_items")
    stub_items.SRML_TOWN_ITEMS = []
    sys.modules["srml_town_items"] = stub_items
    for modname in ("module_scene_props", "module_items"):
        if modname in sys.modules:
            del sys.modules[modname]
    import module_scene_props
    import module_items

    lab_props = {}
    for idx, rec in enumerate(module_scene_props.scene_props):
        lab_props[("spr_" + rec[0]).lower()] = {
            "idx": idx,
            "name": "spr_" + rec[0],
            "flags": rec[1],
            "mesh": rec[2],
            "body": str(rec[3]),
        }
    lab_item_ids = {("itm_" + rec[0]).lower(): "itm_" + rec[0] for rec in module_items.items}
    sys.path = orig_sys_path
    return lab_props, lab_item_ids


def safe_scene_shader(orig_sh, all_has_tangent, mat_info, core_shaders):
    """Map SRML scene/item shaders onto Linux-OpenGL-safe static shaders."""
    has_bu = bool(mat_info["bu"] and mat_info["bu"].lower() != "none")
    has_sp = bool(mat_info["sp"] and mat_info["sp"].lower() != "none")
    sh = orig_sh
    sh_l = sh.lower()

    # Static scene props and otype==2 dropped scene items never receive agent skinning uniforms.
    if sh_l.startswith("agent_shader") or ("_skin" in sh_l and "noskin" not in sh_l) or sh_l == "skeleton_shader":
        if has_bu and all_has_tangent:
            return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec"
        return "specular_shader" if has_sp else "standart_shader_nobump_nospec"

    if sh not in core_shaders:
        if has_bu and all_has_tangent:
            return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec"
        return "specular_shader" if has_sp else "standart_shader_nobump_nospec"

    if "bump" in sh_l and "nobump" not in sh_l and not all_has_tangent:
        return "specular_shader" if has_sp else "standart_shader_nobump_nospec"

    return sh


def rewrite_material_static(mat_info, new_sh):
    if new_sh == mat_info["shader"]:
        return mat_info["raw"], None
    r = bws._R(mat_info["raw"])
    mname = r.tag()
    rebuilt = bytearray()
    rebuilt.extend(pap.pack_tag(mname))
    rebuilt.extend(struct.pack("<I", mat_info["flags"]))
    rebuilt.extend(pap.pack_tag(new_sh))
    rebuilt.extend(pap.pack_tag(mat_info["da"]))
    rebuilt.extend(pap.pack_tag(mat_info["db"]))
    rebuilt.extend(pap.pack_tag(mat_info["bu"]))
    rebuilt.extend(pap.pack_tag(mat_info["en"]))
    rebuilt.extend(pap.pack_tag(mat_info["sp"]))
    rebuilt.extend(mat_info["tail16"])
    return bytes(rebuilt), (mat_info["shader"], new_sh)


def main():
    core_shaders = pig.load_core_shaders()
    srml_props = parse_srml_scene_props(os.path.join(SRML_DIR, "scene_props.txt"))
    srml_pmap = {p["name"].lower(): p["idx"] for p in srml_props}
    showcase_scn_ids = [f"scn_{sid}" for _, sid, _, _, _ in SHOWCASE_SCENES]
    srml_town_scenes = parse_srml_town_scenes(os.path.join(SRML_DIR, "scenes.txt"), showcase_scn_ids)
    srml_items_path = os.path.join(SRML_DIR, "item_kinds1.txt")
    srml_items_raw = pig.parse_item_kinds(srml_items_path)
    with open(srml_items_path, "r", encoding="utf-8", errors="ignore") as f:
        srml_item_order = [line.strip().split()[0] for line in f if line.strip().startswith("itm_")]
    srml_imap = {}
    for idx, k in enumerate(srml_item_order):
        srml_imap.setdefault(k.lower(), idx)

    lab_base_props, lab_base_items = load_base_lab_ms()

    # 1. Index CommonRes & existing Lab BRFs (excluding our output BRFs)
    common_res = {"texture": set(), "material": set(), "mesh_base": set(), "body": set()}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "CommonRes", "*.brf"))):
        r = pap.scan_brf_file(p, store_raw=False)
        for t in r["texture"]:
            common_res["texture"].add(t.lower())
        for m in r["material"]:
            common_res["material"].add(m.lower())
        for mn in r["mesh"]:
            common_res["mesh_base"].add(mn.lower().split(".")[0])
        for b in r["body"]:
            common_res["body"].add(b.lower())

    lab_existing = {"texture": set(), "material": set(), "mesh_base": set(), "body": set()}
    for p in sorted(glob.glob(os.path.join(LAB_DIR, "Resource", "*.brf"))):
        bn = os.path.basename(p)
        if bn in ("srml_strongholds_mat.brf", "srml_strongholds_geo.brf"):
            continue
        r = pap.scan_brf_file(p, store_raw=False)
        for t in r["texture"]:
            lab_existing["texture"].add(t.lower())
        for m in r["material"]:
            lab_existing["material"].add(m.lower())
        for mn in r["mesh"]:
            lab_existing["mesh_base"].add(mn.lower().split(".")[0])
        for b in r["body"]:
            lab_existing["body"].add(b.lower())

    # 2. Index SRML Resource BRFs in module.ini load order
    srml_res_dir = os.path.join(SRML_DIR, "Resource")
    disk_brfs = {
        fn.lower(): os.path.join(srml_res_dir, fn)
        for fn in sorted(os.listdir(srml_res_dir))
        if fn.lower().endswith(".brf")
    }
    ordered_paths = []
    seen_paths = set()
    with open(os.path.join(SRML_DIR, "module.ini"), "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("load_mod_resource"):
                key = (s.split("=", 1)[1].strip() + ".brf").lower()
                if key in disk_brfs and disk_brfs[key] not in seen_paths:
                    seen_paths.add(disk_brfs[key])
                    ordered_paths.append(disk_brfs[key])
    for k in sorted(disk_brfs):
        if disk_brfs[k] not in seen_paths:
            ordered_paths.append(disk_brfs[k])

    srml_brfs = {"texture": {}, "material": {}, "mesh_by_base": {}, "body": {}}
    for p in ordered_paths:
        r = pap.scan_brf_file(p, store_raw=True)
        for tn, tv in r["texture"].items():
            srml_brfs["texture"].setdefault(tn.lower(), (tn, tv))
        for mn, mv in r["material"].items():
            srml_brfs["material"].setdefault(mn.lower(), (mn, mv))
        for bn, bv in r["body"].items():
            srml_brfs["body"].setdefault(bn.lower(), (bn, bv))
        for msn, msv in r["mesh"].items():
            base = msn.lower().split(".")[0]
            srml_brfs["mesh_by_base"].setdefault(base, []).append((msn, msv))

    # 3. Scan all 138 valid SRML town_1..22_*.sco files
    resolved_prop_idxs = set()
    prop_lookup_map = {}   # normalized_key -> target lab spr_name
    item_lookup_map = {}   # normalized_key -> target lab itm_name
    missing_item_ids = set()

    sco_paths = []
    for t in range(1, 23):
        for suf in TOWN_SUFFIXES:
            p = os.path.join(SRML_DIR, "SceneObj", f"scn_town_{t}_{suf}.sco")
            if os.path.isfile(p):
                sco_paths.append(p)
    assert len(sco_paths) == 138, f"Expected 138 SRML town scos, got {len(sco_paths)}"
    extra_sco_names = []
    seen_sco = set(os.path.basename(p) for p in sco_paths)
    for _, sid, _, _, _ in SHOWCASE_SCENES:
        fn = f"scn_{sid}.sco"
        p = os.path.join(SRML_DIR, "SceneObj", fn)
        assert os.path.isfile(p), f"Missing showcase .sco: {p}"
        if fn not in seen_sco:
            seen_sco.add(fn)
            sco_paths.append(p)
            extra_sco_names.append(fn)

    for p in sco_paths:
        ver, _, objs, _ = parse_sco(p)
        for ot, sid, _, sname, _, _, _ in objs:
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                if norm.lower() in srml_pmap:
                    ridx = srml_pmap[norm.lower()]
                elif 0 <= sid < len(srml_props):
                    ridx = sid
                else:
                    ridx = 0
                resolved_prop_idxs.add(ridx)
                prop_lookup_map[f"{norm.lower()}@{sid}"] = ridx
            elif ot == 2:
                ridx = -1
                if 0 <= sid < len(srml_item_order) and srml_item_order[sid].lower() in (
                    sname.lower(),
                    ("itm_" + sname).lower(),
                ):
                    ridx = sid
                elif sname.lower() in srml_imap:
                    ridx = srml_imap[sname.lower()]
                elif ("itm_" + sname).lower() in srml_imap:
                    ridx = srml_imap[("itm_" + sname).lower()]
                if ridx >= 0:
                    iid = srml_item_order[ridx]
                    target = lab_base_items.get(iid.lower(), iid)
                    if iid.lower() not in lab_base_items:
                        missing_item_ids.add(iid)
                    item_lookup_map[f"{sname.lower()}@{sid}"] = target
                else:
                    item_lookup_map[f"{sname.lower()}@{sid}"] = "itm_no_item"

    # 4. Build SRML_TOWN_PROPS & prop_idx -> lab_prop_name map
    srml_town_props_entries = []  # (id_no_spr, flags, mesh, body, trig_src_or_None)
    resolved_idx_to_lab_prop = {}
    used_sanitized_ids = set(k[4:] for k in lab_base_props)  # without spr_

    for ridx in sorted(resolved_prop_idxs):
        sp = srml_props[ridx]
        sname_l = sp["name"].lower()

        if ridx == 0:
            resolved_idx_to_lab_prop[ridx] = "spr_invalid_object"
            continue
        if sname_l in NATIVE_PROP_ALIASES:
            resolved_idx_to_lab_prop[ridx] = NATIVE_PROP_ALIASES[sname_l]
            continue

        base_match = lab_base_props.get(sname_l)
        if base_match:
            same_mesh = sp["mesh"].lower() == base_match["mesh"].lower()
            same_body = sp["body"].lower() == base_match["body"].lower()
            if same_mesh and same_body:
                resolved_idx_to_lab_prop[ridx] = base_match["name"]
                continue
            # Lab has same spr_ name but SRML overrode its mesh/body -> dedicated spr_srml_ copy
            new_id_raw = "srml_" + sp["name"][4:]
        else:
            new_id_raw = sp["name"][4:]

        new_id = sanitize_prop_id(new_id_raw)
        while new_id.lower() in used_sanitized_ids:
            new_id = f"{new_id}_{ridx}"
        used_sanitized_ids.add(new_id.lower())

        mesh_name = sp["mesh"]
        # Clear known nonexistent SRML mesh reference (dong_tai_bush_new_c) to avoid RGL load error
        if mesh_name != "0" and (
            mesh_name.lower().split(".")[0] not in srml_brfs["mesh_by_base"]
            and mesh_name.lower().split(".")[0] not in common_res["mesh_base"]
            and mesh_name.lower().split(".")[0] not in lab_existing["mesh_base"]
        ):
            print(f"  [WARN] Non-existent mesh '{mesh_name}' on {sp['name']} -> setting mesh='0'")
            mesh_name = "0"

        body_name = sp["body"]
        if body_name != "0" and (
            body_name.lower() not in srml_brfs["body"]
            and body_name.lower() not in common_res["body"]
            and body_name.lower() not in lab_existing["body"]
        ):
            print(f"  [WARN] Non-existent body '{body_name}' on {sp['name']} -> setting body='0'")
            body_name = "0"

        trig_key = new_id.lower()
        trig_src = PROP_TRIGGERS_BY_ID.get(trig_key)
        srml_town_props_entries.append((new_id, sp["flags"], mesh_name, body_name, trig_src))
        resolved_idx_to_lab_prop[ridx] = "spr_" + new_id

    # Finalize string map: key "sname_l@sid" -> final "spr_..." name
    final_prop_map = {k: resolved_idx_to_lab_prop[ridx] for k, ridx in prop_lookup_map.items()}

    # 5. Build SRML_TOWN_ITEMS (106 scene-only ot==2 items missing from Lab)
    srml_town_item_defs = []
    for iid in sorted(missing_item_ids):
        info = srml_items_raw[iid]
        valid_meshes = []
        for mname, mod_bits in info["meshes"]:
            base_l = mname.lower().split(".")[0]
            if (
                base_l in srml_brfs["mesh_by_base"]
                or base_l in common_res["mesh_base"]
                or base_l in lab_existing["mesh_base"]
            ):
                valid_meshes.append((mname, mod_bits))
            else:
                print(f"  [WARN] Dropping missing secondary mesh '{mname}' on {iid}")
        if not valid_meshes:
            valid_meshes = [("invalid_item", 0)]
        # Keep non-merchandise flags so scene-prop items never pollute merchants
        iflags = info["iflags"] & ~0x10000
        disp = info["disp"]
        srml_town_item_defs.append(
            {
                "id": iid[4:],
                "disp": disp,
                "meshes": valid_meshes,
                "iflags": iflags,
                "cap": info["cap"],
                "price": info["price"],
                "imods": info["imods"],
                "stats_expr": pig.encode_stats_expr(info["stats"]),
            }
        )

    # 6. Collect all required meshes, bodies, materials, textures for srml_strongholds BRFs
    need_mesh_bases = set()
    need_bodies = set()
    for _, _, mesh_n, body_n, _ in srml_town_props_entries:
        if mesh_n and mesh_n.lower() not in ("0", "none"):
            need_mesh_bases.add(mesh_n.lower().split(".")[0])
        if body_n and body_n.lower() not in ("0", "none"):
            need_bodies.add(body_n.lower())
    for sc in srml_town_scenes.values():
        for k in ("mesh", "outer_terrain"):
            v = sc[k]
            if v and v.lower() not in ("0", "none"):
                need_mesh_bases.add(v.lower().split(".")[0])
        if sc["body"] and sc["body"].lower() not in ("0", "none"):
            need_bodies.add(sc["body"].lower())
    for it in srml_town_item_defs:
        for mname, _ in it["meshes"]:
            if mname and mname.lower() not in ("0", "none", "invalid_item"):
                for sib in pig.sibling_bases(mname):
                    sib_l = sib.lower().split(".")[0]
                    if sib == mname or sib_l in srml_brfs["mesh_by_base"]:
                        need_mesh_bases.add(sib_l)

    # Export only SRML meshes/bodies not already in CommonRes or other Lab BRFs
    export_meshes = []      # (raw_bytes, mname, mat_name, has_tangent)
    seen_mesh_names = set()
    mats_tangent_reqs = {}  # mat_lower -> list[bool]
    for base_l in sorted(need_mesh_bases):
        if base_l in common_res["mesh_base"] or base_l in lab_existing["mesh_base"]:
            continue
        parts = srml_brfs["mesh_by_base"].get(base_l, [])
        if not parts:
            print(f"  [WARN] Needed mesh base not found in SRML BRFs: {base_l}")
            continue
        # Preserve original primary file first if duplicated across BRFs
        primary_fn = parts[0][1]["fn"]
        for msn, msv in parts:
            if msv["fn"] != primary_fn:
                continue
            if msn.lower() in seen_mesh_names:
                continue
            seen_mesh_names.add(msn.lower())
            export_meshes.append((msv["raw"], msn, msv["mat"], msv["has_tangent"]))
            if msv["mat"] and msv["mat"].lower() != "none":
                mats_tangent_reqs.setdefault(msv["mat"].lower(), []).append(msv["has_tangent"])

    export_bodies = []
    seen_body_names = set()
    for bl in sorted(need_bodies):
        if bl in common_res["body"] or bl in lab_existing["body"]:
            continue
        entry = srml_brfs["body"].get(bl)
        if not entry:
            print(f"  [WARN] Needed body not found in SRML BRFs: {bl}")
            continue
        bn, bv = entry
        if bn.lower() not in seen_body_names:
            seen_body_names.add(bn.lower())
            export_bodies.append(bv["raw"])

    export_mats = []
    shader_rewrites = {}
    need_tex_names = {}  # tex_lower -> orig_ref
    for mat_l, tlist in sorted(mats_tangent_reqs.items()):
        if mat_l in common_res["material"] or mat_l in lab_existing["material"]:
            continue
        entry = srml_brfs["material"].get(mat_l)
        if not entry:
            continue
        mn, mv = entry
        all_tan = all(tlist)
        new_sh = safe_scene_shader(mv["shader"], all_tan, mv, core_shaders)
        raw_m, rew = rewrite_material_static(mv, new_sh)
        if rew:
            shader_rewrites[rew] = shader_rewrites.get(rew, 0) + 1
        export_mats.append(raw_m)
        for field in ("da", "db", "bu", "en", "sp"):
            tv = mv[field]
            if tv and tv.lower() != "none":
                need_tex_names.setdefault(tv.lower(), tv)

    export_texs = []
    seen_tex = set()
    root_dds_l = {f.lower(): f for f in os.listdir(os.path.join(GAME_DIR, "Textures"))}
    lab_dds_l = {f.lower(): f for f in os.listdir(os.path.join(LAB_DIR, "Textures"))}
    srml_dds_l = {f.lower(): f for f in os.listdir(os.path.join(SRML_DIR, "Textures"))}

    # Also protect any DDS belonging to other non-SRML manifests
    protected_dds = set(root_dds_l.keys())
    for mf in glob.glob(os.path.join(TOOLS_DIR, "*manifest*.json")):
        if os.path.basename(mf) == "srml_strongholds_manifest.json":
            continue
        try:
            txt = open(mf, errors="ignore").read().lower()
            for fn in lab_dds_l:
                if fn in txt or fn[:-4] in txt:
                    protected_dds.add(fn)
        except Exception:
            pass

    copied_dds = 0
    for tl in sorted(need_tex_names):
        if tl in common_res["texture"] or tl in lab_existing["texture"]:
            continue
        base_tl = tl[:-4] if tl.endswith(".dds") else tl
        dds_key = base_tl + ".dds"
        entry = srml_brfs["texture"].get(tl) or srml_brfs["texture"].get(base_tl) or srml_brfs["texture"].get(dds_key)
        if entry:
            tn, tv = entry
            if tn.lower() not in seen_tex:
                seen_tex.add(tn.lower())
                export_texs.append(tv[2])
        # Copy DDS only if in SRML/Textures and NOT overriding Root terrain/UI or other gear packs
        if dds_key in srml_dds_l and dds_key not in protected_dds:
            src_dds = os.path.join(SRML_DIR, "Textures", srml_dds_l[dds_key])
            dst_dds = os.path.join(LAB_DIR, "Textures", srml_dds_l[dds_key])
            if not os.path.isfile(dst_dds) or pig.md5_file(src_dds) != pig.md5_file(dst_dds):
                shutil.copy2(src_dds, dst_dds)
                copied_dds += 1

    # Write BRF files cleanly (_mat before _geo!)
    mat_brf_path = os.path.join(LAB_DIR, "Resource", "srml_strongholds_mat.brf")
    geo_brf_path = os.path.join(LAB_DIR, "Resource", "srml_strongholds_geo.brf")
    pap.build_brf(mat_brf_path, [("texture", export_texs), ("material", export_mats)])
    pap.build_brf(geo_brf_path, [("mesh", [x[0] for x in export_meshes]), ("body", export_bodies)])

    # 7. Write module_system/srml_town_props.py
    props_py_path = os.path.join(MS_DIR, "srml_town_props.py")
    with open(props_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_srml_strongholds.py\n")
        f.write("from header_common import *\n")
        f.write("from header_scene_props import *\n")
        f.write("from header_operations import *\n")
        f.write("from header_triggers import *\n\n")
        f.write("SRML_TOWN_PROPS = [\n")
        for pid, pflags, pmesh, pbody, ptrig in srml_town_props_entries:
            trig_str = ptrig if ptrig else "[]"
            f.write(f"  ({pid!r}, {pflags}, {pmesh!r}, {pbody!r}, {trig_str}),\n")
        f.write("]\n")

    # 8. Write module_system/srml_town_items.py
    items_py_path = os.path.join(MS_DIR, "srml_town_items.py")
    with open(items_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_srml_strongholds.py\n")
        f.write("from header_items import *\n\n")
        f.write("SRML_TOWN_ITEMS = [\n")
        for it in srml_town_item_defs:
            meshes_repr = repr(it["meshes"])
            f.write(
                f"  [{it['id']!r}, {it['disp']!r}, {meshes_repr}, "
                f"0x{it['iflags']:x}, 0x{it['cap']:x}, {it['price']}, "
                f"{it['stats_expr']}, 0x{it['imods']:x}],\n"
            )
        f.write("]\n")

    # 9. Write module_system/srml_showcase_scenes.py (scenes + clean native game_menus)
    showcase_py_path = os.path.join(MS_DIR, "srml_showcase_scenes.py")
    cat_titles = {
        1: ("cat1", "Steam, Chimneys, Airships & Rail"),
        2: ("cat2", "Mines, Quarries & 24 Resource Points"),
        3: ("cat3", "Industrial Ports & Naval Docks"),
        4: ("cat4", "Story, Cathedrals & Exploration"),
    }
    by_cat = {1: [], 2: [], 3: [], 4: []}
    for cat, sid, label, highlight, _ in SHOWCASE_SCENES:
        by_cat[cat].append((sid, label, highlight))

    page_size = 12
    menu_defs = []
    # Main category hub menu
    hub_opts = []
    for cat in (1, 2, 3, 4):
        cslug, ctitle = cat_titles[cat]
        items = by_cat[cat]
        hub_opts.append(
            f'     ("lab_scn_open_{cslug}", [], "{cat}. {ctitle} ({len(items)})", [(jump_to_menu, "mnu_lab_scn_{cslug}_0")]),'
        )
    hub_opts.append('     ("lab_scn_back_hub", [], "Return to SnS Gothic Lab", [(jump_to_menu, "mnu_lab_hub")]),')
    menu_defs.append(
        '  ("lab_scene_viewer", 0,\n'
        '   "SRML Steampunk & Exploration Scene Viewer (77 Scenes)^Choose a category to enter any scene directly:",\n'
        '   "none", [],\n   [\n' + "\n".join(hub_opts) + "\n   ]\n  ),"
    )

    for cat in (1, 2, 3, 4):
        cslug, ctitle = cat_titles[cat]
        items = by_cat[cat]
        npages = max(1, (len(items) + page_size - 1) // page_size)
        for p in range(npages):
            chunk = items[p * page_size : (p + 1) * page_size]
            opts = []
            for local_i, (sid, label, highlight) in enumerate(chunk):
                num = p * page_size + local_i + 1
                scn_sym = f"scn_{sid}"
                opt_text = f"{num}. [SRML:{sid}] {label} ({highlight})"
                opts.append(
                    f'     ("lab_go_{sid}", [], {opt_text!r}, [\n'
                    f'       (set_jump_mission, "mt_lab_explore"),\n'
                    f'       (jump_to_scene, {scn_sym!r}),\n'
                    f'       (change_screen_mission),\n'
                    f'     ]),'
                )
            if p + 1 < npages:
                opts.append(f'     ("lab_scn_next_{cslug}_{p}", [], "Next Page ->", [(jump_to_menu, "mnu_lab_scn_{cslug}_{p+1}")]),')
            if p > 0:
                opts.append(f'     ("lab_scn_prev_{cslug}_{p}", [], "<- Prev Page", [(jump_to_menu, "mnu_lab_scn_{cslug}_{p-1}")]),')
            opts.append(f'     ("lab_scn_back_{cslug}_{p}", [], "Back to Categories", [(jump_to_menu, "mnu_lab_scene_viewer")]),')
            menu_defs.append(
                f'  ("lab_scn_{cslug}_{p}", 0,\n'
                f'   "{ctitle}  (Page {p+1}/{npages})^Click any scene to enter:",\n'
                f'   "none", [],\n   [\n' + "\n".join(opts) + "\n   ]\n  ),"
            )

    with open(showcase_py_path, "w", encoding="utf-8") as f:
        f.write("# Auto-generated by tools/pack_srml_strongholds.py\n")
        f.write("from header_scenes import *\n")
        f.write("from header_operations import *\n")
        f.write("from header_game_menus import *\n\n")
        f.write("SRML_SHOWCASE_SCENES = [\n")
        for _, sid, _, _, add_scene in SHOWCASE_SCENES:
            if not add_scene:
                continue
            sc = srml_town_scenes["scn_" + sid]
            outer_arg = f", {sc['outer_terrain']!r}" if sc["outer_terrain"] not in ("0", "none", "") else ""
            f.write(
                f"  ({sid!r}, 0x{sc['flags']:x}, {sc['mesh']!r}, {sc['body']!r}, "
                f"{sc['min_pos']!r}, {sc['max_pos']!r}, {sc['water']}, {sc['terrain']!r}, [], []{outer_arg}),\n"
            )
        f.write("]\n\n")
        f.write("SRML_SHOWCASE_CATALOG = [\n")
        for cat, sid, label, _, _ in SHOWCASE_SCENES:
            f.write(f"  ('scn_{sid}', {cat}, {label!r}),\n")
        f.write("]\n\n")
        f.write("SRML_SHOWCASE_MENUS = [\n")
        for mdef in menu_defs:
            f.write(mdef + "\n")
        f.write("]\n")

    # 10. Write tools/srml_strongholds_manifest.json
    manifest_path = os.path.join(TOOLS_DIR, "srml_strongholds_manifest.json")
    manifest = {
        "source_dir": SRML_DIR,
        "sco_count": len(sco_paths),
        "extra_scenes": extra_sco_names,
        "resolved_srml_props": len(resolved_prop_idxs),
        "added_srml_town_props": len(srml_town_props_entries),
        "added_srml_town_items": len(srml_town_item_defs),
        "added_showcase_scenes": sum(1 for x in SHOWCASE_SCENES if x[4]),
        "viewer_catalog_count": len(SHOWCASE_SCENES),
        "exported_textures": len(export_texs),
        "exported_materials": len(export_mats),
        "exported_meshes": len(export_meshes),
        "exported_bodies": len(export_bodies),
        "copied_dds": copied_dds,
        "shader_rewrites": {f"{k[0]}->{k[1]}": v for k, v in sorted(shader_rewrites.items())},
        "prop_map": final_prop_map,
        "item_map": item_lookup_map,
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("=== SRML Strongholds + Showcase Pack Summary ===")
    print(f"  SRML .sco scenes indexed : {len(sco_paths)} ({len(extra_sco_names)} extra showcase .sco)")
    print(f"  Showcase catalog/scenes  : {len(SHOWCASE_SCENES)} entries ({manifest['added_showcase_scenes']} new scenes)")
    print(f"  Added srml_town_props    : {len(srml_town_props_entries)}")
    print(f"  Added srml_town_items    : {len(srml_town_item_defs)}")
    print(f"  srml_strongholds_mat.brf : {len(export_texs)} tex, {len(export_mats)} mat")
    print(f"  srml_strongholds_geo.brf : {len(export_meshes)} submeshes, {len(export_bodies)} bodies")
    print(f"  Copied/updated .dds      : {copied_dds}")
    print(f"  Linux shader rewrites    : {sum(shader_rewrites.values())} mats")


if __name__ == "__main__":
    main()
