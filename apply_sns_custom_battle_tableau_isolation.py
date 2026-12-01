#!/usr/bin/env python3
"""Apply a narrow Custom Battle tableau crash-isolation patch to SnS_remake.

Run from the repository root. The script refuses to overwrite dirty source files,
backs up all edited files under .git/, checks every expected anchor exactly once,
and writes the regression test + test notes.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd().resolve()

PRESENTATIONS = Path("module_system/module_presentations.py")
BATTLE_SCRIPTS = Path("module_system/destiny_custom_battle_scripts.py")
GLOBALS = Path("module_system/core/global_variables.py")
TEST = Path("tests/test_custom_battle_tableau_isolation.py")
DOC = Path("docs/CUSTOM_BATTLE_TABLEAU_ISOLATION.md")

PRESENTATION_ANCHOR = '     [(set_fixed_point_multiplier, 1000),\n'
PRESENTATION_INSERT = (
    PRESENTATION_ANCHOR
    + '      # TEMPORARY STABILITY GATE: opt in only after native tableau A/B validation.\n'
    + '      (assign, "$g_cb_enable_troop_tableau", 0),\n'
)

TABLEAU_BLOCK = '''    (store_mul, ":tableau_param", ":troop_no", 2),
    (create_mesh_overlay_with_tableau_material, reg0, -1, "tableau_game_party_window", ":tableau_param"),
    (position_set_x, pos1, 580),
    (position_set_y, pos1, 580),
    (overlay_set_size, reg0, pos1),
    (store_add, ":mesh_x", ":base_x", 39),
    (store_add, ":mesh_y", ":base_y", 18),
    (position_set_x, pos1, ":mesh_x"),
    (position_set_y, pos1, ":mesh_y"),
    (overlay_set_position, reg0, pos1),
'''

TABLEAU_REPLACEMENT = '''    (try_begin),
      (eq, "$g_cb_enable_troop_tableau", 1),
      (store_mul, ":tableau_param", ":troop_no", 2),
      (create_mesh_overlay_with_tableau_material, reg0, -1, "tableau_game_party_window", ":tableau_param"),
      (position_set_x, pos1, 580),
      (position_set_y, pos1, 580),
      (overlay_set_size, reg0, pos1),
      (store_add, ":mesh_x", ":base_x", 39),
      (store_add, ":mesh_y", ":base_y", 18),
      (position_set_x, pos1, ":mesh_x"),
      (position_set_y, pos1, ":mesh_y"),
      (overlay_set_position, reg0, pos1),
    (else_try),
      (create_text_overlay, reg0, "@3D 预览已关闭", tf_center_justify),
      (position_set_x, pos1, 580),
      (position_set_y, pos1, 580),
      (overlay_set_size, reg0, pos1),
      (store_add, ":mesh_x", ":base_x", 39),
      (store_add, ":mesh_y", ":base_y", 18),
      (position_set_x, pos1, ":mesh_x"),
      (position_set_y, pos1, ":mesh_y"),
      (overlay_set_position, reg0, pos1),
    (try_end),
'''

GLOBALS_ANCHOR = '    # Custom Battle 7 Occult System Toggles\n'
GLOBALS_INSERT = GLOBALS_ANCHOR + '    "$g_cb_enable_troop_tableau": 0,\n'

TEST_SOURCE = r'''# -*- coding: utf-8 -*-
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
'''

DOC_SOURCE = '''# Custom Battle crash isolation — tableau A/B test

Target base: `64274c18ce724edc4fa5b40133b5c1c3b0bd3bc7`

## What this patch changes

- Defaults `$g_cb_enable_troop_tableau` to `0` on every open of
  `game_custom_battle_designer`.
- Guards the only `create_mesh_overlay_with_tableau_material` operation in
  `destiny_cb_draw_troop_card` behind an explicit `== 1` check.
- Keeps all seven shared card-renderer call sites, troop names, level/HP text,
  faction/roster selectors, and battle configuration intact. When disabled,
  the 3D model area displays `3D 预览已关闭`.
- Registers the switch in `core/global_variables.py` and adds source-level
  regression tests.

This is a diagnostic safe-mode patch, not proof that the renderer is the root
cause. The native game renderer cannot be emulated by pytest.

## Build and source checks

From the repository root:

```bash
python3 -m pytest -q tests/test_custom_battle_tableau_isolation.py
python3 -m compileall -q module_system tests
python3 -B module_system/process_all.py
```

Do not run the full `.sco` injector stage as part of this UI diagnosis; it is
unrelated and can mutate binary scenes.

## In-game isolation matrix

1. **Default safe mode (`0`)**: launch the rebuilt module and open Custom Battle
   repeatedly. If it still crashes, the 3D tableau is not the only trigger;
   next isolate roster combo population and the card-stat operations.
2. **Opt-in (`1`)**: change the single assignment in
   `module_system/module_presentations.py` to
   `(assign, "$g_cb_enable_troop_tableau", 1)`, rebuild, and repeat. If the
   crash returns only in this mode, the native tableau path is implicated.
3. Restore `0` after the A/B run. Do not leave `1` enabled until the underlying
   troop/item/tableau resource issue is found.

Keep each run on the same game install, save state, display mode, and selected
battle defaults. Record whether the crash happens before the panel is visible,
while it is drawing, or only after interacting with a selector.
'''


def _run_git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _replace_inside_entry(source: str, entry_name: str, anchor: str, replacement: str) -> str:
    marker = f'("{entry_name}",'
    start = source.find(marker)
    if start < 0:
        raise ValueError(f"Missing entry: {entry_name}")
    # Bound the replacement to the requested presentation/script entry. The
    # fixed-point setup line appears in many unrelated presentations.
    next_match = re.search(
        r'^[ \t]*\("[^"\n]+",', source[start + len(marker) :], re.MULTILINE
    )
    end = start + len(marker) + next_match.start() if next_match else len(source)
    entry = source[start:end]
    count = entry.count(anchor)
    if count != 1:
        raise ValueError(f"Expected one anchor in {entry_name}; found {count}")
    return source[:start] + entry.replace(anchor, replacement, 1) + source[end:]


def main() -> int:
    if not (ROOT / ".git").exists():
        print("ERROR: Run this script from the SnS_remake Git repository root.", file=sys.stderr)
        return 2

    sources = [PRESENTATIONS, BATTLE_SCRIPTS, GLOBALS]
    dirty = _run_git("status", "--short", "--", *map(str, sources))
    if dirty:
        print("ERROR: These source files already have local changes; refusing to overwrite:", file=sys.stderr)
        print(dirty, file=sys.stderr)
        return 2

    contents = {p: (ROOT / p).read_text(encoding="utf-8") for p in sources}
    checks = [
        (BATTLE_SCRIPTS, TABLEAU_BLOCK, 1),
        (GLOBALS, GLOBALS_ANCHOR, 1),
    ]
    for path, anchor, expected in checks:
        count = contents[path].count(anchor)
        if count != expected:
            print(
                f"ERROR: Expected anchor exactly {expected} time(s) in {path}; found {count}. No files changed.",
                file=sys.stderr,
            )
            return 2

    for new_path in (TEST, DOC):
        if (ROOT / new_path).exists():
            print(f"ERROR: Refusing to overwrite existing {new_path}.", file=sys.stderr)
            return 2

    backup_dir = ROOT / ".git" / "sns_custom_battle_tableau_isolation_backup"
    backup_dir.mkdir(parents=True, exist_ok=False)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for path in sources:
        shutil.copy2(ROOT / path, backup_dir / (path.name + "." + stamp + ".bak"))

    try:
        updated_presentations = _replace_inside_entry(
            contents[PRESENTATIONS],
            "game_custom_battle_designer",
            PRESENTATION_ANCHOR,
            PRESENTATION_INSERT,
        )
    except ValueError as exc:
        print(f"ERROR: {exc}. No files changed.", file=sys.stderr)
        shutil.rmtree(backup_dir)
        return 2

    new_contents = {
        PRESENTATIONS: updated_presentations,
        BATTLE_SCRIPTS: contents[BATTLE_SCRIPTS].replace(TABLEAU_BLOCK, TABLEAU_REPLACEMENT, 1),
        GLOBALS: contents[GLOBALS].replace(GLOBALS_ANCHOR, GLOBALS_INSERT, 1),
    }

    try:
        for path, value in new_contents.items():
            (ROOT / path).write_text(value, encoding="utf-8")
        (ROOT / TEST).write_text(TEST_SOURCE, encoding="utf-8")
        (ROOT / DOC).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / DOC).write_text(DOC_SOURCE, encoding="utf-8")
    except Exception:
        for path in sources:
            backups = list(backup_dir.glob(path.name + ".*.bak"))
            if backups:
                shutil.copy2(backups[0], ROOT / path)
        for path in (TEST, DOC):
            (ROOT / path).unlink(missing_ok=True)
        raise

    print("Applied Custom Battle tableau isolation patch.")
    print(f"Backups: {backup_dir.relative_to(ROOT)}")
    print("Next: python3 -m pytest -q tests/test_custom_battle_tableau_isolation.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
