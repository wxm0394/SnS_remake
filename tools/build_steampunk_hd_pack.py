from pathlib import Path
#!/usr/bin/env python3
"""
Unified Blender 5.0.1 -> Mount & Blade: Warband (1.174) HD Steampunk Asset Pipeline
Processes 9 Steampunk .blend assets into:
  - Resource/steampunk_hd_pack_mat.brf
  - Resource/steampunk_hd_pack_geo.brf
  - Textures/sp_hd_*.dds (DXT1 with full mipmaps, Diffuse + Specular + Normal)

Assets built:
  1. sp_hd_gunlance_flamer    (GunLance Flamme -> Warband Musket flamethrower)
  2. sp_hd_saw_shotgun_musket / sp_hd_saw_shotgun_pistol (SawShotgun -> K2 Trench Shotgun & Sawnoff Pistol-Shotgun)
  3. sp_hd_arcane_pistol      (arcane_pistol -> K5 Collegium / Officer Ornate Pistol)
  4. sp_hd_gear_16            (gear_16 4K PBR -> Industrial Scene Prop + unit gear JSON for K1/K2 mech horses)
  5. sp_hd_gothic_clock_wall  (colock -> Giant Gothic Clockwork Wall Prop)
  6. sp_hd_doc_plague_stand   (DOCRender -> Apothecary Plague Mask & Hat on Wooden Stand Prop)
  7. sp_hd_doc_plague_hat     (DOCRender -> Full-Coverage Riveted Leather Hood + Beak Mask + Hat static helmet)
  8. sp_hd_zodiac_watch_item / sp_hd_zodiac_watch_prop (saat2 132 PBR textures -> Clockwork Parts trade good & prop)
  9. sp_hd_airship02          (Blender 5.0 airship02 -> 24m Steampunk Dirigible Scene Prop)
 10. sp_hd_vintage_satchel    (Blender 5.0 VintageLeatherSatchel -> Distressed Victorian Expedition Satchel Prop)
"""
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import numpy as np
from scipy.ndimage import distance_transform_edt
from PIL import Image, ImageChops, ImageEnhance, ImageOps

MOD_DIR = str(Path(__file__).resolve().parent.parent)
RES_DIR = os.path.join(MOD_DIR, "Resource")
TEX_DIR = os.path.join(MOD_DIR, "Textures")
WORK_DIR = "/tmp/steampunk_hd_build"
BLENDER5 = "${HOME}/blender-5.0.1-linux-x64/blender"

os.makedirs(WORK_DIR, exist_ok=True)


def pack_str(s):
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def png_to_dds(src_png, dst_dds, size=1024, dxt="dxt1"):
    im = Image.open(src_png)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    if dxt == "dxt1" and im.mode != "RGB":
        im = im.convert("RGB")
    if im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    tmp_p = src_png + ".sized.png"
    im.save(tmp_p)
    # Full mipmap chain all the way down to 1x1 (1024 -> 10 extra levels = 11 total; 2048 -> 11 extra = 12 total)
    mip_levels = int(round(math.log2(size)))
    subprocess.run(
        ["convert", tmp_p, "-define", f"dds:compression={dxt}", "-define", f"dds:mipmaps={mip_levels}", dst_dds],
        check=True,
    )
    os.remove(tmp_p)


def voronoi_dilate_image(src_png, alpha_ref_png=None):
    """
    Fill 100% of transparent/unbaked void pixels with exact nearest-neighbor valid UV island color
    using Euclidean Voronoi dilation (distance_transform_edt).
    Guarantees 0.00% black void pixels -> physically eliminates dark/burnt mipmap bleed in Warband!
    """
    im = Image.open(src_png)
    if im.mode != "RGBA":
        im = im.convert("RGBA")
    arr = np.asarray(im, dtype=np.uint8)
    if alpha_ref_png and os.path.exists(alpha_ref_png):
        ref = np.asarray(Image.open(alpha_ref_png).convert("RGBA"), dtype=np.uint8)
        if ref.shape[:2] != arr.shape[:2]:
            ref = np.asarray(Image.open(alpha_ref_png).convert("RGBA").resize((arr.shape[1], arr.shape[0]), Image.Resampling.NEAREST), dtype=np.uint8)
        valid = ref[:, :, 3] >= 128
    else:
        valid = arr[:, :, 3] >= 128
    if not np.any(valid):
        return im.convert("RGB")
    if not np.all(valid):
        # Exact Euclidean Voronoi nearest-valid pixel lookup
        _, idx = distance_transform_edt(~valid, return_distances=True, return_indices=True)
        rgb = arr[idx[0], idx[1], :3]
    else:
        rgb = arr[:, :, :3]
    return Image.fromarray(rgb, mode="RGB")


def compose_ao_into_diffuse(diff_png, ao_png, out_png, ao_strength=0.28, bright=1.18, contrast=1.08, gamma=0.88):
    # 1. Exact Voronoi dilation BEFORE AO multiply so void edges never bleed black into valid islands!
    d = voronoi_dilate_image(diff_png)
    if ao_png and os.path.exists(ao_png):
        ao_rgb = voronoi_dilate_image(ao_png, alpha_ref_png=diff_png)
        ao = ao_rgb.convert("L").resize(d.size, Image.Resampling.LANCZOS)
        # Blend AO gently with white: final_ao = 1 - ao_strength * (1 - ao)
        ao_lut = [int(255 * (1.0 - ao_strength * (1.0 - i / 255.0))) for i in range(256)]
        ao_soft = ao.point(ao_lut).convert("RGB")
        d = ImageChops.multiply(d, ao_soft)
    # 2. Gentle shadow-lifting gamma for Warband DX9/OpenGL (which lacks PBR IBL env lighting)
    if gamma != 1.0:
        g_lut = [int(min(255, max(0, round(((i / 255.0) ** gamma) * 255.0)))) for i in range(256)]
        d = d.point(g_lut * 3)
    if bright != 1.0:
        d = ImageEnhance.Brightness(d).enhance(bright)
    if contrast != 1.0:
        d = ImageEnhance.Contrast(d).enhance(contrast)
    d.save(out_png)


def roughness_to_spec(rough_png, diff_png, out_png, metal_png=None, spec_gain=1.0, alpha_ref_png=None):
    d = Image.open(diff_png).convert("RGB")
    if rough_png and os.path.exists(rough_png):
        r_rgb = voronoi_dilate_image(rough_png, alpha_ref_png=alpha_ref_png)
        r = r_rgb.convert("L").resize(d.size, Image.Resampling.LANCZOS)
        inv = ImageOps.invert(r)
        # Keep specular clean & balanced (never pitch-black or blown out)
        lut = [int(min(220, max(36, (i ** 1.10) / (255 ** 0.10) * 0.82 * spec_gain))) for i in range(256)]
        s_gray = inv.point(lut)
    else:
        s_gray = ImageEnhance.Contrast(d.convert("L")).enhance(1.15)
    if metal_png and os.path.exists(metal_png):
        m = Image.open(metal_png).convert("L").resize(d.size, Image.Resampling.LANCZOS)
        s_rgb = Image.composite(
            ImageChops.multiply(d, s_gray.convert("RGB")),
            s_gray.point(lambda x: int(x * 0.55)).convert("RGB"),
            m,
        )
    else:
        s_rgb = ImageChops.multiply(
            ImageEnhance.Brightness(d).enhance(1.22),
            s_gray.convert("RGB"),
        )
    s_rgb.save(out_png)


BLENDER_EXPORT_SCRIPT = r'''
import bpy
import bmesh
import json
import math
import os
import sys
from mathutils import Vector, Matrix

WORK_DIR = "/tmp/steampunk_hd_build"
os.makedirs(WORK_DIR, exist_ok=True)


def setup_cycles_bake(samples=4):
    scene = bpy.context.scene
    try:
        bpy.ops.preferences.addon_enable(module="cycles")
    except Exception:
        pass
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.render.bake.margin = 2
    try:
        scene.render.bake.margin_type = 'EXTEND'
    except Exception:
        pass
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.5, noise_scale=18.0, noise_var=0.14, color2=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    c2 = color2 if color2 else (
        max(0.0, base_color[0] * (1.0 - noise_var)),
        max(0.0, base_color[1] * (1.0 - noise_var)),
        max(0.0, base_color[2] * (1.0 - noise_var)),
        1.0,
    )
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = base_color
    mix.inputs["B"].default_value = c2
    nt.links.new(noise.outputs["Fac"], mix.inputs["Factor"])

    # Do NOT double-bake AO inside Base Color; single clean Cycles AO pass handles crevice shading!
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness variation
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = max(0.08, roughness - 0.14)
    mr.inputs["To Max"].default_value = min(0.95, roughness + 0.14)
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def relink_local_images(base_dir):
    for img in bpy.data.images:
        if img.packed_file is None and img.filepath:
            abs_p = bpy.path.abspath(img.filepath)
            if not os.path.exists(abs_p):
                fname = os.path.basename(img.filepath.replace("\\", "/"))
                for root, _, fnames in os.walk(base_dir):
                    if fname in fnames:
                        img.filepath = os.path.join(root, fname)
                        try:
                            img.reload()
                        except Exception:
                            pass
                        break


def has_valid_artist_uv(me):
    if not me.uv_layers or not me.uv_layers[0].data or len(me.polygons) == 0:
        return False
    uvd = me.uv_layers[0].data
    us = [d.uv.x for d in uvd]
    vs = [d.uv.y for d in uvd]
    if (max(us) - min(us)) < 0.015 or (max(vs) - min(vs)) < 0.015:
        return False
    # Check fraction of non-degenerate UV polygons
    good = 0
    n_poly = len(me.polygons)
    step = max(1, n_poly // 200)
    sampled = [me.polygons[i] for i in range(0, n_poly, step)]
    for p in sampled:
        if len(p.loop_indices) < 3:
            continue
        u0 = uvd[p.loop_indices[0]].uv
        u1 = uvd[p.loop_indices[1]].uv
        u2 = uvd[p.loop_indices[2]].uv
        area = abs((u1.x - u0.x) * (u2.y - u0.y) - (u2.x - u0.x) * (u1.y - u0.y))
        if area > 1e-8:
            good += 1
    return (good / max(1, len(sampled))) >= 0.75


def pin_node_tree_uv(nt, uv_name="UVMap", visited=None):
    """Force EVERY TexCoord.UV, UVMap node, and unlinked TEX_IMAGE (including inside Node Groups) to sample UVMap, NEVER BakeUV!"""
    if visited is None:
        visited = set()
    if nt is None or id(nt) in visited:
        return
    visited.add(id(nt))
    orig_uv = None
    def get_uv_node():
        nonlocal orig_uv
        if orig_uv is None:
            orig_uv = nt.nodes.new("ShaderNodeUVMap")
            orig_uv.uv_map = uv_name
        return orig_uv

    for n in list(nt.nodes):
        if n.type == 'GROUP' and n.node_tree:
            pin_node_tree_uv(n.node_tree, uv_name, visited)
        elif n.type == 'UVMAP':
            if n.uv_map != "BakeUV":
                n.uv_map = uv_name
        elif n.type == 'TEX_COORD':
            uv_out = n.outputs.get("UV")
            if uv_out and uv_out.is_linked:
                uv_node = get_uv_node()
                for lk in list(uv_out.links):
                    to_sock = lk.to_socket
                    nt.links.remove(lk)
                    nt.links.new(uv_node.outputs["UV"], to_sock)
        elif n.type == 'TEX_IMAGE':
            if not n.inputs["Vector"].is_linked:
                nt.links.new(get_uv_node().outputs["UV"], n.inputs["Vector"])


def join_and_bake(objs, name, target_tris, tex_size=1024, keep_uv=False, bake_textures=True, ao_samples=12, preserve_artist_uv=True):
    bpy.ops.object.select_all(action='DESELECT')
    dg = bpy.context.evaluated_depsgraph_get()
    clean_objs = []
    for o in objs:
        if o.type != 'MESH':
            continue
        oe = o.evaluated_get(dg)
        me_eval = bpy.data.meshes.new_from_object(oe)
        no = bpy.data.objects.new(o.name + "_baked", me_eval)
        no.matrix_world = o.matrix_world.copy()
        bpy.context.scene.collection.objects.link(no)
        # Keep active render UV layer (or first non-internal UV layer) renamed to UVMap
        real_names = [ul.name for ul in no.data.uv_layers if not ul.name.startswith(".")]
        if len(real_names) == 0:
            no.data.uv_layers.new(name="UVMap")
        else:
            keep_name = real_names[0]
            for nm_u in real_names:
                if no.data.uv_layers[nm_u].active_render:
                    keep_name = nm_u
                    break
            for nm_u in real_names:
                if nm_u != keep_name:
                    try:
                        no.data.uv_layers.remove(no.data.uv_layers[nm_u])
                    except RuntimeError:
                        pass
            ul_kept = no.data.uv_layers[keep_name]
            ul_kept.name = "UVMap"
            ul_kept.active = True
            ul_kept.active_render = True
        clean_objs.append(no)

    for o in list(bpy.data.objects):
        if o not in clean_objs:
            bpy.data.objects.remove(o, do_unlink=True)

    # Apply transforms per-object first and unwrap ONLY sub-objects with missing/degenerate UVs!
    if not keep_uv and preserve_artist_uv:
        for no in clean_objs:
            bpy.ops.object.select_all(action='DESELECT')
            no.select_set(True)
            bpy.context.view_layer.objects.active = no
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            if not has_valid_artist_uv(no.data):
                bpy.ops.object.mode_set(mode='EDIT')
                bpy.ops.mesh.select_all(action='SELECT')
                bpy.ops.uv.smart_project(angle_limit=math.radians(80.0), island_margin=0.003, scale_to_bounds=False, correct_aspect=True)
                bpy.ops.object.mode_set(mode='OBJECT')

    bpy.ops.object.select_all(action='DESELECT')
    for o in clean_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = clean_objs[0]
    if len(clean_objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Triangulate & check current tri count
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    cur_tris = len(bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    # Decimate smoothly if above target_tris (Collapse Decimate preserves existing UV islands & seams!)
    if cur_tris > target_tris * 1.15:
        ratio = max(0.001, min(1.0, float(target_tris) / float(cur_tris)))
        mod = obj.modifiers.new("Decimate", 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)

    # Re-triangulate & fix normals after decimate
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    final_tris = len(bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    if not keep_uv:
        uv_orig = obj.data.uv_layers["UVMap"]
        uv_bake = obj.data.uv_layers.new(name="BakeUV")
        if preserve_artist_uv:
            # Copy EVERY original artist-crafted UV island directly into BakeUV -> ZERO shredding, ZERO stretching!
            for li in range(len(obj.data.loops)):
                uv_bake.data[li].uv = uv_orig.data[li].uv
            uv_orig.active_render = True
            uv_bake.active = True
            obj.data.uv_layers.active = uv_bake
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.context.scene.tool_settings.use_uv_select_sync = True
            bpy.ops.uv.select_all(action='SELECT')
            bpy.ops.uv.average_islands_scale()
            bpy.ops.uv.pack_islands(margin=0.005, rotate=True, scale=True)
            bpy.ops.object.mode_set(mode='OBJECT')
        else:
            # Clean conformal low-fragmentation unwrap (NEVER scale_to_bounds=True!)
            uv_orig.active_render = True
            uv_bake.active = True
            obj.data.uv_layers.active = uv_bake
            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.context.scene.tool_settings.use_uv_select_sync = True
            bpy.ops.uv.smart_project(angle_limit=math.radians(82.0), island_margin=0.004, scale_to_bounds=False, correct_aspect=True)
            bpy.ops.uv.select_all(action='SELECT')
            bpy.ops.uv.average_islands_scale()
            bpy.ops.uv.pack_islands(margin=0.005, rotate=True, scale=True)
            bpy.ops.object.mode_set(mode='OBJECT')

    diff_path = os.path.join(WORK_DIR, f"{name}_diff.png")
    rough_path = os.path.join(WORK_DIR, f"{name}_rough.png")
    ao_path = os.path.join(WORK_DIR, f"{name}_ao.png")

    if bake_textures:
        setup_cycles_bake(samples=4)
        # Allocate RGBA images cleared to transparent (0,0,0,0) so Voronoi dilation has an exact pixel mask!
        img_diff = bpy.data.images.new(f"{name}_diff", width=tex_size, height=tex_size, alpha=True)
        img_rough = bpy.data.images.new(f"{name}_rough", width=tex_size, height=tex_size, alpha=True)
        img_ao = bpy.data.images.new(f"{name}_ao", width=tex_size, height=tex_size, alpha=True)
        for im_t in (img_diff, img_rough, img_ao):
            im_t.generated_color = (0.0, 0.0, 0.0, 0.0)
            im_t.alpha_mode = 'STRAIGHT'

        fallback_mat = None
        for idx_m, mat in enumerate(obj.data.materials):
            if mat is None:
                if fallback_mat is None:
                    fallback_mat = make_pbr_mat(f"{name}_fallback_iron", (0.28, 0.28, 0.30, 1.0), metallic=0.8, roughness=0.4)
                obj.data.materials[idx_m] = fallback_mat

        # Pin EVERY material's textures/TexCoord.UV/UVMap nodes to sample original "UVMap" (NOT BakeUV!)
        for mat in obj.data.materials:
            if not mat:
                continue
            mat.use_nodes = True
            nt = mat.node_tree
            if not keep_uv and len(obj.data.uv_layers) > 1:
                pin_node_tree_uv(nt, "UVMap")

        # Temporarily set Metallic=0 for Diffuse Color bake (in Cycles Metallic=1 bakes black!)
        saved_metallic = []
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            for n in nt.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    m_inp = n.inputs["Metallic"]
                    links = list(m_inp.links)
                    saved_metallic.append((nt, m_inp, m_inp.default_value, [(l.from_socket, l.to_socket) for l in links]))
                    for l in links:
                        nt.links.remove(l)
                    m_inp.default_value = 0.0

        # Ensure BakeUV is active (bake target) and UVMap is active_render (default shader read)!
        if not keep_uv and len(obj.data.uv_layers) > 1:
            obj.data.uv_layers["UVMap"].active_render = True
            obj.data.uv_layers["BakeUV"].active = True
            obj.data.uv_layers.active = obj.data.uv_layers["BakeUV"]

        # Add target bake image node to every material
        bake_nodes = []
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            nt = mat.node_tree
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img_diff
            for n in nt.nodes:
                n.select = False
            tn.select = True
            nt.nodes.active = tn
            bake_nodes.append((nt, tn))

        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        def save_rgba_png(im, out_p):
            im.filepath_raw = out_p
            im.file_format = 'PNG'
            bpy.context.scene.render.image_settings.file_format = 'PNG'
            bpy.context.scene.render.image_settings.color_mode = 'RGBA'
            im.save_render(out_p) if False else im.save()

        # 1. Bake DIFFUSE Color
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
        save_rgba_png(img_diff, diff_path)

        # 2. Bake ROUGHNESS
        for nt, tn in bake_nodes:
            tn.image = img_rough
        bpy.ops.object.bake(type='ROUGHNESS')
        save_rgba_png(img_rough, rough_path)

        # 3. Bake AO
        bpy.context.scene.cycles.samples = ao_samples
        for nt, tn in bake_nodes:
            tn.image = img_ao
        bpy.ops.object.bake(type='AO')
        save_rgba_png(img_ao, ao_path)

        # Remove old UVMap so BakeUV becomes active UV layer 0
        if not keep_uv and len(obj.data.uv_layers) > 1:
            obj.data.uv_layers.remove(obj.data.uv_layers["UVMap"])
            obj.data.uv_layers[0].active = True
            obj.data.uv_layers[0].active_render = True

    print(f"  [BAKED] {name}: raw_tris={cur_tris:,} -> final_tris={final_tris:,} tex={tex_size} preserve_uv={preserve_artist_uv}", flush=True)
    return obj


def export_obj_to_wb_json(obj, out_json, transform_fn):
    """
    Export Blender mesh object to Warband JSON using arbitrary transform_fn(v_bl) -> (wx, wy, wz).
    Automatically guarantees outward-facing triangle winding matching transformed normals!
    """
    me = obj.data
    uv_layer = me.uv_layers.active.data if me.uv_layers.active else None

    # Compute world positions & transformed positions
    bl_pos = [v.co.copy() for v in me.vertices]
    wb_pos = [transform_fn(p) for p in bl_pos]

    # Compute face-weighted vertex/loop normals via loop normals (Blender 5.0 uses corner_normals)
    corner_normals = me.corner_normals

    # Estimate linear part of transform_fn using finite differences for normal transformation
    o0 = Vector(transform_fn(Vector((0.0, 0.0, 0.0))))
    ex = Vector(transform_fn(Vector((1.0, 0.0, 0.0)))) - o0
    ey = Vector(transform_fn(Vector((0.0, 1.0, 0.0)))) - o0
    ez = Vector(transform_fn(Vector((0.0, 0.0, 1.0)))) - o0
    M = Matrix((
        (ex.x, ey.x, ez.x),
        (ex.y, ey.y, ez.y),
        (ex.z, ey.z, ez.z),
    ))
    M_inv_t = M.inverted().transposed()
    det_sign = 1.0 if M.determinant() >= 0 else -1.0

    verts = []
    vert_map = {}
    tris = []
    for poly in me.polygons:
        l_idx = list(poly.loop_indices)
        if len(l_idx) != 3:
            continue
        # Reverse winding if det < 0 so triangle cross-product matches outward normal in Warband space
        if det_sign < 0:
            l_idx = [l_idx[0], l_idx[2], l_idx[1]]
        tri = []
        for li in l_idx:
            lp = me.loops[li]
            pi = lp.vertex_index
            n_bl = corner_normals[li].vector
            n_wb = M_inv_t @ n_bl
            if n_wb.length < 1e-5:
                n_wb = Vector((0.0, 0.0, 1.0))
            else:
                n_wb.normalize()
            if uv_layer:
                u = uv_layer[li].uv.x
                v = 1.0 - uv_layer[li].uv.y  # Blender V=0 bottom -> Warband DDS V=0 top
            else:
                u, v = 0.0, 0.0
            key = (pi, round(n_wb.x, 3), round(n_wb.y, 3), round(n_wb.z, 3), round(u, 4), round(v, 4))
            vi = vert_map.get(key)
            if vi is None:
                vi = len(verts)
                vert_map[key] = vi
                verts.append([pi, float(n_wb.x), float(n_wb.y), float(n_wb.z), float(u), float(v)])
            tri.append(vi)
        # Double-check winding against average normal
        p0 = Vector(wb_pos[verts[tri[0]][0]])
        p1 = Vector(wb_pos[verts[tri[1]][0]])
        p2 = Vector(wb_pos[verts[tri[2]][0]])
        fn = (p1 - p0).cross(p2 - p0)
        avg_n = Vector(verts[tri[0]][1:4]) + Vector(verts[tri[1]][1:4]) + Vector(verts[tri[2]][1:4])
        if fn.dot(avg_n) < 0:
            tri = [tri[0], tri[2], tri[1]]
        tris.append(tri)

    with open(out_json, "w") as f:
        json.dump({"positions": wb_pos, "verts": verts, "tris": tris}, f)
    xs = [p[0] for p in wb_pos]; ys = [p[1] for p in wb_pos]; zs = [p[2] for p in wb_pos]
    print(f"  [EXPORTED] {os.path.basename(out_json)}: pos={len(wb_pos)} verts={len(verts)} tris={len(tris)} "
          f"X=[{min(xs):+.2f},{max(xs):+.2f}] Y=[{min(ys):+.2f},{max(ys):+.2f}] Z=[{min(zs):+.2f},{max(zs):+.2f}]", flush=True)


# =============================================================================
# 1. GunLance Flamme -> sp_hd_gunlance_flamer (Warband Musket: muzzle=+Y, up=-X)
# =============================================================================
print("=== 1. Building sp_hd_gunlance_flamer ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="/tmp/steampunk_audit/gunlance/GunLance Flamme BLEND.blend")
# Remove huge outer studio cube (>15m)
meshes = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    diag = (Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) -
            Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))).length
    if diag < 15.0:
        meshes.append(o)
obj = join_and_bake(meshes, "sp_hd_gunlance_flamer", target_tris=4200, tex_size=1024)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
y_min, y_max = min(p.y for p in pts), max(p.y for p in pts)  # -Y is muzzle, +Y is rear handle
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)  # +Z is UP
sc = 0.86 / (y_max - y_min)  # 0.86m realistic flamethrower length
y_grip = y_min + (y_max - y_min) * 0.74
z_grip = z_min + (z_max - z_min) * 0.65
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_gunlance_flamer.json"),
    lambda p: [-(p.z - z_grip) * sc, -(p.y - y_grip) * sc, (p.x - cx) * sc],
)


# =============================================================================
# 2. SawShotgun -> sp_hd_saw_shotgun_musket & sp_hd_saw_shotgun_pistol
# =============================================================================
print("=== 2. Building sp_hd_saw_shotgun ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="/tmp/steampunk_audit/models/Models/SawShotgun.blend")
relink_local_images("/tmp/steampunk_audit/models/Models")
mat_gunsteel = make_pbr_mat("saw_steel", (0.28, 0.29, 0.31, 1.0), metallic=0.82, roughness=0.42, noise_scale=24.0, noise_var=0.22)
mat_walnut   = make_pbr_mat("saw_wood",  (0.32, 0.17, 0.08, 1.0), metallic=0.0,  roughness=0.58, noise_scale=16.0, noise_var=0.26)
mat_blade    = make_pbr_mat("saw_blade", (0.56, 0.58, 0.61, 1.0), metallic=0.92, roughness=0.28, noise_scale=30.0, noise_var=0.18)
mat_brass    = make_pbr_mat("saw_brass", (0.64, 0.46, 0.19, 1.0), metallic=0.88, roughness=0.34, noise_scale=20.0, noise_var=0.20)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    nm = o.name.lower()
    # Keep real Piece2_Base_Color.png on meshes using Piece2 material; replace missing Piece1 material
    has_valid_img = False
    for m in o.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image and n.image.filepath and os.path.exists(bpy.path.abspath(n.image.filepath)):
                    if "piece2_base_color" in n.image.filepath.lower():
                        has_valid_img = True
    if has_valid_img:
        # Clean broken normal/metallic nodes on Piece2 mat so Piece2_Base_Color bakes cleanly
        for m in o.data.materials:
            if m and m.use_nodes:
                nt = m.node_tree
                for n in list(nt.nodes):
                    if n.type == 'TEX_IMAGE' and (not n.image or not os.path.exists(bpy.path.abspath(n.image.filepath))):
                        nt.nodes.remove(n)
    else:
        o.data.materials.clear()
        if "testere" in nm:
            o.data.materials.append(mat_blade)
        elif "alt_low" in nm or "dip_low" in nm:
            o.data.materials.append(mat_walnut)
        elif "screw" in nm or "cb_low" in nm:
            o.data.materials.append(mat_brass)
        else:
            o.data.materials.append(mat_gunsteel)

obj = join_and_bake(meshes, "sp_hd_saw_shotgun", target_tris=4200, tex_size=1024)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
y_min, y_max = min(p.y for p in pts), max(p.y for p in pts)  # +Y is muzzle
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)  # +Z is UP
y_grip = y_min + (y_max - y_min) * 0.34
z_grip = z_min + (z_max - z_min) * 0.56
sc_m = 0.76 / (y_max - y_min)
# Musket: muzzle=+Y, up=-X, side=Z
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_saw_shotgun_musket.json"),
    lambda p: [-(p.z - z_grip) * sc_m, (p.y - y_grip) * sc_m, (p.x - cx) * sc_m],
)
# Pistol (sawnoff): muzzle=+X, up=+Y, side=Z
sc_p = 0.54 / (y_max - y_min)
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_saw_shotgun_pistol.json"),
    lambda p: [(p.y - y_grip) * sc_p, (p.z - z_grip) * sc_p, (p.x - cx) * sc_p],
)


# =============================================================================
# 3. arcane_pistol -> sp_hd_arcane_pistol (Warband Pistol: muzzle=+X, up=+Y)
# =============================================================================
print("=== 3. Building sp_hd_arcane_pistol ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="${GAME_ROOT:-.}/骑砍mod资源/Steampunk/arcane_pistol.blend")
mat_blued  = make_pbr_mat("arc_blued",  (0.24, 0.27, 0.31, 1.0), metallic=0.88, roughness=0.32, noise_scale=22.0, noise_var=0.20)
mat_gold   = make_pbr_mat("arc_gold",   (0.72, 0.54, 0.22, 1.0), metallic=0.92, roughness=0.26, noise_scale=26.0, noise_var=0.18)
mat_walnut = make_pbr_mat("arc_walnut", (0.30, 0.15, 0.07, 1.0), metallic=0.0,  roughness=0.52, noise_scale=18.0, noise_var=0.25)
mat_copper = make_pbr_mat("arc_copper", (0.58, 0.32, 0.18, 1.0), metallic=0.86, roughness=0.35, noise_scale=24.0, noise_var=0.18)
meshes = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.hide_viewport: continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    ys = [p.y for p in pts]
    if abs(min(ys)) > 1.5 or abs(max(ys)) > 1.5:
        continue
    nm = o.name.lower()
    o.data.materials.clear()
    if "枪管" in nm or "cylinder" in nm or "cube" in nm:
        o.data.materials.append(mat_blued)
    elif "枪身" in nm:
        o.data.materials.append(mat_walnut)
    elif "circle" in nm or "bolt" in nm:
        o.data.materials.append(mat_gold)
    else:
        o.data.materials.append(mat_gold if (hash(o.name) % 3 != 0) else mat_copper)
    meshes.append(o)

obj = join_and_bake(meshes, "sp_hd_arcane_pistol", target_tris=4000, tex_size=1024)
pts = [v.co for v in obj.data.vertices]
x_min, x_max = min(p.x for p in pts), max(p.x for p in pts)  # +X is muzzle
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)  # +Z is UP
sc = 0.38 / (x_max - x_min)  # 0.38m ornate heavy pistol
x_grip = x_min + (x_max - x_min) * 0.28
z_grip = z_min + (z_max - z_min) * 0.36
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_arcane_pistol.json"),
    lambda p: [(p.x - x_grip) * sc, (p.z - z_grip) * sc, (p.y - cy) * sc],
)


# =============================================================================
# 4. gear_16 -> sp_hd_gear_16 (Scene Prop 2.2m) & sp_hd_gear_16_unit (for K1/K2 Horses!)
# =============================================================================
print("=== 4. Building sp_hd_gear_16 (native 4K PBR UVs preserved!) ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="/tmp/steampunk_audit/gear_16/gear_16.blend")
o = bpy.data.objects["gear_16"]
# Remove subdivision surface modifier so we decimate from clean 27.9k base mesh preserving UVs!
for mod in list(o.modifiers):
    if mod.type == 'SUBSURF':
        o.modifiers.remove(mod)
obj = join_and_bake([o], "sp_hd_gear_16", target_tris=2400, tex_size=1024, keep_uv=True, bake_textures=False)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
cz = (min(p.z for p in pts) + max(p.z for p in pts)) * 0.5
z_min = min(p.z for p in pts)
diam = max(max(p.x for p in pts) - min(p.x for p in pts), max(p.z for p in pts) - min(p.z for p in pts))
sc_prop = 2.20 / diam  # 2.2m tall standing upright industrial gear prop
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_gear_16.json"),
    lambda p: [-(p.x - cx) * sc_prop, (p.y - cy) * sc_prop, (p.z - z_min) * sc_prop],
)
# Also export a centered unit-radius (R=1.0) gear lying in the YZ plane (axis along X!) for mounting on horse flanks!
# In gear_16.blend, gear lies in XZ plane (axis along Y). Map Y->X (axle), X->Y, Z->Z, radius=1.0!
sc_unit = 2.0 / diam  # diameter=2.0 -> radius=1.0!
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_gear_16_unit.json"),
    lambda p: [(p.y - cy) * sc_unit, (p.x - cx) * sc_unit, (p.z - cz) * sc_unit],
)


# =============================================================================
# 5. colock -> sp_hd_gothic_clock_wall (Giant Gothic Mechanical Clockwork Wall)
# =============================================================================
print("=== 5. Building sp_hd_gothic_clock_wall ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="${GAME_ROOT:-.}/骑砍mod资源/Steampunk/colock.blend")
mat_c_brass = make_pbr_mat("clk_brass", (0.64, 0.47, 0.20, 1.0), metallic=0.88, roughness=0.34, noise_scale=12.0, noise_var=0.22)
mat_c_iron  = make_pbr_mat("clk_iron",  (0.24, 0.25, 0.27, 1.0), metallic=0.85, roughness=0.45, noise_scale=14.0, noise_var=0.20)
mat_c_ivory = make_pbr_mat("clk_ivory", (0.82, 0.77, 0.65, 1.0), metallic=0.0,  roughness=0.58, noise_scale=10.0, noise_var=0.14)
mat_c_wood  = make_pbr_mat("clk_wood",  (0.32, 0.20, 0.11, 1.0), metallic=0.0,  roughness=0.60, noise_scale=12.0, noise_var=0.22)
meshes = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    # Skip studio room walls/floor/huge box
    if o.name.startswith("Cube") or o.name in ("Plane", "Plane.007"):
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    diag = (Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) -
            Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))).length
    if diag > 12.0:
        continue
    o.data.materials.clear()
    nm = o.name.lower()
    if "well" in nm:
        o.data.materials.append(mat_c_brass)
    elif nm == "circle" or nm == "circle.006":
        o.data.materials.append(mat_c_ivory)
    elif "plane" in nm:
        o.data.materials.append(mat_c_wood)
    else:
        o.data.materials.append(mat_c_iron)
    meshes.append(o)

obj = join_and_bake(meshes, "sp_hd_gothic_clock_wall", target_tris=7500, tex_size=1024)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)
sc = 3.80 / (z_max - z_min)  # 3.8m tall monumental Gothic clockwork wall!
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_gothic_clock_wall.json"),
    lambda p: [-(p.x - cx) * sc, (p.y - cy) * sc, (p.z - z_min) * sc],
)


# =============================================================================
# 6 & 7. DOCRender -> sp_hd_doc_plague_stand (Prop) & sp_hd_doc_plague_hat (Helmet + Full Leather Hood!)
# =============================================================================
print("=== 6 & 7. Building sp_hd_doc_plague_stand & sp_hd_doc_plague_hat ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="${GAME_ROOT:-.}/骑砍mod资源/Steampunk/DOCRender.blend")
mat_leather = make_pbr_mat("doc_leather", (0.24, 0.16, 0.10, 1.0), metallic=0.05, roughness=0.52, noise_scale=28.0, noise_var=0.22)
mat_stand   = make_pbr_mat("doc_wood",    (0.34, 0.21, 0.11, 1.0), metallic=0.0,  roughness=0.48, noise_scale=18.0, noise_var=0.22)
mat_hood    = make_pbr_mat("doc_hood",    (0.16, 0.14, 0.12, 1.0), metallic=0.0,  roughness=0.70, noise_scale=30.0, noise_var=0.18)

hat_obj = bpy.data.objects["Torus.001"]
stand_obj = bpy.data.objects["Cylinder"]
hat_obj.data.materials.clear()
hat_obj.data.materials.append(mat_leather)
stand_obj.data.materials.clear()
stand_obj.data.materials.append(mat_stand)

# First: Prop with wooden stand (sp_hd_doc_plague_stand)
# Duplicate hat & stand to keep clean copy for helmet
stand_copy_list = [hat_obj, stand_obj]
obj_stand = join_and_bake(stand_copy_list, "sp_hd_doc_plague_stand", target_tris=3800, tex_size=1024)
pts = [v.co for v in obj_stand.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)
sc_st = 0.58 / (z_max - z_min)  # 58cm tall hat-stand showcase prop, beak pointing +Y
export_obj_to_wb_json(
    obj_stand,
    os.path.join(WORK_DIR, "sp_hd_doc_plague_stand.json"),
    lambda p: [(p.x - cx) * sc_st, -(p.y - cy) * sc_st, (p.z - z_min) * sc_st],
)

# Second: Wearable static helmet (sp_hd_doc_plague_hat) = Hat/Beak ONLY + Full-Coverage Oiled Leather Balaclava Hood!
bpy.ops.wm.open_mainfile(filepath="${GAME_ROOT:-.}/骑砍mod资源/Steampunk/DOCRender.blend")
mat_leather = make_pbr_mat("doc_leather2", (0.24, 0.16, 0.10, 1.0), metallic=0.05, roughness=0.50, noise_scale=28.0, noise_var=0.22)
mat_hood    = make_pbr_mat("doc_hood2",    (0.15, 0.13, 0.11, 1.0), metallic=0.0,  roughness=0.72, noise_scale=32.0, noise_var=0.18)
hat_obj = bpy.data.objects["Torus.001"]
hat_obj.data.materials.clear()
hat_obj.data.materials.append(mat_leather)

# Compute hat crown center in world coords to place sculpted full-coverage leather hood underneath!
hpts = [hat_obj.matrix_world @ v.co for v in hat_obj.data.vertices]
hx_min, hx_max = min(p.x for p in hpts), max(p.x for p in hpts)
hy_min, hy_max = min(p.y for p in hpts), max(p.y for p in hpts)
hz_min, hz_max = min(p.z for p in hpts), max(p.z for p in hpts)
# Hat brim center is around X=(hx_min+hx_max)/2, Y~hy_max - (hx_max-hx_min)*0.5, Z~hz_max - (hz_max-hz_min)*0.48
brim_w = hx_max - hx_min  # ~1.012
head_cx = (hx_min + hx_max) * 0.5
head_cy = hy_max - brim_w * 0.48
head_cz = hz_max - (hz_max - hz_min) * 0.48

# Build snug full-coverage leather hood/balaclava mesh covering cranium, cheeks, chin & neck (ZERO exposed skin!)
bm_h = bmesh.new()
bmesh.ops.create_uvsphere(bm_h, u_segments=20, v_segments=14, radius=1.0)
for v in bm_h.verts:
    # Elongate slightly vertically + taper neck collar gently downward
    sx = brim_w * 0.255
    sy = brim_w * 0.275
    sz = brim_w * 0.340
    vx, vy, vz = v.co.x * sx, v.co.y * sy, v.co.z * sz
    if vz < -sz * 0.35:
        # Neck cowl flares slightly outward at collar base
        t = (-vz - sz * 0.35) / (sz * 0.65)
        vx *= (0.86 + 0.26 * t)
        vy *= (0.84 + 0.24 * t)
        vz -= brim_w * 0.10 * t
    v.co = Vector((head_cx + vx, head_cy + vy, head_cz - brim_w * 0.04 + vz))
me_hood = bpy.data.meshes.new("LeatherHood")
bm_h.to_mesh(me_hood)
bm_h.free()
hood_obj = bpy.data.objects.new("LeatherHood", me_hood)
hood_obj.data.materials.append(mat_hood)
bpy.context.scene.collection.objects.link(hood_obj)

obj_hat = join_and_bake([hat_obj, hood_obj], "sp_hd_doc_plague_hat", target_tris=3400, tex_size=1024)
# Scale to Warband static helmet standard (matching Necrohelm3: brim width ~0.41m, beak pointing +Y, head center at (0,0,0)!)
sc_hat = 0.41 / brim_w
export_obj_to_wb_json(
    obj_hat,
    os.path.join(WORK_DIR, "sp_hd_doc_plague_hat.json"),
    lambda p: [(p.x - head_cx) * sc_hat, -(p.y - head_cy) * sc_hat, (p.z - head_cz) * sc_hat + 0.045],
)


# =============================================================================
# 8. saat2 -> sp_hd_zodiac_watch_item & sp_hd_zodiac_watch_prop (132 authentic PBR textures -> 1 Atlas!)
# =============================================================================
print("=== 8. Building sp_hd_zodiac_watch ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="/tmp/steampunk_audit/saat/saat2.blend")
relink_local_images("/tmp/steampunk_audit/saat")
# Hide opaque outer crystal/lid (`cam` & `ust kapak`) so the intricate golden zodiac dial & gears shine clearly!
meshes = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    if o.name.strip().lower() in ("cam", "ust kapak"):
        continue
    meshes.append(o)
obj = join_and_bake(meshes, "sp_hd_zodiac_watch", target_tris=2800, tex_size=1024)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
cz = (min(p.z for p in pts) + max(p.z for p in pts)) * 0.5
z_min = min(p.z for p in pts)
span = max(max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts))
sc_wi = 0.30 / span  # inventory/shop item scale
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_zodiac_watch_item.json"),
    lambda p: [-(p.x - cx) * sc_wi, (p.y - cy) * sc_wi, (p.z - cz) * sc_wi],
)
sc_wp = 0.65 / span  # showcase prop scale (65cm astrolabe watch display)
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_zodiac_watch_prop.json"),
    lambda p: [-(p.x - cx) * sc_wp, (p.y - cy) * sc_wp, (p.z - z_min) * sc_wp],
)


# =============================================================================
# 9. airship02 (Blender 5.0!) -> sp_hd_airship02 (24m Steampunk Dirigible!)
# =============================================================================
print("=== 9. Building sp_hd_airship02 (Blender 5.0 native!) ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="/tmp/steampunk_audit/airship02/airship02.blend")
# First decimate the 8 ultra-heavy Rope_* meshes individually down to 8% before joining so hull retains full detail!
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in meshes:
    if "rope" in o.name.lower():
        mod = o.modifiers.new("DecRope", 'DECIMATE')
        mod.ratio = 0.08
obj = join_and_bake(meshes, "sp_hd_airship02", target_tris=11500, tex_size=2048, ao_samples=8)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)
span = max(max(p.x for p in pts) - min(p.x for p in pts), max(p.y for p in pts) - min(p.y for p in pts))
sc_air = 24.0 / span  # 24m majestic dirigible!
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_airship02.json"),
    lambda p: [-(p.x - cx) * sc_air, (p.y - cy) * sc_air, (p.z - z_min) * sc_air],
)


# =============================================================================
# 10. VintageLeatherSatchel (Blender 5.0 1.94M-tri scan!) -> sp_hd_vintage_satchel
# =============================================================================
print("=== 10. Building sp_hd_vintage_satchel (Blender 5.0 native!) ===", flush=True)
bpy.ops.wm.open_mainfile(filepath="${GAME_ROOT:-.}/骑砍mod资源/Steampunk/VintageLeatherSatchel.blend")
sat = bpy.data.objects["VintageLeatherSatchel"]
# Create rich Victorian expedition satchel procedural shader (saddled brown leather + dusty slate-blue canvas flap + antique brass hardware!)
mat_sat = bpy.data.materials.new("satchel_victorian")
mat_sat.use_nodes = True
nt = mat_sat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

noise_l = nt.nodes.new("ShaderNodeTexNoise")
noise_l.inputs["Scale"].default_value = 26.0
noise_l.inputs["Detail"].default_value = 8.0
nt.links.new(tc.outputs["Object"], noise_l.inputs["Vector"])

# Leather base (rich warm cognac brown) vs bottom blanket roll / brass lantern accents by height Z
cr_z = nt.nodes.new("ShaderNodeValToRGB")
cr_z.color_ramp.elements[0].position = 0.08
cr_z.color_ramp.elements[0].color = (0.30, 0.32, 0.34, 1.0)  # Bottom bedroll / weathered wool canvas
e1 = cr_z.color_ramp.elements.new(0.28)
e1.color = (0.40, 0.22, 0.10, 1.0)  # Warm saddle leather body
e2 = cr_z.color_ramp.elements.new(0.62)
e2.color = (0.46, 0.26, 0.12, 1.0)  # Upper leather & brass straps
cr_z.color_ramp.elements[1].position = 0.88
cr_z.color_ramp.elements[1].color = (0.32, 0.18, 0.085, 1.0) # Top handle / flap dark cognac
nt.links.new(sep.outputs["Z"], cr_z.inputs["Fac"])

# Blend leather grain noise + geometry pointiness (worn lighter tan edges + antique brass highlights!)
geom = nt.nodes.new("ShaderNodeNewGeometry")
cr_pt = nt.nodes.new("ShaderNodeValToRGB")
cr_pt.color_ramp.elements[0].position = 0.47
cr_pt.color_ramp.elements[0].color = (0.20, 0.11, 0.055, 1.0)  # Crease leather
cr_pt.color_ramp.elements[1].position = 0.56
cr_pt.color_ramp.elements[1].color = (0.72, 0.52, 0.24, 1.0)   # Worn tan edge / antique brass gleam
nt.links.new(geom.outputs["Pointiness"], cr_pt.inputs["Fac"])

mix1 = nt.nodes.new("ShaderNodeMix")
mix1.data_type = 'RGBA'
mix1.inputs["Factor"].default_value = 0.38
nt.links.new(cr_z.outputs["Color"], mix1.inputs["A"])
nt.links.new(cr_pt.outputs["Color"], mix1.inputs["B"])

mix2 = nt.nodes.new("ShaderNodeMix")
mix2.data_type = 'RGBA'
mix2.blend_type = 'MULTIPLY'
mix2.inputs["Factor"].default_value = 0.20
nt.links.new(mix1.outputs["Result"], mix2.inputs["A"])
nt.links.new(noise_l.outputs["Color"], mix2.inputs["B"])
nt.links.new(mix2.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.56

sat.data.materials.clear()
sat.data.materials.append(mat_sat)

obj = join_and_bake([sat], "sp_hd_vintage_satchel", target_tris=4600, tex_size=1024, ao_samples=10, preserve_artist_uv=False)
pts = [v.co for v in obj.data.vertices]
cx = (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5
cy = (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5
z_min, z_max = min(p.z for p in pts), max(p.z for p in pts)
sc_s = 0.72 / (z_max - z_min)  # 72cm tall packed expedition satchel
export_obj_to_wb_json(
    obj,
    os.path.join(WORK_DIR, "sp_hd_vintage_satchel.json"),
    lambda p: [-(p.x - cx) * sc_s, (p.y - cy) * sc_s, (p.z - z_min) * sc_s],
)

print("ALL 9 STEAMPUNK ASSETS EXPORTED & BAKED SUCCESSFULLY!", flush=True)
'''


def run_blender_pipeline():
    script_path = os.path.join(WORK_DIR, "_run_export.py")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(BLENDER_EXPORT_SCRIPT)
    print("Launching Blender 5.0.1 batch decimate + Cycles bake pipeline...")
    subprocess.run([BLENDER5, "--background", "--python-exit-code", "1", "--python", script_path], check=True)


def build_all_dds_and_brfs():
    print("\n=== Converting Baked PNGs -> Mipmapped Warband DDS ===")
    # 1. Native 4K PBR gear_16 textures -> 1024px DDS (diffuse + spec + normal!)
    g_tex = "/tmp/steampunk_audit/gear_16/textures"
    g_diff_png = os.path.join(WORK_DIR, "sp_hd_gear_16_final_diff.png")
    g_spec_png = os.path.join(WORK_DIR, "sp_hd_gear_16_final_spec.png")
    compose_ao_into_diffuse(
        os.path.join(g_tex, "gear_16_mat_BaseColor.png"),
        os.path.join(g_tex, "gear_16_mat_AO.png"),
        g_diff_png,
        ao_strength=0.65, bright=1.18, contrast=1.12,
    )
    roughness_to_spec(
        os.path.join(g_tex, "gear_16_mat_Roughness.png"),
        g_diff_png,
        g_spec_png,
        metal_png=os.path.join(g_tex, "gear_16_mat_Metallic.png"),
        spec_gain=1.15,
    )
    png_to_dds(g_diff_png, os.path.join(TEX_DIR, "sp_hd_gear_16.dds"), size=1024)
    png_to_dds(g_spec_png, os.path.join(TEX_DIR, "sp_hd_gear_16_s.dds"), size=1024)
    png_to_dds(os.path.join(g_tex, "gear_16_mat_Normal.png"), os.path.join(TEX_DIR, "sp_hd_gear_16_n.dds"), size=1024)

    # 2. Baked textures for the other 8 assets (100% Voronoi-dilated -> 0.0% black void, gentle AO + DX9 gamma lift!)
    baked_assets = [
        # (name, size, ao_strength, bright, contrast, spec_gain, gamma)
        ("sp_hd_gunlance_flamer",   1024, 0.26, 1.12, 1.06, 1.00, 0.90),
        ("sp_hd_saw_shotgun",       1024, 0.28, 1.15, 1.08, 1.00, 0.88),
        ("sp_hd_arcane_pistol",     1024, 0.28, 1.16, 1.08, 1.08, 0.88),
        ("sp_hd_gothic_clock_wall", 1024, 0.30, 1.16, 1.08, 1.05, 0.88),
        ("sp_hd_doc_plague_stand",  1024, 0.30, 1.18, 1.06, 0.88, 0.86),
        ("sp_hd_doc_plague_hat",    1024, 0.30, 1.18, 1.06, 0.88, 0.86),
        ("sp_hd_zodiac_watch",      1024, 0.25, 1.12, 1.08, 1.10, 0.90),
        ("sp_hd_airship02",         2048, 0.26, 1.14, 1.06, 0.85, 0.88),
        ("sp_hd_vintage_satchel",   1024, 0.32, 1.16, 1.08, 0.88, 0.86),
    ]
    for name, sz, ao_s, br, ct, sg, gm in baked_assets:
        d_in = os.path.join(WORK_DIR, f"{name}_diff.png")
        r_in = os.path.join(WORK_DIR, f"{name}_rough.png")
        a_in = os.path.join(WORK_DIR, f"{name}_ao.png")
        d_out = os.path.join(WORK_DIR, f"{name}_final_diff.png")
        s_out = os.path.join(WORK_DIR, f"{name}_final_spec.png")
        compose_ao_into_diffuse(d_in, a_in, d_out, ao_strength=ao_s, bright=br, contrast=ct, gamma=gm)
        roughness_to_spec(r_in, d_out, s_out, spec_gain=sg, alpha_ref_png=d_in)
        png_to_dds(d_out, os.path.join(TEX_DIR, f"{name}.dds"), size=sz)
        png_to_dds(s_out, os.path.join(TEX_DIR, f"{name}_s.dds"), size=sz)
        # Audit black-void percentage and UV coverage!
        arr_raw = np.asarray(Image.open(d_in).convert("RGBA"))
        cov = float(np.mean(arr_raw[:, :, 3] >= 128) * 100.0)
        arr_fin = np.asarray(Image.open(d_out).convert("RGB"))
        blk = float(np.mean(np.all(arr_fin < 10, axis=2)) * 100.0)
        mean_rgb = arr_fin.mean(axis=(0, 1))
        print(f"  DDS ready: {name:24s} ({sz}px) uv_cov={cov:5.1f}% black_void={blk:4.2f}% mean_rgb=[{mean_rgb[0]:.1f},{mean_rgb[1]:.1f},{mean_rgb[2]:.1f}]")

    # 3. Pack Resource/steampunk_hd_pack_mat.brf
    print("\n=== Packing Resource/steampunk_hd_pack_mat.brf ===")
    tex_names = ["sp_hd_gear_16.dds", "sp_hd_gear_16_s.dds", "sp_hd_gear_16_n.dds"]
    for name, *_ in baked_assets:
        tex_names.append(f"{name}.dds")
        tex_names.append(f"{name}_s.dds")

    # Materials: (mat_name, shader, diff_name, bump_name, spec_name, (spec_coef, sr, sg, sb))
    # Native Warband BRF convention: texture entries carry ".dds", material texture refs omit ".dds".
    mat_defs = [
        ("sp_hd_gear_16_mat",        "specular_shader",      "sp_hd_gear_16", "none", "sp_hd_gear_16_s", (14.0, 1.05, 0.96, 0.80)),
        ("sp_hd_gear_16_mat_skin",   "specular_shader_skin", "sp_hd_gear_16", "none", "sp_hd_gear_16_s", (14.0, 1.05, 0.96, 0.80)),
        ("sp_hd_gunlance_flamer_mat",   "specular_shader", "sp_hd_gunlance_flamer",   "none", "sp_hd_gunlance_flamer_s",   (12.0, 1.00, 0.96, 0.90)),
        ("sp_hd_saw_shotgun_mat",       "specular_shader", "sp_hd_saw_shotgun",       "none", "sp_hd_saw_shotgun_s",       (12.0, 0.95, 0.95, 0.95)),
        ("sp_hd_arcane_pistol_mat",     "specular_shader", "sp_hd_arcane_pistol",     "none", "sp_hd_arcane_pistol_s",     (16.0, 1.12, 1.04, 0.88)),
        ("sp_hd_gothic_clock_wall_mat", "specular_shader", "sp_hd_gothic_clock_wall", "none", "sp_hd_gothic_clock_wall_s", (12.0, 1.05, 0.98, 0.84)),
        ("sp_hd_doc_plague_stand_mat",  "specular_shader", "sp_hd_doc_plague_stand",  "none", "sp_hd_doc_plague_stand_s",  (8.0,  0.80, 0.76, 0.72)),
        ("sp_hd_doc_plague_hat_mat",    "specular_shader", "sp_hd_doc_plague_hat",    "none", "sp_hd_doc_plague_hat_s",    (8.0,  0.80, 0.76, 0.72)),
        ("sp_hd_zodiac_watch_mat",      "specular_shader", "sp_hd_zodiac_watch",      "none", "sp_hd_zodiac_watch_s",      (18.0, 1.15, 1.08, 0.90)),
        ("sp_hd_airship02_mat",         "specular_shader", "sp_hd_airship02",         "none", "sp_hd_airship02_s",         (6.0,  0.65, 0.62, 0.58)),
        ("sp_hd_vintage_satchel_mat",   "specular_shader", "sp_hd_vintage_satchel",   "none", "sp_hd_vintage_satchel_s",   (8.0,  0.78, 0.74, 0.68)),
    ]

    mat_buf = bytearray()
    mat_buf += pack_str("rfver ") + struct.pack("<I", 1)
    mat_buf += pack_str("texture") + struct.pack("<I", len(tex_names))
    for tn in tex_names:
        mat_buf += pack_str(tn) + struct.pack("<I", 0)
    mat_buf += pack_str("material") + struct.pack("<I", len(mat_defs))
    for mname, shader, diff_t, bump_t, spec_t, sp4 in mat_defs:
        mat_buf += pack_str(mname)
        mat_buf += struct.pack("<I", 0)
        mat_buf += pack_str(shader)
        mat_buf += pack_str(diff_t)
        mat_buf += pack_str("none")
        mat_buf += pack_str(bump_t)
        mat_buf += pack_str("none")
        mat_buf += pack_str(spec_t)
        mat_buf += struct.pack("<4f", *sp4)
    mat_buf += pack_str("end")
    mat_brf = os.path.join(RES_DIR, "steampunk_hd_pack_mat.brf")
    open(mat_brf, "wb").write(mat_buf)
    print(f"  Wrote {mat_brf} ({len(mat_defs)} materials, {len(tex_names)} textures)")

    # 4. Pack Resource/steampunk_hd_pack_geo.brf
    print("\n=== Packing Resource/steampunk_hd_pack_geo.brf ===")
    mesh_specs = [
        ("sp_hd_gunlance_flamer",    "sp_hd_gunlance_flamer.json",    "sp_hd_gunlance_flamer_mat"),
        ("sp_hd_saw_shotgun_musket", "sp_hd_saw_shotgun_musket.json", "sp_hd_saw_shotgun_mat"),
        ("sp_hd_saw_shotgun_pistol", "sp_hd_saw_shotgun_pistol.json", "sp_hd_saw_shotgun_mat"),
        ("sp_hd_arcane_pistol",      "sp_hd_arcane_pistol.json",      "sp_hd_arcane_pistol_mat"),
        ("sp_hd_gear_16",            "sp_hd_gear_16.json",            "sp_hd_gear_16_mat"),
        ("sp_hd_gothic_clock_wall",  "sp_hd_gothic_clock_wall.json",  "sp_hd_gothic_clock_wall_mat"),
        ("sp_hd_doc_plague_stand",   "sp_hd_doc_plague_stand.json",   "sp_hd_doc_plague_stand_mat"),
        ("sp_hd_doc_plague_hat",     "sp_hd_doc_plague_hat.json",     "sp_hd_doc_plague_hat_mat"),
        ("sp_hd_zodiac_watch_item",  "sp_hd_zodiac_watch_item.json",  "sp_hd_zodiac_watch_mat"),
        ("sp_hd_zodiac_watch_prop",  "sp_hd_zodiac_watch_prop.json",  "sp_hd_zodiac_watch_mat"),
        ("sp_hd_airship02",          "sp_hd_airship02.json",          "sp_hd_airship02_mat"),
        ("sp_hd_vintage_satchel",    "sp_hd_vintage_satchel.json",    "sp_hd_vintage_satchel_mat"),
    ]

    geo_buf = bytearray()
    geo_buf += pack_str("rfver ") + struct.pack("<I", 1)
    geo_buf += pack_str("mesh") + struct.pack("<I", len(mesh_specs))
    for mesh_name, json_file, mat_name in mesh_specs:
        g = json.load(open(os.path.join(WORK_DIR, json_file)))
        positions, verts, tris = g["positions"], g["verts"], g["tris"]
        geo_buf += pack_str(mesh_name)
        geo_buf += struct.pack("<I", 0x20000)  # Warband static mesh, stride=28, no tangent
        geo_buf += pack_str(mat_name)
        geo_buf += struct.pack("<I", len(positions))
        for px, py, pz in positions:
            geo_buf += struct.pack("<3f", px, py, pz)
        geo_buf += struct.pack("<I", 0)  # 0 bones
        geo_buf += struct.pack("<I", 0)  # 0 extra frames
        geo_buf += struct.pack("<I", len(verts))
        for pi, nx, ny, nz, u, v_uv in verts:
            nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nlen < 1e-5:
                nx, ny, nz = 0.0, 0.0, 1.0
            else:
                nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
            geo_buf += struct.pack("<II3f2f", pi, 0xFFFFFFFF, nx, ny, nz, u, v_uv)
        geo_buf += struct.pack("<I", len(tris))
        for a, b, c in tris:
            geo_buf += struct.pack("<3I", a, b, c)
        print(f"  Packed mesh {mesh_name:28s}: {len(positions):5d} pos, {len(verts):5d} verts, {len(tris):5d} tris")
    geo_buf += pack_str("end")
    geo_brf = os.path.join(RES_DIR, "steampunk_hd_pack_geo.brf")
    open(geo_brf, "wb").write(geo_buf)
    print(f"  Wrote {geo_brf} ({os.path.getsize(geo_brf) / 1024:.1f} KB)")


if __name__ == "__main__":
    run_blender_pipeline()
    build_all_dds_and_brfs()
    print("\nDONE: Steampunk HD Pack built cleanly!")
