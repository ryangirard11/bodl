# Side league stats setup (S2 Bottom of the Barrel)

Reports land in the hidden tab **Stats Landing Page**: one row per kid per game, both teams, game info on every row.
Each game also gets a newspaper-style box score on a **Box Scores** tab (made with the first game, same look as the main league sheet), and a "Box score" link at the end of each landing row. No other tab is touched. If both coaches report the same game it's written once and marked "Confirmed by both coaches".

## 1. Install the script (once, by whoever owns or can edit the sheet)
1. Open the side league sheet > **Extensions > Apps Script**.
2. Delete whatever is in Code.gs, paste all of `SideLeague.gs`, click Save.
3. **Deploy > New deployment** > gear > **Web app**. Execute as: **Me**. Who has access: **Anyone**. Deploy, allow access.
4. Copy the **Web app URL** (ends in `/exec`).
5. Optional check: pick `testReport` next to Debug and Run. A fake "Bombers vs Fishes" game appears on Stats Landing Page. Delete those rows.

## 2. Point the reporter at it
In the game copy's `stats\report_settings.txt`, set:
```
url=<the /exec link from step 4>
key=56444e0429cf
```
(A ready file is `report_settings.txt` next to this one; just paste the link in.)

## Columns
Game ID, Played, Status, Reported by, Field, Online, Innings, Team, Team #, Side, Coach, Opponent, Opp coach,
Result, Team R, Opp R, Team line, Order, Kid #, Player,
G AB H 1B 2B 3B HR RBI R BB SO SB E (batting, same order as the coach tabs' game blocks),
BF HA RA K BB(pitching) PT B S IP (same order as the coach tabs), Outs, Version, Received, Box score (link).
IP is outs/3 as a number (5 outs = 1.67) so it sums correctly; Outs is the exact count.

## Changing the script later
Deploy > Manage deployments > pencil > Version: **New version** > Deploy. The link stays the same.
