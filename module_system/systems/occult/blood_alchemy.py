# -*- coding: utf-8 -*-
"""
SnS Occult System — Blood Alchemy, Silver/Salt/Ghostwood & Regeneration Lock
============================================================================
"""
from sns_tactics_occult_remapped import sns_tactics_4_5_on_agent_hit

BLOOD_ALCHEMY_SCRIPT_NAMES = (
    "sns_mt_check_reagent_materials",
    "sns_mt_check_salt_present",
    "sns_mt_check_silver_present",
)
BLOOD_ALCHEMY_TRIGGERS = (sns_tactics_4_5_on_agent_hit,)
