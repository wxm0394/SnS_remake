# Paradigm Chronomancer — Electrical/Mechanical Devices, Asylum & Gas-Lamp Investigation Report

## Scan Overview

This report documents a deep scan of the *Paradigm Chronomancer* Mount & Blade: Warband mod across three themes:

1. Electrical and mechanical devices
2. Asylum / sanitarium elements
3. Gas-lamp detective elements

The scan combines BRF mesh-name extraction, SCO scene text extraction, and pattern searches across `item_kinds1.txt`, `scenes.txt`, `strings.txt`, `quick_strings.txt`, `scripts.txt`, and `particle_systems.txt`.

---

## 1. Electrical & Mechanical Devices

### 1.1 BRF Mesh-Name Analysis

Scanning `Resource/*.brf` via `strings` surfaced numerous electrical and experimental meshes:

#### `lightning_bolt` Series
- Present in `a_materials.brf`, `phantasy_armors.brf`, `teleported_joe.brf`, and related BRFs.
- Includes base `lightning_bolt` and variants.

#### `electric_guitar`
- Present in `a_materials.brf`, `phantasy_armors.brf`, `teleported_joe.brf`.
- Reflects high-voltage / anachronistic experimental aesthetics.

#### `necro_electro_*` (Corpse-Electricity / High-Voltage Experiments)
- `necro_electro_blade`, `necro_electro_helmet`, `necro_electro_armor`, etc.
- Present in `dedal_tavern_anims.brf`, `face_meshes_zombie.brf`, etc.

#### `Experimental_*` Series
- `Experimental_Incendiary_Rounds`
- `Experimental_Freeze_Rounds`
- `Short_Range_Particle_Thrower`
- `Experimental_Hover`

#### `psys_*` (Particle Systems)
- `psys_sw_lightning`
- `psys_sw_lightning_b`
- `psys_sw_lightning_victim`
- `psys_electrostaff`
- `psys_lamp_fire`

### 1.2 BRF File Summary

| BRF File | Key Electrical Meshes | Count |
|----------|-------------|------|
| `a_materials.brf` | `lightning_bolt`, `electric_guitar`, `necro_electro_*` | Multiple |
| `phantasy_armors.brf` | `lightning_bolt`, `electric_guitar` | Multiple |
| `teleported_joe.brf` | `lightning_bolt`, `electric_guitar` | Multiple |
| `dedal_tavern_anims.brf` | `disease_experimental`, `freeze_experimental`, `fire_experimental` | 3 |
| `face_meshes_zombie.brf` | `experimentalmerchant_outf`, `experimentallady_dress` | 2 |
| `umbar.brf` | `water_elemental` | 1 |

### 1.3 Key Findings

1. **Cohesive naming**: Organized from `lightning_bolt` through `Experimental_*`.
2. **Rich FX variants**: Spans base lightning, victim shock FX, and electrostaff particles.
3. **Cross-BRF reuse**: Spread across 6+ BRFs for diverse scenes and items.
4. **Magic-tech fusion**: Combines `lightning_bolt`/`ice_storm`/`fire_storm` spells with `electric_guitar` and `necro_electro_*` tech.

---

## 2. Asylum / Sanitarium Elements

### 2.1 SCO Scene Analysis

Scanning `SceneObj/*.sco` via `strings` identified lighting props tied to sanitarium/asylum environments:
- `spr_lamp_a` & `spr_lamp_b` (gas lamps A/B) across numerous castles and scenes.
- `spr_potlamp` (pot lamp).

### 2.2 Factions, Troops & Audio

- **`fac_culture_6` / `fac_kingdom_6`**: Sanitarium culture/kingdom (`Sanitarium_Conspiracy`).
- **`trp_unk_*` (Experimental / Mad Troops)**: `trp_unk_sergeant`, `trp_unk_knight`, `trp_unk_paladin`, `trp_unk_diplomata`, `trp_unk_beast`.
- **Civilians**: `trp_corrupted_sanitarium_citizen`, `trp_sanitarium_village_walker_1/2`.
- **Detective Origin**: `qstr_You_start_as_owner_of_bankrupt_Detective_Agency`.
- **Minor Faction**: `fac_crazy_pikt`.
- **Audio**: `sanitarium_battle*.ogg`, `sanitarium_travel.ogg`, `sanitarium_ambush.ogg`, `384193_insane_laughter.ogg`.
- **Town**: `p_town_19` `"Sanitarium"`.

### 2.3 Key Scene Associations

- `scn_bing_yuan_lei_sou_ju_ji_chu`
- `scn_dxkd_*`
- `scn_zi_yuan_dian_*`

### 2.4 Key Findings

1. **High frequency**: Gas-lamp props and asylum elements recur widely.
2. **Full faction stack**: Dedicated culture (`fac_culture_6`), troops (`trp_unk_*`), and town (`p_town_19`).
3. **Dedicated audio**: Custom sanitarium combat/travel tracks and insane-laughter SFX.
4. **Noir crossover**: Bankrupt Detective Agency background links noir mystery directly to the sanitarium setting.

---

## 3. Gas-Lamp Detective Elements

### 3.1 SCO Scene Props

- **`spr_lamp_a` / `spr_lamp_b`**: Found across `scn_castle_10_exterior.sco` through `scn_castle_42_exterior.sco` and `scn_zi_yuan_dian_*`.
- **Light sources**: `spr_light_10` (castles 10–12+), `spr_light_night` (night illumination across resource scenes), `spr_light_red` (`scn_zi_yuan_dian_8.sco`, `scn_zi_yuan_dian_24.sco`, red warning/mood lighting).

### 3.2 BRF Mesh Variants

- `lamp_a.23`, `lamp_a.24`, `lamp_b.23`, `lamp_b.24` in `a_materials.brf` (mesh variants / LODs).
- `spr_potlamp` in `dedal_tavern_anims.brf`.

### 3.3 Key Findings

1. **Clear lighting taxonomy**: Standard gas lamps (`lamp_a/b`) paired with `light_10`, `light_night`, and `light_red`.
2. **Castle & night focus**: Concentrated in castle exteriors/interiors and nocturnal scenes.
3. **Mesh variety**: Multiple `.23`/`.24` variants support visual diversity.

---

## 4. Search Methodology

### 4.1 BRF Files
```bash
for f in *.brf; do strings "$f" | grep -iE "lightning|electric|necro|experimental|lamp|spr_" && echo "--- $f ---"; done
```

### 4.2 SCO Files
```bash
for f in SceneObj/*.sco; do strings "$f" | grep -iE "lamp|spr_|sanitarium|unk_|conspiracy"; done
```

### 4.3 Text Files
- `item_kinds1.txt`: `Sanitarium|electric|necro|Experimental|lamp`
- `scenes.txt`: `Sanitarium|castle|lamp|light`
- `strings.txt` & `quick_strings.txt`: `qstr_ASYLUM`, `qstr_Detective_Agency`
- `particle_systems.txt`: `psys_sw_lightning`, `psys_electrostaff`, `psys_lamp_fire`
- `scripts.txt`: `cf_agent_resurrect`, `lightning_explosion`, `ice_storm_explosion`

---

## 5. Cross-Theme Analysis & Conclusion

1. **Electrical × Asylum**: `necro_electro_*`, `Experimental_*`, and `psys_sw_lightning_victim` anchor the mad-scientist / failed-experiment trope.
2. **Gas-Lamp × Detective/Mystery**: `spr_lamp_a/b` and `qstr_You_start_as_owner_of_bankrupt_Detective_Agency` pair classic Victorian gaslight atmosphere with noir investigation.
3. **Unified Triad**: Electrical sci-fi/magic (`lightning_bolt`, `Experimental_*`), dark sanitarium faction/audio (`Sanitarium_Conspiracy`, `trp_unk_*`), and nocturnal gas-lamp lighting (`lamp_a/b`, `light_night/red`) work together to build *Paradigm Chronomancer*'s signature tone.

---
*Generated: 2026*
*Scope: Paradigm Chronomancer (Mount & Blade: Warband)*
*Method: BRF mesh analysis, SCO `strings` extraction, and `.txt` pattern search*
