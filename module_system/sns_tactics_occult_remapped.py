# -*- coding: utf-8 -*-
"""
Solid & Shade — Seven Configurable Occult & Steampunk Tactical Systems (`sns_tactics_occult_remapped.py`)
==========================================================================================================
Custom-Battle Sandbox Edition (1000-Agent Performance Optimized + Individual System Switches):
- Strictly mounted ONLY on Custom Battle templates (`test_battle_01`, `quick_battle_*`, `custom_battle*`);
  Single-Player Campaign templates remain 100% untouched.
- Individual Custom Battle System Toggles:
  1. `$g_cb_sys1_night_stealth`   (0=Off, 1=On): Night Shadow Stealth, Black-Powder Smoke & 4-Flare Reveal
  2. `$g_cb_sys2_corpse_mode`     (0=Off, 1=Small[1/wave,25m,180cap], 2=Med[2/wave,55m,320cap], 3=Large[5/wave,all,450cap]):
     K6 Homeland-Specific Corpse-to-Undead Conversion (Base Tier-1 Undead Infantry + Corpse Cleanup)
     * K1 Inquisition & K5 Academy corpses -> `trp_undead1` (普通亡魂)
     * K3 Western Cowboy Gang corpses      -> `trp_burned1` (焚化亡魂)
     * K2 Tsar White-Guard corpses         -> `trp_preserved1` (抗腐亡魂)
     * K4 Whaling Guild corpses            -> `trp_putrid1` (腐烂亡魂)
  3. `$g_cb_sys3_anchor_backlash` (0=Off, 1=On): Necromancer Anchor Decapitation Backlash (safe HP/speed backlash, no Team-4 switch)
  4. `$g_cb_sys4_sanity_aura`     (0=Off, 1=On): Dread Sanity Drain & Holy Sanctuary Aura (strictly excludes K6 undead & same-team dread)
  5. `$g_cb_sys5_steam_harpoon`   (0=Off, 1=On): Steam/Blood Engine Overdrive Cycle & Whaler Harpoon Pinning
  6. `$g_cb_sys6_silver_slayer`   (0=Off, 1=On): Silver/Ghostwood Weakness, Regen Lock & Slayer Silver Bowie Auto-Swap
  7. `$g_cb_sys7_ranged_volley`   (0=Off, 1=On): Ranged Odd/Even Rank Staggered Volley & <7m Melee Anti-Charge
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

if "store_trigger_param_3" not in globals():
    store_trigger_param_3 = 2073
if store_trigger_param_3 not in lhs_operations:
    lhs_operations.append(store_trigger_param_3)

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
# Dedicated Agent Slots (89..99, zero collision with native 0..25 or formations 26..85)
# ------------------------------------------------------------------------------
slot_agent_cb_squad_id            = 89  # 0=Player, 1=A1, 2=A2, 3=A3, 4=AllyConvertedUndead, 5=E1, 6=E2, 7=E3, 8=EnemyConvertedUndead
slot_tactics_sanity               = 90  # 0..100 (100 = calm, <40 = trembling aim, <15 = panic rout)
slot_tactics_flare                = 91  # Seconds remaining of harpoon / electro-net immobilization
slot_tactics_overdrive            = 92  # 0 = ready, >0 = overdrive active, <0 = steam venting cooldown
slot_tactics_regen_locked         = 93  # 1 = regeneration locked by silver / fire wound
slot_tactics_illuminated          = 94  # 1 = exposed by flare light or <8m from player
slot_tactics_volley_boost         = 95  # 1 = inside dense black-powder smoke cloud
slot_tactics_volley_rank          = 96  # 0 = front rank, 1 = rear rank (odd/even staggered fire)
slot_tactics_sanity_routed        = 97  # 1 = currently fleeing specifically due to Sanity collapse
slot_tactics_volley_state         = 98  # 0 = normal, 1 = active volley boost, -1 = staggered reload hold
slot_tactics_stealth_active       = 99  # 1 = night shadow stealth active

# ------------------------------------------------------------------------------
# High-Range Array Slots on `trp_temp_array_a` (500..780)
# ------------------------------------------------------------------------------
SLOT_FLARE_RING_CURSOR              = 500  # 0..3 (4 concurrent flares supported)
SLOT_MSG_COOLDOWN_TIMER             = 501  # Seconds remaining before next tactical broadcast message
SLOT_SMOKE_X                        = 505
SLOT_SMOKE_Y                        = 506
SLOT_SMOKE_Z                        = 507
SLOT_SMOKE_TIMER                    = 508

# 4-Flare Ring Buffer: index i in 0..3
SLOT_FLARE_X_BASE                   = 510  # 510..513
SLOT_FLARE_Y_BASE                   = 514  # 514..517
SLOT_FLARE_Z_BASE                   = 518  # 518..521
SLOT_FLARE_TIMER_BASE               = 522  # 522..525
SLOT_FLARE_PROP_BASE                = 526  # 526..529

# Per-Team Necromancer Anchor Tracking (Teams 0..3)
SLOT_TEAM_HAD_ANCHOR_BASE           = 530  # 530..533 (1 if team ever fielded a Master Necromancer Anchor)
SLOT_TEAM_ALIVE_ANCHOR_BASE         = 534  # 534..537 (count of currently living Master Anchors on team)
SLOT_TEAM_ANCHOR_AGENT_BASE         = 538  # 538..541 (agent_no of a living K6 conduit/anchor for distance check)
SLOT_TEAM_RAISE_TROOP_BASE          = 542  # 542..545 (1 if team has any K6 undead/necromancer presence)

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

# O(N * K) Aura Buffers (620..643)
SLOT_DREAD_SRC_BASE                 = 620  # 620..631 (up to 12 Dread source agent IDs)
SLOT_HOLY_SRC_BASE                  = 632  # 632..643 (up to 12 Holy Sanctuary source agent IDs)


# ==============================================================================
# SYSTEM 1 HELPERS: Flare & Smoke Projectile / Scene Prop Triggers
# ==============================================================================
def build_flare_or_smoke_item_trigger(is_flare: int = 1, flare_prop_id: str = "spr_brazier_with_fire"):
    if is_flare:
        return (ti_on_missile_hit, [
            (eq, "$g_is_quick_battle", 1),
            (eq, "$g_cb_sys1_night_stealth", 1),
            (set_fixed_point_multiplier, 100),
            (particle_system_burst, "psys_torch_fire", pos1, 35),
            (set_spawn_position, pos1),
            (spawn_scene_prop, flare_prop_id, 0),
            (assign, ":spawned_prop_id", reg0),
            (position_get_x, ":fx", pos1),
            (position_get_y, ":fy", pos1),
            (position_get_z, ":fz", pos1),
            (troop_get_slot, ":f_cur", "trp_temp_array_a", SLOT_FLARE_RING_CURSOR),
            (store_add, ":s_old_prop", SLOT_FLARE_PROP_BASE, ":f_cur"),
            (troop_get_slot, ":old_prop_id", "trp_temp_array_a", ":s_old_prop"),
            (try_begin),
                (ge, ":old_prop_id", 0),
                (init_position, pos12),
                (position_set_z, pos12, -10000),
                (prop_instance_set_position, ":old_prop_id", pos12),
            (try_end),
            (store_add, ":sx", SLOT_FLARE_X_BASE, ":f_cur"),
            (store_add, ":sy", SLOT_FLARE_Y_BASE, ":f_cur"),
            (store_add, ":sz", SLOT_FLARE_Z_BASE, ":f_cur"),
            (store_add, ":st", SLOT_FLARE_TIMER_BASE, ":f_cur"),
            (troop_set_slot, "trp_temp_array_a", ":sx", ":fx"),
            (troop_set_slot, "trp_temp_array_a", ":sy", ":fy"),
            (troop_set_slot, "trp_temp_array_a", ":sz", ":fz"),
            (troop_set_slot, "trp_temp_array_a", ":st", 25),
            (troop_set_slot, "trp_temp_array_a", ":s_old_prop", ":spawned_prop_id"),
            (val_add, ":f_cur", 1),
            (val_mod, ":f_cur", 4),
            (troop_set_slot, "trp_temp_array_a", SLOT_FLARE_RING_CURSOR, ":f_cur"),
            (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
            (try_begin),
                (le, ":msg_cd", 0),
                (display_message, "@【照明弹引燃】18米半径内夜行暗影潜行者已暴露显形！", 0xFFFFCC66),
                (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 6),
            (try_end),
        ])
    return (ti_on_missile_hit, [
        (eq, "$g_is_quick_battle", 1),
        (eq, "$g_cb_sys1_night_stealth", 1),
        (set_fixed_point_multiplier, 100),
        (particle_system_burst, "psys_pistol_smoke", pos1, 60),
        (position_get_x, ":sx", pos1),
        (position_get_y, ":sy", pos1),
        (position_get_z, ":sz", pos1),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_X, ":sx"),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_Y, ":sy"),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_Z, ":sz"),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_TIMER, 15),
    ])


def build_flare_scene_prop_trigger():
    return (ti_on_init_scene_prop, [
        (set_current_color, 255, 195, 110),
        (add_point_light, 15, 30),
    ])


# ==============================================================================
# MISSION INIT: Reset Buffers & Per-Squad Spawn Quotas
# ==============================================================================
sns_tactics_1_init_fog_and_teams = (ti_before_mission_start, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (troop_set_slot, "trp_temp_array_a", SLOT_FLARE_RING_CURSOR, 0),
    (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 0),
    (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_TIMER, 0),
    (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_RING_CURSOR, 0),
    (try_for_range, ":i", 0, 4),
        (store_add, ":st", SLOT_FLARE_TIMER_BASE, ":i"),
        (store_add, ":sp", SLOT_FLARE_PROP_BASE, ":i"),
        (store_add, ":sh", SLOT_TEAM_HAD_ANCHOR_BASE, ":i"),
        (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":i"),
        (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":i"),
        (store_add, ":rt", SLOT_TEAM_RAISE_TROOP_BASE, ":i"),
        (troop_set_slot, "trp_temp_array_a", ":st", 0),
        (troop_set_slot, "trp_temp_array_a", ":sp", -1),
        (troop_set_slot, "trp_temp_array_a", ":sh", 0),
        (troop_set_slot, "trp_temp_array_a", ":sa", 0),
        (troop_set_slot, "trp_temp_array_a", ":ag", -1),
        (troop_set_slot, "trp_temp_array_a", ":rt", 0),
    (try_end),
    (try_for_range, ":idx", 0, 16),
        (store_add, ":used_slot", SLOT_CORPSE_USED_BASE, ":idx"),
        (store_add, ":ag_slot", SLOT_CORPSE_AGENT_BASE, ":idx"),
        (troop_set_slot, "trp_temp_array_a", ":used_slot", 1),
        (troop_set_slot, "trp_temp_array_a", ":ag_slot", -1),
    (try_end),
    # Initialize per-squad spawn quota counters for exact Per-Squad Scoreboard attribution
    (assign, "$g_cb_rem_player", 1),
    (assign, "$g_cb_rem_a1", "$g_test_battle_ally_count_1"),
    (assign, "$g_cb_rem_a2", "$g_test_battle_ally_count_2"),
    (assign, "$g_cb_rem_a3", "$g_test_battle_ally_count_3"),
    (assign, "$g_cb_rem_e1", "$g_test_battle_enemy_count_1"),
    (assign, "$g_cb_rem_e2", "$g_test_battle_enemy_count_2"),
    (assign, "$g_cb_rem_e3", "$g_test_battle_enemy_count_3"),
])


# ==============================================================================
# AGENT SPAWN INIT: Tag Exact Squad ID (0..8) & Initialize Tactical Slots
# ==============================================================================
sns_tactics_3_init_sanity = (ti_on_agent_spawn, 0, 0, [], [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_set_slot, ":agent_no", slot_tactics_sanity, 100),
    (agent_set_slot, ":agent_no", slot_tactics_flare, 0),
    (agent_set_slot, ":agent_no", slot_tactics_overdrive, 0),
    (agent_set_slot, ":agent_no", slot_tactics_regen_locked, 0),
    (agent_set_slot, ":agent_no", slot_tactics_illuminated, 0),
    (agent_set_slot, ":agent_no", slot_tactics_volley_boost, 0),
    (agent_set_slot, ":agent_no", slot_tactics_sanity_routed, 0),
    (agent_set_slot, ":agent_no", slot_tactics_volley_state, 0),
    (agent_set_slot, ":agent_no", slot_tactics_stealth_active, 0),
    (store_mod, ":rank_parity", ":agent_no", 2),
    (agent_set_slot, ":agent_no", slot_tactics_volley_rank, ":rank_parity"),

    # Tag exact Custom Battle Squad ID (0=Player, 1=A1, 2=A2, 3=A3, 4=AllyConverted, 5=E1, 6=E2, 7=E3, 8=EnemyConverted)
    (agent_get_troop_id, ":tid", ":agent_no"),
    (agent_get_team, ":tm", ":agent_no"),
    (get_player_agent_no, ":p_agent"),
    (try_begin),
        (this_or_next|eq, ":agent_no", ":p_agent"),
        (eq, ":tm", 2),
        (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 0),
        (assign, "$g_cb_rem_player", 0),
    (else_try),
        (eq, ":tm", "$g_cb_ally_team"),
        (try_begin),
            (gt, "$g_cb_rem_player", 0),
            (eq, ":tid", "$g_custom_battle_troop_1"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 0),
            (assign, "$g_cb_rem_player", 0),
        (else_try),
            (gt, "$g_cb_rem_a1", 0),
            (eq, ":tid", "$g_test_battle_ally_troop_1"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 1),
            (val_sub, "$g_cb_rem_a1", 1),
        (else_try),
            (gt, "$g_cb_rem_a2", 0),
            (eq, ":tid", "$g_test_battle_ally_troop_2"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 2),
            (val_sub, "$g_cb_rem_a2", 1),
        (else_try),
            (gt, "$g_cb_rem_a3", 0),
            (eq, ":tid", "$g_test_battle_ally_troop_3"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 3),
            (val_sub, "$g_cb_rem_a3", 1),
        (else_try),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 4),
        (try_end),
    (else_try),
        (try_begin),
            (gt, "$g_cb_rem_e1", 0),
            (eq, ":tid", "$g_test_battle_enemy_troop_1"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 5),
            (val_sub, "$g_cb_rem_e1", 1),
        (else_try),
            (gt, "$g_cb_rem_e2", 0),
            (eq, ":tid", "$g_test_battle_enemy_troop_2"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 6),
            (val_sub, "$g_cb_rem_e2", 1),
        (else_try),
            (gt, "$g_cb_rem_e3", 0),
            (eq, ":tid", "$g_test_battle_enemy_troop_3"),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 7),
            (val_sub, "$g_cb_rem_e3", 1),
        (else_try),
            (agent_set_slot, ":agent_no", slot_agent_cb_squad_id, 8),
        (try_end),
    (try_end),
])


# ==============================================================================
# UNIFIED 1.5s TICK (Systems 1, 5, 6 + Dirty-Checked Modifier Compositor)
# ==============================================================================
sns_tactics_1_4_5_unified_1s_tick = (1.5, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (get_player_agent_no, ":player_agent"),

    # Decrement broadcast message cooldown
    (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
    (try_begin),
        (gt, ":msg_cd", 0),
        (val_sub, ":msg_cd", 1),
        (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, ":msg_cd"),
    (try_end),

    # Update 4-slot flare ring buffer & clean up expired scene props
    (assign, ":any_flare_active", 0),
    (try_for_range, ":i", 0, 4),
        (store_add, ":st", SLOT_FLARE_TIMER_BASE, ":i"),
        (troop_get_slot, ":ft", "trp_temp_array_a", ":st"),
        (try_begin),
            (gt, ":ft", 0),
            (val_sub, ":ft", 1),
            (troop_set_slot, "trp_temp_array_a", ":st", ":ft"),
            (try_begin),
                (eq, ":ft", 0),
                (store_add, ":sp", SLOT_FLARE_PROP_BASE, ":i"),
                (troop_get_slot, ":prop_id", "trp_temp_array_a", ":sp"),
                (try_begin),
                    (ge, ":prop_id", 0),
                    (init_position, pos12),
                    (position_set_z, pos12, -10000),
                    (prop_instance_set_position, ":prop_id", pos12),
                    (troop_set_slot, "trp_temp_array_a", ":sp", -1),
                (try_end),
            (else_try),
                (assign, ":any_flare_active", 1),
            (try_end),
        (try_end),
    (try_end),

    # Update smoke cloud timer
    (troop_get_slot, ":smoke_timer", "trp_temp_array_a", SLOT_SMOKE_TIMER),
    (try_begin),
        (gt, ":smoke_timer", 0),
        (val_sub, ":smoke_timer", 1),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_TIMER, ":smoke_timer"),
        (troop_get_slot, ":sx", "trp_temp_array_a", SLOT_SMOKE_X),
        (troop_get_slot, ":sy", "trp_temp_array_a", SLOT_SMOKE_Y),
        (troop_get_slot, ":sz", "trp_temp_array_a", SLOT_SMOKE_Z),
        (init_position, pos11),
        (position_set_x, pos11, ":sx"),
        (position_set_y, pos11, ":sy"),
        (position_set_z, pos11, ":sz"),
        (particle_system_burst, "psys_pistol_smoke", pos11, 35),
    (try_end),

    (try_begin),
        (ge, ":player_agent", 0),
        (agent_is_alive, ":player_agent"),
        (agent_get_position, pos13, ":player_agent"),
    (try_end),

    (try_for_agents, ":cur_agent"),
        (agent_is_alive, ":cur_agent"),
        (agent_is_human, ":cur_agent"),
        (agent_get_troop_id, ":troop_id", ":cur_agent"),

        # ------------------------------------------------------------------
        # SYSTEM 1 ($g_cb_sys1_night_stealth): Shadow Night Stealth & Smoke
        # ------------------------------------------------------------------
        (try_begin),
            (this_or_next|eq, ":troop_id", trp_brollachan),
            (this_or_next|eq, ":troop_id", trp_homunculus),
            (this_or_next|eq, ":troop_id", trp_shadowwarrior),
            (this_or_next|eq, ":troop_id", trp_grue),
            (eq, ":troop_id", trp_vampire),
            (try_begin),
                (eq, "$g_cb_sys1_night_stealth", 1),
                (agent_get_position, pos1, ":cur_agent"),
                (assign, ":revealed", 0),
                (try_begin),
                    (ge, ":player_agent", 0),
                    (agent_is_alive, ":player_agent"),
                    (neq, ":cur_agent", ":player_agent"),
                    (get_sq_distance_between_positions, ":sq_p", pos1, pos13),
                    (lt, ":sq_p", 640000),
                    (assign, ":revealed", 1),
                (try_end),
                (try_begin),
                    (eq, ":revealed", 0),
                    (eq, ":any_flare_active", 1),
                    (try_for_range, ":i", 0, 4),
                        (eq, ":revealed", 0),
                        (store_add, ":st", SLOT_FLARE_TIMER_BASE, ":i"),
                        (troop_slot_ge, "trp_temp_array_a", ":st", 1),
                        (store_add, ":fx_s", SLOT_FLARE_X_BASE, ":i"),
                        (store_add, ":fy_s", SLOT_FLARE_Y_BASE, ":i"),
                        (store_add, ":fz_s", SLOT_FLARE_Z_BASE, ":i"),
                        (troop_get_slot, ":fx", "trp_temp_array_a", ":fx_s"),
                        (troop_get_slot, ":fy", "trp_temp_array_a", ":fy_s"),
                        (troop_get_slot, ":fz", "trp_temp_array_a", ":fz_s"),
                        (init_position, pos10),
                        (position_set_x, pos10, ":fx"),
                        (position_set_y, pos10, ":fy"),
                        (position_set_z, pos10, ":fz"),
                        (get_sq_distance_between_positions, ":sq_f", pos1, pos10),
                        (lt, ":sq_f", 3240000),
                        (assign, ":revealed", 1),
                    (try_end),
                (try_end),

                (try_begin),
                    (eq, ":revealed", 1),
                    (agent_set_visibility, ":cur_agent", 1),
                    (agent_set_slot, ":cur_agent", slot_tactics_illuminated, 1),
                    (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 1),
                (else_try),
                    (this_or_next|is_currently_night),
                    (ge, "$g_cb_time_mode", 2),
                    (agent_set_visibility, ":cur_agent", 0),
                    (particle_system_burst, "psys_torch_smoke", pos1, 2),
                    (agent_set_slot, ":cur_agent", slot_tactics_illuminated, 0),
                    (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 1),
                (else_try),
                    (agent_set_visibility, ":cur_agent", 1),
                    (agent_set_slot, ":cur_agent", slot_tactics_illuminated, 0),
                    (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 0),
                (try_end),
            (else_try),
                (agent_set_visibility, ":cur_agent", 1),
                (agent_set_slot, ":cur_agent", slot_tactics_illuminated, 0),
                (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 0),
            (try_end),
        (try_end),

        (try_begin),
            (eq, "$g_cb_sys1_night_stealth", 1),
            (gt, ":smoke_timer", 0),
            (agent_get_position, pos1, ":cur_agent"),
            (get_sq_distance_between_positions, ":sq_smoke", pos1, pos11),
            (lt, ":sq_smoke", 1440000),
            (agent_set_slot, ":cur_agent", slot_tactics_volley_boost, 1),
        (else_try),
            (agent_set_slot, ":cur_agent", slot_tactics_volley_boost, 0),
        (try_end),

        # ------------------------------------------------------------------
        # SYSTEM 5 ($g_cb_sys5_steam_harpoon): Harpoon Pin & Steam Overdrive
        # ------------------------------------------------------------------
        (agent_get_slot, ":pin_timer", ":cur_agent", slot_tactics_flare),
        (try_begin),
            (gt, ":pin_timer", 0),
            (val_sub, ":pin_timer", 1),
            (agent_set_slot, ":cur_agent", slot_tactics_flare, ":pin_timer"),
        (try_end),

        (try_begin),
            (eq, "$g_cb_sys5_steam_harpoon", 1),
            (this_or_next|eq, ":troop_id", trp_bloodengine),
            (this_or_next|eq, ":troop_id", trp_sludgeengine),
            (eq, ":troop_id", trp_irongolem),
            (agent_get_slot, ":od_state", ":cur_agent", slot_tactics_overdrive),
            (try_begin),
                (eq, ":od_state", 0),
                (agent_set_damage_modifier, ":cur_agent", 140),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, 5),
            (else_try),
                (gt, ":od_state", 1),
                (val_sub, ":od_state", 1),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, ":od_state"),
            (else_try),
                (eq, ":od_state", 1),
                (agent_set_damage_modifier, ":cur_agent", 80),
                (agent_get_position, pos1, ":cur_agent"),
                (particle_system_burst, "psys_pistol_smoke", pos1, 50),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, -4),
            (else_try),
                (lt, ":od_state", 0),
                (val_add, ":od_state", 1),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, ":od_state"),
            (try_end),
        (try_end),

        # ------------------------------------------------------------------
        # SYSTEM 6 ($g_cb_sys6_silver_slayer): Monster Regen & Slayer Bowie Swap
        # ------------------------------------------------------------------
        (try_begin),
            (eq, "$g_cb_sys6_silver_slayer", 1),
            (this_or_next|eq, ":troop_id", trp_vampire),
            (this_or_next|eq, ":troop_id", trp_werewolf),
            (eq, ":troop_id", trp_abomination),
            (agent_slot_eq, ":cur_agent", slot_tactics_regen_locked, 0),
            (store_agent_hit_points, ":hp", ":cur_agent", 0),
            (lt, ":hp", 100),
            (val_add, ":hp", 3),
            (val_min, ":hp", 100),
            (agent_set_hit_points, ":cur_agent", ":hp", 0),
        (try_end),

        (try_begin),
            (eq, "$g_cb_sys6_silver_slayer", 1),
            (eq, ":troop_id", trp_slayer),
            (agent_has_item_equipped, ":cur_agent", itm_silverbowie),
            (agent_get_wielded_item, ":wielded", ":cur_agent", 0),
            (neq, ":wielded", itm_silverbowie),
            (agent_ai_get_cached_enemy, ":foe", ":cur_agent", 0),
            (ge, ":foe", 0),
            (agent_is_active, ":foe"),
            (agent_is_alive, ":foe"),
            (agent_is_human, ":foe"),
            (agent_get_troop_id, ":foe_troop", ":foe"),
            (this_or_next|eq, ":foe_troop", trp_werewolf),
            (this_or_next|eq, ":foe_troop", trp_vampire),
            (eq, ":foe_troop", trp_shadowwarrior),
            (agent_get_position, pos1, ":cur_agent"),
            (agent_get_position, pos2, ":foe"),
            (get_sq_distance_between_positions, ":sq_d", pos1, pos2),
            (lt, ":sq_d", 360000),
            (agent_set_wielded_item, ":cur_agent", itm_silverbowie),
        (try_end),

        # ==================================================================
        # DIRTY-CHECKED MODIFIER COMPOSITOR (Only updates modified soldiers)
        # ==================================================================
        (agent_get_slot, ":pin_t", ":cur_agent", slot_tactics_flare),
        (agent_get_slot, ":od_s", ":cur_agent", slot_tactics_overdrive),
        (agent_get_slot, ":illum", ":cur_agent", slot_tactics_illuminated),
        (agent_get_slot, ":stealth", ":cur_agent", slot_tactics_stealth_active),
        (agent_get_slot, ":smoke_b", ":cur_agent", slot_tactics_volley_boost),
        (agent_get_slot, ":sanity", ":cur_agent", slot_tactics_sanity),
        (agent_get_slot, ":v_state", ":cur_agent", slot_tactics_volley_state),

        (try_begin),
            (this_or_next|gt, ":pin_t", 0),
            (this_or_next|neq, ":od_s", 0),
            (this_or_next|gt, ":illum", 0),
            (this_or_next|gt, ":stealth", 0),
            (this_or_next|gt, ":smoke_b", 0),
            (this_or_next|lt, ":sanity", 40),
            (neq, ":v_state", 0),

            (assign, ":final_speed", 100),
            (try_begin),
                (gt, ":pin_t", 0),
                (assign, ":final_speed", 15),
            (else_try),
                (gt, ":od_s", 0),
                (assign, ":final_speed", 160),
            (else_try),
                (lt, ":od_s", 0),
                (assign, ":final_speed", 45),
            (else_try),
                (eq, ":stealth", 1),
                (eq, ":illum", 0),
                (assign, ":final_speed", 125),
            (else_try),
                (eq, ":illum", 1),
                (assign, ":final_speed", 90),
            (try_end),
            (agent_set_speed_modifier, ":cur_agent", ":final_speed"),

            (assign, ":final_acc", 100),
            (assign, ":final_rdmg", 100),
            (try_begin),
                (eq, ":smoke_b", 1),
                (assign, ":final_acc", 20),
                (assign, ":final_rdmg", 50),
            (else_try),
                (lt, ":sanity", 40),
                (assign, ":final_acc", 25),
            (else_try),
                (eq, ":v_state", 1),
                (assign, ":final_acc", 120),
            (try_end),
            (agent_set_accuracy_modifier, ":cur_agent", ":final_acc"),
            (agent_set_ranged_damage_modifier, ":cur_agent", ":final_rdmg"),

            (assign, ":final_reload", 100),
            (try_begin),
                (lt, ":sanity", 40),
                (assign, ":final_reload", 60),
            (else_try),
                (eq, ":v_state", -1),
                (assign, ":final_reload", 55),
            (else_try),
                (eq, ":v_state", 1),
                (assign, ":final_reload", 135),
            (try_end),
            (agent_set_reload_speed_modifier, ":cur_agent", ":final_reload"),
        (try_end),
    (try_end),
])


# ==============================================================================
# SYSTEM 2 ($g_cb_sys2_corpse_mode: 0=Off, 1=Small, 2=Med, 3=Large)
# & SYSTEM 3 ($g_cb_sys3_anchor_backlash: 0=Off, 1=On)
# ==============================================================================
sns_tactics_2_record_corpse_on_death = (ti_on_agent_killed_or_wounded, 0, 0, [
    (gt, "$g_cb_sys2_corpse_mode", 0),
], [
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

sns_tactics_2_necro_raise_and_anchor_check = (2.5, 0, 0, [
    (this_or_next|gt, "$g_cb_sys2_corpse_mode", 0),
    (eq, "$g_cb_sys3_anchor_backlash", 1),
], [
    (set_fixed_point_multiplier, 100),
    (assign, ":total_alive_agents", 0),

    (try_for_range, ":t", 0, 4),
        (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":t"),
        (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":t"),
        (store_add, ":rt", SLOT_TEAM_RAISE_TROOP_BASE, ":t"),
        (troop_set_slot, "trp_temp_array_a", ":sa", 0),
        (troop_set_slot, "trp_temp_array_a", ":ag", -1),
        (troop_set_slot, "trp_temp_array_a", ":rt", 0),
    (try_end),

    # Scan living agents to detect K6 Master Anchors and K6 Undead Army Conduits
    (try_for_agents, ":cur_agent"),
        (agent_is_alive, ":cur_agent"),
        (val_add, ":total_alive_agents", 1),
        (agent_is_human, ":cur_agent"),
        (agent_get_team, ":a_team", ":cur_agent"),
        (is_between, ":a_team", 0, 4),
        (agent_get_troop_id, ":troop_id", ":cur_agent"),
        (store_troop_faction, ":t_fac", ":troop_id"),

        (assign, ":is_master_anchor", 0),
        (try_begin),
            (this_or_next|eq, ":troop_id", "trp_kingdom_6_lord"),
            (this_or_next|eq, ":troop_id", "trp_kingdom_6_pretender"),
            (this_or_next|is_between, ":troop_id", "trp_knight_6_1", "trp_kingdom_1_pretender"),
            (this_or_next|eq, ":troop_id", "trp_acolyteleader"),
            (this_or_next|eq, ":troop_id", trp_necromancerleader),
            (this_or_next|eq, ":troop_id", trp_fleshburnerleader),
            (this_or_next|eq, ":troop_id", trp_plaguedoctorleader),
            (this_or_next|eq, ":troop_id", trp_bloodpreserverleader),
            (this_or_next|eq, ":troop_id", trp_hellraiserleader),
            (this_or_next|eq, ":troop_id", trp_shadowlordleader),
            (this_or_next|eq, ":troop_id", trp_demilich),
            (eq, ":troop_id", trp_hades),
            (assign, ":is_master_anchor", 1),
        (try_end),

        (assign, ":is_k6_undead", 0),
        (try_begin),
            (this_or_next|eq, ":t_fac", "fac_kingdom_6"),
            (this_or_next|is_between, ":troop_id", "trp_patchwork", "trp_constable_hareck"),
            (is_between, ":troop_id", trp_undead1, "trp_sarranid_recruit"),
            (assign, ":is_k6_undead", 1),
        (try_end),

        (try_begin),
            (eq, ":is_master_anchor", 1),
            (store_add, ":sh", SLOT_TEAM_HAD_ANCHOR_BASE, ":a_team"),
            (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":a_team"),
            (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":a_team"),
            (troop_set_slot, "trp_temp_array_a", ":sh", 1),
            (troop_get_slot, ":cnt", "trp_temp_array_a", ":sa"),
            (val_add, ":cnt", 1),
            (troop_set_slot, "trp_temp_array_a", ":sa", ":cnt"),
            (troop_set_slot, "trp_temp_array_a", ":ag", ":cur_agent"),
        (else_try),
            (eq, ":is_k6_undead", 1),
            (store_add, ":rt", SLOT_TEAM_RAISE_TROOP_BASE, ":a_team"),
            (troop_set_slot, "trp_temp_array_a", ":rt", 1),
            (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":a_team"),
            (troop_get_slot, ":cur_anchor", "trp_temp_array_a", ":ag"),
            (try_begin),
                (lt, ":cur_anchor", 0),
                (troop_set_slot, "trp_temp_array_a", ":ag", ":cur_agent"),
            (try_end),
        (try_end),
    (try_end),

    # 2A. Per-Team Homeland-Specific Corpse Conversion (Scaled by $g_cb_sys2_corpse_mode = 1, 2, 3)
    (try_begin),
        (gt, "$g_cb_sys2_corpse_mode", 0),
        (assign, ":max_per_pulse", 2),
        (assign, ":max_sq_dist", 30250000),  # 55m^2 in cm^2
        (assign, ":max_alive_cap", 320),
        (try_begin),
            (eq, "$g_cb_sys2_corpse_mode", 1),  # 小规模 (1具/波, 25m, 180上限)
            (assign, ":max_per_pulse", 1),
            (assign, ":max_sq_dist", 6250000),
            (assign, ":max_alive_cap", 180),
        (else_try),
            (eq, "$g_cb_sys2_corpse_mode", 3),  # 大规模亡灵潮 (5具/波, 全图, 450上限)
            (assign, ":max_per_pulse", 5),
            (assign, ":max_sq_dist", 900000000),
            (assign, ":max_alive_cap", 450),
        (try_end),

        (lt, ":total_alive_agents", ":max_alive_cap"),
        (try_for_range, ":t", 0, 4),
            (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":t"),
            (troop_get_slot, ":anchor_agent", "trp_temp_array_a", ":ag"),
            (ge, ":anchor_agent", 0),
            (agent_is_alive, ":anchor_agent"),
            (agent_get_position, pos3, ":anchor_agent"),
            (assign, ":raised_count", 0),
            (try_for_range, ":idx", 0, 16),
                (lt, ":raised_count", ":max_per_pulse"),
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
                (this_or_next|eq, ":k_team", ":t"),
                (lt, ":sq_d", ":max_sq_dist"),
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
                    (eq, ":corpse_school", 2),
                    (particle_system_burst, SNS_CORPSE_VFX_BURNED, pos2, 35),
                (else_try),
                    (eq, ":corpse_school", 3),
                    (particle_system_burst, SNS_CORPSE_VFX_PRESERVED, pos2, 35),
                (else_try),
                    (eq, ":corpse_school", 4),
                    (particle_system_burst, SNS_CORPSE_VFX_PUTRID, pos2, 35),
                (else_try),
                    (particle_system_burst, SNS_CORPSE_VFX_TRADITIONAL, pos2, 35),
                (try_end),

                # 3. Spawn converted Tier-1 Undead Soldier & tag squad_id (4=AllyConverted, 8=EnemyConverted)
                (set_spawn_position, pos2),
                (spawn_agent, ":raise_troop"),
                (assign, ":new_undead", reg0),
                (agent_set_team, ":new_undead", ":t"),
                (agent_set_division, ":new_undead", grc_infantry),
                (try_begin),
                    (eq, ":t", "$g_cb_ally_team"),
                    (agent_set_slot, ":new_undead", slot_agent_cb_squad_id, 4),
                (else_try),
                    (agent_set_slot, ":new_undead", slot_agent_cb_squad_id, 8),
                (try_end),
                (agent_set_slot, ":new_undead", slot_agent_positioned, 0),
                (agent_set_slot, ":new_undead", slot_agent_flee_chance, -100),
                (agent_set_slot, ":new_undead", slot_agent_routed, 0),
                (agent_set_slot, ":new_undead", slot_agent_is_running_away, 0),
                (agent_stop_running_away, ":new_undead"),
                (agent_clear_scripted_mode, ":new_undead"),
                (agent_force_rethink, ":new_undead"),
                (play_sound_at_position, SNS_CORPSE_RISE_SOUND_1, pos2),
                (play_sound_at_position, SNS_CORPSE_RISE_SOUND_2, pos2),
                (val_add, ":raised_count", 1),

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

    # 2B. SYSTEM 3 ($g_cb_sys3_anchor_backlash): Anchor Decapitation Backlash (No Team-4 bug!)
    (try_begin),
        (eq, "$g_cb_sys3_anchor_backlash", 1),
        (try_for_agents, ":cur_agent"),
            (agent_is_alive, ":cur_agent"),
            (agent_is_human, ":cur_agent"),
            (agent_get_team, ":cur_team", ":cur_agent"),
            (is_between, ":cur_team", 0, 4),
            (store_add, ":sh", SLOT_TEAM_HAD_ANCHOR_BASE, ":cur_team"),
            (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":cur_team"),
            (troop_slot_eq, "trp_temp_array_a", ":sh", 1),
            (troop_slot_eq, "trp_temp_array_a", ":sa", 0),
            (agent_get_troop_id, ":troop_id", ":cur_agent"),
            (try_begin),
                (this_or_next|eq, ":troop_id", trp_patchwork),
                (this_or_next|eq, ":troop_id", trp_undead1),
                (this_or_next|eq, ":troop_id", trp_burned1),
                (this_or_next|eq, ":troop_id", trp_putrid1),
                (eq, ":troop_id", trp_preserved1),
                (agent_deliver_damage_to_agent, ":cur_agent", ":cur_agent", 12),
            (else_try),
                (this_or_next|eq, ":troop_id", trp_abomination),
                (this_or_next|eq, ":troop_id", trp_abominationburned),
                (this_or_next|eq, ":troop_id", trp_abominationputrid),
                (this_or_next|eq, ":troop_id", trp_abominationpreserved),
                (eq, ":troop_id", trp_demon),
                (agent_deliver_damage_to_agent, ":cur_agent", ":cur_agent", 8),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, -3),
                (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
                (try_begin),
                    (le, ":msg_cd", 0),
                    (display_message, "@【死灵断链反噬】死灵主锚阵亡！受控低阶亡灵与缝合巨兽正在承受秘术反噬崩解！", 0xFFFF5555),
                    (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 6),
                (try_end),
            (try_end),
        (try_end),
    (try_end),
])


# ==============================================================================
# SYSTEM 4 ($g_cb_sys4_sanity_aura): Dread Sanity Contamination vs Holy Aura
# (Fixed: strictly excludes K6 faction, skin_type >= 2, and same-team Dread units)
# ==============================================================================
sns_tactics_3_sanity_and_holy_aura_tick = (2.5, 0, 0, [
    (eq, "$g_cb_sys4_sanity_aura", 1),
], [
    (set_fixed_point_multiplier, 100),
    (get_player_agent_no, ":player_agent"),
    (assign, ":dread_cnt", 0),
    (assign, ":holy_cnt", 0),

    (try_for_agents, ":a"),
        (agent_is_alive, ":a"),
        (agent_is_human, ":a"),
        (agent_get_troop_id, ":tid", ":a"),
        (try_begin),
            (lt, ":dread_cnt", 12),
            (this_or_next|eq, ":tid", trp_abomination),
            (this_or_next|eq, ":tid", trp_abominationburned),
            (this_or_next|eq, ":tid", trp_abominationputrid),
            (this_or_next|eq, ":tid", trp_abominationpreserved),
            (this_or_next|eq, ":tid", trp_demon),
            (this_or_next|eq, ":tid", trp_destroyer),
            (eq, ":tid", trp_demilich),
            (store_add, ":s", SLOT_DREAD_SRC_BASE, ":dread_cnt"),
            (troop_set_slot, "trp_temp_array_a", ":s", ":a"),
            (val_add, ":dread_cnt", 1),
        (else_try),
            (lt, ":holy_cnt", 12),
            (this_or_next|eq, ":tid", trp_slayer),
            (eq, ":a", ":player_agent"),
            (store_add, ":s", SLOT_HOLY_SRC_BASE, ":holy_cnt"),
            (troop_set_slot, "trp_temp_array_a", ":s", ":a"),
            (val_add, ":holy_cnt", 1),
        (try_end),
    (try_end),

    (try_begin),
        (gt, ":dread_cnt", 0),
        (try_for_agents, ":cur_agent"),
            (agent_is_alive, ":cur_agent"),
            (agent_is_human, ":cur_agent"),
            (neq, ":cur_agent", ":player_agent"),
            (agent_get_troop_id, ":troop_id", ":cur_agent"),
            (troop_get_type, ":skin_type", ":troop_id"),
            # Strictly living human soldiers only (exclude all undead/monster skins >= 2 and K6 troops)
            (lt, ":skin_type", 2),
            (store_troop_faction, ":fac", ":troop_id"),
            (neq, ":fac", "fac_kingdom_6"),
            (neg|is_between, ":troop_id", "trp_patchwork", "trp_constable_hareck"),
            (neq, ":troop_id", "trp_hades"),
            (neq, ":troop_id", "trp_kraken"),

            (agent_get_position, pos1, ":cur_agent"),
            (agent_get_team, ":my_team", ":cur_agent"),
            (agent_get_slot, ":sanity", ":cur_agent", slot_tactics_sanity),

            (assign, ":dread_delta", 4),
            (try_for_range, ":i", 0, ":dread_cnt"),
                (store_add, ":s", SLOT_DREAD_SRC_BASE, ":i"),
                (troop_get_slot, ":d_agent", "trp_temp_array_a", ":s"),
                (agent_get_team, ":d_team", ":d_agent"),
                (neq, ":d_team", ":my_team"),  # Only enemy Dread horrors drain Sanity!
                (agent_get_position, pos2, ":d_agent"),
                (get_sq_distance_between_positions, ":sq_d", pos1, pos2),
                (lt, ":sq_d", 1000000),
                (val_sub, ":dread_delta", 10),
            (try_end),
            (val_max, ":dread_delta", -10),

            (try_for_range, ":j", 0, ":holy_cnt"),
                (store_add, ":s", SLOT_HOLY_SRC_BASE, ":j"),
                (troop_get_slot, ":h_agent", "trp_temp_array_a", ":s"),
                (agent_get_team, ":h_team", ":h_agent"),
                (eq, ":h_team", ":my_team"),
                (agent_get_position, pos2, ":h_agent"),
                (get_sq_distance_between_positions, ":sq_h", pos1, pos2),
                (lt, ":sq_h", 1440000),
                (val_add, ":dread_delta", 12),
            (try_end),

            (val_add, ":sanity", ":dread_delta"),
            (val_max, ":sanity", 0),
            (val_min, ":sanity", 100),
            (agent_set_slot, ":cur_agent", slot_tactics_sanity, ":sanity"),

            (try_begin),
                (lt, ":sanity", 15),
                (agent_slot_eq, ":cur_agent", slot_tactics_sanity_routed, 0),
                (agent_set_slot, ":cur_agent", slot_tactics_sanity_routed, 1),
                (agent_start_running_away, ":cur_agent"),
            (else_try),
                (ge, ":sanity", 50),
                (agent_slot_eq, ":cur_agent", slot_tactics_sanity_routed, 1),
                (agent_set_slot, ":cur_agent", slot_tactics_sanity_routed, 0),
                (agent_stop_running_away, ":cur_agent"),
            (try_end),
        (try_end),
    (try_end),
])


# ==============================================================================
# SYSTEM 5 ($g_cb_sys5_steam_harpoon) & SYSTEM 6 ($g_cb_sys6_silver_slayer): On-Hit
# ==============================================================================
sns_tactics_4_5_on_agent_hit = (ti_on_agent_hit, 0, 0, [
    (this_or_next|eq, "$g_cb_sys5_steam_harpoon", 1),
    (eq, "$g_cb_sys6_silver_slayer", 1),
], [
    (set_fixed_point_multiplier, 100),
    (store_trigger_param_1, ":victim_agent"),
    (store_trigger_param_3, ":raw_damage"),
    (assign, ":weapon_item", reg0),
    (agent_is_human, ":victim_agent"),
    (agent_get_troop_id, ":victim_troop", ":victim_agent"),

    # 5A. Whaler Harpoon / Throwing Spear / Crossbow Pinning ($g_cb_sys5_steam_harpoon)
    (try_begin),
        (eq, "$g_cb_sys5_steam_harpoon", 1),
        (this_or_next|eq, ":victim_troop", trp_abomination),
        (this_or_next|eq, ":victim_troop", trp_abominationburned),
        (this_or_next|eq, ":victim_troop", trp_abominationputrid),
        (this_or_next|eq, ":victim_troop", trp_abominationpreserved),
        (this_or_next|eq, ":victim_troop", trp_golem),
        (this_or_next|eq, ":victim_troop", trp_irongolem),
        (this_or_next|eq, ":victim_troop", trp_bloodengine),
        (eq, ":victim_troop", trp_vampire),
        (gt, ":weapon_item", 0),
        (this_or_next|eq, ":weapon_item", itm_jarid),
        (this_or_next|eq, ":weapon_item", "itm_lab_harpoon_throwing"),
        (this_or_next|eq, ":weapon_item", "itm_lab_mini_harpoon_gun"),
        (this_or_next|eq, ":weapon_item", "itm_lab_harpoon_bolts"),
        (this_or_next|eq, ":weapon_item", itm_javelin),
        (this_or_next|eq, ":weapon_item", itm_throwing_daggers),
        (this_or_next|eq, ":weapon_item", itm_sniper_crossbow),
        (eq, ":weapon_item", itm_dartgun),
        (agent_set_slot, ":victim_agent", slot_tactics_flare, 6),
        (agent_get_position, pos1, ":victim_agent"),
        (particle_system_burst, "psys_game_blood_2", pos1, 25),
        (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
        (try_begin),
            (le, ":msg_cd", 0),
            (display_message, "@【倒刺鱼叉命中】巨型怪兽被重型捕鲸叉锁死定身！", 0xFF66DDFF),
            (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 6),
        (try_end),
    (try_end),

    # 6A. Occult Silver/Ghostwood Weakness & Ethereal Mitigation ($g_cb_sys6_silver_slayer)
    (try_begin),
        (eq, "$g_cb_sys6_silver_slayer", 1),
        (gt, ":raw_damage", 0),
        (this_or_next|eq, ":victim_troop", trp_brollachan),
        (this_or_next|eq, ":victim_troop", trp_homunculus),
        (this_or_next|eq, ":victim_troop", trp_shadowwarrior),
        (this_or_next|eq, ":victim_troop", trp_royalguard),
        (eq, ":victim_troop", trp_robinghost),
        (assign, ":is_occult_weapon", 0),
        (try_begin),
            (this_or_next|eq, ":weapon_item", itm_silverrifle),
            (this_or_next|eq, ":weapon_item", itm_silverbowie),
            (this_or_next|eq, ":weapon_item", itm_silverhammer),
            (this_or_next|eq, ":weapon_item", itm_quicksilver_rapier),
            (this_or_next|eq, ":weapon_item", itm_quicksilver_dagger_dual),
            (this_or_next|eq, ":weapon_item", itm_bloodletter),
            (this_or_next|eq, ":weapon_item", itm_ghostwood_sword),
            (this_or_next|eq, ":weapon_item", itm_heavy_ghostwood_sword),
            (this_or_next|eq, ":weapon_item", itm_ghostwood_mace),
            (this_or_next|eq, ":weapon_item", itm_ghostwood_lance),
            (this_or_next|eq, ":weapon_item", itm_ghostwood_bow),
            (this_or_next|eq, ":weapon_item", itm_ghostwood_crossbow),
            (eq, ":weapon_item", itm_spirit_sword),
            (assign, ":is_occult_weapon", 1),
        (try_end),
        (try_begin),
            (eq, ":is_occult_weapon", 1),
            (store_mul, ":final_dmg", ":raw_damage", 3),
            (val_div, ":final_dmg", 2),
            (val_max, ":final_dmg", 1),
            (set_trigger_result, ":final_dmg"),
        (else_try),
            (store_div, ":final_dmg", ":raw_damage", 4),
            (val_max, ":final_dmg", 1),
            (set_trigger_result, ":final_dmg"),
        (try_end),
    (try_end),

    # 6B. Silver locks Vampire, Werewolf & Abomination regeneration ($g_cb_sys6_silver_slayer)
    (try_begin),
        (eq, "$g_cb_sys6_silver_slayer", 1),
        (this_or_next|eq, ":victim_troop", trp_vampire),
        (this_or_next|eq, ":victim_troop", trp_werewolf),
        (eq, ":victim_troop", trp_abomination),
        (this_or_next|eq, ":weapon_item", itm_silverrifle),
        (this_or_next|eq, ":weapon_item", itm_silverbowie),
        (this_or_next|eq, ":weapon_item", itm_silverhammer),
        (this_or_next|eq, ":weapon_item", itm_quicksilver_rapier),
        (eq, ":weapon_item", itm_bloodletter),
        (agent_set_slot, ":victim_agent", slot_tactics_regen_locked, 1),
    (try_end),
])


# ==============================================================================
# SYSTEM 7 ($g_cb_sys7_ranged_volley): Staggered 2.0s Ranged Volley & <7m Melee
# ==============================================================================
sns_tactics_6_staggered_volley_tick = (2.0, 0, 0, [
    (eq, "$g_cb_sys7_ranged_volley", 1),
], [
    (set_fixed_point_multiplier, 100),
    (get_player_agent_no, ":player_agent"),
    (store_mission_timer_a, ":mission_sec"),
    (store_div, ":phase_window", ":mission_sec", 2),
    (store_mod, ":active_volley_rank", ":phase_window", 2),

    (try_for_agents, ":cur_agent"),
        (agent_is_alive, ":cur_agent"),
        (agent_is_human, ":cur_agent"),
        (neq, ":cur_agent", ":player_agent"),
        (agent_get_wielded_item, ":wielded", ":cur_agent", 0),
        (gt, ":wielded", 0),
        (item_get_type, ":wtype", ":wielded"),
        (this_or_next|eq, ":wtype", itp_type_musket),
        (this_or_next|eq, ":wtype", itp_type_pistol),
        (this_or_next|eq, ":wtype", itp_type_crossbow),
        (eq, ":wtype", itp_type_bow),

        (agent_ai_get_cached_enemy, ":enemy", ":cur_agent", 0),
        (try_begin),
            (ge, ":enemy", 0),
            (agent_is_active, ":enemy"),
            (agent_is_alive, ":enemy"),
            (agent_get_position, pos1, ":cur_agent"),
            (agent_get_position, pos2, ":enemy"),
            (get_sq_distance_between_positions, ":min_sq_dist", pos1, pos2),
            (try_begin),
                (lt, ":min_sq_dist", 490000),  # <7m redline breach -> force melee
                (agent_ai_set_always_attack_in_melee, ":cur_agent", 1),
                (agent_set_slot, ":cur_agent", slot_tactics_volley_state, 0),
            (else_try),
                (lt, ":min_sq_dist", 20250000),  # 7m..45m volley kill-zone
                (agent_ai_set_always_attack_in_melee, ":cur_agent", 0),
                (agent_get_slot, ":my_rank", ":cur_agent", slot_tactics_volley_rank),
                (try_begin),
                    (eq, ":my_rank", ":active_volley_rank"),
                    (agent_set_slot, ":cur_agent", slot_tactics_volley_state, 1),
                (else_try),
                    (agent_set_slot, ":cur_agent", slot_tactics_volley_state, -1),
                (try_end),
            (else_try),
                (agent_ai_set_always_attack_in_melee, ":cur_agent", 0),
                (agent_set_slot, ":cur_agent", slot_tactics_volley_state, 0),
            (try_end),
        (else_try),
            (agent_set_slot, ":cur_agent", slot_tactics_volley_state, 0),
        (try_end),
    (try_end),
])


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
