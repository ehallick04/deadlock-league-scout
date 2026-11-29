"""Collect every league game in the window into one CSV.

    .venv/bin/python scan_league.py                 # last 30 days -> league_games.csv
    .venv/bin/python scan_league.py --days 14 --min 5 --out games.csv
    .venv/bin/python scan_league.py --since 2026-11-01 --until 2026-11-15
    .venv/bin/python scan_league.py --sets --out league_sets.csv
    .venv/bin/python scan_league.py --heroes --out league_heroes.csv

Dates are UTC.
"""
import argparse
import csv
import datetime
import sys

import head_to_head
from teams import LEAGUE, TEAMS

SET_COLUMNS = ["date_utc", "team_a", "division_a", "team_b", "division_b", "same_division",
               "score", "winner", "games", "match_ids"]
HERO_COLUMNS = ["team", "hero", "games", "wins", "losses", "players"]
COLUMNS = ["match_id", "date_utc", "team_a", "division_a", "team_b", "division_b", "same_division", "winner",
           "team_a_on_side", "team_b_on_side", "stand_ins", "team_a_heroes", "team_b_heroes"]


def write_csv(rows, path, columns=COLUMNS):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def _day(text):
    d = datetime.date.fromisoformat(text)
    return int(datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc).timestamp())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--since", help="start date YYYY-MM-DD (overrides --days)")
    ap.add_argument("--until", help="end date YYYY-MM-DD, inclusive")
    ap.add_argument("--min", type=int, default=4, dest="min_each",
                    help="players from each roster needed on their side (default 4)")
    ap.add_argument("--out", default="league_games.csv")
    ap.add_argument("--sets", action="store_true",
                    help="one row per set (back-to-back games, most wins takes it) instead of per game")
    ap.add_argument("--heroes", action="store_true",
                    help="one row per team and hero (games, wins, losses, who played it)")
    ap.add_argument("--same-division", action="store_true",
                    help="only games between teams in the same division (drops most scrims)")
    args = ap.parse_args(argv)

    league = {t: TEAMS[t] for t in LEAGUE}
    if not league:
        sys.exit("no rosters.json - run build_rosters.py first")

    def progress(done, total):
        print(f"\r  {done}/{total} teams", end="", flush=True)

    since = _day(args.since) if args.since else None
    until = _day(args.until) + 86399 if args.until else None
    games = head_to_head.scan(league, days=args.days, min_each=args.min_each, progress=progress,
                              since=since, until=until)
    print()
    if args.heroes:
        kept = [g for g in games if g["same_division"] or not args.same_division]
        teams = sorted({g["team_a"] for g in kept} | {g["team_b"] for g in kept}, key=str.lower)
        rows = [dict(h, team=t, players=head_to_head.who(h["players"]))
                for t in teams for h in head_to_head.hero_pool(kept, t)]
        write_csv(rows, args.out, HERO_COLUMNS)
        print(f"{len(rows)} team-hero rows from {len(kept)} games -> {args.out}")
        return
    if args.sets:
        rows = [dict(x, match_ids=" ".join(map(str, x["match_ids"])), winner=x["winner"] or "draw")
                for x in head_to_head.group_sets(games)]
        what, columns = "sets", SET_COLUMNS
    else:
        rows, what, columns = games, "games", COLUMNS
    if args.same_division:
        rows = [r for r in rows if r["same_division"]]
    write_csv(rows, args.out, columns)
    print(f"{len(rows)} {what} between {len(league)} teams -> {args.out}")


if __name__ == "__main__":
    main()
