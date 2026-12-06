-- Legacy Crafting: most profitable crafts for a finished (300) profession.
-- Reads the recipes you know whenever a profession window opens, then ranks them by
-- profit per craft at current prices (your scans, or Auctionator if installed).
local _, ns = ...
local TC = {}
ns.TC = TC

local TOP_N = 5
local GREEN, ORANGE, DIM = "|cff4dcca6", "|cffff9a6b", "|cff9da1aa"
-- Recipes known to have a cooldown, in case the game only reports one while it's running.
local CD_PATTERNS = { "^Transmute", "^Mooncloth$" }

local function H() return ns.H end
local function PR() return ns.PR end

local function charKey()
  return (UnitName and UnitName("player") or "?") .. "-" .. (GetRealmName and GetRealmName() or "?")
end

local getInfo = (C_Item and C_Item.GetItemInfo) or GetItemInfo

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
  if r.cdEnd and r.cdEnd > time() then return ORANGE .. left(r.cdEnd - time()) .. "|r" end
  return GREEN .. "ready|r"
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

-- Draws the list into the window's body starting at y; returns the new y.
function TC.render(ui, y, p, Refresh)
  local h, P = H(), PR()
  local money = h.money
  local snap = snapshotFor(p)
  if not snap then
    ui.hintFS:SetText("Open your " .. p.name .. " window once so I can read the recipes you know. Your most profitable crafts will show up here.")
    return y
  end
  local all, unpriced = evaluate(snap)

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
  ui.secTitle[gi]:SetText("Top crafts")
  ui.secTitle[gi]:SetTextColor(0.30, 0.80, 0.65)
  y = y + 30

  local n = 0
  local shown = 0
  for _, e in ipairs(all) do
    if shown >= TOP_N or not e.known or e.profit <= 0 then break end
    if shown == 0 then
      n = n + 1
      local hd = ui.row(n)
      hd.setTwo(true)
      hd:EnableMouse(false)
      hd:ClearAllPoints()
      hd:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
      hd.name:SetText(""); hd.qty:SetText("")
      hd.cost:SetText(DIM .. "Profit|r"); hd.cost2:SetText(DIM .. "Sells for|r")
      hd:Show()
      y = y + 18
    end
    shown = shown + 1
    n = n + 1
    local r = ui.row(n)
    r.setTwo(true)
    r:ClearAllPoints()
    r:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 0, -y)
    local cd = cdText(e.r)
    r.name:SetText(e.r.name .. (cd and ("  " .. cd) or ""))
    r.name:SetTextColor(unpack(h.C.text))
    r.qty:SetText("")
    r.cost:SetText(GREEN .. money(e.profit) .. "|r")
    r.cost2:SetText(money(e.each * e.r.n))
    r.tip = tooltipFor(e)
    r:Show()
    y = y + 18
  end
  if shown == 0 then
    ui.sellFS:SetText(DIM .. (#all == 0 and "None of your recipes make something you can sell."
      or (unpriced == #all and "No prices yet. Scan prices at the auction house to rank your recipes."
      or "None of your priced recipes make a profit right now.")) .. "|r")
  end

  -- Cooldowns (transmutes share one)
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
  local lines = {}
  if ui.sellFS:GetText() and ui.sellFS:GetText() ~= "" then lines[1] = ui.sellFS:GetText() end
  if #cds > 0 then
    local parts = {}
    for _, r in ipairs(cds) do parts[#parts + 1] = r.name .. " " .. cdText(r) end
    lines[#lines + 1] = DIM .. "Cooldowns:|r " .. table.concat(parts, DIM .. "  ·  |r")
  end
  local age = time() - (snap.t or time())
  lines[#lines + 1] = DIM .. "Profit is one craft's sale value (the better of auction after the 5% cut, or a vendor) minus materials. Recipes and cooldowns as of when you last opened " .. p.name .. (age > 120 and (" (" .. left(age) .. " ago)") or "") .. "." .. (unpriced > 0 and string.format(" %d recipes still need prices.", unpriced) or "") .. "|r"
  y = y + 4
  ui.sellFS:ClearAllPoints()
  ui.sellFS:SetPoint("TOPLEFT", ui.body, "TOPLEFT", 2, -y)
  ui.sellFS:SetText(table.concat(lines, "\n"))
  y = y + ui.sellFS:GetStringHeight() + 10

  -- Scan every output and every auction-bought material
  local items, seen = {}, {}
  local function add(name, id, want)
    if name and id and not seen[id] then
      seen[id] = true
      items[#items + 1] = { name = name, id = id, want = want }
    end
  end
  local D = ns.DATA
  for _, e in ipairs(all) do
    add(e.r.outName, e.r.out, 3)
    for _, m in ipairs(e.r.mats) do
      if m.name and not (D.vendor and D.vendor[m.name]) then add(m.name, m.id, m.q * 5) end
    end
  end
  local S = P.SCAN
  ui.scanBtn:SetLabel(S.running and string.format("Scanning %d of %d...", math.min(S.i, #S.queue), #S.queue)
    or string.format("Scan prices (%d items)", #items))
  ui.scanBtn.tip = "Looks up today's prices for everything your recipes make and use, on your own auction house. About a second per item."
  ui.scanBtn:SetScript("OnClick", function() P.scanStart(items, Refresh, Refresh) end)
  ui.layoutPinned(P.ahOpen() and #items > 0, false)
  if not P.ahOpen() and unpriced > 0 then
    ui.hintFS:SetText("At the auction house, click Scan prices to price all your recipes.")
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
