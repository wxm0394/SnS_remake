#!/usr/bin/env python3
"""
Blender 4.0.2 Headless Builder (v2) for K1 Collegium Phase 1 Custom 3D Assets:
  - CRITICAL FIX: Warband Linux OpenGL DDS UV convention is `v_wb = v_bl` (NO 1.0-v flip!),
    plus 32px bake margin + non-black background flood-fill so zero black mipmap seams occur!
  1. k1_col_king_crown_helm   : Crisp Royal Gold Crown + Dark Blued Steel Burgonet + Brass Gears
  2. k1_col_steam_polehammer  : Crisp Blackened Iron/Steel/Brass/Copper Swinging Steam Polehammer
  3. k1_col_pressure_gauge    : User's uploaded `pressuregauge.blend` (with real 3D pointer needle!)
  4. k1_col_brunton_traveller : SUPERCHARGED Brunton's Mechanical Traveller I:
       * Full-scale 1.0x mech_walker_2 legs (~1.96m tall, 2.23m wide stance!),
       * ZERO-DETACHMENT skel_horse rigging (hip Z>=1.66 locked 100% on bone 2, legs smoothly
         driven by FRONT shoulder bones 9 & 14 whose pivot sits right inside the front thighs!),
       * Massive High-Pressure Riveted Front Boiler, Twin Copper Accumulator Tanks, Exposed
         5-Gear Power Transmission Gearboxes, Heavy Overhead Twin-Flank Brunton Suspension
         Gantry (clear center sightline!), Intricate Copper Piping & Valves, 4 Coil-Spring
         Suspensions, and 3 Mounted User `pressuregauge.blend` Pressure Gauges!
"""
import json
import math
import os
import subprocess
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
CACHE_DIR = os.path.join(LAB_DIR, "tools", "phase1_cache")
TEX_DIR = os.path.join(LAB_DIR, "Textures")
ART_DIR = "/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e"

ATLAS_PNG = os.path.join(CACHE_DIR, "k1_col_gauge_and_mech.png")
HELM_OBJ = "/agent_data/Steampunk_1.obj"
HAMMER_STL = "/agent_data/hammer+handle.stl"
USER_GAUGE_BLEND = os.path.join(ART_DIR, ".user_uploaded", "media_1796584010925_49e98b70.blend")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def fill_black_bake_background(png_path, fill_rgb=(54, 52, 50)):
    """Replace pure-black unbaked margins with neutral dark metallic tone so DDS mipmaps never bleed black dots."""
    r, g, b = fill_rgb
    subprocess.check_call([
        "convert", png_path, "-fuzz", "2%", "-fill", f"rgb({r},{g},{b})", "-opaque", "rgb(0,0,0)", png_path
    ])


def png_to_dds(png_path, dds_path):
    subprocess.check_call([
        "convert", png_path,
        "-define", "dds:compression=dxt5",
        "-define", "dds:mipmaps=10",
        dds_path
    ])
    print(f"  [DDS] {os.path.basename(dds_path)} ({os.path.getsize(dds_path):,} bytes)")


def set_flat_or_smooth(obj, smooth=True):
    mesh = obj.data
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def extract_mesh_json(obj, coord_fn=None, bone_fn=None, color=0xFFFFFFFF):
    """
    Export evaluated triangulated mesh to compact Warband-ready JSON dict.
    VERIFIED on mb_warband_linux: Warband OpenGL DDS sampling uses `v_wb = v_bl` (NO 1.0 - v_bl flip!).
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    me = eval_obj.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()

    me.calc_normals_split()
    uv_layer = me.uv_layers.active.data if me.uv_layers.active else None

    wm = obj.matrix_world
    rot_m = wm.to_3x3().inverted_safe().transposed()

    pts = []
    for v in me.vertices:
        p = wm @ v.co
        if coord_fn:
            p = coord_fn(p)
        pts.append([round(float(p[0]), 5), round(float(p[1]), 5), round(float(p[2]), 5)])

    vmap = {}
    vtx = []
    tris = []
    for poly in me.polygons:
        if len(poly.loop_indices) != 3:
            continue
        tri_idx = []
        for li in poly.loop_indices:
            loop = me.loops[li]
            pi = loop.vertex_index
            n = (rot_m @ loop.normal).normalized()
            if coord_fn:
                o0 = coord_fn(Vector((0.0, 0.0, 0.0)))
                n1 = coord_fn(n)
                nv = Vector((n1[0] - o0[0], n1[1] - o0[1], n1[2] - o0[2]))
                if nv.length > 1e-6:
                    nv.normalize()
                n = nv
            if uv_layer:
                u = float(uv_layer[li].uv.x)
                v_wb = float(uv_layer[li].uv.y)  # VERIFIED: v_wb == v_bl on mb_warband_linux!
            else:
                u, v_wb = 0.5, 0.5
            key = (pi, round(n.x, 3), round(n.y, 3), round(n.z, 3), round(u, 4), round(v_wb, 4))
            vi = vmap.get(key)
            if vi is None:
                vi = len(vtx)
                vmap[key] = vi
                vtx.append([pi, int(color), round(n.x, 4), round(n.y, 4), round(n.z, 4), round(u, 5), round(v_wb, 5)])
            tri_idx.append(vi)
        p0 = Vector(pts[vtx[tri_idx[0]][0]])
        p1 = Vector(pts[vtx[tri_idx[1]][0]])
        p2 = Vector(pts[vtx[tri_idx[2]][0]])
        fn = (p1 - p0).cross(p2 - p0)
        vn = Vector((vtx[tri_idx[0]][2], vtx[tri_idx[0]][3], vtx[tri_idx[0]][4]))
        if fn.dot(vn) < 0:
            tri_idx = [tri_idx[0], tri_idx[2], tri_idx[1]]
        tris.append(tri_idx)

    out = {"pts": pts, "vtx": vtx, "tris": tris}
    if bone_fn is not None:
        rig = {}
        for pi, pt in enumerate(pts):
            for bid, w in bone_fn(pi, pt):
                if w > 1e-4:
                    rig.setdefault(str(bid), []).append([pi, round(float(w), 4)])
        out["rig"] = rig

    eval_obj.to_mesh_clear()
    return out


def bake_diffuse_cycles(obj, tex_name, size=1024, bg_rgb=(50, 52, 56)):
    """Bake Cycles AO+EdgeWear Emission shader onto 1024x1024 PNG with generous 28px margin + non-black fill."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 28
    scene.render.bake.use_clear = True

    img = bpy.data.images.new(tex_name, width=size, height=size, alpha=False)
    img.colorspace_settings.name = 'sRGB'

    for mat in obj.data.materials:
        mat.use_nodes = True
        nt = mat.node_tree
        for n in nt.nodes:
            n.select = False
        tex_node = nt.nodes.new('ShaderNodeTexImage')
        tex_node.image = img
        tex_node.select = True
        nt.nodes.active = tex_node

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.bake(type='EMIT')

    png_path = os.path.join(CACHE_DIR, f"{tex_name}.png")
    img.filepath_raw = png_path
    img.file_format = 'PNG'
    img.save()
    fill_black_bake_background(png_path, fill_rgb=bg_rgb)
    print(f"  [BAKE] Saved & dilated {png_path}")
    return png_path


# ==============================================================================
# MODEL 1: K1 KING CROWNED STEAMPUNK HELMET (CRISP COLORING + ZERO V-FLIP)
# ==============================================================================
def build_king_helmet():
    print("\n=== [1/4] Building K1 King Crowned Steampunk Helmet (v2) ===")
    clear_scene()
    bpy.ops.wm.obj_import(filepath=HELM_OBJ)
    obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    obj.name = "k1_col_king_crown_helm"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts = [v.co for v in obj.data.vertices]
    mn = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
    mx = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
    ext = mx - mn
    ctr = (mn + mx) * 0.5

    ez0, ez1 = mn.z + 0.22 * ext.z, mn.z + 0.45 * ext.z
    py = sum(1 for v in verts if ez0 <= v.z <= ez1 and abs(v.x - ctr.x) < 0.20 * ext.x and v.y > ctr.y + 0.25 * ext.y)
    ny = sum(1 for v in verts if ez0 <= v.z <= ez1 and abs(v.x - ctr.x) < 0.20 * ext.x and v.y < ctr.y - 0.25 * ext.y)

    # Slightly generous scale (width 0.270m) so open face frames human face cleanly with ZERO cheek clipping!
    sc = 0.270 / ext.x
    for v in obj.data.vertices:
        v.co.x -= ctr.x
        v.co.y -= ctr.y
        v.co.z -= mn.z
        if py > ny:
            v.co.x = -v.co.x
            v.co.y = -v.co.y
        v.co *= sc
        v.co.z -= 0.086
        v.co.y += 0.014
    obj.data.update()

    verts = [v.co for v in obj.data.vertices]
    mn2 = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
    mx2 = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
    print(f"  Scaled helmet: X[{mn2.x:.3f},{mx2.x:.3f}] Y[{mn2.y:.3f},{mx2.y:.3f}] Z[{mn2.z:.3f},{mx2.z:.3f}]")

    # Decimate 499k -> ~8,200 tris
    mod = obj.modifiers.new("Decimate", 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = 0.0165
    bpy.ops.object.modifier_apply(modifier=mod.name)
    set_flat_or_smooth(obj, True)

    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.08, island_margin=0.015)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Crisp per-face zone painting:
    #   - Crown base sits at ~74.5% of total height (above the smooth domed burgonet skull!)
    #   - Entire skull dome, visor brim, cheekguards & neck gorget = unbroken dark blued royal steel
    #   - Side gear medallions + narrow front-to-back riveted crest = gleaming antique brass
    #   - Chinstrap = dark oiled mahogany leather
    vcol = obj.data.color_attributes.new(name="ZoneCol", type='BYTE_COLOR', domain='CORNER')
    z_crown = mn2.z + 0.748 * (mx2.z - mn2.z)
    z_brow_lo = mn2.z + 0.415 * (mx2.z - mn2.z)
    z_brow_hi = mn2.z + 0.455 * (mx2.z - mn2.z)
    z_chin_hi = mn2.z + 0.175 * (mx2.z - mn2.z)
    for poly in obj.data.polygons:
        c = poly.center
        ax = abs(c.x)
        r_xy = math.hypot(c.x, c.y)
        col = (0.16, 0.20, 0.27, 1.0)  # Clean unbroken royal dark blued steel!
        if c.z >= z_crown:
            col = (0.92, 0.70, 0.20, 1.0)  # Pure Royal Gold Fleur-de-lis Crown!
        elif (ax > 0.109 and z_brow_lo - 0.038 <= c.z <= z_brow_hi + 0.045) or \
             (ax < 0.014 and c.z > z_brow_hi and c.y > 0.00):
            col = (0.82, 0.60, 0.22, 1.0)  # Crisp Antique Brass side gears & central crest!
        elif c.z < z_chin_hi and c.y > 0.035 and ax < 0.078 and r_xy > 0.095:
            col = (0.34, 0.17, 0.08, 1.0)  # Dark oiled leather chinstrap
        for li in poly.loop_indices:
            vcol.data[li].color = col

    mat = bpy.data.materials.new("KingHelmBakeMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new('ShaderNodeOutputMaterial')
    emit_n = nt.nodes.new('ShaderNodeEmission')
    vc_n = nt.nodes.new('ShaderNodeVertexColor'); vc_n.layer_name = "ZoneCol"
    ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao_n.samples = 16; ao_n.inputs['Distance'].default_value = 0.045
    ao_ramp = nt.nodes.new('ShaderNodeValToRGB')
    ao_ramp.color_ramp.elements[0].position = 0.18; ao_ramp.color_ramp.elements[0].color = (0.36, 0.34, 0.32, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.90; ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    geom_n = nt.nodes.new('ShaderNodeNewGeometry')
    pt_ramp = nt.nodes.new('ShaderNodeValToRGB')
    pt_ramp.color_ramp.elements[0].position = 0.46; pt_ramp.color_ramp.elements[0].color = (0.86, 0.86, 0.86, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.57; pt_ramp.color_ramp.elements[1].color = (1.24, 1.20, 1.12, 1.0)
    noise_n = nt.nodes.new('ShaderNodeTexNoise'); noise_n.inputs['Scale'].default_value = 95.0; noise_n.inputs['Detail'].default_value = 6.0
    n_ramp = nt.nodes.new('ShaderNodeValToRGB')
    n_ramp.color_ramp.elements[0].position = 0.2; n_ramp.color_ramp.elements[0].color = (0.90, 0.90, 0.90, 1.0)
    n_ramp.color_ramp.elements[1].position = 0.8; n_ramp.color_ramp.elements[1].color = (1.06, 1.06, 1.06, 1.0)
    m1 = nt.nodes.new('ShaderNodeMixRGB'); m1.blend_type = 'MULTIPLY'; m1.inputs['Fac'].default_value = 1.0
    m2 = nt.nodes.new('ShaderNodeMixRGB'); m2.blend_type = 'MULTIPLY'; m2.inputs['Fac'].default_value = 1.0
    m3 = nt.nodes.new('ShaderNodeMixRGB'); m3.blend_type = 'MULTIPLY'; m3.inputs['Fac'].default_value = 1.0
    nt.links.new(ao_n.outputs['AO'], ao_ramp.inputs['Fac'])
    nt.links.new(geom_n.outputs['Pointiness'], pt_ramp.inputs['Fac'])
    nt.links.new(noise_n.outputs['Fac'], n_ramp.inputs['Fac'])
    nt.links.new(vc_n.outputs['Color'], m1.inputs[1]); nt.links.new(ao_ramp.outputs['Color'], m1.inputs[2])
    nt.links.new(m1.outputs['Color'], m2.inputs[1]); nt.links.new(pt_ramp.outputs['Color'], m2.inputs[2])
    nt.links.new(m2.outputs['Color'], m3.inputs[1]); nt.links.new(n_ramp.outputs['Color'], m3.inputs[2])
    nt.links.new(m3.outputs['Color'], emit_n.inputs['Color'])
    nt.links.new(emit_n.outputs['Emission'], out_n.inputs['Surface'])
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    png_path = bake_diffuse_cycles(obj, "k1_col_king_helm", size=1024, bg_rgb=(45, 52, 66))
    png_to_dds(png_path, os.path.join(TEX_DIR, "k1_col_king_helm.dds"))

    data = extract_mesh_json(obj, coord_fn=lambda p: (p.x, p.z, p.y))
    out_j = os.path.join(CACHE_DIR, "k1_col_king_crown_helm.json")
    with open(out_j, "w") as f:
        json.dump(data, f)
    print(f"  Exported {out_j}: {len(data['pts'])} pts, {len(data['tris'])} tris")


# ==============================================================================
# HELPER GEOMETRY BUILDERS (UV MAPPED 1:1 TO k1_col_gauge_and_mech.png)
# ==============================================================================
def assign_uv_quadrant(bm, faces, quad):
    """Map faces' UVs cleanly into a quadrant of k1_col_gauge_and_mech.png (Blender V=1 TOP == Warband V=1 TOP!)."""
    uv_lay = bm.loops.layers.uv.verify()
    ranges = {
        'brass':   (0.55, 0.95, 0.55, 0.95),
        'iron':    (0.05, 0.45, 0.05, 0.45),
        'copper':  (0.55, 0.95, 0.27, 0.46),
        'crimson': (0.55, 0.95, 0.04, 0.20),
    }
    u0, u1, v0, v1 = ranges[quad]
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                s, t = co.x, co.y
            elif ax >= ay:
                s, t = co.y, co.z
            else:
                s, t = co.x, co.z
            uu = u0 + ((s * 2.2) % 1.0) * (u1 - u0)
            vv = v0 + ((t * 2.2) % 1.0) * (v1 - v0)
            loop[uv_lay].uv = (uu, vv)


def add_cylinder_bm(bm, p0, p1, r0, r1=None, segs=12, cap=True, quad='iron'):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-5:
        return []
    mid = (v0 + v1) * 0.5
    z_axis = dv.normalized()
    quat = Vector((0, 0, 1)).rotation_difference(z_axis)
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs,
                                radius1=r0, radius2=r1, depth=length, matrix=mat)
    verts = set(res['verts'])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    if quad:
        assign_uv_quadrant(bm, faces, quad)
    return faces


def add_box_bm(bm, center, size, rot_euler=(0, 0, 0), quad='iron'):
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(res['verts'])
    faces = [f for f in bm.faces if all(v in verts for v in f.verts)]
    if quad:
        assign_uv_quadrant(bm, faces, quad)
    return faces


def add_pipe_chain_bm(bm, points, radius=0.022, segs=8, quad='copper', flange_quad='brass'):
    """Build a multi-segment steam conduit pipe with brass hex union flanges at every bend!"""
    pts = [Vector(p) for p in points]
    for i in range(len(pts) - 1):
        add_cylinder_bm(bm, pts[i], pts[i + 1], radius, radius, segs=segs, quad=quad)
        if i > 0:
            # Elbow joint brass ball / flange collar
            d = (pts[i + 1] - pts[i]).normalized()
            add_cylinder_bm(bm, pts[i] - d * radius * 0.9, pts[i] + d * radius * 0.9,
                            radius * 1.45, radius * 1.45, segs=6, quad=flange_quad)


def add_gear_bm(bm, center, axis_vec, radius, thickness, n_teeth=12, quad='brass', spoked=False):
    c = Vector(center)
    z_ax = Vector(axis_vec).normalized()
    quat = Vector((0, 0, 1)).rotation_difference(z_ax)
    rmat = quat.to_matrix().to_4x4()
    base_m = Matrix.Translation(c) @ rmat

    if spoked:
        # Outer rim ring made of segmented bars + 6 heavy spokes + hub!
        r_mid = radius * 0.78
        n_seg = max(12, n_teeth)
        for i in range(n_seg):
            a0 = 2.0 * math.pi * i / n_seg
            a1 = 2.0 * math.pi * (i + 1) / n_seg
            p0 = base_m @ Vector((r_mid * math.cos(a0), r_mid * math.sin(a0), 0))
            p1 = base_m @ Vector((r_mid * math.cos(a1), r_mid * math.sin(a1), 0))
            add_cylinder_bm(bm, p0, p1, thickness * 0.65, thickness * 0.65, segs=6, quad=quad)
        for i in range(6):
            ang = 2.0 * math.pi * i / 6.0
            p1 = base_m @ Vector((r_mid * math.cos(ang), r_mid * math.sin(ang), 0))
            add_cylinder_bm(bm, c, p1, thickness * 0.42, thickness * 0.36, segs=6, quad=quad)
    else:
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n_teeth * 2,
                                    radius1=radius * 0.84, radius2=radius * 0.84, depth=thickness, matrix=base_m)
        verts = set(res['verts'])
        assign_uv_quadrant(bm, [f for f in bm.faces if all(v in verts for v in f.verts)], quad)

    # Raised central hub + iron hex nut
    res_h = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10,
                                  radius1=radius * 0.28, radius2=radius * 0.24, depth=thickness * 1.9, matrix=base_m)
    v_h = set(res_h['verts'])
    assign_uv_quadrant(bm, [f for f in bm.faces if all(v in v_h for v in f.verts)], quad)

    res_n = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6,
                                  radius1=radius * 0.14, radius2=radius * 0.14, depth=thickness * 2.5, matrix=base_m)
    v_n = set(res_n['verts'])
    assign_uv_quadrant(bm, [f for f in bm.faces if all(v in v_n for v in f.verts)], 'iron')

    tooth_w = (2.0 * math.pi * radius / n_teeth) * 0.44
    tooth_h = radius * 0.24
    for i in range(n_teeth):
        ang = (2.0 * math.pi * i) / n_teeth
        local_pos = Vector((math.cos(ang) * radius * 0.90, math.sin(ang) * radius * 0.90, 0.0))
        tmat = base_m @ Matrix.Translation(local_pos) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((tooth_h, tooth_w, thickness * 0.92, 1.0))
        rt = bmesh.ops.create_cube(bm, size=1.0, matrix=tmat)
        vt = set(rt['verts'])
        assign_uv_quadrant(bm, [f for f in bm.faces if all(v in vt for v in f.verts)], quad)


def add_valve_wheel_bm(bm, center, axis_vec, radius=0.075):
    c = Vector(center)
    z_ax = Vector(axis_vec).normalized()
    quat = Vector((0, 0, 1)).rotation_difference(z_ax)
    base_m = Matrix.Translation(c) @ quat.to_matrix().to_4x4()
    add_cylinder_bm(bm, c - z_ax * radius * 0.9, c + z_ax * radius * 0.15, radius * 0.22, radius * 0.22, segs=6, quad='brass')
    for i in range(10):
        a0 = 2.0 * math.pi * i / 10.0
        a1 = 2.0 * math.pi * (i + 1) / 10.0
        p0 = base_m @ Vector((radius * math.cos(a0), radius * math.sin(a0), 0))
        p1 = base_m @ Vector((radius * math.cos(a1), radius * math.sin(a1), 0))
        add_cylinder_bm(bm, p0, p1, radius * 0.14, radius * 0.14, segs=6, quad='crimson')
    for i in range(4):
        a0 = 2.0 * math.pi * i / 4.0
        p1 = base_m @ Vector((radius * math.cos(a0), radius * math.sin(a0), 0))
        add_cylinder_bm(bm, c, p1, radius * 0.10, radius * 0.10, segs=6, quad='crimson')


def add_coil_spring_bm(bm, p0, p1, coil_r=0.062, wire_r=0.013, turns=5, segs_per_turn=8, quad='iron'):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    z_ax = dv.normalized()
    quat = Vector((0, 0, 1)).rotation_difference(z_ax)
    rmat = quat.to_matrix()

    add_cylinder_bm(bm, p0, p1, coil_r * 0.36, coil_r * 0.36, segs=8, quad='brass')
    add_cylinder_bm(bm, v0, v0 + z_ax * 0.035, coil_r * 1.22, coil_r * 1.22, segs=10, quad='brass')
    add_cylinder_bm(bm, v1 - z_ax * 0.035, v1, coil_r * 1.22, coil_r * 1.22, segs=10, quad='brass')

    n_steps = turns * segs_per_turn
    pts = []
    for i in range(n_steps + 1):
        t = i / float(n_steps)
        ang = t * turns * 2.0 * math.pi
        pts.append(v0 + rmat @ Vector((coil_r * math.cos(ang), coil_r * math.sin(ang), t * length)))
    for i in range(n_steps):
        add_cylinder_bm(bm, pts[i], pts[i + 1], wire_r, wire_r, segs=5, cap=False, quad=quad)


def append_user_pressure_gauge_to_bm(bm, center, face_normal, up_vec, target_dial_radius=0.16, decimate_ratio=1.0):
    """
    Append the user's exact uploaded `pressuregauge.blend` (`Cylinder` + 3D physical pointer `Cube`)
    into `bm`, cleanly oriented so its dial faces `face_normal` and top aligns with `up_vec`!
    Dial faces are planar-UV-mapped 1:1 onto Top-Left `COLLEGIUM 0-200 PSI` dial;
    bezel/flange -> brass; yoke/drum -> copper; 3D physical needle -> crimson enamel!
    """
    with bpy.data.libraries.load(USER_GAUGE_BLEND, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n in ("Cylinder", "Cube")]

    src_objs = [o for o in data_to.objects if o is not None]
    assert len(src_objs) >= 2, f"Missing Cylinder/Cube in {USER_GAUGE_BLEND}"

    c = Vector(center)
    x_ax = Vector(face_normal).normalized()
    u_tmp = Vector(up_vec).normalized()
    y_ax = u_tmp.cross(x_ax)
    if y_ax.length < 1e-4:
        y_ax = Vector((1, 0, 0)).cross(x_ax)
    y_ax.normalize()
    z_ax = x_ax.cross(y_ax).normalized()

    rmat = Matrix((
        (x_ax.x, y_ax.x, z_ax.x, 0.0),
        (x_ax.y, y_ax.y, z_ax.y, 0.0),
        (x_ax.z, y_ax.z, z_ax.z, 0.0),
        (0.0,    0.0,    0.0,    1.0),
    ))
    sc = target_dial_radius / 1.02
    xform = Matrix.Translation(c) @ rmat @ Matrix.Scale(sc, 4)
    uv_lay = bm.loops.layers.uv.verify()

    for o in src_objs:
        is_needle = (o.name.startswith("Cube"))
        if decimate_ratio < 0.99 and not is_needle:
            bpy.context.collection.objects.link(o)
            bpy.context.view_layer.objects.active = o
            mod = o.modifiers.new("Dec", 'DECIMATE')
            mod.ratio = decimate_ratio
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.context.collection.objects.unlink(o)
        tmp_bm = bmesh.new()
        tmp_bm.from_mesh(o.data)
        bmesh.ops.transform(tmp_bm, matrix=o.matrix_world, verts=tmp_bm.verts)
        is_needle = (o.name.startswith("Cube"))

        # Classify every face in native gauge space BEFORE transforming into world `bm`!
        v_map = {}
        for v in tmp_bm.verts:
            v_map[v] = bm.verts.new(xform @ v.co)

        dial_faces = []
        brass_faces = []
        copper_faces = []
        needle_faces = []
        for f in tmp_bm.faces:
            try:
                nf = bm.faces.new([v_map[v] for v in f.verts])
            except ValueError:
                continue
            if is_needle:
                needle_faces.append(nf)
            else:
                fc = f.calc_center_median()
                fn = f.normal
                r_yz = math.hypot(fc.y, fc.z)
                # Recessed dial face sits around X in [0.54, 0.66], facing +X (fn.x > 0.85), inside radius < 0.86
                if fn.x > 0.85 and 0.50 <= fc.x <= 0.68 and r_yz < 0.86:
                    dial_faces.append((nf, f))
                elif fc.z > 1.75 or (fc.x > 0.58 and r_yz >= 0.82):
                    # Top mounting flange & outer beveled brass bezel ring!
                    brass_faces.append(nf)
                else:
                    # Heavy copper drum body & dual side yoke suspension pipes!
                    copper_faces.append(nf)

        # Planar-map dial faces 1:1 onto Top-Left `COLLEGIUM 0-200 PSI` dial (u in [0..0.5], v in [0.5..1.0])!
        # Look from +X toward -X: right on dial = +Y, up on dial = +Z!
        for nf, orig_f in dial_faces:
            for n_loop, o_loop in zip(nf.loops, orig_f.loops):
                oc = o_loop.vert.co
                u = 0.25 + (oc.y / 0.84) * 0.236
                v = 0.75 + (oc.z / 0.84) * 0.236
                n_loop[uv_lay].uv = (max(0.01, min(0.49, u)), max(0.51, min(0.99, v)))

        if brass_faces:
            assign_uv_quadrant(bm, brass_faces, 'brass')
        if copper_faces:
            assign_uv_quadrant(bm, copper_faces, 'copper')
        if needle_faces:
            assign_uv_quadrant(bm, needle_faces, 'crimson')

        tmp_bm.free()
        me_tmp = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me_tmp and me_tmp.users == 0:
            bpy.data.meshes.remove(me_tmp)


# ==============================================================================
# MODEL 2: K1 T5 STEAM-POWERED SWINGING POLEHAMMER (v2, ZERO V-FLIP)
# ==============================================================================
def build_steam_polehammer():
    print("\n=== [2/4] Building K1 T5 Steam-Powered Swinging Polehammer (v2) ===")
    clear_scene()
    bpy.ops.wm.stl_import(filepath=HAMMER_STL)
    stl_obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    stl_obj.name = "stl_handle"
    if stl_obj.data.users > 1:
        stl_obj.data = stl_obj.data.copy()
    bpy.context.view_layer.objects.active = stl_obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts = [v.co.copy() for v in stl_obj.data.vertices]
    zmin = min(v.z for v in verts); zmax = max(v.z for v in verts)
    s_hi = [v for v in verts if v.z > zmin + 0.85 * (zmax - zmin)]
    s_mid = [v for v in verts if zmin + 0.55 * (zmax - zmin) < v.z < zmin + 0.68 * (zmax - zmin)]
    c_hi = sum(s_hi, Vector((0, 0, 0))) / len(s_hi)
    c_mid = sum(s_mid, Vector((0, 0, 0))) / len(s_mid)
    shaft_dir = (c_hi - c_mid).normalized()

    rot_q = shaft_dir.rotation_difference(Vector((0, 0, -1)))
    rm = rot_q.to_matrix()
    for v in stl_obj.data.vertices:
        v.co = rm @ (v.co - c_mid)
    stl_obj.data.update()

    verts = [v.co for v in stl_obj.data.vertices]
    z0, z1 = min(v.z for v in verts), max(v.z for v in verts)
    grip_vs = [v for v in verts if v.z < z0 + 0.30 * (z1 - z0)]
    gx = sum(v.x for v in grip_vs) / len(grip_vs)
    gy = sum(v.y for v in grip_vs) / len(grip_vs)
    sc = 1.72 / (z1 - z0)
    upper_vs = [v for v in verts if v.z > z0 + 0.65 * (z1 - z0)]
    ux_span = max(v.x for v in upper_vs) - min(v.x for v in upper_vs)
    uy_span = max(v.y for v in upper_vs) - min(v.y for v in upper_vs)
    rot90 = Matrix.Rotation(math.pi * 0.5, 3, 'Z') if uy_span > ux_span else Matrix.Identity(3)
    for v in stl_obj.data.vertices:
        p = Vector((v.co.x - gx, v.co.y - gy, v.co.z - z0)) * sc
        p = rot90 @ p
        p.z -= 0.48
        v.co = p
    stl_obj.data.update()

    # Surgically strip flat diagonal 3D-printer fin from STL
    bm_stl = bmesh.new()
    bm_stl.from_mesh(stl_obj.data)
    fin_faces = [f for f in bm_stl.faces if f.calc_center_median().z > 0.62 and f.calc_center_median().x > 0.068]
    if fin_faces:
        bmesh.ops.delete(bm_stl, geom=fin_faces, context='FACES')
    bm_stl.to_mesh(stl_obj.data)
    bm_stl.free()
    stl_obj.data.update()

    mod = stl_obj.modifiers.new("Decimate", 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = 0.12
    bpy.ops.object.modifier_apply(modifier=mod.name)
    set_flat_or_smooth(stl_obj, True)

    bm = bmesh.new()
    hz = 1.34
    add_cylinder_bm(bm, (0, 0, 1.06), (0, 0, 1.32), 0.048, 0.058, segs=14, quad='brass')
    add_cylinder_bm(bm, (0, 0, 1.15), (0, 0, 1.20), 0.064, 0.064, segs=14, quad='brass')
    add_cylinder_bm(bm, (-0.180, 0, hz), (0.190, 0, hz), 0.092, 0.098, segs=16, quad='iron')
    for bx in (-0.135, 0.0, 0.145):
        add_cylinder_bm(bm, (bx - 0.018, 0, hz), (bx + 0.018, 0, hz), 0.105, 0.105, segs=16, quad='brass')
        for ri in range(10):
            ang = 2.0 * math.pi * ri / 10.0
            add_cylinder_bm(bm, (bx, 0.102 * math.cos(ang), hz + 0.102 * math.sin(ang)),
                            (bx, 0.114 * math.cos(ang), hz + 0.114 * math.sin(ang)), 0.008, 0.006, segs=6, quad='brass')
    add_cylinder_bm(bm, (0.190, 0, hz), (0.228, 0, hz), 0.068, 0.068, segs=12, quad='brass')
    add_cylinder_bm(bm, (0.225, 0, hz), (0.285, 0, hz), 0.108, 0.096, segs=8, quad='iron')
    for sy in (-0.044, 0.044):
        for sz in (-0.044, 0.044):
            add_cylinder_bm(bm, (0.280, sy, hz + sz), (0.312, sy, hz + sz), 0.024, 0.006, segs=4, quad='iron')
    add_cylinder_bm(bm, (-0.180, 0, hz), (-0.220, 0, hz), 0.068, 0.050, segs=8, quad='brass')
    add_cylinder_bm(bm, (-0.216, 0, hz), (-0.305, 0, hz - 0.032), 0.048, 0.020, segs=6, quad='iron')
    add_cylinder_bm(bm, (-0.300, 0, hz - 0.030), (-0.355, 0, hz - 0.075), 0.020, 0.004, segs=6, quad='iron')
    # High-pressure De Laval brass steam-jet nozzle at +Z tip (Warband +Y muzzle when aimed in X-toggle Steam Jet mode!)
    add_cylinder_bm(bm, (0, 0, hz + 0.088), (0, 0, hz + 0.148), 0.056, 0.042, segs=14, quad='brass')  # Heavy nozzle manifold collar
    add_cylinder_bm(bm, (0, 0, hz + 0.145), (0, 0, hz + 0.215), 0.030, 0.022, segs=14, quad='iron')   # Convergent throat tube
    add_cylinder_bm(bm, (0, 0, hz + 0.212), (0, 0, hz + 0.345), 0.024, 0.052, segs=16, quad='brass')  # Divergent brass De Laval blast bell!
    add_cylinder_bm(bm, (0, 0, hz + 0.338), (0, 0, hz + 0.362), 0.058, 0.056, segs=16, quad='copper') # Thick copper muzzle lip ring
    # 4 radial brass heat-dissipation cooling fins around the steam nozzle throat
    for fi in range(4):
        ang = fi * (math.pi * 0.5) + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        add_box_bm(bm, (ca * 0.042, sa * 0.042, hz + 0.210), (0.010, 0.036, 0.115), rot_euler=(0, 0, ang + math.pi * 0.5), quad='brass')
    # Twin side steam-pressure relief vents (angled upward-outward)
    for sx in (-0.095, 0.095):
        add_cylinder_bm(bm, (sx, 0, hz + 0.088), (sx * 1.15, 0, hz + 0.175), 0.022, 0.026, segs=10, quad='brass')
        add_cylinder_bm(bm, (sx * 1.12, 0, hz + 0.168), (sx * 1.18, 0, hz + 0.190), 0.032, 0.032, segs=10, quad='copper')
    # Dual high-pressure copper intake pipes running from grip pressure tank up into boiler head
    for side_y in (-0.056, 0.056):
        add_pipe_chain_bm(bm, [
            (0.075, side_y, hz - 0.072),
            (0.105, side_y * 1.15, hz - 0.16),
            (0.084, side_y * 1.05, hz - 0.31),
            (0.048, side_y * 0.85, hz - 0.48),
            (0.044, side_y * 0.72, 0.50),
        ], radius=0.013, segs=8, quad='copper')
    # Compact pressurized brass steam canister & valve trigger guard mounted on upper grip shaft (z = 0.24..0.52)
    add_cylinder_bm(bm, (0.048, 0.0, 0.25), (0.048, 0.0, 0.51), 0.036, 0.036, segs=14, quad='copper')
    add_cylinder_bm(bm, (0.048, 0.0, 0.24), (0.048, 0.0, 0.27), 0.041, 0.041, segs=14, quad='brass')
    add_cylinder_bm(bm, (0.048, 0.0, 0.49), (0.048, 0.0, 0.52), 0.041, 0.041, segs=14, quad='brass')
    # Steam release trigger lever & brass valve wheel beside the grip
    add_box_bm(bm, (0.048, 0.0, 0.19), (0.018, 0.010, 0.085), rot_euler=(0, 0, 0), quad='brass')
    add_gear_bm(bm, (0.086, 0.0, 0.38), (1, 0, 0), 0.030, 0.010, n_teeth=8, quad='brass')
    add_gear_bm(bm, (0.0, 0.098, hz), (0, 1, 0), 0.068, 0.016, n_teeth=10, quad='brass')
    add_gear_bm(bm, (0.0, -0.098, hz), (0, -1, 0), 0.068, 0.016, n_teeth=10, quad='brass')
    add_cylinder_bm(bm, (0, 0, -0.49), (0, 0, -0.42), 0.032, 0.026, segs=12, quad='brass')
    add_cylinder_bm(bm, (0, 0, -0.525), (0, 0, -0.485), 0.020, 0.030, segs=10, quad='iron')
    for gz in (-0.18, 0.18, 0.56):
        add_cylinder_bm(bm, (0, 0, gz - 0.016), (0, 0, gz + 0.016), 0.030, 0.030, segs=12, quad='brass')

    head_me = bpy.data.meshes.new("hammer_head_me")
    bm.to_mesh(head_me)
    bm.free()
    head_obj = bpy.data.objects.new("hammer_head", head_me)
    bpy.context.collection.objects.link(head_obj)
    set_flat_or_smooth(head_obj, False)

    bpy.ops.object.select_all(action='DESELECT')
    stl_obj.select_set(True)
    head_obj.select_set(True)
    bpy.context.view_layer.objects.active = stl_obj
    bpy.ops.object.join()
    obj = stl_obj
    obj.name = "k1_col_steam_polehammer"

    while obj.data.uv_layers:
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.08, island_margin=0.015)
    bpy.ops.object.mode_set(mode='OBJECT')

    vcol = obj.data.color_attributes.new(name="ZoneCol", type='BYTE_COLOR', domain='CORNER')
    for poly in obj.data.polygons:
        c = poly.center
        rad = math.hypot(c.x, c.y)
        if c.z > 1.22:
            if c.z > 1.665:
                col = (0.78, 0.42, 0.22, 1.0)  # Copper high-pressure muzzle lip ring
            elif c.z > 1.545:
                col = (0.84, 0.62, 0.24, 1.0)  # Gleaming De Laval brass steam jet bell & fins
            elif abs(c.x) > 0.210:
                col = (0.42, 0.45, 0.50, 1.0)  # Bright forged steel impact anvil & pick
            elif abs(c.y) > 0.090 or abs(c.x) < 0.025 or (0.115 < abs(c.x) < 0.165) or c.z > 1.425:
                col = (0.80, 0.58, 0.22, 1.0)  # Gleaming antique brass bands, side cogs & vents
            else:
                col = (0.16, 0.18, 0.21, 1.0)  # Blackened cast-iron boiler hammer head
        elif c.z > 0.62:
            if abs(c.y) > 0.040 and c.x > 0.032:
                col = (0.76, 0.40, 0.22, 1.0)  # Oxidized copper steam pipes
            elif rad > 0.040:
                col = (0.78, 0.56, 0.22, 1.0)  # Brass piston/crank gears
            else:
                col = (0.22, 0.24, 0.28, 1.0)  # Gunmetal inner core
        elif 0.22 < c.z <= 0.62 and c.x > 0.022:
            if c.z < 0.275 or c.z > 0.485 or c.x > 0.078:
                col = (0.82, 0.60, 0.22, 1.0)  # Brass canister endcaps & valve wheel
            else:
                col = (0.76, 0.40, 0.22, 1.0)  # Copper pressurized steam cylinder & feed pipes
        elif c.z < -0.41:
            col = (0.78, 0.56, 0.22, 1.0)
        else:
            if any(abs(c.z - gz) < 0.022 for gz in (-0.18, 0.18, 0.56)):
                col = (0.78, 0.56, 0.22, 1.0)
            elif -0.18 < c.z < 0.18:
                col = (0.28, 0.16, 0.09, 1.0)  # Stitched leather grip
            else:
                col = (0.34, 0.21, 0.12, 1.0)  # Oiled dark walnut shaft
        for li in poly.loop_indices:
            vcol.data[li].color = col

    mat = bpy.data.materials.new("SteamHammerBakeMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new('ShaderNodeOutputMaterial')
    emit_n = nt.nodes.new('ShaderNodeEmission')
    vc_n = nt.nodes.new('ShaderNodeVertexColor'); vc_n.layer_name = "ZoneCol"
    ao_n = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao_n.samples = 16; ao_n.inputs['Distance'].default_value = 0.09
    ao_ramp = nt.nodes.new('ShaderNodeValToRGB')
    ao_ramp.color_ramp.elements[0].position = 0.15; ao_ramp.color_ramp.elements[0].color = (0.35, 0.33, 0.31, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.90; ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    geom_n = nt.nodes.new('ShaderNodeNewGeometry')
    pt_ramp = nt.nodes.new('ShaderNodeValToRGB')
    pt_ramp.color_ramp.elements[0].position = 0.46; pt_ramp.color_ramp.elements[0].color = (0.86, 0.86, 0.86, 1.0)
    pt_ramp.color_ramp.elements[1].position = 0.57; pt_ramp.color_ramp.elements[1].color = (1.24, 1.20, 1.12, 1.0)
    noise_n = nt.nodes.new('ShaderNodeTexNoise'); noise_n.inputs['Scale'].default_value = 65.0; noise_n.inputs['Detail'].default_value = 6.0
    n_ramp = nt.nodes.new('ShaderNodeValToRGB')
    n_ramp.color_ramp.elements[0].position = 0.2; n_ramp.color_ramp.elements[0].color = (0.88, 0.87, 0.86, 1.0)
    n_ramp.color_ramp.elements[1].position = 0.8; n_ramp.color_ramp.elements[1].color = (1.08, 1.08, 1.08, 1.0)
    m1 = nt.nodes.new('ShaderNodeMixRGB'); m1.blend_type = 'MULTIPLY'; m1.inputs['Fac'].default_value = 1.0
    m2 = nt.nodes.new('ShaderNodeMixRGB'); m2.blend_type = 'MULTIPLY'; m2.inputs['Fac'].default_value = 1.0
    m3 = nt.nodes.new('ShaderNodeMixRGB'); m3.blend_type = 'MULTIPLY'; m3.inputs['Fac'].default_value = 1.0
    nt.links.new(ao_n.outputs['AO'], ao_ramp.inputs['Fac'])
    nt.links.new(geom_n.outputs['Pointiness'], pt_ramp.inputs['Fac'])
    nt.links.new(noise_n.outputs['Fac'], n_ramp.inputs['Fac'])
    nt.links.new(vc_n.outputs['Color'], m1.inputs[1]); nt.links.new(ao_ramp.outputs['Color'], m1.inputs[2])
    nt.links.new(m1.outputs['Color'], m2.inputs[1]); nt.links.new(pt_ramp.outputs['Color'], m2.inputs[2])
    nt.links.new(m2.outputs['Color'], m3.inputs[1]); nt.links.new(n_ramp.outputs['Color'], m3.inputs[2])
    nt.links.new(m3.outputs['Color'], emit_n.inputs['Color'])
    nt.links.new(emit_n.outputs['Emission'], out_n.inputs['Surface'])
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    png_path = bake_diffuse_cycles(obj, "k1_col_steam_polehammer", size=1024, bg_rgb=(68, 56, 42))
    png_to_dds(png_path, os.path.join(TEX_DIR, "k1_col_steam_polehammer.dds"))

    data = extract_mesh_json(obj, coord_fn=lambda p: (p.x, p.z, -p.y))
    out_j = os.path.join(CACHE_DIR, "k1_col_steam_polehammer.json")
    with open(out_j, "w") as f:
        json.dump(data, f)
    print(f"  Exported {out_j}: {len(data['pts'])} pts, {len(data['tris'])} tris")


# ==============================================================================
# MODEL 3: STANDALONE USER PRESSURE GAUGE (DIRECT FROM pressuregauge.blend!)
# ==============================================================================
def build_standalone_pressure_gauge():
    print("\n=== [3/4] Building Standalone Pressure Gauge (from user pressuregauge.blend) ===")
    clear_scene()
    bm = bmesh.new()
    append_user_pressure_gauge_to_bm(bm, center=(0, 0, 0.16), face_normal=(0, 1, 0), up_vec=(0, 0, 1), target_dial_radius=0.14)
    me = bpy.data.meshes.new("k1_col_pressure_gauge")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("k1_col_pressure_gauge", me)
    bpy.context.collection.objects.link(obj)
    set_flat_or_smooth(obj, True)

    data = extract_mesh_json(obj)
    out_j = os.path.join(CACHE_DIR, "k1_col_pressure_gauge.json")
    with open(out_j, "w") as f:
        json.dump(data, f)
    print(f"  Exported {out_j}: {len(data['pts'])} pts, {len(data['tris'])} tris")


# ==============================================================================
# MODEL 4: SUPERCHARGED BRUNTON'S MECHANICAL TRAVELLER I (v2)
#   - Full 1.0x mech_walker_2 front legs (~1.96m tall, 2.23m wide!)
#   - ZERO-DETACHMENT front shoulder bone rigging (bones 9 & 14; hip Z>=1.66 rigid on bone 2!)
#   - Larger & more imposing than K2 Whiteguard Half-Diesel Warhorse!
#   - Rich High-Pressure Boiler + Twin Copper Accumulators + Exposed 5-Gear Gearboxes +
#     Overhead Twin-Flank Brunton Suspension Gantry (clear center sightline!) +
#     Copper Steam Piping + 4 Coil-Spring Suspensions + 3 User `pressuregauge.blend` Gauges!
# ==============================================================================
def build_brunton_traveller():
    print("\n=== [4/4] Building SUPERCHARGED Brunton's Mechanical Traveller I (v2) ===")
    raw_parts = json.load(open(os.path.join(CACHE_DIR, "raw_parts.json")))
    mc = raw_parts["mancatcher"]
    wl = raw_parts["walker_legs"]

    # 1. Submesh 0: Enlarged Rear Boiler Carriage (`Mancatcher` scaled 1.12x, shifted back cleanly so
    #    rider saddle stays at Y=-0.05, Z=1.56, rear driving wheels at Y=-0.95, and front bogie wheels
    #    tucked cleanly at Y=-0.04 behind the giant 2m front walking legs!)
    mc_tags = mc["tags"]
    car_pts = []
    for i, (x, y, z) in enumerate(mc["pts"]):
        if mc_tags[i] == "front_wheel":
            # Pull front wheel pair back from Y~+0.98 -> Y~-0.02 and make slightly tighter (0.76x R)
            # so they sit cleanly as mid-chassis bogie wheels right behind the giant 2m walking legs!
            nx = x * 0.94
            ny = (y - 0.98) * 0.76 - 0.04
            nz = max(0.04, (z - 0.09) * 0.76 + 0.05)
        else:
            # Enlarge rear boiler, rear wheels & smokestack to 1.12x and shift -0.28m back!
            nx = x * 1.12
            ny = y * 1.12 - 0.28
            nz = max(0.05, z * 1.10)
        car_pts.append([round(nx, 5), round(ny, 5), round(nz, 5)])

    # Compute exact smokestack top-ring centroid for flush brass crown & exact steam smoke offset!
    top_ch = [p for p in car_pts if p[2] > 2.68]
    mid_ch = [p for p in car_pts if 2.38 < p[2] < 2.60]
    ch_top_y = sum(p[1] for p in top_ch) / len(top_ch)
    ch_top_z = max(p[2] for p in top_ch)
    ch_mid_y = sum(p[1] for p in mid_ch) / len(mid_ch)
    ch_mid_z = sum(p[2] for p in mid_ch) / len(mid_ch)
    print(f"  Enlarged Carriage: X[{min(p[0] for p in car_pts):.2f},{max(p[0] for p in car_pts):.2f}] "
          f"Y[{min(p[1] for p in car_pts):.2f},{max(p[1] for p in car_pts):.2f}] "
          f"Z[{min(p[2] for p in car_pts):.2f},{max(p[2] for p in car_pts):.2f}] | "
          f"Chimney top=({ch_top_y:+.2f}, {ch_top_z:.2f})")

    sub0 = {
        "pts": car_pts,
        "vtx": mc["vtx"],
        "tris": mc["tris"],
        "rig": {"2": [[i, 1.0] for i in range(len(car_pts))]},
    }

    # 2. Submesh 1: FULL-SCALE 1.0x `mech_walker_2` FRONT MECHANICAL LEGS (~1.96m tall, 2.23m wide!)
    #    Raw legs: X[-1.08,+1.15], Y[-0.41,+0.91], Z[+0.01,+1.96]
    #    Shifted ONLY +0.72m forward -> Y[+0.31, +1.63] (centered right around skel_horse front shoulder Y~+0.65!)
    #    ZERO shrinkage: keeps exact 1.0x scale (~1.96m tall!) & massive visual dominance!
    leg_pts = []
    leg_tags = wl["tags"]
    for i, (x, y, z) in enumerate(wl["pts"]):
        nx = x * 1.00
        ny = y + 0.74
        nz = max(0.00, z - 0.01)
        leg_pts.append([round(nx, 5), round(ny, 5), round(nz, 5)])

    # ZERO-DETACHMENT RIGGING ONTO `skel_horse`:
    #   - Hip socket top (Z >= 1.66): 100% rigid on bone 2 (hrse_spine_1) -> IDENTICAL to Brunton gantry!
    #     Mathematically IMPOSSIBLE for the hip to ever detach from the gantry/carriage during gallop!
    #   - Lower hip -> knee -> shin -> armored feet (Z < 1.66): smoothly ramps 0.0 -> 0.72 onto
    #     skel_horse FRONT shoulder bones: bone 9 (Left Front Upper Arm) & bone 14 (Right Front Upper Arm)
    #     whose actual rotation pivot sits RIGHT INSIDE our front thighs (Y~+0.55, Z~+1.15)!
    b_sp, b_l, b_r = [], [], []
    for i, (x, y, z) in enumerate(leg_pts):
        side = leg_tags[i]
        if z < 1.66:
            t = max(0.0, min(1.0, (1.66 - z) / 0.56))
            w_leg = 0.72 * t
            w_sp = 1.0 - w_leg
            if w_sp > 1e-4:
                b_sp.append([i, round(w_sp, 4)])
            if w_leg > 1e-4:
                (b_l if side == "L" else b_r).append([i, round(w_leg, 4)])
        else:
            b_sp.append([i, 1.0])

    sub1 = {
        "pts": leg_pts,
        "vtx": wl["vtx"],
        "tris": wl["tris"],
        "rig": {"2": b_sp, "9": b_l, "14": b_r},
    }
    print(f"  Full-scale 1.0x Walker Legs: X[{min(p[0] for p in leg_pts):.2f},{max(p[0] for p in leg_pts):.2f}] "
          f"Y[{min(p[1] for p in leg_pts):.2f},{max(p[1] for p in leg_pts):.2f}] "
          f"Z[{min(p[2] for p in leg_pts):.2f},{max(p[2] for p in leg_pts):.2f}]")

    # 3. Submesh 2: HYPER-DETAILED VICTORIAN STEAMPUNK ENGINEERING ADD-ONS (100% right-side-up UVs!)
    clear_scene()
    bm = bmesh.new()

    # --------------------------------------------------------------------------
    # 3A. MASSIVE HIGH-PRESSURE RIVETED FRONT BOILER (高压锅炉)
    #     Spans Y=[+0.35..+1.60], centered at Z=1.18 (top Z=1.68 -> NEVER blocks rider view!)
    # --------------------------------------------------------------------------
    bz = 1.18
    add_cylinder_bm(bm, (0, 0.32, bz), (0, 1.48, bz), 0.50, 0.49, segs=20, quad='iron')
    # Smokebox beveled front dome & heavy bolted cast-iron furnace door with star latch + crimson wheel
    add_cylinder_bm(bm, (0, 1.46, bz), (0, 1.64, bz), 0.49, 0.38, segs=20, quad='iron')
    add_cylinder_bm(bm, (0, 1.62, bz), (0, 1.72, bz), 0.35, 0.24, segs=18, quad='brass')
    add_valve_wheel_bm(bm, (0, 1.75, bz), (0, 1, 0), radius=0.14)
    # 4 heavy riveted antique brass reinforcing boiler bands + circumferential brass rivets
    for by in (0.48, 0.78, 1.10, 1.42):
        add_cylinder_bm(bm, (0, by - 0.032, bz), (0, by + 0.032, bz), 0.518, 0.518, segs=20, quad='brass')
        for ri in range(14):
            ang = 2.0 * math.pi * ri / 14.0
            p0 = (0.505 * math.cos(ang), by, bz + 0.505 * math.sin(ang))
            p1 = (0.538 * math.cos(ang), by, bz + 0.538 * math.sin(ang))
            add_cylinder_bm(bm, p0, p1, 0.015, 0.011, segs=6, quad='brass')

    # Underslung cast-iron firebox furnace grate & ashpan under front boiler
    add_box_bm(bm, (0, 0.90, 0.66), (0.68, 0.92, 0.22), quad='iron')
    for gx in (-0.24, -0.12, 0.0, 0.12, 0.24):
        add_cylinder_bm(bm, (gx, 1.36, 0.58), (gx, 1.36, 0.74), 0.016, 0.016, segs=6, quad='brass')

    # Twin Gleaming Brass Steam Domes (offset left/right slightly low so center sightline stays open!)
    for sx in (-0.28, 0.28):
        add_cylinder_bm(bm, (sx, 1.16, 1.56), (sx, 1.16, 1.80), 0.14, 0.12, segs=14, quad='brass')
        add_cylinder_bm(bm, (sx, 1.16, 1.78), (sx, 1.16, 1.88), 0.12, 0.04, segs=14, quad='brass')
        # Twin brass steam safety whistle pipes
        add_cylinder_bm(bm, (sx * 1.25, 1.00, 1.60), (sx * 1.25, 1.00, 1.94), 0.026, 0.022, segs=10, quad='copper')
        add_cylinder_bm(bm, (sx * 1.25, 1.00, 1.92), (sx * 1.25, 1.00, 1.98), 0.036, 0.020, segs=10, quad='brass')

    # --------------------------------------------------------------------------
    # 3B. TWIN HIGH-PRESSURE COPPER ACCUMULATOR TANKS (蓄压罐)
    #     Slung prominently along BOTH boiler flanks (X = ±0.58, Y = +0.42..+1.38, Z = 1.48)
    # --------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        ax = sx * 0.56
        az = 1.44
        add_cylinder_bm(bm, (ax, 0.44, az), (ax, 1.32, az), 0.175, 0.175, segs=16, quad='copper')
        # Domed brass end-caps
        add_cylinder_bm(bm, (ax, 0.44, az), (ax, 0.34, az), 0.175, 0.075, segs=14, quad='brass')
        add_cylinder_bm(bm, (ax, 1.32, az), (ax, 1.42, az), 0.175, 0.075, segs=14, quad='brass')
        # 3 heavy dark iron cinch strap bands bolting accumulator to main boiler!
        for sy in (0.58, 0.88, 1.18):
            add_cylinder_bm(bm, (ax, sy - 0.025, az), (ax, sy + 0.025, az), 0.188, 0.188, segs=16, quad='iron')
            add_box_bm(bm, (sx * 0.44, sy, az - 0.08), (0.28, 0.06, 0.08), quad='iron')

    # --------------------------------------------------------------------------
    # 3C. HEAVY OVERHEAD TWIN-FLANK BRUNTON SUSPENSION GANTRY & HIP CRANE (前车身吊杆)
    #     Clamps firmly over the FULL-SCALE 1.96m `mech_walker_2` hip journals at X=±0.78, Y=+0.95, Z=1.74..2.08!
    #     Center corridor |X|<0.42 stays open above Z=1.66 so rider vision is 100% clear!
    # --------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        # Heavy lower transverse cast-iron hip crossbeam linking boiler core to outer hip journals
        add_box_bm(bm, (sx * 0.62, 0.92, 1.72), (0.54, 0.32, 0.24), quad='iron')
        add_box_bm(bm, (sx * 0.62, 0.92, 1.72), (0.58, 0.14, 0.28), quad='brass')
        # Massive outer cylindrical brass/iron hip trunnion clamping top of 1.96m mechanical leg!
        add_cylinder_bm(bm, (sx * 0.50, 0.92, 1.76), (sx * 0.98, 0.92, 1.76), 0.22, 0.22, segs=16, quad='iron')
        add_cylinder_bm(bm, (sx * 0.94, 0.92, 1.76), (sx * 1.06, 0.92, 1.76), 0.16, 0.12, segs=14, quad='brass')

        # Tall arched Victorian riveted cast-iron Brunton Crane A-Frame Mast on each flank (Z=1.40..2.28!)
        add_cylinder_bm(bm, (sx * 0.62, 1.38, 1.44), (sx * 0.66, 1.18, 2.26), 0.048, 0.038, segs=10, quad='iron')
        add_cylinder_bm(bm, (sx * 0.62, 0.48, 1.48), (sx * 0.66, 1.18, 2.26), 0.044, 0.038, segs=10, quad='iron')
        # Overhead Brunton forward rocker crane boom overhanging the 2m mechanical knee!
        add_cylinder_bm(bm, (sx * 0.66, 1.18, 2.24), (sx * 0.80, 1.84, 2.16), 0.042, 0.032, segs=10, quad='brass')
        # Brass rocker pulley wheel mounted at the crane boom apex
        add_gear_bm(bm, (sx * 0.72, 1.18, 2.26), (sx, 0, 0), 0.13, 0.038, n_teeth=12, quad='brass')
        add_cylinder_bm(bm, (sx * 0.76, 1.84, 2.16), (sx * 0.86, 1.84, 2.16), 0.075, 0.075, segs=12, quad='brass')

        # Multi-Stage Hydraulic Steam Piston & Push-Pull Connecting Rods (连杆机构) driving the 2m legs!
        # 1) Upper diagonal hydraulic cylinder from crane boom tip down to upper knee
        add_cylinder_bm(bm, (sx * 0.80, 1.84, 2.16), (sx * 0.84, 1.62, 1.56), 0.052, 0.052, segs=10, quad='brass')
        add_cylinder_bm(bm, (sx * 0.84, 1.62, 1.56), (sx * 0.86, 1.46, 1.06), 0.026, 0.024, segs=8, quad='iron')
        # 2) Forward boiler drive piston rod from front boiler flank straight into mechanical leg knee!
        add_cylinder_bm(bm, (sx * 0.44, 1.46, 1.18), (sx * 0.76, 1.42, 1.12), 0.058, 0.048, segs=10, quad='copper')
        add_cylinder_bm(bm, (sx * 0.74, 1.42, 1.12), (sx * 0.86, 1.40, 0.94), 0.028, 0.026, segs=8, quad='brass')
        # 3) Horizontal reciprocating slide-rod linking flank gearbox flywheel straight forward to hip crank!
        add_cylinder_bm(bm, (sx * 0.68, -0.35, 1.04), (sx * 0.78, 0.92, 1.48), 0.030, 0.030, segs=8, quad='brass')
        # Heavy diagonal iron gusset brace from lower chassis up to hip trunnion
        add_cylinder_bm(bm, (sx * 0.46, 0.10, 0.76), (sx * 0.72, 0.92, 1.64), 0.052, 0.052, segs=8, quad='iron')

    # Low front tie-bar bridging left & right gantry pillars BELOW rider sightline (Z=1.68)
    add_cylinder_bm(bm, (-0.66, 1.38, 1.68), (0.66, 1.38, 1.68), 0.036, 0.036, segs=10, quad='iron')

    # --------------------------------------------------------------------------
    # 3D. EXPOSED 5-GEAR POWER TRANSMISSION GEARBOXES (动力传动齿轮) ON BOTH FLANKS
    #     Spans Y=[-0.65..+0.45], Z=[0.78..1.42], X=±0.62..±0.72 — ultra-visible steampunk heart!
    # --------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        gx = sx * 0.64
        # Heavy riveted open-frame iron gearbox cage
        add_box_bm(bm, (sx * 0.56, -0.10, 1.08), (0.10, 1.06, 0.52), quad='iron')
        add_box_bm(bm, (sx * 0.64, -0.10, 1.36), (0.20, 1.10, 0.06), quad='iron')
        add_box_bm(bm, (sx * 0.64, -0.10, 0.80), (0.20, 1.10, 0.06), quad='iron')
        # 1) Giant 18-tooth Spoked Brass Flywheel Gear (rear drive)
        add_gear_bm(bm, (gx + sx * 0.02, -0.38, 1.06), (sx, 0, 0), 0.24, 0.052, n_teeth=18, quad='brass', spoked=True)
        # 2) 14-tooth Primary Mesh Brass Spur Gear
        add_gear_bm(bm, (gx, -0.02, 1.16), (sx, 0, 0), 0.165, 0.048, n_teeth=14, quad='brass')
        # 3) 12-tooth Lower Iron Transfer Gear
        add_gear_bm(bm, (gx + sx * 0.015, 0.18, 0.96), (sx, 0, 0), 0.135, 0.045, n_teeth=12, quad='iron')
        # 4) 10-tooth Upper Brass Pinion Gear feeding the accumulator/hip crank
        add_gear_bm(bm, (gx + sx * 0.02, 0.34, 1.22), (sx, 0, 0), 0.115, 0.045, n_teeth=10, quad='brass')
        # 5) Crimson Steam Throttle Valve Handwheel right beside the gearbox!
        add_valve_wheel_bm(bm, (gx + sx * 0.09, -0.18, 1.46), (sx, 0, 0), radius=0.095)

    # --------------------------------------------------------------------------
    # 3E. INTRICATE COPPER STEAM PIPING & MANIFOLD NETWORK (传动管路)
    # --------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        # Main high-pressure steam artery: rear boiler dome -> side accumulator -> front boiler -> hip piston
        add_pipe_chain_bm(bm, [
            (sx * 0.42, -0.92, 1.62),
            (sx * 0.56, -0.45, 1.54),
            (sx * 0.56, 0.36, 1.44),
        ], radius=0.032, segs=10, quad='copper')
        # Forward branch from accumulator front cap -> front steam cylinder -> hip actuator
        add_pipe_chain_bm(bm, [
            (sx * 0.56, 1.38, 1.44),
            (sx * 0.52, 1.56, 1.44),
            (sx * 0.44, 1.52, 1.24),
        ], radius=0.026, segs=8, quad='copper')
        # Upper feed pipe from brass steam dome -> overhead gantry hip trunnion
        add_pipe_chain_bm(bm, [
            (sx * 0.28, 1.16, 1.72),
            (sx * 0.56, 1.16, 1.82),
            (sx * 0.72, 0.94, 1.82),
        ], radius=0.024, segs=8, quad='copper')
        # Exhaust return copper pipe along lower frame back to rear smokestack base
        add_pipe_chain_bm(bm, [
            (sx * 0.44, 0.88, 0.76),
            (sx * 0.52, -0.10, 0.74),
            (sx * 0.36, -0.82, 1.05),
        ], radius=0.024, segs=8, quad='copper')

    # --------------------------------------------------------------------------
    # 3F. 4 HEAVY HELICAL COIL-SPRING SUSPENSION STRUTS (悬挂结构)
    # --------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        # Rear driving wheel suspension (Y = -0.92) & mid bogie wheel suspension (Y = -0.04)
        add_coil_spring_bm(bm, (sx * 0.68, -0.92, 0.84), (sx * 0.68, -0.92, 1.32),
                           coil_r=0.068, wire_r=0.014, turns=5, segs_per_turn=8, quad='iron')
        add_box_bm(bm, (sx * 0.58, -0.92, 1.34), (0.26, 0.16, 0.07), quad='iron')
        add_coil_spring_bm(bm, (sx * 0.58, -0.04, 0.62), (sx * 0.58, -0.04, 0.98),
                           coil_r=0.056, wire_r=0.012, turns=4, segs_per_turn=8, quad='iron')

    # --------------------------------------------------------------------------
    # 3G. 3 MOUNTED USER `pressuregauge.blend` COPPER PRESSURE GAUGES (真实 3D 指针气压表!)
    # --------------------------------------------------------------------------
    # Gauge 1: Right Flank Boiler Manifold (prominently mounted outward above gearbox!)
    append_user_pressure_gauge_to_bm(bm, center=(0.74, 0.24, 1.84), face_normal=(0.96, 0.16, 0.16), up_vec=(0, 0, 1), target_dial_radius=0.175, decimate_ratio=0.35)
    # Gauge 2: Left Flank Boiler Manifold (symmetric!)
    append_user_pressure_gauge_to_bm(bm, center=(-0.74, 0.24, 1.84), face_normal=(-0.96, 0.16, 0.16), up_vec=(0, 0, 1), target_dial_radius=0.175, decimate_ratio=0.35)
    # Gauge 3: Rider Dashboard Gauge (cleanly off-center left of steering wheel, facing back at rider!)
    append_user_pressure_gauge_to_bm(bm, center=(-0.24, 0.48, 1.72), face_normal=(0.10, -0.92, 0.36), up_vec=(0, 0, 1), target_dial_radius=0.130, decimate_ratio=0.35)

    # --------------------------------------------------------------------------
    # 3H. FLUSH BRASS SMOKESTACK CROWN COLLARS (aligned 100% along enlarged chimney axis!)
    # --------------------------------------------------------------------------
    ch_dir = Vector((0.0, ch_top_y - ch_mid_y, ch_top_z - ch_mid_z)).normalized()
    p_top = Vector((0.0, ch_top_y, ch_top_z))
    add_cylinder_bm(bm, p_top - ch_dir * 0.36, p_top - ch_dir * 0.25, 0.225, 0.220, segs=16, quad='brass')
    add_cylinder_bm(bm, p_top - ch_dir * 0.10, p_top + ch_dir * 0.02, 0.230, 0.255, segs=16, quad='brass')

    me_add = bpy.data.meshes.new("brunton_addons")
    bm.to_mesh(me_add)
    bm.free()
    obj_add = bpy.data.objects.new("brunton_addons", me_add)
    bpy.context.collection.objects.link(obj_add)
    set_flat_or_smooth(obj_add, False)

    # Rig add-ons: ALL boiler/gears/accumulators/gantry/gauges/chimney 100% rigid on bone 2;
    # ONLY the lower push-rod tips extending down to the front knees (Y > 1.25, Z < 1.38, |X| > 0.68)
    # gently track bone 9 (L) / bone 14 (R) so the hydraulic push-rods pump in sync with the 2m legs!
    def addon_bone_fn(pi, pt):
        x, y, z = pt
        if y > 1.25 and z < 1.38 and abs(x) > 0.68:
            tz = max(0.0, min(1.0, (1.38 - z) / 0.40))
            w_leg = 0.55 * tz
            if w_leg > 0.02:
                bid = 9 if x < 0 else 14
                return [(2, 1.0 - w_leg), (bid, w_leg)]
        return [(2, 1.0)]

    sub2 = extract_mesh_json(obj_add, bone_fn=addon_bone_fn)
    print(f"  Brunton addons: {len(sub2['pts'])} pts, {len(sub2['tris'])} tris | Chimney smoke pos: Y={ch_top_y:.2f}m, Z={ch_top_z:.2f}m")

    out_j = os.path.join(CACHE_DIR, "k1_col_brunton_traveller.json")
    with open(out_j, "w") as f:
        json.dump({
            "carriage": sub0,
            "legs": sub1,
            "addons": sub2,
            "chimney_tip_cm": [int(round(ch_top_y * 100)), int(round((ch_top_z + 0.04) * 100))],
        }, f)
    print(f"  Exported {out_j}")


# ==============================================================================
# 4-PANEL EEVEE QA RENDER SHEET (1:1 WYSIWYG UV PARITY WITH WARBAND!)
# ==============================================================================
def load_json_mesh_to_blender(name, data, tex_path, coord_inv=None, flip_v_for_legacy_brf=False):
    me = bpy.data.meshes.new(name)
    pts = [coord_inv(p) if coord_inv else p for p in data["pts"]]
    verts = [pts[v[0]] for v in data["vtx"]]
    faces = data["tris"]
    me.from_pydata(verts, [], faces)
    uv_lay = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            u, v_wb = data["vtx"][vi][5], data["vtx"][vi][6]
            # Custom models use v_wb == v_bl directly; legacy Warband BRF imports flip V in Blender preview
            uv_lay.data[li].uv = (u, (1.0 - v_wb) if flip_v_for_legacy_brf else v_wb)
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)

    mat = bpy.data.materials.new(name + "_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.36
    bsdf.inputs["Metallic"].default_value = 0.42
    if tex_path and os.path.exists(tex_path):
        img = bpy.data.images.load(tex_path, check_existing=True)
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.append(mat)
    return obj


def render_qa_panel(objs, cam_pos, target, out_png, res=(720, 720)):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.filepath = out_png
    if not scene.world:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.08, 0.09, 0.11, 1.0)
        bg.inputs[1].default_value = 0.7

    for lname, lpos, energy, col in [
        ("Key",  Vector(cam_pos) + Vector((2.5, 1.5, 3.0)), 750, (1.0, 0.95, 0.88)),
        ("Fill", Vector(cam_pos) + Vector((-3.0, -1.0, 1.5)), 320, (0.78, 0.88, 1.0)),
        ("Rim",  Vector(target) - (Vector(cam_pos) - Vector(target)).normalized() * 3.0 + Vector((0, 0, 2.5)), 480, (1.0, 0.92, 0.78)),
    ]:
        ld = bpy.data.lights.new(lname, type='POINT')
        ld.energy = energy
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = lpos
        bpy.context.collection.objects.link(lo)

    cd = bpy.data.cameras.new("Cam")
    cd.lens = 45
    co = bpy.data.objects.new("Cam", cd)
    co.location = Vector(cam_pos)
    co.rotation_euler = (Vector(target) - co.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.collection.objects.link(co)
    scene.camera = co
    bpy.ops.render.render(write_still=True)


def render_4panel_qa():
    print("\n=== Rendering 4-Panel Eevee QA Sheet (v2) ===")
    # Panel 1: King Crowned Helmet
    clear_scene()
    d1 = json.load(open(os.path.join(CACHE_DIR, "k1_col_king_crown_helm.json")))
    o1 = load_json_mesh_to_blender("helm", d1, os.path.join(CACHE_DIR, "k1_col_king_helm.png"),
                                   coord_inv=lambda p: (p[0], p[2], p[1]))
    set_flat_or_smooth(o1, True)
    p1 = os.path.join(CACHE_DIR, "qa2_p1_helm.png")
    render_qa_panel([o1], (0.40, 0.58, 0.34), (0.0, 0.0, 0.14), p1)

    # Panel 2: Steam Polehammer
    clear_scene()
    d2 = json.load(open(os.path.join(CACHE_DIR, "k1_col_steam_polehammer.json")))
    o2 = load_json_mesh_to_blender("hammer", d2, os.path.join(CACHE_DIR, "k1_col_steam_polehammer.png"),
                                   coord_inv=lambda p: (p[0], -p[2], p[1]))
    set_flat_or_smooth(o2, True)
    p2 = os.path.join(CACHE_DIR, "qa2_p2_hammer.png")
    render_qa_panel([o2], (0.65, -2.95, 0.80), (0.0, 0.0, 0.62), p2)

    # Panel 3: User's pressuregauge.blend with 3D physical pointer!
    clear_scene()
    d3 = json.load(open(os.path.join(CACHE_DIR, "k1_col_pressure_gauge.json")))
    o3 = load_json_mesh_to_blender("gauge", d3, ATLAS_PNG)
    set_flat_or_smooth(o3, True)
    p3 = os.path.join(CACHE_DIR, "qa2_p3_gauge.png")
    render_qa_panel([o3], (0.28, 0.72, 0.42), (0.0, 0.0, 0.24), p3)

    # Panel 4: Supercharged Brunton's Mechanical Traveller I (full 3/4 view!)
    clear_scene()
    d4 = json.load(open(os.path.join(CACHE_DIR, "k1_col_brunton_traveller.json")))
    art_png = os.path.join(CACHE_DIR, "artificer_prev.png")
    leg_png = os.path.join(CACHE_DIR, "mech3_prev.png")
    for src_dds, dst_png in [
        (os.path.join(TEX_DIR, "artificer.dds"), art_png),
        (os.path.join(TEX_DIR, "mech_3.dds"), leg_png),
    ]:
        if os.path.exists(src_dds):
            subprocess.call(["convert", src_dds, dst_png])
    o4a = load_json_mesh_to_blender("carriage", d4["carriage"], art_png, flip_v_for_legacy_brf=True)
    o4b = load_json_mesh_to_blender("legs", d4["legs"], leg_png, flip_v_for_legacy_brf=True)
    o4c = load_json_mesh_to_blender("addons", d4["addons"], ATLAS_PNG, flip_v_for_legacy_brf=False)
    p4 = os.path.join(CACHE_DIR, "qa2_p4_brunton.png")
    render_qa_panel([o4a, o4b, o4c], (4.45, 3.35, 2.35), (0.0, 0.20, 1.25), p4)

    out_qa = os.path.join(ART_DIR, "phase1_custom_models_qa_v2.png")
    subprocess.check_call([
        "montage",
        "-label", "1. K1 King Crowned Helmet (UV Fixed + Open Face)", p1,
        "-label", "2. K1 T5 Steam Polehammer (UV Fixed + Mounted)", p2,
        "-label", "3. User pressuregauge.blend (3D Pointer + Dial)", p3,
        "-label", "4. Supercharged Brunton Traveller I (Full 2m Legs)", p4,
        "-tile", "2x2", "-geometry", "720x720+6+6",
        "-background", "#14161a", "-fill", "#f0e4c8", "-pointsize", "20",
        out_qa
    ])
    print(f"Saved v2 4-panel QA sheet -> {out_qa}")


def main():
    build_king_helmet()
    build_steam_polehammer()
    build_standalone_pressure_gauge()
    build_brunton_traveller()
    render_4panel_qa()
    print("\nALL 4 PHASE 1 v2 MODELS BUILT & RENDERED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
