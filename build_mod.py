import csv
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import collections
from decimal import Decimal, getcontext, ROUND_HALF_UP

getcontext().prec = 36

PROJECT = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(PROJECT, "_tools", "MasadaTools")
REPORTS = os.path.join(PROJECT, "reports")
BUILD = os.path.join(PROJECT, "build")
WORK_ITEMS = os.path.join(PROJECT, "work_items")
WORK_SHIPS = os.path.join(PROJECT, "work_ships")
WORK_MERGED = os.path.join(PROJECT, "work_merged")
RETOC = os.path.join(TOOLS, "retoc", "retoc.exe")
RAW_ITEMS = os.path.join(TOOLS, "raw_unpack_itemnames")
RAW_SHIPS = os.path.join(TOOLS, "raw_unpack_descrzh")
GAME_REPORTS = os.path.join(TOOLS, "reports")
CATALOG_META = os.path.join(GAME_REPORTS, "catalog_meta.json")

# Single merged mod container (submission stem: Masada-Windows_<ID>_1_P)
MOD_NAME = "Masada-Windows_XHLEconomicOverhaul_1_P"

# ---------------- final constants ----------------
ORE_P0 = Decimal("50")
W_MINE = Decimal("500")
ORE_V_REF = Decimal("0.04")
ORE_W_REF = Decimal("25")
ORE_THETA_SPACE = Decimal("0.5")
ORE_THETA_WEIGHT = Decimal("0.5")
ORE_S_T = Decimal("0.10")
ORE_S_R = Decimal("1.00")
ORE_R_CAP = Decimal("10")
ORE_CLAMP = (Decimal("-0.20"), Decimal("0.50"))

V_REF = Decimal("10")
W_CRAFT0 = Decimal("50")              # production labor = 5 * buildPoints
PRODUCT_S_SPACE = Decimal("0.05")
PRODUCT_SPACE_CLAMP = (Decimal("-0.20"), Decimal("1.00"))
LEVEL_STEP = Decimal("0.10")
UNIVERSAL_MODULE_LEVEL_MOD = Decimal("0.05")
TECH_TABLE = [Decimal("0.15"), Decimal("0.30"), Decimal("0.50"), Decimal("1.10"), Decimal("1.70"), Decimal("2.00")]
FUEL_REF_DENSITY = Decimal("2000")     # Small: 2000 fuel / (1x1 cell), stack-independent
FUEL_COMPRESS_SLOPE = Decimal("0.20")  # r_compress = 20% * (C - 1)
# Bounty reward scheme A: continuous piecewise scaling by original credit value
BOUNTY_LOW_BREAK = Decimal("100000")
BOUNTY_HIGH_BREAK = Decimal("500000")
BOUNTY_LOW_RATE = Decimal("1.75")
BOUNTY_MID_RATE = Decimal("1.45")
BOUNTY_HIGH_RATE = Decimal("1.30")
BOUNTY_ROUND_STEP = Decimal("1000")
RESTRICTED_WEAPON_ITEMS = {
    "Item_Railgun_Medium", "Item_Turret_Railgun_Large", "Item_Turret_Small_Railgun",
    "Item_PulseCannon_Medium", "Item_Turret_PulseCannon_Large", "Item_Turret_Small_PulseCannon",
}
EXCLUDED_ITEM_ROWS = {
    "Item_Credits", "Item_Commodities", "Item_Food_Supplies", "Item_Precious_Ingots", "Item_DogTag",
    "Item_DataLog_Bounty", "Item_DataLog_BatoomasJournal", "Item_Captain_Test", "Item_Small_Testing_Afterburner",
    "Item_Spinal_Sulaki_Frigate_Mataka", "Item_Spinal_Saidar_Fighter_Bomber", "Item_Spinal_Bedulin_Cruiser_Samum",
    "Item_Spinal_Orunai_Fighter_Tiller", "Item_Spinal_Bedulin_Corvette_Amil", "Item_Spinal_Orunai_Fighter_Hound",
    "Blueprint_Ship_Fighter_Crab",
}
FUEL_STACK = {"Item_Fuel_Small": 20, "Item_Fuel_Medium": 20, "Item_Fuel_Large": 20}

# asteroid data extracted from DT_Asteroids / DT_AsteroidBelt (Aramat, Exodus, Harra)
ORE_ASTEROID = {
    "Item_Ore_Tratinite": ("25.0", (80.0, 55.0, 62.0)),
    "Item_Ice": ("19.166666", None),
    "Item_Bastal": ("100.0", (100.0, 100.0, 100.0)),
    "Item_Dexalate": ("32.0", (40.96, 9.15, 14.78)),
    "Item_Ore_Salican": ("47.0", (32.77, 5.03, 9.16)),
    "Item_Corund": ("130.0", (64.0, 30.25, 38.44)),
    "Item_Ore_Blumanite": ("350.0", (51.2, 16.64, 23.83)),
    "Item_Hephite": ("140.0", (0.0, 0.0, 2.18)),
    "Item_Ore_Rokannite": ("135.0", (6.87, 0.0, 0.0)),
    "Item_Vulspar": ("470.0", (26.21, 0.0, 5.68)),
    "Item_Ore_Galumite": ("1070.0", (20.97, 0.0, 3.52)),
    "Item_Ore_Hebalinazumtharain": ("1040.0", (10.74, 0.0, 1.35)),
}

SHIP_LEVELS = {
    "EShipSizeClass::Sc_Fighter": 1, "EShipSizeClass::Sc_Corvette": 2, "EShipSizeClass::Sc_Frigate": 3,
    "EShipSizeClass::Sc_Cruiser": 4, "EShipSizeClass::Sc_Capital": 5,
}
MODULE_LEVELS = {"Fighter": 1, "Corvette": 2, "Frigate": 3, "Cruiser": 4, "Capital": 5}
TURRET_LEVELS = {"Small": Decimal("1.5"), "Medium": Decimal("2.5"), "Large": Decimal("3.5"), "Huge": Decimal("4.5")}


def D(x):
    return Decimal(str(x))


def rh(x):
    v = int(D(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    # assets store prices as float32; report the actual value that will be read back
    f = struct.unpack("<f", struct.pack("<f", float(v)))[0]
    return int(round(f))


def round_step(x, step):
    step = D(step)
    return int((D(x) / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step)


def scale_bounty(x):
    v = D(x)
    if v <= BOUNTY_LOW_BREAK:
        out = v * BOUNTY_LOW_RATE
    elif v <= BOUNTY_HIGH_BREAK:
        out = BOUNTY_LOW_BREAK * (BOUNTY_LOW_RATE - BOUNTY_MID_RATE) + v * BOUNTY_MID_RATE
    else:
        out = (BOUNTY_LOW_BREAK * (BOUNTY_LOW_RATE - BOUNTY_MID_RATE)
               + BOUNTY_HIGH_BREAK * (BOUNTY_MID_RATE - BOUNTY_HIGH_RATE)
               + v * BOUNTY_HIGH_RATE)
    return round_step(out, BOUNTY_ROUND_STEP)


def clamp(x, lo_hi):
    lo, hi = lo_hi
    return max(lo, min(hi, x))


def parse_catalog_meta():
    """Load moduleSizes / moduleCategory / turretSize derived from ModuleData/TurretData tables."""
    data = json.load(open(CATALOG_META, encoding="utf-8"))
    meta = {}
    for item_row, v in data.items():
        meta[item_row] = {
            "sizes": list(v.get("sizes") or []),
            "category": v.get("category"),
            "turretSize": v.get("turretSize"),
        }
    return meta


def load_ore_asteroid():
    """Derive mining difficulty and Aramat/Exodus/Harra mixed-belt weights from new game dumps.

    Ice uses the documented no-weight convention (A = 1) because it is also common in dedicated ice belts.
    """
    asteroids = json.load(open(os.path.join(GAME_REPORTS, "asteroids.json"), encoding="utf-8"))
    belts = json.load(open(os.path.join(GAME_REPORTS, "asteroid_belts.json"), encoding="utf-8"))
    diff_by_item = {}
    asteroid_item = {}
    for row in asteroids:
        item_row = (row.get("OreItem") or {}).get("RowName")
        if not item_row or item_row == "None":
            continue
        asteroid_item[row["__row"]] = item_row
        diff_by_item[item_row] = row.get("MiningDifficulty")

    weights = collections.defaultdict(dict)
    for tr in ("Aramat", "Exodus", "Harra"):
        belt_name = f"Belt_Mixed_{tr}_Small"
        belt = next((b for b in belts if b["__row"] == belt_name), None)
        if belt is None:
            raise RuntimeError(f"missing asteroid belt row {belt_name}")
        wmap = {}
        for a in belt.get("AsteroidTypes") or []:
            arow = (a.get("AsteroidType") or {}).get("RowName")
            item_row = asteroid_item.get(arow)
            if item_row:
                wmap[item_row] = D(a.get("SpawnWeight", 0))
        for item_row in diff_by_item:
            weights[item_row][tr] = wmap.get(item_row, D(0))

    out = {}
    for item_row, diff in diff_by_item.items():
        if item_row == "Item_Ice":
            sw = None
        else:
            sw = tuple(weights[item_row][tr] for tr in ("Aramat", "Exodus", "Harra"))
        out[item_row] = (str(diff), sw)

    # sanity check against the balance baseline values documented for this overhaul
    for item_row, (old_diff, old_sw) in ORE_ASTEROID.items():
        if item_row not in out:
            raise RuntimeError(f"ore {item_row} missing asteroid data in reports")
        new_diff, new_sw = out[item_row]
        if abs(float(new_diff) - float(old_diff)) > 1e-4:
            raise RuntimeError(f"ore {item_row} mining difficulty drifted: {old_diff} -> {new_diff}")
        if old_sw is not None:
            if new_sw is None or len(new_sw) != 3 or any(abs(float(a) - float(b)) > 1e-4 for a, b in zip(new_sw, old_sw)):
                raise RuntimeError(f"ore {item_row} spawn weights drifted: {old_sw} -> {new_sw}")
    return out


def parse_cost_list(cost):
    out = {}
    for e in cost or []:
        item = (e.get("Item") or {}).get("RowName")
        cnt = e.get("Count")
        if item:
            out[item] = out.get(item, 0.0) + float(cnt or 0)
    return out


def tech_key_to_n(key):
    m = re.search(r"Tl_(\d+)", str(key))
    return int(m.group(1)) if m else None


def build():
    os.makedirs(REPORTS, exist_ok=True)
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(BUILD, exist_ok=True)

    items = json.load(open(os.path.join(TOOLS, "reports", "items.json"), encoding="utf-8"))
    ships = json.load(open(os.path.join(TOOLS, "reports", "ships.json"), encoding="utf-8"))
    trades = json.load(open(os.path.join(TOOLS, "reports", "trades.json"), encoding="utf-8"))
    bounty_tables = json.load(open(os.path.join(TOOLS, "reports", "bounty_tables.json"), encoding="utf-8"))["tables"]
    catalog_meta = parse_catalog_meta()
    ore_asteroid = load_ore_asteroid()

    item_by_row = {r["__row"]: r for r in items}
    item_by_table = collections.defaultdict(list)
    for r in items:
        item_by_table[r["__table"]].append(r)
    ship_by_row = {r["__row"]: r for r in ships}
    ship_by_table = collections.defaultdict(list)
    for r in ships:
        ship_by_table[r["__table"]].append(r)

    table_lines = []
    errors = []

    # ---------------- ores ----------------
    ore_price = {}
    ore_info = {}
    for r in items:
        if r["Category"] != "EItemCategory::Ic_Ore":
            continue
        row = r["__row"]
        if row not in ore_asteroid:
            errors.append(f"missing asteroid data for ore {row}")
            continue
        d_str, sw = ore_asteroid[row]
        Ddiff = D(d_str)
        A = D(1) if sw is None else sum(D(x) / D(100) for x in sw) / D(3)
        R = min(ORE_R_CAP, (D(1) / A).sqrt())
        gw, gh, stack, wt = int(r["GridWidth"]), int(r["GridHeight"]), int(r["MaxStackSize"]), D(r["Weight"])
        v = D(gw * gh) / D(stack)
        L = ORE_THETA_SPACE * (v / ORE_V_REF) + ORE_THETA_WEIGHT * (wt / ORE_W_REF)
        rt = clamp(ORE_S_T * (L - D(1)), ORE_CLAMP)
        rr = ORE_S_R * (R - D(1))
        c_mine = Ddiff / D(100) / D("1.5") * W_MINE
        raw_price = (ORE_P0 + c_mine) * (D(1) + rt) * (D(1) + rr)
        price = rh(raw_price)
        ore_price[row] = price
        ore_info[row] = dict(D=float(Ddiff), A=float(A), R=float(R), c_mine=float(c_mine), r_transport=float(rt), r_rarity=float(rr), price=price, old=r["BaseValue"], w_v_d=float(D(gw * gh) / D(stack)))
    if len(ore_price) != 12:
        errors.append(f"expected 12 ores, got {len(ore_price)}")

    # ---------------- faction tiers ----------------
    avail = collections.defaultdict(set)
    for tr in trades:
        for g in tr.get("ItemLoadout", []):
            for e in g.get("Entries", []):
                rn = ((e.get("ItemType") or {}).get("RowName"))
                if rn:
                    avail[rn].add(tr["__table"])
        for g in tr.get("ShipsForSale", []):
            for e in g.get("Entries", []):
                rn = ((e.get("Hull") or {}).get("RowName"))
                if rn:
                    avail[rn].add(tr["__table"])
    exclusive = {rn for rn, tabs in avail.items() if len(tabs) == 1}
    true_ships = sorted(rn for rn in exclusive if rn in ship_by_row)
    true_blueprints = sorted(rn for rn in exclusive if rn in item_by_row and ("Blueprint" in rn))
    broad_ships = sorted(rn for rn in ship_by_row if "Inari" in rn and ship_by_row[rn].get("SizeClass") in SHIP_LEVELS and float(ship_by_row[rn].get("Price", 0)) > 0)
    restricted_items = sorted(rn for rn in RESTRICTED_WEAPON_ITEMS if rn in item_by_row)
    if len(true_ships) != 8 or len(true_blueprints) != 8 or len(broad_ships) != 4 or len(restricted_items) != 6:
        errors.append(f"faction list mismatch: true_ships={true_ships}, true_bps={true_blueprints}, broad_ships={broad_ships}, restricted={restricted_items}")
    broad_items = set(broad_ships) | set(restricted_items)

    def item_faction(row):
        if row in true_ships:
            return Decimal("1.20"), "true"
        if row in broad_items:
            return Decimal("1.10"), "broad"
        return Decimal("1"), "generic"

    def bp_faction(row, target):
        # blueprint row itself may be exclusive, or target may be faction-tier
        if row in true_blueprints or target in true_ships:
            return Decimal("12"), "true"   # 10 * 1.2 * 1.2 = 14.4 base = 12 * faction item price
        if target in broad_items or row in exclusive and row not in true_blueprints:
            # Inari ship blueprints or restricted weapon blueprints (target broad)
            return Decimal("11"), "broad"
        if target in broad_items:
            return Decimal("11"), "broad"
        return Decimal("10"), "generic"

    # ---------------- items: price calc ----------------
    item_updates = {}  # table -> row -> dict(BaseValue, TechPrices maybe, MaxStack maybe)
    price_rows = []

    def add_price_row(kind, table, row, tech, old, new, mat_old=None, mat_new=None, labor=None, rs=None, rl=None, rt=None, fac=None, note=""):
        price_rows.append(dict(kind=kind, table=table, row=row, tech=tech, old=old, new=new,
                               ratio=(new / old if old else ""), material_old=mat_old, material_new=mat_new,
                               labor=labor, space_mod=rs, level_mod=rl, tech_mod=rt, faction_mod=fac, note=note))

    # ores
    for row, p in ore_price.items():
        r = item_by_row[row]
        item_updates.setdefault(r["__table"], {}).setdefault(row, {})["BaseValue"] = p
        add_price_row("ore", r["__table"], row, 0, r["BaseValue"], p, note=f"D={ore_info[row]['D']:.1f}, mine={ore_info[row]['c_mine']:.1f}, transport={ore_info[row]['r_transport']*100:.2f}%, rarity={ore_info[row]['r_rarity']*100:.2f}%")

    # ships (compute before blueprints because ship blueprints need ship final price)
    ship_updates = {}
    ship_new_price = {}
    ship_profit = {}
    for table, rows in ship_by_table.items():
        for r in rows:
            row = r["__row"]
            sc = r.get("SizeClass")
            old_price = float(r.get("Price", 0))
            if old_price <= 0 or not r.get("BuildCost"):
                continue
            if sc not in SHIP_LEVELS:
                errors.append(f"unexpected positive-price ship class {row} {sc}")
                continue
            cost = parse_cost_list(r.get("BuildCost"))
            bad = [k for k in cost if k not in ore_price]
            if bad:
                errors.append(f"ship {row} non-ore inputs {bad}")
                continue
            mat = sum(D(q) * D(ore_price[k]) for k, q in cost.items())
            bp = D(r.get("BuildPointCost", 0))
            labor = bp / V_REF * W_CRAFT0
            core = mat + labor
            rl = LEVEL_STEP * (SHIP_LEVELS[sc] - 1)
            fac, tier = item_faction(row)
            new_price = rh(core * (D(1) + rl) * fac)
            ship_new_price[row] = new_price
            ship_updates.setdefault(table, {})[row] = {"Price": new_price}
            # compute old material via old ore BaseValues
            old_ore = {x["__row"]: x["BaseValue"] for x in items if x["Category"] == "EItemCategory::Ic_Ore"}
            old_mat = sum(D(q) * D(old_ore[k]) for k, q in cost.items())
            add_price_row("ship", table, row, 0, old_price, new_price, mat_old=float(old_mat), mat_new=float(mat), labor=float(labor), rs=0.0, rl=float(rl), rt=0.0, fac=float(fac), note=f"tier={tier}, bp={bp}")

    # craftable modules/turrets/fuel/deployables
    craftable_t1_price = {}
    blueprint_updates = {}
    for row, r in item_by_row.items():
        cat = r["Category"]
        table = r["__table"]
        if cat in ("EItemCategory::Ic_Module", "EItemCategory::Ic_Turret"):
            if not r.get("BuildCost"):
                # spinal / test/no-recipe rows
                continue
            meta = catalog_meta.get(row)
            if not meta:
                errors.append(f"no catalog meta for {row}")
                continue
            cost_t = {1: parse_cost_list(r.get("BuildCost"))}
            bp_t = {1: D(r.get("BuildPointCost", 0))}
            for ov in r.get("BuildCostOverrides") or []:
                tn = tech_key_to_n(ov.get("Key"))
                val = ov.get("Value") or {}
                if tn:
                    cost_t[tn] = parse_cost_list(val.get("Cost"))
                    bp_t[tn] = D(val.get("BuildPointCost", 0))
            if any(t not in cost_t for t in range(1, 7)):
                errors.append(f"{row} missing tech recipes: {sorted(cost_t)}")
                continue
            # level modifier
            if cat == "EItemCategory::Ic_Module":
                sizes = meta.get("sizes") or []
                if sizes:
                    lv = max(MODULE_LEVELS[s] for s in sizes if s in MODULE_LEVELS) if any(s in MODULE_LEVELS for s in sizes) else None
                    if lv is None:
                        errors.append(f"unknown moduleSizes {row} {sizes}")
                        continue
                    rl = LEVEL_STEP * (lv - 1)
                    lv_note = f"moduleSizes={sizes}"
                else:
                    rl = UNIVERSAL_MODULE_LEVEL_MOD
                    lv_note = f"universal:{meta.get('category')}"
            else:
                tsize = meta.get("turretSize")
                if tsize not in TURRET_LEVELS:
                    errors.append(f"unknown turretSize {row} {tsize}")
                    continue
                rl = LEVEL_STEP * (TURRET_LEVELS[tsize] - 1)
                lv_note = f"turretSize={tsize}"
            # space modifier (uses actual stack)
            gw, gh, stack = int(r["GridWidth"]), int(r["GridHeight"]), int(r["MaxStackSize"])
            v = D(gw * gh) / D(stack)
            rs = clamp(PRODUCT_S_SPACE * (v - 1), PRODUCT_SPACE_CLAMP)
            fac, tier = item_faction(row)
            tech_prices = []
            for T in range(1, 7):
                cost = cost_t[T]
                bad = [k for k in cost if k not in ore_price]
                if bad:
                    errors.append(f"{row} T{T} non-ore inputs {bad}")
                    continue
                mat = sum(D(q) * D(ore_price[k]) for k, q in cost.items())
                bp = bp_t[T]
                labor = bp / V_REF * W_CRAFT0
                core = mat + labor
                rtech = TECH_TABLE[T - 1]
                new_price = rh(core * (D(1) + rs) * (D(1) + rl) * (D(1) + rtech) * fac)
                tech_prices.append(new_price)
                old_price = r["BaseValue"] if T == 1 else next((x["Value"] for x in (r.get("TechLevelPrices") or []) if tech_key_to_n(x["Key"]) == T), None)
                add_price_row("module" if cat == "EItemCategory::Ic_Module" else "turret", table, row, T, old_price, new_price, mat_old=None, mat_new=float(mat), labor=float(labor), rs=float(rs), rl=float(rl), rt=float(rtech), fac=float(fac), note=f"{lv_note}, tier={tier}")
            if len(tech_prices) == 6:
                craftable_t1_price[row] = tech_prices[0]
                item_updates.setdefault(table, {}).setdefault(row, {})["BaseValue"] = tech_prices[0]
                item_updates[table][row]["TechPrices"] = tech_prices
        elif cat in ("EItemCategory::Ic_Fuel", "EItemCategory::Ic_Deployable"):
            if not r.get("BuildCost"):
                continue
            cost = parse_cost_list(r.get("BuildCost"))
            bad = [k for k in cost if k not in ore_price]
            if bad:
                errors.append(f"{row} non-ore inputs {bad}")
                continue
            # fuel uses modified stack for space modifier
            gw, gh, stack_old = int(r["GridWidth"]), int(r["GridHeight"]), int(r["MaxStackSize"])
            stack_new = FUEL_STACK.get(row, stack_old)
            v = D(gw * gh) / D(stack_new)
            rs = clamp(PRODUCT_S_SPACE * (v - 1), PRODUCT_SPACE_CLAMP)
            mat = sum(D(q) * D(ore_price[k]) for k, q in cost.items())
            bp = D(r.get("BuildPointCost", 0))
            labor = bp / V_REF * W_CRAFT0
            core = mat + labor
            fac, tier = item_faction(row)
            r_compress = Decimal(0)
            if cat == "EItemCategory::Ic_Fuel":
                fuel_amount = D(r.get("FuelAmount", 0))
                cells = Decimal(gw * gh)
                # compression is intrinsic fuel density per item cell, independent of stack size
                item_density = fuel_amount / cells if cells > 0 else Decimal(0)
                compression_ratio = item_density / FUEL_REF_DENSITY
                r_compress = FUEL_COMPRESS_SLOPE * (compression_ratio - D(1))
            new_price = rh(core * (D(1) + rs) * (D(1) + r_compress) * fac)
            craftable_t1_price[row] = new_price
            upd = item_updates.setdefault(table, {}).setdefault(row, {})
            upd["BaseValue"] = new_price
            if row in FUEL_STACK:
                # record final stack for every fuel type so read-back validation covers all three
                upd["MaxStack"] = stack_new
            old_ore = {x["__row"]: x["BaseValue"] for x in items if x["Category"] == "EItemCategory::Ic_Ore"}
            old_mat = sum(D(q) * D(old_ore[k]) for k, q in cost.items())
            note = (f"stack {stack_old}->{stack_new}" if stack_new != stack_old else "stack unchanged") + f", tier={tier}"
            if cat == "EItemCategory::Ic_Fuel":
                note += f", compress={float(r_compress) * 100:.2f}%"
            add_price_row("fuel" if cat == "EItemCategory::Ic_Fuel" else "deployable", table, row, 0, r["BaseValue"], new_price, mat_old=float(old_mat), mat_new=float(mat), labor=float(labor), rs=float(rs), rl=0.0, rt=0.0, fac=float(fac), note=note)

    # blueprints
    for row, r in item_by_row.items():
        cat = r["Category"]
        if cat not in ("EItemCategory::Ic_BlueprintItem", "EItemCategory::Ic_BlueprintShip"):
            continue
        if row == "Blueprint_Ship_Fighter_Crab":
            continue
        link_item = (r.get("BlueprintItemLink") or {}).get("RowName")
        link_ship = (r.get("BlueprintShipLink") or {}).get("RowName")
        target = None
        target_kind = None
        if link_item and link_item != "None":
            target, target_kind = link_item, "item"
        elif link_ship and link_ship != "None":
            target, target_kind = link_ship, "ship"
        if not target:
            errors.append(f"blueprint {row} has no target link")
            continue
        if target_kind == "item":
            if target not in craftable_t1_price:
                errors.append(f"blueprint {row} target item {target} has no price")
                continue
            # craftable_t1_price already includes the target item's faction multiplier
            target_final = craftable_t1_price[target]
        else:
            if target not in ship_new_price:
                errors.append(f"blueprint {row} target ship {target} has no price")
                continue
            target_final = ship_new_price[target]
        mult, tier = bp_faction(row, target)
        new_price = rh(D(mult) * D(target_final))
        upd = item_updates.setdefault(r["__table"], {}).setdefault(row, {})
        upd["BaseValue"] = new_price
        add_price_row("blueprint", r["__table"], row, 0, r["BaseValue"], new_price, fac=float(mult), note=f"target={target}({target_kind}), tier={tier}, mult={mult}")

    # ---------------- bounty tables (scheme A, continuous piecewise scaling) ----------------
    bounty_updates = {}
    bounty_rows_report = []
    for table, tinfo in sorted(bounty_tables.items()):
        rupd = {}
        for r in tinfo["rows"]:
            row = r["row"]
            old_min = int(round(float(r["min"])))
            old_max = int(round(float(r["max"])))
            new_min = scale_bounty(old_min)
            new_max = scale_bounty(old_max)
            rupd[row] = {"Min": new_min, "Max": new_max}
            bounty_rows_report.append(dict(table=table, row=row, old_min=old_min, old_max=old_max, new_min=new_min, new_max=new_max))
        bounty_updates[table] = {"path": tinfo["path"], "rows": rupd}
    if not bounty_updates:
        errors.append("no bounty tables loaded")

    if errors:
        print("BUILD ERRORS:")
        for e in errors:
            print("  -", e)
        sys.exit(1)

    # ---------------- write reports ----------------
    # expected values json for validator
    expected = {"items": item_updates, "ships": ship_updates, "bounties": bounty_updates}
    with open(os.path.join(REPORTS, "expected_values.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(expected, f, ensure_ascii=False, indent=1)

    with open(os.path.join(REPORTS, "price_table.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(price_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        for pr in price_rows:
            w.writerow(pr)

    with open(os.path.join(REPORTS, "bounty_table.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["table", "row", "old_min", "old_max", "new_min", "new_max"], lineterminator="\n")
        w.writeheader()
        for br in bounty_rows_report:
            w.writerow(br)

    summary = {
        "constants": {
            "ore": {"P0": float(ORE_P0), "W_mine": float(W_MINE), "s_R": float(ORE_S_R), "R_cap": float(ORE_R_CAP), "s_T": float(ORE_S_T), "transport_clamp": [float(x) for x in ORE_CLAMP]},
            "product": {"V_ref": float(V_REF), "W_craft0": float(W_CRAFT0), "s_S": float(PRODUCT_S_SPACE), "space_clamp": [float(x) for x in PRODUCT_SPACE_CLAMP], "level_step": float(LEVEL_STEP), "universal_module_level": float(UNIVERSAL_MODULE_LEVEL_MOD), "tech_table": [float(x) for x in TECH_TABLE]},
            "fuel_stack": FUEL_STACK,
            "fuel_compress": {"ref_density": float(FUEL_REF_DENSITY), "slope": float(FUEL_COMPRESS_SLOPE)},
            "bounty": {"low_break": int(BOUNTY_LOW_BREAK), "high_break": int(BOUNTY_HIGH_BREAK), "low_rate": float(BOUNTY_LOW_RATE), "mid_rate": float(BOUNTY_MID_RATE), "high_rate": float(BOUNTY_HIGH_RATE), "round_step": int(BOUNTY_ROUND_STEP)},
            "faction": {"true_ships": true_ships, "true_blueprints": true_blueprints, "broad_ships": broad_ships, "restricted_items": restricted_items},
            "mod_name": MOD_NAME,
        },
        "ore_info": ore_info,
        "ore_price": ore_price,
        "counts": {
            "item_rows_updated": sum(len(v) for v in item_updates.values()),
            "tables_items": len(item_updates),
            "ship_rows_updated": sum(len(v) for v in ship_updates.values()),
            "tables_ships": len(ship_updates),
            "bounty_rows_updated": sum(len(v["rows"]) for v in bounty_updates.values()),
            "tables_bounties": len(bounty_updates),
            "price_rows": len(price_rows),
        },
    }
    with open(os.path.join(REPORTS, "summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)

    # ---------------- patch item data chunks ----------------
    def locate_item_rows(raw, trows):
        groups = collections.defaultdict(list)
        for idx, r in enumerate(trows):
            w = float(r["Weight"])
            if w != 0.0:
                pat = struct.pack("<ff", w, float(r["BaseValue"]))
                prefix = 4
            else:
                pat = struct.pack("<iif", int(r["GridWidth"]), int(r["GridHeight"]), float(r["BaseValue"]))
                prefix = 8
            groups[pat].append((idx, prefix))
        offsets = [None] * len(trows)
        for pat, entries in groups.items():
            occ = [m.start() for m in re.finditer(re.escape(pat), raw)]
            if len(occ) != len(entries):
                raise RuntimeError(f"pattern mismatch rows={len(entries)} occ={len(occ)} first={trows[entries[0][0]]['__row']}")
            for (idx, prefix), off in zip(entries, occ):
                offsets[idx] = off + prefix
        if any(o is None for o in offsets):
            raise RuntimeError("unassigned rows")
        if any(offsets[i] >= offsets[i + 1] for i in range(len(offsets) - 1)):
            raise RuntimeError("non-monotonic row offsets")
        return offsets

    if os.path.isdir(WORK_ITEMS):
        shutil.rmtree(WORK_ITEMS)
    shutil.copytree(RAW_ITEMS, WORK_ITEMS)
    iman_path = os.path.join(WORK_ITEMS, "manifest.json")
    iman = json.load(open(iman_path, encoding="utf-8"))
    item_chunk_by_table = {}
    for cid, path in iman["chunk_paths"].items():
        item_chunk_by_table[os.path.basename(path)[:-len(".uasset")]] = cid
    item_diff_report = []
    for table, trows in sorted(item_by_table.items()):
        if table not in item_chunk_by_table:
            errors.append(f"item table {table} not in itemnames container")
            continue
        cid = item_chunk_by_table[table]
        chunk_file = os.path.join(WORK_ITEMS, "chunks", cid)
        raw0 = open(chunk_file, "rb").read()
        raw = bytearray(raw0)
        offsets = locate_item_rows(raw0, trows)
        table_updates = item_updates.get(table, {})
        n_changed = 0
        expected_diffs = set()
        for r, off in zip(trows, offsets):
            upd = table_updates.get(r["__row"])
            if not upd:
                continue
            cur_base = struct.unpack_from("<f", raw0, off)[0]
            if abs(cur_base - float(r["BaseValue"])) > 1e-3:
                raise RuntimeError(f"{table}/{r['__row']} base mismatch raw {cur_base} != {r['BaseValue']}")
            tp = r.get("TechLevelPrices") or []
            cnt = struct.unpack_from("<i", raw0, off + 8)[0]
            if cnt != len(tp):
                raise RuntimeError(f"{table}/{r['__row']} tech count {cnt} != {len(tp)}")
            for k, entry in enumerate(tp):
                voff = off + 20 + 12 * k
                cur = struct.unpack_from("<f", raw0, voff)[0]
                if abs(cur - float(entry["Value"])) > 1e-3:
                    raise RuntimeError(f"{table}/{r['__row']} tech[{k}] mismatch {cur} != {entry['Value']}")
            max_off = off + 12 + 12 * cnt
            cur_stack = struct.unpack_from("<i", raw0, max_off)[0]
            if cur_stack != int(r["MaxStackSize"]):
                raise RuntimeError(f"{table}/{r['__row']} maxstack mismatch raw {cur_stack} != {r['MaxStackSize']}")
            n_changed += 1
            if "BaseValue" in upd:
                struct.pack_into("<f", raw, off, float(upd["BaseValue"]))
                for b in range(4):
                    expected_diffs.add(off + b)
            if "TechPrices" in upd:
                vals = upd["TechPrices"]
                struct.pack_into("<f", raw, off, float(vals[0]))
                for b in range(4):
                    expected_diffs.add(off + b)
                for k, v in enumerate(vals):
                    voff = off + 20 + 12 * k
                    struct.pack_into("<f", raw, voff, float(v))
                    for b in range(4):
                        expected_diffs.add(voff + b)
            if "MaxStack" in upd and int(upd["MaxStack"]) != cur_stack:
                struct.pack_into("<i", raw, max_off, int(upd["MaxStack"]))
                for b in range(4):
                    expected_diffs.add(max_off + b)
        actual_diffs = {i for i, (a, b) in enumerate(zip(raw0, raw)) if a != b}
        if not actual_diffs.issubset(expected_diffs):
            raise RuntimeError(f"{table} unexpected diffs {sorted(actual_diffs - expected_diffs)[:10]}")
        if n_changed:
            open(chunk_file, "wb").write(bytes(raw))
            item_diff_report.append((table, n_changed, len(actual_diffs)))

    # ---------------- patch ship data chunks ----------------
    if os.path.isdir(WORK_SHIPS):
        shutil.rmtree(WORK_SHIPS)
    shutil.copytree(RAW_SHIPS, WORK_SHIPS)
    sman_path = os.path.join(WORK_SHIPS, "manifest.json")
    sman = json.load(open(sman_path, encoding="utf-8"))
    ship_chunk_by_table = {}
    for cid, path in sman["chunk_paths"].items():
        ship_chunk_by_table[os.path.basename(path)[:-len(".uasset")]] = cid
    # sync overlapping item chunks from patched item workdir
    sync_count = 0
    for table, cid in item_chunk_by_table.items():
        if cid in sman["chunk_paths"]:
            shutil.copyfile(os.path.join(WORK_ITEMS, "chunks", cid), os.path.join(WORK_SHIPS, "chunks", cid))
            sync_count += 1
    ship_diff_report = []
    for table, supd in sorted(ship_updates.items()):
        if table not in ship_chunk_by_table:
            errors.append(f"ship table {table} not in descrzh container")
            continue
        cid = ship_chunk_by_table[table]
        chunk_file = os.path.join(WORK_SHIPS, "chunks", cid)
        raw0 = open(chunk_file, "rb").read()
        raw = bytearray(raw0)
        trows = ship_by_table[table]
        groups = collections.defaultdict(list)
        for idx, r in enumerate(trows):
            if float(r.get("Price", 0)) > 0:
                groups[struct.pack("<f", float(r["Price"]))].append(idx)
        offsets = {}
        for pat, idxs in groups.items():
            occ = [m.start() for m in re.finditer(re.escape(pat), raw0)]
            if len(occ) != len(idxs):
                raise RuntimeError(f"ship {table} price pattern mismatch rows={len(idxs)} occ={len(occ)}")
            for idx, off in zip(idxs, occ):
                offsets[trows[idx]["__row"]] = off
        expected_diffs = set()
        for row, upd in supd.items():
            off = offsets.get(row)
            if off is None:
                raise RuntimeError(f"ship {table}/{row} offset missing")
            cur = struct.unpack_from("<f", raw0, off)[0]
            if abs(cur - float(ship_by_row[row]["Price"])) > 1e-3:
                raise RuntimeError(f"ship {table}/{row} price mismatch")
            struct.pack_into("<f", raw, off, float(upd["Price"]))
            for b in range(4):
                expected_diffs.add(off + b)
        actual_diffs = {i for i, (a, b) in enumerate(zip(raw0, raw)) if a != b}
        if not actual_diffs.issubset(expected_diffs):
            raise RuntimeError(f"ship {table} unexpected diffs")
        open(chunk_file, "wb").write(bytes(raw))
        ship_diff_report.append((table, len(supd), len(actual_diffs)))

    # ---------------- merge both patched work dirs into one raw container source ----------------
    if os.path.isdir(WORK_MERGED):
        shutil.rmtree(WORK_MERGED)
    shutil.copytree(WORK_ITEMS, WORK_MERGED)
    mman_path = os.path.join(WORK_MERGED, "manifest.json")
    mman = json.load(open(mman_path, encoding="utf-8"))
    ship_header_files = {f for f in os.listdir(os.path.join(WORK_SHIPS, "chunks"))
                         if f.endswith("00000006") and len(f) == 24}
    merged_added = []
    for cid, path in sman["chunk_paths"].items():
        if cid in mman["chunk_paths"]:
            # shared chunk: verify the synced bytes are identical before merging
            b1 = open(os.path.join(WORK_ITEMS, "chunks", cid), "rb").read()
            b2 = open(os.path.join(WORK_SHIPS, "chunks", cid), "rb").read()
            if b1 != b2:
                raise RuntimeError(f"overlapping chunk {cid} differs between work dirs")
            continue
        if cid in ship_header_files:
            continue
        src = os.path.join(WORK_SHIPS, "chunks", cid)
        shutil.copyfile(src, os.path.join(WORK_MERGED, "chunks", cid))
        mman["chunk_paths"][cid] = path
        merged_added.append(os.path.basename(path))

    # ---------------- patch base bounty tables and merge into container ----------------
    base_utoc = os.path.join(TOOLS, "BasePaks", "Masada-Windows.utoc")
    res = subprocess.run([RETOC, "list", "--path", base_utoc], capture_output=True, text=True, errors="replace")
    if res.returncode != 0:
        raise RuntimeError("retoc list base failed: " + res.stderr[:500])
    base_chunk_by_path = {}
    for line in res.stdout.splitlines():
        parts = line.split(None, 3)
        if len(parts) >= 4 and parts[2] == "ExportBundleData":
            p = parts[3].strip().replace("\\", "/")
            if p.startswith("../../../"):
                p = p[9:]
            base_chunk_by_path[p] = parts[1]
    bounty_diff_report = []
    merged_bounty_added = []
    for table, tinfo in sorted(bounty_tables.items()):
        rel_path = tinfo["path"].replace("\\", "/")
        cid = base_chunk_by_path.get(rel_path)
        if not cid:
            raise RuntimeError(f"bounty table {table} not found in base container: {rel_path}")
        if cid in mman["chunk_paths"]:
            raise RuntimeError(f"bounty chunk collision {table} {cid}")
        raw_path = os.path.join(TOOLS, "raw_base", *rel_path.split("/"))
        raw0 = open(raw_path, "rb").read()
        raw = bytearray(raw0)
        upd_rows = bounty_updates[table]["rows"]
        groups = collections.defaultdict(list)
        for r in tinfo["rows"]:
            row = r["row"]
            old_min = int(round(float(r["min"])))
            old_max = int(round(float(r["max"])))
            groups[(old_min, old_max)].append(row)
        expected_diffs = set()
        for (old_min, old_max), rows in groups.items():
            pat = struct.pack("<ii", old_min, old_max)
            occ = [m.start() for m in re.finditer(re.escape(pat), raw0)]
            if len(occ) != len(rows):
                raise RuntimeError(f"bounty {table} pattern mismatch rows={len(rows)} occ={len(occ)} pair=({old_min},{old_max})")
            new_min = upd_rows[rows[0]]["Min"]
            new_max = upd_rows[rows[0]]["Max"]
            new_pat = struct.pack("<ii", new_min, new_max)
            for off in occ:
                raw[off:off + 8] = new_pat
                for b in range(8):
                    expected_diffs.add(off + b)
        actual_diffs = {i for i, (a, b) in enumerate(zip(raw0, raw)) if a != b}
        if not actual_diffs.issubset(expected_diffs):
            raise RuntimeError(f"bounty {table} unexpected diffs")
        if actual_diffs:
            open(os.path.join(WORK_MERGED, "chunks", cid), "wb").write(bytes(raw))
            mman["chunk_paths"][cid] = "../../../" + rel_path
            merged_bounty_added.append(os.path.basename(rel_path))
        bounty_diff_report.append((table, len(tinfo["rows"]), len(actual_diffs)))

    with open(mman_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(mman, f, ensure_ascii=False, indent=1)
    merged_header_files = [f for f in os.listdir(os.path.join(WORK_MERGED, "chunks"))
                           if f.endswith("00000006") and len(f) == 24]
    expected_pkgs = 38 + len(bounty_tables)
    if len(mman["chunk_paths"]) != expected_pkgs or len(merged_header_files) != 1 or len(merged_bounty_added) != len(bounty_tables):
        raise RuntimeError(f"merged chunk count unexpected: pkgs={len(mman['chunk_paths'])} expected={expected_pkgs} headers={merged_header_files} bounty={len(merged_bounty_added)}")

    # ---------------- pack single merged container with unique container id + matching header chunk ----------------
    def pack_unique(work, out_utoc):
        # pass 1: let retoc derive a unique container_id from the final output stem
        res = subprocess.run([RETOC, "pack-raw", work, out_utoc], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"retoc pack-raw pass1 failed: {res.stdout}\n{res.stderr}")
        info = subprocess.run([RETOC, "info", out_utoc], capture_output=True, text=True)
        m = re.search(r"container_id: FIoContainerId\(([0-9a-fA-F]+)\)", info.stdout)
        if not m:
            raise RuntimeError("cannot parse container_id from retoc info: " + info.stdout)
        V = int(m.group(1), 16)
        le = struct.pack("<Q", V)
        header_name = le.hex() + "00000006"
        chunks_dir = os.path.join(work, "chunks")
        old_headers = [f for f in os.listdir(chunks_dir) if f.endswith("00000006") and len(f) == 24]
        if len(old_headers) != 1:
            raise RuntimeError(f"expected exactly one container header chunk in {work}, got {old_headers}")
        old_header_path = os.path.join(chunks_dir, old_headers[0])
        content = bytearray(open(old_header_path, "rb").read())
        if content[:4] != bytes.fromhex("6e436f49"):
            raise RuntimeError("unexpected container header magic")
        if bytes(content[8:16]) != bytes.fromhex(old_headers[0][:16]):
            raise RuntimeError("old header container id mismatch")
        content[8:16] = le
        os.remove(old_header_path)
        open(os.path.join(chunks_dir, header_name), "wb").write(bytes(content))
        # pass 2: pack again with the same output stem so TOC container_id == header chunk id/content
        for ext in (".utoc", ".ucas"):
            p = out_utoc[:-5] + ext
            if os.path.exists(p):
                os.remove(p)
        res = subprocess.run([RETOC, "pack-raw", work, out_utoc], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"retoc pack-raw pass2 failed: {res.stdout}\n{res.stderr}")
        info = subprocess.run([RETOC, "info", out_utoc], capture_output=True, text=True)
        if f"FIoContainerId({V:016x})" not in info.stdout:
            raise RuntimeError("container id changed between passes: " + info.stdout)
        return V, header_name

    pack_tmp = os.path.join(BUILD, "_pack_tmp")
    os.makedirs(pack_tmp, exist_ok=True)
    merged_tmp_utoc = os.path.join(pack_tmp, MOD_NAME + ".utoc")
    merged_cid, merged_header = pack_unique(WORK_MERGED, merged_tmp_utoc)
    for ext in (".utoc", ".ucas"):
        shutil.copyfile(merged_tmp_utoc[:-5] + ext, os.path.join(BUILD, MOD_NAME + ext))
    # remove pack_tmp so build contains final containers only
    shutil.rmtree(pack_tmp)

    build_report = {
        "item_diffs": item_diff_report,
        "ship_diffs": ship_diff_report,
        "bounty_diffs": bounty_diff_report,
        "synced_overlapping_item_chunks": sync_count,
        "merged_extra_chunks": merged_added,
        "merged_bounty_chunks": merged_bounty_added,
        "merged_packages": len(mman["chunk_paths"]),
        "container_id": f"{merged_cid:016x}",
        "container_header_chunk": merged_header,
        "final_files": sorted(os.listdir(BUILD)),
    }
    with open(os.path.join(REPORTS, "build_report.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(build_report, f, ensure_ascii=False, indent=1)
    print("BUILD OK")
    print(json.dumps(summary["counts"], ensure_ascii=False))
    print("ore_price", ore_price)
    print("synced_chunks", sync_count)
    print("files", sorted(os.listdir(BUILD)))


if __name__ == "__main__":
    build()
