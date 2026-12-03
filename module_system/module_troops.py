import random

from header_common import *
from header_items import *
from header_troops import *
from header_skills import *
from ID_factions import *
from ID_items import *
from ID_scenes import *

####################################################################################################################
#  Each troop contains the following fields:
#  1) Troop id (string): used for referencing troops in other files. The prefix trp_ is automatically added before each troop-id .
#  2) Troop name (string).
#  3) Plural troop name (string).
#  4) Troop flags (int). See header_troops.py for a list of available flags
#  5) Scene (int) (only applicable to heroes) For example: scn_reyvadin_castle|entry(1) puts troop in reyvadin castle's first entry point
#  6) Reserved (int). Put constant "reserved" or 0.
#  7) Faction (int)
#  8) Inventory (list): Must be a list of items
#  9) Attributes (int): Example usage:
#           str_6|agi_6|int_4|cha_5|level(5)
# 10) Weapon proficiencies (int): Example usage:
#           wp_one_handed(55)|wp_two_handed(90)|wp_polearm(36)|wp_archery(80)|wp_crossbow(24)|wp_throwing(45)
#     The function wp(x) will create random weapon proficiencies close to value x.
#     To make an expert archer with other weapon proficiencies close to 60 you can use something like:
#           wp_archery(160) | wp(60)
# 11) Skills (int): See header_skills.py to see a list of skills. Example:
#           knows_ironflesh_3|knows_power_strike_2|knows_athletics_2|knows_riding_2
# 12) Face code (int): You can obtain the face code by pressing ctrl+E in face generator screen
# 13) Face code (int)(2) (only applicable to regular troops, can be omitted for heroes):
#     The game will create random faces between Face code 1 and face code 2 for generated troops
# 14) Troop image (string): If this variable is set, the troop will use an image rather than its 3D visual during the conversations
#  town_1   Sargoth
#  town_2   Tihr
#  town_3   Veluca
#  town_4   Suno
#  town_5   Jelkala
#  town_6   Praven
#  town_7   Uxkhal
#  town_8   Reyvadin
#  town_9   Khudan
#  town_10  Tulga
#  town_11  Curaw
#  town_12  Wercheg
#  town_13  Rivacheg
#  town_14  Halmar
####################################################################################################################

# Some constant and function declarations to be used below... 
# wp_one_handed () | wp_two_handed () | wp_polearm () | wp_archery () | wp_crossbow () | wp_throwing ()
def wp(x):
  n = 0
  r = 10 + int(x / 10)
#  n |= wp_one_handed(x + random.randrange(r))
#  n |= wp_two_handed(x + random.randrange(r))
#  n |= wp_polearm(x + random.randrange(r))
#  n |= wp_archery(x + random.randrange(r))
#  n |= wp_crossbow(x + random.randrange(r))
#  n |= wp_throwing(x + random.randrange(r))
  n |= wp_one_handed(x)
  n |= wp_two_handed(x)
  n |= wp_polearm(x)
  n |= wp_archery(x)
  n |= wp_crossbow(x)
  n |= wp_throwing(x)
  return n

def wpe(m,a,c,t):
   n = 0
   n |= wp_one_handed(m)
   n |= wp_two_handed(m)
   n |= wp_polearm(m)
   n |= wp_archery(a)
   n |= wp_crossbow(c)
   n |= wp_throwing(t)
   return n

def wpex(o,w,p,a,c,t):
   n = 0
   n |= wp_one_handed(o)
   n |= wp_two_handed(w)
   n |= wp_polearm(p)
   n |= wp_archery(a)
   n |= wp_crossbow(c)
   n |= wp_throwing(t)
   return n
   
def wp_melee(x):
  n = 0
  r = 10 + int(x / 10)
#  n |= wp_one_handed(x + random.randrange(r))
#  n |= wp_two_handed(x + random.randrange(r))
#  n |= wp_polearm(x + random.randrange(r))
  n |= wp_one_handed(x + 20)
  n |= wp_two_handed(x)
  n |= wp_polearm(x + 10)
  return n

#Skills
knows_common = knows_riding_1|knows_trade_2|knows_inventory_management_2|knows_prisoner_management_1|knows_leadership_1
knows_common_multiplayer = knows_trade_10|knows_inventory_management_10|knows_prisoner_management_10|knows_leadership_10|knows_spotting_10|knows_pathfinding_10|knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10
def_attrib = str_7 | agi_5 | int_4 | cha_4
def_attrib_multiplayer = int_30 | cha_30



knows_lord_1 = knows_riding_3|knows_trade_2|knows_inventory_management_2|knows_tactics_4|knows_prisoner_management_4|knows_leadership_7

knows_warrior_npc = knows_weapon_master_2|knows_ironflesh_1|knows_athletics_1|knows_power_strike_2|knows_riding_2|knows_shield_1|knows_inventory_management_2
knows_merchant_npc = knows_riding_2|knows_trade_3|knows_inventory_management_3 #knows persuasion
knows_tracker_npc = knows_weapon_master_1|knows_athletics_2|knows_spotting_2|knows_pathfinding_2|knows_tracking_2|knows_ironflesh_1|knows_inventory_management_2

lord_attrib = str_20|agi_20|int_20|cha_20|level(38)

knight_attrib_1 = str_15|agi_14|int_8|cha_16|level(22)
knight_attrib_2 = str_16|agi_16|int_10|cha_18|level(26)
knight_attrib_3 = str_18|agi_17|int_12|cha_20|level(30)
knight_attrib_4 = str_19|agi_19|int_13|cha_22|level(35)
knight_attrib_5 = str_20|agi_20|int_15|cha_25|level(41)
knight_skills_1 = knows_riding_3|knows_ironflesh_2|knows_power_strike_3|knows_athletics_1|knows_tactics_2|knows_prisoner_management_1|knows_leadership_3
knight_skills_2 = knows_riding_4|knows_ironflesh_3|knows_power_strike_4|knows_athletics_2|knows_tactics_3|knows_prisoner_management_2|knows_leadership_5
knight_skills_3 = knows_riding_5|knows_ironflesh_4|knows_power_strike_5|knows_athletics_3|knows_tactics_4|knows_prisoner_management_2|knows_leadership_6
knight_skills_4 = knows_riding_6|knows_ironflesh_5|knows_power_strike_6|knows_athletics_4|knows_tactics_5|knows_prisoner_management_3|knows_leadership_7
knight_skills_5 = knows_riding_7|knows_ironflesh_6|knows_power_strike_7|knows_athletics_5|knows_tactics_6|knows_prisoner_management_3|knows_leadership_9

#These face codes are generated by the in-game face generator.
#Enable edit mode and press ctrl+E in face generator screen to obtain face codes.


reserved = 0

no_scene = 0

swadian_face_younger_1 = 0x0000000000000001124000000020000000000000001c00800000000000000000
swadian_face_young_1   = 0x0000000400000001124000000020000000000000001c00800000000000000000
swadian_face_middle_1  = 0x0000000800000001124000000020000000000000001c00800000000000000000
swadian_face_old_1     = 0x0000000d00000001124000000020000000000000001c00800000000000000000
swadian_face_older_1   = 0x0000000fc0000001124000000020000000000000001c00800000000000000000

swadian_face_younger_2 = 0x00000000000062c76ddcdf7feefbffff00000000001efdbc0000000000000000
swadian_face_young_2   = 0x00000003c00062c76ddcdf7feefbffff00000000001efdbc0000000000000000
swadian_face_middle_2  = 0x00000007c00062c76ddcdf7feefbffff00000000001efdbc0000000000000000
swadian_face_old_2     = 0x0000000bc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000
swadian_face_older_2   = 0x0000000fc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000

vaegir_face_younger_1 = 0x0000000000000001124000000020000000000000001c00800000000000000000
vaegir_face_young_1   = 0x0000000400000001124000000020000000000000001c00800000000000000000
vaegir_face_middle_1  = 0x0000000800000001124000000020000000000000001c00800000000000000000
vaegir_face_old_1     = 0x0000000d00000001124000000020000000000000001c00800000000000000000
vaegir_face_older_1   = 0x0000000fc0000001124000000020000000000000001c00800000000000000000

vaegir_face_younger_2 = 0x000000003f00230c4deeffffffffffff00000000001efff90000000000000000
vaegir_face_young_2   = 0x00000003bf00230c4deeffffffffffff00000000001efff90000000000000000
vaegir_face_middle_2  = 0x00000007bf00230c4deeffffffffffff00000000001efff90000000000000000
vaegir_face_old_2     = 0x0000000cbf00230c4deeffffffffffff00000000001efff90000000000000000
vaegir_face_older_2   = 0x0000000ff100230c4deeffffffffffff00000000001efff90000000000000000

khergit_face_younger_1 = 0x0000000009003109207000000000000000000000001c80470000000000000000
khergit_face_young_1   = 0x00000003c9003109207000000000000000000000001c80470000000000000000
khergit_face_middle_1  = 0x00000007c9003109207000000000000000000000001c80470000000000000000
khergit_face_old_1     = 0x0000000b89003109207000000000000000000000001c80470000000000000000
khergit_face_older_1   = 0x0000000fc9003109207000000000000000000000001c80470000000000000000

khergit_face_younger_2 = 0x000000003f0061cd6d7ffbdf9df6ebee00000000001ffb7f0000000000000000
khergit_face_young_2   = 0x00000003bf0061cd6d7ffbdf9df6ebee00000000001ffb7f0000000000000000
khergit_face_middle_2  = 0x000000077f0061cd6d7ffbdf9df6ebee00000000001ffb7f0000000000000000
khergit_face_old_2     = 0x0000000b3f0061cd6d7ffbdf9df6ebee00000000001ffb7f0000000000000000
khergit_face_older_2   = 0x0000000fff0061cd6d7ffbdf9df6ebee00000000001ffb7f0000000000000000

nord_face_younger_1 = 0x0000000000000001124000000020000000000000001c00800000000000000000
nord_face_young_1   = 0x0000000400000001124000000020000000000000001c00800000000000000000
nord_face_middle_1  = 0x0000000800000001124000000020000000000000001c00800000000000000000
nord_face_old_1     = 0x0000000d00000001124000000020000000000000001c00800000000000000000
nord_face_older_1   = 0x0000000fc0000001124000000020000000000000001c00800000000000000000

nord_face_younger_2 = 0x00000000310023084deeffffffffffff00000000001efff90000000000000000
nord_face_young_2   = 0x00000003b10023084deeffffffffffff00000000001efff90000000000000000
nord_face_middle_2  = 0x00000008310023084deeffffffffffff00000000001efff90000000000000000
nord_face_old_2     = 0x0000000c710023084deeffffffffffff00000000001efff90000000000000000
nord_face_older_2   = 0x0000000ff10023084deeffffffffffff00000000001efff90000000000000000

rhodok_face_younger_1 = 0x0000000009002003140000000000000000000000001c80400000000000000000
rhodok_face_young_1   = 0x0000000449002003140000000000000000000000001c80400000000000000000
rhodok_face_middle_1  = 0x0000000849002003140000000000000000000000001c80400000000000000000
rhodok_face_old_1     = 0x0000000cc9002003140000000000000000000000001c80400000000000000000
rhodok_face_older_1   = 0x0000000fc9002003140000000000000000000000001c80400000000000000000

rhodok_face_younger_2 = 0x00000000000062c76ddcdf7feefbffff00000000001efdbc0000000000000000
rhodok_face_young_2   = 0x00000003c00062c76ddcdf7feefbffff00000000001efdbc0000000000000000
rhodok_face_middle_2  = 0x00000007c00062c76ddcdf7feefbffff00000000001efdbc0000000000000000
rhodok_face_old_2     = 0x0000000bc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000
rhodok_face_older_2   = 0x0000000fc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000

man_face_younger_1 = 0x0000000000000001124000000020000000000000001c00800000000000000000
man_face_young_1   = 0x0000000400000001124000000020000000000000001c00800000000000000000
man_face_middle_1  = 0x0000000800000001124000000020000000000000001c00800000000000000000
man_face_old_1     = 0x0000000d00000001124000000020000000000000001c00800000000000000000
man_face_older_1   = 0x0000000fc0000001124000000020000000000000001c00800000000000000000

man_face_younger_2 = 0x000000003f0052064deeffffffffffff00000000001efff90000000000000000
man_face_young_2   = 0x00000003bf0052064deeffffffffffff00000000001efff90000000000000000
man_face_middle_2  = 0x00000007bf0052064deeffffffffffff00000000001efff90000000000000000
man_face_old_2     = 0x0000000bff0052064deeffffffffffff00000000001efff90000000000000000
man_face_older_2   = 0x0000000fff0052064deeffffffffffff00000000001efff90000000000000000

merchant_face_1    = man_face_young_1
merchant_face_2    = man_face_older_2

woman_face_1    = 0x0000000000000001000000000000000000000000001c00000000000000000000
woman_face_2    = 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000

swadian_woman_face_1 = 0x0000000180102006124925124928924900000000001c92890000000000000000
swadian_woman_face_2 = 0x00000001bf1000061db6d75db6b6dbad00000000001c92890000000000000000

khergit_woman_face_1 = 0x0000000180103006124925124928924900000000001c92890000000000000000
khergit_woman_face_2 = 0x00000001af1030025b6eb6dd6db6dd6d00000000001eedae0000000000000000

refugee_face1 = woman_face_1
refugee_face2 = woman_face_2
girl_face1    = woman_face_1
girl_face2    = woman_face_2

mercenary_face_1 = 0x0000000000000000000000000000000000000000001c00000000000000000000
mercenary_face_2 = 0x0000000cff00730b6db6db6db7fbffff00000000001efffe0000000000000000

vaegir_face1  = vaegir_face_young_1
vaegir_face2  = vaegir_face_older_2

bandit_face1  = man_face_young_1
bandit_face2  = man_face_older_2

undead_face1  = 0x00000000002000000000000000000000
undead_face2  = 0x000000000020010000001fffffffffff

#NAMES:
#

tf_guarantee_all = tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_shield|tf_guarantee_ranged
tf_guarantee_all_wo_ranged = tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_shield


troops = [
  ["player","Player","Player",tf_hero|tf_unmoveable_in_party_window,no_scene,reserved,fac_player_faction,
   [itm_test_harpoon, itm_lab_harpoon_throwing, itm_lab_mini_harpoon_gun, itm_lab_harpoon_bolts,
    itm_flintlock_pistol, itm_cartridges, itm_leather_jacket, itm_leather_gloves, itm_leather_boots],
   str_5|agi_5|int_4|cha_4|level(15),wp(15),0,0x000000018000000136db6db6db6db6db00000000001db6db0000000000000000],
  ["multiplayer_profile_troop_male","multiplayer_profile_troop_male","multiplayer_profile_troop_male", tf_hero|tf_guarantee_all, 0, 0,fac_commoners,
   [itm_leather_jerkin, itm_leather_boots],
   0, 0, 0, 0x000000018000000136db6db6db6db6db00000000001db6db0000000000000000],
  ["multiplayer_profile_troop_female","multiplayer_profile_troop_female","multiplayer_profile_troop_female", tf_hero|tf_female|tf_guarantee_all, 0, 0,fac_commoners,
   [itm_tribal_warrior_outfit, itm_leather_boots],
   0, 0, 0, 0x000000018000000136db6db6db6db6db00000000001db6db0000000000000000],
  ["temp_troop","Temp Troop","Temp Troop",tf_hero,no_scene,reserved,fac_commoners,[],def_attrib,0,knows_common|knows_inventory_management_10,0],
##  ["game","Game","Game",tf_hero,no_scene,reserved,fac_commoners,[],def_attrib,0,knows_common,0],
##  ["unarmed_troop","Unarmed Troop","Unarmed Troops",tf_hero,no_scene,reserved,fac_commoners,[itm_arrows,itm_short_bow],def_attrib|str_14,0,knows_common|knows_power_draw_2,0],

####################################################################################################################
# Troops before this point are hardwired into the game and their order should not be changed!
####################################################################################################################
  ["find_item_cheat","find_item_cheat","find_item_cheat",tf_hero|tf_is_merchant,no_scene,reserved,fac_commoners,[],def_attrib,0,knows_common|knows_inventory_management_10,0],
  ["random_town_sequence","Random Town Sequence","Random Town Sequence",tf_hero,no_scene,reserved,fac_commoners,[],def_attrib,0,knows_common|knows_inventory_management_10,0],
  ["tournament_participants","Tournament Participants","Tournament Participants",tf_hero,no_scene,reserved,fac_commoners,[],def_attrib,0,knows_common|knows_inventory_management_10,0],
  ["tutorial_maceman","Maceman","Maceman",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_tutorial_club,itm_leather_jerkin,itm_hide_boots],
   str_6|agi_6|level(1),wp(50),knows_common,mercenary_face_1,mercenary_face_2],
  ["tutorial_archer","Archer","Archer",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged,no_scene,reserved,fac_commoners,
   [itm_tutorial_short_bow,itm_tutorial_arrows,itm_linen_tunic,itm_hide_boots],
   str_6|agi_6|level(5),wp(100),knows_common|knows_power_draw_4,mercenary_face_1,mercenary_face_2],
  ["tutorial_swordsman","Swordsman","Swordsman",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_tutorial_sword,itm_leather_vest,itm_hide_boots],
   str_6|agi_6|level(5),wp(80),knows_common,mercenary_face_1,mercenary_face_2],

  ["novice_fighter","Novice Fighter","Novice Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_6|agi_6|level(5),wp(60),knows_common,mercenary_face_1, mercenary_face_2],
  ["regular_fighter","Regular Fighter","Regular Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_8|agi_8|level(11),wp(90),knows_common|knows_ironflesh_1|knows_power_strike_1|knows_athletics_1|knows_riding_1|knows_shield_2,mercenary_face_1, mercenary_face_2],
  ["veteran_fighter","Veteran Fighter","Veteran Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,0,fac_commoners,
   [itm_hide_boots],
   str_10|agi_10|level(17),wp(110),knows_common|knows_ironflesh_3|knows_power_strike_2|knows_athletics_2|knows_riding_2|knows_shield_3,mercenary_face_1, mercenary_face_2],
  ["champion_fighter","Champion Fighter","Champion Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_12|agi_11|level(22),wp(140),knows_common|knows_ironflesh_4|knows_power_strike_3|knows_athletics_3|knows_riding_3|knows_shield_4,mercenary_face_1, mercenary_face_2],

  ["arena_training_fighter_1","Novice Fighter","Novice Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_6|agi_6|level(5),wp(60),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_2","Novice Fighter","Novice Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_7|agi_6|level(7),wp(70),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_3","Regular Fighter","Regular Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_8|agi_7|level(9),wp(80),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_4","Regular Fighter","Regular Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_8|agi_8|level(11),wp(90),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_5","Regular Fighter","Regular Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_9|agi_8|level(13),wp(100),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_6","Veteran Fighter","Veteran Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_10|agi_9|level(15),wp(110),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_7","Veteran Fighter","Veteran Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_10|agi_10|level(17),wp(120),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_8","Veteran Fighter","Veteran Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_11|agi_10|level(19),wp(130),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_9","Champion Fighter","Champion Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_12|agi_11|level(21),wp(140),knows_common,mercenary_face_1, mercenary_face_2],
  ["arena_training_fighter_10","Champion Fighter","Champion Fighters",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_hide_boots],
   str_12|agi_12|level(23),wp(150),knows_common,mercenary_face_1, mercenary_face_2],

  ["cattle","Cattle","Cattle",0,no_scene,reserved,fac_neutral, [], def_attrib|level(1),wp(60),0,mercenary_face_1, mercenary_face_2],


#soldiers:
#This troop is the troop marked as soldiers_begin
  ["farmer","Tenant Farmer","Tenant Farmers",tf_guarantee_armor|tf_guarantee_boots,no_scene,reserved,fac_commoners,
   [itm_bn_farmer_tool, itm_vaeg_civ_fura_b, itm_vaeg_peasant_b, itm_wf_blue_hose],str_8|agi_5|int_4|cha_4|level(4),wp_one_handed(55) | wp_polearm(60),knows_common,man_face_middle_1,man_face_old_2],
  ["townsman","Gaslight Labourer","Gaslight Labourers",tf_guarantee_boots|tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_bw_sp_candle_outfit_blue, itm_inns_pc_gibson_spanner, itm_ve_civilian_hat4d, itm_bn_townsman_shoes],def_attrib|level(6),wp_one_handed(65) | wp_two_handed(65),knows_common,mercenary_face_1,mercenary_face_2],
  ["watchman","Night Watchman","Night Watchmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged,no_scene,reserved,fac_commoners,
   [itm_ext_be_lou_infantry3, itm_empire_poleaxe2, itm_wsc_crossbow, itm_k5_inq_salt_bolts, itm_ve_civilian_hat4c, itm_empire_shoes],str_8|agi_5|int_4|cha_4|level(9),wp_one_handed(80) | wp_polearm(85) | wp_crossbow(95),knows_common|knows_shield_1,mercenary_face_1,mercenary_face_2],
  ["caravan_guard","Stagecoach Guard","Stagecoach Guards",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_helmet|tf_guarantee_ranged,no_scene,0,fac_commoners,
   [itm_kherg_ranger_duster_br, itm_inns_bw_double_barrel_shotgun, itm_inns_bw_buckshot_ammo, itm_pirate_sword3, itm_wf_cavalry_hat_a, itm_wf_leather_boots, itm_wf_standardbred_chestnut],def_attrib|level(14),wp_one_handed(95) | wp_firearm(115),knows_common|knows_riding_3|knows_ironflesh_1|knows_shield_3,mercenary_face_1,mercenary_face_2],
  ["mercenary_swordsman","Landsknecht","Landsknechts",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,no_scene,reserved,fac_commoners,
   [itm_empire_greatsword, itm_empire_halberd1, itm_bw_sp_vitzland_helmet_landansquet_1, itm_bw_sp_vitzland_helmet_landansquet_2, itm_empire_shoes2],str_13|agi_5|int_4|cha_4|level(20),wp_one_handed(125) | wp_two_handed(145) | wp_polearm(140),knows_common|knows_riding_3|knows_ironflesh_3|knows_shield_3|knows_power_strike_3,mercenary_face_1,mercenary_face_2],
  ["hired_blade","Doppelsoldner","Doppelsoldners",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet,no_scene,reserved,fac_commoners,
   [itm_ext_mundus_bnw_armour_hr, itm_empire_sword_two_handed_a, itm_empire_poleaxe1, itm_empire_warhammer, itm_bw_sp_vitzland_helmet_landansquet_3, itm_bw_sp_union_gauntlets, itm_empire_shoes3],str_14|agi_5|int_4|cha_4|level(25),wp_one_handed(150) | wp_two_handed(170) | wp_polearm(165),knows_common|knows_riding_3|knows_athletics_5|knows_shield_5|knows_power_strike_5|knows_ironflesh_5,mercenary_face_1,mercenary_face_2],
  ["mercenary_crossbowman","Guild Crossbowman","Guild Crossbowmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_helmet|tf_guarantee_shield,no_scene,reserved,fac_commoners,
   [itm_empire_ferlangen_armour, itm_k5_inq_iron_crossbow, itm_k5_inq_heavy_salt_bolts, itm_empire_med_shield3, itm_empire_med_shield5, itm_pirate_cutlass, itm_bw_sp_dominion_infantry_helmet, itm_splinted_leather_greaves2],str_9|agi_5|int_4|cha_4|level(19),wp_one_handed(100) | wp_crossbow(145),knows_common|knows_athletics_5|knows_shield_1,mercenary_face_1,mercenary_face_2],
  ["mercenary_horseman","Reiter","Reiters",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,no_scene,reserved,fac_commoners,
   [itm_ext_mundus_breastplate_black, itm_gothic_hv_flintlock_witch, itm_wf_cartridges_5, itm_empire_bastard_sword_a, itm_empire_helm2, itm_whn_w_vampiredarkboots, itm_bandit_horse_b],str_9|agi_5|int_4|cha_4|level(20),wp_one_handed(120) | wp_two_handed(115) | wp_firearm(125),knows_common|knows_riding_4|knows_ironflesh_3|knows_shield_2|knows_power_strike_3,mercenary_face_1,mercenary_face_2],
  ["mercenary_cavalry","Black Reiter","Black Reiters",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_ranged,no_scene,reserved,fac_commoners,
   [itm_ext_mundus_gothic_black_plate, itm_gothic_hv_dual_witch, itm_wf_cartridges_5, itm_empire_warhammer4, itm_sword_empire_c_long, itm_bw_sp_dominion_cavalry_helmet, itm_plate_mittens2, itm_gothic_hv_vampire_greaves2, itm_gothic_hv_vampire_hunter2],str_14|agi_5|int_4|cha_4|level(25),wp_one_handed(145) | wp_two_handed(140) | wp_firearm(150),knows_common|knows_riding_5|knows_ironflesh_4|knows_shield_5|knows_power_strike_4,mercenary_face_1,mercenary_face_2],
  ["mercenaries_end","mercenaries_end","mercenaries_end",0,no_scene,reserved,fac_commoners,
   [],
   def_attrib|level(4),wp(60),knows_common,mercenary_face_1, mercenary_face_2],

#peasant - retainer - footman - man-at-arms -  knight
  ["swadian_recruit","Puritan Nitre-Mine Ascetic","Puritan Nitre-Mine Ascetics",tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_kingdom_1,
   [itm_k5_inq_ascetic_black_garb, itm_dac_black_hood, itm_dac_pilgrim_hood, itm_gothic_hv_witchhuntboots, itm_k1_inq_burning_torch],str_9|agi_5|int_4|cha_4|level(4),wp_one_handed(65) | wp_two_handed(65) | wp_polearm(75) | wp_crossbow(60),knows_common,swadian_face_younger_1,swadian_face_middle_2],
  ["swadian_militia","Salem Pike Watchman","Salem Pike Watchmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_bw_sp_throd_robe_theocracy, itm_gothic_hv_witchhunt, itm_gothic_hv_witchhunt2, itm_gothic_hv_witchhuntboots, itm_k5_inq_chapel_board_shield, itm_k5_inq_blackwood_pavise, itm_bw_sp_throd_flag, itm_k5_inq_puritan_billhook, itm_k5_inq_salem_halberd_a],str_9|agi_7|int_5|cha_5|level(9),wp_one_handed(85) | wp_two_handed(85) | wp_polearm(100) | wp_crossbow(65),knows_common,swadian_face_young_1,swadian_face_old_2],
  ["swadian_footman","Blackwood Abbey Discipline Halberdier","Blackwood Abbey Discipline Halberdiers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_kingdom_1,
   [itm_bw_sp_nomen_robe_3, itm_k5_inq_puritan_masked_hat_b, itm_gothic_hv_master_witchhunt, itm_bw_sp_vitzland_salet_heavy_2, itm_bw_sp_dominion_gauntlets, itm_gothic_hv_vampire_gauntlets, itm_gothic_hv_witchhuntboots, itm_k5_inq_blackwood_pavise, itm_k5_inq_cross_board_shield, itm_k1_inq_scripture_tome_shield, itm_k5_inq_salem_halberd_a, itm_k5_inq_salem_halberd_b, itm_gothic_hv_vampire_mace2],str_12|def_attrib|level(14),wp_one_handed(105) | wp_two_handed(110) | wp_polearm(130) | wp_crossbow(70),knows_common|knows_ironflesh_2|knows_shield_2|knows_athletics_2|knows_power_strike_2,swadian_face_young_1,swadian_face_old_2],
  ["swadian_infantry","Nitre-Mine Chainsaw Heavy Protector","Nitre-Mine Chainsaw Heavy Protectors",tf_guarantee_shield|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_1,
   [itm_ext_mundus_acb1_body, itm_k5_inq_winged_iron_sallet, itm_bw_sp_throd_hood_theocracy, itm_bw_sp_vitzland_salet_guard, itm_gothic_hv_vampire_gauntlets, itm_inns_pc_zona_engineer_gauntlet, itm_gothic_hv_witchhuntboots, itm_gothic_hv_vampire_black_greaves, itm_k5_inq_st_raban_tower_shield, itm_k5_inq_silver_engraved_pavise, itm_k1_inq_scripture_tome_shield, itm_k1_inq_steam_chainsaw_halberd, itm_k5_inq_silver_wing_partisan, itm_bw_sp_sledgehammer_small],str_16|def_attrib|level(20),wp_one_handed(130) | wp_two_handed(145) | wp_polearm(165) | wp_crossbow(75),knows_common|knows_riding_3|knows_ironflesh_2|knows_power_strike_2|knows_shield_3|knows_athletics_3,swadian_face_middle_1,swadian_face_old_2],
  ["swadian_sergeant","Solomon Holy-Fire Purifier Inquisitor","Solomon Holy-Fire Purifier Inquisitors",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_1,
   [itm_k1_inq_holy_phosphorus_ammo, itm_k1_inq_holy_phosphorus_flamer, itm_gothic_hv_vampire_mace, itm_bw_sp_throd_church_guard_1, itm_bw_sp_vitzland_salet_guard_2, itm_gothic_hv_master_witchhunt, itm_k1_inq_plague_beak_gauntlets, itm_gothic_hv_vampire_black_greaves, itm_gothic_hv_witchhuntboots],str_16|def_attrib|level(25),wp_one_handed(155) | wp_two_handed(170) | wp_polearm(190) | wp_firearm(185),knows_common|knows_shield_4|knows_ironflesh_4|knows_power_strike_4|knows_athletics_4,swadian_face_middle_1,swadian_face_older_2],
  ["swadian_skirmisher","Inquisition Salt-Bolt Crossbowman","Inquisition Salt-Bolt Crossbowmen",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_bw_sp_nomen_robe_4, itm_k5_inq_puritan_masked_hat_a, itm_k5_inq_puritan_masked_hat_b, itm_gothic_hv_vampire_gauntlets, itm_gothic_hv_witchhuntboots, itm_k5_inq_blackwood_pavise, itm_k5_inq_cross_board_shield, itm_k5_inq_death_warden_xbow, itm_k5_inq_vh_arbalest, itm_k5_inq_heavy_salt_bolts, itm_k1_inq_sulfur_censer_bomb, itm_gothic_hv_witch_rapier],str_10|agi_5|int_4|cha_4|level(14),wp_one_handed(95) | wp_two_handed(80) | wp_polearm(80) | wp_crossbow(130) | wp_throwing(115),knows_common|knows_riding_2|knows_athletics_1|knows_power_throw_2,swadian_face_young_1,swadian_face_middle_2],
  ["swadian_crossbowman","Salem Saint-Silver Witch-Hunter Rifleman","Salem Saint-Silver Witch-Hunter Riflemen",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_k5_inq_executioner_coat, itm_bw_sp_throd_hood, itm_k5_inq_puritan_masked_hat_b, itm_gothic_hv_master_witchhunt, itm_bw_sp_dominion_gauntlets, itm_gothic_hv_vampire_gauntlets, itm_gothic_hv_witchhuntboots, itm_gothic_hv_vampire_black_greaves, itm_k5_inq_st_raban_tower_shield, itm_k1_inq_scripture_tome_shield, itm_k1_girandoni_air_rifle, itm_k5_inq_silver_bullets, itm_gothic_hv_witch_rapier, itm_whn_lotd_arming_sword],str_16|agi_5|int_4|cha_4|level(19),wp_one_handed(115) | wp_two_handed(95) | wp_polearm(95) | wp_crossbow(140) | wp_firearm(165),knows_common|knows_riding_2|knows_ironflesh_1|knows_athletics_1,swadian_face_young_1,swadian_face_old_2],
  ["swadian_sharpshooter","Solomon Starlight Grand Inquisitor Arbalest","Solomon Starlight Grand Inquisitor Arbalests",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_bw_sp_nomen_robe_2, itm_k1_plague_doctor_hat_b, itm_gothic_hv_vampire_gauntlets, itm_inns_pc_zona_engineer_h_gauntlet, itm_gothic_hv_vampire_black_greaves, itm_gothic_hv_witchhuntboots, itm_k5_inq_silver_engraved_pavise, itm_k5_inq_solomon_cross_shield, itm_k1_inq_scripture_tome_shield, itm_k5_inq_van_helsing_xbow, itm_k5_inq_mettenheim_arbalest, itm_k5_inq_master_silver_bolts, itm_k5_inq_silver_bolts, itm_whn_lotd_sword],str_16 | agi_10 | int_4 | cha_4|level(25),wp_one_handed(125) | wp_two_handed(105) | wp_polearm(105) | wp_crossbow(190) | wp_firearm(185),knows_common|knows_power_draw_3|knows_ironflesh_1|knows_athletics_2,swadian_face_middle_1,swadian_face_older_2],
  ["swadian_man_at_arms","Saint-Silver Cross Steam-Cavalryman","Saint-Silver Cross Steam-Cavalrymen",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_k5_inq_nitre_halfplate, itm_k1_inq_steam_courser_t4, itm_k5_inq_winged_iron_sallet, itm_bw_sp_vitzland_salet_guard, itm_gothic_hv_vampire_gauntlets, itm_gothic_hv_vampire_black_greaves, itm_k5_inq_solomon_cross_shield, itm_k1_inq_scripture_tome_shield, itm_k1_inq_brass_censer_flail, itm_whn_lotd_arming_sword, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts],str_16 | agi_5 | int_4 | cha_4 | level(19),wp_one_handed(115) | wp_two_handed(105) | wp_polearm(115) | wp_crossbow(135) | wp_firearm(135),knows_common|knows_riding_4|knows_ironflesh_1|knows_power_strike_2,swadian_face_young_1,swadian_face_old_2],
  ["swadian_knight","Solomon Purifier Steam-Boiler Templar Knight","Solomon Purifier Steam-Boiler Templar Knights",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_k1_inq_gilded_steam_juggernaut, itm_k1_inq_solomon_steam_destrier_t5, itm_bw_sp_union_tzar_helmet, itm_k1_inq_goggle_visor_helm, itm_inns_pc_zona_engineer_h_gauntlet, itm_gothic_hv_vampire_black_greaves, itm_k5_inq_solomon_cross_shield, itm_k1_inq_scripture_tome_shield, itm_bw_sp_lance_throd, itm_whn_lotd_sword_b, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts],str_16 | agi_5 | int_4 | cha_4 | level(25),wp_one_handed(145) | wp_two_handed(140) | wp_polearm(150) | wp_crossbow(160) | wp_firearm(160),knows_common|knows_riding_5|knows_ironflesh_2|knows_power_strike_3,swadian_face_middle_1,swadian_face_older_2],
  ["swadian_messenger","Inquisition Lazaretto Plague Physician","Inquisition Lazaretto Plague Physicians",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_helmet,0,0,fac_kingdom_1,
   [itm_k1_plague_doctor_robe_a, itm_k1_plague_doctor_robe_brown, itm_k1_plague_doctor_hat_b, itm_k1_plague_doctor_hat_c, itm_gothic_hv_witchhuntboots, itm_wf_morgan_black, itm_gothic_hv_witch_rapier, itm_k1_inq_sulfur_censer_bomb],str_7 | agi_21 | int_4 | cha_4|level(25),wp_one_handed(100) | wp_crossbow(95) | wp_throwing(115),knows_common|knows_riding_7|knows_horse_archery_5|knows_power_throw_2,swadian_face_young_1,swadian_face_old_2],
  ["swadian_deserter","Apostate Inquisition Deserter","Apostate Inquisition Deserters",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_shield,0,0,fac_deserters,
   [itm_k5_inq_ascetic_black_garb, itm_gothic_hv_huntercoat2, itm_k5_inq_puritan_masked_hat_a, itm_gothic_hv_witchhunt, itm_gothic_hv_witchhuntboots, itm_k5_inq_chapel_board_shield, itm_k5_inq_crusader_xbow, itm_k5_inq_salt_bolts, itm_whn_lotd_sword_old],str_9|agi_5|int_4|cha_4|level(14),wp_one_handed(95) | wp_polearm(100) | wp_crossbow(120),knows_common|knows_riding_2|knows_ironflesh_1,swadian_face_young_1,swadian_face_old_2],
  ["swadian_prison_guard","Salem Pit & Pendulum Jailer","Salem Pit & Pendulum Jailers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_bw_sp_throd_church_guard_2, itm_k5_inq_winged_iron_sallet, itm_k5_inq_puritan_masked_hat_b, itm_gothic_hv_vampire_gauntlets, itm_gothic_hv_vampire_black_greaves, itm_k5_inq_st_raban_tower_shield, itm_k5_inq_nitre_lucerne_hammer, itm_bw_sp_hammer_big],str_16|agi_5|int_4|cha_4|level(25),wp_one_handed(140) | wp_two_handed(150) | wp_polearm(160),knows_common|knows_shield_3|knows_ironflesh_3|knows_power_strike_3,swadian_face_young_1,swadian_face_old_2],
  ["swadian_castle_guard","High Citadel Inquisitor Guard","High Citadel Inquisitor Guards",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_shield,0,0,fac_kingdom_1,
   [itm_bw_sp_throd_church_guard_3, itm_k5_inq_winged_iron_sallet, itm_bw_sp_vitzland_salet_guard_2, itm_inns_pc_zona_engineer_h_gauntlet, itm_gothic_hv_vampire_black_greaves, itm_k5_inq_solomon_cross_shield, itm_k1_inq_scripture_tome_shield, itm_k1_inq_toledo_crescent_axe, itm_gothic_hv_vampire_mace3],str_16|agi_5|int_4|cha_4|level(25),wp_one_handed(150) | wp_two_handed(165) | wp_polearm(180),knows_common|knows_shield_3|knows_ironflesh_3|knows_power_strike_3,swadian_face_young_1,swadian_face_old_2],

# Vaegir watchman?
  ["vaegir_recruit","Tundra Serf Conscript","Tundra Serf Conscripts",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_kingdom_2,
   [itm_vaeg_wg_volunteer, itm_inns_bw_hood_brown_gasmask, itm_inns_bw_gas_mask_ca_90, itm_vaeg_kubanka_gray, itm_vaeg_serf_puttees, itm_inns_bw_pickaxe, itm_inns_bw_crowbar],def_attrib|level(4),wp_one_handed(65) | wp_two_handed(70) | wp_polearm(60) | wp_firearm(45),knows_common,vaegir_face_younger_1,vaegir_face_middle_2],
  ["vaegir_footman","White-Guard Railway Militia","White-Guard Railway Militias",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_kingdom_2,
   [itm_vaeg_wg_pvt_coat, itm_vaeg_kubanka_black, itm_vaeg_cossack_cap, itm_vaeg_papakha_black_fur, itm_vaeg_cossack_gloves, itm_vaeg_serf_puttees, itm_vaeg_infantry_boots, itm_vaeg_mosin_bayonet_melee, itm_bw_sp_ashmaker_war_club],def_attrib|level(9),wp_one_handed(80) | wp_two_handed(85) | wp_polearm(95) | wp_firearm(60) | wp_throwing(90),knows_common,vaegir_face_young_1,vaegir_face_middle_2],
  ["vaegir_skirmisher","Siberian Snow Jaeger","Siberian Snow Jaegers",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_kingdom_2,
   [itm_ext_be_ria_infantry5, itm_vaeg_kubanka_white, itm_vaeg_papakha_black_fur, itm_inns_bw_hood_brown_gasmask, itm_vaeg_cossack_gloves, itm_vaeg_serf_puttees, itm_vaeg_infantry_boots, itm_vaeg_mosin_rifle, itm_vaeg_rifle_ammo, itm_inns_bw_pickaxe, itm_inns_bw_grenade_miasma],str_9 | agi_5 | int_4 | cha_4|level(14),wp_one_handed(65) | wp_two_handed(60) | wp_polearm(60) | wp_firearm(85) | wp_throwing(115),knows_power_draw_1|knows_power_throw_3,vaegir_face_young_1,vaegir_face_old_2],
  ["vaegir_archer","White-Guard Line Sharpshooter","White-Guard Line Sharpshooters",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_kingdom_2,
   [itm_vaeg_wg_drozd_coat, itm_vaeg_adrian_helm, itm_vaeg_papakha_black, itm_vaeg_cossack_gloves, itm_vaeg_infantry_boots, itm_vaeg_mosin_rifle, itm_vaeg_rifle_ammo, itm_inns_bw_pickaxe],str_10 | agi_5 | int_4 | cha_4|level(19),wp_one_handed(70) | wp_two_handed(65) | wp_polearm(65) | wp_firearm(105),knows_ironflesh_1|knows_power_draw_2|knows_athletics_1|knows_power_throw_1,vaegir_face_young_1,vaegir_face_older_2],
  ["vaegir_marksman","Carpathian Frost-Marksman","Carpathian Frost-Marksmen",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_2,
   [itm_vaeg_wg_wrangel_coat, itm_vaeg_papakha_colonel, itm_vaeg_kuchma_fur, itm_vaeg_rotm_cap, itm_vaeg_cossack_gloves, itm_vaeg_cossack_boots, itm_vaeg_mosin_bayonet, itm_vaeg_rifle_ammo, itm_inns_bw_pickaxe],str_12 | agi_5 | int_4 | cha_4|level(24),wp_one_handed(70) | wp_two_handed(65) | wp_polearm(65) | wp_firearm(125),knows_ironflesh_1|knows_power_draw_3|knows_athletics_2|knows_power_throw_1,vaegir_face_young_1,vaegir_face_older_2],
  ["vaegir_veteran","Markov Shock-Infantry","Markov Shock-Infantries",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,0,fac_kingdom_2,
   [itm_vaeg_wg_markov_coat, itm_vaeg_cossack_horse_1, itm_vaeg_cossack_horse_2, itm_vaeg_markov_cap, itm_vaeg_adrian_helm, itm_vaeg_papakha_black, itm_inns_bw_vitzland_helmet_gasmask, itm_vaeg_cossack_gloves, itm_vaeg_infantry_boots, itm_bw_sp_sledgehammer, itm_bw_sp_miasma_pick, itm_gothic_hv_vampire_bardiche, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo],str_12|agi_5|int_4|cha_4|level(14),wp_one_handed(95) | wp_two_handed(110) | wp_polearm(110) | wp_firearm(90),knows_riding_3|knows_athletics_2|knows_ironflesh_1|knows_power_strike_2|knows_shield_2,vaegir_face_young_1,vaegir_face_old_2],
  ["vaegir_infantry","Carpathian Ironclad Breacher","Carpathian Ironclad Breachers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_2,
   [itm_vaeg_boyar_heavy_mail, itm_vaeg_boyar_mask_helm, itm_inns_bw_vitzland_salet_3_gasmask, itm_vaeg_adrian_helm, itm_inns_bw_upgrade_iron_mask_3, itm_gothic_hv_vampire_gauntlets3, itm_gothic_hv_vampire_greaves5, itm_vaeg_infantry_boots, itm_gothic_hv_vampire_bardiche, itm_gothic_hv_vampire_bardiche2, itm_bw_sp_sledgehammer, itm_vaeg_trench_shotgun, itm_vaeg_buckshot_shells],str_15|agi_6|int_4|cha_4|level(19),wp_one_handed(115) | wp_two_handed(130) | wp_polearm(130) | wp_firearm(135),knows_athletics_3|knows_ironflesh_3|knows_power_strike_3|knows_shield_2,vaegir_face_young_1,vaegir_face_older_2],
  ["vaegir_guard","Red-Death Furnace Immortal","Red-Death Furnace Immortals",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_2,
   [itm_vaeg_flame_ammo, itm_vaeg_flame_ammo, itm_vaeg_red_death_flamer, itm_gothic_hv_vampire_bardiche, itm_gothic_hv_vampire_bardiche2, itm_gothic_hv_vampire_plate_armour_red, itm_k2_dac_red_death_visored_helm, itm_k2_dac_prospero_gilded_helm, itm_vaeg_litchina_helm, itm_vaeg_boyar_mask_helm, itm_inns_bw_vitzland_salet_3_gasmask, itm_gothic_hv_vampire_gauntlets4, itm_gothic_hv_vampire_greaves4, itm_gothic_hv_vampire_greaves6],str_20|agi_5|int_4|cha_4|level(24),wp_one_handed(130) | wp_two_handed(150) | wp_polearm(155) | wp_firearm(175),knows_riding_2|knows_athletics_4|knows_shield_2|knows_ironflesh_3|knows_power_strike_4,vaegir_face_middle_1,vaegir_face_older_2],
  ["vaegir_horseman","Cossack Papakha Dragoon","Cossack Papakha Dragoons",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_2,
   [itm_ext_be_ria_cavalry3, itm_vaeg_cossack_horse_1, itm_vaeg_cossack_horse_2, itm_vaeg_papakha_black, itm_vaeg_kuchma_fur, itm_vaeg_cossack_cap, itm_vaeg_papakha_black_fur, itm_vaeg_cossack_gloves, itm_vaeg_infantry_boots, itm_vaeg_cossack_boots, itm_vaeg_cossack_pike, itm_vaeg_shashka_1881, itm_vaeg_mosin_carbine, itm_vaeg_rifle_ammo],str_8|agi_5|int_4|cha_4|level(18),wp_one_handed(80) | wp_two_handed(70) | wp_polearm(80) | wp_firearm(75),knows_riding_3|knows_ironflesh_1|knows_power_strike_1,vaegir_face_young_1,vaegir_face_older_2],
  ["vaegir_knight","Metzengerstein Half-Diesel Iron Chevalier","Metzengerstein Half-Diesel Iron Chevaliers",tf_mounted|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,0,fac_kingdom_2,
   [itm_k2_vaeg_diesel_generator_armor, itm_k2_vaeg_metz_diesel_bike_steed, itm_vaeg_hetman_papakha, itm_vaeg_litchina_helm, itm_inns_bw_vitzland_salet_3_gasmask, itm_vaeg_cossack_gloves, itm_vaeg_cossack_boots, itm_vaeg_black_cav_boots, itm_vaeg_cossack_pike, itm_vaeg_shashka_1881, itm_vaeg_nagant_revolver, itm_vaeg_mosin_carbine, itm_vaeg_rifle_ammo],str_12|agi_5|int_4|cha_4|level(24),wp_one_handed(115) | wp_two_handed(100) | wp_polearm(115) | wp_firearm(105),knows_riding_4|knows_ironflesh_2|knows_power_strike_2,vaegir_face_middle_1,vaegir_face_older_2],
  ["vaegir_messenger","Vaegir Messenger","Vaegir Messengers",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_helmet,0,0,fac_kingdom_2,
   [itm_vaeg_black_cossack, itm_vaeg_civ_fura, itm_vaeg_cossack_boots, itm_vaeg_cossack_horse_1, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881],str_7 | agi_21 | int_4 | cha_4|level(25),wp(130) | wp_firearm(110),knows_common|knows_riding_7|knows_horse_archery_5|knows_power_draw_5,vaegir_face_young_1,vaegir_face_older_2],
  ["vaegir_deserter","Vaegir Deserter","Vaegir Deserters",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor,0,0,fac_deserters,
   [itm_ext_be_clothes_urban_male6, itm_ext_be_clothes_urban_male7, itm_vaeg_civ_blouse_a, itm_vaeg_kubanka_gray, itm_vaeg_papakha_black_fur, itm_vaeg_serf_puttees, itm_vaeg_mosin_rifle, itm_vaeg_rifle_ammo, itm_vaeg_mosin_bayonet_melee, itm_inns_bw_pickaxe],str_10 | agi_5 | int_4 | cha_4|level(14),wp(80) | wp_firearm(80),knows_ironflesh_1|knows_power_draw_1,vaegir_face_young_1,vaegir_face_older_2],
  ["vaegir_prison_guard","Prison Guard","Prison Guards",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_2,
   [itm_ext_be_ria_infantry14, itm_vaeg_adrian_helm, itm_bw_sp_ashmaker_gas_mask, itm_vaeg_infantry_boots, itm_vaeg_cossack_gloves, itm_vaeg_mosin_carbine, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_bw_sp_sledgehammer_small, itm_bw_sp_ashmaker_war_club],str_12|agi_5|int_4|cha_4|level(24),wp(130) | wp_firearm(105),knows_athletics_3|knows_shield_2|knows_ironflesh_3,vaegir_face_middle_1,vaegir_face_older_2],
  ["vaegir_castle_guard","Castle Guard","Castle Guards",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_2,
   [itm_vaeg_boyar_lamellar, itm_vaeg_litchina_helm, itm_vaeg_boyar_mask_helm, itm_vaeg_black_cav_boots, itm_gothic_hv_vampire_gauntlets4, itm_vaeg_trench_shotgun, itm_vaeg_mosin_bayonet, itm_vaeg_rifle_ammo, itm_gothic_hv_vampire_bardiche],str_12|agi_5|int_4|cha_4|level(24),wp(130) | wp_firearm(120),knows_athletics_3|knows_shield_2|knows_ironflesh_3,vaegir_face_middle_1,vaegir_face_older_2],


  ["khergit_tribesman","Redrock Prospector","Redrock Prospectors",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_kingdom_3,
   [itm_kherg_t1_shirt_a, itm_kherg_t1_shirt_d, itm_kherg_t1_shirt_c, itm_kherg_t1_straw_hat, itm_kherg_t1_brown_hat, itm_kherg_t1_small_sombrero, itm_kherg_prospector_boots, itm_kherg_boot_pistol, itm_kherg_cartridges_ammo, itm_k3_prospector_pickaxe, itm_inns_bw_shovel_short, itm_inns_bw_flashlight],str_8|agi_8|int_4|cha_4|level(4),wp_one_handed(60) | wp_two_handed(60) | wp_polearm(60) | wp_firearm(60) | wp_throwing(70),knows_common|knows_athletics_3|knows_power_throw_1,khergit_face_younger_1,khergit_face_old_2],
  ["khergit_skirmisher","Badlands Outrider","Badlands Outriders",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_helmet,0,0,fac_kingdom_3,
   [itm_kherg_t2_shirt_b, itm_kherg_t2_poncho_b, itm_kherg_t2_shirt_e, itm_kherg_t2_straw_bandana, itm_kherg_t2_brown_bandana, itm_kherg_t2_banded_hat, itm_kherg_prospector_boots, itm_kherg_cowboy_boots, itm_kherg_winchester_shorty, itm_kherg_cartridges_ammo, itm_wf_iron_tomahawk],str_9|agi_10|int_4|cha_4|level(9),wp_one_handed(75) | wp_two_handed(75) | wp_polearm(70) | wp_firearm(90) | wp_throwing(80),knows_common|knows_athletics_4|knows_ironflesh_1|knows_power_throw_1,khergit_face_younger_1,khergit_face_old_2],
  ["khergit_horseman","Tomb-Claim Brass Clockwork Rider","Tomb-Claim Brass Clockwork Riders",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_mounted|tf_guarantee_horse,0,0,fac_kingdom_3,
   [itm_k3_clockwork_skel_steed_t3, itm_kherg_t3_open_coat_br, itm_kherg_t3_open_coat_blk, itm_kherg_t3_closed_coat_br, itm_kherg_tomb_slouch_hat, itm_kherg_tomb_sq_sombrero, itm_kherg_tomb_sombrero, itm_inns_bw_brassknuckles, itm_kherg_cowboy_boots, itm_kherg_winchester_carbine, itm_kherg_spencer_carbine, itm_kherg_cartridges_ammo, itm_k3_western_bolas, itm_wf_cavalry_sabre_b],str_14|agi_14|int_4|cha_4|level(17),wp_one_handed(125) | wp_two_handed(95) | wp_polearm(95) | wp_firearm(145) | wp_throwing(140),knows_common|knows_athletics_4|knows_ironflesh_3|knows_power_strike_3|knows_power_throw_4|knows_riding_4|knows_horse_archery_4,khergit_face_young_1,khergit_face_older_2],
  ["khergit_horse_archer","Sharps Buffalo Heavy Marksman","Sharps Buffalo Heavy Marksmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_3,
   [itm_kherg_t3_open_coat_blk, itm_kherg_t3_closed_coat_br, itm_kherg_marshal_duster_blk, itm_kherg_tomb_slouch_hat, itm_kherg_marshal_black_hat, itm_kherg_marshal_iron_bandana, itm_kherg_cavalry_gloves, itm_kherg_cowboy_boots, itm_kherg_outlaw_boots, itm_k3_sharps_buffalo_sniper, itm_kherg_sharps_rifle, itm_kherg_cartridges_ammo, itm_wf_bowie, itm_wf_machete3],str_13|agi_17|int_4|cha_4|level(19),wp_one_handed(100) | wp_two_handed(90) | wp_polearm(85) | wp_firearm(160),knows_common|knows_athletics_6|knows_ironflesh_2|knows_power_strike_3|knows_power_draw_5|knows_power_throw_4,khergit_face_young_1,khergit_face_older_2],
  ["khergit_veteran_horse_archer","Ghost-Town Marshal","Ghost-Town Marshals",tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_gloves,0,0,fac_kingdom_3,
   [itm_kherg_marshal_black_coat, itm_kherg_marshal_armored_coat, itm_kherg_outlaw_sheriff_coat, itm_kherg_marshal_black_hat, itm_kherg_baron_campaign_brn, itm_kherg_marshal_gloves, itm_gothic_hv_hunter_boots, itm_k3_gelin_gatling, itm_k3_gelin_ammo_belt, itm_k3_gelin_ammo_belt, itm_kherg_eaglehead_sabre],str_16|agi_14|int_4|cha_4|level(25),wp_one_handed(95) | wp_two_handed(90) | wp_polearm(85) | wp_firearm(210),knows_common|knows_athletics_3|knows_ironflesh_4|knows_power_strike_3|knows_power_draw_7|knows_power_throw_5|knows_shield_3,khergit_face_middle_1,khergit_face_older_2],
  ["khergit_lancer","Tombstone Copper-Furnace Clockwork Cavalry","Tombstone Copper-Furnace Clockwork Cavalries",tf_guarantee_all_wo_ranged|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_mounted|tf_guarantee_horse,0,0,fac_kingdom_3,
   [itm_k3_chronomancer_mech_steed_t4, itm_kherg_marshal_iron_poncho, itm_kherg_marshal_duster_blk, itm_kherg_marshal_iron_bandana, itm_kherg_marshal_cowboy_mask, itm_gothic_hv_vampire_gauntlets5, itm_kherg_outlaw_boots, itm_kherg_m1897_shotgun, itm_kherg_shotgun8, itm_k5_inq_six_barrel_carbine, itm_kherg_cartridges_ammo, itm_kherg_gunstock_club],str_21|agi_15|int_4|cha_4|level(25),wp_one_handed(165) | wp_two_handed(130) | wp_polearm(135) | wp_firearm(165) | wp_throwing(120),knows_common|knows_athletics_5|knows_ironflesh_5|knows_power_strike_5|knows_power_throw_4|knows_riding_5|knows_horse_archery_5,khergit_face_middle_1,khergit_face_older_2],
  ["khergit_messenger","Khergit Messenger","Khergit Messengers",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_helmet,0,0,fac_kingdom_3,
   [itm_kherg_t2_poncho_b, itm_kherg_t2_brown_bandana, itm_kherg_cowboy_boots, itm_kherg_cavalry_gloves, itm_wf_quarter_bay, itm_kherg_winchester_shorty, itm_kherg_cartridges_ammo, itm_wf_machete_b],str_7 | agi_21 | int_4 | cha_4|level(25),wp_one_handed(115) | wp_two_handed(90) | wp_polearm(90) | wp_firearm(150),knows_common|knows_riding_7|knows_horse_archery_5|knows_power_draw_5,khergit_face_young_1,khergit_face_older_2],
  ["khergit_deserter","Weird-West Deserter","Weird-West Deserters",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_deserters,
   [itm_kherg_t2_shirt_b, itm_kherg_t3_open_coat_br, itm_kherg_tomb_slouch_hat, itm_kherg_t2_brown_bandana, itm_kherg_cowboy_boots, itm_kherg_winchester_shorty, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_wf_iron_throwing_tomahawks, itm_wf_machete],str_10|agi_12|int_4|cha_4|level(14),wp_one_handed(85) | wp_two_handed(85) | wp_firearm(115) | wp_throwing(105),knows_common|knows_athletics_4|knows_ironflesh_1|knows_power_strike_1|knows_power_throw_2,khergit_face_young_1,khergit_face_older_2],
  ["khergit_prison_guard","Marshal Jailer","Marshal Jailers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_3,
   [itm_kherg_marshal_black_coat, itm_kherg_marshal_armored_coat, itm_kherg_outlaw_sheriff_coat, itm_kherg_marshal_black_hat, itm_kherg_marshal_cowboy_mask, itm_gothic_hv_vampire_gauntlets5, itm_kherg_outlaw_boots, itm_kherg_m1897_shotgun, itm_kherg_cartridges_ammo, itm_wf_ball_warclub],str_15|agi_12|int_4|cha_4|level(24),wp_one_handed(120) | wp_two_handed(115) | wp_firearm(125),knows_common|knows_athletics_4|knows_ironflesh_3|knows_power_strike_2,khergit_face_middle_1,khergit_face_older_2],
  ["khergit_castle_guard","Tombstone Bastion Marshal","Tombstone Bastion Marshals",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_3,
   [itm_kherg_marshal_black_coat, itm_kherg_marshal_armored_coat, itm_kherg_marshal_iron_poncho, itm_kherg_marshal_black_hat, itm_kherg_marshal_iron_bandana, itm_gothic_hv_vampire_gauntlets5, itm_gothic_hv_hunter_boots, itm_kherg_golden_dual_revolvers, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_wf_m1862_sabre],str_16|agi_12|int_4|cha_4|level(25),wp_one_handed(125) | wp_two_handed(120) | wp_firearm(145),knows_common|knows_athletics_4|knows_ironflesh_3|knows_power_strike_3,khergit_face_middle_1,khergit_face_older_2],


  ["nord_recruit","Blackport Dock-Hauler","Blackport Dock-Haulers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_shield,0,0,fac_kingdom_4,
   [itm_inns_bw_tavern_apron, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark, itm_k4_wh_plank_buckler, itm_inns_bw_butchering_knife, itm_inns_bw_shovel],str_8|agi_5|int_4|cha_4|level(4),wp_one_handed(70) | wp_two_handed(70) | wp_polearm(70) | wp_throwing(70),knows_common|knows_ironflesh_1|knows_power_strike_1|knows_power_throw_1|knows_athletics_2,nord_face_younger_1,nord_face_old_2],
  ["nord_footman","Rubber-Apron Flenser","Rubber-Apron Flensers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_helmet,0,0,fac_kingdom_4,
   [itm_k4_wh_oilskin_apron_dark, itm_k4_wh_mariner_hat_a, itm_inns_bw_gas_mask_brown_01, itm_k4_wh_wader_boots_dark, itm_k4_wh_wader_boots_russet, itm_k4_wh_plank_buckler, itm_inns_pc_cb_knight_shield, itm_k4_wh_whaler_butcher_cleaver, itm_inns_bw_cleaver],str_11|agi_6|int_4|cha_4|level(9),wp_one_handed(90) | wp_two_handed(90) | wp_polearm(90) | wp_throwing(85),knows_common|knows_ironflesh_2|knows_power_strike_2|knows_power_throw_2|knows_shield_2|knows_athletics_3,nord_face_young_1,nord_face_old_2],
  ["nord_trained_footman","Innsmouth Oilskin Seaman","Innsmouth Oilskin Seamen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_4,
   [itm_inns_bw_fisher_2, itm_k4_wh_mariner_hat_b, itm_inns_pc_mlk_gasmask, itm_inns_bw_gas_mask_ww_e, itm_inns_pc_mlk_helmet_skull, itm_inns_pc_corsair_gloves, itm_k4_wh_wader_boots_russet, itm_k4_wh_mariner_boots_indigo, itm_inns_pc_cb_knight_shield, itm_k4_wh_hull_plank_shield, itm_k4_wh_whaler_butcher_cleaver, itm_k4_wh_boarding_pick_1h, itm_inns_bw_monkeywrench, itm_test_harpoon],str_14|agi_7|int_4|cha_4|level(14),wp_one_handed(115) | wp_two_handed(115) | wp_polearm(115) | wp_throwing(105),knows_common|knows_ironflesh_3|knows_power_strike_3|knows_power_throw_3|knows_shield_3|knows_athletics_3,nord_face_young_1,nord_face_old_2],
  ["nord_warrior","Grampus Icebreaker Boarder","Grampus Icebreaker Boarders",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_4,
   [itm_inns_pc_mlk_coat_br, itm_inns_pc_mlk_gasmask_adv, itm_inns_pc_mlk_gasmask, itm_k4_wh_nautilus_helm, itm_inns_pc_mlk_helmet_skull, itm_inns_pc_corsair_gloves, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_wader_boots_russet, itm_k4_wh_hull_plank_shield, itm_k4_wh_iron_bulwark_shield, itm_k4_wh_abyssal_axe, itm_k4_wh_boarding_pick_1h, itm_inns_bw_grenade_molotov],str_18|agi_7|int_4|cha_4|level(19),wp_one_handed(140) | wp_two_handed(140) | wp_polearm(135) | wp_throwing(125),knows_common|knows_ironflesh_4|knows_power_strike_4|knows_power_throw_4|knows_shield_4|knows_athletics_3,nord_face_young_1,nord_face_older_2],
  ["nord_veteran","Dunwall Hydro-Pressure Guard","Dunwall Hydro-Pressure Guards",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_4,
   [itm_inns_pc_mlk_div_armor_vangard, itm_inns_pc_mlk_div_helm_div, itm_inns_pc_mlk_div_helm_horned, itm_k4_wh_diving_gloves, itm_k4_dunwall_o2_tank_diving_boots, itm_k4_wh_black_boiler_shield, itm_inns_pc_cb_paladin_shield, itm_k4_wh_abyssal_axe, itm_k4_wh_boarding_pick_1h],str_22|agi_7|int_4|cha_4|level(24),wp_one_handed(165) | wp_two_handed(165) | wp_polearm(160) | wp_throwing(135),knows_common|knows_ironflesh_5|knows_power_strike_5|knows_power_throw_3|knows_shield_5|knows_athletics_3,nord_face_young_1,nord_face_older_2],
  ["nord_champion","Abyssal Brass Diving Titan","Abyssal Brass Diving Titans",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_4,
   [itm_k4_wh_diving_suit, itm_k4_wh_diving_helmet, itm_k4_wh_diving_gloves, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_cthulhu_shield, itm_k4_wh_black_boiler_shield, itm_k4_wh_abyssal_axe, itm_k4_wh_whaler_butcher_cleaver],str_27|agi_7|int_4|cha_4|level(28),wp_one_handed(195) | wp_two_handed(200) | wp_polearm(190) | wp_throwing(145),knows_common|knows_ironflesh_6|knows_power_strike_6|knows_power_throw_3|knows_shield_6|knows_athletics_2,nord_face_middle_1,nord_face_older_2],
  ["nord_huntsman","Blackreef Deck Harpooner","Blackreef Deck Harpooners",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_kingdom_4,
   [itm_k4_wh_oilskin_apron_yellow, itm_inns_pc_mlk_pyro_off3, itm_inns_bw_upgrade_goggle, itm_k4_wh_wader_boots_dark, itm_k4_wh_wader_boots_russet, itm_lab_harpoon_throwing, itm_test_harpoon, itm_inns_bw_hand_saw],str_11|agi_7|int_4|cha_4|level(10),wp_one_handed(80) | wp_two_handed(80) | wp_polearm(90) | wp_throwing(125),knows_common|knows_ironflesh_2|knows_power_strike_1|knows_power_throw_4|knows_athletics_3,nord_face_young_1,nord_face_old_2],
  ["nord_archer","Fog-Deck Harpoon-Arbalest","Fog-Deck Harpoon-Arbalests",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_kingdom_4,
   [itm_inns_bw_fisher_3, itm_inns_pc_corsair_bosun, itm_inns_bw_gas_mask_ww, itm_inns_pc_corsair_gloves, itm_k4_wh_wader_boots_russet, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_light_speargun, itm_k4_wh_deck_arbalest, itm_k4_wh_light_harpoon_bolts, itm_inns_bw_spanner_alt],str_13|agi_8|int_4|cha_4|level(15),wp_one_handed(95) | wp_two_handed(95) | wp_polearm(90) | wp_crossbow(135),knows_common|knows_ironflesh_2|knows_power_strike_2|knows_athletics_3,nord_face_young_1,nord_face_old_2],
  ["nord_veteran_archer","Heavy Whaling Harpoon-Gunner","Heavy Whaling Harpoon-Gunners",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_kingdom_4,
   [itm_inns_pc_corsair_armor_ensign, itm_inns_pc_corsair_officer_hat, itm_inns_pc_mlk_mdrn_gasmask, itm_inns_pc_corsair_gloves, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_inns_pc_cb_paladin_cutlass],str_16|agi_9|int_4|cha_4|level(22),wp_one_handed(115) | wp_two_handed(115) | wp_polearm(115) | wp_crossbow(165),knows_common|knows_ironflesh_3|knows_power_strike_3|knows_athletics_3,nord_face_middle_1,nord_face_older_2],
  ["nord_messenger","Nord Messenger","Nord Messengers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_helmet,0,0,fac_kingdom_4,
   [itm_inns_bw_fisher, itm_k4_npc_black_sailor_cap, itm_inns_pc_corsair_eyepatch_skull, itm_k4_wh_mariner_boots_indigo, itm_lab_harpoon_throwing, itm_k4_wh_whaler_butcher_cleaver],str_7 | agi_21 | int_4 | cha_4|level(25),wp_one_handed(110) | wp_throwing(130),knows_common|knows_riding_7|knows_horse_archery_5|knows_power_draw_5,nord_face_young_1,nord_face_older_2],
  ["nord_deserter","Blackport Mutineer","Blackport Mutineers",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_deserters,
   [itm_inns_bw_fisher, itm_inns_bw_fisher_2, itm_inns_pc_mlk_pyro_off4, itm_k4_wh_mariner_hat_a, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark, itm_k4_wh_light_speargun, itm_k4_wh_light_harpoon_bolts, itm_inns_bw_cleaver],str_13|agi_7|int_4|cha_4|level(14),wp_one_handed(100) | wp_two_handed(100) | wp_crossbow(115),knows_common|knows_ironflesh_2|knows_power_strike_2|knows_athletics_3,nord_face_young_1,nord_face_older_2],
  ["nord_prison_guard","Blackport Bilge Jailer","Blackport Bilge Jailers",tf_guarantee_shield|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_4,
   [itm_k4_wh_dagon_cultist_knight, itm_k4_wh_nautilus_helm, itm_k4_wh_diving_gloves, itm_k4_dunwall_o2_tank_diving_boots, itm_k4_wh_hull_plank_shield, itm_k4_wh_abyssal_axe, itm_gothic_hv_vampire_bardiche_dg],str_20|agi_7|int_4|cha_4|level(24),wp_one_handed(145) | wp_two_handed(145) | wp_polearm(145),knows_common|knows_ironflesh_4|knows_power_strike_4|knows_shield_4|knows_athletics_3,nord_face_middle_1,nord_face_older_2],
  ["nord_castle_guard","Abyssal Bastion Titan","Abyssal Bastion Titans",tf_guarantee_shield|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_4,
   [itm_k4_wh_abyssal_knight_plate, itm_k4_wh_abyssal_helm_b, itm_k4_wh_diving_gloves, itm_k4_dunwall_o2_tank_diving_boots, itm_k4_wh_cthulhu_shield, itm_k4_wh_abyssal_axe, itm_k4_wh_anchor_greataxe],str_24|agi_7|int_4|cha_4|level(25),wp_one_handed(165) | wp_two_handed(175) | wp_polearm(170),knows_common|knows_ironflesh_5|knows_power_strike_5|knows_shield_5|knows_athletics_2,nord_face_middle_1,nord_face_older_2],


  ["rhodok_tribesman","Gaslight Slum Auxiliary","Gaslight Slum Auxiliaries",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_kingdom_5,
   [itm_ve_clothes_urban_male1, itm_ve_clothes_urban_male2, itm_ve_clothes_urban_male3, itm_ve_civilian_hat2, itm_ve_civilian_hat4, itm_ve_civilian_hat4b, itm_wf_black_boots, itm_swad_baton_short, itm_inns_bw_wrench],str_8|agi_5|int_4|cha_4|level(4),wp_one_handed(65) | wp_two_handed(65) | wp_polearm(60) | wp_firearm(45),knows_common|knows_ironflesh_1|knows_power_strike_1|knows_shield_1|knows_athletics_2,rhodok_face_younger_1,rhodok_face_old_2],
  ["rhodok_spearman","Arkham Gaslight Patrol Constable","Arkham Gaslight Patrol Constables",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_5,
   [itm_inns_bw_mechanic_blue, itm_swad_sleuth_gala_coat, itm_ve_civilian_hat4, itm_ve_baf_hat1, itm_inns_pc_mlk_gasmask_black, itm_bw_sp_republican_gloves_2, itm_wf_black_boots, itm_inns_pc_mlk_diving_boots, itm_inns_be_sidearm_colt_m1851_navy, itm_inns_be_ammo_pistol, itm_k5_arkham_cane_sword_sheathed],str_11|agi_6|int_4|cha_4|level(9),wp_one_handed(85) | wp_two_handed(75) | wp_polearm(70) | wp_firearm(80),knows_common|knows_ironflesh_2|knows_power_strike_2|knows_shield_3|knows_athletics_3,rhodok_face_young_1,rhodok_face_old_2],
  ["rhodok_trained_spearman","Tarr Asylum Containment Warden","Tarr Asylum Containment Wardens",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_kingdom_5,
   [itm_bw_sp_doctor, itm_inns_bw_mechanic_blue, itm_ve_baf_hat1, itm_inns_bw_welder_mask, itm_inns_bw_upgrade_iron_mask_1, itm_bw_sp_republican_gloves_2, itm_wf_black_boots, itm_swad_baton_shock, itm_swad_riot_shield, itm_inns_bw_shotgun_sawnoff, itm_inns_bw_buckshot_ammo],str_14|agi_7|int_4|cha_4|level(14),wp_one_handed(100) | wp_two_handed(90) | wp_polearm(90) | wp_firearm(95),knows_common|knows_ironflesh_3|knows_power_strike_3|knows_shield_4|knows_athletics_3,rhodok_face_young_1,rhodok_face_older_2],
  ["rhodok_veteran_spearman","Miskatonic Acoustic Field Scholar","Miskatonic Acoustic Field Scholars",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves,0,0,fac_kingdom_5,
   [itm_bw_sp_dominion_armour, itm_bw_sp_entenaii_armour, itm_bw_sp_dominion_raider_helmet_gasmask, itm_bw_sp_entenaii_helmet_gas, itm_bw_sp_powerfist, itm_inns_pc_mlk_diving_boots, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_clockwork_music_box, itm_k5_arkham_sonic_wave_ammo, itm_k5_arkham_acoustic_grenade],str_19|agi_7|int_4|cha_4|level(19),wp_one_handed(130) | wp_two_handed(115) | wp_polearm(110) | wp_firearm(145) | wp_throwing(130),knows_common|knows_ironflesh_4|knows_power_strike_4|knows_power_throw_3|knows_shield_5|knows_athletics_4,rhodok_face_young_1,rhodok_face_older_2],
  ["rhodok_sergeant","Special-Branch Galvanic Chief Inspector","Special-Branch Galvanic Chief Inspectors",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_gloves,0,0,fac_kingdom_5,
   [itm_bw_sp_entenaii_armour_officer, itm_bw_sp_dominion_armour_officer, itm_bw_sp_entenaii_sun_armour, itm_bw_sp_entenaii_helmet_lord_full, itm_bw_sp_entenaii_helmet_lord_gas, itm_bw_sp_dominion_officer_helmet_gasmask, itm_bw_sp_powerfist, itm_gothic_hv_witchhuntboots, itm_swad_electro_blade, itm_swad_riot_shield, itm_k5_arkham_clockwork_music_box, itm_k5_arkham_sonic_wave_ammo],str_22|agi_8|int_4|cha_4|level(25),wp_one_handed(155) | wp_two_handed(140) | wp_polearm(135) | wp_firearm(165),knows_common|knows_ironflesh_5|knows_power_strike_5|knows_shield_6|knows_athletics_4,rhodok_face_middle_1,rhodok_face_older_2],
  ["rhodok_crossbowman","Baltimore Pinkerton Anomaly Sleuth","Baltimore Pinkerton Anomaly Sleuths",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_gloves,0,0,fac_kingdom_5,
   [itm_swad_sleuth_coat, itm_swad_sleuth_gala_coat, itm_ve_civilian_hat1, itm_k5_arkham_silver_halide_goggles, itm_bw_sp_republican_gloves_2, itm_wf_black_boots, itm_gothic_hv_witchhuntboots, itm_inns_be_sidearm_rastgasser, itm_inns_be_sidearm_gasser, itm_inns_be_ammo_pistol, itm_k5_arkham_cane_sword_sheathed],str_10|agi_6|int_4|cha_4|level(10),wp_one_handed(85) | wp_two_handed(70) | wp_polearm(70) | wp_firearm(115),knows_common|knows_ironflesh_2|knows_power_strike_1|knows_shield_2|knows_athletics_2,rhodok_face_young_1,rhodok_face_older_2],
  ["rhodok_trained_crossbowman","Gaslight Collegium Silver-Shot Investigator","Gaslight Collegium Silver-Shot Investigators",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_gloves,0,0,fac_kingdom_5,
   [itm_swad_collegium_greatcoat, itm_bw_sp_entenaii_uniform_noble, itm_ve_civilian_hat3, itm_bw_sp_entenaii_gasmask, itm_bw_sp_republican_gloves_2, itm_wf_black_boots, itm_inns_be_rifle_winchester_lee, itm_inns_bw_entenaii_shotgun, itm_inns_be_ammo_pistol, itm_k5_arkham_cane_sword_sheathed],str_13|agi_7|int_4|cha_4|level(15),wp_one_handed(95) | wp_two_handed(75) | wp_polearm(75) | wp_firearm(135),knows_common|knows_ironflesh_3|knows_power_strike_2|knows_shield_3|knows_athletics_3,rhodok_face_young_1,rhodok_face_older_2],
  ["rhodok_veteran_crossbowman","Miskatonic Galvanic Arc Marksman","Miskatonic Galvanic Arc Marksmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_gloves,0,0,fac_kingdom_5,
   [itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_bw_sp_goggles_1, itm_bw_sp_hazard_gloves, itm_inns_pc_mlk_diving_boots, itm_k5_arkham_blue_tesla_rifle, itm_swad_arc_metford, itm_swad_plasma_ammo, itm_k5_arkham_cane_sword_sheathed],str_15|agi_8|int_4|cha_4|level(20),wp_one_handed(105) | wp_two_handed(80) | wp_polearm(80) | wp_firearm(160),knows_common|knows_ironflesh_3|knows_power_strike_3|knows_shield_4|knows_athletics_3,rhodok_face_middle_1,rhodok_face_older_2],
  ["rhodok_sharpshooter","Cobalt-Arc Tesla Experimental Fusilier","Cobalt-Arc Tesla Experimental Fusiliers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_gloves,0,0,fac_kingdom_5,
   [itm_swad_fusilier_greatcoat, itm_bw_sp_entenaii_uniform_officer_2, itm_bw_sp_vintage_helm, itm_bw_sp_entenaii_helmet_3_gas, itm_bw_sp_hazard_gloves, itm_gothic_hv_witchhuntboots, itm_swad_rifle_plasma, itm_swad_plasma_shotgun, itm_k5_arkham_blue_tesla_rifle, itm_swad_plasma_ammo, itm_k5_arkham_cane_sword_sheathed],str_18|agi_9|int_4|cha_4|level(25),wp_one_handed(115) | wp_two_handed(85) | wp_polearm(85) | wp_firearm(185),knows_common|knows_ironflesh_4|knows_power_strike_4|knows_shield_5|knows_athletics_3,rhodok_face_middle_1,rhodok_face_older_2],
  ["rhodok_messenger","Rhodok Messenger","Rhodok Messengers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_kingdom_5,
   [itm_swad_collegium_greatcoat, itm_bw_sp_goggles_1, itm_bw_sp_dominion_gasmask, itm_ve_civilian_hat3, itm_gothic_hv_witchhuntboots, itm_swad_pistol_plasma, itm_swad_plasma_ammo, itm_swad_baton_short],def_attrib|agi_21|level(25),wp_one_handed(100) | wp_crossbow(95) | wp_firearm(120),knows_common|knows_riding_7|knows_horse_archery_5|knows_power_draw_5,rhodok_face_middle_1,rhodok_face_older_2],
  ["rhodok_deserter","Rogue Pinkerton Investigator","Rogue Pinkerton Investigators",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_deserters,
   [itm_swad_sleuth_coat, itm_inns_bw_sloppy_trench_coat, itm_ve_civilian_hat3, itm_k5_arkham_silver_halide_goggles, itm_wf_black_boots, itm_inns_be_sidearm_rastgasser, itm_inns_be_ammo_pistol, itm_k5_arkham_cane_sword_sheathed],str_12|agi_7|int_4|cha_4|level(14)|str_10|level(14),wp_one_handed(95) | wp_firearm(125),knows_common|knows_ironflesh_2|knows_power_strike_2|knows_shield_2|knows_athletics_3,rhodok_face_middle_1,rhodok_face_older_2],
  ["rhodok_prison_guard","Tarr Asylum High-Security Warden","Tarr Asylum High-Security Wardens",tf_guarantee_shield|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_5,
   [itm_bw_sp_dominion_armour_officer, itm_k5_arkham_galvanic_scholar_coat, itm_bw_sp_dominion_trench_helmet_veiled, itm_bw_sp_dominion_officer_helmet_gasmask, itm_k5_arkham_silver_halide_goggles, itm_bw_sp_hazard_gloves, itm_inns_pc_mlk_diving_boots, itm_swad_riot_shield, itm_k5_arkham_cane_sword_sheathed, itm_swad_baton_shock, itm_inns_bw_grenade_smoke],str_20|agi_7|int_4|cha_4|level(24),wp_one_handed(140) | wp_two_handed(130) | wp_firearm(135) | wp_throwing(140),knows_common|knows_ironflesh_4|knows_power_strike_4|knows_power_throw_4|knows_shield_5|knows_athletics_3,rhodok_face_middle_1,rhodok_face_older_2],
  ["rhodok_castle_guard","Miskatonic Special-Branch Guard","Miskatonic Special-Branch Guards",tf_guarantee_shield|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_gloves|tf_guarantee_ranged,0,0,fac_kingdom_5,
   [itm_k5_arkham_galvanic_scholar_coat, itm_bw_sp_entenaii_armour_officer, itm_bw_sp_dominion_castle_guard_helmet, itm_bw_sp_entenaii_helmet_lord_gas, itm_k5_arkham_silver_halide_goggles, itm_bw_sp_entenaii_gauntlets, itm_inns_pc_mlk_diving_boots, itm_swad_riot_shield, itm_k5_arkham_cane_sword_sheathed, itm_swad_electro_blade, itm_k5_arkham_blue_tesla_rifle, itm_swad_plasma_ammo],str_22|agi_8|int_4|cha_4|level(25),wp_one_handed(150) | wp_two_handed(140) | wp_firearm(160),knows_common|knows_ironflesh_5|knows_power_strike_5|knows_shield_6|knows_athletics_3,rhodok_face_middle_1,rhodok_face_older_2],
#peasant - retainer - footman - man-at-arms -  knight
  ["sarranid_recruit", "Filth", "Filth", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_morningstar, itm_flintlock_pistol, itm_cartridges, itm_invisibilityscarf, itm_filthbody, itm_filthfeet], str_7|agi_5|int_4|cha_4|level(15), wpex(118, 111, 114, 116,117,102)|wp_firearm(100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["sarranid_footman", "Zombie", "Zombies", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_sword_medieval_a, itm_hand_axe, itm_winged_mace, itm_shortened_spear, itm_pitchfork2, itm_shovel2, itm_wooden_shield, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_15|agi_5|int_4|cha_4|level(4), wpex(74, 69, 63, 65,66,60), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_veteran_footman", "Revenant", "Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_15|agi_15|int_4|cha_4|level(14), wpex(89, 93, 90, 102,99,102), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_1|knows_power_throw_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_infantry", "Horror", "Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands, itm_deathhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(95, 92, 89, 93,80,80), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_guard", "Abomination", "Abominations", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(126, 138, 128, 138,128,134), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_skirmisher", "Burned Revenant", "Burned Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_15|agi_15|int_4|cha_4|level(14), wpex(98, 92, 86, 102,100,91), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_2|knows_power_draw_1|knows_power_throw_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_archer", "Putrid Revenant", "Putrid Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_15|agi_15|int_4|cha_4|level(14), wpex(99, 92, 90, 97,99,98), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_2|knows_power_draw_1|knows_power_throw_1|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_master_archer", "Preserved Revenant", "Preserved Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_15|agi_15|int_4|cha_4|level(14), wpex(92, 85, 101, 101,94,98), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_3|knows_power_throw_3|knows_power_strike_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_horseman", "Shadow Knight", "Shadow Knight", tf_incorporeal_male|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_swhead, itm_swbody, itm_swhands, itm_swfeet, itm_swhalberd, itm_swhalberd, itm_shadowbeast], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(208, 228, 213, 225,210,207), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_mamluke", "Royal Guard", "Shadow Knight", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_soulstealer, itm_soulstealer], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(215, 224, 229, 212,203,202), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_messenger", "Burned Horror", "Burned Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands, itm_burnedhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(97, 81, 92, 97,95,88), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_athletics_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_deserter", "Acolyte", "Acolytes", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_deserters, [itm_hornedknife, itm_wooden_shield, itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_hornedknife, itm_vessel, itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(4), wpex(75, 71, 68, 70,74,67), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1, 0xd00000001124000000020000000000000001c00800000000000000000, 0xff100230c4deeffffffffffff00000000001efff90000000000000000],
  ["sarranid_prison_guard", "Prison Guard", "Prison Guards", tf_corporeal_female|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_kereshead, itm_keresbody, itm_kereshands, itm_keresfeet, itm_keresscythe, itm_keresscythe], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(128, 139, 145, 141,140,136), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_castle_guard", "Castle Guard", "Castle Guards", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(125, 139, 137, 132,134,127), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],


  ["looter","Grave Robber","Grave Robbers",tf_guarantee_armor|tf_guarantee_boots,0,0,fac_outlaws,
   [itm_vaeg_peasant_a, itm_gothic_hv_vampire_axe2, itm_gothic_hv_vampire_mace4, itm_dac_pilgrim_hood, itm_dac_common_hood, itm_bn_looter_wraps, itm_vaeg_vodka_bottle],str_8|agi_5|int_4|cha_4|level(4),wp_one_handed(55) | wp_two_handed(55) | wp_throwing(55),knows_common,bandit_face1,bandit_face2],
  ["bandit","Footpad","Footpads",tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_outlaws,
   [itm_wf_leather_vest, itm_wf_sharps_pepperbox_rusty, itm_wf_cartridges_5, itm_pirate_sword, itm_gothic_hv_vampire_dagger5, itm_inns_be_civilian_hat1, itm_inns_be_civilian_hat2, itm_bn_bandit_boots],def_attrib|level(10),wp_one_handed(80) | wp_two_handed(75) | wp_firearm(80),knows_common|knows_power_draw_1,bandit_face1,bandit_face2],
  ["brigand","Highwayman","Highwaymen",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_outlaws,
   [itm_vaeg_wg_trench_black, itm_wf_colt_navy_61_rusty, itm_wf_cartridges_5, itm_inns_pc_corsair_horandor, itm_sword_empire_elite3, itm_inns_be_civilian_hat3, itm_inns_be_civilian_hat4, itm_bn_brigand_boots, itm_wf_morgan_bay, itm_wf_thouroughbred_black],str_9|agi_5|int_4|cha_4|level(16),wp_one_handed(100) | wp_two_handed(95) | wp_firearm(110),knows_common|knows_power_draw_3|knows_riding_4,bandit_face1,bandit_face2],
  ["mountain_bandit","Catacomb Cutthroat","Catacomb Cutthroats",tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_outlaws,
   [itm_gothic_hv_vampire_medium_armour, itm_inns_bw_trench_knife, itm_inns_bw_lead_pipe, itm_inns_bw_iron_pipe, itm_wf_sawnoffshotgun, itm_inns_bw_slug_ammo, itm_inns_pc_mlk_hat_scarf_bck, itm_inns_bw_welder_mask_ms, itm_inns_pc_zona_engineer_boots],str_12|agi_5|int_4|cha_4|level(11),wp_one_handed(95) | wp_two_handed(95) | wp_firearm(95),knows_common|knows_power_draw_2,rhodok_face_young_1,rhodok_face_old_2],
  ["forest_bandit","Pit-Mine Brigand","Pit-Mine Brigands",tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_outlaws,
   [itm_ext_be_lou_infantry10, itm_gothic_hv_vampire_axe, itm_empire_boar_spear_2, itm_wsc_hunting_crossbow, itm_k5_inq_salt_bolts, itm_dac_hood_b, itm_dac_helm10, itm_bn_forest_boots],str_8|agi_5|int_4|cha_4|level(11),wp_one_handed(90) | wp_polearm(95) | wp_crossbow(115),knows_common|knows_power_draw_3,swadian_face_young_1,swadian_face_old_2],
  ["sea_raider","Wrecker","Wreckers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_shield|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_outlaws,
   [itm_inns_pc_cb_sergeant_cutlass, itm_pirate_pistol, itm_wf_cartridges_5, itm_inns_pc_grappling_hook, itm_inns_pc_corsair_dagger, itm_inns_pc_corsair_eyepatch, itm_inns_pc_corsair_hat, itm_pirate_seaman, itm_pirate_rogue, itm_inns_pc_cb_sergeant_shield, itm_inns_pc_corsair_lamellar_greaves],str_13|agi_7|int_4|cha_4|level(12),wp_one_handed(110) | wp_two_handed(105) | wp_firearm(105),knows_common|knows_ironflesh_2|knows_power_strike_2|knows_power_throw_3|knows_shield_2|knows_athletics_3,nord_face_young_1,nord_face_old_2],
  ["steppe_bandit","Comanche Ghost-Dance Outrider","Comanche Ghost-Dance Outriders",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_ranged|tf_mounted|tf_guarantee_helmet,0,0,fac_outlaws,
   [itm_kherg_ind_warpaint_body, itm_kherg_ind_apache_shirt_a, itm_kherg_ind_apache_shirt_b, itm_kherg_ind_feather_hat, itm_kherg_ind_redband, itm_kherg_ind_bandana_brown, itm_kherg_ind_moccasins, itm_kherg_plains_bow, itm_kherg_flint_arrows, itm_kherg_war_tomahawk, itm_wf_stone_tomahawk, itm_kherg_apache_warhorse, itm_wf_mustang_dapple_grey, itm_wf_mustang_red_roan],str_10|agi_12|int_4|cha_4|level(13),wp_one_handed(95) | wp_two_handed(80) | wp_archery(110) | wp_throwing(95),knows_common|knows_riding_4|knows_horse_archery_3|knows_power_draw_3|knows_ironflesh_1|knows_power_strike_2,khergit_face_young_1,khergit_face_old_2],
  ["taiga_bandit","Siberian Deserter","Siberian Deserters",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet,0,0,fac_outlaws,
   [itm_ext_be_ria_infantry2, itm_inns_bw_hood_with_xm17, itm_ve_ria_hat5, itm_bw_sp_blackgod_knight_gauntlets, itm_vaeg_civ_boots, itm_inns_bw_shotgun_short_old, itm_inns_be_sidearm_savage_revolver, itm_vaeg_rifle_ammo, itm_big_club],def_attrib|level(15),wp_one_handed(100) | wp_two_handed(105) | wp_firearm(110),knows_common|knows_power_draw_4|knows_power_throw_3,vaegir_face_young_1,vaegir_face_old_2],
  ["desert_bandit","Crypt-Robber Outrider","Crypt-Robber Outriders",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_mounted|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_outlaws,
   [itm_wf_mustang_buckskin, itm_bw_sp_throd_robe_black, itm_dac_dark_robe_d, itm_dac_black_hood_ex, itm_bn_desert_boots, itm_kherg_spencer_carbine, itm_k5_inq_silver_bullets, itm_inns_pc_cb_knight_cutlass],def_attrib|level(14),wp_one_handed(105) | wp_two_handed(105) | wp_firearm(105),knows_riding_4|knows_horse_archery_3|knows_power_draw_3,khergit_face_young_1,khergit_face_old_2],
  
  ["black_khergit_horseman","Red Mask Raider","Red Mask Raiders",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_black_khergits,
   [itm_kherg_outlaw_black_duster, itm_wf_mustang_black, itm_kherg_outlaw_sombrero_mask, itm_kherg_baron_hat_bandit, itm_bw_sp_throd_gauntlets, itm_kherg_ind_moccasins, itm_inns_bw_double_barrel_shotgun_short, itm_kherg_winchester_carbine, itm_kherg_cartridges_ammo, itm_sword_empire_c],str_8|agi_5|int_4|cha_4|level(21),wp_one_handed(125) | wp_two_handed(120) | wp_firearm(140),knows_riding_4|knows_ironflesh_3|knows_horse_archery_3|knows_power_draw_3,khergit_face_young_1,khergit_face_old_2],

  ["manhunter","Sack-'em-Up Man","Sack-'em-Up Men",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse,0,0,fac_manhunters,
   [itm_ext_be_clothes_urban_male4, itm_inns_bw_makeshift_pipe, itm_gothic_hv_vampire_mace5, itm_dac_woolen_hood, itm_kherg_ind_moccasins_civ, itm_wf_feral_horse],def_attrib|level(10),wp_one_handed(85) | wp_two_handed(80),knows_common|knows_riding_2,bandit_face1,bandit_face2],
##  ["deserter","Deserter","Deserters",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_swadian_deserters,
##   [itm_arrows,itm_spear,itm_fighting_pick,itm_short_bow,itm_sword,itm_voulge,itm_nordic_shield,itm_round_shield,itm_kettle_hat,itm_leather_cap,itm_padded_cloth,itm_leather_armor,itm_scale_armor,itm_saddle_horse],
##   def_attrib|level(12),wp(60),knows_common,bandit_face1, bandit_face2],

#fac_slavers
##  ["slave_keeper","Slave Keeper","Slave Keepers",tf_guarantee_armor ,0,0,fac_slavers,
##   [itm_cudgel,itm_club,itm_woolen_cap,itm_rawhide_coat,itm_coarse_tunic,itm_nomad_armor,itm_nordic_shield,itm_nomad_boots,itm_wrapping_boots,itm_sumpter_horse],
##   def_attrib|level(10),wp(60),knows_common,bandit_face1, bandit_face2],
  ["slave_driver","Body Snatcher","Body Snatchers",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse,0,0,fac_slavers,
   [itm_bw_sp_nomen_robe_1, itm_gothic_hv_vampire_mace6, itm_gothic_hv_vampire_axe3, itm_dac_hood_c, itm_bn_slaver_boots, itm_wf_quarter_brown],str_12|agi_5|int_4|cha_4|level(14),wp_one_handed(100) | wp_two_handed(95),knows_common|knows_riding_3,bandit_face1,bandit_face2],
  ["slave_hunter","Resurrection Man","Resurrection Men",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,0,fac_slavers,
   [itm_wf_coltpocket, itm_wf_cartridges_100, itm_swad_baton_heavy, itm_ve_civilian_hat3b, itm_ve_clothes_adventurer_male1, itm_ve_clothes_adventurer_male_trousers1, itm_wf_quarter_black],str_8|agi_5|int_4|cha_4|level(18),wp_one_handed(115) | wp_two_handed(110) | wp_firearm(110),knows_common|knows_riding_3,bandit_face1,bandit_face2],
  ["slave_crusher","Burker","Burkers",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_gloves,0,0,fac_slavers,
   [itm_ext_mundus_breastplate_empire, itm_burker_chloroform_rag, itm_bw_sp_giant_hammer, itm_ironhammer_hammer, itm_inns_pc_mlk_hat_scarf_gry, itm_bw_sp_union_demi_gauntlets, itm_whn_w_vampirearmorgreaves, itm_wf_standardbred_black],str_20|agi_5|int_4|cha_4|level(22),wp_one_handed(130) | wp_two_handed(135) | wp_polearm(125),knows_common|knows_riding_4|knows_power_strike_3,bandit_face1,bandit_face2],
  ["slaver_chief","Anatomy Broker","Anatomy Brokers",tf_mounted|tf_guarantee_all_wo_ranged|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,0,fac_slavers,
   [itm_wf_beaumont_adams, itm_wf_cartridges_100, itm_k5_arkham_cane_sword_drawn, itm_ve_clothes_gala_male1, itm_ve_clothes_gala_male1_trousers, itm_ve_baf_hat6, itm_wf_thouroughbred_white],def_attrib|level(26),wp_one_handed(145) | wp_two_handed(140) | wp_firearm(145),knows_common|knows_riding_5|knows_power_strike_5,bandit_face1,bandit_face2],

#Rhodok tribal, Hunter, warrior, veteran, warchief






#  ["undead_walker","undead_walker","undead_walkers",tf_undead|tf_allways_fall_dead,0,0,fac_undeads,
#   [], 
#   def_attrib|level(3),wp(60),knows_common,undead_face1, undead_face2],
#  ["undead_horseman","undead_horseman","undead_horsemen",tf_undead|tf_allways_fall_dead|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse,0,0,fac_undeads,
#   [], 
#   def_attrib|level(19),wp(100),knows_common,undead_face1, undead_face2],
#  ["undead_nomad","undead_nomad","undead_nomads",tf_undead|tf_allways_fall_dead|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse,0,0,fac_black_khergits,
#   [], 
#   def_attrib|level(21),wp(100),knows_common|knows_riding_4,khergit_face1, khergit_face2],
#  ["undead","undead","undead",tf_undead|tf_allways_fall_dead,0,0,fac_undeads,
#   [], 
#   def_attrib|level(3),wp(60),knows_common,undead_face1, undead_face2],
#  ["hell_knight","hell_knight","hell_knights",tf_undead|tf_allways_fall_dead|tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_undeads,
#   [], 
#   def_attrib|level(23),wp(100),knows_common|knows_riding_3,undead_face1, undead_face2],



  ["follower_woman","Camp Laundress","Camp Laundresses",tf_female|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_gothic_hv_vampire_dagger3, itm_vaeg_fem_dress_blue, itm_vaeg_fem_kerchief, itm_vaeg_fem_shoes],def_attrib|level(7),wp_one_handed(75) | wp_throwing(80),knows_common,refugee_face1,refugee_face2],
  ["hunter_woman","Huntress","Huntresses",tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_commoners,
   [itm_wsc_sniper_crossbow, itm_k5_inq_salt_bolts, itm_gothic_hv_vampire_dagger4, itm_wf_female_hat_1a, itm_wf_rawhide_coat, itm_whn_lotd_leather_boots],str_8|agi_5|int_4|cha_4|level(12),wp_one_handed(90) | wp_crossbow(115),knows_common|knows_power_strike_1,refugee_face1,refugee_face2],
  ["fighter_woman","Sutler's Guard","Sutler's Guards",tf_female|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged,0,0,fac_commoners,
   [itm_wf_smithwesson2, itm_wf_cartridges_5, itm_wf_rifleman_knife, itm_wf_female_hat_1c, itm_ve_urban_dress2, itm_gothic_hv_vampire_shoes],def_attrib|level(17),wp_one_handed(110) | wp_firearm(125),knows_common|knows_riding_3|knows_power_strike_2|knows_athletics_2|knows_ironflesh_1,refugee_face1,refugee_face2],
  ["sword_sister","Sister of the Lantern","Sisters of the Lantern",tf_female|tf_mounted|tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_gothic_hv_witch_sword, itm_merc_repeating_hand_xbow, itm_merc_hand_xbow_bolts, itm_empire_med_shield2, itm_gothic_hv_master_huntercoat, itm_dac_plate_falcon_hood, itm_emp_armoured_boots4, itm_empire_warhorse],str_11|agi_8|int_4|cha_4|level(22),wp_one_handed(145) | wp_two_handed(130) | wp_crossbow(155) | wp_firearm(155),knows_common|knows_power_strike_3|knows_riding_5|knows_athletics_3|knows_ironflesh_2|knows_shield_2,refugee_face1,refugee_face2],

  ["refugee","Plague Refugee","Plague Refugees",tf_female|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_dac_female_hood, itm_k5_lady_puritan_dress_b, itm_bn_refugee_shoes],str_8|agi_5|int_4|cha_4|level(1),wp_one_handed(45) | wp_polearm(50),knows_common,refugee_face1,refugee_face2],
  ["peasant_woman","Mill Girl","Mill Girls",tf_female|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_gothic_hv_vampire_dagger2, itm_ve_urban_dress1, itm_ve_urban_dress_hat1, itm_vampire_shoes],def_attrib|level(3),wp_one_handed(55),knows_common,refugee_face1,refugee_face2],

 
  ["caravan_master","Caravan Master","Caravan Masters",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse,0,0,fac_commoners,
   [itm_sword_empire_a, itm_vaeg_civ_coat_a, itm_bn_caravan_boots, itm_wf_morgan_chestnut, itm_vaeg_civ_bowler],
   def_attrib|level(9),wp(100),knows_common|knows_riding_4|knows_ironflesh_3,mercenary_face_1, mercenary_face_2],

  ["kidnapped_girl","Kidnapped Girl","Kidnapped Girls",tf_hero|tf_female|tf_unmoveable_in_party_window,0,reserved,fac_commoners,
   [itm_dress,itm_leather_boots],
   def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x0000000180103006124925124928924900000000001c92890000000000000000],


#This troop is the troop marked as soldiers_end and town_walkers_begin
  ["town_walker_1","Townsman","Townsmen",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_ext_be_clothes_urban_male6, itm_ext_be_clothes_urban_male7, itm_ext_be_clothes_urban_male8, itm_wf_black_boots],
   def_attrib|level(4),wp(60),knows_common,man_face_young_1, man_face_old_2],
  ["town_walker_2","Townswoman","Townswomen",tf_female|tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_k1_bnw_caped_tunic, itm_k1_bnw_trousers_boots],
   def_attrib|level(2),wp(40),knows_common,woman_face_1,woman_face_2],
 ["khergit_townsman","Townsman","Townsmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_kingdom_6,
   [itm_wf_cowboy_shirt, itm_wf_cowboy_shirt_b, itm_wf_cowboy_shirt_d, itm_kherg_t1_straw_hat, itm_kherg_t1_brown_hat, itm_kherg_prospector_boots],def_attrib|level(4),wp(60),knows_common,swadian_face_younger_1,swadian_face_middle_2],
 ["khergit_townswoman","Townswoman","Townswomen",tf_female|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_lady_rural_olive, itm_kherg_lady_rural_slate, itm_kherg_lady_col_crimson, itm_kherg_lady_hat1_cream, itm_kherg_prospector_boots],def_attrib|level(2),wp(40),knows_common,woman_face_1,woman_face_2],
  ["sarranid_townsman", "Filth", "Filth", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_morningstar, itm_flintlock_pistol, itm_cartridges, itm_filthbody, itm_filthfeet], str_7|agi_5|int_4|cha_4|level(15), wpex(104, 103, 109, 106,117,109)|wp_firearm(100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xbff0052064deeffffffffffff00000000001efff90000000000000000],
  ["sarranid_townswoman", "Iron Soldier", "Iron Soldier", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_golemfistiron, itm_golemfistiron_dual, itm_blunderbuss, itm_bearings, itm_golemheadiron, itm_golembodyiron, itm_golemhandsiron, itm_golemfeetiron], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(143, 140, 129, 140,138,143), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  
#This troop is the troop marked as town_walkers_end and village_walkers_begin
  ["village_walker_1","Villager","Villagers",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_ext_be_clothes_rural_male2, itm_wf_black_boots],
   def_attrib|level(4),wp(60),knows_common,man_face_younger_1, man_face_older_2],
  ["village_walker_2","Villager","Villagers",tf_female|tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_ext_be_rural_dress1, itm_ext_be_rural_dress2, itm_wf_black_boots],
   def_attrib|level(2),wp(40),knows_common,woman_face_1,woman_face_2],

#This troop is the troop marked as village_walkers_end and spy_walkers_begin
  ["spy_walker_1","Townsman","Townsmen",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_ext_be_clothes_urban_male8, itm_wf_black_boots],
   def_attrib|level(4),wp(60),knows_common,man_face_middle_1, man_face_old_2],
  ["spy_walker_2","Townswoman","Townswomen",tf_female|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k1_bnw_caped_tunic, itm_k1_bnw_trousers_boots],
   def_attrib|level(2),wp(40),knows_common,woman_face_1,woman_face_2],
# Ryan END

#This troop is the troop marked as spy_walkers_end
# Zendar
  ["tournament_master","Tournament Master","Tournament Master",tf_hero, scn_zendar_center|entry(1),reserved,  fac_commoners,[itm_nomad_armor,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008414401e28f534c8a2d09],
  ["trainer","Trainer","Trainer",tf_hero, scn_zendar_center|entry(2),reserved,  fac_commoners,[itm_leather_jerkin,itm_hide_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000430c701ea98836781647f],
  ["constable_hareck_native_legacy","Constable Hareck","Constable Hareck",tf_hero, scn_zendar_center|entry(5),reserved,  fac_commoners,[itm_leather_jacket,itm_hide_boots],def_attrib|level(5),wp(20),knows_common,0x00000000000c41c001fb15234eb6dd3f],

# Ryan BEGIN
  ["ramun_the_slave_trader_native_legacy","Ramun, the slave trader","Ramun, the slave trader",tf_hero, no_scene,reserved, fac_commoners,[itm_leather_jacket,itm_hide_boots],def_attrib|level(5),wp(20),knows_common,0x0000000fd5105592385281c55b8e44eb00000000001d9b220000000000000000],

  ["guide","Quick Jimmy","Quick Jimmy",tf_hero, no_scene,0,  fac_commoners,[itm_coarse_tunic,itm_hide_boots],def_attrib|level(2),wp(20),knows_inventory_management_10, 0x00000000000c318301f24e38a36e38e3],
# Ryan END

  ["xerina_native_legacy","Xerina","Xerina",tf_hero|tf_female, scn_the_happy_boar|entry(5),reserved,  fac_commoners,[itm_leather_jerkin,itm_hide_boots],def_attrib|str_15|agi_15|level(39),wp(312),knows_power_strike_5|knows_ironflesh_5|knows_riding_6|knows_power_draw_4|knows_athletics_8|knows_shield_3,0x00000001ac0820074920561d0b51e6ed00000000001d40ed0000000000000000],
  ["dranton_native_legacy","Dranton","Dranton",tf_hero, scn_the_happy_boar|entry(2),reserved,  fac_commoners,[itm_leather_vest,itm_hide_boots],def_attrib|str_15|agi_14|level(42),wp(324),knows_power_strike_5|knows_ironflesh_7|knows_riding_4|knows_power_draw_4|knows_athletics_4|knows_shield_3,0x0000000a460c3002470c50f3502879f800000000001ce0a00000000000000000],
  ["kradus_native_legacy","Kradus","Kradus",tf_hero, scn_the_happy_boar|entry(3),reserved,  fac_commoners,[itm_padded_leather,itm_hide_boots],def_attrib|str_15|agi_14|level(43),wp(270),knows_power_strike_5|knows_ironflesh_7|knows_riding_4|knows_power_draw_4|knows_athletics_4|knows_shield_3,0x0000000f5b1052c61ce1a9521db1375200000000001ed31b0000000000000000],


#Tutorial
  ["tutorial_trainer","Training Ground Master","Training Ground Master",tf_hero, 0, 0, fac_commoners,[itm_robe,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008414401e28f534c8a2d09],
  ["tutorial_student_1","{!}tutorial_student_1","{!}tutorial_student_1",tf_guarantee_boots|tf_guarantee_armor, 0, 0, fac_neutral,
   [itm_practice_sword, itm_practice_shield, itm_leather_jerkin,itm_padded_leather,itm_leather_armor,itm_ankle_boots,itm_padded_coif,itm_footman_helmet],
   def_attrib|level(2),wp(20),knows_common, swadian_face_young_1, swadian_face_old_2],
  ["tutorial_student_2","{!}tutorial_student_2","{!}tutorial_student_2",tf_guarantee_boots|tf_guarantee_armor, 0, 0, fac_neutral,
   [itm_practice_sword, itm_practice_shield, itm_leather_jerkin,itm_padded_leather,itm_leather_armor,itm_ankle_boots,itm_padded_coif,itm_footman_helmet],
   def_attrib|level(2),wp(20),knows_common, swadian_face_young_1, swadian_face_old_2],
  ["tutorial_student_3","{!}tutorial_student_3","{!}tutorial_student_3",tf_guarantee_boots|tf_guarantee_armor, 0, 0, fac_neutral,
   [itm_practice_staff, itm_leather_jerkin,itm_padded_leather,itm_leather_armor,itm_ankle_boots,itm_padded_coif,itm_footman_helmet],
   def_attrib|level(2),wp(20),knows_common, swadian_face_young_1, swadian_face_old_2],
  ["tutorial_student_4","{!}tutorial_student_4","{!}tutorial_student_4",tf_guarantee_boots|tf_guarantee_armor, 0, 0, fac_neutral,
   [itm_practice_staff, itm_leather_jerkin,itm_padded_leather,itm_leather_armor,itm_ankle_boots,itm_padded_coif,itm_footman_helmet],
   def_attrib|level(2),wp(20),knows_common, swadian_face_young_1, swadian_face_old_2],

#Sargoth
  #halkard, hardawk. lord_taucard lord_caupard. lord_paugard

#Salt mine
  ["galeas_native_legacy","Galeas","Galeas",tf_hero, 0, reserved, fac_commoners,[itm_leather_jacket,itm_hide_boots],def_attrib|level(5),wp(20),knows_common,0x000000000004718201c073191a9bb10c],

#Dhorak keep

  ["farmer_from_bandit_village","Farmer","Farmers",tf_guarantee_armor,no_scene,reserved,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_ext_be_clothes_rural_male2, itm_bn_villager_wraps],
   def_attrib|level(4),wp(60),knows_common,man_face_middle_1, man_face_older_2],

  ["trainer_1","Trainer","Trainer",tf_hero, scn_training_ground_ranged_melee_1|entry(6),reserved,  fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(2),wp(20),knows_common,0x0000000d0d1030c74ae8d661b651c6840000000000000e220000000000000000],
  ["trainer_2","Trainer","Trainer",tf_hero, scn_training_ground_ranged_melee_2|entry(6),reserved,  fac_commoners,[itm_ext_be_clothes_urban_male6,itm_wf_black_boots],def_attrib|level(2),wp(20),knows_common,0x0000000e5a04360428ec253846640b5d0000000000000ee80000000000000000],
  ["trainer_3","Trainer","Trainer",tf_hero, scn_training_ground_ranged_melee_3|entry(6),reserved,  fac_commoners,[itm_ext_be_clothes_urban_male7,itm_wf_black_boots],def_attrib|level(2),wp(20),knows_common,0x0000000e4a0445822ca1a11ab1e9eaea0000000000000f510000000000000000],
  ["trainer_4","Trainer","Trainer",tf_hero, scn_training_ground_ranged_melee_4|entry(6),reserved,  fac_commoners,[itm_ext_be_clothes_urban_male8,itm_wf_black_boots],def_attrib|level(2),wp(20),knows_common,0x0000000e600452c32ef8e5bb92cf1c970000000000000fc20000000000000000],
  ["trainer_5","Trainer","Trainer",tf_hero, scn_training_ground_ranged_melee_5|entry(6),reserved,  fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(2),wp(20),knows_common,0x0000000e77082000150049a34c42ec960000000000000e080000000000000000],

# Ransom brokers.
  ["ransom_broker_1","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7, itm_ve_civilian_hat2, itm_wf_black_boots, itm_swad_baton_short],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_2","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_3","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male6,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_4","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male8,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_5","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_6","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_7","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male6,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_8","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male8,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_9","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["ransom_broker_10","Ransom_Broker","Ransom_Broker",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],

# Tavern traveler.
  ["tavern_traveler_1","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_2","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male6,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_3","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_4","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male8,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_5","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_6","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male6,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_7","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_8","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male8,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_9","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_traveler_10","Traveller","Traveller",tf_hero|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male6,itm_wf_black_boots],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],

# Tavern traveler.
  ["tavern_bookseller_1","Book_Merchant","Book_Merchant",tf_hero|tf_is_merchant|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7,itm_wf_black_boots,
               itm_book_tactics, itm_book_persuasion, itm_book_wound_treatment_reference, itm_book_leadership, 
               itm_book_intelligence, itm_book_training_reference, itm_book_surgery_reference],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],
  ["tavern_bookseller_2","Book_Merchant","Book_Merchant",tf_hero|tf_is_merchant|tf_randomize_face, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male8,itm_wf_black_boots,
               itm_book_wound_treatment_reference, itm_book_leadership, itm_book_intelligence, itm_book_trade, 
               itm_book_engineering, itm_book_weapon_mastery],def_attrib|level(5),wp(20),knows_common,merchant_face_1, merchant_face_2],

# Tavern minstrel.
  ["tavern_minstrel_1","Wandering Minstrel","Minstrel",tf_hero|tf_randomize_face|tf_guarantee_shield|tf_guarantee_armor|tf_guarantee_boots, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5, itm_wf_black_boots, itm_lute],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2], #lute
  ["tavern_minstrel_2","Wandering Bard","Minstrel",tf_hero|tf_randomize_face|tf_guarantee_shield|tf_guarantee_armor|tf_guarantee_boots, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male6, itm_wf_black_boots, itm_lyre],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2],  #early harp/lyre
  ["tavern_minstrel_3","Wandering Ashik","Minstrel",tf_hero|tf_randomize_face|tf_guarantee_shield|tf_guarantee_armor|tf_guarantee_boots, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male7, itm_wf_black_boots, itm_lute],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2], #lute/oud or rebab
  ["tavern_minstrel_4","Wandering Skald","Minstrel",tf_hero|tf_randomize_face|tf_guarantee_shield|tf_guarantee_armor|tf_guarantee_boots, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male8, itm_wf_black_boots, itm_lyre],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2], #No instrument or lyre
  ["tavern_minstrel_5","Wandering Troubadour","Minstrel",tf_hero|tf_randomize_face|tf_guarantee_shield|tf_guarantee_armor|tf_guarantee_boots, 0, reserved, fac_commoners,[itm_ext_be_clothes_urban_male5, itm_wf_black_boots, itm_lute],def_attrib|level(5),wp(20),knows_common,merchant_face_1,merchant_face_2], #Lute or Byzantine/Occitan lyra
  
#NPC system changes begin
#Companions
  ["kingdom_heroes_including_player_begin",  "kingdom_heroes_including_player_begin",  "kingdom_heroes_including_player_begin",  tf_hero, 0,reserved,  fac_kingdom_1,[],          lord_attrib,wp(220),knows_lord_1, 0x000000000010918a01f248377289467d],

  ["npc1","Borcha","Borcha",tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_khergit_armor,itm_nomad_boots,itm_knife],
   str_8|agi_7|int_12|cha_7|level(3),wp(60),knows_tracker_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_pathfinding_3|knows_athletics_2|knows_tracking_1|knows_riding_2, #skills 2/3 player at that level
   0x00000004bf086143259d061a9046e23500000000001db52c0000000000000000],
  ["npc2","Marnid","Marnid", tf_hero|tf_unmoveable_in_party_window, 0,reserved, fac_commoners,[itm_linen_tunic,itm_hide_boots,itm_club],
   str_7|agi_7|int_11|cha_6|level(1),wp(40),knows_merchant_npc|
   knows_trade_2|knows_weapon_master_1|knows_ironflesh_1|knows_wound_treatment_1|knows_athletics_2|knows_first_aid_1|knows_leadership_1,
   0x000000019d004001570b893712c8d28d00000000001dc8990000000000000000],
  ["npc3","Ymira","Ymira",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_dress,itm_woolen_hose,itm_knife],
   str_6|agi_9|int_11|cha_6|level(1),wp(20),knows_merchant_npc|
   knows_wound_treatment_1|knows_trade_1|knows_first_aid_3|knows_surgery_1|knows_athletics_1|knows_riding_1,
   0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ["npc4","Rolf","Rolf",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_leather_jerkin,itm_nomad_boots, itm_sword_medieval_a],
   str_10|agi_9|int_13|cha_10|level(10),wp(110),knows_warrior_npc|
   knows_weapon_master_2|knows_power_strike_2|knows_riding_2|knows_athletics_2|knows_power_throw_2|knows_first_aid_1|knows_surgery_1|knows_tactics_2|knows_leadership_2,
   0x000000057f1074002c75c6a8a58ad72e00000000001e1a890000000000000000],
  ["npc5","Baheshtur","Baheshtur",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_nomad_vest,itm_nomad_boots, itm_sword_khergit_1],
   str_9|agi_9|int_12|cha_7|level(5),wp(90),knows_warrior_npc|
   knows_riding_2|knows_horse_archery_3|knows_power_draw_3|knows_leadership_2|knows_weapon_master_1,
   0x000000088910318b5c6f972328324a6200000000001cd3310000000000000000],
  ["npc6","Firentis","Firentis",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_tabard,itm_nomad_boots, itm_sword_medieval_a],
   str_10|agi_12|int_10|cha_5|level(6),wp(105),knows_warrior_npc|
   knows_riding_2|knows_weapon_master_2|knows_power_strike_2|knows_athletics_3|knows_trainer_1|knows_leadership_1,
  0x00000002050052036a1895d0748f3ca30000000000000f0b0000000000000000],
  ["npc7","Deshavi","Deshavi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_ragged_outfit,itm_wrapping_boots, itm_hunting_bow, itm_arrows, itm_quarter_staff],
   str_8|agi_9|int_10|cha_6|level(2),wp(80),knows_tracker_npc|
   knows_tracking_2|knows_athletics_2|knows_spotting_1|knows_pathfinding_1|knows_power_draw_2,
   0x00000001fc08400533a15297634d44f400000000001e02db0000000000000000],
  ["npc8","Matheld","Matheld",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_tribal_warrior_outfit,itm_nomad_boots, itm_sword_viking_1],
   str_9|agi_10|int_9|cha_10|level(7),wp(90),knows_warrior_npc|
   knows_weapon_master_3|knows_power_strike_2|knows_athletics_2|knows_leadership_3|knows_tactics_1,
   0x00000005800c000637db8314e331e76e00000000001c46db0000000000000000],
  ["npc9","Alayen","Alayen",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_tabard,itm_nomad_boots, itm_sword_medieval_b_small],
   str_11|agi_8|int_7|cha_8|level(2),wp(100),knows_warrior_npc|
   knows_weapon_master_1|knows_riding_1|knows_athletics_1|knows_leadership_1|knows_tactics_1|knows_power_strike_1,
   0x000000030100300f499d5b391b6db8d300000000001dc2e10000000000000000],
  ["npc10","Bunduk","Bunduk",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_padded_leather,itm_nomad_boots, itm_crossbow, itm_bolts, itm_pickaxe],
   str_12|agi_8|int_9|cha_11|level(9),wp(105),knows_warrior_npc|
   knows_weapon_master_3|knows_tactics_1|knows_leadership_1|knows_ironflesh_3|knows_trainer_2|knows_first_aid_2,
   0x0000000a3f081006572c91c71c8d46cb00000000001e468a0000000000000000],
  ["npc11","Katrin","Katrin",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_leather_apron, itm_falchion, itm_wrapping_boots],
   str_8|agi_11|int_10|cha_10|level(8),wp(70),knows_merchant_npc|
   knows_weapon_master_1|knows_first_aid_1|knows_wound_treatment_2|knows_ironflesh_3|knows_inventory_management_5,
   0x0000000d7f0400035915aa226b4d975200000000001ea49e0000000000000000],
  ["npc12","Jeremus","Jeremus",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_pilgrim_disguise,itm_nomad_boots, itm_staff],
   str_8|agi_7|int_13|cha_7|level(4),wp(30),   knows_merchant_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_surgery_4|knows_wound_treatment_3|knows_first_aid_3,
   0x000000078000500e4f8ba62a9cd5d36d00000000001e36250000000000000000],
  ["npc13","Nizar","Nizar",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_nomad_robe,itm_nomad_boots, itm_scimitar, itm_courser],
   str_7|agi_7|int_12|cha_8|level(3),wp(80),knows_warrior_npc|
   knows_riding_2|knows_leadership_2|knows_athletics_2|knows_ironflesh_2|knows_power_strike_1|knows_weapon_master_1,
   0x00000004bf0475c85f4e9592de4e574c00000000001e369c0000000000000000],
  ["npc14","Lezalit","Lezalit",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_nobleman_outfit,itm_nomad_boots, itm_sword_medieval_b_small],
   str_9|agi_8|int_11|cha_8|level(5),wp(100),knows_warrior_npc|
   knows_trainer_4|knows_weapon_master_3|knows_leadership_2|knows_power_strike_1,
   0x00000001a410259144d5d1d6eb55e96a00000000001db0db0000000000000000],
  ["npc15","Artimenner","Artimenner",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_rich_outfit,itm_nomad_boots, itm_sword_medieval_b_small],
   str_9|agi_9|int_12|cha_8|level(7),wp(80),knows_warrior_npc|
   knows_tactics_2|knows_engineer_4|knows_trade_3|knows_tracking_1|knows_spotting_1,
   0x0000000f2e1021862b4b9123594eab5300000000001d55360000000000000000],
  ["npc16","Klethi","Klethi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_peasant_dress,itm_nomad_boots, itm_dagger, itm_throwing_knives],
   str_7|agi_11|int_8|cha_7|level(2),wp(80),knows_tracker_npc|
   knows_power_throw_3|knows_athletics_2|knows_power_strike_1,
   0x00000000000c100739ce9c805d2f381300000000001cc7ad0000000000000000],
  # === BEGIN SNS_COMPANIONS_17_34 ===
  ['npc17', 'Stheno', 'Stheno', 0x10000011, scn_village_88|entry(5), 0, fac_commoners, [itm_gorgonhead, itm_gorgonbody, itm_gorgonhands, itm_gorgonfeet, itm_medusa_bow, itm_medusa_arrows], 0x4000000040000000000000000000001b04040507, 0x4b5284a91948d10, 0x7009000001660000000020222000000000000, 0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ['npc18', 'Fortunato', 'Fortunato', 0x10000014, scn_town_6_catacombs|entry(1), 0, fac_commoners, [itm_partyhat, itm_partysuit, itm_partyhands, itm_partyfeet, itm_trowel, itm_bricks], 0x4000000040000000000000000000000f04040507, 0x27ca329cae258a8, 0x3030000000032000000000003000600000003, 0x000000030100300f499d5b391b6db8d300000000001dc2e10000000000000000],
  ['npc19', 'Oak', 'Oak', 0x10000014, scn_town_15_center|entry(8), 0, fac_commoners, [itm_woodenhead, itm_woodenbody, itm_woodenfeet, itm_woodenhands, itm_axe], 0x4000000040000000000000000000000904040507, 0x190671a0601b865, 0x1300000002132000000000002000000000000, 0x000000078000000036db6db6db6db6db00000000001db6db0000000000000000],
  ['npc20', 'Ash', 'Ash', 0x10000014, scn_town_12_center|entry(8), 0, fac_commoners, [itm_woodenhead, itm_woodenbody, itm_woodenfeet, itm_woodenhands, itm_poleaxe], 0x4000000040000000000000000000000504040507, 0xe4380fc770ec3a, 0x203000000000003000000000003, 0x000000078000000036db6db6db6db6db00000000001db6db0000000000000000],
  ['npc21', 'Thorn', 'Thorn', 0x10000014, scn_town_11_center|entry(8), 0, fac_commoners, [itm_woodenhead, itm_woodenbody, itm_woodenfeet, itm_woodenhands, itm_throwing_axes, itm_hatchet], 0x4000000040000000000000000000000704040507, 0x17c4f13c4f15049, 0x1040000001031000000020222000000000000, 0x000000078000000036db6db6db6db6db00000000001db6db0000000000000000],
  ['npc22', 'Lamia', 'Lamia', 0x10000013, scn_village_67_cave|entry(8), 0, fac_commoners, [itm_lamiahead, itm_lamiabody, itm_lamiafeet, itm_lamiahands, itm_lamiastaff], 0x4000000040000000000000000000001704041d0f, 0x3b5063d4fe3fd00, 0x3300000002132000000800002000000000330, 0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ['npc23', 'Crossbones', 'Crossbones', 0x10000012, scn_village_31|entry(5), 0, fac_commoners, [itm_crossboneshelm, itm_crossbonesarmor, itm_crossbonesboots, itm_crossbonesgloves, itm_skullclub, itm_skullclub_dual], 0x4000000000000000000000000000001904040d1f, 0x3f51144d03455fe, 0x3300000001330000000020222393000000000, 0x00000007bf00f00936df6db73b7dbeff00000000001db6fb0000000000000000],
  ['npc24', 'The Undying Sword of Vlad Dracula', 'The Undying Sword of Vlad Dracula', 0x10000014, scn_village_25|entry(5), 0, fac_commoners, [itm_invisblade], 0x4000000040000000000000000000001304041d0f, 0x368c7330d034cd3, 0x7700000002172000000000002000000000000, 0x00000007800000005fffffffffffffff00000000001effff0000000000000000],
  ['npc25', 'Dupin', 'Dupin', 0x10000010, scn_town_17_tavern|entry(8), 0, fac_commoners, [itm_silverspectacles, itm_light_leather, itm_light_leather_boots, itm_flintlock_pistol, itm_cartridges, itm_ravengloves], 0x4000000040000000000000000000000b04040507, 0x821d0811e8751bc82, 0x1100000000182000000000003000000000003, 0x00000007bf0024c4361b6db60321b0dd00000000001db6fb0000000000000000],
  ['npc26', 'Rasputin', 'Rasputin', 0x10000012, scn_zendar_center|entry(8), 0, fac_commoners, [itm_rasputinrobe, itm_rasputinhead, itm_rasputinstaff], 0x4000000040000000000000000000000d04040507, 0x2309220c9e2288f, 0x1300000002113000000006002000000000000, 0x0000000c7f00328836db6db76d6db6db00000000001db6fb0000000000000000],
  ['npc27', 'The Raven', 'The Raven', 0x10000015, scn_zendar_reliquary|entry(1), 0, fac_commoners, [itm_ravenhead, itm_ravenclaws], 0x4000000040000000000000000000000304040507, 0xa4220a02909836, 0x1200000001030000000020222000000000000, 0x0000000c7f00328836db6db76d6db6db00000000001db6fb0000000000000000],
  ['npc28', 'The Relentless Hunter', 'The Relentless Hunter', 0x10000014, 0, 0, fac_commoners, [itm_hunter_crossbow2, itm_hunter_bolts2], 0x4000000040000000000000000000001504040507, 0x3a4e6398eb3b4dd, 0x70000000010b0000000020222600000000000, 0x00000007800000005fffffffffffffff00000000001effff0000000000000000],
  ['npc29', 'The Behemoth Worm', 'The Behemoth Worm', 0x10000014, 0, 0, fac_commoners, [itm_mephhead, itm_mephwrath], 0x4000000040000000000000000000001d04040507, 0x49d3849d264fd43, 0x9a00000002132000000000002800000000000, 0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ['npc30', 'Poe', 'Poe', 0x10000014, scn_village_20|entry(5), 0, fac_commoners, [itm_poedagger, itm_poehead, itm_poebody, itm_poefeet, itm_poehands], 0x4000000040000000000000000000001104040507, 0x2bcb12c8ae2e4be, 0x3300000000326000000000003000000000003, 0x0000000c7f00328836db6db76d6db6db00000000001db6fb0000000000000000],
  ['npc31', 'Smitty', 'Smitty', 0x10000010, scn_barter_town|entry(4), 0, fac_commoners, [itm_fawkesmask, itm_light_leather, itm_light_leather_boots, itm_blunderbuss, itm_bearings, itm_falchion], 0x4000000040000000000000000000000a080a0d0b, 0x781cc6c1c46619c75, 0x1200000002132000000000002000300000000, 0x000000013f00000236db6db6db6db6db00000000001db6db0000000000000000],
  ['npc32', 'Shiner', 'Shiner', 0x10000010, scn_barter_town|entry(3), 0, fac_commoners, [itm_dustyhat, itm_fur_coat, itm_leather_boots, itm_leather_gloves, itm_coachgun, itm_cartridges, itm_knife], 0x4000000040000000000000000000000a0a080b0d, 0x781a8691b86e1a070, 0x200000000023000000000003000000000003, 0x0000000fff003212361b61b7fb6db63c00000000001db6c30000000000000000],
  ['npc33', 'Ishtar', 'Ishtar', 0x10000011, scn_village_41|entry(7), 0, fac_neutral, [itm_monstertalon, itm_monstertalon_dual], 0x4000000040000000000000000000001e04041d0f, 0x4d14d4c12c4c946, 0xba00000002bb2000000000002000000000000, 0x00000001940c100226db933b2570d59200000000001e46ee0000000000000000],
  ['npc34', 'The Easterner', 'The Easterner', 0x10000010, 0, 0, fac_neutral, [itm_spirit_helmet, itm_spirit_armor, itm_spirit_boots, itm_spirit_sword, itm_spirit_stars], 0x4000000000000000000000000000001e04040d1f, 0x4f1415454f51147, 0xba000000021b2000000000002000000000000, 0x000000018e00238a5fc77d800000000000000000001db6fb0000000000000000],
  # === END SNS_COMPANIONS_17_34 ===
#NPC system changes end


#governers olgrel rasevas                                                                        Horse          Bodywear                Footwear_in                     Footwear_out                    Armor                       Weapon                  Shield                  Headwaer
  ["kingdom_1_lord","King Harlaus","Harlaus",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_ext_mundus_bnw_armour_spa, itm_k5_npc_civ_executioner_coat, itm_k5_inq_winged_iron_sallet, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_salem_halberd_b, itm_k5_inq_solomon_cross_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_salem_halberd_a, itm_gothic_hv_vampire_sword4, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(260) | wp_two_handed(280) | wp_polearm(310) | wp_crossbow(280) | wp_firearm(250),knight_skills_5|knows_trainer_5|knows_riding_4,0x0000000f45041105241acd2b5a66a86900000000001e98310000000000000000,swadian_face_older_2],
  ["kingdom_2_lord","King Yaroglek","Yaroglek",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_ext_be_ria_leader1, itm_bw_sp_blackgod_knight, itm_ve_ria_leader1, itm_bw_sp_throd_helmet_black, itm_vaeg_hetman_papakha, itm_black_greaves, itm_vaeg_black_cav_boots, itm_bw_sp_blackgod_knight_gauntlets, itm_vaeg_mosin_carbine, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_5,wp(220) | wp_firearm(100),knight_skills_5|knows_trainer_4|knows_riding_4,0x0000000ec50001400a2269f919dee11700000000001cc57d0000000000000000,vaegir_face_old_2],
  ["kingdom_3_lord","Sanjar Khan","Sanjar",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_marshal, itm_kherg_civ_marshal, itm_kherg_baron_tophat_blk, itm_kherg_civ_tophat_blk, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_hand_gatling, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_5,wp_one_handed(260) | wp_two_handed(220) | wp_polearm(180) | wp_archery(60) | wp_crossbow(60) | wp_throwing(160) | wp_firearm(360),knight_skills_5|knows_trainer_6|knows_riding_4,0x0000000cee0051cc44be2d14d370c65c00000000001ed6df0000000000000000,khergit_face_old_2],
  ["kingdom_4_lord","King Ragnar","Ragnar",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_inns_pc_mlk_div_armor_hv_vangard, itm_k4_npc_civ_black_admiral_coat, itm_k4_wh_hazard_helmet, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_diving_gloves, itm_k4_wh_anchor_greataxe, itm_k4_wh_cthulhu_shield, itm_k4_wh_abyssal_axe, itm_lab_harpoon_throwing],knight_attrib_5,wp_one_handed(290) | wp_two_handed(310) | wp_polearm(260) | wp_throwing(250) | wp_crossbow(220),knight_skills_5|knows_trainer_4,0x0000000e2c0c028a068e8c18557b12a500000000001c0fe80000000000000000,nord_face_older_2],
  ["kingdom_5_lord","King Graveth","Graveth",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_entenaii_armour_emperor, itm_bw_sp_entenaii_uniform_noble, itm_bw_sp_entenaii_helmet_emperor, itm_ve_baf_hat1, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_entenaii_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_30|agi_16|int_18|cha_24|level(42),wp_one_handed(260) | wp_two_handed(280) | wp_polearm(310) | wp_crossbow(250) | wp_firearm(280),knows_ironflesh_8|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_6|knows_leadership_9|knows_tactics_7|knows_weapon_master_6,0x0000000efc04119225848dac5d50d62400000000001d48b80000000000000000,rhodok_face_old_2],
  ["kingdom_6_lord", "Typhon, Father of All Monsters", "Kingdom 6 Lord", tf_undead|tf_hero, 0, 0, fac_kingdom_6, [itm_monsterbulk, itm_monstercoils, itm_monsterhands, itm_monstereviscerator, itm_monsterserpents], str_18|agi_17|int_12|cha_20|level(30), wpex(240, 222, 249, 231,241,234), knows_leadership_7|knows_prisoner_management_3|knows_tactics_5|knows_trainer_5|knows_riding_6|knows_athletics_4|knows_power_strike_6|knows_ironflesh_5, 0xefc04119225848dac5d50d62400000000001d48b80000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],


#    Imbrea   Belinda Ruby Qaelmas Rose    Willow 
#  Alin  Ganzo            Zelka Rabugti
#  Qlurzach Ruhbus Givea_alsev  Belanz        Bendina  
# Dunga        Agatha     Dibus Crahask
  
#                                                                               Horse                   Bodywear                Armor                               Footwear_in                 Footwear_out                        Headwear                    Weapon               Shield
  #Swadian civilian clothes: itm_courtly_outfit itm_gambeson itm_blue_gambeson itm_red_gambeson itm_nobleman_outfit itm_rich_outfit itm_short_tunic itm_tabard
  #Older knights with higher skills moved to top
  ["knight_1_1","Count Klargus","Klargus",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_ext_mundus_bnw_armour_mil, itm_k5_npc_civ_executioner_coat, itm_k5_npc_battle_masked_hat_b, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_silver_wing_partisan, itm_k5_inq_solomon_cross_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_inquisitor_execution_axe, itm_gothic_hv_vampire_sword6, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(235) | wp_two_handed(255) | wp_polearm(280) | wp_crossbow(245) | wp_firearm(245),knight_skills_5|knows_trainer_1|knows_trainer_3|knows_riding_4,0x0000000c3e08601414ab4dc6e39296b200000000001e231b0000000000000000,swadian_face_older_2],
  ["knight_1_2","Count Delinard","Delinard",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_3, itm_ext_be_clothes_urban_male6, itm_k5_inq_winged_iron_sallet, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_puritan_billhook, itm_k5_inq_solomon_cross_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_anti_cavalry_pike, itm_gothic_hv_vampire_sword7, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(235) | wp_two_handed(250) | wp_polearm(275) | wp_crossbow(240) | wp_firearm(240),knight_skills_5|knows_riding_4,0x0000000c0f0c320627627238dcd6599400000000001c573d0000000000000000,swadian_face_young_2],
  ["knight_1_3","Count Haringoth","Haringoth",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_3, itm_k5_npc_civ_executioner_coat, itm_k5_npc_battle_masked_hat_b, itm_k5_npc_civ_inquisitor_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_inquisitor_execution_axe, itm_k5_inq_solomon_cross_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_salem_halberd_a, itm_gothic_hv_vampire_sword8, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(230) | wp_two_handed(250) | wp_polearm(275) | wp_crossbow(235) | wp_firearm(235),knight_skills_5|knows_trainer_3|knows_riding_4,0x0000000cb700210214ce89db276aa2f400000000001d36730000000000000000,swadian_face_young_2],
  ["knight_1_4","Count Clais","Clais",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_2, itm_ext_be_clothes_urban_male7, itm_k5_inq_winged_iron_sallet, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_inquisitor_execution_axe, itm_k5_inq_solomon_cross_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_salem_glaive_halberd, itm_gothic_hv_vampire_mace4, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(230) | wp_two_handed(245) | wp_polearm(270) | wp_crossbow(235) | wp_firearm(235),knight_skills_5|knows_trainer_4|knows_riding_4,0x0000000c370c1194546469ca6c4e450e00000000001ebac40000000000000000,swadian_face_older_2],
  ["knight_1_5","Count Deglan","Deglan",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_2, itm_k5_npc_civ_hunter_frock, itm_k5_npc_battle_masked_hat_b, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_silver_wing_partisan, itm_k5_inq_silver_engraved_pavise, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_inquisitor_execution_axe, itm_gothic_hv_vampire_mace5, itm_k1_inq_scripture_tome_shield],knight_attrib_4,wp_one_handed(225) | wp_two_handed(245) | wp_polearm(270) | wp_crossbow(230) | wp_firearm(230),knight_skills_4|knows_trainer_6|knows_riding_4,0x0000000c0c1064864ba34e2ae291992b00000000001da8720000000000000000,swadian_face_older_2],
  ["knight_1_6","Count Tredian","Tredian",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_1, itm_k5_npc_civ_executioner_coat, itm_k5_inq_winged_iron_sallet, itm_k5_npc_civ_inquisitor_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_inquisitor_execution_axe, itm_k5_inq_solomon_cross_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_anti_cavalry_pike, itm_gothic_hv_vampire_mace6, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(225) | wp_two_handed(245) | wp_polearm(265) | wp_crossbow(230) | wp_firearm(230),knight_skills_4|knows_trainer_4|knows_riding_4,0x0000000c0a08038736db74c6a396a8e500000000001db8eb0000000000000000,swadian_face_older_2],
  ["knight_1_7","Count Grainwad","Grainwad",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_1, itm_ext_be_clothes_urban_male8, itm_k5_npc_battle_masked_hat_b, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_salem_halberd_b, itm_k5_inq_st_raban_tower_shield, itm_k1_inq_de_hand_xbow, itm_k1_hand_xbow_bolts, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_salem_halberd_a, itm_whn_lotd_nordic_sword, itm_k1_inq_scripture_tome_shield],knight_attrib_5,wp_one_handed(225) | wp_two_handed(245) | wp_polearm(265) | wp_crossbow(230) | wp_firearm(230),knight_skills_4|knows_trainer_4|knows_riding_4,0x0000000c1e001500589dae4094aa291c00000000001e37a80000000000000000,swadian_face_young_2],
  ["knight_1_8","Count Ryis","Ryis",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_gothic_hv_vampire_armour7, itm_k5_npc_civ_hunter_frock, itm_k5_npc_battle_masked_hat_b, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_van_helsing_xbow, itm_k5_inq_master_silver_bolts, itm_k5_inq_relief_steel_pavise, itm_gothic_hv_witch_rapier, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_salem_glaive_halberd, itm_gothic_hv_vampire_axe2, itm_k1_inq_scripture_tome_shield],knight_attrib_4,wp_one_handed(230) | wp_polearm(205) | wp_crossbow(280),knight_skills_4|knows_riding_4,0x0000000c330855054aa9aa431a48d74600000000001ed5240000000000000000,swadian_face_older_2],

#Swadian younger knights  
  ["knight_1_9","Count Plais","Plais",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_gothic_hv_vampire_armour8, itm_ext_be_clothes_urban_male5, itm_k5_npc_battle_masked_hat_a, itm_k5_npc_civ_inquisitor_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_gauntlet, itm_k5_inq_six_barrel_carbine, itm_k5_inq_silver_bullets, itm_k5_inq_silver_engraved_pavise, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_inquisitor_execution_axe, itm_gothic_hv_vampire_axe3, itm_k1_inq_scripture_tome_shield],knight_attrib_3,wp_one_handed(225) | wp_polearm(200) | wp_firearm(275),knight_skills_3|knows_riding_4,0x0000000c0f08000458739a9a1476199800000000001fb6f10000000000000000,swadian_face_old_2],
  ["knight_1_10","Count Mirchaud","Mirchaud",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_armored_robe_2, itm_k5_npc_civ_executioner_coat, itm_k5_npc_battle_master_hat, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_van_helsing_xbow, itm_k5_inq_master_silver_bolts, itm_k5_inq_relief_steel_pavise, itm_gothic_hv_witch_rapier, itm_k1_inq_steam_courser_t4, itm_k5_inq_anti_cavalry_pike, itm_gothic_hv_vampire_axe4, itm_k1_inq_scripture_tome_shield],knight_attrib_3,wp_one_handed(225) | wp_polearm(200) | wp_crossbow(275),knight_skills_3|knows_riding_4,0x0000000c0610351048e325361d7236cd00000000001d532a0000000000000000,swadian_face_older_2],
  ["knight_1_11","Count Stamar","Stamar",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_armored_robe_2, itm_k5_npc_civ_hunter_frock, itm_k5_npc_battle_masked_hat_b, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_gauntlet, itm_k5_inq_six_barrel_carbine, itm_k5_inq_silver_bullets, itm_k5_inq_silver_engraved_pavise, itm_gothic_hv_witch_rapier, itm_k1_inq_steam_courser_t4, itm_k5_inq_salem_halberd_a, itm_gothic_hv_vampire_sword4, itm_k1_inq_scripture_tome_shield],knight_attrib_3,wp_one_handed(225) | wp_polearm(200) | wp_firearm(270),knight_skills_3|knows_riding_4,0x0000000c03104490280a8cb2a24196ab00000000001eb4dc0000000000000000,swadian_face_older_2],
  ["knight_1_12","Count Meltor","Meltor",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_armored_robe_1, itm_ext_be_clothes_urban_male6, itm_k5_npc_battle_master_hat, itm_k5_npc_civ_inquisitor_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_mail_mittens, itm_k5_inq_van_helsing_xbow, itm_k5_inq_silver_bolts, itm_k5_inq_relief_steel_pavise, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_salem_glaive_halberd, itm_gothic_hv_vampire_sword5, itm_k1_inq_scripture_tome_shield],knight_attrib_3,wp_one_handed(220) | wp_polearm(195) | wp_crossbow(270),knight_skills_3|knows_riding_4,0x0000000c2a0805442b2c6cc98c8dbaac00000000001d389b0000000000000000,swadian_face_older_2],
  ["knight_1_13","Count Beranz","Beranz",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_armored_robe_1, itm_k5_npc_civ_executioner_coat, itm_k5_npc_battle_masked_hat_a, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_gauntlet, itm_k5_inq_six_barrel_carbine, itm_k5_inq_silver_bullets, itm_k5_inq_silver_engraved_pavise, itm_gothic_hv_witch_rapier, itm_k1_inq_steam_courser_t4, itm_k5_inq_inquisitor_execution_axe, itm_gothic_hv_vampire_sword6, itm_k1_inq_scripture_tome_shield],knight_attrib_2,wp_one_handed(220) | wp_polearm(195) | wp_firearm(270),knight_skills_2|knows_riding_4,0x0000000c380c30c2392a8e5322a5392c00000000001e5c620000000000000000,swadian_face_older_2],
  ["knight_1_14","Count Rafard","Rafard",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_gothic_hv_vampire_plate_armour, itm_k5_npc_civ_hunter_frock, itm_bw_sp_vitzland_salet_heavy_2, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_solomon_cross_shield, itm_k5_inq_silver_wing_partisan, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_anti_cavalry_pike, itm_gothic_hv_vampire_sword7, itm_k1_inq_scripture_tome_shield],knight_attrib_2,wp_one_handed(250) | wp_two_handed(235) | wp_polearm(285),knight_skills_3|knows_trainer_6|knows_riding_4,0x0000000c3f10000532d45203954e192200000000001e47630000000000000000,swadian_face_older_2],
  ["knight_1_15","Count Regas","Regas",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_gothic_hv_vampire_plate_armour_carstein, itm_ext_be_clothes_urban_male7, itm_bw_sp_vitzland_salet_guard_2, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_silver_engraved_pavise, itm_k5_inq_nitre_lucerne_hammer, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_salem_halberd_a, itm_gothic_hv_vampire_sword8, itm_k1_inq_scripture_tome_shield],knight_attrib_4,wp_one_handed(245) | wp_two_handed(240) | wp_polearm(280),knight_skills_2|knows_riding_4,0x0000000c5c0840034895654c9b660c5d00000000001e34530000000000000000,swadian_face_young_2],
  ["knight_1_16","Count Devlian","Devlian",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_3, itm_k5_npc_civ_executioner_coat, itm_bw_sp_vitzland_salet_heavy_2, itm_k5_npc_civ_inquisitor_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_solomon_cross_shield, itm_k5_inq_silver_wing_partisan, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_salem_glaive_halberd, itm_gothic_hv_vampire_mace4, itm_k1_inq_scripture_tome_shield],knight_attrib_1,wp_one_handed(245) | wp_two_handed(230) | wp_polearm(280),knight_skills_2|knows_riding_4,0x000000095108144657a1ba3ad456e8cb00000000001e325a0000000000000000,swadian_face_young_2],
  ["knight_1_17","Count Rafarch","Rafarch",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_2, itm_k5_npc_civ_hunter_frock, itm_bw_sp_vitzland_salet_guard, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_h_gauntlet, itm_k5_inq_silver_engraved_pavise, itm_k5_inq_nitre_lucerne_hammer, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_inquisitor_execution_axe, itm_gothic_hv_vampire_mace5, itm_k1_inq_scripture_tome_shield],knight_attrib_2,wp_one_handed(240) | wp_two_handed(235) | wp_polearm(275),knight_skills_1|knows_trainer_4|knows_riding_3,0x0000000c010c42c14d9d6918bdb336e200000000001dd6a30000000000000000,swadian_face_young_2],
  ["knight_1_18","Count Rochabarth","Rochabarth",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_k5_npc_battle_church_guard_1, itm_ext_be_clothes_urban_male8, itm_bw_sp_vitzland_salet_heavy_2, itm_k5_npc_civ_buckle_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_solomon_cross_shield, itm_k5_inq_blackwood_heavy_halberd, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_anti_cavalry_pike, itm_gothic_hv_vampire_mace6, itm_k1_inq_scripture_tome_shield],knight_attrib_3,wp_one_handed(240) | wp_two_handed(230) | wp_polearm(275),knight_skills_1|knows_riding_3,0x0000000c150045c6365d8565932a8d6400000000001ec6940000000000000000,swadian_face_young_2],
  ["knight_1_19","Count Despin","Despin",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_gothic_hv_vampire_armour9, itm_k5_npc_civ_executioner_coat, itm_k5_inq_winged_iron_sallet, itm_k5_npc_civ_inquisitor_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_gauntlet, itm_k5_inq_st_raban_tower_shield, itm_k5_inq_silver_wing_partisan, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_salem_halberd_a, itm_whn_lotd_nordic_sword, itm_k1_inq_scripture_tome_shield],knight_attrib_1,wp_one_handed(235) | wp_two_handed(225) | wp_polearm(270),knight_skills_1|knows_riding_3,0x00000008200012033d9b6d4a92ada53500000000001cc1180000000000000000,swadian_face_young_2],
  ["knight_1_20","Count Montewar","Montewar",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_gothic_hv_vampire_armour13, itm_k5_npc_civ_hunter_frock, itm_bw_sp_vitzland_salet_guard_2, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_scale_gauntlets, itm_k5_inq_silver_engraved_pavise, itm_k5_inq_nitre_lucerne_hammer, itm_winged_mace, itm_k1_inq_steam_courser_t4, itm_k5_inq_salem_glaive_halberd, itm_gothic_hv_vampire_axe2, itm_k1_inq_scripture_tome_shield],knight_attrib_2,wp_one_handed(235) | wp_two_handed(230) | wp_polearm(270),knight_skills_1|knows_riding_3,0x0000000c4d0840d24a9b2ab4ac2a332400000000001d34db0000000000000000,swadian_face_young_2],



  
#  ["knight_1_21", "Lord Swadian 21", "knight_1_7", tf_hero, 0, reserved,  fac_kingdom_1, [itm_saddle_horse,      itm_ragged_outfit,      itm_heraldic_mail_with_surcoat,           itm_nomad_boots,            itm_splinted_greaves,                itm_great_helmet, itm_gauntlets,           itm_sword_medieval_c,   itm_sword_two_handed_a,   itm_tab_shield_heater_cav_a],   knight_attrib_2,wp(150),knight_skills_2, 0x0000000c4d0840d24a9b2ab4ac2a332400000000001d34db0000000000000000, swadian_face_young_2],
 # ["knight_1_22", "Lord Swadian 22", "knight_1_8", tf_hero, 0, reserved,  fac_kingdom_1, [itm_saddle_horse,      itm_short_tunic,       itm_heraldic_mail_with_surcoat,           itm_leather_boots,          itm_mail_chausses,                   itm_winged_great_helmet, itm_gauntlets,       itm_bastard_sword_a,  itm_sword_two_handed_a,  itm_tab_shield_heater_d],    knight_attrib_3,wp(180),knight_skills_3|knows_trainer_4, 0x0000000c370c1194546469ca6c4e450e00000000001ebac40000000000000000, swadian_face_older_2],
#  ["knight_1_23", "Lord Swadian 23", "knight_1_9", tf_hero, 0, reserved,  fac_kingdom_1, [itm_hunter,            itm_rich_outfit,        itm_mail_hauberk,                   itm_woolen_hose,            itm_mail_chausses,                   itm_guard_helmet, itm_gauntlets,         itm_sword_medieval_c,    itm_tab_shield_heater_d],      knight_attrib_4,wp(200),knight_skills_4|knows_trainer_6, 0x0000000c0c1064864ba34e2ae291992b00000000001da8720000000000000000, swadian_face_older_2],
#  ["knight_1_24", "Lord Swadian 24", "knight_1_0", tf_hero, 0, reserved,  fac_kingdom_1, [itm_hunter,            itm_tabard,      itm_heraldic_mail_with_surcoat,               itm_leather_boots,          itm_mail_boots,                      itm_winged_great_helmet, itm_gauntlets, itm_bastard_sword_b, itm_sword_two_handed_b,  itm_tab_shield_heater_cav_b], knight_attrib_5,wp(240),knight_skills_5|knows_trainer_5, 0x0000000c0a08038736db74c6a396a8e500000000001db8eb0000000000000000, swadian_face_older_2],

  
  
  ["knight_2_1","Boyar Vuldrat","Vuldrat",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_ext_be_clothes_urban_male5, itm_dac_njrobe, itm_vaeg_wg_general_coat, itm_great_helmet, itm_leather_cap, itm_black_greaves, itm_vaeg_black_cav_boots, itm_bw_sp_blackgod_knight_gauntlets, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_1,wp(130) | wp_firearm(100),knight_skills_1|knows_trainer_3|knows_riding_3,0x00000005590011c33d9b6d4a92ada53500000000001cc1180000000000000000,vaegir_face_middle_2],
  ["knight_2_2","Boyar Naldera","Naldera",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_plate_armour_gold, itm_black_armor, itm_vaeg_hetman_cherkeska, itm_bw_sp_blackgod_knight_helmet, itm_vaeg_kuchma_fur, itm_iron_greaves, itm_vaeg_cossack_boots, itm_bw_sp_throd_gauntlets, itm_vaeg_mosin_carbine, itm_vaeg_rifle_ammo, itm_gothic_hv_vampire_bardiche, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_2,wp(160) | wp_firearm(100),knight_skills_2|knows_riding_4,0x0000000c2a0015d249b68b46a98e176400000000001d95a40000000000000000,vaegir_face_old_2],
  ["knight_2_3","Boyar Meriga","Meriga",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour25, itm_vaeg_wg_kornilov_coat, itm_bw_sp_throd_helmet, itm_vaeg_papakha_black_fur, itm_splinted_greaves, itm_vaeg_infantry_boots, itm_gothic_hv_vampire_gauntlets6, itm_vaeg_trench_shotgun, itm_vaeg_rifle_ammo, itm_bw_sp_sledgehammer, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_3,wp(190) | wp_firearm(100),knight_skills_3|knows_riding_4,0x0000000c131031c546a38a2765b4c86000000000001e58d30000000000000000,vaegir_face_older_2],
  ["knight_2_4","Boyar Khavel","Khavel",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_ext_be_ria_cavalry1, itm_heraldic_mail_with_tabard, itm_vaeg_boyar_mask_helm, itm_vaeg_markov_cap, itm_mail_chausses, itm_nomad_boots, itm_gothic_hv_vampire_gauntlets4, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_gothic_hv_witch_sword, itm_gothic_hv_vampire_bardiche3, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_4,wp(220) | wp_firearm(100),knight_skills_4|knows_riding_4,0x0000000c2f0832c748f272540d8ab65900000000001d34e60000000000000000,vaegir_face_older_2],
  ["knight_2_5","Boyar Doru","Doru",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour26, itm_bw_sp_throd_robe_god, itm_vaeg_wg_colonel_coat, itm_black_helmet, itm_vaeg_rotm_cap, itm_splinted_leather_greaves, itm_vaeg_serf_puttees, itm_gothic_hv_vampire_gauntlets3, itm_vaeg_red_death_flamer, itm_vaeg_flame_ammo, itm_gothic_hv_vampire_bardiche2, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_5,wp(250) | wp_firearm(100),knight_skills_5|knows_riding_4,0x0000000e310061435d76bb5f55bad9ad00000000001ed8ec0000000000000000,vaegir_face_older_2],
  ["knight_2_6","Boyar Belgaru","Belgaru",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour27, itm_coat_of_plates, itm_bw_sp_vitzland_salet_heavy, itm_vaeg_kubanka_white, itm_black_greaves, itm_vaeg_black_cav_boots, itm_gauntlets, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_1,wp(130) | wp_firearm(100),knight_skills_1|knows_trainer_3|knows_riding_3,0x0000000a0100421038da7157aa4e430a00000000001da8bc0000000000000000,vaegir_face_middle_2],
  ["knight_2_7","Boyar Ralcha","Ralcha",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_ext_be_ria_infantry8, itm_cuir_bouilli, itm_vaeg_wg_rotm_coat, itm_guard_helmet, itm_vaeg_kubanka_black, itm_iron_greaves, itm_vaeg_cossack_boots, itm_bw_sp_blackgod_knight_gauntlets, itm_vaeg_mosin_carbine, itm_vaeg_rifle_ammo, itm_gothic_hv_vampire_bardiche, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_2,wp(160) | wp_firearm(100),knight_skills_2|knows_trainer_4|knows_riding_4,0x0000000c04100153335ba9390b2d277500000000001d89120000000000000000,vaegir_face_old_2],
  ["knight_2_8","Boyar Vlan","Vlan",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_vaeg_wg_general_coat, itm_khergit_guard_armor, itm_bascinet, itm_vaeg_kubanka_gray, itm_splinted_greaves, itm_vaeg_infantry_boots, itm_bw_sp_throd_gauntlets, itm_vaeg_trench_shotgun, itm_vaeg_rifle_ammo, itm_bw_sp_sledgehammer, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_3,wp(200) | wp_firearm(100),knight_skills_3|knows_trainer_5|knows_riding_4,0x0000000c00046581234e8da2cdd248db00000000001f569c0000000000000000,vaegir_face_older_2],
  ["knight_2_9","Boyar Mleza","Mleza",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_ext_be_ria_cavalry4, itm_bw_sp_union_culsar_helmet_4, itm_vaeg_papakha_black, itm_mail_chausses, itm_nomad_boots, itm_gothic_hv_vampire_gauntlets6, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_gothic_hv_witch_sword, itm_gothic_hv_vampire_bardiche3, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_4,wp(230) | wp_firearm(100),knight_skills_4|knows_riding_4,0x0000000c160451d2136469c4d9b159ad00000000001e28f10000000000000000,vaegir_face_older_2],
  ["knight_2_10","Boyar Nelag","Nelag",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_heraldic_mail_with_surcoat, itm_vaeg_wg_kornilov_sgt, itm_strange_helmet, itm_vaeg_cossack_cap, itm_splinted_leather_greaves, itm_vaeg_serf_puttees, itm_gothic_hv_vampire_gauntlets4, itm_vaeg_red_death_flamer, itm_vaeg_flame_ammo, itm_gothic_hv_vampire_bardiche2, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_5,wp(260) | wp_firearm(100),knight_skills_5|knows_trainer_6|knows_riding_4,0x0000000f7c00520e66b76edd5cd5eb6e00000000001f691e0000000000000000,vaegir_face_older_2],
  ["knight_2_11","Boyar Crahask","Crahask",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_vaeg_cossack_uryadnik, itm_bw_sp_union_culsar_helmet_3, itm_leather_warrior_cap, itm_black_greaves, itm_vaeg_black_cav_boots, itm_gothic_hv_vampire_gauntlets3, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_1,wp(130) | wp_firearm(100),knight_skills_1|knows_riding_3,0x0000000c1d0821d236acd6991b74d69d00000000001e476c0000000000000000,vaegir_face_middle_2],
  ["knight_2_12","Boyar Bracha","Bracha",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_banded_armor, itm_ext_be_ria_infantry17, itm_bw_sp_union_culsar_helmet_2, itm_arming_cap, itm_iron_greaves, itm_vaeg_cossack_boots, itm_gauntlets, itm_vaeg_mosin_carbine, itm_vaeg_rifle_ammo, itm_gothic_hv_vampire_bardiche, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_2,wp(170) | wp_firearm(100),knight_skills_2|knows_riding_4,0x0000000c0f04024b2509d5d53944c6a300000000001d5b320000000000000000,vaegir_face_old_2],
  ["knight_2_13","Boyar Druli","Druli",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_lamellar_armor, itm_vaeg_wg_dragoon_coat, itm_nordic_helmet, itm_steppe_cap, itm_splinted_greaves, itm_vaeg_infantry_boots, itm_bw_sp_blackgod_knight_gauntlets, itm_vaeg_trench_shotgun, itm_vaeg_rifle_ammo, itm_bw_sp_sledgehammer, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_3,wp(190) | wp_firearm(100),knight_skills_3|knows_riding_4,0x0000000c680432d3392230cb926d56ca00000000001da69b0000000000000000,vaegir_face_older_2],
  ["knight_2_14","Boyar Marmun","Marmun",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_general_huntercoat, itm_gothic_hv_vampire_suit1, itm_khergit_guard_helmet, itm_pilgrim_hood, itm_mail_chausses, itm_nomad_boots, itm_bw_sp_throd_gauntlets, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_gothic_hv_witch_sword, itm_gothic_hv_vampire_bardiche3, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_4,wp(220) | wp_firearm(100),knight_skills_4|knows_trainer_6|knows_riding_4,0x0000000c27046000471bd2e93375b52c00000000001dd5220000000000000000,vaegir_face_older_2],
  ["knight_2_15","Boyar Gastya","Gastya",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_surcoat_over_mail, itm_vaeg_cossack_tunic, itm_spiked_helmet, itm_nomad_cap, itm_splinted_leather_greaves, itm_vaeg_serf_puttees, itm_gothic_hv_vampire_gauntlets6, itm_vaeg_red_death_flamer, itm_vaeg_flame_ammo, itm_gothic_hv_vampire_bardiche2, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_5,wp(250) | wp_firearm(100),knight_skills_5|knows_riding_4,0x0000000de50052123b6bb36de5d6eb7400000000001dd72c0000000000000000,vaegir_face_older_2],
  ["knight_2_16","Boyar Harish","Harish",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_mail_with_surcoat, itm_vaeg_wg_veteran_coat, itm_bw_sp_union_young_culsar_helmet_2, itm_inns_pc_mlk_pyro_off4, itm_black_greaves, itm_vaeg_black_cav_boots, itm_gothic_hv_vampire_gauntlets4, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_1,wp(120) | wp_firearm(100),knight_skills_1|knows_riding_3,0x000000085f00000539233512e287391d00000000001db7200000000000000000,vaegir_face_middle_2],
  ["knight_2_17","Boyar Taisa","Taisa",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_haubergeon, itm_nobleman_outfit, itm_khergit_cavalry_helmet, itm_inns_pc_mlk_pyro_off2, itm_iron_greaves, itm_vaeg_cossack_boots, itm_gothic_hv_vampire_gauntlets3, itm_vaeg_mosin_carbine, itm_vaeg_rifle_ammo, itm_gothic_hv_vampire_bardiche, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_2,wp(150) | wp_firearm(100),knight_skills_2|knows_riding_4,0x0000000a070c4387374bd19addd2a4ab00000000001e32cc0000000000000000,vaegir_face_old_2],
  ["knight_2_18","Boyar Valishin","Valishin",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_mail_hauberk, itm_courtly_outfit, itm_bw_sp_union_young_culsar_helmet_1, itm_inns_pc_mlk_hat_scarf_gry, itm_splinted_greaves, itm_vaeg_infantry_boots, itm_gauntlets, itm_vaeg_trench_shotgun, itm_vaeg_rifle_ammo, itm_bw_sp_sledgehammer, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_3,wp(180) | wp_firearm(100),knight_skills_3|knows_riding_4,0x0000000b670012c23d9b6d4a92ada53500000000001cc1180000000000000000,vaegir_face_older_2],
  ["knight_2_19","Boyar Rudin","Rudin",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_huntercoat, itm_ve_lou_general, itm_flat_topped_helmet, itm_inns_pc_mlk_hat_scarf, itm_mail_chausses, itm_nomad_boots, itm_bw_sp_blackgod_knight_gauntlets, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_gothic_hv_witch_sword, itm_gothic_hv_vampire_bardiche3, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_4,wp(210) | wp_firearm(100),knight_skills_4|knows_trainer_4|knows_riding_4,0x0000000e070050853b0a6e4994ae272a00000000001db4e10000000000000000,vaegir_face_older_2],
  ["knight_2_20","Boyar Kumipa","Kumipa",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_bw_sp_ashmaker_robe, itm_bw_sp_ashmaker_gas_mask, itm_fur_hat, itm_splinted_leather_greaves, itm_vaeg_serf_puttees, itm_bw_sp_throd_gauntlets, itm_vaeg_red_death_flamer, itm_vaeg_flame_ammo, itm_gothic_hv_vampire_bardiche2, itm_vaeg_shashka_1881, itm_k2_vaeg_metz_diesel_bike_steed],knight_attrib_5,wp(240) | wp_firearm(100),knight_skills_5|knows_trainer_5|knows_riding_4,0x0000000f800021c63b0a6e4994ae272a00000000001db4e10000000000000000,vaegir_face_older_2],

#khergit civilian clothes: itm_leather_vest, itm_nomad_vest, itm_nomad_robe, itm_lamellar_vest,itm_tribal_warrior_outfit
  ["knight_3_1","Alagur Noyan","Alagur",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_slate_trench, itm_kherg_civ_slate_trench, itm_kherg_baron_hat_blk, itm_kherg_civ_hat_blk, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_hand_gatling, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_1,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(340),knight_skills_1|knows_trainer_3|knows_power_draw_4|knows_riding_3,0x000000043000318b54b246b7094dc39c00000000001d31270000000000000000,khergit_face_middle_2],
  ["knight_3_2","Tonju Noyan","Tonju",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_plaid_trench, itm_kherg_civ_plaid_trench, itm_kherg_baron_hat_brn, itm_kherg_civ_hat_brn, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_2,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(278),knight_skills_2|knows_power_draw_4|knows_riding_3,0x0000000c280461004929b334ad632aa200000000001e05120000000000000000,khergit_face_old_2],
  ["knight_3_3","Belir Noyan","Belir",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_tailcoat_blk, itm_kherg_civ_tailcoat_blk, itm_kherg_baron_hat_grey, itm_kherg_civ_hat_grey, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_3,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(296),knight_skills_3|knows_trainer_5|knows_power_draw_4|knows_riding_3,0x0000000e880062c53b0a6e4994ae272a00000000001db4e10000000000000000,khergit_face_older_2],
  ["knight_3_4","Asugan Noyan","Asugan",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_tailcoat_brn, itm_kherg_civ_tailcoat_brn, itm_kherg_baron_hat_bandit, itm_kherg_civ_hat_bandit, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_winchester_horse, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_4,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(314),knight_skills_4|knows_power_draw_4|knows_riding_3,0x0000000c23085386391b5ac72a96d95c00000000001e37230000000000000000,khergit_face_older_2],
  ["knight_3_5","Brula Noyan","Brula",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_vestcoat_blk, itm_kherg_civ_vestcoat_blk, itm_kherg_baron_undertaker, itm_kherg_civ_undertaker, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_hand_gatling, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_5,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(340),knight_skills_5|knows_power_draw_4|knows_riding_4,0x0000000efe0051ca4b377b4964b6eb6500000000001f696c0000000000000000,khergit_face_older_2],
  ["knight_3_6","Imirza Noyan","Imirza",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_tailcoat_gry, itm_kherg_civ_tailcoat_gry, itm_kherg_baron_campaign_blk, itm_kherg_civ_campaign_blk, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_coach_shotgun, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_1,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(260),knight_skills_1|knows_power_draw_4|knows_riding_3,0x00000006f600418b54b246b7094dc31a00000000001d37270000000000000000,khergit_face_middle_2],
  ["knight_3_7","Urumuda Noyan","Urumuda",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_vestcoat_brn, itm_kherg_civ_vestcoat_brn, itm_kherg_baron_campaign_brn, itm_kherg_civ_campaign_brn, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_2,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(278),knight_skills_2|knows_power_draw_4|knows_riding_3,0x0000000bdd00510a44be2d14d370c65c00000000001ed6df0000000000000000,khergit_face_old_2],
  ["knight_3_8","Kramuk Noyan","Kramuk",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_vestcoat_tan, itm_kherg_civ_vestcoat_tan, itm_kherg_baron_campaign_gry, itm_kherg_civ_campaign_gry, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_winchester_shorty, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_3,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(296),knight_skills_3|knows_power_draw_4|knows_riding_3,0x0000000abc00518b5af4ab4b9c8e596400000000001dc76d0000000000000000,khergit_face_older_2],
  ["knight_3_9","Chaurka Noyan","Chaurka",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_slate_trench, itm_kherg_civ_slate_trench, itm_kherg_baron_hat_blk, itm_kherg_civ_hat_blk, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_hand_gatling, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_4,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(340),knight_skills_4|knows_power_draw_6|knows_riding_4,0x0000000a180441c921a30ea68b54971500000000001e54db0000000000000000,khergit_face_older_2],
  ["knight_3_10","Sebula Noyan","Sebula",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_plaid_trench, itm_kherg_civ_plaid_trench, itm_kherg_baron_hat_brn, itm_kherg_civ_hat_brn, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],knight_attrib_5,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(278),knight_skills_5|knows_trainer_6|knows_power_draw_6|knows_riding_4,0x0000000a3b00418c5b36c686d920a76100000000001c436f0000000000000000,khergit_face_older_2],
  ["knight_3_11","Tulug Noyan","Tulug",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_gunslinger_red, itm_kherg_civ_gunslinger_red, itm_kherg_baron_sombrero_gold, itm_wf_sombrero_c, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_1,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(314),knight_skills_1|knows_power_draw_4|knows_riding_3,0x00000007d100534b44962d14d370c65c00000000001ed6df0000000000000000,khergit_face_middle_2],
  ["knight_3_12","Nasugei Noyan","Nasugei",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_gunslinger_bst, itm_kherg_civ_gunslinger_bst, itm_kherg_baron_sombrero_wht, itm_wf_sombrero_d, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_winchester_horse, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_2,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(332),knight_skills_2|knows_power_draw_4|knows_riding_3,0x0000000bf400610c5b33d3c9258edb6c00000000001eb96d0000000000000000,khergit_face_old_2],
  ["knight_3_13","Urubay Noyan","Urubay",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_gunslinger_wht, itm_kherg_civ_gunslinger_wht, itm_kherg_marshal_black_hat, itm_kherg_t1_straw_hat, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_coach_shotgun, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_3,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(260),knight_skills_3|knows_trainer_3|knows_power_draw_4|knows_riding_3,0x0000000bfd0061c65b6eb33b25d2591d00000000001f58eb0000000000000000,khergit_face_older_2],
  ["knight_3_14","Hugu Noyan","Hugu",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_vaquero_red, itm_kherg_civ_vaquero_red, itm_kherg_marshal_iron_bandana, itm_kherg_t1_brown_hat, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_4,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(278),knight_skills_4|knows_trainer_6|knows_power_draw_4|knows_riding_3,0x0000000b6900514144be2d14d370c65c00000000001ed6df0000000000000000,khergit_face_older_2],
  ["knight_3_15","Tansugai Noyan","Tansugai",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_marshal_black_coat, itm_wf_sheriff_jacket_a, itm_kherg_marshal_cowboy_mask, itm_kherg_t1_small_sombrero, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_5,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(296),knight_skills_5|knows_trainer_4|knows_power_draw_4|knows_riding_4,0x0000000c360c524b6454465b59b9d93500000000001ea4860000000000000000,khergit_face_older_2],
  ["knight_3_16","Tirida Noyan","Tirida",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_marshal_armored_coat, itm_wf_waistcoat_a, itm_kherg_outlaw_sombrero_blk, itm_wf_hat_a, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_winchester_horse, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_1,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(314),knight_skills_1|knows_power_draw_4|knows_riding_3,0x0000000c350c418438ab85b75c61b8d300000000001d21530000000000000000,khergit_face_middle_2],
  ["knight_3_17","Ulusamai Noyan","Ulusamai",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_marshal_iron_poncho, itm_wf_waistcoat_ab, itm_kherg_outlaw_sombrero_wht, itm_wf_hat_d, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_2,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(332),knight_skills_2|knows_power_draw_4|knows_riding_3,0x0000000c3c0821c647264ab6e68dc4d500000000001e42590000000000000000,khergit_face_old_2],
  ["knight_3_18","Karaban Noyan","Karaban",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_marshal_duster_blk, itm_wf_waistcoat_b, itm_kherg_outlaw_sombrero_mask, itm_wf_hat_banded, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_coach_shotgun, itm_kherg_golden_dual_revolvers, itm_kherg_cartridges_ammo, itm_kherg_eaglehead_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_3,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(260),knight_skills_3|knows_trainer_4|knows_power_draw_4|knows_riding_3,0x0000000c0810500347ae7acd0d3ad74a00000000001e289a0000000000000000,khergit_face_older_2],
  ["knight_3_19","Akadan Noyan","Akadan",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_marshal, itm_wf_waistcoat_bb, itm_kherg_baron_tophat_wht, itm_kherg_civ_tophat_wht, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_lord_colt_carbine, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_4,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(278),knight_skills_4|knows_trainer_5|knows_power_draw_4|knows_riding_3,0x0000000c1500510528f50d52d20b152300000000001d66db0000000000000000,khergit_face_older_2],
  ["knight_3_20","Dundush Noyan","Dundush",tf_hero|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_gunslinger_blk, itm_wf_waistcoat_cb, itm_kherg_baron_tophat_blk, itm_kherg_civ_tophat_blk, itm_kherg_outlaw_boots, itm_kherg_prospector_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_hand_gatling, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_clockwork_skel_steed_t3],knight_attrib_5,wp_one_handed(230) | wp_two_handed(180) | wp_polearm(160) | wp_archery(60) | wp_crossbow(60) | wp_throwing(140) | wp_firearm(340),knight_skills_5|knows_power_draw_4|knows_riding_4,0x0000000f7800620d66b76edd5cd5eb6e00000000001f691e0000000000000000,khergit_face_older_2],

  ["knight_4_1","Jarl Aedin","Aedin",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_wh_skaab_diver_suit, itm_k4_npc_civ_slate_captain_coat, itm_k4_wh_hazard_helmet, itm_k4_npc_civ_tricorne_a, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_diving_gloves, itm_k4_wh_anchor_greataxe, itm_k4_wh_black_boiler_shield, itm_k4_wh_abyssal_axe],knight_attrib_1,wp_one_handed(250) | wp_two_handed(270) | wp_polearm(220) | wp_throwing(190),knight_skills_1,0x0000000c13002254340eb1d91159392d00000000001eb75a0000000000000000,nord_face_middle_2],
  ["knight_4_2","Jarl Irya","Irya",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_wh_abyssal_guardian_mail, itm_k4_npc_civ_navy_captain_coat, itm_inns_pc_mlk_div_helm_div, itm_k4_npc_civ_tricorne_b, itm_k4_npc_ironclad_waders, itm_k4_wh_wader_boots_russet, itm_k4_wh_diving_gloves, itm_k4_wh_icebreaker_pick_2h, itm_k4_wh_cthulhu_shield, itm_k4_wh_whaler_butcher_cleaver],knight_attrib_2,wp_one_handed(245) | wp_two_handed(265) | wp_polearm(220) | wp_throwing(180),knight_skills_2|knows_trainer_3,0x0000000c1610218368e29744e9a5985b00000000001db2a10000000000000000,nord_face_old_2],
  ["knight_4_3","Jarl Olaf","Olaf",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_4,
   [itm_k4_npc_navy_captain_coat, itm_k4_npc_civ_baron_frock_coat, itm_k4_wh_diving_helmet, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_diving_gloves, itm_k4_wh_anchor_greataxe, itm_lab_harpoon_throwing, itm_k4_wh_abyssal_axe],knight_attrib_3,wp_one_handed(255) | wp_two_handed(275) | wp_polearm(230) | wp_throwing(220),knight_skills_3,0x0000000c03040289245a314b744b30a400000000001eb2a90000000000000000,nord_face_older_2],
  ["knight_4_4","Jarl Reamald","Reamald",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_npc_slate_captain_coat, itm_k4_npc_civ_mahogany_captain_coat, itm_k4_wh_hazard_helmet, itm_k4_npc_civ_tricorne_a, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_dark, itm_k4_wh_diving_gloves, itm_k4_wh_black_boiler_shield, itm_k4_wh_boarding_pick_1h, itm_gothic_hv_vampire_bardiche_dg],knight_attrib_4,wp_one_handed(240) | wp_two_handed(255) | wp_polearm(235),knight_skills_4,0x0000000c3f1001ca3d6955b26a8939a300000000001e39b60000000000000000,nord_face_older_2],
  ["knight_4_5","Jarl Turya","Turya",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_npc_mahogany_captain_coat, itm_k4_npc_civ_black_admiral_coat, itm_inns_pc_mlk_div_helm_div, itm_k4_npc_civ_tricorne_b, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_russet, itm_k4_wh_diving_gloves, itm_k4_wh_iron_bulwark_shield, itm_k4_wh_abyssal_axe, itm_lab_harpoon_throwing],knight_attrib_5,wp_one_handed(245) | wp_two_handed(245) | wp_throwing(210),knight_skills_5,0x0000000ff508330546dc4a59422d450c00000000001e51340000000000000000,nord_face_older_2],
  ["knight_4_6","Jarl Gundur","Gundur",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_npc_baron_frock_coat, itm_k4_npc_civ_slate_captain_coat, itm_inns_pc_mlk_div_helm_div, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_diving_gloves, itm_k4_wh_cthulhu_shield, itm_k4_wh_whaler_butcher_cleaver, itm_k4_wh_icebreaker_pick_2h],knight_attrib_1,wp_one_handed(250) | wp_two_handed(265) | wp_polearm(220),knight_skills_1,0x00000005b00011813d9b6d4a92ada53500000000001cc1180000000000000000,nord_face_middle_2],
  ["knight_4_7","Jarl Harald","Harald",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_4,
   [itm_bw_sp_union_uniform_guard, itm_k4_npc_civ_baron_frock_coat, itm_k4_wh_hazard_helmet, itm_k4_npc_civ_tricorne_a, itm_k4_npc_ironclad_waders, itm_k4_wh_wader_boots_dark, itm_k4_wh_diving_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_abyssal_axe],knight_attrib_2,wp_one_handed(240) | wp_two_handed(230) | wp_crossbow(265),knight_skills_2|knows_trainer_4,0x00000006690002873d9b6d4a92ada53500000000001cc1180000000000000000,nord_face_old_2],
  ["knight_4_8","Jarl Knudarr","Knudarr",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_4,
   [itm_bw_sp_union_uniform_raider, itm_k4_npc_civ_navy_captain_coat, itm_k4_npc_depth_captain_hat, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_heavy_deck_boots, itm_k4_wh_mariner_boots_indigo, itm_inns_pc_corsair_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_whaler_butcher_cleaver],knight_attrib_3,wp_one_handed(235) | wp_two_handed(220) | wp_crossbow(265),knight_skills_3,0x0000000f830051c53b026e4994ae272a00000000001db4e10000000000000000,nord_face_older_2],
  ["knight_4_9","Jarl Haeda","Haeda",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_4,
   [itm_bw_sp_union_uniform_rifleman, itm_k4_npc_civ_slate_captain_coat, itm_k4_npc_tricorne_a, itm_k4_npc_civ_tricorne_a, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_russet, itm_inns_pc_corsair_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_boarding_pick_1h],knight_attrib_4,wp_one_handed(230) | wp_two_handed(215) | wp_crossbow(260),knight_skills_4|knows_trainer_5|knows_power_draw_4,0x00000000080c54c1345bd21349b1b67300000000001c90c80000000000000000,nord_face_older_2],
  ["knight_4_10","Jarl Turegor","Turegor",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_wh_dagon_cultist_robe, itm_k4_npc_civ_mahogany_captain_coat, itm_k4_npc_tricorne_b, itm_k4_npc_civ_tricorne_b, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_dark, itm_inns_pc_corsair_gloves, itm_k4_wh_deck_arbalest, itm_k4_wh_light_harpoon_bolts, itm_k4_wh_hull_plank_shield, itm_k4_wh_abyssal_axe],knight_attrib_5,wp_one_handed(240) | wp_two_handed(220) | wp_crossbow(255),knight_skills_5|knows_trainer_6,0x000000084b0002063d9b6d4a92ada53500000000001cc1180000000000000000,nord_face_older_2],
  ["knight_4_11","Jarl Logarson","Logarson",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_4,
   [itm_inns_be_pru_torso_infantry9, itm_k4_npc_civ_baron_frock_coat, itm_k4_npc_depth_captain_hat, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_inns_pc_corsair_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_whaler_butcher_cleaver],knight_attrib_1,wp_one_handed(235) | wp_two_handed(220) | wp_crossbow(260),knight_skills_1,0x000000002d100005471d4ae69ccacb1d00000000001dca550000000000000000,nord_face_middle_2],
  ["knight_4_12","Jarl Aeric","Aeric",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_inns_pc_mlk_leather_uniform_br, itm_k4_npc_civ_black_admiral_coat, itm_k4_npc_tricorne_a, itm_k4_npc_civ_tricorne_a, itm_k4_npc_ironclad_waders, itm_k4_wh_wader_boots_dark, itm_inns_pc_corsair_gloves, itm_k4_wh_light_speargun, itm_k4_wh_light_harpoon_bolts, itm_k4_wh_black_boiler_shield, itm_k4_wh_boarding_pick_1h],knight_attrib_2,wp_one_handed(245) | wp_two_handed(225) | wp_crossbow(255),knight_skills_2,0x0000000b9500020824936cc51cb5bb2500000000001dd4d80000000000000000,nord_face_old_2],
  ["knight_4_13","Jarl Faarn","Faarn",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_armour33, itm_k4_npc_civ_navy_captain_coat, itm_k4_npc_tricorne_b, itm_k4_npc_civ_tricorne_b, itm_k4_npc_heavy_deck_boots, itm_k4_wh_mariner_boots_indigo, itm_inns_pc_corsair_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_abyssal_axe],knight_attrib_3,wp_one_handed(240) | wp_two_handed(220) | wp_crossbow(265),knight_skills_3|knows_trainer_3,0x0000000a300012c439233512e287391d00000000001db7200000000000000000,nord_face_older_2],
  ["knight_4_14","Jarl Bulba","Bulba",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_empire_armour_pistolier3, itm_k4_npc_civ_mahogany_captain_coat, itm_inns_pc_mlk_gasmask_adv, itm_k4_npc_civ_tricorne_a, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_russet, itm_inns_pc_corsair_gloves, itm_k4_wh_deck_arbalest, itm_k4_wh_light_harpoon_bolts, itm_k4_wh_iron_bulwark_shield, itm_k4_wh_whaler_butcher_cleaver],knight_attrib_4,wp_one_handed(235) | wp_two_handed(215) | wp_crossbow(250),knight_skills_4,0x0000000c0700414f2cb6aa36ea50a69d00000000001dc55c0000000000000000,nord_face_older_2],
  ["knight_4_15","Jarl Rayeck","Rayeck",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_armour39, itm_k4_npc_civ_slate_captain_coat, itm_k4_npc_tricorne_b, itm_k4_npc_civ_tricorne_b, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_dark, itm_inns_pc_corsair_gloves, itm_k4_wh_light_speargun, itm_k4_wh_light_harpoon_bolts, itm_inns_pc_cb_knight_shield, itm_k4_wh_boarding_pick_1h],knight_attrib_5,wp_one_handed(235) | wp_two_handed(215) | wp_crossbow(250),knight_skills_5|knows_trainer_6,0x0000000d920801831715d1aa9221372300000000001ec6630000000000000000,nord_face_older_2],
  ["knight_4_16","Jarl Dirigun","Dirigun",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_plate_armour_black, itm_k4_wh_dagon_cultist_robe, itm_k4_npc_dagon_crown_helm, itm_k4_npc_civ_tricorne_b, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_diving_gloves, itm_k4_wh_cthulhu_shield, itm_inns_pc_cb_knight_trident_melee, itm_k4_wh_abyssal_axe],knight_attrib_1,wp_one_handed(260) | wp_two_handed(255) | wp_polearm(275),knight_skills_1,0x000000099700124239233512e287391d00000000001db7200000000000000000,nord_face_middle_2],
  ["knight_4_17","Jarl Marayirr","Marayirr",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_armour31, itm_k4_wh_dagon_cultist_robe_b, itm_k4_npc_dagon_crown_helm, itm_k4_npc_civ_tricorne_a, itm_k4_npc_ironclad_waders, itm_k4_wh_wader_boots_dark, itm_k4_wh_diving_gloves, itm_k4_wh_cthulhu_shield, itm_k4_wh_abyssal_axe, itm_lab_harpoon_throwing],knight_attrib_2,wp_one_handed(255) | wp_two_handed(245) | wp_throwing(235),knight_skills_2|knows_trainer_4,0x0000000c2f0442036d232a2324b5b81400000000001e55630000000000000000,nord_face_old_2],
  ["knight_4_18","Jarl Gearth","Gearth",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_armour32, itm_k4_wh_dagon_cultist_robe, itm_k4_wh_abyssal_helm_b, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_k4_wh_diving_gloves, itm_k4_wh_anchor_greataxe, itm_inns_pc_cb_paladin_shield, itm_k4_wh_abyssal_axe],knight_attrib_3,wp_one_handed(255) | wp_two_handed(270) | wp_polearm(235),knight_skills_3,0x0000000c0d00118866e22e3d9735a72600000000001eacad0000000000000000,nord_face_older_2],
  ["knight_4_19","Jarl Surdun","Surdun",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_armour37, itm_k4_wh_dagon_cultist_robe_b, itm_k4_wh_abyssal_helm_a, itm_k4_npc_civ_tricorne_b, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_russet, itm_k4_wh_diving_gloves, itm_k4_wh_cthulhu_shield, itm_inns_pc_cb_knight_trident_melee, itm_lab_harpoon_throwing],knight_attrib_4,wp_one_handed(245) | wp_polearm(265) | wp_throwing(225),knight_skills_4|knows_trainer_5,0x0000000c0308225124e26d4a6295965a00000000001d23e40000000000000000,nord_face_older_2],
  ["knight_4_20","Jarl Gerlad","Gerlad",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_gothic_hv_vampire_armour38, itm_k4_npc_civ_baron_frock_coat, itm_k4_wh_nautilus_helm, itm_k4_npc_civ_tricorne_a, itm_k4_npc_heavy_deck_boots, itm_k4_wh_wader_boots_dark, itm_k4_wh_diving_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_black_boiler_shield, itm_k4_wh_abyssal_axe],knight_attrib_5,wp_one_handed(245) | wp_two_handed(235) | wp_crossbow(255),knight_skills_5,0x0000000f630052813b6bb36de5d6eb7400000000001dd72c0000000000000000,nord_face_older_2],

  ["knight_5_1","Count Matheas","Matheas",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_entenaii_sun_armour, itm_inns_pc_mlk_pyro_aristocracy, itm_bw_sp_republican_doge_helmet, itm_ve_baf_hat6, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_entenaii_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_28|agi_15|int_14|cha_16|level(36),wp_one_handed(235) | wp_two_handed(255) | wp_polearm(280) | wp_firearm(245),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000a1b0c00483adcbaa5ac9a34a200000000001ca2d40000000000000000,rhodok_face_middle_2],
  ["knight_5_2","Count Gutlans","Gutlans",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_republican_armour_doge, itm_inns_pc_mlk_trench_br, itm_bw_sp_vitzland_kaiser_salet, itm_ve_ria_hat5, itm_mail_boots, itm_leather_boots, itm_bw_sp_republican_gloves, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_swad_baton_shock, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_acoustic_grenade],str_28|agi_15|int_14|cha_16|level(36),wp_one_handed(235) | wp_two_handed(250) | wp_polearm(275) | wp_firearm(240),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c390c659229136db45a75251300000000001f16930000000000000000,rhodok_face_old_2],
  ["knight_5_3","Count Laruqen","Laruqen",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_vitzland_armour_kaiser, itm_inns_pc_mlk_leather_uniform_re, itm_bw_sp_union_tzar_helmet, itm_ve_civilian_hat1, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_vitzland_gauntlets, itm_swad_pistol_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_28|agi_15|int_14|cha_16|level(36),wp_one_handed(230) | wp_two_handed(250) | wp_polearm(275) | wp_firearm(235),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_6|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c2f10415108b1aacba27558d300000000001d329c0000000000000000,rhodok_face_older_2],
  ["knight_5_4","Count Raichs","Raichs",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_union_armour_tzar, itm_inns_pc_mlk_trench, itm_bw_sp_republican_mastri_helmet, itm_ve_civilian_hat2, itm_mail_boots, itm_leather_boots, itm_bw_sp_union_gauntlets, itm_swad_rifle_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_28|agi_15|int_14|cha_16|level(36),wp_one_handed(230) | wp_two_handed(245) | wp_polearm(270) | wp_firearm(235),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c3c005110345c59d56975ba1200000000001e24e40000000000000000,rhodok_face_older_2],
  ["knight_5_5","Count Reland","Reland",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_dominion_armour_governer_general, itm_bw_sp_union_uniform_marine, itm_bw_sp_republican_notte_helmet, itm_ve_civilian_hat3, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_dominion_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_28|agi_15|int_14|cha_16|level(36),wp_one_handed(225) | wp_two_handed(245) | wp_polearm(270) | wp_firearm(230),knows_ironflesh_7|knows_power_strike_7|knows_shield_5|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c060400c454826e471092299a00000000001d952d0000000000000000,rhodok_face_older_2],
  ["knight_5_6","Count Tarchias","Tarchias",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_republican_armour_officer, itm_bw_sp_union_uniform_sniper, itm_bw_sp_republican_noble_helmet_2, itm_ve_civilian_hat3b, itm_mail_boots, itm_leather_boots, itm_bw_sp_republican_gloves_2, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_swad_baton_shock, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_28|agi_15|int_14|cha_16|level(34),wp_one_handed(225) | wp_two_handed(245) | wp_polearm(265) | wp_firearm(230),knows_ironflesh_7|knows_power_strike_7|knows_shield_5|knows_athletics_4|knows_pathfinding_6|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x000000001100000648d24d36cd964b1d00000000001e2dac0000000000000000,rhodok_face_middle_2],
  ["knight_5_7","Count Gharmall","Gharmall",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_vitzland_armour_officer, itm_bw_sp_union_uniform_cavalry, itm_bw_sp_republican_noble_helmet, itm_ve_civilian_hat4, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_servo_cav_gauntlets, itm_swad_pistol_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_28|agi_15|int_14|cha_16|level(34),wp_one_handed(225) | wp_two_handed(245) | wp_polearm(265) | wp_firearm(230),knows_ironflesh_7|knows_power_strike_7|knows_shield_5|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c3a0455c443d46e4c8b91291a00000000001ca51b0000000000000000,rhodok_face_old_2],
  ["knight_5_8","Count Talbar","Talbar",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_union_armour_officer, itm_inns_pc_mlk_pyro_suit_male, itm_bw_sp_entenaii_helmet_lord_full, itm_ve_civilian_hat4b, itm_mail_boots, itm_leather_boots, itm_bw_sp_union_demi_gauntlets, itm_swad_rifle_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_24|agi_15|int_14|cha_16|level(34),wp_one_handed(230) | wp_polearm(205) | wp_crossbow(280) | wp_firearm(100),knows_ironflesh_6|knows_power_strike_6|knows_shield_5|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c2c0844d42914d19b2369b4ea00000000001e331b0000000000000000,rhodok_face_older_2],
  ["knight_5_9","Count Rimusk","Rimusk",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_vitzland_armour_cavalry, itm_inns_pc_mlk_coat, itm_bw_sp_entenaii_helmet_lord, itm_ve_civilian_hat4c, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_gothic_hv_vampire_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_24|agi_15|int_14|cha_16|level(34),wp_one_handed(225) | wp_polearm(200) | wp_firearm(275),knows_ironflesh_6|knows_power_strike_6|knows_shield_5|knows_athletics_5|knows_pathfinding_6|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x00000000420430c32331b5551c4724a100000000001e39a40000000000000000,rhodok_face_older_2],
  ["knight_5_10","Count Falsevor","Falsevor",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_republican_armour, itm_gothic_hv_vampire_suit, itm_bw_sp_entenaii_helmet_lord_gas, itm_ve_civilian_hat4d, itm_mail_boots, itm_leather_boots, itm_gothic_hv_vampire_gauntlets2, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_swad_baton_shock, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_24|agi_15|int_14|cha_16|level(34),wp_one_handed(225) | wp_polearm(200) | wp_crossbow(275) | wp_firearm(100),knows_ironflesh_6|knows_power_strike_6|knows_shield_5|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x00000008e20011063d9b6d4a92ada53500000000001cc1180000000000000000,rhodok_face_older_2],
  ["knight_5_11","Count Etrosq","Etrosq",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_union_armour_brotherhood, itm_inns_pc_mlk_leather_uniform, itm_bw_sp_entenaii_helmet_4, itm_inns_be_civilian_hat1, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_entenaii_gauntlets, itm_swad_pistol_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_24|agi_15|int_14|cha_16|level(34),wp_one_handed(225) | wp_polearm(200) | wp_firearm(270),knows_ironflesh_6|knows_power_strike_6|knows_shield_5|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c170c14874752adb6eb3228d500000000001c955c0000000000000000,rhodok_face_middle_2],
  ["knight_5_12","Count Kurnias","Kurnias",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_entenaii_armour, itm_bw_sp_entenaii_uniform_officer, itm_bw_sp_entenaii_helmet_5, itm_inns_be_civilian_hat2, itm_mail_boots, itm_leather_boots, itm_bw_sp_republican_gloves, itm_swad_rifle_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_24|agi_15|int_14|cha_16|level(34),wp_one_handed(220) | wp_polearm(195) | wp_crossbow(270) | wp_firearm(100),knows_ironflesh_6|knows_power_strike_6|knows_shield_5|knows_athletics_4|knows_pathfinding_6|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c080c13d056ec8da85e3126ed00000000001d4ce60000000000000000,rhodok_face_old_2],
  ["knight_5_13","Count Tellrog","Tellrog",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_bw_sp_vitzland_armour, itm_bw_sp_entenaii_uniform_officer_2, itm_bw_sp_union_helmet_brotherhood, itm_inns_be_civilian_hat3, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_vitzland_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_24|agi_15|int_14|cha_16|level(32),wp_one_handed(220) | wp_polearm(195) | wp_firearm(270),knows_ironflesh_6|knows_power_strike_6|knows_shield_5|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000cbf10100562a4954ae731588a00000000001d6b530000000000000000,rhodok_face_older_2],
  ["knight_5_14","Count Tribidan","Tribidan",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_bw_sp_union_armour, itm_bw_sp_union_uniform_officer, itm_bw_sp_union_veteran_culsar_helmet_1, itm_inns_be_civilian_hat4, itm_mail_boots, itm_leather_boots, itm_bw_sp_union_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_swad_baton_shock, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(250) | wp_two_handed(235) | wp_polearm(285) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c330805823baa77556c4e331a00000000001cb9110000000000000000,rhodok_face_older_2],
  ["knight_5_15","Count Gerluchs","Gerluchs",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_bw_sp_dominion_armour, itm_bw_sp_union_uniform_sergeant, itm_bw_sp_vitzland_helmet_landansquet_3, itm_court_hat, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_dominion_gauntlets, itm_swad_pistol_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(245) | wp_two_handed(240) | wp_polearm(280) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_6|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000d51000106370c4d4732b536de00000000001db9280000000000000000,rhodok_face_older_2],
  ["knight_5_16","Count Fudreim","Fudreim",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_bw_sp_union_uniform_cavalry_vet_cuirass, itm_bw_sp_union_uniform_yeoman, itm_bw_sp_vitzland_salet_ubersto, itm_ve_baf_hat1, itm_mail_boots, itm_leather_boots, itm_bw_sp_republican_gloves_2, itm_swad_rifle_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(245) | wp_two_handed(230) | wp_polearm(280) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c06046151435b5122a37756a400000000001c46e50000000000000000,rhodok_face_middle_2],
  ["knight_5_17","Count Nealcha","Nealcha",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_bw_sp_union_uniform_cavalry_cuirass, itm_bw_sp_union_uniform_light_infantry, itm_bw_sp_dominion_castle_guard_helmet, itm_felt_hat, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_bw_sp_servo_cav_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(240) | wp_two_handed(235) | wp_polearm(275) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000c081001d3465c89a6a452356300000000001cda550000000000000000,rhodok_face_old_2],
  ["knight_5_18","Count Fraichin","Fraichin",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_swad_armature_cuirass, itm_inns_pc_mlk_coat_gr, itm_bw_sp_dominion_officer_helmet_gasmask, itm_bw_sp_upgrade_sand_goggle, itm_mail_boots, itm_leather_boots, itm_bw_sp_union_demi_gauntlets, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_swad_baton_shock, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(240) | wp_two_handed(230) | wp_polearm(275) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_4|knows_pathfinding_6|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000a3d0c13c3452aa967276dc95c00000000001dad350000000000000000,rhodok_face_older_2],
  ["knight_5_19","Count Trimbau","Trimbau",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_swad_fusilier_greatcoat, itm_bw_sp_union_uniform_regular, itm_gothic_hv_vampire_lord_helm_black, itm_inns_bw_upgrade_goggle, itm_mail_boots, itm_gothic_hv_vampire_shoes, itm_gothic_hv_vampire_gauntlets, itm_swad_pistol_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_blue_tesla_rifle],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(235) | wp_two_handed(225) | wp_polearm(270) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_5|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x0000000038043194092ab4b2d9adb44c00000000001e072c0000000000000000,rhodok_face_older_2],
  ["knight_5_20","Count Reichsin","Reichsin",tf_hero|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_shield|tf_guarantee_ranged,0,reserved,fac_kingdom_5,
   [itm_swad_collegium_greatcoat, itm_ve_srb_infantry3, itm_bw_sp_entenaii_helmet_3_gas, itm_ve_civilian_hat2, itm_mail_boots, itm_leather_boots, itm_gothic_hv_vampire_gauntlets2, itm_swad_rifle_plasma, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles],str_27|agi_15|int_14|cha_16|level(32),wp_one_handed(235) | wp_two_handed(230) | wp_polearm(270) | wp_firearm(100),knows_ironflesh_7|knows_power_strike_7|knows_shield_6|knows_athletics_4|knows_pathfinding_5|knows_leadership_6|knows_tactics_5|knows_weapon_master_5,0x000000003600420515a865b45c64d64c00000000001d544b0000000000000000,rhodok_face_older_2],
  ["knight_6_1", "Echidna, Mother of All Monsters", "knight 6 1", tf_female|tf_hero, 0, 0, fac_kingdom_6, [itm_monsterbody, itm_monstertail, itm_monsterhelm, itm_monstertalon, itm_monstertalon_dual], str_15|agi_14|int_8|cha_16|level(22), wpex(130, 134, 131, 149,133,149), knows_leadership_3|knows_prisoner_management_1|knows_tactics_2|knows_trainer_3|knows_riding_3|knows_athletics_1|knows_power_strike_3|knows_ironflesh_2, 0xa1b0c00483adcbaa5ac9a34a200000000001ca2d40000000000000000, 0x1000000000000000000000000001c00000000000000000000],
  ["knight_6_2", "Cronus, Old King of the Titans", "knight 6 2", tf_hero, 0, 0, fac_kingdom_6, [itm_mancatcher, itm_necroarmor7, itm_necroarmor7, itm_necrogreaves7, itm_necrogreaves7, itm_golemhead, itm_necrogauntlets7, itm_vampire_sword, itm_necroshield7], str_16|agi_16|int_10|cha_18|level(26), wpex(176, 185, 175, 185,162,161), knows_leadership_5|knows_prisoner_management_2|knows_tactics_3|knows_trainer_4|knows_riding_4|knows_athletics_2|knows_power_strike_4|knows_ironflesh_3, 0xc390c659229136db45a75251300000000001f16930000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_3", "Ascalaphus, Orchard Master of Hades", "knight 6 3", tf_hero, 0, 0, fac_kingdom_6, [itm_necroarmor7, itm_necroarmor7, itm_necrogreaves7, itm_necrogreaves7, itm_bloodenginehead, itm_necrogauntlets7, itm_bloodcannon, itm_bloodcannonballs, itm_necroshield7], str_18|agi_17|int_12|cha_20|level(30), wpex(196, 190, 215, 201,208,213), knows_leadership_6|knows_prisoner_management_2|knows_tactics_4|knows_riding_5|knows_athletics_3|knows_power_strike_5|knows_ironflesh_4, 0xc2f10415108b1aacba27558d300000000001d329c0000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_4", "Erebus, God of Darkness", "knight 6 4", tf_hero, 0, 0, fac_kingdom_6, [itm_swbody, itm_swbody, itm_swfeet, itm_swfeet, itm_lichhelm, itm_swhands, itm_swhalberd], str_19|agi_19|int_13|cha_22|level(35), wpex(227, 251, 247, 235,224,229), knows_leadership_7|knows_prisoner_management_3|knows_tactics_5|knows_riding_6|knows_athletics_4|knows_power_strike_6|knows_ironflesh_5, 0xc3c005110345c59d56975ba1200000000001e24e40000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_5", "Nyx, Goddess of Night", "knight 6 5", tf_female|tf_hero, 0, 0, fac_kingdom_6, [itm_shadowhorse, itm_necroarmor6, itm_necroarmor6, itm_necrogreaves6, itm_necrogreaves6, itm_shadowhead, itm_necrogauntlets6, itm_usurper, itm_necroshield6], str_20|agi_20|int_15|cha_25|level(41), wpex(276, 279, 271, 278,257,277), knows_leadership_9|knows_prisoner_management_3|knows_tactics_6|knows_riding_7|knows_athletics_5|knows_power_strike_7|knows_ironflesh_6, 0xc060400c454826e471092299a00000000001d952d0000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_6", "Empusa, Devourer", "knight 6 6", tf_female|tf_hero, 0, 0, fac_kingdom_6, [itm_demonbody, itm_demonbody, itm_demonfeet, itm_demonfeet, itm_demonhands, itm_demonclaw, itm_demonclaw_dual], str_15|agi_14|int_8|cha_16|level(22), wpex(152, 139, 140, 140,142,133), knows_leadership_3|knows_prisoner_management_1|knows_tactics_2|knows_riding_3|knows_athletics_1|knows_power_strike_3|knows_ironflesh_2, 0x19200100136db63b6db7fffff00000000001db6db0000000000000000, 0x0],
  ["knight_6_7", "Pyriphlegethon, God of the River of Fire", "knight 6 7", tf_hero, 0, 0, fac_kingdom_6, [itm_tormented, itm_necroarmor5, itm_necroarmor5, itm_necrogreaves5, itm_necrogreaves5, itm_destroyerhead, itm_necrogauntlets5, itm_tongueflayer], str_16|agi_16|int_10|cha_18|level(26), wpex(168, 178, 185, 164,161,173), knows_leadership_5|knows_prisoner_management_2|knows_tactics_3|knows_riding_4|knows_athletics_2|knows_power_strike_4|knows_ironflesh_3, 0xc3a0455c443d46e4c8b91291a00000000001ca51b0000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_8", "Euronymous, Flayer", "knight 6 8", tf_hero, 0, 0, fac_kingdom_6, [itm_necroarmor4, itm_necroarmor4, itm_necrogreaves4, itm_necrogreaves4, itm_ghastheadpreserved, itm_necrogauntlets4, itm_meatcleaver], str_18|agi_17|int_12|cha_20|level(30), wpex(209, 218, 198, 195,192,200), knows_leadership_6|knows_prisoner_management_2|knows_tactics_4|knows_trainer_3|knows_riding_5|knows_athletics_3|knows_power_strike_5|knows_ironflesh_4, 0xc2c0844d42914d19b2369b4ea00000000001e331b0000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_9", "Cocytus, God of the River of Tears", "knight 6 9", tf_hero, 0, 0, fac_kingdom_6, [itm_preservedhorse, itm_necroarmor4, itm_necroarmor4, itm_necrogreaves4, itm_necrogreaves4, itm_preservedhead, itm_necrogauntlets4, itm_sickle, itm_hunting_bow, itm_arrows], str_19|agi_19|int_13|cha_22|level(35), wpex(240, 233, 233, 245,249,244), knows_leadership_7|knows_prisoner_management_3|knows_tactics_5|knows_trainer_6|knows_riding_6|knows_athletics_4|knows_power_strike_6|knows_ironflesh_5, 0xc130461054af448eb19cd40e400000000001d488a0000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_10", "Thanatus, Beheader", "knight 6 0", tf_hero, 0, 0, fac_kingdom_6, [itm_putridhorse, itm_necroarmor3, itm_necroarmor3, itm_necrogreaves3, itm_necrogreaves3, itm_ghastheadputrid, itm_necrogauntlets3, itm_scythe2], str_20|agi_20|int_15|cha_25|level(41), wpex(264, 280, 266, 272,251,276), knows_leadership_9|knows_prisoner_management_3|knows_tactics_6|knows_trainer_4|knows_riding_7|knows_athletics_5|knows_power_strike_7|knows_ironflesh_6, 0x8e20011063d9b6d4a92ada53500000000001cc1180000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_11", "Acheron, God of the River of Pain", "knight 6 1", tf_hero, 0, 0, fac_kingdom_6, [itm_necroarmor3, itm_necroarmor3, itm_necrogreaves3, itm_necrogreaves3, itm_putridhead, itm_necrogauntlets3, itm_pitchfork2, itm_throwing_knives], str_15|agi_14|int_8|cha_16|level(22), wpex(148, 144, 145, 137,139,146), knows_leadership_3|knows_prisoner_management_1|knows_tactics_2|knows_riding_3|knows_athletics_1|knows_power_strike_3|knows_ironflesh_2, 0xc170c14874752adb6eb3228d500000000001c955c0000000000000000, 0x7c00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_12", "Epiales, Tormentor", "knight 6 2", tf_hero, 0, 0, fac_kingdom_6, [itm_necroarmor2, itm_necroarmor2, itm_necrogreaves2, itm_necrogreaves2, itm_ghastheadburned, itm_necrogauntlets2, itm_shovel2], str_16|agi_16|int_10|cha_18|level(26), wpex(166, 161, 165, 176,170,185), knows_leadership_5|knows_prisoner_management_2|knows_tactics_3|knows_trainer_5|knows_riding_4|knows_athletics_2|knows_power_strike_4|knows_ironflesh_3, 0xc080c13d056ec8da85e3126ed00000000001d4ce60000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_13", "Melinoe, Whisperer", "knight 6 3", tf_female|tf_hero, 0, 0, fac_kingdom_6, [itm_necroarmor2, itm_necroarmor2, itm_necrogreaves2, itm_necrogreaves2, itm_mummerpaintf, itm_necrogauntlets2, itm_quarter_staff, itm_stones], str_18|agi_17|int_12|cha_20|level(30), wpex(193, 209, 197, 200,213,214), knows_leadership_6|knows_prisoner_management_2|knows_tactics_4|knows_riding_5|knows_athletics_3|knows_power_strike_5|knows_ironflesh_4, 0xcbf10100562a4954ae731588a00000000001d6b530000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_14", "Rhadamanthys, Judge of the Undead", "knight 6 4", tf_hero, 0, 0, fac_kingdom_6, [itm_necrohorse, itm_necroarmor, itm_necroarmor, itm_necrogreaves, itm_necrogreaves, itm_necrohelm, itm_necrogauntlets, itm_fracture, itm_necroshield], str_19|agi_19|int_13|cha_22|level(35), wpex(239, 226, 237, 232,234,241), knows_leadership_7|knows_prisoner_management_3|knows_tactics_5|knows_riding_6|knows_athletics_4|knows_power_strike_6|knows_ironflesh_5, 0xc330805823baa77556c4e331a00000000001cb9110000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_15", "Minos, Judge of the Undead", "knight 6 5", tf_hero, 0, 0, fac_kingdom_6, [itm_necrohorse, itm_necroarmor, itm_necroarmor, itm_necrogreaves, itm_necrogreaves, itm_necrohelm, itm_necrogauntlets, itm_fracture, itm_necroshield], str_20|agi_20|int_15|cha_25|level(41), wpex(281, 261, 275, 271,277,283), knows_leadership_9|knows_prisoner_management_3|knows_tactics_6|knows_riding_7|knows_athletics_5|knows_power_strike_7|knows_ironflesh_6, 0xd51000106370c4d4732b536de00000000001db9280000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_16", "Aeacus, Judge of the Undead", "knight 6 6", tf_hero, 0, 0, fac_kingdom_6, [itm_necrohorse, itm_necroarmor, itm_necroarmor, itm_necrogreaves, itm_necrogreaves, itm_necrohelm, itm_necrogauntlets, itm_fracture, itm_necroshield], str_15|agi_14|int_8|cha_16|level(22), wpex(126, 136, 126, 139,135,132), knows_leadership_3|knows_prisoner_management_1|knows_tactics_2|knows_riding_3|knows_athletics_1|knows_power_strike_3|knows_ironflesh_2, 0xc06046151435b5122a37756a400000000001c46e50000000000000000, 0x7c00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_17", "Triptolemos, Judge of the Undead", "knight 6 7", tf_hero, 0, 0, fac_kingdom_6, [itm_necrohorse, itm_necroarmor, itm_necroarmor, itm_necrogreaves, itm_necrogreaves, itm_necrohelm, itm_necrogauntlets, itm_fracture, itm_necroshield], str_16|agi_16|int_10|cha_18|level(26), wpex(172, 160, 163, 154,156,164), knows_leadership_5|knows_prisoner_management_2|knows_tactics_3|knows_riding_4|knows_athletics_2|knows_power_strike_4|knows_ironflesh_3, 0xc081001d3465c89a6a452356300000000001cda550000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["knight_6_18", "Clotho, Spinner", "knight 6 8", tf_female|tf_hero, 131489, 0, fac_kingdom_6, [itm_besom, itm_lady_dress_ruby, itm_lady_dress_ruby, itm_woolen_hose, itm_woolen_hose, itm_clothodistaff], str_18|agi_17|int_12|cha_20|level(30), wpex(190, 190, 184, 182,186,197), knows_leadership_6|knows_prisoner_management_2|knows_tactics_4|knows_riding_5|knows_athletics_3|knows_power_strike_5|knows_ironflesh_4, 0xfc000100070037f800000000000000000001db6fb0000000000000000, 0x0],
  ["knight_6_19", "Lachesis, Alotter", "knight 6 9", tf_female|tf_hero, 328097, 0, fac_kingdom_6, [itm_besom, itm_lady_dress_green, itm_lady_dress_green, itm_wrapping_boots, itm_wrapping_boots, itm_lachesisrod], str_19|agi_19|int_13|cha_22|level(35), wpex(234, 218, 231, 211,239,239), knows_leadership_7|knows_prisoner_management_3|knows_tactics_5|knows_trainer_5|knows_riding_6|knows_athletics_4|knows_power_strike_6|knows_ironflesh_5, 0xfc000500070037f800000000000000000001db6fb0000000000000000, 0x0],
  ["knight_6_20", "Atropos, Unturnable", "knight 6 0", tf_female|tf_hero, 65953, 0, fac_kingdom_6, [itm_besom, itm_lady_dress_blue, itm_lady_dress_blue, itm_blue_hose, itm_blue_hose, itm_atroposshears], str_20|agi_20|int_15|cha_25|level(41), wpex(262, 260, 265, 244,262,250), knows_leadership_9|knows_prisoner_management_3|knows_tactics_6|knows_trainer_6|knows_riding_7|knows_athletics_5|knows_power_strike_7|knows_ironflesh_6, 0xfc000700070037f800000000000000000001db6fb0000000000000000, 0x0],
  


  
  ["knight_6_21", "Tartarus, The Black Pit", "knight 6 1", tf_incorporeal_male|tf_hero, 0, 0, fac_kingdom_6, [itm_tartarushead, itm_mephwrath], str_20|agi_20|int_15|cha_25|level(41), wpex(315, 351, 316, 328,314,310), knows_leadership_9|knows_prisoner_management_3|knows_tactics_6|knows_riding_7|knows_athletics_5|knows_power_strike_7|knows_ironflesh_6, 0xc081001d3465c89a6a452356300000000001cda550000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  # === END SOLID AND SHADE SUPERNATURAL TROOP POOL ===
  ["kingdom_1_pretender","Lady Isolla of Suno","Isolla",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_1,
   [itm_ext_be_clothes_urban_male5, itm_k5_npc_civ_executioner_coat, itm_k5_npc_battle_master_hat, itm_k5_npc_civ_master_hat, itm_k5_npc_battle_iron_greaves, itm_hunter_boots, itm_inns_pc_zona_engineer_gauntlet, itm_k5_inq_van_helsing_xbow, itm_k5_inq_master_silver_bolts, itm_k5_inq_silver_engraved_pavise, itm_gothic_hv_witch_rapier, itm_k1_inq_solomon_steam_destrier_t5, itm_k5_inq_salem_glaive_halberd, itm_gothic_hv_vampire_sword5, itm_k1_inq_scripture_tome_shield],lord_attrib,wp_one_handed(255) | wp_polearm(220) | wp_crossbow(300) | wp_firearm(260),knight_skills_5|knows_riding_4,0x00000000ef00000237dc71b90c31631200000000001e371b0000000000000000],
#claims pre-salic descent

  ["kingdom_2_pretender","Prince Valdym the Bastard","Valdym",tf_hero|tf_unmoveable_in_party_window|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_2,
   [itm_vaeg_wg_kolchak_coat, itm_plate_armor, itm_vaeg_litchina_helm, itm_vaeg_papakha_colonel, itm_iron_greaves, itm_vaeg_cossack_boots, itm_gothic_hv_vampire_gauntlets6, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881, itm_vaeg_cossack_pike, itm_k2_vaeg_metz_diesel_bike_steed],lord_attrib,wp(220) | wp_firearm(100),knight_skills_5|knows_riding_4,0x00000000200412142452ed631b30365c00000000001c94e80000000000000000,vaegir_face_middle_2],
#had his patrimony falsified

  ["kingdom_3_pretender","Dustum Khan","Dustum",tf_hero|tf_unmoveable_in_party_window|tf_mounted|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_ranged,0,reserved,fac_kingdom_3,
   [itm_kherg_baron_gunslinger_blk, itm_kherg_civ_gunslinger_blk, itm_kherg_baron_tophat_wht, itm_kherg_civ_tophat_wht, itm_kherg_outlaw_boots, itm_kherg_cowboy_boots, itm_kherg_marshal_gloves, itm_kherg_cavalry_gloves, itm_kherg_hand_gatling, itm_kherg_lemat_revolver, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre, itm_k3_chronomancer_mech_steed_t4],lord_attrib,wp_one_handed(250) | wp_two_handed(210) | wp_polearm(170) | wp_archery(60) | wp_crossbow(60) | wp_throwing(160) | wp_firearm(350),knight_skills_5|knows_riding_4,0x000000065504310b30d556b51238f66100000000001c256d0000000000000000,khergit_face_middle_2],
#of the family

  ["kingdom_4_pretender","Lethwin Far-Seeker","Lethwin",tf_hero|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_4,
   [itm_k4_npc_black_admiral_coat, itm_k4_npc_civ_black_admiral_coat, itm_k4_npc_depth_captain_hat, itm_k4_npc_civ_depth_captain_hat, itm_k4_npc_ironclad_waders, itm_k4_wh_mariner_boots_indigo, itm_inns_pc_corsair_gloves, itm_k4_wh_harpoon_cannon, itm_k4_wh_harpoon_bolts, itm_k4_wh_abyssal_axe, itm_inns_pc_cb_paladin_shield],lord_attrib,wp_one_handed(275) | wp_two_handed(255) | wp_polearm(230) | wp_crossbow(290),knight_skills_5,0x00000004340c01841d89949529a6776a00000000001c910a0000000000000000,nord_face_young_2],
#dispossessed and wronged

  ["kingdom_5_pretender","Lord Kastor of Veluca","Kastor",tf_hero|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,reserved,fac_kingdom_5,
   [itm_swad_fusilier_greatcoat, itm_ve_court_dress1, itm_gothic_hv_general_witchhunt, itm_ve_urban_dress_hat1, itm_gothic_hv_witchhuntboots, itm_gothic_hv_vampire_shoes, itm_gothic_hv_vampire_gloves, itm_swad_pistol_plasma_heavy, itm_swad_plasma_ammo, itm_swad_electro_blade, itm_k5_arkham_cane_sword_sheathed, itm_k5_arkham_galvanic_scholar_coat, itm_k5_arkham_silver_halide_goggles, itm_k5_arkham_acoustic_grenade],str_27|agi_18|int_16|cha_22|level(38),wp_one_handed(255) | wp_polearm(220) | wp_crossbow(300) | wp_firearm(260),knows_ironflesh_7|knows_power_strike_6|knows_shield_5|knows_athletics_5|knows_pathfinding_6|knows_leadership_8|knows_tactics_6|knows_weapon_master_6,0x0000000bed1031051da9abc49ecce25e00000000001e98680000000000000000,rhodok_face_old_2],
#republican
  ["kingdom_6_pretender", "The Black Baron", "Kingdom 6 Lord", tf_incorporeal_male|tf_unmoveable_in_party_window|tf_hero, 0, 0, fac_kingdom_6, [itm_charger, itm_black_armor, itm_black_greaves, itm_black_greaves, itm_black_armor, itm_morningstar, itm_steel_shield, itm_baron_helmet, itm_baron_hands], str_20|agi_20|int_20|cha_20|level(38), wpex(227, 237, 240, 245,220,236), knows_trade_2|knows_leadership_7|knows_prisoner_management_4|knows_inventory_management_2|knows_tactics_4|knows_riding_3, 0xbed1031051da9abc49ecce25e00000000001e98680000000000000000, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],

##  ["kingdom_1_lord_a", "Kingdom 1 Lord A", "Kingdom 1 Lord A", tf_hero, 0,reserved,  fac_kingdom_1,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_b", "Kingdom 1 Lord B", "Kingdom 1 Lord B", tf_hero, 0,reserved,  fac_kingdom_2,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_c", "Kingdom 1 Lord C", "Kingdom 1 Lord C", tf_hero, 0,reserved,  fac_kingdom_3,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_d", "Kingdom 1 Lord D", "Kingdom 1 Lord D", tf_hero, 0,reserved,  fac_kingdom_1,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_e", "Kingdom 1 Lord E", "Kingdom 1 Lord E", tf_hero, 0,reserved,  fac_kingdom_1,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_f", "Kingdom 1 Lord F", "Kingdom 1 Lord F", tf_hero, 0,reserved,  fac_kingdom_1,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_g", "Kingdom 1 Lord G", "Kingdom 1 Lord G", tf_hero, 0,reserved,  fac_kingdom_1,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_h", "Kingdom 1 Lord H", "Kingdom 1 Lord H", tf_hero, 0,reserved,  fac_kingdom_2,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_i", "Kingdom 1 Lord I", "Kingdom 1 Lord I", tf_hero, 0,reserved,  fac_kingdom_2,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_j", "Kingdom 1 Lord J", "Kingdom 1 Lord J", tf_hero, 0,reserved,  fac_kingdom_2,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_k", "Kingdom 1 Lord K", "Kingdom 1 Lord K", tf_hero, 0,reserved,  fac_kingdom_2,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_l", "Kingdom 1 Lord L", "Kingdom 1 Lord L", tf_hero, 0,reserved,  fac_kingdom_3,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_m", "Kingdom 1 Lord M", "Kingdom 1 Lord M", tf_hero, 0,reserved,  fac_kingdom_3,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],
##  ["kingdom_1_lord_n", "Kingdom 1 Lord N", "Kingdom 1 Lord N", tf_hero, 0,reserved,  fac_kingdom_3,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x00000000000c710201fa51b7286db721],



#  ["town_1_ruler_a", "King Harlaus",  "King Harlaus",  tf_hero, scn_town_1_castle|entry(9),reserved,  fac_swadians,[itm_saddle_horse,itm_courtly_outfit,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000010908101e36db44b75b6dd],
#  ["town_2_ruler_a", "Duke Taugard",  "Duke Taugard",  tf_hero, scn_town_2_castle|entry(9),reserved,  fac_swadians,[itm_saddle_horse,itm_courtly_outfit,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000000310401e06db86375f6da],
#  ["town_3_ruler_a", "Count Grimar",  "Count Grimar",  tf_hero, scn_town_3_castle|entry(9),reserved, fac_swadians,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000004430301e46136eb75bc0a],
#  ["town_4_ruler_a", "Count Haxalye", "Count Haxalye", tf_hero, scn_town_4_castle|entry(9),reserved,  fac_swadians,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000010918701e77136e905bc0e
#  ["town_5_ruler_a", "Count Belicha", "Count Belicha", tf_hero, scn_town_5_castle|entry(9),reserved, fac_swadians,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x00000000000421c801e7713729c5b8ce],
#  ["town_6_ruler_a", "Count Nourbis", "Count Nourbis", tf_hero, scn_town_6_castle|entry(9),reserved,  fac_swadians,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x00000000000c640501e371b72bcdb724],
#  ["town_7_ruler_a", "Count Rhudolg", "Count Rhudolg", tf_hero, scn_town_7_castle|entry(9),reserved,  fac_swadians,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x00000000000c710201fa51b7286db721],
 
#  ["town_8_ruler_b", "King Yaroglek", "King_yaroglek", tf_hero, scn_town_8_castle|entry(9),reserved,  fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000000128801f294ca6d66d555],
#  ["town_9_ruler_b", "Count Aolbrug", "Count_Aolbrug", tf_hero, scn_town_9_castle|entry(9),reserved,  fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000004234401f26a271c8d38ea],
#  ["town_10_ruler_b","Count Rasevas", "Count_Rasevas", tf_hero, scn_town_10_castle|entry(9),reserved, fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x00000000001032c201f38e269372471c],
#  ["town_11_ruler_b","Count Leomir",  "Count_Leomir",  tf_hero, scn_town_11_castle|entry(9),reserved,  fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x00000000000c538001f55148936d3895],
#  ["town_12_ruler_b","Count Haelbrad","Count_Haelbrad",tf_hero, scn_town_12_castle|entry(9),reserved,  fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x00000000000410c701f38598ac8aaaab],
#  ["town_13_ruler_b","Count Mira",    "Count_Mira",    tf_hero, scn_town_13_castle|entry(9),reserved, fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000004204401f390c515555594],
#  ["town_14_ruler_b","Count Camechaw","Count_Camechaw",tf_hero, scn_town_14_castle|entry(9),reserved,  fac_vaegirs,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000008318101f390c515555594],

##  ["kingdom_2_lord_a", "Kingdom 2 Lord A", "Kingdom 2 Lord A", tf_hero, 0,reserved,  fac_kingdom_10,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_b", "Kingdom 2 Lord B", "Kingdom 2 Lord B", tf_hero, 0,reserved,  fac_kingdom_11,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_c", "Kingdom 2 Lord C", "Kingdom 2 Lord C", tf_hero, 0,reserved,  fac_kingdom_12,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_d", "Kingdom 2 Lord D", "Kingdom 2 Lord D", tf_hero, 0,reserved,  fac_kingdom_10,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_e", "Kingdom 2 Lord E", "Kingdom 2 Lord E", tf_hero, 0,reserved,  fac_kingdom_10,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_f", "Kingdom 2 Lord F", "Kingdom 2 Lord F", tf_hero, 0,reserved,  fac_kingdom_10,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_g", "Kingdom 2 Lord G", "Kingdom 2 Lord G", tf_hero, 0,reserved,  fac_kingdom_10,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_h", "Kingdom 2 Lord H", "Kingdom 2 Lord H", tf_hero, 0,reserved,  fac_kingdom_11,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_i", "Kingdom 2 Lord I", "Kingdom 2 Lord I", tf_hero, 0,reserved,  fac_kingdom_11,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_j", "Kingdom 2 Lord J", "Kingdom 2 Lord J", tf_hero, 0,reserved,  fac_kingdom_11,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_k", "Kingdom 2 Lord K", "Kingdom 2 Lord K", tf_hero, 0,reserved,  fac_kingdom_10,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_l", "Kingdom 2 Lord L", "Kingdom 2 Lord L", tf_hero, 0,reserved,  fac_kingdom_12,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_m", "Kingdom 2 Lord M", "Kingdom 2 Lord M", tf_hero, 0,reserved,  fac_kingdom_12,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],
##  ["kingdom_2_lord_n", "Kingdom 2 Lord N", "Kingdom 2 Lord N", tf_hero, 0,reserved,  fac_kingdom_12,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots,itm_coat_of_plates],lord_attrib|level(38),wp(220),knows_common, 0x000000000008318101f390c515555594],



#Royal family members

  ["knight_1_1_wife","Error - knight_1_1_wife should not appear in game","knight_1_1_wife",tf_hero|tf_female|tf_unmoveable_in_party_window,0,reserved,fac_commoners, [itm_lady_dress_ruby ,   itm_turret_hat_ruby,    itm_leather_boots],     def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000055910200107632d675a92b92d00000000001e45620000000000000000],

  #Swadian ladies - eight mothers, eight daughters, four sisters
  ["kingdom_1_lady_1","Lady Anna","Anna",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_abbess_black_gown, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000055910200107632d675a92b92d00000000001e45620000000000000000],
  ["kingdom_1_lady_2","Lady Nelda","Nelda",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_battle_sister_habit, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054f08100232636aa90d6e194b00000000001e43130000000000000000],
  ["knight_1_lady_3","Lady Bela","Bela",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_convent_scholar_gown, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000018f0410064854c742db74b52200000000001d448b0000000000000000],
  ["knight_1_lady_4","Lady Elina","Elina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_puritan_dress_a, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000000204200629b131e90d6a8ae400000000001e28dd0000000000000000],
  ["kingdom_l_lady_5","Lady Constanis","Constanis",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_abbess_black_gown, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000002a0c200348a28f2a54aa391c00000000001e46d10000000000000000],
  ["kingdom_1_lady_6","Lady Vera","Vera",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_battle_sister_habit, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000000d0820011693b142ca6a271a00000000001db6920000000000000000],
  ["kingdom_1_lady_7","Lady Auberina","Auberina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_convent_scholar_gown, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000056e082002471c91c8aa2a130b00000000001d48a40000000000000000],
  ["kingdom_1_lady_8","Lady Tibal","Tibal",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_puritan_dress_a, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000001900000542ac4e76d5d0d35300000000001e26a40000000000000000],
  ["kingdom_1_lady_9","Lady Magar","Magar",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_puritan_dress_c, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000019b083005389591941379b8d100000000001e63150000000000000000],
  ["kingdom_1_lady_10","Lady Thedosa","Thedosa",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_ext_be_urban_dress3, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000003a00200646a129464baaa6db00000000001de7a00000000000000000],
  ["kingdom_1_lady_11","Lady Melisar","Melisar",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_abbess_black_gown, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000320c30023ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["kingdom_1_lady_12","Lady Irena","Irena",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_battle_sister_habit, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000003f04100148d245d6526d456b00000000001e3b350000000000000000],
  ["kingdom_l_lady_13","Lady Philenna","Philenna",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_convent_scholar_gown, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000008ec0820062ce4d246b38e632e00000000001d52910000000000000000],
  ["kingdom_1_lady_14","Lady Sonadel","Sonadel",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_puritan_dress_a, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000003a0c3003358a56d51c8e399400000000000944dc0000000000000000],
  ["kingdom_1_lady_15","Lady Boadila","Boadila",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_abbess_black_gown, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,swadian_woman_face_1,swadian_woman_face_2],
  ["kingdom_1_lady_16","Lady Elys","Elys",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_battle_sister_habit, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000003b080003531e8932e432bb5a000000000008db6a0000000000000000],
  ["kingdom_1_lady_17","Lady Johana","Johana",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_convent_scholar_gown, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000c000446e4b4c2cc5234d200000000001ea3120000000000000000],
  ["kingdom_1_lady_18","Lady Bernatys","Bernatys",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_puritan_dress_a, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x0000000000083006465800000901161200000000001e38cc0000000000000000],
  ["kingdom_1_lady_19","Lady Enricata","Enricata",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_k5_lady_puritan_dress_c, itm_k5_lady_monastic_veil, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,swadian_woman_face_1],
  ["kingdom_1_lady_20","Lady Gaeta","Gaeta",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_1,
   [itm_ext_be_urban_dress4, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,swadian_woman_face_2],
  
  #Vaegir ladies
  ["kingdom_2_lady_1","Lady Junitha","Junitha",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_evening_armour4, itm_vaeg_fem_hat_a, itm_vaeg_fem_shoes],str_9|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000007c0101002588caf17142ab93d00000000001ddfa40000000000000000],
  ["kingdom_2_lady_2","Lady Katia","Katia",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_evening_armour5, itm_vaeg_fem_hat_black, itm_vaeg_cossack_boots],str_9|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000008c00c20032aa5ae36b4259b9300000000001da6a50000000000000000],
  ["kingdom_2_lady_3","Lady Seomis","Seomis",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_evening_armour6, itm_vaeg_fem_hat_blue, itm_vaeg_black_cav_boots],str_9|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x0000000007080004782a6cc4ecae4d1e00000000001eb6e30000000000000000],
  ["kingdom_2_lady_4","Lady Drina","Drina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour4, itm_vaeg_fem_hat_brown, itm_vaeg_civ_boots],str_11|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x000000054008200638db99d89eccbd3500000000001ec91d0000000000000000],
  ["kingdom_2_lady_5","Lady Nesha","Nesha",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour5, itm_vaeg_fem_hat_green, itm_vaeg_infantry_boots],str_11|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000007c0101002588caf17142ab93d00000000001ddfa40000000000000000],
  ["kingdom_2_lady_6","Lady Tabath","Tabath",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour6, itm_vaeg_fem_kerchief, itm_vaeg_fem_shoes],str_11|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000008c00c20032aa5ae36b4259b9300000000001da6a50000000000000000],
  ["kingdom_2_lady_7","Lady Pelaeka","Pelaeka",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour10, itm_dac_pilgrim_hood, itm_vaeg_cossack_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x0000000007080004782a6cc4ecae4d1e00000000001eb6e30000000000000000],
  ["kingdom_2_lady_8","Lady Haris","Haris",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour11, itm_dac_common_hood, itm_vaeg_black_cav_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x000000054008200638db99d89eccbd3500000000001ec91d0000000000000000],
  ["kingdom_2_lady_9","Lady Vayen","Vayen",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour12, itm_dac_hood_b, itm_vaeg_civ_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000007c0101002588caf17142ab93d00000000001ddfa40000000000000000],
  ["kingdom_2_lady_10","Lady Joaka","Joaka",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour22, itm_dac_hood_c, itm_vaeg_infantry_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000008c00c20032aa5ae36b4259b9300000000001da6a50000000000000000],
  ["kingdom_2_lady_11","Lady Tejina","Tejina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour23, itm_dac_hood_d, itm_vaeg_fem_shoes],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x0000000007080004782a6cc4ecae4d1e00000000001eb6e30000000000000000],
  ["kingdom_2_lady_12","Lady Olekseia","Olekseia",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour24, itm_dac_woolen_hood, itm_vaeg_cossack_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x000000054008200638db99d89eccbd3500000000001ec91d0000000000000000],
  ["kingdom_2_lady_13","Lady Myntha","Myntha",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour34, itm_vaeg_kubanka_white, itm_vaeg_black_cav_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000007c0101002588caf17142ab93d00000000001ddfa40000000000000000],
  ["kingdom_2_lady_14","Lady Akilina","Akilina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour35, itm_vaeg_kubanka_black, itm_vaeg_civ_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000008c00c20032aa5ae36b4259b9300000000001da6a50000000000000000],
  ["kingdom_2_lady_15","Lady Sepana","Sepana",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_gothic_hv_vampire_armour36, itm_vaeg_kubanka_gray, itm_vaeg_infantry_boots],str_14|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x0000000007080004782a6cc4ecae4d1e00000000001eb6e30000000000000000],
  ["kingdom_2_lady_16","Lady Iarina","Iarina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_vaeg_fem_noble_blue, itm_vaeg_papakha_black, itm_vaeg_fem_shoes],str_15|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x000000054008200638db99d89eccbd3500000000001ec91d0000000000000000],
  ["kingdom_2_lady_17","Lady Sihavan","Sihavan",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_vaeg_fem_noble_brown, itm_vaeg_papakha_colonel, itm_vaeg_cossack_boots],str_15|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000007c0101002588caf17142ab93d00000000001ddfa40000000000000000],
  ["kingdom_2_lady_18","Lady Erenchina","Erenchina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_vaeg_fem_dress_red, itm_vaeg_kuchma_fur, itm_vaeg_black_cav_boots],str_15|agi_5|int_4|cha_4|level(2),wp(50),knows_common|knows_riding_2,0x00000008c00c20032aa5ae36b4259b9300000000001da6a50000000000000000],
  ["kingdom_2_lady_19","Lady Tamar","Tamar",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_vaeg_fem_dress_black, itm_vaeg_hetman_papakha, itm_vaeg_civ_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x0000000007080004782a6cc4ecae4d1e00000000001eb6e30000000000000000],
  ["kingdom_2_lady_20","Lady Valka","Valka",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_vaeg_fem_komissar_dress, itm_vaeg_papakha_black_fur, itm_vaeg_infantry_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054008200638db99d89eccbd3500000000001ec91d0000000000000000],


  ["kingdom_3_lady_1","Lady Borge","Borge",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_col_crimson, itm_kherg_cowboy_boots, itm_kherg_lady_hat1_crimson],def_attrib|level(2),wp(50),knows_common|knows_riding_2,khergit_woman_face_1],
  ["kingdom_3_lady_2","Lady Tuan","Tuan",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_court_sapphire, itm_kherg_prospector_boots, itm_kherg_lady_hat2_navy],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000008ec0820062ce4d246b38e632e00000000001d52910000000000000000],
  ["kingdom_3_lady_3","Lady Mahraz","Mahraz",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_col_navy, itm_kherg_cowboy_boots, itm_kherg_lady_hat1_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,khergit_woman_face_2],
  ["kingdom_3_lady_4","Lady Ayasu","Ayasu",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_court_amber, itm_kherg_prospector_boots, itm_kherg_lady_hat2_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000002a0c200348a28f2a54aa391c00000000001e46d10000000000000000],
  ["kingdom_3_lady_5","Lady Ravin","Ravin",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_col_emerald, itm_kherg_cowboy_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000056e082002471c91c8aa2a130b00000000001d48a40000000000000000],
  ["kingdom_3_lady_6","Lady Ruha","Ruha",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_court_teal, itm_kherg_prospector_boots, itm_kherg_lady_hat1_crimson],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000056e082002471c91c8aa2a130b00000000001d48a40000000000000000],
  ["kingdom_3_lady_7","Lady Chedina","Chedina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_col_plum, itm_kherg_cowboy_boots, itm_kherg_lady_hat2_navy],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000320c30023ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["kingdom_3_lady_8","Lady Kefra","Kefra",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_court_ruby, itm_kherg_prospector_boots, itm_kherg_lady_hat1_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000320c30023ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["kingdom_3_lady_9","Lady Nirvaz","Nirvaz",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_col_ochre, itm_kherg_cowboy_boots, itm_kherg_lady_hat2_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001940c3006019c925165d1129b00000000001d13240000000000000000],
  ["kingdom_3_lady_10","Lady Dulua","Dulua",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_court_violet, itm_kherg_prospector_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000008ec0820062ce4d246b38e632e00000000001d52910000000000000000],
  ["kingdom_3_lady_11","Lady Selik","Selik",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_urban_ivory, itm_kherg_cowboy_boots, itm_kherg_lady_hat1_crimson],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000019b083005389591941379b8d100000000001e63150000000000000000],
  ["kingdom_3_lady_12","Lady Thalatha","Thalatha",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_ranch_plaid, itm_kherg_prospector_boots, itm_kherg_lady_hat2_navy],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000002a0c200348a28f2a54aa391c00000000001e46d10000000000000000],
  ["kingdom_3_lady_13","Lady Yasreen","Yasreen",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_urban_sage, itm_kherg_cowboy_boots, itm_kherg_lady_hat1_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000056e082002471c91c8aa2a130b00000000001d48a40000000000000000],
  ["kingdom_3_lady_14","Lady Nadha","Nadha",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_ranch_tan, itm_kherg_prospector_boots, itm_kherg_lady_hat2_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,khergit_woman_face_1],
  ["kingdom_3_lady_15","Lady Zenur","Zenur",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_rural_olive, itm_kherg_cowboy_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,khergit_woman_face_2],
  ["kingdom_3_lady_16","Lady Arjis","Zenur",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_outlaw_denim, itm_kherg_prospector_boots, itm_kherg_lady_hat1_crimson],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001ad003001628c54b05d2e48b200000000001d56e60000000000000000],
  ["kingdom_3_lady_17","Lady Atjahan","Atjahan",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_col_crimson, itm_kherg_cowboy_boots, itm_kherg_lady_hat1_crimson],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001a700300265cb6db15d6db6da00000000001f82180000000000000000],
  ["kingdom_3_lady_18","Lady Qutala","Qutala",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_court_sapphire, itm_kherg_prospector_boots, itm_kherg_lady_hat2_navy],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000008ec0820062ce4d246b38e632e00000000001d52910000000000000000],
  ["kingdom_3_lady_19","Lady Hindal","Hindal",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_rural_burgundy, itm_kherg_cowboy_boots, itm_kherg_lady_hat2_navy],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000320c30023ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["kingdom_3_lady_20","Lady Mechet","Mechet",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_kherg_lady_rural_slate, itm_kherg_prospector_boots, itm_kherg_lady_hat1_cream],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000002a0c200348a28f2a54aa391c00000000001e46d10000000000000000],
  
  
  
  ["kingdom_4_lady_1","Lady Jadeth","Jadeth",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_obsidian, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054b100003274d65d2d239eb1300000000001d49080000000000000000],
  ["kingdom_4_lady_2","Lady Miar","Miar",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_oxblood, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000058610000664d3693664f0c54b00000000001d332d0000000000000000],
  ["kingdom_4_lady_3","Lady Dria","Dria",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_dagon_black, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000c000469a4d5cda4b1349c00000000001cd6600000000000000000],
  ["kingdom_4_lady_4","Lady Glunde","Glunde",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_dagon_crimson, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000000021564d196e2aa279400000000001dc4ed0000000000000000],
  ["kingdom_4_lady_5","Lady Loeka","Loeka",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_harbor_b, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054b100003274d65d2d239eb1300000000001d49080000000000000000],
  ["kingdom_4_lady_6","Lady Bryn","Bryn",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_harbor_c, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000058610000664d3693664f0c54b00000000001d332d0000000000000000],
  ["kingdom_4_lady_7","Lady Eir","Eir",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_harbor_d, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000c000469a4d5cda4b1349c00000000001cd6600000000000000000],
  ["knight_4_2b_daughter_1","Lady Thera","Thera",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_storm_grey, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000000021564d196e2aa279400000000001dc4ed0000000000000000],
  ["kingdom_4_lady_9","Lady Hild","Hild",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_kelp_green, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054b100003274d65d2d239eb1300000000001d49080000000000000000],
  ["knight_4_2c_wife_1","Lady Endegrid","Endegrid",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_obsidian, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000058610000664d3693664f0c54b00000000001d332d0000000000000000],
  ["kingdom_4_lady_11","Lady Herjasa","Herjasa",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_oxblood, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000c000469a4d5cda4b1349c00000000001cd6600000000000000000],
  ["knight_4_2c_daughter","Lady Svipul","Svipul",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_dagon_black, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000000021564d196e2aa279400000000001dc4ed0000000000000000],
  ["knight_4_1b_wife","Lady Ingunn","Ingunn",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_dagon_crimson, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054b100003274d65d2d239eb1300000000001d49080000000000000000],
  ["kingdom_4_lady_14","Lady Kaeteli","Kaeteli",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_harbor_b, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000058610000664d3693664f0c54b00000000001d332d0000000000000000],
  ["knight_4_1b_daughter","Lady Eilif","Eilif",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_harbor_c, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000c000469a4d5cda4b1349c00000000001cd6600000000000000000],
  ["knight_4_2b_daughter_2","Lady Gudrun","Gudrun",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_harbor_d, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000000021564d196e2aa279400000000001dc4ed0000000000000000],
  ["kingdom_4_lady_17","Lady Bergit","Bergit",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_storm_grey, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000054b100003274d65d2d239eb1300000000001d49080000000000000000],
  ["knight_4_2c_wife_2","Lady Aesa","Aesa",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_kelp_green, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000058610000664d3693664f0c54b00000000001d332d0000000000000000],
  ["knight_4_1c_daughter","Lady Alfrun","Alfrun",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_obsidian, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000c000469a4d5cda4b1349c00000000001cd6600000000000000000],
  ["kingdom_4_lady_20","Lady Afrid","Afrid",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_kingdom_4,
   [itm_k4_lady_gown_oxblood, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000000000021564d196e2aa279400000000001dc4ed0000000000000000],


  ["kingdom_5_lady_1","Lady Brina","Brina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_ve_court_dress1, itm_ve_urban_dress_hat1, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000007e900200416ed96e88b8d595a00000000001cb8ac0000000000000000],
  ["kingdom_5_lady_2","Lady Aliena","Aliena",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_ext_be_urban_dress3, itm_ve_urban_dress_hat2, itm_leather_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057008200222d432cf6d4a2ae300000000001d37a10000000000000000],
  ["kingdom_5_lady_3","Lady Aneth","Aneth",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_ext_be_urban_dress4, itm_ve_civilian_hat1, itm_ankle_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001b9002002364dd8aa5475d76400000000001db8d30000000000000000],
  ["kingdom_5_lady_4","Lady Reada","Reada",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_inns_pc_mlk_pyro_suit_female, itm_ve_civilian_hat2, itm_woolen_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057a0000014123dae69e8e48e200000000001e08db0000000000000000],
  ["kingdom_5_5_wife","Lady Saraten","Saraten",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_court_dress, itm_ve_civilian_hat3, itm_blue_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,swadian_woman_face_1],
  ["kingdom_5_2b_wife_1","Lady Baotheia","Baotheia",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_bride_dress, itm_ve_civilian_hat3b, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000000bf0400035913aa236b4d975a00000000001eb69c0000000000000000],
  ["kingdom_5_1c_daughter_1","Lady Eleandra","Eleandra",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_lady_dress_blue, itm_ve_civilian_hat4, itm_leather_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001b9002002364dd8aa5475d76400000000001db8d30000000000000000],
  ["kingdom_5_2c_daughter_1","Lady Meraced","Meraced",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_lady_dress_ruby, itm_ve_civilian_hat4b, itm_ankle_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057a0000014123dae69e8e48e200000000001e08db0000000000000000],
  ["kingdom_5_1c_wife_1","Lady Adelisa","Adelisa",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_lady_dress_green, itm_ve_civilian_hat4c, itm_woolen_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000007e900200416ed96e88b8d595a00000000001cb8ac0000000000000000],
  ["kingdom_5_2c_wife_1","Lady Calantina","Calantina",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_blue_dress, itm_ve_civilian_hat4d, itm_blue_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057008200222d432cf6d4a2ae300000000001d37a10000000000000000],
  ["kingdom_5_1c_daughter_2","Lady Forbesa","Forbesa",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_dress, itm_inns_be_civilian_hat1, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001b9002002364dd8aa5475d76400000000001db8d30000000000000000],
  ["kingdom_5_2c_daughter_2","Lady Claudora","Claudora",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_woolen_dress, itm_inns_be_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057a0000014123dae69e8e48e200000000001e08db0000000000000000],
  ["kingdom_5_1b_wife","Lady Anais","Anais",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_ve_court_dress1, itm_inns_be_civilian_hat3, itm_ankle_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000007e900200416ed96e88b8d595a00000000001cb8ac0000000000000000],
  ["kingdom_5_2b_wife_2","Lady Miraeia","Miraeia",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_ext_be_urban_dress3, itm_inns_be_civilian_hat4, itm_woolen_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057008200222d432cf6d4a2ae300000000001d37a10000000000000000],
  ["kingdom_5_1c_daughter_3","Lady Agasia","Agasia",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_ext_be_urban_dress4, itm_court_hat, itm_blue_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001b9002002364dd8aa5475d76400000000001db8d30000000000000000],
  ["kingdom_5_lady_16","Lady Geneiava","Geneiava",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_inns_pc_mlk_pyro_suit_female, itm_turret_hat_blue, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057a0000014123dae69e8e48e200000000001e08db0000000000000000],
  ["kingdom_5_1c_wife_2","Lady Gwenael","Gwenael",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_court_dress, itm_turret_hat_ruby, itm_leather_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000007e900200416ed96e88b8d595a00000000001cb8ac0000000000000000],
  ["kingdom_5_2c_wife_2","Lady Ysueth","Ysueth",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_lady_dress_blue, itm_turret_hat_green, itm_ankle_boots],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057008200222d432cf6d4a2ae300000000001d37a10000000000000000],
  ["kingdom_5_1c_daughter_4","Lady Ellian","Ellian",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_lady_dress_ruby, itm_dac_female_hood, itm_woolen_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x00000001b9002002364dd8aa5475d76400000000001db8d30000000000000000],
  ["kingdom_5_lady_20","Lady Timethi","Timethi",tf_hero|tf_female|tf_unmoveable_in_party_window|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_lady_dress_green, itm_wimple_with_veil, itm_blue_hose],def_attrib|level(2),wp(50),knows_common|knows_riding_2,0x000000057a0000014123dae69e8e48e200000000001e08db0000000000000000],
  
#Sarranid ladies
  ["kingdom_6_lady_1", "Persephone", "Persephone", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_miaface, itm_bride_dress], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_2", "Galatea", "Galatea", tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_galateahead, itm_galateabody, itm_galateahands, itm_galateafeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_3", "Nepenthe", "Nepenthe", tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_nepenthehead, itm_nepenthebody, itm_nepenthehands, itm_nepenthefeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_4", "Euryale", "Euryale", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_gorgonhead, itm_gorgonbody, itm_gorgonhands, itm_gorgonfeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_5", "Stheno", "Stheno", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_gorgonhead, itm_gorgonbody, itm_gorgonhands, itm_gorgonfeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_6", "Pemphredo", "Pemphredo", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_graeaehead, itm_graeaebody, itm_graeaefeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_7", "Enyo", "Enyo", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_graeaehead, itm_graeaebody, itm_graeaefeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_8", "Deino", "Deino", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_graeaehead, itm_graeaebody, itm_graeaefeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_9", "Chrysalis", "Chrysalis", tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_chrysalishead, itm_nymphbody, itm_nymphhands, itm_nymphfeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_10", "Keres", "Keres", tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_kereshead, itm_keresbody, itm_kereshands, itm_keresfeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_11", "Dryad", "Dryad", tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_nymphhead, itm_nymphbody, itm_nymphhands, itm_nymphfeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_12", "Lamia", "Lamia", tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_vampire_helmf, itm_vampire_armor, itm_vampire_gauntlets, itm_vampire_greaves], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_13", "Circe", "Circe", tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_nymphhead, itm_lady_dress_ruby, itm_nymphhands, itm_woolen_hose], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_14", "Lenore", "Lenore", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_miaface, itm_bride_dress], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_15", "Morella", "Morella", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_vampire_helmf, itm_vampire_armor, itm_vampire_gauntlets, itm_vampire_greaves], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_16", "Ligeia", "Ligeia", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_mummerpaintf, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_17", "Berenice", "Berenice", tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_nepenthehead, itm_nepenthebody, itm_nepenthehands, itm_nepenthefeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_18", "Annabel", "Annabel", tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_galateahead, itm_galateabody, itm_galateahands, itm_galateafeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_19", "Ulalume", "Ulalume", tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_kereshead, itm_keresbody, itm_kereshands, itm_keresfeet], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["kingdom_6_lady_20", "Madeline", "Madeline", tf_female|tf_unmoveable_in_party_window|tf_hero, 0, reserved, fac_kingdom_6, [itm_miaface, itm_bride_dress], str_7|agi_5|int_4|cha_4|level(2), wpex(58, 56, 56, 55,52,52), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],



  
#  ["kingdom_11_lord_daughter","kingdom_11_lord_daughter","kingdom_11_lord_daughter",tf_hero|tf_female,0,reserved,fac_kingdom_10,  [ itm_lady_dress_blue ,   itm_turret_hat_blue,    itm_leather_boots], def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000008300701c08d34a450ce43],
#  ["kingdom_13_lord_daughter","kingdom_13_lord_daughter","kingdom_13_lord_daughter",tf_hero|tf_female,0,reserved,fac_kingdom_10,  [ itm_lady_dress_green,   itm_turret_hat_green,   itm_leather_boots], def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000008000401db10a45b41d6d8],
##  ["kingdom_1_lady_a","kingdom_1_lady_a","kingdom_1_lady_a",tf_hero|tf_female,0,reserved,fac_kingdom_1, [   itm_lady_dress_blue ,   itm_turret_hat_blue,    itm_leather_boots],     def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000008500201d8ad93708e4694],
##  ["kingdom_1_lady_b","kingdom_1_lady_b","kingdom_1_lady_b",tf_hero|tf_female,0,reserved,fac_kingdom_1, [   itm_lady_dress_ruby ,   itm_turret_hat_ruby,    itm_leather_boots],     def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000004000101c3ae68e0e944ac],
##  ["kingdom_2_lady_a","Kingdom 2 Lady a","Kingdom 2 Lady a",tf_hero|tf_female,0,reserved,fac_kingdom_2, [               itm_lady_dress_green,   itm_turret_hat_green,   itm_leather_boots],     def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000008100501d8ad93708e4694],
##  ["kingdom_2_lady_b","Kingdom 2 Lady b","Kingdom 2 Lady b",tf_hero|tf_female,0,reserved,fac_kingdom_2, [               itm_lady_dress_blue ,   itm_turret_hat_blue,    itm_leather_boots],     def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000004000401d8ad93708e4694],
##  ["kingdom_3_lady_a","Kingdom 3 Lady a","Kingdom 3 Lady a",tf_hero|tf_female,0,reserved,fac_kingdom_3, [               itm_lady_dress_ruby ,   itm_turret_hat_ruby,    itm_leather_boots],     def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000010500301d8ad93708e4694],
##
##  ["kingdom_3_lady_b","Kingdom 3 Lady b","Kingdom 3 Lady b",tf_hero|tf_female,0,reserved,fac_kingdom_3,  [                         itm_lady_dress_ruby ,   itm_turret_hat_ruby,    itm_leather_boots], def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000000100601d8b08d76d14a24],
##  ["kingdom_4_lady_a","Kingdom 4 Lady a","Kingdom 4 Lady a",tf_hero|tf_female,0,reserved,fac_kingdom_4,  [                         itm_lady_dress_green,   itm_turret_hat_green,   itm_leather_boots], def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000010500601d8ad93708e4694],
##  ["kingdom_4_lady_b","Kingdom 4 Lady b","Kingdom 4 Lady b",tf_hero|tf_female,0,reserved,fac_kingdom_4,  [                         itm_lady_dress_blue ,   itm_turret_hat_blue,    itm_leather_boots], def_attrib|level(2),wp(50),knows_common|knows_riding_2, 0x000000000008500201d8ad93708e4694],

  ["heroes_end", "{!}heroes end", "{!}heroes end", tf_hero, 0,reserved,  fac_neutral,[itm_saddle_horse,itm_leather_jacket,itm_nomad_boots],def_attrib|level(2),wp(20),knows_common, 0x000000000008318101f390c515555594],
#Merchants                                                                              AT                      SILAH                   ZIRH                        BOT                         Head_wear
##  ["merchant_1", "merchant_1_F", "merchant_1_F",tf_hero|tf_female,  0,0, fac_kingdom_1,[itm_courser,            itm_fighting_axe,       itm_leather_jerkin,         itm_leather_boots,          itm_straw_hat],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008200201e54c137a940c91],
##  ["merchant_2", "merchant_2", "merchant_2", tf_hero,               0,0, fac_kingdom_2,[itm_saddle_horse,       itm_arming_sword,       itm_light_leather,          itm_woolen_hose,                            ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000000000601db6db6db6db6db],
##  ["merchant_3", "merchant_3", "merchant_3", tf_hero,               0,0, fac_kingdom_3,[itm_courser,            itm_nordic_sword,       itm_leather_jerkin,         itm_woolen_hose,                            ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008100701db6db6db6db6db],
##  ["merchant_4", "merchant_4_F", "merchant_4_F",tf_hero|tf_female,  0,0, fac_kingdom_4,[itm_saddle_horse,       itm_falchion,           itm_light_leather,          itm_blue_hose,                              ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000010500401e54c137a945c91],
##  ["merchant_5", "merchant_5", "merchant_5", tf_hero,               0,0, fac_kingdom_5,[itm_saddle_horse,       itm_sword,              itm_ragged_outfit,          itm_hide_boots,                             ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008038001e54c135a945c91],
##  ["merchant_6", "merchant_6", "merchant_6", tf_hero,               0,0, fac_kingdom_1,[itm_saddle_horse,      itm_scimitar,           itm_leather_jerkin,         itm_leather_boots,                          ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000000248e01e54c1b5a945c91],
##  ["merchant_7", "merchant_7_F", "merchant_7_F",tf_hero|tf_female,  0,0, fac_kingdom_2,[itm_hunter,            itm_arming_sword,       itm_padded_leather,         itm_blue_hose,                              ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000004200601c98ad39c97557a],
##  ["merchant_8", "merchant_8", "merchant_8", tf_hero,               0,0, fac_kingdom_3,[itm_saddle_horse,      itm_nordic_sword,       itm_light_leather,          itm_leather_boots,          itm_woolen_hood],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x00000000001095ce01d6aad3a497557a],
##  ["merchant_9", "merchant_9", "merchant_9", tf_hero,               0,0, fac_kingdom_4,[itm_saddle_horse,      itm_sword,              itm_padded_leather,         itm_hide_boots,                             ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000010519601ec26ae99898697],
##  ["merchant_10","merchant_10","merchant_10",tf_hero,               0,0, fac_merchants,[itm_hunter,             itm_bastard_sword,      itm_light_leather,          itm_woolen_hose,                            ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x00000000000884c401f6837d3294e28a],
##  ["merchant_11","merchant_11","merchant_11",tf_hero,               0,0, fac_merchants,[itm_saddle_horse,       itm_sword,              itm_leather_jacket,         itm_woolen_hose,                            ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x00000000000c450501e289dd2c692694],
##  ["merchant_12","merchant_12","merchant_12",tf_hero,               0,0, fac_merchants,[itm_hunter,             itm_falchion,           itm_leather_jerkin,         itm_hide_boots,                             ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x00000000000c660a01e5af3cb2763401],
##  ["merchant_13","merchant_13","merchant_13",tf_hero,               0,0, fac_merchants,[itm_sumpter_horse,      itm_nordic_sword,       itm_padded_leather,         itm_leather_boots,                          ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x00000000001001d601ec912a89e4d534],
##  ["merchant_14","merchant_14","merchant_14",tf_hero,               0,0, fac_merchants,[itm_courser,            itm_bastard_sword,      itm_light_leather,          itm_hide_boots,                             ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000004335601ea2c04a8b6a394],
##  ["merchant_15","merchant_15","merchant_15",tf_hero,               0,0, fac_merchants,[itm_saddle_horse,       itm_sword,              itm_padded_leather,         itm_woolen_hose,            itm_fur_hat],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008358e01dbf27b6436089d],
##  ["merchant_16","merchant_16_F","merchant_16_F",tf_hero|tf_female, 0,0, fac_merchants,[itm_hunter,             itm_bastard_sword,      itm_light_leather,          itm_hide_boots,                             ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x00000000000c300101db0b9921494add],
##  ["merchant_17","merchant_17","merchant_17",tf_hero,               0,0, fac_merchants,[itm_saddle_horse,       itm_sword,              itm_leather_jacket,         itm_blue_hose,                              ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008740f01e945c360976a0a],
##  ["merchant_18","merchant_18","merchant_18",tf_hero,               0,0, fac_merchants,[itm_saddle_horse,       itm_nordic_sword,       itm_padded_leather,         itm_leather_boots,                          ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008020c01fc2db3b4c97685],
##  ["merchant_19","merchant_19","merchant_19",tf_hero,               0,0, fac_merchants,[itm_saddle_horse,       itm_falchion,           itm_leather_jerkin,         itm_woolen_hose,                            ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000008118301f02af91892725b],
##  ["merchant_20","merchant_20_F","merchant_20_F",tf_hero|tf_female, 0,0, fac_merchants,[itm_courser,            itm_arming_sword,       itm_padded_leather,         itm_leather_boots,                          ],              def_attrib|level(15),wp(100),knows_inventory_management_10, 0x000000000010500401f6837d27688212],

  
#Seneschals
  ["town_1_seneschal","{!}Town 1 Seneschal","{!}Town 1 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k4_npc_civ_navy_captain_coat, itm_k4_npc_civ_tricorne_a, itm_k4_wh_mariner_boots_indigo],def_attrib|level(2),wp(20),knows_common,0x00000000000c218501ef4f5d2ccb0026],
  ["town_2_seneschal","{!}Town 2 Seneschal","{!}Town 2 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k4_npc_civ_slate_captain_coat, itm_k4_npc_civ_tricorne_a, itm_k4_wh_mariner_boots_indigo],def_attrib|level(2),wp(20),knows_common,0x00000000000c03cc01cc34a9a467fdfd],
  ["town_3_seneschal","{!}Town 3 Seneschal","{!}Town 3 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000c500e01dbb2115a55f3cd],
  ["town_4_seneschal","{!}Town 4 Seneschal","{!}Town 4 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008035201e6eebaf3f3eb2b],
  ["town_5_seneschal","{!}Town 5 Seneschal","{!}Town 5 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ve_srb_infantry3, itm_ve_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x000000000000249101e7898999ac54c6],
  ["town_6_seneschal","{!}Town 6 Seneschal","{!}Town 6 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000000010360b01cef8b57553d34e],
  ["town_7_seneschal","{!}Town 7 Seneschal","{!}Town7 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000000000018101f9487aa831dce4],
  ["town_8_seneschal","{!}Town 8 Seneschal","{!}Town 8 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_vaeg_wg_colonel_coat, itm_vaeg_papakha_colonel, itm_vaeg_black_cav_boots],def_attrib|level(2),wp(20),knows_common,0x000000000004715201ea236c60a2bcae],
  ["town_9_seneschal","{!}Town 9 Seneschal","{!}Town 9 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_vaeg_hetman_cherkeska, itm_vaeg_hetman_papakha, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000440c601e1cd45cfb38550],
  ["town_10_seneschal","{!}Town 10 Seneschal","{!}Town 10 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_blk, itm_kherg_civ_tophat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x000000000010230c01ef41badb50465e],
  ["town_11_seneschal","{!}Town 11 Seneschal","{!}Town 11 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ve_lou_general, itm_vaeg_rotm_cap, itm_vaeg_black_cav_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008061301fb89acfb95332f],
  ["town_12_seneschal","{!}Town 12 Seneschal","{!}Town 12 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k4_npc_civ_mahogany_captain_coat, itm_k4_npc_civ_tricorne_a, itm_k4_wh_mariner_boots_indigo],def_attrib|level(2),wp(20),knows_common,0x00000000000c13ce01dc4723ab936c82],
  ["town_13_seneschal","{!}Town 13 Seneschal","{!}Town 13 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_gothic_hv_vampire_suit1, itm_leather_cap, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008548e01d952a9b25d6d5a],
  ["town_14_seneschal","{!}Town 14 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_blk, itm_kherg_civ_tophat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x000000000004728b01c293c694944b05],
  ["town_15_seneschal","{!}Town 15 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer, itm_ve_baf_hat1, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(20),knows_common,0x000000000004728b01c293c694944b05],
  ["town_16_seneschal","{!}Town 16 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000000004728b01c293c694944b05],
  ["town_17_seneschal","{!}Town17 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_blk, itm_kherg_civ_tophat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x000000000004728b01c293c694944b05],
  ["town_18_seneschal","{!}Town 18 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_blk, itm_kherg_civ_tophat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x000000000004728b01c293c694944b05],
  ["town_19_seneschal", "Town 18 Seneschal", "Town 14 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["town_20_seneschal", "Town 18 Seneschal", "Town 14 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["town_21_seneschal", "Town 18 Seneschal", "Town 14 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["town_22_seneschal", "Town 18 Seneschal", "Town 14 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],

  ["castle_1_seneschal","{!}Castle 1 Seneschal","{!}Castle 1 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x000000000010360b01cef8b57553d34e],
  ["castle_2_seneschal", "{!}Castle 2 Seneschal", "{!}Castle 2 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_nomad_armor,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000008061301fb89acfb95332f],
  ["castle_3_seneschal", "{!}Castle 3 Seneschal", "{!}Castle 3 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,        itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x000000000008548e01d952a9b25d6d5a],
  ["castle_4_seneschal", "{!}Castle 4 Seneschal", "{!}Castle 4 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_linen_tunic,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000004715201ea236c60a2bcae],
  ["castle_5_seneschal", "{!}Castle 5 Seneschal", "{!}Castle 5 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_leather_jerkin,        itm_hide_boots],    def_attrib|level(2),wp(20),knows_common, 0x00000000000c500e01dbb2115a55f3cd],
  ["castle_6_seneschal", "{!}Castle 6 Seneschal", "{!}Castle 6 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_coarse_tunic,          itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x00000000000c03cc01cc34a9a467fdfd],
  ["castle_7_seneschal", "{!}Castle 7 Seneschal", "{!}Castle 7 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_blue_gambeson,         itm_blue_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000c13ce01dc4723ab936c82],
  ["castle_8_seneschal", "{!}Castle 8 Seneschal", "{!}Castle 8 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,        itm_hide_boots],    def_attrib|level(2),wp(20),knows_common, 0x00000000000c218501ef4f5d2ccb0026],
  ["castle_9_seneschal","{!}Castle 9 Seneschal","{!}Castle 9 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008035201e6eebaf3f3eb2b],
  ["castle_10_seneschal", "{!}Castle 10 Seneschal", "{!}Castle 10 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,    itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000440c601e1cd45cfb38550],
  ["castle_11_seneschal", "{!}Castle 11 Seneschal", "{!}Castle 11 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,    itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000440c601e1cd45cfb38550],
  ["castle_12_seneschal", "{!}Castle 2 Seneschal", "{!}Castle 2 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_nomad_armor,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000008061301fb89acfb95332f],
  ["castle_13_seneschal", "{!}Castle 3 Seneschal", "{!}Castle 3 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,        itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x000000000008548e01d952a9b25d6d5a],
  ["castle_14_seneschal","{!}Castle 4 Seneschal","{!}Castle 4 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x000000000004715201ea236c60a2bcae],
  ["castle_15_seneschal","{!}Castle 5 Seneschal","{!}Castle 5 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000c500e01dbb2115a55f3cd],
  ["castle_16_seneschal","{!}Castle 6 Seneschal","{!}Castle 6 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000c03cc01cc34a9a467fdfd],
  ["castle_17_seneschal", "{!}Castle 7 Seneschal", "{!}Castle 7 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_blue_gambeson,         itm_blue_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000c13ce01dc4723ab936c82],
  ["castle_18_seneschal", "{!}Castle 8 Seneschal", "{!}Castle 8 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,        itm_hide_boots],    def_attrib|level(2),wp(20),knows_common, 0x00000000000c218501ef4f5d2ccb0026],
  ["castle_19_seneschal", "{!}Castle 9 Seneschal", "{!}Castle 9 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_leather_jacket,        itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x000000000008035201e6eebaf3f3eb2b],
  ["castle_20_seneschal", "{!}Castle 20 Seneschal", "{!}Castle 20 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,    itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000440c601e1cd45cfb38550],
  ["castle_21_seneschal","{!}Castle 11 Seneschal","{!}Castle 11 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000440c601e1cd45cfb38550],
  ["castle_22_seneschal", "{!}Castle 2 Seneschal", "{!}Castle 2 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_nomad_armor,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000008061301fb89acfb95332f],
  ["castle_23_seneschal", "{!}Castle 3 Seneschal", "{!}Castle 3 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,        itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x000000000008548e01d952a9b25d6d5a],
  ["castle_24_seneschal", "{!}Castle 4 Seneschal", "{!}Castle 4 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_linen_tunic,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000004715201ea236c60a2bcae],
  ["castle_25_seneschal", "{!}Castle 5 Seneschal", "{!}Castle 5 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_leather_jerkin,        itm_hide_boots],    def_attrib|level(2),wp(20),knows_common, 0x00000000000c500e01dbb2115a55f3cd],
  ["castle_26_seneschal", "{!}Castle 6 Seneschal", "{!}Castle 6 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_coarse_tunic,          itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x00000000000c03cc01cc34a9a467fdfd],
  ["castle_27_seneschal", "{!}Castle 7 Seneschal", "{!}Castle 7 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_blue_gambeson,         itm_blue_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000c13ce01dc4723ab936c82],
  ["castle_28_seneschal","{!}Castle 8 Seneschal","{!}Castle 8 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x00000000000c218501ef4f5d2ccb0026],
  ["castle_29_seneschal", "{!}Castle 9 Seneschal", "{!}Castle 9 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_leather_jacket,        itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x000000000008035201e6eebaf3f3eb2b],
  ["castle_30_seneschal", "{!}Castle 20 Seneschal", "{!}Castle 20 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,    itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000440c601e1cd45cfb38550],
  ["castle_31_seneschal", "{!}Castle 11 Seneschal", "{!}Castle 11 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,    itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000440c601e1cd45cfb38550],
  ["castle_32_seneschal", "{!}Castle 2 Seneschal", "{!}Castle 2 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_nomad_armor,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000008061301fb89acfb95332f],
  ["castle_33_seneschal","{!}Castle 3 Seneschal","{!}Castle 3 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer_2, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x000000000008548e01d952a9b25d6d5a],
  ["castle_34_seneschal", "{!}Castle 4 Seneschal", "{!}Castle 4 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_linen_tunic,           itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x000000000004715201ea236c60a2bcae],
  ["castle_35_seneschal", "{!}Castle 5 Seneschal", "{!}Castle 5 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_leather_jerkin,        itm_hide_boots],    def_attrib|level(2),wp(20),knows_common, 0x00000000000c500e01dbb2115a55f3cd],
  ["castle_36_seneschal", "{!}Castle 6 Seneschal", "{!}Castle 6 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_coarse_tunic,          itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x00000000000c03cc01cc34a9a467fdfd],
  ["castle_37_seneschal", "{!}Castle 7 Seneschal", "{!}Castle 7 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_blue_gambeson,         itm_blue_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000c13ce01dc4723ab936c82],
  ["castle_38_seneschal", "{!}Castle 8 Seneschal", "{!}Castle 8 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,        itm_hide_boots],    def_attrib|level(2),wp(20),knows_common, 0x00000000000c218501ef4f5d2ccb0026],
  ["castle_39_seneschal", "{!}Castle 9 Seneschal", "{!}Castle 9 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_leather_jacket,        itm_leather_boots], def_attrib|level(2),wp(20),knows_common, 0x000000000008035201e6eebaf3f3eb2b],
  ["castle_40_seneschal", "{!}Castle 20 Seneschal", "{!}Castle 20 Seneschal", tf_hero|tf_is_merchant, 0,reserved,  fac_neutral,[itm_padded_leather,    itm_woolen_hose],   def_attrib|level(2),wp(20),knows_common, 0x00000000000440c601e1cd45cfb38550],
  ["castle_41_seneschal", "Castle 41 Seneschal", "{!}Castle 41 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_42_seneschal", "Castle 42 Seneschal", "{!}Castle 42 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_43_seneschal", "Castle 43 Seneschal", "{!}Castle 43 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_44_seneschal", "Castle 44 Seneschal", "{!}Castle 44 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_45_seneschal", "Castle 45 Seneschal", "{!}Castle 45 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_46_seneschal", "Castle 46 Seneschal", "{!}Castle 46 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_47_seneschal", "Castle 47 Seneschal", "{!}Castle 47 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],
  ["castle_48_seneschal", "Castle 48 Seneschal", "{!}Castle 48 Seneschal", tf_is_merchant|tf_hero, 0, reserved, fac_neutral, [itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_7|agi_5|int_4|cha_4|level(2), wpex(30, 22, 21, 25,30,28), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x4728b01c293c694944b05, 0x0],

#Arena Masters
  ["town_1_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_1_arena|entry(52),reserved,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_k4_wh_mariner_hat_a, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_2_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_2_arena|entry(52),reserved,fac_commoners,
   [itm_ext_be_clothes_urban_male8, itm_k4_wh_mariner_hat_a, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_3_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_3_arena|entry(52),reserved,fac_commoners,
   [itm_inns_pc_mlk_leather_uniform, itm_inns_be_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_4_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_4_arena|entry(52),reserved,fac_commoners,
   [itm_k5_npc_civ_executioner_coat, itm_k5_inq_puritan_masked_hat_b, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_5_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_5_arena|entry(52),reserved,fac_commoners,
   [itm_bw_sp_union_uniform_sergeant, itm_inns_be_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_6_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_6_arena|entry(52),reserved,fac_commoners,
   [itm_k5_npc_civ_executioner_coat, itm_k5_inq_puritan_masked_hat_b, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_7_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_7_arena|entry(52),reserved,fac_commoners,
   [itm_k5_npc_civ_executioner_coat, itm_k5_inq_puritan_masked_hat_b, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_8_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_8_arena|entry(52),reserved,fac_commoners,
   [itm_vaeg_cossack_uryadnik, itm_vaeg_papakha_black, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_9_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_9_arena|entry(52),reserved,fac_commoners,
   [itm_vaeg_wg_dragoon_coat, itm_vaeg_cossack_cap, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_10_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_10_arena|entry(52),reserved,fac_commoners,
   [itm_kherg_civ_gunslinger_red, itm_kherg_civ_hat_bandit, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_11_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_11_arena|entry(52),reserved,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_vaeg_kuchma_fur, itm_vaeg_black_cav_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_12_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_12_arena|entry(52),reserved,fac_commoners,
   [itm_ext_be_clothes_urban_male8, itm_k4_wh_mariner_hat_a, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_13_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_13_arena|entry(52),reserved,fac_commoners,
   [itm_vaeg_wg_rotm_coat, itm_vaeg_rotm_cap, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_14_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_14_arena|entry(52),reserved,fac_commoners,
   [itm_kherg_civ_gunslinger_red, itm_kherg_civ_hat_bandit, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_15_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_15_arena|entry(52),reserved,fac_commoners,
   [itm_bw_sp_union_uniform_yeoman, itm_ve_civilian_hat4, itm_ankle_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_16_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_16_arena|entry(52),reserved,fac_commoners,
   [itm_k5_npc_civ_executioner_coat, itm_k5_inq_puritan_masked_hat_b, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_17_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_17_arena|entry(52),reserved,fac_commoners,
   [itm_kherg_civ_gunslinger_red, itm_kherg_civ_hat_bandit, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_18_arena_master","Tournament Master","{!}Tournament Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_18_arena|entry(52),reserved,fac_commoners,
   [itm_kherg_civ_gunslinger_red, itm_kherg_civ_hat_bandit, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,man_face_older_2],
  ["town_19_arena_master", "Tournament Master", "Tournament Master", tf_incorporeal_male|tf_randomize_face|tf_hero, scn_town_19_arena|entry(52), reserved, fac_commoners, [itm_brollachanhead], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 27, 27, 23,25,23), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["town_20_arena_master", "Tournament Master", "Tournament Master", tf_incorporeal_male|tf_randomize_face|tf_hero, scn_town_20_arena|entry(52), reserved, fac_commoners, [itm_brollachanhead], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 27, 27, 23,25,23), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["town_21_arena_master", "Tournament Master", "Tournament Master", tf_incorporeal_male|tf_randomize_face|tf_hero, scn_town_21_arena|entry(52), reserved, fac_commoners, [itm_brollachanhead], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 27, 27, 23,25,23), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["town_22_arena_master", "Tournament Master", "Tournament Master", tf_incorporeal_male|tf_randomize_face|tf_hero, scn_town_22_arena|entry(52), reserved, fac_commoners, [itm_brollachanhead], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 27, 27, 23,25,23), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x2000000000000000000000, 0x20010000001fffffffffff],



# Underground 

##  ["town_1_crook","Town 1 Crook","Town 1 Crook",tf_hero,                0,0, fac_neutral,[itm_linen_tunic,        itm_leather_boots       ],def_attrib|level(2),wp(20),knows_inventory_management_10, 0x000000000004428401f46e44a27144e3],
##  ["town_2_crook","Town 2 Crook","Town 2 Crook",tf_hero|tf_female,      0,0, fac_neutral,[itm_lady_dress_ruby,    itm_turret_hat_ruby     ],def_attrib|level(2),wp(20),knows_inventory_management_10, 0x000000000004300101c36db6db6db6db],
##  ["town_3_crook","Town 3 Crook","Town 3 Crook",tf_hero,                0,0, fac_neutral,[itm_leather_apron,      itm_hide_boots          ],def_attrib|level(2),wp(20),knows_inventory_management_10, 0x00000000000c530701f17944a25164e1],
##  ["town_4_crook","Town 4 Crook","Town 4 Crook",tf_hero,                0,0, fac_neutral,[itm_coarse_tunic,       itm_hide_boots          ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x00000000000c840501f36db6db7134db],
##  ["town_5_crook","Town 5 Crook","Town 5 Crook",tf_hero,                0,0, fac_neutral,[itm_red_gambeson,       itm_blue_hose           ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x00000000000c000601f36db6db7134db],
##  ["town_6_crook","Town 6 Crook","Town 6 Crook",tf_hero,                0,0, fac_neutral,[itm_coarse_tunic,       itm_hide_boots          ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x00000000000c10c801db6db6dd7598aa],
##  ["town_7_crook","Town 7 Crook","Town 7 Crook",tf_hero|tf_female,      0,0, fac_neutral,[itm_woolen_dress,       itm_woolen_hood         ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x000000000010214101de2f64db6db58d],
##  
##  ["town_8_crook","Town 8 Crook","Town 8 Crook",tf_hero,                0,0, fac_neutral,[itm_leather_jacket,     itm_leather_boots       ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x000000000010318401c96db4db6db58d],
##  ["town_9_crook","Town 9 Crook","Town 9 Crook",tf_hero,                0,0, fac_neutral,[itm_linen_tunic,        itm_hide_boots          ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x000000000008520501f16db4db6db58d],
##  ["town_10_crook","Town 10 Crook","Town 10 Crook",tf_hero,             0,0, fac_neutral,[itm_coarse_tunic,      itm_nomad_boots         ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x000000000008600701f35144db6db8a2],
##  ["town_11_crook","Town 11 Crook","Town 11 Crook",tf_hero|tf_female,   0,0, fac_neutral,[itm_blue_dress,        itm_wimple_with_veil    ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x000000000008408101f386c4db4dd514],
##  ["town_12_crook","Town 12 Crook","Town 12 Crook",tf_hero,             0,0, fac_neutral,[itm_coarse_tunic,      itm_hide_boots          ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x00000000000870c501f386c4f34dbaa1],
##  ["town_13_crook","Town 13 Crook","Town 13 Crook",tf_hero,             0,0, fac_neutral,[itm_blue_gambeson,     itm_nomad_boots         ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x00000000000c114901f245caf34dbaa1],
##  ["town_14_crook","Town 14 Crook","Town 14 Crook",tf_hero|tf_female,   0,0, fac_neutral,[itm_woolen_dress,      itm_turret_hat_ruby     ],def_attrib|level(5),wp(20),knows_inventory_management_10, 0x00000000001021c001f545a49b6eb2bc],

# Armor Merchants
  #arena_masters_end = zendar_armorer

  ["town_1_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_2_armorer","Armorer","{!}Armorer",tf_hero|tf_female|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_k4_lady_dress_fisher_a, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000001940c3006019c925165d1129b00000000001d13240000000000000000],
  ["town_3_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_mechanic_red, itm_inns_bw_upgrade_goggle, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_4_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_5_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic_blue, itm_bw_sp_upgrade_sand_goggle, itm_ankle_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_6_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_7_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_8_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_wg_veteran_coat, itm_vaeg_kubanka_black, itm_vaeg_infantry_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_9_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_blouse_b, itm_vaeg_kubanka_gray, itm_vaeg_civ_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_10_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_ab, itm_kherg_civ_campaign_blk, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_11_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_vaeg_papakha_black_fur, itm_vaeg_infantry_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_12_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_13_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_cossack_tunic, itm_inns_pc_mlk_pyro_off1, itm_vaeg_cossack_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_14_armorer","Armorer","{!}Armorer",tf_hero|tf_female|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_lady_col_crimson, itm_kherg_lady_hat1_crimson, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,0x00000001a700300265cb6db15d6db6da00000000001f82180000000000000000],
  ["town_15_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic_brown, itm_inns_bw_upgrade_goggle, itm_leather_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_16_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male8, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_17_armorer","Armorer","{!}Armorer",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_ab, itm_kherg_civ_campaign_blk, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_18_armorer","Armorer","{!}Armorer",tf_hero|tf_female|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_lady_urban_sage, itm_kherg_lady_hat1_crimson, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,0x0000000180102006124925124928924900000000001c92890000000000000000],
  ["town_19_armorer", "Armorer", "Armorer", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_7|agi_5|int_4|cha_4|level(5), wpex(23, 29, 24, 26,21,23), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["town_20_armorer", "Armorer", "Armorer", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_7|agi_5|int_4|cha_4|level(5), wpex(23, 29, 24, 26,21,23), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["town_21_armorer", "Armorer", "Armorer", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_7|agi_5|int_4|cha_4|level(5), wpex(23, 29, 24, 26,21,23), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["town_22_armorer", "Armorer", "Armorer", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_7|agi_5|int_4|cha_4|level(5), wpex(23, 29, 24, 26,21,23), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],

# Weapon merchants

  ["town_1_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_female|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_k4_lady_gown_storm_grey, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000001bf1000061db6d75db6b6dbad00000000001c92890000000000000000],
  ["town_2_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_3_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic, itm_inns_bw_upgrade_goggle, itm_ankle_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_4_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_5_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic_green, itm_bw_sp_upgrade_sand_goggle, itm_leather_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_6_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_7_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male8, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_8_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_female|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_fem_komissar_grey, itm_vaeg_fem_hat_brown, itm_vaeg_fem_shoes],def_attrib|level(5),wp(20),knows_inventory_management_10,0x00000001af1030025b6eb6dd6db6dd6d00000000001eedae0000000000000000],
  ["town_9_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_wg_veteran_coat, itm_vaeg_papakha_black_fur, itm_vaeg_infantry_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_10_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_sheriff_jacket_a, itm_kherg_civ_hat_brn, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_11_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_coat_b, itm_vaeg_cossack_cap, itm_vaeg_cossack_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_12_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_13_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_cossack_tunic, itm_inns_pc_mlk_pyro_off2, itm_vaeg_infantry_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_14_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_sheriff_jacket_a, itm_kherg_civ_hat_brn, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_15_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_mechanic_red, itm_inns_bw_upgrade_goggle, itm_ankle_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_16_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_17_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_sheriff_jacket_a, itm_kherg_civ_hat_brn, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_18_weaponsmith","Weaponsmith","{!}Weaponsmith",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_sheriff_jacket_a, itm_kherg_civ_hat_brn, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,mercenary_face_1,mercenary_face_2],
  ["town_19_weaponsmith", "Weaponsmith", "Weaponsmith", tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(27, 21, 26, 30,24,29), knows_inventory_management_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_20_weaponsmith", "Weaponsmith", "Weaponsmith", tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(27, 21, 26, 30,24,29), knows_inventory_management_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_21_weaponsmith", "Weaponsmith", "Weaponsmith", tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(27, 21, 26, 30,24,29), knows_inventory_management_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_22_weaponsmith", "Weaponsmith", "Weaponsmith", tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(27, 21, 26, 30,24,29), knows_inventory_management_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],

#Tavern keepers

  ["town_1_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_1_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_2_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_2_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_3_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_3_tavern|entry(9),0,fac_commoners,
   [itm_ve_clothes_urban_male2, itm_inns_be_civilian_hat3, itm_ankle_boots],def_attrib|level(2),wp(20),knows_common,0x000000002008000148a28f2a54aa391c00000000001e46d10000000000000000],
  ["town_4_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_4_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_ve_civilian_hat1, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_5_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_5_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_ve_civilian_hat1, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_6_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_6_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x0000000140081004389591941379b8d100000000001e63150000000000000000],
  ["town_7_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_7_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_urban_dress3, itm_k5_lady_sister_veil_a, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x0000000090081005471c91c8aa2a130b00000000001d48a40000000000000000],
  ["town_8_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_8_tavern|entry(9),0,fac_commoners,
   [itm_vaeg_civ_coat_a, itm_vaeg_civ_fura_b, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_9_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_9_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_urban_dress3, itm_vaeg_fem_kerchief, itm_vaeg_fem_shoes],def_attrib|level(2),wp(20),knows_common,0x00000000a00800033ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["town_10_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_10_tavern|entry(9),0,fac_commoners,
   [itm_kherg_lady_ranch_plaid, itm_kherg_lady_hat1_cream, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x0000000180103006124925124928924900000000001c92890000000000000000],
  ["town_11_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_11_tavern|entry(9),0,fac_commoners,
   [itm_vaeg_fem_dress_green, itm_vaeg_fem_hat_green, itm_vaeg_fem_shoes],def_attrib|level(2),wp(20),knows_common,0x000000002a0c200348a28f2a54aa391c00000000001e46d10000000000000000],
  ["town_12_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_12_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_13_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_13_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_urban_dress4, itm_vaeg_fem_kerchief, itm_vaeg_fem_shoes],def_attrib|level(2),wp(20),knows_common,0x000000056e082002471c91c8aa2a130b00000000001d48a40000000000000000],
  ["town_14_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_14_tavern|entry(9),0,fac_commoners,
   [itm_kherg_civ_gunslinger_wht, itm_kherg_civ_campaign_brn, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_15_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_15_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_urban_dress4, itm_dac_female_hood, itm_ankle_boots],def_attrib|level(2),wp(20),knows_common,0x000000019b083005389591941379b8d100000000001e63150000000000000000],
  ["town_16_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_16_tavern|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_ve_civilian_hat1, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_17_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_17_tavern|entry(9),0,fac_commoners,
   [itm_kherg_lady_urban_ivory, itm_kherg_lady_hat1_cream, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x00000000320c30023ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["town_18_tavernkeeper","Tavern_Keeper","{!}Tavern_Keeper",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_18_tavern|entry(9),0,fac_commoners,
   [itm_kherg_civ_gunslinger_wht, itm_kherg_civ_campaign_brn, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,mercenary_face_1,mercenary_face_2],
  ["town_19_tavernkeeper", "Tavern Keeper", "Tavern Keeper", tf_randomize_face|tf_hero, scn_town_19_tavern|entry(9), 0, fac_commoners, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(28, 26, 26, 29,27,22), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_20_tavernkeeper", "Tavern Keeper", "Tavern Keeper", tf_randomize_face|tf_hero, scn_town_20_tavern|entry(9), 0, fac_commoners, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(28, 26, 26, 29,27,22), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_21_tavernkeeper", "Tavern Keeper", "Tavern Keeper", tf_randomize_face|tf_hero, scn_town_21_tavern|entry(9), 0, fac_commoners, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(28, 26, 26, 29,27,22), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_22_tavernkeeper", "Tavern Keeper", "Tavern Keeper", tf_randomize_face|tf_hero, scn_town_22_tavern|entry(9), 0, fac_commoners, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(28, 26, 26, 29,27,22), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],

#Goods Merchants

  ["town_1_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_1_store|entry(9),0,fac_commoners,
   [itm_k4_npc_harbor_overcoat, itm_k4_npc_mariner_cap, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_2_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_2_store|entry(9),0,fac_commoners,
   [itm_k4_npc_harbor_overcoat, itm_k4_npc_mariner_cap, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_3_merchant","Merchant","{!}Merchant",tf_female|tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_3_store|entry(9),0,fac_commoners,
   [itm_inns_pc_mlk_coat_gr, itm_ve_civilian_hat3b, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000008ec0820062ce4d246b38e632e00000000001d52910000000000000000],
  ["town_4_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_4_store|entry(9),0,fac_commoners,
   [itm_k5_lady_puritan_dress_a, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_5_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_5_store|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_ve_civilian_hat1, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_6_merchant","Merchant","{!}Merchant",tf_female|tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_6_store|entry(9),0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000001940c3006019c925165d1129b00000000001d13240000000000000000],
  ["town_7_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_7_store|entry(9),0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_8_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_8_store|entry(9),0,fac_commoners,
   [itm_vaeg_civ_coat_c, itm_vaeg_civ_bowler, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_9_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_9_store|entry(9),0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_vaeg_civ_fura, itm_vaeg_black_cav_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_10_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_10_store|entry(9),0,fac_commoners,
   [itm_kherg_civ_tailcoat_brn, itm_kherg_civ_hat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_11_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_11_store|entry(9),0,fac_commoners,
   [itm_vaeg_civ_coat_b, itm_vaeg_kuchma_fur, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_12_merchant","Merchant","{!}Merchant",tf_female|tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots,scn_town_12_store|entry(9),0,fac_commoners,
   [itm_k4_lady_dress_fisher_b, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000001a700300265cb6db15d6db6da00000000001f82180000000000000000],
  ["town_13_merchant","Merchant","{!}Merchant",tf_female|tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_13_store|entry(9),0,fac_commoners,
   [itm_vaeg_fem_noble_brown, itm_vaeg_fem_hat_a, itm_vaeg_fem_shoes],def_attrib|level(2),wp(20),knows_inventory_management_10,0x0000000180102006124925124928924900000000001c92890000000000000000],
  ["town_14_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_14_store|entry(9),0,fac_commoners,
   [itm_kherg_civ_tailcoat_brn, itm_kherg_civ_hat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_15_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_15_store|entry(9),0,fac_commoners,
   [itm_bw_sp_union_uniform_officer, itm_ve_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_16_merchant","Merchant","{!}Merchant",tf_female|tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_16_store|entry(9),0,fac_commoners,
   [itm_k5_lady_puritan_dress_a, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000001bf1000061db6d75db6b6dbad00000000001c92890000000000000000],
  ["town_17_merchant","Merchant","{!}Merchant",tf_female|tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_17_store|entry(9),0,fac_commoners,
   [itm_kherg_lady_col_navy, itm_kherg_lady_hat2_navy, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,0x00000001af1030025b6eb6dd6db6dd6d00000000001eedae0000000000000000],
  ["town_18_merchant","Merchant","{!}Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,scn_town_18_store|entry(9),0,fac_commoners,
   [itm_kherg_civ_tailcoat_brn, itm_kherg_civ_hat_blk, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_19_merchant", "Merchant", "Merchant", tf_randomize_face|tf_is_merchant|tf_hero, scn_town_19_store|entry(9), 0, fac_commoners, [itm_patchhead, itm_patchbody, itm_patchfeet, itm_patchhands], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 21, 26, 21,22,25), knows_inventory_management_10, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["town_20_merchant", "Merchant", "Merchant", tf_randomize_face|tf_is_merchant|tf_hero, scn_town_20_store|entry(9), 0, fac_commoners, [itm_patchhead, itm_patchbody, itm_patchfeet, itm_patchhands], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 21, 26, 21,22,25), knows_inventory_management_10, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["town_21_merchant", "Merchant", "Merchant", tf_randomize_face|tf_is_merchant|tf_hero, scn_town_21_store|entry(9), 0, fac_commoners, [itm_patchhead, itm_patchbody, itm_patchfeet, itm_patchhands], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 21, 26, 21,22,25), knows_inventory_management_10, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["town_22_merchant", "Merchant", "Merchant", tf_randomize_face|tf_is_merchant|tf_hero, scn_town_22_store|entry(9), 0, fac_commoners, [itm_patchhead, itm_patchbody, itm_patchfeet, itm_patchhands], str_7|agi_5|int_4|cha_4|level(2), wpex(23, 21, 26, 21,22,25), knows_inventory_management_10, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],

  ["salt_mine_merchant","Barezan","Barezan",                tf_hero|tf_is_merchant, scn_salt_mine|entry(1),0, fac_commoners,        [itm_leather_apron, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10, 0x00000000000c528601ea69b6e46dbdb6],

# Horse Merchants

  ["town_1_horse_merchant","Horse Merchant","{!}Town 1 Horse Merchant",tf_hero|tf_is_merchant|tf_female|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_k4_lady_gown_kelp_green, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,0x000000002008000148a28f2a54aa391c00000000001e46d10000000000000000],
  ["town_2_horse_merchant","Horse Merchant","{!}Town 2 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_k4_wh_mariner_hat_b, itm_k4_wh_wader_boots_russet],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_3_horse_merchant","Horse Merchant","{!}Town 3 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_union_uniform_cavalry, itm_ve_civilian_hat4c, itm_leather_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_4_horse_merchant","Horse Merchant","{!}Town 4 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male8, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_5_horse_merchant","Horse Merchant","{!}Town 5 Horse Merchant",tf_hero|tf_is_merchant|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_pc_mlk_leather_uniform, itm_ve_civilian_hat4d, itm_leather_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,0x0000000140081004389591941379b8d100000000001e63150000000000000000],
  ["town_6_horse_merchant","Horse Merchant","{!}Town 6 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_dac_black_hood, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_7_horse_merchant","Horse Merchant","{!}Town 7 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male6, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_8_horse_merchant","Horse Merchant","{!}Town 8 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_wg_dragoon_coat, itm_vaeg_papakha_black_fur, itm_vaeg_cossack_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_9_horse_merchant","Horse Merchant","{!}Town 9 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_cossack_tunic, itm_vaeg_kuchma_fur, itm_vaeg_cossack_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_10_horse_merchant","Horse Merchant","{!}Town 10 Horse Merchant",tf_hero|tf_is_merchant|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_lady_outlaw_denim, itm_kherg_lady_hat2_cream, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,0x0000000090081005471c91c8aa2a130b00000000001d48a40000000000000000],
  ["town_11_horse_merchant","Horse Merchant","{!}Town 11 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male7, itm_vaeg_rotm_cap, itm_vaeg_black_cav_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_12_horse_merchant","Horse Merchant","{!}Town 12 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male8, itm_k4_wh_mariner_hat_b, itm_k4_wh_wader_boots_russet],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_13_horse_merchant","Horse Merchant","{!}Town 13 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_cossack_uryadnik, itm_vaeg_civ_fura_b, itm_vaeg_civ_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_14_horse_merchant","Horse Merchant","{!}Town 14 Horse Merchant",tf_hero|tf_is_merchant|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_lady_ranch_tan, itm_kherg_lady_hat2_navy, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,0x00000000a00800033ce23a145a8f27a300000000001ea6dc0000000000000000],
  ["town_15_horse_merchant","Horse Merchant","{!}Town 15 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_pc_mlk_trench, itm_inns_be_civilian_hat2, itm_ankle_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_16_horse_merchant","Horse Merchant","{!}Town 16 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_urban_male5, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_17_horse_merchant","Horse Merchant","{!}Town 17 Horse Merchant",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_civ_gunslinger_bst, itm_kherg_civ_hat_grey, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,man_face_young_1,man_face_older_2],
  ["town_18_horse_merchant","Horse Merchant","{!}Town 18 Horse Merchant",tf_hero|tf_is_merchant|tf_female|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_lady_col_ochre, itm_kherg_lady_hat2_cream, itm_kherg_cowboy_boots],def_attrib|level(5),wp(20),knows_inventory_management_10,0x0000000180103006124925124928924900000000001c92890000000000000000],
  ["town_19_horse_merchant", "Horse Merchant", "Town 18 Horse Merchant", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(21, 25, 27, 26,25,31), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["town_20_horse_merchant", "Horse Merchant", "Town 18 Horse Merchant", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(21, 25, 27, 26,25,31), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["town_21_horse_merchant", "Horse Merchant", "Town 18 Horse Merchant", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(21, 25, 27, 26,25,31), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["town_22_horse_merchant", "Horse Merchant", "Town 18 Horse Merchant", tf_female|tf_randomize_face|tf_is_merchant|tf_hero, 0, 0, fac_commoners, [itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_7|agi_5|int_4|cha_4|level(5), wpex(21, 25, 27, 26,25,31), knows_inventory_management_10, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],


#Town Mayors    #itm_courtly_outfit itm_gambeson itm_blue_gambeson itm_red_gambeson itm_nobleman_outfit itm_rich_outfit
  ["town_1_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k4_npc_civ_baron_frock_coat, itm_k4_npc_civ_tricorne_b, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_2_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k4_npc_civ_baron_frock_coat, itm_k4_npc_civ_tricorne_b, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_3_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_noble, itm_ve_civilian_hat1, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_4_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_executioner_coat, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_5_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_entenaii_uniform_officer, itm_ve_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_6_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_executioner_coat, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_7_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_executioner_coat, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_8_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ve_ria_leader1, itm_vaeg_hetman_papakha, itm_vaeg_black_cav_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_9_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ext_be_clothes_urban_male8, itm_vaeg_papakha_colonel, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_10_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_gry, itm_kherg_civ_tophat_wht, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_11_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_gothic_hv_vampire_suit1, itm_vaeg_kuchma_fur, itm_vaeg_black_cav_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_12_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k4_npc_civ_baron_frock_coat, itm_k4_npc_civ_tricorne_b, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_13_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_vaeg_wg_colonel_coat, itm_vaeg_markov_cap, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_14_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_gry, itm_kherg_civ_tophat_wht, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_15_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_gothic_hv_vampire_suit, itm_court_hat, itm_gothic_hv_vampire_shoes],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_16_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_executioner_coat, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_17_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_gry, itm_kherg_civ_tophat_wht, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_18_mayor","Guild_Master","{!}Guild_Master",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_tailcoat_gry, itm_kherg_civ_tophat_wht, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["town_19_mayor", "Guild Master", "Guild Master", tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadgold, itm_golembodygold, itm_golemfeetgold, itm_golemhandsgold, itm_golemfistgold, itm_golemfistgold_dual, itm_golemfistgold, itm_golemfistgold_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_20_mayor", "Guild Master", "Guild Master", tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadgold, itm_golembodygold, itm_golemfeetgold, itm_golemhandsgold, itm_golemfistgold, itm_golemfistgold_dual, itm_golemfistgold, itm_golemfistgold_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_21_mayor", "Guild Master", "Guild Master", tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadgold, itm_golembodygold, itm_golemfeetgold, itm_golemhandsgold, itm_golemfistgold, itm_golemfistgold_dual, itm_golemfistgold, itm_golemfistgold_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_22_mayor", "Guild Master", "Guild Master", tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadgold, itm_golembodygold, itm_golemfeetgold, itm_golemhandsgold, itm_golemfistgold, itm_golemfistgold_dual, itm_golemfistgold, itm_golemfistgold_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],


#Village stores
  ["village_1_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_2_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_3_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_4_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_throd_robe_black, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_5_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k4_npc_harbor_overcoat, itm_k4_wh_mariner_hat_a, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_6_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_7_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_8_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k4_wh_mariner_hat_b, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_9_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_ve_civilian_hat1, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_10_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_11_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_a, itm_kherg_t1_straw_hat, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_12_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ve_clothes_urban_male1, itm_ve_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_13_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_14_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_vaeg_kubanka_gray, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_15_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_throd_robe_black, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_16_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_vaeg_kubanka_black, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_17_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_peasant_c, itm_vaeg_kubanka_white, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_18_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_blouse_a, itm_vaeg_papakha_black, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_19_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_blouse_b, itm_vaeg_papakha_black_fur, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_20_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_coat_a, itm_vaeg_civ_fura_b, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_21_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_vaeg_civ_fura, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_22_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_cossack_tunic, itm_vaeg_civ_bowler, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_23_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ve_clothes_urban_male2, itm_ve_civilian_hat3, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_24_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic_blue, itm_ve_civilian_hat4, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_25_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_b, itm_kherg_t1_brown_hat, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_26_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic, itm_inns_be_civilian_hat1, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_27_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_union_uniform_levy, itm_inns_be_civilian_hat2, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_28_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_bb, itm_kherg_t1_small_sombrero, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_29_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_30_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k4_npc_mariner_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_31_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k4_wh_dagon_cultist_robe, itm_k4_wh_mariner_hat_a, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_32_elder","Village_Elder", "{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant, 0,0, fac_commoners,[itm_robe, itm_wrapping_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,                              man_face_old_1, man_face_older_2],
  ["village_33_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_34_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_35_elder","Village_Elder", "{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant, 0,0, fac_commoners,[itm_coarse_tunic, itm_hide_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,                          man_face_old_1, man_face_older_2],
  ["village_36_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k4_npc_harbor_overcoat, itm_k4_wh_mariner_hat_b, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_37_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_c, itm_kherg_civ_campaign_gry, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_38_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_39_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_union_uniform_regular, itm_inns_be_civilian_hat3, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_40_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_throd_robe_grey, itm_inns_be_civilian_hat4, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_41_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_civ_vestcoat_tan, itm_kherg_civ_hat_brn, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_42_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_civ_vestcoat_brn, itm_wf_hat_banded, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_43_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_cowboy_shirt_c, itm_wf_hat_d, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_44_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_a, itm_kherg_t1_straw_hat, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_45_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_b, itm_kherg_t1_brown_hat, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_46_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_felt_hat, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_47_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ve_clothes_urban_male1, itm_ve_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_48_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_throd_robe_black, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_49_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_vaeg_kubanka_gray, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_50_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_vaeg_kubanka_black, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_51_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_52_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_bb, itm_kherg_t1_small_sombrero, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_53_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_54_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_55_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_56_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_57_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_throd_robe_black, itm_k5_inq_puritan_masked_hat_a, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_58_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_peasant_c, itm_vaeg_kubanka_white, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_59_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ve_clothes_urban_male2, itm_ve_civilian_hat2, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_60_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_61_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k4_npc_mariner_cap, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_62_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_blouse_a, itm_vaeg_papakha_black, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_63_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_64_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic_blue, itm_ve_civilian_hat3, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_65_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_66_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_blouse_b, itm_vaeg_papakha_black_fur, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_67_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_civ_coat_a, itm_vaeg_civ_fura_b, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_68_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_inns_bw_mechanic, itm_ve_civilian_hat4, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_69_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k4_wh_mariner_hat_a, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_70_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_union_uniform_levy, itm_inns_be_civilian_hat1, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_71_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k5_npc_civ_buckle_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_72_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k5_npc_civ_inquisitor_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_73_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_union_uniform_regular, itm_inns_be_civilian_hat2, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_74_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_vaeg_civ_fura, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_75_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_waistcoat_c, itm_kherg_civ_campaign_gry, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_76_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_civ_vestcoat_tan, itm_kherg_civ_hat_brn, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_77_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k4_wh_dagon_cultist_robe, itm_k4_wh_mariner_hat_b, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_78_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_bw_sp_throd_robe_grey, itm_inns_be_civilian_hat3, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_79_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_inns_be_civilian_hat4, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_80_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k4_npc_harbor_overcoat, itm_k4_wh_dockworker_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_81_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_russet],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_82_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_83_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_k4_npc_mariner_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_84_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ve_clothes_urban_male1, itm_felt_hat, itm_leather_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_85_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_vaeg_cossack_tunic, itm_vaeg_civ_bowler, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_86_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male1, itm_vaeg_kubanka_gray, itm_vaeg_serf_puttees],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_87_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ext_be_clothes_rural_male2, itm_vaeg_kubanka_black, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_88_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_kherg_civ_vestcoat_brn, itm_wf_hat_banded, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_89_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_wf_cowboy_shirt_c, itm_wf_hat_d, itm_kherg_prospector_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_90_elder","Village_Elder","{!}village_1_elder",tf_hero|tf_randomize_face|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,0,fac_commoners,
   [itm_ve_clothes_urban_male2, itm_ve_civilian_hat1, itm_ankle_boots],def_attrib|level(2),wp(20),knows_inventory_management_10,man_face_old_1,man_face_older_2],
  ["village_91_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_92_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_hornedknife], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_93_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_94_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_95_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_96_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_97_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_hornedknife], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_98_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_99_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_100_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_101_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_102_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_hornedknife], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_103_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_104_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_105_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_106_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_107_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_hornedknife], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_108_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_109_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
  ["village_110_elder", "Village Elder", "{!}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, 0, 0, fac_commoners, [itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4], def_attrib|level(2), wp(20), knows_inventory_management_10, undead_face1, undead_face2],
# Place extra merchants before this point
  ["merchants_end","merchants_end","merchants_end",tf_hero, 0,0, fac_commoners,[],def_attrib|level(2),wp(20),knows_inventory_management_10,0],

  #Used for player enterprises
  ["town_1_master_craftsman","{!}Town 1 Craftsman","{!}Town 1 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ext_be_clothes_urban_male5, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,0x000000003a0c629346edb2335a82b6e300000000000d634a0000000000000000],
  ["town_2_master_craftsman","{!}Town 2 Craftsman","{!}Town 2 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ext_be_clothes_urban_male6, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,0x0000000f010811c92d3295e46a96c72300000000001f5a980000000000000000],
  ["town_3_master_craftsman","{!}Town 3 Craftsman","{!}Town 3 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_inns_pc_mlk_pyro_suit_male, itm_bw_sp_upgrade_sand_goggle, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x000000001b083203151d2ad5648e52b400000000001b172e0000000000000000],
  ["town_4_master_craftsman","{!}Town 4 Craftsman","{!}Town 4 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000001a10114f091b2c259cd4c92300000000000228dd0000000000000000],
  ["town_5_master_craftsman","{!}Town 5 Craftsman","{!}Town 5 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_inns_bw_mechanic_blue, itm_inns_bw_upgrade_goggle, itm_ankle_boots],def_attrib|level(2),wp(20),knows_common,0x000000000d1044c578598cd92b5256db00000000001f23340000000000000000],
  ["town_6_master_craftsman","{!}Town 6 Craftsman","{!}Town 6 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000001f046285493eaf1b048abcdb00000000001a8aad0000000000000000],
  ["town_7_master_craftsman","{!}Town 7 Craftsman","{!}Town 7 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x000000002b0052c34c549225619356d400000000001cc6e60000000000000000],
  ["town_8_master_craftsman","{!}Town 8 Craftsman","{!}Town 8 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ext_be_clothes_urban_male6, itm_inns_pc_mlk_pyro_off3, itm_vaeg_cossack_boots],def_attrib|level(2),wp(20),knows_common,0x0000000fdb0c20465b6e51e8a12c82d400000000001e148c0000000000000000],
  ["town_9_master_craftsman","{!}Town 9 Craftsman","{!}Town 9 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_inns_pc_mlk_leather_uniform_br, itm_inns_pc_mlk_hat_scarf_gry, itm_vaeg_infantry_boots],def_attrib|level(2),wp(20),knows_common,0x00000009f7005246071db236e296a45300000000001a8b0a0000000000000000],
  ["town_10_master_craftsman","{!}Town 10 Craftsman","{!}Town 10 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_plaid_trench, itm_kherg_civ_undertaker, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x00000009f71012c2456a921aa379321a000000000012c6d90000000000000000],
  ["town_11_master_craftsman","{!}Town 11 Craftsman","{!}Town 11 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_vaeg_civ_blouse_b, itm_vaeg_civ_fura_b, itm_vaeg_civ_boots],def_attrib|level(2),wp(20),knows_common,0x00000009f308514428db71b9ad70b72400000000001dc9140000000000000000],
  ["town_12_master_craftsman","{!}Town 12 Seneschal","{!}Town 12 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_ext_be_clothes_urban_male7, itm_k4_npc_black_sailor_cap, itm_k4_wh_wader_boots_dark],def_attrib|level(2),wp(20),knows_common,0x00000009e90825863853a5b91cd71a5b00000000000598db0000000000000000],
  ["town_13_master_craftsman","{!}Town 13 Seneschal","{!}Town 13 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_vaeg_wg_kornilov_sgt, itm_vaeg_markov_cap, itm_vaeg_infantry_boots],def_attrib|level(2),wp(20),knows_common,0x00000009fa0c708f274c8eb4c64e271300000000001eb69a0000000000000000],
  ["town_14_master_craftsman","{!}Town 14 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_plaid_trench, itm_kherg_civ_undertaker, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x00000007590c3206155c8b475a4e439a00000000001f489a0000000000000000],
  ["town_15_master_craftsman","{!}Town 15 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_bw_sp_union_uniform_light_infantry, itm_ve_civilian_hat4b, itm_leather_boots],def_attrib|level(2),wp(20),knows_common,0x00000007440022d04b2c6cb7d3723d5a00000000001dc90a0000000000000000],
  ["town_16_master_craftsman","{!}Town 16 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_k5_npc_civ_hunter_frock, itm_k5_npc_civ_master_hat, itm_hunter_boots],def_attrib|level(2),wp(20),knows_common,0x00000007680c3586054b8e372e4db65c00000000001db7230000000000000000],
  ["town_17_master_craftsman","{!}Town 17 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_plaid_trench, itm_kherg_civ_undertaker, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x0000000766046186591b564cec85d2e200000000001e4cea0000000000000000],
  ["town_18_master_craftsman","{!}Town 18 Seneschal","{!}Town 14 Seneschal",tf_hero|tf_is_merchant|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_neutral,
   [itm_kherg_civ_plaid_trench, itm_kherg_civ_undertaker, itm_kherg_cowboy_boots],def_attrib|level(2),wp(20),knows_common,0x0000000e7e0075523a6aa9b6da61e8dd00000000001d96d30000000000000000],
  ["town_19_master_craftsman", "Master Craftsman", "{!}Master Craftsman", tf_incorporeal_male|tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadiron, itm_golembodyiron, itm_golemfeetiron, itm_golemhandsiron, itm_golemfistiron, itm_golemfistiron_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_20_master_craftsman", "Master Craftsman", "{!}Master Craftsman", tf_incorporeal_male|tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadiron, itm_golembodyiron, itm_golemfeetiron, itm_golemhandsiron, itm_golemfistiron, itm_golemfistiron_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_21_master_craftsman", "Master Craftsman", "{!}Master Craftsman", tf_incorporeal_male|tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadiron, itm_golembodyiron, itm_golemfeetiron, itm_golemhandsiron, itm_golemfistiron, itm_golemfistiron_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["town_22_master_craftsman", "Master Craftsman", "{!}Master Craftsman", tf_incorporeal_male|tf_randomize_face|tf_hero, 0, reserved, fac_neutral, [itm_golemheadiron, itm_golembodyiron, itm_golemfeetiron, itm_golemhandsiron, itm_golemfistiron, itm_golemfistiron_dual], str_7|agi_5|int_4|cha_4|level(2), wpex(27, 25, 21, 24,30,25), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  
  
  
# Chests
  ["zendar_chest","{!}Zendar Chest","{!}Zendar Chest",tf_hero|tf_inactive, 0,reserved,  fac_neutral,
   [],def_attrib|level(18),wp(60),knows_common, 0],
  ["tutorial_chest_1","{!}Melee Weapons Chest","{!}Melee Weapons Chest",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[itm_tutorial_sword, itm_tutorial_axe, itm_tutorial_spear, itm_tutorial_club, itm_tutorial_battle_axe],def_attrib|level(18),wp(60),knows_common, 0],
  ["tutorial_chest_2","{!}Ranged Weapons Chest","{!}Ranged Weapons Chest",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[itm_tutorial_short_bow, itm_tutorial_arrows, itm_tutorial_crossbow, itm_tutorial_bolts, itm_tutorial_throwing_daggers],def_attrib|level(18),wp(60),knows_common, 0],
  ["bonus_chest_1","{!}Bonus Chest","{!}Bonus Chest",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[itm_strange_armor,itm_strange_short_sword],def_attrib|level(18),wp(60),knows_common, 0],
  ["bonus_chest_2","{!}Bonus Chest","{!}Bonus Chest",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[itm_strange_boots,itm_strange_sword],def_attrib|level(18),wp(60),knows_common, 0],
  ["bonus_chest_3","{!}Bonus Chest","{!}Bonus Chest",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[itm_strange_helmet,itm_strange_great_sword],def_attrib|level(18),wp(60),knows_common, 0],

  # === BEGIN SNS_BONUS_CHESTS_4_27 ===
  ['bonus_chest_4', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_amontillado, itm_blood, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie, itm_wine, itm_cheese, itm_meatpie], 0x4000000040000000000000000000001204040507, 0x1044b0f03c12c3f, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_5', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_telltale, itm_corpse, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones, itm_flesh, itm_skin, itm_bones], 0x4000000040000000000000000000001204040507, 0xf4470f03e10446, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_6', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_purloined, itm_book_mousetrap, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde, itm_oil, itm_sulphur, itm_formaldehyde], 0x4000000040000000000000000000001204040507, 0x1203e1004612c3e, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_7', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_goldbug, itm_diamonds, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal, itm_gold, itm_silver, itm_crystal], 0x4000000040000000000000000000001204040507, 0x11047128490f849, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_8', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_rasputinbrain], 0x4000000040000000000000000000001204040507, 0x1244812c451143e, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_9', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_salt, itm_salt, itm_salt, itm_salt, itm_book_infinitystone, itm_salt, itm_salt, itm_salt, itm_salt], 0x4000000040000000000000000000001204040507, 0x11c440f0490f448, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_10', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_strangeshell], 0x4000000040000000000000000000001204040507, 0x124431284b10444, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_11', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [], 0x4000000040000000000000000000001204040507, 0xf0440f84911c4b, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_12', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [], 0x4000000040000000000000000000001204040507, 0x10c411283e11445, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_13', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_bones, itm_book_annabel], 0x4000000040000000000000000000001204040507, 0x11c4b0f43d0f041, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_14', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_salt, itm_salt, itm_salt, itm_salt, itm_saltpick, itm_salt, itm_salt, itm_salt, itm_salt], 0x4000000040000000000000000000001204040507, 0x1043f1083c10445, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_15', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_soil, itm_soil, itm_soil, itm_soil, itm_heart, itm_soil, itm_soil, itm_soil, itm_soil], 0x4000000040000000000000000000001204040507, 0x1284011c410f043, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_16', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_book_locnar], 0x4000000040000000000000000000001204040507, 0xf8460f44710045, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_17', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_ghostwood], 0x4000000040000000000000000000001204040507, 0x12440104401183d, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_18', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_stones], 0x4000000040000000000000000000001204040507, 0xf8440fc450f447, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_19', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_iron], 0x4000000040000000000000000000001204040507, 0x100470fc3e0fc43, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_20', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_wood], 0x4000000040000000000000000000001204040507, 0x118441184911847, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_21', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_oil], 0x4000000040000000000000000000001204040507, 0x1184a12c4410c46, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_22', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_pottery], 0x4000000040000000000000000000001204040507, 0xf43d11c4112048, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_23', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_bones], 0x4000000040000000000000000000001204040507, 0x118481284811048, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_24', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [], 0x4000000040000000000000000000001204040507, 0xf8461143c0f844, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_25', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [itm_mumiyo, itm_mumiyo, itm_mumiyo, itm_mumiyo, itm_heart, itm_mumiyo, itm_mumiyo, itm_mumiyo, itm_mumiyo], 0x4000000040000000000000000000001204040507, 0x1203e118421144a, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_26', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [], 0x4000000040000000000000000000001204040507, 0x1043d10c3e12840, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['bonus_chest_27', 'Bonus Chest', 'Bonus Chest', 0x30, 0, 0, fac_neutral, [], 0x4000000040000000000000000000001204040507, 0xfc4b0f04a11044, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  # === END SNS_BONUS_CHESTS_4_27 ===
  ["household_possessions","{!}household_possessions","{!}household_possessions",tf_hero|tf_inactive|tf_is_merchant, 0,reserved,  fac_neutral,[],def_attrib|level(18),wp(60),knows_inventory_management_10, 0],  
  
# These are used as arrays in the scripts.
  ["temp_array_a","{!}temp_array_a","{!}temp_array_a",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[],def_attrib|level(18),wp(60),knows_common, 0],
  ["temp_array_b","{!}temp_array_b","{!}temp_array_b",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[],def_attrib|level(18),wp(60),knows_common, 0],
  ["temp_array_c","{!}temp_array_c","{!}temp_array_c",tf_hero|tf_inactive, 0,reserved,  fac_neutral,[],def_attrib|level(18),wp(60),knows_common, 0],

  ["stack_selection_amounts","{!}stack_selection_amounts","{!}stack_selection_amounts",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],
  ["stack_selection_ids","{!}stack_selection_ids","{!}stack_selection_ids",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],

  ["notification_menu_types","{!}notification_menu_types","{!}notification_menu_types",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],
  ["notification_menu_var1","{!}notification_menu_var1","{!}notification_menu_var1",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],
  ["notification_menu_var2","{!}notification_menu_var2","{!}notification_menu_var2",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],

  ["banner_background_color_array","{!}banner_background_color_array","{!}banner_background_color_array",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],

  ["multiplayer_data","{!}multiplayer_data","{!}multiplayer_data",tf_hero|tf_inactive,0,reserved,fac_neutral,[],def_attrib,0,knows_common,0],

##  ["black_khergit_guard","Black Khergit Guard","Black Khergit Guard",tf_mounted|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_horse,0,0,fac_black_khergits,
##   [itm_arrows,itm_nomad_sabre,itm_scimitar,itm_winged_mace,itm_lance,itm_khergit_bow,itm_khergit_guard_helmet,itm_khergit_cavalry_helmet,itm_khergit_guard_boots,itm_khergit_guard_armor,itm_nomad_shield,itm_steppe_horse,itm_warhorse],
##   def_attrib|level(28),wp(140),knows_riding_6|knows_ironflesh_4|knows_horse_archery_6|knows_power_draw_6,khergit_face1, khergit_face2],


# Add Extra Quest NPCs below this point  

  ["local_merchant","Local Merchant","Local Merchants",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["tax_rebel","Peasant Rebel","Peasant Rebels",tf_guarantee_armor,0,reserved,fac_commoners,
   [itm_cleaver,itm_knife,itm_pitch_fork,itm_sickle,itm_club,itm_stones,itm_leather_cap,itm_felt_hat,itm_felt_hat,itm_linen_tunic,itm_coarse_tunic,itm_nomad_boots,itm_wrapping_boots],
   def_attrib|level(4),wp(60),knows_common,vaegir_face1, vaegir_face2],
  ["trainee_peasant","Peasant","Peasants",tf_guarantee_armor,0,reserved,fac_commoners,
   [itm_cleaver,itm_knife,itm_pitch_fork,itm_sickle,itm_club,itm_stones,itm_leather_cap,itm_felt_hat,itm_felt_hat,itm_linen_tunic,itm_coarse_tunic,itm_nomad_boots,itm_wrapping_boots],
   def_attrib|level(4),wp(60),knows_common,vaegir_face1, vaegir_face2],
  ["fugitive","Nervous Man","Nervous Men",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_short_tunic,itm_linen_tunic,itm_coarse_tunic, itm_tabard, itm_leather_vest, itm_woolen_hose, itm_nomad_boots, itm_blue_hose, itm_wrapping_boots, itm_fur_hat, itm_leather_cap, itm_sword_medieval_b, itm_throwing_daggers],
   def_attrib|str_24|agi_25|level(26),wp(180),knows_common|knows_power_throw_6|knows_power_strike_6|knows_ironflesh_9,man_face_middle_1, man_face_old_2],
   
  ["belligerent_drunk","Belligerent Drunk","Belligerent Drunks",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_short_tunic,itm_linen_tunic,itm_coarse_tunic, itm_tabard, itm_leather_vest, itm_woolen_hose, itm_nomad_boots, itm_blue_hose, itm_wrapping_boots, itm_fur_hat, itm_leather_cap, itm_sword_viking_1],
   def_attrib|str_20|agi_8|level(15),wp(120),knows_common|knows_power_strike_2|knows_ironflesh_9,    bandit_face1, bandit_face2],

  ["hired_assassin","Hired Assassin","Hired Assassin",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners, #they look like belligerent drunks
   [itm_inns_pc_mlk_pyro_assassin, itm_dac_hood_d, itm_bn_assassin_boots, itm_sword_empire_b_small],
   def_attrib|str_20|agi_16|level(20),wp(180),knows_common|knows_power_strike_5|knows_ironflesh_3,    bandit_face1, bandit_face2],

  ["fight_promoter","Rough-Looking Character","Rough-Looking Character",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_commoners,
   [itm_short_tunic,itm_linen_tunic,itm_coarse_tunic, itm_tabard, itm_leather_vest, itm_woolen_hose, itm_nomad_boots, itm_blue_hose, itm_wrapping_boots, itm_fur_hat, itm_leather_cap, itm_sword_viking_1],
   def_attrib|str_20|agi_16|level(20),wp(180),knows_common|knows_power_strike_5|knows_ironflesh_3,    bandit_face1, bandit_face2],

   
   
  ["spy","Ordinary Townsman","Ordinary Townsmen", tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_horse,0,0,fac_neutral,
   [itm_sword_viking_1,itm_leather_jerkin,itm_leather_boots,itm_courser,itm_leather_gloves],
   def_attrib|agi_11|level(20),wp(130),knows_common,man_face_middle_1, man_face_older_2],
   
  ["spy_partner","Unremarkable Townsman","Unremarkable Townsmen", tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_horse,0,0,fac_neutral,
   [itm_sword_medieval_b,itm_leather_jerkin,itm_leather_boots,itm_courser,itm_leather_gloves],
   def_attrib|agi_11|level(10),wp(130),knows_common,vaegir_face1, vaegir_face2],

   ["nurse_for_lady","Nurse","Nurse",tf_female|tf_guarantee_armor,0,reserved,fac_commoners,
   [itm_robe, itm_black_hood, itm_wrapping_boots],
   def_attrib|level(4),wp(60),knows_common,woman_face_1, woman_face_2],   
   ["temporary_minister","Minister","Minister",tf_guarantee_armor|tf_guarantee_boots,0,reserved,fac_commoners,
   [itm_rich_outfit, itm_wrapping_boots],
   def_attrib|level(4),wp(60),knows_common,man_face_middle_1, man_face_older_2],   
   
   
##  ["conspirator","Conspirator","Conspirators", tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_horse,0,0,fac_neutral,
##   [itm_sword,itm_leather_jerkin,itm_leather_boots,itm_hunter,itm_leather_gloves],
##   def_attrib|agi_11|level(10),wp(130),knows_common,vaegir_face1, vaegir_face2],
##  ["conspirator_leader","Conspirator","Conspirators", tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_gloves|tf_guarantee_horse,0,0,fac_neutral,
##   [itm_sword,itm_leather_jerkin,itm_leather_boots,itm_hunter,itm_leather_gloves],
##   def_attrib|agi_11|level(10),wp(130),knows_common,vaegir_face1, vaegir_face2],
##  ["peasant_rebel","Peasant Rebel","Peasant Rebels",tf_guarantee_armor,0,reserved,fac_peasant_rebels,
##   [itm_cleaver,itm_knife,itm_pitch_fork,itm_sickle,itm_club,itm_stones,itm_leather_cap,itm_felt_hat,itm_felt_hat,itm_linen_tunic,itm_coarse_tunic,itm_nomad_boots,itm_wrapping_boots],
##   def_attrib|level(4),wp(60),knows_common,vaegir_face1, vaegir_face2],
##  ["noble_refugee","Noble Refugee","Noble Refugees",tf_guarantee_boots|tf_guarantee_armor,0,0,fac_noble_refugees,
##   [itm_sword,itm_leather_jacket,itm_hide_boots, itm_saddle_horse, itm_leather_jacket, itm_leather_cap],
##   def_attrib|level(9),wp(100),knows_common,swadian_face1, swadian_face2],
##  ["noble_refugee_woman","Noble Refugee Woman","Noble Refugee Women",tf_female|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_noble_refugees,
##   [itm_knife,itm_dagger,itm_hunting_crossbow,itm_dress,itm_robe,itm_woolen_dress, itm_headcloth, itm_woolen_hood, itm_wrapping_boots],
##   def_attrib|level(3),wp(45),knows_common,refugee_face1,refugee_face2],


  ["quick_battle_6_player", "{!}quick_battle_6_player", "{!}quick_battle_6_player", tf_hero, 0, reserved,  fac_player_faction, [itm_padded_cloth,itm_nomad_boots, itm_splinted_leather_greaves, itm_skullcap, itm_sword_medieval_b,  itm_crossbow, itm_bolts, itm_plate_covered_round_shield],    knight_attrib_1,wp(130),knight_skills_1, 0x000000000008010b01f041a9249f65fd],

#Multiplayer ai troops
  ["swadian_crossbowman_multiplayer_ai","Swadian Crossbowman","Swadian Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_bolts,itm_crossbow,itm_sword_medieval_a,itm_tab_shield_heater_b,
    itm_leather_jerkin,itm_leather_armor,itm_ankle_boots,itm_footman_helmet],
   def_attrib|level(19),wp_melee(90)|wp_crossbow(100),knows_common|knows_ironflesh_4|knows_athletics_6|knows_shield_5|knows_power_strike_3,swadian_face_young_1, swadian_face_old_2],
  ["swadian_infantry_multiplayer_ai","Swadian Infantry","Swadian Infantry",tf_guarantee_all_wo_ranged,0,0,fac_kingdom_1,
   [itm_pike,itm_bastard_sword_a,itm_tab_shield_heater_c,
    itm_studded_leather_coat,itm_ankle_boots,itm_flat_topped_helmet],
   def_attrib|level(19),wp_melee(105),knows_common|knows_ironflesh_5|knows_shield_4|knows_power_strike_5|knows_athletics_4,swadian_face_middle_1, swadian_face_old_2],
  ["swadian_man_at_arms_multiplayer_ai","Swadian Man at Arms","Swadian Men at Arms",tf_mounted|tf_guarantee_all_wo_ranged,0,0,fac_kingdom_1,
   [itm_lance,itm_bastard_sword_a,itm_tab_shield_heater_cav_a,
    itm_mail_with_surcoat,itm_hide_boots,itm_norman_helmet,itm_hunter],
   def_attrib|level(19),wp_melee(100),knows_common|knows_riding_4|knows_ironflesh_4|knows_shield_4|knows_power_strike_4|knows_athletics_1,swadian_face_young_1, swadian_face_old_2],
  ["vaegir_archer_multiplayer_ai","Vaegir Archer","Vaegir Archers",tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_arrows,itm_scimitar,itm_nomad_bow,
    itm_leather_vest,itm_nomad_boots,itm_spiked_helmet,itm_nomad_cap],
   def_attrib|str_12|level(19),wp_melee(70)|wp_archery(110),knows_ironflesh_4|knows_power_draw_5|knows_athletics_6|knows_shield_2,vaegir_face_young_1, vaegir_face_older_2],
  ["vaegir_spearman_multiplayer_ai","Vaegir Spearman","Vaegir Spearmen",tf_guarantee_all_wo_ranged,0,0,fac_kingdom_2,
   [itm_padded_leather,itm_nomad_boots,itm_spiked_helmet,itm_nomad_cap, itm_spear, itm_tab_shield_kite_b, itm_mace_1, itm_javelin],
   def_attrib|str_12|level(19),wp_melee(90),knows_ironflesh_4|knows_athletics_6|knows_power_throw_3|knows_power_strike_3|knows_shield_2,vaegir_face_young_1, vaegir_face_older_2],
  ["vaegir_horseman_multiplayer_ai","Vaegir Horseman","Vaegir Horsemen",tf_mounted|tf_guarantee_all_wo_ranged,0,0,fac_kingdom_2,
   [itm_battle_axe,itm_scimitar,itm_lance,itm_tab_shield_kite_cav_a,
     itm_studded_leather_coat,itm_lamellar_vest,itm_nomad_boots,itm_spiked_helmet,itm_saddle_horse],
   def_attrib|level(19),wp(100),knows_riding_4|knows_ironflesh_4|knows_power_strike_4|knows_shield_3,vaegir_face_young_1, vaegir_face_older_2],
  ["khergit_dismounted_lancer_multiplayer_ai","Khergit Dismounted Lancer","Khergit Dismounted Lancer",tf_guarantee_all_wo_ranged,0,0,fac_kingdom_3,
   [itm_sword_khergit_4,itm_spiked_mace,itm_one_handed_war_axe_b,itm_one_handed_war_axe_a,itm_hafted_blade_a,itm_hafted_blade_b,itm_heavy_lance,itm_lance,
    itm_khergit_cavalry_helmet,itm_khergit_war_helmet,itm_lamellar_vest_khergit,itm_tribal_warrior_outfit,itm_khergit_leather_boots,itm_splinted_leather_greaves,itm_leather_gloves,itm_mail_mittens,itm_tab_shield_small_round_b,itm_tab_shield_small_round_c],
   def_attrib|level(19),wp(100),knows_riding_4|knows_power_strike_1|knows_power_draw_4|knows_power_throw_2|knows_ironflesh_1|knows_horse_archery_1,khergit_face_middle_1, khergit_face_older_2],
  ["khergit_veteran_horse_archer_multiplayer_ai","Khergit Horse Archer","Khergit Horse Archers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_3,itm_khergit_bow,itm_khergit_arrows,itm_tab_shield_small_round_b,
    itm_khergit_cavalry_helmet,itm_tribal_warrior_outfit,itm_khergit_leather_boots,itm_steppe_horse],
   def_attrib|level(19),wp(90)|wp_archery(100),knows_riding_6|knows_power_draw_5|knows_shield_2|knows_horse_archery_5,khergit_face_middle_1, khergit_face_older_2],
  ["khergit_lancer_multiplayer_ai","Khergit Lancer","Khergit Lancers",tf_guarantee_all_wo_ranged,0,0,fac_kingdom_3,
   [itm_sword_khergit_4,itm_spiked_mace,itm_one_handed_war_axe_b,itm_one_handed_war_axe_a,itm_hafted_blade_a,itm_hafted_blade_b,itm_heavy_lance,itm_lance,
    itm_khergit_guard_helmet,itm_khergit_cavalry_helmet,itm_khergit_war_helmet,itm_lamellar_vest_khergit,itm_lamellar_armor,itm_khergit_leather_boots,itm_splinted_leather_greaves,itm_leather_gloves,itm_mail_mittens,itm_scale_gauntlets,itm_tab_shield_small_round_b,itm_tab_shield_small_round_c,itm_courser],
   def_attrib|level(19),wp(100),knows_riding_7|knows_power_strike_2|knows_power_draw_4|knows_power_throw_2|knows_ironflesh_1|knows_horse_archery_1,khergit_face_middle_1, khergit_face_older_2],
  ["nord_veteran_multiplayer_ai","Nord Footman","Nord Footmen",tf_guarantee_all_wo_ranged,0,0,fac_kingdom_4,
   [itm_sword_viking_2,itm_one_handed_battle_axe_b,itm_two_handed_axe,itm_tab_shield_round_d,itm_throwing_axes,
    itm_nordic_helmet,itm_nordic_fighter_helmet,itm_mail_hauberk,itm_splinted_leather_greaves,itm_leather_boots,itm_leather_gloves],
   def_attrib|level(19),wp(130),knows_ironflesh_3|knows_power_strike_5|knows_power_throw_3|knows_athletics_5|knows_shield_3,nord_face_young_1, nord_face_older_2],
  ["nord_scout_multiplayer_ai","Nord Scout","Nord Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_javelin,itm_sword_viking_1,itm_two_handed_axe,itm_spear,itm_tab_shield_round_a,
    itm_skullcap,itm_nordic_archer_helmet,itm_leather_jerkin,itm_leather_boots,itm_saddle_horse],
   def_attrib|level(19),wp(100),knows_riding_5|knows_ironflesh_2|knows_power_strike_2|knows_shield_1|knows_horse_archery_2|knows_power_throw_3,nord_face_young_1, nord_face_older_2],
  ["nord_archer_multiplayer_ai","Nord Archer","Nord Archers",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_arrows,itm_two_handed_axe,itm_sword_viking_2,itm_short_bow,
    itm_leather_jerkin,itm_blue_tunic,itm_leather_boots,itm_nasal_helmet,itm_leather_cap],
   def_attrib|str_11|level(19),wp_melee(80)|wp_archery(110),knows_ironflesh_4|knows_power_strike_2|knows_shield_1|knows_power_draw_5|knows_athletics_6,nord_face_young_1, nord_face_old_2],
  ["rhodok_veteran_crossbowman_multiplayer_ai","Rhodok Crossbowman","Rhodok Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_fighting_pick,itm_club_with_spike_head,itm_maul,itm_tab_shield_pavise_c,itm_heavy_crossbow,itm_bolts,
    itm_leather_cap,itm_padded_leather,itm_nomad_boots],
   def_attrib|level(19),wp_melee(100)|wp_crossbow(120),knows_common|knows_ironflesh_4|knows_shield_5|knows_power_strike_3|knows_athletics_6,rhodok_face_middle_1, rhodok_face_older_2],
  ["rhodok_veteran_spearman_multiplayer_ai","Rhodok Spearman","Rhodok Spearmen",tf_guarantee_all_wo_ranged,0,0,fac_kingdom_5,
   [itm_ashwood_pike,itm_war_spear,itm_pike,itm_club_with_spike_head,itm_sledgehammer,itm_tab_shield_pavise_c,itm_sword_medieval_a,
    itm_leather_cap,itm_byrnie,itm_ragged_outfit,itm_nomad_boots],
   def_attrib|level(19),wp(115),knows_common|knows_ironflesh_5|knows_shield_3|knows_power_strike_4|knows_athletics_3,rhodok_face_young_1, rhodok_face_older_2],
  ["rhodok_scout_multiplayer_ai","Rhodok Scout","Rhodok Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_5,
   #TODO: Change weapons, copied from Nord Scout
   [itm_sword_medieval_a,itm_tab_shield_heater_cav_a,itm_light_lance,itm_skullcap,itm_aketon_green,
    itm_ragged_outfit,itm_nomad_boots,itm_ankle_boots,itm_saddle_horse],
   def_attrib|level(19),wp(100),knows_riding_5|knows_ironflesh_2|knows_power_strike_2|knows_shield_1|knows_horse_archery_2|knows_power_throw_3,rhodok_face_young_1, rhodok_face_older_2],
  ["sarranid_infantry_multiplayer_ai", "Horror", "Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands, itm_deathhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(95, 92, 89, 93,80,80), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_archer_multiplayer_ai", "Putrid Revenant", "Putrid Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_15|agi_15|int_4|cha_4|level(14), wpex(99, 92, 90, 97,99,98), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_2|knows_power_draw_1|knows_power_throw_1|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sarranid_horseman_multiplayer_ai", "Shadow Knight", "Shadow Knight", tf_incorporeal_male|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_swhead, itm_swbody, itm_swhands, itm_swfeet, itm_swhalberd, itm_swhalberd, itm_shadowbeast], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(208, 228, 213, 225,210,207), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],

   
   
#Multiplayer troops (they must have the base items only, nothing else)
  ["swadian_crossbowman_multiplayer","Swadian Crossbowman","Swadian Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_bolts,itm_crossbow,itm_sword_medieval_b_small,itm_tab_shield_heater_a,itm_red_shirt,itm_ankle_boots],
   str_14 | agi_15 |def_attrib_multiplayer|level(19),wpe(90,60,180,90),knows_common_multiplayer|knows_ironflesh_2|knows_athletics_4|knows_shield_5|knows_power_strike_2|knows_riding_1,swadian_face_young_1, swadian_face_old_2],
  ["swadian_infantry_multiplayer","Swadian Infantry","Swadian Infantry",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_sword_medieval_a,itm_tab_shield_heater_a,itm_red_tunic,itm_ankle_boots],
   str_15 | agi_15 |def_attrib_multiplayer|level(20),wpex(105,130,110,40,60,110),knows_common_multiplayer|knows_ironflesh_5|knows_shield_4|knows_power_strike_4|knows_power_throw_2|knows_athletics_6|knows_riding_1,swadian_face_middle_1, swadian_face_old_2],
  ["swadian_man_at_arms_multiplayer","Swadian Man at Arms","Swadian Men at Arms",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_lance,itm_sword_medieval_a,itm_tab_shield_heater_a,
    itm_red_tunic,itm_ankle_boots,itm_saddle_horse],
   str_14 | agi_16 |def_attrib_multiplayer|level(20),wp_melee(110),knows_common_multiplayer|knows_riding_5|knows_ironflesh_3|knows_shield_2|knows_power_throw_2|knows_power_strike_3|knows_athletics_3,swadian_face_young_1, swadian_face_old_2],
#  ["swadian_mounted_crossbowman_multiplayer","Swadian Mounted Crossbowman","Swadian Mounted Crossbowmen",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_1,
#   [itm_bolts,itm_light_crossbow,itm_tab_shield_heater_cav_a,itm_bastard_sword_a,
#    itm_red_shirt,itm_hide_boots,itm_saddle_horse],
#   def_attrib_multiplayer|level(20),wp_melee(100)|wp_crossbow(120),knows_common_multiplayer|knows_riding_4|knows_shield_3|knows_ironflesh_3|knows_horse_archery_2|knows_power_strike_3|knows_athletics_2|knows_shield_2,swadian_face_young_1, swadian_face_old_2],
  ["vaegir_archer_multiplayer","Vaegir Archer","Vaegir Archers",tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_arrows,itm_mace_1,itm_nomad_bow,
    itm_linen_tunic,itm_hide_boots],
   str_14 | agi_14 |def_attrib_multiplayer|str_12|level(19),wpe(80,150,60,80),knows_common_multiplayer|knows_ironflesh_2|knows_power_draw_7|knows_athletics_3|knows_shield_2|knows_riding_1,vaegir_face_young_1, vaegir_face_older_2],
  ["vaegir_spearman_multiplayer","Vaegir Spearman","Vaegir spearman",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_2,
   [itm_spear, itm_tab_shield_kite_a, itm_mace_1,
    itm_linen_tunic,itm_hide_boots],
   str_15 | agi_15 |def_attrib_multiplayer|str_12|level(19),wpex(110,100,130,30,50,120),knows_common_multiplayer|knows_ironflesh_4|knows_shield_2|knows_power_throw_3|knows_power_strike_4|knows_athletics_6|knows_riding_1,vaegir_face_young_1, vaegir_face_older_2],
  ["vaegir_horseman_multiplayer","Vaegir Horseman","Vaegir Horsemen",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_scimitar,itm_lance,itm_tab_shield_kite_cav_a,
    itm_linen_tunic,itm_hide_boots,itm_saddle_horse],
   str_16 | agi_15 |def_attrib_multiplayer|level(19),wpe(110,90,60,110),knows_common_multiplayer|knows_riding_5|knows_ironflesh_4|knows_power_strike_3|knows_shield_3|knows_power_throw_4|knows_horse_archery_1,vaegir_face_young_1, vaegir_face_older_2],
  ["khergit_veteran_horse_archer_multiplayer","Khergit Horse Archer","Khergit Horse Archers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_1,itm_nomad_bow,itm_arrows,
    itm_khergit_armor,itm_leather_steppe_cap_a,itm_hide_boots,itm_steppe_horse],
   str_15 | agi_18 |def_attrib_multiplayer|level(21),wpe(70,142,60,100),knows_common_multiplayer|knows_riding_2|knows_power_draw_5|knows_horse_archery_3|knows_athletics_3|knows_shield_1,khergit_face_middle_1, khergit_face_older_2],
  ["khergit_infantry_multiplayer","Khergit Infantry","Khergit Infantries",tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_1,itm_spear,itm_tab_shield_small_round_a,
    itm_steppe_armor,itm_hide_boots,itm_leather_gloves],
   str_14 | agi_15 |def_attrib_multiplayer|level(19),wp(110),knows_common_multiplayer|knows_ironflesh_3|knows_power_throw_3|knows_shield_4|knows_power_strike_3|knows_athletics_6|knows_riding_1,khergit_face_middle_1, khergit_face_older_2],
  ["khergit_lancer_multiplayer","Khergit Lancer","Khergit Lancers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_1,itm_lance,itm_tab_shield_small_round_a,
    itm_khergit_armor,itm_leather_steppe_cap_a,itm_hide_boots,itm_steppe_horse],
   str_15 | agi_14 |def_attrib_multiplayer|level(21),wp(115),knows_common_multiplayer|knows_riding_6|knows_ironflesh_3|knows_power_throw_3|knows_shield_4|knows_power_strike_3|knows_athletics_4,khergit_face_middle_1, khergit_face_older_2],
  ["nord_archer_multiplayer","Nord Archer","Nord Archers",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_arrows,itm_sword_viking_2_small,itm_short_bow,
    itm_blue_tunic,itm_leather_boots],
   str_15 | agi_14 |def_attrib_multiplayer|str_11|level(15),wpe(90,150,60,80),knows_common_multiplayer|knows_ironflesh_2|knows_power_strike_2|knows_shield_3|knows_power_draw_5|knows_athletics_3|knows_riding_1,nord_face_young_1, nord_face_old_2],
  ["nord_veteran_multiplayer","Nord Huscarl","Nord Huscarls",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_sword_viking_1,itm_one_handed_war_axe_a,itm_tab_shield_round_a,
    itm_blue_tunic,itm_leather_boots],
   str_17 | agi_15 |def_attrib_multiplayer|level(24),wpex(110,135,100,40,60,140),knows_common_multiplayer|knows_ironflesh_4|knows_power_strike_5|knows_power_throw_4|knows_athletics_6|knows_shield_3|knows_riding_1,nord_face_young_1, nord_face_older_2],
  ["nord_scout_multiplayer","Nord Scout","Nord Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_javelin,itm_sword_viking_1,itm_spear,itm_tab_shield_small_round_a,
    itm_blue_tunic,itm_leather_boots,itm_saddle_horse],
   str_16 | agi_15 |def_attrib_multiplayer|level(19),wp(105),knows_common_multiplayer|knows_riding_6|knows_ironflesh_2|knows_power_strike_2|knows_shield_1|knows_horse_archery_3|knows_power_throw_3|knows_athletics_3,vaegir_face_young_1, vaegir_face_older_2],
  ["rhodok_veteran_crossbowman_multiplayer","Rhodok Crossbowman","Rhodok Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_crossbow,itm_bolts,itm_fighting_pick,itm_tab_shield_pavise_a,
    itm_tunic_with_green_cape,itm_ankle_boots],
   str_16 | agi_15 |def_attrib_multiplayer|level(20),wpe(100,60,180,90),knows_common_multiplayer|knows_ironflesh_2|knows_shield_2|knows_power_strike_2|knows_athletics_4|knows_riding_1,rhodok_face_middle_1, rhodok_face_older_2],
  ["rhodok_sergeant_multiplayer","Rhodok Sergeant","Rhodok Sergeants",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_fighting_pick,itm_tab_shield_pavise_a,itm_spear,
    itm_green_tunic,itm_ankle_boots],
   str_16 | agi_14 |def_attrib_multiplayer|level(20),wpex(110,100,140,30,50,110),knows_common_multiplayer|knows_ironflesh_4|knows_shield_5|knows_power_strike_4|knows_power_throw_1|knows_athletics_6|knows_riding_1,rhodok_face_middle_1, rhodok_face_older_2],
  ["rhodok_horseman_multiplayer","Rhodok Horseman","Rhodok Horsemen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_sword_medieval_a,itm_tab_shield_heater_cav_a, itm_light_lance, 
    itm_green_tunic,itm_ankle_boots,itm_saddle_horse],
   str_15 | agi_15 |def_attrib_multiplayer|level(20),wp(100),knows_common_multiplayer|knows_riding_4|knows_ironflesh_3|knows_shield_3|knows_power_strike_3|knows_power_throw_1|knows_athletics_3,rhodok_face_middle_1, rhodok_face_older_2],
  ["sarranid_archer_multiplayer","Sarranid Archer","Sarranid Archers",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_arrows,itm_arabian_sword_a,itm_nomad_bow,
    itm_sarranid_cloth_robe, itm_sarranid_boots_b],
   str_15 | agi_16 |def_attrib_multiplayer|str_12|level(19),wpe(80,150,60,80),knows_common_multiplayer|knows_ironflesh_4|knows_power_draw_5|knows_athletics_3|knows_shield_2|knows_riding_1|knows_weapon_master_1,vaegir_face_young_1, vaegir_face_older_2],
  ["sarranid_footman_multiplayer","Sarranid Footman","Sarranid footman",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_bamboo_spear, itm_tab_shield_kite_a, itm_arabian_sword_a,
    itm_sarranid_cloth_robe, itm_sarranid_boots_b],
   str_14 | agi_15 |def_attrib_multiplayer|str_12|level(19),wpex(110,100,130,30,50,120),knows_common_multiplayer|knows_ironflesh_4|knows_shield_2|knows_power_throw_3|knows_power_strike_4|knows_athletics_6|knows_riding_1,vaegir_face_young_1, vaegir_face_older_2],
  ["sarranid_mamluke_multiplayer","Sarranid Mamluke","Sarranid Mamluke",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_arabian_sword_a,itm_lance,itm_tab_shield_small_round_a,
    itm_sarranid_cloth_robe, itm_sarranid_boots_b,itm_saddle_horse],
   str_15 | agi_14 |def_attrib_multiplayer|level(19),wpe(110,90,60,110),knows_common_multiplayer|knows_riding_5|knows_ironflesh_3|knows_power_strike_2|knows_shield_3|knows_power_throw_2|knows_weapon_master_1,vaegir_face_young_1, vaegir_face_older_2],


   ["multiplayer_end","{!}multiplayer_end","{!}multiplayer_end", 0, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],
   
   #Player history array
  ["log_array_entry_type",            "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_entry_time",            "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_actor",                 "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_center_object",         "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_center_object_lord",    "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_center_object_faction", "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_troop_object",          "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_troop_object_faction",  "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],
  ["log_array_faction_object",        "{!}Local Merchant","{!}Local Merchant",tf_guarantee_boots|tf_guarantee_armor, 0,0, fac_commoners,[itm_leather_apron,itm_leather_boots,itm_butchering_knife],def_attrib|level(5),wp(40),knows_power_strike_1, merchant_face_1, merchant_face_2],

  ["quick_battle_troop_1","Rodrigo de Braganca","Rodrigo de Braganca", tf_hero,0,0,fac_kingdom_1,
   [itm_long_hafted_knobbed_mace, itm_wooden_shield, itm_iron_staff, itm_throwing_daggers,
    itm_felt_hat, itm_fur_coat, itm_light_leather_boots, itm_leather_gloves],
   str_9|agi_15|int_12|cha_12|level(15),wpex(109,33,132,15,32,100),knows_riding_3|knows_athletics_5|knows_shield_3|knows_weapon_master_3|knows_power_throw_3|knows_power_strike_2|knows_ironflesh_3,0x0000000e240070cd598bb02b9556428c00000000001eabce0000000000000000, swadian_face_old_2],
  ["quick_battle_troop_2","Usiatra","Usiatra", tf_hero|tf_female,0,0,fac_kingdom_1,
   [itm_nomad_bow, itm_barbed_arrows, itm_scimitar, itm_tab_shield_small_round_c, itm_sumpter_horse,
    itm_leather_armor, itm_splinted_greaves],
   str_12|agi_14|int_11|cha_18|level(22),wpex(182,113,112,159,82,115),knows_horse_archery_2|knows_riding_3|knows_athletics_4|knows_shield_2|knows_weapon_master_4|knows_power_draw_2|knows_power_throw_1|knows_power_strike_3|knows_ironflesh_4,0x000000007f004000719b69422165b71300000000001d5d1d0000000000000000, swadian_face_old_2],
  ["quick_battle_troop_3","Hegen","Hegen", tf_hero,0,0,fac_kingdom_1,
   [itm_heavy_lance, itm_sword_two_handed_b, itm_sword_medieval_c, itm_tab_shield_heater_c, itm_warhorse,
    itm_guard_helmet, itm_coat_of_plates, itm_mail_mittens, itm_mail_boots],
   str_18|agi_16|int_12|cha_11|level(24),wpex(90,152,102,31,33,34),knows_riding_5|knows_athletics_5|knows_shield_3|knows_weapon_master_5|knows_power_strike_6|knows_ironflesh_6,0x000000018000324428db8a431491472400000000001e44a90000000000000000, swadian_face_old_2],
  ["quick_battle_troop_4","Konrad","Konrad", tf_hero,0,0,fac_kingdom_1,
   [itm_sword_two_handed_a, itm_mace_4, itm_tab_shield_kite_d,
    itm_bascinet_3, itm_scale_armor, itm_mail_mittens, itm_mail_boots],
   str_18|agi_15|int_12|cha_12|level(24),wpex(130,150,130,30,50,90),knows_riding_2|knows_athletics_5|knows_shield_4|knows_weapon_master_5|knows_power_throw_3|knows_power_strike_6|knows_ironflesh_6,0x000000081700205434db6df4636db8e400000000001db6e30000000000000000, swadian_face_old_2],
  ["quick_battle_troop_5","Sverre","Sverre", tf_hero,0,0,fac_kingdom_1,
   [itm_long_axe, itm_sword_viking_1, itm_light_throwing_axes, itm_tab_shield_round_d,
    itm_nordic_fighter_helmet, itm_byrnie, itm_leather_gloves, itm_leather_boots],
   str_15|agi_15|int_12|cha_12|level(21),wpex(110,130,110,80,15,110),knows_riding_1|knows_athletics_5|knows_shield_4|knows_weapon_master_5|knows_power_draw_2|knows_power_throw_4|knows_power_strike_5|knows_ironflesh_5,0x000000048a00024723134e24cb51c91b00000000001dc6aa0000000000000000, swadian_face_old_2],
  ["quick_battle_troop_6","Borislav","Borislav", tf_hero,0,0,fac_kingdom_1,
   [itm_strong_bow, itm_barbed_arrows, itm_barbed_arrows, itm_shortened_spear,
    itm_leather_warrior_cap, itm_leather_jerkin, itm_leather_gloves, itm_ankle_boots],
   str_12|agi_15|int_15|cha_9|level(18),wpex(70,70,100,140,15,100),knows_horse_archery_2|knows_riding_2|knows_athletics_5|knows_weapon_master_3|knows_power_draw_4|knows_power_throw_3|knows_power_strike_2|knows_ironflesh_2,0x000000089e00444415136e36e34dc8e400000000001d46d90000000000000000, swadian_face_old_2],
  ["quick_battle_troop_7","Stavros","Stavros", tf_hero,0,0,fac_kingdom_1,
   [itm_heavy_crossbow, itm_bolts, itm_sword_medieval_b_small, itm_tab_shield_pavise_c,
    itm_nasal_helmet, itm_padded_leather, itm_leather_gloves, itm_leather_boots],
   str_12|agi_15|int_15|cha_12|level(21),wpex(100,70,70,30,140,80),knows_horse_archery_2|knows_riding_2|knows_athletics_5|knows_shield_3|knows_weapon_master_5|knows_power_throw_2|knows_power_strike_4|knows_ironflesh_4,0x0000000e1400659226e34dcaa46e36db00000000001e391b0000000000000000, swadian_face_old_2],
  ["quick_battle_troop_8","Gamara","Gamara", tf_hero|tf_female,0,0,fac_kingdom_1,
   [itm_throwing_spears, itm_throwing_spears, itm_scimitar, itm_leather_covered_round_shield,
    itm_desert_turban, itm_skirmisher_armor, itm_leather_gloves, itm_sarranid_boots_b],
   str_12|agi_15|int_12|cha_12|level(18),wpex(100,40,100,85,15,130),knows_horse_archery_2|knows_riding_2|knows_athletics_5|knows_shield_2|knows_weapon_master_4|knows_power_draw_2|knows_power_throw_4|knows_power_strike_2|knows_ironflesh_2,0x000000015400300118d36636db6dc8e400000000001db6db0000000000000000, swadian_face_old_2],
  ["quick_battle_troop_9","Aethrod","Aethrod", tf_hero,0,0,fac_kingdom_1,
   [itm_nomad_bow, itm_barbed_arrows, itm_barbed_arrows, itm_scimitar_b,
    itm_splinted_greaves, itm_lamellar_vest],
   str_16|agi_21|int_12|cha_14|level(26),wpex(182,113,112,159,82,115),knows_horse_archery_2|knows_riding_2|knows_athletics_7|knows_shield_2|knows_weapon_master_4|knows_power_draw_7|knows_power_throw_3|knows_power_strike_3|knows_ironflesh_4,0x000000000000210536db6db6db6db6db00000000001db6db0000000000000000, swadian_face_old_2],
  ["quick_battle_troop_10","Zaira","Zaira", tf_hero|tf_female,0,0,fac_kingdom_1,
   [itm_sarranid_cavalry_sword, itm_strong_bow, itm_bodkin_arrows, itm_bodkin_arrows, itm_arabian_horse_b,
    itm_sarranid_felt_head_cloth_b, itm_sarranid_common_dress, itm_sarranid_boots_b],
   str_13|agi_18|int_15|cha_9|level(18),wpex(126,19,23,149,41,26),knows_horse_archery_6|knows_riding_6|knows_weapon_master_2|knows_power_draw_4|knows_power_throw_1|knows_power_strike_4|knows_ironflesh_1,0x0000000502003001471a6a24dc6594cb00000000001da4840000000000000000, swadian_face_old_2],
  ["quick_battle_troop_11","Argo Sendnar","Argo Sendnar", tf_hero,0,0,fac_kingdom_1,
   [itm_morningstar, itm_tab_shield_round_d, itm_war_spear, itm_courser,
    itm_leather_gloves, itm_fur_hat, itm_leather_boots, itm_leather_jacket],
   str_15|agi_12|int_14|cha_20|level(28),wpex(101,35,136,15,17,19),knows_riding_4|knows_athletics_2|knows_shield_4|knows_weapon_master_4|knows_power_strike_5|knows_ironflesh_5,0x0000000e800015125adb702de3459a9c00000000001ea6d00000000000000000, swadian_face_old_2],
  ["quick_battle_troop_12","Captain Ahab (Lab Whaler)","Captain Ahab (Lab Whaler)", tf_hero,0,0,fac_kingdom_4,
   [itm_lab_mini_harpoon_gun, itm_lab_harpoon_bolts, itm_test_harpoon, itm_lab_harpoon_throwing,
    itm_flintlock_pistol, itm_cartridges, itm_leather_gloves, itm_fur_hat, itm_leather_boots, itm_leather_jacket],
   str_16|agi_14|int_14|cha_16|level(26),wp(160)|wp_firearm(240),knows_athletics_5|knows_weapon_master_5|knows_power_throw_5|knows_power_strike_5|knows_ironflesh_5|knows_shield_3,0x0000000e240070cd598bb02b9556428c00000000001eabce0000000000000000, nord_face_older_2],
  ["quick_battle_troops_end","{!}quick_battle_troops_end","{!}quick_battle_troops_end", 0, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],

  ["tutorial_fighter_1","Novice Fighter","Fighters",tf_hero,0,0,fac_kingdom_2,
   [itm_linen_tunic,itm_nomad_boots],
   def_attrib|level(1),wp_melee(10),knows_athletics_1|knows_ironflesh_2|knows_shield_2,0x000000088c1073144252b1929a85569300000000000496a50000000000000000, vaegir_face_older_2],
  ["tutorial_fighter_2","Novice Fighter","Fighters",tf_hero,0,0,fac_kingdom_2,
   [itm_green_tunic,itm_nomad_boots],
   def_attrib|level(1),wp_melee(10),knows_athletics_1|knows_ironflesh_2|knows_shield_2,0x000000088b08049056ab56566135c46500000000001dda1b0000000000000000, vaegir_face_older_2],
  ["tutorial_fighter_3","Regular Fighter","Fighters",tf_hero,0,0,fac_kingdom_2,
   [itm_green_tunic,itm_nomad_boots],
   def_attrib|level(9),wp_melee(50),knows_athletics_1|knows_ironflesh_2|knows_shield_2,0x00000008bc00400654914a3b0d0de74d00000000001d584e0000000000000000, vaegir_face_older_2],
  ["tutorial_fighter_4","Veteran Fighter","Fighters",tf_hero,0,0,fac_kingdom_2,
   [itm_linen_tunic,itm_nomad_boots],
   def_attrib|level(16),wp_melee(110),knows_athletics_1|knows_ironflesh_3|knows_power_strike_2|knows_shield_2,0x000000089910324a495175324949671800000000001cd8ab0000000000000000, vaegir_face_older_2],
  ["tutorial_archer_1","Archer","Archers",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor,0,0,fac_kingdom_2,
   [itm_leather_jerkin,itm_leather_vest,itm_nomad_boots,itm_vaegir_spiked_helmet,itm_vaegir_fur_helmet,itm_vaegir_fur_cap,itm_nomad_cap],
   def_attrib|str_12|level(19),wp_melee(70)|wp_archery(110),knows_ironflesh_1|knows_power_draw_2|knows_athletics_2|knows_power_throw_1,vaegir_face_young_1, vaegir_face_older_2],
  ["tutorial_master_archer","Archery Trainer","Archery Trainer",tf_hero,0,0,fac_kingdom_2,
   [itm_linen_tunic,itm_nomad_boots],
   def_attrib|str_12|level(19),wp_melee(70)|wp_archery(110),knows_ironflesh_1|knows_power_draw_2|knows_athletics_2|knows_power_throw_1,0x0000000ea508540642f34d461d2d54a300000000001d5d9a0000000000000000, vaegir_face_older_2],
  ["tutorial_rider_1","Rider","{!}Vaegir Knights",tf_mounted|tf_guarantee_boots|tf_guarantee_gloves|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_horse|tf_guarantee_shield,0,0,fac_kingdom_2,
   [itm_green_tunic,itm_hunter, itm_saddle_horse,itm_leather_gloves],
   def_attrib|level(24),wp(130),knows_riding_4|knows_shield_2|knows_ironflesh_3|knows_power_strike_2,vaegir_face_middle_1, vaegir_face_older_2],
  ["tutorial_rider_2","Horse archer","{!}Khergit Horse Archers",tf_mounted|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_ranged|tf_guarantee_horse,0,0,fac_kingdom_3,
   [itm_tribal_warrior_outfit,itm_nomad_robe,itm_hide_boots,itm_tab_shield_small_round_a,itm_steppe_horse],
   def_attrib|level(14),wp(80)|wp_archery(110),knows_riding_5|knows_power_draw_3|knows_ironflesh_1|knows_horse_archery_4|knows_power_throw_1,khergit_face_young_1, khergit_face_older_2],
  ["tutorial_master_horseman","Riding Trainer","Riding Trainer",tf_hero,0,0,fac_kingdom_2,
   [itm_leather_vest,itm_nomad_boots],
   def_attrib|str_12|level(19),wp_melee(70)|wp_archery(110),knows_ironflesh_1|knows_power_draw_2|knows_athletics_2|knows_power_throw_1,0x0000000ea0084140478a692894ba185500000000001d4af30000000000000000, vaegir_face_older_2],
   
  ["swadian_merchant","Merchant of Praven","{!}Prominent",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_4,
   [itm_k5_npc_civ_executioner_coat, itm_k5_npc_civ_master_hat, itm_gothic_hv_witchhuntboots, itm_gothic_hv_witch_rapier],def_attrib|level(2),wp(20) | wp_firearm(90),knows_common,man_face_middle_1,mercenary_face_2],
  ["vaegir_merchant","Merchant of Reyvadin","{!}Prominent",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_5,
   [itm_vaeg_wg_colonel_coat, itm_vaeg_papakha_colonel, itm_vaeg_cossack_boots, itm_vaeg_nagant_revolver, itm_vaeg_rifle_ammo, itm_vaeg_shashka_1881],def_attrib|level(2),wp(20) | wp_firearm(90),knows_common,man_face_middle_1,mercenary_face_2],
  ["khergit_merchant","Merchant of Tulga","{!}Prominent",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet|tf_guarantee_ranged,0,reserved,fac_kingdom_1,
   [itm_kherg_civ_marshal, itm_kherg_civ_tophat_blk, itm_kherg_cowboy_boots, itm_kherg_colt_dragoon, itm_kherg_cartridges_ammo, itm_kherg_cavalry_sabre],str_8|agi_5|int_4|cha_4|level(2),wp_one_handed(120) | wp_firearm(150),knows_common,man_face_middle_1,mercenary_face_2],
  ["nord_merchant","Merchant of Sargoth","{!}Prominent",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_2,
   [itm_k4_npc_civ_mahogany_captain_coat, itm_k4_npc_civ_tricorne_a, itm_k4_wh_wader_boots_russet, itm_k4_wh_whaler_butcher_cleaver],def_attrib|level(2),wp(20),knows_common,man_face_middle_1,mercenary_face_2],
  ["rhodok_merchant","Merchant of Jelkala","{!}Prominent",tf_hero|tf_randomize_face|tf_guarantee_armor|tf_guarantee_boots|tf_guarantee_helmet,0,reserved,fac_kingdom_3,
   [itm_inns_pc_mlk_coat, itm_ve_civilian_hat2, itm_wf_black_boots, itm_inns_be_sidearm_colt_m1851_navy, itm_inns_be_ammo_pistol, itm_swad_baton_short],def_attrib|level(2),wp(20) | wp_firearm(90),knows_common,man_face_middle_1,mercenary_face_2],
  ["sarranid_merchant", "Merchant", "{!}Merchant", tf_hero|tf_undead, 0, reserved, fac_kingdom_6, [itm_necrohelm6, itm_necroarmor6, itm_necrogauntlets6, itm_necrogreaves6], def_attrib|level(5), wp(40), knows_inventory_management_10, undead_face1, undead_face2],
  ["startup_merchants_end","startup_merchants_end","startup_merchants_end",tf_hero, 0,0, fac_commoners,[],def_attrib|level(2),wp(20),knows_inventory_management_10,0],
 
  ["sea_raider_leader","Sea Raider Captain","Sea Raider Captains",tf_hero|tf_guarantee_all_wo_ranged,0,0,fac_outlaws,
   [itm_inns_pc_corsair_armor_commander, itm_inns_pc_corsair_captain_hat, itm_inns_pc_corsair_scale_greaves, itm_inns_pc_cb_diplomat_cutlass, itm_inns_pc_corsair_pike, itm_inns_pc_blunderbus, itm_wf_cartridges_5, itm_empire_med_shield6],
   def_attrib|level(24),wp(110),knows_ironflesh_2|knows_power_strike_2|knows_power_draw_3|knows_power_throw_2|knows_riding_1|knows_athletics_2,nord_face_young_1, nord_face_old_2],

  ["looter_leader","Robber","Looters",tf_hero,0,0,fac_outlaws,
   [itm_hatchet,itm_club,itm_butchering_knife,itm_falchion,itm_rawhide_coat,itm_stones,itm_nomad_armor,itm_nomad_armor,itm_woolen_cap,itm_woolen_cap,itm_nomad_boots,itm_wrapping_boots],
   def_attrib|level(4),wp(20),knows_common,0x00000001b80032473ac49738206626b200000000001da7660000000000000000, bandit_face2],
   
  ["bandit_leaders_end","bandit_leaders_end","bandit_leaders_end",tf_hero, 0,0, fac_commoners,[],def_attrib|level(2),wp(20),knows_inventory_management_10,0],   
  
  ["relative_of_merchant", "Merchant's Brother", "{!}Prominent",tf_hero,0,0,fac_kingdom_2,
   [itm_linen_tunic,itm_nomad_boots],
   def_attrib|level(1),wp_melee(10),knows_athletics_1|knows_ironflesh_2|knows_shield_2, 0x00000000320410022d2595495491afa400000000001d9ae30000000000000000, mercenary_face_2],   
   
  ["relative_of_merchants_end","relative_of_merchants_end","relative_of_merchants_end",tf_hero, 0,0, fac_commoners,[],def_attrib|level(2),wp(20),knows_inventory_management_10,0],     

  ["swadian_crossbowman_multiplayer_coop_tier_1","Swadian Crossbowman","Swadian Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_hunting_crossbow,itm_bolts,itm_fighting_pick,itm_tab_shield_heater_a,itm_arming_cap,itm_padded_cloth,itm_ankle_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_infantry_multiplayer_coop_tier_1","Swadian Infantry","Swadian Infantry",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_spiked_club,itm_tab_shield_heater_b,itm_felt_hat,itm_leather_apron,itm_wrapping_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_man_at_arms_multiplayer_coop_tier_1","Swadian Man at Arms","Swadian Men at Arms",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_light_lance,itm_sword_medieval_b_small,itm_tab_shield_heater_a,itm_leather_cap,itm_leather_gloves,itm_padded_cloth,itm_wrapping_boots,itm_warhorse],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_archer_multiplayer_coop_tier_1","Vaegir Archer","Vaegir Archers",tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_arrows,itm_axe,itm_hunting_bow,itm_linen_tunic,itm_nomad_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_spearman_multiplayer_coop_tier_1","Vaegir Spearman","Vaegir spearman",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_2,
   [itm_tab_shield_kite_a, itm_axe,itm_rawhide_coat,itm_hide_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_horseman_multiplayer_coop_tier_1","Vaegir Horseman","Vaegir Horsemen",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_spear,itm_tab_shield_kite_cav_a,itm_linen_tunic,itm_hide_boots,itm_hunter],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_veteran_horse_archer_multiplayer_coop_tier_1","Khergit Horse Archer","Khergit Horse Archers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_1,itm_nomad_bow,itm_arrows,itm_steppe_armor,itm_hide_boots,itm_steppe_horse],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_infantry_multiplayer_coop_tier_1","Khergit Infantry","Khergit Infantries",tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_1,itm_tab_shield_small_round_a,itm_steppe_armor,itm_hide_boots,itm_leather_gloves],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_lancer_multiplayer_coop_tier_1","Khergit Lancer","Khergit Lancers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_spear,itm_tab_shield_small_round_a,itm_steppe_armor,itm_steppe_cap,itm_hide_boots,itm_leather_gloves,itm_courser],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_archer_multiplayer_coop_tier_1","Nord Archer","Nord Archers",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_arrows,itm_sword_viking_2_small,itm_short_bow,itm_blue_tunic,itm_leather_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_veteran_multiplayer_coop_tier_1","Nord Huscarl","Nord Huscarls",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_sword_viking_1,itm_one_handed_war_axe_a,itm_tab_shield_round_a,itm_blue_tunic,itm_leather_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_scout_multiplayer_coop_tier_1","Nord Scout","Nord Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_javelin,itm_war_spear,itm_tab_shield_small_round_a,itm_blue_tunic,itm_leather_boots,itm_saddle_horse],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_veteran_crossbowman_multiplayer_coop_tier_1","Rhodok Crossbowman","Rhodok Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_crossbow,itm_bolts,itm_fighting_pick,itm_tab_shield_pavise_a,itm_tunic_with_green_cape,itm_ankle_boots],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_sergeant_multiplayer_coop_tier_1","Rhodok Sergeant","Rhodok Sergeants",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_military_cleaver_b,itm_tab_shield_pavise_a,itm_darts,itm_green_tunic,itm_ankle_boots,itm_leather_cap],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_horseman_multiplayer_coop_tier_1","Rhodok Horseman","Rhodok Horsemen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_tab_shield_heater_cav_a, itm_light_lance, itm_green_tunic,itm_ankle_boots,itm_padded_coif,itm_saddle_horse],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_archer_multiplayer_coop_tier_1","Sarranid Archer","Sarranid Archers",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_arrows,itm_sarranid_mace_1,itm_short_bow,itm_sarranid_cloth_robe, itm_sarranid_boots_b],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_footman_multiplayer_coop_tier_1","Sarranid Footman","Sarranid footman",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_tab_shield_kite_a, itm_sarranid_axe_a,itm_sarranid_cloth_robe, itm_sarranid_boots_b],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_mamluke_multiplayer_coop_tier_1","Sarranid Mamluke","Sarranid Mamluke",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_lance,itm_tab_shield_small_round_a,itm_sarranid_cloth_robe, itm_sarranid_boots_b,itm_arabian_horse_a],
    level(4)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],

  ["swadian_crossbowman_multiplayer_coop_tier_2","Swadian Crossbowman","Swadian Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_spiked_club,itm_crossbow,itm_bolts,itm_tab_shield_heater_b,itm_arming_cap,itm_red_gambeson,itm_ankle_boots],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_infantry_multiplayer_coop_tier_2","Swadian Infantry","Swadian Infantry",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_sword_medieval_b,itm_tab_shield_heater_c,itm_spear,itm_mail_coif,itm_leather_gloves,itm_mail_with_tunic_red,itm_ankle_boots],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_man_at_arms_multiplayer_coop_tier_2","Swadian Man at Arms","Swadian Men at Arms",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_lance,itm_sword_medieval_a,itm_tab_shield_heater_b,itm_helmet_with_neckguard,itm_leather_gloves,itm_haubergeon,itm_leather_boots,itm_warhorse],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_archer_multiplayer_coop_tier_2","Vaegir Archer","Vaegir Archers",tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_barbed_arrows,itm_axe,itm_nomad_bow,itm_leather_vest,itm_nomad_boots,itm_vaegir_fur_helmet],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_spearman_multiplayer_coop_tier_2","Vaegir Spearman","Vaegir spearman",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_2,
   [itm_javelin,itm_scimitar,itm_tab_shield_kite_b,itm_leather_jerkin,itm_nomad_boots,itm_vaegir_lamellar_helmet,itm_leather_gloves],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_horseman_multiplayer_coop_tier_2","Vaegir Horseman","Vaegir Horsemen",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_war_spear,itm_tab_shield_kite_cav_b,itm_javelin,itm_studded_leather_coat,itm_leather_gloves,itm_nomad_boots,itm_vaegir_lamellar_helmet,itm_hunter],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_veteran_horse_archer_multiplayer_coop_tier_2","Khergit Horse Archer","Khergit Horse Archers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_2,itm_khergit_bow,itm_barbed_arrows,itm_steppe_armor,itm_leather_steppe_cap_a,itm_nomad_boots,itm_steppe_horse],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_infantry_multiplayer_coop_tier_2","Khergit Infantry","Khergit Infantries",tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_2,itm_tab_shield_small_round_b,itm_javelin,itm_tribal_warrior_outfit,itm_nomad_boots,itm_leather_gloves],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_lancer_multiplayer_coop_tier_2","Khergit Lancer","Khergit Lancers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_war_spear,itm_tab_shield_small_round_b,itm_javelin,itm_tribal_warrior_outfit,itm_leather_steppe_cap_b,itm_nomad_boots,itm_courser],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_archer_multiplayer_coop_tier_2","Nord Archer","Nord Archers",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_arrows,itm_sword_viking_2,itm_long_bow,itm_leather_jerkin,itm_leather_boots,itm_nordic_archer_helmet],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_veteran_multiplayer_coop_tier_2","Nord Huscarl","Nord Huscarls",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_one_handed_war_axe_a,itm_tab_shield_round_b,itm_throwing_axes,itm_leather_jerkin,itm_leather_boots,itm_nordic_footman_helmet,itm_leather_gloves],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_scout_multiplayer_coop_tier_2","Nord Scout","Nord Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_javelin,itm_lance,itm_tab_shield_small_round_a,itm_leather_jerkin,itm_leather_boots,itm_leather_gloves,itm_nordic_footman_helmet,itm_saddle_horse],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_veteran_crossbowman_multiplayer_coop_tier_2","Rhodok Crossbowman","Rhodok Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_heavy_crossbow,itm_bolts,itm_club_with_spike_head,itm_tab_shield_pavise_b,itm_leather_armor,itm_leather_boots,itm_leather_gloves,itm_leather_cap],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_sergeant_multiplayer_coop_tier_2","Rhodok Sergeant","Rhodok Sergeants",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_military_cleaver_b,itm_tab_shield_pavise_b,itm_war_darts,itm_padded_cloth,itm_leather_boots,itm_leather_gloves,itm_footman_helmet],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_horseman_multiplayer_coop_tier_2","Rhodok Horseman","Rhodok Horsemen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_tab_shield_heater_cav_b, itm_heavy_lance,itm_javelin,itm_padded_cloth,itm_leather_boots,itm_leather_gloves,itm_footman_helmet,itm_saddle_horse],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_archer_multiplayer_coop_tier_2","Sarranid Archer","Sarranid Archers",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_barbed_arrows,itm_sarranid_mace_1,itm_nomad_bow,itm_archers_vest,itm_desert_turban,itm_leather_gloves,itm_sarranid_boots_b],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_footman_multiplayer_coop_tier_2","Sarranid Footman","Sarranid footman",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_tab_shield_kite_b, itm_sarranid_axe_b,itm_javelin,itm_archers_vest,itm_sarranid_warrior_cap,itm_leather_gloves,itm_sarranid_boots_b],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_mamluke_multiplayer_coop_tier_2","Sarranid Mamluke","Sarranid Mamluke",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_heavy_lance,itm_tab_shield_small_round_b,itm_javelin,itm_archers_vest, itm_sarranid_warrior_cap,itm_leather_gloves,itm_sarranid_boots_b,itm_arabian_horse_a],
    level(5)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],

  ["swadian_crossbowman_multiplayer_coop_tier_3","Swadian Crossbowman","Swadian Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_sword_medieval_b,itm_heavy_crossbow,itm_steel_bolts,itm_tab_shield_heater_c,itm_segmented_helmet,itm_leather_jerkin,itm_leather_boots],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_infantry_multiplayer_coop_tier_3","Swadian Infantry","Swadian Infantry",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_bastard_sword_a,itm_awlpike,itm_tab_shield_heater_c,itm_bascinet,itm_mail_mittens,itm_mail_with_surcoat,itm_mail_chausses],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_man_at_arms_multiplayer_coop_tier_3","Swadian Man at Arms","Swadian Men at Arms",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_heavy_lance,itm_bastard_sword_b,itm_tab_shield_heater_cav_a,itm_flat_topped_helmet,itm_mail_mittens,itm_mail_with_surcoat,itm_mail_chausses,itm_warhorse],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_archer_multiplayer_coop_tier_3","Vaegir Archer","Vaegir Archers",tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_barbed_arrows,itm_scimitar_b,itm_strong_bow,itm_leather_jerkin,itm_splinted_leather_greaves,itm_vaegir_spiked_helmet,itm_leather_gloves],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_spearman_multiplayer_coop_tier_3","Vaegir Spearman","Vaegir spearman",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_2,
   [itm_scimitar_b, itm_tab_shield_kite_b,itm_javelin,itm_lamellar_armor,itm_splinted_leather_greaves,itm_vaegir_lamellar_helmet,itm_leather_gloves],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_horseman_multiplayer_coop_tier_3","Vaegir Horseman","Vaegir Horsemen",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_heavy_lance,itm_tab_shield_kite_cav_b, itm_javelin,itm_lamellar_armor,itm_splinted_leather_greaves,itm_vaegir_lamellar_helmet,itm_hunter,itm_mail_mittens],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_veteran_horse_archer_multiplayer_coop_tier_3","Khergit Horse Archer","Khergit Horse Archers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_sword_khergit_3,itm_strong_bow,itm_khergit_arrows,itm_tribal_warrior_outfit,itm_leather_steppe_cap_c,itm_khergit_leather_boots,itm_steppe_horse],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_infantry_multiplayer_coop_tier_3","Khergit Infantry","Khergit Infantries",tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_hafted_blade_a,itm_javelin,itm_leather_steppe_cap_c,itm_lamellar_armor,itm_splinted_leather_greaves,itm_mail_mittens],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_lancer_multiplayer_coop_tier_3","Khergit Lancer","Khergit Lancers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_heavy_lance,itm_tab_shield_small_round_a,itm_lamellar_armor,itm_leather_steppe_cap_c,itm_splinted_leather_greaves,itm_courser],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_archer_multiplayer_coop_tier_3","Nord Archer","Nord Archers",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_barbed_arrows,itm_sword_viking_3,itm_long_bow,itm_leather_jerkin,itm_leather_boots,itm_nordic_veteran_archer_helmet,itm_leather_gloves],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_veteran_multiplayer_coop_tier_3","Nord Huscarl","Nord Huscarls",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_one_handed_war_axe_b,itm_tab_shield_round_d,itm_heavy_throwing_axes,itm_mail_shirt,itm_splinted_leather_greaves,itm_nordic_huscarl_helmet],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_scout_multiplayer_coop_tier_3","Nord Scout","Nord Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_throwing_spears,itm_heavy_lance,itm_tab_shield_small_round_b,itm_mail_shirt,itm_splinted_leather_greaves,itm_nordic_fighter_helmet,itm_saddle_horse],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_veteran_crossbowman_multiplayer_coop_tier_3","Rhodok Crossbowman","Rhodok Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_sniper_crossbow,itm_steel_bolts,itm_military_cleaver_c,itm_tab_shield_pavise_c,itm_padded_cloth,itm_leather_boots,itm_footman_helmet,itm_leather_gloves],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_sergeant_multiplayer_coop_tier_3","Rhodok Sergeant","Rhodok Sergeants",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_tab_shield_pavise_c,itm_military_cleaver_c,itm_javelin,itm_ragged_outfit,itm_splinted_greaves,itm_kettle_hat,itm_mail_mittens],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_horseman_multiplayer_coop_tier_3","Rhodok Horseman","Rhodok Horsemen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_javelin,itm_tab_shield_heater_cav_b, itm_heavy_lance, itm_ragged_outfit,itm_splinted_greaves,itm_bascinet_2,itm_mail_mittens,itm_saddle_horse],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_archer_multiplayer_coop_tier_3","Sarranid Archer","Sarranid Archers",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_khergit_arrows,itm_sarranid_mace_1,itm_nomad_bow,itm_archers_vest,itm_sarranid_mail_coif,itm_leather_gloves,itm_sarranid_boots_c],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_footman_multiplayer_coop_tier_3","Sarranid Footman","Sarranid footman",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_jarid, itm_tab_shield_kite_c, itm_sarranid_axe_b,itm_sarranid_mail_shirt,itm_sarranid_mail_coif,itm_mail_mittens,itm_sarranid_boots_c],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_mamluke_multiplayer_coop_tier_3","Sarranid Mamluke","Sarranid Mamluke",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_heavy_lance,itm_tab_shield_small_round_b,itm_jarid,itm_sarranid_cavalry_robe,itm_sarranid_horseman_helmet,itm_mail_mittens,itm_sarranid_boots_c,itm_arabian_horse_a],
    level(6)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],

  ["swadian_crossbowman_multiplayer_coop_tier_4","Swadian Crossbowman","Swadian Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_sword_medieval_b,itm_sniper_crossbow,itm_steel_bolts,itm_tab_shield_heater_c,itm_helmet_with_neckguard,itm_leather_gloves,itm_haubergeon,itm_mail_chausses],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_infantry_multiplayer_coop_tier_4","Swadian Infantry","Swadian Infantry",tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_bastard_sword_b,itm_awlpike_long,itm_tab_shield_heater_d,itm_guard_helmet,itm_gauntlets,itm_coat_of_plates,itm_iron_greaves],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["swadian_man_at_arms_multiplayer_coop_tier_4","Swadian Man at Arms","Swadian Men at Arms",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_1,
   [itm_great_lance,itm_morningstar,itm_tab_shield_heater_cav_b,itm_great_helmet,itm_gauntlets,itm_coat_of_plates_red,itm_plate_boots,itm_warhorse],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_archer_multiplayer_coop_tier_4","Vaegir Archer","Vaegir Archers",tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_barbed_arrows,itm_bardiche,itm_war_bow,itm_lamellar_vest,itm_splinted_leather_greaves,itm_vaegir_lamellar_helmet,itm_leather_gloves],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_spearman_multiplayer_coop_tier_4","Vaegir Spearman","Vaegir spearman",tf_guarantee_ranged|tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_helmet|tf_guarantee_ranged|tf_guarantee_shield,0,0,fac_kingdom_2,
   [itm_bardiche,itm_javelin,itm_vaegir_elite_armor,itm_splinted_greaves,itm_vaegir_war_helmet,itm_mail_mittens],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["vaegir_horseman_multiplayer_coop_tier_4","Vaegir Horseman","Vaegir Horsemen",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_2,
   [itm_heavy_lance,itm_tab_shield_kite_cav_b,itm_javelin,itm_vaegir_elite_armor,itm_splinted_greaves,itm_hunter,itm_vaegir_war_helmet,itm_scale_gauntlets],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_veteran_horse_archer_multiplayer_coop_tier_4","Khergit Horse Archer","Khergit Horse Archers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_hafted_blade_b,itm_strong_bow,itm_khergit_arrows,itm_lamellar_vest_khergit,itm_khergit_guard_helmet,itm_splinted_leather_greaves,itm_steppe_horse],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_infantry_multiplayer_coop_tier_4","Khergit Infantry","Khergit Infantries",tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_hafted_blade_b,itm_tab_shield_small_round_a,itm_jarid,itm_khergit_elite_armor,itm_khergit_guard_boots,itm_khergit_war_helmet,itm_lamellar_gauntlets],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["khergit_lancer_multiplayer_coop_tier_4","Khergit Lancer","Khergit Lancers",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_3,
   [itm_great_lance,itm_tab_shield_small_round_c,itm_khergit_elite_armor,itm_khergit_war_helmet,itm_khergit_guard_boots,itm_lamellar_gauntlets,itm_courser],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_archer_multiplayer_coop_tier_4","Nord Archer","Nord Archers",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_khergit_arrows,itm_sword_viking_3,itm_long_bow,itm_byrnie,itm_splinted_leather_greaves,itm_nordic_footman_helmet,itm_leather_gloves],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_veteran_multiplayer_coop_tier_4","Nord Huscarl","Nord Huscarls",tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_great_axe,itm_tab_shield_round_e,itm_heavy_throwing_axes,itm_banded_armor,itm_mail_boots,itm_nordic_warlord_helmet],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["nord_scout_multiplayer_coop_tier_4","Nord Scout","Nord Scouts",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_4,
   [itm_throwing_spears,itm_great_lance,itm_tab_shield_small_round_c,itm_mail_hauberk,itm_splinted_leather_greaves,itm_nordic_huscarl_helmet,itm_saddle_horse],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_veteran_crossbowman_multiplayer_coop_tier_4","Rhodok Crossbowman","Rhodok Crossbowmen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_sniper_crossbow,itm_steel_bolts,itm_sledgehammer,itm_tab_shield_pavise_d,itm_mail_with_tunic_green,itm_kettle_hat,itm_splinted_greaves,itm_leather_gloves],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_sergeant_multiplayer_coop_tier_4","Rhodok Sergeant","Rhodok Sergeants",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_two_handed_cleaver,itm_tab_shield_pavise_d,itm_javelin,itm_surcoat_over_mail,itm_iron_greaves,itm_gauntlets,itm_full_helm,],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["rhodok_horseman_multiplayer_coop_tier_4","Rhodok Horseman","Rhodok Horsemen",tf_guarantee_all,0,0,fac_kingdom_5,
   [itm_javelin,itm_tab_shield_heater_cav_b, itm_great_lance, itm_surcoat_over_mail,itm_iron_greaves,itm_gauntlets,itm_full_helm,itm_saddle_horse],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_archer_multiplayer_coop_tier_4","Sarranid Archer","Sarranid Archers",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_khergit_arrows,itm_sarranid_two_handed_mace_1,itm_strong_bow,itm_sarranid_mail_shirt,itm_sarranid_mail_coif,itm_leather_gloves,itm_sarranid_boots_d],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_footman_multiplayer_coop_tier_4","Sarranid Footman","Sarranid footman",tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_bamboo_spear, itm_tab_shield_kite_c, itm_arabian_sword_a,itm_sarranid_elite_armor,itm_sarranid_veiled_helmet,itm_scale_gauntlets, itm_sarranid_boots_d],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],
  ["sarranid_mamluke_multiplayer_coop_tier_4","Sarranid Mamluke","Sarranid Mamluke",tf_mounted|tf_guarantee_all,0,0,fac_kingdom_6,
   [itm_arabian_sword_a,itm_lance,itm_tab_shield_small_round_c,itm_mamluke_mail,itm_sarranid_veiled_helmet,itm_scale_gauntlets, itm_sarranid_boots_d,itm_arabian_horse_a],
    level(7)|str_20, wp(300), knows_power_draw_10|knows_power_throw_10|knows_riding_10, 0, 0],

   ["coop_faction_troop_templates_end","{!}multiplayer_end","{!}multiplayer_end", 0, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],
   #tier 1
  ["npc1_1","Borcha","Borcha",tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_khergit_armor,itm_nomad_boots,itm_knife, itm_courser],
   str_16|agi_17|int_6|cha_30|level(25),wpex(250,80,140,160,90,250),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_ironflesh_1|knows_power_strike_7|knows_pathfinding_3|knows_athletics_5|knows_tracking_1|knows_riding_6|knows_power_throw_7|knows_power_draw_5, #skills 2/3 player at that level
   0x00000004bf086143259d061a9046e23500000000001db52c0000000000000000],
  ["npc2_1","Marnid","Marnid", tf_hero|tf_unmoveable_in_party_window, 0,reserved, fac_commoners,[itm_linen_tunic,itm_hide_boots,itm_club, itm_saddle_horse],
   str_14|agi_17|int_6|cha_30|level(25),wpex(240,130,170,150,170,90),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_trade_2|knows_weapon_master_1|knows_ironflesh_1|knows_wound_treatment_1|knows_athletics_5|knows_first_aid_1|knows_leadership_1|knows_riding_4|knows_power_strike_7|knows_power_draw_3|knows_power_throw_3,
   0x000000019d004001570b893712c8d28d00000000001dc8990000000000000000],
  ["npc3_1","Ymira","Ymira",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_dress,itm_woolen_hose,itm_knife, itm_hunter],
   str_24|agi_13|int_6|cha_30|level(25),wpex(190,80,240,180,180,80),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_wound_treatment_1|knows_trade_1|knows_first_aid_3|knows_surgery_1|knows_athletics_6|knows_riding_8|knows_power_strike_5|knows_power_draw_3|knows_power_throw_3,
   0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ["npc4_1","Rolf","Rolf",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_leather_jerkin,itm_nomad_boots, itm_sword_medieval_a, itm_hunter],
   str_20|agi_13|int_6|cha_30|level(25),wpex(210,230,200,90,100,95),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_weapon_master_2|knows_power_strike_9|knows_riding_8|knows_athletics_7|knows_power_throw_3|knows_first_aid_1|knows_surgery_1|knows_tactics_2|knows_leadership_2|knows_power_draw_2,
   0x000000057f1074002c75c6a8a58ad72e00000000001e1a890000000000000000],
  ["npc5_1","Baheshtur","Baheshtur",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_nomad_vest,itm_nomad_boots, itm_sword_khergit_1, itm_steppe_horse],
   str_18|agi_13|int_6|cha_30|level(25),wpex(160,80,130,250,50,230),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_riding_7|knows_horse_archery_9|knows_power_draw_8|knows_leadership_2|knows_weapon_master_1|knows_power_strike_5|knows_power_throw_8|knows_athletics_5,
   0x000000088910318b5c6f972328324a6200000000001cd3310000000000000000],
  ["npc6_1","Firentis","Firentis",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_tabard,itm_nomad_boots, itm_sword_medieval_a, itm_sumpter_horse],
   str_20|agi_19|int_6|cha_30|level(25),wpex(240,210,180,90,100,80),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_riding_7|knows_weapon_master_2|knows_athletics_8|knows_trainer_1|knows_leadership_1|knows_power_strike_7|knows_power_draw_2|knows_power_throw_3,
  0x00000002050052036a1895d0748f3ca30000000000000f0b0000000000000000],
  ["npc7_1","Deshavi","Deshavi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_ragged_outfit,itm_wrapping_boots, itm_hunting_bow, itm_arrows, itm_quarter_staff, itm_arabian_horse_b],
   str_16|agi_13|int_6|cha_30|level(25),wpex(90,80,230,280,110,130),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_tracking_2|knows_athletics_8|knows_spotting_1|knows_pathfinding_1|knows_power_draw_10|knows_riding_4|knows_power_strike_6|knows_power_throw_5,
   0x00000001fc08400533a15297634d44f400000000001e02db0000000000000000],
  ["npc8_1","Matheld","Matheld",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_tribal_warrior_outfit,itm_nomad_boots, itm_sword_viking_1, itm_courser],
   str_18|agi_15|int_6|cha_30|level(25),wpex(190,250,80,120,80,250),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_weapon_master_3|knows_athletics_10|knows_leadership_3|knows_tactics_1|knows_riding_4|knows_power_strike_10|knows_power_draw_2|knows_power_throw_8,
   0x00000005800c000637db8314e331e76e00000000001c46db0000000000000000],
  ["npc9_1","Alayen","Alayen",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_tabard,itm_nomad_boots, itm_sword_medieval_b_small, itm_courser],
   str_22|agi_19|int_6|cha_30|level(25),wpex(80,230,130,220,70,160),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_weapon_master_1|knows_riding_4|knows_athletics_6|knows_leadership_1|knows_tactics_1|knows_power_strike_4|knows_power_draw_7|knows_power_throw_5,
   0x000000030100300f499d5b391b6db8d300000000001dc2e10000000000000000],
  ["npc10_1","Bunduk","Bunduk",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_padded_leather,itm_nomad_boots, itm_crossbow, itm_bolts, itm_pickaxe, itm_saddle_horse],
   str_24|agi_19|int_6|cha_30|level(25),wpex(170,80,80,160,290,150),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_weapon_master_3|knows_tactics_1|knows_leadership_1|knows_ironflesh_3|knows_trainer_2|knows_first_aid_2|knows_riding_4|knows_power_strike_5|knows_power_draw_5|knows_power_throw_5|knows_athletics_7,
   0x0000000a3f081006572c91c71c8d46cb00000000001e468a0000000000000000],
  ["npc11_1","Katrin","Katrin",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_leather_apron, itm_falchion, itm_wrapping_boots, itm_sumpter_horse],
   str_16|agi_17|int_6|cha_30|level(25),wpex(140,230,130,80,210,170),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_weapon_master_1|knows_first_aid_1|knows_wound_treatment_2|knows_ironflesh_3|knows_inventory_management_5|knows_riding_4|knows_power_strike_5|knows_power_draw_2|knows_power_throw_7|knows_athletics_5,
   0x0000000d7f0400035915aa226b4d975200000000001ea49e0000000000000000],
  ["npc12_1","Jeremus","Jeremus",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_pilgrim_disguise,itm_nomad_boots, itm_staff, itm_sumpter_horse],
   str_16|agi_17|int_6|cha_30|level(25),wpex(120,110,290,80,110,120),   knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_ironflesh_1|knows_power_strike_7|knows_surgery_4|knows_wound_treatment_3|knows_first_aid_3|knows_riding_4|knows_power_draw_2|knows_power_throw_3|knows_athletics_7,
   0x000000078000500e4f8ba62a9cd5d36d00000000001e36250000000000000000],
  ["npc13_1","Nizar","Nizar",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_nomad_robe,itm_nomad_boots, itm_scimitar, itm_courser],
   str_14|agi_17|int_6|cha_30|level(25),wpex(250,80,140,210,110,140),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_riding_9|knows_leadership_2|knows_athletics_5|knows_ironflesh_2|knows_power_strike_6|knows_weapon_master_1|knows_power_draw_7|knows_power_throw_4,
   0x00000004bf0475c85f4e9592de4e574c00000000001e369c0000000000000000],
  ["npc14_1","Lezalit","Lezalit",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_nobleman_outfit,itm_nomad_boots, itm_sword_medieval_b_small, itm_courser],
   str_18|agi_19|int_6|cha_30|level(25),wpex(280,170,170,170,170,180),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_trainer_4|knows_weapon_master_3|knows_leadership_2|knows_power_strike_1|knows_riding_7|knows_power_strike_7|knows_power_draw_6|knows_power_throw_6|knows_athletics_8,
   0x00000001a410259144d5d1d6eb55e96a00000000001db0db0000000000000000],
  ["npc15_1","Artimenner","Artimenner",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_rich_outfit,itm_nomad_boots, itm_sword_medieval_b_small, itm_hunter],
   str_18|agi_13|int_6|cha_30|level(25),wpex(190,290,130,210,90,90),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_tactics_2|knows_engineer_4|knows_trade_3|knows_tracking_1|knows_spotting_1|knows_riding_6|knows_power_strike_7|knows_power_draw_7|knows_power_throw_3|knows_athletics_5,
   0x0000000f2e1021862b4b9123594eab5300000000001d55360000000000000000],
  ["npc16_1","Klethi","Klethi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_peasant_dress,itm_nomad_boots, itm_dagger, itm_throwing_knives, itm_saddle_horse],
   str_14|agi_17|int_6|cha_30|level(25),wpex(260,10,100,160,30,300),knows_tracking_10|knows_engineer_10|knows_first_aid_10|knows_surgery_10|knows_wound_treatment_10|knows_tactics_10|knows_trainer_10|knows_looting_10|
   knows_power_throw_10|knows_athletics_10|knows_power_strike_8|knows_riding_4|knows_power_draw_5,
   0x00000000000c100739ce9c805d2f381300000000001cc7ad0000000000000000],
   
    #tier 2
  ["npc1_2","Borcha","Borcha",tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_leather_steppe_cap_c,itm_leather_gloves,itm_nomad_robe,itm_hide_boots,itm_sword_medieval_b_small, itm_courser],
   str_16|agi_17|int_12|cha_7|level(14),wp(60),knows_tracker_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_pathfinding_3|knows_athletics_2|knows_tracking_1|knows_riding_2, #skills 2/3 player at that level
   0x00000004bf086143259d061a9046e23500000000001db52c0000000000000000],
  ["npc2_2","Marnid","Marnid", tf_hero|tf_unmoveable_in_party_window, 0,reserved, fac_commoners,[itm_nasal_helmet,itm_padded_leather,itm_leather_boots,itm_mace_2,itm_tab_shield_small_round_a, itm_saddle_horse],
   str_14|agi_17|int_11|cha_6|level(14),wp(40),knows_merchant_npc|
   knows_trade_2|knows_weapon_master_1|knows_ironflesh_1|knows_wound_treatment_1|knows_athletics_2|knows_first_aid_1|knows_leadership_1,
   0x000000019d004001570b893712c8d28d00000000001dc8990000000000000000],
  ["npc3_2","Ymira","Ymira",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_head_wrappings,itm_leather_jerkin,itm_wrapping_boots,itm_sword_medieval_b_small, itm_hunter],
   str_24|agi_13|int_11|cha_6|level(14),wp(20),knows_merchant_npc|
   knows_wound_treatment_1|knows_trade_1|knows_first_aid_3|knows_surgery_1|knows_athletics_1|knows_riding_1,
   0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ["npc4_2","Rolf","Rolf",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_kettle_hat,itm_leather_gloves,itm_studded_leather_coat,itm_leather_boots,itm_sword_medieval_c,itm_tab_shield_heater_c, itm_hunter],
   str_20|agi_13|int_13|cha_10|level(27),wp(110),knows_warrior_npc|
   knows_weapon_master_2|knows_power_strike_2|knows_riding_2|knows_athletics_2|knows_power_throw_2|knows_first_aid_1|knows_surgery_1|knows_tactics_2|knows_leadership_2,
   0x000000057f1074002c75c6a8a58ad72e00000000001e1a890000000000000000],
  ["npc5_2","Baheshtur","Baheshtur",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_khergit_2, itm_tab_shield_small_round_b, itm_leather_steppe_cap_b, itm_tribal_warrior_outfit, itm_khergit_leather_boots, itm_steppe_horse],
   str_18|agi_13|int_12|cha_7|level(23),wp(90),knows_warrior_npc|
   knows_riding_2|knows_horse_archery_3|knows_power_draw_3|knows_leadership_2|knows_weapon_master_1,
   0x000000088910318b5c6f972328324a6200000000001cd3310000000000000000],
  ["npc6_2","Firentis","Firentis",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_bastard_sword_a, itm_mail_coif, itm_mail_with_tunic_red, itm_ankle_boots, itm_sumpter_horse],
   str_20|agi_19|int_10|cha_5|level(25),wp(105),knows_warrior_npc|
   knows_riding_2|knows_weapon_master_2|knows_power_strike_2|knows_athletics_3|knows_trainer_1|knows_leadership_1,
  0x00000002050052036a1895d0748f3ca30000000000000f0b0000000000000000],
  ["npc7_2","Deshavi","Deshavi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_voulge, itm_short_bow, itm_barbed_arrows, itm_nordic_fighter_helmet, itm_leather_gloves, itm_studded_leather_coat, itm_leather_boots, itm_arabian_horse_b],
   str_16|agi_13|int_10|cha_6|level(17),wp(80),knows_tracker_npc|
   knows_tracking_2|knows_athletics_2|knows_spotting_1|knows_pathfinding_1|knows_power_draw_2,
   0x00000001fc08400533a15297634d44f400000000001e02db0000000000000000],
  ["npc8_2","Matheld","Matheld",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_viking_2, itm_nordic_helmet, itm_byrnie, itm_leather_boots, itm_courser],
   str_18|agi_15|int_9|cha_10|level(26),wp(90),knows_warrior_npc|
   knows_weapon_master_3|knows_power_strike_2|knows_athletics_2|knows_leadership_3|knows_tactics_1,
   0x00000005800c000637db8314e331e76e00000000001c46db0000000000000000],
  ["npc9_2","Alayen","Alayen",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_medieval_c, itm_vaegir_fur_cap, itm_leather_vest, itm_nomad_boots, itm_courser],
   str_22|agi_19|int_7|cha_8|level(17),wp(100),knows_warrior_npc|
   knows_weapon_master_1|knows_riding_1|knows_athletics_1|knows_leadership_1|knows_tactics_1|knows_power_strike_1,
   0x000000030100300f499d5b391b6db8d300000000001dc2e10000000000000000],
  ["npc10_2","Bunduk","Bunduk",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_military_sickle_a, itm_heavy_crossbow, itm_bolts, itm_mail_coif, itm_leather_gloves, itm_aketon_green, itm_leather_boots, itm_saddle_horse],
   str_24|agi_19|int_9|cha_11|level(27),wp(105),knows_warrior_npc|
   knows_weapon_master_3|knows_tactics_1|knows_leadership_1|knows_ironflesh_3|knows_trainer_2|knows_first_aid_2,
   0x0000000a3f081006572c91c71c8d46cb00000000001e468a0000000000000000],
  ["npc11_2","Katrin","Katrin",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sarranid_axe_a, itm_arming_cap, itm_leather_gloves, itm_padded_cloth, itm_ankle_boots, itm_sumpter_horse],
   str_16|agi_17|int_10|cha_10|level(26),wp(70),knows_merchant_npc|
   knows_weapon_master_1|knows_first_aid_1|knows_wound_treatment_2|knows_ironflesh_3|knows_inventory_management_5,
   0x0000000d7f0400035915aa226b4d975200000000001ea49e0000000000000000],
  ["npc12_2","Jeremus","Jeremus",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_iron_staff, itm_padded_coif, itm_leather_gloves, itm_pilgrim_disguise, itm_leather_boots, itm_sumpter_horse],
   str_16|agi_17|int_13|cha_7|level(20),wp(30),   knows_merchant_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_surgery_4|knows_wound_treatment_3|knows_first_aid_3,
   0x000000078000500e4f8ba62a9cd5d36d00000000001e36250000000000000000],
  ["npc13_2","Nizar","Nizar",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_scimitar, itm_tab_shield_small_round_b, itm_sarranid_warrior_cap, itm_sarranid_leather_armor, itm_sarranid_boots_b, itm_courser],
   str_14|agi_17|int_12|cha_8|level(19),wp(80),knows_warrior_npc|
   knows_riding_2|knows_leadership_2|knows_athletics_2|knows_ironflesh_2|knows_power_strike_1|knows_weapon_master_1,
   0x00000004bf0475c85f4e9592de4e574c00000000001e369c0000000000000000],
  ["npc14_2","Lezalit","Lezalit",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_medieval_b, itm_tab_shield_heater_c, itm_mail_coif, itm_studded_leather_coat, itm_leather_boots, itm_courser],
   str_18|agi_19|int_11|cha_8|level(23),wp(100),knows_warrior_npc|
   knows_trainer_4|knows_weapon_master_3|knows_leadership_2|knows_power_strike_1,
   0x00000001a410259144d5d1d6eb55e96a00000000001db0db0000000000000000],
  ["npc15_2","Artimenner","Artimenner",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_long_axe, itm_helmet_with_neckguard, itm_leather_gloves, itm_red_gambeson, itm_leather_boots, itm_hunter],
   str_18|agi_13|int_12|cha_8|level(25),wp(80),knows_warrior_npc|
   knows_tactics_2|knows_engineer_4|knows_trade_3|knows_tracking_1|knows_spotting_1,
   0x0000000f2e1021862b4b9123594eab5300000000001d55360000000000000000],
  ["npc16_2","Klethi","Klethi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_viking_2_small, itm_light_throwing_axes, itm_helmet_with_neckguard, itm_leather_gloves, itm_leather_jerkin, itm_ankle_boots, itm_saddle_horse],
   str_14|agi_17|int_8|cha_7|level(17),wp(80),knows_tracker_npc|
   knows_power_throw_3|knows_athletics_2|knows_power_strike_1,
   0x00000000000c100739ce9c805d2f381300000000001cc7ad0000000000000000],

  #tier 3
  ["npc1_3","Borcha","Borcha",tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_khergit_war_helmet,itm_lamellar_gauntlets,itm_lamellar_vest_khergit,itm_khergit_leather_boots,itm_sword_medieval_c_small, itm_courser],
   str_16|agi_17|int_12|cha_7|level(14),wp(60),knows_tracker_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_pathfinding_3|knows_athletics_2|knows_tracking_1|knows_riding_2, #skills 2/3 player at that level
   0x00000004bf086143259d061a9046e23500000000001db52c0000000000000000],
  ["npc2_3","Marnid","Marnid", tf_hero|tf_unmoveable_in_party_window, 0,reserved, fac_commoners,[itm_nordic_veteran_archer_helmet,itm_leather_gloves,itm_byrnie,itm_leather_boots,itm_mace_3,itm_tab_shield_small_round_b, itm_saddle_horse],
   str_14|agi_17|int_11|cha_6|level(14),wp(40),knows_merchant_npc|
   knows_trade_2|knows_weapon_master_1|knows_ironflesh_1|knows_wound_treatment_1|knows_athletics_2|knows_first_aid_1|knows_leadership_1,
   0x000000019d004001570b893712c8d28d00000000001dc8990000000000000000],
  ["npc3_3","Ymira","Ymira",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_skullcap,itm_leather_gloves,itm_mail_shirt,itm_wrapping_boots,itm_sword_medieval_c_small, itm_hunter],
   str_24|agi_13|int_11|cha_6|level(14),wp(20),knows_merchant_npc|
   knows_wound_treatment_1|knows_trade_1|knows_first_aid_3|knows_surgery_1|knows_athletics_1|knows_riding_1,
   0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ["npc4_3","Rolf","Rolf",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_bascinet_2,itm_leather_gloves,itm_surcoat_over_mail,itm_mail_chausses,itm_sword_medieval_c_long,itm_tab_shield_heater_c, itm_hunter],
   str_20|agi_13|int_13|cha_10|level(27),wp(110),knows_warrior_npc|
   knows_weapon_master_2|knows_power_strike_2|knows_riding_2|knows_athletics_2|knows_power_throw_2|knows_first_aid_1|knows_surgery_1|knows_tactics_2|knows_leadership_2,
   0x000000057f1074002c75c6a8a58ad72e00000000001e1a890000000000000000],
  ["npc5_3","Baheshtur","Baheshtur",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_scimitar, itm_tab_shield_small_round_c, itm_khergit_cavalry_helmet, itm_leather_gloves, itm_lamellar_vest, itm_khergit_leather_boots, itm_steppe_horse],
   str_18|agi_13|int_12|cha_7|level(23),wp(90),knows_warrior_npc|
   knows_riding_2|knows_horse_archery_3|knows_power_draw_3|knows_leadership_2|knows_weapon_master_1,
   0x000000088910318b5c6f972328324a6200000000001cd3310000000000000000],
  ["npc6_3","Firentis","Firentis",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_bastard_sword_b, itm_flat_topped_helmet, itm_mail_mittens, itm_haubergeon, itm_mail_chausses, itm_sumpter_horse],
   str_20|agi_19|int_10|cha_5|level(25),wp(105),knows_warrior_npc|
   knows_riding_2|knows_weapon_master_2|knows_power_strike_2|knows_athletics_3|knows_trainer_1|knows_leadership_1,
  0x00000002050052036a1895d0748f3ca30000000000000f0b0000000000000000],
  ["npc7_3","Deshavi","Deshavi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_long_bardiche, itm_strong_bow, itm_barbed_arrows, itm_nordic_helmet, itm_leather_gloves, itm_mail_hauberk, itm_splinted_leather_greaves, itm_arabian_horse_b],
   str_16|agi_13|int_10|cha_6|level(17),wp(80),knows_tracker_npc|
   knows_tracking_2|knows_athletics_2|knows_spotting_1|knows_pathfinding_1|knows_power_draw_2,
   0x00000001fc08400533a15297634d44f400000000001e02db0000000000000000],
  ["npc8_3","Matheld","Matheld",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_battle_axe, itm_nordic_huscarl_helmet, itm_leather_gloves, itm_mail_hauberk, itm_mail_chausses, itm_courser],
   str_18|agi_15|int_9|cha_10|level(26),wp(90),knows_warrior_npc|
   knows_weapon_master_3|knows_power_strike_2|knows_athletics_2|knows_leadership_3|knows_tactics_1,
   0x00000005800c000637db8314e331e76e00000000001c46db0000000000000000],
  ["npc9_3","Alayen","Alayen",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_medieval_c_long, itm_vaegir_lamellar_helmet, itm_leather_gloves, itm_lamellar_vest, itm_leather_boots, itm_courser],
   str_22|agi_19|int_7|cha_8|level(17),wp(100),knows_warrior_npc|
   knows_weapon_master_1|knows_riding_1|knows_athletics_1|knows_leadership_1|knows_tactics_1|knows_power_strike_1,
   0x000000030100300f499d5b391b6db8d300000000001dc2e10000000000000000],
  ["npc10_3","Bunduk","Bunduk",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_military_pick, itm_heavy_crossbow, itm_steel_bolts, itm_kettle_hat, itm_leather_gloves, itm_mail_with_tunic_green, itm_leather_boots, itm_saddle_horse],
   str_24|agi_19|int_9|cha_11|level(27),wp(105),knows_warrior_npc|
   knows_weapon_master_3|knows_tactics_1|knows_leadership_1|knows_ironflesh_3|knows_trainer_2|knows_first_aid_2,
   0x0000000a3f081006572c91c71c8d46cb00000000001e468a0000000000000000],
  ["npc11_3","Katrin","Katrin",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sarranid_axe_b, itm_arming_cap, itm_leather_gloves, itm_mail_with_surcoat, itm_mail_chausses, itm_sumpter_horse],
   str_16|agi_17|int_10|cha_10|level(26),wp(70),knows_merchant_npc|
   knows_weapon_master_1|knows_first_aid_1|knows_wound_treatment_2|knows_ironflesh_3|knows_inventory_management_5,
   0x0000000d7f0400035915aa226b4d975200000000001ea49e0000000000000000],
  ["npc12_3","Jeremus","Jeremus",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_iron_staff, itm_mail_coif, itm_mail_mittens, itm_pilgrim_disguise, itm_mail_chausses, itm_sumpter_horse],
   str_16|agi_17|int_13|cha_7|level(20),wp(30),   knows_merchant_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_surgery_4|knows_wound_treatment_3|knows_first_aid_3,
   0x000000078000500e4f8ba62a9cd5d36d00000000001e36250000000000000000],
  ["npc13_3","Nizar","Nizar",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_scimitar, itm_tab_shield_small_round_c, itm_sarranid_mail_coif, itm_arabian_armor_b, itm_sarranid_boots_c, itm_courser],
   str_14|agi_17|int_12|cha_8|level(19),wp(80),knows_warrior_npc|
   knows_riding_2|knows_leadership_2|knows_athletics_2|knows_ironflesh_2|knows_power_strike_1|knows_weapon_master_1,
   0x00000004bf0475c85f4e9592de4e574c00000000001e369c0000000000000000],
  ["npc14_3","Lezalit","Lezalit",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_medieval_c, itm_tab_shield_heater_c, itm_bascinet_2, itm_leather_gloves, itm_surcoat_over_mail, itm_mail_chausses, itm_courser],
   str_18|agi_19|int_11|cha_8|level(23),wp(100),knows_warrior_npc|
   knows_trainer_4|knows_weapon_master_3|knows_leadership_2|knows_power_strike_1,
   0x00000001a410259144d5d1d6eb55e96a00000000001db0db0000000000000000],
  ["npc15_3","Artimenner","Artimenner",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_long_axe_b, itm_guard_helmet, itm_mail_mittens, itm_haubergeon, itm_mail_chausses, itm_hunter],
   str_18|agi_13|int_12|cha_8|level(25),wp(80),knows_warrior_npc|
   knows_tactics_2|knows_engineer_4|knows_trade_3|knows_tracking_1|knows_spotting_1,
   0x0000000f2e1021862b4b9123594eab5300000000001d55360000000000000000],
  ["npc16_3","Klethi","Klethi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_viking_2_small, itm_throwing_axes, itm_vaegir_fur_helmet, itm_leather_gloves, itm_lamellar_vest, itm_leather_boots, itm_saddle_horse],
   str_14|agi_17|int_8|cha_7|level(17),wp(80),knows_tracker_npc|
   knows_power_throw_3|knows_athletics_2|knows_power_strike_1,
   0x00000000000c100739ce9c805d2f381300000000001cc7ad0000000000000000],

   #tier 4
  ["npc1_4","Borcha","Borcha",tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_khergit_guard_helmet,itm_lamellar_gauntlets,itm_khergit_guard_armor,itm_khergit_guard_boots,itm_sword_viking_3_small, itm_courser],
   str_16|agi_17|int_12|cha_7|level(14),wp(60),knows_tracker_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_pathfinding_3|knows_athletics_2|knows_tracking_1|knows_riding_2, #skills 2/3 player at that level
   0x00000004bf086143259d061a9046e23500000000001db52c0000000000000000],
  ["npc2_4","Marnid","Marnid", tf_hero|tf_unmoveable_in_party_window, 0,reserved, fac_commoners,[itm_nordic_helmet,itm_mail_mittens,itm_mail_hauberk,itm_mail_chausses,itm_mace_4,itm_tab_shield_small_round_c, itm_saddle_horse],
   str_14|agi_17|int_11|cha_6|level(14),wp(40),knows_merchant_npc|
   knows_trade_2|knows_weapon_master_1|knows_ironflesh_1|knows_wound_treatment_1|knows_athletics_2|knows_first_aid_1|knows_leadership_1,
   0x000000019d004001570b893712c8d28d00000000001dc8990000000000000000],
  ["npc3_4","Ymira","Ymira",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved, fac_commoners,[itm_guard_helmet,itm_gauntlets,itm_plate_armor,itm_plate_boots,itm_sword_viking_3_small, itm_hunter],
   str_24|agi_13|int_11|cha_6|level(14),wp(20),knows_merchant_npc|
   knows_wound_treatment_1|knows_trade_1|knows_first_aid_3|knows_surgery_1|knows_athletics_1|knows_riding_1,
   0x0000000083040001583b6db8dec5925b00000000001d80980000000000000000],
  ["npc4_4","Rolf","Rolf",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_full_helm,itm_scale_gauntlets,itm_heraldic_mail_with_tabard,itm_iron_greaves,itm_sword_medieval_d_long,itm_tab_shield_heater_d, itm_hunter],
   str_20|agi_13|int_13|cha_10|level(27),wp(110),knows_warrior_npc|
   knows_weapon_master_2|knows_power_strike_2|knows_riding_2|knows_athletics_2|knows_power_throw_2|knows_first_aid_1|knows_surgery_1|knows_tactics_2|knows_leadership_2,
   0x000000057f1074002c75c6a8a58ad72e00000000001e1a890000000000000000],
  ["npc5_4","Baheshtur","Baheshtur",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_scimitar_b, itm_tab_shield_small_round_c, itm_khergit_guard_helmet, itm_scale_gauntlets, itm_lamellar_armor, itm_iron_greaves, itm_steppe_horse],
   str_18|agi_13|int_12|cha_7|level(23),wp(90),knows_warrior_npc|
   knows_riding_2|knows_horse_archery_3|knows_power_draw_3|knows_leadership_2|knows_weapon_master_1,
   0x000000088910318b5c6f972328324a6200000000001cd3310000000000000000],
  ["npc6_4","Firentis","Firentis",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_two_handed_b, itm_bascinet, itm_gauntlets, itm_cuir_bouilli, itm_plate_boots, itm_sumpter_horse],
   str_20|agi_19|int_10|cha_5|level(25),wp(105),knows_warrior_npc|
   knows_riding_2|knows_weapon_master_2|knows_power_strike_2|knows_athletics_3|knows_trainer_1|knows_leadership_1,
  0x00000002050052036a1895d0748f3ca30000000000000f0b0000000000000000],
  ["npc7_4","Deshavi","Deshavi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_great_long_bardiche, itm_war_bow, itm_khergit_arrows, itm_nordic_huscarl_helmet, itm_scale_gauntlets, itm_heraldic_mail_with_tabard, itm_iron_greaves, itm_arabian_horse_b],
   str_16|agi_13|int_10|cha_6|level(17),wp(80),knows_tracker_npc|
   knows_tracking_2|knows_athletics_2|knows_spotting_1|knows_pathfinding_1|knows_power_draw_2,
   0x00000001fc08400533a15297634d44f400000000001e02db0000000000000000],
  ["npc8_4","Matheld","Matheld",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_great_axe, itm_nordic_warlord_helmet, itm_mail_mittens, itm_banded_armor, itm_mail_chausses, itm_courser],
   str_18|agi_15|int_9|cha_10|level(26),wp(90),knows_warrior_npc|
   knows_weapon_master_3|knows_power_strike_2|knows_athletics_2|knows_leadership_3|knows_tactics_1,
   0x00000005800c000637db8314e331e76e00000000001c46db0000000000000000],
  ["npc9_4","Alayen","Alayen",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_bastard_sword_b, itm_vaegir_war_helmet, itm_lamellar_gauntlets, itm_banded_armor, itm_iron_greaves, itm_courser],
   str_22|agi_19|int_7|cha_8|level(17),wp(100),knows_warrior_npc|
   knows_weapon_master_1|knows_riding_1|knows_athletics_1|knows_leadership_1|knows_tactics_1|knows_power_strike_1,
   0x000000030100300f499d5b391b6db8d300000000001dc2e10000000000000000],
  ["npc10_4","Bunduk","Bunduk",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_military_pick, itm_sniper_crossbow, itm_steel_bolts, itm_full_helm, itm_mail_mittens, itm_surcoat_over_mail, itm_splinted_leather_greaves, itm_saddle_horse],
   str_24|agi_19|int_9|cha_11|level(27),wp(105),knows_warrior_npc|
   knows_weapon_master_3|knows_tactics_1|knows_leadership_1|knows_ironflesh_3|knows_trainer_2|knows_first_aid_2,
   0x0000000a3f081006572c91c71c8d46cb00000000001e468a0000000000000000],
  ["npc11_4","Katrin","Katrin",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sarranid_two_handed_axe_a, itm_great_helmet, itm_gauntlets, itm_brigandine_red, itm_plate_boots, itm_sumpter_horse],
   str_16|agi_17|int_10|cha_10|level(26),wp(70),knows_merchant_npc|
   knows_weapon_master_1|knows_first_aid_1|knows_wound_treatment_2|knows_ironflesh_3|knows_inventory_management_5,
   0x0000000d7f0400035915aa226b4d975200000000001ea49e0000000000000000],
  ["npc12_4","Jeremus","Jeremus",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_iron_staff, itm_kettle_hat, itm_gauntlets, itm_surcoat_over_mail, itm_plate_boots, itm_sumpter_horse],
   str_16|agi_17|int_13|cha_7|level(20),wp(30),   knows_merchant_npc|
   knows_ironflesh_1|knows_power_strike_1|knows_surgery_4|knows_wound_treatment_3|knows_first_aid_3,
   0x000000078000500e4f8ba62a9cd5d36d00000000001e36250000000000000000],
  ["npc13_4","Nizar","Nizar",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_scimitar_b, itm_tab_shield_small_round_c, itm_sarranid_veiled_helmet, itm_scale_gauntlets, itm_mamluke_mail, itm_sarranid_boots_d, itm_courser],
   str_14|agi_17|int_12|cha_8|level(19),wp(80),knows_warrior_npc|
   knows_riding_2|knows_leadership_2|knows_athletics_2|knows_ironflesh_2|knows_power_strike_1|knows_weapon_master_1,
   0x00000004bf0475c85f4e9592de4e574c00000000001e369c0000000000000000],
  ["npc14_4","Lezalit","Lezalit",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_medieval_d_long, itm_tab_shield_heater_d, itm_great_helmet, itm_gauntlets, itm_heraldic_mail_with_surcoat, itm_plate_boots, itm_courser],
   str_18|agi_19|int_11|cha_8|level(23),wp(100),knows_warrior_npc|
   knows_trainer_4|knows_weapon_master_3|knows_leadership_2|knows_power_strike_1,
   0x00000001a410259144d5d1d6eb55e96a00000000001db0db0000000000000000],
  ["npc15_4","Artimenner","Artimenner",tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_long_axe_c, itm_full_helm, itm_scale_gauntlets, itm_heraldic_mail_with_surcoat, itm_iron_greaves, itm_hunter],
   str_18|agi_13|int_12|cha_8|level(25),wp(80),knows_warrior_npc|
   knows_tactics_2|knows_engineer_4|knows_trade_3|knows_tracking_1|knows_spotting_1,
   0x0000000f2e1021862b4b9123594eab5300000000001d55360000000000000000],
  ["npc16_4","Klethi","Klethi",tf_female|tf_hero|tf_unmoveable_in_party_window, 0, reserved,  fac_commoners,[itm_sword_viking_3_small, itm_heavy_throwing_axes, itm_vaegir_lamellar_helmet, itm_lamellar_gauntlets, itm_lamellar_armor, itm_khergit_guard_boots, itm_saddle_horse],
   str_14|agi_17|int_8|cha_7|level(17),wp(80),knows_tracker_npc|
   knows_power_throw_3|knows_athletics_2|knows_power_strike_1,
   0x00000000000c100739ce9c805d2f381300000000001cc7ad0000000000000000],

   ["coop_companion_equipment_ui_0","{!}multiplayer_end","{!}multiplayer_end", 0, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],
   ["coop_companion_equipment_ui_0_f","{!}multiplayer_end","{!}multiplayer_end", tf_female, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],
   ["coop_companion_equipment_ui_1","{!}multiplayer_end","{!}multiplayer_end", 0, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],
   ["coop_companion_equipment_ui_1_f","{!}multiplayer_end","{!}multiplayer_end", tf_female, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],
   ["coop_companion_equipment_sets_end","{!}multiplayer_end","{!}multiplayer_end", 0, 0, 0, fac_kingdom_5, [], 0, 0, 0, 0, 0],

   # SnS Gothic Lab: Meio1493 All Items / Troop Tree array storage troops
   ["temp_array_d","{!}temp_array_d","{!}temp_array_d",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(18),wp(60),knows_common, 0],
   ["cstm_items_horses","{!}cstm_items_horses","{!}cstm_items_horses",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_one_handed_weapons","{!}cstm_items_one_handed_weapons","{!}cstm_items_one_handed_weapons",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_two_handed_weapons","{!}cstm_items_two_handed_weapons","{!}cstm_items_two_handed_weapons",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_polearms","{!}cstm_items_polearms","{!}cstm_items_polearms",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_arrows","{!}cstm_items_arrows","{!}cstm_items_arrows",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_bolts","{!}cstm_items_bolts","{!}cstm_items_bolts",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_shields","{!}cstm_items_shields","{!}cstm_items_shields",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_bows","{!}cstm_items_bows","{!}cstm_items_bows",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_crossbows","{!}cstm_items_crossbows","{!}cstm_items_crossbows",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_throwing_weapons","{!}cstm_items_throwing_weapons","{!}cstm_items_throwing_weapons",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_goods","{!}cstm_items_goods","{!}cstm_items_goods",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_caps_and_helmets","{!}cstm_items_caps_and_helmets","{!}cstm_items_caps_and_helmets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_body_armour","{!}cstm_items_body_armour","{!}cstm_items_body_armour",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_boots_and_greaves","{!}cstm_items_boots_and_greaves","{!}cstm_items_boots_and_greaves",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_gloves_and_gauntlets","{!}cstm_items_gloves_and_gauntlets","{!}cstm_items_gloves_and_gauntlets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_pistols","{!}cstm_items_pistols","{!}cstm_items_pistols",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_muskets","{!}cstm_items_muskets","{!}cstm_items_muskets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_bullets","{!}cstm_items_bullets","{!}cstm_items_bullets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_books","{!}cstm_items_books","{!}cstm_items_books",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_arrays_end","{!}cstm_items_arrays_end","{!}cstm_items_arrays_end",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],

  # === BEGIN SOLID AND SHADE SUPERNATURAL TROOP POOL (fac_kingdom_6 / The_Unknown) ===
  ["butcher", "Butcher", "Butchers", tf_guarantee_armor, 0, 0, fac_commoners, [itm_meatcleaver, itm_meatcleaver_dual, itm_cleaver, itm_knife, itm_butchering_knife, itm_throwing_knives, itm_butchercap, itm_butcherapron, itm_blackshoes, itm_corpse, itm_corpse], str_15|agi_5|int_4|cha_4|level(4), wpex(60, 69, 74, 61,71,71), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xbff0052064deeffffffffffff00000000001efff90000000000000000],
  ["acolyteleader", "Acolyte", "Acolytes", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_outlaws, [itm_hornedknife, itm_wooden_shield, itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_hornedknife, itm_vessel, itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(4), wpex(75, 71, 68, 70,74,67), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1, 0xd00000001124000000020000000000000001c00800000000000000000, 0xff100230c4deeffffffffffff00000000001efff90000000000000000],
  ["hawker", "Hawker", "Hawkers", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_hunting_bow, itm_barbed_arrows, itm_hatchet, itm_pilgrim_hood, itm_rawhide_coat, itm_hide_boots, itm_ravengloves], str_15|agi_15|int_4|cha_4|level(14), wpex(94, 97, 93, 86,91,88), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_1|knows_power_throw_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["robinghost", "Robin of Loss", "Robin of Loss", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_commoners, [itm_ghostwood_bow, itm_ghostwood_arrows, itm_ghostwood_sword, itm_headless_helm, itm_headless_armor, itm_headless_greaves, itm_headless_horse], str_7|agi_5|int_4|cha_4|level(25), wpex(130, 143, 148, 144,130,141), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_5|knows_shield_4|knows_power_draw_4|knows_power_strike_4|knows_ironflesh_3, 0x42608250a4aaa8de8932dca6900000000001d395d0000000000000000, 0x42608250a4aaa8de8932dca6900000000001d395d0000000000000000],
  ["hawk", "Trained Hawk", "Trained Hawks", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_hawkhead, itm_hawkclaws], str_7|agi_5|int_4|cha_4|level(3), wpex(58, 37, 37, 38,39,42), knows_inventory_management_2|knows_spotting_2|knows_pathfinding_2|knows_tracking_2|knows_athletics_3|knows_weapon_master_1|knows_power_strike_2|knows_ironflesh_1, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["assassin", "Assassin", "Assassins", tf_guarantee_ranged|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_light_leather, itm_assassinmask, itm_light_leather_boots, itm_throwing_daggers, itm_short_bow, itm_arrows, itm_hunting_crossbow, itm_bolts, itm_flintlock_pistol, itm_cartridges, itm_dagger, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(25), wpex(134, 131, 131, 150,150,150)|wp_firearm(150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_draw_3|knows_power_throw_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["slayer", "Slayer", "Slayers", tf_guarantee_ranged|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_slayerarmor, itm_slayerhat, itm_slayerboots, itm_slayergloves, itm_dartgun, itm_slayersaltdarts, itm_slayersilverdarts, itm_winged_mace, itm_corpse, itm_corpse, itm_book_slayeramulet], str_7|agi_5|int_4|cha_4|level(30), wpex(200, 200, 222, 0,0,0), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_8|knows_power_strike_8|knows_ironflesh_8, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["necromancerleader", "Necromancer", "Necromancers", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_necrostaff, itm_necroshield, itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves, itm_necrohorse, itm_fracture, itm_necroshield, itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves, itm_necrohorse, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(9), wpex(88, 89, 77, 77,76,81), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3, 0xb3f0061cd6d7ffbdf9df6ebee00000000001ffb7f0000000000000000, 0xfc0000001124000000020000000000000001c00800000000000000000],
  ["fleshburnerleader", "Fleshburner", "Fleshburners", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_necrotorch, itm_necroshield2, itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2, itm_necrohorseburned, itm_kindling, itm_necroshield2, itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2, itm_necrohorseburned, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(14), wpex(95, 92, 102, 92,90,100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3|knows_ironflesh_1, 0xcc9002003140000000000000000000000001c80400000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["plaguedoctorleader", "Plaguedoctor", "Plaguedoctors", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_putridmallet, itm_necroshield3, itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3, itm_necrohorseputrid, itm_putridmallet, itm_crashkit, itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3, itm_necrohorseputrid, itm_corpse, itm_corpse], str_15|agi_5|int_4|cha_4|level(20), wpex(105, 115, 103, 116,119,110), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3|knows_power_strike_2|knows_ironflesh_2, 0xcbf00230c4deeffffffffffff00000000001efff90000000000000000, 0xfc9003109207000000000000000000000001c80470000000000000000],
  ["bloodpreserverleader", "Bloodpreserver", "Bloodpreservers", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_throwingskulls, itm_necroshield4, itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4, itm_necrohorsepreserved, itm_inheritance, itm_necroshield4, itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4, itm_necrohorsepreserved, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(25), wpex(149, 132, 138, 144,144,135), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_5|knows_shield_4|knows_power_strike_4|knows_ironflesh_3, 0xd00000001124000000020000000000000001c00800000000000000000, 0xfc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000],
  ["hellraiserleader", "Hellraiser", "Hellraisers", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_guillotine, itm_necroshield5, itm_necrohelm5, itm_necroarmor5, itm_necrogauntlets5, itm_necrogreaves5, itm_tormented, itm_tongueflayer, itm_necroshield5, itm_necrohelm5, itm_necroarmor5, itm_necrogauntlets5, itm_necrogreaves5, itm_tormented, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(19), wpex(95, 93, 104, 92,107,95), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_5, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000, 0xfc0000001124000000020000000000000001c00800000000000000000],
  ["shadowlordleader", "Shadowlord", "Shadowlords", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_soulstealer, itm_necroshield6, itm_necrohelm6, itm_necroarmor6, itm_necrogauntlets6, itm_necrogreaves6, itm_shadowhorse, itm_usurper, itm_necroshield6, itm_necrohelm6, itm_necroarmor6, itm_necrogauntlets6, itm_necrogreaves6, itm_shadowhorse, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(20), wpex(102, 116, 100, 112,117,109), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_5|knows_power_strike_2|knows_ironflesh_2, 0xb89003109207000000000000000000000001c80470000000000000000, 0xff10023084deeffffffffffff00000000001efff90000000000000000],
  ["artificerleader", "Artificer", "Artificers", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_blunderbuss, itm_necroshield7, itm_bearings, itm_necrohelm7, itm_necroarmor7, itm_necrogauntlets7, itm_necrogreaves7, itm_mancatcher, itm_torque, itm_bearings, itm_necroshield7, itm_necrohelm7, itm_necroarmor7, itm_necrogauntlets7, itm_necrogreaves7, itm_mancatcher, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(25), wpex(107, 106, 102, 102,93,106)|wp_firearm(120), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_5|knows_power_strike_3|knows_ironflesh_3, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000, 0xfc0000001124000000020000000000000001c00800000000000000000],
  ["scavengerleader", "Scavenger", "Scavengers", tf_mounted, 0, 0, fac_outlaws, [itm_hornedknife, itm_hornedmask, itm_hornedrobe, itm_hornedgloves, itm_hornedsandals, itm_necrostaff, itm_necroshield, itm_necrohelm, itm_necroarmor, itm_necrogauntlets, itm_necrogreaves, itm_necrohorse, itm_necrotorch, itm_necroshield2, itm_necrohelm2, itm_necroarmor2, itm_necrogauntlets2, itm_necrogreaves2, itm_necrohorseburned, itm_putridmallet, itm_necroshield3, itm_necrohelm3, itm_necroarmor3, itm_necrogauntlets3, itm_necrogreaves3, itm_necrohorseputrid, itm_throwingskulls, itm_necroshield4, itm_necrohelm4, itm_necroarmor4, itm_necrogauntlets4, itm_necrogreaves4, itm_necrohorsepreserved, itm_vessel, itm_fracture, itm_kindling, itm_crashkit, itm_inheritance, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(19), wpex(107, 91, 99, 92,103,95)|wp_firearm(90), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_4|knows_power_throw_3|knows_power_strike_3|knows_ironflesh_3, 0xbc00062c76ddcdf7feefbffff00000000001efdbc0000000000000000, 0xfc0000001124000000020000000000000001c00800000000000000000],
  ["patchwork", "Patchwork", "Patchwork", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_wooden_stick, itm_stones, itm_patchhead, itm_patchbody, itm_patchfeet, itm_patchhands], str_7|agi_5|int_4|cha_4|level(4), wpex(61, 75, 69, 73,65,65), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xbff0052064deeffffffffffff00000000001efff90000000000000000],
  ["filth", "Filth", "Filth", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_morningstar, itm_flintlock_pistol, itm_cartridges, itm_invisibilityscarf, itm_filthbody, itm_filthfeet], str_7|agi_5|int_4|cha_4|level(15), wpex(118, 111, 114, 116,117,102)|wp_firearm(100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["styxpirate", "River Styx Pirate", "River Styx Pirates", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_outlaws, [itm_scimitar, itm_flintlock_pistol, itm_cartridges, itm_piratehead, itm_piratebody, itm_piratefeet, itm_piratehands], str_7|agi_5|int_4|cha_4|level(15), wpex(117, 110, 114, 112,107,106)|wp_firearm(100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xbff0052064deeffffffffffff00000000001efff90000000000000000],
  ["slime", "Slime", "Slimes", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_slimebludgeon, itm_slimeball, itm_slimehead], str_7|agi_5|int_4|cha_4|level(25), wpex(133, 126, 144, 134,141,255), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_throw_3|knows_power_strike_3|knows_ironflesh_3, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["undead1", "Zombie", "Zombies", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_sword_medieval_a, itm_hand_axe, itm_winged_mace, itm_shortened_spear, itm_pitchfork2, itm_shovel2, itm_wooden_shield, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_15|agi_5|int_4|cha_4|level(4), wpex(74, 69, 63, 65,66,60), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["undead2", "Revenant", "Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands], str_15|agi_15|int_4|cha_4|level(14), wpex(89, 93, 90, 102,99,102), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_1|knows_power_throw_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["undead3", "Horror", "Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_deathhead, itm_deathbody, itm_deathfeet, itm_deathhands, itm_deathhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(95, 92, 89, 93,80,80), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["abomination", "Abomination", "Abominations", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(126, 138, 128, 138,128,134), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["burned1", "Burned Zombie", "Burned Zombies", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_sword_medieval_a, itm_hand_axe, itm_winged_mace, itm_shortened_spear, itm_pitchfork2, itm_shovel2, itm_wooden_shield, itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_15|agi_5|int_4|cha_4|level(4), wpex(67, 73, 71, 72,73,63), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["burned2", "Burned Revenant", "Burned Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands], str_15|agi_15|int_4|cha_4|level(14), wpex(98, 92, 86, 102,100,91), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_2|knows_power_draw_1|knows_power_throw_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["burned3", "Burned Horror", "Burned Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_burnedhead, itm_burnedbody, itm_burnedfeet, itm_burnedhands, itm_burnedhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(97, 81, 92, 97,95,88), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_athletics_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["abominationburned", "Burned Abomination", "Burned Abominations", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghastheadburned, itm_ghastbodyburned, itm_ghasthandsburned, itm_ghastfeetburned, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(140, 140, 138, 132,126,137), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["putrid1", "Putrid Zombie", "Putrid Zombies", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_sword_medieval_a, itm_hand_axe, itm_winged_mace, itm_shortened_spear, itm_pitchfork2, itm_shovel2, itm_wooden_shield, itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_15|agi_5|int_4|cha_4|level(4), wpex(68, 62, 75, 70,65,66), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["putrid2", "Putrid Revenant", "Putrid Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands], str_15|agi_15|int_4|cha_4|level(14), wpex(99, 92, 90, 97,99,98), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_2|knows_power_draw_1|knows_power_throw_1|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["putrid3", "Putrid Horror", "Putrid Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_putridhead, itm_putridbody, itm_putridfeet, itm_putridhands, itm_putridhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(83, 90, 95, 92,97,83), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_1|knows_shield_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["abominationputrid", "Putrid Abomination", "Putrid Abominations", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghastheadputrid, itm_ghastbodyputrid, itm_ghasthandsputrid, itm_ghastfeetputrid, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(125, 127, 140, 132,144,125), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_5|knows_power_strike_3|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["preserved1", "Preserved Zombie", "Preserved Zombies", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_sword_medieval_a, itm_hand_axe, itm_winged_mace, itm_shortened_spear, itm_pitchfork2, itm_shovel2, itm_wooden_shield, itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_15|agi_5|int_4|cha_4|level(4), wpex(75, 66, 62, 66,65,62), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_2|knows_power_throw_2|knows_power_strike_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["preserved2", "Preserved Revenant", "Preserved Revenants", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_dagger, itm_hatchet, itm_long_bow, itm_arrows, itm_crossbow, itm_bolts, itm_jarid, itm_throwing_daggers, itm_throwing_axes, itm_wooden_shield, itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands], str_15|agi_15|int_4|cha_4|level(14), wpex(92, 85, 101, 101,94,98), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_3|knows_power_throw_3|knows_power_strike_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["preserved3", "Preserved Horror", "Preserved Horrors", tf_undead|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_awlpike, itm_warhammer, itm_sword_two_handed_a, itm_great_axe, itm_scythe2, itm_preservedhead, itm_preservedbody, itm_preservedfeet, itm_preservedhands, itm_preservedhorse], str_23|agi_5|int_4|cha_4|level(19), wpex(91, 96, 90, 89,84,87), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_1|knows_power_draw_2|knows_power_throw_2|knows_power_strike_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["abominationpreserved", "Preserved Abomination", "Preserved Abominations", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghastheadpreserved, itm_ghastbodypreserved, itm_ghasthandspreserved, itm_ghastfeetpreserved, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(130, 129, 135, 146,145,145), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_5|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["hellworm", "Hellworm", "Hellworms", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_hellworm, itm_hawkclaws], str_7|agi_5|int_4|cha_4|level(3), wpex(59, 35, 33, 41,36,35), knows_inventory_management_2|knows_spotting_2|knows_pathfinding_2|knows_tracking_2|knows_athletics_3|knows_weapon_master_1|knows_power_strike_2|knows_ironflesh_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["demon", "Demon", "Demons", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_demonhead, itm_demonbody, itm_demonhands, itm_demonfeet, itm_demonclaw, itm_demonclaw_dual, itm_demonclaw, itm_demonclaw_dual], str_15|agi_5|int_4|cha_4|level(10), wpex(78, 84, 75, 79,80,75), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1|knows_shield_1|knows_power_strike_1|knows_ironflesh_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["keres", "Keres", "Keres", tf_corporeal_female|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_kereshead, itm_keresbody, itm_kereshands, itm_keresfeet, itm_keresscythe, itm_keresscythe], str_15|agi_5|int_4|cha_4|level(10), wpex(82, 83, 80, 76,88,90), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_power_strike_1|knows_ironflesh_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["tsukumogamia", "Tsukumogami Koto", "Tsukumogami Koto", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_castle_36_interior|entry(3), 0, fac_kingdom_6, [itm_furunushi], str_15|agi_5|int_4|cha_4|level(10), wpex(77, 86, 78, 85,78,86), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_power_strike_1|knows_ironflesh_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["tsukumogamib", "Tsukumogami Wine Jar", "Tsukumogami Wine Jar", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_castle_24_interior|entry(3), 0, fac_kingdom_6, [itm_kameosa], str_15|agi_5|int_4|cha_4|level(10), wpex(87, 89, 76, 76,79,76), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_power_strike_1|knows_ironflesh_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["tsukumogamic", "Tsukumogami Lantern", "Tsukumogami Lantern", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_castle_25_interior|entry(3), 0, fac_kingdom_6, [itm_burabura], str_15|agi_5|int_4|cha_4|level(10), wpex(79, 78, 75, 89,84,86), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_power_strike_1|knows_ironflesh_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["tsukumogami", "Tsukumogami Collection", "Tsukumogami Collection", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_furunushi, itm_burabura, itm_kameosa], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(202, 220, 217, 214,211,226), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["destroyer", "Destroyer", "Destroyers", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_destroyerhead, itm_destroyerbody, itm_destroyerhands, itm_destroyerfeet, itm_destroyersledge, itm_destroyersledge], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(229, 226, 227, 207,208,210), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["brollachan", "Brollachan", "Brollachan", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_brollachanhead], str_23|agi_5|int_4|cha_4|level(16), wpex(114, 113, 115, 119,101,111), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["homunculus", "Homunculus", "Homunculus", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_shadowhead, itm_shadowbody, itm_shadowhands, itm_shadowfeet, itm_shadowsword, itm_shadowshield, itm_shadowsword, itm_shadowshield], str_23|agi_5|int_4|cha_4|level(16), wpex(104, 111, 113, 111,102,117), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["shadowwarrior", "Shadow Knight", "Shadow Knight", tf_incorporeal_male|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_swhead, itm_swbody, itm_swhands, itm_swfeet, itm_swhalberd, itm_swhalberd, itm_shadowbeast], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(208, 228, 213, 225,210,207), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["royalguard", "Royal Guard", "Shadow Knight", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_soulstealer, itm_soulstealer], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(215, 224, 229, 212,203,202), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["golem", "Clay Golem", "Clay Golems", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_golemhead, itm_golembody, itm_golemhands, itm_golemfeet, itm_golemfist, itm_golemfist_dual, itm_golemfist, itm_golemfist_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(126, 136, 146, 134,131,136), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["irongolem", "Iron Golem", "Iron Golems", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_golemheadiron, itm_golembodyiron, itm_golemhandsiron, itm_golemfeetiron, itm_golemfistiron, itm_golemfistiron_dual, itm_golemfistiron, itm_golemfistiron_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(126, 133, 132, 135,143,142), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["irongolembleak", "Iron Soldier", "Iron Soldier", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_golemheadiron, itm_golembodyiron, itm_golemhandsiron, itm_golemfeetiron, itm_golemfistiron, itm_golemfistiron_dual, itm_blunderbuss, itm_bearings, itm_mancatcher], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(126, 139, 127, 131,131,137)|wp_firearm(200), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["goldgolem", "Gold Golem", "Gold Golems", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_golemheadgold, itm_golembodygold, itm_golemhandsgold, itm_golemfeetgold, itm_golemfistgold, itm_golemfistgold_dual, itm_golemfistgold, itm_golemfistgold_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(135, 145, 131, 130,146,135), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["fistofthegods", "Fist of the Gods", "Fists of the Gods", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_golemheadcoil, itm_golembodygold, itm_golemhandsgold, itm_golemfeetgold, itm_fistofthegods, itm_lightningballs, itm_golemfistgold_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(130, 143, 127, 135,140,132)|wp_firearm(200), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["bloodengine", "Blood Engine", "Blood Engines", tf_undead|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_bloodenginehead, itm_bloodenginebody, itm_bloodenginehands, itm_bloodenginefeet, itm_bloodcannon, itm_bloodcannonballs, itm_bloodcannon, itm_bloodcannonballs], strength(7)|agility(31)|intelligence(4)|charisma(4)|level(30), wpex(219, 205, 211, 210,223,213)|wp_firearm(200), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["sludgeengine", "Sludge Engine", "Sludge Engines", tf_undead|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_sludgeenginehead, itm_sludgeenginebody, itm_sludgeenginehands, itm_sludgeenginefeet, itm_sludgecannon, itm_sludgecannonballs, itm_sludgecannon, itm_sludgecannonballs], strength(7)|agility(31)|intelligence(4)|charisma(4)|level(30), wpex(221, 200, 217, 213,201,205)|wp_firearm(200), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["terracottawarrior", "Terracotta Warrior", "Terracotta Warriors", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_terracottahead, itm_terracottabody, itm_invisibilitymittens, itm_terracottafeet, itm_terracottastars, itm_strange_great_sword, itm_strange_sword, itm_strange_short_sword], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(132, 135, 130, 128,138,125), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["vampire", "Vampire", "Vampires", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_vampire_helm, itm_vampire_armor, itm_vampire_gauntlets, itm_vampire_greaves, itm_vampire_sword, itm_vampire_sword, itm_vblood], str_15|agi_29|int_4|cha_4|level(30), wpex(206, 214, 218, 202,224,222), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["werewolf", "Werewolf", "Werewolves", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_wolfhelm, itm_wolfarmor, itm_wolfgloves, itm_wolfboots, itm_wolfclaw, itm_wolfclaw_dual, itm_wolfclaw, itm_wolfclaw_dual, itm_wblood], strength(31)|agility(13)|intelligence(4)|charisma(4)|level(30), wpex(229, 224, 217, 202,202,221), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_10|knows_shield_5|knows_power_strike_5|knows_ironflesh_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["demilich", "Demilich", "Demiliches", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_demilich1, itm_demilich2, itm_demilich3], strength(31)|agility(31)|intelligence(4)|charisma(4)|level(30), wpex(219, 212, 213, 211,205,224), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_10|knows_power_strike_10|knows_ironflesh_10, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["greatartificer", "The Great Artificer", "The Great Artificer", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_salt_cave|entry(5), 0, fac_kingdom_6, [itm_greatartificerhead, itm_greatartificerbody, itm_greatartificerfeet, itm_greatartificerhands], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(215, 208, 216, 216,226,200), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["trueapothecary", "The True Apothecary", "The True Apothecary", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_four_ways_inn_cellar|entry(5), 0, fac_kingdom_6, [itm_apothecaryhelm, itm_apothecaryrobe, itm_golemfeetgold], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(205, 209, 214, 226,223,215), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["charon", "Charon the Ferryman", "Charon the Ferryman", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_village_48|entry(5), 0, fac_kingdom_6, [itm_robe, itm_black_hood, itm_wrapping_boots], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(208, 213, 202, 222,208,217), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xfc00032c036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["imhotep", "Imhotep", "Imhotep", tf_undead|tf_unmoveable_in_party_window|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_mummydagger, itm_mummyhead, itm_mummybody, itm_mummyfeet, itm_invisibilitymittens], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(215, 202, 216, 224,228,213), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_strike_10|knows_ironflesh_10, 0x800000001124000000020000000000000001c00800000000000000000, 0xbff0052064deeffffffffffff00000000001efff90000000000000000],
  ["galatea", "Galatea", "Galatea", tf_incorporeal_female|tf_unmoveable_in_party_window|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_village_35|entry(5), 0, fac_kingdom_6, [itm_silverhammer, itm_galateahead, itm_galateabody, itm_galateafeet, itm_galateahands], str_7|agi_5|int_4|cha_4|level(9), wpex(111, 94, 101, 92,105,96), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["poseidon", "Poseidon", "Poseidon", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_village_35|entry(7), 0, fac_kingdom_6, [itm_krakenfury, itm_poseidonhead], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(304, 312, 303, 325,307,304), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10, 0xfc00032c036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["woodnymph", "Ghostwood Nymph", "Ghostwood Nymph", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghostwood_mace, itm_nymphhead, itm_nymphbody, itm_nymphfeet, itm_nymphhands], str_7|agi_5|int_4|cha_4|level(9), wpex(127, 90, 104, 92,94,90), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["respite", "Respite", "Respite", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_respitehead, itm_respitebody, itm_respitehands, itm_respitefeet, itm_demonclaw, itm_demonclaw_dual, itm_keresscythe, itm_destroyersledge, itm_guillotine, itm_necroshield5, itm_tongueflayer], str_23|agi_23|int_22|cha_22|level(20), wpex(153, 163, 158, 150,154,163), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_6|knows_shield_6|knows_power_strike_6|knows_ironflesh_6, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["nepenthe", "Nepenthe", "Nepenthe", tf_corporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_nepenthehead, itm_nepenthebody, itm_nepenthehands, itm_nepenthefeet, itm_demonclaw, itm_demonclaw_dual, itm_keresscythe, itm_destroyersledge, itm_guillotine, itm_necroshield5, itm_tongueflayer], str_23|agi_23|int_22|cha_22|level(20), wpex(151, 154, 169, 162,159,161), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_6|knows_shield_6|knows_power_strike_6|knows_ironflesh_6, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["chrysalis", "The Chrysalis", "The Chrysalis", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_chrysalishead], str_7|agi_5|int_4|cha_4|level(1), wpex(2, 8, 8, 4,3,10), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["gravemaster", "The Gravemaster", "The Gravemaster", tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_village_5|entry(5), 0, fac_kingdom_6, [itm_pilgrim_disguise, itm_wrapping_boots, itm_head_wrappings, itm_boneshovel], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(210, 213, 222, 208,200,213), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xe3f00241236db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["euryale", "Euryale", "Euryale", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_cretanlabyrinth|entry(2), 0, fac_kingdom_6, [itm_gorgonhead, itm_gorgonbody, itm_gorgonhands, itm_gorgonfeet], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(201, 207, 207, 222,201,212), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_10|knows_shield_10|knows_power_draw_10|knows_power_strike_10|knows_ironflesh_10, 0xe3f00241236db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["graeae", "The Graeae", "The Graeae", tf_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_museum|entry(13), 0, fac_kingdom_6, [itm_moontooth, itm_graeaehead, itm_graeaebody, itm_invisibilitymittens, itm_graeaefeet], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(225, 213, 208, 226,208,223), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_10|knows_shield_10|knows_power_throw_10|knows_power_strike_10|knows_ironflesh_10, 0xe3f00241236db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["mephistopheles", "Mephistopheles", "Mephistopheles", tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_castle_12_prison|entry(1), 0, fac_kingdom_6, [itm_goldenbow, itm_goldenfiddle, itm_goldenmask, itm_leather_jacket, itm_hide_boots], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(210, 203, 201, 226,214,225), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_10|knows_shield_10|knows_power_throw_10|knows_power_strike_10|knows_ironflesh_10, 0xe2d00e0095fdb6c37eb00000000000000001db6fb0000000000000000, 0x0],
  ["jabberwock", "Jabberwock", "Jabberwock", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, scn_fairyrealm|entry(18), 0, fac_kingdom_6, [itm_swhead, itm_swbody, itm_swhands, itm_swfeet], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(212, 209, 215, 222,207,205), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["bandersnatch", "Bandersnatch", "Bandersnatch", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, scn_fairyrealm|entry(19), 0, fac_kingdom_6, [itm_swhead, itm_swbody, itm_swhands, itm_swfeet], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(216, 213, 213, 221,229,227), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["rustmonster", "Rust", "Rust", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_fairyrealm|entry(24), 0, fac_kingdom_6, [itm_tartarushead], str_23|agi_5|int_4|cha_4|level(16), wpex(105, 116, 116, 116,114,110), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["plaster", "Plaster", "Plaster", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_barter_town|entry(13), 0, fac_kingdom_6, [itm_putridmallet], str_7|agi_5|int_4|cha_4|level(14), wpex(92, 85, 93, 90,97,85), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3|knows_ironflesh_1, 0x80b0862c952d39a36836e29a100000000001ce8ab0000000000000000, 0x80b0862c952d39a36836e29a100000000001ce8ab0000000000000000],
  ["plaguerats", "Plague Rats", "Plague Rats", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, scn_village_41|entry(6), 0, fac_commoners, [itm_plaguerats, itm_hawkclaws], str_7|agi_5|int_4|cha_4|level(5), wpex(109, 78, 86, 84,86,78), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["grue", "Grue", "Grue", tf_undead|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_kingdom_6, [itm_gruefork, itm_gruesomehead, itm_gruesomebody, itm_gruesomefeet, itm_invisibilitymittens, itm_grue], str_23|agi_23|int_4|cha_4|level(30), wpex(224, 218, 222, 221,218,211), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["necro_prison_guard", "Prison Guard", "Prison Guards", tf_corporeal_female|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_kereshead, itm_keresbody, itm_kereshands, itm_keresfeet, itm_keresscythe, itm_keresscythe], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(128, 139, 145, 141,140,136), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["necro_castle_guard", "Castle Guard", "Castle Guards", tf_undead|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_kingdom_6, [itm_ghasthead, itm_ghastbody, itm_ghasthands, itm_ghastfeet, itm_meatcleaver, itm_meatcleaver_dual, itm_meatcleaver, itm_meatcleaver_dual], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(125, 139, 137, 132,134,127), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["infected1walker", "Infected Man", "Infected Men", tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_quarter_staff, itm_stones, itm_plagueshroud, itm_shirt, itm_linen_tunic, itm_robe, itm_woolen_hose, itm_wrapping_boots, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(4), wpex(65, 69, 67, 61,72,63), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["infected2walker", "Infected Woman", "Infected Women", tf_female|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_staff, itm_stones, itm_plagueshroud, itm_dress, itm_blue_dress, itm_robe, itm_woolen_hose, itm_wrapping_boots, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(2), wpex(43, 46, 53, 48,41,51), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["necro_walker", "Filth", "Filth", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_morningstar, itm_flintlock_pistol, itm_cartridges, itm_filthbody, itm_filthfeet], str_7|agi_5|int_4|cha_4|level(15), wpex(104, 103, 109, 106,117,109)|wp_firearm(100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x800000001124000000020000000000000001c00800000000000000000, 0xbff0052064deeffffffffffff00000000001efff90000000000000000],
  ["irongolembleak_walker", "Iron Soldier", "Iron Soldier", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_golemfistiron, itm_golemfistiron_dual, itm_blunderbuss, itm_bearings, itm_golemheadiron, itm_golembodyiron, itm_golemhandsiron, itm_golemfeetiron], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(25), wpex(143, 140, 129, 140,138,143), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  # === BEGIN SNS SCENE RESIDENT NPCS ===
  ["constable_hareck", "The Bloodfountain", "The Bloodfountain", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_hero, 0, 0, fac_commoners, [itm_invisibilityscarf, itm_invisibilitycoat, itm_invisibilitymittens, itm_invisibilitysocks], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(5), wpex(21, 28, 30, 24,28,29), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0xc41c001fb15234eb6dd3f, 0x0],
  ["xerina", "Anorex", "Anorex", tf_female|tf_hero, 0, 0, fac_commoners, [itm_mummerpaintf, itm_leather_jerkin, itm_hide_boots, itm_corpse, itm_corpse], str_15|agi_15|int_4|cha_4|level(39), wpex(324, 333, 325, 320,351,335), knows_riding_6|knows_athletics_8|knows_shield_3|knows_power_draw_4|knows_power_strike_5|knows_ironflesh_5, 0x1ac0820074920561d0b51e6ed00000000001d40ed0000000000000000, 0x0],
  ["dranton", "Knotnard", "Knotnard", tf_hero, 0, 0, fac_commoners, [itm_mummerpaint, itm_leather_vest, itm_hide_boots, itm_corpse, itm_corpse], str_15|agi_15|int_4|cha_4|level(42), wpex(342, 334, 349, 340,330,361), knows_riding_4|knows_athletics_4|knows_shield_3|knows_power_draw_4|knows_power_strike_5|knows_ironflesh_7, 0xa460c3002470c50f3502879f800000000001ce0a00000000000000000, 0x0],
  ["kradus", "Sodark", "Sodark", tf_hero, 0, 0, fac_commoners, [itm_mummerpaint, itm_padded_leather, itm_hide_boots, itm_corpse, itm_corpse], str_15|agi_15|int_4|cha_4|level(43), wpex(297, 301, 293, 301,277,289), knows_riding_4|knows_athletics_4|knows_shield_3|knows_power_draw_4|knows_power_strike_5|knows_ironflesh_7, 0xf5b1052c61ce1a9521db1375200000000001ed31b0000000000000000, 0x0],
  ["buxworth", "Buxworth", "Buxworth", tf_female|tf_hero, 0, 0, fac_commoners, [itm_mummerpaintf, itm_shirt, itm_leather_boots, itm_corpse, itm_corpse], str_15|agi_15|int_4|cha_4|level(45), wpex(250, 256, 275, 255,273,260), knows_riding_6|knows_athletics_8|knows_shield_3|knows_power_draw_4|knows_power_strike_5|knows_ironflesh_5, 0xf5b1052c61ce1a9521db1375200000000001ed31b0000000000000000, 0x0],
  ["drdealgood", "Wheelgood", "Wheelgood", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_robe, itm_blackshoes, itm_bloodybanner], str_7|agi_5|int_4|cha_4|level(4), wpex(65, 62, 61, 69,69,64), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0xd360c201438ae55e30d5e48a500000000001ec6790000000000000000, 0xd360c201438ae55e30d5e48a500000000001ec6790000000000000000],
  ["barterer", "Gatherer", "Gatherer", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_commoners, [itm_coffinnails, itm_silverhammer, itm_flyingcarpet, itm_sludgeenginehead, itm_leather_vest, itm_leather_boots, itm_leather_gloves], str_7|agi_5|int_4|cha_4|level(9), wpex(75, 78, 78, 79,86,79), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_1, 0x41710600a2301b6acda50a65400000000001e28940000000000000000, 0x41710600a2301b6acda50a65400000000001e28940000000000000000],
  ["dolomite", "Dolomite", "Dolomite", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_flintlock_pistol, itm_cartridges, itm_fracture, itm_necrohelm3, itm_necroarmor4, itm_necrogauntlets5, itm_necrogreaves2, itm_necroshield7], str_15|agi_15|int_4|cha_4|level(14), wpex(106, 103, 113, 114,106,104)|wp_firearm(250), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_1|knows_power_throw_1, 0x1b200100336db6db6db6db6fb00000000001db6db0000000000000000, 0x1b200100336db6db6db6db6fb00000000001db6db0000000000000000],
  ["max", "Madman", "Madman", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_coachgun, itm_magnums, itm_axeblack, itm_assassinmask, itm_pilgrim_disguise, itm_hide_boots], str_7|agi_5|int_4|cha_4|level(25), wpex(142, 143, 136, 145,152,130), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_5|knows_shield_4|knows_power_draw_4|knows_power_strike_4|knows_ironflesh_3, 0x4260820034aaa8de8932dca6900000000001d395d0000000000000000, 0x4260820034aaa8de8932dca6900000000001d395d0000000000000000],
  ["enmity", "Enmity", "Enmity", tf_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_dartgun, itm_slayersaltdarts, itm_slayersilverdarts, itm_mail_hauberk, itm_mail_mittens, itm_mail_boots], str_7|agi_5|int_4|cha_4|level(25), wpex(138, 131, 120, 126,120,138)|wp_firearm(150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0xfff00900506db6db6c315b6db00000000001db6fb0000000000000000, 0xfff00900506db6db6c315b6db00000000001db6fb0000000000000000],
  ["horsekiller", "Horsekiller", "Horsekiller", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_shovel2, itm_stones, itm_nomad_boots], str_7|agi_5|int_4|cha_4|level(3), wpex(30, 38, 54, 40,38,38), knows_inventory_management_2|knows_spotting_2|knows_pathfinding_2|knows_tracking_2|knows_athletics_3|knows_weapon_master_1|knows_power_strike_2|knows_ironflesh_1, 0x1a300301137db63b7db7db6ff00000000001db6db0000000000000000, 0x1a300301137db63b7db7db6ff00000000001db6db0000000000000000],
  ["moontooth", "Moon Tooth", "Moon Tooth", tf_guarantee_helmet|tf_guarantee_armor, 0, 0, fac_neutral, [itm_robe, itm_black_hood], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(338, 311, 316, 324,304,330), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_athletics_10|knows_shield_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xfff08938a5fc7ff800000000000000000001db6fb0000000000000000, 0x0],
  ["nikola", "Nikola", "Nikola", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_leather_cap, itm_leather_apron, itm_leather_boots, itm_leather_gloves, itm_golemfistgold, itm_golemfistgold_dual, itm_fistofthegods, itm_lightningballs], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(204, 226, 205, 215,201,201), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0x7bf0024c4361b6db60321b0dd00000000001db6fb0000000000000000, 0x0],
  ["robin", "Robin Hood", "Robin Hood", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_war_bow, itm_bodkin_arrows, itm_sword_medieval_b, itm_pilgrim_hood, itm_pilgrim_disguise, itm_hide_boots], str_7|agi_5|int_4|cha_4|level(25), wpex(136, 146, 146, 134,141,147), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_athletics_5|knows_shield_4|knows_power_draw_4|knows_power_strike_4|knows_ironflesh_3, 0x42608250a4aaa8de8932dca6900000000001d395d0000000000000000, 0x42608250a4aaa8de8932dca6900000000001d395d0000000000000000],
  ["marian", "Maid Marian", "Maid Marian", tf_female|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_long_bow, itm_khergit_arrows, itm_sword_medieval_b_small, itm_lady_dress_green, itm_turret_hat_green, itm_ravengloves], str_15|agi_15|int_4|cha_4|level(14), wpex(87, 86, 102, 97,98,85), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_power_draw_1|knows_power_throw_1, 0x3a0c200235696e88d334dee400000000001dcd240000000000000000, 0x3a0c200235696e88d334dee400000000001dcd240000000000000000],
  ["much", "Much, the Miller's Son", "Much, the Miller's Son", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_throwing_axes, itm_hand_axe, itm_leather_cap, itm_leather_apron, itm_leather_boots, itm_leather_gloves], str_7|agi_5|int_4|cha_4|level(4), wpex(67, 62, 70, 63,67,72), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x8140405c406da8b36e66d372100000000001d591a0000000000000000, 0x8140405c406da8b36e66d372100000000001d591a0000000000000000],
  ["tuck", "Friar Tuck", "Friar Tuck", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_stones, itm_winged_mace, itm_courtly_outfit, itm_felt_hat, itm_hide_boots], str_7|agi_5|int_4|cha_4|level(4), wpex(66, 62, 74, 74,63,63), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1, 0xa40044192151d72c96b89e6db00000000001f6a7a0000000000000000, 0xa40044192151d72c96b89e6db00000000001f6a7a0000000000000000],
  ["john", "Little John", "Little John", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_hunting_bow, itm_arrows, itm_iron_staff, itm_leather_vest, itm_hide_boots], str_7|agi_5|int_4|cha_4|level(14), wpex(87, 99, 93, 95,87,89), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3|knows_ironflesh_1, 0x80b0862c952d39a36836e29a100000000001ce8ab0000000000000000, 0x80b0862c952d39a36836e29a100000000001ce8ab0000000000000000],
  ["alan", "Alan-a-Dale", "Alan-a-Dale", tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_hunting_crossbow, itm_steel_bolts, itm_sword_medieval_a, itm_tabard, itm_leather_boots], str_7|agi_5|int_4|cha_4|level(9), wpex(78, 86, 75, 91,75,87), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_shield_1, 0x41710600a2301b6acda50a65400000000001e28940000000000000000, 0x41710600a2301b6acda50a65400000000001e28940000000000000000],
  ["will", "Will Scarlet", "Will Scarlet", tf_guarantee_ranged|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_throwing_daggers, itm_bastard_sword_a, itm_haubergeon, itm_mail_chausses], str_7|agi_5|int_4|cha_4|level(20), wpex(110, 108, 102, 109,115,117), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3|knows_power_strike_2|knows_ironflesh_2, 0x38100c0c968b4b1471cb2231a00000000001da42a0000000000000000, 0x38100c0c968b4b1471cb2231a00000000001da42a0000000000000000],
  ["circe", "Circe", "Circe", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_hawkclaws, itm_hawkhead], str_7|agi_5|int_4|cha_4|level(3), wpex(54, 38, 39, 35,30,31), knows_inventory_management_2|knows_spotting_2|knows_pathfinding_2|knows_tracking_2|knows_athletics_3|knows_weapon_master_1|knows_power_strike_2|knows_ironflesh_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["sheriff1", "The Sheriff of Nothing", "The Sheriff of Nothing", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_outlaws, [itm_flintlock_pistol, itm_cartridges, itm_shovel2, itm_slayerarmor, itm_sheriffhat, itm_slayerboots, itm_slayergloves], str_7|agi_5|int_4|cha_4|level(25), wpex(138, 131, 134, 141,127,137)|wp_firearm(150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x81808654251454f17699abceb00000000001dcb330000000000000000, 0x81808654251454f17699abceb00000000001dcb330000000000000000],
  ["deadantihero", "Fallen Antihero", "Fallen Antihero", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_invisibilityscarf, itm_invisibilitycoat, itm_invisibilitysocks, itm_invisibilitymittens], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(316, 336, 325, 334,321,317), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_athletics_10|knows_shield_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xe3f0832d468a58c3ae1d966b600000000001e37530000000000000000, 0x0],
  ["akhadthell", "Akhad Thell", "Akhad Thell", tf_undead|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_coarse_tunic, itm_deathhead, itm_deathfeet, itm_deathhands, itm_keresscythe], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(306, 308, 301, 304,319,337), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_athletics_10|knows_shield_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xe3f0832d468a58c3ae1d966b600000000001e37530000000000000000, 0x0],
  ["threeblindmice", "Three Blind Mice", "Three Blind Mice", tf_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_graeaehead, itm_deathrobe, itm_graeaefeet, itm_deathgloves], str_7|agi_5|int_4|cha_4|level(13), wpex(133, 137, 151, 139,132,144), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1870c604442e57554d3d1a90900000000001e391b0000000000000000, 0x0],
  ["theking", "Old King Cole", "Old King Cole", tf_guarantee_helmet|tf_guarantee_armor, 0, 0, fac_neutral, [itm_hadesrobe, itm_lichhelm], str_7|agi_5|int_4|cha_4|level(13), wpex(147, 147, 135, 139,140,144), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0xe3f0832d468a58c3ae1d966b600000000001e37530000000000000000, 0x0],
  ["thequeen", "The Queen of Hearts", "The Queen of Hearts", tf_female|tf_guarantee_helmet|tf_guarantee_armor, 0, 0, fac_neutral, [itm_miaface, itm_bride_dress], str_7|agi_5|int_4|cha_4|level(13), wpex(140, 133, 138, 130,152,138), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x18000100036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["thyself", "Thyself", "Thyself", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_assassinmask, itm_robe, itm_khanfist, itm_black_greaves], str_7|agi_5|int_4|cha_4|level(13), wpex(137, 134, 147, 151,144,146), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1bf043014479d72491fb1376a00000000001cc7a10000000000000000, 0x0],
  ["thefarmer", "The Farmer in the Dell", "The Farmer in the Dell", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_wf_sombrero_a_1_1, itm_vaeg_peasant_c, itm_bn_farmer_shoes, itm_bw_sp_republican_gloves], str_7|agi_5|int_4|cha_4|level(13), wpex(150, 147, 152, 150,146,140), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1870c604442e57554d3d1a90900000000001e391b0000000000000000, 0x0],
  ["thehuntsman", "The Huntsman", "The Huntsman", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_vampire_helm, itm_rawhide_coat, itm_hunter_boots, itm_vampire_gauntlets], str_7|agi_5|int_4|cha_4|level(13), wpex(149, 142, 136, 136,136,150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1ac08448161238a453595439400000000001e276d0000000000000000, 0x0],
  ["thepiper", "The Pied Piper", "The Pied Piper", tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_apothecaryhelm, itm_light_leather, itm_light_leather_boots], str_7|agi_5|int_4|cha_4|level(13), wpex(137, 152, 144, 145,148,134), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1a8043292254c8a568c6b44a900000000001ca4930000000000000000, 0x0],
  ["thecandlestickmaker", "Jack Be Nimble", "Jack Be Nimble", tf_guarantee_helmet, 0, 0, fac_neutral, [itm_silverspectacles], str_7|agi_5|int_4|cha_4|level(13), wpex(138, 138, 134, 142,139,150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1910c158c3c65b246e97128ed00000000001dc8cc0000000000000000, 0x0],
  ["thebaker", "Patty Cake", "Patty Cake", tf_female|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_felt_hat, itm_courtly_outfit, itm_wrapping_boots], str_7|agi_5|int_4|cha_4|level(13), wpex(135, 141, 138, 137,132,142), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0xe4d08900132e34f576278b72500000000001eb2e80000000000000000, 0x0],
  ["thebutcher", "The Big Bad Wolf", "The Big Bad Wolf", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_wolfhelm, itm_butcherapron, itm_blackshoes, itm_hornedgloves], str_7|agi_5|int_4|cha_4|level(13), wpex(134, 149, 133, 146,134,136), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1871093891bdeca34a1d6cbae00000000001c477a0000000000000000, 0x0],
  ["hansel", "Hansel", "Hansel", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_brollachanhead], str_23|agi_5|int_4|cha_4|level(16), wpex(114, 106, 109, 100,106,107), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["gretel", "Gretel", "Gretel", tf_incorporeal_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_brollachanhead], str_23|agi_5|int_4|cha_4|level(16), wpex(115, 100, 103, 116,100,119), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["truth", "Truth", "Truth", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_neutral, [], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(213, 201, 218, 216,213,209), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["lies", "Lies", "Lies", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_neutral, [], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(204, 224, 216, 226,222,206), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["tweedledum", "Tweedle Dum", "Tweedle Dum", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_shadowhead, itm_shadowbody, itm_shadowhands, itm_shadowfeet], str_23|agi_5|int_4|cha_4|level(16), wpex(109, 113, 111, 102,112,119), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["tweedledee", "Tweedle Dee", "Tweedle Dee", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_shadowhead, itm_shadowbody, itm_shadowhands, itm_shadowfeet], str_23|agi_5|int_4|cha_4|level(16), wpex(103, 117, 108, 114,114,109), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["mamad", "Mama D", "Mama D", tf_female|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_robe, itm_nomad_boots], str_23|agi_5|int_4|cha_4|level(16), wpex(108, 106, 100, 115,116,100), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_strike_2|knows_ironflesh_2, 0xfc00c700145d88b7ac8c9390000000000001eca650000000000000000, 0xfc00c700145d88b7ac8c9390000000000001eca650000000000000000],
  # === END SNS SCENE RESIDENT NPCS ===
  # === BEGIN SNS REMAINING COMBAT UNITS ===
  ["slave_girl","Indentured Girl","Indentured Girls",tf_female|tf_guarantee_armor|tf_guarantee_boots,0,0,fac_commoners,
   [itm_gothic_hv_vampire_dagger, itm_vaeg_fem_dress_brown, itm_vamp_light_boot],str_7|agi_5|int_4|cha_4|level(4),wp_one_handed(60) | wp_throwing(70),knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1,0x1000000000000000000000000001c00000000000000000000,0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["erinys", "Erinys", "Erinyes", tf_female|tf_guarantee_ranged|tf_guarantee_horse|tf_guarantee_helmet|tf_guarantee_armor|tf_mounted, 0, 0, fac_commoners, [itm_antiherohelm, itm_fireofthegods, itm_skycladf, itm_charger, itm_corpse, itm_corpse, itm_horsecorpse, itm_horsecorpse], str_7|agi_5|int_4|cha_4|level(25), wpex(217, 207, 219, 226,220,227), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_athletics_5|knows_shield_5|knows_power_throw_5|knows_ironflesh_5, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["alchemist", "Alchemist", "Alchemist", tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_quicksilver_rapier, itm_quicksilver_dagger_dual, itm_quicksilver_mask, itm_leather_jacket, itm_leather_boots, itm_leather_gloves], str_7|agi_5|int_4|cha_4|level(30), wpex(210, 226, 226, 216,201,229), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_8|knows_shield_8|knows_power_strike_8|knows_ironflesh_8, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["infected1", "Infected Man", "Infected Men", tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_quarter_staff, itm_stones, itm_plagueshroud, itm_shirt, itm_linen_tunic, itm_robe, itm_woolen_hose, itm_wrapping_boots, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(4), wpex(69, 69, 74, 60,63,74), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["infected2", "Infected Woman", "Infected Women", tf_female|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_staff, itm_stones, itm_plagueshroud, itm_dress, itm_blue_dress, itm_robe, itm_woolen_hose, itm_wrapping_boots, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(2), wpex(46, 50, 46, 45,47,42), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["nemesis1g", "Nemesis", "Nemesis", tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_fawkesmask, itm_light_leather, itm_light_leather_boots, itm_leather_gloves, itm_meatcleaver_dual, itm_meatcleaver, itm_coachgun, itm_magnums, itm_hunter, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(10), wpex(68, 64, 66, 60,65,66), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1|knows_power_draw_1|knows_power_throw_1|knows_power_strike_1|knows_ironflesh_1, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["nemesis1e", "Nemesis", "Nemesis", tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_necrohelm3, itm_necroarmor3, itm_necrogreaves3, itm_necrogauntlets3, itm_necroshield4, itm_throwingskulls, itm_kindling, itm_necrohorseburned], str_7|agi_5|int_4|cha_4|level(10), wpex(74, 61, 75, 70,63,61), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1|knows_power_draw_1|knows_power_throw_1|knows_power_strike_1|knows_ironflesh_1, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["nemesis2g", "Nemesis", "Nemesis", tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_black_helmet, itm_black_armor, itm_black_greaves, itm_mail_mittens, itm_steel_shield, itm_great_sword, itm_throwing_daggers, itm_throwing_daggers, itm_warhorse, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(20), wpex(123, 123, 141, 121,129,121), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_athletics_4|knows_power_draw_4|knows_power_throw_4|knows_power_strike_4|knows_ironflesh_4, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["nemesis2e", "Nemesis", "Nemesis", tf_incorporeal_male|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_headless_helm, itm_headless_armor, itm_headless_greaves, itm_necrogauntlets6, itm_demonclaw_dual, itm_soulstealer, itm_blunderbuss, itm_bearings, itm_headless_horse], str_7|agi_5|int_4|cha_4|level(20), wpex(134, 128, 141, 122,134,131), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_athletics_4|knows_power_draw_4|knows_power_throw_4|knows_power_strike_4|knows_ironflesh_4, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["nemesis3g", "Nemesis", "Nemesis", tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_antiherohelm, itm_skyclad, itm_iron_greaves, itm_gauntlets, itm_quicksilver_dagger_dual, itm_moontooth, itm_fireofthegods, itm_manticore, itm_corpse, itm_corpse], str_7|agi_5|int_4|cha_4|level(30), wpex(271, 244, 265, 241,258,257), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_9|knows_athletics_8|knows_power_draw_8|knows_power_throw_8|knows_power_strike_8|knows_ironflesh_8, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["nemesis3e", "Nemesis", "Nemesis", tf_undead|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_lichhelm, itm_wolfarmor, itm_wolfboots, itm_wolfgloves, itm_wolfclaw_dual, itm_vampire_sword, itm_bloodcannon, itm_bloodcannonballs, itm_shadowbeast], str_7|agi_5|int_4|cha_4|level(30), wpex(257, 267, 262, 244,242,263), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_9|knows_athletics_8|knows_power_draw_8|knows_power_throw_8|knows_power_strike_8|knows_ironflesh_8, 0x400000001124000000020000000000000001c00800000000000000000, 0xfff0052064deeffffffffffff00000000001efff90000000000000000],
  ["hades", "Hades", "Hades", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_neutral, [itm_hadesrobe, itm_lichhelm, itm_necrogauntlets5, itm_necrogreaves5, itm_necroshield5, itm_tormented, itm_guillotine, itm_tongueflayer, itm_necrogauntlets6, itm_necrogreaves6, itm_necroshield6, itm_shadowhorse, itm_soulstealer, itm_usurper, itm_necrogauntlets7, itm_necrogreaves7, itm_necroshield7, itm_mancatcher, itm_blunderbuss, itm_bearings, itm_torque], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(314, 329, 300, 337,338,304), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_athletics_10|knows_shield_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xe3f0832d468a58c3ae1d966b600000000001e37530000000000000000, 0x0],
  ["kraken", "Kraken", "Kraken", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_neutral, [itm_krakenfury, itm_krakenhead, itm_flyingointment], strength(31)|agility(31)|intelligence(30)|charisma(30)|level(30), wpex(312, 321, 329, 312,330,312), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_athletics_10|knows_shield_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0x2000000000000000000000, 0x20010000001fffffffffff],
  ["willcrimson", "Will Crimson", "Will Crimson", tf_undead|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_throwing_axes, itm_axeblack, itm_demonhead, itm_haubergeon, itm_mail_chausses], str_7|agi_5|int_4|cha_4|level(20), wpex(103, 116, 109, 110,114,102), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_3|knows_shield_3|knows_power_strike_2|knows_ironflesh_2, 0x38100c0c968b4b1471cb2231a00000000001da42a0000000000000000, 0x38100c0c968b4b1471cb2231a00000000001da42a0000000000000000],
  ["sheriff2", "The Sheriff of Nothing", "The Sheriff of Nothing", tf_undead|tf_guarantee_ranged|tf_guarantee_horse|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots|tf_mounted, 0, 0, fac_outlaws, [itm_coachgun, itm_magnums, itm_pitchfork2, itm_slayerarmor, itm_sheriffhat, itm_slayerboots, itm_slayergloves, itm_deathhorse], str_7|agi_5|int_4|cha_4|level(25), wpex(135, 140, 120, 127,131,123)|wp_firearm(150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x81808654251454f17699abceb00000000001dcb330000000000000000, 0x81808654251454f17699abceb00000000001dcb330000000000000000],
  ["sheriff3", "The Sheriff of Nothing", "The Sheriff of Nothing", tf_undead|tf_guarantee_ranged|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_outlaws, [itm_blunderbuss, itm_bearings, itm_scythe2, itm_slayerarmor, itm_sheriffhat, itm_slayerboots, itm_slayergloves], str_7|agi_5|int_4|cha_4|level(25), wpex(135, 134, 126, 127,120,139)|wp_firearm(150), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_5|knows_shield_3|knows_power_strike_3|knows_ironflesh_3, 0x81808654251454f17699abceb00000000001dcb330000000000000000, 0x81808654251454f17699abceb00000000001dcb330000000000000000],
  ["jackfrost", "Jakfraust", "Jakfraust", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_invisibilityscarf, itm_invisibilitycoat, itm_invisibilitysocks, itm_invisibilitymittens], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(226, 229, 219, 218,226,218), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xfc00032c036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["jackfrost2", "Jakfraust", "Jakfraust", tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_mummerpaint, itm_nomad_boots], strength(31)|agility(5)|intelligence(4)|charisma(4)|level(30), wpex(227, 211, 214, 200,221,225), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_engineer_10|knows_inventory_management_2|knows_athletics_10|knows_power_strike_10|knows_ironflesh_10|0xb000000000000000000000000, 0xfc00032c036db6db6db6db6db00000000001db6db0000000000000000, 0x0],
  ["olredder", "Ol' Redder", "Ol' Redder", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_commoners, [itm_olredder, itm_ravenclaws], str_7|agi_5|int_4|cha_4|level(5), wpex(111, 73, 79, 77,75,83), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1, 0x1000000000000000000000000001c00000000000000000000, 0x3bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ["pothinus", "Pothinus the Eunuch", "Pothinus the Eunuch", tf_guarantee_shield|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_robe, itm_wrapping_boots, itm_spiked_mace], str_15|agi_5|int_4|cha_4|level(15), wpex(246, 115, 111, 102,102,104), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_4|knows_power_strike_4|knows_ironflesh_4, 0x1ad04f3804c5a90150c25c7ae00000000001dcd7c0000000000000000, 0x0],
  ["poppetmaster1", "Andre", "Andre", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_poppetmaster], str_7|agi_5|int_4|cha_4|level(13), wpex(67, 75, 70, 70,62,68), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_1|knows_shield_1|knows_power_throw_1|knows_power_strike_1|knows_ironflesh_1, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["poppetmaster2", "Andre", "Andre", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_poppetmaster, itm_porcelaindoll], str_7|agi_5|int_4|cha_4|level(18), wpex(100, 97, 94, 95,106,101), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_2|knows_shield_2|knows_power_throw_2|knows_power_strike_2|knows_ironflesh_2, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["poppetmaster3", "Andre", "Andre", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_poppetmaster, itm_porcelaindoll, itm_bonedoll], str_7|agi_5|int_4|cha_4|level(23), wpex(123, 119, 112, 116,121,113), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_3|knows_shield_3|knows_power_throw_3|knows_power_strike_3|knows_ironflesh_3, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["poppetmaster4", "Andre", "Andre", tf_incorporeal_male|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_poppetmaster, itm_porcelaindoll, itm_bonedoll, itm_wickerdoll], str_7|agi_5|int_4|cha_4|level(28), wpex(147, 142, 148, 155,160,163), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_4|knows_shield_4|knows_power_throw_4|knows_power_strike_4|knows_ironflesh_4, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["poppetmaster5", "Andre", "Andre", tf_incorporeal_male|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_poppetmaster, itm_porcelaindoll, itm_bonedoll, itm_wickerdoll, itm_irondoll], str_7|agi_5|int_4|cha_4|level(33), wpex(176, 160, 174, 168,162,174), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_5|knows_shield_5|knows_power_throw_5|knows_power_strike_5|knows_ironflesh_5, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  ["poppetmaster6", "Andre", "Andre", tf_incorporeal_male|tf_guarantee_ranged|tf_guarantee_shield|tf_guarantee_gloves|tf_guarantee_helmet|tf_guarantee_armor|tf_guarantee_boots, 0, 0, fac_neutral, [itm_poppetmaster, itm_porcelaindoll, itm_bonedoll, itm_wickerdoll, itm_irondoll, itm_slenderdoll], str_7|agi_5|int_4|cha_4|level(38), wpex(190, 196, 209, 194,217,210), knows_trade_2|knows_leadership_1|knows_prisoner_management_1|knows_inventory_management_2|knows_riding_1|knows_athletics_6|knows_shield_6|knows_power_throw_6|knows_power_strike_6|knows_ironflesh_6, 0x1c00000000000000000000, 0xcff00730b6db6db6db7fbffff00000000001efffe0000000000000000],
  # === END SNS REMAINING COMBAT UNITS ===

  # === BEGIN SNS_EXTRA_TROOPS ===
  ['game', 'Game', 'Game', 0x10, 0, 0, fac_commoners, [], 0x4000000040000000000000000000000004040507, 0x0, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['unarmed_troop', 'Unarmed Troop', 'Unarmed Troops', 0x10, 0, 0, fac_commoners, [itm_arrows, itm_short_bow], 0x400000004000000000000000000000000404050f, 0x0, 0x2000000001000000000002000000000112, 0x0000000000000000000000000000000000000000000000000000000000000000],
  ['prey', 'Prey', 'Prey', 0x0, 0, 0, fac_neutral, [], 0x4000000040000000000000000000000104040507, 0xf43f100461283c, 0x0, 0x0000000000000000000000000000000000000000001c00000000000000000000, 0x0000000cff00030b6db6db6db7fbffff00000000001efffe0000000000000000],
  ['wife', 'Oliv', 'Oliv', 0x208001, 0, 0, fac_commoners, [itm_headcloth, itm_peasant_dress, itm_corpse, itm_corpse], 0x4000000040000000000000000000000504040507, 0x13c5311c5413048, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['husband', 'Jona', 'Jona', 0x308000, 0, 0, fac_commoners, [itm_leather_apron, itm_nomad_boots, itm_leather_gloves, itm_corpse, itm_corpse], 0x4000000040000000000000000000000404040507, 0xf0401284a10045, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000001c00000000000000000000, 0x0000000cff00030b6db6db6db7fbffff00000000001efffe0000000000000000],
  ['mother', 'Esta', 'Esta', 0x208001, 0, 0, fac_commoners, [itm_wimple_a, itm_dress, itm_blue_hose, itm_corpse, itm_corpse], 0x4000000040000000000000000000000a04040507, 0x1985c1946116455, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['son1', 'Jase', 'Jase', 0x208000, 0, 0, fac_commoners, [itm_linen_tunic, itm_leather_gloves, itm_corpse, itm_corpse], 0x4000000040000000000000000000000404040507, 0xd82e0b42e0b836, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000001c00000000000000000000, 0x0000000cff00030b6db6db6db7fbffff00000000001efffe0000000000000000],
  ['son2', 'Jami', 'Jami', 0x208000, 0, 0, fac_commoners, [itm_linen_tunic, itm_leather_gloves, itm_corpse, itm_corpse], 0x4000000040000000000000000000000304040507, 0xc42f0d82f0c839, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000001c00000000000000000000, 0x0000000cff00030b6db6db6db7fbffff00000000001efffe0000000000000000],
  ['son3', 'Jimb', 'Jimb', 0x208000, 0, 0, fac_commoners, [itm_linen_tunic, itm_leather_gloves, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xc4390cc360d435, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000001c00000000000000000000, 0x0000000cff00030b6db6db6db7fbffff00000000001efffe0000000000000000],
  ['son4', 'Josa', 'Josa', 0x208000, 0, 0, fac_commoners, [itm_linen_tunic, itm_leather_gloves, itm_corpse, itm_corpse], 0x4000000040000000000000000000000104040507, 0xcc310bc360b433, 0x1000000000002000000000112, 0x0000000000000000000000000000000000000000001c00000000000000000000, 0x0000000cff00030b6db6db6db7fbffff00000000001efffe0000000000000000],
  ['daughter1', 'Mari', 'Mari', 0x208001, 0, 0, fac_commoners, [itm_blue_dress, itm_blue_hose, itm_corpse, itm_corpse], 0x4000000040000000000000000000000104040507, 0xc4340b43a0dc32, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['daughter2', 'Iren', 'Iren', 0x208001, 0, 0, fac_commoners, [itm_blue_dress, itm_blue_hose, itm_corpse, itm_corpse], 0x4000000040000000000000000000000104040507, 0xe8330e8360c434, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['daughter3', 'Bett', 'Bett', 0x208001, 0, 0, fac_commoners, [itm_blue_dress, itm_blue_hose, itm_corpse, itm_corpse], 0x4000000040000000000000000000000104040507, 0xe4330b8300c037, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['daughter4', 'Roza', 'Roza', 0x208001, 0, 0, fac_commoners, [itm_blue_dress, itm_blue_hose, itm_corpse, itm_corpse], 0x4000000040000000000000000000000104040507, 0xc4310cc340e838, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['casanova', 'Casanova', 'Casanovas', 0x0, 0, 0, fac_commoners, [itm_corpse, itm_corpse], 0x4000000040000000000000000000000404040507, 0x641d0501f0601c, 0x1000000000002000000000112, 0x0000000400000001124000000020000000000000001c00800000000000000000, 0x0000000fff0052064deeffffffffffff00000000001efff90000000000000000],
  ['harlot', 'Harlot', 'Harlots', 0x1, 0, 0, fac_commoners, [itm_corpse, itm_corpse], 0x4000000040000000000000000000000404040507, 0x78170501a0541c, 0x1000000000002000000000112, 0x0000000000000001000000000000000000000000001c00000000000000000000, 0x00000003bf0030067ff7fbffefff6dff00000000001f6dbf0000000000000000],
  ['forlorn_man', 'Forlorn Man', 'Forlorn Man', 0x10, scn_village_61|entry(5), 0, fac_commoners, [itm_leather_jerkin, itm_leather_boots], 0x4000000040000000000000000000000504040507, 0x681f0681406c15, 0x1000000000002000000000112, 0x00000001bf00600906036db6db01b6fb00000000001db6c30000000000000000],
  ['ramun_the_slave_trader', 'Ramun, the slave trader', 'Ramun, the slave trader', 0x10, 0, 0, fac_commoners, [itm_leather_jacket, itm_hide_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000504040507, 0x70150641c05c18, 0x1000000000002000000000112, 0x0000000fd5105592385281c55b8e44eb00000000001d9b220000000000000000],
  ['galeas', 'Galeas', 'Galeas', 0x10, 0, 0, fac_commoners, [itm_leather_jacket, itm_hide_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000504040507, 0x50170581f0741d, 0x1000000000002000000000112, 0x00000000000000000000000000000000000000000004718201c073191a9bb10c],
  ['tarot_reader_1', 'Mopsus the Reader', 'Mopsus the Reader', 0xf00000, 0, 0, fac_neutral, [itm_robe, itm_black_hood, itm_wrapping_boots], 0x4000000000000000000000000000001e0404051f, 0x368ce384d9334d2, 0xaa000000000ab000000000002000a00000112, 0x0000000fff00158036db6db6db6db6db00000000001db6db0000000000000000],
  ['knight_2_1_wife', 'Lady Junitha', 'knight 2 1 wife', 0x10000011, 0, 0, fac_kingdom_2, [itm_lady_dress_green, itm_turret_hat_green, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xdc3f0d4360dc3a, 0x3000000000002000000000112, 0x00000007c0101002588caf17142ab93d00000000001ddfa40000000000000000],
  ['knight_3_1_wife', 'Lady Borge', 'knight 3 1 wife', 0x10000011, 0, 0, fac_kingdom_3, [itm_nomad_vest, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xcc3c0e4400f83c, 0x3000000000002000000000112, 0x000000056e082002471c91c8aa2a130b00000000001d48a40000000000000000],
  ['knight_4_1_wife', 'Lady Jadeth', 'knight 4 1 wife', 0x10000011, 0, 0, fac_kingdom_4, [itm_court_dress, itm_wimple_with_veil, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0x1003f0d03b0f032, 0x3000000000002000000000112, 0x000000054b100003274d65d2d239eb1300000000001d49080000000000000000],
  ['knight_5_1_wife', 'Lady Brina', 'knight 5 1 wife', 0x10000011, 0, 0, fac_kingdom_5, [itm_lady_dress_green, itm_turret_hat_green, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xd43a1003b0c83e, 0x3000000000002000000000112, 0x00000007e900200416ed96e88b8d595a00000000001cb8ac0000000000000000],
  ['knight_6_1_wife', 'Persephone', 'knight 6 1 wife', 0x10000011, 0, 0, fac_kingdom_1, [itm_miaface, itm_bride_dress, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xd0340dc380e03a, 0x3000000000002000000000112, 0x000000018000100036db6db6db6db6db00000000001db6db0000000000000000],
  ['knight_1_2_wife', 'Lady Nelda', 'knight 1 1 wife', 0x10000011, 0, 0, fac_kingdom_1, [itm_lady_dress_ruby, itm_turret_hat_ruby, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xc8350dc380dc3c, 0x3000000000002000000000112, 0x000000054f08100232636aa90d6e194b00000000001e43130000000000000000],
  ['knight_2_2_wife', 'Lady Katia', 'knight 2 1 wife', 0x10000011, 0, 0, fac_kingdom_2, [itm_lady_dress_green, itm_turret_hat_green, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xd43c0cc3a0d43b, 0x3000000000002000000000112, 0x00000008c00c20032aa5ae36b4259b9300000000001da6a50000000000000000],
  ['knight_3_2_wife', 'Lady Tuan', 'knight 3 1 wife', 0x10000011, 0, 0, fac_kingdom_3, [itm_nomad_vest, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xfc3f0c8350e437, 0x3000000000002000000000112, 0x00000008ec0820062ce4d246b38e632e00000000001d52910000000000000000],
  ['knight_4_2_wife', 'Lady Miar', 'knight 4 1 wife', 0x10000011, 0, 0, fac_kingdom_4, [itm_court_dress, itm_wimple_with_veil, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0x1003b0d03c0d03c, 0x3000000000002000000000112, 0x000000058610000664d3693664f0c54b00000000001d332d0000000000000000],
  ['knight_5_2_wife', 'Lady Aliena', 'knight 5 1 wife', 0x10000011, 0, 0, fac_kingdom_5, [itm_lady_dress_green, itm_turret_hat_green, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xcc380f0340dc3b, 0x3000000000002000000000112, 0x000000057008200222d432cf6d4a2ae300000000001d37a10000000000000000],
  ['knight_1_1_daughter', 'Lady Bela', 'knight 1 1 daughter', 0x10000011, 0, 0, fac_kingdom_1, [itm_lady_dress_blue, itm_turret_hat_blue, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xd43c0d8370fc35, 0x3000000000002000000000112, 0x000000018f0410064854c742db74b52200000000001d448b0000000000000000],
  ['knight_2_1_daughter', 'Lady Seomis', 'knight 2 1 daughter', 0x10000011, 0, 0, fac_kingdom_2, [itm_peasant_dress, itm_wimple_with_veil, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0x1003d0cc360f039, 0x3000000000002000000000112, 0x0000000007080004782a6cc4ecae4d1e00000000001eb6e30000000000000000],
  ['knight_3_1_daughter', 'Lady Chedina', 'knight 3 1 daughter', 0x10000011, 0, 0, fac_kingdom_3, [itm_nomad_robe, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xe4320f83d0e032, 0x3000000000002000000000112, 0x00000000320c30023ce23a145a8f27a300000000001ea6dc0000000000000000],
  ['knight_4_1_daughter', 'Lady Dria', 'knight 4 1 daughter', 0x10000011, 0, 0, fac_kingdom_4, [itm_peasant_dress, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xf8320d83f0d432, 0x3000000000002000000000112, 0x00000000000c000469a4d5cda4b1349c00000000001cd6600000000000000000],
  ['knight_5_1_daughter', 'Lady Aneth', 'knight 5 1 daughter', 0x10000011, 0, 0, fac_kingdom_5, [itm_lady_dress_ruby, itm_wimple_with_veil, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xc8400e83b0e834, 0x3000000000002000000000112, 0x00000001b9002002364dd8aa5475d76400000000001db8d30000000000000000],
  ['knight_1_2_daughter', 'Lady Elina', 'knight 1 1 daughter', 0x10000011, 0, 0, fac_kingdom_1, [itm_lady_dress_blue, itm_turret_hat_blue, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xd03b1003a0fc33, 0x3000000000002000000000112, 0x000000000204200629b131e90d6a8ae400000000001e28dd0000000000000000],
  ['knight_2_2_daughter', 'Lady Drina', 'knight 2 1 daughter', 0x10000011, 0, 0, fac_kingdom_2, [itm_peasant_dress, itm_wimple_with_veil, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xd4340d03b0d839, 0x3000000000002000000000112, 0x000000054008200638db99d89eccbd3500000000001ec91d0000000000000000],
  ['knight_3_2_daughter', 'Lady Ayasu', 'knight 3 1 daughter', 0x10000011, 0, 0, fac_kingdom_3, [itm_nomad_robe, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xe43b0fc370e43f, 0x3000000000002000000000112, 0x000000002a0c200348a28f2a54aa391c00000000001e46d10000000000000000],
  ['knight_4_2_daughter', 'Lady Glunde', 'knight 4 1 daughter', 0x10000011, 0, 0, fac_kingdom_4, [itm_peasant_dress, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xc83d0d43b0f032, 0x3000000000002000000000112, 0x00000000000000021564d196e2aa279400000000001dc4ed0000000000000000],
  ['knight_5_2_daughter', 'Lady Reada', 'knight 5 1 daughter', 0x10000011, 0, 0, fac_kingdom_5, [itm_lady_dress_ruby, itm_wimple_with_veil, itm_leather_boots, itm_corpse, itm_corpse], 0x4000000040000000000000000000000204040507, 0xf8340dc370e03a, 0x3000000000002000000000112, 0x000000057a0000014123dae69e8e48e200000000001e08db0000000000000000],
  # === END SNS_EXTRA_TROOPS ===
  ["comanche_ghost_raider","Comanche Ghost-Dance Warbringer","Comanche Ghost-Dance Warbringers",tf_guarantee_boots|tf_guarantee_armor|tf_guarantee_horse|tf_guarantee_ranged|tf_mounted|tf_guarantee_helmet,0,0,fac_outlaws,
   [itm_kherg_ind_boneplate_brown, itm_kherg_ind_boneplate_buckskin, itm_kherg_ind_chief_outfit, itm_kherg_ind_bandana_red, itm_kherg_ind_chieftain_hat, itm_kherg_ind_moccasins, itm_kherg_comanche_bow, itm_kherg_poison_arrows, itm_kherg_war_tomahawk, itm_kherg_comanche_warhorse, itm_kherg_apache_warhorse],str_13|agi_14|int_4|cha_4|level(17),wp_one_handed(120) | wp_two_handed(95) | wp_archery(135) | wp_throwing(115),knows_common|knows_riding_5|knows_horse_archery_4|knows_power_draw_4|knows_ironflesh_2|knows_power_strike_3,khergit_face_middle_1,khergit_face_older_2],
]


#Troop upgrade declarations

upgrade(troops,"farmer", "butcher")
upgrade(troops,"butcher", "watchman")
upgrade(troops,"townsman","watchman")
upgrade2(troops,"watchman","caravan_guard","mercenary_crossbowman")
upgrade2(troops,"caravan_guard","mercenary_swordsman","mercenary_horseman")
upgrade(troops,"mercenary_swordsman","hired_blade")
upgrade(troops,"mercenary_horseman","mercenary_cavalry")

# === K1-K5 Human Kingdom Troop Trees ===
upgrade(troops,"swadian_recruit","swadian_militia")
upgrade2(troops,"swadian_militia","swadian_footman","swadian_skirmisher")
upgrade2(troops,"swadian_footman","swadian_man_at_arms","swadian_infantry")
upgrade(troops,"swadian_infantry","swadian_sergeant")
upgrade(troops,"swadian_skirmisher","swadian_crossbowman")
upgrade(troops,"swadian_crossbowman","swadian_sharpshooter")
upgrade(troops,"swadian_man_at_arms","swadian_knight")

upgrade(troops,"vaegir_recruit","vaegir_footman")
upgrade2(troops,"vaegir_footman","vaegir_veteran","vaegir_skirmisher")
upgrade(troops,"vaegir_skirmisher","vaegir_archer")
upgrade(troops,"vaegir_archer","vaegir_marksman")
upgrade2(troops,"vaegir_veteran","vaegir_horseman","vaegir_infantry")
upgrade(troops,"vaegir_infantry","vaegir_guard")
upgrade(troops,"vaegir_horseman","vaegir_knight")

upgrade(troops,"khergit_tribesman","khergit_skirmisher")
upgrade(troops,"khergit_skirmisher","khergit_horseman")
upgrade2(troops,"khergit_horseman","khergit_lancer","khergit_horse_archer")
upgrade(troops,"khergit_horse_archer","khergit_veteran_horse_archer")

upgrade2(troops,"nord_recruit","nord_footman","nord_huntsman")
upgrade(troops,"nord_footman","nord_trained_footman")
upgrade(troops,"nord_trained_footman","nord_warrior")
upgrade(troops,"nord_warrior","nord_veteran")
upgrade(troops,"nord_veteran","nord_champion")
upgrade(troops,"nord_huntsman","nord_archer")
upgrade(troops,"nord_archer","nord_veteran_archer")

upgrade2(troops,"rhodok_tribesman","rhodok_spearman","rhodok_crossbowman")
upgrade(troops,"rhodok_spearman","rhodok_trained_spearman")
upgrade(troops,"rhodok_trained_spearman","rhodok_veteran_spearman")
upgrade(troops,"rhodok_veteran_spearman","rhodok_sergeant")
upgrade(troops,"rhodok_crossbowman","rhodok_trained_crossbowman")
upgrade(troops,"rhodok_trained_crossbowman","rhodok_veteran_crossbowman")
upgrade(troops,"rhodok_veteran_crossbowman","rhodok_sharpshooter")

# === K6 (The_Unknown / 神秘力量) 7 Authentic SolidAndShadeWB Supernatural Troop Trees ===
upgrade(troops,"undead1","undead2")
upgrade(troops,"undead2","undead3")
upgrade(troops,"undead3","abomination")

upgrade(troops,"burned1","burned2")
upgrade(troops,"burned2","burned3")
upgrade(troops,"burned3","abominationburned")

upgrade(troops,"putrid1","putrid2")
upgrade(troops,"putrid2","putrid3")
upgrade(troops,"putrid3","abominationputrid")

upgrade(troops,"preserved1","preserved2")
upgrade(troops,"preserved2","preserved3")
upgrade(troops,"preserved3","abominationpreserved")

upgrade(troops,"demon","destroyer")

upgrade(troops,"brollachan","homunculus")
upgrade(troops,"homunculus","shadowwarrior")
upgrade(troops,"shadowwarrior","royalguard")

upgrade(troops,"golem","bloodengine")

# === Outlaws, Manhunters & Sword Sisters ===
upgrade2(troops,"looter","mountain_bandit","forest_bandit")
upgrade(troops,"mountain_bandit","rhodok_tribesman")
upgrade(troops,"forest_bandit","swadian_recruit")
upgrade(troops,"steppe_bandit","comanche_ghost_raider")
upgrade(troops,"taiga_bandit","vaegir_recruit")
upgrade(troops,"sea_raider","nord_recruit")
upgrade(troops,"desert_bandit","undead1")

upgrade2(troops,"bandit","brigand","mercenary_swordsman")
upgrade(troops,"manhunter","slave_driver")
upgrade(troops,"slave_driver","slave_hunter")
upgrade(troops,"slave_hunter","slave_crusher")
upgrade(troops,"slave_crusher","slaver_chief")

upgrade(troops,"follower_woman","hunter_woman")
upgrade(troops,"hunter_woman","fighter_woman")
upgrade(troops,"fighter_woman","sword_sister")
upgrade(troops,"refugee","follower_woman")
upgrade(troops,"peasant_woman","follower_woman")
upgrade(troops,"slave_girl","follower_woman")

# === FORMATIONS AI V5 TROOPS ===
from formations_v5.bridge import merge_troops as _fv5_merge_troops
_fv5_merge_troops(troops)
