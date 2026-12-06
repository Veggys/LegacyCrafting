# Legacy Crafting (WoW: Forever addon)

In-game companion to the [Crafting to 300 Guide](https://veggys.github.io/LegacyCrafting/).

- Reads your profession skill and shows the next recipe and how many more crafts it needs.
- A shopping list for your current range (1-150, 150-225 or 225-300). Bags and bank are counted separately, and with your bank open, **Grab from bank** moves the materials you need into your bags. An **In guild bank** section shows what your guild vault has, and **Grab from guild bank** takes it (within your withdrawal limits).
- Tells you when it's time to train and lists the trainers for your faction (and city). **Guide me to** shows its own arrow with the distance in yards, and when you get close, a **Target & mark** button targets the trainer and puts an X on them.
- Shows the next Legacy point at 150, 225 or 300.
- An **Enchant** button (press twice per craft: enchant, then confirm) that picks the right recipe and gear slot for you, and a **Craft** button for regular recipes. Bind it to a key under Keybindings > AddOns > Legacy Crafting.
- Prices from your own realm: at the auction house, **Scan prices** looks up today's prices for your shopping list and the crafts you'll sell. With Auctionator installed, its prices are used automatically and one click sends the list to Auctionator's Shopping tab.
- **Sell what you make:** shows what the crafts left over in your current range are worth (auction price after the 5% cut, or the vendor price) and your net cost or profit.

It only reads and displays information. It never crafts, buys or clicks anything for you.

## Install

1. Unzip so you have a `LegacyCrafting` folder.
2. Put it in the `Interface\AddOns` folder of your WoW: Forever client (inside the World of Warcraft folder, in the subfolder for Forever, next to its other addons).
3. Restart the game or type `/reload`.

## Updating

Replace the files in the `LegacyCrafting` folder, then type `/reload` in game. A full restart is only needed if an update adds a new file or changes the `.toc`.

## Use

- `/lc` or the minimap button opens the window. It also opens beside your profession window (untick **Auto** to stop that).
- Drag the grip in the bottom-right corner to resize the window. `/lc minimap` hides or shows the minimap button. `/lc reset` puts the window back to its normal size and position.
- Prices and totals stay on the website: click **Guide link** in the window.

No other addons needed. Auctionator is optional: if you have it, its prices are used and a Send to Auctionator button appears.

Works with the English game client. Bank items are counted once you've opened your bank.

## Credits

- Icons (gavel, coins, arrow): game-icons.net by Lorc and Delapouite, CC BY 3.0.
