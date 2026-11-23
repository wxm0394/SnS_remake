# SnS Remake — `SnS_Gothic_Lab` Baseline

Mount & Blade: Warband (Linux-safe) total-conversion laboratory for **Solid & Shade Remake** (`SnS_Gothic_Lab`).

## Current Baseline (`v1-5factions-gear-complete`)
- **5 Human Kingdoms Equipment, Troops & Mounts Overhaul (Complete & Verified)**:
  - **K1 Swadia (Inquisition / Steam-Arc)**: Girandoni M1780 Repeating Air Rifle (20-shot, cold mist & air-rifle audio), repeating hand-crossbows (`DE_hand_crossbow`, pneumatic 6-shot lantern-sister xbow, pistol aim + crossbow reload, zero-float bolts), PoP Silver Knight Lance, muted Brass Censer Flail VFX.
  - **K2 Vaegirs (Tsarist White-Guard / Armored Train Diesel)**: Half-Diesel Warhorse (+15% widened rear armored carriage, soot-blackened exhaust stacks, irregular flaking WWI iron-oxide rust), authentic *1812 Russian Campaign* black-leather `ranets` knapsacks grafted onto T3 `vaegir_skirmisher` & T4 `vaegir_archer`.
  - **K3 Khergits (Weird-West Clockwork Marshals)**: Reverted balanced coat armors, Ghost-Town Marshal Brass Gatling Repeater (standing pose, retractable tripod, ~333 RPM full-auto `add_missile`, 2×16 twin-drum ammo belt `itm_k3_gelin_ammo_belt` before melee saber switch), single-target shield-breaking bolas.
  - **K4 Nords (Innsmouth Abyssal Whalers)** & **K5 Rhodoks (Gothic Plague / Inquisition)** & **K6 Undead (Solid & Shade)** + **Neutral Mercenaries** (Lantern Sisters, Frontier Guards).
- **Automated Scene Prop & `.sco` Pipelines**: SRML, WSC 13 Strongholds, Barbed Wire P1 Ports, SnS K6 Otherworld hooks inside `build_lab.sh`.
- **Next Phase**: K1–K5 real city (`town_1..18`) & castle (`castle_1..40`) scene reskinning, followed by final merge with `SolidAndShade_Rebuilt/SnS_ModuleSystem`.

## Build
```bash
bash build_lab.sh
```

## Binary Assets
Heavy binary folders (`Resource/`, `Textures/`, `SceneObj/`, `Sounds/`, `Music/`) are excluded from Git and pinned by `ASSET_MANIFEST.sha256` (local offline archive: `_SnS_Lab_Backups/milestone_v1_5factions_gear_complete.tar.zst`).
