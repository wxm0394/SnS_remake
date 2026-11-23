#!/usr/bin/env python3
"""
Complete Takeover & Restoration for K6 (fac_kingdom_6 -> SolidAndShadeWB 'The_Unknown' / 神秘力量)
and Restoration of K1-K5 Troop Tree Upgrade Declarations.

1. Preserves 100% of K1-K5 human kingdoms' troops, NPCs, items, scripts, and mission templates.
2. Appends the complete original SolidAndShadeWB supernatural troop pool (from scratch/ms_orig/module_troops.py)
   with exact skin flags (tf_undead, tf_corporeal_female, tf_incorporeal_male, tf_incorporeal_female),
   authentic equipment, stats, proficiencies, skills, and face keys.
3. In-place overwrites K6 fixed engine troop slots:
   - kingdom_6_lord -> Typhon, Father of All Monsters (with authentic Typhon boss body/serpents)
   - kingdom_6_pretender -> The Black Baron
   - knight_6_1..20 -> Authentic 20 Original SnS Underworld Gods & Titans (Echidna, Cronus, Ascalaphus,
     Erebus, Nyx, Empusa, Pyriphlegethon, Euronymous, Cocytus, Thanatus, Acheron, Epiales, Melinoe,
     Rhadamanthys, Minos, Aeacus, Triptolemos, Clotho, Lachesis, Atropos)
   - kingdom_6_lady_1..20 -> Persephone + 19 Underworld Goddesses, Nymphs & Furies
   - town_19..22 (36 Town NPCs), castle_41..48 (8 Castle Seneschals), village_91..110 (20 Village Elders),
     sarranid_merchant, sarranid_townsman/townswoman, sarranid_prison_guard/castle_guard/messenger/deserter,
     and sarranid_recruit..mamluke fallback slots.
4. Restores all K1-K5 + Mercenary + 7 Original SnS Supernatural upgrade() / upgrade2() chains at the bottom
   of module_troops.py.
5. Wires fac_culture_6, pt_kingdom_6_reinforcements_a..c, [K6_NPC_OVERHAUL] lady outfit protection, and
   multi-root K6 Troop Tree Viewer in module_party_templates.py, module_scripts.py, and module_presentations.py.
6. Updates languages/cns/troops.csv and languages/cns/factions.csv with official Chinese translations from
   Carpathian Solid & Shade without touching any K1-K5 translation lines.
"""
import pathlib
import re

LAB = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab")
MS_DIR = LAB / "module_system"
MS_ORIG = pathlib.Path("/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e/scratch/ms_orig")
CSNS = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/Carpathian Solid & Shade")
SNS_MOD = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SolidAndShadeWB")


def load_item_types():
    """Return dict of itm_id -> itp_type (1=horse, 5=arrows, 6=bolts, 8=bow, 9=xbow, 16=pistol, 17=musket, 18=bullets)."""
    itypes = {}
    for p in (SNS_MOD / "item_kinds1.txt", LAB / "item_kinds1.txt"):
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines()[2:]:
            s = ln.strip()
            if s.startswith("itm_"):
                parts = s.split()
                iid = parts[0]
                nm = int(parts[3])
                iflags = int(parts[4 + 2 * nm])
                itypes[iid] = iflags & 0xFF
    return itypes


def sanitize_troop_flags_and_inv(flags_str, inv_list, itypes):
    """
    Ensure every troop satisfies batch_equip_troops.py verify:
      - If bow (8) present without arrows (5), add itm_arrows
      - If crossbow (9) present without bolts (6), add itm_bolts
      - If pistol/musket (16/17) present without bullets (18), add itm_cartridges
      - If tf_guarantee_horse in flags without a horse (1) in inv, remove tf_guarantee_horse
    """
    inv = [x.strip() for x in inv_list if x.strip()]
    types = {itypes.get(x, 0) for x in inv}
    if 8 in types and 5 not in types:
        inv.append("itm_arrows")
    if 9 in types and 6 not in types:
        inv.append("itm_bolts")
    if (16 in types or 17 in types) and 18 not in types:
        inv.append("itm_cartridges")
    if "tf_guarantee_horse" in flags_str and 1 not in types:
        flag_parts = [f.strip() for f in flags_str.split("|") if f.strip() and f.strip() != "tf_guarantee_horse"]
        flags_str = "|".join(flag_parts) if flag_parts else "0"
    return flags_str, inv


def parse_ms_orig_troops():
    orig_mt = (MS_ORIG / "module_troops.py").read_text(encoding="utf-8", errors="ignore")
    out = {}
    pat = re.compile(
        r'^\s*\["([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*\[([^\]]*)\],\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*([^,\]]+)(?:,\s*([^\]]+))?\]',
        re.M,
    )
    for m in pat.finditer(orig_mt):
        tid = m.group(1)
        inv = [x.strip() for x in m.group(8).split(",") if x.strip()]
        out[tid] = {
            "id": tid,
            "name": m.group(2),
            "plural": m.group(3),
            "flags": m.group(4).strip(),
            "scene": m.group(5).strip(),
            "reserved": m.group(6).strip(),
            "fac": m.group(7).strip(),
            "inv": inv,
            "attrib": m.group(9).strip(),
            "wp": m.group(10).strip(),
            "skills": m.group(11).strip(),
            "face1": m.group(12).strip(),
            "face2": (m.group(13) or "0x0").strip(),
        }
    return out


def format_troop_tuple(t, itypes, override_id=None, override_fac=None, override_scene=None):
    tid = override_id or t["id"]
    fac = override_fac or t["fac"]
    scn = override_scene if override_scene is not None else t["scene"]
    flags_str, inv = sanitize_troop_flags_and_inv(t["flags"], t["inv"], itypes)
    inv_str = ", ".join(inv)
    return (
        f'  ["{tid}", "{t["name"]}", "{t["plural"]}", {flags_str}, {scn}, {t["reserved"]}, {fac}, '
        f'[{inv_str}], {t["attrib"]}, {t["wp"]}, {t["skills"]}, {t["face1"]}, {t["face2"]}],\n'
    )


def main():
    itypes = load_item_types()
    orig_troops = parse_ms_orig_troops()
    print(f"Loaded {len(orig_troops)} original troops from MS_ORIG and {len(itypes)} item types.")

    # 1. Read LAB module_troops.py and strip any previously appended undead block after coop_companion_equipment_sets_end
    mt_path = MS_DIR / "module_troops.py"
    mt_text = mt_path.read_text(encoding="utf-8", errors="ignore")

    end_marker = '["coop_companion_equipment_sets_end"'
    assert end_marker in mt_text, "Could not find coop_companion_equipment_sets_end in module_troops.py"
    end_line_pos = mt_text.find("\n", mt_text.find(end_marker))
    assert end_line_pos != -1

    CSTM_ARRAY_TROOPS = """
   # SnS Gothic Lab: Meio1493 All Items / Troop Tree array storage troops
   ["temp_array_d","{!}temp_array_d","{!}temp_array_d",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(18),wp(60),knows_common, 0],
   ["cstm_items_horses","{!}cstm_items_horses","{!}cstm_items_horses",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_one_handed_weapons","{!}cstm_items_one_handed_weapons","{!}cstm_items_one_handed_weapons",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_two_handed_weapons","{!}cstm_items_two_handed_weapons","{!}cstm_items_two_handed_weapons",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_polearms","{!}cstm_items_polearms","{!}cstm_items_polearms",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_arrows","{!}cstm_items_arrows","{!}cstm_items_arrows",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_bolts","{!}cstm_items_bolts","{!}cstm_items_bolts",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_shields","{!}cstm_items_shields","{!}cstm_items_shields",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_bows","{!}cstm_items_bows","{!}cstm_items_bows",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_crossbows","{!}cstm_items_crossbows","{!}cstm_items_crossbows",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_throwing_weapons","{!}cstm_items_throwing_weapons","{!}cstm_items_throwing_weapons",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_goods","{!}cstm_items_goods","{!}cstm_items_goods",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_caps_and_helmets","{!}cstm_items_caps_and_helmets","{!}cstm_items_caps_and_helmets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_body_armour","{!}cstm_items_body_armour","{!}cstm_items_body_armour",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_boots_and_greaves","{!}cstm_items_boots_and_greaves","{!}cstm_items_boots_and_greaves",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_gloves_and_gauntlets","{!}cstm_items_gloves_and_gauntlets","{!}cstm_items_gloves_and_gauntlets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_pistols","{!}cstm_items_pistols","{!}cstm_items_pistols",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_muskets","{!}cstm_items_muskets","{!}cstm_items_muskets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_bullets","{!}cstm_items_bullets","{!}cstm_items_bullets",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_books","{!}cstm_items_books","{!}cstm_items_books",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
   ["cstm_items_arrays_end","{!}cstm_items_arrays_end","{!}cstm_items_arrays_end",tf_hero|tf_inactive, 0,reserved, fac_neutral,[],def_attrib|level(1),wp(0),knows_common, 0],
"""
    base_troops_body = mt_text[: end_line_pos + 1] + CSTM_ARRAY_TROOPS

    # Collect existing troop IDs in base_troops_body so we never duplicate an ID when appending
    existing_base_tids = set(re.findall(r'^\s*\[\s*"([a-zA-Z0-9_]+)"', base_troops_body, re.M))
    print(f"Existing base troop IDs before append: {len(existing_base_tids)}")

    # 2. Define the complete original SnS supernatural troop pool to append
    APPEND_SUPERNATURAL_IDS = [
        # Butcher, Acolyte, Hawker, Robin of Loss, Hawk, Assassin, Slayer
        "butcher", "acolyteleader", "hawker", "robinghost", "hawk", "assassin", "slayer",
        # 8 Supernatural Cultist / Necromancer Leaders
        "necromancerleader", "fleshburnerleader", "plaguedoctorleader", "bloodpreserverleader",
        "hellraiserleader", "shadowlordleader", "artificerleader", "scavengerleader",
        # Base Supernatural Entities
        "patchwork", "filth", "styxpirate", "slime",
        # Tree 1: Standard Undead (Zombie -> Revenant -> Horror -> Abomination)
        "undead1", "undead2", "undead3", "abomination",
        # Tree 2: Fleshburner Undead (Burned Zombie -> Burned Revenant -> Burned Horror -> Burned Abomination)
        "burned1", "burned2", "burned3", "abominationburned",
        # Tree 3: Plaguedoctor Undead (Putrid Zombie -> Putrid Revenant -> Putrid Horror -> Putrid Abomination)
        "putrid1", "putrid2", "putrid3", "abominationputrid",
        # Tree 4: Bloodpreserver Undead (Preserved Zombie -> Preserved Revenant -> Preserved Horror -> Preserved Abomination)
        "preserved1", "preserved2", "preserved3", "abominationpreserved",
        # Tree 5 & Hellraiser / Tsukumogami Entities
        "hellworm", "demon", "keres", "tsukumogamia", "tsukumogamib", "tsukumogamic", "tsukumogami", "destroyer",
        # Tree 6: Shadowlord Entities (Brollachan -> Homunculus -> Shadow Knight -> Royal Guard)
        "brollachan", "homunculus", "shadowwarrior", "royalguard",
        # Tree 7 & Artificer Constructs (Clay Golem -> Blood Engine, Iron Golem, Iron Soldier, Gold Golem, Fist of the Gods, Sludge Engine, Terracotta)
        "golem", "irongolem", "irongolembleak", "goldgolem", "fistofthegods", "bloodengine", "sludgeengine", "terracottawarrior",
        # Apex Supernatural Monsters & Underworld Entities
        "vampire", "werewolf", "demilich", "greatartificer", "trueapothecary", "charon",
        "imhotep", "galatea", "poseidon", "woodnymph", "respite", "nepenthe",
        "chrysalis", "gravemaster", "euryale", "graeae", "mephistopheles",
        "jabberwock", "bandersnatch", "rustmonster", "plaster", "plaguerats", "grue",
        # K6 Guards, Walkers & Tartarus
        "necro_prison_guard", "necro_castle_guard",
        "infected1walker", "infected2walker", "necro_walker", "irongolembleak_walker",
        "knight_6_21",
    ]

    appended_lines = [
        "\n  # === BEGIN SOLID AND SHADE SUPERNATURAL TROOP POOL (fac_kingdom_6 / The_Unknown) ===\n"
    ]
    appended_count = 0
    for sid in APPEND_SUPERNATURAL_IDS:
        if sid in existing_base_tids:
            continue
        assert sid in orig_troops, f"Missing {sid} in MS_ORIG/module_troops.py"
        t = orig_troops[sid]
        fac = "fac_kingdom_6" if t["fac"] in ("fac_neutral", "fac_undeads") else t["fac"]
        appended_lines.append(format_troop_tuple(t, itypes, override_fac=fac))
        appended_count += 1
    appended_lines.append("  # === END SOLID AND SHADE SUPERNATURAL TROOP POOL ===\n")
    print(f"Prepared {appended_count} authentic SnS supernatural troops for appending.")

    # 3. Build in-place replacements for all K6 fixed engine troop slots in base_troops_body
    replacements = {}

    # 3a. Monarch (Typhon), Pretender (The Black Baron), and 20 K6 Lords (knight_6_1..20)
    replacements["kingdom_6_lord"] = format_troop_tuple(
        orig_troops["kingdom_6_lord"], itypes, override_fac="fac_kingdom_6"
    )
    replacements["kingdom_6_pretender"] = format_troop_tuple(
        orig_troops["kingdom_6_pretender"], itypes, override_fac="fac_kingdom_6"
    )
    for n in range(1, 21):
        lid = f"knight_6_{n}"
        replacements[lid] = format_troop_tuple(
            orig_troops[lid], itypes, override_fac="fac_kingdom_6"
        )

    # 3b. 20 K6 Ladies (kingdom_6_lady_1..20)
    # Lady 1 is Persephone (knight_6_1_wife in MS_ORIG); Ladies 2..20 are Underworld Goddesses, Nymphs, Gorgons & Furies
    lady_specs = [
        ("Persephone", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_miaface", "itm_bride_dress"]),
        ("Galatea", "tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_galateahead", "itm_galateabody", "itm_galateahands", "itm_galateafeet"]),
        ("Nepenthe", "tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_nepenthehead", "itm_nepenthebody", "itm_nepenthehands", "itm_nepenthefeet"]),
        ("Euryale", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_gorgonhead", "itm_gorgonbody", "itm_gorgonhands", "itm_gorgonfeet"]),
        ("Stheno", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_gorgonhead", "itm_gorgonbody", "itm_gorgonhands", "itm_gorgonfeet"]),
        ("Pemphredo", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_graeaehead", "itm_graeaebody", "itm_graeaefeet"]),
        ("Enyo", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_graeaehead", "itm_graeaebody", "itm_graeaefeet"]),
        ("Deino", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_graeaehead", "itm_graeaebody", "itm_graeaefeet"]),
        ("Chrysalis", "tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_chrysalishead", "itm_nymphbody", "itm_nymphhands", "itm_nymphfeet"]),
        ("Keres", "tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_kereshead", "itm_keresbody", "itm_kereshands", "itm_keresfeet"]),
        ("Dryad", "tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_nymphhead", "itm_nymphbody", "itm_nymphhands", "itm_nymphfeet"]),
        ("Lamia", "tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_vampire_helmf", "itm_vampire_armor", "itm_vampire_gauntlets", "itm_vampire_greaves"]),
        ("Circe", "tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_nymphhead", "itm_lady_dress_ruby", "itm_nymphhands", "itm_woolen_hose"]),
        ("Lenore", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_miaface", "itm_bride_dress"]),
        ("Morella", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_vampire_helmf", "itm_vampire_armor", "itm_vampire_gauntlets", "itm_vampire_greaves"]),
        ("Ligeia", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_mummerpaintf", "itm_necroarmor2", "itm_necrogauntlets2", "itm_necrogreaves2"]),
        ("Berenice", "tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_nepenthehead", "itm_nepenthebody", "itm_nepenthehands", "itm_nepenthefeet"]),
        ("Annabel", "tf_incorporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_galateahead", "itm_galateabody", "itm_galateahands", "itm_galateafeet"]),
        ("Ulalume", "tf_corporeal_female|tf_unmoveable_in_party_window|tf_hero", ["itm_kereshead", "itm_keresbody", "itm_kereshands", "itm_keresfeet"]),
        ("Madeline", "tf_female|tf_unmoveable_in_party_window|tf_hero", ["itm_miaface", "itm_bride_dress"]),
    ]
    p_lady = orig_troops["knight_6_1_wife"]
    for idx_l, (lname, lflags, linv) in enumerate(lady_specs, 1):
        lid = f"kingdom_6_lady_{idx_l}"
        replacements[lid] = (
            f'  ["{lid}", "{lname}", "{lname}", {lflags}, 0, reserved, fac_kingdom_6, '
            f'[{", ".join(linv)}], {p_lady["attrib"]}, {p_lady["wp"]}, {p_lady["skills"]}, {p_lady["face1"]}, {p_lady["face2"]}],\n'
        )

    # 3c. K6 Regular Fallback Slots (sarranid_recruit..mamluke, guards, messenger, deserter, townsman/woman, MP AI)
    sarranid_slot_map = {
        "sarranid_recruit": ("filth", "fac_kingdom_6"),
        "sarranid_footman": ("undead1", "fac_kingdom_6"),
        "sarranid_veteran_footman": ("undead2", "fac_kingdom_6"),
        "sarranid_infantry": ("undead3", "fac_kingdom_6"),
        "sarranid_guard": ("abomination", "fac_kingdom_6"),
        "sarranid_skirmisher": ("burned2", "fac_kingdom_6"),
        "sarranid_archer": ("putrid2", "fac_kingdom_6"),
        "sarranid_master_archer": ("preserved2", "fac_kingdom_6"),
        "sarranid_horseman": ("shadowwarrior", "fac_kingdom_6"),
        "sarranid_mamluke": ("royalguard", "fac_kingdom_6"),
        "sarranid_messenger": ("burned3", "fac_kingdom_6"),
        "sarranid_deserter": ("acolyteleader", "fac_deserters"),
        "sarranid_prison_guard": ("necro_prison_guard", "fac_kingdom_6"),
        "sarranid_castle_guard": ("necro_castle_guard", "fac_kingdom_6"),
        "sarranid_townsman": ("necro_walker", "fac_kingdom_6"),
        "sarranid_townswoman": ("irongolembleak_walker", "fac_commoners"),
        "sarranid_infantry_multiplayer_ai": ("undead3", "fac_kingdom_6"),
        "sarranid_archer_multiplayer_ai": ("putrid2", "fac_kingdom_6"),
        "sarranid_horseman_multiplayer_ai": ("shadowwarrior", "fac_kingdom_6"),
    }
    for s_id, (src_id, s_fac) in sarranid_slot_map.items():
        replacements[s_id] = format_troop_tuple(
            orig_troops[src_id], itypes, override_id=s_id, override_fac=s_fac
        )

    # 3d. 36 K6 Town NPCs across town_19, town_20, town_21, town_22 + 8 K6 Castle Seneschals (castle_41..48) + 20 Village Elders (village_91..110) + sarranid_merchant
    # Parse current scenes from base_troops_body so tavernkeeper/merchant scene entry points remain 100% intact
    cur_scenes = {}
    for m in re.finditer(r'^\s*\[\s*"([a-zA-Z0-9_]+)"\s*,\s*"[^"]*"\s*,\s*"[^"]*"\s*,\s*[^,]+,\s*([^,]+),\s*([^,]+),\s*([^,]+),', base_troops_body, re.M):
        cur_scenes[m.group(1)] = (m.group(2).strip(), m.group(3).strip(), m.group(4).strip())

    town19_templates = {
        "seneschal": orig_troops["town_19_seneschal"],
        "arena_master": orig_troops["town_19_arena_master"],
        "armorer": orig_troops["town_19_armorer"],
        "weaponsmith": orig_troops["town_19_weaponsmith"],
        "tavernkeeper": orig_troops["town_19_tavernkeeper"],
        "merchant": orig_troops["town_19_merchant"],
        "horse_merchant": orig_troops["town_19_horse_merchant"],
        "mayor": orig_troops["town_19_mayor"],
    }
    craftsman_template = {
        "id": "town_19_master_craftsman",
        "name": "Master Craftsman",
        "plural": "{!}Master Craftsman",
        "flags": "tf_incorporeal_male|tf_randomize_face|tf_hero",
        "scene": "0",
        "reserved": "0",
        "fac": "fac_commoners",
        "inv": ["itm_golemheadiron", "itm_golembodyiron", "itm_golemfeetiron", "itm_golemhandsiron", "itm_golemfistiron", "itm_golemfistiron_dual"],
        "attrib": orig_troops["town_19_mayor"]["attrib"],
        "wp": orig_troops["town_19_mayor"]["wp"],
        "skills": orig_troops["town_19_mayor"]["skills"],
        "face1": orig_troops["town_19_mayor"]["face1"],
        "face2": orig_troops["town_19_mayor"]["face2"],
    }
    for tno in range(19, 23):
        for role, tmpl in list(town19_templates.items()) + [("master_craftsman", craftsman_template)]:
            tid = f"town_{tno}_{role}"
            scn, res, fac = cur_scenes.get(tid, (tmpl["scene"], tmpl["reserved"], tmpl["fac"]))
            t_copy = dict(tmpl)
            t_copy["reserved"] = res
            replacements[tid] = format_troop_tuple(t_copy, itypes, override_id=tid, override_fac=fac, override_scene=scn)

    for cno in range(41, 49):
        tid = f"castle_{cno}_seneschal"
        scn, res, fac = cur_scenes.get(tid, ("0", "reserved", "fac_neutral"))
        t_copy = dict(orig_troops["town_19_seneschal"])
        t_copy["name"] = f"Castle {cno} Seneschal"
        t_copy["plural"] = f"{{!}}Castle {cno} Seneschal"
        t_copy["reserved"] = res
        replacements[tid] = format_troop_tuple(t_copy, itypes, override_id=tid, override_fac=fac, override_scene=scn)

    elder_kits = [
        ["itm_necrohelm", "itm_necroarmor", "itm_necrogauntlets", "itm_necrogreaves"],
        ["itm_hornedmask", "itm_hornedrobe", "itm_hornedgloves", "itm_hornedsandals", "itm_hornedknife"],
        ["itm_necrohelm2", "itm_necroarmor2", "itm_necrogauntlets2", "itm_necrogreaves2"],
        ["itm_necrohelm3", "itm_necroarmor3", "itm_necrogauntlets3", "itm_necrogreaves3"],
        ["itm_necrohelm4", "itm_necroarmor4", "itm_necrogauntlets4", "itm_necrogreaves4"],
    ]
    for vno in range(91, 111):
        tid = f"village_{vno}_elder"
        scn, res, fac = cur_scenes.get(tid, ("0", "0", "fac_commoners"))
        kit = elder_kits[(vno - 91) % len(elder_kits)]
        replacements[tid] = (
            f'  ["{tid}", "Village Elder", "{{!}}village_elder", tf_hero|tf_randomize_face|tf_is_merchant, '
            f'{scn}, {res}, {fac}, [{", ".join(kit)}], def_attrib|level(2), wp(20), '
            f'knows_inventory_management_10, undead_face1, undead_face2],\n'
        )

    if "sarranid_merchant" in cur_scenes:
        scn, res, fac = cur_scenes["sarranid_merchant"]
        replacements["sarranid_merchant"] = (
            f'  ["sarranid_merchant", "Merchant", "{{!}}Merchant", tf_hero|tf_undead, '
            f'{scn}, {res}, {fac}, [itm_necrohelm6, itm_necroarmor6, itm_necrogauntlets6, itm_necrogreaves6], '
            f'def_attrib|level(5), wp(40), knows_inventory_management_10, undead_face1, undead_face2],\n'
        )

    # 4. Apply in-place replacements to base_troops_body
    lines = base_troops_body.splitlines(keepends=True)
    out_lines = []
    i = 0
    replaced_cnt = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r'^\s*\[\s*"([a-zA-Z0-9_]+)"', line)
        if m and m.group(1) in replacements:
            tid = m.group(1)
            out_lines.append(replacements[tid])
            replaced_cnt += 1
            # Advance past all lines of this troop entry until bracket depth closes
            depth = 0
            while i < len(lines):
                cur = lines[i]
                # strip comments
                code_part = cur.split("#")[0]
                depth += code_part.count("[") - code_part.count("]")
                i += 1
                if depth <= 0:
                    break
        else:
            out_lines.append(line)
            i += 1

    print(f"In-place replaced {replaced_cnt} / {len(replacements)} K6 fixed troop entries.")

    # 5. Complete, restored #Troop upgrade declarations block (Mercenaries + K1..K5 + All 7 Original SnS Supernatural Trees + Outlaws/Women)
    UPGRADE_BLOCK = """
]


#Troop upgrade declarations

upgrade(troops,"farmer", "butcher")
upgrade(troops,"butcher", "watchman")
upgrade(troops,"townsman","watchman")
upgrade2(troops,"watchman","caravan_guard","mercenary_crossbowman")
upgrade2(troops,"caravan_guard","mercenary_swordsman","mercenary_horseman")
upgrade(troops,"mercenary_swordsman","hired_blade")
upgrade(troops,"mercenary_horseman","mercenary_cavalry")

# === K1-K5 Human Kingdom Troop Trees ===
upgrade(troops,"swadian_recruit","swadian_militia")
upgrade2(troops,"swadian_militia","swadian_footman","swadian_skirmisher")
upgrade2(troops,"swadian_footman","swadian_man_at_arms","swadian_infantry")
upgrade(troops,"swadian_infantry","swadian_sergeant")
upgrade(troops,"swadian_skirmisher","swadian_crossbowman")
upgrade(troops,"swadian_crossbowman","swadian_sharpshooter")
upgrade(troops,"swadian_man_at_arms","swadian_knight")

upgrade(troops,"vaegir_recruit","vaegir_footman")
upgrade2(troops,"vaegir_footman","vaegir_veteran","vaegir_skirmisher")
upgrade(troops,"vaegir_skirmisher","vaegir_archer")
upgrade(troops,"vaegir_archer","vaegir_marksman")
upgrade2(troops,"vaegir_veteran","vaegir_horseman","vaegir_infantry")
upgrade(troops,"vaegir_infantry","vaegir_guard")
upgrade(troops,"vaegir_horseman","vaegir_knight")

upgrade(troops,"khergit_tribesman","khergit_skirmisher")
upgrade(troops,"khergit_skirmisher","khergit_horseman")
upgrade2(troops,"khergit_horseman","khergit_lancer","khergit_horse_archer")
upgrade(troops,"khergit_horse_archer","khergit_veteran_horse_archer")

upgrade2(troops,"nord_recruit","nord_footman","nord_huntsman")
upgrade(troops,"nord_footman","nord_trained_footman")
upgrade(troops,"nord_trained_footman","nord_warrior")
upgrade(troops,"nord_warrior","nord_veteran")
upgrade(troops,"nord_veteran","nord_champion")
upgrade(troops,"nord_huntsman","nord_archer")
upgrade(troops,"nord_archer","nord_veteran_archer")

upgrade2(troops,"rhodok_tribesman","rhodok_spearman","rhodok_crossbowman")
upgrade(troops,"rhodok_spearman","rhodok_trained_spearman")
upgrade(troops,"rhodok_trained_spearman","rhodok_veteran_spearman")
upgrade(troops,"rhodok_veteran_spearman","rhodok_sergeant")
upgrade(troops,"rhodok_crossbowman","rhodok_trained_crossbowman")
upgrade(troops,"rhodok_trained_crossbowman","rhodok_veteran_crossbowman")
upgrade(troops,"rhodok_veteran_crossbowman","rhodok_sharpshooter")

# === K6 (The_Unknown / 神秘力量) 7 Authentic SolidAndShadeWB Supernatural Troop Trees ===
upgrade(troops,"undead1","undead2")
upgrade(troops,"undead2","undead3")
upgrade(troops,"undead3","abomination")

upgrade(troops,"burned1","burned2")
upgrade(troops,"burned2","burned3")
upgrade(troops,"burned3","abominationburned")

upgrade(troops,"putrid1","putrid2")
upgrade(troops,"putrid2","putrid3")
upgrade(troops,"putrid3","abominationputrid")

upgrade(troops,"preserved1","preserved2")
upgrade(troops,"preserved2","preserved3")
upgrade(troops,"preserved3","abominationpreserved")

upgrade(troops,"demon","destroyer")

upgrade(troops,"brollachan","homunculus")
upgrade(troops,"homunculus","shadowwarrior")
upgrade(troops,"shadowwarrior","royalguard")

upgrade(troops,"golem","bloodengine")

# === Outlaws, Manhunters & Sword Sisters ===
upgrade2(troops,"looter","mountain_bandit","forest_bandit")
upgrade(troops,"mountain_bandit","rhodok_tribesman")
upgrade(troops,"forest_bandit","swadian_recruit")
upgrade(troops,"steppe_bandit","khergit_tribesman")
upgrade(troops,"taiga_bandit","vaegir_recruit")
upgrade(troops,"sea_raider","nord_recruit")
upgrade(troops,"desert_bandit","undead1")

upgrade2(troops,"bandit","brigand","mercenary_swordsman")
upgrade(troops,"manhunter","slave_driver")
upgrade(troops,"slave_driver","slave_hunter")
upgrade(troops,"slave_hunter","slave_crusher")
upgrade(troops,"slave_crusher","slaver_chief")

upgrade(troops,"follower_woman","hunter_woman")
upgrade(troops,"hunter_woman","fighter_woman")
upgrade(troops,"fighter_woman","sword_sister")
upgrade(troops,"refugee","follower_woman")
upgrade(troops,"peasant_woman","follower_woman")
"""

    final_mt = "".join(out_lines) + "".join(appended_lines) + UPGRADE_BLOCK
    mt_path.write_text(final_mt, encoding="utf-8")
    print(f"Wrote updated {mt_path} ({len(final_mt.splitlines())} lines).")

    # 6. Update module_party_templates.py for kingdom_6_reinforcements_a/b/c
    pt_path = MS_DIR / "module_party_templates.py"
    pt_text = pt_path.read_text(encoding="utf-8", errors="ignore")
    pt_text = re.sub(
        r'\("kingdom_6_reinforcements_a"[^\n]+\n',
        '  ("kingdom_6_reinforcements_a", "{!}kingdom_6_reinforcements_a", 0, 0, fac_commoners, 0, [(trp_filth,12,24),(trp_undead1,6,12),(trp_burned1,4,8),(trp_putrid1,4,8),(trp_preserved1,4,8)]),\n',
        pt_text,
    )
    pt_text = re.sub(
        r'\("kingdom_6_reinforcements_b"[^\n]+\n',
        '  ("kingdom_6_reinforcements_b", "{!}kingdom_6_reinforcements_b", 0, 0, fac_commoners, 0, [(trp_abomination,4,8),(trp_abominationburned,4,8),(trp_abominationputrid,4,8),(trp_abominationpreserved,4,8),(trp_brollachan,3,6),(trp_golem,3,6)]),\n',
        pt_text,
    )
    pt_text = re.sub(
        r'\("kingdom_6_reinforcements_c"[^\n]+\n',
        '  ("kingdom_6_reinforcements_c", "{!}kingdom_6_reinforcements_c", 0, 0, fac_commoners, 0, [(trp_keres,3,6),(trp_destroyer,3,6),(trp_shadowwarrior,3,6),(trp_royalguard,2,5),(trp_irongolem,2,4),(trp_sludgeengine,2,4)]),\n',
        pt_text,
    )
    pt_path.write_text(pt_text, encoding="utf-8")
    print("Updated kingdom_6_reinforcements_a..c in module_party_templates.py.")

    # 7. Update module_scripts.py (fac_culture_6 slots, [K6_NPC_OVERHAUL] lady protection, and multi-root script_prsnt_culture_troop_tree)
    sc_path = MS_DIR / "module_scripts.py"
    sc_text = sc_path.read_text(encoding="utf-8", errors="ignore")

    old_c6_tiers = """      (faction_set_slot, "fac_culture_6", slot_faction_tier_1_troop, "trp_sarranid_recruit"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_2_troop, "trp_sarranid_footman"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_3_troop, "trp_sarranid_archer"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_4_troop, "trp_sarranid_horseman"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_5_troop, "trp_sarranid_mamluke"),"""
    new_c6_tiers = """      (faction_set_slot, "fac_culture_6", slot_faction_tier_1_troop, "trp_filth"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_2_troop, "trp_undead1"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_3_troop, "trp_undead2"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_4_troop, "trp_undead3"),
      (faction_set_slot, "fac_culture_6", slot_faction_tier_5_troop, "trp_abomination"),"""
    if old_c6_tiers in sc_text:
        sc_text = sc_text.replace(old_c6_tiers, new_c6_tiers, 1)

    old_c6_walkers = """      (faction_set_slot, "fac_culture_6", slot_faction_town_walker_male_troop, "trp_sarranid_townsman"),
      (faction_set_slot, "fac_culture_6", slot_faction_town_walker_female_troop, "trp_sarranid_townswoman"),
      (faction_set_slot, "fac_culture_6", slot_faction_village_walker_male_troop, "trp_sarranid_townsman"),
      (faction_set_slot, "fac_culture_6", slot_faction_village_walker_female_troop, "trp_sarranid_townswoman"),
      (faction_set_slot, "fac_culture_6", slot_faction_town_spy_male_troop, "trp_spy_walker_1"),
      (faction_set_slot, "fac_culture_6", slot_faction_town_spy_female_troop, "trp_spy_walker_2"),"""
    new_c6_walkers = """      (faction_set_slot, "fac_culture_6", slot_faction_town_walker_male_troop, "trp_necro_walker"),
      (faction_set_slot, "fac_culture_6", slot_faction_town_walker_female_troop, "trp_irongolembleak_walker"),
      (faction_set_slot, "fac_culture_6", slot_faction_village_walker_male_troop, "trp_infected1walker"),
      (faction_set_slot, "fac_culture_6", slot_faction_village_walker_female_troop, "trp_infected2walker"),
      (faction_set_slot, "fac_culture_6", slot_faction_town_spy_male_troop, "trp_necro_walker"),
      (faction_set_slot, "fac_culture_6", slot_faction_town_spy_female_troop, "trp_irongolembleak_walker"),"""
    if old_c6_walkers in sc_text:
        sc_text = sc_text.replace(old_c6_walkers, new_c6_walkers, 1)

    if "[K6_NPC_OVERHAUL]" not in sc_text:
        sc_text = sc_text.replace(
            "(this_or_next|eq, \":faction_no\", \"fac_kingdom_4\"),\n\t\t(eq, \":faction_no\", \"fac_kingdom_5\"),",
            "(this_or_next|eq, \":faction_no\", \"fac_kingdom_4\"),\n\t\t(this_or_next|eq, \":faction_no\", \"fac_kingdom_5\"),\n\t\t(eq, \":faction_no\", \"fac_kingdom_6\"),",
            1,
        )
        sc_text = sc_text.replace(
            "# [K5_NPC_OVERHAUL] fac_kingdom_5 ladies use curated outfits",
            "# [K5_NPC_OVERHAUL] fac_kingdom_5 ladies use curated outfits\n\t\t# [K6_NPC_OVERHAUL] fac_kingdom_6 ladies use curated underworld outfits",
            1,
        )

    # Upgrade script_prsnt_culture_troop_tree to support multi-root K6 (4 undead chains + 3 demon/shadow/golem chains + individual trees)
    old_roots_init = """  #try-else block here to get 'troop-no' (or above) for non-kingdom trees
  (faction_get_slot, ":troop_no", ":culture", slot_faction_tier_1_troop),
  # lowest troop tiers initialization BEGIN 
  (assign, ":root_count", 1),
  (troop_set_slot, "trp_temp_array_a", 1, 1),           # 1 for 1st troop
  (troop_set_slot, "trp_temp_array_b", 1, ":troop_no"), # 1st troop id

  # SnS Gothic Lab: single-root culture troop trees (5 human kingdoms)
  (troop_set_slot, "trp_temp_array_a", 0, ":root_count"), # Number of Lowest Tier Troops
  # lowest troop tiers initialization END """

    new_roots_init = """  #try-else block here to get 'troop-no' (or above) for non-kingdom trees
  # lowest troop tiers initialization BEGIN
  (try_begin),
    (eq, ":culture", "fac_culture_6"),
    # K6 Main View: 4 Core Necropolis Undead Upgrade Trees (16 troops in a 4x4 grid)
    (assign, ":root_count", 4),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_undead1"),
    (troop_set_slot, "trp_temp_array_a", 2, 2), (troop_set_slot, "trp_temp_array_b", 2, "trp_burned1"),
    (troop_set_slot, "trp_temp_array_a", 3, 3), (troop_set_slot, "trp_temp_array_b", 3, "trp_putrid1"),
    (troop_set_slot, "trp_temp_array_a", 4, 4), (troop_set_slot, "trp_temp_array_b", 4, "trp_preserved1"),
  (else_try),
    (eq, ":culture", 100),
    # K6 Construct/Demon/Shadow View: 3 Supernatural Upgrade Trees (8 troops in 3 rows)
    (assign, ":root_count", 3),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_brollachan"),
    (troop_set_slot, "trp_temp_array_a", 2, 2), (troop_set_slot, "trp_temp_array_b", 2, "trp_demon"),
    (troop_set_slot, "trp_temp_array_a", 3, 3), (troop_set_slot, "trp_temp_array_b", 3, "trp_golem"),
  (else_try),
    (eq, ":culture", 101),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_undead1"),
  (else_try),
    (eq, ":culture", 102),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_burned1"),
  (else_try),
    (eq, ":culture", 103),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_putrid1"),
  (else_try),
    (eq, ":culture", 104),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_preserved1"),
  (else_try),
    (eq, ":culture", 105),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_demon"),
  (else_try),
    (eq, ":culture", 106),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_brollachan"),
  (else_try),
    (eq, ":culture", 107),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_golem"),
  (else_try),
    (eq, ":culture", 108),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_farmer"),
  (else_try),
    (eq, ":culture", 109),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_refugee"),
  (else_try),
    (eq, ":culture", 110),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_manhunter"),
  (else_try),
    (faction_get_slot, ":troop_no", ":culture", slot_faction_tier_1_troop),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1),
    (troop_set_slot, "trp_temp_array_b", 1, ":troop_no"),
  (try_end),
  (troop_set_slot, "trp_temp_array_a", 0, ":root_count"), # Number of Lowest Tier Troops
  # lowest troop tiers initialization END """

    if old_roots_init in sc_text:
        sc_text = sc_text.replace(old_roots_init, new_roots_init, 1)

    old_pass2_roots = """  # Pass 2: Top-down assign starting leaf index in trp_temp_array_c[slot + 300] and Y for all leaf nodes
  (troop_set_slot, "trp_temp_array_c", 301, 1),
  (try_begin),
     (troop_slot_ge, "trp_temp_array_a", 0, 2),
     (troop_get_slot, ":root1_leaves", "trp_temp_array_c", 201),
     (store_add, ":root2_leaf_idx", 1, ":root1_leaves"),
     (troop_set_slot, "trp_temp_array_c", 302, ":root2_leaf_idx"),
  (try_end),"""

    new_pass2_roots = """  # Pass 2: Top-down assign starting leaf index in trp_temp_array_c[slot + 300] and Y for all leaf nodes
  (troop_get_slot, ":r_cnt", "trp_temp_array_a", 0),
  (store_add, ":r_end", ":r_cnt", 1),
  (assign, ":acc_leaf_idx", 1),
  (try_for_range, ":r_no", 1, ":r_end"),
     (store_add, ":r_idx_slot", 300, ":r_no"),
     (troop_set_slot, "trp_temp_array_c", ":r_idx_slot", ":acc_leaf_idx"),
     (store_add, ":r_leaf_slot", 200, ":r_no"),
     (troop_get_slot, ":r_leaves", "trp_temp_array_c", ":r_leaf_slot"),
     (val_add, ":acc_leaf_idx", ":r_leaves"),
  (try_end),"""

    if old_pass2_roots in sc_text:
        sc_text = sc_text.replace(old_pass2_roots, new_pass2_roots, 1)

    old_leaf_y = """        (try_begin),
           (eq, ":has_child", 0),
           (store_mul, ":subs", ":cur_leaf_idx", troop_tree_space_y),
           (store_sub, ":pos", working_pos_y + 35, ":subs"),
           (troop_set_slot, "trp_temp_array_c", ":prev_slot", ":pos"),
        (try_end),"""

    new_leaf_y = """        (try_begin),
           (eq, ":has_child", 0),
           (try_begin),
              (ge, ":acc_leaf_idx", 5),
              (store_mul, ":subs", ":cur_leaf_idx", 126),
              (store_sub, ":pos", working_pos_y + 52, ":subs"),
           (else_try),
              (store_mul, ":subs", ":cur_leaf_idx", troop_tree_space_y),
              (store_sub, ":pos", working_pos_y + 35, ":subs"),
           (try_end),
           (troop_set_slot, "trp_temp_array_c", ":prev_slot", ":pos"),
        (try_end),"""

    if old_leaf_y in sc_text:
        sc_text = sc_text.replace(old_leaf_y, new_leaf_y, 1)

    sc_path.write_text(sc_text, encoding="utf-8")
    print("Updated module_scripts.py (fac_culture_6, lady protection, and multi-root Troop Tree Viewer).")

    # 8. Update module_presentations.py so the dropdown includes K1-K6 + SnS Supernatural sub-trees + Neutral/Mercenary trees
    pr_path = MS_DIR / "module_presentations.py"
    pr_text = pr_path.read_text(encoding="utf-8", errors="ignore")

    old_dropdown = """        (try_for_range, ":faction", ":lo_faction", ":hi_faction"),
          (str_store_faction_name, s1, ":faction"),
          (overlay_add_item, "$g_presentation_obj_1", s1),
        (try_end),
        (store_sub, reg12, ":hi_faction", ":lo_faction"),
        (val_clamp, "$g_lab_tree_sel", 0, reg12),
        (overlay_set_val, "$g_presentation_obj_1", "$g_lab_tree_sel"),
        (store_add, "$faction_display", ":lo_faction", "$g_lab_tree_sel"),
        (faction_get_slot, ":culture", "$faction_display", slot_faction_culture),
        (try_begin),
          (le, ":culture", 0),
          (assign, ":culture", "fac_culture_1"),
        (try_end),
        (call_script, "script_prsnt_culture_troop_tree", ":culture"),"""

    new_dropdown = """        (try_for_range, ":faction", ":lo_faction", ":hi_faction"),
          (str_store_faction_name, s1, ":faction"),
          (overlay_add_item, "$g_presentation_obj_1", s1),
        (try_end),
        (overlay_add_item, "$g_presentation_obj_1", "@神秘力量：恶魔/暗影/魔偶三系"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：普通丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：火焚丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：腐烂丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：防腐丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：恶魔与毁灭者"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：暗影造物"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：魔偶与血肉机"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：雇佣平民与民兵"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：难民与女剑士姐妹"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：赏金猎人与猎奴团"),
        (store_sub, ":num_king", ":hi_faction", ":lo_faction"),
        (store_add, reg12, ":num_king", 11),
        (val_clamp, "$g_lab_tree_sel", 0, reg12),
        (overlay_set_val, "$g_presentation_obj_1", "$g_lab_tree_sel"),
        (try_begin),
          (lt, "$g_lab_tree_sel", ":num_king"),
          (store_add, "$faction_display", ":lo_faction", "$g_lab_tree_sel"),
          (faction_get_slot, ":culture", "$faction_display", slot_faction_culture),
          (try_begin),
            (le, ":culture", 0),
            (assign, ":culture", "fac_culture_1"),
          (try_end),
        (else_try),
          (store_sub, ":extra_idx", "$g_lab_tree_sel", ":num_king"),
          (store_add, ":culture", 100, ":extra_idx"),
        (try_end),
        (call_script, "script_prsnt_culture_troop_tree", ":culture"),"""

    if old_dropdown in pr_text:
        pr_text = pr_text.replace(old_dropdown, new_dropdown, 1)
        pr_path.write_text(pr_text, encoding="utf-8")
        print("Updated prsnt_faction_troop_tree in module_presentations.py.")

    # 9. Update languages/cns/factions.csv and languages/cns/troops.csv
    fcsv_path = LAB / "languages/cns/factions.csv"
    if fcsv_path.exists():
        f_lines = fcsv_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        new_f_lines = []
        for ln in f_lines:
            if ln.startswith("fac_kingdom_6|"):
                new_f_lines.append("fac_kingdom_6|神秘力量")
            elif ln.startswith("fac_culture_6|"):
                new_f_lines.append("fac_culture_6|冥府神秘文化")
            elif ln.startswith("fac_undeads|"):
                new_f_lines.append("fac_undeads|冥府亡灵")
            else:
                new_f_lines.append(ln)
        fcsv_path.write_text("\n".join(new_f_lines) + "\n", encoding="utf-8")
        print("Updated languages/cns/factions.csv (fac_kingdom_6 -> 神秘力量).")

    # Load official translations from Carpathian Solid & Shade/languages/cns/troops.csv
    csns_trp_map = {}
    csns_tcsv = CSNS / "languages/cns/troops.csv"
    if csns_tcsv.exists():
        for ln in csns_tcsv.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            if "|" in ln:
                k, v = ln.split("|", 1)
                csns_trp_map[k.strip()] = v.strip()

    # Build K6 & SnS translation updates
    k6_cn_updates = {}
    for sid in APPEND_SUPERNATURAL_IDS + ["kingdom_6_lord", "kingdom_6_pretender"] + [f"knight_6_{n}" for n in range(1, 22)]:
        tk = f"trp_{sid}"
        tk_pl = f"trp_{sid}_pl"
        if tk in csns_trp_map:
            k6_cn_updates[tk] = csns_trp_map[tk]
            k6_cn_updates[tk_pl] = csns_trp_map.get(tk_pl, csns_trp_map[tk])

    # Ladies translations
    lady_cn_names = [
        "冥后珀耳塞福涅", "雕像女神加拉特亚", "忘忧魅魔涅彭忒", "蛇发女妖尤瑞艾莉", "蛇发女妖斯忒诺",
        "灰发女妖彭弗雷多", "灰发女妖埃尼奥", "灰发女妖得诺", "冥界之蛹克律萨利斯", "战死鬼神凯列斯",
        "鬼木树灵德律阿得", "嗜血蛇女拉弥亚", "幽冥魔女喀耳刻", "哀歌亡女丽诺尔", "幽魂贵妇莫蕾拉",
        "夜魇夫人丽姬娅", "惨白淑女贝蕾妮丝", "海葬新娘安娜贝尔", "古墓幽女乌拉露姆", "厄舍幽女玛德琳",
    ]
    for idx_l, cname in enumerate(lady_cn_names, 1):
        k6_cn_updates[f"trp_kingdom_6_lady_{idx_l}"] = cname
        k6_cn_updates[f"trp_kingdom_6_lady_{idx_l}_pl"] = cname

    # Sarranid fallback slot translations (so "萨兰德*" never appears anywhere!)
    sarranid_cn_map = {
        "sarranid_recruit": "冥府不洁者",
        "sarranid_footman": "死灵行尸",
        "sarranid_veteran_footman": "冥府亡魂",
        "sarranid_infantry": "重甲惧妖",
        "sarranid_guard": "深渊残魔",
        "sarranid_skirmisher": "焚化亡魂",
        "sarranid_archer": "腐烂亡魂",
        "sarranid_master_archer": "抗腐亡魂",
        "sarranid_horseman": "怒戟影战士",
        "sarranid_mamluke": "冥府皇家卫士",
        "sarranid_messenger": "焚化惧妖信使",
        "sarranid_deserter": "叛逃侍祭",
        "sarranid_prison_guard": "冥府监狱守卫",
        "sarranid_castle_guard": "冥府城堡守卫",
        "sarranid_townsman": "冥府不洁者",
        "sarranid_townswoman": "冥府钢铁士兵",
        "sarranid_infantry_multiplayer_ai": "重甲惧妖",
        "sarranid_archer_multiplayer_ai": "腐烂亡魂",
        "sarranid_horseman_multiplayer_ai": "怒戟影战士",
    }
    for s_id, cname in sarranid_cn_map.items():
        k6_cn_updates[f"trp_{s_id}"] = cname
        k6_cn_updates[f"trp_{s_id}_pl"] = cname

    lab_tcsv = LAB / "languages/cns/troops.csv"
    t_lines = lab_tcsv.read_text(encoding="utf-8", errors="ignore").splitlines()
    seen_keys = set()
    new_t_lines = []
    for ln in t_lines:
        if "|" in ln:
            k = ln.split("|", 1)[0].strip()
            if k in k6_cn_updates:
                new_t_lines.append(f"{k}|{k6_cn_updates[k]}")
                seen_keys.add(k)
                continue
        new_t_lines.append(ln)
    for k, v in k6_cn_updates.items():
        if k not in seen_keys:
            new_t_lines.append(f"{k}|{v}")
    lab_tcsv.write_text("\n".join(new_t_lines) + "\n", encoding="utf-8")
    print(f"Updated {len(k6_cn_updates)} Chinese translation entries in {lab_tcsv}.")


if __name__ == "__main__":
    main()
