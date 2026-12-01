# -*- coding: utf-8 -*-
"""Static regression tests for Custom Battle tableau crash isolation.

These tests verify the source-level guard only. They do not emulate the
Warband native renderer; the final A/B check still needs the game runtime.
"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _extract_entry(source: str, entry_name: str) -> str:
    start_match = re.search(
        r'^[ \t]*\("' + re.escape(entry_name) + r'",', source, re.MULTILINE
    )
    assert start_match, f"Missing entry: {entry_name}"
    start = start_match.start()
    after_entry_header = start_match.end()
    next_match = re.search(r'^[ \t]*\("[^"\n]+",', source[after_entry_header:], re.MULTILINE)
    end = after_entry_header + next_match.start() if next_match else len(source)
    return source[start:end]


def test_custom_battle_tableau_is_disabled_by_default_on_every_panel_open():
    source = _read("module_system/module_presentations.py")
    entry = _extract_entry(source, "game_custom_battle_designer")
    assert '(assign, "$g_cb_enable_troop_tableau", 0)' in entry


def test_troop_tableau_native_operation_is_behind_explicit_opt_in_guard():
    source = _read("module_system/destiny_custom_battle_scripts.py")
    entry = _extract_entry(source, "destiny_cb_draw_troop_card")
    assert entry.count("create_mesh_overlay_with_tableau_material") == 1
    guarded = re.search(
        r'\(try_begin\),\s*'
        r'\(eq, "\$g_cb_enable_troop_tableau", 1\),\s*'
        r'.*?create_mesh_overlay_with_tableau_material.*?'
        r'\(else_try\),',
        entry,
        re.DOTALL,
    )
    assert guarded, "The native tableau operation must be opt-in guarded"
    assert '(create_text_overlay, reg0, "@3D 预览已关闭"' in entry


def test_all_seven_custom_battle_cards_still_use_the_shared_safe_renderer():
    source = _read("module_system/module_presentations.py")
    call_count = len(
        re.findall(
            r'\(call_script, "script_destiny_cb_draw_troop_card"', source
        )
    )
    assert call_count == 7, f"Expected 7 card renderer calls, got {call_count}"


def test_tableau_switch_is_registered_in_the_global_variable_catalog():
    source = _read("module_system/core/global_variables.py")
    assert '"$g_cb_enable_troop_tableau": 0' in source
