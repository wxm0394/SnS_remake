# -*- coding: utf-8 -*-
"""
SnS_remake Modular Assembly & Post-Compile Verification Coordinator
===================================================================
Coordinates modular subsystem imports (`core`, `systems.occult`, `systems.economy`,
`systems.military`, `systems.ai`) and executes the 8-layer `core.validation`
suite on every build.
"""
import pathlib
from core.validation import run_build_validations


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
