# -*- coding: utf-8 -*-
"""
SnS_remake Core Initialization Registry
=======================================
Links campaign startup hooks (`sns_game_start_init_groups`, `sns_game_start_hook`,
`sns_initialize_npcs`) and Custom Battle Testbench initialization (`lab_ensure_defaults`,
`cb_prepare_selected_battle`).
"""

CORE_INITIALIZATION_SCRIPT_NAMES = (
    "game_start",
    "sns_game_start_init_groups",
    "sns_game_start_hook",
    "sns_initialize_npcs",
    "lab_ensure_defaults",
    "lab_quick_random_start",
    "cb_prepare_selected_battle",
)
