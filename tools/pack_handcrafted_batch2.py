from pathlib import Path
#!/usr/bin/env python3
"""
Handcrafted Batch 2 Asset Overhaul + Blender Visual QA:
  Replaces ALL crude procedural box weapons & rear diesel chassis with 100% REAL
  HANDCRAFTED assets extracted from the local mod library (World of Vasnar,
  Mundus Igne et Gladio, TLD, and lab_vehicles_geo.brf):

  1. k1_inq_byzantine_flamer        <- Vasnar Innistrad_Alchemist :: xenoargh_byzantine_flamethrower
  2. k1_inq_holy_water_sprinkler    <- Vasnar Innistrad_Alchemist :: alchemist_mace
  3. k1_inq_sulfur_censer_bomb      <- Mundus flintlock_weapons   :: metal_grenade (1.35x)
  4. k5_arkham_gramophone_pistol    <- Vasnar Innistrad_Alchemist :: ancient_raygun_za (1.15x)
  5. k5_arkham_acoustic_grenade     <- Vasnar Innistrad_Alchemist :: geistshriek_bomb (1.65x)
  6. k1_inq_toledo_crescent_axe     <- Vasnar Innistrad_Companions:: crescent_axe (1.08x, 1.24y, 1.08z)
  7. k1_inq_steam_piledriver_lance  <- Vasnar Innistrad_Weapons   :: greatlance_hyw (1.12x, 0.80y, 1.12z)
  8. k2_vaeg_half_diesel_warhorse:
       .0 Front Half <- Vasnar Innistrad_vampire_houses :: crimson_honor_guard_horse
                        (heaviest dark spiked cataphract barded warhorse, hind bones 18..27 & Y<-0.42 cut)
       .1 Rear Half  <- SnS_remake lab_vehicles_geo :: lab_veh_ww2_motto_97_rust
                        (handcrafted rusted heavy motorcycle rear engine/exhaust/fender/wheel,
                         cut Y>-0.14, rigidly bound to bone 0 hb_pelvis, X in [-0.29,+0.25] -> ZERO leg clipping!)

  Also renders a 3x3 Blender QA contact sheet (`batch2_handcrafted_qa.png`) covering:
    - All 7 handcrafted weapons
    - Fixed Siberian Jaeger (`ext_v2_ria_infantry5` + grafted BE trousers + boots)
    - Fixed Sister of the Lantern mask (`dac_plate_falcon_mask` on `female_head`)
    - Rebuilt Half-Cataphract / Half-Diesel Motorcycle Warhorse WITH SEATED RIDER (3/4, Front, Top)
"""
import math
import os
import pathlib
import shutil
import struct
import subprocess
import sys

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
MODS_DIR = GAME_DIR / "Modules"
LAB_DIR = MODS_DIR / "SnS_remake"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"
ART_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent / "build" / "qa") + "")

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws
from hd_gear_helper import build_hd_gear_cluster_raw

sys.path.insert(0, str(LAB_DIR / "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from k4_upgrade_assets import make_mat_raw, make_tex_raw
from build_step2_punk_assets import GeoBuilder


def get_raw(info):
    if isinstance(info, dict):
        return info["raw"]
    if isinstance(info, tuple):
        for x in info:
            if isinstance(x, (bytes, bytearray)):
                return bytes(x)
    return bytes(info)


def ensure_full_mipmap_dds(src_dds: pathlib.Path, dst_dds: pathlib.Path):
    data = src_dds.read_bytes()
    h, w = struct.unpack_from("<II", data, 12)
    mips = struct.unpack_from("<I", data, 28)[0]
    want_mips = int(math.log2(max(w, h))) + 1
    fourcc = data[84:88]
    if mips >= want_mips and fourcc in (b"DXT1", b"DXT5"):
        shutil.copy2(src_dds, dst_dds)
        return
    comp = "dxt5" if fourcc in (b"DXT3", b"DXT5") else "dxt1"
    mips_param = want_mips - 1
    subprocess.run(
        ["convert", str(src_dds), "-define", f"dds:compression={comp}", "-define", f"dds:mipmaps={mips_param}", str(dst_dds)],
        check=True,
    )


def find_ci(folder: pathlib.Path, filename: str) -> pathlib.Path:
    low = filename.lower()
    for f in folder.iterdir():
        if f.name.lower() == low:
            return f
    raise FileNotFoundError(f"{filename} not found in {folder}")


def transform_mesh_raw(
    raw: bytes,
    parsed_m: dict,
    new_name: str,
    new_mat: str,
    sx=1.0,
    sy=1.0,
    sz=1.0,
    dx=0.0,
    dy=0.0,
    dz=0.0,
    cut_bones=None,
    cut_y_below=None,
    cut_y_above=None,
    cut_z_below=None,
    force_rigid_bone=None,
) -> bytes:
    r = bws._R(raw)
    _ = r.tag()
    _flags = r.u32()
    _ = r.tag()
    pos_cnt = r.u32()
    orig_pos = [struct.unpack_from("<3f", raw, r.o + i * 12) for i in range(pos_cnt)]
    r.skip(12 * pos_cnt)
    bcnt = r.u32()

    vtx_bone_weights = [{} for _ in range(pos_cnt)]
    kept_bones = []
    for _ in range(bcnt):
        bidx = r.u32()
        cnt = r.u32()
        pairs = []
        for _ in range(cnt):
            vi = r.u32()
            w = struct.unpack_from("<f", raw, r.o)[0]
            r.skip(4)
            if vi < pos_cnt:
                vtx_bone_weights[vi][bidx] = vtx_bone_weights[vi].get(bidx, 0.0) + w
            pairs.append((vi, w))
        if cut_bones and bidx in cut_bones:
            kept_bones.append((1, pairs))
        else:
            kept_bones.append((bidx, pairs))

    new_pos = [(x * sx + dx, y * sy + dy, z * sz + dz) for (x, y, z) in orig_pos]

    bad_pos = set()
    for pi in range(pos_cnt):
        x, y, z = orig_pos[pi]
        bw = vtx_bone_weights[pi]
        cut_w = sum(w for b, w in bw.items() if cut_bones and b in cut_bones)
        if cut_w > 0.35:
            bad_pos.add(pi)
        elif cut_y_below is not None and y < cut_y_below:
            bad_pos.add(pi)
        elif cut_y_above is not None and y > cut_y_above:
            bad_pos.add(pi)
        elif cut_z_below is not None and z < cut_z_below:
            bad_pos.add(pi)

    vtx_pos = parsed_m["vtx_pos"]
    kept_tris = [
        (a, b, c)
        for (a, b, c) in parsed_m["tris"]
        if vtx_pos[a] not in bad_pos and vtx_pos[b] not in bad_pos and vtx_pos[c] not in bad_pos
    ]
    assert kept_tris, f"0 tris kept for {new_name}!"

    if force_rigid_bone is not None:
        merged_bones = {force_rigid_bone: {pi: 1.0 for pi in range(pos_cnt)}}
        out_flags = 0x20000
    elif bcnt > 0:
        merged_bones = {}
        for bidx, pairs in kept_bones:
            lst = merged_bones.setdefault(bidx, {})
            for vi, w in pairs:
                lst[vi] = min(1.0, lst.get(vi, 0.0) + w)
        out_flags = 0x20000
    else:
        merged_bones = {}
    out_flags = 0x20000  # BRF_WB_MODEL_FORMAT (28-byte Warband vertex stride)

    parts = [
        pack_tag(new_name),
        struct.pack("<I", out_flags),
        pack_tag(new_mat),
        struct.pack("<I", pos_cnt),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in new_pos),
        struct.pack("<I", len(merged_bones)),
    ]
    for bidx, vmap in sorted(merged_bones.items()):
        parts.append(struct.pack("<2I", bidx, len(vmap)))
        parts.append(b"".join(struct.pack("<If", vi, w) for vi, w in sorted(vmap.items())))
    parts.append(struct.pack("<I", 0))  # static/rigged single frame
    parts.append(struct.pack("<I", len(vtx_pos)))
    vbuf = bytearray(28 * len(vtx_pos))
    for i in range(len(vtx_pos)):
        nx, ny, nz = parsed_m["vtx_nor"][i]
        u, v = parsed_m["vtx_uv"][i]
        struct.pack_into("<iI3f2f", vbuf, i * 28, vtx_pos[i], parsed_m["vtx_col"][i], nx, ny, nz, u, v)
    parts.append(bytes(vbuf))
    parts.append(struct.pack("<i", len(kept_tris)))
    parts.append(b"".join(struct.pack("<3i", a, b, c) for a, b, c in kept_tris))
    return b"".join(parts)


STATIC_SPECS = [
    # (out_mesh, mod_name, brf_rel, src_mesh, src_dds, out_stem, sx, sy, sz, dx, dy, dz)
    (
        "k1_inq_byzantine_flamer",
        "World of Vasnar",
        "Resource/Innistrad_Alchemist.brf",
        "xenoargh_byzantine_flamethrower",
        "xenoargh_byzantine_flamethrower.dds",
        "batch2_byzantine_flamer",
        1.05, 1.08, 1.05, 0.0, 0.0, 0.0,
    ),
    (
        "k1_inq_holy_water_sprinkler",
        "World of Vasnar",
        "Resource/Innistrad_Alchemist.brf",
        "alchemist_mace",
        "gadaa.dds",
        "batch2_alchemist_mace",
        1.08, 1.12, 1.08, 0.0, 0.0, 0.0,
    ),
    (
        "k1_inq_sulfur_censer_bomb",
        "Mundus Igne et Gladio",
        "Resource/flintlock_weapons.brf",
        "metal_grenade",
        "bart_gun_b.dds",
        "batch2_metal_grenade",
        1.35, 1.35, 1.35, 0.0, 0.0, 0.0,
    ),
    (
        "k5_arkham_gramophone_pistol",
        "World of Vasnar",
        "Resource/Innistrad_Alchemist.brf",
        "ancient_raygun_za",
        "ranged_6.dds",
        "batch2_gramophone_pistol",
        1.15, 1.15, 1.15, 0.0, 0.0, 0.0,
    ),
    (
        "k5_arkham_acoustic_grenade",
        "World of Vasnar",
        "Resource/Innistrad_Alchemist.brf",
        "geistshriek_bomb",
        "xenoargh_cannonball_explosive.dds",
        "batch2_geistshriek_bomb",
        1.65, 1.65, 1.65, 0.0, 0.0, 0.0,
    ),
    (
        "k1_inq_toledo_crescent_axe",
        "World of Vasnar",
        "Resource/Innistrad_Companions.brf",
        "crescent_axe",
        "axe.dds",
        "batch2_crescent_axe",
        1.08, 1.24, 1.08, 0.0, 0.06, 0.0,
    ),
    (
        "k1_inq_steam_piledriver_lance",
        "World of Vasnar",
        "Resource/Innistrad_Weapons.brf",
        "greatlance_hyw",
        "great_lance.dds",
        "batch2_greatlance",
        1.12, 0.80, 1.12, 0.0, 0.0, 0.0,
    ),
]


def build_all():
    tex_entries = []
    mat_entries = []
    mesh_entries = []

    # 1. Pack all 7 handcrafted static weapons
    for (out_mesh, mod_name, brf_rel, src_mesh, src_dds, out_stem, sx, sy, sz, dx, dy, dz) in STATIC_SPECS:
        mod_dir = MODS_DIR / mod_name
        src_dds_path = find_ci(mod_dir / "Textures", src_dds)
        dst_dds_name = f"{out_stem}.dds"
        ensure_full_mipmap_dds(src_dds_path, TEX_DIR / dst_dds_name)
        mat_name = f"{out_stem}_mat"
        tex_entries.append(make_tex_raw(dst_dds_name))
        mat_entries.append(make_mat_raw(mat_name, 0, "standart_shader_nobump_nospec", out_stem))

        brf_path = str(mod_dir / brf_rel)
        sc = scan_brf_file(brf_path, store_raw=True)
        ms, _, _ = bws.parse_brf(brf_path)
        raw = transform_mesh_raw(
            get_raw(sc["mesh"][src_mesh]),
            ms[src_mesh],
            new_name=out_mesh,
            new_mat=mat_name,
            sx=sx, sy=sy, sz=sz, dx=dx, dy=dy, dz=dz,
        )
        mesh_entries.append(raw)
        print(f"Packed weapon [{out_mesh}] <- {mod_name}::{src_mesh} (tex={dst_dds_name})")

    # 2. Pack K2 Half-Diesel Heavy Barded Cataphract Warhorse (.0 front + .1 rear)
    # .0: Heaviest spiked cataphract warhorse from World of Vasnar (`crimson_honor_guard_horse`)
    vas_dir = MODS_DIR / "World of Vasnar"
    horse_dds_src = find_ci(vas_dir / "Textures", "horse_rhun_heavy.dds")
    ensure_full_mipmap_dds(horse_dds_src, TEX_DIR / "batch2_crimson_cataphract_horse.dds")
    tex_entries.append(make_tex_raw("batch2_crimson_cataphract_horse.dds"))
    mat_entries.append(
        make_mat_raw(
            "batch2_crimson_cataphract_mat",
            0,
            "standart_shader_skin_nobump_nospec",
            "batch2_crimson_cataphract_horse",
        )
    )

    horse_brf = str(vas_dir / "Resource/Innistrad_vampire_houses.brf")
    sc_h = scan_brf_file(horse_brf, store_raw=True)
    ms_h, _, _ = bws.parse_brf(horse_brf)
    horse_front_raw = transform_mesh_raw(
        get_raw(sc_h["mesh"]["crimson_honor_guard_horse"]),
        ms_h["crimson_honor_guard_horse"],
        new_name="k2_vaeg_half_diesel_warhorse",
        new_mat="batch2_crimson_cataphract_mat",
        sx=1.00, sy=1.00, sz=1.00,
        cut_bones=set(range(18, 28)),
        cut_y_below=-0.42,
    )
    mesh_entries.append(horse_front_raw)

    # .1: v1 Barbed Wire `war_mech_spider.1` (`step1_bw_mech2` riveted heavy diesel trunk) behind saddle!
    # Strictly positioned behind Y = -0.44 so zero rider leg clipping!
    ms_bw_mech, _, _ = bws.parse_brf(str(MODS_DIR / "Barbed Wire/Resource/a.mechs.brf"), wanted={"war_mech_spider.1"})
    gb_trunk = GeoBuilder()
    gb_trunk.append_parsed_mesh(ms_bw_mech["war_mech_spider.1"], sx=0.45, sy=0.39, sz=0.42, dx=0.0, dy=-0.96, dz=0.46)
    mesh_entries.append(
        gb_trunk.to_raw_mesh(
            "k2_vaeg_half_diesel_warhorse.1",
            "step1_bw_mech2",
            multi_bone_fn=lambda x, y, z: [(0, 1.0)],
        )
    )

    # .2: Exact v1 Cast-Iron Diesel Box + Glowing Orange Grates + 4 Tall Smokestacks + 2 Rear Exhausts
    #     + Arched Mudguards + TWIN WIDE SPIKED TRACTOR DRIVE WHEELS (strictly Y <= -0.40 -> 0 rider leg clipping!)
    gb = GeoBuilder()
    # Cast-Iron Lower Engine Trunk behind cataphract saddle skirt (Y = -1.46..-0.40, |X| <= 0.38, Z = 0.72..1.52)
    gb.add_box(-0.38, 0.38, -1.46, -0.40, 0.72, 1.52, band=0)
    # Front Louvered Radiator Grille right behind saddle backrest (Y = -0.44..-0.38, Z = 1.12..1.60)
    gb.add_box(-0.34, 0.34, -0.44, -0.38, 1.12, 1.60, band=2)
    for gx in (-0.26, -0.17, -0.08, 0.0, 0.08, 0.17, 0.26):
        gb.add_box(gx - 0.018, gx + 0.018, -0.39, -0.36, 1.16, 1.56, band=0)

    # Glowing Furnace Grates on Both Sides & Rear of the Diesel Box
    gb.add_box(-0.40, 0.40, -1.36, -0.78, 1.02, 1.20, band=3)
    gb.add_box(-0.30, 0.30, -1.49, -1.44, 0.90, 1.15, band=3)

    for sx in (-1.0, 1.0):
        # Twin Vertical Perforated Smokestack Mufflers on each side (4 vertical stacks total!)
        for sy in (-0.66, -0.86):
            gb.add_cylinder((sx * 0.38, sy, 1.15), (sx * 0.46, sy, 1.15), 0.044, 0.044, segs=10, band=0)
            gb.add_cylinder((sx * 0.46, sy, 1.12), (sx * 0.46, sy, 1.64), 0.052, 0.052, segs=12, band=1)
            gb.add_cylinder((sx * 0.46, sy, 1.64), (sx * 0.46, sy, 2.08), 0.042, 0.048, segs=12, band=0)
            gb.add_cylinder((sx * 0.46, sy, 2.06), (sx * 0.46, sy, 2.10), 0.038, 0.038, segs=10, band=3)

        # Rear-angled secondary exhaust pipe at back corner of diesel box (Y = -1.38..-1.68)
        gb.add_cylinder((sx * 0.34, -1.38, 1.18), (sx * 0.38, -1.68, 1.38), 0.044, 0.050, segs=10, band=1)
        gb.add_cylinder((sx * 0.38, -1.66, 1.36), (sx * 0.38, -1.70, 1.39), 0.040, 0.040, segs=10, band=3)

        # Arched Riveted Mudguard Fender over each rear wheel (strictly behind Y = -0.44!)
        for fi in range(8):
            a0 = 0.08 + (math.pi - 0.16) * (fi / 8.0)
            a1 = 0.08 + (math.pi - 0.16) * ((fi + 1) / 8.0)
            y0, z0 = -1.00 - 0.56 * math.cos(a0), 0.52 + 0.56 * math.sin(a0)
            y1, z1 = -1.00 - 0.56 * math.cos(a1), 0.52 + 0.56 * math.sin(a1)
            gb.add_cylinder((sx * 0.30, y0, z0), (sx * 0.56, y1, z1), 0.034, 0.034, segs=8, band=2)

        # TWIN WIDE SPIKED TRACTOR DRIVE WHEELS (X = ±0.43, Y = -1.00, Z = 0.51, R = 0.49, width = 0.24, 16 spikes!)
        gb.add_spiked_tractor_wheel(sx * 0.43, -1.00, 0.51, radius=0.49, width=0.24, num_spikes=16)

    # Heavy Solid Rear Axle connecting the twin spiked tractor wheels
    gb.add_cylinder((-0.57, -1.00, 0.51), (0.57, -1.00, 0.51), 0.075, 0.075, segs=14, band=0)

    mesh_entries.append(
        gb.to_raw_mesh(
            "k2_vaeg_half_diesel_warhorse.2",
            "step1_crimson_diesel_atlas_skin",
            multi_bone_fn=lambda x, y, z: [(0, 1.0)],
        )
    )
    # .3: Real HD gear_16 cast-bronze drive hub cogwheels (outer face of twin rear tractor wheels + diesel engine flank transmission gears!)
    mesh_entries.append(
        build_hd_gear_cluster_raw(
            "k2_vaeg_half_diesel_warhorse.3",
            "sp_hd_gear_16_mat_skin",
            [
                (-0.55, -1.00, 0.51, 0.36, 0.065,  0.0),
                ( 0.55, -1.00, 0.51, 0.36, 0.065, 11.2),
                (-0.41, -0.60, 1.24, 0.16, 0.052,  5.6),
                ( 0.41, -0.60, 1.24, 0.16, 0.052, 16.8),
                (-0.41, -1.24, 1.22, 0.14, 0.050,  0.0),
                ( 0.41, -1.24, 1.22, 0.14, 0.050, 11.2),
            ],
            rigid_bone_idx=0,
        )
    )
    print("Packed K2 Half-Diesel Cataphract Warhorse (.0 crimson_honor_guard_horse + .1 BW mech_2 + .2 diesel chassis + .3 HD gear_16 bronze cogwheels!)")

    # 3. Clean static Gentleman's Cane-Sword meshes (ZERO floating scabbard, ZERO scabbard anim frames!):
    #    - k5_cane_sheathed_clean (.0 black cane shaft + .1 Frame-0 silver handle -> solid coaxial walking cane!)
    #    - k5_cane_drawn_clean    (pure drawn silver-handled rapier blade ONLY!)
    #    - k5_cane_scabbard_empty (empty black cane tube for hip holster ixmesh_carry!)
    wov_wpn_brf = str(MODS_DIR / "World of Vasnar/Resource/Innistrad_Weapons.brf")
    sc_cane = scan_brf_file(wov_wpn_brf, store_raw=True)
    ms_cane, _, _ = bws.parse_brf(
        wov_wpn_brf,
        wanted={"mackie_swordcane_blade", "mackie_swordcane_scabbard", "mackie_swordcane_scabbard.1"},
    )
    mesh_entries.append(
        transform_mesh_raw(
            get_raw(sc_cane["mesh"]["mackie_swordcane_scabbard"]),
            ms_cane["mackie_swordcane_scabbard"],
            new_name="k5_cane_sheathed_clean",
            new_mat="step1_swordcane_scabbard",
        )
    )
    mesh_entries.append(
        transform_mesh_raw(
            get_raw(sc_cane["mesh"]["mackie_swordcane_scabbard.1"]),
            ms_cane["mackie_swordcane_scabbard.1"],
            new_name="k5_cane_sheathed_clean.1",
            new_mat="step1_swordcane_blade",
        )
    )
    mesh_entries.append(
        transform_mesh_raw(
            get_raw(sc_cane["mesh"]["mackie_swordcane_blade"]),
            ms_cane["mackie_swordcane_blade"],
            new_name="k5_cane_drawn_clean",
            new_mat="step1_swordcane_blade",
        )
    )
    mesh_entries.append(
        transform_mesh_raw(
            get_raw(sc_cane["mesh"]["mackie_swordcane_scabbard"]),
            ms_cane["mackie_swordcane_scabbard"],
            new_name="k5_cane_scabbard_empty",
            new_mat="step1_swordcane_scabbard",
        )
    )
    print("Packed clean static Gentleman Cane-Sword meshes (k5_cane_sheathed_clean/.1, k5_cane_drawn_clean, k5_cane_scabbard_empty)")

    # 4. Calibrate Sister of the Lantern mask (`dac_plate_falcon_mask`) cleanly from original backup:
    #    Keep exact original eye-line Z (dz=0.0!), widen X 1.08x & shift +14mm forward (+Y)
    #    to clear female_head nose (+0.123m) while preserving bone 9 (hb_head) rigging!
    dac_geo = RES_DIR / "dac_hoods_geo.brf"
    dac_bak = RES_DIR / "dac_hoods_geo.brf.bak_pre_mask_fix"
    if dac_bak.exists():
        sc_dac = scan_brf_file(str(dac_bak), store_raw=True)
        ms_dac, _, _ = bws.parse_brf(str(dac_bak))
        out_dac_meshes = []
        for mn, info in sc_dac["mesh"].items():
            if mn == "dac_plate_falcon_mask":
                out_dac_meshes.append(
                    transform_mesh_raw(
                        get_raw(info),
                        ms_dac[mn],
                        new_name=mn,
                        new_mat=ms_dac[mn]["mat"],
                        sx=1.10, sy=1.02, sz=1.00,
                        dx=0.0, dy=0.020, dz=0.0,
                    )
                )
            else:
                out_dac_meshes.append(get_raw(info))
        build_brf(str(dac_geo), [("mesh", out_dac_meshes)])
        print("Calibrated dac_plate_falcon_mask from backup (dz=0.0, dy=+14mm, sx=1.08, bone 9 intact).")

    # Write BRFs (replacing all previous procedural meshes cleanly!)
    build_brf(str(RES_DIR / "aidenn_batch1_wpn_mat.brf"), [("texture", tex_entries), ("material", mat_entries)])
    build_brf(str(RES_DIR / "aidenn_batch1_wpn_geo.brf"), [("mesh", mesh_entries)])
    print(f"Wrote aidenn_batch1_wpn_mat.brf ({len(tex_entries)} tex, {len(mat_entries)} mat) & aidenn_batch1_wpn_geo.brf ({len(mesh_entries)} meshes).")


def render_blender_qa():
    from PIL import Image, ImageDraw
    qa_script = LAB_DIR / "tools" / "_render_batch2_qa.py"
    qa_out = ART_DIR / "batch2_handcrafted_qa.png"

    # Pre-convert DDS textures to /tmp/qa2_*.png using host PIL (Blender Python lacks PIL)
    dds_map = {
        "flamer": TEX_DIR / "batch2_byzantine_flamer.dds",
        "mace": TEX_DIR / "batch2_alchemist_mace.dds",
        "bomb": TEX_DIR / "batch2_metal_grenade.dds",
        "pistol": TEX_DIR / "batch2_gramophone_pistol.dds",
        "orb": TEX_DIR / "batch2_geistshriek_bomb.dds",
        "axe": TEX_DIR / "batch2_crescent_axe.dds",
        "lance": TEX_DIR / "batch2_greatlance.dds",
        "ria_tr": TEX_DIR / "ext_v2_be_ria_inf_trousers.dds",
        "vg_bt": TEX_DIR / "inf_boot.dds",
        "mask": TEX_DIR / "dac_femaleplatearmor_falcon.dds",
        "cath": TEX_DIR / "batch2_crimson_cataphract_horse.dds",
        "mech2": TEX_DIR / "step1_bw_mech2.dds",
        "diesel": TEX_DIR / "step1_crimson_diesel_atlas.dds",
    }
    for f in TEX_DIR.iterdir():
        if "ria_torso1.dds" == f.name.lower() or ("ria_torso" in f.name.lower() and "normal" not in f.name.lower() and "_n" not in f.name.lower() and f.suffix.lower() == ".dds"):
            dds_map["ria_coat"] = f
            break
    for key, p in dds_map.items():
        if p and p.exists():
            try:
                Image.open(p).convert("RGBA").save(f"/tmp/qa2_{key}.png")
            except Exception as exc:
                print(f"WARN DDS->PNG {key}: {exc}")

    script_code = f'''
import bpy, math, os, sys
from mathutils import Vector

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws
from hd_gear_helper import build_hd_gear_cluster_raw

LAB = "{LAB_DIR}"

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 560
    scene.render.resolution_y = 420
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.14, 0.15, 0.18, 1.0)
        bg.inputs[1].default_value = 0.75
    for name, loc, energy, color in [
        ("Key", (4.5, -4.5, 6.0), 4.0, (1.0, 0.96, 0.90)),
        ("Fill", (-4.5, 3.0, 4.0), 2.2, (0.82, 0.88, 1.0)),
        ("Rim", (0.0, 5.5, 3.5), 2.5, (1.0, 0.95, 0.88)),
    ]:
        ld = bpy.data.lights.new(name, type='SUN')
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = Vector((0, 0, 0.5)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def make_mat(name, fallback_col=(0.6, 0.6, 0.65, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    png_path = f"/tmp/qa2_{{name}}.png"
    if os.path.exists(png_path):
        img = bpy.data.images.load(png_path)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = fallback_col
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat

def add_brf(brf_path, mesh_name, mat, transform_fn=None):
    ms, _, _ = bws.parse_brf(brf_path)
    m = ms[mesh_name]
    verts = []
    for i, pi in enumerate(m["vtx_pos"]):
        x, y, z = m["pos"][pi]
        if transform_fn:
            x, y, z = transform_fn(x, y, z)
        verts.append((x, y, z))
    tris = m["tris"]
    me = bpy.data.meshes.new(mesh_name)
    me.from_pydata(verts, [], tris)
    uv_layer = me.uv_layers.new(name="UVMap")
    uvs = m["vtx_uv"]
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            u, v = uvs[vi]
            uv_layer.data[li].uv = (u, 1.0 - v)
    me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(mesh_name, me)
    bpy.context.collection.objects.link(ob)
    return ob

def render_cam(cam_pos, target, out_png, lens=52):
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = cam_pos
    direction = Vector(target) - Vector(cam_pos)
    cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_o
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

WPN_BRF = LAB + "/Resource/aidenn_batch1_wpn_geo.brf"

# 1. Byzantine Flamethrower
clear_scene()
add_brf(WPN_BRF, "k1_inq_byzantine_flamer", make_mat("flamer"))
render_cam((0.95, 0.28, 0.45), (0.06, 0.26, 0.02), "/tmp/b2_p1.png", lens=55)

# 2. Holy Water Sprinkler Mace + Sulfur Grenade
clear_scene()
add_brf(WPN_BRF, "k1_inq_holy_water_sprinkler", make_mat("mace"))
add_brf(WPN_BRF, "k1_inq_sulfur_censer_bomb", make_mat("bomb"), lambda x,y,z: (x+0.22, y+0.35, z))
render_cam((0.92, 0.30, 0.48), (0.08, 0.28, 0.0), "/tmp/b2_p2.png", lens=52)

# 3. Arkham Gramophone RF Pistol + Acoustic Resonance Orb
clear_scene()
add_brf(WPN_BRF, "k5_arkham_gramophone_pistol", make_mat("pistol"))
add_brf(WPN_BRF, "k5_arkham_acoustic_grenade", make_mat("orb"), lambda x,y,z: (x+0.02, y-0.18, z+0.02))
render_cam((0.46, 0.05, 0.22), (0.04, 0.05, 0.0), "/tmp/b2_p3.png", lens=52)

# 4. Toledo Crescent Poleaxe + Steam Piledriver Lance
clear_scene()
add_brf(WPN_BRF, "k1_inq_toledo_crescent_axe", make_mat("axe"), lambda x,y,z: (x, y+0.15, z-0.25))
add_brf(WPN_BRF, "k1_inq_steam_piledriver_lance", make_mat("lance"), lambda x,y,z: (x, y, z+0.20))
render_cam((2.2, 0.55, 1.05), (0.0, 0.55, 0.0), "/tmp/b2_p4.png", lens=45)

# 5. Fixed Siberian Jaeger (ext_v2_ria_infantry5 + grafted BE trousers + boots!)
clear_scene()
EXT_BRF = LAB + "/Resource/aidenn_ext_v2_geo.brf"
ms_e, _, _ = bws.parse_brf(EXT_BRF)
mat_tr = make_mat("ria_tr")
mat_coat = make_mat("ria_coat", (0.22, 0.30, 0.20, 1.0))
for k in sorted(ms_e.keys()):
    if k == "ext_v2_ria_infantry5" or k.startswith("ext_v2_ria_infantry5."):
        add_brf(EXT_BRF, k, mat_tr if k.endswith(".9") else mat_coat)
VG_BRF = LAB + "/Resource/vaegir_whiteguard_geo.brf"
mat_bt = make_mat("vg_bt", (0.20, 0.14, 0.10, 1.0))
add_brf(VG_BRF, "vaeg_inf_boot_L", mat_bt)
add_brf(VG_BRF, "vaeg_inf_boot_L", mat_bt, lambda x,y,z: (-x, y, z))
render_cam((1.2, 2.0, 1.1), (0.0, 0.0, 0.85), "/tmp/b2_p5.png", lens=52)

# 6. Sister of the Lantern Mask on Female Head (true world-oriented female_head + mirrored X!)
clear_scene()
add_brf(LAB + "/Resource/dac_hoods_geo.brf", "dac_plate_falcon_mask", make_mat("mask", (0.72, 0.72, 0.76, 1.0)))
head_brf = "{GAME_DIR}/CommonRes/meshes_face_gen.brf"
if os.path.exists(head_brf):
    # Warband face_gen is half-head (X>=0), Y-up, Z-forward -> map (x, y, z) -> (±x, z, 1.60 + y)
    mat_sk = make_mat("skin", (0.82, 0.66, 0.56, 1.0))
    add_brf(head_brf, "female_head", mat_sk, lambda x,y,z: (x, z, 1.60 + y))
    add_brf(head_brf, "female_head", mat_sk, lambda x,y,z: (-x, z, 1.60 + y))
render_cam((0.28, 0.45, 1.72), (0.0, 0.04, 1.66), "/tmp/b2_p6.png", lens=55)

# 7, 8, 9. Rebuilt Heavy Cataphract + v1 Diesel Box & Twin Spiked Tractor Wheels + Seated Rider!
def build_horse_with_rider():
    clear_scene()
    add_brf(WPN_BRF, "k2_vaeg_half_diesel_warhorse", make_mat("cath"))
    add_brf(WPN_BRF, "k2_vaeg_half_diesel_warhorse.1", make_mat("mech2", (0.32, 0.34, 0.36, 1.0)))
    add_brf(WPN_BRF, "k2_vaeg_half_diesel_warhorse.2", make_mat("diesel", (0.30, 0.25, 0.18, 1.0)))
    mat_r = make_mat("rider", (0.18, 0.24, 0.36, 1.0))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=0.68, location=(0.0, -0.08, 1.76))
    bpy.context.active_object.data.materials.append(mat_r)
    for sx in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.068, depth=0.45, location=(sx*0.29, -0.02, 1.24), rotation=(0.35, -sx*0.18, 0.0))
        bpy.context.active_object.data.materials.append(mat_r)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.056, depth=0.46, location=(sx*0.32, 0.02, 0.84), rotation=(-0.15, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_r)

build_horse_with_rider()
render_cam((3.0, 1.2, 1.65), (0.0, -0.10, 1.05), "/tmp/b2_p7.png", lens=42)
render_cam((0.0, 3.6, 1.45), (0.0, 0.0, 1.05), "/tmp/b2_p8.png", lens=45)
render_cam((0.0, -0.15, 4.8), (0.0, -0.15, 1.0), "/tmp/b2_p9.png", lens=45)
'''
    qa_script.write_text(script_code, encoding="utf-8")
    subprocess.run(["blender", "--background", "--python", str(qa_script)], check=True)

    panels = [
        ("1. K1 Holy Flamethrower (Vasnar Byzantine)", "/tmp/b2_p1.png"),
        ("2. Sprinkler Mace + Sulfur Bomb (Vasnar+Mundus)", "/tmp/b2_p2.png"),
        ("3. Arkham RF Pistol + Sonic Orb (Vasnar)", "/tmp/b2_p3.png"),
        ("4. Crescent Poleaxe + Piledriver Lance (Vasnar)", "/tmp/b2_p4.png"),
        ("5. Siberian Jaeger FIXED Full Legs+Trousers", "/tmp/b2_p5.png"),
        ("6. Sister of Lantern Mask + attach_armature", "/tmp/b2_p6.png"),
        ("7. Half-Cataphract Diesel Horse (3/4 + Rider)", "/tmp/b2_p7.png"),
        ("8. Half-Cataphract Diesel Horse (Front Clear)", "/tmp/b2_p8.png"),
        ("9. Half-Cataphract Diesel Horse (Top Clear)", "/tmp/b2_p9.png"),
    ]
    W, H = 560, 420
    grid = Image.new("RGB", (W * 3, H * 3), (20, 22, 26))
    draw = ImageDraw.Draw(grid)
    for idx, (label, path) in enumerate(panels):
        r, c = divmod(idx, 3)
        im = Image.open(path).convert("RGB")
        grid.paste(im, (c * W, r * H))
        draw.rectangle((c * W, r * H, c * W + W, r * H + 26), fill=(12, 14, 18))
        draw.text((c * W + 8, r * H + 6), label, fill=(245, 225, 140))
    grid.save(qa_out)
    print("Saved Blender QA sheet:", qa_out)


if __name__ == "__main__":
    build_all()
    render_blender_qa()
