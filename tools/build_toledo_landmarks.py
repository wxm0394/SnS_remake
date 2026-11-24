#!/usr/bin/env python3
"""
Build and pack all Toledo (town_6) Herrerian monumental landmark assets:
  1. Surgically strip the 4 sculpted Warhammer Sigmar warhammers from `k1h_altdorf_gate`
     in `Resource/k1_herrerian_arch_geo.brf` (zero holes in archway wall).
  2. Synthesize custom full-mipmap DDS textures:
       - Textures/k1h_inquisition_full_arms.dds (1024x1024, Spanish Inquisition full arms:
         knotted emerald green cross + olive branch + upright sword on austere slate cloth)
       - Textures/k1h_pyre_char.dds (512x512, 4-band scorched ash / charred oak / ember / iron)
       - Textures/k1h_iron_green_cross.dds (512x512, 4-band forged iron / emerald enamel / oak / leaded glass)
       - Textures/k1h_cath_win_{high,low,large,rose}.dds (desaturated K1 leaded gothic stained glass
         ported from Carpathian Solid & Shade)
  3. Build & pack `Resource/k1_toledo_landmarks_mat.brf` + `Resource/k1_toledo_landmarks_geo.brf`:
       - k1h_toledo_alcazar          (+ bo_k1h_toledo_alcazar)         56x46xH46.0m pure Herrerian quadrangle + 4 corner black-slate needle spires
       - k1h_toledo_cathedral        (+ bo_k1h_toledo_cathedral)       49.3x90.2xH67.2m recentered meaux_cathedral w/ K1 granite+slate+plinth
       - k1h_toledo_pyre             (+ bo_k1h_toledo_pyre)            6.8x6.8xH5.7m stepped granite fire-stake platform + 4 corner braziers
       - k1h_toledo_grand_stairs     (+ bo_k1h_toledo_grand_stairs)    20x49xH21.7m monumental ceremonial staircase
       - k1h_toledo_iron_green_cross (+ bo_k1h_toledo_iron_green_cross) 14.5m wrought-iron & emerald knotted cross for North Gate parapet
"""
import math
import os
import pathlib
import random
import shutil
import struct
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GAME_DIR = pathlib.Path("/home/wxm/GOG Games/Mount Blade Warband/game")
LAB_DIR = GAME_DIR / "Modules" / "SnS_Gothic_Lab"
CARP_DIR = GAME_DIR / "Modules" / "Carpathian Solid & Shade"
RES_DIR = LAB_DIR / "Resource"
TEX_DIR = LAB_DIR / "Textures"
ART_DIR = pathlib.Path("/home/wxm/.gemini/antigravity/brain/bd205a2a-4507-45aa-b018-901a2066a38e")

sys.path.insert(0, str(LAB_DIR / "tools"))
import fix_rigging_and_skin_shaders as frs
from k4_upgrade_assets import build_static_mesh_raw, make_mat_raw, make_tex_raw


def pack_tag(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def write_full_brf(path: pathlib.Path, sections):
    """Write Warband rfver=1 BRF supporting texture, material, mesh, body sections."""
    out = [pack_tag("rfver "), struct.pack("<I", 1)]
    for sec_name, recs in sections:
        if not recs:
            continue
        out.append(pack_tag(sec_name))
        out.append(struct.pack("<I", len(recs)))
        out.extend(recs)
    out.append(pack_tag("end"))
    path.write_bytes(b"".join(out))


def save_dds_full_mips(im: Image.Image, dst: pathlib.Path, comp: str = "dxt1"):
    w, h = im.size
    mips = int(math.log2(max(w, h)))
    tmp = str(dst) + ".tmp.png"
    im.save(tmp, "PNG")
    subprocess.run(
        ["convert", tmp, "-define", f"dds:compression={comp}", "-define", f"dds:mipmaps={mips}", str(dst)],
        check=True,
    )
    if os.path.exists(tmp):
        os.remove(tmp)


# ===========================================================================
# 1. Surgically strip the 4 Sigmar warhammers from k1h_altdorf_gate
# ===========================================================================
def clean_altdorf_gate_sigmar_hammers():
    brf_path = RES_DIR / "k1_herrerian_arch_geo.brf"
    bak_path = RES_DIR / "k1_herrerian_arch_geo.brf.pre_hammer_clean"
    if not bak_path.exists():
        shutil.copy2(brf_path, bak_path)

    secs = frs.parse_brf(str(brf_path))
    removed_tris_total = 0
    for st, items in secs:
        if st != "mesh":
            continue
        for it in items:
            if it["name"] != "k1h_altdorf_gate":
                continue
            raw = it["raw"]
            o = 0
            nl = struct.unpack_from("<I", raw, o)[0]
            nm = raw[o + 4 : o + 4 + nl].decode("latin1")
            o += 4 + nl
            flags = struct.unpack_from("<I", raw, o)[0]
            o += 4
            ml = struct.unpack_from("<I", raw, o)[0]
            mat = raw[o + 4 : o + 4 + ml].decode("latin1")
            o += 4 + ml
            npos = struct.unpack_from("<I", raw, o)[0]
            o += 4
            pos = [struct.unpack_from("<3f", raw, o + i * 12) for i in range(npos)]
            o += npos * 12
            nrig = struct.unpack_from("<I", raw, o)[0]
            o += 4
            rig_start = o
            for _ in range(nrig):
                o += 4
                nw = struct.unpack_from("<I", raw, o)[0]
                o += 4 + nw * 8
            rig_blob = raw[rig_start:o]
            nfr = struct.unpack_from("<I", raw, o)[0]
            o += 4
            fr_start = o
            for _ in range(nfr):
                o += 4
                nfv = struct.unpack_from("<I", raw, o)[0]
                o += 4 + nfv * 12
                nfn = struct.unpack_from("<I", raw, o)[0]
                o += 4 + nfn * 12
            fr_blob = raw[fr_start:o]
            nverts = struct.unpack_from("<I", raw, o)[0]
            o += 4
            # Detect exact vertex stride
            stride = None
            nf = 0
            for cand in (28, 36, 40, 44, 32, 48):
                fp = o + nverts * cand
                if fp + 4 <= len(raw):
                    t_nf = struct.unpack_from("<I", raw, fp)[0]
                    if fp + 4 + t_nf * 12 == len(raw):
                        stride = cand
                        nf = t_nf
                        break
            assert stride is not None, f"Could not detect vertex stride for {nm}"
            vbuf = raw[o : o + nverts * stride]
            v2p = [struct.unpack_from("<I", vbuf, i * stride)[0] for i in range(nverts)]
            fp = o + nverts * stride + 4
            tris = [struct.unpack_from("<3I", raw, fp + i * 12) for i in range(nf)]

            # Find connected components by position index
            adj = {i: set() for i in range(npos)}
            for a, b, c in tris:
                pa, pb, pc = v2p[a], v2p[b], v2p[c]
                adj[pa].update((pb, pc))
                adj[pb].update((pa, pc))
                adj[pc].update((pa, pb))
            vis = set()
            bad_pos = set()
            for i in range(npos):
                if i in vis or not adj[i]:
                    continue
                q = [i]
                vis.add(i)
                comp = []
                while q:
                    u = q.pop()
                    comp.append(u)
                    for v in adj[u]:
                        if v not in vis:
                            vis.add(v)
                            q.append(v)
                xs = [pos[k][0] for k in comp]
                ys = [pos[k][1] for k in comp]
                zs = [pos[k][2] for k in comp]
                # Exact signature of the 4 Sigmar warhammer heads (front & back, left & right):
                # 33 vertices each, X in [-4.2, 3.3], Z in [6.3, 8.6], Y thin slab at front (-5.4..-4.5) or back (3.6..4.5)
                if (
                    25 <= len(comp) <= 40
                    and min(xs) >= -4.3
                    and max(xs) <= 3.5
                    and min(zs) >= 6.2
                    and max(zs) <= 8.8
                    and ((min(ys) >= -5.6 and max(ys) <= -4.3) or (min(ys) >= 3.4 and max(ys) <= 4.7))
                ):
                    bad_pos.update(comp)

            if not bad_pos:
                print("  [k1h_altdorf_gate] already clean (0 Sigmar hammer islands found).")
                return

            kept_tris = [t for t in tris if v2p[t[0]] not in bad_pos and v2p[t[1]] not in bad_pos and v2p[t[2]] not in bad_pos]
            removed_tris_total = len(tris) - len(kept_tris)

            # Rebuild raw bytes cleanly keeping exact vertex buffer & positions (unused verts harmless, zero index remapping bugs)
            new_raw = (
                pack_tag(nm)
                + struct.pack("<I", flags)
                + pack_tag(mat)
                + struct.pack("<I", npos)
                + b"".join(struct.pack("<3f", *p) for p in pos)
                + struct.pack("<I", nrig)
                + rig_blob
                + struct.pack("<I", nfr)
                + fr_blob
                + struct.pack("<I", nverts)
                + vbuf
                + struct.pack("<I", len(kept_tris))
                + b"".join(struct.pack("<3I", *t) for t in kept_tris)
            )
            it["raw"] = new_raw
            print(
                f"  [k1h_altdorf_gate] stripped 4 Sigmar warhammers: "
                f"removed {len(bad_pos)} pos verts / {removed_tris_total} tris "
                f"({len(tris)} -> {len(kept_tris)} tris)."
            )

    if removed_tris_total > 0:
        frs.write_brf(str(brf_path), secs)


# ===========================================================================
# 2. Synthesize K1 Toledo Landmark Textures
# ===========================================================================
def build_inquisition_full_arms_dds():
    """1024x1024 austere Spanish Inquisition Coat of Arms vertical tapestry."""
    W, H = 1024, 1024
    rng = np.random.default_rng(1483)
    # Dark charcoal-slate woven cloth with subtle vertical drape & linen weave
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    weave = (np.sin(xx * 0.9) * 2.5 + np.sin(yy * 0.9) * 2.5)
    drape = np.sin(xx / W * math.pi * 6.0) * 7.0
    vignette = -16.0 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    grime = rng.normal(0, 3.2, (H, W))
    base_r = np.clip(46 + weave + drape + vignette + grime, 18, 95)
    base_g = np.clip(49 + weave + drape + vignette + grime, 20, 98)
    base_b = np.clip(52 + weave + drape + vignette + grime, 22, 102)
    arr = np.stack([base_r, base_g, base_b], axis=-1).astype(np.uint8)
    im = Image.fromarray(arr, "RGB")
    dr = ImageDraw.Draw(im)

    # Outer austere double border (muted pewter-silver + deep emerald inner line)
    dr.rectangle([28, 28, W - 28, H - 28], outline=(112, 114, 110), width=10)
    dr.rectangle([48, 48, W - 48, H - 48], outline=(34, 92, 54), width=5)
    dr.rectangle([62, 62, W - 62, H - 62], outline=(92, 95, 92), width=3)

    # Subtle heraldic shield medallion backdrop behind the arms
    cx, cy = W // 2, int(H * 0.48)
    shield_pts = [
        (cx - 320, cy - 310),
        (cx + 320, cy - 310),
        (cx + 320, cy + 70),
        (cx + 240, cy + 230),
        (cx, cy + 355),
        (cx - 240, cy + 230),
        (cx - 320, cy + 70),
    ]
    dr.polygon(shield_pts, fill=(36, 39, 42), outline=(126, 128, 122))
    dr.line(shield_pts + [shield_pts[0]], fill=(128, 130, 124), width=8)

    # LEFT CHARGE: Olive Branch (mercy) — muted olive-sage stem + paired leaves + dark olives
    stem_pts = [
        (cx - 115, cy + 225),
        (cx - 165, cy + 120),
        (cx - 200, cy + 10),
        (cx - 210, cy - 110),
        (cx - 185, cy - 220),
    ]
    dr.line(stem_pts, fill=(88, 102, 70), width=10)
    leaf_specs = [
        (cx - 170, cy + 115, -0.7), (cx - 145, cy + 100, 0.5),
        (cx - 205, cy + 40, -0.8), (cx - 172, cy + 25, 0.6),
        (cx - 225, cy - 35, -0.7), (cx - 182, cy - 45, 0.5),
        (cx - 225, cy - 110, -0.6), (cx - 180, cy - 120, 0.6),
        (cx - 205, cy - 185, -0.5), (cx - 168, cy - 185, 0.5),
        (cx - 185, cy - 240, 0.0),
    ]
    for lx, ly, ang in leaf_specs:
        c_a, s_a = math.cos(ang), math.sin(ang)
        pts = []
        for t in range(16):
            th = t / 16.0 * math.pi * 2
            px = math.cos(th) * 14
            py = math.sin(th) * 34
            pts.append((lx + px * c_a - py * s_a, ly + px * s_a + py * c_a))
        dr.polygon(pts, fill=(96, 124, 78), outline=(56, 74, 46))
    for ox, oy in [(cx - 160, cy + 55), (cx - 178, cy - 80), (cx - 210, cy - 150)]:
        dr.ellipse([ox - 9, oy - 12, ox + 9, oy + 12], fill=(64, 72, 48), outline=(38, 44, 30))

    # RIGHT CHARGE: Upright Drawn Broadsword (justice) — austere forged silver-steel
    sx = cx + 195
    # Blade
    blade = [
        (sx, cy - 255),
        (sx + 18, cy - 195),
        (sx + 16, cy + 115),
        (sx - 16, cy + 115),
        (sx - 18, cy - 195),
    ]
    dr.polygon(blade, fill=(156, 162, 168), outline=(72, 76, 82))
    # Bright blade right half + central fuller shadow
    dr.polygon([(sx, cy - 255), (sx + 18, cy - 195), (sx + 16, cy + 115), (sx, cy + 115)], fill=(184, 190, 196))
    dr.line([(sx, cy - 210), (sx, cy + 100)], fill=(96, 102, 108), width=4)
    # Crossguard
    dr.rectangle([sx - 64, cy + 112, sx + 64, cy + 132], fill=(122, 126, 122), outline=(52, 54, 54), width=3)
    # Grip + Pommel
    dr.rectangle([sx - 10, cy + 132, sx + 10, cy + 206], fill=(54, 42, 36), outline=(28, 22, 18), width=2)
    dr.ellipse([sx - 20, cy + 202, sx + 20, cy + 238], fill=(128, 132, 128), outline=(52, 54, 54), width=3)

    # CENTER CHARGE: Knotted Spanish Inquisition Emerald Green Cross (Cruz Verde con nudos)
    # Dark shadow bevel first
    for dx, dy, col in [(6, 8, (18, 22, 20)), (0, 0, (24, 108, 56))]:
        # Vertical shaft
        dr.rectangle([cx - 34 + dx, cy - 255 + dy, cx + 34 + dx, cy + 265 + dy], fill=col)
        # Crossbar
        dr.rectangle([cx - 148 + dx, cy - 125 + dy, cx + 148 + dx, cy - 57 + dy], fill=col)
        # Signature Spanish Inquisition tree-branch knots along shaft & arms
        knots = [
            (cx - 38, cy - 195), (cx + 38, cy - 170),
            (cx - 38, cy - 5), (cx + 38, cy + 45),
            (cx - 38, cy + 125), (cx + 38, cy + 175),
            (cx - 102, cy - 130), (cx - 72, cy - 52),
            (cx + 76, cy - 130), (cx + 106, cy - 52),
        ]
        for kx, ky in knots:
            dr.polygon(
                [(kx - 14 + dx, ky - 14 + dy), (kx + 16 + dx, ky - 8 + dy), (kx + 10 + dx, ky + 15 + dy), (kx - 12 + dx, ky + 10 + dy)],
                fill=col,
            )

    # Highlight & wood-bark texture inside the green cross
    dr.rectangle([cx - 24, cy - 245, cx + 12, cy + 255], fill=(38, 136, 72))
    dr.rectangle([cx - 138, cy - 115, cx + 138, cy - 77], fill=(38, 136, 72))
    dr.rectangle([cx - 34, cy - 255, cx + 34, cy + 265], outline=(16, 56, 30), width=4)
    dr.rectangle([cx - 148, cy - 125, cx + 148, cy - 57], outline=(16, 56, 30), width=4)
    # Center intersection highlight cross
    dr.line([(cx, cy - 235), (cx, cy + 245)], fill=(68, 168, 98), width=4)
    dr.line([(cx - 130, cy - 91), (cx + 130, cy - 91)], fill=(68, 168, 98), width=4)

    # Bottom austere Latin scroll band (no cartoon font — crisp geometric heraldic trim)
    dr.rectangle([cx - 280, H - 145, cx + 280, H - 96], fill=(56, 58, 60), outline=(124, 126, 120), width=4)
    dr.line([(cx - 245, H - 120), (cx + 245, H - 120)], fill=(42, 118, 66), width=5)

    # Re-apply subtle cloth weave over charges so it reads like real woven wool banner
    im = im.filter(ImageFilter.GaussianBlur(radius=0.6))
    final = np.asarray(im, dtype=np.float32)
    final = np.clip(final + (weave + drape * 0.5 + grime * 0.8)[..., None], 0, 255).astype(np.uint8)
    out_im = Image.fromarray(final, "RGB")
    save_dds_full_mips(out_im, TEX_DIR / "k1h_inquisition_full_arms.dds", "dxt1")
    out_im.save(ART_DIR / "k1h_inquisition_full_arms_preview.png")
    print("  Built Textures/k1h_inquisition_full_arms.dds")


def build_4band_dds(dst: pathlib.Path, band_builders):
    W, H = 512, 512
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    bh = H // 4
    rng = np.random.default_rng(abs(hash(dst.name)) % 100000)
    for bi, fn in enumerate(band_builders):
        arr[bi * bh : (bi + 1) * bh, :, :] = fn(W, bh, rng)
    im = Image.fromarray(arr, "RGB")
    save_dds_full_mips(im, dst, "dxt1")
    print(f"  Built Textures/{dst.name}")


def band_scorched_ash(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    n1 = rng.normal(0, 12, (H, W))
    # Ashlar seams + soot smudge
    seam = ((xx % 64) < 3) | ((yy % 32) < 3)
    base = 52 + 12 * np.sin(xx * 0.05) * np.cos(yy * 0.07) + n1
    base[seam] -= 18
    r = np.clip(base + 3, 18, 110)
    g = np.clip(base + 1, 17, 106)
    b = np.clip(base - 2, 16, 100)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_charred_oak(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    grain = np.sin(xx * 0.35 + np.sin(yy * 0.08) * 3.0) * 11 + rng.normal(0, 6, (H, W))
    cracks = ((xx + np.sin(yy * 0.1) * 5) % 28) < 2.2
    r = np.clip(46 + grain, 14, 88)
    g = np.clip(35 + grain * 0.85, 11, 70)
    b = np.clip(27 + grain * 0.7, 9, 56)
    r[cracks] *= 0.45
    g[cracks] *= 0.45
    b[cracks] *= 0.45
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_glowing_embers(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Dark charcoal chunks with vivid orange-red glowing crevices
    cell = np.sin(xx * 0.14) * np.cos(yy * 0.16) + np.sin((xx + yy) * 0.09) * 0.6 + rng.normal(0, 0.28, (H, W))
    glow = np.clip((cell - 0.15) * 1.4, 0.0, 1.0)
    r = np.clip(28 + glow * 225, 18, 255)
    g = np.clip(22 + (glow ** 1.7) * 135, 14, 180)
    b = np.clip(20 + (glow ** 2.6) * 35, 12, 60)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_forged_iron(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pit = np.sin(xx * 0.18) * np.sin(yy * 0.21) * 6 + rng.normal(0, 5, (H, W))
    r = np.clip(42 + pit, 20, 78)
    g = np.clip(44 + pit, 22, 82)
    b = np.clip(48 + pit, 24, 88)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_emerald_enamel(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    grain = np.sin(xx * 0.22 + np.sin(yy * 0.07) * 2.0) * 10 + rng.normal(0, 6, (H, W))
    r = np.clip(26 + grain * 0.6, 12, 58)
    g = np.clip(104 + grain * 1.3, 52, 152)
    b = np.clip(54 + grain * 0.8, 24, 92)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_spanish_oak(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    plank = ((xx % 64) < 3)
    grain = np.sin(xx * 0.4 + np.sin(yy * 0.06) * 2.0) * 8 + rng.normal(0, 4, (H, W))
    r = np.clip(62 + grain, 26, 98)
    g = np.clip(48 + grain * 0.85, 20, 78)
    b = np.clip(36 + grain * 0.7, 16, 62)
    r[plank] *= 0.45
    g[plank] *= 0.45
    b[plank] *= 0.45
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_leaded_glass(W, H, rng):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lead = ((xx % 32) < 3) | ((yy % 32) < 3)
    pane = 10 * np.sin(xx * 0.03) + rng.normal(0, 4, (H, W))
    r = np.clip(34 + pane, 16, 66)
    g = np.clip(42 + pane, 20, 76)
    b = np.clip(48 + pane, 24, 86)
    r[lead] = 20
    g[lead] = 21
    b[lead] = 23
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_white_candle(W, H, rng):
    """Ivory-white spermaceti candle wax with subtle vertical drips."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    drip = np.sin(xx * 0.14) * 5.0 + np.sin(yy * 0.04) * 3.0 + rng.normal(0, 2.5, (H, W))
    r = np.clip(226 + drip, 195, 246)
    g = np.clip(220 + drip, 188, 240)
    b = np.clip(204 + drip, 172, 226)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def band_parchment_ledger(W, H, rng):
    """Aged parchment ledger pages with dark ink script lines (for Tribunal lectern)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = 196 + rng.normal(0, 6, (H, W))
    ink = ((yy % 12) < 2) & (xx > 30) & (xx < W - 30) & (((xx // 16 + yy // 12) % 5) != 0)
    r = np.clip(base, 140, 225)
    g = np.clip(base - 12, 128, 215)
    b = np.clip(base - 34, 105, 195)
    r[ink] = 54
    g[ink] = 46
    b[ink] = 40
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def build_statue_granite_dds():
    """Seamless 512x512 sculpted weathered Guadarrama granite for Prophet statues (ZERO brick/mortar lines!)."""
    W, H = 512, 512
    rng = np.random.default_rng(1584)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Multi-frequency smooth seamless stone patina + fine granite mica speckle
    macro = (
        np.sin(xx * 2 * math.pi / W * 2.0 + 0.5) * np.cos(yy * 2 * math.pi / H * 2.0) * 10.0
        + np.sin(xx * 2 * math.pi / W * 5.0 + yy * 2 * math.pi / H * 3.0) * 6.0
        + np.cos(yy * 2 * math.pi / H * 7.0) * 4.0
    )
    speck = rng.normal(0.0, 9.5, (H, W))
    # Subtle dark mineral flecks characteristic of Guadarrama granite
    fleck = (rng.random((H, W)) < 0.08).astype(np.float32) * (-24.0)
    quartz = (rng.random((H, W)) < 0.05).astype(np.float32) * (+18.0)
    base = 132.0 + macro + speck + fleck + quartz
    r = np.clip(base + 3.0, 48, 198)
    g = np.clip(base + 1.0, 46, 196)
    b = np.clip(base - 3.0, 44, 192)
    im = Image.fromarray(np.stack([r, g, b], axis=-1).astype(np.uint8), "RGB")
    save_dds_full_mips(im, TEX_DIR / "k1h_tol_statue_granite.dds", "dxt1")
    print("  Built Textures/k1h_tol_statue_granite.dds (512x512 seamless sculpted granite, 0 brick seams)")


def port_and_recolor_cathedral_windows():
    """Copy window_gothic_*.dds from Carpathian and tone down to sombre K1 leaded glass."""
    for stem in ("high", "low", "large", "rose"):
        src = CARP_DIR / "Textures" / f"window_gothic_{stem}.dds"
        dst = TEX_DIR / f"k1h_cath_win_{stem}.dds"
        im = Image.open(src).convert("RGB")
        arr = np.asarray(im, dtype=np.float32) / 255.0
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        # Desaturate 62% & darken 18% -> austere overcast Gothic stained glass
        desat = arr * 0.38 + lum[..., None] * 0.62
        desat = np.clip(desat * 0.82, 0.0, 1.0)
        # Subtle cool slate shift
        desat[..., 0] *= 0.94
        desat[..., 1] *= 0.98
        desat[..., 2] *= 1.03
        out_im = Image.fromarray(np.clip(desat * 255.0, 0, 255).astype(np.uint8), "RGB")
        save_dds_full_mips(out_im, dst, "dxt1")
    print("  Ported & desaturated 4 cathedral window textures (k1h_cath_win_*.dds)")


# ===========================================================================
# 3. Clean Architectural Geometry & Collision Builders
# ===========================================================================
class ArchMesh:
    """Clean multi-face static mesh builder with world-tiled UVs & flat/smooth normals."""

    def __init__(self, tile_m: float = 4.0):
        self.tile_m = tile_m
        self.pos = []
        self.vtx_pos = []
        self.vtx_col = []
        self.vtx_nor = []
        self.vtx_uv = []
        self.tris = []

    def add_quad_uv(self, p0, p1, p2, p3, uv0, uv1, uv2, uv3, col=0xFFFFFFFF):
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / nl, ny / nl, nz / nl)
        base = len(self.vtx_pos)
        for p, uv in ((p0, uv0), (p1, uv1), (p2, uv2), (p3, uv3)):
            pi = len(self.pos)
            self.pos.append(p)
            self.vtx_pos.append(pi)
            self.vtx_col.append(col)
            self.vtx_nor.append(n)
            self.vtx_uv.append(uv)
        self.tris.append((base, base + 1, base + 2))
        self.tris.append((base, base + 2, base + 3))

    def add_tri_uv(self, p0, p1, p2, uv0, uv1, uv2, col=0xFFFFFFFF):
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        n = (nx / nl, ny / nl, nz / nl)
        base = len(self.vtx_pos)
        for p, uv in ((p0, uv0), (p1, uv1), (p2, uv2)):
            pi = len(self.pos)
            self.pos.append(p)
            self.vtx_pos.append(pi)
            self.vtx_col.append(col)
            self.vtx_nor.append(n)
            self.vtx_uv.append(uv)
        self.tris.append((base, base + 1, base + 2))

    def add_quad_tiled(self, p0, p1, p2, p3, col=0xFFFFFFFF, tile=None):
        t = tile or self.tile_m
        # World planar projection based on dominant normal axis
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = abs(uy * vz - uz * vy), abs(uz * vx - ux * vz), abs(ux * vy - uy * vx)
        if nz >= nx and nz >= ny:
            uvs = [(p[0] / t, p[1] / t) for p in (p0, p1, p2, p3)]
        elif ny >= nx:
            uvs = [(p[0] / t, -p[2] / t) for p in (p0, p1, p2, p3)]
        else:
            uvs = [(p[1] / t, -p[2] / t) for p in (p0, p1, p2, p3)]
        self.add_quad_uv(p0, p1, p2, p3, uvs[0], uvs[1], uvs[2], uvs[3], col=col)

    def add_tri_tiled(self, p0, p1, p2, col=0xFFFFFFFF, tile=None):
        t = tile or self.tile_m
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = abs(uy * vz - uz * vy), abs(uz * vx - ux * vz), abs(ux * vy - uy * vx)
        if nz >= nx and nz >= ny:
            uvs = [(p[0] / t, p[1] / t) for p in (p0, p1, p2)]
        elif ny >= nx:
            uvs = [(p[0] / t, -p[2] / t) for p in (p0, p1, p2)]
        else:
            uvs = [(p[1] / t, -p[2] / t) for p in (p0, p1, p2)]
        self.add_tri_uv(p0, p1, p2, uvs[0], uvs[1], uvs[2], col=col)

    def add_box(self, x0, x1, y0, y1, z0, z1, col=0xFFFFFFFF, band=None, top=True, bottom=False):
        """Axis-aligned box with outward-facing CCW quads."""
        if band is not None:
            v0 = band * 0.25 + 0.02
            v1 = (band + 1) * 0.25 - 0.02
            b_uv = ((0.04, v1), (0.96, v1), (0.96, v0), (0.04, v0))
            emit = lambda a, b, c, d: self.add_quad_uv(a, b, c, d, *b_uv, col=col)
        else:
            emit = lambda a, b, c, d: self.add_quad_tiled(a, b, c, d, col=col)

        # +Y (North)
        emit((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))
        # -Y (South)
        emit((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
        # +X (East)
        emit((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))
        # -X (West)
        emit((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))
        if top:
            emit((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        if bottom:
            emit((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0))

    def add_frustum(self, cx, cy, z0, z1, hx0, hy0, hx1, hy1, col=0xFFFFFFFF, band=None, top=True):
        """4-sided tapered prism / spire / battered plinth."""
        b0 = (cx - hx0, cy - hy0, z0)
        b1 = (cx + hx0, cy - hy0, z0)
        b2 = (cx + hx0, cy + hy0, z0)
        b3 = (cx - hx0, cy + hy0, z0)
        t0 = (cx - hx1, cy - hy1, z1)
        t1 = (cx + hx1, cy - hy1, z1)
        t2 = (cx + hx1, cy + hy1, z1)
        t3 = (cx - hx1, cy + hy1, z1)
        if band is not None:
            v0 = band * 0.25 + 0.02
            v1 = (band + 1) * 0.25 - 0.02
            b_uv = ((0.04, v1), (0.96, v1), (0.96, v0), (0.04, v0))
            emit = lambda a, b, c, d: self.add_quad_uv(a, b, c, d, *b_uv, col=col)
        else:
            emit = lambda a, b, c, d: self.add_quad_tiled(a, b, c, d, col=col)
        emit(b0, b1, t1, t0)
        emit(b1, b2, t2, t1)
        emit(b2, b3, t3, t2)
        emit(b3, b0, t0, t3)
        if top and (hx1 > 1e-4 or hy1 > 1e-4):
            emit(t0, t1, t2, t3)

    def add_cylinder(self, cx, cy, z0, z1, r0, r1=None, segs=12, col=0xFFFFFFFF, band=None, cap_top=True):
        if r1 is None:
            r1 = r0
        if band is not None:
            v0 = band * 0.25 + 0.02
            v1 = (band + 1) * 0.25 - 0.02
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            p0 = (cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), z0)
            p1 = (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), z0)
            p2 = (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z1)
            p3 = (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z1)
            if band is not None:
                self.add_quad_uv(p0, p1, p2, p3, (i / segs, v1), ((i + 1) / segs, v1), ((i + 1) / segs, v0), (i / segs, v0), col=col)
            else:
                self.add_quad_tiled(p0, p1, p2, p3, col=col)
        if cap_top and r1 > 1e-4:
            tc = (cx, cy, z1)
            for i in range(segs):
                a0 = 2 * math.pi * i / segs
                a1 = 2 * math.pi * (i + 1) / segs
                p0 = (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z1)
                p1 = (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z1)
                if band is not None:
                    self.add_tri_uv(tc, p0, p1, (0.5, (v0 + v1) * 0.5), (0.2, v1), (0.8, v1), col=col)
                else:
                    self.add_tri_tiled(tc, p0, p1, col=col)

    def add_sphere(self, cx, cy, cz, r, rings=6, segs=10, col=0xFFFFFFFF, band=None):
        """Compact Herrerian stone ball (bola herreriana) or finial orb."""
        for ri in range(rings):
            ph0 = -math.pi / 2 + math.pi * ri / rings
            ph1 = -math.pi / 2 + math.pi * (ri + 1) / rings
            z0, rr0 = cz + r * math.sin(ph0), r * math.cos(ph0)
            z1, rr1 = cz + r * math.sin(ph1), r * math.cos(ph1)
            for si in range(segs):
                a0 = 2 * math.pi * si / segs
                a1 = 2 * math.pi * (si + 1) / segs
                p0 = (cx + rr0 * math.cos(a0), cy + rr0 * math.sin(a0), z0)
                p1 = (cx + rr0 * math.cos(a1), cy + rr0 * math.sin(a1), z0)
                p2 = (cx + rr1 * math.cos(a1), cy + rr1 * math.sin(a1), z1)
                p3 = (cx + rr1 * math.cos(a0), cy + rr1 * math.sin(a0), z1)
                if band is not None:
                    v0 = band * 0.25 + 0.03
                    v1 = (band + 1) * 0.25 - 0.03
                    self.add_quad_uv(p0, p1, p2, p3, (0.1, v1), (0.9, v1), (0.9, v0), (0.1, v0), col=col)
                else:
                    self.add_quad_tiled(p0, p1, p2, p3, col=col, tile=1.5)

    def to_raw(self, name: str, mat_name: str) -> bytes:
        # Warband BRF stores V bottom-up (OpenGL: v=1 top of DDS, v=0 bottom of DDS),
        # whereas ArchMesh emits top-down image UVs (band 0 = top quarter v in [0, 0.25]).
        gl_uv = [(u, 1.0 - v) for (u, v) in self.vtx_uv]
        return build_static_mesh_raw(name, mat_name, self.pos, self.vtx_pos, self.vtx_col, self.vtx_nor, gl_uv, self.tris)


class ManifoldBodyBuilder:
    """Builds exact Warband BRF `body` manifold collision records."""

    def __init__(self):
        self.verts = []
        self.faces = []

    def add_box(self, x0, x1, y0, y1, z0, z1):
        b = len(self.verts)
        self.verts.extend([
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ])
        self.faces.extend([
            (b + 0, b + 3, b + 2, b + 1),  # bottom
            (b + 4, b + 5, b + 6, b + 7),  # top
            (b + 0, b + 1, b + 5, b + 4),  # -Y
            (b + 1, b + 2, b + 6, b + 5),  # +X
            (b + 2, b + 3, b + 7, b + 6),  # +Y
            (b + 3, b + 0, b + 4, b + 7),  # -X
        ])

    def to_raw(self, name: str) -> bytes:
        parts = [
            pack_tag(name),
            pack_tag("manifold"),
            struct.pack("<I", len(self.verts)),
            b"".join(struct.pack("<3f", *v) for v in self.verts),
            struct.pack("<I", len(self.faces)),
        ]
        for f in self.faces:
            parts.append(struct.pack("<iII", -1, 0, len(f)))
            parts.append(struct.pack(f"<{len(f)}I", *f))
        return b"".join(parts)


# ===========================================================================
# 4. Landmark Builders
# ===========================================================================
def build_toledo_alcazar():
    """
    Pure Herrerian Renaissance Alcázar de Toledo / El Escorial quadrangle:
      - 68x56x14m battered ashlar bastion plinth (Z: -14..0)
      - 46x38x26.5m 3-story strictly symmetric granite palace (9x7 window bays)
      - Central North (+Y) Tuscan frontispiece, arched oak portal, triangular pediment
        w/ green Inquisition cross medallion + signature Herrerian stone balls (bolas)
      - 2 hanging fixed Inquisition full Coat-of-Arms vertical banners flanking portal
      - 4 projecting 11.2x11.2m corner square towers w/ steep Flemish black-slate needle
        spires peaking at Z = 46.0m (+75.4m above street Z=35.3 when seated at Z=64.7!)
    """
    m_gran = ArchMesh(tile_m=5.0)   # .0 Guadarrama neutral-warm granite main walls
    m_ash  = ArchMesh(tile_m=4.5)   # .1 Heavy cold-grey ashlar plinth, cornices, pilasters, window surrounds, bolas
    m_slat = ArchMesh(tile_m=3.8)   # .2 Black slate roofs & 4 corner Flemish spires
    m_iron = ArchMesh(tile_m=2.0)   # .3 Forged iron (0), green enamel (1), dark oak portal (2), dark mullion glass (3)
    m_arm  = ArchMesh(tile_m=1.0)   # .4 Fixed Inquisition full Coat-of-Arms banners
    col    = ManifoldBodyBuilder()

    # 1. Massive battered Herrerian bastion foundation plinth (Z: -32.0 .. 0.0 -> anchors below street Z=35m with ZERO floating!)
    m_ash.add_frustum(0, 0, -32.0, 0.0, 38.5, 32.5, 33.5, 27.5, top=True)
    # Stone cordon parapet lip around terrace rim
    m_ash.add_box(-33.8, 33.8, -27.8, 27.8, -0.8, 0.25, top=True)
    # Corner bastion buttresses
    for sx in (-1, 1):
        for sy in (-1, 1):
            m_ash.add_frustum(sx * 33.2, sy * 27.2, -32.0, 0.4, 4.2, 4.2, 2.4, 2.4, top=True)
    col.add_box(-33.5, 33.5, -27.5, 27.5, -32.0, 0.25)

    # 2. Main Palace 3-story quadrangle (46 x 38m, Z: 0..26.5)
    m_gran.add_box(-23.0, 23.0, -19.0, 19.0, 0.0, 26.5, top=True)
    col.add_box(-23.0, 23.0, -19.0, 19.0, 0.0, 32.0)

    # Heavy granite rusticated base dado + horizontal stringcourses separating 3 stories + overhanging cornice
    m_ash.add_box(-23.4, 23.4, -19.4, 19.4, 0.0, 2.2, top=True)
    for cz, h, ov in [(8.8, 0.55, 0.45), (17.2, 0.55, 0.45), (25.2, 0.65, 0.55), (25.9, 0.95, 1.15)]:
        m_ash.add_box(-23.0 - ov, 23.0 + ov, -19.0 - ov, 19.0 + ov, cz, cz + h, top=True)

    # Roof balustrade piers & signature Herrerian stone balls (bolas herrerianas) along North & South parapet
    m_ash.add_box(-23.2, 23.2, 18.6, 19.4, 26.8, 27.9, top=True)
    m_ash.add_box(-23.2, 23.2, -19.4, -18.6, 26.8, 27.9, top=True)
    for bx in (-17.0, -11.5, -6.5, 6.5, 11.5, 17.0):
        for sy in (-1, 1):
            py = sy * 19.0
            m_ash.add_frustum(bx, py, 27.9, 29.0, 0.45, 0.45, 0.2, 0.2)
            m_ash.add_sphere(bx, py, 29.45, 0.48, rings=5, segs=8)

    # Symmetric Renaissance Windows on all 4 facades (North/South: 9 bays; East/West: 7 bays)
    def add_window_ns(wx, face_y, sign_y, wz, ww=1.9, wh=3.4, ped=False):
        y_out = face_y + sign_y * 0.28
        y_gl = face_y + sign_y * 0.10
        # Recessed dark leaded glass pane (band 3)
        y0, y1 = (min(face_y, y_gl), max(face_y, y_gl))
        m_iron.add_box(wx - ww / 2, wx + ww / 2, y0, y1, wz, wz + wh, band=3)
        # Iron vertical + horizontal mullions (band 0)
        ym0, ym1 = (min(face_y, y_out - sign_y * 0.08), max(face_y, y_out - sign_y * 0.08))
        m_iron.add_box(wx - 0.09, wx + 0.09, ym0, ym1, wz, wz + wh, band=0)
        m_iron.add_box(wx - ww / 2, wx + ww / 2, ym0, ym1, wz + wh * 0.56, wz + wh * 0.62, band=0)
        # Ashlar sill, side jambs, lintel
        ya, yb = (min(face_y, y_out + sign_y * 0.22), max(face_y, y_out + sign_y * 0.22))
        m_ash.add_box(wx - ww / 2 - 0.35, wx + ww / 2 + 0.35, ya, yb, wz - 0.28, wz + 0.08)
        m_ash.add_box(wx - ww / 2 - 0.25, wx - ww / 2 + 0.04, min(face_y, y_out), max(face_y, y_out), wz, wz + wh)
        m_ash.add_box(wx + ww / 2 - 0.04, wx + ww / 2 + 0.25, min(face_y, y_out), max(face_y, y_out), wz, wz + wh)
        m_ash.add_box(wx - ww / 2 - 0.42, wx + ww / 2 + 0.42, ya, yb, wz + wh, wz + wh + 0.36)
        if ped:
            # Classic Herrerian triangular window hood on Piano Nobile (2nd story)
            y_f = y_out + sign_y * 0.22
            pL = (wx - ww / 2 - 0.42, y_f, wz + wh + 0.36)
            pR = (wx + ww / 2 + 0.42, y_f, wz + wh + 0.36)
            pT = (wx, y_f, wz + wh + 1.05)
            if sign_y > 0:
                m_ash.add_tri_tiled(pR, pL, pT)
            else:
                m_ash.add_tri_tiled(pL, pR, pT)

    def add_window_ew(wy, face_x, sign_x, wz, ww=1.9, wh=3.4):
        x_out = face_x + sign_x * 0.28
        x_gl = face_x + sign_x * 0.10
        m_iron.add_box(min(face_x, x_gl), max(face_x, x_gl), wy - ww / 2, wy + ww / 2, wz, wz + wh, band=3)
        xm0, xm1 = min(face_x, x_out - sign_x * 0.08), max(face_x, x_out - sign_x * 0.08)
        m_iron.add_box(xm0, xm1, wy - 0.09, wy + 0.09, wz, wz + wh, band=0)
        xa, xb = min(face_x, x_out + sign_x * 0.2), max(face_x, x_out + sign_x * 0.2)
        m_ash.add_box(xa, xb, wy - ww / 2 - 0.35, wy + ww / 2 + 0.35, wz - 0.25, wz + 0.08)
        m_ash.add_box(xa, xb, wy - ww / 2 - 0.38, wy + ww / 2 + 0.38, wz + wh, wz + wh + 0.34)

    for floor_z, wh, is_nobile in [(3.2, 3.6, False), (11.0, 4.0, True), (19.4, 3.4, False)]:
        for wx in (-15.5, -11.5, -7.5, 7.5, 11.5, 15.5):
            add_window_ns(wx, 19.0, +1, floor_z, ww=1.9, wh=wh, ped=is_nobile)
            add_window_ns(wx, -19.0, -1, floor_z, ww=1.9, wh=wh, ped=is_nobile)
        # Central South bay windows too
        add_window_ns(0.0, -19.0, -1, floor_z, ww=2.2, wh=wh, ped=is_nobile)
        add_window_ns(-3.6, -19.0, -1, floor_z, ww=1.8, wh=wh, ped=False)
        add_window_ns(3.6, -19.0, -1, floor_z, ww=1.8, wh=wh, ped=False)
        for wy in (-11.0, -6.6, -2.2, 2.2, 6.6, 11.0):
            add_window_ew(wy, 23.0, +1, floor_z, ww=1.8, wh=wh)
            add_window_ew(wy, -23.0, -1, floor_z, ww=1.8, wh=wh)

    # 3. Grand North Frontispiece (中轴正立面 — facing +Y directly down Toledo Main Axis X=249.5!)
    # Projecting stone portico body
    m_ash.add_box(-6.8, 6.8, 18.8, 20.4, 0.0, 21.8, top=True)
    # 4 paired giant Tuscan pilasters framing portal
    for px in (-6.0, -3.9, 3.9, 6.0):
        m_ash.add_box(px - 0.65, px + 0.65, 20.0, 21.1, 0.0, 2.0)  # plinth
        m_ash.add_box(px - 0.52, px + 0.52, 20.1, 20.9, 2.0, 19.8) # shaft
        m_ash.add_box(px - 0.72, px + 0.72, 20.0, 21.15, 19.8, 20.6) # capital
    # Heavy horizontal entablature above portico
    m_ash.add_box(-7.5, 7.5, 19.0, 21.5, 20.6, 22.4, top=True)
    # Grand recessed arched oak double portal proud of portico wall (Y=20.3..20.65, band 2 oak + band 0 iron studs/frame)
    m_ash.add_box(-3.5, 3.5, 20.3, 21.05, 0.0, 10.6)
    m_iron.add_box(-2.8, 2.8, 20.3, 21.12, 0.2, 9.6, band=2)
    m_iron.add_box(-0.15, 0.15, 20.3, 21.22, 0.2, 9.6, band=0)
    for hz in (2.2, 4.8, 7.4):
        m_iron.add_box(-2.8, 2.8, 20.3, 21.24, hz, hz + 0.24, band=0)
    # Upper central balcony window
    add_window_ns(0.0, 20.4, +1, 12.2, ww=2.8, wh=5.2, ped=True)

    # Monumental Triangular Herrerian Pediment (Z: 22.4 .. 28.8)
    ped_l, ped_r, ped_t = (-7.8, 21.2, 22.4), (7.8, 21.2, 22.4), (0.0, 21.2, 28.8)
    ped_lb, ped_rb, ped_tb = (-7.8, 18.8, 22.4), (7.8, 18.8, 22.4), (0.0, 18.8, 28.8)
    m_ash.add_tri_tiled(ped_r, ped_l, ped_t)      # front tympanum (+Y)
    m_ash.add_tri_tiled(ped_lb, ped_rb, ped_tb)   # back
    m_ash.add_quad_tiled(ped_l, ped_t, ped_tb, ped_lb)  # left raking roof
    m_ash.add_quad_tiled(ped_t, ped_r, ped_rb, ped_tb)  # right raking roof
    # Sculpted Emerald-Green Inquisition Cross relief centered inside the pediment tympanum!
    m_iron.add_box(-0.55, 0.55, 21.1, 21.55, 23.1, 27.1, band=1)
    m_iron.add_box(-1.85, 1.85, 21.1, 21.55, 25.1, 26.0, band=1)
    # Crown pediment apex with Herrerian stone ball & iron cross finial
    m_ash.add_frustum(0.0, 20.4, 28.8, 30.2, 0.75, 0.75, 0.32, 0.32)
    m_ash.add_sphere(0.0, 20.4, 30.85, 0.72, rings=6, segs=10)
    m_iron.add_box(-0.16, 0.16, 20.25, 20.55, 31.4, 35.2, band=0)
    m_iron.add_box(-1.1, 1.1, 20.25, 20.55, 33.4, 33.75, band=0)

    # 4. TWO FIXED INQUISITION FULL COAT-OF-ARMS VERTICAL BANNERS flanking the North Portal!
    #    (Dynamic Lord heraldry `spr_banner_a` poles are placed separately in the .sco!)
    for sx in (-1, 1):
        bx = sx * 9.8
        by = 19.85
        # Forged iron wall crossarm bracket
        m_iron.add_box(bx - 2.7, bx + 2.7, 18.9, by + 0.28, 17.6, 17.95, band=0)
        # Vertical tapestry hanging Z: 10.0 .. 17.6 (4.8m wide x 7.6m tall — noble undistorted heraldic proportion!)
        segs_z = 6
        bw = 2.4
        for zi in range(segs_z):
            t0 = zi / segs_z
            t1 = (zi + 1) / segs_z
            z_top = 17.6 - t0 * 7.6
            z_bot = 17.6 - t1 * 7.6
            off0 = math.sin(t0 * math.pi * 2.0) * 0.12
            off1 = math.sin(t1 * math.pi * 2.0) * 0.12
            # Front face (+Y outward normal — viewer faces -Y so +bw is viewer LEFT -> u=0, -bw is viewer RIGHT -> u=1!)
            m_arm.add_quad_uv(
                (bx + bw, by + off1, z_bot),
                (bx - bw, by + off1, z_bot),
                (bx - bw, by + off0, z_top),
                (bx + bw, by + off0, z_top),
                (0.0, t1), (1.0, t1), (1.0, t0), (0.0, t0),
            )
            # Back face (-Y)
            m_arm.add_quad_uv(
                (bx - bw, by + off1 - 0.04, z_bot),
                (bx + bw, by + off1 - 0.04, z_bot),
                (bx + bw, by + off0 - 0.04, z_top),
                (bx - bw, by + off0 - 0.04, z_top),
                (1.0, t1), (0.0, t1), (0.0, t0), (1.0, t0),
            )

    # 5. Main Hipped Black-Slate Roof (Z: 26.5 .. 33.2) + Central Herrerian Stone Lantern/Cupola
    m_slat.add_frustum(0, 0, 26.5, 33.2, 23.8, 19.8, 14.0, 9.5, top=True)
    # Central cupola drum (El Escorial silhouette accent)
    m_ash.add_box(-5.5, 5.5, -5.5, 5.5, 32.8, 36.8, top=True)
    m_slat.add_frustum(0, 0, 36.8, 41.2, 5.8, 5.8, 0.3, 0.3, top=True)
    m_iron.add_box(-0.18, 0.18, -0.18, 0.18, 41.0, 44.5, band=0)
    m_iron.add_box(-1.1, 1.1, -0.15, 0.15, 42.9, 43.25, band=0)

    # 6. FOUR ICONIC CORNER SQUARE TOWERS + FLEMISH BLACK-SLATE NEEDLE SPIRES (Peaking at Z = 46.0m!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = sx * 23.6, sy * 19.6
            hw = 5.6  # 11.2 x 11.2m tower footprint
            # Granite shaft Z: 0 .. 31.2m
            m_gran.add_box(tx - hw, tx + hw, ty - hw, ty + hw, 0.0, 31.2, top=True)
            col.add_box(tx - hw, tx + hw, ty - hw, ty + hw, 0.0, 44.0)
            # Base plinth + story bands + top cornice
            m_ash.add_box(tx - hw - 0.45, tx + hw + 0.45, ty - hw - 0.45, ty + hw + 0.45, 0.0, 2.4)
            for cz, h, ov in [(8.8, 0.55, 0.4), (17.2, 0.55, 0.4), (25.2, 0.6, 0.45), (30.2, 1.1, 0.95)]:
                m_ash.add_box(tx - hw - ov, tx + hw + ov, ty - hw - ov, ty + hw + ov, cz, cz + h, top=True)
            # Corner Herrerian stone balls on tower parapet
            for bx in (-1, 1):
                for by in (-1, 1):
                    px, py = tx + bx * (hw + 0.2), ty + by * (hw + 0.2)
                    m_ash.add_frustum(px, py, 31.3, 32.3, 0.45, 0.45, 0.2, 0.2)
                    m_ash.add_sphere(px, py, 32.7, 0.46, rings=5, segs=8)
            # Austere narrow vertical tower windows on outer faces
            for wz in (12.0, 20.5, 26.8):
                # North/South outer face
                fy = ty + sy * hw
                add_window_ns(tx - 2.1, fy, sy, wz, ww=1.3, wh=2.6, ped=False)
                add_window_ns(tx + 2.1, fy, sy, wz, ww=1.3, wh=2.6, ped=False)
                # East/West outer face
                fx = tx + sx * hw
                add_window_ew(ty - 2.1, fx, sx, wz, ww=1.3, wh=2.6)
                add_window_ew(ty + 2.1, fx, sx, wz, ww=1.3, wh=2.6)
            # Iconic El Escorial / Alcázar de Toledo Flemish Black-Slate Spire:
            # Lower steep hipped roof skirt (31.2 -> 35.8) + octagonal/square stone lantern (35.8 -> 38.0) + needle spire (38.0 -> 44.2) + wrought-iron finial -> 46.0m!
            m_slat.add_frustum(tx, ty, 31.2, 35.8, hw + 0.7, hw + 0.7, 2.4, 2.4, top=True)
            m_ash.add_box(tx - 2.2, tx + 2.2, ty - 2.2, ty + 2.2, 35.8, 37.8, top=True)
            m_slat.add_frustum(tx, ty, 37.8, 44.2, 2.5, 2.5, 0.14, 0.14, top=True)
            # Iron spire finial + cross peaking at exact Z = 46.0m
            m_iron.add_cylinder(tx, ty, 44.0, 46.0, 0.14, 0.05, segs=6, band=0)
            m_iron.add_box(tx - 0.85, tx + 0.85, ty - 0.12, ty + 0.12, 44.9, 45.18, band=0)
            m_iron.add_sphere(tx, ty, 44.45, 0.34, rings=5, segs=8, band=0)

    meshes = [
        m_gran.to_raw("k1h_toledo_alcazar", "k1h_tol_granite"),
        m_ash.to_raw("k1h_toledo_alcazar.1", "k1h_tol_ashlar"),
        m_slat.to_raw("k1h_toledo_alcazar.2", "k1h_tol_slate"),
        m_iron.to_raw("k1h_toledo_alcazar.3", "k1h_tol_ironwood"),
        m_arm.to_raw("k1h_toledo_alcazar.4", "k1h_tol_inq_arms"),
    ]
    body = col.to_raw("bo_k1h_toledo_alcazar")
    print(f"  Built k1h_toledo_alcazar (5 submeshes, {sum(len(m.tris) for m in (m_gran,m_ash,m_slat,m_iron,m_arm))} tris, H=46.0m)")
    return meshes, body


def port_toledo_cathedral():
    """
    Extract all 7 submeshes + bo_meaux_cathedral verbatim from Carpathian Solid & Shade
    `Innistrad_architecture_2.brf`, recenter XY to (0,0,minZ=0), remap all materials to
    independent K1 Herrerian granite + black slate + desaturated stained glass, and append
    a 16m battered granite foundation plinth (.7) so it anchors seamlessly into Z=54.8 plateau.
    """
    src_path = CARP_DIR / "Resource" / "Innistrad_architecture_2.brf"
    src_data = src_path.read_bytes()

    secs = frs.parse_brf(str(src_path), stop_on_unknown=True)
    cathedral_raws = {}
    for st, items in secs:
        if st != "mesh":
            continue
        for it in items:
            nm = it["name"]
            if nm.split(".")[0] == "meaux_cathedral" and ".lod" not in nm.lower():
                raw = it["raw"]
                o = 0
                nl = struct.unpack_from("<I", raw, o)[0]
                o += 4 + nl + 4
                ml = struct.unpack_from("<I", raw, o)[0]
                o += 4 + ml
                npos = struct.unpack_from("<I", raw, o)[0]
                pos_rel = o + 4
                cathedral_raws[nm] = (it["mat"], npos, pos_rel, raw)

    assert len(cathedral_raws) == 7, f"Expected 7 meaux_cathedral submeshes, got {sorted(cathedral_raws)}"

    # Compute global recenter shift from all cathedral verts
    all_xs, all_ys, all_zs = [], [], []
    for nm, (mat, npos, pos_rel, raw) in cathedral_raws.items():
        for i in range(npos):
            x, y, z = struct.unpack_from("<3f", raw, pos_rel + i * 12)
            all_xs.append(x)
            all_ys.append(y)
            all_zs.append(z)
    dx = -(min(all_xs) + max(all_xs)) * 0.5
    dy = -(min(all_ys) + max(all_ys)) * 0.5
    dz = -min(all_zs)
    w_x = max(all_xs) - min(all_xs)
    w_y = max(all_ys) - min(all_ys)
    h_z = max(all_zs) - min(all_zs)
    print(f"  Cathedral raw bbox: {w_x:.1f} x {w_y:.1f} x H {h_z:.1f}m | recenter shift=({dx:.2f}, {dy:.2f}, {dz:.2f})")

    mat_remap = {
        "roof_a": "k1h_tol_slate",
        "planks_4_interior": "k1h_tol_timber",
        "stone_wall_1": "k1h_tol_granite",
        "window_gothic_high": "k1h_tol_win_high",
        "window_gothic_low": "k1h_tol_win_low",
        "window_gothic_large": "k1h_tol_win_large",
        "window_gothic_rose": "k1h_tol_win_rose",
    }

    out_meshes = []
    for nm in sorted(cathedral_raws):
        mat, npos, pos_rel, raw = cathedral_raws[nm]
        new_nm = nm.replace("meaux_cathedral", "k1h_toledo_cathedral", 1)
        new_mat = mat_remap[mat]
        # Rewrite name, material, and shifted positions cleanly
        o = 0
        nl = struct.unpack_from("<I", raw, o)[0]
        o += 4 + nl
        flags_bytes = raw[o : o + 4]
        o += 4
        ml = struct.unpack_from("<I", raw, o)[0]
        o += 4 + ml
        npos2 = struct.unpack_from("<I", raw, o)[0]
        o += 4
        assert npos2 == npos
        shifted_pos = bytearray(npos * 12)
        for i in range(npos):
            x, y, z = struct.unpack_from("<3f", raw, o + i * 12)
            struct.pack_into("<3f", shifted_pos, i * 12, x + dx, y + dy, z + dz)
        tail_rest = raw[o + npos * 12 :]
        out_meshes.append(
            pack_tag(new_nm) + flags_bytes + pack_tag(new_mat) + struct.pack("<I", npos) + bytes(shifted_pos) + tail_rest
        )

    # Append submesh .7: battered Herrerian granite foundation plinth (Z: -24.0 .. +0.35m -> anchors below street Z=35m!)
    plinth = ArchMesh(tile_m=5.0)
    plinth.add_frustum(0.0, 0.0, -24.0, 0.35, w_x * 0.5 + 4.5, w_y * 0.5 + 4.5, w_x * 0.5 + 1.4, w_y * 0.5 + 1.4, top=True)
    out_meshes.append(plinth.to_raw("k1h_toledo_cathedral.7", "k1h_tol_ashlar"))

    # Extract & shift native bo_meaux_cathedral collision body verbatim!
    bp = src_data.find(pack_tag("bo_meaux_cathedral"))
    assert bp >= 0
    o = bp + len(pack_tag("bo_meaux_cathedral"))
    sl = struct.unpack_from("<I", src_data, o)[0]
    st = src_data[o + 4 : o + 4 + sl].decode("latin1")
    assert st == "manifold"
    o += 4 + sl
    nv = struct.unpack_from("<I", src_data, o)[0]
    o += 4
    sh_bverts = bytearray(nv * 12)
    for i in range(nv):
        x, y, z = struct.unpack_from("<3f", src_data, o + i * 12)
        struct.pack_into("<3f", sh_bverts, i * 12, x + dx, y + dy, z + dz)
    o += nv * 12
    nf = struct.unpack_from("<I", src_data, o)[0]
    f_start = o
    o += 4
    for _ in range(nf):
        o += 8
        k = struct.unpack_from("<I", src_data, o)[0]
        o += 4 + k * 4
    faces_blob = src_data[f_start:o]
    body_raw = pack_tag("bo_k1h_toledo_cathedral") + pack_tag("manifold") + struct.pack("<I", nv) + bytes(sh_bverts) + faces_blob
    print(f"  Ported k1h_toledo_cathedral (8 submeshes + native bo_k1h_toledo_cathedral {nv}v/{nf}f, H={h_z:.1f}m)")
    return out_meshes, body_raw


def build_toledo_tribunal():
    """
    Plaza Center Auto-da-fé Judgment Tribunal (宗教裁判所审判台 — NO FIRE!):
      - Exact 6.8 x 6.8m outer stepped Herrerian ashlar granite platform (100% inside
        7.7x9.0m Plaza AI-mesh cutout, leaving W=6.1m / E=7.1m / N=9.3m / S=8.5m walkways!)
      - 3 walkable granite steps on all 4 sides rising to Z = 1.35m dais
      - Central towering Inquisition Knotted Emerald-Green Cross Altar Monument (Z: 1.35..5.6m)
        facing due North (+Y) directly toward players entering from EP 0
      - Front stone Sentencing Lectern (宣判讲台) with open iron-bound verdict ledger
      - 12 tall white spermaceti candle columns (鲸蜡白蜡烛) on forged-iron standing candelabras
        flanking the altar & all 4 corners (zero blazing fire!)
    """
    m_ash  = ArchMesh(tile_m=2.8)
    m_gran = ArchMesh(tile_m=3.0)
    m_irn  = ArchMesh(tile_m=1.2)   # band 0 forged iron, 1 emerald enamel, 2 oak, 3 dark glass
    m_cnd  = ArchMesh(tile_m=1.2)   # band 0 white spermaceti wax, 1 parchment ledger, 2 subtle warm wick, 3 iron
    col    = ManifoldBodyBuilder()

    # Foundation skirt below plaza floor (Z: -0.6..0)
    m_ash.add_box(-3.45, 3.45, -3.45, 3.45, -0.6, 0.0, top=False)

    # 3 concentric stepped Herrerian ashlar granite tiers (6.8x6.8 -> upper dais 4.8x4.8 at Z=1.35m)
    tiers = [
        (3.40, 0.00, 0.45),
        (2.90, 0.45, 0.90),
        (2.40, 0.90, 1.35),
    ]
    for hw, z0, z1 in tiers:
        m_ash.add_box(-hw, hw, -hw, hw, z0, z1, top=True)
        col.add_box(-hw, hw, -hw, hw, z0, z1)

    # Smooth Guadarrama granite inlay floor slab on upper dais
    m_gran.add_box(-2.22, 2.22, -2.22, 2.22, 1.34, 1.40, top=True)

    # Perimeter low wrought-iron stanchions & rails on East/West/South rear edges (North open for stairs!)
    for sx in (-1, 1):
        for bx, by in [(sx * 2.24, -2.24), (sx * 2.24, -0.8), (sx * 2.24, 0.8), (sx * 2.24, 2.24)]:
            m_irn.add_cylinder(bx, by, 1.35, 2.20, 0.06, 0.05, segs=8, band=0)
            m_irn.add_sphere(bx, by, 2.24, 0.09, rings=4, segs=6, band=0)
        # Side top rails
        m_irn.add_box(sx * 2.21, sx * 2.27, -2.24, 2.24, 2.02, 2.09, band=0)
    # Rear (-Y) rail
    m_irn.add_box(-2.24, 2.24, -2.27, -2.21, 2.02, 2.09, band=0)

    # Central Stepped Granite Altar Plinth + Tall Inquisition Knotted Emerald-Green Cross (at Y=-0.55, Z=1.40..5.65m)
    cy = -0.55
    m_ash.add_box(-1.35, 1.35, cy - 0.72, cy + 0.72, 1.38, 1.85, top=True)
    m_gran.add_box(-0.95, 0.95, cy - 0.55, cy + 0.55, 1.85, 2.55, top=True)
    m_ash.add_box(-1.05, 1.05, cy - 0.62, cy + 0.62, 2.55, 2.70, top=True)
    col.add_box(-1.10, 1.10, cy - 0.65, cy + 0.65, 1.38, 5.65)

    # Monumental Iron-Framed Knotted Emerald Green Cross rising from Altar (Z: 2.70 .. 5.65m, arm span 1.90m)
    m_irn.add_box(-0.18, 0.18, cy - 0.16, cy + 0.16, 2.70, 5.65, band=0)
    m_irn.add_box(-0.95, 0.95, cy - 0.16, cy + 0.16, 4.45, 4.82, band=0)
    # Proud Emerald-Green Enamel Cross faces (+Y and -Y)
    m_irn.add_box(-0.12, 0.12, cy - 0.21, cy + 0.21, 2.82, 5.56, band=1)
    m_irn.add_box(-0.88, 0.88, cy - 0.21, cy + 0.21, 4.51, 4.76, band=1)
    # Knotted tree-branch stubs along vertical shaft & arms
    for kx, kz in [(-0.24, 3.35), (0.24, 3.85), (-0.24, 5.18), (0.24, 5.30), (-0.58, 4.86), (0.55, 4.41)]:
        m_irn.add_frustum(kx, cy, kz - 0.08, kz + 0.08, 0.08, 0.16, 0.05, 0.12, band=1, top=True)
    # Subtle green cross plaque inlaid on North front step riser
    m_irn.add_box(-0.10, 0.10, 3.39, 3.45, 0.08, 0.42, band=1)
    m_irn.add_box(-0.24, 0.24, 3.39, 3.45, 0.26, 0.34, band=1)

    # Front Stone Sentencing Lectern (宣判讲台) at (0.0, +1.15, Z=1.40..2.65) facing North (+Y)
    ly = 1.15
    m_ash.add_box(-0.55, 0.55, ly - 0.38, ly + 0.38, 1.38, 1.56, top=True)
    m_gran.add_box(-0.36, 0.36, ly - 0.26, ly + 0.26, 1.56, 2.38, top=True)
    m_ash.add_box(-0.58, 0.58, ly - 0.36, ly + 0.36, 2.38, 2.52, top=True)
    # Open iron-bound Sentencing Verdict Book on top of lectern (band 1 parchment + band 2 oak cover)
    m_irn.add_box(-0.38, 0.38, ly - 0.24, ly + 0.24, 2.52, 2.58, band=2)
    m_cnd.add_box(-0.34, -0.02, ly - 0.20, ly + 0.20, 2.57, 2.63, band=1)
    m_cnd.add_box(0.02, 0.34, ly - 0.20, ly + 0.20, 2.57, 2.63, band=1)
    col.add_box(-0.55, 0.55, ly - 0.38, ly + 0.38, 1.38, 2.65)

    # 12 Tall White Spermaceti Candle Columns (鲸蜡大白蜡烛) on forged-iron candelabras — NO blazing fire!
    candle_specs = [
        # 4 tall corner stone-and-iron candelabrum pillars
        (-2.05,  2.05, 1.38, 1.10, 1.35, 0.10),
        ( 2.05,  2.05, 1.38, 1.10, 1.35, 0.10),
        (-2.05, -2.05, 1.38, 1.10, 1.35, 0.10),
        ( 2.05, -2.05, 1.38, 1.10, 1.35, 0.10),
        # 4 mid-tier altar flanking tall white candles
        (-1.55, cy + 0.30, 1.38, 0.85, 1.25, 0.09),
        ( 1.55, cy + 0.30, 1.38, 0.85, 1.25, 0.09),
        (-1.55, cy - 0.35, 1.38, 0.95, 1.40, 0.09),
        ( 1.55, cy - 0.35, 1.38, 0.95, 1.40, 0.09),
        # 4 altar-top white liturgical candles right beside the Green Cross
        (-0.78, cy + 0.15, 2.70, 0.22, 0.95, 0.075),
        ( 0.78, cy + 0.15, 2.70, 0.22, 0.95, 0.075),
        (-0.50, cy - 0.15, 2.70, 0.28, 1.15, 0.075),
        ( 0.50, cy - 0.15, 2.70, 0.28, 1.15, 0.075),
    ]
    for cx_c, cy_c, z_base, stand_h, wax_h, r_wax in candle_specs:
        # Forged iron tripod base + shaft + drip pan
        m_irn.add_frustum(cx_c, cy_c, z_base, z_base + 0.12, r_wax * 2.2, r_wax * 2.2, r_wax * 0.9, r_wax * 0.9, band=0)
        m_irn.add_cylinder(cx_c, cy_c, z_base + 0.12, z_base + stand_h, r_wax * 0.45, r_wax * 0.35, segs=8, band=0)
        m_irn.add_cylinder(cx_c, cy_c, z_base + stand_h, z_base + stand_h + 0.08, r_wax * 1.6, r_wax * 1.8, segs=10, band=0)
        # Tall white spermaceti wax column (band 0)
        z_w0 = z_base + stand_h + 0.08
        z_w1 = z_w0 + wax_h
        m_cnd.add_cylinder(cx_c, cy_c, z_w0, z_w1, r_wax, r_wax * 0.90, segs=10, band=0, cap_top=True)
        # Tiny dark wick + subtle unlit/tiny muted amber tip (NOT a fire particle!)
        m_irn.add_cylinder(cx_c, cy_c, z_w1, z_w1 + 0.09, 0.014, 0.010, segs=6, band=0)

    meshes = [
        m_ash.to_raw("k1h_toledo_tribunal", "k1h_tol_ashlar"),
        m_gran.to_raw("k1h_toledo_tribunal.1", "k1h_tol_granite"),
        m_irn.to_raw("k1h_toledo_tribunal.2", "k1h_tol_ironwood"),
        m_cnd.to_raw("k1h_toledo_tribunal.3", "k1h_tol_candle"),
    ]
    body = col.to_raw("bo_k1h_toledo_tribunal")
    print(f"  Built k1h_toledo_tribunal (4 submeshes, 6.8x6.8xH5.65m, 12 white candles, NO fire, {sum(len(m.tris) for m in (m_ash,m_gran,m_irn,m_cnd))} tris)")
    return meshes, body


def build_toledo_tribunal_stands():
    """
    4-tier Herrerian Ashlar Granite Spectators' Bleacher (审判广场阶梯看台):
      - 12.0m long (Y: -6..+6) x 3.6m deep (X: -1.8..+1.8) x H 2.4m, facing West (-X)
      - Sits cleanly along East plaza border at (263.8, 119.3, 35.3), 100% outside AI-mesh!
    """
    m_ash  = ArchMesh(tile_m=3.2)
    m_gran = ArchMesh(tile_m=3.0)
    col    = ManifoldBodyBuilder()

    # Foundation skirt
    m_ash.add_box(-1.85, 1.85, -6.05, 6.05, -0.6, 0.0, top=False)
    # 4 tiered granite stone seating risers stepping UP toward +X (East)
    for ti in range(4):
        x0 = -1.8 + ti * 0.82
        x1 = 1.8
        z0 = ti * 0.52
        z1 = (ti + 1) * 0.52
        m_ash.add_box(x0, x1, -5.6, 5.6, z0, z1, top=False)
        m_gran.add_box(x0 - 0.05, x1, -5.6, 5.6, z1 - 0.12, z1, top=True)
        col.add_box(x0, x1, -5.6, 5.6, z0, z1)
    # Rear parapet wall (+X) & North/South stepped stone end cheek-walls w/ Herrerian balls
    m_ash.add_box(1.45, 1.85, -6.0, 6.0, 0.0, 2.75, top=True)
    col.add_box(1.45, 1.85, -6.0, 6.0, 0.0, 2.75)
    for sy in (-1, 1):
        m_ash.add_box(-1.85, 1.85, sy * 5.6 - (0.4 if sy < 0 else 0.0), sy * 5.6 + (0.4 if sy > 0 else 0.0), 0.0, 2.35, top=True)
        py = sy * 5.8
        m_ash.add_sphere(1.65, py, 3.05, 0.28, rings=5, segs=8)
        m_ash.add_sphere(-1.60, py, 2.60, 0.24, rings=5, segs=8)

    meshes = [
        m_ash.to_raw("k1h_toledo_tribunal_stands", "k1h_tol_ashlar"),
        m_gran.to_raw("k1h_toledo_tribunal_stands.1", "k1h_tol_granite"),
    ]
    body = col.to_raw("bo_k1h_toledo_tribunal_stands")
    print(f"  Built k1h_toledo_tribunal_stands (2 submeshes, 3.6x12xH2.75m, {len(m_ash.tris)+len(m_gran.tris)} tris)")
    return meshes, body


def build_toledo_quemadero_base():
    """
    Permanent Herrerian Stone Quemadero Base (塞维利亚塔布拉达式永久石砌火刑台基):
      - 8.4 x 8.4m stepped granite platform rising to Z = 1.60m hearth deck
      - Permanent scorched ash/charcoal central hearth slab (5.4 x 5.4m) ready to host the
        exact Carpathian Bucharest burning pyre cluster (11x wood_heap_b + 4x impaled heretics
        + spr_Village_fire_big + spr_light_red)!
      - 4 corner tall square ashlar granite pedestals (X=+-3.15, Y=+-3.15, Z=1.60..2.85m)
        built to carry the 4 Seville-Tablada Prophet Statues!
    """
    m_ash  = ArchMesh(tile_m=3.0)
    m_pyr  = ArchMesh(tile_m=1.8)  # band 0 scorched ash/soot, band 2 ember fissures
    m_irn  = ArchMesh(tile_m=1.2)  # band 0 forged iron rings/chains
    col    = ManifoldBodyBuilder()

    # Deep foundation skirt (Z: -1.2..0)
    m_ash.add_box(-4.25, 4.25, -4.25, 4.25, -1.2, 0.0, top=False)

    # 4 heavy stepped Herrerian granite tiers (8.4x8.4 -> 6.6x6.6 upper deck at Z=1.60m)
    tiers = [
        (4.20, 0.00, 0.40),
        (3.90, 0.40, 0.80),
        (3.60, 0.80, 1.20),
        (3.30, 1.20, 1.60),
    ]
    for hw, z0, z1 in tiers:
        m_ash.add_box(-hw, hw, -hw, hw, z0, z1, top=True)
        col.add_box(-hw, hw, -hw, hw, z0, z1)

    # Permanent scorched charcoal/ash hearth bed + low dark charred ash mound (NO garish orange stripes;
    # real flickering orange fire glow comes from spr_Village_fire_big + spr_light_red!)
    m_pyr.add_box(-2.90, 2.90, -2.90, 2.90, 1.58, 1.66, band=0)
    m_pyr.add_frustum(0.0, 0.0, 1.65, 1.88, 2.25, 2.25, 1.55, 1.55, band=1, top=True)

    # 4 corner monumental Prophet Statue pedestals (X=+-3.05, Y=+-3.05, Z=1.60..2.85m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * 3.05, sy * 3.05
            m_ash.add_box(px - 0.72, px + 0.72, py - 0.72, py + 0.72, 1.60, 1.85, top=True)
            m_ash.add_box(px - 0.56, px + 0.56, py - 0.56, py + 0.56, 1.85, 2.68, top=True)
            m_ash.add_box(px - 0.68, px + 0.68, py - 0.68, py + 0.68, 2.68, 2.85, top=True)
            col.add_box(px - 0.65, px + 0.65, py - 0.65, py + 0.65, 1.60, 5.80)
            # Forged iron ash-anchor rings on outer plinth face
            m_irn.add_box(px - 0.14, px + 0.14, py + sy * 0.54, py + sy * 0.64, 2.15, 2.42, band=0)

    meshes = [
        m_ash.to_raw("k1h_toledo_quemadero_base", "k1h_tol_ashlar"),
        m_pyr.to_raw("k1h_toledo_quemadero_base.1", "k1h_tol_pyre"),
        m_irn.to_raw("k1h_toledo_quemadero_base.2", "k1h_tol_ironwood"),
    ]
    body = col.to_raw("bo_k1h_toledo_quemadero_base")
    print(f"  Built k1h_toledo_quemadero_base (3 submeshes, 8.4x8.4xH2.85m pedestals, {sum(len(m.tris) for m in (m_ash,m_pyr,m_irn))} tris)")
    return meshes, body


def port_toledo_prophet_statue():
    """
    Clone high-poly robed classical statue `statue_female_marble` from wsc_strongholds_geo.brf,
    scale cleanly to H = 3.0m (recentered at XY=0, minZ=0), and remap to K1 weathered granite
    `k1h_tol_granite` for the 4 Seville-Tablada corner Prophet Statues!
    """
    src_path = RES_DIR / "wsc_strongholds_geo.brf"
    secs = frs.parse_brf(str(src_path), stop_on_unknown=True)
    raw = None
    for st, items in secs:
        if st == "mesh":
            for it in items:
                if it["name"] == "statue_female_marble":
                    raw = it["raw"]
                    break
    assert raw is not None, "statue_female_marble missing from wsc_strongholds_geo.brf"

    o = 0
    nl = struct.unpack_from("<I", raw, o)[0]; o += 4 + nl
    flags_bytes = raw[o : o + 4]; o += 4
    ml = struct.unpack_from("<I", raw, o)[0]; o += 4 + ml
    npos = struct.unpack_from("<I", raw, o)[0]; o += 4
    pts = [struct.unpack_from("<3f", raw, o + i * 12) for i in range(npos)]
    tail_rest = raw[o + npos * 12 :]

    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    cx, cy, minz = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, min(zs)
    sc = 3.0 / max(max(zs) - minz, 0.1)
    sh = bytearray(npos * 12)
    for i, (x, y, z) in enumerate(pts):
        struct.pack_into("<3f", sh, i * 12, (x - cx) * sc, (y - cy) * sc, (z - minz) * sc)

    mesh_raw = pack_tag("k1h_toledo_prophet_statue") + flags_bytes + pack_tag("k1h_tol_statue") + struct.pack("<I", npos) + bytes(sh) + tail_rest
    col = ManifoldBodyBuilder()
    col.add_box(-0.55, 0.55, -0.55, 0.55, 0.0, 3.0)
    print(f"  Ported k1h_toledo_prophet_statue (cloned statue_female_marble -> H=3.0m smooth sculpted K1 granite)")
    return [mesh_raw], col.to_raw("bo_k1h_toledo_prophet_statue")


def port_bucharest_pyre_heretic():
    """
    Port exact `witcher_impaled_sorcerer` + full-mipmap `k1h_pyre_heretic.dds` from
    Carpathian Solid & Shade (the exact Bucharest burning-pyre stake figure!).
    """
    src_dds = CARP_DIR / "Textures" / "witcher_impaled_sorcerer_diffuse.dds"
    dst_dds = TEX_DIR / "k1h_pyre_heretic.dds"
    im = Image.open(src_dds).convert("RGB")
    save_dds_full_mips(im, dst_dds, "dxt1")

    src_brf = CARP_DIR / "Resource" / "vn_Innistrad_dungeons.brf"
    secs = frs.parse_brf(str(src_brf), stop_on_unknown=True)
    raw = None
    for st, items in secs:
        if st == "mesh":
            for it in items:
                if it["name"] == "witcher_impaled_sorcerer":
                    raw = it["raw"]
                    break
    assert raw is not None, "witcher_impaled_sorcerer missing from Carpathian vn_Innistrad_dungeons.brf"

    o = 0
    nl = struct.unpack_from("<I", raw, o)[0]; o += 4 + nl
    flags_bytes = raw[o : o + 4]; o += 4
    ml = struct.unpack_from("<I", raw, o)[0]; o += 4 + ml
    rest = raw[o:]
    mesh_raw = pack_tag("k1h_toledo_pyre_heretic") + flags_bytes + pack_tag("k1h_tol_heretic") + rest
    col = ManifoldBodyBuilder()
    col.add_box(-0.35, 0.35, -0.35, 0.35, 0.0, 2.6)
    print("  Ported k1h_toledo_pyre_heretic (Carpathian Bucharest witcher_impaled_sorcerer + k1h_pyre_heretic.dds)")
    return [mesh_raw], col.to_raw("bo_k1h_toledo_pyre_heretic")


def build_toledo_grand_stairs():
    """
    Monumental Herrerian Ceremonial Stone Staircase (宏伟大台阶):
      - 20m wide x 49m long, climbing +21.7m from Y=+24.5, Z=0.0 up to Y=-24.5, Z=+21.7m
      - Placed at (249.5, -2.5, 43.0) -> links main axis inner square straight into
        the Alcázar front terrace at Z = 64.7m!
      - 3 stepped flights with wide ceremonial landings, heavy cheek walls, balustrades,
        Herrerian stone piers & balls (bolas herrerianas), and solid 12m foundation skirt.
    """
    m_ash  = ArchMesh(tile_m=4.5)
    m_gran = ArchMesh(tile_m=4.0)
    col    = ManifoldBodyBuilder()

    # 3 flights + 2 intermediate landings + top terrace bridge
    # Y runs from +24.5 (bottom, Z=0) to -24.5 (top, Z=21.7)
    segments = [
        # (y_start, y_end, z_start, z_end, n_steps)
        (24.5, 11.5, 0.0, 7.2, 18),    # Flight 1
        (11.5,  7.0, 7.2, 7.2,  1),    # Landing 1
        ( 7.0, -6.0, 7.2, 14.4, 18),   # Flight 2
        (-6.0,-10.5,14.4, 14.4,  1),   # Landing 2
        (-10.5,-22.5,14.4, 21.7, 18),  # Flight 3
        (-22.5,-26.5,21.7, 21.7,  1),  # Top landing bridging into Alcazar terrace
    ]
    half_w = 8.4  # 16.8m clear stair tread width + 2x1.8m cheek walls = 20.4m total

    for y0, y1, z0, z1, nst in segments:
        if nst == 1:
            m_gran.add_box(-half_w, half_w, y1, y0, z0 - 1.2, z0, top=True)
            m_ash.add_box(-half_w - 0.2, half_w + 0.2, y1, y0, -12.0, z0 - 1.2, top=False)
            col.add_box(-half_w, half_w, y1, y0, z0 - 1.2, z0)
        else:
            dy = (y1 - y0) / nst
            dz = (z1 - z0) / nst
            # Solid under-ramp masonry core
            m_ash.add_box(-half_w, half_w, y1, y0, -12.0, z0, top=False)
            for i in range(nst):
                sy0 = y0 + i * dy
                sy1 = y0 + (i + 1) * dy
                sz = z0 + (i + 1) * dz
                m_gran.add_box(-half_w, half_w, sy1, sy0, sz - dz - 0.5, sz, top=True)
            # Smooth sloped collision ramp approximated by 6 stepped blocks
            for ci in range(6):
                cy0 = y0 + (y1 - y0) * ci / 6.0
                cy1 = y0 + (y1 - y0) * (ci + 1) / 6.0
                cz = z0 + (z1 - z0) * (ci + 1) / 6.0
                col.add_box(-half_w, half_w, cy1, cy0, cz - 2.0, cz)

    # Stepped flanking cheek-walls (balustrades + Herrerian obelisk-ball piers at every landing!)
    pier_specs = [
        (24.5, 0.0), (11.5, 7.2), (7.0, 7.2), (-6.0, 14.4), (-10.5, 14.4), (-22.5, 21.7),
    ]
    for sx in (-1, 1):
        cx = sx * (half_w + 1.0)
        # Stepped retaining wall sections
        for idx in range(len(pier_specs) - 1):
            ya, za = pier_specs[idx]
            yb, zb = pier_specs[idx + 1]
            z_top = max(za, zb) + 1.4
            m_ash.add_box(cx - 1.0, cx + 1.0, yb, ya, -12.0, z_top, top=True)
            col.add_box(cx - 1.0, cx + 1.0, yb, ya, -12.0, z_top)
        # Monumental piers with Herrerian stone balls (bolas) at each landing
        for py, pz in pier_specs:
            m_ash.add_box(cx - 1.3, cx + 1.3, py - 1.3, py + 1.3, -12.0, pz + 2.6, top=True)
            m_ash.add_box(cx - 1.45, cx + 1.45, py - 1.45, py + 1.45, pz + 2.6, pz + 3.0, top=True)
            m_ash.add_frustum(cx, py, pz + 3.0, pz + 4.0, 0.65, 0.65, 0.25, 0.25)
            m_ash.add_sphere(cx, py, pz + 4.5, 0.58, rings=5, segs=8)

    meshes = [
        m_ash.to_raw("k1h_toledo_grand_stairs", "k1h_tol_ashlar"),
        m_gran.to_raw("k1h_toledo_grand_stairs.1", "k1h_tol_granite"),
    ]
    body = col.to_raw("bo_k1h_toledo_grand_stairs")
    print(f"  Built k1h_toledo_grand_stairs (2 submeshes, 20.4x51xH21.7m, {len(m_ash.tris)+len(m_gran.tris)} tris)")
    return meshes, body


def build_toledo_iron_green_cross():
    """
    Monumental 14.5m Wrought-Iron & Emerald-Green Knotted Inquisition Cross for North Gate parapet
    (replaces Warhammer `statue_sigmar2` at (250.6, 176.7, 138.0) in both town_6_center & town_6_walls).
    """
    m_ash = ArchMesh(tile_m=2.5)
    m_irn = ArchMesh(tile_m=1.5)  # band 0 forged black iron, band 1 emerald green enamel
    col   = ManifoldBodyBuilder()

    # Stepped Herrerian granite pedestal base (Z: -2.0 .. +2.6m)
    m_ash.add_box(-2.4, 2.4, -2.4, 2.4, -2.0, 0.8, top=True)
    m_ash.add_frustum(0.0, 0.0, 0.8, 2.4, 2.1, 2.1, 1.5, 1.5, top=True)
    m_ash.add_box(-1.7, 1.7, -1.7, 1.7, 2.4, 2.8, top=True)
    col.add_box(-2.2, 2.2, -2.2, 2.2, -2.0, 14.5)

    # Forged black iron frame of the 11.7m cross (Z: 2.8 .. 14.5m, arm span 7.4m at Z=10.2..11.4m)
    m_irn.add_box(-0.62, 0.62, -0.52, 0.52, 2.8, 14.5, band=0)
    m_irn.add_box(-3.70, 3.70, -0.52, 0.52, 10.1, 11.35, band=0)

    # Proud Emerald-Green Knotted Inquisition Cross faces (front +Y and back -Y)
    m_irn.add_box(-0.44, 0.44, -0.64, 0.64, 3.2, 14.2, band=1)
    m_irn.add_box(-3.45, 3.45, -0.64, 0.64, 10.28, 11.18, band=1)

    # Authentic beveled knotted tree-branch stubs along vertical shaft & crossbar
    knots = [
        (-0.80, 5.2), (0.80, 6.4), (-0.80, 8.0), (0.80, 9.0), (-0.76, 12.6), (0.76, 13.3),
        (-2.5, 11.50), (-1.7, 9.92), (1.8, 11.50), (2.6, 9.92),
    ]
    for kx, kz in knots:
        m_irn.add_frustum(kx, 0.0, kz - 0.24, kz + 0.24, 0.24, 0.44, 0.16, 0.36, band=0, top=True)
        m_irn.add_frustum(kx, 0.0, kz - 0.15, kz + 0.15, 0.15, 0.56, 0.11, 0.50, band=1, top=True)

    # Smooth angled forged-iron diagonal buttress struts anchoring cross shaft to pedestal + trefoil finials
    for sx in (-1, 1):
        # Angled diagonal strut prism from (sx*1.50, Z=2.8) to (sx*0.58, Z=5.8)
        x_lo, z_lo = sx * 1.50, 2.8
        x_hi, z_hi = sx * 0.58, 5.8
        th_x, th_y = 0.20, 0.22
        v0, v1 = 0.02, 0.23
        uvq = ((0.04, v1), (0.96, v1), (0.96, v0), (0.04, v0))
        b0 = (x_lo - th_x, -th_y, z_lo); b1 = (x_lo + th_x, -th_y, z_lo)
        b2 = (x_lo + th_x,  th_y, z_lo); b3 = (x_lo - th_x,  th_y, z_lo)
        t0 = (x_hi - th_x, -th_y, z_hi); t1 = (x_hi + th_x, -th_y, z_hi)
        t2 = (x_hi + th_x,  th_y, z_hi); t3 = (x_hi - th_x,  th_y, z_hi)
        m_irn.add_quad_uv(b0, b1, t1, t0, *uvq)
        m_irn.add_quad_uv(b1, b2, t2, t1, *uvq)
        m_irn.add_quad_uv(b2, b3, t3, t2, *uvq)
        m_irn.add_quad_uv(b3, b0, t0, t3, *uvq)
        # Arm end finials
        m_irn.add_sphere(sx * 3.85, 0.0, 10.72, 0.42, rings=5, segs=8, band=0)
    m_irn.add_sphere(0.0, 0.0, 14.65, 0.45, rings=5, segs=8, band=0)

    meshes = [
        m_ash.to_raw("k1h_toledo_iron_green_cross", "k1h_tol_ashlar"),
        m_irn.to_raw("k1h_toledo_iron_green_cross.1", "k1h_tol_ironwood"),
    ]
    body = col.to_raw("bo_k1h_toledo_iron_green_cross")
    print(f"  Built k1h_toledo_iron_green_cross (2 submeshes, H=14.5m, {len(m_ash.tris)+len(m_irn.tris)} tris)")
    return meshes, body


def main():
    print("=== [1/4] Stripping Sigmar warhammers from k1h_altdorf_gate ===")
    clean_altdorf_gate_sigmar_hammers()

    print("=== [2/4] Building custom K1 Toledo landmark DDS textures ===")
    build_inquisition_full_arms_dds()
    build_4band_dds(
        TEX_DIR / "k1h_pyre_char.dds",
        [band_scorched_ash, band_charred_oak, band_glowing_embers, band_forged_iron],
    )
    build_4band_dds(
        TEX_DIR / "k1h_iron_green_cross.dds",
        [band_forged_iron, band_emerald_enamel, band_spanish_oak, band_leaded_glass],
    )
    build_4band_dds(
        TEX_DIR / "k1h_tribunal_candle.dds",
        [band_white_candle, band_parchment_ledger, band_glowing_embers, band_forged_iron],
    )
    build_statue_granite_dds()
    port_and_recolor_cathedral_windows()

    print("=== [3/4] Packing k1_toledo_landmarks_mat.brf ===")
    tex_recs = [
        make_tex_raw("k1h_inquisition_full_arms.dds"),
        make_tex_raw("k1h_pyre_char.dds"),
        make_tex_raw("k1h_iron_green_cross.dds"),
        make_tex_raw("k1h_tribunal_candle.dds"),
        make_tex_raw("k1h_pyre_heretic.dds"),
        make_tex_raw("k1h_tol_statue_granite.dds"),
        make_tex_raw("k1h_cath_win_high.dds"),
        make_tex_raw("k1h_cath_win_low.dds"),
        make_tex_raw("k1h_cath_win_large.dds"),
        make_tex_raw("k1h_cath_win_rose.dds"),
    ]
    # All materials use Linux-verified standart_shader_nobump_nospec (flags=0x0)
    # Reuse already-registered k1h_new_brick_2, k1h_wall3, k1h_roof_plates, k1h_planks DDS textures
    mat_recs = [
        make_mat_raw("k1h_tol_granite", 0, "standart_shader_nobump_nospec", "k1h_new_brick_2", spec_coef=4.0, sr=0.25, sg=0.25, sb=0.25),
        make_mat_raw("k1h_tol_ashlar", 0, "standart_shader_nobump_nospec", "k1h_wall3", spec_coef=4.0, sr=0.22, sg=0.22, sb=0.22),
        make_mat_raw("k1h_tol_slate", 0, "standart_shader_nobump_nospec", "k1h_roof_plates", spec_coef=8.0, sr=0.35, sg=0.36, sb=0.38),
        make_mat_raw("k1h_tol_timber", 0, "standart_shader_nobump_nospec", "k1h_planks", spec_coef=4.0, sr=0.18, sg=0.18, sb=0.18),
        make_mat_raw("k1h_tol_ironwood", 0, "standart_shader_nobump_nospec", "k1h_iron_green_cross", spec_coef=16.0, sr=0.55, sg=0.55, sb=0.55),
        make_mat_raw("k1h_tol_inq_arms", 0, "standart_shader_nobump_nospec", "k1h_inquisition_full_arms", spec_coef=2.0, sr=0.15, sg=0.15, sb=0.15),
        make_mat_raw("k1h_tol_pyre", 0, "standart_shader_nobump_nospec", "k1h_pyre_char", spec_coef=6.0, sr=0.35, sg=0.30, sb=0.25),
        make_mat_raw("k1h_tol_candle", 0, "standart_shader_nobump_nospec", "k1h_tribunal_candle", spec_coef=10.0, sr=0.45, sg=0.43, sb=0.38),
        make_mat_raw("k1h_tol_heretic", 0, "standart_shader_nobump_nospec", "k1h_pyre_heretic", spec_coef=4.0, sr=0.22, sg=0.20, sb=0.18),
        make_mat_raw("k1h_tol_statue", 0, "standart_shader_nobump_nospec", "k1h_tol_statue_granite", spec_coef=6.0, sr=0.28, sg=0.28, sb=0.28),
        make_mat_raw("k1h_tol_win_high", 0, "standart_shader_nobump_nospec", "k1h_cath_win_high", spec_coef=12.0, sr=0.45, sg=0.45, sb=0.45),
        make_mat_raw("k1h_tol_win_low", 0, "standart_shader_nobump_nospec", "k1h_cath_win_low", spec_coef=12.0, sr=0.45, sg=0.45, sb=0.45),
        make_mat_raw("k1h_tol_win_large", 0, "standart_shader_nobump_nospec", "k1h_cath_win_large", spec_coef=12.0, sr=0.45, sg=0.45, sb=0.45),
        make_mat_raw("k1h_tol_win_rose", 0, "standart_shader_nobump_nospec", "k1h_cath_win_rose", spec_coef=12.0, sr=0.45, sg=0.45, sb=0.45),
    ]
    write_full_brf(RES_DIR / "k1_toledo_landmarks_mat.brf", [("texture", tex_recs), ("material", mat_recs)])
    print(f"  Wrote Resource/k1_toledo_landmarks_mat.brf ({len(tex_recs)} tex, {len(mat_recs)} mat)")

    print("=== [4/4] Building & packing k1_toledo_landmarks_geo.brf ===")
    all_meshes = []
    all_bodies = []
    for builder in (
        build_toledo_alcazar,
        port_toledo_cathedral,
        build_toledo_tribunal,
        build_toledo_tribunal_stands,
        build_toledo_quemadero_base,
        port_toledo_prophet_statue,
        port_bucharest_pyre_heretic,
        build_toledo_grand_stairs,
        build_toledo_iron_green_cross,
    ):
        ms, bd = builder()
        all_meshes.extend(ms)
        all_bodies.append(bd)

    write_full_brf(RES_DIR / "k1_toledo_landmarks_geo.brf", [("mesh", all_meshes), ("body", all_bodies)])
    print(f"  Wrote Resource/k1_toledo_landmarks_geo.brf ({len(all_meshes)} meshes, {len(all_bodies)} collision bodies)")
    print("=== Toledo Landmarks Asset Build Complete! ===")


if __name__ == "__main__":
    main()
