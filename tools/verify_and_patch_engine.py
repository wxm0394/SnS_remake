#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SnS_remake Linux Engine Binary Patch & module.ini Guard
=======================================================
Verifies (or atomically re-applies) the 6 mandatory x86-64 binary fixes on
`mb_warband_linux` (GOG 1.174 Linux native, 27,924,680 bytes) plus the two
mandatory `module.ini` Linux texture-memory flags.

Why this exists:
  Multi-tool workflows (Cursor / Gemini Web / GOG verify / rsync) can silently
  restore an unpatched `mb_warband_linux` or flip `reduce_texture_loader_memory_usage=1`,
  re-introducing Warband's 0-day `0xe26388` `matWorldArray` heap overflow
  (`free(): chunks in smallbin corrupted` when opening Custom Battle or viewing troops).

Usage:
  python3 tools/verify_and_patch_engine.py --check
  python3 tools/verify_and_patch_engine.py --apply
"""

from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import re
import shutil
import stat
import sys
import tempfile
from typing import Dict, List, Tuple

EXPECTED_FILE_SIZE = 27924680
EXPECTED_ORIG_SHA256 = "d2eb1901aaf9a2af4a9f87ba2b0b1482e188d851a52004e221500a5036ba5813"
EXPECTED_PATCHED_SHA256 = "efef7cb73f4302f04a85dcb9adacf7376b05712acf7350b1fa02ae2fc26d4829"

# Exact file offsets (VA - 0x400000) verified against GOG Linux 1.174 `mb_warband_linux`.
ENGINE_PATCHES: List[Dict[str, object]] = [
    {
        "name": "patch_1_0xde94cf_rgl_end_ptr",
        "file_off": 0x9E94CF,
        "va": 0xDE94CF,
        "orig_hex": "50e8dbfcffff9066",
        "patched_hex": "8b471448034708c3",
        "desc": "Direct rgl container end-pointer fast path (eliminates crash/overhead)",
    },
    {
        "name": "patch_2_0xde94ef_rgl_end_ptr",
        "file_off": 0x9E94EF,
        "va": 0xDE94EF,
        "orig_hex": "50e8dbfcffff9066",
        "patched_hex": "8b471448034708c3",
        "desc": "Direct rgl container end-pointer fast path #2",
    },
    {
        "name": "patch_3_0xdffeaa_null_guard",
        "file_off": 0x9FFEAA,
        "va": 0xDFFEAA,
        "orig_hex": "6641837d0a00498d7508742a662e0f1f840000000000",
        "patched_hex": "4d85ed74316641837d0a007429498d75089090909090",
        "desc": "NULL-pointer guard on r13 before word dereference",
    },
    {
        "name": "patch_4_0xe26388_matWorldArray_heap_overflow",
        "file_off": 0xA26388,
        "va": 0xE26388,
        "orig_hex": "4c89e748c1e708",
        "patched_hex": "bf002000009090",
        "desc": "CRITICAL 0-day fix: allocate 0x2000B instead of (7<<8)=0x700B for 8*256B matWorldArray (prevents smallbin heap corruption)",
    },
    {
        "name": "patch_5_0xfde399_bone_clamp_32",
        "file_off": 0xBDE399,
        "va": 0xFDE399,
        "orig_hex": "4885ed0f8440070000488b44240885ed89280f8ef7060000",
        "patched_hex": "0f8443070000b82000000039c50f4fe8488b442408892890",
        "desc": "Clamp skeleton bone count to 32 (prevents shader uniform overflow)",
    },
    {
        "name": "patch_6_0xfe7638_null_mesh_guard",
        "file_off": 0xBE7638,
        "va": 0xFE7638,
        "orig_hex": "8d048001c089c10f84e62b0000498b442448488b1080ba31020000004889d07510",
        "patched_hex": "0f84ed2b00006bc80a498b4424484885c00f84dc2b0000488b00eb0c0f1f440000",
        "desc": "NULL guard before dereferencing mesh/material pointer in render loop",
    },
]

REQUIRED_MODULE_INI_FLAGS: Dict[str, str] = {
    "reduce_texture_loader_memory_usage": "0",
    "use_texture_degration_cache": "0",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_module_ini(ini_path: pathlib.Path) -> List[str]:
    errors: List[str] = []
    if not ini_path.is_file():
        return [f"module.ini not found at {ini_path}"]
    text = ini_path.read_text(encoding="utf-8", errors="replace")
    for key, expected in REQUIRED_MODULE_INI_FLAGS.items():
        matches = re.findall(rf"(?m)^\s*{re.escape(key)}\s*=\s*([^\s#]+)", text)
        if not matches:
            errors.append(f"module.ini missing `{key} = {expected}`")
        elif matches[-1] != expected:
            errors.append(
                f"module.ini has `{key} = {matches[-1]}` (MUST be `{expected}` on Linux to prevent directx_thread heap corruption)"
            )
    return errors


def fix_module_ini(ini_path: pathlib.Path) -> List[str]:
    changes: List[str] = []
    text = ini_path.read_text(encoding="utf-8", errors="replace")
    for key, expected in REQUIRED_MODULE_INI_FLAGS.items():
        pattern = re.compile(rf"(?m)^(\s*{re.escape(key)}\s*=\s*)[^\s#]+")
        if pattern.search(text):
            new_text = pattern.sub(rf"\g<1>{expected}", text)
            if new_text != text:
                text = new_text
                changes.append(f"set {key} = {expected}")
        else:
            text = text.rstrip("\n") + f"\n{key} = {expected}\n"
            changes.append(f"appended {key} = {expected}")
    if changes:
        ini_path.write_text(text, encoding="utf-8")
    return changes


def inspect_engine_binary(bin_path: pathlib.Path) -> Tuple[bool, List[str], List[str]]:
    """Return (all_patched, status_lines, error_lines)."""
    data = bin_path.read_bytes()
    status_lines: List[str] = []
    errors: List[str] = []
    if len(data) != EXPECTED_FILE_SIZE:
        errors.append(
            f"Unexpected binary size {len(data)} (expected {EXPECTED_FILE_SIZE}) for {bin_path}"
        )
        return False, status_lines, errors

    all_patched = True
    for spec in ENGINE_PATCHES:
        off = int(spec["file_off"])
        orig = bytes.fromhex(str(spec["orig_hex"]))
        patched = bytes.fromhex(str(spec["patched_hex"]))
        cur = data[off : off + len(orig)]
        if cur == patched:
            status_lines.append(f"  [OK]      {spec['name']} (file 0x{off:x})")
        elif cur == orig:
            all_patched = False
            errors.append(
                f"REVERTED {spec['name']} at file 0x{off:x} (VA 0x{int(spec['va']):x}): {spec['desc']}"
            )
        else:
            all_patched = False
            errors.append(
                f"UNKNOWN BYTES at {spec['name']} (file 0x{off:x}): got {cur.hex()}"
            )

    digest = sha256_bytes(data)
    if all_patched and digest != EXPECTED_PATCHED_SHA256:
        errors.append(
            f"All 6 hunks matched, but full SHA-256 differs: got {digest}, expected {EXPECTED_PATCHED_SHA256}"
        )
        all_patched = False
    return all_patched, status_lines, errors


def apply_engine_patches(bin_path: pathlib.Path) -> Tuple[bool, str]:
    data = bytearray(bin_path.read_bytes())
    if len(data) != EXPECTED_FILE_SIZE:
        return False, f"Refusing to patch: size {len(data)} != {EXPECTED_FILE_SIZE}"

    orig_backup = bin_path.with_name(bin_path.name + ".bak_orig")
    patched_backup = bin_path.with_name(bin_path.name + ".patched_6fixes")
    if sha256_bytes(bytes(data)) == EXPECTED_ORIG_SHA256 and not orig_backup.exists():
        shutil.copy2(bin_path, orig_backup)

    applied = 0
    for spec in ENGINE_PATCHES:
        off = int(spec["file_off"])
        orig = bytes.fromhex(str(spec["orig_hex"]))
        patched = bytes.fromhex(str(spec["patched_hex"]))
        cur = bytes(data[off : off + len(orig)])
        if cur == patched:
            continue
        if cur == orig:
            data[off : off + len(patched)] = patched
            applied += 1
        else:
            return (
                False,
                f"ABORT: unknown bytes at {spec['name']} (0x{off:x}): {cur.hex()}",
            )

    digest = sha256_bytes(bytes(data))
    if digest != EXPECTED_PATCHED_SHA256:
        return (
            False,
            f"ABORT: post-patch SHA-256 mismatch ({digest} != {EXPECTED_PATCHED_SHA256})",
        )

    orig_mode = stat.S_IMODE(bin_path.stat().st_mode) | 0o111
    fd, tmp_name = tempfile.mkstemp(prefix=bin_path.name + ".", suffix=".tmp", dir=str(bin_path.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(bytes(data))
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, orig_mode)
        os.replace(tmp_path, bin_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
    shutil.copy2(bin_path, patched_backup)
    os.chmod(patched_backup, orig_mode)
    return True, f"Applied {applied} missing patch(es); SHA-256 verified ({digest[:16]}...)"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify or apply the 6 Linux mb_warband_linux engine patches and module.ini memory flags."
    )
    parser.add_argument("--check", action="store_true", help="Check status and exit non-zero on drift (default).")
    parser.add_argument("--apply", action="store_true", help="Atomically apply missing engine patches and fix module.ini.")
    parser.add_argument("--game-dir", type=pathlib.Path, default=None, help="Path to Mount Blade Warband/game directory.")
    parser.add_argument("--mod-dir", type=pathlib.Path, default=None, help="Path to SnS_remake module directory.")
    parser.add_argument("--require-binary", action="store_true", help="Fail non-zero if mb_warband_linux is not found (use in local launchers).")
    args = parser.parse_args()

    mod_dir = args.mod_dir or pathlib.Path(__file__).resolve().parent.parent
    game_dir = args.game_dir or pathlib.Path(
        os.environ.get("SNS_GAME_DIR", str(mod_dir.parent.parent))
    )
    ini_path = mod_dir / "module.ini"
    bin_path = game_dir / "mb_warband_linux"

    # 1. module.ini check/fix (runs in BOTH local and source-only CI)
    if args.apply:
        ini_changes = fix_module_ini(ini_path)
        if ini_changes:
            print(f"[EngineGuard] Updated {ini_path.name}: {', '.join(ini_changes)}")
    ini_errors = check_module_ini(ini_path)
    if ini_errors:
        for e in ini_errors:
            print(f"[EngineGuard] ERROR: {e}", file=sys.stderr)
        return 1
    print(f"[EngineGuard] module.ini Linux memory flags OK ({ini_path.name})")

    # 2. mb_warband_linux binary check/fix (gracefully skipped in source-only GitHub CI)
    if not bin_path.is_file():
        if args.require_binary:
            print(f"[EngineGuard] ERROR: Required binary not found at {bin_path}", file=sys.stderr)
            return 1
        print(f"[EngineGuard] [SKIP] {bin_path} not present (source-only CI mode).")
        return 0

    if args.apply:
        ok, msg = apply_engine_patches(bin_path)
        if not ok:
            print(f"[EngineGuard] ERROR: {msg}", file=sys.stderr)
            return 1
        print(f"[EngineGuard] {msg}")

    all_ok, status_lines, bin_errors = inspect_engine_binary(bin_path)
    if all_ok:
        print(
            f"[EngineGuard] PASS: mb_warband_linux has all 6/6 patches active (SHA-256 {EXPECTED_PATCHED_SHA256[:16]}...)"
        )
        return 0

    print("[EngineGuard] FAIL: mb_warband_linux patch drift detected!", file=sys.stderr)
    for line in status_lines:
        print(line, file=sys.stderr)
    for err in bin_errors:
        print(f"  [FAIL]    {err}", file=sys.stderr)
    print(
        "  --> Run: python3 tools/verify_and_patch_engine.py --apply",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
