# SRML 0.76 RTS NC1.7 — Electrical/Mechanical Devices, Asylum & Gas-Lamp Investigation Report

## Scan Overview

This report documents a deep scan of the SRML 0.76 RTS NC1.7 Mount & Blade: Warband mod across three themes:
1. Electrical and mechanical devices
2. Asylum / sanitarium elements
3. Gas-lamp lighting elements

The scan combines BRF mesh-name extraction, SCO scene text extraction, and pattern searches across `scenes.txt`, `scene_props.txt`, and `strings.txt`.

---

## 1. Electrical & Mechanical Devices

### 1.1 BRF Mesh-Name Analysis

Scanning all 35 BRFs in `Resource/` via `strings` surfaced extensive electrical and mechanical mesh names:

- **`qian_wang_di_dian` Series** (`sbdl_fz.brf`): ~18 variants including `qian_wang_di_dian0`–`10`, `_gong`, `_gong_ji`, `_geng_suei`, `_jiu`.
- **`dian_zi_1-3`** (`sbdl_yuan_chuang_mou_xing.brf`): `dian_zi_1`, `dian_zi_2`, `dian_zi_3`, `dian_zi_1_jiu`, `copy_dian_zi_1`.
- **`shao_dian_1-4`** (`sbdl_cstb.brf`): 4 numbered variants (`1`–`4`).
- **Node / Marker Meshes** (`sbdl_yuan_chuang_mou_xing.brf`, `sbdl_fz.brf`, `sbdl_zhahuo.brf`): `zhuan_xiang_dian`, `ding_wei_dian`, `shua_xing_dian_a`–`d`, `bao_zha_ying_zao_dian`, `miao_zhun_dian`, `di_guo_lian_jia_dian`, `xuan_kuang_ji_dian`.
- **Other Meshes**: `chang_jing_nei_cun_dang_dian`, `bo_chang_jing_nei_cun_dang_dian` (`sbdl_jie_mian.brf`), `jing_kong_ding_dian_nu_tou_kuei` (`sbdl_meshes.brf`), `shan_dian_zi_xie`.

### 1.2 BRF Summary Table

| BRF File | Key Electrical Meshes | Count |
|----------|-------------|------|
| `sbdl_fz.brf` | `qian_wang_di_dian` (0–10 + variants), `miao_zhun_dian`, `di_guo_lian_jia_dian`, `xuan_kuang_ji_dian` | Multiple |
| `sbdl_yuan_chuang_mou_xing.brf` | `dian_zi_1-3`, `zhuan_xiang_dian`, `ding_wei_dian`, `shua_xing_dian_a-c`, `bao_zha_ying_zao_dian` | 7 |
| `sbdl_cstb.brf` | `shao_dian_1-4` | 4 |
| `sbdl_jie_mian.brf` | `chang_jing_nei_cun_dang_dian`, `bo_chang_jing_nei_cun_dang_dian` | 2 |
| `sbdl_meshes.brf` | `jing_kong_ding_dian_nu_tou_kuei` | 1 |
| `sbdl_zhahuo.brf` | `zhuan_xiang_dian`, `ding_wei_dian`, `shua_xing_dian_a-d`, `bao_zha_ying_zao_dian`, `shua_reng_dian`, `shua_shang_fcan_dian` | 6 |

### 1.3 Key Findings

1. **Naming pattern**: Most electrical/node meshes use `dian`, `qi`, or `shua` roots.
2. **High variant density**: `qian_wang_di_dian` alone spans 18+ variants.
3. **Cross-BRF reuse**: Distributed across 6+ BRF files for field, town, and camp scenes.

---

## 2. Asylum / Sanitarium Elements

### 2.1 SCO Scene Analysis

Scanning 48+ SCO files in `SceneObj/` via `strings` identified `spr_ke_wa_kuang_si` across 15+ scenes:
- `scn_dxkd_kd.sco`, `scn_dxkd_wj.sco`
- `scn_fu_ke_si_qun_dao.sco`
- `scn_ju_dian_14.sco`
- `scn_ks.sco`, `scn_ks1.sco`
- `scn_xiang_dun_zhan_you_tuan.sco`
- `scn_zi_yuan_dian_3.sco`, `_9`, `_10`, `_16`, `_17`, `_18`, `_19`, `_22`

### 2.2 Bed & Rest Props

- `spr_bed_d`, `spr_bed_a`, `spr_bed_e` (castles & prisons)
- `spr_dungeon_bed_a` (dungeon bed)

### 2.3 Key Scene Associations

- `scn_bing_yuan_lei_sou_ju_ji_chu`
- `scn_dxkd_*`
- `scn_zi_yuan_dian_*`

---

## 3. Gas-Lamp Lighting Elements

### 3.1 SCO Scene Analysis

- **`spr_lamp_a` & `spr_lamp_b`**: Found in `scn_castle_10_exterior/interior.sco`, `scn_castle_11_exterior/interior.sco`, `scn_castle_12_exterior.sco`, and multiple `scn_zi_yuan_dian_*` scenes.
- **Light sources**: `spr_light_10`, `spr_light_night` (nearly all `scn_zi_yuan_dian_*` scenes), `spr_light_red` (`scn_zi_yuan_dian_8.sco`, `scn_zi_yuan_dian_24.sco`).

### 3.2 BRF Mesh Analysis

- `lamp_a.23`, `lamp_a.24`, `lamp_b.23`, `lamp_b.24` (`sbdl_meshes.brf`)
- `xin_potlamp`, `bandeng`, `xiao_mu_deng`, `xiao_ban_deng` (`sbdl_jie_mian.brf`)
- `deng_ji_xing_1-4`, `yuan_da_deng_ji_xing_1-4` (`sbdl_cstb.brf`)

---

## 4. Search Methodology

1. **BRF scan**: `tools/scan_srml_brf.py` (`parse_brf(path, wanted=None)`) plus `strings` across all 35 BRFs.
2. **SCO scan**: `strings` extraction across 48+ binary SCO files using keywords `dian`, `electric`, `mechan`, `asylum`, `mad`, `gas`, `lamp`, `light`, `steam`, `feng_ren`, `kuang`, `ji_qi`, `gear`.
3. **Text scan**: `grep -inE` on `scenes.txt`, `scene_props.txt`, and `strings.txt`, cross-validated with `sort | uniq -c`.

---

## 5. Conclusion

1. **Electrical/mechanical**: Extensive mesh families (`qian_wang_di_dian` with 18+ variants, `dian_zi_1-3`, `shao_dian_1-4`) across multiple BRFs.
2. **Asylum/sanitarium**: `spr_ke_wa_kuang_si` appears in 15+ scenes (primarily `zi_yuan_dian_*`), paired with bed/dungeon props.
3. **Gas-lamp lighting**: `spr_lamp_a/b`, `spr_light_10/night/red`, and BRF lamp variants (`lamp_a/b.23/24`, `deng_ji_xing_1-4`) anchor castle and nocturnal lighting.
4. **Cohesive atmosphere**: Together these three themes establish the mod's distinctive steampunk/fantasy visual identity.

---
*Generated: 2024*
*Scope: SRML 0.76 RTS NC1.7 (Mount & Blade: Warband)*
*Method: BRF mesh analysis, SCO `strings` extraction, and `.txt` pattern search*
