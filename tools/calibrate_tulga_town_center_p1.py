#!/usr/bin/env python3
"""Peacetime Tulga (scn_town_10_center.sco) Batch-1 Entry Point calibration & audit.

Scope (Batch 1 — offline geometry-grounded calibrations only; AI-Mesh untouched):
  - EP 39 (#440): Ground +1.08m float on open slope (f#1094) to exact AI-Mesh Z.
  - EP 36 (#437): Relocate out of dual spr_city_horse_rack_a (#313/#314) gap onto open road
                  at (174.50, 98.50) grounded to AI-Mesh Z.
  - EP 32-35, 37-38 (#433-#436, #438-#439): Unified Z-grounding to exact AI-Mesh Z at existing XY.
  - EP 7 (#422): Lift out of -0.59m sink and clear #409 spr_barrel (0.73m -> 2.40m) to courtyard
                 side of sally door at (173.00, 174.50) grounded to AI-Mesh Z (f#4009, 17.1 deg).
  - EP 25 (#429): Shift 1.0m west off 51.0 deg steep face (f#3767) onto walkable 13.5 deg face
                  (f#1058) at (151.00, 146.00) grounded to AI-Mesh Z.
  - EP 27 (#431): Shift 2.0m west clear of #105 spr_french_cannon (0.54m -> 2.46m) onto flat
                  2.8 deg face (f#1196) at (168.00, 164.00) grounded to AI-Mesh Z.

Passages (#413 menu=4 town_tavern, #414 menu=5 town_merchant, #416 menu=7 town_dungeon):
  - Intentionally NOT modified in Batch 1 (Warband doorway triggers are typically elevated
    +0.4-1.0m to match porch/doorframe raycast height). Audited into docs/tulga_town_center_p1_audit.json
    for live in-game verification before any Z adjustment.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import _tulga_siege_aimesh as tsa  # noqa: E402
import audit_siege_sco as asc  # noqa: E402

DEFAULT_SCO = REPO_ROOT / "SceneObj" / "scn_town_10_center.sco"
DEFAULT_AUDIT_JSON = REPO_ROOT / "docs" / "tulga_town_center_p1_audit.json"

# Target XY relocations (None => keep original XY, ground Z to exact AI-Mesh height).
BATCH1_EP_TARGETS: Dict[int, Dict[str, Any]] = {
    7: {
        "target_xy": (173.00, 174.50),
        "reason": "Lift out of -0.59m sink and clear #409 spr_barrel (0.73m -> 2.40m) on courtyard side of sally door",
    },
    25: {
        "target_xy": (151.00, 146.00),
        "reason": "Shift 1.0m west off 51.0 deg steep AI-Mesh face f#3767 onto walkable 13.5 deg face f#1058",
    },
    27: {
        "target_xy": (168.00, 164.00),
        "reason": "Shift 2.0m west clear of #105 spr_french_cannon (0.54m -> 2.46m) onto flat 2.8 deg face f#1196",
    },
    32: {"target_xy": None, "reason": "Unified walker EP Z-grounding to AI-Mesh"},
    33: {"target_xy": None, "reason": "Unified walker EP Z-grounding to AI-Mesh (note: spr_piano01 @ 1.26m for live check)"},
    34: {"target_xy": None, "reason": "Unified walker EP Z-grounding to AI-Mesh"},
    35: {"target_xy": None, "reason": "Unified walker EP Z-grounding to AI-Mesh"},
    36: {
        "target_xy": (174.50, 98.50),
        "reason": "Relocate out of dual spr_city_horse_rack_a (#313/#314) gap onto open street (nearest rack 3.66m)",
    },
    37: {"target_xy": None, "reason": "Unified walker EP Z-grounding to AI-Mesh"},
    38: {"target_xy": None, "reason": "Unified walker EP Z-grounding to AI-Mesh"},
    39: {
        "target_xy": None,
        "reason": "Ground +1.08m floating walker EP on open slope f#1094 to exact AI-Mesh Z",
    },
}

PASSAGE_MENU_LABELS: Dict[int, str] = {
    4: "town_tavern",
    5: "town_merchant",
    6: "town_arena",
    7: "town_dungeon",
}


def query_mesh_at_xy(
    verts: List[Tuple[float, float, float]],
    faces: List[Any],
    x: float,
    y: float,
) -> List[Dict[str, Any]]:
    hits = []
    for fi, f in enumerate(faces):
        fv = f[0]
        pts = [verts[i] for i in fv]
        if tsa.point_in_poly_2d(x, y, [(p[0], p[1]) for p in pts]):
            fz = tsa.face_z_at_xy(verts, fv, x, y)
            sl = tsa.face_slope_deg(verts, fv)
            nz = tsa.face_normal_z(verts, fv)
            hits.append({"face_idx": fi, "z": fz, "slope_deg": sl, "nz": nz})
    return hits


def nearest_props(
    objs: List[Any],
    x: float,
    y: float,
    z: float,
    radius: float = 6.0,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    out = []
    for idx, o in enumerate(objs):
        if o[0] != 0:
            continue
        ox, oy, oz = asc.get_origin(o[2])
        dxy = math.hypot(ox - x, oy - y)
        if dxy <= radius:
            out.append(
                {
                    "obj_idx": idx,
                    "name": o[3],
                    "dxy_m": round(dxy, 3),
                    "dz_m": round(oz - z, 3),
                    "pos": [round(ox, 3), round(oy, 3), round(oz, 3)],
                }
            )
    out.sort(key=lambda r: r["dxy_m"])
    return out[:limit]


def audit_aimesh_health(
    verts: List[Tuple[float, float, float]],
    faces: List[Any],
) -> Dict[str, Any]:
    edge_to_faces: Dict[Tuple[int, int], List[int]] = collections.defaultdict(list)
    inv_count = 0
    steep_count = 0
    for fi, f in enumerate(faces):
        fv = f[0]
        n = len(fv)
        for i in range(n):
            a, b = fv[i], fv[(i + 1) % n]
            key = (a, b) if a < b else (b, a)
            edge_to_faces[key].append(fi)
        if tsa.face_normal_z(verts, fv) <= 0.0:
            inv_count += 1
        if tsa.face_slope_deg(verts, fv) > 45.0:
            steep_count += 1

    non_manifold = sum(1 for v in edge_to_faces.values() if len(v) > 2)
    adj: Dict[int, set] = collections.defaultdict(set)
    for flist in edge_to_faces.values():
        if len(flist) >= 2:
            for i in range(len(flist)):
                for j in range(i + 1, len(flist)):
                    adj[flist[i]].add(flist[j])
                    adj[flist[j]].add(flist[i])

    seen = set()
    comp_sizes = []
    for fi in range(len(faces)):
        if fi in seen:
            continue
        q = collections.deque([fi])
        seen.add(fi)
        sz = 0
        while q:
            u = q.popleft()
            sz += 1
            for v in adj.get(u, ()):
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        comp_sizes.append(sz)
    comp_sizes.sort(reverse=True)
    return {
        "verts": len(verts),
        "faces": len(faces),
        "connected_components": len(comp_sizes),
        "largest_component_faces": comp_sizes[0] if comp_sizes else 0,
        "inverted_normal_faces": inv_count,
        "non_manifold_edges": non_manifold,
        "steep_faces_gt_45deg": steep_count,
    }


def calibrate_sco_bytes(raw: bytes) -> Tuple[bytes, Dict[str, Any]]:
    magic, ver, _nobj, objs, tail = asc.parse_sco_bytes(raw)
    verts, edges, faces, _gp_rest = tsa.parse_tail_aimesh(tail)

    before_sha = hashlib.sha256(raw).hexdigest()
    tail_sha = hashlib.sha256(tail).hexdigest()

    ep_index_by_no: Dict[int, int] = {}
    for idx, o in enumerate(objs):
        if o[0] == 1:
            ep_index_by_no[o[4]] = idx

    calibrations: List[Dict[str, Any]] = []
    for ep_no in sorted(BATCH1_EP_TARGETS.keys()):
        if ep_no not in ep_index_by_no:
            raise RuntimeError(f"EP {ep_no} not found in scn_town_10_center.sco")
        obj_idx = ep_index_by_no[ep_no]
        o = objs[obj_idx]
        spec = BATCH1_EP_TARGETS[ep_no]

        ox, oy, oz = asc.get_origin(o[2])
        before_hits = query_mesh_at_xy(verts, faces, ox, oy)
        if not before_hits:
            raise RuntimeError(f"EP {ep_no} original XY ({ox:.2f}, {oy:.2f}) has no AI-Mesh face")
        b_hit = before_hits[0]

        if spec["target_xy"] is not None:
            nx, ny = spec["target_xy"]
        else:
            nx, ny = ox, oy

        after_hits = query_mesh_at_xy(verts, faces, nx, ny)
        if not after_hits:
            raise RuntimeError(f"EP {ep_no} target XY ({nx:.2f}, {ny:.2f}) has no AI-Mesh face")
        a_hit = after_hits[0]
        nz = float(a_hit["z"])

        # Update origin while preserving rotation/scale/metadata verbatim.
        o[2] = asc.set_origin(o[2], float(nx), float(ny), nz)
        fx, fy, fz = asc.get_origin(o[2])  # float32 round-trip exact value

        calibrations.append(
            {
                "ep_no": ep_no,
                "obj_idx": obj_idx,
                "reason": spec["reason"],
                "before": {
                    "pos": [round(ox, 4), round(oy, 4), round(oz, 4)],
                    "mesh_face": b_hit["face_idx"],
                    "mesh_z": round(b_hit["z"], 4),
                    "dz_m": round(oz - b_hit["z"], 4),
                    "slope_deg": round(b_hit["slope_deg"], 2),
                },
                "after": {
                    "pos": [round(fx, 4), round(fy, 4), round(fz, 4)],
                    "mesh_face": a_hit["face_idx"],
                    "mesh_z": round(a_hit["z"], 4),
                    "dz_m": round(fz - a_hit["z"], 4),
                    "slope_deg": round(a_hit["slope_deg"], 2),
                    "shift_xy_m": round(math.hypot(fx - ox, fy - oy), 4),
                    "nearest_props": nearest_props(objs, fx, fy, fz, radius=6.0, limit=3),
                },
            }
        )

    # Audit Passages (read-only in Batch 1; flagged for live in-game doorway verification).
    passages_live_check: List[Dict[str, Any]] = []
    for idx, o in enumerate(objs):
        if o[0] != 5:
            continue
        px, py, pz = asc.get_origin(o[2])
        menu_no = o[5]
        hits = query_mesh_at_xy(verts, faces, px, py)
        hit = hits[0] if hits else None
        passages_live_check.append(
            {
                "obj_idx": idx,
                "menu_item_no": menu_no,
                "menu_name": PASSAGE_MENU_LABELS.get(menu_no, f"menu_{menu_no}"),
                "modified_in_batch1": False,
                "pos": [round(px, 4), round(py, 4), round(pz, 4)],
                "mesh_face": hit["face_idx"] if hit else None,
                "mesh_z": round(hit["z"], 4) if hit else None,
                "dz_m": round(pz - hit["z"], 4) if hit else None,
                "slope_deg": round(hit["slope_deg"], 2) if hit else None,
                "nearby_props": nearest_props(objs, px, py, pz, radius=6.0, limit=4),
                "live_check_note": (
                    "Verify in-game doorway interaction prompt & barrier clearance before any Z change"
                    if menu_no in (4, 5, 7)
                    else "Reference baseline passage"
                ),
            }
        )

    out_bytes = asc.pack_sco_bytes(magic, ver, objs, tail)
    after_sha = hashlib.sha256(out_bytes).hexdigest()

    # Verify AI-Mesh tail untouched bit-for-bit.
    _, _, _, _, out_tail = asc.parse_sco_bytes(out_bytes)
    assert hashlib.sha256(out_tail).hexdigest() == tail_sha, "AI-Mesh tail mutated unexpectedly!"

    report = {
        "scene": "scn_town_10_center.sco",
        "batch": "peacetime-p1-ep-calibration",
        "header": {"magic": hex(magic), "version": ver, "object_count": len(objs)},
        "sha256_before": before_sha,
        "sha256_after": after_sha,
        "aimesh_tail_sha256": tail_sha,
        "aimesh_health": audit_aimesh_health(verts, faces),
        "calibrated_entry_points": calibrations,
        "passages_live_check": passages_live_check,
    }
    return out_bytes, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate peacetime Tulga (scn_town_10_center.sco) Batch 1 EPs.")
    parser.add_argument("--sco", type=Path, default=DEFAULT_SCO, help="Path to scn_town_10_center.sco")
    parser.add_argument("--audit-json", type=Path, default=DEFAULT_AUDIT_JSON, help="Output audit JSON path")
    parser.add_argument("--check-only", action="store_true", help="Do not write .sco; only emit report / check")
    args = parser.parse_args()

    raw = args.sco.read_bytes()
    out_bytes, report = calibrate_sco_bytes(raw)

    # Idempotency self-check (2nd pass must be byte-identical to 1st pass).
    out_bytes_2, _ = calibrate_sco_bytes(out_bytes)
    if out_bytes_2 != out_bytes:
        raise RuntimeError("Non-idempotent calibration detected on 2nd pass!")
    report["idempotent_2pass_byte_identical"] = True

    if not args.check_only:
        args.sco.write_bytes(out_bytes)

    args.audit_json.parent.mkdir(parents=True, exist_ok=True)
    args.audit_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"[OK] {args.sco.name}: calibrated {len(report['calibrated_entry_points'])} EPs | "
        f"sha256={report['sha256_after']} | 2-pass idempotent=True | "
        f"passages untouched={len(report['passages_live_check'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
