# BODLS 3.1.7: field boosts and nerfs switched off

Ryan asked (2026-11-23) to remove every player boost and nerf that comes from a **field**, for now, and to be able to put them back later. 3.1.7 switches them off; nothing was deleted.

## What was switched off

**In the game's own code (`room-2-239.scr`, game script 239):**

| Field | Player | What it did |
|---|---|---|
| Eckman Acres (field 3) | Kimmy Eckman | Her home-field boost |
| Steele Stadium (field 6) | Ernie Steele | His home-field boost |

**From the stadium files (`player_boosts` in each `.stadium` manifest; the copy wrote them into game script 381). Numbers are the stat changes, by the game's stat number:**

| Stadium | Player (kid number) | Change |
|---|---|---|
| Casa de Pablo | Pablo Sanchez (25) | stat 4 +15 |
| Dubois Diamond | Marky Dubois (23) | 2 +40, 4 +30, 5 +20, 6 +10, 7 +20, 8 +20, 9 +20 |
| Metrodome | Marty Cordova (47) | 1 +55, 3 +50, 4 +17, 6 +4, 7 +11, 8 +34, 9 +44 |
| Metrodome | kid 281 | 1 +40, 2 +36, 3 +22, 4 +15, 5 +20, 6 +25, 7 +20, 8 +20, 9 +12 |
| Quantum Field | Dmitri Petrovich (21) | 1 +14, 3 +6, 4 +12, 5 +21, 6 +21, 7 +14, 8 +11, 9 +11 |
| Quantum Field | Reese Worthington (24) | 2 +5, 3 +6, 4 +13, 5 +26, 6 +20, 8 +30 |
| Webber Greens | Ashley Webber (8) | 1 +6, 2 +22, 3 +62, 4 +18, 5 +15, 6 +32, 7 +46, 8 +18 |
| Webber Greens | Sidney Webber (9) | 1 +6, 2 +22, 3 +62, 4 +18, 5 +15, 6 +32, 7 +46, 8 +18 |
| Wrigley Field | Sammy Sosa (36) | 1 +35, 3 +13, 4 +1, 8 +40, 9 +11 |
| Wrigley Field | Mark McGwire (57) | nerf: 7 -15, 8 -10, 9 -13 |

The `.stadium` files themselves are unchanged; they still hold these boosts.

## What was kept (not field boosts)

- Maria (always boosted, 87/75)
- Barbara Jones' +10 stamina for every teammate (like Cal Ripken Jr.)
- Marky Dubois' Red Sox boosts (and still none with the Bean Pushers)
- The online patch's own boosts

## How to turn them back on

1. **Game's own (Kimmy, Ernie):** `python3 fieldboosts_off.py <extracted tree> --on` (in `fields/source`). It changes `if (global390 == 3 && 0) {` back to `if (global390 == 3) {` and the same for 6 in script 239. Rebuild, then refresh `room-2-239.scr` from the new build (the patcher and the copy both ship it).
2. **Stadium boosts:** in `fields/install_stadiums.py` set `FIELD_BOOSTS = True` (near `def main`), or run it with `--field-boosts`. It then writes the `player_boosts` into script 381 again.
3. Bump the version and make a new patcher, as usual. The check code changes too (the installer mixes the switch into it), so players on different settings can't match by mistake.

Or just ask Claude: "turn the field boosts back on".
