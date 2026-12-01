#!/usr/bin/env python3
"""
M7b — SnS -> SnS_remake Mission Templates Migration.

Actions:
  1. Generate `module_system/sns_mission_templates.py` containing:
       - All 65 `common_sns_*` triggers (translated cleanly via SnSTranslator)
       - The 19 SnS helper triggers referenced by SnS-only MTs (`common_arena_*`,
         `common_sneak_*`, `common_before_mission_start_banners`, `common_tab_leave_allowed`)
       - The 7 SnS inline hooks for shared MTs (`town_center` Oak/Ash/Thorn/Pothinus,
         `village_center` Great Artificer/Jack Frost, `town_default` Fates tab guard)
       - All 18 SnS-only mission templates (`barter_town`, `nightmare_realm_solid_and_shade`,
         `fairy_realm_solid_and_shade`, `homestead_solid_and_shade`, `ivory_temple_solid_and_shade`,
         `graeae_duel_solid_and_shade`, `izanagi_duel_solid_and_shade`,
         `arena_duel_solid_and_shade`, `arena_duel_solid_and_shade_bleak`, `whalebelly`,
         `thomas`, `usherwood_solid_and_shade`, `nomar_solid_and_shade`,
         `sneak_caught_graverobbing_fight`, `arena_melee_fight_necropolis`,
         `custom_battle`, `custom_battle_5`, `custom_battle_siege`), keeping spawn
         override item lists unquoted and translating all trigger blocks!
  2. Wire `common_battle_order_panel` in `module_mission_templates.py` with the
     SnS `$background_answer_4 == cb4_blind` / `$blinded == 1` -> `prsnt_blindness` check.
  3. Attach every `common_sns_*` trigger + the 6 town/village inline hooks to the
     exact matching shared Warband mission templates in `module_mission_templates.py`
     (via programmatic post-processing at the bottom of `module_mission_templates.py`,
     preserving 100% of Lab's existing triggers, `formations_v5`, and
     `common_punk_mounts_and_special_gear_fx`!).
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "module_system"
SNS = Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))

sys.path.insert(0, str(ROOT / "tools"))
from sns_code_translator import SnSTranslator


def get_top_level_vars(src: str) -> dict[str, tuple[int, int]]:
    tree = ast.parse(src)
    out = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            nm = n.targets[0].id
            if nm != "mission_templates":
                out[nm] = (n.lineno, n.end_lineno)
    return out


def get_mission_templates_ast(src: str) -> dict[str, ast.Tuple]:
    tree = ast.parse(src)
    out = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "mission_templates":
            for elt in n.value.elts:
                if isinstance(elt, ast.Tuple) and len(elt.elts) >= 6:
                    mt_name = ast.literal_eval(elt.elts[0])
                    out[mt_name] = elt
    return out


def slice_lines(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[start - 1 : end])


def translate_trigger_tuple_src(src: str, tr: SnSTranslator) -> str:
    """Translate a single trigger tuple `(interval, delay, rearm, [conds], [consqs])`."""
    # All lines inside a trigger tuple are either the header `(interval, ... [` or op lines `(...)`
    out_lines = []
    for ln in src.splitlines():
        st = ln.lstrip()
        if not st or st.startswith("#"):
            out_lines.append(ln)
        elif re.match(r'^(?:[A-Za-z0-9_]+\s*=\s*)?\(\s*(?:\d|ti_|-)', st):
            # Trigger header line `(0.0, 0.0, 0.0, [` or `common_foo = (ti_..., [`
            out_lines.append(ln)
        elif st.startswith("("):
            out_lines.append(tr._rewrite_op_line(ln))
        else:
            out_lines.append(tr._quote_tokens_in_line(ln))
    return "\n".join(out_lines)


def translate_mt_tuple(elt: ast.Tuple, sns_lines: list[str], tr: SnSTranslator) -> str:
    """
    Reconstruct a mission template tuple keeping spawn records (elt.elts[4]) untouched
    (so override item lists `[itm_foo]` stay integer IDs from ID_items) while translating
    every inline trigger in elt.elts[5]!
    """
    mt_name = ast.literal_eval(elt.elts[0])
    flags_src = ast.get_source_segment("\n".join(sns_lines), elt.elts[1])
    type_src = ast.get_source_segment("\n".join(sns_lines), elt.elts[2])
    desc_src = ast.get_source_segment("\n".join(sns_lines), elt.elts[3])
    spawns_src = slice_lines(sns_lines, elt.elts[4].lineno, elt.elts[4].end_lineno)
    # Strip leading text before `[` if on same line as previous arg
    lbr = spawns_src.find("[")
    rbr = spawns_src.rfind("]")
    spawns_clean = spawns_src[lbr : rbr + 1]

    # Triggers list elt.elts[5]
    trig_items = []
    for t in elt.elts[5].elts:
        if isinstance(t, ast.Name):
            trig_items.append(f"    {t.id},")
        else:
            raw_t = slice_lines(sns_lines, t.lineno, t.end_lineno)
            # Strip trailing comma on last line if present so we emit cleanly
            raw_t = raw_t.rstrip()
            if raw_t.endswith(","):
                raw_t = raw_t[:-1]
            # Strip leading whitespace before `(`
            t_trans = translate_trigger_tuple_src(raw_t, tr)
            trig_items.append(t_trans + ",")

    return (
        f'  ("{mt_name}", {flags_src}, {type_src},\n'
        f'    {desc_src},\n'
        f'    {spawns_clean},\n'
        f'    [\n' + "\n".join(trig_items) + '\n    ],\n'
        f'  ),'
    )


def main() -> None:
    tr = SnSTranslator()
    sns_src = (SNS / "module_mission_templates.py").read_text(encoding="utf-8", errors="ignore")
    lab_src = (LAB / "module_mission_templates.py").read_text(encoding="utf-8", errors="ignore")
    sns_lines = sns_src.splitlines()

    sns_vars = get_top_level_vars(sns_src)
    lab_vars = get_top_level_vars(lab_src)
    sns_mts = get_mission_templates_ast(sns_src)
    lab_mts = get_mission_templates_ast(lab_src)

    sns_only_mts = sorted(set(sns_mts) - set(lab_mts))
    common_sns_vars = sorted(v for v in sns_vars if v.startswith("common_sns_"))

    # Collect helper trigger vars used by SnS-only MTs that are not in Lab and not common_sns_*
    helper_vars_set: set[str] = set()
    for mt in sns_only_mts:
        for t in sns_mts[mt].elts[5].elts:
            if isinstance(t, ast.Name) and t.id not in lab_vars and not t.id.startswith("common_sns_"):
                helper_vars_set.add(t.id)
    helper_vars = sorted(helper_vars_set)

    # Also check shared trigger vars used by SnS-only MTs that ARE in Lab -> we'll import them from module_mission_templates or define aliases!
    lab_used_by_sns_mts = sorted({
        t.id
        for mt in sns_only_mts
        for t in sns_mts[mt].elts[5].elts
        if isinstance(t, ast.Name) and t.id in lab_vars
    })

    print(f"Exporting {len(common_sns_vars)} common_sns_* + {len(helper_vars)} helper vars + {len(sns_only_mts)} SnS-only MTs.")
    print(f"Shared Lab trigger vars referenced by SnS-only MTs ({len(lab_used_by_sns_mts)}): {lab_used_by_sns_mts}")

    # 1. Translate all common_sns_* and helper trigger vars
    var_blocks: list[str] = []
    for v in common_sns_vars + helper_vars:
        s, e = sns_vars[v]
        raw = slice_lines(sns_lines, s, e)
        var_blocks.append(translate_trigger_tuple_src(raw, tr))

    # 2. Extract the 7 SnS inline hooks on shared MTs (town_center x4, village_center x2, town_default Fates tab x1)
    inline_hooks: dict[str, list[str]] = {}
    # town_center L5019-5028, 5029-5038, 5039-5048, 5052-5058
    tc_inline = []
    for t in sns_mts["town_center"].elts[5].elts:
        if not isinstance(t, ast.Name):
            raw = slice_lines(sns_lines, t.lineno, t.end_lineno).rstrip().rstrip(",")
            if any(k in raw for k in ["$oakdeath", "$ashdeath", "$thorndeath", "$Pothinusdead"]):
                tc_inline.append(translate_trigger_tuple_src(raw, tr))
    assert len(tc_inline) == 4, f"Expected 4 town_center SnS inline hooks, got {len(tc_inline)}"
    inline_hooks["town_center"] = tc_inline

    vc_inline = []
    for t in sns_mts["village_center"].elts[5].elts:
        if not isinstance(t, ast.Name):
            raw = slice_lines(sns_lines, t.lineno, t.end_lineno).rstrip().rstrip(",")
            if any(k in raw for k in ["$greatartificer", "$byejack"]):
                vc_inline.append(translate_trigger_tuple_src(raw, tr))
    assert len(vc_inline) == 2, f"Expected 2 village_center SnS inline hooks, got {len(vc_inline)}"
    inline_hooks["village_center"] = vc_inline

    td_fates = None
    for t in sns_mts["town_default"].elts[5].elts:
        if not isinstance(t, ast.Name):
            raw = slice_lines(sns_lines, t.lineno, t.end_lineno).rstrip().rstrip(",")
            if "$futureforetold" in raw:
                td_fates = translate_trigger_tuple_src(raw, tr)
    assert td_fates is not None, "town_default Fates ti_tab_pressed hook not found!"

    ban_spawn = None
    for t in sns_mts["bandits_at_night"].elts[5].elts:
        if not isinstance(t, ast.Name):
            raw = slice_lines(sns_lines, t.lineno, t.end_lineno).rstrip().rstrip(",")
            if "trp_much" in raw and "ti_on_agent_spawn" in raw:
                ban_spawn = translate_trigger_tuple_src(raw, tr)
    assert ban_spawn is not None, "bandits_at_night ti_on_agent_spawn hook not found!"

    # 3. Map shared MT name -> list of common_sns_* triggers SnS attaches to it
    shared_mt_sns_triggers: dict[str, list[str]] = {}
    for mt in sorted(set(sns_mts) & set(lab_mts)):
        attached = [
            t.id
            for t in sns_mts[mt].elts[5].elts
            if isinstance(t, ast.Name) and t.id.startswith("common_sns_")
        ]
        if attached:
            shared_mt_sns_triggers[mt] = attached

    # 4. Build SnS-only mission template definitions (inside a builder function taking lab_ns so shared Lab trigger vars resolve cleanly!)
    mt_blocks = [translate_mt_tuple(sns_mts[mt], sns_lines, tr) for mt in sns_only_mts]

    # Build module_system/sns_mission_templates.py
    lab_unpack = "\n".join(f'  {v} = lab_ns["{v}"]' for v in lab_used_by_sns_mts)

    shared_attach_lines = []
    for mt, tlist in sorted(shared_mt_sns_triggers.items()):
        t_refs = ", ".join(tlist)
        shared_attach_lines.append(f'  "{mt}": [{t_refs}],')

    out_code = f'''# -*- coding: utf-8 -*-
# Auto-generated by tools/sns_m7b_apply_mission_templates.py (M7b)
# Solid & Shade mission templates, 65 common_sns_* triggers, and shared-MT hooks.

from header_common import *
from header_operations import *
from header_mission_templates import *
from header_animations import *
from header_sounds import *
from header_music import *
from header_items import *
from header_triggers import *
from module_constants import *
from ID_items import *
from ID_troops import *
from ID_factions import *
from ID_scenes import *
from ID_strings import *

# --- 65 common_sns_* triggers + 19 SnS-only MT helpers ---
''' + "\n\n".join(var_blocks) + f'''

# --- SnS inline hooks for shared town_center / village_center / town_default ---
sns_town_center_inline_hooks = [
''' + ",\n".join(inline_hooks["town_center"]) + '''
]

sns_village_center_inline_hooks = [
''' + ",\n".join(inline_hooks["village_center"]) + '''
]

sns_town_default_fates_tab_trigger = ''' + td_fates + '''

sns_bandits_at_night_spawn_trigger = ''' + ban_spawn + '''

sns_shared_mt_triggers = {
''' + "\n".join(shared_attach_lines) + '''
}


def apply_sns_mission_templates(mission_templates, lab_ns):
  """Attach SnS triggers to shared Lab MTs and append all 18 SnS-only MTs."""
''' + lab_unpack + '''

  sns_only_mts = [
''' + "\n".join(mt_blocks) + '''
  ]

  # 1. Attach common_sns_* triggers & inline hooks to shared Lab mission templates
  for idx, mt in enumerate(mission_templates):
    mt_name = mt[0]
    extra = list(sns_shared_mt_triggers.get(mt_name, []))
    if mt_name == "town_center":
      extra.extend(sns_town_center_inline_hooks)
    elif mt_name == "village_center":
      extra.extend(sns_village_center_inline_hooks)

    trigs = list(mt[5])
    changed = False
    if mt_name == "town_default":
      # Replace simple Native ti_tab_pressed with Fates-aware ti_tab_pressed
      for ti, trig in enumerate(trigs):
        if isinstance(trig, tuple) and len(trig) >= 5 and trig[0] == ti_tab_pressed:
          trigs[ti] = sns_town_default_fates_tab_trigger
          changed = True
          break
    elif mt_name == "bandits_at_night":
      # Replace Native ti_on_agent_spawn so SnS undead/companions stay on player team
      for ti, trig in enumerate(trigs):
        if isinstance(trig, tuple) and len(trig) >= 5 and trig[0] == ti_on_agent_spawn:
          trigs[ti] = sns_bandits_at_night_spawn_trigger
          changed = True
          break
    if extra:
      trigs.extend(extra)
      changed = True
    if changed:
      mission_templates[idx] = (mt[0], mt[1], mt[2], mt[3], mt[4], trigs)

  # 2. Append all 18 SnS-only mission templates
  mission_templates.extend(sns_only_mts)
'''

    out_path = LAB / "sns_mission_templates.py"
    out_path.write_text(out_code, encoding="utf-8")
    print(f"Wrote {out_path} ({len(out_code.splitlines())} lines). Translator stats: {tr.stats}")

    # 5. Wire blind-player order panel guard + apply_sns_mission_templates into module_mission_templates.py
    lab_p = LAB / "module_mission_templates.py"
    txt = lab_p.read_text(encoding="utf-8")

    # 5a. Hook common_battle_order_panel for cb4_blind / $blinded
    blind_marker = '# [SnS M7b] blind player order panel'
    if blind_marker not in txt:
        m = re.search(r'(common_battle_order_panel\s*=\s*\(.*?\]\s*\))', txt, re.S)
        assert m, "common_battle_order_panel not found in Lab module_mission_templates.py!"
        blk = m.group(1)
        assert '(start_presentation, "prsnt_battle"),' in blk, "start_presentation prsnt_battle not in common_battle_order_panel!"
        new_blk = blk.replace(
            '(start_presentation, "prsnt_battle"),',
            '(try_begin),  # [SnS M7b] blind player order panel\n'
            '         (this_or_next|eq, "$background_answer_4", cb4_blind),\n'
            '         (eq, "$blinded", 1),\n'
            '         (start_presentation, "prsnt_blindness"),\n'
            '       (else_try),\n'
            '         (start_presentation, "prsnt_battle"),\n'
            '       (try_end),',
            1,
        )
        txt = txt[:m.start()] + new_blk + txt[m.end():]
        print("  [hooked] common_battle_order_panel (cb4_blind / $blinded)")
    else:
        print("  [skip already hooked] common_battle_order_panel")

    # 5b. Append apply_sns_mission_templates at very end
    end_marker = "# BEGIN SNS_MISSION_TEMPLATES_IMPORT"
    if end_marker not in txt:
        txt = txt.rstrip() + """

# BEGIN SNS_MISSION_TEMPLATES_IMPORT (M7b)
from sns_mission_templates import apply_sns_mission_templates
apply_sns_mission_templates(mission_templates, globals())
# END SNS_MISSION_TEMPLATES_IMPORT
"""
        print("  [appended] apply_sns_mission_templates(mission_templates, globals())")
    else:
        print("  [skip already appended] sns_mission_templates import")

    lab_p.write_text(txt, encoding="utf-8")
    print("M7b mission templates application COMPLETE!")


if __name__ == "__main__":
    main()
