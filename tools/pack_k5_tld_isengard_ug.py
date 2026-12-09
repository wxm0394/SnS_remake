#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack all 41 missing 3D scene props for TLD Isengard Underground (scn_isengard_underground.sco)
into Resource/k5_tld_isengard_ug_{mat,geo}.brf (Linux shader & DDS sanitized),
and append them into module_system/k5_inquisition_scene_props.py without breaking
existing TLD Orc Town props.

Idempotent: safe to re-run at any time.
"""

import pathlib
import sys

SNS_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake")
TLD_DIR = SNS_DIR.parent / "TLD"
RES_DIR = SNS_DIR / "Resource"
MS_DIR = SNS_DIR / "module_system"

sys.path.insert(0, str(SNS_DIR / "tools"))
import pack_k1_collegium_town_assets as pkt

brf = pkt.bnp.brf

# Existing 18 TLD Orc Town props (kept so k5_inquisition_scene_props.py stays complete)
ORCTOWN_PROPS = [
    "spr_tunnel_sloped",
    "spr_tunnel_curved",
    "spr_tunnel_short",
    "spr_tunnel_chasm",
    "spr_tunnel_straight",
    "spr_rope_bridge",
    "spr_isen_wood_construction_b",
    "spr_isen_crane",
    "spr_fog_scene",
    "spr_rock_elf",
    "spr_osgiliath_broken_bridge_beams",
    "spr_moria_rock",
    "spr_isen_wall",
    "spr_tunnel_sunshield",
    "spr_wood_heap_b_E",
    "spr_tunnel_support",
    "spr_darkness_portal",
    "spr_fog_reddish_glow",
]

# 41 real 3D static geometry props needed by scn_isengard_underground.sco
# (Non-physical TLD editor/NPC markers like spr_animal_warg, spr_troop_guard*, spr_sound_*,
# spr_secret_* are stripped at SCO injection time instead of being packed.)
ISENGARD_UG_PROPS = [
    "spr_Gutek_awning_d",
    "spr_Gutek_cart",
    "spr_Gutek_stand_cloth",
    "spr_Gutek_straw_b",
    "spr_chain_hanging_5m",
    "spr_evil_element",
    "spr_evil_gondor_gate_tower",
    "spr_handsign",
    "spr_isen_cave",
    "spr_isen_chasm",
    "spr_isen_forge",
    "spr_isen_furnace",
    "spr_isen_gate_house_a",
    "spr_isen_metal",
    "spr_isen_orthanc_tower",
    "spr_isen_passage_house",
    "spr_isen_pillar_adorno",
    "spr_isen_pillar_bronze_adorno",
    "spr_isen_pillar_iron_adorno",
    "spr_isen_pillar_marble_adorno",
    "spr_isen_pillar_steel_adorno",
    "spr_isen_post_a",
    "spr_isen_sink",
    "spr_isen_stairs",
    "spr_isen_tower_a",
    "spr_isen_tower_b",
    "spr_khazad_dwarf_mech",
    "spr_khazad_dwarf_tower",
    "spr_khazad_orcish_temporary_camp_bonfire_2",
    "spr_mordor_cliff_distant_1",
    "spr_mordor_cliff_distant_3",
    "spr_mordor_cliff_distant_6",
    "spr_mordor_cliff_distant_7",
    "spr_mordor_cliff_distant_8",
    "spr_troop_smith",
    "spr_troop_work_farmer_mattock",
    "spr_troop_work_farmer_shovel",
    "spr_troop_work_hammer",
    "spr_troop_work_miner",
    "spr_troop_work_wood_hacker_2h",
    "spr_water_fall",
]

ZERO_GEO_MARKERS = {
    "spr_fog_scene",
    "spr_fog_reddish_glow",
    "spr_Village_fire_big_no_smoke",
    "spr_fog_scene_grey",
    "spr_water_fall_2",
}


def iter_section_items(brf_path: pathlib.Path, want_tag: str):
    try:
        secs = brf.parse_brf_sections(brf_path)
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
                    nm, _ = brf.read_str(item, 0)
                    yield nm, item


def main():
    tld_props_txt = pkt.load_scene_props_txt(TLD_DIR)

    # Index existing SnS resources excluding k5_tld_isengard_ug so we stay idempotent
    loaded = pkt.get_loaded_brf_basenames()
    exclude = {"k5_tld_isengard_ug_mat", "k5_tld_isengard_ug_geo"}
    existing_meshes = {}
    existing_bodies = {}
    existing_mats_lower = {}
    for bn in loaded:
        if bn.lower() in exclude:
            continue
        for base_dir in (RES_DIR, pkt.WB_RES):
            p = base_dir / f"{bn}.brf"
            if p.is_file():
                for nm, _ in iter_section_items(p, "mesh"):
                    existing_meshes.setdefault(nm.lower(), nm)
                for nm, _ in iter_section_items(p, "body"):
                    existing_bodies.setdefault(nm.lower(), nm)
                for nm, _ in iter_section_items(p, "material"):
                    existing_mats_lower.setdefault(nm.lower(), nm)
                break

    # Build prop_specs for Isengard Underground
    isen_specs = []
    for spr_name in ISENGARD_UG_PROPS:
        key = spr_name.lower()
        assert key in tld_props_txt, f"Missing {spr_name} in TLD scene_props.txt"
        orig_spr, _, mesh_name, col_name = tld_props_txt[key]
        clean_id = orig_spr[4:] if orig_spr.startswith("spr_") else orig_spr
        isen_specs.append((clean_id, 0, mesh_name, col_name))

    ok = pkt.pack_donor_bundle(
        pack_stem="k5_tld_isengard_ug",
        prefix="k5isug",
        donor_dir=TLD_DIR,
        prop_specs=isen_specs,
        extra_meshes=[],
        existing_meshes=existing_meshes,
        existing_bodies=existing_bodies,
        existing_mats_lower=existing_mats_lower,
    )
    assert ok, "pack_donor_bundle failed for k5_tld_isengard_ug"

    # Rebuild module_system/k5_inquisition_scene_props.py with BOTH Orc Town + Isengard UG props
    all_entries = []
    seen = set()
    for spr_name in ORCTOWN_PROPS + ISENGARD_UG_PROPS + [
        "spr_Village_fire_big_no_smoke",
        "spr_fog_scene_grey",
        "spr_water_fall_2",
    ]:
        key = spr_name.lower()
        if key in seen:
            continue
        seen.add(key)
        orig_spr, _, mesh_name, col_name = tld_props_txt[key]
        clean_id = orig_spr[4:] if orig_spr.startswith("spr_") else orig_spr
        if spr_name in ZERO_GEO_MARKERS or mesh_name == "0":
            all_entries.append((clean_id, 0, "0", "0"))
        else:
            all_entries.append((clean_id, 0, mesh_name, col_name))

    py_path = MS_DIR / "k5_inquisition_scene_props.py"
    lines = [
        "# Auto-generated by tools/pack_k5_tld_isengard_ug.py",
        "# TLD Orc Town + Isengard Underground scene props for K5 Inquisition",
        "from header_scene_props import *",
        "",
        "K5_INQUISITION_SCENE_PROPS = [",
    ]
    for clean_id, flags, mesh_nm, col_nm in all_entries:
        lines.append(f'  ("{clean_id}", {flags}, "{mesh_nm}", "{col_nm}", []),')
    lines.append("]")
    lines.append("")
    py_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {py_path} ({len(all_entries)} scene props total)")

    # Ensure module.ini has strictly _mat before _geo
    ini_path = SNS_DIR / "module.ini"
    txt = ini_path.read_text(encoding="utf-8")
    needed = [
        "load_mod_resource = k5_tld_isengard_ug_mat",
        "load_mod_resource = k5_tld_isengard_ug_geo",
    ]
    added = [ln for ln in needed if ln not in txt]
    if added:
        lines = txt.splitlines()
        last_idx = max(
            i for i, ln in enumerate(lines) if ln.strip().startswith("load_mod_resource")
        )
        for offset, ln in enumerate(added, 1):
            lines.insert(last_idx + offset, ln)
        ini_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Updated module.ini with {len(added)} Isengard UG BRF entries (_mat before _geo).")
    else:
        print("module.ini already contains Isengard UG BRF entries.")


if __name__ == "__main__":
    main()
