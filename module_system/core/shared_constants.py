# -*- coding: utf-8 -*-
"""
SnS_remake Unified Slot Partition & Shared Constants Registry
=============================================================
Enforces strict, non-overlapping slot ranges across Native, Formations v5,
TLD Morale, AVFX/K3 Weapons, and the 7 Gothic Occult Tactical Systems.
Validated automatically on every build by `core/validation.py`.
"""

# ------------------------------------------------------------------------------
# Agent Slot Partitions (0..99)
# ------------------------------------------------------------------------------
AGENT_SLOT_PARTITIONS = {
    "native_siege_and_tutorial": (0, 25),
    "formations_v5_core":        (26, 73),
    "tld_morale_and_cohesion":   (74, 78),
    "avfx_combat_and_decapitation": (81, 84),
    "formations_armor_cache":    (85, 85),
    "k3_gelin_tripod_instance":  (88, 88),
    "sns_occult_tactics_v6":     (89, 99),
}

# ------------------------------------------------------------------------------
# High-Range Array Buffer Partitions on `trp_temp_array_a` (0..795)
# ------------------------------------------------------------------------------
TEMP_ARRAY_A_PARTITIONS = {
    "scratch_roster_and_sorting": (0, 127),
    "flare_and_smoke_buffers":    (500, 529),
    "necro_team_anchors":         (530, 545),
    "corpse_conversion_ring":     (550, 615),
    "dread_and_holy_aura_sources":(620, 643),
    "corpse_school_and_agents":   (660, 723),
    "custom_battle_scoreboard":   (730, 780),
    "sanity_team_headcounts":     (781, 784),
    "morale_casualty_ratio_gates":(785, 795),
}
