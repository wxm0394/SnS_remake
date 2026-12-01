#!/usr/bin/env python3
"""
M7a — SnS -> SnS_remake Scripts Migration.

Actions:
  1. Move `knight_6_21` ("Tartarus, The Black Pit") immediately after `knight_6_20`
     in `module_system/module_troops.py` so `trp_knight_6_1..trp_kingdom_1_pretender`
     is exact 21 K6 undead lords and `trp_knight_6_18..trp_knight_6_21` is exact 3 Fates.
  2. Add 4 single-op boolean troop slots (`slot_troop_sns_is_infected`..`much_grp`,
     slots 230..233, safely above formations_v5 & remapped SnS slots) to `module_constants.py`.
  3. Generate `module_system/sns_scripts.py` containing:
       - `sns_game_start_init_groups` (8 item bitmask groups + 4 troop boolean groups)
       - `sns_game_start_hook` (SnS occult food bonuses, K6 guards & lord slots)
       - 6 ported SnS-only scripts (`create_fac_6_hero_party`, `get_random_quest`,
         `cf_get_random_kingdom_hero_as_lover`, `update_tavern_travelers`,
         `update_tavern_minstels`, `start_kingdom_counsel_conversation`)
       - Modular `sns_*` hook scripts (`sns_game_get_skill_modifier_for_troop`,
         `sns_game_get_item_extra_text`, `sns_game_get_date_text`, `sns_initialize_npcs`,
         `sns_spawn_bandits`, `sns_party_calculate_loot`, `sns_update_booksellers`,
         `sns_set_items_for_tournament_town_19`, `sns_center_set_walker_override`,
         `sns_game_event_party_encounter` [M7a stub, populated in M7d]).
  4. Wire clean single-line `call_script` hooks + `sns_scripts` import into `module_scripts.py`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "module_system"
SNS = Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))
PLANS = ROOT / "plans" / "sns_migration"

sys.path.insert(0, str(ROOT / "tools"))
from sns_code_translator import SnSTranslator


def parse_sns_scripts() -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted((SNS / "scripts").glob("*.py")):
        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        cur = None
        buf: list[str] = []
        for ln in lines:
            m = re.match(r'^\s*\(\s*"([a-zA-Z0-9_]+)"\s*,\s*\[', ln)
            if m:
                if cur is not None:
                    out[cur] = "\n".join(buf)
                cur = m.group(1)
                buf = [ln]
            elif cur is not None:
                # Stop at closing `]),` at script indent level
                buf.append(ln)
                if re.match(r'^\s*\]\s*\)\s*,?\s*$', ln):
                    out[cur] = "\n".join(buf)
                    cur = None
                    buf = []
        if cur is not None:
            out[cur] = "\n".join(buf)
    return out


def extract_script_body(script_block: str) -> str:
    """Return inner operations lines between `("name", [` and closing `]),`."""
    lines = script_block.splitlines()
    # Drop first line `("name", [` and last line `]),`
    assert lines[0].lstrip().startswith('("'), f"Bad header: {lines[0]}"
    assert re.match(r'^\s*\]\s*\)\s*,?\s*$', lines[-1]), f"Bad footer: {lines[-1]}"
    return "\n".join(lines[1:-1])


def step1_move_knight_6_21() -> None:
    p = LAB / "module_troops.py"
    txt = p.read_text(encoding="utf-8")
    # Check if knight_6_21 is already right after knight_6_20
    pos20 = txt.find('["knight_6_20"')
    pos21 = txt.find('["knight_6_21"')
    pos_pret = txt.find('["kingdom_1_pretender"')
    assert pos20 != -1 and pos21 != -1 and pos_pret != -1, "Missing knight_6_20/21/pretender!"
    if pos20 < pos21 < pos_pret:
        print("Step 1: knight_6_21 already contiguous right after knight_6_20.")
        return

    # Extract the knight_6_21 entry line(s)
    m = re.search(r'(?m)^[ \t]*\["knight_6_21",.*?\]\s*,\s*(?:#[^\n]*)?\n', txt, re.S)
    assert m, "Could not regex-match knight_6_21 entry!"
    k21_block = m.group(0)
    # Remove from old location
    txt_no21 = txt[:m.start()] + txt[m.end():]
    # Insert immediately after knight_6_20 entry
    m20 = re.search(r'(?m)^[ \t]*\["knight_6_20",.*?\]\s*,\s*(?:#[^\n]*)?\n', txt_no21, re.S)
    assert m20, "Could not regex-match knight_6_20 entry!"
    new_txt = txt_no21[:m20.end()] + k21_block + txt_no21[m20.end():]
    p.write_text(new_txt, encoding="utf-8")
    print("Step 1: Moved knight_6_21 immediately after knight_6_20 (21 contiguous K6 lords).")


def step2_update_constants() -> None:
    p = LAB / "module_constants.py"
    txt = p.read_text(encoding="utf-8")
    marker = "# BEGIN SNS_TROOP_GROUP_SLOTS"
    if marker in txt:
        print("Step 2: slot_troop_sns_is_* constants already present.")
        return
    block = """
# BEGIN SNS_TROOP_GROUP_SLOTS (M7a — single-op boolean slots above formations_v5 & SnS remapped slots)
slot_troop_sns_is_infected    = 230  # trp_infected1..trp_plaguerats (2 troops)
slot_troop_sns_is_cultist_ldr = 231  # trp_bloodpreserverleader..trp_hades (5 troops)
slot_troop_sns_is_hareck_grp  = 232  # trp_constable_hareck..trp_guide (3 troops)
slot_troop_sns_is_much_grp    = 233  # trp_much..trp_swadian_recruit (135 troops)
# END SNS_TROOP_GROUP_SLOTS
"""
    p.write_text(txt.rstrip() + "\n" + block, encoding="utf-8")
    print("Step 2: Appended slot_troop_sns_is_* constants (230..233) to module_constants.py.")


def build_troop_group_members() -> dict[str, list[str]]:
    id_list: list[tuple[int, str]] = []
    for ln in (SNS / "ID_troops.py").read_text(encoding="utf-8").splitlines():
        m = re.match(r'^([A-Za-z0-9_]+)\s*=\s*(\d+)\s*$', ln.strip())
        if m:
            id_list.append((int(m.group(2)), m.group(1)))
    id_list.sort()
    names = [n for _, n in id_list]

    def slc(a: str, b: str) -> list[str]:
        return names[names.index(a):names.index(b)]

    return {
        "slot_troop_sns_is_infected": slc("trp_infected1", "trp_plaguerats"),
        "slot_troop_sns_is_cultist_ldr": slc("trp_bloodpreserverleader", "trp_hades"),
        "slot_troop_sns_is_hareck_grp": slc("trp_constable_hareck", "trp_guide"),
        "slot_troop_sns_is_much_grp": slc("trp_much", "trp_swadian_recruit"),
    }


def step3_generate_sns_scripts() -> None:
    tr = SnSTranslator()
    sns_s = parse_sns_scripts()

    # 3a. sns_game_start_init_groups
    ig = json.loads((PLANS / "item_groups.json").read_text(encoding="utf-8"))
    item_bits: dict[str, list[str]] = {}
    for grp_const, info in ig.items():
        if not any(r[1] == "is_between" for r in info.get("refs", [])):
            continue
        for itm in info["members"]:
            item_bits.setdefault(itm, []).append(grp_const)

    init_ops: list[str] = []
    for itm, grps in sorted(item_bits.items()):
        mask_expr = " | ".join(grps)
        init_ops.append(f'    (item_set_slot, "{itm}", slot_item_sns_group, {mask_expr}),')

    trp_groups = build_troop_group_members()
    for slot_const, members in trp_groups.items():
        init_ops.append(f"    # {slot_const} ({len(members)} troops)")
        for trp in members:
            init_ops.append(f'    (troop_set_slot, "{trp}", {slot_const}, 1),')

    # 3b. sns_game_start_hook
    food_bonuses = [
        ("itm_bonebread", 6), ("itm_eggs", 7), ("itm_raw_fish", 7),
        ("itm_milk", 10), ("itm_mulberries", 6), ("itm_grapes", 5),
        ("itm_vblood", 1), ("itm_wblood", 1), ("itm_blood", 1),
        ("itm_bloodwine", 13), ("itm_marshmallows", 4), ("itm_mumiyo", 19),
        ("itm_nog", 13), ("itm_bloodpudding", 11), ("itm_tea", 10),
        ("itm_coffee", 10), ("itm_meatpie", 8), ("itm_glogg", 12),
        ("itm_eyes", 1), ("itm_heart", 1), ("itm_brain", 1),
        ("itm_liver", 1), ("itm_entrails", 1), ("itm_flesh", 1),
        ("itm_skin", 1), ("itm_bones", 1), ("itm_corpse", 1),
        ("itm_horsecorpse", 1),
    ]
    gs_hook_ops = [
        '    (call_script, "script_sns_game_start_init_groups"),',
        '    # SnS occult & special food morale bonuses',
    ]
    for itm, bonus in food_bonuses:
        gs_hook_ops.append(f'    (item_set_slot, "{itm}", slot_item_food_bonus, {bonus}),')
    gs_hook_ops += [
        '    # SnS K6 Necropolis guard troops & knight_6_1..21 slots',
        '    (faction_set_slot, "fac_kingdom_6", slot_faction_prison_guard_troop, "trp_necro_prison_guard"),',
        '    (faction_set_slot, "fac_kingdom_6", slot_faction_castle_guard_troop, "trp_necro_castle_guard"),',
        '    (try_for_range, ":k6_lord", "trp_knight_6_1", "trp_kingdom_1_pretender"),',
        '      (troop_set_slot, ":k6_lord", slot_troop_original_faction, "fac_kingdom_6"),',
        '      (troop_set_slot, ":k6_lord", slot_troop_occupation, slto_kingdom_hero),',
        '      (try_begin),',
        '        (troop_slot_eq, ":k6_lord", slot_troop_wealth, 0),',
        '        (troop_set_slot, ":k6_lord", slot_troop_wealth, 6000),',
        '      (try_end),',
        '    (try_end),',
        '    (try_begin),',
        '      (troop_slot_eq, "trp_knight_6_21", slot_troop_banner_scene_prop, 0),',
        '      (troop_set_slot, "trp_knight_6_21", slot_troop_banner_scene_prop, "spr_banner_g16"),',
        '    (try_end),',
        '    # Initialize SnS calendar moonphase (1..8)',
        '    (assign, "$moonphase", 1),',
    ]

    # 3c. Port 6 SnS-only scripts
    ported_scripts_code: list[str] = []
    for sname in [
        "create_fac_6_hero_party",
        "get_random_quest",
        "cf_get_random_kingdom_hero_as_lover",
        "update_tavern_travelers",
        "update_tavern_minstels",
        "start_kingdom_counsel_conversation",
    ]:
        body = extract_script_body(sns_s[sname])
        if sname == "start_kingdom_counsel_conversation":
            body = body.replace('(assign, ":troop_no", 191),', '(assign, ":troop_no", "trp_swadian_sharpshooter"),')
        t_body = tr.translate_ops_block(body)
        ported_scripts_code.append(f'  ("{sname}", [\n{t_body}\n  ]),')

    # 3d. Modular sns_* hooks translated directly from SnS
    # 1) sns_game_get_skill_modifier_for_troop
    skill_body = tr.translate_ops_block(extract_script_body(sns_s["game_get_skill_modifier_for_troop"]))
    ported_scripts_code.append(f'  ("sns_game_get_skill_modifier_for_troop", [\n{skill_body}\n  ]),')

    # 2) sns_game_get_item_extra_text
    extra_txt_body = tr.translate_ops_block(extract_script_body(sns_s["game_get_item_extra_text"]))
    ported_scripts_code.append(f'  ("sns_game_get_item_extra_text", [\n{extra_txt_body}\n  ]),')

    # 3) sns_game_get_date_text
    date_body = tr.translate_ops_block(extract_script_body(sns_s["game_get_date_text"]))
    # Ensure moonphase defaults to 1 if 0 (before first daily trigger ticks)
    date_body = (
        '    (try_begin),\n'
        '      (le, "$moonphase", 0),\n'
        '      (assign, "$moonphase", 1),\n'
        '    (try_end),\n'
        + date_body
    )
    ported_scripts_code.append(f'  ("sns_game_get_date_text", [\n{date_body}\n  ]),')

    # 4) sns_initialize_npcs (npc17..npc34 only!)
    init_npcs_lines = extract_script_body(sns_s["initialize_npcs"]).splitlines()
    start_idx = next(i for i, ln in enumerate(init_npcs_lines) if '"trp_npc17"' in ln or 'trp_npc17' in ln)
    # Find end right after last trp_npc34 line
    end_idx = max(i for i, ln in enumerate(init_npcs_lines) if '"trp_npc34"' in ln or 'trp_npc34' in ln) + 1
    npc17_34_body = tr.translate_ops_block("\n".join(init_npcs_lines[start_idx:end_idx]))
    ported_scripts_code.append(f'  ("sns_initialize_npcs", [\n{npc17_34_body}\n  ]),')

    # 5) sns_spawn_bandits (River Styx Pirates)
    ported_scripts_code.append("""  ("sns_spawn_bandits", [
    (try_begin),
      (neg|eq, "$pnopirates", 1),
      (neg|eq, "$whaledone", 1),
      (store_num_parties_of_template, ":num_parties", "pt_riverstyxpirates"),
      (lt, ":num_parties", 3),
      (store_random, ":spawn_point", 2),
      (val_add, ":spawn_point", "p_sea_raider_spawn_point_1"),
      (set_spawn_radius, 25),
      (spawn_around_party, ":spawn_point", "pt_riverstyxpirates"),
    (try_end),
  ]),""")

    # 6) sns_party_calculate_loot (4 SnS boss artifact drops)
    ported_scripts_code.append("""  ("sns_party_calculate_loot", [
    (try_begin),
      (troop_slot_eq, "trp_temp_troop", slot_troop_sns_khanfist_dropped, 2),
      (troop_add_item, "trp_temp_troop", "itm_khanfist", 0),
      (troop_set_slot, "trp_temp_troop", slot_troop_sns_khanfist_dropped, 1),
    (try_end),
    (try_begin),
      (troop_slot_eq, "trp_temp_troop", slot_troop_sns_hadesrobe_dropped, 2),
      (troop_add_item, "trp_temp_troop", "itm_hadesrobe", 0),
      (troop_set_slot, "trp_temp_troop", slot_troop_sns_hadesrobe_dropped, 1),
    (try_end),
    (try_begin),
      (troop_slot_eq, "trp_temp_troop", slot_troop_sns_infinitystone_dropped, 2),
      (troop_add_item, "trp_temp_troop", "itm_book_infinitystone", 0),
      (troop_set_slot, "trp_temp_troop", slot_troop_sns_infinitystone_dropped, 1),
    (try_end),
    (try_begin),
      (troop_slot_eq, "trp_temp_troop", slot_troop_sns_mummydagger_dropped, 2),
      (troop_add_item, "trp_temp_troop", "itm_mummydagger", 0),
      (troop_set_slot, "trp_temp_troop", slot_troop_sns_mummydagger_dropped, 1),
    (try_end),
  ]),""")

    # 7) sns_update_booksellers (trp_alchemist + trp_tarot_reader_1 with $Mopsus check)
    ported_scripts_code.append("""  ("sns_update_booksellers", [
    (store_random_in_range, ":town_no", "p_town_1", "p_town_19"),
    (party_set_slot, ":town_no", slot_center_tavern_bookseller, "trp_alchemist"),
    (try_begin),
      (neq, "$Mopsus", 1),
      (store_random_in_range, ":town_no", "p_town_1", "p_town_19"),
      (party_set_slot, ":town_no", slot_center_tavern_bookseller, "trp_tarot_reader_1"),
    (try_end),
  ]),""")

    # 8) sns_set_items_for_tournament_town_19
    tourn_lines = extract_script_body(sns_s["set_items_for_tournament"]).splitlines()
    t19_idx = next(i for i, ln in enumerate(tourn_lines) if '(eq, "$current_town", p_town_19)' in ln)
    # Grab param reads (lines 0..12) + town_19 branch
    t19_header = "\n".join(tourn_lines[:13])
    # Extract inside the (else_try) (eq, "$current_town", p_town_19) ... up to matching (try_end)
    t19_branch = "\n".join(tourn_lines[t19_idx + 1:-2])  # drop trailing (try_end) of outer try_begin and outer try_for_range? Let's verify exact lines!
    # Safer: wrap full translated SnS set_items_for_tournament body!
    t19_full = tr.translate_ops_block("\n".join(tourn_lines))
    ported_scripts_code.append(f'  ("sns_set_items_for_tournament_town_19", [\n{t19_full}\n  ]),')

    # 9) sns_center_set_walker_override
    ported_scripts_code.append("""  ("sns_center_set_walker_override", [
    (store_script_param, ":center_no", 1),
    (assign, reg0, -1),
    (try_begin),
      (eq, ":center_no", "p_village_41"),
      (store_random_in_range, ":r", 0, 2),
      (try_begin),
        (eq, ":r", 0),
        (assign, reg0, "trp_infected1walker"),
      (else_try),
        (assign, reg0, "trp_infected2walker"),
      (try_end),
    (else_try),
      (eq, ":center_no", "p_town_19"),
      (try_begin),
        (eq, "$background_answer_4", cb4_futurist),
        (assign, reg0, "trp_irongolembleak_walker"),
      (else_try),
        (assign, reg0, "trp_necro_walker"),
      (try_end),
    (try_end),
  ]),""")

    # 10) sns_game_event_party_encounter (M7a stub; M7d wires the 15 SnS menu jumps)
    ported_scripts_code.append("""  ("sns_game_event_party_encounter", [
    # BEGIN SNS_ENCOUNTER_DISPATCH (populated in M7d once SnS menus exist)
    (assign, reg0, 0),
    # END SNS_ENCOUNTER_DISPATCH
  ]),""")

    header = """# -*- coding: utf-8 -*-
# Auto-generated by tools/sns_m7a_apply_scripts.py (M7a)
# Modular Solid & Shade scripts and hooks for SnS_remake (Warband 1.174 trunk).

from header_common import *
from header_operations import *
from module_constants import *
from header_parties import *
from header_skills import *
from header_mission_templates import *
from header_items import *
from header_triggers import *
from header_terrain_types import *
from header_music import *
from header_map_icons import *
from ID_animations import *

sns_scripts = [
  ("sns_game_start_init_groups", [
""" + "\n".join(init_ops) + """
  ]),

  ("sns_game_start_hook", [
""" + "\n".join(gs_hook_ops) + """
  ]),

""" + "\n\n".join(ported_scripts_code) + "\n]\n"

    out_path = LAB / "sns_scripts.py"
    out_path.write_text(header, encoding="utf-8")
    print(f"Step 3: Generated {out_path} ({len(header.splitlines())} lines). Translator stats: {tr.stats}")


def step4_hook_module_scripts() -> None:
    p = LAB / "module_scripts.py"
    txt = p.read_text(encoding="utf-8")

    def replace_once(old: str, new: str, label: str) -> None:
        nonlocal txt
        if new in txt:
            print(f"  [skip already hooked] {label}")
            return
        cnt = txt.count(old)
        assert cnt == 1, f"[{label}] Expected 1 occurrence, found {cnt} for anchor:\n{old[:160]}"
        txt = txt.replace(old, new, 1)
        print(f"  [hooked] {label}")

    # 1. game_start -> call sns_game_start_hook at very end
    replace_once(
        '      (try_for_range, ":party_no", centers_begin, centers_end),\n'
        '        (party_set_note_available, ":party_no", 1),\n'
        '      (try_end),\n',
        '      (try_for_range, ":party_no", centers_begin, centers_end),\n'
        '        (party_set_note_available, ":party_no", 1),\n'
        '      (try_end),\n'
        '      # [SnS M7a] init item/troop groups, occult food bonuses, K6 guards/lords\n'
        '      (call_script, "script_sns_game_start_hook"),\n',
        "game_start",
    )

    # 2. initialize_npcs -> call sns_initialize_npcs at end
    replace_once(
        '        (try_for_range, ":pretender", pretenders_begin, pretenders_end),\n'
        '            (troop_set_slot, ":pretender", slot_lord_reputation_type, lrep_none),\n'
        '        (try_end),\n'
        '#Rebellion changes end\n',
        '        (try_for_range, ":pretender", pretenders_begin, pretenders_end),\n'
        '            (troop_set_slot, ":pretender", slot_lord_reputation_type, lrep_none),\n'
        '        (try_end),\n'
        '        # [SnS M7a] initialize SnS companions npc17..npc34\n'
        '        (call_script, "script_sns_initialize_npcs"),\n'
        '#Rebellion changes end\n',
        "initialize_npcs",
    )

    # 3. game_get_skill_modifier_for_troop -> delegate to sns_game_get_skill_modifier_for_troop
    m_skl = re.search(
        r'(\("game_get_skill_modifier_for_troop",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_skl, "game_get_skill_modifier_for_troop not found!"
    if "script_sns_game_get_skill_modifier_for_troop" not in m_skl.group(2):
        new_skl = (
            m_skl.group(1)
            + '\n    (store_script_param, ":troop_no", 1),\n'
            + '    (store_script_param, ":skill_no", 2),\n'
            + '    # [SnS M7a] SnS full skill modifier table (includes Native 3 reference books + occult relics)\n'
            + '    (call_script, "script_sns_game_get_skill_modifier_for_troop", ":troop_no", ":skill_no"),\n'
            + m_skl.group(3)
        )
        txt = txt[:m_skl.start()] + new_skl + txt[m_skl.end():]
        print("  [hooked] game_get_skill_modifier_for_troop")
    else:
        print("  [skip already hooked] game_get_skill_modifier_for_troop")

    # 4. game_get_item_extra_text -> delegate to sns_game_get_item_extra_text
    m_itx = re.search(
        r'(\("game_get_item_extra_text",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_itx, "game_get_item_extra_text not found!"
    if "script_sns_game_get_item_extra_text" not in m_itx.group(2):
        new_itx = (
            m_itx.group(1)
            + '\n    (store_script_param, ":item_no", 1),\n'
            + '    (store_script_param, ":extra_text_id", 2),\n'
            + '    (store_script_param, ":item_modifier", 3),\n'
            + '    # [SnS M7a] SnS full item tooltip table (includes food/books + bitmask-safe occult tooltips)\n'
            + '    (call_script, "script_sns_game_get_item_extra_text", ":item_no", ":extra_text_id", ":item_modifier"),\n'
            + m_itx.group(3)
        )
        txt = txt[:m_itx.start()] + new_itx + txt[m_itx.end():]
        print("  [hooked] game_get_item_extra_text")
    else:
        print("  [skip already hooked] game_get_item_extra_text")

    # 5. game_get_date_text -> delegate to sns_game_get_date_text
    m_dt = re.search(
        r'(\("game_get_date_text",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_dt, "game_get_date_text not found!"
    if "script_sns_game_get_date_text" not in m_dt.group(2):
        new_dt = (
            m_dt.group(1)
            + '\n    (store_script_param_1, ":unused"),\n'
            + '    (store_script_param_2, ":num_hours"),\n'
            + '    # [SnS M7a] SnS Friday Oct 13 1313/1413 + 8-moonphase calendar\n'
            + '    (call_script, "script_sns_game_get_date_text", ":unused", ":num_hours"),\n'
            + m_dt.group(3)
        )
        txt = txt[:m_dt.start()] + new_dt + txt[m_dt.end():]
        print("  [hooked] game_get_date_text")
    else:
        print("  [skip already hooked] game_get_date_text")

    # 6. spawn_bandits -> call sns_spawn_bandits at end
    m_sb = re.search(
        r'(\("spawn_bandits",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_sb, "spawn_bandits not found!"
    if "script_sns_spawn_bandits" not in m_sb.group(2):
        new_sb = (
            m_sb.group(1)
            + m_sb.group(2)
            + '\n    # [SnS M7a] spawn River Styx Pirates\n'
            + '    (call_script, "script_sns_spawn_bandits"),'
            + m_sb.group(3)
        )
        txt = txt[:m_sb.start()] + new_sb + txt[m_sb.end():]
        print("  [hooked] spawn_bandits")
    else:
        print("  [skip already hooked] spawn_bandits")

    # 7. party_calculate_loot -> call sns_party_calculate_loot right before inventory count
    replace_once(
        '      (troop_get_inventory_capacity, ":inv_cap", "trp_temp_troop"),\n'
        '      (try_for_range, ":i_slot", 0, ":inv_cap"),\n'
        '        (troop_get_inventory_slot, ":item_id", "trp_temp_troop", ":i_slot"),\n'
        '        (ge, ":item_id", 0),\n'
        '        (val_add, ":num_looted_items", 1),\n'
        '      (try_end),\n',
        '      # [SnS M7a] award SnS boss relic drops (khanfist/hadesrobe/infinitystone/mummydagger)\n'
        '      (call_script, "script_sns_party_calculate_loot"),\n'
        '      (troop_get_inventory_capacity, ":inv_cap", "trp_temp_troop"),\n'
        '      (try_for_range, ":i_slot", 0, ":inv_cap"),\n'
        '        (troop_get_inventory_slot, ":item_id", "trp_temp_troop", ":i_slot"),\n'
        '        (ge, ":item_id", 0),\n'
        '        (val_add, ":num_looted_items", 1),\n'
        '      (try_end),\n',
        "party_calculate_loot",
    )

    # 8. update_booksellers -> call sns_update_booksellers at end
    m_bk = re.search(
        r'(\("update_booksellers",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_bk, "update_booksellers not found!"
    if "script_sns_update_booksellers" not in m_bk.group(2):
        new_bk = (
            m_bk.group(1)
            + m_bk.group(2)
            + '\n      # [SnS M7a] place alchemist & Mopsus tarot reader\n'
            + '      (call_script, "script_sns_update_booksellers"),'
            + m_bk.group(3)
        )
        txt = txt[:m_bk.start()] + new_bk + txt[m_bk.end():]
        print("  [hooked] update_booksellers")
    else:
        print("  [skip already hooked] update_booksellers")

    # 9. update_companion_candidates_in_taverns -> clamp to trp_npc17 (don't put SnS special npc17..34 in taverns)
    m_uc = re.search(
        r'(\("update_companion_candidates_in_taverns",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_uc, "update_companion_candidates_in_taverns not found!"
    if '"trp_npc17"' not in m_uc.group(2):
        old_body = m_uc.group(2)
        new_body = old_body.replace(
            '(try_for_range, ":troop_no", companions_begin, companions_end),',
            '(try_for_range, ":troop_no", companions_begin, "trp_npc17"),  # [SnS M7a] npc17..34 are special SnS companions',
        )
        assert new_body != old_body, "Could not find companions_begin..companions_end in update_companion_candidates_in_taverns!"
        txt = txt[:m_uc.start()] + m_uc.group(1) + new_body + m_uc.group(3) + txt[m_uc.end():]
        print("  [hooked] update_companion_candidates_in_taverns (clamped to trp_npc17)")
    else:
        print("  [skip already hooked] update_companion_candidates_in_taverns")

    # 10. set_items_for_tournament -> delegate town_19 to sns_set_items_for_tournament_town_19
    m_tn = re.search(
        r'(\("set_items_for_tournament",\s*\[)(.*?)(\n\s*\]\s*\),)',
        txt, re.S,
    )
    assert m_tn, "set_items_for_tournament not found!"
    if "script_sns_set_items_for_tournament_town_19" not in m_tn.group(2):
        body = m_tn.group(2)
        anchor = '      (store_add, ":total_chance", ":sword_chance", ":axe_chance"),'
        assert anchor in body, "Anchor missing in set_items_for_tournament!"
        idx = body.index(anchor)
        prefix = body[:idx]
        rest = body[idx:]
        new_body = (
            prefix
            + '      (try_begin),\n'
            + '        (eq, "$current_town", "p_town_19"),\n'
            + '        (call_script, "script_sns_set_items_for_tournament_town_19", ":horse_chance", ":lance_chance", ":sword_chance", ":axe_chance", ":bow_chance", ":javelin_chance", ":mounted_bow_chance", ":crossbow_sword_chance", ":armor_item_begin", ":helm_item_begin"),\n'
            + '      (else_try),\n'
            + rest
            + '\n      (try_end),'
        )
        txt = txt[:m_tn.start()] + m_tn.group(1) + new_body + m_tn.group(3) + txt[m_tn.end():]
        print("  [hooked] set_items_for_tournament (p_town_19 Necropolis branch)")
    else:
        print("  [skip already hooked] set_items_for_tournament")

    # 11. center_set_walker_to_type -> override village_41 / town_19
    replace_once(
        '       (faction_get_slot, ":walker_troop_id", ":center_culture", ":walker_troop_slot"),\n',
        '       (faction_get_slot, ":walker_troop_id", ":center_culture", ":walker_troop_slot"),\n'
        '       # [SnS M7a] plague village_41 & futurist/necro town_19 walkers\n'
        '       (call_script, "script_sns_center_set_walker_override", ":center_no"),\n'
        '       (try_begin),\n'
        '         (ge, reg0, 0),\n'
        '         (assign, ":walker_troop_id", reg0),\n'
        '       (try_end),\n',
        "center_set_walker_to_type",
    )

    # 12. game_event_party_encounter -> call sns_game_event_party_encounter before fallback simple_encounter
    replace_once(
        '         (else_try),\n'
        '           (jump_to_menu, "mnu_simple_encounter"),\n'
        '         (try_end),\n',
        '         (else_try),\n'
        '           # [SnS M7a/M7d] SnS hidden sites, stalk/hunt templates & quest encounters\n'
        '           (call_script, "script_sns_game_event_party_encounter"),\n'
        '           (eq, reg0, 0),\n'
        '           (jump_to_menu, "mnu_simple_encounter"),\n'
        '         (try_end),\n',
        "game_event_party_encounter (fallback)",
    )
    # Also intercept poppet2 / nomar_usherwood BEFORE spt_village check!
    replace_once(
        '         (else_try),\n'
        '           (party_slot_eq, "$g_encountered_party", slot_party_type, spt_village),\n'
        '           (jump_to_menu, "mnu_village"),\n',
        '         (else_try),\n'
        '           (party_slot_eq, "$g_encountered_party", slot_party_type, spt_village),\n'
        '           (call_script, "script_sns_game_event_party_encounter"),\n'
        '           (eq, reg0, 0),\n'
        '           (jump_to_menu, "mnu_village"),\n',
        "game_event_party_encounter (village intercept)",
    )

    # 13. Import & append sns_scripts at end of module_scripts.py
    append_marker = "# BEGIN SNS_SCRIPTS_IMPORT"
    if append_marker not in txt:
        txt = txt.rstrip() + """

# BEGIN SNS_SCRIPTS_IMPORT (M7a)
from sns_scripts import sns_scripts
scripts += sns_scripts
# END SNS_SCRIPTS_IMPORT
"""
        print("  [appended] from sns_scripts import sns_scripts; scripts += sns_scripts")
    else:
        print("  [skip already appended] sns_scripts import")

    p.write_text(txt, encoding="utf-8")
    print("Step 4: Updated module_scripts.py cleanly.")


def main() -> None:
    step1_move_knight_6_21()
    step2_update_constants()
    step3_generate_sns_scripts()
    step4_hook_module_scripts()
    print("\nM7a script application COMPLETE! Run `bash build_lab.sh` next.")


if __name__ == "__main__":
    main()
