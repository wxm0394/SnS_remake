#!/usr/bin/env python3
"""
Import ALL remaining SolidAndShadeWB non-NPC (non-hero) combat units into SnS_Gothic_Lab,
wire slave_girl -> follower_woman (alongside existing farmer -> butcher -> watchman),
and synchronize the Troop Tree Viewer (prsnt_faction_troop_tree + script_prsnt_culture_troop_tree)
so EVERY non-NPC combat unit in Solid & Shade is inspectable in-game.

Strict Guarantees:
  - ZERO modifications to K1-K5 human kingdoms.
  - Append-only troop additions (zero shift of existing troop indices).
  - Pure non-combat civilians/shopkeepers/family/walkers are excluded.
"""
import pathlib
import re
import sys

LAB = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab")
MS_DIR = LAB / "module_system"
MS_ORIG = pathlib.Path("/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e/scratch/ms_orig")
CSNS = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/Carpathian Solid & Shade")

sys.path.insert(0, str(LAB / "tools"))
from overhaul_undead_k6 import format_troop_tuple, load_item_types, parse_ms_orig_troops

# All remaining non-hero SnS combat units not yet in Lab
NEW_COMBAT_TROOPS = [
    "slave_girl",
    "erinys",
    "alchemist",
    "infected1",
    "infected2",
    "nemesis1g",
    "nemesis1e",
    "nemesis2g",
    "nemesis2e",
    "nemesis3g",
    "nemesis3e",
    "hades",
    "kraken",
    "willcrimson",
    "sheriff2",
    "sheriff3",
    "jackfrost",
    "jackfrost2",
    "olredder",
    "pothinus",
    "poppetmaster1",
    "poppetmaster2",
    "poppetmaster3",
    "poppetmaster4",
    "poppetmaster5",
    "poppetmaster6",
]

# Disambiguated Chinese labels so multi-form bosses/nemeses are immediately distinguishable
CN_OVERRIDES = {
    "nemesis1g": "涅墨西斯 (正义一阶)",
    "nemesis1e": "涅墨西斯 (邪恶一阶)",
    "nemesis2g": "涅墨西斯 (正义二阶)",
    "nemesis2e": "涅墨西斯 (邪恶二阶)",
    "nemesis3g": "涅墨西斯 (正义三阶)",
    "nemesis3e": "涅墨西斯 (邪恶三阶)",
    "sheriff1": "虚无治安官 (一形态)",
    "sheriff2": "虚无治安官 (猎枪形态)",
    "sheriff3": "虚无治安官 (镰刀形态)",
    "jackfrost": "冰霜杰克 (隐身形态)",
    "jackfrost2": "冰霜杰克 (显形形态)",
    "poppetmaster1": "人偶师安德烈 (一阶)",
    "poppetmaster2": "人偶师安德烈 (二阶)",
    "poppetmaster3": "人偶师安德烈 (三阶)",
    "poppetmaster4": "人偶师安德烈 (四阶)",
    "poppetmaster5": "人偶师安德烈 (五阶)",
    "poppetmaster6": "人偶师安德烈 (六阶)",
    "slave_girl": "奴隶女孩",
    "erinys": "复仇女神",
    "alchemist": "炼金术士",
    "infected1": "受感染的男人",
    "infected2": "受感染的女人",
    "hades": "冥王哈迪斯",
    "kraken": "海怪克拉肯",
    "willcrimson": "猩红威尔",
    "olredder": "奥莱德",
    "pothinus": "阉人波提纽斯",
}

# Gallery pages for Troop Tree Viewer (culture codes 111..118, max 20 units per page = 5x4 grid)
GALLERY_PAGES = [
    (
        111,
        "SnS 黑魔法教团首领与独立魔偶 (17)",
        [
            "acolyteleader", "necromancerleader", "fleshburnerleader", "plaguedoctorleader", "bloodpreserverleader",
            "hellraiserleader", "shadowlordleader", "artificerleader", "scavengerleader", "patchwork",
            "filth", "hellworm", "keres", "irongolem", "irongolembleak",
            "goldgolem", "sludgeengine",
        ],
    ),
    (
        112,
        "SnS 人类猎魔精英、感染者与宿敌 (17)",
        [
            "slayer", "alchemist", "erinys", "terracottawarrior", "assassin",
            "hawker", "hawk", "fistofthegods", "infected1", "infected2",
            "plaguerats", "nemesis1g", "nemesis1e", "nemesis2g", "nemesis2e",
            "nemesis3g", "nemesis3e",
        ],
    ),
    (
        113,
        "SnS 超自然野怪、付丧神与世界Boss (19)",
        [
            "vampire", "werewolf", "styxpirate", "respite", "nepenthe",
            "woodnymph", "slime", "demilich", "grue", "tsukumogamia",
            "tsukumogamib", "tsukumogamic", "tsukumogami", "hades", "kraken",
            "deadantihero", "akhadthell", "necro_castle_guard", "necro_prison_guard",
        ],
    ),
    (
        114,
        "SnS 支线强敌：厄舍林与物物交易镇 (20)",
        [
            "robin", "robinghost", "will", "willcrimson", "marian",
            "john", "tuck", "alan", "much", "circe",
            "sheriff1", "sheriff2", "sheriff3", "drdealgood", "barterer",
            "plaster", "dolomite", "horsekiller", "max", "enmity",
        ],
    ),
    (
        115,
        "SnS 异界传奇强敌与神话实体 (16)",
        [
            "greatartificer", "trueapothecary", "charon", "nikola", "imhotep",
            "poseidon", "euryale", "graeae", "mephistopheles", "gravemaster",
            "moontooth", "galatea", "jackfrost", "jackfrost2", "olredder",
            "pothinus",
        ],
    ),
    (
        116,
        "SnS 妖精领域梦魇军团 (20)",
        [
            "theking", "thequeen", "thebutcher", "thebaker", "thecandlestickmaker",
            "thepiper", "thehuntsman", "thefarmer", "threeblindmice", "thyself",
            "hansel", "gretel", "jabberwock", "bandersnatch", "truth",
            "lies", "tweedledum", "tweedledee", "rustmonster", "mamad",
        ],
    ),
    (
        117,
        "SnS 废弃彩蛋：人偶师安德烈 6 阶 (6)",
        [
            "poppetmaster1", "poppetmaster2", "poppetmaster3",
            "poppetmaster4", "poppetmaster5", "poppetmaster6",
        ],
    ),
    (
        118,
        "中立：卡拉迪亚原版各地区强盗 (10)",
        [
            "looter", "bandit", "brigand", "mountain_bandit", "forest_bandit",
            "sea_raider", "steppe_bandit", "taiga_bandit", "desert_bandit", "black_khergit_horseman",
        ],
    ),
]


def main():
    # =========================================================================
    # 1. Append all 26 remaining SnS non-hero combat units to module_troops.py
    # =========================================================================
    itypes = load_item_types()
    orig_troops = parse_ms_orig_troops()

    mt_path = MS_DIR / "module_troops.py"
    mt_txt = mt_path.read_text(encoding="utf-8", errors="ignore")

    c_begin = "  # === BEGIN SNS REMAINING COMBAT UNITS ==="
    c_end = "  # === END SNS REMAINING COMBAT UNITS ==="
    if c_begin in mt_txt and c_end in mt_txt:
        mt_txt = re.sub(re.escape(c_begin) + r".*?" + re.escape(c_end) + r"\n?", "", mt_txt, flags=re.DOTALL)

    existing_tids = set(re.findall(r'^\s*\[\s*"([a-zA-Z0-9_]+)"', mt_txt, re.M))

    new_lines = [f"{c_begin}\n"]
    added = 0
    for tid in NEW_COMBAT_TROOPS:
        if tid in existing_tids:
            continue
        t = orig_troops[tid]
        new_lines.append(format_troop_tuple(t, itypes, override_id=tid, override_scene="0"))
        existing_tids.add(tid)
        added += 1
    new_lines.append(f"{c_end}\n")

    anchor = "  # === END SNS SCENE RESIDENT NPCS ===\n"
    assert anchor in mt_txt, "Missing END SNS SCENE RESIDENT NPCS marker"
    mt_txt = mt_txt.replace(anchor, anchor + "".join(new_lines), 1)

    # Wire slave_girl -> follower_woman right next to peasant_woman -> follower_woman
    if 'upgrade(troops,"slave_girl","follower_woman")' not in mt_txt:
        pw_upg = 'upgrade(troops,"peasant_woman","follower_woman")'
        assert pw_upg in mt_txt, "Missing peasant_woman upgrade line"
        mt_txt = mt_txt.replace(
            pw_upg,
            pw_upg + '\nupgrade(troops,"slave_girl","follower_woman")',
            1,
        )

    mt_path.write_text(mt_txt, encoding="utf-8")
    print(f"1. Appended {added} SnS non-hero combat units to module_troops.py & wired slave_girl -> follower_woman.")

    # =========================================================================
    # 2. Update languages/cns/troops.csv (sync + disambiguate multi-form units)
    # =========================================================================
    csns_cn = {}
    for ln in (CSNS / "languages/cns/troops.csv").read_text(encoding="utf-8-sig", errors="ignore").splitlines():
        if "|" in ln:
            k, v = ln.split("|", 1)
            csns_cn[k.strip()] = v.strip()

    lab_tcsv = LAB / "languages/cns/troops.csv"
    tcsv_lines = lab_tcsv.read_text(encoding="utf-8", errors="ignore").splitlines()
    tcsv_map = {}
    tcsv_order = []
    for ln in tcsv_lines:
        if "|" in ln:
            k, v = ln.split("|", 1)
            k = k.strip()
            if k not in tcsv_map:
                tcsv_order.append(k)
            tcsv_map[k] = v.strip()

    cn_updated = 0
    for tid in list(NEW_COMBAT_TROOPS) + ["sheriff1"]:
        cn_val = CN_OVERRIDES.get(tid) or csns_cn.get(f"trp_{tid}")
        if not cn_val:
            continue
        for suf in ("", "_pl"):
            k = f"trp_{tid}{suf}"
            if tcsv_map.get(k) != cn_val:
                if k not in tcsv_map:
                    tcsv_order.append(k)
                tcsv_map[k] = cn_val
                cn_updated += 1

    lab_tcsv.write_text("\n".join(f"{k}|{tcsv_map[k]}" for k in tcsv_order) + "\n", encoding="utf-8")
    print(f"2. Updated {cn_updated} Chinese troop names in languages/cns/troops.csv.")

    # =========================================================================
    # 3. Synchronize Troop Tree Viewer in module_presentations.py
    # =========================================================================
    mp_path = MS_DIR / "module_presentations.py"
    mp_txt = mp_path.read_text(encoding="utf-8", errors="ignore")

    # Replace the extra dropdown items block cleanly
    old_block_pat = re.compile(
        r'        \(overlay_add_item, "\$g_presentation_obj_1", "@神秘力量：恶魔/暗影/魔偶三系"\),.*?'
        r'        \(store_add, reg12, ":num_king", \d+\),',
        re.DOTALL,
    )
    assert old_block_pat.search(mp_txt), "Could not locate troop tree dropdown block in module_presentations.py"

    dropdown_lines = [
        '        (overlay_add_item, "$g_presentation_obj_1", "@神秘力量：恶魔/暗影/魔偶三系"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：普通丧尸"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：火焚丧尸"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：腐烂丧尸"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：防腐丧尸"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：恶魔与毁灭者"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：暗影造物"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：魔偶与血肉机"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@中立：雇佣平民、屠夫与民兵"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@中立：难民、奴隶女孩与女剑士"),',
        '        (overlay_add_item, "$g_presentation_obj_1", "@中立：赏金猎人与猎奴团"),',
    ]
    for _, label, _ in GALLERY_PAGES:
        dropdown_lines.append(f'        (overlay_add_item, "$g_presentation_obj_1", "@{label}"),')
    total_extra = 11 + len(GALLERY_PAGES)
    dropdown_lines.append('        (store_sub, ":num_king", ":hi_faction", ":lo_faction"),')
    dropdown_lines.append(f'        (store_add, reg12, ":num_king", {total_extra}),')

    mp_txt = old_block_pat.sub("\n".join(dropdown_lines), mp_txt, count=1)
    mp_path.write_text(mp_txt, encoding="utf-8")
    print(f"3. Updated prsnt_faction_troop_tree dropdown ({total_extra} extra pages, including {len(GALLERY_PAGES)} SnS combat unit galleries).")

    # =========================================================================
    # 4. Update script_prsnt_culture_troop_tree + add script_prsnt_sns_unit_gallery
    # =========================================================================
    ms_path = MS_DIR / "module_scripts.py"
    ms_txt = ms_path.read_text(encoding="utf-8", errors="ignore")

    # 4a. Update culture 109 (Female tree) to include all 3 roots: refugee, peasant_woman, slave_girl
    old_109 = (
        '  (else_try),\n'
        '    (eq, ":culture", 109),\n'
        '    (assign, ":root_count", 1),\n'
        '    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_refugee"),'
    )
    new_109 = (
        '  (else_try),\n'
        '    (eq, ":culture", 109),\n'
        '    (assign, ":root_count", 3),\n'
        '    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_refugee"),\n'
        '    (troop_set_slot, "trp_temp_array_a", 2, 2), (troop_set_slot, "trp_temp_array_b", 2, "trp_peasant_woman"),\n'
        '    (troop_set_slot, "trp_temp_array_a", 3, 3), (troop_set_slot, "trp_temp_array_b", 3, "trp_slave_girl"),'
    )
    if new_109 not in ms_txt:
        assert old_109 in ms_txt, "Could not find culture 109 block in module_scripts.py"
        ms_txt = ms_txt.replace(old_109, new_109, 1)

    # 4b. Wrap normal tree logic so culture >= 111 dispatches to script_prsnt_sns_unit_gallery
    gal_dispatch_begin = "  # === BEGIN SNS GALLERY DISPATCH ==="
    gal_dispatch_end = "  # === END SNS GALLERY DISPATCH ==="
    if gal_dispatch_begin not in ms_txt:
        target_start = "  #try-else block here to get 'troop-no' (or above) for non-kingdom trees\n"
        target_end = '  (troop_set_slot, "trp_temp_array_c", 100, ":num"),  ]),'
        assert target_start in ms_txt and target_end in ms_txt, "Missing tree start/end anchors in module_scripts.py"
        ms_txt = ms_txt.replace(
            target_start,
            f"{gal_dispatch_begin}\n"
            '  (try_begin),\n'
            '    (ge, ":culture", 111),\n'
            '    (call_script, "script_prsnt_sns_unit_gallery", ":culture"),\n'
            '  (else_try),\n'
            f"{gal_dispatch_end}\n"
            + target_start,
            1,
        )
        ms_txt = ms_txt.replace(
            target_end,
            '  (troop_set_slot, "trp_temp_array_c", 100, ":num"),\n  (try_end),\n  ]),',
            1,
        )

    # 4c. Generate / replace script_prsnt_sns_unit_gallery right before prsnt_lines_to
    gal_script_begin = "# === BEGIN SNS UNIT GALLERY SCRIPT ==="
    gal_script_end = "# === END SNS UNIT GALLERY SCRIPT ==="
    if gal_script_begin in ms_txt and gal_script_end in ms_txt:
        ms_txt = re.sub(
            re.escape(gal_script_begin) + r".*?" + re.escape(gal_script_end) + r"\n?",
            "",
            ms_txt,
            flags=re.DOTALL,
        )

    # Verify every troop referenced in GALLERY_PAGES actually exists in module_troops.py
    all_trp_in_mt = set(re.findall(r'^\s*\[\s*"([a-zA-Z0-9_]+)"', mt_txt, re.M))
    g_lines = [
        gal_script_begin,
        '("prsnt_sns_unit_gallery",',
        ' [(store_script_param_1, ":culture"),',
        '  (assign, ":num", 100),',
        '  (try_begin),',
    ]
    first_page = True
    total_gallery_units = 0
    for code, label, tids in GALLERY_PAGES:
        assert len(tids) <= 20, f"Gallery page {code} has {len(tids)} > 20 units!"
        if not first_page:
            g_lines.append("  (else_try),")
        first_page = False
        g_lines.append(f'    (eq, ":culture", {code}), # {label}')
        for idx, tid in enumerate(tids):
            assert tid in all_trp_in_mt, f"Gallery troop trp_{tid} missing from module_troops.py!"
            col = idx % 5
            row = idx // 5
            px = 100 + col * 190
            py = 455 - row * 130
            g_lines.append('    (val_add, ":num", 1),')
            g_lines.append(f'    (call_script, "script_prsnt_upgrade_tree_troop_and_name", "trp_{tid}", {px}, {py}),')
            g_lines.append('    (troop_set_slot, "trp_temp_array_c", ":num", reg1),')
            g_lines.append(f'    (troop_set_slot, "trp_temp_array_b", ":num", "trp_{tid}"),')
            total_gallery_units += 1
    g_lines.append("  (try_end),")
    g_lines.append('  (troop_set_slot, "trp_temp_array_c", 100, ":num"),')
    g_lines.append(" ]),")
    g_lines.append(gal_script_end + "\n")

    anchor_script = '("prsnt_lines_to",'
    assert anchor_script in ms_txt, "Missing prsnt_lines_to anchor"
    ms_txt = ms_txt.replace(anchor_script, "\n".join(g_lines) + "\n" + anchor_script, 1)
    ms_path.write_text(ms_txt, encoding="utf-8")
    print(
        f"4. Updated culture 109 (added slave_girl & peasant_woman roots) and generated "
        f"script_prsnt_sns_unit_gallery ({total_gallery_units} units across {len(GALLERY_PAGES)} pages)."
    )


if __name__ == "__main__":
    main()
