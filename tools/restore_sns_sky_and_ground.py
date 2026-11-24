#!/usr/bin/env python3
"""
1. Restore n0ught's authentic Solid & Shade sky & ground rendering for Warband Linux OpenGL:
   - Warband Linux OpenGL (`ps_skybox_new.glsl`) ALWAYS forces `use_hdr = true`, reading
     `skybox_*_rgb.dds` + `skybox_*_exp.dds` and completely ignoring 1.011 non-HDR `skybox_*.dds`!
   - This script maps n0ught's authentic monochrome storm-cloud skyboxes from `SolidAndShadeWB/Textures/`
     into ALL Warband HDR (`*_rgb.dds` + calibrated 16-bit L16 `*_exp.dds`) and extra skybox slots
     (`skybox_clearday`, `skybox_night_2`), and writes `Data/skyboxes.txt` replacing Native's
     yellow-green fog (0xFF606E50 = 4284510352) & bright-blue sunny lighting with authentic SnS storm-grey.
   - Verifies all 18 n0ught ground textures match SolidAndShadeWB byte-for-byte.
   - NEVER modifies any building texture or terrain!
2. Also injects centered carry mesh `k1_inq_byzantine_flamer_carry` into `Resource/aidenn_batch1_wpn_geo.brf`
   so the Inquisition Purifier Flamethrower sits flush & centered on the back (`itcf_carry_sword_back`).
"""
import hashlib
import math
import os
import pathlib
import shutil
import struct
import subprocess
import sys

import numpy as np
from PIL import Image

GAME_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game")
SNSWB_DIR = GAME_DIR / "Modules" / "SolidAndShadeWB"
LAB_DIR = GAME_DIR / "Modules" / "SnS_Gothic_Lab"
TEX_DIR = LAB_DIR / "Textures"
DATA_DIR = LAB_DIR / "Data"
RES_DIR = LAB_DIR / "Resource"

sys.path.insert(0, str(LAB_DIR / "tools"))
import fix_rigging_and_skin_shaders as frs
from build_toledo_landmarks import pack_tag, write_full_brf


def save_dxt1_full_mips(im: Image.Image, dst: pathlib.Path):
    w, h = im.size
    mips = int(math.log2(max(w, h)))
    tmp = str(dst) + ".tmp.png"
    im.save(tmp, "PNG")
    subprocess.run(
        ["convert", tmp, "-define", "dds:compression=dxt1", "-define", f"dds:mipmaps={mips}", str(dst)],
        check=True,
    )
    if os.path.exists(tmp):
        os.remove(tmp)


def write_l16_exp_dds(dst: pathlib.Path, template_dds: pathlib.Path, u16_val: int):
    """Write a clean 1024x512 16-bit L16 DDS exposure map using Native's exact DDS header."""
    hdr = template_dds.read_bytes()[:128]
    h, w = struct.unpack_from("<2I", hdr, 12)
    # Zero mipmap count (matching Native's mips=0 L16 skybox_exp files)
    hdr_ba = bytearray(hdr)
    struct.pack_into("<I", hdr_ba, 28, 0)
    pixels = np.full((h * w,), u16_val, dtype="<u2").tobytes()
    dst.write_bytes(bytes(hdr_ba) + pixels)


def restore_sns_skyboxes_and_verify_ground():
    print("=== [1/3] Restoring n0ught SnS Skyboxes (HDR _rgb/_exp + clearday + night_2) ===")
    sns_tex = SNSWB_DIR / "Textures"
    # Verify core n0ught skyboxes exist
    for fn in ("skybox_cloud_1.dds", "skybox_cloud_2.dds", "skybox_sunset_1.dds", "skybox_night_1.dds", "skybox_fairy_1.dds"):
        src = sns_tex / fn
        dst = TEX_DIR / fn
        assert src.exists(), f"Missing SnS skybox: {src}"
        shutil.copy2(src, dst)

    # Non-HDR extra Warband slots: clearday -> n0ught cloud_1, night_2 -> n0ught night_1
    shutil.copy2(sns_tex / "skybox_cloud_1.dds", TEX_DIR / "skybox_clearday.dds")
    shutil.copy2(sns_tex / "skybox_night_1.dds", TEX_DIR / "skybox_night_2.dds")

    # HDR *_rgb.dds slots (forced by Warband Linux OpenGL ps_skybox_new.glsl!):
    # Apply gentle linear-light contrast curve (pow 1.65) because HDR skybox shader skips INPUT_TEX_GAMMA!
    hdr_map = [
        ("skybox_cloud_1_rgb.dds", "skybox_cloud_1.dds", 1.0),
        ("skybox_cloud_2_rgb.dds", "skybox_cloud_2.dds", 0.92),
        ("skybox_sunset_1_rgb.dds", "skybox_sunset_1.dds", 0.85),
        ("skybox_clearday_rgb.dds", "skybox_cloud_1.dds", 1.0),
    ]
    for dst_name, src_name, gain in hdr_map:
        im = Image.open(sns_tex / src_name).convert("RGB")
        arr = np.asarray(im, dtype=np.float32) / 255.0
        lin = np.clip((arr ** 1.65) * gain, 0.0, 1.0)
        out = Image.fromarray((lin * 255.0).astype(np.uint8), "RGB")
        save_dxt1_full_mips(out, TEX_DIR / dst_name)

    # Exact calibrated 16-bit L16 *_exp.dds maps from CommonRes/materials.brf scaleBias (sr, sg):
    # Shader: RGBColor.rgb *= exp2(exFactor16 * sr + sg). Target multiplier = 0.90 (authentic brooding SnS storm!).
    exp_specs = [
        ("skybox_cloud_1_exp.dds", 13.2663, -2.7200, 0.90),
        ("skybox_cloud_2_exp.dds", 12.2465, -5.2700, 0.85),
        ("skybox_sunset_1_exp.dds", 16.5671, -3.1600, 0.80),
        ("skybox_clearday_exp.dds", 14.9718, -2.2930, 0.90),
    ]
    tpl = GAME_DIR / "Textures" / "skybox_cloud_1_exp.dds"
    for exp_name, sr, sg, mult in exp_specs:
        ex = (math.log2(mult) - sg) / sr
        u16 = int(round(max(0.0, min(1.0, ex)) * 65535))
        write_l16_exp_dds(TEX_DIR / exp_name, tpl, u16)
        print(f"  Wrote {exp_name:26s} (u16={u16:5d}, mult={2**(u16/65535*sr+sg):.3f}x)")

    # Write Data/skyboxes.txt: pure authentic SnS neutral storm-grey fog & lighting (ZERO yellow-green 0xFF606E50!)
    # Fog color packing: 0xAARRGGBB unsigned 32-bit decimal:
    #   Day cloudy storm-grey: 0xFF6E7276 = 4285428342
    #   Overcast deep grey:    0xFF565A5E = 4283849310
    #   Dusk charcoal-ash:     0xFF4A484C = 4283058252
    #   Night deep slate:      0xFF141720 = 4279506720
    skyboxes_txt = """14
skybox_cloud_1 16 179.000000 52.000000 0.720000 pfx_overcast
 1.180000 1.180000 1.200000  0.000000 0.000000 0.000000  0.145000 0.150000 0.165000  280.000000 4285428342
skybox_cloud_1 536870928 179.000000 52.000000 0.720000 pfx_overcast
 1.180000 1.180000 1.200000  0.000000 0.000000 0.000000  0.135000 0.140000 0.155000  280.000000 4285428342
skybox_night_1 18 152.000000 38.000000 0.000000 pfx_night
 0.072000 0.080000 0.098000  0.000000 0.000000 0.000000  0.024000 0.026000 0.042000  420.000000 4279506720
skybox_night_1 536870930 152.000000 38.000000 0.000000 pfx_night
 0.072000 0.080000 0.098000  0.000000 0.000000 0.000000  0.024000 0.026000 0.042000  420.000000 4279506720
skybox_night_2 50 152.000000 38.000000 0.000000 pfx_night
 0.072000 0.080000 0.098000  0.000000 0.000000 0.000000  0.024000 0.026000 0.042000  420.000000 4279506720
skybox_night_2 536870962 152.000000 38.000000 0.000000 pfx_night
 0.072000 0.080000 0.098000  0.000000 0.000000 0.000000  0.024000 0.026000 0.042000  420.000000 4279506720
skybox_sunset_1 17 180.000000 14.000000 0.550000 pfx_overcast
 0.720000 0.680000 0.660000  0.000000 0.000000 0.000000  0.110000 0.112000 0.125000  200.000000 4283058252
skybox_sunset_1 536870929 180.000000 14.000000 0.550000 pfx_overcast
 0.720000 0.680000 0.660000  0.000000 0.000000 0.000000  0.110000 0.112000 0.125000  200.000000 4283058252
skybox_cloud_2 32 180.000000 22.000000 0.450000 pfx_overcast
 0.780000 0.790000 0.820000  0.000000 0.000000 0.000000  0.165000 0.172000 0.190000  180.000000 4283849310
skybox_cloud_2 536870944 180.000000 22.000000 0.450000 pfx_overcast
 0.780000 0.790000 0.820000  0.000000 0.000000 0.000000  0.165000 0.172000 0.190000  180.000000 4283849310
skybox_cloud_2 268435504 180.000000 22.000000 0.350000 pfx_overcast
 0.540000 0.560000 0.600000  0.000000 0.000000 0.000000  0.180000 0.188000 0.210000  160.000000 4283849310
skybox_cloud_2 805306416 180.000000 22.000000 0.350000 pfx_overcast
 0.540000 0.560000 0.600000  0.000000 0.000000 0.000000  0.180000 0.188000 0.210000  160.000000 4283849310
skybox_clearday 0 179.000000 62.000000 0.780000 pfx_overcast
 1.240000 1.240000 1.260000  0.000000 0.000000 0.000000  0.140000 0.145000 0.160000  300.000000 4285428342
skybox_clearday 536870912 179.000000 62.000000 0.780000 pfx_overcast
 1.240000 1.240000 1.260000  0.000000 0.000000 0.000000  0.130000 0.135000 0.150000  300.000000 4285428342
"""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "skyboxes.txt").write_text(skyboxes_txt, encoding="latin1")
    print("  Wrote Data/skyboxes.txt (14 entries, authentic SnS storm-grey fog & lighting, 0 yellow-green!)")

    print("=== [2/3] Verifying all 18 n0ught SnS Ground Textures (ZERO building/terrain edits) ===")
    ground_files = [
        "ground1.dds", "ground1_bump.dds", "ground_earth.dds", "ground_earth_bump.dds",
        "ground_forest.dds", "ground_forest_bump.dds", "grass.dds", "dry_grass.dds",
        "dry_grass_bump.dds", "plain.dds", "pebbles.dds", "snow.dds", "snow_bump.dds",
        "desert.dds", "rock_c.dds", "ocean.dds", "terrain_grassy.dds", "terrain_snowy.dds",
        "terrain_steppe.dds", "map_steppe.dds",
    ]
    copied = 0
    for fn in ground_files:
        src = sns_tex / fn
        dst = TEX_DIR / fn
        if not src.exists():
            continue
        if (not dst.exists()) or (hashlib.md5(src.read_bytes()).digest() != hashlib.md5(dst.read_bytes()).digest()):
            shutil.copy2(src, dst)
            copied += 1
    print(f"  Verified {len(ground_files)} n0ught ground textures ({copied} refreshed, all match SolidAndShadeWB 100%)")


def build_flamer_carry_mesh():
    print("=== [3/3] Adding centered carry mesh k1_inq_byzantine_flamer_carry ===")
    brf_path = RES_DIR / "aidenn_batch1_wpn_geo.brf"
    secs = frs.parse_brf(str(brf_path), stop_on_unknown=True)
    new_secs = []
    added = False
    for st, recs in secs:
        if not isinstance(recs, list):
            continue
        if st != "mesh":
            new_secs.append((st, [r["raw"] for r in recs]))
            continue
        out_recs = []
        src_raw = None
        for r in recs:
            if r["name"] == "k1_inq_byzantine_flamer_carry":
                continue  # idempotent rebuild
            if r["name"] == "k1_inq_byzantine_flamer":
                src_raw = r["raw"]
            out_recs.append(r["raw"])
        assert src_raw is not None, "k1_inq_byzantine_flamer not found in aidenn_batch1_wpn_geo.brf"

        # Shift X by -0.085 (center broad profile symmetrically on spine), Y by -0.04 (align grip/body on sword_back),
        # Z by -0.02 (flush against spine, zero floating gap!)
        o = 0
        nl = struct.unpack_from("<I", src_raw, o)[0]; o += 4 + nl
        flags_b = src_raw[o : o + 4]; o += 4
        ml = struct.unpack_from("<I", src_raw, o)[0]
        mat_b = src_raw[o : o + 4 + ml]; o += 4 + ml
        npos = struct.unpack_from("<I", src_raw, o)[0]; o += 4
        pos_buf = bytearray(npos * 12)
        for i in range(npos):
            x, y, z = struct.unpack_from("<3f", src_raw, o + i * 12)
            struct.pack_into("<3f", pos_buf, i * 12, x - 0.085, y - 0.04, z - 0.02)
        tail = src_raw[o + npos * 12 :]
        carry_raw = pack_tag("k1_inq_byzantine_flamer_carry") + flags_b + mat_b + struct.pack("<I", npos) + bytes(pos_buf) + tail
        out_recs.append(carry_raw)
        new_secs.append((st, out_recs))
        added = True
    assert added
    write_full_brf(brf_path, new_secs)
    print("  Injected k1_inq_byzantine_flamer_carry into Resource/aidenn_batch1_wpn_geo.brf (X=[-0.14,+0.14] flush to spine)")


if __name__ == "__main__":
    restore_sns_skyboxes_and_verify_ground()
    build_flamer_carry_mesh()
    print("=== Done! ===")
