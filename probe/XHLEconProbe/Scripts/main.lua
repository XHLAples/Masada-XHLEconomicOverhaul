-- XHLEconProbe 3.0.3 diagnostic build: one-shot reflection/UI inspector (read-only)
-- Masada Playtest 27496805 / UE4SS 4.0.0
-- F9: dump current station widget + market widget + visible market list rows to diag.log
-- Startup: dump key class UFunction lists once. No continuous scanning.
local function log(msg) print("[XHLEconProbe] "..tostring(msg).."\n") end

local source = debug.getinfo(1, "S").source
local dir = source:match("^@(.+[/\\])[^/\\]+$") or "ue4ss/Mods/XHLEconProbe/Scripts/"
local logPath = dir .. "diag.log"

local G = StaticFindObject("/Script/Engine.Default__GameplayStatics")
local K = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")

local state = {
    gs = nil, gi = nil, sub = nil, save = nil,
    giDumped = false, saveLogged = false, classesDumped = {},
    dumpRequested = false, lastAutoMarket = nil,
    buf = {}, lastFlush = 0, errShown = {},
}

local function valid(o) return o ~= nil and o:IsValid() end
local function now()
    local ok, t = pcall(function() return os.time() end)
    if ok and t then return t end
    return math.floor(os.clock())
end
local function queue(line)
    state.buf[#state.buf + 1] = line
end
local function flush(force)
    if #state.buf == 0 then return end
    local t = now()
    if not force and #state.buf < 30 and t - state.lastFlush < 2 then return end
    local fp = io.open(logPath, "a")
    if fp then
        fp:write(table.concat(state.buf, "\n"), "\n")
        fp:close()
    end
    state.buf = {}
    state.lastFlush = t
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
local function oname(o)
    if o == nil then return "nil" end
    local ok, r = pcall(function() return o:GetFullName() end)
    if ok and r ~= nil then return tostring(r) end
    local ok2, r2 = pcall(function() return o:GetFName():ToString() end)
    if ok2 and r2 ~= nil then return tostring(r2) end
    return tostring(o)
end
local function fname(o)
    local ok, r = pcall(function() return o:GetFName():ToString() end)
    if ok and r ~= nil then return tostring(r) end
    local full = oname(o)
    return full:match("([^%.%s:]+)$") or full
end
local function class_name(o)
    local ok, r = pcall(function() return o:GetClass():GetFName():ToString() end)
    if ok and r ~= nil then return tostring(r) end
    return ""
end
local function iter_array(a, fn)
    a = unwrap(a)
    if a == nil then return end
    if type(a) == "table" then
        for i, v in ipairs(a) do fn(i, v) end
        return
    end
    local ok = pcall(function()
        a:ForEach(function(i, v) fn(i, v) end)
    end)
    if ok then return end
    pcall(function()
        local n = a.GetArrayNum and a:GetArrayNum() or 0
        for i = 1, n do fn(i, a[i]) end
    end)
end

local function dump_class(cls, label, include_props)
    if not cls then return end
    queue(string.format("CLASS|label=%s|name=%s", label, oname(cls)))
    local fnCount = 0
    local okf, errf = pcall(function()
        cls:ForEachFunction(function(fn)
            fnCount = fnCount + 1
            local flags = ""
            pcall(function() flags = tostring(fn:GetFunctionFlags()) end)
            queue(string.format("FUNC|class=%s|name=%s|flags=%s|full=%s", label, fname(fn), flags, oname(fn)))
        end)
    end)
    queue(string.format("FUNC_COUNT|class=%s|count=%d|ok=%s%s", label, fnCount, tostring(okf),
        okf and "" or ("|err=" .. tostring(errf))))
    if include_props then
        local pCount = 0
        local okp, errp = pcall(function()
            cls:ForEachProperty(function(prop)
                pCount = pCount + 1
                queue(string.format("PROP_DEF|class=%s|name=%s|full=%s", label, fname(prop), oname(prop)))
            end)
        end)
        queue(string.format("PROP_COUNT|class=%s|count=%d|ok=%s%s", label, pCount, tostring(okp),
            okp and "" or ("|err=" .. tostring(errp))))
    end
end

local function dump_class_chain(cls, label, include_props, maxDepth)
    local seen = {}
    local depth = 0
    local cur = cls
    while cur ~= nil and depth < (maxDepth or 6) do
        local key = nil
        pcall(function() key = cur:GetAddress() end)
        if key == nil then key = oname(cur) end
        if seen[key] then break end
        seen[key] = true
        dump_class(cur, label .. "#" .. depth, include_props and depth == 0)
        local ok, super = pcall(function() return cur:GetSuperStruct() end)
        if not ok or not super then break end
        local okv, isv = pcall(function() return super:IsValid() end)
        if not okv or not isv then break end
        cur = super
        depth = depth + 1
    end
end

local function widget_text(obj)
    if obj == nil then return "" end
    local cn = class_name(obj)
    if not (cn:match("Text") or cn:match("EditableText")) then
        return ""
    end
    local txt = gf(obj, "Text")
    if txt ~= nil then
        local s = sval(txt)
        if s ~= "" and not s:match("^TrivialObject") then return s end
    end
    local ok, r = pcall(function() return obj:GetText() end)
    if ok and r ~= nil then
        local s = sval(r)
        if s ~= "" and not s:match("^TrivialObject") then return s end
    end
    return ""
end

local function dump_value(label, pn, v)
    if v == nil or type(v) == "function" then return end
    local tv = type(v)
    if tv == "number" or tv == "string" or tv == "boolean" then
        queue(string.format("OBJVAL|obj=%s|prop=%s|value=%s", label, pn, tostring(v)))
    elseif tv == "userdata" then
        local cn = class_name(v)
        local s = sval(v)
        if s ~= "" and s ~= "userdata" and not s:match("^TrivialObject") and not s:match("^[A-Za-z0-9_]+%s+[A-Za-z0-9_]+_C") and #s < 200 then
            queue(string.format("OBJVAL|obj=%s|prop=%s|class=%s|value=%s", label, pn, cn, s))
        else
            queue(string.format("OBJVAL|obj=%s|prop=%s|class=%s|name=%s", label, pn, cn, oname(v)))
        end
        local okvld, isv = pcall(function() return v:IsValid() end)
        if okvld and isv then
            local t = widget_text(v)
            if t ~= "" then
                queue(string.format("OBJTEXT|obj=%s|prop=%s|class=%s|text=%s", label, pn, cn, t))
            end
        end
    end
end

local function dump_named(obj, label, names)
    if obj == nil then return end
    for _, pn in ipairs(names) do
        local okv, v = pcall(function() return obj[pn] end)
        if okv then dump_value(label, pn, v) end
    end
end

local MARKET_FIELDS = {
    "BuyButton", "BuyPriceText", "DataToggleButton", "DataToggleLabel", "DetailSwitcher",
    "FilterAllButton", "FilterItemsButton", "FilterModulesButton", "FilterOreButton",
    "FilterShipsButton", "FilterTurretsButton", "HighLowText", "ItemDataPanel", "ItemList",
    "SelectedItemNameText", "SelectedItemPathText", "SelectedItemDescriptionText",
    "SelectedItemBlueprintFilter", "SelectedItemTechBanner", "SellPriceText", "ShipDataPanel",
    "SpreadText", "StockText", "TaxText", "TrendText", "VsBaseText", "PriceChart", "SearchBox",
}
local STATION_FIELDS = {
    "ActiveShipText", "CreditText", "StationCashText", "StationFactionText", "StationNameText",
    "StationStandingText", "MarketPanel", "MarketWindow", "MarketStoragePanel", "MarketLeftSwitcher",
    "MarketModelPreview", "BountyPanel", "BountyWindow", "CaptainRecruitPanel", "DiplomacyPanel",
    "HangarStoragePanel", "HeaderFuelBar", "RefuelAllButton", "RepairAllButton",
}

local function dump_props(obj, label, pattern, maxProps)
    if obj == nil then return end
    local okc, cls = pcall(function() return obj:GetClass() end)
    if not okc or not cls then return end
    local seen = {}
    local count = 0
    local depth = 0
    local cur = cls
    while cur ~= nil and depth < 5 do
        local addr = nil
        pcall(function() addr = cur:GetAddress() end)
        local key = addr or oname(cur)
        if seen[key] then break end
        seen[key] = true
        local okp, errp = pcall(function()
            cur:ForEachProperty(function(prop)
                local pn = fname(prop)
                if not seen["P:" .. pn] then
                    seen["P:" .. pn] = true
                    if (not pattern) or pn:lower():match(pattern) then
                        count = count + 1
                        if count <= (maxProps or 120) then
                            local okv, v = pcall(function() return obj[pn] end)
                            if okv then dump_value(label, pn, v) end
                        end
                    end
                end
            end)
        end)
        if not okp then
            queue(string.format("PROP_ERR|obj=%s|class=%s|err=%s", label, oname(cur), tostring(errp)))
        end
        local okS, super = pcall(function() return cur:GetSuperStruct() end)
        if not okS or not super then break end
        local okv, isv = pcall(function() return super:IsValid() end)
        if not okv or not isv then break end
        cur = super
        depth = depth + 1
    end
end

local function dump_widget_tree(w, label, depth, visited, budget)
    if budget.n <= 0 or depth < 0 or w == nil then return end
    local okv, isv = pcall(function() return w:IsValid() end)
    if not okv or not isv then return end
    local addr = nil
    pcall(function() addr = w:GetAddress() end)
    if addr ~= nil and visited[addr] then return end
    if addr ~= nil then visited[addr] = true end
    budget.n = budget.n - 1
    local cn = class_name(w)
    local txt = widget_text(w)
    if txt ~= "" then
        queue(string.format("UI_TEXT|label=%s|class=%s|text=%s", label, cn, txt))
    end
    local n = nil
    pcall(function() n = w:GetChildrenCount() end)
    if type(n) == "number" and n > 0 then
        for i = 0, math.min(n - 1, 40) do
            local ch = nil
            pcall(function() ch = w:GetChildAt(i) end)
            if ch ~= nil then dump_widget_tree(ch, label .. "." .. tostring(i), depth - 1, visited, budget) end
        end
    end
    for _, pn in ipairs({ "Content", "Child" }) do
        local c = gf(w, pn)
        if c ~= nil then dump_widget_tree(c, label .. "." .. pn, depth - 1, visited, budget) end
    end
    local wt = gf(w, "WidgetTree")
    if wt ~= nil then
        local root = gf(wt, "RootWidget")
        if root ~= nil then dump_widget_tree(root, label .. ".root", depth - 1, visited, budget) end
    end
end

local function dump_children(panel, label, depth, maxChildren)
    if depth < 0 or panel == nil then return end
    local n = nil
    pcall(function() n = panel:GetChildrenCount() end)
    if type(n) ~= "number" or n <= 0 then return end
    n = math.min(n, maxChildren or 40)
    for i = 0, n - 1 do
        local child = nil
        pcall(function() child = panel:GetChildAt(i) end)
        if child ~= nil then
            local cl = label .. "[" .. tostring(i) .. "]"
            local cname = class_name(child)
            queue(string.format("CHILD|label=%s|class=%s|name=%s", cl, cname, oname(child)))
            local txt = widget_text(child)
            if txt ~= "" then queue(string.format("CHILD_TEXT|label=%s|text=%s", cl, txt)) end
            dump_props(child, cl, "text|price|name|item|ship|stock|tech|base|value|row|selected|data|blueprint", 40)
            dump_widget_tree(child, cl .. ".tree", 3, {}, { n = 60 })
            if depth > 0 then
                dump_children(child, cl, depth - 1, 12)
            end
        end
    end
end

local function dump_entries(entries, label, kindName)
    local n = 0
    iter_array(entries, function(i, v)
        n = n + 1
        if n <= 80 then
            local e = unwrap(v)
            local idx = tonumber(i) or n
            queue(string.format("%s|label=%s|idx=%d|class=%s|name=%s", kindName, label, idx, class_name(e), oname(e)))
            local txt = widget_text(e)
            if txt ~= "" then queue(string.format("%s_TEXT|label=%s|idx=%d|text=%s", kindName, label, idx, txt)) end
            dump_props(e, label .. "#" .. tostring(idx), "text|price|name|item|ship|stock|tech|base|value|row|selected|data|blueprint", 40)
            dump_widget_tree(e, label .. "#" .. tostring(idx) .. ".tree", 3, {}, { n = 60 })
            dump_children(e, label .. "#" .. tostring(idx), 1, 10)
        end
    end)
    queue(string.format("%s_COUNT|label=%s|count=%d", kindName, label, n))
    return n
end

local function dump_list_entries(list, label)
    list = unwrap(list)
    if list == nil then return end
    queue(string.format("LIST|label=%s|class=%s|name=%s", label, class_name(list), oname(list)))
    -- Dump list properties that may expose entries/items directly.
    dump_props(list, label, "item|entry|widget|option|data|list|count|num", 30)
    local candidates = {
        { "GetDisplayedEntryWidgets", "ENTRY" },
        { "GetListItems", "LISTITEM" },
        { "GetItems", "LISTITEM" },
    }
    for _, c in ipairs(candidates) do
        local ok, r = pcall(function() return list[c[1]]() end)
        if ok and r ~= nil then
            local n = dump_entries(r, label .. "." .. c[1], c[2])
            if n > 0 then return end
        end
    end
    -- Try properties holding arrays/items.
    for _, pn in ipairs({ "DisplayedEntryWidgets", "ListItems", "Items", "Entries" }) do
        local okv, v = pcall(function() return list[pn] end)
        if okv and v ~= nil then
            local n = dump_entries(v, label .. "." .. pn, "ENTRY")
            if n > 0 then return end
        end
    end
    -- Try indexed item getters.
    local okN, num = pcall(function() return list:GetNumItems() end)
    if okN and type(num) == "number" and num > 0 then
        local items = {}
        for i = 0, math.min(num, 80) - 1 do
            local okI, it = pcall(function() return list:GetItemAt(i) end)
            if okI then items[#items + 1] = it end
        end
        if dump_entries(items, label .. ".GetItemAt", "LISTITEM") > 0 then return end
    end
    -- Fallback: walk child widgets of the panel/list.
    dump_children(list, label .. ".children", 2, 40)
end

local function dump_widget_basic(w, label, doList)
    w = unwrap(w)
    if w == nil then return end
    queue(string.format("WIDGET|label=%s|class=%s|name=%s", label, class_name(w), oname(w)))
    local txt = widget_text(w)
    if txt ~= "" then queue(string.format("WIDGET_TEXT|label=%s|text=%s", label, txt)) end
    dump_props(w, label, "text|price|name|item|ship|market|credit|cash|stock|spread|tax|trend|range|selected|list|panel|window|filter|data|button|toggle", 220)
    if doList then
        local list = gf(w, "ItemList")
        if list ~= nil then dump_list_entries(list, label .. ".ItemList") end
    end
end

local function dump_current_ui(reason)
    local gs = state.gs
    if not valid(gs) then
        queue(string.format("DUMP|ts=%d|reason=%s|error=no_game_state", now(), tostring(reason)))
        flush(true)
        return
    end
    local world = gs:GetWorld()
    queue(string.format("DUMP_START|ts=%d|reason=%s", now(), tostring(reason)))
    if not valid(world) then
        queue("DUMP_ERROR|no_world")
        flush(true)
        return
    end
    local pc = nil
    pcall(function() pc = G:GetPlayerController(world, 0) end)
    local pawn = nil
    pcall(function() if valid(pc) then pawn = pc:K2_GetPawn() end end)
    queue(string.format("PLAYER|pc=%s|pawn=%s|pawn_class=%s", oname(pc), oname(pawn), class_name(pawn)))
    local w = nil
    pcall(function() if valid(pawn) then w = pawn.StationWidgetInstance end end)
    if valid(w) then
        queue(string.format("STATION_WIDGET|class=%s|name=%s", class_name(w), oname(w)))
        if not state.classesDumped["station_widget"] then
            state.classesDumped["station_widget"] = true
            dump_class_chain(w:GetClass(), "StationWidget", true)
        end
        dump_named(w, "StationWidget", STATION_FIELDS)
        local mp = unwrap(gf(w, "MarketPanel"))
        if valid(mp) then
            if not state.classesDumped["market_widget"] then
                state.classesDumped["market_widget"] = true
                dump_class_chain(mp:GetClass(), "StationMarketWidget", true)
            end
            dump_named(mp, "MarketPanel", MARKET_FIELDS)
            dump_widget_basic(mp, "MarketPanel", true)
        else
            queue("NO_MARKET_PANEL")
        end
        local mw = unwrap(gf(w, "MarketWindow"))
        if valid(mw) then
            queue(string.format("MARKET_WINDOW|class=%s|name=%s", class_name(mw), oname(mw)))
        end
    else
        queue("NO_STATION_WIDGET")
    end
    queue(string.format("DUMP_END|ts=%d", now()))
    flush(true)
    log("diagnostic dump written: " .. logPath)
end

-- Bind F9 for manual dump after switching market tabs (e.g. Ships tab).
local keyOK, keyErr = pcall(function()
    RegisterKeyBind(Key.F9, function()
        ExecuteInGameThread(function() state.dumpRequested = true end)
    end)
end)
if not keyOK then log("F9 bind failed: " .. tostring(keyErr)) end

local function poll()
    local gs = state.gs
    if not valid(gs) then
        gs = FindFirstOf("MasadaGameState")
        state.gs = gs
    end
    if not valid(gs) then return end
    local world = gs:GetWorld()
    if not valid(world) then return end
    local gi = state.gi
    if not valid(gi) then
        gi = G:GetGameInstance(world)
        state.gi = gi
    end
    if valid(gi) and not state.giDumped then
        state.giDumped = true
        queue(string.format("STARTUP_DUMP|ts=%d", now()))
        dump_class_chain(gi:GetClass(), "GameInstance", false)
        local sub = state.sub
        if not valid(sub) then sub = FindFirstOf("MasadaSaveSubsystem"); state.sub = sub end
        if valid(sub) then
            dump_class_chain(sub:GetClass(), "SaveSubsystem", true)
            local save = sub.CurrentSaveGame
            if valid(save) then
                state.save = save
                dump_class_chain(save:GetClass(), "SaveGame", true, 4)
            end
        end
        local mh = FindFirstOf("MarketHistorySubsystem")
        if valid(mh) then dump_class_chain(mh:GetClass(), "MarketHistorySubsystem", true, 4) end
        local gsgi = nil
        pcall(function() gsgi = gs:GetClass() end)
        if gsgi then dump_class_chain(gsgi, "GameState", false, 4) end
        flush(true)
        log("class function dump written: " .. logPath)
    end
    local sub = state.sub
    if not valid(sub) then sub = FindFirstOf("MasadaSaveSubsystem"); state.sub = sub end
    if valid(sub) then
        local save = sub.CurrentSaveGame
        if valid(save) then
            local sa = save:GetAddress()
            if not state.saveLogged or state.saveAddr ~= sa then
                state.saveLogged = true
                state.saveAddr = sa
                queue(string.format("SAVE|ts=%d|addr=%s|slot=%s", now(), tostring(sa), sval(gf(sub, "SaveSlotName"))))
                flush(true)
            end
        end
    end
    if state.dumpRequested then
        state.dumpRequested = false
        dump_current_ui("F9")
    else
        -- Auto-dump once per newly opened market panel (lightweight check only).
        local pc = nil
        pcall(function() pc = G:GetPlayerController(world, 0) end)
        local pawn = nil
        pcall(function() if valid(pc) then pawn = pc:K2_GetPawn() end end)
        local w = nil
        pcall(function() if valid(pawn) then w = pawn.StationWidgetInstance end end)
        if valid(w) then
            local mp = unwrap(gf(w, "MarketPanel"))
            local visible = false
            if valid(mp) then pcall(function() visible = mp:IsVisible() end) end
            if visible then
                local addr = mp:GetAddress()
                if state.lastAutoMarket ~= addr then
                    state.lastAutoMarket = addr
                    dump_current_ui("auto_market_open")
                end
            else
                state.lastAutoMarket = nil
            end
        else
            state.lastAutoMarket = nil
        end
    end
    flush(false)
end

log("loaded 3.0.3 diagnostic; F9=dump current market UI; log=" .. logPath)
LoopInGameThreadWithDelay(250, function()
    local ok, err = pcall(poll)
    if not ok and not state.errShown["poll"] then
        state.errShown["poll"] = true
        log("poll error: " .. tostring(err))
    end
    return false
end)
