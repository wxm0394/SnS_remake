# SnS_remake — Solid & Shade Total Conversion (1888–1912 Gothic Industrial & Occult Overhaul)

## 1. Modular Architecture (`module_system/`)
- **`core/`**:
  - `shared_constants.py`: Unified non-overlapping slot partitions (`AGENT_SLOT_PARTITIONS` covering slots `0..99` and `TEMP_ARRAY_A_PARTITIONS` covering slots `0..839`).
  - `global_variables.py`: Categorized global variable declarations for Custom Battle, 7 Occult Systems, Siege AI, and AVFX.
  - `initialization.py`: Campaign bootstrap & troop-group initialization scripts (`sns_game_start_init_groups`, `sns_game_start_hook`, `sns_initialize_npcs`, `sns_spawn_bandits`).
  - `validation.py`: 5-layer hard build validator (`SystemExit(1)` on any error):
    1. **Layer 1**: Duplicate ID checks across 17 tables (`items`, `troops`, `scripts`, `scenes`, `scene_props`, `mission_templates`, `game_menus`, `quests`, `parties`, `sounds`, `particle_systems`, `animations`, `presentations`, `meshes`, `tableau_materials`, `factions`, `party_templates`) + baseline symbol preservation.
    2. **Layer 2**: Cross-module prefixed symbol reference audit across all 10 operation carriers + troop inventories + party stacks.
    3. **Layer 3**: Static slot partition isolation (`AGENT_SLOT_PARTITIONS` / `TEMP_ARRAY_A_PARTITIONS` + `slot_agent_*` constants + literal-int slots).
    4. **Layer 4**: Opcode arity, LHS register/variable check (rejects bare integer LHS), `try_begin`/`try_for_*`/`else_try`/`try_end` control-flow block balance, and semantic argument-slot prefix type checking across 60+ high-frequency opcodes.
    5. **Layer 5** (`full-build` only; `SKIP` in `source-only` CI): Case-sensitive `Resource/*.brf` check, full binary BRF mesh reverse-validation across `module_items`/`module_particle_systems`/`module_scene_props`/`module_meshes`, and case-sensitive audio file existence check for `module_sounds.py`.
  - `provenance_registry.py` *(standalone advisory tool, not a build gate)*: Optional heuristic Era/Tech classification script (`python3 module_system/core/provenance_registry.py`); outputs are strictly for manual reference.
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
  - Coordinates modular script and mission-template assembly in canonical Warband `ID_*.py` order and runs the 5-layer `core.validation` gate.

## 2. Build & Verification Commands
```bash
# Single-process compilation + 5-layer hard validation + scene manifest/.sco audit + Linux engine binary guard
bash build.sh

# Run the automated unit test suite
pytest -v tests/test_sns_validation_and_sco.py

# Dry-run or full .sco binary scene audit across all 668 scenes
python3 tools/audit_siege_sco.py --all --dry-run
```

## v6.9 Linux Engine 0-Day Guard, Custom Battle UX & Firearm VFX/Reload Overhaul
- **Linux Engine Binary Protection (`tools/verify_and_patch_engine.py`, `launch_sns_remake.sh`)**: Guards all 6 mandatory x86-64 binary patches on `mb_warband_linux` — critically `0xe26388` (`matWorldArray` `0x700 -> 0x2000`, fixing Warband's Linux 0-day `free(): chunks in smallbin corrupted` heap overflow) — plus enforces `reduce_texture_loader_memory_usage = 0` and `use_texture_degration_cache = 0` in `module.ini` on every `build.sh` and `pytest` run.
- **UI & Custom Battle Fixes**:
  - Single-pass transparent `tableau_game_party_window` (`512x512`, `300x300` bounds) eliminates opaque beige troop-card backgrounds without nested FBO crashes.
  - Item Viewer (`prsnt_item_viewer`) upgraded to `create_combo_button_overlay` category dropdowns.
  - Custom Battle (`prsnt_game_custom_battle_designer`) keeps all 15 dropdowns (`<=24` items each), scales rosters proportionally into a 760-slot safe budget when total troops >350, and guards `mnu_custom_battle_end` with `mnf_disable_all_keys` + `$g_cb_in_game_menu == 0`.
- **K6 Corpse Conversion Fel-Green Upgrade**: Banishes converted corpses and spawns a recycled 12-slot 1815 green-flame ground marker (5s) with 3-layer fel-green VFX and throttled pure demon roar (`sns_corpse_demon_roar`).
- **Firearm VFX, Reloads & Mounted Rifle Ban (`systems/military/firearm_vfx_and_reloads.py`)**: Migrated `18th Appenninica` muzzle/impact/grenade VFX to 202 regular firearms, 39 bullet/cartridge ammo items, and 7 cowboy grenades (preserving flamethrowers, shotguns, air rifles, gatlings/MGs, and Tesla/arc/harpoon specials untouched); ported `La_Triple_Alianza` / `Between Empires` reload animations with era-tiered speeds; removed all rifles from cavalry inventories (carbines/pistols only).
