#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract & pack self-contained BRF/Texture/Sound assets for:
  1. 18th Appenninica firearm muzzle smoke/flash, bullet impact dirt/dust, and grenade blast VFX
     -> Resource/appenninica_gun_fx.brf + Textures/parti_*.dds + Sounds/appenninica_*.{wav,ogg}
  2. La_Triple_Alianza (lta_man_reload, lta_reload_pistol) + Between Empires v1.0 (be_reload_rifle2)
     -> Resource/sns_firearm_reload_anims.brf (RELOAD animations ONLY, zero shooting animations!)
"""

import os
import re
import shutil
import struct
import sys

SNS_ROOT = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_remake"
MOD_18TH = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/18th Appenninica"
MOD_LTA  = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/La_Triple_Alianza"
MOD_BE   = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/Between Empires v1.0"


# ---- Minimal exact Warband BRF section parser / writer (handles texture, material, mesh, skeleton_anim) ----

def read_str(data: bytes, off: int):
    ln = struct.unpack_from("<I", data, off)[0]
    off += 4
    s = data[off : off + ln].decode("latin1")
    return s, off + ln


def pack_str(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def skip_texture(data: bytes, off: int):
    start = off
    name, off = read_str(data, off)
    off += 4  # flags
    return name, data[start:off], off


def skip_material(data: bytes, off: int):
    start = off
    name, off = read_str(data, off)
    off += 4  # flags
    shader, off = read_str(data, off)
    diff, off = read_str(data, off)
    diff2, off = read_str(data, off)
    bump, off = read_str(data, off)
    env, off = read_str(data, off)
    spec, off = read_str(data, off)
    off += 16  # spec_r, spec_g, spec_b, coeff (4 floats)
    return name, data[start:off], off


def skip_mesh(data: bytes, off: int):
    start = off
    name, off = read_str(data, off)
    flags = struct.unpack_from("<I", data, off)[0]
    off += 4
    mat, off = read_str(data, off)
    n_pos = struct.unpack_from("<I", data, off)[0]
    off += 4 + n_pos * 12
    n_rig = struct.unpack_from("<I", data, off)[0]
    off += 4
    for _ in range(n_rig):
        bid, cnt = struct.unpack_from("<II", data, off)
        off += 8 + cnt * 8
    n_fr = struct.unpack_from("<I", data, off)[0]
    off += 4
    for _ in range(n_fr):
        off += 4  # frame time
        n_fp = struct.unpack_from("<I", data, off)[0]
        off += 4 + n_fp * 12
        n_fn = struct.unpack_from("<I", data, off)[0]
        off += 4 + n_fn * 12
    n_vtx = struct.unpack_from("<I", data, off)[0]
    off += 4
    vstride = 28 if (flags & 0x20000) else 36
    off += n_vtx * vstride
    n_faces = struct.unpack_from("<I", data, off)[0]
    off += 4 + n_faces * 12
    return name, data[start:off], off


def skip_skeleton(data: bytes, off: int):
    start = off
    name, off = read_str(data, off)
    n_bones = struct.unpack_from("<I", data, off)[0]
    off += 4
    for _ in range(n_bones):
        off += 4  # parent index
        _, off = read_str(data, off)  # bone name
        off += 4 + 48  # flags + 4x3 matrix (12 floats)
    return name, data[start:off], off


def skip_skeleton_anim(data: bytes, off: int):
    start = off
    name, off = read_str(data, off)
    n_bones = struct.unpack_from("<I", data, off)[0]
    off += 4
    for _ in range(n_bones):
        n_rot = struct.unpack_from("<I", data, off)[0]
        off += 4 + n_rot * 20  # int time + 4 floats quat
    n_trans = struct.unpack_from("<I", data, off)[0]
    off += 4 + n_trans * 16  # int time + 3 floats xyz
    return name, data[start:off], off


def parse_brf_sections(path: str):
    data = open(path, "rb").read()
    off = 0
    rfver = None
    sec, off = read_str(data, off)
    if sec == "rfver ":
        rfver = struct.unpack_from("<I", data, off)[0]
        off += 4
        sec, off = read_str(data, off)

    sections = []
    while sec != "end":
        cnt = struct.unpack_from("<I", data, off)[0]
        off += 4
        items = []
        if sec == "texture":
            for _ in range(cnt):
                nm, raw, off = skip_texture(data, off)
                items.append((nm, raw))
        elif sec == "material":
            for _ in range(cnt):
                nm, raw, off = skip_material(data, off)
                items.append((nm, raw))
        elif sec == "mesh":
            for _ in range(cnt):
                nm, raw, off = skip_mesh(data, off)
                items.append((nm, raw))
        elif sec == "skeleton":
            for _ in range(cnt):
                nm, raw, off = skip_skeleton(data, off)
                items.append((nm, raw))
        elif sec == "skeleton_anim":
            for _ in range(cnt):
                nm, raw, off = skip_skeleton_anim(data, off)
                items.append((nm, raw))
        else:
            raise ValueError(f"Unsupported section '{sec}' in {path} at off={off}")
        sections.append((sec, items))
        sec, off = read_str(data, off)
    return rfver, sections


def write_brf(path: str, sections, rfver=1):
    out = bytearray()
    if rfver is not None:
        out += pack_str("rfver ") + struct.pack("<I", rfver)
    for sec_name, items in sections:
        if not items:
            continue
        out += pack_str(sec_name) + struct.pack("<I", len(items))
        for _, raw in items:
            out += raw
    out += pack_str("end")
    with open(path, "wb") as f:
        f.write(out)


def rename_record(raw: bytes, new_name: str) -> bytes:
    old_ln = struct.unpack_from("<I", raw, 0)[0]
    return pack_str(new_name) + raw[4 + old_ln :]


def build_appenninica_fx():
    src_brf = os.path.join(MOD_18TH, "Resource", "napo_misc.brf")
    rfver, secs = parse_brf_sections(src_brf)
    wanted_base = {
        "parti_smoke",
        "parti_muzzleblast",
        "parti_dirt",
        "parti_dirtsplosion",
        "parti_dirtsplosion_big",
        "parti_sparks",
    }

    tex_items, mat_items, mesh_items = [], [], []
    copied_dds = []

    def is_wanted(nm: str) -> bool:
        low = nm.lower()
        base = low[:-4] if low.endswith(".dds") else low
        return base in wanted_base

    for sec_name, items in secs:
        for nm, raw in items:
            if sec_name == "texture" and is_wanted(nm):
                tex_items.append((nm, raw))
                dds_name = nm if nm.lower().endswith(".dds") else nm + ".dds"
                src_dds = os.path.join(MOD_18TH, "Textures", dds_name)
                if not os.path.exists(src_dds):
                    # case-insensitive lookup
                    for f in os.listdir(os.path.join(MOD_18TH, "Textures")):
                        if f.lower() == dds_name.lower():
                            src_dds = os.path.join(MOD_18TH, "Textures", f)
                            break
                if os.path.exists(src_dds):
                    dst_dds = os.path.join(SNS_ROOT, "Textures", dds_name)
                    shutil.copy2(src_dds, dst_dds)
                    copied_dds.append(dds_name)
            elif sec_name == "material" and is_wanted(nm):
                mat_items.append((nm, raw))
            elif sec_name == "mesh" and is_wanted(nm):
                mesh_items.append((nm, raw))

    # Double-check all wanted meshes/materials/textures exist
    print(f"[Appenninica VFX] textures={len(tex_items)} materials={len(mat_items)} meshes={len(mesh_items)}")
    print(f"  textures: {[x[0] for x in tex_items]}")
    print(f"  materials: {[x[0] for x in mat_items]}")
    print(f"  meshes: {[x[0] for x in mesh_items]}")
    assert len(mesh_items) == 6, f"Expected 6 particle meshes, got {[x[0] for x in mesh_items]}"
    assert len(mat_items) == 6, f"Expected 6 particle materials, got {[x[0] for x in mat_items]}"

    out_brf = os.path.join(SNS_ROOT, "Resource", "appenninica_gun_fx.brf")
    write_brf(out_brf, [("texture", tex_items), ("material", mat_items), ("mesh", mesh_items)], rfver=1)
    # Round-trip verify
    _, verify_secs = parse_brf_sections(out_brf)
    print(f"  Wrote & verified {out_brf} ({os.path.getsize(out_brf)} bytes, {len(copied_dds)} DDS copied)")

    # Copy bullet impact & shell explosion sounds (with unique appenninica_ prefix)
    snd_map = [
        ("musket_ground_hit.wav",  "appenninica_bullet_hit_1.wav"),
        ("musket_ground_hit1.wav", "appenninica_bullet_hit_2.wav"),
        ("shell_explosion_1.ogg",  "appenninica_shell_exp_1.ogg"),
        ("shell_explosion_2.ogg",  "appenninica_shell_exp_2.ogg"),
    ]
    for src_fn, dst_fn in snd_map:
        src_p = os.path.join(MOD_18TH, "Sounds", src_fn)
        dst_p = os.path.join(SNS_ROOT, "Sounds", dst_fn)
        assert os.path.exists(src_p), f"Missing source sound: {src_p}"
        shutil.copy2(src_p, dst_p)
    print(f"  Copied {len(snd_map)} impact/explosion sound files to Sounds/")


def build_reload_anims():
    lta_brf = os.path.join(MOD_LTA, "Resource", "animaciones.brf")
    be_brf  = os.path.join(MOD_BE,  "Resource", "animations.brf")

    _, lta_secs = parse_brf_sections(lta_brf)
    _, be_secs  = parse_brf_sections(be_brf)

    anim_items = []
    for sec_name, items in lta_secs:
        if sec_name != "skeleton_anim":
            continue
        for nm, raw in items:
            if nm == "man_reload":
                anim_items.append(("lta_man_reload", rename_record(raw, "lta_man_reload")))
            elif nm == "reload_pistol":
                anim_items.append(("lta_reload_pistol", rename_record(raw, "lta_reload_pistol")))

    for sec_name, items in be_secs:
        if sec_name != "skeleton_anim":
            continue
        for nm, raw in items:
            if nm == "reload_rifle2":
                anim_items.append(("be_reload_rifle2", rename_record(raw, "be_reload_rifle2")))

    got_names = [x[0] for x in anim_items]
    print(f"[Reload Anims] extracted: {got_names}")
    assert set(got_names) == {"lta_man_reload", "lta_reload_pistol", "be_reload_rifle2"}, f"Missing anims: {got_names}"

    out_brf = os.path.join(SNS_ROOT, "Resource", "sns_firearm_reload_anims.brf")
    write_brf(out_brf, [("skeleton_anim", anim_items)], rfver=1)
    _, verify_secs = parse_brf_sections(out_brf)
    print(f"  Wrote & verified {out_brf} ({os.path.getsize(out_brf)} bytes, {len(verify_secs[0][1])} skeleton_anim records)")


def register_module_ini():
    ini_path = os.path.join(SNS_ROOT, "module.ini")
    txt = open(ini_path, "r", encoding="utf-8").read()
    changed = False
    for res in ["appenninica_gun_fx", "sns_firearm_reload_anims"]:
        line = f"load_mod_resource = {res}"
        if line not in txt:
            if not txt.endswith("\n"):
                txt += "\n"
            txt += line + "\n"
            changed = True
    if changed:
        open(ini_path, "w", encoding="utf-8").write(txt)
        print("[module.ini] Registered appenninica_gun_fx & sns_firearm_reload_anims.")
    else:
        print("[module.ini] Already registered.")


if __name__ == "__main__":
    build_appenninica_fx()
    build_reload_anims()
    register_module_ini()
    print("ALL VFX & RELOAD ANIMATION ASSETS BUILT SUCCESSFULLY.")
