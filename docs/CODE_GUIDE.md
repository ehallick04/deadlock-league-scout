# Deadlock league scout — Code guide

Read the section you need before searching the code. Update this file with every
feature: new files, new tabs or options, and a row under "Common changes".

## 1. Ground rules

| Topic | Rule |
|---|---|
| UI | Streamlit. `app.py` is the entry point; the sidebar radio picks a mode (Teams, Matches, Standings). Matches and Standings live in their own `*_view.py` with a `render()`; Teams is inline in `app.py`. |
| API calls | Only `api.py` talks to deadlock-api.com (`get_json`, with a disk cache under `cache/` and TTL rules). Finished matches are cached for good. |
| API fields | `docs/API_REFERENCE.md` lists what each endpoint takes and returns, including the two encodings of match metadata. Read it instead of guessing; regenerate with `api_reference.py`. |
| Server | `server.py` routes match metadata through deadlock-server **only** when `DEADLOCK_SERVER` is set. Unset means direct API, same behaviour. |
| Meaning of data | `deadlock.py` turns raw responses into ranks, heroes, lineups, builds. Match fields are read only through `match_body`, `match_players`, `side_of`, `player_won`, `winning_side`, `start_epoch` and `purchases`, which accept the two encodings in `docs/API_REFERENCE.md` and raise `UnexpectedResponse` on anything else. |
| Ranks | Badge = tier × 10 + subrank (1–6). Average on ladder rungs (`team_ranks.position` / `badge_at`), never raw badges. |
| Rosters | `rosters.json` (committed) is built by `build_rosters.py` from saved league pages; `teams.py` loads it into `TEAMS` / `LEAGUE`. |
| Untrusted text | Player names go through `safe._safe` before reaching markdown. |
| Access | `gate.py` adds an optional password gate from secrets; off when none is set. |
| Caching in the app | `@st.cache_data` around loaders in `app.py`; the league scan caches per session in `match_finder_view._scan` (a progress bar can't live inside `st.cache_data`). |

## 2. Folder map

```
app.py              Entry point. Page config, pyarrow check, gate, sidebar (mode, who,
                    window, game mode), then the Teams report: tabs By hero, By player,
                    By team, Matches, Comps, Build order, Objectives, Raw data. Loaders
                    load_* wrap deadlock.py calls in st.cache_data.
match_finder_view.py  Matches mode. render(): one team's games, Show = Games / Sets /
                    Heroes; render_league(): whole-league scan. _window() builds the
                    date options. _team_heroes / _league_heroes, _team_sets / _league_sets.
standings_view.py   Standings mode: render(badge_label=...) over team_ranks.standings().
objectives_view.py  The Objectives tab's report, drawn from what the server returns.
head_to_head.py     The match finder's logic: player_index, find_matches (min_each=4
                    per side), search, dedupe, scan (splits full batches), group_sets
                    (SET_GAP_S = 5 h), team_view, hero_pool, player_heroes, who.
team_ranks.py       Standings: position/badge_at (72 rungs), fetch_badges (bulk
                    /v1/players/rank, reads `badge`), team_strength, standings
                    (MIN_RANKED, top-6 option, competition ranking).
deadlock.py         What the data means: ids and ranks, hero assets, hero stats, team
                    reports, lineups (bulk_lineups), sides and winners, builds and buy
                    orders, ability orders, comps. Large; see ROADMAP housekeeping.
api.py              HTTP + disk cache: get_json, ttl_for, cache export/import/clear.
server.py           deadlock-server client: login/token, metadata, objectives,
                    find_players, profile_players, status. ServerError.
store.py            Optional local SQLite copy of matches (deadlock.sqlite, gitignored).
teams.py            TEAMS / LEAGUE from rosters.json: divisions, teams_in, search,
                    info, roster, roster_many, choices, find_player.
roster_import.py    Turn league team pages / pastes / harvested bundles into rosters
                    (parse_any, parse_dse_team, parse_dse_directory, BOOKMARKLET,
                    HARVESTER).
build_rosters.py    Saved pages -> rosters.json; keeps a team's last roster when its
                    page comes back empty; drops teams marked disbanded.
scan_league.py      CLI: every league game (or sets, or heroes) to CSV.
api_reference.py    Writes docs/API_REFERENCE.md from the OpenAPI spec and one live match.
gate.py             Password gate (pbkdf2 hashes in secrets); `python gate.py` makes a hash.
safe.py             _safe(): escape markdown in player-controlled text.
rosters.json        League teams and players (committed).
run.sh              streamlit run app.py through .venv.
tests/              test_head_to_head.py, test_team_ranks.py, test_metadata.py
.streamlit/secrets.toml.example   Optional server and password settings.
```

Gitignored and re-fetchable: `heroes.json`, `items.json`, `ranks.json`, `cache/`,
`*.csv`, `deadlock.sqlite`.

## 3. Where things live in the app

| Place | What's there |
|---|---|
| Sidebar, "Looking at" | Mode: Teams, Matches, Standings. Below it, the data source line (direct or server). |
| Teams mode, sidebar | Who: league teams by division (or a whole division), custom pasted IDs, team page import (paste, upload, bookmarklet, harvester); narrow to players; days, match modes, game mode, "played together". |
| Teams mode, main | Run button, then tabs: By hero, By player, By team, Matches, Comps, Build order, Objectives (server only), Raw data. |
| Matches mode | View: One team / Whole league. One team: team and opponent pickers, date options, Show: Games / Sets / Heroes, CSV downloads. Whole league scans every team (1–3 minutes), same division by default, with the same Show options. |
| Standings mode | Every league team by average rank, league and division places, top-6 option. |

## 4. Match finder

1. `search(team, ...)` fetches the team's custom games (`bulk_lineups`) for the window.
2. `find_matches` keeps a game when at least `min_each` (4) of the team's roster are
   on one side and at least 4 of another league roster on the other. Stand-ins are fine.
3. `dedupe` keeps one row per game whichever team found it, names A–Z, lineups flipped
   with them (`lineup_a` / `lineup_b`).
4. `group_sets`: same two teams back to back, nothing in between for either, next
   game within 5 hours; most wins takes it.
5. `hero_pool` / `player_heroes` read the heroes from the deduped rows.
6. `scan` does this for every team, splitting any batch that came back full.

## 5. Standings

`fetch_badges` gets ranks in batches (`RANKS_PER_CALL`); unranked players are left
out, not counted as the bottom. A team needs `MIN_RANKED` ranked players to be
placed. Subs count only in the top-6 option. Places are competition ranking (1, 2, 2, 4).

## 6. Testing

- `test_head_to_head.py`: opposite sides, stand-ins, too few players, mixed lobbies,
  opponent filter, result side, dedupe, scan (each game once, full-batch split,
  same division, date window), sets (gap, midnight, interruptions, draws, long
  series), hero pool, player heroes.
- `test_team_ranks.py`: every real badge round-trips, 72 rungs, averages are real
  ranks, planted team strength is recovered (Kendall's tau), unranked and subs,
  thin teams, ties, divisions, reading `badge` not `rank`, roster building
  (empty pages, disbanded teams).
- `test_metadata.py`: both match encodings read the same (sides, results, winner,
  start time, purchases, lineups, build rows), unknown values raise, the store gets
  Unix seconds, analytics responses must be lists.
- Tests use made-up rosters, lineups and matches; nothing calls the API.

## 7. Deploying

Push to `master`; Streamlit Cloud redeploys `app.py` by itself. Secrets (server,
password gate) go in the app's Secrets box on Streamlit Cloud, in the shape of
`.streamlit/secrets.toml.example`.

## 8. Common changes: where to look

| Change | Files, in order |
|---|---|
| A new option in the match finder | `head_to_head.py` (logic + test), `match_finder_view.py` (`_show` / render), `scan_league.py` flag if it should export, `README.md` |
| A new column in the games table | `head_to_head.dedupe` / `team_view`, `match_finder_view.py` table and CSV, `scan_league.py` `COLUMNS` |
| What counts as a league game | `head_to_head.find_matches` (`min_each`), its tests |
| Set rules | `head_to_head.SET_GAP_S`, `group_sets`, set tests, README Matches line |
| Standings rules | `team_ranks.py` (`MIN_RANKED`, `_counted`, `PLAYING_ROLES`), `standings_view.py`, `test_team_ranks.py` |
| New roster or team fields | `roster_import.py` parser, `build_rosters._entry`, `teams.py` (`info`, `roster`), rebuild `rosters.json` |
| A new Teams tab | `app.py` `st.tabs` list and its `with tab_...` block, a loader with `st.cache_data` |
| A new API call | `docs/API_REFERENCE.md` (fields, defaults, rate limits), `api.get_json` (+ `TTL_RULES` if it needs its own cache time), parsing in `deadlock.py`, server route in `server.py` only if it should go through deadlock-server |
| Anything showing a player name | wrap it in `safe._safe` |
