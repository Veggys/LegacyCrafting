-- Legacy Crafting: in-game companion to the Crafting to 300 Guide.
-- Reads your profession skill and bags, shows the next step, a shopping list
-- and training reminders. It only reads and displays; it never crafts or buys.

local ADDON, ns = ...
local D = ns.DATA

local DB -- saved variables, set on ADDON_LOADED

local GOLD, GREEN, GRAY, RED, WHITE, BLUE = "|cffffd100", "|cff33ff99", "|cff9d9d9d", "|cffff6b6b", "|cffffffff", "|cff7fbfff"
local R = "|r"

local RANKS = { A = 1, J = 2, X = 3, R = 4 }
local CITYLIST = {
  alliance = { "Stormwind City", "Ironforge", "Darnassus" },
  horde = { "Orgrimmar", "Undercity", "Thunder Bluff" },
}
local LEGACY = { 150, 225, 300 }
local BAND_NAME = { "1-150", "150-225", "225-300" }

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

-- Returns { [profId] = { skill = n, max = n } } for learned crafting professions.
local function readProfessions()
  local found = {}
  if GetProfessions and GetProfessionInfo then
    local p1, p2 = GetProfessions()
    for _, idx in ipairs({ p1 or false, p2 or false }) do
      if idx then
        local ok, name, _, rank, maxRank, _, _, skillLine = pcall(GetProfessionInfo, idx)
        if ok then
          local p = (skillLine and BY_LINE[skillLine]) or (name and BY_NAME[name])
          if p then found[p.id] = { skill = rank or 0, max = maxRank or 0 } end
        end
      end
    end
  end
  if not next(found) and GetNumSkillLines and GetSkillLineInfo then
    for i = 1, GetNumSkillLines() do
      local name, isHeader, _, rank, _, _, maxRank = GetSkillLineInfo(i)
      local p = name and not isHeader and BY_NAME[name]
      if p then found[p.id] = { skill = rank or 0, max = maxRank or 0 } end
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

-- Count in bags plus bank (the game remembers bank counts once you've opened it).
local function have(name)
  local n = bagCount[name] or 0
  local getCount = (C_Item and C_Item.GetItemCount) or GetItemCount
  if getCount then
    local ok, c = pcall(getCount, DB.ids[name] or name, true, false, true, true)
    if ok and type(c) == "number" and c > n then n = c end
  end
  return n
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

local function trainersFor(pid, rank)
  local fac, out, inCity = faction(), {}, {}
  for _, t in ipairs(D.trainers[pid] or {}) do
    if t.rank == rank and (t.fac == fac or t.fac == "both") then
      out[#out + 1] = t
      if DB.city and t.zone == DB.city then inCity[#inCity + 1] = t end
    end
  end
  if #inCity > 0 and rank ~= "R" then return inCity end
  return out
end

-- Materials still needed for the rest of the current range.
local function shoppingList(p, v)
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
    end
  end
  table.sort(order)
  local list = {}
  for _, k in ipairs(order) do
    local total = math.max(0, need[k] - (made[k] or 0))
    if total > 0 then
      local h = have(k)
      list[#list + 1] = { name = k, need = total, have = h, buy = math.max(0, total - h), vendor = D.vendor[k] }
    end
  end
  return list, b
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

local function waypoint(t)
  local way = string.format("/way %s %.1f %.1f %s", t.zone, t.x or 0, t.y or 0, t.name)
  if not t.x then
    msg(t.name .. " has no map coordinates (" .. t.area .. ", " .. t.zone .. ").")
    return
  end
  local mapID = findMap(t.zone)
  if mapID and C_Map.SetUserWaypoint and UiMapPoint and UiMapPoint.CreateFromCoordinates then
    local ok = pcall(function()
      C_Map.SetUserWaypoint(UiMapPoint.CreateFromCoordinates(mapID, t.x / 100, t.y / 100))
      if C_SuperTrack and C_SuperTrack.SetSuperTrackedUserWaypoint then
        C_SuperTrack.SetSuperTrackedUserWaypoint(true)
      end
    end)
    if ok then
      msg("Map pin set for " .. t.name .. " (" .. t.zone .. " " .. t.x .. ", " .. t.y .. ").")
      return
    end
  end
  if SlashCmdList and SlashCmdList.TOMTOM_WAY then
    SlashCmdList.TOMTOM_WAY(string.format("%s %.1f %.1f %s", t.zone, t.x, t.y, t.name))
    return
  end
  msg("Couldn't set a map pin. With TomTom installed, type: " .. way)
end

------------------------------------------------------------------------
-- Window
------------------------------------------------------------------------

local W, H = 360, 520
local frame = CreateFrame("Frame", "LegacyCraftingFrame", UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
frame:SetSize(W, H)
frame:SetPoint("CENTER")
frame:SetFrameStrata("MEDIUM")
frame:SetClampedToScreen(true)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:Hide()
if frame.SetBackdrop then
  frame:SetBackdrop({
    bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
    tile = false, edgeSize = 14, insets = { left = 3, right = 3, top = 3, bottom = 3 },
  })
  frame:SetBackdropColor(0.04, 0.07, 0.17, 0.95)
  frame:SetBackdropBorderColor(0.85, 0.65, 0.3, 1)
end
tinsert(UISpecialFrames, "LegacyCraftingFrame") -- Esc closes it

frame:SetScript("OnDragStart", function(self) self.anchored = nil; self:StartMoving() end)
frame:SetScript("OnDragStop", function(self)
  self:StopMovingOrSizing()
  local point, _, rel, x, y = self:GetPoint()
  DB.pos = { point, rel, x, y }
end)

local title = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
title:SetPoint("TOPLEFT", 14, -12)
title:SetText("Legacy Crafting")

local close = CreateFrame("Button", nil, frame, "UIPanelCloseButton")
close:SetPoint("TOPRIGHT", -2, -2)

-- Profession picker: one button per crafting profession
local tabs = {}
local selected -- profession id being shown
local Render -- forward

local function makeButton(parent, w, h, text)
  local b = CreateFrame("Button", nil, parent, "UIPanelButtonTemplate")
  b:SetSize(w, h)
  b:SetText(text)
  local fs = b:GetFontString()
  if fs then fs:SetFontObject("GameFontHighlightSmall") end
  return b
end

for i, p in ipairs(D.profs) do
  local b = makeButton(frame, 108, 20, p.name)
  local col, row = (i - 1) % 3, math.floor((i - 1) / 3)
  b:SetPoint("TOPLEFT", 12 + col * 112, -38 - row * 22)
  b:SetScript("OnClick", function() selected = p.id; Render() end)
  tabs[p.id] = b
end

local scroll = CreateFrame("ScrollFrame", "LegacyCraftingScroll", frame, "UIPanelScrollFrameTemplate")
scroll:SetPoint("TOPLEFT", 12, -88)
scroll:SetPoint("BOTTOMRIGHT", -32, 40)
local child = CreateFrame("Frame", nil, scroll)
child:SetSize(W - 50, 10)
scroll:SetScrollChild(child)

local fsTop = child:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
fsTop:SetPoint("TOPLEFT", 2, 0)
fsTop:SetWidth(W - 54)
fsTop:SetJustifyH("LEFT")
fsTop:SetSpacing(2)

local wayButtons = {}
for i = 1, 4 do
  local b = makeButton(child, W - 70, 20, "")
  b:Hide()
  wayButtons[i] = b
end

local fsBottom = child:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
fsBottom:SetWidth(W - 54)
fsBottom:SetJustifyH("LEFT")
fsBottom:SetSpacing(2)

-- Footer
local cityBtn = makeButton(frame, 120, 20, "City: Any")
cityBtn:SetPoint("BOTTOMLEFT", 12, 12)
local webBtn = makeButton(frame, 96, 20, "Guide link")
webBtn:SetPoint("LEFT", cityBtn, "RIGHT", 6, 0)
local autoBtn = CreateFrame("CheckButton", nil, frame, "UICheckButtonTemplate")
autoBtn:SetSize(22, 22)
autoBtn:SetPoint("LEFT", webBtn, "RIGHT", 8, 0)
local autoLbl = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
autoLbl:SetPoint("LEFT", autoBtn, "RIGHT", 0, 1)
autoLbl:SetText("Auto")
autoBtn:SetScript("OnEnter", function(self)
  GameTooltip:SetOwner(self, "ANCHOR_TOP")
  GameTooltip:SetText("Open with the profession window")
  GameTooltip:Show()
end)
autoBtn:SetScript("OnLeave", function() GameTooltip:Hide() end)
autoBtn:SetScript("OnClick", function(self) DB.autoShow = self:GetChecked() and true or false end)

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

local function line(t, s) t[#t + 1] = s end

Render = function()
  if not frame:IsShown() then return end
  local learned = readProfessions()
  if not selected or not BY_ID[selected] then
    selected = next(learned) or D.profs[1].id
  end
  for id, b in pairs(tabs) do
    local fs = b:GetFontString()
    if fs then
      if id == selected then fs:SetTextColor(1, 0.82, 0)
      elseif learned[id] then fs:SetTextColor(1, 1, 1)
      else fs:SetTextColor(0.55, 0.55, 0.55) end
    end
  end
  cityBtn:SetText("City: " .. ((DB.city or "Any"):gsub(" City", "")))
  autoBtn:SetChecked(DB.autoShow)

  local p = BY_ID[selected]
  local st = learned[p.id]
  local v, max = st and st.skill or 0, st and st.max or 0
  local top, bottom = {}, {}

  line(top, GOLD .. p.name .. R)
  if st then
    local pt = nextLegacy(v)
    line(top, string.format("Skill %s%d%s / %d", WHITE, v, R, max))
    if pt then
      line(top, string.format("Next Legacy point at %s%d%s (%d to go)", GREEN, pt, R, pt - v))
    else
      line(top, GREEN .. "All three Legacy points earned. Nice work!" .. R)
    end
  else
    line(top, GRAY .. "You don't have " .. p.name .. ". Showing the route from skill 1." .. R)
  end
  line(top, " ")

  -- Training
  local tr, due = trainingFor(p, v, st and max or 0)
  local trainers = {}
  if tr and st and due then
    line(top, RED .. "Train now: " .. R .. WHITE .. tr.head .. R)
    if tr.note ~= "" then line(top, GRAY .. tr.note .. R) end
    trainers = trainersFor(p.id, tr.rank)
    for _, t in ipairs(trainers) do
      local where = (t.area ~= t.zone) and (t.area .. ", " .. t.zone) or t.zone
      line(top, string.format("  %s - %s%s", t.name, where, t.x and string.format(" (%.1f, %.1f)", t.x, t.y) or ""))
    end
    line(top, " ")
  elseif tr and st then
    line(top, GRAY .. "Next training at " .. tr.t .. ": " .. tr.head .. R)
    line(top, " ")
  end

  -- Next step
  local cur, after = currentStep(p, v)
  if cur then
    local rem = remainingCrafts(cur, v)
    line(top, GOLD .. "Next step" .. R .. GRAY .. "  (" .. cur.s .. "-" .. cur.e .. ")" .. R)
    line(top, WHITE .. cur.r .. R .. (cur.anvil and GRAY .. "  [anvil]" .. R or ""))
    line(top, string.format("Craft about %s%d%s more", GREEN, rem, R))
    local mats = {}
    for k, q in pairs(cur.m) do mats[#mats + 1] = k end
    table.sort(mats)
    for _, k in ipairs(mats) do
      local q = scaled(cur.m[k], rem, cur.n)
      local h = have(k)
      local col = (h >= q) and GREEN or WHITE
      line(top, string.format("  %s%d %s%s %s(have %d)%s", col, q, k, R, GRAY, h, R))
    end
    if cur.recipe then line(top, BLUE .. "Recipe: " .. R .. cur.recipe) end
    if cur.keep then line(top, BLUE .. "Keep: " .. R .. cur.keep) end
    if after then line(top, GRAY .. "Then: " .. after.r .. " (" .. after.s .. "-" .. after.e .. ")" .. R) end
  else
    line(top, GREEN .. "You've finished the route to 300!" .. R)
  end

  -- Shopping list
  if cur then
    local list, b = shoppingList(p, v)
    line(bottom, " ")
    line(bottom, GOLD .. "Still to get for " .. BAND_NAME[b] .. R)
    if #list == 0 then
      line(bottom, GREEN .. "You have everything for this range." .. R)
    end
    for _, it in ipairs(list) do
      local tag = it.vendor and GRAY .. " (vendor)" .. R or ""
      if it.buy == 0 then
        line(bottom, string.format("  %s%s: have all %d%s%s", GREEN, it.name, it.need, R, tag))
      else
        line(bottom, string.format("  %s%d%s %s%s %s(have %d of %d)%s", WHITE, it.buy, R, it.name, tag, GRAY, it.have, it.need, R))
      end
    end
    line(bottom, " ")
    line(bottom, GRAY .. "Prices and totals are on the website (Guide link). Bank items count once you've opened your bank." .. R)
  end

  fsTop:SetText(table.concat(top, "\n"))
  local y = fsTop:GetStringHeight() + 6
  for i, b in ipairs(wayButtons) do
    local t = trainers[i]
    if t and t.x then
      b:SetText("Map pin: " .. t.name)
      b:SetScript("OnClick", function() waypoint(t) end)
      b:ClearAllPoints()
      b:SetPoint("TOPLEFT", child, "TOPLEFT", 6, -y)
      b:Show()
      y = y + 23
    else
      b:Hide()
    end
  end
  fsBottom:ClearAllPoints()
  fsBottom:SetPoint("TOPLEFT", child, "TOPLEFT", 2, -y)
  fsBottom:SetText(table.concat(bottom, "\n"))
  child:SetHeight(y + fsBottom:GetStringHeight() + 10)
end

local pending
local function Refresh()
  if pending then return end
  pending = true
  C_Timer.After(0.3, function()
    pending = false
    scanBags()
    Render()
  end)
end

frame:SetScript("OnShow", function() scanBags(); Render() end)

local function placeFrame()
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
  GameTooltip:SetText("Legacy Crafting")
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
    placeMinimap()
    for _, e in ipairs({ "PLAYER_ENTERING_WORLD", "SKILL_LINES_CHANGED", "BAG_UPDATE_DELAYED", "CHAT_MSG_SKILL",
                         "TRADE_SKILL_SHOW", "TRADE_SKILL_CLOSE", "TRADE_SKILL_LIST_UPDATE", "BANKFRAME_OPENED" }) do
      pcall(self.RegisterEvent, self, e)
    end
    self:UnregisterEvent("ADDON_LOADED")
  elseif event == "TRADE_SKILL_SHOW" then
    local p = openProfession()
    if p then selected = p.id end
    if DB.autoShow then
      local host = ProfessionsFrame or TradeSkillFrame
      if host and host:IsShown() then
        frame:ClearAllPoints()
        frame:SetPoint("TOPLEFT", host, "TOPRIGHT", 6, 0)
        frame.anchored = true
      else
        placeFrame()
      end
      frame:Show()
    end
    Refresh()
  elseif event == "TRADE_SKILL_CLOSE" then
    if frame.anchored then frame:Hide(); frame.anchored = nil end
  else
    Refresh()
  end
end)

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
    placeFrame()
    msg("Window position reset.")
  elseif cmd == "help" then
    msg("/lc opens the window. /lc minimap toggles the minimap button. /lc reset moves the window back to the middle.")
  else
    Toggle()
  end
end
