# -*- coding: utf-8 -*-
"""
SnS_remake Centralized Global Variable Declarations & Default Values
====================================================================
Tracks custom battle switches, occult system toggles, morale states,
and atmospheric weather controls.
"""

SNS_CORE_GLOBALS = {
    # Custom Battle 7 Occult System Toggles
    "$g_cb_enable_troop_tableau": 0,
    "$g_cb_sys1_night_stealth": 1,
    "$g_cb_sys2_corpse_mode": 2,
    "$g_cb_sys3_anchor_backlash": 0,
    "$g_cb_sys4_sanity_aura": 1,
    "$g_cb_sys5_steam_harpoon": 1,
    "$g_cb_sys6_silver_slayer": 1,
    "$g_cb_sys7_ranged_volley": 1,
    # Morale, Time, Fog, Weather & Siege Role
    "$g_cb_morale_mode": 0,
    "$g_cb_time_mode": 0,
    "$g_cb_fog_mode": 0,
    "$g_cb_weather_mode": 0,
    "$g_cb_siege_attacker": 1,
    "$g_cb_ally_team": 0,
    "$g_cb_enemy_team": 1,
    "$g_cb_spawn_budget_used": 0,
    # TLD Morale & Cohesion Globals
    "$tld_option_morale": 1,
    "$allies_coh": 100,
    "$enemies_coh": 100,
    "$allies_coh_modifier": 50,
    "$enemies_coh_modifier": 50,
    "$undead_overlord_in_battle": 0,
    "$undead_overlord_team": -1,
    # Chemical Gas & AVFX Globals
    "$g_gas_cloud_active_until": 0,
    "$g_avfx_decap_count": 0,
    "$g_avfx_deathcam_state": 0,
}
