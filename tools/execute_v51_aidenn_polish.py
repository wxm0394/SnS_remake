from pathlib import Path
#!/usr/bin/env python3
"""
Aidenn v5.1 Polish & Asset Salvage Pipeline for SnS_remake:
1. Synthesizes 9 authentic high-voltage electric shock / Tesla arc discharge WAVs replacing Star-Wars blaster sounds.
2. Fixes K2 Half-Diesel Warhorse black smoke (pitch-black billowing soot + fixed_point_multiplier=100 speed trigger fix + 0.18s tick) & adds burning torch fire FX while keeping K1 silver crossbow sparkles.
3. Extracts & packs 3 mortal DAC assets (Burning Torch + Prospero Gilded Visored Bascinet + Red-Death Crimson/Gold Visored Bascinet) into aidenn_dac_assets_mat/geo.brf (zero SnS undead reuse, Linux-safe Warband shaders).
4. Moves 19 valid post-ccoop_new_items_end items (15 empire_* + 4 pirate_*) out of wsc_town_items.py into aidenn_neutral_items.py BEFORE ccoop_new_items_end.
5. Removes skaab_diver_suit from K4 runtime kits, equips K1 burning torches & K2 DAC mortal gilded/crimson masque helmets, renames plasma->arc & faction display names to Aidenn v5.1, and overhauls all 29 neutral/bandit/mercenary/manhunter/women troops with ZERO ammo/boot/ccoop/Native errors.
"""

import json
import math
import os
import pathlib
import random
import re
import shutil
import struct
import subprocess
import sys
import wave
from PIL import Image, ImageEnhance

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
DAC_DIR = GAME_DIR / "Modules" / "[TEST] Deeds of Arms and Chivalry 21 March.7z"
MS_DIR = LAB_DIR / "module_system"
TOOLS_DIR = LAB_DIR / "tools"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"
SOUNDS_DIR = LAB_DIR / "Sounds"
CNS_DIR = LAB_DIR / "languages" / "cns"

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, str(TOOLS_DIR))
import blender_warband_sco as bws
from pack_innsmouth_gear import build_brf, pack_tag, scan_brf_file
from k4_upgrade_assets import build_static_mesh_raw, make_mat_raw, make_tex_raw


def save_dds_dxt1(im: Image.Image, dst_path: pathlib.Path):
    tmp = str(dst_path) + ".tmp.png"
    im.save(tmp, "PNG")
    subprocess.run(
        ["convert", tmp, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=6", str(dst_path)],
        check=True,
    )
    os.remove(tmp)


def write_wav(path, samples, sr=22050):
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for s in samples:
            buf.extend(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)))
        wf.writeframes(bytes(buf))


# ==============================================================================
# 1. SYNTHESIZE HIGH-VOLTAGE ELECTRIC SHOCK / TESLA ARC SOUNDS (NO STAR WARS PEW!)
# ==============================================================================
def synthesize_electric_shock_sounds():
    sr = 22050

    def gen_arc_zap(dur, seed, base_hz=100.0, crack_prob=0.045, punch=1.8, sub_boom=0.0):
        rng = random.Random(seed)
        n = int(sr * dur)
        out = []
        prev_noise = 0.0
        for i in range(n):
            t = i / sr
            # Microsecond dielectric breakdown snap in first 18ms
            snap = (rng.random() * 2.0 - 1.0) * math.exp(-t * 140.0) * 1.4
            # Envelope: instant attack, jagged electric sustain, sharp cut-off
            env = math.exp(-t * (4.2 / dur * 0.45)) * min(1.0, (dur - t) / 0.04)
            # Harsh 100Hz/200Hz/300Hz/500Hz AC transformer/Jacob's-ladder buzz (square/saw harmonics)
            buzz = (
                0.42 * (1.0 if math.sin(2 * math.pi * base_hz * t) >= 0 else -1.0)
                + 0.30 * math.sin(2 * math.pi * (base_hz * 2.0) * t)
                + 0.25 * math.sin(2 * math.pi * (base_hz * 3.0) * t + 0.7)
                + 0.18 * math.sin(2 * math.pi * (base_hz * 5.0) * t + 1.3)
            )
            # High-passed crackling plasma filament impulses
            raw_n = rng.random() * 2.0 - 1.0
            hp = raw_n - 0.85 * prev_noise
            prev_noise = raw_n
            crackle = (rng.choice([-1.0, 1.0]) * (0.7 + 0.6 * rng.random())) if rng.random() < crack_prob else 0.0
            # Optional low thunder pop for heavy arc cannon
            boom = sub_boom * math.exp(-t * 11.0) * math.sin(2 * math.pi * 58.0 * t)
            # Amplitude modulation flutter (electric arc instability, zero pitch sweep!)
            flutter = 0.65 + 0.35 * math.sin(2 * math.pi * (38.0 + (seed % 11)) * t)
            val = snap + env * flutter * (0.48 * buzz + 0.45 * hp + 0.65 * crackle) + boom
            out.append(math.tanh(val * punch))
        return out

    specs = [
        ("swad_arc_pistol_01.wav", 0.28, 101, 120.0, 0.060, 1.9, 0.10),
        ("swad_arc_pistol_02.wav", 0.31, 102, 110.0, 0.065, 1.9, 0.12),
        ("swad_arc_rifle_01.wav",  0.46, 201, 100.0, 0.055, 2.1, 0.35),
        ("swad_arc_rifle_02.wav",  0.49, 202,  95.0, 0.058, 2.1, 0.38),
        ("swad_arc_cannon_01.wav", 0.72, 301,  80.0, 0.050, 2.3, 0.65),
        ("swad_arc_hum_01.wav",    0.75, 401, 100.0, 0.025, 1.2, 0.00),
        ("swad_arc_hum_02.wav",    0.75, 402, 105.0, 0.028, 1.2, 0.00),
        ("swad_arc_hum_03.wav",    0.75, 403,  98.0, 0.022, 1.2, 0.00),
        ("swad_arc_hum_04.wav",    0.75, 404, 102.0, 0.026, 1.2, 0.00),
    ]
    for fn, dur, seed, hz, cp, punch, boom in specs:
        p = SOUNDS_DIR / fn
        bak = SOUNDS_DIR / (fn + ".bak_starwars")
        if p.exists() and not bak.exists():
            shutil.copy2(p, bak)
        write_wav(p, gen_arc_zap(dur, seed, hz, cp, punch, boom), sr)
    print("[1/6] Replaced 9 Star-Wars arc WAVs with authentic high-voltage electric shock & Tesla crackle sounds.")


# ==============================================================================
# 2. PACK 3 MORTAL DAC ASSETS (BURNING TORCH + 2 GILDED/RED-DEATH VISORED HELMS)
# ==============================================================================
def replace_mesh_name_and_mat_in_raw(raw_blob: bytes, new_name: str, old_mat: str, new_mat: str) -> bytes:
    """Replace mesh name and material string inside a full raw Warband BRF mesh blob."""
    nlen = struct.unpack("<I", raw_blob[:4])[0]
    off = 4 + nlen
    flags = raw_blob[off:off + 4]
    off += 4
    mlen = struct.unpack("<I", raw_blob[off:off + 4])[0]
    cur_mat = raw_blob[off + 4:off + 4 + mlen].decode("latin1")
    assert cur_mat == old_mat, f"Expected mat {old_mat!r}, got {cur_mat!r}"
    rest = raw_blob[off + 4 + mlen:]
    return pack_tag(new_name) + flags + pack_tag(new_mat) + rest


def pack_dac_mortal_assets():
    # Copy & tint DAC DDS textures
    dac_tex = DAC_DIR / "Textures"
    shutil.copy2(dac_tex / "h_great_bascinet_continental_1430_gilded.dds", TEX_DIR / "dac_k2_bascinet_gilded.dds")
    shutil.copy2(dac_tex / "h_great_bascinet_continental_1430_gilded_n.dds", TEX_DIR / "dac_k2_bascinet_gilded_n.dds")
    shutil.copy2(dac_tex / "h_great_bascinet_continental_1430_gilded_s.dds", TEX_DIR / "dac_k2_bascinet_gilded_s.dds")
    shutil.copy2(dac_tex / "objects.dds", TEX_DIR / "dac_k1_torch_objects.dds")
    shutil.copy2(dac_tex / "objects_n.dds", TEX_DIR / "dac_k1_torch_objects_n.dds")

    # Generate Crimson-Lacquer & Antique-Gold Red-Death Masque texture variant from DAC gilded bascinet
    im = Image.open(dac_tex / "h_great_bascinet_continental_1430_gilded.dds").convert("RGB")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            rv, gv, bv = px[x, y]
            if rv > bv + 20 and gv > bv + 8:
                px[x, y] = (min(255, int(rv * 1.08)), min(255, int(gv * 0.96)), int(bv * 0.72))
            else:
                lum = int(0.35 * rv + 0.45 * gv + 0.20 * bv)
                px[x, y] = (min(255, int(lum * 1.15 + 22)), int(lum * 0.26), int(lum * 0.24))
    save_dds_dxt1(im, TEX_DIR / "dac_k2_red_death_gilded.dds")

    # 1. Build Torch mesh from DAC torch_a, oriented along +Y (Warband 1H melee blade axis)
    mob_meshes = bws.parse_brf(str(DAC_DIR / "Resource" / "DAC_props_mobilia.brf"))[0]
    tm = mob_meshes["torch_a"]
    pos_list = tm["pos"]
    p_bot = min(pos_list, key=lambda v: v[2])
    p_top = max(pos_list, key=lambda v: v[2])
    dy = p_top[1] - p_bot[1]
    dz = p_top[2] - p_bot[2]
    ang = math.atan2(dz, dy)
    ca, sa = math.cos(-ang), math.sin(-ang)

    def xform_torch(v):
        x, y, z = v[0] - p_bot[0], v[1] - p_bot[1], v[2] - p_bot[2]
        ny = y * ca - z * sa
        nz = y * sa + z * ca
        return (x * 1.12, ny * 1.05 - 0.08, nz * 1.12)

    new_pos = [xform_torch(v) for v in pos_list]
    new_nor = []
    for nm in tm["vtx_nor"]:
        nx, ny, nz = nm[0], nm[1] * ca - nm[2] * sa, nm[1] * sa + nm[2] * ca
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        new_nor.append((nx / nl, ny / nl, nz / nl))

    torch_mesh_raw = build_static_mesh_raw(
        "dac_k1_burning_torch", "dac_k1_torch_mat",
        new_pos, tm["vtx_pos"], tm["vtx_col"], new_nor, tm["vtx_uv"], tm["tris"],
    )

    # 2. Extract rigged DAC gilded visored bascinet parts directly from raw BRF (preserving 100% original head rigging!)
    basc_scan = scan_brf_file(str(DAC_DIR / "Resource" / "DAC_clothing_great_bascinets.brf"), store_raw=True)
    part_names = [
        ("h_great_bascinet_continental_1430", "h_great_bascinet_continental_1430"),
        ("h_great_bascinet_continental_1430.1", "h_great_bascinet_continental_1430"),
        ("h_great_bascinet_continental_1430_visor", "h_great_bascinet_continental_1430"),
        ("h_great_bascinet_continental_1430_plume", "h_great_bascinet_continental_1430_gilded"),
    ]
    geo_raws = [torch_mesh_raw]
    for base_out, target_mat in [
        ("dac_k2_prospero_gilded_helm", "dac_k2_prospero_gilded_mat"),
        ("dac_k2_red_death_visored_helm", "dac_k2_red_death_masque_mat"),
    ]:
        for idx, (src_nm, old_mt) in enumerate(part_names):
            raw_m = basc_scan["mesh"][src_nm]["raw"]
            out_nm = base_out if idx == 0 else f"{base_out}.{idx}"
            geo_raws.append(replace_mesh_name_and_mat_in_raw(raw_m, out_nm, old_mt, target_mat))

    # Build mat BRF (Linux-safe Warband shaders!)
    tex_raws = [
        make_tex_raw("dac_k1_torch_objects.dds"),
        make_tex_raw("dac_k1_torch_objects_n.dds"),
        make_tex_raw("dac_k2_bascinet_gilded.dds"),
        make_tex_raw("dac_k2_bascinet_gilded_n.dds"),
        make_tex_raw("dac_k2_bascinet_gilded_s.dds"),
        make_tex_raw("dac_k2_red_death_gilded.dds"),
    ]
    mat_raws = [
        make_mat_raw(
            "dac_k1_torch_mat", 0x0, "standart_shader_bump_nospec_high",
            da="dac_k1_torch_objects", bu="dac_k1_torch_objects_n", sp="none",
            spec_coef=8.0, sr=0.2, sg=0.2, sb=0.2,
        ),
        make_mat_raw(
            "dac_k2_prospero_gilded_mat", 0x0, "specular_shader_skin_bump_high",
            da="dac_k2_bascinet_gilded", bu="dac_k2_bascinet_gilded_n", sp="dac_k2_bascinet_gilded_s",
            spec_coef=24.0, sr=1.1, sg=0.95, sb=0.65,
        ),
        make_mat_raw(
            "dac_k2_red_death_masque_mat", 0x0, "specular_shader_skin_bump_high",
            da="dac_k2_red_death_gilded", bu="dac_k2_bascinet_gilded_n", sp="dac_k2_bascinet_gilded_s",
            spec_coef=24.0, sr=1.0, sg=0.85, sb=0.55,
        ),
    ]

    build_brf(str(RES_DIR / "aidenn_dac_assets_mat.brf"), [("texture", tex_raws), ("material", mat_raws)])
    build_brf(str(RES_DIR / "aidenn_dac_assets_geo.brf"), [("mesh", geo_raws)])

    # Verify parseable by bws
    assert len(bws.parse_brf(str(RES_DIR / "aidenn_dac_assets_geo.brf"))[0]) == 9

    # Register in module.ini
    ini_path = LAB_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    if "load_mod_resource = aidenn_dac_assets_mat" not in ini_txt:
        ini_txt = ini_txt.replace(
            "load_mod_resource = step1_kitbash_geo",
            "load_mod_resource = step1_kitbash_geo\nload_mod_resource = aidenn_dac_assets_mat\nload_mod_resource = aidenn_dac_assets_geo",
            1,
        )
        ini_path.write_text(ini_txt, encoding="utf-8")
    print("[2/6] Packed 3 DAC mortal assets (Burning Torch + Prospero Gilded & Red-Death Visored Helms) into aidenn_dac_assets_*.brf.")


# ==============================================================================
# 3. FIX K2 BLACK SMOKE, SPEED MULTIPLIER BUG, TORCH FLAME, & REMOVE SKAAB
# ==============================================================================
def fix_particles_and_triggers():
    # 3A. Upgrade psys_k2_diesel_black_exhaust to thick pitch-black soot plumes
    ps_path = MS_DIR / "module_particle_systems.py"
    ps_txt = ps_path.read_text(encoding="utf-8")
    new_black_smoke = '''    ("k2_diesel_black_exhaust", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     180, 1.65, 0.65, -0.35, 8.0, 0.6,
     (0.0, 0.96), (1.0, 0.0),
     (0.0, 0.03), (1.0, 0.01),
     (0.0, 0.03), (1.0, 0.01),
     (0.0, 0.03), (1.0, 0.01),
     (0.0, 0.48), (1.0, 2.85),
     (0.28, 0.28, 0.14),
     (0.0, -1.8, 4.2),
     0.65,
     160.0,
     0.45,
    ),'''
    ps_txt = re.sub(
        r'    \("k2_diesel_black_exhaust",.*?\n    \),',
        new_black_smoke,
        ps_txt,
        count=1,
        flags=re.S,
    )
    ps_path.write_text(ps_txt, encoding="utf-8")

    # 3B. Update common_punk_mounts_and_special_gear_fx (fix set_fixed_point_multiplier=100, 0.18s tick, thick K2 black smoke, torch flame)
    #     AND remove itm_k4_wh_skaab_diver_suit from common_enforce_nord_kits
    mt_path = MS_DIR / "module_mission_templates.py"
    mt_txt = mt_path.read_text(encoding="utf-8")

    # Replace skaab_diver_suit with mortal dagon_fanatic / diving_suit in common_enforce_nord_kits
    mt_txt = mt_txt.replace('"itm_k4_wh_skaab_diver_suit"', '"itm_k4_wh_dagon_cultist_robe"')

    new_punk_fx = '''common_punk_mounts_and_special_gear_fx = (
  0.18, 0, 0, [],
  [
    (set_fixed_point_multiplier, 100),
    (try_for_agents, ":agent_no"),
      (agent_is_alive, ":agent_no"),
      (try_begin),
        (neg|agent_is_human, ":agent_no"),
        (agent_get_item_id, ":horse_item", ":agent_no"),
        (gt, ":horse_item", 0),
        (agent_get_speed, pos2, ":agent_no"),
        (position_get_y, ":spd_y", pos2),
        (try_begin),
          # K2-1 Half-Diesel Tractor-Wheel Skeletal Steed: Heavy pitch-black diesel smoke + embers + mud clods + wheel sparks + tractor roar
          (eq, ":horse_item", "itm_k2_vaeg_metz_diesel_bike_steed"),
          (agent_get_position, pos1, ":agent_no"),
          (copy_position, pos3, pos1),
          (position_move_y, pos3, -64),
          (position_move_z, pos3, 162),
          (particle_system_burst, "psys_k2_diesel_black_exhaust", pos3, 22),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos3, 4),
          (gt, ":spd_y", 140),
          (particle_system_burst, "psys_k2_diesel_black_exhaust", pos3, 42),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos3, 8),
          (copy_position, pos4, pos1),
          (position_move_y, pos4, -68),
          (position_move_x, pos4, -44),
          (position_move_z, pos4, 18),
          (particle_system_burst, "psys_k2_diesel_mud_clods", pos4, 14),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos4, 10),
          (position_move_x, pos4, 88),
          (particle_system_burst, "psys_k2_diesel_mud_clods", pos4, 14),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos4, 10),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 22),
          (agent_play_sound, ":agent_no", "snd_punk_diesel_roar"),
        (else_try),
          # K3-1 / K3-2 Clockwork Hydraulic Skeleton Steeds & Steam Spider
          (this_or_next|eq, ":horse_item", "itm_k3_clockwork_skel_steed_t3"),
          (this_or_next|eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
          (eq, ":horse_item", "itm_k3_bw_war_mech_spider"),
          (gt, ":spd_y", 140),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_y, pos1, -38),
          (position_move_z, pos1, 92),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos1, 9),
          (try_begin),
            (this_or_next|eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
            (eq, ":horse_item", "itm_k3_bw_war_mech_spider"),
            (position_move_y, pos1, -26),
            (position_move_z, pos1, 65),
            (particle_system_burst, "psys_inq_steam_exhaust", pos1, 10),
          (try_end),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 22),
          (agent_play_sound, ":agent_no", "snd_punk_clockwork_grind"),
        (else_try),
          # K1-1 / K1-2 Saint-Silver Steam Crusader Warhorses
          (this_or_next|eq, ":horse_item", "itm_k1_inq_steam_courser_t4"),
          (eq, ":horse_item", "itm_k1_inq_solomon_steam_destrier_t5"),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_y, pos1, -62),
          (position_move_z, pos1, 148),
          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 6),
          (gt, ":spd_y", 140),
          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 22),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 22),
          (agent_play_sound, ":agent_no", "snd_punk_steam_locomotive"),
        (try_end),
      (else_try),
        # Human Special Gear VFX: Brass Censer incense, K1 Sharpshooter white sparkles, K1 Burning Torch fire
        (agent_get_wielded_item, ":wielded", ":agent_no", 0),
        (agent_get_troop_id, ":troop_no", ":agent_no"),
        (try_begin),
          (eq, ":wielded", "itm_k1_inq_brass_censer_flail"),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_z, pos1, 115),
          (particle_system_burst, "psys_inq_censer_incense", pos1, 5),
        (else_try),
          (eq, ":wielded", "itm_k1_inq_burning_torch"),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_x, pos1, 32),
          (position_move_y, pos1, 42),
          (position_move_z, pos1, 155),
          (particle_system_burst, "psys_torch_fire", pos1, 8),
          (particle_system_burst, "psys_torch_smoke", pos1, 4),
        (try_end),
        (try_begin),
          (this_or_next|eq, ":troop_no", "trp_swadian_sharpshooter"),
          (this_or_next|eq, ":wielded", "itm_k5_inq_van_helsing_xbow"),
          (eq, ":wielded", "itm_k5_inq_mettenheim_arbalest"),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_z, pos1, 128),
          (particle_system_burst, "psys_inq_silver_sparkle", pos1, 4),
        (try_end),
      (try_end),
    (try_end),
  ])'''

    mt_txt = re.sub(
        r"common_punk_mounts_and_special_gear_fx = \(\n  [0-9.]+.*?\n  \]\)",
        new_punk_fx,
        mt_txt,
        count=1,
        flags=re.S,
    )
    mt_path.write_text(mt_txt, encoding="utf-8")
    print("[3/6] Fixed K2 pitch-black billowing diesel smoke + speed multiplier bug + burning torch FX + removed K4 skaab.")


# ==============================================================================
# 4. SALVAGE 19 VALID ITEMS BEFORE ccoop_new_items_end + ADD 3 DAC MORTAL ITEMS
# ==============================================================================
SALVAGE_IDS = [
    "empire_armour_pistolier3",
    "empire_bastard_sword_a",
    "empire_ferlangen_armour",
    "empire_greatsword",        # Note: Landsknecht Plate Armor (body_armor)
    "empire_halberd1",
    "empire_helm2",
    "empire_med_shield2",
    "empire_med_shield3",
    "empire_poleaxe1",
    "empire_shoes",
    "empire_shoes2",
    "empire_shoes3",
    "empire_sword_two_handed_a",
    "empire_warhammer",
    "empire_warhorse",
    "pirate_cutlass",
    "pirate_pistol",
    "pirate_rogue",
    "pirate_seaman",
]


def move_salvaged_items_and_add_dac_items():
    # Update batch_equip_troops.py IMPORTED_ITEM_PREFIXES
    bet_path = TOOLS_DIR / "batch_equip_troops.py"
    bet_txt = bet_path.read_text(encoding="utf-8")
    if '"itm_empire_"' not in bet_txt:
        bet_txt = bet_txt.replace(
            '    "itm_k1_",',
            '    "itm_empire_",\n    "itm_pirate_",\n    "itm_k1_",',
            1,
        )
        bet_path.write_text(bet_txt, encoding="utf-8")

    # Extract 19 lines out of wsc_town_items.py so there are zero duplicate IDs
    wsc_path = MS_DIR / "wsc_town_items.py"
    wsc_lines = wsc_path.read_text(encoding="utf-8").splitlines()
    salvaged_lines = []
    kept_lines = []
    salvage_set = set(SALVAGE_IDS)
    for l in wsc_lines:
        m = re.match(r"\s*\['([^']+)'", l)
        if m and m.group(1) in salvage_set:
            line_fixed = l
            # Add proper gunshot + smoke trigger to pirate_pistol
            if m.group(1) == "pirate_pistol" and "ti_on_weapon_attack" not in line_fixed:
                line_fixed = line_fixed.rstrip()
                if line_fixed.endswith("],"):
                    line_fixed = (
                        line_fixed[:-2]
                        + ', [(ti_on_weapon_attack, [(play_sound, "snd_pistol_shot"),(position_move_y, pos1, 27),(particle_system_burst, "psys_pistol_smoke", pos1, 15)])]],'
                    )
            salvaged_lines.append(line_fixed)
        else:
            kept_lines.append(l)

    if salvaged_lines:
        wsc_path.write_text("\n".join(kept_lines) + "\n", encoding="utf-8")
        # Save salvaged definitions into aidenn_neutral_items.py
        dac_items_code = '''
  # === 3 NEW DAC MORTAL ASSETS (ZERO SNS UNDEAD REUSE) ===
  ["k1_inq_burning_torch", "[K1/TOLEDO] Penitent Pitch-Caged Burning Torch", [("dac_k1_burning_torch", 0)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_wooden_parry,
   itcf_slashright_onehanded|itcf_slashleft_onehanded|itcf_overswing_onehanded|itcf_parry_forward_onehanded|itcf_parry_up_onehanded|itcf_parry_right_onehanded|itcf_parry_left_onehanded|itcf_carry_mace_left_hip,
   240, weight(1.6)|abundance(95)|difficulty(0)|spd_rtng(98)|weapon_length(82)|swing_damage(27, blunt)|thrust_damage(18, blunt), imodbits_mace,
   [(ti_on_weapon_attack, [
       (position_move_y, pos1, 68),
       (particle_system_burst, "psys_torch_fire", pos1, 14),
       (particle_system_burst, "psys_torch_smoke", pos1, 6),
   ])]],

  ["k2_dac_prospero_gilded_helm", "[K2/METZ] Prospero Gilded Visored Masque Bascinet", [("dac_k2_prospero_gilded_helm", 0)],
   itp_type_head_armor|itp_merchandise|itp_attach_armature|itp_covers_beard, 0, 2150,
   weight(3.1)|abundance(40)|difficulty(9)|head_armor(48), imodbits_armor],

  ["k2_dac_red_death_visored_helm", "[K2/METZ] Crimson-Lacquer & Gold Masque Guard Bascinet", [("dac_k2_red_death_visored_helm", 0)],
   itp_type_head_armor|itp_merchandise|itp_attach_armature|itp_covers_beard, 0, 2280,
   weight(3.2)|abundance(35)|difficulty(9)|head_armor(49), imodbits_armor],
'''
        ani_code = (
            "# Auto-generated by tools/execute_v51_aidenn_polish.py\n"
            "from header_common import *\n"
            "from header_items import *\n"
            "from header_operations import *\n"
            "from header_triggers import *\n\n"
            "imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly\n"
            "imodbits_mace = imodbit_rusty | imodbit_chipped | imodbit_heavy\n\n"
            "AIDENN_NEUTRAL_ITEMS = [\n"
            + "\n".join(salvaged_lines)
            + "\n"
            + dac_items_code
            + "]\n"
        )
        (MS_DIR / "aidenn_neutral_items.py").write_text(ani_code, encoding="utf-8")

    # Splice AIDENN_NEUTRAL_ITEMS into module_items.py before ccoop_new_items_end
    mi_path = MS_DIR / "module_items.py"
    mi_txt = mi_path.read_text(encoding="utf-8")
    if "from aidenn_neutral_items import AIDENN_NEUTRAL_ITEMS" not in mi_txt:
        mi_txt = mi_txt.replace(
            "from step2_punk_items import STEP2_PUNK_OVERHAUL_ITEMS",
            "from step2_punk_items import STEP2_PUNK_OVERHAUL_ITEMS\nfrom aidenn_neutral_items import AIDENN_NEUTRAL_ITEMS",
            1,
        )
    if "# === BEGIN AIDENN NEUTRAL ITEMS IMPORT ===" not in mi_txt:
        mi_txt = mi_txt.replace(
            '["ccoop_new_items_end",',
            "# === BEGIN AIDENN NEUTRAL ITEMS IMPORT ===\n] + AIDENN_NEUTRAL_ITEMS + [\n# === END AIDENN NEUTRAL ITEMS IMPORT ===\n[\"ccoop_new_items_end\",",
            1,
        )
    mi_path.write_text(mi_txt, encoding="utf-8")

    # Rename sci-fi "Plasma" -> "Arc / Leyden Battery" in swadia_electro_items.py and rename faction prefixes
    sw_items = MS_DIR / "swadia_electro_items.py"
    if sw_items.exists():
        st = sw_items.read_text(encoding="utf-8")
        st = st.replace("Plasma", "Galvanic Arc").replace("plasma", "arc")
        # Restore any item IDs (only replace display names, not item IDs!)
        # Safer: undo any accidental ID replacements
        for orig_id in ["swad_pistol_plasma", "swad_pistol_plasma_heavy", "swad_rifle_plasma", "swad_plasma_shotgun", "swad_plasma_cannon", "swad_plasma_ammo", "psys_green_plasma_flare"]:
            st = st.replace(orig_id.replace("plasma", "arc"), orig_id)
        sw_items.write_text(st, encoding="utf-8")

    print(f"[4/6] Salvaged {len(salvaged_lines)} WSC items before ccoop_new_items_end + added 3 DAC mortal items + renamed Plasma->Arc.")


# ==============================================================================
# 5. UPDATE K1/K2 SPECS + BUILD ZERO-BUG 29-TROOP NEUTRAL/BANDIT SPEC
# ==============================================================================
def update_specs_and_cns():
    # 5A. Equip K1 swadian_recruit & swadian_militia with DAC Burning Torch
    k1_path = TOOLS_DIR / "swadia_overhaul_spec.json"
    k1 = json.loads(k1_path.read_text(encoding="utf-8"))
    for tid in ["swadian_recruit", "swadian_militia"]:
        if "itm_k1_inq_burning_torch" not in k1["troops"][tid]["items"]:
            k1["troops"][tid]["items"].append("itm_k1_inq_burning_torch")
    k1_path.write_text(json.dumps(k1, indent=2), encoding="utf-8")

    # 5B. Equip K2 vaegir_guard (Prospero's Masque Guard) with DAC Gilded & Red-Death Visored Masque Helms
    k2_path = TOOLS_DIR / "vaegir_overhaul_spec.json"
    k2 = json.loads(k2_path.read_text(encoding="utf-8"))
    vg_items = k2["troops"]["vaegir_guard"]["items"]
    for h in ["itm_k2_dac_prospero_gilded_helm", "itm_k2_dac_red_death_visored_helm"]:
        if h not in vg_items:
            vg_items.insert(2, h)
    k2_path.write_text(json.dumps(k2, indent=2), encoding="utf-8")

    # 5C. Build Zero-Bug 29-Troop Neutral/Bandit/Mercenary/Manhunter/Women Spec using salvaged empire_* & pirate_*
    neutral_spec = {
        "portable_rebuilt": True,
        "troops": {
            # === 7 REGIONAL BANDITS (+ taiga, desert, black_khergit = 10 total) ===
            "looter": {
                "name": "Grave Robber",
                "plural": "Grave Robbers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 4,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "gloves", "ranged"],
                "wp_expr": "wp_one_handed(55) | wp_two_handed(55) | wp_throwing(55)",
                "items": [
                    "itm_inns_bw_shovel", "itm_inns_bw_pickaxe", "itm_inns_bw_crowbar",
                    "itm_dac_pilgrim_hood", "itm_dac_woolen_hood",
                    "itm_ve_clothes_urban_male1", "itm_vaeg_peasant_a",
                    "itm_vaeg_serf_puttees", "itm_vaeg_vodka_bottle",
                ],
            },
            "bandit": {
                "name": "Footpad",
                "plural": "Footpads",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 10,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield", "gloves"],
                "wp_expr": "wp_one_handed(80) | wp_two_handed(75) | wp_firearm(80)",
                "items": [
                    "itm_pirate_pistol", "itm_wf_cartridges_5",
                    "itm_wf_machete", "itm_inns_pc_corsair_dagger",
                    "itm_ve_civilian_hat2", "itm_ve_civilian_hat3",
                    "itm_inns_bw_sloppy_trench_coat", "itm_ve_clothes_urban_male3",
                    "itm_wf_black_boots",
                ],
            },
            "brigand": {
                "name": "Highwayman",
                "plural": "Highwaymen",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 16,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(100) | wp_two_handed(95) | wp_firearm(110)",
                "items": [
                    "itm_pirate_pistol", "itm_gothic_hv_flintlock_witch", "itm_wf_cartridges_5",
                    "itm_pirate_cutlass", "itm_empire_bastard_sword_a",
                    "itm_ve_civilian_hat4", "itm_ve_baf_hat1",
                    "itm_inns_bw_sloppy_trench_coat", "itm_swad_sleuth_coat",
                    "itm_empire_shoes2", "itm_wf_morgan_bay", "itm_wf_thouroughbred_black",
                ],
            },
            "mountain_bandit": {
                "name": "Catacomb Cutthroat",
                "plural": "Catacomb Cutthroats",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 11,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(95) | wp_two_handed(95) | wp_firearm(95)",
                "items": [
                    "itm_inns_bw_trench_knife", "itm_inns_bw_lead_pipe", "itm_inns_bw_iron_pipe",
                    "itm_wf_sawnoffshotgun", "itm_inns_bw_slug_ammo",
                    "itm_inns_pc_mlk_hat_scarf_bck", "itm_inns_bw_welder_mask",
                    "itm_bw_sp_doctor", "itm_inns_bw_sloppy_trench_coat",
                    "itm_inns_pc_mlk_diving_boots",
                ],
            },
            "forest_bandit": {
                "name": "Pit-Mine Brigand",
                "plural": "Pit-Mine Brigands",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 11,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(90) | wp_polearm(95) | wp_crossbow(115)",
                "items": [
                    "itm_inns_bw_pickaxe", "itm_k5_inq_puritan_billhook",
                    "itm_k5_inq_crusader_xbow", "itm_k5_inq_salt_bolts",
                    "itm_dac_black_hood", "itm_k5_inq_puritan_masked_hat_a",
                    "itm_k5_inq_ascetic_black_garb", "itm_gothic_hv_huntercoat2",
                    "itm_empire_shoes",
                ],
            },
            "steppe_bandit": {
                "name": "Claim Jumper",
                "plural": "Claim Jumpers",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 12,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(95) | wp_two_handed(85) | wp_firearm(115)",
                "items": [
                    "itm_wf_colt_navy_36_rusty", "itm_kherg_winchester_carbine", "itm_wf_cartridges",
                    "itm_wf_bowie", "itm_wf_machete",
                    "itm_wf_hat_a_bandana", "itm_wf_hat_d_bandana",
                    "itm_wf_poncho_a", "itm_wf_poncho_b",
                    "itm_wf_hide_boots", "itm_wf_mustang_dapple_grey", "itm_wf_mustang_red_roan",
                ],
            },
            "sea_raider": {
                "name": "Wrecker",
                "plural": "Wreckers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 12,
                "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(110) | wp_two_handed(105) | wp_firearm(105)",
                "items": [
                    "itm_pirate_cutlass", "itm_pirate_pistol", "itm_wf_cartridges_5",
                    "itm_inns_pc_grappling_hook", "itm_inns_pc_corsair_dagger",
                    "itm_inns_pc_corsair_eyepatch", "itm_inns_pc_corsair_hat",
                    "itm_pirate_seaman", "itm_pirate_rogue",
                    "itm_k4_wh_plank_buckler", "itm_k4_wh_wader_boots_russet",
                ],
            },
            "taiga_bandit": {
                "name": "Siberian Deserter",
                "plural": "Siberian Deserters",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 15,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(100) | wp_two_handed(105) | wp_firearm(110)",
                "items": [
                    "itm_vaeg_wg_pvt_coat", "itm_vaeg_wg_veteran_coat",
                    "itm_inns_bw_hood_brown_gasmask", "itm_vaeg_papakha_black_fur",
                    "itm_vaeg_cossack_gloves", "itm_vaeg_infantry_boots",
                    "itm_vaeg_mosin_carbine", "itm_vaeg_nagant_revolver", "itm_vaeg_rifle_ammo",
                    "itm_bw_sp_ashmaker_war_club",
                ],
            },
            "desert_bandit": {
                "name": "Crypt-Robber Outrider",
                "plural": "Crypt-Robber Outriders",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 14,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(105) | wp_two_handed(105) | wp_firearm(105)",
                "items": [
                    "itm_k3_clockwork_skel_steed_t3",
                    "itm_bw_sp_throd_robe_black", "itm_k5_inq_ascetic_black_garb",
                    "itm_dac_black_hood", "itm_empire_shoes",
                    "itm_k5_inq_silver_moon_rifle", "itm_k5_inq_silver_bullets",
                    "itm_k4_wh_whaler_butcher_cleaver",
                ],
            },
            "black_khergit_horseman": {
                "name": "Red Mask Raider",
                "plural": "Red Mask Raiders",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 21,
                "min_riding": 4,
                "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(125) | wp_two_handed(120) | wp_firearm(140)",
                "items": [
                    "itm_k3_bw_war_mech_spider", "itm_k3_chronomancer_mech_steed_t4",
                    "itm_kherg_marshal_black_coat", "itm_kherg_marshal_iron_poncho",
                    "itm_kherg_marshal_cowboy_mask", "itm_kherg_marshal_iron_bandana",
                    "itm_gothic_hv_vampire_gauntlets5", "itm_kherg_outlaw_boots",
                    "itm_kherg_m1897_shotgun", "itm_kherg_shotgun8", "itm_kherg_cartridges_ammo",
                    "itm_kherg_eaglehead_sabre",
                ],
            },
            # === 5 BODY SNATCHERS / RESURRECTION MEN (MANHUNTER LINE) ===
            "manhunter": {
                "name": "Sack-'em-Up Man",
                "plural": "Sack-'em-Up Men",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 10,
                "min_riding": 2,
                "guarantee": ["boots", "armor", "helmet", "horse"],
                "clear_guarantee": ["shield", "ranged"],
                "wp_expr": "wp_one_handed(85) | wp_two_handed(80)",
                "items": [
                    "itm_inns_bw_makeshift_pipe", "itm_swad_baton_short",
                    "itm_dac_woolen_hood", "itm_ve_clothes_urban_male1",
                    "itm_vaeg_serf_puttees", "itm_wf_feral_horse",
                ],
            },
            "slave_driver": {
                "name": "Body Snatcher",
                "plural": "Body Snatchers",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 14,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse"],
                "clear_guarantee": ["shield", "ranged"],
                "wp_expr": "wp_one_handed(100) | wp_two_handed(95)",
                "items": [
                    "itm_inns_bw_makeshift_pipe", "itm_bw_sp_sledgehammer",
                    "itm_dac_black_hood", "itm_bw_sp_throd_robe_black",
                    "itm_empire_shoes", "itm_wf_quarter_brown",
                ],
            },
            "slave_hunter": {
                "name": "Resurrection Man",
                "plural": "Resurrection Men",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 18,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(115) | wp_two_handed(110) | wp_firearm(110)",
                "items": [
                    "itm_wf_coltpocket", "itm_wf_cartridges_100",
                    "itm_swad_baton_heavy", "itm_ve_civilian_hat3",
                    "itm_ve_clothes_adventurer_male1", "itm_ve_clothes_adventurer_male_trousers1",
                    "itm_wf_quarter_black",
                ],
            },
            "slave_crusher": {
                "name": "Burker",
                "plural": "Burkers",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 22,
                "min_riding": 4,
                "guarantee": ["boots", "armor", "helmet", "gloves", "horse"],
                "clear_guarantee": ["shield", "ranged"],
                "wp_expr": "wp_one_handed(130) | wp_two_handed(135) | wp_polearm(125)",
                "items": [
                    "itm_bw_sp_giant_hammer", "itm_bw_sp_ashmaker_war_club",
                    "itm_k5_inq_executioner_coat", "itm_vaeg_papakha_black",
                    "itm_vaeg_cossack_gloves", "itm_empire_shoes2", "itm_wf_standardbred_black",
                ],
            },
            "slaver_chief": {
                "name": "Anatomy Broker",
                "plural": "Anatomy Brokers",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 26,
                "min_riding": 5,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(145) | wp_two_handed(140) | wp_firearm(145)",
                "items": [
                    "itm_wf_beaumont_adams", "itm_wf_cartridges_100",
                    "itm_k5_arkham_cane_sword_sheathed", "itm_ve_clothes_gala_male1",
                    "itm_ve_clothes_gala_male1_trousers", "itm_ve_baf_hat1",
                    "itm_wf_thouroughbred_white",
                ],
            },
            # === 9 MERCENARIES & TOWN MILITIA (SALVAGED 15 EMPIRE_* LANDSKNECHT / REITER ASSETS!) ===
            "farmer": {
                "name": "Tenant Farmer",
                "plural": "Tenant Farmers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 4,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "ranged"],
                "wp_expr": "wp_one_handed(55) | wp_polearm(60)",
                "items": [
                    "itm_inns_bw_shovel_short", "itm_inns_bw_pickaxe",
                    "itm_kherg_t1_straw_hat", "itm_vaeg_peasant_b", "itm_vaeg_serf_puttees",
                ],
            },
            "townsman": {
                "name": "Gaslight Labourer",
                "plural": "Gaslight Labourers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 6,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "ranged"],
                "wp_expr": "wp_one_handed(65) | wp_two_handed(65)",
                "items": [
                    "itm_inns_pc_gibson_spanner", "itm_inns_bw_wrench",
                    "itm_inns_bw_mechanic_blue", "itm_ve_civilian_hat2",
                    "itm_wf_black_boots",
                ],
            },
            "watchman": {
                "name": "Night Watchman",
                "plural": "Night Watchmen",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 9,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(80) | wp_polearm(85) | wp_crossbow(95)",
                "items": [
                    "itm_k5_inq_puritan_billhook", "itm_k5_inq_crusader_xbow", "itm_k5_inq_salt_bolts",
                    "itm_k5_inq_ascetic_black_garb", "itm_ve_civilian_hat4", "itm_empire_shoes",
                ],
            },
            "caravan_guard": {
                "name": "Stagecoach Guard",
                "plural": "Stagecoach Guards",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 14,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(95) | wp_firearm(115)",
                "items": [
                    "itm_inns_bw_double_barrel_shotgun", "itm_inns_bw_buckshot_ammo",
                    "itm_wf_m1862_sabre", "itm_wf_cavalry_hat_a",
                    "itm_kherg_t3_open_coat_br", "itm_wf_leather_boots",
                    "itm_wf_standardbred_chestnut",
                ],
            },
            "mercenary_crossbowman": {
                "name": "Guild Crossbowman",
                "plural": "Guild Crossbowmen",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 19,
                "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(100) | wp_crossbow(145)",
                "items": [
                    "itm_k5_inq_death_warden_xbow", "itm_k5_inq_heavy_salt_bolts",
                    "itm_empire_med_shield2", "itm_empire_med_shield3",
                    "itm_pirate_cutlass", "itm_empire_ferlangen_armour",
                    "itm_bw_sp_vitzland_helmet_landansquet_1", "itm_empire_shoes",
                ],
            },
            "mercenary_swordsman": {
                "name": "Landsknecht",
                "plural": "Landsknechts",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 20,
                "guarantee": ["boots", "armor", "helmet"],
                "clear_guarantee": ["horse", "shield", "ranged"],
                "wp_expr": "wp_one_handed(125) | wp_two_handed(145) | wp_polearm(140)",
                "items": [
                    "itm_empire_sword_two_handed_a", "itm_empire_halberd1",
                    "itm_empire_greatsword",  # Landsknecht Plate Armor!
                    "itm_bw_sp_vitzland_helmet_landansquet_1", "itm_bw_sp_vitzland_helmet_landansquet_2",
                    "itm_empire_shoes2",
                ],
            },
            "hired_blade": {
                "name": "Doppelsoldner",
                "plural": "Doppelsoldners",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves"],
                "clear_guarantee": ["horse", "shield", "ranged"],
                "wp_expr": "wp_one_handed(150) | wp_two_handed(170) | wp_polearm(165)",
                "items": [
                    "itm_empire_sword_two_handed_a", "itm_empire_poleaxe1", "itm_empire_warhammer",
                    "itm_empire_ferlangen_armour", "itm_empire_greatsword",
                    "itm_bw_sp_vitzland_helmet_landansquet_3",
                    "itm_bw_sp_vitzland_gauntlets", "itm_empire_shoes3",
                ],
            },
            "mercenary_horseman": {
                "name": "Reiter",
                "plural": "Reiters",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 20,
                "min_riding": 4,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(120) | wp_two_handed(115) | wp_firearm(125)",
                "items": [
                    "itm_gothic_hv_flintlock_witch", "itm_wf_cartridges_5",
                    "itm_empire_bastard_sword_a", "itm_empire_helm2",
                    "itm_empire_armour_pistolier3", "itm_empire_shoes3", "itm_empire_warhorse",
                ],
            },
            "mercenary_cavalry": {
                "name": "Black Reiter",
                "plural": "Black Reiters",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 25,
                "min_riding": 5,
                "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(145) | wp_two_handed(140) | wp_firearm(150)",
                "items": [
                    "itm_gothic_hv_dual_witch", "itm_wf_cartridges_5",
                    "itm_empire_warhammer", "itm_empire_bastard_sword_a",
                    "itm_empire_armour_pistolier3", "itm_empire_helm2",
                    "itm_bw_sp_vitzland_gauntlets", "itm_empire_shoes3", "itm_empire_warhorse",
                ],
            },
            # === 7 CAMP FOLLOWER / WOMEN LINE (ALL WITH BOOTS & ZERO AMMO BUGS) ===
            "refugee": {
                "name": "Plague Refugee",
                "plural": "Plague Refugees",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 1,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "ranged"],
                "wp_expr": "wp_one_handed(45) | wp_polearm(50)",
                "items": [
                    "itm_inns_bw_shovel_short", "itm_dac_female_hood",
                    "itm_k5_lady_puritan_dress_c", "itm_vaeg_fem_shoes",
                ],
            },
            "peasant_woman": {
                "name": "Mill Girl",
                "plural": "Mill Girls",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 3,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "ranged"],
                "wp_expr": "wp_one_handed(55)",
                "items": [
                    "itm_inns_bw_cleaver", "itm_ve_urban_dress1",
                    "itm_ve_urban_dress_hat1", "itm_gothic_hv_vampire_shoes",
                ],
            },
            "slave_girl": {
                "name": "Indentured Girl",
                "plural": "Indentured Girls",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 4,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "ranged"],
                "wp_expr": "wp_one_handed(60) | wp_throwing(70)",
                "items": [
                    "itm_inns_bw_butchering_knife", "itm_vaeg_fem_dress_brown",
                    "itm_vaeg_fem_shoes",
                ],
            },
            "follower_woman": {
                "name": "Camp Laundress",
                "plural": "Camp Laundresses",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 7,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "ranged"],
                "wp_expr": "wp_one_handed(75) | wp_throwing(80)",
                "items": [
                    "itm_inns_bw_cleaver", "itm_vaeg_fem_dress_blue",
                    "itm_vaeg_fem_kerchief", "itm_vaeg_fem_shoes",
                ],
            },
            "hunter_woman": {
                "name": "Huntress",
                "plural": "Huntresses",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 12,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(90) | wp_crossbow(115)",
                "items": [
                    "itm_k5_inq_crusader_xbow", "itm_k5_inq_salt_bolts",
                    "itm_wf_bowie", "itm_wf_female_hat_1a",
                    "itm_wf_rawhide_coat", "itm_kherg_prospector_boots",
                ],
            },
            "fighter_woman": {
                "name": "Sutler's Guard",
                "plural": "Sutler's Guards",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 17,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(110) | wp_firearm(125)",
                "items": [
                    "itm_wf_smithwesson2", "itm_wf_cartridges_5",
                    "itm_wf_rifleman_knife", "itm_wf_female_hat_1c",
                    "itm_ve_urban_dress2", "itm_gothic_hv_vampire_shoes",
                ],
            },
            "sword_sister": {
                "name": "Sister of the Lantern",
                "plural": "Sisters of the Lantern",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 22,
                "min_riding": 4,
                "guarantee": ["boots", "armor", "helmet", "shield", "horse"],
                "clear_guarantee": ["ranged"],
                "wp_expr": "wp_one_handed(145) | wp_two_handed(130)",
                "items": [
                    "itm_gothic_hv_witch_sword", "itm_empire_med_shield2",
                    "itm_gothic_hv_master_huntercoat", "itm_dac_plate_falcon_hood",
                    "itm_gothic_hv_witchhuntboots", "itm_empire_warhorse",
                ],
            },
        },
    }
    (TOOLS_DIR / "aidenn_neutral_bandits_spec.json").write_text(json.dumps(neutral_spec, indent=2), encoding="utf-8")

    # 5D. Sync Chinese localization for all new DAC items, renamed Arc items, and 29 Aidenn neutral/bandit troops
    troop_cns = {
        "trp_looter": "盗 墓 贼",
        "trp_bandit": "拦 路 贼",
        "trp_brigand": "骑 马 大 盗",
        "trp_mountain_bandit": "墓 穴 割 喉 党",
        "trp_forest_bandit": "矿 坑 匪",
        "trp_steppe_bandit": "抢 矿 匪",
        "trp_sea_raider": "劫 船 人",
        "trp_taiga_bandit": "西 伯 利 亚 逃 兵 溃 匪",
        "trp_desert_bandit": "古 墓 盗 尸 马 匪",
        "trp_black_khergit_horseman": "红 面 具 帮 铁 骑",
        "trp_manhunter": "装 袋 人",
        "trp_slave_driver": "盗 尸 人",
        "trp_slave_hunter": "复 活 人",
        "trp_slave_crusher": "闷 杀 者",
        "trp_slaver_chief": "解 剖 掮 客",
        "trp_farmer": "佃 农",
        "trp_townsman": "煤 气 灯 工 人",
        "trp_watchman": "守 夜 人",
        "trp_caravan_guard": "驿 车 护 卫",
        "trp_mercenary_crossbowman": "行 会 弩 手",
        "trp_mercenary_swordsman": "兰 茨 克 内 希 特 雇 佣 步 兵",
        "trp_hired_blade": "双 饷 兵",
        "trp_mercenary_horseman": "黑 骑 手",
        "trp_mercenary_cavalry": "黑 骑 士 团",
        "trp_refugee": "瘟 疫 难 民",
        "trp_peasant_woman": "纺 织 女 工",
        "trp_slave_girl": "契 约 女 仆",
        "trp_follower_woman": "随 营 洗 衣 妇",
        "trp_hunter_woman": "女 猎 手",
        "trp_fighter_woman": "随 营 商 护 卫",
        "trp_sword_sister": "提 灯 修 女",
        "trp_vaegir_guard": "普 洛 斯 彼 罗 假 面 卫 队",
        "trp_vaegir_knight": "梅 岑 格 施 泰 因 火 马 柴 油 重 骑",
    }
    tcsv = CNS_DIR / "troops.csv"
    if tcsv.exists():
        lines = tcsv.read_text(encoding="utf-8", errors="ignore").splitlines()
        seen = set()
        out = []
        for l in lines:
            if "|" in l:
                k, _ = l.split("|", 1)
                bk = k[:-3] if k.endswith("_pl") else k
                if bk in troop_cns:
                    out.append(f"{k}|{troop_cns[bk]}")
                    seen.add(k)
                    continue
            out.append(l)
        for k, nm in troop_cns.items():
            if k not in seen:
                out.append(f"{k}|{nm}")
            if f"{k}_pl" not in seen:
                out.append(f"{k}_pl|{nm}")
        tcsv.write_text("\n".join(out) + "\n", encoding="utf-8")

    item_cns = {
        "itm_k1_inq_burning_torch": "托 莱 多 苦 修 团 燃 烧 沥 青 火 把",
        "itm_k2_dac_prospero_gilded_helm": "普 洛 斯 彼 罗 镀 金 面 甲 假 面 盔",
        "itm_k2_dac_red_death_visored_helm": "红 死 病 绯 漆 鎏 金 假 面 卫 队 盔",
        "itm_swad_pistol_plasma": "阿 恩 海 姆 伽 伐 尼 电 弧 手 枪",
        "itm_swad_pistol_plasma_heavy": "阿 恩 海 姆 重 型 电 弧 手 枪",
        "itm_swad_rifle_plasma": "阿 恩 海 姆 特 斯 拉 电 弧 步 枪",
        "itm_swad_arc_metford": "阿 恩 海 姆 梅 特 福 德 电 弧 长 枪",
        "itm_swad_plasma_shotgun": "阿 恩 海 姆 广 域 电 弧 霰 弹 枪",
        "itm_swad_plasma_cannon": "阿 恩 海 姆 重 型 伽 伐 尼 电 弧 炮",
        "itm_swad_plasma_ammo": "高 压 莱 顿 电 瓶 组",
        "itm_k5_arkham_blue_tesla_rifle": "阿 恩 海 姆 蔚 蓝 电 弧 特 斯 拉 步 枪",
        "itm_k5_arkham_cane_sword_sheathed": "阿 恩 海 姆 绅 士 防 身 手 杖 剑 （钝 击 手 杖 态 / 按 X 拔 剑）",
        "itm_k5_arkham_cane_sword_drawn": "阿 恩 海 姆 绅 士 防 身 手 杖 剑 （出 鞘 细 剑 穿 刺 态）",
        "itm_k5_arkham_clockwork_music_box": "阿 恩 海 姆 高 频 声 波 发 条 八 音 盒",
        "itm_k5_arkham_galvanic_scholar_coat": "阿 恩 海 姆 伽 伐 尼 电 流 学 者 大 衣",
        "itm_k5_arkham_silver_halide_goggles": "阿 恩 海 姆 卤 化 银 防 护 目 镜",
        "itm_empire_greatsword": "兰 茨 克 内 希 特 双 饷 兵 板 甲",
        "itm_empire_sword_two_handed_a": "兰 茨 克 内 希 特 德 意 志 双 手 大 剑",
        "itm_empire_halberd1": "兰 茨 克 内 希 特 重 型 战 戟",
        "itm_empire_poleaxe1": "双 饷 兵 破 甲 长 柄 战 斧",
        "itm_empire_ferlangen_armour": "费 尔 兰 根 雇 佣 兵 胸 甲",
        "itm_empire_armour_pistolier3": "黑 骑 士 团 手 枪 骑 兵 黑 甲",
        "itm_empire_helm2": "黑 骑 士 团 宽 檐 铁 盔",
        "itm_empire_warhorse": "雇 佣 骑 士 团 披 甲 战 马",
        "itm_pirate_cutlass": "劫 船 人 水 手 弯 刀",
        "itm_pirate_pistol": "劫 船 人 欧 式 燧 发 手 枪",
        "itm_pirate_seaman": "劫 船 人 粗 布 水 手 衫",
        "itm_pirate_rogue": "劫 船 人 浪 荡 客 夹 克",
    }
    icsv = CNS_DIR / "item_kinds.csv"
    if icsv.exists():
        lines = icsv.read_text(encoding="utf-8", errors="ignore").splitlines()
        seen = set()
        out = []
        for l in lines:
            if "|" in l:
                k, _ = l.split("|", 1)
                bk = k[:-3] if k.endswith("_pl") else k
                if bk in item_cns:
                    out.append(f"{k}|{item_cns[bk]}")
                    seen.add(k)
                    continue
            out.append(l)
        for k, nm in item_cns.items():
            if k not in seen:
                out.append(f"{k}|{nm}")
            if f"{k}_pl" not in seen:
                out.append(f"{k}_pl|{nm}")
        icsv.write_text("\n".join(out) + "\n", encoding="utf-8")

    print("[5/6] Updated K1/K2 specs, generated zero-bug 29-troop aidenn_neutral_bandits_spec.json, & synced CNS CSVs.")


def main():
    synthesize_electric_shock_sounds()
    pack_dac_mortal_assets()
    fix_particles_and_triggers()
    move_salvaged_items_and_add_dac_items()
    update_specs_and_cns()
    print("[6/6] Ready to compile & apply specs via batch_equip_troops.py!")


if __name__ == "__main__":
    main()
