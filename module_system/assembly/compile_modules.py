# -*- coding: utf-8 -*-
"""
SnS_remake Modular Assembly & Post-Compile Verification Coordinator
===================================================================
Implements the 4-stage incremental modular architecture across all 4 domains
(`systems.occult`, `systems.ai`, `systems.economy`, `systems.military`) and `core`:
  - Stage 1: Preserves `module_scripts.py`, `module_mission_templates.py`,
             `module_troops.py`, `module_items.py`, `module_scene_props.py`
             as the standard Warband compiler entry points.
  - Stage 2: Houses the actual Warband scripts and mission-template triggers inside
             `core.initialization`, `systems.occult.{necromancy,blood_alchemy,plague,rituals}`,
             `systems.ai.{formations,morale}`, `systems.economy.{goods,trade,production}`,
             and `systems.military.{k1_inquisition..k6_veil}`.
  - Stage 3: Provides real assembly functions (`assemble_modular_scripts`,
             `assemble_modular_mission_templates`) invoked directly by
             `module_scripts.py` and `module_mission_templates.py`, preserving exact
             canonical Warband compiler ordering and operation structures.
  - Stage 4: Runs the 8-layer `core.validation` suite with zero warning whitelists.
"""
import pathlib

from core.validation import run_build_validations


def assemble_sns_domain_scripts() -> list:
    """
    Assembles the 18 canonical Solid & Shade campaign/occult/economy/military scripts
    directly from their modular domain packages in exact Warband ID_scripts.py order.
    """
    from core.initialization import CORE_INITIALIZATION_SCRIPT_BY_NAME
    from systems.occult.necromancy.scripts import NECROMANCY_SCRIPT_BY_NAME
    from systems.economy.goods import ECONOMY_GOODS_SCRIPT_BY_NAME
    from systems.economy.trade import ECONOMY_TRADE_SCRIPT_BY_NAME
    from systems.economy.production import ECONOMY_PRODUCTION_SCRIPT_BY_NAME
    from systems.military.k1_inquisition import K1_SCRIPT_BY_NAME
    from systems.military.k6_veil import K6_SCRIPT_BY_NAME
    from sns_scripts import CANONICAL_SNS_SCRIPT_ORDER

    combined = {}
    for domain_map in (
        CORE_INITIALIZATION_SCRIPT_BY_NAME,
        NECROMANCY_SCRIPT_BY_NAME,
        ECONOMY_GOODS_SCRIPT_BY_NAME,
        ECONOMY_TRADE_SCRIPT_BY_NAME,
        ECONOMY_PRODUCTION_SCRIPT_BY_NAME,
        K1_SCRIPT_BY_NAME,
        K6_SCRIPT_BY_NAME,
    ):
        combined.update(domain_map)
    return [combined[name] for name in CANONICAL_SNS_SCRIPT_ORDER]


def assemble_modular_scripts(scripts: list) -> list:
    """
    Unified script assembler called at the tail of `module_scripts.py`.
    Preserves exact Warband script ordering:
      1. Native & core SnS baseline scripts (already in `scripts`)
      2. Custom Battle tactical sandbox scripts (`DESTINY_CUSTOM_BATTLE_SCRIPTS`)
      3. Formations v5 & Tiered Morale AI scripts (`systems.ai.formations` + `systems.ai.morale`)
      4. SnS Domain Scripts (`core.initialization` + `systems.occult.necromancy`
         + `systems.economy.{goods,trade,production}` + `systems.military.{k1,k6}`)
      5. Occult Blood Alchemy & Ritual helper scripts (`systems.occult.blood_alchemy`
         + `systems.occult.rituals`)
    """
    from destiny_custom_battle_scripts import DESTINY_CUSTOM_BATTLE_SCRIPTS
    from systems.ai.formations import merge_scripts as fv5_merge_scripts
    from systems.occult.blood_alchemy import get_scripts as get_blood_alchemy_scripts
    from systems.occult.rituals import get_scripts as get_ritual_scripts

    scripts.extend(DESTINY_CUSTOM_BATTLE_SCRIPTS)
    fv5_merge_scripts(scripts)
    scripts.extend(assemble_sns_domain_scripts())
    scripts.extend(get_blood_alchemy_scripts())
    scripts.extend(get_ritual_scripts())
    return scripts


def assemble_modular_mission_templates(
    mission_templates: list,
    module_globals: dict,
    gas_clouds_tick=None,
    gas_visual_tick=None,
) -> list:
    """
    Unified mission-template assembler called at the tail of `module_mission_templates.py`.
    Preserves exact Warband mission_template trigger ordering:
      1. Formations v5 & Tiered Morale AI triggers (`systems.ai.formations` + `systems.ai.morale`)
      2. SnS Mission Templates & 7 Occult/Military tactical systems (`apply_sns_mission_templates`)
      3. Continent-wide Chemical Gas Cloud triggers (`common_chemical_gas_clouds_tick`, `common_chemical_gas_visual_tick`)
      4. AVFX 4-Pack Combat Overhaul triggers (`merge_avfx_mission_templates`)
    """
    from systems.ai.formations import merge_mission_templates as fv5_merge_mts
    from sns_mission_templates import apply_sns_mission_templates
    from avfx_combat_overhaul import merge_avfx_mission_templates as avfx_merge_mts

    fv5_merge_mts(mission_templates)
    apply_sns_mission_templates(mission_templates, module_globals)

    if gas_clouds_tick is not None and gas_visual_tick is not None:
        gas_skip_prefixes = ("multiplayer_", "tutorial_")
        gas_skip_exact = {"camera_test", "ai_training", "conversation_encounter", "meeting_merchant", "wedding"}
        for mt in mission_templates:
            mt_name = mt[0]
            if mt_name in gas_skip_exact or mt_name.startswith(gas_skip_prefixes):
                continue
            if gas_clouds_tick not in mt[5]:
                mt[5].append(gas_clouds_tick)
            if gas_visual_tick not in mt[5]:
                mt[5].append(gas_visual_tick)

    avfx_merge_mts(mission_templates)
    return mission_templates


def verify_and_assemble(ms_dir: pathlib.Path) -> dict:
    import core.initialization
    import core.shared_constants
    import core.global_variables
    import core.provenance_registry
    import systems.occult.necromancy
    import systems.occult.blood_alchemy
    import systems.occult.plague
    import systems.occult.rituals
    import systems.economy.goods
    import systems.economy.trade
    import systems.economy.production
    import systems.military.k1_inquisition
    import systems.military.k2_whiteguard
    import systems.military.k3_clockwork
    import systems.military.k4_whalers
    import systems.military.k5_plague_order
    import systems.military.k6_veil
    import systems.ai.formations
    import systems.ai.morale

    return run_build_validations(ms_dir)
