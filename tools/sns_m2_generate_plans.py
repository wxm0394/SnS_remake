from pathlib import Path
#!/usr/bin/env python3
"""
M2 Generator: Produce all 6 authoritative SnS -> SnS_remake migration mapping tables,
machine-readable JSON specs, and master checklist CSV under plans/sns_migration/.
"""
import ast
import csv
import glob
import json
import os
import pathlib
import re
import sys

LAB = pathlib.Path(__file__).resolve().parent.parent
SNS = pathlib.Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))
ORIG = LAB.parent / "SolidAndShadeWB"
OUT = LAB / "plans" / "sns_migration"
OUT.mkdir(parents=True, exist_ok=True)


def load_id_map(path: pathlib.Path) -> dict[str, int]:
    d = {}
    if not path.exists():
        return d
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^([a-zA-Z0-9_]+)\s*=\s*(\d+)", line)
        if m:
            d[m.group(1)] = int(m.group(2))
    return d


def iter_sns_source_files():
    for pf in sorted(SNS.rglob("*.py")):
        rel = pf.relative_to(SNS).as_posix()
        bn = pf.name
        if bn.startswith(("ID_", "process_", "header_")):
            continue
        if rel.startswith(("tests/", "tools/", "Switchyard/")):
            continue
        yield pf, rel


def parse_slots(path: pathlib.Path) -> dict[str, int]:
    out = {}
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\s*(slot_[a-zA-Z0-9_]+)\s*=\s*(-?\d+)", line)
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def slot_obj_type(name: str) -> str:
    for pref in (
        "slot_troop_", "slot_party_template_", "slot_party_",
        "slot_town_", "slot_center_", "slot_village_",
        "slot_faction_", "slot_item_", "slot_agent_",
        "slot_team_", "slot_scene_", "slot_quest_", "slot_player_",
    ):
        if name.startswith(pref):
            if pref in ("slot_town_", "slot_center_", "slot_village_"):
                return "party"
            return pref[5:-1]
    return "other"


# ---------------------------------------------------------------------------
# 1. Slot Remap & Conflict Audit (including formations_v5!)
# ---------------------------------------------------------------------------
def build_slot_remap():
    lab_slots = {}
    for cf in list((LAB / "module_system").glob("*constants*.py")) + list((LAB / "module_system" / "formations_v5").glob("*constants*.py")):
        for k, v in parse_slots(cf).items():
            lab_slots[k] = (v, cf.name)

    sns_slots = parse_slots(SNS / "module_constants.py")

    # Count actual references to every SnS-only slot across SnS logic files
    sns_only = {k: v for k, v in sns_slots.items() if k not in lab_slots}
    usage = {k: [] for k in sns_only}
    for pf, rel in iter_sns_source_files():
        if rel == "module_constants.py":
            continue
        txt = pf.read_text(encoding="utf-8", errors="ignore")
        for k in sns_only:
            if k in txt:
                cnt = len(re.findall(r"\b" + re.escape(k) + r"\b", txt))
                if cnt:
                    usage[k].append((rel, cnt))

    # Build occupied sets per object type in Lab (incl. formations_v5!)
    occupied = {}
    for k, (v, fn) in lab_slots.items():
        occupied.setdefault(slot_obj_type(k), set()).add(v)
    # Reserve Lab 92+ trade goods production & prices slots on party: 500..699
    occupied.setdefault("party", set()).update(range(500, 700))

    # Safe minimum bases respecting formations_v5!
    safe_base = {
        "troop": 200,
        "party": 700,
        "faction": 250,
        "item": 110,
        "agent": 80,
        "team": 350,
        "scene": 50,
        "quest": 50,
        "party_template": 50,
        "player": 100,
        "other": 300,
    }
    next_id = dict(safe_base)

    # Reserve item slot 110 for slot_item_sns_group bitmask!
    occupied.setdefault("item", set()).add(110)
    next_id["item"] = 111

    # Obsolete 1.011 family-relation slots (only skip if NOT used in SnS quests/menus/dialogs!)
    old_family_candidates = {
        "slot_troop_family_begin", "slot_troop_family_end",
        "slot_troop_daughter", "slot_troop_son", "slot_troop_sibling", "slot_troop_lover",
        "slot_troop_enemies_end", "slot_troop_honorable", "slot_troop_support_base",
        "slot_town_belongs_to_kingdom",
    }

    remap = {}
    md_lines = [
        "# 01. SnS -> SnS_remake Slot Remap Table (incl. `formations_v5`)",
        "",
        "Safe start bases (strictly above Lab `module_constants.py` + `formations_v5` max):",
        "- `troop >= 200` (Lab max 161)",
        "- `party >= 700` (Lab max 500 + 92 goods = 592; reserve 500..699)",
        "- `faction >= 250` (formations_v5 occupies 200..227)",
        "- `item >= 110` (formations_v5 occupies 90; `110` reserved for `slot_item_sns_group`)",
        "- `agent >= 80` (formations_v5 occupies 50..64)",
        "- `team >= 350` (formations_v5 occupies 1..320)",
        "",
        "| SnS Slot | Obj Type | SnS ID | Collides in Lab? | Refs in SnS | Action | New Lab ID |",
        "|---|---|---:|---|---:|---|---:|",
    ]

    # Preserve aliased start/end slot pairs (e.g. slot_troop_enemies_begin == slot_troop_enemy_1)
    # Group SnS-only slots by (obj_type, sns_id) so exact SnS aliases keep identical remapped IDs!
    grouped = {}
    for k, old_v in sns_only.items():
        grouped.setdefault((slot_obj_type(k), old_v), []).append(k)

    for (ot, old_v) in sorted(grouped.keys()):
        keys = sorted(grouped[(ot, old_v)])
        collides = old_v in occupied.get(ot, set())
        while next_id[ot] in occupied.get(ot, set()):
            next_id[ot] += 1
        new_v = next_id[ot]
        next_id[ot] += 1
        occupied.setdefault(ot, set()).add(new_v)
        for k in keys:
            ref_total = sum(c for _, c in usage[k])
            ref_files = ", ".join(f"{r}({c})" for r, c in usage[k][:4])
            action = "REMAP" if (collides or ref_total > 0) else "REMAP (unused)"
            remap[k] = {
                "obj_type": ot,
                "sns_id": old_v,
                "lab_id": new_v,
                "collided": collides,
                "ref_count": ref_total,
                "ref_files": ref_files,
            }
            md_lines.append(f"| `{k}` | {ot} | {old_v} | {'YES' if collides else 'no'} | {ref_total} ({ref_files}) | {action} | **{new_v}** |")

    # Also log same-name-different-value slots
    md_lines += [
        "",
        "## Same-Name Different-Value Slots (Use Lab value automatically by symbol name)",
        "",
        "| Slot Name | Obj Type | SnS ID | Lab ID | Source |",
        "|---|---|---:|---:|---|",
    ]
    same_diff = {}
    for k, v in sorted(sns_slots.items()):
        if k in lab_slots and lab_slots[k][0] != v:
            same_diff[k] = {"sns_id": v, "lab_id": lab_slots[k][0], "file": lab_slots[k][1]}
            md_lines.append(f"| `{k}` | {slot_obj_type(k)} | {v} | {lab_slots[k][0]} | `{lab_slots[k][1]}` |")

    (OUT / "01_slot_remap.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    (OUT / "slot_remap.json").write_text(
        json.dumps({"safe_base": safe_base, "slot_item_sns_group": 110, "sns_only_remap": remap, "same_name_diff_val": same_diff}, indent=2),
        encoding="utf-8",
    )
    print(f"[M2.1] Wrote 01_slot_remap.md ({len(remap)} SnS-only slots remapped, {len(same_diff)} same-name diff-val)")


# ---------------------------------------------------------------------------
# 2. Item Ranges -> slot_item_sns_group Bitmasks & Contiguous Troop/String Ranges
# ---------------------------------------------------------------------------
def build_item_groups():
    sns_itm = load_id_map(SNS / "ID_items.py")
    lab_itm = load_id_map(LAB / "module_system" / "ID_items.py")
    sns_by_idx = {v: k for k, v in sns_itm.items()}
    lab_by_idx = {v: k for k, v in lab_itm.items()}

    # Scan ALL inline itm_* ranges used in try_for_range / is_between across SnS
    ranges = {}
    for pf, rel in iter_sns_source_files():
        txt = pf.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"(try_for_range|is_between)\s*,\s*[^,]+,\s*[\"']?(itm_\w+)[\"']?\s*,\s*[\"']?(itm_\w+)[\"']?", txt):
            op, a, b = m.group(1), m.group(2), m.group(3)
            ranges.setdefault((a, b), []).append((rel, op))

    groups = {}
    bit_idx = 0
    md = [
        "# 02. SnS Item Ranges -> `slot_item_sns_group` Bitmask Plan & Contiguous Ranges",
        "",
        "Instead of reordering Lab's 3,379 items (which would violate K1-K5 read-only), every broken/reversed/bloated",
        "SnS `itm_*` range is assigned a dedicated bit in `slot_item_sns_group` (`slot 110`) initialized by item name",
        "in `sns_game_start_init_item_groups`.",
        "",
        "| Range `(begin, end)` | SnS Count | Lab Status | Bitmask / Handling | Used In |",
        "|---|---:|---|---|---|",
    ]
    for (a, b), refs in sorted(ranges.items()):
        sa, sb = sns_itm.get(a), sns_itm.get(b)
        la, lb = lab_itm.get(a), lab_itm.get(b)
        if sa is None or sb is None or sb <= sa:
            continue
        members = [sns_by_idx[i] for i in range(sa, sb) if i in sns_by_idx]
        if la is not None and lb is not None and lb > la:
            lab_members = [lab_by_idx[i] for i in range(la, lb) if i in lab_by_idx]
            exact = set(members) == set(lab_members)
        else:
            lab_members = []
            exact = False
        # Ignore huge shop-category ranges (armors/weapons/shields/ranged/horses/trade_goods) that belong to Lab economy
        is_economy_cat = a in ("itm_leather_gloves", "itm_sumpter_horse", "itm_wooden_stick", "itm_wooden_shield", "itm_jarid", "itm_smoked_fish", "itm_horse_meat")
        ref_summary = ", ".join(sorted({r for r, _ in refs})[:4])
        if exact:
            status = f"OK ({len(members)} exact)"
            handling = "Keep native range"
        elif is_economy_cat:
            status = f"ECONOMY (SnS {len(members)} vs Lab {len(lab_members)})"
            handling = "Use Lab economy range (or explicit check if occult)"
            # Note: itm_horse_meat..itm_wooden_stick is used in SnS! Check where!
            if a == "itm_horse_meat":
                bit = 1 << bit_idx
                bit_idx += 1
                gname = f"sns_itm_grp_{a[4:]}_to_{b[4:]}"
                groups[gname] = {"begin": a, "end": b, "bit": bit, "members": members, "refs": refs}
                handling = f"Bitmask `{gname} = 0x{bit:x}` ({len(members)} items)"
        else:
            bit = 1 << bit_idx
            bit_idx += 1
            gname = f"sns_itm_grp_{a[4:]}_to_{b[4:]}"
            groups[gname] = {"begin": a, "end": b, "bit": bit, "members": members, "refs": refs}
            status = f"BROKEN (Lab [{la},{lb}) -> {len(lab_members)})"
            handling = f"**Bitmask `{gname} = 0x{bit:x}` ({len(members)} items)**"
        md.append(f"| `{a}` .. `{b}` | {len(members)} | {status} | {handling} | {ref_summary} |")

    # Check Lab current companion & undead lord & bonus_chest positions!
    lab_trp = load_id_map(LAB / "module_system" / "ID_troops.py")
    md += ["", "## Lab Current Key Troop Anchor Positions (`ID_troops.py`)", ""]
    for nm in ["trp_npc1", "trp_npc16", "trp_npc18", "trp_npc22", "trp_npc26", "trp_npc27", "trp_npc31", "trp_npc32",
               "trp_knight_6_1", "trp_knight_6_20", "trp_knight_1_1_wife", "trp_bonus_chest_1", "trp_bonus_chest_3"]:
        md.append(f"- `{nm}` = `{lab_trp.get(nm)}`")

    (OUT / "02_range_and_item_groups.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "item_groups.json").write_text(json.dumps(groups, indent=2), encoding="utf-8")
    print(f"[M2.2] Wrote 02_range_and_item_groups.md ({len(groups)} broken/special item groups bitmasked)")


# ---------------------------------------------------------------------------
# 3. Complete Bare Integer Entity ID Scanner across SnS_ModuleSystem (94ac77a)
# ---------------------------------------------------------------------------
def build_bare_id_audit():
    id_tables = {
        "trp": {v: k for k, v in load_id_map(SNS / "ID_troops.py").items()},
        "itm": {v: k for k, v in load_id_map(SNS / "ID_items.py").items()},
        "p": {v: k for k, v in load_id_map(SNS / "ID_parties.py").items()},
        "pt": {v: k for k, v in load_id_map(SNS / "ID_party_templates.py").items()},
        "fac": {v: k for k, v in load_id_map(SNS / "ID_factions.py").items()},
        "scn": {v: k for k, v in load_id_map(SNS / "ID_scenes.py").items()},
        "mnu": {v: k for k, v in load_id_map(SNS / "ID_menus.py").items()},
        "qst": {v: k for k, v in load_id_map(SNS / "ID_quests.py").items()},
        "str": {v: k for k, v in load_id_map(SNS / "ID_strings.py").items()},
    }
    # Map Warband op -> list of (1-based arg index, entity type)
    op_arg_types = {
        "party_add_members": [(2, "trp")],
        "party_remove_members": [(2, "trp")],
        "party_add_prisoners": [(2, "trp")],
        "party_remove_prisoners": [(2, "trp")],
        "party_count_members_of_type": [(3, "trp")],
        "party_count_prisoners_of_type": [(3, "trp")],
        "store_troop_kind_count": [(2, "trp")],
        "add_troop_to_site": [(1, "trp"), (2, "scn")],
        "remove_troop_from_site": [(1, "trp"), (2, "scn")],
        "set_visitor": [(2, "trp")],
        "troop_add_item": [(1, "trp"), (2, "itm")],
        "troop_remove_item": [(1, "trp"), (2, "itm")],
        "troop_has_item_equipped": [(1, "trp"), (2, "itm")],
        "player_has_item": [(1, "itm")],
        "store_item_kind_count": [(2, "itm")],
        "troop_set_slot": [(1, "trp")],
        "troop_get_slot": [(2, "trp")],
        "troop_slot_eq": [(1, "trp")],
        "troop_slot_ge": [(1, "trp")],
        "troop_set_faction": [(1, "trp"), (2, "fac")],
        "start_map_conversation": [(1, "trp")],
        "change_screen_trade": [(1, "trp")],
        "party_add_template": [(2, "pt")],
        "set_spawn_radius": [],
        "spawn_around_party": [(1, "p"), (2, "pt")],
        "party_set_slot": [(1, "p")],
        "party_get_slot": [(2, "p")],
        "party_slot_eq": [(1, "p")],
        "faction_set_slot": [(1, "fac")],
        "faction_get_slot": [(2, "fac")],
        "set_relation": [(1, "fac"), (2, "fac")],
        "jump_to_menu": [(1, "mnu")],
        "jump_to_scene": [(1, "scn")],
        "item_set_slot": [(1, "itm")],
        "item_get_slot": [(2, "itm")],
        "item_slot_eq": [(1, "itm")],
        "store_item_value": [(2, "itm")],
    }
    op_pat = re.compile(r"\((\w+)\s*,([^)\n]+)\)")
    hits = []
    for pf, rel in iter_sns_source_files():
        for lineno, line in enumerate(pf.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            code = line.split("#")[0]
            for m in op_pat.finditer(code):
                op = m.group(1)
                if op not in op_arg_types:
                    continue
                args = [x.strip() for x in m.group(2).split(",")]
                for arg_i, etype in op_arg_types[op]:
                    if arg_i - 1 < len(args):
                        tok = args[arg_i - 1]
                        if re.fullmatch(r"\d+", tok):
                            val = int(tok)
                            # Ignore 0 (trp_player / p_main_party) only if val == 0 and intentional; flag ALL >= 1!
                            if val == 0 and etype in ("trp", "p", "fac"):
                                continue
                            sym = id_tables[etype].get(val, f"UNKNOWN_{etype}_{val}")
                            hits.append({
                                "file": rel,
                                "line": lineno,
                                "op": op,
                                "arg_idx": arg_i,
                                "etype": etype,
                                "bare_int": val,
                                "resolved_sym": sym,
                                "snippet": code.strip()[:110],
                            })

    md = [
        f"# 04. Complete Bare Integer Entity ID Audit in `SnS_ModuleSystem` (`94ac77a`)",
        "",
        f"Total bare integer entity references found: **{len(hits)}**",
        "",
        "| File | Line | Op | Type | Bare Int | Resolved Symbol | Snippet |",
        "|---|---:|---|---|---:|---|---|",
    ]
    for h in hits:
        md.append(f"| `{h['file']}` | {h['line']} | `{h['op']}` | {h['etype']} | `{h['bare_int']}` | **`{h['resolved_sym']}`** | `{h['snippet'].replace('|', '/')}` |")

    (OUT / "04_bare_id_scan.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "bare_id_fixes.json").write_text(json.dumps(hits, indent=2), encoding="utf-8")
    print(f"[M2.4] Wrote 04_bare_id_scan.md ({len(hits)} bare integer entity references resolved)")


# ---------------------------------------------------------------------------
# 4. Script Verdict Table (all 361 SnS scripts -> A/B/C/D)
# ---------------------------------------------------------------------------
def parse_named_tuples(path_list: list[pathlib.Path]) -> dict[str, str]:
    """Roughly extract top-level ("name", [...]) blocks from module_scripts / scripts_*.py."""
    res = {}
    for p in path_list:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        # Split on top-level script headers: 2 spaces or 0-2 spaces + ("script_name",
        matches = list(re.finditer(r'^\s{0,4}\(\s*"([a-zA-Z0-9_]+)"\s*,', txt, re.M))
        for i, m in enumerate(matches):
            nm = m.group(1)
            start = m.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(txt)
            res[nm] = txt[start:end]
    return res


def token_jaccard(a: str, b: str) -> float:
    ta = set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", a))
    tb = set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", b))
    if not ta and not tb:
        return 1.0
    return len(ta & tb) / max(1, len(ta | tb))


def build_script_verdicts():
    sns_files = sorted((SNS / "scripts").glob("scripts_*.py"))
    sns_scripts = parse_named_tuples(sns_files)
    lab_scripts = parse_named_tuples([LAB / "module_system" / "module_scripts.py"])

    old_1011_skip = {
        "decide_faction_ai", "decide_kingdom_party_ais",
        "party_decide_next_ai_state_under_command",
        "kingdom_hero_decide_next_ai_state_follow_or_not",
        "kingdom_hero_decide_next_ai_state",
        "party_calculate_and_set_nearby_friend_strength",
        "recalculate_ai_for_troop", "calculate_troop_ai_under_command",
        "randomly_start_war_peace", "diplomacy_start_war_between_kingdoms",
        "diplomacy_start_peace_between_kingdoms",
        "troop_count_number_of_enemy_troops",
        "write_family_relation_as_s3s_s2_to_s4", "complete_family_relations",
        "activate_deactivate_player_faction",
        "find_rival_from_faction", "cf_player_kingdom_has_vassals",
        "start_kingdom_counsel_conversation", "cf_troop_is_kingdom_lord",
        "init_companion_vassal_slots",
        # Economy scripts explicitly kept from Lab
        "center_change_trade_good_production",
        "store_average_center_value_per_faction",
    }
    econ_keep_lab = {
        "refresh_village_merchant_inventory", "refresh_center_inventories",
        "refresh_center_armories", "refresh_center_weaponsmiths",
        "refresh_center_stables", "update_trade_good_prices",
        "average_trade_good_prices", "game_get_trade_penalty",
        "process_village_raids", "get_trade_penalty",
    }
    key_b_hooks = {
        "game_start", "game_get_skill_modifier_for_troop", "game_get_item_extra_text",
        "game_get_date_text", "initialize_npcs", "spawn_bandits",
        "game_event_party_encounter", "game_event_simulate_battle",
        "update_faction_notes", "update_troop_notes", "select_faction_marshall",
        "shield_item_set_banner", "update_order_panel",
        "get_relevant_comment_for_log_entry", "get_relevant_comment_to_s42",
        "change_troop_renown", "party_give_xp_and_gold", "battle_political_consequences",
        "check_concilio_calradi_achievement", "give_center_to_faction_aux",
        "give_center_to_lord", "initialize_aristocracy", "initialize_item_info",
        "create_kingdom_hero_party", "cf_create_kingdom_party",
        "npc_get_troop_wage", "game_get_troop_wage", "game_get_party_companion_limit",
        "game_get_morale_of_troops_from_faction", "get_player_party_morale_values",
    }

    verdicts = {}
    counts = {"A_PORT": 0, "B_HOOK": 0, "C_ECON_LAB": 0, "D_OLD_SKIP": 0, "SAME_LAB": 0}
    md = [
        "# 03. All 361 SnS Scripts Verdict Table",
        "",
        "| Script | In Lab? | Jaccard | SnS Lines | Lab Lines | Class | Verdict |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for nm in sorted(sns_scripts.keys()):
        stxt = sns_scripts[nm]
        sl = stxt.count("\n")
        in_lab = nm in lab_scripts
        if not in_lab:
            if nm in old_1011_skip:
                cls = "D_OLD_SKIP"
                v = "SKIP (1.011 AI/diplomacy/family/economy; use Lab)"
            else:
                cls = "A_PORT"
                v = "PORT SnS-only script (remapped slots + resolved IDs)"
            jac = 0.0
            ll = 0
        else:
            ltxt = lab_scripts[nm]
            ll = ltxt.count("\n")
            jac = token_jaccard(stxt, ltxt)
            if nm in econ_keep_lab or "trade_good" in nm or "merchant" in nm or "caravan" in nm:
                cls = "C_ECON_LAB"
                v = "KEEP LAB (economy)"
            elif nm in old_1011_skip or "faction_ai" in nm or "diplomacy_" in nm:
                cls = "D_OLD_SKIP"
                v = "KEEP LAB (1.174 AI/diplomacy)"
            elif nm in key_b_hooks or (jac < 0.72 and sl > ll + 15):
                cls = "B_HOOK"
                v = "LAB BASE + `sns_*` hook / surgical merge"
            else:
                cls = "SAME_LAB"
                v = "KEEP LAB (near-identical or 1.174 upgraded)"
        counts[cls] += 1
        verdicts[nm] = {"in_lab": in_lab, "jaccard": round(jac, 3), "sns_lines": sl, "lab_lines": ll, "class": cls, "verdict": v}
        md.append(f"| `{nm}` | {'yes' if in_lab else '**NO**'} | {jac:.2f} | {sl} | {ll} | `{cls}` | {v} |")

    summary = f"Summary: {counts}"
    md.insert(2, summary)
    (OUT / "03_script_verdict.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "script_verdict.json").write_text(json.dumps(verdicts, indent=2), encoding="utf-8")
    print(f"[M2.3] Wrote 03_script_verdict.md ({summary})")


# ---------------------------------------------------------------------------
# 5. module.ini Diff & Assets Inventory (Music, Sounds, UI BRFs)
# ---------------------------------------------------------------------------
def build_ini_and_assets():
    def parse_ini_kv(p):
        kv = {}
        res = []
        for l in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = l.split("#")[0].strip()
            if not s or "=" not in s:
                continue
            k, v = [x.strip() for x in s.split("=", 1)]
            if k in ("load_resource", "load_mod_resource"):
                res.append((k, v))
            else:
                kv[k] = v
        return kv, res

    sns_kv, sns_res = parse_ini_kv(ORIG / "module.ini")
    lab_kv, lab_res = parse_ini_kv(LAB / "module.ini")

    md = [
        "# 05. `module.ini` Key Diff & Asset Copy Inventory (M3)",
        "",
        "## `module.ini` Key Differences",
        "",
        "| Key | SnS Value | Lab Value | Decision |",
        "|---|---|---|---|",
    ]
    for k in sorted(set(sns_kv) | set(lab_kv)):
        sv, lv = sns_kv.get(k, "—"), lab_kv.get(k, "—")
        if sv == lv:
            continue
        dec = "Keep Lab (1.174/Lab tuned)"
        if k in ("has_accessories_for_female", "can_crouch", "can_objects_make_sound"):
            dec = "Keep Lab"
        elif k.startswith("map_"):
            dec = "Keep Lab (SnS map already ported)"
        md.append(f"| `{k}` | `{sv}` | `{lv}` | {dec} |")

    orig_music = sorted(p.name for p in (ORIG / "Music").iterdir() if p.is_file())
    lab_music = {p.name for p in (LAB / "Music").iterdir() if p.is_file()} if (LAB / "Music").exists() else set()
    orig_sounds = sorted(p.name for p in (ORIG / "Sounds").iterdir() if p.is_file())
    lab_sounds = {p.name for p in (LAB / "Sounds").iterdir() if p.is_file()} if (LAB / "Sounds").exists() else set()
    miss_m = [x for x in orig_music if x not in lab_music]
    miss_s = [x for x in orig_sounds if x not in lab_sounds]

    md += [
        "",
        "## Audio & UI BRF Copy Plan (M3, No-Overwrite Copy)",
        f"- **Music (Option A — all 80 SnS tracks)**: copy **{len(miss_m)}** missing files from `SolidAndShadeWB/Music/` to `Music/`.",
        f"- **Sounds**: copy **{len(miss_s)}** missing files from `SolidAndShadeWB/Sounds/` to `Sounds/`.",
        "- **UI BRFs to copy & register in `module.ini`**: `mypictures.brf` (297 meshes / 267 textures), `banners_b.brf` (32 banner meshes, 0 Native overlap), `hud_hp_shadow.brf` (2 HP HUD meshes), plus `pic_losscard.dds` extracted from `SolidAndShadeWB/Textures/`.",
        "- **Excluded UI BRFs (kept out per Red Line #4)**: `ss_main_menu.brf`, `ss_loading.brf`, `wb_ui_b.brf`, `myfaces.brf`.",
        "- **Linux OpenGL Safety**: Run shader & DDS mipmap audit/upgrade on all newly copied BRFs/DDSs in M3.",
    ]
    (OUT / "05_module_ini_and_assets.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[M2.5] Wrote 05_module_ini_and_assets.md (missing music={len(miss_m)}, missing sounds={len(miss_s)})")


# ---------------------------------------------------------------------------
# 6. Globals & Missing Troops Skin/Face-Code Audit
# ---------------------------------------------------------------------------
def build_globals_and_skins():
    sns_vars = set(re.findall(r'"(\$[a-zA-Z0-9_]+)"', "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p, _ in iter_sns_source_files())))
    lab_vars = set()
    for p in (LAB / "module_system").glob("*.py"):
        if p.name.startswith(("ID_", "process_", "header_")):
            continue
        lab_vars |= set(re.findall(r'"(\$[a-zA-Z0-9_]+)"', p.read_text(encoding="utf-8", errors="ignore")))
    sns_only_vars = sorted(sns_vars - lab_vars)

    sns_trp = load_id_map(SNS / "ID_troops.py")
    lab_trp = load_id_map(LAB / "module_system" / "ID_troops.py")
    miss_trp = sorted(set(sns_trp) - set(lab_trp), key=lambda k: sns_trp[k])

    md = [
        "# 06. Globals Inventory & Missing Troops / Skin Audit",
        "",
        f"- **SnS-only global variables**: **{len(sns_only_vars)}** (will be auto-appended to `variables.txt` on compile; zero manual reorder).",
        "- **Skins alignment**: Lab `module_skins.py` has `0=man`, `1=woman`, `2=corporeal_male`, `3=corporeal_female`, `4=incorporeal_male`, `5=incorporeal_female` — **100% identical to SnS**.",
        "- **Human face-code clamping**: Lab `man` has **7** face textures (`0..6`), `woman` has **4** (`0..3`), while SnS has 28/31. In Warband face_key bitfields, skin texture index sits in bits `42..47` of the first 64-bit word (`(fc >> 42) & 0x3F`). Our M4 troop importer will clamp `(fc >> 42) & 0x3F` modulo 7 (male) / 4 (female) for human troops among the 74 missing troops.",
        "",
        f"## Missing 74 SnS Troops (in SnS index order)",
        "",
        ", ".join(f"`{t}`" for t in miss_trp),
        "",
        f"## SnS-only Globals ({len(sns_only_vars)})",
        "",
        ", ".join(f"`{v}`" for v in sns_only_vars),
    ]
    (OUT / "06_globals_and_skins.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[M2.6] Wrote 06_globals_and_skins.md ({len(sns_only_vars)} SnS-only globals, {len(miss_trp)} missing troops)")


# ---------------------------------------------------------------------------
# 7. Master Checklist CSV (all actual deltas at c56029d)
# ---------------------------------------------------------------------------
def build_master_checklist():
    rows = []
    tables = [
        "animations", "map_icons", "menus", "meshes", "mission_templates",
        "music", "particle_systems", "parties", "party_templates",
        "presentations", "scenes", "scripts", "sounds", "strings",
        "tableau_materials", "troops",
    ]
    verdicts = json.loads((OUT / "script_verdict.json").read_text(encoding="utf-8"))
    for tbl in tables:
        a = load_id_map(SNS / f"ID_{tbl}.py")
        b = load_id_map(LAB / "module_system" / f"ID_{tbl}.py")
        for nm in sorted(set(a) - set(b), key=lambda x: a[x]):
            status = "pending"
            note = "M3" if tbl in ("animations", "map_icons", "meshes", "music", "particle_systems", "sounds", "tableau_materials") else (
                "M4" if tbl in ("troops", "party_templates", "parties") else (
                    "M5" if tbl == "scenes" else (
                        "M6" if tbl in ("strings", "presentations") else "M7"
                    )
                )
            )
            if tbl == "scripts":
                v = verdicts.get(nm[7:], {})
                if v.get("class") == "D_OLD_SKIP":
                    status = "skipped"
                    note = v.get("verdict", "1.011 old framework")
            rows.append([tbl, nm, note, status])

    # Add 14 extended menus & 65 common_sns_* triggers
    for mn in [
        "start_game_1", "start_game_3", "start_character_1", "start_character_2",
        "start_character_3", "start_character_4", "choose_skill", "camp",
        "camp_action", "simple_encounter", "four_ways_inn", "village", "town",
        "captivity_castle_taken_prisoner",
    ]:
        rows.append(["menus_extended", f"menu_{mn}", "M7d merge", "pending"])

    mt_txt = (SNS / "module_mission_templates.py").read_text(encoding="utf-8", errors="ignore")
    for m in re.finditer(r"^(common_sns_\w+)\s*=", mt_txt, re.M):
        rows.append(["mission_trigger", m.group(1), "M7c insert", "pending"])

    csv_path = OUT / "SnS_migration_checklist.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["category", "sns_entry", "stage", "status"])
        w.writerows(rows)
    print(f"[M2.7] Wrote SnS_migration_checklist.csv ({len(rows)} total tracked rows)")


if __name__ == "__main__":
    build_slot_remap()
    build_item_groups()
    build_bare_id_audit()
    build_script_verdicts()
    build_ini_and_assets()
    build_globals_and_skins()
    build_master_checklist()
