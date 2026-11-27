# Formations AI v5 by Motomataru
# rel. 02/12/2016

#Team Data
slot_team_faction                       = 1
slot_team_starting_x                    = 2
slot_team_starting_y                    = 3
slot_team_reinforcement_stage           = 4

#Reset with every call of Store_Battlegroup_Data
slot_team_size                          = 5
slot_team_adj_size                      = 6 #cavalry double counted for AI considerations
slot_team_num_infantry                  = 7	#class counts
slot_team_num_archers                   = 8
slot_team_num_cavalry                   = 9
slot_team_level                         = 10
slot_team_avg_zrot                      = 11
slot_team_avg_x                         = 12
slot_team_avg_y                         = 13

#Battlegroup slots (1 for each of 9 divisions). A "battlegroup" is uniquely defined by team and division
slot_team_d0_size                       = 14
slot_team_d0_percent_ranged             = 23
slot_team_d0_percent_throwers           = 32
slot_team_d0_low_ammo                   = 41
slot_team_d0_level                      = 50
slot_team_d0_armor                      = 59
slot_team_d0_weapon_length              = 68
slot_team_d0_swung_weapon_length        = 77
slot_team_d0_front_weapon_length        = 86
slot_team_d0_front_agents               = 95	#for calculating slot_team_d0_front_weapon_length
slot_team_d0_is_fighting                = 104
slot_team_d0_enemy_supporting_melee     = 113
slot_team_d0_closest_enemy              = 122
slot_team_d0_closest_enemy_dist         = 131	#for calculating slot_team_d0_closest_enemy
slot_team_d0_closest_enemy_special      = 140	#tracks non-cavalry for AI infantry division, infantry for AI archer division
slot_team_d0_closest_enemy_special_dist = 149	#for calculating slot_team_d0_closest_enemy_special
slot_team_d0_avg_x                      = 158
slot_team_d0_avg_y                      = 167
slot_team_d0_avg_zrot                   = 176
#End Reset Group

slot_team_d0_type                       = 185
sdt_infantry   = 0
sdt_archer     = 1
sdt_cavalry    = 2
sdt_polearm    = 3
sdt_skirmisher = 4
sdt_harcher    = 5
sdt_support    = 6
sdt_bodyguard  = 7
sdt_unknown    = -1

slot_team_d0_formation                  = 194
formation_none      = 0
formation_default   = 1
formation_ranks     = 2
formation_shield    = 3
formation_wedge     = 4
formation_square    = 5

#Native formation modes
#Constants actually correspond to number of "Stand Closer" commands required by WB to create formation
#Extended to 5 line for WFaS
formation_1_row    = 0
formation_2_row    = -1
formation_3_row    = -2
formation_4_row    = -3
formation_5_row    = -4

slot_team_d0_formation_space            = 203	#number of extra 50cm spaces currently in use
slot_team_d0_move_order                 = 212	#now used only for player divisions
slot_team_d0_fclock                     = 221	#now used only for player divisions
slot_team_d0_first_member               = 230	#-1 if division not in formation
slot_team_d0_prev_first_member          = 239
slot_team_d0_speed_limit                = 248
slot_team_d0_percent_in_place           = 257
slot_team_d0_destination_x              = 266
slot_team_d0_destination_y              = 275
slot_team_d0_destination_zrot           = 284
slot_team_d0_target_team                = 293	#targeted battlegroup (team ID)
slot_team_d0_target_division            = 302	#targeted battlegroup (division ID)
slot_team_d0_formation_num_ranks        = 311
slot_team_d0_exists                     = 320
#NEXT                                   = 329
#Battlegroup slots end

reset_team_stats_begin = slot_team_size  
reset_team_stats_end   = slot_team_d0_type

minimum_ranged_ammo = 3	#below this not considered ranged type troop

#Formation tweaks (VC shieldwall parameters)
formation_minimum_spacing	= 47	#VC historical shieldwall spacing (47cm, shoulder-to-shoulder)
formation_minimum_spacing_horse_length	= 300
formation_minimum_spacing_horse_width	= 200
formation_start_spread_out	= 2	#extra 50cm spacings for ease of movement for new formations
formation_min_foot_troops	= 13	#VC minimum to make foot formation
formation_min_cavalry_troops	= 5	#minimum to make cavalry wedge
formation_native_ai_use_formation = 1
formation_delay_for_spawn	= .4	#used for M&B 1.011 implementation
formation_reequip	= 1	#VC enabled: auto-equips shield + 1H in front ranks & long polearms in rear ranks (noswing swap is safely stubbed out)
formation_reform_interval	= 2 #seconds
formation_rethink_for_formations_only	= 0
AI_charge_distance	= 2000

#Other constants (not tweaks)
Third_Max_Weapon_Length = 220 // 3
Km_Per_Hour_To_Cm = formation_reform_interval * 100000 // 3600
Reform_Trigger_Modulus = formation_reform_interval * 2	#trigger is half-second
Top_Speed	= 13
Far_Away	= 1000000

#positions used through formations and AI triggers
Current_Pos     = 34	#pos34
Speed_Pos       = 36	#pos36
Target_Pos      = 37	#pos37
Enemy_Team_Pos  = 38	#pos38
Temp_Pos        = 39	#pos39

#keys used for old M&B
from header_triggers import *
key_for_ranks       = key_j
key_for_shieldwall  = key_k
key_for_wedge       = key_l
key_for_square      = key_semicolon
key_for_undo        = key_u

#Hold Over There Command Tracking
HOT_no_order           = 0
HOT_F1_pressed         = 1
HOT_F1_held            = 2

#Team Slots SEE SECTION

scratch_team = 7	#Should be used just for above slots. If you use it, check for conflicts.

WB_Implementation   = 0
WFaS_Implementation = 1
Native_Formations_Implementation = WB_Implementation

#Other slots
#use faction slots to remember information between battles
slot_faction_d0_mem_formation           = 200
slot_faction_d0_mem_formation_space     = 209
slot_faction_d0_mem_relative_x_flag     = 218
slot_faction_d0_mem_relative_y          = 227
#NEXT                                   = 236

#the following applied only to infantry in formation
slot_agent_formation_rank      = 50
slot_agent_inside_formation    = 51
slot_agent_nearest_enemy_agent = 52
slot_agent_new_division        = 53
slot_agent_positioned          = 54

# TLD Tactical Weapon & Mounted Skirmisher AI isolated agent slots (>= 60, SnS-safe!)
slot_agent_tld_lance           = 60
slot_agent_tld_spear           = 61
slot_agent_tld_mounted_ranged  = 62
slot_agent_tld_ha_state        = 63
slot_agent_tld_breakout_until  = 64

# TLD Single-Soldier Combat AI & Morale isolated agent slots (65..78)
slot_agent_tick_check_time     = 65
slot_agent_period_reset_time   = 66
slot_agent_aim_overridden      = 67
slot_agent_horse_agent         = 68
slot_agent_rider_agent         = 69
slot_agent_is_free_of_pathing  = 70
slot_agent_hp_shield           = 71
slot_agent_hp_shield_active    = 72
slot_agent_hp_shield_status    = 73
slot_agent_morale_modifier     = 74
slot_agent_flee_chance         = 75
slot_agent_routed              = 76
slot_agent_is_running_away     = 77
slot_agent_target_entry_point  = 78

# TLD Skirmish order isolated team slots (330..338 for divisions 0..8)
slot_team_skirmish_d0          = 330

# TLD Morale & Cohesion System constants
tld_morale_rout_enemies        = 45
tld_morale_rout_allies         = -45
tld_morale_formation_bonus     = 10
tld_morale_leader_bonus        = 15
tld_morale_constant            = 1
base_morale                    = 25
leadership_bonus               = 3
max_coherence                  = 100
base_check                     = 25
agent_check                    = 5

slot_item_alternate            = 90	#table between swing/noswing versions of same weapon

#Battle Phases
BP_Ready  = 0
BP_Init   = 1
BP_Deploy = 2
BP_Setup  = 3
BP_Jockey = 4
BP_Duel   = 5
BP_Fight  = 6

#Presentations Constants Moto chief
Screen_Border_Width = 24
Screen_Width = 1024-Screen_Border_Width
Screen_Height = 768-Screen_Border_Width
Screen_Text_Height = 35
Screen_Checkbox_Height_Adj = 4
Screen_Numberbox_Width = 64
Screen_Title_Height = Screen_Height-Screen_Border_Width-Screen_Text_Height
Screen_Check_Box_Dimension = 20
Screen_Undistort_Width_Num = 7  #distortion midway between 1024x768 and 1366x768 -- things will appear a little narrow on thin screens and vice versa
Screen_Undistort_Width_Den = 8

#Bit switches for global $first_time for keeping track of what has been done at least once in a given game
# first_time_death_camera    = 0x001
# first_time_strategy_camera = 0x002
# first_time_game_rules      = 0x004
# first_time_available       = 0x008
# first_time_available       = 0x010
# first_time_available       = 0x020
# first_time_available       = 0x040
# first_time_load_main_party = 0x080  #this used in reverse
# first_time_cam_battle      = 0x100
first_time_hold_F1         = 0x200
first_time_formations      = 0x400

Outfit_Thorax_Length = 60  #length dark ages human thorax
Outfit_Fast_Weapon_Speed = 100

mission_tpl_are_all_agents_spawned     = 1943   # (mission_tpl_are_all_agents_spawned), #agents >300 may keep spawning after ti_after_mission_start (still fires .1 second too early)

