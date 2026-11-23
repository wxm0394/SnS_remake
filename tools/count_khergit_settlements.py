#!/usr/bin/env python3
"""
Count Khergit (fac_kingdom_3) settlements in SnS_Gothic_Lab.

Method:
  1. Parse parties.txt for all town/castle/village map coordinates.
  2. Parse module_scripts.py for initial faction ownership of towns & castles.
  3. Simulate the village-binding algorithm (module_scripts.py lines 247-277):
     - Pass 1: each castle gets its closest unbound village.
     - Pass 2: remaining villages go to their closest town.
     - Village inherits the faction of its bound center.
  4. Report counts.
"""

import re
import math
import os

MODULE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── Step 1: Parse parties.txt ──────────────────────────────────────────────

def parse_parties():
    """Return dict: party_id -> (name, x, y) for towns, castles, villages."""
    path = os.path.join(MODULE_DIR, "parties.txt")
    parties = {}
    with open(path, "r") as f:
        text = f.read()

    # Each party record spans two lines (the second is just a float like "0.000000")
    # Pattern: ... p_<id> <Name> <flags...> <x> <y> <x> <y> <x> <y> <rot> ...
    # We match p_town_*, p_castle_*, p_village_* specifically.
    # The name is followed by a variable number of integer fields, then the
    # first coordinate pair (x, y). We capture the first two floats after
    # the integer run.
    pattern = re.compile(
        r'p_(town_\d+|castle_\d+|village_\d+)\s+(\S+)'
        r'(?:\s+\d+)+'
        r'\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)'
    )
    for m in pattern.finditer(text):
        pid = "p_" + m.group(1)
        name = m.group(2)
        x = float(m.group(3))
        y = float(m.group(4))
        parties[pid] = (name, x, y)
    return parties

# ── Step 2: Parse faction ownership from module_scripts.py ─────────────────

def parse_ownership():
    """Return dict: party_id -> faction_id for towns and castles."""
    path = os.path.join(MODULE_DIR, "module_system", "module_scripts.py")
    ownership = {}
    with open(path, "r") as f:
        text = f.read()

    pattern = re.compile(
        r'"(p_town_\d+|p_castle_\d+)"\s*,\s*"(fac_\w+)"'
    )
    for m in pattern.finditer(text):
        pid = m.group(1)
        fac = m.group(2)
        ownership[pid] = fac
    return ownership

# ── Step 3: Simulate village binding ────────────────────────────────────────

def euclidean_dist(p1, p2):
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def simulate_village_binding(parties, ownership):
    """
    Replicate the two-pass village binding from module_scripts.py.

    Pass 1 (lines 247-260): For each castle (in order castle_1..castle_48),
      find the closest unbound village and bind it to that castle.
      The village inherits the castle's faction.

    Pass 2 (lines 264-277): For each remaining unbound village,
      bind it to the closest town. The village inherits the town's faction.

    Returns: dict village_id -> (bound_center_id, faction)
    """
    # Collect castles and towns in numeric order
    castles = []
    for pid in parties:
        if pid.startswith("p_castle_"):
            num = int(pid.split("_")[-1])
            castles.append((num, pid))
    castles.sort()

    towns = []
    for pid in parties:
        if pid.startswith("p_town_"):
            num = int(pid.split("_")[-1])
            towns.append((num, pid))
    towns.sort()

    villages = []
    for pid in parties:
        if pid.startswith("p_village_"):
            num = int(pid.split("_")[-1])
            villages.append((num, pid))
    villages.sort()

    bound = {}  # village_id -> (center_id, faction)

    # Pass 1: each castle gets closest unbound village
    for _, castle_id in castles:
        if castle_id not in parties:
            continue
        cx, cy = parties[castle_id][1], parties[castle_id][2]
        min_dist = 999999
        min_village = None
        for _, village_id in villages:
            if village_id in bound:
                continue
            if village_id not in parties:
                continue
            vx, vy = parties[village_id][1], parties[village_id][2]
            d = euclidean_dist((cx, cy), (vx, vy))
            if d < min_dist:
                min_dist = d
                min_village = village_id
        if min_village:
            fac = ownership.get(castle_id, "fac_unknown")
            bound[min_village] = (castle_id, fac)

    # Pass 2: remaining villages go to closest town
    for _, village_id in villages:
        if village_id in bound:
            continue
        if village_id not in parties:
            continue
        vx, vy = parties[village_id][1], parties[village_id][2]
        min_dist = 999999
        min_town = None
        for _, town_id in towns:
            if town_id not in parties:
                continue
            tx, ty = parties[town_id][1], parties[town_id][2]
            d = euclidean_dist((vx, vy), (tx, ty))
            if d < min_dist:
                min_dist = d
                min_town = town_id
        if min_town:
            fac = ownership.get(min_town, "fac_unknown")
            bound[village_id] = (min_town, fac)

    return bound

# ── Step 4: Report ─────────────────────────────────────────────────────────

def main():
    parties = parse_parties()
    ownership = parse_ownership()

    print("=" * 70)
    print("KHERGIT (fac_kingdom_3) SETTLEMENT COUNT — SnS_Gothic_Lab")
    print("=" * 70)

    # Towns
    khergit_towns = [(pid, parties[pid]) for pid in sorted(ownership)
                     if pid.startswith("p_town_") and ownership[pid] == "fac_kingdom_3"]
    print(f"\n{'TOWNS':<{20}} ({len(khergit_towns)} total)")
    for pid, (name, x, y) in khergit_towns:
        print(f"  {pid:<16} {name:<20} ({x:.1f}, {y:.1f})")

    # Castles
    khergit_castles = [(pid, parties[pid]) for pid in sorted(ownership)
                       if pid.startswith("p_castle_") and ownership[pid] == "fac_kingdom_3"]
    print(f"\n{'CASTLES':<{20}} ({len(khergit_castles)} total)")
    for pid, (name, x, y) in khergit_castles:
        print(f"  {pid:<16} {name:<20} ({x:.1f}, {y:.1f})")

    # Villages (simulated binding)
    bound = simulate_village_binding(parties, ownership)
    khergit_villages = [(vid, parties[vid], bound[vid]) for vid in sorted(bound)
                        if bound[vid][1] == "fac_kingdom_3"]
    print(f"\n{'VILLAGES':<{20}} ({len(khergit_villages)} total, simulated binding)")
    for vid, (name, x, y), (center, fac) in khergit_villages:
        print(f"  {vid:<16} {name:<20} ({x:.1f}, {y:.1f})  bound→{center}")

    total = len(khergit_towns) + len(khergit_castles) + len(khergit_villages)
    print(f"\n{'=' * 70}")
    print(f"TOTAL Khergit settlements: {total}")
    print(f"  Towns:    {len(khergit_towns)}")
    print(f"  Castles:  {len(khergit_castles)}")
    print(f"  Villages: {len(khergit_villages)}")
    print(f"{'=' * 70}")

    # Also show all faction distribution for verification
    print("\n— Full faction distribution (for cross-check) —")
    fac_counts = {}
    for pid in sorted(ownership):
        fac = ownership[pid]
        if fac not in fac_counts:
            fac_counts[fac] = {"towns": 0, "castles": 0}
        if pid.startswith("p_town_"):
            fac_counts[fac]["towns"] += 1
        elif pid.startswith("p_castle_"):
            fac_counts[fac]["castles"] += 1
    for fac in sorted(fac_counts):
        print(f"  {fac:<25}  towns={fac_counts[fac]['towns']:<3}  castles={fac_counts[fac]['castles']}")

    # Village faction distribution
    print("\n— Village faction distribution (simulated) —")
    vfac_counts = {}
    for vid in bound:
        fac = bound[vid][1]
        vfac_counts[fac] = vfac_counts.get(fac, 0) + 1
    for fac in sorted(vfac_counts):
        print(f"  {fac:<25}  villages={vfac_counts[fac]}")

if __name__ == "__main__":
    main()
