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
    r"musket\b(?!.*winchester))",
    re.I,
)

_PERCUSSION_REVOLVER_RE = re.compile(
    r"(colt_?m?184[789]|colt_?m?185[15]|colt_?m?186[01]|colt_?army|colt_?navy|"
    r"colt_?dragoon|coltdragoon|colt_?walker|coltpocket|coltfargo|coltpolice|"
    r"remington_?1858|remington_?b|remington.*new_model|lemat|whitney|"
    r"beaumont|savage|starr|spiller|mortimer|percussion)",
    re.I,
)

_REAL_CROSSBOW_RE = re.compile(r"(crossbow|arbalest|ballista|xbow|prodd|hunter_crossbow|dartgun)", re.I)

# Populated at build time by apply_firearm_vfx_reloads_and_horse_ban(items)
MUZZLELOADER_ITEM_IDS = []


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

        # Strictly exclude special weapons (flamethrowers, air rifles, shotguns, gatlings/MGs, arc/harpoon)
        if _SPECIAL_EXCLUDED_RE.search(ident):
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
            is_muzzle = bool(_MUZZLELOADER_RE.search(ident)) and (ammo <= 1)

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
            (troop_get_slot, ":last_t", "trp_temp_array_a", 857),
            (try_begin),
                (lt, ":now_t", ":last_t"),
                (troop_set_slot, "trp_temp_array_a", 856, 0),
                (assign, ":last_t", -10),
                (troop_set_slot, "trp_temp_array_a", 857, -10),
            (try_end),
            (troop_get_slot, ":is_act", "trp_temp_array_a", 856),
            (store_sub, ":dt_p", ":now_t", ":last_t"),
            (this_or_next | eq, ":is_act", 1),
            (ge, ":dt_p", 4),
        ],
        [
            (store_mission_timer_a, ":now_t"),
            (troop_get_slot, ":is_act", "trp_temp_array_a", 856),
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
                (troop_set_slot, "trp_temp_array_a", 856, 1),
            (try_end),
            (troop_set_slot, "trp_temp_array_a", 857, ":now_t"),
        ],
    )
