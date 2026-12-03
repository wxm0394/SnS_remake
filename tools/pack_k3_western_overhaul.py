#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack the 18 missing 1860s Old America / 1866 Western scene_prop meshes, collision
bodies, sanitized materials, and exact-case DDS textures needed by:
  - 6 K3 Western Fortress Lord Halls (castle_2, 17, 22, 30, 38, 40)
  - New Narra (town_18) built on 1860s Gold Rush Miners Camp (scn_oa_village_39)
  - New Narra Steamboat Arena (scn_oa_training_ground_ranged_melee_4)
  - Custom Battle Siege Map 19 (scn_qb_narra_goldrush_siege)

Outputs:
  - Resource/k3_western_overhaul_mat.brf
  - Resource/k3_western_overhaul_geo.brf
"""
import pathlib
import shutil
import struct
import sys

SNS_DIR = pathlib.Path(__file__).resolve().parent.parent
GAME_DIR = SNS_DIR.parent.parent
MODS_DIR = SNS_DIR.parent
RES_DIR = SNS_DIR / "Resource"
TEX_DIR = SNS_DIR / "Textures"
WB_RES = GAME_DIR / "CommonRes"
WB_TEX = GAME_DIR / "Textures"

U1866_DIR = MODS_DIR / "1866_Ultimate_WB"
OA1860_DIR = MODS_DIR / "1860s Old America 1.5"

sys.path.insert(0, str(SNS_DIR / "tools"))
import build_naval_showcase_pack as bnp
from build_toledo_landmarks import pack_tag, write_full_brf
from import_tihr_naval_interiors import find_dds_file, parse_all_materials, sanitize_shader
from k4_upgrade_assets import make_tex_raw


def main():
    print("[K3 Western Pack] Indexing existing SnS_remake + CommonRes...")
    existing_meshes, existing_bodies = bnp.index_source_brfs([WB_RES, RES_DIR])
    existing_mats = parse_all_materials([WB_RES, RES_DIR])
    existing_mats_lower = {k.lower(): k for k in existing_mats}

    for k in list(existing_bodies.keys()):
        if existing_bodies[k][0].name == "k3_western_overhaul_geo.brf":
            del existing_bodies[k]
    for k in list(existing_meshes.keys()):
        if existing_meshes[k][0].name == "k3_western_overhaul_geo.brf":
            del existing_meshes[k]

    res_dirs = [U1866_DIR / "Resource", OA1860_DIR / "Resource"]
    tex_dirs = [U1866_DIR / "Textures", OA1860_DIR / "Textures", TEX_DIR, WB_TEX]
    m_idx, b_idx = bnp.index_source_brfs(res_dirs)
    donor_mats = parse_all_materials(res_dirs)
    donor_mats_lower = {k.lower(): v for k, v in donor_mats.items()}

    # (mesh_base, body_name_or_None)
    targets = [
        ("blackpowder_barrel", "bo_blackpowder_barrel"),
        ("bridge01", "bo_bridge01"),
        ("1866_cactus_a", "bo_1866_cactus_a"),
        ("carriage_tipped_over", "bo_carriage_tipped_over"),
        ("city_house_lean_to", "bo_city_house_lean_to"),
        ("cannon_3lb", None),
        ("interior_door_02", "bo_interior_door_01"),
        ("napoleons", "bo_napoleons"),
        ("picture_frame", "bo_picture_frame"),
        ("picture_frame_portrait", "bo_picture_frame_portrait"),
        ("rock_c", "bo_rock_c"),
        ("rock_d", "bo_rock_d"),
        ("rock_e", "bo_rock_e"),
        ("saloon_barrel_table", "bo_saloon_barrel_table"),
        ("stagecoach_burnt3", "bo_stagecoach"),
        ("suitcase_open", "bo_suitcase_open"),
        ("teepee_b", "bo_teepee_a"),
        ("windmill_a_fan", None),
    ]

    tex_recs = {}
    mat_recs = {}
    mesh_recs = []
    body_recs = {}
    copied_dds = []
    missing_dds = []

    def ensure_tex(orig_stem: str) -> str:
        clean = orig_stem.strip()
        if clean.lower().endswith(".dds"):
            clean = clean[:-4]
        if not clean or clean.lower() == "none":
            return "none"
        src_path = find_dds_file(clean, tex_dirs)
        if src_path is None:
            missing_dds.append(orig_stem)
            return "none"
        new_stem = f"k3w_{bnp.clean_id(clean)}"
        dst_path = TEX_DIR / f"{new_stem}.dds"
        if not dst_path.is_file() or dst_path.stat().st_size != src_path.stat().st_size:
            shutil.copy2(src_path, dst_path)
            copied_dds.append(dst_path.name)
        if new_stem not in tex_recs:
            tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
        return new_stem

    def resolve_mat(orig_mat: str) -> str:
        ol = orig_mat.lower()
        # Reuse existing SnS / CommonRes material if already cleanly present
        if ol in existing_mats_lower and not ol.startswith("k3w_"):
            return existing_mats_lower[ol]
        new_mname = f"k3w_m_{bnp.clean_id(orig_mat)}"
        if new_mname in mat_recs:
            return new_mname
        info = donor_mats.get(orig_mat) or donor_mats_lower.get(ol)
        if info is None:
            raise RuntimeError(f"Material {orig_mat!r} not found in 1866/1860s or SnS_remake!")
        da = ensure_tex(info["d1"])
        bp = ensure_tex(info["bp"])
        sp = ensure_tex(info["sp"])
        sh = sanitize_shader(info["shader"], has_bump=(bp != "none"), has_spec=(sp != "none"))
        if da == "none":
            sh = "simple_shader"
        if "nobump" in sh:
            bp = "none"
        if "nospec" in sh or sh in ("simple_shader", "bump_static"):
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
        print(f"    + Mat {new_mname} (from {orig_mat}: {info['shader']} -> {sh}, d1={da})")
        return new_mname

    for mesh_base, body_name in targets:
        bl = mesh_base.lower()
        if bl in existing_meshes:
            print(f"  = Mesh {mesh_base} already in SnS_remake ({existing_meshes[bl][0].name}), skipping")
        else:
            if bl not in m_idx:
                raise RuntimeError(f"Mesh {mesh_base} not found in 1866_Ultimate_WB or 1860s Old America!")
            brf_p, exact_base = m_idx[bl]
            subs = bnp.extract_single_mesh_group(brf_p, bl)
            if not subs:
                raise RuntimeError(f"Empty mesh extraction for {mesh_base}")
            print(f"  + Mesh {mesh_base} <- {exact_base} ({len(subs)} submeshes from {brf_p.name})")
            for idx, (old_sub, old_mat, flags4, rest) in enumerate(subs):
                sub_nm = mesh_base if idx == 0 else f"{mesh_base}.{idx}"
                final_mat = resolve_mat(old_mat)
                mesh_recs.append(pack_tag(sub_nm) + flags4 + pack_tag(final_mat) + rest)
            existing_meshes[bl] = (RES_DIR / "k3_western_overhaul_geo.brf", mesh_base)

        if body_name:
            b_low = body_name.lower()
            if b_low in existing_bodies:
                print(f"  = Body {body_name} already in SnS_remake ({existing_bodies[b_low][0].name}), skipping")
            elif b_low not in b_idx:
                print(f"  ! WARN: Body {body_name} not found in donors")
            else:
                brf_p, exact_bn = b_idx[b_low]
                raw_b = bnp.extract_single_body(brf_p, b_low)
                if raw_b is not None:
                    body_recs[body_name] = pack_tag(body_name) + raw_b
                    existing_bodies[b_low] = (RES_DIR / "k3_western_overhaul_geo.brf", body_name)
                    print(f"  + Body {body_name} ({len(raw_b)}B from {brf_p.name})")

    mat_brf = RES_DIR / "k3_western_overhaul_mat.brf"
    geo_brf = RES_DIR / "k3_western_overhaul_geo.brf"
    write_full_brf(mat_brf, [("texture", list(tex_recs.values())), ("material", list(mat_recs.values()))])
    write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", list(body_recs.values()))])

    print("\n=== K3 Western Pack Summary ===")
    print(f"  {mat_brf.name}: {len(tex_recs)} textures, {len(mat_recs)} materials")
    print(f"  {geo_brf.name}: {len(mesh_recs)} submeshes, {len(body_recs)} bodies")
    print(f"  Synced DDS ({len(copied_dds)}): {copied_dds}")
    if missing_dds:
        print(f"  ! MISSING DDS ({len(missing_dds)}): {missing_dds}")

    # Register in module.ini strictly _mat before _geo
    ini_path = SNS_DIR / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    changed = False
    if "load_mod_resource = k3_western_overhaul_mat" not in ini_txt:
        ini_txt = ini_txt.rstrip() + "\nload_mod_resource = k3_western_overhaul_mat\n"
        changed = True
    if "load_mod_resource = k3_western_overhaul_geo" not in ini_txt:
        ini_txt = ini_txt.rstrip() + "\nload_mod_resource = k3_western_overhaul_geo\n"
        changed = True
    if changed:
        ini_path.write_text(ini_txt, encoding="utf-8")
        print("  Updated module.ini cleanly.")


if __name__ == "__main__":
    main()
