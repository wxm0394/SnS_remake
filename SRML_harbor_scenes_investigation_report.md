# SRML 0.76 RTS NC1.7 Mod — Harbor Scenes Investigation Report

## Overview

This report scans the SRML 0.76 RTS NC1.7 module to identify all harbor/port-related urban scenes. By searching `scenes.txt` and `SceneObj/*.sco`, it catalogs scenes tied to `gang_kou` (large harbor) and `xiao_gang_kou` (small harbor) themes and their scene prop composition.

---

## 1. Explicitly Tagged Harbor Scenes (`scenes.txt`)

| Scene Index | Scene Name | Prop Reference | Notes |
|---------|---------|-------------|------|
| - | `scn_gang_kou_1` | - | Large harbor scene 1 |
| - | `scn_gang_kou_2` | - | Large harbor scene 2 |
| - | `scn_gang_kou_3` | - | Large harbor scene 3 |
| - | `scn_gang_kou_4` | - | Large harbor scene 4 |
| - | `scn_gang_kou_5` | - | Large harbor scene 5 |
| - | `scn_gang_kou_6` | - | Large harbor scene 6 (Arabian theme) |
| - | `scn_xiao_gang_kou_1` | - | Small harbor scene 1 |
| - | `scn_xiao_gang_kou_2` | - | Small harbor scene 2 |
| - | `scn_xiao_gang_kou_3` | - | Small harbor scene 3 |
| - | `scn_xiao_gang_kou_4` | - | Small harbor scene 4 |
| - | `scn_xiao_gang_kou_5` | - | Small harbor scene 5 |
| - | `scn_xiao_gang_kou_6` | - | Small harbor scene 6 |
| - | `scn_xiao_gang_kou_7` | - | Small harbor scene 7 |
| - | `scn_xiao_gang_kou_8` | - | Small harbor scene 8 |
| - | `scn_xiao_gang_kou_9` | - | Small harbor scene 9 |
| - | `scn_xiao_gang_kou_10` | - | Small harbor scene 10 |
| - | `scn_xiao_gang_kou_11` | - | Small harbor scene 11 |

**Total**: 6 large harbor scenes + 11 small harbor scenes = **17 explicit harbor scenes**

---

## 2. Scene Prop Classification & Meaning

| Prop Name | Meaning | Typical Scenes |
|-------------|----------|-------------|
| `spr_harbour_a` | Harbor / Dock A | `gang_kou` & `xiao_gang_kou` series |
| `spr_hai_zhan_shuei_1` | Naval battle water 1 | `xiao_gang_kou` 5–8 |
| `spr_arabian_lighthouse_a` | Arabian lighthouse | `gang_kou_6` |
| `spr_harbour_town` | Harbor town | `gang_kou` series |
| `spr_sea_` | Sea/maritime props | Multiple harbor scenes |

---

## 3. `gang_kou` (Large Harbor) Scene Details

| Scene Index | Scene Name | Notable Props | Notes |
|---------|---------|------------|------|
| - | `scn_gang_kou_1` | `spr_harbour_a`, `spr_harbour_town` | Standard harbor layout |
| - | `scn_gang_kou_2` | `spr_harbour_a`, `spr_harbour_town` | Standard harbor layout |
| - | `scn_gang_kou_3` | `spr_harbour_a` (13 instances) | Highest prop count |
| - | `scn_gang_kou_4` | `spr_harbour_a` | Standard harbor layout |
| - | `scn_gang_kou_5` | `spr_harbour_a` | Standard harbor layout |
| - | `scn_gang_kou_6` | `spr_arabian_lighthouse_a`, `spr_harbour_a` | **Arabian theme** — Arabian lighthouse |

**Key Finding**: `scn_gang_kou_6` is the sole Arabian-themed harbor featuring `spr_arabian_lighthouse_a`; the other 5 follow a standard harbor layout.

---

## 4. `xiao_gang_kou` (Small Harbor) Scene Details

| Scene Index | Scene Name | Notable Props | Count |
|---------|---------|------------|---------|
| - | `scn_xiao_gang_kou_1` | `spr_harbour_a` | 19 |
| - | `scn_xiao_gang_kou_2` | `spr_harbour_a` | - |
| - | `scn_xiao_gang_kou_3` | `spr_harbour_a` | 6 |
| - | `scn_xiao_gang_kou_4` | `spr_harbour_a` | - |
| - | `scn_xiao_gang_kou_5` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_6` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_7` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_8` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_9` | `spr_harbour_a` | 1 |
| - | `scn_xiao_gang_kou_10` | `spr_harbour_a` | - |
| - | `scn_xiao_gang_kou_11` | `spr_harbour_a` | - |

**Key Findings**:
- `scn_xiao_gang_kou_5` through `scn_xiao_gang_kou_8` (4 scenes) specifically include `spr_hai_zhan_shuei_1` (naval battle water), marking them as naval-combat small harbors.
- `spr_harbour_a` is the most common harbor prop across nearly all small harbors.

---

## 5. Prop Statistics Summary

| Prop Prefix | Meaning | Scenes Covered | Notes |
|-------------|----------|-----------|------|
| `spr_harbour_a` | Harbor dock area | 17+ scenes | Most common harbor prop |
| `spr_hai_zhan_shuei_1` | Naval battle water | 4 scenes (`xiao_gang_kou` 5–8) | Dedicated naval combat |
| `spr_arabian_lighthouse_a` | Arabian lighthouse | 1 scene (`gang_kou_6`) | Arabian theme marker |

- **Harbor scenes identified**: 17 (6 `gang_kou` + 11 `xiao_gang_kou`)
- **Core prop types**: 3 (`harbour_a`, `hai_zhan_shuei_1`, `arabian_lighthouse_a`)

---

## 6. Search Methodology

1. **`scenes.txt`**: `grep -i "gang_kou\|xiao_gang_kou"`
2. **SCO files**: `strings` text extraction followed by `grep -i "harbour\|harbor\|hai_zhang\|lighthouse"`
3. **Frequency analysis**: `sort | uniq -c`

---

## 7. Conclusion

SRML 0.76 RTS NC1.7 includes **17 explicit harbor scenes**:
- **6 large harbors** (`scn_gang_kou_1`–`6`), with `scn_gang_kou_6` featuring a distinct Arabian lighthouse theme.
- **11 small harbors** (`scn_xiao_gang_kou_1`–`11`), with `5`–`8` dedicated to naval-combat water layouts.

The harbor theme also cross-pollinates with other module themes (such as `jing_kong` aerial props), indicating an integrated geographic ecosystem.

---
*Generated: 2026-11-16*
*Scope: `/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SRML 0.76 RTS NC1.7/`*
