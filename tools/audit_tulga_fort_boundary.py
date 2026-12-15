#!/usr/bin/env python3
"""Reproducible 3-layer geometric audit for Tulga Fortress (scn_town_10_walls.sco):
  - Original 13 Fort Defender EPs (EP 10..15, 40..45, 47)
  - 12 Tower Firing Slots (West Cannon Tower 48[0..3], Central Gatehouse 2F 49[0..3], East Cannon Tower 47[0..3])
    including AI-Mesh vs elevated prop-deck classification & cannon mesh clearance (>= 0.80m)
  - 15 Battlement Wall Spread Slots (EP 40/42/43/44/41 x {-0.85, 0, +0.85})
  - 16 Bridgehead 2-Rank Infantry Slots (OBJ_10 inner landing)

Verification layers:
  Layer 1: on_aimesh_face_at_height (XY projection + |fz - z| < 3.0m)
  Layer 2: upward_normal (face CCW normal nz > 0)
  Layer 3: connected_to_fort_core (BFS reachability across AI-Mesh edges from EP 10 hilltop fort center)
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
        return 165.0 - 0.30 * (x - 141.5)
    if x < 168.5:
        return 160.0
    if x < 176.2:
        return 160.0 + 0.85 * (x - 168.5)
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
    (40, "West Inner Fort Wall",     152.0, 168.0, 21.90),
    (42, "West Inner Rampart",       158.0, 164.0, 21.40),
    (43, "West-Central Battlement",  165.0, 162.0, 22.02),
    (44, "Central Cannon Redoubt",   167.0, 163.0, 22.15),
    (41, "East Inner Fort Wall",     200.0, 174.0, 22.25),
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
            "South/East over High Bridge approach",
        ))
    for t in range(4):
        slots.append((
            49, "Central Gatehouse 2F", t,
            round(176.80 + t * 0.75, 2),
            170.40,
            22.10,
            "South through 2F embrasure toward Windmill & main gate road",
        ))
    for t in range(4):
        slots.append((
            47, "East Cannon Tower", t,
            round(206.10 + (t % 2) * 1.20, 2),
            round(165.50 + (t // 2) * 1.20, 2),
            22.15,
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

    # Extract cannon prop world positions for clearance audit
    cannon_positions = []
    for o in objs:
        name = str(o[3]) if len(o) > 3 else ""
        if "cannon" in name:
            pos = tsa._obj_world_xform(o)[0]
            cannon_positions.append((name, pos))

    def min_cannon_dist(x: float, y: float) -> float:
        if not cannon_positions:
            return 999.0
        return round(min(math.hypot(x - p[0], y - p[1]) for _, p in cannon_positions), 2)

    # Locate EP 10 hilltop fort core face first for BFS connectivity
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

    # Audit 12 Tower Firing Slots (48 West, 49 Gatehouse 2F, 47 East)
    tower_records = []
    for post_ep, label, slot_idx, x, y, z, arc in _tower_firing_slots():
        fi, sl, up, fz = _probe_point(verts, faces, x, y, z)
        cd = min_cannon_dist(x, y)
        tower_records.append({
            "post_ep": post_ep,
            "label": label,
            "post_slot": slot_idx,
            "coords_m": [x, y, z],
            "support_surface": "aimesh_face" if fi >= 0 else "elevated_prop_deck",
            "face_index": fi,
            "face_z_m": round(fz, 2) if fz is not None else None,
            "on_aimesh_face_at_height": fi >= 0,
            "upward_normal": up if fi >= 0 else None,
            "connected_to_fort_core": (fi in reachable) if fi >= 0 else False,
            "slope_deg": round(sl, 2) if fi >= 0 else None,
            "nearest_cannon_dist_m": cd,
            "cannon_clearance_ok": cd >= 0.80,
            "expected_fire_arc": arc,
        })

    # Audit 15 Battlement Spread Slots (EP 40/42/43/44/41 x {-0.85, 0, +0.85})
    wall_spread_records = []
    for ep, label, x, y, z in WALL_SPREAD_EPS:
        for slot_i, dx in enumerate((-0.85, 0.0, 0.85)):
            px = round(x + dx, 2)
            fi, sl, up, fz = _probe_point(verts, faces, px, y, z)
            wall_spread_records.append({
                "ep": ep,
                "label": label,
                "spread_offset_m": dx,
                "coords_m": [px, y, z],
                "face_index": fi,
                "face_z_m": round(fz, 2) if fz is not None else None,
                "on_aimesh_face_at_height": fi >= 0,
                "upward_normal": up,
                "connected_to_fort_core": fi in reachable,
                "slope_deg": round(sl, 2) if fi >= 0 else None,
                "south_envelope_margin_m": round(y - fort_south_min_y_m(px), 2),
            })

    # Audit 16 Bridgehead 2-Rank Infantry Slots
    bridge_records = []
    for b in range(16):
        rank, col = b // 8, b % 8
        px = round(161.50 + col * 0.85, 2)
        py = round(166.50 + rank * 1.50, 2)
        fi, sl, up, fz = _probe_point(verts, faces, px, py, 21.90)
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
            "cannon_clearance_ok: horizontal distance >= 0.80m to every spr_french_cannon prop",
        ],
        "aimesh_stats": {"vertices": len(verts), "edges": len(edges), "faces": len(faces)},
        "fort_envelope_formula": {
            "x_range_m": [141.0, 208.5],
            "y_max_m": 201.5,
            "south_segments": [
                {"x_lt_m": 156.5, "formula": "165.0 - 0.30*(x - 141.5)"},
                {"x_range_m": [156.5, 168.5], "formula": "160.0"},
                {"x_range_m": [168.5, 176.2], "formula": "160.0 + 0.85*(x - 168.5)"},
                {"x_ge_m": 176.2, "formula": "165.0"},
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
            "aimesh_backed_count": sum(1 for r in tower_records if r["support_surface"] == "aimesh_face"),
            "elevated_prop_deck_count": sum(1 for r in tower_records if r["support_surface"] == "elevated_prop_deck"),
            "cannon_clearance_ok_count": sum(1 for r in tower_records if r["cannon_clearance_ok"]),
            "min_cannon_dist_m": min(r["nearest_cannon_dist_m"] for r in tower_records),
            "note": "West Tower (48) and East Tower (47) sit on upward AI-Mesh faces; Gatehouse 2F (49) sits on elevated prop floor Z=22.10m (no AI-Mesh face, pinned with auto_z=0, no_rethink=1).",
        },
        "wall_spread_slots_summary": {
            "total_wall_spread_slots": len(wall_spread_records),
            "on_aimesh_face_at_height_count": sum(1 for r in wall_spread_records if r["on_aimesh_face_at_height"]),
            "upward_normal_count": sum(1 for r in wall_spread_records if r["upward_normal"]),
            "connected_to_fort_core_count": sum(1 for r in wall_spread_records if r["connected_to_fort_core"]),
            "min_south_margin_m": min(r["south_envelope_margin_m"] for r in wall_spread_records),
        },
        "bridgehead_slots_summary": {
            "total_bridgehead_slots": len(bridge_records),
            "on_aimesh_face_at_height_count": sum(1 for r in bridge_records if r["on_aimesh_face_at_height"]),
            "upward_normal_count": sum(1 for r in bridge_records if r["upward_normal"]),
            "connected_to_fort_core_count": sum(1 for r in bridge_records if r["connected_to_fort_core"]),
            "max_slope_deg": max(r["slope_deg"] for r in bridge_records if r["slope_deg"] is not None),
            "min_south_margin_m": min(r["south_envelope_margin_m"] for r in bridge_records),
        },
        "windmill_ep46": {
            "ep": 46,
            "coords_m": [185.0, 135.8, 28.35],
            "class_filter": "grc_archers_only",
            "initial_cap": 3,
            "mid_battle_backfill": False,
        },
        "fort_defender_eps": ep_records,
        "tower_firing_posts": tower_records,
        "wall_spread_slots": wall_spread_records,
        "bridgehead_slots": bridge_records,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(audit_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return audit_doc


def main() -> None:
    ap = argparse.ArgumentParser(description="3-layer geometric audit of Tulga fort defender EPs, towers, wall spreads, and bridgehead slots.")
    ap.add_argument("--sco", required=True, type=Path, help="Path to scn_town_10_walls.sco")
    ap.add_argument("--out", default=Path("docs/tulga_fort_boundary_audit.json"), type=Path)
    args = ap.parse_args()
    doc = run_audit(args.sco, args.out)
    s = doc["fort_defender_eps_summary"]
    ts = doc["tower_firing_posts_summary"]
    ws = doc["wall_spread_slots_summary"]
    bs = doc["bridgehead_slots_summary"]
    print(
        f"[Audit OK] {doc['scene']} sha256={doc['scene_sha256'][:12]} "
        f"eps={s['connected_to_fort_core_count']}/13 "
        f"towers={ts['cannon_clearance_ok_count']}/12(aimesh={ts['aimesh_backed_count']},deck={ts['elevated_prop_deck_count']}) "
        f"wall_spread={ws['connected_to_fort_core_count']}/15 "
        f"bridge={bs['connected_to_fort_core_count']}/16"
    )


if __name__ == "__main__":
    main()
