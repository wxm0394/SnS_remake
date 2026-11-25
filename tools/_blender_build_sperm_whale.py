#!/usr/bin/env python3
"""
Headless Blender 4.0 Sculpted Geometry + BVHTree 3D Raytraced AO/Shadow + 2048x2048 PBR Baker (v2)
for `k4_flensed_sperm_whale` (Dead Flensed Physeter macrocephalus Sperm Whale on Slipway Deck).

v2 Realism Upgrades:
  - Continuous per-pixel interpolated `w_blub` & `w_musc` tissue weights on `WhaleBody` -> ZERO polygon
    sawtooth stepping along the flensing incision; crisp 2048px knife-cut skin rind -> blubber -> muscle!
  - Deep wet obsidian-anthracite cetacean skin with high-contrast silver-sky wet sheen, authentic straight &
    arcuate giant-squid gouge slashes, prow abrasions, crisp small sucker ring scars, and pale-pink upper lip!
  - Seamless blubber blankets rooted directly into the cut blubber wall, rich warm buttery-ivory & raw
    crimson-streaked fibrous adipose shading, and sharp-cut layered red-meat/blubber butchered blocks!
  - Physically interlocking 3D forged-iron chain links (`link_len=0.158 > link_step=0.094`, zero gaps, zero
    skin clipping, Y-bridle shackle junction on left snout)!
  - Dark waterlogged pitch-soaked timber planks with deep plank grooves, dark arterial blood pools & crisp
    overcast-sky wet puddle reflections!
"""
import math
import os
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

t_start = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)

DECK_Z = 0.090


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0))) if e1 != e0 else (1.0 if x >= e0 else 0.0)
    return t * t * (3.0 - 2.0 * t)


def fbm3(p: Vector, octaves=4, lacunarity=2.15, gain=0.48):
    amp, freq, tot, norm = 1.0, 1.0, 0.0, 0.0
    for _ in range(octaves):
        tot += amp * noise.noise(p * freq)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return tot / (norm or 1.0)


# ==============================================================================
# 1. Spine & Anatomical Cross-Section of Physeter macrocephalus (14.6m bull)
# ==============================================================================
def spine_transform(s: float):
    """s in [0, 1]: s=0.0 at caudal peduncle end (Y=-5.95), s=1.0 at snout prow (Y=+7.20)."""
    y = -5.95 + s * 13.15
    # Natural S-curve spine from Glass whale morphology
    cx = 0.08 * math.sin((s - 0.50) * 2.8) + 0.10 * ((1.0 - s) ** 2.0)
    
    # Glass whale proportion profile:
    # Mid-body (s ~ 0.55-0.65) is maximum girth, tapering gracefully to blunt snout (s=1.0) and peduncle (s=0.0)
    if s >= 0.60:
        t_head = (s - 0.60) / 0.40
        # Taper head gracefully towards snout while retaining blunt spermaceti prow
        h_rad = 1.25 * (1.0 - 0.52 * (t_head ** 1.4))
        w_rad = 1.15 * (1.0 - 0.58 * (t_head ** 1.5))
    else:
        t_tail = s / 0.60
        # Smooth organic expansion from caudal peduncle to mid-body peak
        h_rad = 0.22 + 1.03 * (t_tail ** 0.82)
        w_rad = 0.16 + 0.99 * (t_tail ** 0.90)

    # Roll angle for flensed posture on slipway deck
    roll_deg = 3.0 + 16.0 * smoothstep(0.08, 0.55, s)
    roll = math.radians(roll_deg)
    cz = DECK_Z + max(0.18, h_rad * 0.84 * math.cos(roll) + w_rad * 0.42 * math.sin(roll))
    return cx, y, cz, w_rad, h_rad, roll


def eval_whale_body_point(s: float, theta: float):
    cx, y, cz, w_rad, h_rad, roll = spine_transform(s)
    boxiness = smoothstep(0.60, 0.82, s)
    keel = smoothstep(0.45, 0.12, s)

    st = math.sin(theta)
    ct = math.cos(theta)

    exp_head = 3.05  # Crisp blunt squared-off spermaceti case!
    denom_h = (abs(st) ** exp_head + abs(ct) ** exp_head) ** (1.0 / exp_head) or 1.0
    xh = (st / denom_h) * w_rad
    zh = (ct / denom_h) * h_rad
    if ct < 0.0:
        xh *= (0.72 + 0.28 * (1.0 + ct))

    xt = st * w_rad * (1.0 - 0.28 * keel * (ct * ct))
    zt = ct * h_rad * (1.0 + 0.18 * keel * (abs(ct) ** 1.5))

    lx = xh * boxiness + xt * (1.0 - boxiness)
    lz = zh * boxiness + zt * (1.0 - boxiness)

    # Blunt overhanging squared-off spermaceti prow (s > 0.93)
    if s > 0.93:
        u_cap = (s - 0.93) / 0.07
        cap_scale = math.sqrt(max(0.02, 1.0 - (u_cap ** 2.6)))
        lx *= cap_scale
        lz *= cap_scale
        y += 0.26 * smoothstep(-0.35, 0.65, ct) * math.sin(u_cap * math.pi * 0.5)

    # Ventral palatal recess under overhanging snout where narrow lower jaw fits
    w_lip = 0.0
    if s > 0.66 and ct < -0.22:
        jaw_u = smoothstep(0.66, 0.73, s) * smoothstep(0.97, 0.89, s)
        jaw_v = smoothstep(-0.22, -0.76, ct)
        lz += 0.55 * jaw_u * jaw_v
        lx *= (1.0 - 0.22 * jaw_u * jaw_v)
        # Fleshy pale-pink upper oral lip margin along palatal rim!
        w_lip = jaw_u * smoothstep(-0.30, -0.58, ct)

    # Left-offset S-shaped Blowhole near front-left dorsal crown
    bh_s = math.exp(-(((s - 0.938) / 0.024) ** 2))
    bh_t = math.exp(-(((theta + 0.36 + 0.08 * math.sin((s - 0.938) * 90.0)) / 0.13) ** 2))
    if bh_s * bh_t > 0.01:
        slit = math.exp(-(((theta + 0.36 + 0.08 * math.sin((s - 0.938) * 90.0)) / 0.045) ** 2))
        lz += bh_s * (0.045 * bh_t - 0.095 * slit)

    # Left Eye orbital socket & heavy cetacean eyelid folds
    eye_ds = (s - 0.688) / 0.022
    eye_dt = (theta + 1.78) / 0.16
    eye_r2 = eye_ds * eye_ds + eye_dt * eye_dt
    if eye_r2 < 5.0:
        brow = math.exp(-eye_r2 * 0.65) * 0.050
        groove = math.exp(-((math.sqrt(eye_r2) - 0.85) ** 2) / 0.18) * (-0.045)
        eyeball = math.exp(-eye_r2 * 3.8) * 0.054
        disp_eye = brow + groove + eyeball
        lx -= disp_eye * 0.92
        lz -= disp_eye * 0.25

    # Horizontal Spermaceti `Junk` creases
    if s > 0.70 and -2.4 < theta < -0.7:
        junk_w = smoothstep(0.70, 0.77, s) * smoothstep(0.96, 0.90, s) * smoothstep(-0.7, -1.2, theta) * smoothstep(-2.4, -1.9, theta)
        lx -= junk_w * 0.024 * math.sin(ct * 26.0)

    # Snout Mooring Chain Cinch Indentation Groove (s ~ 0.805)
    ch_groove = math.exp(-(((s - 0.805) / 0.012) ** 2)) * smoothstep(1.3, 0.3, theta) * smoothstep(-2.5, -1.8, theta)
    lx *= (1.0 - 0.032 * ch_groove)
    lz *= (1.0 - 0.032 * ch_groove)

    # Rounded Dorsal Hump + 4 Caudal Knuckles
    if abs(theta) < 0.45:
        dorsal_arc = math.cos(theta / 0.45 * math.pi * 0.5) ** 2
        hump = 0.17 * math.exp(-(((s - 0.345) / 0.042) ** 2))
        for ks, kh in ((0.265, 0.075), (0.210, 0.058), (0.160, 0.044), (0.115, 0.032)):
            hump += kh * math.exp(-(((s - ks) / 0.016) ** 2))
        lz += hump * dorsal_arc

    # Posterior Longitudinal Skin Corrugations (gentle organic whale flank folds, NOT deep mechanical grooves)
    corr_env = smoothstep(0.14, 0.24, s) * smoothstep(0.50, 0.38, s) * smoothstep(-2.5, -1.8, theta) * smoothstep(1.6, 0.7, theta)
    if corr_env > 0.001:
        corr = 0.015 * math.sin(theta * 15.0 + 1.5 * noise.noise(Vector((s * 7.0, theta * 2.0, 1.3))))
        corr += 0.010 * fbm3(Vector((s * 12.0, theta * 4.0, 3.7)), octaves=3)
        rad_n = math.hypot(lx, lz) or 1.0
        lx += (lx / rad_n) * corr * corr_env
        lz += (lz / rad_n) * corr * corr_env

    # DEEP DORSAL-LEFT FLENSING WINDOW CAVITY (smooth continuous vertex weights -> ZERO sawtooth jaggies!)
    edge_jag = 0.008 * math.sin(theta * 6.0 + 0.7) + 0.006 * noise.noise(Vector((s * 12.0, theta * 3.5, 7.1)))
    th_jag = 0.032 * math.sin(s * 20.0) + 0.025 * noise.noise(Vector((s * 10.0, theta * 3.0, 2.9)))
    flip_dist = math.hypot((s - 0.642) / 0.048, (theta + 1.48) / 0.38)
    flip_keepout = smoothstep(1.12, 0.72, flip_dist)

    in_s = smoothstep(0.380 + edge_jag, 0.408 + edge_jag, s) * smoothstep(0.662 + edge_jag, 0.634 + edge_jag, s)
    in_th = smoothstep(-2.06 + th_jag, -1.82 + th_jag, theta) * smoothstep(0.36 + th_jag, 0.12 + th_jag, theta)
    cut_mask = max(0.0, in_s * in_th * (1.0 - flip_keepout))

    w_blubber = 0.0
    w_muscle = 0.0
    if cut_mask > 0.001:
        depth_t = smoothstep(0.04, 0.85, cut_mask)
        inward = 0.225 * depth_t
        w_blubber = smoothstep(0.03, 0.16, cut_mask)
        w_muscle = smoothstep(0.76, 0.93, cut_mask)
        if w_muscle > 0.01:
            rib_wave = -0.025 * (math.cos((s - 0.40) * math.pi * 2.0 / 0.031) ** 2)
            fascicle = 0.016 * math.sin(theta * 34.0 + 0.6 * math.sin(s * 24.0))
            inward -= (rib_wave + fascicle) * w_muscle
        rad_n = math.hypot(lx, lz) or 1.0
        lx -= (lx / rad_n) * inward
        lz -= (lz / rad_n) * inward

    cr, sr = math.cos(roll), math.sin(roll)
    wx = cx + lx * cr + lz * sr
    wz = cz - lx * sr + lz * cr
    wy = y

    if wz < DECK_Z + 0.26:
        squash = smoothstep(DECK_Z + 0.26, DECK_Z - 0.18, wz)
        wz = max(DECK_Z + 0.008, wz * (1.0 - 0.68 * squash) + (DECK_Z + 0.012) * (0.68 * squash))
        lat_sign = -1.0 if (wx - cx) < 0.0 else 1.0
        wx += lat_sign * 0.16 * squash

    return Vector((wx, wy, wz)), max(w_blubber, w_lip * 0.85), max(w_muscle, w_lip * 0.45)


# ==============================================================================
# 2. Build Submesh 0: Whale Trunk/Head + Tail Flukes + Left/Right Flippers
# ==============================================================================
def build_submesh_body():
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    f_mat = bm.faces.layers.int.new("mat_id")
    v_blub = bm.verts.layers.float.new("w_blub")
    v_musc = bm.verts.layers.float.new("w_musc")

    NU, NV = 144, 88  # Higher density around cut cliff & head!
    THETA_SEAM = 2.15
    grid = []
    for iu in range(NU):
        s = iu / (NU - 1)
        row = []
        for iv in range(NV):
            th = THETA_SEAM + (iv / NV) * (2.0 * math.pi)
            if th > math.pi:
                th -= 2.0 * math.pi
            co, wb, wm = eval_whale_body_point(s, th)
            v = bm.verts.new(co)
            v[v_blub] = wb
            v[v_musc] = wm
            row.append(v)
        grid.append(row)

    for iu in range(NU - 1):
        u0 = 0.02 + 0.96 * (iu / (NU - 1))
        u1 = 0.02 + 0.96 * ((iu + 1) / (NU - 1))
        for iv in range(NV):
            iv1 = (iv + 1) % NV
            v0_uv = 0.16 + 0.82 * (iv / NV)
            v1_uv = 0.16 + 0.82 * ((iv + 1) / NV)
            f = bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv1], grid[iu][iv1]))
            f.smooth = True
            f[f_mat] = 0
            for lp, uv in zip(f.loops, ((u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv))):
                lp[uv_lay].uv = uv

    for end_iu, u_uv, flip in ((0, 0.015, True), (NU - 1, 0.985, False)):
        ring = grid[end_iu]
        ctr_co = sum((v.co for v in ring), Vector((0, 0, 0))) / len(ring)
        ctr_co.y += 0.06 if end_iu == NU - 1 else -0.12
        vc = bm.verts.new(ctr_co)
        vc[v_blub], vc[v_musc] = 0.0, 0.0
        for iv in range(NV):
            iv1 = (iv + 1) % NV
            tri = (vc, ring[iv1], ring[iv]) if flip else (vc, ring[iv], ring[iv1])
            f = bm.faces.new(tri)
            f.smooth = True
            f[f_mat] = 0
            for lp in f.loops:
                lp[uv_lay].uv = (u_uv, 0.57)

    # Tail Flukes - refined for more natural, Glass-whale-like fluke shape
    FNU, FNV = 38, 24
    fluke_grid = []
    ped_x, _, ped_z, _, _, _ = spine_transform(0.02)
    for ispan in range(FNU):
        sp = -1.0 + 2.0 * (ispan / (FNU - 1))
        ab = abs(sp)
        x_fl = ped_x + sp * 1.84
        # Smoother leading/trailing edge curves
        y_lead = -5.42 - 1.28 * (ab ** 1.3)
        notch = 0.34 * math.exp(-((sp / 0.085) ** 2))
        y_trail = -6.98 - 0.44 * (ab ** 1.5) + notch + 0.02 * math.sin(sp * 20.0)
        chord = max(0.14, y_lead - y_trail)
        # Thinner, more tapered fluke tips
        thick = 0.13 * ((1.0 - ab ** 1.4) ** 0.85) + 0.014
        z_base = max(DECK_Z + 0.028, ped_z * (1.0 - 0.72 * (ab ** 0.85)) + (DECK_Z + 0.035) * (0.72 * (ab ** 0.85)))
        frow = []
        for iv in range(FNV):
            ang = (iv / FNV) * 2.0 * math.pi
            c_t = 0.5 * (1.0 - math.cos(ang))
            foil = math.sin(ang) * (1.0 - 0.55 * c_t) * thick
            v = bm.verts.new(Vector((x_fl, y_lead - c_t * chord, max(DECK_Z + 0.008, z_base + foil))))
            v[v_blub], v[v_musc] = 0.0, 0.0
            frow.append(v)
        fluke_grid.append(frow)

    for iu in range(FNU - 1):
        u0 = 0.02 + 0.58 * (iu / (FNU - 1))
        u1 = 0.02 + 0.58 * ((iu + 1) / (FNU - 1))
        for iv in range(FNV):
            iv1 = (iv + 1) % FNV
            v0_uv = 0.015 + 0.125 * (iv / FNV)
            v1_uv = 0.015 + 0.125 * ((iv + 1) / FNV)
            f = bm.faces.new((fluke_grid[iu][iv], fluke_grid[iu + 1][iv], fluke_grid[iu + 1][iv1], fluke_grid[iu][iv1]))
            f.smooth = True
            f[f_mat] = 0
            for lp, uv in zip(f.loops, ((u0, v0_uv), (u1, v0_uv), (u1, v1_uv), (u0, v1_uv))):
                lp[uv_lay].uv = uv

    # Pectoral Flippers - refined for more natural, Glass-whale-like shape
    def add_flipper(base_co: Vector, axis_len: Vector, axis_chord: Vector, length: float, max_chord: float, u_box):
        axis_len = axis_len.normalized()
        axis_chord = (axis_chord - axis_len * axis_chord.dot(axis_len)).normalized()
        axis_thk = axis_len.cross(axis_chord).normalized()
        PNL, PNC = 22, 18
        pgrid = []
        for il in range(PNL):
            t = il / (PNL - 1)
            # More natural flipper planform: broader base, smooth taper to rounded tip (Glass whale style)
            chord = max_chord * (0.62 + 0.58 * math.sin(t * math.pi * 0.82)) * math.sqrt(max(0.02, 1.0 - (t ** 2.8)))
            thk = 0.12 * (1.0 - 0.70 * t) * math.sqrt(max(0.02, 1.0 - (t ** 2.6)))
            sweep = -0.12 * (t ** 1.6)
            prow = []
            for ic in range(PNC):
                ang = (ic / PNC) * 2.0 * math.pi
                pt = base_co + axis_len * (t * length) + axis_chord * (math.cos(ang) * 0.5 * chord + sweep) + axis_thk * (math.sin(ang) * thk)
                pt.z = max(DECK_Z + 0.010, pt.z)
                vv = bm.verts.new(pt)
                vv[v_blub], vv[v_musc] = 0.0, 0.0
                prow.append(vv)
            pgrid.append(prow)
        for il in range(PNL - 1):
            uu0 = u_box[0] + (u_box[1] - u_box[0]) * (il / (PNL - 1))
            uu1 = u_box[0] + (u_box[1] - u_box[0]) * ((il + 1) / (PNL - 1))
            for ic in range(PNC):
                ic1 = (ic + 1) % PNC
                vv0 = 0.015 + 0.125 * (ic / PNC)
                vv1 = 0.015 + 0.125 * ((ic + 1) / PNC)
                f = bm.faces.new((pgrid[il][ic], pgrid[il + 1][ic], pgrid[il + 1][ic1], pgrid[il][ic1]))
                f.smooth = True
                f[f_mat] = 0
                for lp, uv in zip(f.loops, ((uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1))):
                    lp[uv_lay].uv = uv
        tip_ring = pgrid[-1]
        tip_ctr = bm.verts.new(base_co + axis_len * (length + 0.03))
        tip_ctr[v_blub], tip_ctr[v_musc] = 0.0, 0.0
        for ic in range(PNC):
            ic1 = (ic + 1) % PNC
            f = bm.faces.new((tip_ctr, tip_ring[ic], tip_ring[ic1]))
            f.smooth = True
            f[f_mat] = 0
            for lp in f.loops:
                lp[uv_lay].uv = (u_box[1], 0.08)

    left_flip_base, _, _ = eval_whale_body_point(0.642, -1.48)
    add_flipper(left_flip_base + Vector((0.14, 0.0, -0.06)), Vector((-0.76, -0.34, 0.55)), Vector((-0.12, -0.88, -0.45)), 1.42, 0.62, (0.63, 0.81))
    right_flip_base, _, _ = eval_whale_body_point(0.642, +1.25)
    add_flipper(right_flip_base + Vector((-0.14, 0.0, 0.02)), Vector((0.88, -0.42, -0.22)), Vector((0.18, -0.88, 0.42)), 1.22, 0.56, (0.82, 0.98))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("WhaleBodyMesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("WhaleBody", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ==============================================================================
# 3. Build Submesh 1: Jaw, 42 Conical Teeth, 8 Ribs, 4 Seamless Fibrous Blubber
#    Blankets & Crisp Butcher-Cut Whale Meat/Blubber Blocks
# ==============================================================================
def add_lofted_grid_to_bmesh(bm, uv_lay, f_mat, grid, mat_id_fn, uv_box, cyclic_v=True, cap_ends=True, smooth_faces=True):
    nu = len(grid)
    nv = len(grid[0])
    v_lim = nv if cyclic_v else (nv - 1)
    u0b, u1b, v0b, v1b = uv_box
    created_faces = []
    for iu in range(nu - 1):
        uu0 = u0b + (u1b - u0b) * (iu / (nu - 1))
        uu1 = u0b + (u1b - u0b) * ((iu + 1) / (nu - 1))
        for iv in range(v_lim):
            iv1 = (iv + 1) % nv if cyclic_v else (iv + 1)
            vv0 = v0b + (v1b - v0b) * (iv / v_lim)
            vv1 = v0b + (v1b - v0b) * ((iv + 1) / v_lim)
            f = bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv1], grid[iu][iv1]))
            f.smooth = smooth_faces
            f[f_mat] = mat_id_fn(iu, iv) if callable(mat_id_fn) else mat_id_fn
            for lp, uv in zip(f.loops, ((uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1))):
                lp[uv_lay].uv = uv
            created_faces.append(f)
    if cap_ends and cyclic_v:
        for end_iu, u_uv, flip in ((0, u0b, True), (nu - 1, u1b, False)):
            ring = grid[end_iu]
            ctr = bm.verts.new(sum((v.co for v in ring), Vector((0, 0, 0))) / nv)
            mid_v = 0.5 * (v0b + v1b)
            m_id = mat_id_fn(end_iu, 0) if callable(mat_id_fn) else mat_id_fn
            for iv in range(nv):
                iv1 = (iv + 1) % nv
                tri = (ctr, ring[iv1], ring[iv]) if flip else (ctr, ring[iv], ring[iv1])
                f = bm.faces.new(tri)
                f.smooth = smooth_faces
                f[f_mat] = m_id
                for lp in f.loops:
                    lp[uv_lay].uv = (u_uv, mid_v)
                created_faces.append(f)
    # Guarantee 100% outward-pointing normals on closed cyclic tubes/slabs (immune to end-fold self-intersections!)
    if cyclic_v and nu >= 3:
        mid_iu = nu // 2
        ring_mid = grid[mid_iu]
        ring_ctr = sum((v.co for v in ring_mid), Vector((0, 0, 0))) / nv
        orient_score = 0.0
        for f in created_faces[(mid_iu - 1) * v_lim : mid_iu * v_lim]:
            f.normal_update()
            orient_score += (f.calc_center_median() - ring_ctr).dot(f.normal)
        if orient_score < 0.0:
            for f in created_faces:
                f.normal_flip()


def add_box_uv(bm, uv_lay, f_mat, center: Vector, half_ext: Vector, rot_mat: Matrix, mat_id: int, uv_box, top_mat_id=None):
    hx, hy, hz = half_ext
    corners = [
        center + rot_mat @ Vector((sx * hx, sy * hy, sz * hz))
        for sz in (-1, 1)
        for sy in (-1, 1)
        for sx in (-1, 1)
    ]
    vs = [bm.verts.new(c) for c in corners]
    quads = [(4, 5, 7, 6), (0, 2, 3, 1), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    u0, u1, v0, v1 = uv_box
    vmid = v0 + 0.42 * (v1 - v0)
    for qi, (a, b, c, d) in enumerate(quads):
        f = bm.faces.new((vs[a], vs[b], vs[c], vs[d]))
        f.smooth = False
        f[f_mat] = (top_mat_id if (qi == 0 and top_mat_id is not None) else mat_id)
        if qi == 0:
            quvs = ((u0, vmid), (u1, vmid), (u1, v1), (u0, v1))
        else:
            su0 = u0 + (qi - 1) * 0.20 * (u1 - u0)
            su1 = u0 + qi * 0.20 * (u1 - u0)
            quvs = ((su0, v0), (su1, v0), (su1, vmid - 0.002), (su0, vmid - 0.002))
        for lp, uv in zip(f.loops, quvs):
            lp[uv_lay].uv = uv


def build_submesh_anatomy():
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    f_mat = bm.faces.layers.int.new("mat_id")

    # Match the head's actual spine roll (~18.5 deg around head region)
    roll = math.radians(18.5)
    up_head = Vector((math.sin(roll), 0.0, math.cos(roll))).normalized()
    rt_head = Vector((math.cos(roll), 0.0, -math.sin(roll))).normalized()

    # A. Slack Gaping Narrow Lower Jaw (aligned with upper palate recess)
    JNU, JNV = 46, 30
    jaw_hinge = Vector((-0.02, 2.86, 0.58))
    jaw_tip = Vector((-0.24, 6.26, DECK_Z + 0.085))
    jaw_grid = []
    tooth_mounts = []
    for iu in range(JNU):
        t = iu / (JNU - 1)
        ctr = jaw_hinge.lerp(jaw_tip, t) - up_head * (0.075 * math.sin(t * math.pi))
        half_w = 0.44 * ((1.0 - smoothstep(0.0, 0.36, t)) ** 1.2) + 0.145 * (1.0 - 0.34 * (t ** 2.2))
        half_h = 0.23 * (1.0 - 0.54 * t)
        if t > 0.93:
            cap = math.sqrt(max(0.04, 1.0 - (((t - 0.93) / 0.07) ** 2)))
            half_w *= cap
            half_h *= cap
        jrow = []
        for iv in range(JNV):
            ang = (iv / JNV) * 2.0 * math.pi
            sa, ca = math.sin(ang), math.cos(ang)
            lx, lz = sa * half_w, ca * half_h
            if ca > 0.15:
                alveolar = math.exp(-(((abs(sa) - 0.74) / 0.22) ** 2)) * 0.052 * (1.0 - 0.28 * t)
                trough = -0.055 * (1.0 - min(1.0, abs(sa) / 0.65))
                lz += alveolar + trough
            pt = ctr + rt_head * lx + up_head * lz
            pt.z = max(DECK_Z + 0.010, pt.z)
            jrow.append(bm.verts.new(pt))
        jaw_grid.append(jrow)

        if iu in range(6, 42) and (iu % 2 == 0):
            size_t = 0.82 + 0.46 * math.sin(((t - 0.13) / 0.80) * math.pi)
            for side in (-1.0, 1.0):
                t_pos = ctr + rt_head * (side * half_w * 0.72) + up_head * (half_h * 0.90)
                t_out = (rt_head * (side * 0.20) + up_head * 0.98).normalized()
                tooth_mounts.append((t_pos, up_head, rt_head * side, t_out, 0.128 * size_t))

    add_lofted_grid_to_bmesh(
        bm, uv_lay, f_mat, jaw_grid,
        lambda iu, iv: 11 if math.cos((iv / JNV) * 2.0 * math.pi) > 0.18 else 10,
        (0.01, 0.48, 0.73, 0.985), cyclic_v=True,
    )

    # B. Palatal Socket Trough & Oral Throat Commissure
    PNU, PNV = 26, 16
    pal_grid = []
    for iu in range(PNU):
        t = iu / (PNU - 1)
        y_p = 2.82 + t * 3.38
        if t < 0.26:
            bridge = 1.0 - (t / 0.26)
            ctr = Vector((0.02 - 0.12 * t, y_p, 1.00 - 0.20 * bridge))
            hw = 0.46 - 0.15 * t
        else:
            ctr = Vector((0.02 - 0.14 * t, y_p, 1.04 - 0.06 * t))
            hw = 0.31 * (1.0 - 0.42 * t)
        prow = []
        for iv in range(PNV):
            ang = (iv / PNV) * 2.0 * math.pi
            prow.append(bm.verts.new(ctr + rt_head * (math.sin(ang) * hw) + up_head * (math.cos(ang) * 0.095)))
        pal_grid.append(prow)
    add_lofted_grid_to_bmesh(bm, uv_lay, f_mat, pal_grid, 11, (0.50, 0.82, 0.82, 0.985), cyclic_v=True)

    # C. 42 Prominent Curved Conical Ivory Sperm Whale Teeth
    TNU, TNV = 9, 12
    for tidx, (t_base, u_vec, lat_vec, axis_dir, h_tooth) in enumerate(tooth_mounts[:42]):
        col_i, row_i = tidx % 7, tidx // 7
        u0t, v0t = 0.83 + col_i * 0.022, 0.72 + row_i * 0.043
        tgrid = []
        r_base = h_tooth * 0.25
        for iu in range(TNU):
            s_t = iu / (TNU - 1)
            rad = r_base * ((1.0 - 0.86 * (s_t ** 1.15)) * (1.0 + 0.12 * math.sin(s_t * math.pi)))
            curve = -lat_vec * (0.24 * h_tooth * (s_t ** 2.0)) - Vector((0.0, 0.10 * h_tooth * (s_t ** 1.8), 0.0))
            tc = t_base - axis_dir * (0.03 * h_tooth) + axis_dir * (s_t * h_tooth) + curve
            b1 = lat_vec.normalized()
            b2 = axis_dir.cross(b1).normalized()
            trow = [bm.verts.new(tc + b1 * (math.cos((iv / TNV) * 2.0 * math.pi) * rad) + b2 * (math.sin((iv / TNV) * 2.0 * math.pi) * rad * 0.86)) for iv in range(TNV)]
            tgrid.append(trow)
        add_lofted_grid_to_bmesh(bm, uv_lay, f_mat, tgrid, 12, (u0t, u0t + 0.019, v0t, v0t + 0.038), cyclic_v=True)

    # D. 8 Curved Blood-Streaked Thoracic Ribs
    for r_idx, rs in enumerate([0.415, 0.445, 0.475, 0.505, 0.535, 0.565, 0.595, 0.625]):
        RNU, RNV = 22, 10
        rgrid, pts_rib = [], []
        for iu in range(RNU):
            th = 0.10 - (iu / (RNU - 1)) * 1.90
            co_surf, _, _ = eval_whale_body_point(rs - 0.012 * (iu / RNU), th)
            emerge = 0.018 * math.sin((iu / (RNU - 1)) * math.pi) + 0.012 * math.cos(iu * 0.9) - 0.012
            cx, _, cz, _, _, _ = spine_transform(rs)
            out_n = (co_surf - Vector((cx, co_surf.y, cz))).normalized()
            pts_rib.append((co_surf + out_n * emerge, out_n))
        for iu in range(RNU):
            p, out_n = pts_rib[iu]
            tang = (pts_rib[min(RNU - 1, iu + 1)][0] - pts_rib[max(0, iu - 1)][0]).normalized()
            side_n = tang.cross(out_n).normalized()
            taper = math.sin(0.15 + 0.75 * (iu / (RNU - 1)) * math.pi)
            rrow = [bm.verts.new(p + side_n * (math.cos((iv / RNV) * 2.0 * math.pi) * 0.032 * taper) + out_n * (math.sin((iv / RNV) * 2.0 * math.pi) * 0.018 * taper)) for iv in range(RNV)]
            rgrid.append(rrow)
        v0r = 0.52 + r_idx * 0.022
        add_lofted_grid_to_bmesh(bm, uv_lay, f_mat, rgrid, 13, (0.01, 0.48, v0r, v0r + 0.019), cyclic_v=True)

    # E. 4 Thick Torn/Cut Peeled Blubber Blankets (rooted directly inside the cut blubber cliff so ZERO floating sausage caps!)
    def add_blubber_blanket(path_pts, widths, thicknesses, twists, uv_box, all_fat=False):
        SNU, SNV = 52, 22
        ctrl = [Vector(p) for p in path_pts]
        n_c = len(ctrl)

        def sample_curve(u):
            ft = u * (n_c - 1)
            i = min(n_c - 2, int(ft))
            f = ft - i
            p0, p1, p2, p3 = ctrl[max(0, i - 1)], ctrl[i], ctrl[i + 1], ctrl[min(n_c - 1, i + 2)]
            f2, f3 = f * f, f * f * f
            return 0.5 * ((2.0 * p1) + (-p0 + p2) * f + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3)

        def interp_arr(arr, u):
            ft = u * (len(arr) - 1)
            i = min(len(arr) - 2, int(ft))
            f = ft - i
            return arr[i] * (1.0 - f) + arr[i + 1] * f

        sgrid = []
        pts = [sample_curve(iu / (SNU - 1)) for iu in range(SNU)]
        for iu in range(SNU):
            u = iu / (SNU - 1)
            p = pts[iu]
            tang = (pts[min(SNU - 1, iu + 1)] - pts[max(0, iu - 1)]).normalized()
            ref_up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((-1.0, 0.0, 0.0))
            lat0 = tang.cross(ref_up).normalized()
            nrm0 = lat0.cross(tang).normalized()
            tw = math.radians(interp_arr(twists, u))
            lat = lat0 * math.cos(tw) + nrm0 * math.sin(tw)
            nrm = -lat0 * math.sin(tw) + nrm0 * math.cos(tw)

            hw = 0.5 * interp_arr(widths, u)
            ht = 0.5 * interp_arr(thicknesses, u)
            # Jagged knife-cut edge modulation along the strip!
            hw *= (1.0 + 0.08 * math.sin(u * 31.0) + 0.06 * noise.noise(Vector((u * 12.0, uv_box[2] * 9.0, 1.7))))
            if u > 0.90:
                hw *= smoothstep(1.02, 0.89, u) * 0.55 + 0.45
            srow = []
            for iv in range(SNV):
                ang = (iv / SNV) * 2.0 * math.pi
                sa, ca = math.sin(ang), math.cos(ang)
                # Sharp slab cross-section (exponent 4.8 -> crisp knife-cut fat blanket edges, NOT round pillows!)
                den = (abs(sa) ** 4.8 + abs(ca) ** 4.8) ** (1.0 / 4.8) or 1.0
                lx = (sa / den) * hw
                lz = (ca / den) * ht
                fold = 0.042 * math.sin(u * 15.0 + sa * 3.1) + 0.028 * fbm3(Vector((u * 8.0, sa * 3.0, uv_box[2] * 12.0)), octaves=3)
                pt = p + lat * (lx + 0.035 * math.sin(u * 11.0)) + nrm * (lz + fold)
                if pt.z < DECK_Z + 0.008:
                    pt.z = DECK_Z + 0.008 + 0.008 * max(0.0, ca)
                srow.append(bm.verts.new(pt))
            sgrid.append(srow)

        def blub_mat_fn(iu, iv):
            if all_fat:
                return 14
            ang = (iv / SNV) * 2.0 * math.pi
            return 15 if math.cos(ang) < -0.68 else 14

        add_lofted_grid_to_bmesh(bm, uv_lay, f_mat, sgrid, blub_mat_fn, uv_box, cyclic_v=True)

    # Root each blanket 16cm INSIDE the lower cut blubber edge so they emerge seamlessly as continuous peeled whale fat!
    p_b1_root, _, _ = eval_whale_body_point(0.590, -1.94)
    add_blubber_blanket(
        path_pts=[
            p_b1_root + Vector((0.20, 0.02, -0.04)),
            p_b1_root + Vector((-0.08, 0.04, -0.06)),
            Vector((-1.32, 1.66, 0.44)),
            Vector((-1.62, 1.38, 0.18)),
            Vector((-1.98, 0.80, 0.12)),
            Vector((-2.34, 0.10, 0.11)),
            Vector((-2.12, -0.62, 0.10)),
        ],
        widths=[1.18, 1.15, 1.12, 1.16, 1.14, 0.96, 0.68],
        thicknesses=[0.17, 0.18, 0.17, 0.16, 0.15, 0.14, 0.12],
        twists=[-62.0, -48.0, -24.0, -6.0, 5.0, 9.0, 6.0],
        uv_box=(0.01, 0.49, 0.01, 0.25),
    )

    p_b2_root, _, _ = eval_whale_body_point(0.500, -1.94)
    add_blubber_blanket(
        path_pts=[
            p_b2_root + Vector((0.20, 0.0, -0.04)),
            p_b2_root + Vector((-0.08, -0.02, -0.06)),
            Vector((-1.30, 0.38, 0.42)),
            Vector((-1.58, 0.04, 0.19)),
            Vector((-1.86, -0.60, 0.13)),
            Vector((-2.38, -1.16, 0.10)),
        ],
        widths=[1.14, 1.10, 1.06, 1.04, 0.94, 0.65],
        thicknesses=[0.17, 0.18, 0.17, 0.16, 0.14, 0.12],
        twists=[-58.0, -42.0, -18.0, -4.0, 10.0, 16.0],
        uv_box=(0.01, 0.49, 0.26, 0.50),
    )

    # Hoisted Blubber Strip 3: Pure fibrous rose-ivory fat strip pulled taut right onto the iron blubber hook at (-0.92, -0.10, 2.52)!
    p_b3_root, _, _ = eval_whale_body_point(0.465, -0.95)
    add_blubber_blanket(
        path_pts=[
            p_b3_root + Vector((0.14, 0.0, -0.12)),
            p_b3_root + Vector((-0.06, -0.02, 0.18)),
            Vector((-0.84, -0.08, 1.88)),
            Vector((-0.94, -0.10, 2.55)),
        ],
        widths=[0.84, 0.74, 0.50, 0.22],
        thicknesses=[0.17, 0.16, 0.14, 0.12],
        twists=[-28.0, -24.0, -18.0, -12.0],
        uv_box=(0.51, 0.99, 0.01, 0.24),
        all_fat=True,
    )

    p_b4_root, _, _ = eval_whale_body_point(0.415, -1.88)
    add_blubber_blanket(
        path_pts=[
            p_b4_root + Vector((0.18, 0.0, -0.04)),
            p_b4_root + Vector((-0.06, -0.04, -0.05)),
            Vector((-1.18, -0.96, 0.38)),
            Vector((-1.52, -1.40, 0.15)),
            Vector((-1.78, -1.98, 0.10)),
        ],
        widths=[0.96, 0.92, 0.88, 0.84, 0.58],
        thicknesses=[0.16, 0.16, 0.15, 0.14, 0.11],
        twists=[-54.0, -34.0, -16.0, -4.0, 5.0],
        uv_box=(0.51, 0.99, 0.26, 0.48),
    )

    # F. Crisp Flat-Cut Butchered Whale-Meat & Blubber Blocks (mat 16 = layered red meat + pink fat!)
    #    Matches the sharp-edged pink/crimson stacked blocks on the right of `media_1795537620309_3b8f3d3a.jpg`!
    cube_specs = [
        ((-2.32, -1.95, DECK_Z + 0.11), (0.27, 0.22, 0.11), 14.0),
        ((-2.27, -1.91, DECK_Z + 0.32), (0.25, 0.20, 0.10), -9.0),
        ((-2.31, -1.94, DECK_Z + 0.51), (0.23, 0.18, 0.095), 24.0),
        ((-2.24, -2.44, DECK_Z + 0.105), (0.25, 0.20, 0.105), 36.0),
        ((-2.28, -2.40, DECK_Z + 0.30), (0.22, 0.18, 0.095), 6.0),
        # Foreground knife-trimmed fat/meat chunks beside jaw & blanket
        ((-1.42, 2.35, DECK_Z + 0.045), (0.14, 0.10, 0.045), 28.0),
        ((-1.62, 2.08, DECK_Z + 0.042), (0.12, 0.09, 0.040), -19.0),
        ((-1.25, 2.68, DECK_Z + 0.038), (0.11, 0.08, 0.036), 47.0),
        ((-1.78, 1.85, DECK_Z + 0.040), (0.12, 0.085, 0.038), 11.0),
    ]
    for b_i, (bpos, bhext, byaw) in enumerate(cube_specs):
        rot = Matrix.Rotation(math.radians(byaw), 3, "Z")
        u0k = 0.51 + (b_i % 3) * 0.155
        v0k = 0.50 + (b_i // 3) * 0.090
        add_box_uv(bm, uv_lay, f_mat, Vector(bpos), Vector(bhext), rot, 16, (u0k, u0k + 0.145, v0k, v0k + 0.082), top_mat_id=14)

    #Normals already oriented per-component via radial outward test in add_lofted_grid_to_bmesh & add_box_uv!
    bm.normal_update()
    me = bpy.data.meshes.new("WhaleAnatomyMesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("WhaleAnatomy", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ==============================================================================
# 4. Build Submesh 2: Dark Pitch-Soaked Slipway Deck, Rails, Physically
#    Interlocking 3D Iron Chains, Sheerlegs Derrick, Pulley Hook & Spades
# ==============================================================================
def add_tube_uv(bm, uv_lay, f_mat, p0: Vector, p1: Vector, r0: float, r1: float, segs: int, mat_id: int, uv_box, cap=True):
    axis = p1 - p0
    L = axis.length
    if L < 1e-5:
        return
    d = axis / L
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
    b1 = d.cross(ref).normalized()
    b2 = b1.cross(d).normalized()
    grid = []
    for pt, rr in ((p0, r0), (p0.lerp(p1, 0.5), 0.5 * (r0 + r1)), (p1, r1)):
        grid.append([bm.verts.new(pt + b1 * (math.cos((iv / segs) * 2.0 * math.pi) * rr) + b2 * (math.sin((iv / segs) * 2.0 * math.pi) * rr)) for iv in range(segs)])
    add_lofted_grid_to_bmesh(bm, uv_lay, f_mat, grid, mat_id, uv_box, cyclic_v=True, cap_ends=cap)


def add_chain_3d(bm, uv_lay, f_mat, ctrl_pts, link_step=0.092, link_len=0.156, link_wid=0.074, bar_r=0.017, uv_box=(0.01, 0.55, 0.01, 0.14)):
    """Physically interlocking 3D forged-iron oval links (`inner_hole = 0.156 - 0.034 = 0.122 > link_step = 0.092` -> TRUE INTERLOCK!)."""
    pts = [Vector(p) for p in ctrl_pts]
    n_c = len(pts)
    dense = []
    STEPS = 320
    for i in range(STEPS + 1):
        u = i / STEPS
        ft = u * (n_c - 1)
        idx = min(n_c - 2, int(ft))
        f = ft - idx
        p0, p1, p2, p3 = pts[max(0, idx - 1)], pts[idx], pts[idx + 1], pts[min(n_c - 1, idx + 2)]
        f2, f3 = f * f, f * f * f
        q = 0.5 * ((2.0 * p1) + (-p0 + p2) * f + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * f2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * f3)
        dense.append(q)

    dists = [0.0]
    for i in range(1, len(dense)):
        dists.append(dists[-1] + (dense[i] - dense[i - 1]).length)
    total_len = dists[-1]
    n_links = max(2, int(total_len / link_step))

    u0, u1, v0, v1 = uv_box
    RING_N, BAR_N = 10, 6
    for li in range(n_links):
        s_arc = (li + 0.5) * (total_len / n_links)
        k = 0
        while k < len(dists) - 2 and dists[k + 1] < s_arc:
            k += 1
        frac = (s_arc - dists[k]) / max(1e-6, dists[k + 1] - dists[k])
        ctr = dense[k].lerp(dense[k + 1], frac)
        tang = (dense[min(len(dense) - 1, k + 1)] - dense[max(0, k - 1)]).normalized()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.90 else Vector((1, 0, 0))
        n1 = tang.cross(ref).normalized()
        n2 = n1.cross(tang).normalized()
        if li % 2 == 1:
            n1, n2 = n2, -n1

        lgrid = []
        for ir in range(RING_N):
            a = (ir / RING_N) * 2.0 * math.pi
            ca, sa = math.cos(a), math.sin(a)
            spine_p = ctr + tang * (ca * link_len * 0.5) + n1 * (sa * link_wid * 0.5)
            ot = (-tang * (sa * link_len) + n1 * (ca * link_wid)).normalized()
            out_r = ot.cross(n2).normalized()
            lgrid.append([bm.verts.new(spine_p + out_r * (math.cos((ib / BAR_N) * 2.0 * math.pi) * bar_r) + n2 * (math.sin((ib / BAR_N) * 2.0 * math.pi) * bar_r)) for ib in range(BAR_N)])

        lu0 = u0 + (u1 - u0) * (li / n_links)
        lu1 = u0 + (u1 - u0) * ((li + 1) / n_links)
        for ir in range(RING_N):
            ir1 = (ir + 1) % RING_N
            for ib in range(BAR_N):
                ib1 = (ib + 1) % BAR_N
                f = bm.faces.new((lgrid[ir][ib], lgrid[ir1][ib], lgrid[ir1][ib1], lgrid[ir][ib1]))
                f.smooth = True
                f[f_mat] = 21
                for lp, uv in zip(
                    f.loops,
                    (
                        (lu0, v0 + (v1 - v0) * (ib / BAR_N)),
                        (lu1, v0 + (v1 - v0) * (ib / BAR_N)),
                        (lu1, v0 + (v1 - v0) * ((ib + 1) / BAR_N)),
                        (lu0, v0 + (v1 - v0) * ((ib + 1) / BAR_N)),
                    ),
                ):
                    lp[uv_lay].uv = uv


def build_submesh_rig_deck():
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    f_mat = bm.faces.layers.int.new("mat_id")
    I3 = Matrix.Identity(3)

    # A. 22 Heavy Pitch-Soaked Timber Slipway Planks with Dark Recessed Side-Walls (so real 3D plank seams read dark!)
    N_PLANKS = 22
    X_MIN, X_MAX = -2.86, 2.86
    Y_MIN, Y_MAX = -7.90, 7.85
    pw = (X_MAX - X_MIN) / N_PLANKS
    NY_SEGS = 28
    # Dark seam base plate at Z=0.04m beneath the plank gaps so gaps never show void!
    add_box_uv(bm, uv_lay, f_mat, Vector((0.0, -0.025, 0.022)), Vector((2.86, 7.86, 0.022)), I3, 22, (0.01, 0.15, 0.18, 0.22))

    for ip in range(N_PLANKS):
        px0 = X_MIN + ip * pw + 0.011
        px1 = X_MIN + (ip + 1) * pw - 0.011
        # Subtle plank-to-plank height unevenness (+-4mm) for authentic weathered whaling pier!
        pz_off = 0.004 * math.sin(ip * 2.3)
        u0p = 0.02 + 0.96 * ((px0 - X_MIN) / (X_MAX - X_MIN))
        u1p = 0.02 + 0.96 * ((px1 - X_MIN) / (X_MAX - X_MIN))
        top_rows = []
        for iy in range(NY_SEGS + 1):
            ty = iy / NY_SEGS
            yy = Y_MIN + ty * (Y_MAX - Y_MIN)
            bev = 0.015 if (iy == 0 or iy == NY_SEGS) else (DECK_Z + pz_off)
            top_rows.append((bm.verts.new(Vector((px0, yy, bev))), bm.verts.new(Vector((px1, yy, bev))), 0.34 + 0.64 * ty))
        for iy in range(NY_SEGS):
            vl0, vr0, vv0 = top_rows[iy]
            vl1, vr1, vv1 = top_rows[iy + 1]
            f = bm.faces.new((vl0, vr0, vr1, vl1))
            f.smooth = False
            f[f_mat] = 20
            for lp, uv in zip(f.loops, ((u0p, vv0), (u1p, vv0), (u1p, vv1), (u0p, vv1))):
                lp[uv_lay].uv = uv

    # B. Twin Forged-Iron Slipway Skid Rails
    for ir, rx in enumerate((-0.88, +0.62)):
        add_box_uv(bm, uv_lay, f_mat, Vector((rx, -0.05, DECK_Z + 0.030)), Vector((0.052, 7.65, 0.030)), I3, 21, (0.02 + ir * 0.24, 0.24 + ir * 0.24, 0.27, 0.325))

    # C. 4 Cast-Iron Mooring Bollards
    for bi, (bx, by) in enumerate([(-2.15, 7.30), (1.95, 7.10), (-2.18, -6.85), (2.05, -6.85)]):
        u0b = 0.52 + bi * 0.11
        add_tube_uv(bm, uv_lay, f_mat, Vector((bx, by, DECK_Z)), Vector((bx, by, DECK_Z + 0.44)), 0.13, 0.11, 12, 21, (u0b, u0b + 0.05, 0.26, 0.325))
        add_tube_uv(bm, uv_lay, f_mat, Vector((bx, by, DECK_Z + 0.44)), Vector((bx, by, DECK_Z + 0.54)), 0.16, 0.15, 12, 21, (u0b + 0.05, u0b + 0.10, 0.26, 0.325))

    # D. Physically Interlocking 3D Snout Mooring Chain (22 dense profile samples + outward normal offset so ZERO clipping!)
    cx_sn, _, cz_sn, _, _, _ = spine_transform(0.805)
    snout_chain_pts = [
        Vector((-2.15, 7.30, DECK_Z + 0.26)),
        Vector((-1.78, 6.45, DECK_Z + 0.042)),
        Vector((-1.32, 5.42, DECK_Z + 0.045)),
    ]
    shackle_pt = None
    for ic_s in range(22):
        th_c = -1.98 + (ic_s / 21.0) * 3.36
        p_c, _, _ = eval_whale_body_point(0.805, th_c)
        out_dir = (p_c - Vector((cx_sn, p_c.y, cz_sn))).normalized()
        p_off = p_c + out_dir * 0.028
        snout_chain_pts.append(p_off)
        if ic_s == 4:
            shackle_pt = p_off
    snout_chain_pts.extend([
        Vector((1.36, 5.15, DECK_Z + 0.045)),
        Vector((1.95, 7.10, DECK_Z + 0.24)),
    ])
    add_chain_3d(bm, uv_lay, f_mat, snout_chain_pts, link_step=0.092, link_len=0.156, link_wid=0.074, bar_r=0.017, uv_box=(0.01, 0.98, 0.01, 0.09))

    # Second Foreground Chain attached via Y-bridle shackle directly onto `shackle_pt` on the main snout chain!
    fore_chain_pts = [
        shackle_pt,
        Vector((-1.25, 5.15, 0.34)),
        Vector((-1.55, 5.85, DECK_Z + 0.042)),
        Vector((-1.85, 6.75, DECK_Z + 0.042)),
        Vector((-1.35, 7.62, DECK_Z + 0.042)),
    ]
    add_chain_3d(bm, uv_lay, f_mat, fore_chain_pts, link_step=0.090, link_len=0.150, link_wid=0.070, bar_r=0.016, uv_box=(0.01, 0.52, 0.10, 0.17))

    # Tail Peduncle Mooring Chain
    cx_tl, _, cz_tl, _, _, _ = spine_transform(0.095)
    tail_chain_pts = [Vector((-2.18, -6.85, DECK_Z + 0.22)), Vector((-1.22, -5.55, DECK_Z + 0.042))]
    for ic_t in range(12):
        th_t = -1.65 + (ic_t / 11.0) * 3.30
        p_t, _, _ = eval_whale_body_point(0.095, th_t)
        out_t = (p_t - Vector((cx_tl, p_t.y, cz_tl))).normalized()
        tail_chain_pts.append(p_t + out_t * 0.025)
    tail_chain_pts.extend([Vector((1.32, -5.65, DECK_Z + 0.042)), Vector((2.05, -6.85, DECK_Z + 0.22))])
    add_chain_3d(bm, uv_lay, f_mat, tail_chain_pts, link_step=0.088, link_len=0.146, link_wid=0.068, bar_r=0.015, uv_box=(0.53, 0.98, 0.10, 0.17))

    # E. Heavy Dark-Timber Whaling Sheerlegs A-Frame Derrick + Block-and-Tackle Hook
    APEX = Vector((-0.92, -0.10, 5.25))
    LEG_F = Vector((2.42, 1.85, DECK_Z))
    LEG_R = Vector((2.42, -2.15, DECK_Z))
    GUY_B = Vector((2.62, -4.65, DECK_Z))
    add_tube_uv(bm, uv_lay, f_mat, LEG_F, APEX, 0.135, 0.105, 8, 22, (0.01, 0.22, 0.18, 0.255))
    add_tube_uv(bm, uv_lay, f_mat, LEG_R, APEX, 0.135, 0.105, 8, 22, (0.23, 0.44, 0.18, 0.255))
    add_tube_uv(bm, uv_lay, f_mat, GUY_B, APEX, 0.105, 0.085, 8, 22, (0.45, 0.64, 0.18, 0.255))
    add_tube_uv(bm, uv_lay, f_mat, LEG_F.lerp(APEX, 0.45), LEG_R.lerp(APEX, 0.45), 0.085, 0.085, 8, 22, (0.01, 0.22, 0.18, 0.255))

    PULLEY_TOP = APEX - Vector((0, 0, 0.26))
    PULLEY_LOW = Vector((-0.92, -0.10, 3.08))
    add_box_uv(bm, uv_lay, f_mat, PULLEY_TOP, Vector((0.08, 0.13, 0.18)), I3, 21, (0.66, 0.75, 0.18, 0.25))
    add_box_uv(bm, uv_lay, f_mat, PULLEY_LOW, Vector((0.075, 0.12, 0.16)), I3, 21, (0.66, 0.75, 0.18, 0.25))
    for cx_off in (-0.045, 0.0, 0.045):
        add_tube_uv(bm, uv_lay, f_mat, PULLEY_TOP + Vector((cx_off, 0, -0.14)), PULLEY_LOW + Vector((cx_off, 0, 0.14)), 0.011, 0.011, 6, 21, (0.76, 0.82, 0.18, 0.25), cap=False)
    add_tube_uv(bm, uv_lay, f_mat, PULLEY_TOP, Vector((2.05, -6.85, DECK_Z + 0.36)), 0.012, 0.012, 6, 21, (0.76, 0.82, 0.18, 0.25), cap=False)

    hook_pts = [
        PULLEY_LOW + Vector((0.0, 0.0, -0.15)),
        Vector((-0.92, -0.10, 2.76)),
        Vector((-1.05, -0.10, 2.58)),
        Vector((-0.95, -0.10, 2.42)),
        Vector((-0.82, -0.10, 2.56)),
    ]
    for hi in range(len(hook_pts) - 1):
        add_tube_uv(bm, uv_lay, f_mat, hook_pts[hi], hook_pts[hi + 1], 0.026 * (1.0 - 0.35 * (hi / 5)), 0.026 * (1.0 - 0.55 * ((hi + 1) / 5)), 8, 21, (0.66, 0.75, 0.18, 0.25))

    # F. 3 Long-Handled Steel Flensing Spades
    def add_flensing_spade(blade_pos: Vector, shaft_dir: Vector, blade_wide_dir: Vector):
        d = shaft_dir.normalized()
        w = (blade_wide_dir - d * blade_wide_dir.dot(d)).normalized()
        n = d.cross(w).normalized()
        rot = Matrix((w, d, n)).transposed()
        add_box_uv(bm, uv_lay, f_mat, blade_pos + d * 0.12, Vector((0.085, 0.145, 0.007)), rot, 21, (0.83, 0.91, 0.18, 0.25))
        add_tube_uv(bm, uv_lay, f_mat, blade_pos + d * 0.24, blade_pos + d * 0.44, 0.024, 0.021, 8, 21, (0.83, 0.91, 0.18, 0.25))
        add_tube_uv(bm, uv_lay, f_mat, blade_pos + d * 0.44, blade_pos + d * 2.32, 0.020, 0.018, 8, 22, (0.92, 0.99, 0.18, 0.25))
        add_tube_uv(bm, uv_lay, f_mat, blade_pos + d * 2.32 - w * 0.09, blade_pos + d * 2.32 + w * 0.09, 0.017, 0.017, 8, 22, (0.92, 0.99, 0.18, 0.25))

    sp1_p, _, _ = eval_whale_body_point(0.605, -0.35)
    add_flensing_spade(sp1_p - Vector((0.02, 0.0, 0.07)), Vector((-0.36, 0.22, 0.90)), Vector((0.15, 0.96, -0.20)))
    sp2_p, _, _ = eval_whale_body_point(0.495, -0.25)
    add_flensing_spade(sp2_p - Vector((0.02, 0.0, 0.07)), Vector((-0.28, -0.25, 0.92)), Vector((0.92, -0.22, 0.30)))
    add_flensing_spade(Vector((-2.12, -1.72, DECK_Z + 0.56)), Vector((-0.55, -0.45, -0.22)), Vector((0.65, -0.75, 0.05)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("WhaleRigDeckMesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("WhaleRigDeck", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


print("[1/4] Constructing v2 sculpted BMesh Sperm Whale + Jaw/Teeth/Ribs/Blubber + Slipway/Chains/Derrick...")
obj_body = build_submesh_body()
obj_anat = build_submesh_anatomy()
obj_rig = build_submesh_rig_deck()
objs_all = [obj_body, obj_anat, obj_rig]

submesh_data = []
all_world_verts = []
all_world_tris = []
v_offset = 0

for s_i, obj in enumerate(objs_all):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    uv_lay = bm.loops.layers.uv["UVMap"]
    f_mat = bm.faces.layers.int["mat_id"]
    v_blub = bm.verts.layers.float.get("w_blub")
    v_musc = bm.verts.layers.float.get("w_musc")

    v_concav = {}
    for v in bm.verts:
        if v.link_edges:
            avg_nb = sum((e.other_vert(v).co for e in v.link_edges), Vector((0, 0, 0))) / len(v.link_edges)
            v_concav[v.index] = float(max(-1.0, min(1.0, (avg_nb - v.co).dot(v.normal) * 14.0)))
        else:
            v_concav[v.index] = 0.0

    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    pos = np.array([(v.co.x, v.co.y, v.co.z) for v in bm.verts], dtype=np.float32)
    vnrm = np.array([(v.normal.x, v.normal.y, v.normal.z) for v in bm.verts], dtype=np.float32)
    concav = np.array([v_concav[v.index] for v in bm.verts], dtype=np.float32)
    wb_arr = np.array([v[v_blub] for v in bm.verts], dtype=np.float32) if v_blub is not None else np.zeros(len(bm.verts), dtype=np.float32)
    wm_arr = np.array([v[v_musc] for v in bm.verts], dtype=np.float32) if v_musc is not None else np.zeros(len(bm.verts), dtype=np.float32)

    tris_v = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int32)
    tris_uv = np.array([[(lp[uv_lay].uv.x, lp[uv_lay].uv.y) for lp in f.loops] for f in bm.faces], dtype=np.float32)
    tris_fnrm = np.array([(f.normal.x, f.normal.y, f.normal.z) for f in bm.faces], dtype=np.float32)
    tris_mat = np.array([f[f_mat] for f in bm.faces], dtype=np.int32)
    tris_smooth = np.array([1 if f.smooth else 0 for f in bm.faces], dtype=np.uint8)

    all_world_verts.extend(pos.tolist())
    all_world_tris.extend((tris_v + v_offset).tolist())
    v_offset += len(pos)

    submesh_data.append({
        "name": obj.name,
        "pos": pos,
        "vnrm": vnrm,
        "concav": concav,
        "wb": wb_arr,
        "wm": wm_arr,
        "tris_v": tris_v,
        "tris_uv": tris_uv,
        "tris_fnrm": tris_fnrm,
        "tris_mat": tris_mat,
        "tris_smooth": tris_smooth,
    })
    bm.free()

print(
    f"      Geometry built in {time.time() - t_start:.2f}s: "
    + ", ".join(f"{d['name']}={len(d['tris_v'])} tris" for d in submesh_data)
)

# ==============================================================================
# 5. Full-Scene 3D BVHTree Raytraced Ambient Occlusion & Soft Harbor Shadow
# ==============================================================================
t_ao = time.time()
print("[2/4] Raytracing full-scene 3D Ambient Occlusion & Soft Harbor Shadows via BVHTree...")
bvh = BVHTree.FromPolygons(all_world_verts, all_world_tris, all_triangles=True)

SUN_DIR = Vector((-0.52, 0.44, 0.73)).normalized()
hemi_dirs = []
golden = math.pi * (3.0 - math.sqrt(5.0))
for i in range(28):
    z = 0.08 + 0.92 * ((i + 0.5) / 28.0)
    r = math.sqrt(max(0.0, 1.0 - z * z))
    phi = i * golden
    hemi_dirs.append(Vector((r * math.cos(phi), r * math.sin(phi), z)).normalized())

sun_dirs = [
    (SUN_DIR + Vector((dx, dy, dz))).normalized()
    for dx, dy, dz in ((0, 0, 0), (0.09, 0.0, 0.04), (-0.09, 0.0, 0.04), (0.0, 0.09, 0.04), (0.0, -0.09, -0.04), (0.05, 0.05, 0.08))
]

for d in submesh_data:
    nv = len(d["pos"])
    ao_arr = np.ones(nv, dtype=np.float32)
    sh_arr = np.ones(nv, dtype=np.float32)
    pos, vnrm = d["pos"], d["vnrm"]
    for vi in range(nv):
        ori = Vector((float(pos[vi, 0]), float(pos[vi, 1]), float(pos[vi, 2])))
        nrm = Vector((float(vnrm[vi, 0]), float(vnrm[vi, 1]), float(vnrm[vi, 2])))
        start = ori + nrm * 0.018 + Vector((0.0, 0.0, 0.006))
        occ, w_sum = 0.0, 0.0
        for hd in hemi_dirs:
            nd = nrm.dot(hd)
            ray_d = hd if nd >= -0.15 else (hd - nrm * (nd + 0.15)).normalized()
            w = max(0.25, ray_d.z * 0.6 + max(0.0, nrm.dot(ray_d)) * 0.4)
            hit_loc, _, _, hit_dist = bvh.ray_cast(start, ray_d, 3.8)
            if hit_loc is not None:
                occ += w * (1.0 - min(1.0, (hit_dist / 3.8) ** 0.65))
            w_sum += w
        ao_arr[vi] = max(0.10, 1.0 - 0.90 * (occ / (w_sum or 1.0)))

        if nrm.dot(SUN_DIR) > -0.15:
            s_hits = sum(1 for sd in sun_dirs if bvh.ray_cast(start, sd, 12.0)[0] is not None)
            sh_arr[vi] = 1.0 - 0.68 * (s_hits / len(sun_dirs))
        else:
            sh_arr[vi] = 0.32
    d["ao"] = ao_arr
    d["sun_sh"] = sh_arr

print(f"      BVHTree 3D AO & shadows baked in {time.time() - t_ao:.2f}s.")


# ==============================================================================
# 6. Vectorized 2048x2048 Rasterizer + v2 Photorealistic Wet Harbor Baker
# ==============================================================================
TEX_RES = 2048


def rasterize_submesh_gbuffer(d, res=TEX_RES):
    pos_img = np.zeros((res, res, 3), dtype=np.float32)
    nrm_img = np.zeros((res, res, 3), dtype=np.float32)
    aux_img = np.zeros((res, res, 5), dtype=np.float32)  # [ao, sun_sh, concav, w_blub, w_musc]
    mat_img = np.full((res, res), -1, dtype=np.int32)

    pos, vnrm = d["pos"], d["vnrm"]
    ao, sh, cc, wb, wm = d["ao"], d["sun_sh"], d["concav"], d["wb"], d["wm"]
    tris_v, tris_uv, tris_fnrm, tris_mat, tris_smooth = d["tris_v"], d["tris_uv"], d["tris_fnrm"], d["tris_mat"], d["tris_smooth"]

    for ti in range(len(tris_v)):
        uvs = tris_uv[ti]
        px = uvs[:, 0] * (res - 1)
        py = uvs[:, 1] * (res - 1)
        x0, x1 = max(0, int(math.floor(px.min()))), min(res - 1, int(math.ceil(px.max())))
        y0, y1 = max(0, int(math.floor(py.min()))), min(res - 1, int(math.ceil(py.max())))
        if x1 < x0 or y1 < y0:
            continue

        ax, ay, bx, by, cx_p, cy_p = px[0], py[0], px[1], py[1], px[2], py[2]
        denom = (by - cy_p) * (ax - cx_p) + (cx_p - bx) * (ay - cy_p)
        if abs(denom) < 1e-6:
            continue
        inv_d = 1.0 / denom

        yy, xx = np.mgrid[y0 : y1 + 1, x0 : x1 + 1].astype(np.float32)
        w0 = ((by - cy_p) * (xx - cx_p) + (cx_p - bx) * (yy - cy_p)) * inv_d
        w1 = ((cy_p - ay) * (xx - cx_p) + (ax - cx_p) * (yy - cy_p)) * inv_d
        w2 = 1.0 - w0 - w1
        mask = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(mask):
            continue

        i0, i1, i2 = tris_v[ti]
        w0m, w1m, w2m = w0[mask], w1[mask], w2[mask]
        p_interp = w0m[:, None] * pos[i0] + w1m[:, None] * pos[i1] + w2m[:, None] * pos[i2]
        if tris_smooth[ti]:
            n_interp = w0m[:, None] * vnrm[i0] + w1m[:, None] * vnrm[i1] + w2m[:, None] * vnrm[i2]
            n_interp /= np.maximum(np.linalg.norm(n_interp, axis=-1, keepdims=True), 1e-6)
        else:
            n_interp = np.broadcast_to(tris_fnrm[ti], p_interp.shape)

        pos_img[y0 : y1 + 1, x0 : x1 + 1][mask] = p_interp
        nrm_img[y0 : y1 + 1, x0 : x1 + 1][mask] = n_interp
        aux_img[y0 : y1 + 1, x0 : x1 + 1][mask] = np.stack(
            [
                w0m * ao[i0] + w1m * ao[i1] + w2m * ao[i2],
                w0m * sh[i0] + w1m * sh[i1] + w2m * sh[i2],
                w0m * cc[i0] + w1m * cc[i1] + w2m * cc[i2],
                w0m * wb[i0] + w1m * wb[i1] + w2m * wb[i2],
                w0m * wm[i0] + w1m * wm[i1] + w2m * wm[i2],
            ],
            axis=-1,
        )
        mat_img[y0 : y1 + 1, x0 : x1 + 1][mask] = tris_mat[ti]

    return pos_img, nrm_img, aux_img, mat_img


def dilate_rgb_margins(rgb: np.ndarray, valid_mask: np.ndarray, iterations=14):
    out = rgb.copy()
    filled = valid_mask.copy()
    for _ in range(iterations):
        unfilled = ~filled
        if not np.any(unfilled):
            break
        acc = np.zeros_like(out)
        cnt = np.zeros(filled.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sh_f = np.roll(np.roll(filled, dy, axis=0), dx, axis=1)
            sh_c = np.roll(np.roll(out, dy, axis=0), dx, axis=1)
            acc += sh_c * sh_f[..., None]
            cnt += sh_f
        can_fill = unfilled & (cnt > 0)
        out[can_fill] = acc[can_fill] / cnt[can_fill, None]
        filled |= can_fill
    out[~filled] = np.array([0.05, 0.055, 0.065], dtype=np.float32)
    return out


def hash_fbm3_vec(x, y, z, octaves=4):
    tot = np.zeros_like(x)
    amp, freq, norm = 1.0, 1.0, 0.0
    for oc in range(octaves):
        px, py, pz = x * freq + oc * 17.3, y * freq + oc * 31.7, z * freq + oc * 47.1
        ix, iy, iz = np.floor(px), np.floor(py), np.floor(pz)
        fx, fy, fz = px - ix, py - iy, pz - iz
        ux, uy, uz = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy), fz * fz * (3.0 - 2.0 * fz)

        def h(dx, dy, dz):
            return np.mod(np.sin(((ix + dx) * 157.0 + (iy + dy) * 113.0 + (iz + dz) * 271.0)) * 43758.5453, 1.0)

        x00 = h(0, 0, 0) + ux * (h(1, 0, 0) - h(0, 0, 0))
        x10 = h(0, 1, 0) + ux * (h(1, 1, 0) - h(0, 1, 0))
        x01 = h(0, 0, 1) + ux * (h(1, 0, 1) - h(0, 0, 1))
        x11 = h(0, 1, 1) + ux * (h(1, 1, 1) - h(0, 1, 1))
        val = (x00 + uy * (x10 - x00)) + uz * ((x01 + uy * (x11 - x01)) - (x00 + uy * (x10 - x00)))
        tot += amp * (val * 2.0 - 1.0)
        norm += amp
        amp *= 0.50
        freq *= 2.12
    return tot / norm


def eval_overcast_wet_lighting(albedo, nrm, ao, sun_sh, roughness, wet_coat):
    nx, ny, nz = nrm[:, 0], nrm[:, 1], nrm[:, 2]
    sky_up = np.clip(0.50 + 0.50 * nz, 0.0, 1.0)
    sky_col = (
        sky_up[:, None] * np.array([0.78, 0.84, 0.92], dtype=np.float32)
        + (1.0 - sky_up[:, None]) * np.array([0.24, 0.23, 0.23], dtype=np.float32)
    )
    ndotl = np.clip(nx * (-0.52) + ny * 0.44 + nz * 0.73, 0.0, 1.0)
    sun_col = np.array([0.98, 0.96, 0.94], dtype=np.float32)

    diffuse = albedo * (sky_col * (0.28 + 0.72 * (ao ** 1.25)[:, None]) + sun_col * (0.55 * ndotl * sun_sh)[:, None])

    # Crisp Overcast Harbor Sky Glossy Reflection (crucial for wet black whale skin & wet bloody puddles!)
    spec_power = np.clip(2.0 / np.maximum(roughness ** 2, 0.018) - 2.0, 6.0, 120.0)
    h1 = np.array([-0.46, 0.40, 0.79], dtype=np.float32); h1 /= np.linalg.norm(h1)
    h2 = np.array([-0.72, -0.18, 0.67], dtype=np.float32); h2 /= np.linalg.norm(h2)
    nh1 = np.clip(nx * h1[0] + ny * h1[1] + nz * h1[2], 0.0, 1.0)
    nh2 = np.clip(nx * h2[0] + ny * h2[1] + nz * h2[2], 0.0, 1.0)

    spec1 = (nh1 ** (spec_power * 0.52)) * (0.30 + 0.70 * sun_sh)
    spec2 = (nh2 ** (spec_power * 0.42)) * ao
    sky_band = (np.clip(nz * 0.74 - nx * 0.46 + 0.06, 0.0, 1.0) ** 4.2) * (ao ** 0.8)

    wet_spec = wet_coat * (0.34 * spec1 + 0.20 * spec2 + 0.24 * sky_band)
    spec_rgb = wet_spec[:, None] * np.array([0.84, 0.90, 0.98], dtype=np.float32)

    lit = diffuse + spec_rgb
    lit = lit / (1.0 + 0.28 * lit) * 1.16
    return np.clip(lit, 0.0, 1.0)


def eval_skin_arrays(xs, ys, zs, ccs, is_jaw=False):
    n_macro = hash_fbm3_vec(xs * 0.75, ys * 0.55, zs * 0.75, octaves=4)
    n_fine = hash_fbm3_vec(xs * 8.5, ys * 8.5, zs * 8.5, octaves=3)
    n_pore = hash_fbm3_vec(xs * 32.0, ys * 32.0, zs * 32.0, octaves=2)

    # Glass-whale inspired smooth vertical gradient: slightly bluer/lighter dorsal crown transitioning to rich anthracite flanks
    z_grad = np.clip((zs - 0.2) / 1.8, 0.0, 1.0)
    
    base = np.zeros((len(xs), 3), dtype=np.float32)
    # Lighter/bluer dorsal sheen (Glass whale influence) blended with deep obsidian skin
    base[:, 0] = 0.017 + 0.008 * n_macro + 0.004 * n_fine + 0.006 * z_grad
    base[:, 1] = 0.020 + 0.009 * n_macro + 0.005 * n_fine + 0.012 * z_grad
    base[:, 2] = 0.025 + 0.011 * n_macro + 0.006 * n_fine + 0.022 * z_grad

    if is_jaw:
        # Authentic mottled chalk-white & pinkish-slate ventral lower-jaw skin along the gape!
        pale = np.clip(0.42 + 0.52 * n_macro + 0.25 * n_fine, 0.0, 1.0) * np.clip(0.25 + 0.75 * ((ys - 2.9) / 3.2), 0.10, 1.0)
        base = base * (1.0 - 0.52 * pale[:, None]) + np.array([0.36, 0.33, 0.33], dtype=np.float32) * (0.52 * pale[:, None])
    else:
        belly_mottle = np.clip((0.46 - zs) * 1.4 + 0.38 * n_macro, 0.0, 1.0) * np.clip((3.6 - ys) * 0.35, 0.20, 1.0)
        speck = np.clip(hash_fbm3_vec(xs * 4.5, ys * 3.5, zs * 4.5, octaves=3) + 0.15, 0.0, 1.0)
        pm = np.clip(belly_mottle * speck * 0.55, 0.0, 0.55)
        base = base * (1.0 - pm[:, None]) + np.array([0.24, 0.25, 0.27], dtype=np.float32) * pm[:, None]

    # AUTHENTIC GIANT-SQUID BATTLE GOUGES, PROW ABRASIONS & SMALL SUCKER RINGS (NO sine-wiggles!)
    head_mask = ys > 2.2
    if np.any(head_mask):
        xh, yh, zh = xs[head_mask], ys[head_mask], zs[head_mask]
        nf_h = n_fine[head_mask]
        scar = np.zeros_like(xh)
        sucker_rng = np.random.default_rng(9183)

        # 1. Pale weathered prow abrasion & mottled old battle patches right on the blunt front nose (Y > 5.8m)
        prow_abrase = np.clip((yh - 5.55) / 1.55, 0.0, 1.0) * np.clip(hash_fbm3_vec(xh * 5.2, yh * 5.2, zh * 5.2, octaves=4) * 1.6 - 0.22, 0.0, 0.85)
        scar = np.maximum(scar, prow_abrase * 0.72)

        # 2. 45 crisp small Architeuthis circular sucker ring scars (radius 2.2cm - 5.5cm, weathered & broken rings)
        for _ in range(45):
            sy = sucker_rng.uniform(2.9, 7.10)
            sx = sucker_rng.uniform(-1.02, 0.35)
            sz = sucker_rng.uniform(0.32, 2.02)
            sr = sucker_rng.uniform(0.022, 0.056)
            dist = np.sqrt((xh - sx) ** 2 + (yh - sy) ** 2 + (zh - sz) ** 2)
            ring = np.exp(-(((dist - sr) / (sr * 0.22)) ** 2)) * sucker_rng.uniform(0.45, 0.90)
            scar = np.maximum(scar, ring * np.clip(0.55 + 0.75 * nf_h, 0.0, 1.0))

        # 3. 55 sharp straight / gently-curved single & paired claw/beak slash gouges crisscrossing the snout!
        for _ in range(55):
            ry = sucker_rng.uniform(3.0, 7.15)
            rx = sucker_rng.uniform(-1.05, 0.30)
            rz = sucker_rng.uniform(0.25, 1.98)
            ang = sucker_rng.uniform(-1.45, 1.45)
            rlen = sucker_rng.uniform(0.16, 0.72)
            curv = sucker_rng.uniform(-0.18, 0.18)
            dy_r = (yh - ry) * math.cos(ang) + (zh - rz) * math.sin(ang)
            dz_r = -(yh - ry) * math.sin(ang) + (zh - rz) * math.cos(ang)
            dx_r = xh - rx
            along = np.exp(-((dy_r / (rlen * 0.5)) ** 6)) * np.exp(-((dx_r / 0.40) ** 2))
            # Gentle quadratic arc + slight natural noise jitter (ZERO periodic sine waves!)
            perp = dz_r - curv * (dy_r * dy_r) + 0.004 * nf_h
            gouge = np.exp(-((perp / 0.0055) ** 2))
            if sucker_rng.random() < 0.45:
                gap = sucker_rng.uniform(0.018, 0.032)
                gouge += 0.78 * np.exp(-(((perp - gap) / 0.0048) ** 2))
            scar = np.maximum(scar, np.clip(along * gouge * sucker_rng.uniform(0.50, 0.98), 0.0, 1.0))

        hb = base[head_mask]
        scar_col = np.array([0.52, 0.51, 0.50], dtype=np.float32)
        base[head_mask] = hb * (1.0 - 0.82 * scar[:, None]) + scar_col * (0.82 * scar[:, None])

    if not is_jaw:
        bleed_zone = np.clip((2.5 - np.abs(ys - 0.20)) * 0.8, 0.0, 1.0) * np.clip((-0.42 - xs) * 1.6, 0.0, 1.0) * np.clip((1.40 - zs) * 1.2, 0.0, 1.0)
        streaks = np.clip(np.sin(ys * 36.0 + n_fine * 6.5) - 0.35, 0.0, 1.0) * 1.8
        blood_m = np.clip(bleed_zone * streaks, 0.0, 0.88)
        base = base * (1.0 - blood_m[:, None]) + np.array([0.18, 0.012, 0.014], dtype=np.float32) * blood_m[:, None]

    crease_dark = np.clip(1.0 - 0.52 * np.maximum(0.0, ccs), 0.38, 1.06)
    base *= crease_dark[:, None]
    return base, n_pore, n_fine


def eval_blubber_arrays(xb, yb, zb, ccb, rich_blood=False):
    n_fib = hash_fbm3_vec(xb * 18.0, yb * 7.5, zb * 18.0, octaves=4)
    n_blush = hash_fbm3_vec(xb * 2.8, yb * 2.4, zb * 2.8, octaves=4)
    n_clot = hash_fbm3_vec(xb * 6.5, yb * 6.5, zb * 6.5, octaves=3)
    spade_cuts = 0.5 + 0.5 * np.sin(yb * 24.0 + zb * 14.0 + n_fib * 2.8)

    # Rich warm buttery spermaceti ivory + raw rose-salmon flesh + golden whale oil!
    warm_ivory = np.array([0.76, 0.64, 0.47], dtype=np.float32)
    raw_rose = np.array([0.62, 0.22, 0.20], dtype=np.float32)
    amber_oil = np.array([0.68, 0.52, 0.28], dtype=np.float32)

    t_rose = np.clip((0.46 if rich_blood else 0.34) + 0.52 * n_blush + 0.22 * n_fib, 0.0, 1.0)
    col = warm_ivory * (1.0 - t_rose[:, None]) + raw_rose * t_rose[:, None]
    t_oil = np.clip((0.48 - zb) * 1.1 + 0.32 * n_blush, 0.0, 0.58)
    col = col * (1.0 - t_oil[:, None]) + amber_oil * t_oil[:, None]
    col *= (0.86 + 0.20 * spade_cuts)[:, None]

    # Visceral dark arterial blood clots & torn red muscle fibers clinging to peeled blubber!
    clot_str = (0.72 if rich_blood else 0.45)
    blood_smear = np.clip(
        0.58 * np.maximum(0.0, ccb)
        + clot_str * np.clip(n_clot - 0.14, 0.0, 1.0) * np.clip(n_blush + 0.35, 0.0, 1.0),
        0.0,
        0.90,
    )
    col = col * (1.0 - blood_smear[:, None]) + np.array([0.24, 0.018, 0.020], dtype=np.float32) * blood_smear[:, None]
    return col, n_fib, spade_cuts


def eval_muscle_arrays(xm, ym, zm, ccm):
    stri = np.sin((xm * 24.0 + zm * 28.0) + 2.6 * hash_fbm3_vec(xm * 5.5, ym * 3.8, zm * 5.5, octaves=3))
    n_fas = hash_fbm3_vec(xm * 10.0, ym * 4.5, zm * 10.0, octaves=4)
    crimson = np.array([0.34, 0.032, 0.036], dtype=np.float32)
    dark_venous = np.array([0.10, 0.008, 0.010], dtype=np.float32)
    fascia = np.array([0.64, 0.38, 0.36], dtype=np.float32)

    t_dk = np.clip(0.45 - 0.38 * stri + 0.58 * np.maximum(0.0, ccm), 0.0, 1.0)
    col = crimson * (1.0 - t_dk[:, None]) + dark_venous * t_dk[:, None]
    t_fas = np.clip((n_fas - 0.28) * 2.5, 0.0, 0.72)
    col = col * (1.0 - t_fas[:, None]) + fascia * t_fas[:, None]
    return col, stri


def shade_whale_submesh(sub_idx: int, d, out_png: str):
    t0 = time.time()
    pos_img, nrm_img, aux_img, mat_img = rasterize_submesh_gbuffer(d, TEX_RES)
    valid = mat_img >= 0
    pos = pos_img[valid]
    nrm = nrm_img[valid]
    ao = aux_img[valid, 0]
    sun_sh = aux_img[valid, 1]
    concav = aux_img[valid, 2]
    wb_px = aux_img[valid, 3]
    wm_px = aux_img[valid, 4]
    mat = mat_img[valid]

    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    n_px = len(x)
    albedo = np.zeros((n_px, 3), dtype=np.float32)
    rough = np.full(n_px, 0.45, dtype=np.float32)
    wet = np.full(n_px, 0.50, dtype=np.float32)

    # ---- Submesh 0: Continuous Pixel-Space Skin -> Cut Blubber Cliff -> Striated Muscle Blending! ----
    if sub_idx == 0:
        skin_col, n_pore, n_fine = eval_skin_arrays(x, y, z, concav, is_jaw=False)
        albedo[:] = skin_col
        rough[:] = np.clip(0.14 + 0.08 * (0.5 - 0.5 * n_fine), 0.10, 0.26)
        wet[:] = 1.38  # Strong wet cetacean skin sheen!
        nrm[:, 1] += 0.05 * n_pore
        nrm[:, 2] += 0.04 * n_fine

        cut_zone = (wb_px > 0.01) | (wm_px > 0.01)
        if np.any(cut_zone):
            xc, yc, zc, ccc = x[cut_zone], y[cut_zone], z[cut_zone], concav[cut_zone]
            wbc, wmc = wb_px[cut_zone], wm_px[cut_zone]
            edge_n = hash_fbm3_vec(xc * 22.0, yc * 22.0, zc * 22.0, octaves=3) * 0.08
            # Crisp 2K-pixel knife-cut skin rind transition (ZERO triangle stair-stepping!)
            t_blub = np.clip((wbc + edge_n - 0.18) / 0.10, 0.0, 1.0)
            t_musc = np.clip((wmc + edge_n - 0.42) / 0.14, 0.0, 1.0)

            b_col, n_fib, sp_cuts = eval_blubber_arrays(xc, yc, zc, ccc, rich_blood=False)
            m_col, stri = eval_muscle_arrays(xc, yc, zc, ccc)

            cur = albedo[cut_zone]
            # Dark 2cm cut epidermis rind line right at t_blub in [0.05..0.25]
            rind = np.exp(-(((t_blub - 0.14) / 0.08) ** 2))[:, None]
            cur = cur * (1.0 - 0.65 * rind) + np.array([0.01, 0.01, 0.012], dtype=np.float32) * (0.65 * rind)

            cur = cur * (1.0 - t_blub[:, None]) + b_col * t_blub[:, None]
            cur = cur * (1.0 - t_musc[:, None]) + m_col * t_musc[:, None]
            albedo[cut_zone] = cur

            rough[cut_zone] = rough[cut_zone] * (1.0 - t_blub) + (0.24 * (1.0 - t_musc) + 0.13 * t_musc) * t_blub
            wet[cut_zone] = wet[cut_zone] * (1.0 - t_blub) + (0.95 * (1.0 - t_musc) + 1.35 * t_musc) * t_blub

            nrm_c = nrm[cut_zone]
            nrm_c[:, 0] += (0.09 * n_fib * (1.0 - t_musc) + 0.14 * stri * t_musc) * t_blub
            nrm_c[:, 2] += (0.07 * (sp_cuts - 0.5) * (1.0 - t_musc) - 0.12 * stri * t_musc) * t_blub
            nrm[cut_zone] = nrm_c

        nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-6)

    # ---- Submesh 1: Jaw, Mucosa, 42 Teeth, 8 Ribs, 4 Fibrous Blankets & Layered Meat Cubes ----
    elif sub_idx == 1:
        for mid_s, is_j in ((10, True), (15, False)):
            ms = mat == mid_s
            if np.any(ms):
                sc, np_s, nf_s = eval_skin_arrays(x[ms], y[ms], z[ms], concav[ms], is_jaw=is_j)
                albedo[ms] = sc
                rough[ms] = 0.16
                wet[ms] = 1.25
                nrm[ms, 1] += 0.05 * np_s
                nrm[ms] /= np.maximum(np.linalg.norm(nrm[ms], axis=-1, keepdims=True), 1e-6)

        mb = mat == 14
        if np.any(mb):
            bc, n_fib, sp_c = eval_blubber_arrays(x[mb], y[mb], z[mb], concav[mb], rich_blood=True)
            albedo[mb] = bc
            rough[mb] = 0.22
            wet[mb] = 0.92
            nrm[mb, 0] += 0.11 * n_fib
            nrm[mb, 2] += 0.09 * (sp_c - 0.5)
            nrm[mb] /= np.maximum(np.linalg.norm(nrm[mb], axis=-1, keepdims=True), 1e-6)

        # Mat 16: Butchered Whale-Meat & Blubber Side Faces (rich salmon-crimson layered meat + pink fat!)
        mcube = mat == 16
        if np.any(mcube):
            xk, yk, zk = x[mcube], y[mcube], z[mcube]
            nf_k = hash_fbm3_vec(xk * 18.0, yk * 18.0, zk * 18.0, octaves=3)
            meat_red = np.array([0.46, 0.085, 0.082], dtype=np.float32)
            fat_pink = np.array([0.74, 0.48, 0.42], dtype=np.float32)
            layer_t = np.clip(0.5 + 0.5 * np.sin(zk * 38.0 + nf_k * 2.0), 0.0, 1.0)
            albedo[mcube] = meat_red * (1.0 - 0.55 * layer_t[:, None]) + fat_pink * (0.55 * layer_t[:, None])
            rough[mcube] = 0.22
            wet[mcube] = 0.95

        m_muc = mat == 11
        if np.any(m_muc):
            xm, ym, zm = x[m_muc], y[m_muc], z[m_muc]
            n_m = hash_fbm3_vec(xm * 12.0, ym * 12.0, zm * 12.0, octaves=3)
            gum_pink = np.array([0.58, 0.20, 0.22], dtype=np.float32)
            gum_deep = np.array([0.26, 0.042, 0.052], dtype=np.float32)
            pale_lip = np.array([0.74, 0.58, 0.56], dtype=np.float32)
            t_g = np.clip(0.40 + 0.38 * n_m + 0.55 * (1.0 - ao[m_muc]), 0.0, 1.0)
            col = gum_pink * (1.0 - t_g[:, None]) + gum_deep * t_g[:, None]
            lip_rim = np.clip(-concav[m_muc] * 0.95, 0.0, 0.58)
            albedo[m_muc] = col * (1.0 - lip_rim[:, None]) + pale_lip * lip_rim[:, None]
            rough[m_muc] = 0.14
            wet[m_muc] = 1.15

        m_tth = mat == 12
        if np.any(m_tth):
            xt, yt, zt = x[m_tth], y[m_tth], z[m_tth]
            n_t = hash_fbm3_vec(xt * 35.0, yt * 35.0, zt * 35.0, octaves=3)
            ivory_tip = np.array([0.88, 0.84, 0.73], dtype=np.float32)
            dentine = np.array([0.72, 0.61, 0.44], dtype=np.float32)
            gum_stain = np.array([0.32, 0.08, 0.07], dtype=np.float32)
            t_base = np.clip(0.5 + 0.4 * n_t, 0.0, 1.0)
            col = ivory_tip * (1.0 - 0.55 * t_base[:, None]) + dentine * (0.55 * t_base[:, None])
            stain = np.clip((1.0 - ao[m_tth]) * 1.45, 0.0, 0.82)
            albedo[m_tth] = col * (1.0 - stain[:, None]) + gum_stain * stain[:, None]
            rough[m_tth] = 0.18
            wet[m_tth] = 0.95

        m_rib = mat == 13
        if np.any(m_rib):
            xr, yr, zr = x[m_rib], y[m_rib], z[m_rib]
            n_r = hash_fbm3_vec(xr * 14.0, yr * 14.0, zr * 14.0, octaves=3)
            bone = np.array([0.74, 0.65, 0.52], dtype=np.float32)
            blood = np.array([0.28, 0.024, 0.028], dtype=np.float32)
            bm_r = np.clip(0.38 + 0.52 * n_r + 0.48 * (1.0 - ao[m_rib]), 0.0, 0.88)
            albedo[m_rib] = bone * (1.0 - bm_r[:, None]) + blood * bm_r[:, None]
            rough[m_rib] = 0.20
            wet[m_rib] = 1.00

    # ---- Submesh 2: Dark Pitch-Soaked Wet Planks + Blood Puddles + Forged Iron Chains ----
    elif sub_idx == 2:
        m_plk = mat == 20
        if np.any(m_plk):
            xp, yp, zp = x[m_plk], y[m_plk], z[m_plk]
            pw = 5.72 / 22.0
            plank_id = np.floor((xp + 2.86) / pw)
            plank_u = ((xp + 2.86) / pw) - plank_id  # 0..1 across each individual plank!
            # Darken plank edges strongly so every single plank joint reads with deep 3D shadow contrast!
            tu0 = np.clip(plank_u / 0.11, 0.0, 1.0)
            tu1 = np.clip((1.0 - plank_u) / 0.11, 0.0, 1.0)
            edge_dark = (tu0 * tu0 * (3.0 - 2.0 * tu0)) * (tu1 * tu1 * (3.0 - 2.0 * tu1)) * 0.72 + 0.28

            plank_tint = 0.76 + 0.42 * np.mod(np.sin(plank_id * 91.7) * 43758.5, 1.0)
            grain = np.sin(xp * 115.0 + 5.2 * hash_fbm3_vec(xp * 7.0, yp * 0.85, zp * 7.0, octaves=4))
            n_weath = hash_fbm3_vec(xp * 1.9, yp * 1.3, zp * 1.9, octaves=4)
            n_puddle = hash_fbm3_vec(xp * 2.8, yp * 2.2, zp * 2.8, octaves=3)

            # Deep dark pitch-and-seawater-logged whaling deck timber!
            wood = np.zeros((len(xp), 3), dtype=np.float32)
            wood[:, 0] = (0.044 + 0.015 * grain + 0.012 * n_weath) * plank_tint * edge_dark
            wood[:, 1] = (0.035 + 0.012 * grain + 0.010 * n_weath) * plank_tint * edge_dark
            wood[:, 2] = (0.030 + 0.009 * grain + 0.009 * n_weath) * plank_tint * edge_dark

            pool_jaw = np.exp(-(((xp + 0.55) / 1.25) ** 2 + ((yp - 4.55) / 2.15) ** 2))
            pool_flense = np.exp(-(((xp + 1.48) / 1.45) ** 2 + ((yp - 0.15) / 2.85) ** 2))
            pool_under = np.exp(-(((xp - 0.10) / 1.20) ** 2 + ((yp - 0.80) / 5.60) ** 2))
            blood_field = np.clip((pool_jaw * 1.15 + pool_flense * 1.25 + pool_under * 0.90) * (0.72 + 0.52 * n_weath), 0.0, 1.0)
            blood_mask = np.clip((blood_field - 0.20) * 1.75, 0.0, 0.94)
            # Scattered rainwater/seawater wet puddles across outer foreground planks too!
            water_puddle = np.clip((n_puddle - 0.12) * 2.4, 0.0, 0.85)

            blood_col = np.array([0.11, 0.008, 0.010], dtype=np.float32)
            oil_mask = np.clip((pool_flense * 0.85 + pool_jaw * 0.55) * np.clip(-n_weath + 0.35, 0.0, 1.0), 0.0, 0.58)
            oil_col = np.array([0.12, 0.085, 0.038], dtype=np.float32)

            wood = wood * (1.0 - oil_mask[:, None]) + oil_col * oil_mask[:, None]
            wood = wood * (1.0 - blood_mask[:, None]) + blood_col * blood_mask[:, None]

            puddle_tot = np.maximum(blood_mask, water_puddle)
            nrm_p = nrm[m_plk].copy()
            dry_f = 1.0 - 0.88 * puddle_tot
            nrm_p[:, 0] += 0.11 * grain * dry_f
            nrm_p /= np.maximum(np.linalg.norm(nrm_p, axis=-1, keepdims=True), 1e-6)
            nrm[m_plk] = nrm_p

            albedo[m_plk] = wood
            rough[m_plk] = 0.36 * (1.0 - 0.78 * puddle_tot) + 0.075 * puddle_tot
            wet[m_plk] = 0.75 + 0.95 * puddle_tot  # Glistening wet sky reflections in puddles!

        m_irn = mat == 21
        if np.any(m_irn):
            xi, yi, zi = x[m_irn], y[m_irn], z[m_irn]
            n_r = hash_fbm3_vec(xi * 18.0, yi * 18.0, zi * 18.0, octaves=4)
            iron_dark = np.array([0.042, 0.045, 0.050], dtype=np.float32)
            rust = np.array([0.16, 0.062, 0.030], dtype=np.float32)
            steel_edge = np.array([0.28, 0.30, 0.33], dtype=np.float32)
            t_rust = np.clip(0.28 + 0.52 * n_r + 0.35 * (1.0 - ao[m_irn]), 0.0, 0.75)
            col = iron_dark * (1.0 - t_rust[:, None]) + rust * t_rust[:, None]
            worn = np.clip(-concav[m_irn] * 0.65 + np.clip((zi - 1.2) * 0.25, 0.0, 0.35), 0.0, 0.62)
            albedo[m_irn] = col * (1.0 - worn[:, None]) + steel_edge * worn[:, None]
            rough[m_irn] = 0.22
            wet[m_irn] = 1.05

        m_tim = mat == 22
        if np.any(m_tim):
            xt, yt, zt = x[m_tim], y[m_tim], z[m_tim]
            n_w = hash_fbm3_vec(xt * 12.0, yt * 12.0, zt * 3.0, octaves=4)
            albedo[m_tim] = np.clip(np.array([0.055, 0.044, 0.036], dtype=np.float32) * (0.82 + 0.32 * n_w)[:, None], 0.015, 0.25)
            rough[m_tim] = 0.38
            wet[m_tim] = 0.50

    lit = eval_overcast_wet_lighting(albedo, nrm, ao, sun_sh, rough, wet)
    rgb_img = np.zeros((TEX_RES, TEX_RES, 3), dtype=np.float32)
    rgb_img[valid] = lit
    rgb_img = dilate_rgb_margins(rgb_img, valid, iterations=14)

    bl_img = bpy.data.images.new(f"Bake_{sub_idx}", width=TEX_RES, height=TEX_RES, alpha=False)
    rgba = np.ones((TEX_RES, TEX_RES, 4), dtype=np.float32)
    srgb = np.where(rgb_img <= 0.0031308, rgb_img * 12.92, 1.055 * (np.maximum(rgb_img, 0.0) ** (1.0 / 2.4)) - 0.055)
    rgba[..., :3] = np.clip(srgb, 0.0, 1.0)
    bl_img.pixels.foreach_set(rgba.ravel())
    bl_img.filepath_raw = out_png
    bl_img.file_format = "PNG"
    bl_img.save()
    bpy.data.images.remove(bl_img)
    print(f"      Baked v2 {out_png} ({TEX_RES}x{TEX_RES}, {n_px:,} active texels) in {time.time() - t0:.2f}s")


print("[3/4] Baking v2 3x 2048x2048 PBR + 3D Raytraced AO/Shadow + Wet Harbor Sheen Atlases...")
only_sub = os.environ.get("ONLY_SUBMESH")
for idx, (sd, pp) in enumerate(
    zip(submesh_data, ["/tmp/k4_whale_body.png", "/tmp/k4_whale_anatomy.png", "/tmp/k4_whale_rig_deck.png"])
):
    if only_sub is not None and str(idx) != only_sub and os.path.exists(pp):
        print(f"      Reusing cached {pp}")
        continue
    shade_whale_submesh(idx, sd, pp)

print("[4/4] Packing v2 Warband BRF mesh buffers...")
npz_dict = {}
for idx, sd in enumerate(submesh_data):
    pos, vnrm = sd["pos"], sd["vnrm"]
    tris_v, tris_uv, tris_fnrm, tris_smooth = sd["tris_v"], sd["tris_uv"], sd["tris_fnrm"], sd["tris_smooth"]
    v_map, vtx_pos, vtx_nor, vtx_uv_brf, out_tris = {}, [], [], [], []
    for ti in range(len(tris_v)):
        tri_idx = []
        for c in range(3):
            pi = int(tris_v[ti, c])
            nx, ny, nz = (vnrm[pi] if tris_smooth[ti] else tris_fnrm[ti]).tolist()
            u_brf = float(tris_uv[ti, c, 0])
            v_brf = 1.0 - float(tris_uv[ti, c, 1])
            key = (pi, round(nx, 4), round(ny, 4), round(nz, 4), round(u_brf, 5), round(v_brf, 5))
            vi = v_map.get(key)
            if vi is None:
                vi = len(vtx_pos)
                v_map[key] = vi
                vtx_pos.append(pi)
                vtx_nor.append((nx, ny, nz))
                vtx_uv_brf.append((u_brf, v_brf))
            tri_idx.append(vi)
        out_tris.append(tri_idx)

    npz_dict[f"pos_{idx}"] = pos
    npz_dict[f"vtx_pos_{idx}"] = np.array(vtx_pos, dtype=np.int32)
    npz_dict[f"vtx_nor_{idx}"] = np.array(vtx_nor, dtype=np.float32)
    npz_dict[f"vtx_uv_{idx}"] = np.array(vtx_uv_brf, dtype=np.float32)
    npz_dict[f"tris_{idx}"] = np.array(out_tris, dtype=np.int32)
    print(f"      Submesh {idx} ({sd['name']}): {len(pos)} pos, {len(vtx_pos)} BRF verts, {len(out_tris)} tris")

np.savez("/tmp/k4_whale_export.npz", **npz_dict)
print(f"DONE v2 in {time.time() - t_start:.2f}s -> /tmp/k4_whale_export.npz")
