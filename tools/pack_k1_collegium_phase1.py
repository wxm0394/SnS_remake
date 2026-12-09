#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
K1 Collegium Phase 1 Asset Packer (v2) for SnS_remake Lab Item Viewer.

Packs:
  A. 5 Custom / Special Phase 1 Assets:
      1. k1_col_king_crown_helm   : [K1/COL] Royal Clockwork Crowned Burgonet (UV fixed + open face visible!)
      2. k1_col_steam_polehammer  : [K1/COL] Collegium Steam-Piston Polehammer (UV fixed + itc_guandao horseback swing!)
      3. k1_col_pressure_gauge    : [K1/COL] Victorian Brass Steam Pressure Gauge (user pressuregauge.blend + 3D needle!)
      4. k1_col_brunton_traveller : [K1/COL] Brunton's Mechanical Traveller I (full 2m legs, front shoulder bones 9/14,
                                    zero hip detach, hyper-detailed steampunk boiler/gears/accumulators/piping/3 gauges,
                                    rear smokestack steam across ALL outdoor scenes!)
      5. k1_col_tear_gas_bomb     : [K1/COL] Collegium Lachrymator Tear-Gas Grenade (uses idle `grenade` mesh + gas_type=6:
                                    compact 3m cloud, 7s duration, tiny 1-2 HP damage, REPEATED full-body stagger every 1s
                                    on unmasked enemies until gas dissipates!)
  B. 19 Curated World of Vasnar Mad-Scientist / Mechanist / Apprentice Outfits:
      - Includes Vasnar #1622 Scholar's Garb (`itm_micolash`) & #220 Leather Boots (`itm_leather_boots`, zero clipping!)
"""
import json
import os
import re
import shutil
import struct
import sys
from pathlib import Path

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
VASNAR_DIR = os.path.join(GAME_DIR, "Modules", "World of Vasnar")
CACHE_DIR = os.path.join(LAB_DIR, "tools", "phase1_cache")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from pack_innsmouth_gear import (
    encode_stats_expr,
    get_mesh_rig_and_tail,
    index_mod_brfs,
    load_core_shaders,
    md5_file,
    parse_item_kinds,
    safe_shader,
    sibling_bases,
)

TAG = "[K1/COL]"
PREFIX = "k1_col_"
OUTPUT_BRFS = ("k1_collegium_phase1_mat.brf", "k1_collegium_phase1_geo.brf")

# 19 Curated World of Vasnar Mad-Scientist / Mechanist / Apprentice items
VASNAR_CURATED_ITEMS = [
    # T5 Mad Scientist / Mechanist Gear
    ("itm_alchemist_power_armor",        "Mechanist Geist-Powered Armor"),
    ("itm_alchemist_helmet",             "Mechanist Respirator Helmet"),
    ("itm_alchemist_helmet_nomask",      "Mechanist Open-Face Helmet"),
    ("itm_alchemist_boots",              "Mechanist Iron Greaves"),
    ("itm_geienhoff_alchemist",          "Geienhoff Alchemist Armor"),
    ("itm_geienhoff_alchemist_helmet",   "Geienhoff Alchemist Helmet"),
    ("itm_alchemist_armor",              "Collegium Alchemist Plate"),
    ("itm_alchemist_robe_3",             "Mad Scientist Lab Coat & Apron"),
    ("itm_alchemist_apron",              "Workshop Alchemist Garb"),
    ("itm_micolash",                     "Mechanist Scholar's Garb"),          # Vasnar #1622
    ("itm_leather_boots",                "Collegium Workshop Leather Boots"),  # Vasnar #220 (zero-clipping!)
    ("itm_accessory_5",                  "Brass Steam Goggles (Type A)"),
    ("itm_accessory_7",                  "Brass Steam Goggles (Type B)"),
    ("itm_research_hall_mask",           "Research Hall Doctor Mask"),
    # T4 Apprentice / Scout Dragoon Gear
    ("itm_rebel_coat_sapper",            "Apprentice Sapper Coat & Apron"),
    ("itm_leather_apron",                "Apprentice Leather Apron"),
    ("itm_steam_punk_sloppy_trench_coat", "Steampunk Scout Trench Coat"),
    ("itm_steam_leather_trench",         "Steampunk Long Leather Coat"),
    ("itm_sayazn_tophat_mask",           "Steampunk Tophat & Respirator"),
]


def make_tex_raw(name, flags=0):
    return pack_tag(name) + struct.pack("<I", flags)


def make_mat_raw(name, flags, shader, da, db="none", bu="none", en="none", sp="none",
                 spec_coef=18.0, sr=0.65, sg=0.62, sb=0.55):
    tail16 = struct.pack("<4f", spec_coef, sr, sg, sb)
    return (
        pack_tag(name)
        + struct.pack("<I", flags)
        + pack_tag(shader)
        + pack_tag(da)
        + pack_tag(db)
        + pack_tag(bu)
        + pack_tag(en)
        + pack_tag(sp)
        + tail16
    )


def build_json_mesh_raw(name, mat_name, data, flags=0x20000):
    pts = data["pts"]
    vtx = data["vtx"]
    tris = data["tris"]
    rig = data.get("rig")

    parts = [
        pack_tag(name),
        struct.pack("<I", flags),
        pack_tag(mat_name),
        struct.pack("<I", len(pts)),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in pts),
    ]
    if rig:
        groups = [(int(bid), lst) for bid, lst in sorted(rig.items(), key=lambda kv: int(kv[0])) if lst]
        parts.append(struct.pack("<I", len(groups)))
        for bid, lst in groups:
            parts.append(struct.pack("<2I", bid, len(lst)))
            parts.append(b"".join(struct.pack("<If", int(vi), float(w)) for vi, w in lst))
    else:
        parts.append(struct.pack("<I", 0))

    parts.append(struct.pack("<I", 0))
    parts.append(struct.pack("<I", len(vtx)))
    vbuf = bytearray(28 * len(vtx))
    for i, (pi, col, nx, ny, nz, u, v) in enumerate(vtx):
        struct.pack_into("<iI3f2f", vbuf, i * 28, int(pi), int(col), float(nx), float(ny), float(nz), float(u), float(v))
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(tris)))
    parts.append(b"".join(struct.pack("<3i", int(a), int(b), int(c)) for a, b, c in tris))
    return b"".join(parts)


def patch_mission_templates_and_scripts(chimney_y_cm: int, chimney_z_cm: int):
    """
    Idempotently patch:
      1. module_mission_templates.py:
         - Update Brunton chimney smoke coordinates & boost visibility (2 puffs idle, 5 puffs running)
         - Add gas_type == 6 (K1 Collegium Tear-Gas Stagger Cloud: 3m radius, tiny 1-2 HP, REPEATED full-body stagger every 1s!)
         - Add common_punk_mounts_and_special_gear_fx + common_chemical_gas_clouds_tick + common_chemical_gas_visual_tick
           to town_default, town_center, village_center, and arena_melee_fight!
      2. module_scripts.py:
         - Add gas_type == 6 to script_register_chemical_gas_cloud (7s duration) & script_chemical_grenade_impact (pop + hiss + 2.8m impact stun)
         - Register gas-mask protection slots for Brunton mount + Mechanist masks
    """
    # --- 1. module_mission_templates.py ---
    mt_path = os.path.join(LAB_DIR, "module_system", "module_mission_templates.py")
    mt = open(mt_path, "r", encoding="utf-8").read()

    # 1A. Update Brunton chimney smoke trigger block cleanly (replace previous or insert fresh)
    brunton_mk = "# K1 Collegium Brunton's Mechanical Traveller I: Rear Boiler Smokestack Steam"
    brunton_block = (
        '        (else_try),\n'
        f'          {brunton_mk}\n'
        '          (eq, ":horse_item", "itm_k1_col_brunton_traveller"),\n'
        '          (assign, ":found_punk", 1),\n'
        '          (agent_get_position, pos1, ":agent_no"),\n'
        f'          (position_move_y, pos1, {chimney_y_cm}),\n'
        f'          (position_move_z, pos1, {chimney_z_cm}),\n'
        '          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 2),\n'
        '          (gt, ":spd_y", 110),\n'
        '          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 5),\n'
        '          (store_random_in_range, ":snd_roll", 0, 100),\n'
        '          (lt, ":snd_roll", 16),\n'
        '          (agent_play_sound, ":agent_no", "snd_punk_steam_locomotive"),\n'
        '        (try_end),'
    )
    if brunton_mk in mt:
        mt = re.sub(
            r'        \(else_try\),\n          # K1 Collegium Brunton\'s Mechanical Traveller I:.*?        \(try_end\),',
            brunton_block,
            mt,
            count=1,
            flags=re.DOTALL,
        )
    else:
        anchor = '          (agent_play_sound, ":agent_no", "snd_punk_steam_locomotive"),\n        (try_end),'
        assert anchor in mt, "Missing steam horse anchor in module_mission_templates.py"
        mt = mt.replace(anchor, '          (agent_play_sound, ":agent_no", "snd_punk_steam_locomotive"),\n' + brunton_block, 1)

    # 1B. Add gas_type == 6 visual cloud in common_chemical_gas_visual_tick
    vis_mk = "# gas_type 6: K1 Collegium Tear-Gas Stagger Cloud"
    if vis_mk not in mt:
        vis_anchor = '        # gas_type 5: K1 Toledo Sulfur Censer -> WSC brimstone yellow dust + sulfur cloud + glowing holy embers\n'
        assert vis_anchor in mt, "Missing gas_type 5 visual anchor"
        vis_branch = (
            f'        {vis_mk}\n'
            '        (eq, ":gas_type", 6),\n'
            '        (particle_system_burst, "psys_avfx_wsc_white_smoke_big", pos1, ":c_low"),\n'
            '        (particle_system_burst, "psys_avfx_wsc_pan_smoke", pos1, ":c_low"),\n'
            '        (particle_system_burst, "psys_gas_leak", pos1, ":c_jet"),\n'
            '      (else_try),\n'
            + vis_anchor
        )
        mt = mt.replace(vis_anchor, vis_branch, 1)

    # 1C. Add gas_type == 6 repeated enemy stagger + tiny damage + compact 3m radius in common_chemical_gas_clouds_tick
    tick_mk = "# K1 Collegium Tear-Gas Stagger Canister (gas_type == 6)"
    if tick_mk not in mt:
        # Exclude unmasked living horses from damage on gas_type 6 (same as gas_type 3!)
        old_horse_chk = '          (neq, ":gas_type", 3),\n'
        new_horse_chk = '          (neq, ":gas_type", 3),\n          (neq, ":gas_type", 6),\n'
        assert old_horse_chk in mt, "Missing horse gas_type 3 check"
        mt = mt.replace(old_horse_chk, new_horse_chk, 1)

        # Head mist visual for gas_type 6
        old_head_vis = '            (eq, ":gas_type", 3),\n            (particle_system_burst, "psys_gas_leak", pos3, 6),\n'
        new_head_vis = (
            '            (this_or_next|eq, ":gas_type", 3),\n'
            '            (eq, ":gas_type", 6),\n'
            '            (particle_system_burst, "psys_gas_leak", pos3, 6),\n'
        )
        assert old_head_vis in mt, "Missing head mist gas_type 3 check"
        mt = mt.replace(old_head_vis, new_head_vis, 1)

        # Effect branch for gas_type 6 right after gas_type 3:
        #   - Compact radius <= 300 cm (3m!)
        #   - Enemy-only check (tgt_team != atk_team if shooter alive/active)
        #   - Tiny scratch damage (1..2 HP)
        #   - Repeated full-body stagger/flinch animation EVERY 1.0s tick while in cloud!
        t3_anchor = (
            '            (store_add, ":rec_t", ":now", 5),\n'
            '            (agent_set_slot, ":tgt", slot_agent_tear_gas_recover_time, ":rec_t"),\n'
            '          (else_try),\n'
        )
        assert t3_anchor in mt, "Missing gas_type 3 effect anchor"
        t6_branch = (
            '            (store_add, ":rec_t", ":now", 5),\n'
            '            (agent_set_slot, ":tgt", slot_agent_tear_gas_recover_time, ":rec_t"),\n'
            '          (else_try),\n'
            f'            {tick_mk}\n'
            '            (eq, ":gas_type", 6),\n'
            '            (le, ":dist", 300),\n'
            '            (assign, ":is_enemy", 1),\n'
            '            (try_begin),\n'
            '              (ge, ":shooter", 0),\n'
            '              (agent_is_active, ":shooter"),\n'
            '              (agent_get_team, ":atk_t", ":shooter"),\n'
            '              (agent_get_team, ":tgt_t", ":tgt"),\n'
            '              (eq, ":atk_t", ":tgt_t"),\n'
            '              (assign, ":is_enemy", 0),\n'
            '            (try_end),\n'
            '            (eq, ":is_enemy", 1),\n'
            '            (agent_set_speed_modifier, ":tgt", 55),\n'
            '            (agent_set_accuracy_modifier, ":tgt", 40),\n'
            '            (store_add, ":rec_t", ":now", 3),\n'
            '            (agent_set_slot, ":tgt", slot_agent_tear_gas_recover_time, ":rec_t"),\n'
            '            (store_random_in_range, ":tg_dmg", 1, 3),\n'
            '            (try_begin),\n'
            '              (ge, ":shooter", 0),\n'
            '              (agent_is_active, ":shooter"),\n'
            '              (agent_deliver_damage_to_agent, ":shooter", ":tgt", ":tg_dmg", "itm_k1_col_tear_gas_bomb"),\n'
            '            (else_try),\n'
            '              (store_agent_hit_points, ":hp", ":tgt", 1),\n'
            '              (val_sub, ":hp", ":tg_dmg"),\n'
            '              (val_max, ":hp", 1),\n'
            '              (agent_set_hit_points, ":tgt", ":hp", 1),\n'
            '            (try_end),\n'
            '            (try_begin),\n'
            '              (agent_is_alive, ":tgt"),\n'
            '              (agent_is_human, ":tgt"),\n'
            '              (agent_get_horse, ":tgt_h", ":tgt"),\n'
            '              (try_begin),\n'
            '                (eq, ":tgt_h", -1),\n'
            '                (store_random_in_range, ":st_r", 0, 3),\n'
            '                (try_begin),\n'
            '                  (eq, ":st_r", 0),\n'
            '                  (agent_set_animation, ":tgt", "anim_strike3_abdomen_front", 0),\n'
            '                (else_try),\n'
            '                  (eq, ":st_r", 1),\n'
            '                  (agent_set_animation, ":tgt", "anim_strike2_chest_front", 0),\n'
            '                (else_try),\n'
            '                  (agent_set_animation, ":tgt", "anim_strike2_abdomen_right", 0),\n'
            '                (try_end),\n'
            '              (else_try),\n'
            '                (agent_set_animation, ":tgt", "anim_strike_chest_front", 1),\n'
            '              (try_end),\n'
            '            (try_end),\n'
            '          (else_try),\n'
        )
        mt = mt.replace(t3_anchor, t6_branch, 1)

    # 1D. Inject common_punk_mounts_and_special_gear_fx + gas cloud ticks into outdoor visit/arena templates
    #     so Brunton chimney smoke & tear-gas canisters work in villages, towns, and arenas too!
    mt_lines = mt.splitlines(True)
    for tpl_name in ('"town_default"', '"town_center"', '"village_center"', '"arena_challenge_fight"'):
        start_i = None
        for i, ln in enumerate(mt_lines):
            if ln.strip().startswith(f"({tpl_name}") or ln.strip().startswith(tpl_name + ","):
                start_i = i
                break
        if start_i is None:
            continue
        block_slice = "".join(mt_lines[start_i:start_i + 120])
        if "common_punk_mounts_and_special_gear_fx" in block_slice:
            continue
        ins_i = None
        for j in range(start_i + 1, min(len(mt_lines), start_i + 120)):
            if "common_spawn_sns_scene_npcs," in mt_lines[j] or "common_inventory_not_available," in mt_lines[j]:
                ins_i = j + 1
                break
        if ins_i is not None:
            indent = "      "
            mt_lines.insert(
                ins_i,
                f"{indent}common_punk_mounts_and_special_gear_fx,\n"
                f"{indent}common_chemical_gas_clouds_tick,\n"
                f"{indent}common_chemical_gas_visual_tick,\n"
            )
            print(f"  Attached punk_fx + gas_clouds triggers to {tpl_name} (line {ins_i + 1})")
    mt = "".join(mt_lines)
    open(mt_path, "w", encoding="utf-8").write(mt)
    print(f"  Updated module_mission_templates.py (Brunton chimney Y={chimney_y_cm}, Z={chimney_z_cm} + gas_type 6 + outdoor scenes)")

    # --- 2. module_scripts.py ---
    sc_path = os.path.join(LAB_DIR, "module_system", "module_scripts.py")
    sc = open(sc_path, "r", encoding="utf-8").read()

    # 2A. Gas-mask protection slots
    if '"itm_k1_col_brunton_traveller"' not in sc:
        sc_anchor = '(item_set_slot, "itm_k2_vaeg_metz_diesel_bike_steed", slot_item_gas_mask_protection, 1),'
        assert sc_anchor in sc
        extra_slots = (
            sc_anchor + "\n"
            '    (item_set_slot, "itm_k1_col_brunton_traveller", slot_item_gas_mask_protection, 1),\n'
            '    (item_set_slot, "itm_k1_col_alchemist_helmet", slot_item_gas_mask_protection, 1),\n'
            '    (item_set_slot, "itm_k1_col_geienhoff_alchemist_helmet", slot_item_gas_mask_protection, 1),\n'
            '    (item_set_slot, "itm_k1_col_research_hall_mask", slot_item_gas_mask_protection, 1),\n'
            '    (item_set_slot, "itm_k1_col_sayazn_tophat_mask", slot_item_gas_mask_protection, 1),'
        )
        sc = sc.replace(sc_anchor, extra_slots, 1)

    # 2B. script_register_chemical_gas_cloud: 7-second duration for gas_type == 6
    reg_mk = "# gas_type 6 (K1 Tear-Gas Stagger): compact 7s duration"
    if reg_mk not in sc:
        reg_anchor = '    (store_add, ":expire", ":now", 10),\n'
        assert reg_anchor in sc
        reg_patch = (
            '    (try_begin),\n'
            f'      {reg_mk}\n'
            '      (eq, ":gas_type", 6),\n'
            '      (store_add, ":expire", ":now", 7),\n'
            '    (else_try),\n'
            '      (store_add, ":expire", ":now", 10),\n'
            '    (try_end),\n'
        )
        sc = sc.replace(reg_anchor, reg_patch, 1)

    # 2C. script_chemical_grenade_impact: gas_type == 6 visual + sound + compact 2.8m impact stun & tiny 1-3 HP!
    imp_mk = "# K1 Collegium Tear-Gas Stagger Canister (gas_type == 6)"
    if imp_mk not in sc:
        imp_vis_anchor = '      # K1 Toledo Sulfur Censer: brass blast + WSC golden embers + WSC yellow brimstone cloud + sulfur cloud + fire wisps\n'
        assert imp_vis_anchor in sc
        imp_vis_branch = (
            f'      {imp_mk}\n'
            '      (eq, ":gas_type", 6),\n'
            '      (play_sound_at_position, "snd_bw_steamburst", pos1),\n'
            '      (particle_system_burst, "psys_avfx_gothic_dust_blast", pos1, 8),\n'
            '      (particle_system_burst, "psys_avfx_wsc_pan_smoke", pos1, 14),\n'
            '      (particle_system_burst, "psys_avfx_wsc_white_smoke_big", pos1, 14),\n'
            '      (particle_system_burst, "psys_gas_leak", pos1, 10),\n'
            '      (assign, ":radius", 280),\n'
            '    (else_try),\n'
            + imp_vis_anchor
        )
        sc = sc.replace(imp_vis_anchor, imp_vis_branch, 1)

        imp_eff_anchor = '        (eq, ":gas_type", 5),\n'
        assert imp_eff_anchor in sc
        imp_eff_branch = (
            '        (eq, ":gas_type", 6),\n'
            '        (eq, ":prot", 0),\n'
            '        (agent_get_team, ":tgt_team", ":tgt"),\n'
            '        (ge, ":tgt_team", 0),\n'
            '        (neq, ":tgt_team", ":atk_team"),\n'
            '        (store_random_in_range, ":do_dmg", 1, 4),\n'
            '        (agent_set_speed_modifier, ":tgt", 55),\n'
            '        (agent_set_accuracy_modifier, ":tgt", 40),\n'
            '        (store_add, ":rec_t", ":now", 3),\n'
            '        (agent_set_slot, ":tgt", slot_agent_tear_gas_recover_time, ":rec_t"),\n'
            '        (assign, ":do_stun", 1),\n'
            '        (assign, ":wpn_id", "itm_k1_col_tear_gas_bomb"),\n'
            '      (else_try),\n'
            + imp_eff_anchor
        )
        sc = sc.replace(imp_eff_anchor, imp_eff_branch, 1)

    open(sc_path, "w", encoding="utf-8").write(sc)
    print("  Updated module_scripts.py (gas_type 6 + gas-mask slots)")


def main():
    core_shaders = load_core_shaders()
    for req_sh in ("specular_shader", "specular_shader_skin", "standart_shader_nobump_nospec", "standart_shader_skin_nobump_nospec"):
        assert req_sh in core_shaders

    common_res = {"texture": set(), "material": set(), "mesh": set()}
    lab_existing = {"texture": set(), "material": set(), "mesh": set()}
    for fn in sorted(os.listdir(os.path.join(GAME_DIR, "CommonRes"))):
        if fn.lower().endswith(".brf"):
            sc = scan_brf_file(os.path.join(GAME_DIR, "CommonRes", fn), store_raw=False)
            for k in common_res:
                common_res[k].update(sc[k].keys())
    for fn in sorted(os.listdir(os.path.join(LAB_DIR, "Resource"))):
        if fn.lower().endswith(".brf") and fn not in OUTPUT_BRFS:
            sc = scan_brf_file(os.path.join(LAB_DIR, "Resource", fn), store_raw=False)
            for k in lab_existing:
                lab_existing[k].update(sc[k].keys())

    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    os.makedirs(lab_tex_dir, exist_ok=True)
    dds_files_low = {fn.lower(): fn for fn in sorted(os.listdir(lab_tex_dir)) if fn.lower().endswith(".dds")}
    dds_md5_cache = {}

    def get_lab_dds_md5(low_key):
        if low_key not in dds_md5_cache:
            fn = dds_files_low[low_key]
            dds_md5_cache[low_key] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))
        return dds_md5_cache[low_key]

    tex_raws, mat_raws, mesh_raws = [], [], []
    seen_tex_names, seen_mat_names, seen_mesh_names = set(), set(), set()
    shader_rewrites = {}

    def register_local_tex(dds_name):
        assert os.path.isfile(os.path.join(lab_tex_dir, dds_name)), f"Missing local texture {dds_name}"
        if dds_name not in seen_tex_names and dds_name not in common_res["texture"] and dds_name not in lab_existing["texture"]:
            tex_raws.append(make_tex_raw(dds_name, 0))
            seen_tex_names.add(dds_name)
        return dds_name

    def register_custom_mat(mat_name, shader, da_dds, spec_coef=22.0, sr=0.68, sg=0.62, sb=0.50):
        assert shader in core_shaders
        da = register_local_tex(da_dds)
        if mat_name not in seen_mat_names:
            mat_raws.append(make_mat_raw(mat_name, 0, shader, da, spec_coef=spec_coef, sr=sr, sg=sg, sb=sb))
            seen_mat_names.add(mat_name)
        return mat_name

    # ==========================================================================
    # PART A: PACK THE 5 CUSTOM / SPECIAL PHASE 1 ASSETS
    # ==========================================================================
    generated_items = []
    manifest_entries = []

    # 1. K1 King Crowned Steampunk Helmet (OPEN FACE VISIBLE — NO itp_covers_head!)
    d_helm = json.load(open(os.path.join(CACHE_DIR, "k1_col_king_crown_helm.json")))
    m_helm = register_custom_mat("k1_col_king_helm_mat", "specular_shader", "k1_col_king_helm.dds", spec_coef=28.0, sr=0.82, sg=0.74, sb=0.55)
    mesh_raws.append(build_json_mesh_raw("k1_col_king_crown_helm", m_helm, d_helm))
    seen_mesh_names.add("k1_col_king_crown_helm")
    generated_items.append({
        "id": "k1_col_king_crown_helm",
        "name": f"{TAG} Royal Clockwork Crowned Burgonet",
        "meshes": [("k1_col_king_crown_helm", 0)],
        # NO itp_covers_head! Only itp_covers_hair so King's face & beard stay 100% visible!
        "iflags_expr": "itp_type_head_armor|itp_merchandise|itp_covers_hair",
        "cap_expr": "0",
        "price": 4200,
        "stats_expr": "weight(2.6)|abundance(10)|head_armor(58)|body_armor(0)|leg_armor(0)|difficulty(8)",
        "imods_expr": "imodbits_plate",
        "trig_expr": None,
        "orig_itm": "custom:Steampunk_1.obj",
        "itype": 12,
    })

    # 2A. Pack Roverside Share_prt_sfs_smoke_3 + Share_particles_sfs + Share_particles_sfs.dds for High-Pressure Steam Jet VFX!
    rov_dir = "/agent_data/GOG Games/Mount Blade Warband/game/Modules/Roverside"
    rov_prt_brf = os.path.join(rov_dir, "Resource/Effects/Share_particle_meshes.brf")
    rov_dds = os.path.join(rov_dir, "Textures/Share_particles_sfs.dds")
    assert os.path.isfile(rov_prt_brf) and os.path.isfile(rov_dds), "Roverside Share_particle_meshes.brf / Share_particles_sfs.dds missing!"
    shutil.copy2(rov_dds, os.path.join(lab_tex_dir, "Share_particles_sfs.dds"))
    sc_rov = scan_brf_file(rov_prt_brf, store_raw=True)
    if "Share_particles_sfs.dds" not in seen_tex_names and "Share_particles_sfs.dds" not in lab_existing["texture"]:
        tex_raws.append(pack_tag("Share_particles_sfs.dds") + struct.pack("<I", 0))
        seen_tex_names.add("Share_particles_sfs.dds")
    if "Share_particles_sfs" not in seen_mat_names and "Share_particles_sfs" not in lab_existing["material"]:
        mat_raws.append(sc_rov["material"]["Share_particles_sfs"]["raw"])
        seen_mat_names.add("Share_particles_sfs")
    if "Share_prt_sfs_smoke_3" not in seen_mesh_names and "Share_prt_sfs_smoke_3" not in lab_existing["mesh"]:
        mesh_raws.append(sc_rov["mesh"]["Share_prt_sfs_smoke_3"]["raw"])
        seen_mesh_names.add("Share_prt_sfs_smoke_3")

    # 2B. K1 T5 Steam-Powered Dual-Mode Polehammer (X-Key Switch: High-Pressure Scalding Steam Jet <-> Swinging Polehammer!)
    #     CRITICAL WARBAND RULE: Ranged item with `itp_next_item_as_melee` MUST appear IMMEDIATELY BEFORE melee item!
    d_ham = json.load(open(os.path.join(CACHE_DIR, "k1_col_steam_polehammer.json")))
    m_ham = register_custom_mat("k1_col_steam_polehammer_mat", "specular_shader", "k1_col_steam_polehammer.dds", spec_coef=24.0, sr=0.72, sg=0.66, sb=0.56)
    mesh_raws.append(build_json_mesh_raw("k1_col_steam_polehammer", m_ham, d_ham))
    seen_mesh_names.add("k1_col_steam_polehammer")

    steam_jet_trigger = (
        '[(ti_on_weapon_attack, ['
        '(store_trigger_param_1, ":attacker"),'
        '(play_sound, "snd_bw_steamburst"),'
        '(agent_get_look_position, pos4, ":attacker"),'
        '(position_copy_origin, pos4, pos1),'
        '(position_move_y, pos4, 148),'
        '(particle_system_burst, "psys_k1_steam_jet_nozzle", pos4, 24),'
        '(particle_system_burst, "psys_k1_steam_jet_stream", pos4, 58),'
        '(particle_system_burst, "psys_k1_steam_jet_mist", pos4, 30),'
        '(set_fixed_point_multiplier, 100),'
        '(agent_get_team, ":atk_team", ":attacker"),'
        '(try_for_agents, ":tgt"),'
        '(neq, ":tgt", ":attacker"),'
        '(agent_is_alive, ":tgt"),'
        '(agent_get_team, ":tgt_team", ":tgt"),'
        '(ge, ":tgt_team", 0),'
        '(neq, ":tgt_team", ":atk_team"),'
        '(agent_get_position, pos2, ":tgt"),'
        '(position_move_z, pos2, 100),'
        '(position_transform_position_to_local, pos3, pos4, pos2),'
        '(position_get_y, ":ly", pos3),'
        '(ge, ":ly", 0),'
        '(le, ":ly", 860),'
        '(position_get_x, ":lx", pos3),'
        '(position_get_z, ":lz", pos3),'
        '(val_abs, ":lx"),'
        '(val_abs, ":lz"),'
        '(store_div, ":cone_r", ":ly", 7),'
        '(val_add, ":cone_r", 54),'
        '(le, ":lx", ":cone_r"),'
        '(le, ":lz", 145),'
        '(position_has_line_of_sight_to_position, pos4, pos2),'
        '(store_random_in_range, ":dmg", 18, 29),'
        '(agent_deliver_damage_to_agent, ":attacker", ":tgt", ":dmg", "itm_k1_col_steam_polehammer_jet"),'
        '(particle_system_burst, "psys_k1_steam_jet_nozzle", pos2, 8),'
        '(try_begin),'
        '(agent_is_alive, ":tgt"),'
        '(agent_is_human, ":tgt"),'
        '(agent_get_horse, ":tgt_horse", ":tgt"),'
        '(try_begin),'
        '(eq, ":tgt_horse", -1),'
        '(store_random_in_range, ":st_roll", 0, 3),'
        '(try_begin),'
        '(eq, ":st_roll", 0),'
        '(agent_set_animation, ":tgt", "anim_strike2_chest_front", 0),'
        '(else_try),'
        '(eq, ":st_roll", 1),'
        '(agent_set_animation, ":tgt", "anim_strike2_abdomen_left", 0),'
        '(else_try),'
        '(agent_set_animation, ":tgt", "anim_strike2_abdomen_right", 0),'
        '(try_end),'
        '(else_try),'
        '(agent_set_animation, ":tgt", "anim_strike_chest_front", 1),'
        '(try_end),'
        '(try_end),'
        '(try_end),'
        '])]'
    )
    generated_items.append({
        "id": "k1_col_steam_polehammer_jet",
        "name": f"{TAG} Collegium Steam-Piston Polehammer (Steam Jet)",
        "meshes": [("k1_col_steam_polehammer", 0)],
        "iflags_expr": "itp_type_pistol|itp_merchandise|itp_primary|itp_next_item_as_melee|itp_bonus_against_shield|itp_can_penetrate_shield|itp_no_blur",
        "cap_expr": "itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_spear",
        "price": 3150,
        "stats_expr": "weight(4.5)|abundance(35)|difficulty(0)|spd_rtng(58)|shoot_speed(28)|weapon_length(172)|thrust_damage(8, blunt)|max_ammo(12)|accuracy(68)",
        "imods_expr": "imodbits_none",
        "trig_expr": steam_jet_trigger,
        "orig_itm": "custom:hammer+handle.stl+DeLaval_SteamJet",
        "itype": 16,
    })
    generated_items.append({
        "id": "k1_col_steam_polehammer",
        "name": f"{TAG} Collegium Steam-Piston Polehammer",
        "meshes": [("k1_col_steam_polehammer", 0)],
        "iflags_expr": "itp_type_polearm|itp_merchandise|itp_primary|itp_two_handed|itp_penalty_with_shield|itp_bonus_against_shield|itp_crush_through|itp_wooden_parry",
        "cap_expr": "itc_guandao|itcf_carry_spear",
        "price": 2950,
        "stats_expr": "weight(4.5)|abundance(35)|difficulty(11)|spd_rtng(90)|weapon_length(172)|swing_damage(52, blunt)|thrust_damage(30, pierce)",
        "imods_expr": "imodbits_polearm",
        "trig_expr": '[(ti_on_weapon_attack, [(play_sound, "snd_bw_steamburst"), (position_move_y, pos1, 148), (particle_system_burst, "psys_k1_steam_jet_nozzle", pos1, 5)])]',
        "orig_itm": "custom:hammer+handle.stl+head",
        "itype": 4,
    })
    generated_items.append({
        "id": "k1_col_steam_canister_ammo",
        "name": f"{TAG} High-Pressure Steam Boiler Canister",
        "meshes": [("wf_nothing", 0), ("wf_nothing", "ixmesh_flying_ammo"), ("k1_col_pressure_gauge", "ixmesh_inventory")],
        "iflags_expr": "itp_type_bullets|itp_merchandise|itp_can_penetrate_shield|itp_bonus_against_shield",
        "cap_expr": "0",
        "price": 420,
        "stats_expr": "weight(1.8)|abundance(70)|weapon_length(3)|thrust_damage(4, blunt)|max_ammo(36)",
        "imods_expr": "imodbits_none",
        "trig_expr": None,
        "orig_itm": "custom:steam_canister_ammo",
        "itype": 18,
    })

    # 3. Standalone User pressuregauge.blend Pressure Gauge (with 3D physical pointer!)
    d_gauge = json.load(open(os.path.join(CACHE_DIR, "k1_col_pressure_gauge.json")))
    m_gauge = register_custom_mat("k1_col_gauge_stat_mat", "specular_shader", "k1_col_gauge_and_mech.dds", spec_coef=26.0, sr=0.80, sg=0.72, sb=0.52)
    mesh_raws.append(build_json_mesh_raw("k1_col_pressure_gauge", m_gauge, d_gauge))
    seen_mesh_names.add("k1_col_pressure_gauge")
    generated_items.append({
        "id": "k1_col_pressure_gauge",
        "name": f"{TAG} Victorian Brass Steam Pressure Gauge",
        "meshes": [("k1_col_pressure_gauge", 0)],
        "iflags_expr": "itp_type_goods|itp_merchandise",
        "cap_expr": "0",
        "price": 450,
        "stats_expr": "weight(1.8)|abundance(40)",
        "imods_expr": "imodbits_none",
        "trig_expr": None,
        "orig_itm": "custom:pressuregauge.blend",
        "itype": 11,
    })

    # 4. Supercharged Brunton's Mechanical Traveller I
    d_br = json.load(open(os.path.join(CACHE_DIR, "k1_col_brunton_traveller.json")))
    chimney_y_cm, chimney_z_cm = d_br.get("chimney_tip_cm", [-107, 290])
    m_br_car = register_custom_mat("k1_col_brunton_carriage_mat", "specular_shader_skin", "artificer.dds", spec_coef=14.0, sr=0.45, sg=0.42, sb=0.38)
    m_br_leg = register_custom_mat("k1_col_brunton_legs_mat", "specular_shader_skin", "mech_3.dds", spec_coef=22.0, sr=0.62, sg=0.60, sb=0.58)
    m_br_add = register_custom_mat("k1_col_brunton_addons_mat", "specular_shader_skin", "k1_col_gauge_and_mech.dds", spec_coef=26.0, sr=0.78, sg=0.70, sb=0.52)

    mesh_raws.append(build_json_mesh_raw("k1_col_brunton_traveller", m_br_car, d_br["carriage"]))
    mesh_raws.append(build_json_mesh_raw("k1_col_brunton_traveller.1", m_br_leg, d_br["legs"]))
    mesh_raws.append(build_json_mesh_raw("k1_col_brunton_traveller.2", m_br_add, d_br["addons"]))
    seen_mesh_names.update(["k1_col_brunton_traveller", "k1_col_brunton_traveller.1", "k1_col_brunton_traveller.2"])

    generated_items.append({
        "id": "k1_col_brunton_traveller",
        "name": f"{TAG} Brunton's Mechanical Traveller I",
        "meshes": [("k1_col_brunton_traveller", 0)],
        "iflags_expr": "itp_type_horse|itp_merchandise|itp_disable_agent_sounds",
        "cap_expr": "0",
        "price": 3400,
        "stats_expr": "weight(0)|abundance(25)|difficulty(3)|body_armor(66)|hit_points(275)|horse_speed(39)|horse_maneuver(37)|horse_charge(50)|horse_scale(100)",
        "imods_expr": "imodbits_horse_basic",
        "trig_expr": None,
        "orig_itm": "custom:Mancatcher+mech_walker_2_full2m+BruntonSteampunk",
        "itype": 1,
    })

    # 5. K1 T5 Tear-Gas Stagger Canister (reuses completely idle `grenade` mesh + new gas_type=6 repeated stagger!)
    assert "grenade" in lab_existing["mesh"], "Idle `grenade` mesh not found in Lab Resource/"
    generated_items.append({
        "id": "k1_col_tear_gas_bomb",
        "name": f"{TAG} Collegium Lachrymator Tear-Gas Canister",
        "meshes": [("grenade", 0), ("grenade", "ixmesh_flying_ammo")],
        "iflags_expr": "itp_type_thrown|itp_merchandise|itp_primary",
        "cap_expr": "itcf_throw_stone",
        "price": 780,
        "stats_expr": "weight(2.0)|abundance(60)|difficulty(0)|spd_rtng(96)|shoot_speed(26)|weapon_length(8)|max_ammo(3)|thrust_damage(2, blunt)|accuracy(92)",
        "imods_expr": "imodbits_none",
        "trig_expr": (
            '[(ti_on_init_item, [(set_position_delta, 0, 0, 8), (particle_system_add_new, "psys_gas_leak")]), '
            '(ti_on_missile_hit, [(store_trigger_param_1, ":shooter"), (call_script, "script_chemical_grenade_impact", ":shooter", 6)])]'
        ),
        "orig_itm": "idle_mesh:grenade(bw_scn_grenade)",
        "itype": 10,
    })

    for gi in generated_items:
        manifest_entries.append({
            "source_mod": TAG,
            "orig_itm": gi["orig_itm"],
            "new_itm": "itm_" + gi["id"],
            "display_name": gi["name"],
            "type": gi["itype"],
            "meshes": [m for m, _ in gi["meshes"]],
        })

    # ==========================================================================
    # PART B: PACK THE 19 WORLD OF VASNAR MAD-SCIENTIST & APPRENTICE ITEMS
    # ==========================================================================
    vasnar_itms = parse_item_kinds(os.path.join(VASNAR_DIR, "item_kinds1.txt"))
    brf_idx, mesh_by_base = index_mod_brfs(VASNAR_DIR)
    mod_tex_dir = os.path.join(VASNAR_DIR, "Textures")
    mod_dds_low = {f.lower(): f for f in os.listdir(mod_tex_dir) if f.lower().endswith(".dds")}
    root_dds_low = {f.lower(): f for f in os.listdir(os.path.join(GAME_DIR, "Textures")) if f.lower().endswith(".dds")}

    mesh_rename, mat_rename, tex_rename = {}, {}, {}

    def ensure_tex(tref, allow_missing=False):
        if not tref or tref.lower() == "none":
            return "none"
        if tref in tex_rename:
            return tex_rename[tref]
        mod_tex_low = {k.lower(): k for k in brf_idx["texture"]}
        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in brf_idx["texture"]:
                cand = probe; break
            if probe.lower() in mod_tex_low:
                cand = mod_tex_low[probe.lower()]; break
        if cand is None:
            base_probe = tref[:-4].lower() if tref.lower().endswith(".dds") else tref.lower()
            dds_probe = base_probe + ".dds"
            if dds_probe in mod_dds_low:
                cand = base_probe
            elif tref in common_res["texture"] or (tref + ".dds") in common_res["texture"] or dds_probe in root_dds_low:
                tex_rename[tref] = tref; return tref
            elif allow_missing:
                tex_rename[tref] = "none"; return "none"
            else:
                raise RuntimeError(f"{TAG} Unresolved Vasnar texture {tref!r}")

        base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
        src_dds_name = base_dds if os.path.isfile(os.path.join(mod_tex_dir, base_dds)) else mod_dds_low.get(base_dds.lower())
        if not src_dds_name:
            if base_dds in common_res["texture"] or tref in common_res["texture"] or base_dds.lower() in root_dds_low:
                tex_rename[tref] = tref; return tref
            if allow_missing:
                tex_rename[tref] = "none"; return "none"
            raise RuntimeError(f"{TAG} Missing Vasnar DDS {base_dds!r}")

        src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
        src_md5 = md5_file(src_dds_path)
        final_dds_name = base_dds
        final_tex_tag = cand
        need_copy = True

        if base_dds.lower() in dds_files_low:
            existing_fn, existing_md5 = get_lab_dds_md5(base_dds.lower())
            if existing_md5 == src_md5 and existing_fn == base_dds:
                need_copy = False
            else:
                stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                final_tex_tag = PREFIX + stem + ".dds"
                final_dds_name = final_tex_tag
        elif cand in common_res["texture"] or cand in lab_existing["texture"]:
            stem = cand[:-4] if cand.lower().endswith(".dds") else cand
            final_tex_tag = PREFIX + stem + ".dds"
            final_dds_name = final_tex_tag

        if need_copy:
            dst_path = os.path.join(lab_tex_dir, final_dds_name)
            shutil.copy2(src_dds_path, dst_path)
            dds_files_low[final_dds_name.lower()] = final_dds_name
            dds_md5_cache[final_dds_name.lower()] = (final_dds_name, src_md5)

        if final_tex_tag not in seen_tex_names and final_tex_tag not in common_res["texture"] and final_tex_tag not in lab_existing["texture"]:
            tflags = brf_idx["texture"][cand][1] if cand in brf_idx["texture"] else 0
            tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
            seen_tex_names.add(final_tex_tag)

        mat_tex_ref = final_tex_tag if final_tex_tag != cand else (cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand)
        tex_rename[tref] = mat_tex_ref
        return mat_tex_ref

    def ensure_material(orig_mat, is_rigged, has_tangent):
        key = (orig_mat, bool(is_rigged))
        if key in mat_rename:
            return mat_rename[key]
        if orig_mat not in brf_idx["material"]:
            if orig_mat in common_res["material"] or orig_mat in lab_existing["material"]:
                mat_rename[key] = orig_mat; return orig_mat
            raise RuntimeError(f"{TAG} Missing Vasnar material {orig_mat!r}")
        minfo = dict(brf_idx["material"][orig_mat])
        da = ensure_tex(minfo["da"], allow_missing=False)
        db = ensure_tex(minfo["db"], allow_missing=True)
        bu = ensure_tex(minfo["bu"], allow_missing=True)
        en = ensure_tex(minfo["en"], allow_missing=True)
        sp = ensure_tex(minfo["sp"], allow_missing=True)
        minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"] = da, db, bu, en, sp

        other_key = (orig_mat, not bool(is_rigged))
        new_mat = (PREFIX + orig_mat + ("_rig" if is_rigged else "_stat")) if other_key in mat_rename else (PREFIX + orig_mat)

        new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
        has_bu = bool(bu and bu.lower() != "none")
        has_sp = bool(sp and sp.lower() != "none")
        if is_rigged and "skin" not in new_sh:
            new_sh = ("specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high") if (has_bu and has_tangent) else ("specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec")
        elif (not is_rigged) and ("_skin" in new_sh or new_sh.startswith("skin_")) and ("noskin" not in new_sh):
            new_sh = ("specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high") if (has_bu and has_tangent) else ("specular_shader" if has_sp else "standart_shader_nobump_nospec")
        if new_sh not in core_shaders:
            new_sh = "standart_shader_skin_nobump_nospec" if is_rigged else "standart_shader_nobump_nospec"
        assert new_sh in core_shaders

        if new_sh != minfo["shader"]:
            k = f"{minfo['shader']} -> {new_sh}"
            shader_rewrites[k] = shader_rewrites.get(k, 0) + 1
        if new_mat not in seen_mat_names:
            rec = bytearray()
            rec.extend(pack_tag(new_mat))
            rec.extend(struct.pack("<I", minfo["flags"]))
            rec.extend(pack_tag(new_sh))
            for tf in (da, db, bu, en, sp):
                rec.extend(pack_tag(tf))
            rec.extend(minfo["tail16"])
            mat_raws.append(bytes(rec))
            seen_mat_names.add(new_mat)
        mat_rename[key] = new_mat
        return new_mat

    def ensure_mesh(orig_base):
        if orig_base == "0":
            return "0"
        if orig_base in mesh_rename:
            return mesh_rename[orig_base]
        if orig_base not in brf_idx["mesh"]:
            if orig_base in common_res["mesh"] or orig_base in lab_existing["mesh"]:
                mesh_rename[orig_base] = orig_base; return orig_base
            raise RuntimeError(f"{TAG} Missing Vasnar mesh {orig_base!r}")

        new_base = PREFIX + orig_base
        for sb in [s for s in sibling_bases(orig_base) if s in brf_idx["mesh"] or s in mesh_by_base]:
            new_sb = PREFIX + sb
            for sm in sorted(mesh_by_base.get(sb, {sb})):
                new_sm = new_sb + sm[len(sb):]
                minfo = brf_idx["mesh"][sm]
                _, mflags, orig_mat, tail, is_rigged = get_mesh_rig_and_tail(minfo["raw"])
                new_mat = ensure_material(orig_mat, is_rigged, minfo["has_tangent"])
                if new_sm not in seen_mesh_names:
                    rec = bytearray()
                    rec.extend(pack_tag(new_sm))
                    rec.extend(struct.pack("<I", mflags))
                    rec.extend(pack_tag(new_mat))
                    rec.extend(tail)
                    mesh_raws.append(bytes(rec))
                    seen_mesh_names.add(new_sm)
            mesh_rename[sb] = new_sb
        return new_base

    for orig_iid, custom_disp in VASNAR_CURATED_ITEMS:
        info = vasnar_itms[orig_iid]
        new_id = PREFIX + orig_iid[4:]
        disp = f"{TAG} {custom_disp}"
        iflags = info["iflags"] | 0x10000
        cap = info["cap"]
        itype = iflags & 0xFF
        packed_meshes = []
        for mname, mbits in info["meshes"]:
            if mname in ("dummy_mesh", "0", "nothing"):
                continue
            packed_meshes.append((ensure_mesh(mname), mbits))
        assert packed_meshes

        generated_items.append({
            "id": new_id,
            "name": disp,
            "meshes": packed_meshes,
            "iflags_expr": f"0x{iflags:x}",
            "cap_expr": f"0x{cap:x}",
            "price": info["price"],
            "stats_expr": encode_stats_expr(info["stats"]),
            "imods_expr": f"0x{info['imods']:x}",
            "trig_expr": None,
            "orig_itm": orig_iid,
            "itype": itype,
        })
        manifest_entries.append({
            "source_mod": "World of Vasnar",
            "orig_itm": orig_iid,
            "new_itm": "itm_" + new_id,
            "display_name": disp,
            "type": itype,
            "meshes": [m for m, _ in packed_meshes],
        })

    # Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[0])
    geo_brf = os.path.join(LAB_DIR, "Resource", OUTPUT_BRFS[1])
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # Write module_system/k1_collegium_phase1_items.py
    py_path = os.path.join(LAB_DIR, "module_system", "k1_collegium_phase1_items.py")
    lines = [
        "# Auto-generated by tools/pack_k1_collegium_phase1.py (v2)",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "imodbits_none = 0",
        "imodbits_plate = imodbit_cracked | imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly",
        "imodbits_polearm = imodbit_cracked | imodbit_bent | imodbit_balanced",
        "imodbits_horse_basic = imodbit_swaybacked | imodbit_lame | imodbit_spirited | imodbit_heavy | imodbit_stubborn",
        "",
        "K1_COLLEGIUM_PHASE1_ITEMS = [",
    ]
    for gi in generated_items:
        mesh_str = ", ".join(f'("{m}", {b})' for m, b in gi["meshes"])
        trig_part = f", {gi['trig_expr']}" if gi["trig_expr"] else ""
        lines.append(
            f'  ["{gi["id"]}", {gi["name"]!r}, [{mesh_str}], '
            f'{gi["iflags_expr"]}, {gi["cap_expr"]}, {gi["price"]}, '
            f'{gi["stats_expr"]}, {gi["imods_expr"]}{trig_part}],'
        )
    lines.append("]")
    lines.append("")
    open(py_path, "w", encoding="utf-8").write("\n".join(lines))

    # Splice into module_items.py
    mi_path = os.path.join(LAB_DIR, "module_system", "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN K1 COLLEGIUM PHASE1 IMPORT ==="
    end_mk = "# === END K1 COLLEGIUM PHASE1 IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?", "", mi, flags=re.DOTALL)
    if "from k1_collegium_phase1_items import K1_COLLEGIUM_PHASE1_ITEMS" not in mi:
        mi = "from k1_collegium_phase1_items import K1_COLLEGIUM_PHASE1_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    mi = mi.replace(target_end, f"{begin_mk}\n] + K1_COLLEGIUM_PHASE1_ITEMS + [\n{end_mk}\n" + target_end, 1)
    open(mi_path, "w", encoding="utf-8").write(mi)

    # Register BRFs in module.ini (_mat before _geo)
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    changed = False
    for res_nm in ("k1_collegium_phase1_mat", "k1_collegium_phase1_geo"):
        if f"load_mod_resource = {res_nm}" not in ini:
            ini = ini.rstrip() + f"\nload_mod_resource = {res_nm}\n"
            changed = True
    if changed:
        open(ini_path, "w", encoding="utf-8").write(ini)

    # Patch mission templates & scripts (Brunton steam in ALL outdoor scenes + gas_type 6 tear-gas stagger!)
    patch_mission_templates_and_scripts(chimney_y_cm, chimney_z_cm)

    man_path = os.path.join(LAB_DIR, "tools", "k1_collegium_phase1_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "custom_and_special": 5,
            "vasnar_items": len(VASNAR_CURATED_ITEMS),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "chimney_tip_cm": [chimney_y_cm, chimney_z_cm],
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    open(man_path, "w", encoding="utf-8").write(json.dumps(manifest, indent=2, ensure_ascii=False))
    print("=== K1 Collegium Phase 1 (v2) Packed Successfully ===")
    print("  Counts:", manifest["counts"])
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
