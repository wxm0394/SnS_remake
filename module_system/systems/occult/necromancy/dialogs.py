# -*- coding: utf-8 -*-
"""
SnS_remake Subsystem 1: Necromancy & Corpse Conversion — Dialogs Implementation
===============================================================================
Provides extraction and verification of Necromancy & Underworld dialogs.
"""

NECROMANCY_DIALOG_KEYWORDS = ("deathmask", "vampire_armor", "vampire_sword", "necronomicon", "trp_forlorn_man")
NECROMANCY_DIALOGS = []

def get_dialogs() -> list:
    from module_dialogs import dialogs
    necro_dlgs = []
    for dlg in dialogs:
        raw = repr(dlg)
        if any(k in raw for k in NECROMANCY_DIALOG_KEYWORDS):
            necro_dlgs.append(dlg)
    return necro_dlgs
