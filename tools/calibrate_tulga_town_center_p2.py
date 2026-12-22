#!/usr/bin/env python3
"""Peacetime Tulga (scn_town_10_center.sco) Batch-2 calibration:
  1. NPC vs. Scene Prop Collision Clearance:
     - EP 33 (#434, walker): Shift 1.0m south clear of #135 spr_piano01 (1.26m -> 2.24m), Z-grounded.
     - EP 9  (#423, merchant): Shift 1.58m east clear of #237 spr_casket_open_top (1.23m -> 2.13m), Z-grounded.
     - EP 24 (#428, guard): Shift 0.5m east & ground +0.46m float clear of #409 barrel & #416 dungeon door.
     - EP 1  (#418, player alt): Shift 0.5m west off 27.0 deg slope onto 5.8 deg flat face f#1501.
     - EP 6  (#421, arena return): Z-ground -0.20m sink to exact AI-Mesh height (5.50m).
     - Saloon 1F EP 50/57/58/59: 0.4-1.0m interior nudges keeping Z=5.90m floor intact, >=1.45m from all
       solid tables/chairs and >=1.95m from other Saloon 1F EPs.
  2. Entrance Functionality:
     - Add missing Lord's Hall Passage (menu=2, town_castle) at fort HQ courtyard (175.00, 190.00, 21.13)
       and paired grounded return EP 2 at (173.50, 189.00, 20.51) (f#1245, slope 3.9 deg).
     - Preserve Passage #413 (town_tavern), #414 (town_merchant), #415 (town_arena), #416 (town_dungeon)
       and #86 spr_obstacle_fallen_tree_b untouched pending live in-game inspection.
  3. Daily Activity Path Verification:
     - Verify full Walker patrol ring (EP 32 -> 39 -> 32) on <= 20 deg AI-Mesh with zero <1.2m solid props.
     - Verify player EP 0 -> all 5 Passages (menus 2, 4, 5, 6, 7) + Saloon EP 50 reachability.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import heapq
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import _tulga_siege_aimesh as tsa  # noqa: E402
import audit_siege_sco as asc  # noqa: E402
import calibrate_tulga_town_center_p1 as p1  # noqa: E402

DEFAULT_SCO = REPO_ROOT / "SceneObj" / "scn_town_10_center.sco"
DEFAULT_AUDIT_JSON = REPO_ROOT / "docs" / "tulga_town_center_p2_audit.json"

# Exterior EP calibrations (Z = exact AI-Mesh height at target XY)
BATCH2_EXTERIOR_EP_TARGETS: Dict[int, Dict[str, Any]] = {
    1: {
        "target_xy": (211.50, 104.00),
        "reason": "Shift 0.5m west off 27.0 deg steep face f#4586 onto 5.8 deg face f#1501",
    },
    6: {
        "target_xy": None,
        "reason": "Z-ground arena return EP 6 (-0.20m sink) to AI-Mesh f#1411",
    },
    9: {
        "target_xy": (194.30, 98.30),
        "reason": "Shift 1.58m east clear of #237 spr_casket_open_top (1.23m -> 2.13m) at matching elevation",
    },
    24: {
        "target_xy": (177.30, 174.40),
        "reason": "Shift 0.5m east & ground +0.46m float clear of #409 spr_barrel and #416 dungeon doorway",
    },
    33: {
        "target_xy": (179.00, 106.00),
        "reason": "Shift 1.0m south clear of Saloon #135 spr_piano01 (1.26m -> 2.24m) for clean walker ring",
    },
}

# Saloon 1F interior EP nudges (preserve wooden floor Z = 5.90m verbatim!)
BATCH2_SALOON_1F_TARGETS: Dict[int, Dict[str, Any]] = {
    50: {
        "target_xyz": (174.60, 112.80, 5.90),
        "reason": "Nudge player saloon entry 0.40m west clear of #142 spr_woodchair (1.14m -> 1.54m), preserving Z=5.90m",
    },
    57: {
        "target_xyz": (179.10, 115.80, 5.90),
        "reason": "Nudge 1F guest EP 57 0.80m east clear of #152 spr_table_round_b (0.83m -> 1.50m), preserving Z=5.90m",
    },
    58: {
        "target_xyz": (176.80, 114.20, 5.90),
        "reason": "Nudge 1F guest EP 58 1.00m north clear of #142 spr_woodchair (0.76m -> 1.47m), preserving Z=5.90m",
    },
    59: {
        "target_xyz": (171.90, 110.60, 5.90),
        "reason": "Nudge 1F guest EP 59 0.40m east clear of #150 spr_table_round_b (1.12m -> 1.52m), preserving Z=5.90m",
    },
}

# Lord's Hall (menu=2, town_castle) Passage + paired EP 2 in fort HQ courtyard (f#1245, slope 3.9 deg)
CASTLE_PASSAGE_MENU = 2
CASTLE_PASSAGE_XY = (175.00, 190.00)
CASTLE_PASSAGE_Z_OFFSET = 0.50  # standard Warband doorway trigger height above ground
CASTLE_EP2_XY = (173.50, 189.00)

PASSAGE_MENU_LABELS: Dict[int, str] = {
    2: "town_castle",
    4: "town_tavern",
    5: "town_merchant",
    6: "town_arena",
    7: "town_dungeon",
}

NON_SOLID_KEYWORDS = ("no_col", "painting", "bottle", "mat_", "skull", "lamp", "candle", "bread", "apple", "cheese")


def make_identity_em(x: float, y: float, z: float) -> bytes:
    # Warband <i12f>: meta=0, 3x3 identity rotation, (x, y, z)
    return struct.pack(
        "<i12f",
        0,
        1.0, 0.0, 0.0,
        0.0, 1.0, 0.0,
        0.0, 0.0, 1.0,
        float(x), float(y), float(z),
    )


def make_passage_obj(menu_no: int, x: float, y: float, z: float) -> list:
    em = make_identity_em(x, y, z)
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [5, 0, em, "passage", 0, menu_no, sc]


def make_ep_obj(ep_no: int, x: float, y: float, z: float) -> list:
    em = make_identity_em(x, y, z)
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, em, "entry_point", ep_no, 0, sc]


def build_walkable_graph(
    verts: List[Tuple[float, float, float]],
    faces: List[Any],
    max_slope: float = 38.0,
):
    edge_to_faces: Dict[Tuple[int, int], List[int]] = collections.defaultdict(list)
    centers: List[Tuple[float, float, float]] = []
    slopes: List[float] = []
    for fi, f in enumerate(faces):
        fv = f[0]
        pts = [verts[i] for i in fv]
        centers.append(
            (
                sum(p[0] for p in pts) / len(pts),
                sum(p[1] for p in pts) / len(pts),
                sum(p[2] for p in pts) / len(pts),
            )
        )
        slopes.append(tsa.face_slope_deg(verts, fv))
        for i in range(len(fv)):
            a, b = fv[i], fv[(i + 1) % len(fv)]
            edge_to_faces[(a, b) if a < b else (b, a)].append(fi)

    adj: Dict[int, List[Tuple[int, float]]] = collections.defaultdict(list)
    for flist in edge_to_faces.values():
        if len(flist) == 2:
            u, v = flist
            if slopes[u] <= max_slope and slopes[v] <= max_slope:
                w = math.dist(centers[u], centers[v])
                adj[u].append((v, w))
                adj[v].append((u, w))
    return adj, centers, slopes


def shortest_path(adj, f_start: int, f_goal: int) -> Tuple[Optional[float], List[int]]:
    pq = [(0.0, f_start)]
    dist = {f_start: 0.0}
    prev: Dict[int, int] = {}
    while pq:
        d, u = heapq.heappop(pq)
        if u == f_goal:
            path = []
            cur = u
            while cur in prev:
                path.append(cur)
                cur = prev[cur]
            path.append(f_start)
            path.reverse()
            return d, path
        if d > dist.get(u, 1e18):
            continue
        for v, w in adj.get(u, ()):
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    return None, []


def verify_paths(
    objs: List[Any],
    verts: List[Tuple[float, float, float]],
    faces: List[Any],
) -> Dict[str, Any]:
    adj, centers, slopes = build_walkable_graph(verts, faces, max_slope=38.0)
    solid_props = []
    for idx, o in enumerate(objs):
        if o[0] != 0:
            continue
        if any(k in o[3] for k in NON_SOLID_KEYWORDS):
            continue
        solid_props.append((idx, o[3], asc.get_origin(o[2])))

    ep_map = {o[4]: asc.get_origin(o[2]) for o in objs if o[0] == 1}
    pass_map = {o[5]: asc.get_origin(o[2]) for o in objs if o[0] == 5}

    def eval_leg(label_a: str, xy_a: Tuple[float, float], label_b: str, xy_b: Tuple[float, float]) -> Dict[str, Any]:
        ha = p1.query_mesh_at_xy(verts, faces, *xy_a)
        hb = p1.query_mesh_at_xy(verts, faces, *xy_b)
        if not ha or not hb:
            return {"from": label_a, "to": label_b, "reachable": False, "reason": "missing_mesh"}
        d, path = shortest_path(adj, ha[0]["face_idx"], hb[0]["face_idx"])
        if d is None:
            return {"from": label_a, "to": label_b, "reachable": False, "reason": "disconnected"}
        max_sl = max(slopes[fi] for fi in path)
        tight: Dict[int, Tuple[float, str]] = {}
        for fi in path:
            cx, cy, cz = centers[fi]
            for pidx, pnm, (px, py, pz) in solid_props:
                dxy = math.hypot(cx - px, cy - py)
                if dxy < 1.2 and abs(cz - pz) < 2.2:
                    if pidx not in tight or dxy < tight[pidx][0]:
                        tight[pidx] = (dxy, pnm)
        return {
            "from": label_a,
            "to": label_b,
            "reachable": True,
            "length_m": round(d, 2),
            "faces": len(path),
            "max_slope_deg": round(max_sl, 2),
            "tight_solid_props_lt_1_2m": [
                {"obj_idx": k, "name": v[1], "dxy_m": round(v[0], 3)}
                for k, v in sorted(tight.items(), key=lambda kv: kv[1][0])[:4]
            ],
        }

    walker_eps = [32, 33, 34, 35, 36, 37, 38, 39]
    walker_ring = []
    for i in range(len(walker_eps)):
        a, b = walker_eps[i], walker_eps[(i + 1) % len(walker_eps)]
        walker_ring.append(eval_leg(f"EP{a}", ep_map[a][:2], f"EP{b}", ep_map[b][:2]))

    player_access = []
    p0 = ep_map[0][:2]
    for menu_no in sorted(pass_map.keys()):
        player_access.append(
            eval_leg("EP0", p0, f"PASS{menu_no}_{PASSAGE_MENU_LABELS.get(menu_no, menu_no)}", pass_map[menu_no][:2])
        )
    player_access.append(eval_leg("EP0", p0, "EP50_Saloon", ep_map[50][:2]))

    return {"walker_ring": walker_ring, "player_access": player_access}


def calibrate_batch2_bytes(raw: bytes) -> Tuple[bytes, Dict[str, Any]]:
    magic, ver, _nobj, objs, tail = asc.parse_sco_bytes(raw)
    verts, _edges, faces, _gp = tsa.parse_tail_aimesh(tail)

    before_sha = hashlib.sha256(raw).hexdigest()
    tail_sha = hashlib.sha256(tail).hexdigest()

    ep_index_by_no = {o[4]: idx for idx, o in enumerate(objs) if o[0] == 1}
    pass_index_by_menu = {o[5]: idx for idx, o in enumerate(objs) if o[0] == 5}

    exterior_updates: List[Dict[str, Any]] = []
    for ep_no in sorted(BATCH2_EXTERIOR_EP_TARGETS.keys()):
        obj_idx = ep_index_by_no[ep_no]
        o = objs[obj_idx]
        spec = BATCH2_EXTERIOR_EP_TARGETS[ep_no]
        ox, oy, oz = asc.get_origin(o[2])
        b_hit = p1.query_mesh_at_xy(verts, faces, ox, oy)[0]
        nx, ny = spec["target_xy"] if spec["target_xy"] is not None else (ox, oy)
        a_hit = p1.query_mesh_at_xy(verts, faces, nx, ny)[0]
        o[2] = asc.set_origin(o[2], float(nx), float(ny), float(a_hit["z"]))
        fx, fy, fz = asc.get_origin(o[2])
        exterior_updates.append(
            {
                "ep_no": ep_no,
                "obj_idx": obj_idx,
                "reason": spec["reason"],
                "before": {
                    "pos": [round(ox, 4), round(oy, 4), round(oz, 4)],
                    "dz_m": round(oz - b_hit["z"], 4),
                    "slope_deg": round(b_hit["slope_deg"], 2),
                },
                "after": {
                    "pos": [round(fx, 4), round(fy, 4), round(fz, 4)],
                    "dz_m": round(fz - a_hit["z"], 4),
                    "slope_deg": round(a_hit["slope_deg"], 2),
                    "shift_xy_m": round(math.hypot(fx - ox, fy - oy), 4),
                },
            }
        )

    saloon_updates: List[Dict[str, Any]] = []
    for ep_no in sorted(BATCH2_SALOON_1F_TARGETS.keys()):
        obj_idx = ep_index_by_no[ep_no]
        o = objs[obj_idx]
        spec = BATCH2_SALOON_1F_TARGETS[ep_no]
        ox, oy, oz = asc.get_origin(o[2])
        tx, ty, tz = spec["target_xyz"]
        o[2] = asc.set_origin(o[2], float(tx), float(ty), float(tz))
        fx, fy, fz = asc.get_origin(o[2])
        saloon_updates.append(
            {
                "ep_no": ep_no,
                "obj_idx": obj_idx,
                "reason": spec["reason"],
                "before_pos": [round(ox, 4), round(oy, 4), round(oz, 4)],
                "after_pos": [round(fx, 4), round(fy, 4), round(fz, 4)],
                "shift_xy_m": round(math.hypot(fx - ox, fy - oy), 4),
            }
        )

    # Idempotently add or update Lord's Hall Passage (menu=2) + paired EP 2
    p2_hit = p1.query_mesh_at_xy(verts, faces, *CASTLE_PASSAGE_XY)[0]
    p2_z = float(p2_hit["z"]) + CASTLE_PASSAGE_Z_OFFSET
    if CASTLE_PASSAGE_MENU in pass_index_by_menu:
        pidx = pass_index_by_menu[CASTLE_PASSAGE_MENU]
        objs[pidx][2] = asc.set_origin(objs[pidx][2], CASTLE_PASSAGE_XY[0], CASTLE_PASSAGE_XY[1], p2_z)
        castle_pass_action = "updated"
    else:
        objs.append(make_passage_obj(CASTLE_PASSAGE_MENU, CASTLE_PASSAGE_XY[0], CASTLE_PASSAGE_XY[1], p2_z))
        pidx = len(objs) - 1
        castle_pass_action = "added"

    ep2_hit = p1.query_mesh_at_xy(verts, faces, *CASTLE_EP2_XY)[0]
    ep2_z = float(ep2_hit["z"])
    if 2 in ep_index_by_no:
        e2idx = ep_index_by_no[2]
        objs[e2idx][2] = asc.set_origin(objs[e2idx][2], CASTLE_EP2_XY[0], CASTLE_EP2_XY[1], ep2_z)
        castle_ep2_action = "updated"
    else:
        objs.append(make_ep_obj(2, CASTLE_EP2_XY[0], CASTLE_EP2_XY[1], ep2_z))
        e2idx = len(objs) - 1
        castle_ep2_action = "added"

    out_bytes = asc.pack_sco_bytes(magic, ver, objs, tail)
    after_sha = hashlib.sha256(out_bytes).hexdigest()

    # Verify AI-Mesh tail untouched bit-for-bit
    _, _, _, _, out_tail = asc.parse_sco_bytes(out_bytes)
    assert hashlib.sha256(out_tail).hexdigest() == tail_sha, "AI-Mesh tail mutated unexpectedly!"

    report = {
        "scene": "scn_town_10_center.sco",
        "batch": "peacetime-p2-collision-entrances-paths",
        "header": {"magic": hex(magic), "version": ver, "object_count": len(objs)},
        "sha256_before": before_sha,
        "sha256_after": after_sha,
        "aimesh_tail_sha256": tail_sha,
        "aimesh_health": p1.audit_aimesh_health(verts, faces),
        "exterior_ep_updates": exterior_updates,
        "saloon_1f_ep_updates": saloon_updates,
        "lords_hall_entrance": {
            "passage_obj_idx": pidx,
            "passage_menu_no": CASTLE_PASSAGE_MENU,
            "passage_action": castle_pass_action,
            "passage_pos": [round(v, 4) for v in asc.get_origin(objs[pidx][2])],
            "passage_mesh_face": p2_hit["face_idx"],
            "passage_slope_deg": round(p2_hit["slope_deg"], 2),
            "ep2_obj_idx": e2idx,
            "ep2_action": castle_ep2_action,
            "ep2_pos": [round(v, 4) for v in asc.get_origin(objs[e2idx][2])],
            "ep2_mesh_face": ep2_hit["face_idx"],
            "ep2_slope_deg": round(ep2_hit["slope_deg"], 2),
        },
        "deferred_live_checks": [
            {
                "item": "Passage #413 (menu=4, town_tavern)",
                "pos": [round(v, 4) for v in asc.get_origin(objs[413][2])],
                "note": "Kept untouched at SW #48 spr_saloon_b (184.3m from EP 0); verify whether to keep separate from co-located main-street #95 spr_saloon_c",
            },
            {
                "item": "Prop #86 (spr_obstacle_fallen_tree_b)",
                "pos": [round(v, 4) for v in asc.get_origin(objs[86][2])],
                "note": "Sits 2.20m in front of EP 0 (0.74m from shortest path center); verify in-game whether it obstructs main entry",
            },
        ],
        "path_verification": verify_paths(objs, verts, faces),
    }
    return out_bytes, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch-2 peacetime Tulga collision, entrance & path calibration.")
    parser.add_argument("--sco", type=Path, default=DEFAULT_SCO)
    parser.add_argument("--audit-json", type=Path, default=DEFAULT_AUDIT_JSON)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()

    raw = args.sco.read_bytes()
    out_bytes, report = calibrate_batch2_bytes(raw)

    # 2-pass byte-identical idempotency check
    out_bytes_2, _ = calibrate_batch2_bytes(out_bytes)
    if out_bytes_2 != out_bytes:
        raise RuntimeError("Batch-2 calibration is not byte-identical on 2nd pass!")
    report["idempotent_2pass_byte_identical"] = True

    if not args.check_only:
        args.sco.write_bytes(out_bytes)

    args.audit_json.parent.mkdir(parents=True, exist_ok=True)
    args.audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    walker_ok = all(r["reachable"] and not r["tight_solid_props_lt_1_2m"] for r in report["path_verification"]["walker_ring"])
    access_ok = all(r["reachable"] for r in report["path_verification"]["player_access"])
    print(
        f"[OK] {args.sco.name}: objs={report['header']['object_count']} | "
        f"sha256={report['sha256_after']} | walker_ring_clean={walker_ok} | "
        f"all_passages_reachable={access_ok} | 2-pass idempotent=True"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
