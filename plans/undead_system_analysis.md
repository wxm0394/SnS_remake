# SnS_Gothic_Lab 亡灵系统分析报告

## 核心结论

**SnS_Gothic_Lab 模组中不存在功能性的亡灵系统。**

与原版 "Solid and Shade" 模组不同，SnS_Gothic_Lab 没有完整的亡灵/死灵法术体系。模组中保留了 `fac_undeads` 势力壳和大量亡灵主题外观装备，但所有亡灵部队定义、亡灵皮肤、以及死灵法术脚本均已被注释掉或从未实现。

---

## 1. 势力结构

### 1.1 fac_undeads — 休眠的小势力

| 属性 | 值 |
|------|-----|
| 势力ID | 29 |
| 内部名 | `undeads` |
| 显示名 | `{!}Undeads` |
| 类型 | 小势力（非王国） |
| max_player_rating | -30 |
| 关系 | commoners -0.7, player_faction -0.5, slavers +0.5 |

**定义位置**: [`module_factions.py`](module_system/module_factions.py:71)

### 1.2 "第六王国" 真相

`fac_kingdom_6` 是标准的 **Sarranid Sultanate**（萨兰德苏丹国），并非亡灵王国。模组中不存在 "The_Unknown" 或任何亡灵城镇/城堡。

### 1.3 势力关系图

```mermaid
graph LR
    A[fac_undeads ID=29] -->|宿敌 -0.7| B[fac_commoners]
    A -->|敌对 -0.5| C[fac_player_faction]
    A -->|盟友 +0.5| D[fac_slavers]
    A -->|唯一引用| E[party_template: enemy]
    E -->|空部队列表| F[无实际生成]
```

---

## 2. 部队定义 — 全部注释掉

### 2.1 被注释的亡灵部队

**位置**: [`module_troops.py`](module_system/module_troops.py:612) 第612-626行

以下5个部队全部被 `#` 注释，不会编译到 `troops.txt`：

| 部队ID | 等级 | 标志 | 势力 | 装备 | 状态 |
|--------|------|------|------|------|------|
| `undead_walker` | 3 | tf_undead, tf_allways_fall_dead | fac_undeads | 无 | 注释掉 |
| `undead_horseman` | 19 | tf_undead, tf_allways_fall_dead, tf_guarantee_boots/armor/helmet/horse | fac_undeads | 无 | 注释掉 |
| `undead_nomad` | 21 | tf_undead, tf_allways_fall_dead, tf_guarantee_boots/armor/horse | fac_black_khergits | 无 | 注释掉 |
| `undead` | 3 | tf_undead, tf_allways_fall_dead | fac_undeads | 无 | 注释掉 |
| `hell_knight` | 23 | tf_undead, tf_allways_fall_dead, tf_mounted, tf_guarantee_boots/armor/helmet | fac_undeads | 无 | 注释掉 |

### 2.2 亡灵面码

**位置**: [`module_troops.py`](module_system/module_troops.py:233) 第233-234行

```python
undead_face1 = 0x00000000002000000000000000000000
undead_face2 = 0x000000000020010000001fffffffffff
```

这些面码已定义但仅被注释掉的部队引用，实际不生效。

### 2.3 tf_undead 标志

**位置**: [`header_troops.py`](module_system/header_troops.py:12) 第12行

```python
tf_undead = 2
```

标志存在但无任何活跃部队使用它。

---

## 3. 亡灵皮肤 — 注释掉

**位置**: [`module_skins.py`](module_system/module_skins.py:187) 第187-198行

完整的亡灵皮肤定义被 `##` 双井号注释掉：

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

第97行有 `undead_face_keys = []`（空列表），说明皮肤数据从未被填充。

**编译结果**: `skins.txt` 中不包含 undead 皮肤条目。

---

## 4. 部队模板 — 空壳

**位置**: [`module_party_templates.py`](module_system/module_party_templates.py:30) 第30行

```python
("enemy","Enemy",icon_gray_knight,0,fac_undeads,merchant_personality,[]),
```

这是整个模组中唯一引用 `fac_undeads` 的部队模板，但其部队列表为空 `[]`，不会生成任何实际敌人。

**对比 Native 标准**: 模组仅保留63个标准Native部队模板，无任何亡灵层级结构（不像 Solid and Shade 有 Acolytes→Necromancers→Fleshburners 等晋升链）。

---

## 5. 游戏逻辑 — 零引用

对以下6个核心游戏逻辑文件进行了正则搜索（关键词：undead, necro, zombie, skeleton, vampire, ghoul, hell_knight, raise_dead, summon_dead, corpse, reanimat, fac_undeads, tf_undead）：

| 文件 | 搜索结果 |
|------|----------|
| [`module_scripts.py`](module_system/module_scripts.py) | **0 匹配** |
| [`module_game_menus.py`](module_system/module_game_menus.py) | **0 匹配** |
| [`module_dialogs.py`](module_system/module_dialogs.py) | **0 匹配** |
| [`module_triggers.py`](module_system/module_triggers.py) | **0 匹配** |
| `scripts.txt`（编译后） | **0 匹配** |
| `menus.txt`（编译后） | **0 匹配** |
| `simple_triggers.txt`（编译后） | **0 匹配** |

**结论**: 模组中不存在任何死灵法术脚本、亡灵召唤菜单、亡灵对话、或亡灵相关触发器。

---

## 6. 常量 — 未使用

**位置**: [`module_constants.py`](module_system/module_constants.py:1727) 第1727行

```python
num_max_undead_messengers = 20
```

此常量已定义但在整个模组中无任何脚本引用它。

---

## 7. 亡灵主题装备 — 大量存在但作为通用外观

模组从多个素材包导入了大量亡灵/吸血鬼主题装备，但这些装备被分配给**所有正常势力的部队**作为通用装备，而非作为亡灵势力的专属装备。

### 7.1 装备来源汇总

| 素材包 | 前缀 | 装备数量 | 主要类型 |
|--------|------|----------|----------|
| Gothic Hunter/Vampire | `gothic_hv_vampire_*` | ~175件 | 吸血鬼全套装备（盔甲/头盔/手套/护腿/剑/匕首/斧/戟/锤/法杖/盾/马/猎巫人装备） |
| White Linghand Nonhuman | `whn_*` | ~30件 | 骷髅盔甲、亡灵皇冠/头盔、亡灵骑士/马穆鲁克/海盗/散兵盔甲、吸血鬼装备 |
| WSC Town Items | `wsc_*` | ~20件 | 骷髅弓箭手/马、僵尸部件、食尸鬼头、吸血鬼装备、血肉猎犬、亡灵帝国战马 |
| Dazaibian Horror | `dz_*` | ~7件 | 僵尸头×4、僵尸服装、部分感染头 |
| Innsmouth Gear | `inns_pc_necro_*` | 2件 | 死灵链锯×2 |
| BW Steampunk | `bw_sp_necro_*`, `bw_scn_ghoul_*` | 3件 | 死灵法袍×2、食尸鬼身体 |

### 7.2 装备使用模式

吸血鬼装备（特别是 `gothic_hv_vampire_*` 系列）被广泛分配给**所有王国**的部队：

- **Swadia (王国1)**: 领主和骑士使用 `gothic_hv_vampire_shoes`, `gothic_hv_vampire_gauntlets`, `gothic_hv_vampire_suit` 等
- **Vaegirs (王国2)**: 步兵使用 `gothic_hv_vampire_armour`, `gothic_hv_vampire_bardiche`, `gothic_hv_vampire_gauntlets` 等；贵妇使用 `gothic_hv_vampire_evening_armour*` 和 `gothic_hv_vampire_armour*`
- **Khergits (王国3)**: 执法官使用 `gothic_hv_vampire_gauntlets5`, `gothic_hv_hunter_boots`
- **Nords (王国4)**: 狱卒使用 `gothic_hv_vampire_bardiche_dg`
- **NPC/平民**: 酒馆老板、商人、市长普遍穿戴 `gothic_hv_vampire_shoes`

**关键发现**: 这些装备是作为**哥特/维多利亚风格的外观替换**使用的，而非作为亡灵势力的战斗装备。

### 7.3 战斗模板中的引用

**位置**: [`module_mission_templates.py`](module_system/module_mission_templates.py:762)

唯一的战斗逻辑引用是关于吸血鬼戟的装备切换：
- 第762-765行：检测并卸下 `itm_gothic_hv_vampire_bardiche`
- 第1008-1010行：装备 `itm_gothic_hv_vampire_bardiche_dg` 并设为 wielded

这是Depth Guard（深渊卫兵）的双武器切换逻辑，与亡灵系统无关。

---

## 8. 场景道具

**位置**: [`module_scene_props.py`](module_system/module_scene_props.py:623) 和 [`wsc_town_props.py`](module_system/wsc_town_props.py:95)

| 道具ID | 用途 |
|--------|------|
| `spr_skeleton_head` (134) | 骷髅头装饰 |
| `spr_skeleton_bone` (135) | 骷髅骨头装饰 |
| `spr_skeleton_a` (136) | 骷髅装饰 |
| `spr_skeleton_cow` (418) | 牛骨架装饰 |
| `spr_dragon_skeleton` (1832) | 龙骨架装饰 |
| `spr_beam_emitter_vampire` (1781) | 吸血鬼光束发射器（粒子效果） |
| `spr_beam_emitter_dark_wisp` (1780) | 暗影光束发射器（粒子效果） |
| `spr_stench` (1782) | 恶臭效果 |

这些是纯装饰性场景道具，无游戏机制功能。

---

## 9. 与 Solid and Shade 原版对比

| 系统组件 | Solid and Shade | SnS_Gothic_Lab |
|----------|-----------------|----------------|
| 亡灵势力 | 完整的亡灵王国 | `fac_undeads` 空壳，无城镇/城堡 |
| 亡灵部队 | 完整晋升链（Acolyte→Necromancer→Fleshburner等） | 5个部队全部注释掉 |
| 亡灵皮肤 | 活跃 | 注释掉 |
| 死灵法术脚本 | 完整的召唤/复活机制 | 零脚本 |
| 亡灵菜单/对话 | 亡灵相关交互菜单 | 零菜单/对话 |
| 亡灵队伍模板 | 多层级的亡灵巡逻/入侵队伍 | 仅1个空部队列表的"enemy"模板 |
| 特殊地图地点 | bloodfountain, spiritcircle, greenmeteorite等 | 无 |
| 亡灵装备 | 亡灵势力专属 | 作为通用外观分散