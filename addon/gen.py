import sys as _sys
_sys.path.insert(0,'/home/claude/build')
import sellplan
import redesign as RD
import json as _jids
ITEM_IDS = _jids.load(open('/home/claude/build/item_ids.json'))
import os as _os
import re, html
old = open('/home/claude/build/old.html').read()

def between(a, b, start=0):
    i = old.index(a, start); j = old.index(b, i) + len(b)
    return old[i:j]

head = old[:old.index('<header class="band hero">')]
head = re.sub(r'https://fonts.googleapis.com/css2\?[^"]+', RD.FONTS.replace('&','&amp;'), head, count=1)
head = head.replace('<meta name="theme-color"', '<meta name="x-old-theme"')
head = head.replace('</head>', '<meta name="theme-color" content="#0e1211">\n</head>', 1) if '</head>' in head else head
svg = open('/home/claude/build/forge.svg').read().strip()
tab_css = between('<style>\n.tabs{', '</style>')
table_css = between('<style>\ntable{', '</style>')
sec_css = between('<style>\n.sec-head{', '</style>')
macro_css = between('<style>\n#ench-macros{', '</style>')
stack_js = ''  # already in head

def money(c):
    g, r = divmod(round(c), 10000); s_, cp = divmod(r, 100)
    if g: return f"{g}g {s_:02d}s"
    if r >= 100: return f"{round(r/100)}s"
    return f"{cp}c"

def money_round(c):
    g, r = divmod(round(c), 10000); s_ = round(r / 100)
    if s_ == 100: g, s_ = g + 1, 0
    return f"{g}g {s_:02d}s" if g else f"{s_}s"

E = html.escape

# ---------- data ----------
P = {  # copper each, US Normal Alliance, Dec 3 2026 (vendor items approximate)
 'Peacebloom':72,'Silverleaf':27,'Mageroyal':44,'Earthroot':70,'Briarthorn':175,'Stranglekelp':175,'Firefin Snapper':30,'Empty Vial':4,
 'Strange Dust':100,'Lesser Magic Essence':148,'Silver Rod':829,'Shadowgem':673,'Mote of Magic':10,'Copper Rod':124,
 'Rough Stone':6,'Coarse Stone':100,'Heavy Stone':379,'Copper Bar':110,'Bronze Bar':188,'Silver Bar':675,'Iron Bar':325,'Moss Agate':925,
 'Linen Cloth':19,'Wool Cloth':130,'Silk Cloth':200,'Mageweave Cloth':595,'Heavy Leather':240,
 'Ruined Leather Scraps':16,'Light Leather':39,'Medium Leather':88,'Light Hide':100,'Medium Hide':447,'Heavy Hide':1199,
 'Salt':50,'Coarse Thread':10,'Fine Thread':100,'Gray Dye':35,'Blue Dye':50,'Green Dye':100,'Weak Flux':95,
}
# 150-300 materials. Alliance market prices Dec 4 2026 (outof.games / wow.gg); EST = not found, estimated
P2 = {'Kingsblood':90,'Liferoot':220,'Black Vitriol':2000,'Purple Lotus':489,'Firebloom':949,'Blindweed':1143,"Khadgar's Whisker":569,
 'Stonescale Eel':1000,'Sungrass':1759,'Golden Rod':3000,'Iridescent Pearl':5000,'Greater Astral Essence':1500,'Soul Dust':399,'Vision Dust':942,
 'Truesilver Rod':5000,'Black Pearl':10000,'Greater Mystic Essence':3000,'Dream Dust':2450,'Illusion Dust':5000,'Greater Eternal Essence':15000,
 'Small Brilliant Shard':97500,'Large Brilliant Shard':60000,'Arcanite Rod':300000,'Golden Pearl':50000,'Solid Stone':193,'Steel Bar':850,
 'Mithril Bar':1068,'Dense Stone':266,'Thorium Bar':2199,'Runecloth':769,'Thick Leather':622,'Iron Buckle':500,'Rugged Leather':1400,
 'Citrine':2500,'Aquamarine':2500,'Star Ruby':8599,'Ironweb Spider Silk':3000,
 # vendor (Classic vendor prices, approximate)
 'Leaded Vial':40,'Crystal Vial':200,'Maple Seed':72,'Stranglethorn Seed':160,'Silken Thread':450,'Heavy Silken Thread':1000,'Rune Thread':500,'Red Dye':50,'Black Dye':250}
P.update(P2)
# Cooking and First Aid (placeholders until the Blizzard price job has them)
P.update({'Bruiseweed':85,'Raw Brilliant Smallfish':40,'Raw Longjaw Mud Snapper':40,'Raw Bristle Whisker Catfish':60,'Raw Mithril Head Trout':120,
 'Raw Spotted Yellowtail':300,'Large Raw Mightfish':4000,'Stringy Wolf Meat':20,'Coyote Meat':40,'Crawler Meat':60,'Big Bear Meat':150,
 'Tangy Clam Meat':200,'Raptor Flesh':350,'Goldthorn':300,'White Spider Meat':190,'Giant Egg':500,'Zesty Clam Meat':300,
 'Mild Spices':2,'Hot Spices':40,'Soothing Spices':160,'Refreshing Spring Water':5,'Alterac Swiss':400})
EST = {'Golden Rod'}
HORDE_KNOWN = {'Thorium Bar':1798,'Rugged Leather':1344,'Star Ruby':9000,'Purple Lotus':663,'Firebloom':1014,"Khadgar's Whisker":396,'Solid Stone':211,
 'Steel Bar':848,'Kingsblood':90,'Liferoot':220,'Dream Dust':2420}
VENDOR_ITEMS = {'Empty Vial','Mote of Magic','Copper Rod','Weak Flux','Fine Thread','Salt','Coarse Thread','Gray Dye','Green Dye','Blue Dye',
 'Leaded Vial','Crystal Vial','Maple Seed','Stranglethorn Seed','Silken Thread','Heavy Silken Thread','Rune Thread','Red Dye','Black Dye',
 'Mild Spices','Hot Spices','Soothing Spices','Refreshing Spring Water','Alterac Swiss'}

import json as _j, re as _re
_cur = _re.search(r'<script type="application/json" id="prices">(.*?)</script>', open('/home/claude/legacycrafting/index.html').read(), _re.S)
CUR = _j.loads(_cur.group(1)) if _cur else None
P0 = dict(P)
if CUR: P.update(CUR['auction'])
# What vendors actually charge, from Blizzard's item data (the price job fills this in)
if CUR: P.update({k: v for k, v in CUR.get('vendorBuy', {}).items() if k in VENDOR_ITEMS})
# Real US Normal prices found Dec 4 2026 for items that were estimates (outof.games, bootybaybroker, forevergold.dad, ahledger, gold-forever)
FIX_A = {'Illusion Dust':2468,'Greater Eternal Essence':36095,'Large Brilliant Shard':29899,'Arcanite Rod':1079999,'Golden Pearl':13310,'Black Pearl':1659,
 'Small Brilliant Shard':6208,'Stonescale Eel':165,'Ironweb Spider Silk':9674,'Black Vitriol':1037,'Iridescent Pearl':989,'Greater Astral Essence':2137,
 'Truesilver Rod':3500,'Greater Mystic Essence':2449,'Iron Buckle':200,'Citrine':3009,'Aquamarine':3293,'Golden Rod':1800}
FIX_H = {'Illusion Dust':2327,'Greater Eternal Essence':38081,'Large Brilliant Shard':30095,'Arcanite Rod':1179868,'Small Brilliant Shard':7089,'Stonescale Eel':181,
 'Ironweb Spider Silk':9789,'Black Vitriol':1060,'Iridescent Pearl':1194,'Truesilver Rod':2889,'Greater Mystic Essence':2588,'Iron Buckle':195,'Citrine':1100,'Aquamarine':2011}
_CE = set((CUR or {}).get('estimates', list(FIX_A)))
_CH = set((CUR or {}).get('hordePending', list(FIX_H)))
FIX_A = {k:v for k,v in FIX_A.items() if k in _CE}
FIX_H = {k:v for k,v in FIX_H.items() if k in _CH}
P.update(FIX_A)
profs = []

profs.append(dict(
 id='alchemy', name='Alchemy', route='Main path',
 ah=[('Briarthorn',60),('Peacebloom',83),('Earthroot',46),('Mageroyal',55),('Stranglekelp',10),('Silverleaf',55),('Firefin Snapper',40)],
 ah_note='Firefin Snapper is a fish. Buy it or catch it in coastal zones. Mageroyal and Stranglekelp have the thinnest price data, so check your auction house.',
 vendor=[('Empty Vial',155)],
 vendor_note='Sold by Alchemy Supply and Trade Supply vendors.',
 steps=[
  ('1–11','Elixir of Minor Force','10','10 Silverleaf, 10 Empty Vial'),
  ('11–56','Elixir of Minor Defense','45','45 Silverleaf, 45 Peacebloom, 45 Empty Vial'),
  ('56–70','Minor Mana Potion','15','15 Mageroyal, 15 Peacebloom, 15 Empty Vial'),
  ('70–75','Elixir of Minor Fortitude','~5','10 Earthroot, 5 Peacebloom, 5 Empty Vial'),
  ('T','75','<b>Train Journeyman Alchemy</b> (5s, level 10+): Lilyssia Nightbreeze (Stormwind) or Tally Berryfizz (Ironforge). No skill above 75 until you do.'),
  ('75–90','Elixir of Minor Fortitude','~18','36 Earthroot, 18 Peacebloom, 18 Empty Vial'),
  ('90–120','Elixir of Wisdom','30','30 Mageroyal, 60 Briarthorn, 30 Empty Vial'),
  ('120–130','Lesser Mana Potion','10','10 Mageroyal, 10 Stranglekelp, 10 Empty Vial'),
  ('130–150','Fire Oil','20','40 Firefin Snapper, 20 Empty Vial'),
  ('T','150',''),
  ('150–166','Elixir of Fire Power','16','32 Fire Oil, 16 Kingsblood, 16 Leaded Vial'),
  ('166–195','Mana Potion','35','35 Stranglekelp, 35 Kingsblood, 35 Leaded Vial'),
  ('195–225','Nature Protection Potion','36','36 Liferoot, 36 Stranglekelp, 36 Leaded Vial'),
  ('T','225',''),
  ('225–234','Nature Protection Potion','31','31 Liferoot, 31 Stranglekelp, 31 Leaded Vial'),
  ('234–235',"Philosopher's Stone",'1','4 Iron Bar, 1 Black Vitriol, 4 Purple Lotus, 4 Firebloom'),
  ('235–250','Elixir of Greater Intellect','15',"15 Blindweed, 15 Khadgar's Whisker, 15 Crystal Vial"),
  ('250–260','Stonescale Oil','47','47 Stonescale Eel, 47 Leaded Vial'),
  ('260–265','Elixir of Greater Intellect','12',"12 Blindweed, 12 Khadgar's Whisker, 12 Crystal Vial"),
  ('265–300','Elixir of Superior Defense','44','88 Stonescale Oil (47 from 250–260, make 41 more from 41 Stonescale Eel and 41 Leaded Vial), 44 Sungrass, 44 Crystal Vial',
   {'Stonescale Eel':41,'Leaded Vial':41,'Sungrass':44,'Crystal Vial':44}),
 ],
 head=('Steps','Recipe','Crafts','Materials'),
 tips=[],
))

profs.append(dict(
 id='enchanting', name='Enchanting', route='Strange Dust route',
 ah=[('Strange Dust',259),('Lesser Magic Essence',4),('Silver Rod',1),('Shadowgem',1)],
 ah_note='Buy about 25 extra Strange Dust (~25s) for 1–150. Crafts stop giving a point every time once a recipe turns yellow. The Runed Arcanite Rod at 299 is over half the 225–300 cost.',
 vendor=[('Mote of Magic',20),('Copper Rod',1)],
 vendor_note='Enchanting Supply vendor next to the trainer in each capital. Don\'t make Motes from Strange Dust. The vendor\'s 10c is far cheaper.',
 box=('Gear you\'ll enchant','Enchanting levels by putting enchants on real gear. You can enchant the same piece over and over, since each new enchant replaces the last. Bring one cheap piece for each slot: <b>bracers, chest, cloak and boots</b> to 225, then <b>gloves and a shield</b> for 225–300. Wear them while you level, because the macros enchant whatever is equipped.'),
 steps=[
  ('1–2','Runed Copper Rod','1','Crafted from the window'),
  ('2–21','Enchant Bracer - Inferior Stamina','19','Bracers (9)'),
  ('21–75','Enchant Chest - Inferior Stamina','~54','Chest (5)'),
  ('T','75','<b>Train Journeyman Enchanting</b> (5s, level 10+): Lucan Cordell (Stormwind), Gimble Thistlefuzz (Ironforge) or Taladan (Darnassus). No skill above 75 until you do.'),
  ('75–85','Enchant Chest - Inferior Stamina','~16','Chest (5)'),
  ('85–100','Enchant Bracer - Minor Stamina','15','Bracers (9)'),
  ('100–109','Enchant Cloak - Minor Protection','9','Cloak (15)'),
  ('109–110','Runed Silver Rod','1','Crafted from the window'),
  ('110–130','Enchant Cloak - Minor Protection','~29','Cloak (15)'),
  ('130–150','Enchant Boots - Minor Stamina','20','Boots (8)'),
  ('T','150',''),
  ('150–151','Runed Golden Rod','1','Crafted from the window'),
  ('151–165','Minor Mana Oil','16','Crafted from the window'),
  ('165–200','Enchant Boots - Lesser Agility','44','Boots (8)'),
  ('200–201','Runed Truesilver Rod','1','Crafted from the window'),
  ('201–220','Lesser Wizard Oil','25','Crafted from the window'),
  ('220–225','Enchant Cloak - Greater Defense','5','Cloak (15)'),
  ('T','225',''),
  ('225–250','Enchant Gloves - Agility','37','Gloves (10)'),
  ('250–270','Lesser Mana Oil','26','Crafted from the window'),
  ('270–275','Enchant Shield - Greater Stamina','5','Shield (17)'),
  ('275–295','Wizard Oil','26','Crafted from the window'),
  ('295–299','Enchant Shield - Greater Stamina','8','Shield (17)'),
  ('299–300','Runed Arcanite Rod','1','Crafted from the window'),
 ],
 head=('Skill','Recipe','Crafts','Slot'),
 mats={'1–2':{'Copper Rod':1,'Mote of Magic':1},'2–21':{'Mote of Magic':19},'21–75':{'Strange Dust':54},'75–85':{'Strange Dust':16},'85–100':{'Strange Dust':30},'100–109':{'Strange Dust':18},'109–110':{'Silver Rod':1,'Strange Dust':3,'Lesser Magic Essence':4,'Shadowgem':1},'110–130':{'Strange Dust':58},'130–150':{'Strange Dust':80},
  '150–151':{'Golden Rod':1,'Iridescent Pearl':1,'Greater Astral Essence':1,'Soul Dust':1},'151–165':{'Soul Dust':16,'Maple Seed':32,'Leaded Vial':16},'165–200':{'Soul Dust':44},
  '200–201':{'Truesilver Rod':1,'Black Pearl':1,'Greater Mystic Essence':1,'Vision Dust':1},'201–220':{'Vision Dust':25,'Stranglethorn Seed':50,'Leaded Vial':25},'220–225':{'Vision Dust':5},
  '225–250':{'Vision Dust':37},'250–270':{'Dream Dust':26,'Purple Lotus':26,'Crystal Vial':26},'270–275':{'Dream Dust':30},'275–295':{'Illusion Dust':78,'Firebloom':52,'Crystal Vial':26},
  '295–299':{'Dream Dust':48},'299–300':{'Arcanite Rod':1,'Golden Pearl':1,'Illusion Dust':10,'Greater Eternal Essence':4,'Small Brilliant Shard':4,'Large Brilliant Shard':2}},
 tips=[],
 macros=True,
))

profs.append(dict(
 id='engineering', name='Engineering', route='Main path',
 ah=[('Bronze Bar',96),('Moss Agate',10),('Copper Bar',62),('Coarse Stone',51),('Silver Bar',5),('Wool Cloth',23),('Linen Cloth',45),('Rough Stone',56)],
 ah_note='No Moss Agate? Buy about 15 Heavy Stone and make Heavy Blasting Powder at 125–135 instead of Standard Scopes.',
 vendor=[('Weak Flux',25)],
 vendor_note='Engineering Supply vendors sell Weak Flux. You also need a <b>Blacksmith Hammer</b> (Blacksmithing or Engineering Supply vendor), which isn\'t in the total.',
 steps=[
  ('1–35','Rough Blasting Powder','56','56 Rough Stone'),
  ('35–55','Handful of Copper Bolts','28','28 Copper Bar'),
  ('55–56','Arclight Spanner','1','6 Copper Bar'),
  ('56–75','Rough Copper Bomb','28','28 Copper Bar, 28 Handful of Copper Bolts, 56 Rough Blasting Powder, 28 Linen Cloth'),
  ('T','75','<b>Train Journeyman Engineering</b> (5s, level 10+): Lilliam Sparkspindle (Stormwind), Trixie Quikswitch (Ironforge) or Finbus Geargrind (Duskwood). No skill above 75 until you do.'),
  ('75–95','Coarse Blasting Powder','51','51 Coarse Stone'),
  ('95–100','Coarse Dynamite','17','51 Coarse Blasting Powder, 17 Linen Cloth'),
  ('100–105','Silver Contact','5','5 Silver Bar'),
  ('105–125','Bronze Tube','25','50 Bronze Bar, 25 Weak Flux'),
  ('125–135','Standard Scope','10','10 Bronze Tube, 10 Moss Agate'),
  ('135–150','Whirring Bronze Gizmo','23','46 Bronze Bar, 23 Wool Cloth'),
  ('T','150',''),
  ('150–160','Bronze Framework','15','30 Bronze Bar, 15 Medium Leather, 15 Wool Cloth'),
  ('160–175','Explosive Sheep','15','30 Heavy Blasting Powder (make first from 30 Heavy Stone), 15 Whirring Bronze Gizmo, 15 Bronze Framework, 30 Wool Cloth',
   {'Heavy Stone':30,'Wool Cloth':30}),
  ('175–193','Solid Blasting Powder','69','138 Solid Stone'),
  ('193–194','Gyromatic Micro-Adjustor','1','4 Steel Bar'),
  ('194–195','Iron Grenade','3','3 Iron Bar, 3 Heavy Blasting Powder (from 3 Heavy Stone), 3 Silk Cloth',{'Iron Bar':3,'Heavy Stone':3,'Silk Cloth':3}),
  ('195–200','Mithril Tube','6','18 Mithril Bar'),
  ('200–215','Unstable Trigger','21','21 Mithril Bar, 21 Mageweave Cloth, 21 Solid Blasting Powder'),
  ('215–225','Mithril Casing','~17','51 Mithril Bar'),
  ('T','225',''),
  ('225–238','Mithril Casing','~23','69 Mithril Bar'),
  ('238–250','Hi-Explosive Bomb','20','40 Mithril Casing, 20 Unstable Trigger, 40 Solid Blasting Powder'),
  ('250–258','Dense Blasting Powder','15','30 Dense Stone'),
  ('258–260','Mithril Gyro-Shot','4','8 Mithril Bar, 8 Solid Blasting Powder'),
  ('260–286','Thorium Widget','28','84 Thorium Bar, 28 Runecloth'),
  ('286–300','Thorium Tube','15','90 Thorium Bar'),
 ],
 head=('Skill','Recipe','Crafts','Materials'),
 tips=[('Ironforge','<b>Crafting in Ironforge?</b> There\'s no anvil at the Engineering trainers in Tinker Town. Craft the steps marked Anvil at The Great Forge, by the Blacksmithing trainers (around 51.6, 42.4). <button class="copy sm" type="button" data-copy="/way Ironforge 51.6 42.4 Great Forge anvils">Copy /way</button>')],
))

profs.append(dict(
 id='leatherworking', name='Leatherworking', route='Main path',
 ah=[('Heavy Hide',25),('Medium Leather',152),('Light Leather',247),('Medium Hide',20),('Ruined Leather Scraps',105),('Light Hide',10)],
 ah_note='To 150, Heavy Hide is over a third of the cost and its price swings a lot. From 235, Rugged Leather is most of it. Buy both on a dip.',
 vendor=[('Fine Thread',72),('Salt',105),('Coarse Thread',124),('Gray Dye',20)],
 vendor_note='Sold by the Leatherworking Supply vendor near most trainers.',
 steps=[
  ('1–30','Light Leather','35','105 Ruined Leather Scraps'),
  ('30–40','Cured Light Hide','10','10 Light Hide, 10 Salt'),
  ('40–70','Embossed Leather Gloves','30','90 Light Leather, 60 Coarse Thread'),
  ('70–75','Embossed Leather Pants','5','5 Cured Light Hide, 30 Light Leather, 10 Coarse Thread'),
  ('T','75','<b>Train Journeyman Leatherworking</b> (5s, level 10+): Simon Tanner (Stormwind), Fimble Finespindle (Ironforge) or Faldron (Darnassus). No skill above 75 until you do.'),
  ('75–80','Embossed Leather Pants','5','5 Cured Light Hide, 30 Light Leather, 10 Coarse Thread'),
  ('80–95','Cured Medium Hide','20','20 Medium Hide, 20 Salt'),
  ('95–105','Fine Leather Belt','22','132 Light Leather, 44 Coarse Thread'),
  ('105–125','Dark Leather Belt','20','20 Fine Leather Belt, 20 Cured Medium Hide, 40 Fine Thread, 20 Gray Dye'),
  ('125–130','Heavy Leather','8','40 Medium Leather'),
  ('130–143','Cured Heavy Hide','25','25 Heavy Hide, 75 Salt'),
  ('143–150','Hillman\'s Leather Gloves','8','112 Medium Leather, 32 Fine Thread'),
  ('T','150',''),
  ('150–165','Barbaric Shoulders','15','120 Heavy Leather, 15 Cured Heavy Hide, 30 Fine Thread'),
  ('165–175','Guardian Gloves','10','40 Heavy Leather, 10 Cured Heavy Hide, 10 Silken Thread'),
  ('175–185','Barbaric Harness','10','140 Heavy Leather, 20 Fine Thread, 10 Iron Buckle'),
  ('185–205','Nightscape Headband','22','110 Thick Leather, 44 Silken Thread'),
  ('205–225','Nightscape Pants','~24','336 Thick Leather, 96 Silken Thread'),
  ('T','225',''),
  ('225–235','Nightscape Pants','~12','168 Thick Leather, 48 Silken Thread'),
  ('235–265','Wicked Leather Gauntlets','36','288 Rugged Leather, 36 Black Dye, 36 Rune Thread'),
  ('265–300','Runic Leather Headband','49','686 Rugged Leather, 490 Runecloth, 49 Rune Thread'),
 ],
 head=('Skill','Recipe','Crafts','Materials'),
 tips=[],
))

profs.append(dict(
 id='blacksmithing', name='Blacksmithing', route='Main path',
 ah=[('Bronze Bar',238),('Heavy Stone',90),('Iron Bar',60),('Coarse Stone',120),('Silver Bar',14),('Rough Stone',198)],
 ah_note='Silver Bar pricey? Open the tip on the 126–136 step for the Bronze Warhammer alternative. From 240 on, Thorium Bar is nearly all of the cost.',
 vendor=[('Green Dye',10)],
 vendor_note='Green Dye is sold by Leatherworking Supply vendors. You also need a <b>Blacksmith Hammer</b> from the vendor beside the trainer, which isn\'t in the total.',
 steps=[
  ('1–25','Rough Sharpening Stone','30','30 Rough Stone'),
  ('25–75','Rough Grinding Stone','84','168 Rough Stone'),
  ('T','75','<b>Train Journeyman Blacksmithing</b> (5s, level 10+): Therum Deepforge (Stormwind) or Rotgath Stonebeard (Ironforge). No skill above 75 until you do.'),
  ('75–84','Coarse Grinding Stone','60','120 Coarse Stone'),
  ('84–95','Rough Bronze Leggings','11','66 Bronze Bar'),
  ('95–100','Patterned Bronze Bracers','5','25 Bronze Bar, 10 Coarse Grinding Stone'),
  ('100–115','Heavy Grinding Stone','30','90 Heavy Stone'),
  ('115–126','Patterned Bronze Bracers','11','55 Bronze Bar, 22 Coarse Grinding Stone'),
  ('126–136','Silvered Bronze Boots','10','60 Bronze Bar, 10 Silver Bar, 20 Coarse Grinding Stone'),
  ('136–140','Silvered Bronze Gauntlets','4','32 Bronze Bar, 4 Silver Bar, 8 Coarse Grinding Stone'),
  ('140–150','Green Iron Bracers','~10','60 Iron Bar, 10 Green Dye'),
  ('T','150',''),
  ('150–175','Green Iron Bracers','~30','180 Iron Bar, 30 Green Dye'),
  ('175–180','Solid Grinding Stone','8','32 Solid Stone'),
  ('180–185','Solid Sharpening Stone','28','28 Solid Stone'),
  ('185–195','Golden Scale Bracers','15','75 Steel Bar, 30 Heavy Grinding Stone'),
  ('195–210','Mithril Plate Pants','17','204 Mithril Bar'),
  ('210–215','Heavy Mithril Axe','6','72 Mithril Bar, 12 Citrine, 6 Solid Grinding Stone, 24 Heavy Leather'),
  ('215–225','Mithril Coif','10','100 Mithril Bar, 60 Mageweave Cloth'),
  ('T','225',''),
  ('225–235','Dense Sharpening Stone','16','16 Dense Stone'),
  ('235–240','Big Black Mace','9','144 Mithril Bar, 9 Black Pearl, 36 Shadowgem, 9 Solid Grinding Stone (2 left over, make 7 from 28 Solid Stone), 18 Thick Leather',
   {'Mithril Bar':144,'Black Pearl':9,'Shadowgem':36,'Solid Stone':28,'Thick Leather':18}),
  ('240–245','Imperial Plate Belt','5','110 Thorium Bar (20 of them for the plans quest), 30 Rugged Leather, 5 Aquamarine',{'Thorium Bar':110,'Rugged Leather':30,'Aquamarine':5}),
  ('245–270','Imperial Plate Bracers','27','540 Thorium Bar (20 for the plans quest), 27 Star Ruby',{'Thorium Bar':540,'Star Ruby':27}),
  ('270–290','Imperial Plate Boots','20','680 Thorium Bar (100 for the plans quest), 20 Star Ruby, 20 Aquamarine',{'Thorium Bar':680,'Star Ruby':20,'Aquamarine':20}),
  ('290–300','Imperial Plate Leggings','10','440 Thorium Bar (100 for the plans quest), 20 Star Ruby',{'Thorium Bar':440,'Star Ruby':20}),
 ],
 head=('Skill','Recipe','Crafts','Materials'),
 tips=[],
))

profs.append(dict(
 id='tailoring', name='Tailoring', route='Main path',
 ah=[('Mageweave Cloth',115),('Silk Cloth',220),('Wool Cloth',111),('Heavy Leather',30),('Linen Cloth',60)],
 ah_note='Keep the 23 Bolts of Mageweave from 140–150: the leggings at 185–200 use them. Runecloth is most of the cost from 225, so watch for dips.',
 vendor=[('Fine Thread',82),('Coarse Thread',28),('Blue Dye',10)],
 vendor_note='Tailoring Supply vendor near your trainer. Vendors sell up to 20 at a time, so Shift-click to buy in bulk.',
 steps=[
  ('1–30','Bolt of Linen Cloth','30','60 Linen Cloth'),
  ('30–55','Linen Belt','28','28 Bolt of Linen Cloth, 28 Coarse Thread'),
  ('55–75','Bolt of Woolen Cloth','~30','90 Wool Cloth'),
  ('T','75','<b>Train Journeyman Tailoring</b> (5s, level 10+): Sellandus (Stormwind), Jormund Stonebrow (Ironforge) or Me\'lynn (Darnassus). No skill above 75 until you do.'),
  ('75–80','Bolt of Woolen Cloth','~7','21 Wool Cloth'),
  ('80–95','Woolen Cape','22','22 Bolt of Woolen Cloth, 22 Fine Thread'),
  ('95–100','Double-Stitched Woolen Shoulders','5','15 Bolt of Woolen Cloth, 10 Fine Thread'),
  ('100–120','Bolt of Silk Cloth','55','220 Silk Cloth'),
  ('120–125','Azure Silk Hood','5','10 Bolt of Silk Cloth, 10 Blue Dye, 5 Fine Thread'),
  ('125–140','Small Silk Pack','15','45 Bolt of Silk Cloth, 30 Heavy Leather, 45 Fine Thread'),
  ('140–150','Bolt of Mageweave','23','115 Mageweave Cloth'),
  ('T','150',''),
  ('150–171','Crimson Silk Vest','21','84 Bolt of Silk Cloth (from 336 Silk Cloth), 42 Fine Thread, 42 Red Dye',{'Silk Cloth':336,'Fine Thread':42,'Red Dye':42}),
  ('171–185','Crimson Silk Pantaloons','16','64 Bolt of Silk Cloth (from 256 Silk Cloth), 32 Silken Thread, 32 Red Dye',{'Silk Cloth':256,'Silken Thread':32,'Red Dye':32}),
  ('185–200','Black Mageweave Leggings','22','44 Bolt of Mageweave (23 from 140–150, make 21 from 105 Mageweave Cloth), 66 Silken Thread',{'Mageweave Cloth':105,'Silken Thread':66}),
  ('200–205','Black Mageweave Shoulders','5','15 Bolt of Mageweave (from 75 Mageweave Cloth), 10 Heavy Silken Thread',{'Mageweave Cloth':75,'Heavy Silken Thread':10}),
  ('205–215','Bolt of Runecloth','23','115 Runecloth'),
  ('215–225','Red Mageweave Bag','17','85 Bolt of Mageweave (from 425 Mageweave Cloth), 34 Heavy Silken Thread, 34 Red Dye',{'Mageweave Cloth':425,'Heavy Silken Thread':34,'Red Dye':34}),
  ('T','225',''),
  ('225–240','Runecloth Belt','24','72 Bolt of Runecloth (23 from 205–215, make 49 from 245 Runecloth), 24 Rune Thread',{'Runecloth':245,'Rune Thread':24}),
  ('240–250','Runecloth Gloves','11','44 Bolt of Runecloth (from 220 Runecloth), 11 Rune Thread, 44 Rugged Leather',{'Runecloth':220,'Rune Thread':11,'Rugged Leather':44}),
  ('250–280','Runecloth Cuffs','39','195 Bolt of Runecloth (from 975 Runecloth), 39 Rune Thread, 39 Ironweb Spider Silk',{'Runecloth':975,'Rune Thread':39,'Ironweb Spider Silk':39}),
  ('280–300','Runecloth Shoulders','58','406 Bolt of Runecloth (from 2030 Runecloth), 58 Rune Thread, 116 Ironweb Spider Silk, 232 Rugged Leather',{'Runecloth':2030,'Rune Thread':58,'Ironweb Spider Silk':116,'Rugged Leather':232}),
 ],
 head=('Skill','Recipe','Crafts','Materials'),
 tips=[],
))

# ---- Secondary professions (no Legacy points). Recipe data from the WoW: Forever client (via NeedRoll), routes
# from Wowhead's Forever leveling guides, checked against each recipe's skill colors.
FA_BOOK = ("<b>Read Expert First Aid – Under Wraps</b> (1g). Alliance buy it from Deneb Walker (Stromgarde Keep, Arathi Highlands), "
           "Horde from Balai Lok'Wein (Brackenwall Village, Dustwallow Marsh). You can read it from skill 125, and you stay at 150 until you do. "
           "The same vendors sell the Heavy Silk Bandage and Mageweave Bandage manuals you need at 180 and 210, so buy all three in one trip.")
FA_TRIAGE = ("<b>Complete the quest Triage</b> (level 35+) from Doctor Gustaf VanHowzen (Theramore Isle, Dustwallow Marsh) for Alliance "
             "or Doctor Gregory Victor (Hammerfall, Arathi Highlands) for Horde. You get bandages and save 15 wounded soldiers before 6 die: "
             "bandage the critically injured first, then the badly injured. It raises your cap to 300, and the same doctor teaches the "
             "Heavy Mageweave and Runecloth bandages.")
FA_TAIL = [
  ('T','150',FA_BOOK,{'head':'Read Expert First Aid - Under Wraps','note':'1g book from the vendors below. Readable from skill 125. Buy the Heavy Silk and Mageweave Bandage manuals there too.','kicker':'Next: buy the Expert book'}),
  ('150–180','Silk Bandage','41','41 Silk Cloth'),
  ('180–210','Heavy Silk Bandage','41','82 Silk Cloth'),
  ('210–225','Mageweave Bandage','~20','20 Mageweave Cloth'),
  ('T','225',FA_TRIAGE,{'head':'Complete the quest Triage','note':'Level 35+. Save 15 wounded soldiers before 6 die: critically injured first. Raises your cap to 300.','kicker':'Next: Artisan quest'}),
  ('225–240','Mageweave Bandage','~21','21 Mageweave Cloth'),
  ('240–260','Heavy Mageweave Bandage','24','48 Mageweave Cloth'),
  ('260–290','Runecloth Bandage','40','40 Runecloth'),
  ('290–300','Heavy Runecloth Bandage','11','22 Runecloth'),
]
profs.append(dict(
 id='firstaid', name='First Aid', route='Bandage route', secondary=True, appfee=100,
 rankfee={'75':500,'150':10000,'225':0},
 ah_note='All cloth drops from humanoids, so check your bags before buying. Linen and Wool are cheap; Mageweave and Runecloth are most of the cost.',
 vendor_note='The 1–150 route needs nothing from a vendor. The potion route below uses spices and vials from Cooking and Alchemy supply vendors.',
 steps=[
  ('1–40','Linen Bandage','41','41 Linen Cloth'),
  ('40–75','Heavy Linen Bandage','~48','96 Linen Cloth'),
  ('T','75',''),
  ('75–80','Heavy Linen Bandage','~7','14 Linen Cloth'),
  ('80–115','Wool Bandage','48','48 Wool Cloth'),
  ('115–150','Heavy Wool Bandage','48','96 Wool Cloth'),
 ] + FA_TAIL,
 alt=dict(name='Potion route', why='Uses herbs instead of cloth up to 150. WoW: Forever moved the basic healing potions from Alchemy to First Aid, and the potions sell or keep well. From 150 on it follows the bandage route.',
  steps=[
   ('1–55','Minor Healing Potion','55','55 Peacebloom, 55 Mild Spices, 55 Empty Vial'),
   ('55–75','Lesser Healing Potion','~20','20 Briarthorn, 40 Mild Spices, 20 Empty Vial'),
   ('T','75',''),
   ('75–110','Lesser Healing Potion','~45','45 Briarthorn, 90 Mild Spices, 45 Empty Vial'),
   ('110–150','Healing Potion','44','44 Bruiseweed, 44 Hot Spices, 44 Leaded Vial'),
  ] + FA_TAIL),
 head=('Steps','Recipe','Crafts','Materials'),
 tips=[],
))
CK_QUEST_MATS = {'Giant Egg':12,'Zesty Clam Meat':10,'Alterac Swiss':20}  # Clamlette Surprise, counted in the first 225 step
CK_BOOK = ("<b>Read The Expert Cookbook</b> (1g). Alliance buy it from Shandrina (Mystral Lake, Ashenvale), Horde from Wulan "
           "(Shadowprey Village, Desolace). You can read it from skill 125 and character level 20, and you stay at 150 until you do.")
CK_QUEST = ("<b>Complete the quest Clamlette Surprise</b> (level 35+) from Dirge Quikcleave in the Gadgetzan inn (Tanaris). "
            "Bring 12 Giant Egg, 10 Zesty Clam Meat and 20 Alterac Swiss (an innkeeper or cheese vendor sells the cheese). It raises your cap to 300.")
profs.append(dict(
 id='cooking', name='Cooking', route='Fish route', secondary=True, appfee=100,
 rankfee={'75':500,'150':10000,'225':0},
 ah_note='Every step is one raw fish per craft. If you fish, you can catch them all yourself instead of buying.',
 vendor_note='Only the last step needs spices, from a Cooking Supplies or Trade Goods vendor.',
 steps=[
  ('1–50','Brilliant Smallfish','49','49 Raw Brilliant Smallfish'),
  ('50–75','Longjaw Mud Snapper','~25','25 Raw Longjaw Mud Snapper'),
  ('T','75',''),
  ('75–100','Longjaw Mud Snapper','~26','26 Raw Longjaw Mud Snapper'),
  ('100–150','Bristle Whisker Catfish','~55','55 Raw Bristle Whisker Catfish'),
  ('T','150',CK_BOOK,{'head':'Read The Expert Cookbook','note':'1g book from the vendors below. Readable from skill 125 and character level 20.','kicker':'Next: buy the Expert book'}),
  ('150–175','Bristle Whisker Catfish','~65','65 Raw Bristle Whisker Catfish'),
  ('175–225','Mithril Headed Trout','51','51 Raw Mithril Head Trout'),
  ('T','225',CK_QUEST,{'head':'Complete the quest Clamlette Surprise','note':'Level 35+. Bring 12 Giant Egg, 10 Zesty Clam Meat and 20 Alterac Swiss. Raises your cap to 300.','kicker':'Next: Artisan quest'}),
  ('225–275','Spotted Yellowtail','51','51 Raw Spotted Yellowtail, plus 12 Giant Egg, 10 Zesty Clam Meat and 20 Alterac Swiss for the Artisan quest (counted here)',{'Raw Spotted Yellowtail':51,'Giant Egg':12,'Zesty Clam Meat':10,'Alterac Swiss':20}),
  ('275–300','Mightfish Steak','25','25 Large Raw Mightfish, 25 Hot Spices, 25 Soothing Spices'),
 ],
 alt=dict(name='Meat route', why='Uses meat that drops from beasts and mostly trainer recipes, so you can farm it while leveling. No meat recipe we could confirm in WoW: Forever covers 260–300, so the last two steps use fish.',
  steps=[
   ('1–50','Charred Wolf Meat','50','50 Stringy Wolf Meat'),
   ('50–75','Coyote Steak','~25','25 Coyote Meat'),
   ('T','75',''),
   ('75–110','Coyote Steak','~40','40 Coyote Meat'),
   ('110–135','Crab Cake','35','35 Crawler Meat, 35 Mild Spices'),
   ('135–150','Big Bear Steak','~17','17 Big Bear Meat, 17 Hot Spices'),
   ('T','150',CK_BOOK,{'head':'Read The Expert Cookbook','note':'1g book from the vendors below. Readable from skill 125 and character level 20.','kicker':'Next: buy the Expert book'}),
   ('150–165','Big Bear Steak','~20','20 Big Bear Meat, 20 Hot Spices'),
   ('165–185','Goblin Deviled Clams','30','30 Tangy Clam Meat, 30 Hot Spices'),
   ('185–215','Roast Raptor','30','30 Raptor Flesh, 30 Hot Spices'),
   ('215–225','Goldthorn Tea','~14','14 Goldthorn, 14 Refreshing Spring Water'),
   ('T','225',CK_QUEST,{'head':'Complete the quest Clamlette Surprise','note':'Level 35+. Bring 12 Giant Egg, 10 Zesty Clam Meat and 20 Alterac Swiss. Raises your cap to 300.','kicker':'Next: Artisan quest'}),
   ('225–240','Goldthorn Tea','~26','26 Goldthorn, 26 Refreshing Spring Water, plus 12 Giant Egg, 10 Zesty Clam Meat and 20 Alterac Swiss for the Artisan quest (counted here)',{'Goldthorn':26,'Refreshing Spring Water':26,'Giant Egg':12,'Zesty Clam Meat':10,'Alterac Swiss':20}),
   ('240–260','Spider Sausage','30','60 White Spider Meat'),
   ('260–275','Spotted Yellowtail','~20','20 Raw Spotted Yellowtail'),
   ('275–300','Mightfish Steak','25','25 Large Raw Mightfish, 25 Hot Spices, 25 Soothing Spices'),
  ]),
 head=('Steps','Recipe','Crafts','Materials'),
 tips=[],
))

import re as _re2
def step_mats(p, st):
    if len(st) > 4 and st[4] is not None: return dict(st[4])
    if 'mats' in p: return dict(p['mats'].get(st[0], {}))
    out={}
    for part in st[3].split(','):
        m=_re2.match(r'\s*(\d+) (.+?)\s*$', part)
        if m and m.group(2) in P: out[m.group(2)]=out.get(m.group(2),0)+int(m.group(1))
    return out
PRODUCES={('leatherworking','Light Leather'):{'Light Leather':35},('leatherworking','Heavy Leather'):{'Heavy Leather':8}}
def bk(a): return 1 if a < 150 else 2 if a < 225 else 3
def rng(r):
    a,b=r.split('–'); return int(a),int(b)
for p in profs:
    need={1:{},2:{},3:{}}; prod={1:{},2:{},3:{}}; seen=[]
    for st in p['steps']:
        if st[0]=='T': continue
        b=bk(rng(st[0])[0])
        for k,q in step_mats(p,st).items():
            need[b][k]=need[b].get(k,0)+q
            if k not in seen: seen.append(k)
        for k,q in PRODUCES.get((p['id'],st[1]),{}).items(): prod[b][k]=prod[b].get(k,0)+q
    p['bq']={b:{k:max(0,need[b].get(k,0)-prod[b].get(k,0)) for k in seen} for b in (1,2,3)}
    p['ah']=[(k,p['bq'][1][k]) for k in seen if k not in VENDOR_ITEMS]
    p['vendor']=[(k,p['bq'][1][k]) for k in seen if k in VENDOR_ITEMS]
    p['bt']={b:sum(P[k]*q for k,q in p['bq'][b].items()) for b in (1,2,3)}
    p['total']=p['bt'][1]; p['all']=sum(p['bt'].values())
    if p.get('alt'):
        tot=0
        for st in p['alt']['steps']:
            if st[0]=='T': continue
            tot+=sum(P[k]*q for k,q in step_mats(p,st).items())
        p['alt']['all']=tot

# Trainer fees / recipe prices in copper, from timesaver.gg Forever profession pages (Dec 4 2026). None = not listed. 0 = quest reward.
FEES = {
 'alchemy':{'Elixir of Minor Force':None,'Elixir of Minor Defense':None,'Minor Mana Potion':100,'Elixir of Minor Fortitude':None,'Elixir of Wisdom':500,'Lesser Mana Potion':1500,'Fire Oil':1000,
            'Elixir of Fire Power':3000,'Mana Potion':5000,'Nature Protection Potion':2000,"Philosopher's Stone":8000,'Elixir of Greater Intellect':12000,'Stonescale Oil':15000,'Elixir of Superior Defense':13000},
 'enchanting':{'Runed Copper Rod':None,'Enchant Bracer - Inferior Stamina':None,'Enchant Chest - Inferior Stamina':50,'Enchant Bracer - Minor Stamina':250,'Enchant Cloak - Minor Protection':None,'Runed Silver Rod':1000,
            'Enchant Boots - Minor Stamina':None,'Runed Golden Rod':2500,'Minor Mana Oil':None,'Enchant Boots - Lesser Agility':2800,'Runed Truesilver Rod':4000,'Lesser Wizard Oil':None,'Enchant Cloak - Greater Defense':4200,
            'Enchant Gloves - Agility':4400,'Lesser Mana Oil':None,'Enchant Shield - Greater Stamina':None,'Wizard Oil':None,'Runed Arcanite Rod':None},
 'engineering':{'Rough Blasting Powder':None,'Handful of Copper Bolts':115,'Arclight Spanner':150,'Rough Copper Bomb':130,'Coarse Blasting Powder':250,'Coarse Dynamite':250,'Silver Contact':300,'Bronze Tube':450,
            'Standard Scope':475,'Whirring Bronze Gizmo':500,'Bronze Framework':600,'Explosive Sheep':750+500,'Solid Blasting Powder':1000,'Gyromatic Micro-Adjustor':1000,'Iron Grenade':1000,'Mithril Tube':1300,
            'Unstable Trigger':1500,'Mithril Casing':1800,'Hi-Explosive Bomb':2400,'Dense Blasting Powder':4000,'Mithril Gyro-Shot':2800,'Thorium Widget':12000,'Thorium Tube':16000},
 'leatherworking':{'Light Leather':None,'Cured Light Hide':50,'Embossed Leather Gloves':150,'Embossed Leather Pants':200,'Cured Medium Hide':200,'Fine Leather Belt':300,'Dark Leather Belt':400,'Heavy Leather':1000,
            'Cured Heavy Hide':500,"Hillman's Leather Gloves":500,'Barbaric Shoulders':1200,'Guardian Gloves':2400,'Barbaric Harness':1800,'Nightscape Headband':3000,'Nightscape Pants':4000,
            'Wicked Leather Gauntlets':12000,'Runic Leather Headband':22000},
 'blacksmithing':{'Rough Sharpening Stone':None,'Rough Grinding Stone':100,'Coarse Grinding Stone':250,'Rough Bronze Leggings':300,'Patterned Bronze Bracers':500,'Heavy Grinding Stone':1000,'Silvered Bronze Boots':500,
            'Silvered Bronze Gauntlets':1000,'Green Iron Bracers':1000,'Solid Grinding Stone':2500,'Solid Sharpening Stone':2500,'Golden Scale Bracers':1000,'Mithril Plate Pants':5000,'Heavy Mithril Axe':10000,
            'Mithril Coif':15000,'Dense Sharpening Stone':10000,'Big Black Mace':15000,'Imperial Plate Belt':0,'Imperial Plate Bracers':0,'Imperial Plate Boots':0,'Imperial Plate Leggings':0},
 'tailoring':{'Bolt of Linen Cloth':None,'Linen Belt':50,'Bolt of Woolen Cloth':100,'Woolen Cape':250,'Double-Stitched Woolen Shoulders':500,'Bolt of Silk Cloth':500,'Azure Silk Hood':600,'Small Silk Pack':800,
            'Bolt of Mageweave':1000,'Crimson Silk Vest':2500,'Crimson Silk Pantaloons':3000,'Black Mageweave Leggings':4000,'Black Mageweave Shoulders':6000,'Bolt of Runecloth':10000,'Red Mageweave Bag':6500,
            'Runecloth Belt':10000,'Runecloth Gloves':16000,'Runecloth Cuffs':100000,'Runecloth Shoulders':None},
}
FEES['firstaid']={'Linen Bandage':None,'Heavy Linen Bandage':None,'Wool Bandage':None,'Heavy Wool Bandage':None,'Silk Bandage':None,
 'Heavy Silk Bandage':None,'Mageweave Bandage':None,'Heavy Mageweave Bandage':0,'Runecloth Bandage':0,'Heavy Runecloth Bandage':0,
 'Minor Healing Potion':None,'Lesser Healing Potion':None,'Healing Potion':842}
FEES['cooking']={'Brilliant Smallfish':40,'Longjaw Mud Snapper':400,'Bristle Whisker Catfish':1200,'Mithril Headed Trout':None,
 'Spotted Yellowtail':None,'Mightfish Steak':20000,'Charred Wolf Meat':0,'Coyote Steak':100,'Crab Cake':200,'Big Bear Steak':None,
 'Goblin Deviled Clams':300,'Roast Raptor':None,'Goldthorn Tea':None,'Spider Sausage':4000}
RANKFEE = {'75':500,'140':5000,'150':5000,'200':50000,'205':50000,'210':50000,'225':50000}
for p in profs:
    f={1:[p.get('appfee',10),0],2:[0,0],3:[0,0]}  # [copper, not-listed count]; Apprentice fee in range 1
    seen=set()
    for st in p['steps']:
        if st[0]=='T':
            rf=p.get('rankfee',RANKFEE)
            if st[1] in rf: f[bk(int(st[1]))][0]+=rf[st[1]]
            continue
        if st[1] in seen: continue
        seen.add(st[1]); b=bk(rng(st[0])[0]); v=FEES[p['id']].get(st[1])
        if v is None: f[b][1]+=1
        else: f[b][0]+=v
    p['fees']=f
    print(p['name'], {b:(money(c),n) for b,(c,n) in f.items()})
CRAFT = [p for p in profs if not p.get('secondary')]
SECONDARY = [p for p in profs if p.get('secondary')]
order = sorted(CRAFT, key=lambda p: p['total'])
cheapest = order[0]['id']
grand = sum(p['all'] for p in CRAFT)
for p in profs: print(p['name'], *[money(p['bt'][b]) for b in (1,2,3)])
print('all', money(grand))

VENDOR = set()
def slug(k): return k.lower().replace("'", "").replace(" ", "-")
def item_table(items, vendor=False):
    def name(k):
        ic = RD.item_icon(k); qc = RD.qclass(k)
        if vendor: VENDOR.add(k); return f'{ic}<span class="nm {qc}">{E(k)}</span>'
        _iid = ITEM_IDS.get(k)
        if _iid:
            return f'{ic}<a class="live pricelink nm {qc}" data-slug="{slug(k)}" href="https://wow.gg/auction-house/forever/item/{_iid}/{slug(k)}" title="Live prices on every auction house">{E(k)}</a>'
        return f'{ic}<a class="live pricelink nm {qc}" data-slug="{slug(k)}" data-wowfah="1" href="https://wowfah.com/us/normal/alliance/item/{slug(k)}" title="Live price on your auction house">{E(k)}</a>'
    tr = '' if vendor else '<td class="trend" data-trend="{k}"></td>'
    rows = ''.join(f'<tr data-row="{E(k)}"{" hidden" if not q else ""}><td>{name(k)}</td><td class="n qty">{q}</td><td class="n" data-item="{E(k)}" data-qty="{q}"{" data-est" if k in EST else ""}>{money(P[k]*q) if q else "—"}</td>{tr.replace("{k}",E(k))}</tr>' for k,q in items)
    th = '' if vendor else '<th>Trend</th>'
    return f'<table class="stack shop{" vend" if vendor else " ah"}"><thead><tr><th>Item</th><th class="n">Qty</th><th class="n">About</th>{th}</tr></thead><tbody>{rows}</tbody></table>'

KEEP={
 'alchemy':{'Fire Oil':'Keep 32: the Elixir of Fire Power at 150 uses them','Stonescale Oil':'Keep all 47: Elixir of Superior Defense at 265–300 uses them',"Philosopher's Stone":'A tool for transmutes. Keep it in your bags'},
 'enchanting':{'Runed Copper Rod':'A tool: the enchants need it in your bags','Runed Silver Rod':'A tool, and the Runed Golden Rod at 150 is made from it','Runed Golden Rod':'A tool, and the Runed Truesilver Rod at 200 is made from it','Runed Truesilver Rod':'A tool, and the Runed Arcanite Rod at 299 is made from it','Runed Arcanite Rod':'A tool: high-level enchants need it in your bags'},
 'engineering':{'Rough Blasting Powder':'Used in Rough Copper Bomb at 56–75','Handful of Copper Bolts':'Used in Rough Copper Bomb at 56–75','Arclight Spanner':'A tool: most Engineering recipes need it in your bags','Coarse Blasting Powder':'Used in Coarse Dynamite at 95–100','Bronze Tube':'Keep 10 for Standard Scope at 125–135. The other 15 can be sold','Whirring Bronze Gizmo':'Keep 15 for Explosive Sheep at 160–175','Bronze Framework':'Used in Explosive Sheep at 160–175','Solid Blasting Powder':'Keep all 69: Unstable Trigger, Hi-Explosive Bomb and Mithril Gyro-Shot use them','Gyromatic Micro-Adjustor':'A tool: later recipes need it in your bags','Unstable Trigger':'Keep 20 for Hi-Explosive Bomb at 238–250','Mithril Casing':'Keep all 40 for Hi-Explosive Bomb at 238–250'},
 'leatherworking':{'Light Leather':'Used in later steps','Cured Light Hide':'Used in Embossed Leather Pants at 70–80','Cured Medium Hide':'Used in Dark Leather Belt at 105–125','Fine Leather Belt':'Used in Dark Leather Belt at 105–125','Heavy Leather':'Keep all 8 for the Barbaric steps past 150','Cured Heavy Hide':'Keep all 25 for Barbaric Shoulders and Guardian Gloves at 150–175'},
 'blacksmithing':{'Coarse Grinding Stone':'Keep all 60: the bronze steps use them','Heavy Grinding Stone':'Keep all 30 for Golden Scale Bracers at 185–195','Solid Grinding Stone':'Keep: 6 for Heavy Mithril Axe at 210–215 and 2 for Big Black Mace at 235–240'},
 'tailoring':{'Bolt of Linen Cloth':'Used in Linen Belt at 30–55','Bolt of Woolen Cloth':'Used in Woolen Cape and Shoulders at 80–100','Bolt of Silk Cloth':'Used in Azure Silk Hood and Small Silk Pack at 120–140','Bolt of Mageweave':'Keep all 23 for Black Mageweave Leggings at 185–200','Bolt of Runecloth':'Keep all 23 for Runecloth Belt at 225–240'},
}
ANVIL={'engineering':{'Handful of Copper Bolts','Rough Copper Bomb','Bronze Tube','Whirring Bronze Gizmo','Explosive Sheep','Iron Grenade','Mithril Tube','Unstable Trigger','Mithril Casing','Hi-Explosive Bomb','Mithril Gyro-Shot','Thorium Widget','Thorium Tube'},
       'blacksmithing':{'Rough Bronze Leggings','Patterned Bronze Bracers','Silvered Bronze Boots','Silvered Bronze Gauntlets','Green Iron Bracers','Golden Scale Bracers','Mithril Plate Pants','Heavy Mithril Axe','Mithril Coif','Big Black Mace','Imperial Plate Belt','Imperial Plate Bracers','Imperial Plate Boots','Imperial Plate Leggings'}}
RECIPE={
 'alchemy':{'Nature Protection Potion':'Recipe from a vendor: Logannas (Feathermoon, Feralas) for Alliance, Bronk (Camp Mojache, Feralas) for Horde, or Glyx Brewright (Booty Bay) and Alchemist Pestlezugg (Gadgetzan) for both, 20s. Limited stock',
            "Philosopher's Stone":'Recipe from Alchemist Pestlezugg in Gadgetzan (Tanaris), 80s',
            'Elixir of Superior Defense':"Recipe from a vendor: Soolie Berryfizz (Ironforge) or Kor'geld (Orgrimmar), 1g 30s. Limited stock"},
 'enchanting':{'Minor Mana Oil':'Formula from the Enchanting Supplies vendors: Jessara Cordell (Stormwind), Tilli Thistlefuzz (Ironforge) or Vaean (Darnassus) for Alliance, Kithas (Orgrimmar), Thaddeus Webb (Undercity) or Nata Dawnstrider (Thunder Bluff) for Horde, or Kania (Cenarion Hold, Silithus) for both','Lesser Wizard Oil':'Formula from the Enchanting Supplies vendors: Jessara Cordell (Stormwind), Tilli Thistlefuzz (Ironforge) or Vaean (Darnassus) for Alliance, Kithas (Orgrimmar), Thaddeus Webb (Undercity) or Nata Dawnstrider (Thunder Bluff) for Horde, or Kania (Cenarion Hold, Silithus) for both',
               'Lesser Mana Oil':'Formula from Kania in Cenarion Hold (Silithus)','Wizard Oil':'Formula from Kania in Cenarion Hold (Silithus)',
               'Enchant Shield - Greater Stamina':"Formula from Mythrin'dir (Darnassus) for Alliance or Daniel Bartlett (Undercity) for Horde, about 1g 20s. Limited stock",
               'Runed Arcanite Rod':'Formula from Lorelae Wintersong in Moonglade, about 2g 20s. Limited stock'},
 'engineering':{'Thorium Widget':'Schematic from Gearcutter Cogspinner (Ironforge) for Alliance or Sovik (Orgrimmar) for Horde, about 1g 20s. Limited stock',
                'Thorium Tube':"Schematic from Xizzer Fizzbolt (Everlook, Winterspring) or Kor'gar (Riverglades), about 1g 60s. Limited stock"},
 'leatherworking':{'Wicked Leather Gauntlets':'Pattern from Leonard Porter (Western Plaguelands) for Alliance or Werg Thickblade (Tirisfal Glades) for Horde, about 1g 20s. Limited stock',
                   'Runic Leather Headband':"Pattern from Jase Farlane at Light's Hope Chapel (Eastern Plaguelands), about 2g 20s"},
 'blacksmithing':{'Imperial Plate Belt':'Plans from a quest: Derotain Mudsipper in Gadgetzan (Tanaris). The quest takes 20 Thorium Bar, already counted in the materials',
                  'Imperial Plate Bracers':'Plans from a quest: Derotain Mudsipper in Gadgetzan. The quest takes 20 Thorium Bar, already counted',
                  'Imperial Plate Boots':'Plans from a quest: Derotain Mudsipper in Gadgetzan. The quest takes 100 Thorium Bar, already counted',
                  'Imperial Plate Leggings':'Plans from a quest: Derotain Mudsipper in Gadgetzan. The quest takes 100 Thorium Bar, already counted'},
 'tailoring':{'Runecloth Gloves':'Pattern from Qia in Everlook (Winterspring), 1g 60s. Limited stock','Runecloth Cuffs':'Pattern from Pexmit (Mount Hyjal), 10g',
              'Runecloth Shoulders':'Pattern from the auction house or a world drop, about 1g 23s on the auction house recently. Not in the training total because auction prices move'},
}
# Taught only by Expert trainers, but they teach it from skill 140 at any level: you don't need Expert yet.
RECIPE['tailoring']['Bolt of Mageweave'] = "Taught only by Expert trainers: Georgio Bolero (Stormwind) or Charles Worth (Dalaran, Alterac Mountains) for Alliance, or Josef Gregorian (Undercity) for Horde. You don't need Expert Tailoring for it: they teach it from skill 140 at any character level"
RECIPE['blacksmithing']['Green Iron Bracers'] = "Taught only by Expert trainers: Bengus Deepforge (Ironforge) or Alard Schmied (Dalaran, Alterac Mountains) for Alliance, or Saru Steelfury (Orgrimmar) for Horde. You don't need Expert Blacksmithing for it: they teach it from skill 140 at any character level"
# Recipes past 200 taught by Expert or Artisan trainers by skill alone: no Artisan rank (or level 35) needed.
_NOART = " You don't need Artisan {p} for it: the trainer teaches it from your skill alone, at any character level"
for _r in ('Black Mageweave Shoulders','Bolt of Runecloth','Red Mageweave Bag'):
    RECIPE['tailoring'][_r] = "Taught by the Artisan tailoring trainers: Timothy Worthington (Theramore Isle, Dustwallow Marsh) for Alliance or Daryl Stack (Tarren Mill, Hillsbrad Foothills) for Horde." + _NOART.format(p='Tailoring')
for _r in ('Unstable Trigger','Mithril Casing'):
    RECIPE['engineering'][_r] = "Taught by the Expert engineering trainers: Springspindle Fizzlegear (Ironforge) for Alliance or Roxxik (Orgrimmar) for Horde, or the Artisan trainers Buzzek Bracketswing (Gadgetzan) and Kaylaena Springwhisper (Mount Hyjal) for both." + _NOART.format(p='Engineering')
RECIPE['leatherworking']['Nightscape Pants'] = "Taught by the Artisan leatherworking trainers: Drakk Stonehand (Aerie Peak, The Hinterlands) for Alliance or Hahrana Ironhide (Camp Mojache, Feralas) for Horde." + _NOART.format(p='Leatherworking')
RECIPE['blacksmithing']['Heavy Mithril Axe'] = "Taught by the Expert blacksmithing trainers: Bengus Deepforge (Ironforge) or Alard Schmied (Dalaran, Alterac Mountains) for Alliance, Saru Steelfury (Orgrimmar) for Horde, or Brikk Keencraft in Booty Bay for both." + _NOART.format(p='Blacksmithing')
RECIPE['blacksmithing']['Mithril Coif'] = "Taught only by Brikk Keencraft in Booty Bay (Stranglethorn Vale)." + _NOART.format(p='Blacksmithing')
RECIPE['firstaid']={'Heavy Silk Bandage':"Manual from Deneb Walker (Stromgarde Keep, Arathi Highlands) for Alliance or Balai Lok'Wein (Brackenwall Village, Dustwallow Marsh) for Horde, the same vendors as the Expert book",
 'Mageweave Bandage':"Manual from Deneb Walker (Stromgarde Keep, Arathi Highlands) for Alliance or Balai Lok'Wein (Brackenwall Village, Dustwallow Marsh) for Horde"}
RECIPE['cooking']={'Brilliant Smallfish':'Recipe from a cooking supplies vendor, 40c. Alliance: Catherine Leland (the Canals, Stormwind), Tharynn Bouden (Elwynn Forest), Gretta Ganter (Dun Morogh), Khara Deepwater (Loch Modan) or Nyoma (Teldrassil). Horde: Sewa Mistrunner (Thunder Bluff), Harn Longcast (Mulgore), Lizbeth Cromwell (Undercity) or Martine Tramblay (Tirisfal Glades). Also Nyalah Brightfire (Zephras Isle)',
 'Longjaw Mud Snapper':'Recipe from a cooking supplies vendor, 4s. Alliance: Tansy Puddlefizz (Ironforge), Tharynn Bouden (Elwynn Forest), Khara Deepwater (Loch Modan) or Nyoma (Teldrassil). Horde: Naal Mistrunner (Thunder Bluff), Harn Longcast (Mulgore), Lizbeth Cromwell (Undercity) or Killian Sanatha (Silverpine Forest). Also Nyalah Brightfire (Zephras Isle)',
 'Bristle Whisker Catfish':'Recipe from Catherine Leland (the Canals, Stormwind) or Lindea Rabonne (Southshore) for Alliance, Naal or Sewa Mistrunner (Thunder Bluff), Ronald Burch (Undercity) or Derak Nightfall for Horde, or Kilxx in Ratchet for both, 12s',
 'Mithril Headed Trout':'Recipe from Tansy Puddlefizz (Ironforge) for Alliance, Shankys (Orgrimmar) for Horde, or Kelsey Yance in Booty Bay for both',
 'Spotted Yellowtail':'Recipe from Gikkix (Tanaris coast), both factions',
 'Mightfish Steak':'Recipe from Vivianna (Feathermoon Stronghold, Feralas) for Alliance or Sheendra Tallgrass (Camp Mojache, Feralas) for Horde, 2g',
 'Big Bear Steak':'Recipe from Ulthaan (Ashenvale) for Alliance or Super-Seller 680 (Desolace, limited stock) for both',
 'Roast Raptor':"Recipe, Alliance: Corporal Bluth (Rebel Camp, Stranglethorn Vale), Hammon Karwn (Refuge Pointe, Arathi Highlands) or Helenia Olden (Dustwallow Marsh). Horde: Nerrist (Grom'gol, Stranglethorn Vale), Keena (Hammerfall, Arathi Highlands) or Ogg'marr (Brackenwall Village, Dustwallow Marsh). Also Vendor-Tron 1000 (Desolace, limited stock) for both"}
import json as _jj
ICONS = _jj.load(open('/home/claude/build/icons.json'))
def gicon(k, cls='gi'): return f'<svg class="{cls}" viewBox="0 0 512 512" aria-hidden="true"><use href="#gi-{k}"/></svg>'
def picon(pid, cls='pimg'):
    """The profession's in-game icon (fetched from Blizzard's API by tools/item_media.py), else the drawn one."""
    if _os.path.exists(f"/home/claude/legacycrafting/icons/prof/{pid}.jpg"):
        return f'<img class="{cls}" src="icons/prof/{pid}.jpg" alt="" width="28" height="28">'
    return gicon(pid)
SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + ''.join(f'<symbol id="gi-{k}" viewBox="0 0 512 512"><path fill="currentColor" d="{d}"/></symbol>' for k,d in ICONS.items() if k != 'costs') + '</defs></svg>'
ANVIL_SVG = gicon('anvil')
PREV={
 'alchemy':{'250–260':'Stonescale Eel is a fish, so you can catch it in Azshara, Feralas or Tanaris pools instead of buying it.',
            '70–75':'Alternative: Rage Potion if you can get the recipe','90–120':'Some of these potions sell on the auction house'},
 'enchanting':{'2–21':'Disenchant spare greens first for free points'},
 'engineering':{'55–56':'Make it while you\'re at the anvil','135–150':'Why Gizmos only, not Heavy Blasting Powder'},
 'leatherworking':{'205–225':'At 225 (level 40) you can pick a specialization: Dragonscale, Elemental or Tribal. This route doesn\'t need one.',
                   '1–30':'This makes 35 of your Light Leather'},
 'blacksmithing':{'126–136':'Alternative: Bronze Warhammer if Silver Bar is pricey','140–150':'You can now make a portable Anvil'},
}
NOTES={
 'alchemy':{'250–260':'Stonescale Eel is a fish, so you can catch it in Azshara, Feralas or Tanaris pools instead of buying it.',
            '70–75':'<b>Alternative for 70–90:</b> Rage Potion, 20 crafts (20 Sharp Claw, 20 Briarthorn, 20 Empty Vial). The recipe is a limited-supply vendor item (Alliance: Xandar Goodbeard, Loch Modan. Horde: Hagrus, Orgrimmar), so it may be sold out.',
            '90–120':'Elixirs of Wisdom, like the Minor Mana Potions from 56–70, sometimes sell on the auction house. Most other potions here vendor for little.'},
 'enchanting':{'2–21':'Disenchanting gives skill points too, so break down any spare greens before this step.',
               '150–151':'The Runed Silver Rod you already have goes into this rod too, so keep it until now.',
               '270–275':'If your class can\'t equip a shield, cast the enchant from the window and click a shield in your bags instead of using the macro.'},
 'engineering':{'55–56':'Make it at the anvil while you\'re there for the Copper Bolts.',
                '135–150':'Gizmos stay yellow until 150, so they give a point almost every craft. Skip Heavy Blasting Powder here: it\'s already green at 135 and gray at 145. Keep 15 of the Gizmos for Explosive Sheep at 160–175.',
                '150–160':'We haven\'t confirmed which Engineering recipes past 150 need an anvil in Forever. To be safe, craft them next to one.',
                '195–200':'At 200 (level 30) you can pick Gnomish or Goblin Engineering. This route works with either, so pick for the gadgets you want.'},
 'leatherworking':{'205–225':'At 225 (level 40) you can pick a specialization: Dragonscale, Elemental or Tribal. This route doesn\'t need one.',
                   '1–30':'This step makes 35 Light Leather for later steps. That\'s why the shopping list says 247 Light Leather even though the steps use 282.'},
 'blacksmithing':{'126–136':'<b>Alternative for 126–140:</b> Bronze Warhammer, 14 crafts: 112 Bronze Bar, 14 Strong Flux (Blacksmithing Supply vendor) and 14 Medium Leather. It needs an anvil too. Use it if Silver Bar is expensive.',
                  '195–210':'At 200 (level 40) you can pick Armorsmith or Weaponsmith. This route doesn\'t need either.',
                  '140–150':'At 140 you can also make a portable <b>Anvil</b> for your campfire (5 Bronze Bar, 2 Coarse Grinding Stone, 2 Medium Leather). Its blueprint drops from Gilnid in The Deadmines.'},
}

NOTES['firstaid']={'240–260':'Heavy Mageweave, Runecloth and Heavy Runecloth Bandage are taught by the Triage doctor (Doctor Gustaf VanHowzen or Doctor Gregory Victor), not by city trainers.'}
NOTES['cooking']={'275–300':'You need a fire to cook. Light a Basic Campfire (1 Simple Wood) or use any campfire or oven in town.',
 '1–50':'Every Cooking craft needs a fire nearby. Basic Campfire (1 Simple Wood) is known from skill 1.'}
NOTES.setdefault('tailoring',{})['225–240']='Rune Thread is sold by Tailoring Supply vendors in the capitals. Stock up before you travel, because not every outpost vendor has it.'
def steps_table(p, steps=None, cls='step'):
    h = p['head']
    out = []
    for st in (steps or p['steps']):
        if st[0] == 'T':
            t=int(st[1])
            out.append(f'<tr class="train" data-b="{bk(t)}" data-t="{t}"><td>{t}</td><td colspan="3">{st[2]}</td></tr>')
            continue
        badge = f' <span class="anvil" title="Needs an anvil nearby">{ANVIL_SVG}Anvil</span>' if st[1] in ANVIL.get(p['id'],()) else ''
        rc = RECIPE.get(p['id'],{}).get(st[1])
        a_,b_=rng(st[0]); b=bk(a_)
        if rc:
            ra, rh = recipe_for(p['id'], st[1], 'alliance'), recipe_for(p['id'], st[1], 'horde')
            badge += f' <span class="rcp" title="{E(ra)}" data-ra="{E(ra)}" data-rh="{E(rh)}">{gicon("recipe")}Recipe</span>'
        kr = KEEP.get(p['id'],{}).get(st[1])
        if kr: badge += f' <span class="keep" title="{E(kr)}">{gicon("keep")}Keep</span>'
        mj=_j.dumps(step_mats(p,st),ensure_ascii=False); pj=_j.dumps(PRODUCES.get((p['id'],st[1]),{}))
        nt = NOTES.get(p['id'],{}).get(st[0])
        nid = f"n-{p['id']}-{a_}" + ('' if cls == 'step' else '-alt')
        ch = f'<button class="chev" type="button" aria-expanded="false" aria-controls="{nid}" aria-label="Show tip for {E(st[1])}" title="Show tip"></button>' if nt else ''
        out.append(f'<tr class="{cls}{" hasnote" if nt else ""}" data-b="{b}" data-s="{a_}" data-e="{b_}" data-m="{E(mj)}" data-p="{E(pj)}"><td>{st[0]}</td><td>{RD.item_icon(st[1], prof=p["id"])}<span class="nm {RD.qclass(st[1])}">{E(st[1])}</span>{badge}</td><td class="n">{st[2]}</td><td>{ch}{E(st[3])}</td></tr>')
        if nt: out.append(f'<tr class="note" data-b="{b}" id="{nid}" hidden><td data-l=""></td><td colspan="3" data-l="">{nt}</td></tr>')
        if b_ in (150,225,300) and not p.get('secondary'):
            out.append(f'<tr class="legacy" data-b="{b}" data-t="{b_}"><td>{b_}</td><td colspan="3"><span class="star" aria-hidden="true">{gicon("legacy")}</span> <b>Legacy point</b> for reaching {b_} {p["name"]}</td></tr>')
    return f'<table class="stack steps"><thead><tr><th>Skill</th><th>{h[1]}</th><th class="n">{h[2]}</th><th>{h[3]}</th></tr></thead><tbody>{"".join(out)}</tbody></table>'

def biggest(p):
    top = sorted(p['ah'], key=lambda kq: -P[kq[0]]*kq[1])[:2]
    return ', '.join(f'{q} {k}' for k,q in top)

A,J,X,R = 'Apprentice (1–75)','Journeyman (to 150)','Expert (to 225)','Artisan (to 300)'
SW,IF,DN,OG,UC,TB = 'Stormwind City','Ironforge','Darnassus','Orgrimmar','Undercity','Thunder Bluff'
CITIES = {'alliance':[SW,IF,DN],'horde':[OG,UC,TB]}
def side(z):
    return 'alliance' if z in (SW,IF,DN,'Elwynn Forest') else 'horde'
# Recipe sources by faction: (Alliance text, Horde text). The addon shows the player's own; the site
# follows the faction switch. Recipes missing here read the same for both (RECIPE).
def _rest(t):
    i = t.find(' You don')
    return t[i:] if i >= 0 else ''
RECIPE_F = {
 'alchemy': {
  'Nature Protection Potion': ("Recipe from Logannas (Feathermoon, Feralas), Glyx Brewright (Booty Bay) or Alchemist Pestlezugg (Gadgetzan), 20s. Limited stock",
                               "Recipe from Bronk (Camp Mojache, Feralas), Glyx Brewright (Booty Bay) or Alchemist Pestlezugg (Gadgetzan), 20s. Limited stock"),
  'Elixir of Superior Defense': ("Recipe from Soolie Berryfizz (Ironforge), 1g 30s. Limited stock",
                                 "Recipe from Kor'geld (Orgrimmar), 1g 30s. Limited stock")},
 'enchanting': {
  'Minor Mana Oil': ("Formula from the Enchanting Supplies vendors: Jessara Cordell (Stormwind), Tilli Thistlefuzz (Ironforge), Vaean (Darnassus) or Kania (Cenarion Hold, Silithus)",
                     "Formula from the Enchanting Supplies vendors: Kithas (Orgrimmar), Thaddeus Webb (Undercity), Nata Dawnstrider (Thunder Bluff) or Kania (Cenarion Hold, Silithus)"),
  'Enchant Shield - Greater Stamina': ("Formula from Mythrin'dir (Darnassus), about 1g 20s. Limited stock",
                                       "Formula from Daniel Bartlett (Undercity), about 1g 20s. Limited stock")},
 'engineering': {
  'Thorium Widget': ("Schematic from Gearcutter Cogspinner (Ironforge), about 1g 20s. Limited stock",
                     "Schematic from Sovik (Orgrimmar), about 1g 20s. Limited stock"),
  'Unstable Trigger': ("Taught by Springspindle Fizzlegear (Ironforge), or the Artisan trainers Buzzek Bracketswing (Gadgetzan) and Kaylaena Springwhisper (Mount Hyjal).",
                       "Taught by Roxxik (Orgrimmar), or the Artisan trainers Buzzek Bracketswing (Gadgetzan) and Kaylaena Springwhisper (Mount Hyjal).")},
 'leatherworking': {
  'Wicked Leather Gauntlets': ("Pattern from Leonard Porter (Western Plaguelands), about 1g 20s. Limited stock",
                               "Pattern from Werg Thickblade (Tirisfal Glades), about 1g 20s. Limited stock"),
  'Nightscape Pants': ("Taught by the Artisan leatherworking trainer Drakk Stonehand (Aerie Peak, The Hinterlands).",
                       "Taught by the Artisan leatherworking trainer Hahrana Ironhide (Camp Mojache, Feralas).")},
 'blacksmithing': {
  'Green Iron Bracers': ("Taught only by Expert trainers: Bengus Deepforge (Ironforge) or Alard Schmied (Dalaran, Alterac Mountains).",
                         "Taught only by the Expert trainer Saru Steelfury (Orgrimmar)."),
  'Heavy Mithril Axe': ("Taught by the Expert trainers Bengus Deepforge (Ironforge) or Alard Schmied (Dalaran, Alterac Mountains), or Brikk Keencraft in Booty Bay.",
                        "Taught by the Expert trainer Saru Steelfury (Orgrimmar), or Brikk Keencraft in Booty Bay.")},
 'tailoring': {
  'Bolt of Mageweave': ("Taught only by Expert trainers: Georgio Bolero (Stormwind) or Charles Worth (Dalaran, Alterac Mountains).",
                        "Taught only by the Expert trainer Josef Gregorian (Undercity)."),
  'Black Mageweave Shoulders': ("Taught by the Artisan tailoring trainer Timothy Worthington (Theramore Isle, Dustwallow Marsh).",
                                "Taught by the Artisan tailoring trainer Daryl Stack (Tarren Mill, Hillsbrad Foothills).")},
 'firstaid': {
  'Heavy Silk Bandage': ("Manual from Deneb Walker (Stromgarde Keep, Arathi Highlands), the same vendor as the Expert book",
                         "Manual from Balai Lok'Wein (Brackenwall Village, Dustwallow Marsh), the same vendor as the Expert book"),
  'Mageweave Bandage': ("Manual from Deneb Walker (Stromgarde Keep, Arathi Highlands)",
                        "Manual from Balai Lok'Wein (Brackenwall Village, Dustwallow Marsh)")},
 'cooking': {
  'Brilliant Smallfish': ("Recipe from a cooking supplies vendor, 40c: Catherine Leland (the Canals, Stormwind), Tharynn Bouden (Elwynn Forest), Gretta Ganter (Dun Morogh), Khara Deepwater (Loch Modan), Nyoma (Teldrassil) or Nyalah Brightfire (Zephras Isle)",
                          "Recipe from a cooking supplies vendor, 40c: Sewa Mistrunner (Thunder Bluff), Harn Longcast (Mulgore), Lizbeth Cromwell (Undercity), Martine Tramblay (Tirisfal Glades) or Nyalah Brightfire (Zephras Isle)"),
  'Longjaw Mud Snapper': ("Recipe from a cooking supplies vendor, 4s: Tansy Puddlefizz (Ironforge), Tharynn Bouden (Elwynn Forest), Khara Deepwater (Loch Modan), Nyoma (Teldrassil) or Nyalah Brightfire (Zephras Isle)",
                          "Recipe from a cooking supplies vendor, 4s: Naal Mistrunner (Thunder Bluff), Harn Longcast (Mulgore), Lizbeth Cromwell (Undercity), Killian Sanatha (Silverpine Forest) or Nyalah Brightfire (Zephras Isle)"),
  'Bristle Whisker Catfish': ("Recipe from Catherine Leland (the Canals, Stormwind), Lindea Rabonne (Southshore) or Kilxx (Ratchet), 12s",
                              "Recipe from Naal or Sewa Mistrunner (Thunder Bluff), Ronald Burch (Undercity), Derak Nightfall or Kilxx (Ratchet), 12s"),
  'Mithril Headed Trout': ("Recipe from Tansy Puddlefizz (Ironforge) or Kelsey Yance (Booty Bay)",
                           "Recipe from Shankys (Orgrimmar) or Kelsey Yance (Booty Bay)"),
  'Mightfish Steak': ("Recipe from Vivianna (Feathermoon Stronghold, Feralas), 2g",
                      "Recipe from Sheendra Tallgrass (Camp Mojache, Feralas), 2g"),
  'Big Bear Steak': ("Recipe from Ulthaan (Ashenvale) or Super-Seller 680 (Desolace, limited stock)",
                     "Recipe from Super-Seller 680 (Desolace, limited stock)"),
  'Roast Raptor': ("Recipe from Corporal Bluth (Rebel Camp, Stranglethorn Vale), Hammon Karwn (Refuge Pointe, Arathi Highlands), Helenia Olden (Dustwallow Marsh) or Vendor-Tron 1000 (Desolace, limited stock)",
                   "Recipe from Nerrist (Grom'gol, Stranglethorn Vale), Keena (Hammerfall, Arathi Highlands), Ogg'marr (Brackenwall Village, Dustwallow Marsh) or Vendor-Tron 1000 (Desolace, limited stock)")},
}
# Recipes sold by (or taught by) several NPCs per faction: who, where, and the zone the addon uses to
# pick the one nearest the player. pre/post wrap the list; the faction texts above are built from these.
SW_, IF_, DN_, OG_, UC_, TB_ = 'Stormwind City', 'Ironforge', 'Darnassus', 'Orgrimmar', 'Undercity', 'Thunder Bluff'
_ZEPH = ('Nyalah Brightfire', 'Zephras Isle', 'Zephras Isle')
VENDORS = {
 'cooking': {
  'Brilliant Smallfish': ('Recipe from', ', 40c', [
      ('Catherine Leland', 'the Canals, Stormwind', SW_), ('Tharynn Bouden', 'Elwynn Forest', 'Elwynn Forest'),
      ('Gretta Ganter', 'Dun Morogh', 'Dun Morogh'), ('Khara Deepwater', 'Loch Modan', 'Loch Modan'),
      ('Nyoma', 'Teldrassil', 'Teldrassil'), _ZEPH], [
      ('Sewa Mistrunner', 'Thunder Bluff', TB_), ('Harn Longcast', 'Mulgore', 'Mulgore'),
      ('Lizbeth Cromwell', 'Undercity', UC_), ('Martine Tramblay', 'Tirisfal Glades', 'Tirisfal Glades'), _ZEPH]),
  'Longjaw Mud Snapper': ('Recipe from', ', 4s', [
      ('Tansy Puddlefizz', 'Ironforge', IF_), ('Tharynn Bouden', 'Elwynn Forest', 'Elwynn Forest'),
      ('Khara Deepwater', 'Loch Modan', 'Loch Modan'), ('Nyoma', 'Teldrassil', 'Teldrassil'), _ZEPH], [
      ('Naal Mistrunner', 'Thunder Bluff', TB_), ('Harn Longcast', 'Mulgore', 'Mulgore'),
      ('Lizbeth Cromwell', 'Undercity', UC_), ('Killian Sanatha', 'Silverpine Forest', 'Silverpine Forest'), _ZEPH]),
  'Bristle Whisker Catfish': ('Recipe from', ', 12s', [
      ('Catherine Leland', 'the Canals, Stormwind', SW_), ('Lindea Rabonne', 'Southshore', 'Hillsbrad Foothills'),
      ('Kilxx', 'Ratchet', 'The Barrens')], [
      ('Naal Mistrunner', 'Thunder Bluff', TB_), ('Sewa Mistrunner', 'Thunder Bluff', TB_), ('Ronald Burch', 'Undercity', UC_),
      ('Kilxx', 'Ratchet', 'The Barrens'), ('Derak Nightfall', 'Hillsbrad Foothills', 'Hillsbrad Foothills')]),
  'Mithril Headed Trout': ('Recipe from', '', [('Tansy Puddlefizz', 'Ironforge', IF_), ('Kelsey Yance', 'Booty Bay', 'Stranglethorn Vale')],
                                             [('Shankys', 'Orgrimmar', OG_), ('Kelsey Yance', 'Booty Bay', 'Stranglethorn Vale')]),
  'Big Bear Steak': ('Recipe from', '', [('Ulthaan', 'Ashenvale', 'Ashenvale'), ('Super-Seller 680', 'Desolace, limited stock', 'Desolace')],
                                       [('Super-Seller 680', 'Desolace, limited stock', 'Desolace')]),
  'Roast Raptor': ('Recipe from', '', [
      ('Corporal Bluth', 'Rebel Camp, Stranglethorn Vale', 'Stranglethorn Vale'), ('Hammon Karwn', 'Refuge Pointe, Arathi Highlands', 'Arathi Highlands'),
      ('Helenia Olden', 'Dustwallow Marsh', 'Dustwallow Marsh'), ('Vendor-Tron 1000', 'Desolace, limited stock', 'Desolace')], [
      ("Nerrist", "Grom'gol, Stranglethorn Vale", 'Stranglethorn Vale'), ('Keena', 'Hammerfall, Arathi Highlands', 'Arathi Highlands'),
      ("Ogg'marr", 'Brackenwall Village, Dustwallow Marsh', 'Dustwallow Marsh'), ('Vendor-Tron 1000', 'Desolace, limited stock', 'Desolace')])},
 'alchemy': {
  'Nature Protection Potion': ('Recipe from', ', 20s. Limited stock', [
      ('Logannas', 'Feathermoon, Feralas', 'Feralas'), ('Glyx Brewright', 'Booty Bay', 'Stranglethorn Vale'), ('Alchemist Pestlezugg', 'Gadgetzan', 'Tanaris')], [
      ('Bronk', 'Camp Mojache, Feralas', 'Feralas'), ('Glyx Brewright', 'Booty Bay', 'Stranglethorn Vale'), ('Alchemist Pestlezugg', 'Gadgetzan', 'Tanaris')])},
 'enchanting': {
  'Minor Mana Oil': ('Formula from', '', [
      ('Jessara Cordell', 'Stormwind', SW_), ('Tilli Thistlefuzz', 'Ironforge', IF_), ('Vaean', 'Darnassus', DN_), ('Kania', 'Cenarion Hold, Silithus', 'Silithus')], [
      ('Kithas', 'Orgrimmar', OG_), ('Thaddeus Webb', 'Undercity', UC_), ('Nata Dawnstrider', 'Thunder Bluff', TB_),
      ('Lilly', 'the Sepulcher, Silverpine Forest', 'Silverpine Forest'), ('Leo Sarn', 'Silverpine Forest', 'Silverpine Forest'),
      ('Kania', 'Cenarion Hold, Silithus', 'Silithus')])},
 'engineering': {
  'Unstable Trigger': ('Taught by', '.', [
      ('Springspindle Fizzlegear', 'Ironforge', IF_), ('Buzzek Bracketswing', 'Gadgetzan', 'Tanaris'), ('Kaylaena Springwhisper', 'Mount Hyjal', 'Mount Hyjal')], [
      ('Roxxik', 'Orgrimmar', OG_), ('Buzzek Bracketswing', 'Gadgetzan', 'Tanaris'), ('Kaylaena Springwhisper', 'Mount Hyjal', 'Mount Hyjal')])},
 'blacksmithing': {
  'Green Iron Bracers': ('Taught only by', '.', [('Bengus Deepforge', 'Ironforge', IF_), ('Alard Schmied', 'Dalaran, Alterac Mountains', 'Alterac Mountains')],
                                                [('Saru Steelfury', 'Orgrimmar', OG_)]),
  'Heavy Mithril Axe': ('Taught by', '.', [('Bengus Deepforge', 'Ironforge', IF_), ('Alard Schmied', 'Dalaran, Alterac Mountains', 'Alterac Mountains'),
                                          ('Brikk Keencraft', 'Booty Bay', 'Stranglethorn Vale')],
                                         [('Saru Steelfury', 'Orgrimmar', OG_), ('Brikk Keencraft', 'Booty Bay', 'Stranglethorn Vale')])},
 'tailoring': {
  'Bolt of Mageweave': ('Taught only by', '.', [('Georgio Bolero', 'Stormwind', SW_), ('Charles Worth', 'Dalaran, Alterac Mountains', 'Alterac Mountains')],
                                              [('Josef Gregorian', 'Undercity', UC_)])},
}
VENDORS['enchanting']['Lesser Wizard Oil'] = VENDORS['enchanting']['Minor Mana Oil']
VENDORS['engineering']['Mithril Casing'] = VENDORS['engineering']['Unstable Trigger']
def _who(lst):
    xs = [f'{n} ({pl})' for n, pl, _ in lst]
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' or ' + xs[-1]
for _pid, _d in VENDORS.items():
    for _r, (_pre, _post, _a, _h) in _d.items():
        RECIPE_F.setdefault(_pid, {})[_r] = (f'{_pre} {_who(_a)}{_post}', f'{_pre} {_who(_h)}{_post}')
RECIPE_F['enchanting']['Lesser Wizard Oil'] = RECIPE_F['enchanting']['Minor Mana Oil']
RECIPE_F['engineering']['Mithril Casing'] = RECIPE_F['engineering']['Unstable Trigger']
for _r in ('Bolt of Runecloth', 'Red Mageweave Bag'):
    RECIPE_F['tailoring'][_r] = RECIPE_F['tailoring']['Black Mageweave Shoulders']
# trainer-taught ones keep the shared note ("You don't need Artisan ... for it ...")
for _pid, _d in RECIPE_F.items():
    for _r, (_a, _h) in list(_d.items()):
        _x = _rest(RECIPE.get(_pid, {}).get(_r, ''))
        if _x and not _a.endswith(_x):
            _d[_r] = (_a + _x, _h + _x)
# Where the NPCs the guide names stand: build/npcs.json, made by npcdb/make_table.py from the CMaNGOS Classic
# database (GPL-3.0) with world positions converted to map coordinates, plus a few Forever-only NPCs.
NPCS = __import__('json').load(open('/home/claude/build/npcs.json'))
_NPC_RX = None
def recipe_npcs(pid, r, fac):
    """The NPCs a step's recipe line names for one faction, in order: [(name, place, zone, x, y)]."""
    global _NPC_RX
    v = VENDORS.get(pid, {}).get(r)
    if v:
        lst = v[2] if fac == 'alliance' else v[3]
        out = []
        for n, pl, z in lst:
            e = NPCS.get(n) or {}
            out.append((n, pl, e.get('zone') or z, e.get('x'), e.get('y')))
        return out
    t = recipe_for(pid, r, fac) or ''
    if _NPC_RX is None:
        _NPC_RX = re.compile('|'.join(re.escape(n) for n in sorted(NPCS, key=len, reverse=True)))
    out, seen = [], set()
    for m in _NPC_RX.finditer(t):
        n = m.group(0)
        if n in seen: continue
        seen.add(n); e = NPCS[n]
        out.append((n, e['zone'], e['zone'], e.get('x'), e.get('y')))
    return out
def recipe_for(pid, r, fac):
    f = RECIPE_F.get(pid, {}).get(r)
    return (f[0] if fac == 'alliance' else f[1]) if f else RECIPE.get(pid, {}).get(r)

TR = {
 'alchemy':[(A,"Tel'Athir",SW,'Mage Quarter','55.5','85.4'),(A,'Vosur Brakthel',IF,'Tinker Town','67.0','54.2'),
            (J,'Lilyssia Nightbreeze',SW,'Mage Quarter','55.5','85.4'),(J,'Tally Berryfizz',IF,'Tinker Town','67.2','54.2'),
            (X,'Ainethil',DN,"Craftsmen's Terrace",'55.5','23.1'),(X,'Sylvanna Forestmoon',DN,"Craftsmen's Terrace",'56.1','24.3'),
            (A,'Whuut',OG,'The Drag','55.5','33.4'),(A,'Doctor Martin Felben',UC,'The Apothecarium','46.5','74.6'),(A,'Kray',TB,'Middle Rise','47.1','34.6'),
            (J,'Yelmak',OG,'The Drag','56.4','33.8'),(J,'Doctor Marsh',UC,'The Apothecarium','51.6','75.4'),(J,'Bena Winterhoof',TB,'Middle Rise','46.6','33.2'),
            (X,'Doctor Herbert Halsey',UC,'The Apothecarium','48.3','72.3')],
 'enchanting':[(A,'Betty Quin',SW,'Mage Quarter','53.2','74.0'),(A,'Thonys Pillarstone',IF,'The Great Forge','60.6','44.8'),
            (J,'Lucan Cordell',SW,'Mage Quarter','52.9','74.3'),(J,'Gimble Thistlefuzz',IF,'The Great Forge','60.2','45.6'),(J,'Taladan',DN,"Craftsmen's Terrace",'58.6','13.6'),
            (X,'Kitta Firewind','Elwynn Forest','Tower of Azora','64.9','70.7'),
            (A,'Jhag',OG,'The Drag','53.6','38.2'),(A,'Malcomb Wynn',UC,'The Apothecarium','62.6','60.6'),(A,'Mot Dawnstrider',TB,'Middle Rise','45.0','38.1'),
            (J,'Godan',OG,'The Drag','53.6','38.3'),(J,'Lavinia Crowe',UC,'The Apothecarium','62.5','61.3'),(J,'Teg Dawnstrider',TB,'Middle Rise','45.2','38.5'),
            (X,'Hgarth','Stonetalon Mountains','Sun Rock Retreat','49.2','57.2')],
 'engineering':[(A,'Sprite Jumpsprocket',SW,'Dwarven District','62.0','30.7'),(A,'Jemma Quikswitch',IF,'Tinker Town','68.0','44.5'),
            (J,'Lilliam Sparkspindle',SW,'Dwarven District','62.0','30.6'),(J,'Trixie Quikswitch',IF,'Tinker Town','68.2','44.2'),
            (X,'Springspindle Fizzlegear',IF,'Tinker Town','68.8','45.2'),
            (A,'Thund',OG,'Valley of Honor','75.4','24.6'),(A,'Graham Van Talen',UC,"The Rogues' Quarter",'75.6','74.7'),
            (J,'Nogg',OG,'Valley of Honor','75.8','25.2'),(J,'Franklin Lloyd',UC,"The Rogues' Quarter",'76.5','75.0'),
            (X,'Roxxik',OG,'Valley of Honor','76.0','25.0')],
 'leatherworking':[(A,'Randal Worth',SW,'Old Town','71.9','62.6'),(A,'Gretta Finespindle',IF,'The Great Forge','39.6','33.8'),
            (J,'Simon Tanner',SW,'Old Town','71.9','62.7'),(J,'Fimble Finespindle',IF,'The Great Forge','39.8','33.5'),(J,'Faldron',DN,"Craftsmen's Terrace",'64.4','21.6'),
            (X,'Telonis',DN,"Craftsmen's Terrace",'64.6','21.5'),
            (A,'Kamari',OG,'The Drag','63.1','45.1'),(A,'Dan Golthas',UC,"The Rogues' Quarter",'71.3','59.8'),(A,'Mak',TB,'Middle Rise','42.4','43.1'),
            (J,'Karolek',OG,'The Drag','62.6','44.8'),(J,'Arthur Moore',UC,"The Rogues' Quarter",'70.6','58.5'),(J,'Tarn',TB,'Middle Rise','42.5','43.0'),
            (X,'Una',TB,'Middle Rise','41.7','42.7')],
 'blacksmithing':[(A,'Dane Lindgren',SW,'Dwarven District','63.8','37.2'),(A,'Groum Stonebeard',IF,'The Great Forge','52.2','41.4'),
            (J,'Therum Deepforge',SW,'Dwarven District','63.4','37.0'),(J,'Rotgath Stonebeard',IF,'The Great Forge','51.2','43.2'),
            (X,'Bengus Deepforge',IF,'The Great Forge','51.6','42.4'),
            (A,'Ug\'thok',OG,'Valley of Honor','80.6','23.8'),(A,'Basil Frye',UC,'The War Quarter','61.0','28.4'),(A,'Thrag Stonehoof',TB,'Middle Rise','39.9','56.5'),
            (J,'Snarl',OG,'Valley of Honor','79.8','23.4'),(J,'James Van Brunt',UC,'The War Quarter','61.6','30.2'),(J,'Karn Stonehoof',TB,'Middle Rise','39.7','55.5'),
            (X,'Saru Steelfury',OG,'Valley of Honor','82.4','23.5'),
            (X,'Alard Schmied','Alterac Mountains','Dalaran','19.6','63.3','alliance')],
 'tailoring':[(A,'Uthrar Threx',IF,'The Great Forge','43.9','28.9'),
            (J,'Sellandus',SW,'Mage Quarter','52.3','83.4'),(J,'Jormund Stonebrow',IF,'The Great Forge','44.0','30.4'),(J,"Me'lynn",DN,"Craftsmen's Terrace",'62.6','22.6'),
            (X,'Georgio Bolero',SW,'Mage Quarter','53.3','81.7'),(X,'Lawrence Schneider',SW,'Mage Quarter','53.5','81.8'),
            (A,'Snang',OG,'The Drag','62.8','49.5'),(A,'Victor Ward',UC,'The Magic Quarter','70.7','29.6'),(A,'Vhan',TB,'Middle Rise','44.0','44.6'),
            (J,'Magar',OG,'The Drag','63.7','50.0'),(J,'Rhiannon Davis',UC,'The Magic Quarter','70.4','29.6'),(J,'Tepa',TB,'Middle Rise','43.9','44.8'),
            (X,'Josef Gregorian',UC,'The Magic Quarter','70.8','30.6'),
            (X,'Charles Worth','Alterac Mountains','Dalaran','17.8','60.6','alliance')],
}
# City trainers by rank, from wow-professions.com's WoW: Forever trainer pages (trainers_wp.json).
# A trainer's rank matters: e.g. Stormwind Tailoring is Lawrence Schneider (Apprentice), Sellandus
# (Journeyman, needs skill 50) and Georgio Bolero (Expert, needs skill 125). Coordinates come from
# the Forever client data (via NeedRoll, trainers_forever.json).
_NAMEFIX = {'?3009':'Bena Winterhoof'}
_TRF = __import__('json').load(open('/home/claude/build/trainers_forever.json'))
_TWP = __import__('json').load(open('/home/claude/build/trainers_wp.json'))
_CITIES = {SW,IF,DN,OG,UC,TB}
for _pid, _ranks in _TWP.items():
    _spot = {}
    for _lst in _TRF.get(_pid, {}).values():
        for nm, city, x, y in _lst: _spot[_NAMEFIX.get(nm, nm)] = (city, x, y)
    _oldtr = TR.get(_pid, [])
    area_of = {}
    for t in _oldtr:
        if t[2] in _CITIES: area_of.setdefault(t[2], t[3])
    keep_other = [t for t in _oldtr if t[2] not in _CITIES]   # e.g. Kitta Firewind in Elwynn, Hgarth in Stonetalon
    new = []
    for rk, lab in (('A',A),('J',J),('X',X)):
        for nm in _ranks.get(rk, []):
            city, x, y = _spot[nm]
            new.append((lab, nm, city, area_of.get(city, city), f'{x:.1f}', f'{y:.1f}'))
    TR[_pid] = new + keep_other
RK = {A:'A',J:'J',X:'X',R:'R'}
ART = {
 'alchemy':[(R,'Kylanna Windwhisper','Feralas','Feathermoon Stronghold','32.6','43.7','alliance'),(R,'Rogvar','Swamp of Sorrows','Stonard','48.3','55.5','horde'),(R,'Master Mycologist Shurome','Felwood','Felwood','51.5','81.9','both')],
 'enchanting':[(R,'Annora','Uldaman','inside the dungeon','','','both')],
 'engineering':[(R,'Buzzek Bracketswing','Tanaris','Gadgetzan','52.2','27.6','both'),(R,'Kaylaena Springwhisper','Mount Hyjal','Mount Hyjal','60.2','61.4','both')],
 'leatherworking':[(R,'Drakk Stonehand','The Hinterlands','Aerie Peak','13.4','43.4','alliance'),(R,'Hahrana Ironhide','Feralas','Camp Mojache','74.4','43.1','horde')],
 'blacksmithing':[(R,'Brikk Keencraft','Stranglethorn Vale','Booty Bay','29.0','75.5','both')],
 'tailoring':[(R,'Timothy Worthington','Dustwallow Marsh','Theramore Isle','66.2','51.6','alliance'),(R,'Daryl Stack','Hillsbrad Foothills','Tarren Mill','63.6','20.8','horde')],
}
for _k,_v in ART.items(): TR[_k] = TR[_k] + _v
# Secondary professions: one trainer per capital teaches both Apprentice and Journeyman; Expert is a book from a
# vendor and Artisan is a quest, so those "trainers" are the book vendors and quest givers.
_FA_CITY = [('Shaina Fuller',SW,'Cathedral Square','52.9','44.9'),('Nissa Firestone',IF,'The Great Forge','54.8','58.6'),('Dannelor',DN,"Craftsmen's Terrace",'51.5','13.7'),
            ('Arnok',OG,'Valley of Spirits','34.0','84.3'),('Mary Edras',UC,"The Rogues' Quarter",'73.5','55.5'),('Pand Stonebinder',TB,'Spirit Rise','29.2','21.7')]
TR['firstaid'] = [(A,)+t for t in _FA_CITY] + [(J,)+t for t in _FA_CITY] + [
    (X,'Deneb Walker','Arathi Highlands','Stromgarde Keep (sells the Expert book)','27.1','58.8','alliance'),
    (X,"Balai Lok'Wein",'Dustwallow Marsh','Brackenwall Village (sells the Expert book)','36.4','30.4','horde'),
    (R,'Doctor Gustaf VanHowzen','Dustwallow Marsh','Theramore Isle (Triage quest)','67.6','48.8','alliance'),
    (R,'Doctor Gregory Victor','Arathi Highlands','Hammerfall (Triage quest)','73.4','36.9','horde')]
_CK_CITY = [('Stephen Ryback',SW,'Old Town','78.3','53.1'),('Daryl Riknussun',IF,'The Great Forge','60.4','38.1'),('Alegorn',DN,"Craftsmen's Terrace",'48.9','21.3'),
            ('Zamja',OG,'The Drag','57.4','53.8'),('Eunice Burch',UC,'Trade Quarter','62.6','44.8'),('Aska Mistrunner',TB,'Middle Rise','51.0','52.3')]
TR['cooking'] = [(A,)+t for t in _CK_CITY] + [(J,)+t for t in _CK_CITY] + [
    (X,'Shandrina','Ashenvale','Mystral Lake (sells the Expert book)','49.6','67.0','alliance'),
    (X,'Wulan','Desolace','Shadowprey Village (sells the Expert book)','26.2','69.8','horde'),
    (R,'Dirge Quikcleave','Tanaris','Gadgetzan inn (Clamlette Surprise quest)','52.6','28.1','both')]
# Mining: every Mining trainer teaches every rank (CMaNGOS Classic trainer data), so each is listed once.
# Positions from the CMaNGOS Classic database, converted to map coordinates (Stormwind fitted to Forever's map).
MALL = 'All ranks'
RK[MALL] = 'A'
TR['mining'] = [
    (MALL,'Gelman Stonehand',SW,'Dwarven District','59.3','37.8','alliance'),
    (MALL,'Geofram Bouldertoe',IF,'The Great Forge','50.0','26.3','alliance'),
    (MALL,'Yarr Hammerstone','Dun Morogh','Dun Morogh','50.0','50.3','alliance'),
    (MALL,'Brock Stoneseeker','Loch Modan','Thelsamar','37.0','47.8','alliance'),
    (MALL,'Matt Johnson','Duskwood','Darkshire','74.1','49.6','alliance'),
    (MALL,'Kurdram Stonehammer','Darkshore','Auberdine','38.2','41.0','alliance'),
    (MALL,'Makaru',OG,'Valley of Honor','73.1','26.1','horde'),
    (MALL,'Brek Stonehoof',TB,TB,'34.4','57.9','horde'),
    (MALL,'Brom Killian',UC,UC,'56.0','37.5','horde'),
    (MALL,'Krunn','Durotar','Razor Hill','51.8','40.9','horde'),
    (MALL,'Johan Focht','Silverpine Forest','the Sepulcher','43.4','40.5','horde'),
    (MALL,'Pikkle','Tanaris','Gadgetzan','51.1','28.1','both')]
def fac_of(t): return t[6] if len(t) > 6 else side(t[2])
from urllib.parse import quote_plus
def trainer_table(pid):
    rows=[]
    for t in TR[pid]:
        rank,name,zone,area,x,y = t[:6]
        way=f'/way {zone} {x} {y} {name}'
        wh='https://www.wowhead.com/forever/search?q='+quote_plus(name)
        btn = f'<button class="copy sm" type="button" data-copy="{E(way)}">Copy /way</button>' if x else '—'
        where = f'{E(area)}, {E(zone)}' if area!=zone else E(zone)
        rows.append(f'<tr data-f="{fac_of(t)}" data-c="{E(zone)}" data-r="{RK[rank]}" data-n="{E(name)}"><td>{E(rank)}</td><td><a class="live" href="{wh}" title="Map on Wowhead (WoW Forever)">{E(name)}</a></td><td>{where}</td><td class="n">{x+", "+y if x else "—"}</td><td>{btn}</td></tr>')
    return ('<h3>Trainer locations</h3><table class="stack trainers' + (' allr' if pid == 'mining' else '') + '"><thead><tr><th>You learn</th><th>Trainer</th><th>Where</th><th class="n">Coords</th><th>Waypoint</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table><p class="muted tnote"></p><p class="muted">Tap a trainer for their Wowhead page with the map dot. <b>Copy /way</b> gives a waypoint command for a map addon such as TomTom. ' + ('Every Mining trainer teaches every rank. Trainers and coordinates from the CMaNGOS Classic database.' if pid == 'mining' else 'Trainer ranks from wow-professions.com\'s WoW: Forever trainer pages; coordinates from the WoW: Forever client data.') + '</p>')

def trn(pid, r, default):
    return f'<span class="trn" data-p="{pid}" data-r="{r}">{default}</span>'
def names(pid, r, fac='alliance'):
    out=[f'{t[1]} ({t[2].replace(" City","")})' for t in TR[pid] if RK[t[0]]==r and fac_of(t) in (fac,'both')]
    return ' or '.join(out[:3]) if len(out)<=2 else ', '.join(out[:-1])+' or '+out[-1]
REQ = {'blacksmithing':'Green Iron Bracers','tailoring':'Bolt of Mageweave'}
def _train_rows(p, steps):
    new=[]
    for st in steps:
        if st[0]=='T' and p.get('secondary'):
            if st[1]=='75' and not st[2]:
                pid=p['id']; nm=p['name']
                st=('T','75',f'<b>Train Journeyman {nm}</b> (5s) from {trn(pid,"J",names(pid,"J"))}. You can learn it from skill 50, and you stay at 75 until you do.')
            new.append(st); continue
        if st[0]=='T':
            pid=p['id']; nm=p['name']
            if st[1]=='75':
                txt=f'<b>Train Journeyman {nm}</b> (5s, level 10+) from {trn(pid,"J",names(pid,"J"))}. No skill above 75 until you do.'
            elif st[1]=='150':
                txt=f'<b>Train Expert {nm}</b> (50s, level 20+) from {trn(pid,"X",names(pid,"X"))}. No skill above 150 until you do.'
            else:
                extra = ' Annora is only found inside the Uldaman dungeon and appears once her area is cleared, so bring a group.' if pid=='enchanting' else ''
                why = 'No skill above 225 until you do.' if st[1]=='225' else 'The next recipe is Artisan-only, and skill stops at 225 without it anyway.'
                txt=f'<b>Train Artisan {nm}</b> (5g, level 35+) from {trn(pid,"R",names(pid,"R"))}. {why}{extra}'
            st=('T',st[1],txt)
        new.append(st)
    return new
for p in profs:
    p['steps']=_train_rows(p, p['steps'])
    if p.get('alt'): p['alt']['steps']=_train_rows(p, p['alt']['steps'])

macro_section = between('<section class="band" id="ench-macros">', '</div></section>')
macro_section = macro_section.replace('</h2>', '</h2><p class="mtip"><b>Using the <a href="#addon">Legacy Crafting Companion addon</a>?</b> Its Enchant button picks the recipe and the gear slot for you, so you don\'t need these macros. They\'re here for anyone playing without it.</p>', 1)

MACRO_BANNER = '''<a class="mbanner" href="#ench-macros"><span class="mb-ic" aria-hidden="true">'''+gicon('enchanting','mbsvg')+'''</span><span class="mb-tx"><b>One-key enchanting macros</b><span>Keep pressing one key to enchant your gear over and over. There’s a macro for each slot, ready to copy.</span></span><span class="mb-go">Jump to macros <span aria-hidden="true">↓</span></span></a>'''
panels = []
for p in profs:
    box = f'<div class="box"><h4>{p["box"][0]}</h4><p style="margin:0">{p["box"][1]}</p></div>' if p.get('box') else ''
    tips = ''.join(f'<div class="tip" data-city="{t[0]}">{t[1]}</div>' if isinstance(t,tuple) else f'<div class="tip">{t}</div>' for t in p['tips'])
    if p.get('secondary'):
        box = (f'<div class="box"><h4>A secondary profession</h4><p style="margin:0">{p["name"]} doesn\'t take one of your two profession slots, '
               f'so anyone can level it alongside their main professions. It doesn\'t give Legacy points. The Expert rank comes from a book '
               f'and Artisan from a quest, both listed in the steps.</p></div>')
    alt_html = ''
    if p.get('alt'):
        a = p['alt']
        alt_html = (f'<h3 class="althead">Other route: {E(a["name"])}</h3><p>{a["why"]}</p>'
                    f'<p class="altcmp">Materials for 1–300: about <b>~<span data-alltotal="{p["id"]}">{money(a["all"])}</span></b> this way, '
                    f'or <b>~<span data-mainall="{p["id"]}">{money(p["all"])}</span></b> with the route above <span class="altbest" data-altbest="{p["id"]}"></span>, at your market\'s prices.</p>'
                    + steps_table(p, a['steps'], 'astep'))
    steps_h = f'Steps: {E(p["route"])}' if p.get('alt') else 'Steps'

    sec = f'''<section class="phead th-{p["id"]}"><span class="wm" aria-hidden="true">{gicon(p["id"], "wmsvg")}</span><div class="wrap">
  <div class="sec-head"><h2>{picon(p["id"], "pimg lg")}{p["name"]}</h2><span><span class="brname">1–150</span> · ~<span data-total="{p["id"]}">{money(p["total"])}</span> <span class="togo" hidden></span><br><span class="mktchip">Prices: <span class="mkt">US Normal · Alliance</span></span><br><span class="feeline" data-fees='{_j.dumps({str(b):v for b,v in p["fees"].items()})}'></span></span></div>
  {MACRO_BANNER if p.get("macros") else ""}
  <div class="brk" role="group" aria-label="Skill range" data-p="{p["id"]}"><button class="opt sm" type="button" data-b="1" aria-pressed="true">1–150</button><button class="opt sm" type="button" data-b="2" aria-pressed="false">150–225</button><button class="opt sm" type="button" data-b="3" aria-pressed="false">225–300</button><button class="opt sm" type="button" data-b="all" aria-pressed="false">All</button><span class="muted brhint">{"Each range ends at a training stop." if p.get("secondary") else "Each range ends in a Legacy point."} The steps, shopping list, cost and exports follow the range you pick.</span></div>
  <div class="skillbox"><label for="sk-{p["id"]}">Your current {p["name"]} skill</label><input id="sk-{p["id"]}" class="skill" data-p="{p["id"]}" type="number" inputmode="numeric" min="1" max="300" placeholder="1"><button class="opt sm reset" type="button" data-p="{p["id"]}">Start over</button><span class="skstat muted" aria-live="polite">Enter your skill and the guide jumps to your range, and the steps and shopping list shrink to what's left.</span></div>
</div></section>
<section class="band pbody"><div class="wrap">
  <div class="sellcard"><h3>Sell what you make</h3><p class="netline"></p><div class="sellwhere"></div></div>
  <div class="cols">
    <div><h3>Buy from the auction house</h3>{item_table(p["ah"])}<p class="muted livehint">Tap an item for its live price. Trend: daily prices on your auction house, compared with the 7-day average.</p>
      <div class="exp"><button class="copy sm" type="button" data-exp="auctionator" data-p="{p["id"]}">Copy Auctionator list</button><button class="copy sm alt" type="button" data-exp="text" data-p="{p["id"]}">Copy as text list</button></div>
      <p class="muted">Auctionator: open the auction house, go to the Shopping tab, click Import and paste. The text list (one "quantity item" per line) works with addons that take pasted lists.</p><p class="muted">{p["ah_note"]}</p></div>
    <div><h3>Buy from a vendor</h3>{item_table(p["vendor"], True)}<p class="muted">{p["vendor_note"]}</p></div>
  </div>
  {box}
  <h3>{steps_h}</h3>
  {steps_table(p)}
  {alt_html}
  <ul class="muted legend">
    <li><span class="keep" style="margin-left:0">{gicon("keep")}Keep</span> Don't sell or vendor what this step makes. A later step or your bags need it.</li>
    <li><span class="rcp" style="margin-left:0">{gicon("recipe")}Recipe</span> The trainer doesn't teach it, so you buy or find it.</li>
    <li><span class="anvil" style="margin-left:0">{ANVIL_SVG}Anvil</span> Needs an anvil nearby.</li>
    <li><span class="star" aria-hidden="true">{gicon("legacy")}</span> Legacy point.</li>
    <li><span class="chev legchev" aria-hidden="true"></span> This row has a tip. Click the row to open it.</li>
  </ul>
  <p class="muted">Tap a Keep or Recipe tag for details. Materials and training are shown separately: training covers rank training plus every recipe fee we could confirm for Forever.</p>
  {tips}
  {trainer_table(p["id"])}
</div></section>'''
    if p.get('macros'): sec += '\n' + macro_section
    panels.append(f'<div class="panel" id="{p["id"]}" role="tabpanel" aria-labelledby="t-{p["id"]}" hidden>\n{sec}\n</div>')

# ---- Mining (a gathering profession): no recipes or shopping list. Ore skill levels from the WoW: Forever
# mining page on warcraft.wiki.gg (Gold from Classic); zones follow Classic's node spawns.
MINE_BANDS = [  # (from, to, ores, alliance zones, horde zones (None = same), note)
 (1, 65, 'Copper', 'Elwynn Forest, Dun Morogh, Darkshore', 'Durotar, Mulgore, Tirisfal Glades',
  'Learn Journeyman from skill 50 (level 10), or you stop at 75.'),
 (65, 125, 'Tin and Silver, plus Copper until about 100', 'Westfall, Redridge Mountains, Loch Modan, Wetlands',
  'The Barrens, Silverpine Forest, Stonetalon Mountains, Hillsbrad Foothills',
  'Silver veins are rare. Mine every one you see: they give skill to 175.'),
 (125, 155, 'Iron', 'Arathi Highlands, Thousand Needles, Desolace, Stranglethorn Vale, Alterac Mountains', None,
  'Learn Expert at 125 (level 20).'),
 (155, 175, 'Iron and Gold', 'Arathi Highlands, Thousand Needles, Desolace, Stranglethorn Vale, Dustwallow Marsh', None,
  'Gold veins sit among the Iron ones and give skill to 250.'),
 (175, 230, 'Mithril', 'Badlands, Searing Gorge, The Hinterlands, Tanaris, Feralas, Azshara', None,
  'Learn Artisan from skill 200 (level 35), or you stop at 225.'),
 (230, 245, 'Mithril and Truesilver', 'Badlands, Searing Gorge, The Hinterlands, Tanaris, Feralas, Azshara', None,
  'Truesilver veins appear where Mithril does, but rarely.'),
 (245, 275, 'Small Thorium', "Un'Goro Crater, Felwood, Winterspring, Burning Steppes, Silithus, Western Plaguelands", None,
  'Thorium veins are a guaranteed point until 270.'),
 (275, 300, 'Small and Rich Thorium', "Un'Goro Crater, Winterspring, Silithus, Eastern Plaguelands, Burning Steppes", None,
  'Rich Thorium is a guaranteed point until 300, so it carries you to the end.'),
]
MINE_ORES = [  # (vein, guaranteed, likely, unlikely, none)
 ('Copper', 1, 25, 50, 100), ('Tin', 65, 90, 115, 165), ('Silver', 75, 100, 125, 175), ('Iron', 125, 150, 175, 225),
 ('Gold', 155, 175, 200, 250), ('Mithril', 175, 200, 225, 275), ('Truesilver', 230, 255, 280, 330),
 ('Small Thorium', 245, 270, 295, 345), ('Rich Thorium', 275, 300, 325, 375)]
MINE_SMELT = [  # (bar, learn at, gives skill until (None = never), what it uses)
 ('Copper Bar', 1, 70, '1 Copper Ore'), ('Tin Bar', 65, 75, '1 Tin Ore'), ('Bronze Bar', 65, 115, '1 Copper Bar + 1 Tin Bar, makes 2'),
 ('Silver Bar', 75, 125, '1 Silver Ore'), ('Iron Bar', 125, 140, '1 Iron Ore'), ('Gold Bar', 155, 185, '1 Gold Ore'),
 ('Steel Bar', 165, None, '1 Iron Bar + 1 Coal'), ('Mithril Bar', 175, None, '1 Mithril Ore'),
 ('Truesilver Bar', 230, None, '1 Truesilver Ore'), ('Thorium Bar', 250, None, '1 Thorium Ore'),
 ('Azerothium Bar', 275, None, '2 Pitchblende + 1 Coal (Forever only)')]
MINE_PAIRS = [  # ore -> bar, bars per ore, extra cost per bar in copper (Coal is 5s from Mining suppliers)
 ('Copper Ore', 'Copper Bar', 1), ('Tin Ore', 'Tin Bar', 1), ('Silver Ore', 'Silver Bar', 1), ('Iron Ore', 'Iron Bar', 1),
 ('Gold Ore', 'Gold Bar', 1), ('Mithril Ore', 'Mithril Bar', 1), ('Truesilver Ore', 'Truesilver Bar', 1), ('Thorium Ore', 'Thorium Bar', 1)]
_MBARS = ['Copper Bar','Bronze Bar','Silver Bar','Iron Bar','Steel Bar','Mithril Bar','Thorium Bar']
_muse = {}
for _p in profs:
    for _st in _p['steps']:
        if _st[0] == 'T': continue
        for _k, _q in step_mats(_p, _st).items():
            if _k in _MBARS: _muse.setdefault(_p['id'], {})[_k] = _muse.get(_p['id'], {}).get(_k, 0) + _q
_mprofs = [p for p in profs if p['id'] in _muse and sum(_muse[p['id']].values()) > 20]
def _mzones(a, h):
    if not h: return E(a)
    return f'<span data-only="alliance">{E(a)}</span><span data-only="horde" hidden>{E(h)}</span>'
_mrows = ''.join(
    f'<tr class="step" data-s="{a}" data-e="{b}"><td>{a}–{b}</td><td>{E(o)}</td><td>{_mzones(za, zh)}</td><td>{E(n)}</td></tr>'
    for a, b, o, za, zh, n in MINE_BANDS)
_mrows += '<tr class="step" data-s="300" data-e="301"><td>300</td><td>Heavy Thorium</td><td>Mount Hyjal</td><td>Forever only. Needs 300, gives no more skill, and smelts into Heavy Thorium Bars.</td></tr>'
_orows = ''.join(f'<tr><td>{E(n)}</td><td class="n">{a}</td><td class="n">{b}</td><td class="n">{c}</td><td class="n">{d}</td></tr>' for n, a, b, c, d in MINE_ORES)
_srows = ''.join(
    f'<tr><td>{RD.item_icon(bar)}<span class="nm">{E(bar)}</span></td><td class="n">{at}</td><td class="n">{(str(at) + "–" + str(to)) if to else "Never"}</td><td>{E(use)}</td></tr>'
    for bar, at, to, use in MINE_SMELT)
_brows = ''.join(
    f'<tr><td>{RD.item_icon(bar)}<span class="nm">{E(bar)}</span></td>' + ''.join(f'<td class="n">{_muse[p["id"]].get(bar) or "—"}</td>' for p in _mprofs) + '</tr>'
    for bar in _MBARS if any(_muse[p['id']].get(bar) for p in _mprofs))
_prows = ''.join(
    f'<tr data-ore="{E(o)}" data-bar="{E(b)}" data-per="{k}"><td>{RD.item_icon(o)}<span class="nm">{E(o)}</span></td><td class="n mo">—</td><td class="n mb">—</td><td class="mv">—</td></tr>'
    for o, b, k in MINE_PAIRS)
mining_panel = f'''<div class="panel" id="mining" role="tabpanel" aria-labelledby="t-mining" hidden>
<section class="phead th-mining"><span class="wm" aria-hidden="true">{gicon("mining", "wmsvg")}</span><div class="wrap">
  <div class="sec-head"><h2>{picon("mining", "pimg lg")}Mining</h2><span>1–300 · gathering<br><span class="mktchip">Prices: <span class="mkt">US Normal · Alliance</span></span></span></div>
  <div class="skillbox"><label for="sk-mining">Your current Mining skill</label><input id="sk-mining" class="mskill" type="number" inputmode="numeric" min="1" max="300" placeholder="1"><span class="mstat muted" aria-live="polite">Enter your skill to see which ore still gives you points and where to find it.</span></div>
</div></section>
<section class="band pbody"><div class="wrap">
  <div class="box"><h4>A gathering profession</h4><p style="margin:0">Mining takes one of your two profession slots and doesn't give Legacy points. You level it by mining veins, not by crafting, so there's no shopping list: the table below names the ore that still gives you points at each skill and where to find it. Cast Find Minerals from your spellbook to show veins on the minimap, and keep a Mining Pick in your bags.</p></div>
  <h3>Where to mine</h3>
  <table class="stack mining"><thead><tr><th>Skill</th><th>Mine</th><th>Where (<span class="facname">Alliance</span>)</th><th>Notes</th></tr></thead><tbody>{_mrows}</tbody></table>
  <p class="muted">Low zones list your faction's starting areas. From 125 the zones are shared by both factions. Forever's new zones may have veins too; this list follows Classic's.</p>
  <h3>When each vein gives a point</h3>
  <table class="stack"><thead><tr><th>Vein</th><th class="n">Always, from</th><th class="n">Usually, from</th><th class="n">Sometimes, from</th><th class="n">Never, from</th></tr></thead><tbody>{_orows}</tbody></table>
  <p class="muted">Skill levels from the WoW: Forever mining page on warcraft.wiki.gg. Gold isn't listed there, so its levels are Classic's.</p>
  <h3>Training</h3>
  <table class="stack"><thead><tr><th>Rank</th><th class="n">Learn from skill</th><th class="n">Character level</th><th class="n">Cost</th><th class="n">Skill cap</th></tr></thead><tbody>
    <tr><td>Apprentice</td><td class="n">1</td><td class="n">—</td><td class="n">10c</td><td class="n">75</td></tr>
    <tr><td>Journeyman</td><td class="n">50</td><td class="n">10</td><td class="n">5s</td><td class="n">150</td></tr>
    <tr><td>Expert</td><td class="n">125</td><td class="n">20</td><td class="n">50s</td><td class="n">225</td></tr>
    <tr><td>Artisan</td><td class="n">200</td><td class="n">35</td><td class="n">5g</td><td class="n">300</td></tr>
  </tbody></table>
  <p class="muted">Train each rank as soon as you can, so a vein never gives you nothing because you're at the cap. The same trainer also teaches each new Smelt recipe when you reach its skill.</p>
  <h3>Smelting for skill</h3>
  <p>Smelting ore at a forge gives Mining skill too, but only for the early bars. Past 185 every point comes from veins.</p>
  <table class="stack"><thead><tr><th>Bar</th><th class="n">Learn at</th><th class="n">Gives skill</th><th>Uses</th></tr></thead><tbody>{_srows}</tbody></table>
  <p><b>Lodestone</b> is new in Forever and also under Mining. Trainers teach it from skill 20 (1s), and it takes 1 Rough Stone and 1 Copper Bar. It's a camp item, not a bar: placed at your campfire, it gives everyone sitting nearby a melee attack power buff. It stops giving skill at 25, so make one for the buff, not to level.</p>
  <p class="muted">Smelting levels from the WoW: Forever mining page on warcraft.wiki.gg. Smelt Dark Iron needs the Black Forge in Blackrock Depths.</p>
  <h3>Sell the ore or the bars?</h3>
  <p>What one ore is worth on your auction house, raw or smelted. Smelting is free once you know the recipe, so sell whichever is worth more.</p>
  <table class="stack mpairs"><thead><tr><th>Ore</th><th class="n">Ore</th><th class="n">As a bar</th><th>Better</th></tr></thead><tbody>{_prows}</tbody></table>
  <p class="muted mpnote">Prices are the auction price before the 5% cut, which you pay either way. Prices for ore are new to the site and fill in after the next refresh.</p>
  <h3>Bars the crafting guides use</h3>
  <p>If you level one of these too, these are the bars its route needs from 1 to 300, so keep that many before you sell.</p>
  <table class="stack"><thead><tr><th>Bar</th>{"".join(f'<th class="n"><a class="plink" href="#{p["id"]}">{p["name"]}</a></th>' for p in _mprofs)}</tr></thead><tbody>{_brows}</tbody></table>
  {trainer_table("mining")}
</div></section>
</div>'''
panels.append(mining_panel)

def _cell(p,b):
    best=min(CRAFT,key=lambda q:q['bt'][b])['id']==p['id']
    return f'<td class="n" data-l="{["to 150","150–225","225–300"][b-1]}">~<span data-bt="{p["id"]}:{b}">{money(p["bt"][b])}</span>{"<span class=badge>Cheapest</span>" if best else ""}</td>'
cost_rows = ''.join(
    f'<tr data-prof="{p["id"]}"><td><a class="plink" href="#{p["id"]}">{picon(p["id"])}{p["name"]}</a></td>{_cell(p,1)}{_cell(p,2)}{_cell(p,3)}<td class="n" data-l="Total">~<span data-all="{p["id"]}">{money(p["all"])}</span></td><td class="n" data-l="After selling"><span data-net="{p["id"]}">—</span></td><td class="n" data-l="Training">{money(sum(v[0] for v in p["fees"].values()))}{f'<small class=muted> +{sum(v[1] for v in p["fees"].values())} not listed</small>' if sum(v[1] for v in p["fees"].values()) else ""}</td></tr>'
    for p in order)

MK_GROUPS = _jj.load(open('/home/claude/legacycrafting/data/items.json')).get('market', {})
MK_PROF = {'Herbalism': 'herbalism', 'Mining': 'mining', 'Skinning': 'skinning', 'Leatherworking': 'leatherworking', 'Transmutes': 'alchemy', 'Blacksmithing': 'blacksmithing', 'Engineering': 'engineering',
           'Tailoring': 'tailoring', 'Alchemy': 'alchemy', 'Enchanting': 'enchanting'}
def _mkcard(g, items):
    ico = MK_PROF.get(g)
    img = f'<img class="pimg" src="icons/prof/{ico}.jpg" alt="" width="30" height="30" onerror="this.remove()">' if ico else ''
    return (f'<section class="mkcard"><h3>{img}{g}</h3>'
            f'<div class="mkhead" aria-hidden="true"><span>Item</span><span>Price today</span><span>Last 7 days</span><span></span></div>'
            f'<div class="mkrows" data-grp="{g}"></div></section>')
market_panel = f'''<section class="band panel" id="market" role="tabpanel" aria-labelledby="t-market" hidden><div class="wrap">
  <h2>Market</h2>
  <p class="mktline">Prices from the <b class="mkt">US Normal · Alliance</b> auction house, refreshed every 3 hours. Last update: <time class="updated">—</time>. Machine-readable prices for every auction house, in copper: <a href="data/prices.json">prices.json</a>.</p>
  <h3>Daily flips</h3>
  <p class="mkintro">Items that sell at least 10 a day and whose cheapest listing is at or below 75% of their 7-day median price, with at least 1s profit each and at least 5g in total. The total counts the cheap listings or a day's sales, whichever is smaller. Buy the cheap ones and relist near the median. Profit is per item after the 5% auction cut, before the deposit, and assumes the price returns to its median, which it may not.</p>
  <div class="flips" id="flips"><div class="flipsbody"></div><p class="flipbar"><button type="button" class="crmore" id="flipcopy" hidden>Copy Auctionator list</button> <span class="muted" id="flipmsg" role="status"></span></p></div>
  <h3>Patterns and plans</h3>
  <p class="mkintro">Recipe items for sale on this auction house, most valuable first, with their price over the last 30 days. Most valuable means the 30-day median, or while history builds, the lower of the lowest listing and its usual price on the other auction houses. The percentage compares the lowest listing with the 30-day median, and a red note marks a listing at three or more times what the pattern costs elsewhere. The last column shows how many crafts it takes for the profit to cover the pattern, buying materials at today's prices and selling the craft here. Under it is how many of the crafted item sell per day on this auction house. Enchants and soulbound crafts can't be sold on the auction house, so they have no number.</p>
  <div class="patterns" id="patterns"><div class="crmode patprof" id="patprof" role="group" aria-label="Profession"></div><div class="patbody"></div><p class="flipbar"><button type="button" class="crmore" id="patmore" hidden>Show all</button></p></div>
  <h3>Leveling materials</h3>
  <p class="mkintro">Materials the profession leveling guides use, compared with their average over the last week.</p>
  <div class="dash two">
    <div class="dpanel deals" id="deals"><h3>Deals today</h3><p class="muted dnote"></p><ul class="dlist"></ul></div>
    <div class="dpanel" id="risers"><h3>Prices climbing</h3><p class="muted dnote"></p><ul class="dlist"></ul></div>
  </div>
  <h3>Endgame goods</h3>
  <p class="mkintro">What raiders and crafters buy at level 60, by profession, most valuable first. Each item's price today is set against its last 7 days, so you can see when it's worth posting and when to hang on to it.</p>
  <ul class="mklegend">
    <li><span class="tt sell">Sell now</span> At least 15% above its 7-day average, and still selling.</li>
    <li><span class="tt hold">Hold</span> 10% or more below its average. Keep yours, or buy some cheap.</li>
    <li><span class="tt mid">Normal</span> In its usual range.</li>
  </ul>
  <p class="muted mknote" id="mknote"></p>
  <div class="mkgrid">{''.join(_mkcard(g, it) for g, it in MK_GROUPS.items())}</div>
  <script type="application/json" id="mkitems">{_jj.dumps(MK_GROUPS, ensure_ascii=False)}</script>
</div></section>'''

CRAFT_RECIPES = _jj.load(open('/home/claude/legacycrafting/data/craft.json'))
CRAFT_NAMES = {'alchemy': 'Alchemy', 'blacksmithing': 'Blacksmithing', 'enchanting': 'Enchanting', 'engineering': 'Engineering',
               'leatherworking': 'Leatherworking', 'tailoring': 'Tailoring'}
def _crcard(pid):
    return (f'<section class="mkcard crcard"><h3><img class="pimg" src="icons/prof/{pid}.jpg" alt="" width="30" height="30">{CRAFT_NAMES[pid]}</h3>'
            f'<div class="crhead" aria-hidden="true"><span>Craft</span><span>Materials</span><span>Sells for</span><span>Profit</span></div>'
            f'<div class="crrows" data-prof="{pid}"></div><button type="button" class="crmore" data-prof="{pid}" hidden></button></section>')
craft_panel = f'''<section class="band panel" id="crafting" role="tabpanel" aria-labelledby="t-crafting" hidden><div class="wrap">
  <h2>Crafting for profit</h2>
  <p class="mktline">Prices from the <b class="mkt">US Normal · Alliance</b> auction house, refreshed every 3 hours.</p>
  <p class="mkintro">Endgame crafts that sell on the auction house, best profit first. Materials are priced as if you buy them all at today's auction prices (vendor items at the vendor's price), and the sale is after the 5% auction cut. If you gather your own materials, you keep more. Tap a craft to see what goes into it.</p>
  <p class="mkintro">Crafts on a cooldown, like transmutes, Mooncloth and the Salt Shaker, also show their profit per day, since you can only make one each time the cooldown ends.</p>
  <div class="crmode" role="group" aria-label="Where the materials come from">
    <button type="button" data-mode="buy" aria-pressed="true">Buying materials</button>
    <button type="button" data-mode="own" aria-pressed="false">Using my own materials</button>
  </div>
  <label class="crcdt"><input type="checkbox" id="crnocd"> Hide recipes with a cooldown</label>
  <p class="muted crmodenote" id="crmodenote"></p>
  <div class="mkgrid crgrid">{''.join(_crcard(p) for p in CRAFT_NAMES if CRAFT_RECIPES.get(p))}</div>
  <script type="application/json" id="crdata">{_jj.dumps(CRAFT_RECIPES, ensure_ascii=False, separators=(',', ':'))}</script>
</div></section>'''

tabs = [('costs','All professions')] + [(p['id'], p['name']) for p in order] + [(p['id'], p['name']) for p in SECONDARY] + [('mining', 'Mining')]
nav_tabs = tabs
nav = '<nav class="tabs" aria-label="Profession leveling"><div class="scroll" role="tablist">' + ''.join(
    f'<a href="#{i}" role="tab" id="t-{i}" aria-controls="{i}" aria-selected="{"true" if i=="costs" else "false"}">{n}</a>' for i,n in nav_tabs) + '</div></nav>'

hero = f'''<header class="band hero photo">
  <div class="wrap">
    <div>
      <span class="tag">WoW Forever · Legacy points</span>
      <h1>Crafting professions to 300, the cheap way</h1>
      <p>Shopping lists, step-by-step recipes and training stops for all six crafting professions, plus Cooking and First Aid and one-key enchanting macros. Each crafting profession gives a Legacy point at 150, 225 and 300, so that's 18 points to collect.</p>
      <div class="facts"><span class="f-pts"><small>Legacy points</small><b>18</b><em>3 per profession, at skill 150, 225 and 300</em></span><span class="f-cheap"><small>Cheapest point</small><span class="f-prof"><img class="pimg" id="f-cheapimg" src="icons/prof/{order[0]['id']}.jpg" alt="" width="36" height="36"><span><span id="f-cheapname">{order[0]['name']}</span> to 150</span></span><b>~<span id="f-cheap">{money_round(order[0]['total'])}</span></b></span><span class="f-all"><small>All six to 300</small><span class="f-icons">{"".join(picon(p['id']) for p in order)}</span><b>~<span id="f-all">{money_round(grand)}</span></b><em>Materials only, before you sell the leftovers</em></span></div>
      <a class="herocta" href="#addon">Get the in-game companion addon</a>
    </div>
  </div>
  <span class="herocredit">Art: <a href="https://kalponic-studio.itch.io/painterly-battle-backgrounds">Kalponic Studio, CC0</a></span>
</header>'''

overview = f'''<section class="band panel" id="costs" role="tabpanel" aria-labelledby="t-costs"><div class="wrap">
  <h2>What each Legacy point costs</h2>
  <p class="mktline">Prices from the <b class="mkt">US Normal · Alliance</b> auction house. Playing somewhere else? Totals will differ; the <a href="#addon">in-game addon</a> uses your own market's prices.</p>
  <p>Only the six crafting professions give Legacy points: one each at skill 150, 225 and 300. Gathering professions, Cooking and First Aid don't count, though Cooking and First Aid have their own guides in the tabs. Each column is the materials for that range, so you can grab the cheap points first. Click a profession for its full guide.</p>
  <p class="nextpt" id="nextpt"></p>
  <div class="dash two">
    <div class="dpanel" id="nextpts"><h3>Next Legacy point</h3><p class="muted dnote"></p><ul class="dlist"></ul></div>
    <div class="dpanel" id="sellers"><h3>Fastest-selling leftovers</h3><p class="muted dnote"></p><ul class="dlist"></ul></div>
  </div>
  <table class="stack ovw"><thead><tr><th>Profession</th><th class="n">To 150</th><th class="n">150–225</th><th class="n">225–300</th><th class="n">Materials total</th><th class="n" title="Materials minus what the crafts you don\'t need sell for">After selling</th><th class="n">Training &amp; recipes</th></tr></thead><tbody>{cost_rows}</tbody></table>
  <p class="muted">Auction house prices from the US Normal (PvE) <span class="facname">Alliance</span> auction house as of <b class="asof">December 3, 2026</b>, refreshed every 3 hours from Blizzard's own auction data. "Sells ~N/day" is an estimate from hourly snapshots: auctions that disappeared before expiring, some of which were cancelled rather than bought. Tap any auction house item in a guide for its live price. Prices move through the day, so check your own auction house before buying. Vendor items use Classic vendor prices. Materials columns don't include training. The last column adds up rank training (5s, 50s, 5g) and the recipe fees we could confirm for Forever on timesaver.gg; fees still unlisted there are counted as "not listed", not guessed. Tools like the Blacksmith Hammer aren't included. A few rare materials (pearls, shards, rods, some gems) had no price data, so their prices are estimates marked <i>est.</i> until the daily refresh finds real ones. Material counts follow the wow-professions.com Forever guides.</p>
  <h3>Every profession, the same rhythm</h3>
  <p>Train <b>Journeyman</b> (5s, level 10+) at 75, <b>Expert</b> (50s, level 20+) at 150 and <b>Artisan</b> (5g, level 35+) by 225, or you stop gaining points. Blacksmithing and Tailoring need Expert a little early, at 140. Engineering, Leatherworking, Blacksmithing and Tailoring need Artisan before 225 because their next recipe is Artisan-only. Artisan trainers are out in the world, not in the capitals. The training stops are marked in gold in each guide's steps.</p>
</div></section>'''

import re as _re_v
import hashlib as _hl
ADDON_PNG_V = _hl.md5(open('/home/claude/legacycrafting/addon.png','rb').read()).hexdigest()[:8]  # new screenshot = new URL, so browsers don't show a cached old one
ADDON_VER = _re_v.search(r'## Version: (\S+)', open('/home/claude/addon/LegacyCrafting/LegacyCrafting.toc').read()).group(1)
ADDON_ZIP = 'https://legacycraftingguide.com/downloads/LegacyCrafting.zip'
ADDON_CF = 'https://www.curseforge.com/wow/addons/legacy-crafting-companion'
def _addon_date():
    import subprocess, filecmp, datetime, zoneinfo
    src, repo = '/home/claude/addon/LegacyCrafting', '/home/claude/legacycrafting/addon/LegacyCrafting'
    try:
        c = filecmp.dircmp(src, repo)
        changed = bool(c.diff_files or c.left_only)
    except Exception:
        changed = True
    if changed:
        d = datetime.datetime.now(zoneinfo.ZoneInfo('America/Los_Angeles')).date()
    else:
        out = subprocess.run(['git','-C','/home/claude/legacycrafting','log','-1','--format=%cs','--','addon'], capture_output=True, text=True).stdout.strip()
        d = datetime.date.fromisoformat(out) if out else datetime.date.today()
    return d.strftime('%B ') + str(d.day) + d.strftime(', %Y')
ADDON_DATE = _addon_date()
addon_section = f'''<section class="band addon" id="addon"><div class="wrap">
  <div class="addon-grid">
    <div>
      <span class="tag">In-game addon</span>
      <h2>Legacy Crafting Companion</h2>
      <p>A crafting companion for WoW: Forever. It shows what your recipes are worth on your own auction house, keeps track of your cooldowns, and, if you're leveling, walks you through this guide's route step by step.</p>
      <ul class="addon-list">
        <li><b>Profit for every recipe you know.</b> Ranks your recipes by profit per craft at today's prices, at any skill level, with a minimum-profit slider. Scan just the recipes you care about, or all of them.</li>
        <li><b>Cooldowns.</b> Transmutes, Mooncloth and anything else on a timer, ready or how long to go.</li>
        <li><b>Your own realm's prices.</b> At the auction house, Scan prices looks them up. With Auctionator installed, its prices are used and one click sends a shopping list to it.</li>
        <li><b>Bank and guild bank.</b> Knows what you've stored, and pulls what you need into your bags in one click.</li>
        <li><b>Sell what you make.</b> What each craft brings at the auction house and at a vendor, the better one highlighted. You decide where to sell.</li>
        <li><b>Optional leveling route.</b> The Level up tab follows this guide: the next recipe and how many, which trainer to visit (with a guide arrow and a Target &amp; mark button), and a shopping list that knows your bags.</li>
        <li><b>Step alerts.</b> When the route's recipe takes you to the end of its step, one alert names the next recipe. Crafting anything else never triggers it, and you can switch it off.</li>
        <li><b>Export for AI assistants.</b> Type <code>/lc export</code> for a copyable summary of your professions, gold, bags, bank and known recipes. Paste it into Claude or another assistant and ask what to craft or sell.</li>
      </ul>
      <p class="dlrow"><a class="dl" href="{ADDON_CF}" target="_blank" rel="noopener">Get it on CurseForge</a></p>
      <p class="muted addon-upd">Last updated {ADDON_DATE}</p>
      <p class="muted">For WoW: Forever. No other addons needed; Auctionator is optional. English game client.</p>
      <h3>Install</h3>
      <p>The easiest way is the CurseForge app: search for <b>Legacy Crafting Companion</b>, install it, and the app keeps it up to date. To install by hand instead:</p>
      <ol class="addon-steps">
        <li>On the CurseForge page, download the latest file and unzip it so you have a <code>LegacyCrafting</code> folder.</li>
        <li>Put that folder in <code>World of Warcraft\\_forever_\\Interface\\AddOns</code>.</li>
        <li>Start the game, or type <code>/reload</code> if it's running. Open it with <code>/lc</code> or the minimap button.</li>
      </ol>
      <p class="muted">Updating by hand: download the new file from CurseForge, replace the folder and type <code>/reload</code>. Source on <a href="https://github.com/Veggys/LegacyCrafting/tree/main/addon/LegacyCrafting">GitHub</a>.</p>
    </div>
    <figure class="addon-shot"><img src="addon.png?v={ADDON_PNG_V}" width="569" height="984" alt="The Legacy Crafting Companion window in game at Tailoring 150: the next step (reach level 20 for Expert Tailoring), the shopping list with auction and vendor prices, and the sell list comparing auction and vendor prices" loading="lazy"><figcaption>The window beside the game, at Tailoring 150.</figcaption></figure>
  </div>
</div></section>'''

notes = '''<section class="band" id="notes" style="border-top:1px solid var(--line)"><div class="wrap">
  <h2 style="font-size:28px">Notes</h2>
  <p>Prices come from the auction house you pick at the top (US or EU, Normal, PvP, RP or RP-PvP, Alliance or Horde), last refreshed <span class="asof">December 3, 2026</span>, and updated every 3 hours straight from Blizzard's auction house data. Each price is the average of the cheapest 15% of units listed (at least 20 for materials, 3 for gear), so one lucky listing doesn't skew it. If an item has no listings in your market, the US Normal price is used. Vendor prices don't change. "After selling" counts only the crafts you don't need for later steps, at the auction price after the 5% cut or the vendor price, whichever is higher. Each profession lists both prices so you can choose; auction listings cost a deposit and take time to sell, so treat it as a best case. Craft counts with a ~ are estimates where a guide step was split at a training stop or a Legacy point. Prices marked est. are estimates for rare items with no price data yet. Material counts come from the <a href="https://www.wow-professions.com/forever" style="color:var(--green)">wow-professions.com Forever leveling guides</a>; Cooking and First Aid routes follow Wowhead's Forever guides, checked against each recipe's skill colors in the Forever client data. Header art from Kalponic Studio's <a href="https://kalponic-studio.itch.io/painterly-battle-backgrounds" style="color:var(--green)">Painterly Battle Backgrounds</a> (CC0). Profession header textures from <a href="https://ambientcg.com" style="color:var(--green)">ambientCG</a> and <a href="https://polyhaven.com" style="color:var(--green)">Poly Haven</a>, and the Enchanting nebula from the Wenrexa space backgrounds pack on OpenGameArt, all CC0. Icons by Lorc and Delapouite from <a href="https://game-icons.net" style="color:var(--green)">game-icons.net</a>, licensed <a href="https://creativecommons.org/licenses/by/3.0/" style="color:var(--green)">CC BY 3.0</a> and recolored. The enchanting macro uses Forever's modern professions window. If a patch renames that window, the macro will stop working until it's updated.</p>
  <p class="muted">Vendor and trainer positions come from the <a href="https://github.com/cmangos/classic-db">CMaNGOS Classic database</a> (GPL-3.0), converted to map coordinates, plus published coordinates for NPCs that exist only in WoW: Forever. Machine-readable: <a href="data/npcs.json">npcs.json</a>. This site and the Legacy Crafting Companion addon are free software under the <a href="https://github.com/Veggys/LegacyCrafting/blob/main/LICENSE">GPL-3.0</a>. World of Warcraft is a trademark of Blizzard Entertainment; this project isn't affiliated with Blizzard.</p>
</div></section>'''

extra_css = '''<style>
.mktline{color:var(--muted);margin-top:10px}.mktline b{color:var(--ink,inherit)}
.mktchip{font-size:12px;color:var(--muted)}
.netline{font-size:13px}.netline:empty+br{display:none}.sellwhere{font-size:12.5px;color:var(--muted);display:inline-block;max-width:46ch;line-height:1.45}.sellwhere:empty+br{display:none}.sellwhere b{color:var(--green);font-weight:600}.sellwhere .few{color:var(--gold,#d8b26a);font-size:11.5px}.sellwhere .pace{color:var(--muted);font-size:11.5px;white-space:nowrap}.sellwhere .pace.slow{color:var(--gold,#d8b26a)}.addon-upd{margin-top:-6px}.profit{color:var(--green);font-weight:600}
.mtip{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--green);border-radius:8px;padding:10px 14px}
.herocta{display:inline-block;margin-top:22px;padding:10px 16px;border-radius:10px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.28);color:#fff;font-weight:600;text-decoration:none;backdrop-filter:blur(4px)}
.herocta:hover{background:rgba(255,255,255,.2)}
.addon{background:var(--card);border-top:1px solid var(--line)}
.addon-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,.75fr);gap:40px;align-items:start}
@media(max-width:860px){.addon-grid{grid-template-columns:1fr}}
.addon .tag{display:inline-block;color:var(--green);font-weight:700;font-size:14px;margin-bottom:8px}
.addon-list{padding-left:20px;margin:14px 0 22px}.addon-list li{margin:8px 0;line-height:1.5}
.addon-steps{padding-left:22px}.addon-steps li{margin:6px 0;line-height:1.5}
a.dl{display:inline-flex;align-items:baseline;gap:10px;padding:13px 20px;border-radius:12px;background:var(--green);color:#06210e;font-weight:800;font-size:17px;text-decoration:none}
a.dl span{font-weight:600;font-size:13px;opacity:.75}
a.dl:hover{filter:brightness(1.08)}
a.dl:focus-visible,.herocta:focus-visible{outline:3px solid var(--gold);outline-offset:3px}
.addon-shot{margin:0;position:sticky;top:70px}.addon-shot img{width:100%;height:auto;border-radius:12px;border:1px solid var(--line);box-shadow:0 18px 40px rgba(0,0,0,.35)}
.addon-shot figcaption{font-size:13px;color:var(--muted);margin-top:8px;text-align:center}
@media(max-width:860px){.addon-shot{position:static;max-width:360px;margin:0 auto}}
.tabs .scroll{scrollbar-width:none}.tabs .scroll::-webkit-scrollbar{display:none}
.tabs a{padding:0 12px;font-size:15px}
@media(min-width:700px){.tabs .scroll{flex-wrap:wrap;overflow:visible;max-width:1240px;padding:0 max(2vw,12px);gap:0}}
.plink{color:var(--ink);text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
.plink:hover{text-decoration-color:var(--green)}
a.live{color:var(--ink);text-decoration:underline dotted var(--green);text-underline-offset:3px}
a.live::after{content:" ↗";color:var(--green);font-size:12px}
a.live:hover,a.live:focus-visible{color:var(--green)}
.copy.sm{min-height:44px;padding:0 12px;font-size:13px;white-space:nowrap}
.trainers td{vertical-align:middle}
@media(min-width:601px){table.stack:not(.trainers) td:first-child{white-space:nowrap}}
.skillbox{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin-top:18px;padding:14px 16px;border-radius:12px;background:var(--card)}
.skillbox label{font-weight:600}
.skillbox input{width:96px;min-height:44px;font:16px Inter,system-ui,sans-serif;padding:0 12px;border-radius:10px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink)}
.skillbox input:focus-visible{outline:2px solid var(--green);outline-offset:1px}
.opt.sm{min-height:44px;font-size:14px;padding:0 14px}
.skstat{flex-basis:100%;margin:0}
tr.step.done td,tr.train.done td{opacity:.42}
tr.step.cur td{background:color-mix(in srgb,var(--green) 14%,transparent)}
tr.step.cur td:first-child{box-shadow:inset 3px 0 0 var(--green)}
.togo{font-weight:600;color:var(--ink)}
.exp{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
.copy.alt{background:var(--band)}
td.trend{white-space:nowrap}
.spark{vertical-align:middle;margin-right:6px}
.tt{font-size:12px;font-weight:600;padding:1px 7px;border-radius:999px;white-space:nowrap}
.tt.lo{background:color-mix(in srgb,var(--green) 20%,transparent)}
.tt.hi{background:color-mix(in srgb,#d9822b 24%,transparent)}
.tt.mid,.tt.new{color:var(--muted)}
[hidden]{display:none!important}
.nbtn{margin-left:6px;font:600 12px Inter,system-ui,sans-serif;padding:2px 10px;min-height:30px;border-radius:999px;border:1px solid var(--line);background:var(--bg);color:var(--ink);cursor:var(--curp,pointer);vertical-align:1px}
.nbtn::after{content:" +";color:var(--muted)}.nbtn[aria-expanded=true]::after{content:" −"}
.nbtn:focus-visible{outline:2px solid var(--green);outline-offset:1px}
.chev{float:right;margin-left:10px;width:30px;height:30px;border-radius:50%;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);cursor:var(--curp,pointer);display:inline-grid;place-items:center;padding:0}
.chev::before{content:"";width:8px;height:8px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:translateY(-2px) rotate(45deg)}
.chev{transition:transform .15s}.chev[aria-expanded=true]{transform:rotate(180deg)}
.chev:focus-visible{outline:2px solid var(--green);outline-offset:2px}
tr.hasnote{cursor:var(--curp,pointer)}
tr.hasnote:hover td{background:color-mix(in srgb,var(--ink) 5%,transparent)}
tr.hasnote:hover .chev{border-color:var(--green);color:var(--green)}
.nprev{display:block;margin-top:4px;padding:2px 0;min-height:28px;border:0;background:none;font:14px/1.4 Inter,system-ui,sans-serif;color:var(--muted);text-align:left;cursor:var(--curp,pointer)}
.nprev .more{font-weight:600;color:var(--green);white-space:nowrap}
.nprev .more::after{content:" ▾"}.nprev[aria-expanded=true] .more::after{content:" ▴"}
.nprev:hover .more,.nprev:focus-visible .more{text-decoration:underline}
.nprev:focus-visible{outline:2px solid var(--green);outline-offset:2px;border-radius:4px}
tr.note td{background:var(--card);font-size:15px;padding-top:10px;padding-bottom:12px;border-bottom:1px solid var(--line)}
@media(max-width:600px){tr.note td{padding-inline-start:0!important}tr.note td::before{display:none}}
.keepwhy{display:block;font-size:13px;color:var(--muted);margin-top:4px}
.keep{display:inline-flex;align-items:center;margin-left:6px;padding:1px 8px;border-radius:999px;background:color-mix(in srgb,var(--green) 18%,transparent);color:var(--ink);font-size:12px;font-weight:600;white-space:nowrap;vertical-align:1px;cursor:help}
.anvil{display:inline-flex;align-items:center;gap:4px;margin-left:6px;padding:1px 8px;border-radius:999px;background:color-mix(in srgb,var(--ink) 10%,transparent);color:var(--ink);font-size:12px;font-weight:600;white-space:nowrap;vertical-align:1px}
@media(max-width:600px){.stack td.n{text-align:start}}
.livehint{margin-top:2px}
.brk{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:16px}
.brk .opt[aria-pressed=true]{color:#fff;border-color:transparent;background:var(--band)}
.brhint{flex-basis:100%;margin:2px 0 0}
tr.boff{display:none!important}
tr.legacy td{background:color-mix(in srgb,#d4a017 18%,transparent);font-weight:500}
tr.legacy td:first-child{box-shadow:inset 3px 0 0 #d4a017}
tr.legacy.done td{opacity:.55}
.star{color:#b8860b}
.rcp{display:inline-flex;align-items:center;margin-left:6px;padding:1px 8px;border-radius:999px;background:color-mix(in srgb,#2f6fe0 16%,transparent);color:var(--ink);font-size:12px;font-weight:600;white-space:nowrap;vertical-align:1px;cursor:help}
td[data-est]::after{content:" est.";font-size:11px;font-style:italic;color:var(--muted)}
.nextpt{padding:12px 16px;border-radius:12px;background:var(--card);margin:14px 0}
.nextpt:empty{display:none}
.deals{margin:14px 0 22px}.deals h3{margin:0 0 4px}
.dlist{list-style:none;padding:0;margin:8px 0 0;display:grid;gap:8px}
.dlist li{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;padding:10px 14px;border-radius:10px;background:var(--card)}
.dlist .dp{font-variant-numeric:tabular-nums}.dlist .du{flex-basis:100%;font-size:13px}
.ovw td .badge{margin-left:8px}
.ovw small{display:block;font-size:12px}
.feeline{font-size:14px;color:var(--muted)}
#alchemy{--acc:#4fd1a5}
.th-alchemy{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#4fd1a5 30%,rgba(9,13,26,.55)) 100%),url(th-alchemy.jpg);background-size:auto,380px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-alchemy[aria-selected=true]{border-bottom-color:#4fd1a5}
#enchanting{--acc:#b98cff}
.th-enchanting{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#b98cff 30%,rgba(9,13,26,.55)) 100%),url(th-enchanting.jpg);background-size:auto,cover;background-repeat:no-repeat,no-repeat;background-position:0 0,center}
.tabs a#t-enchanting[aria-selected=true]{border-bottom-color:#b98cff}
#engineering{--acc:#e8c66a}
.th-engineering{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#e8c66a 30%,rgba(9,13,26,.55)) 100%),url(th-engineering.jpg);background-size:auto,420px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-engineering[aria-selected=true]{border-bottom-color:#e8c66a}
#leatherworking{--acc:#e0a46a}
.th-leatherworking{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#e0a46a 30%,rgba(9,13,26,.55)) 100%),url(th-leatherworking.jpg);background-size:auto,360px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-leatherworking[aria-selected=true]{border-bottom-color:#e0a46a}
#blacksmithing{--acc:#ff8a4c}
#mining{--acc:#8fb3c9}
.tabs a#t-mining[aria-selected=true]{border-bottom-color:#8fb3c9}
.mpairs .mv b{color:var(--green)}
#mining td .ii{margin-right:10px;vertical-align:middle}
.th-mining{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#8fb3c9 30%,rgba(9,13,26,.55)) 100%),url(th-blacksmithing.jpg);background-size:auto,520px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.th-blacksmithing{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#ff8a4c 30%,rgba(9,13,26,.55)) 100%),url(th-blacksmithing.jpg);background-size:auto,520px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-blacksmithing[aria-selected=true]{border-bottom-color:#ff8a4c}
#tailoring{--acc:#d39af0}
.th-tailoring{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#d39af0 30%,rgba(9,13,26,.55)) 100%),url(th-tailoring.jpg);background-size:auto,300px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-tailoring[aria-selected=true]{border-bottom-color:#d39af0}
#cooking{--acc:#f0a35a}
.th-cooking{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#f0a35a 30%,rgba(9,13,26,.55)) 100%),url(th-leatherworking.jpg);background-size:auto,300px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-cooking[aria-selected=true]{border-bottom-color:#f0a35a}
#firstaid{--acc:#ef6f6c}
.th-firstaid{background-image:linear-gradient(100deg,rgba(9,13,26,.93) 0%,rgba(9,13,26,.8) 42%,color-mix(in srgb,#ef6f6c 30%,rgba(9,13,26,.55)) 100%),url(th-tailoring.jpg);background-size:auto,300px auto;background-repeat:no-repeat,repeat;background-position:0 0,center}
.tabs a#t-firstaid[aria-selected=true]{border-bottom-color:#ef6f6c}
.althead{margin-top:34px}.altcmp{color:var(--muted)}.altcmp b{color:var(--text)}.altbest{color:var(--green)}
.phead{position:relative;overflow:hidden;color:#fff;padding:34px 0 26px;background-color:#0b1020}
.phead .wrap{position:relative}
.phead .sec-head{border-bottom-color:rgba(255,255,255,.28)}
.phead .sec-head h2{color:#fff;text-shadow:0 2px 18px rgba(0,0,0,.4)}
.phead .sec-head span,.phead .feeline,.phead .muted,.phead .skstat{color:rgba(235,240,250,.78)}
.phead .togo{color:#fff}
.phead .opt{background:rgba(255,255,255,.08);color:#fff;border-color:rgba(255,255,255,.28)}
.phead .opt:hover{background:rgba(255,255,255,.16)}
.phead .brk .opt[aria-pressed=true]{background:var(--acc);color:#141414;border-color:transparent}
.phead .skillbox{background:rgba(8,12,24,.55);backdrop-filter:blur(6px);border:1px solid rgba(255,255,255,.12)}
.phead .skillbox label{color:#fff}
.phead .skillbox input{background:rgba(255,255,255,.95);color:#141a26;border-color:transparent}
.phead .skillbox input:focus-visible,.phead .opt:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.phead .mbanner{background:rgba(8,12,24,.6);backdrop-filter:blur(6px);border:1px solid rgba(255,255,255,.14)}
.phead .wm{position:absolute;right:max(3vw,12px);top:50%;transform:translateY(-50%) rotate(-8deg);width:clamp(140px,22vw,260px);height:clamp(140px,22vw,260px);color:var(--acc);opacity:.16;pointer-events:none}
.phead .wmsvg{width:100%;height:100%}
.pbody{padding-top:8px}
.panel tr.step.cur td{background:color-mix(in srgb,var(--acc,var(--green)) 16%,transparent)}
.panel tr.step.cur td:first-child{box-shadow:inset 3px 0 0 var(--acc,var(--green))}
@media(max-width:600px){.phead{padding:26px 0 20px}.phead .wm{opacity:.1;top:22%}}
.hero.photo{position:relative;background:#0c1a3a url(hero.jpg) center top/cover no-repeat;min-height:min(560px,78vh);display:flex;align-items:center;isolation:isolate}
@media(max-width:900px){.hero.photo{background-image:url(hero-sm.jpg)}}
.hero.photo::before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,rgba(8,18,44,.94) 0%,rgba(8,18,44,.8) 34%,rgba(8,18,44,.25) 62%,rgba(8,18,44,.05) 100%),linear-gradient(0deg,rgba(8,18,44,.7) 0%,rgba(8,18,44,0) 30%)}
.hero.photo .wrap{display:block;width:100%}
.hero.photo .wrap>div{max-width:560px}
.hero.photo h1{text-shadow:0 2px 24px rgba(0,0,0,.35)}
@media(max-width:700px){.hero.photo::before{background:linear-gradient(0deg,rgba(8,18,44,.95) 0%,rgba(8,18,44,.75) 50%,rgba(8,18,44,.3) 100%)}.hero.photo{min-height:auto;padding-block:56px 40px}}
.herocredit{position:absolute;right:14px;bottom:10px;font-size:11px;color:rgba(255,255,255,.55)}
.herocredit a{color:inherit}
.ticon{width:22px;height:22px;margin-right:8px;flex:none}
.gi{width:13px;height:13px;flex:none}
.keep,.rcp,.anvil{gap:4px}
.star .gi{width:16px;height:16px;color:#c9971a;vertical-align:-3px}
.legend .star .gi{width:20px;height:20px}
.mbsvg{width:24px;height:24px}
.mbanner{display:flex;align-items:center;gap:14px;margin-top:18px;padding:14px 16px;border-radius:12px;background:linear-gradient(135deg,var(--band),var(--band2));color:#fff;text-decoration:none;box-shadow:0 2px 10px rgba(16,30,70,.18);cursor:var(--curp,pointer)}
.mbanner:hover{filter:brightness(1.08)}.mbanner:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
.mb-ic{flex:none;display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:rgba(127,196,255,.18);color:#9fd2ff}
.mb-tx{flex:1;display:grid;gap:2px;font-size:14px;color:#d6def0}.mb-tx b{font-size:16px;color:#fff}
.mb-go{flex:none;font-weight:600;font-size:14px;padding:8px 14px;border-radius:999px;background:var(--gold);color:#1b2333;white-space:nowrap}
@media(max-width:600px){.mbanner{flex-wrap:wrap}.mb-go{width:100%;text-align:center}}
.legend{list-style:none;padding:0;margin:14px 0 6px;display:grid;gap:8px}
.legend li{display:grid;grid-template-columns:76px 1fr;align-items:center;gap:10px}.legend li>:first-child{justify-self:start}
.legend .star{width:30px;text-align:center;font-size:16px}
.legchev{float:none;margin:0;cursor:default;flex:none}
@media(max-width:600px){.ovw td.n::before{content:attr(data-l)}}
</style>'''

ids = [t[0] for t in tabs]
picker = """<style>
.pick{background:var(--card);border-bottom:1px solid var(--line)}
.pick .wrap{display:grid;grid-template-columns:auto minmax(0,1fr);gap:14px 24px;align-items:center;padding-block:18px}
.pick .q{font-weight:600;font-size:15px}
.opts{display:flex;flex-wrap:wrap;gap:8px}
.opt{font:600 15px Inter,system-ui,sans-serif;min-height:44px;padding:0 16px;border-radius:999px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);cursor:var(--curp,pointer)}
.opt:focus-visible{outline:2px solid var(--green);outline-offset:2px}
.opt[aria-pressed=true]{color:#fff;border-color:transparent;background:var(--band)}
.opt.horde[aria-pressed=true]{background:#8c1d18}
.opt.alliance[aria-pressed=true]{background:#1f4fa3}
.pnote{grid-column:1/-1;margin:0}
.mktopts{gap:14px}.optgrp{display:inline-flex;gap:8px;flex-wrap:wrap}
@media(max-width:600px){.pick .wrap{grid-template-columns:1fr;gap:8px}}
</style>
<section class="pick" aria-label="Your faction and city"><div class="wrap" style="max-width:1040px;margin:0 auto;padding-inline:max(5vw,16px)">
  <div class="q" id="q-fac">What faction are you?</div>
  <div class="opts" role="group" aria-labelledby="q-fac">
    <button class="opt alliance" type="button" data-fac="alliance" aria-pressed="true">Alliance</button>
    <button class="opt horde" type="button" data-fac="horde" aria-pressed="false">Horde</button>
  </div>
  <div class="q" id="q-mkt">Which realms do you play on?</div>
  <div class="opts mktopts" role="group" aria-labelledby="q-mkt">
    <span class="optgrp" role="group" aria-label="Region"><button class="opt" type="button" data-region="US" aria-pressed="true">US</button><button class="opt" type="button" data-region="EU" aria-pressed="false">EU</button></span>
    <span class="optgrp" role="group" aria-label="Ruleset"><button class="opt" type="button" data-rule="PvE" aria-pressed="true">Normal</button><button class="opt" type="button" data-rule="PvP" aria-pressed="false">PvP</button><button class="opt" type="button" data-rule="RP" aria-pressed="false">RP</button><button class="opt" type="button" data-rule="RPPvP" aria-pressed="false">RP-PvP</button></span>
  </div>
  <div class="q" id="q-city">What city will you craft in?</div>
  <div class="opts" role="group" aria-labelledby="q-city" id="cities"></div>
  <p class="muted pnote" id="pnote">Prices, trainer lists and training stops below follow your choices.</p>
</div></section>"""
import json, datetime
_alt_items = {k for p in profs if p.get('alt') for st in p['alt']['steps'] if st[0] != 'T' for k in step_mats(p, st)}
used = sorted({k for p in profs for k,_ in p['ah']+p['vendor']} | _alt_items)
for p in profs: VENDOR.update(k for k,_ in p['vendor'])
VENDOR.update(k for k in _alt_items if k in VENDOR_ITEMS)
HIST = (CUR or {}).get('history') or {'alliance':{'2026-12-03':{k:P0[k] for k in used if k not in VENDOR}},'horde':{}}
if CUR:
    HIST['alliance'].setdefault(CUR['asOf'], CUR['auction'])
    if CUR.get('hordeAsOf'): HIST['horde'].setdefault(CUR['hordeAsOf'], CUR['auctionHorde'])
    _d = HIST['alliance'][CUR['asOf']]
    for k in P2:
        if k not in VENDOR_ITEMS and k not in EST: _d.setdefault(k, P2[k])
    for k,v in FIX_A.items():
        if k not in EST: _d[k] = v
    if CUR.get('hordeAsOf'):
        _h = HIST['horde'].setdefault(CUR['hordeAsOf'], {})
        for k,v in HORDE_KNOWN.items(): _h.setdefault(k, v)
        _h.update(FIX_H)
AH_H = dict(CUR['auctionHorde']) if CUR else {}
for k in used:
    if k in VENDOR or k in AH_H: continue
    AH_H[k] = HORDE_KNOWN.get(k, P[k])
AH_H.update({k:v for k,v in FIX_H.items() if k in AH_H})
_HP0 = None if _os.environ.get('RESET_HP') else (CUR or {}).get('hordePending')
_new_h = [k for k in used if k not in VENDOR and k not in (CUR or {}).get('auctionHorde',{}) and k not in HORDE_KNOWN]
_HP1 = [k for k in used if k not in VENDOR and k in P2 and k not in HORDE_KNOWN]  # first build of the 150-300 items
HP = sorted((set((_HP0 if _HP0 is not None else _HP1) + _new_h) & set(used)) - set(FIX_H))
pdata = {'asOf':(CUR or {}).get('asOf','2026-12-03'),'market':'US Normal (PvE). auction = Alliance auction house, auctionHorde = Horde auction house','note':'Copper per unit. Auction house items are refreshed every 3 hours from the Blizzard API; vendor items are fixed. hordeAsOf is null until Horde prices are first fetched.',
         'auction':{k:P[k] for k in used if k not in VENDOR},'auctionHorde':AH_H,'hordeAsOf':(CUR or {}).get('hordeAsOf'),'vendor':{k:P[k] for k in used if k in VENDOR},
         'estimates':sorted(k for k in EST if k in used),'hordePending':HP,'history':HIST,
         'products':sellplan.product_names(),
         'productVendor':(CUR or {}).get('productVendor',{}),
         'markets':(CUR or {}).get('markets',{})}
# Keep everything else the price job wrote (per-market history, listed/sold counts, Market tab prices...).
# Rebuilding the page must never wipe it; the job only fills these in every 3 hours.
for _k, _v in (CUR or {}).items():
    pdata.setdefault(_k, _v)
SELL = {}
for _p in profs:
    _plan = sellplan.plan(_p, step_mats, KEEP)
    _d = {'1': {}, '2': {}, '3': {}}
    for _i, (_nm, _q) in _plan.items():
        _b = str(bk(rng(_p['steps'][_i][0])[0]))
        _d[_b][_nm] = _d[_b].get(_nm, 0) + _q
    SELL[_p['id']] = _d
sell_block = '<script type="application/json" id="sell">' + json.dumps(SELL, ensure_ascii=False).replace('<','\\u003c') + '</script>'
price_block = '<script type="application/json" id="prices">' + json.dumps(pdata, separators=(',',':'), ensure_ascii=False).replace('<','\\u003c') + '</script>'
cheap_ids = [p['id'] for p in profs]
script = '''<script>
{
  const ids=%s;
  const TABS=[...ids,'market','crafting'];  // every page; ids = All professions + each profession guide
  const SECT=id=>id==='market'||id==='crafting'?id:'leveling';
  let lastLvl='costs';try{const v=localStorage.getItem('lc-lvl');if(v&&ids.includes(v))lastLvl=v}catch(err){}
  const IC=__ICONS__;
  const uri=k=>'data:image/svg+xml,'+encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='-28 -28 568 568'><path d='${IC[k]}' fill='#1b2333' stroke='#ffffff' stroke-width='40' stroke-linejoin='round' paint-order='stroke'/></svg>`);
  const PI=__PROFIMG__;  // professions with their in-game icon (from Blizzard's API)
  for(const t of ids){const a=document.getElementById('t-'+t);a.insertAdjacentHTML('afterbegin',PI.includes(t)?`<img class="ticon pimg" src="icons/prof/${t}.jpg" alt="" width="22" height="22">`:`<svg class="ticon" viewBox="0 0 512 512" aria-hidden="true"><path fill="currentColor" d="${IC[t]}"/></svg>`)}
  const tabsEl=document.querySelector('.tabs');
  const show=id=>{
    if(!TABS.includes(id))id=lastLvl;
    const sec=SECT(id);
    if(sec==='leveling'){lastLvl=id;try{localStorage.setItem('lc-lvl',id)}catch(err){}}
    try{localStorage.setItem('lc-page',id)}catch(err){}
    const hero=document.querySelector('header.hero');if(hero)hero.hidden=sec!=='leveling';
    tabsEl.hidden=sec!=='leveling';
    for(const a of document.querySelectorAll('.secnav a')){const on=a.dataset.sec===sec;if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');if(a.dataset.sec==='leveling')a.setAttribute('href','#'+lastLvl)}
    const u=`url("${uri(id)}") 2 2`;
    document.documentElement.style.setProperty('--cur',u+', auto');
    document.documentElement.style.setProperty('--curp',u+', pointer');
    for(const t of TABS){
      document.getElementById(t).hidden=t!==id;
      const a=document.getElementById('t-'+t);if(!a)continue;a.setAttribute('aria-selected',t===id?'true':'false');
      if(t===id){const st=a.parentElement;if(st.scrollWidth>st.clientWidth){const l=a.offsetLeft-st.offsetLeft,r=l+a.offsetWidth;if(l<st.scrollLeft)st.scrollLeft=l-24;else if(r>st.scrollLeft+st.clientWidth)st.scrollLeft=r-st.clientWidth+24}}
    }
  };
  const go=id=>{show(id);try{history.replaceState(null,'','#'+id)}catch(err){location.hash=id}const top=tabsEl.offsetTop;if(scrollY>top)scrollTo(0,top)};
  document.querySelector('.secnav').addEventListener('click',e=>{const a=e.target.closest('a[data-sec]');if(!a)return;e.preventDefault();const id=a.dataset.sec==='leveling'?lastLvl:a.dataset.sec;show(id);try{history.replaceState(null,'','#'+id)}catch(err){location.hash=id}scrollTo(0,0)});
  const route=()=>{let h=location.hash.slice(1);if(!h){try{h=localStorage.getItem('lc-page')||''}catch(err){}}if(h==='addon'){const el=document.getElementById('addon');if(el)el.scrollIntoView({behavior:'smooth'});return}show(h==='ench-macros'?'enchanting':h);if(h==='ench-macros')document.getElementById('ench-macros').scrollIntoView()};
  tabsEl.addEventListener('click',e=>{const a=e.target.closest('a[role=tab]');if(!a)return;e.preventDefault();go(a.getAttribute('aria-controls'))});
  document.getElementById('costs').addEventListener('click',e=>{const a=e.target.closest('a.plink');if(!a)return;e.preventDefault();go(a.getAttribute('href').slice(1))});
  tabsEl.addEventListener('keydown',e=>{
    if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft')return;
    const cur=ids.findIndex(t=>!document.getElementById(t).hidden);
    const next=ids[(cur+(e.key==='ArrowRight'?1:ids.length-1))%%ids.length];
    show(next);document.getElementById('t-'+next).focus();
  });
  addEventListener('hashchange',route);route();

  const BR={};
  const stepsOf=(pid,cls)=>[...document.querySelectorAll(`#${pid} tr.${cls||'step'}`)];
  const calc=(pid,v,S,cls)=>{
    const need={},prod={};let left=0,cur=null;
    for(const r of stepsOf(pid,cls)){
      const a=+r.dataset.s,e=+r.dataset.e,b=r.dataset.b;if(!S.includes(b))continue;
      if(v>1&&a<=v&&v<e&&!cur)cur=r.cells[1].firstChild.textContent.trim();
      if(e>v){left++;const f=v<=a?1:(e-v)/(e-a);
        for(const[k,q]of Object.entries(JSON.parse(r.dataset.m||'{}')))need[k]=(need[k]||0)+Math.ceil(q*f);
        for(const[k,q]of Object.entries(JSON.parse(r.dataset.p||'{}')))prod[k]=(prod[k]||0)+Math.ceil(q*f);}
    }
    const q={};for(const k in need)q[k]=Math.max(0,need[k]-(prod[k]||0));
    return {q,left,cur};
  };
  const cost=(q,P)=>Object.entries(q).reduce((s,[k,n])=>s+(P[k]||0)*n,0);
  const applyPrices=()=>{try{
    const D=JSON.parse(document.getElementById('prices').textContent);
    window.__D=D;
    const horde=window.__fac==='horde';
    const facKey=horde?'horde':'alliance';
    const MK=window.__mkt||{region:'US',rule:'PvE'};const mkey=MK.region+'-'+MK.rule;
    const RN={PvE:'Normal',PvP:'PvP',RP:'RP',RPPvP:'RP-PvP'};
    const markets=D.markets||{};
    const usBase=(horde&&D.hordeAsOf&&D.auctionHorde)?D.auctionHorde:D.auction;
    const usProd=((markets['US-PvE']||{})[facKey])||{};
    const sel=mkey==='US-PvE'?null:((markets[mkey]||{})[facKey]||null);
    const P=Object.assign({},D.vendor,usBase,usProd,sel||{});
    // how much of this market is really priced (the rest falls back to US Normal)
    let need=0,have=0;for(const k in usBase){need++;if(!sel||k in sel)have++}
    const fallback=mkey!=='US-PvE'&&(!sel||have<need);
    const mktName=MK.region+' '+RN[MK.rule]+' · '+(horde&&(mkey!=='US-PvE'||D.hordeAsOf)?'Horde':'Alliance');
    for(const el of document.querySelectorAll('.mkt'))el.textContent=mktName+(fallback?(sel?' (some prices from US Normal)':' (not priced yet, showing US Normal)'):'');
    window.__mktFallback=fallback;
    const est=new Set(D.estimates||[]);
    const m=c=>{c=Math.round(c);const g=Math.floor(c/10000),r=c%%10000;if(g)return g+'g '+String(Math.floor(r/100)).padStart(2,'0')+'s';if(r>=100)return Math.round(r/100)+'s';return r+'c'};
    const mr=c=>{let g=Math.floor(c/10000),s=Math.round((c%%10000)/100);if(s===100){g++;s=0}return g?g+'g '+String(s).padStart(2,'0')+'s':s+'s'};
    window.__P=P;window.__m=m;
    if(window.__minePrices)window.__minePrices(P,m);
    const left={};
    for(const td of document.querySelectorAll('td[data-item]')){
      const k=td.dataset.item,q=+td.dataset.qty;if(!(k in P))continue;
      td.textContent=q?m(P[k]*q):'—';if(est.has(k))td.dataset.est='';else delete td.dataset.est;
      const pid=td.closest('.panel').id;left[pid]=(left[pid]||0)+P[k]*q;
    }
    const bt={};
    for(const pid of ids.slice(1)){bt[pid]={};for(const b of ['1','2','3'])bt[pid][b]=cost(calc(pid,1,[b]).q,P)}
    for(const pid in bt){
      const S=BR[pid]==='all'?['1','2','3']:[BR[pid]||'1'];
      const full=S.reduce((a,b)=>a+bt[pid][b],0);
      const el=document.querySelector(`#${pid} [data-total]`);if(el)el.textContent=m(full);
      const g=document.querySelector(`#${pid} .togo`);const sk=+(document.getElementById('sk-'+pid)||{}).value||1;
      if(g){const done=Math.abs(left[pid]-full)<1;g.hidden=sk<=1||done;g.textContent=(left[pid]||0)<1?'· nothing left in this range':`· ~${m(left[pid])} left from skill ${sk}`}
    }
    for(const el of document.querySelectorAll('[data-bt]')){const[pid,b]=el.dataset.bt.split(':');if(bt[pid])el.textContent=m(bt[pid][b])}
    for(const el of document.querySelectorAll('[data-all]')){const pid=el.dataset.all;if(bt[pid])el.textContent=m(bt[pid][1]+bt[pid][2]+bt[pid][3])}
    // Professions with a second route: compare the two at this market's prices
    for(const el of document.querySelectorAll('[data-alltotal]')){
      const pid=el.dataset.alltotal,alt=cost(calc(pid,1,['1','2','3'],'astep').q,P),main=bt[pid]?bt[pid][1]+bt[pid][2]+bt[pid][3]:0;
      el.textContent=m(alt);const mn=document.querySelector(`[data-mainall="${pid}"]`);if(mn)mn.textContent=m(main);
      const bb=document.querySelector(`[data-altbest="${pid}"]`);if(bb)bb.textContent=Math.abs(alt-main)<Math.max(100,main*0.03)?'(about the same)':alt<main?'(this route is cheaper)':'(the route above is cheaper)';
    }
    for(const b of ['1','2','3']){
      const best=Object.keys(bt).filter(k=>document.querySelector(`[data-bt="${k}:${b}"]`)).sort((x,y)=>bt[x][b]-bt[y][b])[0];
      for(const el of document.querySelectorAll(`[data-bt$=":${b}"]`)){const td=el.parentElement;let bd=td.querySelector('.badge');const me=el.dataset.bt.split(':')[0]===best;
        if(me&&!bd){bd=document.createElement('span');bd.className='badge';bd.textContent='Cheapest';td.appendChild(bd)}else if(!me&&bd)bd.remove()}
    }
    // What the crafts left over in each range sell for: auction price after the 5%% cut, or the vendor price
    let SELL={};try{SELL=JSON.parse(document.getElementById('sell').textContent)}catch(err){}
    const PV=D.productVendor||{};
    const unit=k=>{const a=(k in P)?Math.floor(P[k]*0.95):0,v=PV[k]||0;return Math.max(a,v)};
    const sb={};
    for(const pid in bt){sb[pid]={};for(const b of ['1','2','3']){let t=0,known=0,all=0;for(const[k,q]of Object.entries((SELL[pid]||{})[b]||{})){all++;const u=unit(k);if(u){t+=u*q;known++}}sb[pid][b]={t,known,all}}}
    window.__sb=sb;
    for(const el of document.querySelectorAll('[data-net]')){const pid=el.dataset.net;if(!bt[pid])continue;
      const s3=sb[pid]['1'].t+sb[pid]['2'].t+sb[pid]['3'].t,known=sb[pid]['1'].known+sb[pid]['2'].known+sb[pid]['3'].known;
      if(!known){el.textContent='—';el.title='No listings for these crafted items right now';continue}
      const net=bt[pid][1]+bt[pid][2]+bt[pid][3]-s3;el.title='Materials minus what the leftover crafts sell for';
      el.innerHTML=net>=0?'~'+m(net):'<span class="profit">+'+m(-net)+' profit</span>'}
    for(const pid in bt){const el=document.querySelector(`#${pid} .netline`);if(!el)continue;
      const S=BR[pid]==='all'?['1','2','3']:[BR[pid]||'1'];const back=S.reduce((a,b)=>a+sb[pid][b].t,0),known=S.reduce((a,b)=>a+sb[pid][b].known,0);
      const full=S.reduce((a,b)=>a+bt[pid][b],0);
      if(!known){el.textContent='';continue}
      const net=full-back;el.innerHTML='Leftover crafts bring about '+m(back)+' back, '+(net>=0?'net ~'+m(net):'<span class="profit">profit ~'+m(-net)+'</span>')}
    // Each leftover with what it would bring at the auction house (after the 5%% cut) and at a vendor.
    // The better one is bold; the player decides where to sell.
    const esc=t=>t.replace(/&/g,'&amp;').replace(/</g,'&lt;');
    const IM=window.__IM||(window.__IM=(()=>{try{return JSON.parse(document.getElementById('imap').textContent)}catch(err){return{}}})());
    const ic=window.__ic=k=>{const x=IM[k];return x?'<img class="ii q-'+x[1]+'" src="icons/items/'+x[0]+'.jpg" alt="" loading="lazy" width="28" height="28">':'<span class="ii noimg" aria-hidden="true"></span>'};
    const qc=window.__qc=k=>'q-'+((IM[k]||[])[1]||'c');
    // exact money down to copper below 1g, so close prices don't round to the same number
    const mc=c=>{c=Math.round(c);const g=Math.floor(c/10000),sv=Math.floor((c%%10000)/100),cp=c%%100;return g?g+'g '+String(sv).padStart(2,'0')+'s':(sv?sv+'s'+(cp?' '+cp+'c':''):cp+'c')};
    // how many are listed in the market the price came from (falls back to US Normal like the prices do)
    // listed now and sold per day (estimates), from the compact arrays aligned to D.ix; falls back to US Normal
    const IXi={};(D.ix||[]).forEach((n,i)=>IXi[n]=i);
    const pick=(src,k)=>{const i=IXi[k];if(i==null)return null;for(const mk of [mkey,'US-PvE']){const a=((src||{})[mk]||{})[facKey];if(a&&a[i]!=null&&a[i]>=0)return a[i]}return null};
    const legacy=D.listed||{};
    const LSTf=k=>{const v=pick(D.lst,k);if(v!=null)return v;const o=Object.assign({},((legacy['US-PvE']||{})[facKey])||{},mkey==='US-PvE'?{}:(((legacy[mkey]||{})[facKey])||{}));return o[k]};
    const SOLDf=k=>pick(D.sold,k);
    for(const pid in bt){const el=document.querySelector(`#${pid} .sellwhere`);if(!el)continue;
      const S=BR[pid]==='all'?['1','2','3']:[BR[pid]||'1'];const qty={};
      for(const b of S)for(const[k,q]of Object.entries((SELL[pid]||{})[b]||{}))qty[k]=(qty[k]||0)+q;
      const out=[];
      for(const[k,q]of Object.entries(qty).sort()){const a=(k in P)?Math.floor(P[k]*0.95)*q:0,v=(PV[k]||0)*q;if(!a&&!v)continue;
        const f=(x,o)=>x?(o&&x>o?'<b>'+mc(x)+'</b>':mc(x)):'?';
        const n=LSTf(k),few=a&&n!=null&&n<=2?' <span class="few" title="Only '+n+' listed right now, so this price may not hold">('+(n===1?'1 listed':n+' listed')+')</span>':'';
        // how fast it sells: estimated from auctions that vanished before expiring over the last day
        const sd=SOLDf(k);let pace='';
        if(a&&sd!=null){const st=(n!=null&&sd+n>0)?Math.round(sd/(sd+n)*100):null;
          const tip='Estimated from auctions that disappeared before expiring over the last day (some were cancelled, not bought).'+(st!=null?' Sell-through '+st+'%%: of what was up for sale, about this share sold.':'');
          pace=' <span class="pace'+(sd===0?' slow':'')+'" title="'+tip+'">'+(sd===0?'rarely sells':'sells ~'+sd+'/day')+'</span>'}
        const cell=(lab,x,o)=>'<span class="sl-v'+(x&&x>o?' best':'')+'"><span class="lab">'+lab+'</span><span class="v">'+(x?mc(x):'?')+'</span></span>';
        out.push('<div class="sl-row">'+ic(k)+'<span class="nm '+qc(k)+'">'+esc(k)+'<span class="qy">×'+q+'</span></span>'+cell('Auction',a,v)+cell('Vendor',v,a)+((few||pace)?'<span class="sl-meta">'+few+pace+'</span>':'')+'</div>')}
      el.innerHTML=out.join('')}
    window.__mh=marketHist(D,mkey,facKey);renderTrends(D);renderDeals(D,P,m);
    try{renderMarket(D,mkey,facKey,m,ic,qc,LSTf,SOLDf)}catch(err){console.error(err)}
    try{renderCraft(D,mkey,facKey,m,ic,qc,SOLDf,P)}catch(err){console.error(err)}
    try{renderBestUse(D,mkey,facKey,m)}catch(err){console.error(err)}
    try{renderFlips(D,mkey,facKey,m,ic,qc)}catch(err){console.error(err)}
    try{renderPatterns(D,mkey,facKey,m)}catch(err){console.error(err)}
    if(D.updated){const u=new Date(D.updated);for(const el of document.querySelectorAll('time.updated')){el.dateTime=D.updated;el.textContent=u.toLocaleString('en-US',{month:'long',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit',timeZone:'UTC'})+' UTC'}}
    const CRAFT=__CRAFTIDS__;  // only these give Legacy points
    const o1=Object.keys(bt).filter(id=>CRAFT.includes(id)).sort((x,y)=>bt[x][1]-bt[y][1]);
    document.getElementById('f-cheap').textContent=mr(bt[o1[0]][1]);
    document.getElementById('f-cheapname').textContent=document.getElementById('t-'+o1[0]).textContent.trim();
    {const im=document.getElementById('f-cheapimg');if(im&&(typeof PI==='undefined'||PI.includes(o1[0])))im.src='icons/prof/'+o1[0]+'.jpg'}
    document.getElementById('f-all').textContent=mr(o1.reduce((a,id)=>a+bt[id][1]+bt[id][2]+bt[id][3],0));
    let SKs={};try{SKs=JSON.parse(localStorage.getItem('craft150-skill')||'{}')||{}}catch(err){}
    let best=null;
    for(const pid in bt){if(!CRAFT.includes(pid))continue;const v=+SKs[pid]||1;if(v>=300)continue;const b=v<150?'1':v<225?'2':'3';const c=cost(calc(pid,v,[b]).q,P);
      if(!best||c<best.c)best={pid,v,b,c}}
    const np=document.getElementById('nextpt');
    if(best){const nm=document.getElementById('t-'+best.pid).textContent.trim();const to={1:150,2:225,3:300}[best.b];
      np.innerHTML='';const s1=document.createElement('b');s1.textContent='Your cheapest next Legacy point: ';np.append(s1,`${nm} to ${to}, about ${mr(best.c)} in materials`+(best.v>1?` from skill ${best.v}.`:'.')+(Object.keys(SKs).length?'':' Enter your skill in each guide and this picks the cheapest point you can get next.'))}
    else np.textContent='You have all 18 Legacy points. Nice.';
    // Dashboard: next Legacy point for every crafting profession, cheapest first
    (function(){const bx=document.getElementById('nextpts');if(!bx)return;const ul=bx.querySelector('.dlist');ul.innerHTML='';
      const rows=[],done=[];
      for(const pid of CRAFT){if(!bt[pid])continue;const v=+SKs[pid]||1;const nm=document.getElementById('t-'+pid).textContent.trim();
        if(v>=300){done.push(nm);continue}
        const b=v<150?'1':v<225?'2':'3';rows.push({pid,nm,v,to:{1:150,2:225,3:300}[b],c:cost(calc(pid,v,[b]).q,P)})}
      rows.sort((a,b)=>a.c-b.c);
      const PIm=(typeof PI!=='undefined')?PI:[];
      rows.forEach((r,i)=>ul.appendChild(dashRow({icon:PIm.includes(r.pid)?'<img class="pimg" src="icons/prof/'+r.pid+'.jpg" alt="" width="28" height="28">':'',name:r.nm+' to '+r.to,href:'#'+r.pid,value:m(r.c),sub:r.v>1?'from skill '+r.v:'from skill 1',tag:i===0?'Cheapest':'',tagCls:'lo'})));
      bx.querySelector('.dnote').textContent=(Object.keys(SKs).length?"Materials to each profession’s next point, from the skill you entered in its guide.":"Materials to each profession’s next point. Enter your skill in a guide and these update.")+(done.length?' Done: '+done.join(', ')+'.':'');
    })();
    // Dashboard: crafted items from the guides that sell fastest on this auction house
    (function(){const bx=document.getElementById('sellers');if(!bx)return;const ul=bx.querySelector('.dlist'),n=bx.querySelector('.dnote');ul.innerHTML='';
      const from={};
      for(const pid in SELL){const nm=document.getElementById('t-'+pid);if(!nm)continue;for(const b in SELL[pid])for(const k in SELL[pid][b])(from[k]=from[k]||new Set()).add(nm.textContent.trim())}
      const list=[];for(const k in from){const sd=SOLDf(k);if(sd>0&&(k in P))list.push({k,sd,n:LSTf(k)})}
      list.sort((a,b)=>b.sd-a.sd);
      if(!list.length){n.textContent='Sales estimates show up after a few hours of auction snapshots.';return}
      n.textContent='Leftover crafts that sell quickest here, estimated from the last day of hourly snapshots. Price is after the 5%% auction cut.';
      for(const d of list.slice(0,6))ul.appendChild(dashRow({icon:ic(d.k),name:d.k,cls:qc(d.k),value:m(Math.floor(P[d.k]*0.95)),sub:[...from[d.k]].join(', ')+(d.n!=null?' · '+d.n+' listed':''),tag:'~'+d.sd+'/day',tagCls:'mid'}))
    })();
    const d=new Date(D.asOf+'T12:00:00');
    const ds=d.toLocaleDateString('en-US',{month:'long',day:'numeric',year:'numeric'});
    for(const el of document.querySelectorAll('.asof'))el.textContent=ds;
  }catch(err){console.error(err)}};

  // Daily material prices for the chosen market and faction ({date:{item:price}}). Uses the per-market
  // history once it has 2+ days, otherwise the longer US Normal history.
  function marketHist(D,mkey,fac){
    const mh=D.mh||{},mix=mh.mix||[],days=(((mh.d||{})[mkey]||{})[fac])||{};
    const o={};for(const d in days){o[d]={};days[d].forEach((p,i)=>{if(p)o[d][mix[i]]=p})}
    if(mkey!=='US-PvE')return Object.keys(o).length>=2?o:{};
    // US Normal also has a longer daily history: use it, with the per-market days layered on top
    const H=(D&&D.history)||{};const f=(fac==='horde'&&H.horde&&Object.keys(H.horde).length)?'horde':'alliance';
    const out={};for(const d in (H[f]||{}))out[d]=Object.assign({},H[f][d]);
    for(const d in o)out[d]=Object.assign(out[d]||{},o[d]);
    return out;
  }
  // Crafting tab: buy the materials, craft, sell after the 5%% cut
  const crOpen={};let crMode='buy';try{if(localStorage.getItem('lc-crmode')==='own')crMode='own'}catch(err){}
  let crArgs=null;
  document.addEventListener('click',e=>{const b=e.target.closest('.crmode button[data-mode]');if(!b)return;crMode=b.dataset.mode;try{localStorage.setItem('lc-crmode',crMode)}catch(err){}if(crArgs)renderCraft(...crArgs)});
  const crNo=document.getElementById('crnocd');
  if(crNo){try{crNo.checked=localStorage.getItem('lc-crnocd')==='1'}catch(err){}
    crNo.addEventListener('change',()=>{try{localStorage.setItem('lc-crnocd',crNo.checked?'1':'0')}catch(err){}if(crArgs)renderCraft(...crArgs)})}
  function renderCraft(D,mkey,fac,m,ic,qc,SOLDf,P){
    crArgs=[D,mkey,fac,m,ic,qc,SOLDf,P];
    let R={};try{R=JSON.parse(document.getElementById('crdata').textContent)}catch(err){return}
    const own=crMode==='own';
    for(const b of document.querySelectorAll('.crmode button[data-mode]'))b.setAttribute('aria-pressed',b.dataset.mode===crMode?'true':'false');
    for(const h of document.querySelectorAll('.crhead')){const sp=h.querySelectorAll('span');sp[1].textContent=own?'Materials, if sold':'Materials';sp[3].textContent=own?'Extra from crafting':'Profit'}
    const note=document.getElementById('crmodenote');
    if(note)note.textContent=own?'Your materials are valued at what you would get for selling them on the auction house, after the 5%% cut (vendor items still at the vendor\u2019s price). The last column is what crafting earns on top of that. Craft it means crafting pays more; Sell the materials means selling them as they are pays more.':'Materials at what they cost to buy today. The last column is what you make if you buy everything and sell the craft.';
    const vbx=D.vendorBuy||{},nowx=((D.mk||{})[mkey]||{})[fac]||{};
    const valOf=(k,p)=>(own&&!(k in vbx))?Math.floor(p*0.95):p;  // own materials: what selling them would bring
    const now=((D.mk||{})[mkey]||{})[fac]||{},vb=D.vendorBuy||{};
    const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');
    const price=k=>(k in vb)?vb[k]:(k in now)?now[k]:(mkey==='US-PvE'&&(k in P)&&!(k in (D.vendor||{})))?P[k]:(k in (D.vendor||{}))?D.vendor[k]:null;
    const cdTxt=h=>h>=24?h+'-hour cooldown (about '+Math.round(h/24)+' days)':h>=1?h+'-hour cooldown':Math.round(h*60)+'-minute cooldown';
    for(const pid in R){
      const box=document.querySelector('.crrows[data-prof="'+pid+'"]');if(!box)continue;
      let rows=R[pid].map(r=>{
        let cost=0,miss=[];const parts=r.mats.map(([n,q])=>{const p0=price(n),p=p0==null?null:valOf(n,p0);if(p==null)miss.push(n);else cost+=p*q;return {n,q,p}});
        const sp=price(r.item),sell=sp!=null?Math.floor(sp*0.95)*r.qty:null;
        const profit=(sell!=null&&!miss.length)?sell-cost:null;
        const be=(!miss.length&&r.qty)?Math.ceil(cost/(0.95*r.qty)):null;  // product price where crafting breaks even
        {let bc=0,bm=0;for(const[n,q]of r.mats){const p=price(n);if(p==null)bm=1;else bc+=p*q}if(!bm&&sell!=null)(window.__crp=window.__crp||{})[r.item]=sell-bc}  // buy-mode profit, for pattern payback
        return {r,parts,cost,miss,sell,profit,be,perDay:(profit!=null&&r.cd>=20)?profit*24/r.cd:null};
      });
      if(crNo&&crNo.checked)rows=rows.filter(x=>!x.r.cd);
      rows.sort((a,b)=>(b.profit==null?-1e15:b.profit)-(a.profit==null?-1e15:a.profit));
      const out=rows.map((x,i)=>{
        const r=x.r,sd=SOLDf(r.item);
        const matsLine=x.parts.map(p=>(p.q>1?p.q+'× ':'')+p.n).join(', ');
        const det=x.parts.map(p=>'<li>'+ic(p.n)+'<span class="nm '+qc(p.n)+'">'+(p.q>1?p.q+' × ':'')+esc(p.n)+'</span><span class="v">'+(p.p==null?'<span class="muted">no price</span>':m(p.p*p.q))+'</span></li>').join('');
        const meta=[];if(r.cd)meta.push(cdTxt(r.cd));if(sd!=null&&sd>=0)meta.push(sd===0?'rarely sells':'sells ~'+sd+'/day');if(r.note)meta.push(r.note);
        const pc=x.profit==null?'':x.profit>=0?'pos':'neg';
        return '<details class="crrow'+(i>=8?' extra':'')+'"><summary>'+ic(r.item)
          +'<span class="nm '+qc(r.item)+'">'+(r.qty>1?r.qty+' × ':'')+esc(r.item)+((own&&x.profit!=null)?(x.profit>0?'<span class="tt sell crv">Craft it</span>':'<span class="tt hold crv">Sell the materials</span>'):'')+(r.cd?'<span class="tt crcd" title="'+cdTxt(r.cd)+'">'+(r.cd>=1?r.cd+'h':Math.round(r.cd*60)+'m')+' cooldown</span>':'')+(r.n!==r.item?'<small class="rn">'+esc(r.n)+'</small>':'')+'<small>'+esc(matsLine)+'</small></span>'
          +'<span class="crc">'+(x.miss.length?'<span class="muted">no price</span>':m(x.cost))+'</span>'
          +'<span class="crs">'+(x.sell==null?'<span class="muted">no price</span>':m(x.sell))+(x.be!=null?'<small title="The price the craft needs to sell for (each) before crafting pays">pays above '+m(x.be)+'</small>':'')+'</span>'
          +'<span class="crp '+pc+'">'+(x.profit==null?'—':(x.profit<0?'−':'+')+m(Math.abs(x.profit)))
          +(x.profit!=null&&x.cost>0&&x.profit/x.cost<10?'<small>'+Math.round(x.profit/x.cost*100)+'%% margin</small>':'')
          +(x.perDay!=null?'<small class="pd">'+(x.perDay<0?'−':'+')+m(Math.abs(x.perDay))+' a day</small>':'')+'</span>'
          +'</summary><div class="crdet"><ul>'+det+'</ul><p>'+(meta.length?esc(meta.join(' · '))+'. ':'')
          +(x.sell!=null?'Sells for '+m(price(r.item))+(r.qty>1?' each':'')+' at auction; '+m(x.sell)+' after the 5%% cut. ':'No auction price for it here right now. ')
          +(x.be!=null?(own?'Crafting beats selling the materials while it sells for more than '+m(x.be)+(r.qty>1?' each':'')+'.':'Buying the materials pays while it sells for more than '+m(x.be)+(r.qty>1?' each':'')+'.'):'')+'</p></div></details>';
      });
      box.innerHTML=out.join('');
      const more=document.querySelector('.crmore[data-prof="'+pid+'"]');void 0;
      if(more){const n=rows.length;more.hidden=n<=8;box.classList.toggle('all',!!crOpen[pid]);more.textContent=crOpen[pid]?'Show the top 8':'Show all '+n+' crafts';
        more.onclick=()=>{crOpen[pid]=!crOpen[pid];box.classList.toggle('all',crOpen[pid]);more.textContent=crOpen[pid]?'Show the top 8':'Show all '+n+' crafts'}}
    }
  }
  // Daily flips: high-volume items listed at or below 75%% of their 7-day median (computed by the price job)
  // Patterns and plans: prices with 30-day history, loaded from this market's JSON file
  const patCache={};let patArgs=null,patProf='all',patAll=false;try{patProf=localStorage.getItem('lc-patprof')||'all'}catch(err){}
  const PATN={alchemy:'Alchemy',blacksmithing:'Blacksmithing',enchanting:'Enchanting',engineering:'Engineering',leatherworking:'Leatherworking',tailoring:'Tailoring',cooking:'Cooking',firstaid:'First Aid'};
  document.addEventListener('click',e=>{
    const b=e.target.closest('#patprof button');
    if(b){patProf=b.dataset.prof;patAll=false;try{localStorage.setItem('lc-patprof',patProf)}catch(err){}if(patArgs)drawPatterns(...patArgs);return}
    if(e.target.closest('#patmore')){patAll=!patAll;if(patArgs)drawPatterns(...patArgs)}
  });
  function renderPatterns(D,mkey,fac,m){
    const box=document.querySelector('#patterns .patbody');if(!box)return;
    const url='data/prices/'+mkey.toLowerCase()+'-'+fac+'.json?v='+encodeURIComponent(D.updated||'');
    const go=doc=>{patArgs=[doc,m];drawPatterns(doc,m)};
    if(patCache[url])return go(patCache[url]);
    fetch(url).then(r=>r.ok?r.json():Promise.reject(r.status)).then(doc=>{patCache[url]=doc;go(doc)})
      .catch(()=>{box.innerHTML='<p class="muted">Pattern prices didn’t load. Refresh the page to try again.</p>';box.dataset.ready='1'});
  }
  // Typical price: the 30-day median once there are 3 days of history; until then the lower of the lowest
  // listing and the other auction houses' price, so one hopeful listing doesn't top the list
  function patTypical(p){const cur=p.min||p.price;if(p.median30&&p.days30>=3)return p.median30;return p.otherMarketsMedian?Math.min(cur,p.otherMarketsMedian):cur}
  function drawPatterns(doc,m){
    const box=document.querySelector('#patterns .patbody'),chips=document.getElementById('patprof'),more=document.getElementById('patmore');
    const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');
    const all=(doc.patterns||[]).filter(p=>p.min||p.price);
    const profs=Object.keys(PATN).filter(k=>all.some(p=>p.profession===k));
    if(patProf!=='all'&&!profs.includes(patProf))patProf='all';
    chips.innerHTML=all.length?['all'].concat(profs).map(k=>'<button type="button" data-prof="'+k+'" aria-pressed="'+(k===patProf)+'">'+(k==='all'?'All':PATN[k])+'</button>').join(''):'';
    const list=all.filter(p=>patProf==='all'||p.profession===patProf).sort((a,b)=>patTypical(b)-patTypical(a));
    if(!list.length){box.innerHTML='<p class="muted">'+((doc.patterns||[]).length?'No patterns listed for this profession right now.':'Pattern tracking starts with the next price update.')+'</p>';more.hidden=true;box.dataset.ready='1';return}
    const mg=c=>c>=1000000?Math.round(c/10000).toLocaleString('en-US')+'g':m(c);  // 100g and up: whole gold, so the range fits
    const CRP=window.__crp||{},QL={EPIC:'e',RARE:'r',UNCOMMON:'u',COMMON:'c',POOR:'p',LEGENDARY:'l'};
    const shown=patAll?list:list.slice(0,20);
    box.innerHTML='<div class="pathead" aria-hidden="true"><span>Pattern</span><span>Lowest now</span><span>Last 30 days</span><span>Pays for itself</span></div>'+shown.map(p=>{
      const cur=p.min||p.price,med=p.median30,hist=(p.history||[]).map(x=>x[1]);
      const short=p.name.includes(': ')?p.name.split(': ').slice(1).join(': '):p.name;
      const sub=[];if(p.teaches&&p.teaches.toLowerCase()!==short.toLowerCase())sub.push('Makes '+esc(p.teaches));if(p.listed)sub.push(p.listed+' listed');if(p.soldPerDay!=null)sub.push(p.soldPerDay?'~'+p.soldPerDay+' sold/day':'rarely sells');
      let rel='';if(med&&p.days30>=3){const pct=Math.round((cur-med)/med*100);rel=(pct>0?'+':'')+pct+'%% vs 30-day'}
      const om=p.otherMarketsMedian,high=om&&p.otherMarkets>=2&&cur>=om*3;
      if(high)rel='<span class="neg" title="The lowest listing on '+p.otherMarkets+' other auction houses is typically '+mg(om)+'">'+Math.round(cur/om)+'× other markets</span>'+(rel?'<br>'+rel:'');
      // one point per day; the dot is the lowest listing now
      let tr='<span class="mkrange none">Building history</span>';
      const pts=hist.slice(-29).concat([cur]);
      if(pts.length>=3){const W=120,H=26,pad=4,mn=Math.min(...pts),mx=Math.max(...pts),span=mx-mn||1;
        const X=i=>(pad+i*(W-2*pad)/(pts.length-1)).toFixed(1),Y=v=>(mx===mn?H/2:pad+(mx-v)/span*(H-2*pad)).toFixed(1);
        const d=pts.map((v,i)=>(i?'L':'M')+X(i)+' '+Y(v)).join(' ');
        const tc=med&&cur<=med*0.85?'hold':med&&cur>=med*1.15?'sell':'mid';
        tr='<span class="mkrange" title="Daily price over the last '+pts.length+' days; the dot is the lowest listing now"><svg class="spark" viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'" aria-hidden="true"><path d="'+d+'"/><circle class="'+tc+'" cx="'+X(pts.length-1)+'" cy="'+Y(cur)+'" r="3.5"/></svg><small>'+mg(mn)+' – '+mg(mx)+'</small></span>'}
      // craft: worked out by the price job for this auction house (tools/pattern_crafts.py)
      const cr=p.craft||(CRP[p.teaches]!=null?{profit:CRP[p.teaches]}:{why:'wait'});
      const WHY={enchant:'Enchants can’t be auctioned',soulbound:'Soulbound, can’t be sold',unknown:'No recipe data from Blizzard',nosell:'The craft isn’t listed right now',high:'The craft’s price here is 3× other markets or more',wait:'Fills in at the next price update'};
      // how many of the crafted item sell per day here; crafts tracked only recently have no number yet
      const sold='<small>'+(cr.soldPerDay==null?'Craft sales: not enough data yet':cr.soldPerDay?'Craft sells ~'+cr.soldPerDay.toLocaleString('en-US')+'/day':'Craft rarely sells')+'</small>';
      let pay;
      if(cr.why)pay='<span class="muted">—</span><small>'+(cr.why==='nomat'?'No price for '+esc(cr.missing||'a material'):WHY[cr.why]||'')+'</small>';
      else if(cr.profit>0){const n=Math.max(1,Math.ceil(cur/cr.profit));
        pay='After '+n.toLocaleString('en-US')+' craft'+(n>1?'s':'')+'<small>~'+mg(cr.profit)+' profit each'+(cr.cd>=20?' · '+cr.cd+'h cooldown':'')+'</small>'+sold}
      else pay='<span class="neg">Not yet</span><small>Loses money at today’s prices</small>'+sold;
      const ql=QL[p.quality]||'c';
      return '<div class="patrow"><img class="ii q-'+ql+'" src="icons/items/'+(p.ids&&p.ids[0])+'.jpg" onerror="this.onerror=null;this.src=\\'icons/prof/'+p.profession+'.jpg\\'" alt="" loading="lazy" width="28" height="28"><span class="nm q-'+ql+'">'+esc(p.name)+'<small>'+(sub.join(' · ')||'&nbsp;')+'</small></span>'
        +'<span class="pp">'+m(cur)+(rel?'<small>'+rel+'</small>':'')+'</span>'+tr+'<span class="pb">'+pay+'</span></div>'}).join('');
    more.hidden=list.length<=20;more.textContent=patAll?'Show fewer':'Show all '+list.length;
    box.dataset.ready='1';
  }
  function renderFlips(D,mkey,fac,m,ic,qc){
    const box=document.querySelector('#flips .flipsbody');if(!box)return;
    const list=(((D.flips||{})[mkey]||{})[fac])||[];
    const btn=document.getElementById('flipcopy'),msg=document.getElementById('flipmsg');
    const esc=t=>String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');
    if(!list.length){box.innerHTML='<p class="muted">Nothing meets the rule on this auction house right now. Each item needs at least 3 days of price history, 10 sales a day, 1s profit each and 5g in total.</p>';if(btn)btn.hidden=true;return}
    box.innerHTML='<div class="fliphead" aria-hidden="true"><span>Item</span><span>Lowest now</span><span>7-day median</span><span>Profit each</span></div>'+list.map(([nm,lo,m7,sd,cheap,profit])=>
      '<div class="fliprow">'+ic(nm)+'<span class="nm '+qc(nm)+'">'+esc(nm)+'<small>sells ~'+Number(sd).toLocaleString('en-US')+'/day · '+Number(cheap).toLocaleString('en-US')+' listed at or below 75%%</small></span>'
      +'<span class="fl">'+m(lo)+'</span><span class="fl">'+m(m7)+'</span><span class="fl fp">+'+m(profit)+'<small>'+Math.round(profit/lo*100)+'%% return</small></span></div>').join('');
    if(btn){btn.hidden=false;btn.onclick=async()=>{
      // Auctionator shopping list import: list name, then exact-match search terms, separated by ^
      const txt='Daily Flips^'+list.map(r=>'"'+r[0]+'"').join('^');
      let ok=false;try{await navigator.clipboard.writeText(txt);ok=true}catch(err){}
      if(!ok){const ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();try{ok=document.execCommand('copy')}catch(err){}ta.remove()}
      if(msg)msg.textContent=ok?'Copied. In Auctionator, open Shopping, choose Import and paste.':'Copy failed. Here it is to copy by hand: '+txt;
    }}
  }
  // Market tab helper: for each material, the craft that turns it into the most extra gold (own materials, after the cut)
  function renderBestUse(D,mkey,fac,m){
    let R={};try{R=JSON.parse(document.getElementById('crdata').textContent)}catch(err){return}
    const now=((D.mk||{})[mkey]||{})[fac]||{},vb=D.vendorBuy||{};
    const pr=k=>(k in vb)?vb[k]:(k in now)?now[k]:null;
    const best={};
    for(const pid in R)for(const r of R[pid]){
      const sp=pr(r.item);if(sp==null)continue;
      let cost=0,ok=true;for(const [n,q] of r.mats){const p=pr(n);if(p==null){ok=false;break}cost+=((n in vb)?p:Math.floor(p*0.95))*q}
      if(!ok)continue;const extra=Math.floor(sp*0.95)*(r.qty||1)-cost;
      for(const [n,q] of r.mats){if(n in vb)continue;const per=extra/q;if(!best[n]||per>best[n].per)best[n]={per,extra,q,item:r.item,cd:r.cd}}
    }
    for(const el of document.querySelectorAll('.mkrow small.best')){
      const b=best[el.dataset.k];if(!b){el.hidden=true;continue}
      el.hidden=false;el.className='best '+(b.per>0?'up':'dn');
      el.textContent=b.per>0?'Craft '+b.item+': +'+m(Math.floor(b.extra))+' extra'+(b.q>1?' (uses '+b.q+')':'')+(b.cd>=20?', cooldown':''):'Best sold as is';el.title=b.per>0?'Crafting '+b.item+' from your own materials earns this much more than selling those materials, after the 5%% auction cut':'No craft earns more than selling this as it is';
    }
  }
  // Market tab: endgame goods, today's price against the last 7 days in this market
  function renderMarket(D,mkey,fac,m,ic,qc,LSTf,SOLDf){
    const m0=m;m=c=>{c=Math.round(c);if(c>=10000||c<100)return m0(c);const sv=Math.floor(c/100),cp=c%%100;return cp?sv+'s '+String(cp).padStart(2,'0')+'c':sv+'s'};  // cheap goods: keep the copper
    let G={};try{G=JSON.parse(document.getElementById('mkitems').textContent)}catch(err){return}
    const now=((D.mk||{})[mkey]||{})[fac]||{};
    const mh=D.mh||{},mix=mh.mix||[],days=(((mh.d||{})[mkey]||{})[fac])||{};
    const dates=Object.keys(days).sort().slice(-7),today=D.asOf;
    const col={};mix.forEach((k,i)=>col[k]=i);
    let maxPrior=0;
    for(const g in G){
      const box=document.querySelector('.mkrows[data-grp="'+g+'"]');if(!box)continue;
      const out=[];
      // most valuable first; items with no listings at the bottom
      const order=Object.keys(G[g]).sort((a,b)=>(now[b]||0)-(now[a]||0));
      for(const k of order){
        const cur=now[k];const i=col[k];
        const series=i==null?[]:dates.map(d=>({d,p:days[d][i]||0})).filter(x=>x.p>0);
        const prior=series.filter(x=>x.d!==today).map(x=>x.p);maxPrior=Math.max(maxPrior,prior.length);
        const all=series.map(x=>x.p).concat(cur?[cur]:[]);
        const lo=all.length?Math.min(...all):0,hi=all.length?Math.max(...all):0;
        const avg=prior.length?prior.reduce((a,b)=>a+b,0)/prior.length:0;
        const n=LSTf(k),sd=SOLDf(k);
        let tag='',tc='',why='';
        if(cur&&prior.length>=2&&avg){const pct=Math.round((cur-avg)/avg*100);
          if(pct>=15&&sd!==0){tag='Sell now';tc='sell';why='+'+pct+'%% vs its 7-day average'}
          else if(pct<=-10){tag='Hold';tc='hold';why=pct+'%% vs its 7-day average'}
          else{tag='Normal';tc='mid';why=(pct>0?'+':'')+pct+'%% vs its 7-day average'}}
        const sub=[];if(n!=null&&n>=0)sub.push(n.toLocaleString('en-US')+' listed');if(sd!=null&&sd>=0)sub.push(sd===0?'rarely sells':'~'+sd.toLocaleString('en-US')+' sold/day');
        // 7-day price line: one point per day, today's price as the dot at the end
        let range='<span class="mkrange none">'+(cur?'Building history':'')+'</span>';
        const pts=series.filter(x=>x.d!==today).map(x=>x.p).concat(cur?[cur]:[]);
        if(cur&&pts.length>=2){
          const W=120,H=26,pad=4,mn=Math.min(...pts),mx=Math.max(...pts),span=mx-mn||1;
          const X=i=>(pad+i*(W-2*pad)/(pts.length-1)).toFixed(1),Y=v=>(mx===mn?H/2:pad+(mx-v)/span*(H-2*pad)).toFixed(1);
          const d=pts.map((v,i)=>(i?'L':'M')+X(i)+' '+Y(v)).join(' ');
          const lx=X(pts.length-1),ly=Y(cur);
          const where=mx===mn?'':cur>=mx?'Highest this week':cur<=mn?'Lowest this week':'';
          range='<span class="mkrange" title="Daily price over the last '+pts.length+' days; the dot is today">'
            +'<svg class="spark" viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'" aria-hidden="true"><path d="'+d+'"/><circle class="'+tc+'" cx="'+lx+'" cy="'+ly+'" r="3.5"/></svg>'
            +'<small>'+m(mn)+' – '+m(mx)+'</small>'+(where?'<small class="wk '+(cur>=mx?'up':'dn')+'">'+where+'</small>':'')+'</span>'}
        out.push('<div class="mkrow">'+ic(k)+'<span class="nm '+qc(k)+'">'+k.replace(/&/g,'&amp;').replace(/</g,'&lt;')+'<small>'+(sub.join(' · ')||'&nbsp;')+'</small><small class="best" data-k="'+k.replace(/"/g,'&quot;')+'" hidden></small></span>'
          +'<span class="mkp">'+(cur?m(cur):'<span class="muted">No listings</span>')+(why?'<small>'+why+'</small>':'')+'</span>'
          +range+'<span class="mkt-tag">'+(tag?'<span class="tt '+tc+'">'+tag+'</span>':'')+'</span></div>');
      }
      box.innerHTML=out.join('');
    }
    const note=document.getElementById('mknote');
    if(note)note.textContent=maxPrior>=2?'':'These items were added on December 7, 2026. Prices show now; the Sell now and Hold tags start once there are 2 days of history here, and get more reliable over the first week.';
  }
  // one compact dashboard row: icon | name, value / sub line, tag
  function dashRow(o){
    const li=document.createElement('li');
    li.insertAdjacentHTML('afterbegin',o.icon||'');
    const a=document.createElement(o.href?'a':'b');a.className='nm '+(o.cls||'');a.textContent=o.name;if(o.href)a.href=o.href;
    const p=document.createElement('span');p.className='dp';p.textContent=o.value||'';
    const u=document.createElement('span');u.className='muted du';u.textContent=o.sub||'';
    const t=document.createElement('span');t.className='tt '+(o.tagCls||'');t.textContent=o.tag||'';if(!o.tag)t.hidden=true;
    li.append(a,p,u,t);return li;
  }
  function renderDeals(D,P,m){
    const box=document.getElementById('deals'),rbox=document.getElementById('risers');if(!box)return;
    const hist=window.__mh||{};const dates=Object.keys(hist).sort().slice(-14);
    const uses={};
    for(const td of document.querySelectorAll('table.shop.ah td[data-item]')){const pid=td.closest('.panel').id;const nm=document.getElementById('t-'+pid).textContent.trim();(uses[td.dataset.item]=uses[td.dataset.item]||new Set()).add(nm)}
    const lo=[],hi=[];let enough=0;
    for(const k in uses){
      if((D.estimates||[]).includes(k))continue;
      const vals=dates.map(d=>hist[d][k]).filter(v=>typeof v==='number'&&v>0);
      if(vals.length<3)continue;enough++;
      const cur=P[k]||vals[vals.length-1],prev=vals.slice(-8,-1),avg=prev.reduce((a,b)=>a+b,0)/prev.length,pct=Math.round((cur-avg)/avg*100);
      if(pct<=-10)lo.push({k,pct,cur,avg});else if(pct>=15)hi.push({k,pct,cur,avg});
    }
    lo.sort((a,b)=>a.pct-b.pct);hi.sort((a,b)=>b.pct-a.pct);
    const fill=(bx,list,empty,note,tag,cls)=>{if(!bx)return;const ul=bx.querySelector('.dlist'),n=bx.querySelector('.dnote');ul.innerHTML='';
      if(!enough){n.textContent='This fills in once there are 3 days of daily prices to compare.';return}
      if(!list.length){n.textContent=empty;return}
      n.textContent=note;
      for(const d of list.slice(0,6))ul.appendChild(dashRow({icon:window.__ic?window.__ic(d.k):'',name:d.k,cls:window.__qc?window.__qc(d.k):'',value:m(d.cur),sub:'usually '+m(d.avg)+' · '+[...uses[d.k]].join(', '),tag:(d.pct<0?-d.pct+'%% under':'+'+d.pct+'%% over'),tagCls:cls}))};
    fill(box,lo,'Nothing in these guides is 10%% or more under its recent average right now.','Materials at least 10%% under their average of the last week. Good time to stock up.','',  'lo');
    fill(rbox,hi,'Nothing in these guides is 15%% or more over its recent average right now.','Materials 15%% or more over their average of the last week. Wait for them to settle if you can.','','hi');
  }
  function renderTrends(D){
    const hist=window.__mh||{};const dates=Object.keys(hist).sort().slice(-14);
    for(const td of document.querySelectorAll('td[data-trend]')){
      const k=td.dataset.trend;const vals=dates.map(d=>hist[d][k]).filter(v=>typeof v==='number'&&v>0);
      td.textContent='';
      if(vals.length>=2){
        const W=44,Hh=14,mn=Math.min(...vals),mx=Math.max(...vals),r=(mx-mn)||1;
        const pts=vals.map((v,i)=>`${(i*(W-2)/(vals.length-1)+1).toFixed(1)},${(Hh-1-(v-mn)*(Hh-2)/r).toFixed(1)}`).join(' ');
        const NS='http://www.w3.org/2000/svg';const sv=document.createElementNS(NS,'svg');sv.setAttribute('viewBox',`0 0 ${W} ${Hh}`);sv.setAttribute('width',W);sv.setAttribute('height',Hh);sv.setAttribute('class','spark');sv.setAttribute('aria-hidden','true');
        const pl=document.createElementNS(NS,'polyline');pl.setAttribute('points',pts);pl.setAttribute('fill','none');pl.setAttribute('stroke','currentColor');pl.setAttribute('stroke-width','1.5');sv.appendChild(pl);td.appendChild(sv);
      }
      const tag=document.createElement('span');tag.className='tt';
      if(vals.length>=3){
        const cur=vals[vals.length-1],prev=vals.slice(-8,-1),avg=prev.reduce((a,b)=>a+b,0)/prev.length,pct=Math.round((cur-avg)/avg*100);
        if(pct<=-5){tag.classList.add('lo');tag.textContent=`${-pct}%% under avg`}else if(pct>=5){tag.classList.add('hi');tag.textContent=`${pct}%% over avg`}else{tag.classList.add('mid');tag.textContent='normal'}
        tag.title=`Today vs the average of the previous ${prev.length} days`;
      }else{tag.classList.add('new');tag.textContent='new';tag.title='Not enough daily prices yet. The trend tag appears after 3 days.'}
      td.appendChild(tag);
    }
  }

  const CITIES={alliance:['Stormwind City','Ironforge','Darnassus'],horde:['Orgrimmar','Undercity','Thunder Bluff']};
  const short=c=>c.replace(' City','');
  let st={fac:'alliance',city:'any'};
  let mk={region:'US',rule:'PvE'};
  try{const v=JSON.parse(localStorage.getItem('craft150-mkt')||'null');if(v&&v.region&&v.rule)mk=v}catch(err){}
  try{const v=JSON.parse(localStorage.getItem('craft150-pick')||'null');if(v&&CITIES[v.fac])st=v}catch(err){}
  const cityBox=document.getElementById('cities');
  const render=()=>{
    window.__fac=st.fac;window.__mkt=mk;
    for(const b of document.querySelectorAll('.opt[data-region]'))b.setAttribute('aria-pressed',b.dataset.region===mk.region?'true':'false');
    for(const b of document.querySelectorAll('.opt[data-rule]'))b.setAttribute('aria-pressed',b.dataset.rule===mk.rule?'true':'false');
    for(const b of document.querySelectorAll('.opt[data-fac]'))b.setAttribute('aria-pressed',b.dataset.fac===st.fac?'true':'false');
    cityBox.innerHTML=['any',...CITIES[st.fac]].map(c=>`<button class="opt" type="button" data-city="${c}" aria-pressed="${c===st.city}">${c==='any'?'Any city':short(c)}</button>`).join('');
    const fname=st.fac==='horde'?'Horde':'Alliance';
    for(const t of document.querySelectorAll('table.trainers')){
      const rows=[...t.tBodies[0].rows];
      const mine=rows.filter(r=>r.dataset.f===st.fac||r.dataset.f==='both');
      const shown=new Set();
      for(const rk of ['A','J','X','R']){
        const ofRank=mine.filter(r=>r.dataset.r===rk);
        const inCity=st.city==='any'?ofRank:ofRank.filter(r=>r.dataset.c===st.city);
        (inCity.length?inCity:ofRank).forEach(r=>shown.add(r));
      }
      rows.forEach(r=>r.hidden=!shown.has(r));
      const note=t.parentElement.querySelector('.tnote');
      if(note){
        const miss=t.classList.contains('allr')?[]:['J','X'].filter(rk=>st.city!=='any'&&!mine.some(r=>r.dataset.r===rk&&r.dataset.c===st.city));
        const lbl={J:'Journeyman',X:'Expert'};
        note.textContent=miss.length?`${short(st.city)} has no ${miss.map(k=>lbl[k]).join(' or ')} trainer for this profession, so the nearest ones are shown.`:'';
      }
      const pid=t.closest('.panel').id;
      for(const sp of document.querySelectorAll(`.trn[data-p="${pid}"]`)){
        const list=[...shown].filter(r=>r.dataset.r===sp.dataset.r).map(r=>`${r.dataset.n} (${short(r.dataset.c)})`);
        sp.textContent=list.length>2?list.slice(0,-1).join(', ')+' or '+list.at(-1):list.join(' or ');
      }
    }
    for(const t of document.querySelectorAll('.tip[data-city]'))t.hidden=!(st.city===t.dataset.city||(st.city==='any'&&CITIES[st.fac].includes(t.dataset.city)));
    for(const a of document.querySelectorAll('a.pricelink[data-wowfah]'))a.href=`https://wowfah.com/us/normal/${st.fac}/item/${a.dataset.slug}`;
    for(const el of document.querySelectorAll('.facname'))el.textContent=fname;
    for(const el of document.querySelectorAll('[data-only]'))el.hidden=el.dataset.only!==st.fac;
    for(const el of document.querySelectorAll('.rcp[data-ra]'))el.title=st.fac==='horde'?el.dataset.rh:el.dataset.ra;
    const D=window.__D;
    const pn=document.getElementById('pnote');
    pn.textContent=(st.fac==='horde'&&D&&!D.hordeAsOf)?'Horde auction prices arrive with the next morning refresh. Until then, totals use Alliance prices. Live-price links already point to the Horde auction house.':'Prices, trainer lists and training stops below follow your choices.';
    applyPrices();
    try{localStorage.setItem('craft150-pick',JSON.stringify(st));localStorage.setItem('craft150-mkt',JSON.stringify(mk))}catch(err){}
  };
  document.querySelector('.pick').addEventListener('click',e=>{
    const f=e.target.closest('[data-fac]'),c=e.target.closest('[data-city]'),rg=e.target.closest('[data-region]'),ru=e.target.closest('[data-rule]');
    if(rg){mk.region=rg.dataset.region;render();return}
    if(ru){mk.rule=ru.dataset.rule;render();return}
    if(f&&f.dataset.fac!==st.fac){st={fac:f.dataset.fac,city:'any'};render()}
    else if(c){st.city=c.dataset.city;render()}
  });
  try{window.__D=JSON.parse(document.getElementById('prices').textContent)}catch(err){}
  render();

  const slots=[
    {name:'Chest',id:5,when:'21–85: Enchant Chest - Inferior Stamina'},
    {name:'Bracers',id:9,when:'2–21 and 85–100: Enchant Bracer - Inferior / Minor Stamina'},
    {name:'Cloak',id:15,when:'100–130: Minor Protection. 220–225: Greater Defense'},
    {name:'Boots',id:8,when:'130–150: Minor Stamina. 165–200: Lesser Agility'},
    {name:'Gloves',id:10,when:'225–250: Enchant Gloves - Agility'},
    {name:'Shield',id:17,when:'270–275 and 295–299: Enchant Shield - Greater Stamina'}
  ];
  const mac=id=>`/run if StaticPopup1:IsShown() then StaticPopup1Button1:Click() else local r=ProfessionsFrame.CraftingPage.SchematicForm:GetRecipeInfo() C_TradeSkillUI.CraftEnchant(r.recipeID,1,nil,ItemLocation:CreateFromEquipmentSlot(${id})) end`;
  const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const box=document.getElementById('macros');
  box.innerHTML=slots.map((s,i)=>`<details${i===0?' open':''}><summary><span>${s.name} macro (slot ${s.id})<small>${esc(s.when)}</small></span></summary><div class="mbody"><div class="mbar"><button class="copy" type="button" data-i="${i}">Copy macro</button></div><pre class="macro" id="m${i}">${esc(mac(s.id))}</pre></div></details>`).join('');
  document.addEventListener('click',e=>{
    let b=e.target.closest('.chev');
    if(!b){const tr=e.target.closest('tr.hasnote');if(!tr||e.target.closest('a,button,input,.keep,.rcp'))return;b=tr.querySelector('.chev');}
    if(!b)return;
    const r=document.getElementById(b.getAttribute('aria-controls'));const open=b.getAttribute('aria-expanded')!=='true';
    b.setAttribute('aria-expanded',open?'true':'false');r.hidden=!open;b.title=open?'Hide tip':'Show tip';
  });
  document.addEventListener('click',e=>{
    const k=e.target.closest('.keep[title],.rcp[title]');if(!k)return;
    const n=k.nextElementSibling;
    if(n&&n.classList.contains('keepwhy')){n.remove();return}
    const w=document.createElement('span');w.className='keepwhy';w.textContent=k.title;k.after(w);
  });
  document.addEventListener('click',async e=>{
    const b=e.target.closest('button[data-copy]');if(!b)return;
    const t=b.dataset.copy,old=b.textContent;
    try{await navigator.clipboard.writeText(t);b.textContent='Copied';b.classList.add('done')}
    catch(err){b.textContent='Copy failed';b.title=t}
    setTimeout(()=>{b.textContent=old;b.classList.remove('done')},2000);
  });
  box.addEventListener('click',async e=>{
    const b=e.target.closest('.copy');if(!b)return;
    const pre=document.getElementById('m'+b.dataset.i);const txt=pre.textContent;
    try{await navigator.clipboard.writeText(txt);b.textContent='Copied';b.classList.add('done')}
    catch(err){const r=document.createRange();r.selectNodeContents(pre);const s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Selected, press Ctrl+C'}
    setTimeout(()=>{b.textContent='Copy macro';b.classList.remove('done')},2200);
  });

  let SK={};try{SK=JSON.parse(localStorage.getItem('craft150-skill')||'{}')||{}}catch(err){}
  const LBL={'1':'1–150','2':'150–225','3':'225–300','all':'1–300'};
  const setBr=(pid,b)=>{BR[pid]=b;for(const x of document.querySelectorAll(`.brk[data-p="${pid}"] button`))x.setAttribute('aria-pressed',x.dataset.b===b?'true':'false');const n=document.querySelector(`#${pid} .brname`);if(n)n.textContent=LBL[b];
    const fl=document.querySelector(`#${pid} .feeline`);if(fl){const F=JSON.parse(fl.dataset.fees);const S=b==='all'?['1','2','3']:[b];const c=S.reduce((a,k)=>a+F[k][0],0),u=S.reduce((a,k)=>a+F[k][1],0);const fm=c=>{const g=Math.floor(c/10000),r=c%%10000,sv=Math.floor(r/100);return g?g+'g '+String(sv).padStart(2,'0')+'s':(sv?sv+'s':r+'c')};fl.textContent=`+ ${fm(c)} training & recipes`+(u?` (${u} recipe fee${u>1?'s':''} not listed yet)`:'')}};
  const applySkill=(pid,auto)=>{
    const panel=document.getElementById(pid);const inp=document.getElementById('sk-'+pid);if(!panel||!inp)return;
    let v=parseInt(inp.value,10);if(!(v>=1))v=1;if(v>300)v=300;
    if(auto||!BR[pid])setBr(pid,v<150?'1':v<225?'2':'3');
    const S=BR[pid]==='all'?['1','2','3']:[BR[pid]];
    for(const r of panel.querySelectorAll('table.steps tr[data-b]'))r.classList.toggle('boff',!S.includes(r.dataset.b));
    for(const r of panel.querySelectorAll('tr.step')){const a=+r.dataset.s,e=+r.dataset.e;r.classList.toggle('done',v>1&&e<=v);r.classList.toggle('cur',v>1&&a<=v&&v<e)}
    for(const r of panel.querySelectorAll('tr.train,tr.legacy'))r.classList.toggle('done',v>1&&v>=+r.dataset.t);
    const {q,left,cur}=calc(pid,v,S);
    for(const td of panel.querySelectorAll('td[data-item]')){
      const k=td.dataset.item;const n=q[k]||0;
      td.dataset.qty=n;const row=td.closest('tr');row.querySelector('.qty').textContent=n;row.hidden=n===0;
    }
    for(const t of panel.querySelectorAll('table.shop')){const tb=t.tBodies[0];const any=[...tb.rows].some(r=>!r.hidden&&!r.classList.contains('none'));let n=tb.querySelector('tr.none');if(!n){n=document.createElement('tr');n.className='none';const c=document.createElement('td');c.colSpan=4;c.className='muted';c.textContent='Nothing left to buy here.';n.appendChild(c);tb.appendChild(n)}n.hidden=any}
    const st=panel.querySelector('.skstat');
    st.textContent=v<=1?"Enter your skill and the guide jumps to your range, and the steps and shopping list shrink to what's left.":v>=300?"You're at 300. That's all three Legacy points for this one.":(v===150||v===225)?`You're at ${v}. That's a Legacy point. Train up and keep going.`:`${left} step${left===1?'':'s'} left in ${LBL[BR[pid]]}${cur?`. You're on: ${cur}`:''}. Finished steps are greyed out and the shopping list only shows what you still need.`;
    if(v>1)SK[pid]=v;else delete SK[pid];
    try{localStorage.setItem('craft150-skill',JSON.stringify(SK))}catch(err){}
    applyPrices();
  };
  document.addEventListener('click',e=>{const b=e.target.closest('.brk button[data-b]');if(!b)return;const pid=b.parentElement.dataset.p;setBr(pid,b.dataset.b);applySkill(pid)});
  for(const inp of document.querySelectorAll('input.skill')){
    if(SK[inp.dataset.p])inp.value=SK[inp.dataset.p];
    inp.addEventListener('input',()=>applySkill(inp.dataset.p,true));
    applySkill(inp.dataset.p,true);
  }
  for(const b of document.querySelectorAll('button.reset'))b.addEventListener('click',()=>{const i=document.getElementById('sk-'+b.dataset.p);i.value='';applySkill(b.dataset.p,true);i.focus()});

  document.addEventListener('click',async e=>{
    const b=e.target.closest('button[data-exp]');if(!b)return;
    const panel=document.getElementById(b.dataset.p);
    const items=[...panel.querySelectorAll('table.shop.ah td[data-item]')].map(td=>[td.dataset.item,+td.dataset.qty]).filter(x=>x[1]>0);
    const name=document.getElementById('t-'+b.dataset.p).textContent.trim();
    const txt=b.dataset.exp==='auctionator'?['Craft150 '+name,...items.map(x=>`"${x[0]}";;;;;;;;;;;#;;${x[1]}`)].join('^'):items.map(x=>`${x[1]} ${x[0]}`).join('\\n');
    const old=b.textContent;
    try{await navigator.clipboard.writeText(txt);b.textContent=items.length?'Copied':'Nothing left to buy';b.classList.add('done')}
    catch(err){b.textContent='Copy failed';b.title=txt}
    setTimeout(()=>{b.textContent=old;b.classList.remove('done')},2000);
  });
  // Mining: which band you're in, and whether ore is worth more raw or smelted
  {
    const inp=document.getElementById('sk-mining'),stat=document.querySelector('#mining .mstat');
    const BAND=[...document.querySelectorAll('#mining table.mining tr.step')];
    const msk=()=>{let v=parseInt(inp.value,10);if(!(v>=1))v=0;if(v>300)v=300;
      let cur=null;for(const r of BAND){const a=+r.dataset.s,e=+r.dataset.e;const on=v>=1&&a<=v&&v<e;r.classList.toggle('cur',on);r.classList.toggle('done',v>1&&e<=v);if(on)cur=r}
      if(!v){stat.textContent='Enter your skill to see which ore still gives you points and where to find it.'}
      else if(v>=300){stat.textContent="You're at 300. Heavy Thorium in Mount Hyjal is the only vein left that needs it."}
      else if(cur){const z=[...cur.cells[2].querySelectorAll('span')].find(x=>!x.hidden);stat.textContent=`Mine ${cur.cells[1].textContent} in ${(z||cur.cells[2]).textContent}.`+(v>=50&&v<75?' Train Journeyman now.':v>=125&&v<150?' Train Expert now.':v>=200&&v<225?' Train Artisan now.':'')}
      try{if(v)localStorage.setItem('lc-mining',v);else localStorage.removeItem('lc-mining')}catch(err){}
    };
    try{const v=localStorage.getItem('lc-mining');if(v)inp.value=v}catch(err){}
    inp.addEventListener('input',msk);msk();
    window.__minePrices=(P,m)=>{
      for(const r of document.querySelectorAll('#mining tr[data-ore]')){
        const o=P[r.dataset.ore],b=P[r.dataset.bar],k=+r.dataset.per;
        r.querySelector('.mo').textContent=o?m(o):'—';r.querySelector('.mb').textContent=b?m(b*k):'—';
        const v=r.querySelector('.mv');
        if(!o||!b){v.textContent='—';continue}
        const d=b*k-o;v.innerHTML=Math.abs(d)<Math.max(5,o*0.05)?'About the same':d>0?`<b>Bars</b>, +${m(d)} each`:`<b>Ore</b>, +${m(-d)} each`;
      }
    };
    if(window.__P)window.__minePrices(window.__P,window.__m);
  }

}
</script>''' % (repr(ids).replace("'", '"'))
_PROFIMG = [p['id'] for p in profs if _os.path.exists(f"/home/claude/legacycrafting/icons/prof/{p['id']}.jpg")] + ['mining']
script = script.replace('__PROFIMG__', json.dumps(_PROFIMG)).replace('__ICONS__', json.dumps(ICONS)).replace('__CRAFTIDS__', json.dumps([p['id'] for p in CRAFT]))

page = (head + SPRITE + RD.TOPBAR + hero + '\n' + RD.SHEET_OPEN + picker + RD.SHEET_CLOSE + '\n' + tab_css + '\n' + nav + '\n' + table_css + '\n' + extra_css + '\n' + overview + '\n' + market_panel + '\n' + craft_panel + '\n' + sec_css + '\n' + macro_css + '\n'
        + '\n'.join(panels) + '\n' + addon_section + '\n' + notes + '\n' + RD.CSS + '\n<script type="application/json" id="imap">' + json.dumps(RD.icon_map(), separators=(',',':')) + '</script>\n' + price_block + '\n' + sell_block + '\n' + script + '\n' + RD.JS + '\n<script data-goatcounter="https://extranet.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>\n</body>\n</html>\n')
page = _re_v.sub(r'<title>[^<]*</title>', '<title>Legacy Crafting · WoW Forever crafting guide to 300</title>\n<link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" href="apple-touch-icon.png"><link rel="alternate" type="application/json" href="data/prices.json" title="Auction house prices (JSON, copper)">', page, count=1)
open('/home/claude/guide/index.html', 'w').write(page)
print('ok', len(page))
