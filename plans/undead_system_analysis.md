# SnS_Gothic_Lab Undead System Analysis Report

## Executive Conclusion

**No functional undead system exists in the `SnS_Gothic_Lab` module.**

Unlike the original *Solid and Shade* mod, `SnS_Gothic_Lab` has no complete undead or necromancy framework. The module retains the `fac_undeads` faction shell and extensive undead-themed cosmetic equipment, but all undead troop definitions, undead skins, and necromancy scripts are either commented out or were never implemented.

---

## 1. Faction Structure

### 1.1 `fac_undeads` — Dormant Minor Faction

| Attribute | Value |
|------|-----|
| Faction ID | 29 |
| Internal Name | `undeads` |
| Display Name | `{!}Undeads` |
| Type | Minor faction (non-kingdom) |
| `max_player_rating` | -30 |
| Relations | `commoners` -0.7, `player_faction` -0.5, `slavers` +0.5 |

**Defined at**: [`module_factions.py`](module_system/module_factions.py:71)

### 1.2 The "Sixth Kingdom" Reality

`fac_kingdom_6` is the standard **Sarranid Sultanate**, not an undead kingdom. Neither "The_Unknown" nor any undead towns/castles exist in the module.

### 1.3 Faction Relationship Graph

```mermaid
graph LR
    A[fac_undeads ID=29] -->|Hostile -0.7| B[fac_commoners]
    A -->|Hostile -0.5| C[fac_player_faction]
    A -->|Allied +0.5| D[fac_slavers]
    A -->|Sole Reference| E[party_template: enemy]
    E -->|Empty Troop List| F[No Active Spawns]
```

---

## 2. Troop Definitions — All Commented Out

### 2.1 Commented-Out Undead Troops

**Location**: [`module_troops.py`](module_system/module_troops.py:612), lines 612–626

All 5 troops below are commented out with `#` and are not compiled into `troops.txt`:

| Troop ID | Level | Flags | Faction | Gear | Status |
|--------|------|------|------|------|------|
| `undead_walker` | 3 | `tf_undead`, `tf_allways_fall_dead` | `fac_undeads` | None | Commented out |
| `undead_horseman` | 19 | `tf_undead`, `tf_allways_fall_dead`, `tf_guarantee_boots/armor/helmet/horse` | `fac_undeads` | None | Commented out |
| `undead_nomad` | 21 | `tf_undead`, `tf_allways_fall_dead`, `tf_guarantee_boots/armor/horse` | `fac_black_khergits` | None | Commented out |
| `undead` | 3 | `tf_undead`, `tf_allways_fall_dead` | `fac_undeads` | None | Commented out |
| `hell_knight` | 23 | `tf_undead`, `tf_allways_fall_dead`, `tf_mounted`, `tf_guarantee_boots/armor/helmet` | `fac_undeads` | None | Commented out |

### 2.2 Undead Face Codes

**Location**: [`module_troops.py`](module_system/module_troops.py:233), lines 233–234

```python
undead_face1 = 0x00000000002000000000000000000000
undead_face2 = 0x000000000020010000001fffffffffff
```

Defined but only referenced by commented-out troops; inactive at runtime.

### 2.3 `tf_undead` Flag

**Location**: [`header_troops.py`](module_system/header_troops.py:12), line 12

```python
tf_undead = 2
```

Defined but unused by any active troop.

---

## 3. Undead Skin — Commented Out

**Location**: [`module_skins.py`](module_system/module_skins.py:187), lines 187–198

The entire undead skin block is commented out with `##`:

```python
##  (
##    "undead", 0,
##    "undead_body", "undead_calf_l", "undead_handL",
##    "undead_head", undead_face_keys,
##    [],
##    [],
##    [("undeadface_a",0xffffffff,[]),
##     ("undeadface_b",0xffcaffc0,[]),
##     ], #undead_face_textures
##    [], #voice sounds
```

Line 97 sets `undead_face_keys = []` (empty list), showing skin data was never populated.

**Compiled output**: `skins.txt` contains no `undead` skin entry.

---

## 4. Party Templates — Empty Shell

**Location**: [`module_party_templates.py`](module_system/module_party_templates.py:30), line 30

```python
("enemy","Enemy",icon_gray_knight,0,fac_undeads,merchant_personality,[]),
```

This is the only party template referencing `fac_undeads`, and its troop list `[]` is empty—no enemies ever spawn.

**Comparison to Native**: The module retains only the 63 standard Native party templates, with no undead hierarchy (unlike *Solid and Shade*'s Acolytes → Necromancers → Fleshburners progression).

---

## 5. Game Logic — Zero References

Regex search across 6 core logic files (keywords: `undead`, `necro`, `zombie`, `skeleton`, `vampire`, `ghoul`, `hell_knight`, `raise_dead`, `summon_dead`, `corpse`, `reanimat`, `fac_undeads`, `tf_undead`):

| File | Matches |
|------|----------|
| [`module_scripts.py`](module_system/module_scripts.py) | **0 matches** |
| [`module_game_menus.py`](module_system/module_game_menus.py) | **0 matches** |
| [`module_dialogs.py`](module_system/module_dialogs.py) | **0 matches** |
| [`module_triggers.py`](module_system/module_triggers.py) | **0 matches** |
| `scripts.txt` (compiled) | **0 matches** |
| `menus.txt` (compiled) | **0 matches** |
| `simple_triggers.txt` (compiled) | **0 matches** |

**Conclusion**: Zero necromancy scripts, summoning menus, undead dialogs, or undead triggers exist in the module.

---

## 6. Constants — Unused

**Location**: [`module_constants.py`](module_system/module_constants.py:1727), line 1727

```python
num_max_undead_messengers = 20
```

Defined but never referenced by any script.

---

## 7. Undead-Themed Equipment — Extensive, Used as General Cosmetics

The module imports numerous undead/vampire-themed equipment sets from external packs, distributed across **all regular human factions** as general gear rather than faction-exclusive undead equipment.

### 7.1 Asset Sources Summary

| Asset Pack | Prefix | Item Count | Primary Types |
|--------|------|----------|----------|
| Gothic Hunter/Vampire | `gothic_hv_vampire_*` | ~175 | Full vampire sets (armor, helms, gauntlets, greaves, swords, daggers, axes, halberds, maces, staves, shields, horses, witch-hunter gear) |
| White Linghand Nonhuman | `whn_*` | ~30 | Skeleton armor, undead crowns/helms, undead knight/mamluke/pirate/skirmisher armor, vampire gear |
| WSC Town Items | `wsc_*` | ~20 | Skeleton archers/horses, zombie parts, ghoul heads, vampire gear, flesh hounds, undead imperial warhorses |
| Dazaibian Horror | `dz_*` | ~7 | Zombie heads ×4, zombie outfits, partially infected heads |
| Innsmouth Gear | `inns_pc_necro_*` | 2 | Necro chainsaws ×2 |
| BW Steampunk | `bw_sp_necro_*`, `bw_scn_ghoul_*` | 3 | Necro robes ×2, ghoul body |

### 7.2 Equipment Distribution Pattern

Vampire items (especially `gothic_hv_vampire_*`) are widely assigned to **all kingdoms**:

- **Swadia (Kingdom 1)**: Lords and knights wear `gothic_hv_vampire_shoes`, `gothic_hv_vampire_gauntlets`, `gothic_hv_vampire_suit`, etc.
- **Vaegirs (Kingdom 2)**: Infantry use `gothic_hv_vampire_armour`, `gothic_hv_vampire_bardiche`, `gothic_hv_vampire_gauntlets`; ladies wear `gothic_hv_vampire_evening_armour*` and `gothic_hv_vampire_armour*`.
- **Khergits (Kingdom 3)**: Bailiffs use `gothic_hv_vampire_gauntlets5` and `gothic_hv_hunter_boots`.
- **Nords (Kingdom 4)**: Prison guards wield `gothic_hv_vampire_bardiche_dg`.
- **NPCs / Civilians**: Tavern keepers, merchants, and guild masters commonly wear `gothic_hv_vampire_shoes`.

**Key Finding**: These assets serve as **Gothic/Victorian visual replacements**, not combat gear for an undead faction.

### 7.3 Mission Template References

**Location**: [`module_mission_templates.py`](module_system/module_mission_templates.py:762)

The sole combat-logic reference is a vampire bardiche weapon-swap:
- Lines 762–765: detect and unequip `itm_gothic_hv_vampire_bardiche`
- Lines 1008–1010: equip and wield `itm_gothic_hv_vampire_bardiche_dg`

This is Depth Guard dual-weapon switching logic unrelated to an undead system.

---

## 8. Scene Props

**Location**: [`module_scene_props.py`](module_system/module_scene_props.py:623) and [`wsc_town_props.py`](module_system/wsc_town_props.py:95)

| Prop ID | Purpose |
|--------|------|
| `spr_skeleton_head` (134) | Skull decoration |
| `spr_skeleton_bone` (135) | Bone decoration |
| `spr_skeleton_a` (136) | Skeleton decoration |
| `spr_skeleton_cow` (418) | Cow skeleton decoration |
| `spr_dragon_skeleton` (1832) | Dragon skeleton decoration |
| `spr_beam_emitter_vampire` (1781) | Vampire beam emitter (particle effect) |
| `spr_beam_emitter_dark_wisp` (1780) | Dark wisp beam emitter (particle effect) |
| `spr_stench` (1782) | Stench particle effect |

All are purely decorative scene props with no gameplay mechanics.

---

## 9. Comparison with Original *Solid and Shade*

| System Component | Solid and Shade | SnS_Gothic_Lab |
|----------|-----------------|----------------|
| Undead Faction | Full undead kingdom | `fac_undeads` empty shell, no towns/castles |
| Undead Troops | Full upgrade tree (Acolyte → Necromancer → Fleshburner, etc.) | All 5 troops commented out |
| Undead Skin | Active | Commented out |
| Necromancy Scripts | Complete raising/summoning mechanics | Zero scripts |
| Undead Menus / Dialogs | Dedicated necromancy menus & dialogs | Zero menus/dialogs |
| Undead Party Templates | Multi-tier undead patrols & invasions | Single empty `enemy` template |
| Special Map Locations | `bloodfountain`, `spiritcircle`, `greenmeteorite`, etc. | None |
| Undead Equipment | Exclusive to undead faction | Distributed across regular factions as general cosmetics |
