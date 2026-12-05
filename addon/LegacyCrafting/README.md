# Legacy Crafting (WoW: Forever addon)

In-game companion to the [Crafting to 300 Guide](https://veggys.github.io/LegacyCrafting/).

- Reads your profession skill and shows the next recipe and how many more crafts it needs.
- A shopping list for your current range (1-150, 150-225 or 225-300) that counts what's in your bags and bank.
- Tells you when it's time to train and lists the trainers for your faction (and city). **Guide me to** shows its own arrow with the distance in yards, and puts an X on the trainer when you get close.
- Shows the next Legacy point at 150, 225 or 300.
- With Auctionator installed: prices next to the shopping list, and one click sends the list to Auctionator's Shopping tab with exact names and amounts.

It only reads and displays information. It never crafts, buys or clicks anything for you.

## Install

1. Unzip so you have a `LegacyCrafting` folder.
2. Put it in the `Interface\AddOns` folder of your WoW: Forever client (inside the World of Warcraft folder, in the subfolder for Forever, next to its other addons).
3. Restart the game or type `/reload`.

## Updating

Replace the files in the `LegacyCrafting` folder, then type `/reload` in game. A full restart is only needed if an update adds a new file or changes the `.toc`.

## Use

- `/lc` or the minimap button opens the window. It also opens beside your profession window (untick **Auto** to stop that).
- `/lc minimap` hides or shows the minimap button. `/lc reset` moves the window back to the middle.
- Prices and totals stay on the website: click **Guide link** in the window.

No other addons needed. Auctionator is optional: if you have it, prices and a Send to Auctionator button appear.

Works with the English game client. Bank items are counted once you've opened your bank.

## Credits

- Parchment: made from ambientCG's Paper005 texture (CC0), ambientcg.com.
- Icons (gavel, coins, wax seal, quill, arrow): game-icons.net by Lorc and Delapouite, CC BY 3.0.
- Headings use the game's built-in Morpheus font.
