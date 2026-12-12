# -*- coding: utf-8 -*-
"""
SnS_remake 5-Layer Static, Semantic & Asset Build Validation System
===================================================================
Executed automatically by `process_all.py` and `build.sh`, producing unified
JSON audit reports in `build/reports/` and aborting the build (`SystemExit(1)`)
on any validation failure:

  1. Layer 1 — Table ID Uniqueness & Baseline Preservation:
     Duplicate ID checks across 17 core module tables (`items`, `troops`,
     `scripts`, `scenes`, `scene_props`, `mission_templates`, `game_menus`,
     `quests`, `parties`, `sounds`, `particle_systems`, `animations`,
     `presentations`, `meshes`, `tableau_materials`, `factions`,
     `party_templates`) + baseline symbol preservation against
     `tools/baseline_sns_id/ID_*.py`.
  2. Layer 2 — Cross-Module String Symbol Reference Audit:
     Scans all 10 operation carriers plus troop inventories and party stacks
     for dangling prefixed symbol strings (`itm_*`, `trp_*`, `script_*`, etc.).
  3. Layer 3 — Static Slot Partition Isolation:
     Checks non-overlapping `AGENT_SLOT_PARTITIONS` / `TEMP_ARRAY_A_PARTITIONS`,
     `module_constants.py` `slot_agent_*` coverage, and literal-int slot usage.
     (Note: dynamically computed slot indices in local variables are outside
     static scope.)
  4. Layer 4 — Opcode Syntax, Control-Flow Balance & Semantic Argument Typing:
     - Opcode existence & arity from `header_operations.py` (1,046+ rules).
     - LHS destination validation: strings must start with `:` or `$`; numeric
       destinations on register-LHS opcodes must carry the Warband register bit
       (`reg0..reg65`, bit 56), catching bare integers like `(assign, 999, 1)`.
     - Control-flow block balance (`try_begin` / `try_for_*` / `else_try` /
       `try_end`) across all ~24,600 operation blocks.
     - Semantic argument-slot prefix typing for 60+ high-frequency opcodes
       (e.g. catches passing `trp_*` into an `itm_*` slot or `qst_*` into
       `troop_get_slot` / `party_get_slot`).
  5. Layer 5 — Full-Build Asset & Resource Integrity (`full-build` only;
     explicitly `SKIP` in `source-only` CI checkouts):
     - Exact case-sensitive `load_mod_resource` -> `Resource/*.brf` existence.
     - Full binary BRF parsing across loaded `Resource/*.brf`, `CommonRes/*.brf`,
       and Warband auto-loaded `core_ui_meshes.brf` / `core_pictures.brf`,
       reverse-validating every 3D mesh name referenced by `module_items`,
       `module_particle_systems`, `module_scene_props`, and `module_meshes`.
     - Exact case-sensitive audio file existence for every sound in
       `module_sounds.py` against `<Mod>/Sounds/` and `<Game>/Sounds/`.
"""

import json
import os
import pathlib
import re
import struct
import sys
from typing import Dict, Iterable, List, Optional, Set, Tuple

from core.shared_constants import AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP, TEMP_ARRAY_A_PARTITIONS

# M&B 1.011 -> Warband 1.171 refactored script name mappings for baseline ID_scripts.py preservation check
BASELINE_SCRIPT_RENAMES: Dict[str, str] = {
    "script_activate_deactivate_player_faction": "script_activate_player_faction",
    "script_calculate_troop_ai_under_command": "script_calculate_troop_ai",
    "script_center_change_trade_good_production": "script_center_get_production",
    "script_cf_player_kingdom_has_vassals": "script_cf_select_most_profitable_town_at_peace_with_faction_in_trade_route",
    "script_cf_troop_is_kingdom_lord": "script_cf_troop_agent_is_alive",
    "script_complete_family_relations": "script_initialize_aristocracy",
    "script_decide_kingdom_party_ais": "script_decide_faction_ai",
    "script_find_rival_from_faction": "script_initialize_aristocracy",
    "script_init_companion_vassal_slots": "script_initialize_npcs",
    "script_kingdom_hero_decide_next_ai_state": "script_process_kingdom_parties_ai",
    "script_kingdom_hero_decide_next_ai_state_follow_or_not": "script_process_kingdom_parties_ai",
    "script_party_calculate_and_set_nearby_friend_strength": "script_party_calculate_and_set_nearby_friend_enemy_follower_strengths",
    "script_party_decide_next_ai_state_under_command": "script_party_set_ai_state",
    "script_randomly_start_war_peace": "script_randomly_start_war_peace_new",
    "script_recalculate_ai_for_troop": "script_calculate_troop_ai",
    "script_store_average_center_value_per_faction": "script_recalculate_ais",
    "script_troop_count_number_of_enemy_troops": "script_count_parties_of_faction_and_party_type",
    "script_write_family_relation_as_s3s_s2_to_s4": "script_game_get_troop_note",
}

# Warband 1.153-1.174 engine optional parameter overrides where header_operations.py comments omit optional params
ENGINE_ARITY_OVERRIDES: Dict[int, Tuple[int, int]] = {
    1203: (1, 2),  # troop_join (troop_id, [don't_join_as_hero])
    910:  (2, 3),  # create_text_overlay (dest, string_id, [flags])
    1910: (1, 2),  # jump_to_scene (scene_id, [entry_no])
    1122: (1, 3),  # tutorial_message (string_id/-1, [color], [auto_close_time])
    912:  (2, 3),  # create_button_overlay (dest, string_id, [flags])
    1531: (2, 3),  # troop_remove_item (troop_id, item_id, [modifier])
    1730: (2, 4),  # agent_set_scripted_destination (agent_id, pos, [auto_set_z], [no_leader])
    1006: (0, 1),  # main_hero_fallen ([0])
    1795: (2, 3),  # team_set_order_listener (team_no, sub_class, [add])
    918:  (1, 3),  # create_check_box_overlay (dest, [mesh_off], [mesh_on])
    1003: (0, 1),  # all_enemies_defeated ([team_no])
    426:  (1, 2),  # set_spawn_effector_scene_prop_kind (team_no, scene_prop_kind_no)
    1871: (2, 4),  # prop_instance_dynamics_set_properties
    1974: (1, 2),  # spawn_scene_prop (scene_prop_id, [0])
    1025: (1, 2),  # start_map_conversation (troop_id, [troop_dna])
    1492: (0, 1),  # reset_item_probabilities ([100])
    1991: (4, 5),  # cur_tableau_add_sun_light ([map_icon], pos, r, g, b)
    2320: (2, 3),  # str_store_string (s_reg, str_id, [0])
    2040: (0, 1),  # change_screen_return ([0])
    1120: (1, 2),  # dialog_box (text_str, [title_str])
    460:  (1, 2),  # player_get_value_of_original_items
    1768: (2, 3),  # agent_get_animation (dest, agent_id, [body_part])
    1971: (1, 3),  # spawn_item (item_kind_id, [item_modifier], [seconds_before_prune])
    37:   (0, 1),  # map_free ([0])
    1663: (2, 3),  # party_quick_attach_to_current_battle (party_id, side)
    1265: (3, 5),  # add_visitors_to_current_scene (entry_no, troop_id, num_troops, [team_no], [group_no])
    943:  (1, 3),  # create_listbox_overlay (dest, [str], [val])
    408:  (2, 3),  # player_set_gold (player_id, value, [max_value])
    427:  (1, 2),  # set_spawn_effector_scene_prop_id ([dest], scene_prop_id)
    1727: (2, 3),  # agent_get_ammo (dest, agent_no, [for_current_weapon])
    1745: (2, 3),  # agent_set_attack_action (agent_id, dir, [action])
    1748: (2, 3),  # agent_set_scripted_destination_no_attack (agent_id, pos, [auto_set_z])
    1262: (0, 1),  # reset_visitors ([0])
    1996: (3, 4),  # cur_tableau_add_horse (item_id, pos, anim_id, [0])
    132:  (1, 2),  # party_is_active (party_id, [0])
    729:  (2, 3),  # position_set_x (pos, val, [fixed_point])
    730:  (2, 3),  # position_set_y (pos, val, [fixed_point])
    731:  (2, 3),  # position_set_z (pos, val, [fixed_point])
    1170: (0, 1),  # reset_price_rates ([0])
    1673: (2, 3),  # party_upgrade_with_xp (party_id, xp, [upgrade_path])
    941:  (2, 3),  # create_in_game_button_overlay (dest, str, [flags])
    425:  (3, 4),  # multiplayer_find_spawn_point (dest, team_no, examine_all, [is_horseman])
    1722: (2, 4),  # agent_deliver_damage_to_agent (agent_id_deliverer, agent_id, [value], [item_id])
    1280: (1, 2),  # start_quest (quest_id, [giver_troop_id])
    1986: (1, 2),  # cur_agent_set_banner_tableau_material (tableau_material_id, [reg0])
    2001: (1, 3),  # mission_cam_set_mode (mission_cam_mode, [duration], [value])
    1725: (1, 2),  # agent_set_invulnerable_shield (agent_id, [is_invulnerable])
    1973: (1, 2),  # spawn_horse (item_kind_id, [item_modifier])
    395:  (2, 3),  # multiplayer_send_int_to_player (player_id, message_type, [value])
    2240: (1, 2),  # store_partner_quest (dest, [troop_id])
    1114: (2, 3),  # add_troop_note_from_dialog (troop_id, note_slot_no, [value])
    200:  (1, 2),  # check_quest_active (quest_id, [1])
    1980: (3, 5),  # cur_tableau_add_tableau_mesh (tableau_id, val, pos, [scale], [alpha])
    1990: (4, 5),  # cur_tableau_add_point_light ([map_icon], pos, r, g, b)
    2042: (0, 1),  # change_screen_trade ([troop_id])
    2159: (1, 2),  # store_num_regular_prisoners (dest, [party_id=p_main_party])
    2273: (0, 1),  # is_currently_night ([0])
    1968: (2, 3),  # particle_system_emit (par_sys_id, value_num_particles, [value_period])
    1907: (0, 1),  # finish_mission ([delay_in_seconds])
    2051: (0, 1),  # change_screen_equip_other ([troop_id])
}

# Control-flow opcodes (Warband header_operations.py)
CONTROL_OPEN_OPS: Dict[int, str] = {
    4:  "try_begin",
    6:  "try_for_range",
    7:  "try_for_range_backwards",
    11: "try_for_parties",
    12: "try_for_agents",
    16: "try_for_prop_instances",
    17: "try_for_players",
}
CONTROL_ELSE_OP = 5   # else_try
CONTROL_END_OP = 3    # try_end

# Warband register encoding: reg0..reg65 have opmask_register (1 << 56) set.
# Position-register destination opcodes take raw pos0..pos63 (small ints 0..63), not reg0..reg65.
WARBAND_REGISTER_MASK = 1 << 56
POSITION_LHS_OPS: Set[int] = {946, 1850, 1851, 1852, 1863}

# Known Warband prefixed table symbols for semantic argument-slot type checking.
KNOWN_SYMBOL_PREFIXES: Tuple[str, ...] = (
    "tableau_", "script_", "prsnt_", "track_", "psys_", "mesh_", "anim_",
    "icon_", "imod_", "fac_", "itm_", "trp_", "scn_", "spr_", "mnu_",
    "qst_", "str_", "snd_", "skl_", "pt_", "mt_", "ip_", "p_",
)

# High-frequency opcodes -> {1-based tuple index: tuple of allowed symbol prefixes}
TYPED_OPCODE_ARG_PREFIXES: Dict[int, Dict[int, Tuple[str, ...]]] = {
    1:    {1: ("script_",)},                      # call_script
    151:  {1: ("trp_",), 2: ("itm_",)},           # troop_has_item_equipped
    200:  {1: ("qst_",)},                         # check_quest_active
    201:  {1: ("qst_",)},                         # check_quest_finished
    500:  {1: ("trp_",)},                         # troop_set_slot
    501:  {1: ("p_",)},                           # party_set_slot
    502:  {1: ("fac_",)},                         # faction_set_slot
    503:  {1: ("scn_",)},                         # scene_set_slot
    504:  {1: ("pt_",)},                          # party_template_set_slot
    506:  {1: ("qst_",)},                         # quest_set_slot
    507:  {1: ("itm_",)},                         # item_set_slot
    520:  {2: ("trp_",)},                         # troop_get_slot
    521:  {2: ("p_",)},                           # party_get_slot
    522:  {2: ("fac_",)},                         # faction_get_slot
    523:  {2: ("scn_",)},                         # scene_get_slot
    524:  {2: ("pt_",)},                          # party_template_get_slot
    526:  {2: ("qst_",)},                         # quest_get_slot
    527:  {2: ("itm_",)},                         # item_get_slot
    540:  {1: ("trp_",)},                         # troop_slot_eq
    541:  {1: ("p_",)},                           # party_slot_eq
    542:  {1: ("fac_",)},                         # faction_slot_eq
    543:  {1: ("scn_",)},                         # scene_slot_eq
    544:  {1: ("pt_",)},                          # party_template_slot_eq
    546:  {1: ("qst_",)},                         # quest_slot_eq
    547:  {1: ("itm_",)},                         # item_slot_eq
    560:  {1: ("trp_",)},                         # troop_slot_ge
    561:  {1: ("p_",)},                           # party_slot_ge
    562:  {1: ("fac_",)},                         # faction_slot_ge
    563:  {1: ("scn_",)},                         # scene_slot_ge
    564:  {1: ("pt_",)},                          # party_template_slot_ge
    566:  {1: ("qst_",)},                         # quest_slot_ge
    567:  {1: ("itm_",)},                         # item_slot_ge
    599:  {1: ("snd_",)},                         # play_sound_at_position
    600:  {1: ("snd_",)},                         # play_sound
    900:  {1: ("prsnt_",)},                       # start_presentation
    911:  {2: ("mesh_",)},                        # create_mesh_overlay
    939:  {2: ("mesh_",), 3: ("tableau_",)},      # create_mesh_overlay_with_tableau_material
    1100: {1: ("p_",), 2: ("pt_",)},              # spawn_around_party
    1263: {2: ("trp_",)},                         # set_visitor
    1265: {2: ("trp_",)},                         # add_visitors_to_current_scene
    1280: {1: ("qst_",)},                         # start_quest
    1281: {1: ("qst_",)},                         # complete_quest
    1283: {1: ("qst_",)},                         # fail_quest
    1284: {1: ("qst_",)},                         # cancel_quest
    1505: {1: ("trp_",), 2: ("fac_",)},           # troop_set_faction
    1529: {1: ("trp_",)},                         # troop_equip_items
    1530: {1: ("trp_",), 2: ("itm_",)},           # troop_add_item
    1531: {1: ("trp_",), 2: ("itm_",)},           # troop_remove_item
    1534: {1: ("trp_",), 2: ("itm_",)},           # troop_add_items
    1535: {1: ("trp_",), 2: ("itm_",)},           # troop_remove_items
    1610: {1: ("p_",), 2: ("trp_",)},             # party_add_members
    1611: {1: ("p_",), 2: ("trp_",)},             # party_add_prisoners
    1612: {1: ("p_",), 2: ("trp_",)},             # party_add_leader
    1615: {1: ("p_",), 2: ("trp_",)},             # party_remove_members
    1675: {1: ("p_",), 2: ("pt_",)},              # party_add_template
    1729: {2: ("itm_",)},                         # agent_has_item_equipped
    1740: {2: ("anim_",)},                        # agent_set_animation
    1741: {2: ("anim_",)},                        # agent_set_stand_animation
    1742: {2: ("anim_",)},                        # agent_set_walk_forward_animation
    1747: {2: ("itm_",)},                         # agent_set_wielded_item
    1750: {2: ("snd_",)},                         # agent_play_sound
    1774: {2: ("itm_",)},                         # agent_unequip_item
    1779: {2: ("itm_",)},                         # agent_equip_item
    1810: {2: ("spr_",)},                         # scene_prop_get_num_instances
    1811: {2: ("spr_",)},                         # scene_prop_get_instance
    1910: {1: ("scn_",)},                         # jump_to_scene
    1911: {1: ("mt_",)},                          # set_jump_mission
    1965: {1: ("psys_",)},                        # particle_system_add_new
    1968: {1: ("psys_",)},                        # particle_system_emit
    1969: {1: ("psys_",)},                        # particle_system_burst
    1971: {1: ("itm_",)},                         # spawn_item
    1972: {1: ("trp_",)},                         # spawn_agent
    1974: {1: ("spr_",)},                         # spawn_scene_prop
    1985: {1: ("mesh_",)},                        # cur_tableau_add_mesh
    1995: {1: ("trp_",)},                         # cur_tableau_add_troop
    1996: {1: ("itm_",)},                         # cur_tableau_add_horse
    2060: {1: ("mnu_",)},                         # jump_to_menu
}

# Warband auto-loaded core CommonRes BRFs that are always available regardless of module.ini
WARBAND_IMPLICIT_CORE_BRFS: Tuple[str, ...] = (
    "core_ui_meshes",
    "core_pictures",
)


def make_check_result(
    check_name: str,
    checked: int = 0,
    errors: List[str] = None,
    warnings: List[str] = None,
    skipped: int = 0,
    not_run: bool = False,
    extra: dict = None,
) -> dict:
    errs = list(errors or [])
    warns = list(warnings or [])
    if not_run:
        status = "NOT_RUN"
    elif errs:
        status = "FAIL"
    elif skipped > 0 and checked == 0:
        status = "SKIP"
    elif warns:
        status = "WARN"
    else:
        status = "PASS"
    res = {
        "check": check_name,
        "status": status,
        "checked": checked,
        "failed": len(errs),
        "skipped": skipped,
        "warnings": len(warns),
        "errors": errs,
        "warning_messages": warns,
    }
    if extra:
        res.update(extra)
    return res


def build_opcode_rule_table(
    ms_dir: pathlib.Path,
) -> Tuple[Dict[int, dict], Dict[int, Tuple[int, int, List[str]]], Set[int]]:
    hop_path = ms_dir / "header_operations.py"
    text = hop_path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()

    op_defs: Dict[int, dict] = {}
    lhs_set: Set[int] = set()
    for i, line in enumerate(lines):
        m = re.match(r"^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(\d+)\s*(?:#(.*))?$", line)
        if m and i < 1430:
            name, code, comment = m.group(1), int(m.group(2)), (m.group(3) or "")
            if code not in op_defs:
                op_defs[code] = {"name": name, "code": code, "comments": [comment]}
            else:
                op_defs[code]["comments"].append(comment)
            if i + 1 < len(lines) and lines[i + 1].lstrip().startswith("#"):
                op_defs[code]["comments"].append(lines[i + 1].lstrip()[1:])

    m_lhs = re.search(r"lhs_operations\s*=\s*\[(.*?)\]", text, re.S)
    if m_lhs:
        name_to_code = {v["name"]: k for k, v in op_defs.items()}
        for tok in re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", m_lhs.group(1)):
            if tok in name_to_code:
                lhs_set.add(name_to_code[tok])

    sig_rules: Dict[int, Tuple[int, int, List[str]]] = {}
    for code, info in op_defs.items():
        name = info["name"]
        joined = " ".join(info["comments"])
        m = re.search(r"\(\s*" + re.escape(name) + r"\s*(?:,([^)]*))?\)", joined)
        if not m:
            m = re.search(r"\(\s*[a-zA-Z_][a-zA-Z0-9_]*\s*(?:,([^)]*))?\)", joined)
        if m:
            raw_args = (m.group(1) or "").strip()
            if not raw_args:
                sig_rules[code] = (0, 0, [])
            else:
                parts = [p.strip() for p in raw_args.split(",") if p.strip()]
                if name == "call_script":
                    sig_rules[code] = (1, 16, parts)
                else:
                    lo = sum(
                        1
                        for p in parts
                        if not (p.startswith("[") or p.endswith("]") or "optional" in p.lower())
                    )
                    hi = max(len(parts), lo)
                    sig_rules[code] = (lo, hi, parts)
        if code in ENGINE_ARITY_OVERRIDES:
            ov_lo, ov_hi = ENGINE_ARITY_OVERRIDES[code]
            parts = sig_rules[code][2] if code in sig_rules else []
            sig_rules[code] = (ov_lo, ov_hi, parts)

    if str(ms_dir) not in sys.path:
        sys.path.insert(0, str(ms_dir))
    from header_operations import lhs_operations, global_lhs_operations
    lhs_set = set(lhs_operations) | set(global_lhs_operations)
    return op_defs, sig_rules, lhs_set


def _load_id_set_from_file(id_path: pathlib.Path) -> Set[str]:
    if not id_path.is_file():
        return set()
    out: Set[str] = set()
    for line in id_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\d+", line)
        if m:
            out.add(m.group(1).lower())
    return out


def check_table_id_conflicts(
    table_name: str,
    entries: list,
    errors: List[str],
    prefix: str = "",
) -> Set[str]:
    seen: Dict[str, int] = {}
    out: Set[str] = set()
    for idx, entry in enumerate(entries):
        if not isinstance(entry, (list, tuple)) or not entry:
            continue
        raw_id = str(entry[0]).strip()
        key = raw_id.lower()
        if key in seen:
            errors.append(
                f"[Duplicate ID] {table_name}: '{raw_id}' duplicated at index {idx} (first at {seen[key]})"
            )
        else:
            seen[key] = idx
            out.add(f"{prefix}{key}" if prefix else key)
            if prefix == "qst_":
                out.add(f"qsttag_{key}")
    return out


def _check_no_overlapping_ranges(
    partitions: Dict[str, Tuple[int, int]],
    label: str,
    errors: List[str],
) -> None:
    items = sorted(partitions.items(), key=lambda kv: (kv[1][0], kv[1][1]))
    for i in range(len(items)):
        name_a, (lo_a, hi_a) = items[i]
        if lo_a > hi_a:
            errors.append(f"[Invalid Slot Range] {label}.{name_a}: ({lo_a}, {hi_a})")
        for j in range(i + 1, len(items)):
            name_b, (lo_b, hi_b) = items[j]
            if lo_b <= hi_a:
                errors.append(
                    f"[Slot Overlap] {label}: '{name_a}' ({lo_a}..{hi_a}) overlaps '{name_b}' ({lo_b}..{hi_b})"
                )


def _check_slot_partition_ownership(
    constant_slots: Dict[str, int],
    partitions: Dict[str, Tuple[int, int]],
    prefix_ownership: Dict[str, str],
    errors: List[str],
) -> None:
    """Enforce that prefixed slot constants fall inside their owning functional partition."""
    for slot_name, slot_val in sorted(constant_slots.items()):
        for prefix, owner_part in prefix_ownership.items():
            if slot_name.startswith(prefix):
                if owner_part not in partitions:
                    errors.append(
                        f"[Slot Ownership Config Error] {slot_name}={slot_val} references unknown partition '{owner_part}'"
                    )
                    continue
                lo, hi = partitions[owner_part]
                if not (lo <= slot_val <= hi):
                    errors.append(
                        f"[Slot Partition Ownership Violation] {slot_name}={slot_val} "
                        f"must reside in '{owner_part}' [{lo}, {hi}]"
                    )


def _read_brf_str(data: bytes, off: int) -> Tuple[str, int]:
    if off + 4 > len(data):
        raise ValueError(f"Truncated BRF string length at offset {off}")
    ln = struct.unpack_from("<I", data, off)[0]
    off += 4
    if ln > 4096 or off + ln > len(data):
        raise ValueError(f"Invalid BRF string length {ln} at offset {off - 4}")
    return data[off : off + ln].decode("latin1", errors="replace"), off + ln


def _skip_brf_body_part(data: bytes, off: int) -> int:
    ptype, off = _read_brf_str(data, off)
    if ptype == "manifold":
        n_pos = struct.unpack_from("<I", data, off)[0]
        off += 4 + n_pos * 12
        n_faces = struct.unpack_from("<I", data, off)[0]
        off += 4
        for _ in range(n_faces):
            off += 8
            nv = struct.unpack_from("<I", data, off)[0]
            off += 4 + nv * 4
    elif ptype == "capsule":
        off += 32
    elif ptype == "sphere":
        off += 20
    elif ptype == "face":
        n_pos = struct.unpack_from("<I", data, off)[0]
        off += 4 + n_pos * 12 + 4
    else:
        raise ValueError(f"Unknown BRF body part type {ptype!r}")
    return off


def parse_brf_mesh_names(path: pathlib.Path) -> Set[str]:
    """Parse a binary Warband `.brf` file and return all mesh names (including base names before `.`)."""
    data = path.read_bytes()
    off = 0
    meshes: Set[str] = set()
    while off + 4 <= len(data):
        sec, off = _read_brf_str(data, off)
        if sec == "end":
            break
        if sec == "rfver ":
            off += 4
            continue
        cnt = struct.unpack_from("<I", data, off)[0]
        off += 4
        for _ in range(cnt):
            if sec == "texture":
                _, off = _read_brf_str(data, off)
                off += 4
            elif sec == "material":
                _, off = _read_brf_str(data, off)
                off += 4
                for _k in range(6):
                    _, off = _read_brf_str(data, off)
                off += 16
            elif sec == "mesh":
                name, off = _read_brf_str(data, off)
                flags = struct.unpack_from("<I", data, off)[0]
                off += 4
                _, off = _read_brf_str(data, off)
                n_pos = struct.unpack_from("<I", data, off)[0]
                off += 4 + n_pos * 12
                n_rig = struct.unpack_from("<I", data, off)[0]
                off += 4
                for _r in range(n_rig):
                    _, rcnt = struct.unpack_from("<II", data, off)
                    off += 8 + rcnt * 8
                n_fr = struct.unpack_from("<I", data, off)[0]
                off += 4
                for _f in range(n_fr):
                    off += 4
                    nfp = struct.unpack_from("<I", data, off)[0]
                    off += 4 + nfp * 12
                    nfn = struct.unpack_from("<I", data, off)[0]
                    off += 4 + nfn * 12
                n_vtx = struct.unpack_from("<I", data, off)[0]
                off += 4
                tbits = flags & 0x30000
                vstride = 41 if tbits == 0x30000 else (28 if tbits == 0x20000 else 36)
                off += n_vtx * vstride
                n_faces = struct.unpack_from("<I", data, off)[0]
                off += 4 + n_faces * 12
                meshes.add(name)
                if "." in name:
                    meshes.add(name.split(".", 1)[0])
            elif sec == "skeleton":
                _, off = _read_brf_str(data, off)
                nb = struct.unpack_from("<I", data, off)[0]
                off += 4
                for _b in range(nb):
                    off += 4
                    _, off = _read_brf_str(data, off)
                    off += 52
            elif sec == "skeleton_anim":
                _, off = _read_brf_str(data, off)
                nb = struct.unpack_from("<I", data, off)[0]
                off += 4
                for _b in range(nb):
                    nk = struct.unpack_from("<I", data, off)[0]
                    off += 4 + nk * 20
                nt = struct.unpack_from("<I", data, off)[0]
                off += 4 + nt * 16
            elif sec == "body":
                _, off = _read_brf_str(data, off)
                tag, off2 = _read_brf_str(data, off)
                if tag == "composite":
                    off = off2
                    np = struct.unpack_from("<I", data, off)[0]
                    off += 4
                    for _p in range(np):
                        off = _skip_brf_body_part(data, off)
                else:
                    off = _skip_brf_body_part(data, off)
            elif sec == "shader":
                _, off = _read_brf_str(data, off)
                off += 8
                _, off = _read_brf_str(data, off)
                _, off = _read_brf_str(data, off)
                n_opt = struct.unpack_from("<I", data, off)[0]
                off += 4 + n_opt * 12
            else:
                raise ValueError(f"Unknown BRF section {sec!r} at offset {off}")
    return meshes


def check_mesh_references_against_set(
    label: str,
    owner_mesh_pairs: Iterable[Tuple[str, str]],
    available_meshes: Set[str],
    errors: List[str],
) -> int:
    """Validate `(owner_id, mesh_name)` pairs against loaded BRF meshes."""
    lower_map = {m.lower(): m for m in available_meshes}
    checked = 0
    for owner, mname in owner_mesh_pairs:
        if not isinstance(mname, str):
            continue
        if not mname or mname in ("0", "none", "invalid_item"):
            continue
        checked += 1
        if mname not in available_meshes:
            if mname.lower() in lower_map:
                errors.append(
                    f"[Case-Sensitive Mesh Mismatch] {label} '{owner}' references mesh '{mname}', "
                    f"but BRF defines '{lower_map[mname.lower()]}'"
                )
            else:
                errors.append(
                    f"[Missing BRF Mesh] {label} '{owner}' references mesh '{mname}' not found in any loaded BRF"
                )
    return checked


def check_sound_files_against_dirs(
    sounds: list,
    sound_dirs: Iterable[pathlib.Path],
    errors: List[str],
) -> int:
    """Validate every audio file in `module_sounds` exists (case-sensitively) in `sound_dirs`."""
    exact_files: Set[str] = set()
    for d in sound_dirs:
        if d.is_dir():
            for p in d.iterdir():
                if p.is_file():
                    exact_files.add(p.name)
    lower_map = {fn.lower(): fn for fn in exact_files}

    checked = 0
    for row in sounds:
        if not isinstance(row, (list, tuple)) or len(row) < 3:
            continue
        sid = row[0]
        file_list = row[2]
        if not isinstance(file_list, (list, tuple)):
            continue
        for entry in file_list:
            fn = entry[0] if isinstance(entry, (list, tuple)) and entry else entry
            if not isinstance(fn, str) or not fn:
                continue
            checked += 1
            if fn not in exact_files:
                if fn.lower() in lower_map:
                    errors.append(
                        f"[Case-Sensitive Sound Mismatch] snd_{sid} references '{fn}', "
                        f"but disk has '{lower_map[fn.lower()]}'"
                    )
                else:
                    errors.append(
                        f"[Missing Sound File] snd_{sid} references '{fn}' not found in Sounds/"
                    )
    return checked


def check_operation_block(
    ops: list,
    ctx: str,
    op_defs: Dict[int, dict],
    sig_rules: Dict[int, Tuple[int, int, List[str]]],
    lhs_set: Set[int],
    op_errors: List[str],
    check_symbol_cb=None,
    agent_slots_used: Optional[Dict[int, Set[str]]] = None,
    temp_a_slots_used: Optional[Dict[int, Set[str]]] = None,
    trp_temp_array_a_int: Optional[int] = None,
) -> int:
    """Validate one Warband operation block for opcode arity, LHS validity, control-flow balance, and semantic arg prefixes."""
    if not isinstance(ops, (list, tuple)):
        return 0

    AGENT_SLOT_OPS = {505: 2, 525: 3, 545: 2, 565: 2}
    TROOP_SLOT_OPS = {500: (1, 2), 520: (2, 3), 540: (1, 2), 560: (1, 2)}

    checked = 0
    cf_stack: List[Tuple[int, int, str]] = []

    for op_idx, op in enumerate(ops):
        if isinstance(op, int):
            op = (op,)
        if not isinstance(op, (list, tuple)) or not op:
            continue
        raw_op = op[0]
        if not isinstance(raw_op, int):
            op_errors.append(f"[Invalid Opcode] {ctx} op #{op_idx}: non-int opcode {raw_op!r}")
            continue
        checked += 1
        base_op = raw_op & 0xFFFF
        nargs = len(op) - 1

        # 0) Control-flow block balance (`try_begin` / `try_for_*` / `else_try` / `try_end`)
        if base_op in CONTROL_OPEN_OPS:
            cf_stack.append((op_idx, base_op, CONTROL_OPEN_OPS[base_op]))
        elif base_op == CONTROL_ELSE_OP:
            if not cf_stack:
                op_errors.append(
                    f"[Orphan else_try] {ctx} op #{op_idx}: else_try without matching try_begin/try_for_*"
                )
        elif base_op == CONTROL_END_OP:
            if not cf_stack:
                op_errors.append(
                    f"[Extra try_end] {ctx} op #{op_idx}: try_end without matching try_begin/try_for_*"
                )
            else:
                cf_stack.pop()

        # 1) Opcode existence & arity
        if base_op not in op_defs:
            op_errors.append(f"[Unknown Opcode] {ctx} op #{op_idx}: opcode {base_op} not in header_operations.py")
        elif base_op in sig_rules:
            lo, hi, parts = sig_rules[base_op]
            if not (lo <= nargs <= hi):
                op_name = op_defs[base_op]["name"]
                op_errors.append(
                    f"[Opcode Arity Error] {ctx} op #{op_idx} '{op_name}' ({base_op}): "
                    f"got {nargs} arg(s), rule expects {lo}..{hi} ({', '.join(parts)})"
                )

        # 2) Operand Python type & cross-table symbol ref
        for a_idx, arg in enumerate(op[1:], 1):
            if isinstance(arg, tuple) and len(arg) == 1 and isinstance(arg[0], int):
                arg = arg[0]
            if not isinstance(arg, (int, str)):
                op_errors.append(
                    f"[Invalid Operand Type] {ctx} op #{op_idx} arg #{a_idx}: invalid type {type(arg).__name__} ({arg})"
                )
            if check_symbol_cb is not None:
                check_symbol_cb(arg, ctx)

        # 3) LHS destination check (strings must start with ':'/'$'; register-LHS ints must carry reg bit 56)
        if base_op in lhs_set and nargs >= 1:
            dest = op[1]
            op_name = op_defs[base_op]["name"] if base_op in op_defs else str(base_op)
            if isinstance(dest, str) and not dest.startswith((":", "$")):
                op_errors.append(
                    f"[Invalid LHS Destination] {ctx} op #{op_idx} ({op_name}): "
                    f"destination '{dest}' must be a local (':var'), global ('$var'), or register"
                )
            elif (
                isinstance(dest, int)
                and base_op not in POSITION_LHS_OPS
                and not (2320 <= base_op <= 2349)
                and not (dest & WARBAND_REGISTER_MASK)
            ):
                op_errors.append(
                    f"[Invalid LHS Register] {ctx} op #{op_idx} ({op_name}): "
                    f"bare integer destination {dest} is not a Warband register (use reg0..reg65, ':var', or '$var')"
                )

        # 4) Semantic argument-slot prefix type checking (high-frequency typed opcodes)
        arg_type_rules = TYPED_OPCODE_ARG_PREFIXES.get(base_op)
        if arg_type_rules:
            op_name = op_defs[base_op]["name"] if base_op in op_defs else str(base_op)
            for pos, allowed_prefixes in arg_type_rules.items():
                if pos < len(op) and isinstance(op[pos], str):
                    val = op[pos]
                    if val.startswith((":", "$", "@")):
                        continue
                    if any(val.startswith(p) for p in KNOWN_SYMBOL_PREFIXES) and not any(
                        val.startswith(a) for a in allowed_prefixes
                    ):
                        op_errors.append(
                            f"[Arg Type Mismatch] {ctx} op #{op_idx} '{op_name}' arg #{pos}: "
                            f"got '{val}', expected prefix {'/'.join(allowed_prefixes)}"
                        )

        # 5) Static slot usage extraction
        if agent_slots_used is not None and base_op in AGENT_SLOT_OPS:
            sidx = AGENT_SLOT_OPS[base_op]
            if len(op) > sidx and isinstance(op[sidx], int) and op[sidx] < (1 << 50):
                agent_slots_used.setdefault(op[sidx], set()).add(ctx)
        elif temp_a_slots_used is not None and base_op in TROOP_SLOT_OPS:
            tidx, sidx = TROOP_SLOT_OPS[base_op]
            if len(op) > max(tidx, sidx):
                trp_arg = op[tidx]
                slot_no = op[sidx]
                is_temp_a = trp_arg == "trp_temp_array_a" or (
                    trp_temp_array_a_int is not None and trp_arg == trp_temp_array_a_int
                )
                if is_temp_a and isinstance(slot_no, int) and slot_no < (1 << 50):
                    temp_a_slots_used.setdefault(slot_no, set()).add(ctx)

    for open_idx, _, open_name in cf_stack:
        op_errors.append(
            f"[Unclosed Control Block] {ctx} op #{open_idx}: '{open_name}' is never closed by try_end"
        )

    return checked


def run_build_validations(ms_dir: pathlib.Path, build_mode: str = "auto") -> dict:
    """Run all 5 hard validation layers and emit structured JSON reports to `build/reports/`."""
    ms_dir = pathlib.Path(ms_dir).resolve()
    lab_dir = ms_dir.parent
    game_dir = pathlib.Path(os.environ.get("SNS_GAME_DIR", str(lab_dir.parent.parent))).resolve()
    reports_dir = lab_dir / "build" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    env_mode = os.environ.get("SNS_BUILD_MODE", "").strip().lower()
    if build_mode == "auto":
        if env_mode in ("source-only", "full-build"):
            build_mode = env_mode
        else:
            build_mode = "full-build" if (lab_dir / "Resource").is_dir() else "source-only"

    if str(ms_dir) not in sys.path:
        sys.path.insert(0, str(ms_dir))

    from module_items import items
    from module_troops import troops
    from module_scripts import scripts
    from module_scenes import scenes
    from module_scene_props import scene_props
    from module_mission_templates import mission_templates
    from module_game_menus import game_menus
    from module_quests import quests
    from module_parties import parties
    from module_party_templates import party_templates
    from module_factions import factions
    from module_strings import strings
    from module_meshes import meshes
    from module_sounds import sounds
    from module_particle_systems import particle_systems
    from module_presentations import presentations
    from module_tableau_materials import tableaus
    from module_animations import animations
    from module_skills import skills
    from module_map_icons import map_icons
    from module_dialogs import dialogs
    from module_triggers import triggers
    from module_simple_triggers import simple_triggers
    import module_constants
    from ID_troops import trp_temp_array_a

    all_errors: List[str] = []
    all_warnings: List[str] = []
    layer_results: List[dict] = []

    # ==========================================================================
    # LAYER 1: Table ID Uniqueness (17 Tables) & Baseline Preservation
    # ==========================================================================
    id_errors: List[str] = []
    id_warnings: List[str] = []
    id_checked = 0
    baseline_checked = 0
    baseline_dir = lab_dir / "tools" / "baseline_sns_id"

    baseline_tables = (
        ("items", items, "itm_", "ID_items.py"),
        ("troops", troops, "trp_", "ID_troops.py"),
        ("scripts", scripts, "script_", "ID_scripts.py"),
        ("scenes", scenes, "scn_", "ID_scenes.py"),
        ("scene_props", scene_props, "spr_", "ID_scene_props.py"),
        ("mission_templates", mission_templates, "mst_", "ID_mission_templates.py"),
        ("game_menus", game_menus, "menu_", "ID_menus.py"),
        ("quests", quests, "qst_", "ID_quests.py"),
        ("parties", parties, "p_", "ID_parties.py"),
    )
    for table_name, table, pfx, base_fn in baseline_tables:
        id_checked += len(table)
        cur_prefixed = check_table_id_conflicts(table_name, table, id_errors, prefix=pfx)
        base_set = _load_id_set_from_file(baseline_dir / base_fn)
        for b_sym in sorted(base_set):
            baseline_checked += 1
            mapped_sym = BASELINE_SCRIPT_RENAMES.get(b_sym, b_sym) if table_name == "scripts" else b_sym
            if mapped_sym not in cur_prefixed:
                id_errors.append(
                    f"[Missing Baseline ID] Baseline symbol '{b_sym}' from {base_fn} is missing in module_{table_name}"
                )

    extra_dup_tables = (
        ("sounds", sounds, "snd_"),
        ("particle_systems", particle_systems, "psys_"),
        ("animations", animations, "anim_"),
        ("presentations", presentations, "prsnt_"),
        ("meshes", meshes, "mesh_"),
        ("tableau_materials", tableaus, "tableau_"),
        ("factions", factions, "fac_"),
        ("party_templates", party_templates, "pt_"),
    )
    for table_name, table, pfx in extra_dup_tables:
        id_checked += len(table)
        check_table_id_conflicts(table_name, table, id_errors, prefix=pfx)

    l1_res = make_check_result(
        "layer1_table_id_uniqueness_and_baseline",
        checked=id_checked + baseline_checked,
        errors=id_errors,
        warnings=id_warnings,
        extra={
            "tables_checked": len(baseline_tables) + len(extra_dup_tables),
            "module_entries_checked": id_checked,
            "baseline_symbols_checked": baseline_checked,
        },
    )
    layer_results.append(l1_res)
    all_errors.extend(id_errors)
    all_warnings.extend(id_warnings)

    # ==========================================================================
    # LAYER 2: Cross-Module String Symbol Reference Audit (10 Carriers + Inv/Parties)
    # ==========================================================================
    ref_errors: List[str] = []
    ref_warnings: List[str] = []
    ref_checked = 0

    ref_tables: Dict[str, Set[str]] = {
        "itm_": {f"itm_{x[0].lower()}" for x in items},
        "trp_": {f"trp_{x[0].lower()}" for x in troops},
        "script_": {f"script_{x[0].lower()}" for x in scripts},
        "scn_": {f"scn_{x[0].lower()}" for x in scenes},
        "spr_": {f"spr_{x[0].lower()}" for x in scene_props},
        "mt_": {f"mt_{x[0].lower()}" for x in mission_templates},
        "mnu_": {f"mnu_{x[0].lower()}" for x in game_menus},
        "qst_": {f"qst_{x[0].lower()}" for x in quests},
        "p_": {f"p_{x[0].lower()}" for x in parties},
        "pt_": {f"pt_{x[0].lower()}" for x in party_templates},
        "fac_": {f"fac_{x[0].lower()}" for x in factions},
        "str_": {f"str_{x[0].lower()}" for x in strings} | {"str_s0", "str_empty_string"},
        "mesh_": {f"mesh_{x[0].lower()}" for x in meshes},
        "snd_": {f"snd_{x[0].lower()}" for x in sounds},
        "psys_": {f"psys_{x[0].lower()}" for x in particle_systems},
        "prsnt_": {f"prsnt_{x[0].lower()}" for x in presentations},
        "tableau_": {f"tableau_{x[0].lower()}" for x in tableaus},
        "anim_": {f"anim_{x[0].lower()}" for x in animations},
        "skl_": {f"skl_{x[0].lower()}" for x in skills},
        "icon_": {f"icon_{x[0].lower()}" for x in map_icons},
    }
    prefixes = tuple(sorted(ref_tables.keys(), key=len, reverse=True))
    ref_counts_by_prefix: Dict[str, int] = {k: 0 for k in prefixes}

    def check_symbol_ref(arg, ctx: str):
        nonlocal ref_checked
        if not isinstance(arg, str) or arg.startswith((":", "$", "@")):
            return
        low = arg.lower()
        for pfx in prefixes:
            if low.startswith(pfx):
                ref_checked += 1
                ref_counts_by_prefix[pfx] += 1
                if low not in ref_tables[pfx]:
                    ref_errors.append(
                        f"[Broken Reference] '{arg}' in {ctx} not found in {pfx[:-1]} table"
                    )
                return

    num_items = len(items)
    num_troops = len(troops)
    for trp in troops:
        if len(trp) > 7 and isinstance(trp[7], list):
            for itm_ref in trp[7]:
                raw_itm = itm_ref[0] if isinstance(itm_ref, tuple) else itm_ref
                if isinstance(raw_itm, int):
                    ref_checked += 1
                    idx = raw_itm & 0xFFFF
                    if idx < 0 or idx >= num_items:
                        ref_errors.append(f"[Broken Inventory Item] trp_{trp[0]} has out-of-range item index {idx}")
                elif isinstance(raw_itm, str):
                    check_symbol_ref(raw_itm, f"trp_{trp[0]}:inventory")

    for pty in parties:
        if len(pty) > 9 and isinstance(pty[9], list):
            for stack in pty[9]:
                if isinstance(stack, tuple) and stack:
                    t_ref = stack[0]
                    if isinstance(t_ref, int):
                        ref_checked += 1
                        if t_ref < 0 or t_ref >= num_troops:
                            ref_errors.append(f"[Broken Party Stack] p_{pty[0]} has out-of-range troop index {t_ref}")
                    elif isinstance(t_ref, str):
                        check_symbol_ref(t_ref, f"p_{pty[0]}:stacks")

    # ==========================================================================
    # LAYER 3 + LAYER 4: Slot Isolation + Opcode Syntax / Control-Flow / Typing
    # ==========================================================================
    slot_errors: List[str] = []
    slot_warnings: List[str] = []
    _check_no_overlapping_ranges(AGENT_SLOT_PARTITIONS, "Agent Slots", slot_errors)
    _check_no_overlapping_ranges(TEMP_ARRAY_A_PARTITIONS, "trp_temp_array_a Slots", slot_errors)

    constant_agent_slots: Dict[str, int] = {}
    unregistered_constant_agent_slots: List[str] = []
    for attr_name in dir(module_constants):
        if attr_name.startswith("slot_agent_"):
            val = getattr(module_constants, attr_name)
            if isinstance(val, int) and val >= 0:
                constant_agent_slots[attr_name] = val
                in_part = any(lo <= val <= hi for lo, hi in AGENT_SLOT_PARTITIONS.values())
                if not in_part:
                    unregistered_constant_agent_slots.append(f"{attr_name}={val}")
                    slot_errors.append(
                        f"[Unregistered Agent Slot Constant] module_constants.{attr_name} = {val} is outside AGENT_SLOT_PARTITIONS"
                    )
    _check_slot_partition_ownership(constant_agent_slots, AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP, slot_errors)

    op_defs, sig_rules, lhs_set = build_opcode_rule_table(ms_dir)
    op_errors: List[str] = []
    op_warnings: List[str] = []
    total_ops_checked = 0
    total_blocks_checked = 0
    agent_slots_used: Dict[int, Set[str]] = {}
    temp_a_slots_used: Dict[int, Set[str]] = {}

    def scan_block(ops, ctx: str):
        nonlocal total_ops_checked, total_blocks_checked
        total_blocks_checked += 1
        total_ops_checked += check_operation_block(
            ops=ops,
            ctx=ctx,
            op_defs=op_defs,
            sig_rules=sig_rules,
            lhs_set=lhs_set,
            op_errors=op_errors,
            check_symbol_cb=check_symbol_ref,
            agent_slots_used=agent_slots_used,
            temp_a_slots_used=temp_a_slots_used,
            trp_temp_array_a_int=trp_temp_array_a,
        )

    for sname, sbody in scripts:
        scan_block(sbody, f"script_{sname}")
    for mt in mission_templates:
        for tidx, trig in enumerate(mt[5]):
            if isinstance(trig, tuple) and len(trig) >= 5:
                scan_block(trig[3], f"mt_{mt[0]}:trig_{tidx}:cond")
                scan_block(trig[4], f"mt_{mt[0]}:trig_{tidx}:body")
    for gm in game_menus:
        scan_block(gm[4], f"menu_{gm[0]}:body")
        for opt in gm[5]:
            scan_block(opt[1], f"menu_{gm[0]}:{opt[0]}:cond")
            scan_block(opt[3], f"menu_{gm[0]}:{opt[0]}:conseq")
    for dlg in dialogs:
        scan_block(dlg[2], f"dialog:{dlg[1]}:cond")
        scan_block(dlg[5], f"dialog:{dlg[1]}:conseq")
    for tidx, t in enumerate(triggers):
        scan_block(t[3], f"trigger_{tidx}:cond")
        scan_block(t[4], f"trigger_{tidx}:body")
    for stidx, st in enumerate(simple_triggers):
        scan_block(st[1], f"simple_trigger_{stidx}:body")
    for pr in presentations:
        for tidx, tr in enumerate(pr[3]):
            scan_block(tr[1], f"prsnt_{pr[0]}:trig_{tidx}")
    for tb in tableaus:
        scan_block(tb[9], f"tableau_{tb[0]}")
    for itm in items:
        if len(itm) > 8 and isinstance(itm[8], (list, tuple)):
            for tidx, tr in enumerate(itm[8]):
                if isinstance(tr, (list, tuple)) and len(tr) >= 2 and isinstance(tr[1], (list, tuple)):
                    scan_block(tr[1], f"item_{itm[0]}:trig_{tidx}")
    for spr in scene_props:
        if len(spr) > 4 and isinstance(spr[4], (list, tuple)):
            for tidx, tr in enumerate(spr[4]):
                if isinstance(tr, (list, tuple)) and len(tr) >= 2 and isinstance(tr[1], (list, tuple)):
                    scan_block(tr[1], f"spr_{spr[0]}:trig_{tidx}")

    l2_res = make_check_result(
        "layer2_cross_module_reference_audit",
        checked=ref_checked,
        errors=ref_errors,
        warnings=ref_warnings,
        extra={"references_by_prefix": ref_counts_by_prefix, "carriers_scanned": 10},
    )
    (reports_dir / "reference_audit.json").write_text(
        json.dumps(l2_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    layer_results.append(l2_res)
    all_errors.extend(ref_errors)
    all_warnings.extend(ref_warnings)

    unregistered_agent_slots: List[int] = []
    for s_no, callers in sorted(agent_slots_used.items()):
        if not any(lo <= s_no <= hi for lo, hi in AGENT_SLOT_PARTITIONS.values()):
            unregistered_agent_slots.append(s_no)
            slot_errors.append(
                f"[Unregistered Agent Slot] Agent slot {s_no} used in {sorted(callers)[:3]} is outside AGENT_SLOT_PARTITIONS"
            )

    unregistered_temp_a_slots: List[int] = []
    for s_no, callers in sorted(temp_a_slots_used.items()):
        if not any(lo <= s_no <= hi for lo, hi in TEMP_ARRAY_A_PARTITIONS.values()):
            unregistered_temp_a_slots.append(s_no)
            slot_errors.append(
                f"[Unregistered trp_temp_array_a Slot] Slot {s_no} used in {sorted(callers)[:3]} is outside TEMP_ARRAY_A_PARTITIONS"
            )

    slot_checked_count = (
        len(AGENT_SLOT_PARTITIONS)
        + len(TEMP_ARRAY_A_PARTITIONS)
        + len(constant_agent_slots)
        + len(agent_slots_used)
        + len(temp_a_slots_used)
    )
    l3_res = make_check_result(
        "layer3_static_slot_partition_audit",
        checked=slot_checked_count,
        errors=slot_errors,
        warnings=slot_warnings,
        extra={
            "constant_agent_slots_checked": len(constant_agent_slots),
            "unregistered_constant_agent_slots": unregistered_constant_agent_slots,
            "agent_slots_used_in_code": sorted(agent_slots_used.keys()),
            "temp_array_a_slots_used_in_code": sorted(temp_a_slots_used.keys()),
            "unregistered_agent_slots": unregistered_agent_slots,
            "unregistered_temp_array_a_slots": unregistered_temp_a_slots,
        },
    )
    (reports_dir / "slot_audit.json").write_text(
        json.dumps(l3_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    layer_results.append(l3_res)
    all_errors.extend(slot_errors)
    all_warnings.extend(slot_warnings)

    l4_res = make_check_result(
        "layer4_opcode_control_flow_and_typing",
        checked=total_ops_checked,
        errors=op_errors,
        warnings=op_warnings,
        extra={
            "total_opcodes_in_rule_table": len(sig_rules),
            "typed_opcodes_enforced": len(TYPED_OPCODE_ARG_PREFIXES),
            "blocks_balance_checked": total_blocks_checked,
            "carriers_scanned": 10,
        },
    )
    layer_results.append(l4_res)
    all_errors.extend(op_errors)
    all_warnings.extend(op_warnings)

    # ==========================================================================
    # LAYER 5: Full-Build BRF Mesh & Audio File Integrity
    # ==========================================================================
    res_errors: List[str] = []
    res_warnings: List[str] = []
    brf_files_checked = 0
    brf_files_parsed = 0
    meshes_checked = 0
    sounds_checked = 0
    res_skipped = 0

    res_dir = lab_dir / "Resource"
    common_res_dir = game_dir / "CommonRes"
    mod_sounds_dir = lab_dir / "Sounds"
    game_sounds_dir = game_dir / "Sounds"
    ini_path = lab_dir / "module.ini"

    if not ini_path.is_file():
        res_errors.append("[Missing module.ini] module.ini not found in repository root")
    else:
        ini_text = ini_path.read_text(encoding="utf-8", errors="ignore")
        mod_resources = re.findall(r"(?m)^\s*load_mod_resource\s*=\s*(\S+)", ini_text)
        common_resources = re.findall(r"(?m)^\s*load_resource\s*=\s*(\S+)", ini_text)

        if build_mode == "source-only":
            res_skipped = len(mod_resources) + len(sounds)
        else:
            # 5a) Exact case-sensitive Resource/*.brf presence
            if not res_dir.is_dir():
                res_errors.append("[Missing Resource Directory] full-build mode requires Resource/ directory")
            else:
                actual_brfs = {p.name for p in res_dir.iterdir() if p.is_file() and p.suffix.lower() == ".brf"}
                actual_brfs_lower = {n.lower(): n for n in actual_brfs}
                loaded_meshes: Set[str] = set()

                for brf_stem in mod_resources:
                    brf_files_checked += 1
                    brf_file = f"{brf_stem}.brf"
                    if brf_file not in actual_brfs:
                        if brf_file.lower() in actual_brfs_lower:
                            res_errors.append(
                                f"[Case-Sensitive BRF Mismatch] module.ini requests '{brf_file}', "
                                f"but Resource/ has '{actual_brfs_lower[brf_file.lower()]}'"
                            )
                        else:
                            res_errors.append(
                                f"[Missing BRF Resource] module.ini references '{brf_file}' missing from Resource/"
                            )
                    else:
                        try:
                            loaded_meshes |= parse_brf_mesh_names(res_dir / brf_file)
                            brf_files_parsed += 1
                        except Exception as exc:
                            res_errors.append(f"[Corrupt BRF] Resource/{brf_file}: {exc}")

                # 5b) Parse CommonRes/*.brf + implicit core BRFs, then reverse-validate all mesh names
                if common_res_dir.is_dir():
                    common_list = list(common_resources) + [
                        c for c in WARBAND_IMPLICIT_CORE_BRFS if c not in common_resources
                    ]
                    for brf_stem in common_list:
                        brf_path = common_res_dir / f"{brf_stem}.brf"
                        if brf_path.is_file():
                            try:
                                loaded_meshes |= parse_brf_mesh_names(brf_path)
                                brf_files_parsed += 1
                            except Exception as exc:
                                res_errors.append(f"[Corrupt CommonRes BRF] {brf_path.name}: {exc}")

                    item_mesh_pairs = [
                        (it[0], m[0])
                        for it in items
                        if isinstance(it, (list, tuple)) and len(it) > 2 and isinstance(it[2], list)
                        for m in it[2]
                        if isinstance(m, (list, tuple)) and m and isinstance(m[0], str)
                    ]
                    psys_mesh_pairs = [
                        (ps[0], ps[2])
                        for ps in particle_systems
                        if isinstance(ps, (list, tuple)) and len(ps) > 2 and isinstance(ps[2], str)
                    ]
                    spr_mesh_pairs = [
                        (sp[0], sp[2])
                        for sp in scene_props
                        if isinstance(sp, (list, tuple)) and len(sp) > 2 and isinstance(sp[2], str)
                    ]
                    mm_mesh_pairs = [
                        (mm[0], mm[2])
                        for mm in meshes
                        if isinstance(mm, (list, tuple)) and len(mm) > 2 and isinstance(mm[2], str)
                    ]
                    meshes_checked += check_mesh_references_against_set("module_items", item_mesh_pairs, loaded_meshes, res_errors)
                    meshes_checked += check_mesh_references_against_set("module_particle_systems", psys_mesh_pairs, loaded_meshes, res_errors)
                    meshes_checked += check_mesh_references_against_set("module_scene_props", spr_mesh_pairs, loaded_meshes, res_errors)
                    meshes_checked += check_mesh_references_against_set("module_meshes", mm_mesh_pairs, loaded_meshes, res_errors)
                else:
                    res_skipped += len(items) + len(particle_systems) + len(scene_props) + len(meshes)

            # 5c) Case-sensitive audio file existence in <Mod>/Sounds + <Game>/Sounds
            # Note: `process_sounds.py` mutates `module_sounds.sounds` in-place (replacing filenames
            # with integer indices) when run earlier in `process_all.py`. If already mutated,
            # evaluate `module_sounds.py` in a fresh namespace to inspect the real audio filenames.
            if mod_sounds_dir.is_dir() or game_sounds_dir.is_dir():
                sounds_for_check = sounds
                has_str_samples = any(
                    isinstance(
                        (e[0] if isinstance(e, (list, tuple)) and e else e), str
                    )
                    for row in sounds
                    if isinstance(row, (list, tuple)) and len(row) >= 3 and isinstance(row[2], (list, tuple))
                    for e in row[2]
                )
                if not has_str_samples and (ms_dir / "module_sounds.py").is_file():
                    import runpy
                    sounds_for_check = runpy.run_path(str(ms_dir / "module_sounds.py")).get("sounds", [])
                sounds_checked = check_sound_files_against_dirs(
                    sounds_for_check, (mod_sounds_dir, game_sounds_dir), res_errors
                )
            else:
                res_skipped += len(sounds)

    l5_res = make_check_result(
        "layer5_brf_mesh_and_audio_asset_audit",
        checked=brf_files_checked + meshes_checked + sounds_checked,
        errors=res_errors,
        warnings=res_warnings,
        skipped=res_skipped,
        extra={
            "build_mode": build_mode,
            "brf_files_checked": brf_files_checked,
            "brf_files_parsed": brf_files_parsed,
            "mesh_references_verified": meshes_checked,
            "sound_files_verified": sounds_checked,
        },
    )
    (reports_dir / "resource_audit.json").write_text(
        json.dumps(l5_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    layer_results.append(l5_res)
    all_errors.extend(res_errors)
    all_warnings.extend(res_warnings)

    overall_status = "FAIL" if all_errors else ("WARN" if all_warnings else "PASS")
    summary_manifest = {
        "check": "sns_5_layer_build_validation",
        "status": overall_status,
        "build_mode": build_mode,
        "checked": sum(r["checked"] for r in layer_results),
        "failed": len(all_errors),
        "skipped": sum(r["skipped"] for r in layer_results),
        "warnings": len(all_warnings),
        "errors": all_errors,
        "layers": layer_results,
    }
    (reports_dir / "validation_summary.json").write_text(
        json.dumps(summary_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if all_errors:
        for e in all_errors:
            print(f"VALIDATION ERROR: {e}", file=sys.stderr, flush=True)
        raise SystemExit(1)

    print(
        f"[Validation] All 5 hard checks {overall_status} [mode={build_mode}] "
        f"(0 errors, {len(all_warnings)} warnings | "
        f"ops={total_ops_checked}, blocks={total_blocks_checked}, "
        f"brfs={brf_files_parsed}, meshes={meshes_checked}, sounds={sounds_checked})",
        flush=True,
    )
    return {"errors": all_errors, "warnings": all_warnings, "summary": summary_manifest}
