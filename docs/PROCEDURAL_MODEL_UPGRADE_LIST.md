# 自建程序化模型待升级清单 (Procedural Model Upgrade Backlog)

> **常驻准则（2026-11-25 锁定）**：后续一切建筑、器物、商品与场景道具，**凡能从外部 Mod 借用、移植、拆件或换贴图拼装的，一律禁止自行手写几何建模**；仅在全模组生态确实不存在同类原型时（如解剖抹香鲸）才允许使用 Blender 高精度雕刻 + Cycles 烘焙流程专门制作。

---

## 一、K1 四城程序化场景道具（暂不返工，后续有合适外部模型时逐项替换）

### 1. 托莱多 (`town_6` / `Resource/k1_toledo_landmarks_geo.brf`)
生成脚本：`tools/build_toledo_landmarks.py`

| Scene Prop ID | 当前做法 | 所在场景 | 后续替换方向 |
|---|---|---|---|
| `spr_k1h_toledo_alcazar` | `ArchMesh` 程序化拼装方堡四隅塔 | `scn_town_6_center` | 借用外部文艺复兴/伊比利亚大型石质宫殿要塞组件拼装 |
| `spr_k1h_toledo_cathedral` | `ArchMesh` 程序化哥特钟塔主教堂 | `scn_town_6_center` | 借用外部独立哥特教堂/高钟楼模型（避开班贝格专用 `ewropa_gothic_cathedral`） |
| `spr_k1h_toledo_tribunal` | 程序化花岗岩审判台 + 绿十字 + 蜡烛 | `scn_town_6_center` | 保留石阶基座或换外部石质祭坛/讲坛模型 |
| `spr_k1h_toledo_tribunal_stands` | 程序化木质阶梯看台 | `scn_town_6_center` | 借用竞技场/看台木阶模型 |
| `spr_k1h_toledo_quemadero_base` | 程序化花岗岩火刑台基座（上部柴堆与受刑者已换用 SnS 布加勒斯特原件） | `scn_town_6_center` | 借用高细节石砌台座模型 |
| `spr_k1h_toledo_grand_stairs` | 程序化大石阶 | `scn_town_6_center` | 借用原版/外部宽幅石阶组件 |
| `spr_k1h_toledo_iron_green_cross` | 程序化锻铁绿十字 | `scn_town_6_center` | 借用外部宗教十字架金属件换绿漆贴图 |

*(注：`spr_k1h_toledo_prophet_statue` 与 `spr_k1h_toledo_pyre_heretic` 为外部雕像/SnS 布加勒斯特火刑柱移植件，非手写建模。)*

### 2. 拉萨尔堡 (`town_4` / `Resource/k1_lasalle_geo.brf`)
生成脚本：`tools/build_k1_lasalle_assets.py`

| Scene Prop ID | 当前做法 | 所在场景 | 后续替换方向 |
|---|---|---|---|
| `spr_k1l_execution_wall` | 程序化弹孔处决砖石墙 | `scn_town_4_center` | 借用外部战损石墙段叠加弹孔/血迹贴图 |
| `spr_k1l_goya_lantern` | 程序化戈雅式落地木框提灯 | `scn_town_4_center` | 借用 18–19 世纪马灯/军营方提灯模型 |

*(注：`spr_k1l_french_barracks` 借自 Sayazn `1792_building_b`，`spr_k1l_cannon_12lb`/`6lb`/`fortress_cannon` 借自外部火炮模型，非手写建模。)*

### 3. 伊特拉斯 (`town_7` / `Resource/k1_itras_geo.brf`)
生成脚本：`tools/build_k1_itras_assets.py`

| Scene Prop ID | 当前做法 | 所在场景 | 后续替换方向 |
|---|---|---|---|
| `spr_k1i_bridge_parapet` | 程序化石桥圣人像基座垛口 | `scn_town_7_center` | 借用原版/外部石质柱础或桥栏墩 |
| `spr_k1i_via_crucis_shrine` | 程序化苦路石龛（Stations of the Cross） | `scn_town_7_center` | 借用外部路边圣龛/墓碑浮雕石龛模型 |
| `spr_k1i_penance_cross` | 程序化苦路木十字架 | `scn_town_7_center` | 借用外部木十字架模型 |
| `spr_k1i_plague_bed` | 程序化回廊木病床 | `scn_town_7_center` | 借用外部医院/修道院床铺带被褥模型 |

*(注：`spr_k1i_bishop_keep`、`spr_k1i_bishop_tower`、`spr_k1i_julius_cloister` 为原版城堡/修道院组件重贴图拼装；5 尊桥上圣人像 `spr_k1i_saint_*` 全数借自外部雕像模型。)*

### 4. 班贝格 (`town_16` / `Resource/k1_bamberg_geo.brf`)
生成脚本：`tools/build_k1_bamberg_assets.py`

| Scene Prop ID | 当前做法 | 所在场景 | 后续替换方向 |
|---|---|---|---|
| `spr_k1b_bridge_town_hall` | 程序化桥上桁架市政厅 (`Altes Rathaus`) | `scn_town_16_center` | 借用 WSC/中欧半木结构楼房 + 桥拱底座拼装 |
| `spr_k1b_little_venice_house` | 程序化小威尼斯临水木筋渔屋 | `scn_town_16_center` | 借用外部中欧半木结构民居模型 |
| `spr_k1b_drudenhaus` | 程序化女巫监狱 (`Drudenhaus`) 正立面石楼 | `scn_town_16_center` | 借用外部文艺复兴严整开窗石砌官署模型 |
| `spr_k1b_gutenberg_press` | 程序化古腾堡木螺杆印刷机 | `scn_town_16_center` | 借用 Nova Aetas 等文艺复兴模组印刷机模型 |
| `spr_k1b_interrogation_table` | 程序化审讯长桌与文书台 | `scn_town_16_center` | 借用外部书桌 + 账册散件拼装 |

*(注：`spr_k1b_four_tower_cathedral` 借自 `ewropa_gothic_cathedral` 增配双东塔，`spr_k1b_lady_justice` 借自 `statue_female_marble` 组合天平长剑，非纯手写建筑。)*

---

## 二、自建贸易商品模型备案 (`Resource/aidenn_trade_goods_geo.brf`)
生成脚本：`tools/build_aidenn_goods_models.py`

| Item ID | Mesh 名称 | 备注 |
|---|---|---|
| `itm_saltpeter` | `aidenn_good_saltpeter` | 敞口木桶盛灰白硝酸钾晶簇（已通过 v2 返工） |
| `itm_clockwork_parts` | `aidenn_good_clockwork_parts` | 木匣黄铜齿轮组 + 蓝钢发条卷簧（已通过 v2 返工） |
| `itm_baleen` | `aidenn_good_baleen` | 6 片黑褐扁长角质鲸须板 + DXT5 毛刷须缘（已通过 v2 返工） |
| `itm_silk` | `aidenn_good_silk` | 绯红暗纹织锦绸缎卷 |
| `itm_paper` | `aidenn_good_paper` | 麻绳十字捆扎手工棉麻纸令 |

*(其余新增商品如火药桶、烟草箱、鲸脂烙印桶、铜锭、煤袋、煤油桶等均已采用外部高清模组原件或原版重贴图。)*
