# -*- coding: utf-8 -*-
"""
SnS_remake Mission-Template Helper Scripts Facade
=================================================
Assembles Blood Alchemy reagent scripts (systems.occult.blood_alchemy)
and Dark Fate / Cauldron Ritual scripts (systems.occult.rituals).
"""
from systems.occult.blood_alchemy import BLOOD_ALCHEMY_SCRIPTS
from systems.occult.rituals import RITUAL_SCRIPTS

SNS_MT_HELPER_SCRIPTS = list(BLOOD_ALCHEMY_SCRIPTS) + list(RITUAL_SCRIPTS)
