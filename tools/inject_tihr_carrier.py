#!/usr/bin/env python3
"""
Deploy & build the 8-scene Giant Sailing Carrier Flagship for Tihr (提哈 / town_2)
in SnS_remake — strictly zero medieval clutter, zero freestanding door panels,
zero duplicated rooms, and 100% faithful to the carrier hull's built-in architecture:

  1. town_2_castle (旗舰司令部 / 领主大厅) — EXCLUSIVELY owns the entire pristine open upper deck
     + the built-in stern arched open-air noble pavilion (Y=-256..-236, Z=52.84m).
     * Zero added medieval doors/awnings/stone stairs on the deck!
     * Lords & Ladies (EP 16..31) + Seneschal (EP 8) hold court inside the built-in arched open
       noble pavilion; guards (EP 6/7) guard the deck & archway steps.
     * The bow octagonal floor hatch (Y=-58.5, Z=58.9m) is the clean exit passage (2, 3) descending
       straight down to town_2_center right next to the original Scene Viewer spawn door!

  2. town_2_center (下层船舱连通小城镇) — EXCLUSIVELY owns the massive timber under-deck hall
     (Y=-148..-106, Z=29.8m) + connected multi-level stern cabin galleries (tutorial_3_scene,
     Z=33.7..37.5m). Zero medieval awnings or freestanding doors!
     * Player spawns (EP 0/1/2) right at the original Scene Viewer spawn area ((93.7, -136.0, 29.85)).
     * Guild Master (EP 11), Arms/Armor Merchants (EP 9/10), Horse Merchant (EP 12 right beside
       SRML's original hay bales), 6 Guards (EP 23..28), and 8 Walkers (EP 32..39) live inside
       the connected lower hull town.
     * ALL 5 functional passages (v2=2,4,5,6,7) sit strictly on the hull's REAL built-in doors
       and companionway stairs!

  3. town_2_tavern (3层定制船舱酒馆) — Directly uses the 3-story custom wooden tavern ALREADY
     built inside the ship hull (spr_xing_zeng_nei_jing_1478 = interior_town_house_f, Z=33.3/37.0/41.1m)
     with its built-in wooden bar counter, bottle shelves, stone fireplace, tables & benches.
     Zero duplicated tavern builds! Tavernkeeper (EP 9) stands behind the built-in bar; EP 16..31
     populate all 3 stories.

  4. town_2_store (专属不重复船舱商店) — Directly uses Cabin 3 inside the ship hull
     (spr_xing_zeng_nei_jing_1479 = interior_town_house_i, Z=36.42m), completely distinct from
     Tavern, Center, Castle, Arena, and Prison!

  5. town_2_arena (下层底舱格斗擂台) — Built in the spacious mid-forward lower hold
     (Y=-222..-174, Z=29.15m) so it never reuses the noble upper deck. Full EP 0..55.

  6. town_2_prison (前下层底舱禁闭牢房) — Deep forward bilge brig (Y=-275..-245, Z=29.05m).

  7. town_2_alley (夜雾底舱遇袭) — Forward lower cargo hold ambush (Y=-175..-152, Z=29.50m).

  8. town_2_walls (巨舰接舷登船攻城战) — Clean naval boarding siege on the carrier midship deck
     using ONLY the hull's built-in wooden ramps + starboard assault boarding deck & 2 wide
     gangplanks (zero medieval stone stairs!), with full connected boarding-to-deck AI Mesh.
"""

import math
import os
import shutil
import struct
import sys

from _path_config import LAB_DIR

LAB_SCO_DIR = os.path.join(LAB_DIR, "SceneObj")
ARCHIVE_DIR = os.path.join(LAB_DIR, "SceneObj_Archive")
ID_PROPS_PATH = os.path.join(LAB_DIR, "module_system", "ID_scene_props.py")

sys.path.insert(0, os.path.join(LAB_DIR, "tools"))
from inject_wsc_stronghold_props import load_id_map, parse_sco, write_sco, make_sco_prop

SHIP_YAW = 6.4  # +Y points toward bow hatch (Y=-58), -Y points toward stern arched pavilion (Y=-256)
HULL_Z_FORE = 58.75
HULL_Z_MID = 55.30
HULL_Z_PAVILION = 52.84
HULL_Z_COURT = 51.20

STRIP_PROPS = {
    "spr_z_hei_mu1058",
    "spr_te_shu_dian_1529",
    "spr_di_mian_9_1",
}


def ship_cx(y: float) -> float:
    return 105.67 - 0.112 * (y + 213.36)


def ship_pt(dx: float, y: float, z: float):
    return (ship_cx(y) + dx, y, z)


def hold_floor_z(y: float) -> float:
    return 29.03 + max(0.0, (y + 230.0) * 0.0082)


def xform_obj_pt(obj, lx: float, ly: float, lz: float):
    m = struct.unpack_from("<9f", obj[2], 4)
    ox, oy, oz = struct.unpack_from("<3f", obj[2], 40)
    sx, sy, sz = struct.unpack("<3f", obj[6])
    vx, vy, vz = lx * sx, ly * sy, lz * sz
    return (
        m[0] * vx + m[3] * vy + m[6] * vz + ox,
        m[1] * vx + m[4] * vy + m[7] * vz + oy,
        m[2] * vx + m[5] * vy + m[8] * vz + oz,
    )


def make_ep(ep_no: int, x: float, y: float, z: float, yaw_deg: float = SHIP_YAW):
    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    em = struct.pack("<I12f", 0, ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, x, y, z)
    sc = struct.pack("<3f", 1.0, 1.0, 1.0)
    return [1, 0, em, "", ep_no, 0, sc]


def make_passage(v1: int, v2: int, x: float, y: float, z: float, sx: float = 2.4, sy: float = 2.4, sz: float = 2.4):
    em = struct.pack("<I12f", 0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, x, y, z)
    sc = struct.pack("<3f", sx, sy, sz)
    return [5, 0, em, "", v1, v2, sc]


class AIMeshBuilder:
    def __init__(self):
        self.verts = []
        self.vert_map = {}
        self.edges = []
        self.edge_map = {}
        self.faces = []

    def add_vert(self, x: float, y: float, z: float) -> int:
        key = (round(x * 20), round(y * 20), round(z * 20))
        idx = self.vert_map.get(key)
        if idx is not None:
            return idx
        idx = len(self.verts)
        self.verts.append((float(x), float(y), float(z)))
        self.vert_map[key] = idx
        return idx

    def add_edge(self, v0: int, v1: int) -> int:
        key = (v0, v1) if v0 < v1 else (v1, v0)
        idx = self.edge_map.get(key)
        if idx is not None:
            return idx
        idx = len(self.edges)
        self.edges.append((0xFFFFFFFF, v0, v1, 0xFFFFFFFF, 0xFFFFFFFF))
        self.edge_map[key] = idx
        return idx

    def add_quad(self, p0, p1, p2, p3):
        ax, ay = p1[0] - p0[0], p1[1] - p0[1]
        bx, by = p2[0] - p0[0], p2[1] - p0[1]
        if ax * by - ay * bx < 0:
            p1, p3 = p3, p1
        vs = [self.add_vert(*p) for p in (p0, p1, p2, p3)]
        if len(set(vs)) < 4:
            return
        es = [
            self.add_edge(vs[0], vs[1]),
            self.add_edge(vs[1], vs[2]),
            self.add_edge(vs[2], vs[3]),
            self.add_edge(vs[3], vs[0]),
        ]
        self.faces.append((4, tuple(vs), tuple(es), 1, 0))

    def add_ship_grid(self, dx_vals, y_vals, z_fn):
        for j in range(len(y_vals) - 1):
            y0, y1 = y_vals[j], y_vals[j + 1]
            for i in range(len(dx_vals) - 1):
                dx0, dx1 = dx_vals[i], dx_vals[i + 1]
                p0 = (ship_cx(y0) + dx0, y0, z_fn(dx0, y0))
                p1 = (ship_cx(y0) + dx1, y0, z_fn(dx1, y0))
                p2 = (ship_cx(y1) + dx1, y1, z_fn(dx1, y1))
                p3 = (ship_cx(y1) + dx0, y1, z_fn(dx0, y1))
                self.add_quad(p0, p1, p2, p3)

    def add_world_grid(self, x_vals, y_vals, z_val: float):
        for j in range(len(y_vals) - 1):
            y0, y1 = y_vals[j], y_vals[j + 1]
            for i in range(len(x_vals) - 1):
                x0, x1 = x_vals[i], x_vals[i + 1]
                self.add_quad((x0, y0, z_val), (x1, y0, z_val), (x1, y1, z_val), (x0, y1, z_val))

    def pack(self) -> bytes:
        out = bytearray()
        out.extend(struct.pack("<I", len(self.verts)))
        for x, y, z in self.verts:
            out.extend(struct.pack("<3f", x, y, z))
        out.extend(struct.pack("<I", len(self.edges)))
        for e in self.edges:
            out.extend(struct.pack("<5I", *e))
        out.extend(struct.pack("<I", len(self.faces)))
        for n, vs, es, f_unk, f_extra in self.faces:
            out.extend(struct.pack("<I", n))
            out.extend(struct.pack(f"<{n}I", *vs))
            out.extend(struct.pack(f"<{n}I", *es))
            out.extend(struct.pack("<2I", f_unk, f_extra))
        return bytes(out)


def replace_tail_aimesh(orig_tail: bytes, aimesh_bytes: bytes) -> bytes:
    old_ai_size = struct.unpack_from("<I", orig_tail, 0)[0]
    ground_paint_suffix = orig_tail[4 + old_ai_size :]
    return struct.pack("<I", len(aimesh_bytes)) + aimesh_bytes + ground_paint_suffix


class PropHelper:
    def __init__(self, props_lower):
        self.props_lower = props_lower

    def add(self, objs, name: str, x: float, y: float, z: float, yaw: float = SHIP_YAW, sx: float = 1.0, sy: float = 1.0, sz: float = 1.0):
        hit = self.props_lower.get(name.lower())
        assert hit is not None, f"Missing prop {name!r} in ID_scene_props.py"
        objs.append(make_sco_prop(hit[0], hit[1], x, y, z, yaw_deg=yaw, sx=sx, sy=sy, sz=sz))


def archive_town_2():
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    saved = 0
    for suf in ("center", "castle", "tavern", "store", "arena", "prison", "walls", "alley"):
        fn = f"scn_town_2_{suf}.sco"
        src = os.path.join(LAB_SCO_DIR, fn)
        dst = os.path.join(ARCHIVE_DIR, fn)
        if os.path.isfile(src) and not os.path.isfile(dst):
            shutil.copy2(src, dst)
            saved += 1
    if saved:
        print(f"  [Archive] Preserved {saved} original Tihr (town_2) .sco files -> SceneObj_Archive/")


def load_carrier_base():
    src = os.path.join(LAB_SCO_DIR, "scn_jing_kong_xuan_chuan.sco")
    assert os.path.isfile(src), f"Missing source carrier scene: {src}"
    magic, ver, _, objs, tail = parse_sco(src)
    base_objs = []
    for obj in objs:
        ot, sid, em, sname, v1, v2, sc = obj
        if ot == 1:
            continue
        if ot == 0 and sname.lower() in STRIP_PROPS:
            continue
        base_objs.append(list(obj))
    return magic, ver, base_objs, tail


def build_sea_armada_base(base_objs, center_x: float = 100.0, center_y: float = -100.0, clear_r: float = 105.0):
    """
    Build a clean open-ocean + distant escort armada backdrop from SRML's sea scene:
      - Keeps the shimmering sea surface (spr_hai_zhan_shuei_5_1585 at Z=28.6m)
      - Keeps distant escort warships & sky balloons (> clear_r from our centered ship)
      - Strips SRML's giant carrier hull & medieval land-house cabins so zero geometry
        clips into our new Age-of-Sail warship interior architectures!
    """
    sea_objs = []
    for obj in base_objs:
        if obj[0] != 0:
            continue
        nm = obj[3].lower()
        if nm == "spr_hai_zhan_shuei_5_1585":
            sea_objs.append(list(obj))
            continue
        if nm.startswith("spr_chuan_tu_biao_a_1") or nm.startswith("spr_chuan_tu_biao_a_2") or nm == "spr_jing_kong_re_qi_qiu_1438":
            ox, oy, _ = struct.unpack_from("<3f", obj[2], 40)
            if math.hypot(ox - center_x, oy - center_y) >= clear_r:
                sea_objs.append(list(obj))
    return sea_objs


def add_gunwale_ai_limiters(objs, ph: PropHelper, y_start: int, y_end: int, half_w: float, z_val: float):
    for y in range(y_start, y_end, 14):
        for side in (-half_w, half_w):
            x, yy, _ = ship_pt(side, float(y), z_val)
            ph.add(objs, "spr_ai_limiter_8m", x, yy, z_val, yaw=SHIP_YAW + 90.0, sx=1.8, sy=1.0, sz=1.0)


# ==============================================================================
# SHARED HELPER: GIANT UPPER DECK + 19TH-C. STERN OPEN-AIR TAVERN CABIN
# ==============================================================================
def _build_upper_deck_with_stern_tavern(base_objs, ph: PropHelper):
    """
    Pristine SRML Giant Carrier upper open deck (ZERO merchant stalls, ZERO medieval
    clutter, ZERO fake door panels!):
      - Recessed dark-timber hatch cover inside bow octagonal steel rim (Y=-58.0, Z=58.20)
      - Built-in stern open-air arched cabin (Y=-256..-236, Z=52.84m) tastefully furnished
        as a 19th-century maritime tavern/saloon (NW cupboards, tables, sofas, bookcase,
        ship organ + BGC wooden rum bar, stools, bottles, mugs, jugs, candles & lanterns).
    """
    objs = [list(o) for o in base_objs]
    pz = HULL_Z_PAVILION  # 52.84m

    # Recessed dark-timber hatch floor inside the bow octagonal iron bezel (prevents 30m fall-through!)
    hcx, hcy, _ = ship_pt(0.0, -58.0, HULL_Z_FORE)
    ph.add(objs, "spr_castle_f_wall_way_a", hcx, hcy, 58.20, yaw=SHIP_YAW, sx=1.55, sy=4.2, sz=0.40)

    # --- 19th-Century Naval Tavern Furnishings strictly INSIDE the Stern Open-Air Cabin (Y=-256..-236) ---
    # Lighting & warm hearth braziers flanking inner archway
    for ly in (-252.0, -245.0, -239.0):
        lx, lyw, _ = ship_pt(0.0, ly, pz)
        ph.add(objs, "spr_light", lx, lyw, pz + 3.6, yaw=SHIP_YAW)
        ph.add(objs, "spr_tihr_nav_cab_lantern", lx, lyw, pz + 3.2, yaw=SHIP_YAW)
    for bdx in (-5.8, 5.8):
        bx, by, _ = ship_pt(bdx, -255.0, pz)
        ph.add(objs, "spr_brazier_with_fire", bx, by, pz, yaw=SHIP_YAW)

    # Starboard 19th-c. Solid Wooden Bar Counter (2x cwr_tavern_counter, Z_top = pz + 0.89)
    # + 19th-c. Mahogany Mirrored Backbar (bar_back, yaw=SHIP_YAW -> shelves face -X into room!)
    # + Flanking NW Cupboards (yaw=SHIP_YAW - 90.0 -> doors/shelves face -X into room!)
    ph.add(objs, "spr_cwr_tavern_counter",     *ship_pt(4.0, -246.7, pz), yaw=SHIP_YAW + 90.0)
    ph.add(objs, "spr_cwr_tavern_counter",     *ship_pt(4.0, -243.3, pz), yaw=SHIP_YAW + 90.0)
    ph.add(objs, "spr_bar_back",               *ship_pt(7.2, -245.0, pz), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_nw_cupboard3",  *ship_pt(6.9, -241.3, pz), yaw=SHIP_YAW - 90.0)
    ph.add(objs, "spr_tihr_nav_nw_cupboard1",  *ship_pt(6.9, -248.4, pz), yaw=SHIP_YAW - 90.0)
    ph.add(objs, "spr_barrel",                 *ship_pt(6.8, -250.2, pz), yaw=SHIP_YAW)
    ph.add(objs, "spr_barrel",                 *ship_pt(6.8, -251.4, pz), yaw=SHIP_YAW)

    # Upright Z-up 19th-c. Bottles, Candles & Oil Lamps resting flush on Bar Top (Z = pz + 0.89m)
    bar_top = pz + 0.89
    ph.add(objs, "spr_bottle_brown_01",        *ship_pt(4.0, -247.5, bar_top), yaw=15.0)
    ph.add(objs, "spr_bottle_green_01",        *ship_pt(4.1, -246.8, bar_top), yaw=45.0)
    ph.add(objs, "spr_winebottle",             *ship_pt(3.9, -246.2, bar_top), yaw=80.0)
    ph.add(objs, "spr_candle_a",               *ship_pt(4.0, -245.5, bar_top), yaw=0.0)
    ph.add(objs, "spr_interior_table_oil_lamp",*ship_pt(4.0, -244.5, bar_top), yaw=0.0)
    ph.add(objs, "spr_winebottle_b",           *ship_pt(4.1, -243.8, bar_top), yaw=110.0)
    ph.add(objs, "spr_bottle_brown_01",        *ship_pt(3.9, -243.1, bar_top), yaw=160.0)
    ph.add(objs, "spr_bottle_green_01",        *ship_pt(4.0, -242.4, bar_top), yaw=210.0)
    for sy in (-247.2, -245.8, -244.4, -243.0):
        ph.add(objs, "spr_tihr_nav_tav_stool_round", *ship_pt(2.7, sy, pz), yaw=SHIP_YAW)

    # Back-Wall Ship Organ (yaw=SHIP_YAW -> keyboard & brass pipes face -Y into room!)
    # Port-Wall Bookcase (yaw=SHIP_YAW + 180.0 -> open shelves face +X into room!)
    ph.add(objs, "spr_nsc_nw_mm_organ",        *ship_pt(0.0,  -236.5, pz), yaw=SHIP_YAW)
    ph.add(objs, "spr_nsc_nw_bookcase",        *ship_pt(-7.6, -243.5, pz), yaw=SHIP_YAW + 180.0)
    ph.add(objs, "spr_tihr_nav_nw_tablebig1",  *ship_pt(-3.5, -242.0, pz), yaw=SHIP_YAW)
    ph.add(objs, "spr_nsc_nw_mm_sofa",         *ship_pt(-5.2, -242.0, pz), yaw=SHIP_YAW - 90.0)
    ph.add(objs, "spr_nsc_nw_mm_tablebig2",    *ship_pt(-3.5, -248.5, pz), yaw=SHIP_YAW)
    ph.add(objs, "spr_nsc_nw_mm_sofa2",        *ship_pt(-5.2, -248.5, pz), yaw=SHIP_YAW - 90.0)
    # Upright bottles & oil lamps centered directly on tabletops (offset (-0.50, -0.90), Z = pz + 0.69)
    tbl_top = pz + 0.69
    ph.add(objs, "spr_bottle_brown_01",        *ship_pt(-4.0, -242.8, tbl_top), yaw=30.0)
    ph.add(objs, "spr_candle_a",               *ship_pt(-3.9, -243.2, tbl_top), yaw=0.0)
    ph.add(objs, "spr_interior_table_oil_lamp",*ship_pt(-4.0, -249.4, tbl_top), yaw=0.0)
    ph.add(objs, "spr_winebottle",             *ship_pt(-3.9, -249.0, tbl_top), yaw=70.0)
    ph.add(objs, "spr_tihr_nav_tav_stool_round", *ship_pt(-2.2, -242.9, pz), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_tav_stool_round", *ship_pt(-2.2, -249.4, pz), yaw=SHIP_YAW)

    # --- Weld-Seal the Stern Under-Deck Ventilation Shaft (Y=-347.2, Z=50.64..54.65) ---
    # Prevents players from falling 21m into the ship belly; frames the Prison Iron Door!
    def vent_pt(u: float, n: float, z: float):
        return (120.65 + u * 0.9936 + n * 0.1127, -347.20 + u * 0.1127 - n * 0.9936, z)

    for u_plank in (-7.2, -3.5, 3.5, 7.2):
        ph.add(objs, "spr_Swadia_small_wall_planks", *vent_pt(u_plank, 0.05, 51.35), yaw=SHIP_YAW)
    # Recessed solid wooden backing right behind the center iron prison door (zero fall-through!)
    ph.add(objs, "spr_Swadia_small_wall_planks", *vent_pt(0.0, -0.35, 51.35), yaw=SHIP_YAW)
    # Welded Heavy Iron Prison Door centered dead-on the shaft opening + flanking iron prison bars
    ph.add(objs, "spr_door_iron", *vent_pt(1.05, 0.22, 52.32), yaw=SHIP_YAW, sx=1.55, sy=1.80, sz=1.65)
    for u_bar in (-1.65, -1.35, 1.35, 1.65):
        ph.add(objs, "spr_tihr_nav_prison_bar", *vent_pt(u_bar, 0.30, 51.60), yaw=SHIP_YAW, sx=1.4, sy=1.4, sz=1.8)
    ph.add(objs, "spr_tihr_nav_cab_lantern", *vent_pt(0.0, 0.75, 54.05), yaw=SHIP_YAW)
    ph.add(objs, "spr_light_red",            *vent_pt(0.0, 0.75, 53.75), yaw=SHIP_YAW)
    return objs


def _build_upper_deck_aimesh():
    pz = HULL_Z_PAVILION
    cz = HULL_Z_COURT

    def upper_deck_z(dx, y):
        if y <= -174.0:
            return HULL_Z_MID
        if y < -162.0:
            return HULL_Z_MID + (HULL_Z_FORE - HULL_Z_MID) * ((y + 174.0) / 12.0)
        if y <= -84.0:
            return HULL_Z_FORE
        if y < -78.0:
            return HULL_Z_FORE + (61.63 - HULL_Z_FORE) * ((y + 84.0) / 6.0)
        if y <= -74.0:
            return 61.63
        if y < -68.0:
            return 61.63 + (58.91 - 61.63) * ((y + 74.0) / 6.0)
        return 58.91

    ai = AIMeshBuilder()
    # Stern Open-Air Tavern Cabin + Stern Court
    ai.add_ship_grid([-7.0, -3.5, 0.0, 3.5, 7.0], [-257.0, -250.0, -243.0, -236.0], lambda dx, y: pz)
    ai.add_ship_grid([-7.0, -3.5, 0.0, 3.5, 7.0], [-270.0, -264.0, -260.0, -257.0],
                     lambda dx, y: cz + (pz - cz) * max(0.0, min(1.0, (y + 266.0) / 9.0)))
    # Stern Upper Deck outside Octagonal Iron Deckhouse Store Door (Z=56.63m)
    ai.add_ship_grid([-12.0, 0.0, 12.0], [-318.0, -304.0, -290.0], lambda dx, y: 56.63)
    # Stern Fantail Court outside Welded Ventilation Prison Door & Prison Guard (Z=50.64m)
    ai.add_world_grid([113.0, 120.6, 128.0], [-356.0, -352.0, -348.5], 50.64)
    # Main Midship + Fore Open Upper Deck
    ai.add_ship_grid(
        [-14.0, -7.0, 0.0, 7.0, 14.0],
        [-216.0, -196.0, -174.0, -162.0, -130.0, -96.0, -84.0, -76.0, -68.0, -64.0],
        upper_deck_z,
    )
    return ai


# ==============================================================================
# 1. town_2_castle — BLOOD & GOLD: CARIBBEAN! 17TH-C. OAK CAPTAIN'S CABIN
# ==============================================================================
def build_town_2_castle(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Flagship Command / Lord's Hall inside Blood & Gold: Caribbean!'s 17th-c. Oak Captain's Cabin
    (spr_tihr_nav_cabin, bo_tihr_nav_cabin, 10m x 12m x 3.48m curved oak ribs & leaded glass
    stern windows looking out over the sea & escort armada!).
    """
    cx, cy, cz = 100.0, -100.0, 35.0
    objs = build_sea_armada_base(base_objs, cx, cy)
    ph.add(objs, "spr_tihr_nav_cabin", cx, cy, cz, yaw=0.0)

    def pt(lx: float, ly: float, dz: float = 0.0):
        return (cx + lx, cy + ly, cz + dz)

    # Admiral's Sea-Chart Strategy Table & Authentic BGC Captain's Cabin Furnishings
    ph.add(objs, "spr_tihr_nav_tav_table_la",     *pt(0.0,  1.2, 0.0), yaw=90.0)
    ph.add(objs, "spr_tihr_nav_cab_map_03",       *pt(-0.35, 1.25, 0.74), yaw=12.0)
    ph.add(objs, "spr_tihr_nav_cab_map_01",       *pt(0.55,  1.12, 0.74), yaw=-18.0)
    ph.add(objs, "spr_tihr_nav_cab_hourglass",    *pt(-0.82, 0.95, 0.74), yaw=0.0)
    ph.add(objs, "spr_tihr_nav_cab_inkwell",      *pt(0.18,  0.92, 0.74), yaw=25.0)
    ph.add(objs, "spr_tihr_nav_cab_candelabrum",  *pt(0.85,  1.42, 0.74), yaw=0.0)
    ph.add(objs, "spr_tihr_nav_cab_scroll",       *pt(-0.10, 1.52, 0.74), yaw=40.0)
    ph.add(objs, "spr_tihr_nav_cab_skull",        *pt(-0.85, 1.50, 0.74), yaw=155.0)

    ph.add(objs, "spr_tihr_nav_room_carpet",      *pt(0.0,  -0.8, 0.02), yaw=0.0)
    ph.add(objs, "spr_tihr_nav_cab_armchair",     *pt(-1.8,  2.8, 0.0), yaw=150.0)
    ph.add(objs, "spr_tihr_nav_cab_armchair",     *pt(1.8,   2.8, 0.0), yaw=-150.0)
    ph.add(objs, "spr_tihr_nav_room_chest",       *pt(-3.6,  2.2, 0.0), yaw=90.0)
    ph.add(objs, "spr_tihr_nav_room_chest",       *pt(3.6,   2.2, 0.0), yaw=-90.0)
    ph.add(objs, "spr_tihr_nav_room_nightstand",  *pt(-3.7,  0.0, 0.0), yaw=90.0)
    ph.add(objs, "spr_tihr_nav_room_nightstand",  *pt(3.7,   0.0, 0.0), yaw=-90.0)
    ph.add(objs, "spr_tihr_nav_room_bed",         *pt(-3.4, -3.4, 0.0), yaw=90.0)

    # Hanging Ship Lanterns + Warm Cabin Lighting
    ph.add(objs, "spr_tihr_nav_cab_lantern",      *pt(0.0,  1.4, 2.75), yaw=0.0)
    ph.add(objs, "spr_tihr_nav_cab_lantern",      *pt(0.0, -2.4, 2.75), yaw=0.0)
    ph.add(objs, "spr_light",                     *pt(0.0,  1.4, 2.55), yaw=0.0)
    ph.add(objs, "spr_light",                     *pt(0.0, -2.4, 2.55), yaw=0.0)

    # Player EP 0, Hall Guards EP 6/7, Seneschal EP 8, 16 Lords & Ladies EP 16..31
    objs.append(make_ep(0, *pt(0.0,  -4.3, 0.12),   0.0))
    objs.append(make_ep(6, *pt(-2.2, -4.1, 0.12), -35.0))
    objs.append(make_ep(7, *pt(2.2,  -4.1, 0.12),  35.0))
    objs.append(make_ep(8, *pt(2.5,   1.6, 0.12),  90.0))

    lord_spots = [
        (0.0,   3.5, 180), (-1.2,  3.8, 165), (1.2,   3.8, -165), (-2.6,  1.8, -110),
        (2.6,   0.2,  90), (-2.6,  0.2, -90), (-2.6, -1.2,  -75), (2.6,  -1.2,   75),
        (-2.2, -2.4, -60), (2.2,  -2.4,  60), (-1.2, -0.5, -135), (1.2,  -0.5,  135),
        (-2.8,  3.2, -135),(2.8,   3.2, 135), (-1.4,  2.2, -160), (1.4,   2.2,  160),
    ]
    for idx, (lx, ly, yaw) in enumerate(lord_spots, start=16):
        objs.append(make_ep(idx, *pt(lx, ly, 0.12), yaw))

    # Exit passage (2, 3) at aft oak cabin door -> returns to town_2_center bow octagonal hatch EP 2
    objs.append(make_passage(2, 3, *pt(0.0, -5.5, 1.0), sx=2.4, sy=2.4, sz=2.4))

    ai = AIMeshBuilder()
    ai.add_world_grid([cx - 3.2, cx, cx + 3.2], [cy - 5.0, cy - 1.5, cy + 0.5, cy + 4.0], cz)
    out = os.path.join(LAB_SCO_DIR, "scn_town_2_castle.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 2. town_2_center — GIANT OPEN UPPER DECK + CO-LOCATED STERN 19TH-C. TAVERN!
# ==============================================================================
def build_town_2_center(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Giant Carrier Open Upper Deck as Town Center — co-located seamlessly with the
    19th-century Stern Open-Air Tavern Cabin (identical to the 4 Western Cities via
    script_populate_k3_saloon_visitors: EP 51=Tavernkeeper, EP 52..63=Mercs/Companions)!
      - Merchants (EP 9/10/12) & Guild Master (EP 11) stand completely bare on deck:
        ZERO stalls, ZERO tables, ZERO racks, ZERO chests or extra decorations!
    """
    objs = _build_upper_deck_with_stern_tavern(base_objs, ph)
    pz = HULL_Z_PAVILION

    # Bonus chest (bonus_chest_3) tucked discreetly by bow bulwark far from bare-standing merchants
    ph.add(objs, "spr_player_chest", *ship_pt(-12.5, -88.0, HULL_Z_FORE), yaw=SHIP_YAW - 90.0)

    ep_defs = [
        # Player spawns on grand fore deck looking aft across the entire carrier deck!
        (0,  *ship_pt(0.0,   -92.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        (1,  *ship_pt(0.0,   -92.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        # Return from Captain's Cabin (town_2_castle) right beside the bow octagonal floor hatch!
        (2,  *ship_pt(0.0,   -68.0, 59.05),              SHIP_YAW + 180.0),
        # Center reference
        (3,  *ship_pt(0.0,  -125.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        # Return from Stern Tavern (just outside stern archway steps)
        (4,  *ship_pt(0.0,  -263.5, 51.80),              SHIP_YAW + 180.0),
        # Return from 3-Story Seafood & Nautical Store (right outside Stern Octagonal Iron Deckhouse Door!)
        (5,  117.66, -315.80, 56.75,                     SHIP_YAW),
        # Return from Mezzanine Gun-Deck Arena (port midship companionway)
        (6,  *ship_pt(-10.5,-185.0, HULL_Z_MID + 0.12),  SHIP_YAW - 90.0),
        # Return from Lower Corridor Prison (right outside Welded Stern Ventilation Iron Door!)
        (7,  121.01, -350.38, 50.76,                     SHIP_YAW + 180.0),

        # Merchants & Guild Master — STANDING COMPLETELY BARE ON DECK (ZERO STALLS/DECOR!)
        (9,  *ship_pt(-9.5, -126.0, HULL_Z_FORE + 0.12), SHIP_YAW - 90.0),   # Arms Merchant (裸站)
        (10, *ship_pt(9.5,  -126.0, HULL_Z_FORE + 0.12), SHIP_YAW + 90.0),   # Armor Merchant (裸站)
        (11, *ship_pt(0.0,  -118.0, HULL_Z_FORE + 0.12), SHIP_YAW),          # Guild Master (裸站)
        (12, *ship_pt(-9.5, -148.0, HULL_Z_FORE + 0.12), SHIP_YAW - 90.0),   # Horse Merchant (裸站)

        # Guards: EP 23=Castle Guard (bow hatch), EP 24=Prison Guard 典狱长 (right beside welded stern vent iron door!)
        (23, *ship_pt(4.5,   -67.0, 59.05),              SHIP_YAW + 180.0),
        (24, 118.14, -349.90, 50.76,                     SHIP_YAW + 180.0),  # Prison Guard 典狱长
        (25, *ship_pt(4.2,  -260.0, 52.75),              SHIP_YAW + 180.0),
        (26, *ship_pt(-12.0,-105.0, HULL_Z_FORE + 0.12), SHIP_YAW - 90.0),
        (27, *ship_pt(12.0, -145.0, HULL_Z_FORE + 0.12), SHIP_YAW + 90.0),
        (28, *ship_pt(12.0, -195.0, HULL_Z_MID + 0.12),  SHIP_YAW + 90.0),

        # 8 Deck Sailors / Walkers strolling along the open carrier deck
        (32, *ship_pt(-5.5, -104.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        (33, *ship_pt(5.5,  -104.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        (34, *ship_pt(-6.0, -135.0, HULL_Z_FORE + 0.12), SHIP_YAW),
        (35, *ship_pt(6.0,  -135.0, HULL_Z_FORE + 0.12), SHIP_YAW),
        (36, *ship_pt(-5.5, -155.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        (37, *ship_pt(5.5,  -155.0, HULL_Z_FORE + 0.12), SHIP_YAW + 180.0),
        (38, *ship_pt(-6.5, -182.0, HULL_Z_MID + 0.12),  SHIP_YAW),
        (39, *ship_pt(6.5,  -200.0, HULL_Z_MID + 0.12),  SHIP_YAW + 180.0),

        # --- CO-LOCATED LIVE STERN OPEN-AIR TAVERN (EP 51..63 via script_populate_k3_saloon_visitors!) ---
        (51, *ship_pt(5.2,  -245.0, pz + 0.12), SHIP_YAW + 90.0),   # Tavernkeeper right behind 19th-c. mahogany bar!
        (52, *ship_pt(1.6,  -245.5, pz + 0.12), SHIP_YAW - 90.0),   # Mercenary drinking at bar
        (53, *ship_pt(1.6,  -243.5, pz + 0.12), SHIP_YAW - 90.0),   # Ransom Broker at bar
        (54, *ship_pt(-1.8, -242.0, pz + 0.12), SHIP_YAW + 90.0),   # Companion / Traveler 1
        (55, *ship_pt(-1.8, -248.5, pz + 0.12), SHIP_YAW + 90.0),   # Companion / Traveler 2
        (56, *ship_pt(-3.5, -240.0, pz + 0.12), SHIP_YAW + 180.0),  # Companion / Traveler 3
        (57, *ship_pt(-3.5, -246.5, pz + 0.12), SHIP_YAW),          # Companion / Traveler 4
        (58, *ship_pt(-3.5, -250.5, pz + 0.12), SHIP_YAW),          # Companion / Traveler 5
        (59, *ship_pt(0.0,  -239.2, pz + 0.12), SHIP_YAW + 180.0),  # Minstrel / Bard by ship organ
        (60, *ship_pt(2.8,  -240.5, pz + 0.12), SHIP_YAW + 180.0),  # Companion / Traveler 6
        (61, *ship_pt(2.8,  -250.5, pz + 0.12), SHIP_YAW),          # Companion / Traveler 7
        (62, *ship_pt(-1.5, -252.5, pz + 0.12), SHIP_YAW),          # Companion / Traveler 8
        (63, *ship_pt(0.0,  -246.0, pz + 0.12), SHIP_YAW + 180.0),  # Bookseller / Traveler 9
    ]
    for ep_no, x, y, z, yaw in ep_defs:
        objs.append(make_ep(ep_no, x, y, z, yaw_deg=yaw))

    # Clean Passages on Real Ship Features (ZERO fake doors!)
    # Bow octagonal hatch -> 17th-c. Oak Captain's Cabin (town_2_castle) — dual trigger rim + hatch center!
    objs.append(make_passage(0, 2, *ship_pt(0.0, -63.5, 59.85), sx=3.0, sy=3.0, sz=2.5))
    objs.append(make_passage(0, 2, *ship_pt(0.0, -58.5, 59.25), sx=3.5, sy=3.5, sz=2.5))
    # Stern open-air tavern archway -> town_2_tavern (also directly walk-in live!)
    objs.append(make_passage(0, 4, *ship_pt(0.0, -258.2, pz + 1.0), sx=2.4, sy=2.4, sz=2.4))
    # Stern Octagonal Iron Deckhouse North Door (X=117.66, Y=-318.60, Z=56.63m) -> 3-Story Seafood Store (town_2_store)
    objs.append(make_passage(0, 5, 117.66, -318.60, 58.20, sx=3.4, sy=3.4, sz=3.2))
    # Port midship companionway -> Mezzanine Gun-Deck Arena (town_2_arena)
    objs.append(make_passage(50, 6, *ship_pt(-13.8, -185.0, HULL_Z_MID + 1.1), sx=2.6, sy=2.6, sz=2.6))
    # Welded Stern Under-Deck Ventilation Iron Door (X=120.75, Y=-348.09, Z=50.64m) -> Lower Corridor Prison (town_2_prison)
    objs.append(make_passage(0, 7, 120.75, -348.09, 52.00, sx=3.6, sy=3.6, sz=3.2))

    ai = _build_upper_deck_aimesh()
    out = os.path.join(LAB_SCO_DIR, "scn_town_2_center.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 3. town_2_tavern — SAME GIANT UPPER DECK, SPAWNING AT STERN 19TH-C. TAVERN!
# ==============================================================================
def build_town_2_tavern(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Exact same Giant Carrier Upper Deck + 19th-century Stern Open-Air Tavern Cabin as
    town_2_center, with Player EP 0 arriving right at the stern archway steps facing
    Tavernkeeper EP 9 behind the rum bar & 16 patrons (EP 16..31) inside the cabin!
    """
    objs = _build_upper_deck_with_stern_tavern(base_objs, ph)
    pz = HULL_Z_PAVILION

    objs.append(make_ep(0, *ship_pt(0.0, -263.0, 52.05), SHIP_YAW))
    objs.append(make_ep(9, *ship_pt(5.2, -245.0, pz + 0.12), SHIP_YAW + 90.0))

    patron_spots = [
        (1.2,  -245.5, -90), (1.2,  -243.5, -90), (-1.8, -242.0,  90), (-1.8, -248.5,  90),
        (-3.5, -240.0, 180), (-3.5, -246.5,   0), (-3.5, -250.5,   0), (0.0,  -239.2, 180),
        (2.8,  -240.5, 180), (2.8,  -250.5,   0), (-1.5, -252.5,   0), (0.0,  -246.0, 180),
        (1.5,  -252.0,   0), (-5.2, -252.0, -90), (4.5,  -239.5, 180), (-1.5, -245.0, -90),
    ]
    for idx, (dx, ny, dyaw) in enumerate(patron_spots, start=16):
        objs.append(make_ep(idx, *ship_pt(dx, ny, pz + 0.12), SHIP_YAW + dyaw))

    objs.append(make_passage(4, 3, *ship_pt(0.0, -265.2, 52.35), sx=2.4, sy=2.4, sz=2.4))

    ai = _build_upper_deck_aimesh()
    out = os.path.join(LAB_SCO_DIR, "scn_town_2_tavern.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 4. town_2_store — BUILT-IN 3-STORY CABIN CONVERTED INTO SEAFOOD & 19TH-C. STORE!
# ==============================================================================
def build_town_2_store(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Directly reuses the 3-story custom timber cabin ALREADY built inside SRML's giant ship
    (spr_xing_zeng_nei_jing_1478 = interior_town_house_f, Z=33.3/37.0/41.1m):
      - Zero tavern tables or chairs on 1F!
      - Shopkeeper (EP 9) stands right behind the built-in wooden bar counter.
      - 1F displays seafood (fresh/smoked fish, fish crates, fishing nets, pickled-fish barrels)
        & 19th-century nautical instruments (sea charts, hourglass, inkwell, whale-oil lamps,
        anchor, hardtack crates, NW supply cupboards & sea chests).
      - 2F cabin (Z_local=3.70m) is stacked full of maritime cargo crates, barrels & sacks!
    """
    # Keep full ship hull, strip loose SRML chair/bed clutter inside the 3F cabin
    objs = []
    for o in base_objs:
        if o[0] == 0:
            ox, oy, oz = struct.unpack_from("<3f", o[2], 40)
            if 82.0 <= ox <= 93.0 and -75.0 <= oy <= -63.0 and 32.5 <= oz <= 43.5:
                if o[3].lower() in ("spr_srml_chair_trunk_b", "spr_bed_c", "spr_hua_peng_1559", "spr_srml_fry_pan_a"):
                    continue
        objs.append(list(o))

    tav_obj = next(o for o in base_objs if o[0] == 0 and o[3] == "spr_xing_zeng_nei_jing_1478")

    def tp(lx: float, ly: float, lz: float):
        return xform_obj_pt(tav_obj, lx, ly, lz)

    # Warm lighting & hanging ship lanterns across 1F, 2F & 3F
    for fz in (2.6, 6.2, 10.2):
        ph.add(objs, "spr_light", *tp(0.0, 0.5, fz), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_cab_lantern", *tp(-1.5, 1.0, 2.8), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_cab_lantern", *tp(1.8,  1.5, 2.8), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_cab_lantern", *tp(-1.0, 0.5, 6.4), yaw=SHIP_YAW)

    # --- 1F BUILT-IN BAR COUNTER DISPLAY (X_local≈1.7, Y=-0.8..+4.2, Z=0.95): Seafood + 19th-c. Nautical Goods ---
    ph.add(objs, "spr_fish_a",                  *tp(1.65,  0.2, 0.96), yaw=SHIP_YAW + 20.0)
    ph.add(objs, "spr_fish_a",                  *tp(1.75,  0.6, 0.96), yaw=SHIP_YAW - 15.0)
    ph.add(objs, "spr_fish_roasted_a",          *tp(1.68,  1.1, 0.96), yaw=SHIP_YAW + 40.0)
    ph.add(objs, "spr_tihr_nav_cab_map_03",     *tp(1.70,  1.8, 0.96), yaw=SHIP_YAW + 90.0)
    ph.add(objs, "spr_tihr_nav_cab_hourglass",  *tp(1.65,  2.3, 0.96), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_cab_inkwell",    *tp(1.78,  2.6, 0.96), yaw=SHIP_YAW)
    ph.add(objs, "spr_interior_table_oil_lamp", *tp(1.70,  3.1, 0.96), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_cab_scroll",     *tp(1.75, -0.4, 0.96), yaw=SHIP_YAW + 35.0)
    ph.add(objs, "spr_tihr_nav_cab_candelabrum",*tp(3.60,  0.5, 0.96), yaw=SHIP_YAW)
    ph.add(objs, "spr_tihr_nav_cab_map_01",     *tp(3.80,  1.8, 0.96), yaw=SHIP_YAW)

    # --- 1F MAIN SHOP FLOOR (ZERO tavern tables/chairs! Bursting with Seafood & 19th-c. Maritime Stock) ---
    # Seafood crates, fresh fish, fishing nets & anchor along left & center floor
    ph.add(objs, "spr_boxfish_01",              *tp(-0.8,  2.6, 0.18), yaw=SHIP_YAW + 15.0)
    ph.add(objs, "spr_boxfish_01",              *tp(-2.0,  2.8, 0.18), yaw=SHIP_YAW - 10.0)
    ph.add(objs, "spr_boxfish_01",              *tp(-0.8,  3.9, 0.18), yaw=SHIP_YAW + 85.0)
    ph.add(objs, "spr_fish_a",                  *tp(-1.4,  2.7, 0.72), yaw=SHIP_YAW)
    ph.add(objs, "spr_fish_roasted_a",          *tp(-2.0,  2.9, 0.72), yaw=SHIP_YAW + 45.0)
    ph.add(objs, "spr_net_a",                   *tp(-4.2,  3.6, 0.18), yaw=SHIP_YAW + 30.0)
    ph.add(objs, "spr_net_b",                   *tp(-5.6,  1.8, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_pirates_anchor",          *tp(-5.8, -1.6, 0.18), yaw=SHIP_YAW + 40.0, sx=0.65, sy=0.65, sz=0.65)
    # 19th-c. Naval Crates, Hardtack, Sea Chests, NW Cupboards, Sacks & Pickled-Fish Barrels
    ph.add(objs, "spr_hardtack_crate",          *tp(-3.4,  2.4, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_hardtack_crate",          *tp(-3.4,  3.6, 0.18), yaw=SHIP_YAW + 90.0)
    ph.add(objs, "spr_tihr_nav_nw_cupboard1",   *tp(-6.4,  0.5, 0.18), yaw=SHIP_YAW - 90.0)
    ph.add(objs, "spr_tihr_nav_nw_cupboard3",   *tp(-6.4,  2.8, 0.18), yaw=SHIP_YAW - 90.0)
    ph.add(objs, "spr_tihr_nav_nw_crate1",      *tp(-4.6, -1.5, 0.18), yaw=SHIP_YAW + 12.0)
    ph.add(objs, "spr_tihr_nav_nw_crate2",      *tp(-4.6,  0.2, 0.18), yaw=SHIP_YAW - 18.0)
    ph.add(objs, "spr_tihr_nav_room_chest",     *tp(0.4,   4.6, 0.18), yaw=SHIP_YAW + 180.0)
    ph.add(objs, "spr_barrel_water",            *tp(-2.4,  4.8, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_nsc_bgc_caribbean_sp_barrel_dark", *tp(-1.4, 4.9, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_barrel",                  *tp(-3.6,  4.9, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_aquasack",                *tp(-5.2,  4.5, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_mill_flour_sack",         *tp(-4.4,  4.7, 0.18), yaw=SHIP_YAW + 40.0)
    ph.add(objs, "spr_olivesack",               *tp(0.4,  -1.8, 0.18), yaw=SHIP_YAW)
    ph.add(objs, "spr_fur_pack_mod",            *tp(-0.6, -2.0, 0.18), yaw=SHIP_YAW + 20.0)

    # --- 2F CARGO WAREHOUSE (Z_local=3.70m): Packed Full of Stacked Goods & Maritime Supplies! ---
    z2 = 3.70
    cargo_2f = [
        ("spr_ado_wood_crate_1",      -3.8,  2.2, 0.0,  10),
        ("spr_ado_wood_crate_2",      -2.4,  2.4, 0.0, -15),
        ("spr_ado_wood_crate_closed", -3.1,  2.3, 0.95, 25),
        ("spr_ado_wood_crate_tall",   -4.8,  0.8, 0.0,   0),
        ("spr_boxfish_01",            -1.0,  2.6, 0.0,  20),
        ("spr_boxfish_01",             0.4,  2.6, 0.0, -10),
        ("spr_hardtack_crate",         1.8,  2.5, 0.0,   5),
        ("spr_hardtack_crate",         1.8,  2.5, 0.78, 85),
        ("spr_tihr_nav_nw_crate1",    -4.6, -1.2, 0.0,  15),
        ("spr_tihr_nav_nw_crate2",    -3.2, -1.4, 0.0, -20),
        ("spr_tihr_nav_room_chest",   -1.4, -1.8, 0.0,   0),
        ("spr_barrel",                 3.2,  2.2, 0.0,   0),
        ("spr_barrel",                 3.2,  1.2, 0.0,   0),
        ("spr_bw_barrel",              3.2,  0.2, 0.0,   0),
        ("spr_barrel_water",           3.2, -1.2, 0.0,   0),
        ("spr_aquasack",               1.8, -1.6, 0.0,  30),
        ("spr_mill_flour_sack",        0.6, -1.8, 0.0, -25),
        ("spr_blacksack",             -0.4, -1.8, 0.0,  40),
        ("spr_net_a",                 -2.2,  0.4, 0.0,  15),
        ("spr_fur_pack_mod",           0.8,  0.8, 0.0, -15),
        ("spr_tihr_nav_nw_cupboard1", -5.2,  2.4, 0.0, -90),
    ]
    for pname, lx, ly, dz, dyaw in cargo_2f:
        ph.add(objs, pname, *tp(lx, ly, z2 + dz), yaw=SHIP_YAW + dyaw)

    # Player Entrance EP 0 at built-in 1F door; Shopkeeper EP 9 behind the wooden bar counter!
    objs.append(make_ep(0, *tp(-2.40, -2.82, 0.22), SHIP_YAW))
    objs.append(make_ep(9, *tp(2.95,   1.34, 0.30), SHIP_YAW + 90.0))
    objs.append(make_passage(5, 3, *tp(-2.33, -3.28, 1.10), sx=2.2, sy=2.2, sz=2.2))

    ai = AIMeshBuilder()
    for fz in (33.32, 37.02):
        ai.add_world_grid([83.0, 86.0, 89.0, 92.0], [-73.0, -70.0, -67.0, -65.0], fz)
    out = os.path.join(LAB_SCO_DIR, "scn_town_2_store.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 5. town_2_prison — SRML LOWER TIMBER CORRIDOR & ROOMS (tutorial_3_scene!)
# ==============================================================================
def build_town_2_prison(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Built directly inside SRML's lower timber corridor & connected rooms right ahead of the
    Scene Viewer spawn (spr_xing_zeng_nei_jing_1477 = tutorial_3_scene):
      - Mid hallway (X=96..99, Y=-102..-90, Z=35.63m) — exact corridor from user's screenshot!
      - Lower chamber (X=84..92, Y=-102, Z=33.67m) & Deeper upper room (X=92..98, Y=-90..-82, Z=37.54m)
      - Iron brig bars, swinging ship lanterns & crimson prison lighting.
    """
    objs = [list(o) for o in base_objs]

    # Iron prison bar partitions across the lower dungeon room (Z=33.67) and deeper upper room (Z=37.54)
    for bx in (87.5, 88.0, 88.5, 89.0, 89.5):
        ph.add(objs, "spr_tihr_nav_prison_bar", bx, -101.5, 33.67, yaw=0.0, sx=1.3, sy=1.3, sz=1.45)
    for bx in (93.2, 93.7, 94.2, 94.7, 95.2):
        ph.add(objs, "spr_tihr_nav_prison_bar", bx, -89.2, 37.54, yaw=0.0, sx=1.3, sy=1.3, sz=1.45)

    # Dim hanging ship lanterns & crimson dungeon lighting along corridor & both prison rooms
    for (lx, ly, lz) in [(97.0, -98.0, 38.2), (95.0, -86.0, 40.0), (88.0, -102.0, 36.2)]:
        ph.add(objs, "spr_tihr_nav_cab_lantern", lx, ly, lz, yaw=SHIP_YAW)
        ph.add(objs, "spr_light_red", lx, ly, lz - 0.3, yaw=SHIP_YAW)
    ph.add(objs, "spr_barrel_water", 98.2, -96.5, 35.63, yaw=SHIP_YAW)
    ph.add(objs, "spr_barrel", 98.2, -95.2, 35.63, yaw=SHIP_YAW)

    # Player EP 0 in the carved timber corridor (Z=35.63) looking forward down the hall!
    objs.append(make_ep(0, 96.8, -100.5, 35.75, SHIP_YAW))
    objs.append(make_passage(7, 3, 96.8, -102.6, 36.65, sx=2.2, sy=2.2, sz=2.2))

    # 16 Prisoner EPs (EP 16..31) split cleanly across the lower chamber (Z=33.67) & deeper room (Z=37.54)
    prisoner_spots = [
        # Lower timber chamber (Z=33.67)
        (84.2, -101.8, 33.79, 90),  (85.4, -101.8, 33.79, 90),  (86.4, -101.8, 33.79, 90),
        (84.2, -103.0, 33.79, 45),  (85.6, -103.0, 33.79, 45),  (86.8, -103.0, 33.79, 45),
        (84.5, -100.6, 33.79, 135), (86.0, -100.6, 33.79, 135),
        # Deeper upper room (Z=37.54)
        (92.4, -86.5,  37.66, 180), (94.0, -86.5,  37.66, 180), (95.8, -86.5,  37.66, 180),
        (97.4, -86.5,  37.66, 180), (92.6, -84.2,  37.66, 180), (94.4, -84.2,  37.66, 180),
        (96.2, -84.2,  37.66, 180), (93.6, -82.6,  37.66, 180),
    ]
    for idx, (px, py, pz, yaw) in enumerate(prisoner_spots, start=16):
        objs.append(make_ep(idx, px, py, pz, yaw))

    ai = AIMeshBuilder()
    ai.add_world_grid([95.2, 97.0, 98.8], [-102.0, -96.0, -90.5], 35.63)
    ai.add_world_grid([84.0, 88.0, 91.5], [-103.2, -101.8, -100.4], 33.67)
    ai.add_world_grid([92.0, 95.0, 98.0], [-89.0, -85.5, -82.2], 37.54)
    out = os.path.join(LAB_SCO_DIR, "scn_town_2_prison.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 6. town_2_arena — MEZZANINE GUN-DECK FLOOR (Z=42.87m, BETWEEN LOWER CEILING & MAIN DECK!)
# ==============================================================================
def build_town_2_arena(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Built directly on SRML's giant carrier Mid-Deck / Mezzanine Gun-Deck (Z=42.87m,
    sitting ABOVE the lower timber hall ceiling and BELOW the main upper deck at Z=54.65m,
    flanked by double rows of hull portholes overlooking the escort sea fleet!):
      - Wooden-fenced fighting ring across Y=-174..-128, centered along the mezzanine slabs
        (mezz_cx(y) = 96.0 - 0.145*(y + 152.0), width 15m, clear of side ramp & end stairs).
    """
    objs = [list(o) for o in base_objs]

    def mezz_cx(y: float) -> float:
        return 96.0 - 0.145 * (y + 152.0)

    def mezz_z(y: float) -> float:
        return 42.87 if y >= -156.0 else 42.77

    def mpt(dx: float, y: float, dz: float = 0.0):
        return (mezz_cx(y) + dx, y, mezz_z(y) + dz)

    # Wooden-Fenced Fighting Ring on Mezzanine Gun-Deck (dx=-7.5..+7.5, Y=-174..-128, Z=42.87m)
    for ry in (-170.0, -164.0, -158.0, -152.0, -146.0, -140.0, -134.0):
        ph.add(objs, "spr_arena_barrier_b", *mpt(-7.5, ry), yaw=SHIP_YAW + 90.0)
        ph.add(objs, "spr_arena_barrier_b", *mpt(7.5,  ry), yaw=SHIP_YAW + 90.0)
        # Spectators cheering outside the wooden fence along the porthole aisles
        ph.add(objs, "spr_arena_spectator_a", *mpt(-9.2, ry), yaw=SHIP_YAW - 90.0)
        ph.add(objs, "spr_arena_spectator_a", *mpt(9.2,  ry), yaw=SHIP_YAW + 90.0)
    for rdx in (-4.8, 0.0, 4.8):
        ph.add(objs, "spr_arena_barrier_a", *mpt(rdx, -173.5), yaw=SHIP_YAW)
        ph.add(objs, "spr_arena_barrier_a", *mpt(rdx, -129.5), yaw=SHIP_YAW)

    # Warm overhead ceiling lights & corner braziers illuminating the gun-deck fighting ring
    for ly in (-168.0, -158.0, -148.0, -138.0):
        ph.add(objs, "spr_light",                *mpt(0.0, ly, 5.4), yaw=SHIP_YAW)
        ph.add(objs, "spr_tihr_nav_cab_lantern", *mpt(0.0, ly, 5.0), yaw=SHIP_YAW)
    for (bdx, by) in [(-6.5, -172.0), (6.5, -172.0), (-6.5, -131.0), (6.5, -131.0)]:
        ph.add(objs, "spr_brazier_with_fire", *mpt(bdx, by), yaw=SHIP_YAW)

    # Complete Warband Arena & Tournament EPs (0..55) strictly inside the mezzanine fighting ring!
    for k in range(50):
        ang = (2.0 * math.pi * k) / 50.0
        dx = 5.4 * math.cos(ang)
        py = -151.5 + 17.5 * math.sin(ang)
        px = mezz_cx(py) + dx
        yaw = math.degrees(math.atan2(mezz_cx(-151.5) - px, -151.5 - py))
        objs.append(make_ep(k, px, py, mezz_z(py) + 0.14, yaw))

    objs.append(make_ep(50, *mpt(0.0,  -132.0, 0.14), SHIP_YAW + 180.0))
    objs.append(make_ep(51, *mpt(2.2,  -132.5, 0.14), SHIP_YAW + 180.0))
    objs.append(make_ep(52, *mpt(-2.8, -132.2, 0.14), SHIP_YAW - 135.0))  # Tournament Master
    objs.append(make_ep(53, *mpt(-4.5, -145.0, 0.14), SHIP_YAW - 90.0))
    objs.append(make_ep(54, *mpt(4.5,  -158.0, 0.14), SHIP_YAW + 90.0))
    objs.append(make_ep(55, *mpt(0.0,  -170.5, 0.14), SHIP_YAW))

    objs.append(make_passage(6, 3, *mpt(0.0, -129.2, 1.15), sx=2.6, sy=2.6, sz=2.6))

    ai = AIMeshBuilder()
    dxs = [-6.8, -3.4, 0.0, 3.4, 6.8]
    ys = [-172.5, -162.0, -151.5, -141.0, -130.5]
    p_grid = [[mpt(dx, y) for dx in dxs] for y in ys]
    for r in range(len(ys) - 1):
        for c in range(len(dxs) - 1):
            ai.add_quad(p_grid[r][c], p_grid[r][c + 1], p_grid[r + 1][c + 1], p_grid[r + 1][c])

    out = os.path.join(LAB_SCO_DIR, "scn_town_2_arena.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 7. town_2_walls — CLEAN NAVAL BOARDING SIEGE (ZERO MEDIEVAL STONE STAIRS!)
# ==============================================================================
def build_town_2_walls(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Naval Boarding Action Siege on the Giant Carrier Flagship:
      - Uses ONLY the ship's built-in wooden ramp (Y=-174..-162) — zero medieval stone stairs!
      - Starboard assault warship + flush wooden boarding deck connected to carrier midship
        by two wide flush gangplanks, with timber barricades & elevated fore-deck firing line.
    """
    objs = [list(o) for o in base_objs]
    qz = HULL_Z_FORE
    mz = HULL_Z_MID

    # Starboard Assault Boarding Platform flush at Z=55.30m + flanking iron frigate visual
    for by in (-210.0, -202.0, -194.0, -186.0, -178.0):
        for bdx in (27.0, 33.0, 39.0):
            px, py, _ = ship_pt(bdx, by, mz)
            ph.add(objs, "spr_castle_f_wall_way_a", px, py, mz - 0.29, yaw=SHIP_YAW, sx=1.2, sy=4.0, sz=1.0)
    ax, ay, _ = ship_pt(37.0, -194.0, mz - 4.5)
    ph.add(objs, "spr_ship_iron_frigate", ax, ay, mz - 4.5, yaw=SHIP_YAW, sx=1.4, sy=1.4, sz=1.4)

    # Two wide flush wooden boarding gangplanks (Y=-204 and Y=-188)
    for gy in (-204.0, -188.0):
        for gdx in (16.5, 21.5):
            gx, gyw, _ = ship_pt(gdx, gy, mz)
            ph.add(objs, "spr_castle_f_wall_way_a", gx, gyw, mz - 0.29, yaw=SHIP_YAW, sx=1.1, sy=2.8, sz=1.0)

    # Minimal naval timber gunwale barricades on defender midship
    for dy in (-210.0, -196.0, -182.0):
        bx, by, _ = ship_pt(5.0, dy, mz)
        ph.add(objs, "spr_battlement_a", bx, by, mz, yaw=SHIP_YAW - 90.0)

    add_gunwale_ai_limiters(objs, ph, -158, -92, 15.0, qz)
    for y in range(-216, -174, 14):
        px, py, _ = ship_pt(-16.0, float(y), mz)
        ph.add(objs, "spr_ai_limiter_8m", px, py, mz, yaw=SHIP_YAW + 90.0, sx=1.8, sy=1.0, sz=1.0)
        sx, sy, _ = ship_pt(42.0, float(y), mz)
        ph.add(objs, "spr_ai_limiter_8m", sx, sy, mz, yaw=SHIP_YAW + 90.0, sx=1.8, sy=1.0, sz=1.0)

    siege_eps = [
        (0,  *ship_pt(33.0, -196.0, mz + 0.15), SHIP_YAW + 90.0),
        (3,  *ship_pt(0.0,  -135.0, qz + 0.15), SHIP_YAW + 180.0),
        (10, *ship_pt(2.0,  -190.0, mz + 0.15), SHIP_YAW - 90.0),
        (11, *ship_pt(2.0,  -204.0, mz + 0.15), SHIP_YAW - 90.0),
        (15, *ship_pt(0.0,  -142.0, qz + 0.15), SHIP_YAW + 180.0),
        (40, *ship_pt(-6.0, -190.0, mz + 0.15), SHIP_YAW - 90.0),
        (41, *ship_pt(-6.0, -204.0, mz + 0.15), SHIP_YAW - 90.0),
        (42, *ship_pt(-6.0, -180.0, mz + 0.15), SHIP_YAW - 90.0),
        (43, *ship_pt(10.0, -156.0, qz + 0.15), SHIP_YAW + 180.0),
        (44, *ship_pt(3.0,  -156.0, qz + 0.15), SHIP_YAW + 180.0),
        (45, *ship_pt(-4.0, -156.0, qz + 0.15), SHIP_YAW + 180.0),
        (46, *ship_pt(8.0,  -146.0, qz + 0.15), SHIP_YAW + 180.0),
    ]
    for ep_no, x, y, z, yaw in siege_eps:
        objs.append(make_ep(ep_no, x, y, z, yaw_deg=yaw))

    # Full connected AI Mesh following the ship's OWN built-in wooden ramp (Y=-174..-162)!
    ai = AIMeshBuilder()
    ai.add_ship_grid([24.0, 32.0, 40.0], [-212.0, -206.0, -201.0, -191.0, -185.0, -180.0], lambda dx, y: mz)
    ai.add_ship_grid([14.0, 19.0, 24.0], [-206.0, -201.0], lambda dx, y: mz)
    ai.add_ship_grid([14.0, 19.0, 24.0], [-191.0, -185.0], lambda dx, y: mz)
    ai.add_ship_grid(
        [-14.0, -7.0, 0.0, 7.0, 14.0],
        [-214.0, -206.0, -201.0, -191.0, -185.0, -174.0, -162.0, -144.0, -120.0],
        lambda dx, y: mz if y <= -174.0 else (qz if y >= -162.0 else mz + (qz - mz) * ((y + 174.0) / 12.0)),
    )

    out = os.path.join(LAB_SCO_DIR, "scn_town_2_walls.sco")
    write_sco(out, magic, ver, objs, replace_tail_aimesh(tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


# ==============================================================================
# 8. town_2_alley — NAPOLEONIC WARS NAVAL HARBOR (SW PIER & MOORED SCHOONER)
# ==============================================================================
def build_town_2_alley(magic, ver, base_objs, tail, ph: PropHelper):
    """
    Clones Napoleonic Wars' Naval Harbor (scn_lab_nav_nw_naval.sco = NW scn_mp_naval.sco):
      - Keeps all 29 original NW harbor piers, twin 59k-tri Schooners, longboats & cannons
        and preserves NW's exact terrain ground_paint & AI mesh tail.
      - Replaces the 89 multiplayer spawn points with tight close-quarters ambush EPs
        (EP 0, 1, 2, 3, 9) + exit passage (5, 3) on the South-West Harbor Pier right beside
        the moored Schooner (X=153..170, Y=158..173, Z=0.85m).
    """
    nw_naval_path = os.path.join(LAB_SCO_DIR, "scn_lab_nav_nw_naval.sco")
    if not os.path.isfile(nw_naval_path):
        raise FileNotFoundError(
            f"Missing {nw_naval_path}; ensure inject_naval_showcase_scenes.py runs before inject_tihr_carrier.py"
        )
    nw_magic, nw_ver, _, nw_objs, nw_tail = parse_sco(nw_naval_path)
    objs = [list(o) for o in nw_objs if o[0] != 1]

    # Full EPs for mt_sneak_caught_fight (EP 0 + nearest 6 guards from EP 2..9),
    # mt_alley_fight (EP 0, 2, 3, 9) & mt_back_alley_kill_local_merchant (EP 0, 1)
    # Placed right on the South-West Harbor Pier & shoreline beside the moored 59k-tri Schooner!
    objs.append(make_ep(0, 168.0, 160.0, 0.85, 315.0))  # Player
    objs.append(make_ep(1, 156.5, 172.0, 0.85, 135.0))  # Local Merchant target
    objs.append(make_ep(2, 163.5, 164.0, 0.85, 135.0))  # Guard 1 / Ally rescuer
    objs.append(make_ep(3, 158.0, 170.5, 0.85, 135.0))  # Guard 2 / Bandit ambusher
    objs.append(make_ep(4, 160.5, 166.5, 0.85, 135.0))  # Guard 3
    objs.append(make_ep(5, 155.5, 168.5, 0.85, 125.0))  # Guard 4
    objs.append(make_ep(6, 157.5, 173.0, 0.85, 145.0))  # Guard 5
    objs.append(make_ep(7, 161.5, 171.5, 0.85, 160.0))  # Guard 6 / Escape fallback
    objs.append(make_ep(8, 154.0, 171.5, 0.85, 130.0))  # Guard 7
    objs.append(make_ep(9, 153.5, 169.5, 0.85, 120.0))  # Guard 8 / Secondary ambush
    objs.append(make_passage(5, 3, 169.5, 158.0, 1.50, sx=2.4, sy=2.4, sz=2.4))

    # Build a clean local AI mesh over the SW Harbor Pier & shoreline so ambush NPCs path cleanly
    ai = AIMeshBuilder()
    ai.add_world_grid([152.0, 158.0, 164.0, 170.0], [157.0, 163.0, 169.0, 174.5], 0.72)

    out = os.path.join(LAB_SCO_DIR, "scn_town_2_alley.sco")
    write_sco(out, nw_magic, nw_ver, objs, replace_tail_aimesh(nw_tail, ai.pack()))
    return len(ai.verts), len(ai.faces)


def main():
    if not os.path.isdir(LAB_SCO_DIR):
        print(f"[SKIP] inject_tihr_carrier.py: {LAB_SCO_DIR} not present; skipping.")
        return
    archive_town_2()
    _, props_lower = load_id_map(ID_PROPS_PATH)
    ph = PropHelper(props_lower)
    magic, ver, base_objs, tail = load_carrier_base()

    builders = [
        ("town_2_castle", build_town_2_castle),
        ("town_2_center", build_town_2_center),
        ("town_2_tavern", build_town_2_tavern),
        ("town_2_store",  build_town_2_store),
        ("town_2_prison", build_town_2_prison),
        ("town_2_arena",  build_town_2_arena),
        ("town_2_walls",  build_town_2_walls),
        ("town_2_alley",  build_town_2_alley),
    ]
    summary = []
    for name, fn in builders:
        nv, nf = fn(magic, ver, base_objs, tail, ph)
        summary.append(f"{name}(ai={nv}v/{nf}f)")
    print(f"  [Tihr Carrier Flagship v4 — Open Deck Plaza+Tavern / Oak Cabin / 3F Cargo Store / NW Harbor] built 8 town_2 .sco scenes: {', '.join(summary)}")


if __name__ == "__main__":
    main()
