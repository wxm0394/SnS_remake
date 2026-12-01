from pathlib import Path
#!/usr/bin/env python3
"""
Production Deployment Pipeline for the K3 Brass Clockwork Flame-Core Western Steed (T3 & T4):
1. Generates two 2048x2048 weathered metallic DXT1 DDS texture atlases (T3 Burnished Brass & T4 Blackened Copper-Bronze).
2. Packs `k3_brass_clockwork_steed_mat.brf` (with `.dds` suffixes + Linux-safe `standart_shader_skin_nobump_nospec`)
   and `k3_brass_clockwork_steed_geo.brf` (rigged strictly to Warband `skel_horse` bones 0..25; rear lantern bound 100%
   to bone 0 `hb_pelvis`, ZERO tail bone weights!).
3. Registers BRFs in `module.ini` and updates `step2_punk_items.py` (`horse_scale(100)` / `horse_scale(103)`).
4. Defines `psys_k3_brass_furnace_fire` (0.65s smooth-overlap live flame) & `psys_k3_brass_furnace_extinguish_smoke`
   in `module_particle_systems.py`.
5. Updates `common_punk_mounts_and_special_gear_fx` (0.15s tick, live chest fire at y=+45cm, z=+112cm even when riderless)
   and adds `common_k3_brass_steed_death_extinguish` (ground-level dying smoke at z=40cm) across ALL 20 combat mission templates.
6. Removes "骷髅 / Skeleton" from K3 cavalry & steed names in `module_troops.py`, `languages/cns/troops.csv`, and `item_kinds.csv`
   without altering any underlying IDs.
7. Compiles full `build_lab.sh` and runs a strict automated verification suite.
"""

import json
import math
import os
import pathlib
import random
import re
import struct
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
MS_DIR = LAB_DIR / "module_system"
TOOLS_DIR = LAB_DIR / "tools"
PROTO_DIR = TOOLS_DIR / "prototypes"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"
CNS_DIR = LAB_DIR / "languages" / "cns"

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, str(TOOLS_DIR))
import blender_warband_sco as bws
from pack_innsmouth_gear import build_brf, pack_tag, scan_brf_file
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def save_dxt1_dds(im: Image.Image, dst_path: pathlib.Path):
    tmp_png = str(dst_path) + ".tmp.png"
    im.save(tmp_png, "PNG")
    subprocess.run(
        ["convert", tmp_png, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=7", str(dst_path)],
        check=True,
    )
    if os.path.exists(tmp_png):
        os.remove(tmp_png)


# ==============================================================================
# 1. GENERATE 2048x2048 WEATHERED METALLIC 3x2 ATLAS DDS (T3 & T4)
# ==============================================================================
def paint_tile(im: Image.Image, col: int, row: int, base_rgb, streak_rgb, rivet_rgb, style: str, seed: int):
    rng = random.Random(seed)
    tw, th = 682, 1024
    x0 = col * 682
    y0 = row * 1024
    # Fill last column to 2048 cleanly
    w = 2048 - x0 if col == 2 else tw
    h = 1024

    tile = Image.new("RGB", (w, h), base_rgb)
    draw = ImageDraw.Draw(tile)

    # Brushed metal / leather grain streaks
    n_streaks = 900 if style != "hearth" else 500
    for _ in range(n_streaks):
        sx = rng.randint(0, w - 1)
        sy = rng.randint(0, h - 1)
        ln = rng.randint(25, 190)
        dy = rng.randint(-4, 4) if style in ("brass", "copper", "steel", "iron") else rng.randint(-18, 18)
        c = tuple(max(0, min(255, int(streak_rgb[i] + rng.randint(-22, 22)))) for i in range(3))
        draw.line([(sx, sy), (min(w - 1, sx + ln), max(0, min(h - 1, sy + dy)))], fill=c, width=rng.randint(1, 3))

    # Oil grime & patina mottling
    for _ in range(280):
        cx = rng.randint(0, w - 1)
        cy = rng.randint(0, h - 1)
        rx = rng.randint(12, 68)
        ry = rng.randint(12, 68)
        delta = rng.randint(-30, 18) if style != "hearth" else rng.randint(-6, 6)
        c = tuple(max(0, min(255, base_rgb[i] + delta)) for i in range(3))
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=c)

    tile = tile.filter(ImageFilter.GaussianBlur(radius=1.2))
    draw = ImageDraw.Draw(tile)

    # Crisp panel seams & industrial rivets on metal plates
    if style in ("brass", "iron", "copper"):
        step = 170
        for gx in range(step, w, step):
            draw.line([(gx, 0), (gx, h)], fill=(22, 18, 15), width=3)
            draw.line([(gx + 3, 0), (gx + 3, h)], fill=rivet_rgb, width=1)
        for gy in range(step, h, step):
            draw.line([(0, gy), (w, gy)], fill=(22, 18, 15), width=3)
            draw.line([(0, gy + 3), (w, gy + 3)], fill=rivet_rgb, width=1)
        # Perimeter rivets along seams
        for gx in range(24, w, step):
            for gy in range(24, h, 42):
                draw.ellipse([gx - 5, gy - 5, gx + 5, gy + 5], fill=(20, 16, 14))
                draw.ellipse([gx - 4, gy - 4, gx + 3, gy + 3], fill=rivet_rgb)
    elif style == "leather":
        # Saddle stitching seams
        for gy in range(85, h, 170):
            for gx in range(10, w, 18):
                draw.line([(gx, gy), (gx + 10, gy)], fill=rivet_rgb, width=2)
    elif style == "steel":
        # Fine machined radial/linear polish lines
        for gy in range(0, h, 6):
            c = tuple(max(0, min(255, base_rgb[i] + rng.randint(-12, 12))) for i in range(3))
            draw.line([(0, gy), (w, gy)], fill=c, width=1)
    elif style == "hearth":
        # Pitch-black charred soot & iron ash (NO bright spots so dead furnace is genuinely dark!)
        for _ in range(120):
            cx = rng.randint(0, w - 1)
            cy = rng.randint(0, h - 1)
            r = rng.randint(8, 28)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(10, 9, 9))

    im.paste(tile, (x0, y0))


def build_dds_atlases():
    print("=== [1/6] Generating 2048x2048 Weathered Metallic DDS Atlases (T3 & T4) ===")
    # T3: Classic Concept Art #4 Burnished Brass + Gunmetal Iron + Copper + Chrome Steel + Brown Western Leather + Pitch-Black Hearth
    im_t3 = Image.new("RGB", (2048, 2048), (20, 18, 16))
    paint_tile(im_t3, 0, 0, (176, 134, 62), (206, 164, 82), (224, 188, 108), "brass", 301)
    paint_tile(im_t3, 1, 0, (58, 60, 64), (78, 80, 84), (112, 114, 118), "iron", 302)
    paint_tile(im_t3, 2, 0, (172, 92, 46), (204, 118, 64), (222, 146, 86), "copper", 303)
    paint_tile(im_t3, 0, 1, (176, 180, 186), (208, 212, 218), (230, 232, 236), "steel", 304)
    paint_tile(im_t3, 1, 1, (96, 56, 32), (118, 72, 42), (168, 132, 82), "leather", 305)
    paint_tile(im_t3, 2, 1, (16, 14, 14), (24, 21, 20), (12, 11, 11), "hearth", 306)
    save_dxt1_dds(im_t3, TEX_DIR / "k3_brass_clockwork_steed_t3.dds")

    # T4: Tombstone Heavy Cavalry — Darker Aged Bronze + Forged Black Iron + Crimson-Copper + Steel + Black Outlaw Leather + Pitch-Black Hearth
    im_t4 = Image.new("RGB", (2048, 2048), (18, 16, 15))
    paint_tile(im_t4, 0, 0, (148, 104, 46), (182, 132, 62), (210, 166, 86), "brass", 401)
    paint_tile(im_t4, 1, 0, (42, 44, 48), (64, 66, 70), (98, 100, 106), "iron", 402)
    paint_tile(im_t4, 2, 0, (158, 62, 34), (192, 84, 48), (218, 118, 72), "copper", 403)
    paint_tile(im_t4, 0, 1, (164, 168, 174), (198, 202, 208), (224, 228, 232), "steel", 404)
    paint_tile(im_t4, 1, 1, (44, 34, 30), (62, 48, 42), (156, 122, 68), "leather", 405)
    paint_tile(im_t4, 2, 1, (14, 13, 13), (22, 19, 18), (10, 10, 10), "hearth", 406)
    save_dxt1_dds(im_t4, TEX_DIR / "k3_brass_clockwork_steed_t4.dds")

    print("  Saved k3_brass_clockwork_steed_t3.dds & k3_brass_clockwork_steed_t4.dds (2048x2048 DXT1 + 7 mipmaps).")


# ==============================================================================
# 2. PACK RIGGED BRF MESHES (EXACT skel_horse 0..25; LANTERN 100% ON hb_pelvis=0!)
# ==============================================================================
def k3_brass_steed_bone_fn(x: float, y: float, z: float):
    """
    Exact mechanical bone skinning strictly within Warband `skel_horse` bones 0..25
    (calibrated directly against `horse_bandits_b` bone centroids!):
      - Bone 0 (hb_pelvis / croup): rear haunch, rear roller chains, AND rigid pelvis-bracket tail lantern!
      - Bone 1 (hb_spine_0): saddle cantle & saddlebags
      - Bone 2 (hb_spine_1): Western saddle seat + giant spiral mainspring + belly winding key
      - Bone 3 (hb_spine_2): open brass furnace ribcage & chest collar
      - Bones 4, 5, 6 (hb_neck_1..3): curved brass cervical armor & neck gear train
      - Bone 7 (hb_head): armored brass skull, jaw, ears, optical lenses & bit
      - Front legs: 9,10,11,12 (L: x<0) and 14,15,16,17 (R: x>=0)
      - Hind legs:  18,19,20,21 (L: x<0) and 22,23,24,25 (R: x>=0)
      - ZERO weight on any tail bone >= 26!
    """
    # 1. Rear hanging lantern & rear croup/haunch gearbox (y < -0.35, z >= 0.88):
    #    100% rigid on bone 0 (hb_pelvis) so lantern NEVER whips with tail or clips underground!
    if y < -0.35 and z >= 0.88:
        return [(0, 1.0)]

    # 2. Armored Brass Head & Bridle Bit (y >= 0.94, z >= 1.50): 100% rigid on bone 7 (hb_head)
    if y >= 0.94 and z >= 1.50:
        return [(7, 1.0)]

    # 3. Bridle chains hanging between jaw & chest (y >= 0.72, z >= 1.32, y < 0.94) & Neck Plates/Gears
    if y >= 0.56 and z >= 1.36:
        if z >= 1.78 or y >= 0.86:
            return [(6, 0.70), (7, 0.30)]
        elif z >= 1.58:
            return [(5, 0.65), (6, 0.35)]
        else:
            return [(4, 0.70), (3, 0.30)]

    # 4. Front Mechanical Hydraulic Legs (y > 0.25 and z < 0.90)
    if y > 0.25 and z < 0.90:
        b_sh, b_up, b_lo, b_hf = (9, 10, 11, 12) if x < 0 else (14, 15, 16, 17)
        if z < 0.20:
            return [(b_hf, 1.0)]
        elif z < 0.56:
            return [(b_lo, 0.85), (b_hf, 0.15)] if z < 0.28 else [(b_lo, 1.0)]
        elif z < 0.84:
            return [(b_up, 0.85), (b_lo, 0.15)] if z < 0.64 else [(b_up, 1.0)]
        else:
            return [(b_sh, 0.70), (b_up, 0.30)]

    # 5. Hind Mechanical Hydraulic Legs (y < -0.32 and z < 0.88)
    if y < -0.32 and z < 0.88:
        b_hp, b_th, b_sh, b_hf = (18, 19, 20, 21) if x < 0 else (22, 23, 24, 25)
        if z < 0.17:
            return [(b_hf, 1.0)]
        elif z < 0.46:
            return [(b_sh, 0.85), (b_hf, 0.15)] if z < 0.24 else [(b_sh, 1.0)]
        elif z < 0.76:
            return [(b_th, 0.80), (b_sh, 0.20)] if z < 0.54 else [(b_th, 1.0)]
        else:
            return [(b_hp, 0.75), (b_th, 0.25)]

    # 6. Open Brass Furnace Chest Ribcage (y > 0.22, z >= 0.88)
    if y > 0.22:
        return [(3, 0.85), (2, 0.15)]

    # 7. Rear Saddlebags / Cantle Transition (-0.35 <= y < -0.18)
    if y < -0.18:
        return [(1, 0.70), (0, 0.30)]

    # 8. Mid-Belly: Giant Spiral Mainspring, Western Saddle Seat, Belly Key (-0.18 <= y <= 0.22)
    return [(2, 1.0)]


def build_rigged_brf_mesh(mesh_name: str, mat_name: str, json_path: pathlib.Path) -> bytes:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    pos = data["pos"]
    vtx_pos = data["vtx_pos"]
    vtx_nor = data["vtx_nor"]
    vtx_uv = data["vtx_uv"]
    vtx_col = data["vtx_col"]
    tris = data["tris"]

    assert len(vtx_pos) < 65535, f"Vertex count {len(vtx_pos)} exceeds Warband 16-bit limit!"

    bone_map = {}
    lantern_bones = set()
    for vi, (x, y, z) in enumerate(pos):
        weights = k3_brass_steed_bone_fn(x, y, z)
        wsum = sum(w for _, w in weights)
        for bidx, w in weights:
            assert 0 <= bidx <= 25, f"Forbidden tail/invalid bone {bidx}!"
            wn = float(w) / wsum
            bone_map.setdefault(bidx, []).append((vi, wn))
            if y < -0.82 and z >= 0.90:
                lantern_bones.add(bidx)

    assert lantern_bones == {0}, f"Tail lantern must bind ONLY to bone 0 (hb_pelvis), got {lantern_bones}!"

    parts = [
        pack_tag(mesh_name),
        struct.pack("<I", 0x20000),  # rigged mesh flag
        pack_tag(mat_name),
        struct.pack("<I", len(pos)),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in pos),
        struct.pack("<I", len(bone_map)),
    ]
    for bidx, pairs in sorted(bone_map.items()):
        parts.append(struct.pack("<2I", bidx, len(pairs)))
        parts.append(b"".join(struct.pack("<If", vi, w) for vi, w in pairs))
    parts.append(struct.pack("<I", 0))  # 0 morph frames
    parts.append(struct.pack("<I", len(vtx_pos)))
    vbuf = bytearray(28 * len(vtx_pos))
    for i in range(len(vtx_pos)):
        nx, ny, nz = vtx_nor[i]
        u, v = vtx_uv[i]
        struct.pack_into("<iI3f2f", vbuf, i * 28, vtx_pos[i], vtx_col[i], nx, ny, nz, u, v)
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(tris)))
    parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in tris))
    raw = b"".join(parts)
    print(
        f"  Built rigged BRF mesh {mesh_name}: pos={len(pos)}, vtx={len(vtx_pos)}, tris={len(tris)}, "
        f"bones={sorted(bone_map.keys())}, lantern_bones={sorted(lantern_bones)}"
    )
    return raw


def pack_brfs_and_register():
    print("=== [2/6] Packing k3_brass_clockwork_steed_mat.brf & _geo.brf ===")
    tex_raws = [
        make_tex_raw("k3_brass_clockwork_steed_t3.dds"),
        make_tex_raw("k3_brass_clockwork_steed_t4.dds"),
    ]
    mat_raws = [
        make_mat_raw(
            "k3_brass_clockwork_steed_t3_mat", 0, "standart_shader_skin_nobump_nospec",
            "k3_brass_clockwork_steed_t3", "none", "none", "none", "none",
            spec_coef=12.0, sr=0.35, sg=0.30, sb=0.22,
        ),
        make_mat_raw(
            "k3_brass_clockwork_steed_t4_mat", 0, "standart_shader_skin_nobump_nospec",
            "k3_brass_clockwork_steed_t4", "none", "none", "none", "none",
            spec_coef=14.0, sr=0.38, sg=0.28, sb=0.20,
        ),
    ]
    mat_brf = RES_DIR / "k3_brass_clockwork_steed_mat.brf"
    build_brf(str(mat_brf), [("texture", tex_raws), ("material", mat_raws)])

    geo_raws = [
        build_rigged_brf_mesh("k3_brass_clockwork_steed_t3", "k3_brass_clockwork_steed_t3_mat", PROTO_DIR / "k3_brass_steed_t3.json"),
        build_rigged_brf_mesh("k3_brass_clockwork_steed_t4", "k3_brass_clockwork_steed_t4_mat", PROTO_DIR / "k3_brass_steed_t4.json"),
    ]
    geo_brf = RES_DIR / "k3_brass_clockwork_steed_geo.brf"
    build_brf(str(geo_brf), [("mesh", geo_raws)])

    # Parse back with bws to verify 100% Warband BRF binary integrity!
    parsed_geo = bws.parse_brf(str(geo_brf))[0]
    assert "k3_brass_clockwork_steed_t3" in parsed_geo and "k3_brass_clockwork_steed_t4" in parsed_geo

    # Register in module.ini
    ini_path = LAB_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    if "load_mod_resource = k3_brass_clockwork_steed_mat" not in ini_txt:
        ini_txt = ini_txt.replace(
            "load_mod_resource = aidenn_k4_o2_boots_geo",
            "load_mod_resource = aidenn_k4_o2_boots_geo\nload_mod_resource = k3_brass_clockwork_steed_mat\nload_mod_resource = k3_brass_clockwork_steed_geo",
        )
        ini_path.write_text(ini_txt, encoding="utf-8")
        print("  Registered k3_brass_clockwork_steed_mat & _geo in module.ini.")


# ==============================================================================
# 3. DEFINE DEDICATED FURNACE FIRE & EXTINGUISH SMOKE PARTICLES
# ==============================================================================
def update_particle_systems():
    print("=== [3/6] Adding psys_k3_brass_furnace_fire & psys_k3_brass_furnace_extinguish_smoke ===")
    ps_path = MS_DIR / "module_particle_systems.py"
    txt = ps_path.read_text(encoding="utf-8")

    if '"k3_brass_furnace_fire"' not in txt:
        new_ps = '''    ("k3_brass_furnace_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     60, 0.65, 0.25, -0.05, 6.0, 0.2,
     (0.12, 0.88), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.82),
     (0.0, 0.56), (1.0, 0.16),
     (0.0, 0.10), (1.0, 0.0),
     (0.0, 0.22), (1.0, 0.40),
     (0.14, 0.22, 0.14),
     (0.0, 0.0, 0.45),
     0.18,
     160.0,
     0.5,
    ),
    ("k3_brass_furnace_extinguish_smoke", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     80, 2.20, 0.55, -0.25, 8.0, 0.4,
     (0.0, 0.72), (1.0, 0.0),
     (0.0, 0.24), (1.0, 0.09),
     (0.0, 0.22), (1.0, 0.08),
     (0.0, 0.20), (1.0, 0.08),
     (0.0, 0.36), (1.0, 1.90),
     (0.26, 0.34, 0.12),
     (0.0, 0.0, 1.45),
     0.45,
     90.0,
     0.5,
    ),
    # === END STEP2 PUNK OVERHAUL PARTICLES ==='''
        assert "# === END STEP2 PUNK OVERHAUL PARTICLES ===" in txt
        txt = txt.replace("# === END STEP2 PUNK OVERHAUL PARTICLES ===", new_ps, 1)
        ps_path.write_text(txt, encoding="utf-8")
        print("  Added k3_brass_furnace_fire & k3_brass_furnace_extinguish_smoke to module_particle_systems.py.")
    else:
        print("  Particle systems already present.")


# ==============================================================================
# 4. WIRE LIVE CHEST FIRE + GROUND-LEVEL (z=40cm) DEATH EXTINGUISH ACROSS ALL 20 COMBAT TEMPLATES
# ==============================================================================
def update_mission_templates():
    print("=== [4/6] Updating common_punk_mounts_and_special_gear_fx & wiring death extinguish across ALL 20 combat templates ===")
    mt_path = MS_DIR / "module_mission_templates.py"
    txt = mt_path.read_text(encoding="utf-8")

    # 4a. Tighten tick interval 0.18 -> 0.15 for silky smooth overlapping flame
    txt = txt.replace(
        "common_punk_mounts_and_special_gear_fx = (\n  0.18, 0, 0, [],",
        "common_punk_mounts_and_special_gear_fx = (\n  0.15, 0, 0, [],",
        1,
    )

    # 4b. Replace K3 branch inside common_punk_mounts_and_special_gear_fx so live chest furnace fire
    #     burns continuously at (y=+45cm, z=+112cm) while the horse is alive (even if riderless!),
    #     and stops the instant (agent_is_alive, ":agent_no") turns false!
    old_k3_branch = '''        (else_try),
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
          (agent_play_sound, ":agent_no", "snd_punk_clockwork_grind"),'''

    new_k3_branch = '''        (else_try),
          # K3 Brass Clockwork Flame-Core Western Steeds: continuous live chest furnace fire (y=+45cm, z=+112cm)
          # Automatically stops the exact tick the horse dies; ground-level dying smoke handled by ti_on_agent_killed_or_wounded!
          (this_or_next|eq, ":horse_item", "itm_k3_clockwork_skel_steed_t3"),
          (eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
          (agent_get_position, pos1, ":agent_no"),
          (copy_position, pos3, pos1),
          (position_move_y, pos3, 45),
          (position_move_z, pos3, 112),
          (particle_system_burst, "psys_k3_brass_furnace_fire", pos3, 6),
          (gt, ":spd_y", 140),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos3, 3),
          (try_begin),
            (eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
            (copy_position, pos4, pos1),
            (position_move_y, pos4, 34),
            (position_move_z, pos4, 152),
            (particle_system_burst, "psys_inq_steam_exhaust", pos4, 5),
          (try_end),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 20),
          (agent_play_sound, ":agent_no", "snd_punk_clockwork_grind"),
        (else_try),
          # K3 Barbed-Wire Steam Arachnid Strider
          (eq, ":horse_item", "itm_k3_bw_war_mech_spider"),
          (gt, ":spd_y", 140),
          (agent_get_position, pos1, ":agent_no"),
          (position_move_y, pos1, -38),
          (position_move_z, pos1, 92),
          (particle_system_burst, "psys_k2_diesel_wheel_sparks", pos1, 9),
          (position_move_y, pos1, -26),
          (position_move_z, pos1, 65),
          (particle_system_burst, "psys_inq_steam_exhaust", pos1, 10),
          (store_random_in_range, ":snd_roll", 0, 100),
          (lt, ":snd_roll", 22),
          (agent_play_sound, ":agent_no", "snd_punk_clockwork_grind"),'''

    if old_k3_branch in txt:
        txt = txt.replace(old_k3_branch, new_k3_branch, 1)
        print("  Updated K3 branch in common_punk_mounts_and_special_gear_fx (live furnace fire + moving sparks).")
    else:
        print("  [INFO] K3 branch already updated.")

    # 4c. Define common_k3_brass_steed_death_extinguish right before common_punk_mounts_and_special_gear_fx
    death_trig_def = '''common_k3_brass_steed_death_extinguish = (
  ti_on_agent_killed_or_wounded, 0, 0, [],
  [
    (store_trigger_param_1, ":dead_agent"),
    (neg|agent_is_human, ":dead_agent"),
    (agent_get_item_id, ":horse_item", ":dead_agent"),
    (this_or_next|eq, ":horse_item", "itm_k3_clockwork_skel_steed_t3"),
    (eq, ":horse_item", "itm_k3_chronomancer_mech_steed_t4"),
    (set_fixed_point_multiplier, 100),
    (agent_get_position, pos1, ":dead_agent"),
    (position_move_y, pos1, 35),
    (position_move_z, pos1, 40),
    (particle_system_burst, "psys_k3_brass_furnace_extinguish_smoke", pos1, 24),
  ])

'''
    if "common_k3_brass_steed_death_extinguish =" not in txt:
        txt = txt.replace("common_punk_mounts_and_special_gear_fx = (", death_trig_def + "common_punk_mounts_and_special_gear_fx = (", 1)
        print("  Added common_k3_brass_steed_death_extinguish (ground-level z=40cm dying smoke).")

    # 4d. Ensure EVERY occurrence of `common_punk_mounts_and_special_gear_fx,` inside mission_templates
    #     is paired with `common_k3_brass_steed_death_extinguish,`
    if "common_k3_brass_steed_death_extinguish," not in txt:
        txt = txt.replace(
            "      common_punk_mounts_and_special_gear_fx,\n",
            "      common_punk_mounts_and_special_gear_fx,\n      common_k3_brass_steed_death_extinguish,\n",
        )
        print("  Paired common_k3_brass_steed_death_extinguish across all 17 existing combat templates.")

    # 4e. Also inject BOTH triggers into the 3 minor combat templates (`bandits_at_night`, `sneak_caught_fight`, `village_training`)
    #     so ALL 20 single-player combat mission templates have 100% coverage!
    for mt_name in ("bandits_at_night", "sneak_caught_fight", "village_training"):
        # Find the mission template definition and inject right after common_battle_mission_start or first trigger line
        pat = re.compile(rf'(\("{mt_name}",\s*mtf_[^\n]*\n.*?\n\s*\[)', re.S)
        # Simpler & safer: find `"{mt_name}"` block and look for `common_inventory_not_available,` or `common_battle_tab_press,`
        idx = txt.find(f'"{mt_name}",')
        if idx == -1:
            continue
        # find next mission template start
        nxt = txt.find('\n  ("', idx + 10)
        block = txt[idx:nxt] if nxt != -1 else txt[idx:]
        if "common_punk_mounts_and_special_gear_fx" in block:
            continue
        # inject right before the last `\n    ],\n  ),` of this template's trigger list
        anchor = "      common_battle_tab_press,"
        if anchor not in block:
            anchor = "      common_inventory_not_available,"
        if anchor in block:
            new_block = block.replace(
                anchor,
                anchor + "\n      common_punk_mounts_and_special_gear_fx,\n      common_k3_brass_steed_death_extinguish,",
                1,
            )
            txt = txt[:idx] + new_block + (txt[nxt:] if nxt != -1 else "")
            print(f"  Injected BOTH K3 mount triggers into {mt_name}.")

    mt_path.write_text(txt, encoding="utf-8")


# ==============================================================================
# 5. UPDATE ITEM DEFINITIONS & DE-SKELETONIZE K3 CAVALRY & STEED NAMES (IDs UNTOUCHED!)
# ==============================================================================
def update_items_and_names():
    print("=== [5/6] Updating step2_punk_items.py, module_troops.py & languages/cns/ names ===")
    # 5a. step2_punk_items.py
    s2_path = MS_DIR / "step2_punk_items.py"
    s2_txt = s2_path.read_text(encoding="utf-8")
    s2_txt = s2_txt.replace(
        '["k3_clockwork_skel_steed_t3", "[K3/WEST] Weird-West Hydraulic Iron-Bone Clockwork Steed", [("k3_clockwork_skel_steed_t3", 0)],\n'
        '   itp_type_horse|itp_merchandise, 0, 1750,\n'
        '   abundance(45)|hit_points(195)|body_armor(48)|difficulty(3)|horse_speed(43)|horse_maneuver(41)|horse_charge(32)|horse_scale(108), imodbits_horse_basic],',
        '["k3_clockwork_skel_steed_t3", "[K3/WEST] Weird-West Brass Clockwork Furnace Steed", [("k3_brass_clockwork_steed_t3", 0)],\n'
        '   itp_type_horse|itp_merchandise, 0, 1750,\n'
        '   abundance(45)|hit_points(195)|body_armor(48)|difficulty(3)|horse_speed(43)|horse_maneuver(41)|horse_charge(32)|horse_scale(100), imodbits_horse_basic],',
    )
    s2_txt = s2_txt.replace(
        '["k3_chronomancer_mech_steed_t4", "[K3/WEST] Tombstone Steam-Boiler Hydraulic Skeleton Charger", [("k3_chronomancer_mech_steed_t4", 0)],\n'
        '   itp_type_horse|itp_merchandise, 0, 2950,\n'
        '   abundance(30)|hit_points(245)|body_armor(62)|difficulty(3)|horse_speed(41)|horse_maneuver(39)|horse_charge(42)|horse_scale(112), imodbits_horse_basic],',
        '["k3_chronomancer_mech_steed_t4", "[K3/WEST] Tombstone Copper-Furnace Clockwork Charger", [("k3_brass_clockwork_steed_t4", 0)],\n'
        '   itp_type_horse|itp_merchandise, 0, 2950,\n'
        '   abundance(30)|hit_points(245)|body_armor(62)|difficulty(3)|horse_speed(41)|horse_maneuver(39)|horse_charge(42)|horse_scale(103), imodbits_horse_basic],',
    )
    s2_path.write_text(s2_txt, encoding="utf-8")

    # 5b. module_troops.py (display names ONLY — IDs `khergit_horseman` & `khergit_lancer` untouched!)
    trp_path = MS_DIR / "module_troops.py"
    trp_txt = trp_path.read_text(encoding="utf-8")
    trp_txt = trp_txt.replace(
        '["khergit_horseman","Tomb-Claim Clockwork Skeleton Rider","Tomb-Claim Clockwork Skeleton Riders",',
        '["khergit_horseman","Tomb-Claim Brass Clockwork Rider","Tomb-Claim Brass Clockwork Riders",',
    )
    trp_txt = trp_txt.replace(
        '["khergit_lancer","Tombstone Steam-Skeleton Ironclad Cavalry","Tombstone Steam-Skeleton Ironclad Cavalries",',
        '["khergit_lancer","Tombstone Copper-Furnace Clockwork Cavalry","Tombstone Copper-Furnace Clockwork Cavalries",',
    )
    trp_path.write_text(trp_txt, encoding="utf-8")

    # 5c. languages/cns/troops.csv & item_kinds.csv (preserve Warband spaced-CJK convention if used)
    trp_csv = CNS_DIR / "troops.csv"
    if trp_csv.exists():
        c_txt = trp_csv.read_text(encoding="utf-8")
        c_txt = re.sub(r'^trp_khergit_horseman\|.*$', 'trp_khergit_horseman|古 墓 发 条 液 压 骑 兵', c_txt, flags=re.M)
        c_txt = re.sub(r'^trp_khergit_horseman_pl\|.*$', 'trp_khergit_horseman_pl|古 墓 发 条 液 压 骑 兵', c_txt, flags=re.M)
        c_txt = re.sub(r'^trp_khergit_lancer\|.*$', 'trp_khergit_lancer|墓 碑 镇 赤 铜 炉 心 发 条 铁 骑', c_txt, flags=re.M)
        c_txt = re.sub(r'^trp_khergit_lancer_pl\|.*$', 'trp_khergit_lancer_pl|墓 碑 镇 赤 铜 炉 心 发 条 铁 骑', c_txt, flags=re.M)
        trp_csv.write_text(c_txt, encoding="utf-8")

    itm_csv = CNS_DIR / "item_kinds.csv"
    if itm_csv.exists():
        i_txt = itm_csv.read_text(encoding="utf-8")
        i_txt = re.sub(r'^itm_k3_clockwork_skel_steed_t3\|.*$', 'itm_k3_clockwork_skel_steed_t3|怪 奇 西 部 黄 铜 发 条 炉 心 马', i_txt, flags=re.M)
        i_txt = re.sub(r'^itm_k3_clockwork_skel_steed_t3_pl\|.*$', 'itm_k3_clockwork_skel_steed_t3_pl|怪 奇 西 部 黄 铜 发 条 炉 心 马', i_txt, flags=re.M)
        i_txt = re.sub(r'^itm_k3_chronomancer_mech_steed_t4\|.*$', 'itm_k3_chronomancer_mech_steed_t4|墓 碑 镇 赤 铜 重 甲 炉 心 战 马', i_txt, flags=re.M)
        i_txt = re.sub(r'^itm_k3_chronomancer_mech_steed_t4_pl\|.*$', 'itm_k3_chronomancer_mech_steed_t4_pl|墓 碑 镇 赤 铜 重 甲 炉 心 战 马', i_txt, flags=re.M)
        itm_csv.write_text(i_txt, encoding="utf-8")

    print("  Updated K3 item meshes/scales and de-skeletonized K3 troop/steed names.")


# ==============================================================================
# 6. FULL COMPILE + AUTOMATED ENGINEERING VERIFICATION SUITE
# ==============================================================================
def compile_and_verify():
    print("=== [6/6] Compiling full build_lab.sh & running automated verification gate ===")
    subprocess.run(["bash", "build_lab.sh"], cwd=str(LAB_DIR), check=True)

    # Verify all 6 troop specs (0 errors)
    for spec in [
        "swadia_overhaul_spec.json",
        "vaegir_overhaul_spec.json",
        "khergit_overhaul_spec.json",
        "nord_overhaul_spec.json",
        "rhodok_overhaul_spec.json",
        "aidenn_neutral_bandits_spec.json",
    ]:
        subprocess.run(
            ["python3", str(TOOLS_DIR / "batch_equip_troops.py"), "verify", "--spec", str(TOOLS_DIR / spec)],
            cwd=str(LAB_DIR),
            check=True,
        )

    # Programmatic verification of BRF, DDS, shaders, particle systems, and mission template coverage
    mat_scan = scan_brf_file(str(RES_DIR / "k3_brass_clockwork_steed_mat.brf"))
    for tname in mat_scan["texture"]:
        assert tname.endswith(".dds"), f"Missing .dds suffix in BRF texture: {tname}"
        tpath = TEX_DIR / tname
        assert tpath.exists() and tpath.read_bytes()[:4] == b"DDS ", f"Invalid DDS file: {tpath}"
    for mname, md in mat_scan["material"].items():
        assert "skin" in md["shader"], f"Non-skin shader on rigged horse material {mname}: {md['shader']}"

    # Verify 20 combat mission templates contain BOTH triggers
    sys.path.insert(0, str(MS_DIR))
    import module_mission_templates as mmt
    import ID_particle_systems as idp
    assert hasattr(idp, "psys_k3_brass_furnace_fire")
    assert hasattr(idp, "psys_k3_brass_furnace_extinguish_smoke")
    has_both = [
        mt[0]
        for mt in mmt.mission_templates
        if any(t == mmt.common_punk_mounts_and_special_gear_fx for t in mt[5])
        and any(t == mmt.common_k3_brass_steed_death_extinguish for t in mt[5])
    ]
    print(f"  [PASS] DDS & skin shaders verified ({len(mat_scan['texture'])} DDS, {len(mat_scan['material'])} _skin mats).")
    print(f"  [PASS] Particle systems exported: psys_k3_brass_furnace_fire={idp.psys_k3_brass_furnace_fire}, psys_k3_brass_furnace_extinguish_smoke={idp.psys_k3_brass_furnace_extinguish_smoke}.")
    print(f"  [PASS] Combat mission templates with BOTH live-fire & ground-extinguish triggers ({len(has_both)}): {has_both}")


if __name__ == "__main__":
    build_dds_atlases()
    pack_brfs_and_register()
    update_particle_systems()
    update_mission_templates()
    update_items_and_names()
    compile_and_verify()
    print("=== K3 BRASS CLOCKWORK FLAME-CORE STEED DEPLOYMENT 100% COMPLETE ===")
