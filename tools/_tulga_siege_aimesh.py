#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tulga (town_10) & Custom Battle #19 (scn_qb_narra_goldrush_siege) AI-Mesh Rebuilder
===================================================================================
Reconstructs a strictly 2-manifold, end-to-end connected Warband AI Mesh on top of
1866_Ultimate_WB `scn_oa_village_39.sco`'s native AI mesh:

  1. Carves out 20 wall-piercing AI faces inside the foot-of-hill bottleneck
     (`spr_city_house_a` + `spr_stagecoach` dead-zone at X=[197..209.5], Y=[116.5..127])
     so units cleanly bypass via the wide eastern street instead of jamming under the porch.
  2. Carves out >42-deg unwalkable south cliff faces (X=[160..212], Y=[122..146], Z=[6.5..19.5])
     so attackers never blindly suicide-charge into the sheer cliff face.
  3. Edge-stitches a true 3D multi-level Saloon + Cliff Ladder navigation network measured
     directly from `saloon_c` and `siege_ladder_move_10m` world-space raycasts:
       - 1F floor slot stitch (f#1187) -> L-shaped indoor staircase (Z 5.95 -> 6.84 -> 9.85)
       - 2F interior south gallery -> 2F south doorway (X=172.1..173.4, Y=106.5) -> 2F front balcony
       - Dual independent exterior routes around 2F:
           * Branch A (West): West 2F balcony (X=163.2..164.6) -> NW exterior stair (Z 9.98 -> 13.35)
           * Branch B (East): East 2F balcony (X=182.2..183.4) -> NE exterior stair (Z 10.16 -> 13.36)
       - Saloon North Roof convergence deck (X=168.8..178.8, Y=121.0..122.2, Z=13.48)
       - 10m Cliff Siege Ladder ramp (X=171.3..173.0, Y=122.0..129.9, Z=13.44 -> 20.74)
       - Welded directly onto hilltop cliff-edge AI faces (f#8433 / f#8435, Z~20.9m)
"""

import heapq
import math
import struct
from collections import defaultdict


def parse_tail_aimesh(tail: bytes):
    ai_sz = struct.unpack_from("<I", tail, 0)[0]
    ai = tail[4 : 4 + ai_sz]
    gp_rest = tail[4 + ai_sz :]

    p = 0
    nv = struct.unpack_from("<I", ai, p)[0]
    p += 4
    verts = [struct.unpack_from("<3f", ai, p + 12 * i) for i in range(nv)]
    p += 12 * nv

    ne = struct.unpack_from("<I", ai, p)[0]
    p += 4
    edges = [struct.unpack_from("<5I", ai, p + 20 * i) for i in range(ne)]
    p += 20 * ne

    nf = struct.unpack_from("<I", ai, p)[0]
    p += 4
    faces = []
    for _ in range(nf):
        n = struct.unpack_from("<I", ai, p)[0]
        p += 4
        vs = list(struct.unpack_from(f"<{n}I", ai, p))
        p += 4 * n
        es = list(struct.unpack_from(f"<{n}I", ai, p))
        p += 4 * n
        fu, fe = struct.unpack_from("<2I", ai, p)
        p += 8
        faces.append((vs, fu, fe))
    assert p == len(ai), f"AI mesh parse mismatch: {p} vs {len(ai)}"
    return verts, edges, faces, gp_rest


def pack_tail_aimesh(verts, faces, gp_rest: bytes):
    """Rebuild canonical unique edge table & pack valid Warband AI mesh + ground paint tail."""
    used_v = sorted({v for vs, _, _ in faces for v in vs})
    v_remap = {old: new for new, old in enumerate(used_v)}
    new_verts = [verts[old] for old in used_v]

    edge_map = {}
    edge_list = []
    edge_faces = []
    face_records = []

    for vs, fu, fe in faces:
        nvs = [v_remap[v] for v in vs]
        n = len(nvs)
        es = []
        fi_new = len(face_records)
        for k in range(n):
            a, b = nvs[k], nvs[(k + 1) % n]
            key = (a, b) if a < b else (b, a)
            ei = edge_map.get(key)
            if ei is None:
                ei = len(edge_list)
                edge_map[key] = ei
                edge_list.append(key)
                edge_faces.append([fi_new])
            else:
                edge_faces[ei].append(fi_new)
            es.append(ei)
        face_records.append((nvs, es, fu, fe))

    bad_edges = [(ei, edge_list[ei], fids) for ei, fids in enumerate(edge_faces) if len(fids) > 2]
    assert not bad_edges, f"Non-manifold AI mesh edges detected ({len(bad_edges)}): {bad_edges[:5]}"

    ai = bytearray()
    ai.extend(struct.pack("<I", len(new_verts)))
    for x, y, z in new_verts:
        ai.extend(struct.pack("<3f", x, y, z))
    ai.extend(struct.pack("<I", len(edge_list)))
    for a, b in edge_list:
        ai.extend(struct.pack("<5I", 0xFFFFFFFF, a, b, 0xFFFFFFFF, 0xFFFFFFFF))
    ai.extend(struct.pack("<I", len(face_records)))
    for nvs, es, fu, fe in face_records:
        n = len(nvs)
        ai.extend(struct.pack("<I", n))
        ai.extend(struct.pack(f"<{n}I", *nvs))
        ai.extend(struct.pack(f"<{n}I", *es))
        ai.extend(struct.pack("<2I", fu, fe))

    out = bytearray()
    out.extend(struct.pack("<I", len(ai)))
    out.extend(ai)
    out.extend(gp_rest)
    return bytes(out), new_verts, edge_list, face_records, edge_faces


def face_slope_deg(verts, vs):
    pa, pb, pc = verts[vs[0]], verts[vs[1]], verts[vs[2]]
    ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
    vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-6:
        return 0.0
    return math.degrees(math.acos(min(1.0, max(0.0, abs(nz) / ln))))


def face_center(verts, vs):
    n = len(vs)
    return (
        sum(verts[v][0] for v in vs) / n,
        sum(verts[v][1] for v in vs) / n,
        sum(verts[v][2] for v in vs) / n,
    )


def rebuild_tulga_siege_aimesh(tail: bytes, verbose: bool = True) -> bytes:
    verts, _edges, orig_faces, gp_rest = parse_tail_aimesh(tail)
    verts = list(verts)

    def add_v(x, y, z):
        idx = len(verts)
        verts.append((float(x), float(y), float(z)))
        return idx

    saloon_1f_fi = None
    cliff_top_fi = None
    for fi, (vs, fu, fe) in enumerate(orig_faces):
        cx, cy, cz = face_center(verts, vs)
        if abs(cx - 167.0) < 0.8 and abs(cy - 113.0) < 0.8 and 5.0 < cz < 6.5:
            saloon_1f_fi = fi
        if abs(cx - 171.5) < 0.8 and abs(cy - 130.5) < 0.8 and 19.5 < cz < 21.8:
            cliff_top_fi = fi
    assert saloon_1f_fi is not None, "Could not locate Saloon 1F base AI face (f#1187)"
    assert cliff_top_fi is not None, "Could not locate Cliff Ladder top AI face (f#8433)"

    protected_top = set()
    for fi, (vs, fu, fe) in enumerate(orig_faces):
        cx, cy, cz = face_center(verts, vs)
        if 166.0 <= cx <= 182.0 and 129.0 <= cy <= 140.0 and cz >= 19.4:
            protected_top.add(fi)
    protected_top.add(cliff_top_fi)

    kept_faces = []
    removed_house = 0
    removed_cliff = 0
    for fi, (vs, fu, fe) in enumerate(orig_faces):
        if fi == saloon_1f_fi:
            continue
        if fi in protected_top:
            kept_faces.append((vs, fu, fe))
            continue
        cx, cy, cz = face_center(verts, vs)
        if 197.0 <= cx <= 209.5 and 116.5 <= cy <= 127.0 and cz < 8.5:
            removed_house += 1
            continue
        if 160.0 <= cx <= 212.0 and 122.0 <= cy <= 146.0 and 6.5 <= cz <= 19.5:
            if face_slope_deg(verts, vs) > 42.0:
                removed_cliff += 1
                continue
        if 169.0 <= cx <= 176.0 and 127.5 <= cy <= 130.0 and cz < 19.2:
            removed_cliff += 1
            continue
        kept_faces.append((vs, fu, fe))

    s_vs, s_fu, s_fe = orig_faces[saloon_1f_fi]

    def pick_corner(vs_list, tx, ty):
        return min(vs_list, key=lambda v: (verts[v][0] - tx) ** 2 + (verts[v][1] - ty) ** 2)

    v_sw = pick_corner(s_vs, 164.0, 110.0)
    v_se = pick_corner(s_vs, 170.0, 110.0)
    v_ne = pick_corner(s_vs, 170.0, 116.0)
    v_nw = pick_corner(s_vs, 164.0, 116.0)

    slot_sw = add_v(165.0, 113.5, 5.95)
    slot_se = add_v(168.5, 113.5, 5.95)
    slot_ne = add_v(168.5, 114.7, 5.95)
    slot_nw = add_v(165.0, 114.7, 5.95)

    kept_faces.append(([v_sw, v_se, slot_se, slot_sw], s_fu, s_fe))
    kept_faces.append(([v_se, v_ne, slot_ne, slot_se], s_fu, s_fe))
    kept_faces.append(([v_ne, v_nw, slot_nw, slot_ne], s_fu, s_fe))
    kept_faces.append(([v_nw, v_sw, slot_sw, slot_nw], s_fu, s_fe))

    new_faces = []

    def add_quad(a, b, c, d):
        new_faces.append(([a, b, c, d], 1, 0))

    def build_strip(start_pair, pairs):
        cur_a, cur_b = start_pair
        for nxt_a, nxt_b in pairs:
            add_quad(cur_a, cur_b, nxt_b, nxt_a)
            cur_a, cur_b = nxt_a, nxt_b
        return cur_a, cur_b

    st_w1_s = add_v(167.2, 113.5, 6.48)
    st_w1_n = add_v(167.2, 114.7, 6.48)
    land_se = add_v(166.4, 113.5, 6.84)
    land_ne = add_v(166.4, 114.7, 6.84)
    land_sw = add_v(165.1, 113.5, 6.84)
    land_nw = add_v(165.1, 114.7, 6.84)

    build_strip((slot_se, slot_ne), [(st_w1_s, st_w1_n), (land_se, land_ne), (land_sw, land_nw)])

    st_s1_w = add_v(165.1, 112.3, 7.55)
    st_s1_e = add_v(166.4, 112.3, 7.55)
    st_s2_w = add_v(165.1, 111.1, 8.32)
    st_s2_e = add_v(166.4, 111.1, 8.32)
    st_s3_w = add_v(165.1, 109.8, 9.15)
    st_s3_e = add_v(166.4, 109.8, 9.15)
    f2_top_nw = add_v(165.1, 108.6, 9.85)
    f2_top_ne = add_v(166.4, 108.6, 9.85)
    f2_top_sw = add_v(165.1, 107.3, 9.85)
    f2_top_se = add_v(166.4, 107.3, 9.85)

    build_strip(
        (land_sw, land_se),
        [
            (st_s1_w, st_s1_e),
            (st_s2_w, st_s2_e),
            (st_s3_w, st_s3_e),
            (f2_top_nw, f2_top_ne),
            (f2_top_sw, f2_top_se),
        ],
    )

    f2_mid_n = add_v(169.3, 108.6, 9.85)
    f2_mid_s = add_v(169.3, 107.3, 9.85)
    f2_dr_nw = add_v(172.1, 108.6, 9.85)
    f2_dr_sw = add_v(172.1, 107.3, 9.85)
    f2_dr_ne = add_v(173.4, 108.6, 9.85)
    f2_dr_se = add_v(173.4, 107.3, 9.85)

    build_strip((f2_top_ne, f2_top_se), [(f2_mid_n, f2_mid_s), (f2_dr_nw, f2_dr_sw), (f2_dr_ne, f2_dr_se)])

    bal_hub_nw = add_v(172.1, 105.8, 9.98)
    bal_hub_ne = add_v(173.4, 105.8, 9.98)
    bal_hub_sw = add_v(172.1, 104.8, 9.98)
    bal_hub_se = add_v(173.4, 104.8, 9.98)

    build_strip((f2_dr_sw, f2_dr_se), [(bal_hub_nw, bal_hub_ne), (bal_hub_sw, bal_hub_se)])

    a_s1_n = add_v(168.2, 105.8, 9.98)
    a_s1_s = add_v(168.2, 104.8, 9.98)
    a_sw_ne = add_v(164.5, 105.8, 9.98)
    a_sw_se = add_v(164.5, 104.8, 9.98)
    a_sw_nw = add_v(163.2, 105.8, 9.98)
    a_sw_sw = add_v(163.2, 104.8, 9.98)
    build_strip((bal_hub_nw, bal_hub_sw), [(a_s1_n, a_s1_s), (a_sw_ne, a_sw_se), (a_sw_nw, a_sw_sw)])

    a_w_pairs = []
    for wy in (109.5, 113.5, 117.5, 121.0, 122.5, 123.5):
        a_w_pairs.append((add_v(163.2, wy, 9.98), add_v(164.5, wy, 9.98)))
    build_strip((a_sw_nw, a_sw_ne), a_w_pairs)
    a_nw_sw, a_nw_se = a_w_pairs[-2]
    a_nw_nw, a_nw_ne = a_w_pairs[-1]

    a_st_pairs = [
        (add_v(165.4, 122.5, 9.98), add_v(165.4, 123.5, 9.98)),
        (add_v(166.5, 122.5, 11.10), add_v(166.5, 123.5, 11.10)),
        (add_v(167.6, 122.5, 12.28), add_v(167.6, 123.5, 12.28)),
        (add_v(168.8, 122.2, 13.38), add_v(168.8, 123.3, 13.38)),
    ]
    build_strip((a_nw_se, a_nw_ne), a_st_pairs)
    roof_w_s, roof_w_n = a_st_pairs[-1]

    b_s1_n = add_v(178.0, 105.8, 9.98)
    b_s1_s = add_v(178.0, 104.8, 9.98)
    b_se_nw = add_v(182.2, 105.8, 9.98)
    b_se_sw = add_v(182.2, 104.8, 9.98)
    b_se_ne = add_v(183.4, 105.8, 9.98)
    b_se_se = add_v(183.4, 104.8, 9.98)
    build_strip((bal_hub_ne, bal_hub_se), [(b_s1_n, b_s1_s), (b_se_nw, b_se_sw), (b_se_ne, b_se_se)])

    b_e_pairs = []
    for wy in (109.5, 113.5, 117.5, 120.5, 121.7, 122.7):
        b_e_pairs.append((add_v(182.2, wy, 9.98), add_v(183.4, wy, 9.98)))
    build_strip((b_se_nw, b_se_ne), b_e_pairs)
    b_ne_sw, b_ne_se = b_e_pairs[-2]
    b_ne_nw, b_ne_ne = b_e_pairs[-1]

    b_st_pairs = [
        (add_v(181.2, 121.7, 11.10), add_v(181.2, 122.7, 11.10)),
        (add_v(180.1, 121.7, 12.35), add_v(180.1, 122.7, 12.35)),
        (add_v(178.8, 121.2, 13.45), add_v(178.8, 122.4, 13.45)),
    ]
    build_strip((b_ne_sw, b_ne_nw), b_st_pairs)
    roof_e_s, roof_e_n = b_st_pairs[-1]

    lad_foot_sw = add_v(171.3, 121.2, 13.48)
    lad_foot_nw = add_v(171.3, 122.2, 13.44)
    lad_foot_se = add_v(173.0, 121.2, 13.48)
    lad_foot_ne = add_v(173.0, 122.2, 13.44)

    add_quad(roof_w_s, roof_w_n, lad_foot_nw, lad_foot_sw)
    add_quad(lad_foot_sw, lad_foot_nw, lad_foot_ne, lad_foot_se)
    add_quad(lad_foot_se, lad_foot_ne, roof_e_n, roof_e_s)

    kept_edge_cnt = defaultdict(int)
    for kvs, _, _ in kept_faces:
        n = len(kvs)
        for k in range(n):
            a, b = kvs[k], kvs[(k + 1) % n]
            kept_edge_cnt[(a, b) if a < b else (b, a)] += 1

    free_lip_edges = []
    for fi, (kvs, _, _) in enumerate(kept_faces):
        n = len(kvs)
        for k in range(n):
            a, b = kvs[k], kvs[(k + 1) % n]
            ek = (a, b) if a < b else (b, a)
            if kept_edge_cnt[ek] == 1:
                mx = 0.5 * (verts[a][0] + verts[b][0])
                my = 0.5 * (verts[a][1] + verts[b][1])
                mz = 0.5 * (verts[a][2] + verts[b][2])
                if 169.5 <= mx <= 175.5 and 128.5 <= my <= 131.5 and mz >= 19.0:
                    d = math.hypot(mx - 172.2, my - 129.9)
                    free_lip_edges.append((d, a, b, mx, my, mz))
    assert free_lip_edges, "No free hilltop boundary edge found near ladder top (172.2, 129.9)!"
    free_lip_edges.sort()
    _, lip_a, lip_b, lmx, lmy, lmz = free_lip_edges[0]
    if verts[lip_a][0] <= verts[lip_b][0]:
        lip_w, lip_e = lip_a, lip_b
    else:
        lip_w, lip_e = lip_b, lip_a

    lad_steps = [
        (add_v(171.3, 124.2, 15.25), add_v(173.0, 124.2, 15.25)),
        (add_v(171.3, 126.2, 17.10), add_v(173.0, 126.2, 17.10)),
        (add_v(171.4, 128.2, 18.95), add_v(173.1, 128.2, 18.95)),
        (lip_w, lip_e),
    ]
    build_strip((lad_foot_nw, lad_foot_ne), lad_steps)

    all_faces = kept_faces + new_faces
    new_tail, c_verts, c_edges, c_faces, c_efaces = pack_tail_aimesh(verts, all_faces, gp_rest)

    adj = defaultdict(list)
    for ei, fids in enumerate(c_efaces):
        if len(fids) == 2:
            f0, f1 = fids
            c0 = face_center(c_verts, c_faces[f0][0])
            c1 = face_center(c_verts, c_faces[f1][0])
            w = math.sqrt((c0[0] - c1[0]) ** 2 + (c0[1] - c1[1]) ** 2 + (c0[2] - c1[2]) ** 2)
            adj[f0].append((f1, w))
            adj[f1].append((f0, w))

    def nearest_face(tx, ty, tz=None):
        best_fi = None
        best_d = 1e18
        for fi, (fvs, _, _, _) in enumerate(c_faces):
            cx, cy, cz = face_center(c_verts, fvs)
            d = (cx - tx) ** 2 + (cy - ty) ** 2 + (9.0 * (cz - tz) ** 2 if tz is not None else 0.0)
            if d < best_d:
                best_d = d
                best_fi = fi
        return best_fi, math.sqrt(best_d)

    def shortest_dist(fi_src, fi_dst):
        dist = {fi_src: 0.0}
        pq = [(0.0, fi_src)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == fi_dst:
                return d
            if d > dist.get(u, 1e18):
                continue
            for v, w in adj[u]:
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        return None

    checks = [
        ("N01 -> Saloon 1F",                (255.0, 64.0, 5.1),   (168.5, 114.1, 6.0)),
        ("Saloon 1F -> 2F Branch A (West)", (168.5, 114.1, 6.0),  (163.8, 112.5, 10.0)),
        ("Saloon 1F -> 2F Branch B (East)", (168.5, 114.1, 6.0),  (182.8, 112.0, 10.0)),
        ("2F Branch A -> Roof Ladder Foot", (163.8, 112.5, 10.0), (172.1, 121.8, 13.5)),
        ("2F Branch B -> Roof Ladder Foot", (182.8, 112.0, 10.0), (172.1, 121.8, 13.5)),
        ("Roof Ladder Foot -> Hilltop N14", (172.1, 121.8, 13.5), (178.0, 134.0, 21.2)),
        ("Hilltop N14 -> Fort Redoubt N21", (178.0, 134.0, 21.2), (170.4, 164.3, 22.0)),
    ]
    for label, p0, p1 in checks:
        f0, _ = nearest_face(*p0)
        f1, _ = nearest_face(*p1)
        d = shortest_dist(f0, f1)
        assert d is not None, f"AI Mesh connectivity BROKEN for {label}!"
        if verbose:
            print(f"    [Tulga AI-Mesh Check] {label:32s}: CONNECTED ({d:6.1f}m)")

    if verbose:
        print(
            f"  [Tulga AI-Mesh Rebuilt] verts={len(c_verts)} edges={len(c_edges)} faces={len(c_faces)} "
            f"(carved house={removed_house}, cliff={removed_cliff}, added_saloon_ladder={len(new_faces)}, "
            f"lip=({lmx:.1f},{lmy:.1f},{lmz:.1f}))"
        )
    return new_tail


if __name__ == "__main__":
    import sys

    sys.path.insert(0, "/home/wxm/.gemini/config/skills/warband-scene-migration-sop/scripts")
    import sco_inspect as si

    donor = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/1866_Ultimate_WB/SceneObj/scn_oa_village_39.sco"
    _, _, _, tail = si.parse_sco(donor)
    rebuild_tulga_siege_aimesh(tail, verbose=True)
