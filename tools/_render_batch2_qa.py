from pathlib import Path
import os

import bpy, math, os, sys
from mathutils import Vector

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 560
    scene.render.resolution_y = 420
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.14, 0.15, 0.18, 1.0)
        bg.inputs[1].default_value = 0.75
    for name, loc, energy, color in [
        ("Key", (4.5, -4.5, 6.0), 4.0, (1.0, 0.96, 0.90)),
        ("Fill", (-4.5, 3.0, 4.0), 2.2, (0.82, 0.88, 1.0)),
        ("Rim", (0.0, 5.5, 3.5), 2.5, (1.0, 0.95, 0.88)),
    ]:
        ld = bpy.data.lights.new(name, type='SUN')
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = Vector((0, 0, 0.5)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

def make_mat(name, fallback_col=(0.6, 0.6, 0.65, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    png_path = f"/tmp/qa2_{name}.png"
    if os.path.exists(png_path):
        img = bpy.data.images.load(png_path)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = fallback_col
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat

def add_brf(brf_path, mesh_name, mat, transform_fn=None):
    ms, _, _ = bws.parse_brf(brf_path)
    m = ms[mesh_name]
    verts = []
    for i, pi in enumerate(m["vtx_pos"]):
        x, y, z = m["pos"][pi]
        if transform_fn:
            x, y, z = transform_fn(x, y, z)
        verts.append((x, y, z))
    tris = m["tris"]
    me = bpy.data.meshes.new(mesh_name)
    me.from_pydata(verts, [], tris)
    uv_layer = me.uv_layers.new(name="UVMap")
    uvs = m["vtx_uv"]
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            u, v = uvs[vi]
            uv_layer.data[li].uv = (u, 1.0 - v)
    me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(mesh_name, me)
    bpy.context.collection.objects.link(ob)
    return ob

def render_cam(cam_pos, target, out_png, lens=52):
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = cam_pos
    direction = Vector(target) - Vector(cam_pos)
    cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam_o
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

WPN_BRF = LAB + "/Resource/aidenn_batch1_wpn_geo.brf"

# 1. Byzantine Flamethrower
clear_scene()
add_brf(WPN_BRF, "k1_inq_byzantine_flamer", make_mat("flamer"))
render_cam((0.95, 0.28, 0.45), (0.06, 0.26, 0.02), "/tmp/b2_p1.png", lens=55)

# 2. Holy Water Sprinkler Mace + Sulfur Grenade
clear_scene()
add_brf(WPN_BRF, "k1_inq_holy_water_sprinkler", make_mat("mace"))
add_brf(WPN_BRF, "k1_inq_sulfur_censer_bomb", make_mat("bomb"), lambda x,y,z: (x+0.22, y+0.35, z))
render_cam((0.92, 0.30, 0.48), (0.08, 0.28, 0.0), "/tmp/b2_p2.png", lens=52)

# 3. Arkham Gramophone RF Pistol + Acoustic Resonance Orb
clear_scene()
add_brf(WPN_BRF, "k5_arkham_gramophone_pistol", make_mat("pistol"))
add_brf(WPN_BRF, "k5_arkham_acoustic_grenade", make_mat("orb"), lambda x,y,z: (x+0.02, y-0.18, z+0.02))
render_cam((0.46, 0.05, 0.22), (0.04, 0.05, 0.0), "/tmp/b2_p3.png", lens=52)

# 4. Toledo Crescent Poleaxe + Steam Piledriver Lance
clear_scene()
add_brf(WPN_BRF, "k1_inq_toledo_crescent_axe", make_mat("axe"), lambda x,y,z: (x, y+0.15, z-0.25))
add_brf(WPN_BRF, "k1_inq_steam_piledriver_lance", make_mat("lance"), lambda x,y,z: (x, y, z+0.20))
render_cam((2.2, 0.55, 1.05), (0.0, 0.55, 0.0), "/tmp/b2_p4.png", lens=45)

# 5. Fixed Siberian Jaeger (ext_v2_ria_infantry5 + grafted BE trousers + boots!)
clear_scene()
EXT_BRF = LAB + "/Resource/aidenn_ext_v2_geo.brf"
ms_e, _, _ = bws.parse_brf(EXT_BRF)
mat_tr = make_mat("ria_tr")
mat_coat = make_mat("ria_coat", (0.22, 0.30, 0.20, 1.0))
for k in sorted(ms_e.keys()):
    if k == "ext_v2_ria_infantry5" or k.startswith("ext_v2_ria_infantry5."):
        add_brf(EXT_BRF, k, mat_tr if k.endswith(".9") else mat_coat)
VG_BRF = LAB + "/Resource/vaegir_whiteguard_geo.brf"
mat_bt = make_mat("vg_bt", (0.20, 0.14, 0.10, 1.0))
add_brf(VG_BRF, "vaeg_inf_boot_L", mat_bt)
add_brf(VG_BRF, "vaeg_inf_boot_L", mat_bt, lambda x,y,z: (-x, y, z))
render_cam((1.2, 2.0, 1.1), (0.0, 0.0, 0.85), "/tmp/b2_p5.png", lens=52)

# 6. Sister of the Lantern Mask on Female Head (true world-oriented female_head + mirrored X!)
clear_scene()
add_brf(LAB + "/Resource/dac_hoods_geo.brf", "dac_plate_falcon_mask", make_mat("mask", (0.72, 0.72, 0.76, 1.0)))
head_brf = str(Path(__file__).resolve().parent.parent.parent.parent) + "/CommonRes/meshes_face_gen.brf"
if os.path.exists(head_brf):
    # Warband face_gen is half-head (X>=0), Y-up, Z-forward -> map (x, y, z) -> (±x, z, 1.60 + y)
    mat_sk = make_mat("skin", (0.82, 0.66, 0.56, 1.0))
    add_brf(head_brf, "female_head", mat_sk, lambda x,y,z: (x, z, 1.60 + y))
    add_brf(head_brf, "female_head", mat_sk, lambda x,y,z: (-x, z, 1.60 + y))
render_cam((0.28, 0.45, 1.72), (0.0, 0.04, 1.66), "/tmp/b2_p6.png", lens=55)

# 7, 8, 9. Rebuilt Heavy Cataphract + v1 Diesel Box & Twin Spiked Tractor Wheels + Seated Rider!
def build_horse_with_rider():
    clear_scene()
    add_brf(WPN_BRF, "k2_vaeg_half_diesel_warhorse", make_mat("cath"))
    add_brf(WPN_BRF, "k2_vaeg_half_diesel_warhorse.1", make_mat("mech2", (0.32, 0.34, 0.36, 1.0)))
    add_brf(WPN_BRF, "k2_vaeg_half_diesel_warhorse.2", make_mat("diesel", (0.30, 0.25, 0.18, 1.0)))
    mat_r = make_mat("rider", (0.18, 0.24, 0.36, 1.0))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=0.68, location=(0.0, -0.08, 1.76))
    bpy.context.active_object.data.materials.append(mat_r)
    for sx in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.068, depth=0.45, location=(sx*0.29, -0.02, 1.24), rotation=(0.35, -sx*0.18, 0.0))
        bpy.context.active_object.data.materials.append(mat_r)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.056, depth=0.46, location=(sx*0.32, 0.02, 0.84), rotation=(-0.15, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_r)

build_horse_with_rider()
render_cam((3.0, 1.2, 1.65), (0.0, -0.10, 1.05), "/tmp/b2_p7.png", lens=42)
render_cam((0.0, 3.6, 1.45), (0.0, 0.0, 1.05), "/tmp/b2_p8.png", lens=45)
render_cam((0.0, -0.15, 4.8), (0.0, -0.15, 1.0), "/tmp/b2_p9.png", lens=45)
