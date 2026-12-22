# 图尔加（Tulga）攻城 P2.7.x 优化归档与遗留问题清单

- **归档日期**：2026-12-22
- **分支**：`feat/tulga-p2-7-east-descend-windmill-gap-ep41`（归档基线提交 `8c60424`，父基线 `main` `06a959b` / `3bc0721`）
- **状态**：**暂停归档**（未合并至 `main`）。离线编译与自动化单元测试全部通过，但实机测试确认本轮核心问题无实质改善，待后续结合游戏内实测轨迹采集或更强定位能力重新启动。

---

## 1. 本分支中已实机确认有效的部分（可单独 cherry-pick 复用）

| 提交 | 内容 | 实机状态 |
|---|---|---|
| `5a3869b` | 风车顶 EP 46 由 3 人缩减为 1 名全军评分最高未骑乘 `grc_archers` 射手（最外侧射位 `184.55, 135.80, 28.35`） | **已通过实机验证** |
| P2.6.5（已合入 `main`） | 西侧 40° 攻城梯（`#419`）与内侧台阶（`#53`） | 城内混战与攻方上楼清剿改善 |
| `fde354b` / `a02c3e0` | 东梯 AI-Mesh 3 段细分（`34.02°–35.83°`）及东梯下行状态机 | 正常情况下攻方可主动沿东梯下楼，但遇死角残军时仍会隔木空砍 |

---

## 2. 实机未解决的核心遗留问题

### 问题 1：西侧木栅栏豁口守军仍漏出到栅栏外崖边
- **已尝试但实机无效的方案**：
  1. 在 `#37 -> #13 -> 城门楼西南角` 放置 2 道 `spr_ai_limiter_4m`（`#420`, `#421`）；
  2. 在 `module_scripts.py` 中收紧 `fort_south_min_y` 曲线并在 `X=176.2..181.2m` 改为连续线性过渡；
  3. 对 `scn_town_10_walls.sco` 与 `scn_qb_narra_goldrush_siege.sco` 先后切除 32 个外侧重心面 + 4 个 2D 折线相交面（`8162, 6465, 3929, 8216`）+ 2 个 `#35` 西端外崖面（离线 592 点外偏采样与 9 点两端绕行探测均为 `0`）。
- **未定位的根因盲区**：
  - 离线 AI-Mesh 拓扑已断开且外侧不可达，但实机守军依然漏出。说明问题可能来自以下离线无法观察的因素：
    - Warband 引擎中实体木栅栏 `spr_siege_wall_a`（`#35, #36, #37, #13`）的 **BRF 物理碰撞体（`bo_*`）之间存在物理缝隙**，守军在交战推挤或原生 Stand Ground 站位微调时直接被挤出实体墙，而非仅沿 AI-Mesh 寻路走出；
    - 漏出位置可能不在 `#35–#13` 假设段内，或涉及另一侧未覆盖的栅栏/地形交界处；
    - `fort_south_min_y` 触发回防的 `TULGA_MOVE_RETURNING` 在 Agent 已被物理挤落到栅栏外侧低坡后，反而可能使其顶着栅栏外墙原地卡死。

### 问题 2：城门楼 / 东梯附近死角残军导致攻防隔木空砍
- **已尝试但实机无效的方案**：
  1. 东梯 AI-Mesh 3 段细分 + 扩大 2F 下行触发盒 + 增加内院交接路点 `(179.0, 178.5, 19.9)`；
  2. 隔离 `gh_courtyard_def` 与 EP 41、限制全局 14 人上限；
  3. 切除东梯与城门楼正下方 7 个低层 AI-Mesh 面（`1267, 4018, 4020, 4021, 4022, 5614, 5615`）。
- **未定位的根因盲区**：
  - 攻防双方依然在木墙/楼梯死角处隔着木结构相互挥砍或射击，未进入有效绕行接敌路径；
  - 仅靠离线按坐标框切除低层面，无法验证游戏内残军**实际站立的精确 `(X, Y, Z)` 坐标与所踩物理碰撞面**（例如门楼木梁、台阶侧沿、门洞边缘等 `scene_prop` 碰撞体，这些位置即使没有 AI-Mesh，Agent 在被推挤或出生/回退时仍可落脚）。

### 问题 3：桥头—炮楼女墙射手驻防与 EP 41 实机表现未达预期
- **已尝试的改动**：
  - 提升 `wall_min` 至 9、优先填满 EP 41（5/5）并开启 `scripted_destination` 贴墙驻守；
  - 移除 `initial_deploy` 与 `defender_guard_tick` 中重复的 `204°` 旋转（修复 `408°≡48°` 二次旋转 Bug）；
  - 增加作弊模式 `[图尔加EP41遥测]`（输出实派数与引擎 `position_has_line_of_sight_to_position` 对沙龙 A/B 通视数）。
- **遗留问题**：
  - 实机仍反馈女墙缺人/未形成有效压制；
  - 需实机确认两件事：① 东侧 EP 41（高桥东侧至东炮楼 EP 47）5 个槽位在游戏内是否真实有人站位且未被木墙/炮楼遮挡射界；② 西侧高桥头至西炮楼 EP 48 之间那段尖顶木栅栏女墙是否也需要新增独立驻防槽位（当前 5 段女墙 EP 40/42/43/44/41 分布与玩家视角期望的对应关系尚未在游戏内逐点核对）。

### 问题 4：无步兵时骑兵自动下马补防桥头（EP 43）
- **已尝试的改动**：
  - 在 `tulga_town10_initial_deploy` 中新增 `:diag_mounted_cav` 统计，当初始下马近战 `< 8` 且 `:diag_mounted_cav > 0` 时，一次性下发 `team_give_order(..., grc_cavalry, mordr_dismount)` 并置 `$g_tulga_auto_cav_dismount_active = 1`；
  - 在 `tulga_town10_defender_guard_tick` 中放行系统自动下马状态下的 `player_override` 判定，交由 P2.5.3-B 动态补位把下马骑兵调往桥头 EP 43。
- **遗留问题**：
  - 实机尚未观察到稳定、即时的骑兵下马接管桥头效果；
  - 需核查：① 自定义战斗（`scn_qb_narra_goldrush_siege`）与战役攻城（`scn_town_10_walls`）下骑兵实际编组（`agent_get_class` 是否确为 `grc_cavalry` 还是自定义编组/下马步战状态）；② 开局 1 秒内下发 `mordr_dismount` 后，骑兵在内院拥挤环境下实际完成下马并脱离 `busy/scripted` 进入 `TULGA_MOVE_IDLE` 的耗时与拒收原因。

---

## 3. 给后续重启优化的方法论警示

1. **不要再仅凭离线 Python 几何审计迭代 `.sco`**：
   - 本轮离线审计全部绿灯（`134/134` 连通、`592/592` 密集外偏采样 0 命中、`111/111` pytest 通过），但实机依然无改善。
   - 根本原因是离线 `.sco` 解析看不到 Warband 运行时的 **3D BRF 碰撞体穿插/滑落、Agent 群体推挤、实际 `scene_prop` 视觉遮挡与原生引擎寻路细节**。
2. **重启时的第一步必须是“实机抓证”而非直接改代码**：
   - 在作弊模式下用热键/周期日志导出异常 Agent 的实时轨迹：`agent_id`, `troop_id`, `class`, `horse`, `post_role`, `move_state`, `pos(x,y,z)`, `target_pos(x,y,z)`；
   - 拿到**漏出守军跨越木栅栏前后的连续坐标**、**死角空砍双方精确坐标**、**EP 41 实测通视日志**、**桥头补位拒收统计**后，再在 Warband Scene Editor 中对照物理碰撞体与 AI-Mesh 逐点修复。

---

## 4. 归档文件快照（`8c60424`）

- `SceneObj/scn_town_10_walls.sco`：`4653e5ddcde1b936d34a8087bf50bb325aadc4690584c526905d698226507794`（422 物件，5,593 顶点，14,915 边，9,326 面）
- `SceneObj/scn_qb_narra_goldrush_siege.sco`：`6a9652c058f4d1d40d14e7bdd3d6252f8d4b4d1115cf79de757830404ee120f9`（与上方 AI-Mesh 字节级同步）
- 相关脚本与审计文件：
  - `module_system/module_scripts.py`
  - `tools/inject_tulga_west_gatehouse_ladder.py`
  - `tools/audit_tulga_fort_boundary.py`
  - `docs/tulga_west_ladder_audit.json`
  - `docs/tulga_fort_boundary_audit.json`
  - `tests/test_tulga_multinode_garrison.py`
