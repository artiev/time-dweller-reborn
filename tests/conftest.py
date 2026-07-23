"""Shared pytest fixtures for the time-dweller-reborn test suite.

dweller.py now guards its execution behind ``if __name__ == "__main__":`` (a
``main()`` function), so it can be imported without starting the game. The
``dweller`` fixture imports the real module, initialises pygame headless
(SDL dummy drivers), and sets up the runtime state that entity methods read:
the two remaining module globals (``current_game_map_data``,
``current_enemy_speed_factor``) and the ``World`` (``dt`` has migrated to
``world.dt``; the other two follow in commits 8-9). These are normally
assigned inside ``main()``.
"""

import os

# Must be set before pygame.init() so SDL runs headless.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pathlib
import sys

import pygame
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import dweller as _dweller  # safe: execution is guarded behind __main__


@pytest.fixture(scope="session")
def dweller():
  """The dweller module, with pygame initialised headless and the runtime
  globals that entity methods read as module globals injected."""
  pygame.init()
  pygame.display.set_mode((_dweller.SCREEN_WIDTH, _dweller.SCREEN_HEIGHT))
  _dweller.current_game_map_data = _dweller.generate_map_data()
  _dweller.current_enemy_speed_factor = 1.0
  # The World holds the per-frame/round state migrating out of the module
  # globals (commits 7-9). Entity constructors require a `world` arg, so the
  # suite builds one here. `dt` has migrated to `world.dt` (commit 7); the
  # map_data and enemy_speed_factor globals remain the source of truth for
  # now and the World mirrors them as they migrate.
  _dweller._world = _dweller.World()
  _dweller._world.dt = 1.0 / _dweller.FPS
  return _dweller


@pytest.fixture
def isolated_cwd(tmp_path, monkeypatch):
  """Run from a temp dir so leaderboard/last-player file I/O doesn't touch the
  real repo state files (which use cwd-relative paths)."""
  monkeypatch.chdir(tmp_path)
  return tmp_path