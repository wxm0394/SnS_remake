# -*- coding: utf-8 -*-
"""
SnS_remake Firearm VFX (18th Appenninica), Reload Separation (La_Triple_Alianza + Between Empires),
Era-Tiered Reload Speeds (Option B), and Civil-War Mounted Rifle Ban.
===================================================================================================
1. Regular Firearms & Cowboy Grenades -> 18th Appenninica particle systems & impact/blast sounds
   (strictly excludes flamethrowers, air rifles, shotguns/blunderbusses/trench guns, gatlings/MGs/SMGs,
    galvanic/arc/plasma guns, harpoon guns, gas/smoke/molotov bombs).
2. Reload Animations (NO shooting animations touched):
   - Crossbows (26 real crossbows): untouched (`anim_reload_crossbow`).
   - Pistols & Revolvers: `itcf_reload_pistol` -> `lta_reload_pistol` (0..43, 2.5s).
   - Breech-loaders, Bolt/Lever Repeaters, Carbines: `itcf_reload_musket` -> `be_reload_rifle2` (0..13, 2.0s).
   - Muzzle-loaders (flintlock/percussion long muskets): `itcf_reload_musket` + mission trigger swap to
     `anim_reload_musket_full` -> `lta_man_reload` (0..340, 2.5s standing ramrod).
3. Era-Tiered Reload Speeds (Option B, referenced to La_Triple_Alianza):
   - Muzzle-loader single-shot rifle: 25
   - Muzzle-loader carbine:           30
   - Breech-loader single-shot rifle: 35
   - Repeating / bolt / lever rifle:  36
   - Breech-loader carbine:           38
   - Repeating carbine / shorty:      40
   - Single-shot pistol:              36
   - Percussion cap-and-ball revolver:26
   - Cartridge revolver / pistol:     35
4. Mounted Rifle Ban (American Civil War rule):
   - Every full-length rifle gets `itp_cant_use_on_horseback`.
   - Only carbines, shortys/mare's-legs, and pistols/revolvers remain usable on horseback.
"""

import re
from header_common import *
from header_items import *
from header_operations import *
from header_triggers import *
from core.shared_constants import (
    SLOT_PERF_AOE_RANGE_ACTIVE,
    SLOT_PERF_AOE_RANGE_LAST_T,
    SLOT_PERF_MUZZLE_ACTIVE,
    SLOT_PERF_MUZZLE_LAST_T,
)
from module_constants import (
    slot_agent_tear_gas_recover_time,
    slot_agent_vas_toxic_expire,
    slot_item_aoe_max_fire_dist_cm,
)

_SPECIAL_EXCLUDED_RE = re.compile(
    r"(flame|napalm|ashmaker|particle_thrower|particle thrower|phosphorus|"
    r"air_rifle|air rifle|pneumatic|"
    r"shotgun|blunderbus|trench|coach|sawnoff.*shotgun|sawn.?off.*shotgun|vitzland_sawnoff|handcannon|eight.?gauge|"
    r"gatling|gelin|_mg_|_lmg_|_smg_|\bhmg\b|mg08|gatgun|ratling|auto_cannon|machine.?gun|machine.?pistol|"
    r"assault|ak47|m4a1|scar|uzi|cannon|leadbelcher|"
    r"plasma|arc_|_arc\b|voltaic|galvanic|tesla|harpoon|dartgun|warpstone|experimental|"
    r"clockwork_music_box|gramophone|acoustic|sonic|fistofthegods|lightningballs|"
    r"hand_xbow|hand_crossbow|"
    r"steam_polehammer|organ_gun|"
    r"steam_zhong_ci_dao_17|steam_chang_dao_32|steam_chang_dao_33)",
    re.I,
)

# Cowboy grenades whose ti_on_missile_hit does NOT already call script_kherg_create_explosion
# (kherg_dynamite & kherg_dynamite_big emit 18th Appenninica shell VFX inside script_kherg_create_explosion)
_COWBOY_GRENADE_IDS = {
    "wf_dynamite",
    "wf_dynamite_big",
    "bw_sp_grenade_dyna",
    "bw_scn_grenade",
    "bw_scn_grenade_frag",
}

_BOLT_CARTRIDGE_RE = re.compile(r"^(wf_cartridges_bolts.*|canister_ammo)$", re.I)

_EXCLUDED_BULLET_RE = re.compile(
    r"(flame|fuel|gas|napalm|phosphorus|plasma|arc|voltaic|galvanic|harpoon|arrow|"
    r"warpstone|cannon|shell|grenade|shotgun|buckshot|pellet|birdshot|slug|"
    r"gelin_ammo|sonic|acoustic|lightningballs|hand_xbow_bolts|steam_chang_dao_33|steam_canister|organ_shot)",
    re.I,
)

_CARBINE_RE = re.compile(
    r"(carbine|karabin|shorty|mare.?s.?leg|musketoon|sawn.?off|horse\b|arquebus_melee)",
    re.I,
)

_MUZZLELOADER_RE = re.compile(
    r"(flintlock|enfield_2band|enfield_3band|enfield_carbine|springfield_musket|"
    r"pirate_musket|rifle_short_musket|rifle_kislev_musket|short_musket|"
    r"jezzail|warplock|brown_bess|m1777|baker_rifle|steam_chang_dao|rifle_carbine|"
    r"(?<!winchester_)musket\b)",
    re.I,
)

_PERCUSSION_REVOLVER_RE = re.compile(
    r"(colt_?m?184[789]|colt_?m?185[15]|colt_?m?186[01]|colt_?army|colt_?navy|"
    r"colt_?dragoon|coltdragoon|colt_?walker|coltpocket|coltfargo|coltpolice|"
    r"remington_?1858|remington_?b|remington.*new_model|lemat|whitney|"
    r"beaumont|savage|starr|spiller|mortimer|percussion)",
    re.I,
)

# Cavalry mounted shooting accuracy modifier: 80 = -20% accuracy (+20% reticule bloom on horseback)
MOUNTED_ACCURACY_MODIFIER = 80

# Non-firearm props / hand-crossbows that happen to use pistol/musket item types
_NON_FIREARM_PROP_RE = re.compile(
    r"(hand_xbow|hand_crossbow|dartgun|harpoon|clockwork_music_box|gramophone|acoustic|sonic|fistofthegods|lightningballs)",
    re.I,
)

_REAL_CROSSBOW_RE = re.compile(r"(crossbow|arbalest|ballista|xbow|prodd|hunter_crossbow|dartgun)", re.I)

# Populated at build time by apply_firearm_vfx_reloads_and_horse_ban(items)
MUZZLELOADER_ITEM_IDS = []

# Short-range AoE weapons whose AI firing range is capped at 140% of effective range (cm)
# to prevent wasting ammo at long range. Populated at build time by apply_firearm_vfx_reloads_and_horse_ban.
SHORT_RANGE_AOE_MAX_FIRE_DIST_CM = {}

_SHORT_AOE_FLAMER_RE = re.compile(
    r"(flame|napalm|ashmaker|particle_thrower|particle thrower|phosphorus|steam_polehammer_jet)",
    re.I,
)
_SHORT_AOE_SONIC_RE = re.compile(
    r"(clockwork_music_box|gramophone|acoustic|sonic)",
    re.I,
)
_SHORT_AOE_SHOTGUN_RE = re.compile(
    r"(shotgun|blunderbus|trench|coachgun|coach_shotgun|sawnoff|sawn.?off|handcannon|eight.?gauge)",
    re.I,
)
_SHORT_AOE_COMPACT_SHOTGUN_RE = re.compile(
    r"(sawnoff|sawn.?off|handcannon|blunderbus|coach|short_old|short\b)",
    re.I,
)


def _extract_inline_aoe_range_cm(item_tuple) -> int:
    """Detect explicit `(le, ':ly', N)` cone-range limits inside ti_on_weapon_attack (cm)."""
    trigs = item_tuple[8] if len(item_tuple) > 8 and isinstance(item_tuple[8], list) else []
    best = 0
    for trig in trigs:
        if not (isinstance(trig, tuple) and len(trig) >= 2 and trig[0] == ti_on_weapon_attack):
            continue
        for op in trig[1]:
            if isinstance(op, tuple) and len(op) >= 3 and op[0] == le and op[1] == ":ly" and isinstance(op[2], int):
                if 200 <= op[2] <= 3000:
                    best = max(best, op[2])
    return best


def _classify_short_range_aoe_cap_cm(item_tuple) -> int:
    """Return 140% effective-range fire-discipline cap in cm (0 if not a short-range AoE weapon)."""
    iid, iname, flags = item_tuple[0], item_tuple[1], item_tuple[3]
    itype = flags & 0xFF
    if itype not in (itp_type_pistol, itp_type_musket, itp_type_crossbow):
        return 0
    low_id = iid.lower()
    if low_id.endswith("_melee") or "winchester_shorty" in low_id:
        return 0
    ident = f"{iid} {iname}"
    is_flamer = bool(_SHORT_AOE_FLAMER_RE.search(ident))
    is_sonic = bool(_SHORT_AOE_SONIC_RE.search(ident))
    is_shotgun = bool(_SHORT_AOE_SHOTGUN_RE.search(ident)) and ("winchester_shorty" not in low_id)
    if not (is_flamer or is_sonic or is_shotgun):
        return 0

    # 1. Exact 140% of inline script cone range if present (e.g. 660->924, 820->1148, 920->1288, 980->1372)
    inline_cm = _extract_inline_aoe_range_cm(item_tuple)
    if inline_cm > 0:
        return int(round(inline_cm * 1.4))

    # 2. Class-based 140% effective range defaults (cm)
    if is_flamer:
        return 1260  # ~9.0m effective -> 12.6m (140%)
    if is_sonic:
        return 1190  # ~8.5m effective -> 11.9m (140%)
    if itype == itp_type_pistol or _SHORT_AOE_COMPACT_SHOTGUN_RE.search(ident):
        return 1680  # ~12.0m effective (sawed-off/blunderbuss/handcannon/coachgun) -> 16.8m (140%)
    return 2240      # ~16.0m effective (full-length trench/pump/plasma shotgun) -> 22.4m (140%)



def _replace_stat_field(stats_int: int, shift: int, new_val: int) -> int:
    mask = 0xFF << shift
    return (stats_int & ~mask) | ((new_val & 0xFF) << shift)


def _set_speed_rating(stats_int: int, new_spd: int) -> int:
    # spd_rtng(x) = x << iwf_spd_rtng_bits (usually 16? compute directly from spd_rtng(1)!)
    shift = (spd_rtng(1)).bit_length() - 1
    return _replace_stat_field(stats_int, shift, new_spd)


def _set_max_ammo(stats_int: int, new_ammo: int) -> int:
    shift = (max_ammo(1)).bit_length() - 1
    return _replace_stat_field(stats_int, shift, new_ammo)


def _extract_existing_sounds(ops_list):
    """Preserve existing firearm gunshot play_sound calls while stripping legacy smoke/flash bursts."""
    kept_sounds = []
    other_ops = []
    for op in ops_list:
        if not isinstance(op, tuple) or len(op) == 0:
            continue
        code = op[0] & 0xFFFF
        if code in (play_sound, play_sound_at_position):
            kept_sounds.append(op)
        elif code in (particle_system_burst, position_move_x, position_move_y, position_move_z, copy_position, init_position):
            # Drop legacy muzzle-offset & particle bursts; replaced cleanly by 18th Appenninica layout
            continue
        else:
            other_ops.append(op)
    return kept_sounds, other_ops


def _build_musket_attack_ops(existing_ops, is_carbine: bool):
    kept_sounds, other_ops = _extract_existing_sounds(existing_ops)
    if not kept_sounds:
        kept_sounds = [(play_sound, "snd_pistol_shot")]
    muzzle_y = 105 if is_carbine else 142
    pan_y = 68 if is_carbine else 92
    smoke_cnt = 6 if is_carbine else 4
    ops = list(kept_sounds) + list(other_ops) + [
        (copy_position, pos2, pos1),
        (position_move_x, pos1, 1),
        (position_move_y, pos1, muzzle_y),
        (position_move_x, pos2, 4),
        (position_move_y, pos2, pan_y),
        (particle_system_burst, "psys_app_musket_smoke", pos1, smoke_cnt),
        (particle_system_burst, "psys_app_musket_longsmoke", pos1, 2),
        (particle_system_burst, "psys_app_musket_flash", pos1, 1),
        (particle_system_burst, "psys_app_musket_pansmoke", pos2, 4),
        (particle_system_burst, "psys_app_pistol_panflash", pos2, 1),
    ]
    return ops


def _build_pistol_attack_ops(existing_ops):
    kept_sounds, other_ops = _extract_existing_sounds(existing_ops)
    if not kept_sounds:
        kept_sounds = [(play_sound, "snd_pistol_shot")]
    ops = list(kept_sounds) + list(other_ops) + [
        (copy_position, pos2, pos1),
        (position_move_x, pos1, 28),
        (position_move_y, pos1, 46),
        (position_move_x, pos2, 24),
        (position_move_y, pos2, 28),
        (particle_system_burst, "psys_app_pistol_smoke", pos1, 8),
        (particle_system_burst, "psys_app_pistol_flash", pos1, 6),
        (particle_system_burst, "psys_app_pistol_pansmoke", pos2, 5),
        (particle_system_burst, "psys_app_pistol_panflash", pos2, 1),
    ]
    return ops


def _upsert_trigger(triggers_list, trig_key, new_ops, prepend=False):
    trigs = list(triggers_list) if isinstance(triggers_list, list) else []
    for i, t in enumerate(trigs):
        if isinstance(t, tuple) and len(t) >= 2 and t[0] == trig_key:
            if prepend:
                trigs[i] = (trig_key, list(new_ops) + list(t[1]))
            else:
                trigs[i] = (trig_key, list(new_ops))
            return trigs
    trigs.append((trig_key, list(new_ops)))
    return trigs


def _get_existing_trigger_ops(triggers_list, trig_key):
    if not isinstance(triggers_list, list):
        return []
    for t in triggers_list:
        if isinstance(t, tuple) and len(t) >= 2 and t[0] == trig_key:
            return list(t[1])
    return []


def apply_firearm_vfx_reloads_and_horse_ban(items):
    """Mutate items list in-place for regular firearms, bullets, and cowboy grenades."""
    MUZZLELOADER_ITEM_IDS.clear()
    SHORT_RANGE_AOE_MAX_FIRE_DIST_CM.clear()
    stats = {
        "muzzle_rifles": 0,
        "breech_rifles": 0,
        "repeat_rifles": 0,
        "carbines": 0,
        "pistols": 0,
        "revolvers": 0,
        "bullets": 0,
        "grenades": 0,
        "excluded_specials": 0,
        "standing_reload_enforced": 0,
        "short_aoe_range_capped": 0,
    }

    for idx, it in enumerate(items):
        iid = it[0]
        iname = it[1]
        flags = it[3]
        caps = it[4]
        stat_val = it[6]
        itype = flags & 0xFF
        ident = f"{iid} {iname}"

        # 1. Cowboy Grenades / Dynamite -> 18th Appenninica shell blast VFX + sound
        if iid in _COWBOY_GRENADE_IDS:
            new_it = list(it)
            while len(new_it) < 9:
                new_it.append([])
            blast_ops = [
                (play_sound_at_position, "snd_app_shell_explosion", pos1),
                (particle_system_burst, "psys_app_shell_smoke", pos1, 3),
                (particle_system_burst, "psys_app_shell_longsmoke", pos1, 1),
                (particle_system_burst, "psys_app_shell_flash", pos1, 1),
                (particle_system_burst, "psys_app_shell_rockets", pos1, 1),
                (particle_system_burst, "psys_app_shell_dirtsplosion", pos1, 1),
            ]
            # Preserve existing damage script in ti_on_missile_hit!
            new_it[8] = _upsert_trigger(new_it[8], ti_on_missile_hit, blast_ops, prepend=True)
            items[idx] = new_it
            stats["grenades"] += 1
            continue

        # 2. Regular Bullet / Rifle Cartridge Ammo -> 18th Appenninica ground impact splatter
        # Includes both itp_type_bullets AND Western Frontier / canister itp_type_bolts rifle cartridges!
        if itype == itp_type_bullets or (itype == itp_type_bolts and _BOLT_CARTRIDGE_RE.match(iid)):
            if _EXCLUDED_BULLET_RE.search(ident):
                continue
            new_it = list(it)
            while len(new_it) < 9:
                new_it.append([])
            hit_ops = [
                (particle_system_burst, "psys_app_bullet_dirt", pos1, 4),
                (particle_system_burst, "psys_app_bullet_dust", pos1, 2),
                (particle_system_burst, "psys_app_bullet_dirtsplosion", pos1, 1),
                (play_sound_at_position, "snd_app_bullet_hit_ground", pos1),
            ]
            new_it[8] = _upsert_trigger(new_it[8], ti_on_missile_hit, hit_ops, prepend=True)
            items[idx] = new_it
            stats["bullets"] += 1
            continue

        # 3. Determine if item is a Firearm (pistol, musket, OR WF firearm stored under itp_type_crossbow)
        is_pistol = (itype == itp_type_pistol) or (itype == itp_type_musket and "pistol" in iid.lower())
        is_musket = (itype == itp_type_musket) and (not is_pistol)
        is_gun_xbow = (itype == itp_type_crossbow) and (not _REAL_CROSSBOW_RE.search(ident))
        if not (is_pistol or is_musket or is_gun_xbow):
            continue

        # Napoleonic Wars standing-reload rule for ALL firearms on foot (rifles, muskets,
        # carbines, pistols, revolvers, shotguns, arc/plasma guns, etc.), while allowing
        # cavalry to reload while moving on horseback (do NOT set itp_cant_reload_while_moving_mounted).
        # Real crossbows & non-firearm props are untouched.
        aoe_cap_cm = _classify_short_range_aoe_cap_cm(it)
        if aoe_cap_cm > 0:
            SHORT_RANGE_AOE_MAX_FIRE_DIST_CM[iid] = aoe_cap_cm
            stats["short_aoe_range_capped"] += 1

        if not _NON_FIREARM_PROP_RE.search(ident):
            flags = (flags | itp_cant_reload_while_moving) & ~itp_cant_reload_while_moving_mounted
            stats["standing_reload_enforced"] += 1

        # Strictly exclude special weapons from Appenninica VFX / era speed rewrites,
        # while STILL persisting itp_cant_reload_while_moving on shotguns, arc guns, etc.
        if _SPECIAL_EXCLUDED_RE.search(ident):
            if flags != it[3]:
                new_it = list(it)
                new_it[3] = flags
                items[idx] = new_it
            stats["excluded_specials"] += 1
            continue

        # Fix legacy 0-ammo items (e.g. w1866_* revolvers / bnw_* rifles)
        ammo = get_max_ammo(stat_val)
        if ammo <= 0:
            if is_pistol and not re.search(r"flintlock|boot|single|m1842|rollingblock|pure_c", ident, re.I):
                ammo = 6
                stat_val = _set_max_ammo(stat_val, 6)
            else:
                ammo = 1
                stat_val = _set_max_ammo(stat_val, 1)

        new_it = list(it)
        while len(new_it) < 9:
            new_it.append([])

        if is_pistol:
            # Pistols & Revolvers: La_Triple_Alianza reload_pistol (0..43, 2.5s) + Appenninica pistol VFX
            caps = (caps & ~itcf_reload_mask) | itcf_reload_pistol
            if ammo <= 1:
                new_spd = 36
                stats["pistols"] += 1
            elif _PERCUSSION_REVOLVER_RE.search(ident):
                new_spd = 26
                stats["revolvers"] += 1
            else:
                new_spd = 35
                stats["revolvers"] += 1
            stat_val = _set_speed_rating(stat_val, new_spd)
            old_atk = _get_existing_trigger_ops(new_it[8], ti_on_weapon_attack)
            new_it[8] = _upsert_trigger(new_it[8], ti_on_weapon_attack, _build_pistol_attack_ops(old_atk))
        else:
            # Long Rifles & Carbines
            is_carbine = bool(_CARBINE_RE.search(ident))
            is_muzzle = (
                bool(_MUZZLELOADER_RE.search(ident))
                and (ammo <= 1)
                and ("winchester" not in ident.lower())
                and (not iid.lower().endswith("_melee"))
            )

            # Use itcf_reload_musket for ALL long guns & carbines (preserves real crossbows on itcf_reload_crossbow!)
            caps = (caps & ~itcf_reload_mask) | itcf_reload_musket

            if is_carbine:
                # Carbines allowed on horseback; breech-load reload_rifle2 avoids ramrod-through-horse-neck!
                flags = flags & ~(itp_cant_use_on_horseback | itp_cant_reload_on_horseback)
                if ammo > 1:
                    new_spd = 40
                elif is_muzzle:
                    new_spd = 30
                else:
                    new_spd = 38
                stats["carbines"] += 1
            else:
                # Full-length rifles: strictly BANNED on horseback (American Civil War rule)!
                flags = flags | itp_cant_use_on_horseback
                if is_muzzle:
                    new_spd = 25
                    MUZZLELOADER_ITEM_IDS.append(iid)
                    stats["muzzle_rifles"] += 1
                elif ammo <= 1:
                    new_spd = 35
                    stats["breech_rifles"] += 1
                else:
                    new_spd = 36
                    stats["repeat_rifles"] += 1

            stat_val = _set_speed_rating(stat_val, new_spd)
            old_atk = _get_existing_trigger_ops(new_it[8], ti_on_weapon_attack)
            new_it[8] = _upsert_trigger(new_it[8], ti_on_weapon_attack, _build_musket_attack_ops(old_atk, is_carbine))

        new_it[3] = flags
        new_it[4] = caps
        new_it[6] = stat_val
        items[idx] = new_it

    return stats


def build_muzzleloader_ramrod_trigger():
    """Lightweight battle trigger: when a foot soldier enters `anim_reload_musket` holding a
    muzzle-loading musket/rifle, swap their reload animation to `anim_reload_musket_full`
    (`lta_man_reload` 0..340 standing ramrod), while breech-loaders & carbines keep `be_reload_rifle2`."""
    if not MUZZLELOADER_ITEM_IDS:
        return (10.0, 0, 0, [(eq, 1, 0)], [])

    match_ops = []
    n = len(MUZZLELOADER_ITEM_IDS)
    for i, iid in enumerate(MUZZLELOADER_ITEM_IDS):
        it_ref = f"itm_{iid}"
        if i < n - 1:
            match_ops.append((this_or_next | eq, ":wielded", it_ref))
        else:
            match_ops.append((eq, ":wielded", it_ref))

    return (
        0.25, 0, 0,
        [
            (store_mission_timer_a, ":now_t"),
            (troop_get_slot, ":last_t", "trp_temp_array_a", SLOT_PERF_MUZZLE_LAST_T),
            (try_begin),
                (lt, ":now_t", ":last_t"),
                (troop_set_slot, "trp_temp_array_a", SLOT_PERF_MUZZLE_ACTIVE, 0),
                (assign, ":last_t", -10),
                (troop_set_slot, "trp_temp_array_a", SLOT_PERF_MUZZLE_LAST_T, -10),
            (try_end),
            (troop_get_slot, ":is_act", "trp_temp_array_a", SLOT_PERF_MUZZLE_ACTIVE),
            (store_sub, ":dt_p", ":now_t", ":last_t"),
            (this_or_next | eq, ":is_act", 1),
            (ge, ":dt_p", 4),
        ],
        [
            (store_mission_timer_a, ":now_t"),
            (troop_get_slot, ":is_act", "trp_temp_array_a", SLOT_PERF_MUZZLE_ACTIVE),
            (assign, ":found_muzzle", 0),
            (try_for_agents, ":ag"),
                (agent_is_alive, ":ag"),
                (agent_is_human, ":ag"),
                (try_begin),
                    (eq, ":is_act", 0),
                    (eq, ":found_muzzle", 0),
                    (agent_get_wielded_item, ":wielded", ":ag", 0),
                    (gt, ":wielded", 0),
                    (try_begin),
                        *match_ops,
                        (assign, ":found_muzzle", 1),
                    (try_end),
                (try_end),
                (agent_get_animation, ":anim_ch1", ":ag", 1),
                (agent_get_animation, ":anim_ch0", ":ag", 0),
                (this_or_next | eq, ":anim_ch1", "anim_reload_musket"),
                (eq, ":anim_ch0", "anim_reload_musket"),
                (agent_get_wielded_item, ":wielded", ":ag", 0),
                (gt, ":wielded", 0),
                (try_begin),
                    *match_ops,
                    (assign, ":found_muzzle", 1),
                    (agent_set_animation, ":ag", "anim_reload_musket_full", 1),
                (try_end),
            (try_end),
            (try_begin),
                (eq, ":found_muzzle", 1),
                (troop_set_slot, "trp_temp_array_a", SLOT_PERF_MUZZLE_ACTIVE, 1),
            (try_end),
            (troop_set_slot, "trp_temp_array_a", SLOT_PERF_MUZZLE_LAST_T, ":now_t"),
        ],
    )


def build_mounted_accuracy_penalty_triggers():
    """Zero-polling event-driven triggers enforcing +20% mounted shooting reticule bloom
    (agent_set_accuracy_modifier = 80 while mounted, restored to 100 on dismount or horse death).
    Preserves stronger active toxic/tear-gas debuffs without overwriting them."""
    return [
        # 1. Spawn on horseback -> apply mounted accuracy penalty immediately
        (
            ti_on_agent_spawn, 0, 0, [],
            [
                (store_trigger_param_1, ":ag"),
                (agent_is_human, ":ag"),
                (agent_get_horse, ":horse", ":ag"),
                (ge, ":horse", 0),
                (agent_set_accuracy_modifier, ":ag", MOUNTED_ACCURACY_MODIFIER),
            ],
        ),
        # 2. Mount a horse mid-battle -> apply mounted accuracy penalty (unless under toxic/gas debuff)
        (
            ti_on_agent_mount, 0, 0, [],
            [
                (store_trigger_param_1, ":ag"),
                (agent_is_human, ":ag"),
                (agent_get_slot, ":tox_exp", ":ag", slot_agent_vas_toxic_expire),
                (eq, ":tox_exp", 0),
                (agent_get_slot, ":gas_rec", ":ag", slot_agent_tear_gas_recover_time),
                (eq, ":gas_rec", 0),
                (agent_set_accuracy_modifier, ":ag", MOUNTED_ACCURACY_MODIFIER),
            ],
        ),
        # 3. Dismount -> restore baseline 100% accuracy (unless under toxic/gas debuff)
        (
            ti_on_agent_dismount, 0, 0, [],
            [
                (store_trigger_param_1, ":ag"),
                (agent_is_human, ":ag"),
                (agent_get_slot, ":tox_exp", ":ag", slot_agent_vas_toxic_expire),
                (eq, ":tox_exp", 0),
                (agent_get_slot, ":gas_rec", ":ag", slot_agent_tear_gas_recover_time),
                (eq, ":gas_rec", 0),
                (agent_set_accuracy_modifier, ":ag", 100),
            ],
        ),
        # 4. Horse killed/wounded under rider -> restore rider's baseline 100% accuracy
        (
            ti_on_agent_killed_or_wounded, 0, 0, [],
            [
                (store_trigger_param_1, ":dead_ag"),
                (neg | agent_is_human, ":dead_ag"),
                (agent_get_rider, ":rider", ":dead_ag"),
                (ge, ":rider", 0),
                (agent_is_alive, ":rider"),
                (agent_get_slot, ":tox_exp", ":rider", slot_agent_vas_toxic_expire),
                (eq, ":tox_exp", 0),
                (agent_get_slot, ":gas_rec", ":rider", slot_agent_tear_gas_recover_time),
                (eq, ":gas_rec", 0),
                (agent_set_accuracy_modifier, ":rider", 100),
            ],
        ),
    ]


def build_short_range_aoe_fire_discipline_triggers():
    """AI fire-discipline for short-range AoE weapons (flamethrowers, sonic projectors, shotguns):
    - Initializes item slot `slot_item_aoe_max_fire_dist_cm` (140% effective range) once before mission start.
    - Every 0.35s (with 4s lazy-active idle gate when no AoE weapon is on the field), checks each non-player AI
      wielding a capped short-range AoE weapon via O(1) `agent_ai_get_cached_enemy`: if the nearest enemy is
      beyond 140% effective range, cancels the attack action (`agent_set_attack_action, -2, 1`) so AI holds fire
      and advances instead of wasting ammo on thin air."""
    if not SHORT_RANGE_AOE_MAX_FIRE_DIST_CM:
        return []

    init_ops = [
        (item_set_slot, f"itm_{iid}", slot_item_aoe_max_fire_dist_cm, cap_cm)
        for iid, cap_cm in sorted(SHORT_RANGE_AOE_MAX_FIRE_DIST_CM.items())
    ]

    return [
        (ti_before_mission_start, 0, 0, [], init_ops),
        (
            0.35, 0, 0,
            [
                (store_mission_timer_a, ":now_t"),
                (troop_get_slot, ":last_t", "trp_temp_array_a", SLOT_PERF_AOE_RANGE_LAST_T),
                (try_begin),
                    (lt, ":now_t", ":last_t"),
                    (troop_set_slot, "trp_temp_array_a", SLOT_PERF_AOE_RANGE_ACTIVE, 0),
                    (assign, ":last_t", -10),
                    (troop_set_slot, "trp_temp_array_a", SLOT_PERF_AOE_RANGE_LAST_T, -10),
                (try_end),
                (troop_get_slot, ":is_act", "trp_temp_array_a", SLOT_PERF_AOE_RANGE_ACTIVE),
                (store_sub, ":dt_p", ":now_t", ":last_t"),
                (this_or_next | eq, ":is_act", 1),
                (ge, ":dt_p", 4),
            ],
            [
                (store_mission_timer_a, ":now_t"),
                (assign, ":found_aoe", 0),
                (try_for_agents, ":ag"),
                    (agent_is_alive, ":ag"),
                    (agent_is_human, ":ag"),
                    (agent_is_non_player, ":ag"),
                    (agent_get_wielded_item, ":wielded", ":ag", 0),
                    (gt, ":wielded", 0),
                    (item_get_slot, ":max_cm", ":wielded", slot_item_aoe_max_fire_dist_cm),
                    (gt, ":max_cm", 0),
                    (assign, ":found_aoe", 1),
                    (agent_get_ammo, ":rem_ammo", ":ag", 0),
                    (gt, ":rem_ammo", 0),
                    (agent_get_attack_action, ":atk_act", ":ag"),
                    (eq, ":atk_act", 1),
                    (assign, ":en_dist", 99999),
                    (agent_ai_get_cached_enemy, ":en", ":ag", 0),
                    (try_begin),
                        (ge, ":en", 0),
                        (agent_is_active, ":en"),
                        (agent_is_alive, ":en"),
                        (agent_get_position, pos61, ":ag"),
                        (agent_get_position, pos62, ":en"),
                        (get_distance_between_positions, ":en_dist", pos61, pos62),
                    (try_end),
                    (try_begin),
                        (gt, ":en_dist", ":max_cm"),
                        (agent_set_attack_action, ":ag", -2, 1),
                    (try_end),
                (try_end),
                (try_begin),
                    (eq, ":found_aoe", 1),
                    (troop_set_slot, "trp_temp_array_a", SLOT_PERF_AOE_RANGE_ACTIVE, 1),
                (try_end),
                (troop_set_slot, "trp_temp_array_a", SLOT_PERF_AOE_RANGE_LAST_T, ":now_t"),
            ],
        ),
    ]
