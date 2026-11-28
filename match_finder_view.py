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
    window = _window(c2, "mf")
    min_each = st.slider("Players from each roster needed on their side", 3, 6, 4, key="mf_min",
                         help="4 lets one or two stand-ins through. 6 means full rosters only.")

    if not team:
        st.info("Pick a team to see its league games.")
        return
    if window is None:
        return

    try:
        rows = _search(team, None if opponent == ANY else opponent, window["days"],
                       window["since"], window["until"], min_each)
    except Exception as e:
        st.error(f"The API request failed: {e}")
        return

    if not rows:
        st.info(f"No custom games found between {_safe(team)} and "
                f"{_safe(opponent if opponent != ANY else 'another league team')} "
                f"{window['text']}.")
        st.caption("Players who hide their match history don't show up, and games "
                   "on accounts that aren't in rosters.json are missed.")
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


def render_league():
    c1, c2 = st.columns(2)
    window = _window(c1, "ml")
    min_each = c2.slider("Players from each roster needed on their side", 3, 6, 4, key="ml_min")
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
    shown = [g for g in games
             if (not same or g["same_division"])
             and (div == "Any" or div in (g["division_a"], g["division_b"]))]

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
        "Roster on side": f"{g['team_a_on_side']} / {g['team_b_on_side']}",
        "Stand-ins": g["stand_ins"],
        "Match ID": str(g["match_id"]),
    } for g in shown])
    if table.empty:
        st.info("No games match these filters.")
        return
    st.dataframe(table, hide_index=True)
    full = pd.DataFrame(shown).drop(columns=["start_time"], errors="ignore")
    st.download_button("Download all columns (CSV)", full.to_csv(index=False).encode(),
                       file_name="league_games.csv", mime="text/csv")
