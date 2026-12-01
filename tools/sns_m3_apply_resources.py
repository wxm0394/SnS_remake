from pathlib import Path
#!/usr/bin/env python3
"""
M3 Builder: Port SnS Resource Layer (L0-L1) into SnS_remake on migrate/sns-full.
  1. No-overwrite copy of Music (79 missing OGGs), Sounds (93 missing files),
     UI BRFs (mypictures.brf, banners_b.brf, hud_hp_shadow.brf, map_flags_d.brf -> sns_map_flags_g.brf),
     and missing DDS textures referenced by mypictures.brf + banners_g + hud_hp_shadow + pic_losscard.
  2. Linux OpenGL safety: audit & regenerate full mipmaps on any newly copied DDS with mips <= 1.
  3. Register new BRFs in module.ini (idempotent).
  4. Update header_triggers.py (key_backspace alias).
  5. Update module_constants.py (25 formations-safe remapped slots, slot_item_sns_group + 8 bitmasks,
     61 SnS non-slot constants, banner range constants).
  6. Update module_animations.py (7 SnS animations in unused_human_anim_94..100).
  7. Update module_sounds.py (+63 SnS sounds).
  8. Update module_music.py (Option A: full 80 SnS tracks + 8 non-ambient Lab compat aliases).
  9. Update module_particle_systems.py (+psys_musket_smoke).
 10. Update module_map_icons.py (+icon_banner_137..142, +icon_temple).
 11. Update module_meshes.py (+banner_g11..16, +arms_g11..16, +307 SnS UI/story/tarot/HUD meshes).
 12. Update module_tableau_materials.py (+tableau_retired_troop).
"""
import ast
import csv
import json
import math
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys

from PIL import Image

LAB = pathlib.Path(__file__).resolve().parent.parent
SNS = pathlib.Path(str(Path(__file__).resolve().parent / "baseline_sns_id"))
ORIG = LAB.parent / "SolidAndShadeWB"
PLANS = LAB / "plans" / "sns_migration"
MS = LAB / "module_system"

sys.path.insert(0, str(LAB / "tools"))
sys.path.insert(0, str(SNS))
import fix_rigging_and_skin_shaders as frs


def load_id_set(path: pathlib.Path) -> set[str]:
    return set(re.findall(r"^([a-zA-Z0-9_]+)\s*=\s*\d+", path.read_text(encoding="utf-8", errors="ignore"), re.M))


def ensure_dds_mips(dds_path: pathlib.Path) -> bool:
    """If a DDS has <= 1 mipmap level, regenerate full mipmaps via ImageMagick convert."""
    if not dds_path.exists() or dds_path.stat().st_size < 128:
        return False
    with open(dds_path, "rb") as f:
        hdr = f.read(128)
    if hdr[:4] != b"DDS ":
        return False
    h, w, pitch, depth, mips = struct.unpack_from("<5I", hdr, 12)
    if mips >= 2 or max(w, h) <= 4:
        return False
    # Check pixel format fourcc for DXT1 vs DXT5
    fourcc = hdr[84:88]
    comp = "dxt5" if fourcc in (b"DXT3", b"DXT5") else "dxt1"
    target_mips = int(math.log2(max(w, h)))
    tmp_png = str(dds_path) + ".m3tmp.png"
    try:
        im = Image.open(dds_path)
        if comp == "dxt5" or im.mode in ("RGBA", "LA"):
            im = im.convert("RGBA")
            comp = "dxt5"
        else:
            im = im.convert("RGB")
        im.save(tmp_png, "PNG")
        subprocess.run(
            ["convert", tmp_png, "-define", f"dds:compression={comp}", "-define", f"dds:mipmaps={target_mips}", str(dds_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    finally:
        if os.path.exists(tmp_png):
            os.remove(tmp_png)


def step1_copy_binary_assets():
    # Music (Option A)
    (LAB / "Music").mkdir(exist_ok=True)
    m_copied = 0
    for src in sorted((ORIG / "Music").iterdir()):
        if src.is_file():
            dst = LAB / "Music" / src.name
            if not dst.exists():
                shutil.copy2(src, dst)
                m_copied += 1

    # Sounds
    (LAB / "Sounds").mkdir(exist_ok=True)
    s_copied = 0
    for src in sorted((ORIG / "Sounds").iterdir()):
        if src.is_file():
            dst = LAB / "Sounds" / src.name
            if not dst.exists():
                shutil.copy2(src, dst)
                s_copied += 1

    # UI BRFs (no overwrite)
    brf_pairs = [
        ("mypictures.brf", "mypictures.brf"),
        ("banners_b.brf", "banners_b.brf"),
        ("hud_hp_shadow.brf", "hud_hp_shadow.brf"),
        ("map_flags_d.brf", "sns_map_flags_g.brf"),
    ]
    b_copied = 0
    for src_nm, dst_nm in brf_pairs:
        dst = LAB / "Resource" / dst_nm
        if not dst.exists():
            shutil.copy2(ORIG / "Resource" / src_nm, dst)
            b_copied += 1

    # Collect all textures referenced by mypictures.brf + explicit UI textures
    needed_tex = {"banners_g.dds", "hud_hp_shadow.dds", "pic_losscard.dds"}
    secs = frs.parse_brf(str(ORIG / "Resource" / "mypictures.brf"), stop_on_unknown=True)
    for st, recs in secs:
        if st == "texture":
            for r in recs:
                nm = r["name"]
                needed_tex.add(nm if nm.lower().endswith(".dds") else nm + ".dds")

    # Build exact & case-insensitive lookups for Linux case-sensitive Warband!
    orig_tex_ci = {p.name.lower(): p for p in (ORIG / "Textures").iterdir() if p.is_file()}
    lab_tex_ci = {p.name.lower(): p for p in (LAB / "Textures").iterdir() if p.is_file()}
    lab_tex_exact = {p.name for p in (LAB / "Textures").iterdir() if p.is_file()}
    t_copied = 0
    t_case_fixed = 0
    t_mip_fixed = 0
    for tname in sorted(needed_tex):
        low = tname.lower()
        dst = LAB / "Textures" / tname
        if tname not in lab_tex_exact:
            if low in lab_tex_ci:
                # Linux case-sensitivity fix: symlink exact BRF-requested filename -> existing mixed-case file!
                src_existing = lab_tex_ci[low]
                if not dst.exists():
                    os.symlink(src_existing.name, dst)
                    t_case_fixed += 1
            elif low in orig_tex_ci:
                shutil.copy2(orig_tex_ci[low], dst)
                t_copied += 1
        # Audit mipmaps on real target file (follow symlink)
        real_p = dst.resolve() if dst.exists() else None
        if real_p and real_p.is_file():
            if ensure_dds_mips(real_p):
                t_mip_fixed += 1

    # Register in module.ini right after solidandshade2
    ini_path = LAB / "module.ini"
    ini_txt = ini_path.read_text(encoding="utf-8")
    add_res = ["mypictures", "banners_b", "hud_hp_shadow", "sns_map_flags_g"]
    to_add = [f"load_mod_resource = {r}" for r in add_res if f"load_mod_resource = {r}" not in ini_txt]
    if to_add:
        anchor = "load_mod_resource = solidandshade2"
        assert anchor in ini_txt, "Anchor solidandshade2 missing from module.ini"
        ini_txt = ini_txt.replace(anchor, anchor + "\n" + "\n".join(to_add), 1)
        ini_path.write_text(ini_txt, encoding="utf-8")

    print(f"[M3.1] Copied {m_copied} Music, {s_copied} Sounds, {b_copied} UI BRFs, {t_copied} Textures, +{t_case_fixed} Linux exact-case symlinks ({t_mip_fixed} DDS mipmaps regenerated); updated module.ini (+{len(to_add)} BRFs).")


def step2_headers():
    ht = MS / "header_triggers.py"
    txt = ht.read_text(encoding="utf-8")
    if "key_backspace" not in txt:
        txt += "\n# SnS migration alias\nkey_backspace = 0x0e\n"
        ht.write_text(txt, encoding="utf-8")
        print("[M3.2] Added key_backspace alias to header_triggers.py")


def step3_constants():
    slot_data = json.loads((PLANS / "slot_remap.json").read_text(encoding="utf-8"))
    grp_data = json.loads((PLANS / "item_groups.json").read_text(encoding="utf-8"))

    mc_path = MS / "module_constants.py"
    mc_txt = mc_path.read_text(encoding="utf-8")
    # Strip previous idempotent block if re-run
    marker_begin = "# === BEGIN SNS MIGRATION CONSTANTS & REMAPPED SLOTS ==="
    marker_end = "# === END SNS MIGRATION CONSTANTS & REMAPPED SLOTS ==="
    if marker_begin in mc_txt:
        mc_txt = re.sub(re.escape(marker_begin) + r".*?" + re.escape(marker_end) + r"\n?", "", mc_txt, flags=re.S)

    # Extract SnS-only non-slot constants from SnS/module_constants.py
    lab_defined = set(re.findall(r"^([a-zA-Z_]\w*)\s*=", mc_txt, re.M))
    sns_const_lines = (SNS / "module_constants.py").read_text(encoding="utf-8", errors="ignore").splitlines()
    non_slot_defs = []
    override_ranges = {
        "human_kingdoms_begin": '"fac_kingdom_1"',
        "human_kingdoms_end": '"fac_kingdom_6"',
        "kingdom_heroes_begin": '"trp_knight_1_1"',
        "kingdom_heroes_end": '"trp_kingdom_heroes_including_player_end"',
        "undead_lords_begin": '"trp_knight_6_1"',
        "undead_lords_end": '"trp_kingdom_1_pretender"',
    }
    for l in sns_const_lines:
        m = re.match(r"^\s*([a-zA-Z_]\w*)\s*=\s*(.+)$", l)
        if not m:
            continue
        k, val = m.group(1), m.group(2).split("#")[0].strip()
        if k.startswith("slot_") or k in lab_defined:
            continue
        if k in override_ranges:
            non_slot_defs.append(f"{k} = {override_ranges[k]}")
        else:
            non_slot_defs.append(f"{k} = {val}")

    # Build remapped SnS slot declarations
    slot_lines = []
    for k, info in sorted(slot_data["sns_only_remap"].items(), key=lambda kv: (kv[1]["obj_type"], kv[1]["lab_id"], kv[0])):
        if k not in lab_defined:
            slot_lines.append(f"{k} = {info['lab_id']}  # SnS original: {info['sns_id']} ({info['obj_type']})")

    # Build slot_item_sns_group & bitmasks
    grp_lines = [
        "",
        "# Item-group bitmask slot replacing 14 broken/reversed/bloated SnS inline itm_* ranges (K1-K5 read-only safe!)",
        f"slot_item_sns_group = {slot_data['slot_item_sns_group']}",
    ]
    for gname, ginfo in grp_data.items():
        grp_lines.append(f"{gname} = 0x{ginfo['bit']:x}  # {ginfo['begin']}..{ginfo['end']} ({len(ginfo['members'])} items)")

    block = "\n".join([
        "",
        marker_begin,
        "# Remapped SnS-only slots (strictly outside Lab module_constants + formations_v5 bounds)",
        *slot_lines,
        *grp_lines,
        "",
        "# SnS-only character backgrounds & gameplay constants",
        *non_slot_defs,
        marker_end,
        "",
    ])

    # Also update Lab banner range constants for the 6 added SnS banners (g11..g16 -> 137..142)
    mc_txt = mc_txt.replace('banner_meshes_end_minus_one = "mesh_banner_f21"', 'banner_meshes_end_minus_one = "mesh_banner_g16"')
    mc_txt = mc_txt.replace('banner_map_icons_end_minus_one = "icon_banner_136"', 'banner_map_icons_end_minus_one = "icon_banner_142"')
    mc_txt = mc_txt.replace("banners_end_offset = 136", "banners_end_offset = 142")

    mc_path.write_text(mc_txt.rstrip() + "\n" + block, encoding="utf-8")
    print(f"[M3.3] Updated module_constants.py (+{len(slot_lines)} remapped slots, +{len(grp_data)} item-group bitmasks, +{len(non_slot_defs)} constants, banner end -> g16/142).")


def step4_animations():
    sns_txt = (SNS / "module_animations.py").read_text(encoding="utf-8", errors="ignore")
    lab_path = MS / "module_animations.py"
    lab_txt = lab_path.read_text(encoding="utf-8")

    targets = [
        ("unused_human_anim_94", "bleeding"),
        ("unused_human_anim_95", "sitting_drinking_low"),
        ("unused_human_anim_96", "sitting_low"),
        ("unused_human_anim_97", "lute_sitting"),
        ("unused_human_anim_98", "lute_standing"),
        ("unused_human_anim_99", "lyre_sitting"),
        ("unused_human_anim_100", "lyre_standing"),
    ]
    replaced = 0
    for slot_nm, anim_nm in targets:
        if f'["{anim_nm}"' in lab_txt:
            continue
        m = re.search(rf'(\["{anim_nm}",.*?\n\s*\],)', sns_txt, re.S)
        if not m:
            # Handle single-line or last entry without trailing comma
            m = re.search(rf'(\["{anim_nm}",.*?\n\s*\])', sns_txt, re.S)
        assert m, f"Could not find animation {anim_nm} in SnS module_animations.py"
        entry = m.group(1)
        if not entry.rstrip().endswith(","):
            entry = entry.rstrip() + ","
        pat = re.compile(rf'^\s*\["{slot_nm}".*?\],', re.M)
        assert pat.search(lab_txt), f"Slot {slot_nm} not found in Lab module_animations.py"
        lab_txt = pat.sub(" " + entry, lab_txt, count=1)
        replaced += 1
    lab_path.write_text(lab_txt, encoding="utf-8")
    print(f"[M3.4] Updated module_animations.py (replaced {replaced} unused_human_anim_94..100 slots with 7 SnS animations).")


def step5_sounds():
    # Parse SnS module_sounds.py safely by loading its Python list
    ns_sns = {}
    exec((SNS / "header_sounds.py").read_text(encoding="utf-8", errors="ignore"), ns_sns)
    exec((SNS / "module_sounds.py").read_text(encoding="utf-8", errors="ignore"), ns_sns)
    sns_sounds = ns_sns["sounds"]

    lab_ids = load_id_set(MS / "ID_sounds.py")
    missing = [s for s in sns_sounds if f"snd_{s[0]}" not in lab_ids]

    lab_path = MS / "module_sounds.py"
    lab_txt = lab_path.read_text(encoding="utf-8")
    marker_b = "# === BEGIN SNS SOUNDS ==="
    marker_e = "# === END SNS SOUNDS ==="
    if marker_b in lab_txt:
        lab_txt = re.sub(re.escape(marker_b) + r".*?" + re.escape(marker_e) + r"\n?", "", lab_txt, flags=re.S)
        # Re-read existing sound names directly from text
        existing = set(re.findall(r'\(\s*"([^"]+)"\s*,', lab_txt))
        missing = [s for s in sns_sounds if s[0] not in existing]

    lines = [f" {marker_b}"]
    for nm, flags, files in missing:
        lines.append(f' ("{nm}", {flags}, {files!r}),')
    lines.append(f" {marker_e}")

    idx = lab_txt.rfind("]")
    assert idx != -1
    lab_txt = lab_txt[:idx] + "\n" + "\n".join(lines) + "\n" + lab_txt[idx:]
    lab_path.write_text(lab_txt, encoding="utf-8")
    print(f"[M3.5] Updated module_sounds.py (+{len(missing)} SnS sounds).")


def step6_music_option_a():
    """Option A: Full 80 SnS tracks (63 ambient + 17 mechanism) + 8 non-ambient Lab compat aliases."""
    sns_music_src = (SNS / "module_music.py").read_text(encoding="utf-8", errors="ignore")
    # Append 8 Native-named compatibility aliases (mtf_module_track ONLY -> zero ambient triggers!)
    compat = """
  # === LAB 1.174 SCRIPT COMPATIBILITY ALIASES (no ambient mtf_sit_* flags; SnS 63 ambient tracks play exclusively) ===
  ("bogus", "cant_find_this.ogg", mtf_module_track, 0),
  ("captured", "capture2.ogg", mtf_module_track, 0),
  ("coronation", "victorious_swadian2.ogg", mtf_module_track, 0),
  ("empty_village", "empty_village2.ogg", mtf_module_track, 0),
  ("escape", "escape2.ogg", mtf_module_track, 0),
  ("victorious_evil", "victorious_evil2.ogg", mtf_module_track, 0),
  ("victorious_neutral_1", "victorious_neutral_12.ogg", mtf_module_track, 0),
  ("wedding", "outdoor_beautiful_land2.ogg", mtf_module_track, 0),
"""
    idx = sns_music_src.rfind("]")
    assert idx != -1
    out = sns_music_src[:idx] + compat + sns_music_src[idx:]
    (MS / "module_music.py").write_text(out, encoding="utf-8")
    print("[M3.6] Replaced module_music.py with Option A (all 80 SnS tracks + 8 non-ambient Lab script aliases).")


def step7_particle_systems():
    sns_lines = (SNS / "module_particle_systems.py").read_text(encoding="utf-8", errors="ignore").splitlines()
    lab_path = MS / "module_particle_systems.py"
    lab_txt = lab_path.read_text(encoding="utf-8")
    if '"musket_smoke"' in lab_txt:
        print("[M3.7] psys_musket_smoke already present.")
        return
    hit = next((l for l in sns_lines if '"musket_smoke"' in l), None)
    assert hit, "musket_smoke not found in SnS module_particle_systems.py"
    idx = lab_txt.rfind("]")
    lab_txt = lab_txt[:idx] + "\n    # === SNS MIGRATION PARTICLE ===\n    " + hit.strip() + "\n" + lab_txt[idx:]
    lab_path.write_text(lab_txt, encoding="utf-8")
    print("[M3.7] Appended psys_musket_smoke to module_particle_systems.py.")


def step8_map_icons():
    lab_path = MS / "module_map_icons.py"
    lab_txt = lab_path.read_text(encoding="utf-8")
    if '"banner_137"' not in lab_txt:
        anchor = '("banner_136",0,"map_flag_15", banner_scale,0),'
        assert anchor in lab_txt, "banner_136 anchor missing"
        banners_g = "\n".join([
            anchor,
            '  # === SNS BANNERS g11..g16 (map_flag_74..79 from sns_map_flags_g.brf) ===',
            '  ("banner_137",0,"map_flag_74", banner_scale,0),',
            '  ("banner_138",0,"map_flag_75", banner_scale,0),',
            '  ("banner_139",0,"map_flag_76", banner_scale,0),',
            '  ("banner_140",0,"map_flag_77", banner_scale,0),',
            '  ("banner_141",0,"map_flag_78", banner_scale,0),',
            '  ("banner_142",0,"map_flag_79", banner_scale,0),',
        ])
        lab_txt = lab_txt.replace(anchor, banners_g, 1)
    if '"temple"' not in lab_txt:
        idx = lab_txt.rfind("]")
        lab_txt = lab_txt[:idx] + '  ("temple",mcn_no_shadow,"TempleIcon", 0.45, 0),\n' + lab_txt[idx:]
    lab_path.write_text(lab_txt, encoding="utf-8")
    print("[M3.8] Updated module_map_icons.py (+banner_137..142 contiguous after banner_136, +icon_temple).")


def step9_meshes():
    ns_sns = {}
    exec((SNS / "header_meshes.py").read_text(encoding="utf-8", errors="ignore"), ns_sns)
    exec((SNS / "module_meshes.py").read_text(encoding="utf-8", errors="ignore"), ns_sns)
    sns_meshes = ns_sns["meshes"]

    lab_path = MS / "module_meshes.py"
    lab_txt = lab_path.read_text(encoding="utf-8")
    existing = set(re.findall(r'^\s*\(\s*"([^"]+)"\s*,', lab_txt, re.M))

    banner_g = [m for m in sns_meshes if m[0].startswith("banner_g") and m[0] not in existing]
    arms_g = [m for m in sns_meshes if m[0].startswith("arms_g") and m[0] not in existing]
    others = [m for m in sns_meshes if m[0] not in existing and not m[0].startswith(("banner_g", "arms_g"))]

    def fmt_mesh(m):
        return f'  ("{m[0]}", {m[1]}, "{m[2]}", {m[3]}, {m[4]}, {m[5]}, {m[6]}, {m[7]}, {m[8]}, {m[9]}, {m[10]}, {m[11]}),'

    if banner_g:
        anchor = '  ("banner_f21", 0, "banner_a15", 0, 0, 0, -90, 0, 0, 1, 1, 1),'
        assert anchor in lab_txt, "banner_f21 tuple missing in Lab module_meshes.py"
        lab_txt = lab_txt.replace(anchor, anchor + "\n" + "\n".join(fmt_mesh(m) for m in banner_g), 1)
    if arms_g:
        anchor = '  ("arms_f21", 0, "banner_a15", 0, 0, 0, -90, 0, 0, 1, 1, 1),'
        assert anchor in lab_txt, "arms_f21 tuple missing in Lab module_meshes.py"
        lab_txt = lab_txt.replace(anchor, anchor + "\n" + "\n".join(fmt_mesh(m) for m in arms_g), 1)
    if others:
        idx = lab_txt.rfind("]")
        block = "\n  # === BEGIN SNS UI / STORY / TAROT / HUD MESHES ===\n" + "\n".join(fmt_mesh(m) for m in others) + "\n  # === END SNS UI / STORY / TAROT / HUD MESHES ===\n"
        lab_txt = lab_txt[:idx] + block + lab_txt[idx:]

    lab_path.write_text(lab_txt, encoding="utf-8")
    print(f"[M3.9] Updated module_meshes.py (+{len(banner_g)} banner_g, +{len(arms_g)} arms_g, +{len(others)} SnS UI meshes).")


def step10_tableau_materials():
    sns_txt = (SNS / "module_tableau_materials.py").read_text(encoding="utf-8", errors="ignore")
    lab_path = MS / "module_tableau_materials.py"
    lab_txt = lab_path.read_text(encoding="utf-8")
    if '"retired_troop"' in lab_txt:
        print("[M3.10] tableau_retired_troop already present.")
        return
    m = re.search(r'(\(\s*"retired_troop".*?\n\s*\)\s*,)', sns_txt, re.S)
    if not m:
        m = re.search(r'(\(\s*"retired_troop".*\)\s*,?\s*)\n\]', sns_txt, re.S)
    assert m, "retired_troop not found in SnS module_tableau_materials.py"
    entry = m.group(1).rstrip()
    if not entry.endswith(","):
        entry += ","
    idx = lab_txt.rfind("]")
    lab_txt = lab_txt[:idx] + "\n  # === SNS TABLEAU MATERIAL ===\n  " + entry + "\n" + lab_txt[idx:]
    lab_path.write_text(lab_txt, encoding="utf-8")
    print("[M3.10] Appended tableau_retired_troop to module_tableau_materials.py.")


def step11_update_checklist():
    csv_path = PLANS / "SnS_migration_checklist.csv"
    rows = list(csv.reader(open(csv_path, encoding="utf-8")))
    m3_cats = {"animations", "map_icons", "meshes", "music", "particle_systems", "sounds", "tableau_materials"}
    for r in rows[1:]:
        if r[0] in m3_cats:
            if r[1] in ("anim_unused_human_anim_44", "anim_unused_human_anim_45"):
                r[3] = "skipped (unused placeholder)"
            else:
                r[3] = "ported (M3)"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(rows)
    print("[M3.11] Updated SnS_migration_checklist.csv for M3.")


if __name__ == "__main__":
    step1_copy_binary_assets()
    step2_headers()
    step3_constants()
    step4_animations()
    step5_sounds()
    step6_music_option_a()
    step7_particle_systems()
    step8_map_icons()
    step9_meshes()
    step10_tableau_materials()
    step11_update_checklist()
