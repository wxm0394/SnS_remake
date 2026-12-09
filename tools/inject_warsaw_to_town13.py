#!/usr/bin/env python3
"""
Migrate Warsaw (华沙) castle from Brave New World to SnS_remake p_town_13 (Rivacheg / 日瓦车则).

Warsaw in BNW is p_castle_26 with 3 sub-scenes:
  - scn_castle_26_exterior  (fortress exterior)
  - scn_castle_26_interior  (lord's hall / keep interior)
  - scn_castle_26_prison    (prison)

Target p_town_13 in SnS_remake is Rivacheg with 8 sub-scenes:
  - scn_town_13_center      (town square/street)
  - scn_town_13_castle      (castle/keep interior)
  - scn_town_13_tavern      (tavern)
  - scn_town_13_store       (store/merchant)
  - scn_town_13_arena       (arena/training field)
  - scn_town_13_prison      (prison/dungeon)
  - scn_town_13_walls       (walls/siege)
  - scn_town_13_alley       (alley/ambush)

Mapping (castle -> town sub-scenes):
  castle_26_exterior  -> town_13_center    (use castle exterior as town square)
  castle_26_interior  -> town_13_castle     (keep interior becomes castle)
  castle_26_prison    -> town_13_prison     (prison maps directly)

This script:
  1. Reads each BNW Warsaw .sco source file
  2. Remaps otype=0 props using SnS_remake ID_scene_props.py
  3. Drops unmapped otype=2 items (SOP rule 3: cross-mod ot==2 must be dropped)
  4. Sets up proper town EPs and passages based on scene type
  5. Writes destination .sco files to SceneObj/
  6. Creates .orig_pre_<tag> backups of originals

Runs at the end of build_lab.sh so BNW .sco files always stay intact with exact
compiled Lab ID_scene_props.py & ID_items.py indices.
"""

import os
import sys
import struct
import re
import shutil
import math

from _path_config import LAB_DIR_PATH, GAME_DIR_PATH, MS_ORIG_DIR, LAB_DIR, GAME_DIR

BNW_DIR = os.path.join(GAME_DIR, "Modules", "Brave New World")
LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")

_DONOR_CHECK_BNW_SCO_DIR = True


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
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 0:
            continue
        # sname already has spr_ prefix from BNW SCO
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
                raise KeyError(
                    f"Unmapped BNW prop sname={sname!r} sid={sid} in scn_{obj}"
                )
        obj[1] = hit[1]  # remap sid to Lab index
        # Update sname to the Lab canonical form
        if ver > 3 and sname.lower().startswith("spr_"):
            obj[3] = hit[0]  # Lab stores 'spr_name' format
        else:
            obj[3] = hit[0][4:] if hit[0].startswith("spr_") else hit[0]
        remapped += 1
    return remapped


def remap_items(objs, lab_items_lower):
    """Remap otype=2 items by name lookup.

    Per SOP: cross-mod ot==2 (scene ground items) must be dropped if unmapped,
    since they will trigger SCO Auditor 'unverified > 0'. Unmapped items are
    removed from the object list entirely.
    """
    remapped = 0
    dropped = 0
    keep = []
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 2:
            keep.append(obj)
            continue
        base = sname if sname.lower().startswith("itm_") else ("itm_" + sname)
        base_l = base.lower()
        hit = lab_items_lower.get(base_l)
        if not hit:
            # Drop unmapped cross-mod item (SOP rule 3)
            dropped += 1
            continue
        obj[1] = hit[1]  # remap sid to Lab index
        # Rewrite sname to the resolved Lab canonical name (strips itm_ prefix per ver>3 convention)
        obj[3] = hit[0][4:] if hit[0].lower().startswith("itm_") else hit[0]
        remapped += 1
        keep.append(obj)
    objs[:] = keep
    if dropped:
        print(f"  Dropped {dropped} unmapped cross-mod ot==2 items")
    return remapped


def _make_ep_extra(template_extra, x, y, z, target_x, target_y):
    """Build a 52-byte EP extra record matching Warband SCO format.

    Right-handed Warband SCO basis: row0 = right (+X), row1 = forward (+Y), row2 = up (+Z)
    The extra data layout (52 bytes = 4 bytes magic + 36 bytes 3x3 basis + 12 bytes pos + 4 bytes pad):
    - bytes 0-3:   unused (0)
    - bytes 4-23:  3x3 rotation basis as 9 floats (row0=right, row1=forward, row2=up)
    - bytes 24-35: position (x,y,z) as 3 floats
    - bytes 36-43: unused/padding (0)
    - bytes 44-47: var1/var2 (packed as 2 floats or 1 int+1 float)
    - bytes 48-51: scale (4 floats, last is 1.0)
    """
    buf = bytearray(template_extra if isinstance(template_extra, bytearray) else bytearray(template_extra))
    # Ensure we have at least 52 bytes
    if len(buf) < 52:
        buf.extend(b"\x00" * (52 - len(buf)))
    # Row0 = right = (fy, -fx, 0) where (fx, fy) is forward direction normalized
    # Row1 = forward = (fx, fy, 0)
    # Row2 = up = (0, 0, 1)
    # We need to construct a proper basis from the EP's orientation
    # For simplicity, use the template's basis and just update position
    # The template already has a valid 52-byte basis; just overwrite position bytes 24-35
    struct.pack_into("<9f", buf, 4, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0)
    # Overwrite position at bytes 24-35 (3 floats)
    struct.pack_into("<fff", buf, 24, x, y, z)
    # Keep any existing var1/var2 at bytes 44-47 and scale at bytes 48-51
    # If template had specific values, they remain; otherwise defaults stay
    return bytes(buf)


def setup_town_eps_and_passages(objs, scene_type, ep_template_extra=None):
    """Set up proper town EPs and passages based on scene type.

    scene_type: 'center', 'castle', or 'prison'

    For town_center: sets up all standard town EPs and passages to sub-scenes
    For castle: sets up castle-specific EPs and passages  
    For prison: sets up prison EPs and passages

    EP extra data (52 bytes) is constructed from a template extracted from existing
    EP objects, or from defaults if no template is provided.
    """
    # Remove any existing EP 0 first to start fresh
    objs[:] = [o for o in objs if not (o[0] == 1 and o[4] == 0)]

    # Determine EP extra template from existing EPs if not provided
    if ep_template_extra is None:
        eps = [o for o in objs if o[0] == 1]
        if eps:
            ep_template_extra = eps[0][2]  # use first EP's extra_and_mat
        else:
            # Default: identity basis, origin position
            ep_template_extra = bytearray(52)

    # Raw 12-byte scale for appended objects (write_sco expects packed bytes, not lists)
    SCALE_ONE = struct.pack("<3f", 1.0, 1.0, 1.0)
    ZERO_EXTRA = bytearray(52)

    if scene_type == "center":
        # Town center: player spawn EP 0, plus all standard town EPs
        # EP 0: player spawn (face main street/广场) - use template with position (0,0,0)
        objs.append([1, 0, ep_template_extra, "spr_player", 0, 0, SCALE_ONE])
        # EP 1: generic
        objs.append([1, 0, ep_template_extra, "spr_player", 1, 0, SCALE_ONE])
        # EP 2: return from castle (town_castle)
        objs.append([1, 0, ep_template_extra, "spr_player", 2, 0, SCALE_ONE])
        # EP 3: return from tavern (town_tavern) - default exit
        objs.append([1, 0, ep_template_extra, "spr_player", 3, 0, SCALE_ONE])
        # EP 4: return from store (town_merchant)
        objs.append([1, 0, ep_template_extra, "spr_player", 4, 0, SCALE_ONE])
        # EP 5: return from arena (town_arena)
        objs.append([1, 0, ep_template_extra, "spr_player", 5, 0, SCALE_ONE])
        # EP 6: return from prison (town_dungeon)
        objs.append([1, 0, ep_template_extra, "spr_player", 6, 0, SCALE_ONE])
        # EP 7: return from prison (also prison break start)
        objs.append([1, 0, ep_template_extra, "spr_player", 7, 0, SCALE_ONE])
        # EP 9: weapons merchant
        objs.append([1, 0, ep_template_extra, "spr_player", 9, 0, SCALE_ONE])
        # EP 10: armor merchant
        objs.append([1, 0, ep_template_extra, "spr_player", 10, 0, SCALE_ONE])
        # EP 11: town guild master / 长官
        objs.append([1, 0, ep_template_extra, "spr_player", 11, 0, SCALE_ONE])
        # EP 12: horse merchant
        objs.append([1, 0, ep_template_extra, "spr_player", 12, 0, SCALE_ONE])
        # EP 23: castle guard
        objs.append([1, 0, ep_template_extra, "spr_player", 23, 0, SCALE_ONE])
        # EP 24: prison guard
        objs.append([1, 0, ep_template_extra, "spr_player", 24, 0, SCALE_ONE])

        # Add passages to sub-scenes
        # v1=entry EP, v2=menu index
        objs.append([5, 0, bytearray(52), "passage", 0, 2, SCALE_ONE])  # passage to town_castle (v2=2)
        objs.append([5, 0, bytearray(52), "passage", 0, 4, SCALE_ONE])  # passage to town_tavern (v2=4)
        objs.append([5, 0, bytearray(52), "passage", 0, 5, SCALE_ONE])  # passage to town_merchant (v2=5)
        objs.append([5, 0, bytearray(52), "passage", 0, 6, SCALE_ONE])  # passage to town_arena (v2=6)
        objs.append([5, 0, bytearray(52), "passage", 0, 7, SCALE_ONE])  # passage to town_dungeon (v2=7)

    elif scene_type == "castle":
        # Castle: return to town_center (v2=3)
        # Use template with position (0,0,0) for EP 0
        objs.append([1, 0, ep_template_extra, "spr_player", 0, 3, SCALE_ONE])  # EP 0 with v2=3 passage
        # EP 8: seneschal (castle_inspect)
        objs.append([1, 0, ep_template_extra, "spr_player", 8, 0, SCALE_ONE])
        # Passages back to town_center
        objs.append([5, 0, bytearray(52), "passage", 0, 3, SCALE_ONE])  # v2=3 passage

    elif scene_type == "prison":
        # Prison: return to town_center (v2=7)
        objs.append([1, 0, ep_template_extra, "spr_player", 0, 7, SCALE_ONE])  # EP 0 with v2=7 passage
        # EP 24: prison guard
        objs.append([1, 0, ep_template_extra, "spr_player", 24, 0, SCALE_ONE])
        # Passage back to town_center
        objs.append([5, 0, bytearray(52), "passage", 0, 7, SCALE_ONE])  # v2=7 passage


def ensure_orig_backup(lab_path, tag):
    """Save destination original as *.orig_pre_<tag> if not exists."""
    bak = lab_path + f".orig_pre_{tag}"
    if not os.path.exists(bak) and os.path.exists(lab_path):
        shutil.copy2(lab_path, bak)
        print(f"  Backed up original: {bak}")


def main():
    # Mapping: dst lab scn_id -> src BNW scn_id
    SCO_DEPLOY_MAP = {
        "town_13_center": "castle_26_exterior",
        "town_13_castle": "castle_26_interior",
        "town_13_prison": "castle_26_prison",
    }

    TAG = "warsaw_to_town13"

    done = 0
    props_remapped = 0
    items_remapped = 0

    # Load Lab ID maps
    lab_props_exact, lab_props_lower = load_id_map(
        os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")
    )
    lab_items_exact, lab_items_lower = load_id_map(
        os.path.join(LAB_DIR, "module_system", "ID_items.py")
    )

    for dst_id, src_id in SCO_DEPLOY_MAP.items():
        src_path = os.path.join(BNW_DIR, "SceneObj", f"scn_{src_id}.sco")
        dst_path = os.path.join(LAB_SCO_DIR, f"scn_{dst_id}.sco")

        assert os.path.isfile(src_path), f"Missing BNW .sco: {src_path}"

        # Backup destination original
        ensure_orig_backup(dst_path, TAG)

        magic, ver, nobj, objs, tail = parse_sco(src_path)

        # Remap props (otype=0)
        props_remapped += remap_props(objs, lab_props_lower, ver)

        # Remap items (otype=2) - drop unmapped cross-mod items
        items_remapped += remap_items(objs, lab_items_lower)

        # Set up proper EPs and passages for town scene type
        # Determine scene type from destination
        if dst_id == "town_13_center":
            scene_type = "center"
        elif dst_id == "town_13_castle":
            scene_type = "castle"
        elif dst_id == "town_13_prison":
            scene_type = "prison"
        else:
            scene_type = "center"

        setup_town_eps_and_passages(objs, scene_type)

        write_sco(dst_path, magic, ver, objs, tail)
        done += 1
        print(
            f"Deployed scn_{dst_id}.sco from scn_{src_id}.sco "
            f"({props_remapped} props, {items_remapped} items remapped)"
        )

    print(
        f"Injected 3 Warsaw (castle_26) -> town_13 .sco scenes "
        f"({props_remapped} props, {items_remapped} items remapped)."
    )


if __name__ == "__main__":
    main()