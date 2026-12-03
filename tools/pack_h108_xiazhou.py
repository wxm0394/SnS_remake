#!/usr/bin/env python3
"""
Pack 108 Heroes Warband v0.984 Xia Zhou (castle_66) interior assets into SnS_remake:
  - Extracts ONLY the 33 meshes, 9 collision bodies, 15 materials, and 15 diffuse textures
    used by ST_shinei + the 14 spr_ST_* interior props from ST_shinei.brf.
  - Sanitizes ALL 15 materials for Linux OpenGL:
      * ST_zhuangshi_A (DXT3 alpha): retains tex_mul_color_alpha (flags 0x2000).
      * All other 14 materials (none of the 33 meshes carry tangent vectors, and source
        materials used skeleton_shader / map_shader / Instanced / bump shaders):
        rewritten to standart_shader_nobump_nospec with unused bump slot cleared to "none".
  - Copies all 15 DDS textures into Textures/ with exact BRF case + lowercase Linux symlinks.
  - Writes Resource/h108_xiazhou_mat.brf (textures + materials) BEFORE Resource/h108_xiazhou_geo.brf
    (meshes + bodies) and registers both in module.ini.
  - Archives untouched original SceneObj/scn_castle_{2,7}_{exterior,interior,prison}.sco into
    SceneObj_Archive/ (non-destructive, never overwrites existing archives).
"""

import json
import os
import shutil
import struct
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
LAB_DIR = TOOLS_DIR.parent
MODS_DIR = LAB_DIR.parent
H108_DIR = MODS_DIR / "108 heroes warband v0.984"
ARCHIVE_DIR = LAB_DIR / "SceneObj_Archive"
MANIFEST_PATH = TOOLS_DIR / "continent_scenes_manifest.json"

sys.path.insert(0, str(TOOLS_DIR))
import pack_acw_ports as pap
import inject_wsc_stronghold_props as sco
from pack_srml_strongholds import parse_srml_scene_props

NEEDED_MESH_BASES = {
    "st_shinei",
    "st_book1",
    "st_book3",
    "st_guizi1",
    "st_huajuan",
    "st_huajuan1",
    "st_huapenc",
    "st_luodideng",
    "st_pingfeng",
    "st_shugui",
    "st_taishiyi01",
    "st_zhuozi_c",
    "st_zhuozi_d",
    "st_zishabei",
    "st_zishahu",
}

NEEDED_BODIES = {
    "bo_st_shinei",
    "bo_st_guizi1",
    "bo_st_huapenc",
    "bo_st_luodideng",
    "bo_st_pingfeng",
    "bo_st_shugui",
    "bo_st_taishiyi01",
    "bo_st_zhuozi_c",
    "bo_st_zhuozi_d",
}


def pack_material_raw(mname: str, flags: int, shader: str, da: str, db: str, bu: str, en: str, sp: str, tail16: bytes) -> bytes:
    buf = bytearray()
    buf.extend(pap.pack_tag(mname))
    buf.extend(struct.pack("<I", flags))
    buf.extend(pap.pack_tag(shader))
    for field in (da, db, bu, en, sp):
        buf.extend(pap.pack_tag(field))
    buf.extend(tail16)
    return bytes(buf)


def archive_castle_originals():
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    copied = []
    for cid in (2, 7):
        for suf in ("exterior", "interior", "prison"):
            fn = f"scn_castle_{cid}_{suf}.sco"
            src = LAB_DIR / "SceneObj" / fn
            dst = ARCHIVE_DIR / fn
            if src.is_file() and not dst.is_file():
                shutil.copy2(src, dst)
                copied.append(fn)
    print(f"[ARCHIVE] Preserved {len(copied)} original .sco files in SceneObj_Archive/: {copied}")


def build_xiazhou_brfs():
    src_brf = H108_DIR / "Resource" / "ST_shinei.brf"
    assert src_brf.is_file(), f"Missing source BRF: {src_brf}"
    r = pap.scan_brf_file(str(src_brf), store_raw=True)

    # 1. Meshes
    export_meshes = []
    used_mats_l = set()
    for mn in sorted(r["mesh"].keys()):
        if mn.lower().split(".")[0] in NEEDED_MESH_BASES:
            mv = r["mesh"][mn]
            export_meshes.append(mv["raw"])
            used_mats_l.add(mv["mat"].lower())

    found_bases = {mn.lower().split(".")[0] for mn in r["mesh"] if mn.lower().split(".")[0] in NEEDED_MESH_BASES}
    assert found_bases == NEEDED_MESH_BASES, f"Missing mesh bases: {NEEDED_MESH_BASES - found_bases}"

    # 2. Collision bodies
    body_map_l = {bn.lower(): (bn, bv) for bn, bv in r["body"].items()}
    export_bodies = []
    for bl in sorted(NEEDED_BODIES):
        assert bl in body_map_l, f"Missing collision body: {bl}"
        export_bodies.append(body_map_l[bl][1]["raw"])

    # 3. Materials (skip ground_earth which lives in CommonRes)
    mat_map_l = {mn.lower(): (mn, mv) for mn, mv in r["material"].items()}
    export_mats = []
    need_tex_l = {}
    for ml in sorted(used_mats_l):
        if ml == "ground_earth":
            continue
        assert ml in mat_map_l, f"Missing material in ST_shinei.brf: {ml}"
        orig_name, mv = mat_map_l[ml]
        if ml == "st_zhuangshi_a":
            new_shader = "tex_mul_color_alpha"
        else:
            new_shader = "standart_shader_nobump_nospec"
        # Clear bump slot since all 33 meshes lack tangent vectors and use nobump shaders
        bu = "none"
        raw_mat = pack_material_raw(
            orig_name,
            mv["flags"],
            new_shader,
            mv["da"],
            mv["db"],
            bu,
            mv["en"],
            mv["sp"],
            mv["tail16"],
        )
        export_mats.append(raw_mat)
        for tv in (mv["da"], mv["db"], bu, mv["en"], mv["sp"]):
            if tv and tv.lower() != "none":
                need_tex_l.setdefault(tv.lower(), tv)

    # 4. Textures + DDS files + Linux lowercase symlinks
    tex_brf_l = {tn.lower(): (tn, tv) for tn, tv in r["texture"].items()}
    h108_tex_dir = H108_DIR / "Textures"
    h108_dds_l = {f.lower(): f for f in os.listdir(h108_tex_dir)}
    sns_tex_dir = LAB_DIR / "Textures"

    export_texs = []
    copied_dds = 0
    symlinks_created = 0
    for tl in sorted(need_tex_l):
        base_tl = tl[:-4] if tl.endswith(".dds") else tl
        dds_key = base_tl + ".dds"
        entry = tex_brf_l.get(tl) or tex_brf_l.get(base_tl) or tex_brf_l.get(dds_key)
        assert entry is not None, f"Missing texture entry in ST_shinei.brf for {tl}"
        tn, tv = entry
        export_texs.append(tv[2])

        assert dds_key in h108_dds_l, f"Missing DDS on disk in 108h Textures/: {dds_key}"
        src_fn = h108_dds_l[dds_key]
        src_dds = h108_tex_dir / src_fn
        # Validate DDS header
        hdr = src_dds.read_bytes()[:128]
        assert hdr[:4] == b"DDS ", f"Invalid DDS magic in {src_dds}"
        mips = struct.unpack_from("<I", hdr, 28)[0]
        assert mips >= 1, f"Missing mipmaps in {src_dds}"

        dst_dds = sns_tex_dir / src_fn
        if not dst_dds.exists():
            shutil.copy2(src_dds, dst_dds)
            copied_dds += 1

        lower_fn = src_fn.lower()
        if lower_fn != src_fn:
            lower_link = sns_tex_dir / lower_fn
            if not lower_link.exists() and not lower_link.is_symlink():
                os.symlink(src_fn, lower_link)
                symlinks_created += 1

    mat_brf = LAB_DIR / "Resource" / "h108_xiazhou_mat.brf"
    geo_brf = LAB_DIR / "Resource" / "h108_xiazhou_geo.brf"
    pap.build_brf(str(mat_brf), [("texture", export_texs), ("material", export_mats)])
    pap.build_brf(str(geo_brf), [("mesh", export_meshes), ("body", export_bodies)])

    print(
        f"[BRF] Wrote h108_xiazhou_mat.brf ({len(export_texs)} tex, {len(export_mats)} mat) & "
        f"h108_xiazhou_geo.brf ({len(export_meshes)} mesh, {len(export_bodies)} body); "
        f"DDS copied={copied_dds}, lowercase symlinks={symlinks_created}"
    )


def register_module_ini():
    ini_path = LAB_DIR / "module.ini"
    lines = ini_path.read_text(encoding="utf-8").splitlines()
    has_mat = any(l.strip() == "load_mod_resource = h108_xiazhou_mat" for l in lines)
    has_geo = any(l.strip() == "load_mod_resource = h108_xiazhou_geo" for l in lines)
    if not (has_mat and has_geo):
        if not has_mat:
            lines.append("load_mod_resource = h108_xiazhou_mat")
        if not has_geo:
            lines.append("load_mod_resource = h108_xiazhou_geo")
        ini_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("[INI] Registered h108_xiazhou_mat & h108_xiazhou_geo in module.ini")
    else:
        print("[INI] h108_xiazhou_mat & h108_xiazhou_geo already registered in module.ini")


def update_manifest():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    # 1. Re-target BNW castle_30 -> castle_2 and castle_37 -> castle_7
    bnw_pairs = manifest["packs"]["bnw_strongholds"]["sco_pairs"]
    remapped_bnw = []
    for dst_scn, src_scn in bnw_pairs:
        if dst_scn.startswith("castle_30_"):
            dst_scn = dst_scn.replace("castle_30_", "castle_2_", 1)
        elif dst_scn.startswith("castle_37_"):
            dst_scn = dst_scn.replace("castle_37_", "castle_7_", 1)
        remapped_bnw.append([dst_scn, src_scn])
    manifest["packs"]["bnw_strongholds"]["sco_pairs"] = remapped_bnw

    # 2. Add Stage A: archived castle_7 (Native Sungetche) -> castle_37 (Dramug)
    manifest["stage_a"]["sungetche_to_dramug"] = [
        ["castle_37_exterior", "castle_7_exterior"],
        ["castle_37_interior", "castle_7_interior"],
        ["castle_37_prison", "castle_7_prison"],
    ]

    # 3. Build exact prop_map & item_map for 108 heroes castle_66 -> castle_30 (Asugan)
    h108_props = parse_srml_scene_props(str(H108_DIR / "scene_props.txt"))
    h108_pmap = {p["name"].lower(): p["name"] for p in h108_props}
    _, sns_props_l = sco.load_id_map(str(LAB_DIR / "module_system" / "ID_scene_props.py"))
    _, sns_items_l = sco.load_id_map(str(LAB_DIR / "module_system" / "ID_items.py"))

    st_canonical = {
        "spr_st_book1": "spr_ST_book1",
        "spr_st_book3": "spr_ST_book3",
        "spr_st_guizi1": "spr_ST_guizi1",
        "spr_st_huajuan": "spr_ST_huajuan",
        "spr_st_huajuan1": "spr_ST_huajuan1",
        "spr_st_huapenc": "spr_ST_huapenC",
        "spr_st_luodideng": "spr_ST_luodideng",
        "spr_st_pingfeng": "spr_ST_pingfeng",
        "spr_st_shugui": "spr_ST_shugui",
        "spr_st_taishiyi01": "spr_ST_taishiyi01",
        "spr_st_zhuozi_c": "spr_ST_zhuozi_C",
        "spr_st_zhuozi_d": "spr_ST_zhuozi_D",
        "spr_st_zishabei": "spr_ST_zishabei",
        "spr_st_zishahu": "spr_ST_zishahu",
    }

    prop_map = {}
    item_map = {}
    sco_pairs = [
        ["castle_30_exterior", "castle_66_exterior"],
        ["castle_30_interior", "castle_66_interior"],
        ["castle_30_prison", "castle_66_prison"],
    ]
    for _, src_scn in sco_pairs:
        _, ver, _, objs, _ = sco.parse_sco(str(H108_DIR / "SceneObj" / f"scn_{src_scn}.sco"))
        for ot, sid, _, sname, _, _, _ in objs:
            if ot == 0:
                norm = sname if (ver > 3 and sname.lower().startswith("spr_")) else ("spr_" + sname)
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                nl = norm.lower()
                key = f"{nl}@{sid}"
                if nl in st_canonical:
                    prop_map[key] = st_canonical[nl]
                elif nl in sns_props_l:
                    prop_map[key] = sns_props_l[nl][0]
                else:
                    raise KeyError(f"Unmapped 108h prop: {key}")
            elif ot == 2:
                key = f"{sname.lower()}@{sid}"
                nl = sname.lower() if sname.lower().startswith("itm_") else ("itm_" + sname.lower())
                if nl in sns_items_l:
                    item_map[key] = sns_items_l[nl][0]
                else:
                    raise KeyError(f"Unmapped 108h item: {key}")

    manifest["packs"]["h108_xiazhou"] = {
        "source_dir": "../108 heroes warband v0.984",
        "sco_pairs": sco_pairs,
        "prop_map": prop_map,
        "item_map": item_map,
    }

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"[MANIFEST] Updated continent_scenes_manifest.json: "
        f"bnw_strongholds castle_30->castle_2 & castle_37->castle_7, "
        f"stage_a.sungetche_to_dramug (+3), packs.h108_xiazhou ({len(prop_map)} props, {len(item_map)} items)"
    )


def main():
    archive_castle_originals()
    build_xiazhou_brfs()
    register_module_ini()
    update_manifest()


if __name__ == "__main__":
    main()
