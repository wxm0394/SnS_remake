#!/usr/bin/env python3
"""
Deploy K2 Curaw (town_11) Siberian Gulag + Slavic Horror + Eastern European Occult overhaul.
- Source center: SceneObj/scn_lab_tld_isengard_center.sco (Mega-Chimney v2.3 + 24 taut chains + 11 backdrop pylons + empty plaza)
- Strips all spr_barrier_cube (7 instances) & summit leftovers; fixes EP 6 Z-height
- Rewires lower healer iron door -> Tavern (v2=4), lower rusty cage tunnel -> Prison (v2=7), chimney plinth -> Castle (v2=2)
- Replaces town_11_castle with Dark Occult Stone Hall (interior_castle_i + Slavic occult props)
- Replaces town_11_tavern with Eastern European Underground Tavern (oim_interior_tavern_b)
- Syncs module_scenes.py terrain/interior specs & scene_build_manifest.py
"""
import math
import pathlib
import re
import shutil
import struct
import sys
from collections import Counter

LAB_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB_DIR / "tools"))
from inject_wsc_stronghold_props import parse_sco, write_sco

ISEN_TERRAIN = "0x0000000220000500000d234800002ba680005bd500005b5d"
UNIT_SCALE = struct.pack("<fff", 1.0, 1.0, 1.0)


def load_prop_maps():
    id_py = LAB_DIR / "module_system" / "ID_scene_props.py"
    name_to_id = {}
    id_to_name = {}
    for m in re.finditer(r"^(spr_[A-Za-z0-9_]+)\s*=\s*(\d+)", id_py.read_text(encoding="utf-8", errors="ignore"), re.M):
        nm, pid = m.group(1), int(m.group(2))
        name_to_id[nm] = pid
        id_to_name[pid] = nm
    return name_to_id, id_to_name


def get_pos(o):
    return struct.unpack_from("<fff", o[2], 40)


def set_pos(o, x, y, z):
    ba = bytearray(o[2])
    struct.pack_into("<fff", ba, 40, x, y, z)
    o[2] = bytes(ba)


def make_prop(pid, x, y, z, yaw_deg=0.0, sx=1.0, sy=1.0, sz=1.0, sname=""):
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    mat52 = struct.pack("<i12f", 0, c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0, x, y, z)
    return [0, pid, mat52, sname, 0, 0, struct.pack("<fff", sx, sy, sz)]


def patch_showcase_barrier_flag():
    py_path = LAB_DIR / "module_system" / "tld_isengard_showcase_scenes.py"
    if not py_path.exists():
        return
    txt = py_path.read_text(encoding="utf-8")
    if '"barrier_cube", 0,' in txt:
        py_path.write_text(txt.replace('"barrier_cube", 0,', '"barrier_cube", sokf_invisible,'), encoding="utf-8")
        print("  [FIX] Patched barrier_cube -> sokf_invisible in tld_isengard_showcase_scenes.py")


def sync_module_scenes():
    ms_path = LAB_DIR / "module_system" / "module_scenes.py"
    txt = ms_path.read_text(encoding="utf-8")
    changed = 0

    replacements = [
        (
            r'\(\s*"town_11_center"[^\n]*\n[^\n]*\),',
            f'("town_11_center",sf_generate,"none", "none", (0,0),(100,100),-100,"{ISEN_TERRAIN}",\n    [],[],"outer_terrain_snow"),',
        ),
        (
            r'\(\s*"town_11_castle"[^\n]*\n[^\n]*\),',
            '("town_11_castle",sf_indoors,"interior_castle_i", "bo_interior_castle_i", (-100,-100),(100,100),-100,"0",\n    ["exit"],["town_11_seneschal"]),',
        ),
        (
            r'\(\s*"town_11_tavern"[^\n]*\n[^\n]*\),',
            '("town_11_tavern",sf_indoors,"oim_interior_tavern_b", "bo_oim_interior_tavern_b", (-100,-100),(100,100),-100,"0",\n    ["exit"],[]),',
        ),
        (
            r'\(\s*"town_11_walls"[^\n]*\n[^\n]*\),',
            f'("town_11_walls",sf_generate,"none", "none", (0,0),(100,100),-100,"{ISEN_TERRAIN}",\n    [],[],"outer_terrain_snow"),',
        ),
    ]
    for pat, rep in replacements:
        new_txt, n = re.subn(pat, rep, txt, count=1)
        if n and new_txt != txt:
            txt = new_txt
            changed += 1
    if changed:
        ms_path.write_text(txt, encoding="utf-8")
        print(f"  [SCENES] Updated {changed} town_11 entries in module_scenes.py")
    else:
        print("  [SCENES] module_scenes.py town_11 entries already synced")


def sync_manifest():
    mf_path = LAB_DIR / "tools" / "scene_build_manifest.py"
    if not mf_path.exists():
        return
    txt = mf_path.read_text(encoding="utf-8")
    if "inject_k2_curaw_gulag.py" in txt:
        print("  [MANIFEST] inject_k2_curaw_gulag.py already wired in scene_build_manifest.py")
        return
    old_block = (
        '    {"script": "tools/inject_town_11_castle.py", "required_donor": "1812 Russian Campaign v.1.0/SceneObj"},\n'
        '    {"script": "tools/inject_town_11_subscenes.py", "required_donor": "1812 Russian Campaign v.1.0/SceneObj"},'
    )
    new_block = '    {"script": "tools/inject_k2_curaw_gulag.py", "required_donor": None},'
    if old_block in txt:
        mf_path.write_text(txt.replace(old_block, new_block), encoding="utf-8")
        print("  [MANIFEST] Replaced town_11 1812 injectors with inject_k2_curaw_gulag.py")


def build_curaw_center(name_to_id, id_to_name):
    src = LAB_DIR / "SceneObj" / "scn_lab_tld_isengard_center.sco"
    dst = LAB_DIR / "SceneObj" / "scn_town_11_center.sco"
    if not src.exists():
        raise FileNotFoundError(f"Missing showcase source SCO: {src}")

    magic, ver, _, objs, tail = parse_sco(src)
    barrier_id = name_to_id.get("spr_barrier_cube")

    # 1) Also strip barrier_cube from showcase SCO so Cat 9 stays clean
    if barrier_id is not None:
        clean_show = [o for o in objs if not (o[0] == 0 and (o[1] == barrier_id or (o[3] and o[3].lower() == "spr_barrier_cube")))]
        if len(clean_show) != len(objs):
            write_sco(src, magic, ver, clean_show, tail)
            print(f"  [CLEAN] Stripped {len(objs) - len(clean_show)} spr_barrier_cube from {src.name}")
            objs = clean_show

    # Helper to safely pick target prop ID
    def pid(name):
        return name_to_id.get(name)

    counters = Counter()
    swapped = Counter()
    out_objs = []

    for o in objs:
        ot = o[0]
        # Clean floating summit passage & wire Curaw town passages
        if ot == 5:
            x, y, z = get_pos(o)
            if z > 150.0:
                swapped["removed_summit_passage"] += 1
                continue
            o = list(o)
            if math.hypot(x - 565.5, y - 381.8) < 12.0:
                o[5] = 4  # Town Tavern (lower healer iron door)
                swapped["passage_lower_tavern_v2=4"] += 1
            elif math.hypot(x - 520.0, y - 456.7) < 12.0:
                o[5] = 7  # Town Prison (lower rusty cage tunnel)
                swapped["passage_lower_prison_v2=7"] += 1
            elif math.hypot(x - 658.9, y - 242.7) < 15.0:
                o[5] = 2  # Town Castle (Mega-Chimney base doorway)
                swapped["passage_chimney_castle_v2=2"] += 1
            out_objs.append(o)
            continue

        # Fix floating summit EP 6 -> ground level near road
        if ot == 1:
            x, y, z = get_pos(o)
            if o[4] == 6 and z > 150.0:
                o = list(o)
                set_pos(o, 628.0, 395.0, 72.5)
                swapped["fixed_floating_EP6"] += 1
            out_objs.append(o)
            continue

        if ot != 0:
            out_objs.append(o)
            continue

        nm = (o[3] if o[3] else id_to_name.get(o[1], ""))
        o = list(o)
        idx = counters[nm]
        counters[nm] += 1

        new_nm = None
        reset_scale = False

        # Banners -> Vaegir / Slavic iron regime banners
        if nm in ("spr_banner_stand_auto", "spr_banner_stand_a", "spr_banner_stand_b",
                  "spr_banner_f14", "spr_banner_f19", "spr_banner_f20"):
            new_nm = "spr_ctf_flag_kingdom_2"
            reset_scale = True

        # Gulag barbed wire & timber stakes
        elif nm == "spr_orc_stakes":
            new_nm = "spr_barbed_wire_6"
            reset_scale = True
        elif nm == "spr_orc_stake":
            new_nm = "spr_barbed_wire" if (idx % 5 < 3) else "spr_ado_wood_palisade_stake"
            reset_scale = True
        elif nm == "spr_orc_palisade_3":
            new_nm = "spr_ado_wood_palisade_long_decay"
            reset_scale = True

        # Gulag watchtowers
        elif nm in ("spr_orc_tower_1", "spr_orc_tower_4"):
            new_nm = "spr_kizlev_watchtower"
            reset_scale = True

        # Orc filth -> Siberian firewood, unburied Slavic coffins, graves & sandbags
        elif nm == "spr_orc_filth_pile":
            cycle = [
                "spr_snowy_wood_heap",
                "spr_ado_wood_coffin_closed",
                "spr_snowy_wood_heap",
                "spr_stone_grave_1",
                "spr_sandbags2",
                "spr_ado_wood_coffin_with_lid_off",
                "spr_cwr_cross",
                "spr_prop_crates_tall",
                "spr_grave_a",
                "spr_snowy_wood_heap",
            ]
            new_nm = cycle[idx % len(cycle)]
            reset_scale = True

        # Orc tanning racks -> Slavic execution / occult punishment props
        elif nm == "spr_orc_tanning_rack":
            cycle = ["spr_ado_wood_pillory", "spr_prop_pr2_gallows", "spr_ado_wood_pillory", "spr_k1i_penance_cross"]
            new_nm = cycle[idx % len(cycle)]
            reset_scale = True

        # Carts -> Gulag prisoner wagons
        elif nm == "spr_Gutek_cart":
            new_nm = "spr_prisoner_wagon"
            reset_scale = True
        elif nm == "spr_wagon_c" and idx % 3 == 0:
            new_nm = "spr_prison_cart"
            reset_scale = True

        # Warg pits -> Siberian coal hoppers & dark occult altars
        elif nm == "spr_orc_warg_pit":
            cycle = ["spr_coal_hopper", "spr_de_altar", "spr_coal_hopper", "spr_prop_rusty_pipe_1", "spr_coal_hopper", "spr_de_altar"]
            new_nm = cycle[idx % len(cycle)]
            reset_scale = True

        # Small orc shelters -> dark Russian/Slavic huts & granaries
        elif nm == "spr_orc_shelter_1":
            new_nm = "spr_rus_hut" if (idx % 3 != 2) else "spr_rus_ambar"
            reset_scale = True

        # Orc camp props -> iron braziers & occult blood bowls
        elif nm == "spr_khazad_orcish_temporary_camp_burduk_1":
            new_nm = "spr_orc_iron_brazier"
            reset_scale = True
        elif nm == "spr_khazad_orcish_temporary_camp_spit_2":
            new_nm = "spr_de_bloodbowl"
            reset_scale = True

        if new_nm and pid(new_nm) is not None:
            o[1] = pid(new_nm)
            o[3] = new_nm
            if reset_scale:
                o[6] = UNIT_SCALE
            swapped[f"{nm}->{new_nm}"] += 1

        out_objs.append(o)

    # Subtle occult/gulag lighting accents right at the lower tavern iron doorway (central plaza stays empty!)
    accents = [
        ("spr_nsc_bgc_caribbean_mine_lantern_light_flicker", 563.4, 380.2, 40.3, 0.0, 1.0),
        ("spr_nsc_bgc_caribbean_mine_lantern_light_flicker", 563.0, 383.2, 40.3, 180.0, 1.0),
        ("spr_k1i_penance_cross", 559.5, 377.8, 38.2, 35.0, 0.9),
        ("spr_blood_pool_01", 562.2, 381.4, 38.1, 15.0, 1.0),
    ]
    added = 0
    for anm, ax, ay, az, ayaw, asc in accents:
        ap = pid(anm)
        if ap is not None:
            out_objs.append(make_prop(ap, ax, ay, az, ayaw, asc, asc, asc, anm))
            added += 1

    snow_tail = repaint_sco_ground_to_snow(tail)
    write_sco(dst, magic, ver, out_objs, snow_tail)
    print(f"  [CENTER] Wrote {dst.name}: {len(out_objs)} objs (+{added} tavern-door occult accents)")
    for k, v in swapped.most_common():
        print(f"    - {k}: {v}")


def build_curaw_castle(name_to_id, id_to_name):
    src = LAB_DIR / "SceneObj" / "scn_town_9_castle.sco"
    dst = LAB_DIR / "SceneObj" / "scn_town_11_castle.sco"
    if not src.exists():
        print(f"  [WARN] {src.name} not found; skipping town_11_castle")
        return

    magic, ver, _, objs, tail = parse_sco(src)
    ep_pos = {}
    for o in objs:
        if o[0] == 1:
            ep_pos[o[4]] = get_pos(o)

    def pid(name):
        return name_to_id.get(name)

    out_objs = []
    swaps = 0
    for o in objs:
        if o[0] == 0:
            nm = (o[3] if o[3] else id_to_name.get(o[1], ""))
            o = list(o)
            if "banner" in nm or "flag" in nm:
                if pid("spr_ctf_flag_kingdom_2") is not None:
                    o[1] = pid("spr_ctf_flag_kingdom_2")
                    o[3] = "spr_ctf_flag_kingdom_2"
                    swaps += 1
            elif "throne" in nm or "chair_castle" in nm:
                if pid("spr_oim_interier_predmet_rus_throne") is not None:
                    o[1] = pid("spr_oim_interier_predmet_rus_throne")
                    o[3] = "spr_oim_interier_predmet_rus_throne"
                    o[6] = UNIT_SCALE
                    swaps += 1
            elif "brazier" in nm or "fireplace" in nm:
                if pid("spr_orc_iron_brazier") is not None:
                    o[1] = pid("spr_orc_iron_brazier")
                    o[3] = "spr_orc_iron_brazier"
                    swaps += 1
        out_objs.append(o)

    # Anchor occult stone-hall ritual props relative to actual hall EPs (EP 16 = throne, EP 0 = entrance)
    tx, ty, tz = ep_pos.get(16, (0.0, 0.0, 0.0))
    ex, ey, ez = ep_pos.get(0, (tx, ty - 8.0, tz))
    dx, dy = ex - tx, ey - ty
    dist = max(math.hypot(dx, dy), 1.0)
    fx, fy = dx / dist, dy / dist          # forward from throne toward entrance
    rx, ry = -fy, fx                       # right vector
    yaw_fwd = math.degrees(math.atan2(fy, fx))

    occult_props = [
        ("spr_oim_interier_predmet_rus_throne", tx - fx * 0.6, ty - fy * 0.6, tz, yaw_fwd, 1.0),
        ("spr_de_altar", tx + fx * 2.4, ty + fy * 2.4, tz, yaw_fwd, 0.85),
        ("spr_de_bloodbowl", tx + fx * 2.4 + rx * 1.4, ty + fy * 2.4 + ry * 1.4, tz, yaw_fwd, 0.9),
        ("spr_de_bloodbowl", tx + fx * 2.4 - rx * 1.4, ty + fy * 2.4 - ry * 1.4, tz, yaw_fwd, 0.9),
        ("spr_orc_iron_brazier", tx + fx * 1.2 + rx * 2.6, ty + fy * 1.2 + ry * 2.6, tz, 0.0, 1.0),
        ("spr_orc_iron_brazier", tx + fx * 1.2 - rx * 2.6, ty + fy * 1.2 - ry * 2.6, tz, 0.0, 1.0),
        ("spr_ado_wood_coffin_closed", tx + fx * 4.2 + rx * 3.0, ty + fy * 4.2 + ry * 3.0, tz, yaw_fwd + 90.0, 1.0),
        ("spr_prop_cage_rusty", tx + fx * 4.2 - rx * 3.0, ty + fy * 4.2 - ry * 3.0, tz, yaw_fwd, 1.0),
        ("spr_skeleton_a", tx + fx * 3.6 - rx * 2.8, ty + fy * 3.6 - ry * 2.8, tz, yaw_fwd + 30.0, 1.0),
        ("spr_blood_pool_01", tx + fx * 3.0, ty + fy * 3.0, tz + 0.02, 0.0, 1.1),
        ("spr_nsc_bgc_caribbean_mine_lantern_light_flicker", tx + fx * 0.5 + rx * 2.0, ty + fy * 0.5 + ry * 2.0, tz + 2.4, 0.0, 1.0),
        ("spr_nsc_bgc_caribbean_mine_lantern_light_flicker", tx + fx * 0.5 - rx * 2.0, ty + fy * 0.5 - ry * 2.0, tz + 2.4, 0.0, 1.0),
    ]
    added = 0
    for nm, x, y, z, yaw, sc in occult_props:
        p = pid(nm)
        if p is not None:
            out_objs.append(make_prop(p, x, y, z, yaw, sc, sc, sc, nm))
            added += 1

    write_sco(dst, magic, ver, out_objs, tail)
    print(f"  [CASTLE] Wrote {dst.name} (interior_castle_i Dark Occult Stone Hall: swapped={swaps}, +{added} occult props)")


def build_curaw_tavern():
    src = LAB_DIR / "SceneObj" / "scn_town_8_tavern.sco"
    dst = LAB_DIR / "SceneObj" / "scn_town_11_tavern.sco"
    if not src.exists():
        print(f"  [WARN] {src.name} not found; skipping town_11_tavern")
        return
    shutil.copy2(src, dst)
    print(f"  [TAVERN] Copied {src.name} -> {dst.name} (oim_interior_tavern_b Eastern European Tavern)")




def repaint_sco_ground_to_snow(tail: bytes) -> bytes:
    """Sequentially parse Warband Ground_paint RLE layers, move pebbles -> snow (lno=4), and clear mud/earth overlays."""
    import os
    if os.environ.get("CURAW_SKIP_REPAINT") == "1":
        return tail
    if len(tail) < 24:
        return tail
    aim_size = struct.unpack_from("<i", tail, 0)[0]
    gp_off = 4 + aim_size
    if gp_off + 20 > len(tail):
        return tail
    gp = tail[gp_off:]
    g_magic, g_size, n_layers, sx, sy = struct.unpack_from("<5i", gp, 0)
    if g_magic != -11873882:
        raise RuntimeError(f"repaint_sco_ground_to_snow failed: unexpected ground_paint magic {g_magic}")

    ncells = sx * sy
    off = 20
    parsed_layers = []
    by_lno = {}
    for _ in range(n_layers):
        hdr_start = off
        lno, nlen = struct.unpack_from("<ii", gp, off)
        off += 8 + nlen
        hdr_bytes = gp[hdr_start:off]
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
        parsed_layers.append([lno, hdr_bytes, gp[p_start:off]])
        by_lno[lno] = len(parsed_layers) - 1

    if off != len(gp):
        raise RuntimeError(f"repaint_sco_ground_to_snow failed: RLE parse ended at {off} != {len(gp)}")
    for req_lno in (4, 8):
        if req_lno not in by_lno:
            raise RuntimeError(f"repaint_sco_ground_to_snow failed: missing required layer lno={req_lno}")

    empty_payload = struct.pack("<I", 0)
    snow_payload = None
    for src_lno in (8, 5, 4):
        if src_lno in by_lno and len(parsed_layers[by_lno[src_lno]][2]) > 4:
            snow_payload = parsed_layers[by_lno[src_lno]][2]
            break
    if snow_payload is None:
        raise RuntimeError("repaint_sco_ground_to_snow failed: no source snow/pebbles/earth payload > 4 bytes")

    parsed_layers[by_lno[4]][2] = snow_payload
    for clear_lno in (1, 2, 3, 5, 6, 8):
        if clear_lno in by_lno:
            parsed_layers[by_lno[clear_lno]][2] = empty_payload

    parts = [gp[:20]]
    for _lno, hdr_bytes, payload in parsed_layers:
        parts.append(hdr_bytes)
        parts.append(payload)
    new_gp = bytearray(b"".join(parts))
    struct.pack_into("<i", new_gp, 4, len(new_gp) - 8)
    return tail[:gp_off] + bytes(new_gp)


def snap_eps_and_fix_aimesh_normals(siege_eps, tail: bytes):
    """Fix inverted AI-Mesh face normals and snap every EP Z to exact AI-Mesh face_z + 0.15m."""
    from _tulga_siege_aimesh import (
        parse_tail_aimesh,
        pack_tail_aimesh,
        ensure_ccw_up,
        face_normal_z,
        point_in_poly_2d,
        face_z_at_xy,
    )
    verts, _edges, faces, gp_rest = parse_tail_aimesh(tail)
    flipped = 0
    fixed_faces = []
    for fvs, fu, fe in faces:
        if face_normal_z(verts, fvs) <= 0.0:
            fvs = ensure_ccw_up(verts, fvs)
            flipped += 1
        fixed_faces.append((fvs, fu, fe))
    import os
    if flipped and os.environ.get("CURAW_SKIP_AIMESH_FIX") != "1":
        tail = pack_tail_aimesh(verts, fixed_faces, gp_rest)[0]
        print(f"  [AIMESH] Flipped {flipped} inverted AI-Mesh face normal(s) in town_11_walls")

    snapped = []
    snap_cnt = 0
    for ep_no, x, y, z, yaw in siege_eps:
        hits = []
        for fvs, _fu, _fe in fixed_faces:
            poly = [verts[v] for v in fvs]
            if point_in_poly_2d(x, y, poly):
                zf = face_z_at_xy(verts, fvs, x, y)
                hits.append((abs(z - zf), zf))
        if hits:
            hits.sort()
            best_zf = hits[0][1]
            new_z = round(best_zf + 0.15, 2)
            if abs(new_z - z) > 0.20:
                snap_cnt += 1
            snapped.append((ep_no, x, y, new_z, yaw))
        else:
            snapped.append((ep_no, x, y, z, yaw))
    print(f"  [AIMESH] Snapped {snap_cnt}/{len(siege_eps)} siege EPs onto exact AI-Mesh surface (dz<=0.15m)")
    return snapped, tail


def make_ep(ep_no, x, y, z, yaw_deg=0.0):
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    mat52 = struct.pack("<i12f", 0, c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0, x, y, z)
    return [1, 0, mat52, "", ep_no, 0, UNIT_SCALE]


def build_curaw_siege(name_to_id, id_to_name):
    src = LAB_DIR / "SceneObj" / "scn_lab_tld_isengard_siege.sco"
    dst = LAB_DIR / "SceneObj" / "scn_town_11_walls.sco"
    if not src.exists():
        print(f"  [WARN] {src.name} not found; skipping town_11_walls")
        return

    magic, ver, _, objs, tail = parse_sco(src)
    def pid(name):
        return name_to_id.get(name)

    barrier_id = pid("spr_barrier_cube")
    orthanc_id = pid("spr_isen_orthanc_tower")
    chimney_id = pid("spr_k2_isengard_megachimney")
    throne_id = pid("spr_isen_isengard_throne")

    counters = Counter()
    swapped = Counter()
    out_objs = []

    for o in objs:
        ot = o[0]
        # Rebuild EPs cleanly for Warband + Custom Battle Siege (mt_quick_battle_siege)
        if ot == 1:
            continue
        if ot == 5:
            continue
        if ot != 0:
            out_objs.append(o)
            continue

        cur_nm = (o[3] if o[3] else id_to_name.get(o[1], ""))
        cur_low = cur_nm.lower()
        if cur_low == "spr_barrier_cube" or (barrier_id is not None and o[1] == barrier_id):
            swapped["stripped_barrier_cube"] += 1
            continue
        if cur_low == "spr_isen_isengard_throne" or (throne_id is not None and o[1] == throne_id):
            swapped["stripped_floating_throne"] += 1
            continue
        if "belfry" in cur_low:
            swapped["stripped_belfry_blocker"] += 1
            continue

        o = list(o)
        if chimney_id is not None and (cur_low in ("spr_isen_orthanc_tower", "spr_k2_isengard_megachimney") or (orthanc_id is not None and o[1] == orthanc_id)):
            o[1] = chimney_id
            o[3] = "spr_k2_isengard_megachimney"
            o[6] = UNIT_SCALE
            swapped["orthanc->megachimney"] += 1
            out_objs.append(o)
            continue

        nm = (o[3] if o[3] else id_to_name.get(o[1], ""))
        idx = counters[nm]
        counters[nm] += 1
        new_nm, reset_scale = None, False

        if nm in ("spr_banner_stand_auto", "spr_banner_stand_a", "spr_banner_stand_b",
                  "spr_banner_f14", "spr_banner_f19", "spr_banner_f20"):
            new_nm, reset_scale = "spr_ctf_flag_kingdom_2", True
        elif nm == "spr_orc_stakes":
            new_nm, reset_scale = "spr_barbed_wire_6", True
        elif nm == "spr_orc_stake":
            new_nm, reset_scale = ("spr_barbed_wire" if (idx % 5 < 3) else "spr_ado_wood_palisade_stake"), True
        elif nm == "spr_orc_palisade_3":
            new_nm = "spr_ado_wood_palisade_long_decay"
            reset_scale = True
        elif nm in ("spr_orc_tower_1", "spr_orc_tower_4"):
            new_nm, reset_scale = "spr_kizlev_watchtower", True
        elif nm == "spr_orc_filth_pile":
            cycle = ["spr_snowy_wood_heap", "spr_ado_wood_coffin_closed", "spr_stone_grave_1",
                     "spr_sandbags2", "spr_ado_wood_coffin_with_lid_off", "spr_cwr_cross", "spr_prop_crates_tall"]
            new_nm, reset_scale = cycle[idx % len(cycle)], True
        elif nm == "spr_orc_tanning_rack":
            cycle = ["spr_ado_wood_pillory", "spr_prop_pr2_gallows", "spr_k1i_penance_cross"]
            new_nm, reset_scale = cycle[idx % len(cycle)], True
        elif nm == "spr_Gutek_cart":
            new_nm, reset_scale = "spr_prisoner_wagon", True
        elif nm == "spr_wagon_c" and idx % 3 == 0:
            new_nm, reset_scale = "spr_prison_cart", True
        elif nm == "spr_orc_warg_pit":
            cycle = ["spr_coal_hopper", "spr_de_altar", "spr_prop_rusty_pipe_1"]
            new_nm, reset_scale = cycle[idx % len(cycle)], True
        elif nm == "spr_orc_shelter_1":
            new_nm, reset_scale = ("spr_rus_hut" if idx % 3 != 2 else "spr_rus_ambar"), True

        if new_nm and pid(new_nm) is not None:
            o[1] = pid(new_nm)
            o[3] = new_nm
            if reset_scale:
                o[6] = UNIT_SCALE
            swapped[f"{nm}->{new_nm}"] += 1
        out_objs.append(o)

    # Verified Curaw Siege EPs aligned to TLD scn_isengard_siege AI mesh (main breach X=555..575, west breach X=501..509)
    siege_eps = [
        # Defender player (EP 0) & Defender main breach line (EP 10..15) right on TLD's real breach chokepoints!
        (0,  564.0, 520.0, 79.4, 90.0),
        (10, 564.0, 520.0, 79.4, 90.0),   # pos10 hold point: top of main rubble ramp breach
        (11, 570.1, 545.5, 83.2, 90.0),   # TLD EP 42: forward breach crest
        (12, 555.5, 485.4, 70.2, 90.0),   # Inner breach reserve
        (13, 480.9, 513.5, 77.9, 90.0),   # TLD EP 41: west breach defender
        (14, 587.3, 474.9, 79.3, 90.0),   # TLD EP 59: east flank terrace
        (15, 578.9, 459.7, 73.9, 90.0),   # TLD EP 44: second-line support
        # Defender upper battlements / wall gunners & archers (EP 40..47) overlooking X=475..580
        (40, 540.0, 561.7, 90.5, 90.0),
        (41, 462.5, 527.5, 91.2, 90.0),
        (42, 521.4, 551.9, 90.5, 90.0),
        (43, 532.3, 562.0, 90.0, 90.0),
        (44, 505.0, 531.6, 89.8, 90.0),
        (45, 586.5, 568.7, 90.0, 90.0),
        (46, 608.2, 550.4, 86.6, 90.0),
        (47, 489.4, 518.2, 86.6, 90.0),
        # Attacker player (EP 16) & 15 spread attacker slots strictly in front of the TWO open AI-mesh breaches (X=473..576)
        (16, 542.0, 616.0, 70.8, 270.0),
        (17, 473.3, 617.1, 70.1, 270.0),
        (18, 481.0, 605.0, 71.0, 270.0),
        (19, 491.1, 596.5, 71.6, 270.0),
        (20, 498.0, 610.0, 71.0, 270.0),
        (21, 505.0, 622.0, 70.8, 270.0),
        (22, 514.0, 604.0, 71.2, 270.0),
        (23, 522.0, 618.0, 70.9, 270.0),
        (24, 530.0, 632.0, 70.6, 270.0),
        (25, 534.4, 601.0, 71.2, 270.0),
        (26, 542.0, 626.0, 70.7, 270.0),
        (27, 546.3, 638.0, 70.6, 270.0),
        (28, 554.0, 612.0, 70.9, 270.0),
        (29, 560.0, 622.0, 70.8, 270.0),
        (30, 568.0, 608.0, 70.6, 270.0),
        (31, 575.1, 614.6, 70.3, 270.0),
    ]
    siege_eps, tail = snap_eps_and_fix_aimesh_normals(siege_eps, tail)
    for ep_no, x, y, z, yaw in siege_eps:
        out_objs.append(make_ep(ep_no, x, y, z, yaw))

    snow_tail = repaint_sco_ground_to_snow(tail)
    write_sco(dst, magic, ver, out_objs, snow_tail)
    print(f"  [SIEGE] Wrote {dst.name}: {len(out_objs)} objs (31 remapped siege EPs, Mega-Chimney + Slavic Gulag)")
    for k, v in swapped.most_common(12):
        print(f"    - {k}: {v}")


def main():
    print("=== Deploying K2 Curaw (town_11): Siberian Gulag + Slavic Horror + Eastern European Occult ===")
    name_to_id, id_to_name = load_prop_maps()
    patch_showcase_barrier_flag()
    sync_module_scenes()
    sync_manifest()
    build_curaw_center(name_to_id, id_to_name)
    build_curaw_castle(name_to_id, id_to_name)
    build_curaw_tavern()
    build_curaw_siege(name_to_id, id_to_name)
    print("=== DONE! Run bash build.sh to compile module_scenes.py & validate ===")


if __name__ == "__main__":
    main()
