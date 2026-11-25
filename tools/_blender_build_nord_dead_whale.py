#!/usr/bin/env python3
"""
Headless Blender 4.0 procedural generator for `nord_dead_whale` (29.37m Stranded Dead Sperm Whale for Nord Coastal Town).
Features:
  - 29.37m full-scale stranded sperm whale body.
  - Head crushing crater depression (Y ~ 7.5 to 9.5).
  - Deep continuous gaping laceration slash wound extending from the head crater down along the left flank to the left flipper base (Y ~ 1.8 to 8.5).
  - Exposed raw crimson muscle, striated muscle walls, exposed rib bones, and visceral internal organs (stomach/intestines loops & arterial blood pools).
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
# 1. 29.37m Dead Whale Spine & Morphology
# ==============================================================================
def spine_transform(s: float):
    """s in [0, 1]: s=0.0 at caudal peduncle end (Y=-12.0), s=1.0 at snout prow (Y=+14.5). Total length ~26.5m body + flukes ~29.37m."""
    y = -12.0 + s * 26.5
    cx = 0.16 * math.sin((s - 0.45) * 2.8) + 0.20 * ((1.0 - s) ** 2.2)
    if s >= 0.60:
        t_head = (s - 0.60) / 0.40
        h_rad = 2.45 * (1.0 - 0.50 * (t_head ** 1.4))
        w_rad = 2.25 * (1.0 - 0.55 * (t_head ** 1.5))
    else:
        t_tail = s / 0.60
        h_rad = 0.42 + 2.03 * (t_tail ** 0.82)
        w_rad = 0.32 * + 1.93 * (t_tail ** 0.90)

    roll_deg = 5.0 + 22.0 * smoothstep(0.08, 0.55, s)
    roll = math.radians(roll_deg)
    cz = DECK_Z + max(0.35, h_rad * 0.82 * math.cos(roll) + w_rad * 0.40 * math.sin(roll))
    return cx, y, cz, w_rad, h_rad, roll

def eval_whale_body_point(s: float, theta: float):
    cx, y, cz, w_rad, h_rad, roll = spine_transform(s)
    boxiness = smoothstep(0.58, 0.82, s)
    keel = smoothstep(0.45, 0.12, s)

    st = math.sin(theta)
    ct = math.cos(theta)

    exp_head = 3.0
    denom_h = (abs(st) ** exp_head + abs(ct) ** exp_head) ** (1.0 / exp_head) or 1.0
    xh = (st / denom_h) * w_rad
    zh = (ct / denom_h) * h_rad
    if ct < 0.0:
        xh *= (0.72 + 0.28 * (1.0 + ct))

    xt = st * w_rad * (1.0 - 0.28 * keel * (ct * ct))
    zt = ct * h_rad * (1.0 + 0.18 * keel * (abs(ct) ** 1.5))

    lx = xh * boxiness + xt * (1.0 - boxiness)
    lz = zh * boxiness + zt * (1.0 - boxiness)

    # Snout prow
    if s > 0.93:
        u_cap = (s - 0.93) / 0.07
        cap_scale = math.sqrt(max(0.02, 1.0 - (u_cap ** 2.6)))
        lx *= cap_scale
        lz *= cap_scale
        y += 0.50 * smoothstep(-0.35, 0.65, ct) * math.sin(u_cap * math.pi * 0.5)

    # HEAD CRUSHING DEPRESSION CRATER (Y ~ 7.5 to 9.5, s ~ 0.73 to 0.82, theta near top/left dorsal crown)
    crater_s = math.exp(-(((s - 0.775) / 0.045) ** 2))
    crater_t = math.exp(-(((theta + 0.45) / 0.52) ** 2))
    crater_depth = crater_s * crater_t
    if crater_depth > 0.005:
        # Deep crushing depression in head case
        indent = 0.85 * crater_depth
        lz -= indent * 0.90
        lx -= indent * 0.45

    # LONG CONTINUOUS SLASH LACERATION WOUND (Extending from Head Crater s ~ 0.78 down to Left Flipper s ~ 0.52)
    # Theta trajectory goes along left dorsal flank (theta ~ -1.65 to -1.25)
    s_wound = smoothstep(0.50, 0.55, s) * smoothstep(0.80, 0.74, s)
    t_center = -1.55 + 0.35 * ((s - 0.50) / 0.30)
    th_wound = math.exp(-(((theta - t_center) / 0.38) ** 2))
    
    cut_mask = s_wound * th_wound

    w_blubber = 0.0
    w_muscle = 0.0
    w_organ = 0.0
    if cut_mask > 0.001:
        depth_t = smoothstep(0.04, 0.85, cut_mask)
        inward = 0.48 * depth_t
        w_blubber = smoothstep(0.03, 0.18, cut_mask)
        w_muscle = smoothstep(0.18, 0.75, cut_mask)
        w_organ = smoothstep(0.75, 0.95, cut_mask)
        
        if w_muscle > 0.01:
            rib_wave = -0.05 * (math.cos((s - 0.50) * math.pi * 2.0 / 0.04) ** 2)
            inward -= rib_wave * w_muscle
            
        rad_n = math.hypot(lx, lz) or 1.0
        lx -= (lx / rad_n) * inward
        lz -= (lz / rad_n) * inward

    cr, sr = math.cos(roll), math.sin(roll)
    wx = cx + lx * cr + lz * sr
    wz = cz - lx * sr + lz * cr
    wy = y

    if wz < DECK_Z + 0.40:
        squash = smoothstep(DECK_Z + 0.40, DECK_Z - 0.30, wz)
        wz = max(DECK_Z + 0.015, wz * (1.0 - 0.68 * squash) + (DECK_Z + 0.02) * (0.68 * squash))
        lat_sign = -1.0 if (wx - cx) < 0.0 else 1.0
        wx += lat_sign * 0.32 * squash

    return Vector((wx, wy, wz)), max(w_blubber, crater_depth * 0.6), max(w_muscle, crater_depth * 0.8), w_organ

# ==============================================================================
# 2. Build Submesh 0: Whale Body
# ==============================================================================
def build_submesh_body():
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    f_mat = bm.faces.layers.int.new("mat_id")
    v_blub = bm.verts.layers.float.new("w_blub")
    v_musc = bm.verts.layers.float.new("w_musc")
    v_org = bm.verts.layers.float.new("w_org")

    NU, NV = 160, 96
    THETA_SEAM = 2.15
    grid = []
    for iu in range(NU):
        s = iu / (NU - 1)
        row = []
        for iv in range(NV):
            th = THETA_SEAM + (iv / NV) * (2.0 * math.pi)
            if th > math.pi:
                th -= 2.0 * math.pi
            co, wb, wm, wo = eval_whale_body_point(s, th)
            v = bm.verts.new(co)
            v[v_blub] = wb
            v[v_musc] = wm
            v[v_org] = wo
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

    # Tail Caps
    for end_iu, u_uv, flip in ((0, 0.015, True), (NU - 1, 0.985, False)):
        ring = grid[end_iu]
        ctr_co = sum((v.co for v in ring), Vector((0, 0, 0))) / len(ring)
        ctr_co.y += 0.12 if end_iu == NU - 1 else -0.24
        vc = bm.verts.new(ctr_co)
        vc[v_blub], vc[v_musc], vc[v_org] = 0.0, 0.0, 0.0
        for iv in range(NV):
            iv1 = (iv + 1) % NV
            tri = (vc, ring[iv1], ring[iv]) if flip else (vc, ring[iv], ring[iv1])
            f = bm.faces.new(tri)
            f.smooth = True
            f[f_mat] = 0
            for lp in f.loops:
                lp[uv_lay].uv = (u_uv, 0.57)

    # Tail Flukes
    FNU, FNV = 38, 24
    fluke_grid = []
    ped_x, _, ped_z, _, _, _ = spine_transform(0.02)
    for ispan in range(FNU):
        sp = -1.0 + 2.0 * (ispan / (FNU - 1))
        ab = abs(sp)
        x_fl = ped_x + sp * 3.6
        y_lead = -11.2 - 2.5 * (ab ** 1.3)
        notch = 0.65 * math.exp(-((sp / 0.085) ** 2))
        y_trail = -14.2 - 0.85 * (ab ** 1.5) + notch
        chord = max(0.28, y_lead - y_trail)
        thick = 0.28 * ((1.0 - ab ** 1.4) ** 0.85) + 0.028
        z_base = max(DECK_Z + 0.05, ped_z * (1.0 - 0.72 * (ab ** 0.85)) + (DECK_Z + 0.07) * (0.72 * (ab ** 0.85)))
        frow = []
        for iv in range(FNV):
            ang = (iv / FNV) * 2.0 * math.pi
            c_t = 0.5 * (1.0 - math.cos(ang))
            foil = math.sin(ang) * (1.0 - 0.55 * c_t) * thick
            v = bm.verts.new(Vector((x_fl, y_lead - c_t * chord, max(DECK_Z + 0.015, z_base + foil))))
            v[v_blub], v[v_musc], v[v_org] = 0.0, 0.0, 0.0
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

    # Pectoral Flippers
    def add_flipper(base_co: Vector, axis_len: Vector, axis_chord: Vector, length: float, max_chord: float, u_box):
        axis_len = axis_len.normalized()
        axis_chord = (axis_chord - axis_len * axis_chord.dot(axis_len)).normalized()
        axis_thk = axis_len.cross(axis_chord).normalized()
        PNL, PNC = 22, 18
        pgrid = []
        for il in range(PNL):
            t = il / (PNL - 1)
            chord = max_chord * (0.62 + 0.58 * math.sin(t * math.pi * 0.82)) * math.sqrt(max(0.02, 1.0 - (t ** 2.8)))
            thk = 0.24 * (1.0 - 0.70 * t) * math.sqrt(max(0.02, 1.0 - (t ** 2.6)))
            sweep = -0.24 * (t ** 1.6)
            prow = []
            for ic in range(PNC):
                ang = (ic / PNC) * 2.0 * math.pi
                pt = base_co + axis_len * (t * length) + axis_chord * (math.cos(ang) * 0.5 * chord + sweep) + axis_thk * (math.sin(ang) * thk)
                pt.z = max(DECK_Z + 0.02, pt.z)
                vv = bm.verts.new(pt)
                vv[v_blub], vv[v_musc], vv[v_org] = 0.0, 0.0, 0.0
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

    left_flip_base, _, _, _ = eval_whale_body_point(0.52, -1.48)
    add_flipper(left_flip_base + Vector((0.2, 0.0, -0.1)), Vector((-0.76, -0.34, 0.55)), Vector((-0.12, -0.88, -0.45)), 2.85, 1.25, (0.63, 0.81))
    right_flip_base, _, _, _ = eval_whale_body_point(0.52, +1.25)
    add_flipper(right_flip_base + Vector((-0.2, 0.0, 0.04)), Vector((0.88, -0.42, -0.22)), Vector((0.18, -0.88, 0.42)), 2.50, 1.15, (0.82, 0.98))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("NordWhaleBodyMesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("NordWhaleBody", me)
    bpy.context.scene.collection.objects.link(obj)
    return obj

print("Building Nord Dead Whale geometry...")
body_obj = build_submesh_body()
print("Built Nord Dead Whale Body submesh!")

bpy.ops.wm.save_as_mainfile(filepath="/tmp/nord_dead_whale.blend")
print("Saved /tmp/nord_dead_whale.blend!")
