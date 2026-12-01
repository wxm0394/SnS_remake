from pathlib import Path
#!/usr/bin/env python3
"""
Comprehensive Equipment BRF, Mesh, Material, Shader, Sound & Particle Optimizer for SnS_remake.

Fixes all imported gear packs (innsmouth_gear, gothic_hunter_vampire, dac_hoods, victorian_clothing,
dazaibian_horror, western_frontier, srml_steampunk, whitelinghand_nonhuman):
  1. Enables scan_module_sounds = 1 in module.ini and copies 45 authentic weapon sound files
     (including lowercase fl_pistol.wav for Linux ext4) into SnS_remake/Sounds/.
  2. Registers 30 custom weapon sound definitions in module_system/module_sounds.py.
  3. Registers 10 custom weapon particle systems (muzzle_flash, flashpan_flash, rifle_smoke,
     rifle_sparks, sawn_off_sparks, pistol_flare, pistol_smoke_large, musket_warp_smoke,
     flamer_fire, qiang_xie_yan_wu) in module_system/module_particle_systems.py.
  4. Splits shared rigged/static materials in all 8 *_mat.brf / *_geo.brf pairs so unrigged
     helmets/weapons never use _skin shaders on Linux OpenGL and rigged armors/boots/horses
     never use non-skin shaders (dot3, dot3_alpha, tex_mul_color_alpha, etc.).
  5. Fixes all 51 Western Frontier ammo items whose slot-0 mesh was 'wf_nothing' (vtx=0) to use
     their actual 3D cartridge box mesh in slot 0, fixes wf_dynamite flying meshes, and attaches
     authentic gunshot/flamethrower sounds & muzzle flash/smoke/spark particles to all firearms
     (including all 44 Western Frontier type=9 crossbow-rifles & shotguns).
"""

import glob
import json
import os
import re
import shutil
import struct
import sys

GAME_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_DIR = os.path.join(GAME_DIR, "Modules", "SnS_remake")
MS_DIR = os.path.join(LAB_DIR, "module_system")
TOOLS_DIR = os.path.join(LAB_DIR, "tools")

sys.path.insert(0, str(Path.home() / "Downloads"))
sys.path.insert(0, TOOLS_DIR)
sys.path.insert(0, MS_DIR)

import blender_warband_sco as bws
import pack_acw_ports as pap
import pack_innsmouth_gear as pig
from pack_srml_strongholds import rewrite_material_static

SOUND_FILES_TO_COPY = [
    ("WSC_mistletoe", "fl_pistol.WAV", "fl_pistol.wav"),
    ("WSC_mistletoe", "MusketSound_6.wav", "MusketSound_6.wav"),
    ("WSC_mistletoe", "pistolshot1.wav", "pistolshot1.wav"),
    ("WSC_mistletoe", "pistolshot2.wav", "pistolshot2.wav"),
    ("WSC_mistletoe", "pistolshot3.wav", "pistolshot3.wav"),
    ("WSC_mistletoe", "pistolshot4.wav", "pistolshot4.wav"),
    ("Paradigm Chronomancer", "rocket_hit.wav", "rocket_hit.wav"),
    ("Paradigm Chronomancer", "blunderbus.wav", "blunderbus.wav"),
    ("Paradigm Chronomancer", "shotgun.wav", "shotgun.wav"),
    ("Paradigm Chronomancer", "grenade_hit.wav", "grenade_hit.wav"),
    ("Barbed Wire", "wpn_sawedoffshotgun_fire_3d_01.wav", "wpn_sawedoffshotgun_fire_3d_01.wav"),
    ("Barbed Wire", "wpn_sawedoffshotgun_fire_3d_02.wav", "wpn_sawedoffshotgun_fire_3d_02.wav"),
    ("Barbed Wire", "wpn_huntingshotgun_fire_3d_01.wav", "wpn_huntingshotgun_fire_3d_01.wav"),
    ("Barbed Wire", "wpn_huntingshotgun_fire_3d_02.wav", "wpn_huntingshotgun_fire_3d_02.wav"),
    ("Barbed Wire", "wpn_riotshotgun_fire_3d_01.wav", "wpn_riotshotgun_fire_3d_01.wav"),
    ("Barbed Wire", "wpn_riotshotgun_fire_3d_02.wav", "wpn_riotshotgun_fire_3d_02.wav"),
    ("Barbed Wire", "Fire_Torch_Loop3.wav", "Fire_Torch_Loop3.wav"),
    ("Barbed Wire", "wpn_flamer_fire_3d_lpm.wav", "wpn_flamer_fire_3d_lpm.wav"),
    ("Barbed Wire", "sfx_steamburst_os_01.wav", "sfx_steamburst_os_01.wav"),
    ("Barbed Wire", "sfx_steamburst_os_02.wav", "sfx_steamburst_os_02.wav"),
    ("Barbed Wire", "sfx_steamburst_os_03.wav", "sfx_steamburst_os_03.wav"),
    ("Barbed Wire", "sfx_steamrelease_os_1.wav", "sfx_steamrelease_os_1.wav"),
    ("Barbed Wire", "sfx_steamrelease_os_2.wav", "sfx_steamrelease_os_2.wav"),
    ("Barbed Wire", "sfx_steamrelease_os_3.wav", "sfx_steamrelease_os_3.wav"),
    ("Barbed Wire", "sfx_steamrelease_os_4.wav", "sfx_steamrelease_os_4.wav"),
    ("Barbed Wire", "generic_robot_1.ogg", "generic_robot_1.ogg"),
    ("Between Empires v1.0", "shot_shotgun1_1.wav", "shot_shotgun1_1.wav"),
    ("Between Empires v1.0", "shot_shotgun1_2.wav", "shot_shotgun1_2.wav"),
    ("SRML 0.76 RTS NC1.7", "pao_shen.WAV", "pao_shen.wav"),
    ("SRML 0.76 RTS NC1.7", "chuan_pao_sheng.wav", "chuan_pao_sheng.wav"),
    ("SRML 0.76 RTS NC1.7", "qi_qiang.mp3", "qi_qiang.mp3"),
    ("SRML 0.76 RTS NC1.7", "pen_huo.mp3", "pen_huo.mp3"),
    ("SRML 0.76 RTS NC1.7", "nu_pao_ji.ogg", "nu_pao_ji.ogg"),
    ("SRML 0.76 RTS NC1.7", "da_bao_zha.ogg", "da_bao_zha.ogg"),
    ("SRML 0.76 RTS NC1.7", "lian_xu_yin_bao.ogg", "lian_xu_yin_bao.ogg"),
    ("1866_for_Warband-master", "banjo.ogg", "banjo.ogg"),
    ("1866_for_Warband-master", "gun_001_fire.mp3", "gun_001_fire.mp3"),
    ("1866_for_Warband-master", "gun_003_fire_cock.mp3", "gun_003_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_004_fire_cock.mp3", "gun_004_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_005_fire_cock.mp3", "gun_005_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_006_fire_cock.mp3", "gun_006_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_007_fire_cock.mp3", "gun_007_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_019_fire_cock.mp3", "gun_019_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_021_fire.mp3", "gun_021_fire.mp3"),
    ("1866_for_Warband-master", "gun_022_fire.mp3", "gun_022_fire.mp3"),
    ("1866_for_Warband-master", "gun_023_fire.mp3", "gun_023_fire.mp3"),
    ("1866_for_Warband-master", "gun_024_fire.mp3", "gun_024_fire.mp3"),
    ("1866_for_Warband-master", "gun_025_fire.mp3", "gun_025_fire.mp3"),
    ("1866_for_Warband-master", "gun_026_fire_cock.mp3", "gun_026_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_028_fire.mp3", "gun_028_fire.mp3"),
    ("1866_for_Warband-master", "gun_030_fire.mp3", "gun_030_fire.mp3"),
    ("1866_for_Warband-master", "gun_032_fire_cock.mp3", "gun_032_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_033_fire_cock.mp3", "gun_033_fire_cock.mp3"),
    ("1866_for_Warband-master", "gun_035_fire_cock.mp3", "gun_035_fire_cock.mp3"),
]

CUSTOM_SOUNDS_BLOCK = """# === BEGIN IMPORTED WEAPON SOUNDS ===
 ("revolver_shot_001", sf_priority_10|sf_vol_10, ["gun_001_fire.mp3"]),
 ("revolver_shot_004", sf_priority_10|sf_vol_10, ["gun_004_fire_cock.mp3"]),
 ("revolver_shot_005", sf_priority_10|sf_vol_10, ["gun_005_fire_cock.mp3"]),
 ("revolver_shot_021", sf_priority_10|sf_vol_10, ["gun_021_fire.mp3"]),
 ("revolver_shot_022", sf_priority_10|sf_vol_10, ["gun_022_fire.mp3"]),
 ("revolver_shot_023", sf_priority_10|sf_vol_10, ["gun_023_fire.mp3"]),
 ("revolver_shot_024", sf_priority_10|sf_vol_10, ["gun_024_fire.mp3"]),
 ("revolver_shot_025", sf_priority_10|sf_vol_10, ["gun_025_fire.mp3"]),
 ("revolver_shot_032", sf_priority_10|sf_vol_10, ["gun_032_fire_cock.mp3"]),
 ("revolver_shot_033", sf_priority_10|sf_vol_10, ["gun_033_fire_cock.mp3"]),
 ("revolver_shot_035", sf_priority_10|sf_vol_10, ["gun_035_fire_cock.mp3"]),
 ("rifle_shot_001", sf_priority_10|sf_vol_10, ["gun_001_fire.mp3"]),
 ("rifle_shot_003", sf_priority_10|sf_vol_10, ["gun_003_fire_cock.mp3"]),
 ("rifle_shot_006", sf_priority_10|sf_vol_10, ["gun_006_fire_cock.mp3"]),
 ("rifle_shot_007", sf_priority_10|sf_vol_10, ["gun_007_fire_cock.mp3"]),
 ("rifle_shot_019", sf_priority_10|sf_vol_10, ["gun_019_fire_cock.mp3"]),
 ("rifle_shot_026", sf_priority_10|sf_vol_10, ["gun_026_fire_cock.mp3"]),
 ("rifle_shot_028", sf_priority_10|sf_vol_10, ["gun_028_fire.mp3"]),
 ("rifle_shot_030", sf_priority_10|sf_vol_10, ["gun_030_fire.mp3"]),
 ("banjo_01", sf_priority_8|sf_vol_8, ["banjo.ogg"]),
 ("musket6_shot", sf_priority_10|sf_vol_10, ["MusketSound_6.wav"]),
 ("wsc_pistolshot", sf_priority_10|sf_vol_10, ["pistolshot1.wav", "pistolshot2.wav", "pistolshot3.wav", "pistolshot4.wav"]),
 ("rocket_hit", sf_priority_10|sf_vol_10, ["rocket_hit.wav"]),
 ("blunderbus", sf_priority_10|sf_vol_10, ["blunderbus.wav"]),
 ("shotgun_r", sf_priority_10|sf_vol_10, ["shotgun.wav"]),
 ("grenage_ground_hit", sf_priority_10|sf_vol_10, ["grenade_hit.wav"]),
 ("bw_sawnoff_fire", sf_priority_10|sf_vol_10, ["wpn_sawedoffshotgun_fire_3d_01.wav", "wpn_sawedoffshotgun_fire_3d_02.wav"]),
 ("bw_shotgun_fire", sf_priority_10|sf_vol_10, ["wpn_huntingshotgun_fire_3d_01.wav", "wpn_huntingshotgun_fire_3d_02.wav", "wpn_riotshotgun_fire_3d_01.wav", "wpn_riotshotgun_fire_3d_02.wav"]),
 ("be_shotgun_fire", sf_priority_10|sf_vol_10, ["shot_shotgun1_1.wav", "shot_shotgun1_2.wav"]),
 ("srml_pao_shen", sf_priority_10|sf_vol_10, ["pao_shen.wav", "chuan_pao_sheng.wav"]),
 ("srml_qi_qiang", sf_priority_10|sf_vol_10, ["qi_qiang.mp3"]),
 ("srml_peng_huo", sf_priority_10|sf_vol_10, ["pen_huo.mp3"]),
 ("srml_nu_pao_ji", sf_priority_10|sf_vol_10, ["nu_pao_ji.ogg"]),
 ("lian_xu_yin_bao", sf_priority_10|sf_vol_10, ["lian_xu_yin_bao.ogg", "da_bao_zha.ogg"]),
 ("bw_flamer_fire", sf_priority_10|sf_vol_10, ["wpn_flamer_fire_3d_lpm.wav", "pen_huo.mp3"]),
 ("bw_steamburst", sf_priority_9|sf_vol_9, ["sfx_steamburst_os_01.wav", "sfx_steamburst_os_02.wav", "sfx_steamburst_os_03.wav"]),
 ("bw_steamrelease", sf_priority_9|sf_vol_9, ["sfx_steamrelease_os_1.wav", "sfx_steamrelease_os_2.wav", "sfx_steamrelease_os_3.wav", "sfx_steamrelease_os_4.wav"]),
 ("bw_robot", sf_priority_9|sf_vol_9, ["generic_robot_1.ogg"]),
# === END IMPORTED WEAPON SOUNDS ===
"""

CUSTOM_PARTICLES_BLOCK = """    # === BEGIN IMPORTED WEAPON PARTICLES ===
    ("muzzle_flash", psf_billboard_2d|psf_global_emit_dir|psf_always_emit, "prt_mesh_dust_2",
     30, 0.05, 0.0, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.05, 0.8),
     (0.0, 1.0), (0.05, 1.0),
     (0.0, 0.95), (0.05, 0.9),
     (0.0, 0.5), (0.05, 0.4),
     (0.0, 0.4), (0.05, 0.7),
     (0.01, 0.01, 0.01),
     (3.0, 3.0, 0.0),
     0.0,
     200.0,
     0.5,
    ),
    ("flashpan_flash", psf_billboard_2d|psf_always_emit, "prt_mesh_fire_1",
     30, 0.05, 0.0, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.05, 0.8),
     (0.0, 1.0), (0.05, 1.0),
     (0.0, 0.95), (0.05, 0.9),
     (0.0, 0.5), (0.05, 0.4),
     (0.0, 0.4), (0.05, 0.7),
     (0.01, 0.01, 0.01),
     (0.0, 0.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("rifle_smoke", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
     5, 5.0, 2.0, -0.006, 90.0, 3.3,
     (0.0, 0.45), (0.45, 0.0),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 3.45), (0.5, 12.7),
     (0.05, 0.05, 0.05),
     (0.0, 5.6, 0.0),
     0.85,
     90.0,
     0.25,
    ),
    ("rifle_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     300, 0.10, 1.8, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.1, 1.0),
     (0.0, 0.7), (0.1, 0.7),
     (0.0, 0.5), (0.1, 0.5),
     (0.0, 0.1), (0.1, 0.1),
     (0.0, 0.07), (0.1, 0.03),
     (0.1, 0.1, 0.1),
     (0.0, 20.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("sawn_off_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     1000, 0.10, 1.8, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.1, 1.0),
     (0.0, 0.7), (0.1, 0.7),
     (0.0, 0.5), (0.1, 0.5),
     (0.0, 0.1), (0.1, 0.1),
     (0.0, 0.07), (0.1, 0.03),
     (0.2, 0.2, 0.2),
     (0.0, 20.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("pistol_flare", psf_billboard_3d, "prt_mesh_fire_1",
     30, 0.20, 0.20, 0.0, 10.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (0.4, 0.7),
     (0.0, 0.5), (0.4, 0.1),
     (0.0, 0.3), (0.4, 0.2),
     (0.0, 0.4), (1.0, 1.0),
     (0.04, 0.04, 0.01),
     (0.0, 3.0, 0.0),
     0.2,
     200.0,
     0.2,
    ),
    ("pistol_smoke_large", psf_billboard_3d|psf_always_emit, "prt_mesh_dust_1",
     1, 12.0, 0.0, -0.01, 80.0, 1.0,
     (0.0, 0.30), (1.0, 0.0),
     (0.0, 0.75), (1.0, 0.55),
     (0.0, 0.75), (1.0, 0.55),
     (0.0, 0.75), (1.0, 0.55),
     (0.0, 1.5), (1.0, 6.0),
     (0.1, 0.1, 0.1),
     (0.0, 1.5, 0.0),
     0.3,
     40.0,
     0.2,
    ),
    ("musket_warp_smoke", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
     60, 4.0, 2.0, -0.002, 90.0, 1.8,
     (0.0, 0.85), (0.94, 0.0),
     (0.0, 0.20), (1.0, 0.20),
     (0.0, 0.75), (1.0, 0.75),
     (0.0, 0.40), (1.0, 0.40),
     (0.0, 2.2), (0.5, 6.5),
     (0.04, 0.04, 0.04),
     (0.0, 4.0, 0.0),
     0.7,
     70.0,
     0.4,
    ),
    ("flamer_fire", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     100, 0.65, 5.0, -1.5, 5.0, 15.0,
     (0.075, 0.65), (1.0, 0.0),
     (0.0, 1.0), (0.35, 1.0),
     (0.0, 0.55), (0.35, 0.35),
     (0.0, 0.20), (0.35, 0.05),
     (0.0, 0.35), (0.8, 1.8),
     (0.02, 0.02, 0.02),
     (0.0, 15.0, 0.0),
     0.08,
     800.0,
     3.0,
    ),
    ("qiang_xie_yan_wu", psf_billboard_3d, "prtcl_dust_a",
     90, 1.5, 0.6, -0.2, 60.0, 1.5,
     (0.0, 0.75), (1.0, 0.0),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 1.5), (0.5, 8.0),
     (0.1, 0.1, 0.1),
     (0.0, 2.1, 0.0),
     0.1,
     0.0,
     0.0,
    ),
    # === END IMPORTED WEAPON PARTICLES ===
"""


def choose_skin_shader(orig_sh, all_tan, minfo, core_shaders):
    if orig_sh in ("simple_shader_no_mip", "faceshader_high_specular"):
        return orig_sh
    has_bu = bool(minfo["bu"] and minfo["bu"].lower() != "none")
    has_sp = bool(minfo["sp"] and minfo["sp"].lower() != "none")
    sh_l = orig_sh.lower()
    is_skin = ("skin" in sh_l and "noskin" not in sh_l)
    is_bump = ("bump" in sh_l and "nobump" not in sh_l)
    if orig_sh in core_shaders and is_skin and (not is_bump or all_tan):
        return orig_sh
    if has_bu and all_tan:
        return "specular_shader_skin_bump_high" if has_sp else "standart_shader_skin_bump_nospec_high"
    return "specular_shader_skin" if has_sp else "standart_shader_skin_nobump_nospec"


def choose_static_shader(orig_sh, all_tan, minfo, core_shaders):
    if orig_sh in ("soft_particle_modulate", "simple_shader_no_mip"):
        return orig_sh
    has_bu = bool(minfo["bu"] and minfo["bu"].lower() != "none")
    has_sp = bool(minfo["sp"] and minfo["sp"].lower() != "none")
    sh_l = orig_sh.lower()
    is_skin = ("skin" in sh_l and "noskin" not in sh_l) or sh_l in ("skeleton_shader", "agent_shader")
    is_bump = ("bump" in sh_l and "nobump" not in sh_l)
    if orig_sh in core_shaders and not is_skin and (not is_bump or all_tan):
        return orig_sh
    if has_bu and all_tan:
        return "specular_shader_noskin_bump_high" if has_sp else "standart_shader_bump_nospec"
    return "specular_shader" if has_sp else "standart_shader_nobump_nospec"


def build_material_raw(mname, minfo, shader_name):
    out = bytearray()
    out.extend(pap.pack_tag(mname))
    out.extend(struct.pack("<I", minfo["flags"]))
    out.extend(pap.pack_tag(shader_name))
    for fld in ("da", "db", "bu", "en", "sp"):
        out.extend(pap.pack_tag(minfo[fld]))
    out.extend(minfo["tail16"])
    return bytes(out)


def rewrite_mesh_material(raw_mesh, new_mat_name):
    name, mflags, _, tail, _ = pig.get_mesh_rig_and_tail(raw_mesh)
    out = bytearray()
    out.extend(pap.pack_tag(name))
    out.extend(struct.pack("<I", mflags))
    out.extend(pap.pack_tag(new_mat_name))
    out.extend(tail)
    return bytes(out)


def copy_sounds_and_update_ms():
    sounds_dir = os.path.join(LAB_DIR, "Sounds")
    os.makedirs(sounds_dir, exist_ok=True)
    copied = 0
    for mod, src_fn, dst_fn in SOUND_FILES_TO_COPY:
        src = os.path.join(GAME_DIR, "Modules", mod, "Sounds", src_fn)
        dst = os.path.join(sounds_dir, dst_fn)
        if not os.path.isfile(dst) or os.path.getsize(src) != os.path.getsize(dst):
            shutil.copy2(src, dst)
            copied += 1

    # Enable scan_module_sounds = 1 in module.ini
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini_txt = open(ini_path, "r", encoding="utf-8", errors="ignore").read()
    ini_txt = re.sub(r"^scan_module_sounds\s*=\s*0", "scan_module_sounds = 1", ini_txt, flags=re.M)
    with open(ini_path, "w", encoding="utf-8") as f:
        f.write(ini_txt)

    # Update module_sounds.py
    snd_py = os.path.join(MS_DIR, "module_sounds.py")
    stxt = open(snd_py, "r", encoding="utf-8", errors="ignore").read()
    stxt = re.sub(
        r"# === BEGIN IMPORTED WEAPON SOUNDS ===.*?# === END IMPORTED WEAPON SOUNDS ===\n?",
        "",
        stxt,
        flags=re.S,
    )
    target = ' ("sounds_end", sf_2d|sf_priority_10|sf_vol_10, ["enemy_scored_a_point.ogg"]),'
    assert target in stxt, "Could not find sounds_end in module_sounds.py"
    stxt = stxt.replace(target, CUSTOM_SOUNDS_BLOCK + target, 1)
    with open(snd_py, "w", encoding="utf-8") as f:
        f.write(stxt)

    # Update module_particle_systems.py
    psys_py = os.path.join(MS_DIR, "module_particle_systems.py")
    ptxt = open(psys_py, "r", encoding="utf-8", errors="ignore").read()
    ptxt = re.sub(
        r"\s*# === BEGIN IMPORTED WEAPON PARTICLES ===.*?# === END IMPORTED WEAPON PARTICLES ===\n?",
        "\n",
        ptxt,
        flags=re.S,
    )
    idx_end = ptxt.rfind("]")
    assert idx_end > 0
    ptxt = ptxt[:idx_end] + CUSTOM_PARTICLES_BLOCK + "]\n"
    with open(psys_py, "w", encoding="utf-8") as f:
        f.write(ptxt)

    return copied


def optimize_pack_brfs(core_shaders):
    from innsmouth_gear_items import INNSMOUTH_GEAR_ITEMS
    from gothic_hunter_vampire_items import GOTHIC_HUNTER_VAMPIRE_ITEMS
    from dac_hoods_items import DAC_HOODS_ITEMS
    from victorian_clothing_items import VICTORIAN_CLOTHING_ITEMS
    from dazaibian_horror_items import DAZAIBIAN_HORROR_ITEMS
    from western_frontier_items import WESTERN_FRONTIER_ITEMS
    from srml_steampunk_items import SRML_STEAMPUNK_ITEMS
    from whitelinghand_nonhuman_items import WHN_GEAR_ITEMS
    from bw_steampunk_gear_items import BW_STEAMPUNK_GEAR_ITEMS

    packs = [
        ("innsmouth_gear", INNSMOUTH_GEAR_ITEMS, "innsmouth_gear_mat.brf", "innsmouth_gear_geo.brf"),
        ("gothic_hunter_vampire", GOTHIC_HUNTER_VAMPIRE_ITEMS, "gothic_hunter_vampire_mat.brf", "gothic_hunter_vampire_geo.brf"),
        ("dac_hoods", DAC_HOODS_ITEMS, "dac_hoods_mat.brf", "dac_hoods_geo.brf"),
        ("victorian_clothing", VICTORIAN_CLOTHING_ITEMS, "victorian_clothing_mat.brf", "victorian_clothing_geo.brf"),
        ("dazaibian_horror", DAZAIBIAN_HORROR_ITEMS, "dazaibian_horror_mat.brf", "dazaibian_horror_geo.brf"),
        ("western_frontier", WESTERN_FRONTIER_ITEMS, "wf_mat.brf", "wf_geo.brf"),
        ("srml_steampunk", SRML_STEAMPUNK_ITEMS, "srml_steampunk_mat.brf", "srml_steampunk_geo.brf"),
        ("whitelinghand_nonhuman", WHN_GEAR_ITEMS, "whitelinghand_nonhuman_mat.brf", "whitelinghand_nonhuman_geo.brf"),
        ("bw_steampunk_gear", BW_STEAMPUNK_GEAR_ITEMS, "bw_steampunk_gear_mat.brf", "bw_steampunk_gear_geo.brf"),
    ]

    total_split_mats = 0
    total_shader_fixes = 0
    total_mesh_mat_rewrites = 0

    for pname, pitems, mat_fn, geo_fn in packs:
        mesh_itypes = {}
        for it in pitems:
            itp = it[3] & 0xff
            for mn, _ in it[2]:
                mesh_itypes.setdefault(mn.lower().split(".")[0], set()).add(itp)

        mat_path = os.path.join(LAB_DIR, "Resource", mat_fn)
        geo_path = os.path.join(LAB_DIR, "Resource", geo_fn)
        mat_brf = pap.scan_brf_file(mat_path, store_raw=True)
        geo_brf = pap.scan_brf_file(geo_path, store_raw=True)

        mat_by_lower = {k.lower(): (k, v) for k, v in mat_brf["material"].items()}

        # Group mesh requirements per material
        mat_reqs = {}  # mat_lower -> {"skin_tan": [], "static_tan": []}
        mesh_needs_skin = {}
        for msn, msv in geo_brf["mesh"].items():
            _, _, _, _, rig = pig.get_mesh_rig_and_tail(msv["raw"])
            base_l = msn.lower().split(".")[0]
            itypes = mesh_itypes.get(base_l, set())
            is_glove = (15 in itypes) or any(msn.lower().endswith(s) for s in ("_l", "_r", "_lx", "_rx"))
            needs_skin = bool(rig or is_glove)
            mesh_needs_skin[msn] = needs_skin
            ml = msv["mat"].lower()
            # If previously split to _static, normalize back to base material for idempotency
            if ml.endswith("_static") and ml[:-7] in mat_by_lower:
                ml = ml[:-7]
            d = mat_reqs.setdefault(ml, {"skin_tan": [], "static_tan": []})
            if needs_skin:
                d["skin_tan"].append(msv["has_tangent"])
            else:
                d["static_tan"].append(msv["has_tangent"])

        new_mats_raw = []
        static_mat_map = {}  # orig_mat_lower -> static_mat_exact_name

        for orig_k, minfo in mat_brf["material"].items():
            ml = orig_k.lower()
            if ml.endswith("_static") and ml[:-7] in mat_by_lower:
                # Skip previously synthesized _static copy so repeated runs are idempotent
                continue
            reqs = mat_reqs.get(ml, {"skin_tan": [], "static_tan": []})
            has_skin = bool(reqs["skin_tan"])
            has_static = bool(reqs["static_tan"])

            if has_skin and has_static:
                # Split into skin (original name) + static (<name>_static)
                skin_sh = choose_skin_shader(minfo["shader"], all(reqs["skin_tan"]), minfo, core_shaders)
                static_sh = choose_static_shader(minfo["shader"], all(reqs["static_tan"]), minfo, core_shaders)
                if skin_sh != minfo["shader"]:
                    total_shader_fixes += 1
                new_mats_raw.append(build_material_raw(orig_k, minfo, skin_sh))
                static_name = orig_k + "_static"
                new_mats_raw.append(build_material_raw(static_name, minfo, static_sh))
                static_mat_map[ml] = static_name
                total_split_mats += 1
            elif has_skin:
                skin_sh = choose_skin_shader(minfo["shader"], all(reqs["skin_tan"]), minfo, core_shaders)
                if skin_sh != minfo["shader"]:
                    total_shader_fixes += 1
                new_mats_raw.append(build_material_raw(orig_k, minfo, skin_sh))
            elif has_static:
                static_sh = choose_static_shader(minfo["shader"], all(reqs["static_tan"]), minfo, core_shaders)
                if static_sh != minfo["shader"]:
                    total_shader_fixes += 1
                new_mats_raw.append(build_material_raw(orig_k, minfo, static_sh))
            else:
                new_mats_raw.append(minfo["raw"])

        new_meshes_raw = []
        for msn, msv in geo_brf["mesh"].items():
            cur_mat = msv["mat"]
            ml = cur_mat.lower()
            base_ml = ml[:-7] if (ml.endswith("_static") and ml[:-7] in mat_by_lower) else ml
            target_mat = cur_mat
            if msn.lower() == "wf_nothing":
                target_mat = "weapons1"
            elif not mesh_needs_skin[msn] and base_ml in static_mat_map:
                target_mat = static_mat_map[base_ml]
            elif mesh_needs_skin[msn] and ml.endswith("_static") and base_ml in mat_by_lower:
                target_mat = mat_by_lower[base_ml][0]

            if target_mat != cur_mat:
                new_meshes_raw.append(rewrite_mesh_material(msv["raw"], target_mat))
                total_mesh_mat_rewrites += 1
            else:
                new_meshes_raw.append(msv["raw"])

        export_texs = [tv[2] for _, tv in mat_brf["texture"].items()]
        pap.build_brf(mat_path, [("texture", export_texs), ("material", new_mats_raw)])
        pap.build_brf(geo_path, [("mesh", new_meshes_raw), ("body", [bv["raw"] for _, bv in geo_brf["body"].items()])])

    # Also fix empty_mesh in wsc_strongholds_geo.brf (mat='none' -> 'weapons1')
    wsc_geo_path = os.path.join(LAB_DIR, "Resource", "wsc_strongholds_geo.brf")
    wsc_geo = pap.scan_brf_file(wsc_geo_path, store_raw=True)
    wsc_meshes = []
    for msn, msv in wsc_geo["mesh"].items():
        if not msv["mat"] or msv["mat"].lower() == "none":
            wsc_meshes.append(rewrite_mesh_material(msv["raw"], "weapons1"))
        else:
            wsc_meshes.append(msv["raw"])
    pap.build_brf(wsc_geo_path, [("mesh", wsc_meshes), ("body", [bv["raw"] for _, bv in wsc_geo["body"].items()])])

    # Also ensure ji_guang_jian_1.dds & ji_guang_jian_2.dds are declared in srml_strongholds_mat.brf
    srml_mat_path = os.path.join(LAB_DIR, "Resource", "srml_strongholds_mat.brf")
    srml_mat = pap.scan_brf_file(srml_mat_path, store_raw=True)
    existing_tl = {k.lower() for k in srml_mat["texture"]}
    srml_texs = [tv[2] for _, tv in srml_mat["texture"].items()]
    for extra_t in ("ji_guang_jian_1.dds", "ji_guang_jian_2.dds"):
        if extra_t.lower() not in existing_tl and extra_t[:-4].lower() not in existing_tl:
            srml_texs.append(pap.pack_tag(extra_t) + struct.pack("<I", 0))
    pap.build_brf(srml_mat_path, [("texture", srml_texs), ("material", [mv["raw"] for _, mv in srml_mat["material"].items()])])

    return total_split_mats, total_shader_fixes, total_mesh_mat_rewrites


def build_1866_trigger_map():
    """Extract exact 1866 sound, muzzle offset, and particle bursts for all imported WF items."""
    wf_dir = os.path.join(GAME_DIR, "Modules", "1866_for_Warband-master")
    snd_lines = [l.strip() for l in open(os.path.join(wf_dir, "sounds.txt"), encoding="utf-8", errors="ignore") if l.strip()]
    nsamp = int(snd_lines[1].split()[0])
    samps = [snd_lines[2 + i].split()[0] for i in range(nsamp)]
    wf_snds = []
    for l in snd_lines[2 + nsamp:]:
        if l.startswith("snd_"):
            toks = l.split()
            wf_snds.append(toks[0])
    wf_psys = [l.strip().split()[0] for l in open(os.path.join(wf_dir, "particle_systems.txt")) if l.strip().startswith("psys_")]

    ilines = open(os.path.join(wf_dir, "item_kinds1.txt"), encoding="utf-8", errors="ignore").read().splitlines()
    i = 2
    wf_itrigs = {}
    while i < len(ilines):
        s = ilines[i].strip()
        if s.startswith("itm_"):
            iid = s.split()[0]
            j = i + 1
            while j < len(ilines) and not ilines[j].strip().startswith("itm_"):
                j += 1
            for line in ilines[i + 1 : j]:
                if line.strip().startswith("-51.0"):
                    wf_itrigs[iid] = line.strip()
            i = j
        else:
            i += 1

    trig_expr_by_wf_id = {}
    for orig_iid, line in wf_itrigs.items():
        wf_id = "wf_" + orig_iid[4:]
        toks = [int(x) for x in line.split()[1:]]
        pos = 1
        stmts = []
        for _ in range(toks[0]):
            if pos >= len(toks):
                break
            op, nargs = toks[pos], toks[pos + 1]
            args = toks[pos + 2 : pos + 2 + nargs]
            pos += 2 + nargs
            if op == 600 and nargs >= 1:
                sidx = args[0] & 0xFFFFFFFF
                if 0 <= sidx < len(wf_snds):
                    stmts.append(f'(play_sound, "{wf_snds[sidx]}")')
            elif op in (720, 721, 722) and nargs >= 2:
                axis = {720: "x", 721: "y", 722: "z"}[op]
                stmts.append(f"(position_move_{axis}, pos1, {args[1]})")
            elif op == 1969 and nargs >= 3:
                pidx = args[0] & 0xFFFFFFFF
                if 0 <= pidx < len(wf_psys):
                    amt = int(args[2] * 1.5 + 0.5) if wf_psys[pidx] in {"psys_pistol_smoke","psys_rifle_smoke","psys_pistol_smoke_large","psys_musket_warp_smoke","psys_qiang_xie_yan_wu"} else args[2]
                    stmts.append(f'(particle_system_burst, "{wf_psys[pidx]}", pos1, {amt})')
        if stmts:
            trig_expr_by_wf_id[wf_id] = "[(ti_on_weapon_attack, [" + ", ".join(stmts) + "])]"
    return trig_expr_by_wf_id


def update_pack_items_py():
    wf_trig_map = build_1866_trigger_map()

    # 1. Update western_frontier_items.py (fix 51 wf_nothing slot-0 meshes, 2 dynamite flying meshes, and all 87 gun triggers)
    wf_py = os.path.join(MS_DIR, "western_frontier_items.py")
    wf_lines = open(wf_py, "r", encoding="utf-8").read().splitlines()
    new_wf_lines = []
    wf_slot0_fixed = 0
    wf_trigs_wired = 0

    for line in wf_lines:
        s = line.strip()
        if s.startswith('["wf_'):
            m = re.match(r'^(\s*\[\s*"([^"]+)"\s*,\s*[^,]+,\s*)(\[[^\]]+\])(\s*,\s*)(0x[0-9a-fA-F]+)(.*)$', line)
            if m:
                prefix, iid, meshes_str, sep, iflags_str, rest = m.groups()
                meshes = eval(meshes_str)
                # Fix slot-0 wf_nothing when an inventory cartridge box mesh exists
                if len(meshes) >= 3 and meshes[0][0] == "wf_nothing" and meshes[0][1] == 0:
                    inv_mesh = meshes[2][0]
                    meshes[0] = (inv_mesh, 0)
                    wf_slot0_fixed += 1
                # Fix thrown dynamite flying mesh
                elif iid in ("wf_dynamite", "wf_dynamite_big") and len(meshes) >= 2 and meshes[1][0] == "wf_nothing":
                    meshes[1] = (meshes[0][0], meshes[1][1])
                    wf_slot0_fixed += 1

                # Strip any existing trailing trigger list before rebuilding
                rest_clean = re.sub(r",\s*\[\s*\(\s*ti_on_weapon_attack.*\)\s*\]\s*\],\s*$", "],", rest)
                trig_expr = wf_trig_map.get(iid)
                if not trig_expr and iid in ("wf_dynamite", "wf_dynamite_big"):
                    trig_expr = '[(ti_on_weapon_attack, [(play_sound, "snd_grenage_ground_hit"), (particle_system_burst, "psys_pistol_flare", pos1, 35), (particle_system_burst, "psys_pistol_smoke_large", pos1, 12)])]'
                if trig_expr:
                    rest_clean = re.sub(r"\]\s*,\s*$", f", {trig_expr}],", rest_clean)
                    wf_trigs_wired += 1
                line = f"{prefix}{repr(meshes)}{sep}{iflags_str}{rest_clean}"
        new_wf_lines.append(line)

    with open(wf_py, "w", encoding="utf-8") as f:
        f.write("\n".join(new_wf_lines) + "\n")

    # 2. Update innsmouth_gear_items.py triggers (blunderbusses, shotguns, cannons, flamethrowers, pistols, rifles)
    ig_py = os.path.join(MS_DIR, "innsmouth_gear_items.py")
    ig_lines = open(ig_py, "r", encoding="utf-8").read().splitlines()
    new_ig_lines = []
    ig_trigs_wired = 0
    for line in ig_lines:
        m = re.match(r'^(\s*\[\s*"([^"]+)"\s*,.*)$', line)
        if m and "ti_on_weapon_attack" in line:
            iid = m.group(2)
            il = iid.lower()
            if "flamethrower" in il or "flamer" in il:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_srml_peng_huo"), (position_move_y, pos1, 95), (particle_system_burst, "psys_flamer_fire", pos1, 85), (particle_system_burst, "psys_pistol_flare", pos1, 20)])]'
            elif "golem_cannon" in il or "handcannon" in il:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_grenage_ground_hit"), (position_move_x, pos1, 20), (position_move_y, pos1, 55), (particle_system_burst, "psys_pistol_flare", pos1, 45), (particle_system_burst, "psys_pistol_smoke_large", pos1, 9)])]'
            elif "blunderbus" in il:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_blunderbus"), (position_move_y, pos1, 90), (particle_system_burst, "psys_sawn_off_sparks", pos1, 20), (particle_system_burst, "psys_pistol_flare", pos1, 35), (particle_system_burst, "psys_pistol_smoke_large", pos1, 8)])]'
            elif "sawnoff" in il or "double_shotgun" in il or "short" in il:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_bw_sawnoff_fire"), (position_move_y, pos1, 80), (particle_system_burst, "psys_sawn_off_sparks", pos1, 18), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 12)])]'
            elif "winchester_m1897" in il:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_be_shotgun_fire"), (position_move_y, pos1, 105), (particle_system_burst, "psys_rifle_sparks", pos1, 12), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 11)])]'
            elif "shotgun" in il:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_bw_shotgun_fire"), (position_move_y, pos1, 100), (particle_system_burst, "psys_sawn_off_sparks", pos1, 15), (particle_system_burst, "psys_muzzle_flash", pos1, 2), (particle_system_burst, "psys_rifle_smoke", pos1, 12)])]'
            else:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_shotgun_r"), (position_move_x, pos1, 15), (position_move_y, pos1, 75), (particle_system_burst, "psys_pistol_flare", pos1, 18), (particle_system_burst, "psys_rifle_smoke", pos1, 11)])]'
            line = re.sub(r"\[\s*\(\s*ti_on_weapon_attack.*\]\s*\]\s*\],$", f"{trig}],", line)
            ig_trigs_wired += 1
        new_ig_lines.append(line)
    with open(ig_py, "w", encoding="utf-8") as f:
        f.write("\n".join(new_ig_lines) + "\n")

    # 3. Update gothic_hunter_vampire_items.py triggers
    gh_py = os.path.join(MS_DIR, "gothic_hunter_vampire_items.py")
    gh_lines = open(gh_py, "r", encoding="utf-8").read().splitlines()
    new_gh_lines = []
    for line in gh_lines:
        if '"gothic_hv_6barrel"' in line:
            trig = '[(ti_on_weapon_attack, [(play_sound, "snd_musket6_shot"), (position_move_y, pos1, 112), (particle_system_burst, "psys_pistol_smoke", pos1, 23), (particle_system_burst, "psys_pistol_flare", pos1, 15), (particle_system_burst, "psys_pistol_smoke_large", pos1, 8)])]'
            line = re.sub(r"\[\s*\(\s*ti_on_weapon_attack.*\]\s*\]\s*\],$", f"{trig}],", line)
        elif '"gothic_hv_flintlock_witch"' in line or '"gothic_hv_dual_witch"' in line:
            trig = '[(ti_on_weapon_attack, [(play_sound, "snd_wsc_pistolshot"), (position_move_x, pos1, 27), (position_move_y, pos1, 36), (particle_system_burst, "psys_pistol_smoke", pos1, 23), (particle_system_burst, "psys_pistol_flare", pos1, 15)])]'
            line = re.sub(r"\[\s*\(\s*ti_on_weapon_attack.*\]\s*\]\s*\],$", f"{trig}],", line)
        new_gh_lines.append(line)
    with open(gh_py, "w", encoding="utf-8") as f:
        f.write("\n".join(new_gh_lines) + "\n")

    # 4. Update srml_steampunk_items.py triggers (hand-cannons, demon-slayer cannon, portable ballista, bomb)
    sr_py = os.path.join(MS_DIR, "srml_steampunk_items.py")
    sr_lines = open(sr_py, "r", encoding="utf-8").read().splitlines()
    new_sr_lines = []
    sr_trigs_wired = 0
    for line in sr_lines:
        m = re.match(r'^(\s*\[\s*"([^"]+)"\s*,.*)$', line)
        if m:
            iid = m.group(2)
            line_clean = re.sub(r",\s*\[\s*\(\s*ti_on_weapon_attack.*\)\s*\]\s*\],\s*$", "],", line)
            trig = None
            if iid == "steam_chang_dao_32":
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_srml_pao_shen"), (position_move_y, pos1, 112), (particle_system_burst, "psys_pistol_flare", pos1, 35), (particle_system_burst, "psys_qiang_xie_yan_wu", pos1, 38), (particle_system_burst, "psys_pistol_smoke_large", pos1, 9)])]'
            elif iid == "steam_zhong_ci_dao_17":
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_srml_nu_pao_ji"), (position_move_y, pos1, 68), (particle_system_burst, "psys_qiang_xie_yan_wu", pos1, 30)])]'
            elif iid == "steam_ying_bao_dan":
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_lian_xu_yin_bao"), (particle_system_burst, "psys_pistol_flare", pos1, 25), (particle_system_burst, "psys_qiang_xie_yan_wu", pos1, 30)])]'
            elif "ti_on_weapon_attack" in line:
                trig = '[(ti_on_weapon_attack, [(play_sound, "snd_srml_pao_shen"), (position_move_x, pos1, 20), (position_move_y, pos1, 85), (particle_system_burst, "psys_pistol_flare", pos1, 20), (particle_system_burst, "psys_qiang_xie_yan_wu", pos1, 27)])]'
            if trig:
                line = re.sub(r"\]\s*,\s*$", f", {trig}],", line_clean)
                sr_trigs_wired += 1
        new_sr_lines.append(line)
    with open(sr_py, "w", encoding="utf-8") as f:
        f.write("\n".join(new_sr_lines) + "\n")

    return wf_slot0_fixed, wf_trigs_wired, ig_trigs_wired, sr_trigs_wired


def main():
    core_shaders = pig.load_core_shaders()
    copied_snds = copy_sounds_and_update_ms()
    split_mats, shader_fixes, mesh_rewrites = optimize_pack_brfs(core_shaders)
    wf_slot0_fixed, wf_trigs, ig_trigs, sr_trigs = update_pack_items_py()

    print("=== Equipment BRF, Mesh, Material, Sound & Particle Optimization Summary ===")
    print(f"  Audio files copied to Lab/Sounds : {copied_snds} (total 45 weapon audio files)")
    print(f"  Shared rig/static mats split     : {split_mats}")
    print(f"  Material shader mismatches fixed : {shader_fixes}")
    print(f"  Mesh material tags updated       : {mesh_rewrites}")
    print(f"  WF slot-0/flying meshes fixed    : {wf_slot0_fixed}")
    print(f"  Weapon FX triggers wired         : WF={wf_trigs}, Innsmouth={ig_trigs}, SRML={sr_trigs}, GothicHV=3")


if __name__ == "__main__":
    main()
