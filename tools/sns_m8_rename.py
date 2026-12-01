#!/usr/bin/env python3
"""
M8 — Rename `SnS_Gothic_Lab` -> `SnS_remake` & make all `tools/*.py` root-relative.

Actions:
  1. `module.ini`: `module_name = SnS_Gothic_Lab` -> `module_name = SnS_remake`.
  2. `build.sh`: canonical root-relative build script; `build_lab.sh` becomes a
     clean forwarding wrapper to `build.sh`.
  3. Refactor all hardcoded `SnS_Gothic_Lab` paths in `tools/*.py` to
     `Path(__file__).resolve().parent.parent` (or `os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`),
     and update comments/docstrings in `module_system/formations_v5/`.
  4. Update `README.md` with accurate K1-K6 + Aidenn + Solid & Shade v2.0 documentation & credits.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def step1_module_ini() -> None:
    p = ROOT / "module.ini"
    txt = p.read_text(encoding="utf-8")
    new_txt = re.sub(r'^module_name\s*=\s*SnS_Gothic_Lab\b', 'module_name = SnS_remake', txt, flags=re.M)
    p.write_text(new_txt, encoding="utf-8")
    print("Step 1: module.ini -> module_name = SnS_remake")


def step2_build_scripts() -> None:
    lab_sh = ROOT / "build_lab.sh"
    build_sh = ROOT / "build.sh"
    if not build_sh.exists():
        txt = lab_sh.read_text(encoding="utf-8")
        txt = txt.replace("SnS_Gothic_Lab", "SnS_remake")
        build_sh.write_text(txt, encoding="utf-8")
        build_sh.chmod(0o755)
        wrapper = """#!/usr/bin/env bash
# Forwarding alias kept for compatibility; canonical entry point is build.sh
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/build.sh" "$@"
"""
        lab_sh.write_text(wrapper, encoding="utf-8")
        lab_sh.chmod(0o755)
        print("Step 2: Created build.sh & converted build_lab.sh into forwarding wrapper.")
    else:
        print("Step 2: build.sh already exists.")


def step3_refactor_tools_and_comments() -> None:
    hardcoded_str = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/SnS_Gothic_Lab"
    changed = 0
    failed_syntax = []

    for py in sorted((ROOT / "tools").glob("*.py")):
        if py.name == "sns_m8_rename.py":
            continue
        orig = py.read_text(encoding="utf-8", errors="ignore")
        if "Gothic_Lab" not in orig:
            continue
        txt = orig

        # 1. Replace `Path("${HOME}/.../SnS_Gothic_Lab")` -> `Path(__file__).resolve().parent.parent`
        txt = txt.replace(f'Path("{hardcoded_str}")', 'Path(__file__).resolve().parent.parent')
        txt = txt.replace(f"Path('{hardcoded_str}')", 'Path(__file__).resolve().parent.parent')

        # 2. Replace `Path("${HOME}/.../SnS_Gothic_Lab/<subpath>")` -> `(Path(__file__).resolve().parent.parent / "<subpath>")`
        txt = re.sub(
            r'Path\(\s*["\']' + re.escape(hardcoded_str) + r'/([^"\']+)["\']\s*\)',
            r'(Path(__file__).resolve().parent.parent / "\1")',
            txt,
        )

        # 3. Replace string literal `"${HOME}/.../SnS_Gothic_Lab"` -> `str(Path(__file__).resolve().parent.parent)`
        #    or if Path isn't imported, use os.path! Check whether `from pathlib import Path` is in file.
        has_pathlib = ("from pathlib import" in txt and "Path" in txt) or "import pathlib" in txt
        root_str_expr = (
            'str(Path(__file__).resolve().parent.parent)'
            if has_pathlib
            else 'os.path.dirname(os.path.dirname(os.path.abspath(__file__)))'
        )
        # Ensure `import os` if needed
        if not has_pathlib and hardcoded_str in txt and "import os" not in txt:
            txt = "import os\n" + txt

        # Replace bare `"${HOME}/.../SnS_Gothic_Lab"`
        txt = txt.replace(f'"{hardcoded_str}"', root_str_expr)
        txt = txt.replace(f"'{hardcoded_str}'", root_str_expr)
        # Replace `"${HOME}/.../SnS_Gothic_Lab/<subpath>"`
        txt = re.sub(
            r'["\']' + re.escape(hardcoded_str) + r'/([^"\']+)["\']',
            lambda m: f'os.path.join({root_str_expr}, "{m.group(1)}")' if not has_pathlib else f'str(Path(__file__).resolve().parent.parent / "{m.group(1)}")',
            txt,
        )
        if not has_pathlib and "os.path.join(" in txt and "import os" not in txt:
            txt = "import os\n" + txt

        # 4. Replace remaining prose/comments `SnS_Gothic_Lab` -> `SnS_remake`
        txt = txt.replace("SnS_Gothic_Lab", "SnS_remake")

        # Validate Python syntax before writing!
        try:
            ast.parse(txt)
        except SyntaxError as e:
            failed_syntax.append((py.name, str(e)))
            continue

        if txt != orig:
            py.write_text(txt, encoding="utf-8")
            changed += 1

    # Also update comments in formations_v5
    for rel in [
        "module_system/formations_v5/__init__.py",
        "module_system/formations_v5/tld_tactics_wb.py",
    ]:
        p = ROOT / rel
        if p.exists():
            orig = p.read_text(encoding="utf-8")
            new = orig.replace("SnS_Gothic_Lab", "SnS_remake")
            if new != orig:
                p.write_text(new, encoding="utf-8")
                changed += 1

    print(f"Step 3: Refactored {changed} Python files to root-relative paths / SnS_remake naming.")
    if failed_syntax:
        print("  SYNTAX FAILURES:", failed_syntax)
        raise SystemExit(1)


def step4_readme() -> None:
    readme = """# SnS_remake (Solid & Shade Remake for Mount & Blade: Warband 1.174)

Linux-safe Warband 1.174 total conversion combining the complete **Solid & Shade** occult/necromancy campaign, storylines, special NPCs, rituals, hidden realms, and 80-track dark soundtrack with a six-faction Gothic-Industrial-Weird-West military, scene, and 92-commodity economy overhaul.

## Key Features (`v2.0-sns-merged`)
- **Complete Solid & Shade Campaign & Occult Systems (`SnS_ModuleSystem` `94ac77a` full port)**:
  - Full occult character creation (omens, birthdays, gravedigger/executioner/butcher/mummer/blind/convict/futurist backgrounds), 8-moonphase calendar (Friday, Oct 13, 1313/1413), necromancy, blood alchemy, cauldron rituals, bard songs, familiars, masks, tarot/ouija, corpse decay, plague progression, and 1,140+ event/camp/occult menus.
  - All 34 companions (`npc1..npc34`), 27 secret treasure chests (`bonus_chest_1..27`), 21 K6 Veil undead lords (`knight_6_1..21`), 15+ hidden realms & quests (Usherwood, Barter Town, Ivory Temple, Homestead/Hiraeth, Nightmare & Fairy Realms, Whalebelly, Graeae/Izanagi duels, Old Zendar, Four Ways Inn, Old Salt Mine), and 1,732 ported SnS dialogs.
  - Full Option-A 80-track Solid & Shade soundtrack + 63 occult SFX + `prsnt_hp_hud`, `prsnt_blindness`, and `prsnt_game_escape`.
  - Warband 1.174 strategic AI + `formations_v5` tactical AI (zero slot collisions) + K6 Veil hooks.
- **Six-Faction Military Overhaul & Aidenn 92-Goods Economy**:
  - **K1 (Inquisition / Steam-Arc)**: Girandoni M1780 Repeating Air Rifle (with pneumatic cylinder assembly), sonic/arc specialist troops, Fort Lasalle Napoleonic fortress with tethered observation balloons, Herrerian Toledo/Itras/Bamberg architecture.
  - **K2 (Tsarist White-Guard / Armored Diesel)**: Half-Diesel armored mounts, 1812 Russian `ranets` knapsacks, flamethrower & siege units.
  - **K3 (Weird-West Clockwork Marshals)**: Ghost-Town Marshal Brass Gatling Repeater, clockwork mounts, frontier towns & gunfighters.
  - **K4 (Innsmouth Abyssal Whalers)**: Whaling Guild capital with flensed sperm whale dockyard centerpiece, harpoon/abyssal infantry.
  - **K5 (Gothic Inquisition / Plague Order)**: Witch-hunter & inquisitorial troops, burning torches, flamethrowers, plague orders.
  - **K6 (The Veil / Solid & Shade Undead)**: 21 undead lords, Necropolis (`town_19`), occult arenas, and all Solid & Shade undead/cultist factions.
- **Automated Scene & `.sco` Pipelines**: SRML, WSC strongholds, Barbed Wire ports, Burgundian castles, and 86 Solid & Shade K6/Otherworld `.sco` scenes built cleanly via `build.sh`.

## Build
```bash
bash build.sh
```
(`build_lab.sh` is retained as a forwarding alias to `build.sh`.)

## Credits & Attribution
- **Solid & Shade** original mod by **N0ught** (rebuilt module system baseline: `SnS_ModuleSystem`).
- **Formations AI v5** by **Motomataru**.
- External community assets integrated for K1–K5 military & scene overhauls (SRML, WSC, Barbed Wire, 1860s Old America, ACW Revived, TLD, PoP, 1812 Russian Campaign, Burgundian/Kangxi architecture).

## Binary Assets
Heavy binary folders (`Resource/`, `Textures/`, `SceneObj/`, `Sounds/`, `Music/`) are excluded from Git and verified locally with Linux exact-case & DDS mipmap safety audits.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print("Step 4: Updated README.md for SnS_remake.")


def main() -> None:
    step1_module_ini()
    step2_build_scripts()
    step3_refactor_tools_and_comments()
    step4_readme()
    print("\nM8 source rename & root-relative refactor COMPLETE!")


if __name__ == "__main__":
    main()
