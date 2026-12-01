# -*- coding: utf-8 -*-
"""
K5 Miskatonic & Arkham Galvanic Academy — Staggered Volley Fire Discipline
==========================================================================
Houses sns_tactics_6_staggered_volley_tick.
"""

K5_SCRIPT_NAMES = ("trench_shotgun_cone_blast",)
K5_TROOP_IDS = (
    "trp_rhodok_tribesman", "trp_rhodok_spearman", "trp_rhodok_trained_spearman",
    "trp_rhodok_veteran_spearman", "trp_rhodok_sergeant", "trp_rhodok_crossbowman",
    "trp_rhodok_trained_crossbowman", "trp_rhodok_veteran_crossbowman",
    "trp_rhodok_sharpshooter",
)

sns_tactics_6_staggered_volley_tick = (2.0,
 0,
 0,
 [(31, '$g_cb_sys7_ranged_volley', 1)],
 [(2124, 100),
  (1700, ':player_agent'),
  (2370, ':mission_sec'),
  (2123, ':phase_window', ':mission_sec', 2),
  (2119, ':active_volley_rank', ':phase_window', 2),
  (12, ':cur_agent'),
  (1702, ':cur_agent'),
  (1704, ':cur_agent'),
  (2147483679, ':cur_agent', ':player_agent'),
  (1726, ':wielded', ':cur_agent', 0),
  (32, ':wielded', 0),
  (1570, ':wtype', ':wielded'),
  (1073741855, ':wtype', 17),
  (1073741855, ':wtype', 16),
  (1073741855, ':wtype', 9),
  (31, ':wtype', 8),
  (2671, ':enemy', ':cur_agent', 0),
  4,
  (30, ':enemy', 0),
  (1712, ':enemy'),
  (1702, ':enemy'),
  (1710, 1, ':cur_agent'),
  (1710, 2, ':enemy'),
  (728, ':my_z', 1),
  (728, ':en_z', 2),
  (2121, ':z_diff', ':my_z', ':en_z'),
  (2113, ':z_diff'),
  (712, ':min_sq_dist', 1, 2),
  4,
  (2147483678, ':min_sq_dist', 490000),
  (2147483678, ':z_diff', 220),
  (1737, ':cur_agent', 1),
  (505, ':cur_agent', 98, 0),
  5,
  (2147483678, ':min_sq_dist', 20250000),
  (1737, ':cur_agent', 0),
  (525, ':my_rank', ':cur_agent', 96),
  4,
  (31, ':my_rank', ':active_volley_rank'),
  (505, ':cur_agent', 98, 1),
  5,
  (505, ':cur_agent', 98, -1),
  3,
  5,
  (1737, ':cur_agent', 0),
  (505, ':cur_agent', 98, 0),
  3,
  5,
  (505, ':cur_agent', 98, 0),
  3,
  3])

def get_mission_template_triggers() -> list:
    return [sns_tactics_6_staggered_volley_tick]
