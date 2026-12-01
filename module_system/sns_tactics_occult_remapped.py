# -*- coding: utf-8 -*-
"""
Solid & Shade — Seven Configurable Occult & Steampunk Tactical Systems Facade
==============================================================================
Re-exports all 7 modular tactical systems from:
  - systems.occult.necromancy
  - systems.occult.blood_alchemy
  - systems.occult.plague
  - systems.military.k4_whalers
  - systems.military.k5_plague_order
  - systems.military.k6_veil
"""
from core.shared_constants import (
    slot_agent_cb_squad_id,
    slot_tactics_sanity,
    slot_tactics_flare,
    slot_tactics_overdrive,
    slot_tactics_regen_locked,
    slot_tactics_illuminated,
    slot_tactics_volley_boost,
    slot_tactics_volley_rank,
    slot_tactics_sanity_routed,
    slot_tactics_volley_state,
    slot_tactics_stealth_active,
    SLOT_FLARE_RING_CURSOR,
    SLOT_MSG_COOLDOWN_TIMER,
    SLOT_SMOKE_X,
    SLOT_SMOKE_Y,
    SLOT_SMOKE_Z,
    SLOT_SMOKE_TIMER,
    SLOT_FLARE_X_BASE,
    SLOT_FLARE_Y_BASE,
    SLOT_FLARE_Z_BASE,
    SLOT_FLARE_TIMER_BASE,
    SLOT_FLARE_PROP_BASE,
    SLOT_TEAM_HAD_ANCHOR_BASE,
    SLOT_TEAM_ALIVE_ANCHOR_BASE,
    SLOT_TEAM_ANCHOR_AGENT_BASE,
    SLOT_TEAM_RAISE_TROOP_BASE,
    SLOT_CORPSE_RING_CURSOR,
    SLOT_CORPSE_X_BASE,
    SLOT_CORPSE_Y_BASE,
    SLOT_CORPSE_Z_BASE,
    SLOT_CORPSE_USED_BASE,
    SLOT_CORPSE_TROOP_BASE,
    SLOT_CORPSE_SCHOOL_BASE,
    SLOT_CORPSE_KILLER_TEAM_BASE,
    SLOT_CORPSE_AGENT_BASE,
    SLOT_DREAD_SRC_BASE,
    SLOT_HOLY_SRC_BASE,
)
from systems.occult.necromancy import (
    SNS_CORPSE_VFX_TRADITIONAL,
    SNS_CORPSE_VFX_BURNED,
    SNS_CORPSE_VFX_PRESERVED,
    SNS_CORPSE_VFX_PUTRID,
    SNS_CORPSE_VFX_SHROUD,
    SNS_CORPSE_RISE_SOUND_1,
    SNS_CORPSE_RISE_SOUND_2,
    sns_tactics_2_record_corpse_on_death,
    sns_tactics_2_necro_raise_and_anchor_check,
)
from systems.occult.blood_alchemy import sns_tactics_4_5_on_agent_hit
from systems.occult.plague import (
    sns_tactics_3_init_sanity,
    sns_tactics_3_sanity_and_holy_aura_tick,
)
from systems.military.k4_whalers import (
    sns_tactics_1_init_fog_and_teams,
    sns_tactics_1_4_5_unified_1s_tick,
)
from systems.military.k5_plague_order import sns_tactics_6_staggered_volley_tick
from systems.military.k6_veil import (
    build_flare_or_smoke_item_trigger,
    build_flare_scene_prop_trigger,
)

SNS_OCCULT_TACTICAL_TRIGGERS = [
    sns_tactics_1_init_fog_and_teams,
    sns_tactics_1_4_5_unified_1s_tick,
    sns_tactics_2_record_corpse_on_death,
    sns_tactics_2_necro_raise_and_anchor_check,
    sns_tactics_3_init_sanity,
    sns_tactics_3_sanity_and_holy_aura_tick,
    sns_tactics_4_5_on_agent_hit,
    sns_tactics_6_staggered_volley_tick,
]
