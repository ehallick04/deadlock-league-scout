# deadlock-league-scout

Scouting and standings for the Deadlock league.

Live: https://deadlock-league-scout.streamlit.app

- **Teams** - pick league teams (or paste account IDs / import a team page) and
  get a report: most-played heroes, players, team lineups, matches, comps, build
  orders.
- **Matches** - finds a team's custom games against other league teams by
  checking who was on each side (at least 4 of each roster on opposite sides by
  default), so nobody has to submit match IDs. Shows date, opponent, result and
  both lineups, and exports to CSV. Dates can be days back, since a date, or a
  date range (UTC). Switch Show to **Sets** to group back-to-back games between
  the same two teams (no other game in between, next game within 5 hours of the last) into
  one set; whoever wins more games takes it, equal wins is a draw. **Heroes**
  shows which heroes a team played, its record on each and who played them,
  plus a per-player breakdown. "Whole league" scans every team at once
  (1-3 minutes) and lists each game once, same-division games by default
  since cross-division ones are usually scrims.
- **Standings** - every league team ranked by its players' average rank.
  Unranked players don't count and teams with too few ranked players aren't
  placed. Can also average just the top 6.

Data comes from [deadlock-api.com](https://deadlock-api.com). Rosters are in
`rosters.json`.

## Running it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```

Don't run it from anaconda's base env, pyarrow is broken there.

Tests: `.venv/bin/pip install pytest && .venv/bin/python -m pytest -q tests`

## Collecting every league game

```bash
.venv/bin/python scan_league.py                     # last 30 days -> league_games.csv
.venv/bin/python scan_league.py --days 7 --same-division
.venv/bin/python scan_league.py --since 2026-11-01 --until 2026-11-15
.venv/bin/python scan_league.py --sets --out league_sets.csv
.venv/bin/python scan_league.py --heroes --out league_heroes.csv
```

## Updating rosters

Save the league's roster pages (the harvester in the app sidebar does it in one
go), then:

```bash
.venv/bin/python build_rosters.py dse_rosters.html --directory teams.html
```

## Notes

- Badges are tier*10 + subrank with subranks 1-6, so you can't average them
  directly (76 -> 81 is one step). `team_ranks.py` averages ladder rungs instead.
- `docs/API_REFERENCE.md` is the API's real request and response fields; regenerate it with
  `.venv/bin/python api_reference.py` after an API change.
- `.streamlit/secrets.toml.example` has the optional server and password
  settings. The Objectives tab only works with the server.
