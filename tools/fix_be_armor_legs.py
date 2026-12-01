from pathlib import Path
#!/usr/bin/env python3
"""
Fix missing pelvis/thighs on all 17 torso-only Between Empires male armors in
`Resource/aidenn_ext_v2_geo.brf` (e.g. Siberian Snow-Field Jaeger / vaegir_skirmisher
and 16 other RIA/LOU/Victorian civilian coats).

Root cause:
  Between Empires splits male uniforms into torso coats (Z >= 0.62..0.94) and
  full-length trousers+boots (Z = 0.00..1.10) in the foot slot. When paired with
  standard Warband/CWR shin-only boots (Z = 0.00..0.52), the thighs/pelvis vanish.

Fix:
  Extract authentic rigged Between Empires trousers (cut cleanly at Z >= 0.35 so
  they tuck seamlessly inside ANY Warband/CWR boot with zero overlap), ensure
  full-mipmap DXT1 DDS textures + Linux-safe `standart_shader_skin_nobump_nospec`
  materials in `aidenn_ext_v2_mat.brf`, and attach matching rigged trouser submeshes
  to all 17 torso-only BE armors (dropping trouser-less LODs so legs never pop out).
"""
import math
import os
import pathlib
import shutil
import struct
import subprocess
import sys

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
BE_DIR = GAME_DIR / "Modules" / "Between Empires v1.0"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

sys.path.insert(0, str(LAB_DIR / "tools"))
from pack_acw_ports import build_brf, pack_tag, scan_brf_file
from k4_upgrade_assets import make_mat_raw, make_tex_raw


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


def slice_rigged_trousers(raw: bytes, parsed_m: dict, new_name: str, new_mat: str, cut_z_below=0.35) -> bytes:
    r = bws._R(raw)
    _ = r.tag()
    _flags = r.u32()
    _ = r.tag()
    pos_cnt = r.u32()
    orig_pos = [struct.unpack_from("<3f", raw, r.o + i * 12) for i in range(pos_cnt)]
    r.skip(12 * pos_cnt)
    bcnt = r.u32()

    kept_bones = []
    for _ in range(bcnt):
        bidx = r.u32()
        cnt = r.u32()
        pairs = []
        for _ in range(cnt):
            vi = r.u32()
            w = struct.unpack_from("<f", raw, r.o)[0]
            r.skip(4)
            pairs.append((vi, w))
        kept_bones.append((bidx, pairs))

    bad_pos = {pi for pi, (_, _, z) in enumerate(orig_pos) if z < cut_z_below}
    vtx_pos = parsed_m["vtx_pos"]
    kept_tris = [
        (a, b, c)
        for (a, b, c) in parsed_m["tris"]
        if vtx_pos[a] not in bad_pos and vtx_pos[b] not in bad_pos and vtx_pos[c] not in bad_pos
    ]
    assert kept_tris, f"No triangles left after slicing {new_name}"

    parts = [
        pack_tag(new_name),
        struct.pack("<I", 0x20000 if bcnt > 0 else 0),
        pack_tag(new_mat),
        struct.pack("<I", pos_cnt),
        b"".join(struct.pack("<3f", x, y, z) for x, y, z in orig_pos),
        struct.pack("<I", len(kept_bones)),
    ]
    for bidx, pairs in kept_bones:
        parts.append(struct.pack("<2I", bidx, len(pairs)))
        parts.append(b"".join(struct.pack("<If", vi, w) for vi, w in pairs))
    parts.append(struct.pack("<I", 0))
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


TROUSER_SPECS = {
    "ria_inf": ("clothing_ria.brf", "ria_infantry_trousers1", "ext_v2_be_ria_inf_trousers", "ria_trousers_infantry1.dds", 0.35),
    "ria_cav": ("clothing_ria.brf", "ria_cavalry_trousers1", "ext_v2_be_ria_cav_trousers", "ria_trousers_cavalry1.dds", 0.35),
    "lou_inf": ("clothing_lou.brf", "lou_infantry_trousers1", "ext_v2_be_lou_inf_trousers", "lou_trousers_infantry1.dds", 0.35),
    "civ_male": ("clothing_civilian.brf", "clothes_urban_male_trousers1.1", "ext_v2_be_civ_trousers", "adventurer_male_trousers1.dds", 0.32),
}

ARMOR_TO_TROUSER = {
    "ext_v2_ria_infantry2": "ria_inf",
    "ext_v2_ria_infantry5": "ria_inf",
    "ext_v2_ria_infantry8": "ria_inf",
    "ext_v2_ria_infantry14": "ria_inf",
    "ext_v2_ria_infantry17": "ria_cav",
    "ext_v2_ria_cavalry1": "ria_cav",
    "ext_v2_ria_cavalry4": "ria_cav",
    "ext_v2_ria_leader1": "ria_cav",
    "ext_v2_lou_infantry3": "lou_inf",
    "ext_v2_lou_infantry10": "lou_inf",
    "ext_v2_clothes_urban_male4": "civ_male",
    "ext_v2_clothes_urban_male5": "civ_male",
    "ext_v2_clothes_urban_male6": "civ_male",
    "ext_v2_clothes_urban_male7": "civ_male",
    "ext_v2_clothes_urban_male8": "civ_male",
    "ext_v2_clothes_rural_male1": "civ_male",
    "ext_v2_clothes_rural_male2": "civ_male",
}


def find_ci(folder: pathlib.Path, filename: str) -> pathlib.Path:
    low = filename.lower()
    for f in folder.iterdir():
        if f.name.lower() == low:
            return f
    raise FileNotFoundError(f"{filename} not found in {folder}")


def main():
    mat_brf = RES_DIR / "aidenn_ext_v2_mat.brf"
    geo_brf = RES_DIR / "aidenn_ext_v2_geo.brf"
    for p in (mat_brf, geo_brf):
        bak = p.with_suffix(".brf.bak_pre_legs")
        if not bak.exists():
            shutil.copy2(p, bak)

    # 1. Copy full-mipmap DDS textures + prepare sliced trouser templates
    be_tex_dir = BE_DIR / "Textures"
    trouser_src = {}
    new_tex_map = {}
    new_mat_map = {}
    for key, (brf_name, mesh_name, mat_name, dds_name, z_cut) in TROUSER_SPECS.items():
        src_dds = find_ci(be_tex_dir, dds_name)
        dst_dds_name = f"{mat_name}.dds"
        ensure_full_mipmap_dds(src_dds, TEX_DIR / dst_dds_name)
        new_tex_map[dst_dds_name] = make_tex_raw(dst_dds_name)
        new_mat_map[mat_name] = make_mat_raw(mat_name, 0, "standart_shader_skin_nobump_nospec", mat_name)

        src_brf = str(BE_DIR / "Resource" / brf_name)
        sc = scan_brf_file(src_brf, store_raw=True)
        ms, _, _ = bws.parse_brf(src_brf)
        trouser_src[key] = (get_raw(sc["mesh"][mesh_name]), ms[mesh_name], mat_name, z_cut)
        print(f"Prepared trouser template [{key}]: {brf_name}::{mesh_name} -> mat={mat_name}, tex={dst_dds_name}")

    # 2. Update aidenn_ext_v2_mat.brf (idempotent)
    sc_mat = scan_brf_file(str(mat_brf), store_raw=True)
    tex_entries = [get_raw(info) for tn, info in sc_mat.get("texture", {}).items() if tn not in new_tex_map]
    tex_entries.extend(new_tex_map.values())
    mat_entries = [get_raw(info) for mn, info in sc_mat.get("material", {}).items() if mn not in new_mat_map]
    mat_entries.extend(new_mat_map.values())
    build_brf(str(mat_brf), [("texture", tex_entries), ("material", mat_entries)])
    print(f"Updated {mat_brf.name}: {len(tex_entries)} textures, {len(mat_entries)} materials.")

    # 3. Update aidenn_ext_v2_geo.brf: strip old grafted submeshes/LODs on target 17, graft rigged trousers
    sc_geo = scan_brf_file(str(geo_brf), store_raw=True)
    kept_meshes = []
    used_sub_idx = {}
    for mname, info in sc_geo.get("mesh", {}).items():
        base = mname.split(".")[0]
        if base in ARMOR_TO_TROUSER:
            if ".lod" in mname.lower():
                continue  # drop trouserless LODs so thighs never vanish at distance!
            if mname.endswith(".9"):
                continue  # idempotent re-run
            parts = mname.split(".")
            if len(parts) == 2 and parts[1].isdigit():
                used_sub_idx.setdefault(base, set()).add(int(parts[1]))
        kept_meshes.append(get_raw(info))

    added = 0
    for base, tkey in sorted(ARMOR_TO_TROUSER.items()):
        t_raw, t_parsed, t_mat, z_cut = trouser_src[tkey]
        # Pick `.9` cleanly (always free; Warband loads all <base>.<num> submeshes!)
        sub_name = f"{base}.9"
        graft_raw = slice_rigged_trousers(t_raw, t_parsed, sub_name, t_mat, cut_z_below=z_cut)
        kept_meshes.append(graft_raw)
        added += 1

    build_brf(str(geo_brf), [("mesh", kept_meshes)])
    print(f"Updated {geo_brf.name}: grafted rigged trousers onto {added}/17 BE armors ({len(kept_meshes)} total meshes).")

    # 4. Verify min_Z across all 29 armors in aidenn_ext_v2_geo.brf
    ms_check, _, _ = bws.parse_brf(str(geo_brf))
    by_base = {}
    for n, m in ms_check.items():
        if ".lod" in n.lower():
            continue
        base = n.split(".")[0]
        # Compute minZ only over vertices used by kept_tris!
        used_pos_idx = {m["vtx_pos"][vi] for tri in m["tris"] for vi in tri}
        zs = [m["pos"][pi][2] for pi in used_pos_idx]
        if zs:
            by_base.setdefault(base, []).append(min(zs))
    bad = [(b, min(zs)) for b, zs in sorted(by_base.items()) if min(zs) > 0.50]
    print(f"Verification: {len(by_base)} total armors, remaining NO_LEGS (minZ > 0.50): {bad}")
    assert not bad, f"Still have legless armors: {bad}"


if __name__ == "__main__":
    main()
