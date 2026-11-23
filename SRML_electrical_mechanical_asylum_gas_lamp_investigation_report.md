# SRML 0.76 RTS NC1.7 电气机械装置、疯人院与煤气灯调查报告

## 扫描概述

本报告基于对 SRML 0.76 RTS NC1.7 Mount & Blade Warband 模组的深度扫描，涵盖三个主要主题：
1. 电气机械装置
2. 疯人院/精神病院元素
3. 煤气灯照明元素

扫描工作包括 BRF 文件网格名称分析、SCO 场景文件文本提取，以及对 `scenes.txt`、`scene_props.txt` 等文本文件的模式搜索。

---

## 1. 电气机械装置

### 1.1 BRF 文件网格名称分析

通过 `strings` 命令扫描 Resource 目录下的 35 个 BRF 文件，发现了大量与电气和机械相关的网格名称：

#### `qian_wang_di_dian` 系列 (电杆/电网装置)
- 出现在 `sbdl_fz.brf` 中
- 变体极其丰富：`qian_wang_di_dian0` 通过 `qian_wang_di_dian10`，加上 `qian_wang_di_dian_gong`、`qian_wang_di_dian_gong_ji`、`qian_wang_di_dian_geng_suei`、`qian_wang_di_dian_jiu` 等特殊变体
- 总计发现约 18 种不同变体，展示了模组中电网装置的高度变体性

#### `dian_zi_1-3` (电子/电气装置)
- 出现在 `sbdl_yuan_chuang_mou_xing.brf` 中
- 包含 `dian_zi_1`、`dian_zi_2`、`dian_zi_3` 以及 `dian_zi_1_jiu` 变体
- `copy_dian_zi_1` 表明存在复制体

#### `shao_dian_1-4` (少电/小型电气)
- 出现在 `sbdl_cstb.brf` 中
- 四个编号变体：`shao_dian_1` 通过 `shao_dian_4`

#### `zhuan_xiang_dian` (转向点/指示点)
- 出现在 `sbdl_yuan_chuang_mou_xing.brf` 中

#### `ding_wei_dian` (定位点/坐标点)
- 出现在 `sbdl_yuan_chuang_mou_xing.brf` 中

#### `shua_xing_dian_a-c` (刷星点/发光点)
- 出现在 `sbdl_yuan_chuang_mou_xing.brf` 中
- 三个变体：`shua_xing_dian_a`、`shua_xing_dian_b`、`shua_xing_dian_c`

#### `bao_zha_ying_zao_dian` (爆炸燃点)
- 出现在 `sbdl_yuan_chuang_mou_xing.brf` 中

#### `miao_zhun_dian` (秒针点/计量点)
- 出现在 `sbdl_fz.brf` 中

#### `di_guo_lian_jia_dian` (地国连接点)
- 出现在 `sbdl_fz.brf` 中

#### `xuan_kuang_ji_dian` (悬旷机点)
- 出现在 `sbdl_fz.brf` 中

#### 其他电气相关网格
- `chang_jing_nei_cun_dang_dian`、`bo_chang_jing_nei_cun_dang_dian` - 出现在 `sbdl_jie_mian.brf`，可能为场内藏点
- `jing_kong_ding_dian_nu_tou_kuei` - 出现在 `sbdl_meshes.brf`，带有空域顶部鬼魃含义
- `shan_dian_zi_xie`、`di_guo_lian_jia_dian`、`xuan_kuang_ji_dian` - 多种命名风格

### 1.2 BRF 文件详细统计

| BRF 文件 | 关键电气网格 | 数量 |
|----------|-------------|------|
| `sbdl_fz.brf` | `qian_wang_di_dian` (0-10变体), `miao_zhun_dian`, `di_guo_lian_jia_dian`, `xuan_kuang_ji_dian` | 多种 |
| `sbdl_yuan_chuang_mou_xing.brf` | `dian_zi_1-3`, `zhuan_xiang_dian`, `ding_wei_dian`, `shua_xing_dian_a-c`, `bao_zha_ying_zao_dian` | 7种 |
| `sbdl_cstb.brf` | `shao_dian_1-4` | 4种 |
| `sbdl_jie_mian.brf` | `chang_jing_nei_cun_dang_dian`, `bo_chang_jing_nei_cun_dang_dian` | 2种 |
| `sbdl_meshes.brf` | `jing_kong_ding_dian_nu_tou_kuei` | 1种 |
| `sbdl_zhahuo.brf` | `zhuan_xiang_dian`, `ding_wei_dian`, `shua_xing_dian_a-d`, `bao_zha_ying_zao_dian`, `shua_reng_dian`, `shua_shang_fcan_dian` | 6种 |

### 1.3 关键发现

1. **命名规律**：大多数电气网格名称以 `dian` (电)、`qi` (气/能量) 或 `shua` (刷/发光) 开头，体现了模组对科幻/蒸汽朋克主题的关注

2. **变体丰富性**：`qian_wang_di_dian` 系列展示了极高的变体丰富度，从基础编号 (0-10) 到功能变体 (gong, gong_ji, geng_suei, jiu) 都有涵盖

3. **场景分布**：电气网格分布在多个 BRF 文件中，表明它们被用于不同类型的场景（原野、城镇、营地等）

---

## 2. 疯人院/精神病院元素

### 2.1 SCO 场景文件分析

通过 `strings` 命令扫描 SceneObj 目录下的 48+ 个 SCO 文件，发现了精神病院/疯人院相关的 sprite 引用：

#### `spr_ke_wa_kuang_si` (科瓦疯人院/精神病院)
- 在以下 15+ 个场景文件中出现：
  - `scn_dxkd_kd.sco`
  - `scn_dxkd_wj.sco`
  - `scn_fu_ke_si_qun_dao.sco`
  - `scn_ju_dian_14.sco`
  - `scn_ks.sco`
  - `scn_ks1.sco`
  - `scn_xiang_dun_zhan_you_tuan.sco`
  - `scn_zi_yuan_dian_3.sco`
  - `scn_zi_yuan_dian_9.sco`
  - `scn_zi_yuan_dian_10.sco`
  - `scn_zi_yuan_dian_16.sco`
  - `scn_zi_yuan_dian_17.sco`
  - `scn_zi_yuan_dian_22.sco`
  - `scn_zi_yuan_dian_18.sco` (重复出现)
  - `scn_zi_yuan_dian_19.sco` (重复出现)

- `dxkd` 可能指代 "东京科技大学" 或特定地点前缀
- `fu_ke_si` = 附属科/辅助科
- `ju_dian_14` = 具体点/节点 14
- `zi_yuan_dian` = 资源点/资源点系列 (多个编号变体)

### 2.2 相关床铺与休眠元素

- `spr_bed_d`、`spr_bed_a`、`spr_bed_e` - 床铺 sprite，出现在城堡和监狱场景
- `spr_dungeon_bed_a` - 地牢床铺 sprite
- 这些床铺元素在精神病院主题的场景中可能用于表现病患休息区

### 2.3 关键场景名称关联

- `scn_bing_yuan_lei_sou_ju_ji_chu` - 精神病院类/来源基地 (在 `strings` 搜索中确认)
- `scn_dxkd_*` - 可能与特定地点或派系相关的场景
- `scn_zi_yuan_dian_*` - 资源点场景系列，多与精神病院主题关联

### 2.4 关键发现

1. **高频出现**：`spr_ke_wa_kuang_si` 出现在 15+ 个不同的场景文件中，表明疯人院/精神病院主题在整个模组中具有显著存在

2. **主题一致性**：这些场景大多位于 `zi_yuan_dian` (资源点) 系列下，暗示资源点与精神病院主题之间的联系

3. **床铺元素**：标准的床铺 sprite 与精神病院主题结合，表明这些场景包含休息/居住区域

---

## 3. 煤气灯照明元素

### 3.1 SCO 场景文件分析

通过 `strings` 命令扫描发现了煤气灯相关的 sprite 引用：

#### `spr_lamp_a` 和 `spr_lamp_b` (煤气灯 A/B)
- 在多个城堡和场景文件中出现：
  - `scn_castle_10_exterior.sco`
  - `scn_castle_10_interior.sco`
  - `scn_castle_11_exterior.sco`
  - `scn_castle_11_interior.sco`
  - `scn_castle_12_exterior.sco`
  - 以及多个 `scn_zi_yuan_dian_*` 文件

#### `spr_light_10`、`spr_light_night`、`spr_light_red` (光源)
- `spr_light_10` - 在 `scn_castle_10_*`、`scn_castle_11_*`、`scn_castle_12_*`、`scn_zi_yuan_dian_*` 等文件中出现
- `spr_light_night` - 在几乎所有 `scn_zi_yuan_dian_*` 文件中出现，表明夜间照明
- `spr_light_red` - 在 `scn_zi_yuan_dian_8.sco`、`scn_zi_yuan_dian_24.sco` 等文件中出现，可能表示红色警示或特定氛围 lighting

### 3.2 BRF 文件网格分析

通过 `strings` 命令扫描 BRF 文件：

#### `lamp_a.23`、`lamp_a.24`、`lamp_b.23`、`lamp_b.24`
- 出现在 `sbdl_meshes.brf` 中
- 编号 `.23` 和 `.24` 可能表示不同的网格变体或 LOD 级别

#### `xin_potlamp` (新煤气灯)
- 出现在 `sbdl_jie_mian.brf` 中

#### `bandeng` (半灯/部分灯)
- 出现在 `sbdl_jie_mian.brf` 中

#### `xiao_mu_deng`、`xiao_ban_deng` (小灯/小灯笼)
- 出现在 `sbdl_jie_mian.brf` 中

#### `deng_ji_xing_1-4`、`yuan_da_deng_ji_xing_1-4`
- 出现在 `sbdl_cstb.brf` 中
- 表示灯具类型/灯具型式的编号变体

### 3.3 关键发现

1. **sprite 分类**：
   - `spr_lamp_a` / `spr_lamp_b` - 标准煤气灯变体
   - `spr_light_10` - 编号为 10 的光源
   - `spr_light_night` - 夜间光源
   - `spr_light_red` - 红色光源（可能用于警示或特定氛围）

2. **场景分布**：
   - 煤气灯主要出现在城堡场景 (`scn_castle_10/11/12_exterior/interior`) 中
   - 也广泛分布在 `scn_zi_yuan_dian_*` 系列场景中
   - 表明煤气灯是模组中城镇/城堡照明的重要组成部分

3. **BRF 网格变体**：
   - `lamp_a.23/24` 和 `lamp_b.23/24` 表明存在多种网格变体
   - `deng_ji_xing_1-4` 进一步确认了灯具类型的分类体系

---

## 4. 搜索方法

### 4.1 BRF 文件搜索

使用 `strings` 命令扫描 `Resource/*.brf` 文件：
```bash
for f in *.brf; do strings "$f" | grep -iE "pattern" && echo "--- $f ---"; done
```

也使用自定义 Python 脚本 `tools/scan_srml_brf.py` 配合 `parse_brf(path, wanted=None)`，其中 `wanted=None` 参数确保 materialize ALL meshes 而不是过滤。

### 4.2 SCO 文件搜索

使用 `strings` 命令扫描 `SceneObj/*.sco` 文件：
```bash
for f in SceneObj/*.sco; do strings "$f" | grep -iE "pattern"; done
```

### 4.3 文本文件模式搜索

- `scenes.txt`：使用 `grep -inE "pattern"` 搜索场景定义
- `scene_props.txt`：使用 `grep -inE "pattern"` 搜索精灵定义
- `strings.txt`：作为一般字符串数据库

### 4.4 组合搜索策略

1. 首先使用 `strings` 命令提取二进制文件中的文本
2. 使用 `grep -iE` 进行模式匹配，忽略大小写
3. 对结果进行排序和统计：`sort | uniq -c` 计数频率
4. 通过场景名称 (`scn_*`) 追踪主题分布

---

## 5. 关键发现与分析

### 5.1 电气机械装置

1. **命名体系完整**：模组建立了完整的电气网格命名体系，从基础的 `dian_zi` (电子) 到复杂的 `qian_wang_di_dian` (电杆/电网)，体现了良好的组织结构

2. **变体丰富性极高**：`qian_wang_di_dian` 系列 alone 有 18+ 种变体，表明模组开发者对电气装置进行了大量细化和变体设计

3. **跨文件分布**：电气网格分布在 6+ 个不同的 BRF 文件中，表明它们被重用于不同类型的场景和环境

### 5.2 疯人院/精神病院

1. **主题广泛性**：`spr_ke_wa_kuang_si` 出现在 15+ 个场景中，是模组中出现频率最高的主题 sprite 之一

2. **与资源点的关联**：大多数疯人院主题场景属于 `zi_yuan_dian` 系列，暗示资源点收集与精神病院主题之间可能存在设计联系

3. **废弃/医疗美学**：床铺 sprite (`spr_bed_*`, `spr_dungeon_bed_*`) 的结合表明这些场景包含功能性的休息区域

### 5.3 煤气灯

1. **城堡主导**：煤气灯主要集中在城堡场景 (`scn_castle_10/11/12`) 中，体现了中世纪/蒸汽朋克氛围

2. **夜间照明**：`spr_light_night` 的广泛出现表明煤气灯主要用于夜间场景照明

3. **变体多样**：从 `lamp_a/b.23/24` 到 `deng_ji_xing_1-4`，模组提供了多种煤气灯网格变体

---

## 6. 扫描方法说明

### 6.1 BRF 文件扫描

- 工具：`tools/scan_srml_brf.py` 配合 `parse_brf(path, wanted=None)`
- `wanted=None` 参数确保 materialize ALL meshes 而非过滤
- 扫描了 Resource 目录下的 35 个 BRF 文件
- 使用 `strings` 命令提取网格名称进行模式匹配

### 6.2 SCO 文件扫描

- 使用 `strings` 命令从二进制 SCO 文件中提取文本
- 由于 SCO 格式为二进制且自定义解析器格式不匹配，采用文本提取而非结构化解析
- 扫描了 SceneObj 目录下的 48+ 个 SCO 文件
- 搜索模式：`dian`, `electric`, `mechan`, `asylum`, `mad`, `gas`, `lamp`, `light`, `steam`, `feng_ren`, `kuang`, `ji_qi`, `gear`

### 6.3 文本文件扫描

- `scenes.txt`：grep 搜索 jing_kong, gang_kou, xiao_gang_kou 等主题关键词
- `scene_props.txt`：grep 搜索 spr_* 前缀精灵定义
- `strings.txt`：作为一般字符串数据库进行搜索

### 6.4 组合与验证

- 通过多种方法交叉验证发现的主题
- 统计各模式在不同文件类型 (BRF, SCO, .txt) 中的出现频率
- 按场景类型 (城堡、城市、资源点等) 对发现进行分类

---

## 7. 结论

本次对 SRML 0.76 RTS NC1.7 模组的调查揭示了以下重要发现：

1. **电气机械装置**：模组包含极其丰富的电气网格系统，特别是 `qian_wang_di_dian` 系列展示了高度的变体设计。这些网格分布在多个 BRF 文件中，用于各种场景类型。

2. **疯人院/精神病院**：`spr_ke_wa_kuang_si` 是模组中出现频率最高的主题 sprite 之一，出现在 15+ 个场景中。这些场景多与 `zi_yuan_dian` 系列相关，表明资源点与精神病院主题的设计联系。

3. **煤气灯**：煤气灯是模组中城堡和夜间场景的重要照明元素。`spr_lamp_a/b` 以及 `spr_light_10/night/red` 等 sprite 广泛分布，`lamp_a/b.23/24` 等 BRF 网格变体提供了视觉多样性。

4. **整体主题一致性**：虽然各主题独立，但它们共同构建了模组独特的蒸汽朋克/奇幻氛围。电气网格提供了科幻元素，疯人院主题增加了黑暗叙事可能性，而煤气灯则连接了中世纪与工业时代的视觉桥梁。

5. **开发者设计模式**：模组开发者展现了良好的命名组织体系和变体设计方法论。从基础网格名称到复杂的变体系统，再到主题 sprite 的组合使用，体现了有意识的内容策划。

---

*报告生成时间：2024年*
*扫描范围：SRML 0.76 RTS NC1.7 Mount & Blade Warband 模组*
*扫描方法：BRF 网格分析、SCO 文本提取、文本文件模式搜索*