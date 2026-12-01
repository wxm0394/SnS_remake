from pathlib import Path
#!/usr/bin/env python3
"""Extract & pack 29 curated armors from Mundus Igne et Gladio & Between Empires v1.0
into clean Linux-safe BRFs (aidenn_ext_v2_mat.brf + aidenn_ext_v2_geo.brf) with
full-mipmap DXT1/DXT5 Textures/ext_v2_*.dds and zero naming collisions."""
import os, struct, glob, math, subprocess, tempfile

GAME = str(Path(__file__).resolve().parent.parent.parent.parent)
MODS = f"{GAME}/Modules"
LAB  = f"{MODS}/SnS_remake"
RES  = f"{LAB}/Resource"
TEX  = f"{LAB}/Textures"

WANTED = {
    "Mundus Igne et Gladio": [
        "breastplate_on_black",
        "gothic_armor_France",
        "bnw_armour_hr",
        "acb1_body",
        "breastplate_on_empire",
        "bnw_armour_spa",
        "bnw_armour_mil",
    ],
    "Between Empires v1.0": [
        "ria_infantry2",
        "ria_infantry5",
        "ria_infantry8",
        "ria_infantry14",
        "ria_infantry17",
        "ria_cavalry1",
        "ria_cavalry3",
        "ria_cavalry4",
        "ria_leader1",
        "lou_infantry3",
        "lou_infantry10",
        "clothes_urban_male4",
        "clothes_urban_male5",
        "clothes_urban_male6",
        "clothes_urban_male7",
        "clothes_urban_male8",
        "clothes_rural_male1",
        "clothes_rural_male2",
        "urban_dress3",
        "urban_dress4",
        "rural_dress1",
        "rural_dress2",
    ],
}

def read_str(buf, o):
    l = struct.unpack_from("<I", buf, o)[0]
    return buf[o+4:o+4+l].decode("latin1"), o+4+l

def pack_str(s):
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b

def scan_mod(mod_name, wanted_bases):
    mod_dir = f"{MODS}/{mod_name}"
    found_meshes = []  # (name, mflags, mat, tail_bytes_after_mat)
    mat_map = {}       # mat_name -> (flags, shader, diff, diff2, bump, env, spec_tex, spec_rgba)
    for brf in sorted(glob.glob(f"{mod_dir}/Resource/*.brf")):
        buf = open(brf, "rb").read()
        o = 0
        try:
            while o < len(buf):
                tag, o = read_str(buf, o)
                if tag == "end": break
                elif tag == "rfver ": o += 4
                elif tag == "texture":
                    cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                    for _ in range(cnt): _, o = read_str(buf, o); o += 4
                elif tag == "material":
                    cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                    for _ in range(cnt):
                        mn, o = read_str(buf, o)
                        fl = struct.unpack_from("<I", buf, o)[0]; o += 4
                        sh, o = read_str(buf, o)
                        d, o = read_str(buf, o); d2, o = read_str(buf, o)
                        b, o = read_str(buf, o); e, o = read_str(buf, o); s, o = read_str(buf, o)
                        spec = struct.unpack_from("<4f", buf, o); o += 16
                        mat_map[mn] = (fl, sh, d, d2, b, e, s, spec)
                elif tag == "mesh":
                    cnt = struct.unpack_from("<I", buf, o)[0]; o += 4
                    for _ in range(cnt):
                        name, o = read_str(buf, o)
                        mflags = struct.unpack_from("<I", buf, o)[0]; o += 4
                        mat, o = read_str(buf, o)
                        tail_start = o
                        pc = struct.unpack_from("<I", buf, o)[0]; o += 4 + 12 * pc
                        bc = struct.unpack_from("<I", buf, o)[0]; o += 4
                        max_bid = -1
                        for _b in range(bc):
                            bid = struct.unpack_from("<i", buf, o)[0]
                            n = struct.unpack_from("<I", buf, o + 4)[0]; o += 8 + 8 * n
                            if bid > max_bid: max_bid = bid
                        ef = struct.unpack_from("<I", buf, o)[0]; o += 4
                        for _f in range(ef):
                            o += 4
                            p2 = struct.unpack_from("<I", buf, o)[0]; o += 4 + 12 * p2
                            n2 = struct.unpack_from("<I", buf, o)[0]; o += 4 + 12 * n2
                        vc = struct.unpack_from("<I", buf, o)[0]; o += 4
                        wb = bool(mflags & 0x20000); tan = bool(mflags & 0x10000)
                        stride = (28 + (13 if tan else 0)) if wb else 36
                        o += stride * vc
                        tc = struct.unpack_from("<I", buf, o)[0]; o += 4 + 12 * tc
                        tail = buf[tail_start:o]
                        if ".lod" in name: continue
                        base = name.split(".")[0]
                        if base in wanted_bases:
                            assert vc < 65535, f"Vertex overflow on {name}: {vc}"
                            assert max_bid < 20, f"Bone ID >= 20 on {name}: {max_bid}"
                            found_meshes.append((name, mflags, mat, tail, vc, tc, bc))
                else:
                    break
        except Exception:
            pass
    return found_meshes, mat_map

def find_dds(mod_name, tname):
    base = tname[:-4] if tname.lower().endswith(".dds") else tname
    low_target = (base + ".dds").lower()
    for td in [f"{MODS}/{mod_name}/Textures", f"{LAB}/Textures", f"{GAME}/Textures"]:
        if not os.path.isdir(td): continue
        for cand in [f"{td}/{base}.dds", f"{td}/{tname}", f"{td}/{base.lower()}.dds"]:
            if os.path.exists(cand): return cand
        for fn in os.listdir(td):
            if fn.lower() == low_target:
                return f"{td}/{fn}"
    return None

def ensure_full_mipmap_dds(src_dds, dst_dds):
    b = open(src_dds, "rb").read()
    h, w = struct.unpack_from("<II", b, 12)
    mips = struct.unpack_from("<I", b, 28)[0]
    fourcc = b[84:88].decode("latin1")
    full_mips = int(math.log2(max(w, h))) + 1
    bs = 8 if fourcc == "DXT1" else 16
    exp = 128; cw, ch = w, h
    for _ in range(max(1, mips)):
        exp += max(1, (cw+3)//4) * max(1, (ch+3)//4) * bs
        cw = max(1, cw//2); ch = max(1, ch//2)
    if mips == full_mips and len(b) == exp and fourcc in ("DXT1", "DXT5"):
        with open(dst_dds, "wb") as f: f.write(b)
        return f"COPY {w}x{h} {fourcc} {mips}/{full_mips}"
    target_comp = "dxt5" if fourcc in ("DXT3", "DXT5") else "dxt1"
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        png = tf.name
    tmp = dst_dds + ".tmp.dds"
    try:
        subprocess.check_call(["convert", f"{src_dds}[0]", png])
        subprocess.check_call([
            "convert", png,
            "-define", f"dds:compression={target_comp}",
            "-define", f"dds:mipmaps={full_mips}",
            tmp
        ])
        os.replace(tmp, dst_dds)
        return f"REBUILD {w}x{h} {fourcc}({mips})->{target_comp.upper()}({full_mips}/{full_mips})"
    finally:
        if os.path.exists(png): os.unlink(png)
        if os.path.exists(tmp): os.unlink(tmp)

def safe_id(s):
    return "".join(c if c.isalnum() or c == "_" else "_" for c in s.lower())

out_textures = {}   # tex_name_dds -> flags
out_materials = {}  # mat_name -> (flags, shader, diff_dds)
out_meshes = []     # (new_name, mflags, new_mat, tail)
seen_mesh_names = set()

for mod_name, bases in WANTED.items():
    tag = "mnd" if "Mundus" in mod_name else "be"
    fmeshes, mat_map = scan_mod(mod_name, set(bases))
    found_bases = set(m[0].split(".")[0] for m in fmeshes)
    missing = set(bases) - found_bases
    assert not missing, f"Missing meshes in {mod_name}: {missing}"
    print(f"=== {mod_name}: {len(fmeshes)} mesh parts across {len(found_bases)}/{len(bases)} bases ===")

    for orig_name, mflags, orig_mat, tail, vc, tc, bc in fmeshes:
        # Prefix mesh name cleanly while preserving Warband submesh dot suffix!
        if "." in orig_name:
            base, suf = orig_name.split(".", 1)
            new_name = f"ext_v2_{base}.{suf}"
        else:
            new_name = f"ext_v2_{orig_name}"
        if new_name in seen_mesh_names:
            continue
        seen_mesh_names.add(new_name)

        assert orig_mat in mat_map, f"Material {orig_mat!r} not found in {mod_name} for {orig_name}"
        fl, sh, diff, diff2, bump, env, spec_tex, spec_rgba = mat_map[orig_mat]
        src_dds = find_dds(mod_name, diff)
        assert src_dds, f"Texture {diff!r} not found in {mod_name} for mat {orig_mat}"

        tex_stem = f"ext_v2_{tag}_{safe_id(diff[:-4] if diff.lower().endswith('.dds') else diff)}"
        tex_dds_name = tex_stem + ".dds"
        dst_dds = f"{TEX}/{tex_dds_name}"
        if tex_dds_name not in out_textures:
            status = ensure_full_mipmap_dds(src_dds, dst_dds)
            out_textures[tex_dds_name] = 0
            print(f"  TEX {tex_dds_name:44s} <- {os.path.basename(src_dds):32s} [{status}]")

        # Keep alpha-test flag ONLY if original material had it (bit 0x8000000 or 0x1000..0x2000), otherwise 0x0
        clean_fl = (fl & 0x08003000) if (fl & 0x08000000) else 0
        # Rigged armor -> standart_shader_skin_nobump_nospec (100% Linux OpenGL rock-solid!)
        clean_sh = "standart_shader_skin_nobump_nospec" if bc > 0 else "standart_shader_nobump_nospec"
        mat_key = f"ext_v2_{tag}_{safe_id(orig_mat)}"
        if mat_key not in out_materials:
            out_materials[mat_key] = (clean_fl, clean_sh, tex_dds_name)

        out_meshes.append((new_name, mflags, mat_key, tail))

# Write aidenn_ext_v2_mat.brf
mat_buf = bytearray()
mat_buf += pack_str("rfver ") + struct.pack("<I", 1)
mat_buf += pack_str("texture") + struct.pack("<I", len(out_textures))
for tn, tfl in sorted(out_textures.items()):
    mat_buf += pack_str(tn) + struct.pack("<I", tfl)
mat_buf += pack_str("material") + struct.pack("<I", len(out_materials))
for mn, (mfl, msh, mdiff) in sorted(out_materials.items()):
    mat_buf += pack_str(mn) + struct.pack("<I", mfl)
    for s in (msh, mdiff, "none", "none", "none", "none"):
        mat_buf += pack_str(s)
    mat_buf += struct.pack("<4f", 0.0, 0.0, 0.0, 0.0)
mat_buf += pack_str("end")
with open(f"{RES}/aidenn_ext_v2_mat.brf", "wb") as f:
    f.write(mat_buf)

# Write aidenn_ext_v2_geo.brf
geo_buf = bytearray()
geo_buf += pack_str("rfver ") + struct.pack("<I", 1)
geo_buf += pack_str("mesh") + struct.pack("<I", len(out_meshes))
for mname, mflags, mmat, tail in out_meshes:
    geo_buf += pack_str(mname) + struct.pack("<I", mflags) + pack_str(mmat) + tail
geo_buf += pack_str("end")
with open(f"{RES}/aidenn_ext_v2_geo.brf", "wb") as f:
    f.write(geo_buf)

print(f"\nPacked {len(out_textures)} DDS textures, {len(out_materials)} materials -> aidenn_ext_v2_mat.brf")
print(f"Packed {len(out_meshes)} mesh parts -> aidenn_ext_v2_geo.brf")

# Register in module.ini right after k3_brass_clockwork_steed_geo
ini_path = f"{LAB}/module.ini"
ini = open(ini_path, encoding="utf-8").read()
if "load_mod_resource = aidenn_ext_v2_mat" not in ini:
    anchor = "load_mod_resource = k3_brass_clockwork_steed_geo"
    assert anchor in ini, "Anchor missing in module.ini"
    ini = ini.replace(
        anchor,
        anchor + "\nload_mod_resource = aidenn_ext_v2_mat\nload_mod_resource = aidenn_ext_v2_geo",
        1
    )
    open(ini_path, "w", encoding="utf-8").write(ini)
    print("Registered aidenn_ext_v2_mat & aidenn_ext_v2_geo in module.ini")
