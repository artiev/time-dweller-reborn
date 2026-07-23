"""Wires the game together and boots it.

Builds the pygame display, the :class:`time_dweller.world.World`, the
:class:`time_dweller.state.FSMContext`, loads the music, and hands them to a
:class:`time_dweller.engine.GameLoop` starting in :class:`MenuState`. This is
the console-script and ``python -m time_dweller`` entry point; the legacy
``dweller.py`` re-exports :func:`main` until the cutover (commit 15).
"""

from __future__ import annotations

import os
import sys

import pygame

from time_dweller.config import (
  CONFIG_FILE,
  GAME_TITLE,
  MUSIC_FILE,
  SCREEN_HEIGHT,
  SCREEN_WIDTH,
  Settings,
)
from time_dweller.engine import GameLoop
from time_dweller.entities import Player
from time_dweller.log import _log_audio, configure_logging
from time_dweller.persistence import (
  load_last_player_name,
  load_leaderboard,
  save_last_player_name,
)
from time_dweller.state import FSMContext, MenuState
from time_dweller.world import World


def main() -> None:
  """Initialise pygame, wire the world/context/music, and run the game loop."""
  configure_logging()
  try:
    pygame.init()
    pygame.mixer.init()
  except pygame.error as e:
    # Preflight failure: a required subsystem won't start. Surface the reason
    # to the developer on stderr and exit non-zero (behaviour section 5).
    print(f"Fatal: pygame initialization failed: {e}", file=sys.stderr)
    sys.exit(1)
  screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
  pygame.display.set_caption(GAME_TITLE)
  clock = pygame.time.Clock()
  # Load the user-editable runtime settings from a cwd-relative config.toml;
  # Settings.load falls back to the dataclass defaults when the file is missing
  # (e.g. in a clean cwd / the smoke boot) or unparseable. Held on the World
  # keystone; entities still read the raw constants for now (staged wiring).
  world = World(settings=Settings.load(CONFIG_FILE))

  # The cross-state shared state (world, player, leaderboard, player name)
  # rides FSMContext; per-state UI locals live on the state objects.
  ctx = FSMContext(world=world,
                   player=Player(world),
                   leaderboard=load_leaderboard(),
                   player_name=load_last_player_name())

  # Music: load once at startup; MenuState.draw starts playback (with a
  # get_busy() guard so returning to menu doesn't restart the track).
  try:
    if os.path.exists(MUSIC_FILE):
      pygame.mixer.music.load(MUSIC_FILE)
      _log_audio.info(f"Loaded music '{MUSIC_FILE}'.")
    else:
      _log_audio.warning(f"Music '{MUSIC_FILE}' not found; running silent.")
  except pygame.error as e:
    _log_audio.error(f"Could not load music: {e}")

  GameLoop(ctx, screen, clock, MenuState(ctx)).run()

  save_last_player_name(ctx.player_name)
  pygame.quit()
