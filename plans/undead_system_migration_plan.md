# SnS_Gothic_Lab Undead System Migration Plan (Strict Red-Line Edition)
## Migrate SolidAndShadeWB The_Unknown Undead Faction to fac_kingdom_6

**Objective:** Completely overwrite `fac_kingdom_6` in SnS_Gothic_Lab with the undead system from SolidAndShadeWB (The_Unknown), while strictly observing all absolute read-only red lines to protect K1~K5, existing human skins, particle effects, UI, and scene/party structures.

---

## 🚨 ABSOLUTE RED LINES (STRICTLY NON-NEGOTIABLE)

1. **K1~K5 Human Factions 100% Read-Only & Append-Only Indexing**:
   - ALL troops, lords, ladies, town NPCs, items, and `module_mission_templates.py` triggers for K1~K5 are strictly read-only.
   - ALL new K6 items and troops MUST BE APPENDED to the end of `module_items.py` and `module_troops.py`. NO existing ID/index shifts allowed!

2. **Existing Skins (`man` / `woman`) Strictly Locked**:
   - Index 0 (`man`) and Index 1 (`woman`) in `module_skins.py` are 100% untouchable.
   - **DO NOT IMPORT `myfaces.brf`** or any skin/body texture overrides that modify normal humans!
   - ONLY append 4 new undead skins (`corporeal_male`, `corporeal_female`, `incorporeal_male`, `incorporeal_female`) at indices 2~5.

3. **Particle Systems (`module_particle_systems.py`) Read-Only**:
   - ALL existing particle effects (firearm smoke, electro-arc, etc.) are 100% locked. DO NOT edit or overwrite `module_particle_systems.py`.

4. **No-Clobber File Copy & UI Exclusions**:
   - Copy BRF, DDS, and sound files from `SolidAndShadeWB` using No-Clobber strategy (never overwrite existing files).
   - **EXCLUDE UI/Interface BRFs**: DO NOT import `ss_main_menu`, `ss_loading`, `ss_pics`, `wb_ui_b`, `hud_hp_shadow`.

5. **No Scene / Party / Dialog / Map Modifications**:
   - **Phase 4 is CANCELLED**: DO NOT touch `module_parties.py`, `module_scenes.py`, or `module_dialogs.py`.
   - Map coordinates, city/castle/village party definitions, and scene definitions remain 100% unchanged.

---

## 📋 REVISED 3-STEP IMPLEMENTATION PLAN

### Step 1: Non-Clobber Resource Integration, Sound Definitions, and Skin Append (CURRENT TASK)
- [ ] Copy BRF, DDS, and sound files from `SolidAndShadeWB` using No-Clobber strategy (skip existing files, exclude UI BRFs).
- [ ] Append `load_mod_resource` declarations to `module.ini`.
- [ ] Append 9 `snd_corporeal_*` sound definitions to `module_sounds.py`.
- [ ] Append 4 undead skins (`corporeal_male`, `corporeal_female`, `incorporeal_male`, `incorporeal_female`) at indices 2~5 in `module_skins.py` (preserving `man` and `woman` at 0 & 1).
- [ ] Run `build_lab.sh` and verify clean build.

### Step 2: Append Undead Item Pool & Supernatural Troop Pool
- [ ] Scan `SolidAndShadeWB` for all undead items/equipment/mounts and supernatural troops (`undead1..4`, ghouls, fleshburners, golem, blood engine, shadow warriors, demons, vampires, werewolves, etc.).
- [ ] Append undead items to the end of `module_items.py`.
- [ ] Append supernatural support troops to the end of `module_troops.py`.

### Step 3: In-Place Overwrite K6 Troops, Lords (20 Gods), Ladies, and Region Walkers
- [ ] In-place overwrite `trp_sarranid_recruit..mamluke` (10 slots), 4 guard/deserter slots (`sarranid_messenger`, `sarranid_deserter`, `sarranid_prison_guard`, `sarranid_castle_guard`), and 3 MP AI slots with the undead core troop tree.
- [ ] Update `pt_kingdom_6_reinforcements_a..c` in `module_party_templates.py`.
- [ ] In-place overwrite `trp_kingdom_6_lord` → `Typhon`, `trp_kingdom_6_pretender` → `The Black Baron`.
- [ ] In-place overwrite 20 K6 lords (`trp_knight_6_1..20` → `Echidna` through `Atropos`) and 20 K6 ladies (`trp_kingdom_6_lady_1..20` → `Persephone` etc.).
- [ ] In-place overwrite K6 region (town_19..22, village_91..110) walkers, merchants, and town NPCs with undead outfits without touching party definitions.
- [ ] Run `build_lab.sh` and perform full verification.

---
*Plan updated on 2026-11-20 incorporating user's absolute red lines.*