"""Shared pytest fixtures for the time-dweller-reborn test suite.

`dweller.py` is a single-file script with no `__main__` guard: importing it
runs `pygame.init()` and the main loop at module level, which would block the
test process. Rather than refactor the canonical source (those discrepancies
are flagged in agent/agent-architecture.md for separate commits), the
``dweller`` fixture below execs the *head* of the file — everything before the
``pygame.init()`` line — into a namespace. That captures the real constants,
helper functions, and entity classes (the actual code under test, not copies),
without starting the game. A couple of module globals that the script sets
*after* ``pygame.init()`` (``current_game_map_data``,
``current_enemy_speed_factor``) are referenced by class methods, so the fixture
injects them.

pygame is initialised headless here (SDL dummy drivers) so sprite/surface
code works without a display or audio device.
"""

import os

# Must be set before pygame.init() so SDL runs headless.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pathlib

import pygame
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DWELLER_PY = ROOT / "dweller.py"


def _split_head(src: str) -> str:
  """Return the source up to (not including) the pygame execution section.

  Anchored on the ``# --- Pygame Initialization ---`` divider (the start of the
  module-level execution: configure_logging + pygame.init + the main loop). The
  execution code runs the game, so we stop just before it and keep only the
  definitions. dweller.py has no ``__main__`` guard yet (flagged discrepancy
  #6); once it does, this exec-head hack is replaced by a direct import.
  """
  lines = src.splitlines(keepends=True)
  for idx, line in enumerate(lines):
    if line.strip() == "# --- Pygame Initialization ---":
      return "".join(lines[:idx])
  raise RuntimeError("could not find '# --- Pygame Initialization ---' divider in dweller.py")


_HEAD = _split_head(DWELLER_PY.read_text())


@pytest.fixture(scope="session")
def dweller():
  """Namespace of dweller.py's definitions (constants + helpers + classes),
  with pygame initialised headless and the post-init globals injected."""
  ns = {"__name__": "dweller", "__file__": str(DWELLER_PY)}
  exec(compile(_HEAD, str(DWELLER_PY), "exec"), ns)
  # These two are normally assigned after pygame.init() in the script body;
  # class methods reference them, so provide them for unit tests.
  ns["current_game_map_data"] = ns["generate_map_data"]()
  ns["current_enemy_speed_factor"] = 1.0
  # Headless pygame so surface/sprite code works without a display.
  pygame.init()
  pygame.display.set_mode((ns["SCREEN_WIDTH"], ns["SCREEN_HEIGHT"]))
  return ns


@pytest.fixture
def isolated_cwd(tmp_path, monkeypatch):
  """Run from a temp dir so leaderboard/last-player file I/O doesn't touch the
  real repo state files (which use cwd-relative paths)."""
  monkeypatch.chdir(tmp_path)
  return tmp_path