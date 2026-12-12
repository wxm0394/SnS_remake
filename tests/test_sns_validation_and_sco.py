# -*- coding: utf-8 -*-
"""
SnS_remake Automated Unit Test Suite (`pytest`)
===============================================
Verifies both positive invariants and negative/failure detection across:
  1. 8-Layer Build Validator (`core/validation.py`) with zero warning whitelists (`status=PASS`, `0 errors, 0 warnings`)
     + negative tests for duplicate IDs, broken references, overlapping slots, invalid opcode arity, and invalid LHS destinations.
  2. 3-Layer Worldbuilding Provenance Registry (`core/provenance_registry.py`) across both Items and Troops.
  3. `.sco` Binary Scene Parser, 4-Case `EP 10` Repair Rules, Direct-Before-Alias Symbol Lookup (`spr_portcullis`),
     Legacy Placed-Item Alias Resolution, `.bak` Backup, & Mid-Write Exception Rollback (`tools/audit_siege_sco.py`).
  4. All-`ID_*.py` Incremental Scene Build Manifest Fingerprinting (`tools/scene_build_manifest.py`).
  5. Complete 4-Domain Modular Subsystem Packages (`core`, `systems.occult`, `systems.ai`, `systems.economy`, `systems.military`).
"""

import pathlib
import struct
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MS_DIR = REPO_ROOT / "module_system"
TOOLS_DIR = REPO_ROOT / "tools"

if str(MS_DIR) not in sys.path:
    sys.path.insert(0, str(MS_DIR))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from core.shared_constants import AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP, TEMP_ARRAY_A_PARTITIONS
from core.provenance_registry import classify_item_provenance, classify_troop_provenance, EXPLICIT_ITEM_REGISTRY
from core.validation import (
    build_opcode_rule_table,
    check_mesh_references_against_set,
    check_operation_block,
    check_sound_files_against_dirs,
    check_table_id_conflicts,
    run_build_validations,
    _check_no_overlapping_ranges,
    _check_slot_partition_ownership,
)
from audit_siege_sco import (
    EXPLICIT_RESOURCE_ALIAS_MAP,
    get_origin,
    make_entry_point_obj,
    pack_sco_bytes,
    parse_sco_bytes,
    repair_siege_entry_points_in_objs,
    verify_and_atomic_write_sco,
)
from scene_build_manifest import compute_source_fingerprints


def _make_dummy_em(x: float, y: float, z: float) -> bytes:
    rot = struct.pack("<9f", 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    pos = struct.pack("<3f", x, y, z)
    return b"\x00" * 4 + rot + pos


class TestSnSValidationAndSco(unittest.TestCase):
    def test_01_slot_partitions_non_overlapping(self):
        errors = []
        _check_no_overlapping_ranges(AGENT_SLOT_PARTITIONS, "Agent Slots", errors)
        _check_no_overlapping_ranges(TEMP_ARRAY_A_PARTITIONS, "trp_temp_array_a Slots", errors)
        self.assertEqual(errors, [], f"Slot partition overlap detected: {errors}")

    def test_01b_slot_partition_ownership_enforced(self):
        import module_constants
        const_slots = {
            k: getattr(module_constants, k)
            for k in dir(module_constants)
            if k.startswith("slot_agent_") and isinstance(getattr(module_constants, k), int)
        }
        errors = []
        _check_slot_partition_ownership(const_slots, AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP, errors)
        self.assertEqual(errors, [], f"Slot ownership violation: {errors}")

        # Negative test: placing a Tulga slot inside custom_battle_squad_kill_wound (81..88) must fail
        bad_slots = {"slot_agent_tulga_wp_idx": 81}
        bad_errors = []
        _check_slot_partition_ownership(bad_slots, AGENT_SLOT_PARTITIONS, AGENT_SLOT_PREFIX_OWNERSHIP, bad_errors)
        self.assertEqual(len(bad_errors), 1)
        self.assertIn("Ownership Violation", bad_errors[0])

    def test_02_negative_slot_partition_overlap_detected(self):
        bad_partitions = {
            "range_a": (0, 25),
            "range_b": (20, 40),
        }
        errors = []
        _check_no_overlapping_ranges(bad_partitions, "Test Slots", errors)
        self.assertEqual(len(errors), 1)
        self.assertIn("overlaps", errors[0])

    def test_03_negative_duplicate_id_detected(self):
        dummy_table = [
            ["unique_item_a", "Item A"],
            ["duplicate_item_x", "Item X1"],
            ["DUPLICATE_ITEM_X", "Item X2"],
        ]
        errors = []
        check_table_id_conflicts("items", dummy_table, errors, prefix="itm_")
        self.assertEqual(len(errors), 1)
        self.assertIn("Duplicate ID", errors[0])

    def test_04_opcode_rule_table_parses_header_operations(self):
        op_defs, sig_rules, lhs_set = build_opcode_rule_table(MS_DIR)
        self.assertGreater(len(op_defs), 1000)
        self.assertGreater(len(sig_rules), 1000)
        self.assertIn(2133, sig_rules)  # assign
        self.assertEqual(sig_rules[2133][:2], (2, 2))
        self.assertIn(505, sig_rules)   # agent_set_slot
        self.assertEqual(sig_rules[505][:2], (3, 3))
        self.assertIn(2133, lhs_set)

    def test_05_three_layer_provenance_classification_items_and_troops(self):
        first_explicit = next(iter(EXPLICIT_ITEM_REGISTRY.keys()))
        c1 = classify_item_provenance(first_explicit, "Test Item")
        self.assertEqual(c1["worldbuilding_confidence"], "EXPLICIT")

        c2 = classify_item_provenance("tesla_arc_rifle_mk2", "Tesla Arc Rifle")
        self.assertEqual(c2["origin_era"], "B")
        self.assertEqual(c2["worldbuilding_confidence"], "INFERRED")

        c3 = classify_item_provenance("mystery_legacy_object_xyz", "Plain Object")
        self.assertEqual(c3["origin_era"], "C")
        self.assertEqual(c3["worldbuilding_confidence"], "UNRESOLVED")

        t1 = classify_troop_provenance(["comanche_ghost_raider", "Comanche Ghost Raider"], {})
        self.assertEqual(t1["origin_era"], "B")
        self.assertEqual(t1["worldbuilding_confidence"], "EXPLICIT")

    def test_06_sco_ep10_case1_missing_created_at_wall_walkway(self):
        em_template = _make_dummy_em(10.0, 20.0, 8.5)
        objs = [make_entry_point_obj(ep, em_template, 10.0 + (ep - 40), 20.0, 8.5) for ep in range(40, 48)]
        updated, repairs, action = repair_siege_entry_points_in_objs(objs)
        self.assertEqual(action, "CREATED_MISSING_EP10")
        self.assertGreaterEqual(repairs, 1)
        ep10 = next(o for o in updated if o[0] == 1 and o[4] == 10)
        self.assertAlmostEqual(get_origin(ep10[2])[2], 8.5, places=3)

    def test_07_sco_ep10_case2_courtyard_ground_snapped_up_to_wall(self):
        em_template = _make_dummy_em(10.0, 20.0, 8.5)
        objs = [make_entry_point_obj(ep, em_template, 10.0, 20.0, 8.5) for ep in range(40, 48)]
        objs.append(make_entry_point_obj(10, em_template, 10.0, 20.0, 1.2))
        updated, repairs, action = repair_siege_entry_points_in_objs(objs)
        self.assertEqual(action, "REPAIRED_COURTYARD_GROUND_EP10")
        self.assertEqual(repairs, 1)
        ep10 = next(o for o in updated if o[0] == 1 and o[4] == 10)
        self.assertAlmostEqual(get_origin(ep10[2])[2], 8.5, places=3)

    def test_08_sco_ep10_case3_high_watchtower_roof_restored_to_wall_walkway(self):
        em_template = _make_dummy_em(10.0, 20.0, 8.5)
        objs = [make_entry_point_obj(ep, em_template, 10.0, 20.0, 8.5) for ep in range(40, 47)]
        objs.append(make_entry_point_obj(47, em_template, 35.0, 40.0, 16.0))
        objs.append(make_entry_point_obj(10, em_template, 35.0, 40.0, 16.0))
        updated, repairs, action = repair_siege_entry_points_in_objs(objs)
        self.assertEqual(action, "REPAIRED_HIGH_TOWER_EP10")
        self.assertEqual(repairs, 1)
        ep10 = next(o for o in updated if o[0] == 1 and o[4] == 10)
        self.assertAlmostEqual(get_origin(ep10[2])[2], 8.5, places=3)

    def test_09_sco_ep10_case4_normal_walkway_preserved_untouched(self):
        em_template = _make_dummy_em(10.0, 20.0, 8.5)
        objs = [make_entry_point_obj(ep, em_template, 10.0, 20.0, 8.5) for ep in range(40, 48)]
        objs.append(make_entry_point_obj(10, em_template, 14.2, 21.8, 8.1))
        updated, repairs, action = repair_siege_entry_points_in_objs(objs)
        self.assertEqual(action, "PRESERVED_NORMAL")
        self.assertEqual(repairs, 0)
        ep10 = next(o for o in updated if o[0] == 1 and o[4] == 10)
        x10, y10, z10 = get_origin(ep10[2])
        self.assertAlmostEqual(x10, 14.2, places=3)
        self.assertAlmostEqual(y10, 21.8, places=3)
        self.assertAlmostEqual(z10, 8.1, places=3)

    def test_10_sco_corrupt_truncated_binary_rejected(self):
        with self.assertRaises(ValueError):
            parse_sco_bytes(b"\x01\x02\x03")
        bad_header = struct.pack("<iii", -717, 4, 5) + b"\x00" * 10
        with self.assertRaises(ValueError):
            parse_sco_bytes(bad_header)

    def test_11_sco_atomic_write_and_bak_backup_creation(self):
        em = _make_dummy_em(1.0, 2.0, 3.0)
        objs = [make_entry_point_obj(0, em, 1.0, 2.0, 3.0)]
        tail = b"AI_MESH_TAIL_BYTES_1234"
        initial_bytes = pack_sco_bytes(-717, 4, objs, tail)
        with tempfile.TemporaryDirectory() as tmpdir:
            sco_file = pathlib.Path(tmpdir) / "test_scene.sco"
            sco_file.write_bytes(initial_bytes)
            objs_mod = [make_entry_point_obj(0, em, 4.0, 5.0, 6.0)]
            out_bytes = verify_and_atomic_write_sco(sco_file, -717, 4, objs_mod, tail, dry_run=False)
            self.assertTrue(sco_file.is_file())
            self.assertEqual(sco_file.read_bytes(), out_bytes)
            bak_file = sco_file.with_suffix(".sco.bak")
            self.assertTrue(bak_file.is_file())
            self.assertEqual(bak_file.read_bytes(), initial_bytes)

    def test_12_negative_sco_atomic_write_exception_preserves_original(self):
        em = _make_dummy_em(1.0, 2.0, 3.0)
        objs = [make_entry_point_obj(0, em, 1.0, 2.0, 3.0)]
        tail = b"AI_MESH_TAIL_BYTES"
        initial_bytes = pack_sco_bytes(-717, 4, objs, tail)
        with tempfile.TemporaryDirectory() as tmpdir:
            sco_file = pathlib.Path(tmpdir) / "test_fail.sco"
            sco_file.write_bytes(initial_bytes)
            # Pass invalid version (99) so re-parse verification raises ValueError before touching disk
            with self.assertRaises(ValueError):
                verify_and_atomic_write_sco(sco_file, -717, 99, objs, tail, dry_run=False)
            self.assertEqual(sco_file.read_bytes(), initial_bytes)
            self.assertFalse(sco_file.with_suffix(".sco.tmp").exists())

    def test_13_sco_alias_map_resolves_legacy_items_without_shadowing_portcullis(self):
        self.assertNotIn("spr_portcullis", EXPLICIT_RESOURCE_ALIAS_MAP)
        for legacy_itm in (
            "itm_arming_sword", "itm_sword", "itm_broadsword", "itm_bastard_sword",
            "itm_khergit_sword", "itm_double_axe", "itm_one_handed_war_axe",
            "itm_battle_shield", "itm_round_shield", "itm_shield_round_e",
            "itm_kite_shield_", "itm_large_shield",
        ):
            self.assertIn(legacy_itm, EXPLICIT_RESOURCE_ALIAS_MAP)

    def test_14_all_4_modular_system_domains_have_real_implementations(self):
        import core.initialization as c_init
        import systems.occult.necromancy as necro
        import systems.occult.blood_alchemy as ba
        import systems.occult.plague as plague
        import systems.occult.rituals as rituals
        import systems.ai.formations as form
        import systems.ai.morale as morale
        import systems.economy.goods as goods
        import systems.economy.trade as trade
        import systems.economy.production as prod
        import systems.military.k1_inquisition as k1
        import systems.military.k4_whalers as k4
        import systems.military.k5_plague_order as k5
        import systems.military.k6_veil as k6

        self.assertEqual(len(c_init.get_initialization_scripts()), 4)
        self.assertEqual(len(necro.get_mission_template_triggers()), 2)
        self.assertEqual(len(necro.get_scripts()), 3)
        self.assertGreater(len(necro.get_triggers()), 0)
        self.assertGreater(len(necro.get_dialogs()), 0)
        self.assertEqual(len(ba.get_scripts()), 3)
        self.assertEqual(len(ba.get_mission_template_triggers()), 1)
        self.assertEqual(len(plague.get_mission_template_triggers()), 2)
        self.assertEqual(len(rituals.get_scripts()), 6)
        self.assertEqual(len(morale.tld_morale_scripts), 21)
        self.assertEqual(len(morale.tld_morale_triggers), 8)
        self.assertTrue(callable(form.merge_scripts))
        self.assertEqual(len(goods.get_scripts()), 1)
        self.assertEqual(len(trade.get_scripts()), 4)
        self.assertEqual(len(prod.get_scripts()), 2)
        self.assertEqual(len(k1.get_scripts()), 3)
        self.assertEqual(len(k4.get_mission_template_triggers()), 2)
        self.assertEqual(len(k5.get_mission_template_triggers()), 1)
        self.assertEqual(len(k6.get_scripts()), 1)

    def test_15_scene_build_manifest_hashes_all_id_files(self):
        fps = compute_source_fingerprints(REPO_ROOT)
        self.assertIn("module_system/ID_scene_props.py", fps)
        self.assertIn("module_system/ID_items.py", fps)
        self.assertIn("module_system/ID_scripts.py", fps)
        self.assertIn("module_system/ID_troops.py", fps)
        self.assertIn("tools/baseline_sns_id/ID_items.py", fps)
        self.assertIn("tools/baseline_sns_id/ID_scene_props.py", fps)
        self.assertGreaterEqual(len(fps), 50)
        for rel, digest in fps.items():
            self.assertEqual(len(digest), 64, f"Expected 64-char SHA-256 for {rel}, got {digest}")

    def test_16_full_5_layer_build_validation_zero_errors_zero_warnings(self):
        res = run_build_validations(MS_DIR, build_mode="source-only")
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["warnings"], [])
        self.assertEqual(res["summary"]["status"], "PASS")
        self.assertEqual(len(res["summary"]["layers"]), 5)

    def test_17_custom_battle_dropdowns_18_groups_and_safe_post_battle_exit(self):
        """Verify 15 dropdowns (<=24 items), guarded self-restart when inside game_menu (prevents post-battle summary flicker), mnf_disable_all_keys on custom_battle_end, and 0 change_screen_quit in presentation triggers."""
        import module_presentations
        import module_game_menus
        import destiny_custom_battle_scripts
        from header_game_menus import mnf_disable_all_keys
        from header_operations import (
            create_combo_button_overlay,
            change_screen_quit,
            presentation_set_duration,
            start_presentation,
            try_end,
            assign,
        )

        cb_prsnt = None
        for p in module_presentations.presentations:
            if p[0] == "game_custom_battle_designer":
                cb_prsnt = p
                break
        self.assertIsNotNone(cb_prsnt, "game_custom_battle_designer presentation must exist")

        combo_count = 0
        for trig in cb_prsnt[3]:
            ops = trig[1]
            for i, op in enumerate(ops):
                if isinstance(op, tuple) and len(op) > 0:
                    opcode = op[0] & 0xFFFF
                    if opcode == create_combo_button_overlay:
                        combo_count += 1
                    self.assertNotEqual(
                        opcode,
                        change_screen_quit,
                        "prsnt_game_custom_battle_designer must NEVER call change_screen_quit directly (causes post-battle segfault)",
                    )
                    if opcode == start_presentation and len(op) > 1 and op[1] == "prsnt_game_custom_battle_designer":
                        prev_op = ops[i - 1] if i > 0 else ()
                        self.assertIn(
                            prev_op,
                            (try_end, (try_end,)),
                            "Every self-restart of prsnt_game_custom_battle_designer must guard (presentation_set_duration, 0) with (eq, '$g_cb_in_game_menu', 0) so hotkeys/clicks do not re-expose mnu_custom_battle_end",
                        )
        self.assertEqual(combo_count, 15, "Expected 15 create_combo_button_overlay dropdowns (7 faction + 7 troop + 1 scene)")

        end_menu = next((m for m in module_game_menus.game_menus if m[0] == "custom_battle_end"), None)
        self.assertIsNotNone(end_menu)
        self.assertTrue(end_menu[1] & mnf_disable_all_keys, "mnu_custom_battle_end must set mnf_disable_all_keys")

        scripts_dict = {s[0]: s[1] for s in destiny_custom_battle_scripts.DESTINY_CUSTOM_BATTLE_SCRIPTS}
        fill_ops = scripts_dict["destiny_cb_fill_group_roster"]
        grp_branches = [op[2] for op in fill_ops if isinstance(op, tuple) and len(op) == 3 and op[0] == 31 and op[1] == ":grp"]
        self.assertEqual(grp_branches, list(range(18)), "destiny_cb_fill_group_roster must define all 18 groups (0..17)")
        cnt_assigns = [op[2] for op in fill_ops if isinstance(op, tuple) and len(op) == 3 and op[0] == assign and op[1] == ":cnt" and isinstance(op[2], int) and op[2] > 0]
        self.assertTrue(all(c <= 24 for c in cnt_assigns), f"Every group roster must have <= 24 items, got {cnt_assigns}")

    def test_18_tableau_party_window_300x300_and_rich_troop_card_stats(self):
        """Verify tableau_game_party_window is single-pass transparent (no nested FBO crash, no beige box), keeps 300x300 bounds, does not double-divide troop_no, and destiny_cb_draw_troop_card renders full troop stats."""
        import module_tableau_materials
        import destiny_custom_battle_scripts
        from header_operations import cur_tableau_add_tableau_mesh, val_div

        gw = None
        for t in module_tableau_materials.tableaus:
            if t[0] == "game_party_window":
                gw = t
                break
        self.assertIsNotNone(gw)
        self.assertEqual(gw[2], "tableau_with_transparency")
        self.assertEqual((gw[3], gw[4]), (512, 512))
        self.assertEqual((gw[5], gw[6], gw[7], gw[8]), (0, 0, 300, 300))
        opcodes = [op[0] & 0xFFFF for op in gw[9] if isinstance(op, tuple) and len(op) > 0]
        self.assertNotIn(
            cur_tableau_add_tableau_mesh,
            opcodes,
            "tableau_game_party_window must stay single-pass (nested cur_tableau_add_tableau_mesh triggers glibc corrupted double-linked list in Linux directx_thread)",
        )
        self.assertNotIn(
            val_div,
            opcodes,
            "tableau_game_party_window must pass :troop_no unmodified (script_add_troop_to_cur_tableau_for_party already does val_div 2)",
        )

        scripts_dict = {s[0]: s[1] for s in destiny_custom_battle_scripts.DESTINY_CUSTOM_BATTLE_SCRIPTS}
        card_ops = str(scripts_dict["destiny_cb_draw_troop_card"])
        self.assertIn("tableau_game_party_window", card_ops)
        self.assertIn("铁骨:", card_ops)
        self.assertIn("近战:", card_ops)

    def test_19_module_ini_linux_memory_flags_and_engine_guard_specs(self):
        """Ensure module.ini never flips Linux heap-corruption flags back to 1, and all 6 engine binary patch specs stay intact."""
        import verify_and_patch_engine as eg

        ini_errors = eg.check_module_ini(REPO_ROOT / "module.ini")
        self.assertEqual(ini_errors, [], f"Unsafe module.ini flags: {ini_errors}")
        self.assertEqual(len(eg.ENGINE_PATCHES), 6)
        patch_0xe26388 = next(
            (p for p in eg.ENGINE_PATCHES if p["file_off"] == 0xA26388), None
        )
        self.assertIsNotNone(patch_0xe26388)
        self.assertEqual(patch_0xe26388["patched_hex"], "bf002000009090")

    def test_20_negative_brf_mesh_missing_and_case_mismatch_detected(self):
        available = {"real_rifle_mesh", "Real_Sword_Mesh"}
        errors = []
        checked = check_mesh_references_against_set(
            "module_items",
            [
                ("itm_ok", "real_rifle_mesh"),
                ("itm_skip_zero", "0"),
                ("itm_case_bug", "real_sword_mesh"),
                ("itm_missing", "nonexistent_mesh_xyz"),
            ],
            available,
            errors,
        )
        self.assertEqual(checked, 3)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("Case-Sensitive Mesh Mismatch" in e for e in errors))
        self.assertTrue(any("Missing BRF Mesh" in e for e in errors))

    def test_21_negative_sound_file_missing_and_case_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sdir = pathlib.Path(tmpdir)
            (sdir / "gunshot_ok.ogg").write_bytes(b"OggS")
            (sdir / "Roar_Mixed.wav").write_bytes(b"RIFF")
            dummy_sounds = [
                ("ok_snd", 0, ["gunshot_ok.ogg"]),
                ("case_snd", 0, ["roar_mixed.wav"]),
                ("missing_snd", 0, [("does_not_exist.ogg", 0)]),
            ]
            errors = []
            checked = check_sound_files_against_dirs(dummy_sounds, [sdir], errors)
            self.assertEqual(checked, 3)
            self.assertEqual(len(errors), 2)
            self.assertTrue(any("Case-Sensitive Sound Mismatch" in e for e in errors))
            self.assertTrue(any("Missing Sound File" in e for e in errors))

    def test_22_negative_control_flow_imbalance_detected(self):
        op_defs, sig_rules, lhs_set = build_opcode_rule_table(MS_DIR)
        # Valid nested block including Warband try_for_range + else_try + try_end
        ok_errors = []
        check_operation_block(
            [(6, ":i", 0, 5), (5,), (3,), (4,), (5,), (3,)],
            "cf_ok",
            op_defs,
            sig_rules,
            lhs_set,
            ok_errors,
        )
        self.assertEqual(ok_errors, [])

        # Broken block: orphan else_try, extra try_end, unclosed try_begin
        bad_errors = []
        check_operation_block(
            [(5,), (3,), (4,)],
            "cf_bad",
            op_defs,
            sig_rules,
            lhs_set,
            bad_errors,
        )
        self.assertEqual(len(bad_errors), 3)
        self.assertTrue(any("Orphan else_try" in e for e in bad_errors))
        self.assertTrue(any("Extra try_end" in e for e in bad_errors))
        self.assertTrue(any("Unclosed Control Block" in e for e in bad_errors))

    def test_23_negative_typed_arg_prefix_mismatch_and_bare_int_lhs_detected(self):
        import header_common
        op_defs, sig_rules, lhs_set = build_opcode_rule_table(MS_DIR)

        ok_errors = []
        check_operation_block(
            [
                (1530, "trp_player", "itm_no_item"),
                (2133, header_common.reg0, 42),
                (1850, 0, ":prop_inst"),  # prop_instance_get_position takes pos0 (raw int 0)
            ],
            "typed_ok",
            op_defs,
            sig_rules,
            lhs_set,
            ok_errors,
        )
        self.assertEqual(ok_errors, [])

        bad_errors = []
        check_operation_block(
            [
                (1530, "trp_player", "trp_player"),          # troop passed as item_id
                (520, ":dst", "qst_follow_army", 6),         # quest passed to troop_get_slot
                (521, ":dst", "qst_follow_army", 3),         # quest passed to party_get_slot
                (2133, 999, 1),                              # bare int LHS
            ],
            "typed_bad",
            op_defs,
            sig_rules,
            lhs_set,
            bad_errors,
        )
        self.assertEqual(len(bad_errors), 4, f"Expected 4 errors, got: {bad_errors}")
        self.assertEqual(sum(1 for e in bad_errors if "Arg Type Mismatch" in e), 3)
        self.assertEqual(sum(1 for e in bad_errors if "Invalid LHS Register" in e), 1)

    def test_24_negative_extra_table_duplicate_ids_detected(self):
        for tbl_name, pfx in (
            ("sounds", "snd_"),
            ("particle_systems", "psys_"),
            ("animations", "anim_"),
            ("presentations", "prsnt_"),
        ):
            errs = []
            check_table_id_conflicts(tbl_name, [["dup_a", 0], ["DUP_A", 1]], errs, prefix=pfx)
            self.assertEqual(len(errs), 1)
            self.assertIn("Duplicate ID", errs[0])

    def test_25_battle_perf_no_unbounded_morale_n2(self):
        import module_scripts
        from header_operations import call_script, try_for_agents
        from systems.ai import morale

        script_map = {s[0]: s[1] for s in module_scripts.scripts}

        # 1. Dead Native O(N^2) / O(K*N) courage scripts must stay stubbed
        self.assertEqual(script_map["apply_effect_of_other_people_on_courage_scores"], [])
        self.assertFalse(
            any(
                (op[0] if isinstance(op, tuple) and op else op) == try_for_agents
                for op in script_map["apply_death_effect_on_courage_scores"]
            )
        )

        # 2. cf_agent_get_morale must be O(1): no try_for_agents and no nested O(N) helper calls
        morale_ops = script_map["cf_agent_get_morale"]
        self.assertFalse(
            any((op[0] if isinstance(op, tuple) and op else op) == try_for_agents for op in morale_ops)
        )
        called_by_morale = {
            op[1] for op in morale_ops
            if isinstance(op, tuple) and len(op) >= 2 and op[0] == call_script
        }
        self.assertNotIn("script_count_enemy_undead_around_agent", called_by_morale)
        self.assertNotIn("script_count_ally_agents_around_agent", called_by_morale)

        # 3. script_coherence must be a single O(N) pass without calling cf_agent_get_morale
        coh_ops = script_map["coherence"]
        tfa_count = sum(
            1 for op in coh_ops if (op[0] if isinstance(op, tuple) and op else op) == try_for_agents
        )
        self.assertEqual(tfa_count, 1)
        self.assertFalse(
            any(
                isinstance(op, tuple) and len(op) >= 2 and op[0] == call_script and op[1] == "script_cf_agent_get_morale"
                for op in coh_ops
            )
        )

        # 4. get_closest3_distance_of_enemies_at_pos1 must use spatially bounded try_for_agents
        skirm_ops = script_map["get_closest3_distance_of_enemies_at_pos1"]
        tfa_ops = [op for op in skirm_ops if isinstance(op, tuple) and op and op[0] == try_for_agents]
        self.assertEqual(len(tfa_ops), 1)
        self.assertGreaterEqual(len(tfa_ops[0]), 4, "Expected spatial radius cap on try_for_agents")

        # 5. AI Hero Rally trigger (#3) must check casualty thresholds in condition (skip O(N) scan before 25% losses)
        hero_rally_trig = morale.tld_morale_triggers[3]
        self.assertGreaterEqual(len(hero_rally_trig[3]), 5)


    def test_26_isengard_node_guard_is_on_and_supports_campaign_siege(self):
        import module_mission_templates
        import module_scripts
        from header_operations import (
            try_for_agents, try_end, try_begin, try_for_range,
            try_for_range_backwards, try_for_parties, try_for_prop_instances,
            try_for_players, store_current_scene, call_script,
        )

        script_map = {s[0]: s[1] for s in module_scripts.scripts}
        ops = script_map["destiny_cb_isengard_node_guard_tick"]

        # 1. No nested try_for_agents (must be two sequential top-level loops)
        open_blocks = {
            try_begin, try_for_range, try_for_range_backwards,
            try_for_parties, try_for_agents, try_for_prop_instances, try_for_players,
        }
        in_agent_loop = 0
        max_agent_depth = 0
        tfa_total = 0
        stack = []
        for op in ops:
            code = op[0] if isinstance(op, tuple) and op else op
            if code in open_blocks:
                is_tfa = (code == try_for_agents)
                stack.append(is_tfa)
                if is_tfa:
                    tfa_total += 1
                    in_agent_loop += 1
                    max_agent_depth = max(max_agent_depth, in_agent_loop)
            elif code == try_end and stack:
                was_tfa = stack.pop()
                if was_tfa:
                    in_agent_loop -= 1
        self.assertEqual(tfa_total, 2, "Expected exactly 2 sequential try_for_agents passes")
        self.assertEqual(max_agent_depth, 1, "Nested try_for_agents detected in node guard tick")

        # 2. Must check current scene (both custom battle & campaign Yalen siege) and use $defender_team
        self.assertTrue(
            any(isinstance(op, tuple) and op and op[0] == store_current_scene for op in ops)
        )
        ops_repr = repr(ops)
        self.assertIn("scn_qb_yalen_orctown_siege", ops_repr)
        self.assertIn("scn_town_15_walls", ops_repr)
        self.assertIn("$defender_team", ops_repr)

        # 3. Mounted in campaign castle_attack_walls_ladder
        mt_map = {mt[0]: mt[5] for mt in module_mission_templates.mission_templates}
        ladder_trigs = mt_map["castle_attack_walls_ladder"]
        self.assertTrue(
            any(
                isinstance(op, tuple) and len(op) >= 2
                and op[0] == call_script and op[1] == "script_destiny_cb_isengard_node_guard_tick"
                for trig in ladder_trigs for op in trig[4]
            ),
            "destiny_cb_isengard_node_guard_tick not mounted in castle_attack_walls_ladder",
        )

        # 4. common_k5_organ_gun_anims must have a non-empty lazy-active condition block
        organ_trig = module_mission_templates.common_k5_organ_gun_anims
        self.assertIsInstance(organ_trig, tuple)
        self.assertGreaterEqual(
            len(organ_trig[3]), 4,
            "common_k5_organ_gun_anims should gate its 0.1s loop with lazy-active condition ops",
        )

    def test_27_muzzleloader_excludes_winchester_and_melee(self):
        from systems.military import firearm_vfx_and_reloads as fvr
        from core.shared_constants import SLOT_PERF_MUZZLE_ACTIVE, SLOT_PERF_MUZZLE_LAST_T

        self.assertNotIn("w1866_winchester_musket", fvr.MUZZLELOADER_ITEM_IDS)
        self.assertNotIn("bnw_flintlock_rifle_1_melee", fvr.MUZZLELOADER_ITEM_IDS)
        self.assertTrue(all(not i.lower().endswith("_melee") for i in fvr.MUZZLELOADER_ITEM_IDS))
        self.assertTrue(all("winchester" not in i.lower() for i in fvr.MUZZLELOADER_ITEM_IDS))
        self.assertGreaterEqual(len(fvr.MUZZLELOADER_ITEM_IDS), 10)

        src = (REPO_ROOT / "module_system" / "systems" / "military" / "firearm_vfx_and_reloads.py").read_text(encoding="utf-8")
        self.assertIn("SLOT_PERF_MUZZLE_ACTIVE", src)
        self.assertIn("SLOT_PERF_MUZZLE_LAST_T", src)
        self.assertEqual(SLOT_PERF_MUZZLE_ACTIVE, 856)
        self.assertEqual(SLOT_PERF_MUZZLE_LAST_T, 857)

    def test_28_engine_guard_require_binary_and_inline_ini_comments(self):
        import subprocess
        import tempfile
        sys.path.insert(0, str(REPO_ROOT / "tools"))
        import verify_and_patch_engine as vpe

        # 1. --require-binary must fail with exit code 1 when mb_warband_linux is missing
        proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "tools" / "verify_and_patch_engine.py"),
                "--check", "--require-binary",
                "--game-dir", "/nonexistent_warband_dir_for_test",
                "--mod-dir", str(REPO_ROOT),
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 1, f"Expected exit 1 with --require-binary, got {proc.returncode}: {proc.stdout}")

        # 2. check_module_ini must parse tight inline comments without false failures
        with tempfile.TemporaryDirectory() as td:
            ini = pathlib.Path(td) / "module.ini"
            ini.write_text(
                "reduce_texture_loader_memory_usage = 0#linux_safe\n"
                "use_texture_degration_cache = 0#linux_safe\n",
                encoding="utf-8",
            )
            issues = vpe.check_module_ini(ini)
            self.assertEqual(issues, [], f"Expected inline comment to pass check_module_ini, got: {issues}")
            ini.write_text(
                "reduce_texture_loader_memory_usage = 1#bad\n"
                "use_texture_degration_cache = 0#ok\n",
                encoding="utf-8",
            )
            bad_issues = vpe.check_module_ini(ini)
            self.assertEqual(len(bad_issues), 1)

    def test_29_firearms_standing_reload_and_mounted_accuracy_penalty(self):
        import module_items
        import module_mission_templates
        from header_items import (
            itp_cant_reload_while_moving,
            itp_cant_reload_while_moving_mounted,
            itp_type_crossbow,
            itp_type_musket,
            itp_type_pistol,
        )
        from header_triggers import (
            ti_on_agent_dismount,
            ti_on_agent_killed_or_wounded,
            ti_on_agent_mount,
            ti_on_agent_spawn,
        )
        from systems.military import firearm_vfx_and_reloads as fvr

        item_map = {it[0]: it for it in module_items.items}

        # 1. Rifles, pistols, shotguns, and arc guns must all require standing reload on foot,
        #    while still allowing mounted reload while moving on horseback.
        must_stand_ids = [
            "w1866_winchester_musket",
            "inns_be_shotgun_winchester_m1897",
            "kherg_m1897_shotgun",
            "wf_springfield_shotgun",
            "swad_arc_metford",
            "swad_plasma_shotgun",
            "vaeg_nagant_revolver",
        ]
        for iid in must_stand_ids:
            self.assertIn(iid, item_map, f"Missing expected firearm item {iid}")
            flags = item_map[iid][3]
            self.assertTrue(
                bool(flags & itp_cant_reload_while_moving),
                f"{iid} missing itp_cant_reload_while_moving",
            )
            self.assertFalse(
                bool(flags & itp_cant_reload_while_moving_mounted),
                f"{iid} should NOT block mounted reload while moving",
            )

        # 2. All regular pistol/musket items (excluding non-firearm props) must have standing reload
        standing_cnt = 0
        for it in module_items.items:
            iid, iname, flags = it[0], it[1], it[3]
            itype = flags & 0xFF
            if itype in (itp_type_pistol, itp_type_musket) and not fvr._NON_FIREARM_PROP_RE.search(f"{iid} {iname}"):
                self.assertTrue(bool(flags & itp_cant_reload_while_moving), f"{iid} missing standing reload flag")
                if "organ_gun" not in iid.lower():
                    self.assertFalse(bool(flags & itp_cant_reload_while_moving_mounted), f"{iid} blocks mounted reload")
                standing_cnt += 1
        self.assertGreaterEqual(standing_cnt, 200)

        # 3. Real crossbows must remain untouched
        for xbow_id in ("crossbow", "heavy_crossbow", "sniper_crossbow"):
            if xbow_id in item_map:
                flags = item_map[xbow_id][3]
                self.assertEqual(flags & 0xFF, itp_type_crossbow)
                self.assertFalse(bool(flags & itp_cant_reload_while_moving), f"Real crossbow {xbow_id} should not be modified")

        # 4. Cavalry +20% mounted reticule bloom triggers (80% accuracy mounted, 100% dismounted)
        mounted_trigs = module_mission_templates.common_mounted_accuracy_penalty
        self.assertEqual(len(mounted_trigs), 4)
        trig_keys = [t[0] for t in mounted_trigs]
        self.assertEqual(
            trig_keys,
            [ti_on_agent_spawn, ti_on_agent_mount, ti_on_agent_dismount, ti_on_agent_killed_or_wounded],
        )
        self.assertEqual(fvr.MOUNTED_ACCURACY_MODIFIER, 80)

    def test_30_short_range_aoe_ai_fire_discipline(self):
        import module_items  # noqa: F401
        import module_mission_templates
        from header_operations import agent_ai_get_cached_enemy, try_for_agents
        from systems.military import firearm_vfx_and_reloads as fvr

        caps = fvr.SHORT_RANGE_AOE_MAX_FIRE_DIST_CM
        self.assertGreaterEqual(len(caps), 35)
        # Exact 140% of inline script cone ranges
        self.assertEqual(caps["vaeg_red_death_flamer"], 924)            # 660 * 1.4
        self.assertEqual(caps["k5_arkham_clockwork_music_box"], 1148)   # 820 * 1.4
        self.assertEqual(caps["k1_col_steam_polehammer_jet"], 1288)     # 920 * 1.4
        self.assertEqual(caps["k1_inq_holy_phosphorus_flamer"], 1372)   # 980 * 1.4
        # Shotguns covered, regular rifles/carbines excluded
        self.assertIn("vaeg_trench_shotgun", caps)
        self.assertIn("swad_plasma_shotgun", caps)
        self.assertIn("inns_bw_shotgun_sawnoff", caps)
        self.assertNotIn("w1866_winchester_musket", caps)
        self.assertNotIn("kherg_winchester_shorty", caps)

        # Trigger structure: init + 1 O(N) lazy-gated trigger using agent_ai_get_cached_enemy
        trigs = module_mission_templates.common_short_range_aoe_fire_discipline
        self.assertEqual(len(trigs), 2)
        loop_trig = trigs[1]
        self.assertGreaterEqual(len(loop_trig[3]), 4)  # lazy-active condition block
        tfa_cnt = sum(1 for op in loop_trig[4] if (op[0] if isinstance(op, tuple) and op else op) == try_for_agents)
        self.assertEqual(tfa_cnt, 1)
        self.assertTrue(
            any(isinstance(op, tuple) and op and op[0] == agent_ai_get_cached_enemy for op in loop_trig[4])
        )

        # Mounted ONLY on siege mission templates; field battles retain vanilla firing behavior
        mt_map = {mt[0]: mt[5] for mt in module_mission_templates.mission_templates}
        expected_siege = {
            "besiege_inner_battle_castle",
            "besiege_inner_battle_town_center",
            "castle_attack_walls_defenders_sally",
            "castle_attack_walls_belfry",
            "castle_attack_walls_ladder",
            "quick_battle_siege",
            "quick_battle_siege_offense",
        }
        mounted_mts = {name for name, tlist in mt_map.items() if loop_trig in tlist}
        self.assertEqual(mounted_mts, expected_siege)
        for field_mt in ("lead_charge", "quick_battle_battle", "village_raid", "village_attack_bandits"):
            self.assertNotIn(loop_trig, mt_map[field_mt], f"{field_mt} must NOT mount short-range AoE fire discipline")

if __name__ == "__main__":
    unittest.main()
