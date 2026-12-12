# Auto-generated for TLD Isengard Full Exterior Showcase
# Wired into Category 9 of mnu_lab_scene_viewer without touching any settlement.
from header_scenes import *
from header_operations import *
from header_game_menus import *
from header_scene_props import *
from header_triggers import *

TLD_ISENGARD_SHOWCASE_PROPS = [
    ("Gutek_stand_thatched", 0, "Gutek_stand_thatched", "bo_stand_thatched", []),
    ("Gutek_straw_a", 0, "Gutek_straw_a", "0", []),
    ("Village_fire_big_lowpoly", 0, "0", "0", []),
    ("ZT_pl_fir_shubby_sm1", 0, "PW_tree_2_a", "bo_PW_tree_2_a", []),
    ("banner_stand_a", 0, "battle_banner_stand_a", "0", []),
    ("banner_stand_auto", 0, "battle_banner_stand_a_auto", "0", []),
    ("banner_stand_b", 0, "battle_banner_stand_b", "0", []),
    ("barrier_cube", sokf_invisible, "collision_cube", "bo_collision_cube", []),
    ("blood_decal_1", 0, "prop_mesh_blood_1", "0", []),
    ("blood_decal_2", 0, "prop_mesh_blood_2", "0", []),
    ("blood_decal_3", 0, "prop_mesh_blood_3", "0", []),
    ("book_closed", 0, "JIKBookClosed", "0", []),
    ("cart_ado_2_broken", 0, "ado_wood_cart_2_broken", "bo_ado_wood_cart_2_broken", []),
    ("chain_hanging_10m", 0, "chain_hanging_10m", "0", []),
    ("crude_fence_small_E", 0, "crude_fence_small", "0", []),
    ("crude_fence_small_b_E", 0, "crude_fence_small_b", "0", []),
    ("destroy_heap_E", 0, "destroy_heap", "0", []),
    ("destroy_house_a_E", 0, "destroy_house_a", "0", []),
    ("destroy_house_b_E", 0, "destroy_house_b", "0", []),
    ("destroy_house_c_E", 0, "destroy_house_c", "0", []),
    ("destroy_tree_a_E", 0, "destroy_tree_a", "0", []),
    ("destroy_tree_b_E", 0, "destroy_tree_b", "0", []),
    ("distant_street_a", 0, "distant_street_a_new", "bo_distant_street_a_new", []),
    ("door_metal_b", 0, "door_metal_b", "bo_door_left", []),
    ("evil_gondor_wall", 0, "mt_wall_evil", "bo_mt_wall_evil", []),
    ("isen_awning", 0, "isen_awning", "bo_arena_block_j_awning", []),
    ("isen_circular_wall", 0, "isen_circular_wall_new", "0", []),
    ("isen_gate_big", 0, "isen_gate", "bo_isen_gate", []),
    ("isen_isengard_throne", 0, "isengard_throne", "bo_isengard_throne", []),
    ("isen_roof_door", 0, "isen_roof_door", "bo_isen_roof_door", []),
    ("isen_wood_construction", 0, "isen_wood_construction", "0", []),
    ("khazad_dwarf_cram", 0, "khazad_dwarf_cram", "0", []),
    ("khazad_dwarf_forge_forging_barrel", 0, "khazad_dwarf_forge_forging_barrel", "bo_khazad_dwarf_forge_forging_barrel", []),
    ("khazad_orcish_temporary_camp_burduk_1", 0, "khazad_orcish_temporary_camp_burduk_1", "0", []),
    ("khazad_orcish_temporary_camp_spit_2", 0, "khazad_orcish_temporary_camp_spit_2", "0", []),
    ("orc_stakes_destructible", 0, "orc_stakes", "bo_orc_stakes_new", []),
    ("orc_tent_small", 0, "orcTentSmall", "bo_orcTentSmall", []),
    ("orc_warg_pit", 0, "orc_warg_pit", "bo_orc_warg_pit", []),
    ("prop_cage_wheeled", 0, "wheeled_cage", "bo_wheeled_cage", []),
    ("small_wall_c_E", 0, "small_wall_c", "0", []),
    ("small_wall_c_destroy_E", 0, "small_wall_c_destroy", "0", []),
    ("tree_huorn", 0, "tree_huorn", "0", []),
    ("tree_mirkwood_a", 0, "tree_mirkwood_a", "bo_tree_mallorn_a", []),
    ("tree_mirkwood_b", 0, "tree_mirkwood_b", "bo_tree_mallorn_b", []),
    ("tree_mirkwood_c", 0, "tree_mirkwood_c", "bo_tree_mallorn_c", []),
    ("tree_mirkwood_roots_1", 0, "tree_mirkwood_roots_1", "0", []),
    ("tree_mirkwood_roots_2", 0, "tree_mirkwood_roots_2", "0", []),
    ("tree_mirkwood_roots_3", 0, "tree_mirkwood_roots_3", "0", []),
    ("tree_mirkwood_roots_4", 0, "tree_mirkwood_roots_4", "0", []),
    ("treeline_a", 0, "treeline_a", "bo_treeline_b", []),
    ("tunnel_split", 0, "tunnel_split_new", "bo_tunnel_split_new", []),
    ("water_fall_big", 0, "0", "0", []),
    ("water_foam", 0, "0", "0", []),
    ("waterfall", 0, "waterfall", "bo_waterfall", []),
    ("woodplanks_exima", 0, "exima_woodplanks", "bo_exima_woodplanks", []),
    ("k2_isengard_megachimney", 0, "k2_isengard_megachimney", "bo_k2_isengard_megachimney", [
        (ti_on_scene_prop_init, [
            (store_trigger_param_1, ":inst"),
            (prop_instance_get_position, pos1, ":inst"),
            (position_move_z, pos1, 17850),
            (particle_system_burst, "psys_lab_chimney_plume", pos1, 6),
            (particle_system_burst, "psys_lab_chimney_embers", pos1, 4),
        ]),
    ]),
]

TLD_ISENGARD_SHOWCASE_SCENES = [
    ("lab_tld_isengard_center", sf_generate | sf_muddy_water, "none", "none", (0, 0), (100, 100), -100, "0x0000000320000500000d234800002ba680005bd500005b5d", [], [], "outer_terrain_isen"),
    ("lab_tld_isengard_siege", sf_generate, "none", "none", (0, 0), (100, 100), -100, "0x0000000320000500000d234800002ba680005bd500005b5d", [], [], "outer_terrain_isen"),
    ("lab_tld_isengard_flooded", sf_generate, "none", "none", (0, 0), (100, 100), -100, "0x0000000320000500000d234800002ba680005bd500005b5d", [], [], "outer_terrain_isen_low_1"),
]

TLD_ISENGARD_SHOWCASE_MENUS = [
    ("lab_scn_cat9_0", 0,
     "TLD Isengard Full Exterior Showcase (3 Scenes)^Click any scene to inspect:",
     "none", [],
     [
         ("lab_go_lab_tld_isengard_center", [], "1. [TLD] Isengard Main City (Orthanc Ring & Forge Pits)", [
             (set_jump_mission, "mt_lab_explore"),
             (jump_to_scene, "scn_lab_tld_isengard_center"),
             (change_screen_mission),
         ]),
         ("lab_go_lab_tld_isengard_siege", [], "2. [TLD] Isengard Outer Ring Siege Layout", [
             (set_jump_mission, "mt_lab_explore"),
             (jump_to_scene, "scn_lab_tld_isengard_siege"),
             (change_screen_mission),
         ]),
         ("lab_go_lab_tld_isengard_flooded", [], "3. [TLD] Isengard Flooded Ruins Variant", [
             (set_jump_mission, "mt_lab_explore"),
             (jump_to_scene, "scn_lab_tld_isengard_flooded"),
             (change_screen_mission),
         ]),
         ("lab_cat9_back", [], "Back to Scene Viewer Categories", [
             (jump_to_menu, "mnu_lab_scene_viewer"),
         ]),
     ]
    ),
]
