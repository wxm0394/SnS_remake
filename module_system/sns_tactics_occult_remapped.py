# -*- coding: utf-8 -*-
"""
Solid & Shade — K6 Homeland Corpse-to-Undead Conversion (`sns_tactics_occult_remapped.py`)
==========================================================================================
Diagnostic Custom-Battle Edition:
- All 6 previous Gothic Occult Systems (System 1 Night Fog/Stealth/Flares, System 2B Anchor Decapitation
  Backlash/Team-4 Berserk, System 3 Sanity Drain/Routing, System 4 Steam Overdrive/Harpoon Pin,
  System 5 Silver Bonus/Slayer Swap, System 6 Staggered Ranged Volley & 1.5s Modifier Compositor)
  are COMMENTED OUT (`#`) to isolate and debug battlefield AI.
- ONLY the K6 Homeland-Specific Corpse-to-Undead Conversion is active in Custom Battle:
  * K1 Inquisition & K5 Academy corpses -> `trp_undead1` (普通亡魂)
  * K3 Western Cowboy Gang corpses      -> `trp_burned1` (焚化亡魂)
  * K2 Tsar White-Guard corpses         -> `trp_preserved1` (抗腐亡魂)
  * K4 Whaling Guild corpses            -> `trp_putrid1` (腐烂亡魂)
- Fixes the `SnS_remake` troop index range check (`trp_patchwork`..`trp_constable_hareck` instead of
  the inverted 1.011 `trp_hades..trp_swadian_recruit` check where `1273 > 35`).
"""

from header_common import *
from header_operations import *
from header_mission_templates import *
from header_triggers import *
from header_items import *
from module_constants import *
from formations_v5.formations_constants import (
    slot_agent_positioned,
    slot_agent_flee_chance,
    slot_agent_routed,
    slot_agent_is_running_away,
)
from ID_items import *
from ID_troops import *
from ID_particle_systems import *
from ID_sounds import *

# ==============================================================================
# [用户可替换槽位] K6 四大死灵步兵尸变粒子特效与恐怖音效槽位（找到心仪特效后直接改字符串即可）
# ==============================================================================
SNS_CORPSE_VFX_TRADITIONAL = "psys_torch_smoke"              # K1审判庭 / K5学院派 -> 普通亡魂 (trp_undead1)
SNS_CORPSE_VFX_BURNED      = "psys_torch_fire"               # K3牛仔帮 -> 焚化亡魂 (trp_burned1)
SNS_CORPSE_VFX_PRESERVED   = "psys_game_blood_2"             # K2沙皇白军 -> 抗腐亡魂 (trp_preserved1)
SNS_CORPSE_VFX_PUTRID      = "psys_game_blood"               # K4捕鲸工会 -> 腐烂亡魂 (trp_putrid1)
SNS_CORPSE_VFX_SHROUD      = "psys_torch_smoke"              # 尸变遮罩底烟（掩盖原尸体消失瞬间）
SNS_CORPSE_RISE_SOUND_1    = "snd_corporeal_male_grunt_long" # 亡灵尸变低沉恐怖嘶吼（替代升级锣声 snd_gong）
SNS_CORPSE_RISE_SOUND_2    = "snd_avfx_bone_crunch"          # 尸骸骨骼扭曲折断爬起声

# ------------------------------------------------------------------------------
# High-Range Array Slots on `trp_temp_array_a` (500..725, zero collision with native 0..250)
# ------------------------------------------------------------------------------
SLOT_MSG_COOLDOWN_TIMER             = 501  # Seconds remaining before next broadcast message
SLOT_TEAM_ANCHOR_AGENT_BASE         = 538  # 538..541 (agent_no of a living K6 anchor/conduit on team 0..3)

# 16-Corpse Ring Buffer (550..615, 660..723)
SLOT_CORPSE_RING_CURSOR             = 550
SLOT_CORPSE_X_BASE                  = 552  # 552..567
SLOT_CORPSE_Y_BASE                  = 568  # 568..583
SLOT_CORPSE_Z_BASE                  = 584  # 584..599
SLOT_CORPSE_USED_BASE               = 600  # 600..615
SLOT_CORPSE_TROOP_BASE              = 660  # 660..675 (Base Tier-1 undead troop_id by dead human's homeland)
SLOT_CORPSE_SCHOOL_BASE             = 676  # 676..691 (1=Traditional K1/K5, 2=Burned K3, 3=Preserved K2, 4=Putrid K4)
SLOT_CORPSE_KILLER_TEAM_BASE        = 692  # 692..707 (team_no of killer agent if killed by enemy team, else -1)
SLOT_CORPSE_AGENT_BASE              = 708  # 708..723 (original dead_agent ID so we can sink/fade out the corpse)


# ==============================================================================
# ACTIVE FEATURE: K6 Homeland-Specific Corpse-to-Undead Conversion (Base Tier-1 + Corpse Cleanup)
# ==============================================================================
sns_k6_corpse_conversion_init = (ti_before_mission_start, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 0),
    (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_RING_CURSOR, 0),
    (try_for_range, ":idx", 0, 16),
        (store_add, ":used_slot", SLOT_CORPSE_USED_BASE, ":idx"),
        (store_add, ":ag_slot", SLOT_CORPSE_AGENT_BASE, ":idx"),
        (troop_set_slot, "trp_temp_array_a", ":used_slot", 1),
        (troop_set_slot, "trp_temp_array_a", ":ag_slot", -1),
    (try_end),
])

sns_k6_record_corpse_on_death = (ti_on_agent_killed_or_wounded, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (store_trigger_param_1, ":dead_agent"),
    (store_trigger_param_2, ":killer_agent"),
    (agent_is_human, ":dead_agent"),
    (agent_get_troop_id, ":dead_troop", ":dead_agent"),
    (troop_get_type, ":skin_type", ":dead_troop"),
    # Strictly living human corpses only (skin_type 0=male, 1=female; exclude all undead/monster skins >= 2)
    (lt, ":skin_type", 2),
    (store_troop_faction, ":dead_fac", ":dead_troop"),
    (neq, ":dead_fac", "fac_kingdom_6"),
    # Proper SnS_remake troop range exclusion for K6 undead/constructs/bosses (1152..1217)
    (neg|is_between, ":dead_troop", "trp_patchwork", "trp_infected1walker"),
    (neq, ":dead_troop", "trp_hades"),
    (neq, ":dead_troop", "trp_kraken"),
    (neq, ":dead_troop", trp_necro_walker),
    (neq, ":dead_troop", trp_irongolembleak_walker),

    # Map dead human's faction / troop origin strictly to the 4 Base Tier-1 Undead Infantry Troops:
    # School 1 (K1 Inquisition & K5 Academy -> trp_undead1)
    # School 2 (K3 Cowboy Gang              -> trp_burned1)
    # School 3 (K2 Tsar White-Guard         -> trp_preserved1)
    # School 4 (K4 Whaling Guild            -> trp_putrid1)
    (assign, ":corpse_school", 1),
    (assign, ":target_undead_troop", trp_undead1),
    (try_begin),
        (this_or_next|eq, ":dead_fac", "fac_kingdom_3"),
        (this_or_next|is_between, ":dead_troop", "trp_khergit_tribesman", "trp_nord_recruit"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_3_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_3_pretender"),
        (is_between, ":dead_troop", "trp_knight_3_1", "trp_knight_4_1"),
        (assign, ":corpse_school", 2),
        (assign, ":target_undead_troop", trp_burned1),
    (else_try),
        (this_or_next|eq, ":dead_fac", "fac_kingdom_2"),
        (this_or_next|is_between, ":dead_troop", "trp_vaegir_recruit", "trp_khergit_tribesman"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_2_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_2_pretender"),
        (is_between, ":dead_troop", "trp_knight_2_1", "trp_knight_3_1"),
        (assign, ":corpse_school", 3),
        (assign, ":target_undead_troop", trp_preserved1),
    (else_try),
        (this_or_next|eq, ":dead_fac", "fac_kingdom_4"),
        (this_or_next|is_between, ":dead_troop", "trp_nord_recruit", "trp_rhodok_tribesman"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_4_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_4_pretender"),
        (is_between, ":dead_troop", "trp_knight_4_1", "trp_knight_5_1"),
        (assign, ":corpse_school", 4),
        (assign, ":target_undead_troop", trp_putrid1),
    (else_try),
        # K1 Inquisition & K5 Academy (plus neutral human mercenaries/bandits) -> Traditional Undead (trp_undead1)
        (assign, ":corpse_school", 1),
        (assign, ":target_undead_troop", trp_undead1),
    (try_end),

    (agent_get_position, pos1, ":dead_agent"),
    (position_get_x, ":cx", pos1),
    (position_get_y, ":cy", pos1),
    (position_get_z, ":cz", pos1),
    (assign, ":k_team", -1),
    (try_begin),
        (ge, ":killer_agent", 0),
        (agent_is_active, ":killer_agent"),
        (agent_get_team, ":k_team", ":killer_agent"),
    (try_end),

    (troop_get_slot, ":cursor", "trp_temp_array_a", SLOT_CORPSE_RING_CURSOR),
    (store_add, ":sx", SLOT_CORPSE_X_BASE, ":cursor"),
    (store_add, ":sy", SLOT_CORPSE_Y_BASE, ":cursor"),
    (store_add, ":sz", SLOT_CORPSE_Z_BASE, ":cursor"),
    (store_add, ":su", SLOT_CORPSE_USED_BASE, ":cursor"),
    (store_add, ":st", SLOT_CORPSE_TROOP_BASE, ":cursor"),
    (store_add, ":ss", SLOT_CORPSE_SCHOOL_BASE, ":cursor"),
    (store_add, ":sk", SLOT_CORPSE_KILLER_TEAM_BASE, ":cursor"),
    (store_add, ":sa", SLOT_CORPSE_AGENT_BASE, ":cursor"),
    (troop_set_slot, "trp_temp_array_a", ":sx", ":cx"),
    (troop_set_slot, "trp_temp_array_a", ":sy", ":cy"),
    (troop_set_slot, "trp_temp_array_a", ":sz", ":cz"),
    (troop_set_slot, "trp_temp_array_a", ":su", 0),
    (troop_set_slot, "trp_temp_array_a", ":st", ":target_undead_troop"),
    (troop_set_slot, "trp_temp_array_a", ":ss", ":corpse_school"),
    (troop_set_slot, "trp_temp_array_a", ":sk", ":k_team"),
    (troop_set_slot, "trp_temp_array_a", ":sa", ":dead_agent"),
    (val_add, ":cursor", 1),
    (val_mod, ":cursor", 16),
    (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_RING_CURSOR, ":cursor"),
])

sns_k6_corpse_raise_pulse = (2.5, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (assign, ":total_alive_agents", 0),

    # Decrement broadcast message cooldown
    (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
    (try_begin),
        (gt, ":msg_cd", 0),
        (val_sub, ":msg_cd", 1),
        (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, ":msg_cd"),
    (try_end),

    (try_for_range, ":t", 0, 4),
        (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":t"),
        (troop_set_slot, "trp_temp_array_a", ":ag", -1),
    (try_end),

    # Scan living agents to find any K6 Undead / Necromancer / K6 Lord conduit on Teams 0..3
    (try_for_agents, ":cur_agent"),
        (agent_is_alive, ":cur_agent"),
        (val_add, ":total_alive_agents", 1),
        (agent_is_human, ":cur_agent"),
        (agent_get_team, ":a_team", ":cur_agent"),
        (is_between, ":a_team", 0, 4),
        (agent_get_troop_id, ":troop_id", ":cur_agent"),
        (store_troop_faction, ":t_fac", ":troop_id"),

        (assign, ":is_k6_conduit", 0),
        (try_begin),
            (this_or_next|eq, ":t_fac", "fac_kingdom_6"),
            (this_or_next|eq, ":troop_id", "trp_kingdom_6_lord"),
            (this_or_next|eq, ":troop_id", "trp_kingdom_6_pretender"),
            (this_or_next|is_between, ":troop_id", "trp_knight_6_1", "trp_kingdom_1_pretender"),
            (this_or_next|eq, ":troop_id", "trp_acolyteleader"),
            (this_or_next|is_between, ":troop_id", trp_necromancerleader, "trp_constable_hareck"),
            (eq, ":troop_id", trp_hades),
            (assign, ":is_k6_conduit", 1),
        (try_end),

        (try_begin),
            (eq, ":is_k6_conduit", 1),
            (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":a_team"),
            (troop_get_slot, ":cur_anchor", "trp_temp_array_a", ":ag"),
            (try_begin),
                (lt, ":cur_anchor", 0),
                (troop_set_slot, "trp_temp_array_a", ":ag", ":cur_agent"),
            (try_end),
        (try_end),
    (try_end),

    # Convert fallen human corpses into Tier-1 Undead Infantry & clean up original corpse
    (try_begin),
        (lt, ":total_alive_agents", 350),
        (try_for_range, ":t", 0, 4),
            (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":t"),
            (troop_get_slot, ":anchor_agent", "trp_temp_array_a", ":ag"),
            (ge, ":anchor_agent", 0),
            (agent_is_alive, ":anchor_agent"),
            (agent_get_position, pos3, ":anchor_agent"),
            (assign, ":raised_one", 0),
            (try_for_range, ":idx", 0, 16),
                (eq, ":raised_one", 0),
                (store_add, ":su", SLOT_CORPSE_USED_BASE, ":idx"),
                (troop_slot_eq, "trp_temp_array_a", ":su", 0),
                (store_add, ":sx", SLOT_CORPSE_X_BASE, ":idx"),
                (store_add, ":sy", SLOT_CORPSE_Y_BASE, ":idx"),
                (store_add, ":sz", SLOT_CORPSE_Z_BASE, ":idx"),
                (store_add, ":st", SLOT_CORPSE_TROOP_BASE, ":idx"),
                (store_add, ":ss", SLOT_CORPSE_SCHOOL_BASE, ":idx"),
                (store_add, ":sk", SLOT_CORPSE_KILLER_TEAM_BASE, ":idx"),
                (store_add, ":sa_dead", SLOT_CORPSE_AGENT_BASE, ":idx"),
                (troop_get_slot, ":cx", "trp_temp_array_a", ":sx"),
                (troop_get_slot, ":cy", "trp_temp_array_a", ":sy"),
                (troop_get_slot, ":cz", "trp_temp_array_a", ":sz"),
                (troop_get_slot, ":raise_troop", "trp_temp_array_a", ":st"),
                (troop_get_slot, ":corpse_school", "trp_temp_array_a", ":ss"),
                (troop_get_slot, ":k_team", "trp_temp_array_a", ":sk"),
                (troop_get_slot, ":dead_agent_id", "trp_temp_array_a", ":sa_dead"),
                (try_begin),
                    (le, ":raise_troop", 0),
                    (assign, ":raise_troop", trp_undead1),
                (try_end),
                (init_position, pos2),
                (position_set_x, pos2, ":cx"),
                (position_set_y, pos2, ":cy"),
                (position_set_z, pos2, ":cz"),
                (get_sq_distance_between_positions, ":sq_d", pos3, pos2),
                # Convert if killed directly by this K6 team OR within 55m of this K6 team's conduit
                (this_or_next|eq, ":k_team", ":t"),
                (lt, ":sq_d", 30250000),
                (troop_set_slot, "trp_temp_array_a", ":su", 1),
                (troop_set_slot, "trp_temp_array_a", ":sa_dead", -1),

                # 1. Clean up original corpse on the ground (sink to z=-10000 + fade out)
                (try_begin),
                    (ge, ":dead_agent_id", 0),
                    (agent_is_active, ":dead_agent_id"),
                    (init_position, pos12),
                    (position_set_x, pos12, ":cx"),
                    (position_set_y, pos12, ":cy"),
                    (position_set_z, pos12, -10000),
                    (agent_set_position, ":dead_agent_id", pos12),
                    (agent_fade_out, ":dead_agent_id"),
                (try_end),

                (position_set_z_to_ground_level, pos2),

                # 2. Trigger configurable school particle VFX slots (SNS_CORPSE_VFX_*)
                (particle_system_burst, SNS_CORPSE_VFX_SHROUD, pos2, 35),
                (try_begin),
                    (eq, ":corpse_school", 2),  # K3 Cowboy -> Burned Undead (trp_burned1)
                    (particle_system_burst, SNS_CORPSE_VFX_BURNED, pos2, 35),
                (else_try),
                    (eq, ":corpse_school", 3),  # K2 White-Guard -> Preserved Undead (trp_preserved1)
                    (particle_system_burst, SNS_CORPSE_VFX_PRESERVED, pos2, 35),
                (else_try),
                    (eq, ":corpse_school", 4),  # K4 Whaling Guild -> Putrid Undead (trp_putrid1)
                    (particle_system_burst, SNS_CORPSE_VFX_PUTRID, pos2, 35),
                (else_try),
                    # K1 Inquisition / K5 Academy -> Traditional Undead (trp_undead1)
                    (particle_system_burst, SNS_CORPSE_VFX_TRADITIONAL, pos2, 35),
                (try_end),

                # 3. Spawn converted Tier-1 Undead Soldier & initialize clean fearless charge state
                (set_spawn_position, pos2),
                (spawn_agent, ":raise_troop"),
                (assign, ":new_undead", reg0),
                (agent_set_team, ":new_undead", ":t"),
                (agent_set_division, ":new_undead", grc_infantry),
                (agent_set_slot, ":new_undead", slot_agent_positioned, 0),
                (agent_set_slot, ":new_undead", slot_agent_flee_chance, -100),
                (agent_set_slot, ":new_undead", slot_agent_routed, 0),
                (agent_set_slot, ":new_undead", slot_agent_is_running_away, 0),
                (agent_stop_running_away, ":new_undead"),
                (agent_clear_scripted_mode, ":new_undead"),
                (agent_force_rethink, ":new_undead"),
                (play_sound_at_position, SNS_CORPSE_RISE_SOUND_1, pos2),
                (play_sound_at_position, SNS_CORPSE_RISE_SOUND_2, pos2),
                (assign, ":raised_one", 1),

                (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
                (try_begin),
                    (le, ":msg_cd", 0),
                    (str_store_troop_name, s1, ":raise_troop"),
                    (try_begin),
                        (eq, ":corpse_school", 2),
                        (display_message, "@【焦尸复苏】战死的西部牛仔尸骸燃起冥火，转化为【{s1}】加入亡灵军团！", 0xFFFF8844),
                    (else_try),
                        (eq, ":corpse_school", 3),
                        (display_message, "@【防腐尸变】战死的沙皇白军尸骸血管凝固暴起，转化为【{s1}】加入亡灵军团！", 0xFFCC66FF),
                    (else_try),
                        (eq, ":corpse_school", 4),
                        (display_message, "@【尸毒畸变】战死的捕鲸工会水手尸骸肿胀爆裂，转化为【{s1}】加入亡灵军团！", 0xFF88DD66),
                    (else_try),
                        (display_message, "@【死灵转化】战死的审判庭/学院派士兵尸骸抽搐站起，转化为【{s1}】加入亡灵军团！", 0xFF88CCFF),
                    (try_end),
                    (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 2),
                (try_end),
            (try_end),
        (try_end),
    (try_end),
])


# ==============================================================================
# [FROZEN / COMMENTED OUT] PREVIOUS 6 GOTHIC OCCULT SYSTEMS
# (System 1 Night Fog/Stealth/Flares, System 2B Anchor Decapitation Backlash,
#  System 3 Sanity Drain/Routing, System 4 Steam Overdrive/Harpoon Pin,
#  System 5 Silver Bonus/Slayer Swap, System 6 Staggered Ranged Volley)
# ==============================================================================
# def build_flare_or_smoke_item_trigger(is_flare: int = 1, flare_prop_id: str = "spr_brazier_with_fire"):
#     pass
#
# def build_flare_scene_prop_trigger():
#     pass
#
# sns_tactics_1_4_5_unified_1s_tick = ...
# sns_tactics_3_init_sanity = ...
# sns_tactics_3_sanity_and_holy_aura_tick = ...
# sns_tactics_4_5_on_agent_hit = ...
# sns_tactics_6_staggered_volley_tick = ...

SNS_OCCULT_TACTICAL_TRIGGERS = [
    sns_k6_corpse_conversion_init,
    sns_k6_record_corpse_on_death,
    sns_k6_corpse_raise_pulse,
    # sns_tactics_1_init_fog_and_teams,
    # sns_tactics_1_4_5_unified_1s_tick,
    # sns_tactics_3_init_sanity,
    # sns_tactics_3_sanity_and_holy_aura_tick,
    # sns_tactics_4_5_on_agent_hit,
    # sns_tactics_6_staggered_volley_tick,
]
