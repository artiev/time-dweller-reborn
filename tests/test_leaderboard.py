"""Tests for the leaderboard + last-player-name persistence helpers.

These exercise the real ``load_*``/``save_*``/``add_score_to_leaderboard``
functions from dweller.py (via the ``dweller`` fixture) against a temp cwd so
the real repo state files are never touched.
"""

import json


def test_load_leaderboard_missing_file_returns_empty(dweller, isolated_cwd):
  load = dweller["load_leaderboard"]
  assert load() == []


def test_save_then_load_roundtrip(dweller, isolated_cwd):
  load, save = dweller["load_leaderboard"], dweller["save_leaderboard"]
  data = [{"name": "ada", "score": 120}, {"name": "bob", "score": 90}]
  save(data)
  assert load() == data


def test_save_writes_valid_json(dweller, isolated_cwd):
  save = dweller["save_leaderboard"]
  save([{"name": "ada", "score": 120}])
  with open(dweller["LEADERBOARD_FILE"]) as f:
    assert json.load(f) == [{"name": "ada", "score": 120}]


def test_load_leaderboard_tolerates_corrupt_file(dweller, isolated_cwd):
  load = dweller["load_leaderboard"]
  with open(dweller["LEADERBOARD_FILE"], "w") as f:
    f.write("{not valid json")
  assert load() == []


def test_add_score_sorts_descending(dweller):
  add = dweller["add_score_to_leaderboard"]
  board = []
  add("a", 10, board)
  add("b", 50, board)
  add("c", 30, board)
  assert [e["score"] for e in board] == [50, 30, 10]
  assert [e["name"] for e in board] == ["b", "c", "a"]


def test_add_score_returns_top_5_slice(dweller):
  add = dweller["add_score_to_leaderboard"]
  board = []
  for i in range(8):
    top = add(f"p{i}", i * 10, board)
  # The input list is sorted in place and grows; the RETURN is the top-5 slice.
  # (The call site reassigns ``leaderboard = add_score_to_leaderboard(...)`` so
  # the cap takes effect there, not by mutating the input.)
  assert len(board) == 8
  assert [e["score"] for e in board] == [70, 60, 50, 40, 30, 20, 10, 0]
  assert len(top) == 5
  assert [e["score"] for e in top] == [70, 60, 50, 40, 30]


def test_add_score_drops_low_score_from_returned_top_5(dweller):
  add = dweller["add_score_to_leaderboard"]
  board = [{"name": "x", "score": 100}, {"name": "y", "score": 90},
           {"name": "z", "score": 80}, {"name": "w", "score": 70},
           {"name": "v", "score": 60}]
  top = add("low", 5, board)
  assert len(top) == 5
  assert all(e["name"] != "low" for e in top)
  assert top[-1]["score"] == 60
  # The input list keeps the low entry (in-place append), sorted descending.
  assert len(board) == 6
  assert board[0]["score"] == 100


def test_load_last_player_name_missing_returns_empty(dweller, isolated_cwd):
  assert dweller["load_last_player_name"]() == ""


def test_save_then_load_last_player_name(dweller, isolated_cwd):
  save, load = dweller["save_last_player_name"], dweller["load_last_player_name"]
  save("rocket")
  assert load() == "rocket"


def test_save_last_player_name_writes_expected_shape(dweller, isolated_cwd):
  save = dweller["save_last_player_name"]
  save("rocket")
  with open(dweller["LAST_PLAYER_FILE"]) as f:
    assert json.load(f) == {"last_name": "rocket"}