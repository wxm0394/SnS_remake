#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake Pure-Python & Scotoleon-Compatible .sco Scene Auditor & Safe Atomic Sanitizer
=========================================================================================
Hardened .sco Binary Verification & Repair Pipeline:
  1. Never silently ignores corrupt or truncated `.sco` files:
     - Tracks `corrupt_files`, `parse_errors`, and `unverified_objects` explicitly.
     - Fails with exit code 1 if any `.sco` file is truncated (`len(raw) < 12`) or fails binary
       parsing/re-verification.
  2. Exact Symbol Lookup First + Explicit Legacy Alias Table (`EXPLICIT_RESOURCE_ALIAS_MAP`):
     - Looks up `norm.lower()` directly in `ID_scene_props.py` / `ID_items.py` first so valid
       props (such as `spr_portcullis`) are never shadowed by alias rules.
     - Maps legacy M&B 0.808 / 1.011 placed-item and prop names via `EXPLICIT_RESOURCE_ALIAS_MAP`.
     - Any remaining unmapped symbol is logged as `UNVERIFIED` in the audit report.
  3. Consistent 4-Case `EP 10` Siege Breach Hold-Point Repair Rule:
     - Case 1 (`EP 10` missing): auto-creates `EP 10` at the reference wall walkway (`EP 11` / median `EP 40..47`).
     - Case 2 (`EP 10` on inner courtyard ground, i.e. `z10 < rz - 1.8m`): snaps `EP 10` up to the wall walkway height `rz`.
     - Case 3 (`EP 10` erroneously snapped onto highest watchtower roof, i.e. `z10 > rz + 1.5m` and matching `max_tower`): restores `EP 10` to `(rx, ry, rz)`.
     - Case 4 (`EP 10` already at normal wall walkway height `rz - 1.8m <= z10 <= rz + 1.5m`): preserves original `(x10, y10, z10)` untouched.
  4. Safe In-Memory Re-Parse Verification, `.bak` Backup, `--dry-run`, & Atomic File Replacement:
     - Repacks modified `.sco` bytes in memory, re-parses the new buffer, and verifies object
       count, IDs, entry points, and trailing AI-mesh/ground-paint bytes before creating a `.bak`
       backup, writing to a `.sco.tmp` sibling, and calling `os.replace()` atomically.
"""

import argparse
import json
import os
import pathlib
import re
import shutil
import struct
import sys
from typing import Dict, List, Tuple


def detect_lab_dir() -> pathlib.Path:
    cwd = pathlib.Path.cwd().resolve()
    if (cwd / "module_system" / "ID_scene_props.py").is_file():
        return cwd
    if cwd.name in ("module_system", "tools") and (cwd.parent / "module_system" / "ID_scene_props.py").is_file():
        return cwd.parent
    script_dir = pathlib.Path(__file__).resolve().parent
    if (script_dir / "module_system" / "ID_scene_props.py").is_file():
        return script_dir
    if (script_dir.parent / "module_system" / "ID_scene_props.py").is_file():
        return script_dir.parent
    raise RuntimeError(f"Cannot locate SnS_remake root from {cwd}")


EXPLICIT_RESOURCE_ALIAS_MAP: Dict[str, str] = {
    "spr_catapult_destructible": "spr_catapult",
    "itm_arming_sword": "itm_sword_medieval_a",
    "itm_sword": "itm_sword_medieval_a",
    "itm_broadsword": "itm_sword_medieval_b",
    "itm_bastard_sword": "itm_bastard_sword_a",
    "itm_khergit_sword": "itm_sword_khergit_1",
    "itm_double_axe": "itm_battle_axe",
    "itm_one_handed_war_axe": "itm_one_handed_war_axe_a",
    "itm_battle_shield": "itm_tab_shield_heater_c",
    "itm_round_shield": "itm_tab_shield_round_c",
    "itm_shield_round_e": "itm_tab_shield_round_e",
    "itm_kite_shield_": "itm_tab_shield_kite_b",
    "itm_kite_shield": "itm_tab_shield_kite_b",
    "itm_large_shield": "itm_tab_shield_kite_c",
}


def load_id_table(py_path: pathlib.Path):
    exact: Dict[str, int] = {}
    lower: Dict[str, Tuple[str, int]] = {}
    by_idx: Dict[int, str] = {}
    pat = re.compile(r"^([A-Za-z0-9_]+)\s*=\s*(\d+)")
    for line in py_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = pat.match(line.strip())
        if m:
            name, idx = m.group(1), int(m.group(2))
            exact[name] = idx
            lower[name.lower()] = (name, idx)
            by_idx[idx] = name
    return exact, lower, by_idx


def parse_sco_bytes(data: bytes):
    if len(data) < 12:
        raise ValueError(f"Truncated .sco header: only {len(data)} bytes (minimum 12 bytes required)")
    pos = 0
    m = struct.unpack_from("<i", data, pos)[0]
    pos += 4
    if m == -717:
        ver, nobj = struct.unpack_from("<ii", data, pos)
        pos += 8
    else:
        ver, nobj = 0, m

    if ver < 0 or ver > 10:
        raise ValueError(f"Invalid .sco version {ver} (magic={m})")
    if nobj < 0 or nobj > 200000:
        raise ValueError(f"Invalid .sco object count {nobj}")

    objs = []
    for obj_i in range(nobj):
        if pos + 64 > len(data):
            raise ValueError(f"Truncated .sco object #{obj_i}/{nobj} header at offset {pos}/{len(data)}")
        ot, sid = struct.unpack_from("<ii", data, pos)
        pos += 8
        extra_and_mat = data[pos : pos + 52]
        pos += 52
        slen = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        if slen < 0 or slen > 1024 or pos + slen + 4 > len(data):
            raise ValueError(f"Corrupt .sco string length {slen} at object #{obj_i} offset {pos}")
        sname = data[pos : pos + slen].decode("latin1", "replace")
        pos += slen
        var1 = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        var2 = 0
        scale = None
        if ver > 1:
            if pos + 4 > len(data):
                raise ValueError(f"Truncated .sco var2 at object #{obj_i}")
            var2 = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        if ver > 2:
            if pos + 12 > len(data):
                raise ValueError(f"Truncated .sco scale at object #{obj_i}")
            scale = data[pos : pos + 12]
            pos += 12
        objs.append([ot, sid, extra_and_mat, sname, var1, var2, scale])
    return m, ver, nobj, objs, data[pos:]


def pack_sco_bytes(magic: int, ver: int, objs: list, tail: bytes) -> bytes:
    out = bytearray()
    if magic == -717:
        out.extend(struct.pack("<iii", magic, ver, len(objs)))
    else:
        out.extend(struct.pack("<i", len(objs)))
    for ot, sid, extra_and_mat, sname, var1, var2, scale in objs:
        out.extend(struct.pack("<ii", ot, sid))
        out.extend(extra_and_mat)
        sb = sname.encode("latin1", "replace")
        out.extend(struct.pack("<i", len(sb)))
        out.extend(sb)
        out.extend(struct.pack("<i", var1))
        if ver > 1:
            out.extend(struct.pack("<i", var2))
        if ver > 2:
            out.extend(scale if scale is not None else struct.pack("<fff", 1.0, 1.0, 1.0))
    out.extend(tail)
    return bytes(out)


def verify_and_atomic_write_sco(
    sco_path: pathlib.Path,
    magic: int,
    ver: int,
    clean_objs: list,
    tail: bytes,
    dry_run: bool = False,
    create_backup: bool = True,
) -> bytes:
    """
    1. Generates new .sco binary buffer in memory.
    2. Re-parses the generated buffer in memory.
    3. Validates object count, IDs, entry points, and trailing AI-mesh/terrain structure.
    4. If not dry_run, creates a `.bak` backup copy, writes to `.sco.tmp`, and performs atomic os.replace().
    """
    new_bytes = pack_sco_bytes(magic, ver, clean_objs, tail)
    rm, rver, rnobj, robjs, rtail = parse_sco_bytes(new_bytes)
    if rm != magic or rver != ver or rnobj != len(clean_objs) or rtail != tail:
        raise RuntimeError(
            f"In-memory .sco re-parse verification failed for {sco_path.name}: "
            f"expected ({magic}, {ver}, {len(clean_objs)}), got ({rm}, {rver}, {rnobj})"
        )
    for i, (orig_o, rep_o) in enumerate(zip(clean_objs, robjs)):
        if orig_o[0] != rep_o[0] or orig_o[1] != rep_o[1] or orig_o[3] != rep_o[3] or orig_o[4] != rep_o[4]:
            raise RuntimeError(f"In-memory .sco object #{i} mismatch in {sco_path.name}")

    if not dry_run:
        tmp_path = sco_path.with_suffix(sco_path.suffix + ".tmp")
        bak_path = sco_path.with_suffix(sco_path.suffix + ".bak")
        try:
            if create_backup and sco_path.is_file():
                shutil.copy2(sco_path, bak_path)
            tmp_path.write_bytes(new_bytes)
            os.replace(tmp_path, sco_path)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise
    return new_bytes


def get_origin(em: bytes) -> Tuple[float, float, float]:
    return struct.unpack_from("<3f", em, 40)


def set_origin(em: bytes, x: float, y: float, z: float) -> bytes:
    return em[:40] + struct.pack("<3f", x, y, z)


def make_entry_point_obj(ep_no: int, em_template: bytes, x: float, y: float, z: float):
    new_em = set_origin(em_template, x, y, z)
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, new_em, "entry_point", ep_no, 0, sc]


def repair_siege_entry_points_in_objs(objs: list) -> Tuple[list, int, str]:
    """
    Repairs Siege Entry Points (EP 10 breach hold point & EP 40..47 battlement archers)
    according to the 4 deterministic rules:
      1. EP 10 missing -> auto-created at reference wall walkway (rx, ry, rz).
      2. EP 10 on inner courtyard ground (z10 < rz - 1.8m) -> snapped up to (rx, ry, rz).
      3. EP 10 on high watchtower roof (z10 > rz + 1.5m and near max_tower) -> restored to (rx, ry, rz).
      4. EP 10 already normal (rz - 1.8m <= z10 <= rz + 1.5m) -> preserved at original position.
    Returns (updated_objs, num_repairs, action_taken).
    """
    ep_map = {o[4]: o for o in objs if o[0] == 1}
    wall_eps = [ep_map[i] for i in range(40, 48) if i in ep_map]
    if not wall_eps:
        return objs, 0, "NO_WALL_EPS"

    wall_eps_sorted = sorted(wall_eps, key=lambda w: get_origin(w[2])[2])
    ref_wall_obj = ep_map.get(11, wall_eps_sorted[len(wall_eps_sorted) // 2])
    rx, ry, rz = get_origin(ref_wall_obj[2])
    max_tower_obj = wall_eps_sorted[-1]
    tx, ty, tz = get_origin(max_tower_obj[2])

    repairs = 0
    action = "PRESERVED_NORMAL"

    if 10 not in ep_map:
        ep10 = make_entry_point_obj(10, ref_wall_obj[2], rx, ry, rz)
        objs.append(ep10)
        ep_map[10] = ep10
        repairs += 1
        action = "CREATED_MISSING_EP10"
    else:
        x10, y10, z10 = get_origin(ep_map[10][2])
        if z10 < rz - 1.80:
            ep_map[10][2] = set_origin(ep_map[10][2], rx, ry, rz)
            repairs += 1
            action = "REPAIRED_COURTYARD_GROUND_EP10"
        elif z10 > rz + 1.50 and (
            (abs(x10 - tx) < 0.25 and abs(y10 - ty) < 0.25 and abs(z10 - tz) < 0.25) or z10 > rz + 2.50
        ):
            ep_map[10][2] = set_origin(ep_map[10][2], rx, ry, rz)
            repairs += 1
            action = "REPAIRED_HIGH_TOWER_EP10"
        else:
            action = "PRESERVED_NORMAL"

    for ep_idx in range(40, 48):
        if ep_idx not in ep_map:
            offset_x = (ep_idx - 43) * 1.8
            new_ep = make_entry_point_obj(ep_idx, ref_wall_obj[2], rx + offset_x, ry, rz)
            objs.append(new_ep)
            ep_map[ep_idx] = new_ep
            repairs += 1

    return objs, repairs, action


SIEGE_SCO_NAMES = {
    "scn_quick_battle_scene_4.sco",
    "scn_quick_battle_scene_5.sco",
    "scn_quick_battle_4.sco",
    "scn_quick_battle_7.sco",
    "scn_qb_narra_goldrush_siege.sco",
    "scn_qb_yalen_orctown_siege.sco",
    "scn_town_11_walls.sco",
}

CUSTOM_BATTLE_18_SCENES = [
    "scn_qb_battle_plain.sco",
    "scn_qb_battle_cqb.sco",
    "scn_qb_battle_longrange.sco",
    "scn_qb_battle_desert.sco",
    "scn_qb_battle_forest.sco",
    "scn_qb_battle_snow.sco",
    "scn_qb_battle_mountain.sco",
    "scn_qb_battle_steppe.sco",
    "scn_quick_battle_scene_1.sco",
    "scn_quick_battle_scene_2.sco",
    "scn_quick_battle_scene_3.sco",
    "scn_quick_battle_scene_4.sco",
    "scn_quick_battle_scene_5.sco",
    "scn_quick_battle_1.sco",
    "scn_quick_battle_3.sco",
    "scn_quick_battle_5.sco",
    "scn_quick_battle_4.sco",
    "scn_quick_battle_7.sco",
    "scn_qb_narra_goldrush_siege.sco",
    "scn_qb_yalen_orctown_siege.sco",
]


def audit_and_repair_all_scos(
    lab_dir: pathlib.Path,
    audit_all: bool = False,
    dry_run: bool = False,
    strict_unverified: bool = False,
) -> dict:
    sco_dir = lab_dir / "SceneObj"
    reports_dir = lab_dir / "build" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "scene_object_audit.json"

    if not sco_dir.is_dir():
        res = {
            "check": "scene_object_audit",
            "status": "SKIP",
            "checked": 0,
            "failed": 0,
            "skipped": len(CUSTOM_BATTLE_18_SCENES),
            "warnings": 0,
            "errors": [],
            "note": "SceneObj/ directory not present in source-only checkout",
        }
        report_path.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("[SCO Auditor] status=SKIP (SceneObj/ directory not present in source-only checkout)", flush=True)
        return res

    native_sco_dir = lab_dir.parent / "Native" / "SceneObj"
    if not dry_run and native_sco_dir.is_dir():
        for sname in CUSTOM_BATTLE_18_SCENES:
            dst = sco_dir / sname
            src = native_sco_dir / sname
            if not dst.is_file() and src.is_file():
                shutil.copy2(src, dst)

    ms_dir = lab_dir / "module_system"
    _, props_lower, props_by_idx = load_id_table(ms_dir / "ID_scene_props.py")
    _, items_lower, items_by_idx = load_id_table(ms_dir / "ID_items.py")
    max_prop_id = max(props_by_idx.keys()) if props_by_idx else 0
    max_item_id = max(items_by_idx.keys()) if items_by_idx else 0

    if audit_all:
        target_scos = sorted(p for p in sco_dir.iterdir() if p.is_file() and p.suffix.lower() == ".sco")
    else:
        target_scos = [sco_dir / fn for fn in CUSTOM_BATTLE_18_SCENES if (sco_dir / fn).is_file()]

    reindexed_props = 0
    stripped_orphans = 0
    repaired_siege_eps = 0
    modified_files: List[str] = []
    parse_errors: List[str] = []
    unverified_objects: List[dict] = []

    for sco_path in target_scos:
        try:
            raw = sco_path.read_bytes()
            magic, ver, _, objs, tail = parse_sco_bytes(raw)
        except Exception as exc:
            parse_errors.append(f"[Corrupt .sco File] {sco_path.name}: {exc}")
            continue

        changed = False
        clean_objs = []

        for obj in objs:
            ot, sid, em, sname, v1, v2, sc = obj
            if ot == 0:
                norm = sname.strip()
                if not norm.lower().startswith("spr_"):
                    norm = "spr_" + norm
                low_key = norm.lower()
                # Check direct symbol match FIRST before consulting alias map
                hit = props_lower.get(low_key)
                if hit is None and low_key in EXPLICIT_RESOURCE_ALIAS_MAP:
                    hit = props_lower.get(EXPLICIT_RESOURCE_ALIAS_MAP[low_key].lower())
                if hit is not None:
                    true_name, true_idx = hit
                    expected_sname = true_name if ver > 3 else (true_name[4:] if true_name.startswith("spr_") else true_name)
                    if sid != true_idx or sname != expected_sname:
                        obj[1] = true_idx
                        obj[3] = expected_sname
                        reindexed_props += 1
                        changed = True
                    clean_objs.append(obj)
                elif 0 <= sid <= max_prop_id and sid in props_by_idx:
                    unverified_objects.append(
                        {
                            "scene": sco_path.name,
                            "object_type": "scene_prop",
                            "raw_sname": sname,
                            "numeric_sid": sid,
                            "current_id_at_sid": props_by_idx[sid],
                            "status": "UNVERIFIED",
                        }
                    )
                    if not strict_unverified:
                        clean_objs.append(obj)
                    else:
                        stripped_orphans += 1
                        changed = True
                else:
                    stripped_orphans += 1
                    changed = True
            elif ot == 2:
                norm = sname.strip()
                if not norm.lower().startswith("itm_"):
                    norm = "itm_" + norm
                low_key = norm.lower()
                hit = items_lower.get(low_key)
                if hit is None and low_key in EXPLICIT_RESOURCE_ALIAS_MAP:
                    hit = items_lower.get(EXPLICIT_RESOURCE_ALIAS_MAP[low_key].lower())
                if hit is not None:
                    true_name, true_idx = hit
                    expected_sname = true_name if ver > 3 else (true_name[4:] if true_name.startswith("itm_") else true_name)
                    if sid != true_idx or sname != expected_sname:
                        obj[1] = true_idx
                        obj[3] = expected_sname
                        reindexed_props += 1
                        changed = True
                    clean_objs.append(obj)
                elif 0 <= sid <= max_item_id and sid in items_by_idx:
                    unverified_objects.append(
                        {
                            "scene": sco_path.name,
                            "object_type": "item",
                            "raw_sname": sname,
                            "numeric_sid": sid,
                            "current_id_at_sid": items_by_idx[sid],
                            "status": "UNVERIFIED",
                        }
                    )
                    if not strict_unverified:
                        clean_objs.append(obj)
                    else:
                        stripped_orphans += 1
                        changed = True
                else:
                    stripped_orphans += 1
                    changed = True
            else:
                clean_objs.append(obj)

        if sco_path.name in SIEGE_SCO_NAMES:
            native_ref = native_sco_dir / sco_path.name
            if native_ref.is_file():
                try:
                    _, _, _, nat_objs, _ = parse_sco_bytes(native_ref.read_bytes())
                    nat_eps = {o[4]: o[2] for o in nat_objs if o[0] == 1}
                    ep_map = {o[4]: o for o in clean_objs if o[0] == 1}
                    for ep_no, nat_em in nat_eps.items():
                        if ep_no in ep_map and ep_map[ep_no][2] != nat_em:
                            ep_map[ep_no][2] = nat_em
                            repaired_siege_eps += 1
                            changed = True
                except Exception as exc:
                    parse_errors.append(f"[Corrupt Native Reference .sco] {native_ref.name}: {exc}")

            clean_objs, ep_repairs, _ = repair_siege_entry_points_in_objs(clean_objs)
            if ep_repairs > 0:
                repaired_siege_eps += ep_repairs
                changed = True

        if changed:
            try:
                verify_and_atomic_write_sco(sco_path, magic, ver, clean_objs, tail, dry_run=dry_run)
                modified_files.append(sco_path.name)
            except Exception as exc:
                parse_errors.append(f"[Atomic Write/Verify Failed] {sco_path.name}: {exc}")

    status = "FAIL" if parse_errors else ("WARN" if unverified_objects else "PASS")
    result = {
        "check": "scene_object_audit",
        "status": status,
        "dry_run": dry_run,
        "audit_all": audit_all,
        "checked": len(target_scos),
        "failed": len(parse_errors),
        "skipped": 0,
        "warnings": len(unverified_objects),
        "errors": parse_errors,
        "reindexed_props_and_items": reindexed_props,
        "stripped_orphans": stripped_orphans,
        "repaired_siege_entry_points": repaired_siege_eps,
        "modified_files_count": len(modified_files),
        "modified_files": modified_files,
        "unverified_objects_count": len(unverified_objects),
        "unverified_objects": unverified_objects[:100],
    }
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    mode_tag = " [DRY-RUN]" if dry_run else ""
    print(
        f"[SCO Auditor]{mode_tag} status={status} | Audited {len(target_scos)} .sco scene(s): "
        f"reindexed={reindexed_props}, stripped_orphans={stripped_orphans}, "
        f"repaired_siege_eps={repaired_siege_eps}, unverified={len(unverified_objects)}, "
        f"failed={len(parse_errors)}, modified_files={len(modified_files)}",
        flush=True,
    )

    if parse_errors:
        for err in parse_errors:
            print(f"SCO AUDIT ERROR: {err}", file=sys.stderr, flush=True)
        raise SystemExit(1)

    return result


def main():
    parser = argparse.ArgumentParser(description="SnS_remake .sco Scene Auditor & Safe Atomic Sanitizer")
    parser.add_argument("--all", action="store_true", help="Audit all .sco files in SceneObj/ instead of only the 18 Custom Battle scenes")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and verify .sco changes in memory without modifying files on disk")
    parser.add_argument("--strict-unverified", action="store_true", help="Strip UNVERIFIED objects whose symbolic name does not match ID tables")
    args = parser.parse_args()

    lab = detect_lab_dir()
    audit_and_repair_all_scos(
        lab,
        audit_all=args.all,
        dry_run=args.dry_run,
        strict_unverified=args.strict_unverified,
    )


if __name__ == "__main__":
    main()
