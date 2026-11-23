#!/usr/bin/env python3
"""
Import SolidAndShadeWB K6 Towns, Castles, Villages, Pure Otherworld Scene Viewer Scenes,
132 Custom SnS Scene Props, World-Map Names, and Original Scene-Resident SnS NPCs into SnS_Gothic_Lab.

Strict Guarantees:
  - ZERO modifications to K1-K5 human kingdoms or town_19 (Shariz).
  - Preserves all existing troop IDs & indices (append-only for new SnS scene NPCs).
  - Wires inject_sns_k6_scenes.py at the end of build_lab.sh so K6 .sco files are never overwritten.
"""
import os
import pathlib
import re
import sys

LAB = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab")
MS_DIR = LAB / "module_system"
MS_ORIG = pathlib.Path("/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e/scratch/ms_orig")
CSNS = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/Carpathian Solid & Shade")
SNS_MOD = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SolidAndShadeWB")

sys.path.insert(0, str(LAB / "tools"))
from inject_sns_k6_scenes import SCO_DEPLOY_MAP
from overhaul_undead_k6 import format_troop_tuple, load_item_types, parse_ms_orig_troops

# World-map party renames (English, Chinese) so all migrated SnS strongholds are instantly findable
PARTY_RENAMES = {
    "town_21": ("The Unknown (Necropolis)", "冥府死灵之城 (The Unknown)"),
    "town_20": ("Old Zendar", "老禅达 (Old Zendar)"),
    "town_22": ("Four Ways Inn", "四路客栈遗址 (Four Ways Inn)"),
    "castle_41": ("Barter Town", "物物交易镇 (Barter Town)"),
    "castle_42": ("Ivory Temple", "象牙神殿 (Ivory Temple)"),
    "castle_43": ("Usherwood", "厄舍林 (Usherwood)"),
    "castle_44": ("Thieves Den", "盗贼巢穴 (Thieves Den)"),
    "castle_45": ("Hiraeth", "家园·希拉埃斯 (Hiraeth)"),
    "castle_46": ("Salt Mine", "废弃盐矿 (Salt Mine)"),
    "village_91": ("Green Meteorite", "绿陨石旷野 (Green Meteorite)"),
    "village_92": ("Fallen Antihero", "陨落反英雄古战场 (Fallen Antihero)"),
    "village_93": ("Usherwood Estate", "厄舍庄园林地 (Usherwood Estate)"),
    "village_94": ("Bloodfountain & Cave", "喷血池与拉弥亚洞窟 (Bloodfountain & Cave)"),
}

# Scene-resident NPCs to spawn at original entry points:
# dst_lab_scene_id -> [(ms_orig_troop_id, entry_point), ...]
SCENE_NPC_SPAWNS = {
    # Old Zendar (town_20)
    "town_20_center": [("constable_hareck", 5), ("npc26", 8)],
    "town_20_castle": [("npc27", 1)],
    "town_20_tavern": [("xerina", 5), ("dranton", 2), ("kradus", 3), ("buxworth", 1)],
    # Four Ways Inn (town_22)
    "town_22_castle": [("trueapothecary", 5)],
    "town_22_prison": [("euryale", 2)],
    "town_22_tavern": [("graeae", 13)],
    # Castles 41..46
    "castle_41_exterior": [
        ("drdealgood", 1), ("barterer", 9), ("plaster", 13), ("dolomite", 14),
        ("npc31", 4), ("npc32", 3), ("max", 12), ("enmity", 11),
    ],
    "castle_41_interior": [("horsekiller", 8)],
    "castle_42_exterior": [("moontooth", 6)],
    "castle_42_interior": [("nikola", 5)],
    "castle_43_exterior": [
        ("robin", 5), ("marian", 3), ("much", 6), ("tuck", 4),
        ("john", 2), ("alan", 1), ("will", 7), ("circe", 8),
    ],
    "castle_43_interior": [("robinghost", 5), ("sheriff1", 9)],
    "castle_44_interior": [("npc18", 1)],
    "castle_46_interior": [("greatartificer", 5)],
    # Villages 91..94
    "village_92": [("deadantihero", 1)],
    "village_93": [("robinghost", 5), ("sheriff1", 9)],
    "village_94": [("npc22", 8), ("constable_hareck", 8)],
    # 5 Pure Otherworld Scene Viewer Scenes
    "sns_necropolis_fates": [("knight_6_18", 2), ("knight_6_19", 5), ("knight_6_20", 1)],
    "sns_whalebelly": [("akhadthell", 1)],
    "sns_museum": [("graeae", 13)],
    "sns_fairyrealm": [
        ("threeblindmice", 6), ("theking", 7), ("thequeen", 8), ("thyself", 9),
        ("thefarmer", 10), ("thehuntsman", 11), ("thepiper", 12), ("thecandlestickmaker", 13),
        ("thebaker", 14), ("thebutcher", 15), ("hansel", 16), ("gretel", 17),
        ("jabberwock", 18), ("bandersnatch", 19), ("truth", 20), ("lies", 21),
        ("tweedledum", 22), ("tweedledee", 23), ("rustmonster", 24), ("mamad", 27),
    ],
}


def parse_ms_orig_scenes():
    """Parse MS_ORIG/module_scenes.py tuples into dict: scene_id -> full tuple fields."""
    txt = (MS_ORIG / "module_scenes.py").read_text(encoding="utf-8", errors="ignore")
    out = {}
    pat = re.compile(
        r'^\s*\(\s*"([^"]+)"\s*,\s*([^,]+),\s*"([^"]*)"\s*,\s*"([^"]*)"\s*,\s*(\([^)]+\))\s*,\s*(\([^)]+\))\s*,\s*([^,]+),\s*"([^"]*)"\s*,\s*\[[^\]]*\]\s*,\s*\[[^\]]*\](?:\s*,\s*([^\)\n]+))?\s*\)',
        re.M,
    )
    for m in pat.finditer(txt):
        sid = m.group(1)
        flags = m.group(2).strip()
        mesh = m.group(3)
        body = m.group(4)
        min_p = m.group(5)
        max_p = m.group(6)
        water = m.group(7).strip()
        terrain = m.group(8)
        outer = (m.group(9) or "0").strip()
        out[sid] = {
            "flags": flags,
            "mesh": mesh,
            "body": body,
            "min_p": min_p,
            "max_p": max_p,
            "water": water,
            "terrain": terrain,
            "outer": outer,
        }
    return out


def format_scene_tuple(dst_id, sdata, passages="[]", chest_troops="[]"):
    outer_part = f', {sdata["outer"]}' if sdata["outer"] and sdata["outer"] != "0" else ""
    return (
        f'  ("{dst_id}", {sdata["flags"]}, "{sdata["mesh"]}", "{sdata["body"]}", '
        f'{sdata["min_p"]}, {sdata["max_p"]}, {sdata["water"]}, "{sdata["terrain"]}", '
        f'{passages}, {chest_troops}{outer_part}),\n'
    )


def main():
    # =========================================================================
    # 1. Generate module_system/sns_scene_props.py (132 SnS custom scene props)
    # =========================================================================
    orig_sp_txt = (MS_ORIG / "module_scene_props.py").read_text(encoding="utf-8", errors="ignore")
    lab_sp_path = MS_DIR / "module_scene_props.py"
    lab_sp_txt = lab_sp_path.read_text(encoding="utf-8", errors="ignore")

    # Remove any old SNS_SCENE_PROPS block to stay idempotent
    sp_begin = "# === BEGIN SNS SCENE PROPS ==="
    sp_end = "# === END SNS SCENE PROPS ==="
    if sp_begin in lab_sp_txt and sp_end in lab_sp_txt:
        lab_sp_txt = re.sub(re.escape(sp_begin) + r".*?" + re.escape(sp_end) + r"\n?", "", lab_sp_txt, flags=re.DOTALL)

    lab_sp_ids = set(re.findall(r'^\s*\(\s*"([^"]+)"', lab_sp_txt, re.M))
    sns_props_lines = [
        "# Auto-generated by tools/import_sns_k6_scenes.py -- SolidAndShadeWB custom scene props",
        "from header_scene_props import *",
        "",
        "SNS_SCENE_PROPS = [",
    ]
    sp_added = 0
    for m in re.finditer(r'^\s*\(\s*"([^"]+)"\s*,\s*([^,]+),\s*"([^"]*)"\s*,\s*"([^"]*)"', orig_sp_txt, re.M):
        pid, pflags, pmesh, pbody = m.group(1), m.group(2).strip(), m.group(3), m.group(4)
        if pid in lab_sp_ids:
            continue
        if pid.startswith("banner_g1"):
            pmesh = "banner_f" + pid[-2:]
        sns_props_lines.append(f'  ("{pid}", {pflags}, "{pmesh}", "{pbody}", []),')
        sp_added += 1
    sns_props_lines.append("]\n")
    (MS_DIR / "sns_scene_props.py").write_text("\n".join(sns_props_lines), encoding="utf-8")

    if "from sns_scene_props import SNS_SCENE_PROPS" not in lab_sp_txt:
        lab_sp_txt = "from sns_scene_props import SNS_SCENE_PROPS\n" + lab_sp_txt
    anchor_sp = "# === END BW TOWN PROPS ==="
    assert anchor_sp in lab_sp_txt
    lab_sp_txt = lab_sp_txt.replace(
        anchor_sp,
        anchor_sp + f"\n{sp_begin}\n] + SNS_SCENE_PROPS + [\n{sp_end}",
        1,
    )
    lab_sp_path.write_text(lab_sp_txt, encoding="utf-8")
    print(f"1. Generated sns_scene_props.py ({sp_added} SnS custom props) & wired into module_scene_props.py.")

    # =========================================================================
    # 2. Update module_scenes.py for all 40 K6 stronghold scenes + 5 Otherworld scenes
    # =========================================================================
    orig_scenes = parse_ms_orig_scenes()
    print(f"   Parsed {len(orig_scenes)} scenes from MS_ORIG/module_scenes.py.")

    ms_path = MS_DIR / "module_scenes.py"
    ms_lines = ms_path.read_text(encoding="utf-8", errors="ignore").splitlines(keepends=True)

    k6_scene_repls = {
        dst_id: orig_scenes[src_id]
        for dst_id, src_id in SCO_DEPLOY_MAP.items()
        if not dst_id.startswith("sns_")
    }

    out_ms = []
    i = 0
    scn_replaced = 0
    while i < len(ms_lines):
        ln = ms_lines[i]
        m = re.match(r'^\s*\(\s*"([a-zA-Z0-9_]+)"', ln)
        if m and m.group(1) in k6_scene_repls:
            dst_id = m.group(1)
            # Consume entire existing scene tuple
            buf = []
            depth = 0
            while i < len(ms_lines):
                cur = ms_lines[i]
                buf.append(cur)
                code_p = cur.split("#")[0]
                depth += code_p.count("(") - code_p.count(")")
                i += 1
                if depth <= 0:
                    break
            orig_block = "".join(buf)
            # Preserve passage list for towns/castles if needed (e.g. ["town_21_castle", ...]) so doors still work
            pm = re.search(r'"0x?[0-9a-fA-F]*"\s*,\s*(\[[^\]]*\])\s*,\s*(\[[^\]]*\])', orig_block)
            passages = pm.group(1) if pm else "[]"
            chests = pm.group(2) if pm else "[]"
            out_ms.append(format_scene_tuple(dst_id, k6_scene_repls[dst_id], passages=passages, chest_troops=chests))
            scn_replaced += 1
        else:
            out_ms.append(ln)
            i += 1

    ms_new = "".join(out_ms)
    if "from sns_otherworld_scenes import SNS_OTHERWORLD_SCENES" not in ms_new:
        ms_new = ms_new.rstrip() + "\n\nfrom sns_otherworld_scenes import SNS_OTHERWORLD_SCENES\nscenes.extend(SNS_OTHERWORLD_SCENES)\n"
    ms_path.write_text(ms_new, encoding="utf-8")
    print(f"2. Replaced {scn_replaced} / {len(k6_scene_repls)} K6 scene definitions in module_scenes.py.")

    # =========================================================================
    # 3. Generate module_system/sns_otherworld_scenes.py & wire into Scene Viewer
    # =========================================================================
    otherworld_specs = [
        ("sns_necropolis_fates", "necropolis_fates", "1. [SnS] Hall of the Fates (命运三女神殿堂 · 克洛索/拉克西丝/阿特洛波斯)"),
        ("sns_nightmarerealm",   "nightmarerealm",   "2. [SnS] Nightmare Realm (梦魇领域 · 猩红穹顶异界)"),
        ("sns_fairyrealm",       "fairyrealm",       "3. [SnS] Fairy Realm (妖精领域 · 黑暗童话与爱丽丝20怪)"),
        ("sns_whalebelly",       "whalebelly",       "4. [SnS] Belly of the Whale (巨鲸腹中 · 阿克哈德·塞尔)"),
        ("sns_museum",           "museum",           "5. [SnS] The Museum (异界博物馆 · 珍奇画廊与灰发女妖格莉伊)"),
    ]
    ow_lines = [
        "# Auto-generated by tools/import_sns_k6_scenes.py -- SolidAndShadeWB Pure Otherworld Scenes",
        "from header_scenes import *",
        "from header_operations import *",
        "from header_game_menus import *",
        "",
        "SNS_OTHERWORLD_SCENES = [",
    ]
    for dst_id, src_id, _ in otherworld_specs:
        ow_lines.append(format_scene_tuple(dst_id, orig_scenes[src_id]).rstrip("\n"))
    ow_lines.append("]\n")
    ow_lines.append("SNS_OTHERWORLD_MENUS = [")
    ow_lines.append('  ("lab_scn_cat6_0", 0,')
    ow_lines.append('   "Solid & Shade Pure Otherworld & Special Realm Scenes (5 Scenes)^Click any scene to enter:",')
    ow_lines.append('   "none", [],')
    ow_lines.append("   [")
    for dst_id, _, label in otherworld_specs:
        ow_lines.append(f'     ("lab_go_{dst_id}", [], {label!r}, [')
        ow_lines.append('       (set_jump_mission, "mt_lab_explore"),')
        ow_lines.append(f'       (jump_to_scene, "scn_{dst_id}"),')
        ow_lines.append("       (change_screen_mission),")
        ow_lines.append("     ]),")
    ow_lines.append('     ("lab_scn_back_cat6_0", [], "Back to Categories", [(jump_to_menu, "mnu_lab_scene_viewer")]),')
    ow_lines.append("   ]")
    ow_lines.append("  ),")
    ow_lines.append("]\n")
    (MS_DIR / "sns_otherworld_scenes.py").write_text("\n".join(ow_lines), encoding="utf-8")

    # Wire SNS_OTHERWORLD_MENUS into module_game_menus.py
    gm_path = MS_DIR / "module_game_menus.py"
    gm_txt = gm_path.read_text(encoding="utf-8", errors="ignore")
    if "from sns_otherworld_scenes import SNS_OTHERWORLD_MENUS" not in gm_txt:
        gm_txt = gm_txt.rstrip() + "\n\nfrom sns_otherworld_scenes import SNS_OTHERWORLD_MENUS\ngame_menus.extend(SNS_OTHERWORLD_MENUS)\n"
    gm_txt = gm_txt.replace(
        "1. Open Scene Viewer (91 Steampunk, Port & Exploration Scenes)",
        "1. Open Scene Viewer (96 Steampunk, Port & SnS Otherworld Scenes)",
    )
    gm_path.write_text(gm_txt, encoding="utf-8")

    # Wire Category 6 button into srml_showcase_scenes.py (mnu_lab_scene_viewer)
    srml_path = MS_DIR / "srml_showcase_scenes.py"
    srml_txt = srml_path.read_text(encoding="utf-8", errors="ignore")
    if "lab_scn_open_cat6" not in srml_txt:
        srml_txt = srml_txt.replace(
            '     ("lab_scn_back_hub", [], "Return to SnS Gothic Lab", [(jump_to_menu, "mnu_lab_hub")]),',
            '     ("lab_scn_open_cat6", [], "6. [Solid & Shade] Pure Otherworld & Special Realms (5)", [(jump_to_menu, "mnu_lab_scn_cat6_0")]),\n     ("lab_scn_back_hub", [], "Return to SnS Gothic Lab", [(jump_to_menu, "mnu_lab_hub")]),',
            1,
        )
        srml_txt = srml_txt.replace("(91 Scenes)", "(96 Scenes)")
        srml_path.write_text(srml_txt, encoding="utf-8")
    print("3. Generated sns_otherworld_scenes.py & added Category 6 (5 Pure Otherworld Scenes) to Lab Scene Viewer.")

    # =========================================================================
    # 4. Update World-Map Names in module_parties.py & languages/cns/parties.csv
    # =========================================================================
    mp_path = MS_DIR / "module_parties.py"
    mp_txt = mp_path.read_text(encoding="utf-8", errors="ignore")
    for pid, (en_name, _) in PARTY_RENAMES.items():
        mp_txt = re.sub(
            rf'(\(\s*"{pid}"\s*,\s*)"[^"]*"',
            rf'\1"{en_name}"',
            mp_txt,
            count=1,
        )
    mp_path.write_text(mp_txt, encoding="utf-8")

    pcsv_path = LAB / "languages/cns/parties.csv"
    if pcsv_path.exists():
        p_lines = pcsv_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        seen_p = set()
        new_p_lines = []
        for ln in p_lines:
            if "|" in ln:
                k = ln.split("|", 1)[0].strip()
                raw_pid = k[2:] if k.startswith("p_") else k
                if raw_pid in PARTY_RENAMES:
                    new_p_lines.append(f"p_{raw_pid}|{PARTY_RENAMES[raw_pid][1]}")
                    seen_p.add(raw_pid)
                    continue
            new_p_lines.append(ln)
        for pid, (_, cn_name) in PARTY_RENAMES.items():
            if pid not in seen_p:
                new_p_lines.append(f"p_{pid}|{cn_name}")
        pcsv_path.write_text("\n".join(new_p_lines) + "\n", encoding="utf-8")
    print(f"4. Updated {len(PARTY_RENAMES)} K6 stronghold world-map names in module_parties.py & languages/cns/parties.csv.")

    # =========================================================================
    # 5. Append Original Scene-Resident SnS NPCs to module_troops.py & troops.csv
    # =========================================================================
    itypes = load_item_types()
    orig_troops = parse_ms_orig_troops()

    mt_path = MS_DIR / "module_troops.py"
    mt_txt = mt_path.read_text(encoding="utf-8", errors="ignore")

    # Strip old scene NPC append block if re-running
    npc_begin = "  # === BEGIN SNS SCENE RESIDENT NPCS ==="
    npc_end = "  # === END SNS SCENE RESIDENT NPCS ==="
    if npc_begin in mt_txt and npc_end in mt_txt:
        mt_txt = re.sub(re.escape(npc_begin) + r".*?" + re.escape(npc_end) + r"\n?", "", mt_txt, flags=re.DOTALL)

    existing_tids = set(re.findall(r'^\s*\[\s*"([a-zA-Z0-9_]+)"', mt_txt, re.M))

    needed_orig_npcs = []
    for spawns in SCENE_NPC_SPAWNS.values():
        for otid, _ in spawns:
            if otid not in needed_orig_npcs:
                needed_orig_npcs.append(otid)

    # Map ms_orig_tid -> final lab_tid (use sns_<id> only if ID already exists as a different Native troop!)
    already_sns = {
        "trueapothecary", "euryale", "graeae", "greatartificer", "plaster",
        "robinghost", "knight_6_18", "knight_6_19", "knight_6_20",
        "jabberwock", "bandersnatch", "rustmonster",
    }
    orig_to_lab_tid = {}
    new_npc_lines = [f"{npc_begin}\n"]
    added_npcs = 0
    for otid in needed_orig_npcs:
        if otid in already_sns and otid in existing_tids:
            orig_to_lab_tid[otid] = otid
            continue
        lab_tid = f"sns_{otid}" if otid in existing_tids else otid
        orig_to_lab_tid[otid] = lab_tid
        if lab_tid not in existing_tids:
            t = orig_troops[otid]
            # Strip static scene field so Warband doesn't auto-place them in wrong scenes; our trigger spawns them cleanly!
            new_npc_lines.append(format_troop_tuple(t, itypes, override_id=lab_tid, override_scene="0"))
            existing_tids.add(lab_tid)
            added_npcs += 1
    new_npc_lines.append(f"{npc_end}\n")

    anchor_end = "  # === END SOLID AND SHADE SUPERNATURAL TROOP POOL ===\n"
    assert anchor_end in mt_txt, "Missing END SOLID AND SHADE SUPERNATURAL TROOP POOL marker"
    mt_txt = mt_txt.replace(anchor_end, anchor_end + "".join(new_npc_lines), 1)
    mt_path.write_text(mt_txt, encoding="utf-8")

    # Sync official Chinese names for newly added scene NPCs from Carpathian Solid & Shade
    csns_trp_map = {}
    for ln in (CSNS / "languages/cns/troops.csv").read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        if "|" in ln:
            k, v = ln.split("|", 1)
            csns_trp_map[k.strip()] = v.strip()

    lab_tcsv = LAB / "languages/cns/troops.csv"
    tcsv_lines = lab_tcsv.read_text(encoding="utf-8", errors="ignore").splitlines()
    existing_csv_keys = {ln.split("|", 1)[0].strip() for ln in tcsv_lines if "|" in ln}
    added_cn = 0
    for otid, lab_tid in orig_to_lab_tid.items():
        cn = csns_trp_map.get(f"trp_{otid}")
        if cn:
            for suf in ("", "_pl"):
                k = f"trp_{lab_tid}{suf}"
                if k not in existing_csv_keys:
                    tcsv_lines.append(f"{k}|{cn}")
                    existing_csv_keys.add(k)
                    added_cn += 1
    lab_tcsv.write_text("\n".join(tcsv_lines) + "\n", encoding="utf-8")
    print(f"5. Appended {added_npcs} original SnS scene-resident NPCs to module_troops.py & {added_cn} Chinese entries.")

    # =========================================================================
    # 6. Inject common_spawn_sns_scene_npcs trigger into module_mission_templates.py
    # =========================================================================
    mmt_path = MS_DIR / "module_mission_templates.py"
    mmt_txt = mmt_path.read_text(encoding="utf-8", errors="ignore")

    trig_begin = "# === BEGIN SNS SCENE NPC SPAWNER ==="
    trig_end = "# === END SNS SCENE NPC SPAWNER ==="
    if trig_begin in mmt_txt and trig_end in mmt_txt:
        mmt_txt = re.sub(re.escape(trig_begin) + r".*?" + re.escape(trig_end) + r"\n?", "", mmt_txt, flags=re.DOTALL)
    mmt_txt = mmt_txt.replace("      common_spawn_sns_scene_npcs,\n", "")

    # Build clean ti_after_mission_start trigger
    t_lines = [
        trig_begin,
        "common_spawn_sns_scene_npcs = (",
        "  ti_after_mission_start, 0, 0, [],",
        "  [",
        "    (store_current_scene, \":cur_scn\"),",
        "    (try_begin),",
    ]
    first = True
    for dst_scn, spawns in SCENE_NPC_SPAWNS.items():
        if not first:
            t_lines.append("    (else_try),")
        first = False
        t_lines.append(f'      (eq, ":cur_scn", "scn_{dst_scn}"),')
        for otid, ep in spawns:
            ltid = orig_to_lab_tid[otid]
            t_lines.append(f"      (entry_point_get_position, pos1, {ep}),")
            t_lines.append("      (set_spawn_position, pos1),")
            t_lines.append(f'      (spawn_agent, "trp_{ltid}"),')
            t_lines.append("      (agent_set_team, reg0, 0),")
    t_lines.append("    (try_end),")
    t_lines.append("  ])")
    t_lines.append(trig_end + "\n")
    trig_code = "\n".join(t_lines)

    anchor_mt = "mission_templates = ["
    assert anchor_mt in mmt_txt
    mmt_txt = mmt_txt.replace(anchor_mt, trig_code + "\n" + anchor_mt, 1)

    # Attach to town_default, town_center, visit_town_castle, village_center, castle_visit, lab_explore, ai_training
    attach_targets = ["town_default", "town_center", "visit_town_castle", "village_center", "castle_visit", "lab_explore", "ai_training"]
    attached = 0
    for mt_name in attach_targets:
        m = re.search(rf'\(\s*"{mt_name}"\s*,', mmt_txt)
        if not m:
            continue
        # Find the triggers list '[' right after the spawn records list '],'
        # In Warband mission_templates: (name, flags, type, desc, [spawn_records], [triggers])
        pos = m.end()
        # Walk to find the 1st '[' (spawn records), close it, then find the 2nd '[' (triggers)
        i_p = mmt_txt.find("[", pos)
        depth = 0
        while i_p < len(mmt_txt):
            ch = mmt_txt[i_p]
            if ch == "[": depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    break
            i_p += 1
        trig_list_open = mmt_txt.find("[", i_p + 1)
        if trig_list_open != -1:
            mmt_txt = mmt_txt[: trig_list_open + 1] + "\n      common_spawn_sns_scene_npcs,\n" + mmt_txt[trig_list_open + 1 :]
            attached += 1

    mmt_path.write_text(mmt_txt, encoding="utf-8")
    print(f"6. Injected common_spawn_sns_scene_npcs and attached to {attached} mission templates.")

    # =========================================================================
    # 7. Hook inject_sns_k6_scenes.py at the end of build_lab.sh
    # =========================================================================
    bl_path = LAB / "build_lab.sh"
    bl_txt = bl_path.read_text(encoding="utf-8", errors="ignore")
    if "inject_sns_k6_scenes.py" not in bl_txt:
        bl_txt = bl_txt.replace(
            'echo "=== Build & SCO transforms complete ==="',
            'echo "=== Deploying Solid & Shade K6 Strongholds & Otherworld Scenes (45 .sco) ==="\npython3 "$LAB_DIR/tools/inject_sns_k6_scenes.py"\necho "=== Build & SCO transforms complete ==="',
            1,
        )
        bl_path.write_text(bl_txt, encoding="utf-8")
    print("7. Hooked inject_sns_k6_scenes.py into build_lab.sh.")


if __name__ == "__main__":
    main()
