#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack all missing meshes, collision bodies, Linux-sanitized materials, exact-case
DDS textures, and 3 distinct BNW city outer terrains for the 4 K1 Collegium towns:

  1. Praven  (town_6)  <- Victorian Era 0.7 London (town_18) + BNW London (town_1)
                          + outer_terrain_steam (London) + spr_k1_bnw_airship
  2. Suno    (town_4)  <- L'aigle Paris (town_6) + BNW Paris (town_3, filtered)
                          + outer_terrain_steam_paris (Paris) + Paris BNW airships
  3. Uxkhal  (town_7)  <- Sayazn Khalahar (town_6, 0 missing) + bonus 8 Khun props
  4. Dhirim  (town_16) <- ACW New York (town_9) + VE modern roads/sidewalks/lamps
                          + outer_terrain_nyc_metro (NYC/Wash) + BNW skyscrapers & airship_3

Outputs:
  - Resource/k1_bnw_skyline_{mat,geo}.brf
  - Resource/k1_ve_london_{mat,geo}.brf
  - Resource/k1_laigle_paris_{mat,geo}.brf
  - Resource/k1_acw_nyc_{mat,geo}.brf
  - Resource/k1_sayazn_khun_{mat,geo}.brf (if any meshes needed)
  - module_system/k1_collegium_scene_props.py
  - module.ini (strictly _mat before _geo)
"""

import os
import pathlib
import shutil
import struct
import subprocess
import sys

from PIL import Image, ImageEnhance, ImageOps

SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
GAME_DIR = SNS_DIR.parent.parent
MODS_DIR = SNS_DIR.parent
RES_DIR = SNS_DIR / "Resource"
TEX_DIR = SNS_DIR / "Textures"
WB_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

VE_DIR = MODS_DIR / "Victorian Era 0.7"
LAIGLE_DIR = MODS_DIR / "L'aigle (Garde Client Edition) V.1.1 Hotfix"
ACW_DIR = MODS_DIR / "The American Civil War Mod Revived"
BNW_DIR = MODS_DIR / "Brave New World"
SAYAZN_DIR = MODS_DIR / "Sayazn（美化脸）"

sys.path.insert(0, str(SNS_DIR / "tools"))
sys.path.insert(0, "/home/wxm/.gemini/config/skills/warband-scene-migration-sop/scripts")
import build_naval_showcase_pack as bnp
import sco_inspect
from build_toledo_landmarks import pack_tag, write_full_brf
from import_tihr_naval_interiors import find_dds_file, parse_all_materials, sanitize_shader
from k4_upgrade_assets import make_tex_raw

OUR_BRF_NAMES = {
    "k1_bnw_skyline_mat.brf", "k1_bnw_skyline_geo.brf",
    "k1_ve_london_mat.brf", "k1_ve_london_geo.brf",
    "k1_laigle_paris_mat.brf", "k1_laigle_paris_geo.brf",
    "k1_acw_nyc_mat.brf", "k1_acw_nyc_geo.brf",
    "k1_sayazn_khun_mat.brf", "k1_sayazn_khun_geo.brf",
}

ALL_SUBS = ("center", "castle", "tavern", "store", "arena", "prison", "walls", "alley")


def load_scene_props_txt(mod_dir: pathlib.Path) -> dict:
    """Return {spr_name_lower: (orig_spr_name, flags_int, mesh_name, body_name)}."""
    out = {}
    with open(mod_dir / "scene_props.txt", "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("spr_"):
                p = line.split()
                if len(p) >= 5:
                    out[p[0].lower()] = (p[0], int(p[1]), p[3], p[4])
    return out


def load_existing_sns_props_excluding_ours() -> set:
    """Load spr_* names currently compiled in SnS, minus any already declared in k1_collegium_scene_props.py."""
    sns_props = set()
    with open(SNS_DIR / "scene_props.txt", "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("spr_"):
                sns_props.add(line.split()[0].lower())
    ours_py = SNS_DIR / "module_system" / "k1_collegium_scene_props.py"
    if ours_py.is_file():
        ns = {}
        try:
            exec(ours_py.read_text(encoding="utf-8"), ns)
            for row in ns.get("K1_COLLEGIUM_SCENE_PROPS", []):
                sns_props.discard(("spr_" + row[0]).lower())
        except Exception:
            pass
    return sns_props


def collect_sco_props(mod_dir: pathlib.Path, town_prefix: str, subs=ALL_SUBS) -> set:
    names = set()
    for sub in subs:
        p = mod_dir / "SceneObj" / f"scn_{town_prefix}_{sub}.sco"
        if not p.is_file():
            continue
        _, _, objs, _ = sco_inspect.parse_sco(str(p))
        for o in objs:
            if o[0] == 0 and o[3]:
                nm = o[3]
                if not nm.lower().startswith("spr_"):
                    nm = "spr_" + nm
                names.add(nm)
    return names


def save_pil_as_dds_dxt5(img: Image.Image, dst_dds: pathlib.Path):
    tmp_png = dst_dds.with_suffix(".tmp.png")
    img.convert("RGBA").save(tmp_png)
    try:
        subprocess.run(
            [
                "magick",
                str(tmp_png),
                "-define", "dds:compression=dxt5",
                "-define", "dds:mipmaps=10",
                str(dst_dds),
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    finally:
        if tmp_png.exists():
            tmp_png.unlink()


def generate_distinct_skyline_textures(tex_recs: dict):
    """
    Generate 3 distinct skyline panorama DDS textures so London, Paris, and NYC
    each have their own dedicated distant skyline (NOT sharing one identical backdrop!):
      - k1bnw_bg_london.dds : BNW original Victorian chimneys/domes/airship (background_8.dds)
      - k1bnw_bg_paris.dds  : Horizontally shifted 50% + warm Parisian limestone/dusk tint
      - k1bnw_bg_nyc.dds    : BNW skyscraper panorama (background_7.dds) graded to 1890s/1900s
                              atmospheric slate/limestone metropolitan towers
    """
    bg8_src = BNW_DIR / "Textures" / "background_8.dds"
    bg7_src = BNW_DIR / "Textures" / "background_7.dds"

    # 1. London: exact original background_8.dds
    london_dds = TEX_DIR / "k1bnw_bg_london.dds"
    shutil.copy2(bg8_src, london_dds)
    tex_recs["k1bnw_bg_london"] = make_tex_raw("k1bnw_bg_london.dds")

    # 2. Paris: shifted 50% horizontally + mirrored + warm Parisian twilight slate/limestone grade
    im8 = Image.open(bg8_src).convert("RGBA")
    w, h = im8.size
    shifted = Image.new("RGBA", (w, h))
    half = w // 2
    shifted.paste(im8.crop((half, 0, w, h)), (0, 0))
    shifted.paste(im8.crop((0, 0, half, h)), (w - half, 0))
    shifted = ImageOps.mirror(shifted)
    r, g, b, a = shifted.split()
    # Warm golden-limestone & soft blue-slate Parisian cast
    r = r.point(lambda v: min(255, int(v * 1.06 + 6)))
    g = g.point(lambda v: min(255, int(v * 0.99 + 4)))
    b = b.point(lambda v: min(255, int(v * 0.92 + 10)))
    paris_im = Image.merge("RGBA", (r, g, b, a))
    paris_im = ImageEnhance.Contrast(paris_im).enhance(0.95)
    paris_dds = TEX_DIR / "k1bnw_bg_paris.dds"
    save_pil_as_dds_dxt5(paris_im, paris_dds)
    tex_recs["k1bnw_bg_paris"] = make_tex_raw("k1bnw_bg_paris.dds")

    # 3. NYC / Washington: background_7.dds towering skyscrapers graded to 1900s stone/brick/steel haze
    im7 = Image.open(bg7_src).convert("RGBA")
    r7, g7, b7, a7 = im7.split()
    rgb7 = Image.merge("RGB", (r7, g7, b7))
    # Desaturate modern cyan glass -> 1890s-1900s architectural stone & warm industrial haze
    rgb7 = ImageEnhance.Color(rgb7).enhance(0.32)
    rgb7 = ImageEnhance.Brightness(rgb7).enhance(0.86)
    rgb7 = ImageEnhance.Contrast(rgb7).enhance(1.06)
    r7, g7, b7 = rgb7.split()
    r7 = r7.point(lambda v: min(255, int(v * 1.05 + 8)))
    g7 = g7.point(lambda v: min(255, int(v * 1.00 + 5)))
    b7 = b7.point(lambda v: min(255, int(v * 0.92 + 3)))
    nyc_im = Image.merge("RGBA", (r7, g7, b7, a7))
    nyc_dds = TEX_DIR / "k1bnw_bg_nyc.dds"
    save_pil_as_dds_dxt5(nyc_im, nyc_dds)
    tex_recs["k1bnw_bg_nyc"] = make_tex_raw("k1bnw_bg_nyc.dds")

    print("  + Generated 3 distinct skyline DDS: k1bnw_bg_london.dds, k1bnw_bg_paris.dds, k1bnw_bg_nyc.dds")


def pack_donor_bundle(
    pack_stem: str,
    prefix: str,
    donor_dir: pathlib.Path,
    prop_specs: list,
    extra_meshes: list,
    existing_meshes: dict,
    existing_bodies: dict,
    existing_mats_lower: dict,
    custom_post_fn=None,
):
    """
    Pack a single donor's missing meshes/bodies/materials/textures into:
      Resource/{pack_stem}_mat.brf and Resource/{pack_stem}_geo.brf
    prop_specs: list of (prop_id_no_spr, flags_int, mesh_name, body_name)
    extra_meshes: list of (mesh_name, body_name_or_None)
    """
    print(f"\n=== Packing {pack_stem} (from {donor_dir.name}) ===")
    res_dirs = [donor_dir / "Resource"]
    tex_dirs = [donor_dir / "Textures", TEX_DIR, WB_TEX]
    m_idx, b_idx = bnp.index_source_brfs(res_dirs)
    donor_mats = parse_all_materials(res_dirs)
    donor_mats_lower = {k.lower(): v for k, v in donor_mats.items()}

    tex_recs = {}
    mat_recs = {}
    mesh_recs = []
    body_recs = {}
    copied_dds = 0
    missing_dds = []
    missing_meshes = []
    missing_bodies = []

    def ensure_tex(orig_stem: str) -> str:
        nonlocal copied_dds
        clean = orig_stem.strip()
        if clean.lower().endswith(".dds"):
            clean = clean[:-4]
        if not clean or clean.lower() == "none":
            return "none"
        src_path = find_dds_file(clean, tex_dirs)
        if src_path is None:
            missing_dds.append(orig_stem)
            return "none"
        new_stem = f"{prefix}_{bnp.clean_id(clean)}"
        dst_path = TEX_DIR / f"{new_stem}.dds"
        if not dst_path.is_file() or dst_path.stat().st_size != src_path.stat().st_size:
            shutil.copy2(src_path, dst_path)
            copied_dds += 1
        if new_stem not in tex_recs:
            tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
        return new_stem

    def resolve_mat(orig_mat: str) -> str:
        ol = orig_mat.lower()
        if ol in existing_mats_lower and not ol.startswith(f"{prefix}_"):
            return existing_mats_lower[ol]
        new_mname = f"{prefix}_m_{bnp.clean_id(orig_mat)}"
        if new_mname in mat_recs:
            return new_mname
        info = donor_mats.get(orig_mat) or donor_mats_lower.get(ol)
        if info is None:
            # Fallback to simple existing material or diffuse-only if material missing
            print(f"    ! WARN: Material {orig_mat!r} missing in {donor_dir.name}, fallback to simple_shader")
            mat_recs[new_mname] = (
                pack_tag(new_mname)
                + struct.pack("<I", 0)
                + pack_tag("simple_shader")
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + b"\x00\x00\x00\x00\x00\x00\x80?\x00\x00\x80?\x00\x00\x80?"
            )
            return new_mname
        da = ensure_tex(info["d1"])
        bp = ensure_tex(info["bp"])
        sp = ensure_tex(info["sp"])
        sh = sanitize_shader(info["shader"], has_bump=(bp != "none"), has_spec=(sp != "none"))
        if da == "none":
            sh = "simple_shader"
        if "nobump" in sh:
            bp = "none"
        if "nospec" in sh or sh in ("simple_shader", "bump_static", "flora_shader", "diffuse_no_shadow"):
            sp = "none"
        mat_recs[new_mname] = (
            pack_tag(new_mname)
            + struct.pack("<I", info["flags"])
            + pack_tag(sh)
            + pack_tag(da)
            + pack_tag("none")
            + pack_tag(bp)
            + pack_tag("none")
            + pack_tag(sp)
            + info["tail16"]
        )
        return new_mname

    targets = []
    seen_m = set()
    seen_b = set()
    for prop_idx, (pid, fl, mname, bname) in enumerate(prop_specs):
        if mname and mname != "0" and mname.lower() not in seen_m:
            seen_m.add(mname.lower())
            targets.append((mname, None))
        eff_b = bname
        if eff_b and eff_b != "0" and eff_b.lower() not in b_idx and eff_b.lower() not in existing_bodies:
            # VE 0.7 bugfix: scene_props.txt says bo_rhodok_town_house1 while BRF has bo_4_rhodok_town_house1
            alt_b = f"bo_{mname}" if mname and mname != "0" else None
            if alt_b and alt_b.lower() in b_idx:
                eff_b = alt_b
                prop_specs[prop_idx] = (pid, fl, mname, eff_b)
        if eff_b and eff_b != "0" and eff_b.lower() not in seen_b:
            seen_b.add(eff_b.lower())
            targets.append((None, eff_b))
    for mname, bname in extra_meshes:
        if mname and mname != "0" and mname.lower() not in seen_m:
            seen_m.add(mname.lower())
            targets.append((mname, None))
        if bname and bname != "0" and bname.lower() not in seen_b:
            seen_b.add(bname.lower())
            targets.append((None, bname))

    packed_mesh_groups = 0
    for mesh_base, body_name in targets:
        if mesh_base:
            bl = mesh_base.lower()
            if bl not in existing_meshes:
                if bl not in m_idx:
                    missing_meshes.append(mesh_base)
                else:
                    brf_p, exact_base = m_idx[bl]
                    subs = bnp.extract_single_mesh_group(brf_p, bl)
                    if not subs:
                        missing_meshes.append(mesh_base)
                    else:
                        for idx, (old_sub, old_mat, flags4, rest) in enumerate(subs):
                            sub_nm = mesh_base if idx == 0 else f"{mesh_base}.{idx}"
                            final_mat = resolve_mat(old_mat)
                            mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(final_mat) + rest)
                        existing_meshes[bl] = (RES_DIR / f"{pack_stem}_geo.brf", mesh_base)
                        packed_mesh_groups += 1

        if body_name:
            b_low = body_name.lower()
            if b_low not in existing_bodies:
                if b_low not in b_idx:
                    missing_bodies.append(body_name)
                else:
                    brf_p, exact_bn = b_idx[b_low]
                    raw_b = bnp.extract_single_body(brf_p, b_low)
                    if raw_b is not None:
                        body_recs[body_name] = pack_tag(body_name) + raw_b
                        existing_bodies[b_low] = (RES_DIR / f"{pack_stem}_geo.brf", body_name)

    if custom_post_fn is not None:
        custom_post_fn(m_idx, b_idx, tex_recs, mat_recs, mesh_recs, body_recs, resolve_mat, existing_meshes)

    if not (tex_recs or mat_recs or mesh_recs or body_recs):
        print(f"  (No new BRF assets needed for {pack_stem})")
        return False

    mat_brf = RES_DIR / f"{pack_stem}_mat.brf"
    geo_brf = RES_DIR / f"{pack_stem}_geo.brf"
    write_full_brf(mat_brf, [("texture", list(tex_recs.values())), ("material", list(mat_recs.values()))])
    write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", list(body_recs.values()))])
    print(
        f"  -> {mat_brf.name}: {len(tex_recs)} tex, {len(mat_recs)} mat | "
        f"{geo_brf.name}: {packed_mesh_groups} mesh groups ({len(mesh_recs)} submeshes), {len(body_recs)} bodies | "
        f"copied_dds={copied_dds}"
    )
    if missing_dds:
        print(f"  ! WARN missing DDS ({len(set(missing_dds))}): {sorted(set(missing_dds))[:12]}")
    if missing_meshes:
        print(f"  ! WARN missing meshes ({len(missing_meshes)}): {missing_meshes[:12]}")
    if missing_bodies:
        print(f"  ! WARN missing bodies ({len(missing_bodies)}): {missing_bodies[:12]}")
    return True


def get_loaded_brf_basenames() -> set:
    loaded = set()
    with open(SNS_DIR / "module.ini", "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s.startswith(("load_resource", "load_mod_resource")) and "=" in s:
                nm = s.split("=", 1)[1].split("#")[0].strip()
                if nm:
                    loaded.add(f"{nm.lower()}.brf")
    return loaded


def main():
    print("[K1 Collegium 4-Town Asset Packer] Indexing SnS_remake + CommonRes (loaded in module.ini only)...")
    loaded_brfs = get_loaded_brf_basenames()
    existing_meshes, existing_bodies = bnp.index_source_brfs([WB_RES, RES_DIR])
    existing_mats = parse_all_materials([WB_RES, RES_DIR])

    # Remove unloaded BRFs and our own BRFs from existing indexes so nothing references an unloaded BRF!
    for k in list(existing_meshes.keys()):
        fn = existing_meshes[k][0].name
        if fn in OUR_BRF_NAMES or fn.lower() not in loaded_brfs:
            del existing_meshes[k]
    for k in list(existing_bodies.keys()):
        fn = existing_bodies[k][0].name
        if fn in OUR_BRF_NAMES or fn.lower() not in loaded_brfs:
            del existing_bodies[k]
    existing_mats_lower = {
        k.lower(): k
        for k in existing_mats
        if not k.lower().startswith(("k1ve_", "k1par_", "k1acw_", "k1bnw_", "k1say_"))
    }

    existing_props_lower = load_existing_sns_props_excluding_ours()

    # Track all new props to declare in module_system/k1_collegium_scene_props.py
    registered_props = {}  # prop_id_no_spr_lower -> (prop_id_no_spr, flags, mesh, body)

    def gather_missing_props(mod_dir: pathlib.Path, needed_spr_names: set, exclude_prefixes=()):
        sp_map = load_scene_props_txt(mod_dir)
        specs = []
        for raw_spr in sorted(needed_spr_names):
            low = raw_spr.lower()
            if any(low.startswith(ep) for ep in exclude_prefixes):
                continue
            if low in existing_props_lower:
                continue
            no_spr_low = low[4:] if low.startswith("spr_") else low
            if no_spr_low in registered_props:
                continue
            entry = sp_map.get(low)
            if not entry:
                print(f"  ! WARN: {raw_spr} not found in {mod_dir.name}/scene_props.txt")
                continue
            orig_spr, flags, mname, bname = entry
            prop_id = orig_spr[4:] if orig_spr.startswith("spr_") else orig_spr
            # Sanitize flags: strip destructible/hitpoint bits (0x100/0x200/0x400/0x800/0x1000) so static props without donor triggers never throw
            safe_flags = 0
            registered_props[no_spr_low] = (prop_id, safe_flags, mname, bname)
            specs.append((prop_id, safe_flags, mname, bname))
        return specs

    # 1. VE 0.7 London (all 8 sub-scenes + full VE modular road/sidewalk/ground/lamp kit)
    ve_needed = collect_sco_props(VE_DIR, "town_18", ALL_SUBS)
    ve_needed.update({
        "spr_3_road_city_straight",
        "spr_3_road_city_crossroad",
        "spr_3_road_city_junction_01",
        "spr_3_road_city_junction_02",
        "spr_3_road_city_pavement_bend",
        "spr_3_road_city_pavement_long",
        "spr_3_road_city_pavement_short",
        "spr_3_road_city_pavement_square",
        "spr_road_city_bend",
        "spr_eu_ground",
        "spr_eu_street_lamp",
    })
    ve_specs = gather_missing_props(VE_DIR, ve_needed)
    ve_interiors = [
        ("Rus_Town_Lord_Interier_8", "bo_Rus_Town_Lord_Interier_8"),
        ("Rus_Taverna_Interier_H", "bo_Rus_Taverna_Interier_H"),
        ("interior_barraca3", "bo_interior_barraca3"),
    ]

    # 2. L'aigle Paris (all 8 sub-scenes)
    laigle_needed = collect_sco_props(LAIGLE_DIR, "town_6", ALL_SUBS)
    laigle_specs = gather_missing_props(LAIGLE_DIR, laigle_needed)

    # 3. ACW New York (all 8 sub-scenes)
    acw_needed = collect_sco_props(ACW_DIR, "town_9", ALL_SUBS)
    acw_specs = gather_missing_props(ACW_DIR, acw_needed)
    acw_interiors = [
        ("hall_of_justice", "bo_hall_of_justice"),
        ("mcsorleys_interior", "bo_mcsorleys_interior"),
        ("the_tombs_interior", "bo_the_tombs_interior"),
    ]

    # 4. BNW London + Paris expansion props (strictly filter out Tibetan/Asian/Russian oddities)
    bnw_needed = collect_sco_props(BNW_DIR, "town_1", ("center", "walls"))
    bnw_needed.update(collect_sco_props(BNW_DIR, "town_3", ("center", "walls")))
    bnw_specs = gather_missing_props(
        BNW_DIR,
        bnw_needed,
        exclude_prefixes=("spr_tibet_", "spr_z_dou_", "spr_fysg_", "spr_rus_izba"),
    )
    # Register London's exclusive BNW 3D airship prop
    registered_props["k1_bnw_airship"] = ("k1_bnw_airship", 0, "k1_bnw_airship", "0")

    # 5. Sayazn Khun bonus 8 props (so both Khalahar town_6 and Khun town_4 are 100% supported)
    sayazn_bonus = {
        "spr_1792_sack",
        "spr_fort_wall_d",
        "spr_fort_wall_d_inside",
        "spr_pr_castle_keep_a",
        "spr_pr_castle_tower_a",
        "spr_pr_church_base",
        "spr_pr_church_stairs",
        "spr_pr_it_cathedral",
    }
    sayazn_specs = gather_missing_props(SAYAZN_DIR, sayazn_bonus)

    # Custom post-hook for BNW skyline pack:
    # - 3 distinct outer_terrain meshes (London, Paris, NYC/Washington) with temperate terrain_grassy skirt
    # - k1_bnw_airship extracted from BNW/Resource/bnw_airship.brf
    def bnw_custom_post(m_idx, b_idx, tex_recs, mat_recs, mesh_recs, body_recs, resolve_mat, existing_meshes):
        generate_distinct_skyline_textures(tex_recs)

        border_flags = 134246856  # BNW border_8 exact flags (alpha test + no Z-clip)
        tail16 = b"\x00\x00\x00\x00\x00\x00\x80?\x00\x00\x80?\x00\x00\x80?"
        for mname, tstem in [
            ("k1bnw_m_border_london", "k1bnw_bg_london"),
            ("k1bnw_m_border_paris", "k1bnw_bg_paris"),
            ("k1bnw_m_border_nyc", "k1bnw_bg_nyc"),
        ]:
            mat_recs[mname] = (
                pack_tag(mname)
                + struct.pack("<I", border_flags)
                + pack_tag("flora_shader")
                + pack_tag(tstem)
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + tail16
            )

        # Clone outer_terrain_steam ring geometry into 3 city-specific outer terrains
        ot_brf = BNW_DIR / "Resource" / "op_terrain_borders.brf"
        ot_subs = bnp.extract_single_mesh_group(ot_brf, "outer_terrain_steam")
        assert len(ot_subs) >= 2, f"Expected >=2 submeshes in outer_terrain_steam, got {len(ot_subs)}"

        for out_mesh_name, border_mat in [
            ("outer_terrain_steam", "k1bnw_m_border_london"),
            ("outer_terrain_steam_paris", "k1bnw_m_border_paris"),
            ("outer_terrain_nyc_metro", "k1bnw_m_border_nyc"),
        ]:
            for idx, (old_sub, old_mat, flags4, rest) in enumerate(ot_subs):
                sub_nm = out_mesh_name if idx == 0 else f"{out_mesh_name}.{idx}"
                # Replace snow skirt with temperate CommonRes terrain_grassy, and border_8 with city-specific skyline!
                if old_mat.lower() == "border_8":
                    final_mat = border_mat
                else:
                    final_mat = "terrain_grassy"
                mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(final_mat) + rest)
            existing_meshes[out_mesh_name.lower()] = (RES_DIR / "k1_bnw_skyline_geo.brf", out_mesh_name)
            print(f"  + OuterTerrain {out_mesh_name} (skirt=terrain_grassy, skyline={border_mat})")

        # Extract London's exclusive 3D airship from BNW/Resource/bnw_airship.brf
        airship_brf = BNW_DIR / "Resource" / "bnw_airship.brf"
        air_subs = bnp.extract_single_mesh_group(airship_brf, "bnw_airship")
        if air_subs:
            for idx, (old_sub, old_mat, flags4, rest) in enumerate(air_subs):
                sub_nm = "k1_bnw_airship" if idx == 0 else f"k1_bnw_airship.{idx}"
                final_mat = resolve_mat(old_mat)
                mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(final_mat) + rest)
            existing_meshes["k1_bnw_airship"] = (RES_DIR / "k1_bnw_skyline_geo.brf", "k1_bnw_airship")
            print(f"  + Mesh k1_bnw_airship ({len(air_subs)} submeshes from bnw_airship.brf)")
        else:
            print("  ! WARN: bnw_airship extraction empty!")

    created_packs = []
    if pack_donor_bundle(
        "k1_bnw_skyline", "k1bnw", BNW_DIR, bnw_specs, [],
        existing_meshes, existing_bodies, existing_mats_lower,
        custom_post_fn=bnw_custom_post,
    ):
        created_packs.append("k1_bnw_skyline")

    if pack_donor_bundle(
        "k1_ve_london", "k1ve", VE_DIR, ve_specs, ve_interiors,
        existing_meshes, existing_bodies, existing_mats_lower,
    ):
        created_packs.append("k1_ve_london")
    # Sync rescued VE collision body names (bo_4_rhodok_town_house*) back to registered_props
    for pid, fl, mname, bname in ve_specs:
        registered_props[pid.lower()] = (pid, fl, mname, bname)
    # Give VE London's broken bigben prop a real clocktower mesh + rescue 2 VE tree aliases
    if "bigben" in registered_props:
        registered_props["bigben"] = ("bigben", 0, "khaz_clocktower_a", "bo_khaz_clocktower_a")
    registered_props.setdefault("int_ash2", ("int_ash2", 0, "flora_ash1", "0"))
    registered_props.setdefault("int_maple1", ("int_maple1", 0, "int_bushpersicum1", "0"))

    if pack_donor_bundle(
        "k1_laigle_paris", "k1par", LAIGLE_DIR, laigle_specs, [],
        existing_meshes, existing_bodies, existing_mats_lower,
    ):
        created_packs.append("k1_laigle_paris")

    if pack_donor_bundle(
        "k1_acw_nyc", "k1acw", ACW_DIR, acw_specs, acw_interiors,
        existing_meshes, existing_bodies, existing_mats_lower,
    ):
        created_packs.append("k1_acw_nyc")

    if pack_donor_bundle(
        "k1_sayazn_khun", "k1say", SAYAZN_DIR, sayazn_specs, [],
        existing_meshes, existing_bodies, existing_mats_lower,
    ):
        created_packs.append("k1_sayazn_khun")

    # Write module_system/k1_collegium_scene_props.py
    props_py = SNS_DIR / "module_system" / "k1_collegium_scene_props.py"
    lines = [
        "# -*- coding: utf-8 -*-",
        "# Auto-generated by tools/pack_k1_collegium_town_assets.py",
        "# K1 Collegium 4-Town Overhaul Scene Props (VE London + L'aigle Paris + ACW NYC + BNW + Sayazn Khun)",
        "",
        "K1_COLLEGIUM_SCENE_PROPS = [",
    ]
    for key in sorted(registered_props.keys()):
        pid, fl, mname, bname = registered_props[key]
        # Verify mesh/body exists; fallback body to "0" if missing so engine never crashes on missing collision body
        if bname != "0" and bname.lower() not in existing_bodies:
            bname = "0"
        if mname != "0" and mname.lower() not in existing_meshes:
            print(f"  ! WARN: Prop {pid} mesh {mname!r} missing from all BRFs -> fallback to '0'")
            mname = "0"
        lines.append(f'    ("{pid}", {fl}, "{mname}", "{bname}", []),')
    lines.append("]")
    lines.append("")
    props_py.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {props_py} ({len(registered_props)} scene props).")

    # Update module.ini strictly _mat before _geo
    ini_path = SNS_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    changed = False
    for pstem in created_packs:
        for suffix in ("_mat", "_geo"):
            line_str = f"load_mod_resource = {pstem}{suffix}"
            if line_str not in ini_txt:
                ini_txt = ini_txt.rstrip() + f"\n{line_str}\n"
                changed = True
    if changed:
        ini_path.write_text(ini_txt, encoding="utf-8")
        print(f"Updated module.ini with packs: {created_packs}")


if __name__ == "__main__":
    main()
