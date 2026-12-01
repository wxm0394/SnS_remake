from pathlib import Path
#!/usr/bin/env python3
"""
K1 Herrerian + Late Gothic Batch Recolor & Zero-Pollution Isolation Builder.

Builds isolated K1-only architectural assets for Toledo (town_6), Itras (town_7),
Bamberg (town_16), and Lasalle (town_4) without modifying ANY original texture or BRF:
  - Textures/k1h_*.dds          (DXT1/DXT5 w/ 12 mipmaps, alpha preserved)
  - Resource/k1_herrerian_arch_mat.brf  (textures first -> Linux-safe materials)
  - Resource/k1_herrerian_arch_geo.brf  (cloned k1h_* meshes + submeshes + LODs)
  - tools/k1_herrerian_manifest.json    (prop/shell/awning remap rules)
  - QA contact sheet PNG (before vs after across all 7 buckets)

Rules strictly enforced:
  1. Never touch dynamic lord heraldry banner `spr_banner_a` or runtime-replaced props.
  2. Static decorative flags (`spr_qi_zhi_243`) -> K1 deep green cross on ash-bone cloth.
  3. Main-axis / central-plaza awnings -> removed in SCO injector; side-street market
     awnings -> dark-grey canvas (V ~ 0.24..0.38, never pure black).
  4. Zero impact on K2-K5 or any non-K1 settlement.
"""
import concurrent.futures
import json
import os
import re
import struct
import subprocess
import sys
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
TEX_LAB = os.path.join(LAB_DIR, "Textures")
TEX_COM = os.path.join(GAME_DIR, "Textures")
RES_LAB = os.path.join(LAB_DIR, "Resource")
RES_COM = os.path.join(GAME_DIR, "CommonRes")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, TOOLS_DIR)
import blender_warband_sco as bws
from pack_acw_ports import build_brf, pack_tag, rewrite_material_record, scan_brf_file

K1_TOWNS = {4, 6, 7, 16}
OUT_MAT_BRF = os.path.join(RES_LAB, "k1_herrerian_arch_mat.brf")
OUT_GEO_BRF = os.path.join(RES_LAB, "k1_herrerian_arch_geo.brf")
MANIFEST_OUT = os.path.join(TOOLS_DIR, "k1_herrerian_manifest.json")
QA_SHEET_OUT = str(Path(__file__).resolve().parent.parent / "build" / "qa") + "/k1_herrerian_recolor_qa.png"

# Runtime-replaced props that MUST NEVER be remapped (incl. dynamic lord banner `spr_banner_a`)
PROTECTED_PROPS = {
    "spr_banner_a", "spr_player_chest", "spr_locked_player_chest",
    "spr_battlement_a_destroyed", "spr_snowy_castle_battlement_a_destroyed",
    "spr_castle_e_battlement_a_destroyed", "spr_castle_battlement_a_destroyed",
    "spr_castle_battlement_b_destroyed", "spr_earth_wall_a2", "spr_earth_wall_b2",
    "spr_belfry_platform_b", "spr_belfry_platform_a", "spr_belfry_a", "spr_belfry_wheel",
    "spr_siege_ladder_move_6m", "spr_siege_ladder_move_8m", "spr_siege_ladder_move_10m",
    "spr_siege_ladder_move_12m", "spr_siege_ladder_move_14m", "spr_siege_ladder_12m",
    "spr_siege_ladder_14m", "spr_mangonel", "spr_trebuchet_old", "spr_trebuchet_new",
    "spr_stone_ball", "spr_Village_fire_big", "spr_village_fire_big",
}

ARCH_INC = (
    "house", "castle", "wall", "tower", "gate", "keep", "church", "cathedral", "palace",
    "monastery", "temple", "roof", "bridge", "stair", "plaza", "floor", "arch", "pillar",
    "column", "bastion", "citadel", "fort", "hall", "manor", "city_", "empire_", "dark_elves",
    "dark_fantasy", "darkelf", "vampire", "vc_", "draken", "walden", "altdorf", "huan_pi",
    "awning", "qi_zhi", "stand", "stall", "stable", "tavern_house", "passage_house",
    "fake_house", "village_house", "village_hut", "village_shed", "village_wall", "village_oven",
    "arabian_", "rhodok_", "swad", "viking_house", "viking_keep", "viking_stable",
    "ado_fantasy", "stone_step", "small_wall", "battlement", "ramp_", "parterre",
    "dungeon_", "prison", "ruin", "destroy_castle", "destroy_heap", "stone_bridge",
    "rock_bridge", "rock_cliff", "da_yan_shi", "si_wa_di_mian", "well", "fountain",
    "statue", "diao_xiang", "arena_block", "arena_wall", "arena_tower", "arena_palisade",
    "arena_barrier", "earth_wall", "earth_gate", "earth_tower", "earth_stair", "earth_house",
    "earth_square", "earth_sally", "courtyard", "timber_frame", "square_extension",
    "square_tower", "square_stairs", "railing", "door_", "portcullis", "winery_house",
    "mill_a", "windmill", "forge", "blacksmith", "barn", "granary", "graveyard_wall",
    "iron_fence", "stone_fence", "gallows", "scaffold", "pillory",
)
ARCH_EXC = (
    "barrier_2m", "barrier_4m", "barrier_8m", "barrier_16m", "barrier_20m", "barrier_box",
    "ai_limiter", "exit_", "light_", "torch", "candle", "fire_", "brazier", "smoke",
    "glow", "fog_", "snow_", "spawner", "spectator", "sign", "table", "chair", "bench",
    "bed", "barrel", "cup", "jug", "plate", "bowl", "food", "bread", "cheese", "apple",
    "fish", "meat", "straw", "sack", "box_", "chest", "cart", "wagon", "wheel", "bucket",
    "broom", "basket", "ladder", "siege_wall", "siege_large_shield", "spike", "tree_",
    "bush", "plant", "water_", "blood", "skeleton", "corpse", "dead_", "window_night",
    "lamp", "chain", "rope", "net_", "carpet", "mat_", "pillow", "cupboard", "shelf",
    "trough", "dummy", "target", "weapon", "armor", "shield", "ballista", "catapult",
    "cannon", "ship", "boat", "anchor", "shadow_", "soot", "spiderweb", "mine_a",
)

# Texture -> bucket classification (keys lowercased, without .dds)
TEXTURE_BUCKETS = {
    # 1a. Herrerian Grey Granite (clean neutral-cool ashlar, e.g. wall3)
    **{k: "GRANITE" for k in (
        "wall3", "wallnew", "wall5", "wall4",
        "stone_wall_2", "stone_wall_3", "stone_wall_5", "stone_wall_7",
        "stone_wall_8", "stone_wall_8b", "stone_wall_10",
        "floor_1", "new_floor1", "floor_rounded-edit2-tiled",
        "ado_fantasy_props2", "ado_fantasy_props3", "ado_fantasy_temple", "ado_fantasy_temple2",
        "building_acc_gondor", "dark_elves_buildings", "dark_elves_tower", "details_15",
        "graveyard_wall", "undead_pillar", "stone_statue", "marble_statue", "elven_marble",
        "aw_marble_tomb", "stone", "cliff_tld", "rock_b", "rock_c", "high_elve_tower",
        "mausoleum", "church_of_sigmar", "sigmar_door", "statue_sigmar", "statue_sigmar2",
        "angel", "morannongate", "de_rvr_bluemetal",
        "kai_shan_zhe_diao_xiang_1_1", "kai_shan_zhe_diao_xiang_2_1",
        "kai_shan_zhe_diao_xiang_3_1", "kai_shan_zhe_diao_xiang_4_1",
    )},
    # 1b. Clean Moss-Lifted Granite (stone_wall_9: desaturate without crushing dark moss into black blotches)
    "stone_wall_9": "GRANITE_LIFTED",
    # 2. Brick -> Guadarrama Neutral-Warm Light Grey Granite (Toledo/Itras/Bamberg brick facades; remove blue slate cast)
    **{k: "BRICK_TO_GRANITE" for k in (
        "new_brick_2", "new_brick_3", "gon_brick", "gon_brick_edges", "brick_wall",
    )},
    # 3a. Flemish Black Slate Roofs (charcoal-slate shingles; floor lifted so overcast/night stays readable)
    **{k: "BLACK_SLATE" for k in (
        "roof_plates", "roof_plates_new", "roof_tiles", "roof_tiles-edit",
        "roof_tiles-edit2", "new_roof_1", "roofe", "tile_roof",
    )},
    # 3b. Weathered Aged Thatch (dark grey-brown old straw, one full value tier brighter than slate)
    "roof_thatched": "WEATHERED_THATCH",
    # 4. Cool Ash-Grey Plaster / Stucco (restrained Herrera townhouse walls)
    **{k: "STUCCO_ASH" for k in (
        "stucco_2", "stucco_4", "stucco_6", "fake_houses",
    )},
    # 5. Dark Smoked Timber & Building Details (shutters, doors, half-timber trim)
    **{k: "DARK_TIMBER" for k in (
        "planks", "planks_2", "planks_3", "planks_4", "planks_5",
        "prop_mt_planks", "trunks", "ado_wood_props", "ado_wood_props_2",
        "building_details", "building_details_2", "building_details_3",
        "building_details_5", "building_details_7", "new_building_details",
    )},
    # 6. Side-street Market Awnings & Red Cloth -> Mid-Dark Grey Canvas (NEVER pure black!)
    #    Special-case `tent` so bottom-right wood/leather stall frame keeps dark brown timber grain.
    "tent": "TENT_HYBRID",
    "fabric_plain_windmill_red": "DARK_GREY_CANVAS",
    "blue_dress": "DARK_GREY_CANVAS",
    # 7. Fixed Decorative Banner (qi_zhi_243) -> K1 Deep Green Cross Banner
    "banners_a": "K1_GREEN_CROSS_FLAG",
}


def strip_dds(name: str) -> str:
    return name[:-4] if name.lower().endswith(".dds") else name


def is_arch_prop(spr: str) -> bool:
    low = spr.lower()
    if spr in PROTECTED_PROPS or low in PROTECTED_PROPS:
        return False
    if any(k in low for k in ARCH_EXC):
        return False
    return any(k in low for k in ARCH_INC)


def rgb_to_hsv_np(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    v = maxc
    deltac = maxc - minc
    s = np.where(maxc > 1e-6, deltac / np.maximum(maxc, 1e-6), 0.0)
    rc = (maxc - r) / np.maximum(deltac, 1e-6)
    gc = (maxc - g) / np.maximum(deltac, 1e-6)
    bc = (maxc - b) / np.maximum(deltac, 1e-6)
    h = np.where(
        deltac < 1e-6, 0.0,
        np.where(r == maxc, bc - gc, np.where(g == maxc, 2.0 + rc - bc, 4.0 + gc - rc))
    )
    h = (h / 6.0) % 1.0
    return h, s, v


def hsv_to_rgb_np(h, s, v):
    i = np.floor(h * 6.0).astype(np.int32)
    f = (h * 6.0) - i
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    i = i % 6
    out = np.zeros(h.shape + (3,), dtype=np.float32)
    for k, (c0, c1, c2) in enumerate([(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]):
        m = (i == k)
        out[m, 0] = c0[m]
        out[m, 1] = c1[m]
        out[m, 2] = c2[m]
    return out


def recolor_array(arr: np.ndarray, bucket: str) -> np.ndarray:
    """Apply precision Herrerian color transform to uint8 RGBA/RGB array (alpha preserved)."""
    has_alpha = (arr.shape[2] == 4)
    rgb = arr[..., :3].astype(np.float32) / 255.0
    alpha = arr[..., 3:4] if has_alpha else None

    if bucket == "K1_GREEN_CROSS_FLAG":
        # Paint weathered stone-white/ash wool with Toledo Inquisition Deep Green Cross
        # on column 0 (x in 0..146 of 1024, all 3 vertical rows) + dark smoked pole on right edge!
        H, W = rgb.shape[:2]
        out = rgb.copy()
        # Preserve authentic cloth fold shading via grayscale luminance of original banners_a
        orig_luma = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        # Normalize local fold shading around 1.0
        col_w = int(round(W * 0.143))
        pole_x = int(round(W * 0.955))

        # Darken right wooden banner rod to smoked walnut/iron
        rod_luma = np.clip(orig_luma[:, pole_x:] * 0.42, 0.08, 0.40)
        out[:, pole_x:, 0] = rod_luma * 0.92
        out[:, pole_x:, 1] = rod_luma * 0.90
        out[:, pole_x:, 2] = rod_luma * 0.88

        # Build clean weathered ash-bone woven cloth base for all 3 slots in column 0
        # (Use procedural cloth drape + fine linen weave — NEVER bleed orig_luma diamond pattern!)
        yy, xx = np.mgrid[0:H, 0:col_w].astype(np.float32)
        u_loc = xx / max(col_w - 1, 1)  # 0..1 across flag width
        fold = 0.91 + 0.07 * np.sin(u_loc * np.pi * 5.0 + 0.4) + 0.03 * np.sin(yy * 0.045 + u_loc * 3.0)
        rng = np.random.default_rng(1480)
        weave = 1.0 + rng.normal(0.0, 0.025, size=(H, col_w)).astype(np.float32)
        # Subtle crosshatch linen weave
        weave += 0.015 * np.sin(xx * 1.4) * np.sin(yy * 1.4)
        shade = np.clip(fold * weave, 0.72, 1.06)

        # Base ash-ivory cloth (#B8BBB6)
        base = np.stack([shade * 0.72, shade * 0.74, shade * 0.71], axis=-1)

        # Paint crisp Inquisition Green Cross (#1E5E34) + subtle dark charcoal border on each of 3 vertical slots
        # Note: qi_zhi_1 uses row 2 (V=0.667..1.000 -> y=683..1024) with V=1.0 at TOP pole!
        slot_h = H / 3.0
        for row in range(3):
            y0 = int(round(row * slot_h))
            y1 = int(round((row + 1) * slot_h))
            sh = y1 - y0
            ry, rx = np.mgrid[0:sh, 0:col_w].astype(np.float32)
            nx = rx / max(col_w - 1, 1)  # 0..1 left-to-right
            ny = ry / max(sh - 1, 1)     # 0..1 top-to-bottom of slot
            # For row 2 (qi_zhi_1 inverted V), top of hanging flag is ny=1.0; for row 0/1 normal, ny=0.0
            vy = (1.0 - ny) if row == 2 else ny

            # Subtle dark-grey hem trim along left & right edges
            border = (nx < 0.06) | (nx > 0.94)
            # Latin / Toledo Inquisition cross: vertical bar centered nx=0.50 (width 0.16),
            # crossbar at vy=0.32 (upper third, height 0.085, spanning nx=0.18..0.82),
            # vertical bar from vy=0.14 to vy=0.72
            vbar = (np.abs(nx - 0.50) <= 0.085) & (vy >= 0.13) & (vy <= 0.74)
            hbar = (np.abs(vy - 0.33) <= 0.048) & (nx >= 0.17) & (nx <= 0.83)
            # Subtle flared cross-ends (patee serif feel)
            cross = vbar | hbar

            s_patch = shade[y0:y1, :]
            patch = base[y0:y1, :].copy()
            # Dark charcoal side trim
            patch[border, 0] = s_patch[border] * 0.24
            patch[border, 1] = s_patch[border] * 0.26
            patch[border, 2] = s_patch[border] * 0.27
            # Deep Inquisition emerald-pine green cross (#1C5D33)
            patch[cross, 0] = s_patch[cross] * 0.12
            patch[cross, 1] = s_patch[cross] * 0.40
            patch[cross, 2] = s_patch[cross] * 0.21
            out[y0:y1, :col_w, :] = patch

        out_u8 = np.clip(out * 255.0, 0, 255).astype(np.uint8)
        return np.concatenate([out_u8, alpha], axis=-1) if has_alpha else out_u8

    if bucket == "GRANITE":
        luma = 0.32 * rgb[..., 0] + 0.55 * rgb[..., 1] + 0.13 * rgb[..., 2]
        mean_l = float(np.mean(luma))
        target_mean = np.clip(mean_l, 0.40, 0.50)
        if mean_l > 0.53:
            scale = 0.47 / max(mean_l, 1e-4)
        elif mean_l < 0.30:
            scale = 0.38 / max(mean_l, 1e-4)
        else:
            scale = target_mean / max(mean_l, 1e-4)
        luma_n = np.clip((luma * scale - 0.44) * 1.08 + 0.44, 0.11, 0.78)
        h, s, _ = rgb_to_hsv_np(rgb)
        s_new = np.minimum(s * 0.08, 0.035)
        tinted = hsv_to_rgb_np(h, s_new, luma_n)
        # Clean neutral-cool granite (no blue slate cast)
        out = np.stack([
            tinted[..., 0] * 0.99,
            tinted[..., 1] * 0.99,
            tinted[..., 2] * 1.01,
        ], axis=-1)

    elif bucket == "GRANITE_LIFTED":
        # stone_wall_9: desaturate mossy stone WITHOUT crushing dark moss into dirty black blotches
        luma = 0.30 * rgb[..., 0] + 0.58 * rgb[..., 1] + 0.12 * rgb[..., 2]
        mean_l = float(np.mean(luma))
        scale = 0.46 / max(mean_l, 1e-4)
        # Lift shadows smoothly via gamma 0.80 + floor 0.21 so moss pockets become clean mid-dark grey stone
        luma_s = np.clip(luma * scale, 0.0, 1.0) ** 0.80
        luma_n = np.clip(0.18 + luma_s * 0.56, 0.18, 0.74)
        h, s, _ = rgb_to_hsv_np(rgb)
        s_new = np.minimum(s * 0.07, 0.03)
        tinted = hsv_to_rgb_np(h, s_new, luma_n)
        out = np.stack([
            tinted[..., 0] * 1.00,
            tinted[..., 1] * 1.00,
            tinted[..., 2] * 0.99,
        ], axis=-1)

    elif bucket == "BRICK_TO_GRANITE":
        # Guadarrama Granite (Escorial): neutral-slightly-warm light grey ashlar, NO blue cast!
        luma = 0.46 * rgb[..., 0] + 0.40 * rgb[..., 1] + 0.14 * rgb[..., 2]
        mean_l = float(np.mean(luma))
        scale = 0.49 / max(mean_l, 1e-4)
        luma_n = np.clip((luma * scale - 0.48) * 1.04 + 0.48, 0.14, 0.78)
        out = np.stack([
            luma_n * 1.01,
            luma_n * 1.00,
            luma_n * 0.96,
        ], axis=-1)

    elif bucket == "BLACK_SLATE":
        # Flemish dark charcoal-slate shingles: shadow floor lifted (0.13..0.37, mean ~0.23)
        # so night & overcast lighting keeps tile edges sharp without turning into a black blob
        luma = 0.45 * rgb[..., 0] + 0.40 * rgb[..., 1] + 0.15 * rgb[..., 2]
        mean_l = float(np.mean(luma))
        norm = np.clip(luma / max(mean_l * 1.95, 0.35), 0.0, 1.0)
        slate_v = 0.13 + 0.25 * (norm ** 1.16)
        out = np.stack([
            slate_v * 0.93,
            slate_v * 0.97,
            slate_v * 1.04,
        ], axis=-1)

    elif bucket == "WEATHERED_THATCH":
        # Historical rain-aged dark grey-brown straw (NOT burnt black ruins; 1 tier brighter than slate!)
        # Preserve pure-black transparent alpha trim at bottom edge (luma <= 0.02)
        luma = 0.34 * rgb[..., 0] + 0.52 * rgb[..., 1] + 0.14 * rgb[..., 2]
        fg = luma > 0.02
        mean_l = float(np.mean(luma[fg])) if np.any(fg) else 0.45
        norm = np.clip(luma / max(mean_l * 1.90, 0.35), 0.0, 1.0)
        straw_v = np.where(fg, 0.20 + 0.28 * (norm ** 1.05), 0.0)
        h, s, _ = rgb_to_hsv_np(rgb)
        s_new = np.where(fg, np.clip(s * 0.35, 0.08, 0.17), 0.0)
        # Anchor hue smoothly to muted weathered straw-taupe (~0.105 = warm grey-brown)
        h_aged = np.full_like(h, 0.105)
        tinted = hsv_to_rgb_np(h_aged, s_new, straw_v)
        out = np.stack([
            tinted[..., 0] * 1.01,
            tinted[..., 1] * 0.99,
            tinted[..., 2] * 0.94,
        ], axis=-1)

    elif bucket == "STUCCO_ASH":
        # Restrained cold ash-grey plaster (clearly lighter than timber/slate, zero warm yellow/pink)
        luma = 0.30 * rgb[..., 0] + 0.58 * rgb[..., 1] + 0.12 * rgb[..., 2]
        mean_l = float(np.mean(luma))
        scale = 0.51 / max(mean_l, 1e-4)
        luma_n = np.clip((luma * scale - 0.51) * 1.05 + 0.51, 0.12, 0.76)
        out = np.stack([
            luma_n * 0.98,
            luma_n * 0.99,
            luma_n * 1.01,
        ], axis=-1)

    elif bucket == "DARK_TIMBER":
        # Smoked dark walnut / charred oak architectural wood & shutter/door details
        h, s, v = rgb_to_hsv_np(rgb)
        s_new = np.minimum(s * 0.24, 0.11)
        v_new = np.clip(0.06 + (v ** 1.15) * 0.54, 0.07, 0.62)
        tinted = hsv_to_rgb_np(h, s_new, v_new)
        out = np.stack([
            tinted[..., 0] * 0.96,
            tinted[..., 1] * 0.97,
            tinted[..., 2] * 1.00,
        ], axis=-1)

    elif bucket == "TENT_HYBRID":
        # Awning atlas (`tent.dds`):
        #   - Canvas awning panels -> mid-dark grey canvas (V ~ 0.22..0.40, never pure black)
        #   - Bottom-right brown wood/leather frame quadrant (x >= 0.54W, y >= 0.50H) -> dark brown timber grain
        H, W = rgb.shape[:2]
        luma = 0.35 * rgb[..., 0] + 0.50 * rgb[..., 1] + 0.15 * rgb[..., 2]
        fg = luma > 0.02
        mean_l = float(np.mean(luma[fg])) if np.any(fg) else 0.4
        norm = np.clip(luma / max(mean_l * 1.85, 0.35), 0.0, 1.0)
        canvas_v = np.where(fg, 0.21 + 0.20 * norm, 0.0)
        out = np.stack([
            canvas_v * 0.97,
            canvas_v * 0.98,
            canvas_v * 1.01,
        ], axis=-1)
        # Preserve warm dark smoked wood/leather on bottom-right quadrant (x >= 0.54W, y >= 0.48H)
        yy, xx = np.mgrid[0:H, 0:W]
        wood_zone = (xx >= int(W * 0.54)) & (yy >= int(H * 0.48)) & fg
        h, s, v = rgb_to_hsv_np(rgb)
        s_w = np.clip(s * 0.55, 0.14, 0.34)
        v_w = np.clip(0.08 + (v ** 1.05) * 0.52, 0.08, 0.52)
        wood_rgb = hsv_to_rgb_np(h, s_w, v_w)
        out[wood_zone] = wood_rgb[wood_zone]

    elif bucket == "DARK_GREY_CANVAS":
        # Side-street market awning dark-grey canvas: V in [0.22, 0.40], mean ~0.30 (NEVER pure black!)
        luma = 0.35 * rgb[..., 0] + 0.50 * rgb[..., 1] + 0.15 * rgb[..., 2]
        fg = luma > 0.02
        mean_l = float(np.mean(luma[fg])) if np.any(fg) else 0.4
        norm = np.clip(luma / max(mean_l * 1.85, 0.35), 0.0, 1.0)
        canvas_v = np.where(fg, 0.21 + 0.20 * norm, 0.0)
        out = np.stack([
            canvas_v * 0.97,
            canvas_v * 0.98,
            canvas_v * 1.01,
        ], axis=-1)

    else:
        out = rgb

    out_u8 = np.clip(out * 255.0, 0, 255).astype(np.uint8)
    return np.concatenate([out_u8, alpha], axis=-1) if has_alpha else out_u8


def detect_dds_compression(dds_path: str) -> str:
    with open(dds_path, "rb") as f:
        hdr = f.read(128)
    if len(hdr) >= 88:
        fourcc = hdr[84:88]
        if fourcc == b"DXT1":
            return "dxt1"
        if fourcc in (b"DXT3", b"DXT5"):
            return "dxt5"
    return "dxt1"


def recolor_one_dds(args):
    tex_key, src_path, dst_path, bucket = args
    comp = detect_dds_compression(src_path)
    tmp_in = f"/tmp/k1h_in_{tex_key}.png"
    tmp_out = f"/tmp/k1h_out_{tex_key}.png"
    subprocess.run(["magick", src_path, tmp_in], check=True)
    im = Image.open(tmp_in)
    # Preserve RGBA if dxt5, else RGB
    im_conv = im.convert("RGBA") if comp == "dxt5" else im.convert("RGB")
    arr = np.array(im_conv)
    out_arr = recolor_array(arr, bucket)
    Image.fromarray(out_arr).save(tmp_out)
    subprocess.run(
        [
            "magick", tmp_out,
            "-define", f"dds:compression={comp}",
            "-define", "dds:mipmaps=12",
            dst_path,
        ],
        check=True,
    )
    return tex_key, bucket, comp, tmp_in, tmp_out


def clone_mesh_raw(raw_bytes: bytes, new_name: str, new_mat: str) -> bytes:
    """Replace mesh name and material name in raw Warband BRF mesh record, keeping geometry exact."""
    r = bws._R(raw_bytes)
    _old_name = r.tag()
    mflags = r.u32()
    _old_mat = r.tag()
    rest = raw_bytes[r.o:]
    return pack_tag(new_name) + struct.pack("<I", mflags) + pack_tag(new_mat) + rest


def build_material_raw(new_mat_name: str, mat_info: dict, new_da: str, has_tangent: bool) -> bytes:
    """Clone material record with new name, new diffuseA, and Linux OpenGL safe shader."""
    tmp = dict(mat_info)
    tmp["da"] = new_da
    # Sanitize unsafe shaders using pack_acw_ports logic
    sh = tmp["shader"]
    sp = tmp["sp"]
    has_spec = bool(sp and sp.lower() != "none")
    new_sh = sh
    if sh in ("skeleton_shader", "specular_shader_skin_bump_high", "specular_shader_skin_bump", "specular_shader_skin"):
        if has_tangent and tmp["bu"] and tmp["bu"].lower() != "none":
            new_sh = "specular_shader_noskin_bump_high" if has_spec else "standart_shader_bump_nospec"
        else:
            new_sh = "specular_shader" if has_spec else "standart_shader_nobump_nospec"
    elif sh in ("standart_shader_skin_bump_nospec_high", "standart_shader_skin_bump_nospec", "standart_shader_skin_nobump_nospec"):
        new_sh = "standart_shader_bump_nospec" if (has_tangent and tmp["bu"] and tmp["bu"].lower() != "none") else "standart_shader_nobump_nospec"
    elif sh in ("agent_shader", "agent_shader_Instanced"):
        new_sh = "specular_shader" if has_spec else "standart_shader_nobump_nospec"
    elif sh in ("bump_static", "bumpmap_interior_new") and not has_tangent:
        new_sh = "specular_shader" if has_spec else "standart_shader_nobump_nospec"

    buf = bytearray()
    buf.extend(pack_tag(new_mat_name))
    buf.extend(struct.pack("<I", tmp["flags"]))
    buf.extend(pack_tag(new_sh))
    buf.extend(pack_tag(new_da))
    buf.extend(pack_tag(tmp["db"]))
    buf.extend(pack_tag(tmp["bu"]))
    buf.extend(pack_tag(tmp["en"]))
    buf.extend(pack_tag(tmp["sp"]))
    buf.extend(tmp["tail16"])
    return bytes(buf)


def sco_props(path):
    if not os.path.isfile(path):
        return Counter()
    d = open(path, "rb").read()
    pos = 0
    m = struct.unpack_from("<i", d, pos)[0]
    pos += 4
    ver, nobj = struct.unpack_from("<ii", d, pos) if m == -717 else (0, m)
    if m == -717:
        pos += 8
    c = Counter()
    for _ in range(nobj):
        ot, _sid = struct.unpack_from("<ii", d, pos)
        pos += 8 + 52
        sl = struct.unpack_from("<i", d, pos)[0]
        pos += 4
        sn = d[pos:pos + sl].decode("latin1", "replace")
        pos += sl + 4
        if ver > 1:
            pos += 4
        if ver > 2:
            pos += 12
        if ot == 0:
            c[sn] += 1
    return c


def main():
    # 1. Load BRF index in exact module.ini load order (skip our own output BRFs if re-running!)
    brf_paths = []
    skip_brfs = {"k1_herrerian_arch_mat", "k1_herrerian_arch_geo"}
    with open(os.path.join(LAB_DIR, "module.ini"), "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if s.startswith("load_mod_resource"):
                nm = s.split("=", 1)[1].strip()
                if nm in skip_brfs:
                    continue
                p = os.path.join(RES_LAB, nm + ".brf")
                if os.path.isfile(p):
                    brf_paths.append(("MOD", nm, p))
            elif s.startswith("load_resource"):
                nm = s.split("=", 1)[1].strip()
                p = os.path.join(RES_COM, nm + ".brf")
                if os.path.isfile(p):
                    brf_paths.append(("COM", nm, p))

    print(f"Scanning {len(brf_paths)} BRFs (store_raw=True)...")
    all_meshes = {}     # ml -> (orig_name, info)
    base_to_all = defaultdict(list)  # base_lower -> [ml...] (includes .1/.2 AND .lod1..4!)
    all_mats = {}       # mat_l -> (orig_mat, info)
    all_tex_flags = {}  # tex_l -> flags

    for _src, _nm, p in brf_paths:
        try:
            res = scan_brf_file(p, store_raw=True)
        except Exception:
            continue
        for tn, (_fn, fl, _raw) in res["texture"].items():
            tl = strip_dds(tn).lower()
            if tl not in all_tex_flags:
                all_tex_flags[tl] = fl
        for mn, minfo in res["material"].items():
            kl = mn.lower()
            if kl not in all_mats:
                all_mats[kl] = (mn, minfo)
        for mname, mobj in res["mesh"].items():
            ml = mname.lower()
            if ml not in all_meshes:
                all_meshes[ml] = (mname, mobj)
                # Strip trailing .lodN and/or .N to map to base mesh name
                base = re.sub(r"\.lod\d+$", "", ml)
                base = re.sub(r"\.\d+$", "", base)
                base_to_all[base].append(ml)

    # 2. Index scene_props.txt -> mesh
    spr_to_mesh = {}
    with open(os.path.join(LAB_DIR, "scene_props.txt"), "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("spr_"):
                parts = line.split()
                if len(parts) >= 5:
                    spr_to_mesh[parts[0]] = parts[3]

    # 3. Collect all K1 arch props + indoor shells
    k1_arch_props = Counter()
    for t in K1_TOWNS:
        for suf in ("center", "walls", "castle", "tavern", "store", "prison", "arena", "alley"):
            for spr, cnt in sco_props(os.path.join(LAB_DIR, "SceneObj", f"scn_town_{t}_{suf}.sco")).items():
                # Strip k1h_ prefix if re-running against already-remapped SCOs
                base_spr = "spr_" + spr[8:] if spr.startswith("spr_k1h_") else spr
                if is_arch_prop(base_spr):
                    k1_arch_props[base_spr] += cnt

    k1_shells = set()
    with open(os.path.join(LAB_DIR, "scenes.txt"), "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"^scn_town_(\d+)_(\w+)\s+\S+\s+\d+\s+(\S+)", line)
            if m and int(m.group(1)) in K1_TOWNS and m.group(3) != "none":
                sh = m.group(3)
                sh = sh[4:] if sh.startswith("k1h_") else sh
                k1_shells.add(sh)

    # 4. Index physical .dds files (LAB takes priority over Common)
    dds_index = {}
    for td in (TEX_LAB, TEX_COM):
        if not os.path.isdir(td):
            continue
        for fn in os.listdir(td):
            if fn.lower().endswith(".dds"):
                k = fn[:-4].lower()
                if k not in dds_index:
                    dds_index[k] = os.path.join(td, fn)

    # 5. Decide which props & shells actually touch at least 1 recolored texture
    needed_tex_jobs = {}   # new_tex_base -> (orig_tex_key, src_dds_path, bucket)
    needed_mats = {}       # new_mat_name -> (orig_mat_info, new_da_name, has_tangent)
    cloned_meshes = {}     # new_mesh_name -> raw_bytes
    prop_mesh_remap = {}   # orig_prop_no_spr -> new_base_mesh_name
    prop_spr_remap = {}    # "spr_" + orig_prop -> "spr_k1h_" + orig_prop
    indoor_shell_remap = {}

    def process_base_mesh(base_mesh: str):
        ml = base_mesh.lower()
        sub_list = sorted(set(base_to_all.get(ml, [ml] if ml in all_meshes else [])))
        if not sub_list:
            return False
        # Check if ANY submesh uses a texture in TEXTURE_BUCKETS
        touches_bucket = False
        sub_plans = []
        for sub_l in sub_list:
            orig_mname, mobj = all_meshes[sub_l]
            orig_mat = mobj["mat"]
            mat_entry = all_mats.get(orig_mat.lower())
            new_mat = orig_mat
            if mat_entry:
                orig_mat_case, minfo = mat_entry
                da_clean = strip_dds(minfo["da"]).lower()
                bucket = TEXTURE_BUCKETS.get(da_clean)
                if bucket and da_clean in dds_index:
                    touches_bucket = True
                    if bucket == "K1_GREEN_CROSS_FLAG":
                        new_tex_base = "k1h_banner_greencross"
                    else:
                        new_tex_base = f"k1h_{da_clean}"
                    needed_tex_jobs[new_tex_base] = (da_clean, dds_index[da_clean], bucket)
                    new_mat = f"k1h_{orig_mat_case}"
                    prev = needed_mats.get(new_mat)
                    ht = mobj["has_tangent"] or (prev[2] if prev else False)
                    needed_mats[new_mat] = (minfo, new_tex_base, ht)
            sub_plans.append((orig_mname, mobj, new_mat))

        if not touches_bucket:
            return False

        for orig_mname, mobj, new_mat in sub_plans:
            new_mname = f"k1h_{orig_mname}"
            if new_mname not in cloned_meshes:
                cloned_meshes[new_mname] = clone_mesh_raw(mobj["raw"], new_mname, new_mat)
        return True

    for spr in sorted(k1_arch_props):
        mesh = spr_to_mesh.get(spr, "0")
        if not mesh or mesh == "0":
            continue
        if process_base_mesh(mesh):
            orig_no_spr = spr[4:]
            prop_mesh_remap[orig_no_spr] = f"k1h_{mesh}"
            prop_spr_remap[spr] = f"spr_k1h_{orig_no_spr}"

    for sh in sorted(k1_shells):
        if process_base_mesh(sh):
            indoor_shell_remap[sh] = f"k1h_{sh}"

    print(
        f"Plan: {len(needed_tex_jobs)} k1h_ DDS textures, {len(needed_mats)} k1h_ materials, "
        f"{len(cloned_meshes)} k1h_ meshes/LODs, {len(prop_spr_remap)} K1 arch props, "
        f"{len(indoor_shell_remap)} K1 indoor shells."
    )

    # 6. Recolor all target DDS textures in parallel
    jobs = [
        (new_tex, src_path, os.path.join(TEX_LAB, new_tex + ".dds"), bucket)
        for new_tex, (_orig_k, src_path, bucket) in sorted(needed_tex_jobs.items())
    ]
    qa_samples = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for new_tex, bucket, comp, tmp_in, tmp_out in ex.map(recolor_one_dds, jobs):
            qa_samples[new_tex] = (bucket, tmp_in, tmp_out)

    print(f"Encoded {len(jobs)} k1h_*.dds textures into {TEX_LAB}")

    # 7. Build QA Before/After Contact Sheet across all 7 buckets
    SHOWCASE = [
        ("k1h_wall3", "GRANITE: wall3 (Altdorf/Walls)"),
        ("k1h_stone_wall_9", "GRANITE_LIFTED: stone_wall_9"),
        ("k1h_new_brick_2", "GUADARRAMA GRANITE: new_brick_2"),
        ("k1h_new_brick_3", "GUADARRAMA GRANITE: new_brick_3"),
        ("k1h_roof_tiles", "BLACK_SLATE: roof_tiles"),
        ("k1h_roof_plates", "BLACK_SLATE: roof_plates"),
        ("k1h_new_roof_1", "BLACK_SLATE: new_roof_1"),
        ("k1h_roof_thatched", "WEATHERED_THATCH: roof_thatched"),
        ("k1h_stucco_4", "STUCCO_ASH: stucco_4"),
        ("k1h_planks", "DARK_TIMBER: planks"),
        ("k1h_tent", "TENT_HYBRID: canvas+wood (Awning)"),
        ("k1h_banner_greencross", "K1_GREEN_CROSS: qi_zhi_243"),
    ]
    CELL = 220
    PAD = 14
    HDR = 28
    COLS = 3  # each entry is a (Before | After) pair = 2*CELL wide
    ROWS = 4
    W = COLS * (CELL * 2 + PAD * 2) + PAD
    H = ROWS * (CELL + HDR + PAD) + PAD + 36
    sheet = Image.new("RGB", (W, H), (24, 26, 30))
    dr = ImageDraw.Draw(sheet)
    dr.text((PAD, 10), "K1 Herrerian + Late Gothic Batch Recolor QA (LEFT = Original | RIGHT = K1 k1h_* Recolored)", fill=(235, 240, 245))
    for i, (tk, label) in enumerate(SHOWCASE):
        if tk not in qa_samples:
            continue
        _b, tin, tout = qa_samples[tk]
        r_idx, c_idx = divmod(i, COLS)
        x0 = PAD + c_idx * (CELL * 2 + PAD * 2)
        y0 = 36 + PAD + r_idx * (CELL + HDR + PAD)
        dr.text((x0, y0), label, fill=(210, 220, 235))
        im_b = Image.open(tin).convert("RGB")
        im_a = Image.open(tout).convert("RGB")
        if tk == "k1h_banner_greencross":
            # Crop bottom-left qi_zhi_1 UV slot (0..150, 680..1024) & flip vertically to match hanging 3D!
            bw, bh = im_b.size
            crop_box = (0, int(bh * 0.66), int(bw * 0.145), bh)
            im_b = im_b.crop(crop_box).transpose(Image.FLIP_TOP_BOTTOM)
            im_a = im_a.crop(crop_box).transpose(Image.FLIP_TOP_BOTTOM)
        im_b = im_b.resize((CELL, CELL), Image.LANCZOS)
        im_a = im_a.resize((CELL, CELL), Image.LANCZOS)
        sheet.paste(im_b, (x0, y0 + HDR))
        sheet.paste(im_a, (x0 + CELL + 4, y0 + HDR))
        dr.rectangle((x0, y0 + HDR, x0 + CELL, y0 + HDR + CELL), outline=(90, 95, 105))
        dr.rectangle((x0 + CELL + 4, y0 + HDR, x0 + 2 * CELL + 4, y0 + HDR + CELL), outline=(110, 180, 130))
    sheet.save(QA_SHEET_OUT)
    print(f"Saved QA Contact Sheet: {QA_SHEET_OUT}")

    # Clean up /tmp pngs
    for _b, tin, tout in qa_samples.values():
        for fp in (tin, tout):
            if os.path.exists(fp):
                os.remove(fp)

    # 8. Build Resource/k1_herrerian_arch_mat.brf (texture FIRST, material SECOND!)
    tex_records = []
    for new_tex in sorted(needed_tex_jobs):
        orig_k = needed_tex_jobs[new_tex][0]
        flags = all_tex_flags.get(orig_k, 0)
        tex_records.append(pack_tag(new_tex + ".dds") + struct.pack("<I", flags))

    mat_records = []
    for new_mat in sorted(needed_mats):
        minfo, new_da, has_tangent = needed_mats[new_mat]
        mat_records.append(build_material_raw(new_mat, minfo, new_da, has_tangent))

    build_brf(OUT_MAT_BRF, [("texture", tex_records), ("material", mat_records)])
    print(f"Wrote {OUT_MAT_BRF}: {len(tex_records)} textures, {len(mat_records)} materials.")

    # 9. Build Resource/k1_herrerian_arch_geo.brf
    mesh_records = [cloned_meshes[k] for k in sorted(cloned_meshes)]
    build_brf(OUT_GEO_BRF, [("mesh", mesh_records)])
    print(f"Wrote {OUT_GEO_BRF}: {len(mesh_records)} cloned meshes/LODs.")

    # 10. Save manifest with exact per-scene awning removal rules (main axis / central plaza)
    manifest = {
        "k1_towns": sorted(K1_TOWNS),
        "protected_props": sorted(PROTECTED_PROPS),
        "texture_buckets": {k: v[2] for k, v in sorted(needed_tex_jobs.items())},
        "prop_mesh_remap": dict(sorted(prop_mesh_remap.items())),
        "prop_spr_remap": dict(sorted(prop_spr_remap.items())),
        "indoor_shell_remap": dict(sorted(indoor_shell_remap.items())),
        # Main-axis & central-plaza awnings removed per K1 spec v1.2;
        # side-street market awnings stay and are remapped via prop_spr_remap to dark-grey canvas!
        "awning_drop_boxes": {
            "scn_town_6_center.sco": [
                {"props": ["spr_awning_b"], "x": [235, 265], "y": [20, 200], "reason": "Toledo main axis"}
            ],
            "scn_town_6_walls.sco": [
                {"props": ["spr_stand_cloth"], "x": [230, 270], "y": [235, 250], "reason": "Toledo main gate approach"}
            ],
            "scn_town_16_center.sco": [
                {"props": ["spr_awning_c"], "x": [160, 205], "y": [205, 282], "reason": "Bamberg main street / central plaza"}
            ],
            "scn_town_16_walls.sco": [
                {"props": ["spr_awning_c"], "x": [160, 205], "y": [205, 282], "reason": "Bamberg main street / central plaza"}
            ],
        },
        "stats": {
            "textures": len(tex_records),
            "materials": len(mat_records),
            "meshes": len(mesh_records),
            "props": len(prop_spr_remap),
            "indoor_shells": len(indoor_shell_remap),
        },
    }
    with open(MANIFEST_OUT, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"Wrote {MANIFEST_OUT}")


if __name__ == "__main__":
    main()
