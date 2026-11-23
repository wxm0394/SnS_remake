#!/usr/bin/env python3
"""
Step 2 All-In-One Total Assembly, Integration & Overhaul Script for SnS_Gothic_Lab:
1. Registers step1_kitbash_mat & step1_kitbash_geo in module.ini.
2. Synthesizes 5 procedural 16-bit PCM WAV sound effects in Sounds/ and registers 6 new sound entries in module_sounds.py.
3. Re-colors green Tesla arc DDS textures and particle systems to High-Voltage Cobalt-Cyan Electric Blue, and adds 8 new particle systems in module_particle_systems.py.
4. Generates module_system/step2_punk_items.py (including the dual-mode X-key Cane-Sword, Clockwork Music Box, Blue Tesla Rifle, Steam Chainsaw Halberd, Holy White-Phosphorus Flamethrower, Brass Censer Flail, Scripture Tome Shield, K1/K2/K3 Heavy Punk Steeds, and Diesel Generator Armor) and splices it into module_items.py before ccoop_new_items_end.
5. Swaps K1 (Swadia = 19th-Century Theocratic Inquisition Crusaders) <-> K5 (Rhodok = Arkham-Baltimore Gaslight Collegium, 100% on foot), de-Indianizes K3 (Weird West + T4 Sharps Marksman + T5 Ghost-Town Marshal + Clockwork Skeleton Cavalry), equips K2 (Vaegir Half-Diesel Tractor-Wheel Skeletal Steed + Diesel Generator Armor), and overhauls all 10 Calradian Bandits.
6. Updates runtime kit/civilian triggers and adds common_punk_mounts_and_special_gear_fx in module_mission_templates.py.
7. Updates Chinese localization in languages/cns/troops.csv and languages/cns/item_kinds.csv.
"""

import json
import math
import os
import random
import re
import shutil
import struct
import wave
from PIL import Image

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")
SOUNDS_DIR = os.path.join(LAB_DIR, "Sounds")
TEX_DIR = os.path.join(LAB_DIR, "Textures")
CNS_DIR = os.path.join(LAB_DIR, "languages", "cns")


# ==============================================================================
# 1. REGISTER BRFS IN module.ini
# ==============================================================================
def update_module_ini():
    ini_path = os.path.join(LAB_DIR, "module.ini")
    with open(ini_path, "r", encoding="utf-8") as f:
        text = f.read()

    if "load_mod_resource = step1_kitbash_mat" not in text:
        anchor = "load_mod_resource = k5_inquisition_gear_geo"
        replacement = (
            anchor
            + "\nload_mod_resource = step1_kitbash_mat"
            + "\nload_mod_resource = step1_kitbash_geo"
        )
        if anchor in text:
            text = text.replace(anchor, replacement, 1)
        else:
            text += "\nload_mod_resource = step1_kitbash_mat\nload_mod_resource = step1_kitbash_geo\n"
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(text)
    print("[1/7] Updated module.ini with step1_kitbash_mat & step1_kitbash_geo.")


# ==============================================================================
# 2. SYNTHESIZE WAV SOUNDS & REGISTER IN module_sounds.py
# ==============================================================================
def write_wav(path, samples, sample_rate=22050):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        packed = bytearray()
        for s in samples:
            v = int(max(-1.0, min(1.0, s)) * 32767)
            packed.extend(struct.pack("<h", v))
        wf.writeframes(bytes(packed))


def synthesize_step2_sounds():
    sr = 22050
    rng = random.Random(1889)

    # 1. step2_diesel_tractor_roar.wav (1.1s heavy twin-cylinder diesel chug + exhaust clatter)
    n1 = int(sr * 1.1)
    s1 = []
    for i in range(n1):
        t = i / sr
        env = min(1.0, t / 0.06) * min(1.0, (1.1 - t) / 0.12)
        chug_rate = 14.5 + 2.5 * math.sin(2 * math.pi * 1.8 * t)
        chug_pulse = 0.55 + 0.45 * math.sin(2 * math.pi * chug_rate * t)
        low = (
            0.50 * math.sin(2 * math.pi * 42.0 * t)
            + 0.35 * math.sin(2 * math.pi * 84.0 * t + 0.6)
            + 0.20 * math.sin(2 * math.pi * 126.0 * t)
        )
        noise = (rng.random() * 2.0 - 1.0) * 0.35
        val = env * chug_pulse * (low + noise)
        s1.append(math.tanh(val * 1.6))
    write_wav(os.path.join(SOUNDS_DIR, "step2_diesel_tractor_roar.wav"), s1, sr)

    # 2. step2_clockwork_gear_grind.wav (0.85s metallic ratchet gear teeth clatter + pneumatic hiss)
    n2 = int(sr * 0.85)
    s2 = []
    for i in range(n2):
        t = i / sr
        env = min(1.0, t / 0.04) * min(1.0, (0.85 - t) / 0.10)
        ratchet = 1.0 if math.sin(2 * math.pi * 22.0 * t) > 0.25 else 0.2
        clang = (
            0.40 * math.sin(2 * math.pi * 620.0 * t)
            + 0.30 * math.sin(2 * math.pi * 1180.0 * t)
            + 0.20 * math.sin(2 * math.pi * 1840.0 * t)
        )
        hiss = (rng.random() * 2.0 - 1.0) * 0.38 * max(0.0, math.sin(2 * math.pi * 3.5 * t))
        s2.append(math.tanh(env * (ratchet * clang * 0.75 + hiss) * 1.4))
    write_wav(os.path.join(SOUNDS_DIR, "step2_clockwork_gear_grind.wav"), s2, sr)

    # 3. step2_chainsaw_steam_rip.wav (0.75s high-torque steam chainsaw teeth rip)
    n3 = int(sr * 0.75)
    s3 = []
    for i in range(n3):
        t = i / sr
        env = min(1.0, t / 0.03) * min(1.0, (0.75 - t) / 0.09)
        freq = 155.0 + 35.0 * math.sin(2 * math.pi * 6.0 * t)
        saw = 2.0 * ((t * freq) - math.floor(0.5 + t * freq))
        teeth = 0.65 + 0.35 * math.sin(2 * math.pi * 48.0 * t)
        steam = (rng.random() * 2.0 - 1.0) * 0.35
        s3.append(math.tanh(env * teeth * (0.65 * saw + steam) * 1.5))
    write_wav(os.path.join(SOUNDS_DIR, "step2_chainsaw_steam_rip.wav"), s3, sr)

    # 4. step2_music_box_sonic.wav (0.95s crystalline brass-tine acoustic chord + ultrasonic pulse)
    n4 = int(sr * 0.95)
    s4 = []
    freqs = [1046.5, 1318.5, 1567.98, 2093.0, 2489.0]
    for i in range(n4):
        t = i / sr
        env = math.exp(-t * 3.2) * min(1.0, t / 0.01)
        chord = 0.0
        for idx, f in enumerate(freqs):
            delay = idx * 0.055
            if t >= delay:
                dt = t - delay
                chord += 0.26 * math.exp(-dt * 4.5) * math.sin(2 * math.pi * f * dt)
        pulse = 0.25 * math.sin(2 * math.pi * 440.0 * t) * (0.5 + 0.5 * math.sin(2 * math.pi * 16.0 * t))
        s4.append(math.tanh((chord + env * pulse) * 1.4))
    write_wav(os.path.join(SOUNDS_DIR, "step2_music_box_sonic.wav"), s4, sr)

    # 5. step2_censer_chime.wav (0.70s bronze sanctuary bell chime + chain swing)
    n5 = int(sr * 0.70)
    s5 = []
    for i in range(n5):
        t = i / sr
        env = math.exp(-t * 4.2) * min(1.0, t / 0.01)
        bell = (
            0.45 * math.sin(2 * math.pi * 528.0 * t)
            + 0.30 * math.sin(2 * math.pi * 792.0 * t)
            + 0.20 * math.sin(2 * math.pi * 1320.0 * t)
        )
        chain = (rng.random() * 2.0 - 1.0) * 0.15 * math.exp(-t * 9.0)
        s5.append(math.tanh(env * (bell + chain) * 1.3))
    write_wav(os.path.join(SOUNDS_DIR, "step2_censer_chime.wav"), s5, sr)

    # Register in module_sounds.py before ("sounds_end", ...)
    ms_sounds = os.path.join(MS_DIR, "module_sounds.py")
    with open(ms_sounds, "r", encoding="utf-8") as f:
        text = f.read()

    block = """# === BEGIN STEP2 PUNK OVERHAUL SOUNDS ===
 ("punk_diesel_roar", sf_priority_9|sf_vol_10, ["step2_diesel_tractor_roar.wav"]),
 ("punk_clockwork_grind", sf_priority_8|sf_vol_9, ["step2_clockwork_gear_grind.wav"]),
 ("punk_steam_locomotive", sf_priority_9|sf_vol_10, ["sfx_steamburst_os_01.wav", "sfx_steamburst_os_02.wav", "sfx_steamburst_os_03.wav", "sfx_steamrelease_os_1.wav", "sfx_steamrelease_os_2.wav"]),
 ("punk_chainsaw_rip", sf_priority_10|sf_vol_10, ["step2_chainsaw_steam_rip.wav"]),
 ("punk_music_box_sonic", sf_priority_10|sf_vol_10, ["step2_music_box_sonic.wav"]),
 ("punk_censer_chime", sf_priority_9|sf_vol_9, ["step2_censer_chime.wav"]),
# === END STEP2 PUNK OVERHAUL SOUNDS ===
"""
    if "# === BEGIN STEP2 PUNK OVERHAUL SOUNDS ===" in text:
        text = re.sub(
            r"# === BEGIN STEP2 PUNK OVERHAUL SOUNDS ===.*?# === END STEP2 PUNK OVERHAUL SOUNDS ===\n?",
            block,
            text,
            flags=re.S,
        )
    else:
        anchor = ' ("sounds_end",'
        assert anchor in text, "sounds_end anchor not found in module_sounds.py"
        text = text.replace(anchor, block + anchor, 1)

    with open(ms_sounds, "w", encoding="utf-8") as f:
        f.write(text)
    print("[2/7] Synthesized 5 WAV files & updated module_sounds.py.")


# ==============================================================================
# 3. RE-COLOR TESLA ARC TEXTURES & UPDATE module_particle_systems.py
# ==============================================================================
def recolor_tesla_dds_and_particles():
    # Re-color green arc DDS textures to Cobalt-Cyan Electric Blue
    arc_dds = [
        "swad_arc_core.dds",
        "swad_arc_web.dds",
        "swad_arc_bolt_a.dds",
        "swad_arc_bolt_b.dds",
        "swy_blasterbolt_green.dds",
    ]
    for fn in arc_dds:
        p = os.path.join(TEX_DIR, fn)
        if not os.path.exists(p):
            continue
        bak = p + ".bak_green"
        if not os.path.exists(bak):
            shutil.copy2(p, bak)
        img = Image.open(bak).convert("RGBA")
        r, g, b, a = img.split()
        # Turn old green channel into brilliant electric blue, and blend a cyan core
        new_r = r.point(lambda v: int(v * 0.55))
        new_g = g.point(lambda v: min(255, int(v * 0.72)))
        new_b = g.point(lambda v: min(255, int(v * 1.15)))
        out = Image.merge("RGBA", (new_r, new_g, new_b, a))
        out.save(p, format="DDS")

    ps_path = os.path.join(MS_DIR, "module_particle_systems.py")
    with open(ps_path, "r", encoding="utf-8") as f:
        text = f.read()

    blue_electro_block = """    # === BEGIN SWADIA ELECTRO PARTICLES ===
    ("green_plasma_flare", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_core",
     24, 0.10, 0.10, 0.0, 4.0, 0.0,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.75), (1.0, 0.15),
     (0.0, 2.25), (1.0, 0.68),
     (0.0, 4.40), (1.0, 1.45),
     (0.0, 0.42), (1.0, 1.15),
     (0.02, 0.02, 0.02),
     (0.0, 1.5, 0.0),
     0.15,
     220.0,
     0.15,
    ),
    ("green_arc_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     240, 0.22, 1.2, 2.2, 8.0, 0.4,
     (0.0, 1.00), (1.0, 0.05),
     (0.0, 0.80), (1.0, 0.15),
     (0.0, 2.35), (1.0, 0.72),
     (0.0, 4.60), (1.0, 1.45),
     (0.0, 0.085), (1.0, 0.025),
     (0.08, 0.08, 0.08),
     (0.0, 16.0, 0.0),
     0.85,
     0.0,
     0.0,
    ),
    ("green_lightning", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_web",
     14, 0.13, 0.4, 0.0, 6.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.85), (1.0, 0.15),
     (0.0, 2.40), (1.0, 0.70),
     (0.0, 4.65), (1.0, 1.45),
     (0.0, 0.48), (1.0, 1.18),
     (0.05, 0.05, 0.05),
     (0.0, 1.2, 0.0),
     0.35,
     240.0,
     0.1,
    ),
    ("green_arc_bolt", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_bolt_a",
     16, 0.11, 0.3, 0.0, 4.0, 0.1,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.90), (1.0, 0.18),
     (0.0, 2.55), (1.0, 0.75),
     (0.0, 4.85), (1.0, 1.50),
     (0.0, 0.55), (1.0, 1.45),
     (0.04, 0.04, 0.04),
     (0.0, 3.2, 0.0),
     0.25,
     300.0,
     0.1,
    ),
    ("green_arc_bolt_branch", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_bolt_b",
     14, 0.12, 0.3, 0.0, 5.0, 0.2,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.82), (1.0, 0.16),
     (0.0, 2.45), (1.0, 0.72),
     (0.0, 4.70), (1.0, 1.48),
     (0.0, 0.62), (1.0, 1.60),
     (0.06, 0.06, 0.06),
     (0.0, 2.6, 0.0),
     0.45,
     360.0,
     0.1,
    ),
    # === END SWADIA ELECTRO PARTICLES ==="""

    text = re.sub(
        r"    # === BEGIN SWADIA ELECTRO PARTICLES ===.*?    # === END SWADIA ELECTRO PARTICLES ===",
        blue_electro_block,
        text,
        flags=re.S,
    )

    step2_particles_block = """    # === BEGIN STEP2 PUNK OVERHAUL PARTICLES ===
    ("inq_silver_sparkle", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     160, 0.34, 1.4, -0.05, 5.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 2.10), (1.0, 1.40),
     (0.0, 2.25), (1.0, 1.65),
     (0.0, 2.60), (1.0, 2.10),
     (0.0, 0.09), (1.0, 0.03),
     (0.28, 0.28, 0.28),
     (0.0, 1.8, 0.55),
     0.65,
     0.0,
     0.0,
    ),
    ("inq_white_phosphorus_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     140, 0.42, 0.35, -0.15, 8.0, 0.3,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 1.65), (1.0, 0.85),
     (0.0, 2.15), (1.0, 1.25),
     (0.0, 2.45), (1.0, 1.60),
     (0.0, 0.32), (1.0, 1.15),
     (0.16, 0.22, 0.16),
     (0.0, 9.5, 0.45),
     0.45,
     160.0,
     0.35,
    ),
    ("inq_censer_incense", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     45, 0.85, 0.6, -0.18, 4.0, 0.5,
     (0.0, 0.65), (1.0, 0.0),
     (0.0, 1.15), (1.0, 0.85),
     (0.0, 0.96), (1.0, 0.72),
     (0.0, 0.58), (1.0, 0.42),
     (0.0, 0.25), (1.0, 0.95),
     (0.22, 0.22, 0.18),
     (0.0, 0.3, 1.2),
     0.35,
     90.0,
     0.25,
    ),
    ("inq_steam_exhaust", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     110, 0.48, 1.2, -0.35, 6.0, 0.4,
     (0.0, 0.88), (1.0, 0.0),
     (0.0, 0.98), (1.0, 0.95),
     (0.0, 0.99), (1.0, 0.96),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.24), (1.0, 1.25),
     (0.18, 0.18, 0.12),
     (0.0, -1.2, 5.2),
     0.45,
     180.0,
     0.35,
    ),
    ("arkham_sonic_ring", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_core",
     40, 0.24, 0.2, 0.0, 4.0, 0.1,
     (0.0, 0.92), (1.0, 0.0),
     (0.0, 0.85), (1.0, 0.30),
     (0.0, 2.10), (1.0, 0.90),
     (0.0, 3.60), (1.0, 1.65),
     (0.0, 0.38), (1.0, 1.55),
     (0.12, 0.12, 0.12),
     (0.0, 6.5, 0.0),
     0.25,
     240.0,
     0.15,
    ),
    ("k2_diesel_mud_clods", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_mud_1",
     120, 0.55, 0.8, 0.95, 5.0, 0.3,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.28), (1.0, 0.20),
     (0.0, 0.21), (1.0, 0.15),
     (0.0, 0.15), (1.0, 0.10),
     (0.0, 0.18), (1.0, 0.36),
     (0.35, 0.30, 0.12),
     (0.0, -3.8, 3.6),
     1.25,
     220.0,
     0.25,
    ),
    ("k2_diesel_wheel_sparks", psf_billboard_2d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     180, 0.28, 1.0, 0.85, 6.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 2.40), (1.0, 1.60),
     (0.0, 1.45), (1.0, 0.55),
     (0.0, 0.38), (1.0, 0.10),
     (0.0, 0.08), (1.0, 0.025),
     (0.32, 0.25, 0.12),
     (0.0, -4.5, 2.8),
     1.65,
     0.0,
     0.0,
    ),
    ("k2_diesel_black_exhaust", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     130, 0.72, 1.4, -0.32, 7.0, 0.5,
     (0.0, 0.92), (1.0, 0.0),
     (0.0, 0.22), (1.0, 0.08),
     (0.0, 0.16), (1.0, 0.08),
     (0.0, 0.12), (1.0, 0.08),
     (0.0, 0.30), (1.0, 1.65),
     (0.24, 0.22, 0.12),
     (0.0, -1.6, 4.8),
     0.55,
     160.0,
     0.40,
    ),
    # === END STEP2 PUNK OVERHAUL PARTICLES ===
"""
    if "# === BEGIN STEP2 PUNK OVERHAUL PARTICLES ===" in text:
        text = re.sub(
            r"    # === BEGIN STEP2 PUNK OVERHAUL PARTICLES ===.*?    # === END STEP2 PUNK OVERHAUL PARTICLES ===\n?",
            step2_particles_block,
            text,
            flags=re.S,
        )
    else:
        anchor = "    # === END K4 WHALING HARPOON CANNON STEAM/VAPOR PARTICLES ===\n"
        assert anchor in text, "K4 harpoon particle anchor not found"
        text = text.replace(anchor, anchor + step2_particles_block, 1)

    with open(ps_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("[3/7] Re-colored Tesla DDS textures to Cobalt-Cyan Blue & added 8 Step 2 particle systems.")


# ==============================================================================
# 4. GENERATE step2_punk_items.py & SPLICE INTO module_items.py
# ==============================================================================
def build_step2_punk_items():
    # First update batch_equip_troops.py IMPORTED_ITEM_PREFIXES
    bet_path = os.path.join(TOOLS_DIR, "batch_equip_troops.py")
    with open(bet_path, "r", encoding="utf-8") as f:
        bet_text = f.read()
    if '"itm_k1_"' not in bet_text:
        bet_text = bet_text.replace(
            '"itm_k4_", "itm_k5_",',
            '"itm_k1_", "itm_k2_", "itm_k3_", "itm_k4_", "itm_k5_",',
        )
        with open(bet_path, "w", encoding="utf-8") as f:
            f.write(bet_text)

    # Add white starlight sparkle trigger to k5_inq_mettenheim_arbalest & k5_inq_van_helsing_xbow
    k5_items_path = os.path.join(MS_DIR, "k5_inquisition_gear_items.py")
    with open(k5_items_path, "r", encoding="utf-8") as f:
        k5_text = f.read()
    sparkle_trig = ', [(ti_on_weapon_attack, [(position_move_y, pos1, 55),(particle_system_burst, "psys_inq_silver_sparkle", pos1, 24)])]]'
    for xbow_id in ["k5_inq_mettenheim_arbalest", "k5_inq_van_helsing_xbow"]:
        pattern = rf'(\["{xbow_id}".*?imodbits_crossbow)(\])'
        k5_text = re.sub(pattern, r"\1" + sparkle_trig, k5_text)
    with open(k5_items_path, "w", encoding="utf-8") as f:
        f.write(k5_text)

    step2_items_code = '''# Auto-generated by tools/execute_step2_total_overhaul.py
from header_common import *
from header_items import *
from header_operations import *
from header_triggers import *

imodbits_none = 0
imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened
imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly
imodbits_sword_high = imodbit_rusty | imodbit_chipped | imodbit_balanced | imodbit_tempered | imodbit_masterwork
imodbits_mace = imodbit_rusty | imodbit_chipped | imodbit_heavy
imodbits_polearm = imodbit_cracked | imodbit_bent | imodbit_balanced
imodbits_shield = imodbit_cracked | imodbit_battered | imodbit_thick | imodbit_reinforced
imodbits_horse_basic = imodbit_swaybacked | imodbit_lame | imodbit_spirited | imodbit_heavy | imodbit_stubborn

STEP2_PUNK_OVERHAUL_ITEMS = [
  # === K1 THEOCRATIC INQUISITION CRUSADERS NEW GEAR ===
  ["k1_inq_steam_courser_t4", "[K1/INQ] Saint-Silver Steam-Barded Warhorse", [("k1_inq_steam_courser_t4", 0)],
   itp_type_horse|itp_merchandise, 0, 1850,
   abundance(45)|hit_points(205)|body_armor(54)|difficulty(4)|horse_speed(41)|horse_maneuver(39)|horse_charge(35)|horse_scale(106), imodbits_horse_basic],

  ["k1_inq_solomon_steam_destrier_t5", "[K1/INQ] Solomon Heavy Steam-Boiler Destrier", [("k1_inq_solomon_steam_destrier_t5", 0)],
   itp_type_horse|itp_merchandise, 0, 3200,
   abundance(30)|hit_points(260)|body_armor(68)|difficulty(5)|horse_speed(39)|horse_maneuver(37)|horse_charge(46)|horse_scale(110), imodbits_horse_basic],

  ["k1_inq_steam_chainsaw_halberd", "[K1/INQ] Inquisition Steam-Driven Chainsaw Halberd", [("k1_inq_steam_chainsaw_halberd", 0)],
   itp_type_polearm|itp_merchandise|itp_two_handed|itp_primary|itp_bonus_against_shield|itp_crush_through|itp_wooden_parry,
   itcf_overswing_polearm|itcf_slashright_polearm|itcf_slashleft_polearm|itcf_thrust_polearm|itcf_parry_forward_polearm|itcf_parry_up_polearm|itcf_parry_right_polearm|itcf_parry_left_polearm|itcf_carry_spear,
   2950, weight(4.8)|abundance(35)|difficulty(11)|spd_rtng(89)|weapon_length(188)|swing_damage(56, cut)|thrust_damage(42, pierce), imodbits_polearm,
   [(ti_on_weapon_attack, [
       (play_sound, "snd_punk_chainsaw_rip"),
       (position_move_y, pos1, 120),
       (particle_system_burst, "psys_inq_steam_exhaust", pos1, 8),
       (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos1, 14),
   ])]],

  ["k1_inq_holy_phosphorus_flamer", "[K1/INQ] Purifier Consecrated White-Phosphorus Flamethrower", [("k1_inq_holy_phosphorus_flamer", 0)],
   itp_type_musket|itp_merchandise|itp_two_handed|itp_primary|itp_cant_reload_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield,
   itcf_shoot_musket|itcf_reload_musket|itcf_carry_spear,
   3800, weight(6.5)|abundance(20)|difficulty(10)|spd_rtng(38)|shoot_speed(72)|thrust_damage(84, pierce)|max_ammo(6)|accuracy(90), imodbits_none,
   [(ti_on_weapon_attack, [
       (play_sound, "snd_punk_steam_locomotive"),
       (position_move_x, pos1, 10),
       (position_move_y, pos1, 65),
       (particle_system_burst, "psys_inq_silver_sparkle", pos1, 18),
       (try_for_range, ":step", 0, 8),
         (val_add, ":step", 0),
         (position_move_y, pos1, 55),
         (particle_system_burst, "psys_inq_white_phosphorus_fire", pos1, 12),
       (try_end),
   ])]],

  ["k1_inq_holy_phosphorus_ammo", "[K1/INQ] Consecrated White-Phosphorus Alchemical Canister", [("k5_bullet_bag_silver", 0)],
   itp_type_bullets|itp_merchandise|itp_can_penetrate_shield, 0, 560,
   weight(2.5)|abundance(40)|weapon_length(4)|thrust_damage(8, pierce)|max_ammo(36), imodbits_none],

  ["k1_inq_brass_censer_flail", "[K1/INQ] Sanctified Brass Calming-Incense Censer", [("k1_inq_brass_censer_flail", 0)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_crush_through|itp_bonus_against_shield,
   itcf_slashright_onehanded|itcf_slashleft_onehanded|itcf_overswing_onehanded|itcf_parry_forward_onehanded|itcf_parry_up_onehanded|itcf_parry_right_onehanded|itcf_parry_left_onehanded|itcf_carry_mace_left_hip,
   1650, weight(3.2)|abundance(50)|difficulty(9)|spd_rtng(93)|weapon_length(98)|swing_damage(36, blunt)|thrust_damage(28, blunt), imodbits_mace,
   [(ti_on_weapon_attack, [
       (play_sound, "snd_punk_censer_chime"),
       (position_move_y, pos1, 75),
       (particle_system_burst, "psys_inq_censer_incense", pos1, 14),
       (particle_system_burst, "psys_inq_silver_sparkle", pos1, 10),
   ])]],

  ["k1_inq_scripture_tome_shield", "[K1/INQ] Iron-Clasped Inquisitor Scripture Tome", [("k1_inq_scripture_tome", 0)],
   itp_type_shield|itp_merchandise, itcf_carry_buckler_left,
   1450, weight(2.8)|abundance(50)|difficulty(2)|hit_points(720)|body_armor(24)|spd_rtng(94)|shield_width(40)|shield_height(50), imodbits_shield],

  # === K5 ARKHAM-BALTIMORE GASLIGHT COLLEGIUM NEW GEAR ===
  # Dual-Mode X-Key Gentleman's Cane-Sword (Mode 1 Sheathed Blunt -> Mode 2 Drawn Rapier Piercing)
  ["k5_arkham_cane_sword_sheathed", "[K5/ARKHAM] Gentleman Silver-Headed Cane-Sword (Blunt Cane)", [("k5_arkham_cane_sword_sheathed", 0)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_wooden_parry|itp_next_item_as_melee,
   itcf_slashright_onehanded|itcf_slashleft_onehanded|itcf_thrust_onehanded|itcf_overswing_onehanded|itcf_parry_forward_onehanded|itcf_parry_up_onehanded|itcf_parry_right_onehanded|itcf_parry_left_onehanded|itcf_carry_sword_left_hip,
   1480, weight(1.5)|abundance(75)|difficulty(0)|spd_rtng(102)|weapon_length(94)|swing_damage(28, blunt)|thrust_damage(25, blunt), imodbits_mace],

  ["k5_arkham_cane_sword_drawn", "[K5/ARKHAM] Gentleman Concealed Cane-Rapier (Drawn Blade)", [("k5_arkham_cane_sword_drawn", 0)],
   itp_type_one_handed_wpn|itp_primary,
   itcf_slashright_onehanded|itcf_slashleft_onehanded|itcf_thrust_onehanded|itcf_overswing_onehanded|itcf_parry_forward_onehanded|itcf_parry_up_onehanded|itcf_parry_right_onehanded|itcf_parry_left_onehanded|itcf_carry_sword_left_hip,
   1480, weight(1.2)|abundance(0)|difficulty(0)|spd_rtng(110)|weapon_length(92)|swing_damage(29, cut)|thrust_damage(38, pierce), imodbits_sword_high],

  ["k5_arkham_clockwork_music_box", "[K5/ARKHAM] Miskatonic High-Frequency Acoustic Clockwork Music Box", [("k5_arkham_clockwork_music_box", 0)],
   itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield|itp_can_penetrate_shield,
   itcf_shoot_pistol|itcf_reload_pistol,
   2650, weight(2.2)|abundance(40)|difficulty(0)|spd_rtng(52)|shoot_speed(95)|thrust_damage(48, blunt)|max_ammo(6)|accuracy(96), imodbits_none,
   [(ti_on_weapon_attack, [
       (play_sound, "snd_punk_music_box_sonic"),
       (position_move_y, pos1, 40),
       (try_for_range, ":step", 0, 6),
         (val_add, ":step", 0),
         (position_move_y, pos1, 60),
         (particle_system_burst, "psys_arkham_sonic_ring", pos1, 8),
       (try_end),
   ])]],

  ["k5_arkham_sonic_wave_ammo", "[K5/ARKHAM] High-Frequency Brass Acoustic Cylinder", [("k5_bullet_bag_silver", 0)],
   itp_type_bullets|itp_merchandise|itp_can_penetrate_shield, 0, 380,
   weight(1.2)|abundance(60)|weapon_length(3)|thrust_damage(5, blunt)|max_ammo(36), imodbits_none],

  ["k5_arkham_blue_tesla_rifle", "[K5/ARKHAM] Miskatonic Cobalt-Arc Tesla Rifle", [("k5_arkham_blue_tesla_rifle", 0)],
   itp_type_musket|itp_merchandise|itp_two_handed|itp_primary|itp_can_penetrate_shield|itp_bonus_against_shield,
   itcf_shoot_musket|itcf_reload_musket|itcf_carry_spear,
   3650, weight(5.0)|abundance(30)|difficulty(0)|spd_rtng(46)|shoot_speed(185)|thrust_damage(88, pierce)|max_ammo(4)|accuracy(97), imodbits_none,
   [(ti_on_weapon_attack, [
       (play_sound, "snd_swad_arc_rifle_fire"),
       (position_move_x, pos1, 8),
       (position_move_y, pos1, 85),
       (particle_system_burst, "psys_green_plasma_flare", pos1, 14),
       (particle_system_burst, "psys_green_arc_bolt", pos1, 10),
       (particle_system_burst, "psys_green_arc_sparks", pos1, 24),
   ])]],

  ["k5_arkham_galvanic_scholar_coat", "[K5/ARKHAM] Miskatonic Galvanic Leyden-Pack Investigator Coat", [("k5_arkham_galvanic_scholar_coat", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3250,
   weight(14.5)|abundance(45)|difficulty(7)|body_armor(52)|leg_armor(24), imodbits_armor],

  ["k5_arkham_silver_halide_goggles", "[K5/ARKHAM] Arkham Silver-Halide Aether-Spectrum Goggles", [("k5_arkham_silver_halide_goggles", 0)],
   itp_type_head_armor|itp_merchandise, 0, 1280,
   weight(1.6)|abundance(60)|difficulty(0)|head_armor(40), imodbits_armor],

  # === K3 WEIRD WEST CLOCKWORK SKELETON STEEDS & SHARPS BUFFALO SNIPER ===
  ["k3_clockwork_skel_steed_t3", "[K3/WEST] Weird-West Hydraulic Iron-Bone Clockwork Steed", [("k3_clockwork_skel_steed_t3", 0)],
   itp_type_horse|itp_merchandise, 0, 1750,
   abundance(45)|hit_points(195)|body_armor(48)|difficulty(3)|horse_speed(43)|horse_maneuver(41)|horse_charge(32)|horse_scale(108), imodbits_horse_basic],

  ["k3_chronomancer_mech_steed_t4", "[K3/WEST] Tombstone Steam-Boiler Hydraulic Skeleton Charger", [("k3_chronomancer_mech_steed_t4", 0)],
   itp_type_horse|itp_merchandise, 0, 2950,
   abundance(30)|hit_points(245)|body_armor(62)|difficulty(4)|horse_speed(41)|horse_maneuver(39)|horse_charge(42)|horse_scale(112), imodbits_horse_basic],

  ["k3_bw_war_mech_spider", "[K3/WEST] Barbed-Wire 8-Legged Steam Arachnid Strider", [("k3_bw_mech_spider_ref", 0)],
   itp_type_horse|itp_merchandise, 0, 3450,
   abundance(20)|hit_points(270)|body_armor(66)|difficulty(5)|horse_speed(39)|horse_maneuver(44)|horse_charge(46)|horse_scale(114), imodbits_horse_basic],

  ["k3_sharps_buffalo_sniper", "[K3/WEST] Sharps .50-90 Scoped Buffalo Heavy Sniper Rifle", [("wf_sharps_rifle", 0), ("wf_sharps_rifle_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_can_penetrate_shield|itp_bonus_against_shield,
   itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back,
   2950, weight(4.6)|abundance(35)|difficulty(0)|spd_rtng(44)|shoot_speed(230)|max_ammo(1)|thrust_damage(92, pierce)|accuracy(99), imodbits_none,
   [(ti_on_weapon_attack, [
       (play_sound, "snd_rifle_shot_003"),
       (position_move_x, pos1, -10),
       (position_move_y, pos1, 135),
       (particle_system_burst, "psys_rifle_smoke", pos1, 16),
       (position_move_y, pos1, -30),
       (particle_system_burst, "psys_muzzle_flash", pos1, 2),
   ])]],

  # === K2 VAEGIR HALF-DIESEL TRACTOR-WHEEL STEED & DIESEL GENERATOR ARMOR ===
  ["k2_vaeg_metz_diesel_bike_steed", "[K2/VAEG] Metzengerstein Half-Diesel Tractor-Wheel Skeletal Charger", [("k2_vaeg_metz_diesel_bike_steed", 0)],
   itp_type_horse|itp_merchandise, 0, 3400,
   abundance(30)|hit_points(280)|body_armor(68)|difficulty(4)|horse_speed(40)|horse_maneuver(36)|horse_charge(52)|horse_scale(114), imodbits_horse_basic],

  ["k2_vaeg_diesel_generator_armor", "[K2/VAEG] Carpathian Twin-Cylinder Diesel-Generator Heavy Coat", [("k2_vaeg_diesel_generator_armor", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3850,
   weight(22.0)|abundance(35)|difficulty(9)|body_armor(58)|leg_armor(28), imodbits_armor],
]
'''
    with open(os.path.join(MS_DIR, "step2_punk_items.py"), "w", encoding="utf-8") as f:
        f.write(step2_items_code)

    mi_path = os.path.join(MS_DIR, "module_items.py")
    with open(mi_path, "r", encoding="utf-8") as f:
        mi_text = f.read()

    if "from step2_punk_items import STEP2_PUNK_OVERHAUL_ITEMS" not in mi_text:
        mi_text = mi_text.replace(
            "from k5_inquisition_gear_items import K5_INQUISITION_GEAR_ITEMS",
            "from k5_inquisition_gear_items import K5_INQUISITION_GEAR_ITEMS\nfrom step2_punk_items import STEP2_PUNK_OVERHAUL_ITEMS",
            1,
        )

    splice_block = """# === BEGIN STEP2 PUNK OVERHAUL ITEMS IMPORT ===
] + STEP2_PUNK_OVERHAUL_ITEMS + [
# === END STEP2 PUNK OVERHAUL ITEMS IMPORT ===
"""
    if "# === BEGIN STEP2 PUNK OVERHAUL ITEMS IMPORT ===" not in mi_text:
        anchor = '["ccoop_new_items_end",'
        assert anchor in mi_text, "ccoop_new_items_end not found in module_items.py"
        mi_text = mi_text.replace(anchor, splice_block + anchor, 1)

    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi_text)
    print("[4/7] Generated module_system/step2_punk_items.py & spliced into module_items.py.")


# ==============================================================================
# 5. UPDATE ALL TROOP & NPC SPECS (K1<->K5, K3, K2, 10 BANDITS)
# ==============================================================================
def update_all_troop_and_npc_specs():
    # --- 5A. New K1 Swadia Troop Spec (19th-Century Theocratic Inquisition Crusaders + Steam Cavalry) ---
    new_swadia_spec = {
        "portable_rebuilt": True,
        "troops": {
            "swadian_recruit": {
                "name": "Puritan Nitre-Mine Ascetic",
                "plural": "Puritan Nitre-Mine Ascetics",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 4,
                "guarantee": ["boots", "armor", "helmet"],
                "clear_guarantee": ["horse", "gloves", "ranged", "shield"],
                "wp_expr": "wp_one_handed(65) | wp_two_handed(65) | wp_polearm(75) | wp_crossbow(60)",
                "items": [
                    "itm_k5_inq_ascetic_black_garb",
                    "itm_bw_sp_throd_robe_black",
                    "itm_k5_inq_puritan_masked_hat_a",
                    "itm_gothic_hv_witchhunt",
                    "itm_dac_black_hood",
                    "itm_light_leather_boots",
                    "itm_hunter_boots",
                    "itm_k5_inq_puritan_billhook",
                    "itm_ashwood_pike",
                    "itm_spiked_mace",
                    "itm_military_hammer",
                ],
            },
            "swadian_militia": {
                "name": "Salem Pike Watchman",
                "plural": "Salem Pike Watchmen",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 9,
                "guarantee": ["boots", "armor", "helmet", "shield"],
                "clear_guarantee": ["horse", "gloves", "ranged"],
                "wp_expr": "wp_one_handed(85) | wp_two_handed(85) | wp_polearm(100) | wp_crossbow(65)",
                "items": [
                    "itm_k5_inq_ascetic_black_garb",
                    "itm_bw_sp_throd_robe_theocracy",
                    "itm_gothic_hv_huntercoat2",
                    "itm_k5_inq_puritan_masked_hat_a",
                    "itm_gothic_hv_witchhunt",
                    "itm_gothic_hv_witchhunt2",
                    "itm_hunter_boots",
                    "itm_light_leather_boots",
                    "itm_k5_inq_chapel_board_shield",
                    "itm_k5_inq_blackwood_pavise",
                    "itm_k5_inq_puritan_billhook",
                    "itm_k5_inq_salem_halberd_a",
                    "itm_ashwood_pike",
                    "itm_spiked_mace",
                ],
            },
            "swadian_footman": {
                "name": "Blackwood Abbey Discipline Halberdier",
                "plural": "Blackwood Abbey Discipline Halberdiers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 14,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
                "clear_guarantee": ["horse", "ranged"],
                "wp_expr": "wp_one_handed(105) | wp_two_handed(110) | wp_polearm(130) | wp_crossbow(70)",
                "items": [
                    "itm_k5_inq_executioner_coat",
                    "itm_bw_sp_throd_robe_armoured",
                    "itm_bw_sp_throd_robe_armoured_2",
                    "itm_k5_inq_puritan_masked_hat_b",
                    "itm_gothic_hv_master_witchhunt",
                    "itm_bw_sp_vitzland_salet_heavy_2",
                    "itm_mail_mittens",
                    "itm_scale_gauntlets",
                    "itm_hunter_boots",
                    "itm_inns_pc_zona_engineer_boots",
                    "itm_k5_inq_blackwood_pavise",
                    "itm_k5_inq_cross_board_shield",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k5_inq_salem_halberd_a",
                    "itm_k5_inq_salem_halberd_b",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_infantry": {
                "name": "Nitre-Mine Chainsaw Heavy Protector",
                "plural": "Nitre-Mine Chainsaw Heavy Protectors",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 20,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
                "clear_guarantee": ["horse", "ranged"],
                "wp_expr": "wp_one_handed(130) | wp_two_handed(145) | wp_polearm(165) | wp_crossbow(75)",
                "items": [
                    "itm_k5_inq_nitre_halfplate",
                    "itm_bw_sp_throd_robe_armoured_heavy_1",
                    "itm_bw_sp_throd_robe_armoured_heavy_2",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_bw_sp_vitzland_salet_guard",
                    "itm_bw_sp_vitzland_salet_guard_2",
                    "itm_scale_gauntlets",
                    "itm_inns_pc_zona_engineer_gauntlet",
                    "itm_inns_pc_zona_engineer_boots",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_k5_inq_st_raban_tower_shield",
                    "itm_k5_inq_silver_engraved_pavise",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k1_inq_steam_chainsaw_halberd",
                    "itm_k5_inq_silver_wing_partisan",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_sergeant": {
                "name": "Solomon Holy-Fire Purifier Inquisitor",
                "plural": "Solomon Holy-Fire Purifier Inquisitors",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
                "clear_guarantee": ["horse", "ranged"],
                "wp_expr": "wp_one_handed(155) | wp_two_handed(170) | wp_polearm(190) | wp_firearm(165)",
                "items": [
                    "itm_k5_inq_solomon_inquisitor_plate",
                    "itm_bw_sp_throd_church_guard_1",
                    "itm_bw_sp_throd_church_guard_2",
                    "itm_bw_sp_throd_church_guard_3",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_bw_sp_vitzland_salet_guard_2",
                    "itm_k5_inq_puritan_masked_hat_b",
                    "itm_scale_gauntlets",
                    "itm_inns_pc_zona_engineer_h_gauntlet",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_inns_pc_zona_engineer_boots",
                    "itm_k5_inq_solomon_cross_shield",
                    "itm_k5_inq_silver_engraved_pavise",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k1_inq_steam_chainsaw_halberd",
                    "itm_k5_inq_pendulum_greataxe",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_skirmisher": {
                "name": "Inquisition Salt-Bolt Crossbowman",
                "plural": "Inquisition Salt-Bolt Crossbowmen",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 14,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(95) | wp_two_handed(80) | wp_polearm(80) | wp_crossbow(130)",
                "items": [
                    "itm_k5_inq_executioner_coat",
                    "itm_bw_sp_throd_robe_armoured",
                    "itm_gothic_hv_huntercoat2",
                    "itm_k5_inq_puritan_masked_hat_a",
                    "itm_k5_inq_puritan_masked_hat_b",
                    "itm_mail_mittens",
                    "itm_hunter_boots",
                    "itm_inns_pc_zona_engineer_boots",
                    "itm_k5_inq_blackwood_pavise",
                    "itm_k5_inq_cross_board_shield",
                    "itm_k5_inq_death_warden_xbow",
                    "itm_k5_inq_vh_arbalest",
                    "itm_k5_inq_heavy_salt_bolts",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_crossbowman": {
                "name": "Salem Saint-Silver Witch-Hunter Rifleman",
                "plural": "Salem Saint-Silver Witch-Hunter Riflemen",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 19,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(115) | wp_two_handed(95) | wp_polearm(95) | wp_crossbow(140) | wp_firearm(160)",
                "items": [
                    "itm_k5_inq_executioner_coat",
                    "itm_k5_inq_nitre_halfplate",
                    "itm_bw_sp_throd_robe_armoured_heavy_1",
                    "itm_k5_inq_puritan_masked_hat_b",
                    "itm_gothic_hv_master_witchhunt",
                    "itm_mail_mittens",
                    "itm_scale_gauntlets",
                    "itm_inns_pc_zona_engineer_boots",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_k5_inq_st_raban_tower_shield",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k5_inq_silver_moon_rifle",
                    "itm_k5_inq_theocracy_sniper",
                    "itm_k5_inq_silver_bullets",
                    "itm_gothic_hv_witch_rapier",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_sharpshooter": {
                "name": "Solomon Starlight Grand Inquisitor Arbalest",
                "plural": "Solomon Starlight Grand Inquisitor Arbalests",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(125) | wp_two_handed(105) | wp_polearm(105) | wp_crossbow(190) | wp_firearm(185)",
                "items": [
                    "itm_k5_inq_solomon_inquisitor_plate",
                    "itm_k5_inq_nitre_halfplate",
                    "itm_bw_sp_throd_robe_armoured_heavy_2",
                    "itm_bw_sp_throd_church_guard_1",
                    "itm_k5_inq_puritan_masked_hat_b",
                    "itm_gothic_hv_master_witchhunt",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_scale_gauntlets",
                    "itm_inns_pc_zona_engineer_h_gauntlet",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_inns_pc_zona_engineer_boots",
                    "itm_k5_inq_silver_engraved_pavise",
                    "itm_k5_inq_solomon_cross_shield",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k5_inq_van_helsing_xbow",
                    "itm_k5_inq_mettenheim_arbalest",
                    "itm_k5_inq_master_silver_bolts",
                    "itm_k5_inq_silver_bolts",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_man_at_arms": {
                "name": "Saint-Silver Cross Steam-Cavalryman",
                "plural": "Saint-Silver Cross Steam-Cavalrymen",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 19,
                "min_riding": 4,
                "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "shield", "ranged"],
                "wp_expr": "wp_one_handed(115) | wp_two_handed(105) | wp_polearm(115) | wp_firearm(115)",
                "items": [
                    "itm_k1_inq_steam_courser_t4",
                    "itm_k5_inq_nitre_halfplate",
                    "itm_bw_sp_throd_robe_armoured_heavy_1",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_bw_sp_vitzland_salet_guard",
                    "itm_scale_gauntlets",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_k5_inq_solomon_cross_shield",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k1_inq_brass_censer_flail",
                    "itm_whn_lotd_arming_sword",
                    "itm_k5_inq_six_barrel_carbine",
                    "itm_k5_inq_silver_bullets",
                ],
            },
            "swadian_knight": {
                "name": "Solomon Purifier Steam-Boiler Templar Knight",
                "plural": "Solomon Purifier Steam-Boiler Templar Knights",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 25,
                "min_riding": 5,
                "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "shield", "ranged"],
                "wp_expr": "wp_one_handed(145) | wp_two_handed(140) | wp_polearm(150) | wp_firearm(130)",
                "items": [
                    "itm_k1_inq_solomon_steam_destrier_t5",
                    "itm_k5_inq_solomon_inquisitor_plate",
                    "itm_bw_sp_throd_church_guard_2",
                    "itm_bw_sp_throd_church_guard_3",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_bw_sp_vitzland_salet_guard_2",
                    "itm_inns_pc_zona_engineer_h_gauntlet",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_k5_inq_solomon_cross_shield",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k1_inq_brass_censer_flail",
                    "itm_whn_lotd_sword_b",
                    "itm_k5_inq_six_barrel_carbine",
                    "itm_k5_inq_silver_bullets",
                ],
            },
            "swadian_deserter": {
                "name": "Apostate Inquisition Deserter",
                "plural": "Apostate Inquisition Deserters",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 14,
                "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
                "clear_guarantee": ["horse", "gloves"],
                "wp_expr": "wp_one_handed(95) | wp_polearm(100) | wp_crossbow(120)",
                "items": [
                    "itm_k5_inq_ascetic_black_garb",
                    "itm_gothic_hv_huntercoat2",
                    "itm_k5_inq_puritan_masked_hat_a",
                    "itm_gothic_hv_witchhunt",
                    "itm_hunter_boots",
                    "itm_k5_inq_chapel_board_shield",
                    "itm_k5_inq_crusader_xbow",
                    "itm_k5_inq_salt_bolts",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_prison_guard": {
                "name": "Salem Pit & Pendulum Jailer",
                "plural": "Salem Pit & Pendulum Jailers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 24,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
                "clear_guarantee": ["horse", "ranged"],
                "wp_expr": "wp_one_handed(140) | wp_two_handed(150) | wp_polearm(160)",
                "items": [
                    "itm_k5_inq_nitre_halfplate",
                    "itm_bw_sp_throd_church_guard_1",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_k5_inq_puritan_masked_hat_b",
                    "itm_scale_gauntlets",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_k5_inq_st_raban_tower_shield",
                    "itm_k1_inq_steam_chainsaw_halberd",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
            "swadian_castle_guard": {
                "name": "High Citadel Inquisitor Guard",
                "plural": "High Citadel Inquisitor Guards",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield"],
                "clear_guarantee": ["horse", "ranged"],
                "wp_expr": "wp_one_handed(150) | wp_two_handed(165) | wp_polearm(180)",
                "items": [
                    "itm_k5_inq_solomon_inquisitor_plate",
                    "itm_bw_sp_throd_church_guard_3",
                    "itm_k5_inq_winged_iron_sallet",
                    "itm_bw_sp_vitzland_salet_guard_2",
                    "itm_inns_pc_zona_engineer_h_gauntlet",
                    "itm_inns_pc_zona_engineer_h_boots",
                    "itm_k5_inq_solomon_cross_shield",
                    "itm_k1_inq_scripture_tome_shield",
                    "itm_k1_inq_steam_chainsaw_halberd",
                    "itm_k1_inq_brass_censer_flail",
                ],
            },
        },
    }

    # --- 5B. New K5 Rhodok Troop Spec (Arkham-Baltimore Gaslight Collegium, 100% On-Foot) ---
    new_rhodok_spec = {
        "portable_rebuilt": True,
        "troops": {
            "rhodok_tribesman": {
                "name": "Gaslight Slum Auxiliary",
                "plural": "Gaslight Slum Auxiliaries",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 4,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["helmet", "shield", "ranged", "horse", "gloves"],
                "wp_expr": "wp_one_handed(65) | wp_two_handed(65) | wp_polearm(60) | wp_firearm(45)",
                "items": [
                    "itm_ve_clothes_urban_male1",
                    "itm_ve_clothes_urban_male2",
                    "itm_ve_clothes_urban_male3",
                    "itm_ve_civilian_hat2",
                    "itm_ve_civilian_hat4",
                    "itm_ve_civilian_hat4b",
                    "itm_wf_black_boots",
                    "itm_ankle_boots",
                    "itm_swad_baton_short",
                    "itm_inns_bw_wrench",
                ],
            },
            "rhodok_spearman": {
                "name": "Arkham Gaslight Patrol Constable",
                "plural": "Arkham Gaslight Patrol Constables",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 9,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["shield", "horse"],
                "wp_expr": "wp_one_handed(85) | wp_two_handed(75) | wp_polearm(70) | wp_firearm(80)",
                "items": [
                    "itm_inns_bw_mechanic_blue",
                    "itm_swad_sleuth_gala_coat",
                    "itm_ve_civilian_hat4",
                    "itm_ve_baf_hat1",
                    "itm_inns_pc_mlk_gasmask_black",
                    "itm_bw_sp_republican_gloves_2",
                    "itm_wf_black_boots",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_inns_be_sidearm_colt_m1851_navy",
                    "itm_inns_be_ammo_pistol",
                    "itm_k5_arkham_cane_sword_sheathed",
                ],
            },
            "rhodok_trained_spearman": {
                "name": "Tarr Asylum Containment Warden",
                "plural": "Tarr Asylum Containment Wardens",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 14,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(100) | wp_two_handed(90) | wp_polearm(90) | wp_firearm(95)",
                "items": [
                    "itm_bw_sp_doctor",
                    "itm_bw_sp_dominion_armour",
                    "itm_inns_bw_welder_mask",
                    "itm_bw_sp_dominion_gasmask",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_inns_bw_upgrade_iron_mask_1",
                    "itm_bw_sp_hazard_gloves",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_k5_arkham_cane_sword_sheathed",
                    "itm_swad_baton_shock",
                    "itm_swad_riot_shield",
                    "itm_inns_bw_shotgun_sawnoff",
                    "itm_inns_bw_buckshot_ammo",
                ],
            },
            "rhodok_veteran_spearman": {
                "name": "Miskatonic Acoustic Field Scholar",
                "plural": "Miskatonic Acoustic Field Scholars",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 19,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(120) | wp_two_handed(110) | wp_polearm(105) | wp_firearm(125)",
                "items": [
                    "itm_k5_arkham_galvanic_scholar_coat",
                    "itm_bw_sp_dominion_armour",
                    "itm_bw_sp_entenaii_armour",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_entenaii_helmet_gas",
                    "itm_bw_sp_dominion_raider_helmet_gasmask",
                    "itm_bw_sp_hazard_gloves",
                    "itm_bw_sp_entenaii_gauntlets",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_wf_black_boots",
                    "itm_k5_arkham_clockwork_music_box",
                    "itm_k5_arkham_sonic_wave_ammo",
                    "itm_k5_arkham_cane_sword_sheathed",
                    "itm_swad_electro_blade",
                    "itm_swad_riot_shield",
                ],
            },
            "rhodok_sergeant": {
                "name": "Special-Branch Galvanic Chief Inspector",
                "plural": "Special-Branch Galvanic Chief Inspectors",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(150) | wp_two_handed(140) | wp_polearm(135) | wp_firearm(150)",
                "items": [
                    "itm_k5_arkham_galvanic_scholar_coat",
                    "itm_bw_sp_entenaii_armour_officer",
                    "itm_bw_sp_dominion_armour_officer",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_entenaii_helmet_lord_gas",
                    "itm_bw_sp_dominion_officer_helmet_gasmask",
                    "itm_bw_sp_entenaii_gauntlets",
                    "itm_bw_sp_vitzland_gauntlets",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_gothic_hv_witchhuntboots",
                    "itm_k5_arkham_clockwork_music_box",
                    "itm_k5_arkham_sonic_wave_ammo",
                    "itm_k5_arkham_cane_sword_sheathed",
                    "itm_swad_electro_blade",
                    "itm_swad_riot_shield",
                ],
            },
            "rhodok_crossbowman": {
                "name": "Baltimore Pinkerton Anomaly Sleuth",
                "plural": "Baltimore Pinkerton Anomaly Sleuths",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 10,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["shield", "horse"],
                "wp_expr": "wp_one_handed(85) | wp_two_handed(70) | wp_polearm(70) | wp_firearm(115)",
                "items": [
                    "itm_swad_sleuth_coat",
                    "itm_swad_sleuth_gala_coat",
                    "itm_bw_sp_entenaii_uniform_noble",
                    "itm_ve_civilian_hat1",
                    "itm_ve_civilian_hat3",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_republican_gloves_2",
                    "itm_wf_black_boots",
                    "itm_gothic_hv_witchhuntboots",
                    "itm_inns_be_sidearm_rastgasser",
                    "itm_inns_be_sidearm_gasser",
                    "itm_inns_be_ammo_pistol",
                    "itm_k5_arkham_cane_sword_sheathed",
                ],
            },
            "rhodok_trained_crossbowman": {
                "name": "Gaslight Collegium Silver-Shot Investigator",
                "plural": "Gaslight Collegium Silver-Shot Investigators",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 15,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["shield", "horse"],
                "wp_expr": "wp_one_handed(95) | wp_two_handed(75) | wp_polearm(75) | wp_firearm(135)",
                "items": [
                    "itm_swad_collegium_greatcoat",
                    "itm_bw_sp_entenaii_uniform_officer_2",
                    "itm_ve_baf_hat1",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_union_shanna_w_gasmask_1",
                    "itm_bw_sp_republican_gloves_2",
                    "itm_wf_black_boots",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_inns_be_rifle_winchester_lee",
                    "itm_inns_bw_entenaii_shotgun",
                    "itm_inns_be_ammo_pistol",
                    "itm_k5_arkham_cane_sword_sheathed",
                ],
            },
            "rhodok_veteran_crossbowman": {
                "name": "Miskatonic Galvanic Arc Marksman",
                "plural": "Miskatonic Galvanic Arc Marksmen",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 20,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["shield", "horse"],
                "wp_expr": "wp_one_handed(105) | wp_two_handed(80) | wp_polearm(80) | wp_firearm(160)",
                "items": [
                    "itm_k5_arkham_galvanic_scholar_coat",
                    "itm_swad_collegium_greatcoat",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_entenaii_helmet_3_gas",
                    "itm_bw_sp_hazard_gloves",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_gothic_hv_witchhuntboots",
                    "itm_k5_arkham_blue_tesla_rifle",
                    "itm_swad_arc_metford",
                    "itm_swad_plasma_ammo",
                    "itm_k5_arkham_cane_sword_sheathed",
                ],
            },
            "rhodok_sharpshooter": {
                "name": "Cobalt-Arc Tesla Experimental Fusilier",
                "plural": "Cobalt-Arc Tesla Experimental Fusiliers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["shield", "horse"],
                "wp_expr": "wp_one_handed(115) | wp_two_handed(85) | wp_polearm(85) | wp_firearm(185)",
                "items": [
                    "itm_k5_arkham_galvanic_scholar_coat",
                    "itm_swad_fusilier_greatcoat",
                    "itm_bw_sp_entenaii_uniform_officer_2",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_dominion_officer_helmet_gasmask",
                    "itm_bw_sp_entenaii_helmet_3_gas",
                    "itm_bw_sp_hazard_gloves",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_gothic_hv_witchhuntboots",
                    "itm_k5_arkham_blue_tesla_rifle",
                    "itm_swad_rifle_plasma",
                    "itm_swad_plasma_shotgun",
                    "itm_swad_plasma_ammo",
                    "itm_k5_arkham_cane_sword_sheathed",
                ],
            },
            "rhodok_deserter": {
                "name": "Rogue Pinkerton Investigator",
                "plural": "Rogue Pinkerton Investigators",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 14,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield", "gloves"],
                "wp_expr": "wp_one_handed(95) | wp_firearm(125)",
                "items": [
                    "itm_swad_sleuth_coat",
                    "itm_inns_bw_sloppy_trench_coat",
                    "itm_ve_civilian_hat3",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_wf_black_boots",
                    "itm_inns_be_sidearm_rastgasser",
                    "itm_inns_be_ammo_pistol",
                    "itm_k5_arkham_cane_sword_sheathed",
                ],
            },
            "rhodok_prison_guard": {
                "name": "Tarr Asylum High-Security Warden",
                "plural": "Tarr Asylum High-Security Wardens",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 24,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(140) | wp_two_handed(130) | wp_firearm(135)",
                "items": [
                    "itm_bw_sp_dominion_armour_officer",
                    "itm_k5_arkham_galvanic_scholar_coat",
                    "itm_bw_sp_dominion_officer_helmet_gasmask",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_hazard_gloves",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_swad_riot_shield",
                    "itm_k5_arkham_cane_sword_sheathed",
                    "itm_swad_baton_shock",
                    "itm_k5_arkham_clockwork_music_box",
                    "itm_k5_arkham_sonic_wave_ammo",
                ],
            },
            "rhodok_castle_guard": {
                "name": "Miskatonic Special-Branch Guard",
                "plural": "Miskatonic Special-Branch Guards",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 25,
                "guarantee": ["boots", "armor", "helmet", "gloves", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(150) | wp_two_handed(140) | wp_firearm(160)",
                "items": [
                    "itm_k5_arkham_galvanic_scholar_coat",
                    "itm_bw_sp_entenaii_armour_officer",
                    "itm_bw_sp_entenaii_helmet_lord_gas",
                    "itm_k5_arkham_silver_halide_goggles",
                    "itm_bw_sp_entenaii_gauntlets",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_swad_riot_shield",
                    "itm_k5_arkham_cane_sword_sheathed",
                    "itm_swad_electro_blade",
                    "itm_k5_arkham_blue_tesla_rifle",
                    "itm_swad_plasma_ammo",
                ],
            },
        },
    }

    with open(os.path.join(TOOLS_DIR, "swadia_overhaul_spec.json"), "w", encoding="utf-8") as f:
        json.dump(new_swadia_spec, f, indent=2)
    with open(os.path.join(TOOLS_DIR, "rhodok_overhaul_spec.json"), "w", encoding="utf-8") as f:
        json.dump(new_rhodok_spec, f, indent=2)

    # --- 5C. Swap K1 <-> K5 NPC Wardrobe Specs ---
    old_k1_npc = json.load(open(os.path.join(TOOLS_DIR, "swadia_npc_overhaul_spec.json"), "r", encoding="utf-8"))["troops"]
    old_k5_npc = json.load(open(os.path.join(TOOLS_DIR, "rhodok_npc_overhaul_spec.json"), "r", encoding="utf-8"))["troops"]

    k1_lords = ["kingdom_1_lord", "kingdom_1_pretender"] + [f"knight_1_{i}" for i in range(1, 21)]
    k5_lords = ["kingdom_5_lord", "kingdom_5_pretender"] + [f"knight_5_{i}" for i in range(1, 21)]
    k1_ladies = [k for k in old_k1_npc if "lady" in k]
    k5_ladies = [k for k in old_k5_npc if "lady" in k or "wife" in k or "daughter" in k]

    new_k1_npc_troops = {}
    new_k5_npc_troops = {}

    # 1. Swap 22 K1 Heroes <- Inquisition Lord Kits + Steam Crusader Mounts & New Inquisition Weapons
    for idx, (k1_id, k5_id) in enumerate(zip(k1_lords, k5_lords)):
        base_inq = json.loads(json.dumps(old_k5_npc[k5_id]))
        base_inq["mounted"] = True
        guar = set(base_inq.get("guarantee", [])) | {"boots", "armor", "helmet", "gloves", "horse", "shield", "ranged"}
        base_inq["guarantee"] = sorted(list(guar))
        base_inq["clear_guarantee"] = []
        steed = "itm_k1_inq_solomon_steam_destrier_t5" if idx < 10 else "itm_k1_inq_steam_courser_t4"
        items = [x for x in base_inq["items"] if not x.startswith("itm_swad_")]
        for extra in [steed, "itm_k1_inq_steam_chainsaw_halberd", "itm_k1_inq_brass_censer_flail", "itm_k1_inq_scripture_tome_shield"]:
            if extra not in items:
                items.append(extra)
        base_inq["items"] = items
        new_k1_npc_troops[k1_id] = base_inq

    # 2. Swap 22 K5 Heroes <- Arkham-Baltimore Collegium Kits (100% ON FOOT, ZERO HORSES!)
    for idx, (k5_id, k1_id) in enumerate(zip(k5_lords, k1_lords)):
        base_ark = json.loads(json.dumps(old_k1_npc[k1_id]))
        base_ark["mounted"] = False
        guar = (set(base_ark.get("guarantee", [])) - {"horse"}) | {"boots", "armor", "helmet", "gloves", "ranged"}
        base_ark["guarantee"] = sorted(list(guar))
        base_ark["clear_guarantee"] = ["horse"]
        # Strip all horses & cavalry lances
        items = [
            x
            for x in base_ark["items"]
            if "steed" not in x
            and "charger" not in x
            and "horse" not in x
            and "energy_lance" not in x
        ]
        # Add Arkham signature gear
        if "itm_k5_arkham_cane_sword_sheathed" not in items:
            items.append("itm_k5_arkham_cane_sword_sheathed")
        if idx % 2 == 0:
            for extra in ["itm_k5_arkham_galvanic_scholar_coat", "itm_k5_arkham_silver_halide_goggles", "itm_k5_arkham_blue_tesla_rifle", "itm_swad_plasma_ammo"]:
                if extra not in items:
                    items.append(extra)
        else:
            for extra in ["itm_k5_arkham_galvanic_scholar_coat", "itm_k5_arkham_silver_halide_goggles", "itm_k5_arkham_clockwork_music_box", "itm_k5_arkham_sonic_wave_ammo"]:
                if extra not in items:
                    items.append(extra)
        base_ark["items"] = items
        new_k5_npc_troops[k5_id] = base_ark

    # 3. Swap 20 K1 Ladies <-> 20 K5 Ladies
    for k1_lid, k5_lid in zip(k1_ladies, k5_ladies):
        new_k1_npc_troops[k1_lid] = json.loads(json.dumps(old_k5_npc[k5_lid]))
        new_k5_npc_troops[k5_lid] = json.loads(json.dumps(old_k1_npc[k1_lid]))

    # 4. Guards, Deserters, Messengers, Merchants
    new_k1_npc_troops["swadian_castle_guard"] = json.loads(json.dumps(new_swadia_spec["troops"]["swadian_castle_guard"]))
    new_k1_npc_troops["swadian_prison_guard"] = json.loads(json.dumps(new_swadia_spec["troops"]["swadian_prison_guard"]))
    new_k1_npc_troops["swadian_deserter"] = json.loads(json.dumps(new_swadia_spec["troops"]["swadian_deserter"]))
    new_k1_npc_troops["swadian_merchant"] = json.loads(json.dumps(old_k5_npc["rhodok_merchant"]))
    new_k1_npc_troops["swadian_messenger"] = json.loads(json.dumps(old_k5_npc["rhodok_messenger"]))

    new_k5_npc_troops["rhodok_castle_guard"] = json.loads(json.dumps(new_rhodok_spec["troops"]["rhodok_castle_guard"]))
    new_k5_npc_troops["rhodok_prison_guard"] = json.loads(json.dumps(new_rhodok_spec["troops"]["rhodok_prison_guard"]))
    new_k5_npc_troops["rhodok_deserter"] = json.loads(json.dumps(new_rhodok_spec["troops"]["rhodok_deserter"]))
    new_k5_npc_troops["rhodok_merchant"] = json.loads(json.dumps(old_k1_npc["swadian_merchant"]))
    rk_msg = json.loads(json.dumps(old_k1_npc["swadian_messenger"]))
    rk_msg["mounted"] = False
    rk_msg["guarantee"] = [g for g in rk_msg.get("guarantee", []) if g != "horse"]
    rk_msg["clear_guarantee"] = list(set(rk_msg.get("clear_guarantee", []) + ["horse"]))
    rk_msg["items"] = [x for x in rk_msg["items"] if "horse" not in x and "steed" not in x and "charger" not in x]
    new_k5_npc_troops["rhodok_messenger"] = rk_msg

    # 5. Swap Town NPCs (K1 towns 4, 6, 7, 16 <- old K5 towns 3, 5, 15; K5 towns 3, 5, 15 <- old K1 towns 4, 6, 7)
    town_roles = ["mayor", "seneschal", "weaponsmith", "armorer", "merchant", "horse_merchant", "tavernkeeper", "arena_master", "master_craftsman"]
    k5_ref_towns = ["town_3", "town_5", "town_15", "town_3"]
    for t_k1, t_k5_ref in zip(["town_4", "town_6", "town_7", "town_16"], k5_ref_towns):
        for role in town_roles:
            new_k1_npc_troops[f"{t_k1}_{role}"] = json.loads(json.dumps(old_k5_npc[f"{t_k5_ref}_{role}"]))
    for t_k5, t_k1_ref in zip(["town_3", "town_5", "town_15"], ["town_4", "town_6", "town_7"]):
        for role in town_roles:
            new_k5_npc_troops[f"{t_k5}_{role}"] = json.loads(json.dumps(old_k1_npc[f"{t_k1_ref}_{role}"]))

    # Keep castle seneschals in K5 swapped to Arkham seneschal outfits
    for k in old_k5_npc:
        if k.startswith("castle_") and k.endswith("_seneschal"):
            new_k5_npc_troops[k] = json.loads(json.dumps(old_k1_npc["town_4_seneschal"]))

    # 6. Swap Village Elders
    k1_elders = [k for k in old_k1_npc if k.startswith("village_") and k.endswith("_elder")]
    k5_elders = [k for k in old_k5_npc if k.startswith("village_") and k.endswith("_elder")]
    for idx, ve in enumerate(k1_elders):
        new_k1_npc_troops[ve] = json.loads(json.dumps(old_k5_npc[k5_elders[idx % len(k5_elders)]]))
    for idx, ve in enumerate(k5_elders):
        new_k5_npc_troops[ve] = json.loads(json.dumps(old_k1_npc[k1_elders[idx % len(k1_elders)]]))

    with open(os.path.join(TOOLS_DIR, "swadia_npc_overhaul_spec.json"), "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": new_k1_npc_troops}, f, indent=2)
    with open(os.path.join(TOOLS_DIR, "rhodok_npc_overhaul_spec.json"), "w", encoding="utf-8") as f:
        json.dump({"portable_rebuilt": True, "troops": new_k5_npc_troops}, f, indent=2)

    # --- 5D. Update K3 Weird West Troop & NPC Specs (Purge ALL Native American Items + Add Sharps Marksman, Ghost-Town Marshal & Clockwork Skeleton Cavalry) ---
    k3_spec_path = os.path.join(TOOLS_DIR, "khergit_overhaul_spec.json")
    k3_spec = json.load(open(k3_spec_path, "r", encoding="utf-8"))

    # Replace khergit_skirmisher: remove itm_kherg_t2_apache_vest & itm_wf_iron_tomahawk
    k3_spec["troops"]["khergit_skirmisher"]["items"] = [
        "itm_kherg_t2_shirt_b",
        "itm_kherg_t2_poncho_b",
        "itm_kherg_t2_shirt_e",
        "itm_kherg_t2_straw_bandana",
        "itm_kherg_t2_brown_bandana",
        "itm_kherg_t2_banded_hat",
        "itm_kherg_prospector_boots",
        "itm_kherg_cowboy_boots",
        "itm_kherg_winchester_shorty",
        "itm_kherg_cartridges_ammo",
        "itm_wf_bowie",
        "itm_wf_machete",
    ]

    # khergit_horseman -> T3/T4 Clockwork Skeleton Dragoon (Mounted on itm_k3_clockwork_skel_steed_t3 with carbine/revolver)
    k3_spec["troops"]["khergit_horseman"] = {
        "name": "Tomb-Claim Clockwork Skeleton Rider",
        "plural": "Tomb-Claim Clockwork Skeleton Riders",
        "mode": "replace_all",
        "mounted": True,
        "min_level": 15,
        "min_riding": 3,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "wp_expr": "wp_one_handed(95) | wp_two_handed(85) | wp_polearm(90) | wp_firearm(125) | wp_throwing(95)",
        "items": [
            "itm_k3_clockwork_skel_steed_t3",
            "itm_kherg_t3_open_coat_br",
            "itm_kherg_t3_open_coat_blk",
            "itm_kherg_t3_closed_coat_br",
            "itm_kherg_t3_mechanic_br",
            "itm_kherg_tomb_slouch_hat",
            "itm_kherg_tomb_sq_sombrero",
            "itm_kherg_tomb_sombrero",
            "itm_inns_bw_brassknuckles",
            "itm_kherg_cowboy_boots",
            "itm_kherg_winchester_carbine",
            "itm_kherg_spencer_carbine",
            "itm_kherg_cartridges_ammo",
            "itm_wf_cavalry_sabre_b",
            "itm_wf_machete",
        ],
    }

    # khergit_lancer -> T5 Tombstone Steam-Boiler Skeleton Cavalry (Mounted on itm_k3_chronomancer_mech_steed_t4 with shotgun/carbine)
    k3_spec["troops"]["khergit_lancer"] = {
        "name": "Tombstone Steam-Skeleton Ironclad Cavalry",
        "plural": "Tombstone Steam-Skeleton Ironclad Cavalries",
        "mode": "replace_all",
        "mounted": True,
        "min_level": 24,
        "min_riding": 4,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "wp_expr": "wp_one_handed(130) | wp_two_handed(120) | wp_polearm(125) | wp_firearm(135) | wp_throwing(105)",
        "items": [
            "itm_k3_chronomancer_mech_steed_t4",
            "itm_kherg_marshal_black_coat",
            "itm_kherg_marshal_armored_coat",
            "itm_kherg_marshal_iron_poncho",
            "itm_kherg_marshal_duster_blk",
            "itm_kherg_marshal_black_hat",
            "itm_kherg_marshal_iron_bandana",
            "itm_kherg_marshal_cowboy_mask",
            "itm_gothic_hv_vampire_gauntlets5",
            "itm_gothic_hv_hunter_boots",
            "itm_kherg_outlaw_boots",
            "itm_kherg_m1897_shotgun",
            "itm_kherg_shotgun8",
            "itm_kherg_cartridges_ammo",
            "itm_kherg_eaglehead_sabre",
            "itm_fighting_pick",
        ],
    }

    # khergit_horse_archer -> T4 Sharps Buffalo Heavy Marksman (沙普斯猎牛重狙手, On-Foot Heavy Sniper!)
    k3_spec["troops"]["khergit_horse_archer"] = {
        "name": "Sharps Buffalo Heavy Marksman",
        "plural": "Sharps Buffalo Heavy Marksmen",
        "mode": "replace_all",
        "mounted": False,
        "min_level": 19,
        "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
        "clear_guarantee": ["horse", "shield"],
        "wp_expr": "wp_one_handed(100) | wp_two_handed(90) | wp_polearm(85) | wp_firearm(160)",
        "items": [
            "itm_kherg_t3_open_coat_blk",
            "itm_kherg_t3_closed_coat_br",
            "itm_kherg_marshal_duster_blk",
            "itm_kherg_tomb_slouch_hat",
            "itm_kherg_marshal_black_hat",
            "itm_kherg_marshal_iron_bandana",
            "itm_kherg_cavalry_gloves",
            "itm_kherg_cowboy_boots",
            "itm_kherg_outlaw_boots",
            "itm_k3_sharps_buffalo_sniper",
            "itm_kherg_sharps_rifle",
            "itm_kherg_cartridges_ammo",
            "itm_wf_bowie",
            "itm_wf_machete3",
        ],
    }

    # khergit_veteran_horse_archer -> T5 Ghost-Town Marshal (幽灵镇警长, Top Ranged Marshal!)
    k3_spec["troops"]["khergit_veteran_horse_archer"] = {
        "name": "Ghost-Town Marshal",
        "plural": "Ghost-Town Marshals",
        "mode": "replace_all",
        "mounted": False,
        "min_level": 25,
        "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
        "clear_guarantee": ["horse", "shield"],
        "wp_expr": "wp_one_handed(135) | wp_two_handed(115) | wp_polearm(110) | wp_firearm(190)",
        "items": [
            "itm_kherg_marshal_black_coat",
            "itm_kherg_marshal_armored_coat",
            "itm_kherg_marshal_iron_poncho",
            "itm_kherg_outlaw_sheriff_coat",
            "itm_kherg_marshal_black_hat",
            "itm_kherg_marshal_cowboy_mask",
            "itm_kherg_marshal_iron_bandana",
            "itm_kherg_marshal_gloves",
            "itm_gothic_hv_vampire_gauntlets5",
            "itm_kherg_outlaw_boots",
            "itm_gothic_hv_hunter_boots",
            "itm_k3_sharps_buffalo_sniper",
            "itm_kherg_winchester_nickel",
            "itm_kherg_golden_dual_revolvers",
            "itm_kherg_cartridges_ammo",
            "itm_kherg_eaglehead_sabre",
        ],
    }

    with open(k3_spec_path, "w", encoding="utf-8") as f:
        json.dump(k3_spec, f, indent=2)

    # Update khergit_npc_overhaul_spec.json: replace knight_3_9, knight_3_10, kingdom_3_lady_17, kingdom_3_lady_18 & give K3 lords mechanical steeds
    k3_npc_path = os.path.join(TOOLS_DIR, "khergit_npc_overhaul_spec.json")
    k3_npc = json.load(open(k3_npc_path, "r", encoding="utf-8"))
    k3_npc["troops"]["knight_3_9"] = json.loads(json.dumps(k3_npc["troops"]["knight_3_1"]))
    k3_npc["troops"]["knight_3_10"] = json.loads(json.dumps(k3_npc["troops"]["knight_3_2"]))
    k3_npc["troops"]["kingdom_3_lady_17"] = json.loads(json.dumps(k3_npc["troops"]["kingdom_3_lady_1"]))
    k3_npc["troops"]["kingdom_3_lady_18"] = json.loads(json.dumps(k3_npc["troops"]["kingdom_3_lady_2"]))

    k3_lord_keys = ["kingdom_3_lord", "kingdom_3_pretender"] + [f"knight_3_{i}" for i in range(1, 21)]
    for idx, lk in enumerate(k3_lord_keys):
        if lk in k3_npc["troops"]:
            entry = k3_npc["troops"][lk]
            steed = "itm_k3_chronomancer_mech_steed_t4" if idx < 12 else "itm_k3_clockwork_skel_steed_t3"
            items = [
                x
                for x in entry.get("items", [])
                if not x.startswith("itm_wf_thouroughbred")
                and not x.startswith("itm_wf_standardbred")
                and not x.startswith("itm_wf_american")
                and not x.startswith("itm_wf_morgan")
                and not x.startswith("itm_kherg_apache")
                and not x.startswith("itm_kherg_comanche")
                and "ind_" not in x
            ]
            if steed not in items:
                items.append(steed)
            entry["items"] = items
            # Reset any Native American face keys if present
            entry.pop("face_key_1", None)
            entry.pop("face_key_2", None)
    with open(k3_npc_path, "w", encoding="utf-8") as f:
        json.dump(k3_npc, f, indent=2)

    # --- 5E. Update K2 Vaegir Troop & NPC Specs (Half-Diesel Tractor-Wheel Skeletal Steed + Diesel Generator Armor + Red-Death Flamer) ---
    k2_spec_path = os.path.join(TOOLS_DIR, "vaegir_overhaul_spec.json")
    k2_spec = json.load(open(k2_spec_path, "r", encoding="utf-8"))
    k2_spec["troops"]["vaegir_guard"]["items"] = [
        "itm_k2_vaeg_diesel_generator_armor",
        "itm_gothic_hv_vampire_plate_armour_red",
        "itm_vaeg_boyar_lamellar",
        "itm_vaeg_litchina_helm",
        "itm_vaeg_boyar_mask_helm",
        "itm_inns_bw_vitzland_salet_3_gasmask",
        "itm_gothic_hv_vampire_gauntlets4",
        "itm_gothic_hv_vampire_greaves4",
        "itm_gothic_hv_vampire_greaves6",
        "itm_gothic_hv_vampire_bardiche",
        "itm_gothic_hv_vampire_bardiche3",
        "itm_bw_sp_giant_hammer",
        "itm_vaeg_trench_shotgun",
        "itm_vaeg_rifle_ammo",
    ]
    k2_spec["troops"]["vaegir_knight"] = {
        "name": "Metzengerstein Half-Diesel Iron Chevalier",
        "plural": "Metzengerstein Half-Diesel Iron Chevaliers",
        "mode": "replace_all",
        "mounted": True,
        "min_level": 24,
        "min_riding": 4,
        "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
        "clear_guarantee": ["shield"],
        "wp_expr": "wp_one_handed(115) | wp_two_handed(100) | wp_polearm(115) | wp_firearm(105)",
        "items": [
            "itm_k2_vaeg_metz_diesel_bike_steed",
            "itm_k2_vaeg_diesel_generator_armor",
            "itm_vaeg_black_cossack",
            "itm_vaeg_wg_colonel_coat",
            "itm_vaeg_hetman_cherkeska",
            "itm_vaeg_hetman_papakha",
            "itm_vaeg_litchina_helm",
            "itm_inns_bw_vitzland_salet_3_gasmask",
            "itm_vaeg_cossack_gloves",
            "itm_vaeg_cossack_boots",
            "itm_vaeg_black_cav_boots",
            "itm_vaeg_cossack_pike",
            "itm_vaeg_shashka_1881",
            "itm_vaeg_nagant_revolver",
            "itm_vaeg_mosin_carbine",
            "itm_vaeg_rifle_ammo",
        ],
    }
    with open(k2_spec_path, "w", encoding="utf-8") as f:
        json.dump(k2_spec, f, indent=2)

    k2_npc_path = os.path.join(TOOLS_DIR, "vaegir_npc_overhaul_spec.json")
    k2_npc = json.load(open(k2_npc_path, "r", encoding="utf-8"))
    k2_lord_keys = ["kingdom_2_lord", "kingdom_2_pretender"] + [f"knight_2_{i}" for i in range(1, 21)]
    for idx, lk in enumerate(k2_lord_keys):
        if lk in k2_npc["troops"]:
            entry = k2_npc["troops"][lk]
            items = [
                x
                for x in entry.get("items", [])
                if not x.startswith("itm_vaeg_metz_charger") and x != "itm_gothic_hv_vampire_hunter"
            ]
            items.append("itm_k2_vaeg_metz_diesel_bike_steed")
            if idx < 10 and "itm_k2_vaeg_diesel_generator_armor" not in items:
                items.insert(0, "itm_k2_vaeg_diesel_generator_armor")
            entry["items"] = items
    with open(k2_npc_path, "w", encoding="utf-8") as f:
        json.dump(k2_npc, f, indent=2)

    # --- 5F. Create bandit_overhaul_spec.json for All 10 Calradian Bandits (1889 Industrial-Gothic Overhaul) ---
    bandit_spec = {
        "portable_rebuilt": True,
        "troops": {
            "looter": {
                "name": "Gaslight Slum Scavenger",
                "plural": "Gaslight Slum Scavengers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 4,
                "guarantee": ["boots", "armor"],
                "clear_guarantee": ["horse", "shield", "helmet", "gloves", "ranged"],
                "wp_expr": "wp_one_handed(55) | wp_two_handed(55) | wp_throwing(50)",
                "items": [
                    "itm_ve_clothes_urban_male1",
                    "itm_ve_clothes_urban_male3",
                    "itm_vaeg_peasant_a",
                    "itm_ve_civilian_hat2",
                    "itm_inns_bw_gas_mask_ca_90",
                    "itm_ankle_boots",
                    "itm_vaeg_serf_puttees",
                    "itm_inns_bw_wrench",
                    "itm_inns_bw_crowbar",
                    "itm_inns_bw_lead_pipe",
                    "itm_vaeg_vodka_bottle",
                ],
            },
            "bandit": {
                "name": "Gaslight Sewer Footpad",
                "plural": "Gaslight Sewer Footpads",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 10,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield", "gloves"],
                "wp_expr": "wp_one_handed(80) | wp_two_handed(75) | wp_firearm(75)",
                "items": [
                    "itm_inns_bw_sloppy_trench_coat",
                    "itm_inns_bw_mechanic_blue",
                    "itm_ve_civilian_hat3",
                    "itm_inns_pc_mlk_gasmask_black",
                    "itm_wf_black_boots",
                    "itm_kherg_boot_pistol",
                    "itm_kherg_cartridges_ammo",
                    "itm_wf_machete",
                    "itm_swad_baton_short",
                ],
            },
            "brigand": {
                "name": "Railway Coach Brigand",
                "plural": "Railway Coach Brigands",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 16,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(100) | wp_two_handed(90) | wp_firearm(105)",
                "items": [
                    "itm_kherg_t3_open_coat_blk",
                    "itm_kherg_t3_open_coat_br",
                    "itm_kherg_tomb_slouch_hat",
                    "itm_kherg_t2_brown_bandana",
                    "itm_kherg_cowboy_boots",
                    "itm_vaeg_cossack_horse_1",
                    "itm_k3_clockwork_skel_steed_t3",
                    "itm_kherg_winchester_shorty",
                    "itm_kherg_cartridges_ammo",
                    "itm_wf_m1862_sabre",
                    "itm_wf_bowie",
                ],
            },
            "forest_bandit": {
                "name": "Blackwood Heretic Poacher",
                "plural": "Blackwood Heretic Poachers",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 11,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(90) | wp_polearm(95) | wp_crossbow(110) | wp_firearm(105)",
                "items": [
                    "itm_k5_inq_ascetic_black_garb",
                    "itm_gothic_hv_huntercoat2",
                    "itm_k5_inq_puritan_masked_hat_a",
                    "itm_dac_black_hood",
                    "itm_hunter_boots",
                    "itm_k5_inq_crusader_xbow",
                    "itm_k5_inq_salt_bolts",
                    "itm_k5_inq_puritan_billhook",
                    "itm_spiked_mace",
                ],
            },
            "mountain_bandit": {
                "name": "Tarr Asylum Escaped Lunatic",
                "plural": "Tarr Asylum Escaped Lunatics",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 11,
                "guarantee": ["boots", "armor", "helmet", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(95) | wp_two_handed(95) | wp_firearm(90)",
                "items": [
                    "itm_bw_sp_doctor",
                    "itm_inns_bw_sloppy_trench_coat",
                    "itm_inns_bw_welder_mask",
                    "itm_inns_bw_upgrade_iron_mask_1",
                    "itm_inns_bw_upgrade_iron_mask_2",
                    "itm_inns_pc_mlk_diving_boots",
                    "itm_inns_bw_shotgun_sawnoff",
                    "itm_inns_bw_buckshot_ammo",
                    "itm_inns_bw_lead_pipe",
                    "itm_swad_baton_heavy",
                ],
            },
            "sea_raider": {
                "name": "Innsmouth Sea Raider",
                "plural": "Innsmouth Sea Raiders",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 12,
                "guarantee": ["boots", "armor", "helmet", "shield", "ranged"],
                "clear_guarantee": ["horse"],
                "wp_expr": "wp_one_handed(110) | wp_two_handed(105) | wp_polearm(105) | wp_throwing(115)",
                "items": [
                    "itm_inns_bw_fisher_3",
                    "itm_k4_wh_oilskin_apron_dark",
                    "itm_k4_wh_dagon_fanatic",
                    "itm_k4_wh_mariner_hat_a",
                    "itm_k4_wh_mariner_hat_b",
                    "itm_inns_bw_gas_mask_brown_01",
                    "itm_k4_wh_wader_boots_russet",
                    "itm_k4_wh_plank_buckler",
                    "itm_inns_pc_cb_knight_shield",
                    "itm_lab_harpoon_throwing",
                    "itm_k4_wh_whaler_butcher_cleaver",
                    "itm_test_harpoon",
                ],
            },
            "steppe_bandit": {
                "name": "Badlands Train Outlaw",
                "plural": "Badlands Train Outlaws",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 12,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(95) | wp_two_handed(85) | wp_firearm(115) | wp_throwing(95)",
                "items": [
                    "itm_k3_clockwork_skel_steed_t3",
                    "itm_kherg_t2_poncho_b",
                    "itm_kherg_t3_open_coat_br",
                    "itm_kherg_t2_straw_bandana",
                    "itm_kherg_t2_brown_bandana",
                    "itm_kherg_cowboy_boots",
                    "itm_kherg_winchester_carbine",
                    "itm_kherg_colt_dragoon",
                    "itm_kherg_cartridges_ammo",
                    "itm_wf_bowie",
                    "itm_wf_machete",
                ],
            },
            "taiga_bandit": {
                "name": "Siberian White-Guard Deserter",
                "plural": "Siberian White-Guard Deserters",
                "mode": "replace_all",
                "mounted": False,
                "min_level": 15,
                "guarantee": ["boots", "armor", "helmet", "gloves", "ranged"],
                "clear_guarantee": ["horse", "shield"],
                "wp_expr": "wp_one_handed(100) | wp_two_handed(105) | wp_polearm(105) | wp_firearm(110)",
                "items": [
                    "itm_vaeg_wg_pvt_coat",
                    "itm_vaeg_wg_veteran_coat",
                    "itm_inns_bw_hood_brown_gasmask",
                    "itm_vaeg_papakha_black_fur",
                    "itm_vaeg_cossack_gloves",
                    "itm_vaeg_infantry_boots",
                    "itm_vaeg_mosin_carbine",
                    "itm_vaeg_nagant_revolver",
                    "itm_vaeg_rifle_ammo",
                    "itm_bw_sp_ashmaker_war_club",
                    "itm_inns_bw_pickaxe",
                ],
            },
            "desert_bandit": {
                "name": "Crypt-Robber Ghoul Outrider",
                "plural": "Crypt-Robber Ghoul Outriders",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 14,
                "min_riding": 3,
                "guarantee": ["boots", "armor", "helmet", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(105) | wp_two_handed(105) | wp_polearm(105) | wp_firearm(105)",
                "items": [
                    "itm_k3_clockwork_skel_steed_t3",
                    "itm_bw_sp_throd_robe_black",
                    "itm_k5_inq_ascetic_black_garb",
                    "itm_inns_bw_upgrade_iron_mask_3",
                    "itm_dac_black_hood",
                    "itm_hunter_boots",
                    "itm_k5_inq_silver_moon_rifle",
                    "itm_k5_inq_silver_bullets",
                    "itm_k4_wh_whaler_butcher_cleaver",
                ],
            },
            "black_khergit_horseman": {
                "name": "Clockwork Spider Outlaw Raider",
                "plural": "Clockwork Spider Outlaw Raiders",
                "mode": "replace_all",
                "mounted": True,
                "min_level": 21,
                "min_riding": 4,
                "guarantee": ["boots", "armor", "helmet", "gloves", "horse", "ranged"],
                "clear_guarantee": ["shield"],
                "wp_expr": "wp_one_handed(125) | wp_two_handed(120) | wp_polearm(120) | wp_firearm(140)",
                "items": [
                    "itm_k3_bw_war_mech_spider",
                    "itm_k3_chronomancer_mech_steed_t4",
                    "itm_kherg_marshal_black_coat",
                    "itm_kherg_marshal_iron_poncho",
                    "itm_kherg_marshal_cowboy_mask",
                    "itm_kherg_marshal_iron_bandana",
                    "itm_gothic_hv_vampire_gauntlets5",
                    "itm_kherg_outlaw_boots",
                    "itm_kherg_m1897_shotgun",
                    "itm_kherg_shotgun8",
                    "itm_kherg_cartridges_ammo",
                    "itm_kherg_eaglehead_sabre",
                ],
            },
        },
    }
    with open(os.path.join(TOOLS_DIR, "bandit_overhaul_spec.json"), "w", encoding="utf-8") as f:
        json.dump(bandit_spec, f, indent=2)

    print("[5/7] Updated all troop & NPC spec JSONs (K1<->K5, K3, K2, 10 Bandits).")


# ==============================================================================
# 6. UPDATE RUNTIME TRIGGERS IN module_mission_templates.py
# ==============================================================================
def update_mission_templates():
    mt_path = os.path.join(MS_DIR, "module_mission_templates.py")
    with open(mt_path, "r", encoding="utf-8") as f:
        text = f.read()

    # 6A. Replace common_enforce_swadia_lowtier_kits (now K1 Inquisition Crusaders!)
    new_swadia_kits = """common_enforce_swadia_lowtier_kits = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # K1 T4 Nitre-Mine Chainsaw Heavy Protector: 40% wield 2H Steam Chainsaw Halberd or Polehammer
      (eq, ":troop_no", "trp_swadian_infantry"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 40),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_silver_wing_partisan"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_silver_wing_partisan"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_k1_inq_steam_chainsaw_halberd"),
      (agent_set_wielded_item, ":agent_no", "itm_k1_inq_steam_chainsaw_halberd"),
    (else_try),
      # K1 T5 Solomon Holy-Fire Purifier Inquisitor: 35% equip Consecrated White-Phosphorus Flamethrower
      (eq, ":troop_no", "trp_swadian_sergeant"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 35),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_solomon_cross_shield"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_solomon_cross_shield"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_silver_engraved_pavise"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_silver_engraved_pavise"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_k1_inq_holy_phosphorus_flamer"),
      (agent_equip_item, ":agent_no", "itm_k1_inq_holy_phosphorus_ammo"),
      (agent_set_wielded_item, ":agent_no", "itm_k1_inq_holy_phosphorus_flamer"),
    (else_try),
      # K1 T5-R Solomon Starlight Grand Inquisitor Arbalest: 30% Six-Barrel Silver Carbine variant
      (eq, ":troop_no", "trp_swadian_sharpshooter"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 30),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_van_helsing_xbow"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_van_helsing_xbow"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_mettenheim_arbalest"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_mettenheim_arbalest"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_master_silver_bolts"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_master_silver_bolts"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k5_inq_silver_bolts"),
        (agent_unequip_item, ":agent_no", "itm_k5_inq_silver_bolts"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_k5_inq_silver_bullets"),
      (agent_equip_item, ":agent_no", "itm_k5_inq_six_barrel_carbine"),
      (agent_set_wielded_item, ":agent_no", "itm_k5_inq_six_barrel_carbine"),
    (try_end),
  ])"""

    text = re.sub(
        r"common_enforce_swadia_lowtier_kits = \(\n  ti_on_agent_spawn.*?\n  \]\)",
        new_swadia_kits,
        text,
        count=1,
        flags=re.S,
    )

    # 6B. Replace common_enforce_rhodok_kits (now K5 Arkham-Baltimore Gaslight Collegium!)
    new_rhodok_kits = """common_enforce_rhodok_kits = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # K5 T1 Gaslight Slum Auxiliary: 50% swap short baton + wrench to 2H heavy lead pipe
      (eq, ":troop_no", "trp_rhodok_tribesman"),
      (store_random_in_range, ":roll", 0, 2),
      (eq, ":roll", 1),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_swad_baton_short"),
        (agent_unequip_item, ":agent_no", "itm_swad_baton_short"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_bw_wrench"),
        (agent_unequip_item, ":agent_no", "itm_inns_bw_wrench"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_inns_bw_lead_pipe"),
      (agent_set_wielded_item, ":agent_no", "itm_inns_bw_lead_pipe"),
    (else_try),
      # K5 T2 Arkham Gaslight Patrol Constable: 50% swap Navy revolver for Riot Shield + Dual-Mode Cane-Sword
      (eq, ":troop_no", "trp_rhodok_spearman"),
      (store_random_in_range, ":roll", 0, 2),
      (eq, ":roll", 1),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_be_sidearm_colt_m1851_navy"),
        (agent_unequip_item, ":agent_no", "itm_inns_be_sidearm_colt_m1851_navy"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_inns_be_ammo_pistol"),
        (agent_unequip_item, ":agent_no", "itm_inns_be_ammo_pistol"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_swad_riot_shield"),
      (agent_equip_item, ":agent_no", "itm_k5_arkham_cane_sword_sheathed"),
      (agent_set_wielded_item, ":agent_no", "itm_k5_arkham_cane_sword_sheathed"),
    (else_try),
      # K5 T4 Miskatonic Acoustic Field Scholar: ensure Clockwork Music Box + Cane-Sword
      (eq, ":troop_no", "trp_rhodok_veteran_spearman"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 45),
      (agent_equip_item, ":agent_no", "itm_k5_arkham_clockwork_music_box"),
      (agent_equip_item, ":agent_no", "itm_k5_arkham_sonic_wave_ammo"),
      (agent_set_wielded_item, ":agent_no", "itm_k5_arkham_clockwork_music_box"),
    (else_try),
      # K5 T5-R Cobalt-Arc Tesla Experimental Fusilier: ensure Cobalt-Blue Tesla Rifle
      (eq, ":troop_no", "trp_rhodok_sharpshooter"),
      (store_random_in_range, ":roll", 0, 100),
      (lt, ":roll", 55),
      (agent_equip_item, ":agent_no", "itm_k5_arkham_blue_tesla_rifle"),
      (agent_equip_item, ":agent_no", "itm_swad_plasma_ammo"),
      (agent_set_wielded_item, ":agent_no", "itm_k5_arkham_blue_tesla_rifle"),
    (try_end),
  ])"""

    text = re.sub(
        r"common_enforce_rhodok_kits = \(\n  ti_on_agent_spawn.*?\n  \]\)",
        new_rhodok_kits,
        text,
        count=1,
        flags=re.S,
    )

    # 6C. Replace common_enforce_khergit_kits (De-Indianized: no Indian bows/arrows/shields!)
    new_khergit_kits = """common_enforce_khergit_kits = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      # T4 Sharps Buffalo Heavy Marksman: 65% Scoped Sharps Sniper, 35% Nickel Winchester + Dynamite
      (eq, ":troop_no", "trp_khergit_horse_archer"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 3),
      (agent_equip_item, ":agent_no", "itm_kherg_dynamite"),
    (else_try),
      # T5 Ghost-Town Marshal: 60% Scoped Sharps + Dual Golden Revolvers, 40% Nickel Winchester + Dual Revolvers
      (eq, ":troop_no", "trp_khergit_veteran_horse_archer"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 4),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_k3_sharps_buffalo_sniper"),
        (agent_unequip_item, ":agent_no", "itm_k3_sharps_buffalo_sniper"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_kherg_winchester_nickel"),
      (agent_set_wielded_item, ":agent_no", "itm_kherg_winchester_nickel"),
    (else_try),
      # K3 Bastion Marshal Guard: 50% Twin Revolvers (default), 50% Nickel Winchester
      (eq, ":troop_no", "trp_khergit_castle_guard"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 5),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_golden_dual_revolvers"),
        (agent_unequip_item, ":agent_no", "itm_kherg_golden_dual_revolvers"),
      (try_end),
      (try_begin),
        (agent_has_item_equipped, ":agent_no", "itm_kherg_lemat_revolver"),
        (agent_unequip_item, ":agent_no", "itm_kherg_lemat_revolver"),
      (try_end),
      (agent_equip_item, ":agent_no", "itm_kherg_winchester_nickel"),
      (agent_set_wielded_item, ":agent_no", "itm_kherg_winchester_nickel"),
    (else_try),
      # T5 Tombstone Steam-Skeleton Ironclad Cavalry: 80% Shotguns (default), 20% Heavy Blasting Bundle
      (eq, ":troop_no", "trp_khergit_lancer"),
      (store_random_in_range, ":roll", 0, 10),
      (lt, ":roll", 2),
      (agent_equip_item, ":agent_no", "itm_kherg_dynamite_big"),
    (try_end),
  ])"""

    text = re.sub(
        r"common_enforce_khergit_kits = \(\n  ti_on_agent_spawn.*?\n  \]\)",
        new_khergit_kits,
        text,
        count=1,
        flags=re.S,
    )

    # 6D. Swap fac_kingdom_5 <-> fac_kingdom_1 in common_enforce_rhodok_civilians & common_enforce_swadia_civilians
    # and expand common_enforce_swadia_civilians (now for fac_kingdom_5 Arkham-Baltimore!) to also cover farmers/townsmen/peasant_women
    new_swadia_civs_for_k5 = """common_enforce_swadia_civilians = (
  ti_on_agent_spawn, 0, 0, [],
  [
    (store_trigger_param_1, ":agent_no"),
    (agent_is_human, ":agent_no"),
    (is_between, "$current_town", centers_begin, centers_end),
    (party_slot_eq, "$current_town", slot_center_original_faction, "fac_kingdom_5"),
    (agent_get_troop_id, ":troop_no", ":agent_no"),
    (try_begin),
      (this_or_next|eq, ":troop_no", "trp_town_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_village_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_spy_walker_1"),
      (this_or_next|eq, ":troop_no", "trp_farmer"),
      (this_or_next|eq, ":troop_no", "trp_farmer_from_bandit_village"),
      (eq, ":troop_no", "trp_townsman"),
      (try_for_range, ":slot", 0, 9),
        (agent_get_item_slot, ":cur_item", ":agent_no", ":slot"),
        (gt, ":cur_item", 0),
        (agent_unequip_item, ":agent_no", ":cur_item"),
      (try_end),
      (store_random_in_range, ":roll", 0, 4),
      (try_begin),
        (eq, ":roll", 0),
        (agent_equip_item, ":agent_no", "itm_inns_bw_mechanic_blue"),
        (agent_equip_item, ":agent_no", "itm_ve_civilian_hat1"),
        (agent_equip_item, ":agent_no", "itm_leather_boots"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_bw_sp_union_uniform_levy"),
        (agent_equip_item, ":agent_no", "itm_inns_be_civilian_hat2"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_inns_bw_sloppy_trench_coat"),
        (agent_equip_item, ":agent_no", "itm_ve_civilian_hat3"),
        (agent_equip_item, ":agent_no", "itm_leather_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_ve_clothes_urban_male2"),
        (agent_equip_item, ":agent_no", "itm_inns_be_civilian_hat4"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (try_end),
    (else_try),
      (this_or_next|eq, ":troop_no", "trp_town_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_village_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_spy_walker_2"),
      (this_or_next|eq, ":troop_no", "trp_peasant_woman"),
      (eq, ":troop_no", "trp_follower_woman"),
      (try_for_range, ":slot", 0, 9),
        (agent_get_item_slot, ":cur_item", ":agent_no", ":slot"),
        (gt, ":cur_item", 0),
        (agent_unequip_item, ":agent_no", ":cur_item"),
      (try_end),
      (store_random_in_range, ":roll", 0, 4),
      (try_begin),
        (eq, ":roll", 0),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress1"),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress_hat1"),
        (agent_equip_item, ":agent_no", "itm_gothic_hv_vampire_shoes"),
      (else_try),
        (eq, ":roll", 1),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress2"),
        (agent_equip_item, ":agent_no", "itm_ve_urban_dress_hat2"),
        (agent_equip_item, ":agent_no", "itm_gothic_hv_vampire_shoes"),
      (else_try),
        (eq, ":roll", 2),
        (agent_equip_item, ":agent_no", "itm_blue_dress"),
        (agent_equip_item, ":agent_no", "itm_dac_female_hood"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (else_try),
        (eq, ":roll", 3),
        (agent_equip_item, ":agent_no", "itm_woolen_dress"),
        (agent_equip_item, ":agent_no", "itm_inns_be_civilian_hat3"),
        (agent_equip_item, ":agent_no", "itm_ankle_boots"),
      (try_end),
    (try_end),
  ])"""

    # In common_enforce_rhodok_civilians (lines 1136-1221), change fac_kingdom_5 -> fac_kingdom_1
    text = re.sub(
        r'(common_enforce_rhodok_civilians = \(\n.*?slot_center_original_faction, )"fac_kingdom_5"',
        r'\1"fac_kingdom_1"',
        text,
        count=1,
        flags=re.S,
    )
    # Replace common_enforce_swadia_civilians with new_swadia_civs_for_k5 + common_punk_mounts_and_special_gear_fx
    punk_fx_trigger = """

common_punk_mounts_and_special_gear_fx = (
  0.38, 0, 0, [],
  [
    (try_for_agents, ":agent_no"),
      (agent_is_alive, ":agent_no"),
      (try_begin),
        (neg|agent_is_human, ":agent_no"),
        (agent_get_item_id, ":horse_item", ":agent_no"),
        (gt, ":horse_item", 0),
        (agent_get_speed, pos2, ":agent_no"),
        (position_get_y, ":spd_y", pos2),
        (try_begin),
          # K2-1 Half-Diesel Tractor-Wheel Skeletal Steed: Mud clods + wheel sparks + black diesel exhaust + tractor roar
          (eq, ":horse_item", "itm_k2_vaeg_metz_diesel_bike_steed"),
          (agent_get_position, pos1, ":agent_no"),
          (copy_position, pos3, pos1),
          (position_move_y, pos3, -64),
          (position_move_z, pos3, 162),
          (particle_system_burst, "psys_k2_diesel_black_exhaust", pos3, 6),
          (gt, ":spd_y", 75),
          (particle_system_burst, "psys_k2_diesel_black_exhaust", pos3, 16),
          (copy_position, pos4, pos1),
          (position_move_y, pos4, -68),
          (position_move_x, pos4, -44),
          (position_move_z, pos4, 18),
          (particle_system_burst, "psys_k2_diesel_mud_clods", pos4, 12),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos4, 10),
          (position_move_x, pos4, 88),
          (particle_system_burst, "psys_k2_diesel_mud_clods", pos4, 12),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos4, 10),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 38),
          (agent_play_sound, ":agent_no", "snd_punk_diesel_roar"),
        (else_try),
          # K3-1 / K3-2 Clockwork Hydraulic Skeleton Steeds & Steam Spider: Gear sparks + boiler exhaust + gear-grinding audio
          (this_or_next|eq, ":horse_item", "itm_k3_clockwork_skel_steed_t3"),
          (this_or_next|eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
          (eq, ":horse_item", "itm_k3_bw_war_mech_spider"),
          (gt, ":spd_y", 75),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_y, pos1, -38),
          (position_move_z, pos1, 92),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos1, 9),
          (try_begin),
            (this_or_next|eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
            (eq, ":horse_item", "itm_k3_bw_war_mech_spider"),
            (position_move_y, pos1, -26),
            (position_move_z, pos1, 65),
            (particle_system_burst, "psys_inq_steam_exhaust", pos1, 8),
          (try_end),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 38),
          (agent_play_sound, ":agent_no", "snd_punk_clockwork_grind"),
        (else_try),
          # K1-1 / K1-2 Saint-Silver Steam Crusader Warhorses: High-pressure white steam plumes + steam locomotive roar
          (this_or_next|eq, ":horse_item", "itm_k1_inq_steam_courser_t4"),
          (eq, ":horse_item", "itm_k1_inq_solomon_steam_destrier_t5"),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_y, pos1, -62),
          (position_move_z, pos1, 148),
          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 4),
          (gt, ":spd_y", 80),
          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 16),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 38),
          (agent_play_sound, ":agent_no", "snd_punk_steam_locomotive"),
        (try_end),
      (else_try),
        # Human Special Gear Auras: Brass Censer calming incense & Swadian Sharpshooter white starlight sparkles
        (agent_get_wielded_item, ":wielded", ":agent_no", 0),
        (agent_get_troop_id, ":troop_no", ":agent_no"),
        (try_begin),
          (eq, ":wielded", "itm_k1_inq_brass_censer_flail"),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_z, pos1, 115),
          (particle_system_burst, "psys_inq_censer_incense", pos1, 5),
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
  ])"""

    text = re.sub(
        r"common_enforce_swadia_civilians = \(\n  ti_on_agent_spawn.*?\n  \]\)(\n\ncommon_punk_mounts_and_special_gear_fx = \(\n  0\.38.*?\n  \]\))?",
        new_swadia_civs_for_k5 + punk_fx_trigger,
        text,
        count=1,
        flags=re.S,
    )

    # Ensure common_enforce_swadia_civilians is attached wherever common_enforce_rhodok_civilians is attached
    text = re.sub(
        r"([ \t]*common_enforce_rhodok_civilians,\n)(?![ \t]*common_enforce_swadia_civilians,)",
        r"\1      common_enforce_swadia_civilians,\n",
        text,
    )

    # Attach common_punk_mounts_and_special_gear_fx wherever common_enforce_rhodok_kits is attached
    text = re.sub(
        r"([ \t]*common_enforce_rhodok_kits,\n)(?![ \t]*common_punk_mounts_and_special_gear_fx,)",
        r"\1      common_punk_mounts_and_special_gear_fx,\n",
        text,
    )

    with open(mt_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("[6/7] Updated runtime kit/civilian triggers & added common_punk_mounts_and_special_gear_fx in module_mission_templates.py.")


# ==============================================================================
# 7. UPDATE CHINESE LOCALIZATION IN languages/cns/troops.csv & item_kinds.csv
# ==============================================================================
def update_cns_localization():
    troop_cns_updates = {
        # K1 Swadia = 19th-Century Theocratic Inquisition Crusaders
        "trp_swadian_recruit": ("清 教 徒 硝 石 矿 苦 修 民 兵", "清 教 徒 硝 石 矿 苦 修 民 兵"),
        "trp_swadian_militia": ("塞 勒 姆 长 戟 守 夜 人", "塞 勒 姆 长 戟 守 夜 人"),
        "trp_swadian_footman": ("黑 森 修 道 院 惩 戒 戟 兵", "黑 森 修 道 院 惩 戒 戟 兵"),
        "trp_swadian_infantry": ("硝 石 圣 殿 蒸 汽 链 锯 重 甲 卫 士", "硝 石 圣 殿 蒸 汽 链 锯 重 甲 卫 士"),
        "trp_swadian_sergeant": ("所 罗 门 圣 火 净 化 审 判 官", "所 罗 门 圣 火 净 化 审 判 官"),
        "trp_swadian_skirmisher": ("审 判 庭 岩 盐 重 弩 手", "审 判 庭 岩 盐 重 弩 手"),
        "trp_swadian_crossbowman": ("塞 勒 姆 圣 银 猎 魔 火 枪 手", "塞 勒 姆 圣 银 猎 魔 火 枪 手"),
        "trp_swadian_sharpshooter": ("所 罗 门 星 芒 大 审 判 长 神 射 手", "所 罗 门 星 芒 大 审 判 长 神 射 手"),
        "trp_swadian_man_at_arms": ("圣 银 十 字 半 蒸 汽 重 骑 兵", "圣 银 十 字 半 蒸 汽 重 骑 兵"),
        "trp_swadian_knight": ("所 罗 门 蒸 汽 锅 炉 圣 银 十 字 骑 士", "所 罗 门 蒸 汽 锅 炉 圣 银 十 字 骑 士"),
        "trp_swadian_deserter": ("背 教 审 判 庭 逃 兵", "背 教 审 判 庭 逃 兵"),
        "trp_swadian_prison_guard": ("塞 勒 姆 深 坑 钟 摆 典 狱 官", "塞 勒 姆 深 坑 钟 摆 典 狱 官"),
        "trp_swadian_castle_guard": ("至 高 圣 殿 审 判 禁 卫", "至 高 圣 殿 审 判 禁 卫"),
        # K5 Rhodok = Arkham-Baltimore Gaslight Collegium (100% On-Foot)
        "trp_rhodok_tribesman": ("阿 卡 姆 煤 气 灯 街 区 协 警", "阿 卡 姆 煤 气 灯 街 区 协 警"),
        "trp_rhodok_spearman": ("阿 卡 姆 煤 气 灯 提 灯 巡 警", "阿 卡 姆 煤 气 灯 提 灯 巡 警"),
        "trp_rhodok_trained_spearman": ("塔 尔 疯 人 院 异 常 收 容 警 卫", "塔 尔 疯 人 院 异 常 收 容 警 卫"),
        "trp_rhodok_veteran_spearman": ("密 斯 卡 托 尼 克 声 波 战 地 学 者", "密 斯 卡 托 尼 克 声 波 战 地 学 者"),
        "trp_rhodok_sergeant": ("特 别 科 伽 伐 尼 电 弧 总 督 察", "特 别 科 伽 伐 尼 电 弧 总 督 察"),
        "trp_rhodok_crossbowman": ("巴 尔 的 摩 平 克 顿 异 常 侦 探", "巴 尔 的 摩 平 克 顿 异 常 侦 探"),
        "trp_rhodok_trained_crossbowman": ("煤 气 灯 学 院 特 种 弹 调 查 员", "煤 气 灯 学 院 特 种 弹 调 查 员"),
        "trp_rhodok_veteran_crossbowman": ("密 斯 卡 托 尼 克 伽 伐 尼 电 弧 射 手", "密 斯 卡 托 尼 克 伽 伐 尼 电 弧 射 手"),
        "trp_rhodok_sharpshooter": ("蔚 蓝 特 斯 拉 电 弧 实 验 枪 兵", "蔚 蓝 特 斯 拉 电 弧 实 验 枪 兵"),
        "trp_rhodok_deserter": ("平 克 顿 叛 逃 调 查 员", "平 克 顿 叛 逃 调 查 员"),
        "trp_rhodok_prison_guard": ("塔 尔 疯 人 院 重 症 收 容 狱 警", "塔 尔 疯 人 院 重 症 收 容 狱 警"),
        "trp_rhodok_castle_guard": ("密 斯 卡 托 尼 克 特 别 科 警 卫", "密 斯 卡 托 尼 克 特 别 科 警 卫"),
        # K3 Weird West De-Indianized + Sharps Marksman + Ghost-Town Marshal + Clockwork Skeleton Cavalry
        "trp_khergit_horseman": ("古 墓 发 条 液 压 骷 髅 骑 兵", "古 墓 发 条 液 压 骷 髅 骑 兵"),
        "trp_khergit_lancer": ("墓 碑 镇 蒸 汽 锅 炉 骷 髅 铁 骑", "墓 碑 镇 蒸 汽 锅 炉 骷 髅 铁 骑"),
        "trp_khergit_horse_archer": ("沙 普 斯 猎 牛 重 狙 手", "沙 普 斯 猎 牛 重 狙 手"),
        "trp_khergit_veteran_horse_archer": ("幽 灵 镇 警 长", "幽 灵 镇 警 长"),
        # K2 Vaegir Half-Diesel Tractor-Wheel Skeletal Cavalry
        "trp_vaegir_knight": ("梅 岑 格 斯 坦 半 柴 油 刺 轮 铁 骑", "梅 岑 格 斯 坦 半 柴 油 刺 轮 铁 骑"),
        # 10 Calradian Bandits (1889 Industrial-Gothic Overhaul)
        "trp_looter": ("煤 气 灯 贫 民 窟 拾 荒 暴 徒", "煤 气 灯 贫 民 窟 拾 荒 暴 徒"),
        "trp_bandit": ("煤 气 灯 下 水 道 匪 徒", "煤 气 灯 下 水 道 匪 徒"),
        "trp_brigand": ("铁 道 劫 车 悍 匪", "铁 道 劫 车 悍 匪"),
        "trp_forest_bandit": ("黑 森 异 端 逃 亡 者", "黑 森 异 端 逃 亡 者"),
        "trp_mountain_bandit": ("塔 尔 疯 人 院 暴 走 囚 徒", "塔 尔 疯 人 院 暴 走 囚 徒"),
        "trp_sea_raider": ("印 斯 茅 斯 深 潜 劫 掠 者", "印 斯 茅 斯 深 潜 劫 掠 者"),
        "trp_steppe_bandit": ("荒 原 火 车 劫 匪", "荒 原 火 车 劫 匪"),
        "trp_taiga_bandit": ("西 伯 利 亚 白 军 逃 兵 溃 匪", "西 伯 利 亚 白 军 逃 兵 溃 匪"),
        "trp_desert_bandit": ("古 墓 盗 尸 马 匪", "古 墓 盗 尸 马 匪"),
        "trp_black_khergit_horseman": ("发 条 蜘 蛛 装 甲 匪 帮", "发 条 蜘 蛛 装 甲 匪 帮"),
    }

    troops_csv = os.path.join(CNS_DIR, "troops.csv")
    if os.path.exists(troops_csv):
        lines = open(troops_csv, "r", encoding="utf-8", errors="ignore").readlines()
        seen = set()
        new_lines = []
        for line in lines:
            if "|" in line:
                k, _ = line.split("|", 1)
                if k in troop_cns_updates:
                    new_lines.append(f"{k}|{troop_cns_updates[k][0]}\n")
                    seen.add(k)
                    continue
                if k.endswith("_pl") and k[:-3] in troop_cns_updates:
                    base_k = k[:-3]
                    new_lines.append(f"{k}|{troop_cns_updates[base_k][1]}\n")
                    seen.add(k)
                    continue
            new_lines.append(line)
        for k, (sg, pl) in troop_cns_updates.items():
            if k not in seen:
                new_lines.append(f"{k}|{sg}\n")
            if f"{k}_pl" not in seen:
                new_lines.append(f"{k}_pl|{pl}\n")
        with open(troops_csv, "w", encoding="utf-8") as f:
            f.writelines(new_lines)

    item_cns_updates = {
        "itm_k1_inq_steam_courser_t4": "圣 银 十 字 半 蒸 汽 重 装 战 马",
        "itm_k1_inq_solomon_steam_destrier_t5": "所 罗 门 双 烟 囱 蒸 汽 锅 炉 重 铠 战 马",
        "itm_k1_inq_steam_chainsaw_halberd": "审 判 庭 蒸 汽 动 力 链 锯 长 戟",
        "itm_k1_inq_holy_phosphorus_flamer": "祝 圣 白 磷 炼 金 圣 火 喷 射 器",
        "itm_k1_inq_holy_phosphorus_ammo": "祝 圣 白 磷 凝 固 汽 油 储 罐",
        "itm_k1_inq_brass_censer_flail": "镇 魂 致 幻 熏 香 黄 铜 香 炉 枷",
        "itm_k1_inq_scripture_tome_shield": "铁 扣 圣 银 审 判 圣 典 盾",
        "itm_k5_arkham_cane_sword_sheathed": "阿 卡 姆 绅 士 防 身 手 杖 剑 （钝 击 手 杖 态 / 按 X 拔 剑）",
        "itm_k5_arkham_cane_sword_drawn": "阿 卡 姆 绅 士 防 身 手 杖 剑 （出 鞘 细 剑 穿 刺 态）",
        "itm_k5_arkham_clockwork_music_box": "密 斯 卡 托 尼 克 高 频 声 波 发 条 八 音 盒",
        "itm_k5_arkham_sonic_wave_ammo": "高 频 共 振 声 波 音 筒",
        "itm_k5_arkham_blue_tesla_rifle": "密 斯 卡 托 尼 克 蔚 蓝 电 弧 特 斯 拉 步 枪",
        "itm_k5_arkham_galvanic_scholar_coat": "密 斯 卡 托 尼 克 伽 伐 尼 莱 顿 瓶 背 包 战 地 大 衣",
        "itm_k5_arkham_silver_halide_goggles": "阿 卡 姆 卤 化 银 显 影 防 护 目 镜",
        "itm_k3_clockwork_skel_steed_t3": "怪 奇 西 部 四 肢 外 露 液 压 铁 骨 机 械 马",
        "itm_k3_chronomancer_mech_steed_t4": "墓 碑 镇 蒸 汽 锅 炉 外 露 液 压 骷 髅 战 马",
        "itm_k3_bw_war_mech_spider": "铁 丝 网 八 足 蒸 汽 发 条 机 械 战 蛛",
        "itm_k3_sharps_buffalo_sniper": "沙 普 斯 .50-90 光 学 瞄 准 猎 牛 重 狙 步 枪",
        "itm_k2_vaeg_metz_diesel_bike_steed": "梅 岑 格 斯 坦 半 柴 油 拖 拉 机 刺 轮 铁 骨 战 马",
        "itm_k2_vaeg_diesel_generator_armor": "喀 尔 巴 阡 双 缸 柴 油 机 背 负 重 装 大 衣",
    }

    items_csv = os.path.join(CNS_DIR, "item_kinds.csv")
    if os.path.exists(items_csv):
        lines = open(items_csv, "r", encoding="utf-8", errors="ignore").readlines()
        seen = set()
        new_lines = []
        for line in lines:
            if "|" in line:
                k, _ = line.split("|", 1)
                if k in item_cns_updates:
                    new_lines.append(f"{k}|{item_cns_updates[k]}\n")
                    seen.add(k)
                    continue
                if k.endswith("_pl") and k[:-3] in item_cns_updates:
                    base_k = k[:-3]
                    new_lines.append(f"{k}|{item_cns_updates[base_k]}\n")
                    seen.add(k)
                    continue
            new_lines.append(line)
        for k, nm in item_cns_updates.items():
            if k not in seen:
                new_lines.append(f"{k}|{nm}\n")
            if f"{k}_pl" not in seen:
                new_lines.append(f"{k}_pl|{nm}\n")
        with open(items_csv, "w", encoding="utf-8") as f:
            f.writelines(new_lines)

    print("[7/7] Updated Chinese localization in languages/cns/troops.csv & item_kinds.csv.")


def main():
    update_module_ini()
    synthesize_step2_sounds()
    recolor_tesla_dds_and_particles()
    build_step2_punk_items()
    update_all_troop_and_npc_specs()
    update_mission_templates()
    update_cns_localization()
    print("=== STEP 2 TOTAL OVERHAUL INTEGRATION SCRIPT COMPLETED ===")


if __name__ == "__main__":
    main()
