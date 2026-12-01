# -*- coding: utf-8 -*-
"""
SnS_remake Subsystem 1: Necromancy, Regional Corpse Conversion & Anchor Backlash Package
========================================================================================
Exposes the complete Necromancy subsystem (`mission_templates`, `scripts`, `triggers`, `dialogs`)
to the Warband compiler and `assembly/compile_modules.py`.
"""

from systems.occult.necromancy.mission_templates import (
    SNS_CORPSE_VFX_TRADITIONAL,
    SNS_CORPSE_VFX_BURNED,
    SNS_CORPSE_VFX_PRESERVED,
    SNS_CORPSE_VFX_PUTRID,
    SNS_CORPSE_VFX_SHROUD,
    SNS_CORPSE_RISE_SOUND_1,
    SNS_CORPSE_RISE_SOUND_2,
    NECROMANCY_CORPSE_SCHOOLS,
    NECROMANCY_MISSION_TEMPLATE_TRIGGERS,
    sns_tactics_2_record_corpse_on_death,
    sns_tactics_2_necro_raise_and_anchor_check,
    get_mission_template_triggers,
)
from systems.occult.necromancy.scripts import NECROMANCY_SCRIPTS, get_scripts
from systems.occult.necromancy.triggers import NECROMANCY_TRIGGERS, get_triggers
from systems.occult.necromancy.dialogs import NECROMANCY_DIALOGS, get_dialogs

__all__ = [
    "SNS_CORPSE_VFX_TRADITIONAL",
    "SNS_CORPSE_VFX_BURNED",
    "SNS_CORPSE_VFX_PRESERVED",
    "SNS_CORPSE_VFX_PUTRID",
    "SNS_CORPSE_VFX_SHROUD",
    "SNS_CORPSE_RISE_SOUND_1",
    "SNS_CORPSE_RISE_SOUND_2",
    "NECROMANCY_CORPSE_SCHOOLS",
    "NECROMANCY_MISSION_TEMPLATE_TRIGGERS",
    "sns_tactics_2_record_corpse_on_death",
    "sns_tactics_2_necro_raise_and_anchor_check",
    "get_mission_template_triggers",
    "NECROMANCY_SCRIPTS",
    "get_scripts",
    "NECROMANCY_TRIGGERS",
    "get_triggers",
    "NECROMANCY_DIALOGS",
    "get_dialogs",
]
