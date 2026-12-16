-- XHLEconProbe 1.0.0 · read-only market/economy probe for Masada Playtest 27304004 / UE4SS 4.0.0
local function log(msg) print("[XHLEconProbe] "..tostring(msg).."\n") end

local source = debug.getinfo(1, "S").source
local dir = source:match("^@(.+[/\\])[^/\\]+$") or "ue4ss/Mods/XHLEconProbe/Scripts/"
local logPath = dir .. "probe.log"

local G = StaticFindObject("/Script/Engine.Default__GameplayStatics")

local ORE_IDS = {
    ["Item_Ore_Tratinite"] = true, ["Item_Ore_Blumanite"] = true, ["Item_Ore_Salican"] = true,
    ["Item_Ore_Galumite"] = true, ["Item_Ore_Hebalinazumtharain"] = true, ["Item_Ore_Rokannite"] = true,
    ["Item_Ice"] = true, ["Item_Bastal"] = true, ["Item_Corund"] = true, ["Item_Dexalate"] = true,
    ["Item_Vulspar"] = true, ["Item_Hephite"] = true,
}
local FUEL_IDS = {
    ["Item_Fuel_Small"] = true, ["Item_Fuel_Medium"] = true, ["Item_Fuel_Large"] = true,
}
local SHIP_IDS = {
    ["Capital_Battleship_Sulaki_Nashak"] = true, ["Corvette_Sulaki_Heavy"] = true,
    ["Corvette_Orunai_Heavy_Shepperd"] = true, ["Corvette_Bedulin_Worker_Amil"] = true,
    ["Corvette_Bedulin_Support_Shafi"] = true, ["Corvette_Bedulin_Heavy_Qaddaf"] = true,
    ["Corvette_Inari_Heavy_Wakizashi"] = true, ["Corvette_Saidar_Gunship_Acolytus"] = true,
    ["Cruiser_Inari_Destroyer_Odachi"] = true, ["Small_Capital_Bedulin_Freighter_Zamila"] = true,
    ["Small_Capital_Bedulin_Light_Carrier_Hijin"] = true, ["Small_Capital_Bedulin_Destroyer_Samum"] = true,
    ["Cruiser_Scrapper_Light_Carrier_Carrion"] = true, ["Figher_Orunai_LightWorker_Tiller"] = true,
    ["Fighter_Sulaki_Interceptor_Skiv"] = true, ["Fighter_Bedulin_Interceptor_Sayyaf"] = true,
    ["Fighter_Bedulin_Scout_Dalil"] = true, ["Fighter_Inari_Interceptor_Tanto"] = true,
    ["Fighter_Saidar_Interceptor_Lector"] = true, ["Fighter_Saidar_Bomber_Libator"] = true,
    ["Fighter_Drones_Interceptor_Prowler"] = true, ["Figher_Scrapper_Raven"] = true,
    ["Fighter_Orunai_Hound"] = true, ["Frigate_Support_Orunai_Oxcart"] = true,
    ["Frigate_Transport_Orunai_Oxen"] = true, ["Frigate_Support_Sulaki_Madar"] = true,
    ["Frigate_Assault_Sulaki_Ratakin"] = true, ["Frigate_Support_Bedulin_Sannad"] = true,
    ["Frigate_Assault_Bedulin_Battash"] = true, ["Frigate_Flak_Saidar_Diaconus"] = true,
    ["Frigate_Flak_Inari_Uchigatana"] = true,
}
local GI_KEYS = {
    "MarketTickInterval", "MarketPriceSpread", "MarketPriceStdDevPercent",
    "MarketTierGapMinPercent", "MarketTierGapMaxPercent", "MarketDriftMaxPercent",
    "MarketRecoveryPercent", "MarketImpactCreditsPerPercent", "MarketImpactMaxPerUnitPercent",
    "MarketStockImpactMultiplierMin", "MarketStockImpactMultiplierMax",
    "bMarketNpcSalesMovePrices", "MarketDestructionImpactMultiplier",
    "MarketUnrecoveredSalvageImpactMultiplier", "MarketModuleSalvageImpactMultiplier",
    "MarketBuyTaxPercentAtMinStanding", "MarketBuyTaxPercentAtMaxStanding",
    "MarketSellTaxPercentAtMinStanding", "MarketSellTaxPercentAtMaxStanding",
    "StationRefuelCostPerFuel", "StationRepairCostPerHP", "StationServiceStandingBonusRatio",
    "bStationServiceDebtEnabled", "bMarketStockLimited", "MarketRestockPercent",
    "MarketGeneralStoreStockUnits", "MarketShipStockUnits", "MarketUnlistedStockUnits",
    "MarketGeneralStoreTechTiers", "bMarketPriceHistory",
    "TraderBuyMaxPriceRatio", "TraderMinProfitPercent", "TraderStaleLotStops",
    "CaptainHirePricePerSkillLevel", "CaptainHirePriceExponent",
    "BountyBlueprintRewardChance", "OutpostBountyBlueprintRewardChance",
    "BountyPoolBalanceStrength", "BountyPoolBalanceMaxBoost", "bDynamicBountiesEnabled",
    "LossBountyRatio", "StandingGainPerBountyCredit",
}

local function valid(o) return o ~= nil and o:IsValid() end
local function now()
    local ok, t = pcall(function() return os.time() end)
    if ok and t then return t end
    return math.floor(os.clock())
end
local function filelog(line)
    local fp = io.open(logPath, "a")
    if fp then
        fp:write(line, "\n")
        fp:close()
    end
end
local function unwrap(x, depth)
    depth = depth or 0
    if x == nil or depth > 3 then return x end
    if type(x) == "userdata" then
        local ok, r = pcall(function() return x:get() end)
        if ok and r ~= nil and r ~= x then return unwrap(r, depth + 1) end
    end
    return x
end
local function sval(x)
    x = unwrap(x)
    if x == nil then return "" end
    local tx = type(x)
    if tx == "string" then return x end
    if tx == "number" or tx == "boolean" then return tostring(x) end
    local ok, r = pcall(function() return x:ToString() end)
    if ok and r ~= nil then return tostring(r) end
    return tostring(x)
end
local function nval(x)
    x = unwrap(x)
    if type(x) == "number" then return x end
    if x == nil then return nil end
    return tonumber(tostring(x))
end
local function gf(obj, name)
    obj = unwrap(obj)
    if obj == nil then return nil end
    local ok, v = pcall(function() return obj[name] end)
    if ok then return v end
    return nil
end
local function iter_map(m, fn)
    m = unwrap(m)
    if m == nil then return end
    if type(m) == "table" then
        for k, v in pairs(m) do fn(k, v) end
        return
    end
    local ok, err = pcall(function()
        m:ForEach(function(k, v) fn(k, v) end)
    end)
    if not ok then log("map ForEach failed: " .. tostring(err)) end
end
local function iter_array(a, fn)
    a = unwrap(a)
    if a == nil then return end
    if type(a) == "table" then
        for i, v in ipairs(a) do fn(i - 1, v) end
        return
    end
    local ok, err = pcall(function()
        a:ForEach(function(i, v) fn(i, v) end)
    end)
    if ok then return end
    local ok2, err2 = pcall(function()
        local n = a.GetArrayNum and a:GetArrayNum() or 0
        for i = 1, n do fn(i - 1, a[i]) end
    end)
    if not ok2 then log("array iterate failed: " .. tostring(err) .. " / " .. tostring(err2)) end
end

local state = {
    giAddr = nil, saveAddr = nil, lastSweep = 0, errShown = {}, verifyDone = false,
    seen = {}, lastSummary = {}, lastDetail = {},
}
local SWEEP_INTERVAL = 30
local SUMMARY_INTERVAL = 180
local DETAIL_INTERVAL = 60

local function dump_gi(gi)
    local parts = {}
    for _, k in ipairs(GI_KEYS) do
        local ok, v = pcall(function() return gi[k] end)
        if ok then
            parts[#parts + 1] = k .. "=" .. sval(v)
        else
            parts[#parts + 1] = k .. "=<ERR>"
        end
    end
    filelog(string.format("GIPARAMS|ts=%d|%s", now(), table.concat(parts, "|")))
end

local function table_value(path, row, field)
    local ok, res = pcall(function()
        local dt = StaticFindObject(path)
        if not dt then return "no_dt" end
        local okrow, r = pcall(function() return dt:FindRow(row) end)
        if not okrow or not r then return "no_row" end
        local okf, v = pcall(function() return r[field] end)
        if not okf then return "no_field" end
        return sval(v)
    end)
    if ok then return res end
    return "err:" .. tostring(res)
end

local function verify_mod()
    local f_small = table_value("/Game/_Game/Data/Items/DT_Items.DT_Items", "Item_Fuel_Small", "BaseValue")
    local f_med = table_value("/Game/_Game/Data/Items/DT_Items.DT_Items", "Item_Fuel_Medium", "BaseValue")
    local f_large = table_value("/Game/_Game/Data/Items/DT_Items.DT_Items", "Item_Fuel_Large", "BaseValue")
    local f_large_stack = table_value("/Game/_Game/Data/Items/DT_Items.DT_Items", "Item_Fuel_Large", "MaxStackSize")
    local bait = table_value("/Game/_Game/Data/Squads/Aramat/DT_Squads_Aramat_Exiles.DT_Squads_Aramat_Exiles", "Squad_Tier1_Fighter_Gang", "BountyRewardMin")
    filelog(string.format("VERIFY|ts=%d|fuel_small=%s|fuel_medium=%s|fuel_large=%s|fuel_large_stack=%s|bounty_tier1_min=%s",
        now(), tostring(f_small), tostring(f_med), tostring(f_large), tostring(f_large_stack), tostring(bait)))
end

local function summarize(market)
    local stats = {
        items = 0,
        counts = { ore = 0, ship = 0, fuel = 0, other = 0 },
        minbp = {}, maxbp = {},
        entries = {},
    }
    local function upd(kind, bp)
        if stats.counts[kind] == 0 then
            stats.minbp[kind] = bp
            stats.maxbp[kind] = bp
        else
            if bp < stats.minbp[kind] then stats.minbp[kind] = bp end
            if bp > stats.maxbp[kind] then stats.maxbp[kind] = bp end
        end
        stats.counts[kind] = stats.counts[kind] + 1
    end
    iter_array(gf(market, "ItemStates"), function(_, rawst)
        local st = unwrap(rawst)
        if st == nil then return end
        local id = sval(gf(st, "ItemID"))
        if id == "" then return end
        local bp = nval(gf(st, "PriceBp")) or 0
        local kind = "other"
        if ORE_IDS[id] then kind = "ore"
        elseif SHIP_IDS[id] then kind = "ship"
        elseif FUEL_IDS[id] then kind = "fuel" end
        upd(kind, bp)
        stats.items = stats.items + 1
        stats.entries[#stats.entries + 1] = { id = id, bp = bp, kind = kind, st = st }
    end)
    return stats
end

local function entry_detail(e)
    local st = e.st
    return {
        id = e.id, kind = e.kind, bp = e.bp,
        tech = sval(gf(st, "TechLevel")),
        base = nval(gf(st, "BasePriceCredits")) or 0,
        stock = nval(gf(st, "StockUnits")) or 0,
        stock_target = nval(gf(st, "TargetStockUnits")) or 0,
        player_stock = nval(gf(st, "PlayerStockUnits")) or 0,
        rolled = nval(gf(st, "RolledBp")) or 0,
    }
end

local function bp_range(stats, kind)
    if stats.counts[kind] == 0 then return "-" end
    return string.format("%d..%d", stats.minbp[kind], stats.maxbp[kind])
end

local function log_station(uid, market, stats, t)
    local cash = nval(gf(market, "CashCredits")) or 0
    local target = nval(gf(market, "CashTargetCredits")) or 0
    filelog(string.format(
        "STATION|ts=%d|uid=%s|cash=%d|cash_target=%d|items=%d|ore_n=%d|ore_bp=%s|ship_n=%d|ship_bp=%s|fuel_n=%d|fuel_bp=%s|other_n=%d|other_bp=%s",
        t, tostring(uid), cash, target, stats.items,
        stats.counts.ore, bp_range(stats, "ore"),
        stats.counts.ship, bp_range(stats, "ship"),
        stats.counts.fuel, bp_range(stats, "fuel"),
        stats.counts.other, bp_range(stats, "other")))
end

local function log_station_detail(uid, stats, t)
    local others = {}
    for _, e in ipairs(stats.entries) do
        if e.kind == "ore" or e.kind == "ship" or e.kind == "fuel" then
            local d = entry_detail(e)
            filelog(string.format(
                "ITEM|ts=%d|uid=%s|kind=%s|id=%s|tech=%s|bp=%d|base=%d|stock=%d|target=%d|player=%d|rolled=%d",
                t, tostring(uid), d.kind, d.id, tostring(d.tech), d.bp, d.base, d.stock, d.stock_target, d.player_stock, d.rolled))
        else
            others[#others + 1] = e
        end
    end
    table.sort(others, function(a, b) return a.bp > b.bp end)
    for i = 1, math.min(8, #others) do
        local d = entry_detail(others[i])
        filelog(string.format(
            "ITEM_TOP|ts=%d|uid=%s|kind=other|id=%s|tech=%s|bp=%d|base=%d|stock=%d|target=%d|player=%d|rolled=%d",
            t, tostring(uid), d.id, tostring(d.tech), d.bp, d.base, d.stock, d.stock_target, d.player_stock, d.rolled))
    end
end

local function sweep(gs, gi, save, t)
    local markets = gf(save, "Save_StationMarkets")
    local nStations, nHot = 0, 0
    iter_map(markets, function(rawkey, rawval)
        local ok = pcall(function()
            local uid = unwrap(rawkey)
            local market = unwrap(rawval)
            if market == nil then return end
            nStations = nStations + 1
            local uidKey = tostring(sval(uid))
            local stats = summarize(market)
            local last = state.lastSummary[uidKey]
            local sigChanged = false
            if last then
                for _, k in ipairs({ "ore", "ship", "fuel", "other" }) do
                    local mn, mx = stats.minbp[k], stats.maxbp[k]
                    local p = last[k]
                    if mn ~= nil and (p == nil or math.abs(mn - p[1]) >= 300 or math.abs(mx - p[2]) >= 300) then
                        sigChanged = true
                    end
                end
            end
            if not last or t - last.t >= SUMMARY_INTERVAL or sigChanged then
                log_station(uidKey, market, stats, t)
                state.lastSummary[uidKey] = {
                    t = t, ore = { stats.minbp.ore or 0, stats.maxbp.ore or 0 },
                    ship = { stats.minbp.ship or 0, stats.maxbp.ship or 0 },
                    fuel = { stats.minbp.fuel or 0, stats.maxbp.fuel or 0 },
                    other = { stats.minbp.other or 0, stats.maxbp.other or 0 },
                }
            end
            local hot = false
            if stats.counts.ore > 0 and stats.maxbp.ore >= 10500 then hot = true end
            if stats.counts.ship > 0 and (stats.maxbp.ship >= 10500 or stats.minbp.ship <= 9500) then hot = true end
            if hot then
                nHot = nHot + 1
                local ld = state.lastDetail[uidKey]
                if not ld or t - ld >= DETAIL_INTERVAL then
                    log_station_detail(uidKey, stats, t)
                    state.lastDetail[uidKey] = t
                end
            end
        end)
        if not ok then
            local msg = "station parse failed"
            if not state.errShown[msg] then state.errShown[msg] = true; log(msg) end
        end
    end)
    filelog(string.format("SWEEP|ts=%d|stations=%d|hot=%d", t, nStations, nHot))
end

local function poll()
    local gs = FindFirstOf("MasadaGameState")
    if not valid(gs) then return end
    local world = gs:GetWorld()
    if not valid(world) then return end
    local gi = G:GetGameInstance(world)
    if valid(gi) then
        local ga = gi:GetAddress()
        if ga ~= state.giAddr then
            state.giAddr = ga
            dump_gi(gi)
        end
    end
    local sub = FindFirstOf("MasadaSaveSubsystem")
    if not valid(sub) then return end
    local save = sub.CurrentSaveGame
    if not valid(save) then return end
    local sa = save:GetAddress()
    if sa ~= state.saveAddr then
        state.saveAddr = sa
        state.seen, state.lastSummary, state.lastDetail, state.errShown = {}, {}, {}, {}
        state.verifyDone = false
        filelog(string.format("SAVE|ts=%d|addr=%s", now(), tostring(sa)))
        log("new save object detected; logging started: " .. logPath)
    end
    if not state.verifyDone then
        state.verifyDone = true
        verify_mod()
    end
    local t = now()
    if t - state.lastSweep >= SWEEP_INTERVAL then
        state.lastSweep = t
        local ok, err = pcall(sweep, gs, gi, save, t)
        if not ok and not state.errShown["sweep"] then
            state.errShown["sweep"] = true
            log("sweep error: " .. tostring(err))
            filelog("ERROR|sweep|" .. tostring(err))
        end
    end
end

log("loaded 1.0.0; log=" .. logPath)
LoopInGameThreadWithDelay(1000, function()
    local ok, err = pcall(poll)
    if not ok and not state.errShown["poll"] then
        state.errShown["poll"] = true
        log("poll error: " .. tostring(err))
        filelog("ERROR|poll|" .. tostring(err))
    end
    return false
end)
