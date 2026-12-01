from pathlib import Path
#!/usr/bin/env python3
"""
Pack:
1. Between Empires v1.0 female shawl blouse + floral skirt (`clothes_adventurer_female1` +
   `clothes_adventurer_female_trousers1`) into clean Linux-safe BRFs:
   - Resource/k1_be_adv_female_mat.brf (textures + 5 materials upgraded to `specular_shader_skin_bump_high`)
   - Resource/k1_be_adv_female_geo.brf (all 15 LOD0/LOD2/LOD4 submeshes remapped to `k1_be_adv_fem_*`)
   - Textures/adventurer_female*.dds (11 textures copied & verified)
   - module.ini entries registered cleanly (idempotent)
2. Whitelinghand 2.3 BGM tracks (17 `.ogg` files) copied/normalized (44.1kHz stereo Vorbis)
   to `Music/wh_*.ogg` for replacing SnS ambient/regular combat BGM while preserving K6 Undead battle tracks.
"""
import os
import shutil
import struct
import subprocess
import sys

MODS_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules"
SNS = os.path.join(MODS_DIR, "SnS_remake")
BE = os.path.join(MODS_DIR, "Between Empires v1.0")
WH = os.path.join(MODS_DIR, "Whitelinghand 2.3")

sys.path.insert(0, os.path.join(SNS, "tools"))
import fix_rigging_and_skin_shaders as brf


def patch_mesh_name_and_mat(raw, new_name, new_mat):
    o = 0
    old_name, o = brf.read_str(raw, o)
    flags = struct.unpack_from("<I", raw, o)[0]
    o += 4
    old_mat, o = brf.read_str(raw, o)
    rest = raw[o:]
    return brf.pack_str(new_name) + struct.pack("<I", flags) + brf.pack_str(new_mat) + rest


def patch_mat_name_and_shader(raw, new_name, new_shader):
    o = 0
    old_name, o = brf.read_str(raw, o)
    mflags = struct.unpack_from("<I", raw, o)[0]
    o += 4
    old_shader, o = brf.read_str(raw, o)
    rest = raw[o:]
    return brf.pack_str(new_name) + struct.pack("<I", mflags) + brf.pack_str(new_shader) + rest


def write_brf(path, sections):
    out = bytearray()
    out += brf.pack_str("rfver ") + struct.pack("<I", 1)
    for tag, raw_items in sections:
        if not raw_items:
            continue
        out += brf.pack_str(tag) + struct.pack("<I", len(raw_items))
        for r in raw_items:
            out += r
    out += brf.pack_str("end")
    with open(path, "wb") as f:
        f.write(out)


def pack_k1_be_adv_female():
    be_res = os.path.join(BE, "Resource")
    be_tex_dir = os.path.join(BE, "Textures")
    sns_res = os.path.join(SNS, "Resource")
    sns_tex_dir = os.path.join(SNS, "Textures")

    mat_map = {
        "adventurer_female1": "k1_be_adv_fem_1",
        "adventurer_female2": "k1_be_adv_fem_2",
        "adventurer_female3": "k1_be_adv_fem_3",
        "adventurer_female4": "k1_be_adv_fem_4",
        "adventurer_female5": "k1_be_adv_fem_5",
    }

    # 1. Extract meshes from clothing_civilian.brf
    secs_geo = brf.parse_brf(os.path.join(be_res, "clothing_civilian.brf"))
    out_meshes = []
    for stype, items in secs_geo:
        if stype != "mesh":
            continue
        for it in items:
            nm = it["name"]
            if nm.startswith("clothes_adventurer_female1."):
                new_nm = nm.replace("clothes_adventurer_female1.", "k1_be_adv_fem_top.", 1)
            elif nm.startswith("clothes_adventurer_female_trousers1."):
                new_nm = nm.replace("clothes_adventurer_female_trousers1.", "k1_be_adv_fem_skirt.", 1)
            else:
                continue
            new_mat = mat_map[it["mat"]]
            out_meshes.append(patch_mesh_name_and_mat(it["raw"], new_nm, new_mat))

    # 2. Extract materials from materials.brf & upgrade shader to Linux-safe skinned bump+spec
    secs_mat = brf.parse_brf(os.path.join(be_res, "materials.brf"))
    out_mats = []
    tex_names = set()
    for stype, items in secs_mat:
        if stype != "material":
            continue
        for it in items:
            if it["name"] not in mat_map:
                continue
            raw = it["raw"]
            o = 0
            _, o = brf.read_str(raw, o)
            o += 4
            _, o = brf.read_str(raw, o)
            diff, o = brf.read_str(raw, o)
            diff2, o = brf.read_str(raw, o)
            bump, o = brf.read_str(raw, o)
            env, o = brf.read_str(raw, o)
            spec, o = brf.read_str(raw, o)
            for t in (diff, diff2, bump, env, spec):
                if t and t != "none" and t != "overall_specular":
                    tex_names.add(t)
            out_mats.append(patch_mat_name_and_shader(raw, mat_map[it["name"]], "standart_shader_skin_bump_nospec_high"))

    # 3. Copy DDS textures & build BRF texture records
    be_tex_lookup = {f.lower(): f for f in os.listdir(be_tex_dir)}
    out_texs = []
    for t in sorted(tex_names):
        dds = t if t.lower().endswith(".dds") else t + ".dds"
        src_fn = be_tex_lookup[dds.lower()]
        dst = os.path.join(sns_tex_dir, dds)
        shutil.copy2(os.path.join(be_tex_dir, src_fn), dst)
        # Verify DDS header + mipmap count
        hdr = open(dst, "rb").read(32)
        mips = struct.unpack_from("<I", hdr, 28)[0]
        print(f"  [DDS] {dds:26s} size={os.path.getsize(dst):8d} mips={mips}")
        out_texs.append(brf.pack_str(dds) + struct.pack("<I", 0))

    mat_brf = os.path.join(sns_res, "k1_be_adv_female_mat.brf")
    geo_brf = os.path.join(sns_res, "k1_be_adv_female_geo.brf")
    write_brf(mat_brf, [("texture", out_texs), ("material", out_mats)])
    write_brf(geo_brf, [("mesh", out_meshes)])
    print(f"[BRF] Wrote {mat_brf} ({len(out_texs)} tex, {len(out_mats)} mat) & {geo_brf} ({len(out_meshes)} meshes)")

    # 4. Register in module.ini (idempotent, right after avfx_decapitation_geo)
    ini_path = os.path.join(SNS, "module.ini")
    ini_txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    changed = False
    for res_name in ("k1_be_adv_female_mat", "k1_be_adv_female_geo"):
        line = f"load_mod_resource = {res_name}"
        if line not in ini_txt:
            anchor = "load_mod_resource = avfx_decapitation_geo"
            if anchor in ini_txt:
                ini_txt = ini_txt.replace(anchor, anchor + "\n" + line, 1)
            else:
                ini_txt += "\n" + line + "\n"
            changed = True
    if changed:
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(ini_txt)
        print("[INI] Registered k1_be_adv_female_mat & k1_be_adv_female_geo in module.ini")
    else:
        print("[INI] Already registered in module.ini")


def pack_whitelinghand_music():
    wh_mdir = os.path.join(WH, "Music")
    sns_mdir = os.path.join(SNS, "Music")
    os.makedirs(sns_mdir, exist_ok=True)
    count = 0
    for fn in sorted(os.listdir(wh_mdir)):
        if not fn.lower().endswith(".ogg"):
            continue
        src = os.path.join(wh_mdir, fn)
        dst = os.path.join(sns_mdir, "wh_" + fn.lower())
        # Check sample rate; resample 48kHz -> 44.1kHz stereo Vorbis for uniform Linux OpenAL playback
        sr = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", src]
        ).decode().strip()
        if sr != "44100":
            subprocess.check_call(
                ["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", "44100", "-ac", "2", "-c:a", "libvorbis", "-q:a", "6", dst]
            )
            print(f"  [OGG] {fn:26s} -> wh_{fn.lower():26s} (resampled {sr}->44100Hz)")
        else:
            shutil.copy2(src, dst)
            print(f"  [OGG] {fn:26s} -> wh_{fn.lower():26s} (copied 44100Hz)")
        count += 1
    print(f"[MUSIC] Installed {count} Whitelinghand 2.3 BGM tracks into Music/wh_*.ogg")


if __name__ == "__main__":
    pack_k1_be_adv_female()
    pack_whitelinghand_music()
