"""Leaderboard and last-player-name persistence for Time Dweller.

JSON files written atomically (write-temp + :func:`os.replace`) so a crash
mid-write never leaves a truncated file on disk. Corrupt or missing files
degrade gracefully: the loaders return empty defaults instead of raising.
Paths come from :mod:`time_dweller.config`; save failures are logged via the
``saves`` feature logger from :mod:`time_dweller.log`.
"""

import contextlib
import json
import os
from typing import Any, cast

from time_dweller.config import LAST_PLAYER_FILE, LEADERBOARD_FILE
from time_dweller.log import _log_saves

# A single leaderboard row: {"name": str, "score": int}.
ScoreEntry = dict[str, Any]


def _atomic_write_json(path: str, data: Any) -> None:
  """Write ``data`` as JSON to ``path`` atomically (temp file + os.replace)."""
  tmp = path + ".tmp"
  try:
    with open(tmp, "w") as f:
      json.dump(data, f, indent=4)
    os.replace(tmp, path)
  except OSError:
    if os.path.exists(tmp):
      with contextlib.suppress(OSError):
        os.remove(tmp)
    raise


def load_leaderboard() -> list[ScoreEntry]:
  """Load and return the saved leaderboard list, or [] if missing or corrupt."""
  if not os.path.exists(LEADERBOARD_FILE):
    return []
  try:
    with open(LEADERBOARD_FILE) as f:
      return cast(list[ScoreEntry], json.load(f))
  except (OSError, json.JSONDecodeError, ValueError):
    return []


def save_leaderboard(leaderboard_data: list[ScoreEntry]) -> None:
  """Persist the leaderboard list to disk atomically."""
  try:
    _atomic_write_json(LEADERBOARD_FILE, leaderboard_data)
  except OSError:
    _log_saves.error("Could not save leaderboard.")


def add_score_to_leaderboard(name: str, score: int,
                             leaderboard_data: list[ScoreEntry]) -> list[ScoreEntry]:
  """Append a score, sort descending, and return the top five."""
  leaderboard_data.append({"name": name, "score": score})
  leaderboard_data.sort(key=lambda item: item["score"], reverse=True)
  return leaderboard_data[:5]


def load_last_player_name() -> str:
  """Return the last player name, or "" if missing or corrupt."""
  if not os.path.exists(LAST_PLAYER_FILE):
    return ""
  try:
    with open(LAST_PLAYER_FILE) as f:
      data = cast(dict[str, Any], json.load(f))
      return str(data.get("last_name", ""))
  except (OSError, json.JSONDecodeError, ValueError):
    return ""


def save_last_player_name(name: str) -> None:
  """Persist the last player name to disk atomically."""
  try:
    _atomic_write_json(LAST_PLAYER_FILE, {"last_name": name})
  except OSError:
    _log_saves.error("Could not save last player name.")
