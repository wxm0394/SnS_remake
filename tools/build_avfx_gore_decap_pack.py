from pathlib import Path
#!/usr/bin/env python3
"""
Builds ALL binary assets (Sounds, Blood DDS, Linux-safe Decapitation BRFs) for the 4-Pack Overhaul:
  1. 3-Layer Combat Audio Overhaul (FEOD + WSC_mistletoe + CoMM + Daggerfall + Phantasy Calradia + WotW)
  2. FEOD Blood/Gore Texture Patch (prt_text_blood_1/2/3.dds, warmblood.dds)
  3. 1257AD PHE 1.9 Clean Linux-Safe Decapitation Head Meshes + Rigid-Body Manifold Collision BRF
"""
import os
import pathlib
import shutil
import struct
import subprocess
import sys

MODS = pathlib.Path(str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules")
LAB = MODS / "SnS_remake"
SND = LAB / "Sounds"
TEX = LAB / "Textures"
RES = LAB / "Resource"

FEOD = MODS / "FEOD" / "Sounds"
WSC = MODS / "WSC_mistletoe" / "Sounds"
COMM = MODS / "CoMM" / "Sounds"
DAG = MODS / "Daggerfall" / "Sounds"
PHANT = MODS / "Phantasy Calradia" / "Sounds"
WOTW = MODS / "wind of the war-fix30.3" / "Sounds"
PHE = MODS / "1257AD PHE 1.9"


def pack_str(s: str) -> bytes:
    b = s.encode("latin1")
    return struct.pack("<I", len(b)) + b


def copy_or_convert_ogg(src: pathlib.Path, dst_name: str, vol: float = 1.0, trim_sec: float = None):
    """Copy .ogg directly (if vol==1 and no trim), else convert/normalize cleanly to Linux-safe Ogg Vorbis."""
    assert src.is_file(), f"Missing source sound: {src}"
    dst = SND / dst_name
    if src.suffix.lower() == ".ogg" and abs(vol - 1.0) < 1e-3 and trim_sec is None:
        shutil.copy2(src, dst)
        return
    af = []
    if abs(vol - 1.0) >= 1e-3:
        af.append(f"volume={vol:.2f}")
    af.append("alimiter=limit=0.97")
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if trim_sec is not None:
        cmd += ["-t", f"{trim_sec:.2f}"]
    cmd += ["-af", ",".join(af), "-ar", "44100", "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", str(dst)]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        # Fallback without alimiter if weird legacy ADPCM/PCM header
        cmd2 = ["ffmpeg", "-y", "-i", str(src), "-ar", "44100", "-ac", "1", "-c:a", "libvorbis", "-q:a", "5", str(dst)]
        subprocess.run(cmd2, capture_output=True, check=True)


def build_audio_pack():
    print("=== [1/3] Building Curated 9-Mod Combat Audio Pack (Sounds/avfx_*.ogg) ===")
    copied = 0

    def add_batch(src_dir: pathlib.Path, src_names, dst_prefix: str, vol: float = 1.0, trim_sec: float = None):
        nonlocal copied
        out_names = []
        for idx, fn in enumerate(src_names, 1):
            sp = src_dir / fn
            if not sp.is_file():
                # Case-insensitive fallback (Linux exact-case safety for .WAV/.wav)
                matches = [p for p in src_dir.iterdir() if p.name.lower() == fn.lower()]
                assert matches, f"Sound not found: {sp}"
                sp = matches[0]
            dn = f"{dst_prefix}_{idx:02d}.ogg"
            copy_or_convert_ogg(sp, dn, vol=vol, trim_sec=trim_sec)
            out_names.append(dn)
            copied += 1
        return out_names

    # --- A. Metal Clash / Armor Hit / Blunt / Shield (FEOD + WSC) ---
    add_batch(FEOD, [f"Sword_clash_{i:02d}.ogg" for i in range(1, 11)], "avfx_sword_clash")
    add_batch(FEOD, [f"metal_low_low_{i:02d}.ogg" for i in range(1, 9)], "avfx_metal_ll")
    add_batch(FEOD, [f"metal_low_high_{i:02d}.ogg" for i in range(1, 13)], "avfx_metal_lh")
    add_batch(FEOD, [f"metal_high_low_{i:02d}.ogg" for i in range(1, 13)], "avfx_metal_hl")
    add_batch(FEOD, [f"metal_high_high_{i:02d}.ogg" for i in range(1, 13)], "avfx_metal_hh")
    add_batch(WSC, ["hit_metal_metal_1.wav", "hit_metal_metal_2.wav", "hit_metal_metal_3.wav", "hit_metal_metal_4.wav", "clang_metal_1.wav", "clang_metal_2.wav"], "avfx_clang_heavy", vol=1.05)

    add_batch(FEOD, [f"blunt_low_low_{i:02d}.ogg" for i in range(1, 9)], "avfx_blunt_ll")
    add_batch(FEOD, [f"blunt_low_high_{i:02d}.ogg" for i in range(1, 9)], "avfx_blunt_lh")
    add_batch(FEOD, [f"blunt_high_low_{i:02d}.ogg" for i in range(1, 9)], "avfx_blunt_hl")
    add_batch(FEOD, [f"blunt_high_high_{i:02d}.ogg" for i in range(1, 9)], "avfx_blunt_hh")

    add_batch(FEOD, [f"shield_wood_wood_{i:02d}.ogg" for i in range(1, 7)], "avfx_shield_ww")
    add_batch(FEOD, [f"shield_metal_metal_{i:02d}.ogg" for i in range(1, 7)], "avfx_shield_mm")
    add_batch(FEOD, [f"shield_metal_wood_{i:02d}.ogg" for i in range(1, 7)], "avfx_shield_wm")
    add_batch(FEOD, [f"shield_wood_metal_{i:02d}.ogg" for i in range(1, 7)], "avfx_shield_mw")

    # --- B. Crossbow Mechanism & Bowstring Release/Draw (FEOD) ---
    add_batch(FEOD, [f"crossbow_shoot_{i:02d}.ogg" for i in range(1, 7)], "avfx_xbow_shoot")
    add_batch(FEOD, [f"pull_crossbow_string_{i:02d}.ogg" for i in range(1, 6)], "avfx_xbow_reload")
    add_batch(FEOD, ["draw_crossbow_01.ogg", "draw_crossbow_02.ogg"], "avfx_xbow_draw")
    add_batch(FEOD, [f"bow_shoot_{i:02d}.ogg" for i in range(1, 9)], "avfx_bow_shoot")
    add_batch(FEOD, [f"pull_bow_string_{i:02d}.ogg" for i in range(1, 6)], "avfx_bow_pull")
    add_batch(FEOD, ["draw_bow_01.ogg", "draw_bow_02.ogg"], "avfx_bow_draw")
    add_batch(FEOD, [f"arrow_pass_{i:02d}.ogg" for i in range(1, 7)], "avfx_arrow_pass")

    # --- C. Ranged Impact Separation: Bullet vs Arrow/Bolt ---
    add_batch(FEOD, [f"bullet_pass_{i:02d}.ogg" for i in range(1, 9)], "avfx_bullet_pass")
    add_batch(FEOD, [f"bullet_ric_{i:02d}.ogg" for i in range(1, 9)], "avfx_bullet_ric")
    # Crisp ballistic flesh/crack impact (distinct from wet arrow thwack!)
    add_batch(WSC, ["crack.wav", "incoming_bullet_hit_ground_1.wav"], "avfx_bullet_flesh", vol=1.15)
    copy_or_convert_ogg(FEOD / "new_hit_blunt_low2.wav", "avfx_bullet_flesh_03.ogg", vol=1.18)
    copied += 1
    # Distinct meaty arrow/bolt body thwack & ground stick
    add_batch(FEOD, [f"missile_flesh_{i:02d}.ogg" for i in range(1, 7)] + ["arrow_hit_body_1.ogg", "arrow_hit_body_2.ogg"], "avfx_arrow_flesh")
    add_batch(FEOD, [f"arrow_ground_{i:02d}.ogg" for i in range(1, 7)], "avfx_arrow_ground")

    # --- D. Human Pain / Death (FEOD) ---
    add_batch(FEOD, [f"man_grunt_pain_{i:02d}.ogg" for i in range(1, 7)], "avfx_man_pain_w")
    add_batch(FEOD, [f"man_heavy_grunt_{i:02d}.ogg" for i in range(1, 7)], "avfx_man_pain_s")
    add_batch(FEOD, ["man_die_02.ogg", "man_die_04.ogg", "man_die_05.ogg", "man_die_07.ogg", "man_die_09.ogg", "man_die_10.ogg", "man_die_11.ogg", "man_die_12.ogg"], "avfx_man_die")
    add_batch(FEOD, ["female_pain_03.ogg", "female_pain_04.ogg", "female_pain_05.ogg", "female_pain_06.ogg"], "avfx_woman_pain")
    add_batch(FEOD, ["female_death_06.ogg", "female_death_08.ogg", "female_death_09.ogg"], "avfx_woman_die")

    # --- E. Corporeal Demon / Undead / Skeleton Audio (WSC + Phantasy + Gothic + FEOD — all verified valid audio!) ---
    GOTH = MODS / "Gothic" / "Sounds"
    # Being hit BY a demon/undead (attacker roar / heavy eldritch strike)
    add_batch(WSC, ["bloodlet_att_1.wav", "bloodlet_att_2.wav", "bloodlet_att_3.wav", "Undead_grunt.wav", "trollattackunit1.wav"], "avfx_demon_att", vol=1.10)
    # Hitting a skeleton/corpse (crisp bone shatter + undead/horror impact!)
    add_batch(PHANT, ["bone_crunch.mp3", "bone_break.mp3"], "avfx_bone_crunch", vol=1.18)
    add_batch(WSC, ["undead_hit.wav", "hbzombie_hit.wav", "trollhit2.wav", "trollhit3.wav"], "avfx_skel_hit", vol=1.10)
    # Corporeal Demon / Undead Hurt, Die, Grunt, Yell
    add_batch(WSC, ["bloodlet_hurt_1.wav", "bloodlet_hurt_2.wav", "chaos_hurt_1.wav", "chaos_hurt_2.wav", "chaos_hurt_3.wav"], "avfx_demon_hit", vol=1.08)
    add_batch(GOTH, ["northorc_hit1.ogg", "northorc_hit2.ogg", "gob_hit1.ogg"], "avfx_undead_hit", vol=1.08)
    add_batch(WSC, ["bloodlet_die_1.wav", "chaos_die_1.wav", "chaos_die_2.wav", "chaos_die_3.wav"], "avfx_demon_die", vol=1.08)
    add_batch(WSC, ["undeaddie1.wav", "undeaddie2.wav", "hbzombie_die.wav", "trolldie2.wav", "trolldie3.wav"], "avfx_undead_die", vol=1.06)
    add_batch(WSC, ["bloodlet_warcry_1.wav", "chaos_warcry_4.wav", "chaos_warcry_5.wav", "Zombie_GroanGhostly.wav", "Zombie_MoanGhostly.wav"], "avfx_demon_yell", vol=1.05)
    add_batch(WSC, ["Undead_grunt.wav", "hbzombie_grunt.wav", "Zombie_HungerGhostly.wav", "trollgrunt2.wav"], "avfx_undead_grunt", vol=1.05)

    # --- F. Incorporeal Ghost / Wraith / Banshee Audio (Daggerfall + Phantasy) ---
    copy_or_convert_ogg(DAG / "ghost_hit.wav", "avfx_ghost_hit_01.ogg", vol=1.15)
    copy_or_convert_ogg(PHANT / "boohiss.wav", "avfx_ghost_hit_02.ogg", vol=1.12)
    copy_or_convert_ogg(DAG / "ghost_die.wav", "avfx_ghost_die_01.ogg", vol=1.15)
    copy_or_convert_ogg(PHANT / "banshee_shriek.mp3", "avfx_ghost_die_02.ogg", vol=1.05, trim_sec=1.6)
    copy_or_convert_ogg(DAG / "ghost_ambient.wav", "avfx_ghost_att_01.ogg", vol=1.12, trim_sec=1.2)
    copy_or_convert_ogg(PHANT / "banshee_shriek.mp3", "avfx_ghost_att_02.ogg", vol=0.95, trim_sec=1.1)
    copied += 6

    # --- G. Holy/Firearm vs Demon Bonus + Decapitation Slice ---
    copy_or_convert_ogg(PHANT / "holy_bolt.ogg", "avfx_holy_smite_01.ogg", vol=1.05)
    copy_or_convert_ogg(WOTW / "dragon_blade_Slash.mp3", "avfx_decap_slice_01.ogg", vol=1.15, trim_sec=0.85)
    copy_or_convert_ogg(PHANT / "bone_break.mp3", "avfx_decap_slice_02.ogg", vol=1.20)
    copied += 3

    print(f"  Installed {copied} normalized Linux-safe avfx_*.ogg combat sounds into Sounds/!")


def build_blood_textures():
    print("=== [2/3] Installing FEOD Blood/Gore DDS & 1257AD Bloody Head DDS ===")
    for fn in ("prt_text_blood_1.dds", "prt_text_blood_2.dds", "prt_text_blood_3.dds", "warmblood.dds"):
        shutil.copy2(MODS / "FEOD" / "Textures" / fn, TEX / fn)
        print(f"  Copied FEOD blood texture -> Textures/{fn}")
    shutil.copy2(PHE / "Textures" / "manface_bloody.dds", TEX / "avfx_manface_bloody.dds")
    shutil.copy2(PHE / "Textures" / "womanface_bloody.dds", TEX / "avfx_womanface_bloody.dds")
    print("  Copied 1257AD bloody head textures -> Textures/avfx_manface_bloody.dds & avfx_womanface_bloody.dds")


def extract_mesh_at_offset(buf: bytes, start_off: int, new_name: str, new_mat: str) -> bytes:
    """Parse a single mesh record starting at `start_off` (at its name length prefix) and repack cleanly with new name/mat."""
    o = start_off
    nl = struct.unpack_from("<I", buf, o)[0]
    o += 4 + nl
    mfl_off = o
    mflags = struct.unpack_from("<I", buf, o)[0]
    o += 4
    ml = struct.unpack_from("<I", buf, o)[0]
    o += 4 + ml
    after_mat_off = o
    # Walk rest of mesh to find exact end
    npos = struct.unpack_from("<I", buf, o)[0]
    o += 4 + npos * 12
    nrig = struct.unpack_from("<I", buf, o)[0]
    o += 4
    for _ in range(nrig):
        o += 4
        k = struct.unpack_from("<I", buf, o)[0]
        o += 4 + k * 8
    nfr = struct.unpack_from("<I", buf, o)[0]
    o += 4
    for _ in range(nfr):
        o += 4
        nv = struct.unpack_from("<I", buf, o)[0]
        o += 4 + nv * 12
        nn = struct.unpack_from("<I", buf, o)[0]
        o += 4 + nn * 12
    nvtx = struct.unpack_from("<I", buf, o)[0]
    o += 4
    wb = bool(mflags & 0x20000)
    tan = bool(mflags & 0x10000)
    stride = (28 + (13 if tan else 0)) if wb else 36
    o += nvtx * stride
    nf = struct.unpack_from("<I", buf, o)[0]
    o += 4 + nf * 12
    print(f"  Extracted mesh -> {new_name} (mat={new_mat}, mfl={hex(mflags)}, pos={npos}, vtx={nvtx}, tris={nf}, bytes={o - start_off})")
    return pack_str(new_name) + struct.pack("<I", mflags) + pack_str(new_mat) + buf[after_mat_off:o]


def build_decapitation_brfs():
    print("=== [3/3] Building Clean Linux-Safe Resource/avfx_decapitation_{mat,geo}.brf ===")
    buf = (PHE / "Resource" / "dismemberment.brf").read_bytes()

    # 1. Material BRF (standart_shader_nobump_nospec -> 100% Linux OpenGL safe on static scene props!)
    mat_buf = bytearray()
    mat_buf += pack_str("rfver ") + struct.pack("<I", 1)
    mat_buf += pack_str("texture") + struct.pack("<I", 2)
    mat_buf += pack_str("avfx_manface_bloody.dds") + struct.pack("<I", 0)
    mat_buf += pack_str("avfx_womanface_bloody.dds") + struct.pack("<I", 0)
    mat_buf += pack_str("material") + struct.pack("<I", 2)
    for mname, dname in [("avfx_manface_bloody", "avfx_manface_bloody"), ("avfx_womanface_bloody", "avfx_womanface_bloody")]:
        mat_buf += pack_str(mname) + struct.pack("<I", 0)
        mat_buf += pack_str("standart_shader_nobump_nospec")
        mat_buf += pack_str(dname) + pack_str("none") + pack_str("none") + pack_str("none") + pack_str("none")
        mat_buf += struct.pack("<4f", 6.0, 0.25, 0.20, 0.20)
    mat_buf += pack_str("end")
    (RES / "avfx_decapitation_mat.brf").write_bytes(bytes(mat_buf))

    # 2. Geometry + Collision Body BRF (only cut_off_head_male_dynamic, cut_off_head_female_dynamic, bo_cut_off_head_dynamic!)
    off_m = buf.find(b"cut_off_head_male_dynamic") - 4
    off_f = buf.find(b"cut_off_head_female_dynamic") - 4
    assert off_m > 0 and off_f > 0, "Dynamic head meshes not found in dismemberment.brf"
    raw_m = extract_mesh_at_offset(buf, off_m, "avfx_cut_off_head_male", "avfx_manface_bloody")
    raw_f = extract_mesh_at_offset(buf, off_f, "avfx_cut_off_head_female", "avfx_womanface_bloody")

    # Extract bo_cut_off_head_dynamic body record (runs up to trailing `\x03\x00\x00\x00end`)
    bo_tok = b"bo_cut_off_head_dynamic"
    off_bo = buf.find(bo_tok) - 4
    off_end = buf.rfind(b"\x03\x00\x00\x00end")
    assert off_bo > 0 and off_end > off_bo, "bo_cut_off_head_dynamic not found"
    bo_tail = buf[off_bo + 4 + len(bo_tok):off_end]
    raw_bo = pack_str("bo_avfx_head_dynamic") + bo_tail
    print(f"  Extracted rigid-body physics manifold -> bo_avfx_head_dynamic ({len(raw_bo)} bytes)")

    geo_buf = bytearray()
    geo_buf += pack_str("rfver ") + struct.pack("<I", 1)
    geo_buf += pack_str("mesh") + struct.pack("<I", 2)
    geo_buf += raw_m + raw_f
    geo_buf += pack_str("body") + struct.pack("<I", 1)
    geo_buf += raw_bo
    geo_buf += pack_str("end")
    (RES / "avfx_decapitation_geo.brf").write_bytes(bytes(geo_buf))

    # 3. Register in module.ini right after steampunk_hd_pack_geo (idempotent!)
    ini_p = LAB / "module.ini"
    ini_txt = ini_p.read_text(encoding="latin1")
    if "avfx_decapitation_mat" not in ini_txt:
        anchor = "load_mod_resource = steampunk_hd_pack_geo"
        assert anchor in ini_txt
        ini_txt = ini_txt.replace(
            anchor,
            anchor + "\nload_mod_resource = avfx_decapitation_mat\nload_mod_resource = avfx_decapitation_geo",
            1,
        )
        ini_p.write_text(ini_txt, encoding="latin1")
        print("  Registered avfx_decapitation_{mat,geo} in module.ini!")
    else:
        print("  avfx_decapitation_{mat,geo} already registered in module.ini.")


if __name__ == "__main__":
    build_audio_pack()
    build_blood_textures()
    build_decapitation_brfs()
    print("\nDONE: All AVFX audio, gore DDS, and decapitation BRFs built cleanly!")
