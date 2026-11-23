#!/usr/bin/env python3
"""
Blender Headless Exporter for K3 Brass Clockwork Flame-Core Steed (T3 & T4 variants).
Loads `tools/prototypes/k3_brass_flame_clockwork_steed_v2.blend`, removes the static solid
placeholder flame cones (so the live Warband `psys_k3_brass_furnace_fire` burns cleanly inside
the real pitch-black charred iron hearth and goes completely dark when dead!), applies
hard-surface EdgeSplit modifiers, projects crisp box-mapped UVs into a 3x2 2048x2048 metallic
atlas per material, optionally adds T4 reinforced brass crest/exhaust armor, and exports
compact JSON mesh data ready for Warband `skel_horse` BRF packing.
"""

import json
import math
import pathlib
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

LAB_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab")
PROTO_DIR = LAB_DIR / "tools" / "prototypes"
BLEND_PATH = PROTO_DIR / "k3_brass_flame_clockwork_steed_v2.blend"

# 3 columns x 2 rows tile atlas mapping:
# Row 0 (v in [0.02, 0.48]): 0=brass, 1=iron, 2=copper
# Row 1 (v in [0.52, 0.98]): 3=steel, 4=leather, 5=hearth (pitch-black charred iron!)
OBJ_TO_TILE = {
    "k3_steed_brass": (0, 0),
    "k3_steed_iron": (1, 0),
    "k3_steed_copper": (2, 0),
    "k3_steed_steel": (0, 1),
    "k3_steed_leather": (1, 1),
    "k3_steed_hearth": (2, 1),
}


def box_project_uv(p: Vector, n: Vector, tile_col: int, tile_row: int):
    """Crisp tri-planar box projection mapped strictly inside the assigned 3x2 atlas tile."""
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    scale = 2.4
    if ax >= ay and ax >= az:
        u_raw, v_raw = p.y * scale, p.z * scale
    elif ay >= ax and ay >= az:
        u_raw, v_raw = p.x * scale, p.z * scale
    else:
        u_raw, v_raw = p.x * scale, p.y * scale
    u_frac = (u_raw % 1.0)
    v_frac = (v_raw % 1.0)
    # Inset margin prevents mipmap bleeding across atlas tiles!
    pad = 0.04
    u_tile = (tile_col + pad + u_frac * (1.0 - 2.0 * pad)) / 3.0
    v_tile = (tile_row + pad + v_frac * (1.0 - 2.0 * pad)) / 2.0
    return (round(u_tile, 5), round(1.0 - v_tile, 5))


def add_t4_heavy_crest_and_vents(obj_brass, obj_copper):
    """Add T4 Tombstone Heavy Cavalry armor accents (reinforced brass brow crest & dual flue pipes)."""
    bm_b = bmesh.new()
    bm_b.from_mesh(obj_brass.data)
    # Riveted forehead war-crest fin along nasal ridge
    mat_crest = (
        Matrix.Translation(Vector((0.0, 1.18, 2.01)))
        @ Euler((0.46, 0, 0), "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((0.032, 0.28, 0.085, 1.0))
    )
    bmesh.ops.create_cube(bm_b, size=1.0, matrix=mat_crest)
    # Heavy brass cheek brow horns / guards
    for side in (-1, 1):
        mat_g = (
            Matrix.Translation(Vector((side * 0.115, 1.09, 1.98)))
            @ Euler((0.35, side * 0.25, 0), "XYZ").to_matrix().to_4x4()
            @ Matrix.Diagonal((0.025, 0.16, 0.045, 1.0))
        )
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=mat_g)
    bm_b.normal_update()
    bm_b.to_mesh(obj_brass.data)
    bm_b.free()

    bm_c = bmesh.new()
    bm_c.from_mesh(obj_copper.data)
    # Twin copper side furnace exhaust stacks swept aft behind chest (strictly clear of rider!)
    for side in (-1, 1):
        p1 = Vector((side * 0.21, 0.42, 1.28))
        p2 = Vector((side * 0.24, 0.34, 1.54))
        diff = p2 - p1
        q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        mat_p = Matrix.Translation((p1 + p2) * 0.5) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=10, radius1=0.026, radius2=0.022, depth=diff.length, matrix=mat_p)
    bm_c.normal_update()
    bm_c.to_mesh(obj_copper.data)
    bm_c.free()


def export_variant(out_json: pathlib.Path, is_t4: bool = False):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))

    # Remove studio objects and static flame geometry (live fire comes from psys_k3_brass_furnace_fire
    # so when horse dies the interior is genuinely pitch-black cold hearth iron!)
    # Keep dark eye/lantern glass inside k3_steed_hearth!
    # Add solid dark-amber eye lenses & glass lantern core into copper/brass so eyes & tail lantern
    # are never hollow when static flame placeholder (`k3_steed_fire`) is omitted!
    bm_eye = bmesh.new()
    bm_eye.from_mesh(bpy.data.objects["k3_steed_copper"].data)
    for side in (-1, 1):
        bmesh.ops.create_uvsphere(bm_eye, u_segments=8, v_segments=5, radius=0.025, matrix=Matrix.Translation(Vector((side * 0.095, 1.11, 1.94))))
    bmesh.ops.create_cone(
        bm_eye, cap_ends=True, cap_tris=False, segments=10, radius1=0.042, radius2=0.042, depth=0.15,
        matrix=Matrix.Translation(Vector((0.0, -0.98, 1.105))),
    )
    bm_eye.normal_update()
    bm_eye.to_mesh(bpy.data.objects["k3_steed_copper"].data)
    bm_eye.free()

    if is_t4:
        add_t4_heavy_crest_and_vents(bpy.data.objects["k3_steed_brass"], bpy.data.objects["k3_steed_copper"])

    depsgraph = bpy.context.evaluated_depsgraph_get()

    pos_list = []
    pos_map = {}  # quantized (x,y,z) -> pos_idx (for shared welded vertex positions on Warband skinning!)
    vtx_pos = []
    vtx_nor = []
    vtx_uv = []
    vtx_col = []
    vtx_map = {}  # (p_idx, qn, quv, col) -> vid (deduplicates shared verts, keeping vtx << 65535!)
    tris = []

    def get_pos_idx(p: Vector) -> int:
        key = (round(p.x, 4), round(p.y, 4), round(p.z, 4))
        idx = pos_map.get(key)
        if idx is None:
            idx = len(pos_list)
            pos_map[key] = idx
            pos_list.append([round(p.x, 5), round(p.y, 5), round(p.z, 5)])
        return idx

    # Apply smart decimation before EdgeSplit so Warband polycount stays crisp (~14k tris, << 65535 verts)
    # while preserving all gears, spiral mainspring, ball bearings, chains, legs, and skull silhouette!
    DECIMATE_RATIO = {
        "k3_steed_brass": 0.24,
        "k3_steed_iron": 0.24,
        "k3_steed_copper": 0.26,
        "k3_steed_steel": 0.25,
        "k3_steed_leather": 0.50,
        "k3_steed_hearth": 0.50,
    }
    for obj_name, ratio in DECIMATE_RATIO.items():
        obj = bpy.data.objects.get(obj_name)
        if obj is None:
            continue
        # Insert Decimate BEFORE EdgeSplit so silhouette welds cleanly first
        dec = obj.modifiers.new(name="WarbandLOD", type="DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = ratio
        dec.use_collapse_triangulate = True
        # Move WarbandLOD above EdgeSplit
        with bpy.context.temp_override(object=obj):
            try:
                bpy.ops.object.modifier_move_to_index(modifier="WarbandLOD", index=0)
            except Exception:
                pass
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()

    for obj_name, (tc, tr) in OBJ_TO_TILE.items():
        obj = bpy.data.objects.get(obj_name)
        if obj is None:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        me = eval_obj.to_mesh()

        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        bm.faces.ensure_lookup_table()

        for face in bm.faces:
            fn = face.normal.normalized()
            f_vids = []
            for loop in face.loops:
                co = loop.vert.co
                p_idx = get_pos_idx(co)
                vn = loop.vert.normal.normalized() if loop.vert.normal.length > 1e-4 else fn
                uv = box_project_uv(co, fn, tc, tr)
                if obj_name == "k3_steed_hearth":
                    ao = 0.25
                else:
                    ao = min(1.0, max(0.68, 0.72 + 0.28 * (co.z / 2.0)))
                c8 = int(255 * ao)
                col = 0xFF000000 | (c8 << 16) | (c8 << 8) | c8
                qn = (round(vn.x, 2), round(vn.y, 2), round(vn.z, 2))
                quv = (round(uv[0], 3), round(uv[1], 3))
                vkey = (p_idx, qn, quv, col)
                vid = vtx_map.get(vkey)
                if vid is None:
                    vid = len(vtx_pos)
                    vtx_map[vkey] = vid
                    vtx_pos.append(p_idx)
                    vtx_nor.append([round(vn.x, 4), round(vn.y, 4), round(vn.z, 4)])
                    vtx_uv.append([uv[0], uv[1]])
                    vtx_col.append(col)
                f_vids.append(vid)
            if len({f_vids[0], f_vids[1], f_vids[2]}) == 3:
                tris.append([f_vids[0], f_vids[1], f_vids[2]])

        bm.free()
        eval_obj.to_mesh_clear()

    data = {
        "pos": pos_list,
        "vtx_pos": vtx_pos,
        "vtx_nor": vtx_nor,
        "vtx_uv": vtx_uv,
        "vtx_col": vtx_col,
        "tris": tris,
    }
    out_json.write_text(json.dumps(data), encoding="utf-8")
    xs = [p[0] for p in pos_list]
    ys = [p[1] for p in pos_list]
    zs = [p[2] for p in pos_list]
    print(
        f"Exported {out_json.name}: pos={len(pos_list)}, vtx={len(vtx_pos)}, tris={len(tris)}, "
        f"X=[{min(xs):.3f},{max(xs):.3f}] Y=[{min(ys):.3f},{max(ys):.3f}] Z=[{min(zs):.3f},{max(zs):.3f}]"
    )


if __name__ == "__main__":
    export_variant(PROTO_DIR / "k3_brass_steed_t3.json", is_t4=False)
    export_variant(PROTO_DIR / "k3_brass_steed_t4.json", is_t4=True)
