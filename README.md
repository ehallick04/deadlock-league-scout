# deadlock-league-scout

A cut-down copy of `deadlock-scout` with only two jobs:

1. **Scout league teams.** In **Teams**, pick league teams (or paste account
   IDs, or import a team page) and get the report: heroes, players, team
   lineups, matches, comps, build orders and objectives.
2. **Rank league teams by rank.** **Standings** orders every league team by its
   players' average rank, averaged on ladder rungs (never raw badges), with
   unranked players excluded and thin teams left unplaced. An option averages
   only each team's top 6.

Dropped from the full app: Meta, Pros, Drafts, Climb and Theorycraft, and the
hand-pinned pro teams. Every team here comes from `rosters.json`.

## Run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```

Never run it from the Anaconda base environment: its pyarrow/numpy pairing
is broken and the first table crashes. `run.sh` uses `.venv`.

Optional: copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
to read matches through `deadlock-server` and to set a password gate. With no
secrets the app calls `api.deadlock-api.com` directly.

## Tests

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest -q tests
```

## Refresh the league rosters

```bash
.venv/bin/python build_rosters.py ~/Downloads/dse_rosters.html --directory ~/Downloads/teams.html
```

## Files

| File | What it does |
|---|---|
| `app.py` | the UI: Teams, Standings |
| `team_ranks.py`, `standings_view.py` | the team ranking and its page |
| `teams.py`, `rosters.json` | the league teams and their players |
| `roster_import.py`, `build_rosters.py` | reading team pages into rosters |
| `deadlock.py` | domain layer and API parsing |
| `api.py`, `server.py` | HTTP, disk cache, and the optional server route |
| `store.py` | optional local SQLite store (`python store.py sync`) |
| `objectives_view.py` | the Objectives tab |
| `gate.py` | password gate for a deployed copy |
| `safe.py` | escapes player-chosen names before markdown renders them |
