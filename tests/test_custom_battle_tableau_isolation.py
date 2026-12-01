# -*- coding: utf-8 -*-
"""Static regression tests for Custom Battle 3D troop-card tableau rendering.

Previously, an A/B isolation test disabled 3D previews while hunting the Linux
`smallbin corrupted` crash. The true root cause was proven to be the unpatched
`mb_warband_linux` 0-day `0xe26388` `matWorldArray` heap overflow (`0x700` vs
`0x2000`) plus nested child-FBO rendering.

These tests enforce the verified production invariant:
  - All 7 Custom Battle cards render via `script_destiny_cb_draw_troop_card`.
  - `tableau_game_party_window` stays single-pass transparent (no nested FBO).
  - `destiny_cb_draw_troop_card` renders live 3D troop portraits directly.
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


def test_tableau_party_window_is_single_pass_transparent():
    source = _read("module_system/module_tableau_materials.py")
    entry = _extract_entry(source, "game_party_window")
    assert '"tableau_with_transparency"' in entry
    assert "cur_tableau_add_tableau_mesh" not in entry


def test_troop_card_renders_live_tableau_without_disabled_placeholder():
    source = _read("module_system/destiny_custom_battle_scripts.py")
    entry = _extract_entry(source, "destiny_cb_draw_troop_card")
    assert entry.count("create_mesh_overlay_with_tableau_material") == 1
    assert '"tableau_game_party_window"' in entry
    assert "3D 预览已关闭" not in entry


def test_all_seven_custom_battle_cards_use_shared_renderer():
    source = _read("module_system/module_presentations.py")
    call_count = len(
        re.findall(
            r'\(call_script, "script_destiny_cb_draw_troop_card"', source
        )
    )
    assert call_count == 7, f"Expected 7 card renderer calls, got {call_count}"


def test_tableau_switch_is_registered_in_the_global_variable_catalog():
    source = _read("module_system/core/global_variables.py")
    assert '"$g_cb_enable_troop_tableau"' in source
