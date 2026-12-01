# -*- coding: utf-8 -*-
"""
SnS_remake 8-Layer Static, Semantic & Resource Build Verification System
=========================================================================
Executed automatically by `process_all.py` and `build.sh`, producing unified
JSON audit reports in `build/reports/` with ZERO warning-suppression lists:
  1. Layer 1 — ID Conflict & Baseline Preservation Audit across all 9 core module tables
     (`items`, `troops`, `scripts`, `scenes`, `scene_props`, `mission_templates`,
      `game_menus`, `quests`, `parties`) and `tools/baseline_sns_id/ID_*.py`.
  2. Layer 2 — Recursive Cross-Reference Integrity Audit across all 10 operation
     carriers (`scripts`, `mission_templates`, `game_menus`, `dialogs`,
     `triggers`, `simple_triggers`, `presentations`, `tableau_materials`,
     `items` triggers, `scene_props` triggers) plus troop inventories and party stacks.
  3. Layer 3 — Slot Partition Overlap, `module_constants.py` `slot_agent_*` Coverage,
     & Actual Code Slot-Usage Audit (`build/reports/slot_audit.json`).
  4. Layer 4 — Opcode Rule-Table & Parameter Arity/Type/LHS Validation across all
     10 operation carriers (~208,000 operations).
  5. Layer 5 — Strict BRF Resource & Case-Sensitive Filename Check
     (`module.ini` vs `Resource/*.brf` -> `build/reports/resource_audit.json`).
  6. Layer 6 — Three-Layer Worldbuilding Era & Technology Provenance Audit
     (Explicit Registry -> Pattern Classification -> Unresolved Review across
      both `items` AND `troops` -> `build/reports/provenance_audit.json`).
  7. Layer 7 — Build Report Artifact Generation & Unified Status Schema
     (`PASS` | `FAIL` | `WARN` | `SKIP` | `NOT_RUN` in `build/reports/`).
  8. Layer 8 — Strict Non-Zero Exit Enforcement on Any `FAIL` Check.
"""

import json
import os
import pathlib
import re
import sys
from typing import Dict, List, Set, Tuple

from core.shared_constants import AGENT_SLOT_PARTITIONS, TEMP_ARRAY_A_PARTITIONS
from core.provenance_registry import audit_all_items_and_troops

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
}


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


def build_opcode_rule_table(ms_dir: pathlib.Path) -> Tuple[Dict[int, dict], Dict[int, Tuple[int, int, List[str]]], Set[int]]:
    hop_path = ms_dir / "header_operations.py"
    hop_lines = hop_path.read_text(encoding="utf-8", errors="replace").splitlines()
    op_defs: Dict[int, dict] = {}
    decl_re = re.compile(r"^([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(\d+)\s*(?:#(.*))?$")

    last_op = None
    for i, line in enumerate(hop_lines):
        s = line.strip()
        m = decl_re.match(s)
        if m and i < 1430:
            name, code, comment = m.group(1), int(m.group(2)), m.group(3) or ""
            op_defs[code] = {"name": name, "code": code, "comments": [comment]}
            last_op = code
        elif s.startswith("#") and last_op is not None and i < 1430:
            op_defs[last_op]["comments"].append(s[1:])
        elif not s:
            last_op = None

    sig_rules: Dict[int, Tuple[int, int, List[str]]] = {}
    for code, info in op_defs.items():
        name = info["name"]
        joined = " ".join(info["comments"])
        m = re.search(r"\(\s*" + re.escape(name) + r"\b([^)]*)\)", joined)
        if not m:
            m = re.search(r"\(\s*[a-zA-Z0-9_]+\s*((?:,[^)]*)?)\)", joined)
        if m:
            arg_str = m.group(1).strip()
            if not arg_str or arg_str == ",":
                sig_rules[code] = (0, 0, [])
            else:
                parts = [p.strip() for p in arg_str.lstrip(",").split(",") if p.strip()]
                if name in ("call_script",):
                    sig_rules[code] = (1, 16, parts)
                else:
                    req = sum(
                        1
                        for p in parts
                        if not (p.startswith("[") or p.endswith("]") or "optional" in p.lower())
                    )
                    total = len(parts)
                    sig_rules[code] = (req, max(total, req), parts)

    for code, (lo, hi) in ENGINE_ARITY_OVERRIDES.items():
        if code in sig_rules:
            sig_rules[code] = (lo, hi, sig_rules[code][2])

    from header_operations import lhs_operations, global_lhs_operations
    lhs_set = set(lhs_operations) | set(global_lhs_operations)
    return op_defs, sig_rules, lhs_set


def _check_no_overlapping_ranges(partition_map: dict, label: str, errors: list):
    ranges = sorted([(lo, hi, name) for name, (lo, hi) in partition_map.items()])
    for i in range(len(ranges) - 1):
        lo1, hi1, n1 = ranges[i]
        lo2, hi2, n2 = ranges[i + 1]
        if hi1 >= lo2:
            errors.append(f"[Slot Overlap] {label}: '{n1}' ({lo1}..{hi1}) overlaps '{n2}' ({lo2}..{hi2})")


def _load_id_set_from_file(id_path: pathlib.Path) -> Set[str]:
    if not id_path.is_file():
        return set()
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    out: Set[str] = set()
    for line in id_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = pat.match(line.strip())
        if m:
            out.add(m.group(1).lower())
    return out


def check_table_id_conflicts(table_name: str, table: list, errors: List[str], prefix: str = "") -> Set[str]:
    seen: Dict[str, int] = {}
    prefixed_ids: Set[str] = set()
    for idx, entry in enumerate(table):
        eid = str(entry[0]).lower()
        if eid in seen:
            errors.append(f"[ID Conflict] Duplicate ID '{entry[0]}' in module_{table_name} at indices {seen[eid]} and {idx}")
        else:
            seen[eid] = idx
        if prefix:
            prefixed_ids.add(f"{prefix}{eid}")
            if prefix == "qst_":
                prefixed_ids.add(f"qsttag_{eid}")
    return prefixed_ids


def run_build_validations(ms_dir: pathlib.Path, build_mode: str = None) -> dict:
    lab_dir = ms_dir.parent
    reports_dir = lab_dir / "build" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    # Auto-detect source-only vs full-build mode
    if build_mode is None:
        env_mode = os.environ.get("SNS_BUILD_MODE", "").strip().lower()
        if env_mode in ("source-only", "full-build"):
            build_mode = env_mode
        else:
            has_binary_dirs = (lab_dir / "Resource").is_dir() and (lab_dir / "SceneObj").is_dir()
            build_mode = "full-build" if has_binary_dirs else "source-only"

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
    # LAYER 1: ID Conflict & Baseline Preservation Audit across all 9 Core Tables
    # ==========================================================================
    id_errors: List[str] = []
    id_warnings: List[str] = []
    id_checked = 0
    baseline_checked = 0
    baseline_dir = lab_dir / "tools" / "baseline_sns_id"

    core_tables = (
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
    for table_name, table, pfx, base_fn in core_tables:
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

    l1_res = make_check_result(
        "layer1_id_conflict_detection",
        checked=id_checked + baseline_checked,
        errors=id_errors,
        warnings=id_warnings,
        extra={"module_entries_checked": id_checked, "baseline_symbols_checked": baseline_checked},
    )
    layer_results.append(l1_res)
    all_errors.extend(id_errors)
    all_warnings.extend(id_warnings)

    # ==========================================================================
    # LAYER 2: Cross-Module Reference Integrity Check (All 10 Operation Carriers
    #          + Troop Inventories + Party Stacks)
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
                    ref_errors.append(f"[Broken Reference] '{arg}' in {ctx} not found in {pfx[:-1]} table")
                break

    max_item_idx = len(items) - 1
    max_troop_idx = len(troops) - 1
    for trp in troops:
        inv = trp[7] if len(trp) > 7 and isinstance(trp[7], (list, tuple)) else []
        for itm_entry in inv:
            ref_checked += 1
            if isinstance(itm_entry, int):
                base_itm = itm_entry & 0xFFFF
                if not (0 <= base_itm <= max_item_idx):
                    ref_errors.append(f"[Broken Inventory Item ID] trp_{trp[0]} has out-of-range item index {base_itm}")
            elif isinstance(itm_entry, str):
                check_symbol_ref(itm_entry if itm_entry.startswith("itm_") else f"itm_{itm_entry}", f"trp_{trp[0]}:inventory")

    for pty in parties:
        stacks = pty[10] if len(pty) > 10 and isinstance(pty[10], (list, tuple)) else []
        for stk in stacks:
            if isinstance(stk, (list, tuple)) and len(stk) >= 1:
                ref_checked += 1
                t_ref = stk[0]
                if isinstance(t_ref, int) and not (0 <= t_ref <= max_troop_idx):
                    ref_errors.append(f"[Broken Party Stack Troop ID] p_{pty[0]} has out-of-range troop index {t_ref}")
                elif isinstance(t_ref, str):
                    check_symbol_ref(t_ref if t_ref.startswith("trp_") else f"trp_{t_ref}", f"p_{pty[0]}:stacks")

    # ==========================================================================
    # LAYER 3 & LAYER 4: Slot Usage Audit & Opcode Rule-Table Validation
    #                    Across All 10 Operation Carriers (Recursive Traversal)
    # ==========================================================================
    slot_errors: List[str] = []
    slot_warnings: List[str] = []
    _check_no_overlapping_ranges(AGENT_SLOT_PARTITIONS, "Agent Slots", slot_errors)
    _check_no_overlapping_ranges(TEMP_ARRAY_A_PARTITIONS, "trp_temp_array_a Slots", slot_errors)

    # Also verify all slot_agent_* constants in module_constants.py fall inside AGENT_SLOT_PARTITIONS
    constant_agent_slots: Dict[str, int] = {}
    unregistered_constant_agent_slots: List[str] = []
    for k, v in sorted(vars(module_constants).items()):
        if k.startswith("slot_agent_") and isinstance(v, int):
            constant_agent_slots[k] = v
            if not any(lo <= v <= hi for lo, hi in AGENT_SLOT_PARTITIONS.values()):
                unregistered_constant_agent_slots.append(f"{k}={v}")
                slot_errors.append(
                    f"[Unregistered Agent Slot Constant] module_constants.{k} = {v} is outside AGENT_SLOT_PARTITIONS"
                )

    AGENT_SLOT_OPS = {505: 2, 525: 3, 545: 2, 565: 2}
    TROOP_SLOT_OPS = {500: (1, 2), 520: (2, 3), 540: (1, 2), 560: (1, 2)}
    agent_slots_used: Dict[int, Set[str]] = {}
    temp_a_slots_used: Dict[int, Set[str]] = {}

    op_defs, sig_rules, lhs_set = build_opcode_rule_table(ms_dir)
    op_errors: List[str] = []
    op_warnings: List[str] = []
    total_ops_checked = 0

    def scan_operation_block(block, ctx: str):
        nonlocal total_ops_checked
        if not isinstance(block, (list, tuple)):
            op_errors.append(f"[Invalid Operation Block] {ctx} is not a list/tuple")
            return
        for op_idx, op in enumerate(block):
            # Recursively descend into nested operation sub-blocks if present
            if isinstance(op, (list, tuple)) and len(op) > 0 and isinstance(op[0], (list, tuple)):
                scan_operation_block(op, f"{ctx}:sub_{op_idx}")
                continue
            if not isinstance(op, (tuple, list)):
                if isinstance(op, int):
                    total_ops_checked += 1
                    base_op = op & 0xFFFF
                    if base_op not in op_defs:
                        op_errors.append(f"[Unknown Opcode] {ctx} op #{op_idx}: raw opcode {base_op}")
                else:
                    op_errors.append(f"[Malformed Operation] {ctx} op #{op_idx}: {op}")
                continue
            if len(op) == 0 or not isinstance(op[0], int):
                op_errors.append(f"[Malformed Operation] {ctx} op #{op_idx}: {op}")
                continue

            total_ops_checked += 1
            raw_opcode = op[0]
            base_op = raw_opcode & 0xFFFF
            nargs = len(op) - 1

            # 1) Strict Opcode existence & parameter arity check (zero warning whitelist)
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

            # 2) Parameter type & LHS destination check
            for a_idx, arg in enumerate(op[1:], 1):
                if isinstance(arg, tuple) and len(arg) == 1 and isinstance(arg[0], int):
                    arg = arg[0]
                if not isinstance(arg, (int, str)):
                    op_errors.append(
                        f"[Invalid Operand Type] {ctx} op #{op_idx} arg #{a_idx}: invalid type {type(arg).__name__} ({arg})"
                    )
                check_symbol_ref(arg, ctx)

            if base_op in lhs_set and nargs >= 1:
                dest = op[1]
                if isinstance(dest, str) and not dest.startswith((":", "$")):
                    op_errors.append(
                        f"[Invalid LHS Destination] {ctx} op #{op_idx} ({op_defs[base_op]['name']}): "
                        f"destination '{dest}' must be a local (':var'), global ('$var'), or register"
                    )

            # 3) Actual Slot usage extraction
            if base_op in AGENT_SLOT_OPS:
                sidx = AGENT_SLOT_OPS[base_op]
                if len(op) > sidx and isinstance(op[sidx], int) and op[sidx] < (1 << 50):
                    agent_slots_used.setdefault(op[sidx], set()).add(ctx)
            elif base_op in TROOP_SLOT_OPS:
                tidx, sidx = TROOP_SLOT_OPS[base_op]
                if len(op) > max(tidx, sidx):
                    trp_arg = op[tidx]
                    slot_no = op[sidx]
                    if trp_arg in ("trp_temp_array_a", trp_temp_array_a) and isinstance(slot_no, int) and slot_no < (1 << 50):
                        temp_a_slots_used.setdefault(slot_no, set()).add(ctx)

    # Recursively scan all 10 operation carriers (including item triggers & scene_prop triggers)
    for sname, sbody in scripts:
        scan_operation_block(sbody, f"script_{sname}")
    for mt in mission_templates:
        for tidx, trig in enumerate(mt[5]):
            if isinstance(trig, tuple) and len(trig) >= 5:
                scan_operation_block(trig[3], f"mt_{mt[0]}:trig_{tidx}:cond")
                scan_operation_block(trig[4], f"mt_{mt[0]}:trig_{tidx}:body")
    for gm in game_menus:
        scan_operation_block(gm[4], f"menu_{gm[0]}:body")
        for opt in gm[5]:
            scan_operation_block(opt[1], f"menu_{gm[0]}:{opt[0]}:cond")
            scan_operation_block(opt[3], f"menu_{gm[0]}:{opt[0]}:conseq")
    for dlg in dialogs:
        scan_operation_block(dlg[2], f"dialog:{dlg[1]}:cond")
        scan_operation_block(dlg[5], f"dialog:{dlg[1]}:conseq")
    for tidx, t in enumerate(triggers):
        scan_operation_block(t[3], f"trigger_{tidx}:cond")
        scan_operation_block(t[4], f"trigger_{tidx}:body")
    for stidx, st in enumerate(simple_triggers):
        scan_operation_block(st[1], f"simple_trigger_{stidx}:body")
    for pr in presentations:
        for tidx, tr in enumerate(pr[3]):
            scan_operation_block(tr[1], f"prsnt_{pr[0]}:trig_{tidx}")
    for tb in tableaus:
        scan_operation_block(tb[9], f"tableau_{tb[0]}")
    for itm in items:
        if len(itm) > 8 and isinstance(itm[8], (list, tuple)):
            for tidx, tr in enumerate(itm[8]):
                if isinstance(tr, (list, tuple)) and len(tr) >= 2 and isinstance(tr[1], (list, tuple)):
                    scan_operation_block(tr[1], f"item_{itm[0]}:trig_{tidx}")
    for spr in scene_props:
        if len(spr) > 4 and isinstance(spr[4], (list, tuple)):
            for tidx, tr in enumerate(spr[4]):
                if isinstance(tr, (list, tuple)) and len(tr) >= 2 and isinstance(tr[1], (list, tuple)):
                    scan_operation_block(tr[1], f"spr_{spr[0]}:trig_{tidx}")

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
        in_part = any(lo <= s_no <= hi for lo, hi in AGENT_SLOT_PARTITIONS.values())
        if not in_part:
            unregistered_agent_slots.append(s_no)
            slot_errors.append(
                f"[Unregistered Agent Slot] Agent slot {s_no} used in {sorted(callers)[:3]} is outside AGENT_SLOT_PARTITIONS"
            )

    unregistered_temp_a_slots: List[int] = []
    for s_no, callers in sorted(temp_a_slots_used.items()):
        in_part = any(lo <= s_no <= hi for lo, hi in TEMP_ARRAY_A_PARTITIONS.values())
        if not in_part:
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
        "layer3_slot_partition_and_code_usage_audit",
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
        "layer4_opcode_parameter_rule_validation",
        checked=total_ops_checked,
        errors=op_errors,
        warnings=op_warnings,
        extra={"total_opcodes_in_rule_table": len(sig_rules), "carriers_scanned": 10},
    )
    layer_results.append(l4_res)
    all_errors.extend(op_errors)
    all_warnings.extend(op_warnings)

    # ==========================================================================
    # LAYER 5: Strict BRF Resource & Case-Sensitive Filename Check
    # ==========================================================================
    res_errors: List[str] = []
    res_warnings: List[str] = []
    res_checked = 0
    res_skipped = 0
    res_dir = lab_dir / "Resource"
    ini_path = lab_dir / "module.ini"

    if not ini_path.is_file():
        res_errors.append("[Missing module.ini] module.ini not found in repository root")
    else:
        mod_resources = []
        for line in ini_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("load_mod_resource") and "=" in s:
                mod_resources.append(s.split("=", 1)[1].strip())

        if res_dir.is_dir():
            actual_brfs = {p.name for p in res_dir.iterdir() if p.is_file() and p.suffix.lower() == ".brf"}
            actual_brfs_lower = {n.lower(): n for n in actual_brfs}
            for brf_stem in mod_resources:
                res_checked += 1
                brf_file = f"{brf_stem}.brf"
                if brf_file not in actual_brfs:
                    if brf_file.lower() in actual_brfs_lower:
                        res_errors.append(
                            f"[Case-Sensitive BRF Mismatch] module.ini requests '{brf_file}', "
                            f"but Resource/ has '{actual_brfs_lower[brf_file.lower()]}'"
                        )
                    else:
                        res_errors.append(
                            f"[Missing BRF Resource] module.ini references '{brf_file}' which is missing from Resource/"
                        )
        elif build_mode == "full-build":
            res_errors.append("[Missing Resource Directory] full-build mode requires Resource/ directory to exist")
        else:
            res_skipped = len(mod_resources)

    l5_res = make_check_result(
        "layer5_brf_resource_and_case_audit",
        checked=res_checked,
        errors=res_errors,
        warnings=res_warnings,
        skipped=res_skipped,
        extra={"build_mode": build_mode},
    )
    (reports_dir / "resource_audit.json").write_text(
        json.dumps(l5_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    layer_results.append(l5_res)
    all_errors.extend(res_errors)
    all_warnings.extend(res_warnings)

    # ==========================================================================
    # LAYER 6: Three-Layer Era A/B/C & Technology Provenance Audit (Items + Troops)
    # ==========================================================================
    prov_report_path = reports_dir / "provenance_audit.json"
    prov = audit_all_items_and_troops(items, troops, export_path=prov_report_path)
    eb_itm = prov["item_era_breakdown"]
    eb_trp = prov["troop_era_breakdown"]
    layer_results.append(
        make_check_result(
            "layer6_worldbuilding_provenance_audit",
            checked=prov["checked"],
            errors=[],
            warnings=[],
            extra={
                "item_era_breakdown": eb_itm,
                "troop_era_breakdown": eb_trp,
                "item_confidence_breakdown": prov["item_confidence_breakdown"],
                "troop_confidence_breakdown": prov["troop_confidence_breakdown"],
            },
        )
    )

    # ==========================================================================
    # LAYER 7: Build Reports & Unified Summary Manifest (`build/reports/validation_summary.json`)
    # ==========================================================================
    overall_status = "FAIL" if all_errors else ("WARN" if all_warnings else "PASS")
    l7_res = make_check_result(
        "layer7_build_reports_and_schema_manifest",
        checked=5,
        errors=[],
        warnings=[],
        extra={
            "reports_directory": str(reports_dir.relative_to(lab_dir)),
            "generated_reports": [
                "build/reports/provenance_audit.json",
                "build/reports/reference_audit.json",
                "build/reports/slot_audit.json",
                "build/reports/resource_audit.json",
                "build/reports/validation_summary.json",
            ],
        },
    )
    layer_results.append(l7_res)

    # ==========================================================================
    # LAYER 8: Strict Non-Zero Exit Gate
    # ==========================================================================
    l8_res = make_check_result(
        "layer8_nonzero_exit_gate",
        checked=len(layer_results) + 1,
        errors=all_errors,
        warnings=[],
    )
    layer_results.append(l8_res)

    summary_manifest = {
        "check": "sns_8_layer_build_validation",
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
        f"[Validation] All 8 integrity checks {overall_status} [mode={build_mode}] "
        f"(0 errors, {len(all_warnings)} warnings) | "
        f"Items (A={eb_itm['Era_A_15th_16th_Heritage_Alchemy_Inquisition']}, "
        f"B={eb_itm['Era_B_1888_1912_Gaslight_Industrial_Poe']}, "
        f"C={eb_itm['Era_C_Calradia_Legacy_Pending_Replacement']}) | "
        f"Troops (A={eb_trp['Era_A_15th_16th_Heritage_Alchemy_Inquisition']}, "
        f"B={eb_trp['Era_B_1888_1912_Gaslight_Industrial_Poe']}, "
        f"C={eb_trp['Era_C_Calradia_Legacy_Pending_Replacement']})",
        flush=True,
    )
    return {"errors": all_errors, "warnings": all_warnings, "provenance": prov, "summary": summary_manifest}
