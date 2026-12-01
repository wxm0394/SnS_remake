#!/usr/bin/env python3
"""
Shared SnS_ModuleSystem -> SnS_remake (Warband 1.174) code translator.

Responsibilities:
  1. Resolve bare integer entity IDs in entity-typed operations using SnS ID_*.py reverse maps.
  2. Quote unquoted SnS ID_* symbols inside operation tuples into Warband tagged strings:
       - menu_<x>  -> "mnu_<x>"
       - mst_<x>   -> "mt_<x>"
       - itm_/trp_/p_/pt_/fac_/scn_/qst_/str_/mesh_/snd_/track_/psys_/prsnt_/
         icon_/anim_/spr_/script_/tableau_/skl_<x> -> "<sym>"
     Validates every symbol against SnS ID_*.py so keywords/helpers like
     menu_text_color, str_store_string, script_param_1, slot_*, cb*, key_*, gk_*
     are NEVER touched.
  3. Rewrite broken SnS inline `(is_between, ":var", itm_A, itm_B)` checks into
     `slot_item_sns_group` bitmask checks (using plans/sns_migration/item_groups.json).
  4. Translate deprecated 1.011 constants (`gk_order_follow` -> `gk_view_orders`).
  5. Preserve dialog speaker expressions (`[trp_foo|plyr, ...]`) and mission template
     spawn override lists (`[itm_foo, ...]`) unquoted when using the structured helpers.
"""

from __future__ import annotations

import ast
import io
import json
import re
import sys
import tokenize
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
SNS_DIR = Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))
PLANS_DIR = ROOT / "plans" / "sns_migration"

# SnS ID_*.py -> (etype, prefix_in_ID_file, warband_tag)
ID_SPECS: List[Tuple[str, str, str, str]] = [
    ("ID_troops", "trp", "trp_", "trp_"),
    ("ID_items", "itm", "itm_", "itm_"),
    ("ID_parties", "p", "p_", "p_"),
    ("ID_party_templates", "pt", "pt_", "pt_"),
    ("ID_factions", "fac", "fac_", "fac_"),
    ("ID_scenes", "scn", "scn_", "scn_"),
    ("ID_menus", "mnu", "menu_", "mnu_"),
    ("ID_quests", "qst", "qst_", "qst_"),
    ("ID_strings", "str", "str_", "str_"),
    ("ID_meshes", "mesh", "mesh_", "mesh_"),
    ("ID_sounds", "snd", "snd_", "snd_"),
    ("ID_music", "track", "track_", "track_"),
    ("ID_particle_systems", "psys", "psys_", "psys_"),
    ("ID_presentations", "prsnt", "prsnt_", "prsnt_"),
    ("ID_map_icons", "icon", "icon_", "icon_"),
    ("ID_animations", "anim", "anim_", "anim_"),
    ("ID_scene_props", "spr", "spr_", "spr_"),
    ("ID_scripts", "script", "script_", "script_"),
    ("ID_tableau_materials", "tableau", "tableau_", "tableau_"),
    ("ID_mission_templates", "mt", "mst_", "mt_"),
    ("ID_skills", "skl", "skl_", "skl_"),
]

# Authoritative (op_name, 1-based arg_idx) -> etype for bare-int resolution
# NOTE: NEVER include ops where arg=0 is a register destination (e.g. store_troop_kind_count arg1 is reg0!)
# or where 0 means "clear/none" (e.g. party_set_banner_icon arg2=0).
BARE_INT_OP_ARGS: Dict[Tuple[str, int], str] = {
    ("store_troop_kind_count", 2): "trp",
    ("store_item_kind_count", 2): "itm",
    ("party_count_members_of_type", 2): "p",
    ("party_count_members_of_type", 3): "trp",
    ("party_count_companions_of_type", 2): "p",
    ("party_count_companions_of_type", 3): "trp",
    ("party_count_prisoners_of_type", 2): "p",
    ("party_count_prisoners_of_type", 3): "trp",
    ("party_add_members", 1): "p",
    ("party_add_members", 2): "trp",
    ("party_remove_members", 1): "p",
    ("party_remove_members", 2): "trp",
    ("party_add_prisoners", 1): "p",
    ("party_add_prisoners", 2): "trp",
    ("party_remove_prisoners", 1): "p",
    ("party_remove_prisoners", 2): "trp",
    ("party_add_leader", 1): "p",
    ("party_add_leader", 2): "trp",
    ("party_can_join_party", 1): "p",
    ("party_can_join_party", 2): "p",
    ("distribute_party_among_party_group", 1): "p",
    ("distribute_party_among_party_group", 2): "p",
    ("troop_add_item", 1): "trp",
    ("troop_add_item", 2): "itm",
    ("troop_add_items", 1): "trp",
    ("troop_add_items", 2): "itm",
    ("troop_remove_item", 1): "trp",
    ("troop_remove_item", 2): "itm",
    ("troop_remove_items", 1): "trp",
    ("troop_remove_items", 2): "itm",
    ("troop_has_item_equipped", 1): "trp",
    ("troop_has_item_equipped", 2): "itm",
    ("player_has_item", 1): "itm",
    ("troop_loot_troop", 1): "trp",
    ("troop_loot_troop", 2): "trp",
    ("add_companion_party", 1): "trp",
    ("change_screen_map_conversation", 1): "trp",
    ("set_passage_menu", 1): "mnu",
    ("party_add_particle_system", 1): "p",
    ("party_add_particle_system", 2): "psys",
    ("jump_to_menu", 1): "mnu",
    ("jump_to_scene", 1): "scn",
    ("set_jump_mission", 1): "mt",
    ("start_presentation", 1): "prsnt",
    ("play_sound", 1): "snd",
    ("play_track", 1): "track",
    ("create_mesh_overlay", 2): "mesh",
    ("add_troop_to_site", 1): "trp",
    ("add_troop_to_site", 2): "scn",
    ("remove_troop_from_site", 1): "trp",
    ("remove_troop_from_site", 2): "scn",
    ("spawn_around_party", 1): "p",
    ("spawn_around_party", 2): "pt",
}

# Script-specific bare-int args: (script_name, 1-based param_idx after script_name) -> etype
# Note: in (call_script, "script_foo", p1, p2, ...), p1 is arg index 2 in tuple (op=0, script=1, p1=2...).
SCRIPT_BARE_INT_PARAMS: Dict[Tuple[str, int], str] = {
    ("script_set_items_for_tournament", 10): "itm",  # armor_item_begin (>0 only)
    ("script_set_items_for_tournament", 11): "itm",  # helm_item_begin (>0 only)
    ("script_troop_add_gold", 2): "trp",             # troop_no (0 -> trp_player)
    ("script_change_player_relation_with_troop", 2): "trp",
}


class SnSTranslator:
    def __init__(self, sns_dir: Path = SNS_DIR, plans_dir: Path = PLANS_DIR):
        self.sns_dir = sns_dir
        self.plans_dir = plans_dir
        # symbol_name -> warband_quoted_name (e.g. "menu_town" -> "mnu_town")
        self.sym_to_tag: Dict[str, str] = {}
        # etype -> {int_id: warband_quoted_name}
        self.rev_id: Dict[str, Dict[int, str]] = {}
        self._load_id_maps()
        # (begin_sym, end_sym) -> group_const_name
        self.broken_ranges: Dict[Tuple[str, str], str] = {}
        self._load_item_groups()
        # Non-item broken troop ranges -> single-op boolean troop slot (`troop_slot_eq, var, slot, 1`)
        self.broken_troop_ranges: Dict[Tuple[str, str], str] = {
            ("trp_infected1", "trp_plaguerats"): "slot_troop_sns_is_infected",
            ("trp_bloodpreserverleader", "trp_hades"): "slot_troop_sns_is_cultist_ldr",
            ("trp_constable_hareck", "trp_guide"): "slot_troop_sns_is_hareck_grp",
            ("trp_much", "trp_swadian_recruit"): "slot_troop_sns_is_much_grp",
        }
        # Simple exact endpoint remaps for contiguous blocks whose sentinel shifted in Lab
        self.range_endpoint_remaps: Dict[Tuple[str, str], Tuple[str, str]] = {
            ("pt_rabbits", "pt_looters"): ('"pt_rabbits"', '"pt_slayers"'),
        }
        # Exact bare-integer entity range rewrites: (a, b) -> (new_a_expr, new_b_expr, var_filter_substrings_or_None)
        self.bare_int_range_remaps: Dict[Tuple[int, int], Tuple[str, str]] = {
            (14, 21): ('"fac_kingdom_1"', '"fac_kingdoms_end"'),
            (14, 20): ('"fac_kingdom_1"', '"fac_kingdom_6"'),
            (15, 21): ('"fac_kingdom_2"', '"fac_kingdoms_end"'),
            (19, 37): ('"p_town_1"', '"p_town_19"'),
            (19, 38): ('"p_town_1"', '"p_town_19"'),
            (22, 34): ('"trp_farmer"', '"trp_mercenary_cavalry"'),
            (248, 256): ('"trp_looter"', '"trp_manhunter"'),
            (323, 339): ('"trp_npc1"', '"trp_npc17"'),
            (339, 357): ('"trp_npc17"', '"trp_kingdom_1_lord"'),
            (323, 491): ('"trp_npc1"', '"trp_knight_1_1_wife"'),
            (357, 491): ('"trp_kingdom_1_lord"', '"trp_knight_1_1_wife"'),
            (347, 489): ("banner_scene_props_begin", "banner_scene_props_end_minus_one"),
            (0, 491): ('"trp_player"', '"trp_knight_1_1_wife"'),
        }
        # Stats
        self.stats = {
            "bare_ints_resolved": 0,
            "syms_quoted": 0,
            "ranges_rewritten": 0,
            "deprecated_fixed": 0,
        }

    def _load_id_maps(self) -> None:
        id_pat = re.compile(r'^([A-Za-z0-9_]+)\s*=\s*(\d+)\s*$')
        for mod_name, etype, src_pref, wb_pref in ID_SPECS:
            p = self.sns_dir / f"{mod_name}.py"
            rev: Dict[int, str] = {}
            if p.exists():
                for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                    m = id_pat.match(ln.strip())
                    if not m:
                        continue
                    sym, val = m.group(1), int(m.group(2))
                    if sym.startswith(src_pref):
                        wb_sym = wb_pref + sym[len(src_pref):]
                    else:
                        wb_sym = sym
                    self.sym_to_tag[sym] = wb_sym
                    rev.setdefault(val, wb_sym)
            self.rev_id[etype] = rev

    def _load_item_groups(self) -> None:
        p = self.plans_dir / "item_groups.json"
        if not p.exists():
            return
        data = json.loads(p.read_text(encoding="utf-8"))
        for grp_name, info in data.items():
            # Only rewrite is_between groups (not the economy try_for_range horse_meat..wooden_stick)
            refs = info.get("refs", [])
            if any(r[1] == "is_between" for r in refs):
                b = info["begin"]
                e = info["end"]
                self.broken_ranges[(b, e)] = grp_name

    def resolve_int(self, etype: str, val: int) -> Optional[str]:
        if val < 0:
            return None
        return self.rev_id.get(etype, {}).get(val)

    def _rewrite_op_line(self, line: str) -> str:
        """Translate a single operation line (indent + (op, args...) + trailing)."""
        # Match leading whitespace + single op tuple on the line
        m = re.match(r'^(\s*)\(\s*([A-Za-z0-9_|]+)\s*(,(.*))?\)\s*(,?)\s*(#.*)?$', line)
        if not m:
            return self._quote_tokens_in_line(line)

        indent = m.group(1)
        raw_op = m.group(2)
        has_args = m.group(3) is not None
        args_str = m.group(4) if has_args else ""
        comma = m.group(5)
        comment = (" " + m.group(6)) if m.group(6) else ""
        base_op = raw_op.split("|")[-1].strip()

        if not has_args:
            return line

        # Parse args via AST so we never break strings/commas
        try:
            tup = ast.parse(f"({args_str},)").body[0].value
            elts = tup.elts
        except Exception:
            return self._quote_tokens_in_line(line)

        # 1. Check broken is_between / try_for_range / store_random_in_range rewrites
        if base_op in ("is_between", "try_for_range", "try_for_range_backwards", "store_random_in_range") and len(elts) == 3:
            def _sym_of(n):
                if isinstance(n, ast.Name):
                    return n.id
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    return n.value
                return None

            s1, s2 = _sym_of(elts[1]), _sym_of(elts[2])
            var_src = ast.unparse(elts[0]).replace("'", '"')
            prefix_mods = raw_op[:-len(base_op)]  # e.g. "", "neg|", "this_or_next|"

            # 1a. Broken SnS item ranges (is_between -> 3-op bitmask check)
            if base_op == "is_between" and (s1, s2) in self.broken_ranges and raw_op == "is_between":
                grp = self.broken_ranges[(s1, s2)]
                self.stats["ranges_rewritten"] += 1
                return (
                    f'{indent}(item_get_slot, ":sns_igrp", {var_src}, slot_item_sns_group),\n'
                    f'{indent}(val_and, ":sns_igrp", {grp}),\n'
                    f'{indent}(gt, ":sns_igrp", 0){comma}  # rewritten from {s1}..{s2}'
                )

            # 1b. Broken SnS troop ranges -> 1-op boolean slot check (supports neg| & this_or_next|!)
            if base_op == "is_between" and (s1, s2) in self.broken_troop_ranges:
                slot_const = self.broken_troop_ranges[(s1, s2)]
                self.stats["ranges_rewritten"] += 1
                return f'{indent}({prefix_mods}troop_slot_eq, {var_src}, {slot_const}, 1){comma}  # rewritten from {s1}..{s2}'

            # 1c. Exact endpoint remap (e.g. pt_rabbits..pt_looters -> pt_rabbits..pt_slayers)
            if (s1, s2) in self.range_endpoint_remaps:
                na, nb = self.range_endpoint_remaps[(s1, s2)]
                self.stats["ranges_rewritten"] += 1
                return f'{indent}({raw_op}, {var_src}, {na}, {nb}){comma}{comment}'

            # 1d. Bare integer entity ranges (guarded against non-entity numeric vars)
            if (
                isinstance(elts[1], ast.Constant) and isinstance(elts[1].value, int) and not isinstance(elts[1].value, bool)
                and isinstance(elts[2], ast.Constant) and isinstance(elts[2].value, int) and not isinstance(elts[2].value, bool)
            ):
                pair = (elts[1].value, elts[2].value)
                vlow = var_src.lower()
                is_numeric_var = any(k in vlow for k in ("rand", "birthday", "fairy", "progress", "sacrifice", "plague", "hp", "level", "dist", "proof", "interlude", "mult"))
                if pair in self.bare_int_range_remaps and not is_numeric_var:
                    # For store_random_in_range, only rewrite town rolls (19, 38)
                    if base_op != "store_random_in_range" or (pair == (19, 38) and ("town" in vlow or "center" in vlow or "party" in vlow)):
                        na, nb = self.bare_int_range_remaps[pair]
                        self.stats["ranges_rewritten"] += 1
                        return f'{indent}({raw_op}, {var_src}, {na}, {nb}){comma}  # rewritten from {pair[0]}..{pair[1]}'

        # 2. Rewrite each argument cleanly
        # Detect call_script target name for script-specific bare-int resolution
        called_script = None
        if base_op == "call_script" and len(elts) >= 1:
            n0 = elts[0]
            if isinstance(n0, ast.Constant) and isinstance(n0.value, str):
                called_script = n0.value
            elif isinstance(n0, ast.Name):
                called_script = n0.id

        # Extract exact argument source slices using Python tokenize (preserves formatting & strings)
        arg_slices = self._split_top_level_args(args_str)
        if len(arg_slices) != len(elts):
            return self._quote_tokens_in_line(line)

        new_args = []
        for idx, (node, raw_arg) in enumerate(zip(elts, arg_slices), start=1):
            a_stripped = raw_arg.strip()
            # Check bare int literal
            if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
                val = node.value
                et = BARE_INT_OP_ARGS.get((base_op, idx))
                if not et and called_script:
                    et = SCRIPT_BARE_INT_PARAMS.get((called_script, idx))
                    # For set_items_for_tournament, only resolve positive item IDs (-1 means none)
                    if et and called_script == "script_set_items_for_tournament" and val <= 0:
                        et = None
                if et:
                    resolved = self.resolve_int(et, val)
                    if resolved:
                        self.stats["bare_ints_resolved"] += 1
                        new_args.append(f'"{resolved}"')
                        continue
            # Otherwise translate tokens inside this argument
            new_args.append(self._quote_tokens_in_line(a_stripped))

        # Check deprecated op/key tokens
        fixed_op = raw_op
        return f"{indent}({fixed_op}, {', '.join(new_args)}){comma}{comment}"

    @staticmethod
    def _split_top_level_args(s: str) -> List[str]:
        parts = []
        buf = []
        depth = 0
        in_str = None
        esc = False
        for ch in s:
            if in_str:
                buf.append(ch)
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == in_str:
                    in_str = None
            else:
                if ch in ("'", '"'):
                    in_str = ch
                    buf.append(ch)
                elif ch in "([{":
                    depth += 1
                    buf.append(ch)
                elif ch in ")]}":
                    depth -= 1
                    buf.append(ch)
                elif ch == "," and depth == 0:
                    parts.append("".join(buf))
                    buf = []
                else:
                    buf.append(ch)
        tail = "".join(buf)
        if tail.strip():
            parts.append(tail)
        return parts

    def _quote_tokens_in_line(self, text: str) -> str:
        """Tokenize Python text safely; quote bare NAME tokens present in SnS ID_* maps."""
        if not text.strip():
            return text
        try:
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
        except tokenize.TokenError:
            return text

        # Rebuild using exact column offsets on single-line text
        if "\n" in text:
            return "\n".join(self._quote_tokens_in_line(ln) for ln in text.splitlines())

        out = []
        last_col = 0
        for tok in tokens:
            if tok.type in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT):
                continue
            scol = tok.start[1]
            ecol = tok.end[1]
            if scol > last_col:
                out.append(text[last_col:scol])
            s = tok.string
            if tok.type == tokenize.NAME:
                if s == "gk_order_follow":
                    self.stats["deprecated_fixed"] += 1
                    out.append("gk_view_orders")
                elif s in self.sym_to_tag:
                    self.stats["syms_quoted"] += 1
                    out.append(f'"{self.sym_to_tag[s]}"')
                else:
                    out.append(s)
            elif tok.type == tokenize.STRING:
                # Also normalize any already-quoted "menu_xxx" or "mst_xxx" if present
                out.append(s)
            else:
                out.append(s)
            last_col = ecol
        if last_col < len(text):
            out.append(text[last_col:])
        return "".join(out)

    def translate_ops_block(self, code: str) -> str:
        """Translate a multi-line block of Warband operations (scripts, trigger blocks, menu/dialog code blocks)."""
        out_lines = []
        for ln in code.splitlines():
            stripped = ln.lstrip()
            if not stripped or stripped.startswith("#"):
                out_lines.append(ln)
            elif stripped.startswith("("):
                out_lines.append(self._rewrite_op_line(ln))
            else:
                # Could be continuation line or bracket/header
                out_lines.append(self._quote_tokens_in_line(ln))
        return "\n".join(out_lines)

    def translate_dialog_block(self, code: str) -> str:
        """
        Translate a SnS dialog block while keeping speaker troop IDs unquoted!
        Speaker lines look like: `[trp_foo|plyr, "state", [` or `[anyone, "state", [`
        """
        out_lines = []
        for ln in code.splitlines():
            stripped = ln.lstrip()
            if not stripped or stripped.startswith("#"):
                out_lines.append(ln)
            elif stripped.startswith("[") and not stripped.startswith("[["):
                # Dialog header line: keep speaker (1st element) unquoted!
                # Rarely there might be ops on the same line after `[`, handle safely:
                # In SnS dialogs, header line is always `[speaker, "in_state", [` with ops on subsequent lines.
                out_lines.append(ln)
            elif stripped.startswith("("):
                out_lines.append(self._rewrite_op_line(ln))
            else:
                out_lines.append(self._quote_tokens_in_line(ln))
        return "\n".join(out_lines)

    def translate_menu_block(self, code: str) -> str:
        """
        Translate a SnS menu tuple block.
        Menu header lines `("menu_id", mnf_..., "text", "mesh_or_none", [` have no bare ID ops
        (and `menu_text_color` is NOT in ID_menus so it is untouched anyway).
        """
        out_lines = []
        for ln in code.splitlines():
            stripped = ln.lstrip()
            if not stripped or stripped.startswith("#"):
                out_lines.append(ln)
            elif stripped.startswith("(") and (
                re.match(r'^\(\s*"[^"]+"\s*,', stripped)
            ):
                # Menu header or option header: `("id", [...], "text", [` -> DO NOT run op-rewriter,
                # only keep as-is (Wait: could a menu option have inline ops on same line? No in SnS,
                # SnS splits ops onto separate lines. Still check if 2nd arg is a list or flag!)
                out_lines.append(ln)
            elif stripped.startswith("("):
                out_lines.append(self._rewrite_op_line(ln))
            else:
                out_lines.append(self._quote_tokens_in_line(ln))
        return "\n".join(out_lines)


def _self_test() -> None:
    tr = SnSTranslator()
    sample = """
    (party_remove_members, 0, 38, 1),
    (party_remove_prisoners, 0, 838, 1),
    (store_troop_kind_count, 0, 248),
    (set_passage_menu, 563),
    (set_jump_mission, mst_sneak_caught_graverobbing_fight),
    (jump_to_menu, menu_town),
    (call_script, "script_set_items_for_tournament", 50, 50, 50, 50, 50, 50, 50, 50, -1, 530),
    (call_script, "script_troop_add_gold", 0, reg1),
    (party_add_particle_system, ":village_no", 42),
    (party_set_banner_icon, ":center_no", 0),
    (is_between, ":item_no", itm_deathscythe, itm_rasputinstaff),
    (game_key_clicked, gk_order_follow),
    (str_store_string, s1, str_empty_string),
    (eq, ":skill_no", skl_leadership),
    (try_begin),
    """
    out = tr.translate_ops_block(sample)
    print(out)
    print("STATS:", tr.stats)
    assert '"p_main_party", "trp_mother", 1' in out
    assert '"p_main_party", "trp_spy", 1' in out
    assert '(store_troop_kind_count, 0, "trp_looter")' in out
    assert '(set_passage_menu, "mnu_town")' in out
    assert '(set_jump_mission, "mt_sneak_caught_graverobbing_fight")' in out
    assert '(jump_to_menu, "mnu_town")' in out
    assert '-1, "itm_ghasthead")' in out
    assert '"script_troop_add_gold", "trp_player", reg1' in out
    assert '"psys_map_village_fire")' in out
    assert '(party_set_banner_icon, ":center_no", 0)' in out
    assert 'slot_item_sns_group' in out and 'sns_itm_grp_deathscythe_to_rasputinstaff' in out
    assert 'gk_view_orders' in out
    assert '(str_store_string, s1, "str_empty_string")' in out
    assert '"skl_leadership"' in out
    print("SELF-TEST PASSED 100%!")


if __name__ == "__main__":
    _self_test()
