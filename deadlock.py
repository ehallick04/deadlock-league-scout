"""deadlock.py - what the data MEANS. Ranks, heroes, players, win rates."""

import datetime
import os
import re
import time
import urllib.error
from collections import Counter

from api import get_json, get_cached

# Asset files sit next to this module, wherever it is run from.
HERE = os.path.dirname(os.path.abspath(__file__))
HEROES_FILE = os.path.join(HERE, "heroes.json")

# Rank tiers in ascending order: rank 1 = Initiate ... rank 11 = Eternus.
# Valve's own names are at /v1/assets/ranks if a patch ever renames these.
RANKS = [
    "Initiate", "Seeker", "Acolyte", "Sentinel", "Mystic", "Ritualist",
    "Emissary", "Oracle", "Phantom", "Ascendant", "Eternus",
]

# Steam has two id formats. The API speaks SteamID3 (the short one in a
# statlocker URL); SteamID64 is the 17-digit one you see on Steam itself.
STEAMID64_BASE = 76561197960265728

# player_match_outcome values, per the API docs
WIN, LOSS = 1, 2

DEFAULT_GAME_MODE = "normal"
DEFAULT_MATCH_MODE = "ranked,unranked"

# Same, plus custom games. Make this the DEFAULT_MATCH_MODE value above if
# you want customs counted everywhere without passing a flag.
WITH_CUSTOMS = "ranked,unranked,private_lobby"
CUSTOMS_ONLY = "private_lobby"

# Pro scrims happen in custom lobbies and turn over fast, so two weeks is
# the useful default rather than a month.
DEFAULT_DAYS = 14


# --------------------------------------------------------------- inputs

def parse_ids(items):
    """
    Pull account ids out of whatever you throw at this: bare numbers,
    statlocker profile URLs, comma- or space-separated lists.
    """
    ids = []
    for item in items:
        text = str(item)
        m = re.search(r"/profile/(\d+)", text)      # a profile URL
        if m:
            ids.append(int(m.group(1)))
            continue
        for n in re.findall(r"\d{5,}", text):       # any account-id-looking number
            ids.append(int(n))
    return list(dict.fromkeys(ids))                 # de-duplicate, keep order


# --------------------------------------------------------------- ranks

def rank_name(rank, subrank=None):
    """9, 5 -> 'Phantom 5'. The subrank stays a number."""
    if rank is None:
        return "Unknown"
    if rank <= 0:
        return "Unranked"
    tier = RANKS[rank - 1] if rank <= len(RANKS) else f"Rank {rank}"
    return f"{tier} {subrank}" if subrank else tier


def to_steamid64(account_id):
    """SteamID3 -> SteamID64.  880934744 -> 76562078841200472"""
    return int(account_id) + STEAMID64_BASE


def steam_profiles(account_ids):
    """
    Display names for a batch of players. -> {account_id: SteamProfile dict}
    One call for the whole list; 100 req/s, so this is cheap.
    """
    try:
        profiles = get_json(
            "/v1/players/steam",
            account_ids=",".join(str(i) for i in account_ids),
        )
    except urllib.error.HTTPError as e:
        print(f"steam profiles unavailable (HTTP {e.code}); names will be blank")
        return {}
    return {p["account_id"]: p for p in profiles}


def get_rank(account_id):
    """-> {'account_id', 'rank_label', 'rank', 'subrank', 'badge'}"""
    try:
        r = get_json(f"/v1/players/{account_id}/rank")
    except urllib.error.HTTPError as e:
        return {"account_id": account_id, "rank_label": f"none (HTTP {e.code})",
                "rank": None, "subrank": None, "badge": None}
    return {
        "account_id": account_id,
        "rank_label": rank_name(r.get("rank"), r.get("subrank")),
        "rank": r.get("rank"),
        "subrank": r.get("subrank"),
        "badge": r.get("badge"),
    }


# --------------------------------------------------------------- heroes

def heroes(refresh=False):
    """The full hero asset list, cached to heroes.json."""
    return get_cached("/v1/assets/heroes", HEROES_FILE, refresh=refresh)


def hero_names(refresh=False):
    """{hero_id: name} for EVERY hero in the assets, playable or not."""
    return {h["id"]: h.get("name") or h.get("class_name") for h in heroes(refresh)}


# Assets carry heroes that are not in the game: in development, disabled,
# testing-only. They have little or no match data, so they clutter pickers
# and - worse - give an analysis a baseline built on a handful of games.
UNPLAYABLE_FLAGS = ("disabled", "in_development", "needs_testing",
                    "limited_testing", "prerelease_only",
                    "assigned_players_only")


def playable_heroes(refresh=False):
    """Only the heroes actually in the game. -> [hero asset dicts]"""
    out = []
    for h in heroes(refresh):
        if not isinstance(h, dict) or h.get("id") is None:
            continue
        if any(h.get(flag) for flag in UNPLAYABLE_FLAGS):
            continue
        # explicit False means "not selectable"; a missing key is not a veto,
        # since the asset shape has changed before
        if h.get("player_selectable") is False:
            continue
        out.append(h)
    return out


def playable_hero_names(refresh=False):
    """{hero_id: name}, playable only -- what a picker should offer."""
    return {h["id"]: h.get("name") or h.get("class_name")
            for h in playable_heroes(refresh)}


# --------------------------------------------------------------- hero stats

def hero_stats(account_ids, days=30,
               match_mode=DEFAULT_MATCH_MODE, game_mode=DEFAULT_GAME_MODE):
    """
    Per-hero matches_played / wins for these players over the last `days`. ONE
    batched call - /v1/players/hero-stats accepts multiple account_ids.
    """
    since = int(time.time()) - days * 86400
    return get_json(
        "/v1/players/hero-stats",
        account_ids=",".join(str(i) for i in account_ids),
        min_unix_timestamp=since,
        match_mode=match_mode,
        game_mode=game_mode,
    )


def hero_stats_from_history(account_id, days=30, match_mode_ids=None,
                            report_modes=True):
    """
    Fallback: aggregate the player's own match history locally. Uses
    player_match_outcome (1 = win, 2 = loss), which correctly excludes
    abandoned and unscored games.
    """
    since = int(time.time()) - days * 86400
    history = get_json(f"/v1/players/{account_id}/match-history")

    seen_modes = {}
    tally = {}
    for m in history:
        if m.get("start_time", 0) < since:
            continue

        mode = m.get("match_mode")
        seen_modes[mode] = seen_modes.get(mode, 0) + 1
        if match_mode_ids is not None and mode not in match_mode_ids:
            continue

        outcome = m.get("player_match_outcome")
        if outcome not in (WIN, LOSS):
            continue
        row = tally.setdefault(m["hero_id"], {"account_id": account_id,
                                              "hero_id": m["hero_id"],
                                              "matches_played": 0, "wins": 0})
        row["matches_played"] += 1
        row["wins"] += 1 if outcome == WIN else 0

    if report_modes and seen_modes:
        breakdown = ", ".join(f"match_mode={k}: {v}" for k, v in sorted(
            seen_modes.items(), key=lambda kv: -kv[1]))
        print(f"  [{account_id}] modes in window -> {breakdown}")

    return list(tally.values())


# --------------------------------------------------------------- report

def build_report(account_ids, days=DEFAULT_DAYS, top=5, use_history=False,
                 match_mode=DEFAULT_MATCH_MODE, game_mode=DEFAULT_GAME_MODE,
                 labels=None):
    """The whole thing, as DATA:"""
    labels = labels or {}
    names = hero_names()
    profiles = steam_profiles(account_ids)

    if use_history:
        stats = [s for i in account_ids for s in hero_stats_from_history(i, days)]
    else:
        try:
            stats = hero_stats(account_ids, days, match_mode, game_mode)
        except urllib.error.HTTPError as e:
            print(f"hero-stats returned HTTP {e.code}; falling back to match history")
            stats = [s for i in account_ids for s in hero_stats_from_history(i, days)]

    by_player = {}
    for s in stats:
        by_player.setdefault(s["account_id"], []).append(s)

    players = []
    for account_id in account_ids:
        info = get_rank(account_id)
        played = sorted(by_player.get(account_id, []),
                        key=lambda s: -s.get("matches_played", 0))

        def _r(s):
            n, w = s.get("matches_played", 0), s.get("wins", 0)
            return {
                "hero": names.get(s["hero_id"], f"hero {s['hero_id']}"),
                "hero_id": s["hero_id"],
                "matches": n,
                "wins": w,
                "win_rate": round(w / n * 100, 1) if n else 0.0,
            }

        all_rows = [_r(s) for s in played]
        hero_rows = all_rows[:top]

        profile = profiles.get(account_id, {})
        label = labels.get(account_id, {})
        players.append({
            "account_id": account_id,
            "ign": label.get("ign", ""),
            "team": label.get("team", ""),
            "region": label.get("region", ""),
            "persona_name": profile.get("personaname", ""),
            "steam_id64": to_steamid64(account_id),
            "profile_url": profile.get("profileurl", ""),
            "rank_label": info["rank_label"],
            "rank": info["rank"],
            "subrank": info["subrank"],
            "badge": info["badge"],
            "total_matches": sum(s.get("matches_played", 0) for s in played),
            "heroes": hero_rows,
            "all_heroes": all_rows,
        })

    return players


def flatten(players):
    """Nested report -> flat rows, one per player+hero. For CSV or pandas."""
    return [
        {"account_id": p["account_id"],
         "row_key": p.get("row_key", str(p["account_id"])),
         "ign": p.get("ign", ""),
         "team": p.get("team", ""),
         "sub_for": p.get("sub_for", ""),
         "home_team": p.get("home_team", ""),
         "region": p.get("region", ""),
         "is_sub": p.get("is_sub", False),
         "persona_name": p.get("persona_name", ""),
         "rank": p["rank_label"],
         "rank_num": p["rank"], "subrank": p["subrank"], **h}
        for p in players for h in p["heroes"]
    ]


def hero_totals(players, normalize=True, min_games=1):
    """Hero usage pooled across everyone in the report."""
    pool, shares, rates = {}, {}, {}
    contributing = 0

    for p in players:
        rows = p.get("all_heroes") or p.get("heroes") or []
        total = sum(r["matches"] for r in rows)
        if not total:
            continue
        contributing += 1

        for r in rows:
            row = pool.setdefault(r["hero"], {"hero": r["hero"],
                                              "players": set(),
                                              "matches": 0, "wins": 0})
            row["players"].add(p.get("row_key", p["account_id"]))
            row["matches"] += r["matches"]
            row["wins"] += r["wins"]

            shares.setdefault(r["hero"], []).append(r["matches"] / total)
            if r["matches"] >= min_games:
                rates.setdefault(r["hero"], []).append(r["win_rate"])

    out = []
    for hero, row in pool.items():
        picks = shares.get(hero, [])
        wr = rates.get(hero, [])
        out.append({
            "hero": hero,
            "players": len(row["players"]),
            "matches": row["matches"],
            "wins": row["wins"],
            "win_rate": round(row["wins"] / row["matches"] * 100, 1)
            if row["matches"] else 0.0,
            # divide by EVERY contributing player, not just those who
            # picked the hero, so shares across all heroes sum to 100%
            "pick_share": round(sum(picks) / contributing * 100, 1)
            if contributing else 0.0,
            "avg_win_rate": round(sum(wr) / len(wr), 1) if wr else None,
        })

    key = "pick_share" if normalize else "matches"
    return sorted(out, key=lambda r: -r[key])


def custom_match_ids(account_ids, days=DEFAULT_DAYS, match_mode=CUSTOMS_ONLY):
    """-> {account_id: set(match_id)} for the window."""
    stats = hero_stats(account_ids, days, match_mode=match_mode)
    out = {}
    for s in stats:
        out.setdefault(s["account_id"], set()).update(s.get("matches") or [])
    return out


def shared_match_ids(by_player, min_players=4):
    """
    -> (set of match ids with at least min_players roster members, Counter of
    match_id -> how many roster members were in it)
    """
    counts = Counter()
    for ids in by_player.values():
        counts.update(ids)
    return {mid for mid, n in counts.items() if n >= min_players}, counts


def _team_block(members, team_label, region, days, top, min_players,
                match_mode, include_subs, min_sub_games, by_player, names,
                labels=None, participants=None):
    """
    One team's report. `members` are that team's roster ids ONLY, so a pro from
    another team who stands in here is correctly seen as an outsider.
    """
    from teams import find_player

    labels = labels or {}
    own = {aid: by_player.get(aid, set()) for aid in members}
    if participants:
        # side-aware: `min_players` of THIS team on ONE side, not merely
        # present in the lobby on opposite sides
        candidates = {m for ms in own.values() for m in ms}
        subset = {m: p for m, p in participants.items() if m in candidates}
        shared, counts, _ = same_side_match_ids(subset, members, min_players,
                                                labels)
    else:
        shared, counts = shared_match_ids(own, min_players)

    subs, participants = {}, {}
    rows = list(members)
    sub_meta = {}

    if include_subs and shared:
        participants = match_participants(shared)
        subs = find_subs(participants, members, min_sub_games)
        for aid, row in sorted(subs.items(), key=lambda kv: -kv[1]["games"]):
            rows.append(aid)
            by_player[aid] = by_player.get(aid, set()) | row["with"]
            home = find_player(aid)
            sub_meta[aid] = {
                "ign": home["ign"] if home else "",
                "home_team": home["team"] if home else "",
            }

    since = int(time.time()) - days * 86400
    players = []

    for account_id in rows:
        is_sub = account_id in subs
        own_customs = by_player.get(account_id, set())
        own_shared = (subs[account_id]["with"] if is_sub
                      else own_customs & shared)

        tally = {}
        if own_shared:
            try:
                history = get_json(f"/v1/players/{account_id}/match-history")
            except urllib.error.HTTPError:
                history = []
            for m in history:
                if m.get("match_id") not in own_shared:
                    continue
                if m.get("start_time", 0) < since:
                    continue
                outcome = m.get("player_match_outcome")
                if outcome not in (WIN, LOSS):
                    continue
                row = tally.setdefault(m["hero_id"], {"hero_id": m["hero_id"],
                                                      "matches_played": 0,
                                                      "wins": 0})
                row["matches_played"] += 1
                row["wins"] += 1 if outcome == WIN else 0

        played = sorted(tally.values(), key=lambda r: -r["matches_played"])

        def _row(r):
            n, w = r["matches_played"], r["wins"]
            return {
                "hero": names.get(r["hero_id"], f"hero {r['hero_id']}"),
                "hero_id": r["hero_id"],
                "matches": n,
                "wins": w,
                "win_rate": round(w / n * 100, 1) if n else 0.0,
            }

        all_rows = [_row(r) for r in played]     # every hero, for aggregates
        hero_rows = all_rows[:top]               # trimmed, for display

        info = get_rank(account_id)
        meta = sub_meta.get(account_id, {})

        # Roster name first (teams.py), then anything passed in labels,
        # and only fall back to the Steam persona if we know neither.
        home = find_player(account_id)
        ign = (labels.get(account_id, {}).get("ign")
               or meta.get("ign")
               or (home["ign"] if home else ""))

        players.append({
            "account_id": account_id,
            # a player can appear once per team context, so identity is the
            # PAIR of account and team - not the account alone
            "row_key": f"{account_id}@{team_label}" + ("+sub" if is_sub else ""),
            "ign": ign,
            "team": f"{team_label} (sub)" if is_sub else team_label,
            "sub_for": team_label if is_sub else "",
            "home_team": meta.get("home_team", "") if is_sub else team_label,
            "region": region,
            "is_sub": is_sub,
            "rank_label": info["rank_label"],
            "rank": info["rank"],
            "subrank": info["subrank"],
            "badge": info["badge"],
            "total_matches": sum(r["matches_played"] for r in played),
            "custom_matches": len(own_customs),
            "team_matches": len(own_shared),
            "heroes": hero_rows,
            "all_heroes": all_rows,
        })

    return players, shared, counts, subs, len(participants)


def build_team_report(account_ids, days=DEFAULT_DAYS, top=5, min_players=4,
                      labels=None, match_mode=CUSTOMS_ONLY, include_subs=False,
                      min_sub_games=1, strict_sides=True):
    """Matches where a roster played together, computed PER TEAM."""
    labels = labels or {}
    names = hero_names()

    # group the selection by team
    groups = {}
    for aid in account_ids:
        groups.setdefault(labels.get(aid, {}).get("team", ""), []).append(aid)

    by_player = custom_match_ids(account_ids, days, match_mode)

    # One bulk request buys side information for every candidate match, which
    # is what separates "six of them played together" from "three of them
    # played against the other three".
    participants = {}
    if strict_sides:
        candidates = sorted({m for ms in by_player.values() for m in ms})
        if candidates:
            participants = bulk_participants(candidates, account_ids,
                                             match_mode=match_mode)

    all_players, all_shared, all_subs = [], set(), {}
    # counts stay keyed by (team, match). Merging them into one per-match
    # tally adds a scrim's two rosters together and reports "12 players in a
    # match", which cannot happen in a 6v6 game -- it is two teams of six.
    team_counts = {}
    inspected = 0

    for team_label, members in groups.items():
        region = next((labels[a].get("region", "") for a in members
                       if labels.get(a)), "")
        players, shared, counts, subs, n = _team_block(
            members, team_label, region, days, top, min_players, match_mode,
            include_subs, min_sub_games, by_player, names, labels,
            participants)

        all_players += players
        all_shared |= shared
        for mid, n_members in counts.items():
            team_counts[(team_label, mid)] = n_members
        inspected += n
        for aid, row in subs.items():
            all_subs.setdefault((aid, team_label), row["games"])

    # names are looked up once, for everyone in the final report
    profiles = steam_profiles([p["account_id"] for p in all_players])
    for p in all_players:
        p["persona_name"] = profiles.get(p["account_id"], {}).get("personaname", "")

    # how many teams fielded a real group in each match
    # only among matches that actually qualified -- two players from each of
    # two teams in a pub lobby is not a scrim between those teams
    per_match = {}
    for (team_label, mid), n_members in team_counts.items():
        if n_members >= 2 and mid in all_shared:
            per_match.setdefault(mid, []).append((team_label, n_members))

    matchups = Counter()
    if participants:
        # name both sides from who was actually on them, so a side split
        # between two rosters reads "Melee creeps/Buff Enjoyers"
        for mid in sorted(all_shared):
            players = participants.get(mid)
            if not players:
                continue
            by_side = {}
            for account_id, info in players.items():
                team = labels.get(account_id, {}).get("team", "")
                if team:
                    by_side.setdefault(info.get("team"), Counter())[team] += 1
            named = [side_label(c) for _, c in sorted(by_side.items(),
                                                      key=lambda kv: str(kv[0]))
                     if c]
            if len(named) > 1:
                matchups[" vs ".join(named)] += 1
    else:
        for mid, entries in per_match.items():
            if len(entries) > 1:
                matchups[" vs ".join(sorted(t or "?" for t, _ in entries))] += 1

    # Distinct matches per team, with wins. Summing the per-player rows
    # instead counts a six-player scrim six times over, which is where "60
    # matches" comes from when a team has played ten.
    team_records = {}
    for (team_label, mid), _n in team_counts.items():
        rec = team_records.setdefault(team_label, {
            "matches": 0, "wins": 0, "decided": 0, "match_ids": []})
        if mid not in all_shared:
            continue
        rec["matches"] += 1
        rec["match_ids"].append(mid)
        outcomes = [info.get("won")
                    for aid, info in (participants.get(mid) or {}).items()
                    if labels.get(aid, {}).get("team", "") == team_label
                    and info.get("won") is not None]
        if outcomes:
            rec["decided"] += 1
            if sum(1 for w in outcomes if w) * 2 >= len(outcomes):
                rec["wins"] += 1
    for rec in team_records.values():
        rec["win_rate"] = (round(rec["wins"] / rec["decided"] * 100, 1)
                           if rec["decided"] else None)
        rec["match_ids"] = sorted(rec["match_ids"])

    meta = {
        "shared_matches": len(all_shared),
        "team_records": team_records,
        "min_players": min_players,
        # one entry per team per match, so the number is players on ONE side
        "stack_sizes": dict(sorted(Counter(team_counts.values()).items(),
                                   reverse=True)),
        "matchups": dict(matchups.most_common()),
        "internal_matches": sum(matchups.values()),
        "subs": {f"{aid}@{team}": n for (aid, team), n in all_subs.items()},
        "matches_inspected": inspected,
        "sides_known": bool(participants),
        "teams": list(groups),
        "match_ids": sorted(all_shared),
    }
    return all_players, meta


def match_participants(match_ids, limit=60, pause=0.05, info=None):
    """
    -> {match_id: {account_id: {"hero_id": int|None, "team": 0|1|None}}}
    Pass a dict as `info` to also get {match_id: {"start_time", "duration_s"}}.
    """
    ids = list(match_ids)[:limit]
    if len(match_ids) > limit:
        print(f"  (only inspecting the first {limit} of {len(match_ids)} matches)")

    out = {}
    for mid in ids:
        try:
            md = get_json(f"/v1/matches/{mid}/metadata", disable_steam="true")
        except urllib.error.HTTPError:
            continue

        players = {p["account_id"]: {"hero_id": p.get("hero_id"),
                                     "team": side_of(p.get("team"))}
                   for p in match_players(md)}
        if players:
            out[mid] = players
        if info is not None:
            body = match_body(md)
            info[mid] = {"start_time": start_epoch(body.get("start_time")),
                         "duration_s": body.get("duration_s")}
        time.sleep(pause)
    return out


def find_subs(participants, roster_ids, min_games=1):
    """
    Non-roster players who appeared ON THE ROSTER'S SIDE. -> {account_id:
    {"games": n, "with": set(match_ids)}}
    """
    roster_ids = set(roster_ids)
    found = {}

    for mid, players in participants.items():
        # group the lobby by side
        sides = {}
        for aid, info in players.items():
            sides.setdefault(info.get("team"), []).append(aid)

        if len(sides) < 2:
            continue    # no usable team field; skip rather than guess

        # the side holding the most roster members is "their" side
        our_side = max(sides,
                       key=lambda t: sum(1 for a in sides[t] if a in roster_ids))
        if not any(a in roster_ids for a in sides[our_side]):
            continue

        for aid in sides[our_side]:
            if aid in roster_ids:
                continue
            row = found.setdefault(aid, {"games": 0, "with": set()})
            row["games"] += 1
            row["with"].add(mid)

    return {aid: row for aid, row in found.items() if row["games"] >= min_games}


# =====================================================================
# Match compositions: who played what, on both sides
# =====================================================================

def match_compositions(match_ids, roster_ids=(), labels=None, limit=60,
                       name_lookup=True):
    """Full lineups for a set of matches."""
    from teams import find_player

    labels = labels or {}
    roster_ids = set(roster_ids)
    ids = sorted(match_ids)[:limit]
    if len(match_ids) > limit:
        print(f"  (showing the first {limit} of {len(match_ids)} matches)")

    times = {}
    participants = match_participants(ids, info=times)
    names = hero_names()

    # which side won, learned from a roster player's own record
    outcomes = {}
    for account_id in roster_ids:
        try:
            history = get_json(f"/v1/players/{account_id}/match-history")
        except urllib.error.HTTPError:
            continue
        for m in history:
            mid = m.get("match_id")
            if mid in participants and mid not in outcomes:
                side = participants[mid].get(account_id, {}).get("team")
                result = m.get("player_match_outcome")
                if side is not None and result in (WIN, LOSS):
                    outcomes[mid] = side if result == WIN else (1 - side)

    # names for anyone not on a roster we know
    personas = {}
    if name_lookup:
        unknown = {aid for players in participants.values() for aid in players
                   if aid not in roster_ids and not find_player(aid)}
        if unknown:
            personas = steam_profiles(sorted(unknown))

    out = []
    for mid in ids:
        players = participants.get(mid)
        if not players:
            continue

        sides = {}
        for account_id, info in players.items():
            side = info.get("team")
            home = find_player(account_id)
            name = (labels.get(account_id, {}).get("ign")
                    or (home["ign"] if home else "")
                    or personas.get(account_id, {}).get("personaname", "")
                    or str(account_id))
            sides.setdefault(side, []).append({
                "account_id": account_id,
                "name": name,
                "hero_id": info.get("hero_id"),
                "hero": names.get(info.get("hero_id"), "?"),
                "is_roster": account_id in roster_ids,
                "team": home["team"] if home else "",
            })

        winner = outcomes.get(mid)

        # Which sides hold roster players. Pros scrim each other, so BOTH
        # sides can be ours -- that is a mirror, and the old "first side with
        # anyone on it" rule picked one at random and threw the other away.
        roster_per_side = {side: sum(1 for p in group if p["is_roster"])
                           for side, group in sides.items()}
        roster_sides = sorted(s for s, n in roster_per_side.items() if n)
        mirror = len(roster_sides) > 1
        # deterministic: most roster players, ties broken by side number
        our_side = (max(roster_sides,
                        key=lambda s: (roster_per_side[s], -s))
                    if roster_sides else None)

        for side, group in sides.items():
            group.sort(key=lambda p: (not p["is_roster"], p["name"].lower()))
            for p in group:
                p["won"] = None if winner is None else (side == winner)

        # name a side after whichever roster most of it belongs to
        side_names = {}
        for side, group in sides.items():
            teams_seen = Counter(p["team"] for p in group if p["team"])
            # a side can be half one roster and half another; name both
            side_names[side] = side_label(teams_seen)

        out.append({
            "match_id": mid,
            "start_time": times.get(mid, {}).get("start_time"),
            "duration_s": times.get(mid, {}).get("duration_s"),
            "winner": winner,
            "our_side": our_side,
            "roster_sides": roster_sides,
            "mirror": mirror,
            "matchup": " vs ".join(side_names.get(s) or "?"
                                   for s in sorted(sides)) if sides else "",
            "sides": sides,
            "side_names": side_names,
        })

    return out


def composition_counts(compositions, roster_ids=(), by_team=False,
                       team=None):
    """How often each hero appears on a roster side, and how it did."""
    tally = {}
    for m in compositions:
        sides = m.get("roster_sides")
        if sides is None:
            side = m.get("our_side")
            sides = [side] if side is not None else []
        for side in sides:
            side_team = (m.get("side_names") or {}).get(side, "")
            if team and side_team != team:
                continue
            for p in m["sides"].get(side, []):
                key = (side_team, p["hero"]) if by_team else p["hero"]
                row = tally.setdefault(key, {
                    "hero": p["hero"],
                    "team": side_team if by_team else "",
                    "games": 0, "wins": 0})
                row["games"] += 1
                if p.get("won"):
                    row["wins"] += 1

    for row in tally.values():
        row["win_rate"] = (round(row["wins"] / row["games"] * 100, 1)
                           if row["games"] else 0.0)
    return sorted(tally.values(), key=lambda r: (-r["games"], r["hero"]))


def mirror_matches(compositions):
    """Just the pro-vs-pro games. -> [{'match_id','matchup','winner_team'}]"""
    out = []
    for m in compositions:
        if not m.get("mirror"):
            continue
        winner = m.get("winner")
        out.append({
            "match_id": m["match_id"],
            "matchup": m.get("matchup", ""),
            "winner_team": ((m.get("side_names") or {}).get(winner, "")
                            if winner is not None else ""),
        })
    return out


# --------------------------------------------------------------- items

ITEMS_FILE = os.path.join(HERE, "items.json")

# analytics endpoints share one budget: 200 req/min per IP
ANALYTICS_PAUSE = 0.35


def items(refresh=False):
    """The full item asset list, cached to items.json. Abilities included."""
    return get_cached("/v1/assets/items", ITEMS_FILE, refresh=refresh)


def item_names(refresh=False):
    """{item_id: name} covering both shop items and hero abilities."""
    out = {}
    for it in items(refresh):
        name = it.get("name") or it.get("class_name")
        if name:
            out.setdefault(it["id"], name)
    return out


def _win_rate(wins, games):
    """Win rate as a percentage; the analytics endpoints send counts, not rates."""
    return round(wins / games * 100, 1) if games else None


def _list(raw, endpoint):
    """Analytics responses are JSON arrays; anything else is a changed API."""
    if not isinstance(raw, list):
        raise UnexpectedResponse(f"{endpoint} sent {type(raw).__name__}, not a list")
    return raw


def mmss(seconds):
    """1234.5 -> '20:34'. Buy times read better as clock time."""
    if seconds is None:
        return ""
    s = int(round(seconds))
    return f"{s // 60}:{s % 60:02d}"


def _window(days, match_mode, min_matches, account_ids=(), hero_id=None,
            hero_key="hero_id"):
    params = {
        "min_unix_timestamp": int(time.time()) - days * 86400,
        "min_matches": min_matches,
        "match_mode": match_mode or None,
    }
    if account_ids:
        params["account_ids"] = ",".join(str(a) for a in account_ids)
    if hero_id is not None:
        params[hero_key] = hero_id
    return params


# ---- buy order: item-stats, sorted by when the item is actually bought

def buy_order(account_ids=(), hero_id=None, days=DEFAULT_DAYS,
              match_mode=CUSTOMS_ONLY, min_matches=1, refresh=False,
              names=None, bucket=None):
    """What gets bought, in the order it gets bought."""
    params = _window(days, match_mode, min_matches, account_ids, hero_id)
    if bucket:
        params["bucket"] = bucket
    raw = get_json("/v1/analytics/item-stats", refresh=refresh, **params)
    return buy_rows(raw, names, bucket=bucket)


def buy_rows(raw, names=None, bucket=None):
    """Normalise an item-stats response. Safe on an unexpected shape."""
    if names is None:
        try:
            names = item_names()
        except Exception:
            names = {}

    hero_lookup = {}
    if bucket == "hero":
        try:
            hero_lookup = hero_names()
        except Exception:
            hero_lookup = {}

    rows = []
    for n in _list(raw, "/v1/analytics/item-stats"):
        item_id, games, wins = n["item_id"], n["matches"], n["wins"]
        buy_s = n.get("avg_buy_time_s")
        group = n.get("bucket")
        rows.append({
            "item": names.get(item_id, f"item {item_id}"),
            "item_id": item_id,
            "bucket": group,
            "hero": hero_lookup.get(group, "") if bucket == "hero" else "",
            "buys": games,
            "players": n.get("players"),
            "avg_buy_s": buy_s,
            "buy_time": mmss(buy_s),
            "buy_pct": n.get("avg_buy_time_relative"),
            "avg_sell_s": n.get("avg_sell_time_s"),
            "wins": wins,
            "win_rate": _win_rate(wins, games),
        })

    # group first when bucketed, then unknown buy time last
    rows.sort(key=lambda r: (str(r["hero"] or r["bucket"] or ""),
                             r["avg_buy_s"] is None,
                             r["avg_buy_s"] or 0, -r["buys"]))
    return rows


def buy_order_by_player(account_ids, labels=None, hero_id=None,
                        days=DEFAULT_DAYS, match_mode=CUSTOMS_ONLY,
                        min_matches=1, pause=ANALYTICS_PAUSE, refresh=False,
                        bucket=None):
    """
    buy_order() computed one player at a time. -> the same rows, each carrying
    'player' and 'account_id'.
    """
    labels = labels or {}
    try:
        names = item_names()
    except Exception:
        names = {}

    out = []
    for account_id in account_ids:
        try:
            rows = buy_order([account_id], hero_id, days, match_mode,
                             min_matches, refresh, names, bucket=bucket)
        except urllib.error.HTTPError:
            continue
        who = labels.get(account_id, {})
        for r in rows:
            out.append({"player": who.get("ign") or str(account_id),
                        "account_id": account_id, **r})
        time.sleep(pause)
    return out


# ---- build flow: the same purchases grouped into phases, plus transitions

def item_flow(account_ids=(), hero_id=None, days=DEFAULT_DAYS,
              match_mode=CUSTOMS_ONLY, min_matches=1, phase_count=4,
              phase_interval_s=600, refresh=False):
    """Raw /v1/analytics/item-flow-stats response (nodes, edges, summary)."""
    params = _window(days, match_mode, min_matches, account_ids, hero_id,
                     hero_key="hero_ids")
    params["phase_count"] = phase_count
    params["phase_interval_s"] = phase_interval_s
    return get_json("/v1/analytics/item-flow-stats", refresh=refresh, **params)


def phase_label(column, phase_interval_s=600):
    """Column 1 with a 600s interval -> '10-20 min'."""
    lo = column * phase_interval_s // 60
    hi = (column + 1) * phase_interval_s // 60
    return f"{lo}-{hi} min"


def flow_rows(raw, names=None, phase_interval_s=600):
    """
    item-flow nodes as rows. ->
    [{'phase','window','item','item_id','buys','players','pick_rate',
    'win_rate','adj_win_rate','avg_net_worth_at_buy'}]
    """
    if names is None:
        try:
            names = item_names()
        except Exception:
            names = {}

    pool = raw["summary"]["matches"]
    rows = []
    for n in raw["nodes"]:
        item_id, games, wins, column = n["item_id"], n["matches"], n["wins"], n["column"]
        adjusted = n.get("adjusted_win_rate")      # a fraction, 0-1
        rows.append({
            "phase": column,
            "window": phase_label(column, phase_interval_s),
            "item": names.get(item_id, f"item {item_id}"),
            "item_id": item_id,
            "buys": games,
            "players": n.get("players"),
            "pick_rate": round(games / pool * 100, 1) if pool else None,
            "win_rate": _win_rate(wins, games),
            "adj_win_rate": None if adjusted is None else round(adjusted * 100, 1),
            "avg_net_worth_at_buy": n.get("avg_net_worth_at_buy"),
        })

    rows.sort(key=lambda r: (r["phase"], -r["buys"]))
    return rows


def flow_edges(raw, names=None, min_matches=1):
    """
    Which item tends to follow which. ->
    [{'from','to','from_phase','matches','win_rate'}] most common first.
    """
    if names is None:
        try:
            names = item_names()
        except Exception:
            names = {}

    out = []
    for e in raw["edges"]:
        games, wins = e["matches"], e["wins"]
        if games < min_matches:
            continue
        src, dst = e.get("from_item_id"), e.get("to_item_id")
        out.append({
            "from": names.get(src, f"item {src}"),
            "to": names.get(dst, f"item {dst}"),
            "from_phase": e.get("from_column"),
            "matches": games,
            "win_rate": _win_rate(wins, games),
        })
    out.sort(key=lambda r: -r["matches"])
    return out


# ---- ability point order

def ability_order(hero_id, account_ids=(), days=DEFAULT_DAYS,
                  match_mode=CUSTOMS_ONLY, min_matches=1, refresh=False):
    """
    Ability-point order for one hero. hero_id is required by the endpoint. ->
    raw response; ability_rows() flattens it.
    """
    if hero_id is None:
        raise ValueError("ability_order needs a hero_id")
    return get_json("/v1/analytics/ability-order-stats", refresh=refresh,
                    **_window(days, match_mode, min_matches, account_ids,
                              hero_id))


# a hero's `items` maps slot -> ability class name: signature1..signature4
SIGNATURE_SLOTS = ("signature1", "signature2", "signature3", "signature4")

ABILITY_STYLES = ("Names", "Numbers", "Both")


def _class_to_id(refresh=False):
    """{class_name: item_id} across every asset, abilities included."""
    out = {}
    for it in items(refresh):
        if it.get("class_name"):
            out.setdefault(it["class_name"], it["id"])
    return out


def ability_slots(hero_id, refresh=False):
    """{ability_id: 1|2|3|4} for one hero."""
    hero = next((h for h in heroes(refresh) if h["id"] == hero_id), None)
    if not hero:
        return {}
    bound = hero.get("items") or {}
    by_class = _class_to_id(refresh)

    slots = {}
    for position, slot in enumerate(SIGNATURE_SLOTS, start=1):
        ability_id = by_class.get(bound.get(slot))
        if ability_id is not None:
            slots[ability_id] = position
    return slots


def format_order(ability_ids, names=None, slots=None, style="Names"):
    """One upgrade order, rendered."""
    names, slots = names or {}, slots or {}
    parts = []
    for a in ability_ids:
        number, name = slots.get(a), names.get(a, str(a))
        if style == "Numbers":
            parts.append(str(number) if number else name)
        elif style == "Both":
            parts.append(f"{number} {name}" if number else name)
        else:
            parts.append(name)
    return " > ".join(parts)


def ability_rows(raw, names=None, top=25, hero_id=None, style="Names",
                 slots=None):
    """
    AnalyticsAbilityOrderStats carries `abilities` -- the upgrade order as a
    list of ability ids. One row per distinct order.
    """
    if names is None:
        try:
            names = item_names()
        except Exception:
            names = {}

    if slots is None:
        slots = {}
        if style in ("Numbers", "Both") and hero_id is not None:
            try:
                slots = ability_slots(hero_id)
            except Exception:
                slots = {}

    rows = []
    for n in _list(raw, "/v1/analytics/ability-order-stats"):
        order, games, wins = n["abilities"], n["matches"], n["wins"]
        rows.append({
            "order": format_order(order, names, slots, style),
            "ability_ids": order,
            "matches": games,
            "players": n.get("players"),
            "win_rate": _win_rate(wins, games),
        })
    rows.sort(key=lambda r: -r["matches"])
    return rows[:top]


# ---- per-match builds, read out of match metadata

def all_ability_ids(refresh=False):
    """Every id that is a hero ability rather than a shop item."""
    by_class = _class_to_id(refresh)
    out = set()
    for hero in heroes(refresh):
        for value in (hero.get("items") or {}).values():
            if value in by_class:
                out.add(by_class[value])
    return out


def match_builds(match_ids, account_ids=(), labels=None, limit=60,
                 pause=0.05, names=None, hero_lookup=None,
                 ability_ids=None):
    """What each player actually bought, per match, straight from metadata."""
    labels = labels or {}
    wanted = {int(a) for a in account_ids} if account_ids else None
    if names is None:
        try:
            names = item_names()
        except Exception:
            names = {}
    if hero_lookup is None:
        try:
            hero_lookup = hero_names()
        except Exception:
            hero_lookup = {}
    if ability_ids is None:
        try:
            ability_ids = all_ability_ids()
        except Exception:
            ability_ids = set()

    ids = list(match_ids)[:limit]
    rows = []
    for mid in ids:
        try:
            md = get_json(f"/v1/matches/{mid}/metadata", disable_steam="true")
        except urllib.error.HTTPError:
            continue

        champ = winning_side(md)
        for player in match_players(md):
            account_id = player["account_id"]
            if wanted is not None and account_id not in wanted:
                continue
            bought_items = purchases(player)
            if not bought_items:
                continue

            hero_id = player.get("hero_id")
            won = _won(player, champ)
            who = labels.get(account_id, {})
            for item_id, bought, sold in bought_items:
                rows.append({
                    "match_id": mid,
                    "account_id": account_id,
                    "player": who.get("ign") or str(account_id),
                    "team": who.get("team", ""),
                    "hero_id": hero_id,
                    "hero": hero_lookup.get(hero_id, ""),
                    "kind": "ability" if item_id in ability_ids else "item",
                    "item": names.get(item_id, f"item {item_id}"),
                    "item_id": item_id,
                    "bought_s": bought,
                    "buy_time": mmss(bought),
                    "sold_s": sold,
                    "won": won,
                })
        time.sleep(pause)

    rows.sort(key=lambda r: (r["match_id"], r["player"], r["bought_s"] or 0))
    return rows


def build_summary(rows, kind="item"):
    """
    Per player and item across the matches read: how often, how early, how it
    went. The per-match answer to what buy_order() asks the API.
    """
    tally = {}
    for r in rows:
        if kind and r["kind"] != kind:
            continue
        key = (r["player"], r["item_id"])
        row = tally.setdefault(key, {
            "player": r["player"], "account_id": r["account_id"],
            "item": r["item"], "item_id": r["item_id"], "kind": r["kind"],
            "buys": 0, "_times": [], "_matches": set(), "wins": 0,
            "_decided": 0})
        row["buys"] += 1
        row["_matches"].add(r["match_id"])
        if r["bought_s"] is not None:
            row["_times"].append(r["bought_s"])
        if r["won"] is not None:
            row["_decided"] += 1
            row["wins"] += 1 if r["won"] else 0

    out = []
    for row in tally.values():
        times = row.pop("_times")
        matches = row.pop("_matches")
        decided = row.pop("_decided")
        avg = sum(times) / len(times) if times else None
        row["matches"] = len(matches)
        row["avg_buy_s"] = round(avg, 1) if avg is not None else None
        row["buy_time"] = mmss(avg)
        row["win_rate"] = (round(row["wins"] / decided * 100, 1)
                           if decided else None)
        out.append(row)

    out.sort(key=lambda r: (r["player"],
                            r["avg_buy_s"] is None, r["avg_buy_s"] or 0))
    return out


def match_build_order(rows, match_id, account_id=None, kind="item"):
    """One game, one player: the purchases in the order they happened."""
    picked = [r for r in rows
              if r["match_id"] == match_id
              and (account_id is None or r["account_id"] == account_id)
              and (not kind or r["kind"] == kind)]
    picked.sort(key=lambda r: r["bought_s"] or 0)
    return picked


def metadata_report(match_id):
    """
    What a metadata blob actually contains, for when extraction finds nothing.
    Returns a small dict rather than printing, so both front ends can show it.
    """
    md = get_json(f"/v1/matches/{match_id}/metadata", disable_steam="true")
    players = match_players(md)
    sample = players[0] if players else {}
    return {
        "match_id": match_id,
        "top_level_keys": sorted(md)[:20] if isinstance(md, dict) else [],
        "players_found": len(players),
        "player_keys": sorted(sample)[:30],
        "purchases_found": len(purchases(sample)),
        "winner": winning_side(md),
    }


# ---- a player's standard build on a hero

CORE_SHARE = 50.0        # bought in at least half their games = part of the build


def typical_build(account_id, hero_id, days=DEFAULT_DAYS,
                  match_mode=CUSTOMS_ONLY, min_matches=1, core_share=CORE_SHARE,
                  refresh=False, names=None):
    """
    One player's normal build on one hero: the items they buy in at least
    `core_share` percent of their games, in the order they buy them.
    """
    rows = buy_order([account_id], hero_id=hero_id, days=days,
                     match_mode=match_mode, min_matches=min_matches,
                     refresh=refresh, names=names)
    games = max((r["buys"] for r in rows), default=0)

    core, situational = [], []
    for r in rows:
        share = round(r["buys"] / games * 100, 1) if games else None
        entry = {**r, "share": share}
        if share is not None and share >= core_share:
            core.append(entry)
        else:
            situational.append(entry)

    situational.sort(key=lambda r: -(r["share"] or 0))
    return {"account_id": account_id, "hero_id": hero_id, "games": games,
            "core": core, "situational": situational}


def typical_builds(account_ids, hero_id, labels=None, days=DEFAULT_DAYS,
                   match_mode=CUSTOMS_ONLY, min_matches=1,
                   core_share=CORE_SHARE, pause=ANALYTICS_PAUSE):
    """typical_build() for several players. One request each."""
    labels = labels or {}
    try:
        names = item_names()
    except Exception:
        names = {}

    out = []
    for account_id in account_ids:
        try:
            build = typical_build(account_id, hero_id, days, match_mode,
                                  min_matches, core_share, names=names)
        except urllib.error.HTTPError:
            continue
        who = labels.get(account_id, {})
        build["player"] = who.get("ign") or str(account_id)
        out.append(build)
        time.sleep(pause)
    return out


def top_heroes_for(account_id, days=DEFAULT_DAYS, match_mode=CUSTOMS_ONLY,
                   limit=8):
    """
    Which heroes this player actually plays, most games first. Used to offer a
    sensible hero list instead of all of them.
    """
    try:
        lookup = hero_names()
    except Exception:
        lookup = {}
    stats = hero_stats([account_id], days=days, match_mode=match_mode)
    rows = []
    for s in stats:
        if s.get("account_id") != account_id:
            continue
        played = s.get("matches_played") or len(s.get("matches") or [])
        if not played:
            continue
        wins = s.get("wins") or 0
        rows.append({
            "hero_id": s.get("hero_id"),
            "hero": lookup.get(s.get("hero_id"), str(s.get("hero_id"))),
            "matches": played,
            "wins": wins,
            "win_rate": round(wins / played * 100, 1) if played else None,
        })
    rows.sort(key=lambda r: -r["matches"])
    return rows[:limit]


# ---- bulk match metadata: many matches in one request

def bulk_match_metadata(account_ids=(), days=DEFAULT_DAYS,
                        match_mode=CUSTOMS_ONLY, limit=1000, match_ids=(),
                        min_match_id=None, refresh=False, with_items=True,
                        game_mode=DEFAULT_GAME_MODE, min_average_badge=None,
                        since=None, until=None):
    """
    /v1/matches/metadata -- up to 10,000 matches in ONE request, filtered by
    the players in them. Ten requests a minute, against three an hour for the
    per-match endpoint when it falls through to Steam.
    """
    params = {
        "include_info": "true",
        "include_player_info": "true",
        "match_mode": match_mode or None,
        # every analytics endpoint defaults game_mode to "normal" server-side;
        # this one does not, so without it the metadata paths quietly mix in
        # Street Brawl while the rest of the report is normal games only
        "game_mode": game_mode or None,
        "limit": max(1, min(int(limit), 10000)),
        "order_by": "match_id",
        "order_direction": "desc",
    }
    if with_items:
        params["include_player_items"] = "true"
    if account_ids:
        params["account_ids"] = ",".join(str(a) for a in account_ids)
    if min_average_badge:
        # lets a ladder-wide sample be drawn by skill instead of by account
        params["min_average_badge"] = int(min_average_badge)
    if match_ids:
        params["match_ids"] = ",".join(str(m) for m in match_ids)
    if min_match_id is not None:
        params["min_match_id"] = int(min_match_id)
    elif since:
        params["min_unix_timestamp"] = int(since)
    elif days:
        params["min_unix_timestamp"] = int(time.time()) - days * 86400
    if until:
        params["max_unix_timestamp"] = int(until)
    return get_json("/v1/matches/metadata", refresh=refresh, **params)


def _match_rows(match, account_ids=None, labels=None, names=None,
                hero_lookup=None, ability_ids=None):
    """Purchase rows for one match object from either metadata endpoint."""
    labels = labels or {}
    names = names or {}
    hero_lookup = hero_lookup or {}
    ability_ids = ability_ids or set()

    body = match_body(match)
    mid, start = body["match_id"], start_epoch(body.get("start_time"))
    champ = winning_side(match)

    rows = []
    for player in match_players(match):
        account_id = player["account_id"]
        if account_ids is not None and account_id not in account_ids:
            continue
        hero_id = player.get("hero_id")
        won = _won(player, champ)
        who = labels.get(account_id, {})

        for item_id, bought, sold in purchases(player):
            rows.append({
                "match_id": mid,
                "start_time": start,
                "account_id": account_id,
                "player": who.get("ign") or str(account_id),
                "team": who.get("team", ""),
                "hero_id": hero_id,
                "hero": hero_lookup.get(hero_id, ""),
                "kind": "ability" if item_id in ability_ids else "item",
                "item": names.get(item_id, f"item {item_id}"),
                "item_id": item_id,
                "bought_s": bought,
                "buy_time": mmss(bought),
                "sold_s": sold,
                "won": won,
            })
    return rows


def bulk_build_rows(raw, account_ids=(), labels=None, names=None,
                    hero_lookup=None, ability_ids=None):
    """
    Purchase rows from a bulk metadata response. Same shape as match_builds(),
    so everything downstream is unchanged.
    """
    if names is None:
        try:
            names = item_names()
        except Exception:
            names = {}
    if hero_lookup is None:
        try:
            hero_lookup = hero_names()
        except Exception:
            hero_lookup = {}
    if ability_ids is None:
        try:
            ability_ids = all_ability_ids()
        except Exception:
            ability_ids = set()

    wanted = {int(a) for a in account_ids} if account_ids else None
    rows = []
    for match in _list(raw, "/v1/matches/metadata"):
        rows.extend(_match_rows(match, wanted, labels, names, hero_lookup,
                                ability_ids))
    rows.sort(key=lambda r: (r["match_id"], r["player"],
                             r["bought_s"] or 0))
    return rows


def match_builds_bulk(account_ids=(), labels=None, days=DEFAULT_DAYS,
                      match_mode=CUSTOMS_ONLY, limit=1000, refresh=False,
                      game_mode=DEFAULT_GAME_MODE):
    """One request in, purchase rows out."""
    raw = bulk_match_metadata(account_ids, days, match_mode, limit,
                              refresh=refresh, game_mode=game_mode)
    return bulk_build_rows(raw, account_ids, labels)


def hit_limit(raw, limit):
    """True when a bulk response came back exactly full."""
    n = len(raw) if isinstance(raw, list) else 0
    return bool(limit) and n >= int(limit)


def bulk_matches(raw):
    """Match-level rows from a bulk response, for the local store."""
    out = []
    for m in _list(raw, "/v1/matches/metadata"):
        players = [{"account_id": p["account_id"],
                    "hero_id": p.get("hero_id"),
                    "team": side_of(p.get("team")),
                    "won": player_won(p)}
                   for p in match_players(m)]
        out.append({
            "match_id": m["match_id"],
            # Unix seconds: the store's column is INTEGER and filtered by number
            "start_time": start_epoch(m.get("start_time")),
            "duration_s": m.get("duration_s"),
            "match_mode": m.get("match_mode"),
            "game_mode": m.get("game_mode"),
            "winning_team": winning_side(m),
            "average_badge": m.get("average_badge"),
            "players": players,
        })
    return out


# ---- sides: who actually played together, and what to call a mixed side

def bulk_participants(match_ids, account_ids=(), days=None,
                      match_mode=CUSTOMS_ONLY, refresh=False,
                      game_mode=DEFAULT_GAME_MODE):
    """
    {match_id: {account_id: {'hero_id','team'}}} for many matches in ONE
    request, via the bulk metadata endpoint. Falls back to {} if it fails, and
    callers then use the lobby-level heuristic.
    """
    ids = list(match_ids)
    if not ids:
        return {}
    out = {}
    for chunk in range(0, len(ids), 1000):        # match_ids caps at 1000
        try:
            raw = bulk_match_metadata(account_ids, days=days,
                                      match_mode=match_mode,
                                      limit=1000,
                                      match_ids=ids[chunk:chunk + 1000],
                                      refresh=refresh, with_items=False,
                                      game_mode=game_mode)
        except Exception:
            continue
        for m in _list(raw, "/v1/matches/metadata"):
            players = {p["account_id"]: {"hero_id": p.get("hero_id"),
                                         "team": side_of(p.get("team")),
                                         "won": player_won(p)}
                       for p in match_players(m)}
            if players:
                out[m["match_id"]] = players
    return out


# ---- match metadata: the fields both match endpoints send
#
# /v1/matches/metadata and /v1/matches/{id}/metadata carry the same facts in two
# encodings, and deadlock-server sends the second (docs/API_REFERENCE.md). These
# read exactly those fields; a value outside them raises UnexpectedResponse.

SIDES = {"Team0": 0, "Team1": 1, 0: 0, 1: 1}
# not a result: Penalized, PenalizedParty, NotScored (3, 4, 5) and invalid (0)
RESULTS = {"Win": True, "Loss": False, WIN: True, LOSS: False}


class UnexpectedResponse(ValueError):
    """The API sent something docs/API_REFERENCE.md doesn't describe."""


def match_body(md):
    """The match itself; the per-match endpoint wraps it in `match_info`."""
    body = md.get("match_info", md) if isinstance(md, dict) else None
    if not isinstance(body, dict) or "match_id" not in body:
        raise UnexpectedResponse(f"not a match: {str(md)[:120]}")
    return body


def match_players(md):
    """A match's players. Empty when asked for without include_player_info."""
    return [p for p in match_body(md).get("players") or []
            if isinstance(p.get("account_id"), int) and p["account_id"] > 0]


def side_of(value):
    """'Team0' or 0 -> 0, 'Team1' or 1 -> 1, None -> None."""
    if value is None:
        return None
    if isinstance(value, (str, int)) and value in SIDES:
        return SIDES[value]
    raise UnexpectedResponse(f"unknown team {value!r}")


def player_won(player):
    """True or False, or None when the match didn't count for the player."""
    return RESULTS.get(player.get("player_match_outcome"))


def winning_side(md):
    """0 or 1, from `winning_team`, which uses the same numbering as `team`."""
    return side_of(match_body(md).get("winning_team"))


def _won(player, champ):
    """The player's own result, else whether their side won."""
    won = player_won(player)
    team = side_of(player.get("team"))
    if won is None and team is not None and champ is not None:
        won = team == champ
    return won


def start_epoch(value):
    """start_time as Unix seconds. The batch endpoint sends 'YYYY-MM-DD HH:MM:SS' UTC."""
    if value is None or (isinstance(value, int) and not isinstance(value, bool)):
        return value
    if isinstance(value, str):
        stamp = datetime.datetime.fromisoformat(value.strip().replace("Z", ""))
        return int(stamp.replace(tzinfo=datetime.timezone.utc).timestamp())
    raise UnexpectedResponse(f"unknown start_time {value!r}")


def purchases(player):
    """[(item_id, bought_s, sold_s or None)] from a player's `items`."""
    return [(e["item_id"], e["game_time_s"], e.get("sold_time_s") or None)
            for e in player.get("items") or []
            if e.get("item_id") is not None and e.get("game_time_s") is not None]


def side_label(teams, joiner="/"):
    """Name a side from a Counter of team -> members."""
    if not teams:
        return ""
    top = max(teams.values())
    return joiner.join(sorted(t for t, n in teams.items() if n == top and t))


def same_side_counts(participants, members, labels=None):
    """
    For each match, the largest group of `members` that shared ONE side, and
    how that side breaks down by team.
    """
    members = set(members)
    labels = labels or {}
    out = {}
    for mid, players in participants.items():
        sides = {}
        for account_id, info in players.items():
            if account_id in members:
                sides.setdefault(info.get("team"), []).append(account_id)
        if not sides:
            continue
        side = max(sides, key=lambda s: len(sides[s]))
        teams = Counter(labels.get(a, {}).get("team", "") for a in sides[side])
        out[mid] = {"count": len(sides[side]), "side": side, "teams": teams}
    return out


def same_side_match_ids(participants, members, min_players=4, labels=None):
    """
    Matches where at least `min_players` of `members` were on the same side. ->
    (set of match ids, {match_id: count}, {match_id: side_label})
    """
    counts, names = {}, {}
    keep = set()
    for mid, info in same_side_counts(participants, members, labels).items():
        counts[mid] = info["count"]
        names[mid] = side_label(info["teams"])
        if info["count"] >= min_players:
            keep.add(mid)
    return keep, counts, names


# ---- team comps

def bulk_lineups(account_ids=(), days=DEFAULT_DAYS, match_mode=CUSTOMS_ONLY,
                 limit=1000, match_ids=(), labels=None, names=None,
                 refresh=False, game_mode=DEFAULT_GAME_MODE,
                 min_average_badge=None, since=None, until=None):
    """Both lineups of each match, with the winner."""
    labels = labels or {}
    if names is None:
        try:
            names = hero_names()
        except Exception:
            names = {}
    roster = {int(a) for a in account_ids} if account_ids else set()

    raw = bulk_match_metadata(account_ids, days=days, match_mode=match_mode,
                              limit=limit, match_ids=match_ids,
                              refresh=refresh, with_items=False,
                              game_mode=game_mode,
                              min_average_badge=min_average_badge,
                              since=since, until=until)
    out = []
    for m in _list(raw, "/v1/matches/metadata"):
        sides = {}
        for p in match_players(m):
            account_id = p["account_id"]
            hero_id = p.get("hero_id")
            pre = p.get("pregame_hero_id")
            sides.setdefault(side_of(p.get("team")), []).append({
                "account_id": account_id,
                "hero_id": hero_id,
                "hero": names.get(hero_id, f"hero {hero_id}"),
                # locked before the pre-game swap window; 0 means unknown
                "pregame_hero_id": pre if isinstance(pre, int) and pre else None,
                "pregame_hero": (names.get(pre, f"hero {pre}")
                                 if isinstance(pre, int) and pre else ""),
                "swapped": (isinstance(pre, int) and pre > 0
                            and pre != hero_id),
                "team": labels.get(account_id, {}).get("team", ""),
                "is_roster": account_id in roster,
            })
        if len(sides) >= 2:
            out.append({"match_id": m["match_id"],
                        "start_time": start_epoch(m.get("start_time")),
                        "match_mode": m.get("match_mode"),
                        "game_mode": m.get("game_mode"),
                        "winner": winning_side(m),
                        "sides": sides})
    return out


def _side_team(group):
    """Name a lineup's side from the rosters on it, ties joined with /."""
    return side_label(Counter(p["team"] for p in group if p["team"]))


def hero_combos(lineups, size=3, team=None, roster_only=True, min_games=2,
                top=40):
    """Heroes that show up together on the same side."""
    from itertools import combinations

    tally, side_games = {}, Counter()
    for m in lineups:
        for side, group in m["sides"].items():
            picked = [p for p in group if p["is_roster"]] if roster_only \
                else list(group)
            if len(picked) < size:
                continue
            label = _side_team(picked)
            if team and label != team:
                continue
            side_games[label] += 1
            won = None if m["winner"] is None else side == m["winner"]
            for combo in combinations(sorted({p["hero"] for p in picked}),
                                      size):
                key = (label, combo)
                row = tally.setdefault(key, {"heroes": " + ".join(combo),
                                             "team": label, "games": 0,
                                             "wins": 0, "decided": 0})
                row["games"] += 1
                if won is not None:
                    row["decided"] += 1
                    row["wins"] += 1 if won else 0

    rows = []
    for (label, _), row in tally.items():
        if row["games"] < min_games:
            continue
        row["win_rate"] = (round(row["wins"] / row["decided"] * 100, 1)
                           if row["decided"] else None)
        played = side_games.get(label, 0)
        row["share"] = round(row["games"] / played * 100, 1) if played else None
        rows.append(row)
    rows.sort(key=lambda r: (-r["games"], r["heroes"]))
    return rows[:top]


def lineup_teams(lineups, roster_only=True):
    """Every side label present, for a picker."""
    seen = Counter()
    for m in lineups:
        for group in m["sides"].values():
            picked = [p for p in group if p["is_roster"]] if roster_only \
                else group
            label = _side_team(picked)
            if label:
                seen[label] += 1
    return [t for t, _ in seen.most_common()]

# ---- ranks: tier + subrank, the way the game shows them

RANKS_FILE = os.path.join(HERE, "ranks.json")
SUBRANKS = (1, 2, 3, 4, 5, 6)


def ranks(refresh=False):
    """The rank assets: name and tier per rank."""
    return get_cached("/v1/assets/ranks", RANKS_FILE, refresh=refresh)


def rank_tiers(refresh=False):
    """
    {tier: name}, from the assets when reachable and from the hard-coded ladder
    otherwise, so a picker still works offline.
    """
    out = {}
    try:
        for r in ranks(refresh):
            if r.get("name"):
                out.setdefault(r["tier"], r["name"])
    except Exception:
        pass
    if not out:
        out = {i: name for i, name in enumerate(RANKS, start=1)}
    return dict(sorted(out.items()))


def badge_for(tier, subrank=1):
    """
    The API's `average_badge` encoding: tier in the leading digits, subrank in
    the last. Phantom (tier 9) subrank 3 -> 93.
    """
    if tier is None:
        return None
    return int(tier) * 10 + int(subrank or 0)


def badge_label(badge, tiers=None):
    """93 -> 'Phantom 3'. The inverse of badge_for()."""
    if badge is None:
        return ""
    tiers = tiers or rank_tiers()
    tier, subrank = divmod(int(badge), 10)
    name = tiers.get(tier, f"tier {tier}")
    return f"{name} {subrank}" if subrank else name
