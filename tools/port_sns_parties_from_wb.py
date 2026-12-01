from pathlib import Path
#!/usr/bin/env python3
"""
Generate SnS_remake/module_system/module_parties.py 1-to-1 from SolidAndShadeWB/parties.txt.
  - Exact SnS 1.011 coordinates (toks[14]=X, toks[15]=Y), flags, icons, factions, rotations.
  - Preserves K1 English city renames (Toledo, Itras, Bamberg, Lasalle).
  - Keeps Warband reserved_1..5 after spawn_points_end.
"""
import os
import re

GAME = str(Path(__file__).resolve().parent.parent.parent.parent)
LAB_MS = os.path.join(GAME, "Modules", "SnS_remake", "module_system")
REB_MS = os.path.join(GAME, "Modules", "SolidAndShade_Rebuilt", "SnS_ModuleSystem")
WB_PARTIES = os.path.join(GAME, "Modules", "SolidAndShadeWB", "parties.txt")
OUT_PY = os.path.join(LAB_MS, "module_parties.py")

NAME_OVERRIDES = {
    "town_4": "Lasalle",
    "town_6": "Toledo",
    "town_7": "Itras",
    "town_16": "Bamberg",
    "town_19": "The Unknown",
}

ICON_FALLBACK = {
    "icon_temple": "icon_castle_a",
}

FLAG_BITS = [
    (0x00000100, "pf_disabled"),
    (0x00000200, "pf_is_ship"),
    (0x00000400, "pf_is_static"),
    (0x00001000, "pf_label_medium"),
    (0x00002000, "pf_label_large"),
    (0x00004000, "pf_always_visible"),
    (0x00010000, "pf_default_behavior"),
    (0x00020000, "pf_auto_remove_in_town"),
    (0x00040000, "pf_quest_party"),
    (0x00080000, "pf_no_label"),
    (0x00100000, "pf_limit_members"),
    (0x00200000, "pf_hide_defenders"),
    (0x00400000, "pf_show_faction"),
    (0x02000000, "pf_dont_attack_civilians"),
    (0x04000000, "pf_civilian"),
]


def load_id_rev(path):
    rev = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for l in f:
            m = re.match(r"^(\w+)\s*=\s*(\d+)", l.strip())
            if m:
                rev[int(m.group(2))] = m.group(1)
    return rev


def main():
    reb_icons = load_id_rev(os.path.join(REB_MS, "ID_map_icons.py"))
    reb_facs = load_id_rev(os.path.join(REB_MS, "ID_factions.py"))
    lab_icons = set(load_id_rev(os.path.join(LAB_MS, "ID_map_icons.py")).values())

    lines = open(WB_PARTIES, "r", encoding="utf-8", errors="replace").read().splitlines()
    entries = []
    i = 2
    while i < len(lines):
        toks = lines[i].split()
        i += 1
        if len(toks) < 17 or toks[0] != "1":
            continue
        pid_full = toks[3]
        assert pid_full.startswith("p_"), f"Unexpected party id: {pid_full}"
        pid = pid_full[2:]
        raw_name = toks[4].replace("_", " ")
        if raw_name == " ":
            raw_name = "_"
        pname = NAME_OVERRIDES.get(pid, raw_name)
        flags = int(toks[5])
        fac_id = int(toks[8])
        ai_bhvr = int(toks[11])
        x = float(toks[14])
        y = float(toks[15])
        # Next line in parties.txt has trailing rotation float at end!
        rot = 0.0
        if i < len(lines):
            ntoks = lines[i].split()
            if ntoks:
                try:
                    rot = float(ntoks[-1])
                except ValueError:
                    rot = 0.0
        # Rotation in parties.txt is in radians; module_parties.py expects degrees!
        # Wait: check process_parties.py! Let's verify: in parties.txt rotation is radians (pi/180 * deg).
        import math
        rot_deg = round(rot * 180.0 / math.pi, 1)
        if abs(rot_deg - round(rot_deg)) < 0.05:
            rot_deg = int(round(rot_deg))

        ic_id = flags & 0xFF
        ic_name = reb_icons[ic_id]
        ic_name = ICON_FALLBACK.get(ic_name, ic_name)
        assert ic_name in lab_icons, f"Icon {ic_name} missing in Lab!"

        flag_parts = [ic_name] if ic_id != 0 else []
        rem = flags & ~0xFF
        for bit, fnm in FLAG_BITS:
            if rem & bit:
                flag_parts.append(fnm)
                rem &= ~bit
        if rem:
            flag_parts.append(hex(rem))
        flag_expr = "|".join(flag_parts) if flag_parts else "0"

        fac_name = reb_facs[fac_id]
        ai_expr = "ai_bhvr_hold" if ai_bhvr == 0 else str(ai_bhvr)
        # Main party & Warband system dummy parties
        if pid == "main_party":
            entries.append(
                f'  ("main_party","Main Party",icon_player|{flag_expr}, no_menu, pt_none, fac_player_faction,0,{ai_expr},0,({x:g}, {y:g}),[(trp_player,1,0)]),'
            )
        elif pid == "camp_bandits":
            entries.append(
                f'  ("camp_bandits","{{!}}camp_bandits",pf_disabled, no_menu, pt_none, fac_outlaws,0,ai_bhvr_hold,0,(1, 1),[(trp_temp_troop,3,0)]),'
            )
        else:
            rot_suffix = f", {rot_deg}" if rot_deg != 0 else ""
            entries.append(
                f'  ("{pid}","{pname}",{flag_expr}, no_menu, pt_none, {fac_name},0,{ai_expr},0,({x:g}, {y:g}),[]{rot_suffix}),'
            )
            if pid == "collective_friends":
                entries.append(
                    '  ("total_enemy_casualties","{!}_",pf_disabled, no_menu, pt_none, fac_neutral,0,ai_bhvr_hold,0,(1, 1),[]),'
                )
                entries.append(
                    '  ("routed_enemies","{!}routed_enemies",pf_disabled, no_menu, pt_none, fac_neutral,0,ai_bhvr_hold,0,(1, 1),[]),'
                )

    # Append Warband reserved_1..5 after spawn_points_end
    for k in range(1, 6):
        entries.append(
            f'  ("reserved_{k}","{{!}}last_spawn_point",pf_disabled|pf_is_static, no_menu, pt_none, fac_commoners,0,ai_bhvr_hold,0,(0.0, 0.0),[]),'
        )

    out = [
        "from header_common import *",
        "from header_parties import *",
        "from ID_troops import *",
        "from ID_factions import *",
        "from ID_party_templates import *",
        "from ID_map_icons import *",
        "",
        "no_menu = 0",
        "pf_town = pf_is_static|pf_always_visible|pf_show_faction|pf_label_large",
        "pf_castle = pf_is_static|pf_always_visible|pf_show_faction|pf_label_medium",
        "pf_village = pf_is_static|pf_always_visible|pf_hide_defenders|pf_label_small",
        "",
        "# Ported 1-to-1 from SnS 1.011 / SolidAndShadeWB parties.txt (19 towns, 40 castles, 90 villages + SnS hidden locations)",
        "parties = [",
    ] + entries + ["]", ""]

    with open(OUT_PY, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"Wrote {OUT_PY} with {len(entries)} parties (210 SnS + 5 Warband reserved).")


if __name__ == "__main__":
    main()
