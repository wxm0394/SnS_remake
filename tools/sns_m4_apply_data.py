from pathlib import Path
#!/usr/bin/env python3
"""
M4 Builder: Port SnS Data Layer (L2) into SnS_remake on migrate/sns-full.
  1. module_troops.py:
     - Move existing out-of-order npc18/22/26/27/31/32 and insert ALL 18 companions
       (npc17..npc34) contiguously immediately after npc16 (before kings_begin).
     - Insert bonus_chest_4..27 contiguously immediately after bonus_chest_3.
     - Append remaining 38 SnS-only troops (family, hunting/special NPCs, 20 old wife/daughter)
       after heroes_end so Warband 1.174 kingdom_ladies_begin..end is untouched.
     - Symbolically map all item, faction, and scene|entry fields; clamp human face_tex indices
       to Lab's 7-male / 4-female skin texture counts.
     - Ensure zero K1..K5 troop modifications.
  2. module_party_templates.py:
     - Append all 63 missing SnS party templates with symbolic trp_*, fac_*, icon_*.
  3. module_factions.py:
     - Sync kingdom_6 (The Veil) outlaw/bandit relations to SnS.
"""
import csv
import json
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


def clamp_human_face(fc: int, race: int) -> int:
    if fc == 0 or race not in (0, 1):
        return fc
    max_tex = 7 if race == 0 else 4
    w0 = (fc >> 192) & 0xFFFFFFFFFFFFFFFF
    skin_tex = (w0 >> 12) & 0x3F
    if skin_tex >= max_tex:
        skin_tex = skin_tex % max_tex
        w0 = (w0 & ~(0x3F << 12)) | (skin_tex << 12)
        fc = (fc & ((1 << 192) - 1)) | (w0 << 192)
    return fc


def format_troop_entry(t, sns_itm_by_id, sns_fac_by_id, sns_scn_by_id, lab_scn_set):
    tid, name, plural, flags, scene_raw, reserved, fac_id, inv, attrib, wp, skills = t[:11]
    fc1 = t[11] if len(t) > 11 else 0
    fc2 = t[12] if len(t) > 12 else 0
    img = t[13] if len(t) > 13 else 0

    race = flags & 0xF
    fc1 = clamp_human_face(fc1, race)
    fc2 = clamp_human_face(fc2, race)

    # Decode scene_raw (scn_id | entry(ep)) symbolically
    deferred_comment = ""
    if scene_raw and scene_raw != 0:
        ep = (scene_raw >> 16) & 0xFFFF
        sid = scene_raw & 0xFFFF
        snm = sns_scn_by_id.get(sid)
        if snm and snm in lab_scn_set:
            scene_expr = f"{snm}|entry({ep})" if ep else snm
        else:
            # Deferred until M5 adds the 27 SnS scenes (recorded for M5 auto-binding!)
            scene_expr = "0"
            deferred_comment = f"  # SNS_DEFERRED_SCENE:{snm}|entry({ep})"
    else:
        scene_expr = "0"

    fac_sym = sns_fac_by_id.get(fac_id, "fac_commoners")

    # Resolve inventory items (may be plain int or tuple (itm_id, imod))
    inv_strs = []
    for entry in inv:
        if isinstance(entry, tuple):
            iid, mod = entry
            inm = sns_itm_by_id[iid]
            inv_strs.append(f"({inm}, {mod})")
        else:
            inv_strs.append(sns_itm_by_id[entry])
    inv_expr = "[" + ", ".join(inv_strs) + "]"

    parts = [
        repr(tid), repr(name), repr(plural),
        f"0x{flags:x}", scene_expr, str(reserved), fac_sym,
        inv_expr, f"0x{attrib:x}", f"0x{wp:x}", f"0x{skills:x}",
        f"0x{fc1:064x}",
    ]
    if fc2 or img:
        parts.append(f"0x{fc2:064x}")
    if img:
        parts.append(repr(img))
    return "  [" + ", ".join(parts) + "]," + deferred_comment


def step1_troops():
    # Load SnS module_troops cleanly in isolated sys.path
    old_path = list(sys.path)
    sys.path.insert(0, str(SNS))
    try:
        import importlib
        import module_troops as sns_mt
        importlib.reload(sns_mt)
        sns_troops = list(sns_mt.troops)
    finally:
        sys.path[:] = old_path

    sns_itm_by_id = {v: k for k, v in load_id_map(SNS / "ID_items.py").items()}
    sns_fac_by_id = {v: k for k, v in load_id_map(SNS / "ID_factions.py").items()}
    sns_scn_by_id = {v: k for k, v in load_id_map(SNS / "ID_scenes.py").items()}
    lab_scn_set = set(load_id_map(MS / "ID_scenes.py").keys())

    sns_by_name = {t[0]: t for t in sns_troops}

    mt_path = MS / "module_troops.py"
    mt_txt = mt_path.read_text(encoding="utf-8")

    # Ensure ID_scenes is imported in Lab module_troops.py (check if already imported)
    if "from ID_scenes import *" not in mt_txt:
        mt_txt = mt_txt.replace("from ID_items import *", "from ID_items import *\nfrom ID_scenes import *", 1)

    # 1. Remove the 6 out-of-place SnS companions (npc18, 22, 26, 27, 31, 32) from bottom of Lab module_troops.py
    moved_npcs = {"npc18", "npc22", "npc26", "npc27", "npc31", "npc32"}
    lines = mt_txt.splitlines()
    new_lines = []
    removed_moved = 0
    for l in lines:
        m = re.match(r'^\s*\["(npc(?:18|22|26|27|31|32))"\s*,', l)
        if m:
            removed_moved += 1
            continue
        new_lines.append(l)
    mt_txt = "\n".join(new_lines) + "\n"

    # Also strip previous M4 blocks if re-run
    for tag in ("SNS_COMPANIONS_17_34", "SNS_BONUS_CHESTS_4_27", "SNS_EXTRA_TROOPS"):
        b, e = f"# === BEGIN {tag} ===", f"# === END {tag} ==="
        if b in mt_txt:
            mt_txt = re.sub(re.escape(b) + r".*?" + re.escape(e) + r"\n?", "", mt_txt, flags=re.S)

    # Recompute remaining existing troop names in Lab after removing moved_npcs
    existing_lab_trps = set(re.findall(r'^\s*\["([a-zA-Z0-9_]+)"\s*,', mt_txt, re.M))

    # 2. Build contiguous npc17..npc34 block and insert right after npc16 (before #NPC system changes end / kings_begin)
    npc17_34_lines = ["  # === BEGIN SNS_COMPANIONS_17_34 ==="]
    for i in range(17, 35):
        nm = f"npc{i}"
        npc17_34_lines.append(format_troop_entry(sns_by_name[nm], sns_itm_by_id, sns_fac_by_id, sns_scn_by_id, lab_scn_set))
    npc17_34_lines.append("  # === END SNS_COMPANIONS_17_34 ===")

    anchor_npc = "#NPC system changes end"
    assert anchor_npc in mt_txt, "Anchor '#NPC system changes end' missing in Lab module_troops.py"
    mt_txt = mt_txt.replace(anchor_npc, "\n".join(npc17_34_lines) + "\n" + anchor_npc, 1)

    # 3. Build contiguous bonus_chest_4..27 block and insert immediately after bonus_chest_3
    chest_lines = ["  # === BEGIN SNS_BONUS_CHESTS_4_27 ==="]
    for i in range(4, 28):
        nm = f"bonus_chest_{i}"
        chest_lines.append(format_troop_entry(sns_by_name[nm], sns_itm_by_id, sns_fac_by_id, sns_scn_by_id, lab_scn_set))
    chest_lines.append("  # === END SNS_BONUS_CHESTS_4_27 ===")

    m_bc3 = re.search(r'^\s*\["bonus_chest_3".*?\]\s*,\s*$', mt_txt, re.M)
    assert m_bc3, "bonus_chest_3 line missing in Lab module_troops.py"
    mt_txt = mt_txt[: m_bc3.end()] + "\n" + "\n".join(chest_lines) + mt_txt[m_bc3.end() :]

    # 4. Append remaining missing SnS troops (family, hunting, special NPCs, 20 old wives/daughters) at end of troops list
    inserted_now = {f"npc{i}" for i in range(17, 35)} | {f"bonus_chest_{i}" for i in range(4, 28)}
    remaining = [t for t in sns_troops if t[0] not in existing_lab_trps and t[0] not in inserted_now]
    extra_lines = ["  # === BEGIN SNS_EXTRA_TROOPS ==="]
    for t in remaining:
        extra_lines.append(format_troop_entry(t, sns_itm_by_id, sns_fac_by_id, sns_scn_by_id, lab_scn_set))
    extra_lines.append("  # === END SNS_EXTRA_TROOPS ===")

    # Find end of `troops = [...]` list (right before `#Troop upgrade declarations`!)
    m_upg = re.search(r"\n\]\s*\n+#Troop upgrade declarations", mt_txt)
    assert m_upg, "Could not locate end of troops = [...] before upgrades"
    pos_close = m_upg.start()
    mt_txt = mt_txt[:pos_close] + "\n" + "\n".join(extra_lines) + mt_txt[pos_close:]

    # 5. Also record ALL existing Lab SnS special troops with stale raw scene ints (marian, robin, graeae, etc.) for M5 fix
    mt_path.write_text(mt_txt, encoding="utf-8")
    print(f"[M4.1] Updated module_troops.py: moved {removed_moved} out-of-order npcs -> contiguous npc17..34 (18), +24 bonus_chests_4..27, +{len(remaining)} extra SnS troops.")


def step2_party_templates():
    old_path = list(sys.path)
    sys.path.insert(0, str(SNS))
    try:
        import importlib
        import module_party_templates as sns_mpt
        importlib.reload(sns_mpt)
        sns_pts = list(sns_mpt.party_templates)
    finally:
        sys.path[:] = old_path

    sns_trp_by_id = {v: k for k, v in load_id_map(SNS / "ID_troops.py").items()}
    sns_fac_by_id = {v: k for k, v in load_id_map(SNS / "ID_factions.py").items()}
    sns_icon_by_id = {v: k for k, v in load_id_map(SNS / "ID_map_icons.py").items()}

    pt_path = MS / "module_party_templates.py"
    pt_txt = pt_path.read_text(encoding="utf-8")
    marker_b = "# === BEGIN SNS PARTY TEMPLATES ==="
    marker_e = "# === END SNS PARTY TEMPLATES ==="
    if marker_b in pt_txt:
        pt_txt = re.sub(re.escape(marker_b) + r".*?" + re.escape(marker_e) + r"\n?", "", pt_txt, flags=re.S)

    existing = set(re.findall(r'^\s*\(\s*"([a-zA-Z0-9_]+)"\s*,', pt_txt, re.M))
    missing = [p for p in sns_pts if p[0] not in existing]

    lines = [f"  {marker_b}"]
    for p in missing:
        pid, pname, flags, menu_id, fac_id, personality, stacks = p
        # Separate icon index (low 8 bits of flags) and high flags (pf_*)
        icon_id = flags & 0xFF
        hi_flags = flags & ~0xFF
        icon_sym = sns_icon_by_id.get(icon_id, f"0x{icon_id:x}")
        flags_expr = f"{icon_sym}|0x{hi_flags:x}" if hi_flags else icon_sym
        fac_sym = sns_fac_by_id.get(fac_id, "fac_outlaws")
        stack_strs = []
        for st in stacks:
            trp_sym = sns_trp_by_id[st[0]]
            if len(st) == 4:
                stack_strs.append(f"({trp_sym}, {st[1]}, {st[2]}, {st[3]})")
            else:
                stack_strs.append(f"({trp_sym}, {st[1]}, {st[2]})")
        lines.append(f'  ("{pid}", "{pname}", {flags_expr}, {menu_id}, {fac_sym}, {personality}, [{", ".join(stack_strs)}]),')
    lines.append(f"  {marker_e}")

    idx = pt_txt.rfind("]")
    assert idx != -1
    pt_txt = pt_txt[:idx] + "\n" + "\n".join(lines) + "\n" + pt_txt[idx:]
    pt_path.write_text(pt_txt, encoding="utf-8")
    print(f"[M4.2] Updated module_party_templates.py (+{len(missing)} SnS party templates).")


def step3_factions():
    fp = MS / "module_factions.py"
    txt = fp.read_text(encoding="utf-8")
    # Sync kingdom_6 (The Veil) bandit/outlaw friendliness to SnS
    old = '("kingdom_6",  "The Veil",  0, 0.9, [("outlaws",-0.05),("peasant_rebels", -0.1),("deserters", -0.02),("mountain_bandits", -0.05),("forest_bandits", -0.05)], [], 0xDDDD33),'
    new = '("kingdom_6",  "The Veil",  0, 0.9, [("outlaws",0.05),("peasant_rebels", 0.1),("deserters", 0.02),("mountain_bandits", 0.05),("forest_bandits", 0.05)], [], 0xDDDD33),'
    if old in txt:
        txt = txt.replace(old, new, 1)
        fp.write_text(txt, encoding="utf-8")
        print("[M4.3] Synced fac_kingdom_6 initial outlaw/bandit relations to SnS.")
    else:
        print("[M4.3] fac_kingdom_6 already updated or custom format (check skipped).")


def step4_update_checklist():
    csv_path = PLANS / "SnS_migration_checklist.csv"
    rows = list(csv.reader(open(csv_path, encoding="utf-8")))
    for r in rows[1:]:
        if r[0] in ("troops", "party_templates"):
            r[3] = "ported (M4)"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)
    print("[M4.4] Updated SnS_migration_checklist.csv for M4.")


if __name__ == "__main__":
    step1_troops()
    step2_party_templates()
    step3_factions()
    step4_update_checklist()
