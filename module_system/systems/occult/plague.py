# -*- coding: utf-8 -*-
"""
SnS Occult System — Chemical/Fumigation Plague Clouds & Dread Sanity Aura
=========================================================================
"""
from sns_tactics_occult_remapped import (
    sns_tactics_3_init_sanity,
    sns_tactics_3_sanity_and_holy_aura_tick,
)

PLAGUE_AND_SANITY_SCRIPT_NAMES = (
    "init_gas_mask_item_slots",
    "agent_has_gas_mask_protection",
    "register_chemical_gas_cloud",
    "chemical_grenade_impact",
)
PLAGUE_AND_SANITY_TRIGGERS = (
    sns_tactics_3_init_sanity,
    sns_tactics_3_sanity_and_holy_aura_tick,
)
