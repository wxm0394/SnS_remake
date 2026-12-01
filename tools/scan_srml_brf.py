from pathlib import Path
#!/usr/bin/env python3
"""Scan SRML BRF files for steam-punk / mechanical related meshes."""
import sys
import os

sys.path.insert(0, str(Path.home() / "Downloads"))
from blender_warband_sco import parse_brf

resource_dir = str(Path(__file__).resolve().parent.parent.parent.parent) + '/Modules/SRML 0.76 RTS NC1.7/Resource'

brf_files = sorted([f for f in os.listdir(resource_dir) if f.endswith('.brf')])

print(f"Found {len(brf_files)} BRF files in {resource_dir}")
print("=" * 80)

for brf in brf_files:
    path = os.path.join(resource_dir, brf)
    try:
        meshes, mesh_mats, materials = parse_brf(path, wanted=None)
        print(f"\n=== {brf} ({len(meshes)} meshes, {len(materials)} materials) ===")
        for m in sorted(meshes.keys()):
            print(f"  {m}")
    except Exception as e:
        print(f"\n=== {brf} ERROR: {e} ===")

print("\n" + "=" * 80)
print("Scan complete.")
