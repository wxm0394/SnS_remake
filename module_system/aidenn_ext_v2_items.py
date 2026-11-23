# -*- coding: utf-8 -*-
# Curated external armors for v2 Global 0-Duplication Overhaul
# Packed cleanly in Resource/aidenn_ext_v2_mat.brf & aidenn_ext_v2_geo.brf
from header_items import *
from header_operations import *
from header_triggers import *
from ID_factions import *

imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly
imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened

AIDENN_EXT_V2_ITEMS = [
  # === Mundus Igne et Gladio: 16th-c Black Reiter / German Doppelsoldner / Inquisition Half-Plate ===
  ["ext_mundus_breastplate_black", "[EXT/MERC] Blackened Reiter Breastplate & Doublet",
   [("ext_v2_breastplate_on_black", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2850,
   weight(15.5)|abundance(65)|difficulty(8)|body_armor(46)|leg_armor(18), imodbits_armor],

  ["ext_mundus_gothic_black_plate", "[EXT/MERC] Blackened Gothic Cuirassier Full Plate",
   [("ext_v2_gothic_armor_France", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 5600,
   weight(23.0)|abundance(40)|difficulty(10)|body_armor(58)|leg_armor(26), imodbits_armor],

  ["ext_mundus_bnw_armour_hr", "[EXT/MERC] Imperial Doppelsoldner Blackened Half-Plate",
   [("ext_v2_bnw_armour_hr", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3900,
   weight(18.0)|abundance(50)|difficulty(9)|body_armor(50)|leg_armor(22), imodbits_armor],

  ["ext_mundus_acb1_body", "[EXT/K1] Nitre-Sanctum Munitions Heavy Half-Plate",
   [("ext_v2_acb1_body", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3600,
   weight(19.0)|abundance(55)|difficulty(8)|body_armor(48)|leg_armor(22), imodbits_armor],

  ["ext_mundus_breastplate_empire", "[EXT/BANDIT] Dark-Steel Brigandine Breastplate",
   [("ext_v2_breastplate_on_empire", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2100,
   weight(14.0)|abundance(60)|difficulty(7)|body_armor(42)|leg_armor(16), imodbits_armor],

  ["ext_mundus_bnw_armour_spa", "[EXT/K1] Castilian Inquisitor Ceremonial Half-Plate",
   [("ext_v2_bnw_armour_spa", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4800,
   weight(20.0)|abundance(30)|difficulty(10)|body_armor(56)|leg_armor(24), imodbits_armor],

  ["ext_mundus_bnw_armour_mil", "[EXT/K1] Lombard Cathedral Templar Half-Plate",
   [("ext_v2_bnw_armour_mil", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4800,
   weight(20.0)|abundance(30)|difficulty(10)|body_armor(56)|leg_armor(24), imodbits_armor],

  # === Between Empires: Imperial Russian Greatcoats / Cossack Cherkeska / Austrian Greatcoats ===
  ["ext_be_ria_infantry2", "[EXT/K2] Siberian Deserter Field Uniform",
   [("ext_v2_ria_infantry2", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 820,
   weight(7.0)|abundance(80)|difficulty(0)|body_armor(24)|leg_armor(10), imodbits_cloth],

  ["ext_be_ria_infantry5", "[EXT/K2] Siberian Winter Greatcoat & Pack",
   [("ext_v2_ria_infantry5", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 740,
   weight(8.0)|abundance(85)|difficulty(0)|body_armor(20)|leg_armor(10), imodbits_cloth],

  ["ext_be_ria_infantry8", "[EXT/K2] Carpathian Heavy Winter Shinel",
   [("ext_v2_ria_infantry8", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3200,
   weight(14.0)|abundance(40)|difficulty(7)|body_armor(48)|leg_armor(20), imodbits_armor],

  ["ext_be_ria_infantry14", "[EXT/K2] Crimson-Braided Citadel Warden Uniform",
   [("ext_v2_ria_infantry14", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1650,
   weight(9.5)|abundance(60)|difficulty(7)|body_armor(34)|leg_armor(16), imodbits_armor],

  ["ext_be_ria_infantry17", "[EXT/K2] Gold-Braided Guards Officer Uniform",
   [("ext_v2_ria_infantry17", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2600,
   weight(11.0)|abundance(40)|difficulty(7)|body_armor(42)|leg_armor(18), imodbits_armor],

  ["ext_be_ria_cavalry1", "[EXT/K2] Imperial Dragoon Armored Tunic",
   [("ext_v2_ria_cavalry1", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2850,
   weight(12.0)|abundance(40)|difficulty(7)|body_armor(44)|leg_armor(18), imodbits_armor],

  ["ext_be_ria_cavalry3", "[EXT/K2] Silver-Gazyri Cossack Dragoon Cherkeska",
   [("ext_v2_ria_cavalry3", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1850,
   weight(9.0)|abundance(60)|difficulty(6)|body_armor(34)|leg_armor(16), imodbits_armor],

  ["ext_be_ria_cavalry4", "[EXT/K2] Tsarist Cavalry General Tunic",
   [("ext_v2_ria_cavalry4", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4200,
   weight(14.5)|abundance(30)|difficulty(8)|body_armor(52)|leg_armor(22), imodbits_armor],

  ["ext_be_ria_leader1", "[EXT/K2] Grand Duke Field Marshal Uniform",
   [("ext_v2_ria_leader1", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 5800,
   weight(16.0)|abundance(20)|difficulty(8)|body_armor(58)|leg_armor(26), imodbits_armor],

  ["ext_be_lou_infantry3", "[EXT/CIV] Night-Watchman Slate Greatcoat",
   [("ext_v2_lou_infantry3", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 950,
   weight(7.5)|abundance(80)|difficulty(0)|body_armor(26)|leg_armor(12), imodbits_cloth],

  ["ext_be_lou_infantry10", "[EXT/BANDIT] Weathered Pit-Raider Brown Greatcoat",
   [("ext_v2_lou_infantry10", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 880,
   weight(7.0)|abundance(80)|difficulty(0)|body_armor(24)|leg_armor(10), imodbits_cloth],

  # === Between Empires: Victorian Civilians & Dresses (Native Walker / Manhunter / Elder Replacement) ===
  ["ext_be_clothes_urban_male4", "[EXT/CIV] Victorian Sackman Dark Wool Coat",
   [("ext_v2_clothes_urban_male4", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 520,
   weight(4.5)|abundance(90)|difficulty(0)|body_armor(20)|leg_armor(10), imodbits_cloth],

  ["ext_be_clothes_urban_male5", "[EXT/CIV] Aidenn Burgher Three-Piece Suit A",
   [("ext_v2_clothes_urban_male5", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 320,
   weight(3.0)|abundance(100)|difficulty(0)|body_armor(12)|leg_armor(6), imodbits_cloth],

  ["ext_be_clothes_urban_male6", "[EXT/CIV] Aidenn Burgher Three-Piece Suit B",
   [("ext_v2_clothes_urban_male6", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 320,
   weight(3.0)|abundance(100)|difficulty(0)|body_armor(12)|leg_armor(6), imodbits_cloth],

  ["ext_be_clothes_urban_male7", "[EXT/CIV] Aidenn Burgher Three-Piece Suit C",
   [("ext_v2_clothes_urban_male7", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 340,
   weight(3.0)|abundance(100)|difficulty(0)|body_armor(12)|leg_armor(6), imodbits_cloth],

  ["ext_be_clothes_urban_male8", "[EXT/CIV] Aidenn Burgher Three-Piece Suit D",
   [("ext_v2_clothes_urban_male8", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 340,
   weight(3.0)|abundance(100)|difficulty(0)|body_armor(12)|leg_armor(6), imodbits_cloth],

  ["ext_be_clothes_rural_male1", "[EXT/CIV] Aidenn Villager Work Shirt A",
   [("ext_v2_clothes_rural_male1", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 180,
   weight(2.2)|abundance(100)|difficulty(0)|body_armor(10)|leg_armor(5), imodbits_cloth],

  ["ext_be_clothes_rural_male2", "[EXT/CIV] Aidenn Villager Work Shirt B",
   [("ext_v2_clothes_rural_male2", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 180,
   weight(2.2)|abundance(100)|difficulty(0)|body_armor(10)|leg_armor(5), imodbits_cloth],

  ["ext_be_urban_dress3", "[EXT/CIV] Aidenn Townswoman Grey Gown",
   [("ext_v2_urban_dress3", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 260,
   weight(2.5)|abundance(100)|difficulty(0)|body_armor(10)|leg_armor(5), imodbits_cloth],

  ["ext_be_urban_dress4", "[EXT/CIV] Aidenn Townswoman Moss Gown",
   [("ext_v2_urban_dress4", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 260,
   weight(2.5)|abundance(100)|difficulty(0)|body_armor(10)|leg_armor(5), imodbits_cloth],

  ["ext_be_rural_dress1", "[EXT/CIV] Aidenn Village Woman Apron Dress A",
   [("ext_v2_rural_dress1", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 150,
   weight(2.0)|abundance(100)|difficulty(0)|body_armor(8)|leg_armor(4), imodbits_cloth],

  ["ext_be_rural_dress2", "[EXT/CIV] Aidenn Village Woman Apron Dress B",
   [("ext_v2_rural_dress2", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 150,
   weight(2.0)|abundance(100)|difficulty(0)|body_armor(8)|leg_armor(4), imodbits_cloth],
]
