from pathlib import Path
#!/usr/bin/env python3
"""
Phase 1 (K3 Fac_Kingdom_3): Pack Weird-West & Ironclad Marshal assets for SnS_remake.

Creates:
  - Resource/khergit_west_mat.brf & Resource/khergit_west_geo.brf
    * kherg_sheriff_helm (from SolidAndShadeWB solidandshade.brf SheriffHelm + Sheriff.dds)
    * kherg_sapper_armour (+ .1) & kherg_trench_armour (+ .1) (from Barbed Wire armour_other.brf)
    * kherg_rusty_bandit_armour (+ .lod1..4) & kherg_burnt_bandit_armour (+ .lod1..4)
      (from Barbed Wire armour_outlaws.brf)
  - Textures/kherg_*.dds (lowercase Linux-safe names with mipmaps)
  - module_system/khergit_west_items.py:
    * Rebalanced Western hats, bandanas, dusters, coats, boots (with itp_attach_armature!)
    * Converted Winchester/Henry/Spencer/Sharps/8-Gauge Shotguns -> itp_type_musket (wp_firearm)
    * M1897 & Handcannon shotguns, 12-shot rapid Golden Dual-Holster Revolvers
    * Real AoE ti_on_missile_hit Black Powder Dynamite & Heavy Bundle calling script_kherg_create_explosion
  - Registers resources in module.ini and wires KHERGIT_WEST_ITEMS into module_system/module_items.py
"""
import colorsys
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

LAB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BW_ZIP = "${GAME_ROOT:-.}/download/Barbed_Wire.1.zip"
M1860_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/1860s Old America 1.5"
MVE_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/Victorian Era 0.7"
MWOV_DIR = str(Path(__file__).resolve().parent.parent.parent.parent) + "/Modules/World of Vasnar"
MS_DIR = os.path.join(LAB_DIR, "module_system")
RES_DIR = os.path.join(LAB_DIR, "Resource")
TEX_DIR = os.path.join(LAB_DIR, "Textures")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
sys.path.insert(0, str(Path.home() / "Downloads"))

import pack_acw_ports as acw
import pack_vaegir_whiteguard_gear as vwg
import blender_warband_sco as bws

from PIL import Image


def rename_mesh_blob(raw_mesh: bytes, old_name: str, new_name: str, mat_remap: dict) -> bytes:
    """Rebuild mesh header with new_name and remapped material name while keeping flags/tail intact."""
    r = bws._R(raw_mesh)
    _name = r.tag()
    mflags = r.u32()
    mat = r.tag()
    tail = raw_mesh[r.o:]
    new_mat = mat_remap.get(mat, mat)
    pos_cnt, vtx_cnt, tri_cnt, fixed_tail, uw_fixed = vwg.parse_mesh_counts_and_fix_weights(mflags, tail)
    assert pos_cnt > 0 and vtx_cnt > 0 and tri_cnt > 0, f"Degenerate mesh {old_name}: {pos_cnt},{vtx_cnt},{tri_cnt}"
    if uw_fixed > 0:
        print(f"  [KHERG/WEST] Fixed {uw_fixed} unweighted vertices on {new_name}")
    return acw.pack_tag(new_name) + struct.pack("<I", mflags) + acw.pack_tag(new_mat) + fixed_tail


def ensure_dds_in_textures(src_dirs, zf_info, stem_or_file: str, out_stem: str) -> str:
    """Locate DDS in src_dirs or zip archive, save as Textures/<out_stem>.dds."""
    target_lower = (stem_or_file[:-4] if stem_or_file.lower().endswith(".dds") else stem_or_file).lower() + ".dds"
    out_path = os.path.join(TEX_DIR, f"{out_stem}.dds")
    for d in src_dirs:
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.lower() == target_lower:
                    shutil.copy2(os.path.join(d, fn), out_path)
                    return out_stem
    if zf_info is not None:
        zf, zmap = zf_info
        if target_lower in zmap:
            with open(out_path, "wb") as f:
                f.write(zf.read(zmap[target_lower]))
            return out_stem
    raise AssertionError(f"Missing source DDS for {stem_or_file}")


def build_tex_blob(tex_name: str, flags: int = 0) -> bytes:
    return acw.pack_tag(tex_name) + struct.pack("<I", flags)


def build_mat_blob(mat_name: str, flags: int, shader: str, da: str, db: str, bu: str, en: str, sp: str, tail16: bytes) -> bytes:
    return (
        acw.pack_tag(mat_name)
        + struct.pack("<I", flags)
        + acw.pack_tag(shader)
        + acw.pack_tag(da)
        + acw.pack_tag(db)
        + acw.pack_tag(bu)
        + acw.pack_tag(en)
        + acw.pack_tag(sp)
        + tail16
    )


def ensure_pot_and_mipmaps(dds_path: str):
    """Ensure DDS texture has PoT dimensions and full mipmap chain (OpenGL safe)."""
    with open(dds_path, "rb") as f:
        hdr = f.read(128)
    if len(hdr) < 128 or hdr[:4] != b"DDS ":
        return
    h, w = struct.unpack_from("<II", hdr, 12)
    mips = struct.unpack_from("<I", hdr, 28)[0]
    pot_w = 1 << (w - 1).bit_length() if w > 0 else 64
    pot_h = 1 << (h - 1).bit_length() if h > 0 else 64
    if pot_w > 2048:
        pot_w = 2048
    if pot_h > 2048:
        pot_h = 2048
    if max(w, h) >= 64 and (mips <= 1 or pot_w != w or pot_h != h):
        tmp_out = dds_path + ".tmp.dds"
        cmd = ["magick", dds_path]
        if pot_w != w or pot_h != h:
            cmd += ["-resize", f"{pot_w}x{pot_h}!"]
        cmd += ["-define", "dds:compression=dxt5", "-define", "dds:mipmaps=10", tmp_out]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.move(tmp_out, dds_path)


def recolor_dds_hue(src_dds: str, out_stem: str, pred_fn, new_hue_deg: float, sat_mul: float = 1.0, val_mul: float = 1.0) -> str:
    """Shift hue selectively on matching pixels of src_dds and export mipmapped DXT5 DDS."""
    im = Image.open(src_dds).convert("RGBA")
    px = im.load()
    w, h = im.size
    target_h = (new_hue_deg % 360.0) / 360.0
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if pred_fn(r, g, b, a):
                rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
                _, s, v = colorsys.rgb_to_hsv(rf, gf, bf)
                ns = max(0.0, min(1.0, s * sat_mul))
                nv = max(0.0, min(1.0, v * val_mul))
                nr, ng, nb = colorsys.hsv_to_rgb(target_h, ns, nv)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    out_dds = os.path.join(TEX_DIR, f"{out_stem}.dds")
    tmp_png = os.path.join(TEX_DIR, f"_{out_stem}_tmp.png")
    im.save(tmp_png)
    subprocess.run(
        ["magick", tmp_png, "-define", "dds:compression=dxt5", "-define", "dds:mipmaps=10", out_dds],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    os.remove(tmp_png)
    return out_stem


def extract_mesh_tree(src_dict: dict, old_base: str, new_base: str, mat_remap: dict, skip_suffixes=()) -> list:
    """Extract base mesh + all matching submeshes & LODs (filtering skip_suffixes like '.1', '.2')."""
    out = []
    assert old_base in src_dict, f"Missing base mesh {old_base}"
    candidates = sorted(
        k for k in src_dict
        if k == old_base or k.startswith(old_base + ".")
    )
    for old_n in candidates:
        suffix = old_n[len(old_base):]
        base_no_lod = suffix
        for lod_tag in (".lod1", ".lod2", ".lod3", ".lod4"):
            base_no_lod = base_no_lod.replace(lod_tag, "")
        if base_no_lod in skip_suffixes or suffix in skip_suffixes:
            continue
        new_n = new_base + suffix
        out.append(rename_mesh_blob(src_dict[old_n]["raw"], old_n, new_n, mat_remap))
    return out


def pack_brf_assets():
    os.makedirs(RES_DIR, exist_ok=True)
    os.makedirs(TEX_DIR, exist_ok=True)
    core_shaders = vwg.load_core_shaders()
    m1860_tex_dir = os.path.join(M1860_DIR, "Textures")
    mve_tex_dir = os.path.join(MVE_DIR, "Textures")
    mwov_tex_dir = os.path.join(MWOV_DIR, "Textures")

    # Purge obsolete skull hat, armless purple cuirass, and medieval plate armor4 textures
    for old_tex in [
        "kherg_sheriff_hat.dds",
        "kherg_sapper1.dds", "kherg_pikeman_n.dds", "kherg_pikeman_s.dds",
        "kherg_german_pike.dds", "kherg_german_pike2.dds", "kherg_german_pike_n.dds", "kherg_german_pike_s.dds",
        "kherg_reytar.dds", "kherg_reytar_n.dds", "kherg_reytar_s.dds",
        "kherg_armor4.dds", "kherg_armor4rusty.dds", "kherg_armor4burnt.dds", "kherg_armor4_n.dds", "kherg_armor4_s.dds",
    ]:
        p = os.path.join(TEX_DIR, old_tex)
        if os.path.exists(p):
            os.remove(p)

    with tempfile.TemporaryDirectory() as tmpd:
        # Textures to copy/normalize as lowercase kherg_* (100% Weird-West + Native + Phase 2 Hero/Lady/Gatling assets)
        tex_jobs = [
            ([m1860_tex_dir], None, "sheriff_outfit_a.dds", "kherg_sheriff_outfit"),
            ([m1860_tex_dir], None, "sheriff_outfit_a_norm.dds", "kherg_sheriff_outfit_n"),
            ([m1860_tex_dir], None, "sheriff_outfit_a_spec.dds", "kherg_sheriff_outfit_s"),
            # Native American (Scheme A) assets from 1860s Old America
            ([m1860_tex_dir], None, "western_scifi_more2.dds", "kherg_ind_boneplate_br"),
            ([m1860_tex_dir], None, "western_scifi_more2_normalmap.dds", "kherg_ind_boneplate_br_n"),
            ([m1860_tex_dir], None, "western_scifi_more2_specular.dds", "kherg_ind_boneplate_br_s"),
            ([m1860_tex_dir], None, "western_scifi_more4.dds", "kherg_ind_boneplate_bk"),
            ([m1860_tex_dir], None, "western_scifi_more4_normalmap.dds", "kherg_ind_boneplate_bk_n"),
            ([m1860_tex_dir], None, "western_scifi_more4_specular.dds", "kherg_ind_boneplate_bk_s"),
            ([m1860_tex_dir], None, "chief_outfit.dds", "kherg_ind_chief"),
            ([m1860_tex_dir], None, "chief_outfit_normalmap.dds", "kherg_ind_chief_n"),
            ([m1860_tex_dir], None, "chief_outfit_specular.dds", "kherg_ind_chief_s"),
            ([m1860_tex_dir], None, "mokasin.dds", "kherg_ind_mokasin"),
            ([m1860_tex_dir], None, "mokasin_norm.dds", "kherg_ind_mokasin_n"),
            ([m1860_tex_dir], None, "mokasin_spec.dds", "kherg_ind_mokasin_s"),
            ([m1860_tex_dir], None, "hair_fighter_red.dds", "kherg_ind_hair_red"),
            ([m1860_tex_dir], None, "hair_fighter.dds", "kherg_ind_hair_br"),
            ([m1860_tex_dir], None, "hair_fighter_bumpmap.dds", "kherg_ind_hair_n"),
            ([m1860_tex_dir], None, "hair_fighter_specular.dds", "kherg_ind_hair_s"),
            ([m1860_tex_dir], None, "hair_black.dds", "kherg_ind_hair_blk"),
            ([m1860_tex_dir], None, "indianhead.dds", "kherg_ind_featherhead"),
            ([m1860_tex_dir], None, "indianhead_normalmap.dds", "kherg_ind_featherhead_n"),
            ([m1860_tex_dir], None, "indian_weapon_a.dds", "kherg_ind_weapon_a"),
            ([m1860_tex_dir], None, "indian_weapon_a_norm.dds", "kherg_ind_weapon_a_n"),
            ([m1860_tex_dir], None, "indian_weapon_a_spec.dds", "kherg_ind_weapon_a_s"),
            ([m1860_tex_dir], None, "indian_missiles.dds", "kherg_ind_missiles"),
            ([m1860_tex_dir], None, "indian_missiles_norm.dds", "kherg_ind_missiles_n"),
            ([m1860_tex_dir], None, "indian_missiles_spec.dds", "kherg_ind_missiles_s"),
            ([m1860_tex_dir], None, "gunclub2.dds", "kherg_ind_gunclub"),
            ([m1860_tex_dir], None, "1866_indian_weapons_a.dds", "kherg_ind_tomahawk"),
            # ---- Phase 2: Handheld Gatling Gun (World of Vasnar) ----
            ([mwov_tex_dir], None, "gatling.dds", "kherg_gatling"),
            ([mwov_tex_dir], None, "gatling_n.dds", "kherg_gatling_n"),
            ([mwov_tex_dir], None, "gatling_s.dds", "kherg_gatling_s"),
            # ---- Phase 2: Native American Warlord Headdresses & Warhorses ----
            ([m1860_tex_dir], None, "it_crown.dds", "kherg_ind_crown"),
            ([m1860_tex_dir], None, "it_crown_normalmap.dds", "kherg_ind_crown_n"),
            ([m1860_tex_dir], None, "it_chief_crown.dds", "kherg_ind_chiefcrown"),
            ([m1860_tex_dir], None, "it_chief_crown_normalmap.dds", "kherg_ind_chiefcrown_n"),
            ([m1860_tex_dir], None, "steppepony_paint.dds", "kherg_ind_painthorse"),
            ([m1860_tex_dir], None, "steppehorseNM.dds", "kherg_ind_painthorse_n"),
            ([m1860_tex_dir], None, "native_horse_c.dds", "kherg_ind_mustang"),
            ([m1860_tex_dir], None, "native_horse_dNM.dds", "kherg_ind_mustang_n"),
            ([m1860_tex_dir], None, "feathers.dds", "kherg_ind_feathers"),
            ([m1860_tex_dir], None, "BL_boarfur.dds", "kherg_boarfur"),
            ([m1860_tex_dir], None, "BL_boarfur_normal.dds", "kherg_boarfur_n"),
            ([m1860_tex_dir], None, "BL_boarfur_specular.dds", "kherg_boarfur_s"),
            # ---- Phase 2: Frontier Marshal / Rail-Baron Coats & Hats (1860s Old America) ----
            ([m1860_tex_dir], None, "sheriff_a.dds", "kherg_hero_marshal"),
            ([m1860_tex_dir], None, "frock_Plaid.dds", "kherg_hero_frock_plaid"),
            ([m1860_tex_dir], None, "frock.dds", "kherg_hero_frock"),
            ([m1860_tex_dir], None, "frockNM.dds", "kherg_hero_frock_n"),
            ([m1860_tex_dir], None, "waistcoat_black.dds", "kherg_hero_waistcoat_blk"),
            ([m1860_tex_dir], None, "waistcoat_custom_3.dds", "kherg_hero_waistcoat_brn"),
            ([m1860_tex_dir], None, "waistcoat_custom_4.dds", "kherg_hero_waistcoat_gry"),
            ([m1860_tex_dir], None, "waistcoat_custom_normalmap.dds", "kherg_hero_waistcoat_n"),
            ([m1860_tex_dir], None, "waistcoat_b.dds", "kherg_hero_vestcoat_blk"),
            ([m1860_tex_dir], None, "waistcoat_b_2.dds", "kherg_hero_vestcoat_brn"),
            ([m1860_tex_dir], None, "waistcoat_c.dds", "kherg_hero_vestcoat_tan"),
            ([m1860_tex_dir], None, "cowboy_TEX.dds", "kherg_hero_cowboy_a"),
            ([m1860_tex_dir], None, "cowboy_TEX_normalmap.dds", "kherg_hero_cowboy_a_n"),
            ([m1860_tex_dir], None, "cowboy_TEX2.dds", "kherg_hero_cowboy_b"),
            ([m1860_tex_dir], None, "cowboy_TEX2_normalmap.dds", "kherg_hero_cowboy_b_n"),
            ([m1860_tex_dir], None, "cowboy_TEX3.dds", "kherg_hero_cowboy_c"),
            ([m1860_tex_dir], None, "cowboy_TEX3_normalmap.dds", "kherg_hero_cowboy_c_n"),
            ([m1860_tex_dir], None, "cowboy_TEX4.dds", "kherg_hero_cowboy_d"),
            ([m1860_tex_dir], None, "cowboy_TEX4_normalmap.dds", "kherg_hero_cowboy_d_n"),
            ([m1860_tex_dir], None, "cowboy_TEX5.dds", "kherg_hero_cowboy_e"),
            ([m1860_tex_dir], None, "cowboy_TEX5_normalmap.dds", "kherg_hero_cowboy_e_n"),
            ([m1860_tex_dir], None, "cowboy_grey.dds", "kherg_hat_grey_man"),
            ([m1860_tex_dir], None, "cowboy_hat.dds", "kherg_hat_brn_man"),
            ([m1860_tex_dir], None, "cowboy_hat_new.dds", "kherg_hat_blk_man"),
            ([m1860_tex_dir], None, "felt_hat_black.dds", "kherg_felt_blk"),
            ([m1860_tex_dir], None, "felt_hat_black_norm.dds", "kherg_felt_blk_n"),
            ([m1860_tex_dir], None, "ym_hats.dds", "kherg_ym_hats"),
            ([m1860_tex_dir], None, "undertaker_hat_texture.dds", "kherg_undertaker_hat"),
            ([m1860_tex_dir], None, "campaign_hat_a.dds", "kherg_campaign_brn"),
            ([m1860_tex_dir], None, "campaign_hat_c.dds", "kherg_campaign_gry"),
            ([m1860_tex_dir], None, "campaign_hat_d.dds", "kherg_campaign_blk"),
            ([m1860_tex_dir], None, "melee_weapons.dds", "kherg_sabre_melee"),
            # ---- Phase 2: Ladies & Female Town NPC Dresses & Hats (1860s + VE unused) ----
            ([m1860_tex_dir], None, "colonial_red_dress.dds", "kherg_dress_col_crimson"),
            ([m1860_tex_dir], None, "colonial_red_dress_norm.dds", "kherg_dress_col_n"),
            ([m1860_tex_dir], None, "colonial_blue_dress.dds", "kherg_dress_col_navy"),
            ([m1860_tex_dir], None, "colonial_purple_dress_norm.dds", "kherg_dress_col_navy_n"),
            ([m1860_tex_dir], None, "f_costume_a.dds", "kherg_dress_ranch_tan"),
            ([m1860_tex_dir], None, "f_costume_b.dds", "kherg_dress_ranch_plaid"),
            ([m1860_tex_dir], None, "nz.dds", "kherg_dress_outlaw_denim"),
            ([m1860_tex_dir], None, "female_indian_dress.dds", "kherg_dress_ind_white"),
            ([m1860_tex_dir], None, "female_indian_dress_norm.dds", "kherg_dress_ind_white_n"),
            ([m1860_tex_dir], None, "female_indian_dress_2.dds", "kherg_dress_ind_buff"),
            ([m1860_tex_dir], None, "female_indian_dress_2_norm.dds", "kherg_dress_ind_buff_n"),
            ([mve_tex_dir], None, "1700_women_dress_b.dds", "kherg_dress_court_sapphire"),
            ([mve_tex_dir], None, "1700_women_dress_c.dds", "kherg_dress_court_amber"),
            ([mve_tex_dir], None, "1700_women_dress_d.dds", "kherg_dress_court_teal"),
            ([mve_tex_dir], None, "1700_women_dress_a_normalmap.dds", "kherg_dress_court_n"),
            ([mve_tex_dir], None, "City_Dress_C_Grey.dds", "kherg_dress_urban_ivory"),
            ([mve_tex_dir], None, "City_Dress_C_n.dds", "kherg_dress_urban_n"),
            ([mve_tex_dir], None, "City_Dress_A_Green.dds", "kherg_dress_urban_sage"),
            ([mve_tex_dir], None, "Folk_Women_Costume_B.dds", "kherg_dress_rural_olive"),
            ([mve_tex_dir], None, "Folk_Women_Costume_B_n.dds", "kherg_dress_rural_olive_n"),
            ([mve_tex_dir], None, "Folk_Women_Costume_A.dds", "kherg_dress_rural_slate"),
            ([mve_tex_dir], None, "Folk_Women_Costume_A_n.dds", "kherg_dress_rural_slate_n"),
            ([mve_tex_dir], None, "City_Women_Hat.dds", "kherg_lady_hat_cream"),
            ([mve_tex_dir], None, "City_Women_Hat_n.dds", "kherg_lady_hat_n"),
        ]
        tex_blobs = []
        for dirs, zinfo, src_name, out_stem in tex_jobs:
            ensure_dds_in_textures(dirs, zinfo, src_name, out_stem)
            ensure_pot_and_mipmaps(os.path.join(TEX_DIR, f"{out_stem}.dds"))
            tex_blobs.append(build_tex_blob(f"{out_stem}.dds", 0))

        # Selective-hue Pillow recolors for Lady Dress & Hat diversity (protect peach skin r>140!)
        recolors = [
            (os.path.join(TEX_DIR, "kherg_dress_col_crimson.dds"), "kherg_dress_col_emerald",
             lambda r, g, b, a: (r < 145 and r > g + 15 and r > b + 15), 148.0, 0.88, 0.98),
            (os.path.join(TEX_DIR, "kherg_dress_col_crimson.dds"), "kherg_dress_col_plum",
             lambda r, g, b, a: (r < 145 and r > g + 15 and r > b + 15), 292.0, 0.78, 0.95),
            (os.path.join(TEX_DIR, "kherg_dress_col_crimson.dds"), "kherg_dress_col_ochre",
             lambda r, g, b, a: (r < 145 and r > g + 15 and r > b + 15), 38.0, 0.88, 1.35),
            (os.path.join(TEX_DIR, "kherg_dress_court_teal.dds"), "kherg_dress_court_ruby",
             lambda r, g, b, a: (b > r + 25 or g > r + 25), 348.0, 0.90, 0.95),
            (os.path.join(TEX_DIR, "kherg_dress_court_teal.dds"), "kherg_dress_court_violet",
             lambda r, g, b, a: (b > r + 25 or g > r + 25), 268.0, 0.85, 0.92),
            (os.path.join(TEX_DIR, "kherg_dress_rural_slate.dds"), "kherg_dress_rural_burgundy",
             lambda r, g, b, a: (b > r + 10 and r < 115), 348.0, 1.15, 1.05),
            (os.path.join(TEX_DIR, "kherg_lady_hat_cream.dds"), "kherg_lady_hat_crimson",
             lambda r, g, b, a: (b > r + 15 and g > r + 15), 352.0, 1.25, 0.92),
            (os.path.join(TEX_DIR, "kherg_lady_hat_cream.dds"), "kherg_lady_hat_navy",
             lambda r, g, b, a: (b > r + 15 and g > r + 15), 218.0, 1.15, 0.85),
        ]
        for src_p, out_stem, pred, hue_d, smul, vmul in recolors:
            recolor_dds_hue(src_p, out_stem, pred, hue_d, smul, vmul)
            tex_blobs.append(build_tex_blob(f"{out_stem}.dds", 0))

        # IMPORTANT: Warband BRF material 4-float layout is (spec_coef, R, G, B) NOT (R, G, B, coef)!
        sheriff_tail = struct.pack("<ffff", 15.0, 2.0, 2.0, 2.0)
        ind_skin_tail = struct.pack("<ffff", 10.0, 1.0, 1.0, 1.0)
        ind_cloth_tail = struct.pack("<ffff", 8.0, 0.5, 0.5, 0.5)
        ind_wpn_tail = struct.pack("<ffff", 18.0, 1.5, 1.5, 1.5)
        nospec_tail = struct.pack("<ffff", 0.0, 1.0, 1.0, 1.0)
        hero_tail = struct.pack("<ffff", 12.0, 1.0, 1.0, 1.0)
        gatling_tail = struct.pack("<ffff", 18.0, 1.5, 1.5, 1.5)
        sabre_tail = struct.pack("<ffff", 20.0, 2.0, 2.0, 2.0)
        hat_tail = struct.pack("<ffff", 0.0, 0.65, 0.65, 0.65)

        mat_specs = [
            ("kherg_sheriff_outfit_mat", 0x720, "specular_shader_skin_bump_high", "kherg_sheriff_outfit", "none", "kherg_sheriff_outfit_n", "none", "kherg_sheriff_outfit_s", sheriff_tail),
            ("kherg_ind_boneplate_br_mat", 0x720, "specular_shader_skin_bump_high", "kherg_ind_boneplate_br", "none", "kherg_ind_boneplate_br_n", "none", "kherg_ind_boneplate_br_s", ind_skin_tail),
            ("kherg_ind_boneplate_bk_mat", 0x720, "specular_shader_skin_bump_high", "kherg_ind_boneplate_bk", "none", "kherg_ind_boneplate_bk_n", "none", "kherg_ind_boneplate_bk_s", ind_skin_tail),
            ("kherg_ind_chief_mat", 0x720, "standart_shader_skin_bump_nospec_high", "kherg_ind_chief", "none", "kherg_ind_chief_n", "none", "kherg_ind_chief_s", ind_skin_tail),
            ("kherg_ind_mokasin_mat", 0x720, "specular_shader_skin_bump_high", "kherg_ind_mokasin", "none", "kherg_ind_mokasin_n", "none", "kherg_ind_mokasin_s", ind_cloth_tail),
            ("kherg_ind_hair_red_mat", 0x720, "specular_shader_noskin_bump_high", "kherg_ind_hair_red", "none", "kherg_ind_hair_n", "none", "kherg_ind_hair_s", ind_cloth_tail),
            ("kherg_ind_hair_br_mat", 0x720, "specular_shader_noskin_bump_high", "kherg_ind_hair_br", "none", "kherg_ind_hair_n", "none", "kherg_ind_hair_s", ind_cloth_tail),
            ("kherg_ind_hair_blk_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_ind_hair_blk", "none", "none", "none", "none", ind_cloth_tail),
            ("kherg_ind_featherhead_mat", 0x1760, "standart_shader_bump_nospec_high", "kherg_ind_featherhead", "none", "kherg_ind_featherhead_n", "none", "none", ind_cloth_tail),
            ("kherg_ind_weapon_a_mat", 0x720, "specular_shader_noskin_bump_high", "kherg_ind_weapon_a", "none", "kherg_ind_weapon_a_n", "none", "kherg_ind_weapon_a_s", ind_wpn_tail),
            ("kherg_ind_missiles_mat", 0x720, "specular_shader_noskin_bump_high", "kherg_ind_missiles", "none", "kherg_ind_missiles_n", "none", "kherg_ind_missiles_s", ind_wpn_tail),
            ("kherg_ind_gunclub_mat", 0x720, "standart_shader_nobump_nospec", "kherg_ind_gunclub", "none", "none", "none", "none", ind_wpn_tail),
            ("kherg_ind_tomahawk_mat", 0x720, "standart_shader_nobump_nospec", "kherg_ind_tomahawk", "none", "none", "none", "none", ind_wpn_tail),
            # ---- Phase 2 Materials ----
            ("kherg_gatling_mat", 0x20, "specular_shader_bump", "kherg_gatling", "none", "kherg_gatling_n", "none", "kherg_gatling_s", gatling_tail),
            ("kherg_ind_crown_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_ind_crown", "none", "kherg_ind_crown_n", "none", "none", hero_tail),
            ("kherg_ind_chiefcrown_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_ind_chiefcrown", "none", "kherg_ind_chiefcrown_n", "none", "none", hero_tail),
            ("kherg_ind_feathers_mat", 0x1000100, "standart_shader_skin_nobump_nospec", "kherg_ind_feathers", "none", "none", "none", "none", nospec_tail),
            ("kherg_ind_feathers_static_mat", 0x1000100, "standart_shader_nobump_nospec", "kherg_ind_feathers", "none", "none", "none", "none", nospec_tail),
            ("kherg_ind_painthorse_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_ind_painthorse", "none", "kherg_ind_painthorse_n", "none", "none", nospec_tail),
            ("kherg_ind_mustang_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_ind_mustang", "none", "kherg_ind_mustang_n", "none", "none", nospec_tail),
            ("kherg_boarfur_mat", 0x720, "specular_shader_noskin_bump_high", "kherg_boarfur", "none", "kherg_boarfur_n", "none", "kherg_boarfur_s", ind_skin_tail),
            ("kherg_hero_marshal_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_hero_marshal", "none", "none", "none", "none", nospec_tail),
            ("kherg_hero_frock_plaid_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_frock_plaid", "none", "kherg_hero_frock_n", "none", "none", nospec_tail),
            ("kherg_hero_frock_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_frock", "none", "kherg_hero_frock_n", "none", "none", nospec_tail),
            ("kherg_hero_waistcoat_blk_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_waistcoat_blk", "none", "kherg_hero_waistcoat_n", "none", "none", hero_tail),
            ("kherg_hero_waistcoat_brn_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_waistcoat_brn", "none", "kherg_hero_waistcoat_n", "none", "none", hero_tail),
            ("kherg_hero_waistcoat_gry_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_waistcoat_gry", "none", "kherg_hero_waistcoat_n", "none", "none", hero_tail),
            ("kherg_hero_vestcoat_blk_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_hero_vestcoat_blk", "none", "none", "none", "none", nospec_tail),
            ("kherg_hero_vestcoat_brn_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_hero_vestcoat_brn", "none", "none", "none", "none", nospec_tail),
            ("kherg_hero_vestcoat_tan_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_hero_vestcoat_tan", "none", "none", "none", "none", nospec_tail),
            ("kherg_hero_cowboy_a_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_cowboy_a", "none", "kherg_hero_cowboy_a_n", "none", "none", hero_tail),
            ("kherg_hero_cowboy_b_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_cowboy_b", "none", "kherg_hero_cowboy_b_n", "none", "none", hero_tail),
            ("kherg_hero_cowboy_c_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_cowboy_c", "none", "kherg_hero_cowboy_c_n", "none", "none", hero_tail),
            ("kherg_hero_cowboy_d_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_cowboy_d", "none", "kherg_hero_cowboy_d_n", "none", "none", hero_tail),
            ("kherg_hero_cowboy_e_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_hero_cowboy_e", "none", "kherg_hero_cowboy_e_n", "none", "none", hero_tail),
            ("kherg_hat_grey_man_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_hat_grey_man", "none", "none", "none", "none", hat_tail),
            ("kherg_hat_brn_man_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_hat_brn_man", "none", "none", "none", "none", hat_tail),
            ("kherg_hat_blk_man_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_hat_blk_man", "none", "none", "none", "none", hat_tail),
            ("kherg_felt_blk_mat", 0x700, "standart_shader_skin_bump_nospec_high", "kherg_felt_blk", "none", "kherg_felt_blk_n", "none", "none", nospec_tail),
            ("kherg_felt_blk_static_mat", 0x700, "standart_shader_bump_nospec_high", "kherg_felt_blk", "none", "kherg_felt_blk_n", "none", "none", hat_tail),
            ("kherg_ym_hats_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_ym_hats", "none", "none", "none", "none", hat_tail),
            ("kherg_undertaker_hat_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_undertaker_hat", "none", "none", "none", "none", hat_tail),
            ("kherg_campaign_brn_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_campaign_brn", "none", "none", "none", "none", hat_tail),
            ("kherg_campaign_gry_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_campaign_gry", "none", "none", "none", "none", hat_tail),
            ("kherg_campaign_blk_mat", 0x2740, "standart_shader_nobump_nospec", "kherg_campaign_blk", "none", "none", "none", "none", hat_tail),
            ("kherg_sabre_melee_mat", 0x720, "iron_shader", "kherg_sabre_melee", "none", "none", "none", "none", sabre_tail),
            # ---- Phase 2: Ladies & Townswomen Dresses + Hats ----
            ("kherg_dress_col_crimson_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_col_crimson", "none", "kherg_dress_col_n", "none", "none", nospec_tail),
            ("kherg_dress_col_emerald_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_col_emerald", "none", "kherg_dress_col_n", "none", "none", nospec_tail),
            ("kherg_dress_col_plum_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_col_plum", "none", "kherg_dress_col_n", "none", "none", nospec_tail),
            ("kherg_dress_col_ochre_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_col_ochre", "none", "kherg_dress_col_n", "none", "none", nospec_tail),
            ("kherg_dress_col_navy_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_col_navy", "none", "kherg_dress_col_navy_n", "none", "none", nospec_tail),
            ("kherg_dress_ranch_tan_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_ranch_tan", "none", "none", "none", "none", nospec_tail),
            ("kherg_dress_ranch_plaid_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_ranch_plaid", "none", "none", "none", "none", nospec_tail),
            ("kherg_dress_outlaw_denim_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_outlaw_denim", "none", "none", "none", "none", nospec_tail),
            ("kherg_dress_ind_white_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_ind_white", "none", "kherg_dress_ind_white_n", "none", "none", nospec_tail),
            ("kherg_dress_ind_buff_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_ind_buff", "none", "kherg_dress_ind_buff_n", "none", "none", nospec_tail),
            ("kherg_dress_court_sapphire_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_court_sapphire", "none", "kherg_dress_court_n", "none", "none", hero_tail),
            ("kherg_dress_court_amber_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_court_amber", "none", "kherg_dress_court_n", "none", "none", hero_tail),
            ("kherg_dress_court_teal_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_court_teal", "none", "kherg_dress_court_n", "none", "none", hero_tail),
            ("kherg_dress_court_ruby_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_court_ruby", "none", "kherg_dress_court_n", "none", "none", hero_tail),
            ("kherg_dress_court_violet_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_court_violet", "none", "kherg_dress_court_n", "none", "none", hero_tail),
            ("kherg_dress_urban_ivory_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_urban_ivory", "none", "kherg_dress_urban_n", "none", "none", nospec_tail),
            ("kherg_dress_urban_sage_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_urban_sage", "none", "none", "none", "none", nospec_tail),
            ("kherg_dress_rural_olive_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_rural_olive", "none", "kherg_dress_rural_olive_n", "none", "none", nospec_tail),
            ("kherg_dress_rural_burgundy_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_rural_burgundy", "none", "kherg_dress_rural_slate_n", "none", "none", nospec_tail),
            ("kherg_dress_rural_slate_mat", 0x700, "standart_shader_skin_nobump_nospec", "kherg_dress_rural_slate", "none", "kherg_dress_rural_slate_n", "none", "none", nospec_tail),
            ("kherg_lady_hat_cream_mat", 0x2720, "standart_shader_nobump_nospec", "kherg_lady_hat_cream", "none", "kherg_lady_hat_n", "none", "none", hat_tail),
            ("kherg_lady_hat_crimson_mat", 0x2720, "standart_shader_nobump_nospec", "kherg_lady_hat_crimson", "none", "kherg_lady_hat_n", "none", "none", hat_tail),
            ("kherg_lady_hat_navy_mat", 0x2720, "standart_shader_nobump_nospec", "kherg_lady_hat_navy", "none", "kherg_lady_hat_n", "none", "none", hat_tail),
        ]
        mat_blobs = []
        for mname, fl, sh, da, db, bu, en, sp, tail16 in mat_specs:
            assert sh in core_shaders or sh in (
                "standart_shader_nobump_nospec",
                "standart_shader_skin_nobump_nospec",
                "specular_shader_skin_bump_high",
                "specular_shader_bump",
                "iron_shader",
            ), sh
            mat_blobs.append(build_mat_blob(mname, fl, sh, da, db, bu, en, sp, tail16))

        mat_remap = {
            "sheriff_outfit_a": "kherg_sheriff_outfit_mat",
            "western_scifi_more2": "kherg_ind_boneplate_br_mat",
            "western_scifi_more4": "kherg_ind_boneplate_bk_mat",
            "chief_outfit": "kherg_ind_chief_mat",
            "mokasin": "kherg_ind_mokasin_mat",
            "hair_fighter_red": "kherg_ind_hair_red_mat",
            "hair_fighter": "kherg_ind_hair_br_mat",
            "hair_black": "kherg_ind_hair_blk_mat",
            "indianhead": "kherg_ind_featherhead_mat",
            "indian_weapon_a": "kherg_ind_weapon_a_mat",
            "indian_missiles": "kherg_ind_missiles_mat",
            "gunclub2": "kherg_ind_gunclub_mat",
            "1866_indian_weapons_a": "kherg_ind_tomahawk_mat",
            # Phase 2 remaps
            "ranged_1": "kherg_gatling_mat",
            "it_crown": "kherg_ind_crown_mat",
            "it_chief_crown": "kherg_ind_chiefcrown_mat",
            "feathers": "kherg_ind_feathers_mat",
            "steppepony_paint": "kherg_ind_painthorse_mat",
            "native_horse_c": "kherg_ind_mustang_mat",
            "BL_boarfur": "kherg_boarfur_mat",
            "sheriff_a": "kherg_hero_marshal_mat",
            "frock_Plaid": "kherg_hero_frock_plaid_mat",
            "frock": "kherg_hero_frock_mat",
            "waistcoat_black": "kherg_hero_waistcoat_blk_mat",
            "waistcoat_custom_3": "kherg_hero_waistcoat_brn_mat",
            "waistcoat_custom_4": "kherg_hero_waistcoat_gry_mat",
            "waistcoat_b": "kherg_hero_vestcoat_blk_mat",
            "waistcoat_b_2": "kherg_hero_vestcoat_brn_mat",
            "waistcoat_c": "kherg_hero_vestcoat_tan_mat",
            "cowboy_TEX": "kherg_hero_cowboy_a_mat",
            "cowboy_TEX2": "kherg_hero_cowboy_b_mat",
            "cowboy_TEX3": "kherg_hero_cowboy_c_mat",
            "cowboy_TEX4": "kherg_hero_cowboy_d_mat",
            "cowboy_TEX5": "kherg_hero_cowboy_e_mat",
            "cowboy_grey": "kherg_hat_grey_man_mat",
            "cowboy_hat": "kherg_hat_brn_man_mat",
            "cowboy_hat_new": "kherg_hat_blk_man_mat",
            "felt_hat_black": "kherg_felt_blk_mat",
            "ym_hats": "kherg_ym_hats_mat",
            "undertaker_hat_texture": "kherg_undertaker_hat_mat",
            "campaign_hat_a": "kherg_campaign_brn_mat",
            "campaign_hat_c": "kherg_campaign_gry_mat",
            "campaign_hat_d": "kherg_campaign_blk_mat",
            "melee_weapons": "kherg_sabre_melee_mat",
            "colonial_red_dress": "kherg_dress_col_crimson_mat",
            "colonial_blue_dress": "kherg_dress_col_navy_mat",
            "f_costume_a": "kherg_dress_ranch_tan_mat",
            "f_costume_b": "kherg_dress_ranch_plaid_mat",
            "nz": "kherg_dress_outlaw_denim_mat",
            "female_indian_dress": "kherg_dress_ind_white_mat",
            "female_indian_dress_2": "kherg_dress_ind_buff_mat",
            "1700_women_dress_b": "kherg_dress_court_sapphire_mat",
            "1700_women_dress_c": "kherg_dress_court_amber_mat",
            "1700_women_dress_d": "kherg_dress_court_teal_mat",
            "City_Dress_C_Grey": "kherg_dress_urban_ivory_mat",
            "City_Dress_A_Green": "kherg_dress_urban_sage_mat",
            "Folk_Women_Costume_B": "kherg_dress_rural_olive_mat",
            "Folk_Women_Costume_A": "kherg_dress_rural_slate_mat",
            "City_Women_Hat": "kherg_lady_hat_cream_mat",
        }

        m1860_misc = acw.scan_brf_file(os.path.join(M1860_DIR, "Resource", "misc_a.brf"), store_raw=True)
        m1860_1866 = acw.scan_brf_file(os.path.join(M1860_DIR, "Resource", "1866_items.brf"), store_raw=True)
        m1860_a = acw.scan_brf_file(os.path.join(M1860_DIR, "Resource", "1860_a.brf"), store_raw=True)
        m1860_hats = acw.scan_brf_file(os.path.join(M1860_DIR, "Resource", "hats_a.brf"), store_raw=True)
        mve_cc = acw.scan_brf_file(os.path.join(MVE_DIR, "Resource", "clothing_civilian.brf"), store_raw=True)
        mwov_alch = acw.scan_brf_file(os.path.join(MWOV_DIR, "Resource", "Innistrad_Alchemist.brf"), store_raw=True)

        mesh_extracts = [
            (m1860_misc["mesh"], "sheriff", "kherg_marshal_black_coat"),
            (m1860_misc["mesh"], "sheriff.lod1", "kherg_marshal_black_coat.lod1"),
            (m1860_misc["mesh"], "sheriff.lod2", "kherg_marshal_black_coat.lod2"),
            (m1860_misc["mesh"], "sheriff.lod3", "kherg_marshal_black_coat.lod3"),
            (m1860_misc["mesh"], "sheriff.lod4", "kherg_marshal_black_coat.lod4"),
            # Native American Armors, Boots, Headbands, Bows, Arrows & Melee from 1860s Old America
            (m1860_misc["mesh"], "aquarian_tunic2", "kherg_ind_boneplate_br"),
            (m1860_misc["mesh"], "aquarian_tunic2.lod1", "kherg_ind_boneplate_br.lod1"),
            (m1860_misc["mesh"], "aquarian_tunic2.lod2", "kherg_ind_boneplate_br.lod2"),
            (m1860_misc["mesh"], "aquarian_tunic2.lod3", "kherg_ind_boneplate_br.lod3"),
            (m1860_misc["mesh"], "aquarian_tunic2.lod4", "kherg_ind_boneplate_br.lod4"),
            (m1860_misc["mesh"], "aquarian_tunic4", "kherg_ind_boneplate_bk"),
            (m1860_misc["mesh"], "aquarian_tunic4.lod1", "kherg_ind_boneplate_bk.lod1"),
            (m1860_misc["mesh"], "aquarian_tunic4.lod2", "kherg_ind_boneplate_bk.lod2"),
            (m1860_misc["mesh"], "aquarian_tunic4.lod3", "kherg_ind_boneplate_bk.lod3"),
            (m1860_misc["mesh"], "aquarian_tunic4.lod4", "kherg_ind_boneplate_bk.lod4"),
            (m1860_misc["mesh"], "chief_outfit", "kherg_ind_chief_outfit"),
            (m1860_misc["mesh"], "chief_outfit.lod1", "kherg_ind_chief_outfit.lod1"),
            (m1860_misc["mesh"], "chief_outfit.lod2", "kherg_ind_chief_outfit.lod2"),
            (m1860_misc["mesh"], "chief_outfit.lod3", "kherg_ind_chief_outfit.lod3"),
            (m1860_misc["mesh"], "chief_outfit.lod4", "kherg_ind_chief_outfit.lod4"),
            (m1860_misc["mesh"], "mokasin", "kherg_ind_mokasin"),
            (m1860_misc["mesh"], "bandanna_red_three_feathers", "kherg_ind_bandana_rd"),
            (m1860_misc["mesh"], "bandanna_red_three_feathers.1", "kherg_ind_bandana_rd.1"),
            (m1860_misc["mesh"], "bandanna_brown_three_feathers", "kherg_ind_bandana_br"),
            (m1860_misc["mesh"], "bandanna_brown_three_feathers.1", "kherg_ind_bandana_br.1"),
            (m1860_misc["mesh"], "apacheredband", "kherg_ind_apacheredband"),
            (m1860_misc["mesh"], "apacheredband.1", "kherg_ind_apacheredband.1"),
            (m1860_misc["mesh"], "indian_bow_a", "kherg_ind_bow_a"),
            (m1860_misc["mesh"], "indian_bow_case_a", "kherg_ind_bowcase_a"),
            (m1860_misc["mesh"], "indian_bow_b", "kherg_ind_bow_b"),
            (m1860_misc["mesh"], "indian_bow_case_b", "kherg_ind_bowcase_b"),
            (m1860_misc["mesh"], "indian_arrow_b", "kherg_ind_arrow_b"),
            (m1860_misc["mesh"], "indian_quiver_b", "kherg_ind_quiver_b"),
            (m1860_misc["mesh"], "indian_arrow_c", "kherg_ind_arrow_c"),
            (m1860_misc["mesh"], "indian_quiver_c", "kherg_ind_quiver_c"),
            (m1860_1866["mesh"], "gunclub3", "kherg_ind_gunclub"),
            (m1860_1866["mesh"], "tomahawk", "kherg_ind_tomahawk"),
            # ---- Phase 2 Single Meshes ----
            (mwov_alch["mesh"], "alchemist_gatling", "kherg_gatling"),
            (m1860_1866["mesh"], "m1862_sabre", "kherg_m1862_sabre"),
            (m1860_1866["mesh"], "scab_m1862_sabre", "kherg_scab_m1862_sabre"),
            (m1860_1866["mesh"], "eaglehead_sword", "kherg_eaglehead_sword"),
            (m1860_1866["mesh"], "scab_eaglehead_sword", "kherg_scab_eaglehead_sword"),
        ]
        mesh_blobs = []
        for src_dict, old_n, new_n in mesh_extracts:
            assert old_n in src_dict, f"Missing mesh {old_n}"
            blob = rename_mesh_blob(src_dict[old_n]["raw"], old_n, new_n, mat_remap)
            mesh_blobs.append(blob)

        # ---- Phase 2 Multi-Submesh & LOD Trees ----
        static_hat_remap = dict(mat_remap)
        static_hat_remap["felt_hat_black"] = "kherg_felt_blk_static_mat"
        static_hat_remap["feathers"] = "kherg_ind_feathers_static_mat"

        tree_jobs = [
            # Native Warbonnets & Warhorses
            (m1860_misc["mesh"], "white_headress", "kherg_ind_apache_warbonnet", mat_remap, ()),
            (m1860_misc["mesh"], "yellow_headress", "kherg_ind_comanche_warbonnet", static_hat_remap, ()),
            (m1860_1866["mesh"], "indian_war_painthorse", "kherg_ind_war_painthorse", mat_remap, ()),
            (m1860_1866["mesh"], "brown_war_mustang", "kherg_ind_brown_mustang", mat_remap, ()),
            # 14 Frontier Baron / Marshal Coats
            (m1860_misc["mesh"], "marshal", "kherg_hero_marshal", mat_remap, ()),
            (m1860_a["mesh"], "murky_cowboy", "kherg_hero_plaid_trench", mat_remap, ()),
            (m1860_a["mesh"], "western_villian_trench", "kherg_hero_slate_trench", mat_remap, ()),
            (m1860_a["mesh"], "waistcoat_black", "kherg_hero_tailcoat_blk", mat_remap, ()),
            (m1860_a["mesh"], "waistcoat_custom_3", "kherg_hero_tailcoat_brn", mat_remap, ()),
            (m1860_a["mesh"], "waistcoat_custom_4", "kherg_hero_tailcoat_gry", mat_remap, ()),
            (m1860_1866["mesh"], "waistcoat_b_Kartoffel", "kherg_hero_vestcoat_blk", mat_remap, ()),
            (m1860_1866["mesh"], "waistcoat_bb_Kartoffel", "kherg_hero_vestcoat_brn", mat_remap, ()),
            (m1860_1866["mesh"], "waistcoat_c_Kartoffel", "kherg_hero_vestcoat_tan", mat_remap, ()),
            (m1860_a["mesh"], "cowboy_uniform_a", "kherg_hero_gunslinger_wht", mat_remap, ()),
            (m1860_a["mesh"], "cowboy_uniform_b", "kherg_hero_gunslinger_blk", mat_remap, ()),
            (m1860_a["mesh"], "cowboy_uniform_c", "kherg_hero_gunslinger_bst", mat_remap, ()),
            (m1860_a["mesh"], "cowboy_uniform_d", "kherg_hero_gunslinger_red", mat_remap, ()),
            (m1860_a["mesh"], "cowboy_uniform_e", "kherg_hero_vaquero_red", mat_remap, ()),
            # 10 Male Hats
            (m1860_hats["mesh"], "cowboy_grey", "kherg_hat_grey_man", static_hat_remap, ()),
            (m1860_hats["mesh"], "cowboy_hat", "kherg_hat_brn_man", static_hat_remap, ()),
            (m1860_hats["mesh"], "cowboy_hat_new", "kherg_hat_blk_man", static_hat_remap, ()),
            (m1860_hats["mesh"], "bandit_hat_black", "kherg_hat_bandit_blk", static_hat_remap, ()),
            (m1860_1866["mesh"], "top_hat_black", "kherg_tophat_blk", static_hat_remap, ()),
            (m1860_1866["mesh"], "top_hat_white", "kherg_tophat_wht", static_hat_remap, ()),
            (m1860_1866["mesh"], "zeb_hat_brown", "kherg_campaign_brn", static_hat_remap, ()),
            (m1860_1866["mesh"], "zeb_hat_grey", "kherg_campaign_gry", static_hat_remap, ()),
            (m1860_1866["mesh"], "zeb_hat_blackred", "kherg_campaign_blk", static_hat_remap, ()),
            (m1860_1866["mesh"], "undertaker_hat", "kherg_undertaker_hat", static_hat_remap, (".1", ".2")),
            # Lady & Female NPC Dresses (base + recolors)
            (m1860_misc["mesh"], "female_indian_dress", "kherg_dress_ind_white", mat_remap, ()),
            (m1860_misc["mesh"], "female_indian_dress_2", "kherg_dress_ind_buff", mat_remap, ()),
            (m1860_misc["mesh"], "female_indian_furdress", "kherg_dress_ind_fur", mat_remap, ()),
            (m1860_a["mesh"], "colonial_red_dress", "kherg_dress_col_crimson", mat_remap, ()),
            (m1860_a["mesh"], "colonial_red_dress", "kherg_dress_col_emerald", {**mat_remap, "colonial_red_dress": "kherg_dress_col_emerald_mat"}, ()),
            (m1860_a["mesh"], "colonial_red_dress", "kherg_dress_col_plum", {**mat_remap, "colonial_red_dress": "kherg_dress_col_plum_mat"}, ()),
            (m1860_a["mesh"], "colonial_red_dress", "kherg_dress_col_ochre", {**mat_remap, "colonial_red_dress": "kherg_dress_col_ochre_mat"}, ()),
            (m1860_a["mesh"], "colonial_blue_dress", "kherg_dress_col_navy", mat_remap, ()),
            (m1860_misc["mesh"], "f_costume_a", "kherg_dress_ranch_plaid", mat_remap, ()),
            (m1860_misc["mesh"], "f_costume", "kherg_dress_ranch_tan", mat_remap, ()),
            (m1860_a["mesh"], "f_costume_b", "kherg_dress_outlaw_denim", static_hat_remap, ()),
            (mve_cc["mesh"], "court_dress2", "kherg_dress_court_sapphire", mat_remap, ()),
            (mve_cc["mesh"], "court_dress3", "kherg_dress_court_amber", mat_remap, ()),
            (mve_cc["mesh"], "court_dress4", "kherg_dress_court_teal", mat_remap, ()),
            (mve_cc["mesh"], "court_dress4", "kherg_dress_court_ruby", {**mat_remap, "1700_women_dress_d": "kherg_dress_court_ruby_mat"}, ()),
            (mve_cc["mesh"], "court_dress4", "kherg_dress_court_violet", {**mat_remap, "1700_women_dress_d": "kherg_dress_court_violet_mat"}, ()),
            (mve_cc["mesh"], "urban_dress3", "kherg_dress_urban_ivory", mat_remap, ()),
            (mve_cc["mesh"], "urban_dress4", "kherg_dress_urban_sage", mat_remap, ()),
            (mve_cc["mesh"], "rural_dress1", "kherg_dress_rural_olive", mat_remap, ()),
            (mve_cc["mesh"], "rural_dress2", "kherg_dress_rural_burgundy", {**mat_remap, "Folk_Women_Costume_A": "kherg_dress_rural_burgundy_mat"}, ()),
            (mve_cc["mesh"], "rural_dress2", "kherg_dress_rural_slate", mat_remap, ()),
            # Lady Hats (cream, crimson, navy ribbons)
            (mve_cc["mesh"], "urban_dress_hat1", "kherg_lady_hat1_cream", mat_remap, ()),
            (mve_cc["mesh"], "urban_dress_hat2", "kherg_lady_hat2_cream", mat_remap, ()),
            (mve_cc["mesh"], "urban_dress_hat1", "kherg_lady_hat1_crimson", {**mat_remap, "City_Women_Hat": "kherg_lady_hat_crimson_mat"}, ()),
            (mve_cc["mesh"], "urban_dress_hat2", "kherg_lady_hat2_navy", {**mat_remap, "City_Women_Hat": "kherg_lady_hat_navy_mat"}, ()),
        ]
        for src_d, old_b, new_b, m_map, skips in tree_jobs:
            mesh_blobs.extend(extract_mesh_tree(src_d, old_b, new_b, m_map, skips))

        mat_brf = os.path.join(RES_DIR, "khergit_west_mat.brf")
        geo_brf = os.path.join(RES_DIR, "khergit_west_geo.brf")
        acw.build_brf(mat_brf, [("texture", tex_blobs), ("material", mat_blobs)])
        acw.build_brf(geo_brf, [("mesh", mesh_blobs)])
        print(f"Built {mat_brf} ({len(tex_blobs)} tex, {len(mat_blobs)} mat) and {geo_brf} ({len(mesh_blobs)} meshes)")


def write_items_module():
    out_py = os.path.join(MS_DIR, "khergit_west_items.py")
    content = '''# Auto-generated by tools/pack_khergit_west_gear.py -- K3 (Weird-West Frontier) Exclusive Gear
from header_items import *
from header_operations import *
from header_triggers import *

imodbits_cloth = imodbit_tattered | imodbit_ragged | imodbit_sturdy | imodbit_thick | imodbit_hardened
imodbits_armor = imodbit_rusty | imodbit_battered | imodbit_crude | imodbit_thick | imodbit_reinforced | imodbit_lordly
imodbits_plate = imodbits_armor
imodbits_missile = imodbit_bent | imodbit_large_bag
imodbits_crossbow = imodbit_cracked | imodbit_bent | imodbit_masterwork
imodbits_none = 0

KHERGIT_WEST_ITEMS = [
  # ---- Boots (All rigged boots carry itp_attach_armature & z>=0.477 to overlap pants!) ----
  ["kherg_prospector_boots", "[KHERG/WEST] Prospector Black Leather Boots", [("wf_black_boots_cowboy", 0)],
   itp_type_foot_armor|itp_merchandise|itp_attach_armature|itp_civilian, 0, 260,
   weight(1.2)|abundance(90)|leg_armor(10)|difficulty(0), imodbits_cloth],
  ["kherg_cowboy_boots", "[KHERG/WEST] Frontier Leather Boots", [("wf_leather_boots_cowboy", 0)],
   itp_type_foot_armor|itp_merchandise|itp_attach_armature|itp_civilian, 0, 480,
   weight(1.4)|abundance(80)|leg_armor(14)|difficulty(0), imodbits_cloth],
  ["kherg_outlaw_boots", "[KHERG/WEST] Tombstone Reinforced Boots", [("wf_leather_boots_cowboy", 0)],
   itp_type_foot_armor|itp_merchandise|itp_attach_armature, 0, 880,
   weight(1.6)|abundance(60)|leg_armor(20)|difficulty(0), imodbits_armor],

  # ---- Hats & Bandanas ----
  ["kherg_t1_straw_hat", "[KHERG/WEST] Prospector Straw Hat", [("wf_hat_colada", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 90,
   weight(0.6)|abundance(100)|head_armor(10), imodbits_cloth],
  ["kherg_t1_brown_hat", "[KHERG/WEST] Prospector Brown Cowboy Hat", [("wf_hat_brown_colada", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 110,
   weight(0.7)|abundance(100)|head_armor(11), imodbits_cloth],
  ["kherg_t1_small_sombrero", "[KHERG/WEST] Redrock Narrow Sombrero", [("wf_ym_sombrero_small_1_1", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 120,
   weight(0.7)|abundance(90)|head_armor(11), imodbits_cloth],

  ["kherg_t2_straw_bandana", "[KHERG/WEST] Outrider Straw Hat & Bandana", [("wf_hat_colada_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 210,
   weight(0.8)|abundance(80)|head_armor(16), imodbits_cloth],
  ["kherg_t2_brown_bandana", "[KHERG/WEST] Outrider Cowboy Hat & Bandana", [("wf_hat_brown_colada_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 230,
   weight(0.8)|abundance(80)|head_armor(17), imodbits_cloth],
  ["kherg_t2_banded_hat", "[KHERG/WEST] Badlands Banded Cowboy Hat", [("wf_hat_colada_b", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 220,
   weight(0.8)|abundance(80)|head_armor(16), imodbits_cloth],

  ["kherg_tomb_slouch_hat", "[KHERG/WEST] Tomb-Claim Gray Slouch Hat", [("wf_1866_slouch_lc", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 420,
   weight(1.0)|abundance(70)|head_armor(22), imodbits_cloth],
  ["kherg_tomb_sq_sombrero", "[KHERG/WEST] Squared Frontier Sombrero", [("wf_ym_sombrero_small_sq_1_1", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 480,
   weight(1.1)|abundance(70)|head_armor(24), imodbits_cloth],
  ["kherg_tomb_sombrero", "[KHERG/WEST] Wide-Brimmed Tomb Sombrero", [("wf_ym_sombrero_large_1_2", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 460,
   weight(1.0)|abundance(70)|head_armor(23), imodbits_cloth],

  ["kherg_ranger_sombrero_blk", "[KHERG/WEST] Ranger Masked Black Sombrero", [("wf_ym_sombrero_large_dec_black_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 740,
   weight(1.2)|abundance(60)|head_armor(28), imodbits_cloth],
  ["kherg_ranger_sombrero_wht", "[KHERG/WEST] Ranger Masked Felt Sombrero", [("wf_ym_sombrero_large_dec_felt_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 740,
   weight(1.2)|abundance(60)|head_armor(28), imodbits_cloth],
  ["kherg_ranger_black_hat", "[KHERG/WEST] Railhead Black Frontier Hat", [("wf_hat_winter", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 680,
   weight(1.1)|abundance(65)|head_armor(27), imodbits_cloth],

  ["kherg_outlaw_sombrero_blk", "[KHERG/WEST] El-Dorado Silver-Trim Black Sombrero", [("wf_ym_sombrero_large_dec_black", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1180,
   weight(1.3)|abundance(45)|head_armor(33), imodbits_armor],
  ["kherg_outlaw_sombrero_mask", "[KHERG/WEST] El-Dorado Masked Black Sombrero", [("wf_ym_sombrero_large_dec_black_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1250,
   weight(1.4)|abundance(40)|head_armor(34), imodbits_armor],
  ["kherg_outlaw_sombrero_wht", "[KHERG/WEST] El-Dorado White Felt Sombrero", [("wf_ym_sombrero_large_dec_felt", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1180,
   weight(1.3)|abundance(45)|head_armor(33), imodbits_armor],

  ["kherg_marshal_black_hat", "[KHERG/WEST] Tombstone Black Marshal Hat", [("wf_hat_winter", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1650,
   weight(1.5)|abundance(40)|head_armor(37)|body_armor(2), imodbits_armor],
  ["kherg_marshal_iron_bandana", "[KHERG/WEST] Iron-Lined Masked Black Sombrero", [("wf_ym_sombrero_large_dec_black_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1520,
   weight(1.8)|abundance(40)|head_armor(36)|body_armor(2), imodbits_armor],
  ["kherg_marshal_cowboy_mask", "[KHERG/WEST] Iron-Lined Masked Cowboy Hat", [("wf_hat_brown_colada_bandana", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1480,
   weight(1.7)|abundance(40)|head_armor(36)|body_armor(2), imodbits_armor],

  # ---- Body Armors (Tier-balanced Body 14..48, Leg 6..24; ZERO armless / ZERO Calradian!) ----
  ["kherg_t1_shirt_a", "[KHERG/WEST] Prospector Work Shirt", [("wf_cowboy_shirt", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 240,
   weight(2.2)|abundance(100)|body_armor(14)|leg_armor(6), imodbits_cloth],
  ["kherg_t1_shirt_d", "[KHERG/WEST] Miner Flannel Shirt", [("wf_cowboy_shirt_d", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 250,
   weight(2.2)|abundance(100)|body_armor(14)|leg_armor(6), imodbits_cloth],
  ["kherg_t1_shirt_c", "[KHERG/WEST] Prospector Canvas Shirt", [("wf_cowboy_shirt_c", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 310,
   weight(2.5)|abundance(90)|body_armor(15)|leg_armor(6), imodbits_cloth],

  ["kherg_t2_shirt_b", "[KHERG/WEST] Badlands Plaid Shirt & Jeans", [("wf_cowboy_shirt_b", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 520,
   weight(3.2)|abundance(85)|body_armor(20)|leg_armor(9), imodbits_cloth],
  ["kherg_t2_poncho_b", "[KHERG/WEST] Desert Striped Poncho", [("wf_poncho_b", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 540,
   weight(3.2)|abundance(85)|body_armor(20)|leg_armor(9), imodbits_cloth],
  ["kherg_t2_apache_vest", "[KHERG/WEST] Outrider Shirt & Vest", [("wf_apache_vest_a", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 580,
   weight(3.4)|abundance(80)|body_armor(21)|leg_armor(9), imodbits_cloth],
  ["kherg_t2_shirt_e", "[KHERG/WEST] Outrider Buckskin Shirt", [("wf_cowboy_shirt_e", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 620,
   weight(3.5)|abundance(80)|body_armor(21)|leg_armor(9), imodbits_cloth],

  ["kherg_t3_open_coat_br", "[KHERG/WEST] Tomb-Claim Brown Duster", [("wf_waistcoat_c", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 960,
   weight(4.5)|abundance(70)|body_armor(27)|leg_armor(12), imodbits_armor],
  ["kherg_t3_open_coat_blk", "[KHERG/WEST] Tomb-Claim Black Coat", [("wf_waistcoat_cb", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1020,
   weight(4.5)|abundance(70)|body_armor(28)|leg_armor(12), imodbits_armor],
  ["kherg_t3_closed_coat_br", "[KHERG/WEST] Tomb-Claim Saddle Coat", [("wf_waistcoat_bb", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1140,
   weight(4.8)|abundance(65)|body_armor(29)|leg_armor(12), imodbits_armor],
  ["kherg_t3_mechanic_br", "[KHERG/WEST] Mine Engineer Heavy Overalls", [("inns_bw_mechanic_brown", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1060,
   weight(4.8)|abundance(65)|body_armor(28)|leg_armor(12), imodbits_armor],

  ["kherg_ranger_duster_br", "[KHERG/WEST] Railhead Brown Ranger Duster", [("wf_waistcoat_a", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1480,
   weight(5.0)|abundance(60)|body_armor(30)|leg_armor(15), imodbits_armor],
  ["kherg_ranger_duster_blk", "[KHERG/WEST] Railhead Black Ranger Coat", [("wf_waistcoat_b", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1520,
   weight(5.0)|abundance(60)|body_armor(30)|leg_armor(15), imodbits_armor],
  ["kherg_ranger_duster_c_br", "[KHERG/WEST] Railhead Dark Leather Coat", [("wf_waistcoat_bb", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1580,
   weight(5.2)|abundance(55)|body_armor(31)|leg_armor(15), imodbits_armor],

  ["kherg_outlaw_black_duster", "[KHERG/WEST] El-Dorado Gunslinger Black Duster", [("wf_waistcoat_ab", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2240,
   weight(5.5)|abundance(45)|body_armor(35)|leg_armor(18), imodbits_armor],
  ["kherg_outlaw_sheriff_coat", "[KHERG/WEST] El-Dorado Star-Badge Duster", [("wf_sheriff_jacket_a", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2180,
   weight(5.4)|abundance(45)|body_armor(34)|leg_armor(18), imodbits_armor],
  ["kherg_outlaw_open_coat", "[KHERG/WEST] El-Dorado Open Black Longcoat", [("wf_waistcoat_cb", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2160,
   weight(5.3)|abundance(45)|body_armor(34)|leg_armor(18), imodbits_armor],

  ["kherg_marshal_black_coat", "[KHERG/WEST] Tombstone Black Star-Badge Coat", [("kherg_marshal_black_coat", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2950,
   weight(7.0)|abundance(45)|body_armor(39)|leg_armor(20)|difficulty(7), imodbits_armor],
  ["kherg_marshal_armored_coat", "[KHERG/WEST] Marshal Leather Star-Badge Coat", [("wf_sheriff_jacket_a", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2850,
   weight(6.8)|abundance(45)|body_armor(38)|leg_armor(19)|difficulty(7), imodbits_armor],
  ["kherg_marshal_iron_poncho", "[KHERG/WEST] Tombstone Steel-Plated Western Poncho", [("wf_poncho_b", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3150,
   weight(7.5)|abundance(40)|body_armor(40)|leg_armor(20)|difficulty(8), imodbits_armor],
  ["kherg_marshal_duster_blk", "[KHERG/WEST] Tombstone Outlaw Black Longcoat", [("wf_waistcoat_ab", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2650,
   weight(6.2)|abundance(45)|body_armor(36)|leg_armor(18)|difficulty(7), imodbits_armor],

  # ---- Ammunition (Unified Bullets itp_type_bullets -> wp_firearm!) ----
  ["kherg_cartridges_ammo", "[KHERG/WEST] .44-40 & 12-Gauge Frontier Cartridges", [("wf_bullet_5", 0), ("wf_nothing", ixmesh_flying_ammo), ("wf_bullet_5", ixmesh_inventory)],
   itp_type_bullets|itp_merchandise, 0, 460,
   weight(1.5)|abundance(95)|weapon_length(55)|max_ammo(50)|thrust_damage(2, pierce), imodbits_none],

  # ---- Revolvers (itp_type_pistol -> wp_firearm; nerfed x0.70 ranged damage) ----
  ["kherg_boot_pistol", "[KHERG/WEST] Prospector Boot Pistol", [("wf_bootpistol", 0)],
   itp_type_pistol|itp_merchandise|itp_primary, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 280,
   weight(0.9)|abundance(95)|difficulty(0)|spd_rtng(56)|shoot_speed(150)|max_ammo(1)|thrust_damage(27, pierce)|accuracy(78), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_revolver_shot_022"), (position_move_x, pos1, 25), (position_move_y, pos1, 28), (particle_system_burst, "psys_pistol_smoke", pos1, 10), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_colt_dragoon", "[KHERG/WEST] Frontier Colt Dragoon .44", [("wf_coltdragoon", 0), ("wf_holster", ixmesh_carry)],
   itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 880,
   weight(1.4)|abundance(80)|difficulty(0)|spd_rtng(58)|shoot_speed(165)|max_ammo(6)|thrust_damage(31, pierce)|accuracy(86), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_revolver_shot_005"), (position_move_x, pos1, 27), (position_move_y, pos1, 36), (particle_system_burst, "psys_pistol_smoke", pos1, 12), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_lemat_revolver", "[KHERG/WEST] LeMat 9-Shot Grapeshot Revolver", [("wf_lemat", 0), ("wf_holster", ixmesh_carry)],
   itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 1520,
   weight(1.5)|abundance(50)|difficulty(0)|spd_rtng(62)|shoot_speed(170)|max_ammo(9)|thrust_damage(33, pierce)|accuracy(88), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_revolver_shot_035"), (position_move_x, pos1, 26), (position_move_y, pos1, 36), (particle_system_burst, "psys_pistol_smoke", pos1, 14), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_golden_dual_revolvers", "[KHERG/WEST] El-Dorado 12-Shot Twin-Cylinder Revolvers", [("wf_smithwesson2", 0), ("wf_holster", ixmesh_carry)],
   itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 2650,
   weight(1.6)|abundance(30)|difficulty(0)|spd_rtng(76)|shoot_speed(175)|max_ammo(12)|thrust_damage(32, pierce)|accuracy(89), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_revolver_shot_032"), (position_move_x, pos1, 27), (position_move_y, pos1, 34), (particle_system_burst, "psys_pistol_smoke", pos1, 14), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  # ---- Converted Repeaters, Carbines & Shotguns (itp_type_musket -> wp_firearm; x0.70 ranged damage) ----
  ["kherg_winchester_shorty", "[KHERG/WEST] Mare's Leg Sawn-Off Winchester", [("wf_winchester_shorty", 0), ("wf_winchester_shorty_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 1120,
   weight(2.8)|abundance(65)|difficulty(0)|spd_rtng(62)|shoot_speed(170)|max_ammo(7)|thrust_damage(32, pierce)|accuracy(84), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 75), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -15), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_winchester_carbine", "[KHERG/WEST] Winchester M1873 Saddle Carbine", [("wf_winchester_carbine", 0), ("wf_winchester_carbine_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 1480,
   weight(3.8)|abundance(70)|difficulty(0)|spd_rtng(56)|shoot_speed(185)|max_ammo(13)|thrust_damage(34, pierce)|accuracy(88), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 125), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -30), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_spencer_carbine", "[KHERG/WEST] Spencer 7-Shot Repeating Carbine", [("wf_spencer_b", 0), ("wf_spencer_b_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 1540,
   weight(3.8)|abundance(70)|difficulty(0)|spd_rtng(52)|shoot_speed(190)|max_ammo(7)|thrust_damage(38, pierce)|accuracy(90), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_030"), (position_move_x, pos1, -15), (position_move_y, pos1, 105), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -30), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_henry_rifle", "[KHERG/WEST] Henry M1860 Brass-Frame Repeater", [("wf_henry_a", 0), ("wf_henry_a_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 1950,
   weight(4.0)|abundance(55)|difficulty(0)|spd_rtng(54)|shoot_speed(190)|max_ammo(15)|thrust_damage(36, pierce)|accuracy(89), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 130), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -30), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_winchester_rifle", "[KHERG/WEST] Winchester M1873 Repeating Rifle", [("wf_winchester_rifle", 0), ("wf_winchester_rifle_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 2150,
   weight(4.2)|abundance(55)|difficulty(0)|spd_rtng(54)|shoot_speed(195)|max_ammo(15)|thrust_damage(36, pierce)|accuracy(91), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 130), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -30), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_winchester_nickel", "[KHERG/WEST] Nickel-Plated Winchester M1873", [("wf_winchester_nickel", 0), ("wf_winchester_nickel_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 2850,
   weight(4.2)|abundance(30)|difficulty(0)|spd_rtng(60)|shoot_speed(200)|max_ammo(15)|thrust_damage(39, pierce)|accuracy(93), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 130), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -30), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_sharps_rifle", "[KHERG/WEST] Sharps .50-90 Buffalo Rifle", [("wf_sharps_rifle", 0), ("wf_sharps_rifle_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 2250,
   weight(4.3)|abundance(40)|difficulty(0)|spd_rtng(46)|shoot_speed(220)|max_ammo(1)|thrust_damage(48, pierce)|accuracy(96), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_003"), (position_move_x, pos1, -10), (position_move_y, pos1, 135), (particle_system_burst, "psys_rifle_smoke", pos1, 14), (position_move_y, pos1, -30), (particle_system_burst, "psys_muzzle_flash", pos1, 2)])]],

  ["kherg_shotgun8", "[KHERG/WEST] Double Eight-Gauge Coach Shotgun", [("wf_shotgun8", 0), ("wf_shotgun8_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 2450,
   weight(4.5)|abundance(45)|difficulty(0)|spd_rtng(52)|shoot_speed(165)|max_ammo(2)|thrust_damage(41, pierce)|accuracy(74), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_bw_shotgun_fire"), (position_move_x, pos1, -12), (position_move_y, pos1, 120), (particle_system_burst, "psys_rifle_sparks", pos1, 14), (particle_system_burst, "psys_pistol_smoke", pos1, 22), (position_move_y, pos1, -25), (particle_system_burst, "psys_muzzle_flash", pos1, 2)])]],

  ["kherg_m1897_shotgun", "[KHERG/WEST] Marshal Winchester M1897 Trench Shotgun", [("inns_be_winchester_m1897", 0), ("inns_be_winchester_m1897_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_cant_use_on_horseback|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 2750,
   weight(3.9)|abundance(40)|difficulty(0)|spd_rtng(58)|shoot_speed(165)|max_ammo(6)|thrust_damage(34, pierce)|accuracy(76), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_bw_shotgun_fire"), (position_move_x, pos1, -10), (position_move_y, pos1, 95), (particle_system_burst, "psys_rifle_sparks", pos1, 12), (particle_system_burst, "psys_pistol_smoke", pos1, 20), (position_move_y, pos1, -20), (particle_system_burst, "psys_muzzle_flash", pos1, 2)])]],

  ["kherg_handcannon_shotgun", "[KHERG/WEST] Frontier Sapper Handcannon", [("inns_bw_shotgun_handcannon", 0)],
   itp_type_pistol|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_shoot_pistol|itcf_reload_pistol|itcf_carry_revolver_right, 1650,
   weight(3.2)|abundance(45)|difficulty(0)|spd_rtng(60)|shoot_speed(155)|max_ammo(2)|thrust_damage(41, pierce)|accuracy(72), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_bw_sawnoff_fire"), (position_move_x, pos1, 25), (position_move_y, pos1, 44), (particle_system_burst, "psys_pistol_smoke", pos1, 24), (particle_system_burst, "psys_muzzle_flash", pos1, 2)])]],

  # ---- Real AoE Mine Dynamite (Full AoE radius 360/450 kept, ~35% dmg & ammo=1!) ----
  ["kherg_dynamite", "[KHERG/WEST] Mine Black-Powder Dynamite Stick", [("wf_dynamite", 0), ("wf_dynamite", ixmesh_flying_ammo)],
   itp_type_thrown|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_throw_stone, 950,
   weight(1.2)|abundance(70)|difficulty(0)|spd_rtng(96)|shoot_speed(25)|weapon_length(8)|max_ammo(1)|thrust_damage(7, blunt)|accuracy(90), imodbits_missile,
   [(ti_on_missile_hit, [(store_trigger_param_1, ":shooter"), (call_script, "script_kherg_create_explosion", ":shooter", 360, 15, 24)])]],

  ["kherg_dynamite_big", "[KHERG/WEST] Heavy Blasting Powder Bundle", [("wf_dynamite_big", 0), ("wf_dynamite_big", ixmesh_flying_ammo)],
   itp_type_thrown|itp_merchandise|itp_primary|itp_bonus_against_shield, itcf_throw_stone, 1650,
   weight(2.8)|abundance(40)|difficulty(0)|spd_rtng(92)|shoot_speed(24)|weapon_length(10)|max_ammo(1)|thrust_damage(10, blunt)|accuracy(90), imodbits_missile,
   [(ti_on_missile_hit, [(store_trigger_param_1, ":shooter"), (call_script, "script_kherg_create_explosion", ":shooter", 450, 22, 33)])]],

  # ---- Native American Branch (T4-N Comanche Archers & T5-N Ghost-Dance Warbringers) ----
  ["kherg_ind_moccasins", "[KHERG/NATIVE] Beaded Plains Moccasins", [("kherg_ind_mokasin", 0)],
   itp_type_foot_armor|itp_merchandise|itp_attach_armature, 0, 560,
   weight(1.0)|abundance(75)|leg_armor(18)|difficulty(0), imodbits_cloth],

  ["kherg_ind_feather_hat", "[KHERG/NATIVE] Comanche War-Feather Headband", [("wf_indian_hat_a", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 580,
   weight(0.5)|abundance(70)|head_armor(26), imodbits_cloth],
  ["kherg_ind_redband", "[KHERG/NATIVE] Apache Crimson War-Bandana", [("kherg_ind_apacheredband", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 640,
   weight(0.6)|abundance(70)|head_armor(27), imodbits_cloth],
  ["kherg_ind_bandana_brown", "[KHERG/NATIVE] Plains Three-Feather Leather Bandana", [("kherg_ind_bandana_br", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 620,
   weight(0.6)|abundance(70)|head_armor(26), imodbits_cloth],
  ["kherg_ind_bandana_red", "[KHERG/NATIVE] Ghost-Dance Red Three-Feather Bandana", [("kherg_ind_bandana_rd", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1180,
   weight(0.7)|abundance(50)|head_armor(33), imodbits_armor],
  ["kherg_ind_chieftain_hat", "[KHERG/NATIVE] Sacred Spirit Long Warbonnet", [("wf_feathers", 0)],
   itp_type_head_armor|itp_merchandise|itp_attach_armature|itp_doesnt_cover_hair, 0, 1480,
   weight(0.9)|abundance(35)|head_armor(34), imodbits_armor],

  ["kherg_ind_warpaint_body", "[KHERG/NATIVE] Spirit-Painted Plains Harness", [("wf_indian_body", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1120,
   weight(2.8)|abundance(70)|body_armor(27)|leg_armor(13), imodbits_cloth],
  ["kherg_ind_apache_shirt_a", "[KHERG/NATIVE] Apache Rawhide Scout Shirt", [("wf_apache_vest_a", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1280,
   weight(3.2)|abundance(70)|body_armor(28)|leg_armor(14), imodbits_cloth],
  ["kherg_ind_apache_shirt_b", "[KHERG/NATIVE] Apache Buckskin Vest & Leggings", [("wf_apache_vest_b", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 1280,
   weight(3.2)|abundance(70)|body_armor(28)|leg_armor(14), imodbits_cloth],

  ["kherg_ind_boneplate_brown", "[KHERG/NATIVE] Beast-Bone Plated Rawhide Warcoat", [("kherg_ind_boneplate_br", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2650,
   weight(5.2)|abundance(45)|body_armor(37)|leg_armor(19)|difficulty(7), imodbits_armor],
  ["kherg_ind_boneplate_buckskin", "[KHERG/NATIVE] Beast-Bone Plated Ghost-Dance Coat", [("kherg_ind_boneplate_bk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2850,
   weight(5.4)|abundance(40)|body_armor(38)|leg_armor(20)|difficulty(8), imodbits_armor],
  ["kherg_ind_chief_outfit", "[KHERG/NATIVE] Ghost-Dance Warchief Fringed Armor", [("kherg_ind_chief_outfit", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 2550,
   weight(4.8)|abundance(45)|body_armor(36)|leg_armor(19)|difficulty(7), imodbits_armor],

  ["kherg_plains_bow", "[KHERG/NATIVE] Plains Sinew-Backed Shortbow", [("kherg_ind_bow_a", 0), ("kherg_ind_bowcase_a", ixmesh_carry)],
   itp_type_bow|itp_merchandise|itp_primary|itp_two_handed, itcf_shoot_bow|itcf_carry_bowcase_left|itcf_show_holster_when_drawn, 890,
   weight(1.2)|abundance(80)|difficulty(4)|spd_rtng(98)|shoot_speed(64)|thrust_damage(25, pierce)|accuracy(94), imodbits_crossbow],
  ["kherg_comanche_bow", "[KHERG/NATIVE] Comanche Ghost-Dance Composite Bow", [("kherg_ind_bow_b", 0), ("kherg_ind_bowcase_b", ixmesh_carry)],
   itp_type_bow|itp_merchandise|itp_primary|itp_two_handed, itcf_shoot_bow|itcf_carry_bowcase_left|itcf_show_holster_when_drawn, 1650,
   weight(1.3)|abundance(50)|difficulty(5)|spd_rtng(102)|shoot_speed(68)|thrust_damage(29, pierce)|accuracy(96), imodbits_crossbow],

  ["kherg_flint_arrows", "[KHERG/NATIVE] Barbed Flint Hunting Arrows", [("kherg_ind_arrow_b", 0), ("kherg_ind_arrow_b", ixmesh_flying_ammo), ("kherg_ind_quiver_b", ixmesh_carry)],
   itp_type_arrows|itp_merchandise|itp_default_ammo, itcf_carry_quiver_back, 420,
   weight(2.2)|abundance(85)|weapon_length(92)|max_ammo(32)|thrust_damage(4, pierce), imodbits_missile],
  ["kherg_poison_arrows", "[KHERG/NATIVE] Ghost-Venom Barbed War Arrows", [("kherg_ind_arrow_c", 0), ("kherg_ind_arrow_c", ixmesh_flying_ammo), ("kherg_ind_quiver_c", ixmesh_carry)],
   itp_type_arrows|itp_merchandise, itcf_carry_quiver_back, 780,
   weight(2.4)|abundance(55)|weapon_length(92)|max_ammo(34)|thrust_damage(7, pierce), imodbits_missile],

  ["kherg_gunstock_club", "[KHERG/NATIVE] Iron-Bladed Gunstock Warclub", [("kherg_ind_gunclub", 0)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_bonus_against_shield, itc_scimitar|itcf_carry_axe_left_hip, 920,
   weight(1.8)|abundance(65)|difficulty(8)|spd_rtng(96)|weapon_length(74)|swing_damage(34, blunt)|thrust_damage(24, pierce), imodbits_armor],
  ["kherg_war_tomahawk", "[KHERG/NATIVE] Heavy Blood-Iron Tomahawk", [("kherg_ind_tomahawk", 0)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_bonus_against_shield, itc_cleaver|itcf_carry_axe_left_hip, 980,
   weight(1.4)|abundance(65)|difficulty(8)|spd_rtng(98)|weapon_length(55)|swing_damage(36, cut), imodbits_armor],

  # ====================================================================
  # PHASE 2: K3 Lords (20 Frontier Marshals/Barons + 2 Native Warlords),
  # Handheld Gatling, 20 Ladies, 36 Town NPCs & 14 Village Elders
  # ====================================================================

  # ---- Handheld Cranked Gatling Gun & Horseback Baron Firearms ----
  ["kherg_hand_gatling", "[KHERG/WEST] Rail-Baron Hand-Cranked Gatling", [("kherg_gatling", 0)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield|itp_can_penetrate_shield,
   itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 9800,
   weight(11.0)|abundance(15)|difficulty(0)|spd_rtng(115)|shoot_speed(190)|max_ammo(24)|thrust_damage(27, pierce)|accuracy(83), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -10), (position_move_y, pos1, 130), (particle_system_burst, "psys_rifle_smoke", pos1, 14), (particle_system_burst, "psys_rifle_sparks", pos1, 10), (position_move_y, pos1, -20), (particle_system_burst, "psys_muzzle_flash", pos1, 2)])]],

  ["kherg_lord_colt1855", "[KHERG/WEST] Rail-Baron Colt M1855 Revolving Rifle", [("wf_colt1855", 0), ("wf_colt1855_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 3650,
   weight(4.0)|abundance(30)|difficulty(0)|spd_rtng(68)|shoot_speed(190)|max_ammo(6)|thrust_damage(37, pierce)|accuracy(89), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 115), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -25), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_lord_colt1855_alt", "[KHERG/WEST] Silver-Inlaid Colt M1855 Revolving Rifle", [("wf_colt1855alt", 0), ("wf_colt1855alt_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 4200,
   weight(4.1)|abundance(25)|difficulty(0)|spd_rtng(68)|shoot_speed(195)|max_ammo(6)|thrust_damage(39, pierce)|accuracy(90), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 115), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -25), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_lord_colt_carbine", "[KHERG/WEST] Marshal Colt Revolving Saddle Carbine", [("wf_colt1855carbine", 0), ("wf_colt1855carbine_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 3150,
   weight(3.5)|abundance(35)|difficulty(0)|spd_rtng(72)|shoot_speed(185)|max_ammo(6)|thrust_damage(35, pierce)|accuracy(87), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_030"), (position_move_x, pos1, -12), (position_move_y, pos1, 95), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -20), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_lord_winchester_horse", "[KHERG/WEST] Rail-Baron Engraved Winchester Carbine", [("wf_winchester_nickel", 0), ("wf_winchester_nickel_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 3850,
   weight(3.8)|abundance(25)|difficulty(0)|spd_rtng(66)|shoot_speed(195)|max_ammo(15)|thrust_damage(38, pierce)|accuracy(90), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_rifle_shot_006"), (position_move_x, pos1, -12), (position_move_y, pos1, 125), (particle_system_burst, "psys_rifle_smoke", pos1, 12), (position_move_y, pos1, -25), (particle_system_burst, "psys_muzzle_flash", pos1, 1)])]],

  ["kherg_lord_coach_shotgun", "[KHERG/WEST] Mounted Marshal Coach Shotgun", [("wf_shotgun8", 0), ("wf_shotgun8_inv", ixmesh_inventory)],
   itp_type_musket|itp_merchandise|itp_primary|itp_two_handed|itp_bonus_against_shield, itcf_shoot_musket|itcf_reload_musket|itcf_carry_crossbow_back, 3250,
   weight(3.9)|abundance(30)|difficulty(0)|spd_rtng(62)|shoot_speed(170)|max_ammo(2)|thrust_damage(42, pierce)|accuracy(78), imodbits_crossbow,
   [(ti_on_weapon_attack, [(play_sound, "snd_bw_shotgun_fire"), (position_move_x, pos1, -12), (position_move_y, pos1, 110), (particle_system_burst, "psys_rifle_sparks", pos1, 14), (particle_system_burst, "psys_pistol_smoke", pos1, 20), (position_move_y, pos1, -20), (particle_system_burst, "psys_muzzle_flash", pos1, 2)])]],

  # ---- Frontier Cavalry Sabres & Baron Gloves & Native Warlord Boots ----
  ["kherg_cavalry_sabre", "[KHERG/WEST] Frontier Heavy Cavalry Sabre", [("kherg_m1862_sabre", 0), ("kherg_scab_m1862_sabre", ixmesh_carry)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_wooden_parry, itc_scimitar|itcf_carry_sword_left_hip|itcf_show_holster_when_drawn, 1850,
   weight(1.9)|abundance(50)|difficulty(8)|spd_rtng(98)|weapon_length(96)|swing_damage(38, cut)|thrust_damage(29, pierce), imodbits_armor],
  ["kherg_eaglehead_sabre", "[KHERG/WEST] Rail-Baron Eagle-Pommel Officer Sabre", [("kherg_eaglehead_sword", 0), ("kherg_scab_eaglehead_sword", ixmesh_carry)],
   itp_type_one_handed_wpn|itp_merchandise|itp_primary|itp_wooden_parry, itc_scimitar|itcf_carry_sword_left_hip|itcf_show_holster_when_drawn, 2650,
   weight(1.7)|abundance(35)|difficulty(8)|spd_rtng(102)|weapon_length(94)|swing_damage(39, cut)|thrust_damage(32, pierce), imodbits_armor],

  ["kherg_cavalry_gloves", "[KHERG/WEST] Frontier Riding Leather Gloves", [("leather_gloves_L", 0)],
   itp_type_hand_armor|itp_merchandise|itp_civilian, 0, 520,
   weight(0.5)|abundance(80)|body_armor(5)|difficulty(0), imodbits_cloth],
  ["kherg_marshal_gloves", "[KHERG/WEST] Iron-Knuckled Marshal Gauntlets", [("leather_gloves_L", 0)],
   itp_type_hand_armor|itp_merchandise, 0, 1180,
   weight(0.9)|abundance(55)|body_armor(8)|difficulty(0), imodbits_armor],

  ["kherg_ind_moccasins_civ", "[KHERG/NATIVE] Ceremonial Softskin Moccasins", [("kherg_ind_mokasin", 0)],
   itp_type_foot_armor|itp_merchandise|itp_attach_armature|itp_civilian, 0, 340,
   weight(0.7)|abundance(75)|leg_armor(10)|difficulty(0), imodbits_cloth],
  ["kherg_ind_lord_moccasins", "[KHERG/NATIVE] War-Chief Reinforced Plains Moccasins", [("kherg_ind_mokasin", 0)],
   itp_type_foot_armor|itp_merchandise|itp_attach_armature, 0, 1280,
   weight(1.2)|abundance(40)|leg_armor(22)|difficulty(0), imodbits_armor],

  # ---- Native Warlord Warhorses & Hero Mounts ----
  ["kherg_apache_warhorse", "[KHERG/NATIVE] Apache War-Painted Pinto Charger", [("kherg_ind_war_painthorse", 0)],
   itp_type_horse|itp_merchandise, 0, 2950,
   abundance(30)|hit_points(175)|body_armor(24)|difficulty(4)|horse_speed(44)|horse_maneuver(48)|horse_charge(26)|horse_scale(102), imodbits_none],
  ["kherg_comanche_warhorse", "[KHERG/NATIVE] Comanche Spirit-Feathered Mustang", [("kherg_ind_brown_mustang", 0)],
   itp_type_horse|itp_merchandise, 0, 3250,
   abundance(25)|hit_points(185)|body_armor(26)|difficulty(4)|horse_speed(46)|horse_maneuver(50)|horse_charge(28)|horse_scale(102), imodbits_none],

  # ---- Native Warlord Battle Warbonnets & Civilian Bandanas ----
  ["kherg_apache_warbonnet", "[KHERG/NATIVE] Apache Grand White-Eagle Warbonnet", [("kherg_ind_apache_warbonnet", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 2650,
   weight(1.1)|abundance(25)|head_armor(42), imodbits_armor],
  ["kherg_comanche_warbonnet", "[KHERG/NATIVE] Comanche Golden-Eagle Sovereign Warbonnet", [("kherg_ind_comanche_warbonnet", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 2850,
   weight(1.1)|abundance(25)|head_armor(43), imodbits_armor],
  ["kherg_ind_redband_civ", "[KHERG/NATIVE] Apache Ceremonial War-Bandana", [("kherg_ind_apacheredband", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 320,
   weight(0.4)|abundance(70)|head_armor(14), imodbits_cloth],
  ["kherg_ind_bandana_civ", "[KHERG/NATIVE] Plains Feast Feather-Bandana", [("kherg_ind_bandana_rd", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 340,
   weight(0.4)|abundance(70)|head_armor(14), imodbits_cloth],

  ["kherg_ind_lord_boneplate", "[KHERG/NATIVE] Chief Sacred Bone-Plated War-Harness", [("kherg_ind_boneplate_bk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4800,
   weight(5.8)|abundance(20)|body_armor(46)|leg_armor(24)|difficulty(8), imodbits_armor],
  ["kherg_ind_lord_chief_coat", "[KHERG/NATIVE] Comanche Sovereign Fringed War-Robe", [("kherg_ind_chief_outfit", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4600,
   weight(5.4)|abundance(20)|body_armor(45)|leg_armor(23)|difficulty(8), imodbits_armor],
  ["kherg_ind_civ_shirt_a", "[KHERG/NATIVE] Apache Ceremonial Buckskin Attire", [("wf_apache_vest_a", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 680,
   weight(2.2)|abundance(60)|body_armor(16)|leg_armor(8)|difficulty(0), imodbits_cloth],
  ["kherg_ind_civ_shirt_b", "[KHERG/NATIVE] Comanche Feast Buckskin Tunic", [("wf_apache_vest_b", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 680,
   weight(2.2)|abundance(60)|body_armor(16)|leg_armor(8)|difficulty(0), imodbits_cloth],

  # ---- 20 Baron / Marshal Male Hats (Battle H=37..44, Civilian H=12..18) ----
  ["kherg_baron_hat_grey", "[KHERG/WEST] Silver-Baron Armored Grey Cowboy Hat", [("kherg_hat_grey_man", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1750,
   weight(1.4)|abundance(35)|head_armor(39)|body_armor(2), imodbits_armor],
  ["kherg_baron_hat_brn", "[KHERG/WEST] Rail-Baron Iron-Lined Brown Stetson", [("kherg_hat_brn_man", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1850,
   weight(1.4)|abundance(35)|head_armor(40)|body_armor(2), imodbits_armor],
  ["kherg_baron_hat_blk", "[KHERG/WEST] Ironclad Sheriff Black Stetson", [("kherg_hat_blk_man", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 2050,
   weight(1.5)|abundance(30)|head_armor(42)|body_armor(2), imodbits_armor],
  ["kherg_baron_hat_bandit", "[KHERG/WEST] Badlands Armored Black Widebrim", [("kherg_hat_bandit_blk", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1920,
   weight(1.5)|abundance(30)|head_armor(41)|body_armor(2), imodbits_armor],
  ["kherg_baron_tophat_blk", "[KHERG/WEST] Khanate Iron-Crowned Black Top Hat", [("kherg_tophat_blk", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 2400,
   weight(1.6)|abundance(25)|head_armor(44)|body_armor(3), imodbits_armor],
  ["kherg_baron_tophat_wht", "[KHERG/WEST] Rail-Magnate Reinforced Ivory Top Hat", [("kherg_tophat_wht", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 2250,
   weight(1.6)|abundance(25)|head_armor(42)|body_armor(2), imodbits_armor],
  ["kherg_baron_campaign_brn", "[KHERG/WEST] Frontier Marshal Brown Campaign Hat", [("kherg_campaign_brn", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1680,
   weight(1.3)|abundance(40)|head_armor(38)|body_armor(1), imodbits_armor],
  ["kherg_baron_campaign_gry", "[KHERG/WEST] Badlands Ranger Grey Campaign Hat", [("kherg_campaign_gry", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1680,
   weight(1.3)|abundance(40)|head_armor(38)|body_armor(1), imodbits_armor],
  ["kherg_baron_campaign_blk", "[KHERG/WEST] Crimson-Banded Armored Marshal Hat", [("kherg_campaign_blk", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1980,
   weight(1.4)|abundance(30)|head_armor(41)|body_armor(2), imodbits_armor],
  ["kherg_baron_undertaker", "[KHERG/WEST] Undertaker Reinforced Tall-Crown Hat", [("kherg_undertaker_hat", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1950,
   weight(1.4)|abundance(30)|head_armor(41)|body_armor(2), imodbits_armor],
  ["kherg_baron_sombrero_gold", "[KHERG/WEST] El-Dorado Armored Silver-Laced Sombrero", [("wf_ym_sombrero_large_dec_black", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1880,
   weight(1.5)|abundance(30)|head_armor(40)|body_armor(2), imodbits_armor],
  ["kherg_baron_sombrero_wht", "[KHERG/WEST] White-Gold Frontier Baron Sombrero", [("wf_ym_sombrero_large_dec_felt", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair, 0, 1820,
   weight(1.5)|abundance(30)|head_armor(39)|body_armor(2), imodbits_armor],

  ["kherg_civ_hat_grey", "[KHERG/CIV] Gentleman Grey Cowboy Hat", [("kherg_hat_grey_man", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 320,
   weight(0.6)|abundance(80)|head_armor(14), imodbits_cloth],
  ["kherg_civ_hat_brn", "[KHERG/CIV] Gentleman Brown Cowboy Hat", [("kherg_hat_brn_man", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 320,
   weight(0.6)|abundance(80)|head_armor(14), imodbits_cloth],
  ["kherg_civ_hat_blk", "[KHERG/CIV] Gentleman Black Dress Stetson", [("kherg_hat_blk_man", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 380,
   weight(0.6)|abundance(70)|head_armor(16), imodbits_cloth],
  ["kherg_civ_hat_bandit", "[KHERG/CIV] Frontier Velvet Widebrim Hat", [("kherg_hat_bandit_blk", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 360,
   weight(0.6)|abundance(70)|head_armor(15), imodbits_cloth],
  ["kherg_civ_tophat_blk", "[KHERG/CIV] Rail-Magnate Silk Black Top Hat", [("kherg_tophat_blk", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 560,
   weight(0.7)|abundance(55)|head_armor(18), imodbits_cloth],
  ["kherg_civ_tophat_wht", "[KHERG/CIV] Rail-Magnate Silk Ivory Top Hat", [("kherg_tophat_wht", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 540,
   weight(0.7)|abundance(55)|head_armor(18), imodbits_cloth],
  ["kherg_civ_campaign_brn", "[KHERG/CIV] Marshal Dress Brown Campaign Hat", [("kherg_campaign_brn", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 290,
   weight(0.6)|abundance(80)|head_armor(13), imodbits_cloth],
  ["kherg_civ_campaign_gry", "[KHERG/CIV] Steward Grey Felt Campaign Hat", [("kherg_campaign_gry", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 290,
   weight(0.6)|abundance(80)|head_armor(13), imodbits_cloth],
  ["kherg_civ_campaign_blk", "[KHERG/CIV] Saloon-Baron Red-Banded Felt Hat", [("kherg_campaign_blk", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 340,
   weight(0.6)|abundance(70)|head_armor(15), imodbits_cloth],
  ["kherg_civ_undertaker", "[KHERG/CIV] Tombstone Undertaker Tall Hat", [("kherg_undertaker_hat", 0)],
   itp_type_head_armor|itp_merchandise|itp_covers_hair|itp_civilian, 0, 390,
   weight(0.7)|abundance(65)|head_armor(16), imodbits_cloth],

  # ---- 14 Baron/Marshal Coats (Paired Battle B=41..52 civ=0 + Civilian B=12..24 civ=1) ----
  ["kherg_baron_marshal", "[KHERG/WEST] Supreme Star-Marshal Armored Frock", [("kherg_hero_marshal", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 5600,
   weight(11.5)|abundance(20)|body_armor(51)|leg_armor(25)|difficulty(9), imodbits_armor],
  ["kherg_baron_plaid_trench", "[KHERG/WEST] Rail-Baron Armored Plaid Greatcoat", [("kherg_hero_plaid_trench", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4800,
   weight(10.5)|abundance(25)|body_armor(48)|leg_armor(24)|difficulty(9), imodbits_armor],
  ["kherg_baron_slate_trench", "[KHERG/WEST] Silver-Mine Armored Slate Trenchcoat", [("kherg_hero_slate_trench", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 5100,
   weight(11.0)|abundance(25)|body_armor(49)|leg_armor(24)|difficulty(9), imodbits_armor],
  ["kherg_baron_tailcoat_blk", "[KHERG/WEST] Rail-Syndicate Iron-Lined Tailcoat", [("kherg_hero_tailcoat_blk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4650,
   weight(10.0)|abundance(25)|body_armor(47)|leg_armor(23)|difficulty(9), imodbits_armor],
  ["kherg_baron_tailcoat_brn", "[KHERG/WEST] Copper-Claim Armored Banker Frock", [("kherg_hero_tailcoat_brn", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4350,
   weight(9.5)|abundance(30)|body_armor(45)|leg_armor(22)|difficulty(8), imodbits_armor],
  ["kherg_baron_tailcoat_gry", "[KHERG/WEST] Tombstone Armored Grey Magnate Coat", [("kherg_hero_tailcoat_gry", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4350,
   weight(9.5)|abundance(30)|body_armor(45)|leg_armor(22)|difficulty(8), imodbits_armor],
  ["kherg_baron_vestcoat_blk", "[KHERG/WEST] Black-Iron Armored Sheriff Longcoat", [("kherg_hero_vestcoat_blk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4550,
   weight(9.8)|abundance(30)|body_armor(46)|leg_armor(23)|difficulty(8), imodbits_armor],
  ["kherg_baron_vestcoat_brn", "[KHERG/WEST] Canyon-Claim Armored Duster Longcoat", [("kherg_hero_vestcoat_brn", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4250,
   weight(9.2)|abundance(30)|body_armor(44)|leg_armor(22)|difficulty(8), imodbits_armor],
  ["kherg_baron_vestcoat_tan", "[KHERG/WEST] Frontier Surveyor Armored Tan Coat", [("kherg_hero_vestcoat_tan", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4150,
   weight(9.0)|abundance(35)|body_armor(43)|leg_armor(21)|difficulty(8), imodbits_armor],
  ["kherg_baron_gunslinger_blk", "[KHERG/WEST] El-Dorado Armored Black Gambler Coat", [("kherg_hero_gunslinger_blk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4950,
   weight(10.0)|abundance(25)|body_armor(48)|leg_armor(24)|difficulty(9), imodbits_armor],
  ["kherg_baron_gunslinger_wht", "[KHERG/WEST] Badlands Armored Gunslinger Vest & Spurs", [("kherg_hero_gunslinger_wht", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3850,
   weight(8.0)|abundance(35)|body_armor(42)|leg_armor(21)|difficulty(8), imodbits_armor],
  ["kherg_baron_gunslinger_bst", "[KHERG/WEST] Redrock Armored Sheriff Vest & Denim", [("kherg_hero_gunslinger_bst", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 3950,
   weight(8.2)|abundance(35)|body_armor(42)|leg_armor(21)|difficulty(8), imodbits_armor],
  ["kherg_baron_gunslinger_red", "[KHERG/WEST] Crimson-Shirt Armored Bounty-Captain Gear", [("kherg_hero_gunslinger_red", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4050,
   weight(8.5)|abundance(35)|body_armor(43)|leg_armor(21)|difficulty(8), imodbits_armor],
  ["kherg_baron_vaquero_red", "[KHERG/WEST] Red-Sash Borderland Vaquero Plate-Coat", [("kherg_hero_vaquero_red", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs, 0, 4150,
   weight(8.6)|abundance(35)|body_armor(43)|leg_armor(22)|difficulty(8), imodbits_armor],

  ["kherg_civ_marshal", "[KHERG/CIV] Frontier Marshal Dress Frock", [("kherg_hero_marshal", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1280,
   weight(3.2)|abundance(60)|body_armor(22)|leg_armor(12)|difficulty(0), imodbits_cloth],
  ["kherg_civ_plaid_trench", "[KHERG/CIV] Gentleman Tartan Frock & Trench", [("kherg_hero_plaid_trench", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1180,
   weight(3.0)|abundance(65)|body_armor(20)|leg_armor(11)|difficulty(0), imodbits_cloth],
  ["kherg_civ_slate_trench", "[KHERG/CIV] Rail-Baron Slate Silk-Vest Trench", [("kherg_hero_slate_trench", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1250,
   weight(3.1)|abundance(60)|body_armor(21)|leg_armor(12)|difficulty(0), imodbits_cloth],
  ["kherg_civ_tailcoat_blk", "[KHERG/CIV] Magistrate Black Dress Tailcoat", [("kherg_hero_tailcoat_blk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1120,
   weight(2.8)|abundance(70)|body_armor(18)|leg_armor(10)|difficulty(0), imodbits_cloth],
  ["kherg_civ_tailcoat_brn", "[KHERG/CIV] Merchant Banker Chestnut Frock", [("kherg_hero_tailcoat_brn", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1080,
   weight(2.8)|abundance(70)|body_armor(17)|leg_armor(10)|difficulty(0), imodbits_cloth],
  ["kherg_civ_tailcoat_gry", "[KHERG/CIV] Assayer Grey Wool Frock Coat", [("kherg_hero_tailcoat_gry", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1080,
   weight(2.8)|abundance(70)|body_armor(17)|leg_armor(10)|difficulty(0), imodbits_cloth],
  ["kherg_civ_vestcoat_blk", "[KHERG/CIV] Black Frontier Gentleman Longcoat", [("kherg_hero_vestcoat_blk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1150,
   weight(2.9)|abundance(65)|body_armor(19)|leg_armor(11)|difficulty(0), imodbits_cloth],
  ["kherg_civ_vestcoat_brn", "[KHERG/CIV] Canyon Brown Frontier Longcoat", [("kherg_hero_vestcoat_brn", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1040,
   weight(2.7)|abundance(70)|body_armor(16)|leg_armor(9)|difficulty(0), imodbits_cloth],
  ["kherg_civ_vestcoat_tan", "[KHERG/CIV] Slate-Tan Mining Foreman Coat", [("kherg_hero_vestcoat_tan", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 980,
   weight(2.6)|abundance(75)|body_armor(15)|leg_armor(9)|difficulty(0), imodbits_cloth],
  ["kherg_civ_gunslinger_blk", "[KHERG/CIV] Saloon-Baron Watch-Chain Suit", [("kherg_hero_gunslinger_blk", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1220,
   weight(2.8)|abundance(60)|body_armor(20)|leg_armor(11)|difficulty(0), imodbits_cloth],
  ["kherg_civ_gunslinger_wht", "[KHERG/CIV] Ranch-Foreman White Suspenders Attire", [("kherg_hero_gunslinger_wht", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 720,
   weight(2.2)|abundance(80)|body_armor(12)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_civ_gunslinger_bst", "[KHERG/CIV] Cattle-Baron Tan Vest & Jeans", [("kherg_hero_gunslinger_bst", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 760,
   weight(2.3)|abundance(80)|body_armor(13)|leg_armor(8)|difficulty(0), imodbits_cloth],
  ["kherg_civ_gunslinger_red", "[KHERG/CIV] Desert Marshal Crimson Shirt & Vest", [("kherg_hero_gunslinger_red", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 790,
   weight(2.4)|abundance(80)|body_armor(14)|leg_armor(8)|difficulty(0), imodbits_cloth],
  ["kherg_civ_vaquero_red", "[KHERG/CIV] Vaquero Festive Red Shirt Suit", [("kherg_hero_vaquero_red", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 820,
   weight(2.5)|abundance(75)|body_armor(14)|leg_armor(8)|difficulty(0), imodbits_cloth],

  # ---- 21 Lady & Female NPC Dresses + 4 Clean Lady Hats ----
  ["kherg_lady_hat1_cream", "[KHERG/LADY] Frontier Silk Pillbox & Feather Hat", [("kherg_lady_hat1_cream", 0)],
   itp_type_head_armor|itp_merchandise|itp_doesnt_cover_hair|itp_civilian, 0, 420,
   weight(0.4)|abundance(65)|head_armor(8), imodbits_cloth],
  ["kherg_lady_hat2_cream", "[KHERG/LADY] El-Dorado Plumed Riding Hat", [("kherg_lady_hat2_cream", 0)],
   itp_type_head_armor|itp_merchandise|itp_doesnt_cover_hair|itp_civilian, 0, 460,
   weight(0.4)|abundance(60)|head_armor(9), imodbits_cloth],
  ["kherg_lady_hat1_crimson", "[KHERG/LADY] Crimson-Ribboned Salon Hat", [("kherg_lady_hat1_crimson", 0)],
   itp_type_head_armor|itp_merchandise|itp_doesnt_cover_hair|itp_civilian, 0, 450,
   weight(0.4)|abundance(60)|head_armor(8), imodbits_cloth],
  ["kherg_lady_hat2_navy", "[KHERG/LADY] Sapphire-Plumed Salon Hat", [("kherg_lady_hat2_navy", 0)],
   itp_type_head_armor|itp_merchandise|itp_doesnt_cover_hair|itp_civilian, 0, 480,
   weight(0.4)|abundance(60)|head_armor(9), imodbits_cloth],

  ["kherg_lady_ind_white", "[KHERG/NATIVE] Apache Pearl-Beaded Buckskin Dress", [("kherg_dress_ind_white", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1180,
   weight(2.2)|abundance(40)|body_armor(14)|leg_armor(8)|difficulty(0), imodbits_cloth],
  ["kherg_lady_ind_buff", "[KHERG/NATIVE] Comanche Golden-Fringed Buckskin Dress", [("kherg_dress_ind_buff", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1180,
   weight(2.2)|abundance(40)|body_armor(14)|leg_armor(8)|difficulty(0), imodbits_cloth],
  ["kherg_lady_ind_fur", "[KHERG/NATIVE] Plains Winter Pelt Buckskin Dress", [("kherg_dress_ind_fur", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1280,
   weight(2.6)|abundance(35)|body_armor(16)|leg_armor(9)|difficulty(0), imodbits_cloth],

  ["kherg_lady_col_crimson", "[KHERG/LADY] Redrock Crimson & Apron Frontier Gown", [("kherg_dress_col_crimson", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 820,
   weight(2.0)|abundance(70)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],
  ["kherg_lady_col_navy", "[KHERG/LADY] Navy Colonial Homestead Dress", [("kherg_dress_col_navy", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 820,
   weight(2.0)|abundance(70)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],
  ["kherg_lady_col_emerald", "[KHERG/LADY] Emerald-Velvet Frontier Dress", [("kherg_dress_col_emerald", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 860,
   weight(2.0)|abundance(65)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],
  ["kherg_lady_col_plum", "[KHERG/LADY] Plum-Velvet Frontier Gown", [("kherg_dress_col_plum", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 880,
   weight(2.0)|abundance(65)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],
  ["kherg_lady_col_ochre", "[KHERG/LADY] Sunflower-Gold Homestead Gown", [("kherg_dress_col_ochre", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 860,
   weight(2.0)|abundance(65)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],

  ["kherg_lady_ranch_plaid", "[KHERG/LADY] Green-Tartan Ranch Shirt & Denim", [("kherg_dress_ranch_plaid", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 680,
   weight(1.8)|abundance(75)|body_armor(11)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_lady_ranch_tan", "[KHERG/LADY] Desert-Plaid Rancher Shirt & Jeans", [("kherg_dress_ranch_tan", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 680,
   weight(1.8)|abundance(75)|body_armor(11)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_lady_outlaw_denim", "[KHERG/LADY] Silver-Spur Corset & Frontier Denim", [("kherg_dress_outlaw_denim", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 960,
   weight(2.1)|abundance(60)|body_armor(13)|leg_armor(8)|difficulty(0), imodbits_cloth],

  ["kherg_lady_court_sapphire", "[KHERG/LADY] El-Dorado Sapphire Brocade Gown", [("kherg_dress_court_sapphire", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1480,
   weight(2.4)|abundance(45)|body_armor(12)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_lady_court_amber", "[KHERG/LADY] Gold-Rush Amber Silk Salon Gown", [("kherg_dress_court_amber", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1520,
   weight(2.4)|abundance(45)|body_armor(12)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_lady_court_teal", "[KHERG/LADY] Rail-Magnate Teal Damask Gown", [("kherg_dress_court_teal", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1480,
   weight(2.4)|abundance(45)|body_armor(12)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_lady_court_ruby", "[KHERG/LADY] Crimson-Brocade Grand Salon Gown", [("kherg_dress_court_ruby", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1560,
   weight(2.4)|abundance(40)|body_armor(12)|leg_armor(7)|difficulty(0), imodbits_cloth],
  ["kherg_lady_court_violet", "[KHERG/LADY] Amethyst Silk Frontier Estate Gown", [("kherg_dress_court_violet", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1560,
   weight(2.4)|abundance(40)|body_armor(12)|leg_armor(7)|difficulty(0), imodbits_cloth],

  ["kherg_lady_urban_ivory", "[KHERG/LADY] Tulga Ivory & Teal Ribbon City Dress", [("kherg_dress_urban_ivory", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1080,
   weight(2.0)|abundance(60)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],
  ["kherg_lady_urban_sage", "[KHERG/LADY] Sage-Green Frontier Town Dress", [("kherg_dress_urban_sage", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 1020,
   weight(2.0)|abundance(65)|body_armor(10)|leg_armor(6)|difficulty(0), imodbits_cloth],
  ["kherg_lady_rural_olive", "[KHERG/LADY] Prairie Olive Skirt & Red Sash", [("kherg_dress_rural_olive", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 620,
   weight(1.8)|abundance(80)|body_armor(9)|leg_armor(5)|difficulty(0), imodbits_cloth],
  ["kherg_lady_rural_burgundy", "[KHERG/LADY] Prairie Burgundy Skirt & White Blouse", [("kherg_dress_rural_burgundy", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 640,
   weight(1.8)|abundance(75)|body_armor(9)|leg_armor(5)|difficulty(0), imodbits_cloth],
  ["kherg_lady_rural_slate", "[KHERG/LADY] Prairie Indigo-Slate Homestead Dress", [("kherg_dress_rural_slate", 0)],
   itp_type_body_armor|itp_merchandise|itp_covers_legs|itp_civilian, 0, 620,
   weight(1.8)|abundance(80)|body_armor(9)|leg_armor(5)|difficulty(0), imodbits_cloth],
]
'''
    with open(out_py, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Wrote {out_py}")


def wire_module_ini_and_items():
    ini_path = os.path.join(LAB_DIR, "module.ini")
    ini = open(ini_path, "r", encoding="utf-8").read()
    if "load_mod_resource = khergit_west_mat" not in ini:
        anchor = "load_mod_resource = vaegir_whiteguard_geo"
        assert anchor in ini, f"Missing {anchor} in module.ini"
        ini = ini.replace(anchor, anchor + "\nload_mod_resource = khergit_west_mat\nload_mod_resource = khergit_west_geo", 1)
        with open(ini_path, "w", encoding="utf-8") as f:
            f.write(ini)
        print("Registered khergit_west_mat/geo in module.ini")

    mi_path = os.path.join(MS_DIR, "module_items.py")
    mi = open(mi_path, "r", encoding="utf-8").read()
    imp = "from khergit_west_items import KHERGIT_WEST_ITEMS"
    if imp not in mi:
        mi = mi.replace("from vaegir_whiteguard_items import VAEGIR_WHITEGUARD_ITEMS",
                        "from vaegir_whiteguard_items import VAEGIR_WHITEGUARD_ITEMS\n" + imp, 1)
    block_tag = "# === BEGIN KHERGIT WEST IMPORT ==="
    if block_tag not in mi:
        anchor = '["ccoop_new_items_end"'
        assert anchor in mi, f"Missing {anchor} in module_items.py"
        block = "# === BEGIN KHERGIT WEST IMPORT ===\n] + KHERGIT_WEST_ITEMS + [\n# === END KHERGIT WEST IMPORT ===\n"
        mi = mi.replace(anchor, block + anchor, 1)
    with open(mi_path, "w", encoding="utf-8") as f:
        f.write(mi)
    print("Wired KHERGIT_WEST_ITEMS into module_system/module_items.py")


if __name__ == "__main__":
    pack_brf_assets()
    write_items_module()
    wire_module_ini_and_items()
