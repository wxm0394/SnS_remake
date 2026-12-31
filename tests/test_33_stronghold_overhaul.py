#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for the 33-stronghold overhaul pipeline (P0/P1 invariants)."""

import json
import math
import pathlib
import struct
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "module_system"))

import _tulga_siege_aimesh as aimesh_lib
import inject_33_stronghold_overhaul as inj
import overhaul_33_props
import scene_build_manifest as sbm
import sync_33_module_scenes as sync_scn


def test_build_grid_aimesh_roundtrip_and_topology():
    """P0: build_grid_aimesh must emit valid Warband <5I> edges and <2I> face trailers."""
    nx, ny = 6, 4
    raw_ai = inj.build_grid_aimesh(10.0, -5.0, 2.5, half_w=18.0, half_h=12.0, nx=nx, ny=ny)
    tail = inj.replace_tail_aimesh(b"", raw_ai)

    verts, edges, faces, gp_rest = aimesh_lib.parse_tail_aimesh(tail)
    assert gp_rest == b""
    assert len(verts) == (nx + 1) * (ny + 1)
    assert len(edges) == 2 * nx * ny + nx + ny
    assert len(faces) == nx * ny

    # Every edge must encode real adjacent face count (1 on boundary, 2 interior)
    boundary_cnt = 0
    interior_cnt = 0
    for nf_e, u, v, f0, f1 in edges:
        assert 0 <= u < len(verts)
        assert 0 <= v < len(verts)
        assert u != v
        assert nf_e in (1, 2)
        assert 0 <= f0 < len(faces)
        if nf_e == 1:
            assert f1 == 0xFFFFFFFF
            boundary_cnt += 1
        else:
            assert 0 <= f1 < len(faces) and f1 != f0
            interior_cnt += 1
    assert boundary_cnt == 2 * (nx + ny)
    assert interior_cnt == len(edges) - boundary_cnt

    # Every face must have upward CCW normal (nz > 0) and standard (fu=0, fe=0) trailer
    for vs, fu, fe in faces:
        assert len(vs) == 4
        assert fu == 0 and fe == 0
        assert aimesh_lib.face_normal_z(verts, vs) > 0.99


def test_overhaul_33_prop_map_and_props_integrity():
    """All 2,181 prop map targets must exist in ID_scene_props.py and props must be unique."""
    _, lab_props = inj.load_id_map(str(REPO_ROOT / "module_system" / "ID_scene_props.py"))
    prop_map = json.loads((REPO_ROOT / "tools" / "overhaul_33_prop_map.json").read_text(encoding="utf-8"))

    missing = []
    for mod_tag, mapping in prop_map.items():
        for src_key, dst_spr in mapping.items():
            if dst_spr.lower() not in lab_props:
                missing.append((mod_tag, src_key, dst_spr))
    assert not missing, f"Unresolved prop map targets: {missing[:10]}"

    prop_ids = [entry[0] for entry in overhaul_33_props.OVERHAUL_33_SCENE_PROPS]
    assert len(prop_ids) == len(set(prop_ids)), "Duplicate prop IDs in OVERHAUL_33_SCENE_PROPS"


def test_castle_ext_from_town_center_separation_and_ai_snap():
    """P1: downgraded town->castle exteriors must keep atk/dfn >10m apart and snap synth EPs to AI-Mesh."""
    # Build a synthetic town center with EP 0 and EP 2 right next to each other (2m apart)
    # plus town-only passages (v2=3,4,5,6) and a valid 60x60m AI-Mesh grid.
    raw_ai = inj.build_grid_aimesh(20.0, 20.0, 4.0, half_w=30.0, half_h=30.0, nx=10, ny=10)
    tail = inj.replace_tail_aimesh(b"", raw_ai)
    ai_verts = inj.parse_aimesh_vertices(tail)
    ai_xy_set = {(round(v[0], 3), round(v[1], 3)) for v in ai_verts}

    objs = [
        inj.make_ep(0, 0.0, 0.0, 4.0),
        inj.make_ep(2, 1.5, 1.0, 4.0),  # too close to EP 0 (< 10m)
        inj.make_passage(0, 3, 1.0, 1.0, 4.0),
        inj.make_passage(0, 4, 2.0, 1.0, 4.0),
        inj.make_passage(0, 5, 3.0, 1.0, 4.0),
        inj.make_passage(50, 6, 4.0, 1.0, 4.0),
    ]

    san_objs, san_tail = inj.sanitize_scene("castle_36_exterior", "castle_ext_from_town_center", objs, tail)

    # Town-only passages (3,4,5,6) must be stripped; hall (2) and prison (7) passages must exist
    passages_v2 = {o[5] for o in san_objs if o[0] == 5}
    assert passages_v2.isdisjoint({3, 4, 5, 6})
    assert {2, 7}.issubset(passages_v2)

    ep_map = {o[4]: inj.get_origin(o[2]) for o in san_objs if o[0] == 1}
    assert 0 in ep_map and 10 in ep_map
    dist_atk_dfn = math.hypot(ep_map[10][0] - ep_map[0][0], ep_map[10][1] - ep_map[0][1])
    assert dist_atk_dfn > 10.0, f"Attacker EP 0 and defender EP 10 too close: {dist_atk_dfn:.2f}m"

    # Synthesized defender EPs 40..46 must exist and snap onto AI-Mesh vertices
    for ep in range(40, 47):
        assert ep in ep_map
        xy = (round(ep_map[ep][0], 3), round(ep_map[ep][1], 3))
        assert xy in ai_xy_set, f"Synthesized EP {ep} at {xy} did not snap to AI-Mesh vertex"

    # Tail must remain valid Warband AI-Mesh
    aimesh_lib.parse_tail_aimesh(san_tail)


def test_migrate_settlement_skips_missing_external_donor(tmp_path, monkeypatch):
    """P1: missing external donor mod dir must skip cleanly by default, and fail under strict_donors=True."""
    missing_dir = tmp_path / "NonExistentMod" / "SceneObj"
    monkeypatch.setitem(inj.MOD_DIRS, "bnw", str(missing_dir))
    _, lab_props = inj.load_id_map(str(REPO_ROOT / "module_system" / "ID_scene_props.py"))

    res = inj.migrate_settlement("castle_23", lab_props, {}, strict_donors=False)
    assert res["processed"] == 0
    assert res["skipped"] == len(inj.OVERHAUL_33_SPECS["castle_23"])

    with pytest.raises(FileNotFoundError):
        inj.migrate_settlement("castle_23", lab_props, {}, strict_donors=True)

    # When the donor dir EXISTS but a specific .sco is missing, it must still fail fast
    missing_dir.mkdir(parents=True)
    with pytest.raises(FileNotFoundError):
        inj.migrate_settlement("castle_23", lab_props, {}, strict_donors=False)


def test_scene_build_manifest_tracks_prop_map_and_outer_terrain_safe():
    """P1: manifest fingerprints track overhaul_33_prop_map.json; castle_40 uses safe outer_terrain_plain."""
    fps = sbm.compute_source_fingerprints(REPO_ROOT)
    assert "tools/inject_33_stronghold_overhaul.py" in fps
    assert "tools/overhaul_33_prop_map.json" in fps
    assert fps["tools/overhaul_33_prop_map.json"] != "MISSING"

    assert sync_scn.OUTER_TERRAIN_MAP.get("outer_terrain_plain_3") == "outer_terrain_plain"
    scenes_txt = (REPO_ROOT / "module_system" / "module_scenes.py").read_text(encoding="utf-8")
    assert '"outer_terrain_plain_3"' not in scenes_txt


def test_pack_33_mod_specs_scos_match_injector_specs():
    """P2 #7: pack_33_overhaul_assets MOD_SPECS SCO list matches OVERHAUL_33_SPECS and deduplicates existing shells."""
    import ast

    src = (REPO_ROOT / "tools" / "pack_33_overhaul_assets.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    mod_specs = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "MOD_SPECS":
                    mod_specs = ast.literal_eval(node.value)
                    break
    assert mod_specs is not None, "MOD_SPECS not found in pack_33_overhaul_assets.py"

    expected_by_tag = {}
    for specs in inj.OVERHAUL_33_SPECS.values():
        for _dst_id, mod_tag, src_fn, _role in specs:
            expected_by_tag.setdefault(mod_tag, set()).add(src_fn)

    for mod_spec in mod_specs:
        tag = mod_spec["tag"]
        packed_scos = set(mod_spec["scos"])
        assert packed_scos == expected_by_tag.get(tag, set()), (
            f"[{tag}] MOD_SPECS scos mismatch: "
            f"extra={sorted(packed_scos - expected_by_tag.get(tag, set()))}, "
            f"missing={sorted(expected_by_tag.get(tag, set()) - packed_scos)}"
        )

    assert "if not keep_exact_name and ml in existing_meshes:" not in src
    assert "if not keep_exact_name and bl in existing_bodies:" not in src
    assert "if ml in existing_meshes:" in src
    assert "if bl in existing_bodies:" in src
