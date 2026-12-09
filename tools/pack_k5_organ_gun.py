#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack the 5-Barrel Handheld Organ Gun (管风琴炮, `pipe_gun` from 18th Appenninica) +
its exact ramrod muzzle-loading / recoil / two-handed carry-hold animations
(`man_reload`, `musket_anims_new`, `staff_cstance_musket`) into SnS_remake:
  - Resource/k5_inq_organ_gun_mat.brf
  - Resource/k5_inq_organ_gun_geo.brf
  - Resource/k5_inq_organ_gun_anims.brf
  - Textures/k5_org_*.dds
  - module_system/k5_inq_organ_gun_items.py
"""
import os
import shutil
import struct
import sys

SNS_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
GAME_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game"
APP_DIR = "/agent_data/GOG Games/Mount Blade Warband/game/Modules/18th Appenninica"

sys.path.insert(0, os.path.join(SNS_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from build_vfx_and_reload_assets import parse_brf_sections, pack_str, read_str


def load_core_shaders():
    cs_path = os.path.join(GAME_DIR, "CommonRes", "core_shaders.brf")
    data = open(cs_path, "rb").read()
    # Extract shader section names
    shaders = set()
    idx = data.find(b"shader")
    if idx != -1:
        pos = idx + 6
        cnt = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        # scan strings in core_shaders.brf robustly
    # Also scan known strings from scan_brf_file or direct check
    for cand in (
        "iron_shader",
        "specular_shader",
        "specular_shader_noskin_bump_high",
        "standart_shader_bump_nospec_high",
        "standart_shader_nobump_nospec",
    ):
        if cand.encode("latin1") in data:
            shaders.add(cand)
    return shaders


def make_mat_raw(name, flags, shader, da, db="none", bu="none", en="none", sp="none",
                 spec_coef=16.0, sr=0.65, sg=0.62, sb=0.58):
    return (
        pack_tag(name)
        + struct.pack("<I", flags)
        + pack_tag(shader)
        + pack_tag(da)
        + pack_tag(db)
        + pack_tag(bu)
        + pack_tag(en)
        + pack_tag(sp)
        + struct.pack("<4f", spec_coef, sr, sg, sb)
    )


def rewrite_mesh_name_and_mat(raw: bytes, new_name: str, new_mat: str) -> bytes:
    pos = 0
    old_name, pos = read_str(raw, pos)
    flags_bytes = raw[pos:pos + 4]
    pos += 4
    old_mat, pos = read_str(raw, pos)
    tail = raw[pos:]
    return pack_tag(new_name) + flags_bytes + pack_tag(new_mat) + tail


def rename_skeleton_anim_raw(raw: bytes, new_name: str) -> bytes:
    old_name, off = read_str(raw, 0)
    return pack_str(new_name) + raw[off:]


def find_dds_ci(tex_dir: str, stem: str):
    target = (stem if stem.lower().endswith(".dds") else stem + ".dds").lower()
    for fn in os.listdir(tex_dir):
        if fn.lower() == target:
            return os.path.join(tex_dir, fn)
    return None


def main():
    core_shaders = load_core_shaders()
    print("Verified core shaders:", sorted(core_shaders))

    app_tex_dir = os.path.join(APP_DIR, "Textures")
    sns_tex_dir = os.path.join(SNS_DIR, "Textures")

    # 1. Copy required DDS textures cleanly under k5_org_* prefix to avoid any collision
    tex_map = {
        "rrr_gonnetex": "k5_org_rrr_gonnetex.dds",
        "bart_gun_c": "k5_org_bart_gun_c.dds",
        "bart_gun_c_nrm": "k5_org_bart_gun_c_nrm.dds",
        "bart_gun_c_spec": "k5_org_bart_gun_c_spec.dds",
    }
    tex_raws = []
    for src_stem, dst_dds in tex_map.items():
        src_p = find_dds_ci(app_tex_dir, src_stem)
        assert src_p, f"Missing texture {src_stem} in {app_tex_dir}"
        shutil.copy2(src_p, os.path.join(sns_tex_dir, dst_dds))
        tex_raws.append(pack_tag(dst_dds) + struct.pack("<I", 0))
        print(f"  Copied {os.path.basename(src_p)} -> Textures/{dst_dds}")

    # 2. Scan pipe_gun meshes from 18th Appenninica/Resource/special_musket.brf
    sc_musk = scan_brf_file(os.path.join(APP_DIR, "Resource", "special_musket.brf"), store_raw=True)
    sub_defs = [
        ("pipe_gun", "k5_inq_organ_gun", "k5_org_gonnetex"),
        ("pipe_gun.1", "k5_inq_organ_gun.1", "k5_org_bart_gun_c"),
        ("pipe_gun.2", "k5_inq_organ_gun.2", "k5_org_gonnetex"),
        ("pipe_gun.lod2", "k5_inq_organ_gun.lod2", "k5_org_gonnetex"),
        ("pipe_gun.lod2.1", "k5_inq_organ_gun.lod2.1", "k5_org_bart_gun_c"),
        ("pipe_gun.lod2.2", "k5_inq_organ_gun.lod2.2", "k5_org_gonnetex"),
        ("pipe_gun.lod4", "k5_inq_organ_gun.lod4", "k5_org_gonnetex"),
        ("pipe_gun.lod4.1", "k5_inq_organ_gun.lod4.1", "k5_org_bart_gun_c"),
        ("pipe_gun.lod4.2", "k5_inq_organ_gun.lod4.2", "k5_org_gonnetex"),
    ]
    bart_has_tan = sc_musk["mesh"]["pipe_gun.1"].get("has_tangent", False)
    print(f"  pipe_gun.1 has_tangent={bart_has_tan}")

    # Pick Linux-safe core shaders (NO skin shader on static weapon! Bump only if mesh has tangents!)
    sh_gonne = "iron_shader" if "iron_shader" in core_shaders else "specular_shader"
    sh_bart = "specular_shader_noskin_bump_high" if (bart_has_tan and "specular_shader_noskin_bump_high" in core_shaders) else "specular_shader"
    bu_bart = "k5_org_bart_gun_c_nrm.dds" if bart_has_tan else "none"
    sp_bart = "k5_org_bart_gun_c_spec.dds" if bart_has_tan else "none"

    mat_raws = [
        make_mat_raw("k5_org_gonnetex", 1824, sh_gonne, "k5_org_rrr_gonnetex.dds", en="earthenvmap",
                     spec_coef=18.0, sr=0.68, sg=0.65, sb=0.60),
        make_mat_raw("k5_org_bart_gun_c", 0, sh_bart, "k5_org_bart_gun_c.dds", bu=bu_bart, sp=sp_bart,
                     spec_coef=22.0, sr=0.72, sg=0.66, sb=0.52),
    ]

    mesh_raws = []
    for src_m, dst_m, mat_n in sub_defs:
        if src_m in sc_musk["mesh"]:
            raw = rewrite_mesh_name_and_mat(sc_musk["mesh"][src_m]["raw"], dst_m, mat_n)
            mesh_raws.append(raw)
            print(f"  Packed mesh {src_m} -> {dst_m} (mat={mat_n})")

    mat_brf = os.path.join(SNS_DIR, "Resource", "k5_inq_organ_gun_mat.brf")
    geo_brf = os.path.join(SNS_DIR, "Resource", "k5_inq_organ_gun_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])
    print(f"  Wrote {mat_brf} ({os.path.getsize(mat_brf)} B) & {geo_brf} ({os.path.getsize(geo_brf)} B)")

    # 3. Extract exact Organ Gun reload / recoil / two-handed hold-carry animations from 18th Appenninica/Resource/animaciones.brf
    anim_src = os.path.join(APP_DIR, "Resource", "animaciones.brf")
    rfver, secs = parse_brf_sections(anim_src)
    anim_lookup = {}
    for sec_name, items in secs:
        if sec_name == "skeleton_anim":
            for aname, araw in items:
                anim_lookup[aname] = araw

    want_anims = [
        ("man_reload", "k5_organ_reload"),
        ("musket_anims_new", "k5_organ_recoil"),
        ("staff_cstance_musket", "k5_organ_hold"),
    ]
    anim_out_items = []
    for src_a, dst_a in want_anims:
        assert src_a in anim_lookup, f"Missing anim {src_a} in {anim_src}"
        anim_out_items.append(rename_skeleton_anim_raw(anim_lookup[src_a], dst_a))
        print(f"  Packed skeleton_anim {src_a} -> {dst_a} ({len(anim_out_items[-1])} B)")

    anim_brf = os.path.join(SNS_DIR, "Resource", "k5_inq_organ_gun_anims.brf")
    out_buf = bytearray()
    out_buf += pack_str("rfver ") + struct.pack("<I", 1)
    out_buf += pack_str("skeleton_anim") + struct.pack("<I", len(anim_out_items))
    for item_raw in anim_out_items:
        out_buf += item_raw
    out_buf += pack_str("end")
    with open(anim_brf, "wb") as f:
        f.write(out_buf)
    # Verify round-trip parse!
    _, verify_secs = parse_brf_sections(anim_brf)
    verify_names = [nm for s, its in verify_secs if s == "skeleton_anim" for nm, _ in its]
    assert verify_names == ["k5_organ_reload", "k5_organ_recoil", "k5_organ_hold"], f"Anim verify failed: {verify_names}"
    print(f"  Wrote & verified {anim_brf} ({os.path.getsize(anim_brf)} B): {verify_names}")

    # 4. Generate module_system/k5_inq_organ_gun_items.py
    items_py = os.path.join(SNS_DIR, "module_system", "k5_inq_organ_gun_items.py")
    items_code = '''# -*- coding: utf-8 -*-
# Auto-generated by tools/pack_k5_organ_gun.py
# K5 Inquisition 5-Barrel Handheld Organ Gun (管风琴炮) + Canister Shot
# Model, stats & 9-ball volley blast ported from 18th Appenninica (`itm_organ_gun` / `pipe_gun`)
# Ramrod reload, firing recoil & two-handed cradle hold animations from `animaciones.brf` (`man_reload`, `musket_anims_new`, `staff_cstance_musket`)

from header_items import *
from header_operations import *
from header_triggers import *
from header_item_modifiers import *
imodbits_none = 0
imodbits_missile = imodbit_plain | imodbit_bent | imodbit_large_bag

K5_INQ_ORGAN_GUN_ITEMS = [
  ["k5_inq_organ_gun", "[K5/SALEM] Inquisition 5-Barrel Organ Gun", [("k5_inq_organ_gun", 0)],
   itp_type_musket|itp_merchandise|itp_two_handed|itp_primary|itp_cant_use_on_horseback|itp_cant_reload_on_horseback|itp_cant_reload_while_moving|itp_cant_reload_while_moving_mounted|itp_bonus_against_shield|itp_can_penetrate_shield,
   itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back,
   2850,
   weight(7.8)|abundance(25)|difficulty(0)|spd_rtng(16)|shoot_speed(160)|thrust_damage(52, pierce)|max_ammo(1)|accuracy(40),
   imodbits_none,
   [(ti_on_weapon_attack, [
       (store_trigger_param_1, ":attacker"),
       (position_move_x, pos1, 1),
       (position_move_y, pos1, 138),
       (copy_position, pos2, pos1),
       (position_move_x, pos2, 4),
       (particle_system_burst, "psys_app_musket_smoke", pos1, 16),
       (particle_system_burst, "psys_app_musket_longsmoke", pos1, 7),
       (particle_system_burst, "psys_app_musket_flash", pos1, 8),
       (particle_system_burst, "psys_app_musket_pansmoke", pos2, 10),
       (play_sound, "snd_cannon_shot"),
       (play_sound, "snd_pistol_shot"),
       (try_begin),
         (agent_is_alive, ":attacker"),
         (agent_is_human, ":attacker"),
         (agent_set_animation, ":attacker", "anim_k5_organ_recoil", 1),
       (try_end),
       # Multi-barrel 5-pipe Organ Gun salvo: 8 extra synchronized canister balls (+ 1 primary = 9-ball fan volley!)
       (agent_get_wielded_item, ":wpn", ":attacker", 0),
       (assign, ":spd", 152),
       (convert_to_fixed_point, ":spd"),
       (try_for_range, ":pipe_i", 0, 8),
         (agent_get_look_position, pos3, ":attacker"),
         (copy_position, pos5, pos1),
         (position_copy_rotation, pos5, pos3),
         (store_sub, ":dx", ":pipe_i", 4),
         (val_mul, ":dx", 4),
         (store_random_in_range, ":jdx", -4, 5),
         (val_add, ":dx", ":jdx"),
         (position_move_x, pos5, ":dx"),
         (store_random_in_range, ":dz", -12, 13),
         (position_move_z, pos5, ":dz"),
         (store_random_in_range, ":ry", -2, 3),
         (position_rotate_z, pos5, ":ry"),
         (store_random_in_range, ":rx", -2, 3),
         (position_rotate_x, pos5, ":rx"),
         (add_missile, ":attacker", pos5, ":spd", ":wpn", 0, "itm_k5_inq_organ_shot", 0),
       (try_end),
   ])]],

  ["k5_inq_organ_shot", "[K5/SALEM] Consecrated Organ Gun Canister Shot",
   [("wf_nothing", 0), ("wf_nothing", ixmesh_flying_ammo), ("k5_bullet_bag_silver", ixmesh_inventory)],
   itp_type_bullets|itp_merchandise|itp_can_penetrate_shield|itp_bonus_against_shield, 0,
   680, weight(2.8)|abundance(60)|weapon_length(3)|thrust_damage(10, pierce)|max_ammo(30),
   imodbits_missile],
]
'''
    with open(items_py, "w", encoding="utf-8") as f:
        f.write(items_code)
    print(f"  Wrote {items_py}")

    # 5. Register BRFs in module.ini (idempotent)
    ini_p = os.path.join(SNS_DIR, "module.ini")
    ini = open(ini_p, "r", encoding="utf-8").read()
    changed = False
    for res in ("k5_inq_organ_gun_mat", "k5_inq_organ_gun_geo", "k5_inq_organ_gun_anims"):
        line = f"load_mod_resource = {res}"
        if line not in ini:
            anchor = "load_mod_resource = k1_collegium_phase1_geo"
            assert anchor in ini
            ini = ini.replace(anchor, anchor + "\n" + line, 1)
            changed = True
            print(f"  Registered {line} in module.ini")
    if changed:
        open(ini_p, "w", encoding="utf-8").write(ini)

    # 6. Splice K5_INQ_ORGAN_GUN_ITEMS into module_items.py right before ccoop_new_items_end (idempotent)
    mi_p = os.path.join(SNS_DIR, "module_system", "module_items.py")
    mi = open(mi_p, "r", encoding="utf-8").read()
    if "from k5_inq_organ_gun_items import K5_INQ_ORGAN_GUN_ITEMS" not in mi:
        mi = "from k5_inq_organ_gun_items import K5_INQ_ORGAN_GUN_ITEMS\n" + mi
        splice_anchor = "items = items[:_ccoop_idx] + K1_COLLEGIUM_PHASE1_ITEMS + items[_ccoop_idx:]"
        if splice_anchor in mi:
            mi = mi.replace(
                splice_anchor,
                splice_anchor + "\n_ccoop_idx = next(i for i, x in enumerate(items) if x[0] == 'ccoop_new_items_end')\nitems = items[:_ccoop_idx] + K5_INQ_ORGAN_GUN_ITEMS + items[_ccoop_idx:]",
                1,
            )
        else:
            tail = '\n_ccoop_idx = next(i for i, x in enumerate(items) if x[0] == "ccoop_new_items_end")\nitems = items[:_ccoop_idx] + K5_INQ_ORGAN_GUN_ITEMS + items[_ccoop_idx:]\n'
            mi += tail
        open(mi_p, "w", encoding="utf-8").write(mi)
        print("  Spliced K5_INQ_ORGAN_GUN_ITEMS into module_items.py (before ccoop_new_items_end)")

    # 7. Append k5_organ_reload, k5_organ_recoil, k5_organ_hold to module_animations.py (idempotent, append at end!)
    ma_p = os.path.join(SNS_DIR, "module_system", "module_animations.py")
    ma = open(ma_p, "r", encoding="utf-8").read()
    if '"k5_organ_reload"' not in ma:
        idx = ma.rfind("]")
        assert idx != -1
        add_anims = '''
 # === K5 INQUISITION ORGAN GUN ANIMATIONS (ported from 18th Appenninica / Hongwu Dynasty) ===
 ["k5_organ_reload", 0, amf_priority_reload|amf_use_weapon_speed|amf_play,
   [2.5, "k5_organ_reload", 0, 340, arf_stick_item_to_left_hand|arf_blend_in_3],
 ],
 ["k5_organ_recoil", acf_rot_vertical_bow|acf_anim_length(100), amf_priority_attack|amf_use_weapon_speed|amf_play|amf_client_owner_prediction|amf_rider_rot_crossbow,
   [0.25, "k5_organ_recoil", 0, 17, arf_blend_in_1],
 ],
 ["k5_organ_hold", 0, amf_client_prediction,
   [4.0, "k5_organ_hold", 0, 59, arf_use_stand_progress|arf_cyclic, 0, (0, 0, 0), 0.0],
 ],
]'''
        ma = ma[:idx] + add_anims + ma[idx + 1:]
        open(ma_p, "w", encoding="utf-8").write(ma)
        print("  Appended k5_organ_reload, k5_organ_recoil, k5_organ_hold to module_animations.py")

    print("=== K5 Inquisition 5-Barrel Organ Gun Packed Successfully ===")


if __name__ == "__main__":
    main()
