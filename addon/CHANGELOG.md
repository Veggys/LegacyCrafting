# Legacy Crafting Companion changelog

Newest first. CurseForge gets new minor and major versions (2.13.0, 3.0.0); patch versions (2.12.3) go to GitHub only, and their notes are included in the next CurseForge release's changelog.

## 2.17.2

- **Cheaper Engineering from 250 to 260.** The route now makes 15 Dense Blasting Powder and 4 Mithril Gyro-Shot instead of 44 Dense Blasting Powder. Make 69 Solid Blasting Powder at 175 (was 61) so you have enough for the Gyro-Shot.
- **Engineering anvil reminders** now cover the steps from 160 to 300 that need one.

## 2.17.1

- **Expert Mining costs 50s.** The Mining card said 45s.
- **Lodestone.** From Mining 20 to 25, the Mining card mentions Lodestone, the new Forever camp item that trainers teach at 20.

## 2.17.0

- **Mining.** Mining now has its own card. It names the veins that still give you points at your skill (every time, usually or sometimes), where to find them for your faction, and when to train the next rank, with "Guide me here" buttons for the nearest Mining trainers. If you carry ore that still gives skill when smelted, it says so. There's no shopping list, since Mining is leveled by mining veins.

## 2.16.10

- **Shows what a craft needs nearby.** Craft cards list the recipe's requirements, like Cooking Fire, Anvil or Forge: green when you're close enough, red when you're not, updating as you move while your profession window is open. With the window closed they show without a color.
- The "Smelt first" note says to smelt at a forge.

## 2.16.9

- **Less clutter on craft cards.** The "Recipe:" line is hidden once you know the recipe. If the addon can't tell yet whether you know it, the line stays and gets a "Guide me here" button.

## 2.16.8

- **Exact vendor positions.** The addon now knows where the vendors and trainers it names actually stand (about 160 of them, from the CMaNGOS Classic database plus Forever-only NPCs), so "nearest" is measured to the NPC, not the middle of its zone.
- **Guide me to recipe vendors.** When the next step needs a recipe, the card has a "Guide me here" button for the nearest vendor or trainer, with the arrow and Target & mark, like trainers already had.
- **Help fix NPC data.** Opening a vendor or trainer that the guide places wrongly, or a vendor it doesn't know that sells recipes, is noted. `/lc export` lists them under "NPC positions to check" so they can be corrected.
- The addon is now licensed under the GPL-3.0 (see LICENSE.txt and NOTICE.md).

## 2.16.7

- **Recipe locations are shorter and only show your faction.** Where several vendors or trainers have a recipe, the card names the one closest to where you're standing and says how many there are; hover over the card for the full list. Horde characters no longer see Alliance vendors, and the other way round.

## 2.16.6

- **More places to buy recipes.** Recipe locations now list every vendor we could confirm for WoW: Forever. Brilliant Smallfish and Longjaw Mud Snapper are sold by cooking vendors in every capital and starting area (including Catherine Leland in Stormwind), and Roast Raptor, Bristle Whisker Catfish and the enchanting oils list more vendors too. Limited-stock recipes are marked.
- **Dalaran trainers.** Alard Schmied (Blacksmithing) and Charles Worth (Tailoring) in Dalaran teach Expert for the Alliance, and Kaylaena Springwhisper in Mount Hyjal teaches Artisan Engineering.

## 2.16.5

- **Ore counts toward the bars you need.** Blacksmithing and Engineering shopping lists now take ore in your bags and bank into account: a miner with 120 Mithril Ore is asked to buy 244 Mithril Bars instead of 364, and a line under the list says what to smelt first (Bronze from Copper and Tin Ore, Steel from Iron Ore plus Coal). Without enough Mining the counts stay the same and the line says what skill smelting needs.

## 2.16.4

- **The Artisan Cooking quest is now in the shopping list.** At Cooking 225 the list includes the 12 Giant Egg, 10 Zesty Clam Meat and 20 Alterac Swiss that Clamlette Surprise asks for, and drops them once you're past 225.
- Vendor prices for a few dyes, vials and threads updated to match the website.

## 2.16.3

- **First Aid and Cooking levels are detected again.** On WoW: Forever the game's profession list only reports your two main professions, so the addon missed First Aid and Cooking (and `/lc export` left them out) whenever you had a main profession. It now also reads them from your skills list.

## 2.16.2

- **Made materials now count in the shopping list.** Bolts of Runecloth (and other in-between materials like Bolts of Silk, blasting powder or Mithril Casings) that you've already made now count toward the raw materials the route set aside for them. Before, turning Runecloth into bolts made the list ask you to buy more Runecloth. Thanks to The Law for the report.

## 2.16.1

- `/lc export` no longer shows a stray dash after your name when the game gives no realm name.

## 2.16.0

- **New: `/lc export`.** Opens a box with a plain-text summary of your character: professions and skill, gold, bags, bank, guild bank and known recipes. It's already selected, so press Ctrl+C, paste it into Claude or another AI assistant, and ask things like "what should I craft with what I have?"
- The bank is remembered each time you open it, so the export includes it even when you're away from the bank.
- The addon now tells the CurseForge app which project it is, so the app recognizes it in your AddOns folder.

## 2.15.1

- Crafted items in the sell list now show their icons too, and items are in their rarity color straight away instead of only after the game has loaded them.
- "Profit" uses the same green as the site.

## 2.15.0

- **New look to match the site:** black and purple instead of teal. Purple buttons, tabs and skill bar, gold Legacy point marks and training cards, and a thin purple line along the top of the window.
- **Item icons and rarity colors:** shopping lists and the sell list show each item's icon, with uncommon, rare and epic items in their rarity color. The Profit view colors crafted items the same way.
- **Clearer sell list:** the better of Auction and Vendor now gets a soft purple highlight instead of colored text, and the other price is dimmed. In the step card the better price has a small purple marker.
- Gold, silver and copper use the same colors as the site.

## 2.14.2

- The guide moved to **legacycraftingguide.com**. The addon's Guide link points there (the old address still redirects).

## 2.14.1

- **AH / V tags in your bags:** crafted items from the routes get a small **AH** (auction house pays more) or **V** (vendor pays more) in the corner of their icon in the default bags. Bottom-right, or top-right when the item shows a stack count. Same rule as the tooltip: auction price after the 5% cut against the vendor price, shown only once both are known.
- `/lc bagtags` turns them off or on.

## 2.14.0

- **No early Artisan training:** the recipes the guide uses from 200 to 225 don't need Artisan rank or level 35, only the skill. Artisan training now comes at 225, where your skill stops.
  - Tailoring: Black Mageweave Shoulders, Bolt of Runecloth and Red Mageweave Bag, from Timothy Worthington (Theramore) or Daryl Stack (Tarren Mill).
  - Engineering: Unstable Trigger and Mithril Casing, from Springspindle Fizzlegear (Ironforge), Roxxik (Orgrimmar) or Buzzek Bracketswing (Gadgetzan).
  - Leatherworking: Nightscape Pants, from Drakk Stonehand (Aerie Peak) or Hahrana Ironhide (Camp Mojache).
  - Blacksmithing: Heavy Mithril Axe, from Bengus Deepforge, Saru Steelfury or Brikk Keencraft; Mithril Coif, from Brikk Keencraft in Booty Bay.
- Each of these steps now says which trainer teaches the recipe, and the "Learn the recipe" card points there.

## 2.13.5

- **Tailoring and Blacksmithing 140–150 no longer wait for Expert:** Bolt of Mageweave and Green Iron Bracers are taught by Expert trainers, but from skill 140 at any character level. The guide now has you learn the recipe at 140 (the card names the trainers) and train Expert at 150, where your skill is capped anyway.

## 2.13.4

- **Cooking:** the Expert Cookbook step now notes it needs character level 20, so the level check covers it too.

## 2.13.3

- **Level-gated training is now a choice, not a detour:** when the next training (and the recipe after it) needs a higher character level, the card explains that and offers two ways: **wait for the level** and follow the guide, or **reach your cap now** by repeating the previous recipe, with the extra materials and rough cost listed. The Craft button is clearly labelled for the second option and makes any missing materials (like bolts) first.

## 2.13.2

- **Character level for training:** when the next training needs a higher character level than you have (Journeyman 10, Expert 20, Artisan 35), the step card says so instead of sending you to the trainer.
  - If you're below your skill cap, it keeps you crafting the step before (e.g. Small Silk Pack to 150 while you wait for level 20 and Expert Tailoring), with a Craft button.
  - If you're at your cap, it tells you your skill stays put until you level.
- The card updates when you level up.

## 2.13.1

- The addon's version now shows in the top-right corner of the window, beside the close button. `/lc version` prints it too.

## 2.13.0

- **Make the materials you need first:** when a step uses something you craft yourself (bolts of cloth, blasting powder, cured hides…) and you don't have enough, the step card now says **Next: make materials** with how many to make and what they take. The Craft button makes them, then the card goes back to the step.
- **Step alerts no longer say "stop" too early:** if you reach the end of a step that makes materials for later steps (like Bolt of Silk Cloth at 120) without enough of them, the alert says how many more to make instead.

## 2.12.3

- **Fixed:** some crafted items were missing the sell note on their tooltip because the game spells them differently (e.g. "Double-Stitched Woolen Shoulders"). Tooltips now match items by ID, and by name regardless of capitalization.

## 2.12.2

- **Fixed:** the Craft button (and keybind) only worked the first time per recipe each session. After that it said "You haven't learned …" even for recipes you know.

## 2.12.1

- **Trainers by rank, corrected:** city trainers for all six crafting professions now follow the rank each one actually trains in WoW: Forever. Journeyman and Expert trainers won't talk to you until you have the skill for their rank.
- **Stormwind Tailoring:**
  - Lawrence Schneider teaches Apprentice (1–75).
  - **Sellandus** teaches Journeyman (75–150).
  - Georgio Bolero teaches Expert (150–225).
- The same kind of fix applies elsewhere, e.g. Lilyssia Nightbreeze is Stormwind's Journeyman Alchemy trainer and Tel'Athir is the Apprentice one.

## 2.12.0

- **Full bags warning:** when there's no room for what the next step makes, the step card says **Your bags are full** in red and the Craft button turns grey and reads **Bags full**.
- A part-full stack of the item still counts as room.
- Pressing the keybind with full bags now gives a clear message instead of doing nothing.
- The card updates as soon as you free a slot.

## 2.11.0

- **City picks itself:** the city button now starts on **Auto**, which shows trainers in the capital you're standing in, or the last one you visited. Your faction's cities only.
- Click the button to choose a city yourself; click past the last city to go back to Auto.
- Everyone is switched to Auto once with this update.

## 2.10.0

- **Learn the recipe first:** when the next step's recipe isn't learned yet, the step card now says **Learn <recipe>** instead of asking you to craft it.
  - Trainer recipes show your profession's trainers, with **Guide me to** buttons and the price once you've opened any trainer's list.
  - Patterns from vendors or drops show where to get them and what they cost.
  - Once you learn it, the card switches to the craft step on its own.
- The addon reads which recipes you know each time you open a profession window, so open each profession once after updating.

## 2.9.0

- **Sell notes on item tooltips:** hover any item the guide has you craft to see **Sell on Auction House** or **Sell to Vendor**, whichever pays more, with both prices underneath (auction price after the 5% cut). You still decide where it goes.
- Type `/lc tooltip` to turn the notes off or back on.

## 2.8.3

- **No more overlap with the profession tabs:** the window now sits a little further from the profession frame, so the profession buttons on its right edge stay visible.
- **Guild bank counts are kept per guild.** A character not in a guild no longer sees another character's guild bank items; the guild bank section says **Not in a guild** instead. Open your guild vault once on a guild character to record its counts again.

## 2.8.2

- **Correct trainers:** city trainer lists for all six crafting professions are rebuilt from WoW: Forever's own data, with new coordinates. Sellandus (Stormwind) is removed from Tailoring, since he doesn't train it.
- **"Learn it here" only suggests Apprentice trainers**, preferring one who also teaches Journeyman, so one visit covers 1–150. Stormwind Tailoring now points to Georgio Bolero.

## 2.8.1

- **Tidier profession row:** professions you've learned show first. The rest fold behind a **+** at the end of the row; click it to show or hide them (remembered). A profession you're looking at always stays visible.

## 2.8.0

- **Cooking and First Aid:** both secondary professions now have a full 1–300 leveling route, with two routes each. First Aid: the Bandage route (cloth) or the Potion route (herbs to 150). Cooking: the Fish route (fish from the auction house) or the Meat route (beast meat and trainer recipes, fish at the end). A switch on the Level up tab picks your route.
- **Expert book and Artisan quest steps:** the addon points you to the book vendor or quest giver, with the guide arrow, instead of a trainer.
- **Profit tab** works for Cooking and First Aid too.
- **More accurate vendor prices:** vendor items now use Blizzard's own prices (for example, Rune Thread is 50s each).

## 2.7.0

First CurseForge release.

- **Profit tab:** every recipe you know, ranked by profit per craft, with a minimum-profit slider, cooldowns, and *Scan shown* / *Scan all*
- **Built-in auction house scanner**, and uses Auctionator's prices if you have it
- **Bank and guild bank pulls**, plus sell values (auction vs. vendor)
- **Optional 1–300 leveling route** with step alerts
