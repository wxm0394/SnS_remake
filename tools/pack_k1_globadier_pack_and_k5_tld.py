#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pack two asset bundles cleanly into SnS_remake:
  1. WSC Skaven Globadier Gas-Tank Backpack fused onto K1 T5 Cavalry armors:
       - Resource/k1_globadier_pack_mat.brf
       - Resource/k1_globadier_pack_geo.brf
     Produces rigged wearable meshes:
       - k1_col_geienhoff_alchemist_pack (.0..3 base + .4 bone-8 gas tank)
       - k1_col_micolash_pack            (.0..2 base + .3 bone-8 gas tank)
  2. TLD Goblin Town Siege (scn_goblin_north_outpost_center_siege) 18 missing props:
       - Resource/k5_tld_orctown_mat.brf
       - Resource/k5_tld_orctown_geo.brf
       - module_system/k5_inquisition_scene_props.py

Idempotent: safe to re-run at any time.
"""

import os
import pathlib
import shutil
import struct
import sys

SNS_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake")
MODS_DIR = SNS_DIR.parent
WSC_DIR = MODS_DIR / "WSC_mistletoe"
TLD_DIR = MODS_DIR / "TLD"
RES_DIR = SNS_DIR / "Resource"
TEX_DIR = SNS_DIR / "Textures"
MS_DIR = SNS_DIR / "module_system"

sys.path.insert(0, str(SNS_DIR / "tools"))
import pack_k1_collegium_town_assets as pkt

brf = pkt.bnp.brf


def iter_section_items(brf_path: pathlib.Path, want_tag: str):
    """Yield (name, raw_bytes) for all records in a given BRF section tag."""
    for tag, payload in brf.parse_brf_sections(brf_path):
        if tag == want_tag:
            for item in payload:
                if isinstance(item, dict):
                    yield item["name"], item["raw"]
                elif isinstance(item, tuple):
                    yield item[0], item[1]
                else:
                    nm, _ = brf.read_str(item, 0)
                    yield nm, item


def translate_mesh_dict(m: dict, dx: float, dy: float, dz: float) -> dict:
    """Translate base vertex positions (and any vertex-animation frames) while preserving rigging."""
    m = dict(m)
    m["pos"] = [(x + dx, y + dy, z + dz) for (x, y, z) in m["pos"]]
    if m.get("ef_cnt", 0) > 0 and m.get("ef_bytes"):
        raw = m["ef_bytes"]
        out = bytearray()
        o = 0
        for _ in range(m["ef_cnt"]):
            out.extend(raw[o : o + 4])
            o += 4
            pc = struct.unpack_from("<I", raw, o)[0]
            o += 4
            out.extend(struct.pack("<I", pc))
            for _ in range(pc):
                fx, fy, fz = struct.unpack_from("<3f", raw, o)
                o += 12
                out.extend(struct.pack("<3f", fx + dx, fy + dy, fz + dz))
            nc = struct.unpack_from("<I", raw, o)[0]
            o += 4
            out.extend(struct.pack("<I", nc))
            out.extend(raw[o : o + 12 * nc])
            o += 12 * nc
        assert o == len(raw), f"Extra frame parse mismatch: {o} vs {len(raw)}"
        m["ef_bytes"] = bytes(out)
    return m


def pack_globadier_backpack_armors():
    print("=== [Part 1] Packing WSC Globadier Gas-Tank Backpack Armors ===")
    rat_brf = WSC_DIR / "Resource" / "rat.brf"
    k1_geo_brf = RES_DIR / "k1_collegium_phase1_geo.brf"
    assert rat_brf.is_file(), f"Missing {rat_brf}"
    assert k1_geo_brf.is_file(), f"Missing {k1_geo_brf}"

    # 1. Extract Skaven_globadiers.2 from rat.brf
    tank_raw = None
    for nm, raw in iter_section_items(rat_brf, "mesh"):
        if nm == "Skaven_globadiers.2":
            tank_raw = raw
            break
    assert tank_raw is not None, "Skaven_globadiers.2 not found in WSC rat.brf"

    tank_m = brf.unpack_mesh_full(tank_raw)
    print(
        f"  Extracted {tank_m['name']}: mat={tank_m['mat']} pos={len(tank_m['pos'])} "
        f"bones={[(b, len(e)) for b, e in tank_m['bones']]} ef={tank_m['ef_cnt']}"
    )

    # Align tank onto human upper back:
    # Native tank bbox: X[-0.33,0.35], Y[-0.50,-0.08], Z[1.29,1.93]
    # Shift (0.0, -0.03, -0.16) -> X[-0.33,0.35], Y[-0.53,-0.11], Z[1.13,1.77]
    tank_shifted = translate_mesh_dict(tank_m, 0.0, -0.03, -0.16)
    xs = [p[0] for p in tank_shifted["pos"]]
    ys = [p[1] for p in tank_shifted["pos"]]
    zs = [p[2] for p in tank_shifted["pos"]]
    print(
        f"  Shifted tank bbox: X=[{min(xs):.3f},{max(xs):.3f}] "
        f"Y=[{min(ys):.3f},{max(ys):.3f}] Z=[{min(zs):.3f},{max(zs):.3f}]"
    )

    # 2. Extract WSC material skav_warlock_tank_k + copy its DDS textures
    wsc_mats = pkt.parse_all_materials([WSC_DIR / "Resource"])
    tmat = wsc_mats.get("skav_warlock_tank_k")
    assert tmat is not None, "skav_warlock_tank_k material not found in WSC"

    new_mat_name = "k1glob_m_tank"
    tex_entries = []
    tex_map = {}
    for slot in ("d1", "d2", "bp", "ev", "sp"):
        tname = tmat[slot]
        if not tname or tname.lower() == "none":
            tex_map[slot] = "none"
            continue
        stem = os.path.splitext(tname)[0]
        src_dds = pkt.find_dds_file(tname, [WSC_DIR / "Textures", pkt.WB_TEX])
        assert src_dds is not None, f"Missing WSC texture {tname}"
        dst_stem = f"k1glob_{stem}"
        dst_name = f"{dst_stem}.dds"
        shutil.copy2(src_dds, TEX_DIR / dst_name)
        tex_entries.append(brf.make_tex_raw(dst_name))
        tex_map[slot] = dst_stem
        print(f"  Copied texture {slot}: {src_dds.name} -> Textures/{dst_name}")

    # Keep Linux-compatible specular_shader_skin_bump_high if bump+spec present, else sanitize
    safe_shader = tmat["shader"]
    if safe_shader != "specular_shader_skin_bump_high":
        safe_shader = pkt.sanitize_shader(safe_shader, has_bump=(tex_map["bp"] != "none"))
    spec_vals = struct.unpack("<4f", tmat["tail16"])
    mat_raw = brf.make_mat_raw(
        new_mat_name,
        tmat["flags"],
        safe_shader,
        tex_map["d1"],
        tex_map["d2"],
        tex_map["bp"],
        tex_map["ev"],
        tex_map["sp"],
        spec_vals[0],
        spec_vals[1],
        spec_vals[2],
        spec_vals[3],
    )
    print(f"  Material {new_mat_name}: shader={safe_shader}")

    mat_brf_path = RES_DIR / "k1_globadier_pack_mat.brf"
    pkt.write_full_brf(mat_brf_path, [("texture", tex_entries), ("material", [mat_raw])])

    # 3. Clone both K1 T5 cavalry armor mesh groups and append the bone-8 tank submesh
    base_groups = {
        "k1_col_geienhoff_alchemist": [],
        "k1_col_micolash": [],
    }
    for nm, raw in iter_section_items(k1_geo_brf, "mesh"):
        for base in base_groups:
            if nm == base or nm.startswith(base + "."):
                base_groups[base].append((nm, raw))

    out_meshes = []
    for base, items in base_groups.items():
        assert items, f"No submeshes found for {base} in {k1_geo_brf}"

        def sub_key(pair):
            nm = pair[0]
            if nm == base:
                return -1
            suf = nm[len(base) + 1 :]
            return int(suf) if suf.isdigit() else 999

        items.sort(key=sub_key)
        new_base = base + "_pack"
        next_idx = 0
        for old_nm, raw in items:
            m = brf.unpack_mesh_full(raw)
            if old_nm == base:
                m["name"] = new_base
                next_idx = max(next_idx, 1)
            else:
                suf = old_nm[len(base) + 1 :]
                m["name"] = f"{new_base}.{suf}"
                if suf.isdigit():
                    next_idx = max(next_idx, int(suf) + 1)
            out_meshes.append(brf.pack_mesh_full(m))
        tm = dict(tank_shifted)
        tm["name"] = f"{new_base}.{next_idx}"
        tm["mat"] = new_mat_name
        out_meshes.append(brf.pack_mesh_full(tm))
        # Also add tank to any present LOD tiers (.lod1, .lod2, .lod3, .lod4) so it never pops out at distance
        lod_tiers = sorted({
            old_nm.split(".")[1]
            for old_nm, _ in items
            if "." in old_nm and old_nm.split(".")[1].startswith("lod")
        })
        for lod in lod_tiers:
            tm_lod = dict(tank_shifted)
            tm_lod["name"] = f"{new_base}.{lod}.{next_idx}"
            tm_lod["mat"] = new_mat_name
            out_meshes.append(brf.pack_mesh_full(tm_lod))
        print(
            f"  Built {new_base}: {len(items)} base submeshes + {1 + len(lod_tiers)} gas tank submeshes (LODs: {lod_tiers})"
        )

    geo_brf_path = RES_DIR / "k1_globadier_pack_geo.brf"
    pkt.write_full_brf(geo_brf_path, [("mesh", out_meshes)])
    print(f"  Wrote {mat_brf_path.name} and {geo_brf_path.name}")


def pack_tld_orctown_props():
    print("\n=== [Part 2] Packing TLD Orc Town Siege 18 Missing Props ===")
    tld_props_txt = pkt.load_scene_props_txt(TLD_DIR)
    missing_names = [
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

    prop_specs = []
    zero_geo_specs = []
    for spr_name in missing_names:
        key = spr_name.lower()
        assert key in tld_props_txt, f"Missing {spr_name} in TLD scene_props.txt"
        orig_spr, raw_flags, mesh_name, col_name = tld_props_txt[key]
        clean_id = orig_spr[4:] if orig_spr.startswith("spr_") else orig_spr
        # spr_fog_scene (0/0) and spr_fog_reddish_glow (collision_cube/0) are non-physical markers;
        # register as invisible empty props so no raw cube floats in Orc Town.
        if spr_name in ("spr_fog_scene", "spr_fog_reddish_glow") or mesh_name == "0":
            zero_geo_specs.append((clean_id, 0, "0", "0"))
        else:
            # Strip sokf_dynamic/custom trigger bits that might rely on TLD triggers; keep static/destructible safe flags = 0
            prop_specs.append((clean_id, 0, mesh_name, col_name))

    # Index existing SnS resources excluding k5_tld_orctown
    loaded = pkt.get_loaded_brf_basenames()
    exclude = {"k5_tld_orctown_mat", "k5_tld_orctown_geo"}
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

    ok = pkt.pack_donor_bundle(
        pack_stem="k5_tld_orctown",
        prefix="k5tld",
        donor_dir=TLD_DIR,
        prop_specs=prop_specs,
        extra_meshes=[],
        existing_meshes=existing_meshes,
        existing_bodies=existing_bodies,
        existing_mats_lower=existing_mats_lower,
    )
    assert ok, "pack_donor_bundle failed for k5_tld_orctown"

    # Emit module_system/k5_inquisition_scene_props.py
    all_entries = list(prop_specs) + list(zero_geo_specs)
    py_path = MS_DIR / "k5_inquisition_scene_props.py"
    lines = [
        "# Auto-generated by tools/pack_k1_globadier_pack_and_k5_tld.py",
        "# TLD Goblin Town Siege missing scene props for K5 Inquisition (town_15_walls + qb_yalen_orctown_siege)",
        "from header_scene_props import *",
        "",
        "K5_INQUISITION_SCENE_PROPS = [",
    ]
    for clean_id, flags, mesh_nm, col_nm in all_entries:
        lines.append(f'  ("{clean_id}", {flags}, "{mesh_nm}", "{col_nm}", []),')
    lines.append("]")
    lines.append("")
    py_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  Wrote {py_path} ({len(all_entries)} scene props)")


def ensure_module_ini_entries():
    ini_path = SNS_DIR / "module.ini"
    txt = ini_path.read_text(encoding="utf-8")
    needed = [
        "load_mod_resource = k1_globadier_pack_mat",
        "load_mod_resource = k1_globadier_pack_geo",
        "load_mod_resource = k5_tld_orctown_mat",
        "load_mod_resource = k5_tld_orctown_geo",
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
        print(f"\nUpdated module.ini with {len(added)} BRF entries (strictly _mat before _geo).")
    else:
        print("\nmodule.ini already has all 4 BRF entries.")


if __name__ == "__main__":
    pack_globadier_backpack_armors()
    pack_tld_orctown_props()
    ensure_module_ini_entries()
    print("\nALL DONE.")
