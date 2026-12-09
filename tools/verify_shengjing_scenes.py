#!/usr/bin/env python3
"""
Verify which Shengjing (圣京/净空/空域/蒸汽) faction scenes actually contain
3D models (scene props) in the SnS_remake SceneObj/*.sco files.

Parses each .sco binary and counts spr_jing_kong_*, spr_da_yan_*, spr_ju_qing_*
props to confirm the 3D models are really placed in the scene.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from audit_siege_sco import parse_sco_bytes

LAB_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCO_DIR = os.path.join(LAB_DIR, "SceneObj")

# Shengjing-related scene names (from SRML_SHOWCASE_CATALOG + investigation report)
# Using the base .sco filenames (without .orig_pre_srml suffix)
SHENGJING_SCENES = [
    # Category 1: Steam, Chimneys, Airships & Rail
    "scn_wai_zhi_di_tu_1.sco",
    "scn_jing_kong_xuan_chuan.sco",
    "scn_kai_ju_guo_chang.sco",
    "scn_ge_cao_wu_shuang7.sco",
    "scn_ge_cao_wu_shuang8.sco",
    "scn_ge_cao_wu_shuang1.sco",
    "scn_ge_cao_wu_shuang2.sco",
    "scn_ge_cao_wu_shuang6.sco",
    "scn_ju_qing_2.sco",
    # Category 4: Story, Cathedrals & Exploration
    "scn_ju_qing_1.sco",
    "scn_ju_qing_3.sco",
    "scn_jingkongjudian.sco",
    "scn_jing_kong_ru_qing.sco",
    "scn_jing_kong_yao_sai.sco",
    "scn_hai_dao_yao_sai.sco",
    # Category 3: Industrial Ports & Naval Docks
    "scn_gang_kou_1.sco",
    "scn_gang_kou_2.sco",
    "scn_gang_kou_3.sco",
    "scn_xiao_gang_kou_1.sco",
    "scn_xiao_gang_kou_2.sco",
    "scn_xiao_gang_kou_3.sco",
    "scn_xiao_gang_kou_4.sco",
    "scn_xiao_gang_kou_6.sco",
    "scn_xiao_gang_kou_11.sco",
    # Category 2: Mines, Quarries & Resource Points
    "scn_zi_yuan_dian_1.sco",
    "scn_zi_yuan_dian_2.sco",
    "scn_zi_yuan_dian_3.sco",
    "scn_zi_yuan_dian_4.sco",
    "scn_zi_yuan_dian_5.sco",
    "scn_zi_yuan_dian_6.sco",
    "scn_zi_yuan_dian_7.sco",
    "scn_zi_yuan_dian_8.sco",
    "scn_zi_yuan_dian_9.sco",
    "scn_zi_yuan_dian_10.sco",
    "scn_zi_yuan_dian_11.sco",
    "scn_zi_yuan_dian_12.sco",
    "scn_zi_yuan_dian_13.sco",
    "scn_zi_yuan_dian_14.sco",
    "scn_zi_yuan_dian_15.sco",
    "scn_zi_yuan_dian_16.sco",
    "scn_zi_yuan_dian_17.sco",
    "scn_zi_yuan_dian_18.sco",
    "scn_zi_yuan_dian_19.sco",
    "scn_zi_yuan_dian_20.sco",
    "scn_zi_yuan_dian_21.sco",
    "scn_zi_yuan_dian_22.sco",
    "scn_zi_yuan_dian_23.sco",
    "scn_zi_yuan_dian_24.sco",
]


def main():
    print("=" * 80)
    print("SnS_remake 圣京(Shengjing)势力场景 3D 模型验证")
    print("=" * 80)
    found = 0
    missing = 0
    errors = 0
    total_jk = 0
    total_dy = 0
    total_jq = 0

    for name in SHENGJING_SCENES:
        path = os.path.join(SCO_DIR, name)
        if not os.path.isfile(path):
            print(f"[MISSING] {name}")
            missing += 1
            continue
        try:
            with open(path, "rb") as f:
                data = f.read()
            magic, ver, nobj, objs, tail = parse_sco_bytes(data)
            found += 1
            jk = [o for o in objs if o[3] and "jing_kong" in o[3].lower()]
            dy = [o for o in objs if o[3] and "da_yan" in o[3].lower()]
            jq = [o for o in objs if o[3] and "ju_qing" in o[3].lower()]
            total_jk += len(jk)
            total_dy += len(dy)
            total_jq += len(jq)
            # Show a few prop names
            names = []
            for o in jk[:2]:
                names.append(f"jk:{o[3]}")
            for o in dy[:2]:
                names.append(f"dy:{o[3]}")
            for o in jq[:2]:
                names.append(f"jq:{o[3]}")
            tag = " | ".join(names) if names else "-"
            print(f"[OK] {name:45s} objs={nobj:4d} "
                  f"jing_kong={len(jk):3d} da_yan={len(dy):3d} ju_qing={len(jq):3d}  {tag}")
        except Exception as e:
            print(f"[ERROR] {name}: {e}")
            errors += 1

    print()
    print("=" * 80)
    print(f"SUMMARY: parsed={found}, missing={missing}, errors={errors}")
    print(f"Total jing_kong props={total_jk}, da_yan props={total_dy}, ju_qing props={total_jq}")
    print("=" * 80)


if __name__ == "__main__":
    main()
