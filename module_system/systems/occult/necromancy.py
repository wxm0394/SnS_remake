# -*- coding: utf-8 -*-
"""
SnS Occult System — K6 Necromancy, Regional Corpse Conversion & Anchor Backlash
===============================================================================
Exports K6 corpse conversion triggers (including the 5+ regional bandit corpse
mappings: Sea Raiders -> Putrid, Taiga -> Preserved, Steppe/Comanche/Desert -> Burned,
Forest/Mountain/Looters -> Traditional) and Master Necromancer Anchor decapitation backlash.
"""
from sns_tactics_occult_remapped import (
    SNS_CORPSE_VFX_TRADITIONAL,
    SNS_CORPSE_VFX_BURNED,
    SNS_CORPSE_VFX_PRESERVED,
    SNS_CORPSE_VFX_PUTRID,
    sns_tactics_2_record_corpse_on_death,
    sns_tactics_2_necro_raise_and_anchor_check,
)

NECROMANCY_SCRIPT_NAMES = ("create_fac_6_hero_party",)
NECROMANCY_TRIGGERS = (
    sns_tactics_2_record_corpse_on_death,
    sns_tactics_2_necro_raise_and_anchor_check,
)
