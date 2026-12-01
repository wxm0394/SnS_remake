# -*- coding: utf-8 -*-
"""
Solid & Shade — Modular Scripts Assembly Facade (`sns_scripts.py`)
==================================================================
Assembles all 18 Solid & Shade campaign/occult/economy/military scripts from:
  - core.initialization
  - systems.occult.necromancy.scripts
  - systems.economy.goods
  - systems.economy.trade
  - systems.economy.production
  - systems.military.k1_inquisition
  - systems.military.k6_veil
in their exact canonical Warband ID_scripts.py compilation order.
"""
from core.initialization import CORE_INITIALIZATION_SCRIPT_BY_NAME
from systems.occult.necromancy.scripts import NECROMANCY_SCRIPT_BY_NAME
from systems.economy.goods import ECONOMY_GOODS_SCRIPT_BY_NAME
from systems.economy.trade import ECONOMY_TRADE_SCRIPT_BY_NAME
from systems.economy.production import ECONOMY_PRODUCTION_SCRIPT_BY_NAME
from systems.military.k1_inquisition import K1_SCRIPT_BY_NAME
from systems.military.k6_veil import K6_SCRIPT_BY_NAME

CANONICAL_SNS_SCRIPT_ORDER = ['sns_game_start_init_groups',
 'sns_game_start_hook',
 'create_fac_6_hero_party',
 'get_random_quest',
 'cf_get_random_kingdom_hero_as_lover',
 'update_tavern_travelers',
 'update_tavern_minstels',
 'start_kingdom_counsel_conversation',
 'sns_game_get_skill_modifier_for_troop',
 'sns_game_get_item_extra_text',
 'sns_game_get_date_text',
 'sns_initialize_npcs',
 'sns_spawn_bandits',
 'sns_party_calculate_loot',
 'sns_update_booksellers',
 'sns_set_items_for_tournament_town_19',
 'sns_center_set_walker_override',
 'sns_game_event_party_encounter']

_COMBINED_MODULAR_SCRIPTS = {}
for _d in (
    CORE_INITIALIZATION_SCRIPT_BY_NAME,
    NECROMANCY_SCRIPT_BY_NAME,
    ECONOMY_GOODS_SCRIPT_BY_NAME,
    ECONOMY_TRADE_SCRIPT_BY_NAME,
    ECONOMY_PRODUCTION_SCRIPT_BY_NAME,
    K1_SCRIPT_BY_NAME,
    K6_SCRIPT_BY_NAME,
):
    _COMBINED_MODULAR_SCRIPTS.update(_d)

sns_scripts = [_COMBINED_MODULAR_SCRIPTS[_name] for _name in CANONICAL_SNS_SCRIPT_ORDER]
