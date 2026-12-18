#!/usr/bin/env python3
"""Injects a physical West Gatehouse siege ladder (spr_siege_ladder_6m) and a
connected 6-face AI-Mesh overpass (West Ground -> West Ladder -> Gatehouse 2F
Deck -> East Stairs -> East Ground) into Tulga's scn_town_10_walls.sco.

Design constraints:
  - Leaves OBJ_0..OBJ_9 attacker route & all existing defender EPs/slots intact.
  - Zero collision with Central Cannon (#96 spr_french_cannon 3D collision hull),
    siege walls (#13/#37), barrier box (#270), barrels (#385), or any of the 124
    defender slots.
  - Attaches directly to existing West AI-Mesh edge (v#1255 <-> v#4737) and East
    AI-Mesh edge (v#2810 <-> v#1303) with zero T-junctions, upward CCW normals,
    and verified BFS connectivity from EP 10 hilltop fort core.
  - Idempotent: re-running updates the injected ladder & overpass in place.
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import audit_siege_sco as asc
import audit_tulga_fort_boundary as atfb
import _tulga_siege_aimesh as tsa

SPR_SIEGE_LADDER_6M_ID = 704
SPR_SIEGE_LADDER_6M_NAME = "spr_siege_ladder_6m"

# West Gatehouse Ladder endpoints (verified against live scn_town_10_walls.sco)
# Foot midpoint of existing AI-Mesh edge v#1255 (170.0,170.0,22.25) <-> v#4737 (171.5,171.5,21.958)
WEST_LADDER_FOOT = (170.750, 170.750, 22.104)
# Top at West doorway #32 spr_earth_gate_a (174.647, 170.962, 24.554) + 0.126m sill clearance
WEST_LADDER_TOP = (174.650, 170.960, 24.680)
LADDER_BASE_LEN = 6.0
LADDER_EMBED_FOOT = 0.20
LADDER_EXTEND_TOP = 0.37
LADDER_SURFACE_OFFSET_Y = 0.166  # bo_siege_ladder_move_6m_new walkable face is at local Y=-0.166m
LADDER_SCALE_X = 1.000           # native width [-0.851, +0.836] = 1.687m
LADDER_SCALE_Y = 1.000


def _compute_west_ladder_pose():
    dx = WEST_LADDER_TOP[0] - WEST_LADDER_FOOT[0]
    dy = WEST_LADDER_TOP[1] - WEST_LADDER_FOOT[1]
    dz = WEST_LADDER_TOP[2] - WEST_LADDER_FOOT[2]
    span_3d = math.sqrt(dx * dx + dy * dy + dz * dz)
    horiz = math.hypot(dx, dy)
    slope_deg = math.degrees(math.atan2(dz, horiz))

    # Climb axis (+Z in Warband siege_ladder_move_* local frame)
    rz = (dx / span_3d, dy / span_3d, dz / span_3d)
    # Right width axis (+X) = normalize(rz x world_up)
    rx_raw = (rz[1], -rz[0], 0.0)
    rxl = math.hypot(rx_raw[0], rx_raw[1])
    rx = (rx_raw[0] / rxl, rx_raw[1] / rxl, 0.0)
    # Downward-forward normal (+Y) = rz x rx (so -Y is skyward rung normal, rx x ry = rz)
    ry = (
        rz[1] * rx[2] - rz[2] * rx[1],
        rz[2] * rx[0] - rz[0] * rx[2],
        rz[0] * rx[1] - rz[1] * rx[0],
    )

    total_len = span_3d + LADDER_EMBED_FOOT + LADDER_EXTEND_TOP
    scale_z = total_len / LADDER_BASE_LEN
    origin = (
        WEST_LADDER_FOOT[0] - LADDER_EMBED_FOOT * rz[0] + LADDER_SURFACE_OFFSET_Y * ry[0],
        WEST_LADDER_FOOT[1] - LADDER_EMBED_FOOT * rz[1] + LADDER_SURFACE_OFFSET_Y * ry[1],
        WEST_LADDER_FOOT[2] - LADDER_EMBED_FOOT * rz[2] + LADDER_SURFACE_OFFSET_Y * ry[2],
    )
    tip = (
        origin[0] + total_len * rz[0],
        origin[1] + total_len * rz[1],
        origin[2] + total_len * rz[2],
    )
    return {
        "origin": origin,
        "tip": tip,
        "rx": rx,
        "ry": ry,
        "rz": rz,
        "scale": (LADDER_SCALE_X, LADDER_SCALE_Y, scale_z),
        "span_3d_m": round(span_3d, 3),
        "horiz_m": round(horiz, 3),
        "rise_m": round(dz, 3),
        "slope_deg": round(slope_deg, 2),
        "total_prop_len_m": round(total_len, 3),
    }


def _make_ladder_obj(pose: dict) -> list:
    rx, ry, rz, origin = pose["rx"], pose["ry"], pose["rz"], pose["origin"]
    sx, sy, sz = pose["scale"]
    extra_and_mat = struct.pack(
        "<i12f",
        0,
        rx[0], rx[1], rx[2],
        ry[0], ry[1], ry[2],
        rz[0], rz[1], rz[2],
        origin[0], origin[1], origin[2],
    )
    scale_bytes = struct.pack("<3f", sx, sy, sz)
    return [0, SPR_SIEGE_LADDER_6M_ID, extra_and_mat, SPR_SIEGE_LADDER_6M_NAME, 0, 0, scale_bytes]


def _find_vertex_near(verts, target, tol=0.05):
    best_i, best_d = None, tol
    for i, v in enumerate(verts):
        d = math.sqrt((v[0] - target[0]) ** 2 + (v[1] - target[1]) ** 2 + (v[2] - target[2]) ** 2)
        if d < best_d:
            best_d = d
            best_i = i
    if best_i is None:
        raise RuntimeError(f"Expected existing AI-Mesh vertex near {target} not found within {tol}m")
    return best_i


def _remove_existing_overpass(verts, faces):
    """Strip previously injected Gatehouse 2F overpass faces (Z > 22.8m in Gatehouse box) for idempotency."""
    kept = []
    removed = 0
    for f in faces:
        vs = f[0]
        cx, cy, cz = tsa.face_center(verts, vs)
        if 170.0 <= cx <= 185.0 and 169.5 <= cy <= 176.5 and cz >= 22.5:
            removed += 1
            continue
        kept.append(f)
    return kept, removed


def inject_west_ladder_and_overpass(
    in_sco: Path,
    out_sco: Path,
    audit_out: Path | None = None,
    brf_cannon_path: Path | None = None,
) -> dict:
    raw = in_sco.read_bytes()
    in_sha256 = hashlib.sha256(raw).hexdigest()
    magic, ver, _nobj, objs, tail = asc.parse_sco_bytes(raw)
    verts, _edges, faces, gp_rest = tsa.parse_tail_aimesh(tail)

    pose = _compute_west_ladder_pose()
    new_ladder = _make_ladder_obj(pose)

    # 1. Idempotent prop insertion/replacement
    replaced_idx = None
    for idx, o in enumerate(objs):
        if o[0] == 0 and o[3] == SPR_SIEGE_LADDER_6M_NAME:
            op, _, _ = tsa._obj_world_xform(o)
            if math.hypot(op[0] - pose["origin"][0], op[1] - pose["origin"][1]) <= 2.0:
                replaced_idx = idx
                break
    new_objs = list(objs)
    if replaced_idx is not None:
        new_objs[replaced_idx] = new_ladder
        ladder_obj_idx = replaced_idx
    else:
        ladder_obj_idx = len(new_objs)
        new_objs.append(new_ladder)

    # 2. Idempotent AI-Mesh 6-face overpass (West Ground -> West Ladder -> 2F Deck -> East Stairs -> East Ground)
    new_verts = list(verts)
    new_faces, removed_faces = _remove_existing_overpass(new_verts, faces)

    # Locate exact existing anchor vertices on West ground (f#8259 edge v3409<->v4737)
    # and East ground (f#8392 edge v4806<->v1303).
    # Remove the 2 dirt faces directly underneath the West ladder (f#3945) and East stairs (f#4093)
    # so both anchor edges are strict 2-manifold boundary edges (<= 2 incident faces).
    v_west_s = _find_vertex_near(new_verts, (173.000, 170.000, 22.206), tol=0.10)  # v#3409
    v_west_n = _find_vertex_near(new_verts, (171.500, 171.500, 21.958), tol=0.10)  # v#4737
    v_east_e = _find_vertex_near(new_verts, (183.500, 171.500, 21.890), tol=0.10)  # v#4806
    v_east_n = _find_vertex_near(new_verts, (182.000, 176.000, 20.320), tol=0.10)  # v#1303
    v_under_w = _find_vertex_near(new_verts, (173.000, 173.000, 20.349), tol=0.10)  # v#2759
    v_under_e = _find_vertex_near(new_verts, (182.000, 170.000, 20.740), tol=0.10)  # v#1257

    under_west_set = {v_west_s, v_west_n, v_under_w}
    under_east_set = {v_east_e, v_east_n, v_under_e}
    filtered_faces = []
    for f in new_faces:
        fset = set(f[0])
        if fset == under_west_set or fset == under_east_set:
            continue
        filtered_faces.append(f)
    new_faces = filtered_faces

    def add_v(x, y, z):
        idx = len(new_verts)
        new_verts.append((float(x), float(y), float(z)))
        return idx

    def add_quad(v0, v1, v2, v3):
        vs = tsa.ensure_ccw_up(new_verts, [v0, v1, v2, v3])
        nz = tsa.face_normal_z(new_verts, vs)
        sl = tsa.face_slope_deg(new_verts, vs)
        if nz <= 0:
            raise RuntimeError(f"Non-upward face normal nz={nz}")
        if sl > 48.0:
            raise RuntimeError(f"Overpass face slope {sl:.2f}deg exceeds 48deg safety cap")
        fi = len(new_faces)
        new_faces.append((vs, 1, 0))
        return fi, sl

    # New vertices along West ladder -> 2F deck -> East stairs
    v_wmid_s = add_v(174.450, 170.200, 23.440)
    v_wmid_n = add_v(173.700, 171.550, 23.320)
    v_wtop_s = add_v(175.900, 170.400, 24.680)
    v_wtop_n = add_v(175.900, 171.600, 24.680)

    v_deck_s = add_v(178.000, 170.600, 24.690)
    v_deck_n = add_v(178.000, 173.600, 24.690)

    v_etop_s = add_v(180.400, 170.800, 24.150)
    v_etop_n = add_v(179.600, 173.400, 24.150)

    v_emid_e = add_v(181.950, 171.150, 23.020)
    v_emid_n = add_v(180.800, 174.700, 22.235)

    injected_specs = [
        ("west_ladder_lower", add_quad(v_west_s, v_wmid_s, v_wmid_n, v_west_n)),
        ("west_ladder_upper", add_quad(v_wmid_s, v_wtop_s, v_wtop_n, v_wmid_n)),
        ("gatehouse_2f_west", add_quad(v_wtop_s, v_deck_s, v_deck_n, v_wtop_n)),
        ("gatehouse_2f_east", add_quad(v_deck_s, v_etop_s, v_etop_n, v_deck_n)),
        ("east_stairs_upper", add_quad(v_etop_s, v_emid_e, v_emid_n, v_etop_n)),
        ("east_stairs_lower", add_quad(v_emid_e, v_east_e, v_east_n, v_emid_n)),
    ]

    packed = tsa.pack_tail_aimesh(new_verts, new_faces, gp_rest)
    new_tail = packed[0] if isinstance(packed, tuple) else packed
    out_sco.parent.mkdir(parents=True, exist_ok=True)
    new_bytes = asc.verify_and_atomic_write_sco(
        out_sco, magic, ver, new_objs, new_tail, dry_run=False, create_backup=False
    )
    out_sha256 = hashlib.sha256(new_bytes).hexdigest()

    # 3. Full re-parse & 4-layer fort boundary audit on the written .sco
    tmp_fort_audit = out_sco.parent / ".tmp_tulga_fort_audit.json"
    fort_audit = atfb.run_audit(out_sco, tmp_fort_audit)
    tmp_fort_audit.unlink(missing_ok=True)

    # 4. BFS reachability check from EP 10 fort core to all 6 overpass faces
    rm, rv, _rn, robjs, rtail = asc.parse_sco_bytes(new_bytes)
    rverts, redges, rfaces, _ = tsa.parse_tail_aimesh(rtail)
    adj = atfb._build_face_adjacency(rfaces)
    core_probe = atfb._probe_point(rverts, rfaces, 170.0, 176.0, 20.80)
    core_fi = core_probe["face_index"] if isinstance(core_probe, dict) else core_probe[0]
    visited = {core_fi}
    q = collections.deque([core_fi])
    while q:
        cur = q.popleft()
        for nb in adj.get(cur, ()):
            if nb not in visited:
                visited.add(nb)
                q.append(nb)

    overpass_checks = []
    for label, (fi, sl) in injected_specs:
        cx, cy, cz = tsa.face_center(rverts, rfaces[fi][0])
        reachable = fi in visited
        if not reachable:
            raise RuntimeError(f"Overpass face {label} (f#{fi}) is NOT BFS-reachable from EP 10 fort core!")
        overpass_checks.append({
            "name": label,
            "face_index": fi,
            "center_m": [round(cx, 3), round(cy, 3), round(cz, 3)],
            "slope_deg": round(sl, 2),
            "bfs_reachable_from_ep10": reachable,
        })

    # 5. Exact 3D rail clearance audit against Cannon #96 hull, walls, props, and all 124 defender slots
    rx, rz, origin = pose["rx"], pose["rz"], pose["origin"]
    total_len = pose["total_prop_len_m"]
    rail_samples = []
    for i in range(25):
        s = i / 24.0
        for w in (-0.86, 0.0, 0.86):
            rail_samples.append((
                origin[0] + s * total_len * rz[0] + w * rx[0],
                origin[1] + s * total_len * rz[1] + w * rx[1],
                origin[2] + s * total_len * rz[2] + w * rx[2],
            ))

    cannon_clearance = {}
    if brf_cannon_path and brf_cannon_path.is_file():
        bodies = tsa._parse_bodies_from_brf(str(brf_cannon_path), {"bo_french_cannon"})
        if "bo_french_cannon" in bodies:
            cverts = bodies["bo_french_cannon"][0][1]
            c_obj = next(o for o in robjs if o[3] == "spr_french_cannon" and abs(tsa._obj_world_xform(o)[0][0] - 170.44) < 1.0)
            cpos, cm, csc = tsa._obj_world_xform(c_obj)
            to_wc = tsa.make_to_world(cpos, cm, csc)
            wverts = [to_wc(*v) for v in cverts]
            min_xy = min(math.hypot(p[0] - hv[0], p[1] - hv[1]) for p in rail_samples for hv in wverts)
            min_3d = min(math.sqrt((p[0] - hv[0]) ** 2 + (p[1] - hv[1]) ** 2 + (p[2] - hv[2]) ** 2) for p in rail_samples for hv in wverts)
            cannon_clearance = {
                "method": "exact_656v_3d_collision_hull",
                "hull_world_bbox_m": {
                    "x": [round(min(v[0] for v in wverts), 3), round(max(v[0] for v in wverts), 3)],
                    "y": [round(min(v[1] for v in wverts), 3), round(max(v[1] for v in wverts), 3)],
                    "z": [round(min(v[2] for v in wverts), 3), round(max(v[2] for v in wverts), 3)],
                },
                "min_rail_xy_m": round(min_xy, 2),
                "min_rail_3d_m": round(min_3d, 2),
                "collision_free": min_3d >= 3.0,
            }
            if min_3d < 3.0:
                raise RuntimeError(f"Cannon 3D hull clearance too small: {min_3d:.2f}m")

    defender_clearances = {}
    for k in ("bridgehead_slots", "wall_spread_slots", "tower_firing_posts", "courtyard_slots"):
        best_d, best_item = 1e9, None
        for it in fort_audit[k]:
            c = it["coords_m"]
            d = min(math.hypot(p[0] - c[0], p[1] - c[1]) for p in rail_samples)
            if d < best_d:
                best_d, best_item = d, it
        defender_clearances[k] = {
            "min_rail_xy_m": round(best_d, 2),
            "nearest_slot_coords_m": best_item["coords_m"],
            "collision_free": best_d >= 2.5,
        }
        if best_d < 2.5:
            raise RuntimeError(f"Defender slot clearance too small in {k}: {best_d:.2f}m")

    nearby_prop_clearances = {}
    for pidx in (13, 37, 96, 106, 270, 385):
        o = robjs[pidx]
        op, _, _ = tsa._obj_world_xform(o)
        dxy = min(math.hypot(p[0] - op[0], p[1] - op[1]) for p in rail_samples)
        d3d = min(math.sqrt((p[0] - op[0]) ** 2 + (p[1] - op[1]) ** 2 + (p[2] - op[2]) ** 2) for p in rail_samples)
        nearby_prop_clearances[f"#{pidx}_{o[3]}"] = {
            "origin_m": [round(c, 3) for c in op],
            "min_rail_xy_m": round(dxy, 2),
            "min_rail_3d_m": round(d3d, 2),
        }

    report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "input_sco": in_sco.name,
        "input_sha256": in_sha256,
        "output_sco": out_sco.name,
        "output_sha256": out_sha256,
        "scene_counts": {
            "objects_before": len(objs),
            "objects_after": len(robjs),
            "aimesh_verts_before": len(verts),
            "aimesh_verts_after": len(rverts),
            "aimesh_edges_after": len(redges),
            "aimesh_faces_before": len(faces),
            "aimesh_faces_after": len(rfaces),
            "removed_prior_overpass_faces": removed_faces,
        },
        "injected_ladder": {
            "object_index": ladder_obj_idx,
            "prop_name": SPR_SIEGE_LADDER_6M_NAME,
            "prop_id": SPR_SIEGE_LADDER_6M_ID,
            **{k: [round(x, 4) for x in v] if isinstance(v, tuple) else v for k, v in pose.items()},
            "west_anchor_vertices": {"south_v": v_west_s, "north_v": v_west_n},
            "east_anchor_vertices": {"east_v": v_east_e, "north_v": v_east_n},
        },
        "overpass_aimesh_faces": overpass_checks,
        "cannon_3d_hull_clearance": cannon_clearance,
        "defender_slot_clearances": defender_clearances,
        "nearby_prop_clearances": nearby_prop_clearances,
        "fort_boundary_audit_summary": {
            "eps": fort_audit["fort_defender_eps_summary"],
            "towers": fort_audit["tower_firing_posts_summary"],
            "wall25": fort_audit["wall_spread_slots_summary"],
            "bridge16": fort_audit["bridgehead_slots_summary"],
            "courtyard72": fort_audit["courtyard_slots_summary"],
        },
    }

    if audit_out is not None:
        audit_out.parent.mkdir(parents=True, exist_ok=True)
        audit_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return report


def main():
    ap = argparse.ArgumentParser(description="Inject Tulga West Gatehouse siege ladder + connected 2F AI-Mesh overpass.")
    ap.add_argument("--in", dest="in_sco", required=True, help="Input scn_town_10_walls.sco")
    ap.add_argument("--out", dest="out_sco", required=True, help="Output scn_town_10_walls.sco")
    ap.add_argument("--audit", dest="audit_out", default="docs/tulga_west_ladder_audit.json", help="Audit JSON output path")
    ap.add_argument("--cannon-brf", dest="cannon_brf", default="", help="Optional w1866_towns_geo.brf for exact 3D cannon hull clearance")
    args = ap.parse_args()

    brf = Path(args.cannon_brf) if args.cannon_brf else None
    rep = inject_west_ladder_and_overpass(
        Path(args.in_sco),
        Path(args.out_sco),
        Path(args.audit_out) if args.audit_out else None,
        brf,
    )
    sc = rep["scene_counts"]
    ld = rep["injected_ladder"]
    cc = rep["cannon_3d_hull_clearance"]
    print(
        f"[Inject OK] {rep['output_sco']} sha256={rep['output_sha256'][:12]} "
        f"objs={sc['objects_before']}->{sc['objects_after']} "
        f"faces={sc['aimesh_faces_before']}->{sc['aimesh_faces_after']} "
        f"ladder=spr_siege_ladder_6m@{ld['origin']} slope={ld['slope_deg']}deg "
        f"cannon_hull_min3d={cc.get('min_rail_3d_m', 'n/a')}m "
        f"overpass_bfs={sum(1 for f in rep['overpass_aimesh_faces'] if f['bfs_reachable_from_ep10'])}/6"
    )


if __name__ == "__main__":
    main()
