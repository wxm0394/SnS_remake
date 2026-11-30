#!/usr/bin/env python3
"""
Append SRML missing and alias scene props to SnS scene_props.txt
"""
import json
import os

LAB_DIR = os.environ.get("SNS_LAB_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(LAB_DIR, "tools", "srml_strongholds_manifest.json")
SCENE_PROPS_PATH = os.path.join(LAB_DIR, "scene_props.txt")

def main():
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    
    missing_props = manifest["missing_props"]
    alias_props = manifest["alias_props"]
    
    # Read current scene_props.txt
    with open(SCENE_PROPS_PATH, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    
    # Update count on line 2 (0-indexed line 1)
    current_count = int(lines[1].strip())
    new_count = current_count + len(missing_props) + len(alias_props)
    lines[1] = f"  {new_count}\n"
    print(f"Updated scene prop count: {current_count} -> {new_count}")
    
    # Build new prop entries
    new_entries = []
    
    # Add missing props (with spr_srml_ prefix)
    for prop in missing_props:
        name = prop["name"]
        flags = prop["flags"]
        mesh = prop["mesh"]
        body = prop["body"]
        trigs = prop.get("trigs", [])
        
        # Use spr_srml_ prefix for missing props (strip existing spr_ prefix)
        if name.startswith("spr_"):
            new_name = f"spr_srml_{name[4:]}"
        else:
            new_name = f"spr_srml_{name}"
        
        # Handle "0" mesh/body
        if mesh == "0":
            mesh = "0"
        if body == "0":
            body = "0"
        
        entry = f"{new_name} {flags} {mesh} {body} {len(trigs)}"
        if trigs:
            entry += "\n" + "\n".join(trigs)
        new_entries.append(entry)
    
    # Add alias props (spr_srml_* names)
    for orig_name, info in alias_props.items():
        alias_name = info["alias"]  # e.g., spr_srml_apple_a
        flags = info["flags"]
        mesh = info["mesh"]
        body = info["body"]
        trigs = info.get("trigs", [])
        
        if mesh == "0":
            mesh = "0"
        if body == "0":
            body = "0"
        
        entry = f"{alias_name} {flags} {mesh} {body} {len(trigs)}"
        if trigs:
            entry += "\n" + "\n".join(trigs)
        new_entries.append(entry)
    
    # Append to file (before the last empty lines)
    # Find the last non-empty line
    last_idx = len(lines) - 1
    while last_idx >= 0 and lines[last_idx].strip() == "":
        last_idx -= 1
    
    # Insert after the last entry (which ends with a blank line)
    insert_idx = last_idx + 1
    
    # Add blank line before new entries if needed
    if insert_idx < len(lines) and lines[insert_idx].strip() != "":
        new_entries = [""] + new_entries
    
    # Join with double newlines between entries (as per file format)
    new_content = "\n\n".join(new_entries) + "\n\n"
    
    # Insert
    lines.insert(insert_idx, new_content)
    
    # Write back
    with open(SCENE_PROPS_PATH, "w", encoding="utf-8") as f:
        f.writelines(lines)
    
    print(f"Appended {len(missing_props)} missing props + {len(alias_props)} alias props = {len(new_entries)} total")
    print(f"Written to {SCENE_PROPS_PATH}")

if __name__ == "__main__":
    main()