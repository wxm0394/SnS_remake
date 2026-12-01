from pathlib import Path
#!/usr/bin/env python3
"""
Deterministic, guardrail-enforced batch troop equipper & verifier for SnS_remake.

Designed for low-context agents (e.g. Roo Code):
  1) `inspect` -> Dump eligible verified items (before ccoop_new_items_end) & target troops.
  2) `apply <spec.json>` -> Validate all Warband invariants (mesh/DDS, ranged<->ammo type,
     difficulty vs str/riding/power_draw, tf_guarantee_*, wp_firearm/wp_crossbow) and patch
     ONLY target troop tuples in module_system/module_troops.py safely.
  3) `verify` -> Audit compiled troops.txt + item_kinds1.txt after build_lab.sh.
"""

import argparse
import ast
import glob
import json
import os
import re
import sys

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")
REBUILT_MS_DIR = str(Path(__file__).resolve().parent / "baseline_sns_id")

IMPORTED_ITEM_PREFIXES = (
    "itm_wf_",
    "itm_inns_",
    "itm_steam_",
    "itm_gothic_hv_",
    "itm_ve_",
    "itm_dac_",
    "itm_dz_",
    "itm_whn_",
    "itm_bw_sp_",
    "itm_swad_",
    "itm_vaeg_",
    "itm_kherg_",
    "itm_empire_",
    "itm_pirate_", "itm_bandit_horse_b",
    "itm_k1_",
    "itm_k2_",
    "itm_k3_",
    "itm_k4_",
    "itm_k5_",
    "itm_ext_",
    "itm_lab_",
    "itm_test_",
    "itm_lab_veh_",
)

sys.path.insert(0, TOOLS_DIR)
sys.path.insert(0, str(Path.home() / "Downloads"))
import pack_acw_ports as pap
import pack_innsmouth_gear as pig

TYPE_NAMES = {
    1: "horse",
    2: "1h_wpn",
    3: "2h_wpn",
    4: "polearm",
    5: "arrows",
    6: "bolts",
    7: "shield",
    8: "bow",
    9: "xbow_or_1866gun",
    10: "thrown",
    11: "goods",
    12: "helmet",
    13: "body_armor",
    14: "boots",
    15: "gloves",
    16: "pistol",
    17: "musket",
    18: "bullets",
    19: "animal",
    20: "book",
}

GUARANTEE_FLAGS = {
    "boots": "tf_guarantee_boots",
    "armor": "tf_guarantee_armor",
    "helmet": "tf_guarantee_helmet",
    "gloves": "tf_guarantee_gloves",
    "horse": "tf_guarantee_horse",
    "shield": "tf_guarantee_shield",
    "ranged": "tf_guarantee_ranged",
    "polearm": "tf_guarantee_polearm",
}


def load_brf_and_dds_index():
    with open(os.path.join(LAB_DIR, "module.ini"), "r", encoding="utf-8", errors="ignore") as f:
        mod_brfs = [
            l.split("=", 1)[1].strip() + ".brf"
            for l in f
            if l.strip().startswith("load_mod_resource")
        ]
    meshes = {}   # mesh_base_lower -> list[mat_lower]
    mats = {}     # mat_lower -> dict(da, db, bu, en, sp)
    texs = set()
    brf_paths = sorted(glob.glob(os.path.join(GAME_DIR, "CommonRes", "*.brf"))) + [
        os.path.join(LAB_DIR, "Resource", fn)
        for fn in mod_brfs
        if os.path.isfile(os.path.join(LAB_DIR, "Resource", fn))
    ]
    for p in brf_paths:
        r = pap.scan_brf_file(p, store_raw=False)
        for mn, mv in r["mesh"].items():
            base = mn.lower().split(".")[0]
            mt = mv.get("mat", "")
            meshes.setdefault(base, []).append(mt.lower() if mt else "none")
        for mtn, mtv in r["material"].items():
            mats.setdefault(mtn.lower(), mtv)
        for tn in r["texture"]:
            texs.add(tn.lower())

    dds = set(f.lower() for f in os.listdir(os.path.join(GAME_DIR, "Textures"))) | set(
        f.lower() for f in os.listdir(os.path.join(LAB_DIR, "Textures"))
    )
    return meshes, mats, texs, dds


def item_asset_error(info, meshes, mats, texs, dds):
    if not info["meshes"]:
        return "no meshes"
    m0 = info["meshes"][0][0]
    if not m0 or m0 in ("0", "none", "invalid_item"):
        return f"invalid primary mesh {m0!r}"
    base = m0.lower().split(".")[0]
    mat_list = meshes.get(base)
    if not mat_list:
        return f"mesh {base!r} missing from BRFs"
    for mt in mat_list:
        if mt in ("", "none", "default"):
            continue
        mv = mats.get(mt)
        if not mv:
            return f"material {mt!r} missing for mesh {base!r}"
        da = mv.get("da", "none")
        if da and da.lower() != "none":
            dl = da.lower() if da.lower().endswith(".dds") else da.lower() + ".dds"
            if dl not in dds and da.lower() not in texs:
                return f"diffuse tex {da!r} missing for mat {mt!r}"
    return None


def load_eligible_item_ids():
    """Return ordered list of item IDs before ccoop_new_items_end."""
    sys.path.insert(0, MS_DIR)
    for m in list(sys.modules):
        if m.endswith("_items") or m in ("module_items", "header_items"):
            del sys.modules[m]
    import module_items

    eligible = []
    for rec in module_items.items:
        iid = "itm_" + rec[0]
        if rec[0] == "ccoop_new_items_end":
            break
        eligible.append(iid)
    return set(eligible)


def load_rebuilt_base_item_ids():
    """Return base item IDs present in ${HOME}/SnS_ModuleSystem (for portability checks)."""
    items_py = os.path.join(REBUILT_MS_DIR, "module_items.py")
    if not os.path.isfile(items_py):
        return None
    saved = list(sys.path)
    saved_mods = {
        k: sys.modules.pop(k)
        for k in list(sys.modules)
        if k.endswith("_items") or k in ("module_items", "header_items", "header_operations", "header_triggers", "module_constants")
    }
    try:
        sys.path.insert(0, REBUILT_MS_DIR)
        import module_items as reb_items

        return {"itm_" + rec[0] for rec in reb_items.items}
    finally:
        for k in list(sys.modules):
            if k.endswith("_items") or k in ("module_items", "header_items", "header_operations", "header_triggers", "module_constants"):
                sys.modules.pop(k, None)
        sys.modules.update(saved_mods)
        sys.path = saved


def find_troop_tuple_spans(src: str):
    """Return dict troop_id -> (start_idx, end_idx, tuple_text) inside troops = [...]."""
    m = re.search(r"^\s*troops\s*=\s*\[", src, re.M)
    if not m:
        raise RuntimeError("Could not locate `troops = [` in module_troops.py")
    n = len(src)
    i = m.end()
    spans = {}
    depth = 1
    while i < n and depth > 0:
        ch = src[i]
        if ch == "#":
            nl = src.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        if ch in ('"', "'"):
            q = ch
            if src[i : i + 3] == q * 3:
                endq = src.find(q * 3, i + 3)
                i = n if endq < 0 else endq + 3
            else:
                i += 1
                while i < n:
                    if src[i] == "\\":
                        i += 2
                    elif src[i] == q:
                        i += 1
                        break
                    else:
                        i += 1
            continue
        if ch == "[":
            if depth == 1:
                start = i
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 1:
                end = i + 1
                block = src[start:end]
                tm = re.match(r'\[\s*"([^"]+)"', block)
                if tm:
                    spans[tm.group(1)] = (start, end, block)
            elif depth == 0:
                break
        i += 1
    return spans


def split_top_level_fields(tuple_text: str):
    """Split `[f0, f1, ..., fk]` top-level elements while preserving inner expressions."""
    assert tuple_text.startswith("[") and tuple_text.endswith("]")
    s = tuple_text[1:-1]
    fields = []
    cur = []
    depth = 0
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "#":
            nl = s.find("\n", i)
            if nl < 0:
                cur.append(s[i:])
                break
            cur.append(s[i : nl + 1])
            i = nl + 1
            continue
        if ch in ('"', "'"):
            q = ch
            start_q = i
            if s[i : i + 3] == q * 3:
                endq = s.find(q * 3, i + 3)
                i = n if endq < 0 else endq + 3
            else:
                i += 1
                while i < n:
                    if s[i] == "\\":
                        i += 2
                    elif s[i] == q:
                        i += 1
                        break
                    else:
                        i += 1
            cur.append(s[start_q:i])
            continue
        if ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            cur.append(ch)
        elif ch == "," and depth == 0:
            fields.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        fields.append(tail)
    return fields


def eval_troop_expr(expr: str):
    sys.path.insert(0, MS_DIR)
    import header_common
    import header_items
    import header_skills
    import header_troops
    import ID_factions
    import ID_items
    import ID_scenes
    import module_troops

    ns = {}
    for mod in (header_common, header_items, header_troops, header_skills, ID_factions, ID_items, ID_scenes):
        ns.update(vars(mod))
    for fn in ("wp", "wpe", "wpex", "wp_melee"):
        if hasattr(module_troops, fn):
            ns[fn] = getattr(module_troops, fn)
    for k, v in vars(module_troops).items():
        if isinstance(v, (int, float)) or k.endswith("_face_1") or k.endswith("_face_2"):
            ns[k] = v
    return eval(expr, {"__builtins__": {}}, ns)


def parse_item_list_expr(expr: str):
    return re.findall(r"\bitm_[A-Za-z0-9_]+\b", expr)


def decode_attrib_bits(val: int):
    return {
        "str": val & 0xFF,
        "agi": (val >> 8) & 0xFF,
        "int": (val >> 16) & 0xFF,
        "cha": (val >> 24) & 0xFF,
        "level": (val >> 32) & 0xFF,
    }


def decode_skill_level(val: int, skill_prefix: str):
    sys.path.insert(0, MS_DIR)
    import header_skills

    best = 0
    for lvl in range(1, 11):
        c = getattr(header_skills, f"{skill_prefix}_{lvl}", None)
        if c and (val & c) == c:
            best = lvl
    return best


def cmd_inspect(args):
    meshes, mats, texs, dds = load_brf_and_dds_index()
    eligible = load_eligible_item_ids()
    rebuilt_base = load_rebuilt_base_item_ids() if args.portable_rebuilt else None
    items = pig.parse_item_kinds(os.path.join(LAB_DIR, "item_kinds1.txt"))

    if args.prefix:
        print(f"=== Eligible Verified Items (prefix={args.prefix!r}) ===")
        by_type = {}
        broken = []
        skipped_nonportable = 0
        for iid in sorted(items):
            if not iid.startswith(args.prefix) or iid not in eligible:
                continue
            if rebuilt_base is not None and not iid.startswith(IMPORTED_ITEM_PREFIXES) and iid not in rebuilt_base:
                skipped_nonportable += 1
                continue
            info = items[iid]
            err = item_asset_error(info, meshes, mats, texs, dds)
            tp = info["iflags"] & 0xFF
            if err:
                broken.append((iid, err))
                continue
            diff = info["stats"]["difficulty"]
            by_type.setdefault(TYPE_NAMES.get(tp, f"type_{tp}"), []).append((iid, info["disp"], diff))
        for tname in sorted(by_type):
            print(f"\n[{tname}] ({len(by_type[tname])})")
            for iid, disp, diff in by_type[tname]:
                print(f"  {iid:44s} diff={diff:2d}  {disp}")
        if skipped_nonportable:
            print(f"\n[EXCLUDED Warband-only native items not in Rebuilt]: {skipped_nonportable}")
        if broken:
            print(f"\n[EXCLUDED broken mesh/mat/dds] ({len(broken)}):")
            for iid, err in broken:
                print(f"  {iid}: {err}")

    if args.faction or args.troop:
        src = open(os.path.join(MS_DIR, "module_troops.py"), encoding="utf-8").read()
        spans = find_troop_tuple_spans(src)
        print("\n=== Target Troops ===")
        for tid, (_, _, block) in spans.items():
            fields = split_top_level_fields(block)
            if len(fields) < 12:
                continue
            fac = fields[6].strip()
            if args.faction and args.faction != "all" and args.faction not in fac and args.faction not in tid:
                continue
            if args.troop and args.troop not in tid:
                continue
            cur_items = parse_item_list_expr(fields[7])
            try:
                attr = decode_attrib_bits(eval_troop_expr(fields[8]))
                skl = eval_troop_expr(fields[10])
                riding = decode_skill_level(skl, "knows_riding")
            except Exception:
                attr = {"str": "?", "agi": "?", "level": "?"}
                riding = "?"
            print(f"  {tid:28s} fac={fac:15s} lv={attr['level']} str={attr['str']} riding={riding} flags={fields[3]}")
            print(f"    items={cur_items}")


def validate_loadout(tid, cur_fields, spec, eligible, items, meshes, mats, texs, dds, rebuilt_base=None):
    new_items = spec.get("items")
    if new_items is None:
        raise ValueError(f"{tid}: spec must provide 'items' list")
    mode = spec.get("mode", "replace_gear")
    if mode not in ("replace_all", "replace_gear", "append"):
        raise ValueError(f"{tid}: invalid mode {mode!r}")

    cur_items = parse_item_list_expr(cur_fields[7])
    if mode == "replace_all":
        final_items = list(new_items)
    elif mode == "append":
        final_items = cur_items + [x for x in new_items if x not in cur_items]
    else:
        # replace_gear: keep Native trade/food if any, drop old weapons/armor/horse unless kept
        final_items = list(new_items)

    if not final_items:
        raise ValueError(f"{tid}: final item list cannot be empty")

    types_present = set()
    max_str_diff = 0
    max_horse_diff = 0
    max_pd_diff = 0
    max_pt_diff = 0
    for iid in final_items:
        if iid not in eligible:
            raise ValueError(f"{tid}: item {iid!r} is missing or after ccoop_new_items_end (forbidden scene prop item)")
        if rebuilt_base is not None and not iid.startswith(IMPORTED_ITEM_PREFIXES) and iid not in rebuilt_base:
            raise ValueError(
                f"{tid}: base item {iid!r} is Warband-only (absent from SolidAndShade_Rebuilt); "
                f"use an imported pack item or a shared base item"
            )
        if iid not in items:
            raise ValueError(f"{tid}: item {iid!r} not compiled in item_kinds1.txt")
        info = items[iid]
        err = item_asset_error(info, meshes, mats, texs, dds)
        if err:
            raise ValueError(f"{tid}: item {iid!r} asset check failed -> {err}")
        tp = info["iflags"] & 0xFF
        types_present.add(tp)
        diff = int(info["stats"]["difficulty"])
        if tp == 1:
            max_horse_diff = max(max_horse_diff, diff)
        elif tp == 8:
            max_pd_diff = max(max_pd_diff, diff)
        elif tp == 10:
            max_pt_diff = max(max_pt_diff, diff)
        elif tp in (2, 3, 4, 7, 9, 12, 13, 14, 15, 16, 17):
            max_str_diff = max(max_str_diff, diff)

    # Strict ranged <-> ammo parity
    if (16 in types_present or 17 in types_present) and 18 not in types_present:
        raise ValueError(f"{tid}: equipped pistol/musket (type 16/17) WITHOUT bullets/cartridges (type 18)")
    if 9 in types_present and 6 not in types_present:
        raise ValueError(f"{tid}: equipped crossbow / 1866 firearm (type 9) WITHOUT bolts (type 6)")
    if 8 in types_present and 5 not in types_present:
        raise ValueError(f"{tid}: equipped bow (type 8) WITHOUT arrows (type 5)")

    # Horse & guarantee consistency
    flags_expr = cur_fields[3]
    mounted = spec.get("mounted")
    if 1 in types_present and mounted is False:
        raise ValueError(f"{tid}: equipped horse (type 1) while mounted=false")
    if mounted is True and 1 not in types_present:
        raise ValueError(f"{tid}: mounted=true requires at least one horse (type 1)")

    # Stat / skill checks
    cur_attr = decode_attrib_bits(eval_troop_expr(cur_fields[8]))
    cur_skl = eval_troop_expr(cur_fields[10])
    cur_riding = decode_skill_level(cur_skl, "knows_riding")
    cur_pd = decode_skill_level(cur_skl, "knows_power_draw")
    cur_pt = decode_skill_level(cur_skl, "knows_power_throw")
    auto_fix = spec.get("auto_fix_stats", True)
    if not auto_fix:
        if cur_attr["str"] < max_str_diff:
            raise ValueError(f"{tid}: str={cur_attr['str']} < required item difficulty={max_str_diff}")
        if cur_riding < max_horse_diff:
            raise ValueError(f"{tid}: riding={cur_riding} < horse difficulty={max_horse_diff}")
        if cur_pd < max_pd_diff:
            raise ValueError(f"{tid}: power_draw={cur_pd} < bow difficulty={max_pd_diff}")
        if cur_pt < max_pt_diff:
            raise ValueError(f"{tid}: power_throw={cur_pt} < thrown difficulty={max_pt_diff}")

    return {
        "final_items": final_items,
        "types_present": types_present,
        "max_str_diff": max_str_diff,
        "max_horse_diff": max_horse_diff,
        "max_pd_diff": max_pd_diff,
        "max_pt_diff": max_pt_diff,
        "cur_attr": cur_attr,
        "cur_riding": cur_riding,
        "cur_pd": cur_pd,
        "cur_pt": cur_pt,
        "orig_flags": flags_expr,
    }


def update_flags_expr(orig_expr: str, spec: dict, types_present: set) -> str:
    tokens = [t.strip() for t in orig_expr.split("|") if t.strip()]
    if tokens == ["0"]:
        tokens = []
    g_add = set(spec.get("guarantee", []))
    g_clr = set(spec.get("clear_guarantee", []))

    # Auto-ensure guarantee flags matching equipped categories
    if 12 in types_present: g_add.add("helmet")
    if 13 in types_present: g_add.add("armor")
    if 14 in types_present: g_add.add("boots")
    if 15 in types_present: g_add.add("gloves")
    if 7 in types_present and "shield" not in g_clr: g_add.add("shield")
    if types_present & {5, 6, 8, 9, 10, 16, 17}: g_add.add("ranged")
    if 1 in types_present or spec.get("mounted") is True:
        g_add.add("horse")
        if "tf_mounted" not in tokens:
            tokens.append("tf_mounted")
    elif spec.get("mounted") is False:
        tokens = [t for t in tokens if t != "tf_mounted"]
        g_clr.add("horse")

    for k in g_clr:
        sym = GUARANTEE_FLAGS[k]
        tokens = [t for t in tokens if t != sym]
    for k in sorted(g_add):
        if k in g_clr:
            continue
        sym = GUARANTEE_FLAGS[k]
        if sym not in tokens:
            tokens.append(sym)
    return "|".join(tokens) if tokens else "0"


def update_attrib_expr(orig_expr: str, req_str: int, cur_str: int, min_level: int = 0) -> str:
    expr = orig_expr.strip()
    if req_str > cur_str:
        if re.search(r"\bstr_\d+\b", expr):
            expr = re.sub(r"\bstr_\d+\b", f"str_{min(30, req_str)}", expr)
        elif re.search(r"\bdef_attrib\b", expr):
            # Avoid bitwise OR with def_attrib's embedded str_7 (which corrupts e.g. str_8|str_7 -> 15)
            expr = re.sub(r"\bdef_attrib\b", f"str_{min(30, req_str)}|agi_5|int_4|cha_4", expr)
        else:
            expr = f"str_{min(30, req_str)}|{expr}"
    if min_level > 0:
        lm = re.search(r"\blevel\((\d+)\)", expr)
        if lm and int(lm.group(1)) < min_level:
            expr = re.sub(r"\blevel\(\d+\)", f"level({min_level})", expr)
    return expr


def update_wp_expr(orig_expr: str, spec: dict, types_present: set) -> str:
    expr = orig_expr.strip()
    if spec.get("wp_expr"):
        return spec["wp_expr"]
    add_wps = []
    if types_present & {16, 17}:
        w = int(spec.get("min_wp_firearm", 100))
        if not re.search(r"\bwp_firearm\b", expr):
            add_wps.append(f"wp_firearm({w})")
    if 9 in types_present and "min_wp_crossbow" in spec:
        w = int(spec["min_wp_crossbow"])
        if re.search(r"\bwp_crossbow\s*\(\d+\)", expr):
            expr = re.sub(r"\bwp_crossbow\s*\(\d+\)", f"wp_crossbow({w})", expr)
        else:
            add_wps.append(f"wp_crossbow({w})")
    if 8 in types_present and "min_wp_archery" in spec:
        w = int(spec["min_wp_archery"])
        if re.search(r"\bwp_archery\s*\(\d+\)", expr):
            expr = re.sub(r"\bwp_archery\s*\(\d+\)", f"wp_archery({w})", expr)
        else:
            add_wps.append(f"wp_archery({w})")
    if add_wps:
        expr = expr + " | " + " | ".join(add_wps)
    return expr


def update_skills_expr(orig_expr: str, req_riding: int, req_pd: int, req_pt: int) -> str:
    expr = orig_expr.strip()
    for pat, name, req in (
        (r"\bknows_riding_(\d+)\b", "knows_riding", req_riding),
        (r"\bknows_power_draw_(\d+)\b", "knows_power_draw", req_pd),
        (r"\bknows_power_throw_(\d+)\b", "knows_power_throw", req_pt),
    ):
        if req <= 0:
            continue
        req = min(10, req)
        m = re.search(pat, expr)
        if m:
            if int(m.group(1)) < req:
                expr = re.sub(pat, f"{name}_{req}", expr)
        else:
            expr = f"{expr}|{name}_{req}"
    return expr


def cmd_apply(args):
    spec_doc = json.load(open(args.spec, encoding="utf-8"))
    troop_specs = spec_doc.get("troops", {})
    if not troop_specs:
        raise SystemExit("Spec JSON contains no 'troops' dict")

    meshes, mats, texs, dds = load_brf_and_dds_index()
    eligible = load_eligible_item_ids()
    rebuilt_base = load_rebuilt_base_item_ids() if (args.portable_rebuilt or spec_doc.get("portable_rebuilt", True)) else None
    items = pig.parse_item_kinds(os.path.join(LAB_DIR, "item_kinds1.txt"))

    troops_path = os.path.join(MS_DIR, "module_troops.py")
    src = open(troops_path, encoding="utf-8").read()
    spans = find_troop_tuple_spans(src)

    replacements = []
    for tid, tspec in troop_specs.items():
        if tid in ("player", "trp_player"):
            raise ValueError("Refusing to overwrite player troop")
        if tid not in spans:
            raise KeyError(f"Troop {tid!r} not found in module_troops.py")
        start, end, block = spans[tid]
        fields = split_top_level_fields(block)
        if len(fields) < 12:
            raise ValueError(f"Unexpected tuple length ({len(fields)}) for troop {tid!r}")

        plan = validate_loadout(tid, fields, tspec, eligible, items, meshes, mats, texs, dds, rebuilt_base=rebuilt_base)
        if tspec.get("name"):
            fields[1] = json.dumps(str(tspec["name"]))
            if tspec.get("plural"):
                fields[2] = json.dumps(str(tspec["plural"]))
            else:
                fields[2] = json.dumps(str(tspec["name"]))
        elif tspec.get("plural"):
            fields[2] = json.dumps(str(tspec["plural"]))
        fields[3] = update_flags_expr(fields[3], tspec, plan["types_present"])
        fields[7] = "\n   [" + ", ".join(plan["final_items"]) + "]"
        fields[8] = update_attrib_expr(
            fields[8], plan["max_str_diff"], plan["cur_attr"]["str"], int(tspec.get("min_level", 0))
        )
        fields[9] = update_wp_expr(fields[9], tspec, plan["types_present"])
        fields[10] = update_skills_expr(
            fields[10],
            max(plan["max_horse_diff"], int(tspec.get("min_riding", 0))),
            plan["max_pd_diff"],
            plan["max_pt_diff"],
        )
        new_block = "[" + ",".join(fields) + "]"
        replacements.append((start, end, tid, new_block, plan["final_items"]))

    # Apply bottom-up so character offsets stay exact
    new_src = src
    for start, end, tid, new_block, final_items in sorted(replacements, key=lambda x: x[0], reverse=True):
        new_src = new_src[:start] + new_block + new_src[end:]
        print(f"Patched {tid}: {len(final_items)} items")

    ast.parse(new_src)
    if args.dry_run:
        print("DRY RUN OK: AST parsed cleanly, no file written.")
        return

    with open(troops_path, "w", encoding="utf-8") as f:
        f.write(new_src)
    print(f"Updated {troops_path} ({len(replacements)} troops). Next: run `bash build_lab.sh` and `verify`.")


def cmd_verify(args):
    meshes, mats, texs, dds = load_brf_and_dds_index()
    items = pig.parse_item_kinds(os.path.join(LAB_DIR, "item_kinds1.txt"))
    with open(os.path.join(LAB_DIR, "item_kinds1.txt"), "r", encoding="utf-8", errors="ignore") as f:
        item_order = [l.split()[0] for l in f if l.startswith(" itm_") or l.startswith("itm_")]

    with open(os.path.join(LAB_DIR, "troops.txt"), "r", encoding="utf-8", errors="ignore") as f:
        tlines = [l.rstrip("\r\n") for l in f]

    spec_tids = set()
    if args.spec:
        spec_doc = json.load(open(args.spec, encoding="utf-8"))
        spec_tids = {"trp_" + k for k in spec_doc.get("troops", {})}

    # Known untouched Native Warband quirk (follower_woman carries bow with no arrows)
    native_quirks = set() if args.spec else {"trp_follower_woman"}

    # Parse compiled troops.txt records
    errs = []
    checked = 0
    i = 2
    while i < len(tlines):
        s = tlines[i].strip()
        if s.startswith("trp_"):
            hdr = s.split()
            tid = hdr[0]
            flags = int(hdr[3])
            inv_toks = [int(x) for x in tlines[i + 1].split()]
            stat_toks = [int(x) for x in tlines[i + 2].split()]
            t_str = stat_toks[0] if stat_toks else 0
            inv_ids = [inv_toks[k] for k in range(0, len(inv_toks), 2) if inv_toks[k] >= 0]

            want = tid in spec_tids if spec_tids else (not args.prefix or tid.startswith("trp_" + args.prefix) or tid.startswith(args.prefix))
            if want and tid not in native_quirks:
                checked += 1
                types = set()
                for idx in inv_ids:
                    if not (0 <= idx < len(item_order)):
                        errs.append((tid, f"invalid item index {idx}"))
                        continue
                    iid = item_order[idx]
                    info = items[iid]
                    tp = info["iflags"] & 0xFF
                    types.add(tp)
                    aerr = item_asset_error(info, meshes, mats, texs, dds)
                    if aerr and iid.startswith(IMPORTED_ITEM_PREFIXES):
                        errs.append((tid, f"{iid}: {aerr}"))
                    if tid in spec_tids and tp in (2, 3, 4, 7, 9, 12, 13, 14, 15, 16, 17) and info["stats"]["difficulty"] > t_str:
                        errs.append((tid, f"{iid}: difficulty={info['stats']['difficulty']} > str={t_str}"))
                if (16 in types or 17 in types) and 18 not in types:
                    errs.append((tid, "has pistol/musket without bullets (type 18)"))
                if 9 in types and 6 not in types:
                    errs.append((tid, "has crossbow/1866 gun without bolts (type 6)"))
                if 8 in types and 5 not in types:
                    errs.append((tid, "has bow without arrows (type 5)"))
                if (flags & 0x01000000) and 1 not in types:
                    errs.append((tid, "has tf_guarantee_horse without any horse (type 1)"))
            i += 7
        else:
            i += 1

    print(f"Troops audited: {checked}, errors={len(errs)}")
    for tid, msg in errs[:30]:
        print(f"  [ERR] {tid}: {msg}")
    if errs:
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect")
    p_ins.add_argument("--prefix", default="", help="Item prefix, e.g. itm_wf_, itm_inns_, itm_steam_")
    p_ins.add_argument("--faction", default="", help="Faction filter, e.g. fac_kingdom_1 or swadian")
    p_ins.add_argument("--troop", default="", help="Troop substring filter")
    p_ins.add_argument("--portable-rebuilt", action="store_true", help="Exclude Warband-only native items missing in SolidAndShade_Rebuilt")

    p_app = sub.add_parser("apply")
    p_app.add_argument("spec", help="Path to loadout JSON spec")
    p_app.add_argument("--dry-run", action="store_true")
    p_app.add_argument("--portable-rebuilt", action="store_true", help="Reject Warband-only native items missing in SolidAndShade_Rebuilt")

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--prefix", default="", help="Optional troop prefix filter")
    p_ver.add_argument("--spec", default="", help="Audit exact troops in loadout JSON")

    args = ap.parse_args()
    if args.cmd == "inspect":
        cmd_inspect(args)
    elif args.cmd == "apply":
        cmd_apply(args)
    elif args.cmd == "verify":
        cmd_verify(args)


if __name__ == "__main__":
    main()
