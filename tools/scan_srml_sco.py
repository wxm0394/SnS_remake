from pathlib import Path
#!/usr/bin/env python3

import os
import struct
from collections import defaultdict

# Constants for SCO file parsing
SCO_MAGIC = b'SCO'
SCO_VERSION = 1

# Scene object types
offset = 0
SCO_TYPE_EMPTY = offset; offset += 1
SCO_TYPE_MESH = offset; offset += 1
SCO_TYPE_SPRITE = offset; offset += 1
SCO_TYPE_INSTANCE = offset; offset += 1
SCO_TYPE_LIGHT = offset; offset += 1
SCO_TYPE_PROP = offset; offset += 1
SCO_TYPE_AREA = offset; offset += 1
SCO_TYPE_BODY = offset; offset += 1
SCO_TYPE_DYNAMIC = offset; offset += 1
SCO_TYPE_PLAYER = offset; offset += 1
SCO_TYPE_SOUND = offset; offset += 1
SCO_TYPE_OBSTACLE = offset; offset += 1
SCO_TYPE_BOX = offset; offset += 1
SCO_TYPE_CAMERA = offset; offset += 1
SCO_TYPE_DUMMY = offset; offset += 1

# Scene object flags
offset = 0
SCO_FLAG_ACTIVE = 1 << offset; offset += 1
SCO_FLAG_VISIBLE = 1 << offset; offset += 1
SCO_FLAG_USED = 1 << offset; offset += 1
SCO_FLAG_DYNAMIC = 1 << offset; offset += 1
SCO_FLAG_PLACE_AT_ORIGIN = 1 << offset; offset += 1
SCO_FLAG_PLACE_AT_BOUNDS_CENTER = 1 << offset; offset += 1
SCO_FLAG_ROTATE_X_90 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_Y_90 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_Z_90 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_X_270 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_Y_270 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_Z_270 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_X_180 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_Y_180 = 1 << offset; offset += 1
SCO_FLAG_ROTATE_Z_180 = 1 << offset; offset += 1
SCO_FLAG_HAS_ITEM = 1 << offset; offset += 1
SCO_FLAG_HAS_SKEL = 1 << offset; offset += 1
SCO_FLAG_HAS_PHYSICS = 1 << offset; offset += 1
SCO_FLAG_HAS_COLLISION = 1 << offset; offset += 1
SCO_FLAG_HAS_MESH = 1 << offset; offset += 1
SCO_FLAG_HAS_SHADOW = 1 << offset; offset += 1
SCO_FLAG_HAS_LIGHTMAP = 1 << offset; offset += 1
SCO_FLAG_HAS_LOD = 1 << offset; offset += 1
SCO_FLAG_HAS_SPRITE = 1 << offset; offset += 1
SCO_FLAG_HAS_SOUND = 1 << offset; offset += 1
SCO_FLAG_HAS_OBSTACLE = 1 << offset; offset += 1
SCO_FLAG_HAS_BOX = 1 << offset; offset += 1
SCO_FLAG_HAS_CAMERA = 1 << offset; offset += 1
SCO_FLAG_HAS_DUMMY = 1 << offset; offset += 1

# Scene object data types
offset = 0
SCO_DATA_TYPE_NONE = offset; offset += 1
SCO_DATA_TYPE_MESH = offset; offset += 1
SCO_DATA_TYPE_SPRITE = offset; offset += 1
SCO_DATA_TYPE_INSTANCE = offset; offset += 1
SCO_DATA_TYPE_LIGHT = offset; offset += 1
SCO_DATA_TYPE_PROP = offset; offset += 1
SCO_DATA_TYPE_AREA = offset; offset += 1
SCO_DATA_TYPE_BODY = offset; offset += 1
SCO_DATA_TYPE_DYNAMIC = offset; offset += 1
SCO_DATA_TYPE_PLAYER = offset; offset += 1
SCO_DATA_TYPE_SOUND = offset; offset += 1
SCO_DATA_TYPE_OBSTACLE = offset; offset += 1
SCO_DATA_TYPE_BOX = offset; offset += 1
SCO_DATA_TYPE_CAMERA = offset; offset += 1
SCO_DATA_TYPE_DUMMY = offset; offset += 1

# Scene object data flags
offset = 0
SCO_DATA_FLAG_NONE = 0
SCO_DATA_FLAG_HAS_MESH = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_SPRITE = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_INSTANCE = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_LIGHT = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_PROP = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_AREA = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_BODY = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_DYNAMIC = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_PLAYER = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_SOUND = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_OBSTACLE = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_BOX = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_CAMERA = 1 << offset; offset += 1
SCO_DATA_FLAG_HAS_DUMMY = 1 << offset; offset += 1

# Scene object data types
offset = 0
SCO_DATA_TYPE_NONE = offset; offset += 1
SCO_DATA_TYPE_MESH = offset; offset += 1
SCO_DATA_TYPE_SPRITE = offset; offset += 1
SCO_DATA_TYPE_INSTANCE = offset; offset += 1
SCO_DATA_TYPE_LIGHT = offset; offset += 1
SCO_DATA_TYPE_PROP = offset; offset += 1
SCO_DATA_TYPE_AREA = offset; offset += 1
SCO_DATA_TYPE_BODY = offset; offset += 1
SCO_DATA_TYPE_DYNAMIC = offset; offset += 1
SCO_DATA_TYPE_PLAYER = offset; offset += 1
SCO_DATA_TYPE_SOUND = offset; offset += 1
SCO_DATA_TYPE_OBSTACLE = offset; offset += 1
SCO_DATA_TYPE_BOX = offset; offset += 1
SCO_DATA_TYPE_CAMERA = offset; offset += 1
SCO_DATA_TYPE_DUMMY = offset; offset += 1

def parse_sco_file(file_path):
    """Parse a Warband SCO file and extract object information."""
    with open(file_path, 'rb') as f:
        # Read header
        magic = f.read(3)
        if magic != SCO_MAGIC:
            raise ValueError(f"Invalid SCO file: {file_path}")
        
        version = struct.unpack('<I', f.read(4))[0]
        if version != SCO_VERSION:
            raise ValueError(f"Unsupported SCO version: {version}")
        
        # Read object count
        object_count = struct.unpack('<I', f.read(4))[0]
        
        # Read objects
        objects = []
        for _ in range(object_count):
            obj_type = struct.unpack('<B', f.read(1))[0]
            flags = struct.unpack('<I', f.read(4))[0]
            
            # Read object data based on type
            if obj_type == SCO_TYPE_MESH:
                mesh_name = f.read(64).decode('utf-8').rstrip('\x00')
                objects.append({'type': 'mesh', 'name': mesh_name, 'flags': flags})
            elif obj_type == SCO_TYPE_PROP:
                prop_name = f.read(64).decode('utf-8').rstrip('\x00')
                objects.append({'type': 'prop', 'name': prop_name, 'flags': flags})
            elif obj_type == SCO_TYPE_DYNAMIC:
                dynamic_name = f.read(64).decode('utf-8').rstrip('\x00')
                objects.append({'type': 'dynamic', 'name': dynamic_name, 'flags': flags})
            else:
                # Skip other object types
                f.read(64)
                objects.append({'type': 'other', 'flags': flags})
        
    return objects

def scan_sco_files(sco_dir, keywords):
    """Scan SCO files in a directory for objects containing specific keywords."""
    results = defaultdict(list)
    
    for root, _, files in os.walk(sco_dir):
        for file in files:
            if file.endswith('.sco'):
                file_path = os.path.join(root, file)
                try:
                    objects = parse_sco_file(file_path)
                    for obj in objects:
                        if any(keyword in obj.get('name', '').lower() for keyword in keywords):
                            results[file].append(obj)
                except Exception as e:
                    print(f"Error parsing {file_path}: {e}")
    
    return results

def main():
    sco_dir = str(Path(__file__).resolve().parent.parent.parent.parent) + '/Modules/SRML 0.76 RTS NC1.7/SceneObj'
    keywords = ['qi_qiu', 're_qi', 'huo_ta', 'yan_men', 'balloon', 'airship', 'fei_ting', 'fei_chuan']
    
    results = scan_sco_files(sco_dir, keywords)
    
    if results:
        print("Found objects containing balloon/airship keywords:")
        for file, objects in results.items():
            print(f"\nFile: {file}")
            for obj in objects:
                print(f"  Type: {obj['type']}, Name: {obj.get('name', 'N/A')}, Flags: {obj['flags']}")
    else:
        print("No objects containing balloon/airship keywords found.")

if __name__ == '__main__':
    main()