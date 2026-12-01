from pathlib import Path
import os

import math, os, sys, subprocess
import bpy

sys.path.insert(0, str(Path.home() / "Downloads"))
import blender_warband_sco as bws

GAME = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB  = GAME + "/Modules/SnS_remake"
OUT_DIR = "/tmp/batch1_qa_tiles"
os.makedirs(OUT_DIR, exist_ok=True)

def clear_scene():
    tex_cache.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items else 'BLENDER_EEVEE'
    scene.render.resolution_x = 560
    scene.render.resolution_y = 460
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.14, 0.15, 0.18, 1.0)
        bg.inputs[1].default_value = 0.8
    # 3-point lighting
    for name, loc, energy in [("Key", (3.5, 4.0, 4.5), 450), ("Fill", (-3.5, 2.5, 2.5), 200), ("Rim", (0.0, -4.0, 3.0), 250)]:
        ld = bpy.data.lights.new(name, type='POINT')
        ld.energy = energy
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        scene.collection.objects.link(lo)

tex_cache = {}
def make_mat_from_dds(name, dds_path=None, color=(0.75, 0.72, 0.68, 1.0)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.45
    if dds_path and os.path.exists(dds_path):
        png_p = os.path.join(OUT_DIR, os.path.basename(dds_path) + ".png")
        if png_p not in tex_cache:
            subprocess.run(["convert", dds_path, png_p], check=True)
            tex_cache[png_p] = bpy.data.images.load(png_p)
        img = tex_cache[png_p]
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = color
    return mat

def add_brf_mesh(brf_path, mname, mat, transform_fn=None, mirror_x=False, name_override=None):
    ms = bws.parse_brf(brf_path)[0]
    m = ms[mname]
    pos = m["pos"]
    vtx_pos = m["vtx_pos"]
    vtx_uv = m["vtx_uv"]
    tris = m["tris"]
    verts = []
    for p in pos:
        x, y, z = p
        if transform_fn:
            x, y, z = transform_fn(x, y, z)
        verts.append((x, y, z))
    faces = [(vtx_pos[a], vtx_pos[b], vtx_pos[c]) for (a, b, c) in tris]
    if mirror_x:
        base_n = len(verts)
        verts += [(-x, y, z) for (x, y, z) in verts]
        faces += [(base_n + a, base_n + c, base_n + b) for (a, b, c) in faces]
    me = bpy.data.meshes.new(name_override or mname)
    me.from_pydata(verts, [], faces)
    # UV layer
    if not mirror_x:
        uv_layer = me.uv_layers.new(name="UVMap")
        for poly_i, poly in enumerate(me.polygons):
            a, b, c = tris[poly_i]
            for li, vi in zip(poly.loop_indices, (a, b, c)):
                u, v = vtx_uv[vi]
                uv_layer.data[li].uv = (u, 1.0 - v)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    obj = bpy.data.objects.new(name_override or mname, me)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def render_view(cam_loc, target, fname, lens=45):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    cam_obj.location = cam_loc
    scene.collection.objects.link(cam_obj)
    # Aim camera
    import mathutils
    direction = mathutils.Vector(target) - mathutils.Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj
    out_p = os.path.join(OUT_DIR, fname)
    scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_obj, do_unlink=True)
    return out_p

# Helper: build simplified anatomical seated rider in exact Warband riding posture
def add_warband_rider():
    mat_r = make_mat_from_dds("RiderMat", color=(0.22, 0.42, 0.78, 1.0))
    def add_cyl(p0, p1, r0, r1):
        import mathutils
        v0, v1 = mathutils.Vector(p0), mathutils.Vector(p1)
        d = v1 - v0
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.0, depth=d.length, location=(v0+v1)*0.5)
        o = bpy.context.active_object
        o.scale = (r0, r0, 1.0)
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        o.data.materials.append(mat_r)
    # Pelvis seated at Y=-0.10, Z=1.46
    add_cyl((0, -0.10, 1.44), (0, -0.06, 1.98), 0.16, 0.18)  # torso
    add_cyl((0, -0.06, 1.98), (0, -0.04, 2.22), 0.10, 0.10)  # head
    # Thighs & calves hugging standard Warband horse width (X = ±0.24..0.28, Y = -0.10 -> +0.16 -> -0.04)
    for sx in (-1.0, 1.0):
        add_cyl((sx * 0.14, -0.10, 1.46), (sx * 0.27, 0.14, 1.15), 0.085, 0.07)   # thigh
        add_cyl((sx * 0.27, 0.14, 1.15), (sx * 0.26, -0.02, 0.72), 0.062, 0.052)  # calf & boot

# ---- ROW 1: Sister of the Lantern Mask on Female Head + Hair (Front / 45deg / Side) ----
clear_scene()
mat_skin = make_mat_from_dds("Skin", color=(0.86, 0.68, 0.56, 1.0))
mat_hair = make_mat_from_dds("Hair", color=(0.16, 0.11, 0.08, 1.0))
mat_mask = make_mat_from_dds("Mask", color=(0.76, 0.78, 0.82, 1.0))
# Head & hair in Warband head local space -> transform to world skeleton head position (Z_base=1.545, Y_world=Z_head, Z_world=1.545+Y_head)
head_tf = lambda x, y, z: (x, z, 1.545 + y)
add_brf_mesh(GAME + "/CommonRes/meshes_face_gen.brf", "female_head", mat_skin, transform_fn=head_tf, mirror_x=True)
add_brf_mesh(GAME + "/CommonRes/meshes_face_gen.brf", "woman_hair_a", mat_hair, transform_fn=head_tf, mirror_x=False)
add_brf_mesh(LAB + "/Resource/dac_hoods_geo.brf", "dac_plate_falcon_mask", mat_mask)
t1 = render_view((0.0, 0.72, 1.66), (0.0, 0.02, 1.66), "01_mask_front.png", lens=55)
t2 = render_view((0.50, 0.52, 1.70), (0.0, 0.02, 1.66), "02_mask_34.png", lens=55)
t3 = render_view((0.72, 0.02, 1.66), (0.0, 0.02, 1.66), "03_mask_side.png", lens=55)

# ---- ROW 2: New Weapons ----
# 2a: Holy Water Sprinkler + Sulfur Bomb
clear_scene()
mat_holy = make_mat_from_dds("HolyBrass", LAB + "/Textures/batch1_holy_brass_atlas.dds")
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k1_inq_holy_water_sprinkler", mat_holy)
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k1_inq_sulfur_censer_bomb", mat_holy, transform_fn=lambda x,y,z: (x+0.26, y+0.55, z))
t4 = render_view((0.95, 0.48, 0.45), (0.08, 0.52, 0.0), "04_sprinkler_bomb.png", lens=45)

# 2b: Gramophone Acoustic Pistol + Acoustic Grenade
clear_scene()
mat_gram = make_mat_from_dds("Gramo", LAB + "/Textures/batch1_gramophone_atlas.dds")
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k5_arkham_gramophone_pistol", mat_gram)
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k5_arkham_acoustic_grenade", mat_gram, transform_fn=lambda x,y,z: (x, y-0.22, z+0.02))
t5 = render_view((0.75, 0.35, 0.28), (0.0, 0.16, 0.02), "05_gramophone_pistol.png", lens=48)

# 2c: Steam Piledriver Lance + Toledo Crescent Axe
clear_scene()
mat_holy = make_mat_from_dds("HolyBrass", LAB + "/Textures/batch1_holy_brass_atlas.dds")
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k1_inq_steam_piledriver_lance", mat_holy, transform_fn=lambda x,y,z: (x, y, z+0.22))
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k1_inq_toledo_crescent_axe", mat_holy, transform_fn=lambda x,y,z: (x, y+0.15, z-0.28))
t6 = render_view((2.35, 0.85, 0.15), (0.0, 0.85, 0.0), "06_lance_and_axe.png", lens=45)

# ---- ROW 3: K2 Half-Live Diesel Warhorse + Rider Zero-Clipping Check (3/4, Front, Top) ----
clear_scene()
mat_horse = make_mat_from_dds("LiveHorse", LAB + "/Textures/vaeg_wcourserchestnutsocks.dds", color=(0.45, 0.25, 0.14, 1.0))
mat_diesel = make_mat_from_dds("Diesel", LAB + "/Textures/batch1_diesel_tractor_atlas.dds")
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k2_vaeg_half_diesel_warhorse", mat_horse)
add_brf_mesh(LAB + "/Resource/aidenn_batch1_wpn_geo.brf", "k2_vaeg_half_diesel_warhorse.1", mat_diesel)
add_warband_rider()
t7 = render_view((2.8, 1.9, 1.85), (0.0, -0.05, 1.15), "07_horse_34.png", lens=42)
t8 = render_view((0.35, 3.2, 1.45), (0.0, -0.10, 1.20), "08_horse_front_clip.png", lens=48)
t9 = render_view((0.0, -0.10, 4.10), (0.0, -0.10, 1.15), "09_horse_top_clip.png", lens=42)

print("BLENDER_TILES_DONE")
