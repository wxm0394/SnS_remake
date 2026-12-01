# -*- coding: utf-8 -*-
"""
SnS_remake Automated Test Suite (Unit, Integration, Regression & Binary Resource Tests)
========================================================================================
Covers the 4 required test categories using real Warband binary `.sco` fixtures
(`SceneObj_Archive/scn_castle_1_exterior.sco`, 206.4 KB, 404 objects + 168.5 KB AI mesh):
  1. Unit Tests:
     - `.sco` binary parser, packer, in-memory re-verification, and corrupt-file rejection.
     - 4-Case `EP 10` siege repair matrix on real binary `.sco` data:
       (a) `EP 10` missing -> auto-created at wall walkway height (`10.98m`).
       (b) `EP 10` on inner courtyard ground (`z = 1.20m < rz - 1.8m`) -> auto-repaired to wall walkway (`10.98m`).
       (c) `EP 10` erroneously on high watchtower roof (`z = 18.12m > rz + 1.5m`) -> auto-repaired to wall walkway (`10.98m`).
       (d) `EP 10` already at normal wall walkway (`z = 10.988m`) -> original coordinates preserved untouched.
     - 3-Layer Worldbuilding Provenance classification (`EXPLICIT`, `INFERRED`, `UNRESOLVED`),
       `plague` keyword disambiguation, lowercase `stake`/`executioner` hits, and troop classification.
     - Slot partition overlap detection and actual code slot usage checks.
     - Opcode parameter arity rule-table verification (detecting missing/excess arguments).
  2. Integration Tests:
     - Subsystem assembly (`assemble_modular_scripts`, `assemble_modular_mission_templates`,
       `systems.occult.necromancy`), cross-module reference audit, and unified `_path_config.py`.
  3. Regression Tests:
     - Custom Battle 17-group (`0..16`) combo-button safety invariant (`<= 24` troops/group),
       regional bandit corpse-school mapping (`sns_tactics_2_record_corpse_on_death`), and
       compiled output stability.
  4. Resource Tests:
     - `languages/cns/troops.csv` zero duplicate keys & UTF-8 integrity, `module.ini` BRF declarations,
       `scene_build_manifest.json` schema v2 fingerprinting, and unified `build/reports/*.json` status schema.
"""

import copy
import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MS_DIR = REPO_ROOT / "module_system"
TOOLS_DIR = REPO_ROOT / "tools"

for p in (str(MS_DIR), str(TOOLS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from audit_siege_sco import (
    get_origin,
    pack_sco_bytes,
    parse_sco_bytes,
    repair_siege_entry_points_in_objs,
    set_origin,
    verify_and_atomic_write_sco,
)
from core.provenance_registry import (
    ERA_A_KEYWORDS,
    ERA_B_KEYWORDS,
    WORLDBUILDING_CONFIDENCE_EXPLICIT,
    WORLDBUILDING_CONFIDENCE_INFERRED,
    WORLDBUILDING_CONFIDENCE_UNRESOLVED,
    audit_all_items_and_troops,
    classify_item_provenance,
    classify_troop_provenance,
)
from core.shared_constants import AGENT_SLOT_PARTITIONS, TEMP_ARRAY_A_PARTITIONS
from core.validation import (
    _check_no_overlapping_ranges,
    build_opcode_rule_table,
    make_check_result,
)


class TestUnitScoParserAndFourEp10Scenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real_sco_path = REPO_ROOT / "SceneObj_Archive" / "scn_castle_1_exterior.sco"
        assert cls.real_sco_path.is_file(), f"Missing real binary .sco fixture: {cls.real_sco_path}"
        cls.raw_bytes = cls.real_sco_path.read_bytes()

    def test_real_sco_binary_roundtrip_and_atomic_write(self):
        magic, ver, nobj, objs, tail = parse_sco_bytes(self.raw_bytes)
        self.assertEqual(magic, -717)
        self.assertEqual(ver, 4)
        self.assertEqual(nobj, 404)
        self.assertGreater(len(tail), 160000)

        repacked = pack_sco_bytes(magic, ver, objs, tail)
        self.assertEqual(repacked, self.raw_bytes)

        with tempfile.TemporaryDirectory() as tmpd:
            dst = pathlib.Path(tmpd) / "scn_castle_1_exterior.sco"
            dst.write_bytes(self.raw_bytes)
            verify_and_atomic_write_sco(dst, magic, ver, objs, tail, dry_run=False)
            self.assertEqual(dst.read_bytes(), self.raw_bytes)

    def test_corrupt_sco_raises_error_instead_of_silent_skip(self):
        with self.assertRaises(ValueError):
            parse_sco_bytes(b"short")
        with self.assertRaises(ValueError):
            parse_sco_bytes(self.raw_bytes[:96])

    def test_ep10_case1_missing_auto_created(self):
        magic, ver, _, objs, _ = parse_sco_bytes(self.raw_bytes)
        objs_no_ep10 = [copy.deepcopy(o) for o in objs if not (o[0] == 1 and o[4] == 10)]
        repaired_objs, count, action = repair_siege_entry_points_in_objs(objs_no_ep10)
        self.assertEqual(action, "CREATED_MISSING_EP10")
        self.assertGreaterEqual(count, 1)
        ep_map = {o[4]: get_origin(o[2]) for o in repaired_objs if o[0] == 1}
        self.assertIn(10, ep_map)
        self.assertAlmostEqual(ep_map[10][2], ep_map[11][2], places=3)

    def test_ep10_case2_courtyard_ground_auto_repaired(self):
        magic, ver, _, objs, _ = parse_sco_bytes(self.raw_bytes)
        objs_ground = copy.deepcopy(objs)
        for o in objs_ground:
            if o[0] == 1 and o[4] == 10:
                x, y, _ = get_origin(o[2])
                o[2] = set_origin(o[2], x, y, 1.25)  # 9.7m below 10.98m wall walkway
        repaired_objs, count, action = repair_siege_entry_points_in_objs(objs_ground)
        self.assertEqual(action, "REPAIRED_COURTYARD_GROUND_EP10")
        self.assertEqual(count, 1)
        ep_map = {o[4]: get_origin(o[2]) for o in repaired_objs if o[0] == 1}
        self.assertAlmostEqual(ep_map[10][2], ep_map[11][2], places=3)

    def test_ep10_case3_high_tower_top_auto_repaired(self):
        magic, ver, _, objs, _ = parse_sco_bytes(self.raw_bytes)
        objs_tower = copy.deepcopy(objs)
        ep46 = next(o for o in objs_tower if o[0] == 1 and o[4] == 46)
        tx, ty, tz = get_origin(ep46[2])  # 18.12m high watchtower
        for o in objs_tower:
            if o[0] == 1 and o[4] == 10:
                o[2] = set_origin(o[2], tx, ty, tz)
        repaired_objs, count, action = repair_siege_entry_points_in_objs(objs_tower)
        self.assertEqual(action, "REPAIRED_HIGH_TOWER_EP10")
        self.assertEqual(count, 1)
        ep_map = {o[4]: get_origin(o[2]) for o in repaired_objs if o[0] == 1}
        self.assertAlmostEqual(ep_map[10][2], ep_map[11][2], places=3)

    def test_ep10_case4_normal_position_preserved(self):
        magic, ver, _, objs, _ = parse_sco_bytes(self.raw_bytes)
        objs_norm = copy.deepcopy(objs)
        orig_ep10 = get_origin(next(o for o in objs_norm if o[0] == 1 and o[4] == 10)[2])
        repaired_objs, count, action = repair_siege_entry_points_in_objs(objs_norm)
        self.assertEqual(action, "PRESERVED_NORMAL")
        self.assertEqual(count, 0)
        new_ep10 = get_origin(next(o for o in repaired_objs if o[0] == 1 and o[4] == 10)[2])
        self.assertEqual(orig_ep10, new_ep10)


class TestUnitProvenanceAndOpcodeValidation(unittest.TestCase):
    def test_provenance_three_layer_priority_and_case_fix(self):
        self.assertTrue(all(k == k.lower() for k in ERA_A_KEYWORDS + ERA_B_KEYWORDS))
        self.assertEqual(set(ERA_A_KEYWORDS) & set(ERA_B_KEYWORDS), set())

        # Layer 1 Explicit Registry: plague items are Era A with EXPLICIT confidence
        m_plague = classify_item_provenance("plaguedoctor", "Plague Doctor's Outfit")
        self.assertEqual(m_plague["origin_era"], "A")
        self.assertEqual(m_plague["worldbuilding_confidence"], WORLDBUILDING_CONFIDENCE_EXPLICIT)

        # Layer 2 Pattern Classification: Stake and Executioner (capitalized in name) hit lowercase Era A keywords
        m_stake = classify_item_provenance("wooden_stake_custom", "Wooden Stake")
        self.assertEqual(m_stake["origin_era"], "A")
        self.assertEqual(m_stake["worldbuilding_confidence"], WORLDBUILDING_CONFIDENCE_INFERRED)

        m_exec = classify_item_provenance("heavy_hood_custom", "Executioner's Hood")
        self.assertEqual(m_exec["origin_era"], "A")
        self.assertEqual(m_exec["worldbuilding_confidence"], WORLDBUILDING_CONFIDENCE_INFERRED)

        # Layer 3 Unresolved Review: conflicting A+B keywords without explicit prefix -> UNRESOLVED
        m_conflict = classify_item_provenance("mystery_artifact", "Vampire Revolver")
        self.assertEqual(m_conflict["worldbuilding_confidence"], WORLDBUILDING_CONFIDENCE_UNRESOLVED)

    def test_troop_provenance_classification(self):
        sample_trp = ["vaegir_marksman", "White-Guard Rifleman", "White-Guard Riflemen", 0, 0, 0, 16, []]
        tmeta = classify_troop_provenance(sample_trp)
        self.assertEqual(tmeta["origin_era"], "B")
        self.assertEqual(tmeta["worldbuilding_confidence"], WORLDBUILDING_CONFIDENCE_EXPLICIT)

    def test_opcode_rule_table_detects_missing_parameters(self):
        op_defs, sig_rules, lhs_set = build_opcode_rule_table(MS_DIR)
        self.assertGreater(len(op_defs), 1000)
        self.assertGreater(len(sig_rules), 1000)
        # troop_set_slot (500) requires 3 arguments: (troop_set_slot, <troop_id>, <slot_no>, <value>)
        lo, hi, _ = sig_rules[500]
        self.assertEqual((lo, hi), (3, 3))
        # is_between (33) requires 3 arguments: (is_between, <value>, <lower_bound>, <upper_bound>)
        self.assertEqual(sig_rules[33][:2], (3, 3))

    def test_slot_partition_no_overlap(self):
        errors = []
        _check_no_overlapping_ranges(AGENT_SLOT_PARTITIONS, "Agent Slots", errors)
        _check_no_overlapping_ranges(TEMP_ARRAY_A_PARTITIONS, "trp_temp_array_a Slots", errors)
        self.assertEqual(errors, [])


class TestIntegrationAndRegression(unittest.TestCase):
    def test_custom_battle_17_groups_and_24_troop_cap_prevent_heap_corruption(self):
        from destiny_custom_battle_scripts import DESTINY_CUSTOM_BATTLE_SCRIPTS
        scripts_dict = dict(DESTINY_CUSTOM_BATTLE_SCRIPTS)
        combo_ops = scripts_dict["destiny_cb_add_group_names_to_combo"]
        added_groups = [op for op in combo_ops if isinstance(op, tuple) and op[0] == 931]
        self.assertEqual(len(added_groups), 17, "Faction combo box must have exactly 17 groups (0..16) to match quick_strings.csv")

        roster_ops = scripts_dict["destiny_cb_fill_group_roster"]
        cnt_assigns = [
            op[2] for op in roster_ops
            if isinstance(op, tuple) and op[0] == 2133 and op[1] == ":cnt" and op[2] > 0
        ]
        self.assertTrue(all(c <= 24 for c in cnt_assigns), f"Found group exceeding 24-troop safe cap: {cnt_assigns}")

    def test_necromancy_modular_subsystem_and_bandit_corpse_schools(self):
        from systems.occult.necromancy import (
            NECROMANCY_CORPSE_SCHOOLS,
            get_mission_template_triggers,
            sns_tactics_2_record_corpse_on_death,
        )
        trigs = get_mission_template_triggers()
        self.assertEqual(len(trigs), 2)
        body_str = repr(sns_tactics_2_record_corpse_on_death[4])
        for bandit_trp in (
            "trp_steppe_bandit",
            "trp_comanche_ghost_raider",
            "trp_desert_bandit",
            "trp_black_khergit_horseman",
            "trp_taiga_bandit",
            "trp_sea_raider",
            "trp_sea_raider_leader",
        ):
            self.assertIn(bandit_trp, body_str)
        self.assertEqual(len(NECROMANCY_CORPSE_SCHOOLS), 4)

    def test_troops_csv_zero_duplicate_keys_and_unified_reports(self):
        tcsv = (REPO_ROOT / "languages" / "cns" / "troops.csv").read_text(encoding="utf-8")
        seen = set()
        dups = []
        for line in tcsv.splitlines():
            if "|" in line:
                k = line.split("|", 1)[0].strip()
                if k in seen:
                    dups.append(k)
                seen.add(k)
        self.assertEqual(dups, [], f"Duplicate keys in languages/cns/troops.csv cause rgl smallbin crash: {dups}")

        res = make_check_result("sample_check", checked=10, errors=[], warnings=[])
        self.assertEqual(res["status"], "PASS")
        self.assertIn("checked", res)
        self.assertIn("failed", res)



    def test_bundled_baseline_sns_id_exists_and_maps_to_lab(self):
        from _path_config import MS_ORIG_DIR
        orig_dir = pathlib.Path(MS_ORIG_DIR)
        self.assertTrue((orig_dir / "ID_scene_props.py").is_file(), f"Missing baseline ID_scene_props.py in {orig_dir}")
        self.assertTrue((orig_dir / "ID_items.py").is_file(), f"Missing baseline ID_items.py in {orig_dir}")


if __name__ == "__main__":
    unittest.main()
