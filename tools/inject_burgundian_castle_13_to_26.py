#!/usr/bin/env python3
"""
Deploy & remap [TEST] Deeds of Arms and Chivalry burgundian_castle_13 cluster
into SnS_remake castle_26 (Senuzgda), replacing the existing content.

Mapping:
  burgundian_castle_13_exterior -> castle_26_exterior  (Burgundian fortress exterior)
  burgundian_castle_13_interior -> castle_26_interior  (Lord's hall, interior_castle_a mesh)
  burgundian_castle_13_prison   -> castle_26_prison    (Prison, interior_prison_k mesh)

Runs at the end of build_lab.sh so DoAC .sco files always stay intact with exact
compiled Lab ID_scene_props.py & ID_items.py indices.
"""
import os
import sys
import shutil

GAME_DIR = os.environ.get("SNS_GAME_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LAB_DIR = os.environ.get("SNS_LAB_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOAC_DIR = os.path.join(GAME_DIR, "Modules", "[TEST] Deeds of Arms and Chivalry 21 March.7z")

LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
_DONOR_CHECK_DOAC_SCO_DIR = True
DOAC_SCO_DIR = os.path.join(DOAC_DIR, "SceneObj")
if not os.path.isdir(DOAC_SCO_DIR) or not os.path.isdir(os.path.join(LAB_DIR, "SceneObj")):
    print(f"[SKIP] inject_burgundian_castle_13_to_26.py: external donor directory {DOAC_SCO_DIR} not present; keeping existing SceneObj/ intact.")
    raise SystemExit(0)

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_srml_stronghold_props import load_id_map, parse_sco, write_sco

# Load Lab ID maps
lab_props_exact, lab_props_lower = load_id_map(os.path.join(LAB_DIR, "module_system", "ID_scene_props.py"))
lab_items_exact, lab_items_lower = load_id_map(os.path.join(LAB_DIR, "module_system", "ID_items.py"))


def remap_props(objs, lab_props_lower, ver, scn_id=""):
    """Remap otype=0 props by name lookup, return count."""
    remapped = 0
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 0:
            continue
        # sname already has spr_ prefix from DoAC SCO
        if sname.lower().startswith("spr_"):
            cand = sname
        else:
            cand = "spr_" + sname
        hit = lab_props_lower.get(cand.lower())
        if not hit:
            raise KeyError(f"Unmapped DoAC prop sname={sname!r} sid={sid} in scn_{scn_id}")
        obj[1] = hit[1]  # remap sid to Lab index
        # Update sname to the Lab canonical form
        if ver > 3 and sname.lower().startswith("spr_"):
            obj[3] = hit[0]  # Lab stores 'spr_name' format
        else:
            obj[3] = hit[0][4:] if hit[0].startswith("spr_") else hit[0]
        remapped += 1
    return remapped


def remap_items(objs, lab_items_lower, scn_id=""):
    """Remap otype=2 items by name lookup, return count."""
    remapped = 0
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 2:
            continue
        base = sname if sname.lower().startswith("itm_") else ("itm_" + sname)
        base_l = base.lower()
        hit = lab_items_lower.get(base_l)
        if not hit:
            raise KeyError(f"Unmapped DoAC item sname={sname!r} sid={sid} in scn_{scn_id}")
        obj[1] = hit[1]  # remap sid to Lab index
        # Rewrite sname to the resolved Lab canonical name (strips itm_ prefix per ver>3 convention)
        obj[3] = hit[0][4:] if hit[0].lower().startswith("itm_") else hit[0]
        remapped += 1
    return remapped


def ensure_ep0(objs):
    """Ensure scene has a valid EP 0."""
    has_ep0 = any(o[0] == 1 and o[4] == 0 for o in objs)
    if not has_ep0:
        eps = [o for o in objs if o[0] == 1]
        if eps:
            ep_tpl = eps[0]
            objs.append([1, 0, ep_tpl[2], ep_tpl[3], 0, ep_tpl[5], ep_tpl[6]])


def ensure_orig_backup(lab_path, tag):
    """Save destination original as *.orig_pre_<tag> if not exists."""
    bak = lab_path + f".orig_pre_{tag}"
    if not os.path.exists(bak) and os.path.exists(lab_path):
        shutil.copy2(lab_path, bak)
        print(f"  Backed up original: {bak}")


def main():
    # Mapping: dst lab scn_id -> src DoAC scn_id
    SCO_DEPLOY_MAP = {
        "castle_26_exterior": "burgundian_castle_13_exterior",
        "castle_26_interior": "burgundian_castle_13_interior",
        "castle_26_prison": "burgundian_castle_13_prison",
    }

    TAG = "dac_burgundian13"

    done = 0
    props_remapped = 0
    items_remapped = 0

    for dst_id, src_id in SCO_DEPLOY_MAP.items():
        src_path = os.path.join(DOAC_SCO_DIR, f"scn_{src_id}.sco")
        dst_path = os.path.join(LAB_SCO_DIR, f"scn_{dst_id}.sco")

        assert os.path.isfile(src_path), f"Missing DoAC .sco: {src_path}"

        # Backup destination original
        ensure_orig_backup(dst_path, TAG)

        magic, ver, nobj, objs, tail = parse_sco(src_path)

        # Remap props (otype=0)
        props_remapped += remap_props(objs, lab_props_lower, ver, dst_id)

        # Remap items (otype=2)
        items_remapped += remap_items(objs, lab_items_lower, dst_id)

        # Ensure EP 0 exists
        ensure_ep0(objs)

        write_sco(dst_path, magic, ver, objs, tail)
        done += 1
        print(f"Deployed scn_{dst_id}.sco from scn_{src_id}.sco "
              f"({props_remapped} props, {items_remapped} items remapped)")

    print(
        f"Injected 3 Burgundian castle_13 -> castle_26 .sco scenes ({props_remapped} props, "
        f"{items_remapped} items remapped)."
    )


if __name__ == "__main__":
    main()
