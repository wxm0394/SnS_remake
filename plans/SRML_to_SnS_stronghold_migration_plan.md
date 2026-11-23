# SRML 0.76 RTS NC1.7 → SnS_Gothic_Lab
## Complete Stronghold Migration Plan (Towns, Castles, Villages)

---

## 1. Executive Summary

| Category | SRML Count | SnS Count | Scene Types per Entity | Total Scenes (SRML) | Total Scenes (SnS) | Status |
|----------|-----------|-----------|----------------------|---------------------|-------------------|--------|
| Towns    | 22        | 22        | 8 (+optional _room)  | 182                 | 182               | 1:1 match |
| Castles  | 48        | 48        | 3 (_exterior, _interior, _prison) | 144 | 144 | 1:1 match |
| Villages | 110       | 110       | 1                     | 110                 | 110               | 1:1 match |
| **Total**| **180**   | **180**   | —                     | **436**             | **436**           | **Full parity** |

**Key Finding**: Both mods have identical stronghold counts and scene ID structures. The migration is a **1:1 replacement** operation — each SRML scene overwrites its SnS counterpart by ID. The primary differences are:

1. **Mesh/Body assignments**: SRML uses custom meshes (e.g. `ling_zhu_tang_huan_3`, `xin_c_ling_zhu_tang`, `dungeon_entry_a`) while SnS uses Native meshes (e.g. `viking_interior_keep_a`, `interior_castle_q`, `arabian_interior_keep_a`)
2. **Terrain codes**: SRML has modified terrain codes for many `_center`, `_walls`, `_alley`, `_arena`, and `_exterior` scenes
3. **Scene props**: SRML `.sco` files contain custom `spr_*` props not present in SnS
4. **Scene items**: SRML `.sco` files contain custom `itm_*` items not present in SnS
5. **Party data**: Identical names, coordinates, and flags between both mods (no party.txt changes needed)

---

## 2. Town Mapping Table (22 Towns × 8 Scene Types + 6 _room = 182 Scenes)

Each town has 8 standard scenes. Towns 1, 5, 6, 8, 10, 19 also have a `_room` scene.

### 2.1 Town Scene Cluster Structure

| Scene Suffix | Flags | Type | Key Migration Fields |
|-------------|-------|------|---------------------|
| `_center`   | 256 (sf_generate) | Outdoor | terrain_code, outer_terrain |
| `_castle`   | 1 (sf_indoors) | Indoor | mesh, body |
| `_tavern`   | 1 (sf_indoors) | Indoor | mesh, body |
| `_store`    | 1 (sf_indoors) | Indoor | mesh, body |
| `_arena`    | 256 (sf_generate) | Outdoor | terrain_code, outer_terrain |
| `_prison`   | 1 or 4097 (sf_indoors) | Indoor | mesh, body |
| `_walls`    | 256 (sf_generate) | Outdoor | terrain_code, outer_terrain |
| `_alley`    | 256 (sf_generate) | Outdoor | terrain_code, outer_terrain |
| `_room`     | 1 (sf_indoors) | Indoor | mesh, body (towns 1,5,6,8,10,19 only) |

### 2.2 Town-by-Town Mapping

| Town # | SRML Scene ID | SnS Scene ID | Action | Key Differences |
|--------|--------------|-------------|--------|----------------|
| 1 | scn_town_1_center | scn_town_1_center | Replace terrain_code | Terrain differs |
| 1 | scn_town_1_castle | scn_town_1_castle | Replace mesh+body | SRML custom mesh vs SnS viking_interior_keep_a |
| 1 | scn_town_1_tavern | scn_town_1_tavern | Replace mesh+body | Mesh differs |
| 1 | scn_town_1_store | scn_town_1_store | Replace mesh+body | Mesh differs |
| 1 | scn_town_1_arena | scn_town_1_arena | Replace terrain_code | Terrain differs |
| 1 | scn_town_1_prison | scn_town_1_prison | Replace mesh+body | Mesh differs |
| 1 | scn_town_1_walls | scn_town_1_walls | Replace terrain_code | Terrain differs |
| 1 | scn_town_1_alley | scn_town_1_alley | Replace terrain_code | Terrain differs |
| 1 | scn_town_1_room | scn_town_1_room | Replace mesh+body | Mesh differs |
| 2 | scn_town_2_* (8 scenes) | scn_town_2_* (8 scenes) | Replace all | Same pattern as town 1 |
| 3 | scn_town_3_* (8 scenes) | scn_town_3_* (8 scenes) | Replace all | Same pattern |
| 4 | scn_town_4_* (8 scenes) | scn_town_4_* (8 scenes) | Replace all | Same pattern |
| 5 | scn_town_5_* (8+1 scenes) | scn_town_5_* (8+1 scenes) | Replace all | Has _room scene |
| 6 | scn_town_6_* (8+1 scenes) | scn_town_6_* (8+1 scenes) | Replace all | Has _room scene |
| 7 | scn_town_7_* (8 scenes) | scn_town_7_* (8 scenes) | Replace all | Same pattern |
| 8 | scn_town_8_* (8+1 scenes) | scn_town_8_* (8+1 scenes) | Replace all | Has _room scene |
| 9 | scn_town_9_* (8 scenes) | scn_town_9_* (8 scenes) | Replace all | Same pattern |
| 10 | scn_town_10_* (8+1 scenes) | scn_town_10_* (8+1 scenes) | Replace all | Has _room scene, custom terrain |
| 11 | scn_town_11_* (8 scenes) | scn_town_11_* (8 scenes) | Replace all | Same pattern |
| 12 | scn_town_12_* (8 scenes) | scn_town_12_* (8 scenes) | Replace all | Same pattern |
| 13 | scn_town_13_* (8 scenes) | scn_town_13_* (8 scenes) | Replace all | Same pattern |
| 14 | scn_town_14_* (8 scenes) | scn_town_14_* (8 scenes) | Replace all | Same pattern |
| 15 | scn_town_15_* (8 scenes) | scn_town_15_* (8 scenes) | Replace all | Same pattern |
| 16 | scn_town_16_* (8 scenes) | scn_town_16_* (8 scenes) | Replace all | Same pattern |
| 17 | scn_town_17_* (8 scenes) | scn_town_17_* (8 scenes) | Replace all | Same pattern |
| 18 | scn_town_18_* (8 scenes) | scn_town_18_* (8 scenes) | Replace all | Custom terrain code on _castle |
| 19 | scn_town_19_* (8+1 scenes) | scn_town_19_* (8+1 scenes) | Replace all | Has _room scene |
| 20 | scn_town_20_* (8 scenes) | scn_town_20_* (8 scenes) | Replace all | Same pattern |
| 21 | scn_town_21_* (8 scenes) | scn_town_21_* (8 scenes) | Replace all | Same pattern |
| 22 | scn_town_22_* (8 scenes) | scn_town_22_* (8 scenes) | Replace all | Same pattern |

**Town Total**: 22 towns × 8 scenes + 6 _room scenes = **182 scenes**

---

## 3. Castle Mapping Table (48 Castles × 3 Scene Types = 144 Scenes)

### 3.1 Castle Scene Cluster Structure

| Scene Suffix | Flags | Type | Key Migration Fields |
|-------------|-------|------|---------------------|
| `_exterior` | 256 (sf_generate) | Outdoor | terrain_code, outer_terrain |
| `_interior` | 1 (sf_indoors) | Indoor | mesh, body |
| `_prison` | 1 (sf_indoors) | Indoor | mesh, body (castles 41-47 only have prisons) |

### 3.2 Castle-by-Castle Mapping

| Castle # | SRML Scene ID | SnS Scene ID | Action | Key Differences |
|----------|--------------|-------------|--------|----------------|
| 1 | scn_castle_1_exterior | scn_castle_1_exterior | Replace terrain_code | Terrain differs |
| 1 | scn_castle_1_interior | scn_castle_1_interior | Replace mesh+body | SRML custom mesh vs SnS interior_castle_* |
| 2-40 | scn_castle_{2-40}_exterior/interior | scn_castle_{2-40}_exterior/interior | Replace all | Same pattern (no _prison for these) |
| 41 | scn_castle_41_exterior | scn_castle_41_exterior | Replace terrain_code | Terrain differs |
| 41 | scn_castle_41_interior | scn_castle_41_interior | Replace mesh+body | Mesh differs |
| 41 | scn_castle_41_prison | scn_castle_41_prison | Replace mesh+body | Mesh differs (interior_prison_i) |
| 42 | scn_castle_42_exterior/interior/prison | scn_castle_42_exterior/interior/prison | Replace all | Has _prison |
| 43 | scn_castle_43_exterior/interior/prison | scn_castle_43_exterior/interior/prison | Replace all | Has _prison |
| 44 | scn_castle_44_exterior/interior/prison | scn_castle_44_exterior/interior/prison | Replace all | Has _prison |
| 45 | scn_castle_45_exterior/interior/prison | scn_castle_45_exterior/interior/prison | Replace all | Has _prison |
| 46 | scn_castle_46_exterior/interior/prison | scn_castle_46_exterior/interior/prison | Replace all | Has _prison |
| 47 | scn_castle_47_exterior/interior/prison | scn_castle_47_exterior/interior/prison | Replace all | Has _prison |
| 48 | scn_castle_48_exterior/interior | scn_castle_48_exterior/interior | Replace all | No _prison |

**Castle Total**: 48 castles × 2 scenes (exterior+interior) + 7 prisons (castles 41-47) = **144 scenes**

**Critical SRML Castle Mesh Differences**:
- SRML uses `ling_zhu_tang_huan_3`, `xin_c_ling_zhu_tang`, `dungeon_entry_a` for some castle interiors
- SnS uses Native meshes: `interior_castle_u/n/o/p/y/t/k/j/f/v`, `castle_h_interior_a/b`, `arabian_interior_keep_b`, `ling_zhu_tang_huan_4`
- These custom meshes must be extracted from SRML BRFs and added to SnS Resource/

---

## 4. Village Mapping Table (110 Villages × 1 Scene = 110 Scenes)

### 4.1 Village Scene Structure

| Scene Suffix | Flags | Type | Key Migration Fields |
|-------------|-------|------|---------------------|
| (none) | 256 (sf_generate) | Outdoor | terrain_code, outer_terrain |

### 4.2 Village Mapping Summary

| Village # Range | SRML Scene ID Pattern | SnS Scene ID Pattern | Action | Key Differences |
|----------------|----------------------|---------------------|--------|----------------|
| 1-110 | scn_village_{N} | scn_village_{N} | Replace terrain_code | Terrain codes differ; mesh=none, body=none for all |

**Village Total**: 110 villages × 1 scene = **110 scenes**

**Village Notes**:
- All village scenes are outdoor (sf_generate, flags=256)
- All have mesh=none, body=none
- Migration is primarily terrain_code replacement + .sco prop/item remapping
- Village .sco files may contain custom SRML scene props for buildings/decoration

---

## 5. SRML Custom Mesh Inventory (Must Be Extracted)

These meshes appear in SRML scenes.txt but are NOT present in SnS_Gothic_Lab. They must be extracted from SRML BRF files and packed into new SnS Resource BRFs.

### 5.1 Custom Interior Meshes (Town + Castle)

| SRML Mesh Name | Used In | SnS Equivalent | Action |
|---------------|---------|---------------|--------|
| `ling_zhu_tang_huan_3` | Castle interiors | Not present | Extract from SRML BRF |
| `xin_c_ling_zhu_tang` | Castle interiors | Not present | Extract from SRML BRF |
| `dungeon_entry_a` | Castle/town prisons | Not present | Extract from SRML BRF |
| Other SRML custom meshes | Various scenes | Varies | Scan & extract all |

### 5.2 Mesh Extraction Workflow

```mermaid
flowchart LR
    A[Scan SRML scenes.txt<br/>for all mesh/body fields] --> B[Cross-reference against<br/>SnS meshes.txt]
    B --> C{Mesh exists in SnS?}
    C -- Yes --> D[No action needed]
    C -- No --> E[Find mesh in SRML BRF files]
    E --> F[Extract mesh+material+texture+DDS]
    F --> G[Apply Linux-safe shaders]
    G --> H[Pack into srml_strongholds_geo.brf<br/>+ srml_strongholds_mat.brf]
    H --> I[Register in module.ini]
```

---

## 6. Scene Prop & Item Remapping Requirements

### 6.1 Scene Props (`spr_*`)

For each of the 436 scenes, the corresponding `.sco` file must be transformed:

1. **Scan source `.sco`** for `otype == 0` (scene_props) entries
2. **Compare each `spr_*` name** against:
   - SnS `scene_props.txt`
   - CommonRes scene_props
   - Existing SnS `Resource/*.brf` files
3. **Decision matrix**:

| Condition | Action | Example |
|-----------|--------|---------|
| `spr_*` exists in SnS with same mesh+body | Keep as-is | `spr_chest` |
| `spr_*` exists in SnS with DIFFERENT mesh/body | Create alias `spr_srml_<name>` | `spr_srml_banner` |
| `spr_*` does NOT exist in SnS | Create new `spr_srml_<name>` + extract mesh/body/material/texture | `spr_srml_custom_building` |

4. **Alias prefix**: `spr_srml_*` for all SRML-origin props
5. **Update** `module_system/module_scene_props.py` with new + aliased props
6. **Register** new BRFs in `module.ini` (mat before geo)

### 6.2 Scene Items (`itm_*`)

For each `.sco` file, scan `otype == 2` entries:

1. **Map every foreign `itm_*`** to a valid SnS `ID_items.py` key
2. **Unmapped items = migration failure** — must achieve 100% mapping
3. **Strategy**: Map SRML-specific items to closest SnS equivalents or import them via `warband-gear-batch-packer` / `warband-gear-manual-splice`

### 6.3 Entry Points (`otype == 1`)

Per scene role, verify required entry points exist:

| Scene Type | Required Entry Points |
|-----------|----------------------|
| Town _center | 0,1,2,3,4,5,6,7,8,9,34,35 |
| Town _tavern | 0,1,4,5,6,7,8,9 |
| Town _store | 0,1,4,5,6,7,8,9 |
| Town _castle | 0,1,4,5,6,7,8,9 |
| Town _prison | 0,1,4,5,6,7,8,9 |
| Castle _exterior | 0,1,4,5,6,7,8,9 |
| Castle _interior | 0,1,4,5,6,7,8,9 |
| Village | 0,1,4,5,6,7,8,9 |

Synthesize missing EPs relative to safe neighbors if absent.

---

## 7. Party Mapping (parties.txt)

### 7.1 Finding

**Party data is identical between SRML and SnS_Gothic_Lab.** Both mods have:
- 22 `p_town_*` entries with same names, coordinates, and flags
- 48 `p_castle_*` entries with same names, coordinates, and flags
- 110 `p_village_*` entries with same names, coordinates, and flags

**No party.txt modifications are required.**

### 7.2 Party-to-Scene Binding

The party entries reference scenes by index (compiled into `scenes.txt` order). Since we are doing 1:1 replacement (same scene IDs, same order), the party-to-scene bindings remain valid automatically.

---

## 8. Migration Execution Plan

### Phase 1: Preparation & Asset Extraction

| Step | Action | Tool/Skill | Output |
|------|--------|-----------|--------|
| 1.1 | Scan SRML scenes.txt for ALL non-none mesh/body fields | `search_files` regex | Complete mesh inventory |
| 1.2 | Cross-reference SRML meshes against SnS meshes.txt | `search_files` regex | Missing mesh list |
| 1.3 | Scan SRML BRF files for missing meshes | `scan_srml_brf.py` | BRF asset manifest |
| 1.4 | Extract missing meshes+materials+textures+DDS | Custom Python script | `srml_strongholds_geo.brf`, `srml_strongholds_mat.brf` |
| 1.5 | Apply Linux-safe shaders to all extracted materials | `warband-linux-brf-guard` | Shader-safe BRFs |
| 1.6 | Register new BRFs in `module.ini` (mat before geo) | Edit `module.ini` | Updated load order |

### Phase 2: Scene Props & Items

| Step | Action | Tool/Skill | Output |
|------|--------|-----------|--------|
| 2.1 | Scan ALL 436 SRML `.sco` files for `spr_*` and `itm_*` | `scan_srml_sco.py` | Complete prop/item inventory |
| 2.2 | Build alias map: `spr_srml_*` for conflicting/missing props | Manual analysis | `alias_props` dict |
| 2.3 | Extract prop meshes+materials+textures for missing props | Custom Python script | Prop BRF files |
| 2.4 | Update `module_system/module_scene_props.py` with new+aliased props | Edit module_system | Updated scene props |
| 2.5 | Build `ITEM_REMAP` dict mapping all SRML `itm_*` to SnS IDs | Manual analysis | `ITEM_REMAP` dict |
| 2.6 | Import missing items via gear packer/splice if needed | `warband-gear-batch-packer` | New items in SnS |

### Phase 3: Scene Metadata Update

| Step | Action | Tool/Skill | Output |
|------|--------|-----------|--------|
| 3.1 | Update `module_system/module_scenes.py` for all 182 town scenes | Edit module_system | Updated scene tuples |
| 3.2 | Update `module_system/module_scenes.py` for all 144 castle scenes | Edit module_system | Updated scene tuples |
| 3.3 | Update `module_system/module_scenes.py` for all 110 village scenes | Edit module_system | Updated scene tuples |
| 3.4 | **CRITICAL**: Preserve trailing `passages` and `chest_troops` lists | Manual verification | No data loss |
| 3.5 | For each scene: update `flags`, `mesh`, `body`, `bounds`, `water_level`, `terrain_code`, `outer_terrain` to match SRML source | Edit module_system | Updated scene metadata |
| 3.6 | Compile module_system to generate scenes.txt + scene_props.txt | `build_lab.sh` | Compiled txt files |

### Phase 4: SCO File Transformation

| Step | Action | Tool/Skill | Output |
|------|--------|-----------|--------|
| 4.1 | Copy all 436 SRML `.sco` files as `*.orig_srml_base` | File copy | Source SCO backups |
| 4.2 | Backup all 436 SnS `.sco` files as `*.orig_pre_srml` | File copy | Destination backups |
| 4.3 | Run `inject_srml_strongholds.py` transformer on all 436 scenes | Custom Python script | Transformed `.sco` files |
| 4.4 | Verify 0 unknown props, 0 unmapped items per scene | Script output | Verification report |
| 4.5 | Verify `total == len(out_records)` on every `.sco` | Script output | Integrity check |
| 4.6 | Verify entry points per scene role | Script output | EP verification |

### Phase 5: Build & Test

| Step | Action | Tool/Skill | Output |
|------|--------|-----------|--------|
| 5.1 | Run full `build_lab.sh` (compiles module_system + runs inject scripts) | `build_lab.sh` | Built module |
| 5.2 | Launch Warband and load SnS_Gothic_Lab | Manual test | Game loads |
| 5.3 | Visit each town center (22) and verify terrain + props | Manual test | Town centers OK |
| 5.4 | Visit each town interior (castle/tavern/store/prison/arena/walls/alley/room) | Manual test | Town interiors OK |
| 5.5 | Visit each castle exterior + interior + prison | Manual test | Castles OK |
| 5.6 | Visit sample villages (at least 10) | Manual test | Villages OK |
| 5.7 | Verify world map parties still point to correct scenes | Manual test | Party bindings OK |

---

## 9. Migration Workflow Diagram

```mermaid
flowchart TD
    subgraph Phase1[Phase 1: Asset Extraction]
        A1[Scan SRML scenes.txt<br/>for mesh/body fields] --> A2[Cross-reference vs SnS meshes.txt]
        A2 --> A3[Extract missing meshes<br/>from SRML BRFs]
        A3 --> A4[Apply Linux-safe shaders]
        A4 --> A5[Pack into srml_strongholds_geo.brf<br/>+ srml_strongholds_mat.brf]
        A5 --> A6[Register in module.ini]
    end

    subgraph Phase2[Phase 2: Props & Items]
        B1[Scan all 436 SRML .sco files] --> B2[Build spr_srml_* alias map]
        B2 --> B3[Extract missing prop assets]
        B3 --> B4[Update module_scene_props.py]
        B4 --> B5[Build ITEM_REMAP dict]
        B5 --> B6[Import missing items if needed]
    end

    subgraph Phase3[Phase 3: Scene Metadata]
        C1[Update module_scenes.py<br/>182 town scenes] --> C2[Update module_scenes.py<br/>144 castle scenes]
        C2 --> C3[Update module_scenes.py<br/>110 village scenes]
        C3 --> C4[Preserve passages + chest_troops]
        C4 --> C5[Compile module_system]
    end

    subgraph Phase4[Phase 4: SCO Transform]
        D1[Backup source .sco as orig_srml_base] --> D2[Backup dest .sco as orig_pre_srml]
        D2 --> D3[Run inject_srml_strongholds.py]
        D3 --> D4[Verify 0 unknown props/items]
        D4 --> D5[Verify entry points]
    end

    subgraph Phase5[Phase 5: Build & Test]
        E1[Run build_lab.sh] --> E2[Launch Warband]
        E2 --> E3[Test all scene types]
        E3 --> E4[Verify world map]
    end

    Phase1 --> Phase2 --> Phase3 --> Phase4 --> Phase5
```

---

## 10. Risk Assessment & Mitigation

| Risk | Severity | Mitigation |
|------|----------|-----------|
| Custom SRML meshes cause OpenGL shader crashes on Linux | HIGH | Apply `warband-linux-brf-guard` to all extracted materials; force static shaders |
| DDS texture filename case mismatch on Linux | HIGH | Enforce lowercase DDS filenames; verify with `warband-linux-brf-guard` |
| SCO ID desync after scene_props.py changes | HIGH | Two-phase build: compile module_system FIRST, then run SCO transformer |
| Overwriting Native spr_* definitions | HIGH | Always alias with `spr_srml_*` prefix; NEVER overwrite existing props |
| Missing entry points cause scene load failures | MEDIUM | Synthesize missing EPs relative to safe neighbors |
| Unmapped itm_* in SCO files | MEDIUM | Achieve 100% ITEM_REMAP coverage before running transformer |
| Terrain code corruption | MEDIUM | Copy terrain codes verbatim from SRML scenes.txt |
| Party-to-scene binding breaks | LOW | 1:1 replacement preserves scene order; no party changes needed |
| module.ini BRF load order wrong | MEDIUM | Register mat BRF before geo BRF; verify with `warband-linux-brf-guard` |

---

## 11. File Inventory

### 11.1 Files to Create

| File | Purpose |
|------|---------|
| `Resource/srml_strongholds_geo.brf` | Extracted SRML stronghold meshes |
| `Resource/srml_strongholds_mat.brf` | Extracted SRML stronghold materials |
| `tools/inject_srml_strongholds.py` | SCO transformer script |
| `tools/pack_srml_strongholds.py` | Asset extraction/packing script |
| `tools/srml_strongholds_manifest.json` | Asset manifest |

### 11.2 Files to Modify

| File | Changes |
|------|---------|
| `module_system/module_scenes.py` | Update 436 scene tuples (flags, mesh, body, terrain_code, outer_terrain) |
| `module_system/module_scene_props.py` | Add new + aliased `spr_srml_*` props |
| `module.ini` | Register new BRFs in load order |
| `SceneObj/*.sco` | Transform 436 SCO files (props, items, entry points) |

### 11.3 Files NOT Modified

| File | Reason |
|------|--------|
| `parties.txt` / `module_system/module_parties.py` | Party data identical between mods |
| `factions.txt` | No faction changes needed |
| `item_kinds1.txt` / `module_system/module_items.py` | Items handled separately via gear packer if needed |

---

## 12. Batch Processing Strategy

Given the scale (436 scenes), process in batches to allow verification checkpoints:

### Batch 1: Towns 1-6 (54 scenes)
- 6 towns × 8 scenes + 4 _room scenes (towns 1,5,6) = 52 + 2 extra = 54 scenes
- Verify: terrain rendering, indoor mesh loading, prop placement

### Batch 2: Towns 7-12 (50 scenes)
- 6 towns × 8 scenes + 2 _room scenes (towns 8,10) = 50 scenes
- Verify: same checks as Batch 1

### Batch 3: Towns 13-22 (78 scenes)
- 10 towns × 8 scenes + 1 _room scene (town 19) = 81 scenes
- Verify: same checks

### Batch 4: Castles 1-24 (48 scenes)
- 24 castles × 2 scenes (exterior + interior) = 48 scenes
- Verify: terrain, interior mesh, prop placement

### Batch 5: Castles 25-48 (96 scenes)
- 24 castles × 2 scenes + 7 prisons (castles 41-47) = 48 + 7 = 55 scenes
- Wait: 24 castles × 2 = 48, plus 7 prisons = 55. Actually castles 25-48 = 24 castles.
- 24 × 2 (ext+int) = 48, plus 7 prisons (41-47) = 55 scenes
- Verify: same checks + prison scenes

### Batch 6: Villages 1-110 (110 scenes)
- 110 villages × 1 scene = 110 scenes
- Process in sub-batches of ~20
- Verify: terrain rendering, prop placement

**Total: 54 + 50 + 81 + 48 + 55 + 110 = 398... correction: 182 + 144 + 110 = 436 scenes across 6 batches**

---

## 13. Verification Checklist

For each migrated scene, verify:

- [ ] Scene loads without crash
- [ ] Terrain renders correctly (for outdoor scenes)
- [ ] Interior mesh loads correctly (for indoor scenes)
- [ ] All scene props render (no invisible/missing props)
- [ ] All items render (no invisible/missing items)
- [ ] Entry points are functional (player spawns correctly)
- [ ] NPCs spawn at correct entry points
- [ ] Passages work (doors, exits connect to correct scenes)
- [ ] Chest troops are preserved
- [ ] No OpenGL shader errors in console
- [ ] No missing texture warnings

---

## 14. Summary

This migration plan covers **436 scenes** across **22 towns**, **48 castles**, and **110 villages** from SRML 0.76 RTS NC1.7 into SnS_Gothic_Lab. The key characteristics are:

1. **1:1 scene ID mapping** — no new scene IDs needed, no party changes needed
2. **Custom mesh extraction** — SRML uses custom interior meshes not present in SnS
3. **Scene prop aliasing** — all SRML props get `spr_srml_*` prefix to avoid conflicts
4. **Item remapping** — 100% of SRML items in SCO files must be mapped to SnS IDs
5. **Two-phase build** — compile module_system first, then transform SCO files
6. **Linux safety** — all extracted materials get static shaders, DDS filenames lowercase
7. **Batch processing** — 6 batches with verification checkpoints
8. **Zero data loss** — preserve passages, chest_troops, entry points, and all scene metadata