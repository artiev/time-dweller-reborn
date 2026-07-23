"""Time Dweller -- a tiny retro arcade shooter (pygame).

A player runs and guns against world.enemies that only move when the player
moves. This module is now a thin facade: the game lives in the
``time_dweller`` package (engine / state / entities / rendering / config), and
this file just re-exports those names so the existing tests and ``python
dweller.py`` keep working during the refactor. It is deleted at the cutover
(commit 15). Run with `python dweller.py`, `python -m time_dweller`, or the
`time-dweller` console script.
"""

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
# so dweller.py stays the import surface during the refactor.
from time_dweller.state import (  # noqa: F401  (facade re-export)
  FSMContext, GameOverState, GetNameState, MenuState, PausedState, PlayingState,
  State,
)
  # --- Engine + Entry Point ---
# The game loop (clock/dt/event pump/state dispatch) lives in
# time_dweller.engine; the wiring/entry point (main) in time_dweller.main.
# Re-exported here so `python dweller.py` and `dweller.main` keep working
# until the cutover. main() is the real entry point, not a local definition.
from time_dweller.engine import GameLoop  # noqa: F401  (facade re-export)
from time_dweller.main import main  # noqa: F401  (facade re-export; entry point)


if __name__ == "__main__":
  main()