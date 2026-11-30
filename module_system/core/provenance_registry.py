# -*- coding: utf-8 -*-
"""
SnS_remake Worldbuilding Era & Technology Provenance Registry (1888–1912)
=========================================================================
Assigns and audits the 6 mandatory historical/technological provenance attributes
for equipment, props, troops, and organizations across the SnS universe:

  - Origin Era:
      * "A" (15th–16th Century Historical Heritage Layer: Alchemy, Witch Trials,
             Dracula, Cold Weapons, Heavy Plate, Early Medicine, Inquisition, Occult Tradition;
             permitted in Layer B as historical heritage, relics, or traditional orders)
      * "B" (1888–1912 Main Stage Layer: Gaslight, Gothic, Industrialization,
             Edgar Allan Poe Universe, Revolvers, Double-Barrel Shotguns, Magnums,
             Chemical Agents, Formaldehyde, Sulfuric Acid, Photography, Electro-Medical Gear)
      * "C" (Legacy Medieval Calradian baseline elements scheduled for progressive replacement)
  - Current Era: "1888-1912"
  - Provenance: "历史遗留" | "当代制造" | "神秘来源" | "卡拉迪亚遗留(待替换)"
  - Technology Tier: "冷兵器" | "工业机械" | "化学" | "电气" | "秘术器物"
  - Worldbuilding Role: "古老传统" | "军用" | "医疗" | "调查" | "禁忌仪式" | "民生贸易"
  - Faction: "K1_Inquisition" | "K2_WhiteGuard" | "K3_Western" | "K4_Whalers" | "K5_Academy" | "K6_Veil" | "Neutral"
"""

import json
import pathlib

CURRENT_ERA = "1888-1912"

# Explicit Faction & Equipment Series Provenance Rules
FACTION_PROVENANCE_RULES = {
    "K1_Inquisition": {
        "name": "K1 所罗门圣银审判庭 (Solomon Inquisition)",
        "default_origin_era": "A",
        "current_era": CURRENT_ERA,
        "provenance": "历史遗留",
        "technology_tier": "化学",
        "worldbuilding_role": "古老传统",
    },
    "K2_WhiteGuard": {
        "name": "K2 沙皇白卫军 (Tsar White-Guard)",
        "default_origin_era": "B",
        "current_era": CURRENT_ERA,
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "军用",
    },
    "K3_Western": {
        "name": "K3 西部发条牛仔帮 (Clockwork Frontier)",
        "default_origin_era": "B",
        "current_era": CURRENT_ERA,
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "军用",
    },
    "K4_Whalers": {
        "name": "K4 印斯茅斯捕鲸工会 (Innsmouth Whaler Guild)",
        "default_origin_era": "B",
        "current_era": CURRENT_ERA,
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "军用",
    },
    "K5_Academy": {
        "name": "K5 密斯卡托尼克学院联邦 (Miskatonic & Arkham Academy)",
        "default_origin_era": "B",
        "current_era": CURRENT_ERA,
        "provenance": "当代制造",
        "technology_tier": "电气",
        "worldbuilding_role": "调查",
    },
    "K6_Veil": {
        "name": "K6 冥府死灵军团 (Underworld Veil & Necropolis)",
        "default_origin_era": "A",
        "current_era": CURRENT_ERA,
        "provenance": "神秘来源",
        "technology_tier": "秘术器物",
        "worldbuilding_role": "禁忌仪式",
    },
}

# Prefix & Keyword Rules for Automatic Item Provenance Classification
ERA_B_PREFIXES_AND_KEYWORDS = (
    "k2_", "k3_", "k4_", "k5_", "vaeg_", "kherg_", "swad_sleuth", "swad_fusilier",
    "inns_", "bw_", "ve_", "acw_", "wsc_", "srml_", "pistol", "revolver", "rifle",
    "musket", "shotgun", "magnum", "carbine", "gatling", "gelin", "harpoon", "gasmask",
    "gas_mask", "formaldehyde", "sulfuric", "chloroform", "camera", "halide", "tesla",
    "galvanic", "electro", "diesel", "steam", "clockwork", "phosphorus", "flamer",
    "syringe", "scalpel", "doctor", "sleuth", "constable", "warden", "inspector",
    "colt", "winchester", "mosin", "nagant", "mauser", "derringer", "dynamite", "grenade",
)

ERA_A_PREFIXES_AND_KEYWORDS = (
    "k1_", "dac_", "gothic_", "necro", "ghostwood", "silver", "quicksilver", "blood",
    "terror", "plague", "death", "demon", "vampire", "werewolf", "witch", "inquisit",
    "alchem", "relic", "tome", "book_", "shroud", "skull", "bone", "spirit", "chalice",
    "crucifix", "Stake", "bowie", "zweihander", "sallet", "bascinet", "plate", "rapier",
    "halberd", "crossbow", "arbalest", "Executioner", "puritan", "herrerian", "bamberg",
)


def classify_item_provenance(item_id: str, item_name: str = "") -> dict:
    lid = item_id.lower()
    lname = item_name.lower()
    combined = f"{lid} {lname}"

    # Determine Faction
    faction = "Neutral"
    if any(k in lid for k in ("k1_", "inq_", "herrerian", "bamberg", "lasalle", "itras", "gothic_hv")):
        faction = "K1_Inquisition"
    elif any(k in lid for k in ("k2_", "vaeg_")):
        faction = "K2_WhiteGuard"
    elif any(k in lid for k in ("k3_", "kherg_", "west_", "comanche")):
        faction = "K3_Western"
    elif any(k in lid for k in ("k4_", "wh_", "inns_", "harpoon", "whale")):
        faction = "K4_Whalers"
    elif any(k in lid for k in ("k5_", "arkham", "swad_sleuth", "swad_fusilier", "tesla", "galvanic", "entenaii")):
        faction = "K5_Academy"
    elif any(k in lid for k in ("necro", "death", "undead", "demon", "ghostwood", "abom", "lich")):
        faction = "K6_Veil"

    # Determine Era, Provenance, Tech Tier & Role
    if any(k in combined for k in ERA_B_PREFIXES_AND_KEYWORDS):
        origin_era = "B"
        provenance = "当代制造"
        if any(k in combined for k in ("tesla", "galvanic", "electro", "arc", "powerfist", "lightning")):
            tech_tier = "电气"
            role = "调查" if faction == "K5_Academy" else "军用"
        elif any(k in combined for k in ("gas", "acid", "formal", "phosphorus", "plague", "doctor", "apothecary", "chem", "chloroform")):
            tech_tier = "化学"
            role = "医疗" if "doctor" in combined or "med" in combined else "军用"
        elif any(k in combined for k in ("camera", "halide", "goggles", "sleuth", "magnifying")):
            tech_tier = "工业机械"
            role = "调查"
        else:
            tech_tier = "工业机械"
            role = "军用"
    elif any(k in combined for k in ERA_A_PREFIXES_AND_KEYWORDS):
        origin_era = "A"
        if faction == "K6_Veil" or any(k in combined for k in ("necro", "ghostwood", "demon", "spirit", "lich", "curse")):
            provenance = "神秘来源"
            tech_tier = "秘术器物"
            role = "禁忌仪式"
        else:
            provenance = "历史遗留"
            tech_tier = "化学" if "alchem" in combined or "quicksilver" in combined else "冷兵器"
            role = "古老传统"
    else:
        origin_era = "C"
        provenance = "卡拉迪亚遗留(待替换)"
        tech_tier = "冷兵器"
        role = "古老传统"

    return {
        "id": item_id,
        "name": item_name,
        "origin_era": origin_era,
        "current_era": CURRENT_ERA,
        "provenance": provenance,
        "technology_tier": tech_tier,
        "worldbuilding_role": role,
        "faction": faction,
    }


def audit_all_items_and_troops(items, troops, export_path: pathlib.Path = None) -> dict:
    era_counts = {"A": 0, "B": 0, "C": 0}
    tech_counts = {}
    sample_registry = {}

    for itm in items:
        iid = itm[0]
        iname = itm[1] if len(itm) > 1 else iid
        meta = classify_item_provenance(iid, iname)
        era_counts[meta["origin_era"]] += 1
        t = meta["technology_tier"]
        tech_counts[t] = tech_counts.get(t, 0) + 1
        if meta["origin_era"] in ("A", "B") and len(sample_registry) < 250:
            sample_registry[f"itm_{iid}"] = meta

    summary = {
        "current_era": CURRENT_ERA,
        "total_items_audited": len(items),
        "total_troops_audited": len(troops),
        "item_era_breakdown": {
            "Era_A_15th_16th_Heritage_Alchemy_Inquisition": era_counts["A"],
            "Era_B_1888_1912_Gaslight_Industrial_Poe": era_counts["B"],
            "Era_C_Calradia_Legacy_Pending_Replacement": era_counts["C"],
        },
        "technology_tier_breakdown": tech_counts,
        "factions": FACTION_PROVENANCE_RULES,
        "registered_item_samples": sample_registry,
    }

    if export_path is not None:
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return summary
