from pathlib import Path
#!/usr/bin/env python3
"""
Clean, modular, Python-3-native installer for Motomataru Formations AI v5
(sourced from BloodGoryandFlamere_WB/BAF_source_nowse2/mod files/) into SnS_remake
— designed for 1-step clean migration to SolidAndShade_Rebuilt!

Built-in safeguards:
  1. Slot isolation: slot_agent_formation_* shifted to 50..54, slot_item_alternate = 90
     (zero conflict with Lab 0..28 / 0..61 AND SolidAndShade_Rebuilt 0..11).
  2. Hotkey isolation: J/K/L/;/U only — ZERO conflict with SnS F3 warcry or 6,7,8,9,0,-,B,M,N,V,X,Z,., keys.
  3. Strict Faction Filtering (AI_for_kingdoms_only = 1):
       - K1..K5 (fac_kingdom_1..5): Full Formations AI v5 (ranks/shieldwall/volley/cavalry flanking).
       - K6 (fac_kingdom_6 Undead/Monsters) + ALL Neutrals & Bandits (outlaws/deserters/commoners/etc.):
         Default F1+F3 charge (mordr_charge).
  4. Fixes Motomataru's team-faction modal sign bug (`:slot - :begin`) so Custom Battle (`test_battle_01`)
     Spectator Mode (pure AI vs AI) accurately detects faction formations on both teams!
"""
import os
import pathlib
import re
import shutil

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
BAF_SRC = GAME_DIR / "Modules" / "BloodGoryandFlamere_WB" / "BAF_source_nowse2" / "mod files"
LAB_MS = GAME_DIR / "Modules" / "SnS_remake" / "module_system"
FV5_DIR = LAB_MS / "formations_v5"

FILES_TO_COPY = [
    "formations_constants.py",
    "formAI_constants.py",
    "formations_strings_wb.py",
    "formations_meshes_wb.py",
    "formations_troops.py",
    "formations_presentations_wb.py",
    "formations_scripts_wb.py",
    "formAI_scripts_wb.py",
    "formations_mission_templates_wb.py",
    "formAI_mission_templates_wb.py",
]


def strip_modmerger_tail(txt: str) -> str:
    """Remove Python-2 modmerger util imports and def modmerge_* tails."""
    txt = re.sub(r"^\s*from\s+util_\w+\s+import\s+.*$", "", txt, flags=re.M)
    m = re.search(r"^\s*(?:scripts_directives\s*=|def\s+modmerge_)", txt, flags=re.M)
    if m:
        txt = txt[:m.start()]
    return txt.rstrip() + "\n"


def install_formations_files():
    FV5_DIR.mkdir(parents=True, exist_ok=True)
    (FV5_DIR / "__init__.py").write_text("# Motomataru Formations AI v5 (SnS_remake & SnS_Rebuilt clean module)\n", encoding="utf-8")

    for fn in FILES_TO_COPY:
        src = BAF_SRC / fn
        txt = src.read_text(encoding="utf-8", errors="ignore")

        if fn == "formations_constants.py":
            # Python 3 integer division safety
            txt = txt.replace("Third_Max_Weapon_Length = 220 / 3", "Third_Max_Weapon_Length = 220 // 3")
            txt = txt.replace(
                "Km_Per_Hour_To_Cm = formation_reform_interval * 100000 / 3600",
                "Km_Per_Hour_To_Cm = formation_reform_interval * 100000 // 3600",
            )
            # Slot isolation (Lab uses agent 0..28 & item 0..61; SnS uses agent 0..11)
            txt = txt.replace("slot_agent_formation_rank      = 27", "slot_agent_formation_rank      = 50")
            txt = txt.replace("slot_agent_inside_formation    = 28", "slot_agent_inside_formation    = 51")
            txt = txt.replace("slot_agent_nearest_enemy_agent = 29", "slot_agent_nearest_enemy_agent = 52")
            txt = txt.replace("slot_agent_new_division        = 30", "slot_agent_new_division        = 53")
            txt = txt.replace("slot_agent_positioned          = 31", "slot_agent_positioned          = 54")
            txt = txt.replace("slot_item_alternate            = 46", "slot_item_alternate            = 90")

        elif fn == "formAI_constants.py":
            # Python 3 integer division + strict human-kingdoms-only toggle!
            txt = txt.replace("AI_firing_distance\t= AI_long_range / 2", "AI_firing_distance\t= AI_long_range // 2")
            txt = txt.replace("AI_for_kingdoms_only\t= 0", "AI_for_kingdoms_only\t= 1")
            txt = txt.replace(
                "Advance_More_Point\t= 100 - Hold_Point * 100 / (Hold_Point + 100)",
                "Advance_More_Point\t= 100 - Hold_Point * 100 // (Hold_Point + 100)",
            )

        elif fn == "formAI_scripts_wb.py":
            txt = strip_modmerger_tail(txt)
            # Guard spectator mode (team_2 friendly to both team_0 and team_1) from polluting team_adj_size!
            old_ally_merge = '''        (try_begin),
          (neq, ":ai_team", "$fplayer_team_no"),
          (neg | teams_are_enemies, ":ai_team", "$fplayer_team_no"),'''
            new_ally_merge = '''        (try_begin),
          (neq, "$g_test_battle_spectator_mode", 1),  # spectator team_2 is neutral to both sides
          (neq, ":ai_team", "$fplayer_team_no"),
          (neg | teams_are_enemies, ":ai_team", "$fplayer_team_no"),'''
            assert old_ally_merge in txt, "Expected ally_merge block not found in formAI_scripts_wb.py!"
            txt = txt.replace(old_ally_merge, new_ally_merge)
            # Enforce exact user rule: K1..K5 use Formations AI v5; K6 Undead + ALL Neutrals/Bandits/Deserters default to F1+F3 charge!
            old_fac_filter = '''          (neq, AI_for_kingdoms_only, 0),
          (neq, ":ai_faction", fac_deserters),\t#deserters have military training
          (neq, ":ai_faction", fac_mountain_bandits),\t#scoti, frank and dena pirates have military training Chief anade
          (neg | is_between, ":ai_faction", kingdoms_begin, kingdoms_end),'''
            new_fac_filter = '''          (neq, AI_for_kingdoms_only, 0),
          (this_or_next|eq, ":ai_faction", "fac_kingdom_6"),  # K6 Undead/Monsters always F1+F3 charge
          (neg|is_between, ":ai_faction", kingdoms_begin, kingdoms_end),  # Bandits/Deserters/Neutrals always F1+F3 charge'''
            assert old_fac_filter in txt, "Expected faction filter block not found in formAI_scripts_wb.py!"
            txt = txt.replace(old_fac_filter, new_fac_filter)

        elif fn == "formAI_mission_templates_wb.py":
            txt = strip_modmerger_tail(txt)
            # Fix pure-melee/pure-cavalry teams (0 archers) stalling in BP_Setup!
            old_setup = '''          (team_slot_ge, ":bgteam", slot_team_size, 1),
          (call_script, "script_battlegroup_get_position", pos1, ":bgteam", grc_archers),'''
            new_setup = '''          (team_slot_ge, ":bgteam", slot_team_size, 1),
          (store_add, ":arch_slot", slot_team_d0_size, grc_archers),
          (team_slot_ge, ":bgteam", ":arch_slot", 1),  # skip setup-wait if team has 0 archers!
          (call_script, "script_battlegroup_get_position", pos1, ":bgteam", grc_archers),'''
            assert old_setup in txt, "Expected BP_Setup archer check not found in formAI_mission_templates_wb.py!"
            txt = txt.replace(old_setup, new_setup)

        elif fn == "formations_mission_templates_wb.py":
            txt = strip_modmerger_tail(txt)
            # Fix Motomataru's modal team_faction sign bug (`:begin - :slot` -> `:slot - :begin`) so AI-vs-AI Custom Battle works!
            old_bug = '(store_sub, ":team_faction", ":begin", ":slot"),'
            new_fix = '(store_sub, ":team_faction", ":slot", ":begin"),  # fixed sign bug for AI-vs-AI Custom Battle'
            assert old_bug in txt, "Expected modal faction line not found in formations_mission_templates_wb.py!"
            txt = txt.replace(old_bug, new_fix)

        elif fn == "formations_scripts_wb.py":
            txt = strip_modmerger_tail(txt)
            txt = re.sub(r"\bxrange\b", "range", txt)

        elif fn == "formations_presentations_wb.py":
            txt = strip_modmerger_tail(txt)
            txt = txt.replace("Screen_Width/2", "Screen_Width//2")
            txt = txt.replace("2*Screen_Width/3", "2*Screen_Width//3")

        else:
            txt = strip_modmerger_tail(txt)

        (FV5_DIR / fn).write_text(txt, encoding="utf-8")
        print(f"  Installed formations_v5/{fn}")

    # Write clean Python-3 bridge module
    bridge_code = r'''"""Pure Python-3 merger bridge for Motomataru Formations AI v5 (zero modmerger dependency)."""
from header_operations import *
from header_mission_templates import mtf_battle_mode


def _merge_unique(target_list, add_list):
    existing = {x[0] for x in target_list if isinstance(x, (list, tuple)) and len(x) > 0}
    for item in add_list:
        if item[0] not in existing:
            target_list.append(item)
            existing.add(item[0])


def merge_strings(orig_strings):
    from formations_v5.formations_strings_wb import formations_strings
    _merge_unique(orig_strings, formations_strings)


def merge_meshes(orig_meshes):
    from formations_v5.formations_meshes_wb import formations_meshes
    _merge_unique(orig_meshes, formations_meshes)


def merge_troops(orig_troops):
    from formations_v5.formations_troops import troops as f_troops
    _merge_unique(orig_troops, f_troops)


def merge_presentations(orig_presentations):
    from formations_v5.formations_presentations_wb import formations_presentations
    _merge_unique(orig_presentations, formations_presentations)


def merge_scripts(orig_scripts):
    from formations_v5.formations_scripts_wb import scripts_rename
    from formations_v5.formAI_scripts_wb import formAI_scripts

    # 1. Rename native battle_tactic_init_aux / apply_aux so Formations wrapper can delegate
    for i, sc in enumerate(orig_scripts):
        if sc[0] == "battle_tactic_init_aux":
            orig_scripts[i] = ("orig_battle_tactic_init_aux", sc[1])
        elif sc[0] == "battle_tactic_apply_aux":
            orig_scripts[i] = ("orig_battle_tactic_apply_aux", sc[1])
        elif sc[0] == "team_give_order_from_order_panel":
            ops = list(sc[1])
            ops.insert(0, (call_script, "script_player_order_formations", ":order"))
            # Wait: :order is stored at top of script; append right at end (matching BAF D_SEARCH_FROM_BOTTOM 0)!
            ops = list(sc[1])
            ops.append((call_script, "script_player_order_formations", ":order"))
            orig_scripts[i] = (sc[0], ops)
        elif sc[0] == "game_start":
            ops = list(sc[1])
            ops.append((assign, "$first_time", 0))
            orig_scripts[i] = (sc[0], ops)
        elif sc[0] == "decide_run_away_or_not":
            ops = []
            for op in sc[1]:
                if isinstance(op, tuple) and len(op) >= 2 and op[0] == agent_start_running_away:
                    ops.append((agent_clear_scripted_mode, op[1]))
                ops.append(op)
            orig_scripts[i] = (sc[0], ops)
        elif sc[0] in ("select_battle_tactic", "battle_tactic_init", "battle_tactic_apply"):
            # FormAI v5 replaces native dumb battle_tactic scripts cleanly (leaves morale untouched!)
            orig_scripts[i] = (sc[0], [])

    _merge_unique(orig_scripts, scripts_rename)
    _merge_unique(orig_scripts, formAI_scripts)


def merge_mission_templates(orig_mission_templates):
    from formations_v5.formations_mission_templates_wb import (
        utility_triggers,
        battle_panel_triggers,
        extended_battle_menu,
        common_division_data,
        division_order_processing,
        real_deployment,
        formations_triggers,
    )
    from formations_v5.formAI_mission_templates_wb import AI_triggers

    ai_mt_names = {"lead_charge", "quick_battle_battle", "test_battle_01"}
    for idx, mt in enumerate(orig_mission_templates):
        mt_name = mt[0]
        mt_flags = mt[1]
        if not (mt_flags & mtf_battle_mode):
            continue
        trigs = list(mt[5])
        # Replace native prsnt_battle trigger with formations battle_panel_triggers where present
        has_panel = False
        new_trigs = []
        for tr in trigs:
            if isinstance(tr, tuple) and len(tr) == 5:
                conseq = tr[4]
                if any(isinstance(op, tuple) and len(op) >= 2 and op[0] == start_presentation and op[1] == "prsnt_battle" for op in conseq):
                    new_conseq = [op for op in conseq if not (isinstance(op, tuple) and len(op) >= 2 and op[0] == start_presentation and op[1] == "prsnt_battle")]
                    new_trigs.append((tr[0], tr[1], tr[2], tr[3], new_conseq))
                    has_panel = True
                    continue
            new_trigs.append(tr)
        if has_panel:
            new_trigs.extend(battle_panel_triggers)

        new_trigs.extend(utility_triggers)
        new_trigs.extend(extended_battle_menu)
        new_trigs.extend(common_division_data)
        new_trigs.extend(division_order_processing)
        new_trigs.extend(real_deployment)
        new_trigs.extend(formations_triggers)
        if mt_name in ai_mt_names:
            new_trigs.extend(AI_triggers)

        orig_mission_templates[idx] = (mt[0], mt[1], mt[2], mt[3], mt[4], new_trigs)
'''
    (FV5_DIR / "bridge.py").write_text(bridge_code, encoding="utf-8")
    print("  Created formations_v5/bridge.py")


def append_hook_if_missing(py_path: pathlib.Path, marker: str, hook_code: str):
    txt = py_path.read_text(encoding="utf-8", errors="ignore")
    if marker in txt:
        print(f"  Hook already present in {py_path.name}")
        return
    txt = txt.rstrip() + "\n\n" + hook_code.strip() + "\n"
    py_path.write_text(txt, encoding="utf-8")
    print(f"  Hooked {py_path.name}")


def wire_module_system():
    append_hook_if_missing(
        LAB_MS / "module_constants.py",
        "# === FORMATIONS AI V5 CONSTANTS ===",
        """# === FORMATIONS AI V5 CONSTANTS ===
from formations_v5.formations_constants import *
from formations_v5.formAI_constants import *""",
    )
    append_hook_if_missing(
        LAB_MS / "module_strings.py",
        "# === FORMATIONS AI V5 STRINGS ===",
        """# === FORMATIONS AI V5 STRINGS ===
from formations_v5.bridge import merge_strings as _fv5_merge_strings
_fv5_merge_strings(strings)""",
    )
    append_hook_if_missing(
        LAB_MS / "module_meshes.py",
        "# === FORMATIONS AI V5 MESHES ===",
        """# === FORMATIONS AI V5 MESHES ===
from formations_v5.bridge import merge_meshes as _fv5_merge_meshes
_fv5_merge_meshes(meshes)""",
    )
    append_hook_if_missing(
        LAB_MS / "module_troops.py",
        "# === FORMATIONS AI V5 TROOPS ===",
        """# === FORMATIONS AI V5 TROOPS ===
from formations_v5.bridge import merge_troops as _fv5_merge_troops
_fv5_merge_troops(troops)""",
    )
    append_hook_if_missing(
        LAB_MS / "module_presentations.py",
        "# === FORMATIONS AI V5 PRESENTATIONS ===",
        """# === FORMATIONS AI V5 PRESENTATIONS ===
from formations_v5.bridge import merge_presentations as _fv5_merge_presentations
_fv5_merge_presentations(presentations)""",
    )
    append_hook_if_missing(
        LAB_MS / "module_scripts.py",
        "# === FORMATIONS AI V5 SCRIPTS ===",
        """# === FORMATIONS AI V5 SCRIPTS ===
from formations_v5.bridge import merge_scripts as _fv5_merge_scripts
_fv5_merge_scripts(scripts)""",
    )

    # Also update test_battle_01 in module_mission_templates.py so it doesn't override FormAI with hardcoded mordr_charge
    mt_path = LAB_MS / "module_mission_templates.py"
    mt_txt = mt_path.read_text(encoding="utf-8", errors="ignore")
    old_charge = '''         (team_give_order, 0, grc_everyone, mordr_charge),
         (team_give_order, 1, grc_everyone, mordr_charge),'''
    new_charge = '''         # Formations AI v5 now commands K1-K5 teams; K6 Undead + Bandits/Neutrals auto-charge via FormAI!
         (assign, "$player_deploy_troops", 0),'''
    if old_charge in mt_txt:
        mt_txt = mt_txt.replace(old_charge, new_charge)
        # Update hint message to mention J/K/L/;/U formation hotkeys!
        mt_txt = mt_txt.replace(
            '可用 F1-F3 指挥我方；即使倒下战斗也会继续至全灭。',
            '可用 F1-F3 + 阵型键(J横队/K盾墙/L楔形/;方阵/U解散) 指挥我方；倒下后继续至全灭。',
        )
        mt_path.write_text(mt_txt, encoding="utf-8")
        print("  Updated test_battle_01 to hand AI control to Formations AI v5 (removed hardcoded charge).")

    append_hook_if_missing(
        mt_path,
        "# === FORMATIONS AI V5 MISSION TEMPLATES ===",
        """# === FORMATIONS AI V5 MISSION TEMPLATES ===
from formations_v5.bridge import merge_mission_templates as _fv5_merge_mts
_fv5_merge_mts(mission_templates)""",
    )


if __name__ == "__main__":
    install_formations_files()
    wire_module_system()
    print("Formations AI v5 installation complete! Next: run `bash build_lab.sh`.")
