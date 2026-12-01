# -*- coding: utf-8 -*-
"""
SnS_remake Modular Assembly & Post-Compile Verification Coordinator
===================================================================
Implements the 4-stage incremental modular architecture:
  - Stage 1: Preserves `module_scripts.py`, `module_mission_templates.py`,
             `module_troops.py`, etc. as the standard Warband compiler entry points.
  - Stage 2: Houses full domain logic inside modular subsystem packages
             (starting with `systems.occult.necromancy` and `systems.ai.formations` / `morale`).
  - Stage 3: Provides real assembly functions (`assemble_modular_scripts`,
             `assemble_modular_mission_templates`) invoked directly by
             `module_scripts.py` and `module_mission_templates.py`, preserving exact
             Warband compiler ordering and operation structures.
  - Stage 4: Runs the 8-layer `core.validation` suite and verifies zero unintended
             regression across all compiled `.txt` outputs.
"""
import pathlib

from core.validation import run_build_validations


def assemble_modular_scripts(scripts: list) -> list:
    """
    Unified script assembler called at the tail of `module_scripts.py`.
    Preserves exact Warband script ordering:
      1. Native & core SnS baseline scripts (already in `scripts`)
      2. Custom Battle tactical sandbox scripts (`DESTINY_CUSTOM_BATTLE_SCRIPTS`)
      3. Formations v5 & TLD Morale AI scripts (`systems.ai.formations.merge_scripts`)
      4. SnS Gothic expansion scripts (`sns_scripts` + `systems.occult.necromancy.get_scripts`)
      5. Mission Template helper scripts (`SNS_MT_HELPER_SCRIPTS`)
    """
    from destiny_custom_battle_scripts import DESTINY_CUSTOM_BATTLE_SCRIPTS
    from systems.ai.formations import merge_scripts as fv5_merge_scripts
    from sns_scripts import sns_scripts
    from systems.occult.necromancy import get_scripts as get_necro_scripts
    from sns_mt_helper_scripts import SNS_MT_HELPER_SCRIPTS

    scripts.extend(DESTINY_CUSTOM_BATTLE_SCRIPTS)
    fv5_merge_scripts(scripts)
    scripts.extend(sns_scripts)
    scripts.extend(get_necro_scripts())
    scripts.extend(SNS_MT_HELPER_SCRIPTS)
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
      1. Formations v5 & TLD Morale AI triggers (`systems.ai.formations.merge_mission_templates`)
      2. SnS Mission Templates & Occult/Necromancy tactical triggers (`apply_sns_mission_templates`)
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
    # Verify all modular subsystems import cleanly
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
