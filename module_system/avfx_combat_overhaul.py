# -*- coding: utf-8 -*-
"""
AVFX 4-Pack Combat Audio / VFX / Gore / Subjective Death-Cam / Physical Decapitation Overhaul
100% Native Warband 1.174 (ZERO WSE opcodes, ZERO overworld menu coupling, 100% portable for reverse-migration!)

Contains:
  1. Fine-grained ti_on_agent_hit audio & particle differentiation:
     - Bullet vs Arrow/Bolt impact separation (ricochet sparks vs ballistic flesh vs wet arrow shaft)
     - Attacker race (being hit BY Demon/Undead vs Ghost/Wraith vs Human)
     - Victim race (hitting Human vs Corporeal Undead/Skeleton vs Incorporeal Ghost)
     - Holy/Firearm vs Demon/Undead sanctifying spark feedback
     - Heavy steel melee armor glance clang + sparks
  2. 1257AD PHE 1.9 Physical Decapitation + AWOIAF Decapitation Blood Fountain:
     - Safe itp_unique itm_avfx_invisible_head (never drops in loot!)
     - Human (skin 0..1) -> bloody tumbling head + arterial blood fountain
     - Corporeal Undead/Skeleton (skin 2..3) -> tumbling skull + bone ash + dark ichor
     - Incorporeal Ghost (skin 4..5) & K6 Bosses -> immune to decapitation
     - 28m player proximity + max 22 dynamic heads/battle performance cap
  3. FEOD Subjective First-Person Player Death Fall Camera:
     - Tracks hb_head (bone 9) for 2.6s as player collapses to the ground
     - Instant release on Tab / Space / F or automatically at 2.6s (never locks camera!)
"""
from header_common import *
from header_items import *
from header_mission_templates import *
from header_operations import *
from header_triggers import *
from ID_items import *
from ID_particle_systems import *
from ID_scene_props import *
from ID_sounds import *
from ID_troops import *

# Isolated agent slots (verified free: formations_v5 uses 60..78, native uses 80)
slot_agent_avfx_last_dmg_type = 81  # 1=slash/heavy melee decap, 2=shotgun skull-crush, 3=heavy firearm bullet skull-crush
slot_agent_avfx_last_dmg_val = 82   # last damage dealt
slot_agent_avfx_decapitated = 83    # 1 = already decapitated / skull-crushed
slot_agent_avfx_last_attacker = 84  # attacker agent_id for close-range skull-crush distance check

AVFX_BONE_HEAD = 9  # Native Warband human skeleton head bone (hb_head)

# Battle templates where ALL 3 systems (audio/VFX + decapitation + subjective death cam) run:
AVFX_BATTLE_TEMPLATES = {
    "lead_charge",
    "village_attack_bandits",
    "village_raid",
    "besiege_inner_battle_castle",
    "besiege_inner_battle_town_center",
    "castle_attack_walls_defenders_sally",
    "castle_attack_walls_belfry",
    "castle_attack_walls_ladder",
    "sneak_caught_fight",
    "quick_battle_battle",
    "quick_battle_siege",
    "bandit_lair",
    "alley_fight",
    "back_alley_kill_local_merchant",
    "back_alley_revolt",
    "lab_skirmish",
    "test_battle_01",
}

# 1. Mission Init Trigger (reset per-battle decapitation counter & death cam state)
avfx_battle_init = (
    ti_before_mission_start, 0, 0, [],
    [
        (assign, "$g_avfx_decap_count", 0),
        (assign, "$g_avfx_deathcam_state", 0),    # 0=alive/idle, 1=falling subjective cam, 2=finished/released
        (assign, "$g_avfx_deathcam_end_ms", 0),
        (assign, "$g_avfx_was_first_person", 0),
    ]
)

# 2. Fine-Grained Combat Hit Audio + VFX Differentiation Trigger
avfx_on_agent_hit = (
    ti_on_agent_hit, 0, 0, [],
    [
        (store_trigger_param_1, ":victim"),
        (store_trigger_param_2, ":attacker"),
        (store_trigger_param_3, ":damage"),
        (assign, ":missile_item", reg0),

        (try_begin),
            (ge, ":victim", 0),
            (agent_is_human, ":victim"),
            (gt, ":damage", 0),

            # Record damage value, attacker & kill-category (1=melee decap, 2=shotgun blast, 3=firearm bullet)
            (agent_set_slot, ":victim", slot_agent_avfx_last_dmg_val, ":damage"),
            (agent_set_slot, ":victim", slot_agent_avfx_last_attacker, ":attacker"),
            (assign, ":is_slash_melee", 0),
            (assign, ":dmg_cat", 0),
            (try_begin),
                (ge, ":attacker", 0),
                (agent_get_wielded_item, ":w_itm", ":attacker", 0),
                (gt, ":w_itm", 0),
                (try_begin),
                    # Catch BOTH direct bullet hits AND cone agent_deliver_damage_to_agent hits from shotguns!
                    (this_or_next|eq, ":w_itm", "itm_vaeg_trench_shotgun"),
                    (this_or_next|eq, ":w_itm", "itm_kherg_shotgun8"),
                    (this_or_next|eq, ":w_itm", "itm_kherg_m1897_shotgun"),
                    (this_or_next|eq, ":w_itm", "itm_kherg_handcannon_shotgun"),
                    (this_or_next|eq, ":w_itm", "itm_kherg_lord_coach_shotgun"),
                    (this_or_next|eq, ":w_itm", "itm_inns_bw_double_barrel_shotgun"),
                    (this_or_next|eq, ":w_itm", "itm_inns_bw_shotgun_sawnoff"),
                    (this_or_next|eq, ":w_itm", "itm_inns_bw_shotgun_handcannon"),
                    (this_or_next|eq, ":w_itm", "itm_inns_be_shotgun_winchester_m1897"),
                    (this_or_next|eq, ":w_itm", "itm_wf_shotgun8"),
                    (this_or_next|eq, ":w_itm", "itm_wf_sawnoffshotgun"),
                    (eq, ":w_itm", "itm_swad_plasma_shotgun"),
                    (assign, ":dmg_cat", 2),
                (else_try),
                    (lt, ":missile_item", 0),
                    (item_get_type, ":w_type", ":w_itm"),
                    (this_or_next|eq, ":w_type", itp_type_one_handed_wpn),
                    (this_or_next|eq, ":w_type", itp_type_two_handed_wpn),
                    (eq, ":w_type", itp_type_polearm),
                    (assign, ":is_slash_melee", 1),
                    (assign, ":dmg_cat", 1),
                (try_end),
            (try_end),
            (try_begin),
                (eq, ":dmg_cat", 0),
                (gt, ":missile_item", 0),
                (item_get_type, ":m_chk_type", ":missile_item"),
                (eq, ":m_chk_type", itp_type_bullets),
                (assign, ":dmg_cat", 3),
            (try_end),
            (agent_set_slot, ":victim", slot_agent_avfx_last_dmg_type, ":dmg_cat"),

            # Determine Victim & Attacker skins: 0..1=Human, 2..3=Corporeal Undead/Demon, 4..5=Incorporeal Ghost
            (agent_get_troop_id, ":v_trp", ":victim"),
            (troop_get_type, ":v_skin", ":v_trp"),
            (assign, ":a_skin", 0),
            (try_begin),
                (ge, ":attacker", 0),
                (agent_is_human, ":attacker"),
                (agent_get_troop_id, ":a_trp", ":attacker"),
                (troop_get_type, ":a_skin", ":a_trp"),
            (try_end),
            (get_player_agent_no, ":player_agent"),

            # --- LAYER A: RANGED IMPACT SEPARATION (BULLET vs ARROW/BOLT) ---
            (assign, ":is_bullet", 0),
            (try_begin),
                (gt, ":missile_item", 0),
                (item_get_type, ":m_type", ":missile_item"),
                (try_begin),
                    (eq, ":m_type", itp_type_bullets),
                    (assign, ":is_bullet", 1),
                    (try_begin),
                        # Heavy armor deflection / low-damage bullet -> metallic ricochet + bright sparks!
                        (le, ":damage", 18),
                        (play_sound_at_position, "snd_avfx_bullet_ric", pos0),
                        (particle_system_burst, "psys_avfx_gun_sparks", pos0, 12),
                    (else_try),
                        # High-energy ballistic penetration -> crisp crack + dust/smoke puff!
                        (play_sound_at_position, "snd_avfx_bullet_flesh", pos0),
                        (particle_system_burst, "psys_avfx_musket_hit", pos0, 8),
                    (try_end),
                (else_try),
                    (this_or_next|eq, ":m_type", itp_type_arrows),
                    (eq, ":m_type", itp_type_bolts),
                    # Distinct wet meaty arrow/bolt shaft impact (never mixed with gunshot ricochet!)
                    (play_sound_at_position, "snd_avfx_arrow_flesh", pos0),
                (try_end),
            (else_try),
                # Heavy melee steel-on-armor glance -> metallic ring + sparks!
                (eq, ":is_slash_melee", 1),
                (le, ":damage", 10),
                (store_random_in_range, ":sp_roll", 0, 100),
                (lt, ":sp_roll", 42),
                (play_sound_at_position, "snd_avfx_metal_clang_heavy", pos0),
                (particle_system_burst, "psys_avfx_gun_sparks", pos0, 10),
            (try_end),

            # --- LAYER B: BEING HIT BY DEMON/UNDEAD vs GHOST vs HUMAN (Attacker Dimension) ---
            (try_begin),
                (ge, ":a_skin", 4),
                # Attacked by Incorporeal Ghost/Wraith -> chilling shriek/hiss + ectoplasm
                (store_random_in_range, ":r_ga", 0, 100),
                (this_or_next|eq, ":victim", ":player_agent"),
                (lt, ":r_ga", 50),
                (play_sound_at_position, "snd_avfx_ghost_att", pos0),
                (particle_system_burst, "psys_avfx_ghost_mist", pos0, 6),
            (else_try),
                (ge, ":a_skin", 2),
                # Attacked by Corporeal Demon/Undead/Horror -> eldritch claw roar + dark corrupted mist
                (store_random_in_range, ":r_da", 0, 100),
                (this_or_next|eq, ":victim", ":player_agent"),
                (lt, ":r_da", 38),
                (play_sound_at_position, "snd_avfx_demon_att", pos0),
                (particle_system_burst, "psys_avfx_undead_ichor", pos0, 6),
            (try_end),

            # --- LAYER C: HITTING HUMAN vs CORPOREAL UNDEAD/DEMON vs GHOST (Victim Dimension) ---
            (try_begin),
                (ge, ":v_skin", 4),
                # Hitting Incorporeal Ghost/Wraith -> spectral dissipation wail + dark smoke (zero meat sound!)
                (play_sound_at_position, "snd_avfx_ghost_hit", pos0),
                (particle_system_burst, "psys_avfx_darkness", pos0, 8),
            (else_try),
                (ge, ":v_skin", 2),
                # Hitting Corporeal Undead/Skeleton/Demon -> crisp bone crunch OR fiend hurt + bone-ash dust!
                (store_random_in_range, ":r_uh", 0, 100),
                (try_begin),
                    (lt, ":r_uh", 55),
                    (play_sound_at_position, "snd_avfx_bone_crunch", pos0),
                (else_try),
                    (play_sound_at_position, "snd_avfx_demon_hit", pos0),
                (try_end),
                (particle_system_burst, "psys_avfx_skeleton_blood", pos0, 9),
                # Firearm / Holy Smite vs Demon bonus feedback!
                (try_begin),
                    (eq, ":is_bullet", 1),
                    (particle_system_burst, "psys_avfx_holy_blade", pos0, 8),
                    (store_random_in_range, ":r_hs", 0, 100),
                    (lt, ":r_hs", 32),
                    (play_sound_at_position, "snd_avfx_holy_smite", pos0),
                (try_end),
            (else_try),
                # Hitting Human (0..1): FEOD heavy gore blood burst on critical/high-damage strikes!
                (ge, ":damage", 40),
                (particle_system_burst, "psys_avfx_boom_blood", pos0, 10),
            (try_end),
        (try_end),
    ]
)

# 3. 1257AD Physical Decapitation + Close-Range Shotgun/Firearm Skull-Crush Gore (with all 4 SnS Safety Guards!)
avfx_on_agent_killed_decap = (
    ti_on_agent_killed_or_wounded, 0, 0, [],
    [
        (store_trigger_param_1, ":victim"),
        (store_trigger_param_3, ":is_wounded"),

        (try_begin),
            # Guard 1: Must be an actual kill (not KO), human skeleton, not already decapitated/crushed
            (eq, ":is_wounded", 0),
            (ge, ":victim", 0),
            (agent_is_human, ":victim"),
            (agent_slot_eq, ":victim", slot_agent_avfx_decapitated, 0),

            # Guard 2: Skin & Boss filtering (Incorporeal Ghosts & K6 Bosses are immune!)
            (agent_get_troop_id, ":v_trp", ":victim"),
            (troop_get_type, ":v_skin", ":v_trp"),
            (lt, ":v_skin", 4),
            (neq, ":v_trp", "trp_kingdom_6_lord"),
            (neq, ":v_trp", "trp_knight_6_14"),
            (neq, ":v_trp", "trp_knight_6_15"),
            (neq, ":v_trp", "trp_knight_6_16"),
            (neq, ":v_trp", "trp_knight_6_17"),

            (agent_get_slot, ":dmg_cat", ":victim", slot_agent_avfx_last_dmg_type),
            (agent_get_slot, ":dmg", ":victim", slot_agent_avfx_last_dmg_val),

            (try_begin),
                # --- PATH A: Melee Slash Physical Decapitation (rolling severed head + AWOIAF blood fountain) ---
                (eq, ":dmg_cat", 1),
                (ge, ":dmg", 32),

                # Probability: 35% on standard lethal slash (32..54 dmg), 68% on brutal overkill (>= 55 dmg)
                (store_random_in_range, ":d_roll", 0, 100),
                (assign, ":do_decap", 0),
                (try_begin),
                    (ge, ":dmg", 55),
                    (lt, ":d_roll", 68),
                    (assign, ":do_decap", 1),
                (else_try),
                    (lt, ":d_roll", 35),
                    (assign, ":do_decap", 1),
                (try_end),
                (eq, ":do_decap", 1),

                # Execute Decapitation!
                (agent_set_slot, ":victim", slot_agent_avfx_decapitated, 1),
                # Guard 3: itp_unique itm_avfx_invisible_head hides head cleanly & NEVER drops in loot!
                (agent_equip_item, ":victim", "itm_avfx_invisible_head"),

                # Get exact head bone world position (hb_head = 9, world=1)
                (agent_get_bone_position, pos1, ":victim", AVFX_BONE_HEAD, 1),

                # Neck burst VFX & Audio split by race (Human arterial fountain vs Undead bone-ash!)
                (try_begin),
                    (lt, ":v_skin", 2),
                    (particle_system_burst, "psys_avfx_decap_blood", pos1, 24),
                    (particle_system_burst, "psys_avfx_boom_blood", pos1, 14),
                    (play_sound_at_position, "snd_avfx_decap_slice", pos1),
                (else_try),
                    (particle_system_burst, "psys_avfx_skeleton_blood", pos1, 22),
                    (particle_system_burst, "psys_avfx_undead_ichor", pos1, 16),
                    (play_sound_at_position, "snd_avfx_bone_crunch", pos1),
                (try_end),

                # Guard 4: Proximity (<= 28m from player) & Battlefield Cap (< 22 dynamic heads) for 60 FPS safety!
                (lt, "$g_avfx_decap_count", 22),
                (get_player_agent_no, ":player_agent"),
                (ge, ":player_agent", 0),
                (agent_get_position, pos2, ":player_agent"),
                (get_distance_between_positions, ":dist_cm", pos1, pos2),
                (le, ":dist_cm", 2800),

                (set_spawn_position, pos1),
                (assign, ":head_prop_type", "spr_avfx_skeleton_head_dynamic"),
                (try_begin),
                    (eq, ":v_skin", 0),
                    (assign, ":head_prop_type", "spr_avfx_head_dynamic_male"),
                (else_try),
                    (eq, ":v_skin", 1),
                    (assign, ":head_prop_type", "spr_avfx_head_dynamic_female"),
                (try_end),
                (spawn_scene_prop, ":head_prop_type"),
                (assign, ":head_prop", -1),
                (scene_prop_get_num_instances, ":num_hp", ":head_prop_type"),
                (try_begin),
                    (gt, ":num_hp", 0),
                    (store_sub, ":last_hp", ":num_hp", 1),
                    (scene_prop_get_instance, ":head_prop", ":head_prop_type", ":last_hp"),
                (try_end),
                (val_add, "$g_avfx_decap_count", 1),

                # Apply crisp physical knock-off impulse so the severed head arcs & rolls realistically!
                (try_begin),
                    (ge, ":head_prop", 0),
                    (prop_instance_dynamics_set_properties, ":head_prop", 220, 0, 0),
                    (store_random_in_range, ":imp_x", -160, 160),
                    (store_random_in_range, ":imp_y", -160, 160),
                    (store_random_in_range, ":imp_z", 340, 520),
                    (init_position, pos3),
                    (position_set_x, pos3, ":imp_x"),
                    (position_set_y, pos3, ":imp_y"),
                    (position_set_z, pos3, ":imp_z"),
                    (prop_instance_dynamics_apply_impulse, ":head_prop", pos3),
                (try_end),
            (else_try),
                # --- PATH B: Close-Range Shotgun / Heavy Firearm Skull-Crush Gore (obliterated head, massive blood mist + bone crunch, NO intact head!) ---
                (this_or_next|eq, ":dmg_cat", 2),
                (eq, ":dmg_cat", 3),
                (agent_get_slot, ":last_atk", ":victim", slot_agent_avfx_last_attacker),
                (ge, ":last_atk", 0),
                (agent_is_active, ":last_atk"),
                (agent_get_position, pos1, ":victim"),
                (agent_get_position, pos2, ":last_atk"),
                (get_distance_between_positions, ":shot_dist_cm", pos1, pos2),

                (assign, ":do_crush", 0),
                (store_random_in_range, ":c_roll", 0, 100),
                (try_begin),
                    # Shotgun (K2 Carpathian M1882 Trench Shotgun & other shotguns): high chance within 15m!
                    (eq, ":dmg_cat", 2),
                    (try_begin),
                        (le, ":shot_dist_cm", 1000),
                        (lt, ":c_roll", 78),
                        (assign, ":do_crush", 1),
                    (else_try),
                        (le, ":shot_dist_cm", 1500),
                        (lt, ":c_roll", 45),
                        (assign, ":do_crush", 1),
                    (try_end),
                (else_try),
                    # Heavy rifle / pistol overkill at close range (<= 12m, >= 55 dmg): 55% skull-crush!
                    (eq, ":dmg_cat", 3),
                    (le, ":shot_dist_cm", 1200),
                    (ge, ":dmg", 55),
                    (lt, ":c_roll", 55),
                    (assign, ":do_crush", 1),
                (try_end),
                (eq, ":do_crush", 1),

                # Obliterate head (hide with itp_unique invisible head — DO NOT spawn intact rolling head!)
                (agent_set_slot, ":victim", slot_agent_avfx_decapitated, 1),
                (agent_equip_item, ":victim", "itm_avfx_invisible_head"),
                (agent_get_bone_position, pos1, ":victim", AVFX_BONE_HEAD, 1),

                (try_begin),
                    (lt, ":v_skin", 2),
                    # Massive crimson gore mist + lingering blood fog + bone/meat debris (FEOD + WotW + WSC)
                    (particle_system_burst, "psys_avfx_feod_blood_boom", pos1, 18),
                    (particle_system_burst, "psys_avfx_wotw_blood_decap", pos1, 26),
                    (particle_system_burst, "psys_avfx_wotw_blood_spray", pos1, 32),
                    (particle_system_burst, "psys_avfx_wsc_musket_hit_debris", pos1, 12),
                    (play_sound_at_position, "snd_avfx_bone_crunch", pos1),
                    (play_sound_at_position, "snd_avfx_bullet_flesh", pos1),
                (else_try),
                    # Corporeal Undead/Skeleton skull shatter -> bone ash cloud + flying skull shards
                    (particle_system_burst, "psys_avfx_skeleton_blood", pos1, 28),
                    (particle_system_burst, "psys_avfx_undead_ichor", pos1, 18),
                    (particle_system_burst, "psys_avfx_wsc_musket_hit_debris", pos1, 16),
                    (play_sound_at_position, "snd_avfx_bone_crunch", pos1),
                (try_end),
            (try_end),
        (try_end),
    ]
)

# 4. FEOD Subjective First-Person Player Death Fall Camera (100% Native 1.174, auto-releases after 2.6s or on Tab/Space/F!)
avfx_subjective_player_death_cam = (
    0.0, 0, 0, [],
    [
        (neq, "$g_avfx_deathcam_state", 2),
        (get_player_agent_no, ":player_agent"),
        (ge, ":player_agent", 0),
        (try_begin),
            (eq, "$g_avfx_deathcam_state", 0),
            # Wait until player goes down (dead or knocked unconscious)
            (neg|agent_is_alive, ":player_agent"),
            (assign, "$g_avfx_was_first_person", 0),
            (try_begin),
                (is_camera_in_first_person),
                (assign, "$g_avfx_was_first_person", 1),
            (try_end),
            (store_mission_timer_a_msec, ":now_ms"),
            (store_add, "$g_avfx_deathcam_end_ms", ":now_ms", 2600),
            (assign, "$g_avfx_deathcam_state", 1),
            (mission_cam_set_mode, 1, 0, 0),
            (agent_get_bone_position, pos1, ":player_agent", AVFX_BONE_HEAD, 1),
            (position_move_z, pos1, 8, 1),
            (mission_cam_set_position, pos1),
        (else_try),
            (eq, "$g_avfx_deathcam_state", 1),
            (store_mission_timer_a_msec, ":now_ms"),
            (try_begin),
                # Release cleanly after 2.6s OR immediately if player presses Tab / Space / F
                (this_or_next|ge, ":now_ms", "$g_avfx_deathcam_end_ms"),
                (this_or_next|key_clicked, key_tab),
                (this_or_next|key_clicked, key_space),
                (key_clicked, key_f),
                (assign, "$g_avfx_deathcam_state", 2),
                (mission_cam_set_mode, 0, 800, 0),
                (try_begin),
                    (eq, "$g_avfx_was_first_person", 1),
                    (set_camera_in_first_person, 1),
                (try_end),
            (else_try),
                # Track player's falling head bone every frame (subjective ground-collapse POV!)
                (agent_get_bone_position, pos1, ":player_agent", AVFX_BONE_HEAD, 1),
                (position_move_z, pos1, 8, 1),
                (position_move_y, pos1, 6, 1),
                # Gentle natural roll as body collapses
                (store_sub, ":rem_ms", "$g_avfx_deathcam_end_ms", ":now_ms"),
                (store_sub, ":elapsed", 2600, ":rem_ms"),
                (store_div, ":roll_deg", ":elapsed", 55),  # smoothly tilts ~0 -> 45 deg
                (val_min, ":roll_deg", 45),
                (position_rotate_y, pos1, ":roll_deg"),
                (mission_cam_set_position, pos1),
            (try_end),
        (try_end),
    ]
)

AVFX_ALL_BATTLE_TRIGGERS = [
    avfx_battle_init,
    avfx_on_agent_hit,
    avfx_on_agent_killed_decap,
    avfx_subjective_player_death_cam,
]


def merge_avfx_mission_templates(mission_templates):
    """Idempotently inject AVFX combat audio/VFX, decapitation, and subjective death-cam into all battle MTs."""
    injected = 0
    for mt in mission_templates:
        mt_name = mt[0]
        if mt_name in AVFX_BATTLE_TEMPLATES:
            triggers = mt[5]
            if avfx_battle_init not in triggers:
                triggers.extend(AVFX_ALL_BATTLE_TRIGGERS)
                injected += 1
    return injected
