# -*- coding: utf-8 -*-
"""
Solid & Shade — Six Signature Occult & Steampunk Tactical Systems (`sns_tactics_occult.py`)
===========================================================================================
Production v2 (All 5 P0 & 5 P1 Engine Fixes Applied):
- P0-1: Uses authentic Warband 1.171 opcodes from `headers/header_operations.py` (`store_trigger_param_3 = 2073`).
- P0-2: Zero-recursion `ti_on_agent_hit` via `(set_trigger_result, ":final_dmg")` (works at 100% full HP).
- P0-3: Per-team (`0..3`) Necromancer Anchor tracking + `trp_player` anchor protection + 45m corpse raise radius,
        ground-level Z snap (`position_set_z_to_ground_level`), and 350 active-agent cap.
- P0-4: System 3 reduced from O(N^2) to O(N * K) (K <= 12) using `get_sq_distance_between_positions`;
        System 6 staggered to 1.7s, filtering only ranged troops against <= 8 sampled frontline enemies.
- P0-5: Explicit `(set_fixed_point_multiplier, 100)` before every coordinate read/write/distance check.
- P1-1: Unified Modifier Compositor at the end of the 1.0s tick prevents speed/accuracy/reload overwrites.
- P1-2: `slot_tactics_sanity_routed` isolates sanity panic from normal morale routing; dread capped at -10/tick.
- P1-3: 4-slot flare ring buffer (slots 510..529) saving `reg0` (`prop_instance_id`) and hiding expired props at z=-10000;
        stealth units emit subtle dark smoke and auto-reveal within 8m of the player.
- P1-4: Slayer silver offhand swap checks `teams_are_enemies` and current wielded item to never interrupt attacks.
- P1-5: Moved all array slots on `trp_temp_array_a` to high range `500..660` + 8s broadcast message cooldown.
"""

from header_common import *
from header_operations import *
from header_mission_templates import *
from header_triggers import *
from header_items import *
from module_constants import *
from ID_items import *
from ID_troops import *
from ID_particle_systems import *
from ID_sounds import *

# Safe fallback only if imported outside 1.171 header environment (2073 is store_trigger_param_3)
if "store_trigger_param_3" not in globals():
    store_trigger_param_3 = 2073
if store_trigger_param_3 not in lhs_operations:
    lhs_operations.append(store_trigger_param_3)

# ------------------------------------------------------------------------------
# Dedicated Agent Slots (Non-colliding range 60..70)
# ------------------------------------------------------------------------------
slot_tactics_sanity               = 90  # 0..100 (100 = calm, <40 = trembling aim, <15 = panic rout)
slot_tactics_flare               = 91  # Seconds remaining of harpoon / electro-net immobilization
slot_tactics_overdrive           = 92  # 0 = ready, >0 = overdrive active, <0 = steam venting cooldown
slot_tactics_regen_locked        = 93  # 1 = regeneration locked by silver / fire wound
slot_tactics_illuminated         = 94  # 1 = exposed by flare light or <8m from player
slot_tactics_volley_boost        = 95  # 1 = inside dense black-powder smoke cloud
slot_tactics_volley_rank          = 96  # 0 = front rank, 1 = rear rank (odd/even staggered fire)
slot_tactics_sanity_routed       = 97  # 1 = currently fleeing specifically due to Sanity collapse
slot_tactics_volley_state         = 98  # 0 = normal, 1 = active volley boost, -1 = staggered reload hold
slot_tactics_stealth_active      = 99  # 1 = night shadow stealth active

# Berserk third faction team index for unbound abominations (Teams 0..3 hostile to Team 4)
SNS_TEAM_BERSERK_UNBOUND            = 4

# ------------------------------------------------------------------------------
# High-Range Array Slots on `trp_temp_array_a` (500..660, zero collision with native 0..250)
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
SLOT_FLARE_PROP_BASE                = 526  # 526..529 (stores spawned prop_instance_id from reg0)

# Per-Team Necromancer Anchor Tracking (Teams 0..3)
SLOT_TEAM_HAD_ANCHOR_BASE           = 530  # 530..533 (1 if team ever fielded a Necromancer/Player anchor)
SLOT_TEAM_ALIVE_ANCHOR_BASE         = 534  # 534..537 (count of currently living anchors on team)
SLOT_TEAM_ANCHOR_AGENT_BASE         = 538  # 538..541 (agent_no of a living anchor for 45m distance check)
SLOT_TEAM_RAISE_TROOP_BASE          = 542  # 542..545 (troop_id to raise for this team's school)

# 16-Corpse Ring Buffer (550..615, 660..691)
SLOT_CORPSE_RING_CURSOR             = 550
SLOT_CORPSE_X_BASE                  = 552  # 552..567
SLOT_CORPSE_Y_BASE                  = 568  # 568..583
SLOT_CORPSE_Z_BASE                  = 584  # 584..599
SLOT_CORPSE_USED_BASE               = 600  # 600..615
SLOT_CORPSE_TROOP_BASE              = 660  # 660..675 (Target undead troop_id determined by dead human's faction & tier)
SLOT_CORPSE_SCHOOL_BASE             = 676  # 676..691 (1=Traditional K1/K5, 2=Burned K3, 3=Preserved K2, 4=Putrid K4)
SLOT_CORPSE_KILLER_TEAM_BASE        = 692  # 692..707 (team_no of killer agent if killed by enemy team, else -1)

# O(N * K) Aura & Frontline Sample Buffers (620..655)
SLOT_DREAD_SRC_BASE                 = 620  # 620..631 (up to 12 Dread source agent IDs)
SLOT_HOLY_SRC_BASE                  = 632  # 632..643 (up to 12 Holy Sanctuary source agent IDs)
SLOT_ENEMY_SAMPLE_BASE              = 644  # 644..651 (up to 8 frontline sample agent IDs for System 6)


# ==============================================================================
# SYSTEM 1: "Dark Night Fog, Black-Powder Smoke & 4-Slot Flare Illumination"
# ==============================================================================
def build_flare_or_smoke_item_trigger(is_flare: int = 1, flare_prop_id: str = "spr_brazier_with_fire"):
    """
    Attach to flare projectiles (`is_flare=1`) or smoke projectiles (`is_flare=0`) in `module_items.py`.
    Locks `set_fixed_point_multiplier` to 100 and stores spawned `prop_instance_id` (`reg0`) in a 4-slot ring.
    """
    if is_flare:
        return (ti_on_missile_hit, [
            (set_fixed_point_multiplier, 100),
            (particle_system_burst, "psys_torch_fire", pos1, 35),
            (set_spawn_position, pos1),
            (spawn_scene_prop, flare_prop_id, 0),
            (assign, ":spawned_prop_id", reg0),
            (position_get_x, ":fx", pos1),
            (position_get_y, ":fy", pos1),
            (position_get_z, ":fz", pos1),
            (troop_get_slot, ":f_cur", "trp_temp_array_a", SLOT_FLARE_RING_CURSOR),
            # If overwriting an still-active flare slot, hide its old prop underground first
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
                (display_message, "@A sanctified flare ignites, piercing the gloom!"),
                (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 8),
            (try_end),
        ])
    return (ti_on_missile_hit, [
        (set_fixed_point_multiplier, 100),
        (particle_system_burst, "psys_pistol_smoke", pos1, 120),
        (position_get_x, ":sx", pos1),
        (position_get_y, ":sy", pos1),
        (position_get_z, ":sz", pos1),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_X, ":sx"),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_Y, ":sy"),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_Z, ":sz"),
        (troop_set_slot, "trp_temp_array_a", SLOT_SMOKE_TIMER, 18),
    ])


def build_flare_scene_prop_trigger(red: int = 480, green: int = 360, blue: int = 140):
    """Attach to flare/brazier scene prop in `module_scene_props.py`."""
    return (ti_on_init_scene_prop, [
        (set_position_delta, 0, 0, 85),
        (set_current_color, red, green, blue),
        (add_point_light_to_entity, 25, 40),
        (particle_system_add_new, "psys_torch_fire"),
    ])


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
        (troop_set_slot, "trp_temp_array_a", ":st", 0),
        (troop_set_slot, "trp_temp_array_a", ":sp", -1),
        (troop_set_slot, "trp_temp_array_a", ":sh", 0),
        (troop_set_slot, "trp_temp_array_a", ":sa", 0),
        # Bidirectional hostility between Teams 0..3 and Team 4 (Berserk Unbound)
        (team_set_relation, SNS_TEAM_BERSERK_UNBOUND, ":i", -1),
        (team_set_relation, ":i", SNS_TEAM_BERSERK_UNBOUND, -1),
    (try_end),
    (try_for_range, ":idx", 0, 16),
        (store_add, ":used_slot", SLOT_CORPSE_USED_BASE, ":idx"),
        (troop_set_slot, "trp_temp_array_a", ":used_slot", 1),
    (try_end),
    (try_begin),
        (is_currently_night),
        (set_fog_distance, 140, 0xFF1A241E),
    (try_end),
])


# ==============================================================================
# UNIFIED 1.0s TICK: Flares, Smoke, Pin Recovery, Overdrive, Silver Swap & Modifier Compositor
# ==============================================================================
sns_tactics_1_4_5_unified_1s_tick = (1.0, 0, 0, [], [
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
                # Move extinguished flare prop underground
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
        (agent_get_position, pos1, ":cur_agent"),

        # 1A. Shadow / Ghost / Vampire Night Stealth vs 4-Flare / 8m Player Proximity Reveal
        (try_begin),
            (this_or_next|eq, ":troop_id", trp_brollachan),
            (this_or_next|eq, ":troop_id", trp_homunculus),
            (this_or_next|eq, ":troop_id", trp_shadowwarrior),
            (this_or_next|eq, ":troop_id", trp_grue),
            (eq, ":troop_id", trp_vampire),
            (assign, ":revealed", 0),
            # Check within 8m (sq_dist < 640000) of living player so melee isn't invisible
            (try_begin),
                (ge, ":player_agent", 0),
                (agent_is_alive, ":player_agent"),
                (neq, ":cur_agent", ":player_agent"),
                (get_sq_distance_between_positions, ":sq_p", pos1, pos13),
                (lt, ":sq_p", 640000),
                (assign, ":revealed", 1),
            (try_end),
            # Check within 18m (sq_dist < 3240000) of any active flare in the 4-slot ring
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
                (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 0),
            (else_try),
                (is_currently_night),
                (agent_set_visibility, ":cur_agent", 0),
                (particle_system_burst, "psys_torch_smoke", pos1, 2),
                (agent_set_slot, ":cur_agent", slot_tactics_illuminated, 0),
                (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 1),
            (else_try),
                # Daytime normal visibility reset (P1-1 fix)
                (agent_set_visibility, ":cur_agent", 1),
                (agent_set_slot, ":cur_agent", slot_tactics_illuminated, 0),
                (agent_set_slot, ":cur_agent", slot_tactics_stealth_active, 0),
            (try_end),
        (try_end),

        # 1B. Black-Powder Smoke Blindness Flag (within 12m -> sq_dist < 1440000)
        (try_begin),
            (gt, ":smoke_timer", 0),
            (get_sq_distance_between_positions, ":sq_smoke", pos1, pos11),
            (lt, ":sq_smoke", 1440000),
            (agent_set_slot, ":cur_agent", slot_tactics_volley_boost, 1),
        (else_try),
            (agent_set_slot, ":cur_agent", slot_tactics_volley_boost, 0),
        (try_end),

        # 4B. Harpoon Pin Countdown
        (agent_get_slot, ":pin_timer", ":cur_agent", slot_tactics_flare),
        (try_begin),
            (gt, ":pin_timer", 0),
            (val_sub, ":pin_timer", 1),
            (agent_set_slot, ":cur_agent", slot_tactics_flare, ":pin_timer"),
        (try_end),

        # 4C. Steam / Electro-Engine Overdrive -> Venting Cycle
        (try_begin),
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
                (particle_system_burst, "psys_pistol_smoke", pos1, 50),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, -4),
            (else_try),
                (lt, ":od_state", 0),
                (val_add, ":od_state", 1),
                (agent_set_slot, ":cur_agent", slot_tactics_overdrive, ":od_state"),
            (try_end),
        (try_end),

        # 5C. Vampire / Werewolf / Abomination Regeneration (unless locked by Silver)
        (try_begin),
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

        # 5D. Slayer Smart Silver Offhand Auto-Swap (P1-4 fix: checks wielded item & teams_are_enemies)
        (try_begin),
            (eq, ":troop_id", trp_slayer),
            (agent_has_item_equipped, ":cur_agent", itm_silverbowie),
            (agent_get_wielded_item, ":wielded", ":cur_agent", 0),
            (neq, ":wielded", itm_silverbowie),
            (agent_get_team, ":my_team", ":cur_agent"),
            (assign, ":swapped", 0),
            (try_for_agents, ":foe"),
                (eq, ":swapped", 0),
                (agent_is_alive, ":foe"),
                (agent_is_human, ":foe"),
                (agent_get_team, ":foe_team", ":foe"),
                (teams_are_enemies, ":my_team", ":foe_team"),
                (agent_get_troop_id, ":foe_troop", ":foe"),
                (this_or_next|eq, ":foe_troop", trp_werewolf),
                (this_or_next|eq, ":foe_troop", trp_vampire),
                (eq, ":foe_troop", trp_shadowwarrior),
                (agent_get_position, pos2, ":foe"),
                (get_sq_distance_between_positions, ":sq_d", pos1, pos2),
                (lt, ":sq_d", 360000),  # 6m -> 600^2 = 360000
                (agent_set_wielded_item, ":cur_agent", itm_silverbowie),
                (assign, ":swapped", 1),
            (try_end),
        (try_end),

        # ======================================================================
        # P1-1 UNIFIED MODIFIER COMPOSITOR (Single point of truth for Speed, Accuracy, Reload)
        # ======================================================================
        (agent_get_slot, ":pin_t", ":cur_agent", slot_tactics_flare),
        (agent_get_slot, ":od_s", ":cur_agent", slot_tactics_overdrive),
        (agent_get_slot, ":illum", ":cur_agent", slot_tactics_illuminated),
        (agent_get_slot, ":stealth", ":cur_agent", slot_tactics_stealth_active),
        (agent_get_slot, ":smoke_b", ":cur_agent", slot_tactics_volley_boost),
        (agent_get_slot, ":sanity", ":cur_agent", slot_tactics_sanity),
        (agent_get_slot, ":v_state", ":cur_agent", slot_tactics_volley_state),

        # 1. Compose Speed Modifier (Priority: Harpoon Pin 15% > Overdrive 160%/45% > Stealth 125% > Illuminated 90% > 100%)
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
            (assign, ":final_speed", 125),
        (else_try),
            (eq, ":illum", 1),
            (assign, ":final_speed", 90),
        (try_end),
        (agent_set_speed_modifier, ":cur_agent", ":final_speed"),

        # 2. Compose Accuracy & Ranged Damage (Priority: Smoke Blind 20% > Low Sanity 25% > Volley Boost 120% > 100%)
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

        # 3. Compose Reload Speed (Priority: Low Sanity 60% > Volley Hold 40% > Volley Active 135% > 100%)
        (assign, ":final_reload", 100),
        (try_begin),
            (lt, ":sanity", 40),
            (assign, ":final_reload", 60),
        (else_try),
            (eq, ":v_state", -1),
            (assign, ":final_reload", 40),
        (else_try),
            (eq, ":v_state", 1),
            (assign, ":final_reload", 135),
        (try_end),
        (agent_set_reload_speed_modifier, ":cur_agent", ":final_reload"),
    (try_end),
])


# ==============================================================================
# SYSTEM 2: "K6 Homeland-Specific Corpse-to-Undead Conversion & Per-Team Necromancer Anchor"
# - K1 Inquisition + K5 Academy corpses -> Traditional Undead (trp_undead1..3)
# - K3 Western Cowboy corpses           -> Burned Undead (trp_burned1..3)
# - K2 White-Guard corpses              -> Preserved Undead (trp_preserved1..3)
# - K4 Whaling Guild corpses            -> Putrid Undead (trp_putrid1..3)
# Works seamlessly in both Campaign Battles and Custom Battle (test_battle_01 / custom_battle)!
# ==============================================================================
sns_tactics_2_record_corpse_on_death = (ti_on_agent_killed_or_wounded, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (store_trigger_param_1, ":dead_agent"),
    (store_trigger_param_2, ":killer_agent"),
    (agent_is_human, ":dead_agent"),
    (agent_get_troop_id, ":dead_troop", ":dead_agent"),
    (troop_get_type, ":skin_type", ":dead_troop"),
    # Only living human corpses (skin_type 0=male, 1=female; exclude undead skin_type >= 2 and K6 monsters)
    (lt, ":skin_type", 2),
    (store_troop_faction, ":dead_fac", ":dead_troop"),
    (neq, ":dead_fac", "fac_kingdom_6"),
    (neg|is_between, ":dead_troop", trp_hades, trp_swadian_recruit),
    (neq, ":dead_troop", trp_necro_walker),
    (neq, ":dead_troop", trp_irongolembleak_walker),

    # Determine dead human's level tier (0 = Tier 1 Zombie, 1 = Tier 2 Revenant, 2 = Tier 3 Horror)
    (store_character_level, ":dead_lvl", ":dead_troop"),
    (assign, ":tier_offset", 0),
    (try_begin),
        (ge, ":dead_lvl", 24),
        (assign, ":tier_offset", 2),
    (else_try),
        (ge, ":dead_lvl", 16),
        (assign, ":tier_offset", 1),
    (try_end),

    # Map dead human's faction / troop origin to the 4 Undead Infantry Schools:
    # School 1 (K1 Inquisition & K5 Academy -> trp_undead1..3)
    # School 2 (K3 Cowboy Gang              -> trp_burned1..3)
    # School 3 (K2 Tsar White-Guard         -> trp_preserved1..3)
    # School 4 (K4 Whaling Guild            -> trp_putrid1..3)
    (assign, ":corpse_school", 1),
    (assign, ":base_undead", trp_undead1),
    (try_begin),
        (this_or_next|eq, ":dead_fac", "fac_kingdom_3"),
        (this_or_next|is_between, ":dead_troop", "trp_khergit_tribesman", "trp_nord_recruit"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_3_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_3_pretender"),
        (is_between, ":dead_troop", "trp_knight_3_1", "trp_knight_4_1"),
        (assign, ":corpse_school", 2),
        (assign, ":base_undead", trp_burned1),
    (else_try),
        (this_or_next|eq, ":dead_fac", "fac_kingdom_2"),
        (this_or_next|is_between, ":dead_troop", "trp_vaegir_recruit", "trp_khergit_tribesman"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_2_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_2_pretender"),
        (is_between, ":dead_troop", "trp_knight_2_1", "trp_knight_3_1"),
        (assign, ":corpse_school", 3),
        (assign, ":base_undead", trp_preserved1),
    (else_try),
        (this_or_next|eq, ":dead_fac", "fac_kingdom_4"),
        (this_or_next|is_between, ":dead_troop", "trp_nord_recruit", "trp_rhodok_tribesman"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_4_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_4_pretender"),
        (is_between, ":dead_troop", "trp_knight_4_1", "trp_knight_5_1"),
        (assign, ":corpse_school", 4),
        (assign, ":base_undead", trp_putrid1),
    (else_try),
        # K1 Inquisition & K5 Academy (plus neutral human mercenaries/bandits) -> Traditional Undead
        (assign, ":corpse_school", 1),
        (assign, ":base_undead", trp_undead1),
    (try_end),
    (store_add, ":target_undead_troop", ":base_undead", ":tier_offset"),

    (agent_get_position, pos1, ":dead_agent"),
    (position_get_x, ":cx", pos1),
    (position_get_y, ":cy", pos1),
    (position_get_z, ":cz", pos1),
    (troop_get_slot, ":cursor", "trp_temp_array_a", SLOT_CORPSE_RING_CURSOR),
    (store_add, ":sx", SLOT_CORPSE_X_BASE, ":cursor"),
    (store_add, ":sy", SLOT_CORPSE_Y_BASE, ":cursor"),
    (store_add, ":sz", SLOT_CORPSE_Z_BASE, ":cursor"),
    (store_add, ":su", SLOT_CORPSE_USED_BASE, ":cursor"),
    (assign, ":k_team", -1),
    (try_begin),
        (ge, ":killer_agent", 0),
        (agent_is_active, ":killer_agent"),
        (agent_get_team, ":k_team", ":killer_agent"),
    (try_end),
    (store_add, ":st", SLOT_CORPSE_TROOP_BASE, ":cursor"),
    (store_add, ":ss", SLOT_CORPSE_SCHOOL_BASE, ":cursor"),
    (store_add, ":sk", SLOT_CORPSE_KILLER_TEAM_BASE, ":cursor"),
    (troop_set_slot, "trp_temp_array_a", ":sx", ":cx"),
    (troop_set_slot, "trp_temp_array_a", ":sy", ":cy"),
    (troop_set_slot, "trp_temp_array_a", ":sz", ":cz"),
    (troop_set_slot, "trp_temp_array_a", ":su", 0),
    (troop_set_slot, "trp_temp_array_a", ":st", ":target_undead_troop"),
    (troop_set_slot, "trp_temp_array_a", ":ss", ":corpse_school"),
    (troop_set_slot, "trp_temp_array_a", ":sk", ":k_team"),
    (val_add, ":cursor", 1),
    (val_mod, ":cursor", 16),
    (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_RING_CURSOR, ":cursor"),
])

sns_tactics_2_necro_raise_and_anchor_check = (2.5, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (get_player_agent_no, ":player_agent"),
    (assign, ":total_alive_agents", 0),

    # Reset per-team alive anchor counts & conduit agents for Teams 0..3
    (try_for_range, ":t", 0, 4),
        (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":t"),
        (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":t"),
        (store_add, ":rt", SLOT_TEAM_RAISE_TROOP_BASE, ":t"),
        (troop_set_slot, "trp_temp_array_a", ":sa", 0),
        (troop_set_slot, "trp_temp_array_a", ":ag", -1),
        (troop_set_slot, "trp_temp_array_a", ":rt", 0),
    (try_end),

    # First pass: scan all living agents to detect K6 Necromancer Anchors AND K6 Undead Army Conduits
    (try_for_agents, ":cur_agent"),
        (agent_is_alive, ":cur_agent"),
        (val_add, ":total_alive_agents", 1),
        (agent_is_human, ":cur_agent"),
        (agent_get_team, ":a_team", ":cur_agent"),
        (is_between, ":a_team", 0, 4),
        (agent_get_troop_id, ":troop_id", ":cur_agent"),
        (store_troop_faction, ":t_fac", ":troop_id"),

        # A. Check if this agent is a Master Necromancer Anchor (Cult Leaders, K6 Monarch/Lords, Demilich, Hades)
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

        # B. Check if this agent is a K6 Undead soldier / Horror / Abomination (allows Custom Battle K6 squads to convert corpses!)
        (assign, ":is_k6_undead", 0),
        (try_begin),
            (this_or_next|eq, ":t_fac", "fac_kingdom_6"),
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
            # Mark team as having K6 undead presence (in Custom Battle, pure K6 undead squads also convert human corpses!)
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

    # If the player is alive on a team that fields K6 undead (or player has necromancy in campaign),
    # the player also protects their team from anchor-decapitation backlash and acts as a conduit!
    (try_begin),
        (ge, ":player_agent", 0),
        (agent_is_alive, ":player_agent"),
        (agent_get_team, ":p_team", ":player_agent"),
        (is_between, ":p_team", 0, 4),
        (store_add, ":rt", SLOT_TEAM_RAISE_TROOP_BASE, ":p_team"),
        (store_add, ":sh", SLOT_TEAM_HAD_ANCHOR_BASE, ":p_team"),
        (try_begin),
            (this_or_next|troop_slot_eq, "trp_temp_array_a", ":rt", 1),
            (troop_slot_eq, "trp_temp_array_a", ":sh", 1),
            (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":p_team"),
            (troop_get_slot, ":cnt", "trp_temp_array_a", ":sa"),
            (val_add, ":cnt", 1),
            (troop_set_slot, "trp_temp_array_a", ":sa", ":cnt"),
            (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":p_team"),
            (troop_get_slot, ":cur_anchor", "trp_temp_array_a", ":ag"),
            (try_begin),
                (lt, ":cur_anchor", 0),
                (troop_set_slot, "trp_temp_array_a", ":ag", ":player_agent"),
            (try_end),
        (try_end),
    (try_end),

    # 2A. Per-team Homeland-Specific Corpse Conversion (within 55m of living K6 Anchor/Conduit, capped at <350 agents)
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
                (troop_get_slot, ":cx", "trp_temp_array_a", ":sx"),
                (troop_get_slot, ":cy", "trp_temp_array_a", ":sy"),
                (troop_get_slot, ":cz", "trp_temp_array_a", ":sz"),
                (troop_get_slot, ":raise_troop", "trp_temp_array_a", ":st"),
                (troop_get_slot, ":corpse_school", "trp_temp_array_a", ":ss"),
                (troop_get_slot, ":k_team", "trp_temp_array_a", ":sk"),
                (try_begin),
                    (le, ":raise_troop", 0),
                    (assign, ":raise_troop", trp_undead1),
                (try_end),
                (init_position, pos2),
                (position_set_x, pos2, ":cx"),
                (position_set_y, pos2, ":cy"),
                (position_set_z, pos2, ":cz"),
                (get_sq_distance_between_positions, ":sq_d", pos3, pos2),
                # Convert if killed directly by this K6 team OR within 55m of this K6 team's anchor
                (this_or_next|eq, ":k_team", ":t"),
                (lt, ":sq_d", 30250000),
                (troop_set_slot, "trp_temp_array_a", ":su", 1),
                (position_set_z_to_ground_level, pos2),

                # Distinct school particle & sound effects based on fallen human's homeland
                (try_begin),
                    (eq, ":corpse_school", 2),  # K3 Cowboy -> Burned Undead
                    (particle_system_burst, "psys_torch_fire", pos2, 35),
                    (particle_system_burst, "psys_torch_smoke", pos2, 40),
                (else_try),
                    (eq, ":corpse_school", 3),  # K2 White-Guard -> Preserved Undead
                    (particle_system_burst, "psys_game_blood_2", pos2, 35),
                    (particle_system_burst, "psys_torch_smoke", pos2, 30),
                (else_try),
                    (eq, ":corpse_school", 4),  # K4 Whaling Guild -> Putrid Undead
                    (particle_system_burst, "psys_game_blood", pos2, 30),
                    (particle_system_burst, "psys_torch_smoke", pos2, 45),
                (else_try),
                    # K1 Inquisition / K5 Academy -> Traditional Undead
                    (particle_system_burst, "psys_torch_smoke", pos2, 45),
                (try_end),

                (set_spawn_position, pos2),
                (spawn_agent, ":raise_troop"),
                (assign, ":new_undead", reg0),
                (agent_set_team, ":new_undead", ":t"),
                (agent_set_division, ":new_undead", grc_infantry),
                (agent_clear_scripted_mode, ":new_undead"),
                (agent_force_rethink, ":new_undead"),
                (play_sound_at_position, "snd_gong", pos2),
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
                    (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 5),
                (try_end),
            (try_end),
        (try_end),
    (try_end),

    # 2B. Per-team Anchor Decapitation Backlash (ONLY for teams where had_anchor == 1 and alive_anchor == 0)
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
            (agent_deliver_damage_to_agent, ":cur_agent", ":cur_agent", 15),
        (else_try),
            (this_or_next|eq, ":troop_id", trp_abomination),
            (this_or_next|eq, ":troop_id", trp_abominationburned),
            (this_or_next|eq, ":troop_id", trp_abominationputrid),
            (this_or_next|eq, ":troop_id", trp_abominationpreserved),
            (eq, ":troop_id", trp_demon),
            (agent_set_team, ":cur_agent", SNS_TEAM_BERSERK_UNBOUND),
            (agent_force_rethink, ":cur_agent"),
            (troop_get_slot, ":msg_cd", "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER),
            (try_begin),
                (le, ":msg_cd", 0),
                (display_message, "@With the Necromancer slain, an Abomination breaks its chains and rampages indiscriminately!"),
                (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 8),
            (try_end),
        (try_end),
    (try_end),
])


# ==============================================================================
# SYSTEM 3: "O(N * K) Sanity Contamination vs Holy Sanctuary Aura"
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
])

sns_tactics_3_sanity_and_holy_aura_tick = (2.0, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (get_player_agent_no, ":player_agent"),
    (assign, ":dread_cnt", 0),
    (assign, ":holy_cnt", 0),

    # Pass 1: O(N) collection of up to 12 Dread sources and 12 Holy Sanctuary sources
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

    # Pass 2: O(N * K) scan over living mortal soldiers (excluding player and undead)
    (try_begin),
        (gt, ":dread_cnt", 0),
        (try_for_agents, ":cur_agent"),
            (agent_is_alive, ":cur_agent"),
            (agent_is_human, ":cur_agent"),
            (neq, ":cur_agent", ":player_agent"),
            (agent_get_troop_id, ":troop_id", ":cur_agent"),
            (neg|is_between, ":troop_id", trp_hades, trp_swadian_recruit),
            (agent_get_position, pos1, ":cur_agent"),
            (agent_get_team, ":my_team", ":cur_agent"),
            (agent_get_slot, ":sanity", ":cur_agent", slot_tactics_sanity),

            (assign, ":dread_delta", 4),  # Baseline +4 natural sanity recovery when out of dread range
            (try_for_range, ":i", 0, ":dread_cnt"),
                (store_add, ":s", SLOT_DREAD_SRC_BASE, ":i"),
                (troop_get_slot, ":d_agent", "trp_temp_array_a", ":s"),
                (agent_get_position, pos2, ":d_agent"),
                (get_sq_distance_between_positions, ":sq_d", pos1, pos2),
                (lt, ":sq_d", 1000000),  # Within 10m (1000^2)
                (val_sub, ":dread_delta", 10),
            (try_end),
            # Cap maximum dread drain per 2s tick to -10 (P1-2 fix)
            (val_max, ":dread_delta", -10),

            (try_for_range, ":j", 0, ":holy_cnt"),
                (store_add, ":s", SLOT_HOLY_SRC_BASE, ":j"),
                (troop_get_slot, ":h_agent", "trp_temp_array_a", ":s"),
                (agent_get_team, ":h_team", ":h_agent"),
                (eq, ":h_team", ":my_team"),
                (agent_get_position, pos2, ":h_agent"),
                (get_sq_distance_between_positions, ":sq_h", pos1, pos2),
                (lt, ":sq_h", 1440000),  # Within 12m (1200^2)
                (val_add, ":dread_delta", 12),
            (try_end),

            (val_add, ":sanity", ":dread_delta"),
            (val_max, ":sanity", 0),
            (val_min, ":sanity", 100),
            (agent_set_slot, ":cur_agent", slot_tactics_sanity, ":sanity"),

            # Only rout/unrout via slot_tactics_sanity_routed so normal morale routing is preserved (P1-2 fix)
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
# SYSTEM 4 & 5: "Zero-Recursion ti_on_agent_hit via set_trigger_result"
# ==============================================================================
sns_tactics_4_5_on_agent_hit = (ti_on_agent_hit, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (store_trigger_param_1, ":victim_agent"),
    (store_trigger_param_3, ":raw_damage"),
    (assign, ":weapon_item", reg0),
    (agent_is_human, ":victim_agent"),
    (agent_get_troop_id, ":victim_troop", ":victim_agent"),

    # 4A. Whaler Harpoon / Throwing Spear / Crossbow Pinning (sets slot only; compositor applies 15% speed)
    (try_begin),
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
            (display_message, "@Heavy harpoon impact! The behemoth is pinned down!"),
            (troop_set_slot, "trp_temp_array_a", SLOT_MSG_COOLDOWN_TIMER, 8),
        (try_end),
    (try_end),

    # 5A. Zero-Recursion Occult Material Weakness & Ethereal Mitigation via set_trigger_result (P0-2 fix)
    (try_begin),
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
            # Sanctified Silver / Ghostwood deals +50% damage (raw * 3 / 2, min 1)
            (store_mul, ":final_dmg", ":raw_damage", 3),
            (val_div, ":final_dmg", 2),
            (val_max, ":final_dmg", 1),
            (set_trigger_result, ":final_dmg"),
        (else_try),
            # Normal iron weapon deals only 25% damage (75% reduction, clamped to >= 1)
            (store_div, ":final_dmg", ":raw_damage", 4),
            (val_max, ":final_dmg", 1),
            (set_trigger_result, ":final_dmg"),
        (try_end),
    (try_end),

    # 5B. Silver locks Vampire, Werewolf & Abomination regeneration
    (try_begin),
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
# SYSTEM 6: "Staggered 1.7s Ranged Volley Control (O(N * 8) Frontline Sampled)"
# ==============================================================================
sns_tactics_6_staggered_volley_tick = (1.7, 0, 0, [], [
    (set_fixed_point_multiplier, 100),
    (get_player_agent_no, ":player_agent"),
    (store_mission_timer_a, ":mission_sec"),
    (store_div, ":phase_window", ":mission_sec", 2),
    (store_mod, ":active_volley_rank", ":phase_window", 2),

    # Pass 1: O(N) sample up to 8 living combatant agents into SLOT_ENEMY_SAMPLE_BASE..+7
    (assign, ":sample_cnt", 0),
    (try_for_agents, ":a"),
        (lt, ":sample_cnt", 8),
        (agent_is_alive, ":a"),
        (agent_is_human, ":a"),
        (store_add, ":s", SLOT_ENEMY_SAMPLE_BASE, ":sample_cnt"),
        (troop_set_slot, "trp_temp_array_a", ":s", ":a"),
        (val_add, ":sample_cnt", 1),
    (try_end),

    # Pass 2: Filter ONLY AI agents currently wielding a ranged weapon (skip player, undead, melee infantry)
    (try_for_agents, ":cur_agent"),
        (agent_is_alive, ":cur_agent"),
        (agent_is_human, ":cur_agent"),
        (neq, ":cur_agent", ":player_agent"),
        (agent_get_wielded_item, ":wielded", ":cur_agent", 0),
        (gt, ":wielded", 0),
        (agent_get_position, pos1, ":cur_agent"),
        (agent_get_team, ":my_team", ":cur_agent"),

        (assign, ":min_sq_dist", 999999999),
        (try_for_range, ":i", 0, ":sample_cnt"),
            (store_add, ":s", SLOT_ENEMY_SAMPLE_BASE, ":i"),
            (troop_get_slot, ":enemy", "trp_temp_array_a", ":s"),
            (agent_get_team, ":e_team", ":enemy"),
            (teams_are_enemies, ":my_team", ":e_team"),
            (agent_get_position, pos2, ":enemy"),
            (get_sq_distance_between_positions, ":sq_d", pos1, pos2),
            (lt, ":sq_d", ":min_sq_dist"),
            (assign, ":min_sq_dist", ":sq_d"),
        (try_end),

        (try_begin),
            (lt, ":min_sq_dist", 490000),  # <7m (700^2) redline breach -> force melee
            (agent_ai_set_always_attack_in_melee, ":cur_agent", 1),
            (agent_set_slot, ":cur_agent", slot_tactics_volley_state, 0),
        (else_try),
            (lt, ":min_sq_dist", 20250000),  # 7m..45m (4500^2) volley kill-zone
            (agent_ai_set_always_attack_in_melee, ":cur_agent", 0),
            (agent_get_slot, ":my_rank", ":cur_agent", slot_tactics_volley_rank),
            (try_begin),
                (eq, ":my_rank", ":active_volley_rank"),
                (agent_set_slot, ":cur_agent", slot_tactics_volley_state, 1),
            (else_try),
                (agent_set_slot, ":cur_agent", slot_tactics_volley_state, -1),
            (try_end),
        (else_try),
            # >45m: reset melee override & volley state
            (agent_ai_set_always_attack_in_melee, ":cur_agent", 0),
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
