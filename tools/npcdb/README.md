# NPC table

Builds `build/npcs.json` (published as `data/npcs.json`): where the vendors and trainers the guide names stand.

1. `extract.py` reads the CMaNGOS Classic database dump (`Full_DB/ClassicDB_*.sql.gz` from https://github.com/cmangos/classic-db, GPL-3.0) into `cmangos_extract.json`.
2. `calib.py` fits world-to-map conversions per zone from NPCs with known Forever map positions (`zone_fits.json`). Forever's Stormwind map differs from 1.12, so Stormwind uses this fit.
3. `build_npcs.py` converts world positions to map coordinates with the 1.12 client's WorldMapArea bounds (`WorldMapArea.csv`, not included: Blizzard client data, e.g. from Gamemechanicwow/wow-tables `clients/1.12.0.5595`), checked against 94 known trainer positions (within 0.1%).
4. `make_table.py` picks every NPC the guide names (trainers, recipe vendors, names in recipe text), adds Forever-only NPCs by hand, and cross-checks recipe vendor lists against the database's vendor stock.

Paths in the scripts point at the build machine; adjust before running.
