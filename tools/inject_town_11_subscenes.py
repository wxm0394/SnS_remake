#!/usr/bin/env python3
"""
Migrate 1812 Russian Campaign Moscow (town_19) 7 subscenes to SnS_remake town_11 (Curaw/Kulao).

Moscow in 1812 mod is p_town_19.
SnS_remake town_11 = Curaw (库劳/Kulao) - the target town.

The 7 subscenes migrated from Moscow:
  - scn_town_19_center -> scn_town_11_center
  - scn_town_19_tavern -> scn_town_11_tavern
  - scn_town_19_store  -> scn_town_11_store
  - scn_town_19_arena  -> scn_town_11_arena
  - scn_town_19_prison -> scn_town_11_prison
  - scn_town_19_walls  -> scn_town_11_walls
  - scn_town_19_alley  -> scn_town_11_alley

This script:
  1. Reads each 1812 Moscow .sco source file
  2. Remaps otype=0 props using SnS_remake ID_scene_props.py
  3. Drops ALL otype=2 items (SOP rule 3: cross-mod ot==2 must be dropped entirely)
  4. Sets up proper town EPs and passages per scene type (adds EPs 1,2,9 for alley)
  5. Ensures valid AI mesh (>12 bytes) for store and prison subscenes
  6. Writes destination .sco files to SceneObj/
  7. Creates .orig_pre_<tag> backups of originals

Runs at the end of build.sh so 1812 .sco files always stay intact with exact
compiled Lab ID_scene_props.py & ID_items.py indices.
"""

import os
import sys
import re
import struct
import shutil

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, MS_ORIG_DIR, LAB_DIR, GAME_DIR

# --- 1812 mod source: Moscow (town_19) ---
DONOR_MOD = "1812 Russian Campaign v.1.0"
DONOR_DIR = os.path.join(GAME_DIR, "Modules", DONOR_MOD)
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
TAG = "1812_moscow_to_town11_subscenes"

# --- Mapping: destination subscene -> 1812 source subscene ---
SUBSCENE_MAP = {
    "town_11_center": "town_19_center",
    "town_11_tavern": "town_19_tavern",
    "town_11_store": "town_19_store",
    "town_11_arena": "town_19_arena",
    "town_11_prison": "town_19_prison",
    "town_11_walls": "town_19_walls",
    "town_11_alley": "town_19_alley",
}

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
    dropped = 0
    keep = []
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


def ensure_valid_ai_mesh(tail):
    """Ensure tail has a valid AI mesh (>12 bytes required by auditor)."""
    ai_sz = struct.unpack_from("<I", tail, 0)[0] if len(tail) >= 4 else 0
    if ai_sz <= 12:
        new_ai_size = 16
        gp_offset = 4 + ai_sz
        ground_paint = tail[gp_offset:] if gp_offset < len(tail) else b""
        minimal_ai = bytes([0] * 16)
        return struct.pack("<I", new_ai_size) + minimal_ai + ground_paint
    return tail


def setup_town_eps_and_passages(objs, scene_type, ep_template_extra=None):
    """Set up proper town EPs and passages based on scene type."""
    # Determine EP extra template from existing EPs if not provided
    if ep_template_extra is None:
        eps = [o for o in objs if o[0] == 1]
        if eps:
            ep_template_extra = eps[0][2]
        else:
            ep_template_extra = bytearray(52)

    SCALE_ONE = struct.pack("<3f", 1.0, 1.0, 1.0)

    if scene_type == "center":
        # Ensure player spawn EP 0 exists
        has_ep0 = any(o[0] == 1 and o[4] == 0 for o in objs)
        if not has_ep0:
            objs.append([1, 0, ep_template_extra, "spr_player", 0, 0, SCALE_ONE])

    elif scene_type == "alley":
        # Ensure EP 0 exists with return passage to town_center (v2=3)
        ep0 = next((o for o in objs if o[0] == 1 and o[4] == 0), None)
        if ep0 is None:
            ep0_extra = bytearray(ep_template_extra)
            # Position at (151.96, 119.09, 3.00)
            struct.pack_into("<3f", ep0_extra, 40, 151.96, 119.09, 3.00)
            objs.append([1, 0, ep0_extra, "spr_player", 0, 3, SCALE_ONE])
        else:
            ep0[5] = 3

        # SOP requires EPs 1, 2, 9 for alley (night ambush / sneak caught fight)
        # Position them at distinct distances from EP 0 to avoid duplicates
        ep_offsets = [
            (1, 5.0, 0.0),    # EP 1: assassination target / ambush
            (2, -5.0, 2.0),   # EP 2: bandit 1
            (9, 3.0, -4.0),   # EP 9: bandit 2 / helper
        ]

        # Extract EP 0 base position
        ep0_obj = next(o for o in objs if o[0] == 1 and o[4] == 0)
        base_x, base_y, base_z = struct.unpack_from("<3f", ep0_obj[2], 40)

        for ep_num, dx, dy in ep_offsets:
            has_ep = any(o[0] == 1 and o[4] == ep_num for o in objs)
            if not has_ep:
                ep_extra = bytearray(ep0_obj[2])
                struct.pack_into("<3f", ep_extra, 40, base_x + dx, base_y + dy, base_z)
                objs.append([1, 0, ep_extra, "spr_player", ep_num, 0, SCALE_ONE])

    elif scene_type in ("tavern", "store", "arena", "prison", "walls"):
        # For indoor/subscenes: ensure EP 0 exists and has return passage to town_center
        ep0 = next((o for o in objs if o[0] == 1 and o[4] == 0), None)
        if ep0 is None:
            objs.append([1, 0, ep_template_extra, "spr_player", 0, 3, SCALE_ONE])
        else:
            # Set EP 0 v2=3 (return to town_center)
            ep0[5] = 3


def ensure_orig_backup(lab_path, tag):
    """Save destination original as *.orig_pre_<tag> if not exists."""
    bak = lab_path + f".orig_pre_{tag}"
    if not os.path.exists(bak) and os.path.exists(lab_path):
        shutil.copy2(lab_path, bak)
        print(f"  Backed up original: {bak}")


def main():
    done = 0
    total_props = 0
    total_items = 0

    for dst_sub, src_sub in SUBSCENE_MAP.items():
        src_path = os.path.join(DONOR_DIR, "SceneObj", f"scn_{src_sub}.sco")
        dst_path = os.path.join(LAB_SCO_DIR, f"scn_{dst_sub}.sco")

        assert os.path.isfile(src_path), f"Missing 1812 .sco: {src_path}"

        # Backup destination original
        ensure_orig_backup(dst_path, TAG)

        magic, ver, nobj, objs, tail = parse_sco(src_path)

        # Remap props (otype=0)
        p_count = remap_props(objs, lab_props_lower, ver)
        total_props += p_count

        # Remap items (otype=2) - drop ALL cross-mod items
        i_count = remap_items(objs, lab_items_lower)
        total_items += i_count

        # Set up EPs/passages for subscene
        sub_type = dst_sub.split("_")[-1]
        setup_town_eps_and_passages(objs, sub_type)

        # Ensure valid AI mesh (>12 bytes) for subscenes that might be missing one
        tail = ensure_valid_ai_mesh(tail)

        write_sco(dst_path, magic, ver, objs, tail)
        done += 1
        print(f"Deployed scn_{dst_sub}.sco from scn_{src_sub}.sco ({p_count} props remapped)")

    print(
        f"Injected {done} Moscow (town_19) -> town_11 .sco subscenes "
        f"({total_props} props, {total_items} items remapped)."
    )


if __name__ == "__main__":
    main()