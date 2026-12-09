#!/usr/bin/env python3
"""
Migrate 1812 Russian Campaign Saint Petersburg hall (castle) to SnS_remake town_11 (Curaw/Kulao).

Saint Petersburg in 1812 mod is p_town_6.
SnS_remake town_11 = Curaw (库劳/Kulao) - the target town.

This script:
  1. Reads 1812 mod scn_town_6_castle.sco source file
  2. Remaps otype=0 props using SnS_remake ID_scene_props.py
  3. Drops ALL otype=2 items (SOP rule 3: cross-mod ot==2 must be dropped entirely)
  4. Sets up proper town EPs and passages for castle scene type
     - EP 0: player spawn with v2=3 passage to town_center
     - EP 8: seneschal (castle_inspect)
     - Passage v2=3 back to town_center
  5. Writes destination .sco file to SceneObj/
  6. Creates .orig_pre_<tag> backups of originals

Runs at the end of build.sh so 1812 .sco files always stay intact with exact
compiled Lab ID_scene_props.py & ID_items.py indices.
"""

import os
import sys
import re
import struct
import shutil

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, MS_ORIG_DIR, LAB_DIR, GAME_DIR

# --- 1812 mod source: Saint Petersburg castle (town_6) ---
DONOR_MOD = "1812 Russian Campaign v.1.0"
DONOR_DIR = os.path.join(GAME_DIR, "Modules", DONOR_MOD)
SRC_SCO = os.path.join(DONOR_DIR, "SceneObj", "scn_town_6_castle.sco")

# --- SnS_remake target: town_11 castle (Curaw/Kulao) ---
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
TAG = "1812_spb_to_town11_castle"

# --- Load SnS_remake ID maps ---
def load_id_map(path):
    """Load ID map from module_system/ID_*.py - returns (exact_dict, lower_dict)."""
    exact = {}
    lower = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                name, idx = m.group(1), int(m.group(2))
                exact[name] = idx
                lower[name.lower()] = (name, idx)
    return exact, lower

lab_props_exact, lab_props_lower = load_id_map(
    os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
)
lab_items_exact, lab_items_lower = load_id_map(
    os.path.join(LAB_DIR, "module_system", "ID_items.py")
)


def parse_sco(path):
    """Parse .sco file - returns (magic, ver, nobj, objs, tail)."""
    with open(path, "rb") as f:
        data = f.read()
    pos = 0
    m = struct.unpack_from("<i", data, pos)[0]
    pos += 4
    if m == -717:
        ver, nobj = struct.unpack_from("<ii", data, pos)
        pos += 8
    else:
        ver, nobj = 0, m
    objs = []
    for _ in range(nobj):
        ot, sid = struct.unpack_from("<ii", data, pos)
        pos += 8
        extra_and_mat = data[pos : pos + 52]
        pos += 52
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        sname = data[pos : pos + slen].decode("latin1", "replace")
        pos += slen
        var1 = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        var2 = 0
        if ver > 1:
            var2 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        scale = None
        if ver > 2:
            scale = data[pos : pos + 12]
            pos += 12
        objs.append([ot, sid, extra_and_mat, sname, var1, var2, scale])
    return m, ver, nobj, objs, data[pos:]


def write_sco(path, magic, ver, objs, tail):
    """Write .sco file from parsed objects and tail bytes."""
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, extra_and_mat, sname, var1, var2, scale in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(extra_and_mat)
        sb = sname.encode("latin1")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", var1))
        if ver > 1:
            out.extend(struct.pack("<i", var2))
        if ver > 2:
            out.extend(scale if scale is not None else struct.pack("<fff", 1.0, 1.0, 1.0))
    out.extend(tail)
    with open(path, "wb") as f:
        f.write(out)


def remap_props(objs, lab_props_lower, ver):
    """Remap otype=0 props by name lookup. Returns count of remapped props."""
    remapped = 0
    keep = []
    dropped = 0
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 0:
            keep.append(obj)
            continue
        # sname already has spr_ prefix from 1812 SCO
        if sname.lower().startswith("spr_"):
            cand = sname
        else:
            cand = "spr_" + sname
        hit = lab_props_lower.get(cand.lower())
        if not hit:
            # Try without spr_ prefix
            cand_no_spr = sname.lower()
            hit = lab_props_lower.get(cand_no_spr)
            if not hit:
                # Drop unmapped cross-mod prop (SOP rule 2: keeping wrong sid causes segfault)
                dropped += 1
                continue
        obj[1] = hit[1]  # remap sid to SnS_remake index
        # Update sname to the SnS_remake canonical form
        if ver > 3 and sname.lower().startswith("spr_"):
            obj[3] = hit[0]  # SnS_remake stores 'spr_name' format
        else:
            obj[3] = hit[0][4:] if hit[0].startswith("spr_") else hit[0]
        keep.append(obj)
        remapped += 1
    objs[:] = keep
    if dropped:
        print(f"  Dropped {dropped} unmapped cross-mod ot==0 props")
    return remapped


def remap_items(objs, lab_items_lower):
    """Drop ALL cross-mod otype=2 items.

    Per SOP rule 3: cross-mod ot==2 (scene ground items) must be DROPPED entirely,
    whether mapped or not. Keeping cross-mod items (even name-matched) triggers
    SCO Auditor 'unverified > 0' and can cause out-of-bounds access -> segfault.
    """
    dropped = 0
    keep = []
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 2:
            keep.append(obj)
            continue
        # SOP rule 3: drop ALL ot==2 items regardless of name mapping
        dropped += 1
    objs[:] = keep
    if dropped:
        print(f"  Dropped {dropped} cross-mod ot==2 items (SOP rule 3)")
    return dropped


def setup_town_eps_and_passages(objs, scene_type, ep_template_extra=None):
    """Set up proper town EPs and passages based on scene type."""
    # Remove any existing EP 0 first to start fresh
    objs[:] = [o for o in objs if not (o[0] == 1 and o[4] == 0)]

    # Determine EP extra template from existing EPs if not provided
    if ep_template_extra is None:
        eps = [o for o in objs if o[0] == 1]
        if eps:
            ep_template_extra = eps[0][2]
        else:
            ep_template_extra = bytearray(52)

    SCALE_ONE = struct.pack("<3f", 1.0, 1.0, 1.0)

    if scene_type == "castle":
        # Castle: player spawn EP 0 with v2=3 passage to town_center
        objs.append([1, 0, ep_template_extra, "spr_player", 0, 3, SCALE_ONE])
        # EP 8: seneschal (castle_inspect)
        objs.append([1, 0, ep_template_extra, "spr_player", 8, 0, SCALE_ONE])
        # Passages back to town_center
        objs.append([5, 0, bytearray(52), "passage", 0, 3, SCALE_ONE])


def main():
    assert os.path.isfile(SRC_SCO), f"Missing 1812 .sco: {SRC_SCO}"

    magic, ver, nobj, objs, tail = parse_sco(SRC_SCO)
    print(f"Parsed {SRC_SCO}: magic={magic}, ver={ver}, nobj={nobj}")

    props_remapped = remap_props(objs, lab_props_lower, ver)
    print(f"  Remapped {props_remapped} props")

    items_dropped = remap_items(objs, lab_items_lower)
    print(f"  Dropped {items_dropped} cross-mod ot==2 items")

    setup_town_eps_and_passages(objs, "castle")

    dst_path = os.path.join(LAB_SCO_DIR, f"scn_town_11_castle.sco")
    ensure_orig_backup(dst_path, TAG)
    write_sco(dst_path, magic, ver, objs, tail)
    print(f"Wrote {dst_path}")

    print(
        f"Injected 1812 Saint Petersburg castle -> SnS_remake town_11 castle "
        f"({props_remapped} props remapped, {items_dropped} items dropped)."
    )


def ensure_orig_backup(lab_path, tag):
    """Save destination original as *.orig_pre_<tag> if not exists."""
    bak = lab_path + f".orig_pre_{tag}"
    if not os.path.exists(bak) and os.path.exists(lab_path):
        shutil.copy2(lab_path, bak)
        print(f"  Backed up original: {bak}")


if __name__ == "__main__":
    main()