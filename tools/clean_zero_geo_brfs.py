#!/usr/bin/env python3
"""
Remove 0-vertex degenerate submeshes (broken LOD3 / broken flying ammo submeshes)
from innsmouth_gear_geo.brf and bw_steampunk_gear_geo.brf without touching valid meshes.
"""

import os
import struct
import sys

LAB_DIR = "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SnS_Gothic_Lab"
sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from pack_innsmouth_gear import build_brf, pack_tag, scan_brf_file

TARGETS = {
    "innsmouth_gear_geo.brf": {
        "inns_be_pistol_holster1.lod3",
        "inns_be_gasser.lod3",
        "inns_be_pistol_holster1b.lod3",
        "inns_be_bullet_projectile.1",
    },
    "bw_steampunk_gear_geo.brf": {
        "bw_sp_pistol_holster1.lod3",
        "bw_sp_gasser.lod3",
    },
}


def main():
    for fn, drop_names in TARGETS.items():
        path = os.path.join(LAB_DIR, "Resource", fn)
        res = scan_brf_file(path, store_raw=True)
        meshes = res.get("mesh", {})
        drop_low = {n.lower() for n in drop_names}
        kept_raws = []
        removed = []
        for mname, info in meshes.items():
            if mname.lower() in drop_low:
                removed.append(mname)
                continue
            kept_raws.append(info["raw"])
        assert len(removed) == len(drop_names), f"{fn}: expected {drop_names}, removed {removed}"
        # Ensure pure mesh BRF (these two are verified mesh-only BRFs)
        assert not res.get("material") and not res.get("texture"), f"{fn} has non-mesh sections!"
        build_brf(path, [("mesh", kept_raws)])
        print(f"Cleaned {fn}: removed {removed}, kept {len(kept_raws)} meshes ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
