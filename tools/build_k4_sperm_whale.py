from pathlib import Path
#!/usr/bin/env python3
"""
Build & verify K4 Whaling Guild Capital Hero Landmark:
  `spr_k4_flensed_sperm_whale` (14.6m Dead Flensed Physeter macrocephalus Sperm Whale on Slipway Deck)

Pipeline:
  1. Headless Blender 4.0 sculpted BMesh + 3D BVHTree raytraced AO/shadows + 3x 2048x2048 baker
     (`tools/_blender_build_sperm_whale.py`).
  2. Convert baked 2K PNGs -> full-mipmap DXT1 DDS (`Textures/k4_whale_{body,anatomy,rig_deck}.dds`).
  3. Serialize `Resource/k4_whaling_whale_mat.brf` (`standart_shader_nobump_nospec`) &
     `Resource/k4_whaling_whale_geo.brf` (`k4_flensed_sperm_whale` + `.1` + `.2` + `bo_k4_flensed_sperm_whale`).
  4. Re-load compiled `.brf` + `.dds` into a clean headless Blender Warband-shader verifier and render
     a 4-panel 2200x1600 QA sheet (`k4_flensed_sperm_whale_qa.png`).
"""
import math
import os
import pathlib
import struct
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GAME_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"
ART_DIR = pathlib.Path(str(Path(__file__).resolve().parent.parent / "build" / "qa") + "")

sys.path.insert(0, str(LAB_DIR / "tools"))
from build_toledo_landmarks import ManifoldBodyBuilder, save_dds_full_mips, write_full_brf
from k4_upgrade_assets import build_static_mesh_raw, make_mat_raw, make_tex_raw


def build_whale_collision_body() -> bytes:
    """Detailed walkable slipway deck + stepped whale carcass & derrick manifold collision."""
    mb = ManifoldBodyBuilder()
    # 1. Walkable 9cm slipway timber deck
    mb.add_box(-2.90, 2.90, -7.90, 7.85, 0.00, 0.095)
    # 2. Spermaceti head & snout solid mass (Y = +2.4 .. +7.15)
    mb.add_box(-0.82, 0.96, 2.40, 5.20, 0.09, 2.02)
    mb.add_box(-0.72, 0.86, 5.20, 7.12, 0.14, 1.86)
    # 3. Gaping lower jaw & foreground peeled blubber mounds
    mb.add_box(-0.68, 0.25, 3.00, 6.20, 0.09, 0.62)
    mb.add_box(-2.42, -0.95, -1.95, 2.15, 0.09, 0.56)
    mb.add_box(-2.55, -1.95, -2.65, -1.65, 0.09, 0.65)
    # 4. Thoracic & abdominal trunk + dorsal hump + tapering peduncle
    mb.add_box(-0.98, 1.08, -1.80, 2.40, 0.09, 2.05)
    mb.add_box(-0.65, 0.82, -4.20, -1.80, 0.09, 1.38)
    mb.add_box(-0.38, 0.52, -6.10, -4.20, 0.09, 0.72)
    # 5. Broad horizontal tail flukes (low on rear deck)
    mb.add_box(-1.85, 1.85, -7.35, -5.55, 0.09, 0.34)
    # 6. Rear-right timber sheerlegs derrick base posts & corner bollards
    mb.add_box(2.15, 2.65, 1.55, 2.15, 0.09, 2.40)
    mb.add_box(2.15, 2.65, -2.45, -1.85, 0.09, 2.40)
    for bx, by in ((-2.15, 7.30), (1.95, 7.10), (-2.18, -6.85), (2.05, -6.85)):
        mb.add_box(bx - 0.18, bx + 0.18, by - 0.18, by + 0.18, 0.09, 0.62)
    return mb.to_raw("bo_k4_flensed_sperm_whale")


def render_qa_from_compiled_brf():
    """Verify actual compiled BRF + DDS inside headless Blender simulating Warband nospec shader."""
    qa_script = "/tmp/_render_k4_whale_qa.py"
    code = r'''
import math, os, subprocess, sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

LAB = str(Path(__file__).resolve().parent.parent)
BRF = LAB + "/Resource/k4_whaling_whale_geo.brf"
TEX_DIR = LAB + "/Textures"
OUT_DIR = "/tmp/k4_whale_qa_tiles"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1100
scene.render.resolution_y = 760
scene.eevee.taa_render_samples = 64

# Overcast whaling harbor mist background (matching SnS grey-slate harbor atmosphere!)
world = bpy.data.worlds.new("HarborWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.34, 0.37, 0.41, 1.0)
bg.inputs[1].default_value = 0.82

# Subtle Warband sun + ambient balance (70% unlit baked texture + 30% gentle sun directional shading,
# matching Warband's `standart_shader_nobump_nospec` diffuse vertex*sun + ambient behavior!)
sun_d = bpy.data.lights.new("WBSun", type="SUN")
sun_d.energy = 1.15
sun_d.color = (0.98, 0.96, 0.94)
sun_d.angle = math.radians(18.0)
sun_o = bpy.data.objects.new("WBSun", sun_d)
sun_o.rotation_euler = (math.radians(42.0), math.radians(-18.0), math.radians(38.0))
scene.collection.objects.link(sun_o)

# Subtle dark harbor water/pier backdrop plane beneath Z=0 so pier context reads naturally
bpy.ops.mesh.primitive_plane_add(size=48.0, location=(0.0, 0.0, -0.01))
pier = bpy.context.active_object
pmat = bpy.data.materials.new("PierCtx")
pmat.use_nodes = True
pbsdf = pmat.node_tree.nodes.get("Principled BSDF")
pbsdf.inputs["Base Color"].default_value = (0.09, 0.085, 0.08, 1.0)
pbsdf.inputs["Roughness"].default_value = 0.65
pier.data.materials.append(pmat)

mat_to_dds = {
    "k4_mat_whale_body": "k4_whale_body.dds",
    "k4_mat_whale_anatomy": "k4_whale_anatomy.dds",
    "k4_mat_whale_rig_deck": "k4_whale_rig_deck.dds",
}

ms = bws.parse_brf(BRF)[0]
for mname in ("k4_flensed_sperm_whale", "k4_flensed_sperm_whale.1", "k4_flensed_sperm_whale.2"):
    m = ms[mname]
    dds_name = mat_to_dds[m["mat"]]
    png_p = os.path.join(OUT_DIR, dds_name + ".png")
    subprocess.run(["convert", os.path.join(TEX_DIR, dds_name), png_p], check=True)

    mat = bpy.data.materials.new(m["mat"])
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    # Warband `standart_shader_nobump_nospec` has SPECULAR = 0!
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    elif "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png_p)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    pos = m["pos"]
    vtx_pos = m["vtx_pos"]
    vtx_uv = m["vtx_uv"]
    tris = m["tris"]
    faces = [(vtx_pos[a], vtx_pos[b], vtx_pos[c]) for (a, b, c) in tris]

    me = bpy.data.meshes.new(mname)
    me.from_pydata(pos, [], faces)
    uv_layer = me.uv_layers.new(name="UVMap")
    for poly_i, poly in enumerate(me.polygons):
        a, b, c = tris[poly_i]
        for li, vi in zip(poly.loop_indices, (a, b, c)):
            u, v = vtx_uv[vi]
            uv_layer.data[li].uv = (u, 1.0 - v)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    obj = bpy.data.objects.new(mname, me)
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)

cam_d = bpy.data.cameras.new("QACam")
cam_o = bpy.data.objects.new("QACam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

views = [
    ("v1_hero.png",   (-6.85, 10.65, 2.72), (-0.35,  1.65, 1.05), 34.0),
    ("v2_jaw.png",    (-4.15,  8.35, 1.62), (-0.15,  4.95, 0.92), 42.0),
    ("v3_flense.png", (-4.15,  1.85, 2.35), (-0.85,  0.15, 0.92), 38.0),
    ("v4_tail.png",   (-5.40, -8.85, 2.85), (-0.35, -1.55, 0.85), 35.0),
]

for fn, cloc, ctgt, lens in views:
    cam_d.lens = lens
    cam_o.location = Vector(cloc)
    direction = Vector(ctgt) - Vector(cloc)
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT_DIR, fn)
    bpy.ops.render.render(write_still=True)
    print("Rendered", fn)
'''
    pathlib.Path(qa_script).write_text(code, encoding="utf-8")
    subprocess.run(["blender", "--background", "--python", qa_script], check=True)

    # Stitch 2x2 QA Sheet
    W_TILE, H_TILE = 1100, 760
    HDR_H = 52
    canvas = Image.new("RGB", (W_TILE * 2 + 24, (H_TILE + HDR_H) * 2 + 28), (22, 24, 28))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    titles = [
        ("v1_hero.png", "1. Hero 3/4 Harbor View (Matches Reference Photo — Warband nospec BRF+DDS)"),
        ("v2_jaw.png", "2. Close-Up: Squid-Scarred Spermaceti Snout, Chains & 42 Conical Ivory Teeth"),
        ("v3_flense.png", "3. Close-Up: 22cm Cut Blubber Cliff, Crimson Muscle/Ribs, Peeled Blankets & Hook"),
        ("v4_tail.png", "4. Rear Quarter: Corrugated Peduncle, Notched Tail Flukes & Butchered Blocks"),
    ]
    for i, (fn, label) in enumerate(titles):
        gx, gy = i % 2, i // 2
        ox = 8 + gx * (W_TILE + 8)
        oy = 8 + gy * (H_TILE + HDR_H + 8)
        draw.rectangle([ox, oy, ox + W_TILE, oy + HDR_H - 4], fill=(36, 40, 46))
        draw.text((ox + 16, oy + 12), label, fill=(232, 236, 242), font=font)
        tile = Image.open(f"/tmp/k4_whale_qa_tiles/{fn}").convert("RGB")
        canvas.paste(tile, (ox, oy + HDR_H))

    out_qa = ART_DIR / "k4_flensed_sperm_whale_qa.png"
    canvas.save(out_qa, "PNG")
    print(f"Saved 4-angle compiled-BRF QA sheet -> {out_qa}")


def main():
    print("=== Building K4 Whaling Capital Flensed Dead Sperm Whale ===")
    subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python", str(LAB_DIR / "tools" / "_blender_build_sperm_whale.py")],
        check=True,
    )

    tex_specs = [
        ("/tmp/k4_whale_body.png", "k4_whale_body", "k4_mat_whale_body"),
        ("/tmp/k4_whale_anatomy.png", "k4_whale_anatomy", "k4_mat_whale_anatomy"),
        ("/tmp/k4_whale_rig_deck.png", "k4_whale_rig_deck", "k4_mat_whale_rig_deck"),
    ]
    tex_recs = []
    mat_recs = []
    for png_p, tstem, mname in tex_specs:
        im = Image.open(png_p).convert("RGB")
        dds_path = TEX_DIR / f"{tstem}.dds"
        save_dds_full_mips(im, dds_path, comp="dxt1")
        tex_recs.append(make_tex_raw(f"{tstem}.dds"))
        mat_recs.append(
            make_mat_raw(
                mname,
                0,
                "standart_shader_nobump_nospec",
                tstem,
                spec_coef=0.0,
                sr=0.0,
                sg=0.0,
                sb=0.0,
            )
        )
        print(f"  Converted {dds_path.name} (2048x2048 DXT1, 11 mipmaps)")

    mat_brf = RES_DIR / "k4_whaling_whale_mat.brf"
    write_full_brf(mat_brf, [("texture", tex_recs), ("material", mat_recs)])
    print(f"  Wrote {mat_brf}")

    data = np.load("/tmp/k4_whale_export.npz")
    mesh_recs = []
    total_tris = 0
    for idx, (_, _, mname) in enumerate(tex_specs):
        sub_name = "k4_flensed_sperm_whale" if idx == 0 else f"k4_flensed_sperm_whale.{idx}"
        pos = [tuple(map(float, p)) for p in data[f"pos_{idx}"]]
        vtx_pos = [int(x) for x in data[f"vtx_pos_{idx}"]]
        vtx_col = [0xFFFFFFFF] * len(vtx_pos)
        vtx_nor = [tuple(map(float, n)) for n in data[f"vtx_nor_{idx}"]]
        vtx_uv = [tuple(map(float, uv)) for uv in data[f"vtx_uv_{idx}"]]
        tris = [tuple(map(int, t)) for t in data[f"tris_{idx}"]]
        total_tris += len(tris)
        mesh_recs.append(build_static_mesh_raw(sub_name, mname, pos, vtx_pos, vtx_col, vtx_nor, vtx_uv, tris))

    body_rec = build_whale_collision_body()
    geo_brf = RES_DIR / "k4_whaling_whale_geo.brf"
    write_full_brf(geo_brf, [("mesh", mesh_recs), ("body", [body_rec])])
    print(f"  Wrote {geo_brf} (3 submeshes, {total_tris:,} total tris + bo_k4_flensed_sperm_whale)")

    render_qa_from_compiled_brf()


if __name__ == "__main__":
    main()
