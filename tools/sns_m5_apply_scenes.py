from pathlib import Path
#!/usr/bin/env python3
"""
M5 Builder: Port SnS Scene Layer (L3) into SnS_remake on migrate/sns-full.
  1. Replace town_19_* (Veil) and classic hidden-site definitions (zendar_center, the_happy_boar,
     four_ways_inn, salt_mine) in module_scenes.py in-place with SnS exact terrain/passages/chests.
  2. Update chest bindings on existing shared scenes (town_1/2/5/13_center, town_3_store,
     town_17_tavern, village_4/35/56/66/84, training_ground_ranged_melee_1..5) to match SnS.
  3. Append all 27 SnS-only quest/hidden-site scenes at the end of module_scenes.py.
  4. Resolve all deferred and stale raw-integer troop spawn scenes (`troop[4] = scn_*|entry(ep)`)
     in module_troops.py (including marian, robin, graeae, npc17..33, knight_6_18..20, etc.).
  5. Update SnS_migration_checklist.csv for M5.
"""
import csv
import pathlib
import re
import sys

LAB = pathlib.Path(__file__).resolve().parent.parent
SNS = pathlib.Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))
PLANS = LAB / "plans" / "sns_migration"
MS = LAB / "module_system"


def load_id_map(path: pathlib.Path) -> dict[str, int]:
    d = {}
    for l in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^([a-zA-Z0-9_]+)\s*=\s*(\d+)", l)
        if m:
            d[m.group(1)] = int(m.group(2))
    return d


def fmt_scene_tuple(s) -> str:
    # s = (id, flags, mesh, body, min_pos, max_pos, water_level, terrain_code, other_scenes, chest_troops[, outer_terrain])
    parts = [
        repr(s[0]), f"0x{s[1]:x}" if isinstance(s[1], int) else repr(s[1]),
        repr(s[2]), repr(s[3]),
        repr(s[4]), repr(s[5]),
        repr(s[6]), repr(s[7]),
        repr(s[8]), repr(s[9]),
    ]
    if len(s) > 10 and s[10] not in (0, "0", "", None):
        parts.append(repr(str(s[10])))
    return "  (" + ", ".join(parts) + "),"


def step1_scenes():
    old_path = list(sys.path)
    sys.path.insert(0, str(SNS))
    try:
        import importlib
        import module_scenes as sns_ms
        importlib.reload(sns_ms)
        sns_scenes = list(sns_ms.scenes)
    finally:
        sys.path[:] = old_path

    sns_by_name = {s[0]: s for s in sns_scenes}

    # Load Lab module_scenes.py cleanly to inspect existing scene tuple lines
    ms_path = MS / "module_scenes.py"
    txt = ms_path.read_text(encoding="utf-8")

    # Strip previous M5 appended block if re-run
    marker_b = "# === BEGIN SNS QUEST & HIDDEN-SITE SCENES (27) ==="
    marker_e = "# === END SNS QUEST & HIDDEN-SITE SCENES (27) ==="
    if marker_b in txt:
        txt = re.sub(re.escape(marker_b) + r".*?" + re.escape(marker_e) + r"\n?", "", txt, flags=re.S)

    existing_lab_scns = set(re.findall(r'^\s*\(\s*["\']([a-zA-Z0-9_]+)["\']\s*,', txt, re.M))

    # Scenes whose definitions we replace in-place with SnS exact terrain/passages/chests:
    # (Preserves index order 100% — only updates the tuple payload!)
    replace_exact = {
        "town_19_center", "town_19_castle", "town_19_tavern", "town_19_store",
        "town_19_arena", "town_19_prison", "town_19_walls", "town_19_alley",
        "zendar_center", "the_happy_boar", "zendar_merchant", "zendar_arena",
        "four_ways_inn", "salt_mine",
    }

    # Existing shared scenes where we ONLY update the chest list (keep Lab terrain/passages/outer_terrain intact!)
    chest_overrides = {
        "town_1_center": [],
        "town_2_center": ["bonus_chest_3"],
        "town_5_center": ["bonus_chest_2"],
        "town_13_center": ["bonus_chest_1"],
        "town_3_store": ["bonus_chest_4"],
        "town_17_tavern": ["bonus_chest_6"],
        "village_4": ["bonus_chest_23"],
        "village_35": ["bonus_chest_10"],
        "village_56": ["bonus_chest_7"],
        "village_66": ["bonus_chest_13"],
        "village_84": ["bonus_chest_11"],
        "training_ground_ranged_melee_1": ["bonus_chest_18"],
        "training_ground_ranged_melee_2": ["bonus_chest_19"],
        "training_ground_ranged_melee_3": ["bonus_chest_20"],
        "training_ground_ranged_melee_4": ["bonus_chest_21"],
        "training_ground_ranged_melee_5": ["bonus_chest_22"],
    }

    # Helper: replace a scene tuple starting with ("name", ...) in module_scenes.py using balanced parens
    def replace_scene_tuple(src_txt: str, scn_name: str, new_line: str) -> str:
        m = re.search(rf'^[ \t]*\(\s*["\']{re.escape(scn_name)}["\']\s*,', src_txt, re.M)
        if not m:
            raise RuntimeError(f"Scene {scn_name!r} not found in Lab module_scenes.py")
        i = m.start()
        depth = 0
        in_str = None
        end = i
        while end < len(src_txt):
            ch = src_txt[end]
            if in_str:
                if ch == "\\" and end + 1 < len(src_txt):
                    end += 2
                    continue
                if ch == in_str:
                    in_str = None
            else:
                if ch in ('"', "'"):
                    in_str = ch
                elif ch == "#":
                    nl = src_txt.find("\n", end)
                    end = len(src_txt) if nl == -1 else nl
                    continue
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        end += 1
                        # consume trailing comma if present
                        while end < len(src_txt) and src_txt[end] in " \t":
                            end += 1
                        if end < len(src_txt) and src_txt[end] == ",":
                            end += 1
                        break
            end += 1
        return src_txt[:i] + new_line + src_txt[end:]

    rep_cnt = 0
    for snm in sorted(replace_exact):
        if snm in sns_by_name and snm in existing_lab_scns:
            txt = replace_scene_tuple(txt, snm, fmt_scene_tuple(sns_by_name[snm]))
            rep_cnt += 1

    # Load Lab scenes evaluated as Python tuples so we can cleanly update ONLY chest_troops on chest_overrides
    old_p = list(sys.path)
    sys.path.insert(0, str(MS))
    try:
        ns_lab = {}
        exec((MS / "header_scenes.py").read_text(encoding="utf-8", errors="ignore"), ns_lab)
        exec(txt, ns_lab)
        lab_scenes_by_name = {s[0]: list(s) for s in ns_lab["scenes"]}
    finally:
        sys.path[:] = old_p

    chest_cnt = 0
    for snm, new_chests in chest_overrides.items():
        if snm in lab_scenes_by_name:
            t = lab_scenes_by_name[snm]
            t[9] = list(new_chests)
            txt = replace_scene_tuple(txt, snm, fmt_scene_tuple(t))
            chest_cnt += 1

    # Append all 27 SnS-only scenes at the end of `scenes = [...]`
    sns_only = [s for s in sns_scenes if s[0] not in existing_lab_scns]
    append_lines = [f"  {marker_b}"]
    for s in sns_only:
        append_lines.append(fmt_scene_tuple(s))
    append_lines.append(f"  {marker_e}")

    idx = txt.rfind("]")
    assert idx != -1
    txt = txt[:idx] + "\n" + "\n".join(append_lines) + "\n" + txt[idx:]
    ms_path.write_text(txt, encoding="utf-8")
    print(f"[M5.1] Updated module_scenes.py: replaced {rep_cnt} Veil/classic scenes in-place, updated {chest_cnt} shared chest bindings, appended {len(sns_only)} SnS-only scenes.")


def step2_resolve_troop_spawn_scenes():
    """
    Bind ALL deferred `# SNS_DEFERRED_SCENE:` markers AND fix stale raw integer scene IDs
    on existing Lab SnS special troops (marian, robin, graeae, jackfrost, galatea, poseidon,
    mephistopheles, knight_6_18..20, etc.) to symbolic `scn_<name>|entry(<ep>)`.
    """
    old_path = list(sys.path)
    for k in [k for k in sys.modules if k.startswith(("header_", "ID_", "module_", "troops"))]:
        sys.modules.pop(k, None)
    sys.path.insert(0, str(SNS))
    try:
        import module_troops as sns_mt
        sns_troops = list(sns_mt.troops)
    finally:
        sys.path[:] = old_path

    sns_scn_by_id = {v: k for k, v in load_id_map(SNS / "ID_scenes.py").items()}
    # Build exact target scene|entry expression for every SnS special troop with nonzero t[4]
    special_scene_expr = {}
    for t in sns_troops:
        if t[4] != 0:
            ep = (t[4] >> 16) & 0xFFFF
            sid = t[4] & 0xFFFF
            snm = sns_scn_by_id.get(sid)
            if snm:
                special_scene_expr[t[0]] = f"{snm}|entry({ep})" if ep else snm

    mt_path = MS / "module_troops.py"
    lines = mt_path.read_text(encoding="utf-8").splitlines()
    fixed_deferred = 0
    fixed_stale = 0
    out_lines = []
    for l in lines:
        # 1. Resolve M4 deferred comments: ... , 0, 0, fac_... # SNS_DEFERRED_SCENE:scn_xxx|entry(N)
        m_def = re.search(r"\s*#\s*SNS_DEFERRED_SCENE:(\S+)$", l)
        if m_def:
            expr = m_def.group(1)
            code = l[: m_def.start()]
            # Replace the 5th element (`0` right after flags)
            m_trp = re.match(r'^(\s*\[[^,]+,[^,]+,[^,]+,[^,]+,\s*)0(\s*,.*)$', code)
            if m_trp:
                l = m_trp.group(1) + expr + m_trp.group(2)
                fixed_deferred += 1
        else:
            # 2. Fix stale raw integer scene IDs (>= 65536) on SnS special troops already in Lab!
            m_nm = re.match(r'^\s*\["([a-zA-Z0-9_]+)"\s*,', l)
            if m_nm and m_nm.group(1) in special_scene_expr:
                tnm = m_nm.group(1)
                m_raw = re.match(r'^(\s*\[[^,]+,[^,]+,[^,]+,[^,]+,\s*)(\d{5,})(\s*,.*)$', l)
                if m_raw:
                    l = m_raw.group(1) + special_scene_expr[tnm] + m_raw.group(3)
                    fixed_stale += 1
        out_lines.append(l)

    mt_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"[M5.2] Resolved {fixed_deferred} deferred M4 troop spawn scenes + repaired {fixed_stale} stale raw scene integers on existing SnS troops in module_troops.py.")


def step3_update_checklist():
    csv_path = PLANS / "SnS_migration_checklist.csv"
    rows = list(csv.reader(open(csv_path, encoding="utf-8")))
    for r in rows[1:]:
        if r[0] == "scenes":
            r[3] = "ported (M5)"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)
    print("[M5.3] Updated SnS_migration_checklist.csv for M5.")


if __name__ == "__main__":
    step1_scenes()
    step2_resolve_troop_spawn_scenes()
    step3_update_checklist()
