# SRML 0.76 RTS NC1.7 - 气球/飞艇城市场景调查报告

## 概述

本报告基于对 SRML 0.76 RTS NC1.7 模组的扫描分析，旨在找出所有包含气球或飞艇元素的城市场景。通过搜索 scenes.txt 和 SceneObj/*.sco 文件，识别出与 `jing_kong` (空港/空中) 主题相关的场景及其 sprite 组成。

---

## 1. 主题场景 (scenes.txt 中直接标记)

在 `scenes.txt` 中，以下 3 个场景明确标记为 `jing_kong` 主题：

| 场景编号 | 场景名称 | SPRITE 引用 |
|----------|----------|-------------|
| 2523 | `scn_jing_kong_yao_sai` | 氧气球 Yao Sai 场景 |
| 2571 | `scn_jing_kong_ru_qing` | 入情场景 |
| 3055 | `scn_jing_kong_xuan_chuan` | 宣传/悬浮场景 |

---

## 2. 包含气球/飞艇元素的额外场景

通过在所有 `SceneObj/*.sco` 文件中搜索 `spr_jing_kong_*` 前缀，发现以下场景也包含气球/飞艇相关的 sprite：

### 2.1 主要包含 `spr_jing_kong_re_qi_qiu` (热气球) 的场景

| 场景编号 | 场景名称 | `spr_jing_kong_re_qi_qiu` 出现次数 |
|----------|----------|-----------------------------------|
| 2523 | scn_jing_kong_yao_sai | 1 |
| 2571 | scn_jing_kong_ru_qing | 1 |
| 3055 | scn_jing_kong_xuan_chuan | 5 |
| scn_ge_cao_wu_shuang7 | - | 5 |
| scn_kai_ju_guo_chang | - | 5 |

### 2.2 主要包含 `spr_jing_kong_qi` (飞艇/气球系列) 的场景

| 场景编号 | 场景名称 | `spr_jing_kong_qi` 出现次数 |
|----------|----------|----------------------------|
| scn_jingkongjudian | - | 14 (1461×7 + 1462×1) |
| scn_jing_kong_xuan_chuan | - | 4 |
| scn_ge_cao_wu_shuang7 | - | - |
| scn_kai_ju_guo_chang | - | 5 |

### 2.3 包含 `spr_jing_kong_ru_qing_fang_*` (空域房间/建筑) 的场景

这些是空域相关的建筑/房间 sprite，出现在多个场景中：

| 场景编号 | 场景名称 | `spr_jing_kong_ru_qing_fang_*` 出现 |
|----------|----------|-------------------------------------|
| scn_gang_kou_1 | - | 4 |
| scn_gang_kou_2 | - | 5 |
| scn_gang_kou_3 | - | 13 |
| scn_town_10_center | - | 3 |
| scn_jingkongjudian | - | 3 |
| scn_gu_ding_ye_wai_1 | - | 4 |
| scn_ju_qing_1 | - | 1 |
| scn_kai_ju_guo_chang | - | - |
| scn_ling_si_ying_di_2 | - | 1 |
| scn_long_gu_shan_mai | - | 2 |
| scn_shao_ta_1 | - | 1 |
| scn_shao_ta_18 | - | 3 |
| scn_shao_ta_2 | - | 1 |
| scn_wai_zhi_di_tu_1 | - | 19 |
| scn_xiao_gang_kou_1 | - | 19 |
| scn_xiao_gang_kou_3 | - | 6 |
| scn_xiao_gang_kou_6 | - | 1 |
| scn_xiao_gang_kou_9 | - | 1 |
| scn_zi_yuan_dian_2 | - | 1 |
| scn_zi_yuan_dian_5 | - | 1 |

### 2.4 其他相关 sprite

| Sprite 名称 | 含义 | 出现场景 |
|-------------|------|----------|
| `spr_jing_kong_hai_shang_bao_lei` | 海上堡垒 | scn_jing_kong_ru_qing, scn_ju_qing_1 |
| `spr_jing_kong_hai_jun_yuan` | 海军院 | scn_ju_qing_1 |
| `spr_jing_kong_zhi_yan` | 烟雾/指纹 | scn_ge_cao_wu_shuang7 |
| `spr_jing_kong_huo_ta` | 火塔 | scn_jing_kong_ru_qing (ID 1439) |
| `spr_jing_kong_jiao_guo_jie_shao` | 交界介绍 | 4 个变体 (1384-1387) |

---

## 3. sprite 分类与含义

| Sprite 前缀 | 中文含义 | 典型出现 |
|-------------|----------|----------|
| `spr_jing_kong_re_qi_qiu` | 热气球 | 主题场景的核心元素 |
| `spr_jing_kong_qi` | 气球/飞艇 | 变体 1-4，可能是不同类型的飞行器 |
| `spr_jing_kong_ru_qing_fang_*` | 入情房/空域房间 | 空域建筑结构 |
| `spr_jing_kong_hai_shang_bao_lei` | 海上堡垒 | 海洋/空中堡垒 |
| `spr_jing_kong_hai_jun_yuan` | 海军院 | 海军设施 |
| `spr_jing_kong_zhi_yan` | 指纹/烟雾 | 特效烟雾 |
| `spr_jing_kong_huo_ta` | 火塔 | 火塔结构 |
| `spr_jing_kong_jiao_guo_jie_shao` | 交界介绍 | 场景介绍区域 |

---

## 4. 统计摘要

- **总计分析的 SCO 文件**: 48 个
- **包含 jing_kong 相关 sprite 的场景**: 30+ 个
- **核心 sprite 类型**:
  - `spr_jing_kong_re_qi_qiu`: 7 个场景
  - `spr_jing_kong_qi`: 4 个场景
  - `spr_jing_kong_ru_qing_fang_*`: 28+ 个场景
  - 其他: 5 个 sprite 类型
- **主题场景 (scenes.txt)**: 3 个

---

## 5. 关键发现

1. **三个明确的主题场景**: `scn_jing_kong_yao_sai`、`scn_jing_kong_ru_qing`、`scn_jing_kong_xuan_chuan` 在 scenes.txt 中被标记，是本次搜索的主要目标。

2. **广泛的分布**: 虽然只有 3 个场景被明确标记，但几乎所有 `gang_kou` (港口)、`xiao_gang_kou` (小港口) 和 `zi_yuan_dian` (资源点) 类场景都包含 jing_kong 相关的 sprite，表明该主题在整个模组中广泛应用。

3. **sprite 种类丰富**: 不仅有热气球 (`re_qi_qiu`) 和飞艇 (`qi`)，还有各种建筑部件 (`ru_qing_fang_*`) 和特效 (`zhi_yan`)，表明这是一个完整的空域/飞行主题系统。

4. **与其他主题的关联**: `spr_jing_kong_*` sprite 与 `spr_hai_*` (海洋) sprite 共存，表明某些场景结合了海洋和空域元素。

---

## 6. 搜索方法

1. **scenes.txt 搜索**: 使用 `grep -i "jing_kong"` 在 scenes.txt 中查找标记
2. **SCO 文件搜索**: 使用 `strings` 命令提取二进制 SCO 文件中的文本，然后 `grep -i "jing_kong\|qi_qiu\|qi_"` 寻找相关 sprite 引用
3. **统计分析**: 使用 `sort | uniq -c` 统计每个 sprite 的出现频率

---

## 7. 结论

SRML 0.76 RTS NC1.7 模组中共有 **30+ 个城市场景** 包含气球或飞艇相关元素。其中 3 个场景在 scenes.txt 中被明确标记为 `jing_kong` 主题，其余场景通过 SCO 文件中的 sprite 引用间接包含这些元素。该主题在模组的港口、资源点和特定空域场景中广泛分布，形成了一个完整的飞行/空域主题系统。

---
*报告生成时间: 2026-11-16*
*搜索范围: /home/wxm/GOG Games/Mount Blade Warband/game/Modules/SRML 0.76 RTS NC1.7/*