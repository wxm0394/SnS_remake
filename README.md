# SnS_remake (Solid & Shade Remake for Mount & Blade: Warband 1.174)

Linux-safe Warband 1.174 total conversion combining the complete **Solid & Shade** occult/necromancy campaign, storylines, special NPCs, rituals, hidden realms, and 80-track dark soundtrack with a six-faction Gothic-Industrial-Weird-West military, scene, and 92-commodity economy overhaul.

## Key Features (`v2.0-sns-merged`)
- **Complete Solid & Shade Campaign & Occult Systems (`SnS_ModuleSystem` `94ac77a` full port)**:
  - Full occult character creation (omens, birthdays, gravedigger/executioner/butcher/mummer/blind/convict/futurist backgrounds), 8-moonphase calendar (Friday, Oct 13, 1313/1413), necromancy, blood alchemy, cauldron rituals, bard songs, familiars, masks, tarot/ouija, corpse decay, plague progression, and 1,140+ event/camp/occult menus.
  - All 34 companions (`npc1..npc34`), 27 secret treasure chests (`bonus_chest_1..27`), 21 K6 Veil undead lords (`knight_6_1..21`), 15+ hidden realms & quests (Usherwood, Barter Town, Ivory Temple, Homestead/Hiraeth, Nightmare & Fairy Realms, Whalebelly, Graeae/Izanagi duels, Old Zendar, Four Ways Inn, Old Salt Mine), and 1,732 ported SnS dialogs.
  - Full Option-A 80-track Solid & Shade soundtrack + 63 occult SFX + `prsnt_hp_hud`, `prsnt_blindness`, and `prsnt_game_escape`.
  - Warband 1.174 strategic AI + `formations_v5` tactical AI (zero slot collisions) + K6 Veil hooks.
- **Six-Faction Military Overhaul & Aidenn 92-Goods Economy**:
  - **K1 (Inquisition / Steam-Arc)**: Girandoni M1780 Repeating Air Rifle (with pneumatic cylinder assembly), sonic/arc specialist troops, Fort Lasalle Napoleonic fortress with tethered observation balloons, Herrerian Toledo/Itras/Bamberg architecture.
  - **K2 (Tsarist White-Guard / Armored Diesel)**: Half-Diesel armored mounts, 1812 Russian `ranets` knapsacks, flamethrower & siege units.
  - **K3 (Weird-West Clockwork Marshals)**: Ghost-Town Marshal Brass Gatling Repeater, clockwork mounts, frontier towns & gunfighters.
  - **K4 (Innsmouth Abyssal Whalers)**: Whaling Guild capital with flensed sperm whale dockyard centerpiece, harpoon/abyssal infantry.
  - **K5 (Gothic Inquisition / Plague Order)**: Witch-hunter & inquisitorial troops, burning torches, flamethrowers, plague orders.
  - **K6 (The Veil / Solid & Shade Undead)**: 21 undead lords, Necropolis (`town_19`), occult arenas, and all Solid & Shade undead/cultist factions.
- **Automated Scene & `.sco` Pipelines**: SRML, WSC strongholds, Barbed Wire ports, Burgundian castles, and 86 Solid & Shade K6/Otherworld `.sco` scenes built cleanly via `build.sh`.

## Build
```bash
bash build.sh
```
(`build_lab.sh` is retained as a forwarding alias to `build.sh`.)

## Credits & Attribution
- **Solid & Shade** original mod by **N0ught** (rebuilt module system baseline: `SnS_ModuleSystem`).
- **Formations AI v5** by **Motomataru**.
- External community assets integrated for K1–K5 military & scene overhauls (SRML, WSC, Barbed Wire, 1860s Old America, ACW Revived, TLD, PoP, 1812 Russian Campaign, Burgundian/Kangxi architecture).

## Binary Assets
Heavy binary folders (`Resource/`, `Textures/`, `SceneObj/`, `Sounds/`, `Music/`) are excluded from Git and verified locally with Linux exact-case & DDS mipmap safety audits.
