"""match_finder_view.py - the Matches mode: a league team's custom games against other league teams."""

import datetime

import pandas as pd
import streamlit as st

import head_to_head
from safe import _safe
from teams import LEAGUE, TEAMS, divisions

ANY = "Any league team"


UTC = datetime.timezone.utc


def _midnight(d):
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())


def _window(container, prefix):
    """
    Days back, since a date, or a date range. -> {days, since, until, text},
    or None while a range is half picked. Dates are UTC, like the tables.
    """
    how = container.segmented_control("Dates", ["Days back", "Since a date", "Date range"],
                                      default="Days back", key=f"{prefix}_how")
    today = datetime.datetime.now(UTC).date()
    if how == "Since a date":
        d = container.date_input("From (UTC)", today - datetime.timedelta(days=30),
                                 max_value=today, key=f"{prefix}_since")
        return {"days": None, "since": _midnight(d), "until": None, "text": f"since {d:%d %b %Y}"}
    if how == "Date range":
        picked = container.date_input("From - to (UTC)",
                                      (today - datetime.timedelta(days=14), today),
                                      max_value=today, key=f"{prefix}_range")
        if not isinstance(picked, (tuple, list)) or len(picked) < 2:
            container.caption("Pick an end date too.")
            return None
        a, b = sorted(picked[:2])
        return {"days": None, "since": _midnight(a),
                "until": _midnight(b + datetime.timedelta(days=1)) - 1,
                "text": f"from {a:%d %b} to {b:%d %b %Y}"}
    days = int(container.number_input("Days to look back", 1, 365, 30, key=f"{prefix}_days"))
    return {"days": days, "since": None, "until": None, "text": f"in the last {days} days"}


@st.cache_data(ttl=1800, show_spinner="Looking through custom games...")
def _search(team, opponent, days, since, until, min_each):
    return head_to_head.search(team, TEAMS, opponent=opponent, days=days, min_each=min_each,
                               since=since, until=until)


def _result(won):
    return "W" if won else ("L" if won is False else "?")


def _scan(window, min_each, progress=None):
    """Scan once per session per setting; the progress bar can't live in st.cache_data."""
    done = st.session_state.setdefault("ml_scans", {})
    key = (window["days"], window["since"], window["until"], min_each)
    if key not in done:
        league = {t: TEAMS[t] for t in LEAGUE}
        done[key] = head_to_head.scan(league, days=window["days"], min_each=min_each,
                                      since=window["since"], until=window["until"],
                                      progress=progress)
    return done[key]


def render():
    st.title("Match finder")
    st.caption("Finds league teams' custom games against each other by checking "
               "who was on each side, so nobody has to submit match IDs. A game "
               "counts when enough of each roster is on opposite sides.")

    names = sorted(LEAGUE, key=str.lower)
    if not names:
        st.info("No rosters.json yet - run build_rosters.py first.")
        return

    view = st.segmented_control("View", ["One team", "Whole league"], default="One team",
                                key="mf_view", label_visibility="collapsed")
    if view == "Whole league":
        render_league()
        return

    c1, c2 = st.columns(2)
    div = c1.selectbox("Division", ["Any"] + divisions(), key="mf_div")
    pool = names if div == "Any" else [n for n in names if TEAMS[n].get("division") == div]
    team = c1.selectbox("Team", pool, index=None, placeholder="Pick a team", key="mf_team")
    opponent = c2.selectbox("Against", [ANY] + [n for n in names if n != team], key="mf_opp")
    window = _window(st, "mf")
    min_each = st.slider("Players from each roster needed on their side", 3, 6, 4, key="mf_min",
                         help="4 lets one or two stand-ins through. 6 means full rosters only.")
    show = _show("mf_show")

    if not team:
        st.info("Pick a team to see its league games.")
        return
    if window is None:
        return

    against = None if opponent == ANY else opponent
    try:
        # sets need all of the team's games, to see whether it played anyone else in between
        rows = _search(team, None if show == "Sets" else against, window["days"],
                       window["since"], window["until"], min_each)
    except Exception as e:
        st.error(f"The API request failed: {e}")
        return
    if show == "Sets":
        sets = head_to_head.team_view(head_to_head.group_sets(head_to_head.dedupe(rows, TEAMS)), team)
        if against:
            sets = [x for x in sets if x["opponent"] == against]
        rows = sets

    if not rows:
        st.info(f"No custom games found between {_safe(team)} and "
                f"{_safe(opponent if opponent != ANY else 'another league team')} "
                f"{window['text']}.")
        st.caption("Players who hide their match history don't show up, and games "
                   "on accounts that aren't in rosters.json are missed.")
        return
    if show == "Sets":
        _team_sets(team, rows)
        return
    if show == "Heroes":
        _team_heroes(team, head_to_head.dedupe(rows, TEAMS))
        return

    wins = sum(r["won"] is True for r in rows)
    losses = sum(r["won"] is False for r in rows)
    m1, m2, m3 = st.columns(3)
    m1.metric("Games found", len(rows))
    m2.metric("Record", f"{wins}-{losses}")
    m3.metric("Opponents", len({r["opponent"] for r in rows}))

    table = pd.DataFrame([{
        "Date (UTC)": r["date"],
        "Against": r["opponent"],
        "Result": _result(r["won"]),
        "Heroes": _heroes(r["lineup"]),
        "Their heroes": _heroes(r["opponent_lineup"]),
        "Roster on side": f"{r['team_count']} / {r['opponent_count']}",
        "Match ID": str(r["match_id"]),
    } for r in rows])
    st.dataframe(table, hide_index=True)
    st.download_button("Download (CSV)", table.to_csv(index=False).encode(),
                       file_name=f"{team.replace(' ', '_').lower()}_league_games.csv",
                       mime="text/csv")

    st.caption("Scrims between the same two teams look the same as league games; "
               "use the date to tell them apart.")

    st.subheader("Lineups")
    for r in rows:
        label = f"{r['date']} - vs {r['opponent']} - {_result(r['won'])} - {r['match_id']}"
        with st.expander(_safe(label)):
            a, b = st.columns(2)
            for col, name, lineup in ((a, team, r["lineup"]), (b, r["opponent"], r["opponent_lineup"])):
                col.markdown(f"**{_safe(name)}**")
                col.dataframe(pd.DataFrame([{
                    "Player": p["player"],
                    "Hero": p["hero"],
                    "Stand-in": "" if p["on_roster"] else (p["home_team"] or "yes"),
                } for p in lineup]), hide_index=True)


def _show(key):
    return st.segmented_control(
        "Show", ["Games", "Sets", "Heroes"], default="Games", key=key,
        help="A set is back-to-back games between the same two teams with no other game "
             "in between (next game within 5 hours of the last). Whoever wins more games takes the set; "
             "equal wins is a draw. Heroes sums up who played what.") or "Games"


def _heroes(lineup):
    return ", ".join(p["hero"] for p in lineup or [])


def _record(r):
    return f"{r['wins']}-{r['losses']}"


def _team_heroes(team, games):
    pool = head_to_head.hero_pool(games, team)
    m1, m2, m3 = st.columns(3)
    m1.metric("Games", len(games))
    m2.metric("Heroes played", len(pool))
    m3.metric("Most played", pool[0]["hero"] if pool else "-")
    heroes = pd.DataFrame([{
        "Hero": h["hero"],
        "Games": h["games"],
        "Record": _record(h),
        "Played by": head_to_head.who(h["players"]),
    } for h in pool])
    st.dataframe(heroes, hide_index=True)
    st.download_button("Download heroes (CSV)", heroes.to_csv(index=False).encode(),
                       file_name=f"{team.replace(' ', '_').lower()}_heroes.csv", mime="text/csv")

    st.subheader("By player")
    players = pd.DataFrame([{
        "Player": r["player"],
        "Hero": r["hero"],
        "Games": r["games"],
        "Record": _record(r),
        "Stand-in": "yes" if r["stand_in"] else "",
    } for r in head_to_head.player_heroes(games, team)])
    st.dataframe(players, hide_index=True)
    st.download_button("Download by player (CSV)", players.to_csv(index=False).encode(),
                       file_name=f"{team.replace(' ', '_').lower()}_player_heroes.csv",
                       mime="text/csv")
    st.caption("Records are small samples; a 2-0 hero is two games, not a pocket pick.")


def _league_heroes(games):
    teams = sorted({g["team_a"] for g in games} | {g["team_b"] for g in games}, key=str.lower)
    pick = st.selectbox("Team", ["All teams"] + teams, key="ml_hero_team")
    if pick != "All teams":
        _team_heroes(pick, [g for g in games if pick in (g["team_a"], g["team_b"])])
        return
    pool = head_to_head.hero_pool(games)
    m1, m2 = st.columns(2)
    m1.metric("Games", len(games))
    m2.metric("Heroes picked", len(pool))
    table = pd.DataFrame([{
        "Hero": h["hero"],
        "Picks": h["games"],
        "Record": _record(h),
        "Teams": len(h["teams"]),
        "Most by": head_to_head.who(h["teams"], 4),
    } for h in pool])
    st.dataframe(table, hide_index=True)
    st.download_button("Download heroes (CSV)", table.to_csv(index=False).encode(),
                       file_name="league_heroes.csv", mime="text/csv")


def _ids(match_ids):
    return ", ".join(str(m) for m in match_ids)


def _team_sets(team, sets):
    w = sum(x["result"] == "W" for x in sets)
    lost = sum(x["result"] == "L" for x in sets)
    d = sum(x["result"] == "D" for x in sets)
    m1, m2, m3 = st.columns(3)
    m1.metric("Sets found", len(sets))
    m2.metric("Set record", f"{w}-{lost}" + (f"-{d}" if d else ""),
              help="Wins-losses, then draws if any.")
    m3.metric("Games in these sets", sum(x["games"] for x in sets))
    table = pd.DataFrame([{
        "Date (UTC)": x["date_utc"],
        "Against": x["opponent"],
        "Score": x["team_score"],
        "Result": x["result"],
        "Games": x["games"],
        "Match IDs": _ids(x["match_ids"]),
    } for x in sets])
    st.dataframe(table, hide_index=True)
    st.download_button("Download (CSV)", table.to_csv(index=False).encode(),
                       file_name=f"{team.replace(' ', '_').lower()}_league_sets.csv",
                       mime="text/csv")
    st.caption("Only this team's games are checked for something in between; the "
               "Whole league view also checks the opponent's.")


def _league_sets(games, same, div):
    # group over every game found, so a scrim in between still splits a set
    sets = [x for x in head_to_head.group_sets(games)
            if (not same or x["same_division"])
            and (div == "Any" or div in (x["division_a"], x["division_b"]))]
    m1, m2, m3 = st.columns(3)
    m1.metric("Sets", len(sets))
    m2.metric("Draws", sum(not x["winner"] for x in sets), help="Sets with equal wins, e.g. 1-1.")
    m3.metric("Games in these sets", sum(x["games"] for x in sets))
    if not sets:
        st.info("No sets match these filters.")
        return
    table = pd.DataFrame([{
        "Date (UTC)": x["date_utc"],
        "Team A": x["team_a"],
        "Team B": x["team_b"],
        "Score": x["score"],
        "Winner": x["winner"] or "Draw",
        "Division": x["division_a"] if x["same_division"] else f"{x['division_a']} / {x['division_b']}",
        "Games": x["games"],
        "Match IDs": _ids(x["match_ids"]),
    } for x in sets])
    st.dataframe(table, hide_index=True)
    st.download_button("Download sets (CSV)", table.to_csv(index=False).encode(),
                       file_name="league_sets.csv", mime="text/csv")


def render_league():
    window = _window(st, "ml")
    min_each = st.slider("Players from each roster needed on their side", 3, 6, 4, key="ml_min")
    if window is None:
        return
    clicked = st.button("Scan the whole league", type="primary",
                        help="About 20 API requests; takes 1-3 minutes.")
    key = (window["days"], window["since"], window["until"], min_each)
    if not clicked and key not in st.session_state.get("ml_scans", {}):
        # a new date window waits for the button rather than starting a 3-minute scan
        st.info(f"Checks every team's custom games {window['text']} against all "
                f"{len(LEAGUE)} league rosters and lists each game once.")
        return

    bar = st.progress(0.0, text="Scanning...")
    try:
        games = _scan(window, min_each,
                      progress=lambda d, t: bar.progress(d / t, text=f"{d}/{t} teams"))
    except Exception as e:
        bar.empty()
        st.error(f"The API request failed: {e}")
        return
    bar.empty()

    f1, f2 = st.columns(2)
    same = f1.toggle("Same division only", value=True, key="ml_same",
                     help="League games are played within a division, so this drops most scrims.")
    div = f2.selectbox("Division", ["Any"] + divisions(), key="ml_div")
    show = _show("ml_show")
    if show == "Sets":
        _league_sets(games, same, div)
        return
    shown = [g for g in games
             if (not same or g["same_division"])
             and (div == "Any" or div in (g["division_a"], g["division_b"]))]
    if show == "Heroes":
        _league_heroes(shown)
        return

    m1, m2, m3 = st.columns(3)
    m1.metric("Games", len(shown))
    m2.metric("Teams with a game", len({g["team_a"] for g in shown} | {g["team_b"] for g in shown}))
    m3.metric("All games found", len(games), help="Before the filters above.")

    table = pd.DataFrame([{
        "Date (UTC)": g["date_utc"],
        "Team A": g["team_a"],
        "Team B": g["team_b"],
        "Winner": g["winner"],
        "Division": g["division_a"] if g["same_division"] else f"{g['division_a']} / {g['division_b']}",
        "Team A heroes": _heroes(g.get("lineup_a")),
        "Team B heroes": _heroes(g.get("lineup_b")),
        "Roster on side": f"{g['team_a_on_side']} / {g['team_b_on_side']}",
        "Stand-ins": g["stand_ins"],
        "Match ID": str(g["match_id"]),
    } for g in shown])
    if table.empty:
        st.info("No games match these filters.")
        return
    st.dataframe(table, hide_index=True)
    full = pd.DataFrame(shown).drop(columns=["start_time", "lineup_a", "lineup_b"], errors="ignore")
    st.download_button("Download all columns (CSV)", full.to_csv(index=False).encode(),
                       file_name="league_games.csv", mime="text/csv")
