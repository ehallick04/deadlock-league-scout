"""head_to_head.py - find the custom games league teams played against each other.

A match counts when at least `min_each` of one team's roster is on one side and
at least `min_each` of the other team's roster is on the other side, so a
stand-in or a missing player doesn't hide it.
"""

import datetime
import urllib.error

from deadlock import CUSTOMS_ONLY, bulk_lineups, resolve_winner, winner_offset


def player_index(teams):
    """{account_id: (ign, team)} across every roster."""
    out = {}
    for team, info in teams.items():
        for ign, aid in info["players"].items():
            out.setdefault(int(aid), (ign, team))
    return out


def _epoch(ts):
    """start_time comes back as unix seconds or as 'YYYY-MM-DD HH:MM:SS' (UTC)."""
    if isinstance(ts, (int, float)) and not isinstance(ts, bool):
        return int(ts) if ts > 0 else None
    if isinstance(ts, str) and ts.strip():
        try:
            dt = datetime.datetime.fromisoformat(ts.strip().replace("Z", ""))
        except ValueError:
            return None
        return int(dt.replace(tzinfo=datetime.timezone.utc).timestamp())
    return None


def _date(epoch):
    if not epoch:
        return ""
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


def find_matches(lineups, team, rosters, opponents=None, min_each=4, index=None):
    """
    Matches in `lineups` where `team` faced another roster.

    rosters: {team_name: set(account_ids)}; opponents: team names to accept
    (None = any roster except `team`). Newest first.
    """
    own = rosters[team]
    pool = {t: ids for t, ids in rosters.items()
            if t != team and (opponents is None or t in opponents)}
    index = index or {}
    shift = winner_offset(lineups)
    found = [r for r in (_check(m, team, own, pool, rosters, min_each, shift, index)
                         for m in lineups) if r]
    found.sort(key=lambda r: r["start_time"] or 0, reverse=True)
    return found


def _check(m, team, own, pool, rosters, min_each, shift, index):
    sides = m["sides"]
    for side, group in sides.items():
        ours = [p for p in group if p["account_id"] in own]
        if len(ours) < min_each:
            continue
        for other, theirs in sides.items():
            if other == side or not pool:
                continue
            counts = {t: sum(p["account_id"] in ids for p in theirs) for t, ids in pool.items()}
            opp = max(counts, key=counts.get)
            if counts[opp] < min_each:
                continue
            champ = None
            if shift is not None and m.get("winner") is not None:
                champ = resolve_winner(m["winner"] + shift, sides)
            start = _epoch(m.get("start_time"))
            return {
                "match_id": m["match_id"],
                "start_time": start,
                "date": _date(start),
                "team": team,
                "opponent": opp,
                "won": None if champ is None else champ == side,
                "team_count": len(ours),
                "opponent_count": counts[opp],
                "lineup": _lineup(group, own, index),
                "opponent_lineup": _lineup(theirs, rosters[opp], index),
            }
    return None


def _lineup(group, roster, index):
    rows = []
    for p in group:
        ign, home = index.get(p["account_id"], ("", ""))
        rows.append({"account_id": p["account_id"], "player": ign or str(p["account_id"]),
                     "hero": p.get("hero", ""), "on_roster": p["account_id"] in roster,
                     "home_team": home})
    return sorted(rows, key=lambda r: (not r["on_roster"], r["player"].lower()))


def search(team, teams, opponent=None, days=30, min_each=4, match_mode=CUSTOMS_ONLY):
    """Fetch the team's custom games and keep the ones against league rosters."""
    rosters = {t: {int(a) for a in info["players"].values()} for t, info in teams.items()}
    ids = sorted(rosters[team] | (rosters[opponent] if opponent else set()))
    try:
        lineups = bulk_lineups(ids, days=days, match_mode=match_mode, limit=1000)
    except urllib.error.HTTPError as e:
        if e.code == 404:          # the API answers 404 when there are no matches
            return []
        raise
    return find_matches(lineups, team, rosters,
                        opponents=[opponent] if opponent else None,
                        min_each=min_each, index=player_index(teams))
