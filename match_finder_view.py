"""match_finder_view.py - the Matches mode: a league team's custom games against other league teams."""

import pandas as pd
import streamlit as st

import head_to_head
from safe import _safe
from teams import LEAGUE, TEAMS, divisions

ANY = "Any league team"


@st.cache_data(ttl=1800, show_spinner="Looking through custom games...")
def _search(team, opponent, days, min_each):
    return head_to_head.search(team, TEAMS, opponent=opponent, days=days, min_each=min_each)


def _result(won):
    return "W" if won else ("L" if won is False else "?")


def render():
    st.title("Match finder")
    st.caption("Finds a league team's custom games against other league teams by "
               "checking who was on each side, so nobody has to submit match IDs. "
               "A game counts when enough of each roster is on opposite sides.")

    names = sorted(LEAGUE, key=str.lower)
    if not names:
        st.info("No rosters.json yet - run build_rosters.py first.")
        return

    c1, c2 = st.columns(2)
    div = c1.selectbox("Division", ["Any"] + divisions(), key="mf_div")
    pool = names if div == "Any" else [n for n in names if TEAMS[n].get("division") == div]
    team = c1.selectbox("Team", pool, index=None, placeholder="Pick a team", key="mf_team")
    opponent = c2.selectbox("Against", [ANY] + [n for n in names if n != team], key="mf_opp")
    days = c2.number_input("Days to look back", 1, 90, 30, key="mf_days")
    min_each = st.slider("Players from each roster needed on their side", 3, 6, 4, key="mf_min",
                         help="4 lets one or two stand-ins through. 6 means full rosters only.")

    if not team:
        st.info("Pick a team to see its league games.")
        return

    try:
        rows = _search(team, None if opponent == ANY else opponent, int(days), min_each)
    except Exception as e:
        st.error(f"The API request failed: {e}")
        return

    if not rows:
        st.info(f"No custom games found between {_safe(team)} and "
                f"{_safe(opponent if opponent != ANY else 'another league team')} "
                f"in the last {days} days.")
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
