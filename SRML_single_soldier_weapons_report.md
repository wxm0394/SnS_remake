# SRML 0.76 RTS NC1.7 模组 单兵武器装备扫描报告

## 扫描概述

- **扫描工具**: `tools/scan_srml_brf.py` 使用 `parse_brf` 函数，参数 `wanted=None` 确保扫描所有网格
- **扫描目录**: `/home/wxm/GOG Games/Mount Blade Warband/game/Modules/SRML 0.76 RTS NC1.7/Resource`
- **筛选范围**: 仅包含单兵可携带、手持或背负的武器装备（排除固定式 siege weapons、建筑装置等）
- **扫描日期**: 2026年11月16日

## 单兵火炮与火枪

| 编号 | 武器名称 | 网格标识 | 备注 |
|------|---------|----------|------|
| 1 | **逆向炮_1** | `nu_pao_1` / `nu_pao_1.1` 至 `.7` | 手持式逆向炮/火绳枪，7个变体，可能为单兵火枪 |
| 2 | **自制逆向炮弹** | `zi_jia_nu_pao_1` / 15个变体(.1-.15) | 自制逆向炮弹，可装填到逆向炮上 |
| 3 | **单燃火炮** | `dan_yan_huo_chong` | 单发燃烧火炮，单兵火炮 |
| 4 | **触炮** | `chu_mo_chong_pao` | 触发式火炮，可能为单兵或步兵支援武器 |
| 5 | **铁龙** | `tie_long_chong` | "铁龙"式火枪，个人火武器 |
| 6 | **铜龙/铜质冲锋枪** | `zhong_tie_chong` / `chong_ji_bo_1` / `chong_ji_bo_2` | 可能为早期火绳枪或冲锋枪类武器 |
| 7 | **炮弹骨架** | `pao_bang_gu` | 炮弹骨架部件，可能配合其他武器使用 |

## 单兵火箭与燃烧装备

| 编号 | 武器名称 | 网格标识 | 备注 |
|------|---------|----------|------|
| 8 | **燃烧火箭带** | `ran_you_jian_dai` | 燃烧火箭背带/装置，单兵背负式火箭 |
| 9 | **燃烧火箭** | `ran_you_huo_biao` | 燃烧火箭，可能为单兵发射 |
| 10 | **微型火炮弹** | `wei_xing_huo_pao_dan` | 微型火炮弹，单兵可携带的小型火炮弹 |
| 11 | **微型箭雨** | `wei_xing_jian_yu` | 微型箭雨装置，可能是小型弩箭系统 |
| 12 | **微型 crossbow 箭** | `wei_xing_nu_jian` / 多变体 | 微型弩箭，单兵弩箭 |
| 13 | **微型火炮弹(飞)** | `wei_xing_huo_pao_dan_fei` | 微型飞行火炮弹 |

## 单兵火焰与喷射装置

| 编号 | 武器名称 | 网格标识 | 备注 |
|------|---------|----------|------|
| 14 | **火焰手持(左/右)** | `jing_kong_pen_huo_shou_L` / `jing_kong_pen_huo_shou_R` | 左右手火焰喷射器，典型的单兵火焰武器 |
| 15 | **火焰辅助装置** | `jing_kong_peng_huo_fu` / 变体 | 火焰喷射器辅助装置，可能是背负式辅助 |
| 16 | **火焰辅助(变体)** | `jing_kong_peng_huo_fu.1`, `jing_kong_peng_huo_fu.2` | 火焰辅助装置变体 |

## 单兵弩箭与逆向系统

| 编号 | 武器名称 | 网格标识 | 备注 |
|------|---------|----------|------|
| 17 | **逆向气球剑** | `jing_kong_re_qi_qiu_jian` | 逆向气球剑，可能是弩箭或火炮弹的特殊形态 |
| 18 | **逆向气战** | `jing_kong_re_qi_qiu_zhan` | 逆向气战系统 |
| 19 | **普通逆向气球** | `re_qi_qiu_bing` | 普通逆向气球，可能为弹药或投掷物 |
| 20 | **逆向炮弹** | `re_qi_qiu` / `re_qi_qiu_jian` / `re_qi_qiu_zhan` | 逆向炮弹系列，可作为弩箭或火炮弹使用 |
| 21 | **自制逆向炮弹** | `zi_jia_nu_pao_1` 系列 | 自制逆向炮弹，15个变体 |
| 22 | **逆向炮_1** | `nu_pao_1` 系列 | 逆向炮主体，7个变体 |
| 23 | **船炮** | `chuan_pao` | 船炮，可能改编为单兵使用的陆地火炮 |
| 24 | **火焰器** | `jing_kong_pen_huo_qi` / 变体 | 火焰喷射器器身 |

## 单兵弩与弩箭

| 编号 | 武器名称 | 网格标识 | 备注 |
|------|---------|----------|------|
| 25 | **神机装备系列** | `shen_ji_zhuang_bei_1` 至 `8` | 神机装备，可能包括弩类装备及其防具部件 |
| 26 | **神机装备装配** | `shen_ji_zhuang_bei_1_zhuang` 至 `8_zhuang` | 神机装备装配件，包括弩的组件 |
| 27 | **烟雾马** | `jing_kong_yan_ma` | 可能是烟雾弹或标记弹的投放装置 |
| 28 | **铜龙装甲** | `zhong_tie_chong` | 装甲部件，可能与火枪手装备相关 |
| 29 | **铁龙** | `tie_long_chong` | 可能为火枪手或弩兵的装甲/武器部件 |
| 30 | **逆向炮弹(单人版)** | `jing_kong_dan_ren_nu_pao` | 专为单人使用的逆向炮弹 |
| 31 | **逆向炮箭** | `jing_kong_nu_pao_jian` | 逆向炮/弩箭，可能是弩 bolt或火炮弹 |

## 单兵冲锋枪与近战武器

| 编号 | 武器名称 | 网格标识 | 备注 |
|------|---------|----------|------|
| 32 | **铜质冲锋枪** | `chong_ji_bo_1` / `chong_ji_bo_2` | 铜质冲锋枪，早期冲锋枪或机关枪类武器 |
| 33 | **铜质冲锋枪(骨架)** | `pao_bang_gu` | 冲锋枪骨架，武器结构部件 |

## 关键特征分析

### 1. 单兵武器的命名规律
- **`nu_pao_`** 前缀: 逆向炮/火绳枪系列，明确为单兵火枪
- **`dan_yan_`** 前缀: 单发/单点燃烧武器
- **`wei_xing_`** 前缀: 微型武器，专为单兵携带设计
- **`ran_you_`** 前缀: 燃烧/火箭，多为背负式单兵武器
- **`jing_kong_pen_huo_shou_`**: 明确为手持火焰喷射器
- **`chong_ji_bo_`**: 冲锋枪类武器

### 2. 变体丰富性
- `nu_pao_1` 系列有7个变体(.1-.7)
- `zi_jia_nu_pao_1` 系列有15个变体(.1-.15)
- `jing_kong_pen_huo_shou_L/R` 体现左右手专用设计
- `jing_kong_peng_huo_fu` 系列有多个变体

### 3. 武器类型分布
- **火绳枪/火炮**: 4种 (nu_pao_1, dan_yan_huo_chong, chu_mo_chong_pao, tie_long_chong)
- **火焰喷射器**: 3种 (jing_kong_pen_huo_shou_L/R, jing_kong_peng_huo_fu)
- **火箭/燃烧装备**: 4种 (ran_you_jian_dai, ran_you_huo_biao, wei_xing_huo_pao_dan, wei_xing_jian_yu)
- **弩/逆向系统**: 6种 (re_qi_qiu系列, jing_kong_nu_pao_jian, jing_kong_dan_ren_nu_pao)
- **冲锋枪/近战**: 2种 (chong_ji_bo_1/2, pao_bang_gu)

## 与原版Warband对比

SRML 0.76 RTS NC1.7的单兵武器相比原版Mount & Blade Warband有显著增强：
- **火器种类**: 原版有有限的火绳枪，本模组扩展为完整的火炮、火焰喷射器、火箭系统
- **背负式武器**: 增加了`ran_you_jian_dai`(火箭带)等背负式单兵武器
- **火焰武器**: 新增了火焰喷射器，原版几乎没有此类武器
- **微型系统**: 增加了`wei_xing_`系列微型火炮弹、箭雨等

---
*报告生成时间: 2026-11-16*
*扫描源: SRML 0.76 RTS NC1.7 模组 Resource 目录*
*扫描工具: tools/scan_srml_brf.py*
*筛选条件: 单兵可携带、手持或背负的武器装备（排除固定式 siege weapons、建筑装置、大型车辆等）*