from pathlib import Path
#!/usr/bin/env python3
"""
Aidenn v5.1 Live-Testing Bugfix & UX Overhaul Pipeline:
1. Fix step1_kitbash_mat.brf: append `.dds` to all 21 texture entries (eliminating ALL
   `Couldn't load "Textures/step1_..."` errors) and switch to Linux-safe shaders
   (`standart_shader_skin_nobump_nospec` / `standart_shader_nobump_nospec`) to fix lighting glitches.
2. Fix K3 current t4 boiler clipping (move rear boiler aft of rider saddle).
3. Build `aidenn_k4_o2_boots_geo.brf`: fuse rigged `k4_boot15` (solid dark diving waders) +
   rigged `bw_sp_ashmaker_backpack` (twin oxygen tanks) into ONE multi-submesh foot armor
   (`itm_k4_dunwall_o2_tank_diving_boots`) with ZERO invisible feet!
4. Fix `nord_veteran` (and `nord_prison_guard` / `nord_castle_guard`) naked armor bug by
   replacing broken `inns_pc_mlk_div_armor_*` with solid diving/pressurized armor + O2 boots.
5. Purge neon-green `inns_pc_zona_engineer_*_boots` from ALL Swadia troops, NPCs, and
   `itm_k5_npc_battle_iron_greaves`.
6. Fix K1 T1 `swadian_recruit` missing burning torch (make `itm_k1_inq_burning_torch` sole melee).
7. Visually differentiate K5 Rhodok T3-T5 (6 troops: 巡警 / 看守 / 学者 / 督察).
8. Fix Black Reiters (`mercenary_horseman` & `mercenary_cavalry`) to blackened steel armor +
   unbarded Black Courser (`itm_bandit_horse_b` moved before `ccoop_new_items_end` + Linux skin shader fix).
9. Overhaul `prsnt_game_custom_battle_designer`: replace invisible checkboxes & tiny number boxes
   with visible toggle buttons (`[✓ 启用]` / `[+ 开启]`), per-squad `[-10]` `[+10]` `[+50]` count
   buttons (1..300), global `[全队20]` `[全队50]` `[全队100]` presets, and visible spectator toggle.
10. Upgrade `prsnt_faction_troop_tree`: place Bandits (10) & Mercenaries/Black Reiters right after
    the 6 Kingdoms so every single neutral/bandit troop is 1-4 clicks away.
"""

import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
MS_DIR = LAB_DIR / "module_system"
TOOLS_DIR = LAB_DIR / "tools"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(TOOLS_DIR))
from pack_innsmouth_gear import build_brf, scan_brf_file
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def rename_raw_mesh_block(raw: bytes, new_name: str) -> bytes:
    old_len = struct.unpack_from("<I", raw, 0)[0]
    nb = new_name.encode("latin1")
    return struct.pack("<I", len(nb)) + nb + raw[4 + old_len :]


# ==============================================================================
# 1. FIX step1_kitbash_mat.brf (.dds suffix + Linux-safe shaders) & build_step2_punk_assets.py
# ==============================================================================
def fix_step1_materials():
    print("=== [1/10] Fixing step1_kitbash_mat.brf (.dds suffixes & Linux-safe shaders) ===")
    brf_path = RES_DIR / "step1_kitbash_mat.brf"
    parsed = scan_brf_file(str(brf_path))

    new_tex_entries = []
    seen_tex = set()
    for tname in parsed.get("texture", {}).keys():
        dds_name = tname if tname.lower().endswith(".dds") else f"{tname}.dds"
        if not (TEX_DIR / dds_name).exists():
            print(f"  [WARN] Missing DDS on disk: {dds_name}")
        if dds_name not in seen_tex:
            seen_tex.add(dds_name)
            new_tex_entries.append(make_tex_raw(dds_name))

    new_mat_entries = []
    for mname, md in parsed.get("material", {}).items():
        old_shader = md["shader"]
        da = md["da"]
        # Use clean Linux-safe no-spec diffuse shaders so textures never blow out white/glitched
        is_skin = ("skin" in old_shader.lower()) or mname.endswith("_skin") or any(
            k in mname for k in ("horse", "barding", "roks_pack", "mechwarg", "mechwolf", "spider", "mech2", "automaton4")
        )
        new_shader = "standart_shader_skin_nobump_nospec" if is_skin else "standart_shader_nobump_nospec"
        new_mat_entries.append(make_mat_raw(mname, 0, new_shader, da, "none", "none", "none", "none", spec_coef=8.0, sr=0.25, sg=0.25, sb=0.25))

    build_brf(str(brf_path), [("texture", new_tex_entries), ("material", new_mat_entries)])
    print(f"  Rebuilt step1_kitbash_mat.brf: {len(new_tex_entries)} textures (all .dds), {len(new_mat_entries)} Linux-safe materials.")

    # Also patch build_step2_punk_assets.py so any future rerun preserves `.dds` and clean shaders
    b2_path = TOOLS_DIR / "build_step2_punk_assets.py"
    if b2_path.exists():
        b2_txt = b2_path.read_text(encoding="utf-8")
        b2_txt = b2_txt.replace("make_tex_raw(tname)", 'make_tex_raw(tname + ".dds")')
        b2_txt = b2_txt.replace("make_tex_raw(tn)", 'make_tex_raw(tn + ".dds")')
        b2_path.write_text(b2_txt, encoding="utf-8")
        print("  Patched tools/build_step2_punk_assets.py to append .dds on texture records.")


# ==============================================================================
# 2. FIX horse_bandits_b lowercase DDS & Linux skin shader in wsc_strongholds_mat.brf
# ==============================================================================
def fix_bandit_horse_b_assets():
    print("=== [2/10] Fixing horse_bandits_b lowercase DDS & skin shader ===")
    for base in ["horse_bandits_b", "horse_bandits_normalmap", "horse_bandits_specular"]:
        up = TEX_DIR / f"{base}.DDS"
        lo = TEX_DIR / f"{base}.dds"
        if up.exists() and not lo.exists():
            shutil.copy2(up, lo)
            print(f"  Copied {up.name} -> {lo.name}")

    # Patch horse_bandits_b shader in wsc_strongholds_mat.brf from noskin -> skin
    wsc_mat_path = RES_DIR / "wsc_strongholds_mat.brf"
    raw = wsc_mat_path.read_bytes()
    # Check parsed entry
    parsed = scan_brf_file(str(wsc_mat_path), store_raw=True)
    if "horse_bandits_b" in parsed.get("material", {}):
        md = parsed["material"]["horse_bandits_b"]
        if md["shader"] == "specular_shader_noskin_bump_high":
            old_raw = md["raw"]
            old_sh = struct.pack("<I", len("specular_shader_noskin_bump_high")) + b"specular_shader_noskin_bump_high"
            new_sh = struct.pack("<I", len("specular_shader_skin_bump_high")) + b"specular_shader_skin_bump_high"
            assert old_sh in old_raw, "shader token not found in horse_bandits_b raw"
            new_mraw = old_raw.replace(old_sh, new_sh, 1)
            # Rebuild wsc_strongholds_mat.brf preserving all other entries verbatim
            texs = [v["raw"] if isinstance(v, dict) else (v[-1] if isinstance(v[-1], (bytes, bytearray)) else make_tex_raw(k)) for k, v in parsed.get("texture", {}).items()]
            mats = [new_mraw if k == "horse_bandits_b" else v["raw"] for k, v in parsed.get("material", {}).items()]
            secs = []
            if texs: secs.append(("texture", texs))
            if mats: secs.append(("material", mats))
            build_brf(str(wsc_mat_path), secs)
            print("  Patched horse_bandits_b in wsc_strongholds_mat.brf: noskin -> specular_shader_skin_bump_high")


# ==============================================================================
# 3. BUILD FUSED OXYGEN-TANK BACKPACK + SOLID DIVING BOOTS BRF (ZERO TRANSPARENT FEET)
# ==============================================================================
def build_k4_o2_diving_boots_brf():
    print("=== [3/10] Building aidenn_k4_o2_boots_geo.brf (Oxygen Tank + Solid Diving Boots) ===")
    k4_geo = scan_brf_file(str(RES_DIR / "k4_whaler_gear_geo.brf"), store_raw=True)
    bw_geo = scan_brf_file(str(RES_DIR / "bw_steampunk_gear_geo.brf"), store_raw=True)

    boot_raw = k4_geo["mesh"]["k4_boot15"]["raw"]
    pack_raw = bw_geo["mesh"]["bw_sp_ashmaker_backpack"]["raw"]

    m0 = rename_raw_mesh_block(boot_raw, "k4_dunwall_o2_diving_boots")
    m1 = rename_raw_mesh_block(pack_raw, "k4_dunwall_o2_diving_boots.1")

    out_brf = RES_DIR / "aidenn_k4_o2_boots_geo.brf"
    build_brf(str(out_brf), [("mesh", [m0, m1])])
    print(f"  Created {out_brf.name} ({out_brf.stat().st_size} bytes): rigged k4_boot15 + rigged bw_sp_ashmaker_backpack.")

    # Register in module.ini
    ini_path = LAB_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    if "load_mod_resource = aidenn_k4_o2_boots_geo" not in ini_txt:
        ini_txt = ini_txt.replace(
            "load_mod_resource = aidenn_dac_assets_geo",
            "load_mod_resource = aidenn_dac_assets_geo\nload_mod_resource = aidenn_k4_o2_boots_geo",
        )
        ini_path.write_text(ini_txt, encoding="utf-8")
        print("  Registered load_mod_resource = aidenn_k4_o2_boots_geo in module.ini.")


# ==============================================================================
# 4. UPDATE aidenn_neutral_items.py (add O2 diving boots + salvage bandit_horse_b)
#    & FIX k5_inquisition_items.py (k5_npc_battle_iron_greaves neon green boots)
# ==============================================================================
def update_item_definitions():
    print("=== [4/10] Updating aidenn_neutral_items.py, wsc_town_items.py & k5_inquisition_items.py ===")

    # 4a. Remove bandit_horse_b from wsc_town_items.py so no duplicate
    wsc_path = MS_DIR / "wsc_town_items.py"
    wsc_lines = wsc_path.read_text(encoding="utf-8").splitlines(keepends=True)
    bandit_horse_line = None
    kept_wsc = []
    for ln in wsc_lines:
        if "['bandit_horse_b'," in ln or '["bandit_horse_b",' in ln:
            bandit_horse_line = ln
        else:
            kept_wsc.append(ln)
    if bandit_horse_line is not None:
        wsc_path.write_text("".join(kept_wsc), encoding="utf-8")
        print("  Moved bandit_horse_b out of wsc_town_items.py.")

    # 4b. Append k4_dunwall_o2_tank_diving_boots & bandit_horse_b into aidenn_neutral_items.py
    ani_path = MS_DIR / "aidenn_neutral_items.py"
    ani_txt = ani_path.read_text(encoding="utf-8")

    additions = []
    if '"k4_dunwall_o2_tank_diving_boots"' not in ani_txt and "'k4_dunwall_o2_tank_diving_boots'" not in ani_txt:
        additions.append(
            '  ["k4_dunwall_o2_tank_diving_boots", "[K4/WHALE] Dunwall Pressurized O2-Tank & Diving Waders", '
            '[("k4_dunwall_o2_diving_boots", 0)], itp_merchandise|itp_type_foot_armor|itp_attach_armature, 0, '
            '1150, weight(5.5)|abundance(80)|head_armor(0)|body_armor(12)|leg_armor(34)|difficulty(0), imodbits_plate],\n'
        )
    if '"bandit_horse_b"' not in ani_txt and "'bandit_horse_b'" not in ani_txt:
        additions.append(
            '  ["bandit_horse_b", "Black Reiter Unbarded Courser", [("horse_bandits_b", 0)], '
            'itp_merchandise|itp_type_horse, 0, 1250, '
            'abundance(80)|body_armor(18)|difficulty(3)|horse_speed(44)|horse_maneuver(44)|horse_charge(20)|hit_points(135), '
            'imodbits_horse_basic|imodbit_champion],\n'
        )

    if additions:
        idx = ani_txt.rfind("]")
        ani_txt = ani_txt[:idx] + "".join(additions) + ani_txt[idx:]
        ani_path.write_text(ani_txt, encoding="utf-8")
        print(f"  Added {len(additions)} item(s) to aidenn_neutral_items.py (before ccoop_new_items_end).")

    # 4c. Fix k5_npc_battle_iron_greaves neon-green mesh in k5_inquisition_items.py
    k5_path = MS_DIR / "k5_inquisition_items.py"
    if k5_path.exists():
        k5_txt = k5_path.read_text(encoding="utf-8")
        if "inns_pc_zona_engineer_h_boots" in k5_txt:
            k5_txt = k5_txt.replace("inns_pc_zona_engineer_h_boots", "black_greaves")
            k5_path.write_text(k5_txt, encoding="utf-8")
            print("  Fixed k5_npc_battle_iron_greaves mesh: inns_pc_zona_engineer_h_boots -> black_greaves.")

    # 4d. Ensure batch_equip_troops.py allows itm_bandit_horse_b & itm_k4_dunwall_
    bet_path = TOOLS_DIR / "batch_equip_troops.py"
    bet_txt = bet_path.read_text(encoding="utf-8")
    if '"itm_bandit_horse_b"' not in bet_txt:
        bet_txt = bet_txt.replace('"itm_pirate_",', '"itm_pirate_", "itm_bandit_horse_b",')
        bet_path.write_text(bet_txt, encoding="utf-8")
        print("  Added itm_bandit_horse_b to IMPORTED_ITEM_PREFIXES in batch_equip_troops.py.")


# ==============================================================================
# 5. FIX K3 CURRENT t4 BOILER CLIPPING (shift rear boiler submesh .2 behind saddle)
# ==============================================================================
def fix_k3_current_boiler_clipping():
    print("=== [5/10] Shifting k3_chronomancer_mech_steed_t4.2 rear boiler behind rider saddle ===")
    # Note: we parse vertex positions inside k3_chronomancer_mech_steed_t4.2 and shift Y by -0.34, Z by -0.14
    # so it no longer cuts through the rider's pelvis/back!
    geo_path = RES_DIR / "step1_kitbash_geo.brf"
    parsed = scan_brf_file(str(geo_path), store_raw=True)
    m_dict = parsed.get("mesh", {})
    if "k3_chronomancer_mech_steed_t4.2" not in m_dict:
        print("  [SKIP] k3_chronomancer_mech_steed_t4.2 not found")
        return

    raw = bytearray(m_dict["k3_chronomancer_mech_steed_t4.2"]["raw"])
    # Parse BRF mesh layout up to positions array:
    # str(name), u32(flags), str(mat), u32(num_pos), num_pos * (3 floats x,y,z)
    off = 0
    nlen = struct.unpack_from("<I", raw, off)[0]; off += 4 + nlen
    off += 4  # flags
    mlen = struct.unpack_from("<I", raw, off)[0]; off += 4 + mlen
    num_pos = struct.unpack_from("<I", raw, off)[0]; off += 4
    # Check current max_y
    ys = [struct.unpack_from("<fff", raw, off + i * 12)[1] for i in range(num_pos)]
    if max(ys) > -0.20:
        dy = -0.34
        dz = -0.16
        for i in range(num_pos):
            x, y, z = struct.unpack_from("<fff", raw, off + i * 12)
            struct.pack_into("<fff", raw, off + i * 12, x * 0.90, y + dy, z + dz)
        new_meshes = [
            bytes(raw) if k == "k3_chronomancer_mech_steed_t4.2" else v["raw"]
            for k, v in m_dict.items()
        ]
        build_brf(str(geo_path), [("mesh", new_meshes)])
        print(f"  Shifted k3_chronomancer_mech_steed_t4.2 ({num_pos} verts) by dy={dy}, dz={dz}, sx=0.90 (new max_y={max(ys)+dy:.2f}).")
    else:
        print(f"  Already shifted (max_y={max(ys):.2f}).")


# ==============================================================================
# 6. UPDATE TROOP & NPC SPECS (K4, K1, K5, Black Reiters)
# ==============================================================================
def update_all_troop_specs():
    print("=== [6/10] Updating K4 Nord, K1 Swadia (+NPCs), K5 Rhodok, & Neutral/Bandit specs ===")

    # --- 6a. K4 Nord: fix nord_veteran naked bug + give O2-tank diving boots ---
    nord_path = TOOLS_DIR / "nord_overhaul_spec.json"
    nord = json.loads(nord_path.read_text(encoding="utf-8"))
    nt = nord["troops"]
    # nord_veteran (T5 顿沃深海水压卫士): solid pressurized diving suit + guardian mail + O2-tank boots!
    nt["nord_veteran"]["items"] = [
        "itm_k4_wh_diving_suit",
        "itm_k4_wh_abyssal_guardian_mail",
        "itm_inns_pc_mlk_div_helm_div",
        "itm_inns_pc_mlk_div_helm_horned",
        "itm_k4_wh_hazard_helmet",
        "itm_k4_wh_diving_gloves",
        "itm_k4_dunwall_o2_tank_diving_boots",
        "itm_k4_wh_black_boiler_shield",
        "itm_inns_pc_cb_paladin_shield",
        "itm_k4_wh_abyssal_axe",
        "itm_k4_wh_boarding_pick_1h",
    ]
    nt["nord_prison_guard"]["items"] = [
        "itm_k4_wh_abyssal_guardian_mail",
        "itm_k4_wh_dagon_cultist_knight",
        "itm_inns_pc_mlk_div_helm_horned",
        "itm_k4_wh_nautilus_helm",
        "itm_k4_wh_diving_gloves",
        "itm_k4_dunwall_o2_tank_diving_boots",
        "itm_k4_wh_hull_plank_shield",
        "itm_k4_wh_abyssal_axe",
        "itm_gothic_hv_vampire_bardiche_dg",
    ]
    nt["nord_castle_guard"]["items"] = [
        "itm_k4_wh_diving_suit",
        "itm_k4_wh_abyssal_knight_plate",
        "itm_k4_wh_diving_helmet",
        "itm_inns_pc_mlk_div_helm_div",
        "itm_k4_wh_diving_gloves",
        "itm_k4_dunwall_o2_tank_diving_boots",
        "itm_k4_wh_cthulhu_shield",
        "itm_k4_wh_abyssal_axe",
        "itm_k4_wh_anchor_greataxe",
    ]
    # Remove duplicate sea_raider from nord_overhaul_spec so aidenn_neutral_bandits_spec owns sea_raider cleanly
    if "sea_raider" in nt:
        del nt["sea_raider"]
    nord_path.write_text(json.dumps(nord, ensure_ascii=False, indent=2), encoding="utf-8")
    print("  Updated nord_overhaul_spec.json (fixed nord_veteran/guards naked armor + equipped O2 diving boots).")

    # --- 6b. K1 Swadia: purge neon-green zona_engineer_*_boots + guarantee T1 burning torch ---
    swad_path = TOOLS_DIR / "swadia_overhaul_spec.json"
    swad = json.loads(swad_path.read_text(encoding="utf-8"))
    for tid, cfg in swad["troops"].items():
        new_items = []
        for it in cfg["items"]:
            if it == "itm_inns_pc_zona_engineer_boots":
                rep = "itm_gothic_hv_witchhuntboots"
            elif it == "itm_inns_pc_zona_engineer_h_boots":
                rep = "itm_black_greaves"
            else:
                rep = it
            if rep not in new_items:
                new_items.append(rep)
        cfg["items"] = new_items

    # T1 swadian_recruit: ONLY burning torch as melee weapon so 100% hold burning torches!
    swad["troops"]["swadian_recruit"]["items"] = [
        "itm_k5_inq_ascetic_black_garb",
        "itm_bw_sp_throd_robe_black",
        "itm_k5_inq_puritan_masked_hat_a",
        "itm_gothic_hv_witchhunt",
        "itm_dac_black_hood",
        "itm_light_leather_boots",
        "itm_hunter_boots",
        "itm_k1_inq_burning_torch",
    ]
    # T2 swadian_militia: burning torch as primary 1H + billhook polearm
    swad["troops"]["swadian_militia"]["items"] = [
        "itm_k5_inq_ascetic_black_garb",
        "itm_bw_sp_throd_robe_theocracy",
        "itm_gothic_hv_huntercoat2",
        "itm_k5_inq_puritan_masked_hat_a",
        "itm_gothic_hv_witchhunt",
        "itm_gothic_hv_witchhunt2",
        "itm_hunter_boots",
        "itm_gothic_hv_witchhuntboots",
        "itm_k5_inq_chapel_board_shield",
        "itm_k5_inq_blackwood_pavise",
        "itm_k1_inq_burning_torch",
        "itm_k5_inq_puritan_billhook",
        "itm_k5_inq_salem_halberd_a",
    ]
    swad_path.write_text(json.dumps(swad, ensure_ascii=False, indent=2), encoding="utf-8")
    print("  Updated swadia_overhaul_spec.json (purged neon-green boots + guaranteed K1 T1 burning torch).")

    # Also purge neon-green boots from swadia_npc_overhaul_spec.json
    snpc_path = TOOLS_DIR / "swadia_npc_overhaul_spec.json"
    if snpc_path.exists():
        snpc_txt = snpc_path.read_text(encoding="utf-8")
        snpc_txt = snpc_txt.replace("itm_inns_pc_zona_engineer_h_boots", "itm_black_greaves")
        snpc_txt = snpc_txt.replace("itm_inns_pc_zona_engineer_boots", "itm_gothic_hv_witchhuntboots")
        snpc_path.write_text(snpc_txt, encoding="utf-8")
        print("  Updated swadia_npc_overhaul_spec.json (purged neon-green boots from Swadia NPCs).")

    # --- 6c. K5 Rhodok T3-T5: distinct visual identity across 6 troops (巡警/看守/学者/督察) ---
    rhod_path = TOOLS_DIR / "rhodok_overhaul_spec.json"
    rhod = json.loads(rhod_path.read_text(encoding="utf-8"))
    rt = rhod["troops"]
    # T3 Melee: 街区治安巡警 (Blue mechanic/doctor patrol coat + peaked cap/welder mask + shock baton + riot shield)
    rt["rhodok_trained_spearman"]["items"] = [
        "itm_bw_sp_doctor",
        "itm_inns_bw_mechanic_blue",
        "itm_ve_baf_hat1",
        "itm_inns_bw_welder_mask",
        "itm_inns_bw_upgrade_iron_mask_1",
        "itm_bw_sp_republican_gloves_2",
        "itm_wf_black_boots",
        "itm_swad_baton_shock",
        "itm_swad_riot_shield",
        "itm_inns_bw_shotgun_sawnoff",
        "itm_inns_bw_buckshot_ammo",
    ]
    # T4 Melee: 疯人院防暴看守 (Dominion/Entenaii armored asylum warden coat + armored gas helmet + cane sword + music box + riot shield)
    rt["rhodok_veteran_spearman"]["items"] = [
        "itm_bw_sp_dominion_armour",
        "itm_bw_sp_entenaii_armour",
        "itm_bw_sp_dominion_raider_helmet_gasmask",
        "itm_bw_sp_entenaii_helmet_gas",
        "itm_bw_sp_hazard_gloves",
        "itm_inns_pc_mlk_diving_boots",
        "itm_k5_arkham_cane_sword_sheathed",
        "itm_swad_riot_shield",
        "itm_k5_arkham_clockwork_music_box",
        "itm_k5_arkham_sonic_wave_ammo",
    ]
    # T5 Melee: 阿卡姆首席督察 (Ornate officer armored coat + lord/officer gas helmet + electro blade + riot shield + music box)
    rt["rhodok_sergeant"]["items"] = [
        "itm_bw_sp_entenaii_armour_officer",
        "itm_bw_sp_dominion_armour_officer",
        "itm_bw_sp_entenaii_helmet_lord_gas",
        "itm_bw_sp_dominion_officer_helmet_gasmask",
        "itm_bw_sp_entenaii_gauntlets",
        "itm_bw_sp_vitzland_gauntlets",
        "itm_gothic_hv_witchhuntboots",
        "itm_swad_electro_blade",
        "itm_k5_arkham_cane_sword_sheathed",
        "itm_swad_riot_shield",
        "itm_k5_arkham_clockwork_music_box",
        "itm_k5_arkham_sonic_wave_ammo",
    ]
    # T3 Ranged: 密大外勤调查员 (Steel-blue Collegium greatcoat + Top hat / wide-brimmed hat + repeater rifle, NO riot shield!)
    rt["rhodok_trained_crossbowman"]["items"] = [
        "itm_swad_collegium_greatcoat",
        "itm_bw_sp_entenaii_uniform_noble",
        "itm_ve_civilian_hat3",
        "itm_ve_civilian_hat1",
        "itm_bw_sp_republican_gloves_2",
        "itm_wf_black_boots",
        "itm_inns_be_rifle_winchester_lee",
        "itm_inns_bw_entenaii_shotgun",
        "itm_inns_be_ammo_pistol",
        "itm_k5_arkham_cane_sword_sheathed",
    ]
    # T4 Ranged: 莱顿电弧学者 (EXCLUSIVE Galvanic Leyden-Pack Scholar Coat + Silver-Halide Goggles + Blue Tesla Rifle)
    rt["rhodok_veteran_crossbowman"]["items"] = [
        "itm_k5_arkham_galvanic_scholar_coat",
        "itm_k5_arkham_silver_halide_goggles",
        "itm_bw_sp_goggles_1",
        "itm_bw_sp_hazard_gloves",
        "itm_inns_pc_mlk_diving_boots",
        "itm_k5_arkham_blue_tesla_rifle",
        "itm_swad_arc_metford",
        "itm_swad_plasma_ammo",
        "itm_k5_arkham_cane_sword_sheathed",
    ]
    # T5 Ranged: 特斯拉实验枪兵 (Dark Officer Fusilier Greatcoat + Vintage Goggle-Helm / Gas-Helm + Heavy Arc Rifle & Shotgun)
    rt["rhodok_sharpshooter"]["items"] = [
        "itm_swad_fusilier_greatcoat",
        "itm_bw_sp_entenaii_uniform_officer_2",
        "itm_bw_sp_vintage_helm",
        "itm_bw_sp_entenaii_helmet_3_gas",
        "itm_bw_sp_hazard_gloves",
        "itm_gothic_hv_witchhuntboots",
        "itm_swad_rifle_plasma",
        "itm_swad_plasma_shotgun",
        "itm_k5_arkham_blue_tesla_rifle",
        "itm_swad_plasma_ammo",
        "itm_k5_arkham_cane_sword_sheathed",
    ]
    rhod_path.write_text(json.dumps(rhod, ensure_ascii=False, indent=2), encoding="utf-8")
    print("  Updated rhodok_overhaul_spec.json (distinct T3-T5 silhouettes: 巡警 / 看守 / 督察 vs 调查员 / 学者 / 特斯拉枪兵).")

    # --- 6d. Black Reiters (mercenary_horseman & mercenary_cavalry): blackened armor + unbarded black courser ---
    neu_path = TOOLS_DIR / "aidenn_neutral_bandits_spec.json"
    neu = json.loads(neu_path.read_text(encoding="utf-8"))
    neu["troops"]["mercenary_horseman"]["items"] = [
        "itm_gothic_hv_flintlock_witch",
        "itm_wf_cartridges_5",
        "itm_empire_bastard_sword_a",
        "itm_empire_helm2",
        "itm_bw_sp_candle_outfit_black_2",
        "itm_bw_sp_candle_armour_black",
        "itm_gothic_hv_witchhuntboots",
        "itm_bandit_horse_b",
    ]
    neu["troops"]["mercenary_cavalry"]["items"] = [
        "itm_gothic_hv_dual_witch",
        "itm_wf_cartridges_5",
        "itm_empire_warhammer",
        "itm_empire_bastard_sword_a",
        "itm_bw_sp_candle_armour_black",
        "itm_gothic_hv_vampire_armor",
        "itm_empire_helm2",
        "itm_bw_sp_vitzland_gauntlets",
        "itm_black_greaves",
        "itm_bandit_horse_b",
    ]
    neu_path.write_text(json.dumps(neu, ensure_ascii=False, indent=2), encoding="utf-8")
    print("  Updated aidenn_neutral_bandits_spec.json (Black Reiters now wear blackened cuirasses on unbarded Black Coursers).")


# ==============================================================================
# 7. OVERHAUL prsnt_game_custom_battle_designer (Visible Buttons + Easy Troop Counts!)
# ==============================================================================
def upgrade_custom_battle_designer():
    print("=== [7/10] Upgrading prsnt_game_custom_battle_designer (visible toggle & count buttons) ===")
    pres_path = MS_DIR / "module_presentations.py"
    txt = pres_path.read_text(encoding="utf-8")

    # Locate prsnt_game_custom_battle_designer block
    start_marker = '  ("game_custom_battle_designer", prsntf_manual_end_only, mesh_load_window, ['
    end_marker = '  ("game_multiplayer_admin_panel",'
    s_idx = txt.find(start_marker)
    e_idx = txt.find(end_marker)
    assert s_idx != -1 and e_idx != -1, "Could not find game_custom_battle_designer boundaries"

    def make_squad_load_block(col_label: str, tag: str, is_enemy: bool) -> str:
        color_line = '      (overlay_set_color, reg0, 0xFFAA1111),\n' if is_enemy else ''
        return f'''      # === SQUAD {tag.upper()} ===
      (val_add, ":col_x", ":col_step"),
      (create_text_overlay, reg0, "@{col_label}", tf_center_justify),
{color_line}      (position_set_x, pos1, ":col_x"),
      (position_set_y, pos1, ":y_title"),
      (overlay_set_position, reg0, pos1),

      (try_begin),
        (eq, "$g_test_battle_{tag}_on", 1),
        (create_game_button_overlay, "$g_cb_obj_{tag}_chk", "@[✓ 启用]"),
      (else_try),
        (create_game_button_overlay, "$g_cb_obj_{tag}_chk", "@[+ 开启]"),
      (try_end),
      (position_set_x, pos1, 96),
      (position_set_y, pos1, 24),
      (overlay_set_size, "$g_cb_obj_{tag}_chk", pos1),
      (position_set_x, pos1, ":col_x"),
      (position_set_y, pos1, ":y_toggle"),
      (overlay_set_position, "$g_cb_obj_{tag}_chk", pos1),

      (try_begin),
        (eq, "$g_test_battle_{tag}_on", 1),
        (create_combo_button_overlay, "$g_cb_obj_{tag}_fac"),
        (position_set_x, pos1, 500),
        (position_set_y, pos1, 760),
        (overlay_set_size, "$g_cb_obj_{tag}_fac", pos1),
        (position_set_x, pos1, ":col_x"),
        (position_set_y, pos1, ":y_fac"),
        (overlay_set_position, "$g_cb_obj_{tag}_fac", pos1),
        (call_script, "script_destiny_cb_add_group_names_to_combo", "$g_cb_obj_{tag}_fac"),
        (overlay_set_val, "$g_cb_obj_{tag}_fac", "$g_test_battle_{tag}_grp"),

        (create_combo_button_overlay, "$g_cb_obj_{tag}_trp"),
        (position_set_x, pos1, 500),
        (position_set_y, pos1, 760),
        (overlay_set_size, "$g_cb_obj_{tag}_trp", pos1),
        (position_set_x, pos1, ":col_x"),
        (position_set_y, pos1, ":y_trp"),
        (overlay_set_position, "$g_cb_obj_{tag}_trp", pos1),
        (call_script, "script_destiny_cb_populate_troop_combo", "$g_cb_obj_{tag}_trp", "$g_test_battle_{tag}_grp", 0, "$g_test_battle_{tag}_idx"),
        (assign, "$g_test_battle_{tag}_tid", reg0),
        (assign, "$g_test_battle_{tag}_idx", reg1),

        (assign, reg1, "$g_test_battle_{tag}_num"),
        (create_text_overlay, reg0, "@人数: {{reg1}}", tf_center_justify),
        (overlay_set_color, reg0, 0xFF1A120B),
        (position_set_x, pos1, ":col_x"),
        (position_set_y, pos1, ":y_num_lbl"),
        (overlay_set_position, reg0, pos1),

        (store_sub, ":bx1", ":col_x", 42),
        (create_game_button_overlay, "$g_cb_obj_{tag}_m10", "@-10"),
        (position_set_x, pos1, 38),
        (position_set_y, pos1, 22),
        (overlay_set_size, "$g_cb_obj_{tag}_m10", pos1),
        (position_set_x, pos1, ":bx1"),
        (position_set_y, pos1, ":y_num_btn"),
        (overlay_set_position, "$g_cb_obj_{tag}_m10", pos1),

        (create_game_button_overlay, "$g_cb_obj_{tag}_p10", "@+10"),
        (position_set_x, pos1, 38),
        (position_set_y, pos1, 22),
        (overlay_set_size, "$g_cb_obj_{tag}_p10", pos1),
        (position_set_x, pos1, ":col_x"),
        (position_set_y, pos1, ":y_num_btn"),
        (overlay_set_position, "$g_cb_obj_{tag}_p10", pos1),

        (store_add, ":bx3", ":col_x", 42),
        (create_game_button_overlay, "$g_cb_obj_{tag}_p50", "@+50"),
        (position_set_x, pos1, 38),
        (position_set_y, pos1, 22),
        (overlay_set_size, "$g_cb_obj_{tag}_p50", pos1),
        (position_set_x, pos1, ":bx3"),
        (position_set_y, pos1, ":y_num_btn"),
        (overlay_set_position, "$g_cb_obj_{tag}_p50", pos1),

        (store_sub, ":card_x", ":col_x", 92),
        (call_script, "script_destiny_cb_draw_troop_card", "$g_test_battle_{tag}_tid", ":card_x", ":y_card"),
      (else_try),
        (assign, "$g_cb_obj_{tag}_fac", -1),
        (assign, "$g_cb_obj_{tag}_trp", -1),
        (assign, "$g_cb_obj_{tag}_m10", -1),
        (assign, "$g_cb_obj_{tag}_p10", -1),
        (assign, "$g_cb_obj_{tag}_p50", -1),
      (try_end),
'''

    def make_squad_event_block(tag: str) -> str:
        return f'''      (else_try),
        (eq, ":object", "$g_cb_obj_{tag}_chk"),
        (store_sub, "$g_test_battle_{tag}_on", 1, "$g_test_battle_{tag}_on"),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_{tag}_fac"),
        (assign, "$g_test_battle_{tag}_grp", ":value"),
        (assign, "$g_test_battle_{tag}_idx", 0),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_{tag}_trp"),
        (assign, "$g_test_battle_{tag}_idx", ":value"),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_{tag}_m10"),
        (val_sub, "$g_test_battle_{tag}_num", 10),
        (val_clamp, "$g_test_battle_{tag}_num", 1, 301),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_{tag}_p10"),
        (val_add, "$g_test_battle_{tag}_num", 10),
        (val_clamp, "$g_test_battle_{tag}_num", 1, 301),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_{tag}_p50"),
        (val_add, "$g_test_battle_{tag}_num", 50),
        (val_clamp, "$g_test_battle_{tag}_num", 1, 301),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
'''

    squads_load = (
        make_squad_load_block("我方一队", "a1", False)
        + make_squad_load_block("我方二队", "a2", False)
        + make_squad_load_block("我方三队", "a3", False)
        + make_squad_load_block("敌方一队", "e1", True)
        + make_squad_load_block("敌方二队", "e2", True)
        + make_squad_load_block("敌方三队", "e3", True)
    )
    squads_events = "".join(make_squad_event_block(t) for t in ("a1", "a2", "a3", "e1", "e2", "e3"))

    new_prsnt = f'''  ("game_custom_battle_designer", prsntf_manual_end_only, mesh_load_window, [
    (ti_on_presentation_load,
     [(set_fixed_point_multiplier, 1000),

      # Initialize defaults only once
      (try_begin),
        (eq, "$g_destiny_cb_inited", 0),
        (assign, "$g_destiny_cb_inited", 1),
        (assign, "$g_test_battle_player_grp", 0),
        (assign, "$g_test_battle_player_idx", 0),
        (assign, "$g_test_battle_a1_on", 1),
        (assign, "$g_test_battle_a1_grp", 0),
        (assign, "$g_test_battle_a1_idx", 9),
        (assign, "$g_test_battle_a1_num", 30),
        (assign, "$g_test_battle_a2_on", 0),
        (assign, "$g_test_battle_a2_grp", 0),
        (assign, "$g_test_battle_a2_idx", 7),
        (assign, "$g_test_battle_a2_num", 30),
        (assign, "$g_test_battle_a3_on", 0),
        (assign, "$g_test_battle_a3_grp", 0),
        (assign, "$g_test_battle_a3_idx", 4),
        (assign, "$g_test_battle_a3_num", 30),
        (assign, "$g_test_battle_e1_on", 1),
        (assign, "$g_test_battle_e1_grp", 4),
        (assign, "$g_test_battle_e1_idx", 8),
        (assign, "$g_test_battle_e1_num", 30),
        (assign, "$g_test_battle_e2_on", 0),
        (assign, "$g_test_battle_e2_grp", 4),
        (assign, "$g_test_battle_e2_idx", 4),
        (assign, "$g_test_battle_e2_num", 30),
        (assign, "$g_test_battle_e3_on", 0),
        (assign, "$g_test_battle_e3_grp", 6),
        (assign, "$g_test_battle_e3_idx", 0),
        (assign, "$g_test_battle_e3_num", 30),
        (assign, "$g_test_battle_scene_idx", 0),
        (assign, "$g_test_battle_spectator_mode", 0),
      (try_end),

      # Header banner
      (create_text_overlay, reg0, "@SnS 艾登实验台 · 全兵种自由编组对战测试器（支持 3v3 多队混编，单队最高 300 人）", tf_center_justify),
      (position_set_x, pos1, 500),
      (position_set_y, pos1, 720),
      (overlay_set_position, reg0, pos1),
      (position_set_x, pos1, 900),
      (position_set_y, pos1, 900),
      (overlay_set_size, reg0, pos1),

      # Layout constants (7 columns across 1000x750)
      (assign, ":col_x", 92),
      (assign, ":col_step", 136),
      (assign, ":y_title", 688),
      (assign, ":y_toggle", 654),
      (assign, ":y_fac", 614),
      (assign, ":y_trp", 576),
      (assign, ":y_num_lbl", 542),
      (assign, ":y_num_btn", 514),
      (assign, ":y_card", 285),

      # === COL 0: PLAYER COMMANDER ===
      (create_text_overlay, reg0, "@玩家指挥官", tf_center_justify),
      (position_set_x, pos1, ":col_x"),
      (position_set_y, pos1, ":y_title"),
      (overlay_set_position, reg0, pos1),

      (create_combo_button_overlay, "$g_cb_obj_p_fac"),
      (position_set_x, pos1, 500),
      (position_set_y, pos1, 760),
      (overlay_set_size, "$g_cb_obj_p_fac", pos1),
      (position_set_x, pos1, ":col_x"),
      (position_set_y, pos1, ":y_fac"),
      (overlay_set_position, "$g_cb_obj_p_fac", pos1),
      (call_script, "script_destiny_cb_add_group_names_to_combo", "$g_cb_obj_p_fac"),
      (overlay_set_val, "$g_cb_obj_p_fac", "$g_test_battle_player_grp"),

      (create_combo_button_overlay, "$g_cb_obj_p_trp"),
      (position_set_x, pos1, 500),
      (position_set_y, pos1, 760),
      (overlay_set_size, "$g_cb_obj_p_trp", pos1),
      (position_set_x, pos1, ":col_x"),
      (position_set_y, pos1, ":y_trp"),
      (overlay_set_position, "$g_cb_obj_p_trp", pos1),
      (call_script, "script_destiny_cb_populate_troop_combo", "$g_cb_obj_p_trp", "$g_test_battle_player_grp", 1, "$g_test_battle_player_idx"),
      (assign, "$g_test_battle_player_tid", reg0),
      (assign, "$g_test_battle_player_idx", reg1),

      (store_sub, ":card_x", ":col_x", 92),
      (call_script, "script_destiny_cb_draw_troop_card", "$g_test_battle_player_tid", ":card_x", ":y_card"),

{squads_load}
      # === BOTTOM CONTROLS: SPECTATOR TOGGLE + GLOBAL SIZE PRESETS + SCENE SELECTOR + START / BACK ===
      (try_begin),
        (eq, "$g_test_battle_spectator_mode", 1),
        (create_game_button_overlay, "$g_cb_obj_spec_chk", "@观战模式: 开 (纯AI对决)"),
      (else_try),
        (create_game_button_overlay, "$g_cb_obj_spec_chk", "@观战模式: 关 (亲自参战)"),
      (try_end),
      (position_set_x, pos1, 210),
      (position_set_y, pos1, 30),
      (overlay_set_size, "$g_cb_obj_spec_chk", pos1),
      (position_set_x, pos1, 130),
      (position_set_y, pos1, 72),
      (overlay_set_position, "$g_cb_obj_spec_chk", pos1),

      # Quick global troop count presets
      (create_game_button_overlay, "$g_cb_obj_all20", "@全队20人"),
      (position_set_x, pos1, 84),
      (position_set_y, pos1, 26),
      (overlay_set_size, "$g_cb_obj_all20", pos1),
      (position_set_x, pos1, 68),
      (position_set_y, pos1, 26),
      (overlay_set_position, "$g_cb_obj_all20", pos1),

      (create_game_button_overlay, "$g_cb_obj_all50", "@全队50人"),
      (position_set_x, pos1, 84),
      (position_set_y, pos1, 26),
      (overlay_set_size, "$g_cb_obj_all50", pos1),
      (position_set_x, pos1, 158),
      (position_set_y, pos1, 26),
      (overlay_set_position, "$g_cb_obj_all50", pos1),

      (create_game_button_overlay, "$g_cb_obj_all100", "@全队100人"),
      (position_set_x, pos1, 90),
      (position_set_y, pos1, 26),
      (overlay_set_size, "$g_cb_obj_all100", pos1),
      (position_set_x, pos1, 250),
      (position_set_y, pos1, 26),
      (overlay_set_position, "$g_cb_obj_all100", pos1),

      (create_text_overlay, reg0, "@选择测试战场（战场内按 F9 看实时战况，按 Tab 随时结算）", tf_center_justify),
      (position_set_x, pos1, 610),
      (position_set_y, pos1, 108),
      (overlay_set_position, reg0, pos1),
      (position_set_x, pos1, 850),
      (position_set_y, pos1, 850),
      (overlay_set_size, reg0, pos1),

      (create_combo_label_overlay, "$g_cb_obj_scene"),
      (position_set_x, pos1, 900),
      (position_set_y, pos1, 780),
      (overlay_set_size, "$g_cb_obj_scene", pos1),
      (position_set_x, pos1, 610),
      (position_set_y, pos1, 74),
      (overlay_set_position, "$g_cb_obj_scene", pos1),
      (overlay_add_item, "$g_cb_obj_scene", "@开阔平原（190m 标准对射/冲锋）"),
      (overlay_add_item, "$g_cb_obj_scene", "@极近距白刃场（65m 肉搏/喷火/霰弹）"),
      (overlay_add_item, "$g_cb_obj_scene", "@超远距狙击场（320m 沙普斯/特斯拉测试）"),
      (overlay_add_item, "$g_cb_obj_scene", "@荒原戈壁（190m 怪奇西部沙地）"),
      (overlay_add_item, "$g_cb_obj_scene", "@黑森密林（160m 审判庭林地伏击）"),
      (overlay_add_item, "$g_cb_obj_scene", "@西伯利亚雪原（180m 红死病冻土）"),
      (overlay_add_item, "$g_cb_obj_scene", "@高地峡谷（180m 山地起伏）"),
      (overlay_add_item, "$g_cb_obj_scene", "@苍白荒原（200m 亡灵大草原）"),
      (overlay_set_val, "$g_cb_obj_scene", "$g_test_battle_scene_idx"),

      (create_game_button_overlay, "$g_cb_obj_start", "@进入战场"),
      (position_set_x, pos1, 150),
      (position_set_y, pos1, 34),
      (overlay_set_size, "$g_cb_obj_start", pos1),
      (position_set_x, pos1, 520),
      (position_set_y, pos1, 24),
      (overlay_set_position, "$g_cb_obj_start", pos1),

      (create_game_button_overlay, "$g_cb_obj_back", "@返回主菜单"),
      (position_set_x, pos1, 150),
      (position_set_y, pos1, 34),
      (overlay_set_size, "$g_cb_obj_back", pos1),
      (position_set_x, pos1, 690),
      (position_set_y, pos1, 24),
      (overlay_set_position, "$g_cb_obj_back", pos1),

      (presentation_set_duration, 999999),
     ]),

    (ti_on_presentation_event_state_change,
     [(store_trigger_param_1, ":object"),
      (store_trigger_param_2, ":value"),
      (try_begin),
        (eq, ":object", "$g_cb_obj_scene"),
        (assign, "$g_test_battle_scene_idx", ":value"),
      (else_try),
        (eq, ":object", "$g_cb_obj_spec_chk"),
        (store_sub, "$g_test_battle_spectator_mode", 1, "$g_test_battle_spectator_mode"),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_all20"),
        (assign, "$g_test_battle_a1_num", 20), (assign, "$g_test_battle_a2_num", 20), (assign, "$g_test_battle_a3_num", 20),
        (assign, "$g_test_battle_e1_num", 20), (assign, "$g_test_battle_e2_num", 20), (assign, "$g_test_battle_e3_num", 20),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_all50"),
        (assign, "$g_test_battle_a1_num", 50), (assign, "$g_test_battle_a2_num", 50), (assign, "$g_test_battle_a3_num", 50),
        (assign, "$g_test_battle_e1_num", 50), (assign, "$g_test_battle_e2_num", 50), (assign, "$g_test_battle_e3_num", 50),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_all100"),
        (assign, "$g_test_battle_a1_num", 100), (assign, "$g_test_battle_a2_num", 100), (assign, "$g_test_battle_a3_num", 100),
        (assign, "$g_test_battle_e1_num", 100), (assign, "$g_test_battle_e2_num", 100), (assign, "$g_test_battle_e3_num", 100),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_back"),
        (presentation_set_duration, 0),
      (else_try),
        (eq, ":object", "$g_cb_obj_start"),
        (store_add, ":scene_no", "scn_qb_battle_plain", "$g_test_battle_scene_idx"),
        (modify_visitors_at_site, ":scene_no"),
        (reset_visitors),
        (try_begin),
          (eq, "$g_test_battle_a1_on", 1),
          (set_visitors, 1, "$g_test_battle_a1_tid", "$g_test_battle_a1_num"),
        (try_end),
        (try_begin),
          (eq, "$g_test_battle_a2_on", 1),
          (set_visitors, 1, "$g_test_battle_a2_tid", "$g_test_battle_a2_num"),
        (try_end),
        (try_begin),
          (eq, "$g_test_battle_a3_on", 1),
          (set_visitors, 1, "$g_test_battle_a3_tid", "$g_test_battle_a3_num"),
        (try_end),
        (try_begin),
          (eq, "$g_test_battle_e1_on", 1),
          (set_visitors, 2, "$g_test_battle_e1_tid", "$g_test_battle_e1_num"),
        (try_end),
        (try_begin),
          (eq, "$g_test_battle_e2_on", 1),
          (set_visitors, 2, "$g_test_battle_e2_tid", "$g_test_battle_e2_num"),
        (try_end),
        (try_begin),
          (eq, "$g_test_battle_e3_on", 1),
          (set_visitors, 2, "$g_test_battle_e3_tid", "$g_test_battle_e3_num"),
        (try_end),
        (set_player_troop, "$g_test_battle_player_tid"),
        (try_begin),
          (eq, "$g_test_battle_spectator_mode", 1),
          (set_visitor, 0, "$g_test_battle_player_tid"),
        (else_try),
          (set_visitor, 1, "$g_test_battle_player_tid"),
        (try_end),
        (set_jump_mission, "mt_test_battle_01"),
        (jump_to_scene, ":scene_no"),
        (jump_to_menu, "mnu_custom_battle_end"),
        (change_screen_mission),
        (presentation_set_duration, 0),
      (else_try),
        (eq, ":object", "$g_cb_obj_p_fac"),
        (assign, "$g_test_battle_player_grp", ":value"),
        (assign, "$g_test_battle_player_idx", 0),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
      (else_try),
        (eq, ":object", "$g_cb_obj_p_trp"),
        (assign, "$g_test_battle_player_idx", ":value"),
        (presentation_set_duration, 0),
        (start_presentation, "prsnt_game_custom_battle_designer"),
{squads_events}      (try_end),
     ]),
    ]),

'''
    txt = txt[:s_idx] + new_prsnt + txt[e_idx:]
    pres_path.write_text(txt, encoding="utf-8")
    print("  Upgraded prsnt_game_custom_battle_designer cleanly.")


# ==============================================================================
# 8. UPGRADE prsnt_faction_troop_tree (Bandits & Mercenaries/Black Reiters right after K6!)
# ==============================================================================
def upgrade_troop_tree_viewer():
    print("=== [8/10] Upgrading prsnt_faction_troop_tree & script_prsnt_culture_troop_tree ===")
    pres_path = MS_DIR / "module_presentations.py"
    ptxt = pres_path.read_text(encoding="utf-8")

    old_block = '''        (overlay_add_item, "$g_presentation_obj_1", "@神秘力量：恶魔/暗影/魔偶三系"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：普通丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：火焚丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：腐烂丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：防腐丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：恶魔与毁灭者"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：暗影造物"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：魔偶与血肉机"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：雇佣平民、屠夫与民兵"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：难民、奴隶女孩与女剑士"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：赏金猎人与猎奴团"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 黑魔法教团首领与独立魔偶 (17)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 人类猎魔精英、感染者与宿敌 (17)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 超自然野怪、付丧神与世界Boss (19)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 支线强敌：厄舍林与物物交易镇 (20)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 异界传奇强敌与神话实体 (16)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 妖精领域梦魇军团 (20)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 废弃彩蛋：人偶师安德烈 6 阶 (6)"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：卡拉迪亚原版各地区强盗 (10)"),
        (store_sub, ":num_king", ":hi_faction", ":lo_faction"),
        (store_add, reg12, ":num_king", 19),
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
        (try_end),'''

    new_block = '''        (overlay_add_item, "$g_presentation_obj_1", "@中立：艾登大陆各地区强盗 (10)"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：雇佣兵团（市民→双饷兵/黑骑手）"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：农夫、屠夫与赏金猎奴团"),
        (overlay_add_item, "$g_presentation_obj_1", "@中立：难民、奴隶女孩与女剑士"),
        (overlay_add_item, "$g_presentation_obj_1", "@神秘力量：恶魔/暗影/魔偶三系"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：普通丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：火焚丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：腐烂丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：防腐丧尸"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：恶魔与毁灭者"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：暗影造物"),
        (overlay_add_item, "$g_presentation_obj_1", "@死灵分系：魔偶与血肉机"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 黑魔法教团首领与独立魔偶 (17)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 人类猎魔精英、感染者与宿敌 (17)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 超自然野怪、付丧神与世界Boss (19)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 支线强敌：厄舍林与物物交易镇 (20)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 异界传奇强敌与神话实体 (16)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 妖精领域梦魇军团 (20)"),
        (overlay_add_item, "$g_presentation_obj_1", "@SnS 废弃彩蛋：人偶师安德烈 6 阶 (6)"),
        (store_sub, ":num_king", ":hi_faction", ":lo_faction"),
        (store_add, reg12, ":num_king", 19),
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
          (try_begin),
            (eq, ":extra_idx", 0), (assign, ":culture", 118),
          (else_try),
            (eq, ":extra_idx", 1), (assign, ":culture", 108),
          (else_try),
            (eq, ":extra_idx", 2), (assign, ":culture", 110),
          (else_try),
            (eq, ":extra_idx", 3), (assign, ":culture", 109),
          (else_try),
            (lt, ":extra_idx", 12),
            (store_add, ":culture", 96, ":extra_idx"), # 4..11 -> 100..107
          (else_try),
            (store_add, ":culture", 99, ":extra_idx"), # 12..18 -> 111..117
          (try_end),
        (try_end),'''

    if old_block in ptxt:
        ptxt = ptxt.replace(old_block, new_block, 1)
        pres_path.write_text(ptxt, encoding="utf-8")
        print("  Reordered prsnt_faction_troop_tree dropdown: Bandits & Mercenaries now right after K6!")
    else:
        print("  [INFO] prsnt_faction_troop_tree dropdown already updated or pattern differed.")

    # Update culture 108 & 110 in module_scripts.py so townsman->watchman->mercenaries/black reiters & farmer->butcher+manhunter all show!
    scr_path = MS_DIR / "module_scripts.py"
    stxt = scr_path.read_text(encoding="utf-8")
    old_c108 = '''  (else_try),
    (eq, ":culture", 108),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_farmer"),'''
    new_c108 = '''  (else_try),
    (eq, ":culture", 108),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_townsman"),'''
    if old_c108 in stxt:
        stxt = stxt.replace(old_c108, new_c108, 1)
        print("  Updated culture 108 root: trp_townsman (displays full Mercenary / Doppelsoldner / Black Reiter tree!).")

    old_c110 = '''  (else_try),
    (eq, ":culture", 110),
    (assign, ":root_count", 1),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_manhunter"),'''
    new_c110 = '''  (else_try),
    (eq, ":culture", 110),
    (assign, ":root_count", 2),
    (troop_set_slot, "trp_temp_array_a", 1, 1), (troop_set_slot, "trp_temp_array_b", 1, "trp_manhunter"),
    (troop_set_slot, "trp_temp_array_a", 2, 2), (troop_set_slot, "trp_temp_array_b", 2, "trp_farmer"),'''
    if old_c110 in stxt:
        stxt = stxt.replace(old_c110, new_c110, 1)
        print("  Updated culture 110 roots: trp_manhunter + trp_farmer (displays Manhunter + Farmer/Butcher!).")
    scr_path.write_text(stxt, encoding="utf-8")


# ==============================================================================
# 9. APPLY ALL TROOP & NPC SPECS + FULL COMPILE & VERIFY
# ==============================================================================
def apply_and_compile():
    print("=== [9/10] Re-exporting ID_items & applying updated troop/NPC specs ===")
    subprocess.run(["python3", "process_items.py"], cwd=str(MS_DIR), check=True)
    for spec in [
        "nord_overhaul_spec.json",
        "swadia_overhaul_spec.json",
        "swadia_npc_overhaul_spec.json",
        "rhodok_overhaul_spec.json",
        "aidenn_neutral_bandits_spec.json",
    ]:
        print(f"  Applying {spec} ...")
        subprocess.run(
            ["python3", str(TOOLS_DIR / "batch_equip_troops.py"), "apply", str(TOOLS_DIR / spec)],
            cwd=str(LAB_DIR),
            check=True,
        )

    print("=== [10/10] Running full build_lab.sh + auditing ALL 6 troop specs ===")
    subprocess.run(["bash", "build_lab.sh"], cwd=str(LAB_DIR), check=True)
    for spec in [
        "swadia_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "khergit_overhaul_spec.json",
        "nord_overhaul_spec.json",
        "rhodok_overhaul_spec.json",
        "aidenn_neutral_bandits_spec.json",
    ]:
        print(f"  Verifying {spec} ...")
        subprocess.run(
            ["python3", str(TOOLS_DIR / "batch_equip_troops.py"), "verify", str(TOOLS_DIR / spec)],
            cwd=str(LAB_DIR),
            check=True,
        )


if __name__ == "__main__":
    fix_step1_materials()
    fix_bandit_horse_b_assets()
    build_k4_o2_diving_boots_brf()
    update_item_definitions()
    fix_k3_current_boiler_clipping()
    update_all_troop_specs()
    upgrade_custom_battle_designer()
    upgrade_troop_tree_viewer()
    apply_and_compile()
    print("=== ALL v5.1 LIVE BUGFIXES COMPLETED & VERIFIED ===")
