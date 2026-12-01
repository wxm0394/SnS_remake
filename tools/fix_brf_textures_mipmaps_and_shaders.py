#!/usr/bin/env python3
"""
Global Lab BRF + DDS Render-Bug Repair Tool:
  1. Ensures every gear/prop/character DDS texture with size >= 64 has valid power-of-two
     dimensions and a full mipmap chain (eliminating blocky/mosaic pixels in Warband OpenGL).
  2. Fixes module.ini load-order missing texture declarations across all pure
     (texture/material) BRFs so no material loads with an undeclared texture (pure white bug).
  3. Fixes broken material shaders, zero-exponent specular glare (spec_coef <= 1 with
     specRGB > 0.2), extreme blown-out specular RGB values (white felt hats/gloves),
     skin_shader misused on clothing/armor/camo, opaque simple_shader equipment,
     tangent-less bump shaders, and stray BLEND flags on opaque boots.
"""
import concurrent.futures
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

GAME_DIR = Path(str(Path(__file__).resolve().parent.parent.parent.parent))
LAB_DIR = GAME_DIR / "Modules" / "SnS_remake"
COMMON_RES = GAME_DIR / "CommonRes"

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, str(LAB_DIR / "tools"))
import blender_warband_sco as bws
from pack_acw_ports import build_brf, pack_tag, scan_brf_file

GEAR_MAT_BRFS = [
    "whitelinghand_nonhuman_mat",
    "srml_steampunk_mat",
    "wf_mat",
    "dazaibian_horror_mat",
    "victorian_clothing_mat",
    "bw_steampunk_gear_mat",
    "swadia_electro_mounts_mat",
    "dac_hoods_mat",
    "gothic_hunter_vampire_mat",
    "innsmouth_gear_mat",
]

SAFE_REWRITE_BRFS = set(GEAR_MAT_BRFS) | {"acw_ports_mat", "srml_strongholds_mat"}

NON_FACE_SKIN_MATS = {
    "inns_pc_zona_engineer_tech_camo",
    "gothic_hv_huntercoat_1",
    "pirate_sailor_clothes",
    "zombie_blueshirt",
    "zombie_shirt",
    "pirate_duel",
}

STRIP_BLEND_MATS = {
    "wf_cowboy_boots",
    "wf_cowboy_boots_dark",
    "wf_boot_nomad_a",
    "wf_1866_costumes4",
}

MAT_SKIP_SIMPLE_UPGRADE = re.compile(
    r"(particle|prt_|smoke|flare|bolt|laser|blast|flame|fire|sand|goggle|lens|"
    r"glass|hair|feather|flag|banner|tableau|invisible|ui_|cstb|background|"
    r"skybox|ying_bao|di_tu|sbdl|ore$)",
    re.I,
)

HAT_OR_CLOTH_RE = re.compile(
    r"(hat|cloth|coat|trench|uniform|waistcoat|shirt|robe|dress|cloak|cape|"
    r"trouser|pants|ashmaker|hose|tunic|jerkin|surcoat|tabard)",
    re.I,
)


def nearest_pot(n: int) -> int:
    if n <= 1:
        return 1
    up = 1 << (n - 1).bit_length()
    dn = up >> 1
    return up if (up - n) < (n - dn) else dn


def dds_header(path: Path):
    with open(path, "rb") as f:
        hdr = f.read(128)
    if len(hdr) < 128 or hdr[:4] != b"DDS ":
        return None
    h = struct.unpack_from("<I", hdr, 12)[0]
    w = struct.unpack_from("<I", hdr, 16)[0]
    mips = struct.unpack_from("<I", hdr, 28)[0]
    fcc = hdr[84:88]
    return w, h, mips, fcc


def brf_section_tags(path: Path):
    data = path.read_bytes()
    r = bws._R(data)
    secs = []
    while r.o < len(data):
        t = r.tag().strip().lower()
        if not t:
            break
        secs.append(t)
        if t == "rfver":
            r.skip(4)
        elif t == "texture":
            for _ in range(r.u32()):
                r.tag()
                r.skip(4)
        elif t == "shader":
            for _ in range(r.u32()):
                r.tag()
                r.skip(8)
                r.tag()
                for _ in range(r.u32()):
                    r.tag()
                r.skip(16 * r.u32())
        elif t == "material":
            for _ in range(r.u32()):
                r.tag()
                r.skip(4)
                for _ in range(6):
                    r.tag()
                r.skip(16)
        elif t == "mesh":
            for _ in range(r.u32()):
                r.tag()
                fl = r.u32()
                r.tag()
                bws._parse_mesh_body(r, fl, False)
        elif t == "body":
            for _ in range(r.u32()):
                r.tag()
                bws._skip_body_type(r)
        elif t == "end":
            pass
        else:
            break
    return secs


def build_tex_disk_index():
    by_base = {}
    for p in sorted((LAB_DIR / "Textures").glob("*")):
        if p.is_file() and p.suffix.lower() == ".dds":
            by_base[p.stem.lower()] = p
            by_base[p.name.lower()] = p
    return by_base


def repair_mipmaps(tex_disk_idx):
    need_fix = set()
    for bname in GEAR_MAT_BRFS:
        bp = LAB_DIR / "Resource" / f"{bname}.brf"
        if not bp.exists():
            continue
        d = scan_brf_file(str(bp), store_raw=False)
        for tn in d.get("texture", {}):
            p = tex_disk_idx.get(tn.lower()) or tex_disk_idx.get(tn.rsplit(".", 1)[0].lower())
            if p:
                need_fix.add(p)
        for md in d.get("material", {}).values():
            for k in ("da", "db", "bu", "en", "sp"):
                v = md.get(k, "")
                if v and v != "none":
                    p = tex_disk_idx.get(v.lower()) or tex_disk_idx.get(v.rsplit(".", 1)[0].lower())
                    if p:
                        need_fix.add(p)

    # Also ensure key Swadia/frontier DDS textures not referenced via _mat get caught
    for p in (LAB_DIR / "Textures").glob("*.dds"):
        if any(p.stem.lower().startswith(pre) for pre in ("metford", "melee_2", "fac_1_", "fac_6_", "cowboy_", "hazard_unit", "union_rifleman", "black_metal_plates", "boots_2", "colt_m1851", "lakki", "weapon_extras", "sayazn_cuff")):
            need_fix.add(p)

    jobs = []
    for p in sorted(need_fix):
        info = dds_header(p)
        if not info:
            continue
        w, h, mips, fcc = info
        if max(w, h) < 64:
            continue
        nw, nh = nearest_pot(w), nearest_pot(h)
        is_npot = (nw != w) or (nh != h)
        if mips <= 1 or is_npot:
            jobs.append((p, w, h, nw, nh, mips, fcc))

    print(f"[1/3] DDS textures needing mipmaps or PoT resize: {len(jobs)}")
    if not jobs:
        return

    def _run_one(job):
        p, w, h, nw, nh, _mips, fcc = job
        comp = "dxt5" if fcc in (b"DXT5", b"DXT3") else "dxt1"
        tmp = p.with_suffix(".tmp.dds")
        cmd = ["magick", str(p)]
        if (nw, nh) != (w, h):
            cmd += ["-resize", f"{nw}x{nh}!"]
        cmd += ["-define", f"dds:compression={comp}", "-define", "dds:mipmaps=12", str(tmp)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            if tmp.exists():
                tmp.unlink()
            return (p.name, False, r.stderr.strip())
        os.replace(tmp, p)
        return (p.name, True, f"{w}x{h}->{nw}x{nh} {comp}")

    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for name, success, msg in ex.map(_run_one, jobs):
            if success:
                ok += 1
            else:
                print(f"  FAILED {name}: {msg}")
    print(f"  Regenerated mipmaps on {ok}/{len(jobs)} DDS files")


def load_module_ini_resources():
    res_order = []
    common_names = []
    for line in (LAB_DIR / "module.ini").read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("load_resource"):
            common_names.append(s.split("=", 1)[1].strip())
        elif s.startswith("load_mod_resource") or s.startswith("load_module_resource"):
            res_order.append(s.split("=", 1)[1].strip())
    return common_names, res_order


def clamp_spec(spec4, minfo):
    coef, sr, sg, sb = spec4
    mname = minfo.get("_name", "")
    da = minfo.get("da", "")
    sh = minfo.get("shader", "")
    comb = f"{mname} {da}"

    has_spec_shader = ("specular" in sh or "iron" in sh or "envmap" in sh) and "nospec" not in sh
    if has_spec_shader and coef <= 1.0 and max(sr, sg, sb) > 0.2:
        coef = 16.0

    if "hat" in mname.lower() or "lou_hat" in da.lower() or "civilian_hat" in da.lower():
        max_rgb = 0.65
        coef = min(max(coef, 10.0), 16.0) if has_spec_shader else coef
    elif HAT_OR_CLOTH_RE.search(comb):
        max_rgb = 1.2
        coef = min(max(coef, 10.0), 18.0) if has_spec_shader else coef
    else:
        max_rgb = 2.2
        if has_spec_shader:
            coef = min(max(coef, 10.0), 28.0)

    peak = max(sr, sg, sb)
    if peak > max_rgb and peak > 0:
        scale = max_rgb / peak
        sr, sg, sb = sr * scale, sg * scale, sb * scale
    return (float(coef), float(sr), float(sg), float(sb))


def upgrade_material(mname, minfo, mesh_tan_state, is_gear_brf):
    sh = minfo["shader"]
    flags = minfo["flags"]
    da, db, bu, en, sp = minfo["da"], minfo["db"], minfo["bu"], minfo["en"], minfo["sp"]
    tail16 = minfo["tail16"] if minfo["tail16"] else minfo["raw"][-16:]
    spec4 = struct.unpack("<4f", tail16)
    changed = False

    # Check tangent requirement from meshes actually using this material
    has_tan = mesh_tan_state.get(mname, None)

    new_sh = sh
    new_flags = flags

    if mname in NON_FACE_SKIN_MATS or (sh == "skin_shader" and is_gear_brf and "body" not in mname and "face" not in mname and "head" not in mname):
        new_sh = "standart_shader_skin_nobump_nospec"

    if mname in STRIP_BLEND_MATS and (new_flags & 0x100):
        new_flags &= ~0x100

    # Fix simple_shader on opaque 3D equipment
    if is_gear_brf and new_sh == "simple_shader" and not (new_flags & 0x100):
        if not MAT_SKIP_SIMPLE_UPGRADE.search(f"{mname} {da}"):
            is_skin = any(k in mname for k in ("armour", "armor", "coat", "uniform", "gloves", "gauntlet", "boots"))
            if sp != "none" and bu != "none" and has_tan is True:
                new_sh = "specular_shader_skin_bump_high" if is_skin else "specular_shader_noskin_bump_high"
            elif sp != "none":
                new_sh = "specular_shader_skin" if is_skin else "specular_shader"
            else:
                new_sh = "standart_shader_skin_nobump_nospec" if is_skin else "standart_shader_nobump_nospec"

    # Clear non-existent urukhai_body_new_n normalmap ref & disable bump
    new_bu = bu
    if bu == "urukhai_body_new_n":
        new_bu = "none"

    # Guard bump shaders against missing tangents or cleared bump
    if (has_tan is False or new_bu == "none") and ("bump" in new_sh or "dot3" in new_sh) and "nobump" not in new_sh:
        if "skin" in new_sh:
            new_sh = "specular_shader_skin" if ("specular" in new_sh or sp != "none") else "standart_shader_skin_nobump_nospec"
        else:
            new_sh = "specular_shader" if ("specular" in new_sh or sp != "none") else "standart_shader_nobump_nospec"

    minfo["_name"] = mname
    minfo_tmp = dict(minfo, shader=new_sh)
    new_spec4 = clamp_spec(spec4, minfo_tmp) if is_gear_brf else spec4

    if new_bu != bu or new_sh != sh or new_flags != flags or any(abs(a - b) > 1e-4 for a, b in zip(new_spec4, spec4)):
        changed = True

    buf = bytearray()
    buf.extend(pack_tag(mname))
    buf.extend(struct.pack("<I", new_flags))
    buf.extend(pack_tag(new_sh))
    buf.extend(pack_tag(da))
    buf.extend(pack_tag(db))
    buf.extend(pack_tag(new_bu))
    buf.extend(pack_tag(en))
    buf.extend(pack_tag(sp))
    buf.extend(struct.pack("<4f", *new_spec4))
    return bytes(buf), changed


def repair_brfs(tex_disk_idx):
    common_names, res_order = load_module_ini_resources()

    # 1. Gather all CommonRes initial textures and all mod mesh tangent states
    seen_tex_noext = set()
    tex_registry = {}  # base_lower -> (tex_name, flags, raw)
    mesh_tan_state = {}  # mat_name -> bool (True only if ALL meshes referencing it have tangent=True)

    for cname in common_names:
        cp = COMMON_RES / f"{cname}.brf"
        if cp.exists():
            d = scan_brf_file(str(cp), store_raw=True)
            for tn, tval in d.get("texture", {}).items():
                seen_tex_noext.add(tn.rsplit(".", 1)[0].lower())
                tex_registry.setdefault(tn.rsplit(".", 1)[0].lower(), (tn, tval[1], tval[2]))
            for md in d.get("mesh", {}).values():
                mt = md["mat"]
                mesh_tan_state[mt] = mesh_tan_state.get(mt, True) and md["has_tangent"]

    for rname in res_order:
        bp = LAB_DIR / "Resource" / f"{rname}.brf"
        if not bp.exists():
            continue
        d = scan_brf_file(str(bp), store_raw=True)
        for tn, tval in d.get("texture", {}).items():
            tex_registry.setdefault(tn.rsplit(".", 1)[0].lower(), (tn, tval[1], tval[2]))
        for md in d.get("mesh", {}).values():
            mt = md["mat"]
            mesh_tan_state[mt] = mesh_tan_state.get(mt, True) and md["has_tangent"]

    # 2. Walk module.ini mod BRFs in exact load order, fixing load-order textures + gear materials
    injected_total = 0
    mat_fixed_total = 0
    brfs_modified = 0

    gear_set = set(GEAR_MAT_BRFS)

    for rname in res_order:
        bp = LAB_DIR / "Resource" / f"{rname}.brf"
        if not bp.exists():
            continue
        d = scan_brf_file(str(bp), store_raw=True)
        for tn in d.get("texture", {}):
            seen_tex_noext.add(tn.rsplit(".", 1)[0].lower())

        # Determine if this BRF is safe to rewrite cleanly (texture+material only)
        is_gear = rname in gear_set
        secs = brf_section_tags(bp) if rname in SAFE_REWRITE_BRFS or any(
            mn in NON_FACE_SKIN_MATS for mn in d.get("material", {})
        ) or any(
            v.rsplit(".", 1)[0].lower() not in seen_tex_noext
            for md in d.get("material", {}).values()
            for k in ("da", "db", "bu", "en", "sp")
            for v in (md.get(k, ""),)
            if v and v != "none"
        ) else []

        if not secs:
            continue
        if any(s not in ("rfver", "texture", "material", "mesh", "body", "end") for s in secs):
            print(f"  SKIP complex BRF {rname}: {secs}")
            continue

        tex_raws = [v[2] for v in d["texture"].values()]
        existing_in_brf = {tn.rsplit(".", 1)[0].lower() for tn in d["texture"]}
        local_added = 0
        for md in d["material"].values():
            for k in ("da", "db", "bu", "en", "sp"):
                v = md.get(k, "")
                if not v or v == "none":
                    continue
                base_l = v.rsplit(".", 1)[0].lower()
                if base_l not in seen_tex_noext and base_l not in existing_in_brf:
                    if base_l in tex_registry:
                        tn, _flg, raw_t = tex_registry[base_l]
                        tex_raws.append(raw_t)
                    elif base_l in tex_disk_idx:
                        p = tex_disk_idx[base_l]
                        tex_raws.append(pack_tag(p.name) + struct.pack("<I", 0))
                    else:
                        continue
                    seen_tex_noext.add(base_l)
                    existing_in_brf.add(base_l)
                    local_added += 1
                    injected_total += 1

        mat_raws = []
        local_mat_fixed = 0
        for mn, md in d["material"].items():
            if is_gear or mn in NON_FACE_SKIN_MATS:
                raw_m, chg = upgrade_material(mn, md, mesh_tan_state, is_gear_brf=is_gear)
                mat_raws.append(raw_m)
                if chg:
                    local_mat_fixed += 1
                    mat_fixed_total += 1
            else:
                mat_raws.append(md["raw"])

        if local_added > 0 or local_mat_fixed > 0:
            sections = [("texture", tex_raws), ("material", mat_raws)]
            if "mesh" in d and d["mesh"]:
                sections.append(("mesh", [v["raw"] for v in d["mesh"].values()]))
            if "body" in d and d["body"]:
                sections.append(("body", [v["raw"] for v in d["body"].values()]))
            build_brf(str(bp), sections)
            brfs_modified += 1
            print(f"  Fixed {rname:30s}: +tex={local_added:2d}, mat_fixed={local_mat_fixed:3d}")

    print(f"[2/3] BRF load-order & shader repair done: brfs={brfs_modified}, +tex={injected_total}, mat_fixed={mat_fixed_total}")


def audit():
    common_names, res_order = load_module_ini_resources()
    seen_tex = set()
    for cname in common_names:
        cp = COMMON_RES / f"{cname}.brf"
        if cp.exists():
            d = scan_brf_file(str(cp), store_raw=False)
            for tn in d.get("texture", {}):
                seen_tex.add(tn.rsplit(".", 1)[0].lower())

    missing_refs = 0
    bad_skin = []
    bad_zero_coef = []
    extreme_spec = []

    for rname in res_order:
        bp = LAB_DIR / "Resource" / f"{rname}.brf"
        if not bp.exists():
            continue
        d = scan_brf_file(str(bp), store_raw=True)
        for tn in d.get("texture", {}):
            seen_tex.add(tn.rsplit(".", 1)[0].lower())
        for mn, md in d.get("material", {}).items():
            for k in ("da", "db", "bu", "en", "sp"):
                v = md.get(k, "")
                if v and v != "none" and v.rsplit(".", 1)[0].lower() not in seen_tex:
                    missing_refs += 1
                    print(f"  STILL MISSING: {rname}::{mn}.{k}={v}")
            sh = md["shader"]
            tail = md["tail16"] or md["raw"][-16:]
            spec = struct.unpack("<4f", tail)
            if mn in NON_FACE_SKIN_MATS and sh == "skin_shader":
                bad_skin.append((rname, mn))
            if rname in GEAR_MAT_BRFS:
                if ("specular" in sh or "iron" in sh) and "nospec" not in sh and spec[0] <= 1.0 and max(spec[1:]) > 0.2:
                    bad_zero_coef.append((rname, mn, spec))
                if max(spec[1:]) > 2.3:
                    extreme_spec.append((rname, mn, spec))

    print(f"[3/3] Post-fix Audit:")
    print(f"  load_order_missing_tex = {missing_refs}")
    print(f"  non_face_skin_shader   = {len(bad_skin)} {bad_skin}")
    print(f"  bad_zero_coef_spec     = {len(bad_zero_coef)} {bad_zero_coef}")
    print(f"  extreme_spec (>2.3)    = {len(extreme_spec)} {extreme_spec}")


def main():
    import shutil
    inv_dst = LAB_DIR / "Textures" / "invisible.dds"
    inv_src = GAME_DIR / "Modules" / "The American Civil War Mod Revived" / "Textures" / "invisible.dds"
    if not inv_dst.exists() and inv_src.exists():
        shutil.copy2(inv_src, inv_dst)
    tex_disk_idx = build_tex_disk_index()
    repair_mipmaps(tex_disk_idx)
    repair_brfs(tex_disk_idx)
    audit()


if __name__ == "__main__":
    main()
