"""Collect every league game in the window into one CSV.

    .venv/bin/python scan_league.py                 # last 30 days -> league_games.csv
    .venv/bin/python scan_league.py --days 14 --min 5 --out games.csv
    .venv/bin/python scan_league.py --since 2026-11-01 --until 2026-11-15

Dates are UTC.
"""
import argparse
import csv
import datetime
import sys

import head_to_head
from teams import LEAGUE, TEAMS

COLUMNS = ["match_id", "date_utc", "team_a", "division_a", "team_b", "division_b", "same_division", "winner",
           "team_a_on_side", "team_b_on_side", "stand_ins", "team_a_heroes", "team_b_heroes"]


def write_csv(games, path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(games)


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
    if args.same_division:
        games = [g for g in games if g["same_division"]]
    write_csv(games, args.out)
    print(f"{len(games)} games between {len(league)} teams -> {args.out}")


if __name__ == "__main__":
    main()
