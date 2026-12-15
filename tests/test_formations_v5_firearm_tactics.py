"""Regression & invariant tests for SnS_remake firearm-era formations_v5 infantry AI."""

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[1]
FORM_DIR = REPO_ROOT / "module_system" / "formations_v5"


def test_formai_firearm_doctrine_constants():
    txt = (FORM_DIR / "formAI_constants.py").read_text(encoding="utf-8")
    expected = {
        "AI_wide_advance_distance": 6000,
        "AI_wide_advance_extra_spacing": 2,
        "AI_infantry_unlock_charge_dist": 1800,
        "AI_firearm_unlock_charge_dist": 2000,
        "AI_firearm_volley_max_dist": 7500,
        "AI_whaler_harpoon_fire_dist": 3500,
    }
    for name, val in expected.items():
        m = re.search(rf"^{name}\s*=\s*(\d+)", txt, re.MULTILINE)
        assert m is not None, f"Missing constant {name}"
        assert int(m.group(1)) == val, f"{name} expected {val}, got {m.group(1)}"


def test_default_formations_match_six_nation_doctrines():
    txt = (FORM_DIR / "formations_scripts_wb.py").read_text(encoding="utf-8")
    m = re.search(r'\("get_default_formation",[\s\S]*?\n  \]\),', txt)
    assert m is not None, "get_default_formation script missing"
    body = m.group(0)

    # K1 Academy (Swadia) -> formation_ranks
    assert re.search(r'fac_kingdom_1[\s\S]{0,120}\(assign,\s*reg0,\s*formation_ranks\)', body)
    # K2 White-Guard (Vaegir) -> formation_ranks
    assert re.search(r'fac_kingdom_2[\s\S]{0,120}\(assign,\s*reg0,\s*formation_ranks\)', body)
    # K3 Weird-West (Khergit) -> formation_ranks
    assert re.search(r'fac_kingdom_3[\s\S]{0,120}\(assign,\s*reg0,\s*formation_ranks\)', body)
    # K4 Whalers (Nord) -> formation_ranks (no slow shieldwall crawl)
    assert re.search(r'fac_kingdom_4[\s\S]{0,120}\(assign,\s*reg0,\s*formation_ranks\)', body)
    # K5 Inquisition (Rhodok) -> formation_shield
    assert re.search(r'fac_kingdom_5[\s\S]{0,120}\(assign,\s*reg0,\s*formation_shield\)', body)
    # K6 Undead (The Veil) -> formation_none
    assert re.search(r'fac_kingdom_6[\s\S]{0,120}\(assign,\s*reg0,\s*formation_none\)', body)


def test_team_field_melee_tactics_unlock_spacing_and_faction_doctrines():
    txt = (FORM_DIR / "formAI_scripts_wb.py").read_text(encoding="utf-8")

    # 1. Universal close-range unlock & charge before bum-rush-archers check
    unlock_idx = txt.find('(lt, ":inf_dist_to_enemy", ":unlock_dist")')
    bum_rush_idx = txt.find('# bum rush enemy archers?')
    assert unlock_idx != -1 and bum_rush_idx != -1
    assert unlock_idx < bum_rush_idx, "Universal close-range unlock must precede archer-only bum rush"
    unlock_snippet = txt[unlock_idx : unlock_idx + 400]
    assert '(call_script, "script_formation_end", ":team_no", grc_infantry)' in unlock_snippet
    assert '(team_give_order, ":team_no", grc_infantry, mordr_charge)' in unlock_snippet

    # 2. K4 Whalers hold-fire >35m and fire_at_will <=35m
    assert '(gt, ":inf_dist_to_enemy", AI_whaler_harpoon_fire_dist)' in txt
    assert '(team_give_order, ":team_no", grc_infantry, mordr_hold_fire)' in txt
    assert '(team_give_order, ":team_no", grc_infantry, mordr_fire_at_will)' in txt

    # 3. Wide spacing (+2) for >60m advance and K4 skirmish, capped at 4
    assert '(gt, ":inf_dist_to_enemy", AI_wide_advance_distance)' in txt
    assert '(val_add, ":spacing", AI_wide_advance_extra_spacing)' in txt
    assert '(val_min, ":spacing", 4)' in txt

    # 4. K1 Academy / K3 Western volley line halt at 20..75m
    assert '(ge, ":inf_dist_to_enemy", AI_firearm_unlock_charge_dist)' in txt
    assert '(le, ":inf_dist_to_enemy", AI_firearm_volley_max_dist)' in txt

    # 5. K6 Undead still bypassed directly to mordr_charge in field_tactics
    assert '(this_or_next|eq, ":ai_faction", "fac_kingdom_6")' in txt
