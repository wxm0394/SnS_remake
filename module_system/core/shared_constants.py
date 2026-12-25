# -*- coding: utf-8 -*-
"""
SnS_remake Unified Slot Partition & Tactical Constants Registry
===============================================================
Single source of truth for Agent Slots, Party Slots, Troop Slots,
and trp_temp_array_a Ring-Buffer Ranges.
Validated at build time by `core/validation.py` to prevent overlapping
slot allocations across Native, Formations v5, TLD Morale, and SnS Occult.
"""

AGENT_SLOT_PARTITIONS = {
    "native_combat_and_duel":          (0, 25),
    "formations_v5_and_gatling":       (26, 69),
    "tld_morale_and_siege_ep":         (70, 80),
    "custom_battle_squad_kill_wound":  (81, 88),
    "occult_tactics_v6":               (89, 99),
    "tulga_siege_pathfinding":         (100, 108),
    "yalen_siege_pathfinding":         (109, 114),
}

# Functional prefix -> required partition ownership (enforced by core/validation.py Layer 3)
AGENT_SLOT_PREFIX_OWNERSHIP = {
    "slot_agent_tulga_": "tulga_siege_pathfinding",
    "slot_agent_yalen_": "yalen_siege_pathfinding",
    "slot_agent_gelin_": "formations_v5_and_gatling",
    "slot_agent_tear_gas_": "formations_v5_and_gatling",
    "slot_agent_vas_": "formations_v5_and_gatling",
    "slot_agent_doom_javelin_": "formations_v5_and_gatling",
}

TEMP_ARRAY_A_PARTITIONS = {
    "native_and_custom_battle_Scratch": (0, 499),
    "flare_and_smoke_ring_buffer":      (500, 529),
    "necromancer_team_anchors":         (530, 549),
    "corpse_conversion_ring_buffer_a":  (550, 619),
    "dread_and_holy_aura_sources":      (620, 659),
    "corpse_conversion_ring_buffer_b":  (660, 729),
    "custom_battle_scoreboard_stats":   (730, 795),
    "corpse_green_flame_pool":          (800, 839),
    "morale_and_perf_cache":            (840, 865),
    "isengard_node_guard_threat":       (866, 879),
    "tulga_node_guard_threat":          (880, 935),
    "tulga_reinf_occupancy_snapshot":   (936, 1048),
}

# Dedicated Agent Slots (89..99)
slot_agent_cb_squad_id            = 89
slot_tactics_sanity               = 90
slot_tactics_flare                = 91
slot_tactics_overdrive            = 92
slot_tactics_regen_locked         = 93
slot_tactics_illuminated          = 94
slot_tactics_volley_boost         = 95
slot_tactics_volley_rank          = 96
slot_tactics_sanity_routed        = 97
slot_tactics_volley_state         = 98
slot_tactics_stealth_active       = 99

# High-Range Array Slots on `trp_temp_array_a` (500..780)
SLOT_FLARE_RING_CURSOR            = 500
SLOT_MSG_COOLDOWN_TIMER           = 501
SLOT_SMOKE_X                      = 505
SLOT_SMOKE_Y                      = 506
SLOT_SMOKE_Z                      = 507
SLOT_SMOKE_TIMER                  = 508
SLOT_FLARE_X_BASE                 = 510
SLOT_FLARE_Y_BASE                 = 514
SLOT_FLARE_Z_BASE                 = 518
SLOT_FLARE_TIMER_BASE             = 522
SLOT_FLARE_PROP_BASE              = 526
SLOT_TEAM_HAD_ANCHOR_BASE         = 530
SLOT_TEAM_ALIVE_ANCHOR_BASE       = 534
SLOT_TEAM_ANCHOR_AGENT_BASE       = 538
SLOT_TEAM_RAISE_TROOP_BASE        = 542
SLOT_CORPSE_RING_CURSOR           = 550
SLOT_CORPSE_X_BASE                = 552
SLOT_CORPSE_Y_BASE                = 568
SLOT_CORPSE_Z_BASE                = 584
SLOT_CORPSE_USED_BASE             = 600
SLOT_DREAD_SRC_BASE               = 620
SLOT_HOLY_SRC_BASE                = 632
SLOT_CORPSE_TROOP_BASE            = 660
SLOT_CORPSE_SCHOOL_BASE           = 676
SLOT_CORPSE_KILLER_TEAM_BASE      = 692
SLOT_CORPSE_AGENT_BASE            = 708
SLOT_CORPSE_FLAME_CURSOR          = 800
SLOT_CORPSE_ROAR_COOLDOWN         = 801
SLOT_CORPSE_FLAME_PROP_BASE       = 804
SLOT_CORPSE_FLAME_TIMER_BASE      = 816

# Morale O(1) Spatial Centroid Cache & Battle Trigger Lazy-Active Cache (840..865)
SLOT_MORALE_ALLY_UNDEAD_CNT       = 840
SLOT_MORALE_ALLY_UNDEAD_CX        = 841
SLOT_MORALE_ALLY_UNDEAD_CY        = 842
SLOT_MORALE_ENEMY_UNDEAD_CNT      = 843
SLOT_MORALE_ENEMY_UNDEAD_CX       = 844
SLOT_MORALE_ENEMY_UNDEAD_CY       = 845
SLOT_MORALE_ALLY_LIVING_CNT       = 846
SLOT_MORALE_ALLY_LIVING_CX        = 847
SLOT_MORALE_ALLY_LIVING_CY        = 848
SLOT_MORALE_ENEMY_LIVING_CNT      = 849
SLOT_MORALE_ENEMY_LIVING_CX       = 850
SLOT_MORALE_ENEMY_LIVING_CY       = 851
SLOT_MORALE_SLICE_IDX             = 852
SLOT_PERF_GELIN_ACTIVE            = 854
SLOT_PERF_GELIN_LAST_T            = 855
SLOT_PERF_MUZZLE_ACTIVE           = 856
SLOT_PERF_MUZZLE_LAST_T           = 857
SLOT_PERF_PUNK_FX_ACTIVE          = 858
SLOT_PERF_PUNK_FX_LAST_T          = 859
SLOT_PERF_ORGAN_GUN_ACTIVE        = 860
SLOT_PERF_ORGAN_GUN_LAST_T        = 861
SLOT_PERF_AOE_RANGE_ACTIVE        = 862
SLOT_PERF_AOE_RANGE_LAST_T        = 863

# Isengard Underground (Map #20 / town_15_walls) O(N) 14-Node Threat Bitset (866..879)
# Indices 0..5 -> EP 10..15 (garrison nodes), Indices 6..13 -> EP 40..47 (upper-ring archers)
SLOT_ISENGARD_NODE_THREAT_BASE    = 866

# Tulga / Goldrush (Map #18 / town_10_walls) O(N) 14-Node Threat Bitset (880..893)
# Indices 0..5 -> EP 10..15 (courtyard/garrison nodes), Indices 6..13 -> EP 40..47 (battlements + Windmill EP 46)
SLOT_TULGA_NODE_THREAT_BASE       = 880
SLOT_TULGA_NODE_THREAT_AGENT_BASE = 894  # 894..935: Top-3 closest threatening attacker agent_ids per node (stride=3)
SLOT_TULGA_REINF_OCC_WALL_BASE    = 936  # 936..960: 5 wall EPs (40..44) x 5 slots
SLOT_TULGA_REINF_OCC_CY_BASE      = 961  # 961..1032: 6 courtyard EPs (10..15) x 12 slots
SLOT_TULGA_REINF_OCC_BRIDGE_BASE  = 1033 # 1033..1048: 16 bridgehead slots (EP 43)
SLOT_TULGA_REINF_OCC_END          = 1049 # exclusive upper bound
