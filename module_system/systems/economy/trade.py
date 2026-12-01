# -*- coding: utf-8 -*-
"""
SnS_remake Economy Subsystem — Trade, Booksellers, Tavern Travelers & Loot
==========================================================================
Houses update_tavern_travelers, update_tavern_minstels, sns_party_calculate_loot,
and sns_update_booksellers.
"""

ECONOMY_TRADE_SCRIPTS = [('update_tavern_travelers',
  [(6, ':town_no', 'p_town_1', 'p_castle_1'),
   (501, ':town_no', 96, 0),
   3,
   (6, ':troop_no', 'trp_tavern_traveler_1', 'trp_tavern_bookseller_1'),
   (2136, ':town_no', 'p_town_1', 'p_town_19'),
   (501, ':town_no', 96, ':troop_no'),
   (2133, ':end_cond', 15),
   (6, ':unused', 0, ':end_cond'),
   (2136, ':info_faction', 14, 21),
   (542, ':info_faction', 21, 0),
   (2147483679, ':info_faction', '$players_kingdom'),
   (2147483679, ':info_faction', 14),
   (501, ':town_no', 97, ':info_faction'),
   (2133, ':end_cond', 0),
   3,
   3]),
 ('update_tavern_minstels',
  [(6, ':town_no', 'p_town_1', 'p_castle_1'),
   (501, ':town_no', 99, 0),
   3,
   (6, ':troop_no', 'trp_tavern_minstrel_1', 'trp_npc1'),
   (2136, ':town_no', 'p_town_1', 'p_town_19'),
   (501, ':town_no', 99, ':troop_no'),
   3]),
 ('sns_party_calculate_loot',
  [4,
   (540, 'trp_temp_troop', 216, 2),
   (1530, 'trp_temp_troop', 'itm_khanfist', 0),
   (500, 'trp_temp_troop', 216, 1),
   3,
   4,
   (540, 'trp_temp_troop', 217, 2),
   (1530, 'trp_temp_troop', 'itm_hadesrobe', 0),
   (500, 'trp_temp_troop', 217, 1),
   3,
   4,
   (540, 'trp_temp_troop', 218, 2),
   (1530, 'trp_temp_troop', 'itm_book_infinitystone', 0),
   (500, 'trp_temp_troop', 218, 1),
   3,
   4,
   (540, 'trp_temp_troop', 219, 2),
   (1530, 'trp_temp_troop', 'itm_mummydagger', 0),
   (500, 'trp_temp_troop', 219, 1),
   3]),
 ('sns_update_booksellers',
  [(2136, ':town_no', 'p_town_1', 'p_town_19'),
   (501, ':town_no', 98, 'trp_alchemist'),
   4,
   (2147483679, '$Mopsus', 1),
   (2136, ':town_no', 'p_town_1', 'p_town_19'),
   (501, ':town_no', 98, 'trp_tarot_reader_1'),
   3])]

ECONOMY_TRADE_SCRIPT_BY_NAME = {s[0]: s for s in ECONOMY_TRADE_SCRIPTS}
ECONOMY_TRADE_SCRIPT_NAMES = tuple(ECONOMY_TRADE_SCRIPT_BY_NAME.keys())

def get_scripts() -> list:
    return list(ECONOMY_TRADE_SCRIPTS)
