#!/usr/bin/env python3
"""
Deploy & remap kangxi_v0.35 castle_13 cluster (town_50_center + town_50_castle + town_50_prison)
into SnS_remake castle_13, replacing Kelredan Castle.

Mapping:
  town_50_center -> castle_13_exterior  (Gothic cathedral exterior + siege)
  town_50_castle -> castle_13_interior  (Lord's hall, rus_tzar_palaty mesh)
  town_50_prison -> castle_13_prison    (Prison, interior_prison_f mesh)

Runs at the end of build_lab.sh so KANGXI .sco files always stay intact with exact
compiled Lab ID_scene_props.py & ID_items.py indices.
"""
import os
import sys

GAME_DIR = os.environ.get("SNS_GAME_DIR") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LAB_DIR = os.environ.get("SNS_LAB_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KX_DIR = os.path.join(GAME_DIR, "Modules", "kangxi_v0.35")

LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
_DONOR_CHECK_KX_SCO_DIR = True
KX_SCO_DIR = os.path.join(KX_DIR, "SceneObj")
if not os.path.isdir(KX_SCO_DIR) or not os.path.isdir(os.path.join(LAB_DIR, "SceneObj")):
    print(f"[SKIP] inject_kangxi_castle_13.py: external donor directory {KX_SCO_DIR} not present; keeping existing SceneObj/ intact.")
    raise SystemExit(0)

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_srml_stronghold_props import load_id_map, parse_sco, write_sco

# Load Lab ID maps
lab_props_exact, lab_props_lower = load_id_map(os.path.join(LAB_DIR, "module_system", "ID_scene_props.py"))
lab_items_exact, lab_items_lower = load_id_map(os.path.join(LAB_DIR, "module_system", "ID_items.py"))

# Props we know exist from the earlier analysis (spr_ prefixed names from kangxi)
# These were added to module_scene_props.py with their spr_ names
KNOWN_PROP_SNAMES = {
    'spr_oim_ewropa_gothic_cathedral',
    'spr_oim_rus_ratusha_b',
    'spr_oim_euro_fort_wall',
    'spr_oim_euro_fort_wall_half',
    'spr_oim_euro_fort_wall_out',
    'spr_oim_euro_fort_wall_in',
    'spr_oim_euro_fort_stairs',
    'spr_oim_euro_fort_wall_corner',
    'spr_oim_euro_fort_gate_house',
    # plus other kangxi town_50 props
}

KNOWN_ITEM_SNAMES = {
    'itm_kangxi_blackhat2',
    'itm_kangxi_cheapsword2',
    'itm_kangxi_goodrapier1',
    'itm_kangxi_goodrapier2',
    'itm_kangxi_goodrapier3',
    'itm_kangxi_goodsword2',
    'itm_kangxi_evr_musket_udarniy_a_melee',
    'itm_kangxi_evr_musket_udarniy_b_melee',
    'itm_kangxi_pistol_pure_c',
    'itm_kangxi_pistol_2stwol',
}


def remap_props(objs, lab_props_lower, ver, scn_id=""):
    """Remap otype=0 props by name lookup, return count."""
    remapped = 0
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 0:
            continue
        # sname already has spr_ prefix from kangxi SCO
        if sname.lower().startswith("spr_"):
            cand = sname
        else:
            cand = "spr_" + sname
        hit = lab_props_lower.get(cand.lower())
        if not hit:
            raise KeyError(f"Unmapped kangxi prop sname={sname!r} sid={sid} in scn_{scn_id}")
        obj[1] = hit[1]  # remap sid to Lab index
        # Update sname to the Lab canonical form
        if ver > 3 and sname.lower().startswith("spr_"):
            obj[3] = hit[0]  # Lab stores 'spr_name' format
        else:
            obj[3] = hit[0][4:] if hit[0].startswith("spr_") else hit[0]
        remapped += 1
    return remapped


def remap_items(objs, lab_items_lower, scn_id=""):
    """Remap otype=2 items by name lookup, return count.

    kangxi SCO items use original names (e.g. itm_evr_musket_udarniy_a_melee),
    but the Lab renamed them with a kangxi_ prefix (itm_kangxi_evr_...).
    Lookup order: exact -> itm_kangxi_<base> -> strip kangxi_ -> original.
    """
    remapped = 0
    for obj in objs:
        ot, sid, _, sname, var1, var2, scale = obj
        if ot != 2:
            continue
        base = sname if sname.lower().startswith("itm_") else ("itm_" + sname)
        base_l = base.lower()
        hit = lab_items_lower.get(base_l)
        if not hit:
            # Try adding kangxi_ prefix after itm_
            kx = "itm_kangxi_" + base[4:]
            hit = lab_items_lower.get(kx.lower())
        if not hit and "kangxi_" in base_l:
            # Try stripping an existing kangxi_ prefix
            stripped = base_l.replace("itm_kangxi_", "itm_", 1)
            hit = lab_items_lower.get(stripped)
        if not hit:
            raise KeyError(f"Unmapped kangxi item sname={sname!r} sid={sid} in scn_{scn_id}")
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


def main():
    # Mapping: dst lab scn_id -> src kangxi scn_id
    SCO_DEPLOY_MAP = {
        "castle_13_exterior": "town_50_center",
        "castle_13_interior": "town_50_castle",
        "castle_13_prison": "town_50_prison",
    }

    done = 0
    props_remapped = 0
    items_remapped = 0

    for dst_id, src_id in SCO_DEPLOY_MAP.items():
        src_path = os.path.join(KX_SCO_DIR, f"scn_{src_id}.sco")
        dst_path = os.path.join(LAB_SCO_DIR, f"scn_{dst_id}.sco")

        assert os.path.isfile(src_path), f"Missing kangxi .sco: {src_path}"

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

    total_props = sum(1 for o in [] if True)  # placeholder
    print(
        f"Injected 3 kangxi castle_13 .sco scenes ({props_remapped} props, "
        f"{items_remapped} items remapped)."
    )


if __name__ == "__main__":
    main()
