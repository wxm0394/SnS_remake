#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import importlib
import os
import runpy
import sys
import time
from pathlib import Path

MS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MS_DIR))
os.chdir(str(MS_DIR))

import header_common
from process_common import convert_to_identifier

_FIND_OBJ_CACHE = {}

def _fast_find_object(objects, object_id):
    target = convert_to_identifier(object_id).lower()
    cache_key = (id(objects), len(objects))
    table = _FIND_OBJ_CACHE.get(cache_key)
    if table is None:
        table = {}
        for idx, obj in enumerate(objects):
            k = obj[0]
            if isinstance(k, str):
                kl = k.lower()
                if kl not in table:
                    table[kl] = idx
        _FIND_OBJ_CACHE[cache_key] = table
    return table.get(target, -1)

header_common.find_object = _fast_find_object

PROCESS_SCRIPTS = [
    "process_init.py",
    "process_global_variables.py",
    "process_strings.py",
    "process_skills.py",
    "process_music.py",
    "process_animations.py",
    "process_meshes.py",
    "process_sounds.py",
    "process_particle_sys.py",
    "process_skins.py",
    "process_map_icons.py",
    "process_factions.py",
    "process_items.py",
    "process_scenes.py",
    "process_troops.py",
    "process_scene_props.py",
    "process_tableau_materials.py",
    "process_presentations.py",
    "process_party_tmps.py",
    "process_parties.py",
    "process_quests.py",
    "process_info_pages.py",
    "process_scripts.py",
    "process_mission_tmps.py",
    "process_game_menus.py",
    "process_simple_triggers.py",
    "process_dialogs.py",
    "process_global_variables_unused.py",
    "process_postfx.py",
]

def main() -> None:
    t0 = time.perf_counter()
    from module_items import items
    with open(MS_DIR / "ID_items.py", "w", encoding="utf-8") as f:
        for idx, itm in enumerate(items):
            f.write(f"itm_{convert_to_identifier(itm[0])} = {idx}\n")
    if "ID_items" in sys.modules:
        importlib.reload(sys.modules["ID_items"])
    if "module_troops" in sys.modules:
        importlib.reload(sys.modules["module_troops"])
    from module_troops import troops
    with open(MS_DIR / "ID_troops.py", "w", encoding="utf-8") as f:
        for idx, trp in enumerate(troops):
            f.write(f"trp_{convert_to_identifier(trp[0])} = {idx}\n")

    for mod_name in ("ID_items", "ID_troops"):
        if mod_name in sys.modules:
            importlib.reload(sys.modules[mod_name])

    import module_animations
    orig_anim_names = [a[0] for a in module_animations.animations]

    for script_name in PROCESS_SCRIPTS:
        if script_name == "process_parties.py":
            for id_mod in ("ID_troops", "ID_party_templates", "ID_factions", "ID_quests", "ID_menus", "ID_scripts", "ID_map_icons"):
                if id_mod in sys.modules:
                    importlib.reload(sys.modules[id_mod])
            if "module_parties" in sys.modules:
                importlib.reload(sys.modules["module_parties"])
        if "process_operations" in sys.modules:
            sys.modules["process_operations"].find_object = _fast_find_object
        runpy.run_path(str(MS_DIR / script_name), run_name="__main__")
        if script_name == "process_animations.py":
            for idx, name in enumerate(orig_anim_names):
                module_animations.animations[idx][0] = name
            _FIND_OBJ_CACHE.pop((id(module_animations.animations), len(module_animations.animations)), None)

    from assembly.compile_modules import verify_and_assemble
    verify_and_assemble(MS_DIR)
    dt = time.perf_counter() - t0
    print(f"=== SnS_remake Single-Process Build Complete in {dt:.2f}s ===")

if __name__ == "__main__":
    main()
