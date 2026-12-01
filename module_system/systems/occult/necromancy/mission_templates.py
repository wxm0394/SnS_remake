# -*- coding: utf-8 -*-
"""
SnS_remake Subsystem 1: Necromancy, Regional Corpse Conversion & Anchor Backlash — Mission Templates
=====================================================================================================
Contains the actual Warband mission-template triggers and VFX/SFX/Slot constants for:
  - System 2 (`$g_cb_sys2_corpse_mode`): Four-School Homeland & Regional Bandit Corpse Conversion
    * School 1 (Traditional Undead `trp_undead1`): K1 Inquisition, K5 Academy, Forest Bandits,
      Mountain Bandits, Looters, Brigands, Rebels.
    * School 2 (Burned Undead `trp_burned1`): K3 Clockwork Western Frontier, Steppe Bandits,
      Comanche Ghost Raiders, Desert Bandits, Red-Mask Horsemen (`trp_black_khergit_horseman`).
    * School 3 (Preserved Undead `trp_preserved1`): K2 Tsar White-Guard, Siberian Taiga Bandits.
    * School 4 (Putrid Undead `trp_putrid1`): K4 Whaler Guild, Coastal Sea Raiders & Leaders.
  - System 3 (`$g_cb_sys3_anchor_backlash`): Master Necromancer Anchor Decapitation Backlash.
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
from core.shared_constants import (
    SLOT_CORPSE_FLAME_CURSOR,
    SLOT_CORPSE_ROAR_COOLDOWN,
    SLOT_CORPSE_FLAME_PROP_BASE,
    SLOT_CORPSE_FLAME_TIMER_BASE,
)

# Configurable K6 Corpse-School Particle VFX & Horror SFX Slots (Fel-Green Burst + 1815 Ground Flame + Demon Roar)
SNS_CORPSE_VFX_TRADITIONAL = "psys_sns_corpse_fel_pillar"   # 邪能绿冲天光柱
SNS_CORPSE_VFX_BURNED      = "psys_sns_corpse_fel_pillar"   # 邪能绿冲天光柱
SNS_CORPSE_VFX_PRESERVED   = "psys_sns_corpse_fel_pillar"   # 邪能绿冲天光柱
SNS_CORPSE_VFX_PUTRID      = "psys_sns_corpse_fel_pillar"   # 邪能绿冲天光柱
SNS_CORPSE_VFX_SHROUD      = "psys_sns_corpse_fel_miasma"   # 低空墨绿尸毒瘴烟（遮罩原尸消失）
SNS_CORPSE_VFX_SPARKS      = "psys_sns_corpse_fel_sparks"   # 邪能绿爆裂火星
SNS_CORPSE_VFX_FLAME       = "psys_sns_corpse_green_flame"  # 1815 绿色灯火火苗爆发
SNS_CORPSE_RISE_SOUND_1    = "snd_sns_corpse_demon_roar"    # 纯恶魔咆哮/深渊低吼（无英文台词）
SNS_CORPSE_RISE_SOUND_2    = "snd_avfx_bone_crunch"         # 尸骸骨骼扭曲折断爬起声

# Agent Slots Used by Necromancy & Anchor Backlash
slot_agent_cb_squad_id     = 89
slot_tactics_overdrive     = 92

# trp_temp_array_a Slots Used by Necromancy & Anchor Backlash
SLOT_MSG_COOLDOWN_TIMER       = 501
SLOT_TEAM_HAD_ANCHOR_BASE     = 530  # 530..533
SLOT_TEAM_ALIVE_ANCHOR_BASE   = 534  # 534..537
SLOT_TEAM_ANCHOR_AGENT_BASE   = 538  # 538..541
SLOT_TEAM_RAISE_TROOP_BASE    = 542  # 542..545

SLOT_CORPSE_RING_CURSOR       = 550
SLOT_CORPSE_X_BASE            = 552  # 552..567
SLOT_CORPSE_Y_BASE            = 568  # 568..583
SLOT_CORPSE_Z_BASE            = 584  # 584..599
SLOT_CORPSE_USED_BASE         = 600  # 600..615
SLOT_CORPSE_TROOP_BASE        = 660  # 660..675
SLOT_CORPSE_SCHOOL_BASE       = 676  # 676..691
SLOT_CORPSE_KILLER_TEAM_BASE  = 692  # 692..707
SLOT_CORPSE_AGENT_BASE        = 708  # 708..723

NECROMANCY_CORPSE_SCHOOLS = {
    1: ("Traditional Undead", "trp_undead1", SNS_CORPSE_VFX_TRADITIONAL),
    2: ("Burned Undead", "trp_burned1", SNS_CORPSE_VFX_BURNED),
    3: ("Preserved Undead", "trp_preserved1", SNS_CORPSE_VFX_PRESERVED),
    4: ("Putrid Undead", "trp_putrid1", SNS_CORPSE_VFX_PUTRID),
}

sns_tactics_2_record_corpse_on_death = (ti_on_agent_killed_or_wounded, 0, 0, [
    (gt, "$g_cb_sys2_corpse_mode", 0),
], [
    (set_fixed_point_multiplier, 100),
    (store_trigger_param_1, ":dead_agent"),
    (store_trigger_param_2, ":killer_agent"),
    (agent_is_human, ":dead_agent"),
    (agent_get_troop_id, ":dead_troop", ":dead_agent"),
    (troop_get_type, ":skin_type", ":dead_troop"),
    (lt, ":skin_type", 2),
    (store_troop_faction, ":dead_fac", ":dead_troop"),
    (neq, ":dead_fac", "fac_kingdom_6"),
    (neg|is_between, ":dead_troop", "trp_patchwork", "trp_infected1walker"),
    (neq, ":dead_troop", "trp_hades"),
    (neq, ":dead_troop", "trp_kraken"),
    (neq, ":dead_troop", trp_necro_walker),
    (neq, ":dead_troop", trp_irongolembleak_walker),

    (assign, ":corpse_school", 1),
    (assign, ":target_undead_troop", trp_undead1),
    (try_begin),
        # K3 Western Frontier & Desert Bandits (Cowboys, Steppe/Comanche Raiders, Desert Tomb-Raiders, Red-Mask Horsemen) -> Burned Undead (焚化亡魂)
        (this_or_next|eq, ":dead_fac", "fac_kingdom_3"),
        (this_or_next|is_between, ":dead_troop", "trp_khergit_tribesman", "trp_nord_recruit"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_3_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_3_pretender"),
        (this_or_next|is_between, ":dead_troop", "trp_knight_3_1", "trp_knight_4_1"),
        (this_or_next|eq, ":dead_troop", "trp_steppe_bandit"),
        (this_or_next|eq, ":dead_troop", "trp_comanche_ghost_raider"),
        (this_or_next|eq, ":dead_troop", "trp_desert_bandit"),
        (eq, ":dead_troop", "trp_black_khergit_horseman"),
        (assign, ":corpse_school", 2),
        (assign, ":target_undead_troop", trp_burned1),
    (else_try),
        # K2 White-Guard & Siberian Taiga Deserter-Bandits -> Preserved Undead (抗腐亡魂)
        (this_or_next|eq, ":dead_fac", "fac_kingdom_2"),
        (this_or_next|is_between, ":dead_troop", "trp_vaegir_recruit", "trp_khergit_tribesman"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_2_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_2_pretender"),
        (this_or_next|is_between, ":dead_troop", "trp_knight_2_1", "trp_knight_3_1"),
        (eq, ":dead_troop", "trp_taiga_bandit"),
        (assign, ":corpse_school", 3),
        (assign, ":target_undead_troop", trp_preserved1),
    (else_try),
        # K4 Whaler Guild & Coastal Sea Raiders (海贼/劫船人) -> Putrid Undead (腐烂亡魂)
        (this_or_next|eq, ":dead_fac", "fac_kingdom_4"),
        (this_or_next|is_between, ":dead_troop", "trp_nord_recruit", "trp_rhodok_tribesman"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_4_lord"),
        (this_or_next|eq, ":dead_troop", "trp_kingdom_4_pretender"),
        (this_or_next|is_between, ":dead_troop", "trp_knight_4_1", "trp_knight_5_1"),
        (this_or_next|eq, ":dead_troop", "trp_sea_raider"),
        (eq, ":dead_troop", "trp_sea_raider_leader"),
        (assign, ":corpse_school", 4),
        (assign, ":target_undead_troop", trp_putrid1),
    (else_try),
        # K1 Inquisition, K5 Academy, Forest Bandits (绿林矿坑匪), Mountain Bandits (山贼割喉党), Looters & Brigands -> Traditional Undead (普通死灵亡魂)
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

    # 0. Tick down & recycle expired 1815-style green ground flame props (12-slot ring pool, ~5.0s lifetime)
    (troop_get_slot, ":roar_cd", "trp_temp_array_a", SLOT_CORPSE_ROAR_COOLDOWN),
    (try_begin),
        (gt, ":roar_cd", 0),
        (val_sub, ":roar_cd", 1),
        (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_ROAR_COOLDOWN, ":roar_cd"),
    (try_end),
    (try_for_range, ":fi", 0, 12),
        (store_add, ":st_f", SLOT_CORPSE_FLAME_TIMER_BASE, ":fi"),
        (troop_get_slot, ":ft", "trp_temp_array_a", ":st_f"),
        (gt, ":ft", 0),
        (val_sub, ":ft", 1),
        (troop_set_slot, "trp_temp_array_a", ":st_f", ":ft"),
        (try_begin),
            (le, ":ft", 0),
            (store_add, ":sp_f", SLOT_CORPSE_FLAME_PROP_BASE, ":fi"),
            (troop_get_slot, ":f_prop", "trp_temp_array_a", ":sp_f"),
            (ge, ":f_prop", 0),
            (init_position, pos13),
            (position_set_z, pos13, -10000),
            (prop_instance_set_position, ":f_prop", pos13),
        (try_end),
    (try_end),

    (try_for_range, ":t", 0, 4),
        (store_add, ":sa", SLOT_TEAM_ALIVE_ANCHOR_BASE, ":t"),
        (store_add, ":ag", SLOT_TEAM_ANCHOR_AGENT_BASE, ":t"),
        (store_add, ":rt", SLOT_TEAM_RAISE_TROOP_BASE, ":t"),
        (troop_set_slot, "trp_temp_array_a", ":sa", 0),
        (troop_set_slot, "trp_temp_array_a", ":ag", -1),
        (troop_set_slot, "trp_temp_array_a", ":rt", 0),
    (try_end),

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
        (assign, ":max_sq_dist", 30250000),
        (assign, ":max_alive_cap", 320),
        (try_begin),
            (eq, "$g_cb_sys2_corpse_mode", 1),
            (assign, ":max_per_pulse", 1),
            (assign, ":max_sq_dist", 6250000),
            (assign, ":max_alive_cap", 180),
        (else_try),
            (eq, "$g_cb_sys2_corpse_mode", 3),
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

                # 1. Clean up original corpse on the ground (instant hide + banish underground + fade out)
                (try_begin),
                    (ge, ":dead_agent_id", 0),
                    (agent_is_active, ":dead_agent_id"),
                    (agent_set_visibility, ":dead_agent_id", 0),
                    (init_position, pos12),
                    (position_set_x, pos12, ":cx"),
                    (position_set_y, pos12, ":cy"),
                    (position_set_z, pos12, -10000),
                    (agent_set_position, ":dead_agent_id", pos12),
                    (agent_fade_out, ":dead_agent_id"),
                (try_end),

                (position_set_z_to_ground_level, pos2),

                # 1B. Replace vanished corpse with persistent 1815-style burning green flame (4~6s lifetime, 12-slot recycled pool)
                (copy_position, pos14, pos2),
                (position_move_z, pos14, 12),
                (troop_get_slot, ":f_cur", "trp_temp_array_a", SLOT_CORPSE_FLAME_CURSOR),
                (val_mod, ":f_cur", 12),
                (store_add, ":sp_f", SLOT_CORPSE_FLAME_PROP_BASE, ":f_cur"),
                (store_add, ":st_f", SLOT_CORPSE_FLAME_TIMER_BASE, ":f_cur"),
                (troop_get_slot, ":flame_prop", "trp_temp_array_a", ":sp_f"),
                (try_begin),
                    (ge, ":flame_prop", 0),
                    (prop_instance_set_position, ":flame_prop", pos14),
                (else_try),
                    (set_spawn_position, pos14),
                    (spawn_scene_prop, "spr_sns_corpse_green_flame_marker"),
                    (scene_prop_get_num_instances, ":num_fl", "spr_sns_corpse_green_flame_marker"),
                    (assign, ":flame_prop", -1),
                    (try_begin),
                        (gt, ":num_fl", 0),
                        (store_sub, ":last_fl", ":num_fl", 1),
                        (scene_prop_get_instance, ":flame_prop", "spr_sns_corpse_green_flame_marker", ":last_fl"),
                    (try_end),
                    (troop_set_slot, "trp_temp_array_a", ":sp_f", ":flame_prop"),
                (try_end),
                (troop_set_slot, "trp_temp_array_a", ":st_f", 2),
                (val_add, ":f_cur", 1),
                (val_mod, ":f_cur", 12),
                (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_FLAME_CURSOR, ":f_cur"),

                # 2. Trigger high-visibility 3-layer fel-green necromantic burst (miasma + rising pillar + sparks + green flame)
                (particle_system_burst, SNS_CORPSE_VFX_SHROUD, pos2, 40),
                (particle_system_burst, SNS_CORPSE_VFX_FLAME, pos14, 35),
                (particle_system_burst, SNS_CORPSE_VFX_SPARKS, pos14, 45),
                (try_begin),
                    (eq, ":corpse_school", 2),
                    (particle_system_burst, SNS_CORPSE_VFX_BURNED, pos14, 55),
                (else_try),
                    (eq, ":corpse_school", 3),
                    (particle_system_burst, SNS_CORPSE_VFX_PRESERVED, pos14, 55),
                (else_try),
                    (eq, ":corpse_school", 4),
                    (particle_system_burst, SNS_CORPSE_VFX_PUTRID, pos14, 55),
                (else_try),
                    (particle_system_burst, SNS_CORPSE_VFX_TRADITIONAL, pos14, 55),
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
                (troop_get_slot, ":roar_cd", "trp_temp_array_a", SLOT_CORPSE_ROAR_COOLDOWN),
                (try_begin),
                    (le, ":roar_cd", 0),
                    (play_sound_at_position, SNS_CORPSE_RISE_SOUND_1, pos2),
                    (troop_set_slot, "trp_temp_array_a", SLOT_CORPSE_ROAR_COOLDOWN, 1),
                (try_end),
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

    # 2B. SYSTEM 3 ($g_cb_sys3_anchor_backlash): Anchor Decapitation Backlash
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

NECROMANCY_MISSION_TEMPLATE_TRIGGERS = (
    sns_tactics_2_record_corpse_on_death,
    sns_tactics_2_necro_raise_and_anchor_check,
)


def get_mission_template_triggers() -> tuple:
    return NECROMANCY_MISSION_TEMPLATE_TRIGGERS
