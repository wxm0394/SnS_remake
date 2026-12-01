from pathlib import Path
#!/usr/bin/env python3
"""
Western/Frontier gear curation for SnS_remake.

Parses 1866_for_Warband-master item_kinds1.txt, filters Western/Frontier
candidates, validates every mesh against the source BRF index, and writes
tools/western_frontier_candidates.json for review before packing.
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
SRC_DIR = os.path.join(GAME_DIR, "Modules", "1866_for_Warband-master")
OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "western_frontier_candidates.json")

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


# Western/Frontier keyword filter (item id, display name, mesh names)
KEYWORDS = [
    # Firearms
    "colt", "remington", "winchester", "henry", "sharps", "spencer",
    "revolver", "pistol", "rifle", "carbine", "shotgun", "musket",
    "derringer", "pepperbox", "buffalo_gun", "buffalo rifle",
    # Melee
    "bowie", "hunting_knife", "skin_knife", "skinning", "tomahawk",
    "machete", "saber", "sabre", "cavalry_sword", "cavalry sword",
    "axe_indian", "warclub", "war_club", "lance", "cavalry",
    # Clothing
    "cowboy", "duster", "sheriff", "marshal", "deputy", "gunslinger",
    "poncho", "bandana", "vest", "waistcoat", "buckskin", "hide_",
    "frontiersman", "prospector", "miner", "rancher", "wrangler",
    "saloon", "gambler", "card_sharp", "conestoga", "stagecoach",
    "train_robber", "bandit", "outlaw", "desperado",
    # Hats
    "hat_cowboy", "cowboy_hat", "sombrero", "stetson", "slouch",
    "hat_bowler", "hat_fedora", "hat_plains", "hat_indian",
    "headband", "feather", "warbonnet", "war_bonnet", "headdress",
    # Native American
    "indian", "native", "mapuche", "apache", "comanche", "sioux",
    "cherokee", "navajo", "tribal", "brave", "squaw", "chief_",
    "moccasin", "breechclout", "leggings", "warshirt", "war_shirt",
    "peace_pipe", "medicine", "totem", "dreamcatcher",
    # Horses & gear
    "mustang", "horse_", "appaloosa", "palomino", "paint_horse",
    "saddle", "cavalry_horse", "war_horse", "pony",
    # Ammo & accessories
    "ammo", "cartridge", "bullet", "powder", "holster", "bandolier",
    "gunbelt", "belt_",
]

# Exclusion patterns (trade goods, food, quest items, non-gear)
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
