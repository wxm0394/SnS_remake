#!/usr/bin/env python3
"""Reproducible 3-layer geometric audit for Tulga Fortress (scn_town_10_walls.sco) defender EPs:
  Layer 1: on_aimesh_face_at_height (XY projection + |fz - z| < 3.0m)
  Layer 2: upward_normal (face CCW normal nz > 0)
  Layer 3: connected_to_fort_core (BFS reachability across AI-Mesh edges from EP 10 hilltop fort center)
"""
import argparse
import collections
import datetime
import hashlib
import json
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


def run_audit(sco_path: Path, out_path: Path) -> dict:
    raw = sco_path.read_bytes()
    scene_sha256 = hashlib.sha256(raw).hexdigest()
    tool_sha256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()

    magic, ver, _, objs, tail = asc.parse_sco_bytes(raw)
    verts, edges, faces, _ = tsa.parse_tail_aimesh(tail)
    adj = _build_face_adjacency(faces)

    # Locate EP 10 hilltop fort core face first for BFS connectivity
    ep_face_hits = {}
    for ep, label, x, y, z in FORT_DEFENDER_EPS:
        best_fi = -1
        best_sl = 999.0
        best_up = False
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
        ep_face_hits[ep] = (best_fi, best_sl, best_up)

    # BFS across AI-Mesh adjacency from EP 10 fort center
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
        fi, sl, up = ep_face_hits[ep]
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
        "windmill_ep46": {
            "ep": 46,
            "coords_m": [185.0, 135.8, 28.35],
            "class_filter": "grc_archers_only",
            "initial_cap": 3,
            "mid_battle_backfill": False,
        },
        "fort_defender_eps": ep_records,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(audit_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return audit_doc


def main() -> None:
    ap = argparse.ArgumentParser(description="3-layer geometric audit of Tulga fort defender EPs against SCO AI Mesh.")
    ap.add_argument("--sco", required=True, type=Path, help="Path to scn_town_10_walls.sco")
    ap.add_argument("--out", default=Path("docs/tulga_fort_boundary_audit.json"), type=Path)
    args = ap.parse_args()
    doc = run_audit(args.sco, args.out)
    s = doc["fort_defender_eps_summary"]
    print(f"[Audit OK] {doc['scene']} sha256={doc['scene_sha256'][:12]} tool={doc['audit_tool_sha256'][:12]} "
          f"face={s['on_aimesh_face_at_height_count']}/13 up={s['upward_normal_count']}/13 "
          f"connected={s['connected_to_fort_core_count']}/13 max_slope={s['max_slope_deg']}deg")


if __name__ == "__main__":
    main()
