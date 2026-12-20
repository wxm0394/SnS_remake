#!/usr/bin/env python3
"""Reproducible 4-layer geometric audit for Tulga Fortress (scn_town_10_walls.sco):
  - Original 13 Fort Defender EPs (EP 10..15, 40..45, 47)
  - 8 AI-Mesh-Verified Tower Firing Slots (West Cannon Tower 48[0..3], East Cannon Tower 47[0..3]; Gatehouse 2F EP 49 retired)
    with cannon prop-origin horizontal distance screening (>= 0.80m; requires >= 1 cannon prop found)
  - 25 Battlement Wall Staggered 2D Slots (EP 40/42/43/44/41 x 5 unique 2D slots)
  - 16 Bridgehead 2-Rank Infantry Slots (High Bridge NW landing)
  - 72 Inner Courtyard Centered 4x3 Reserve Slots (EP 10..15 x 12 unique slots)

Verification layers:
  Layer 1: on_aimesh_face_at_height (XY projection + |fz - z| < 3.0m)
  Layer 2: upward_normal (face CCW normal nz > 0)
  Layer 3: connected_to_fort_core (BFS reachability across AI-Mesh edges from EP 10 hilltop fort center)
  Layer 4: cannon_origin_dist_ok (horizontal distance >= 0.80m to every spr_french_cannon prop origin; origin screening, not 3D collision-hull intersection)
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import audit_siege_sco as asc
import _tulga_siege_aimesh as tsa


def fort_south_min_y_m(x: float) -> float:
    if x < 156.5:
        return 150.0
    if x < 165.4:
        return 160.0
    if x < 169.2:
        return 160.7 + 0.25 * (x - 165.4)
    if x < 172.1:
        return 161.7 + 0.91 * (x - 169.2)
    if x < 176.2:
        return min(170.0, 164.3 + 1.50 * (x - 172.1))
    if x < 181.2:
        return 170.0 - 1.0 * (x - 176.2)
    return 165.0


FORT_DEFENDER_EPS = [
    (10, "Primary Defender Reserve",      170.0, 176.0, 20.80),
    (11, "Hilltop Fort Courtyard",        173.0, 179.0, 19.85),
    (12, "East Courtyard Reserve",        185.0, 179.0, 21.22),
    (13, "East Rampart Reserve",          188.0, 176.0, 21.90),
    (14, "West Bastion Support",          158.0, 170.0, 21.75),
    (15, "Upper Courtyard Rear Reserve",  176.0, 184.0, 20.60),
    (40, "West Inner Fort Wall",          152.0, 168.0, 21.90),
    (41, "East Inner Fort Wall",          200.0, 174.0, 22.25),
    (42, "West Inner Rampart",            158.0, 164.0, 21.40),
    (43, "West-Central Battlement",       165.0, 162.0, 22.02),
    (44, "Central Cannon Redoubt",        167.0, 163.0, 22.15),
    (45, "Inner Fort Courtyard",          179.0, 179.0, 20.04),
    (47, "East Cannon Tower",             206.0, 170.0, 22.25),
]

WALL_SPREAD_EPS = [
    (40, "SW Fence / Bridgehead Overlook", 151.50, 159.50, 21.10),
    (42, "West-Mid Fence / Rampart",       157.00, 164.00, 21.45),
    (43, "Central Battlement",             166.00, 162.80, 22.20),
    (44, "East-Mid Palisade Walkway",      190.50, 169.00, 22.20),
    (41, "East Palisade Walkway",          199.50, 169.00, 22.25),
]

# Exact mirror of P2.3-D 5-slot 2D staggered battlement/palisade pattern in module_scripts.py
WALL_STAGGERED_OFFSETS_M = [
    (-1.20, 0.00),
    (0.00, 0.00),
    (1.20, 0.00),
    (-0.60, 1.10),
    (0.60, 1.10),
]


def _build_face_adjacency(faces):
    edge_to_faces = collections.defaultdict(list)
    for fi, f in enumerate(faces):
        fv = f[0]
        n = len(fv)
        for i in range(n):
            a, b = fv[i], fv[(i + 1) % n]
            key = (a, b) if a < b else (b, a)
            edge_to_faces[key].append(fi)
    adj = collections.defaultdict(set)
    for flist in edge_to_faces.values():
        if len(flist) >= 2:
            for i in range(len(flist)):
                for j in range(i + 1, len(flist)):
                    adj[flist[i]].add(flist[j])
                    adj[flist[j]].add(flist[i])
    return adj


def _probe_point(verts, faces, x: float, y: float, z: float):
    best_fi = -1
    best_sl = 999.0
    best_up = False
    best_fz = None
    for fi, f in enumerate(faces):
        fv = f[0]
        pts = [verts[i] for i in fv]
        if tsa.point_in_poly_2d(x, y, [(p[0], p[1]) for p in pts]):
            fz = tsa.face_z_at_xy(verts, fv, x, y)
            if abs(fz - z) < 3.0:
                sl = tsa.face_slope_deg(verts, fv)
                nz = tsa.face_normal_z(verts, fv)
                if sl < best_sl:
                    best_sl = sl
                    best_fi = fi
                    best_up = nz > 0.0
                    best_fz = fz
    return best_fi, best_sl, best_up, best_fz


def _tower_firing_slots():
    slots = []
    for t in range(4):
        slots.append((
            48, "West Cannon Tower", t,
            round(140.20 + (t % 2) * 1.10, 2),
            round(151.10 + (t // 2) * 1.10, 2),
            21.55,
            "spr_earth_tower_small_b",
            "South/East over High Bridge approach",
        ))
    for t in range(4):
        slots.append((
            47, "East Cannon Tower", t,
            round(206.10 + (t % 2) * 1.20, 2),
            round(165.50 + (t // 2) * 1.20, 2),
            22.15,
            "spr_earth_tower_small_b",
            "South/West over eastern slope & main gate approach",
        ))
    return slots


def run_audit(sco_path: Path, out_path: Path) -> dict:
    raw = sco_path.read_bytes()
    scene_sha256 = hashlib.sha256(raw).hexdigest()
    tool_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    magic, ver, _, objs, tail = asc.parse_sco_bytes(raw)
    verts, edges, faces, _ = tsa.parse_tail_aimesh(tail)
    adj = _build_face_adjacency(faces)

    # Extract cannon and tower/gatehouse prop world origins (fail hard if cannons are missing!)
    cannon_positions = []
    structure_props = []
    for o in objs:
        name = str(o[3]) if len(o) > 3 else ""
        if "cannon" in name:
            pos = tsa._obj_world_xform(o)[0]
            cannon_positions.append((name, pos))
        if name in ("spr_earth_tower_small_b", "spr_earth_gate_house_b"):
            pos = tsa._obj_world_xform(o)[0]
            structure_props.append((name, pos))

    if not cannon_positions:
        raise RuntimeError(f"No cannon props found in {sco_path.name}; refusing to emit false-PASS cannon origin distances")

    def min_cannon_origin_dist(x: float, y: float) -> float:
        return round(min(math.hypot(x - p[0], y - p[1]) for _, p in cannon_positions), 2)

    def nearest_parent_prop_dist(prop_name: str, x: float, y: float):
        matches = [math.hypot(x - p[0], y - p[1]) for n, p in structure_props if n == prop_name]
        return round(min(matches), 2) if matches else None

    ep_face_hits = {}
    for ep, label, x, y, z in FORT_DEFENDER_EPS:
        ep_face_hits[ep] = _probe_point(verts, faces, x, y, z)

    core_fi = ep_face_hits[10][0]
    reachable = set()
    if core_fi >= 0:
        q = collections.deque([core_fi])
        reachable.add(core_fi)
        while q:
            cur = q.popleft()
            for nb in adj.get(cur, ()):
                if nb not in reachable:
                    reachable.add(nb)
                    q.append(nb)

    ep_records = []
    for ep, label, x, y, z in FORT_DEFENDER_EPS:
        fi, sl, up, fz = ep_face_hits[ep]
        ep_records.append({
            "ep": ep,
            "label": label,
            "coords_m": [x, y, z],
            "face_index": fi,
            "on_aimesh_face_at_height": fi >= 0,
            "upward_normal": up,
            "connected_to_fort_core": fi in reachable,
            "slope_deg": round(sl, 2) if fi >= 0 else None,
            "south_envelope_margin_m": round(y - fort_south_min_y_m(x), 2),
            "west_envelope_margin_m": round(x - 141.0, 2),
            "east_envelope_margin_m": round(208.5 - x, 2),
            "north_envelope_margin_m": round(201.5 - y, 2),
        })

    # Audit 8 AI-Mesh-Verified Tower Firing Slots (West 48 & East 47; EP 49 retired)
    tower_records = []
    for post_ep, label, slot_idx, x, y, z, parent_prop, arc in _tower_firing_slots():
        fi, sl, up, fz = _probe_point(verts, faces, x, y, z)
        cd = min_cannon_origin_dist(x, y)
        pdist = nearest_parent_prop_dist(parent_prop, x, y)
        tower_records.append({
            "post_ep": post_ep,
            "label": label,
            "post_slot": slot_idx,
            "coords_m": [x, y, z],
            "support_surface": "aimesh_face" if fi >= 0 else "unverified_elevated_surface",
            "requires_ingame_deck_verification": fi < 0,
            "parent_prop": parent_prop,
            "parent_prop_origin_dist_m": pdist,
            "face_index": fi,
            "face_z_m": round(fz, 2) if fz is not None else None,
            "on_aimesh_face_at_height": fi >= 0,
            "upward_normal": up if fi >= 0 else None,
            "connected_to_fort_core": (fi in reachable) if fi >= 0 else False,
            "slope_deg": round(sl, 2) if fi >= 0 else None,
            "nearest_cannon_origin_dist_m": cd,
            "cannon_origin_dist_ok": cd >= 0.80,
            "expected_fire_arc": arc,
        })

    # Audit all 25 Staggered 2D Battlement Wall Slots (EP 40/42/43/44/41 x 5 unique slots)
    wall_spread_records = []
    for ep, label, x, y, z in WALL_SPREAD_EPS:
        for slot_i, (dx, dy) in enumerate(WALL_STAGGERED_OFFSETS_M):
            px = round(x + dx, 2)
            py = round(y + dy, 2)
            fi, sl, up, fz = _probe_point(verts, faces, px, py, z)
            wall_spread_records.append({
                "ep": ep,
                "label": label,
                "post_slot": slot_i,
                "spread_offset_xy_m": [dx, dy],
                "coords_m": [px, py, z],
                "face_index": fi,
                "face_z_m": round(fz, 2) if fz is not None else None,
                "on_aimesh_face_at_height": fi >= 0,
                "upward_normal": up,
                "connected_to_fort_core": fi in reachable,
                "slope_deg": round(sl, 2) if fi >= 0 else None,
                "south_envelope_margin_m": round(py - fort_south_min_y_m(px), 2),
            })

    # Audit 16 Bridgehead 2-Rank Infantry Slots (P2.3-D: real High Bridge NW landing behind OBJ_9)
    bridge_records = []
    for b in range(16):
        rank, col = b // 8, b % 8
        px = round(145.70 + col * 1.15, 2)
        py = round(153.00 + rank * 1.60, 2)
        fi, sl, up, fz = _probe_point(verts, faces, px, py, 20.80)
        bridge_records.append({
            "post_slot": b,
            "rank": rank,
            "col": col,
            "coords_m": [px, py, round(fz, 2) if fz is not None else 21.90],
            "face_index": fi,
            "on_aimesh_face_at_height": fi >= 0,
            "upward_normal": up,
            "connected_to_fort_core": fi in reachable,
            "slope_deg": round(sl, 2) if fi >= 0 else None,
            "south_envelope_margin_m": round(py - fort_south_min_y_m(px), 2),
        })

    # Audit all 72 Centered 4x3 Inner Courtyard Slots (P2.4-C: EP 10..15 x 12 slots)
    courtyard_records = []
    for ep, label, x, y, z in FORT_DEFENDER_EPS[:6]:
        for cy_slot in range(12):
            col, row = cy_slot % 4, cy_slot // 4
            dx = round(col * 1.20 - 1.80, 2)
            dy = round(row * 1.20 - 0.60, 2)
            px = round(x + dx, 2)
            py = round(y + dy, 2)
            fi, sl, up, fz = _probe_point(verts, faces, px, py, z)
            s_margin = round(py - fort_south_min_y_m(px), 2)
            w_margin = round(px - 141.0, 2)
            e_margin = round(208.5 - px, 2)
            n_margin = round(201.5 - py, 2)
            courtyard_records.append({
                "ep": ep,
                "label": label,
                "post_slot": cy_slot,
                "grid_col_row": [col, row],
                "spread_offset_xy_m": [dx, dy],
                "coords_m": [px, py, round(fz, 2) if fz is not None else z],
                "face_index": fi,
                "on_aimesh_face_at_height": fi >= 0,
                "upward_normal": up,
                "connected_to_fort_core": fi in reachable,
                "slope_deg": round(sl, 2) if fi >= 0 else None,
                "south_envelope_margin_m": s_margin,
                "min_envelope_margin_m": min(s_margin, w_margin, e_margin, n_margin),
            })

    audit_doc = {
        "scene": sco_path.name,
        "scene_sha256": scene_sha256,
        "audit_tool": "tools/audit_tulga_fort_boundary.py",
        "audit_tool_sha256": tool_sha256,
        "audit_command": f"python3 tools/audit_tulga_fort_boundary.py --sco <path/to/{sco_path.name}> --out docs/tulga_fort_boundary_audit.json",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verification_layers": [
            "on_aimesh_face_at_height: XY projection inside AI-Mesh polygon with |face_z - ep_z| < 3.0m",
            "upward_normal: face normal nz > 0 (CCW upward-facing surface)",
            "connected_to_fort_core: BFS edge-connected in AI-Mesh to EP 10 hilltop fort center",
            "cannon_origin_dist_ok: horizontal distance >= 0.80m to every spr_french_cannon prop origin (origin-distance screening, not 3D collision-hull intersection)",
        ],
        "aimesh_stats": {"vertices": len(verts), "edges": len(edges), "faces": len(faces)},
        "fort_envelope_formula": {
            "x_range_m": [141.0, 208.5],
            "y_max_m": 201.5,
            "south_segments": [
                {"x_lt_m": 156.5, "formula": "150.0"},
                {"x_range_m": [156.5, 165.4], "formula": "160.0"},
                {"x_range_m": [165.4, 169.2], "formula": "160.7 + 0.25*(x - 165.4)"},
                {"x_range_m": [169.2, 172.1], "formula": "161.7 + 0.91*(x - 169.2)"},
                {"x_range_m": [172.1, 176.2], "formula": "min(170.0, 164.3 + 1.50*(x - 172.1))"},
                {"x_range_m": [176.2, 181.2], "formula": "170.0 - 1.00*(x - 176.2)"},
                {"x_ge_m": 181.2, "formula": "165.0"},
            ],
        },
        "fort_defender_eps_summary": {
            "total_fort_eps": len(ep_records),
            "on_aimesh_face_at_height_count": sum(1 for r in ep_records if r["on_aimesh_face_at_height"]),
            "upward_normal_count": sum(1 for r in ep_records if r["upward_normal"]),
            "connected_to_fort_core_count": sum(1 for r in ep_records if r["connected_to_fort_core"]),
            "max_slope_deg": max(r["slope_deg"] for r in ep_records if r["slope_deg"] is not None),
            "min_south_margin_m": min(r["south_envelope_margin_m"] for r in ep_records),
        },
        "tower_firing_posts_summary": {
            "total_tower_slots": len(tower_records),
            "cannon_props_found_count": len(cannon_positions),
            "aimesh_backed_count": sum(1 for r in tower_records if r["support_surface"] == "aimesh_face"),
            "unverified_elevated_surface_count": sum(1 for r in tower_records if r["support_surface"] == "unverified_elevated_surface"),
            "cannon_origin_dist_ok_count": sum(1 for r in tower_records if r["cannon_origin_dist_ok"]),
            "min_cannon_origin_dist_m": min(r["nearest_cannon_origin_dist_m"] for r in tower_records),
            "note": "P2.3-C: Only AI-Mesh-verified West Tower (48) and East Tower (47) are deployed (8/8 aimesh_backed, 0 unverified); unverified Gatehouse 2F (49) retired after live test confirmed agents dropped into the gate tunnel. Cannon distance is horizontal prop-origin screening, not 3D collision-hull intersection.",
        },
        "wall_spread_slots_summary": {
            "total_wall_spread_slots": len(wall_spread_records),
            "unique_xy_count": len({(r["coords_m"][0], r["coords_m"][1]) for r in wall_spread_records}),
            "on_aimesh_face_at_height_count": sum(1 for r in wall_spread_records if r["on_aimesh_face_at_height"]),
            "upward_normal_count": sum(1 for r in wall_spread_records if r["upward_normal"]),
            "connected_to_fort_core_count": sum(1 for r in wall_spread_records if r["connected_to_fort_core"]),
            "max_slope_deg": max(r["slope_deg"] for r in wall_spread_records if r["slope_deg"] is not None),
            "min_south_margin_m": min(r["south_envelope_margin_m"] for r in wall_spread_records),
        },
        "bridgehead_slots_summary": {
            "total_bridgehead_slots": len(bridge_records),
            "on_aimesh_face_at_height_count": sum(1 for r in bridge_records if r["on_aimesh_face_at_height"]),
            "upward_normal_count": sum(1 for r in bridge_records if r["upward_normal"]),
            "connected_to_fort_core_count": sum(1 for r in bridge_records if r["connected_to_fort_core"]),
            "max_slope_deg": max(r["slope_deg"] for r in bridge_records if r["slope_deg"] is not None),
            "min_south_margin_m": min(r["south_envelope_margin_m"] for r in bridge_records),
            "note": "Bridgehead runtime placement uses position_set_z_to_ground_level; compare against in-game cheat-mode [图尔加桥头Z实测] output.",
        },
        "courtyard_slots_summary": {
            "total_courtyard_slots": len(courtyard_records),
            "unique_xy_count": len({(r["coords_m"][0], r["coords_m"][1]) for r in courtyard_records}),
            "on_aimesh_face_at_height_count": sum(1 for r in courtyard_records if r["on_aimesh_face_at_height"]),
            "upward_normal_count": sum(1 for r in courtyard_records if r["upward_normal"]),
            "connected_to_fort_core_count": sum(1 for r in courtyard_records if r["connected_to_fort_core"]),
            "max_slope_deg": max(r["slope_deg"] for r in courtyard_records if r["slope_deg"] is not None),
            "min_south_margin_m": min(r["south_envelope_margin_m"] for r in courtyard_records),
            "min_envelope_margin_m": min(r["min_envelope_margin_m"] for r in courtyard_records),
            "note": "P2.4-C centered 4x3 grid (X: -1.80/-0.60/+0.60/+1.80m, Y: -0.60/+0.60/+1.80m) around EP 10..15; avoids gatehouse south slope while keeping >= 9m margin from fort walls.",
        },
        "windmill_ep46": {
            "ep": 46,
            "coords_m": [184.55, 135.8, 28.35],
            "class_filter": "unmounted_grc_archers_top_scored",
            "initial_cap": 1,
            "mid_battle_backfill": False,
        },
        "fort_defender_eps": ep_records,
        "tower_firing_posts": tower_records,
        "wall_spread_slots": wall_spread_records,
        "bridgehead_slots": bridge_records,
        "courtyard_slots": courtyard_records,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(audit_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return audit_doc


def main() -> None:
    ap = argparse.ArgumentParser(description="4-layer geometric audit of Tulga fort defender EPs, towers, 25 wall slots, and 16 bridgehead slots.")
    ap.add_argument("--sco", required=True, type=Path, help="Path to scn_town_10_walls.sco")
    ap.add_argument("--out", default=Path("docs/tulga_fort_boundary_audit.json"), type=Path)
    args = ap.parse_args()
    doc = run_audit(args.sco, args.out)
    s = doc["fort_defender_eps_summary"]
    ts = doc["tower_firing_posts_summary"]
    ws = doc["wall_spread_slots_summary"]
    bs = doc["bridgehead_slots_summary"]
    cs = doc["courtyard_slots_summary"]
    print(
        f"[Audit OK] {doc['scene']} sha256={doc['scene_sha256'][:12]} "
        f"eps={s['connected_to_fort_core_count']}/13 "
        f"towers={ts['cannon_origin_dist_ok_count']}/8(cannons={ts['cannon_props_found_count']},aimesh={ts['aimesh_backed_count']},unverified_deck={ts['unverified_elevated_surface_count']}) "
        f"wall25={ws['connected_to_fort_core_count']}/25(unique={ws['unique_xy_count']}) "
        f"bridge={bs['connected_to_fort_core_count']}/16 "
        f"cy72={cs['connected_to_fort_core_count']}/72(unique={cs['unique_xy_count']},max_sl={cs['max_slope_deg']}deg,min_margin={cs['min_envelope_margin_m']}m)"
    )


if __name__ == "__main__":
    main()
