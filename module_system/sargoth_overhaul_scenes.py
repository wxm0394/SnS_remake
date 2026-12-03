# -*- coding: utf-8 -*-
"""
Sargoth Full Overhaul + 1860s Orizaba Mountain Hamlet Showcase
==============================================================
Provides:
  - SARGOTH_OVERHAUL_PROPS  -> appended to module_scene_props.py
  - SARGOTH_OVERHAUL_SCENES -> appended to module_scenes.py
  - SARGOTH_OVERHAUL_MENUS  -> appended to module_game_menus.py (Category 8 of mnu_lab_scene_viewer)
"""
from header_scenes import *
from header_game_menus import *
from header_operations import *
from header_scene_props import *

SARGOTH_OVERHAUL_PROPS = [
    ("city_basement", 0, "rvr_city_basement_01", "bo_rvr_city_basement_01", []),
    ("city_storehouse_01", 0, "rvr_city_storehouse_01", "bo_rvr_city_storehouse_01", []),
    ("interior_wall_01", 0, "interior_wall_01", "bo_interior_wall_01", []),
    ("interior_wall_door_01", 0, "interior_wall_door_01", "bo_interior_wall_door_01", []),
    ("interior_wall_windows_01", 0, "interior_wall_windows_01", "bo_interior_wall_windows_01", []),
    ("sgo_interior_ground_01", 0, "sgo_interior_ground_01", "bo_interior_ground_01", []),
    ("poster_5", 0, "poster_5", "0", []),
    ("steamboat", 0, "steamboat", "bo_steamboat", []),
    ("boxing_ring_1", 0, "boxing_ring_1", "bo_boxing_ring_1", []),
]

SARGOTH_OVERHAUL_SCENES = [
    (
        "lab_oa_orizaba_hamlet",
        sf_generate,
        "none",
        "none",
        (0, 0),
        (100, 100),
        -100,
        "0x0000000230079732000651a00000044c0000000000000234",
        [],
        [],
        "0",
    ),
]

SARGOTH_OVERHAUL_MENUS = [
    (
        "lab_scn_cat8_0",
        0,
        "1860s Hidden Stronghold & Sargoth Full Overhaul Showcase (7 Scenes)^Click any scene to enter:",
        "none",
        [],
        [
            (
                "lab_go_oa_orizaba_hamlet",
                [],
                "1. [1860s] Orizaba Mountain Hamlet (Hidden Stronghold)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_lab_oa_orizaba_hamlet"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_go_sargoth_new_center",
                [],
                "2. [Sargoth/BW12] Sargoth Port Center (Whalers + 4 Steamships)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_town_1_center"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_go_sargoth_new_tavern",
                [],
                "3. [Sargoth/BGC] Sargoth Tavern (Caribbean Port Tavern I)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_town_1_tavern"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_go_sargoth_new_prison",
                [],
                "4. [Sargoth/RVR] Sargoth Prison (Roverside 1920s Basement)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_town_1_prison"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_go_sargoth_new_arena",
                [],
                "5. [Sargoth/ACW] Sargoth Arena (Washington Union Boxing Ring)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_town_1_arena"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_go_sargoth_new_castle",
                [],
                "6. [Sargoth/1866] Sargoth Lord Hall (El Paso Hotel Command Post)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_town_1_castle"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_go_sargoth_new_store",
                [],
                "7. [Sargoth/RVR] Sargoth Store (Roverside 1920s Storehouse + Seafood)",
                [
                    (set_jump_mission, "mt_lab_explore"),
                    (jump_to_scene, "scn_town_1_store"),
                    (change_screen_mission),
                ],
            ),
            (
                "lab_back_cat8_0",
                [],
                "Return to Scene Categories",
                [(jump_to_menu, "mnu_lab_scene_viewer")],
            ),
        ],
    ),
]
