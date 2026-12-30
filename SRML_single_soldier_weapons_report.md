# SRML 0.76 RTS NC1.7 Mod — Individual Soldier Weapons Scan Report

## Scan Overview

- **Tool**: `tools/scan_srml_brf.py` using `parse_brf` with `wanted=None` to materialize all meshes
- **Directory**: `/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SRML 0.76 RTS NC1.7/Resource`
- **Filter Scope**: Man-portable, handheld, or back-mounted infantry weapons only (excluding fixed siege engines, static structures, and large vehicles)
- **Scan Date**: 2026-11-16

## Individual Hand Cannons & Firearms

| # | Weapon Name | Mesh Identifier | Notes |
|------|---------|----------|------|
| 1 | **Crossbow-Cannon 1 (`nu_pao_1`)** | `nu_pao_1` / `nu_pao_1.1` to `.7` | Handheld repeating cannon/matchlock, 7 variants |
| 2 | **Improvised Crossbow-Cannon Shell** | `zi_jia_nu_pao_1` / 15 variants (`.1`–`.15`) | Custom shells compatible with `nu_pao` |
| 3 | **Single-Shot Fire Cannon** | `dan_yan_huo_chong` | Single-shot incendiary hand cannon |
| 4 | **Trigger Cannon** | `chu_mo_chong_pao` | Trigger-fired cannon; infantry or support weapon |
| 5 | **Iron Dragon Hand Cannon** | `tie_long_chong` | "Iron Dragon" personal firearm |
| 6 | **Bronze Dragon / Bronze SMG** | `zhong_tie_chong` / `chong_ji_bo_1` / `chong_ji_bo_2` | Early matchlock or submachine-gun style firearm |
| 7 | **Cannon Frame / Skeleton** | `pao_bang_gu` | Structural barrel/frame part |

## Individual Rockets & Incendiary Gear

| # | Weapon Name | Mesh Identifier | Notes |
|------|---------|----------|------|
| 8 | **Incendiary Rocket Belt** | `ran_you_jian_dai` | Back-mounted incendiary rocket harness |
| 9 | **Incendiary Rocket** | `ran_you_huo_biao` | Man-portable fire rocket |
| 10 | **Micro Cannon Shell** | `wei_xing_huo_pao_dan` | Compact portable shell |
| 11 | **Micro Arrow-Rain Device** | `wei_xing_jian_yu` | Compact volley crossbow/rocket device |
| 12 | **Micro Crossbow Bolt** | `wei_xing_nu_jian` / variants | Compact infantry bolt |
| 13 | **Micro Cannon Shell (In-Flight)** | `wei_xing_huo_pao_dan_fei` | In-flight micro shell projectile |

## Individual Flamethrowers & Spray Devices

| # | Weapon Name | Mesh Identifier | Notes |
|------|---------|----------|------|
| 14 | **Handheld Flamethrower (L/R)** | `jing_kong_pen_huo_shou_L` / `jing_kong_pen_huo_shou_R` | Left/right-hand flamethrower nozzles |
| 15 | **Flamethrower Auxiliary Pack** | `jing_kong_peng_huo_fu` / variants | Likely backpack fuel/auxiliary unit |
| 16 | **Flamethrower Auxiliary (Variants)** | `jing_kong_peng_huo_fu.1`, `jing_kong_peng_huo_fu.2` | Additional pack variants |

## Crossbow Bolts & Aerial/Cannon Systems

| # | Weapon Name | Mesh Identifier | Notes |
|------|---------|----------|------|
| 17 | **Hot-Air Balloon Arrow** | `jing_kong_re_qi_qiu_jian` | Specialized bolt or aerial shell |
| 18 | **Aerial Balloon Unit** | `jing_kong_re_qi_qiu_zhan` | Aerial combat gear |
| 19 | **Standard Balloon Projectile** | `re_qi_qiu_bing` | Ammo or thrown device |
| 20 | **Balloon / Shell Series** | `re_qi_qiu` / `re_qi_qiu_jian` / `re_qi_qiu_zhan` | Bolt or shell series |
| 21 | **Improvised Crossbow-Cannon Shells** | `zi_jia_nu_pao_1` series | 15 variants |
| 22 | **Crossbow-Cannon 1** | `nu_pao_1` series | Main body, 7 variants |
| 23 | **Ship Cannon (Adapted)** | `chuan_pao` | Ship gun potentially adapted for infantry use |
| 24 | **Flamethrower Body** | `jing_kong_pen_huo_qi` / variants | Main flamethrower assembly |

## Crossbows & Shenji Gear

| # | Weapon Name | Mesh Identifier | Notes |
|------|---------|----------|------|
| 25 | **Shenji Equipment Series** | `shen_ji_zhuang_bei_1` to `8` | Mechanical/crossbow gear & armor pieces |
| 26 | **Shenji Equipment Assemblies** | `shen_ji_zhuang_bei_1_zhuang` to `8_zhuang` | Assembled crossbow/gear variants |
| 27 | **Smoke Horse / Dispenser** | `jing_kong_yan_ma` | Possible smoke or signal dispenser |
| 28 | **Heavy Iron/Bronze Cannon Gear** | `zhong_tie_chong` | Musketeer armor/weapon part |
| 29 | **Iron Dragon Gear** | `tie_long_chong` | Musketeer/crossbowman component |
| 30 | **Single-Operator Crossbow-Cannon** | `jing_kong_dan_ren_nu_pao` | Dedicated single-soldier launcher |
| 31 | **Crossbow-Cannon Bolt** | `jing_kong_nu_pao_jian` | Heavy bolt or shell |

## Submachine Guns & Melee Components

| # | Weapon Name | Mesh Identifier | Notes |
|------|---------|----------|------|
| 32 | **Bronze Submachine Gun** | `chong_ji_bo_1` / `chong_ji_bo_2` | Early SMG / repeating firearm |
| 33 | **SMG Frame** | `pao_bang_gu` | Structural weapon frame |

## Key Characteristics

### 1. Naming Conventions
- **`nu_pao_`**: Crossbow-cannon / matchlock series
- **`dan_yan_`**: Single-shot incendiary firearms
- **`wei_xing_`**: Compact man-portable micro weapons
- **`ran_you_`**: Incendiary / back-mounted rocket gear
- **`jing_kong_pen_huo_shou_`**: Handheld flamethrowers
- **`chong_ji_bo_`**: Submachine-gun class weapons

### 2. Variant Richness
- `nu_pao_1` has 7 variants (`.1`–`.7`)
- `zi_jia_nu_pao_1` has 15 variants (`.1`–`.15`)
- `jing_kong_pen_huo_shou_L/R` provides dedicated left/right-hand meshes
- `jing_kong_peng_huo_fu` includes multiple auxiliary pack variants

### 3. Category Distribution
- **Matchlocks / Hand Cannons**: 4 (`nu_pao_1`, `dan_yan_huo_chong`, `chu_mo_chong_pao`, `tie_long_chong`)
- **Flamethrowers**: 3 (`jing_kong_pen_huo_shou_L/R`, `jing_kong_peng_huo_fu`)
- **Rockets / Incendiary**: 4 (`ran_you_jian_dai`, `ran_you_huo_biao`, `wei_xing_huo_pao_dan`, `wei_xing_jian_yu`)
- **Crossbow / Aerial Launchers**: 6 (`re_qi_qiu` series, `jing_kong_nu_pao_jian`, `jing_kong_dan_ren_nu_pao`)
- **SMG / Frames**: 2 (`chong_ji_bo_1/2`, `pao_bang_gu`)

## Comparison with Vanilla Warband

SRML 0.76 RTS NC1.7 greatly expands infantry weaponry over vanilla Warband:
- **Firearms**: Expands beyond basic pistols/matchlocks into hand cannons, flamethrowers, and rocket systems.
- **Back-Mounted Gear**: Adds wearable rocket belts (`ran_you_jian_dai`).
- **Flame Weapons**: Introduces dedicated handheld flamethrowers absent from vanilla.
- **Micro Systems**: Adds the `wei_xing_` micro-ordnance and arrow-rain series.

---
*Generated: 2026-11-16*
*Source: SRML 0.76 RTS NC1.7 `Resource/`*
*Tool: `tools/scan_srml_brf.py`*
*Filter: Man-portable, handheld, or back-mounted infantry weapons (excluding static siege engines, buildings, and vehicles)*
