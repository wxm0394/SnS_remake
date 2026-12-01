# -*- coding: utf-8 -*-
"""
SnS_remake Subsystem 1: Necromancy & Corpse Conversion — World Map Triggers
===========================================================================
Provides extraction and verification of Necromancy world-map triggers from sns_triggers.
"""

NECROMANCY_TRIGGER_KEYWORDS = ("necronomicon", "deathmask", "fac_kingdom_6", "trp_undead", "trp_zombie")
NECROMANCY_TRIGGERS = []

def get_triggers() -> list:
    from sns_triggers import sns_triggers
    necro_trigs = []
    for trig in sns_triggers:
        raw = repr(trig)
        if any(k in raw for k in NECROMANCY_TRIGGER_KEYWORDS):
            necro_trigs.append(trig)
    return necro_trigs
