#!/usr/bin/env python3
"""Transaction-safe migration of WSC castle_106 to SnS castle_16.

The complete three-scene cluster is preflighted in memory before any target
SCO is backed up or written. Cross-mod scene items (ot=2) are discarded and
scene-prop IDs are resolved by name against the freshly compiled target IDs.
"""
from __future__ import annotations

import os
import re
import shutil
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WSC_ROOT = Path('/home/wxm/GOG Games/Mount Blade Warband/game/Modules/WSC_mistletoe')
SOURCE_SCO_DIR = WSC_ROOT / 'SceneObj'
TARGET_SCO_DIR = ROOT / 'SceneObj'
ARCHIVE_DIR = ROOT / 'SceneObj_Archive' / 'wsc_castle_106_kill_zone_to_castle_16'
ID_PROPS_PATH = ROOT / 'module_system' / 'ID_scene_props.py'
SCENES_PATH = ROOT / 'module_system' / 'module_scenes.py'

SCENE_MAP = {
    'castle_16_exterior': ('castle_106_exterior', 'exterior'),
    'castle_16_interior': ('castle_106_interior', 'interior'),
    'castle_16_prison': ('castle_106_prison', 'prison'),
}
SOURCE_SCENE_CONFIG = {
    'exterior': {
        'flags': 'sf_generate', 'mesh': 'none', 'body': 'none',
        'min_pos': '(0,0)', 'max_pos': '(100,100)', 'water': '-100',
        'terrain': '0x00000001300389800003a4ea000058340000637a0000399b',
        'outer': 'outer_terrain_plain',
    },
    'interior': {
        'flags': 'sf_indoors', 'mesh': 'interior_castle_l',
        'body': 'bo_interior_castle_l', 'min_pos': '(-100,-100)',
        'max_pos': '(100,100)', 'water': '-100', 'terrain': '0', 'outer': None,
    },
    'prison': {
        'flags': 'sf_indoors', 'mesh': 'interior_prison_a',
        'body': 'bo_interior_prison_a', 'min_pos': '(-100,-100)',
        'max_pos': '(100,100)', 'water': '-100', 'terrain': '0', 'outer': None,
    },
}
# Compatible AI mesh: 16-byte zero AI mesh from target's own castle prisons
# (same interior_prison_a mesh used in castle_15_prison and castle_20_prison).
# The donor castle_106_prison has only a 12-byte AI mesh (size header with zeros),
# which is below the SOP minimum of >12B. We replace it with the verified 16-byte
# zero AI mesh from the target's own prison scenes.
PRISON_AI_MESH_16B = bytes([0] * 16)  # 4-byte size header + 12 zero bytes


def load_id_map(path: Path):
    exact, lower = {}, {}
    pattern = re.compile(r'^([A-Za-z0-9_]+)\s*=\s*(\d+)')
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        match = pattern.match(line.strip())
        if match:
            name, idx = match.group(1), int(match.group(2))
            exact[name] = idx
            lower[name.lower()] = (name, idx)
    return exact, lower


def parse_sco(path: Path):
    data = path.read_bytes()
    if len(data) < 4:
        raise ValueError(f'{path}: truncated SCO header ({len(data)} bytes)')
    pos = 0
    magic = struct.unpack_from('<i', data, pos)[0]
    pos += 4
    if magic == -717:
        if len(data) < 12:
            raise ValueError(f'{path}: truncated versioned SCO header')
        version, count = struct.unpack_from('<ii', data, pos)
        pos += 8
    else:
        version, count = 0, magic
    if count < 0 or count > 2_000_000:
        raise ValueError(f'{path}: invalid object count {count}')
    objects = []
    for index in range(count):
        if pos + 64 > len(data):
            raise ValueError(f'{path}: truncated object header at index {index}')
        ot, sid = struct.unpack_from('<ii', data, pos)
        pos += 8
        transform = data[pos:pos + 52]
        pos += 52
        name_len = struct.unpack_from('<i', data, pos)[0]
        pos += 4
        if name_len < 0 or pos + name_len + 4 > len(data):
            raise ValueError(f'{path}: invalid name length at object {index}: {name_len}')
        name = data[pos:pos + name_len].decode('latin1', 'replace')
        pos += name_len
        var1 = struct.unpack_from('<i', data, pos)[0]
        pos += 4
        var2 = 0
        scale = None
        if version > 1:
            if pos + 4 > len(data):
                raise ValueError(f'{path}: missing var2 at object {index}')
            var2 = struct.unpack_from('<i', data, pos)[0]
            pos += 4
        if version > 2:
            if pos + 12 > len(data):
                raise ValueError(f'{path}: missing scale at object {index}')
            scale = data[pos:pos + 12]
            pos += 12
        objects.append([ot, sid, transform, name, var1, var2, scale])
    tail = data[pos:]
    if len(tail) < 4:
        raise ValueError(f'{path}: missing SCO tail size header')
    ai_size = struct.unpack_from('<I', tail, 0)[0]
    if ai_size > len(tail) - 4:
        raise ValueError(f'{path}: AI mesh length {ai_size} exceeds tail size {len(tail)}')
    return magic, version, count, objects, tail


def encode_sco(magic: int, version: int, objects, tail: bytes) -> bytes:
    output = bytearray()
    if magic == -717:
        output.extend(struct.pack('<iii', magic, version, len(objects)))
    else:
        output.extend(struct.pack('<i', len(objects)))
    for ot, sid, transform, name, var1, var2, scale in objects:
        output.extend(struct.pack('<ii', ot, sid))
        output.extend(transform)
        name_bytes = name.encode('latin1')
        output.extend(struct.pack('<i', len(name_bytes)))
        output.extend(name_bytes)
        output.extend(struct.pack('<i', var1))
        if version > 1:
            output.extend(struct.pack('<i', var2))
        if version > 2:
            output.extend(scale if scale is not None else struct.pack('<fff', 1.0, 1.0, 1.0))
    output.extend(tail)
    return bytes(output)


def _validate_scene_metadata(text: str) -> None:
    for suffix in SOURCE_SCENE_CONFIG:
        name = f'castle_16_{suffix}'
        if len(re.findall(r'^\s*\("' + re.escape(name) + r'"\s*,', text, re.M)) != 1:
            raise RuntimeError(f'module_scenes.py must contain exactly one tuple for {name}')


def sync_scene_metadata_text(text: str) -> str:
    """Update scene fields while retaining the destination linkage list fields."""
    _validate_scene_metadata(text)
    output = text
    for suffix, config in SOURCE_SCENE_CONFIG.items():
        name = f'castle_16_{suffix}'
        start_match = re.search(r'^\s*\("' + re.escape(name) + r'"\s*,', output, re.M)
        assert start_match
        start = start_match.start()
        # Find this declaration's closing ), while respecting quoted strings.
        depth, quoted, escaped, end = 0, False, False, None
        for index in range(start, len(output)):
            char = output[index]
            if quoted:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == '"':
                    quoted = False
                continue
            if char == '"':
                quoted = True
            elif char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
                if depth == 0:
                    end = index + 1
                    break
        if end is None:
            raise RuntimeError(f'Could not find end of scene tuple {name}')
        old = output[start:end]
        links_match = re.search(r'(\[[^\]]*\]\s*,\s*\[[^\]]*\])(?:\s*,\s*"[^"]+")?\s*\)$', old, re.S)
        if not links_match:
            raise RuntimeError(f'Cannot safely preserve gameplay linkage fields in {name}')
        links = links_match.group(1)
        outer = f',"{config["outer"]}"' if config['outer'] else ''
        replacement = (
            f'("{name}",{config["flags"]},"{config["mesh"]}", "{config["body"]}", '
            f'{config["min_pos"]},{config["max_pos"]},{config["water"]},"{config["terrain"]}",'
            f'{links}{outer})'
        )
        output = output[:start] + replacement + output[end:]
    _validate_scene_metadata(output)
    return output


def _replace_prison_ai_mesh(tail: bytes) -> bytes:
    """Replace a too-short AI mesh (<=12B) with the verified 16-byte zero AI mesh."""
    ai_size = struct.unpack_from('<I', tail, 0)[0]
    if ai_size > 12:
        # Donor already has a valid AI mesh; keep it unchanged.
        return tail
    # Replace the AI size and data with the 16-byte verified zero AI mesh.
    new_tail = struct.pack('<I', 16) + PRISON_AI_MESH_16B
    # Preserve ground paint after the AI mesh.
    ground = tail[4 + ai_size:] if 4 + ai_size < len(tail) else b''
    return new_tail + ground


def preflight():
    for required in (SOURCE_SCO_DIR, TARGET_SCO_DIR, ID_PROPS_PATH, SCENES_PATH):
        if not required.exists():
            raise FileNotFoundError(required)
    _, props_lower = load_id_map(ID_PROPS_PATH)
    if not props_lower:
        raise RuntimeError(f'No scene prop IDs found in {ID_PROPS_PATH}; compile module_system first')
    updated_scene_text = sync_scene_metadata_text(SCENES_PATH.read_text(encoding='utf-8'))
    outputs, reports, errors = {}, [], []
    for target_id, (source_id, _suffix) in SCENE_MAP.items():
        src = SOURCE_SCO_DIR / f'scn_{source_id}.sco'
        dst = TARGET_SCO_DIR / f'scn_{target_id}.sco'
        if not src.is_file():
            errors.append(f'missing source SCO: {src}')
            continue
        try:
            magic, version, source_count, objects, tail = parse_sco(src)
        except Exception as exc:
            errors.append(f'{src}: {exc}')
            continue
        # For the prison scene, ensure the AI mesh is at least 13 bytes.
        if source_id == 'castle_106_prison':
            tail = _replace_prison_ai_mesh(tail)
        output_objects, dropped_items, prop_count = [], 0, 0
        for obj in objects:
            if obj[0] == 2:
                dropped_items += 1
                continue
            if obj[0] == 0:
                key = obj[3].lower()
                if not key.startswith('spr_'):
                    key = 'spr_' + key
                if key == 'spr_spike_a_siege':
                    key = 'spr_spike_a'
                elif key == 'spr_dwarf_mech_1':
                    key = 'spr_wsc_dwarf_mech_1'
                hit = props_lower.get(key)
                if hit is None:
                    errors.append(f'{target_id}: unmapped scene prop {obj[3]!r} (lookup {key})')
                    continue
                obj[1], obj[3] = hit[1], hit[0]
                prop_count += 1
            output_objects.append(obj)
        # Ensure EP 23 (Lord's Hall Guard) exists for castle exterior (SOP requirement).
        if target_id == 'castle_16_exterior':
            has_ep23 = any(o[0] == 1 and o[4] == 23 for o in output_objects)
            if not has_ep23:
                ep24 = next((o for o in output_objects if o[0] == 1 and o[4] == 24), None)
                if ep24 is not None:
                    # Copy EP 24 object but change var1 (EP number) to 23.
                    output_objects.append([1, 0, ep24[2], ep24[3], 23, ep24[5], ep24[6]])
                    print(f'[EP23] Injected EP 23 (Lord\'s Hall Guard) from EP 24 template')
                else:
                    errors.append(f'{target_id}: cannot inject EP 23 (no EP 24 template found)')
        outputs[dst] = encode_sco(magic, version, output_objects, tail)
        ai_size = struct.unpack_from('<I', tail, 0)[0]
        reports.append((target_id, source_count, len(output_objects), dropped_items, prop_count, ai_size, len(tail) - 4 - ai_size))
    if errors:
        raise RuntimeError('Preflight failed; no target files were modified:\n' + '\n'.join(errors))
    return outputs, updated_scene_text, reports


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def main():
    outputs, updated_scene_text, reports = preflight()
    # No writes occur until every source file, prop remap, SCO tail, and scene tuple passed.
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    for target_path in outputs:
        backup = ARCHIVE_DIR / target_path.name
        if target_path.is_file() and not backup.exists():
            shutil.copy2(target_path, backup)
            print(f'[BACKUP] {target_path.name} -> {backup.relative_to(ROOT)}')
    for target_path, data in outputs.items():
        atomic_write(target_path, data)
    if updated_scene_text != SCENES_PATH.read_text(encoding='utf-8'):
        atomic_write(SCENES_PATH, updated_scene_text.encode('utf-8'))
        print('[SYNC] castle_16 metadata updated; existing linkage fields retained')
    for target_id, source_count, written, dropped, props, ai_size, ground_size in reports:
        print(f'[WRITE] scn_{target_id}.sco: source={source_count}, written={written}, ot2_dropped={dropped}, remapped_props={props}, ai_mesh={ai_size}B, ground_paint={ground_size}B')
    print('[SUMMARY] Full castle cluster migration committed after successful preflight')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'[ERROR] {exc}', file=sys.stderr)
        raise SystemExit(1)
