# SnS_remake — Solid & Shade Total Conversion (1888–1912 Gothic Industrial & Occult Overhaul)

## 1. Modular Architecture (`module_system/`)
- **`core/`**:
  - `shared_constants.py`: Unified non-overlapping slot partitions (`AGENT_SLOT_PARTITIONS` covering slots `0..99` and `TEMP_ARRAY_A_PARTITIONS` covering slots `0..795`).
  - `global_variables.py`: Categorized global variable declarations for Custom Battle, 7 Occult Systems, Siege AI, and AVFX.
  - `initialization.py`: Campaign bootstrap & troop-group initialization scripts (`sns_game_start_init_groups`, `sns_game_start_hook`, `sns_initialize_npcs`, `sns_spawn_bandits`).
  - `provenance_registry.py`: 3-Layer Worldbuilding Era (`Era A`, `Era B`, `Era C`) & Technology Provenance classifier (`EXPLICIT`, `INFERRED`, `UNRESOLVED`) across all 3,499 items and 1,330 troops.
  - `validation.py`: Zero-warning 8-layer static, semantic, and resource validator across all 9 core tables and all 10 operation carriers.
- **`systems/`**:
  - `systems/occult/`:
    - `necromancy/`: Four-School Homeland & Regional Bandit Corpse Conversion (`trp_undead1`, `trp_burned1`, `trp_preserved1`, `trp_putrid1`) and Master Anchor Backlash (`mission_templates.py`, `scripts.py`, `triggers.py`, `dialogs.py`).
    - `blood_alchemy.py`: Reagent checks (`sns_mt_check_reagent_materials`, `sns_mt_check_salt_present`, `sns_mt_check_silver_present`) and `sns_tactics_4_5_on_agent_hit` (Silver/Ghostwood damage amplification & Vampire/Werewolf/Abomination regeneration lock).
    - `plague.py`: Agent Sanity initialization (`sns_tactics_3_init_sanity`) and Tiered, Casualty-Gated, Trickle-Rout Dread Sanity Aura (`sns_tactics_3_sanity_and_holy_aura_tick`).
    - `rituals.py`: Dark Fate fallen-hero rituals, Cauldron summons, and hurricane/hiraeth atmosphere (`RITUAL_SCRIPTS`).
  - `systems/ai/`:
    - `formations.py`: Formations v5 field-battle bridge with strict siege isolation (`$g_siege_battle_active`).
    - `morale.py`: Full 1,398-line Tiered, Casualty-Gated, Trickle-Rout Morale & Siege Defender AI (`tld_morale_scripts`, `tld_morale_triggers`).
  - `systems/economy/`:
    - `goods.py`: Industrial & occult item tooltip classifier (`sns_game_get_item_extra_text`).
    - `trade.py`: Tavern travelers, minstrels, booksellers, and loot calculation (`ECONOMY_TRADE_SCRIPTS`).
    - `production.py`: 1888–1912 calendar formatter and town walker overrides (`ECONOMY_PRODUCTION_SCRIPTS`).
  - `systems/military/`:
    - `k1_inquisition.py` .. `k6_veil.py`: Six-faction military doctrines, court quests, K4 Whaler Steam Overdrive (`sns_tactics_1_4_5_unified_1s_tick`), K5 Galvanic Staggered Volley (`sns_tactics_6_staggered_volley_tick`), and K6 Flare/Smoke projectile triggers.
- **`assembly/compile_modules.py`**:
  - Coordinates modular script and mission-template assembly in canonical Warband `ID_*.py` order and runs the 8-layer `core.validation` gate.

## 2. Build & Verification Commands
```bash
# Single-process compilation + 8-layer zero-warning validation + incremental scene manifest & .sco audit
bash build.sh

# Run the automated unit test suite
pytest -v tests/test_sns_validation_and_sco.py

# Dry-run or full .sco binary scene audit across all 668 scenes
python3 tools/audit_siege_sco.py --all --dry-run
```

## v6.8.1 Linux Custom Battle Heap-Corruption Fix & Git Index Cleanup
- **Zero-Combo Custom Battle Designer (`prsnt_game_custom_battle_designer`)**: Eliminated all 15 `create_combo_button_overlay` widgets (which overflowed Warband's `rglCombo_button_widget` 12-item popup buffer when populated with 18 groups / 18 maps / 24 troops, causing `free(): chunks in smallbin corrupted` and `malloc.c:4241 (_int_malloc)` crashes on Linux) and replaced them with zero-allocation `<` / `[当前名称]` `create_game_button_overlay` buttons.
- **Single-Pass `256x256` Portrait FBO (`tableau_game_party_window`)**: Eliminated 2-level nested child FBO rendering (`tableau_troop_party_color` + `tableau_troop_party_alpha_mask`), reducing FBO allocations on Custom Battle open by 89%.
- **18 Full Combat Groups (`0..17`)**: Split Group 7 (`@SnS 教 团 领`, 17 troops) and Group 13 (`@SnS 人 偶 师`, 6 poppetmasters), keeping Regional Bandits, Mercenaries, Manhunters, and Six-Kingdom Lords in Groups `14..17`.
