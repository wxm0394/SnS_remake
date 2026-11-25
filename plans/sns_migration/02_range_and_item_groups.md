# 02. SnS Item Ranges -> `slot_item_sns_group` Bitmask Plan & Contiguous Ranges

Instead of reordering Lab's 3,379 items (which would violate K1-K5 read-only), every broken/reversed/bloated
SnS `itm_*` range is assigned a dedicated bit in `slot_item_sns_group` (`slot 110`) initialized by item name
in `sns_game_start_init_item_groups`.

| Range `(begin, end)` | SnS Count | Lab Status | Bitmask / Handling | Used In |
|---|---:|---|---|---|
| `itm_black_helmet` .. `itm_monstereviscerator` | 7 | BROKEN (Lab [419,2619) -> 2196) | **Bitmask `sns_itm_grp_black_helmet_to_monstereviscerator = 0x1` (7 items)** | scripts/scripts_01_game_hooks.py |
| `itm_blunderbuss` .. `itm_medusa_bow` | 9 | OK (9 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_book_tactics` .. `itm_book_wound_treatment_reference` | 7 | OK (7 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_book_wound_treatment_reference` .. `itm_book_infinitystone` | 16 | BROKEN (Lab [88,2207) -> 2118) | **Bitmask `sns_itm_grp_book_wound_treatment_reference_to_book_infinitystone = 0x2` (16 items)** | scripts/scripts_01_game_hooks.py |
| `itm_chrysalishead` .. `itm_poedagger` | 5 | OK (5 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_dartgun` .. `itm_metalbone` | 13 | OK (13 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_deathscythe` .. `itm_rasputinstaff` | 5 | BROKEN (Lab [2540,2545) -> 4) | **Bitmask `sns_itm_grp_deathscythe_to_rasputinstaff = 0x4` (5 items)** | scripts/scripts_01_game_hooks.py |
| `itm_demilich1` .. `itm_spirit_armor` | 3 | OK (3 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_entrails` .. `itm_bonebread` | 11 | OK (11 exact) | Keep native range | module_simple_triggers.py |
| `itm_goldenbow` .. `itm_demilich1` | 4 | OK (4 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_gorgonhead` .. `itm_deathscythe` | 4 | OK (4 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_greatartificerhead` .. `itm_ravenhead` | 6 | OK (6 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_guillotine` .. `itm_soulstealer` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_headless_helm` .. `itm_hunter_crossbow` | 4 | OK (4 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_hornedknife` .. `itm_necrostaff` | 6 | OK (6 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_horse_meat` .. `itm_wooden_stick` | 301 | ECONOMY (SnS 301 vs Lab 407) | Bitmask `sns_itm_grp_horse_meat_to_wooden_stick = 0x8` (301 items) | scripts/scripts_03_combat_ai.py |
| `itm_hunter_crossbow` .. `itm_khanfist` | 4 | OK (4 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_invisblade` .. `itm_gorgonhead` | 2 | OK (2 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_invisibilityscarf` .. `itm_silverhammer` | 5 | OK (5 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_jarid` .. `itm_court_dress` | 19 | ECONOMY (SnS 19 vs Lab 33) | Use Lab economy range (or explicit check if occult) | scripts/scripts_02_world_economy.py |
| `itm_khanfist` .. `itm_trowel` | 1 | OK (1 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_lamiahead` .. `itm_skullclub` | 4 | OK (4 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_lamiastaff` .. `itm_vampire_sword` | 26 | BROKEN (Lab [2561,3210) -> 647) | **Bitmask `sns_itm_grp_lamiastaff_to_vampire_sword = 0x10` (26 items)** | scripts/scripts_01_game_hooks.py |
| `itm_leather_gloves` .. `itm_wooden_stick` | 106 | ECONOMY (SnS 106 vs Lab 205) | Use Lab economy range (or explicit check if occult) | scripts/scripts_02_world_economy.py |
| `itm_medusa_bow` .. `itm_quicksilver_rapier` | 3 | OK (3 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_metalbone` .. `itm_goldenbow` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_monstereviscerator` .. `itm_invisibilityscarf` | 12 | OK (12 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_necrostaff` .. `itm_necrotorch` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_necrotorch` .. `itm_putridmallet` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_phoenix_bow` .. `itm_end_items` | 3 | OK (3 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_poedagger` .. `itm_strange_armor` | 6 | BROKEN (Lab [2605,622) -> 0) | **Bitmask `sns_itm_grp_poedagger_to_strange_armor = 0x20` (6 items)** | scripts/scripts_01_game_hooks.py |
| `itm_poppetmaster` .. `itm_dartgun` | 7 | OK (7 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_putridmallet` .. `itm_throwingskulls` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_quicksilver_rapier` .. `itm_headless_helm` | 3 | OK (3 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_rasputinstaff` .. `itm_silverrifle` | 3 | OK (3 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_ravenhead` .. `itm_lamiastaff` | 3 | OK (3 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_silverhammer` .. `itm_unicorn` | 6 | OK (6 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_silverrifle` .. `itm_greatartificerhead` | 4 | OK (4 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_skullclub` .. `itm_invisblade` | 6 | OK (6 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_smoked_fish` .. `itm_iron` | 46 | OK (46 exact) | Keep native range | scripts/scripts_01_game_hooks.py, scripts/scripts_04_town_quests.py |
| `itm_smoked_fish` .. `itm_siege_supply` | 75 | ECONOMY (SnS 75 vs Lab 92) | Use Lab economy range (or explicit check if occult) | module_simple_triggers.py, scripts/scripts_01_game_hooks.py, scripts/scripts_02_world_economy.py |
| `itm_soulstealer` .. `itm_blunderbuss` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_spirit_armor` .. `itm_phoenix_bow` | 5 | OK (5 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_strange_armor` .. `itm_black_helmet` | 10 | BROKEN (Lab [622,419) -> 0) | **Bitmask `sns_itm_grp_strange_armor_to_black_helmet = 0x40` (10 items)** | scripts/scripts_01_game_hooks.py |
| `itm_sumpter_horse` .. `itm_arrows` | 7 | ECONOMY (SnS 7 vs Lab 9) | Use Lab economy range (or explicit check if occult) | scripts/scripts_02_world_economy.py |
| `itm_throwingskulls` .. `itm_guillotine` | 8 | OK (8 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_trowel` .. `itm_woodenhead` | 7 | OK (7 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_unicorn` .. `itm_poppetmaster` | 1 | OK (1 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_vampire_sword` .. `itm_wolfclaw` | 7 | BROKEN (Lab [3210,2593) -> 0) | **Bitmask `sns_itm_grp_vampire_sword_to_wolfclaw = 0x80` (7 items)** | scripts/scripts_01_game_hooks.py |
| `itm_wolfclaw` .. `itm_chrysalishead` | 7 | OK (7 exact) | Keep native range | scripts/scripts_01_game_hooks.py |
| `itm_wooden_shield` .. `itm_jarid` | 32 | ECONOMY (SnS 32 vs Lab 46) | Use Lab economy range (or explicit check if occult) | scripts/scripts_02_world_economy.py |
| `itm_wooden_stick` .. `itm_wooden_shield` | 84 | ECONOMY (SnS 84 vs Lab 125) | Use Lab economy range (or explicit check if occult) | scripts/scripts_02_world_economy.py |
| `itm_woodenhead` .. `itm_lamiahead` | 24 | OK (24 exact) | Keep native range | scripts/scripts_01_game_hooks.py |

## Lab Current Key Troop Anchor Positions (`ID_troops.py`)

- `trp_npc1` = `194`
- `trp_npc16` = `209`
- `trp_npc18` = `1205`
- `trp_npc22` = `1207`
- `trp_npc26` = `1180`
- `trp_npc27` = `1181`
- `trp_npc31` = `1189`
- `trp_npc32` = `1190`
- `trp_knight_6_1` = `316`
- `trp_knight_6_20` = `335`
- `trp_knight_1_1_wife` = `342`
- `trp_bonus_chest_1` = `825`
- `trp_bonus_chest_3` = `827`
