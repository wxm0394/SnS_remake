#!/usr/bin/env python3
"""
Extract Mancatcher (with front spiky ball removed, keeping rear carriage + bogie wheel islands tagged)
and mech_walker_2 (L/R armored steel legs only, bones 1 & 4, full 1.0x scale), plus generate
the crisp 1024x1024 Victorian Pressure Gauge (needle-free dial for 3D physical pointer!) &
Heavy Steampunk Machinery atlas PNG/DDS.
"""
import collections
import json
import math
import os
import struct
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
BW_MECH_BRF = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/Barbed Wire/Resource/a.mechs.brf"
CACHE_DIR = os.path.join(LAB_DIR, "tools", "phase1_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
import pack_innsmouth_gear as pig


def parse_full_mesh(raw: bytes):
    """Parse any Warband BRF mesh raw payload -> dict with positions, rig, vtx(p,col,n,u,v), tris."""
    pos = 0
    l = struct.unpack_from("<I", raw, pos)[0]; name = raw[pos+4:pos+4+l].decode("latin1"); pos += 4 + l
    flags = struct.unpack_from("<I", raw, pos)[0]; pos += 4
    l2 = struct.unpack_from("<I", raw, pos)[0]; mat = raw[pos+4:pos+4+l2].decode("latin1"); pos += 4 + l2
    npos = struct.unpack_from("<I", raw, pos)[0]; pos += 4
    pts = [struct.unpack_from("<3f", raw, pos + 12 * i) for i in range(npos)]; pos += 12 * npos

    nrig = struct.unpack_from("<I", raw, pos)[0]; pos += 4
    rig = {}
    for _ in range(nrig):
        bid, nw = struct.unpack_from("<2I", raw, pos); pos += 8
        for k in range(nw):
            vi, w = struct.unpack_from("<If", raw, pos + 8 * k)
            rig.setdefault(vi, []).append((bid, w))
        pos += 8 * nw

    nfr = struct.unpack_from("<I", raw, pos)[0]; pos += 4
    for _ in range(nfr):
        pos += 4
        np = struct.unpack_from("<I", raw, pos)[0]; pos += 4 + 12 * np
        nn = struct.unpack_from("<I", raw, pos)[0]; pos += 4 + 12 * nn

    nvr = struct.unpack_from("<I", raw, pos)[0]; pos += 4
    stride = None
    nt = 0
    for st in (28, 36, 40, 24, 44):
        end_v = pos + nvr * st
        if end_v + 4 <= len(raw):
            cand_nt = struct.unpack_from("<i", raw, end_v)[0]
            if cand_nt > 0 and end_v + 4 + cand_nt * 12 == len(raw):
                stride = st
                nt = cand_nt
                break
    assert stride is not None, f"Could not detect vertex stride for {name}"
    vtx = []
    for i in range(nvr):
        p_idx, col, nx, ny, nz, u, v = struct.unpack_from("<iI3f2f", raw, pos + i * stride)
        vtx.append((p_idx, col, nx, ny, nz, u, v))
    pos += nvr * stride + 4
    tris = [struct.unpack_from("<3i", raw, pos + i * 12) for i in range(nt)]
    return {"name": name, "flags": flags, "mat": mat, "pts": pts, "rig": rig, "vtx": vtx, "tris": tris}


def compact_submesh(pts, vtx, tris, keep_tri_mask, extra_tag_fn=None):
    used_v = {}
    used_p = {}
    new_pts = []
    new_tags = []
    new_vtx = []
    new_tris = []
    for ti, keep in enumerate(keep_tri_mask):
        if not keep:
            continue
        tri_out = []
        for vi in tris[ti]:
            if vi not in used_v:
                p_idx, col, nx, ny, nz, u, v = vtx[vi]
                if p_idx not in used_p:
                    used_p[p_idx] = len(new_pts)
                    new_pts.append(pts[p_idx])
                    if extra_tag_fn is not None:
                        new_tags.append(extra_tag_fn(p_idx))
                used_v[vi] = len(new_vtx)
                new_vtx.append((used_p[p_idx], col, nx, ny, nz, u, v))
            tri_out.append(used_v[vi])
        new_tris.append(tuple(tri_out))
    out = {"pts": new_pts, "vtx": new_vtx, "tris": new_tris}
    if extra_tag_fn is not None:
        out["tags"] = new_tags
    return out


def extract_mancatcher_trimmed():
    """
    Remove front spiky coronavirus ball AND tag front-wheel island (`front_wheel`) vs body (`body`)
    so the Brunton builder can tuck the front wheels cleanly back behind the giant 2m front walker legs!
    """
    s = pig.scan_brf_file(os.path.join(LAB_DIR, "Resource", "solidandshade.brf"), store_raw=True)
    m = parse_full_mesh(s["mesh"]["Mancatcher"]["raw"])
    pts, vtx, tris = m["pts"], m["vtx"], m["tris"]

    adj = collections.defaultdict(list)
    for a, b, c in tris:
        pa, pb, pc = vtx[a][0], vtx[b][0], vtx[c][0]
        adj[pa].extend((pb, pc)); adj[pb].extend((pa, pc)); adj[pc].extend((pa, pb))

    comp_id = {}
    comp_stats = {}
    cid = 0
    for i in range(len(pts)):
        if i in comp_id:
            continue
        q = [i]; comp_id[i] = cid; cur = []
        while q:
            u = q.pop(); cur.append(u)
            for w in adj[u]:
                if w not in comp_id:
                    comp_id[w] = cid; q.append(w)
        comp_stats[cid] = (len(cur), min(pts[u][1] for u in cur), max(pts[u][1] for u in cur))
        cid += 1

    spike_cids = {c for c, (_, _, my) in comp_stats.items() if my > 2.60}
    ball_barrel_cids = {c for c, (_, _, my) in comp_stats.items() if 2.30 < my <= 2.60}
    front_wheel_cids = {c for c, (nv, miny, maxy) in comp_stats.items() if nv > 700 and miny > 0.10}
    print(f"Mancatcher islands: total={cid}, spike={spike_cids}, ball_barrel={ball_barrel_cids}, front_wheel={front_wheel_cids}")

    mask = []
    for a, b, c in tris:
        pa, pb, pc = vtx[a][0], vtx[b][0], vtx[c][0]
        ci = comp_id[pa]
        if ci in spike_cids:
            mask.append(False)
            continue
        if ci in ball_barrel_cids:
            # Slice off entire spiky ball cleanly at Y > 0.88 (front high-pressure boiler replaces it!)
            if max(pts[pa][1], pts[pb][1], pts[pc][1]) > 0.90:
                mask.append(False)
                continue
        mask.append(True)

    trimmed = compact_submesh(
        pts, vtx, tris, mask,
        extra_tag_fn=lambda pi: "front_wheel" if comp_id[pi] in front_wheel_cids else "body",
    )
    xs = [p[0] for p in trimmed["pts"]]
    ys = [p[1] for p in trimmed["pts"]]
    zs = [p[2] for p in trimmed["pts"]]
    print(f"Mancatcher trimmed: {len(trimmed['pts'])} pts, {len(trimmed['tris'])} tris | X[{min(xs):.2f},{max(xs):.2f}] Y[{min(ys):.2f},{max(ys):.2f}] Z[{min(zs):.2f},{max(zs):.2f}]")
    return trimmed


def extract_walker_legs():
    s = pig.scan_brf_file(BW_MECH_BRF, store_raw=True)
    m = parse_full_mesh(s["mesh"]["mech_walker_2"]["raw"])
    pts, vtx, tris, rig = m["pts"], m["vtx"], m["tris"], m["rig"]

    side_of = {}
    for pi in range(len(pts)):
        bws = rig.get(pi, [])
        side = "C"
        for bid, w in bws:
            if w > 0.25:
                if bid in (1, 2, 3):
                    side = "L"
                elif bid in (4, 5, 6):
                    side = "R"
        side_of[pi] = side

    mask = []
    for a, b, c in tris:
        sa, sb, sc = side_of[vtx[a][0]], side_of[vtx[b][0]], side_of[vtx[c][0]]
        mask.append(sa in ("L", "R") and sb in ("L", "R") and sc in ("L", "R"))

    legs = compact_submesh(pts, vtx, tris, mask, extra_tag_fn=lambda pi: side_of[pi])
    xs = [p[0] for p in legs["pts"]]
    ys = [p[1] for p in legs["pts"]]
    zs = [p[2] for p in legs["pts"]]
    print(f"mech_walker_2 legs: {len(legs['pts'])} pts, {len(legs['tris'])} tris | X[{min(xs):.2f},{max(xs):.2f}] Y[{min(ys):.2f},{max(ys):.2f}] Z[{min(zs):.2f},{max(zs):.2f}]")
    return legs


def build_gauge_and_mech_atlas():
    """
    Create crisp 1024x1024 Victorian Steampunk Machinery & Pressure Gauge Atlas:
      - Top-Left  [0..512, 0..512]   (Blender/Warband u[0..0.5], v[0.5..1.0]):
          High-detail Parchment/Ivory 0-200 PSI Pressure Gauge Dial (NO 2D painted needle —
          uses the REAL 3D physical pointer needle from user's pressuregauge.blend!)
      - Top-Right [512..1024, 0..512] (u[0.5..1.0], v[0.5..1.0]):
          Burnished Antique Steampunk Brass (gears, boiler bands, steam domes, bezels, valves)
      - Bot-Left  [0..512, 512..1024] (u[0..0.5], v[0.0..0.5]):
          Dark Riveted Forged Cast Iron / Gunmetal (boiler shell, I-beam gantry, springs, brackets)
      - Bot-Right [512..1024, 512..1024] (u[0.5..1.0], v[0.0..0.5]):
          Upper [y=512..780] (v[0.24..0.50]): Oxidized Weathered Copper (accumulators, gauge body, steam pipes)
          Lower [y=780..1024] (v[0.00..0.24]): Crimson Painted Enamel Iron (valve handwheels & 3D gauge needle)
    """
    W, H = 1024, 1024
    im = Image.new("RGBA", (W, H), (44, 42, 40, 255))
    px = im.load()

    for y in range(H):
        for x in range(W):
            n1 = ((x * 37 + y * 91) ^ (x * 13 - y * 29)) & 31
            n2 = ((x * 7 + y * 53) ^ (x * 19 + y * 11)) & 15
            d = (n1 - 16) * 0.55 + (n2 - 8) * 0.35
            if x >= 512 and y < 512:
                # Top-Right: Rich Burnished Antique Brass with brushed grain
                brush = 8.0 * math.sin(x * 0.14 + y * 0.02) + 4.5 * math.cos(y * 0.09)
                r = int(max(45, min(255, 198 + brush + d)))
                g = int(max(35, min(255, 154 + brush * 0.8 + d * 0.85)))
                b = int(max(18, min(255, 70 + brush * 0.4 + d * 0.5)))
                px[x, y] = (r, g, b, 255)
            elif x < 512 and y >= 512:
                # Bottom-Left: Weathered Dark Forged Cast Iron / Boiler Plate
                streak = 6.0 * math.sin(x * 0.06 + y * 0.11)
                r = int(max(22, min(255, 56 + streak + d * 0.75)))
                g = int(max(24, min(255, 59 + streak + d * 0.75)))
                b = int(max(26, min(255, 65 + streak + d * 0.8)))
                px[x, y] = (r, g, b, 255)
            elif x >= 512 and y >= 512:
                if y < 780:
                    # Weathered Industrial Copper (accumulator tanks, gauge housing, pipes)
                    band = 9.0 * math.sin(y * 0.11 + x * 0.03)
                    r = int(max(42, min(255, 184 + band + d)))
                    g = int(max(28, min(255, 102 + band * 0.6 + d * 0.7)))
                    b = int(max(20, min(255, 66 + band * 0.4 + d * 0.5)))
                    px[x, y] = (r, g, b, 255)
                else:
                    # Industrial Crimson Enamel (valve wheels & 3D needle)
                    r = int(max(40, min(255, 162 + d * 0.9)))
                    g = int(max(14, min(255, 30 + d * 0.4)))
                    b = int(max(12, min(255, 26 + d * 0.4)))
                    px[x, y] = (r, g, b, 255)

    draw = ImageDraw.Draw(im)

    # Riveted plate seams on Brass, Cast Iron & Copper quadrants
    for rx in range(536, 1010, 48):
        for ry in (52, 256, 460):
            draw.ellipse((rx-6, ry-6, rx+6, ry+6), fill=(118, 86, 34, 255), outline=(232, 194, 108, 255), width=2)
    for rx in range(28, 496, 48):
        for ry in (548, 768, 984):
            draw.ellipse((rx-6, ry-6, rx+6, ry+6), fill=(34, 36, 40, 255), outline=(104, 110, 120, 255), width=2)
    for rx in range(536, 1010, 52):
        for ry in (548, 744):
            draw.ellipse((rx-5, ry-5, rx+5, ry+5), fill=(110, 56, 32, 255), outline=(218, 134, 92, 255), width=2)

    # Top-Left [0..512, 0..512]: Crisp Victorian Steam Pressure Gauge Dial (for 3D physical pointer!)
    cx, cy = 256, 256
    draw.ellipse((4, 4, 508, 508), fill=(172, 130, 58, 255), outline=(88, 62, 22, 255), width=8)
    draw.ellipse((24, 24, 488, 488), fill=(216, 178, 96, 255), outline=(92, 68, 26, 255), width=4)
    for rad in range(222, 0, -2):
        t = rad / 222.0
        v = 1.0 - 0.14 * (t ** 3)
        col = (int(244 * v), int(233 * v), int(204 * v), 255)
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)

    draw.ellipse((cx - 202, cy - 202, cx + 202, cy + 202), outline=(38, 30, 22, 255), width=3)
    draw.ellipse((cx - 154, cy - 154, cx + 154, cy + 154), outline=(82, 68, 50, 255), width=2)

    # Red danger zone arc (150..200 PSI)
    for deg_x2 in range(340 * 2, 405 * 2):
        ang = math.radians(deg_x2 / 2.0)
        x0 = cx + 158 * math.cos(ang); y0 = cy + 158 * math.sin(ang)
        x1 = cx + 198 * math.cos(ang); y1 = cy + 198 * math.sin(ang)
        draw.line((x0, y0, x1, y1), fill=(188, 32, 26, 255), width=4)

    try:
        font_num = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 26)
        font_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 21)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 17)
    except Exception:
        font_num = font_lbl = font_sub = ImageFont.load_default()

    for psi in range(0, 201, 5):
        ang = math.radians(135.0 + (psi / 200.0) * 270.0)
        is_major = (psi % 20 == 0)
        is_mid = (psi % 10 == 0)
        r_out = 200
        r_in = 158 if is_major else (172 if is_mid else 182)
        w_line = 5 if is_major else (3 if is_mid else 2)
        col = (155, 22, 18, 255) if psi >= 160 else (26, 22, 18, 255)
        draw.line((cx + r_in * math.cos(ang), cy + r_in * math.sin(ang),
                   cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)), fill=col, width=w_line)
        if is_major:
            tx = cx + 126 * math.cos(ang)
            ty = cy + 126 * math.sin(ang)
            s = str(psi)
            bb = draw.textbbox((0, 0), s, font=font_num)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            draw.text((tx - tw / 2, ty - th / 2 - 2), s, fill=col, font=font_num)

    for txt, y_off, fnt, col in [
        ("COLLEGIUM", -74, font_lbl, (42, 34, 24, 255)),
        ("STEAM PSI", 62, font_sub, (138, 30, 24, 255)),
        ("PAT. 1813", 92, font_sub, (72, 60, 44, 255)),
    ]:
        bb = draw.textbbox((0, 0), txt, font=fnt)
        tw = bb[2] - bb[0]
        draw.text((cx - tw / 2, cy + y_off), txt, fill=col, font=fnt)

    for sx, sy in ((cx - 46, cy + 40), (cx + 46, cy + 40)):
        draw.ellipse((sx - 8, sy - 8, sx + 8, sy + 8), fill=(158, 126, 62, 255), outline=(45, 36, 20, 255), width=2)
        draw.line((sx - 6, sy - 2, sx + 6, sy + 2), fill=(38, 30, 18, 255), width=2)

    # Center brass pivot boss (the 3D physical pointer from pressuregauge.blend sits right over this!)
    draw.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(188, 148, 68, 255), outline=(48, 34, 16, 255), width=3)
    draw.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(68, 50, 22, 255))

    png_path = os.path.join(CACHE_DIR, "k1_col_gauge_and_mech.png")
    dds_path = os.path.join(LAB_DIR, "Textures", "k1_col_gauge_and_mech.dds")
    im.save(png_path)
    subprocess.check_call([
        "convert", png_path, "-define", "dds:compression=dxt5", "-define", "dds:mipmaps=10", dds_path
    ])
    print(f"Generated {png_path} -> {dds_path} ({os.path.getsize(dds_path)} bytes)")


def main():
    mancatcher = extract_mancatcher_trimmed()
    walker_legs = extract_walker_legs()
    out_path = os.path.join(CACHE_DIR, "raw_parts.json")
    with open(out_path, "w") as f:
        json.dump({"mancatcher": mancatcher, "walker_legs": walker_legs}, f)
    print(f"Saved {out_path}")
    build_gauge_and_mech_atlas()


if __name__ == "__main__":
    main()
