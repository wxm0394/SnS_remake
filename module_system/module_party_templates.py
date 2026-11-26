from header_common import *
from header_parties import *
from ID_troops import *
from ID_factions import *
from ID_map_icons import *

pmf_is_prisoner = 0x0001

####################################################################################################################
#  Each party template record contains the following fields:
#  1) Party-template id: used for referencing party-templates in other files.
#     The prefix pt_ is automatically added before each party-template id.
#  2) Party-template name.
#  3) Party flags. See header_parties.py for a list of available flags
#  4) Menu. ID of the menu to use when this party is met. The value 0 uses the default party encounter system.
#  5) Faction
#  6) Personality. See header_parties.py for an explanation of personality flags.
#  7) List of stacks. Each stack record is a tuple that contains the following fields:
#    7.1) Troop-id. 
#    7.2) Minimum number of troops in the stack. 
#    7.3) Maximum number of troops in the stack. 
#    7.4) Member flags(optional). Use pmf_is_prisoner to note that this member is a prisoner.
#     Note: There can be at most 6 stacks.
####################################################################################################################


party_templates = [
  ("none","none",icon_gray_knight,0,fac_commoners,merchant_personality,[]),
  ("rescued_prisoners","Rescued Prisoners",icon_gray_knight,0,fac_commoners,merchant_personality,[]),
  ("enemy","Enemy",icon_gray_knight,0,fac_undeads,merchant_personality,[]),
  ("hero_party","Hero Party",icon_gray_knight,0,fac_commoners,merchant_personality,[]),
####################################################################################################################
# Party templates before this point are hard-wired into the game and should not be changed. 
####################################################################################################################
##  ("old_garrison","Old Garrison",icon_vaegir_knight,0,fac_neutral,merchant_personality,[]),
  ("village_defenders","Village Defenders",icon_peasant,0,fac_commoners,merchant_personality,[(trp_farmer,10,20),(trp_peasant_woman,0,4)]),

  ("cattle_herd","Cattle Herd",icon_cattle|carries_goods(10),0,fac_neutral,merchant_personality,[(trp_cattle,80,120)]),

##  ("vaegir_nobleman","Vaegir Nobleman",icon_vaegir_knight|carries_goods(10)|pf_quest_party,0,fac_commoners,merchant_personality,[(trp_nobleman,1,1),(trp_vaegir_knight,2,6),(trp_vaegir_horseman,4,12)]),
##  ("swadian_nobleman","Swadian Nobleman",icon_gray_knight|carries_goods(10)|pf_quest_party,0,fac_commoners,merchant_personality,[(trp_nobleman,1,1),(trp_swadian_knight,2,6),(trp_swadian_man_at_arms,4,12)]),
# Ryan BEGIN
  ("looters","Looters",icon_axeman|carries_goods(8),0,fac_outlaws,bandit_personality,[(trp_looter,3,45)]),
# Ryan END
  ("manhunters","Manhunters",icon_gray_knight,0,fac_manhunters,soldier_personality,[(trp_manhunter,9,40)]),
##  ("peasant","Peasant",icon_peasant,0,fac_commoners,merchant_personality,[(trp_farmer,1,6),(trp_peasant_woman,0,7)]),

#  ("black_khergit_raiders","Black Khergit Raiders",icon_khergit_horseman_b|carries_goods(2),0,fac_black_khergits,bandit_personality,[(trp_black_khergit_guard,1,10),(trp_black_khergit_horseman,5,5)]),
  ("steppe_bandits","Comanche Ghost-Dance Raiders",icon_khergit|carries_goods(2),0,fac_outlaws,bandit_personality,[(trp_steppe_bandit,5,32),(trp_comanche_ghost_raider,1,6)]),
  ("taiga_bandits","Tundra Bandits",icon_axeman|carries_goods(2),0,fac_outlaws,bandit_personality,[(trp_taiga_bandit,4,58)]),
  ("desert_bandits","Desert Bandits",icon_vaegir_knight|carries_goods(2),0,fac_outlaws,bandit_personality,[(trp_desert_bandit,4,58)]),
  ("forest_bandits","Forest Bandits",icon_axeman|carries_goods(2),0,fac_forest_bandits,bandit_personality,[(trp_forest_bandit,4,52)]),
  ("mountain_bandits","Mountain Bandits",icon_axeman|carries_goods(2),0,fac_mountain_bandits,bandit_personality,[(trp_mountain_bandit,4,60)]),
  ("sea_raiders","Sea Raiders",icon_axeman|carries_goods(2),0,fac_outlaws,bandit_personality,[(trp_sea_raider,5,50)]),

  ("deserters","Deserters",icon_vaegir_knight|carries_goods(3),0,fac_deserters,bandit_personality,[]),
    
  ("merchant_caravan","Merchant Caravan",icon_gray_knight|carries_goods(20)|pf_auto_remove_in_town|pf_quest_party,0,fac_commoners,escorted_merchant_personality,[(trp_caravan_master,1,1),(trp_caravan_guard,5,25)]),
  ("troublesome_bandits","Troublesome Bandits",icon_axeman|carries_goods(9)|pf_quest_party,0,fac_outlaws,bandit_personality,[(trp_bandit,14,55)]),
  ("bandits_awaiting_ransom","Bandits Awaiting Ransom",icon_axeman|carries_goods(9)|pf_auto_remove_in_town|pf_quest_party,0,fac_neutral,bandit_personality,[(trp_bandit,24,58),(trp_kidnapped_girl,1,1,pmf_is_prisoner)]),
  ("kidnapped_girl","Kidnapped Girl",icon_woman|pf_quest_party,0,fac_neutral,merchant_personality,[(trp_kidnapped_girl,1,1)]),

  ("village_farmers","Village Farmers",icon_peasant|pf_civilian,0,fac_innocents,merchant_personality,[(trp_farmer,5,10),(trp_peasant_woman,3,8)]),

  ("spy_partners", "Unremarkable Travellers", icon_gray_knight|carries_goods(10)|pf_default_behavior|pf_quest_party,0,fac_neutral,merchant_personality,[(trp_spy_partner,1,1),(trp_caravan_guard,5,11)]),
  ("runaway_serfs","Runaway Serfs",icon_peasant|carries_goods(8)|pf_default_behavior|pf_quest_party,0,fac_neutral,merchant_personality,[(trp_farmer,6,7), (trp_peasant_woman,3,3)]),
  ("spy", "Ordinary Townsman", icon_gray_knight|carries_goods(4)|pf_default_behavior|pf_quest_party,0,fac_neutral,merchant_personality,[(trp_spy,1,1)]),
  ("sacrificed_messenger", "Sacrificed Messenger", icon_gray_knight|carries_goods(3)|pf_default_behavior|pf_quest_party,0,fac_neutral,merchant_personality,[]),
##  ("conspirator", "Conspirators", icon_gray_knight|carries_goods(8)|pf_default_behavior|pf_quest_party,0,fac_neutral,merchant_personality,[(trp_conspirator,3,4)]),
##  ("conspirator_leader", "Conspirator Leader", icon_gray_knight|carries_goods(8)|pf_default_behavior|pf_quest_party,0,fac_neutral,merchant_personality,[(trp_conspirator_leader,1,1)]),
##  ("peasant_rebels", "Peasant Rebels", icon_peasant,0,fac_peasant_rebels,bandit_personality,[(trp_peasant_rebel,33,97)]),
##  ("noble_refugees", "Noble Refugees", icon_gray_knight|carries_goods(12)|pf_quest_party,0,fac_noble_refugees,merchant_personality,[(trp_noble_refugee,3,5),(trp_noble_refugee_woman,5,7)]),

  ("forager_party","Foraging Party",icon_gray_knight|carries_goods(5)|pf_show_faction,0,fac_commoners,merchant_personality,[]),
  ("scout_party","Scouts",icon_gray_knight|carries_goods(1)|pf_show_faction,0,fac_commoners,bandit_personality,[]),
  ("patrol_party","Patrol",icon_gray_knight|carries_goods(2)|pf_show_faction,0,fac_commoners,soldier_personality,[]),
#  ("war_party", "War Party",icon_gray_knight|carries_goods(3),0,fac_commoners,soldier_personality,[]),
  ("messenger_party","Messenger",icon_gray_knight|pf_show_faction,0,fac_commoners,merchant_personality,[]),
  ("raider_party","Raiders",icon_gray_knight|carries_goods(16)|pf_quest_party,0,fac_commoners,bandit_personality,[]),
  ("raider_captives","Raider Captives",0,0,fac_commoners,0,[(trp_peasant_woman,6,30,pmf_is_prisoner)]),
  ("kingdom_caravan_party","Caravan",icon_mule|carries_goods(25)|pf_show_faction,0,fac_commoners,merchant_personality,[(trp_caravan_master,1,1),(trp_caravan_guard,12,40)]),
  ("prisoner_train_party","Prisoner Train",icon_gray_knight|carries_goods(5)|pf_show_faction,0,fac_commoners,merchant_personality,[]),
  ("default_prisoners","Default Prisoners",0,0,fac_commoners,0,[(trp_bandit,5,10,pmf_is_prisoner)]),

  ("routed_warriors","Routed Enemies",icon_vaegir_knight,0,fac_commoners,soldier_personality,[]),


# Caravans
  ("center_reinforcements","Reinforcements",icon_axeman|carries_goods(16),0,fac_commoners,soldier_personality,[(trp_townsman,5,30),(trp_watchman,4,20)]),  

  ("kingdom_hero_party","War Party",icon_flagbearer_a|pf_show_faction|pf_default_behavior,0,fac_commoners,soldier_personality,[]),
  
# Reinforcements
  # each faction includes three party templates. One is less-modernised, one is med-modernised and one is high-modernised
  # less-modernised templates are generally includes 7-14 troops in total, 
  # med-modernised templates are generally includes 5-10 troops in total, 
  # high-modernised templates are generally includes 3-5 troops in total

  ("kingdom_1_reinforcements_a", "{!}kingdom_1_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_swadian_recruit,5,10),(trp_swadian_militia,2,4)]),
  ("kingdom_1_reinforcements_b", "{!}kingdom_1_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_swadian_footman,3,6),(trp_swadian_skirmisher,2,4)]),
  ("kingdom_1_reinforcements_c", "{!}kingdom_1_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_swadian_man_at_arms,2,4),(trp_swadian_crossbowman,1,2)]), #Swadians are a bit less-powered thats why they have a bit more troops in their modernised party template (3-6, others 3-5)

  ("kingdom_2_reinforcements_a", "{!}kingdom_2_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_vaegir_recruit,5,10),(trp_vaegir_footman,2,4)]),
  ("kingdom_2_reinforcements_b", "{!}kingdom_2_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_vaegir_veteran,2,4),(trp_vaegir_skirmisher,2,4),(trp_vaegir_footman,1,2)]),
  ("kingdom_2_reinforcements_c", "{!}kingdom_2_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_vaegir_horseman,2,3),(trp_vaegir_infantry,1,2)]),

  ("kingdom_3_reinforcements_a", "{!}kingdom_3_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_khergit_tribesman,3,5),(trp_khergit_skirmisher,4,9)]), #Khergits are a bit less-powered thats why they have a bit more 2nd upgraded(trp_khergit_skirmisher) than non-upgraded one(trp_khergit_tribesman).
  ("kingdom_3_reinforcements_b", "{!}kingdom_3_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_khergit_horseman,2,4),(trp_khergit_horse_archer,2,4),(trp_khergit_skirmisher,1,2)]),
  ("kingdom_3_reinforcements_c", "{!}kingdom_3_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_khergit_horseman,2,4),(trp_khergit_veteran_horse_archer,2,3)]), #Khergits are a bit less-powered thats why they have a bit more troops in their modernised party template (4-7, others 3-5)

  ("kingdom_4_reinforcements_a", "{!}kingdom_4_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_nord_footman,5,10),(trp_nord_recruit,2,4)]),
  ("kingdom_4_reinforcements_b", "{!}kingdom_4_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_nord_huntsman,2,5),(trp_nord_archer,2,3),(trp_nord_footman,1,2)]),
  ("kingdom_4_reinforcements_c", "{!}kingdom_4_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_nord_warrior,3,5)]),

  ("kingdom_5_reinforcements_a", "{!}kingdom_5_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_rhodok_tribesman,5,10),(trp_rhodok_spearman,2,4)]),
  ("kingdom_5_reinforcements_b", "{!}kingdom_5_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_rhodok_crossbowman,3,6),(trp_rhodok_trained_crossbowman,2,4)]),
  ("kingdom_5_reinforcements_c", "{!}kingdom_5_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_rhodok_veteran_spearman,2,3),(trp_rhodok_veteran_crossbowman,1,2)]), 

      ("kingdom_6_reinforcements_a", "{!}kingdom_6_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_filth,12,24),(trp_undead1,6,12),(trp_burned1,4,8),(trp_putrid1,4,8),(trp_preserved1,4,8)]),
      ("kingdom_6_reinforcements_b", "{!}kingdom_6_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_abomination,4,8),(trp_abominationburned,4,8),(trp_abominationputrid,4,8),(trp_abominationpreserved,4,8),(trp_brollachan,3,6),(trp_golem,3,6)]),
      ("kingdom_6_reinforcements_c", "{!}kingdom_6_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_keres,3,6),(trp_destroyer,3,6),(trp_shadowwarrior,3,6),(trp_royalguard,2,5),(trp_irongolem,2,4),(trp_sludgeengine,2,4)]),

##  ("kingdom_1_reinforcements_a", "kingdom_1_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_swadian_footman,3,7),(trp_swadian_skirmisher,5,10),(trp_swadian_militia,11,26)]),
##  ("kingdom_1_reinforcements_b", "kingdom_1_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_swadian_man_at_arms,5,10),(trp_swadian_infantry,5,10),(trp_swadian_crossbowman,3,8)]),
##  ("kingdom_1_reinforcements_c", "kingdom_1_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_swadian_knight,2,6),(trp_swadian_sergeant,2,5),(trp_swadian_sharpshooter,2,5)]),
##
##  ("kingdom_2_reinforcements_a", "kingdom_2_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_vaegir_veteran,3,7),(trp_vaegir_skirmisher,5,10),(trp_vaegir_footman,11,26)]),
##  ("kingdom_2_reinforcements_b", "kingdom_2_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_vaegir_horseman,4,9),(trp_vaegir_infantry,5,10),(trp_vaegir_archer,3,8)]),
##  ("kingdom_2_reinforcements_c", "kingdom_2_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_vaegir_knight,3,7),(trp_vaegir_guard,2,5),(trp_vaegir_marksman,2,5)]),
##
##  ("kingdom_3_reinforcements_a", "kingdom_3_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_khergit_horseman,3,7),(trp_khergit_skirmisher,5,10),(trp_khergit_tribesman,11,26)]),
##  ("kingdom_3_reinforcements_b", "kingdom_3_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_khergit_veteran_horse_archer,4,9),(trp_khergit_horse_archer,5,10),(trp_khergit_horseman,3,8)]),
##  ("kingdom_3_reinforcements_c", "kingdom_3_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_khergit_lancer,3,7),(trp_khergit_veteran_horse_archer,2,5),(trp_khergit_horse_archer,2,5)]),
##
##  ("kingdom_4_reinforcements_a", "kingdom_4_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_nord_trained_footman,3,7),(trp_nord_footman,5,10),(trp_nord_recruit,11,26)]),
##  ("kingdom_4_reinforcements_b", "kingdom_4_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_nord_veteran,4,9),(trp_nord_warrior,5,10),(trp_nord_footman,3,8)]),
##  ("kingdom_4_reinforcements_c", "kingdom_4_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_nord_champion,1,3),(trp_nord_veteran,2,5),(trp_nord_warrior,2,5)]),
##
##  ("kingdom_5_reinforcements_a", "kingdom_5_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_rhodok_spearman,3,7),(trp_rhodok_crossbowman,5,10),(trp_rhodok_tribesman,11,26)]),
##  ("kingdom_5_reinforcements_b", "kingdom_5_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_rhodok_trained_spearman,4,9),(trp_rhodok_spearman,5,10),(trp_rhodok_crossbowman,3,8)]),
##  ("kingdom_5_reinforcements_c", "kingdom_5_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_rhodok_sergeant,3,7),(trp_rhodok_veteran_spearman,2,5),(trp_rhodok_veteran_crossbowman,2,5)]),



  ("steppe_bandit_lair" ,"Comanche Ghost-Dance Camp",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_steppe_bandit,12,34),(trp_comanche_ghost_raider,3,10)]),
  ("taiga_bandit_lair","Tundra Bandit Lair",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_taiga_bandit,15,58)]),
  ("desert_bandit_lair" ,"Desert Bandit Lair",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_desert_bandit,15,58)]),
  ("forest_bandit_lair" ,"Forest Bandit Camp",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_forest_bandit,15,58)]),
  ("mountain_bandit_lair" ,"Mountain Bandit Hideout",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_mountain_bandit,15,58)]),
  ("sea_raider_lair","Sea Raider Landing",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_sea_raider,15,50)]),
  ("looter_lair","Kidnappers' Hideout",icon_bandit_lair|carries_goods(2)|pf_is_static|pf_hide_defenders,0,fac_neutral,bandit_personality,[(trp_looter,15,25)]),
  
  ("bandit_lair_templates_end","{!}bandit_lair_templates_end",icon_axeman|carries_goods(2)|pf_is_static,0,fac_outlaws,bandit_personality,[(trp_sea_raider,15,50)]),

  ("leaded_looters","Band of robbers",icon_axeman|carries_goods(8)|pf_quest_party,0,fac_neutral,bandit_personality,[(trp_looter_leader,1,1),(trp_looter,3,3)]),

  # === BEGIN SNS PARTY TEMPLATES ===
  ("men", "Man", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("women", "Woman", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("muggers", "Mugger", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("servants", "Servant", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("traveling", "Traveler", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("guards", "Guard", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("children", "Child", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("elderly", "Elder", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("peasants", "Peasant", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("campers", "Camper", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("hermits", "Hermit", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 1)]),
  ("murderers", "Murderer", icon_peasant|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 1)]),
  ("rabbits", "Rabbit", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 4)]),
  ("wildboars", "Wild Boar", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 4)]),
  ("coyotes", "Coyote", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("quail", "Quail", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 4)]),
  ("deer", "Deer", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 6)]),
  ("bears", "Bear", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("mountaingoats", "Mountain Goat", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 6)]),
  ("lynxes", "Lynx", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("yeti", "Yeti", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 1)]),
  ("antelope", "Antelope", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 6)]),
  ("buffaloes", "Buffalo", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 6)]),
  ("wolves", "Wolf", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 4)]),
  ("warthogs", "Warthog", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 4)]),
  ("hippopotami", "Hippopotamus", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 3)]),
  ("elephants", "Elephant", icon_cattle|0xa000000000000, 0, fac_neutral, 7, [(trp_prey, 1, 2)]),
  ("slayers", "Slayers", icon_axeman, 0, fac_manhunters, 137, [(trp_slayer, 18, 80)]),
  ("alchemists", "Alchemists", icon_axeman, 0, fac_manhunters, 137, [(trp_alchemist, 18, 80)]),
  ("riverstyxpirates", "River Styx Pirates", icon_axeman|0x2000000000000, 0, fac_outlaws, 312, [(trp_styxpirate, 5, 50)]),
  ("acolytes", "Acolytes", icon_axeman|0x5000000000000, 0, fac_outlaws, 312, [(trp_acolyteleader, 2, 6), (trp_patchwork, 6, 30)]),
  ("highacolytes", "Experienced Acolytes", icon_axeman|0xa000000000000, 0, fac_outlaws, 312, [(trp_acolyteleader, 4, 12), (trp_undead1, 6, 30), (trp_patchwork, 6, 30)]),
  ("necromancers", "Necromancers", icon_gray_knight|0xa000000000000, 0, fac_outlaws, 312, [(trp_necromancerleader, 1, 3), (trp_acolyteleader, 1, 6), (trp_undead1, 3, 30), (trp_undead2, 2, 20), (trp_undead3, 1, 10), (trp_abomination, 1, 3)]),
  ("highnecromancers", "Fell Necromancers", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_necromancerleader, 2, 6), (trp_acolyteleader, 2, 12), (trp_burned1, 6, 60), (trp_putrid2, 4, 40), (trp_preserved3, 2, 20), (trp_abomination, 2, 6)]),
  ("fleshburners", "Fleshburners", icon_gray_knight|0xa000000000000, 0, fac_outlaws, 312, [(trp_fleshburnerleader, 1, 3), (trp_acolyteleader, 1, 6), (trp_burned1, 3, 30), (trp_burned2, 2, 20), (trp_burned3, 1, 10), (trp_abominationburned, 1, 3)]),
  ("highfleshburners", "Shrieking Fleshburners", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_fleshburnerleader, 2, 6), (trp_acolyteleader, 2, 12), (trp_burned1, 6, 60), (trp_burned2, 4, 40), (trp_burned3, 2, 20), (trp_demon, 2, 6)]),
  ("plaguedoctors", "Plaguedoctors", icon_gray_knight|0xa000000000000, 0, fac_outlaws, 312, [(trp_plaguedoctorleader, 1, 3), (trp_acolyteleader, 1, 6), (trp_putrid1, 3, 30), (trp_putrid2, 2, 20), (trp_putrid3, 1, 10), (trp_abominationputrid, 1, 3)]),
  ("highplaguedoctors", "Infected Plaguedoctors", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_plaguedoctorleader, 2, 6), (trp_acolyteleader, 2, 12), (trp_putrid1, 6, 60), (trp_putrid2, 4, 40), (trp_putrid3, 2, 20), (trp_golem, 2, 6)]),
  ("bloodpreservers", "Bloodpreservers", icon_gray_knight|0xa000000000000, 0, fac_outlaws, 312, [(trp_bloodpreserverleader, 1, 3), (trp_acolyteleader, 1, 6), (trp_preserved1, 3, 30), (trp_preserved2, 2, 20), (trp_preserved3, 1, 10), (trp_abominationpreserved, 1, 3)]),
  ("highbloodpreservers", "Prolific Bloodpreservers", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_bloodpreserverleader, 2, 6), (trp_acolyteleader, 2, 12), (trp_preserved1, 6, 60), (trp_preserved2, 4, 40), (trp_preserved3, 2, 20), (trp_homunculus, 2, 6)]),
  ("scavengers", "Scavengers", icon_gray_knight|0xa000000000000, 0, fac_outlaws, 312, [(trp_scavengerleader, 2, 6), (trp_acolyteleader, 2, 6), (trp_patchwork, 6, 60)]),
  ("highscavengers", "Grim Scavengers", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_scavengerleader, 4, 12), (trp_filth, 4, 12), (trp_patchwork, 12, 120)]),
  ("hellraisers", "Hellraisers", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_hellraiserleader, 1, 3), (trp_demon, 3, 30), (trp_undead1, 5, 55), (trp_undead2, 3, 25), (trp_undead3, 3, 25), (trp_destroyer, 1, 6)]),
  ("highhellraisers", "Infernal Hellraisers", icon_gray_knight|0x14000000000000, 0, fac_outlaws, 312, [(trp_hellraiserleader, 2, 6), (trp_keres, 6, 60), (trp_burned1, 5, 35), (trp_burned2, 3, 25), (trp_burned3, 3, 25), (trp_hellworm, 2, 13)]),
  ("apocalypsehellraisers", "Apocalypse Hellraisers", icon_gray_knight|0x19000000000000, 0, fac_outlaws, 312, [(trp_hellraiserleader, 3, 9), (trp_hellworm, 9, 90), (trp_demon, 5, 15), (trp_keres, 3, 25), (trp_destroyer, 3, 25), (trp_abominationburned, 3, 20)]),
  ("shadowlords", "Shadowlords", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_shadowlordleader, 1, 3), (trp_homunculus, 2, 20), (trp_undead1, 6, 65), (trp_undead2, 3, 25), (trp_undead3, 3, 25), (trp_shadowwarrior, 1, 6)]),
  ("highshadowlords", "Royal Shadowlords", icon_gray_knight|0x14000000000000, 0, fac_outlaws, 312, [(trp_shadowlordleader, 2, 6), (trp_brollachan, 4, 40), (trp_preserved1, 6, 55), (trp_preserved2, 3, 25), (trp_preserved3, 3, 25), (trp_royalguard, 2, 13)]),
  ("darkestshadowlords", "Darkest Shadowlords", icon_gray_knight|0x19000000000000, 0, fac_outlaws, 312, [(trp_shadowlordleader, 3, 9), (trp_royalguard, 6, 60), (trp_homunculus, 6, 45), (trp_brollachan, 3, 25), (trp_shadowwarrior, 3, 25), (trp_abominationpreserved, 3, 20)]),
  ("artificers", "Artificers", icon_gray_knight|0xf000000000000, 0, fac_outlaws, 312, [(trp_artificerleader, 1, 3), (trp_golem, 1, 10), (trp_undead1, 7, 75), (trp_undead2, 3, 25), (trp_undead3, 3, 25), (trp_bloodengine, 1, 6)]),
  ("highartificers", "High Artificers", icon_gray_knight|0x14000000000000, 0, fac_outlaws, 312, [(trp_artificerleader, 2, 6), (trp_irongolem, 2, 20), (trp_putrid1, 7, 75), (trp_putrid2, 3, 25), (trp_putrid3, 3, 25), (trp_goldgolem, 2, 13)]),
  ("juggernautartificers", "Juggernaut Artificers", icon_gray_knight|0x19000000000000, 0, fac_outlaws, 312, [(trp_artificerleader, 3, 9), (trp_goldgolem, 3, 30), (trp_golem, 7, 75), (trp_bloodengine, 3, 25), (trp_irongolem, 3, 25), (trp_abominationputrid, 3, 20)]),
  ("vampires", "Vampires", icon_axeman|0x14000000000000, 0, fac_outlaws, 312, [(trp_vampire, 5, 36), (trp_acolyteleader, 5, 36)]),
  ("werewolves", "Werewolves", icon_axeman|0x14000000000000, 0, fac_outlaws, 312, [(trp_werewolf, 5, 35), (trp_acolyteleader, 5, 35)]),
  ("hell", "Hades", icon_gray_knight|0x19000000000000, 0, fac_outlaws, 312, [(trp_hades, 1, 1), (trp_goldgolem, 499, 499)]),
  ("kraken", "The Kraken", icon_gray_knight, 0, fac_outlaws, 312, [(trp_kraken, 1, 1)]),
  ("respite", "Respite", icon_axeman, 0, fac_outlaws, 312, [(trp_respite, 1, 1)]),
  ("nepenthe", "Nepenthe", icon_axeman, 0, fac_outlaws, 312, [(trp_nepenthe, 1, 1)]),
  ("casanova", "Casanova", icon_axeman, 0, fac_outlaws, 312, [(trp_casanova, 1, 1)]),
  ("harlot", "Harlot", icon_axeman, 0, fac_outlaws, 312, [(trp_harlot, 1, 1)]),
  ("nemesis", "Nemesis", icon_gray_knight|0xa000000000000, 0, fac_outlaws, 312, [(trp_nemesis1g, 1, 1)]),
  ("kingdom_6_reinforcements_d", "kingdom 6 reinforcements d", icon_player, 0, fac_commoners, 0, [(trp_irongolembleak, 60, 130)]),
  ("kingdom_6_reinforcements_e", "kingdom 6 reinforcements e", icon_player, 0, fac_commoners, 0, [(trp_irongolembleak, 60, 105)]),
  ("kingdom_6_reinforcements_f", "kingdom 6 reinforcements f", icon_player, 0, fac_commoners, 0, [(trp_irongolembleak, 24, 48)]),
  # === END SNS PARTY TEMPLATES ===
]
