#!/usr/bin/env python3
"""Read-only inspection helper for castle_79 (Fangshan) and castle_45 (Taizhou).

Dumps every EP (ot==1) and Passage (ot==5) plus tail layout (AI mesh size,
ground-paint size) using the canonical parse_sco implementation from
tools/inject_fangshan_to_deqius.py. No writes of any kind.
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inject_fangshan_to_deqius import parse_sco  # noqa: E402

SRC = Path(
    "/home/wxm/GOG Games/Mount Blade Warband/game/Modules/"
    "108 heroes warband v0.984/SceneObj"
)
LAB = Path(__file__).resolve().parent.parent / "SceneObj"


def dump(path, label):
    magic, ver, nobj, objs, tail = parse_sco(str(path))
    ai_size = struct.unpack_from("<I", tail, 0)[0] if len(tail) >= 4 else 0
    gp = len(tail) - 4 - ai_size if len(tail) >= 4 else 0
    print(f"=== {label} | {path.name} magic={magic} ver={ver} objs={nobj} "
          f"ai={ai_size}B gp={gp}B ===")
    for o in objs:
        ot, sid, em, sname, v1, v2, sc = o
        if ot in (1, 5):
            x, y, z = struct.unpack_from("<3f", em, 40)
            kind = "EP " if ot == 1 else "PASS"
            print(f"  {kind} sname={sname!r} v1={v1} v2={v2} "
                  f"pos=({x:.2f},{y:.2f},{z:.2f})")
    counts = {}
    for o in objs:
        counts[o[0]] = counts.get(o[0], 0) + 1
    print(f"  object-type counts: {counts}")


if __name__ == "__main__":
    for name in ("castle_79_exterior", "castle_79_interior", "castle_79_prison",
                 "castle_45_exterior", "castle_45_interior", "castle_45_prison"):
        dump(SRC / f"scn_{name}.sco", "SRC")
    for name in ("castle_20_exterior", "castle_20_interior", "castle_20_prison",
                 "castle_26_exterior", "castle_26_interior", "castle_26_prison"):
        dump(LAB / f"scn_{name}.sco", "LAB")
