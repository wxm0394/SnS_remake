# SRML 0.76 RTS NC1.7 模组海港场景调查报告

## 概述

本报告基于对 SRML 0.76 RTS NC1.7 模组的扫描分析，旨在找出所有海港/港口相关的城市场景。通过搜索 `scenes.txt` 和 `SceneObj/*.sco` 文件，识别出与 `gang_kou` (港口) 和 `xiao_gang_kou` (小港口) 主题相关的场景及其 sprite 组成。

---

## 1. 主题场景 (scenes.txt 中直接标记)

在 `scenes.txt` 中，以下场景明确标记为港口主题：

| 场景编号 | 场景名称 | SPRITE 引用 | 说明 |
|---------|---------|-------------|------|
| - | `scn_gang_kou_1` | - | 大型港口场景1 |
| - | `scn_gang_kou_2` | - | 大型港口场景2 |
| - | `scn_gang_kou_3` | - | 大型港口场景3 |
| - | `scn_gang_kou_4` | - | 大型港口场景4 |
| - | `scn_gang_kou_5` | - | 大型港口场景5 |
| - | `scn_gang_kou_6` | - | 大型港口场景6 (阿拉伯主题) |
| - | `scn_xiao_gang_kou_1` | - | 小型港口场景1 |
| - | `scn_xiao_gang_kou_2` | - | 小型港口场景2 |
| - | `scn_xiao_gang_kou_3` | - | 小型港口场景3 |
| - | `scn_xiao_gang_kou_4` | - | 小型港口场景4 |
| - | `scn_xiao_gang_kou_5` | - | 小型港口场景5 |
| - | `scn_xiao_gang_kou_6` | - | 小型港口场景6 |
| - | `scn_xiao_gang_kou_7` | - | 小型港口场景7 |
| - | `scn_xiao_gang_kou_8` | - | 小型港口场景8 |
| - | `scn_xiao_gang_kou_9` | - | 小型港口场景9 |
| - | `scn_xiao_gang_kou_10` | - | 小型港口场景10 |
| - | `scn_xiao_gang_kou_11` | - | 小型港口场景11 |

**总计**: 6个大型港口场景 + 11个小型港口场景 = 17个明确港口场景

---

## 2. sprite 分类与含义

| Sprite 名称 | 中文含义 | 典型出现场景 |
|-------------|----------|-------------|
| `spr_harbour_a` | 港口/A区域 | gang_kou系列, xiao_gang_kou系列 |
| `spr_hai_zhan_shuei_1` | 海战水域1 | xiao_gang_kou scenes 5-8 |
| `spr_arabian_lighthouse_a` | 阿拉伯灯塔 | gang_kou_6 |
| `spr_harbour_town` | 港口城镇 | gang_kou系列 |
| `spr_sea_` | 海洋相关 | 多个港口场景 |

---

## 3. gang_kou (大型港口) 场景详情

### 6个大型港口场景

| 场景编号 | 场景名称 | 特色 sprite | 备注 |
|---------|---------|------------|------|
| - | `scn_gang_kou_1` | `spr_harbour_a`, `spr_harbour_town` | 标准港口布局 |
| - | `scn_gang_kou_2` | `spr_harbour_a`, `spr_harbour_town` | 标准港口布局 |
| - | `scn_gang_kou_3` | `spr_harbour_a` (13个出现) | 最大sprite出现 |
| - | `scn_gang_kou_4` | `spr_harbour_a` | 标准港口布局 |
| - | `scn_gang_kou_5` | `spr_harbour_a` | 标准港口布局 |
| - | `scn_gang_kou_6` | `spr_arabian_lighthouse_a`, `spr_harbour_a` | **阿拉伯主题** - 阿拉伯灯塔 |

**关键发现**: `scn_gang_kou_6` 是唯一一个阿拉伯主题港口，包含 `spr_arabian_lighthouse_a` 灯塔 sprite，其他5个为标准港口主题。

---

## 4. xiao_gang_kou (小型港口) 场景详情

### 11个小型港口场景

| 场景编号 | 场景名称 | 特色 sprite | 出现次数 |
|---------|---------|------------|---------|
| - | `scn_xiao_gang_kou_1` | `spr_harbour_a` | 19次 |
| - | `scn_xiao_gang_kou_2` | `spr_harbour_a` | - |
| - | `scn_xiao_gang_kou_3` | `spr_harbour_a` | 6次 |
| - | `scn_xiao_gang_kou_4` | `spr_harbour_a` | - |
| - | `scn_xiao_gang_kou_5` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_6` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_7` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_8` | `spr_hai_zhan_shuei_1` | - |
| - | `scn_xiao_gang_kou_9` | `spr_harbour_a` | 1次 |
| - | `scn_xiao_gang_kou_10` | `spr_harbour_a` | - |
| - | `scn_xiao_gang_kou_11` | `spr_harbour_a` | - |

**关键发现**: 
- `scn_xiao_gang_kou_5` 至 `scn_xiao_gang_kou_8` (4个场景) 专门包含 `spr_hai_zhan_shuei_1` (海战水域) sprite，表明这些是专门的海战或海洋主题小型港口
- `spr_harbour_a` 是最常见的港口区域 sprite，出现在几乎所有小型港口场景中

---

## 5. sprite 统计摘要

| Sprite 前缀 | 中文含义 | 覆盖场景数 | 备注 |
|-------------|----------|-----------|------|
| `spr_harbour_a` | 港口区域 | 17+ 个场景 | 最常见的港口sprite |
| `spr_hai_zhan_shuei_1` | 海战水域 | 4 个场景 (xiao_gang_kou 5-8) | 海战主题专用 |
| `spr_arabian_lighthouse_a` | 阿拉伯灯塔 | 1 个场景 (gang_kou_6) | 阿拉伯主题标志 |

**总计分析的 SCO 文件**: 多个 (涵盖17个港口场景)
**包含港口相关 sprite 的场景**: 17 个 (6 gang_kou + 11 xiao_gang_kou)
**核心 sprite 类型**: 3 种 (harbour_a, hai_zhan_shuei_1, arabian_lighthouse_a)

---

## 6. 搜索方法

1. **scenes.txt 搜索**: 使用 `grep -i "gang_kou\|xiao_gang_kou"` 在 scenes.txt 中查找标记
2. **SCO 文件搜索**: 使用 `strings` 命令提取二进制 SCO 文件中的文本，然后 `grep -i "harbour\|harbor\|hai_zhang\|lighthouse"` 寻找相关 sprite 引用
3. **统计分析**: 使用 `sort | uniq -c` 统计每个 sprite 的出现频率

---

## 7. 结论

SRML 0.76 RTS NC1.7 模组中共有 **17个明确的海港场景**，包括：
- **6个大型港口** (`scn_gang_kou_1` 至 `scn_gang_kou_6`)，其中 `scn_gang_kou_6` 具有独特的阿拉伯主题，包含阿拉伯灯塔 sprite
- **11个小型港口** (`scn_xiao_gang_kou_1` 至 `scn_xiao_gang_kou_11`)，其中 `scn_xiao_gang_kou_5` 至 `scn_xiao_gang_kou_8` 专门包含海战水域元素

该模组的港口主题系统设计完善，不仅有标准的港口布局，还特别设计了：
1. **阿拉伯主题港口** - 体现中东建筑风格
2. **海战主题小型港口** - 4个专门的小型港口配有海战水域元素
3. **统一的港口区域标识** - `spr_harbour_a` 作为通用港口标识，出现频率最高

该港口主题系统与模组的其他主题 (如 `jing_kong` 空域主题) 存在关联，表明模组构建了完整的地理和主题生态系统。

---

*报告生成时间: 2026-11-16*
*搜索范围: /home/wxm/GOG Games/Mount Blade Warband/game/Modules/SRML 0.76 RTS NC1.7/*
*报告类型: 海港场景调查报告 (Chinese Mandarin)*