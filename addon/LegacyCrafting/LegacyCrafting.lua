-- Legacy Crafting Companion: profits, cooldowns, prices and bank pulls for your professions,
-- plus an optional leveling route (companion to the Crafting to 300 Guide).
-- Reads your profession skill and bags, shows the next step, a shopping list
-- and training reminders. It only reads and displays; it never crafts or buys.

local ADDON, ns = ...
local D = ns.DATA

local DB -- saved variables, set on ADDON_LOADED

local GOLD, GREEN, GRAY, RED, WHITE, BLUE = "|cffd7b45a", "|cff7cc47a", "|cff9d9d9d", "|cffff6b6b", "|cffffffff", "|cffc39bff"
local R = "|r"

local RANKS = { A = 1, J = 2, X = 3, R = 4 }
local CITYLIST = {
  alliance = { "Stormwind City", "Ironforge", "Darnassus" },
  horde = { "Orgrimmar", "Undercity", "Thunder Bluff" },
}
local LEGACY = { 150, 225, 300 }
local BAND_NAME = { "1-150", "150-225", "225-300" }

-- Mining is a gathering profession: no recipes or shopping list, its own card (ui.renderMining).
if D.mining then D.profs[#D.profs + 1] = { id = "mining", name = "Mining", skillLine = 186, gather = true, steps = {} } end

local BY_LINE, BY_NAME, BY_ID = {}, {}, {}
for _, p in ipairs(D.profs) do
  BY_LINE[p.skillLine] = p
  BY_NAME[p.name] = p
  BY_ID[p.id] = p
end

local function msg(text)
  print(GOLD .. "Legacy Crafting:" .. R .. " " .. text)
end

local function faction()
  local f = UnitFactionGroup and UnitFactionGroup("player")
  return (f == "Horde") and "horde" or "alliance"
end

local function rankFromMax(max)
  if not max or max <= 75 then return "A" end
  if max <= 150 then return "J" end
  if max <= 225 then return "X" end
  return "R"
end

local function band(v)
  if v < 150 then return 1 elseif v < 225 then return 2 end
  return 3
end

local function nextLegacy(v)
  for _, pt in ipairs(LEGACY) do
    if v < pt then return pt end
  end
end

------------------------------------------------------------------------
-- Reading the game
------------------------------------------------------------------------

-- Returns { [profId] = { skill = n, max = n } } for learned professions (crafting, Cooking, First Aid).
local function readProfessions()
  local found = {}
  if GetProfessions and GetProfessionInfo then
    local p1, p2, _, _, cook, aid = GetProfessions()
    for _, idx in ipairs({ p1 or false, p2 or false, cook or false, aid or false }) do
      if idx then
        local ok, name, _, rank, maxRank, _, _, skillLine = pcall(GetProfessionInfo, idx)
        if ok then
          local p = (skillLine and BY_LINE[skillLine]) or (name and BY_NAME[name])
          if p then found[p.id] = { skill = rank or 0, max = maxRank or 0 } end
        end
      end
    end
  end
  -- Also read the skills list: on some clients GetProfessions() only reports the two primary
  -- professions, and First Aid and Cooking appear only there (under Secondary Skills).
  if GetNumSkillLines and GetSkillLineInfo then
    for i = 1, GetNumSkillLines() do
      local name, isHeader, _, rank, _, _, maxRank = GetSkillLineInfo(i)
      local p = name and not isHeader and BY_NAME[name]
      if p and not found[p.id] then found[p.id] = { skill = rank or 0, max = maxRank or 0 } end
    end
  end
  return found
end

-- Which profession is open in the profession window, if we can tell.
local function openProfession()
  if C_TradeSkillUI and C_TradeSkillUI.GetBaseProfessionInfo then
    local ok, info = pcall(C_TradeSkillUI.GetBaseProfessionInfo)
    if ok and type(info) == "table" then
      local p = BY_LINE[info.professionID or 0] or BY_LINE[info.parentProfessionID or 0]
        or BY_NAME[info.professionName or ""] or BY_NAME[info.parentProfessionName or ""]
      if p then return p end
    end
  end
  if GetTradeSkillLine then
    local ok, name = pcall(GetTradeSkillLine)
    if ok and name and BY_NAME[name] then return BY_NAME[name] end
  end
end

local bagCount = {}

local function scanBags()
  wipe(bagCount)
  local getSlots = (C_Container and C_Container.GetContainerNumSlots) or GetContainerNumSlots
  local getInfo = C_Container and C_Container.GetContainerItemInfo
  if not getSlots then return end
  local last = NUM_TOTAL_EQUIPPED_BAG_SLOTS or NUM_BAG_SLOTS or 4
  for bag = 0, last do
    local ok, n = pcall(getSlots, bag)
    for slot = 1, (ok and n or 0) do
      local link, count, id
      if getInfo then
        local info = getInfo(bag, slot)
        if info then link, count, id = info.hyperlink, info.stackCount, info.itemID end
      elseif GetContainerItemInfo then
        local _, c, _, _, _, _, l, _, _, i = GetContainerItemInfo(bag, slot)
        link, count, id = l, c, i
      end
      local name = link and link:match("%[(.-)%]")
      if name then
        bagCount[name] = (bagCount[name] or 0) + (count or 1)
        if id then DB.ids[name] = id end
      end
    end
  end
end

-- Returns (in bags, in bank); the game remembers bank counts once you've opened it.
-- Only bag items can be crafted with.
local function have(name)
  local bags = bagCount[name] or 0
  local total = bags
  local getCount = (C_Item and C_Item.GetItemCount) or GetItemCount
  if getCount then
    local id = (D.ids and D.ids[name]) or DB.ids[name] or name
    local ok, c = pcall(getCount, id, false, false, true, false)
    if ok and type(c) == "number" and c > bags then bags = c end
    ok, c = pcall(getCount, id, true, false, true, true)
    if ok and type(c) == "number" then total = c end
  end
  if total < bags then total = bags end
  return bags, total - bags
end

------------------------------------------------------------------------
-- The route maths (same as the web guide)
------------------------------------------------------------------------

local function remainingCrafts(st, v)
  if v >= st.e then return 0 end
  if v <= st.s or st.e <= st.s then return st.n end
  return math.ceil(st.n * (st.e - v) / (st.e - st.s))
end

local function scaled(amount, rem, n)
  if n <= 0 then return amount end
  return math.ceil(amount * rem / n)
end

-- Next craft step at skill v, and the step after it.
local function currentStep(p, v)
  local cur, after
  for _, st in ipairs(p.steps) do
    if not st.t and st.e > v then
      if not cur then cur = st elseif not after then after = st; break end
    end
  end
  return cur, after
end

-- The training row you need now (or next), based on your skill cap.
local function trainingFor(p, v, max)
  local myRank = RANKS[rankFromMax(max)]
  for _, st in ipairs(p.steps) do
    if st.t and RANKS[st.rank] > myRank then
      return st, (v >= st.t or (max > 0 and v >= max))
    end
  end
end

-- Which city's trainers to show. DB.city nil = automatic: the capital you're standing in,
-- else the last one of your faction you visited (nil = all cities). Returns city, isAuto.
ns.cityNow = function()
  if DB.city then return DB.city, false end
  local fac = faction()
  local z = (GetRealZoneText and GetRealZoneText()) or (GetZoneText and GetZoneText())
  DB.lastCity = DB.lastCity or {}
  for _, c in ipairs(CITYLIST[fac] or {}) do
    if c == z then DB.lastCity[fac] = c; return c, true end
  end
  return DB.lastCity[fac], true
end
ns.cityLabel = function()
  local c, auto = ns.cityNow()
  local short = c and c:gsub(" City", "") or "Any"
  return (auto and "Auto: " or "City: ") .. short
end

local function trainersFor(pid, rank)
  local fac, out, inCity = faction(), {}, {}
  local city = ns.cityNow()
  for _, t in ipairs(D.trainers[pid] or {}) do
    if t.rank == rank and (t.fac == fac or t.fac == "both") then
      out[#out + 1] = t
      if city and t.zone == city then inCity[#inCity + 1] = t end
    end
  end
  if #inCity > 0 and rank ~= "R" then return inCity end
  return out
end

-- Lowest-rank trainer in a city (any trainer teaches the ranks below their own).
local LEARN_ORDER = { "A", "J", "X" }
-- Where to learn a profession in a city: only Apprentice trainers can teach it from scratch.
-- Prefer one who also teaches Journeyman, so the same trainer covers 1-150.
local function learnTrainer(pid, city)
  local fac = faction()
  local list = D.trainers[pid] or {}
  local journey = {}
  for _, t in ipairs(list) do if t.rank == "J" and t.zone == city then journey[t.name] = true end end
  local first
  for _, t in ipairs(list) do
    if t.rank == "A" and t.zone == city and (t.fac == fac or t.fac == "both") then
      if journey[t.name] then return t end
      first = first or t
    end
  end
  return first
end

local function primaryCount()
  if not GetProfessions then return 0 end
  local p1, p2 = GetProfessions()
  return (p1 and 1 or 0) + (p2 and 1 or 0)
end

-- Where to get a step's recipe, for this character's faction. Where several NPCs sell or teach it,
-- names the nearest: one in the player's zone, else the closest by distance (to the middle of each
-- vendor's zone), else one on the same continent, else the first listed.
-- Returns the text and, for those, the full list as tooltip lines.
local recipeWhere
do
local CONTINENT = {
  ["Stormwind City"] = "EK", ["Elwynn Forest"] = "EK", ["Dun Morogh"] = "EK", ["Ironforge"] = "EK", ["Loch Modan"] = "EK",
  ["Undercity"] = "EK", ["Tirisfal Glades"] = "EK", ["Silverpine Forest"] = "EK", ["Alterac Mountains"] = "EK",
  ["Hillsbrad Foothills"] = "EK", ["Arathi Highlands"] = "EK", ["Stranglethorn Vale"] = "EK", ["The Hinterlands"] = "EK",
  ["Teldrassil"] = "K", ["Darnassus"] = "K", ["Thunder Bluff"] = "K", ["Mulgore"] = "K", ["Orgrimmar"] = "K",
  ["Durotar"] = "K", ["The Barrens"] = "K", ["Feralas"] = "K", ["Tanaris"] = "K", ["Dustwallow Marsh"] = "K",
  ["Desolace"] = "K", ["Ashenvale"] = "K", ["Silithus"] = "K", ["Winterspring"] = "K", ["Moonglade"] = "K",
  ["Mount Hyjal"] = "K",
}
local function playerContinent(zone)
  if CONTINENT[zone] then return CONTINENT[zone] end
  if not (C_Map and C_Map.GetBestMapForUnit and C_Map.GetMapInfo) then return end
  local id = C_Map.GetBestMapForUnit("player")
  for _ = 1, 8 do
    local info = id and C_Map.GetMapInfo(id)
    if not info then return end
    if info.mapType == 2 then
      return (info.name == "Eastern Kingdoms" and "EK") or (info.name == "Kalimdor" and "K") or nil
    end
    id = info.parentMapID
  end
end
function recipeWhere(st)
  local fac = (UnitFactionGroup and UnitFactionGroup("player") == "Horde") and "h" or "a"
  local r = st.recipe
  if type(r) == "table" then r = r[fac] end
  local list = st.rn and st.rn[fac]
  if not (list and #list > 0) then return r end
  local zone = (GetRealZoneText and GetRealZoneText()) or ""
  local pick
  for _, e in ipairs(list) do if e.z == zone then pick = e; break end end
  -- else the closest: the NPC's own spot when we have it, the middle of its zone when we don't
  local g = ns.geo
  if not pick and g and #list > 1 then
    local pmap, px, py = g.playerPos()
    local pc, wx, wy
    if pmap then pc, wx, wy = g.worldPos(pmap, px, py) end
    if pc then
      local best
      for _, e in ipairs(list) do
        local m = g.findMap(e.z)
        local c, ex, ey
        if m then c, ex, ey = g.worldPos(m, (e.x or 50) / 100, (e.y or 50) / 100) end
        if c == pc then
          local d = (ex - wx) ^ 2 + (ey - wy) ^ 2
          if not best or d < best then best, pick = d, e end
        end
      end
    end
  end
  if not pick then
    local cont = playerContinent(zone)
    if cont then for _, e in ipairs(list) do if CONTINENT[e.z] == cont then pick = e; break end end end
  end
  pick = pick or list[1]
  if not (st.rv and #list > 1) then return r, nil, #list, pick end
  local tip = {}
  for _, e in ipairs(list) do
    tip[#tip + 1] = e.n .. " - " .. e.p .. (e.x and string.format(" (%.1f, %.1f)", e.x, e.y) or "")
  end
  return st.rv.pre .. " " .. pick.n .. " (" .. pick.p .. ")" .. st.rv.post, tip, #list, pick
end
end

-- Bars you can smelt from ore you hold (Mining). per: ore per bar. Bronze: 1 Copper + 1 Tin bar make 2.
-- Steel: an Iron Bar plus a Coal (sold by vendors) makes 1. skill: Mining needed to smelt it.
local shoppingList
do
local SMELT = {
  ["Copper Bar"] = { ore = "Copper Ore", per = 1, skill = 1 },
  ["Tin Bar"] = { ore = "Tin Ore", per = 1, skill = 65 },
  ["Silver Bar"] = { ore = "Silver Ore", per = 1, skill = 75 },
  ["Iron Bar"] = { ore = "Iron Ore", per = 1, skill = 125 },
  ["Gold Bar"] = { ore = "Gold Ore", per = 1, skill = 155 },
  ["Mithril Bar"] = { ore = "Mithril Ore", per = 1, skill = 175 },
  ["Truesilver Bar"] = { ore = "Truesilver Ore", per = 1, skill = 230 },
  ["Dark Iron Bar"] = { ore = "Dark Iron Ore", per = 8, skill = 230 },
  ["Thorium Bar"] = { ore = "Thorium Ore", per = 1, skill = 250 },
  ["Bronze Bar"] = { pair = { "Copper Ore", "Tin Ore" }, yield = 2, skill = 65 },
  ["Steel Bar"] = { ore = "Iron Ore", per = 1, skill = 165, coal = true, late = true },
}

-- Mining skill, or nil if this character doesn't have Mining.
local function miningSkill()
  if GetNumSkillLines and GetSkillLineInfo then
    for i = 1, GetNumSkillLines() do
      local name, isHeader, _, rank = GetSkillLineInfo(i)
      if name == "Mining" and not isHeader then return rank or 0 end
    end
  end
  if GetProfessions and GetProfessionInfo then
    for _, idx in pairs({ GetProfessions() }) do
      local ok, name, _, rank = pcall(GetProfessionInfo, idx)
      if ok and name == "Mining" then return rank or 0 end
    end
  end
end

-- Materials still needed for the rest of the current range.
function shoppingList(p, v)
  local b = band(v)
  local need, order, made = {}, {}, {}
  for _, st in ipairs(p.steps) do
    if not st.t and band(st.s) == b then
      local rem = remainingCrafts(st, v)
      if rem > 0 then
        for k, q in pairs(st.m) do
          if not need[k] then order[#order + 1] = k end
          need[k] = (need[k] or 0) + scaled(q, rem, st.n)
        end
        for k, q in pairs(st.prod or {}) do made[k] = (made[k] or 0) + scaled(q, rem, st.n) end
      end
      -- a rank quest's ingredients (Cooking's Clamlette Surprise): all of them until the step starts
      if st.q and v <= st.s then
        for k, q in pairs(st.q) do
          if not need[k] then order[#order + 1] = k end
          need[k] = (need[k] or 0) + q
        end
      end
    end
  end
  -- Intermediates you've already made (Bolt of Runecloth, blasting powder, casings...) stand in
  -- for the raw goods the route set aside to make them. The route expects you to still hold what
  -- earlier steps made ("keep" items); anything beyond that is raw material already converted.
  -- Example: Runecloth Belt needs 72 bolts; the plan keeps 23 from the Bolt step and lists 245
  -- Runecloth for the other 49. Bolts made ahead now count instead of asking for more Runecloth.
  do
    local usedBy, firstUse = {}, {}
    for idx, st in ipairs(p.steps) do
      if not st.t and st.i then
        for x in pairs(st.i) do
          usedBy[x] = usedBy[x] or {}
          usedBy[x][#usedBy[x] + 1] = st
          firstUse[x] = firstUse[x] or idx
        end
      end
    end
    for x, users in pairs(usedBy) do
      local per, cover = nil, 0
      for idx, st in ipairs(p.steps) do
        if not st.t and st.r == x and st.n > 0 and not (st.prod and next(st.prod)) then
          if not per then per = {}; for raw, q in pairs(st.m or {}) do per[raw] = q / st.n end end
          if idx < firstUse[x] then cover = cover + st.n end
        end
      end
      if per and next(per) then
        local cap, expect = {}, 0
        for _, st in ipairs(users) do
          local useAll = st.i[x] * st.n
          local covered = math.min(cover, useAll)
          cover = cover - covered
          if band(st.s) == b then
            local rem = remainingCrafts(st, v)
            if rem > 0 then
              expect = expect + math.max(0, covered - st.i[x] * (st.n - rem))
              for raw, q in pairs(per) do
                local inStep = math.min(st.m[raw] or 0, (useAll - covered) * q)
                cap[raw] = (cap[raw] or 0) + scaled(inStep, rem, st.n)
              end
            end
          end
        end
        if next(cap) then
          local bagsX, bankX = have(x)
          local extra = (bagsX + bankX) - expect
          if extra > 0 then
            for raw, c in pairs(cap) do
              if need[raw] then need[raw] = need[raw] - math.min(c, math.floor(extra * per[raw])) end
            end
          end
        end
      end
    end
  end
  table.sort(order)
  local list = {}
  for _, k in ipairs(order) do
    local total = math.max(0, need[k] - (made[k] or 0))
    if total > 0 then
      local bags, bank = have(k)
      local short = math.max(0, total - bags)
      local take = math.min(bank, short)
      list[#list + 1] = { name = k, need = total, have = bags, bank = bank, take = take,
                          buy = math.max(0, short - take), vendor = D.vendor[k] }
    end
  end
  -- Ore in your bags and bank covers bars still to buy: smelt it rather than buy bars. Bars made
  -- straight from one ore go first, then Bronze and Steel from what's left. Without enough Mining
  -- the ore is listed but the bars stay on the list to buy.
  local mine = miningSkill()
  local pool = {}
  local function ore(nm) if pool[nm] == nil then local a, c = have(nm); pool[nm] = a + c end return pool[nm] end
  for pass = 1, 2 do
    for _, it in ipairs(list) do
      local s = SMELT[it.name]
      if s and it.buy > 0 and ((pass == 2) == (s.pair ~= nil or s.late == true)) then
        local can = s.pair and math.min(ore(s.pair[1]), ore(s.pair[2])) * s.yield or math.floor(ore(s.ore) / s.per)
        local k = math.min(it.buy, can)
        if k > 0 then
          local ok = (mine or -1) >= s.skill
          it.smelt, it.smeltOK, it.smeltSkill = k, ok, s.skill
          if s.pair then
            local n2 = math.ceil(k / s.yield)
            it.smeltFrom = string.format("%d %s + %d %s", n2, (s.pair[1]:gsub(" Ore$", "")), n2, s.pair[2])
            if ok then pool[s.pair[1]] = pool[s.pair[1]] - n2; pool[s.pair[2]] = pool[s.pair[2]] - n2 end
          else
            it.smeltFrom = string.format("%d %s", k * s.per, s.ore) .. (s.coal and string.format(" + %d Coal", k) or "")
            if ok then pool[s.ore] = pool[s.ore] - k * s.per end
          end
          if ok then it.buy = it.buy - k end
        end
      end
    end
  end
  return list, b
end
end

------------------------------------------------------------------------
-- Waypoints
------------------------------------------------------------------------

local mapCache
local function findMap(zone)
  if not (C_Map and C_Map.GetMapChildrenInfo) then return end
  if not mapCache then
    mapCache = {}
    local roots = { 946, 947, 1414, 1415 }
    if C_Map.GetFallbackWorldMapID then table.insert(roots, 1, C_Map.GetFallbackWorldMapID()) end
    for _, root in ipairs(roots) do
      local ok, kids = pcall(C_Map.GetMapChildrenInfo, root, nil, true)
      if ok and kids then
        for _, m in ipairs(kids) do
          if m.name and not mapCache[m.name] then mapCache[m.name] = m.mapID end
        end
      end
    end
  end
  return mapCache[zone]
end

-- The trainer we're guiding the player to (for the arrow and the X marker).
local active = nil
local CROSS = 7 -- raid target icon 7 is the red X
local MEDIA_PATH = "Interface\\AddOns\\LegacyCrafting\\Media\\"

-- The game blocks addons from placing raid markers by themselves, so marking happens
-- through the "Target & mark" button (a click runs /targetexact + /tm). This only notices it.
local function markIfTarget(unit)
  if not active or unit ~= "target" or not UnitExists("target") then return end
  local ok, same = pcall(function() return UnitName("target") == active.name end)
  if ok and same and not active.marked then
    active.marked = true
    msg("Targeted " .. active.name .. ".")
  end
end

------------------------------------------------------------------------
-- Guide arrow (our own, no other addons needed)
------------------------------------------------------------------------

-- Map position -> world position (continent, x, y in yards)
local function worldPos(mapID, x, y)
  if not (C_Map.GetWorldPosFromMapPos and CreateVector2D) then return end
  local ok, cont, v = pcall(C_Map.GetWorldPosFromMapPos, mapID, CreateVector2D(x, y))
  if ok and cont and v then
    local wx, wy = v:GetXY()
    return cont, wx, wy
  end
end

local function playerPos()
  local map = C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")
  if not map then return end
  local ok, pos = pcall(C_Map.GetPlayerMapPosition, map, "player")
  if not ok or not pos then return end
  local okXY, x, y = pcall(pos.GetXY, pos)
  if not okXY or type(x) ~= "number" or (x == 0 and y == 0) then return end
  return map, x, y
end
ns.geo = { findMap = findMap, worldPos = worldPos, playerPos = playerPos }  -- for recipeWhere, defined earlier

-- Returns distance in yards and the angle to turn (radians, + = left), or nil.
local function heading()
  if not active or not active.map then return end
  local pmap, px, py = playerPos()
  if not pmap then return end
  local c1, ax, ay = worldPos(pmap, px, py)
  local c2, bx, by = worldPos(active.map, active.x, active.y)
  if not c1 or c1 ~= c2 then return end
  -- Work out which way is east and south on the player's map, in world units.
  local _, ox, oy = worldPos(pmap, 0, 0)
  local _, ex, ey = worldPos(pmap, 1, 0)
  local _, sx, sy = worldPos(pmap, 0, 1)
  if not (ox and ex and sx) then return end
  local Ex, Ey = ex - ox, ey - oy
  local Sx, Sy = sx - ox, sy - oy
  local El, Sl = math.sqrt(Ex * Ex + Ey * Ey), math.sqrt(Sx * Sx + Sy * Sy)
  if El == 0 or Sl == 0 then return end
  local dx, dy = bx - ax, by - ay
  local east = (dx * Ex + dy * Ey) / El
  local south = (dx * Sx + dy * Sy) / Sl
  local dist = math.sqrt(dx * dx + dy * dy)
  local okF, facing = pcall(GetPlayerFacing)
  if not okF or type(facing) ~= "number" then return dist end
  local atan2 = math.atan2 or math.atan
  local bearing = atan2(-east, -south) -- counter-clockwise from north, like GetPlayerFacing
  return dist, bearing - facing
end

local ARRIVE = 8 -- yards
local arrow = CreateFrame("Frame", "LegacyCraftingArrow", UIParent)
arrow:SetSize(64, 84)
arrow:SetPoint("TOP", UIParent, "TOP", 0, -140)
arrow:SetMovable(true)
arrow:EnableMouse(true)
arrow:RegisterForDrag("LeftButton")
arrow:SetClampedToScreen(true)
arrow:Hide()
local arrowShadow = arrow:CreateTexture(nil, "ARTWORK")
arrowShadow:SetTexture(MEDIA_PATH .. "arrow")
arrowShadow:SetSize(52, 52)
arrowShadow:SetPoint("TOP", 1, -3)
arrowShadow:SetVertexColor(0, 0, 0, 0.6)
local arrowTex = arrow:CreateTexture(nil, "OVERLAY")
arrowTex:SetTexture(MEDIA_PATH .. "arrow")
arrowTex:SetSize(52, 52)
arrowTex:SetPoint("TOP", 0, -2)
local arrowName = arrow:CreateFontString(nil, "OVERLAY", "GameFontNormal")
arrowName:SetPoint("TOP", arrow, "BOTTOM", 0, 18)
arrowName:SetFont("Fonts\\FRIZQT__.TTF", 13, "OUTLINE")
arrowName:SetTextColor(1, 0.82, 0.3)
local arrowDist = arrow:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
arrowDist:SetPoint("TOP", arrowName, "BOTTOM", 0, -2)
arrowDist:SetFont("Fonts\\FRIZQT__.TTF", 12, "OUTLINE")

-- "Target & mark" button: a secure macro button, so the click itself runs /targetexact and /tm 7.
-- Parented to UIParent (not the arrow) so hiding the arrow never touches a protected frame in combat.
local markBtn = CreateFrame("Button", "LegacyCraftingMarkButton", UIParent, "SecureActionButtonTemplate")
markBtn:SetSize(150, 24)
markBtn:SetPoint("TOP", arrow, "BOTTOM", 0, -18)
markBtn:SetFrameStrata("HIGH")
markBtn:RegisterForClicks("AnyUp", "AnyDown")
markBtn:SetAttribute("type", "macro")
local markBG = markBtn:CreateTexture(nil, "BACKGROUND")
markBG:SetAllPoints()
markBG:SetColorTexture(0.30, 0.18, 0.52, 0.95)
local markHL = markBtn:CreateTexture(nil, "HIGHLIGHT")
markHL:SetAllPoints()
markHL:SetColorTexture(1, 1, 1, 0.12)
local markIcon = markBtn:CreateTexture(nil, "ARTWORK")
markIcon:SetSize(16, 16)
markIcon:SetPoint("LEFT", 8, 0)
markIcon:SetTexture("Interface\\TargetingFrame\\UI-RaidTargetingIcon_7")
local markText = markBtn:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
markText:SetPoint("LEFT", markIcon, "RIGHT", 6, 0)
markText:SetText("Target & mark")
markBtn:Hide()

local markWanted, markShown = false, false
local function applyMark()
  if InCombatLockdown and InCombatLockdown() then return end
  if markWanted ~= markShown then
    if markWanted then markBtn:Show() else markBtn:Hide() end
    markShown = markWanted
  end
end
local function showMark(on)
  markWanted = on and true or false
  applyMark()
end
local function setMarkTarget(name)
  if InCombatLockdown and InCombatLockdown() then return end
  markBtn:SetAttribute("macrotext", "/targetexact " .. name .. "\n/tm 7")
end
local regen = CreateFrame("Frame")
regen:RegisterEvent("PLAYER_REGEN_ENABLED")
regen:SetScript("OnEvent", applyMark)

arrow:SetScript("OnDragStart", function(self) self:StartMoving() end)
arrow:SetScript("OnDragStop", function(self)
  self:StopMovingOrSizing()
  local point, _, rel, x, y = self:GetPoint()
  DB.arrowPos = { point, rel, x, y }
end)
arrow:SetScript("OnMouseUp", function(self, button)
  if button == "RightButton" then active = nil; self:Hide(); showMark(false); msg("Guide arrow cleared.") end
end)
arrow:SetScript("OnEnter", function(self)
  GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
  GameTooltip:SetText("Legacy Crafting guide")
  GameTooltip:AddLine("Drag to move. Right-click to clear.", 1, 1, 1)
  GameTooltip:Show()
end)
arrow:SetScript("OnLeave", function() GameTooltip:Hide() end)

local tick, arrivedAt = 0, nil
arrow:SetScript("OnUpdate", function(self, elapsed)
  tick = tick + elapsed
  if tick < 0.05 then return end
  tick = 0
  if not active then self:Hide(); showMark(false); return end
  if arrivedAt then
    if GetTime() - arrivedAt > 30 or active.marked then active = nil; arrivedAt = nil; self:Hide(); showMark(false) end
    return
  end
  local dist, turn = heading()
  if not dist then
    arrowTex:SetAlpha(0.25); arrowShadow:SetAlpha(0.15)
    arrowDist:SetText("|cffbbbbbbNo position here|r")
    return
  end
  arrowTex:SetAlpha(1); arrowShadow:SetAlpha(1)
  showMark(dist <= 40)
  if dist <= ARRIVE then
    arrivedAt = GetTime()
    arrowTex:SetRotation(0); arrowShadow:SetRotation(0)
    arrowTex:SetVertexColor(0.45, 0.85, 0.45)
    arrowDist:SetText("You're here")
    showMark(true)
    if PlaySound and SOUNDKIT and SOUNDKIT.MAP_PING then pcall(PlaySound, SOUNDKIT.MAP_PING) end
    return
  end
  arrowDist:SetText(string.format("%d yards", math.floor(dist + 0.5)))
  if turn then
    arrowTex:SetRotation(turn); arrowShadow:SetRotation(turn)
    -- green when you're facing it, wax red when it's behind you
    local off = math.abs(((turn + math.pi) % (2 * math.pi)) - math.pi) / math.pi
    arrowTex:SetVertexColor(0.45 + 0.5 * off, 0.85 - 0.7 * off, 0.45 - 0.35 * off)
  end
end)

local function placeArrow()
  arrow:ClearAllPoints()
  if DB.arrowPos then
    local point, rel, x, y = unpack(DB.arrowPos)
    arrow:SetPoint(point, UIParent, rel, x, y)
  else
    arrow:SetPoint("TOP", UIParent, "TOP", 0, -140)
  end
end

local function waypoint(t)
  if not t.x then
    msg(t.name .. " has no map coordinates (" .. t.area .. ", " .. t.zone .. ").")
    return
  end
  local mapID = findMap(t.zone)
  if not mapID then
    msg("Couldn't find " .. t.zone .. " on the map. " .. t.name .. " is at " .. t.x .. ", " .. t.y .. ".")
    return
  end
  active = { name = t.name, map = mapID, x = t.x / 100, y = t.y / 100 }
  arrivedAt = nil
  -- The game's own map pin too, so it shows on the world map
  if C_Map.SetUserWaypoint and UiMapPoint and UiMapPoint.CreateFromCoordinates then
    pcall(C_Map.SetUserWaypoint, UiMapPoint.CreateFromCoordinates(mapID, active.x, active.y))
  end
  placeArrow()
  arrowName:SetText(t.name)
  setMarkTarget(t.name)
  showMark(false)
  arrow:Show()
  msg("Heading to " .. t.name .. " (" .. t.zone .. " " .. t.x .. ", " .. t.y .. "). Follow the arrow; when you're close, click Target & mark to put an X on them.")
end
ns.markIfTarget = markIfTarget

------------------------------------------------------------------------
-- Prices and Auctionator
------------------------------------------------------------------------

local CALLER = "Legacy Crafting"

local function hasAuctionator()
  return Auctionator and Auctionator.API and Auctionator.API.v1 and true or false
end

local function itemID(name)
  if D.ids and D.ids[name] then return D.ids[name] end
  if D.pids and D.pids[name] then return D.pids[name] end
  if DB.ids[name] then return DB.ids[name] end
  local info = (C_Item and C_Item.GetItemInfoInstant) or GetItemInfoInstant
  if info then
    local ok, id = pcall(info, name)
    if ok and type(id) == "number" then DB.ids[name] = id; return id end
  end
end

-- Our own auction house scan results, per realm and faction.
local function scanStore()
  local key = (GetRealmName and GetRealmName() or "?") .. "-" .. (UnitFactionGroup and UnitFactionGroup("player") or "?")
  DB.scan = DB.scan or {}
  DB.scan[key] = DB.scan[key] or {}
  return DB.scan[key]
end

local function scanPrice(name)
  local e = scanStore()[name]
  return e and e.p, e and e.t
end

-- How many were listed when we last scanned it (nil if unknown).
local function scanListed(name)
  local e = scanStore()[name]
  return e and e.n
end

-- Copper per item, or nil if unknown. Vendor items have fixed prices.
local function price(name)
  local v = D.vendor[name]
  if type(v) == "number" then return v end
  if hasAuctionator() then
    local id = itemID(name)
    if id then
      local ok, c = pcall(Auctionator.API.v1.GetAuctionPriceByItemID, CALLER, id)
      if ok and type(c) == "number" and c > 0 then return c end
    end
  end
  return (scanPrice(name))
end

-- What a vendor pays for one of an item (fixed in the game data), or nil if not loaded yet.
local function vendorSell(name)
  local id = itemID(name)
  if not id then return nil end
  local getInfo = (C_Item and C_Item.GetItemInfo) or GetItemInfo
  local ok, _, _, _, _, _, _, _, _, _, _, sp = pcall(getInfo, id)
  if ok and type(sp) == "number" then return sp > 0 and sp or nil end
  if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
end

-- What one crafted item brings in each way: the auction price after the 5% cut, and the
-- vendor price. Either can be nil if not known yet. The player decides which to use.
local function sellPrices(name)
  local ah = price(name)
  return ah and math.floor(ah * 0.95) or nil, vendorSell(name)
end

-- The better of the two, for totals.
local function sellUnit(name)
  local a, v = sellPrices(name)
  if a and v then return math.max(a, v) end
  return a or v
end

-- Icon and rarity color for an item name (icon works for any id; quality needs the item cached).
ns.itemLook = function(nm)
  if not nm then return nil end
  local id = (D.ids and D.ids[nm]) or (D.pids and D.pids[nm]) or (DB and DB.ids and DB.ids[nm])
  local tex, q = nil, D.qual and D.qual[nm]
  if id and C_Item and C_Item.GetItemIconByID then tex = C_Item.GetItemIconByID(id) end
  if not q and id and C_Item and C_Item.GetItemQualityByID then q = C_Item.GetItemQualityByID(id) end
  if not q and GetItemInfo then local ok, _, _, qq = pcall(GetItemInfo, id or nm); if ok then q = qq end end
  if id and not q and C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
  local hex = q and q >= 2 and ITEM_QUALITY_COLORS and ITEM_QUALITY_COLORS[q] and ITEM_QUALITY_COLORS[q].hex or nil
  return tex, hex
end

local function money(c)
  if not c then return "" end
  local g, s, cp = math.floor(c / 10000), math.floor(c / 100) % 100, c % 100
  if g > 0 then return string.format("|cffd7b45a%dg|r |cffb8c0c6%ds|r", g, s) end
  if s > 0 then return string.format("|cffb8c0c6%ds|r |cffc98757%dc|r", s, cp) end
  return string.format("|cffc98757%dc|r", cp)
end

local function sendToAuctionator(listName, items)
  if not hasAuctionator() then return false end
  local api, terms = Auctionator.API.v1, {}
  for _, it in ipairs(items) do
    if it.buy > 0 and not it.vendor then
      local ok, s = pcall(api.ConvertToSearchString, CALLER, { searchString = it.name, isExact = true, quantity = it.buy })
      terms[#terms + 1] = (ok and s) or ('"' .. it.name .. '"')
    end
  end
  if #terms == 0 then msg("Nothing to buy at the auction house for this range."); return true end
  local ok, err = pcall(api.CreateShoppingList, CALLER, listName, terms)
  if not ok then msg("Auctionator didn't accept the list: " .. tostring(err)); return true end
  local ahOpen = AuctionHouseFrame and AuctionHouseFrame:IsShown()
  msg("Sent " .. #terms .. " items to Auctionator as \"" .. listName .. "\"." ..
    (ahOpen and "" or " Open the auction house and pick it in Auctionator's Shopping tab."))
  return true
end

------------------------------------------------------------------------
-- Craft / enchant the current step (one action per click or key press)
------------------------------------------------------------------------

local ENCHANT_SLOT = { -- "Enchant <Slot> - ..." -> equipment slot
  ["Bracer"] = { 9, "bracers" }, ["Chest"] = { 5, "chest" }, ["Cloak"] = { 15, "cloak" },
  ["Boots"] = { 8, "boots" }, ["Gloves"] = { 10, "gloves" }, ["Shield"] = { 17, "shield" },
  ["2H Weapon"] = { 16, "two-handed weapon" }, ["Weapon"] = { 16, "weapon" },
}
local function enchantSlot(recipe)
  local what = recipe:match("^Enchant (.-) %- ")
  return what and ENCHANT_SLOT[what]
end

local function tradeWindowOpen()
  if ProfessionsFrame and ProfessionsFrame:IsShown() then return true end
  if TradeSkillFrame and TradeSkillFrame:IsShown() then return true end
  return false
end

local recipeCache = {}
local function recipeIDFor(name)
  if recipeCache[name] then return recipeCache[name], true end  -- only learned recipes are cached
  if not (C_TradeSkillUI and C_TradeSkillUI.GetAllRecipeIDs and C_TradeSkillUI.GetRecipeInfo) then return end
  local ok, ids = pcall(C_TradeSkillUI.GetAllRecipeIDs)
  if not ok or type(ids) ~= "table" then return end
  local found, learned
  for _, id in ipairs(ids) do
    local okI, info = pcall(C_TradeSkillUI.GetRecipeInfo, id)
    if okI and info and info.name == name then
      found = id; learned = info.learned
      if learned then break end
    end
  end
  if found and learned then recipeCache[name] = found end
  return found, learned
end

-- What a recipe needs nearby (Cooking Fire, Anvil, Forge...): a list of { name, met }. met is
-- true/false when the profession window is open and the game can tell, nil otherwise. Names the
-- game reports are remembered per recipe, so the line still shows with the window closed.
local toolsFor
do
  local function fromGame(name)
    local id, learned = recipeIDFor(name)
    if id and learned and C_TradeSkillUI and C_TradeSkillUI.GetRecipeRequirements then
      local ok, reqs = pcall(C_TradeSkillUI.GetRecipeRequirements, id)
      if ok and type(reqs) == "table" then
        local out = {}
        for _, r in ipairs(reqs) do if r.name then out[#out + 1] = { name = r.name, met = r.met and true or false } end end
        return out
      end
    end
    if GetNumTradeSkills and GetTradeSkillInfo and GetTradeSkillTools then
      local okN, n = pcall(GetNumTradeSkills)
      for i = 1, (okN and n or 0) do
        local okI, nm = pcall(GetTradeSkillInfo, i)
        if okI and nm == name then
          local t = { pcall(GetTradeSkillTools, i) }
          if not t[1] then return end
          local out = {}
          for k = 2, #t, 2 do if t[k] then out[#out + 1] = { name = t[k], met = t[k + 1] and true or false } end end
          return out
        end
      end
    end
  end
  function toolsFor(p, cur)
    if tradeWindowOpen() then
      local got = fromGame(cur.r)
      if got then
        if DB then
          DB.tools = DB.tools or {}
          local names = {}
          for _, t in ipairs(got) do names[#names + 1] = t.name end
          DB.tools[cur.r] = names
        end
        return got
      end
    end
    local names = DB and DB.tools and DB.tools[cur.r]
    if not names then
      if p.id == "cooking" then names = { "Cooking Fire" }
      elseif cur.anvil then names = { "Anvil" } end
    end
    if not names then return {} end
    local out = {}
    for _, nm in ipairs(names) do out[#out + 1] = { name = nm } end
    return out
  end
end

local function confirmReplaceEnchant()
  local dlg = StaticPopup_FindVisible and StaticPopup_FindVisible("REPLACE_ENCHANT")
  if not dlg then return false end
  if ReplaceEnchant and pcall(ReplaceEnchant) then
    if StaticPopup_Hide then StaticPopup_Hide("REPLACE_ENCHANT") end
    return true
  end
  local b = dlg.button1 or (dlg.GetButton1 and dlg:GetButton1()) or _G[(dlg:GetName() or "") .. "Button1"]
  if b then b:Click(); return true end
  return false
end

-- Works out the step for the profession window that's open, and does one action.
function LegacyCrafting_CraftNext()
  if confirmReplaceEnchant() then return end
  if InCombatLockdown and InCombatLockdown() then msg("Can't craft during combat."); return end
  local p = openProfession()
  if p and p.gather then return end
  if not p or not tradeWindowOpen() then msg("Open your profession window first (the step's recipe must be learned)."); return end
  local st = readProfessions()[p.id]
  if not st then return end
  local cur = currentStep(p, st.skill)
  local lb = ns.PR and ns.PR.levelBlock and ns.PR.levelBlock(p, st.skill, st.max)
  if lb then
    if not lb.fallback then msg(string.format("You need character level %d for the next training (you're %d). Your skill is capped until then.", lb.req, lb.lvl)); return end
    cur = lb.fallback
  end
  if not cur then msg("You've finished the route to 300!"); return end
  local id, learned = recipeIDFor(cur.r)
  if not id then msg("Couldn't find " .. cur.r .. " in your " .. p.name .. " window."); return end
  if not learned then local w = cur.recipe and recipeWhere(cur); msg("You haven't learned " .. cur.r .. " yet." .. (w and (" " .. w) or "")); return end
  local mp = ns.PR and ns.PR.matsPlan and ns.PR.matsPlan(p, cur, st.skill)
  if mp then
    local mid, mlearned = recipeIDFor(mp.r)
    if not (mid and mlearned) then msg("You need " .. mp.n .. " more " .. mp.name .. " but can't find " .. mp.r .. " in your " .. p.name .. " window."); return end
    if ns.PR.bagsFull(mp.src) then msg("Your bags are full. Free a bag slot so there's room for what you craft."); return end
    local ok, err = pcall(C_TradeSkillUI.CraftRecipe, mid, mp.n)
    if not ok then msg("The game refused the craft: " .. tostring(err)) end
    return
  end
  if ns.PR and ns.PR.bagsFull(cur) then
    msg("Your bags are full. Free a bag slot so there's room for what you craft.")
    if UIErrorsFrame then UIErrorsFrame:AddMessage("Legacy Crafting: your bags are full", 1, 0.42, 0.42) end
    return
  end
  local slot = enchantSlot(cur.r)
  if slot then
    if not (GetInventoryItemID and GetInventoryItemID("player", slot[1])) then
      msg("Equip " .. slot[2] .. " first (a cheap one is fine) so there's something to enchant.")
      return
    end
    if not (C_TradeSkillUI.CraftEnchant and ItemLocation and ItemLocation.CreateFromEquipmentSlot) then
      msg("This game client doesn't allow enchanting from an addon. Use the macros on the website instead.")
      return
    end
    local ok, err = pcall(C_TradeSkillUI.CraftEnchant, id, 1, nil, ItemLocation:CreateFromEquipmentSlot(slot[1]))
    if not ok then msg("The game refused the enchant: " .. tostring(err)) end
  else
    local rem = remainingCrafts(cur, st.skill)
    local ok, err = pcall(C_TradeSkillUI.CraftRecipe, id, math.max(1, rem))
    if not ok then msg("The game refused the craft: " .. tostring(err)) end
  end
end
BINDING_HEADER_LEGACYCRAFTING = "Legacy Crafting"
BINDING_NAME_LEGACYCRAFTING_CRAFTNEXT = "Craft or enchant the next step"

------------------------------------------------------------------------
-- Bank: move needed materials into your bags (bank window must be open)
------------------------------------------------------------------------

local bankOpen = false
local function isBankOpen()
  return bankOpen or (BankFrame and BankFrame:IsShown()) or (BankPanel and BankPanel:IsShown()) or false
end

local function bankBags()
  local ids, seen = {}, {}
  local function add(b) if type(b) == "number" and not seen[b] then seen[b] = true; ids[#ids + 1] = b end end
  if Enum and Enum.BagIndex then
    for k, v in pairs(Enum.BagIndex) do
      if type(k) == "string" and k:find("Bank") then add(v) end
    end
  end
  add(BANK_CONTAINER or -1)
  local first = (NUM_TOTAL_EQUIPPED_BAG_SLOTS or NUM_BAG_SLOTS or 4) + 1
  for b = first, first + (NUM_BANKBAGSLOTS or 7) - 1 do add(b) end
  if REAGENTBANK_CONTAINER then add(REAGENTBANK_CONTAINER) end
  return ids
end

local function freeBagSlots()
  local free = 0
  local fn = C_Container and C_Container.GetContainerNumFreeSlots
  if not fn then return 99 end
  for bag = 0, (NUM_TOTAL_EQUIPPED_BAG_SLOTS or NUM_BAG_SLOTS or 4) do
    local ok, n = pcall(fn, bag)
    if ok and type(n) == "number" then free = free + n end
  end
  return free
end

local moving = false
-- wants = { [itemName] = amount }. Moves whole stacks until each amount is covered.
local function grabFromBank(wants, onDone)
  if moving then return end
  if not isBankOpen() then msg("Open your bank first."); return end
  if InCombatLockdown and InCombatLockdown() then msg("Can't move items during combat."); return end
  local getSlots = C_Container and C_Container.GetContainerNumSlots
  local getInfo = C_Container and C_Container.GetContainerItemInfo
  local use = C_Container and C_Container.UseContainerItem
  if not (getSlots and getInfo and use) then msg("This game client doesn't allow moving bank items."); return end
  local left, queue = {}, {}
  for k, v in pairs(wants) do left[k] = v end
  for _, bag in ipairs(bankBags()) do
    local ok, n = pcall(getSlots, bag)
    for slot = 1, (ok and n or 0) do
      local okI, info = pcall(getInfo, bag, slot)
      local name = okI and info and info.hyperlink and info.hyperlink:match("%[(.-)%]")
      if name and (left[name] or 0) > 0 then
        queue[#queue + 1] = { bag = bag, slot = slot, name = name, count = info.stackCount or 1 }
        left[name] = left[name] - (info.stackCount or 1)
      end
    end
  end
  if #queue == 0 then msg("Couldn't find those items in the open bank."); return end
  moving = true
  local i, moved = 0, 0
  local function step()
    i = i + 1
    local q = queue[i]
    if not q or not isBankOpen() then
      moving = false
      msg(string.format("Moved %d stack%s from your bank to your bags.", moved, moved == 1 and "" or "s"))
      if onDone then onDone() end
      return
    end
    if freeBagSlots() <= 0 then
      moving = false
      msg("Your bags are full. Make some room and click Grab again.")
      if onDone then onDone() end
      return
    end
    local okI, info = pcall(getInfo, q.bag, q.slot)
    if okI and info and info.isLocked then i = i - 1; C_Timer.After(0.2, step); return end
    if pcall(use, q.bag, q.slot) then moved = moved + 1 end
    C_Timer.After(0.25, step)
  end
  step()
end

------------------------------------------------------------------------
-- Guild bank: see what the guild has, and take it (vault must be open)
------------------------------------------------------------------------

local gbOpen = false
local gbSlots = {}   -- [tab] = { [slot] = { name, count } }, refreshed while the vault is open
-- Guild bank counts are kept per guild (saved data is shared by every character on the account).
local function gbKey()
  if not (IsInGuild and IsInGuild()) then return nil end
  local name, _, _, realm = GetGuildInfo("player")
  if not name then return nil end
  return name .. "-" .. (realm or (GetRealmName and GetRealmName()) or "")
end
local function gbData()
  local k = gbKey()
  return k and DB.gbanks and DB.gbanks[k] or nil
end
local function isGuildBankOpen()
  return gbOpen or (GuildBankFrame and GuildBankFrame:IsShown()) or false
end

local function gbTabs()
  local n = (GetNumGuildBankTabs and GetNumGuildBankTabs()) or 0
  local out = {}
  for tab = 1, n do
    local ok, name, _, viewable, _, _, remaining = pcall(GetGuildBankTabInfo, tab)
    if ok and viewable then out[#out + 1] = { tab = tab, name = name, remaining = remaining } end
  end
  return out
end

-- Read the tabs the game has sent us into gbSlots, and save a snapshot of counts.
local function gbRead()
  if not (GetGuildBankItemInfo and GetGuildBankItemLink) then return end
  local per = MAX_GUILDBANK_SLOTS_PER_TAB or 98
  local counts = {}
  for _, t in ipairs(gbTabs()) do
    gbSlots[t.tab] = {}
    for slot = 1, per do
      local okL, link = pcall(GetGuildBankItemLink, t.tab, slot)
      local name = okL and link and link:match("%[(.-)%]")
      if name then
        local _, count = GetGuildBankItemInfo(t.tab, slot)
        gbSlots[t.tab][slot] = { name = name, count = count or 1 }
        counts[name] = (counts[name] or 0) + (count or 1)
      end
    end
  end
  local k = gbKey()
  if k and next(counts) then
    DB.gbanks = DB.gbanks or {}
    DB.gbanks[k] = { counts = counts, time = time() }
  end
end

-- Ask the server for every tab we can see (it answers with GUILDBANKBAGSLOTS_CHANGED).
local function gbQueryAll()
  if not QueryGuildBankTab then return end
  local tabs = gbTabs()
  for i, t in ipairs(tabs) do
    C_Timer.After(0.3 * (i - 1), function()
      if isGuildBankOpen() then pcall(QueryGuildBankTab, t.tab) end
    end)
  end
end

local gbMoving = false
-- wants = { [itemName] = amount }. Takes whole stacks, within your daily withdrawal limits.
local function grabFromGuildBank(wants, onDone)
  if gbMoving then return end
  if not isGuildBankOpen() then msg("Open the guild vault first."); return end
  if InCombatLockdown and InCombatLockdown() then msg("Can't move items during combat."); return end
  if not AutoStoreGuildBankItem then msg("This game client doesn't allow taking guild bank items."); return end
  gbRead()
  local left, queue, limit = {}, {}, {}
  for k, v in pairs(wants) do left[k] = v end
  for _, t in ipairs(gbTabs()) do
    limit[t.tab] = t.remaining -- -1 means unlimited
    for slot, it in pairs(gbSlots[t.tab] or {}) do
      if (left[it.name] or 0) > 0 then
        queue[#queue + 1] = { tab = t.tab, slot = slot, name = it.name }
        left[it.name] = left[it.name] - it.count
      end
    end
  end
  if #queue == 0 then msg("Couldn't find those items in the guild bank tabs you can see."); return end
  gbMoving = true
  local i, moved, blocked = 0, 0, false
  local function finish(text)
    gbMoving = false
    msg(text or string.format("Took %d stack%s from the guild bank.", moved, moved == 1 and "" or "s"))
    C_Timer.After(0.5, function() gbQueryAll() end)
    if onDone then onDone() end
  end
  local function step()
    i = i + 1
    local q = queue[i]
    if not q then
      return finish(blocked and string.format("Took %d stack%s. You've hit today's withdrawal limit on some tabs.", moved, moved == 1 and "" or "s") or nil)
    end
    if not isGuildBankOpen() then return finish() end
    if freeBagSlots() <= 0 then return finish("Your bags are full. Make some room and click Grab again.") end
    if limit[q.tab] == 0 then blocked = true; return step() end
    if SetCurrentGuildBankTab and GetCurrentGuildBankTab and GetCurrentGuildBankTab() ~= q.tab then
      pcall(SetCurrentGuildBankTab, q.tab)
    end
    if pcall(AutoStoreGuildBankItem, q.tab, q.slot) then
      moved = moved + 1
      if limit[q.tab] and limit[q.tab] > 0 then limit[q.tab] = limit[q.tab] - 1 end
    end
    C_Timer.After(0.6, step)
  end
  step()
end

------------------------------------------------------------------------
-- Our own price scan (works without Auctionator; auction house must be open)
------------------------------------------------------------------------

local SCAN = { queue = {}, i = 0, running = false }
local scanFrame = CreateFrame("Frame")

local function ahOpen()
  return (AuctionHouseFrame and AuctionHouseFrame:IsShown()) or false
end

-- Average unit price of the cheapest listings that would cover `want` units.
local function cheapestAverage(getNum, getInfo, want)
  local n = getNum() or 0
  local got, cost, listed = 0, 0, 0
  for i = 1, n do
    local ok, r = pcall(getInfo, i)
    if ok and r then
      local qty = r.quantity or 1
      -- Commodities give unitPrice; item results give buyoutAmount, which is already per item
      -- (their quantity is how many are listed at that price, not a stack to divide by).
      local unit = r.unitPrice or r.buyoutAmount
      if unit and unit > 0 then
        listed = listed + qty
        if got < want then
          local take = math.min(qty, want - got)
          got = got + take
          cost = cost + take * unit
        end
      end
    end
  end
  if got > 0 then return math.floor(cost / got + 0.5), listed end
end

local function scanFinish(text)
  if ns.refreshBagTags then ns.refreshBagTags() end
  SCAN.running = false
  SCAN.pending = nil
  scanFrame:SetScript("OnUpdate", nil)
  scanFrame:UnregisterAllEvents()
  msg(text or string.format("Price scan done: %d of %d items priced.", SCAN.found or 0, #SCAN.queue))
  if SCAN.onDone then SCAN.onDone() end
end

local function scanRecord(name, p, listed)
  if p then
    scanStore()[name] = { p = p, t = time(), n = listed }
    SCAN.found = (SCAN.found or 0) + 1
  end
  SCAN.pending = nil
  if SCAN.onStep then SCAN.onStep() end
end

local function scanNext()
  if not ahOpen() then return scanFinish("Price scan stopped: the auction house closed.") end
  local now = GetTime()
  local q = SCAN.pending
  if q then
    -- A search was sent and no usable answer came back: send it again a few times, then skip the item.
    if q.sent and now - q.sent > 5 then
      q.tries = (q.tries or 0) + 1
      if q.tries >= 3 then return scanRecord(q.name, nil) end
      q.sent = nil
    end
    -- Hard limit per item, whatever it's waiting on (item data, the throttle, results).
    if now - q.since > 20 then return scanRecord(q.name, nil) end
    if q.sent then return end
  else
    SCAN.i = SCAN.i + 1
    q = SCAN.queue[SCAN.i]
    if not q then return scanFinish() end
    q.since = now
    SCAN.pending = q
    if SCAN.onStep then SCAN.onStep() end
  end
  local key = C_AuctionHouse.MakeItemKey(q.id)
  if not q.ready then
    local okK, info = pcall(C_AuctionHouse.GetItemKeyInfo, key)
    if not (okK and info) then
      if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, q.id) end
      if now - q.since > 6 then q.ready = true end -- try the search anyway
      return
    end
    q.ready = true
  end
  -- Wait for the auction house to accept searches, but not forever.
  if C_AuctionHouse.IsThrottledMessageSystemReady and not C_AuctionHouse.IsThrottledMessageSystemReady() then
    q.waitStart = q.waitStart or now
    if now - q.waitStart < 4 then return end
    if not SCAN.warnedThrottle then
      SCAN.warnedThrottle = true
      msg("The auction house is slow to accept searches; trying anyway.")
    end
  end
  q.waitStart = nil
  local order = Enum and Enum.AuctionHouseSortOrder and Enum.AuctionHouseSortOrder.Price or 0
  local sorts = { { sortOrder = order, reverseSort = false } }
  if pcall(C_AuctionHouse.SendSearchQuery, key, sorts, false) then q.sent = now else scanRecord(q.name, nil) end
end

local function scanTick()
  local ok, err = pcall(scanNext)
  if not ok then scanFinish("Price scan stopped by an error: " .. tostring(err)) end
end

-- /lc scandebug: print what the auction house actually returns for each item
local function scanDump(q, kind, n, getInfo)
  if not SCAN.debug then return end
  msg(string.format("[debug] %s (%d): %s search, %d results", q.name, q.id, kind, n))
  for i = 1, math.min(n, 3) do
    local ok, r = pcall(getInfo, i)
    if ok and type(r) == "table" then
      msg(string.format("  #%d qty=%s unitPrice=%s buyout=%s bid=%s minBid=%s", i, tostring(r.quantity), tostring(r.unitPrice),
        tostring(r.buyoutAmount), tostring(r.bidAmount), tostring(r.minBid)))
    end
  end
end

scanFrame:SetScript("OnEvent", function(_, event, arg)
  local q = SCAN.pending
  if not q or not q.sent then return end
  local ok, err = pcall(function()
    if event == "COMMODITY_SEARCH_RESULTS_UPDATED" and arg == q.id then
      local key = C_AuctionHouse.MakeItemKey(q.id)
      local has = not C_AuctionHouse.HasSearchResults or C_AuctionHouse.HasSearchResults(key)
      local full = not C_AuctionHouse.HasFullCommoditySearchResults or C_AuctionHouse.HasFullCommoditySearchResults(q.id)
      local n = C_AuctionHouse.GetNumCommoditySearchResults(q.id) or 0
      if (not has) or (not full and n == 0) then q.sent = 0; return end -- ask again on the next tick
      local gi = function(i) return C_AuctionHouse.GetCommoditySearchResultInfo(q.id, i) end
      scanDump(q, "commodity", n, gi)
      scanRecord(q.name, cheapestAverage(function() return n end, gi, q.want))
    elseif event == "ITEM_SEARCH_RESULTS_UPDATED" and type(arg) == "table" and arg.itemID == q.id then
      local has = not C_AuctionHouse.HasSearchResults or C_AuctionHouse.HasSearchResults(arg)
      local full = not C_AuctionHouse.HasFullItemSearchResults or C_AuctionHouse.HasFullItemSearchResults(arg)
      local n = C_AuctionHouse.GetNumItemSearchResults(arg) or 0
      if (not has) or (not full and n == 0) then q.sent = 0; return end
      local gi = function(i) return C_AuctionHouse.GetItemSearchResultInfo(arg, i) end
      scanDump(q, "item", n, gi)
      scanRecord(q.name, cheapestAverage(function() return n end, gi, q.want))
    end
  end)
  if not ok then scanFinish("Price scan stopped by an error: " .. tostring(err)) end
end)

-- items = { { name = "Mithril Bar", want = 90 }, ... }
local function scanStart(items, onStep, onDone)
  if SCAN.running then return end
  if not ahOpen() then msg("Open the auction house first, then click Scan prices."); return end
  if not (C_AuctionHouse and C_AuctionHouse.SendSearchQuery and C_AuctionHouse.MakeItemKey) then
    msg("This game client doesn't allow auction house searches from addons."); return
  end
  SCAN.queue, SCAN.i, SCAN.found, SCAN.pending, SCAN.warnedThrottle = {}, 0, 0, nil, nil
  for _, it in ipairs(items) do
    local id = it.id or itemID(it.name)
    if id then SCAN.queue[#SCAN.queue + 1] = { name = it.name, id = id, want = math.max(1, it.want or 1) } end
  end
  if #SCAN.queue == 0 then msg("Nothing to scan."); return end
  SCAN.running, SCAN.onStep, SCAN.onDone = true, onStep, onDone
  for _, e in ipairs({ "COMMODITY_SEARCH_RESULTS_UPDATED", "ITEM_SEARCH_RESULTS_UPDATED" }) do pcall(scanFrame.RegisterEvent, scanFrame, e) end
  local acc = 0
  scanFrame:SetScript("OnUpdate", function(_, el) acc = acc + el; if acc >= 0.2 then acc = 0; scanTick() end end)
  msg(string.format("Scanning %d prices. Keep the auction house open; it takes a few seconds per item.", #SCAN.queue))
end

-- Crafted items left over to sell in the current range (after later steps use what they need).
local function sellList(p, v)
  local b, out, idx = band(v), {}, {}
  for _, st in ipairs(p.steps) do
    if not st.t and st.sell and band(st.s) == b then
      local rem = remainingCrafts(st, v)
      if rem > 0 then
        for nm, q in pairs(st.sell) do
          local n = scaled(q, rem, st.n)
          if not idx[nm] then idx[nm] = { name = nm, qty = 0 }; out[#out + 1] = idx[nm] end
          idx[nm].qty = idx[nm].qty + n
        end
      end
    end
  end
  return out
end

-- Everything pricing-related the window needs, in one table (keeps Render under Lua's upvalue limit).
local PR
PR = { price = price, sellUnit = sellUnit, sellPrices = sellPrices, scanListed = scanListed, itemID = itemID, scanPrice = scanPrice, scanStart = scanStart, ahOpen = ahOpen, SCAN = SCAN, sellList = sellList }
ns.PR, ns.scanFrame = PR, scanFrame -- for testing

-- Materials you make yourself (bolts, blasting powder, cured hides...). Skill-ups can come faster
-- than the guide's averages, so the step that makes them can end before you've made enough.
-- Where the route's next steps need more than you have, the guide asks you to make the rest first.
;(function() -- own function scope: the main chunk is at Lua's 200-local limit
  local function producer(p, name)
    for _, st in ipairs(p.steps) do
      if not st.t and (st.r == name or (st.prod and st.prod[name])) then return st end
    end
  end
  -- How many of an intermediate the route still needs from skill v, until a step makes it again.
  -- Steps whose own materials already include the raw goods (e.g. Crimson Silk Vest lists the Silk
  -- Cloth for its bolts) make their own, so they're not counted here.
  PR.futureNeed = function(p, name, v)
    local need, users, started = 0, {}, false
    local src = producer(p, name)
    local raw = src and src.m or {}
    for _, st in ipairs(p.steps) do
      if not st.t and st.e > v then
        if started and st.r == name then break end
        started = true
        local per = st.i and st.i[name]
        local own = false
        for k in pairs(raw) do if st.m and st.m[k] then own = true end end
        if per and not own then
          need = need + per * remainingCrafts(st, v)
          users[#users + 1] = st.r
        end
      end
    end
    return need, users
  end
  -- nil, or what to make first so the current step can go ahead:
  -- { r = recipe, n = crafts, need = n, have = n, src = step, forR = current recipe }
  PR.matsPlan = function(p, cur, v)
    if not (cur and cur.i) then return nil end
    local rem = remainingCrafts(cur, v)
    for name, per in pairs(cur.i) do
      local h = have(name)
      if h < per * rem then
        local src = producer(p, name)
        if src then
          local need = PR.futureNeed(p, name, v)
          if need < per * rem then need = per * rem end
          local yield = (src.prod and src.prod[name] and src.n > 0) and (src.prod[name] / src.n) or 1
          local n = math.ceil((need - h) / yield)
          return { r = src.r, n = n, need = need, have = h, src = src, forR = cur.r, name = name }
        end
      end
    end
  end
end)()

-- Character-level gates on training (Journeyman 10, Expert 20, Artisan 35; read from the step text).
-- When the next training is due but you're too low, say so, and where the step before it can still
-- give skill up to your cap (e.g. Small Silk Pack 140-150 while waiting for level 20), keep crafting it.
;(function() -- own function scope: the main chunk is at Lua's 200-local limit
  local function levelNeeded(tr)
    local txt = ((tr.head or "") .. " " .. (tr.note or "")):lower()
    return tonumber(txt:match("level (%d+)"))
  end
  PR.levelBlock = function(p, v, max)
    local tr, due = trainingFor(p, v, max)
    if not (tr and due) then return nil end
    local req = levelNeeded(tr)
    local lvl = UnitLevel and UnitLevel("player") or 0
    if not req or lvl >= req then return nil end
    local out = { tr = tr, req = req, lvl = lvl }
    if max > v then
      local prev
      for _, st in ipairs(p.steps) do
        if st == tr then break end
        if not st.t then prev = st end
      end
      if prev then
        local n = max - v
        local m = {}
        for k, q in pairs(prev.m or {}) do m[k] = math.ceil(q / math.max(1, prev.n) * n) end
        out.fallback = { r = prev.r, s = v, e = max, n = n, m = m, i = prev.i, prod = prev.prod, anvil = prev.anvil }
      end
    end
    return out
  end
end)()

-- True when crafting this step would fail for lack of bag space: no free slot in a normal bag
-- and no part-full stack of what it makes to add to. Enchants make nothing, so never full.
PR.bagsFull = function(cur)
  if not cur or enchantSlot(cur.r) then return false end
  local fn = C_Container and C_Container.GetContainerNumFreeSlots
  if not fn then return false end
  for bag = 0, (NUM_TOTAL_EQUIPPED_BAG_SLOTS or NUM_BAG_SLOTS or 4) do
    local ok, n, family = pcall(fn, bag)
    if ok and type(n) == "number" and n > 0 and (family == nil or family == 0) then return false end
  end
  local made = (cur.prod and next(cur.prod)) or cur.r
  local count = (C_Item and C_Item.GetItemCount and C_Item.GetItemCount(made)) or (GetItemCount and GetItemCount(made)) or 0
  if count > 0 then
    local getInfo = (C_Item and C_Item.GetItemInfo) or GetItemInfo
    local ok, _, _, _, _, _, _, _, stack = pcall(getInfo, made)
    if ok and type(stack) == "number" and stack > 1 and count % stack ~= 0 then return false end
  end
  return true
end

------------------------------------------------------------------------
-- Look
------------------------------------------------------------------------

local C = {
  bg = { 0.035, 0.035, 0.043, 0.97 },   -- #09090b
  edge = { 0.17, 0.17, 0.20, 1 },       -- #2b2b33
  card = { 0.071, 0.071, 0.086, 1 },    -- #121216
  text = { 0.91, 0.91, 0.94 },          -- #e9e7f0
  dim = { 0.56, 0.55, 0.61 },           -- #8e8b9b
  train = { 0.84, 0.71, 0.35 },         -- gold, training stops
  craft = { 0.65, 0.42, 1.00 },         -- #a66bff, the site's purple
  bar = { 0.65, 0.42, 1.00 },
}

local ICON = {
  alchemy = "Interface\\Icons\\Trade_Alchemy",
  blacksmithing = "Interface\\Icons\\Trade_BlackSmithing",
  enchanting = "Interface\\Icons\\Trade_Engraving",
  engineering = "Interface\\Icons\\Trade_Engineering",
  leatherworking = "Interface\\Icons\\INV_Misc_ArmorKit_17",
  tailoring = "Interface\\Icons\\Trade_Tailoring",
  cooking = "Interface\\Icons\\INV_Misc_Food_15",
  firstaid = "Interface\\Icons\\Spell_Holy_SealOfSacrifice",
  mining = "Interface\\Icons\\Trade_Mining",
}

local FLAT = "Interface\\Buttons\\WHITE8X8"
local MEDIA = "Interface\\AddOns\\LegacyCrafting\\Media\\"

local function backdrop(f, bg, edge)
  if not f.SetBackdrop then Mixin(f, BackdropTemplateMixin) end
  f:SetBackdrop({ bgFile = FLAT, edgeFile = FLAT, edgeSize = 1 })
  f:SetBackdropColor(unpack(bg))
  f:SetBackdropBorderColor(unpack(edge or bg))
end

local function text(parent, size, color, justify)
  local fs = parent:CreateFontString(nil, "OVERLAY", size == "big" and "GameFontNormalLarge" or size == "small" and "GameFontHighlightSmall" or "GameFontHighlight")
  fs:SetTextColor(unpack(color or C.text))
  fs:SetJustifyH(justify or "LEFT")
  fs:SetWordWrap(true)
  return fs
end

-- Flat button: solid fill, lighter on hover.
local function flatButton(parent, label, w, h, primary)
  local b = CreateFrame("Button", nil, parent, "BackdropTemplate")
  b:SetSize(w, h or 22)
  local base = primary and { 0.30, 0.18, 0.52, 1 } or { 0.10, 0.10, 0.12, 1 }
  local hover = primary and { 0.38, 0.24, 0.64, 1 } or { 0.16, 0.15, 0.20, 1 }
  backdrop(b, base, primary and { 0.65, 0.42, 1.00, 1 } or C.edge)
  b.label = text(b, "small", C.text, "CENTER")
  b.label:SetPoint("CENTER")
  b.label:SetText(label)
  local off = { 0.07, 0.07, 0.08, 1 }
  b:SetScript("OnEnter", function(self)
    if self.usable ~= false then self:SetBackdropColor(unpack(hover)) end
    if self.tip then GameTooltip:SetOwner(self, "ANCHOR_TOP"); GameTooltip:SetText(self.tip, 1, 1, 1, 1, true); GameTooltip:Show() end
  end)
  b:SetScript("OnLeave", function(self) self:SetBackdropColor(unpack(self.usable == false and off or base)); GameTooltip:Hide() end)
  function b:SetLabel(t) self.label:SetText(t) end
  -- Shown but greyed out (still shows its tooltip) when it can't be used right now.
  function b:SetUsable(on)
    self.usable = on and true or false
    if on then self:Enable() else self:Disable() end
    self:SetBackdropColor(unpack(on and base or off))
    self:SetBackdropBorderColor(unpack(on and (primary and { 0.65, 0.42, 1.00, 1 } or C.edge) or C.edge))
    self.label:SetTextColor(unpack(on and C.text or { 0.45, 0.47, 0.52 }))
  end
  return b
end

------------------------------------------------------------------------
-- Window
------------------------------------------------------------------------

local W, H = 340, 680
local PAD = 14
local frame = CreateFrame("Frame", "LegacyCraftingFrame", UIParent, "BackdropTemplate")
frame:SetSize(W, H)
frame:SetPoint("CENTER")
frame:SetFrameStrata("MEDIUM")
frame:SetClampedToScreen(true)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:Hide()
backdrop(frame, C.bg, C.edge)
tinsert(UISpecialFrames, "LegacyCraftingFrame")
do -- thin purple line along the top, like the site's header
  local t = frame:CreateTexture(nil, "OVERLAY")
  t:SetTexture(FLAT); t:SetVertexColor(0.65, 0.42, 1.00, 0.9); t:SetHeight(2)
  t:SetPoint("TOPLEFT", 1, -1); t:SetPoint("TOPRIGHT", -1, -1)
end

frame:SetScript("OnDragStart", function(self) self.anchored = nil; self:StartMoving() end)
frame:SetScript("OnDragStop", function(self)
  self:StopMovingOrSizing()
  local point, _, rel, x, y = self:GetPoint()
  DB.pos = { point, rel, x, y }
end)

local close = CreateFrame("Button", nil, frame)
close:SetSize(20, 20)
close:SetPoint("TOPRIGHT", -8, -8)
close.x = text(close, "big", C.dim, "CENTER")
close.x:SetPoint("CENTER", 0, 1)
close.x:SetText("x")
close:SetScript("OnEnter", function(self) self.x:SetTextColor(0.76, 0.61, 1.00) end)
close:SetScript("OnLeave", function(self) self.x:SetTextColor(unpack(C.dim)) end)
close:SetScript("OnClick", function() frame:Hide() end)
-- Version, small and quiet, beside the close button (read from the .toc)
close.ver = text(frame, "small", { 0.42, 0.44, 0.49 }, "RIGHT")
close.ver:SetPoint("RIGHT", close, "LEFT", -4, 0)
do
  local getMeta = (C_AddOns and C_AddOns.GetAddOnMetadata) or GetAddOnMetadata
  local ok, v = pcall(getMeta, ADDON, "Version")
  ns.version = (ok and v) or "?"
  close.ver:SetText("v" .. ns.version)
end

-- Profession icons
local selected
local Render
local Refresh -- defined below Render; declared here so buttons can call it

-- Which route recipes this character knows, and what trainers charge for them.
-- Known recipes are saved per character each time a profession window opens, so the guide can say
-- "learn it first" even with the window closed. Never seen = unknown, and the guide doesn't nag.
;(function() -- own function scope: the main chunk is at Lua's 200-local limit
  local function charKey()
    return (UnitName and UnitName("player") or "?") .. "-" .. (GetRealmName and GetRealmName() or "")
  end
  local function store()
    DB.known = DB.known or {}
    local k = charKey()
    DB.known[k] = DB.known[k] or {}
    return DB.known[k]
  end
  local function snapshot()
    if not (C_TradeSkillUI and C_TradeSkillUI.GetAllRecipeIDs and C_TradeSkillUI.GetRecipeInfo) then return end
    local p = openProfession()
    if not p then return end
    local ok, ids = pcall(C_TradeSkillUI.GetAllRecipeIDs)
    if not ok or type(ids) ~= "table" or #ids == 0 then return end
    local set, n = {}, 0
    for _, id in ipairs(ids) do
      local okI, info = pcall(C_TradeSkillUI.GetRecipeInfo, id)
      if okI and info and info.learned and info.name then set[info.name] = true; n = n + 1 end
    end
    if n > 0 then store()[p.id] = set end
  end
  local function learnedSpell(id)
    local getName = (C_Spell and C_Spell.GetSpellName) or GetSpellInfo
    local ok, name = pcall(getName, id)
    if not (ok and name) then return end
    for pid, set in pairs(store()) do
      local prof = BY_ID[pid]
      if prof then
        for _, stp in ipairs(prof.steps or {}) do
          if stp.r == name then set[name] = true end
        end
      end
    end
  end
  local function trainerCosts()
    if not (GetNumTrainerServices and GetTrainerServiceInfo and GetTrainerServiceCost) then return end
    DB.trainCost = DB.trainCost or {}
    local okN, n = pcall(GetNumTrainerServices)
    for i = 1, (okN and n or 0) do
      local okI, name, kind = pcall(GetTrainerServiceInfo, i)
      if okI and name and kind ~= "header" then
        local okC, cost = pcall(GetTrainerServiceCost, i)
        if okC and type(cost) == "number" then DB.trainCost[name] = cost end
      end
    end
  end
  -- true / false, or nil when this character hasn't opened that profession with the addon yet
  PR.isKnown = function(prof, name)
    local set = DB and DB.known and DB.known[charKey()] and DB.known[charKey()][prof.id]
    if not set then return nil end
    return set[name] == true
  end
  PR.trainCost = function(name) return DB and DB.trainCost and DB.trainCost[name] end
  local ev = CreateFrame("Frame")
  for _, e in ipairs({ "TRADE_SKILL_SHOW", "TRADE_SKILL_LIST_UPDATE", "NEW_RECIPE_LEARNED", "TRAINER_SHOW", "TRAINER_UPDATE" }) do
    pcall(ev.RegisterEvent, ev, e)
  end
  local pending = false
  ev:SetScript("OnEvent", function(_, e, arg)
    if not DB then return end
    if e == "NEW_RECIPE_LEARNED" then
      pcall(learnedSpell, arg)
      if Refresh then Refresh() end
    elseif e == "TRAINER_SHOW" or e == "TRAINER_UPDATE" then
      pcall(trainerCosts)
      if Refresh then Refresh() end
    elseif not pending then
      pending = true
      C_Timer.After(0.3, function()
        pending = false
        pcall(snapshot)
        if Refresh then Refresh() end
      end)
    end
  end)
end)()
local icons = {}
for i, p in ipairs(D.profs) do
  local b = CreateFrame("Button", nil, frame, "BackdropTemplate")
  b:SetSize(26, 26)
  b:SetPoint("TOPLEFT", PAD + (i - 1) * 30, -PAD)
  backdrop(b, { 0, 0, 0, 0 }, { 0, 0, 0, 0 })
  b.tex = b:CreateTexture(nil, "ARTWORK")
  b.tex:SetPoint("TOPLEFT", 2, -2)
  b.tex:SetPoint("BOTTOMRIGHT", -2, 2)
  b.tex:SetTexture(ICON[p.id])
  b.tex:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  b:SetScript("OnClick", function() selected = p.id; Render() end)
  b:SetScript("OnEnter", function(self) GameTooltip:SetOwner(self, "ANCHOR_BOTTOM"); GameTooltip:SetText(p.name); GameTooltip:Show() end)
  b:SetScript("OnLeave", function() GameTooltip:Hide() end)
  icons[p.id] = b
end
-- "+" at the end of the row: shows the professions you haven't learned (folded away by default)
local moreBtn = CreateFrame("Button", nil, frame, "BackdropTemplate")
moreBtn:SetSize(26, 26)
backdrop(moreBtn, { 1, 1, 1, 0.04 }, { 0, 0, 0, 0 })
moreBtn.tex = moreBtn:CreateTexture(nil, "ARTWORK")
moreBtn.tex:SetSize(14, 14)
moreBtn.tex:SetPoint("CENTER")
moreBtn:SetScript("OnClick", function() DB.showAllProfs = not DB.showAllProfs; if Render then Render() end end)
moreBtn:SetScript("OnEnter", function(self)
  if not self.tip then return end
  GameTooltip:SetOwner(self, "ANCHOR_BOTTOM"); GameTooltip:SetText(self.tip, 1, 1, 1, 1, true); GameTooltip:Show()
end)
moreBtn:SetScript("OnLeave", function() GameTooltip:Hide() end)
moreBtn:Hide()

local nameFS = text(frame, "big", C.text)
nameFS:SetPoint("TOPLEFT", PAD, -52)
local skillFS = text(frame, "normal", C.text, "RIGHT")
skillFS:SetPoint("TOPRIGHT", -PAD, -54)

-- Skill bar 0-300 with marks at the Legacy points
local BARW = W - PAD * 2
local barBG = frame:CreateTexture(nil, "ARTWORK")
barBG:SetTexture(FLAT)
barBG:SetVertexColor(0.13, 0.13, 0.16)
barBG:SetSize(BARW, 6)
barBG:SetPoint("TOPLEFT", PAD, -78)
local barFill = frame:CreateTexture(nil, "OVERLAY")
barFill:SetTexture(FLAT)
barFill:SetVertexColor(unpack(C.bar))
barFill:SetHeight(6)
barFill:SetPoint("TOPLEFT", barBG, "TOPLEFT")
local marks = {}
for i, pt in ipairs(LEGACY) do
  local m = frame:CreateTexture(nil, "OVERLAY", nil, 2)
  m:SetTexture(FLAT)
  m:SetSize(2, 10)
  m:SetPoint("CENTER", barBG, "LEFT", BARW * pt / 300 - (pt == 300 and 1 or 0), 0)
  marks[i] = m
end
local legacyFS = text(frame, "small", C.dim)
legacyFS:SetPoint("TOPLEFT", PAD, -92)
legacyFS:SetWidth(BARW)

-- View tabs: leveling route or profit
local TAB_ON, TAB_OFF, TAB_HOVER = { 0.30, 0.18, 0.52, 1 }, { 0.07, 0.07, 0.08, 1 }, { 0.16, 0.15, 0.20, 1 }
local tabs = {}
for i, def in ipairs({ { "level", "Level up" }, { "profit", "Profit" } }) do
  local b = flatButton(frame, def[2], 80, 20, false)
  b.view = def[1]
  b:SetPoint("TOPLEFT", PAD + (i - 1) * 84, -112)
  b:SetScript("OnEnter", function(self) if not self.on then self:SetBackdropColor(unpack(TAB_HOVER)) end end)
  b:SetScript("OnLeave", function(self) self:SetBackdropColor(unpack(self.on and TAB_ON or TAB_OFF)) end)
  b:SetScript("OnClick", function(self) DB.view = self.view; if Render then Render() end end)
  function b:SetOn(on)
    self.on = on
    self:SetBackdropColor(unpack(on and TAB_ON or TAB_OFF))
    self.label:SetTextColor(unpack(on and C.text or C.dim))
  end
  tabs[i] = b
end

-- Step alerts toggle, at the right end of the tab row
local alertBtn = flatButton(frame, "Step alerts: on", 108, 20, false)
alertBtn:SetPoint("TOPRIGHT", -PAD, -112)
alertBtn.tip = "When you're following the route and your skill reaches the end of a step, you get one alert telling you to switch recipes. It only fires for the route's own recipe, once per step, and never for anything else you craft."
local function alertLabel() alertBtn:SetLabel((DB and DB.stepAlerts == false) and "Step alerts: off" or "Step alerts: on") end
alertBtn:SetScript("OnClick", function() DB.stepAlerts = (DB.stepAlerts == false); alertLabel() end)
alertBtn:SetScript("OnShow", alertLabel)

-- Scrolling body
local ok, scroll = pcall(CreateFrame, "ScrollFrame", "LegacyCraftingScroll", frame, "ScrollFrameTemplate")
if not ok or not scroll then scroll = CreateFrame("ScrollFrame", "LegacyCraftingScroll", frame, "UIPanelScrollFrameTemplate") end
scroll:SetPoint("TOPLEFT", PAD, -140)
scroll:SetPoint("BOTTOMRIGHT", -PAD - 12, 76)
if not scroll.ScrollBar and not _G["LegacyCraftingScrollScrollBar"] then
  scroll:EnableMouseWheel(true)
  scroll:SetScript("OnMouseWheel", function(self, d)
    local nv = math.max(0, math.min(self:GetVerticalScrollRange(), self:GetVerticalScroll() - d * 40))
    self:SetVerticalScroll(nv)
  end)
end
local CW = W - PAD * 2 - 14
local dim = { cw = CW, barw = BARW } -- current widths; updated when the window is resized
local body = CreateFrame("Frame", nil, scroll)
body:SetSize(CW, 10)
scroll:SetScrollChild(body)

-- Task card
local card = CreateFrame("Frame", nil, body, "BackdropTemplate")
-- Hovering the card lists every place to get the step's recipe, when there are several (card.tip).
card:EnableMouse(true)
card:SetScript("OnEnter", function(self)
  if not self.tip then return end
  GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
  GameTooltip:SetText(self.tipTitle or "")
  for _, l in ipairs(self.tip) do GameTooltip:AddLine(l, 0.91, 0.91, 0.94) end
  GameTooltip:Show()
end)
card:SetScript("OnLeave", function() GameTooltip:Hide() end)
backdrop(card, C.card)
card:SetPoint("TOPLEFT")
card:SetWidth(CW)
local accent = card:CreateTexture(nil, "OVERLAY")
accent:SetTexture(FLAT)
accent:SetWidth(3)
accent:SetPoint("TOPLEFT")
accent:SetPoint("BOTTOMLEFT")
local cardKicker = text(card, "small", C.dim)
cardKicker:SetPoint("TOPLEFT", 14, -10)
local cardTitle = text(card, "big", C.text)
cardTitle:SetPoint("TOPLEFT", 14, -26)
cardTitle:SetWidth(CW - 28)
local cardBody = text(card, "normal", C.text)
cardBody:SetWidth(CW - 28)
cardBody:SetSpacing(3)
-- Clickable trainer rows: name on top, where underneath, arrow on the right. Click = guide me there.
local cardBtns = {}
local ROW_BG, ROW_HOVER = { 0.10, 0.10, 0.12, 1 }, { 0.20, 0.14, 0.32, 1 }
for i = 1, 4 do
  local b = CreateFrame("Button", nil, card, "BackdropTemplate")
  b:SetSize(CW - 28, 40)
  backdrop(b, ROW_BG, C.edge)
  b.name = text(b, "normal", C.text)
  b.name:SetPoint("TOPLEFT", 10, -6)
  b.name:SetWidth(CW - 80)
  b.name:SetWordWrap(false)
  b.sub = text(b, "small", C.dim)
  b.sub:SetPoint("TOPLEFT", 10, -23)
  b.sub:SetWidth(CW - 80)
  b.sub:SetWordWrap(false)
  b.icon = b:CreateTexture(nil, "OVERLAY")
  b.icon:SetTexture(MEDIA .. "arrow")
  b.icon:SetSize(16, 16)
  b.icon:SetPoint("RIGHT", -12, 0)
  b.icon:SetRotation(-math.pi / 2)
  b.icon:SetVertexColor(unpack(C.bar))
  b:SetScript("OnEnter", function(self)
    self:SetBackdropColor(unpack(ROW_HOVER))
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:SetText("Guide me here", 1, 1, 1)
    GameTooltip:AddLine("Shows an arrow with the distance. When you're close, click Target & mark to put an X on them.", 0.8, 0.8, 0.8, true)
    GameTooltip:Show()
  end)
  b:SetScript("OnLeave", function(self) self:SetBackdropColor(unpack(ROW_BG)); GameTooltip:Hide() end)
  function b:SetTrainer(t, where)
    self.name:SetText(t.name)
    self.sub:SetText(where)
    self:SetScript("OnClick", function() waypoint(t) end)
  end
  b:Hide()
  cardBtns[i] = b
end
local craftBtn = flatButton(card, "", CW - 28, 28, true)
craftBtn:Hide()
craftBtn:SetScript("OnClick", function() LegacyCrafting_CraftNext() end)
local afterFS = text(body, "small", C.dim)
afterFS:SetWidth(CW)

-- Shopping list
local shopTitle = text(body, "normal", C.text)
local shopTotal = text(body, "small", C.dim, "RIGHT")
local sellFS = text(body, "small", C.text)
sellFS:SetWidth(CW - 4)
local secTitle, secTotal, secBand, secIcon, secRule = {}, {}, {}, {}, {}
local SEC_ICON = { MEDIA .. "gavel", MEDIA .. "twocoins", "Interface\\Minimap\\Tracking\\Banker", "Interface\\GossipFrame\\TabardGossipIcon", MEDIA .. "gavel", MEDIA .. "twocoins" }
local SEC_COLOR = { { 0.76, 0.61, 1.00 }, { 0.84, 0.71, 0.35 }, { 0.71, 0.68, 0.80 }, { 0.49, 0.77, 0.48 }, { 0.76, 0.61, 1.00 }, { 0.76, 0.61, 1.00 } }
for i = 1, 6 do
  secBand[i] = body:CreateTexture(nil, "BACKGROUND")
  secBand[i]:SetTexture(FLAT)
  secBand[i]:SetVertexColor(1, 1, 1, 0.06)
  secBand[i]:SetSize(CW, 24)
  secBand[i]:Hide()
  secRule[i] = body:CreateTexture(nil, "ARTWORK")
  secRule[i]:SetTexture(FLAT)
  secRule[i]:SetVertexColor(SEC_COLOR[i][1], SEC_COLOR[i][2], SEC_COLOR[i][3], 1)
  secRule[i]:SetSize(3, 24)
  secRule[i]:Hide()
  secIcon[i] = body:CreateTexture(nil, "ARTWORK")
  secIcon[i]:SetTexture(SEC_ICON[i])
  if i == 3 or i == 4 then secIcon[i]:SetDesaturated(true) end
  secIcon[i]:SetVertexColor(unpack(SEC_COLOR[i]))
  secIcon[i]:SetSize(16, 16)
  secIcon[i]:Hide()
  secTitle[i] = text(body, "normal", C.text)
  secTotal[i] = text(body, "normal", C.text, "RIGHT")
end
local grabBtn = flatButton(body, "Grab from bank", 112, 18, true)
grabBtn:Hide()
local gGrabBtn = flatButton(body, "Grab from guild bank", 140, 18, true)
gGrabBtn:Hide()

-- Clickable section headers: fold a section away (remembered), or show a help tooltip.
local secHit = {}
for i = 1, 6 do
  local h = CreateFrame("Button", nil, body)
  h:SetAllPoints(secBand[i])
  h:SetFrameLevel(body:GetFrameLevel() + 1)
  h.icon = h:CreateTexture(nil, "OVERLAY")
  h.icon:SetSize(12, 12)
  h.icon:SetAlpha(0.7)
  h:SetScript("OnEnter", function(self)
    if not self.tip then return end
    GameTooltip:SetOwner(self, "ANCHOR_TOP")
    GameTooltip:SetText(self.tip, 1, 1, 1, 1, true)
    GameTooltip:Show()
  end)
  h:SetScript("OnLeave", function() GameTooltip:Hide() end)
  h:Hide()
  secHit[i] = h
end
grabBtn:SetFrameLevel(body:GetFrameLevel() + 6)
-- Route switch, for professions with two leveling routes (Cooking, First Aid)
local routeBtn = flatButton(body, "Route", CW, 20, false)
routeBtn:Hide()
gGrabBtn:SetFrameLevel(body:GetFrameLevel() + 6)
local haveFS = text(body, "small", C.dim)
haveFS:SetWidth(CW - 4)
local rows = {}
local function row(i)
  if rows[i] then return rows[i] end
  local r = CreateFrame("Frame", nil, body)
  r:SetSize(dim.cw, 18)
  r.icon = r:CreateTexture(nil, "ARTWORK")
  r.icon:SetSize(15, 15)
  r.icon:SetPoint("LEFT", 2, 0)
  r.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  r.icon:Hide()
  r.name = text(r, "small", C.text)
  r.name:SetPoint("LEFT", 2, 0)
  r.name:SetWidth(dim.cw - 120)
  r.name:SetWordWrap(false)
  r.qty = text(r, "small", C.text, "RIGHT")
  r.qty:SetPoint("RIGHT", -70, 0)
  r.cost = text(r, "small", C.dim, "RIGHT")
  r.cost:SetPoint("RIGHT", -2, 0)
  r.cost2 = text(r, "small", C.dim, "RIGHT")
  r.cost2:SetPoint("RIGHT", -2, 0)
  r.cost2:Hide()
  -- a faint purple fill behind the better of Auction / Vendor (1 or 2), nil for none
  r.hl = r:CreateTexture(nil, "BACKGROUND", nil, 1)
  r.hl:SetTexture(FLAT)
  r.hl:SetVertexColor(0.65, 0.42, 1.00, 0.16)
  r.hl:SetSize(70, 16)
  r.hl:Hide()
  r.best = function(which)
    if not which then r.hl:Hide(); return end
    r.hl:ClearAllPoints(); r.hl:SetPoint("RIGHT", which == 1 and -72 or 0, 0); r.hl:Show()
    local fs, other = r.cost, r.cost2
    if which == 2 then fs, other = r.cost2, r.cost end
    other:SetAlpha(0.75); fs:SetAlpha(1)
  end
  -- name: the item's icon and its rarity color, like on the site
  r.setItem = function(nm)
    local tex, hex = ns.itemLook(nm)
    r.name:ClearAllPoints()
    if tex then r.icon:SetTexture(tex); r.icon:Show(); r.name:SetPoint("LEFT", 21, 0) else r.icon:Hide(); r.name:SetPoint("LEFT", 2, 0) end
    r.name:SetText(nm and ((hex or "|cffe9e7f0") .. nm .. "|r") or "")
    r.name:SetTextColor(1, 1, 1)
  end
  -- two = true: Auction and Vendor columns side by side (the sell list)
  r.setTwo = function(two)
    r.qty:ClearAllPoints(); r.cost:ClearAllPoints()
    if two then
      r.qty:SetPoint("RIGHT", -146, 0); r.cost:SetPoint("RIGHT", -74, 0); r.cost2:Show()
      r.name:SetWidth(dim.cw - 216)
    else
      r.qty:SetPoint("RIGHT", -70, 0); r.cost:SetPoint("RIGHT", -2, 0); r.cost2:Hide(); r.cost2:SetText("")
      r.name:SetWidth(dim.cw - 140)
      r.tip = nil
    end
    r:EnableMouse(two and true or false)
    r.setItem(nil); r.best(nil); r.cost:SetAlpha(1); r.cost2:SetAlpha(1)
  end
  r:SetScript("OnEnter", function(self)
    if not self.tip then return end
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    for li, l in ipairs(self.tip) do if li == 1 then GameTooltip:SetText(l) else GameTooltip:AddLine(l, 1, 1, 1) end end
    GameTooltip:Show()
  end)
  r:SetScript("OnLeave", function() GameTooltip:Hide() end)
  r.line = r:CreateTexture(nil, "BACKGROUND")
  r.line:SetTexture(FLAT)
  r.line:SetVertexColor(1, 1, 1, 0.04)
  r.line:SetHeight(1)
  r.line:SetPoint("BOTTOMLEFT")
  r.line:SetPoint("BOTTOMRIGHT")
  rows[i] = r
  return r
end
local sendBtn = flatButton(frame, "Send list to Auctionator", W - PAD * 2, 26, true)
local scanBtn = flatButton(frame, "Scan prices", W - PAD * 2, 26, false)
scanBtn:Hide()
-- Pinned buttons: Scan prices and/or Send list to Auctionator, side by side when both show.
local function layoutPinned(showScan, showSend)
  scanBtn:ClearAllPoints(); sendBtn:ClearAllPoints()
  if showScan and showSend then
    scanBtn:SetPoint("BOTTOMLEFT", PAD, 40); scanBtn:SetPoint("BOTTOMRIGHT", frame, "BOTTOM", -3, 40)
    sendBtn:SetPoint("BOTTOMLEFT", frame, "BOTTOM", 3, 40); sendBtn:SetPoint("BOTTOMRIGHT", -PAD, 40)
  else
    scanBtn:SetPoint("BOTTOMLEFT", PAD, 40); scanBtn:SetPoint("BOTTOMRIGHT", -PAD, 40)
    sendBtn:SetPoint("BOTTOMLEFT", PAD, 40); sendBtn:SetPoint("BOTTOMRIGHT", -PAD, 40)
  end
  if showScan then scanBtn:Show() else scanBtn:Hide() end
  if showSend then sendBtn:Show() else sendBtn:Hide() end
end
local hintFS = text(body, "small", C.dim)
hintFS:SetWidth(CW)

-- Footer
local cityBtn = flatButton(frame, "City: Any", 124, 20)
cityBtn:SetPoint("BOTTOMLEFT", PAD, 12)
cityBtn.tip = "Which city's trainers to show. Auto uses the capital you're in (or the last one you visited). Click to pick a city; cycle past the last one to go back to Auto."
local webBtn = flatButton(frame, "Guide link", 84, 20)
webBtn:SetPoint("LEFT", cityBtn, "RIGHT", 6, 0)
webBtn.tip = "Prices, totals and the full guide"
local autoBtn = flatButton(frame, "Auto-open", 84, 20)
autoBtn:SetPoint("BOTTOMRIGHT", -PAD - 8, 12)
autoBtn.tip = "Open beside the profession window"
autoBtn:SetScript("OnClick", function() DB.autoShow = not DB.autoShow; Render() end)

cityBtn:SetScript("OnClick", function()
  local list, nextCity = CITYLIST[faction()], nil
  if not DB.city then nextCity = list[1]
  else
    for i, c in ipairs(list) do if c == DB.city then nextCity = list[i + 1] end end
  end
  DB.city = nextCity
  Render()
end)

StaticPopupDialogs["LEGACYCRAFTING_URL"] = {
  text = "Prices, totals and the full guide. Press Ctrl+C to copy the link:",
  button1 = CLOSE or "Close",
  hasEditBox = true,
  editBoxWidth = 280,
  OnShow = function(self)
    local eb = (self.GetEditBox and self:GetEditBox()) or self.editBox or self.EditBox
    if eb then eb:SetText(D.url); eb:HighlightText(); eb:SetFocus() end
  end,
  EditBoxOnEscapePressed = function(self) self:GetParent():Hide() end,
  EditBoxOnEnterPressed = function(self) self:GetParent():Hide() end,
  timeout = 0, whileDead = true, hideOnEscape = true, preferredIndex = 3,
}
webBtn:SetScript("OnClick", function() StaticPopup_Show("LEGACYCRAFTING_URL") end)

local RANK_CAP = { J = 150, X = 225, R = 300 }

local function splitHead(head)
  local t, extra = head:match("^(.-)%s*%((.-)%)%s*$")
  return t or head, extra
end

local function whereOf(t)
  return (t.area ~= t.zone) and (t.area .. ", " .. t.zone:gsub(" City", "")) or t.zone
end

-- Resizing: a grip in the bottom-right corner; widths follow the window.
frame:SetResizable(true)
if frame.SetResizeBounds then frame:SetResizeBounds(300, 420, 680, 1200)
elseif frame.SetMinResize then frame:SetMinResize(300, 420); frame:SetMaxResize(680, 1200) end
local grip = CreateFrame("Button", nil, frame)
grip:SetSize(16, 16)
grip:SetPoint("BOTTOMRIGHT", -2, 2)
grip:SetFrameLevel(frame:GetFrameLevel() + 10)
grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
grip:SetHighlightTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Highlight")
grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
grip:SetScript("OnMouseDown", function() frame.anchored = nil; frame:StartSizing("BOTTOMRIGHT") end)
grip:SetScript("OnMouseUp", function()
  frame:StopMovingOrSizing()
  DB.size = { math.floor(frame:GetWidth() + 0.5), math.floor(frame:GetHeight() + 0.5) }
  local point, _, rel, x, y = frame:GetPoint()
  DB.pos = { point, rel, x, y }
end)
grip:SetScript("OnEnter", function(self) GameTooltip:SetOwner(self, "ANCHOR_RIGHT"); GameTooltip:SetText("Drag to resize"); GameTooltip:Show() end)
grip:SetScript("OnLeave", function() GameTooltip:Hide() end)

local function relayout()
  local w = frame:GetWidth()
  if dim.w == w then return end
  local cw = w - PAD * 2 - 14
  dim.w, dim.cw, dim.barw = w, cw, w - PAD * 2
  body:SetWidth(cw)
  card:SetWidth(cw)
  cardTitle:SetWidth(cw - 28)
  cardBody:SetWidth(cw - 28)
  afterFS:SetWidth(cw)
  haveFS:SetWidth(cw - 4)
  sellFS:SetWidth(cw - 4)
  hintFS:SetWidth(cw)
  for _, b in ipairs(cardBtns) do b:SetWidth(cw - 28); b.name:SetWidth(cw - 80); b.sub:SetWidth(cw - 80) end
  craftBtn:SetWidth(cw - 28)
  routeBtn:SetWidth(cw)
  for _, r in pairs(rows) do r:SetWidth(cw); r.name:SetWidth(cw - 120) end
  for i = 1, #secBand do secBand[i]:SetWidth(cw) end
  barBG:SetWidth(dim.barw)
  legacyFS:SetWidth(dim.barw)
  for i, pt in ipairs(LEGACY) do
    marks[i]:ClearAllPoints()
    marks[i]:SetPoint("CENTER", barBG, "LEFT", dim.barw * pt / 300 - (pt == 300 and 1 or 0), 0)
  end
end
frame:SetScript("OnSizeChanged", function(self) if self:IsShown() and Render then Render() end end)

-- The window's parts, gathered in one table so Render stays under Lua's 60-upvalue limit.
local ui = { accent = accent, afterFS = afterFS, autoBtn = autoBtn, barFill = barFill, body = body, card = card, cardBody = cardBody, cardBtns = cardBtns, cardKicker = cardKicker, cardTitle = cardTitle, cityBtn = cityBtn, frame = frame, gGrabBtn = gGrabBtn, grabBtn = grabBtn, haveFS = haveFS, hintFS = hintFS, icons = icons, legacyFS = legacyFS, marks = marks, nameFS = nameFS, rows = rows, sendBtn = sendBtn, secBand = secBand, secIcon = secIcon, secRule = secRule, secTitle = secTitle, secTotal = secTotal, shopTitle = shopTitle, shopTotal = shopTotal, skillFS = skillFS, row = row, dim = dim, relayout = relayout, craftBtn = craftBtn, sellFS = sellFS, scanBtn = scanBtn, layoutPinned = layoutPinned, tabs = tabs, secHit = secHit, routeBtn = routeBtn, moreBtn = moreBtn }

-- Profession row: learned professions first, the one you're looking at always, and the rest only
-- when "+" is open. With nothing learned yet, everything shows.
function ui.layoutIcons(learned, sel)
  local hasLearned = next(learned) ~= nil
  local showAll = (DB and DB.showAllProfs) or not hasLearned
  local shown, hidden = {}, 0
  for _, p in ipairs(D.profs) do if learned[p.id] then shown[#shown + 1] = p.id end end
  if sel and not learned[sel] then shown[#shown + 1] = sel end
  for _, p in ipairs(D.profs) do
    if not learned[p.id] and p.id ~= sel then
      if showAll then shown[#shown + 1] = p.id else hidden = hidden + 1 end
    end
  end
  for _, b in pairs(ui.icons) do b:Hide() end
  for i, id in ipairs(shown) do
    local b = ui.icons[id]
    b:ClearAllPoints()
    b:SetPoint("TOPLEFT", ui.frame, "TOPLEFT", 14 + (i - 1) * 30, -14)
    b:Show()
  end
  local m = ui.moreBtn
  if hasLearned and (hidden > 0 or (DB and DB.showAllProfs)) then
    m:ClearAllPoints()
    m:SetPoint("TOPLEFT", ui.frame, "TOPLEFT", 14 + #shown * 30, -14)
    if hidden > 0 then
      m.tex:SetTexture("Interface\\Buttons\\UI-PlusButton-Up")
      m.tip = string.format("Show %d more profession%s you haven't learned", hidden, hidden == 1 and "" or "s")
    else
      m.tex:SetTexture("Interface\\Buttons\\UI-MinusButton-Up")
      m.tip = "Hide professions you haven't learned"
    end
    m:Show()
  else
    m:Hide()
  end
end

-- Points each two-route profession's steps at the route the player picked (the first one by default).
function ui.applyRoutes()
  for _, p in ipairs(D.profs) do
    if p.routes then
      local i = (DB and DB.route and DB.route[p.id]) or 1
      if not p.routes[i] then i = 1 end
      p.steps, p.routeIdx = p.routes[i].steps, i
    end
  end
end

-- One line under the shopping list naming the ore to smelt. The bar counts above already leave out
-- what your ore covers. Without enough Mining, it says what it would take instead.
function ui.drawSmelt(list, y, n)
  ui.lastRow = n
  local ok, no = {}, {}
  for _, it in ipairs(list) do
    if it.smelt then
      if it.smeltOK then ok[#ok + 1] = string.format("%d %s from %s", it.smelt, it.name, it.smeltFrom)
      else no[#no + 1] = string.format("%s (Mining %d)", it.smeltFrom, it.smeltSkill) end
    end
  end
  if #ok == 0 and #no == 0 then return y end
  table.sort(ok); table.sort(no)
  if not ui.smeltFS then
    ui.smeltFS = ui.body:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    ui.smeltFS:SetJustifyH("LEFT")
    ui.smeltFS:SetWordWrap(true)
  end
  local fs = ui.smeltFS
  local parts = {}
  if #ok > 0 then parts[#parts + 1] = "|cffd7b45aSmelt first:|r " .. table.concat(ok, ", ") .. " |cff8e8b9b(at a forge)|r." end
  if #no > 0 then parts[#parts + 1] = "|cff8e8b9bYour ore could also cover bars, with the Mining skill shown: " .. table.concat(no, ", ") .. ".|r" end
  fs:SetWidth(ui.dim.cw - 8)
  fs:ClearAllPoints()
  fs:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 4, -y)
  fs:SetText(table.concat(parts, " "))
  fs:Show()
  return y + fs:GetStringHeight() + 10
end

-- Makes section gi's header fold its rows away on click. Returns true if it's folded.
function ui.foldHeader(gi)
  local h = ui.secHit[gi]
  DB.fold = DB.fold or {}
  local folded = DB.fold[gi] and true or false
  h.icon:SetTexture(folded and "Interface\\Buttons\\UI-PlusButton-Up" or "Interface\\Buttons\\UI-MinusButton-Up")
  h.icon:ClearAllPoints()
  h.icon:SetPoint("LEFT", ui.secTitle[gi], "RIGHT", 6, 0)
  h.tip = folded and "Click to show this section" or "Click to hide this section"
  h:SetScript("OnClick", function() DB.fold[gi] = not DB.fold[gi]; Render() end)
  h:Show()
  return folded
end

-- Clears the list area (rows, sections, buttons, notes) before drawing it again.
function ui.resetList()
  for _, r in ipairs(ui.rows) do r:Hide() end
  if PR.topHide then PR.topHide() end
  if ui.smeltFS then ui.smeltFS:SetText(""); ui.smeltFS:Hide() end
  for i = 1, 6 do ui.secTitle[i]:SetText(""); ui.secTotal[i]:SetText(""); ui.secBand[i]:Hide(); ui.secIcon[i]:Hide(); ui.secRule[i]:Hide(); ui.secHit[i]:Hide() end
  ui.haveFS:SetText("")
  ui.grabBtn:Hide()
  ui.gGrabBtn:Hide()
  ui.sendBtn:Hide()
  ui.scanBtn:Hide()
  ui.sellFS:SetText("")
  ui.hintFS:SetText("")
  ui.shopTitle:SetText("")
  ui.shopTotal:SetText("")
end

-- Mining card: which veins still give points at your skill and where they are, when to train, and
-- ore in your bags that still gives skill when smelted. No shopping list or profit view.
do
  local RANKS = {  -- cap now -> next rank: learn from skill, character level, cost
    [75] = { name = "Journeyman", at = 50, lvl = 10, cost = "5s", cap = 150 },
    [150] = { name = "Expert", at = 125, lvl = 20, cost = "50s", cap = 225 },
    [225] = { name = "Artisan", at = 200, lvl = 35, cost = "5g", cap = 300 },
  }
  -- Mining trainers of your faction, nearest first (your city's first when we can't measure).
  local function nearest(n)
    local fac, list = faction(), {}
    local city = ns.cityNow()
    local g, pc, wx, wy = ns.geo, nil, nil, nil
    if g then
      local m, x, y = g.playerPos()
      if m then pc, wx, wy = g.worldPos(m, x, y) end
    end
    for i, t in ipairs(D.trainers.mining or {}) do
      if t.fac == fac or t.fac == "both" then
        local d = 1e12 + i
        if city and t.zone == city then d = 1e11 + i end
        if pc and t.x then
          local mid = g.findMap(t.zone)
          if mid then
            local c, ex, ey = g.worldPos(mid, t.x / 100, t.y / 100)
            if c == pc then d = (ex - wx) ^ 2 + (ey - wy) ^ 2 end
          end
        end
        list[#list + 1] = { t = t, d = d }
      end
    end
    table.sort(list, function(a, b) return a.d < b.d end)
    local out = {}
    for i = 1, math.min(n, #list) do out[i] = list[i].t end
    return out
  end

  function ui.renderMining(p, st, v, max)
    local M = D.mining
    local fac = faction()
    ui.tabs[1]:Hide(); ui.tabs[2]:Hide(); ui.routeBtn:Hide(); ui.craftBtn:Hide()
    for _, b in ipairs(ui.cardBtns) do b:Hide() end
    ui.card.tip = nil; ui.toolSig, ui.toolCtx = nil, nil
    ui.legacyFS:SetText(v >= 300 and "Maxed out. Mining doesn't give Legacy points." or "Mining doesn't give Legacy points.")
    ui.card:ClearAllPoints(); ui.card:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, 0); ui.card:Show()
    local lines, btns, after = {}, {}, ""
    local rank = st and RANKS[max]
    if not st then
      ui.accent:SetVertexColor(0.45, 0.70, 1.00)
      ui.cardKicker:SetText("Not learned yet")
      ui.cardTitle:SetText("Learn Mining")
      lines[#lines + 1] = "Any Mining trainer teaches it, and every rank after it. You also need a Mining Pick in your bags, sold by Mining suppliers and trade goods vendors."
      if primaryCount() >= 2 then
        lines[#lines + 1] = " "
        lines[#lines + 1] = "|cffff9a6bYou already have two professions. You'd need to unlearn one first (in your Professions window).|r"
      end
      btns = nearest(2)
    elseif rank and v >= rank.at then
      local lvl = UnitLevel and UnitLevel("player") or 0
      ui.accent:SetVertexColor(unpack(C.train))
      ui.cardKicker:SetText(string.format("Next: train  ·  skill cap %d", max))
      ui.cardTitle:SetText("Train " .. rank.name .. " Mining")
      lines[#lines + 1] = string.format("Raises your cap to %d. Costs %s and needs character level %d.", rank.cap, rank.cost, rank.lvl)
      if lvl < rank.lvl then
        lines[#lines + 1] = string.format("|cffe2858bYou're level %d.|r You can keep mining until %d meanwhile.", lvl, max)
      else
        lines[#lines + 1] = "|cff8e8b9bAny Mining trainer teaches it. Learn the new Smelt recipes there too.|r"
      end
      btns = nearest(2)
    elseif v < 300 then
      local bnd
      for _, b in ipairs(M.bands) do if v >= b.s and v < b.e then bnd = b end end
      bnd = bnd or M.bands[#M.bands]
      ui.accent:SetVertexColor(unpack(C.craft))
      ui.cardKicker:SetText(string.format("Next: mine  ·  skill %d-%d", bnd.s, bnd.e))
      ui.cardTitle:SetText(bnd.ore)
      lines[#lines + 1] = "|cffc39bffWhere:|r " .. (fac == "horde" and bnd.h or bnd.a)
      lines[#lines + 1] = " "
      local shown = 0
      for i = #M.veins, 1, -1 do
        local vn = M.veins[i]
        if v >= vn.o and v < vn.x and shown < 3 then
          shown = shown + 1
          local how, col, upto
          if v < vn.y then how, col, upto = "every time", "7cc47a", vn.y
          elseif v < vn.g then how, col, upto = "usually", "d7b45a", vn.g
          else how, col, upto = "sometimes", "8e8b9b", vn.x end
          lines[#lines + 1] = string.format("%s veins: |cff%sa point %s|r |cff8e8b9buntil %d|r", vn.n, col, how, upto)
        end
      end
      for _, vn in ipairs(M.veins) do
        if vn.o > v and vn.o <= bnd.e then
          lines[#lines + 1] = string.format("|cff8e8b9b%s veins from %d|r", vn.n, vn.o); break
        end
      end
      -- Training notes are left to the training card
      if bnd.note and bnd.note ~= "" and not bnd.note:find("^Learn ") then lines[#lines + 1] = " "; lines[#lines + 1] = "|cff8e8b9b" .. bnd.note .. "|r" end
      -- Ore in your bags that still gives skill when smelted
      local sm = {}
      for _, e in ipairs(M.smelt) do
        if e.to and v >= e.at and v < e.to then
          local n = 0
          if e.ore then n = have(e.ore)
          elseif e.bar == "Bronze Bar" then n = math.min(have("Copper Bar"), have("Tin Bar")) end
          if n > 0 then sm[#sm + 1] = string.format("%d %s (until %d)", n, e.ore or "Copper and Tin Bar pairs", e.to) end
        end
      end
      if #sm > 0 then
        lines[#lines + 1] = " "
        lines[#lines + 1] = "|cffd7b45aSmelt for skill:|r " .. table.concat(sm, ", ") .. " |cff8e8b9b(at a forge)|r"
      end
      if v >= 20 and v < 25 then
        lines[#lines + 1] = " "
        lines[#lines + 1] = "|cffd7b45aLodestone:|r trainers teach it now. 1 Rough Stone and 1 Copper Bar, a melee attack power buff for your camp. |cff8e8b9bGives skill until 25.|r"
      end
      local nr = RANKS[max]
      if nr then after = string.format("Train %s from %d (level %d)", nr.name, nr.at, nr.lvl) end
    else
      ui.accent:SetVertexColor(0.84, 0.71, 0.35)
      ui.cardKicker:SetText("Done")
      ui.cardTitle:SetText("You've reached 300")
      lines[#lines + 1] = "Heavy Thorium veins in Mount Hyjal need 300. They give no more skill, and smelt into Heavy Thorium Bars."
    end
    ui.cardBody:SetText(table.concat(lines, "\n"))
    ui.cardBody:ClearAllPoints()
    ui.cardBody:SetPoint("TOPLEFT", ui.cardTitle, "BOTTOMLEFT", 0, -6)
    local ch = 26 + ui.cardTitle:GetStringHeight() + 6 + ui.cardBody:GetStringHeight() + 12
    for i, t in ipairs(btns) do
      if i > #ui.cardBtns then break end
      local b = ui.cardBtns[i]
      b:SetTrainer(t, (t.area ~= t.zone and (t.area .. ", ") or "") .. t.zone:gsub(" City", "") .. (t.x and string.format("  (%.1f, %.1f)", t.x, t.y) or ""))
      b:ClearAllPoints()
      b:SetPoint("TOPLEFT", ui.card, "TOPLEFT", 14, -ch)
      b:Show()
      ch = ch + 44
    end
    ui.card:SetHeight(ch + 8)
    local y = ch + 16
    ui.resetList()
    ui.layoutPinned(false, false)
    ui.afterFS:SetText(after)
    ui.afterFS:ClearAllPoints()
    ui.afterFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
    if after ~= "" then y = y + ui.afterFS:GetStringHeight() + 14 end
    ui.hintFS:SetText("Mining is leveled by mining veins, so there's no shopping list. The guide's Mining tab has the full table, smelting levels and ore prices.")
    ui.hintFS:ClearAllPoints()
    ui.hintFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
    y = y + ui.hintFS:GetStringHeight() + 8
    ui.body:SetHeight(y + 6)
    ui.cityBtn:SetLabel(ns.cityLabel())
    ui.autoBtn:SetLabel(DB.autoShow and "Auto-open: on" or "Auto-open: off")
  end
end

Render = function()
  ui.relayout()
  if not ui.frame:IsShown() then return end
  local learned = readProfessions()
  if not selected or not BY_ID[selected] then selected = next(learned) or D.profs[1].id end
  local p = BY_ID[selected]
  local st = learned[p.id]
  local v, max = st and st.skill or 0, st and st.max or 0

  ui.layoutIcons(learned, selected)
  for id, b in pairs(ui.icons) do
    local on = (id == selected)
    b.tex:SetDesaturated(not learned[id] and not on)
    b.tex:SetAlpha((learned[id] or on) and 1 or 0.45)
    b:SetBackdropBorderColor(on and C.bar[1] or 0, on and C.bar[2] or 0, on and C.bar[3] or 0, on and 1 or 0)
  end

  -- Header
  ui.nameFS:SetText(p.name)
  if st then
    ui.skillFS:SetText(string.format("%d |cff8e8b9b/ %d|r", v, max))
  else
    ui.skillFS:SetText("|cff8e8b9bNot learned|r")
  end
  ui.barFill:SetWidth(math.max(1, ui.dim.barw * math.min(v, 300) / 300))
  for i, pt in ipairs(LEGACY) do
    if v >= pt then ui.marks[i]:SetVertexColor(0.84, 0.71, 0.35) else ui.marks[i]:SetVertexColor(0.36, 0.35, 0.42) end
  end
  ui.tabs[1]:Show(); ui.tabs[2]:Show()
  if p.gather then ui.renderMining(p, st, v, max); return end
  local pt = nextLegacy(v)
  if not st then ui.legacyFS:SetText("Showing the route from skill 1.")
  elseif p.secondary then ui.legacyFS:SetText(v >= 300 and "Maxed out. " .. p.name .. " doesn't give Legacy points." or (p.name .. " doesn't give Legacy points."))
  elseif pt then ui.legacyFS:SetText(string.format("Next Legacy point at %d · %d to go", pt, pt - v))
  else ui.legacyFS:SetText("All three Legacy points earned.") end

  -- Which view: profit from known recipes (the default once you know the profession), or the
  -- leveling route. A profession you haven't learned opens on the route, which shows where to learn it.
  local view = DB.view or (st and "profit" or "level")
  ui.tabs[1]:SetOn(view == "level"); ui.tabs[2]:SetOn(view == "profit")
  if view == "profit" then
    ui.card:Hide(); ui.craftBtn:Hide(); ui.afterFS:SetText(""); ui.routeBtn:Hide()
    ui.resetList()
    ui.layoutPinned(false, false)
    local y = 2
    if st and PR.top then
      y = PR.top(ui, y, p, Refresh)
    else
      ui.hintFS:SetText("You haven't learned " .. p.name .. ". Once you do, open its window and your recipes' profits show up here.")
    end
    if ui.hintFS:GetText() and ui.hintFS:GetText() ~= "" then
      ui.hintFS:ClearAllPoints()
      ui.hintFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
      y = y + ui.hintFS:GetStringHeight() + 8
    end
    ui.body:SetHeight(y + 6)
    ui.cityBtn:SetLabel(ns.cityLabel())
    ui.autoBtn:SetLabel(DB.autoShow and "Auto-open: on" or "Auto-open: off")
    return
  end
  ui.card.tip = nil
  ui.card:Show()
  -- Two-route professions: a switch above the card
  local top = 0
  if p.routes then
    local i = p.routeIdx or 1
    local nxt = i % #p.routes + 1
    ui.routeBtn:SetLabel("Route: " .. p.routes[i].name .. "  |cff8e8b9b·  switch to " .. p.routes[nxt].name .. "|r")
    ui.routeBtn.tip = p.name .. " has two leveling routes. The steps and shopping list follow the one shown here."
    ui.routeBtn:SetScript("OnClick", function()
      DB.route = DB.route or {}
      DB.route[p.id] = nxt
      ui.applyRoutes()
      Render()
    end)
    ui.routeBtn:ClearAllPoints()
    ui.routeBtn:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, 0)
    ui.routeBtn:Show()
    top = 26
  else
    ui.routeBtn:Hide()
  end
  ui.card:ClearAllPoints()
  ui.card:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -top)

  -- Task ui.card
  for _, b in ipairs(ui.cardBtns) do b:Hide() end
  ui.craftBtn:Hide()
  local showCraft = false
  local tr, due = trainingFor(p, v, st and max or 0)
  local cur, after = currentStep(p, v)
  local bodyLines = {}
  local nBtn = 0
  ui.toolSig, ui.toolCtx = nil, nil
  if not st then
    ui.accent:SetVertexColor(0.45, 0.70, 1.00)
    ui.cardKicker:SetText("Not learned yet")
    ui.cardTitle:SetText("Learn " .. p.name)
    bodyLines[#bodyLines + 1] = "You have not learned this profession. Choose a city to learn and train it in."
    if not p.secondary and primaryCount() >= 2 then
      bodyLines[#bodyLines + 1] = " "
      bodyLines[#bodyLines + 1] = "|cffff9a6bYou already have two professions. You'd need to unlearn one first (in your Professions window).|r"
    end
    for _, city in ipairs(CITYLIST[faction()]) do
      local t = learnTrainer(p.id, city)
      if t then
        local short = city:gsub(" City", "")
        if t.x and nBtn < #ui.cardBtns then
          nBtn = nBtn + 1
          ui.cardBtns[nBtn]:SetTrainer(t, "|cffffd100" .. short .. "|r  ·  " .. t.area .. string.format("  (%.1f, %.1f)", t.x, t.y))
        end
      end
    end
    ui.afterFS:SetText(cur and ("First craft once learned: " .. cur.r .. "  (" .. cur.s .. "-" .. cur.e .. ")") or "")
  elseif tr and st and due and PR.levelBlock(p, v, max) then
    -- Training is due but the character is too low for it.
    local lb = PR.levelBlock(p, v, max)
    local what = splitHead(tr.head):gsub("^Train ", "")
    ui.accent:SetVertexColor(unpack(C.train))
    ui.cardKicker:SetText(string.format("Next: reach level %d", lb.req))
    ui.cardTitle:SetText(string.format("Level %d needed", lb.req))
    local nxt = currentStep(p, v)
    local fb = lb.fallback
    if fb and nxt and nxt.r ~= fb.r then
      bodyLines[#bodyLines + 1] = string.format("|cff8e8b9b%s needs character level %d, and so does %s, the recipe for %d-%d. You're level %d.|r",
        what, lb.req, nxt.r, nxt.s, nxt.e, lb.lvl)
    else
      bodyLines[#bodyLines + 1] = string.format("|cff8e8b9b%s needs character level %d. You're level %d.|r", what, lb.req, lb.lvl)
    end
    if fb then
      bodyLines[#bodyLines + 1] = " "
      bodyLines[#bodyLines + 1] = "Two ways from here:"
      bodyLines[#bodyLines + 1] = string.format("|cffffffffWait for level %d|r: train %s, then follow the guide%s.", lb.req, what,
        (nxt and nxt.r ~= fb.r) and (" (" .. nxt.r .. ")") or "")
      bodyLines[#bodyLines + 1] = string.format("|cffffffffReach %d now|r: keep crafting %s. It still gives skill, but less often near %d, so expect more than %d. Extra materials:", fb.e, fb.r, fb.e, fb.n)
      local mats = {}
      for k, per in pairs(fb.i or {}) do fb.m[k] = per * fb.n end  -- bolts etc. you make yourself
      for k in pairs(fb.m) do mats[#mats + 1] = k end
      table.sort(mats)
      local cost, known = 0, true
      for _, k in ipairs(mats) do
        local h = have(k)
        local mark = (h >= fb.m[k]) and "|TInterface\\RaidFrame\\ReadyCheck-Ready:12:12|t " or "|cff8e8b9b·|r "
        bodyLines[#bodyLines + 1] = string.format("%s%d %s  |cff8e8b9b(%d in bags)|r", mark, fb.m[k], k, h)
        local short = math.max(0, fb.m[k] - h)
        if short > 0 then
          local each = PR.price(k)
          if each then cost = cost + each * short else known = false end
        end
      end
      if cost > 0 then bodyLines[#bodyLines + 1] = "|cff8e8b9bTo buy what you're missing: about " .. money(cost) .. (known and "" or " +") .. "|r" end
      local open = tradeWindowOpen()
      showCraft = true
      ui.craftBtn:SetLabel(open and string.format("Reach %d now: craft %d %s", fb.e, fb.n, fb.r) or string.format("Craft %d %s  (open %s)", fb.n, fb.r, p.name))
      ui.craftBtn.tip = "Crafts " .. fb.r .. " (making any missing materials first). Press again if your skill hasn't reached " .. fb.e .. " yet. Or skip it and wait for level " .. lb.req .. "."
      local full = PR.bagsFull(fb)
      if full then table.insert(bodyLines, 1, "|cffff6b6bYour bags are full. Free a bag slot to keep crafting.|r"); ui.craftBtn:SetLabel("Bags full") end
      if ui.craftBtn.SetUsable then ui.craftBtn:SetUsable(not full) end
    else
      bodyLines[#bodyLines + 1] = " "
      bodyLines[#bodyLines + 1] = string.format("Your skill stays at %d until then. Level up and come back; nothing here is wasted.", v)
    end
    ui.afterFS:SetText(string.format("At level %d: train %s", lb.req, what))
  elseif tr and st and due then
    ui.accent:SetVertexColor(unpack(C.train))
    ui.cardKicker:SetText(tr.kicker or "Next: go train")
    local title, extra = splitHead(tr.head)
    ui.cardTitle:SetText(title)
    local cap = RANK_CAP[tr.rank]
    bodyLines[#bodyLines + 1] = "|cff8e8b9b" .. (extra and (extra .. " · ") or "") .. "raises your cap to " .. (cap or "?") .. "|r"
    local trainers = trainersFor(p.id, tr.rank)
    for _, t in ipairs(trainers) do
      if nBtn >= #ui.cardBtns then break end
      if t.x then
        nBtn = nBtn + 1
        ui.cardBtns[nBtn]:SetTrainer(t, whereOf(t) .. string.format("  (%.1f, %.1f)", t.x, t.y))
      else
        bodyLines[#bodyLines + 1] = " "
        bodyLines[#bodyLines + 1] = t.name .. "  |cff8e8b9b" .. whereOf(t) .. "|r"
      end
    end
    if tr.note ~= "" and not tr.note:find("^No skill above") then
      bodyLines[#bodyLines + 1] = " "
      bodyLines[#bodyLines + 1] = "|cff8e8b9b" .. tr.note .. "|r"
    end
    ui.afterFS:SetText(cur and ("After training: " .. cur.r .. "  (" .. cur.s .. "-" .. cur.e .. ")") or "")
  elseif cur and st and PR.isKnown(p, cur.r) == false then
    -- The step's recipe isn't learned yet: say where to get it before asking for crafts.
    ui.accent:SetVertexColor(unpack(C.train))
    local rem = remainingCrafts(cur, v)
    ui.cardKicker:SetText(string.format("Next: learn the recipe  ·  skill %d-%d", cur.s, cur.e))
    ui.cardTitle:SetText("Learn " .. cur.r)
    if cur.recipe then
      local w, tip, n, pick = recipeWhere(cur)
      bodyLines[#bodyLines + 1] = "|cffc39bffWhere:|r " .. w
      if tip then
        bodyLines[#bodyLines + 1] = string.format("|cff8e8b9bNearest of %d. Hover here for all of them.|r", n)
        ui.card.tipTitle, ui.card.tip = "Sold or taught by", tip
      end
      if pick and pick.x and nBtn < #ui.cardBtns then
        nBtn = nBtn + 1
        ui.cardBtns[nBtn]:SetTrainer({ name = pick.n, zone = pick.z, x = pick.x, y = pick.y },
          pick.p .. string.format("  (%.1f, %.1f)", pick.x, pick.y))
      end
    else
      local cost = PR.trainCost(cur.r)
      bodyLines[#bodyLines + 1] = "Your " .. p.name .. " trainer teaches it" .. (cost and (" for " .. money(cost)) or "") .. "."
      if not cost then bodyLines[#bodyLines + 1] = "|cff8e8b9bThe price shows in the trainer's list.|r" end
      local rank = (max <= 75 and "A") or (max <= 150 and "J") or (max <= 225 and "X") or "R"
      for _, t in ipairs(trainersFor(p.id, rank)) do
        if nBtn >= #ui.cardBtns then break end
        if t.x then
          nBtn = nBtn + 1
          ui.cardBtns[nBtn]:SetTrainer(t, whereOf(t) .. string.format("  (%.1f, %.1f)", t.x, t.y))
        end
      end
    end
    ui.afterFS:SetText(string.format("Then craft: %s x%d  (%d-%d)", cur.r, rem, cur.s, cur.e))
  elseif cur and st and PR.matsPlan(p, cur, v) then
    -- Short on something you make yourself (e.g. bolts for the next crafts): make it first.
    local mp = PR.matsPlan(p, cur, v)
    local src = mp.src
    ui.accent:SetVertexColor(unpack(C.craft))
    ui.cardKicker:SetText("Next: make materials  ·  for " .. cur.r)
    ui.cardTitle:SetText(string.format("%s  |cff8e8b9bx%d|r", mp.r, mp.n))
    bodyLines[#bodyLines + 1] = string.format("|cff8e8b9bThe coming steps need %d %s. You have %d in your bags.|r", mp.need, mp.name, mp.have)
    local mats = {}
    for k in pairs(src.m) do mats[#mats + 1] = k end
    table.sort(mats)
    for _, k in ipairs(mats) do
      local q = scaled(src.m[k], mp.n, src.n)
      local h, inBank = have(k)
      local mark = (h >= q) and "|TInterface\\RaidFrame\\ReadyCheck-Ready:12:12|t " or "|cff8e8b9b·|r "
      local bankTxt = (inBank > 0) and string.format(" · |cffb8c0c6%d in bank|r", inBank) or ""
      bodyLines[#bodyLines + 1] = string.format("%s%d %s  |cff8e8b9b(%d in bags%s|cff8e8b9b)|r", mark, q, k, h, bankTxt)
    end
    local open = tradeWindowOpen()
    showCraft = true
    ui.craftBtn:SetLabel(open and string.format("Craft %d", mp.n) or string.format("Craft %d  (open %s)", mp.n, p.name))
    ui.craftBtn.tip = "Crafts " .. mp.n .. " " .. mp.r .. " for the next steps. These may not give skill any more; that's expected."
    local full = PR.bagsFull(src)
    if full then
      table.insert(bodyLines, 1, "|cffff6b6bYour bags are full. Free a bag slot to keep crafting.|r")
      ui.craftBtn:SetLabel("Bags full")
    end
    if ui.craftBtn.SetUsable then ui.craftBtn:SetUsable(not full) end
    ui.afterFS:SetText(string.format("Then: %s x%d  (%d-%d)", cur.r, remainingCrafts(cur, v), cur.s, cur.e))
  elseif cur then
    ui.accent:SetVertexColor(unpack(C.craft))
    local rem = remainingCrafts(cur, v)
    ui.cardKicker:SetText(string.format("Next: craft  ·  skill %d-%d", cur.s, cur.e))
    ui.cardTitle:SetText(string.format("%s  |cff8e8b9bx%d|r", cur.r, rem))
    local mats = {}
    for k in pairs(cur.m) do mats[#mats + 1] = k end
    table.sort(mats)
    for _, k in ipairs(mats) do
      local q = scaled(cur.m[k], rem, cur.n)
      local h, inBank = have(k)
      local mark = (h >= q) and "|TInterface\\RaidFrame\\ReadyCheck-Ready:12:12|t " or "|cff8e8b9b·|r "
      local bankTxt = (inBank > 0) and string.format(" · |cffb8c0c6%d in bank|r", inBank) or ""
      bodyLines[#bodyLines + 1] = string.format("%s%d %s  |cff8e8b9b(%d in bags%s|cff8e8b9b)|r", mark, q, k, h, bankTxt)
    end
    do
      -- Green when you're close enough, red when not, plain when the window is closed.
      local parts, sig, miss = {}, {}, false
      for _, t in ipairs(toolsFor(p, cur)) do
        local col = (t.met == true and "7cc47a") or (t.met == false and "e2858b") or "e9e7f0"
        parts[#parts + 1] = "|cff" .. col .. t.name .. "|r"
        sig[#sig + 1] = t.name .. tostring(t.met)
        if t.met == false then miss = true end
      end
      if #parts > 0 then
        bodyLines[#bodyLines + 1] = "|cff8e8b9bRequires:|r " .. table.concat(parts, ", ")
          .. (miss and "  |cff8e8b9b(not close enough)|r" or "")
      end
      ui.toolSig, ui.toolCtx = table.concat(sig, ","), { p = p, cur = cur }
    end
    if cur.sell then
      local nm = next(cur.sell)
      if nm then
        local a, vd = PR.sellPrices(nm)
        local function show(c, other) if not c then return "|cff6b6f78?|r" end return (other and c > other) and (money(c) .. " |cffc39bff<|r") or money(c) end
        if a or vd then
          bodyLines[#bodyLines + 1] = "|cff8e8b9bEach " .. nm .. ":|r auction " .. show(a, vd) .. " |cff8e8b9b·|r vendor " .. show(vd, a)
        end
      end
    end
    -- Only say where to get the recipe when we can't tell you already know it.
    if cur.recipe and PR.isKnown(p, cur.r) ~= true then
      local w, tip, n, pick = recipeWhere(cur)
      bodyLines[#bodyLines + 1] = " "; bodyLines[#bodyLines + 1] = "|cffc39bffRecipe:|r " .. w
      if tip then
        bodyLines[#bodyLines + 1] = string.format("|cff8e8b9bNearest of %d. Hover here for all of them.|r", n)
        ui.card.tipTitle, ui.card.tip = "Sold or taught by", tip
      end
      if pick and pick.x and nBtn < #ui.cardBtns then
        nBtn = nBtn + 1
        ui.cardBtns[nBtn]:SetTrainer({ name = pick.n, zone = pick.z, x = pick.x, y = pick.y },
          pick.p .. string.format("  (%.1f, %.1f)", pick.x, pick.y))
      end
    end
    if cur.keep then bodyLines[#bodyLines + 1] = " "; bodyLines[#bodyLines + 1] = "|cffc39bffKeep:|r " .. cur.keep end
    if st then
      local slot = enchantSlot(cur.r)
      local open = tradeWindowOpen()
      showCraft = true
      if slot then
        ui.craftBtn:SetLabel(open and ("Enchant your " .. slot[2]) or ("Enchant your " .. slot[2] .. "  (open Enchanting)"))
        ui.craftBtn.tip = "Casts " .. cur.r .. " on your equipped " .. slot[2] .. ". Press twice per craft: once to enchant, once to confirm \"replace enchant?\". Bind it to a key in Options > Keybindings > AddOns > Legacy Crafting."
      else
        ui.craftBtn:SetLabel(open and string.format("Craft %d", rem) or string.format("Craft %d  (open %s)", rem, p.name))
        ui.craftBtn.tip = "Crafts " .. rem .. " " .. cur.r .. " (the rest of this step). You can also bind it to a key in Options > Keybindings > AddOns > Legacy Crafting."
      end
      local full = PR.bagsFull(cur)
      if full then
        table.insert(bodyLines, 1, "|cffff6b6bYour bags are full. Free a bag slot to keep crafting.|r")
        ui.craftBtn:SetLabel("Bags full")
        ui.craftBtn.tip = "There's no room in your bags for what this makes. Sell, bank or destroy something, then craft."
      end
      if ui.craftBtn.SetUsable then ui.craftBtn:SetUsable(not full) end
    end
    local nextTrain = (tr and st and not due) and (" · train at " .. tr.t) or ""
    ui.afterFS:SetText(after and ("Then: " .. after.r .. "  (" .. after.s .. "-" .. after.e .. ")" .. nextTrain) or "")
  else
    ui.accent:SetVertexColor(0.84, 0.71, 0.35)
    ui.cardKicker:SetText("Done")
    ui.cardTitle:SetText("You've reached 300")
    if st then
      bodyLines[#bodyLines + 1] = "Open the Profit tab to see your most profitable crafts."
    end
    ui.afterFS:SetText("")
  end
  ui.cardBody:SetText(table.concat(bodyLines, "\n"))
  ui.cardBody:ClearAllPoints()
  ui.cardBody:SetPoint("TOPLEFT", ui.cardTitle, "BOTTOMLEFT", 0, -6)
  local ch = 26 + ui.cardTitle:GetStringHeight() + 6 + ui.cardBody:GetStringHeight() + 12
  for i = 1, nBtn do
    local b = ui.cardBtns[i]
    b:ClearAllPoints()
    b:SetPoint("TOPLEFT", ui.card, "TOPLEFT", 14, -ch)
    b:Show()
    ch = ch + 44
  end
  if showCraft then
    ui.craftBtn:ClearAllPoints()
    ui.craftBtn:SetPoint("TOPLEFT", ui.card, "TOPLEFT", 14, -ch)
    ui.craftBtn:Show()
    ch = ch + 34
  end
  ui.card:SetHeight(ch + 8)
  local y = top + ch + 8 + 8
  ui.afterFS:ClearAllPoints()
  ui.afterFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
  if ui.afterFS:GetText() and ui.afterFS:GetText() ~= "" then y = y + ui.afterFS:GetStringHeight() + 14 else y = y + 6 end

  -- Shopping list: auction house items, vendor items, and what you already have
  ui.resetList()
  local items = {}
  if cur then
    local list, b = shoppingList(p, v)
    items = list
    local groups, owned = { {}, {}, {}, {} }, {}
    local gbd = ns.H.gbData()
    local gb = (gbd and gbd.counts) or {}
    local noGuild = not (IsInGuild and IsInGuild())
    for _, it in ipairs(list) do
      if it.buy > 0 then table.insert(groups[it.vendor and 2 or 1], it) end
      it.gtake = math.min(it.buy, gb[it.name] or 0)
      if it.gtake > 0 then table.insert(groups[4], it) end
      if it.take > 0 then table.insert(groups[3], it) end
      if it.buy <= 0 and it.take <= 0 and not it.smelt then owned[#owned + 1] = it.name end
    end
    for _, g in ipairs(groups) do table.sort(g, function(x, z) return x.name < z.name end) end
    table.sort(owned)

    ui.shopTitle:SetText("Shopping list  |cff8e8b9b" .. BAND_NAME[b] .. "|r")
    ui.shopTitle:ClearAllPoints()
    ui.shopTitle:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
    local titleY = y
    y = y + 24
    local grand, grandKnown, missing, n = 0, false, 0, 0
    local LABEL = { "Auction house", "Vendor", "Get from your bank", "In guild bank" }
    for gi, g in ipairs(groups) do
      if #g > 0 or (gi == 4 and noGuild and (#groups[1] + #groups[2]) > 0) then
        local sub, subKnown, subMissing = 0, false, 0
        ui.secBand[gi]:ClearAllPoints()
        ui.secBand[gi]:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
        ui.secBand[gi]:Show()
        ui.secRule[gi]:ClearAllPoints()
        ui.secRule[gi]:SetPoint("TOPLEFT", ui.secBand[gi], "TOPLEFT")
        ui.secRule[gi]:Show()
        ui.secIcon[gi]:ClearAllPoints()
        ui.secIcon[gi]:SetPoint("LEFT", ui.secBand[gi], "LEFT", 10, 0)
        ui.secIcon[gi]:Show()
        ui.secTitle[gi]:ClearAllPoints()
        ui.secTitle[gi]:SetPoint("LEFT", ui.secIcon[gi], "RIGHT", 7, 0)
        ui.secTitle[gi]:SetText(LABEL[gi])
        ui.secTitle[gi]:SetTextColor(unpack(SEC_COLOR[gi]))
        local secY = y + 5
        local folded = ui.foldHeader(gi)
        local nStart = n
        y = y + 30
        for _, it in ipairs(g) do
          n = n + 1
          local r = ui.row(n)
          r.setTwo(false)
          r:ClearAllPoints()
          r:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
          r.setItem(it.name)
          r.qty:SetText(tostring((gi == 3 and it.take) or (gi == 4 and it.gtake) or it.buy))
          r.qty:SetTextColor(unpack(C.text))
          local each = (gi <= 2) and price(it.name) or nil
          if gi == 3 then
            r.cost:SetText("|cff8e8b9bIn bank|r")
          elseif gi == 4 then
            r.cost:SetText("|cff8e8b9bGuild bank|r")
          elseif each then
            sub = sub + each * it.buy; subKnown = true
            r.cost:SetText(money(each * it.buy))
          else
            subMissing = subMissing + 1
            r.cost:SetText("|cff6b6f78?|r")
          end
          r:Show()
          y = y + 18
        end
        if folded then
          for k = nStart + 1, n do ui.row(k):Hide() end
          y = secY - 5 + 30
          ui.secTitle[gi]:SetText(LABEL[gi] .. string.format("  |cff8e8b9b(%d)|r", #g))
        end
        ui.secTotal[gi]:ClearAllPoints()
        ui.secTotal[gi]:SetPoint("TOPRIGHT", ui.body, "TOPLEFT", ui.dim.cw - 8, -secY)
        ui.secTotal[gi]:SetText(subKnown and (money(sub) .. (subMissing > 0 and " +" or "")) or "")
        if gi == 3 then
          ui.secTotal[gi]:SetText("")
          local wants = {}
          for _, it in ipairs(g) do wants[it.name] = it.take end
          local open = isBankOpen()
          ui.grabBtn:ClearAllPoints()
          ui.grabBtn:SetPoint("RIGHT", ui.secBand[gi], "RIGHT", -4, 0)
          ui.grabBtn:SetLabel(moving and "Moving..." or "Grab from bank")
          ui.grabBtn.tip = open and "Moves these items from your bank into your bags (whole stacks)."
            or "Visit a banker, then click this to move these items into your bags."
          ui.grabBtn:SetScript("OnClick", function() grabFromBank(wants, Refresh) end)
          ui.grabBtn:SetUsable(open)
          ui.grabBtn:Show()
        elseif gi == 4 then
          local wants = {}
          for _, it in ipairs(g) do wants[it.name] = it.gtake end
          local open = isGuildBankOpen()
          local age = gbd and gbd.time and (time() - gbd.time) or nil
          local when = not age and "" or age < 3600 and string.format("seen %dm ago", math.floor(age / 60))
            or age < 86400 and string.format("seen %dh ago", math.floor(age / 3600)) or string.format("seen %dd ago", math.floor(age / 86400))
          ui.gGrabBtn:ClearAllPoints()
          ui.gGrabBtn:SetPoint("RIGHT", ui.secBand[gi], "RIGHT", -4, 0)
          ui.gGrabBtn:SetLabel(noGuild and "Not in a guild" or gbMoving and "Taking..." or "Grab from guild bank")
          ui.gGrabBtn.tip = open and "Takes these items from the guild bank into your bags (whole stacks, within your daily withdrawal limits)."
            or ("Open the guild bank, then click this to take these items." .. (when ~= "" and (" Counts " .. when .. ".") or ""))
          ui.gGrabBtn:SetScript("OnClick", function() grabFromGuildBank(wants, Refresh) end)
          ui.gGrabBtn:SetUsable(open and not noGuild)
          if noGuild then ui.gGrabBtn.tip = "This character isn't in a guild." end
          ui.gGrabBtn:Show()
          ui.secTotal[gi]:SetText("")
        end
        grand = grand + sub; grandKnown = grandKnown or subKnown; missing = missing + subMissing
        y = y + 10
      end
    end
    y = ui.drawSmelt(list, y, n); n = ui.lastRow or n
    ui.shopTotal:ClearAllPoints()
    ui.shopTotal:SetPoint("TOPRIGHT", ui.body, "TOPLEFT", ui.dim.cw - 2, -titleY - 2)
    ui.shopTotal:SetText(grandKnown and ("About " .. money(grand) .. (missing > 0 and " +" or "")) or "")

    -- The crafts left over in this range, with what each would bring at the auction house and
    -- at a vendor. The better price is highlighted; the player decides where to sell.
    local sells = PR.sellList(p, v)
    if #sells > 0 then
      table.sort(sells, function(x, z) return x.name < z.name end)
      local back, unknown, anyAH = 0, 0, false
      local gi = 5
      ui.secBand[gi]:ClearAllPoints()
      ui.secBand[gi]:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
      ui.secBand[gi]:Show()
      ui.secRule[gi]:ClearAllPoints()
      ui.secRule[gi]:SetPoint("TOPLEFT", ui.secBand[gi], "TOPLEFT")
      ui.secRule[gi]:Show()
      ui.secIcon[gi]:ClearAllPoints()
      ui.secIcon[gi]:SetPoint("LEFT", ui.secBand[gi], "LEFT", 10, 0)
      ui.secIcon[gi]:Show()
      ui.secTitle[gi]:ClearAllPoints()
      ui.secTitle[gi]:SetPoint("LEFT", ui.secIcon[gi], "RIGHT", 7, 0)
      ui.secTitle[gi]:SetText("Sell what you make")
      ui.secTitle[gi]:SetTextColor(unpack(SEC_COLOR[gi]))
      local sellY = y
      local sellFolded = ui.foldHeader(gi)
      ui.secHit[gi].tip = ui.secHit[gi].tip .. "\n\nAuction prices are after the 5% cut. Listing costs a deposit you lose if it doesn't sell."
      local sellStart = n
      y = y + 30
      n = n + 1
      local h = ui.row(n)
      h.setTwo(true)
      h:EnableMouse(false)
      h:ClearAllPoints()
      h:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
      h.name:SetText(""); h.qty:SetText("")
      h.cost:SetText("|cff8e8b9bAuction|r"); h.cost2:SetText("|cff8e8b9bVendor|r")
      h:Show()
      y = y + 18
      for _, it in ipairs(sells) do
        local a, vd = PR.sellPrices(it.name)
        n = n + 1
        local r = ui.row(n)
        r.setTwo(true)
        r:ClearAllPoints()
        r:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
        r.setItem(it.name)
        r.qty:SetText(tostring(it.qty))
        r.qty:SetTextColor(unpack(C.text))
        local aBest = a and (not vd or a > vd)
        local vBest = vd and (not a or vd > a)
        r.cost:SetText(a and money(a * it.qty) or "|cff6b6f78?|r")
        r.cost2:SetText(vd and money(vd * it.qty) or "|cff6b6f78?|r")
        r.best((aBest and vd) and 1 or (vBest and a) and 2 or nil)
        local tip = { it.name .. " x" .. it.qty }
        tip[#tip + 1] = "Auction (after the 5% cut): " .. (a and (money(a) .. " each") or "not scanned yet")
        tip[#tip + 1] = "Vendor: " .. (vd and (money(vd) .. " each") or "unknown")
        if a and vd and a ~= vd then
          tip[#tip + 1] = string.format("%s more %s for the batch", money(math.abs(a - vd) * it.qty), a > vd and "on the auction house" or "at a vendor")
        end
        r.tip = tip
        local best = (a and vd) and math.max(a, vd) or a or vd
        if best then back = back + best * it.qty else unknown = unknown + 1 end
        if a then anyAH = true end
        r:Show()
        y = y + 18
      end
      y = y + 6
      if sellFolded then
        for k = sellStart + 1, n do ui.row(k):Hide() end
        y = sellY + 30
        ui.secTitle[gi]:SetText(string.format("Sell what you make  |cff8e8b9b(%d)|r", #sells))
      end
      local txt
      if back > 0 then
        local net = grand - back
        txt = "|cff8e8b9bAt the better price for each:|r about " .. money(back) .. (unknown > 0 and " +" or "")
        if grandKnown then
          txt = txt .. "  ·  " .. (net > 0 and ("net cost " .. money(net)) or (GREEN .. "profit " .. money(-net) .. "|r"))
        end

        if not anyAH then txt = txt .. "\n|cff8e8b9bScan prices at the auction house to compare.|r" end
      else
        txt = "|cff8e8b9bScan prices at the auction house to see what your crafts are worth.|r"
      end
      ui.sellFS:ClearAllPoints()
      ui.sellFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
      ui.sellFS:SetText(txt)
      y = y + ui.sellFS:GetStringHeight() + 10
    end
    if #owned > 0 then
      ui.haveFS:ClearAllPoints()
      ui.haveFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
      ui.haveFS:SetText("|TInterface\\RaidFrame\\ReadyCheck-Ready:12:12|t In your bags: " .. table.concat(owned, ", "))
      y = y + ui.haveFS:GetStringHeight() + 10
    end
    if #groups[1] == 0 and #groups[2] == 0 and #groups[3] == 0 then
      ui.hintFS:SetText("You have everything for this range.")
    end
    local listName = "Legacy Crafting: " .. p.name .. " " .. BAND_NAME[b]
    ui.sendBtn:SetLabel("Send list to Auctionator")
    ui.sendBtn:SetScript("OnClick", function() sendToAuctionator(listName, items) end)
    ui.sendBtn.tip = "Makes an Auctionator shopping list of the auction house items, with exact names and amounts."
    local scanItems = {}
    for _, it in ipairs(groups[1]) do scanItems[#scanItems + 1] = { name = it.name, want = it.buy } end
    for _, it in ipairs(sells) do scanItems[#scanItems + 1] = { name = it.name, want = it.qty } end
    local scanning = PR.SCAN.running
    ui.scanBtn:SetLabel(scanning and string.format("Scanning %d of %d...", math.min(PR.SCAN.i, #PR.SCAN.queue), #PR.SCAN.queue)
      or string.format("Scan prices (%d items)", #scanItems))
    ui.scanBtn.tip = "Looks up today's prices for this list and the crafts you'll sell, on your own realm's auction house. Takes a few seconds per item."
    ui.scanBtn:SetScript("OnClick", function() PR.scanStart(scanItems, Refresh, Refresh) end)
    ui.layoutPinned(PR.ahOpen() and #scanItems > 0, hasAuctionator() and #groups[1] > 0)
    if missing > 0 then
      ui.hintFS:SetText(PR.ahOpen() and "? = no price yet. Click Scan prices."
        or "? = no price yet. Scan prices at the auction house" .. (hasAuctionator() and " (or run an Auctionator Full Scan)." or "."))
    end
  end
  if ui.hintFS:GetText() and ui.hintFS:GetText() ~= "" then
    ui.hintFS:ClearAllPoints()
    ui.hintFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
    y = y + ui.hintFS:GetStringHeight() + 8
  end
  ui.body:SetHeight(y + 6)

  -- Footer
  ui.cityBtn:SetLabel(ns.cityLabel())
  ui.autoBtn:SetLabel(DB.autoShow and "Auto-open: on" or "Auto-open: off")
end

local pending
Refresh = function()
  if pending or not frame:IsShown() then return end
  pending = true
  C_Timer.After(0.3, function()
    pending = false
    scanBags()
    Render()
  end)
end

frame:SetScript("OnShow", function() scanBags(); Render() end)

-- Walking up to (or away from) a fire, anvil or forge doesn't fire an event we can rely on, so
-- while the card shows a requirement and the profession window is open, check twice a second.
local toolWatch, toolWait = CreateFrame("Frame"), 0
toolWatch:SetScript("OnUpdate", function(_, elapsed)
  toolWait = toolWait + (elapsed or 0)
  if toolWait < 0.5 then return end
  toolWait = 0
  local ctx = ui.toolCtx
  if not (ctx and frame:IsShown() and tradeWindowOpen()) then return end
  local sig = {}
  local ok, list = pcall(toolsFor, ctx.p, ctx.cur)
  if not ok then return end
  for _, t in ipairs(list) do sig[#sig + 1] = t.name .. tostring(t.met) end
  if table.concat(sig, ",") ~= ui.toolSig then Refresh() end
end)

-- Step alerts: when you craft the route's current recipe and that craft takes your skill to the end
-- of its step, say so once and name the next recipe. Crafting anything else never triggers this.
do
  local lastSkill = {}
  local function spellName(id)
    if C_Spell and C_Spell.GetSpellName then local ok2, n = pcall(C_Spell.GetSpellName, id); if ok2 and n then return n end end
    if GetSpellInfo then local ok2, n = pcall(GetSpellInfo, id); if ok2 then return n end end
  end
  local function announce(text)
    msg(text)
    local shown = false
    if RaidNotice_AddMessage and RaidWarningFrame then
      shown = pcall(RaidNotice_AddMessage, RaidWarningFrame, text, (ChatTypeInfo and ChatTypeInfo["RAID_WARNING"]) or { r = 1, g = 0.82, b = 0 })
    end
    if not shown and UIErrorsFrame then pcall(UIErrorsFrame.AddMessage, UIErrorsFrame, text, 1, 0.82, 0) end
    if PlaySound and SOUNDKIT then pcall(PlaySound, SOUNDKIT.RAID_WARNING or SOUNDKIT.MAP_PING) end
  end
  local function check(name)
    if not DB or DB.stepAlerts == false then return end
    for _, p in ipairs(D.profs) do
      for _, st in ipairs(p.steps) do
        if not st.t and st.r == name then
          local learned = readProfessions()
          local v = learned[p.id] and learned[p.id].skill
          if not v then return end
          local prev = lastSkill[p.id]
          lastSkill[p.id] = v
          if not prev or v <= prev or v >= 300 then return end
          for _, s2 in ipairs(p.steps) do
            if not s2.t and s2.r == name and prev < s2.e and v >= s2.e then
              local nxt = currentStep(p, v)
              -- Something later steps use (e.g. bolts)? Then don't say stop: say how many more to make.
              local need, users = PR.futureNeed(p, name, v)
              if need > 0 then
                local hb, hk = have(name)
                local total = hb + hk
                if total < need then
                  local yield = (s2.prod and s2.prod[name] and s2.n > 0) and (s2.prod[name] / s2.n) or 1
                  announce(string.format("%s: skill step done at %d, but keep crafting. %s need %d and you have %d. Make %d more.",
                    name, v, table.concat(users, " and "), need, total, math.ceil((need - total) / yield)))
                  if Refresh then Refresh() end
                  return
                end
              end
              announce(string.format("%s step done at %d.%s", name, v,
                nxt and (" Next: " .. nxt.r .. ".") or " That's the end of the route."))
              if Refresh then Refresh() end
              return
            end
          end
          return
        end
      end
    end
  end
  local function seed()
    for id, stt in pairs(readProfessions()) do lastSkill[id] = stt.skill end
  end
  local f = CreateFrame("Frame")
  f:RegisterEvent("UNIT_SPELLCAST_SUCCEEDED")
  f:RegisterEvent("TRADE_SKILL_SHOW")
  f:RegisterEvent("PLAYER_ENTERING_WORLD")
  f:SetScript("OnEvent", function(_, event, unit, _, spellID)
    pcall(function()
      if event ~= "UNIT_SPELLCAST_SUCCEEDED" then return seed() end
      if unit ~= "player" or not spellID then return end
      local name = spellName(spellID)
      if not name then return end
      -- the skill-up lands just after the cast; check once it has
      C_Timer.After(0.8, function() pcall(check, name) end)
    end)
  end)
end

-- Helpers for TopCrafts.lua
ns.H = { gbData = gbData, money = money, msg = msg, C = C, openProfession = openProfession, getDB = function() return DB end,
         text = text, backdrop = backdrop,
         Refresh = function() Refresh() end }

local function placeFrame()
  if DB.size then frame:SetSize(DB.size[1], DB.size[2]) end
  frame:ClearAllPoints()
  if DB.pos then
    local point, rel, x, y = unpack(DB.pos)
    frame:SetPoint(point, UIParent, rel, x, y)
  else
    frame:SetPoint("CENTER")
  end
end

local function Toggle()
  if frame:IsShown() then frame:Hide() else placeFrame(); frame:Show() end
end
ns.Toggle = Toggle

------------------------------------------------------------------------
-- Minimap button
------------------------------------------------------------------------

local mm = CreateFrame("Button", "LegacyCraftingMinimapButton", Minimap)
mm:SetSize(31, 31)
mm:SetFrameStrata("MEDIUM")
mm:SetFrameLevel(8)
mm:RegisterForClicks("AnyUp")
mm:RegisterForDrag("LeftButton")
mm:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
local mmIcon = mm:CreateTexture(nil, "BACKGROUND")
mmIcon:SetSize(20, 20)
mmIcon:SetPoint("CENTER", 0, 1)
mmIcon:SetTexture("Interface\\Icons\\Trade_BlackSmithing")
local mmBorder = mm:CreateTexture(nil, "OVERLAY")
mmBorder:SetSize(53, 53)
mmBorder:SetPoint("TOPLEFT")
mmBorder:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")

local function placeMinimap()
  local a = math.rad(DB.minimap.angle or 200)
  local r = (Minimap:GetWidth() / 2) + 6
  mm:ClearAllPoints()
  mm:SetPoint("CENTER", Minimap, "CENTER", math.cos(a) * r, math.sin(a) * r)
  if DB.minimap.hide then mm:Hide() else mm:Show() end
end

mm:SetScript("OnDragStart", function(self)
  self:SetScript("OnUpdate", function()
    local mx, my = Minimap:GetCenter()
    local cx, cy = GetCursorPosition()
    local s = Minimap:GetEffectiveScale()
    local atan2 = math.atan2 or math.atan
    DB.minimap.angle = math.deg(atan2(cy / s - my, cx / s - mx))
    placeMinimap()
  end)
end)
mm:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
mm:SetScript("OnClick", function() Toggle() end)
mm:SetScript("OnEnter", function(self)
  GameTooltip:SetOwner(self, "ANCHOR_LEFT")
  GameTooltip:SetText("Legacy Crafting Companion")
  GameTooltip:AddLine("Click to open. Drag to move.", 1, 1, 1)
  GameTooltip:AddLine("/lc minimap hides this button.", 0.6, 0.6, 0.6)
  GameTooltip:Show()
end)
mm:SetScript("OnLeave", function() GameTooltip:Hide() end)

function LegacyCrafting_OnCompartmentClick() Toggle() end

------------------------------------------------------------------------
-- Events and slash commands
------------------------------------------------------------------------

local ev = CreateFrame("Frame")
ev:RegisterEvent("ADDON_LOADED")
ev:SetScript("OnEvent", function(self, event, arg1)
  if event == "ADDON_LOADED" then
    if arg1 ~= ADDON then return end
    LegacyCraftingDB = LegacyCraftingDB or {}
    DB = LegacyCraftingDB
    DB.ids = DB.ids or {}
    DB.minimap = DB.minimap or { angle = 200 }
    if DB.autoShow == nil then DB.autoShow = true end
    if not DB.cityAuto then DB.city = nil; DB.cityAuto = true end  -- 2.11: switch everyone to automatic city once
    DB.gbank = nil  -- old account-wide guild bank snapshot; now kept per guild in DB.gbanks
    ui.applyRoutes()
    placeMinimap()
    for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "SKILL_LINES_CHANGED", "BAG_UPDATE_DELAYED", "CHAT_MSG_SKILL",
                         "TRADE_SKILL_SHOW", "TRADE_SKILL_CLOSE", "TRADE_SKILL_LIST_UPDATE", "BANKFRAME_OPENED", "BANKFRAME_CLOSED", "PLAYERBANKSLOTS_CHANGED",
                         "GUILDBANKFRAME_OPENED", "GUILDBANKFRAME_CLOSED", "GUILDBANKBAGSLOTS_CHANGED", "PLAYER_GUILD_UPDATE", "ZONE_CHANGED_NEW_AREA", "PLAYER_LEVEL_UP",
                         "PLAYER_INTERACTION_MANAGER_FRAME_SHOW", "PLAYER_INTERACTION_MANAGER_FRAME_HIDE",
                         "AUCTION_HOUSE_SHOW", "AUCTION_HOUSE_CLOSED",
                         "NAME_PLATE_UNIT_ADDED", "UPDATE_MOUSEOVER_UNIT", "PLAYER_TARGET_CHANGED",
                         "GET_ITEM_INFO_RECEIVED" }) do
      pcall(self.RegisterEvent, self, e)
    end
    self:UnregisterEvent("ADDON_LOADED")
  elseif event == "PLAYER_ENTERING_WORLD" then
    if hasAuctionator() and not self.aucHooked and Auctionator.API.v1.RegisterForDBUpdate then
      self.aucHooked = pcall(Auctionator.API.v1.RegisterForDBUpdate, CALLER, Refresh)
    end
    Refresh()
  elseif event == "TRADE_SKILL_SHOW" then
    local p = openProfession()
    if p then selected = p.id end
    if DB.autoShow then
      local host = ProfessionsFrame or TradeSkillFrame
      if host and host:IsShown() then
        frame:ClearAllPoints()
        frame:SetPoint("TOPLEFT", host, "TOPRIGHT", 42, 0)  -- room for the profession tabs on the frame's right edge
        frame.anchored = true
      else
        placeFrame()
      end
      frame:Show()
    end
    Refresh()
  elseif event == "NAME_PLATE_UNIT_ADDED" then
    markIfTarget(arg1)
  elseif event == "UPDATE_MOUSEOVER_UNIT" then
    markIfTarget("mouseover")
  elseif event == "PLAYER_TARGET_CHANGED" then
    markIfTarget("target")
  elseif event == "PLAYER_INTERACTION_MANAGER_FRAME_SHOW" or event == "PLAYER_INTERACTION_MANAGER_FRAME_HIDE" then
    local T = Enum and Enum.PlayerInteractionType
    local shown = (event == "PLAYER_INTERACTION_MANAGER_FRAME_SHOW")
    if T and arg1 == T.GuildBanker then
      gbOpen = shown
      if shown then gbQueryAll() end
    elseif T and arg1 == T.Banker then
      bankOpen = shown
    end
    Refresh()
  elseif event == "GUILDBANKFRAME_OPENED" or event == "GUILDBANKFRAME_CLOSED" then
    gbOpen = (event == "GUILDBANKFRAME_OPENED")
    if gbOpen then gbQueryAll() end
    Refresh()
  elseif event == "PLAYER_GUILD_UPDATE" or event == "ZONE_CHANGED_NEW_AREA" or event == "PLAYER_LEVEL_UP" then
    Refresh()
  elseif event == "GUILDBANKBAGSLOTS_CHANGED" then
    gbRead()
    Refresh()
  elseif event == "BANKFRAME_OPENED" or event == "BANKFRAME_CLOSED" then
    bankOpen = (event == "BANKFRAME_OPENED")
    Refresh()
  elseif event == "TRADE_SKILL_CLOSE" then
    if frame.anchored then frame:Hide(); frame.anchored = nil end
    Refresh()
  else
    Refresh()
  end
end)

------------------------------------------------------------------------
-- Item tooltips: for crafts the guide has you make, say where they sell for more.
-- Shows both prices; the player still decides.
------------------------------------------------------------------------
;(function() -- own function scope: the main chunk is at Lua's 200-local limit
local SELLABLE = {}
for _, p in ipairs(D.profs) do
  local lists = { p.steps }
  if p.routes then for _, r in ipairs(p.routes) do lists[#lists + 1] = r.steps end end
  for _, steps in ipairs(lists) do
    for _, st in ipairs(steps or {}) do
      if st.sell then for nm in pairs(st.sell) do SELLABLE[nm] = true end end
    end
  end
end
-- Match the hovered item by ID first, then by name ignoring capitalization
-- (the game's spelling can differ from ours, e.g. "Double-Stitched").
local BY_ID_SELL, BY_LOWER = {}, {}
for nm in pairs(SELLABLE) do
  BY_LOWER[nm:lower()] = nm
  local id = (D.pids and D.pids[nm]) or (D.ids and D.ids[nm])
  if id then BY_ID_SELL[id] = nm end
end
local function sellName(tt)
  local okI, name, link = pcall(tt.GetItem, tt)
  if not okI then return end
  local id = link and tonumber(link:match("item:(%d+)"))
  return (id and BY_ID_SELL[id]) or (name and (SELLABLE[name] and name or BY_LOWER[name:lower()]))
end

local function addSellLines(tt)
  if not DB or DB.sellTips == false or not tt or not tt.GetItem then return end
  local name = sellName(tt)
  if not name then return end
  local a, vd = sellPrices(name)
  if not a and not vd then return end
  tt:AddLine(" ")
  if a and vd and a ~= vd then
    if a > vd then
      tt:AddLine("Sell on Auction House", 0.76, 0.61, 1.00)
    else
      tt:AddLine("Sell to Vendor", 0.76, 0.61, 1.00)
    end
  else
    tt:AddLine("Legacy Crafting", 0.76, 0.61, 1.00)
  end
  tt:AddDoubleLine("Auction (after 5% cut)", a and money(a) or "|cff8e8b9bnot scanned yet|r", 0.85, 0.85, 0.85, 1, 1, 1)
  tt:AddDoubleLine("Vendor", vd and money(vd) or "|cff8e8b9bunknown|r", 0.85, 0.85, 0.85, 1, 1, 1)
  local listed = PR.scanListed(name)
  if a and listed then tt:AddDoubleLine("Listed at last scan", tostring(listed), 0.62, 0.63, 0.67, 0.62, 0.63, 0.67) end
  tt:Show()
end

if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType and Enum.TooltipDataType.Item then
  TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item, function(tt)
    if tt == GameTooltip or tt == ItemRefTooltip then pcall(addSellLines, tt) end
  end)
else
  for _, tt in ipairs({ GameTooltip, ItemRefTooltip }) do
    if tt and tt.HookScript then pcall(tt.HookScript, tt, "OnTooltipSetItem", function(self) pcall(addSellLines, self) end) end
  end
end

-- Bag tags: a small "AH" or "V" in the corner of crafted items in the default bags, whichever pays
-- more (same rule as the tooltip). Bottom-right, or top-right when the stack count is there.
-- Nothing is shown until both prices are known.
local TAG_AH, TAG_V = { 0.76, 0.61, 1.00 }, { 0.84, 0.71, 0.35 }
local function tagFor(itemID, link)
  local name = itemID and BY_ID_SELL[itemID]
  if not name and link then
    local n = link:match("%[(.-)%]")
    name = n and (SELLABLE[n] and n or BY_LOWER[n:lower()])
  end
  if not name then return nil end
  local a, vd = sellPrices(name)
  if not (a and vd) or a == vd then return nil end
  return a > vd and "AH" or "V"
end
local function tagButton(btn)
  if not btn or not btn.GetID then return end
  local bag = (btn.GetBagID and btn:GetBagID()) or (btn.GetParent and btn:GetParent() and btn:GetParent().GetID and btn:GetParent():GetID())
  local slot = btn:GetID()
  local info = bag and slot and C_Container and C_Container.GetContainerItemInfo and C_Container.GetContainerItemInfo(bag, slot)
  local tag = (DB and DB.bagTags ~= false and info) and tagFor(info.itemID, info.hyperlink) or nil
  if not tag then
    if btn.lcTag then btn.lcTag:Hide() end
    return
  end
  if not btn.lcTag then
    btn.lcTag = btn:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall")
  end
  local fs = btn.lcTag
  fs:ClearAllPoints()
  if (info.stackCount or 1) > 1 then fs:SetPoint("TOPRIGHT", -2, -2) else fs:SetPoint("BOTTOMRIGHT", -2, 2) end
  fs:SetText(tag)
  fs:SetTextColor(unpack(tag == "AH" and TAG_AH or TAG_V))
  fs:Show()
end
local function eachBagButton(fn)
  if ContainerFrameUtil_EnumerateContainerFrames then
    for _, f in ContainerFrameUtil_EnumerateContainerFrames() do
      if f and f.IsShown and f:IsShown() and f.EnumerateValidItems then
        for _, btn in f:EnumerateValidItems() do fn(btn) end
      end
    end
    return
  end
  for i = 1, (NUM_CONTAINER_FRAMES or 13) do
    local f = _G["ContainerFrame" .. i]
    if f and f:IsShown() then
      for j = 1, 36 do local b = _G["ContainerFrame" .. i .. "Item" .. j]; if b then fn(b) end end
    end
  end
end
local pendingTags = false
local function refreshTags()
  if pendingTags then return end
  pendingTags = true
  C_Timer.After(0.1, function()
    pendingTags = false
    eachBagButton(function(b) pcall(tagButton, b) end)
  end)
end
ns.refreshBagTags = refreshTags
local tagEv = CreateFrame("Frame")
for _, e in ipairs({ "BAG_UPDATE_DELAYED", "PLAYER_ENTERING_WORLD", "GET_ITEM_INFO_RECEIVED", "AUCTION_HOUSE_CLOSED" }) do pcall(tagEv.RegisterEvent, tagEv, e) end
tagEv:SetScript("OnEvent", refreshTags)
-- Repaint whenever a bag window opens or redraws
local function hookFrame(f)
  if not f or f.lcTagHooked then return end
  f.lcTagHooked = true
  if f.HookScript then f:HookScript("OnShow", refreshTags) end
  if f.UpdateItems and hooksecurefunc then pcall(hooksecurefunc, f, "UpdateItems", refreshTags) end
end
hookFrame(ContainerFrameCombinedBags)
for i = 1, (NUM_CONTAINER_FRAMES or 13) do hookFrame(_G["ContainerFrame" .. i]) end
end)()

-- /lc export: a plain-text summary of this character (professions, gold, bags, bank, guild bank,
-- known recipes) in a box you can copy, to paste into an AI assistant or share. Addons can't reach
-- the internet or write files while you play, so copy-and-paste is the way to get it out.
;(function() -- own function scope: the main chunk is at Lua's 200-local limit
  local PROF_NAMES = { Alchemy = 1, Blacksmithing = 1, Enchanting = 1, Engineering = 1, Leatherworking = 1, Tailoring = 1,
                       Herbalism = 1, Mining = 1, Skinning = 1, Fishing = 1, Cooking = 1, ["First Aid"] = 1 }
  local function charKey()
    return (UnitName and UnitName("player") or "?") .. "-" .. (GetRealmName and GetRealmName() or "")
  end
  local function charLabel() -- for the text: name plus realm, if the game gives one
    local realm = (GetNormalizedRealmName and GetNormalizedRealmName()) or (GetRealmName and GetRealmName()) or ""
    return (UnitName and UnitName("player") or "?") .. (realm ~= "" and ("-" .. realm) or "")
  end
  local function plainMoney(c)
    c = math.floor(c or 0)
    local g, s, k = math.floor(c / 10000), math.floor((c % 10000) / 100), c % 100
    if g > 0 then return string.format("%dg %ds %dc", g, s, k) end
    if s > 0 then return string.format("%ds %dc", s, k) end
    return k .. "c"
  end
  local function countBags(list)
    local out = {}
    local getSlots = C_Container and C_Container.GetContainerNumSlots
    local getInfo = C_Container and C_Container.GetContainerItemInfo
    if not (getSlots and getInfo) then return out end
    for _, bag in ipairs(list) do
      local ok, n = pcall(getSlots, bag)
      for slot = 1, (ok and n or 0) do
        local okI, info = pcall(getInfo, bag, slot)
        local name = okI and info and info.hyperlink and info.hyperlink:match("%[(.-)%]")
        if name then out[name] = (out[name] or 0) + (info.stackCount or 1) end
      end
    end
    return out
  end
  -- The bank can only be read while it's open: remember it per character each time it's used.
  local function saveBank()
    if not DB then return end
    DB.bankItems = DB.bankItems or {}
    DB.bankItems[charKey()] = { counts = countBags(bankBags()), time = time() }
  end
  -- NPC positions: when a vendor or trainer window opens, compare where you're standing with where the
  -- guide has that NPC. NPCs the guide names but places wrongly (or not at all), and unknown vendors that
  -- sell recipes, are kept for /lc export so the guide's NPC data can be corrected.
  local npcIndex
  local function guideNpc(name)
    if not npcIndex then
      npcIndex = {}
      local data = ns.DATA or {}
      local function scan(steps)
        for _, st in ipairs(steps or {}) do
          for _, f in ipairs({ "a", "h" }) do
            for _, e in ipairs((st.rn and st.rn[f]) or {}) do npcIndex[e.n] = e end
          end
        end
      end
      for _, p in ipairs(data.profs or {}) do
        scan(p.steps)
        for _, rt in ipairs(p.routes or {}) do scan(rt.steps) end
      end
      for _, lst in pairs(data.trainers or {}) do
        for _, t in ipairs(lst) do npcIndex[t.name] = npcIndex[t.name] or { n = t.name, z = t.zone, x = t.x, y = t.y } end
      end
    end
    return npcIndex[name]
  end
  local RECIPE_PREFIX = { "Recipe:", "Pattern:", "Plans:", "Formula:", "Schematic:", "Manual:" }
  local function recipesSold()
    local out = {}
    if not (GetMerchantNumItems and GetMerchantItemInfo) then return out end
    for i = 1, GetMerchantNumItems() do
      local nm = GetMerchantItemInfo(i)
      if nm then
        for _, pre in ipairs(RECIPE_PREFIX) do
          if nm:sub(1, #pre) == pre then out[#out + 1] = nm; break end
        end
      end
    end
    return out
  end
  local npcEv = CreateFrame("Frame")
  for _, e in ipairs({ "MERCHANT_SHOW", "TRAINER_SHOW" }) do pcall(npcEv.RegisterEvent, npcEv, e) end
  npcEv:SetScript("OnEvent", function(_, e)
    if not DB or not UnitName then return end
    local name = UnitName("npc")
    if not name then return end
    local map = C_Map and C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")
    local ok, pos = pcall(C_Map.GetPlayerMapPosition, map, "player")
    if not (map and ok and pos) then return end
    local x, y = pos:GetXY()
    x, y = math.floor(x * 1000 + 0.5) / 10, math.floor(y * 1000 + 0.5) / 10
    local zone = (GetRealZoneText and GetRealZoneText()) or "?"
    local k = guideNpc(name)
    local sold = (e == "MERCHANT_SHOW") and recipesSold() or {}
    if k and k.x and k.z == zone and math.abs(k.x - x) < 3 and math.abs(k.y - y) < 3 then return end
    if not k and #sold == 0 then return end
    local guid = UnitGUID and UnitGUID("npc")
    local id = guid and tonumber((select(6, strsplit("-", guid))))
    DB.npcSeen = DB.npcSeen or {}
    DB.npcSeen[name] = { id = id, zone = zone, x = x, y = y, t = time(), sells = (#sold > 0) and sold or nil,
                         was = k and (k.x and string.format("%s %.1f, %.1f", k.z, k.x, k.y) or (k.z or "?") .. " (no position)") or nil }
  end)

  local ev = CreateFrame("Frame")
  ev:RegisterEvent("BANKFRAME_OPENED")
  ev:RegisterEvent("BANKFRAME_CLOSED")
  ev:RegisterEvent("PLAYERBANKSLOTS_CHANGED")
  local bankShown = false
  ev:SetScript("OnEvent", function(_, e)
    if e == "BANKFRAME_OPENED" then bankShown = true end
    if bankShown then saveBank() end
    if e == "BANKFRAME_CLOSED" then bankShown = false end
  end)

  local function listItems(counts)
    local names = {}
    for nm in pairs(counts or {}) do names[#names + 1] = nm end
    table.sort(names)
    local parts = {}
    for _, nm in ipairs(names) do parts[#parts + 1] = nm .. " x" .. counts[nm] end
    return #parts > 0 and table.concat(parts, ", ") or "(empty)"
  end
  local function ago(t)
    if not t then return "" end
    local d = time() - t
    if d < 3600 then return " (seen " .. math.max(1, math.floor(d / 60)) .. " min ago)" end
    if d < 86400 then return " (seen " .. math.floor(d / 3600) .. " h ago)" end
    return " (seen " .. math.floor(d / 86400) .. " days ago)"
  end
  local function professions()
    local out, seen = {}, {}
    if GetProfessions and GetProfessionInfo then
      local ids = { GetProfessions() }
      for i = 1, 6 do
        local idx = ids[i]
        if idx then
          local ok, name, _, rank, maxRank = pcall(GetProfessionInfo, idx)
          if ok and name and not seen[name] then
            seen[name] = true
            out[#out + 1] = name .. " " .. (rank or 0) .. "/" .. (maxRank or 0)
          end
        end
      end
    end
    -- the skills list too: First Aid and Cooking may only be there
    if GetNumSkillLines and GetSkillLineInfo then
      for i = 1, GetNumSkillLines() do
        local name, isHeader, _, rank, _, _, maxRank = GetSkillLineInfo(i)
        if name and not isHeader and PROF_NAMES[name] and not seen[name] then
          seen[name] = true
          out[#out + 1] = name .. " " .. (rank or 0) .. "/" .. (maxRank or 0)
        end
      end
    end
    return #out > 0 and table.concat(out, ", ") or "none found"
  end

  local function build()
    scanBags()
    local L = {}
    local function add(t) L[#L + 1] = t end
    local level = UnitLevel and UnitLevel("player") or "?"
    local _, class = pcall(UnitClass, "player")
    add("Legacy Crafting Companion export, " .. date("%Y-%m-%d %H:%M"))
    add("Game: WoW Forever. Prices and crafting data: https://legacycraftingguide.com")
    add("Character: " .. charLabel() .. ", level " .. tostring(level) .. (type(class) == "string" and (" " .. class) or ""))
    add("Professions: " .. professions())
    add("Gold: " .. plainMoney(GetMoney and GetMoney() or 0))
    add("")
    add("Bags: " .. listItems(bagCount))
    local bank = DB.bankItems and DB.bankItems[charKey()]
    add("Bank: " .. (bank and (listItems(bank.counts) .. ago(bank.time)) or "(not seen yet: open your bank once)"))
    local gb = ns.H and ns.H.gbData and ns.H.gbData()
    if gb and gb.counts then
      local gname = GetGuildInfo and GetGuildInfo("player") or "guild"
      add("Guild bank (" .. tostring(gname) .. "): " .. listItems(gb.counts) .. ago(gb.time))
    end
    local known = DB.known and DB.known[charKey()]
    if known then
      for pid, set in pairs(known) do
        local names = {}
        for nm in pairs(set) do names[#names + 1] = nm end
        table.sort(names)
        local label = (BY_ID and BY_ID[pid] and BY_ID[pid].name) or pid
        if #names > 0 then add("Known " .. label .. " recipes (" .. #names .. "): " .. table.concat(names, ", ")) end
      end
    else
      add("Known recipes: (open each profession window once so they're saved)")
    end
    if DB.npcSeen and next(DB.npcSeen) then
      add("")
      add("NPC positions to check (new, or not where the guide has them):")
      local names = {}
      for nm in pairs(DB.npcSeen) do names[#names + 1] = nm end
      table.sort(names)
      for _, nm in ipairs(names) do
        local r = DB.npcSeen[nm]
        add(string.format("- %s%s: %s %.1f, %.1f%s%s", nm, r.id and (" [" .. r.id .. "]") or "", r.zone, r.x, r.y,
          r.was and (" (guide: " .. r.was .. ")") or " (not in the guide)",
          r.sells and (" sells " .. table.concat(r.sells, ", ")) or ""))
      end
    end
    return table.concat(L, "\n")
  end

  local box
  local function show()
    if not box then
      box = CreateFrame("Frame", "LegacyCraftingExport", UIParent, "BackdropTemplate")
      box:SetSize(520, 380)
      box:SetPoint("CENTER")
      box:SetFrameStrata("DIALOG")
      box:SetMovable(true); box:EnableMouse(true); box:RegisterForDrag("LeftButton")
      box:SetScript("OnDragStart", box.StartMoving); box:SetScript("OnDragStop", box.StopMovingOrSizing)
      if box.SetBackdrop then
        box:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8", edgeSize = 1 })
        box:SetBackdropColor(0.035, 0.035, 0.043, 0.97)
        box:SetBackdropBorderColor(0.17, 0.17, 0.20, 1)
      end
      local top = box:CreateTexture(nil, "OVERLAY")
      top:SetTexture("Interface\\Buttons\\WHITE8X8"); top:SetVertexColor(0.65, 0.42, 1.00, 0.9); top:SetHeight(2)
      top:SetPoint("TOPLEFT", 1, -1); top:SetPoint("TOPRIGHT", -1, -1)
      local title = box:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
      title:SetPoint("TOPLEFT", 14, -12); title:SetText("Export"); title:SetTextColor(0.91, 0.91, 0.94)
      local hint = box:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      hint:SetPoint("TOPLEFT", 14, -34); hint:SetPoint("RIGHT", -14, 0); hint:SetJustifyH("LEFT")
      hint:SetText("The text is selected: press Ctrl+C to copy it, then paste it into Claude or another assistant and ask away.")
      hint:SetTextColor(0.56, 0.55, 0.61)
      local close = CreateFrame("Button", nil, box, "UIPanelCloseButton")
      close:SetPoint("TOPRIGHT", 2, 2)
      local sf = CreateFrame("ScrollFrame", "LegacyCraftingExportScroll", box, "UIPanelScrollFrameTemplate")
      sf:SetPoint("TOPLEFT", 14, -62); sf:SetPoint("BOTTOMRIGHT", -32, 14)
      local eb = CreateFrame("EditBox", nil, sf)
      eb:SetMultiLine(true); eb:SetAutoFocus(false); eb:SetFontObject(ChatFontNormal or GameFontHighlightSmall)
      eb:SetWidth(460); eb:SetMaxLetters(0)
      eb:SetScript("OnEscapePressed", function() box:Hide() end)
      eb:SetScript("OnTextChanged", function(self, user) if user then self:SetText(box.text or ""); self:HighlightText() end end)
      sf:SetScrollChild(eb)
      box.eb = eb
      tinsert(UISpecialFrames, "LegacyCraftingExport")
    end
    box.text = build()
    box:Show()
    box.eb:SetText(box.text)
    box.eb:SetFocus()
    box.eb:HighlightText()
  end
  ns.export = show
end)()

SLASH_LEGACYCRAFTING1 = "/lc"
SLASH_LEGACYCRAFTING2 = "/legacycrafting"
SlashCmdList.LEGACYCRAFTING = function(input)
  local cmd = (input or ""):lower():match("^%s*(%S*)")
  if cmd == "minimap" then
    DB.minimap.hide = not DB.minimap.hide
    placeMinimap()
    msg(DB.minimap.hide and "Minimap button hidden. Type /lc minimap to bring it back." or "Minimap button shown.")
  elseif cmd == "reset" then
    DB.pos = nil
    DB.size = nil
    frame:SetSize(W, H)
    placeFrame()
    msg("Window size and position reset.")
  elseif cmd == "arrow" then
    if LegacyCraftingArrow:IsShown() then LegacyCraftingArrow:Hide(); msg("Guide arrow hidden.") else msg("Click a 'Guide me to' button to start the arrow.") end
  elseif cmd == "scandebug" then
    PR.SCAN.debug = not PR.SCAN.debug
    msg(PR.SCAN.debug and "Scan debug on: the next price scan prints what the auction house returns." or "Scan debug off.")
  elseif cmd == "export" then
    if ns.export then ns.export() end
  elseif cmd == "version" then
    msg("Legacy Crafting Companion v" .. (ns.version or "?"))
  elseif cmd == "bagtags" or cmd == "tags" then
    DB.bagTags = (DB.bagTags == false)
    if ns.refreshBagTags then ns.refreshBagTags() end
    msg(DB.bagTags and "AH / V tags on bag items are on." or "AH / V tags on bag items are off. Type /lc bagtags to turn them back on.")
  elseif cmd == "tooltip" or cmd == "tooltips" then
    DB.sellTips = (DB.sellTips == false)
    msg(DB.sellTips and "Sell notes on item tooltips are on." or "Sell notes on item tooltips are off. Type /lc tooltip to turn them back on.")
  elseif cmd == "help" then
    msg("/lc opens the window. /lc minimap toggles the minimap button. /lc reset moves the window back to the middle. /lc arrow hides the guide arrow. /lc tooltip turns the sell notes on item tooltips on or off. /lc bagtags turns the AH / V tags on bag items on or off. /lc export gives you a copyable summary of your character, bags, bank and recipes.")
  else
    Toggle()
  end
end
