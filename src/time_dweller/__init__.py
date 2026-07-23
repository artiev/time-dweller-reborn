"""Time Dweller — a tiny retro arcade shooter (pygame-ce).

The game lives in this layered package (engine / state / entities / rendering
/ config / assets / persistence / log). This module re-exports the public API
so ``from time_dweller import World, Player, SCREEN_WIDTH, ...`` works; the
legacy single-file ``dweller.py`` facade was deleted at the cutover (commit
15). Run with ``python -m time_dweller`` or the ``time-dweller`` console
script. See ``agent/agent-architecture.md`` for the layout and
``agent/agent-history.md`` for the commit-by-commit progress.
"""

import pygame  # noqa: F401  (re-exported: tests/clients read time_dweller.pygame)

# Constants (screen, colours, tuning, biomes, file paths, game states) +
# Settings/Palette/CONFIG_FILE. ``import *`` is the pragmatic way to surface
# every constant without enumerating ~100 names; the helpers in config are
# underscore-aliased so only the real public names come through. They are
# accessible as ``time_dweller.SCREEN_WIDTH`` etc. at runtime; the explicit
# class/function re-exports below are declared in ``__all__`` so mypy's
# no_implicit_reexport treats them as public.
from time_dweller.config import *  # noqa: F403  (public-API re-export)
from time_dweller.engine import GameLoop
from time_dweller.entities import (
  Bullet,
  DustParticle,
  Enemy,
  Explosion,
  FireRatePowerUp,
  PermanentSplatterMark,
  Player,
  RippleParticle,
)
from time_dweller.persistence import (
  add_score_to_leaderboard,
  load_last_player_name,
  load_leaderboard,
  save_last_player_name,
  save_leaderboard,
)
from time_dweller.rendering.hud import draw_health_bar
from time_dweller.rendering.map import (
  draw_map_on_surface,
  generate_map_data,
  get_tile_biome,
)
from time_dweller.rendering.text import draw_text, draw_text_menu_item
from time_dweller.state import (
  FSMContext,
  GameOverState,
  GetNameState,
  MenuState,
  PausedState,
  PlayingState,
  State,
)
from time_dweller.world import World

__all__ = [
  "Bullet",
  "DustParticle",
  "Enemy",
  "Explosion",
  "FSMContext",
  "FireRatePowerUp",
  "GameLoop",
  "GameOverState",
  "GetNameState",
  "MenuState",
  "PausedState",
  "PermanentSplatterMark",
  "Player",
  "PlayingState",
  "RippleParticle",
  "State",
  "World",
  "add_score_to_leaderboard",
  "draw_health_bar",
  "draw_map_on_surface",
  "draw_text",
  "draw_text_menu_item",
  "generate_map_data",
  "get_tile_biome",
  "load_last_player_name",
  "load_leaderboard",
  "save_last_player_name",
  "save_leaderboard",
]

__version__ = "0.1.0"
