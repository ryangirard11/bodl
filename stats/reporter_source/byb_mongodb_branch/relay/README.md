# BYB-SaveState stats relay

A tiny web app that receives REPORT STATS games from the players' stats reporters and saves each one as a
"Game" record in MongoDB. The MongoDB password lives only in this app's settings, never in the patcher zip.

## Set it up (about 15 minutes, all free)

1. **MongoDB Atlas** (mongodb.com/atlas): make a free cluster. Under Database Access add a user with a long
   password that can read and write. Under Network Access allow `0.0.0.0/0` (the web app's address changes).
   Click Connect > Drivers and copy the connection string (`mongodb+srv://...`), with the password filled in.
2. **Vercel** (vercel.com): sign up, make a new project and upload this `relay` folder (or put it in a GitHub
   repository and import that).
3. In the Vercel project, Settings > Environment Variables, add:
   - `MONGODB_URI` = the connection string from step 1
   - `MONGODB_DB` = the database name (for example `byb`)
   - `MONGODB_COLLECTION` = the collection name (for example `games`)
   - `LEAGUE_KEY` = the `key=` value from the patcher's `stats/report_settings.txt`
4. Redeploy. Opening `https://<your-project>.vercel.app/api/report` in a browser should say the relay is running.
5. Put that link in `report_settings.txt` as `url=https://<your-project>.vercel.app/api/report`.

## What it saves

One record per game (GameID is the same on both coaches' computers, so a game is saved once):
`GameID`, `Away Coach ID`, `Home Coach ID`, `Home Coach Stats` and `Away Coach Stats` (`Kid1`..`Kid9` by batting
order, each with Name, Kid ID, Batting Order, Position, Batting {G AB H 1B 2B 3B HR RBI R BB SO SB E} and
Pitching {BF H R K BB Pitches Balls Strikes Outs}, plus `team` {Name, Team No, Runs, Hits, Errors, Line Score}),
`Played`, `Version`, `Field`, `Innings`, and the relay adds `Reported By` (coach names), `Confirmed` (true once
both coaches reported it) and `Received`.

## Moving to your own server later

The reporter just POSTs JSON `{"key", "helper", "reportedBy", "game"}` to the `url=` link and expects
`{"ok": true, "result": "new" | "confirmed" | "repeat"}` back. Any server that does the same can replace this one:
change `url=` in report_settings.txt (and ship it in the patcher). `api/report.js` shows exactly what it does.
