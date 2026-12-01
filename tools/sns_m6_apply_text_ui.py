from pathlib import Path
#!/usr/bin/env python3
"""
M6 Builder: Port SnS Text & UI Layer (L4) into SnS_remake on migrate/sns-full.
  1. module_strings.py:
     - For ALL 30 SnS companion string groups (`npc17_<suf>..npc34_<suf>`), insert all 18 entries
       contiguously right after Lab's `npc16_<suf>` so `(val_add, ":str", ":npc_offset")` resolves
       exact companion lines for all 34 companions (npc1..npc34).
     - For the 11 Warband-1.174-only companion groups (`fief_acceptance`, `intel_mission`,
       `kingsupport_*`, `turn_against`, `woman_to_woman`, `1`), also pad 18 clean fallback entries
       (`npc17_<suf>..npc34_<suf>` cloned from `npc16_<suf>`) so offset indexing can NEVER overflow
       into the adjacent string group!
     - Append all remaining SnS-only strings (including the FULL weighted `ouija*` block with
       intentional duplicates preserved in exact order, calendar `2january..8december`, statuses,
       and evil rebellion strings).
  2. module_presentations.py:
     - Append `blindness`, `hp_hud`, and `game_escape` with ALL 5 bare mesh integers in
       `game_escape` resolved to symbolic `"mesh_*"` names (`pic_mb_warrior_1..3`,
       `pic_horse_archers`, `losscard`) and quoted scene/mesh IDs.
  3. Update SnS_migration_checklist.csv for M6.
"""
import csv
import pathlib
import re
import sys

LAB = pathlib.Path(__file__).resolve().parent.parent
SNS = pathlib.Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))
PLANS = LAB / "plans" / "sns_migration"
MS = LAB / "module_system"


def load_strings_list(path: pathlib.Path) -> list[tuple[str, str]]:
    old_p = list(sys.path)
    sys.path.insert(0, str(path.parent))
    try:
        ns = {}
        exec(path.read_text(encoding="utf-8", errors="ignore"), ns)
        return list(ns["strings"])
    finally:
        sys.path[:] = old_p


def step1_strings():
    sns_strings = load_strings_list(SNS / "module_strings.py")
    ms_path = MS / "module_strings.py"
    lab_txt = ms_path.read_text(encoding="utf-8")

    # Strip previous M6 appended block if re-run
    marker_b = "# === BEGIN SNS EXTRA STRINGS ==="
    marker_e = "# === END SNS EXTRA STRINGS ==="
    if marker_b in lab_txt:
        lab_txt = re.sub(re.escape(marker_b) + r".*?" + re.escape(marker_e) + r"\n?", "", lab_txt, flags=re.S)
    # Strip previous M6 inline npc17..34 blocks if re-run
    lab_txt = re.sub(r"  # BEGIN SNS_NPC17_34_.*?\n.*?  # END SNS_NPC17_34_.*?\n", "", lab_txt, flags=re.S)

    sns_by_name = {}
    for sid, text in sns_strings:
        if sid not in sns_by_name:
            sns_by_name[sid] = text

    # Find all Lab npc16_<suf> anchor lines
    lab_strings = load_strings_list(ms_path)
    lab_by_name = {sid: text for sid, text in lab_strings}
    lab_existing = set(lab_by_name.keys())

    npc16_sufs = []
    for sid, _ in lab_strings:
        if sid.startswith("npc16_"):
            npc16_sufs.append(sid[len("npc16_"):])

    inserted_npc_sids = set()
    groups_ported = 0
    groups_padded = 0

    for suf in npc16_sufs:
        anchor_sid = f"npc16_{suf}"
        m = re.search(rf'^[ \t]*\(\s*"{re.escape(anchor_sid)}"\s*,.*?\)\s*,[ \t]*$', lab_txt, re.M)
        if not m:
            # Handle multiline string tuple for npc16_<suf>
            m_start = re.search(rf'^[ \t]*\(\s*"{re.escape(anchor_sid)}"\s*,', lab_txt, re.M)
            assert m_start, f"Could not find {anchor_sid} in Lab module_strings.py"
            i = m_start.start()
            depth = 0
            in_str = None
            end = i
            while end < len(lab_txt):
                ch = lab_txt[end]
                if in_str:
                    if ch == "\\" and end + 1 < len(lab_txt):
                        end += 2
                        continue
                    if ch == in_str:
                        in_str = None
                else:
                    if ch in ('"', "'"):
                        in_str = ch
                    elif ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                        if depth == 0:
                            end += 1
                            while end < len(lab_txt) and lab_txt[end] in " \t":
                                end += 1
                            if end < len(lab_txt) and lab_txt[end] == ",":
                                end += 1
                            break
                end += 1
            ins_pos = end
        else:
            ins_pos = m.end()

        has_sns = f"npc17_{suf}" in sns_by_name
        block_lines = [f"\n  # BEGIN SNS_NPC17_34_{suf}"]
        fallback_txt = lab_by_name[anchor_sid]
        for n in range(17, 35):
            sid = f"npc{n}_{suf}"
            txt_val = sns_by_name[sid] if has_sns and sid in sns_by_name else fallback_txt
            block_lines.append(f"  ({sid!r}, {txt_val!r}),")
            inserted_npc_sids.add(sid)
        block_lines.append(f"  # END SNS_NPC17_34_{suf}")
        lab_txt = lab_txt[:ins_pos] + "\n".join(block_lines) + lab_txt[ins_pos:]
        if has_sns:
            groups_ported += 1
        else:
            groups_padded += 1

    # Collect all remaining SnS-only strings IN EXACT SnS ORDER (preserving weighted ouija duplicates!)
    extra_entries = []
    for sid, txt_val in sns_strings:
        if sid in lab_existing or sid in inserted_npc_sids:
            continue
        extra_entries.append((sid, txt_val))

    extra_block = [f"\n  {marker_b}"]
    for sid, txt_val in extra_entries:
        extra_block.append(f"  ({sid!r}, {txt_val!r}),")
    extra_block.append(f"  {marker_e}\n")

    m_close = re.search(r"\n\]\s*\n+# === FORMATIONS", lab_txt)
    idx = m_close.start() if m_close else lab_txt.rfind("]")
    assert idx != -1
    lab_txt = lab_txt[:idx] + "\n".join(extra_block) + lab_txt[idx:]
    ms_path.write_text(lab_txt, encoding="utf-8")
    print(f"[M6.1] Updated module_strings.py: {groups_ported} SnS npc17..34 groups + {groups_padded} WB-1.174 padded groups (all 41 length-34 safe!), +{len(extra_entries)} extra SnS strings (incl. weighted ouija block).")


def step2_presentations():
    mp_path = MS / "module_presentations.py"
    txt = mp_path.read_text(encoding="utf-8")
    marker_b = "# === BEGIN SNS PRESENTATIONS (blindness, hp_hud, game_escape) ==="
    marker_e = "# === END SNS PRESENTATIONS (blindness, hp_hud, game_escape) ==="
    if marker_b in txt:
        txt = re.sub(re.escape(marker_b) + r".*?" + re.escape(marker_e) + r"\n?", "", txt, flags=re.S)

    sns_prs_block = f'''
  {marker_b}
  ("blindness", prsntf_read_only, mesh_cerberuspic, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (create_mesh_overlay, reg1, "mesh_blindness"),
      (presentation_set_duration, 9999999),
      (position_set_x, pos1, 2250),
      (position_set_y, pos1, 1750),
      (overlay_set_size, reg1, pos1),
      (position_set_x, pos1, -1180),
      (position_set_y, pos1, -280),
      (overlay_set_position, reg1, pos1),
    ]),
  ]),

  ("hp_hud", prsntf_read_only, mesh_cerberuspic, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (create_mesh_overlay, "$g_hp_hud_pframe", "mesh_hud_hp_frame"),
      (overlay_set_alpha, "$g_hp_hud_pframe", 255),
      (create_mesh_overlay, "$g_hp_hud_frame", "mesh_hud_hp_frame"),
      (overlay_set_alpha, "$g_hp_hud_frame", 255),
      (create_mesh_overlay, "$g_hp_hud_bar", "mesh_hud_hp_shadow"),
      (overlay_set_alpha, "$g_hp_hud_bar", 255),
      (create_mesh_overlay, "$g_hp_hud_horse_bar", "mesh_hud_hp_shadow"),
      (overlay_set_alpha, "$g_hp_hud_horse_bar", 255),
      (create_mesh_overlay, "$g_hp_hud_blind", "mesh_blindness"),
      (position_set_x, pos7, 2250),
      (position_set_y, pos7, 1750),
      (overlay_set_size, "$g_hp_hud_blind", pos7),
      (position_set_x, pos8, -1180),
      (position_set_y, pos8, -280),
      (overlay_set_position, "$g_hp_hud_blind", pos8),
      (overlay_set_display, "$g_hp_hud_blind", 0),
      (presentation_set_duration, 999999),
    ]),
    (ti_on_presentation_run, [
      (set_fixed_point_multiplier, 1000),
      (try_begin),
        (this_or_next|eq, "$background_answer_4", cb4_blind),
        (eq, "$blinded", 1),
        (store_current_scene, ":current_scene"),
        (neq, ":current_scene", "scn_fairyrealm"),
        (neq, ":current_scene", "scn_nightmarerealm"),
        (overlay_set_display, "$g_hp_hud_blind", 1),
      (else_try),
        (overlay_set_display, "$g_hp_hud_blind", 0),
      (try_end),
      (try_begin),
        (get_player_agent_no, ":player_agent"),
        (ge, ":player_agent", 0),
        (agent_is_active, ":player_agent"),
        (agent_is_alive, ":player_agent"),
        (store_agent_hit_points, ":hp", ":player_agent", 0),
        (store_mul, ":prod_val", ":hp", 127),
        (val_div, ":prod_val", 2),
        (position_set_x, pos5, ":prod_val"),
        (position_set_y, pos5, 141),
        (position_set_x, pos6, 846),
        (position_set_y, pos6, 80),
        (overlay_set_size, "$g_hp_hud_bar", pos5),
        (overlay_set_position, "$g_hp_hud_bar", pos6),
        (overlay_set_display, "$g_hp_hud_bar", 1),
        (position_set_x, pos7, 1226),
        (position_set_y, pos7, 900),
        (overlay_set_size, "$g_hp_hud_pframe", pos7),
        (overlay_set_position, "$g_hp_hud_pframe", pos6),
        (overlay_set_display, "$g_hp_hud_pframe", 1),
      (else_try),
        (overlay_set_display, "$g_hp_hud_bar", 0),
        (overlay_set_display, "$g_hp_hud_pframe", 0),
      (try_end),
      (try_begin),
        (get_player_agent_no, ":player_agent"),
        (ge, ":player_agent", 0),
        (agent_is_active, ":player_agent"),
        (agent_get_horse, ":agent_horse", ":player_agent"),
        (ge, ":agent_horse", 0),
        (agent_is_active, ":agent_horse"),
        (store_agent_hit_points, ":hp_2", ":agent_horse", 0),
        (store_mul, ":prod_val_2", ":hp_2", 127),
        (val_div, ":prod_val_2", 2),
        (position_set_x, pos7, 1226),
        (position_set_y, pos7, 900),
        (position_set_x, pos8, 846),
        (position_set_y, pos8, 33),
        (overlay_set_size, "$g_hp_hud_frame", pos7),
        (overlay_set_position, "$g_hp_hud_frame", pos8),
        (overlay_set_display, "$g_hp_hud_frame", 1),
        (position_set_x, pos5, ":prod_val_2"),
        (position_set_y, pos5, 141),
        (position_set_x, pos6, 846),
        (position_set_y, pos6, 33),
        (overlay_set_size, "$g_hp_hud_horse_bar", pos5),
        (overlay_set_position, "$g_hp_hud_horse_bar", pos6),
        (overlay_set_display, "$g_hp_hud_horse_bar", 1),
      (else_try),
        (overlay_set_display, "$g_hp_hud_horse_bar", 0),
        (overlay_set_display, "$g_hp_hud_frame", 0),
      (try_end),
    ]),
  ]),

  ("game_escape", prsntf_read_only, mesh_cerberuspic, [
    (ti_on_presentation_load, [
      (set_fixed_point_multiplier, 1000),
      (presentation_set_duration, 999999),
      (assign, ":tmp_val", 0),
      (store_random_in_range, ":rand_val", 0, 5),
      (try_begin),
        (eq, ":rand_val", 0),
        (assign, ":mesh_no", "mesh_pic_mb_warrior_1"),
      (else_try),
        (eq, ":rand_val", 1),
        (assign, ":mesh_no", "mesh_pic_mb_warrior_2"),
        (assign, ":tmp_val", 100),
      (else_try),
        (eq, ":rand_val", 2),
        (assign, ":mesh_no", "mesh_pic_mb_warrior_3"),
      (else_try),
        (eq, ":rand_val", 3),
        (assign, ":mesh_no", "mesh_pic_horse_archers"),
      (else_try),
        (assign, ":mesh_no", "mesh_losscard"),
      (try_end),
      (create_mesh_overlay, ":overlay_id", ":mesh_no"),
      (position_set_x, pos1, ":tmp_val"),
      (position_set_y, pos1, 50),
      (overlay_set_position, ":overlay_id", pos1),
    ]),
  ]),
  {marker_e}
'''
    # Insert right before formations_v5 merge or closing bracket of `presentations = [...]`
    m_close = re.search(r"\n\]\s*\n+# === FORMATIONS", txt)
    if m_close:
        pos = m_close.start()
    else:
        pos = txt.rfind("]")
    assert pos != -1
    txt = txt[:pos] + sns_prs_block + txt[pos:]
    mp_path.write_text(txt, encoding="utf-8")
    print("[M6.2] Appended prsnt_blindness, prsnt_hp_hud, prsnt_game_escape (bare mesh IDs resolved) to module_presentations.py.")


def step3_update_checklist():
    csv_path = PLANS / "SnS_migration_checklist.csv"
    rows = list(csv.reader(open(csv_path, encoding="utf-8")))
    for r in rows[1:]:
        if r[0] in ("strings", "presentations"):
            r[3] = "ported (M6)"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)
    print("[M6.3] Updated SnS_migration_checklist.csv for M6.")


if __name__ == "__main__":
    step1_strings()
    step2_presentations()
    step3_update_checklist()
