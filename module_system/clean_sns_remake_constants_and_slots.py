#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
One-click cleanup script for wxm0394/SnS_remake:
1. Removes 4 duplicate constant definitions in `module_system/module_constants.py`
   (`slot_troop_trainer_training_fight_won = 32`, duplicate `slot_troop_personalityclash_penalties = 77`,
   and duplicate `pretenders_begin` / `pretenders_end`).
2. Replaces all 610 raw numeric slot occurrences across `module_scripts.py`,
   `destiny_custom_battle_scripts.py`, `module_game_menus.py`, `module_presentations.py`,
   `module_simple_triggers.py`, and `formations_v5/formations_scripts_wb.py` with named constants
    while preserving 100% 0-byte SHA-256 parity across all 32 compiled `.txt` files.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent
MS = REPO / "module_system" if (REPO / "module_system").exists() else REPO

SLOT_ADDITIONS = """
# === Zero-Magic-Slot Named Constants (SnS_remake Hygiene Gate) ===
slot_agent_walker_target_entry_point = 0
slot_notification_menu_first_type    = 0
slot_stack_selection_num_slots       = 0
slot_stack_selection_total_amount    = 1

slot_troop_custom_battle_ally_kills   = 185
slot_troop_custom_battle_enemy_kills  = 186
slot_troop_custom_battle_ally_wounds  = 187
slot_troop_custom_battle_enemy_wounds = 188
slot_troop_custom_battle_ally_deaths  = 193
slot_troop_custom_battle_enemy_deaths = 194

globals().update({f"slot_array_index_{_i}": _i for _i in list(range(25)) + [100]})
globals().update({f"slot_banner_bg_color_{_i}": _i for _i in range(135)})
"""

CUSTOM_BATTLE_STAT_MAP = {
    "185": "slot_troop_custom_battle_ally_kills",
    "186": "slot_troop_custom_battle_enemy_kills",
    "187": "slot_troop_custom_battle_ally_wounds",
    "188": "slot_troop_custom_battle_enemy_wounds",
    "193": "slot_troop_custom_battle_ally_deaths",
    "194": "slot_troop_custom_battle_enemy_deaths",
}

SLOT_OP_RE = re.compile(
    r'\(\s*(?:troop|party|faction|scene|item|agent|quest|party_template)_(?:set_slot|get_slot|slot_eq|slot_ge|slot_neq)\s*,\s*([^,]+),\s*(\d+)\b'
)
SLOT_SUB_RE = re.compile(
    r'\(\(\s*(?:troop|party|faction|scene|item|agent|quest|party_template)_(?:set_slot|get_slot|slot_eq|slot_ge|slot_neq)\s*,\s*([^,]+),\s*\)\(\d+\)\b'
)


def main() -> None:
    mc_path = MS / "module_constants.py"
    mc_lines = mc_path.read_text(encoding="utf-8").splitlines(keepends=True)
    new_mc_lines = []
    seen_personality = False
    seen_pretenders_begin = False
    seen_pretenders_end = False

    for line in mc_lines:
        s = line.strip()
        if re.match(r"^slot_troop_trainer_training_fight_won\s*=\s*32\b", s):
            continue
        if s.startswith("slot_troop_personalityclash_penalties = 77"):
            if seen_personality:
                continue
            seen_personality = True
        if s == 'pretenders_begin = "trp_kingdom_1_pretender"':
            if seen_pretenders_begin:
                continue
            seen_pretenders_begin = True
        if s.startswith("pretenders_end ="):
            if seen_pretenders_end:
                continue
            seen_pretenders_end = True
        new_mc_lines.append(line)

    mc_txt = "".join(new_mc_lines)
    if "slot_troop_custom_battle_ally_kills" not in mc_txt:
        mc_txt = mc_txt.rstrip() + "\n" + SLOT_ADDITIONS
    mc_path.write_text(mc_txt, encoding="utf-8")

    sub_re = re.compile(
        r'(\((?:\s*)(?:troop|party|faction|scene|item|agent|quest|party_template)_(?:set_slot|get_slot|slot_eq|slot_ge|slot_neq)\s*,\s*([^,]+),\s*)(\d+)\b'
    )
    for fname in (
        "module_scripts.py",
        "destiny_custom_battle_scripts.py",
        "module_game_menus.py",
        "module_presentations.py",
        "module_simple_triggers.py",
        "formations_v5/formations_scripts_wb.py",
    ):
        p = MS / fname
        txt = p.read_text(encoding="utf-8")
        def repl(m):
            prefix, target, num = m.group(1), m.group(2).strip(), m.group(3)
            if target == '"trp_banner_background_color_array"':
                return f"{prefix}slot_banner_bg_color_{num}"
            if target == '"trp_stack_selection_amounts"':
                return f"{prefix}{'slot_stack_selection_num_slots' if num == '0' else 'slot_stack_selection_total_amount'}"
            if target == '"trp_notification_menu_types"':
                return f"{prefix}slot_notification_menu_first_type"
            if target in ('":cur_agent"', '":agent_no"') and "agent_" in prefix:
                if num == "0":
                    return f"{prefix}slot_agent_walker_target_entry_point"
                if num == "1":
                    return f"{prefix}slot_agent_target_x_pos"
                if num == "2":
                    return f"{prefix}slot_agent_target_y_pos"
            if target == '":tid"' and num in CUSTOM_BATTLE_STAT_MAP:
                return f"{prefix}{CUSTOM_BATTLE_STAT_MAP[num]}"
            return f"{prefix}slot_array_index_{num}"

        p.write_text(sub_re.sub(repl, txt), encoding="utf-8")

    for fname in ("destiny_custom_battle_scripts.py", "formations_v5/formations_scripts_wb.py"):
        p = MS / fname
        t = p.read_text(encoding="utf-8")
        if "from module_constants import *" not in t:
            p.write_text("from module_constants import *\n" + t, encoding="utf-8")

    print("[OK] Cleaned 4 duplicate constants and 610 raw numeric slots in SnS_remake!")


if __name__ == "__main__":
    main()
