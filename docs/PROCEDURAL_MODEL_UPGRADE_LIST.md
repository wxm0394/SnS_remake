# Procedural Model Upgrade Backlog

> **Standing Policy (Locked 2026-11-25)**: For all future buildings, props, trade goods, and scene objects, **whenever an equivalent asset can be borrowed, ported, disassembled, or retextured from external mods, hand-coded procedural geometry is strictly prohibited**. Dedicated high-poly Blender sculpting + Cycles baking is only permitted when no comparable archetype exists anywhere in the modding ecosystem (e.g., the dissected sperm whale).

---

## 1. K1 Four-City Procedural Scene Props (Keep for Now; Replace Item by Item When Suitable External Models Become Available)

### 1. Toledo (`town_6` / `Resource/k1_toledo_landmarks_geo.brf`)
Generator script: `tools/build_toledo_landmarks.py`

| Scene Prop ID | Current Approach | Scene | Future Replacement Direction |
|---|---|---|---|
| `spr_k1h_toledo_alcazar` | `ArchMesh` procedural square fortress with four corner towers | `scn_town_6_center` | Assemble from external Renaissance/Iberian large stone palace-fortress kits |
| `spr_k1h_toledo_cathedral` | `ArchMesh` procedural Gothic bell-tower cathedral | `scn_town_6_center` | Borrow external standalone Gothic cathedral / tall bell tower (avoid Bamberg-dedicated `ewropa_gothic_cathedral`) |
| `spr_k1h_toledo_tribunal` | Procedural granite tribunal dais + green cross + candles | `scn_town_6_center` | Keep stone steps or swap in external stone altar / pulpit |
| `spr_k1h_toledo_tribunal_stands` | Procedural wooden tiered spectator stands | `scn_town_6_center` | Borrow arena / grandstand wooden bleachers |
| `spr_k1h_toledo_quemadero_base` | Procedural granite stake-burning base (upper pyre & victim already swapped to SnS Bucharest originals) | `scn_town_6_center` | Borrow high-detail masonry platform |
| `spr_k1h_toledo_grand_stairs` | Procedural grand stone stairs | `scn_town_6_center` | Borrow Native/external wide stone staircase kits |
| `spr_k1h_toledo_iron_green_cross` | Procedural wrought-iron green cross | `scn_town_6_center` | Borrow external metal religious cross with green-painted retexture |

*(Note: `spr_k1h_toledo_prophet_statue` and `spr_k1h_toledo_pyre_heretic` are ported external statue / SnS Bucharest stake assets, not hand-coded geometry.)*

### 2. La Salle Fortress (`town_4` / `Resource/k1_lasalle_geo.brf`)
Generator script: `tools/build_k1_lasalle_assets.py`

| Scene Prop ID | Current Approach | Scene | Future Replacement Direction |
|---|---|---|---|
| `spr_k1l_execution_wall` | Procedural bullet-pocked execution masonry wall | `scn_town_4_center` | Borrow external battle-damaged stone wall segment with bullet-hole/blood decals |
| `spr_k1l_goya_lantern` | Procedural Goya-style floor wooden-frame lantern | `scn_town_4_center` | Borrow 18th–19th century storm lantern / military square lantern |

*(Note: `spr_k1l_french_barracks` is borrowed from Sayazn `1792_building_b`, and `spr_k1l_cannon_12lb`/`6lb`/`fortress_cannon` are borrowed from external artillery models.)*

### 3. Itras (`town_7` / `Resource/k1_itras_geo.brf`)
Generator script: `tools/build_k1_itras_assets.py`

| Scene Prop ID | Current Approach | Scene | Future Replacement Direction |
|---|---|---|---|
| `spr_k1i_bridge_parapet` | Procedural stone bridge parapet & saint pedestal | `scn_town_7_center` | Borrow Native/external stone plinth or bridge pier |
| `spr_k1i_via_crucis_shrine` | Procedural Stations of the Cross stone shrine | `scn_town_7_center` | Borrow external wayside shrine / relief niche |
| `spr_k1i_penance_cross` | Procedural wooden penance cross | `scn_town_7_center` | Borrow external wooden cross model |
| `spr_k1i_plague_bed` | Procedural cloister wooden sickbed | `scn_town_7_center` | Borrow external hospital/monastery bed with bedding |

*(Note: `spr_k1i_bishop_keep`, `spr_k1i_bishop_tower`, and `spr_k1i_julius_cloister` are retextured assemblies of Native castle/monastery pieces; all 5 bridge saint statues `spr_k1i_saint_*` are borrowed from external statue models.)*

### 4. Bamberg (`town_16` / `Resource/k1_bamberg_geo.brf`)
Generator script: `tools/build_k1_bamberg_assets.py`

| Scene Prop ID | Current Approach | Scene | Future Replacement Direction |
|---|---|---|---|
| `spr_k1b_bridge_town_hall` | Procedural timber-framed bridge town hall (`Altes Rathaus`) | `scn_town_16_center` | Assemble from WSC/Central European half-timbered buildings + bridge arch base |
| `spr_k1b_little_venice_house` | Procedural Little Venice waterfront half-timbered house | `scn_town_16_center` | Borrow external Central European half-timbered house |
| `spr_k1b_drudenhaus` | Procedural witch prison (`Drudenhaus`) stone facade | `scn_town_16_center` | Borrow external symmetrical Renaissance stone civic hall |
| `spr_k1b_gutenberg_press` | Procedural Gutenberg wooden screw printing press | `scn_town_16_center` | Borrow printing press from Nova Aetas or other Renaissance mods |
| `spr_k1b_interrogation_table` | Procedural interrogation table & ledger desk | `scn_town_16_center` | Assemble from external desk + ledger props |

*(Note: `spr_k1b_four_tower_cathedral` is adapted from `ewropa_gothic_cathedral` with added twin eastern towers, and `spr_k1b_lady_justice` combines `statue_female_marble` with scales and sword.)*

---

## 2. Custom Trade Goods Models Registry (`Resource/aidenn_trade_goods_geo.brf`)
Generator script: `tools/build_aidenn_goods_models.py`

| Item ID | Mesh Name | Notes |
|---|---|---|
| `itm_saltpeter` | `aidenn_good_saltpeter` | Open wooden barrel filled with pale grey potassium nitrate crystal clusters (v2 rework passed) |
| `itm_clockwork_parts` | `aidenn_good_clockwork_parts` | Wooden box of brass gears + blued-steel mainspring coils (v2 rework passed) |
| `itm_baleen` | `aidenn_good_baleen` | 6 dark-brown flat baleen plates + DXT5 bristle fringes (v2 rework passed) |
| `itm_silk` | `aidenn_good_silk` | Crimson damask brocade silk roll |
| `itm_paper` | `aidenn_good_paper` | Hemp-cord cross-tied handmade rag paper ream |

*(All other new trade goods—gunpowder kegs, tobacco crates, branded blubber barrels, copper ingots, coal sacks, kerosene drums, etc.—use external HD mod assets or retextured Native meshes.)*
