#!/usr/bin/env python3
"""
Import & sanitize curated Age-of-Sail wooden warship interior architectures and
maritime furniture props for Tihr (提哈 / town_2) in SnS_remake from 3 local sources:
  1. Blood & Gold: Caribbean! (BG_Caribbean!_singleplayer):
       - shipoftheline_assault_a  -> tihr_nav_sotl     (54m cannon-lined enclosed lower gun deck, Z=4.33..7.44m)
       - frigate_assault_model_a  -> tihr_nav_frigate  (40m cannon-lined enclosed lower gun deck, Z=9.56..12.2m)
       - interior_cabin           -> tihr_nav_cabin    (10x12x3.48m curved-rib oak captain's cabin w/ stern windows)
       - 14 bespoke ship-cabin & room props (maps, lantern, hourglass, armchair, candelabrum, inkwell, scroll, skull, bed, carpet, chest, nightstand)
       - 16 Caribbean wooden tavern props (bar table, L/S/round tables, benches, stools, dresser, chandelier, wall lantern, bottles, candles, mugs, jugs)
       - prisoner_bar             -> tihr_nav_prison_bar
  2. The Deluge:
       - filc_galeon              -> tihr_nav_galeon   (4-deck 17th-c. galleon w/ oak waist fighting deck & stern galleries)
       - filc_pinasa              -> tihr_nav_pinasa   (3-deck pinnace w/ enclosed lower gun deck & furnished stern cabin)
  3. Napoleonic Wars:
       - frigate                  -> tihr_nav_nw_frigate (dim enclosed 18th-c. lower gun deck for alley ambush)
       - crate1, crate2, mm_cupboard1, mm_cupboard3, mm_tablebig1 (18th-c. naval supply crates & wooden cabinets)

Outputs:
  - Textures/tihr_nav_*.dds (100% unique prefixed DDS copies, zero collisions)
  - Resource/tihr_naval_mat.brf (Linux OpenGL Warband 1.174 sanitized shaders)
  - Resource/tihr_naval_geo.brf (exact meshes + original bo_* collision bodies)
"""

import glob
import os
import pathlib
import shutil
import struct
import sys

TOOLS_DIR = pathlib.Path(__file__).resolve().parent
LAB_DIR = TOOLS_DIR.parent
MODS_DIR = LAB_DIR.parent
GAME_DIR = MODS_DIR.parent
GOG_DIR = GAME_DIR.parent.parent

RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

BGC_DIR = GOG_DIR / "Blood Gold Caribbean"
BGC_RES = BGC_DIR / "Modules" / "BG_Caribbean!_singleplayer" / "Resource"
BGC_COM = BGC_DIR / "CommonRes"
BGC_TEX = BGC_DIR / "Textures"

TD_DIR = MODS_DIR / "The Deluge"
TD_RES = TD_DIR / "Resource"
TD_TEX = TD_DIR / "Textures"

NW_DIR = MODS_DIR / "Napoleonic Wars"
NW_RES = NW_DIR / "Resource"
NW_TEX = NW_DIR / "Textures"

WB_TEX = GAME_DIR / "Textures"

sys.path.insert(0, str(TOOLS_DIR))
import fix_galvanic_and_falcon_hood as brf
from build_toledo_landmarks import pack_tag, write_full_brf
from k4_upgrade_assets import make_tex_raw


def parse_all_materials(search_dirs):
    """Parse every material record from all BRFs in search_dirs."""
    mats = {}
    for d in search_dirs:
        if not d.is_dir():
            continue
        for fp in sorted(glob.glob(str(d / "*.brf"))):
            buf = pathlib.Path(fp).read_bytes()
            pm = buf.find(b"\x08\x00\x00\x00material")
            if pm < 0:
                continue
            o = pm + 12
            cnt = struct.unpack_from("<I", buf, o)[0]
            o += 4
            for _ in range(cnt):
                try:
                    mname, o = brf.read_str(buf, o)
                    flags = struct.unpack_from("<I", buf, o)[0]
                    o += 4
                    sh, o = brf.read_str(buf, o)
                    d1, o = brf.read_str(buf, o)
                    d2, o = brf.read_str(buf, o)
                    bp, o = brf.read_str(buf, o)
                    ev, o = brf.read_str(buf, o)
                    sp, o = brf.read_str(buf, o)
                    tail16 = buf[o : o + 16]
                    o += 16
                    if mname not in mats:
                        mats[mname] = {
                            "flags": flags,
                            "shader": sh,
                            "d1": d1,
                            "d2": d2,
                            "bp": bp,
                            "ev": ev,
                            "sp": sp,
                            "tail16": tail16,
                        }
                except Exception:
                    break
    return mats


def extract_meshes_raw(brf_path: pathlib.Path, target_map: dict):
    """
    Extract raw mesh records whose base name (before '.') is in target_map.
    Returns dict: target_key -> list of (old_subname, old_mat, raw_after_mat_bytes, flags4_bytes)
    """
    buf = brf_path.read_bytes()
    p = buf.find(b"\x04\x00\x00\x00mesh")
    if p < 0:
        return {}
    o = p + 8
    cnt = struct.unpack_from("<I", buf, o)[0]
    o += 4
    out = {}
    for _ in range(cnt):
        start = o
        name, o = brf.read_str(buf, o)
        flags_off = o
        mflags = struct.unpack_from("<I", buf, o)[0]
        o += 4
        mat, o = brf.read_str(buf, o)
        after_mat = o
        pc = struct.unpack_from("<I", buf, o)[0]
        o += 4 + 12 * pc
        bc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        for _b in range(bc):
            ec = struct.unpack_from("<I", buf, o + 4)[0]
            o += 8 + 8 * ec
        ef = struct.unpack_from("<I", buf, o)[0]
        o += 4
        for _e in range(ef):
            o += 4
            epc = struct.unpack_from("<I", buf, o)[0]
            o += 4 + 12 * epc
            enc = struct.unpack_from("<I", buf, o)[0]
            o += 4 + 12 * enc
        vc = struct.unpack_from("<I", buf, o)[0]
        o += 4
        wb = bool(mflags & 0x20000)
        tan = bool(mflags & 0x10000)
        o += ((28 + (13 if tan else 0)) if wb else 36) * vc
        tc = struct.unpack_from("<I", buf, o)[0]
        o += 4 + 12 * tc
        end = o

        # Skip .lod submeshes if any
        if ".lod" in name.lower():
            continue
        base = name.split(".")[0]
        if base in target_map:
            new_base = target_map[base]
            out.setdefault(new_base, []).append(
                (name, mat, buf[flags_off : flags_off + 4], buf[after_mat:end])
            )
    return out


def extract_bodies_raw(brf_path: pathlib.Path, body_map: dict):
    """
    Extract raw body records matching body_map (old_body_name -> new_body_name).
    Returns list of renamed raw body bytes.
    """
    buf = brf_path.read_bytes()
    pb = buf.find(b"\x04\x00\x00\x00body")
    if pb < 0:
        return {}
    o = pb + 8
    cnt = struct.unpack_from("<I", buf, o)[0]
    o += 4
    out = {}
    for _ in range(cnt):
        bname, o = brf.read_str(buf, o)
        payload_start = o
        tag, o = brf.read_str(buf, o)
        if tag == "composite":
            nsub = struct.unpack_from("<I", buf, o)[0]
            o += 4
        else:
            nsub = 1
            o -= 4 + len(tag)
        for _s in range(nsub):
            st, o = brf.read_str(buf, o)
            if st == "manifold":
                np_ = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * np_
                nf = struct.unpack_from("<I", buf, o)[0]
                o += 4
                for _f in range(nf):
                    o += 8
                    nv = struct.unpack_from("<I", buf, o)[0]
                    o += 4 + 4 * nv
            elif st == "face":
                nv = struct.unpack_from("<I", buf, o)[0]
                o += 4 + 12 * nv + 4
            elif st == "capsule":
                o += 32
            elif st == "sphere":
                o += 20
            else:
                raise ValueError(f"Unsupported body primitive {st!r} in {brf_path}")
        payload_end = o
        if bname in body_map:
            new_bname = body_map[bname]
            out[new_bname] = pack_tag(new_bname) + buf[payload_start:payload_end]
    return out


def find_dds_file(stem: str, search_dirs):
    """Locate a DDS file case-insensitively (handling accidental .dds suffix in BRF)."""
    clean = stem.strip()
    if clean.lower().endswith(".dds"):
        clean = clean[:-4]
    if not clean or clean.lower() == "none":
        return None
    target_lower = (clean + ".dds").lower()
    for d in search_dirs:
        if not d.is_dir():
            continue
        direct = d / (clean + ".dds")
        if direct.is_file():
            return direct
        for entry in d.iterdir():
            if entry.name.lower() == target_lower and entry.is_file():
                return entry
    return None


def sanitize_shader(sh: str, has_bump: bool, has_spec: bool) -> str:
    """Remap BGC / Deluge / NW custom or skinned shaders to 100% Native Warband Linux OpenGL shaders."""
    s = sh.strip()
    # Critical: NEVER allow _skin_ shaders on static scene props in Linux Warband!
    if s == "specular_shader_skin_bump_high":
        return "specular_shader_noskin_bump_high" if (has_bump and has_spec) else (
            "standart_shader_bump_nospec_high_noterraincolor" if has_bump else "standart_shader_nobump_nospec"
        )
    if s in (
        "specular_shader_noskin_bump_high",
        "standart_shader_bump_nospec_high_noterraincolor",
        "standart_shader_bump_nospec_high",
        "standart_shader_bump_nospec",
        "standart_shader_nobump_nospec",
        "bump_static",
        "simple_shader",
    ):
        return s
    if s == "standart_shader_bump_nospec_high_noterraincolor_W":
        return "standart_shader_bump_nospec_high_noterraincolor" if has_bump else "standart_shader_nobump_nospec"
    if s == "bump_static_W":
        return "bump_static" if has_bump else "standart_shader_nobump_nospec"
    if s in ("dot3_alpha_biased", "dot3_alpha"):
        return "standart_shader_bump_nospec_high_noterraincolor" if has_bump else "standart_shader_nobump_nospec"
    if s == "sail_shader":
        return "standart_shader_bump_nospec_high_noterraincolor" if has_bump else "standart_shader_nobump_nospec"
    if s in ("envmap_shader_alpha", "soft_particle_add", "def_shader"):
        return "simple_shader"
    if s in (
        "tex_mul_color_static",
        "tex_mul_color_alpha",
        "tex_mul_factor_alpha",
        "tex_mul_color_mul_factor_alpha",
        "agent_shader_Instanced",
    ):
        return "standart_shader_nobump_nospec"
    # Safe fallback
    if has_bump and has_spec:
        return "specular_shader_noskin_bump_high"
    if has_bump:
        return "standart_shader_bump_nospec_high_noterraincolor"
    return "standart_shader_nobump_nospec"


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    RES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load material catalogs per source
    bgc_mats = parse_all_materials([BGC_RES, BGC_COM])
    td_mats = parse_all_materials([TD_RES])
    nw_mats = parse_all_materials([NW_RES])

    # 2. Define curated asset imports: (source_tag, brf_path, mesh_map, body_map)
    import_jobs = [
        # --- Blood & Gold: Caribbean! ---
        ("bgc", BGC_RES / "shipoftheline_assault_model.brf",
         {"shipoftheline_assault_a": "tihr_nav_sotl"},
         {"bo_shipoftheline_assault_a": "bo_tihr_nav_sotl"}),

        ("bgc", BGC_RES / "frigate_assault_model.brf",
         {"frigate_assault_model_a": "tihr_nav_frigate"},
         {"bo_frigate_assault_model_a": "bo_tihr_nav_frigate"}),

        ("bgc", BGC_RES / "caribbean_interiors.brf",
         {
             "interior_cabin": "tihr_nav_cabin",
             "interior_cabin_obj_armchair": "tihr_nav_cab_armchair",
             "interior_cabin_obj_candelabrum": "tihr_nav_cab_candelabrum",
             "interior_cabin_obj_hourglass": "tihr_nav_cab_hourglass",
             "interior_cabin_obj_inkwell": "tihr_nav_cab_inkwell",
             "interior_cabin_obj_lantern": "tihr_nav_cab_lantern",
             "interior_cabin_obj_map_01": "tihr_nav_cab_map_01",
             "interior_cabin_obj_map_02": "tihr_nav_cab_map_02",
             "interior_cabin_obj_map_03": "tihr_nav_cab_map_03",
             "interior_cabin_obj_scroll": "tihr_nav_cab_scroll",
             "interior_cabin_obj_skull": "tihr_nav_cab_skull",
             "interior_room_obj_bed": "tihr_nav_room_bed",
             "interior_room_obj_carpet": "tihr_nav_room_carpet",
             "interior_room_obj_chest": "tihr_nav_room_chest",
             "interior_room_obj_nightstand": "tihr_nav_room_nightstand",
         },
         {
             "bo_interior_cabin": "bo_tihr_nav_cabin",
             "bo_interior_cabin_obj_armchair": "bo_tihr_nav_cab_armchair",
             "bo_interior_room_obj_bed": "bo_tihr_nav_room_bed",
             "bo_interior_room_obj_chest": "bo_tihr_nav_room_chest",
             "bo_interior_room_obj_nightstand": "bo_tihr_nav_room_nightstand",
         }),

        ("bgc", BGC_RES / "caribbean_tavern.brf",
         {
             "caribbean_tavern_table_general": "tihr_nav_tav_table_general",
             "caribbean_tavern_table_L": "tihr_nav_tav_table_l",
             "caribbean_tavern_table_L_a": "tihr_nav_tav_table_la",
             "caribbean_tavern_table_S": "tihr_nav_tav_table_s",
             "caribbean_tavern_table_round": "tihr_nav_tav_table_round",
             "caribbean_tavern_bank": "tihr_nav_tav_bank",
             "caribbean_tavern_bank_a": "tihr_nav_tav_bank_a",
             "caribbean_tavern_dresser": "tihr_nav_tav_dresser",
             "caribbean_tavern_chandelier": "tihr_nav_tav_chandelier",
             "caribbean_lantern_wall": "tihr_nav_lantern_wall",
             "caribbean_tavern_stool": "tihr_nav_tav_stool",
             "caribbean_tavern_stool_round": "tihr_nav_tav_stool_round",
             "caribbean_tavern_bottle": "tihr_nav_tav_bottle",
             "caribbean_tavern_candle": "tihr_nav_tav_candle",
             "caribbean_tavern_mug": "tihr_nav_tav_mug",
             "caribbean_tavern_jug": "tihr_nav_tav_jug",
         },
         {
             "bo_caribbean_tavern_table_general": "bo_tihr_nav_tav_table_general",
             "bo_caribbean_tavern_table_L": "bo_tihr_nav_tav_table_l",
             "bo_caribbean_tavern_table_L_a": "bo_tihr_nav_tav_table_la",
             "bo_caribbean_tavern_table_S": "bo_tihr_nav_tav_table_s",
             "bo_caribbean_tavern_table_round": "bo_tihr_nav_tav_table_round",
             "bo_caribbean_tavern_bank": "bo_tihr_nav_tav_bank",
             "bo_caribbean_tavern_bank_a": "bo_tihr_nav_tav_bank_a",
             "bo_caribbean_tavern_dresser": "bo_tihr_nav_tav_dresser",
             "bo_caribbean_tavern_stool": "bo_tihr_nav_tav_stool",
             "bo_caribbean_tavern_stool_round": "bo_tihr_nav_tav_stool_round",
         }),

        ("bgc", BGC_RES / "caribbean_prisoners.brf",
         {"prisoner_bar": "tihr_nav_prison_bar"},
         {}),

        # --- The Deluge ---
        ("td", TD_RES / "filc_ships.brf",
         {
             "filc_galeon": "tihr_nav_galeon",
             "filc_pinasa": "tihr_nav_pinasa",
         },
         {
             "bo_filc_galeon": "bo_tihr_nav_galeon",
             "bo_filc_pinasa": "bo_tihr_nav_pinasa",
         }),

        # --- Napoleonic Wars ---
        ("nw", NW_RES / "frigate.brf",
         {"frigate": "tihr_nav_nw_frigate"},
         {"bo_frigate": "bo_tihr_nav_nw_frigate"}),

        ("nw", NW_RES / "mmsceneprops.brf",
         {"crate1": "tihr_nav_nw_crate1", "crate2": "tihr_nav_nw_crate2"},
         {"bo_crate1": "bo_tihr_nav_nw_crate1", "bo_crate2": "bo_tihr_nav_nw_crate2"}),

        ("nw", NW_RES / "mmfurniture.brf",
         {
             "mm_cupboard1": "tihr_nav_nw_cupboard1",
             "mm_cupboard3": "tihr_nav_nw_cupboard3",
             "mm_tablebig1": "tihr_nav_nw_tablebig1",
         },
         {
             "bo_mm_cupboard1": "bo_tihr_nav_nw_cupboard1",
             "bo_mm_cupboard3": "bo_tihr_nav_nw_cupboard3",
             "bo_mm_tablebig1": "bo_tihr_nav_nw_tablebig1",
         }),
    ]

    mat_dbs = {"bgc": bgc_mats, "td": td_mats, "nw": nw_mats}
    tex_dirs_map = {
        "bgc": [BGC_TEX, WB_TEX],
        "td": [TD_TEX, WB_TEX, TEX_DIR],
        "nw": [NW_TEX, WB_TEX, TEX_DIR],
    }

    tex_recs = {}   # new_dds_stem -> raw tex record
    mat_recs = {}   # new_mat_name -> raw mat record
    mesh_recs = []
    body_recs = {}  # new_body_name -> raw body record

    def ensure_tex(src_tag: str, orig_stem: str) -> str:
        clean = orig_stem.strip()
        if clean.lower().endswith(".dds"):
            clean = clean[:-4]
        if not clean or clean.lower() == "none":
            return "none"
        src_path = find_dds_file(clean, tex_dirs_map[src_tag])
        if src_path is None:
            print(f"  [WARN] Missing DDS texture {orig_stem!r} for {src_tag}, using 'none'")
            return "none"
        new_stem = f"tihr_nav_{src_tag}_{clean.lower()}"
        dst_path = TEX_DIR / f"{new_stem}.dds"
        if not dst_path.is_file():
            shutil.copy2(src_path, dst_path)
        if new_stem not in tex_recs:
            tex_recs[new_stem] = make_tex_raw(f"{new_stem}.dds")
        return new_stem

    def ensure_mat(src_tag: str, orig_mat: str) -> str:
        new_mname = f"tihr_nav_m_{src_tag}_{orig_mat.lower()}"
        if new_mname in mat_recs:
            return new_mname
        info = mat_dbs[src_tag].get(orig_mat)
        if info is None:
            # Fallback simple wood material
            da = ensure_tex("td", "planks")
            mat_recs[new_mname] = (
                pack_tag(new_mname)
                + struct.pack("<I", 0)
                + pack_tag("standart_shader_nobump_nospec")
                + pack_tag(da)
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + pack_tag("none")
                + struct.pack("<4f", 16.0, 0.3, 0.3, 0.3)
            )
            return new_mname

        da = ensure_tex(src_tag, info["d1"])
        # Clear winter diffuse2/env slots from Deluge _W shaders
        db = "none"
        bp = ensure_tex(src_tag, info["bp"])
        ev = "none"
        sp = ensure_tex(src_tag, info["sp"])

        sh = sanitize_shader(info["shader"], has_bump=(bp != "none"), has_spec=(sp != "none"))
        if da == "none":
            # e.g. 'default' shadowbox material -> plain dark diffuse
            da = ensure_tex("td", "planks")
            sh = "simple_shader"
        # Ensure shader matches bound maps
        if "nobump" in sh:
            bp = "none"
        if "nospec" in sh or sh in ("simple_shader", "bump_static"):
            sp = "none"

        mat_recs[new_mname] = (
            pack_tag(new_mname)
            + struct.pack("<I", info["flags"])
            + pack_tag(sh)
            + pack_tag(da)
            + pack_tag(db)
            + pack_tag(bp)
            + pack_tag(ev)
            + pack_tag(sp)
            + info["tail16"]
        )
        return new_mname

    for src_tag, brf_path, mesh_map, body_map in import_jobs:
        assert brf_path.is_file(), f"Missing source BRF: {brf_path}"
        extracted = extract_meshes_raw(brf_path, mesh_map)
        for old_k, new_base in mesh_map.items():
            subs = extracted.get(new_base, [])
            assert subs, f"Failed to extract mesh {old_k!r} from {brf_path}"
            for idx, (old_sub, old_mat, flags4, rest) in enumerate(subs):
                sub_name = new_base if idx == 0 else f"{new_base}.{idx}"
                new_mat = ensure_mat(src_tag, old_mat)
                mesh_recs.append(pack_tag(sub_name) + flags4 + pack_tag(new_mat) + rest)

        if body_map:
            bodies = extract_bodies_raw(brf_path, body_map)
            for old_b, new_b in body_map.items():
                if new_b in bodies:
                    body_recs[new_b] = bodies[new_b]
                else:
                    print(f"  [NOTE] Body {old_b!r} not present in {brf_path.name} (prop will use '0')")

    mat_brf = RES_DIR / "tihr_naval_mat.brf"
    geo_brf = RES_DIR / "tihr_naval_geo.brf"
    write_full_brf(mat_brf, [("texture", list(tex_recs.values())), ("material", list(mat_recs.values()))])
    write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", list(body_recs.values()))])
    print(
        f"[OK] Built {mat_brf.name} ({len(tex_recs)} textures, {len(mat_recs)} materials) "
        f"& {geo_brf.name} ({len(mesh_recs)} submeshes, {len(body_recs)} collision bodies)"
    )
    print("  Bodies exported:", sorted(body_recs.keys()))


if __name__ == "__main__":
    main()
