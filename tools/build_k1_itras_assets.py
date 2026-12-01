from pathlib import Path
#!/usr/bin/env python3
"""
Build & pack K1 City 2: Itras (town_7 / 伊特拉斯, Würzburg Marienberg + Old Main Bridge + 1576 Juliusspital):
  1. k1i_bishop_keep     (ported Sayazn pr_castle_keep_a -> Herrerian cold grey granite + steep black slate roof)
  2. k1i_bishop_tower    (ported Sayazn pr_castle_tower_a -> matching grey granite fortress tower)
  3. k1i_julius_cloister (ported Sayazn gondor_colonnade_1 -> 1576 Juliusspital grey stone cloister arcade + slate roof)
  4. 5 Unique Robed Granite Bridge Saints (unified Franconian grey granite, normalized ~3.5m heroic scale,
     ZERO statue_female_marble, ZERO ruined_man_statue):
       - k1i_saint_bishop   (S7: hinterlands_research_hall_statue mitred bishop)
       - k1i_saint_scholar  (S8: hinterlands_research_hall_statue_2 robed saint)
       - k1i_saint_monarch  (S5: town_statue robed sovereign saint)
       - k1i_saint_lady     (S2: lady_statue robed saintess on granite plinth)
       - k1i_saint_sentinel (S6: gondor_statue, strictly max 1 on bridge!)
  5. k1i_bridge_parapet  (10m Old-Main-Bridge carved grey granite parapet + recessed arch bay)
  6. k1i_via_crucis_shrine (2.75m Franconian granite Wayside Shrine / Bildstock for 14-station Via Crucis)
  7. k1i_penance_cross   (5.8m austere dark-iron & stepped granite Processional Cross for bare Penance Square)
  8. k1i_plague_bed      (1576 Juliusspital dark-oak monastic hospital bed w/ grey-linen mattress & dark wool blanket)

Outputs:
  - Textures/k1i_*.dds (100% full-mipmap DXT1 DDS)
  - Resource/k1_itras_mat.brf
  - Resource/k1_itras_geo.brf
"""
import math
import pathlib
import struct
import sys

import numpy as np
from PIL import Image

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
MODS_DIR = GAME_DIR / "Modules"
LAB_DIR = MODS_DIR / "SnS_remake"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(LAB_DIR / "tools"))
import fix_rigging_and_skin_shaders as frs
from build_k1_lasalle_assets import build_box_body_raw, desaturate_herrerian
from build_toledo_landmarks import ArchMesh, pack_tag, save_dds_full_mips, write_full_brf
from k4_upgrade_assets import make_mat_raw, make_tex_raw


def transform_mesh_raw(raw: bytes, new_name: str, new_mat: str, scale: float = 1.0, dz: float = 0.0) -> bytes:
    """Rename mesh, remap material, uniform-scale & Z-shift so base sits flush at Z=0."""
    o = 0
    nl = struct.unpack_from("<I", raw, o)[0]
    o += 4 + nl
    flags_bytes = raw[o : o + 4]
    o += 4
    ml = struct.unpack_from("<I", raw, o)[0]
    o += 4 + ml
    npos = struct.unpack_from("<I", raw, o)[0]
    o += 4
    buf = bytearray(npos * 12)
    for i in range(npos):
        x, y, z = struct.unpack_from("<3f", raw, o + i * 12)
        struct.pack_into("<3f", buf, i * 12, x * scale, y * scale, z * scale + dz)
    tail = raw[o + npos * 12 :]
    return pack_tag(new_name) + flags_bytes + pack_tag(new_mat) + struct.pack("<I", npos) + bytes(buf) + tail


def make_granite_dds(path: pathlib.Path, seed: int, base_rgb=(126, 128, 130), block_mode: bool = True):
    W, H = 512, 512
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    grain = rng.normal(0, 9.5, (H, W)) + np.sin(xx * 0.08 + yy * 0.04) * 7.0 + np.cos(yy * 0.14) * 5.0
    r = np.clip(base_rgb[0] + grain, 32, 210)
    g = np.clip(base_rgb[1] + grain, 34, 212)
    b = np.clip(base_rgb[2] + grain, 36, 216)
    if block_mode:
        mh = (yy % 64) < 3.0
        mv = ((xx + (np.floor(yy / 64) % 2) * 64) % 128) < 3.0
        m = mh | mv
        r[m] *= 0.56; g[m] *= 0.56; b[m] *= 0.56
    save_dds_full_mips(Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB"), path, comp="dxt1")


# ===========================================================================
# 1. Bishop's Fortress (pr_castle_keep_a + pr_castle_tower_a) & Juliusspital Cloister (gondor_colonnade_1)
# ===========================================================================
def build_sayazn_itras_architecture():
    say_res = MODS_DIR / "Sayazn（美化脸）" / "Resource"
    say_tex = MODS_DIR / "Sayazn（美化脸）" / "Textures"
    car_tex = MODS_DIR / "Carpathian Solid & Shade" / "Textures"

    tex_recs, mat_recs, meshes, bodies = [], [], [], []

    def emit(short: str, im: Image.Image):
        tname = f"k1i_{short}.dds"
        mname = f"k1i_mat_{short}"
        save_dds_full_mips(im, TEX_DIR / tname, comp="dxt1")
        tex_recs.append(make_tex_raw(tname))
        mat_recs.append(make_mat_raw(mname, 0, "standart_shader_nobump_nospec", f"k1i_{short}", spec_coef=8.0, sr=0.25, sg=0.25, sb=0.27))
        return mname

    # Shared Herrerian Würzburg material suite (cold grey granite, deep dark slate roof, aged oak)
    emit("stone", desaturate_herrerian(Image.open(say_tex / "new_brick_7.dds"), target_tint=(0.98, 0.99, 1.00), lum_scale=0.84, keep_sat=0.10))
    emit("slate", desaturate_herrerian(Image.open(say_tex / "new_roof_2.dds"), target_tint=(0.93, 0.96, 1.00), lum_scale=0.46, lum_bias=4.0, keep_sat=0.06))
    emit("planks", desaturate_herrerian(Image.open(car_tex / "planks.dds"), target_tint=(1.02, 0.96, 0.88), lum_scale=0.68, keep_sat=0.26))
    emit("detail", desaturate_herrerian(Image.open(say_tex / "new_building_details_3.dds"), lum_scale=0.78, keep_sat=0.14))
    emit("floor", desaturate_herrerian(Image.open(say_tex / "new_floor1.dds"), lum_scale=0.78, keep_sat=0.10))
    # Pale weathered Franconian limestone stucco for 1576 Juliusspital Cloister arches
    make_granite_dds(TEX_DIR / "k1i_cloister_stone.dds", seed=1576, base_rgb=(138, 138, 134), block_mode=True)
    tex_recs.append(make_tex_raw("k1i_cloister_stone.dds"))
    mat_recs.append(make_mat_raw("k1i_mat_cloister_stone", 0, "standart_shader_nobump_nospec", "k1i_cloister_stone", spec_coef=6.0, sr=0.24, sg=0.24, sb=0.24))

    mat_map_keep = {
        "planks": "k1i_mat_planks",
        "new_brick_7": "k1i_mat_stone",
        "new_roof_2": "k1i_mat_slate",
        "new_building_details_3": "k1i_mat_detail",
        "new_building_details": "k1i_mat_detail",
        "new_floor1": "k1i_mat_floor",
    }

    # Extract pr_castle_keep_a & pr_castle_tower_a from OSP_Italian_Props.brf
    secs = frs.parse_brf(str(say_res / "OSP_Italian_Props.brf"), stop_on_unknown=True)
    for st, recs in secs:
        if st != "mesh":
            continue
        for r in recs:
            nm = r["name"]
            if ".lod" in nm.lower():
                continue
            for src_pref, dst_pref in [("pr_castle_keep_a", "k1i_bishop_keep"), ("pr_castle_tower_a", "k1i_bishop_tower")]:
                if nm == src_pref or nm.startswith(src_pref + "."):
                    raw = r["raw"]
                    o = 4 + struct.unpack_from("<I", raw, 0)[0] + 4
                    ml = struct.unpack_from("<I", raw, o)[0]
                    old_mat = raw[o + 4 : o + 4 + ml].decode("latin1")
                    new_mat = mat_map_keep.get(old_mat, "k1i_mat_stone")
                    new_nm = nm.replace(src_pref, dst_pref, 1)
                    meshes.append(transform_mesh_raw(raw, new_nm, new_mat, scale=1.0))

    bodies.append(build_box_body_raw("bo_k1i_bishop_keep", -7.8, 7.8, -11.6, 11.6, -5.0, 26.5))
    bodies.append(build_box_body_raw("bo_k1i_bishop_tower", -6.1, 6.1, -5.8, 5.8, -5.5, 23.0))

    # Extract gondor_colonnade_1 from gondor_buildings_llew.brf -> 1576 Juliusspital Cloister Arcade!
    mat_map_col = {
        "roman_wall_plaster_red": "k1i_mat_stone",
        "stucco_3": "k1i_mat_cloister_stone",
        "new_roof_2": "k1i_mat_slate",
    }
    gsecs = frs.parse_brf(str(say_res / "gondor_buildings_llew.brf"), stop_on_unknown=True)
    for st, recs in gsecs:
        if st != "mesh":
            continue
        for r in recs:
            nm = r["name"]
            if (nm == "gondor_colonnade_1" or nm.startswith("gondor_colonnade_1.")) and ".lod" not in nm.lower():
                raw = r["raw"]
                o = 4 + struct.unpack_from("<I", raw, 0)[0] + 4
                ml = struct.unpack_from("<I", raw, o)[0]
                old_mat = raw[o + 4 : o + 4 + ml].decode("latin1")
                new_mat = mat_map_col.get(old_mat, "k1i_mat_cloister_stone")
                new_nm = nm.replace("gondor_colonnade_1", "k1i_julius_cloister", 1)
                meshes.append(transform_mesh_raw(raw, new_nm, new_mat, scale=1.0))
    # Leave arcade bay open to walk under; collide only on back wall + roof beam
    bb_col = build_box_body_raw("bo_k1i_julius_cloister", -6.3, 5.4, -2.2, -1.6, 0.0, 6.6)
    bodies.append(bb_col)

    print("  Built Bishop's Fortress (k1i_bishop_keep + k1i_bishop_tower) & 1576 Juliusspital Cloister (k1i_julius_cloister)")
    return tex_recs, mat_recs, meshes, bodies


# ===========================================================================
# 2. Five Unique Robed Franconian Granite Bridge Saints (S7, S8, S5, S2, S6)
# ===========================================================================
def build_bridge_saints():
    car_res = MODS_DIR / "Carpathian Solid & Shade" / "Resource"
    tex_recs, mat_recs, meshes, bodies = [], [], [], []

    # Unified cold weathered Franconian grey granite for ALL 5 Saints (zero marble/gold clashing!)
    make_granite_dds(TEX_DIR / "k1i_saint_granite.dds", seed=1473, base_rgb=(134, 136, 138), block_mode=False)
    tex_recs.append(make_tex_raw("k1i_saint_granite.dds"))
    mat_recs.append(make_mat_raw("k1i_mat_saint_granite", 0, "standart_shader_nobump_nospec", "k1i_saint_granite", spec_coef=10.0, sr=0.30, sg=0.30, sb=0.32))

    # Each entry: (dst_name, brf_path, src_prefix, target_height_m, add_plinth_h)
    specs = [
        ("k1i_saint_bishop",   car_res / "vn_Innistrad_dungeons.brf", "hinterlands_research_hall_statue",   3.75, 0.0),
        ("k1i_saint_scholar",  car_res / "vn_Innistrad_dungeons.brf", "hinterlands_research_hall_statue_2", 3.65, 0.0),
        ("k1i_saint_monarch",  car_res / "Town_buildings_a.brf",      "town_statue",                        3.70, 0.0),
        ("k1i_saint_lady",     car_res / "Innistrad_architecture.brf","lady_statue",                        2.25, 1.35),
        ("k1i_saint_sentinel", car_res / "vn_Innistrad_TLD.brf",      "gondor_statue",                      3.65, 0.0),
    ]

    for dst_nm, brf_p, src_pref, target_h, plinth_h in specs:
        secs = frs.parse_brf(str(brf_p), stop_on_unknown=True)
        parts = []
        zmin, zmax = 1e9, -1e9
        for st, recs in secs:
            if st != "mesh":
                continue
            for r in recs:
                nm = r["name"]
                if (nm == src_pref or nm.startswith(src_pref + ".")) and ".lod" not in nm.lower():
                    raw = r["raw"]
                    o = 4 + struct.unpack_from("<I", raw, 0)[0] + 4
                    o += 4 + struct.unpack_from("<I", raw, o)[0]
                    npos = struct.unpack_from("<I", raw, o)[0]; o += 4
                    for i in range(npos):
                        _, _, z = struct.unpack_from("<3f", raw, o + i * 12)
                        if z < zmin: zmin = z
                        if z > zmax: zmax = z
                    parts.append((nm, raw))
        assert parts, f"Missing saint mesh {src_pref} in {brf_p}"
        cur_h = max(zmax - zmin, 0.1)
        sc = target_h / cur_h
        dz = plinth_h - zmin * sc
        for idx, (nm, raw) in enumerate(parts):
            sub_nm = dst_nm if idx == 0 else f"{dst_nm}.{idx}"
            meshes.append(transform_mesh_raw(raw, sub_nm, "k1i_mat_saint_granite", scale=sc, dz=dz))
        # If statue has no pedestal (lady_statue), append a crisp stepped granite bridge plinth as submesh!
        if plinth_h > 0.1:
            pm = ArchMesh(tile_m=1.5)
            pm.add_box(-0.62, 0.62, -0.62, 0.62, 0.0, 0.25)
            pm.add_box(-0.50, 0.50, -0.50, 0.50, 0.25, plinth_h - 0.16)
            pm.add_box(-0.58, 0.58, -0.58, 0.58, plinth_h - 0.16, plinth_h + 0.02)
            meshes.append(pm.to_raw(f"{dst_nm}.{len(parts)}", "k1i_mat_saint_granite"))
        bodies.append(build_box_body_raw("bo_" + dst_nm, -0.68, 0.68, -0.68, 0.68, 0.0, target_h + plinth_h))

    print("  Built 5 unified Franconian granite Bridge Saints (S7 bishop, S8 scholar, S5 monarch, S2 lady, S6 sentinel)")
    return tex_recs, mat_recs, meshes, bodies


# ===========================================================================
# 3. Handcrafted Itras Signature Landmarks:
#    - Old-Main-Bridge Granite Parapet (k1i_bridge_parapet)
#    - 14-Station Via Crucis Wayside Shrine (k1i_via_crucis_shrine)
#    - Bare Penance Square Processional Cross (k1i_penance_cross)
#    - 1576 Juliusspital Wooden Plague Bed (k1i_plague_bed)
# ===========================================================================
def build_itras_handcrafted_landmarks():
    W, H = 512, 512
    bh = H // 4
    rng = np.random.default_rng(157609)
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:bh, 0:W].astype(np.float32)

    # Band 0: Cold weathered Franconian ashlar granite
    mh = (yy % 32) < 2.2
    mv = ((xx + (np.floor(yy / 32) % 2) * 32) % 64) < 2.2
    g0 = rng.normal(0, 7.0, (bh, W)) + np.sin(xx * 0.08) * 6.0
    r0 = np.clip(124 + g0, 48, 178); g0c = np.clip(126 + g0, 50, 180); b0 = np.clip(128 + g0, 52, 184)
    r0[mh | mv] *= 0.58; g0c[mh | mv] *= 0.58; b0[mh | mv] *= 0.58
    arr[0:bh] = np.stack([r0, g0c, b0], axis=-1).astype(np.uint8)

    # Band 1: Dark oxidized wrought-iron / weathered bronze relief (crosses & shrine icon)
    g1 = rng.normal(0, 5.0, (bh, W)) + np.sin(xx * 0.14) * 8.0
    arr[bh : 2 * bh] = np.stack([np.clip(44 + g1, 18, 76), np.clip(44 + g1, 18, 76), np.clip(48 + g1, 20, 82)], axis=-1).astype(np.uint8)

    # Band 2: Dark monastic seasoned oak planks (1576 plague bed frames)
    g2 = np.sin(xx * 0.22 + np.sin(yy * 0.08) * 2.0) * 10.0 + rng.normal(0, 4.5, (bh, W))
    arr[2 * bh : 3 * bh] = np.stack([np.clip(80 + g2, 34, 118), np.clip(58 + g2 * 0.8, 24, 88), np.clip(40 + g2 * 0.6, 16, 64)], axis=-1).astype(np.uint8)

    # Band 3: Rough unbleached grey-ivory monastic linen mattress & dark wool blanket
    weave = np.sin(xx * 0.8) * 5.0 + np.sin(yy * 0.8) * 5.0 + rng.normal(0, 5.0, (bh, W))
    blanket = yy > (bh * 0.58)
    r3 = np.where(blanket, np.clip(78 + weave, 42, 112), np.clip(182 + weave, 136, 212))
    g3 = np.where(blanket, np.clip(76 + weave, 40, 110), np.clip(176 + weave, 130, 206))
    b3 = np.where(blanket, np.clip(74 + weave, 38, 108), np.clip(164 + weave, 118, 194))
    arr[3 * bh : 4 * bh] = np.stack([r3, g3, b3], axis=-1).astype(np.uint8)

    save_dds_full_mips(Image.fromarray(arr, "RGB"), TEX_DIR / "k1i_landmarks.dds", comp="dxt1")
    tex_recs = [make_tex_raw("k1i_landmarks.dds")]
    mat_recs = [make_mat_raw("k1i_mat_landmarks", 0, "standart_shader_nobump_nospec", "k1i_landmarks", spec_coef=8.0, sr=0.28, sg=0.28, sb=0.30)]

    meshes, bodies = [], []

    # A. k1i_bridge_parapet: 9.0m Old-Main-Bridge heavy stone parapet wall w/ protruding triangular Saint piers!
    mp = ArchMesh(tile_m=1.0)
    # Main stone parapet wall (X in [-4.5, +4.5], Y in [-0.40, +0.40], Z in [-2.6, +1.15m])
    mp.add_box(-4.5, 4.5, -0.38, 0.38, -2.6, 1.05, band=0)
    mp.add_box(-4.6, 4.6, -0.46, 0.46, 1.05, 1.22, band=0)  # beveled coping cap
    # End masonry pier buttresses protruding down into the gorge!
    for px in (-4.1, 4.1):
        mp.add_box(px - 0.65, px + 0.65, -0.78, 0.78, -3.5, 1.32, band=0)
    meshes.append(mp.to_raw("k1i_bridge_parapet", "k1i_mat_landmarks"))
    bodies.append(build_box_body_raw("bo_k1i_bridge_parapet", -4.6, 4.6, -0.5, 0.5, -2.5, 1.25))

    # B. k1i_via_crucis_shrine: 2.75m Franconian granite Wayside Shrine (Bildstock — 14 Stations of the Cross!)
    ms = ArchMesh(tile_m=1.0)
    # Stepped granite base (Z=0..0.42)
    ms.add_box(-0.46, 0.46, -0.46, 0.46, -0.25, 0.22, band=0)
    ms.add_box(-0.34, 0.34, -0.34, 0.34, 0.22, 0.44, band=0)
    # Tapered octagonal granite shaft (Z=0.44..1.72)
    ms.add_cylinder(0.0, 0.0, 0.44, 1.72, 0.19, 0.145, segs=8, band=0)
    # Capital molding (Z=1.72..1.86)
    ms.add_box(-0.32, 0.32, -0.28, 0.28, 1.72, 1.86, band=0)
    # Carved granite tabernacle shrine housing w/ recessed dark-bronze crucifixion relief panel!
    ms.add_box(-0.30, 0.30, -0.24, 0.24, 1.86, 2.48, band=0)
    ms.add_box(-0.20, 0.20,  0.22, 0.27, 1.94, 2.40, band=1)  # Front dark bronze station relief plaque (+Y)
    ms.add_box(-0.20, 0.20, -0.27, -0.22, 1.94, 2.40, band=1) # Back relief plaque (-Y)
    # Gabled granite stone cap (Z=2.48..2.74)
    ms.add_frustum(0.0, 0.0, 2.48, 2.74, 0.36, 0.30, 0.08, 0.08, band=0)
    # Small dark-iron cross finial on peak (Z=2.74..3.12)
    ms.add_box(-0.025, 0.025, -0.025, 0.025, 2.72, 3.12, band=1)
    ms.add_box(-0.14,  0.14,  -0.025, 0.025, 2.94, 2.99, band=1)
    meshes.append(ms.to_raw("k1i_via_crucis_shrine", "k1i_mat_landmarks"))
    bodies.append(build_box_body_raw("bo_k1i_via_crucis_shrine", -0.45, 0.45, -0.45, 0.45, 0.0, 3.10))

    # C. k1i_penance_cross: 5.8m austere stepped granite & forged-iron Processional Cross (Penance Square focal point!)
    mc = ArchMesh(tile_m=1.0)
    # 3-tier octagonal stepped granite penitential plinth (Z=0..1.35)
    mc.add_cylinder(0.0, 0.0, -0.15, 0.32, 1.95, 1.95, segs=8, band=0)
    mc.add_cylinder(0.0, 0.0,  0.32, 0.64, 1.45, 1.45, segs=8, band=0)
    mc.add_cylinder(0.0, 0.0,  0.64, 1.38, 0.78, 0.62, segs=8, band=0)
    # Towering austere dark wrought-iron cross shaft & crossbar (Z=1.35..5.85m!)
    mc.add_box(-0.14, 0.14, -0.14, 0.14, 1.35, 5.85, band=1)
    mc.add_box(-1.35, 1.35, -0.12, 0.12, 4.35, 4.62, band=1)
    # Subtle bevelled iron finial caps on cross ends
    mc.add_box(-0.18, 0.18, -0.18, 0.18, 5.80, 5.95, band=1)
    mc.add_box(-1.42, -1.30, -0.16, 0.16, 4.31, 4.66, band=1)
    mc.add_box( 1.30,  1.42, -0.16, 0.16, 4.31, 4.66, band=1)
    meshes.append(mc.to_raw("k1i_penance_cross", "k1i_mat_landmarks"))
    bodies.append(build_box_body_raw("bo_k1i_penance_cross", -1.85, 1.85, -1.85, 1.85, 0.0, 5.85))

    # D. k1i_plague_bed: 1576 Juliusspital dark-oak monastic wooden plague bed (2.1m x 0.95m x 0.95m)
    mb = ArchMesh(tile_m=1.0)
    # 4 oak corner posts & head/foot boards (Band 2)
    for px in (-0.98, 0.98):
        for py in (-0.44, 0.44):
            mb.add_box(px - 0.045, px + 0.045, py - 0.045, py + 0.045, 0.0, 0.92 if px < 0 else 0.74, band=2)
    mb.add_box(-1.01, -0.94, -0.44, 0.44, 0.36, 0.88, band=2)  # Headboard
    mb.add_box( 0.94,  1.01, -0.44, 0.44, 0.36, 0.68, band=2)  # Footboard
    mb.add_box(-0.96,  0.96, -0.46, -0.40, 0.32, 0.46, band=2) # Side rails
    mb.add_box(-0.96,  0.96,  0.40,  0.46, 0.32, 0.46, band=2)
    # Pale linen mattress + folded dark grey wool hospital blanket (Band 3)
    mb.add_box(-0.92, 0.92, -0.40, 0.40, 0.38, 0.56, band=3)
    # Pillow bolster at headboard
    mb.add_box(-0.88, -0.58, -0.34, 0.34, 0.54, 0.66, band=3)
    meshes.append(mb.to_raw("k1i_plague_bed", "k1i_mat_landmarks"))
    bodies.append(build_box_body_raw("bo_k1i_plague_bed", -1.02, 1.02, -0.48, 0.48, 0.0, 0.92))

    print("  Built Itras handcrafted landmarks: k1i_bridge_parapet, k1i_via_crucis_shrine, k1i_penance_cross, k1i_plague_bed")
    return tex_recs, mat_recs, meshes, bodies


def main():
    print("=== Building K1 City 2: Itras (town_7 / Würzburg) Landmarks & Saints ===")
    all_tex, all_mat, all_mesh, all_body = [], [], [], []
    for builder in (build_sayazn_itras_architecture, build_bridge_saints, build_itras_handcrafted_landmarks):
        t, ma, me, bo = builder()
        all_tex.extend(t); all_mat.extend(ma); all_mesh.extend(me); all_body.extend(bo)

    write_full_brf(RES_DIR / "k1_itras_mat.brf", [("texture", all_tex), ("material", all_mat)])
    write_full_brf(RES_DIR / "k1_itras_geo.brf", [("mesh", all_mesh), ("body", all_body)])
    print(f"Wrote k1_itras_mat.brf ({len(all_tex)} tex, {len(all_mat)} mat) & k1_itras_geo.brf ({len(all_mesh)} meshes, {len(all_body)} bodies)")


if __name__ == "__main__":
    main()
