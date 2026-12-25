#!/usr/bin/env python3
"""Binary AI-Mesh, BRF Collision-vs-Navmesh, EP Face-Landing, Dijkstra Connectivity,
and Ground-Paint Snow Auditor for K2 Curaw (scn_town_11_center.sco & scn_town_11_walls.sco).

Reuses SceneCollisionIndex and geometry primitives from tools/_tulga_siege_aimesh.py.
"""

from __future__ import annotations

import heapq
import json
import math
import pathlib
import struct
import sys
from collections import Counter, defaultdict

LAB_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB_DIR / "tools"))

from inject_wsc_stronghold_props import parse_sco  # noqa: E402
from _tulga_siege_aimesh import (  # noqa: E402
    SceneCollisionIndex,
    face_center,
    face_normal_z,
    face_slope_deg,
    face_z_at_xy,
    parse_tail_aimesh,
    point_in_poly_2d,
)


def audit_ground_paint_snow(gp: bytes) -> dict:
    if len(gp) < 20:
        return {"ok": False, "error": "ground_paint too short"}
    g_magic, _g_size, n_layers, sx, sy = struct.unpack_from("<5i", gp, 0)
    if g_magic != -11873882:
        return {"ok": False, "error": f"unexpected ground_paint magic {g_magic}"}
    ncells = sx * sy
    off = 20
    sizes = {}
    for _ in range(n_layers):
        if off + 8 > len(gp):
            return {"ok": False, "error": "truncated layer header"}
        lno, nlen = struct.unpack_from("<ii", gp, off)
        off += 8
        nm = gp[off : off + nlen].decode("ascii", errors="replace")
        off += nlen
        p_start = off
        has_d = struct.unpack_from("<I", gp, off)[0]
        off += 4
        if has_d:
            is_float = (lno == -7793 or lno == -12565)
            pos = 0
            while pos < ncells:
                skip = struct.unpack_from("<I", gp, off)[0]
                off += 4
                pos += skip
                if pos >= ncells:
                    break
                run = struct.unpack_from("<I", gp, off)[0]
                off += 4
                off += (4 * run) if is_float else run
                pos += run
        sizes[nm] = off - p_start
    exact_eof = (off == len(gp))
    snow_ok = (
        exact_eof
        and n_layers >= 11
        and sizes.get("snow", 0) > 4
        and all(sizes.get(k, 999) == 4 for k in ("brown_stone", "turf", "steppe", "earth", "desert", "pebbles"))
    )
    return {"ok": snow_ok, "layers_found": n_layers, "exact_eof": exact_eof, "sizes": sizes}


def audit_scene(sco_name: str, is_siege: bool) -> dict:
    sco_path = LAB_DIR / "SceneObj" / sco_name
    if not sco_path.exists():
        raise FileNotFoundError(f"Missing {sco_path}; run tools/inject_k2_curaw_gulag.py first.")
    _magic, _ver, _nobj, objs, tail = parse_sco(sco_path)
    verts, _edges, faces, gp_rest = parse_tail_aimesh(tail)

    inv_norm = 0
    steep_50 = 0
    edge_use = Counter()
    edge_to_faces = defaultdict(list)
    centers = []
    for fi, (fvs, _fu, _fe) in enumerate(faces):
        if face_normal_z(verts, fvs) <= 0.0:
            inv_norm += 1
        if face_slope_deg(verts, fvs) > 50.0:
            steep_50 += 1
        centers.append(face_center(verts, fvs))
        for k in range(len(fvs)):
            a, b = fvs[k], fvs[(k + 1) % len(fvs)]
            ek = (min(a, b), max(a, b))
            edge_use[ek] += 1
            edge_to_faces[ek].append(fi)
    non_manifold = sum(1 for c in edge_use.values() if c > 2)

    # Real BRF collision index across the full Curaw basin
    col_idx = SceneCollisionIndex(str(LAB_DIR), objs, zone=(150.0, 820.0, 150.0, 780.0))

    raw_adj = defaultdict(list)
    col_adj = defaultdict(list)
    blocked_edges = []
    blockers_by_prop = Counter()
    for _ek, flist in edge_to_faces.items():
        if len(flist) != 2:
            continue
        f0, f1 = flist
        c0, c1 = centers[f0], centers[f1]
        d = math.dist(c0, c1)
        raw_adj[f0].append((f1, d))
        raw_adj[f1].append((f0, d))
        hit = col_idx.transition_blocked_by(c0, c1)
        if hit:
            blocked_edges.append(
                {
                    "f0": f0,
                    "f1": f1,
                    "blocker": str(hit),
                    "mid": [round((c0[i] + c1[i]) / 2, 1) for i in range(3)],
                }
            )
            blockers_by_prop[str(hit)] += 1
        else:
            col_adj[f0].append((f1, d))
            col_adj[f1].append((f0, d))

    # Check all Entry Points in the SCO
    ep_results = {}
    ep_face = {}
    ep_issues = []
    for o in objs:
        if o[0] != 1:
            continue
        ep_no = o[4]
        x, y, z = struct.unpack_from("<fff", o[2], 40)
        hits = []
        for fi, (fvs, _fu, _fe) in enumerate(faces):
            if point_in_poly_2d(x, y, [verts[v] for v in fvs]):
                zf = face_z_at_xy(verts, fvs, x, y)
                hits.append((abs(z - zf), fi, zf, face_slope_deg(verts, fvs)))
        if hits:
            hits.sort()
            dz, fi, zf, sl = hits[0]
            ep_face[ep_no] = fi
            ep_results[ep_no] = {
                "face": fi,
                "dz": round(dz, 2),
                "slope": round(sl, 1),
                "z": round(z, 2),
                "face_z": round(zf, 2),
            }
            if dz > 1.0 or sl > 45.0:
                ep_issues.append(f"EP {ep_no}: dz={dz:.2f}m slope={sl:.1f}deg")
        else:
            ep_results[ep_no] = {
                "face": None,
                "off_mesh": True,
                "pos": [round(x, 1), round(y, 1), round(z, 1)],
            }
            ep_issues.append(f"EP {ep_no}: OFF_MESH")

    def run_dijkstra(adj, start_f: int) -> dict:
        dist = {start_f: 0.0}
        pq = [(0.0, start_f)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in adj[u]:
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        return dist

    anchor_ep = 10 if is_siege else 0
    raw_unreach, col_unreach = [], []
    if anchor_ep in ep_face:
        rdist = run_dijkstra(raw_adj, ep_face[anchor_ep])
        cdist = run_dijkstra(col_adj, ep_face[anchor_ep])
        raw_unreach = sorted(ep for ep, fi in ep_face.items() if fi not in rdist)
        col_unreach = sorted(ep for ep, fi in ep_face.items() if fi not in cdist)

    gp_audit = audit_ground_paint_snow(gp_rest)
    return {
        "scene": sco_name,
        "verts": len(verts),
        "faces": len(faces),
        "inverted_normals": inv_norm,
        "non_manifold_edges": non_manifold,
        "steep_gt_50deg": steep_50,
        "collision_stats": col_idx.stats,
        "blocked_aimesh_edges": len(blocked_edges),
        "top_blockers": blockers_by_prop.most_common(12),
        "ep_total": len(ep_results),
        "ep_landed": len(ep_face),
        "ep_issues": ep_issues,
        "anchor_ep": anchor_ep,
        "raw_dijkstra_unreachable": raw_unreach,
        "collision_dijkstra_unreachable": col_unreach,
        "ground_paint_snow": gp_audit,
    }


def main() -> int:
    report = {
        "town_11_center": audit_scene("scn_town_11_center.sco", is_siege=False),
        "town_11_walls": audit_scene("scn_town_11_walls.sco", is_siege=True),
    }
    out = LAB_DIR / "docs" / "curaw_aimesh_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, r in report.items():
        print(f"=== {k} ({r['scene']}) ===")
        print(
            f"  AI Mesh: verts={r['verts']} faces={r['faces']} "
            f"inv_norm={r['inverted_normals']} non_manifold={r['non_manifold_edges']} steep>50={r['steep_gt_50deg']}"
        )
        print(
            f"  BRF Collisions: parsed={r['collision_stats']['bodies_parsed']}/{r['collision_stats']['bodies_needed']} "
            f"| blocked_edges={r['blocked_aimesh_edges']} top={r['top_blockers'][:5]}"
        )
        print(f"  EPs: landed={r['ep_landed']}/{r['ep_total']} issues={len(r['ep_issues'])} {r['ep_issues'][:6]}")
        print(
            f"  Dijkstra (anchor EP {r['anchor_ep']}): raw_unreach={r['raw_dijkstra_unreachable']} "
            f"| collision_unreach={r['collision_dijkstra_unreachable']}"
        )
        print(
            f"  Snow Ground Paint: ok={r['ground_paint_snow']['ok']} "
            f"snow={r['ground_paint_snow'].get('sizes', {}).get('snow')}B "
            f"brown_stone={r['ground_paint_snow'].get('sizes', {}).get('brown_stone')}B"
        )
    print(f"\nWrote full JSON report to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
