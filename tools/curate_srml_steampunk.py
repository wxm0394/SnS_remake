from pathlib import Path
#!/usr/bin/env python3
"""
SRML Steampunk Gear Curation for SnS_remake.

Parses SRML 0.76 RTS NC1.7 item_kinds1.txt, filters steampunk/mechanical
candidates, validates every mesh against the source BRF index, and writes
tools/srml_steampunk_candidates.json for review before packing.
"""
import json
import os
import re
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_warband_sco as bws
from pack_acw_ports import scan_brf_file

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
SRC_DIR = os.path.join(GAME_DIR, "Modules", "SRML 0.76 RTS NC1.7")
OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "srml_steampunk_candidates.json")

# CommonRes + Lab existing mesh names (for items whose meshes come from Native)
COMMON_RES_DIR = os.path.join(GAME_DIR, "CommonRes")
LAB_RES_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake", "Resource")


def parse_item_kinds(path):
    lines = open(path, "r", encoding="utf-8", errors="replace").read().splitlines()
    out = {}
    for line in lines[2:]:
        s = line.strip()
        if not s.startswith("itm_"):
            continue
        p = s.split()
        iid = p[0]
        disp = p[1].replace("_", " ")
        nm = int(p[3])
        meshes = [(p[4 + 2 * k], int(p[4 + 2 * k + 1])) for k in range(nm)]
        pos = 4 + 2 * nm
        iflags = int(p[pos])
        out[iid] = {
            "disp": disp,
            "meshes": meshes,
            "iflags": iflags,
        }
    return out


def scan_all_brfs(res_dir):
    idx = {"texture": {}, "material": {}, "mesh": {}}
    for fn in sorted(os.listdir(res_dir)):
        if fn.lower().endswith(".brf"):
            try:
                sc = scan_brf_file(os.path.join(res_dir, fn), store_raw=False)
            except Exception:
                continue
            for sec in idx:
                for k in sc[sec]:
                    idx[sec].setdefault(k, fn)
    return idx


# Steampunk/Mechanical keyword filter (item id, display name, mesh names)
# Extracted from SRML_single_soldier_weapons_report.md and SRML_steampunk_mechanical_investigation_report.md
KEYWORDS = [
    # Firearms / Cannons / Gunpowder weapons
    "nu_pao",           # 逆向炮/火绳枪系列
    "dan_yan",          # 单发/单点燃烧武器
    "chong_pao",        # 触炮/火炮
    "chang_tong",       # 长管炮
    "ju_xiang",         # 巨型炮/巨型长炮
    "jing_long",        # 龙炮
    "tie_long",         # 铁龙
    "zhong_tie",        # 铜龙/铜质
    "chong_ji_bo",      # 冲锋枪
    "pao_bang_gu",      # 炮弹骨架
    "chuan_pao",        # 船炮
    "da_pao",           # 大炮/大炮石料
    "chu_mo",           # 触炮/触发式
    # Rockets / Burning equipment
    "ran_you",          # 燃烧/火箭
    "huo_jian",         # 火箭/火箭弹
    "huo_biao",         # 火箭标/信号弹
    "jian_dai",         # 火箭带/背带
    "meng_yan",         # 烟雾火球
    "wei_xing",         # 微型武器
    "huo_pao_dan",      # 火炮弹
    "jian_yu",          # 箭雨
    "nu_jian",          # 弩箭
    # Reverse/Mechanical crossbow systems
    "re_qi_qiu",        # 逆向气球/逆向炮弹
    "qi_qiu",           # 气球
    "jing_kong_re_qi",  # 逆向气球/气战
    "jing_kong_nu_pao", # 逆向炮/弩炮
    "zi_jia_nu_pao",    # 自制逆向炮弹
    "dan_ren_nu_pao",   # 单人版逆向炮弹
    # Flame projectors / Jets
    "pen_huo",          # 喷火/火焰喷射
    "jing_kong_pen_huo",# 火焰器/手持喷火
    "peng_huo_fu",      # 火焰辅助装置
    # Balloons / Flight devices
    "jing_kong_huo_ta", # 火塔
    "jing_kong_yan_ma", # 烟雾马/烟雾标记
    "jing_kong_yan_men",# 烟门系列
    # Mechanical armor / Shenji equipment
    "shen_ji",          # 神机装备/神秘机械
    "zhuang_bei",       # 装备
    "zhong_tie_chong",  # 铜龙装甲
    # Smoke / Effects
    "yan_wu",           # 烟雾
    "xue_ta",           # 血塔
    "xue_tu",           # 血土
]

# Exclusion patterns (trade goods, food, quest items, non-gear, siege/building props)
EXCLUDE = [
    "whiskey", "beer", "wine", "rum", "vodka", "tequila", "mescal",
    "gold_bar", "gold_nugget", "silver_bar", "money", "coins",
    "deer_hide", "buffalo_hide", "beaver", "wolf_pelt", "fox_pelt",
    "coyote_pelt", "bear_pelt", "rabbit", "cattle", "horse_meat",
    "raw_meat", "cooked_meat", "dried_meat", "jerky", "bacon",
    "corn", "wheat", "flour", "beans", "coffee", "sugar", "salt_",
    "tobacco", "cigarette", "fur_", "wool", "cotton", "leather_roll",
    "quest", "reward", "trophy", "banner", "flag_",
    "book", "letter", "map_", "newspaper", "poster", "wanted",
    "shovel", "pickaxe", "axe_common", "hammer", "saw_", "drill",
    "lantern", "candle", "lamp_oil", "kerosene", "matches",
    "canteen", "water_flask", "bedroll", "tent", "campfire",
    "fishing", "trap_", "rope", "chain", "nails", "tools",
    "wagon", "cart_", "barrel", "crate", "sack", "bag_flour",
    "clothes_rags", "beggar", "slave_", "prisoner",
    # Siege/building/architecture (not portable gear)
    "wall_", "gate_", "tower_", "keep_", "house_", "building_",
    "bridge_", "stairs_", "floor_", "roof_", "window_", "door_",
    "fence_", "palisade_", "siege_", "ladder_", "mantlet",
    # UI / non-gear
    "ui_", "icon_", "cursor_", "menu_", "banner_", "flag_",
    # Horses (not weapons/armor)
    "horse_", "warhorse", "charger", "courser", "palfrey", "sumpter",
    "mustang", "pony", "mule", "donkey",
]


def is_candidate(iid, info):
    hay = " ".join(
        [iid[4:], info["disp"].lower()]
        + [m[0].lower() for m in info["meshes"]]
    )
    if any(x in hay for x in EXCLUDE):
        return False
    return any(k in hay for k in KEYWORDS)


def main():
    itms = parse_item_kinds(os.path.join(SRC_DIR, "item_kinds1.txt"))
    print(f"Parsed {len(itms)} items")

    src_idx = scan_all_brfs(os.path.join(SRC_DIR, "Resource"))
    print(f"Source BRF index: {len(src_idx['texture'])} textures, "
          f"{len(src_idx['material'])} materials, {len(src_idx['mesh'])} meshes")

    common_meshes = set()
    for fn in sorted(os.listdir(COMMON_RES_DIR)):
        if fn.lower().endswith(".brf"):
            try:
                sc = scan_brf_file(os.path.join(COMMON_RES_DIR, fn), store_raw=False)
            except Exception:
                continue
            common_meshes.update(sc["mesh"].keys())
    lab_meshes = set()
    for fn in sorted(os.listdir(LAB_RES_DIR)):
        if fn.lower().endswith(".brf"):
            try:
                sc = scan_brf_file(os.path.join(LAB_RES_DIR, fn), store_raw=False)
            except Exception:
                continue
            lab_meshes.update(sc["mesh"].keys())

    candidates = []
    missing_report = []
    for iid, info in itms.items():
        if not is_candidate(iid, info):
            continue
        missing = []
        for mname, _ in info["meshes"]:
            if mname == "dummy_mesh":
                continue
            if mname not in src_idx["mesh"] and mname not in common_meshes and mname not in lab_meshes:
                missing.append(mname)
        entry = {
            "itm": iid,
            "disp": info["disp"],
            "iflags": info["iflags"],
            "itype": info["iflags"] & 0xFF,
            "meshes": [m for m, _ in info["meshes"]],
            "all_meshes_present": not missing,
        }
        if missing:
            entry["missing_meshes"] = missing
            missing_report.append(entry)
        candidates.append(entry)

    valid = [c for c in candidates if c["all_meshes_present"]]
    print(f"Candidates: {len(candidates)}")
    print(f"  All meshes present: {len(valid)}")
    print(f"  Missing meshes:     {len(missing_report)}")

    # Breakdown by type
    by_type = {}
    for c in valid:
        by_type.setdefault(c["itype"], []).append(c["itm"])
    print("\nValid candidates by itp_type:")
    for t in sorted(by_type):
        print(f"  type {t:2d}: {len(by_type[t])} items")

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump({
            "valid": valid,
            "missing": missing_report,
        }, f, indent=2, ensure_ascii=False)
    print(f"\nWrote {OUT_JSON}")


if __name__ == "__main__":
    main()