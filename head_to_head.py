"""head_to_head.py - find the custom games league teams played against each other.

A match counts when at least `min_each` of one team's roster is on one side and
at least `min_each` of the other team's roster is on the other side, so a
stand-in or a missing player doesn't hide it.
"""

import datetime
import time
import urllib.error
from collections import Counter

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


def search(team, teams, opponent=None, days=30, min_each=4, match_mode=CUSTOMS_ONLY,
           since=None, until=None):
    """Fetch the team's custom games and keep the ones against league rosters."""
    rosters = {t: {int(a) for a in info["players"].values()} for t, info in teams.items()}
    ids = sorted(rosters[team] | (rosters[opponent] if opponent else set()))
    lineups = _fetch(ids, days, match_mode, 1000, since, until)
    return find_matches(lineups, team, rosters,
                        opponents=[opponent] if opponent else None,
                        min_each=min_each, index=player_index(teams))


def _fetch(ids, days, match_mode, limit, since=None, until=None):
    # the API answers 404 when there are no matches
    try:
        return bulk_lineups(sorted(ids), days=days, match_mode=match_mode, limit=limit,
                            since=since, until=until)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise


def dedupe(found, teams=None):
    """One row per game, whichever team's search found it. Team names in A-Z order."""
    teams = teams or {}
    games = {}
    for r in found:
        if r["match_id"] in games:
            continue
        a, b = sorted([r["team"], r["opponent"]], key=str.lower)
        flip = a != r["team"]
        la, lb = (r["opponent_lineup"], r["lineup"]) if flip else (r["lineup"], r["opponent_lineup"])
        won = r["won"]
        winner = "" if won is None else (r["team"] if won else r["opponent"])
        games[r["match_id"]] = {
            "match_id": r["match_id"],
            "date_utc": r["date"],
            "start_time": r["start_time"],
            "team_a": a,
            "division_a": teams.get(a, {}).get("division", ""),
            "team_b": b,
            "division_b": teams.get(b, {}).get("division", ""),
            "winner": winner,
            # league games are within a division; cross-division games are scrims
            "same_division": (teams.get(a, {}).get("division", "") or None)
            == (teams.get(b, {}).get("division", "") or ""),
            "team_a_on_side": sum(p["on_roster"] for p in la),
            "team_b_on_side": sum(p["on_roster"] for p in lb),
            "stand_ins": ", ".join(p["player"] for p in la + lb if not p["on_roster"]),
            "team_a_heroes": ", ".join(f"{p['player']}: {p['hero']}" for p in la),
            "team_b_heroes": ", ".join(f"{p['player']}: {p['hero']}" for p in lb),
            "lineup_a": la,
            "lineup_b": lb,
        }
    return sorted(games.values(), key=lambda g: g["start_time"] or 0, reverse=True)


def scan(teams, days=30, min_each=4, batch=8, match_mode=CUSTOMS_ONLY, limit=1000,
         pause=2.1, progress=None, since=None, until=None):
    """
    Every league game in the window (the last `days`, or `since`..`until` as
    unix seconds), one row per game.

    Asks for several teams' custom games per request (the metadata endpoint
    allows 30 requests a minute), and splits a batch in two if it comes back
    full, since a full response may have cut older games off.
    """
    rosters = {t: {int(a) for a in info["players"].values()} for t, info in teams.items()}
    index = player_index(teams)
    names = sorted(rosters, key=str.lower)
    queue = [names[i:i + batch] for i in range(0, len(names), batch)]
    found, done, calls = [], 0, 0
    while queue:
        group = queue.pop(0)
        if calls:
            time.sleep(pause)
        lineups = _fetch(set().union(*(rosters[t] for t in group)), days, match_mode, limit,
                         since, until)
        calls += 1
        if len(lineups) >= limit and len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
            continue
        shift = winner_offset(lineups)
        for t in group:
            pool = {o: ids for o, ids in rosters.items() if o != t}
            found += [r for r in (_check(m, t, rosters[t], pool, rosters, min_each, shift, index)
                                  for m in lineups) if r]
        done += len(group)
        if progress:
            progress(done, len(names))
    return dedupe(found, teams)


# Games in a set start well under an hour apart. A gap rule rather than the
# calendar day, because a US evening set often crosses midnight UTC.
SET_GAP_S = 5 * 3600


def group_sets(games, gap_s=SET_GAP_S):
    """
    Back-to-back games between the same two teams -> one row per set.

    `games` are dedupe() rows. A set ends when either team plays someone else,
    or the next game starts more than `gap_s` after the last one. The team with
    more wins takes the set; equal wins is a draw (winner "").
    """
    ordered = sorted((g for g in games if g.get("start_time")), key=lambda g: g["start_time"])
    last_game = {}      # team -> match_id of the last game it played
    open_sets = {}      # (team_a, team_b) -> set row being built
    sets = []
    for g in ordered:
        pair = (g["team_a"], g["team_b"])
        cur = open_sets.get(pair)
        joins = (cur is not None
                 and g["start_time"] - cur["end_time"] <= gap_s
                 and last_game.get(pair[0]) == cur["match_ids"][-1]
                 and last_game.get(pair[1]) == cur["match_ids"][-1])
        if not joins:
            cur = {k: g[k] for k in ("team_a", "division_a", "team_b", "division_b",
                                     "same_division", "date_utc", "start_time")}
            cur.update(match_ids=[], a_wins=0, b_wins=0, end_time=g["start_time"])
            open_sets[pair] = cur
            sets.append(cur)
        cur["match_ids"].append(g["match_id"])
        cur["end_time"] = g["start_time"]
        cur["a_wins"] += g["winner"] == g["team_a"]
        cur["b_wins"] += g["winner"] == g["team_b"]
        last_game[pair[0]] = last_game[pair[1]] = g["match_id"]
    for s in sets:
        s["games"] = len(s["match_ids"])
        s["score"] = f"{s['a_wins']}-{s['b_wins']}"
        s["winner"] = (s["team_a"] if s["a_wins"] > s["b_wins"]
                       else s["team_b"] if s["b_wins"] > s["a_wins"] else "")
    return sorted(sets, key=lambda s: s["start_time"], reverse=True)


def team_view(sets, team):
    """Sets from one team's side: opponent, its wins first, W / L / D."""
    out = []
    for s in sets:
        if team not in (s["team_a"], s["team_b"]):
            continue
        mine = s["a_wins"] if s["team_a"] == team else s["b_wins"]
        theirs = s["b_wins"] if s["team_a"] == team else s["a_wins"]
        out.append({**s, "opponent": s["team_b"] if s["team_a"] == team else s["team_a"],
                    "team_score": f"{mine}-{theirs}",
                    "result": "W" if mine > theirs else "L" if theirs > mine else "D"})
    return out


def _sides(g, team=None):
    """(team, lineup) for each side of a dedupe() row, or just `team`'s side."""
    for t, lineup in ((g["team_a"], g.get("lineup_a")), (g["team_b"], g.get("lineup_b"))):
        if lineup and (team is None or t == team):
            yield t, lineup


def hero_pool(games, team=None):
    """
    Heroes picked in these dedupe() rows, most picked first. team=None counts
    every side. players / teams are Counters of who picked it.
    """
    pool = {}
    for g in games:
        for t, lineup in _sides(g, team):
            for p in lineup:
                h = pool.setdefault(p["hero"], {"hero": p["hero"], "games": 0, "wins": 0, "losses": 0,
                                                "players": Counter(), "teams": Counter()})
                h["games"] += 1
                h["wins"] += g["winner"] == t
                h["losses"] += bool(g["winner"]) and g["winner"] != t
                h["players"][p["player"]] += 1
                h["teams"][t] += 1
    return sorted(pool.values(), key=lambda h: (-h["games"], h["hero"].lower()))


def player_heroes(games, team):
    """One row per player and hero on `team`'s side. Roster players first."""
    rows = {}
    for g in games:
        for t, lineup in _sides(g, team):
            for p in lineup:
                r = rows.setdefault((p["player"], p["hero"]), {
                    "player": p["player"], "hero": p["hero"], "stand_in": not p["on_roster"],
                    "games": 0, "wins": 0, "losses": 0})
                r["games"] += 1
                r["wins"] += g["winner"] == t
                r["losses"] += bool(g["winner"]) and g["winner"] != t
    return sorted(rows.values(), key=lambda r: (r["stand_in"], r["player"].lower(), -r["games"]))


def who(counter, top=None):
    """Counter -> 'Ana (3), Bo (1)'."""
    return ", ".join(f"{n} ({c})" for n, c in counter.most_common(top))
