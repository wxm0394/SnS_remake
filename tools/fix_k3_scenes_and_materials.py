#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fix White/Missing Materials & Linux Case-Sensitive DDS Textures Across K3 Towns, K3 Castles & Mod BRFs:
1. Harvests the 12 missing `fysg_*` materials (+ textures & DDS) from `Brave New World` into
   `Resource/bnw_strongholds_mat.brf` + `Textures/` (sanitizing shaders against `core_shaders.brf`).
2. Creates exact-case relative symlinks inside `Textures/` for every case-mismatched `.dds`
   referenced by materials/textures across all 103 `load_mod_resource` BRFs in `module.ini`.
3. Verifies 0 late-loaded materials in `module.ini` load order, 0 invalid shaders, and 0 case mismatches.
"""

import os
import pathlib
import re
import shutil
import struct
import sys

MOD = pathlib.Path(__file__).resolve().parent.parent
GAME = MOD.parent.parent
BNW = MOD.parent / "Brave New World"
sys.path.insert(0, str(MOD / "tools"))
import pack_acw_ports as pap

MISSING_FYSG_MATS = {
    "fysg_changjin_deng03",
    "fysg_changjin_mu10",
    "fysg_changjin_shi02",
    "fysg_changjin_zawu02",
    "fysg_changjin_zawu03",
    "fysg_cheng_bu06",
    "fysg_cheng_deng",
    "fysg_cheng_jiu01",
    "fysg_cheng_jiu02",
    "fysg_cheng_shan",
    "fysg_cheng_zhugan",
    "fysg_cheng_zhuoyi",
}


def read_str(data: bytes, off: int):
    ln = struct.unpack_from("<I", data, off)[0]
    off += 4
    return data[off : off + ln].decode("latin1"), off + ln


def pack_str(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def parse_mat_tex_brf(path: pathlib.Path):
    data = path.read_bytes()
    off = 0
    rfver = 1
    secs = []
    while off + 4 <= len(data):
        sec, off = read_str(data, off)
        if sec == "end":
            break
        if sec == "rfver ":
            rfver = struct.unpack_from("<I", data, off)[0]
            off += 4
            continue
        cnt = struct.unpack_from("<I", data, off)[0]
        off += 4
        entries = []
        for _ in range(cnt):
            start = off
            if sec == "texture":
                n, off = read_str(data, off)
                off += 4
            elif sec == "material":
                n, off = read_str(data, off)
                off += 4
                for _k in range(6):
                    _, off = read_str(data, off)
                off += 16
            else:
                raise ValueError(f"Unexpected section {sec!r} in {path}")
            entries.append((n, data[start:off]))
        secs.append((sec, entries))
    return rfver, secs


def write_brf(path: pathlib.Path, rfver: int, secs):
    parts = [pack_str("rfver "), struct.pack("<I", rfver)]
    for sec, entries in secs:
        if not entries:
            continue
        parts.append(pack_str(sec))
        parts.append(struct.pack("<I", len(entries)))
        for _, raw in entries:
            parts.append(raw)
    parts.append(pack_str("end"))
    tmp = path.with_suffix(".brf.tmp")
    tmp.write_bytes(b"".join(parts))
    tmp.replace(path)


def sanitize_mat_raw(raw: bytes, core_shaders: set) -> tuple[bytes, list[str]]:
    name, off = read_str(raw, 0)
    fl = struct.unpack_from("<I", raw, off)[0]
    off += 4
    sh, off = read_str(raw, off)
    d1, off = read_str(raw, off)
    d2, off = read_str(raw, off)
    bm, off = read_str(raw, off)
    ev, off = read_str(raw, off)
    sp, off = read_str(raw, off)
    tail = raw[off : off + 16]

    has_bm = bool(bm and bm.lower() not in ("none", "0"))
    has_sp = bool(sp and sp.lower() not in ("none", "0"))
    if sh not in core_shaders:
        if has_bm and has_sp:
            sh = "specular_shader_noskin_bump_high"
        elif has_bm:
            sh = "standart_shader_bump_nospec_high"
        else:
            sh = "standart_shader_nobump_nospec"
    tex_refs = [t for t in (d1, d2, bm, ev, sp) if t and t.lower() not in ("none", "0")]
    rebuilt = (
        pack_str(name)
        + struct.pack("<I", fl)
        + pack_str(sh)
        + pack_str(d1)
        + pack_str(d2)
        + pack_str(bm)
        + pack_str(ev)
        + pack_str(sp)
        + tail
    )
    return rebuilt, tex_refs


def restore_missing_bnw_fysg_materials(core_shaders: set):
    src_brf = BNW / "Resource" / "bnw_materials.brf"
    dst_brf = MOD / "Resource" / "bnw_strongholds_mat.brf"
    if not src_brf.is_file():
        print(f"[SKIP] {src_brf} not found.")
        return

    src_r = pap.scan_brf_file(str(src_brf), store_raw=True)
    rfver, dst_secs = parse_mat_tex_brf(dst_brf)
    sec_map = {"texture": [], "material": []}
    for sec, entries in dst_secs:
        sec_map.setdefault(sec, []).extend(entries)

    existing_mats = {n.lower() for n, _ in sec_map["material"]}
    existing_tex = {n.lower() for n, _ in sec_map["texture"]}

    bnw_dds_l = {f.name.lower(): f for f in (BNW / "Textures").iterdir() if f.is_file()}
    mod_dds_l = {f.name.lower(): f for f in (MOD / "Textures").iterdir() if f.is_file() or f.is_symlink()}
    game_dds_l = {f.name.lower(): f for f in (GAME / "Textures").iterdir() if f.is_file()}

    added_mats = 0
    added_tex = 0
    copied_dds = 0
    for mn, info in src_r["material"].items():
        if mn.lower() not in MISSING_FYSG_MATS:
            continue
        if mn.lower() in existing_mats:
            continue
        raw = info["raw"] if isinstance(info, dict) and "raw" in info else info
        clean_raw, tex_refs = sanitize_mat_raw(raw, core_shaders)
        sec_map["material"].append((mn, clean_raw))
        existing_mats.add(mn.lower())
        added_mats += 1

        for tn in tex_refs:
            fn = tn if tn.lower().endswith(".dds") else (tn + ".dds")
            if fn.lower() not in existing_tex and tn.lower() not in existing_tex:
                sec_map["texture"].append((fn, pack_str(fn) + struct.pack("<I", 0)))
                existing_tex.add(fn.lower())
                added_tex += 1
            if fn.lower() not in mod_dds_l and fn.lower() not in game_dds_l:
                sp = bnw_dds_l.get(fn.lower())
                if sp:
                    shutil.copy2(sp, MOD / "Textures" / fn)
                    mod_dds_l[fn.lower()] = MOD / "Textures" / fn
                    copied_dds += 1

    if added_mats or added_tex:
        write_brf(dst_brf, rfver, [("texture", sec_map["texture"]), ("material", sec_map["material"])])
    print(f"[1/3] Restored {added_mats} missing fysg_* materials, {added_tex} BRF tex entries, {copied_dds} DDS into bnw_strongholds_mat.brf.")


def fix_linux_case_sensitive_dds():
    ini = (MOD / "module.ini").read_text(encoding="utf-8", errors="ignore")
    mod_brfs = re.findall(r"^\s*load_mod_resource\s*=\s*(\S+)", ini, re.M)

    mod_tex_dir = MOD / "Textures"
    game_tex_dir = GAME / "Textures"
    mod_exact = set(os.listdir(mod_tex_dir))
    game_exact = set(os.listdir(game_tex_dir))
    mod_l = {f.lower(): f for f in mod_exact}
    game_l = {f.lower(): f for f in game_exact}

    needed_names = set()
    for name in mod_brfs:
        path = MOD / "Resource" / f"{name}.brf"
        if not path.is_file():
            continue
        r = pap.scan_brf_file(str(path), store_raw=True)
        for tn in r["texture"]:
            fn = tn if tn.lower().endswith(".dds") else (tn + ".dds")
            needed_names.add(fn)
        for mn, info in r["material"].items():
            raw = info["raw"] if isinstance(info, dict) and "raw" in info else info
            _, off = read_str(raw, 0)
            off += 4
            _, off = read_str(raw, off)
            for _k in range(5):
                tn, off = read_str(raw, off)
                if tn and tn.lower() not in ("none", "0", ""):
                    fn = tn if tn.lower().endswith(".dds") else (tn + ".dds")
                    needed_names.add(fn)

    created = 0
    for fn in sorted(needed_names):
        if fn in mod_exact or fn in game_exact:
            continue
        dst = mod_tex_dir / fn
        if dst.exists() or dst.is_symlink():
            continue
        if fn.lower() in mod_l:
            os.symlink(mod_l[fn.lower()], dst)
            mod_exact.add(fn)
            created += 1
        elif fn.lower() in game_l:
            os.symlink(str(game_tex_dir / game_l[fn.lower()]), dst)
            mod_exact.add(fn)
            created += 1
    print(f"[2/3] Created {created} Linux exact-case DDS symlinks in Textures/.")


def verify_all_load_order_and_textures(core_shaders: set):
    ini = (MOD / "module.ini").read_text(encoding="utf-8", errors="ignore")
    load_order = []
    for m in re.finditer(r"^\s*(load_resource|load_mod_resource)\s*=\s*(\S+)", ini, re.M):
        kind, name = m.group(1), m.group(2)
        path = (GAME / "CommonRes" / f"{name}.brf") if kind == "load_resource" else (MOD / "Resource" / f"{name}.brf")
        load_order.append((kind, name, path))

    all_mat_owner = {}
    for idx, (kind, name, path) in enumerate(load_order):
        if not path.is_file():
            continue
        r = pap.scan_brf_file(str(path), store_raw=False)
        for mn in r["material"]:
            all_mat_owner.setdefault(mn.lower(), name)

    seen_mat = set()
    late_cnt = 0
    bad_sh = 0
    case_bad = 0
    mod_exact = set(os.listdir(MOD / "Textures"))
    game_exact = set(os.listdir(GAME / "Textures"))
    mod_l = {f.lower() for f in mod_exact}
    game_l = {f.lower() for f in game_exact}

    for kind, name, path in load_order:
        if not path.is_file():
            continue
        r = pap.scan_brf_file(str(path), store_raw=True)
        for mn, info in r["material"].items():
            seen_mat.add(mn.lower())
            if kind == "load_mod_resource":
                raw = info["raw"] if isinstance(info, dict) and "raw" in info else info
                _, off = read_str(raw, 0)
                off += 4
                sh, off = read_str(raw, off)
                if sh and sh not in core_shaders:
                    bad_sh += 1
                    print(f"  [BAD SHADER] {name}:{mn} -> {sh}")
                for _k in range(5):
                    tn, off = read_str(raw, off)
                    if tn and tn.lower() not in ("none", "0", ""):
                        fn = tn if tn.lower().endswith(".dds") else (tn + ".dds")
                        if fn not in mod_exact and fn not in game_exact and (fn.lower() in mod_l or fn.lower() in game_l):
                            case_bad += 1
        if kind == "load_mod_resource":
            for msh, info in r["mesh"].items():
                raw = info["raw"] if isinstance(info, dict) and "raw" in info else info
                _, off = read_str(raw, 0)
                off += 4
                mat_name, _ = read_str(raw, off)
                ml = mat_name.lower()
                if ml and ml not in ("none", "0", "default") and ml not in seen_mat and ml in all_mat_owner:
                    late_cnt += 1
                    print(f"  [LATE MAT] {name}:{msh} needs {mat_name} (in {all_mat_owner[ml]})")

    print(f"[3/3] Global BRF Verification: late_materials={late_cnt}, case_mismatched_dds={case_bad}, bad_shaders={bad_sh}")
    assert late_cnt == 0 and case_bad == 0 and bad_sh == 0


def main():
    core_shaders = set(m.decode() for m in re.findall(rb"[a-zA-Z0-9_]+", (GAME / "CommonRes" / "core_shaders.brf").read_bytes()))
    restore_missing_bnw_fysg_materials(core_shaders)
    fix_linux_case_sensitive_dds()
    verify_all_load_order_and_textures(core_shaders)


if __name__ == "__main__":
    main()
