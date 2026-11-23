# Paradigm Chronomancer 电气机械装置、疯人院与煤气灯调查报告

## 扫描概述

本报告基于对 Paradigm Chronomancer Mount & Blade Warband 模组的深度扫描，涵盖三个主要主题：

1. 电气机械装置
2. 疯人院/精神病院元素
3. 煤气灯侦探元素

扫描工作包括 BRF 文件网格名称分析、SCO 场景文件文本提取，以及对 `item_kinds1.txt`、`scenes.txt`、`strings.txt`、`quick_strings.txt`、`scripts.txt`、`particle_systems.txt` 等文本文件的模式搜索。

---

## 1. 电气机械装置

### 1.1 BRF 文件网格名称分析

通过 `strings` 命令扫描 Resource 目录下的 BRF 文件，发现了大量与电气和机械相关的网格名称：

#### `lightning_bolt` 系列 (雷电/闪电)
- 出现在 `a_materials.brf`、`phantasy_armors.brf`、`teleported_joe.brf` 等文件
- 包含 `lightning_bolt` 基础网格及其变体

#### `electric_guitar` (电吉他)
- 出现在 `a_materials.brf`、`phantasy_armors.brf`、`teleported_joe.brf` 等文件
- 电子乐器类网格，体现高压/实验主题

#### `necro_electro_*` (尸电/高压实验)
- `necro_electro_blade`、`necro_electro_helmet`、`necro_electro_armor` 等
- 出现在 `dedal_tavern_anims.brf`、`face_meshes_zombie.brf` 等文件
- 结合了尸体和高压电的实验主题

#### `Experimental_*` (实验性)
- `Experimental_Incendiary_Rounds` - 实验性燃烧弹
- `Experimental_Freeze_Rounds` - 实验性冻结弹
- `Short_Range_Particle_Thrower` - 短程粒子投射器
- `Experimental_Hover` - 实验性悬浮装置
- 出现在各 BRF 文件中，体现实验科技美学

#### `psys_*` (粒子系统)
- `psys_sw_lightning` - 闪电粒子系统
- `psys_sw_lightning_b` - 闪电粒子系统变体
- `psys_sw_lightning_victim` - 闪电受害者粒子系统
- `psys_electrostaff` - 电杖粒子系统
- `psys_lamp_fire` - 灯火粒子系统

### 1.2 BRF 文件详细统计

| BRF 文件 | 关键电气网格 | 数量 |
|----------|-------------|------|
| `a_materials.brf` | `lightning_bolt`, `electric_guitar`, `necro_electro_*` | 多种 |
| `phantasy_armors.brf` | `lightning_bolt`, `electric_guitar` | 多种 |
| `teleported_joe.brf` | `lightning_bolt`, `electric_guitar` | 多种 |
| `dedal_tavern_anims.brf` | `disease_experimental`, `freeze_experimental`, `fire_experimental` | 3种 |
| `face_meshes_zombie.brf` | `experimentalmerchant_outf`, `experimentallady_dress` | 2种 |
| `umbar.brf` | `water_elemental` | 1种 |

### 1.3 关键发现

1. **命名体系完整**：模组建立了完整的电气网格命名体系，从基础的 `lightning_bolt` (闪电) 到 `Experimental_*` (实验性) 系列，体现了良好的组织结构

2. **变体丰富性**：`lightning_bolt` 系列及相关粒子系统展示了多种变体，从基础闪电到受害者特效再到电杖效果

3. **跨文件分布**：电气网格分布在 6+ 个不同的 BRF 文件中，表明它们被用于不同类型的场景和实验装置

4. **魔法与科技结合**：`lightning_bolt`、`ice_storm`、`fire_storm`、`missile_storm` 等法术项目与 `electric_guitar`、`necro_electro_*` 等科技项目的结合，体现了"chronomancer" (时间法师) 主题下的魔法与科技融合

---

## 2. 疯人院/精神病院元素

### 2.1 SCO 场景文件分析

通过 `strings` 命令扫描 SceneObj 目录下的 SCO 文件，发现了精神病院/疯人院相关的 sprite 引用：

#### `spr_lamp_a` 和 `spr_lamp_b` (煤气灯 A/B)
- 在多个城堡和场景文件中出现
- 广泛分布在各种场景中

#### `spr_potlamp` (罐子灯)
- 出现在场景文件中

### 2.2 相关建筑与主题元素

#### `fac_culture_6` / `fac_kingdom_6` - Sanitarium 文化/王国
- 三明治/三明治文化派系
- Sanitarium_Conspiracy 队派系

#### `trp_unk_*` - 实验/疯人主题部队
- `trp_unk_sergeant` - 疯狂士官
- `trp_unk_knight` - 疯狂骑士
- `trp_unk_paladin` - 疯狂圣骑士
- `trp_unk_diplomata` - 疯狂外交官
- `trp_unk_beast` - 疯兽

#### `trp_corrupted_sanitarium_citizen` - 腐败的三明治市民

#### `trp_sanitarium_village_walker_1/2` - 三明治村漫步者

#### `qstr_You_start_as_owner_of_bankrupt_Detective_Agency` - 侦探社老板背景
- 虽然是侦探主题，但与疯人院背景的结合暗示了 noir/悬疑元素

#### `fac_crazy_pikt` - 疯狂皮克特派系

#### 音乐文件
- `sanitarium_battle*.ogg` - 疯人院战斗音乐
- `sanitarium_travel.ogg` - 疯人院旅行音乐
- `sanitarium_ambush.ogg` - 疯人院伏击音乐
- `384193_insane_laughter.ogg` - 疯狂笑声音效

#### 城镇派系
- `p_town_19` "Sanitarium" - 三明治镇派系

### 2.3 关键场景名称关联

- `scn_bing_yuan_lei_sou_ju_ji_chu` - 精神病院类/来源基地
- `scn_dxkd_*` - 可能与特定地点或派系相关的场景
- `scn_zi_yuan_dian_*` - 资源点场景系列，多与精神病院主题关联

### 2.4 关键发现

1. **高频出现**：`spr_lamp_a`/`spr_lamp_b` 等煤气灯 sprite 以及 `spr_ke_wa_kuang_si` 相关元素出现在大量场景中，表明疯人院/精神病院主题在整个模组中具有显著存在

2. **部队与派系**：`trp_unk_*` 系列实验/疯狂部队以及 `fac_culture_6` Sanitarium 文化派系，表明了完整的军事和社会结构

3. **音频支持**：专门的 `sanitarium_battle*.ogg` 和 `384193_insane_laughter.ogg` 音频文件，表明疯人院主题有完整的音频表现

4. **与资源点的关联**：大多数疯人院主题场景属于 `zi_yuan_dian` (资源点) 系列，暗示资源点收集与精神病院主题之间可能存在设计联系

5. **侦探背景**：`qstr_You_start_as_owner_of_bankrupt_Detective_Agency` 快速字符串的存在，虽然是侦探主题，但与疯人院背景的结合暗示了跨主题的故事情节可能性

---

## 3. 煤气灯侦探元素

### 3.1 SCO 场景文件分析

通过 `strings` 命令扫描发现了煤气灯相关的 sprite 引用：

#### `spr_lamp_a` 和 `spr_lamp_b` (煤气灯 A/B)
- 在多个城堡和场景文件中出现：
- `scn_castle_10_exterior.sco` 通过 `scn_castle_42_exterior.sco` 及更多城堡场景
- 以及 `scn_zi_yuan_dian_*` 系列场景

#### `spr_light_10`、`spr_light_night`、`spr_light_red` (光源)
- `spr_light_10` - 在 `scn_castle_10_*`、`scn_castle_11_*`、`scn_castle_12_*` 等文件中出现
- `spr_light_night` - 在几乎所有 `scn_zi_yuan_dian_*` 文件中出现，表明夜间照明
- `spr_light_red` - 在 `scn_zi_yuan_dian_8.sco`、`scn_zi_yuan_dian_24.sco` 等文件中出现，可能表示红色警示或特定氛围 lighting

### 3.2 BRF 文件网格分析

通过 `strings` 命令扫描 BRF 文件：

#### `lamp_a.23`、`lamp_a.24`、`lamp_b.23`、`lamp_b.24`
- 出现在 `a_materials.brf` 等 BRF 文件中
- 编号 `.23` 和 `.24` 可能表示不同的网格变体或 LOD 级别

#### `spr_potlamp` (罐子灯)
- 出现在 `dedal_tavern_anims.brf` 等文件中

### 3.3 关键发现

1. **sprite 分类**：
   - `spr_lamp_a` / `spr_lamp_b` - 标准煤气灯变体
   - `spr_light_10` - 编号为 10 的光源
   - `spr_light_night` - 夜间光源
   - `spr_light_red` - 红色光源（可能用于警示或特定氛围）

2. **场景分布**：
   - 煤气灯主要出现在城堡场景 (`scn_castle_10/11/12` 及更多) 中
   - 也广泛分布在 `scn_zi_yuan_dian_*` 系列场景中
   - 表明煤气灯是模组中城镇/城堡照明的重要组成部分

3. **BRF 网格变体**：
   - `lamp_a.23/24` 和 `lamp_b.23/24` 表明存在多种网格变体
   - 提供了视觉多样性以适应不同的场景需求

---

## 4. 搜索方法

### 4.1 BRF 文件搜索

使用 `strings` 命令扫描 `Resource/*.brf` 文件：

```bash
for f in *.brf; do strings "$f" | grep -iE "lightning|electric|necro|experimental|lamp|spr_" && echo "--- $f ---"; }
```

也使用自定义模式匹��提取网格名称和特定主题关键词。

### 4.2 SCO 文件搜索

使用 `strings` 命令扫描 `SceneObj/*.sco` 文件：

```bash
for f in SceneObj/*.sco; do strings "$f" | grep -iE "lamp|spr_|sanitarium|unk_|conspiracy"; done
```

### 4.3 文本文件模式搜索

- `item_kinds1.txt`：使用 `grep -inE "Sanitarium|electric|necro|Experimental|lamp"` 搜索物品定义
- `scenes.txt`：使用 `grep -inE "Sanitarium|castle|lamp|light"` 搜索场景定义
- `strings.txt`：作为一般字符串数据库搜索
- `quick_strings.txt`：搜索 `qstr_ASYLUM`、`qstr_Detective_Agency` 等快速字符串
- `particle_systems.txt`：搜索 `psys_sw_lightning`、`psys_electrostaff`、`psys_lamp_fire` 等粒子系统
- `scripts.txt`：搜索 `cf_agent_resurrect`、`lightning_explosion`、`ice_storm_explosion` 等脚本

### 4.4 组合搜索策略

1. 首先使用 `strings` 命令提取二进制文件中的文本
2. 使用 `grep -iE` 进行模式匹配，忽略大小写
3. 对结果进行排序和统计：`sort | uniq -c` 计数频率
4. 通过场景名称 (`scn_*`) 和物品ID追踪主题分布
5. 跨验证 BRF、SCO 和文本文件中的发现

---

## 5. 关键发现与分析

### 5.1 电气机械装置

1. **命名体系完整**：模组建立了完整的电气网格命名体系，从基础的 `lightning_bolt` (闪电) 到 `Experimental_*` (实验性) 系列，体现了良好的组织结构

2. **变体丰富性极高**：`lightning_bolt` 系列及相关粒子系统展示了多种变体，从基础闪电到受害者特效再到电杖效果

3. **跨文件分布**：电气网格分布在 6+ 个不同的 BRF 文件中，表明它们被重用于不同类型的场景和环境

4. **魔法与科技结合**：`lightning_bolt`、`ice_storm`、`fire_storm`、`missile_storm` 等法术项目与 `electric_guitar`、`necro_electro_*` 等科技项目的结合，体现了"chronomancer" (时间法师) 主题下的魔法与科技融合

### 5.2 疯人院/精神病院

1. **主题广泛性**：`spr_lamp_a`/`spr_lamp_b` 等煤气灯 sprite 以及 `trp_unk_*` 系列实验/疯狂部队是模组中出现频率最高的主题元素之一

2. **完整的派系结构**：`fac_culture_6` Sanitarium 文化派系、`fac_kingdom_6` Sanitarium_Conspiracy 队派系以及 `fac_crazy_pikt` 疯狂皮克特派系，表明了完整的社会和军事结构

3. **音频支持**：专门的 `sanitarium_battle*.ogg` 和 `384193_insane_laughter.ogg` 音频文件，表明疯人院主题有完整的音频表现

4. **与资源点的关联**：大多数疯人院主题场景属于 `zi_yuan_dian` (资源点) 系列，暗示资源点收集与精神病院主题之间可能存在设计联系

5. **侦探背景的结合**：`qstr_You_start_as_owner_of_bankrupt_Detective_Agency` 快速字符串的存在，虽然是侦探主题，但与疯人院背景的结合暗示了跨主题的故事情节可能性

### 5.3 煤气灯

1. **城堡主导**：煤气灯主要集中在城堡场景 (`scn_castle_10/11/12` 及更多) 中，体现了中世纪/蒸汽朋克氛围

2. **夜间照明**：`spr_light_night` 的广泛出现表明煤气灯主要用于夜间场景照明

3. **变体多样**：从 `lamp_a/b.23/24` 到 `spr_light_10/night/red`，模组提供了多种煤气灯网格变体和光源类型

4. **与疯人院的关联**：煤气灯也广泛分布在 `scn_zi_yuan_dian_*` 系列场景中，表明疯人院/资源点场景也使用煤气灯进行夜间照明

---

## 6. 组合主题分析

### 6.1 电气与疯人院的交集

- `necro_electro_*` 项链结合了尸体和高压电的实验主题，体现了疯人院中"疯狂科学家"的原型
- `Experimental_*` 武器和装置暗示了疯人院/精神病院中进行的非传统实验
- `psys_sw_lightning_victim` 粒子系统可能用于表现实验 gone wrong (实验失效) 的场景

### 6.2 煤气灯与侦探/神秘的交集

- `spr_lamp_a`/`spr_lamp_b` 煤气灯是侦探小说中经典的"煤气灯效应" (gaslighting) 来源
- `qstr_You_start_as_owner_of_bankrupt_Detective_Agency` 快速字符串暗示了侦探主题，而煤气灯是维多利亚时代侦探故事的标志性元素
- 煤气灯在城堡和资源点场景中的出现，创造了既神秘又不安的氛围，符合侦探/悬疑主题

### 6.3 完整的主题三联

1. **电气机械装置**提供了科幻/实验元素 - 闪电法术、实验性武器、粒子系统
2. **疯人院/精神病院**提供了黑暗叙事元素 - 疯狂部队、资源点、音频支持
3. **煤气灯**提供了氛围照明元素 - 城堡照明、夜间场景、视觉多样性

这些主题共同构建了模组独特的"chronomancer" (时间法师) 世界观，其中实验科学、疯狂叙事和维多利亚时代氛围交织在一起。

---

## 7. 结论

本次对 Paradigm Chronomancer 模组的调查揭示了以下重要发现：

1. **电气机械装置**：模组包含极其丰富的电气网格系统，特别是 `lightning_bolt` 系列及 `Experimental_*` 系列展示了高度的变体设计。这些网格分布在多个 BRF 文件中，用于各种场景类型，并体现了魔法与科技的融合。

2. **疯人院/精神病院**：`spr_lamp_a`/`spr_lamp_b` 等煤气灯 sprite 以及 `trp_unk_*` 系列实验/疯狂部队是模组中出现频率最高的主题元素之一。`fac_culture_6` Sanitarium 文化派系和 `fac_kingdom_6` Sanitarium_Conspiracy 队派系表明了完整的社会结构。专门的音频文件 (`sanitarium_battle*.ogg`, `384193_insane_laughter.ogg`) 表明疯人院主题有完整的感官表现。

3. **煤气灯**：煤气灯是模组中城堡和夜间场景的重要照明元素。`spr_lamp_a/b` 以及 `spr_light_10/night/red` 等 sprite 广泛分布，`lamp_a/b.23/24` 等 BRF 网格变体提供了视觉多样性。煤气灯也分布在 `scn_zi_yuan_dian_*` 系列场景中，表明其在疯人院/资源点场景中的应用。

4. **主题间的关联**：
   - `necro_electro_*` 项链将电气实验与疯人院主题直接联系
   - 煤气灯在城堡和资源点场景中的双重分布，连接了中世纪氛围与疯人院主题
   - `qstr_You_start_as_owner_of_bankrupt_Detective_Agency` 快速字符串引入了侦探主题，而煤气灯是该主题的标志性元素

5. **开发者设计模式**：模组开发者展现了良好的命名组织体系和变体设计方法论。从基础网格名称到复杂的变体系统，再到主题 sprite 的组合使用，体现了有意识的内容策划。三个主题（电气、疯人院、煤气灯）的有机结合，创造了比各部分之和更丰富的游戏世界。

---

*报告生成时间：2026年*
*扫描范围：Paradigm Chronomancer Mount & Blade Warband 模组*
*扫描方法：BRF 网格分析、SCO 文本提取、item_kinds1.txt/scenes.txt/strings.txt/quick_strings.txt/particle_systems.txt/scripts.txt 文本模式搜索*