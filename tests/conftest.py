"""Shared pytest fixtures for the time-dweller-reborn test suite.

The ``td`` fixture imports the real ``time_dweller`` package, initialises pygame
headless (SDL dummy drivers), and builds the ``World`` that entity methods read
their shared state from (``dt``, ``enemy_speed_factor``, ``map_data`` all
migrated off the module globals in commits 7-9). These are normally assigned
inside ``main()``.

Post-cutover (commit 15) the suite points at ``time_dweller`` directly; the
legacy ``dweller.py`` facade is gone. The fixture stashes the world on
``time_dweller._world`` (a test seam) so tests can read ``td._world`` -- the
same pattern the pre-cutover suite used on the dweller module.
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

import time_dweller as _td  # noqa: E402  (sys.path above must precede this import)


@pytest.fixture(scope="session")
def td():
  """The time_dweller package, with pygame initialised headless and the runtime
  world that entity methods read injected onto ``time_dweller._world``."""
  pygame.init()
  pygame.display.set_mode((_td.SCREEN_WIDTH, _td.SCREEN_HEIGHT))
  # The World holds the per-frame/round state that entity methods read (dt,
  # enemy_speed_factor, map_data -- all migrated off the module globals in
  # commits 7-9). Entity constructors require a `world` arg, so the suite
  # builds one here and seeds the round-start fields.
  _td._world = _td.World()
  _td._world.dt = 1.0 / _td.FPS
  _td._world.enemy_speed_factor = 1.0
  _td._world.map_data = _td.generate_map_data()
  return _td


@pytest.fixture
def isolated_cwd(tmp_path, monkeypatch):
  """Run from a temp dir so leaderboard/last-player file I/O doesn't touch the
  real repo state files (which use cwd-relative paths)."""
  monkeypatch.chdir(tmp_path)
  return tmp_path
