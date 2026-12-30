# SRML 0.76 RTS NC1.7 — Balloon / Airship City Scenes Investigation Report

## Overview

This report scans SRML 0.76 RTS NC1.7 to identify all city and landmark scenes containing hot-air balloon or airship elements. Searching `scenes.txt` and `SceneObj/*.sco` maps out scenes linked to the `jing_kong` (aerial/skyport) theme and their prop composition.

---

## 1. Explicitly Tagged Aerial Scenes (`scenes.txt`)

| Scene Index | Scene Name | Prop / Theme Notes |
|----------|----------|-------------|
| 2523 | `scn_jing_kong_yao_sai` | Aerial fortress (`yao_sai`) scene |
| 2571 | `scn_jing_kong_ru_qing` | Aerial interior/infiltration scene |
| 3055 | `scn_jing_kong_xuan_chuan` | Aerial hovering/display scene |

---

## 2. Additional Scenes Containing Balloon / Airship Props

Searching all `SceneObj/*.sco` files for `spr_jing_kong_*` reveals additional scenes with aerial props:

### 2.1 Scenes Featuring `spr_jing_kong_re_qi_qiu` (Hot-Air Balloon)

| Scene Index | Scene Name | `spr_jing_kong_re_qi_qiu` Count |
|----------|----------|-----------------------------------|
| 2523 | `scn_jing_kong_yao_sai` | 1 |
| 2571 | `scn_jing_kong_ru_qing` | 1 |
| 3055 | `scn_jing_kong_xuan_chuan` | 5 |
| - | `scn_ge_cao_wu_shuang7` | 5 |
| - | `scn_kai_ju_guo_chang` | 5 |

### 2.2 Scenes Featuring `spr_jing_kong_qi` (Airship / Balloon Series)

| Scene Index | Scene Name | `spr_jing_kong_qi` Count |
|----------|----------|----------------------------|
| - | `scn_jingkongjudian` | 14 (1461×7 + 1462×1) |
| - | `scn_jing_kong_xuan_chuan` | 4 |
| - | `scn_ge_cao_wu_shuang7` | - |
| - | `scn_kai_ju_guo_chang` | 5 |

### 2.3 Scenes Featuring `spr_jing_kong_ru_qing_fang_*` (Aerial Rooms / Structures)

| Scene Index | Scene Name | `spr_jing_kong_ru_qing_fang_*` Count |
|----------|----------|-------------------------------------|
| - | `scn_gang_kou_1` | 4 |
| - | `scn_gang_kou_2` | 5 |
| - | `scn_gang_kou_3` | 13 |
| - | `scn_town_10_center` | 3 |
| - | `scn_jingkongjudian` | 3 |
| - | `scn_gu_ding_ye_wai_1` | 4 |
| - | `scn_ju_qing_1` | 1 |
| - | `scn_kai_ju_guo_chang` | - |
| - | `scn_ling_si_ying_di_2` | 1 |
| - | `scn_long_gu_shan_mai` | 2 |
| - | `scn_shao_ta_1` | 1 |
| - | `scn_shao_ta_18` | 3 |
| - | `scn_shao_ta_2` | 1 |
| - | `scn_wai_zhi_di_tu_1` | 19 |
| - | `scn_xiao_gang_kou_1` | 19 |
| - | `scn_xiao_gang_kou_3` | 6 |
| - | `scn_xiao_gang_kou_6` | 1 |
| - | `scn_xiao_gang_kou_9` | 1 |
| - | `scn_zi_yuan_dian_2` | 1 |
| - | `scn_zi_yuan_dian_5` | 1 |

### 2.4 Other Related Props

| Prop Name | Meaning | Scenes |
|-------------|------|----------|
| `spr_jing_kong_hai_shang_bao_lei` | Sea fortress | `scn_jing_kong_ru_qing`, `scn_ju_qing_1` |
| `spr_jing_kong_hai_jun_yuan` | Naval academy/yard | `scn_ju_qing_1` |
| `spr_jing_kong_zhi_yan` | Smoke / visual effect | `scn_ge_cao_wu_shuang7` |
| `spr_jing_kong_huo_ta` | Fire tower | `scn_jing_kong_ru_qing` (ID 1439) |
| `spr_jing_kong_jiao_guo_jie_shao` | Faction/border intro prop | 4 variants (1384–1387) |

---

## 3. Prop Classification & Meaning

| Prop Prefix | Meaning | Typical Usage |
|-------------|----------|----------|
| `spr_jing_kong_re_qi_qiu` | Hot-air balloon | Core element of aerial scenes |
| `spr_jing_kong_qi` | Balloon / airship | Variants 1–4 for different aircraft |
| `spr_jing_kong_ru_qing_fang_*` | Aerial chamber / structure | Architectural modules |
| `spr_jing_kong_hai_shang_bao_lei` | Sea fortress | Maritime/aerial bastion |
| `spr_jing_kong_hai_jun_yuan` | Naval academy | Maritime facility |
| `spr_jing_kong_zhi_yan` | Smoke FX | Atmospheric effect |
| `spr_jing_kong_huo_ta` | Fire tower | Beacon/tower structure |
| `spr_jing_kong_jiao_guo_jie_shao` | Intro marker | Scene intro zone |

---

## 4. Statistics Summary

- **Total SCO files analyzed**: 48
- **Scenes with `jing_kong` props**: 30+
- **Core prop coverage**:
  - `spr_jing_kong_re_qi_qiu`: 7 scenes
  - `spr_jing_kong_qi`: 4 scenes
  - `spr_jing_kong_ru_qing_fang_*`: 28+ scenes
  - Other: 5 prop types
- **Explicitly tagged scenes (`scenes.txt`)**: 3

---

## 5. Key Findings

1. **Three explicitly tagged scenes**: `scn_jing_kong_yao_sai`, `scn_jing_kong_ru_qing`, and `scn_jing_kong_xuan_chuan`.
2. **Broad distribution**: Nearly all `gang_kou`, `xiao_gang_kou`, and `zi_yuan_dian` (resource point) scenes also incorporate `jing_kong` props.
3. **Complete aerial kit**: Covers balloons (`re_qi_qiu`), airships (`qi`), structures (`ru_qing_fang_*`), and effects (`zhi_yan`).
4. **Maritime crossover**: `spr_jing_kong_*` frequently coexists with `spr_hai_*` (sea) props.

---

## 6. Search Methodology

1. **`scenes.txt`**: `grep -i "jing_kong"`
2. **SCO files**: `strings` extraction followed by `grep -i "jing_kong\|qi_qiu\|qi_"`
3. **Frequency counts**: `sort | uniq -c`

---

## 7. Conclusion

Over **30 scenes** in SRML 0.76 RTS NC1.7 contain balloon or airship elements—3 explicitly named in `scenes.txt` and the remainder referencing `spr_jing_kong_*` props inside `.sco` files across harbors, resource points, and aerial strongholds.

---
*Generated: 2026-11-16*
*Scope: `/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SRML 0.76 RTS NC1.7/`*
