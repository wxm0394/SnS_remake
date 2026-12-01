from pathlib import Path
#!/usr/bin/env python3
"""
Innsmouth Whaling & Whale-Oil Heavy Industry Gear Extractor for SnS_remake.

Curates thematic equipment from:
  - Paradigm Chronomancer  (tag: [INNS/PC], prefix: inns_pc_)
  - Barbed Wire            (tag: [INNS/BW], prefix: inns_bw_)
  - Between Empires v1.0   (tag: [INNS/BE], prefix: inns_be_)

Outputs:
  - Resource/innsmouth_gear_mat.brf (textures + Linux OpenGL-safe materials)
  - Resource/innsmouth_gear_geo.brf (prefixed meshes + LOD/L-R siblings)
  - Textures/<matched>.dds
  - module_system/innsmouth_gear_items.py (exact stats preserved from item_kinds1.txt)
  - tools/innsmouth_gear_manifest.json
"""
import hashlib
import json
import os
import re
import shutil
import struct
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file

SOURCES = {
    "pc": {
        "dir": os.path.join(GAME_DIR, "Modules", "Paradigm Chronomancer"),
        "tag": "[INNS/PC]",
        "prefix": "inns_pc_",
        "items": [
            # Maritime / Whaler Cutlasses, Tridents & Shields
            "itm_cb_knight_trident_melee",
            "itm_cb_knight_trident_throwing",
            "itm_tdo_paladin_trident",
            "itm_cb_diplomat_cutlass",
            "itm_cb_paladin_cutlass",
            "itm_cb_knight_cutlass",
            "itm_cb_sergeant_cutlass",
            "itm_corsair_horandor",
            "itm_corsair_pike",
            "itm_corsair_dagger",
            "itm_corsair_throwing_daggers",
            "itm_cb_paladin_shield",
            "itm_cb_sergeant_shield",
            "itm_cb_knight_shield",
            # Firearms / Blunderbusses / Flame / Cannons
            "itm_double_shotgun",
            "itm_blunderbus",
            "itm_legendary_blunderbus",
            "itm_lb_golem_cannon",
            "itm_lb_golem_cannon_ball",
            "itm_kanone_napalm_boltbomb",
            "itm_flamethrower",
            "itm_flamethrower_experimental",
            # Deep-Sea Diving & Corsair Gear
            "itm_corsair_eyepatch",
            "itm_corsair_eyepatch_skull",
            "itm_corsair_bosun",
            "itm_corsair_hat",
            "itm_corsair_officer_hat",
            "itm_corsair_captain_hat",
            "itm_corsair_armor_midshipman",
            "itm_corsair_armor_ensign",
            "itm_corsair_armor_lieutenant",
            "itm_corsair_armor_commander",
            "itm_corsair_scale_greaves",
            "itm_corsair_lamellar_greaves",
            "itm_corsair_gloves",
            "itm_mlk_div_armor_vangard",
            "itm_mlk_div_armor_hv_vangard",
            "itm_mlk_div_helm_div",
            "itm_mlk_div_helm_horned",
            "itm_mlk_diving_boots",
            # Steam-Oil Industry / Pyro / Respirators / Engineers
            "itm_mlk_pyro_suit_male",
            "itm_mlk_pyro_suit_female",
            "itm_mlk_gasmask",
            "itm_mlk_gasmask_black",
            "itm_mlk_gasmask_adv",
            "itm_mlk_mdrn_gasmask",
            "itm_mlk_mdrn_gasmask_b",
            "itm_hexer_mask",
            "itm_mlk_pyro_off",
            "itm_mlk_pyro_off1",
            "itm_mlk_pyro_off2",
            "itm_mlk_pyro_off3",
            "itm_mlk_pyro_off4",
            "itm_mlk_helmet_skull",
            "itm_mlk_hat_scarf",
            "itm_mlk_hat_scarf_bck",
            "itm_mlk_hat_scarf_gry",
            "itm_mlk_coat",
            "itm_mlk_coat_gr",
            "itm_mlk_trench",
            "itm_mlk_trench_br",
            "itm_mlk_coat_br",
            "itm_mlk_leather_uniform",
            "itm_mlk_leather_uniform_br",
            "itm_mlk_leather_uniform_re",
            "itm_mlk_pyro_assassin",
            "itm_mlk_pyro_aristocracy",
            "itm_zona_engineer_field_armor",
            "itm_zona_engineer_overalls",
            "itm_zona_engineer_combat_helmet",
            "itm_zona_engineer_chief_helmet",
            "itm_zona_engineer_boots",
            "itm_zona_engineer_h_boots",
            "itm_zona_engineer_gauntlet",
            "itm_zona_engineer_h_gauntlet",
            "itm_lb_engineers_gauntlets",
            "itm_lb_engineers_gauntlets_heavy",
            # Industrial Tools & Whale-Oil / Pyre Trade Goods
            "itm_gibson_spanner",
            "itm_necro_chain_saw1",
            "itm_necro_chain_saw2",
            "itm_grappling_hook",
            "itm_e_tools",
            "itm_industrial_blueprints",
            "itm_fluid_pyre_industrial",
            "itm_pyro_powder",
            "itm_pyre_nitrate",
        ],
    },
    "bw": {
        "dir": os.path.join(GAME_DIR, "Modules", "Barbed Wire"),
        "tag": "[INNS/BW]",
        "prefix": "inns_bw_",
        "items": [
            # Dockyard / Flensing Tools & Weapons
            "itm_spanner_alt",
            "itm_wrench",
            "itm_monkeywrench",
            "itm_crowbar",
            "itm_hand_saw",
            "itm_butchering_knife",
            "itm_trench_knife",
            "itm_trench_knife_1",
            "itm_cleaver",
            "itm_iron_pipe",
            "itm_lead_pipe",
            "itm_makeshift_pipe",
            "itm_pickaxe",
            "itm_shovel_short",
            "itm_shovel",
            "itm_flashlight",
            "itm_brassknuckles",
            # Shotguns / Handcannons / Flamers / Bombs
            "itm_vitzland_sawnoff",
            "itm_shotgun_sawnoff",
            "itm_shotgun_handcannon",
            "itm_shotgun_old",
            "itm_shotgun_short_old",
            "itm_double_barrel_shotgun",
            "itm_double_barrel_shotgun_short",
            "itm_entenaii_shotgun",
            "itm_dominion_shotgun",
            "itm_buckshot_ammo",
            "itm_slug_ammo",
            "itm_flameshot_ammo",
            "itm_flamethrower",
            "itm_flamethrower_vitzland",
            "itm_flamethrower_vitzland_pistol",
            "itm_flamethrower_union",
            "itm_flamethrower_backpack",
            "itm_flamethrower_backpack_union",
            "itm_flameammo",
            "itm_flameammo_burst",
            "itm_grenade_molotov",
            "itm_grenade_miasma",
            "itm_grenade_smoke",
            # Respirators / Welders / Sailors & Boilermen Gear
            "itm_gas_mask_ww",
            "itm_gas_mask_ww_e",
            "itm_gas_mask_ca_90",
            "itm_gas_mask_brown_01",
            "itm_hood_brown_gasmask",
            "itm_hood_with_xm17",
            "itm_welder_mask",
            "itm_welder_mask_ms",
            "itm_vitzland_helmet_gasmask",
            "itm_vitzland_salet_1_gasmask",
            "itm_vitzland_salet_3_gasmask",
            "itm_upgrade_goggle",
            "itm_upgrade_iron_mask_1",
            "itm_upgrade_iron_mask_2",
            "itm_upgrade_iron_mask_3",
            "itm_fisher",
            "itm_fisher_2",
            "itm_fisher_3",
            "itm_mechanic",
            "itm_mechanic_blue",
            "itm_mechanic_brown",
            "itm_mechanic_green",
            "itm_sloppy_trench_coat",
            "itm_tavern_apron",
            # Fuel / Oil Industry / Fish Trade Goods
            "itm_gasoline",
            "itm_empty_oil_barrels",
            "itm_miasma_essence",
            "itm_car_parts",
            "itm_fishing",
            "itm_canned_fish",
        ],
    },
    "be": {
        "dir": os.path.join(GAME_DIR, "Modules", "Between Empires v1.0"),
        "tag": "[INNS/BE]",
        "prefix": "inns_be_",
        "items": [
            # Naval Sidearms & Lee Navy / M1897
            "itm_sidearm_colt_m1851_navy",
            "itm_sidearm_savage_revolver",
            "itm_sidearm_pepperbox1",
            "itm_sidearm_pepperbox2",
            "itm_sidearm_gasser",
            "itm_sidearm_rastgasser",
            "itm_sidearm_colt_dragoon",
            "itm_sidearm_remington1",
            "itm_rifle_winchester_lee",
            "itm_shotgun_winchester_m1897",
            "itm_ammo_pistol",
            # Greatcoats, Top/Wide-Brim Hats, Face-Slot Gas Respirators
            "itm_pru_torso_infantry9",
            "itm_civilian_hat1",
            "itm_civilian_hat2",
            "itm_civilian_hat3",
            "itm_civilian_hat4",
            "itm_gasmask_russian",
            "itm_gasmask_german",
            "itm_gasmask_british",
            "itm_gasmask_french",
            "itm_gasmask_imrovised1",
            "itm_gasmask_imrovised2",
        ],
    },
}

OUTPUT_BRFS = ("innsmouth_gear_mat.brf", "innsmouth_gear_geo.brf")


def load_core_shaders():
    path = os.path.join(GAME_DIR, "CommonRes", "core_shaders.brf")
    with open(path, "rb") as f:
        data = f.read()
    r = bws._R(data)
    out = set()
    while r.o < len(data):
        tag = r.tag().strip().lower()
        if tag == "rfver":
            r.skip(4)
        elif tag == "shader":
            for _ in range(r.u32()):
                out.add(r.tag())
                r.skip(8)
                r.tag()
                for _ in range(r.u32()):
                    r.tag()
                r.skip(16 * r.u32())
        elif tag == "end":
            break
    return out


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
        cap = int(p[pos + 1])
        price = int(p[pos + 2])
        imods = int(p[pos + 3])
        w = float(p[pos + 4])
        abnd = int(p[pos + 5])
        ha = int(p[pos + 6])
        ba = int(p[pos + 7])
        la = int(p[pos + 8])
        diff = int(p[pos + 9])
        hp = int(p[pos + 10])
        spd = int(p[pos + 11])
        ms = int(p[pos + 12])
        wl = int(p[pos + 13])
        ma = int(p[pos + 14])
        td = int(p[pos + 15])
        sd = int(p[pos + 16])
        out[iid] = {
            "disp": disp,
            "meshes": meshes,
            "iflags": iflags,
            "cap": cap,
            "price": price,
            "imods": imods,
            "stats": {
                "weight": w,
                "abundance": abnd,
                "head_armor": ha,
                "body_armor": ba,
                "leg_armor": la,
                "difficulty": diff,
                "hit_points": hp,
                "spd_rtng": spd,
                "shoot_speed": ms,
                "weapon_length": wl,
                "max_ammo": ma,
                "thrust_raw": td,
                "swing_raw": sd,
            },
        }
    return out


def index_mod_brfs(mod_dir):
    ini_path = os.path.join(mod_dir, "module.ini")
    res_dir = os.path.join(mod_dir, "Resource")
    disk = {
        fn.lower(): os.path.join(res_dir, fn)
        for fn in sorted(os.listdir(res_dir))
        if fn.lower().endswith(".brf")
    }
    ordered = []
    seen = set()
    if os.path.isfile(ini_path):
        with open(ini_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if s.startswith("load_mod_resource"):
                    key = (s.split("=", 1)[1].strip() + ".brf").lower()
                    if key in disk and disk[key] not in seen:
                        seen.add(disk[key])
                        ordered.append(disk[key])
    for k in sorted(disk):
        if disk[k] not in seen:
            ordered.append(disk[k])

    idx = {"texture": {}, "material": {}, "mesh": {}}
    mesh_by_base = {}
    for bp in ordered:
        try:
            sc = scan_brf_file(bp, store_raw=True)
        except Exception:
            continue
        for sec in idx:
            for k, v in sc[sec].items():
                if k not in idx[sec]:
                    idx[sec][k] = v
                    if sec == "mesh":
                        mesh_by_base.setdefault(k.split(".")[0], set()).add(k)
    return idx, mesh_by_base


def get_mesh_rig_and_tail(raw):
    r = bws._R(raw)
    name = r.tag()
    mflags = r.u32()
    mat = r.tag()
    tail_off = r.o
    pos_cnt = r.u32()
    r.skip(12 * pos_cnt)
    bone_count = r.u32()
    return name, mflags, mat, raw[tail_off:], bone_count > 0


def sibling_bases(base):
    out = [base]
    if base.endswith("_L"):
        stem = base[:-2]
        out.extend([stem + "_R", stem + "_Lx", stem + "_Rx"])
    elif base.endswith("_R"):
        stem = base[:-2]
        out.extend([stem + "_L", stem + "_Rx", stem + "_Lx"])
    elif base.endswith("L") and any(k in base.lower() for k in ("hand", "gauntlet", "glove")):
        stem = base[:-1]
        out.extend([stem + "R", stem + "Lx", stem + "Rx"])
    elif base.endswith("R") and any(k in base.lower() for k in ("hand", "gauntlet", "glove")):
        stem = base[:-1]
        out.extend([stem + "L", stem + "Rx", stem + "Lx"])
    return out


def safe_shader(orig_sh, is_rigged, has_tangent, mat_info, core_shaders):
    has_bu = bool(mat_info["bu"] and mat_info["bu"].lower() != "none")
    has_sp = bool(mat_info["sp"] and mat_info["sp"].lower() != "none")
    orig_is_skin = ("_skin" in orig_sh or orig_sh.startswith("skin_")) and ("noskin" not in orig_sh)

    if orig_sh in core_shaders:
        # Guard against tangentless bump shaders on Linux OpenGL
        if "bump" in orig_sh and not has_tangent and "nobump" not in orig_sh:
            if is_rigged or orig_is_skin:
                return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
            return "specular_shader" if has_sp else "standart_shader_nobump_nospec"
        # Ensure rigged armors never stay on noskin/agent_shader if mismatched
        if is_rigged and (orig_sh in ("agent_shader", "skeleton_shader") or "noskin" in orig_sh):
            if has_bu and has_tangent:
                return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
            return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
        return orig_sh

    # Map custom shaders (e.g. BW tocan_*) onto Native core_shaders.brf
    if is_rigged or orig_is_skin:
        if has_bu and has_tangent:
            return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
        return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"
    if has_bu and has_tangent:
        return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec_high"
    return "specular_shader" if has_sp else "standart_shader_nobump_nospec"


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def encode_stats_expr(st):
    td = st["thrust_raw"]
    sd = st["swing_raw"]
    td_dmg = td & 0xFF
    td_type = (td >> 8) & 0x3
    sd_dmg = sd & 0xFF
    sd_type = (sd >> 8) & 0x3
    parts = [
        f"weight({st['weight']:.2f})",
        f"abundance({st['abundance']})",
        f"head_armor({st['head_armor']})",
        f"body_armor({st['body_armor']})",
        f"leg_armor({st['leg_armor']})",
        f"difficulty({st['difficulty']})",
        f"hit_points({st['hit_points']})",
        f"spd_rtng({st['spd_rtng']})",
        f"shoot_speed({st['shoot_speed']})",
        f"weapon_length({st['weapon_length']})",
        f"max_ammo({st['max_ammo']})",
        f"thrust_damage({td_dmg}, {td_type})",
        f"swing_damage({sd_dmg}, {sd_type})",
    ]
    return " | ".join(parts)


def main():
    core_shaders = load_core_shaders()

    # Existing resources in CommonRes + Lab Resource (excluding our own outputs)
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

    # Include game root Textures + Lab Textures in DDS hash table to prevent clobbering
    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    os.makedirs(lab_tex_dir, exist_ok=True)
    dds_registry = {}  # lower_name -> (exact_name, md5)
    for fn in sorted(os.listdir(lab_tex_dir)):
        if fn.lower().endswith(".dds"):
            dds_registry[fn.lower()] = (fn, md5_file(os.path.join(lab_tex_dir, fn)))

    tex_raws = []
    seen_tex_names = set()
    mat_raws = []
    seen_mat_names = set()
    mesh_raws = []
    seen_mesh_names = set()
    shader_rewrites = {}

    generated_items = []
    manifest_entries = []

    for mod_key, cfg in SOURCES.items():
        mdir = cfg["dir"]
        prefix = cfg["prefix"]
        tag = cfg["tag"]
        itms = parse_item_kinds(os.path.join(mdir, "item_kinds1.txt"))
        brf_idx, mesh_by_base = index_mod_brfs(mdir)
        mod_tex_dir = os.path.join(mdir, "Textures")
        mod_dds_low = {f.lower(): f for f in os.listdir(mod_tex_dir) if f.lower().endswith(".dds")}

        # Map original mesh/material/texture name -> extracted name for this mod
        mesh_rename = {}
        mat_rename = {}
        tex_rename = {}

        def ensure_tex(tref):
            if not tref or tref.lower() == "none":
                return tref
            if tref in tex_rename:
                return tex_rename[tref]
            # Check if provided purely by CommonRes
            mod_tex_low = {k.lower(): k for k in brf_idx["texture"]}
            cand = None
            for probe in (tref, tref + ".dds"):
                if probe in brf_idx["texture"]:
                    cand = probe
                    break
                if probe.lower() in mod_tex_low:
                    cand = mod_tex_low[probe.lower()]
                    break
            if cand is None:
                if tref in common_res["texture"] or (tref + ".dds") in common_res["texture"]:
                    tex_rename[tref] = tref
                    return tref
                raise RuntimeError(f"[{mod_key}] Unresolved texture {tref!r}")

            base_dds = cand if cand.lower().endswith(".dds") else cand + ".dds"
            src_dds_name = base_dds if os.path.isfile(os.path.join(mod_tex_dir, base_dds)) else mod_dds_low.get(base_dds.lower())
            if not src_dds_name:
                if base_dds in common_res["texture"] or tref in common_res["texture"]:
                    tex_rename[tref] = tref
                    return tref
                raise RuntimeError(f"[{mod_key}] Missing DDS {base_dds!r} in {mod_tex_dir}")

            src_dds_path = os.path.join(mod_tex_dir, src_dds_name)
            src_md5 = md5_file(src_dds_path)

            # Check collision in dds_registry or common_res/lab_existing
            final_dds_name = base_dds
            final_tex_tag = cand
            need_copy = True

            reg = dds_registry.get(base_dds.lower())
            if reg is not None:
                existing_fn, existing_md5 = reg
                if existing_md5 == src_md5 and existing_fn == base_dds:
                    need_copy = False
                else:
                    # Rename cleanly to inns_<mod>_<base>.dds to avoid overwriting or case mismatch!
                    stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                    final_tex_tag = prefix + stem + ".dds"
                    final_dds_name = final_tex_tag
            elif cand in common_res["texture"] or cand in lab_existing["texture"]:
                # Even if not in Lab/Textures, CommonRes already defines this texture name -> namespace if custom DDS!
                stem = cand[:-4] if cand.lower().endswith(".dds") else cand
                final_tex_tag = prefix + stem + ".dds"
                final_dds_name = final_tex_tag

            if need_copy:
                dst_path = os.path.join(lab_tex_dir, final_dds_name)
                shutil.copy2(src_dds_path, dst_path)
                dds_registry[final_dds_name.lower()] = (final_dds_name, src_md5)

            if final_tex_tag not in seen_tex_names and final_tex_tag not in common_res["texture"] and final_tex_tag not in lab_existing["texture"]:
                _, tflags, _ = brf_idx["texture"][cand]
                tex_raws.append(pack_tag(final_tex_tag) + struct.pack("<I", tflags))
                seen_tex_names.add(final_tex_tag)

            # In materials, refs usually omit .dds OR include it; using exact final_tex_tag works in Warband!
            mat_tex_ref = final_tex_tag[:-4] if (final_tex_tag.lower().endswith(".dds") and not tref.lower().endswith(".dds") and final_tex_tag == cand) else final_tex_tag
            # Actually if we renamed tex tag to inns_pc_foo.dds, mat_tex_ref can be inns_pc_foo.dds (exact BRF texture match!)
            if final_tex_tag != cand:
                mat_tex_ref = final_tex_tag
            else:
                mat_tex_ref = cand[:-4] if (not tref.lower().endswith(".dds") and cand.lower().endswith(".dds")) else cand
            tex_rename[tref] = mat_tex_ref
            return mat_tex_ref

        def ensure_material(orig_mat, is_rigged, has_tangent):
            if orig_mat in mat_rename:
                return mat_rename[orig_mat]
            if orig_mat not in brf_idx["material"]:
                if orig_mat in common_res["material"] or orig_mat in lab_existing["material"]:
                    mat_rename[orig_mat] = orig_mat
                    return orig_mat
                raise RuntimeError(f"[{mod_key}] Missing material {orig_mat!r}")
            minfo = brf_idx["material"][orig_mat]
            new_mat = prefix + orig_mat
            new_sh = safe_shader(minfo["shader"], is_rigged, has_tangent, minfo, core_shaders)
            if new_sh != minfo["shader"]:
                k = f"{minfo['shader']} -> {new_sh}"
                shader_rewrites[k] = shader_rewrites.get(k, 0) + 1
            da = ensure_tex(minfo["da"])
            db = ensure_tex(minfo["db"])
            bu = ensure_tex(minfo["bu"])
            en = ensure_tex(minfo["en"])
            sp = ensure_tex(minfo["sp"])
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
            mat_rename[orig_mat] = new_mat
            return new_mat

        def ensure_mesh(orig_base):
            if orig_base == "0":
                return "0"
            if orig_base in mesh_rename:
                return mesh_rename[orig_base]
            if orig_base not in brf_idx["mesh"]:
                if orig_base in common_res["mesh"] or orig_base in lab_existing["mesh"]:
                    mesh_rename[orig_base] = orig_base
                    return orig_base
                raise RuntimeError(f"[{mod_key}] Missing mesh {orig_base!r}")

            new_base = prefix + orig_base
            # Collect exact base + sibling base (_L/_R/_Lx/_Rx) + their .lod* / .1.. sub-meshes
            bases_to_pack = []
            for sb in sibling_bases(orig_base):
                if sb in brf_idx["mesh"] or sb in mesh_by_base:
                    bases_to_pack.append(sb)
            for sb in bases_to_pack:
                new_sb = prefix + sb
                sub_names = sorted(mesh_by_base.get(sb, {sb}))
                for sm in sub_names:
                    suffix = sm[len(sb):]
                    new_sm = new_sb + suffix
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

        for orig_iid in cfg["items"]:
            info = itms[orig_iid]
            new_id = prefix + orig_iid[4:]  # strip "itm_"
            disp = f"{tag} {info['disp']}"
            iflags = info["iflags"]
            cap = info["cap"]
            itype = iflags & 0xFF
            meshes = list(info["meshes"])

            # Special cleanups for broken/foreign-type items
            if mod_key == "bw" and orig_iid in ("itm_flameammo", "itm_flameammo_burst"):
                # Strip dummy_mesh
                meshes = [("ammobelt", 0), ("ammobelt_2", 1)]
            elif mod_key == "be" and orig_iid == "itm_ammo_pistol":
                meshes = [("belt_ammo", 0), ("bullet_projectile", 1), ("belt_ammo", 2)]
            elif mod_key == "be" and orig_iid in ("itm_rifle_winchester_lee", "itm_shotgun_winchester_m1897"):
                # Convert BE's crossbow-hack rifle/shotgun into Native itp_type_musket (17)
                iflags = (iflags & ~0xFF) | 17
                itype = 17
                cap = 0x0000008000080000 | 0x0000000150000000  # itcf_shoot_musket | itcf_reload_musket | itcf_carry_crossbow_back

            # Extract & rename meshes
            packed_meshes = []
            for mname, mbits in meshes:
                if mname == "dummy_mesh":
                    continue
                new_mname = ensure_mesh(mname)
                packed_meshes.append((new_mname, mbits))
            if not packed_meshes:
                raise RuntimeError(f"[{mod_key}] {orig_iid} ended up with 0 meshes!")

            # Native-safe triggers for firearms & flamethrowers
            trig_expr = None
            if itype in (16, 17):
                if "flame" in orig_iid.lower():
                    trig_expr = '[(ti_on_weapon_attack, [(play_sound,"snd_pistol_shot"),(position_move_x, pos1,27),(position_move_y, pos1,45),(particle_system_burst, "psys_torch_fire", pos1, 20),(particle_system_burst, "psys_pistol_smoke", pos1, 14)])]'
                else:
                    trig_expr = '[(ti_on_weapon_attack, [(play_sound,"snd_pistol_shot"),(position_move_x, pos1,27),(position_move_y, pos1,42),(particle_system_burst, "psys_pistol_smoke", pos1, 16)])]'

            generated_items.append({
                "id": new_id,
                "name": disp,
                "meshes": packed_meshes,
                "iflags": iflags,
                "cap": cap,
                "price": info["price"],
                "stats_expr": encode_stats_expr(info["stats"]),
                "imods": info["imods"],
                "trig_expr": trig_expr,
                "source_mod": mod_key.upper(),
                "orig_itm": orig_iid,
                "itype": itype,
            })
            manifest_entries.append({
                "source_mod": cfg["tag"],
                "orig_itm": orig_iid,
                "new_itm": "itm_" + new_id,
                "display_name": disp,
                "type": itype,
                "meshes": [m for m, _ in packed_meshes],
            })

    # Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", "innsmouth_gear_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", "innsmouth_gear_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws)])

    # Write module_system/innsmouth_gear_items.py
    py_path = os.path.join(LAB_DIR, "module_system", "innsmouth_gear_items.py")
    lines = [
        "# Auto-generated by tools/pack_innsmouth_gear.py -- DO NOT EDIT HAND-MADE STATS HERE",
        "from header_items import *",
        "from header_operations import *",
        "from header_triggers import *",
        "",
        "INNSMOUTH_GEAR_ITEMS = [",
    ]
    cur_src = None
    for gi in generated_items:
        if gi["source_mod"] != cur_src:
            cur_src = gi["source_mod"]
            lines.append(f"  # ---- Source: {cur_src} ----")
        mesh_str = ", ".join(f'("{m}", {b})' for m, b in gi["meshes"])
        trig_part = f", {gi['trig_expr']}" if gi["trig_expr"] else ""
        lines.append(
            f'  ["{gi["id"]}", {gi["name"]!r}, [{mesh_str}], '
            f'0x{gi["iflags"]:x}, 0x{gi["cap"]:x}, {gi["price"]}, '
            f'{gi["stats_expr"]}, 0x{gi["imods"]:x}{trig_part}],'
        )
    lines.append("]")
    lines.append("")
    open(py_path, "w", encoding="utf-8").write("\n".join(lines))

    # Splice import into module_items.py cleanly before ccoop_new_items_end
    mi_path = os.path.join(LAB_DIR, "module_system", "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    begin_mk = "# === BEGIN INNSMOUTH GEAR IMPORT ==="
    end_mk = "# === END INNSMOUTH GEAR IMPORT ==="
    if begin_mk in mi and end_mk in mi:
        mi = re.sub(
            re.escape(begin_mk) + r".*?" + re.escape(end_mk) + r"\n?",
            "",
            mi,
            flags=re.DOTALL,
        )
    # Put import at top + extend right before ccoop_new_items_end
    if "from innsmouth_gear_items import INNSMOUTH_GEAR_ITEMS" not in mi:
        mi = "from innsmouth_gear_items import INNSMOUTH_GEAR_ITEMS\n" + mi
    target_end = '["ccoop_new_items_end"'
    assert target_end in mi
    block = f'{begin_mk}\n] + INNSMOUTH_GEAR_ITEMS + [\n{end_mk}\n'
    mi = mi.replace(target_end, block + target_end, 1)
    open(mi_path, "w", encoding="utf-8").write(mi)

    # Register BRFs in module.ini if missing
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    if "load_mod_resource = innsmouth_gear_mat" not in ini:
        anchor = "load_mod_resource = umbar"
        assert anchor in ini
        ini = ini.replace(
            anchor,
            anchor + "\nload_mod_resource = innsmouth_gear_mat\nload_mod_resource = innsmouth_gear_geo",
            1,
        )
        open(ini_path, "w", encoding="utf-8").write(ini)

    # Write manifest JSON
    man_path = os.path.join(LAB_DIR, "tools", "innsmouth_gear_manifest.json")
    manifest = {
        "counts": {
            "items_total": len(manifest_entries),
            "items_pc": sum(1 for x in manifest_entries if x["source_mod"] == "[INNS/PC]"),
            "items_bw": sum(1 for x in manifest_entries if x["source_mod"] == "[INNS/BW]"),
            "items_be": sum(1 for x in manifest_entries if x["source_mod"] == "[INNS/BE]"),
            "textures": len(tex_raws),
            "materials": len(mat_raws),
            "meshes": len(mesh_raws),
        },
        "shader_rewrites": shader_rewrites,
        "items": manifest_entries,
    }
    open(man_path, "w", encoding="utf-8").write(json.dumps(manifest, indent=2, ensure_ascii=False))

    print("Innsmouth Gear Packed Successfully!")
    print("  Counts:", manifest["counts"])
    print("  Shader rewrites:", shader_rewrites)
    print("  BRF sizes:", os.path.getsize(mat_brf), os.path.getsize(geo_brf))


if __name__ == "__main__":
    main()
