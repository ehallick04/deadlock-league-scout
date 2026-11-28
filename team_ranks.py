"""team_ranks.py -- every league team's average rank, and standings from it."""

from __future__ import annotations

from statistics import median

SUBRANKS = 6
TOP_RUNG = 12 * SUBRANKS - 1          # Eternus 6
RANKS_PER_CALL = 1000                 # /v1/players/rank maxItems
MIN_RANKED = 4
PLAYING_ROLES = {"Core", "POC"}       # POC is a rostered player, not a manager


def position(badge):
    """Badge -> ladder rung, 0 (Obscurus 1) to 71 (Eternus 6)."""
    tier, sub = divmod(int(badge), 10)
    tier = min(max(tier, 0), 11)
    sub = min(max(sub or 1, 1), SUBRANKS)
    return tier * SUBRANKS + sub - 1


def badge_at(rung):
    """Ladder rung -> badge. Fractional rungs round to the nearest real rank."""
    rung = min(max(int(round(rung)), 0), TOP_RUNG)
    tier, index = divmod(rung, SUBRANKS)
    return tier * 10 + index + 1


def fetch_badges(account_ids, refresh=False):
    """
    {account_id: badge} for every ranked account among these. Unranked (badge
    0) and protected (absent) accounts are simply not in the result.
    """
    from api import get_json

    ids = sorted({int(a) for a in account_ids})
    out = {}
    for start in range(0, len(ids), RANKS_PER_CALL):
        batch = ids[start:start + RANKS_PER_CALL]
        rows = get_json("/v1/players/rank", refresh=refresh,
                        account_ids=",".join(map(str, batch)))
        for row in rows or []:
            # `badge`, never `rank`: in this response rank is the tier
            account, badge = row.get("account_id"), row.get("badge")
            if account is not None and badge:
                out[int(account)] = int(badge)
    return out


def _counted(team, include_subs):
    """The account ids whose rank counts toward the team's average."""
    roles = team.get("roles") or {}
    return [account for label, account in team["players"].items()
            if include_subs or roles.get(label, "Core") in PLAYING_ROLES]


def team_strength(name, badges, include_subs=False, teams=None, top_n=None):
    """
    One team's rank, averaged on the ladder. ->
    {'team','division','players','ranked','unranked','mean_rung',
    'mean_badge','median_badge','top_badge','low_badge','stale_since'}
    `mean_badge` is the nearest real rank to the mean; `mean_rung` is the
    unrounded mean, for sorting and for seeing how close two teams are.
    """
    if teams is None:
        from teams import TEAMS as teams
    team = teams[name]
    counted = _counted(team, include_subs or top_n is not None)
    have = [badges[a] for a in counted if badges.get(a)]
    if top_n is not None:
        have = sorted(have, key=position, reverse=True)[:top_n]
        counted = counted[:top_n]
    rungs = [position(b) for b in have]
    mean_rung = sum(rungs) / len(rungs) if rungs else None
    return {
        "team": name,
        "division": team.get("division") or "",
        "players": len(counted),
        "ranked": len(have),
        "unranked": len(counted) - len(have),
        "mean_rung": mean_rung,
        "mean_badge": badge_at(mean_rung) if rungs else None,
        "median_badge": badge_at(median(rungs)) if rungs else None,
        "top_badge": max(have) if have else None,
        "low_badge": min(have) if have else None,
        "stale_since": team.get("stale_since"),
    }


def _place(rows, key):
    """Competition ranking on mean rung, two decimals: 1, 2, 2, 4."""
    placed, last, place = 0, None, None
    for row in rows:
        placed += 1
        value = round(row["mean_rung"], 2)
        if value != last:
            place, last = placed, value
        row[key] = place


def standings(division=None, include_subs=False, min_ranked=MIN_RANKED,
              badges=None, teams=None, refresh=False, top_n=None):
    """
    Every team's average rank, placed across the league and within its
    division. Teams with fewer than `min_ranked` ranked players are returned
    after the placed ones with no place, rather than ranked on a thin average.
    """
    if teams is None:
        from teams import LEAGUE
        teams = LEAGUE
    if badges is None:
        everyone = [a for t in teams.values() for a in t["players"].values()]
        badges = fetch_badges(everyone, refresh=refresh)

    rows = [team_strength(name, badges, include_subs, teams, top_n)
            for name in teams]
    placed = sorted((r for r in rows if r["ranked"] >= min_ranked),
                    key=lambda r: (-r["mean_rung"], r["team"].lower()))
    thin = sorted((r for r in rows if r["ranked"] < min_ranked),
                  key=lambda r: r["team"].lower())
    for row in thin:
        row["league_place"] = row["division_place"] = None

    _place(placed, "league_place")
    for div in {r["division"] for r in placed}:
        _place([r for r in placed if r["division"] == div], "division_place")

    out = placed + thin
    if division is not None:
        out = [r for r in out if r["division"] == division]
    return out
