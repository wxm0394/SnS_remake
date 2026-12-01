from pathlib import Path
#!/usr/bin/env python3
"""
Surgical [TEST] Deeds of Arms and Chivalry burgundian_castle_8 asset extractor & packer
for SnS_remake:
  - Extracts ONLY textures, materials, meshes (including multi-meshes/LODs), and collision
    bodies needed by the castle_25 (Ryibelet) scenes, skipping anything already provided by
    CommonRes or existing SnS_remake Resource BRFs.
  - Rewrites unsafe/skinned shaders to Linux OpenGL Warband-safe static shaders.
  - Writes clean Resource/dac_castle8_mat.brf and Resource/dac_castle8_geo.brf.
  - Copies matching .dds files into Textures/ with exact case matching BRF texture entries.
"""
import os
import shutil
import sys

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack_kangxi_cathedral import (
    scan_brf_file,
    rewrite_material_record,
    build_brf,
)

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
DOAC_DIR = os.path.join(GAME_DIR, "Modules", "[TEST] Deeds of Arms and Chivalry 21 March.7z")

OUTPUT_BRFS = ("dac_castle8_mat.brf", "dac_castle8_geo.brf")

# Base mesh names required by the 42 missing castle_8 scene props
NEEDED_MESHES = [
    "ado_wood_log_1",
    "dark_wooden_door_a", "dark_wooden_door_b", "dark_wooden_drawbridge",
    "dark_wooden_platform_a",
    "window_gothic_large",
    "sandstone_white_fm_curtain_wall_a", "sandstone_white_fm_curtain_wall_b",
    "sandstone_white_fm_curtain_wall_c", "sandstone_white_fm_gatehouse_a",
    "sandstone_white_fm_keep_rouen", "sandstone_white_fm_tower_l",
    "sandstone_white_nr_bridge_b", "sandstone_white_nr_gate_house_d",
    "sandstone_white_nr_ground_b", "sandstone_white_nr_keep_f",
    "sandstone_white_nr_passage_house_d", "sandstone_white_nr_stairs_a",
    "sandstone_white_nr_stairs_b", "sandstone_white_nr_stairs_c",
    "sandstone_white_nr_stairs_g", "sandstone_white_nr_stairs_wallb",
    "sandstone_white_nr_tower_a", "sandstone_white_nr_tower_c",
    "sandstone_white_nr_tower_e", "sandstone_white_nr_tower_gaillard",
    "sandstone_white_nr_wall_door_b", "sandstone_white_nr_wall_small_b",
    "sandstone_white_nr_wall_small_c", "sandstone_white_nr_wall_small_e",
    "sandstone_white_nr_wall_small_f", "sandstone_white_nr_wall_small_i",
    "terrain_farm", "terrain_path_drift_01", "terrain_rock_large_02",
    "terrain_rock_large_03", "terrain_steppe_rockpile_01",
    "terrain_village_plane_01",
    "market_barrel_1", "market_box_1", "market_box_rectangular", "market_chests",
]

# Collision bodies referenced by the props (bo_<mesh> convention; some props
# have no body, e.g. window_gothic_large / terrain_farm / terrain_path_drift_01 /
# terrain_steppe_rockpile_01 / terrain_village_plane_01)
NEEDED_BODIES = [
    "bo_ado_wood_log_1",
    "bo_dark_wooden_door_a", "bo_dark_wooden_door_b", "bo_dark_wooden_drawbridge",
    "bo_dark_wooden_platform_a",
    "bo_sandstone_white_fm_curtain_wall_a", "bo_sandstone_white_fm_curtain_wall_b",
    "bo_sandstone_white_fm_curtain_wall_c", "bo_sandstone_white_fm_gatehouse_a",
    "bo_sandstone_white_fm_keep_rouen", "bo_sandstone_white_fm_tower_l",
    "bo_sandstone_white_nr_bridge_b", "bo_sandstone_white_nr_gate_house_d",
    "bo_sandstone_white_nr_ground_b", "bo_sandstone_white_nr_keep_f",
    "bo_sandstone_white_nr_passage_house_d", "bo_sandstone_white_nr_stairs_a",
    "bo_sandstone_white_nr_stairs_b", "bo_sandstone_white_nr_stairs_c",
    "bo_sandstone_white_nr_stairs_g", "bo_sandstone_white_nr_stairs_wallb",
    "bo_sandstone_white_nr_tower_a", "bo_sandstone_white_nr_tower_c",
    "bo_sandstone_white_nr_tower_e", "bo_sandstone_white_nr_tower_gaillard",
    "bo_sandstone_white_nr_wall_door_b", "bo_sandstone_white_nr_wall_small_b",
    "bo_sandstone_white_nr_wall_small_c", "bo_sandstone_white_nr_wall_small_e",
    "bo_sandstone_white_nr_wall_small_f", "bo_sandstone_white_nr_wall_small_i",
    "bo_terrain_rock_large_02", "bo_terrain_rock_large_03",
    "bo_market_barrel_1", "bo_market_box_1", "bo_market_box_rectangular",
    "bo_market_chests",
]


def main():
    # 1. Existing resources in CommonRes + Lab Resource
    existing = {"texture": set(), "material": set(), "mesh": set(), "body": set()}
    for d in (os.path.join(GAME_DIR, "CommonRes"), os.path.join(LAB_DIR, "Resource")):
        for fn in sorted(os.listdir(d)):
            if not fn.lower().endswith(".brf") or fn in OUTPUT_BRFS:
                continue
            parsed = scan_brf_file(os.path.join(d, fn), store_raw=False)
            for k in existing:
                existing[k].update(parsed[k].keys())

    # 2. Index DoAC BRFs
    src_tex, src_mat, src_mesh, src_body = {}, {}, {}, {}
    mesh_by_base = {}
    for fn in sorted(os.listdir(os.path.join(DOAC_DIR, "Resource"))):
        if not fn.lower().endswith(".brf"):
            continue
        parsed = scan_brf_file(os.path.join(DOAC_DIR, "Resource", fn), store_raw=True)
        for k, v in parsed["texture"].items():
            src_tex.setdefault(k, v)
        for k, v in parsed["material"].items():
            src_mat.setdefault(k, v)
        for k, v in parsed["mesh"].items():
            src_mesh.setdefault(k, v)
            mesh_by_base.setdefault(k.split(".")[0], set()).add(k)
        for k, v in parsed["body"].items():
            src_body.setdefault(k, v)

    # 3. Collect needed meshes (with multi-mesh suffixes) and bodies
    extract_mesh_names = set()
    for base in NEEDED_MESHES:
        if base in src_mesh:
            extract_mesh_names.add(base)
        for sub in mesh_by_base.get(base, ()):
            extract_mesh_names.add(sub)
    extract_mesh_names = sorted(m for m in extract_mesh_names if m not in existing["mesh"])
    extract_body_names = sorted(b for b in NEEDED_BODIES if b in src_body and b not in existing["body"])

    # Determine materials & tangent usage
    mat_tangent = {}
    extract_mat_names = set()
    for m in extract_mesh_names:
        info = src_mesh[m]
        mt = info["mat"]
        if mt not in existing["material"]:
            extract_mat_names.add(mt)
            mat_tangent[mt] = mat_tangent.get(mt, True) and info["has_tangent"]
    extract_mat_names = sorted(extract_mat_names)

    # 4. Collect needed textures
    need_tex_refs = set()
    shader_changes = {}
    mat_raws = []
    for mt in extract_mat_names:
        minfo = src_mat[mt]
        raw_mat, change = rewrite_material_record(minfo, mat_tangent.get(mt, False))
        mat_raws.append(raw_mat)
        if change:
            shader_changes[change] = shader_changes.get(change, 0) + 1
        for tf in (minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"]):
            if tf and tf.lower() != "none":
                need_tex_refs.add(tf)

    src_tex_low = {k.lower(): k for k in src_tex}
    extract_tex_keys = []
    unresolved_tex = []
    for tref in sorted(need_tex_refs):
        cand = None
        for probe in (tref, tref + ".dds"):
            if probe in src_tex:
                cand = probe
                break
            if probe.lower() in src_tex_low:
                cand = src_tex_low[probe.lower()]
                break
        if cand is None:
            if tref not in existing["texture"] and (tref + ".dds") not in existing["texture"]:
                unresolved_tex.append(tref)
        elif cand not in existing["texture"]:
            extract_tex_keys.append(cand)

    extract_tex_keys = sorted(set(extract_tex_keys))
    if unresolved_tex:
        print(f"Warning: Unresolved texture definitions: {unresolved_tex}")

    tex_raws = [src_tex[k][2] for k in extract_tex_keys if k in src_tex]
    mesh_raws = [src_mesh[m]["raw"] for m in extract_mesh_names if m in src_mesh]
    body_raws = [src_body[b]["raw"] for b in extract_body_names if b in src_body]

    # 5. Write BRFs
    mat_brf = os.path.join(LAB_DIR, "Resource", "dac_castle8_mat.brf")
    geo_brf = os.path.join(LAB_DIR, "Resource", "dac_castle8_geo.brf")
    build_brf(mat_brf, [("texture", tex_raws), ("material", mat_raws)])
    build_brf(geo_brf, [("mesh", mesh_raws), ("body", body_raws)])

    # 6. Copy exact DDS files into Lab Textures/
    src_tex_dir = os.path.join(DOAC_DIR, "Textures")
    lab_tex_dir = os.path.join(LAB_DIR, "Textures")
    src_disk_low = {f.lower(): f for f in os.listdir(src_tex_dir)} if os.path.isdir(src_tex_dir) else {}
    copied_dds = 0
    missing_dds = []
    for tk in extract_tex_keys:
        target_name = tk if tk.lower().endswith(".dds") else tk + ".dds"
        src_disk = target_name if os.path.isfile(os.path.join(src_tex_dir, target_name)) else src_disk_low.get(target_name.lower())
        if not src_disk:
            missing_dds.append(target_name)
            continue
        dst_path = os.path.join(lab_tex_dir, target_name)
        shutil.copy2(os.path.join(src_tex_dir, src_disk), dst_path)
        copied_dds += 1

    print("Packed DoAC castle_8 BRFs successfully:")
    print(f"  {mat_brf}: textures={len(tex_raws)}, materials={len(mat_raws)}, size={os.path.getsize(mat_brf)}")
    print(f"  {geo_brf}: meshes={len(mesh_raws)}, bodies={len(body_raws)}, size={os.path.getsize(geo_brf)}")
    print(f"  copied DDS to Textures/: {copied_dds}")
    if shader_changes:
        print(f"  shader rewrites: {shader_changes}")
    if missing_dds:
        print(f"  missing DDS files on disk ({len(missing_dds)}): {missing_dds[:10]}")


if __name__ == "__main__":
    main()
