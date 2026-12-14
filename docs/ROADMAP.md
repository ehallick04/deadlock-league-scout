# Deadlock league scout — Roadmap

What is planned, in order. One feature at a time: finish and commit the current
one before starting the next. Start each session by reading this file, and update
it when a feature is finished or the plan changes.

## Platform: desktop browser
- Used on a desktop browser through the live Streamlit app. Phone layout is not a
  target yet.

## Now
Nothing in progress.

## Next (in this order)
None yet. The owner picks the next feature.

## Done
- **2026-11-28 Cut down from deadlock-scout:** Teams report and Standings, rosters
  from `rosters.json`.
- **2026-11-28 Match finder:** a team's custom games against other league teams,
  found from the lineups (at least 4 of each roster on opposite sides), with CSV.
  Date options: days back, since a date, or a range (UTC).
- **2026-11-28 Whole-league scan:** every league game once, same-division by
  default; also `scan_league.py` for a CSV.
- **2026-11-28 Sets:** back-to-back games between the same two teams (nothing in
  between, under 5 hours apart) grouped; most wins takes the set, equal is a draw.
- **2026-11-29 Heroes view:** which heroes a team played, its record on each, who
  played them, and a per-player table; `scan_league.py --heroes`.
  Checked with tests and on real league data locally; pushed (3a5204f).

## Housekeeping (small, fit in between features)
- `app.py` is 1,370 lines: the Teams mode is still written inline with its eight
  tabs. Splitting it into `teams_view.py` like the other modes would make it easier
  to work on.
- `deadlock.py` (about 2,060 lines, carried over from deadlock-scout) still reads
  match data by trying several key names (`_pick`, `_walk_dicts`) and works out
  the winner's numbering per batch (`winner_offset`). `docs/API_REFERENCE.md`
  now pins down the real fields and both encodings, so these can read the known
  field and fail loudly on anything else.
- The Objectives tab works only with `deadlock-server` configured.
- Rosters are refreshed by hand (harvester in the sidebar, then `build_rosters.py`).
- The branch is `master`, not `main`.
