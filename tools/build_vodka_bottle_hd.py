#!/usr/bin/env python3
"""
Convert uploaded LithuanianVodka.blend into an optimized Warband BRF weapon mesh:
  - Decimated smoothly to ~800 tris, scaled to 0.30m height upright along +Z (matching ale_bottle grip!)
  - Generates crisp 512x512 vintage vodka bottle DDS diffuse + specular with full mipmaps (DXT1)
  - Packs Resource/vaeg_vodka_bottle_mat.brf and Resource/vaeg_vodka_bottle_geo.brf
  - Boosts glass-shatter sounds by +20% (+1.6 dB) into Sounds/vaeg_vodka_shatter_1..4.ogg
"""
import json
import math
import os
import struct
import subprocess
import tempfile
from PIL import Image, ImageDraw

MOD = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
BLEND = "/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e/.user_uploaded/media_1795692792086_0856082a.blend"
RES = os.path.join(MOD, "Resource")
TEX = os.path.join(MOD, "Textures")
SND = os.path.join(MOD, "Sounds")


def pack_str(s):
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def export_blend_geometry(out_json):
    script = f"""
import bpy, bmesh, json, math, mathutils

o = bpy.data.objects["Lithuanian"]
bpy.context.view_layer.objects.active = o
o.select_set(True)

# Decimate smoothly down to ~12% (~800 quads/tris) preserving UV seams & bottle silhouette
mod = o.modifiers.new("Decimate", "DECIMATE")
mod.ratio = 0.115
bpy.ops.object.modifier_apply(modifier=mod.name)

# Triangulate cleanly
bm = bmesh.new()
bm.from_mesh(o.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(o.data)
bm.free()

m = o.data
m.calc_normals_split()
xs = [v.co.x for v in m.vertices]
ys = [v.co.y for v in m.vertices]
zs = [v.co.z for v in m.vertices]
cx = (min(xs) + max(xs)) * 0.5
cy = (min(ys) + max(ys)) * 0.5
zmin, zmax = min(zs), max(zs)
h = zmax - zmin
# Scale to realistic 0.30m vodka bottle height; place grip origin near lower-mid body (Z in [-0.03, +0.27])
scale = 0.30 / h

# Warband X-mirror convention: flip X or keep symmetrical bottle centered (x_wb = -x_bl, y_wb = y_bl, z_wb = z_bl)
positions = []
for v in m.vertices:
    px = -(v.co.x - cx) * scale
    py = (v.co.y - cy) * scale
    pz = (v.co.z - zmin) * scale - 0.03
    positions.append([px, py, pz])

# Compute clean cylindrical UVs directly from bottle geometry so label, shoulder, foil neck & cap align 100% seamlessly!
verts = []
vert_map = {{}}
tris = []
for poly in m.polygons:
    l_idx = list(poly.loop_indices)
    # Compute polygon average angle to avoid wrap-around seam stretching across U=0/1
    raw_us = []
    for li in reversed(l_idx):
        vco = m.vertices[m.loops[li].vertex_index].co
        ang = math.atan2(vco.y - cy, vco.x - cx)
        raw_us.append((ang + math.pi) / (2.0 * math.pi))
    fix_seam = (max(raw_us) - min(raw_us)) > 0.5
    tri = []
    for idx_k, li in enumerate(reversed(l_idx)):
        lp = m.loops[li]
        pi = lp.vertex_index
        vco = m.vertices[pi].co
        n = lp.normal
        nx, ny, nz = -n.x, n.y, n.z
        u = raw_us[idx_k]
        if fix_seam and u < 0.25:
            u += 1.0
        v_norm = (vco.z - zmin) / h  # 0.0=base, 1.0=top cap
        v_uv = 1.0 - v_norm  # DDS top=0 -> cap, bottom=1 -> base
        key = (pi, round(nx, 3), round(ny, 3), round(nz, 3), round(u, 4), round(v_uv, 4))
        vi = vert_map.get(key)
        if vi is None:
            vi = len(verts)
            vert_map[key] = vi
            verts.append([pi, nx, ny, nz, u, v_uv])
        tri.append(vi)
    tris.append(tri)

with open({out_json!r}, "w") as f:
    json.dump({{"positions": positions, "verts": verts, "tris": tris}}, f)
print(f"Exported vodka bottle: pos={{len(positions)}} verts={{len(verts)}} tris={{len(tris)}}")
"""
    res = subprocess.run(
        ["blender", "--background", BLEND, "--python-expr", script],
        capture_output=True, text=True, check=True
    )
    for l in res.stdout.splitlines():
        if "Exported vodka bottle" in l:
            print(" ", l)


def build_vodka_textures():
    """Generate crisp 512x512 vintage Tsarist Vodka bottle diffuse + specular DDS with full mipmaps.
    Clean cylindrical UV mapping (y=0 top cap -> y=512 bottom base, x=0..512 full 360 deg wrap):
      - y in [0..56]:    Brushed gold/aluminum foil screw cap
      - y in [56..98]:   Crimson foil neck tax-seal collar with gold trim
      - y in [98..224]:  Rich amber-brown glass neck & shoulder (translucent-feel warm glass highlights)
      - y in [224..410]: Vintage cream/crimson/gold paper label on front + glass wrap on back
      - y in [410..512]: Thick heavy dark amber-brown glass base
    """
    W, H = 512, 512
    diff = Image.new("RGB", (W, H), (108, 62, 24))
    spec = Image.new("RGB", (W, H), (195, 190, 178))
    dd = ImageDraw.Draw(diff)
    sd = ImageDraw.Draw(spec)

    # 1. Smooth 360-degree amber-brown glass reflection bands across full bottle
    for x in range(W):
        phase = math.sin((x / float(W)) * math.pi * 4.0)
        hl = max(0, int(phase * 44))
        col = (min(255, 108 + hl + 10), min(255, 62 + int(hl * 0.75)), min(255, 24 + int(hl * 0.4)))
        dd.line([(x, 96), (x, H)], fill=col)
        scol = min(255, 180 + hl * 2)
        sd.line([(x, 96), (x, H)], fill=(scol, int(scol * 0.96), int(scol * 0.88)))

    # Thick darker amber-brown glass base (bottom 15%)
    dd.rectangle([0, 442, W, H], fill=(56, 30, 12))
    # Bright warm amber shoulder glass catchlight ring
    dd.rectangle([0, 148, W, 178], fill=(154, 94, 40))
    sd.rectangle([0, 130, W, 195], fill=(245, 238, 220))

    # 2. Front vintage Russian/Carpathian paper label (x=56..336, y=236..412) + small back stamp (x=376..472, y=274..374)
    dd.rectangle([56, 236, 336, 412], fill=(235, 226, 204), outline=(146, 24, 20), width=5)
    dd.rectangle([65, 245, 327, 403], outline=(186, 150, 58), width=3)
    sd.rectangle([56, 236, 336, 412], fill=(32, 30, 28))

    # Heraldic crimson top banner & center emblem
    dd.rectangle([76, 262, 316, 296], fill=(150, 22, 20))
    dd.rectangle([76, 258, 316, 263], fill=(198, 160, 62))
    dd.rectangle([76, 295, 316, 300], fill=(198, 160, 62))
    dd.rectangle([104, 275, 288, 280], fill=(244, 236, 210))
    dd.polygon([(196, 310), (228, 338), (196, 366), (164, 338)], fill=(198, 160, 62), outline=(92, 18, 16))
    dd.polygon([(196, 320), (216, 338), (196, 356), (176, 338)], fill=(150, 22, 20))
    for mx in (114, 278):
        dd.ellipse([mx - 18, 320, mx + 18, 356], fill=(198, 160, 62), outline=(112, 82, 28), width=2)
        dd.ellipse([mx - 10, 328, mx + 10, 348], fill=(235, 226, 204))
    for y_line in (376, 385, 392):
        dd.rectangle([92, y_line, 300, y_line + 3], fill=(38, 30, 26))

    # Small crisp rear proof label
    dd.rectangle([382, 282, 466, 368], fill=(228, 218, 196), outline=(146, 24, 20), width=3)
    sd.rectangle([382, 282, 466, 368], fill=(32, 30, 28))
    for y_line in (298, 312, 326, 340, 352):
        dd.rectangle([394, y_line, 454, y_line + 3], fill=(48, 38, 32))

    # 3. Seamless 360-degree crimson foil neck seal (y=56..98) & brushed gold aluminum cap (y=0..56)
    dd.rectangle([0, 56, W, 98], fill=(156, 24, 22))
    dd.rectangle([0, 93, W, 100], fill=(208, 174, 74))
    dd.rectangle([0, 0, W, 56], fill=(214, 186, 104))
    dd.rectangle([0, 48, W, 56], fill=(168, 138, 62))
    sd.rectangle([0, 0, W, 100], fill=(245, 236, 195))

    with tempfile.TemporaryDirectory() as td:
        dp = os.path.join(td, "diff.png")
        sp = os.path.join(td, "spec.png")
        diff.save(dp)
        spec.save(sp)
        dst_diff = os.path.join(TEX, "vaeg_vodka_bottle.dds")
        dst_spec = os.path.join(TEX, "vaeg_vodka_bottle_s.dds")
        subprocess.run(["convert", dp, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=9", dst_diff], check=True)
        subprocess.run(["convert", sp, "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=9", dst_spec], check=True)
        print("  Built DDS:", dst_diff, dst_spec)


def build_brfs(geom_json):
    g = json.load(open(geom_json))
    positions = g["positions"]
    verts = g["verts"]
    tris = g["tris"]

    # Material BRF
    mat_buf = bytearray()
    mat_buf += pack_str("rfver ") + struct.pack("<I", 1)
    mat_buf += pack_str("texture") + struct.pack("<I", 2)
    mat_buf += pack_str("vaeg_vodka_bottle.dds") + struct.pack("<I", 0)
    mat_buf += pack_str("vaeg_vodka_bottle_s.dds") + struct.pack("<I", 0)
    mat_buf += pack_str("material") + struct.pack("<I", 1)
    mat_buf += pack_str("vaeg_vodka_bottle_mat")
    mat_buf += struct.pack("<I", 0)
    mat_buf += pack_str("specular_shader")
    mat_buf += pack_str("vaeg_vodka_bottle.dds")
    mat_buf += pack_str("none")
    mat_buf += pack_str("none")
    mat_buf += pack_str("none")
    mat_buf += pack_str("vaeg_vodka_bottle_s.dds")
    # Warband BRF order: (spec_coef, spec_r, spec_g, spec_b) — warm neutral glass specular, ZERO purple/blue spike!
    mat_buf += struct.pack("<4f", 16.0, 1.15, 1.08, 0.92)
    mat_buf += pack_str("end")
    open(os.path.join(RES, "vaeg_vodka_bottle_mat.brf"), "wb").write(mat_buf)

    # Geometry BRF (rfver=1, mflags=0x20000 -> wb=True, tan=False, stride=28)
    geo_buf = bytearray()
    geo_buf += pack_str("rfver ") + struct.pack("<I", 1)
    geo_buf += pack_str("mesh") + struct.pack("<I", 1)
    geo_buf += pack_str("vaeg_vodka_bottle_hd")
    geo_buf += struct.pack("<I", 0x20000)
    geo_buf += pack_str("vaeg_vodka_bottle_mat")
    geo_buf += struct.pack("<I", len(positions))
    for px, py, pz in positions:
        geo_buf += struct.pack("<3f", px, py, pz)
    geo_buf += struct.pack("<I", 0)  # 0 bones (static weapon)
    geo_buf += struct.pack("<I", 0)  # 0 extra frames
    geo_buf += struct.pack("<I", len(verts))
    for pi, nx, ny, nz, u, v_uv in verts:
        geo_buf += struct.pack("<II3f2f", pi, 0xFFFFFFFF, nx, ny, nz, u, v_uv)
    geo_buf += struct.pack("<I", len(tris))
    for a, b, c in tris:
        geo_buf += struct.pack("<3I", a, b, c)
    geo_buf += pack_str("end")
    open(os.path.join(RES, "vaeg_vodka_bottle_geo.brf"), "wb").write(geo_buf)
    print(f"  Built BRFs: vaeg_vodka_bottle_mat.brf & vaeg_vodka_bottle_geo.brf ({len(tris)} tris)")


def boost_glass_sounds():
    """Amplify the 4 crisp glass-shatter audio variants by +20% (volume=1.20) with peak limiter."""
    srcs = [
        ("Shatter.ogg", "vaeg_vodka_shatter_1.ogg"),
        ("vaeg_glass_break_1.wav", "vaeg_vodka_shatter_2.ogg"),
        ("vaeg_glass_break_2.wav", "vaeg_vodka_shatter_3.ogg"),
        ("vaeg_glass_break_3.ogg", "vaeg_vodka_shatter_4.ogg"),
    ]
    for src, dst in srcs:
        sp = os.path.join(SND, src)
        dp = os.path.join(SND, dst)
        subprocess.run(
            ["ffmpeg", "-y", "-i", sp, "-af", "volume=1.25,alimiter=limit=0.98", "-c:a", "libvorbis", "-q:a", "5", dp],
            capture_output=True, check=True
        )
        print(f"  Boosted sound +20%: {dst} ({os.path.getsize(dp)} B)")


def main():
    with tempfile.TemporaryDirectory() as td:
        gj = os.path.join(td, "vodka.json")
        export_blend_geometry(gj)
        build_vodka_textures()
        build_brfs(gj)
    boost_glass_sounds()
    print("DONE!")


if __name__ == "__main__":
    main()
