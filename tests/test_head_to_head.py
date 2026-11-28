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
