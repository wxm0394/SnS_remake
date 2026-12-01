# -*- coding: utf-8 -*-
"""
SnS_remake Standalone Heuristic Provenance Audit Tool (Advisory Only)
=====================================================================
NOTE: This is an OPTIONAL, standalone heuristic analysis script for manual
worldbuilding review. It is NOT a build validation gate and does NOT block
compilation or CI. Because historical/steampunk mod item names overlap heavily,
prefix/keyword heuristics inevitably produce false positives and unresolved
entries; all outputs are strictly for human reference.

Run manually when needed:
    python3 module_system/core/provenance_registry.py
"""

import json
import pathlib
import subprocess
from typing import Dict, List, Optional, Tuple

CURRENT_ERA = "1888-1912"

WORLDBUILDING_CONFIDENCE_EXPLICIT = "EXPLICIT"
WORLDBUILDING_CONFIDENCE_INFERRED = "INFERRED"
WORLDBUILDING_CONFIDENCE_UNRESOLVED = "UNRESOLVED"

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

# ==============================================================================
# LAYER 1: EXPLICIT REGISTRY (Highest Priority -> worldbuilding_confidence = EXPLICIT)
# ==============================================================================
EXPLICIT_ITEM_REGISTRY: Dict[str, dict] = {
    # Plague & Apothecary Heritage Items (Explicitly Era A 15th-16th Century Heritage, NOT Era B)
    "plaguedoctor": {
        "origin_era": "A",
        "provenance": "历史遗留",
        "technology_tier": "化学",
        "worldbuilding_role": "医疗",
        "faction": "K1_Inquisition",
    },
    "plaguedoctormask": {
        "origin_era": "A",
        "provenance": "历史遗留",
        "technology_tier": "化学",
        "worldbuilding_role": "医疗",
        "faction": "K1_Inquisition",
    },
    "plaguewraps": {
        "origin_era": "A",
        "provenance": "历史遗留",
        "technology_tier": "冷兵器",
        "worldbuilding_role": "医疗",
        "faction": "K1_Inquisition",
    },
    "k1_inq_gilded_steam_juggernaut": {
        "origin_era": "B",
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "军用",
        "faction": "K1_Inquisition",
    },
    "k1_inq_gilded_conq_mask_helm": {
        "origin_era": "A",
        "provenance": "历史遗留",
        "technology_tier": "工业机械",
        "worldbuilding_role": "军用",
        "faction": "K1_Inquisition",
    },
    "k1_inq_goggle_visor_helm": {
        "origin_era": "B",
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "军用",
        "faction": "K1_Inquisition",
    },
    "book_plaguedoctor": {
        "origin_era": "A",
        "provenance": "历史遗留",
        "technology_tier": "秘术器物",
        "worldbuilding_role": "医疗",
        "faction": "K1_Inquisition",
    },
    "book_plague": {
        "origin_era": "A",
        "provenance": "神秘来源",
        "technology_tier": "秘术器物",
        "worldbuilding_role": "禁忌仪式",
        "faction": "K6_Veil",
    },
    "book_blackplague": {
        "origin_era": "A",
        "provenance": "神秘来源",
        "technology_tier": "秘术器物",
        "worldbuilding_role": "禁忌仪式",
        "faction": "K6_Veil",
    },
    "deathmask": {
        "origin_era": "A",
        "provenance": "神秘来源",
        "technology_tier": "秘术器物",
        "worldbuilding_role": "禁忌仪式",
        "faction": "K6_Veil",
    },
    # Explicit Era B Chemical / Gaslight Medical & Industrial Items
    "formaldehyde": {
        "origin_era": "B",
        "provenance": "当代制造",
        "technology_tier": "化学",
        "worldbuilding_role": "医疗",
        "faction": "K5_Academy",
    },
    "sulfuric_acid": {
        "origin_era": "B",
        "provenance": "当代制造",
        "technology_tier": "化学",
        "worldbuilding_role": "调查",
        "faction": "K5_Academy",
    },
    "camera": {
        "origin_era": "B",
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "调查",
        "faction": "K5_Academy",
    },
    "bicycle": {
        "origin_era": "B",
        "provenance": "当代制造",
        "technology_tier": "工业机械",
        "worldbuilding_role": "民生贸易",
        "faction": "Neutral",
    },
}

EXPLICIT_TROOP_REGISTRY: Dict[str, dict] = {
    # Mainline Kingdom Troops Overhauled to 1888-1912 Gaslight / Industrial / Gothic Setting
    "swadian_recruit": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "冷兵器", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "swadian_militia": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "化学", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "swadian_footman": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "冷兵器", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "swadian_infantry": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "冷兵器", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "swadian_sergeant": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "冷兵器", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "swadian_skirmisher": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K1_Inquisition"},
    "swadian_crossbowman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K1_Inquisition"},
    "swadian_sharpshooter": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K1_Inquisition"},
    "swadian_man_at_arms": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "冷兵器", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "swadian_knight": {"origin_era": "A", "provenance": "历史遗留", "technology_tier": "冷兵器", "worldbuilding_role": "古老传统", "faction": "K1_Inquisition"},
    "vaegir_recruit": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_footman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_veteran": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_infantry": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_guard": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_skirmisher": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_archer": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_marksman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_horseman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "vaegir_knight": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K2_WhiteGuard"},
    "khergit_tribesman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "khergit_skirmisher": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "khergit_horseman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "khergit_lancer": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "khergit_horse_archer": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "khergit_veteran_horse_archer": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "comanche_ghost_raider": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K3_Western"},
    "nord_recruit": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_footman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_trained_footman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_warrior": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_veteran": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_champion": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_huntsman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_archer": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "nord_veteran_archer": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "工业机械", "worldbuilding_role": "军用", "faction": "K4_Whalers"},
    "rhodok_tribesman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_spearman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_trained_spearman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_veteran_spearman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_sergeant": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_crossbowman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_trained_crossbowman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_veteran_crossbowman": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
    "rhodok_sharpshooter": {"origin_era": "B", "provenance": "当代制造", "technology_tier": "电气", "worldbuilding_role": "调查", "faction": "K5_Academy"},
}

# ==============================================================================
# LAYER 2: PATTERN CLASSIFICATION (Strictly lowercase, non-overlapping keywords)
# ==============================================================================
# Strict Era B ID Prefixes (Unambiguous 1888-1912 series prefixes)
ERA_B_ID_PREFIXES: Tuple[str, ...] = (
    "k2_", "k3_", "k4_", "k5_", "vaeg_", "kherg_", "swad_sleuth", "swad_fusilier",
    "inns_", "bw_", "ve_", "acw_", "wsc_", "srml_",
)

# Strict Era A ID Prefixes (Unambiguous 15th-16th Heritage / Gothic Occult prefixes)
ERA_A_ID_PREFIXES: Tuple[str, ...] = (
    "k1_", "dac_", "gothic_", "book_",
)

# Strictly lowercase Era B keywords (Removed "plague" / "doctor" ambiguity from Era B keywords)
ERA_B_KEYWORDS: Tuple[str, ...] = (
    "pistol", "revolver", "rifle", "musket", "shotgun", "magnum", "carbine", "gatling",
    "gelin", "harpoon", "gasmask", "gas_mask", "formaldehyde", "sulfuric", "chloroform",
    "camera", "halide", "tesla", "galvanic", "electro", "diesel", "steam", "clockwork",
    "phosphorus", "flamer", "syringe", "scalpel", "sleuth", "constable", "warden",
    "inspector", "colt", "winchester", "mosin", "nagant", "mauser", "derringer",
    "dynamite", "grenade", "trench", "bayonet", "cartridge", "pocketwatch", "goggles",
    "tophat", "top_hat", "bowler", "victorian", "coat", "overcoat", "officer",
)

# Strictly lowercase Era A keywords (Fixed "Stake" -> "stake", "Executioner" -> "executioner")
ERA_A_KEYWORDS: Tuple[str, ...] = (
    "necro", "ghostwood", "silver", "quicksilver", "blood", "terror", "plague",
    "death", "demon", "vampire", "werewolf", "witch", "inquisit", "alchem", "relic",
    "tome", "shroud", "skull", "bone", "spirit", "chalice", "crucifix", "stake",
    "bowie", "zweihander", "sallet", "bascinet", "plate", "rapier", "halberd",
    "crossbow", "arbalest", "executioner", "puritan", "herrerian", "bamberg",
    "undead", "abomination", "burned", "putrid", "preserved", "golem", "homunculus",
    "lich", "poppet", "acolyte", "fleshburner", "bloodpreserver", "hellraiser",
    "shadowlord", "artificer", "scavenger", "patchwork", "filth", "hellworm", "keres",
)

assert all(k == k.lower() for k in ERA_B_ID_PREFIXES + ERA_A_ID_PREFIXES + ERA_B_KEYWORDS + ERA_A_KEYWORDS), (
    "All pattern keywords must be strictly lowercase"
)
assert not (set(ERA_B_KEYWORDS) & set(ERA_A_KEYWORDS)), (
    f"Overlapping keywords between Era A and Era B: {set(ERA_B_KEYWORDS) & set(ERA_A_KEYWORDS)}"
)


def _infer_faction(lid: str) -> str:
    if any(k in lid for k in ("k1_", "inq_", "herrerian", "bamberg", "lasalle", "itras", "gothic_hv", "swadian")):
        return "K1_Inquisition"
    if any(k in lid for k in ("k2_", "vaeg_", "vaegir")):
        return "K2_WhiteGuard"
    if any(k in lid for k in ("k3_", "kherg_", "khergit", "west_", "comanche")):
        return "K3_Western"
    if any(k in lid for k in ("k4_", "wh_", "inns_", "harpoon", "whale", "nord")):
        return "K4_Whalers"
    if any(k in lid for k in ("k5_", "arkham", "swad_sleuth", "swad_fusilier", "tesla", "galvanic", "entenaii", "rhodok")):
        return "K5_Academy"
    if any(k in lid for k in ("necro", "death", "undead", "demon", "ghostwood", "abom", "lich", "burned", "putrid", "preserved", "sarranid")):
        return "K6_Veil"
    return "Neutral"


def classify_item_provenance(item_id: str, item_name: str = "") -> dict:
    lid = item_id.lower()
    if lid.startswith("itm_"):
        lid = lid[4:]
    lname = item_name.lower()
    combined = f"{lid} {lname}"

    # LAYER 1: Explicit Registry Check
    if lid in EXPLICIT_ITEM_REGISTRY:
        exp = EXPLICIT_ITEM_REGISTRY[lid]
        return {
            "id": item_id,
            "name": item_name,
            "origin_era": exp["origin_era"],
            "current_era": CURRENT_ERA,
            "provenance": exp["provenance"],
            "technology_tier": exp["technology_tier"],
            "worldbuilding_role": exp["worldbuilding_role"],
            "faction": exp["faction"],
            "worldbuilding_confidence": WORLDBUILDING_CONFIDENCE_EXPLICIT,
            "classification_source": "EXPLICIT_REGISTRY",
        }

    faction = _infer_faction(lid)
    has_b_prefix = lid.startswith(ERA_B_ID_PREFIXES)
    has_a_prefix = lid.startswith(ERA_A_ID_PREFIXES)
    b_kw_hits = [k for k in ERA_B_KEYWORDS if k in combined]
    a_kw_hits = [k for k in ERA_A_KEYWORDS if k in combined]

    # LAYER 2 & 3: Pattern Classification with Conflict Detection
    if has_b_prefix and not has_a_prefix:
        origin_era = "B"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = "ID_PREFIX_ERA_B"
    elif has_a_prefix and not has_b_prefix:
        origin_era = "A"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = "ID_PREFIX_ERA_A"
    elif b_kw_hits and a_kw_hits:
        # Both Era A and Era B keywords matched without an explicit ID prefix or Explicit Registry entry -> UNRESOLVED!
        origin_era = "B"
        confidence = WORLDBUILDING_CONFIDENCE_UNRESOLVED
        source = f"CONFLICT_A({a_kw_hits[0]})_VS_B({b_kw_hits[0]})"
    elif b_kw_hits:
        origin_era = "B"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"KEYWORD_ERA_B({b_kw_hits[0]})"
    elif a_kw_hits:
        origin_era = "A"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"KEYWORD_ERA_A({a_kw_hits[0]})"
    else:
        origin_era = "C"
        confidence = WORLDBUILDING_CONFIDENCE_UNRESOLVED
        source = "UNRESOLVED_LEGACY_CALRADIA"

    if origin_era == "B":
        provenance = "当代制造"
        if any(k in combined for k in ("tesla", "galvanic", "electro", "arc", "powerfist", "lightning")):
            tech_tier = "电气"
            role = "调查" if faction == "K5_Academy" else "军用"
        elif any(k in combined for k in ("gas", "acid", "formal", "phosphorus", "apothecary", "chem", "chloroform")):
            tech_tier = "化学"
            role = "医疗" if "med" in combined or "syringe" in combined else "军用"
        elif any(k in combined for k in ("camera", "halide", "goggles", "sleuth", "magnifying")):
            tech_tier = "工业机械"
            role = "调查"
        else:
            tech_tier = "工业机械"
            role = "军用"
    elif origin_era == "A":
        if faction == "K6_Veil" or any(k in combined for k in ("necro", "ghostwood", "demon", "spirit", "lich", "curse", "undead", "abom")):
            provenance = "神秘来源"
            tech_tier = "秘术器物"
            role = "禁忌仪式"
        else:
            provenance = "历史遗留"
            tech_tier = "化学" if any(k in combined for k in ("alchem", "quicksilver", "plague")) else "冷兵器"
            role = "古老传统"
    else:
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
        "worldbuilding_confidence": confidence,
        "classification_source": source,
    }


def classify_troop_provenance(
    troop_entry: list,
    item_meta_by_int_id: Optional[Dict[int, dict]] = None,
    item_meta_by_str_id: Optional[Dict[str, dict]] = None,
) -> dict:
    tid = str(troop_entry[0])
    lid = tid.lower()
    if lid.startswith("trp_"):
        lid = lid[4:]
    tname = str(troop_entry[1]) if len(troop_entry) > 1 else tid
    combined = f"{lid} {tname.lower()}"

    # LAYER 1: Explicit Troop Registry Check
    if lid in EXPLICIT_TROOP_REGISTRY:
        exp = EXPLICIT_TROOP_REGISTRY[lid]
        return {
            "id": tid,
            "name": tname,
            "origin_era": exp["origin_era"],
            "current_era": CURRENT_ERA,
            "provenance": exp["provenance"],
            "technology_tier": exp["technology_tier"],
            "worldbuilding_role": exp["worldbuilding_role"],
            "faction": exp["faction"],
            "worldbuilding_confidence": WORLDBUILDING_CONFIDENCE_EXPLICIT,
            "classification_source": "EXPLICIT_TROOP_REGISTRY",
        }

    # Inspect troop's inventory items (index 7 in Warband troop tuple)
    inv_list = troop_entry[7] if len(troop_entry) > 7 and isinstance(troop_entry[7], (list, tuple)) else []
    inv_eras = {"A": 0, "B": 0, "C": 0}
    inv_techs: Dict[str, int] = {}
    for itm_ref in inv_list:
        imeta = None
        if isinstance(itm_ref, int) and item_meta_by_int_id is not None:
            imeta = item_meta_by_int_id.get(itm_ref)
        elif isinstance(itm_ref, str) and item_meta_by_str_id is not None:
            k = itm_ref.lower()
            if k.startswith("itm_"):
                k = k[4:]
            imeta = item_meta_by_str_id.get(k)
        if imeta is not None:
            inv_eras[imeta["origin_era"]] += 1
            t = imeta["technology_tier"]
            inv_techs[t] = inv_techs.get(t, 0) + 1

    faction = _infer_faction(lid)
    b_kw_hits = [k for k in ERA_B_KEYWORDS if k in combined]
    a_kw_hits = [k for k in ERA_A_KEYWORDS if k in combined]

    # Equipment + Keyword + Faction Synthesis for Troops
    if inv_eras["B"] > 0:
        origin_era = "B"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"INVENTORY_ERA_B({inv_eras['B']}_items)"
    elif b_kw_hits and not a_kw_hits:
        origin_era = "B"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"TROOP_KEYWORD_ERA_B({b_kw_hits[0]})"
    elif a_kw_hits and not b_kw_hits:
        origin_era = "A"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"TROOP_KEYWORD_ERA_A({a_kw_hits[0]})"
    elif inv_eras["A"] > 0 and inv_eras["C"] == 0:
        origin_era = "A"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"INVENTORY_ERA_A({inv_eras['A']}_items)"
    elif inv_eras["A"] > 0 and faction in ("K1_Inquisition", "K6_Veil"):
        origin_era = "A"
        confidence = WORLDBUILDING_CONFIDENCE_INFERRED
        source = f"FACTION_AND_INVENTORY_ERA_A({faction})"
    else:
        origin_era = "C"
        confidence = WORLDBUILDING_CONFIDENCE_UNRESOLVED
        source = "UNRESOLVED_TROOP_LOADOUT"

    if origin_era == "B":
        provenance = "当代制造"
        if "电气" in inv_techs or faction == "K5_Academy":
            tech_tier = "电气"
            role = "调查" if faction == "K5_Academy" else "军用"
        elif "化学" in inv_techs:
            tech_tier = "化学"
            role = "军用"
        else:
            tech_tier = "工业机械"
            role = "军用"
    elif origin_era == "A":
        if faction == "K6_Veil" or "秘术器物" in inv_techs:
            provenance = "神秘来源"
            tech_tier = "秘术器物"
            role = "禁忌仪式"
        else:
            provenance = "历史遗留"
            tech_tier = "化学" if "化学" in inv_techs else "冷兵器"
            role = "古老传统"
    else:
        provenance = "卡拉迪亚遗留(待替换)"
        tech_tier = "冷兵器"
        role = "古老传统"

    return {
        "id": tid,
        "name": tname,
        "origin_era": origin_era,
        "current_era": CURRENT_ERA,
        "provenance": provenance,
        "technology_tier": tech_tier,
        "worldbuilding_role": role,
        "faction": faction,
        "worldbuilding_confidence": confidence,
        "classification_source": source,
        "equipped_era_item_counts": inv_eras,
    }


def _get_git_commit_sha(cwd: Optional[pathlib.Path] = None) -> str:
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    return "unknown"


def audit_all_items_and_troops(items, troops, export_path: Optional[pathlib.Path] = None) -> dict:
    item_era_counts = {"A": 0, "B": 0, "C": 0}
    item_confidence_counts = {
        WORLDBUILDING_CONFIDENCE_EXPLICIT: 0,
        WORLDBUILDING_CONFIDENCE_INFERRED: 0,
        WORLDBUILDING_CONFIDENCE_UNRESOLVED: 0,
    }
    tech_counts: Dict[str, int] = {}
    sample_item_registry: Dict[str, dict] = {}
    unresolved_item_samples: List[dict] = []

    item_meta_by_int_id: Dict[int, dict] = {}
    item_meta_by_str_id: Dict[str, dict] = {}

    for idx, itm in enumerate(items):
        iid = itm[0]
        iname = itm[1] if len(itm) > 1 else iid
        meta = classify_item_provenance(iid, iname)
        item_meta_by_int_id[idx] = meta
        item_meta_by_str_id[iid.lower()] = meta

        item_era_counts[meta["origin_era"]] += 1
        item_confidence_counts[meta["worldbuilding_confidence"]] += 1
        t = meta["technology_tier"]
        tech_counts[t] = tech_counts.get(t, 0) + 1

        if meta["origin_era"] in ("A", "B") and len(sample_item_registry) < 200:
            sample_item_registry[f"itm_{iid}"] = meta
        if meta["worldbuilding_confidence"] == WORLDBUILDING_CONFIDENCE_UNRESOLVED and len(unresolved_item_samples) < 100:
            unresolved_item_samples.append(
                {"id": f"itm_{iid}", "name": iname, "origin_era": meta["origin_era"], "reason": meta["classification_source"]}
            )

    # Audit ALL Troops (Era A / B / C & Worldbuilding Confidence)
    troop_era_counts = {"A": 0, "B": 0, "C": 0}
    troop_confidence_counts = {
        WORLDBUILDING_CONFIDENCE_EXPLICIT: 0,
        WORLDBUILDING_CONFIDENCE_INFERRED: 0,
        WORLDBUILDING_CONFIDENCE_UNRESOLVED: 0,
    }
    troop_tech_counts: Dict[str, int] = {}
    sample_troop_registry: Dict[str, dict] = {}
    unresolved_troop_samples: List[dict] = []

    for trp in troops:
        tmeta = classify_troop_provenance(trp, item_meta_by_int_id, item_meta_by_str_id)
        troop_era_counts[tmeta["origin_era"]] += 1
        troop_confidence_counts[tmeta["worldbuilding_confidence"]] += 1
        tt = tmeta["technology_tier"]
        troop_tech_counts[tt] = troop_tech_counts.get(tt, 0) + 1

        if tmeta["origin_era"] in ("A", "B") and len(sample_troop_registry) < 150:
            sample_troop_registry[f"trp_{trp[0]}"] = tmeta
        if tmeta["worldbuilding_confidence"] == WORLDBUILDING_CONFIDENCE_UNRESOLVED and len(unresolved_troop_samples) < 100:
            unresolved_troop_samples.append(
                {"id": f"trp_{trp[0]}", "name": tmeta["name"], "origin_era": tmeta["origin_era"], "reason": tmeta["classification_source"]}
            )

    git_sha = _get_git_commit_sha(export_path.parent if export_path else None)
    summary = {
        "check": "provenance_audit",
        "status": "PASS",
        "git_commit_sha": git_sha,
        "current_era": CURRENT_ERA,
        "checked": len(items) + len(troops),
        "failed": 0,
        "skipped": 0,
        "warnings": 0,
        "errors": [],
        "total_items_audited": len(items),
        "total_troops_audited": len(troops),
        "item_era_breakdown": {
            "Era_A_15th_16th_Heritage_Alchemy_Inquisition": item_era_counts["A"],
            "Era_B_1888_1912_Gaslight_Industrial_Poe": item_era_counts["B"],
            "Era_C_Calradia_Legacy_Pending_Replacement": item_era_counts["C"],
        },
        "item_confidence_breakdown": item_confidence_counts,
        "troop_era_breakdown": {
            "Era_A_15th_16th_Heritage_Alchemy_Inquisition": troop_era_counts["A"],
            "Era_B_1888_1912_Gaslight_Industrial_Poe": troop_era_counts["B"],
            "Era_C_Calradia_Legacy_Pending_Replacement": troop_era_counts["C"],
        },
        "troop_confidence_breakdown": troop_confidence_counts,
        "technology_tier_breakdown": tech_counts,
        "troop_technology_tier_breakdown": troop_tech_counts,
        "factions": FACTION_PROVENANCE_RULES,
        "unresolved_review_queue": {
            "unresolved_item_count": item_confidence_counts[WORLDBUILDING_CONFIDENCE_UNRESOLVED],
            "unresolved_troop_count": troop_confidence_counts[WORLDBUILDING_CONFIDENCE_UNRESOLVED],
            "item_samples": unresolved_item_samples,
            "troop_samples": unresolved_troop_samples,
        },
        "registered_item_samples": sample_item_registry,
        "registered_troop_samples": sample_troop_registry,
    }

    if export_path is not None:
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return summary


if __name__ == "__main__":
    import sys

    ms_dir = pathlib.Path(__file__).resolve().parent.parent
    if str(ms_dir) not in sys.path:
        sys.path.insert(0, str(ms_dir))
    from module_items import items as _items
    from module_troops import troops as _troops

    out_path = ms_dir.parent / "build" / "reports" / "provenance_audit.json"
    res = audit_all_items_and_troops(_items, _troops, export_path=out_path)
    print(
        f"[Advisory Provenance Audit] Wrote {out_path} | "
        f"items={res['total_items_audited']} (unresolved={res['unresolved_review_queue']['unresolved_item_count']}), "
        f"troops={res['total_troops_audited']} (unresolved={res['unresolved_review_queue']['unresolved_troop_count']})"
    )
