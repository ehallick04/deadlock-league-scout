"""Finding the games two league teams played against each other."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import head_to_head as h2h  # noqa: E402

A = {1, 2, 3, 4, 5, 6}
B = {11, 12, 13, 14, 15, 16}
C = {21, 22, 23, 24, 25, 26}
ROSTERS = {"Alpha": A, "Bravo": B, "Charlie": C}


def _side(ids):
    return [{"account_id": i, "hero": f"h{i}"} for i in ids]


def _match(mid, side1, side2, winner=None, start=1_800_000_000):
    return {"match_id": mid, "start_time": start, "winner": winner,
            "sides": {0: _side(side1), 1: _side(side2)}}


def test_full_rosters_on_opposite_sides_match():
    got = h2h.find_matches([_match(1, A, B, winner=0)], "Alpha", ROSTERS)
    assert [(r["match_id"], r["opponent"], r["won"]) for r in got] == [(1, "Bravo", True)]


def test_a_stand_in_on_each_side_still_matches():
    side1 = [1, 2, 3, 4, 5, 99]          # one stand-in
    side2 = [11, 12, 13, 14, 98, 97]     # two stand-ins
    got = h2h.find_matches([_match(1, side1, side2)], "Alpha", ROSTERS)
    assert len(got) == 1 and got[0]["team_count"] == 5 and got[0]["opponent_count"] == 4
    assert [p["on_roster"] for p in got[0]["opponent_lineup"]].count(False) == 2


def test_too_few_of_either_team_is_not_a_match():
    assert h2h.find_matches([_match(1, [1, 2, 3, 90, 91, 92], B)], "Alpha", ROSTERS) == []
    assert h2h.find_matches([_match(1, A, [11, 12, 13, 90, 91, 92])], "Alpha", ROSTERS) == []


def test_a_mixed_lobby_is_not_a_match():
    """Both teams in the lobby but split across sides: a pug, not a team game."""
    side1 = [1, 2, 3, 11, 12, 13]
    side2 = [4, 5, 6, 14, 15, 16]
    assert h2h.find_matches([_match(1, side1, side2)], "Alpha", ROSTERS) == []


def test_opponent_filter_and_any_opponent():
    games = [_match(1, A, B, start=100), _match(2, C, A, start=200)]
    assert [r["opponent"] for r in h2h.find_matches(games, "Alpha", ROSTERS)] == ["Charlie", "Bravo"]
    only_b = h2h.find_matches(games, "Alpha", ROSTERS, opponents=["Bravo"])
    assert [r["match_id"] for r in only_b] == [1]


def test_result_reads_from_the_teams_side():
    got = h2h.find_matches([_match(1, B, A, winner=0)], "Alpha", ROSTERS)
    assert got[0]["won"] is False


def test_min_each_is_respected():
    side1 = [1, 2, 3, 90, 91, 92]
    side2 = [11, 12, 13, 93, 94, 95]
    assert h2h.find_matches([_match(1, side1, side2)], "Alpha", ROSTERS, min_each=3)
    assert not h2h.find_matches([_match(1, side1, side2)], "Alpha", ROSTERS, min_each=4)


def test_start_time_as_text_or_unix():
    text = _match(1, A, B)
    text["start_time"] = "2026-11-22 02:07:32"
    got = h2h.find_matches([text, _match(2, A, B, start=1)], "Alpha", ROSTERS)
    assert got[0]["date"] == "2026-11-22 02:07" and got[0]["start_time"] > got[1]["start_time"]


def test_dedupe_keeps_one_row_per_game_from_either_side():
    games = [_match(1, A, B, winner=0, start=100)]
    rows = (h2h.find_matches(games, "Alpha", ROSTERS)
            + h2h.find_matches(games, "Bravo", ROSTERS))
    out = h2h.dedupe(rows)
    assert len(out) == 1
    g = out[0]
    assert (g["team_a"], g["team_b"], g["winner"]) == ("Alpha", "Bravo", "Alpha")
    assert g["team_a_on_side"] == 6 and g["team_b_on_side"] == 6


def test_dedupe_flips_lineups_with_the_names():
    games = [_match(1, B, A, winner=1)]
    out = h2h.dedupe(h2h.find_matches(games, "Bravo", ROSTERS))
    assert out[0]["team_a"] == "Alpha" and out[0]["winner"] == "Alpha"
    assert out[0]["team_a_heroes"].startswith("1: h1")


def _teams():
    return {t: {"players": {str(i): i for i in ids}, "division": "D"} for t, ids in ROSTERS.items()}


def test_scan_finds_each_game_once(monkeypatch):
    games = [_match(1, A, B, winner=0, start=100), _match(2, C, A, start=200)]
    calls = []

    def fake(ids, days, mode, limit, since=None, until=None):
        calls.append(set(ids))
        return [g for g in games if any(p["account_id"] in ids
                                        for s in g["sides"].values() for p in s)]

    monkeypatch.setattr(h2h, "_fetch", fake)
    out = h2h.scan(_teams(), batch=2, pause=0)
    assert [g["match_id"] for g in out] == [2, 1]
    assert len(calls) == 2


def test_scan_splits_a_batch_that_comes_back_full(monkeypatch):
    games = [_match(1, A, B), _match(2, A, C)]
    sizes = []

    def fake(ids, days, mode, limit, since=None, until=None):
        sizes.append(len(ids))
        got = [g for g in games if any(p["account_id"] in ids
                                       for s in g["sides"].values() for p in s)]
        return got[:limit]

    monkeypatch.setattr(h2h, "_fetch", fake)
    out = h2h.scan(_teams(), batch=3, limit=2, pause=0)
    assert sorted(g["match_id"] for g in out) == [1, 2]
    assert sizes[0] == 18 and len(sizes) > 1


def test_same_division_flag():
    teams = {"Alpha": {"division": "D1"}, "Bravo": {"division": "D1"}, "Charlie": {"division": "D2"}}
    games = [_match(1, A, B), _match(2, A, C)]
    out = {g["match_id"]: g["same_division"] for g in h2h.dedupe(h2h.find_matches(games, "Alpha", ROSTERS), teams)}
    assert out == {1: True, 2: False}
    assert h2h.dedupe(h2h.find_matches(games, "Alpha", ROSTERS))[0]["same_division"] is False


def test_scan_passes_the_date_window_through(monkeypatch):
    seen = []

    def fake(ids, days, mode, limit, since=None, until=None):
        seen.append((since, until))
        return []

    monkeypatch.setattr(h2h, "_fetch", fake)
    h2h.scan(_teams(), batch=10, pause=0, since=100, until=200)
    assert seen == [(100, 200)]


# ------------------------------------------------------------------ sets

H = 3600


T0 = 1_800_000_000


def _g(mid, a, b, winner, t, div="D"):
    a, b = sorted([a, b])
    return {"match_id": mid, "team_a": a, "team_b": b, "winner": winner, "start_time": T0 + t,
            "date_utc": "", "division_a": div, "division_b": div, "same_division": True}


def test_back_to_back_games_are_one_set_and_most_wins_takes_it():
    games = [_g(1, "Alpha", "Bravo", "Alpha", 0), _g(2, "Alpha", "Bravo", "Bravo", H),
             _g(3, "Alpha", "Bravo", "Alpha", 2 * H)]
    sets = h2h.group_sets(games)
    assert len(sets) == 1
    s = sets[0]
    assert (s["games"], s["score"], s["winner"], s["match_ids"]) == (3, "2-1", "Alpha", [1, 2, 3])


def test_a_set_can_cross_midnight_utc():
    late = 86400 - T0 % 86400 - H // 2   # 23:30 UTC, relative to T0
    games = [_g(1, "Alpha", "Bravo", "Alpha", late), _g(2, "Alpha", "Bravo", "Alpha", late + H)]
    assert len(h2h.group_sets(games)) == 1


def test_a_long_gap_starts_a_new_set():
    games = [_g(1, "Alpha", "Bravo", "Alpha", 0), _g(2, "Alpha", "Bravo", "Bravo", 6 * H)]
    assert [s["games"] for s in h2h.group_sets(games)] == [1, 1]


def test_a_game_against_someone_else_in_between_splits_the_set():
    games = [_g(1, "Alpha", "Bravo", "Alpha", 0), _g(2, "Alpha", "Charlie", "Alpha", H // 2),
             _g(3, "Alpha", "Bravo", "Bravo", H)]
    sets = h2h.group_sets(games)
    assert sorted(s["games"] for s in sets) == [1, 1, 1]


def test_the_opponent_playing_someone_else_in_between_also_splits():
    games = [_g(1, "Alpha", "Bravo", "Alpha", 0), _g(2, "Bravo", "Charlie", "Bravo", H // 2),
             _g(3, "Alpha", "Bravo", "Alpha", H)]
    assert sorted(s["games"] for s in h2h.group_sets(games) if "Alpha" in (s["team_a"], s["team_b"])) == [1, 1]


def test_equal_wins_is_a_draw():
    games = [_g(1, "Alpha", "Bravo", "Alpha", 0), _g(2, "Alpha", "Bravo", "Bravo", H)]
    s = h2h.group_sets(games)[0]
    assert s["winner"] == "" and s["score"] == "1-1"


def test_team_view_reads_from_the_teams_side():
    games = [_g(1, "Alpha", "Bravo", "Bravo", 0), _g(2, "Alpha", "Bravo", "Bravo", H),
             _g(3, "Alpha", "Bravo", "Alpha", 2 * H)]
    row = h2h.team_view(h2h.group_sets(games), "Bravo")[0]
    assert (row["opponent"], row["team_score"], row["result"]) == ("Alpha", "2-1", "W")
    row = h2h.team_view(h2h.group_sets(games), "Alpha")[0]
    assert (row["team_score"], row["result"]) == ("1-2", "L")


def test_a_best_of_7_longer_than_the_gap_stays_one_set():
    games = [_g(i, "Alpha", "Bravo", "Alpha" if i % 2 else "Bravo", int(i * 1.2 * H)) for i in range(7)]
    s = h2h.group_sets(games)
    assert len(s) == 1 and s[0]["games"] == 7 and s[0]["score"] == "3-4"


def test_hero_pool_counts_a_teams_picks_and_record():
    games = h2h.dedupe(h2h.find_matches(
        [_match(1, A, B, winner=0, start=T0), _match(2, B, A, winner=0, start=T0 + H)],
        "Alpha", ROSTERS))
    pool = {h["hero"]: h for h in h2h.hero_pool(games, "Alpha")}
    assert set(pool) == {f"h{i}" for i in A}
    assert (pool["h1"]["games"], pool["h1"]["wins"], pool["h1"]["losses"]) == (2, 1, 1)
    assert pool["h1"]["players"] == {"1": 2}
    everyone = h2h.hero_pool(games)
    assert sum(h["games"] for h in everyone) == 24 and len(everyone) == 12


def test_player_heroes_puts_stand_ins_last():
    side1 = [1, 2, 3, 4, 5, 99]
    games = h2h.dedupe(h2h.find_matches([_match(1, side1, B, winner=1, start=T0)], "Alpha", ROSTERS))
    rows = h2h.player_heroes(games, "Alpha")
    assert len(rows) == 6 and rows[-1]["player"] == "99" and rows[-1]["stand_in"]
    assert all(r["losses"] == 1 and r["wins"] == 0 for r in rows)
    assert h2h.who(h2h.hero_pool(games, "Alpha")[0]["players"]) == "1 (1)"
