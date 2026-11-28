# deadlock-league-scout

A cut-down copy of `deadlock-scout`: league team scouting (Teams) and league
standings by rank. Meta, Pros, Drafts, Climb, Theorycraft and the hand-pinned
pro teams were left out; every team comes from `rosters.json`.
See README.md for the file map.

## Commands

```bash
./run.sh                                # streamlit run app.py, via .venv
.venv/bin/python -m pytest -q tests
```

**Always use `run.sh`.** A bare `streamlit run` can pick up the Anaconda base
environment, whose pyarrow/numpy pairing is broken.

## Rules that are load-bearing

**`average_badge` is not a number you can do arithmetic on.** Badge =
tier × 10 + subrank and **subranks run 1–6**, so 76 is Emissary 6 and the next
rank up is 81. Badge 0 is the unranked sentinel, not Obscurus 1.
`team_ranks.py` averages on ladder rungs for this reason; keep it that way.

Tier order: Obscurus, Initiate, Seeker, Acolyte, Sentinel, Mystic, Ritualist,
**Emissary, Oracle**, Phantom, Ascendant, Eternus.

Ranks come from the bulk `/v1/players/rank`, where `rank` is the **tier** and
`badge` the badge.

**Personanames are player-controlled text.** Anything that reaches a caption,
expander label or metric help goes through `safe._safe` first.

`server.py` is opt-in: with `DEADLOCK_SERVER` unset the app calls the API
directly and behaves as it did before the server existed. Keep that property.

## Secrets

`.streamlit/secrets.toml` is gitignored. Never commit it, never `export` a
password, never paste one into chat. `rosters.json` holds ~1,290 league
players' account IDs; do not publish this repo without deciding about that.
