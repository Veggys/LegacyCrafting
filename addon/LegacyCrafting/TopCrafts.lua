-- Legacy Crafting: most profitable crafts for a finished (300) profession.
-- Reads the recipes you know whenever a profession window opens, then ranks them by
-- profit per craft at current prices (your scans, or Auctionator if installed).
local _, ns = ...
local TC = {}
ns.TC = TC

local GREEN, ORANGE, DIM, RED = "|cff7cc47a", "|cffff9a6b", "|cff8e8b9b", "|cffe2858b"
-- Recipes known to have a cooldown, in case the game only reports one while it's running.
local CD_PATTERNS = { "^Transmute", "^Mooncloth$" }

local function H() return ns.H end
local function PR() return ns.PR end

local function charKey()
  return (UnitName and UnitName("player") or "?") .. "-" .. (GetRealmName and GetRealmName() or "?")
end

local function getInfo(id)
  local f = (C_Item and C_Item.GetItemInfo) or GetItemInfo
  return f(id)
end

local function itemName(id)
  if not id then return nil end
  local n
  if C_Item and C_Item.GetItemNameByID then
    local ok, r = pcall(C_Item.GetItemNameByID, id)
    if ok then n = r end
  end
  if not n then
    local ok, r = pcall(getInfo, id)
    if ok then n = r end
  end
  if not n and C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID, id) end
  return n
end

-- Binds when picked up, so it can't be sold on the auction house.
local function isBoP(id)
  local ok, _, _, _, _, _, _, _, _, _, _, _, _, _, bind = pcall(getInfo, id)
  return ok and bind == 1
end

local function looksCooldown(name)
  for _, pat in ipairs(CD_PATTERNS) do
    if name:find(pat) then return true end
  end
  return false
end

local function remember(name, id)
  local DB = H().getDB()
  if DB and name and id then DB.ids[name] = id end
end

local function snapStore()
  local DB = H().getDB()
  if not DB then return nil end
  DB.recipes = DB.recipes or {}
  DB.recipes[charKey()] = DB.recipes[charKey()] or {}
  return DB.recipes[charKey()]
end

-- Record every learned recipe in the open profession window: what it makes, its materials, its cooldown.
function TC.snapshot(p)
  if not p then return end
  local T = C_TradeSkillUI
  if not (T and T.GetAllRecipeIDs and T.GetRecipeInfo and T.GetRecipeSchematic) then return end
  local ok, ids = pcall(T.GetAllRecipeIDs)
  if not ok or type(ids) ~= "table" or #ids == 0 then return end
  local now, list = time(), {}
  for _, rid in ipairs(ids) do
    local okI, info = pcall(T.GetRecipeInfo, rid)
    if okI and info and info.learned and info.name then
      local okS, sc = pcall(T.GetRecipeSchematic, rid, false)
      if okS and type(sc) == "table" then
        local r = { id = rid, name = info.name, out = sc.outputItemID, mats = {} }
        local mn = sc.quantityMin or 1
        local mx = sc.quantityMax or mn
        r.n = math.max(1, (mn + mx) / 2)
        for _, slot in ipairs(sc.reagentSlotSchematics or {}) do
          local rg = slot.reagents and slot.reagents[1]
          local q = slot.quantityRequired or 0
          if rg and rg.itemID and q > 0 and slot.required ~= false then
            local nm = itemName(rg.itemID)
            remember(nm, rg.itemID)
            r.mats[#r.mats + 1] = { id = rg.itemID, q = q, name = nm }
          end
        end
        if r.out then
          r.outName = itemName(r.out)
          remember(r.outName, r.out)
        end
        r.hasCD = looksCooldown(info.name)
        local okC, cd, _, _, maxCharges = pcall(T.GetRecipeCooldown, rid)
        if okC then
          if type(cd) == "number" and cd > 0 then r.cdEnd = now + cd; r.hasCD = true end
          if type(maxCharges) == "number" and maxCharges > 0 then r.hasCD = true end
        end
        list[#list + 1] = r
      end
    end
  end
  local store = snapStore()
  if store and #list > 0 then store[p.id] = { t = now, list = list } end
end

local function snapshotFor(p)
  local store = snapStore()
  return store and store[p.id]
end

local function left(sec)
  if sec >= 86400 then return string.format("%dd %dh", math.floor(sec / 86400), math.floor(sec % 86400 / 3600)) end
  if sec >= 3600 then return string.format("%dh %dm", math.floor(sec / 3600), math.floor(sec % 3600 / 60)) end
  return string.format("%dm", math.max(1, math.floor(sec / 60)))
end

local function cdText(r)
  if not r.hasCD then return nil end
  if r.cdEnd and r.cdEnd > time() then return RED .. left(r.cdEnd - time()) .. "|r" end
  return GREEN .. "Ready|r"
end

-- Profit per craft for every sellable recipe.
local function evaluate(snap)
  local P = PR()
  local out, unpriced = {}, 0
  for _, r in ipairs(snap.list) do
    if r.out then
      r.outName = r.outName or itemName(r.out)
      if r.outName and not isBoP(r.out) then
        remember(r.outName, r.out)
        local ahNet, vend = P.sellPrices(r.outName)
        local each = (ahNet and vend) and math.max(ahNet, vend) or ahNet or vend
        local cost, known = 0, true
        for _, m in ipairs(r.mats) do
          m.name = m.name or itemName(m.id)
          local c = m.name and P.price(m.name)
          if c then cost = cost + c * m.q else known = false end
        end
        local e = { r = r, each = each, ahNet = ahNet, vend = vend, cost = cost, known = known and each ~= nil }
        if e.known then e.profit = each * r.n - cost else unpriced = unpriced + 1 end
        out[#out + 1] = e
      end
    end
  end
  table.sort(out, function(a, b)
    if a.known ~= b.known then return a.known end
    if a.known then return a.profit > b.profit end
    return a.r.name < b.r.name
  end)
  return out, unpriced
end

local function tooltipFor(e)
  local h, P, r = H(), PR(), e.r
  local money = h.money
  local t = { r.name }
  t[#t + 1] = string.format("Makes %s %s", (r.n % 1 == 0) and tostring(r.n) or string.format("~%.1f", r.n), r.outName or "?")
  for _, m in ipairs(r.mats) do
    local c = m.name and P.price(m.name)
    t[#t + 1] = string.format("  %d %s: %s", m.q, m.name or ("item " .. m.id), c and money(c * m.q) or "no price")
  end
  t[#t + 1] = "Materials: " .. (e.known and money(e.cost) or "some prices missing")
  local listed = r.outName and P.scanListed(r.outName)
  t[#t + 1] = "Sells for: " .. (e.ahNet and (money(e.ahNet) .. " each at auction, after the 5% cut" .. (listed and string.format(" (%d listed)", listed) or "")) or "no auction price")
  t[#t + 1] = "Vendor: " .. (e.vend and (money(e.vend) .. " each") or "unknown")
  if e.known then t[#t + 1] = (e.profit >= 0 and "Profit per craft: " or "Loss per craft: ") .. money(math.abs(e.profit)) end
  local cd = cdText(r)
  if cd then t[#t + 1] = "Cooldown: " .. cd end
  return t
end

local FRESH = 3600 -- a scan younger than this counts as fresh for "Scan all"

-- Auction items a recipe needs priced: what it makes, and materials not bought from a vendor.
local function scanItemsFor(entries)
  local items, seen = {}, {}
  local D = ns.DATA
  local function add(name, id, want)
    if name and id and not seen[id] then
      seen[id] = true
      items[#items + 1] = { name = name, id = id, want = want }
    end
  end
  for _, e in ipairs(entries) do
    add(e.r.outName, e.r.out, 3)
    for _, mt in ipairs(e.r.mats) do
      if mt.name and not (D.vendor and D.vendor[mt.name]) then add(mt.name, mt.id, mt.q * 5) end
    end
  end
  return items
end

-- Age in seconds of the oldest scanned price a recipe uses (nil if any is missing or not from a scan).
local function priceAge(e)
  local P, oldest = PR(), nil
  for _, it in ipairs(scanItemsFor({ e })) do
    local _, t = P.scanPrice(it.name)
    if not t then return nil end
    oldest = math.min(oldest or t, t)
  end
  return oldest and (time() - oldest) or nil
end

-- One card per recipe, built on demand and reused.
local cards = {}
local function card(i, parent)
  if cards[i] then return cards[i] end
  local h = H()
  local c = CreateFrame("Frame", nil, parent, "BackdropTemplate")
  h.backdrop(c, { 0.110, 0.125, 0.160, 1 }, { 0.20, 0.22, 0.27, 1 })
  c.rule = c:CreateTexture(nil, "ARTWORK")
  c.rule:SetTexture("Interface\\Buttons\\WHITE8X8")
  c.rule:SetPoint("TOPLEFT"); c.rule:SetPoint("BOTTOMLEFT"); c.rule:SetWidth(3)
  c.title = h.text(c, "normal")
  c.title:SetPoint("TOPLEFT", 12, -8)
  c.profit = h.text(c, "normal", nil, "RIGHT")
  c.profit:SetPoint("TOPRIGHT", -10, -8)
  c.line = h.text(c, "small", h.C.text)
  c.cd = h.text(c, "normal", h.C.text)
  c.mats = h.text(c, "small", h.C.dim)
  c:EnableMouse(true)
  c:SetScript("OnEnter", function(self)
    if not self.tip then return end
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    for li, l in ipairs(self.tip) do if li == 1 then GameTooltip:SetText(l) else GameTooltip:AddLine(l, 1, 1, 1) end end
    GameTooltip:Show()
  end)
  c:SetScript("OnLeave", function() GameTooltip:Hide() end)
  cards[i] = c
  return c
end

local STEP = 2500 -- 25 silver
local slider, sliderLabel, sliderBusy
local function buildSlider(parent)
  if slider then return end
  local h = H()
  sliderLabel = h.text(parent, "small", h.C.text)
  slider = CreateFrame("Slider", nil, parent, "BackdropTemplate")
  slider:SetOrientation("HORIZONTAL")
  slider:SetHeight(14)
  h.backdrop(slider, { 0.13, 0.15, 0.19, 1 }, { 0.20, 0.22, 0.27, 1 })
  local thumb = slider:CreateTexture(nil, "OVERLAY")
  thumb:SetTexture("Interface\\Buttons\\WHITE8X8")
  thumb:SetVertexColor(0.65, 0.42, 1.00, 1)
  thumb:SetSize(10, 16)
  slider:SetThumbTexture(thumb)
  slider:SetValueStep(1)
  if slider.SetObeyStepOnDrag then slider:SetObeyStepOnDrag(true) end
  slider:EnableMouseWheel(true)
  slider:SetScript("OnMouseWheel", function(self, d) self:SetValue(self:GetValue() + (d > 0 and 1 or -1)) end)
  slider:SetScript("OnValueChanged", function(self, val)
    if sliderBusy then return end
    local DB = H().getDB()
    DB.minProfit = math.floor(val + 0.5) * STEP
    H().Refresh()
  end)
end

function TC.hide()
  for _, c in ipairs(cards) do c:Hide() end
  if slider then slider:Hide(); sliderLabel:Hide() end
end

-- Draws every sellable recipe as its own card, most profitable first; returns the new y.
function TC.render(ui, y, p, Refresh)
  TC.hide()
  local h, P = H(), PR()
  local money = h.money
  local snap = snapshotFor(p)
  if not snap then
    ui.hintFS:SetText("Open your " .. p.name .. " window once so I can read the recipes you know. Your most profitable crafts will show up here.")
    return y
  end
  local all, unpriced = evaluate(snap)
  local cw = ui.dim.cw

  -- Section header
  local gi = 6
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
  ui.secTitle[gi]:SetText("Your crafts by profit")
  ui.secTitle[gi]:SetTextColor(0.76, 0.61, 1.00)
  ui.secTotal[gi]:ClearAllPoints()
  ui.secTotal[gi]:SetPoint("RIGHT", ui.secBand[gi], "RIGHT", -8, 0)
  ui.secTotal[gi]:SetText(DIM .. "Per craft|r")
  -- The explanation lives in the header's tooltip instead of a paragraph under the list
  local hit = ui.secHit[gi]
  hit.icon:SetTexture("Interface\\FriendsFrame\\InformationIcon")
  hit.icon:ClearAllPoints()
  hit.icon:SetPoint("LEFT", ui.secTitle[gi], "RIGHT", 6, 0)
  local age = time() - (snap.t or time())
  hit.tip = "Profit is what one craft sells for (the better of the auction price after the 5% cut, or a vendor) minus its materials at current prices.\n\nRecipes and cooldowns are read from your " .. p.name .. " window" .. (age > 120 and (", last opened " .. left(age) .. " ago") or "") .. ". Open it again to refresh them."
  hit:SetScript("OnClick", nil)
  hit:Show()
  y = y + 32

  -- Cooldown summary first, so it isn't buried under a long list (transmutes share one)
  local cds, trans = {}, nil
  for _, r in ipairs(snap.list) do
    if r.hasCD then
      if r.name:find("^Transmute") then
        if not trans or (r.cdEnd or 0) > (trans.cdEnd or 0) then trans = { name = "Transmutes", hasCD = true, cdEnd = r.cdEnd } end
      else
        cds[#cds + 1] = r
      end
    end
  end
  if trans then table.insert(cds, 1, trans) end
  if #cds > 0 then
    local parts = {}
    for _, r in ipairs(cds) do parts[#parts + 1] = r.name .. " " .. cdText(r) end
    ui.haveFS:ClearAllPoints()
    ui.haveFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
    ui.haveFS:SetText(DIM .. "Cooldowns:|r " .. table.concat(parts, DIM .. "  ·  |r"))
    y = y + ui.haveFS:GetStringHeight() + 8
  end

  -- Minimum profit slider, in 25s steps, up to the best recipe's profit (max 50g)
  local DB = h.getDB()
  local best = 0
  for _, e in ipairs(all) do if e.known and e.profit > best then best = e.profit end end
  local steps = math.max(4, math.min(200, math.ceil(best / STEP)))
  local minP = math.min(DB.minProfit or 0, steps * STEP)
  buildSlider(ui.body)
  sliderLabel:ClearAllPoints()
  sliderLabel:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
  sliderLabel:SetWidth(cw - 4)
  sliderBusy = true
  slider:SetMinMaxValues(0, steps)
  slider:SetValue(minP / STEP)
  sliderBusy = false
  local list = {}
  for _, e in ipairs(all) do
    if minP <= 0 or (e.known and e.profit >= minP) then list[#list + 1] = e end
  end
  sliderLabel:SetText((minP > 0 and ("Only profit of at least " .. money(minP)) or "Showing every recipe (drag to hide low profits)")
    .. DIM .. string.format("   %d of %d|r", #list, #all))
  sliderLabel:Show()
  y = y + sliderLabel:GetStringHeight() + 6
  slider:ClearAllPoints()
  slider:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 6, -y)
  slider:SetWidth(cw - 12)
  slider:Show()
  y = y + 24

  for i, e in ipairs(list) do
    local c = card(i, ui.body)
    local r = e.r
    c:SetWidth(cw)
    c.title:SetWidth(cw - 110)
    local _, hex = ns.itemLook and ns.itemLook(r.name)
    c.title:SetText((hex or "") .. r.name .. (hex and "|r" or ""))
    local color
    if not e.known then
      color = { 0.45, 0.47, 0.52 }
      c.profit:SetText(DIM .. "no price|r")
    elseif e.profit > 0 then
      color = { 0.49, 0.77, 0.48 }
      c.profit:SetText(GREEN .. "+" .. money(e.profit) .. "|r")
    else
      color = { 0.89, 0.52, 0.55 }
      c.profit:SetText("|cffe2858b-" .. money(-e.profit) .. "|r")
    end
    c.rule:SetVertexColor(color[1], color[2], color[3], 1)
    local bits = {}
    if e.each then bits[#bits + 1] = "Sells " .. money(e.each * r.n) .. ((e.ahNet and e.vend and e.vend > e.ahNet) and DIM .. " (vendor)|r" or "") end
    bits[#bits + 1] = "Materials " .. (e.known and money(e.cost) or (DIM .. "?|r"))
    local listed = r.outName and P.scanListed(r.outName)
    if listed and listed <= 2 then bits[#bits + 1] = ORANGE .. listed .. " listed|r" end
    local age = e.known and priceAge(e)
    if age then bits[#bits + 1] = (age > FRESH and ORANGE or DIM) .. "Prices " .. (age < 120 and "just now" or (left(age) .. " old")) .. "|r" end
    c.line:SetWidth(cw - 22)
    c.line:ClearAllPoints()
    c.line:SetPoint("TOPLEFT", c.title, "BOTTOMLEFT", 0, -3)
    c.line:SetText(table.concat(bits, DIM .. "  ·  |r"))
    local m = {}
    for _, mt in ipairs(r.mats) do
      local priced = mt.name and P.price(mt.name)
      m[#m + 1] = mt.q .. " " .. (mt.name or "?") .. (priced and "" or " (?)")
    end
    local made = (r.n ~= 1) and (string.format("Makes %s. ", (r.n % 1 == 0) and tostring(r.n) or string.format("~%.1f", r.n))) or ""
    local cd = cdText(r)
    local cdH = 0
    c.cd:SetWidth(cw - 22)
    c.cd:ClearAllPoints()
    c.cd:SetPoint("TOPLEFT", c.line, "BOTTOMLEFT", 0, -3)
    if cd then
      local onCD = r.cdEnd and r.cdEnd > time()
      c.cd:SetText(onCD and (RED .. "On cooldown: " .. left(r.cdEnd - time()) .. "|r") or (GREEN .. "Cooldown ready|r"))
      c.cd:Show()
      cdH = c.cd:GetStringHeight() + 3
    else
      c.cd:SetText("")
      c.cd:Hide()
    end
    c.mats:SetWidth(cw - 22)
    c.mats:ClearAllPoints()
    c.mats:SetPoint("TOPLEFT", c.line, "BOTTOMLEFT", 0, -2 - cdH)
    c.mats:SetText(made .. table.concat(m, ", "))
    local ch = 8 + c.title:GetStringHeight() + 3 + c.line:GetStringHeight() + cdH + 2 + c.mats:GetStringHeight() + 9
    c:SetHeight(ch)
    c:ClearAllPoints()
    c:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
    c.tip = tooltipFor(e)
    c:Show()
    y = y + ch + 6
  end
  if #list == 0 then
    ui.sellFS:ClearAllPoints()
    ui.sellFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
    ui.sellFS:SetText(DIM .. (#all == 0 and "None of your recipes make something you can sell." or "Nothing makes that much right now. Drag the slider left.") .. "|r")
    y = y + ui.sellFS:GetStringHeight() + 10
  end

  -- Two scans: just the recipes on screen, or everything (skipping prices scanned in the last hour,
  -- so a repeat "Scan all" is quick and recipes that start making money still get found).
  local shownItems = scanItemsFor(list)
  local allItems = scanItemsFor(all)
  local stale = {}
  for _, it in ipairs(allItems) do
    local _, t = P.scanPrice(it.name)
    if not t or time() - t > FRESH then stale[#stale + 1] = it end
  end
  local allQueue = #stale > 0 and stale or allItems
  local S = P.SCAN
  local both = #shownItems < #allItems
  if S.running then
    ui.scanBtn:SetLabel(string.format("Scanning %d of %d...", math.min(S.i, #S.queue), #S.queue))
  else
    ui.scanBtn:SetLabel(#stale > 0 and string.format("Scan all (%d)", #stale) or string.format("Rescan all (%d)", #allItems))
  end
  ui.scanBtn.tip = #stale > 0 and string.format("Scans every recipe's prices: %d items with no price or one older than an hour. About a second per item.", #stale)
    or "Every price is under an hour old. This rescans all of them anyway. About a second per item."
  ui.scanBtn:SetScript("OnClick", function() P.scanStart(allQueue, Refresh, Refresh) end)
  ui.sendBtn:SetLabel(string.format("Scan shown (%d)", #shownItems))
  ui.sendBtn.tip = "Scans only the recipes shown above (after the slider). Quick way to refresh the ones you care about."
  ui.sendBtn:SetScript("OnClick", function() P.scanStart(shownItems, Refresh, Refresh) end)
  local atAH = P.ahOpen() and #allItems > 0
  ui.layoutPinned(atAH, atAH and both and not S.running and #shownItems > 0)

  if unpriced > 0 then
    ui.hintFS:SetText(string.format("%d recipes still need prices%s.", unpriced, P.ahOpen() and ". Scan all finds them" or ". Scan at the auction house to rank them"))
  end
  return y
end

-- Keep the snapshot fresh while a profession window is open (also catches cooldowns after crafting).
local ev = CreateFrame("Frame")
local pending = false
for _, e in ipairs({ "TRADE_SKILL_SHOW", "TRADE_SKILL_LIST_UPDATE" }) do pcall(ev.RegisterEvent, ev, e) end
ev:SetScript("OnEvent", function()
  if pending then return end
  pending = true
  C_Timer.After(1, function()
    pending = false
    local h = H()
    if not h then return end
    local ok = pcall(TC.snapshot, h.openProfession())
    if ok then h.Refresh() end
  end)
end)

ns.PR.top = TC.render
ns.PR.topHide = TC.hide
