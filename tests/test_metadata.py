"""Reading match metadata: the two encodings in docs/API_REFERENCE.md, nothing else."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import deadlock as d  # noqa: E402

START = "2026-11-28 03:21:34"
START_S = 1795836094


def _batch_match(mid=7, winner="Team1"):
    """Shaped like /v1/matches/metadata: strings for sides, results and time."""
    players = [{"account_id": a, "hero_id": a, "team": "Team0" if a < 10 else "Team1",
                "player_match_outcome": ("Win" if (a < 10) == (winner == "Team0") else "Loss"),
                "items": [{"item_id": 100 + a, "game_time_s": 60, "sold_time_s": 0},
                          {"item_id": 200 + a, "game_time_s": 600, "sold_time_s": 900}]}
               for a in (1, 2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16)]
    return {"match_id": mid, "start_time": START, "duration_s": 1800,
            "winning_team": winner, "match_outcome": "TeamWin",
            "match_mode": "PrivateLobby", "game_mode": "Normal", "players": players}


def _int_match(mid=7, winner="Team1"):
    """The same match as /v1/matches/{id}/metadata or deadlock-server sends it."""
    m = _batch_match(mid, winner)
    for p in m["players"]:
        p["team"] = d.SIDES[p["team"]]
        p["player_match_outcome"] = {"Win": 1, "Loss": 2}[p["player_match_outcome"]]
    m.update(start_time=START_S, winning_team=d.SIDES[winner], match_outcome=0,
             match_mode=2, game_mode=1)
    return m


def test_sides_read_the_same_in_both_encodings():
    assert [d.side_of(v) for v in ("Team0", "Team1", 0, 1, None)] == [0, 1, 0, 1, None]


@pytest.mark.parametrize("value", ["Spectator", "team0", 2, 1.0, [1]])
def test_an_unknown_side_raises_rather_than_guessing(value):
    with pytest.raises(d.UnexpectedResponse):
        d.side_of(value)


def test_player_results():
    got = [d.player_won({"player_match_outcome": v})
           for v in ("Win", "Loss", 1, 2, "NotScored", "Penalized", "PenalizedParty", 0, 3, None)]
    assert got == [True, False, True, False, None, None, None, None, None, None]


def test_winner_and_start_agree_across_encodings():
    for winner in ("Team0", "Team1"):
        batch, ints = _batch_match(winner=winner), _int_match(winner=winner)
        assert d.winning_side(batch) == d.winning_side(ints) == d.SIDES[winner]
    assert d.start_epoch(START) == d.start_epoch(START_S) == START_S
    assert d.start_epoch(None) is None


def test_the_per_match_endpoint_wraps_the_match():
    wrapped = {"match_info": _int_match(), "hero_build_ids": {}, "banned_hero_ids": []}
    assert d.winning_side(wrapped) == 1
    assert len(d.match_players(wrapped)) == 12


def test_not_a_match_raises():
    for bad in ({"status": 404, "error": "No matches found"}, [], None):
        with pytest.raises(d.UnexpectedResponse):
            d.match_body(bad)


def test_purchases_need_an_item_and_a_time():
    player = {"items": [{"item_id": 1, "game_time_s": 60, "sold_time_s": 0},
                        {"item_id": 2, "game_time_s": 90, "sold_time_s": 400},
                        {"item_id": 3},
                        {"game_time_s": 5}]}
    assert d.purchases(player) == [(1, 60, None), (2, 90, 400)]
    assert d.purchases({}) == []


def test_lineups_are_the_same_from_either_encoding(monkeypatch):
    got = []
    for raw in ([_batch_match(1), _batch_match(2, "Team0")], [_int_match(1), _int_match(2, "Team0")]):
        monkeypatch.setattr(d, "bulk_match_metadata", lambda *a, _r=raw, **k: _r)
        # match_mode / game_mode pass through as sent; nothing reads their values
        got.append([{k: v for k, v in m.items() if not k.endswith("_mode")}
                    for m in d.bulk_lineups(names={})])
    assert got[0] == got[1]
    assert [m["winner"] for m in got[0]] == [1, 0]
    assert got[0][0]["start_time"] == START_S
    assert sorted(got[0][0]["sides"]) == [0, 1]


def test_store_rows_carry_unix_seconds():
    # the store's start_time column is INTEGER and filtered with >=; a date
    # string there would sort above every number and pass any filter
    rows = d.bulk_matches([_batch_match()])
    assert rows[0]["start_time"] == START_S
    assert rows[0]["winning_team"] == 1
    assert {p["won"] for p in rows[0]["players"] if p["team"] == 1} == {True}


def test_build_rows_are_the_same_from_either_encoding():
    a = d.bulk_build_rows([_batch_match()], names={}, hero_lookup={}, ability_ids=set())
    b = d.bulk_build_rows([_int_match()], names={}, hero_lookup={}, ability_ids=set())
    assert a == b and len(a) == 24
    assert {r["sold_s"] for r in a} == {None, 900}
    assert {r["won"] for r in a if r["account_id"] == 11} == {True}


def test_participants_can_also_return_times(monkeypatch):
    monkeypatch.setattr(d, "get_json", lambda path, **k: {"match_info": _int_match(5)})
    monkeypatch.setattr(d.time, "sleep", lambda s: None)
    info = {}
    got = d.match_participants([5], info=info)
    assert got[5][11] == {"hero_id": 11, "team": 1}
    assert info == {5: {"start_time": START_S, "duration_s": 1800}}


def test_analytics_must_be_a_list():
    with pytest.raises(d.UnexpectedResponse):
        d.buy_rows({"error": "x"}, names={})
    rows = d.buy_rows([{"item_id": 1, "matches": 4, "wins": 3, "avg_buy_time_s": 90}], names={})
    assert rows[0]["win_rate"] == 75.0 and rows[0]["buy_time"] == "1:30"


def test_flow_adjusted_win_rate_is_a_fraction():
    raw = {"summary": {"matches": 10},
           "nodes": [{"item_id": 1, "column": 0, "matches": 5, "wins": 2, "adjusted_win_rate": 0.5}],
           "edges": [{"from_item_id": 1, "to_item_id": 2, "from_column": 0, "matches": 4, "wins": 1}]}
    row = d.flow_rows(raw, names={})[0]
    assert (row["pick_rate"], row["win_rate"], row["adj_win_rate"]) == (50.0, 40.0, 50.0)
    assert d.flow_edges(raw, names={})[0]["win_rate"] == 25.0
