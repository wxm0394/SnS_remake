#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack & inject the binary assets for TLD Isengard Full Exterior Showcase
(Category 9 of mnu_lab_scene_viewer) into SnS_remake without touching any settlement:
  1. Packs the 52 missing 3D static geometry props + outer_terrain_isen(_low_1)
     into Resource/tld_isengard_showcase_{mat,geo}.brf (Linux shader & DDS sanitized).
  2. Copies & remaps scn_isengard_center.sco, scn_isengard_siege.sco, and
     scn_isengard_center_flooded.sco into SceneObj/scn_lab_tld_isengard_*.sco,
     stripping non-physical TLD editor/NPC/animal/secret markers and foreign items.

Usage (on local machine with TLD installed alongside SnS_remake):
  python3 tools/deploy_tld_isengard_showcase.py
  # Or specify TLD path explicitly:
  python3 tools/deploy_tld_isengard_showcase.py --tld-dir "/path/to/tldmod"

Idempotent: safe to re-run at any time.
"""

import argparse
import os
import pathlib
import subprocess
import sys

_ENV_SNS_DIR = os.environ.get("SNS_MOD_DIR")
DEFAULT_SNS_DIR = (
    pathlib.Path(_ENV_SNS_DIR)
    if _ENV_SNS_DIR
    else pathlib.Path(__file__).resolve().parent.parent
)
if not (DEFAULT_SNS_DIR / "module.ini").is_file():
    for _cand in (
        pathlib.Path("/agent_data/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"),
        pathlib.Path.home() / "GOG Games/Mount Blade Warband/game/Modules/SnS_remake",
    ):
        if (_cand / "module.ini").is_file():
            DEFAULT_SNS_DIR = _cand
            break

PACK_STEM = "tld_isengard_showcase"

# 52 real 3D static geometry props needed across Isengard Center + Siege + Flooded
# (The other 3 in tld_isengard_showcase_scenes.py are zero-geo markers:
#  Village_fire_big_lowpoly, water_fall_big, water_foam.)
ISENGARD_3D_PROPS = [
    "spr_Gutek_stand_thatched",
    "spr_Gutek_straw_a",
    "spr_ZT_pl_fir_shubby_sm1",
    "spr_banner_stand_a",
    "spr_banner_stand_auto",
    "spr_banner_stand_b",
    "spr_barrier_cube",
    "spr_blood_decal_1",
    "spr_blood_decal_2",
    "spr_blood_decal_3",
    "spr_book_closed",
    "spr_cart_ado_2_broken",
    "spr_chain_hanging_10m",
    "spr_crude_fence_small_E",
    "spr_crude_fence_small_b_E",
    "spr_destroy_heap_E",
    "spr_destroy_house_a_E",
    "spr_destroy_house_b_E",
    "spr_destroy_house_c_E",
    "spr_destroy_tree_a_E",
    "spr_destroy_tree_b_E",
    "spr_distant_street_a",
    "spr_door_metal_b",
    "spr_evil_gondor_wall",
    "spr_isen_awning",
    "spr_isen_circular_wall",
    "spr_isen_gate_big",
    "spr_isen_isengard_throne",
    "spr_isen_roof_door",
    "spr_isen_wood_construction",
    "spr_khazad_dwarf_cram",
    "spr_khazad_dwarf_forge_forging_barrel",
    "spr_khazad_orcish_temporary_camp_burduk_1",
    "spr_khazad_orcish_temporary_camp_spit_2",
    "spr_orc_stakes_destructible",
    "spr_orc_tent_small",
    "spr_orc_warg_pit",
    "spr_prop_cage_wheeled",
    "spr_small_wall_c_E",
    "spr_small_wall_c_destroy_E",
    "spr_tree_huorn",
    "spr_tree_mirkwood_a",
    "spr_tree_mirkwood_b",
    "spr_tree_mirkwood_c",
    "spr_tree_mirkwood_roots_1",
    "spr_tree_mirkwood_roots_2",
    "spr_tree_mirkwood_roots_3",
    "spr_tree_mirkwood_roots_4",
    "spr_treeline_a",
    "spr_tunnel_split",
    "spr_waterfall",
    "spr_woodplanks_exima",
]

STRIP_PREFIXES = (
    "spr_troop_",
    "spr_animal_",
    "spr_horse_",
    "spr_sound_",
    "spr_secret_",
    "spr_ai_limiter",
    "spr_spawn_",
)

SHOWCASE_SCO_MAP = [
    ("lab_tld_isengard_center", "scn_isengard_center.sco"),
    ("lab_tld_isengard_siege", "scn_isengard_siege.sco"),
    ("lab_tld_isengard_flooded", "scn_isengard_center_flooded.sco"),
]


def iter_section_items(brf_mod, brf_path: pathlib.Path, want_tag: str):
    try:
        secs = brf_mod.parse_brf_sections(brf_path)
    except Exception:
        return
    for tag, payload in secs:
        if tag == want_tag:
            for item in payload:
                if isinstance(item, dict):
                    yield item["name"], item["raw"]
                elif isinstance(item, tuple):
                    yield item[0], item[1]
                else:
                    nm, _ = brf_mod.read_str(item, 0)
                    yield nm, item


def inject_showcase_scos(sns_dir: pathlib.Path, tld_dir: pathlib.Path) -> None:
    from inject_wsc_stronghold_props import load_id_map, parse_sco, write_sco
    from inject_tihr_carrier import make_ep

    _, props_lower = load_id_map(sns_dir / "module_system" / "ID_scene_props.py")
    sco_out_dir = sns_dir / "SceneObj"
    tld_sco_dir = tld_dir / "SceneObj"

    for scn_id, src_name in SHOWCASE_SCO_MAP:
        src_path = tld_sco_dir / src_name
        assert src_path.is_file(), f"Missing source SCO: {src_path}"
        magic, ver, _nobj, objs, tail = parse_sco(src_path)
        new_objs = []
        kept = 0
        stripped = 0
        unresolved = set()

        for obj in objs:
            ot, sid, em, sname, v1, v2, sc = obj
            if ot == 0:
                sl = sname.lower()
                if sl.startswith(STRIP_PREFIXES):
                    stripped += 1
                    continue
                hit = props_lower.get(sl)
                if hit is None:
                    unresolved.add(sname)
                    stripped += 1
                    continue
                new_objs.append([0, hit[1], em, hit[0], v1, v2, sc])
                kept += 1
            elif ot == 2:
                stripped += 1
                continue
            else:
                new_objs.append(list(obj))

        if not any(o[0] == 1 and o[4] == 0 for o in new_objs):
            eps = [o for o in new_objs if o[0] == 1]
            if eps:
                e0 = list(eps[0])
                e0[4] = 0
                new_objs.append(e0)
            else:
                new_objs.append(make_ep(0, 635.0, 240.0, 72.0, 0.0))

        dst_path = sco_out_dir / f"scn_{scn_id}.sco"
        write_sco(dst_path, magic, ver, new_objs, tail)
        print(
            f"  [SCO] {dst_path.name}: kept={kept} props, stripped={stripped}, "
            f"unresolved={len(unresolved)}"
        )
        if unresolved:
            print(f"        unresolved: {sorted(unresolved)[:10]}")


def main():
    ap = argparse.ArgumentParser(description="Pack & inject TLD Isengard Showcase binary assets")
    ap.add_argument("--sns-dir", type=pathlib.Path, default=DEFAULT_SNS_DIR)
    ap.add_argument("--tld-dir", type=pathlib.Path, default=None)
    ap.add_argument("--skip-build", action="store_true", help="Skip running build.sh")
    args = ap.parse_args()

    sns_dir = args.sns_dir.resolve()
    tld_dir = (args.tld_dir or (sns_dir.parent / "TLD")).resolve()
    res_dir = sns_dir / "Resource"

    assert (sns_dir / "module.ini").is_file(), f"Invalid SnS_remake dir: {sns_dir}"
    assert (tld_dir / "scene_props.txt").is_file(), (
        f"Missing {tld_dir / 'scene_props.txt'} — pass --tld-dir /path/to/TLD"
    )

    sys.path.insert(0, str(sns_dir / "tools"))
    import pack_k1_collegium_town_assets as pkt

    brf = pkt.bnp.brf

    print(f"=== [1/3] Packing 52 missing Isengard 3D props from {tld_dir} ===")
    tld_props_txt = pkt.load_scene_props_txt(tld_dir)

    loaded = pkt.get_loaded_brf_basenames()
    exclude = {f"{PACK_STEM}_mat", f"{PACK_STEM}_geo"}
    existing_meshes, existing_bodies, existing_mats_lower = {}, {}, {}
    for bn in loaded:
        if bn.lower() in exclude:
            continue
        for base_dir in (res_dir, pkt.WB_RES):
            p = base_dir / f"{bn}.brf"
            if p.is_file():
                for nm, _ in iter_section_items(brf, p, "mesh"):
                    existing_meshes.setdefault(nm.lower(), nm)
                for nm, _ in iter_section_items(brf, p, "body"):
                    existing_bodies.setdefault(nm.lower(), nm)
                for nm, _ in iter_section_items(brf, p, "material"):
                    existing_mats_lower.setdefault(nm.lower(), nm)
                break

    prop_specs = []
    for spr_name in ISENGARD_3D_PROPS:
        key = spr_name.lower()
        assert key in tld_props_txt, f"Missing {spr_name} in TLD scene_props.txt"
        orig_spr, _, mesh_name, col_name = tld_props_txt[key]
        clean_id = orig_spr[4:] if orig_spr.startswith("spr_") else orig_spr
        prop_specs.append((clean_id, 0, mesh_name, col_name))

    ok = pkt.pack_donor_bundle(
        pack_stem=PACK_STEM,
        prefix="tldis",
        donor_dir=tld_dir,
        prop_specs=prop_specs,
        extra_meshes=[("outer_terrain_isen", "0"), ("outer_terrain_isen_low_1", "0")],
        existing_meshes=existing_meshes,
        existing_bodies=existing_bodies,
        existing_mats_lower=existing_mats_lower,
    )
    assert ok, f"pack_donor_bundle failed for {PACK_STEM}"

    if not args.skip_build:
        print("\n=== [2/3] Running build.sh to refresh ID_scene_props.py & validate ===")
        subprocess.run(["bash", str(sns_dir / "build.sh")], cwd=str(sns_dir), check=True)
    else:
        print("\n=== [2/3] Skipped build.sh (--skip-build) ===")

    print("\n=== [3/3] Injecting & remapping Isengard SCO files into SceneObj/ ===")
    inject_showcase_scos(sns_dir, tld_dir)
    print("\nDONE! Launch SnS_remake -> Gothic Lab -> Scene Viewer -> Category 9 [TLD Isengard].")


if __name__ == "__main__":
    main()
