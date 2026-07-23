"""Time Dweller -- a tiny retro arcade shooter (pygame).

A player runs and guns against world.enemies that only move when the player
moves. This single module holds the constants, helpers, entity classes,
and the main loop. Run with `python dweller.py`.
"""

import os
import random
import sys

import pygame

# --- Logging ---
# Logging lives in time_dweller.log; re-exported here so dweller.py stays the
# import surface during the refactor (call sites use configure_logging(),
# _log_saves, _log_audio). The rich imports (Console, Text) are no longer
# needed directly in this file.
from time_dweller.log import (  # noqa: F401  (facade re-export)
  _log_audio, _log_saves, configure_logging, get_logger,
)

# --- Constants ---
# Constants live in time_dweller.config; re-exported here so dweller.py
# stays the import surface during the refactor (tests and call sites read
# them off this module). The logging constants (_LOG_*, _console) stay
# local until the log module is extracted.
from time_dweller.config import *  # noqa: F401,F403  (facade re-export)
from time_dweller.world import World  # noqa: F401  (facade re-export)


# --- Helper Functions ---
# Text rendering (draw_text, draw_text_menu_item) lives in
# time_dweller.rendering.text; re-exported here so dweller.py stays the import
# surface during the refactor.
from time_dweller.rendering.text import (  # noqa: F401  (facade re-export)
  draw_text, draw_text_menu_item,
)

  # --- Data Handling Functions ---
# Persistence (leaderboard + last-player name, atomic JSON writes) lives in
# time_dweller.persistence; re-exported here so dweller.py stays the import
# surface during the refactor.
from time_dweller.persistence import (  # noqa: F401  (facade re-export)
  _atomic_write_json, add_score_to_leaderboard, load_last_player_name,
  load_leaderboard, save_last_player_name, save_leaderboard,
)

    # --- Map Generation and Drawing ---
# Map generation/lookup/drawing lives in time_dweller.rendering.map; the HUD
# health bar in time_dweller.rendering.hud. Re-exported here so dweller.py
# stays the import surface during the refactor.
from time_dweller.rendering.hud import draw_health_bar  # noqa: F401  (facade)
from time_dweller.rendering.map import (  # noqa: F401  (facade re-export)
  draw_map_on_surface, generate_map_data, get_tile_biome,
)

    # --- Entity Classes ---
# The gameplay entities (Player, Enemy, Bullet, FireRatePowerUp, Explosion,
# PermanentSplatterMark, DustParticle, RippleParticle) live in
# time_dweller.entities; re-exported here so dweller.py stays the import
# surface during the refactor (tests and main() construct them off this
# module). Each class takes a `world` arg and reads shared state off it.
from time_dweller.entities import (  # noqa: F401  (facade re-export)
  Bullet, DustParticle, Enemy, Explosion, FireRatePowerUp,
  PermanentSplatterMark, Player, RippleParticle,
)
  # --- Game State FSM ---
# The finite-state machine (State base + Menu/GetName/Playing/Paused/GameOver
# and the FSMContext they share) lives in time_dweller.state; re-exported here
# so dweller.py stays the import surface during the refactor (tests and main()
# construct states off this module). main() is now a thin driver that owns the
# clock/dt/event pump and dispatches to the current state (commit 11b).
from time_dweller.state import (  # noqa: F401  (facade re-export)
  FSMContext, GameOverState, GetNameState, MenuState, PausedState, PlayingState,
  State,
)


def main():
  """Run the Time Dweller game: init, then drive the state FSM until it quits.

  Owns the pygame init, the screen, the clock/dt, the event pump, and
  ``display.flip()``; everything else (per-state event handling, update logic,
  drawing, and the UI locals that were ``main()`` locals) lives on the
  :mod:`time_dweller.state` FSM objects. The clock/dt/event pump move to
  ``engine.GameLoop`` at commit 12; until then this is the driver.
  """
  # --- Pygame Initialization ---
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
  world = World()

  # --- FSM Context ---
  # The cross-state shared state (world, player, leaderboard, player name,
  # running flag) rides a small FSMContext; per-state UI locals live on the
  # state objects. Built here until engine.py wires it at commit 12.
  ctx = FSMContext(world=world,
                   player=Player(world),
                   leaderboard=load_leaderboard(),
                   player_name=load_last_player_name())

  # --- Music ---
  try:
    if os.path.exists(MUSIC_FILE):
      pygame.mixer.music.load(MUSIC_FILE)
      _log_audio.info(f"Loaded music '{MUSIC_FILE}'.")
    else:
      _log_audio.warning(f"Music '{MUSIC_FILE}' not found; running silent.")
  except pygame.error as e:
    _log_audio.error(f"Could not load music: {e}")

  # --- Main Game Loop ---
  state: State = MenuState(ctx)
  state.on_enter(pygame.time.get_ticks())
  while ctx.running:
    dt = clock.tick(FPS) / 1000.0
    if dt == 0:
      dt = 1 / FPS
    world.dt = dt

    current_time_ms = pygame.time.get_ticks()
    mouse_pos = pygame.mouse.get_pos()

    state.begin_frame()

    # Event-driven transitions are applied immediately (before this frame's
    # update/draw), matching the legacy mid-loop game_state reassignment.
    for event in pygame.event.get():
      if event.type == pygame.QUIT:
        ctx.running = False
        continue
      nxt = state.handle_event(event, mouse_pos, current_time_ms)
      if nxt is not None:
        state = nxt
        state.on_enter(current_time_ms)

    # Logic-driven transitions (player death) are applied AFTER draw so the
    # death frame still renders the playing scene.
    pending = state.update(dt, current_time_ms, mouse_pos)
    state.draw(screen, mouse_pos, current_time_ms)
    if pending is not None:
      state = pending
      state.on_enter(current_time_ms)

    pygame.display.flip()

  save_last_player_name(ctx.player_name)
  pygame.quit()


if __name__ == "__main__":
  main()