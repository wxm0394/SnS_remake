# Formations AI v5 by Motomataru
# rel. 02/12/2016

#AI variables (VC shieldwall-tuned parameters)
AI_long_range	= 8000	#VC shieldwall/firearm engagement range (80m)
AI_firing_distance	= AI_long_range // 2
AI_for_kingdoms_only	= 1
Percentage_Cav_For_New_Dest	= 40
Hold_Point	= 100	#archer hold if outnumbered
Advance_More_Point	= 100 - Hold_Point * 100 // (Hold_Point + 100)	#advance 'cause expect other side is holding
AI_Max_Reinforcements	= 1000000	#VC unlimited reinforcement stages in battle (Far_Away)
AI_Replace_Dead_Player	= 1
AI_Poor_Troop_Level	= 24	#VC discipline threshold (average troop level under which a division may break formation)

#positions used in a script, named for convenience
Nearest_Enemy_Troop_Pos	= 48	#pos48	used only by infantry AI
Nearest_Enemy_Battlegroup_Pos	= 50	#pos50	used only by ranged AI
Nearest_Threat_Pos	= Nearest_Enemy_Troop_Pos	#used only by cavalry AI
Nearest_Target_Pos	= Nearest_Enemy_Battlegroup_Pos	#used only by cavalry AI
Infantry_Pos	= 51	#pos51
Archers_Pos	= 53	#pos53
Cavalry_Pos	= 54	#pos54
Team_Starting_Point	= 55	#pos55

#positions used through battle
Team0_Cavalry_Destination	= 56	#pos56
Team1_Cavalry_Destination	= 57	#pos57
Team2_Cavalry_Destination	= 58	#pos58
Team3_Cavalry_Destination	= 59	#pos59

# SnS_remake Firearm-Era Infantry Tactical Doctrine Constants (cm)
AI_wide_advance_distance        = 6000  # >60m: wide-spacing fast advance (+2 spacing) to cross gunfire quickly
AI_wide_advance_extra_spacing   = 2     # +2 spacing tiers (+100cm) for long-range advance & skirmish
AI_infantry_unlock_charge_dist  = 1800  # <18m: unconditional formation unlock + mordr_charge for melee brawl
AI_firearm_unlock_charge_dist   = 2000  # <20m: K1 Academy / K3 Western unlock ranks & counter-charge in melee
AI_firearm_volley_max_dist      = 7500  # 20m..75m: K1 Academy / K3 Western halt in wide ranks & volley fire
AI_whaler_harpoon_fire_dist     = 3500  # <=35m: K4 Whalers release hold-fire for heavy harpoon volley burst
