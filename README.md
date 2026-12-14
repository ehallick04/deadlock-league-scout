# deadlock-league-scout

Scouting, match finding and standings for the DSE Deadlock league.

Live: https://deadlock-league-scout.streamlit.app

Data comes from the public [deadlock-api.com](https://deadlock-api.com); no API
key or login is needed. League teams and players are in `rosters.json`.

## What it does

The app has three modes, picked in the sidebar.

- **Teams** — pick league teams (or paste account IDs, or import a team page) and
  get a scouting report in tabs: By hero, By player, By team, Matches, Comps,
  Build order, Objectives and Raw data.
- **Matches** — finds the custom games league teams played against each other,
  with no match IDs submitted. A game counts when at least 4 of one team's roster
  are on one side and at least 4 of another league roster are on the other, so a
  stand-in or two doesn't hide it. Shows date, opponent, result and both lineups.
  - **Show: Games** lists each game. **Sets** groups back-to-back games between
    the same two teams (nothing in between, each game starting within 5 hours of
    the last); most wins takes the set, equal wins is a draw. **Heroes** shows
    which heroes a team played, its record on each, and who played them.
  - **One team** or **Whole league**. The whole-league scan takes 1–3 minutes,
    lists each game once, and keeps same-division games by default since
    cross-division ones are usually scrims.
  - Dates can be days back, since a date, or a range (UTC). Every view exports to CSV.
- **Standings** — every league team ranked by its players' average rank, across
  the league and within each division. Unranked players don't count; teams with
  too few ranked players aren't placed. Can average just the top 6.

## Running it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```

`run.sh` runs `streamlit run app.py` through `.venv`. Don't run it from
Anaconda's base environment; its pyarrow is broken and no table will render.

Tests:

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest -q tests
```

## Exporting league games to CSV

`scan_league.py` scans every league team and writes one CSV. Pick the kind of row:

```bash
.venv/bin/python scan_league.py            # one row per game (default)
.venv/bin/python scan_league.py --sets     # one row per set: score, winner, match IDs
.venv/bin/python scan_league.py --heroes   # one row per team and hero: games, W/L, who played it
```

Options for any of them:

| Option | Default | What it does |
|---|---|---|
| `--days N` | 30 | Look back N days |
| `--since YYYY-MM-DD` / `--until YYYY-MM-DD` | | A date range in UTC; `--since` overrides `--days`, `--until` is inclusive |
| `--same-division` | off | Only games between teams in the same division (drops most scrims) |
| `--min N` | 4 | Players from each roster needed on their side; 6 means full rosters only |
| `--out FILE` | `league_games.csv` | Where to write |

A per-game row has the match ID, date, both teams and divisions, whether they're
in the same division, the winner, how many of each roster played, stand-ins, and
each side's heroes. The Matches tab on the site offers the same exports with a
Download CSV button.

## Updating rosters

Matching only finds games played on accounts in `rosters.json`, so keep it
current. Save the league's roster pages (the harvester in the app sidebar saves
them all in one go), then:

```bash
.venv/bin/python build_rosters.py dse_rosters.html --directory teams.html
```

A team whose page comes back empty keeps its last roster; teams marked disbanded
are dropped.

## Files

### The app

| File | What it does |
|---|---|
| `app.py` | Entry point. Page setup, the pyarrow check, the password gate, the sidebar (mode, who to look at, time window, game mode), and the whole Teams mode with its tabs. Loaders named `load_*` wrap `deadlock.py` calls in Streamlit's cache. |
| `match_finder_view.py` | The Matches mode: one team or the whole league, the date options, Games / Sets / Heroes views and their CSV downloads. |
| `standings_view.py` | The Standings mode, drawn from `team_ranks.standings()`. |
| `objectives_view.py` | The Objectives tab in Teams mode. Only works when `deadlock-server` is configured. |
| `run.sh` | Starts the app through `.venv`. |

### Logic

| File | What it does |
|---|---|
| `head_to_head.py` | The match finder. `find_matches` keeps games where two league rosters faced each other; `dedupe` keeps one row per game; `group_sets` builds sets; `scan` does every team at once, splitting any request that came back full; `hero_pool` and `player_heroes` tally heroes. No Streamlit, fully tested. |
| `team_ranks.py` | Standings. Fetches ranks in bulk and averages them on ladder rungs, not raw badge numbers (badge = tier × 10 + subrank, subranks 1–6, so 76 → 81 is one step). |
| `deadlock.py` | What the API data means: ranks, heroes, hero stats, team reports, lineups, builds, buy orders, item flow, ability orders and comps. Match fields are read only through `match_body`, `match_players`, `side_of`, `player_won`, `winning_side`, `start_epoch` and `purchases`, which accept the two encodings the API uses and raise `UnexpectedResponse` on anything else. |

### Data access

| File | What it does |
|---|---|
| `api.py` | The only module that calls deadlock-api.com. `get_json` caches responses on disk under `cache/` (finished matches for a year, assets for a week, most else for 6 hours) and retries on rate limits. Also exports and imports cache bundles, which the sidebar uses to survive Streamlit Cloud restarts. |
| `server.py` | Optional client for `deadlock-server`. When `DEADLOCK_SERVER` is set, match metadata goes through the server instead of the API, in the same shape. Unset, nothing changes. |
| `store.py` | Optional local SQLite copy of matches and purchases (`deadlock.sqlite`), so the Build order tab can work without requests. `python store.py sync <account ids>` fills it; `python store.py status` shows what it holds. |

### Rosters

| File | What it does |
|---|---|
| `rosters.json` | Every league team: region, division, players (Steam account IDs) and roles. Committed. |
| `teams.py` | Loads `rosters.json` into `TEAMS` and `LEAGUE`, with lookups by division, name and account. |
| `build_rosters.py` | Turns saved DSE roster pages into `rosters.json`. |
| `roster_import.py` | Parses team pages, pasted rosters and harvested bundles. Also holds the bookmarklet and the harvester script the sidebar offers. |

### Tools and support

| File | What it does |
|---|---|
| `scan_league.py` | Command line: every league game, set or team hero pool to CSV (see above). |
| `api_reference.py` | Writes `docs/API_REFERENCE.md` from the API's OpenAPI spec and one live match. Re-run after an API change and read the diff. |
| `gate.py` | Optional password gate for the deployed app; `python gate.py` makes a password hash. |
| `safe.py` | Escapes player names before they're shown as markdown. |

### Docs and tests

| File | What it does |
|---|---|
| `docs/CODE_GUIDE.md` | Where everything lives and which files to touch for common changes. |
| `docs/API_REFERENCE.md` | The API's real fields, defaults and rate limits, including what the official docs leave out. Read this before adding an API call. |
| `docs/ROADMAP.md` | What's done and what's next. |
| `BUGS.md` | Bug log. |
| `tests/` | `test_head_to_head.py` (match finding, sets, heroes), `test_team_ranks.py` (ranks and standings), `test_metadata.py` (both API encodings read the same). Made-up data; nothing calls the API. |

### Not committed

`cache/`, `heroes.json`, `items.json`, `ranks.json`, `deadlock.sqlite` and any
`*.csv` are created as the app runs and can be deleted; they're fetched again.
`.streamlit/secrets.toml` holds credentials.

## Configuration

Everything is optional. Copy `.streamlit/secrets.toml.example` to
`.streamlit/secrets.toml` (or paste it into the Secrets box on Streamlit Cloud):

- `DEADLOCK_SERVER`, `DEADLOCK_SERVER_EMAIL`, `DEADLOCK_SERVER_PASSWORD` — read
  matches through `deadlock-server`. Needed for the Objectives tab.
- `APP_PASSWORD`, or `[APP_USERS]` for one password per team — put the app behind
  a password. Make the hash with `python gate.py`.
- `DEADLOCK_API_KEY` (environment variable) — raises the API's rate limits.

## Limitations

- Games played on accounts that aren't in `rosters.json` (smurfs, unregistered
  subs) aren't found.
- Sets are grouped by a rule: a set broken by a long gap shows up as two.
- It can't tell an official league match from a scrim between the same two
  teams; same-division is the best signal it has.
