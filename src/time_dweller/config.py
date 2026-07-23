"""Game constants for Time Dweller.

Raw module-level constants (screen, colours, gameplay tuning, biomes, UI,
files, game states). These are the single source of truth; the top-level
``time_dweller`` package re-exports them, and the tuning subset is wrapped into
typed ``Settings``/``Palette`` dataclasses (commit 6/13) loaded from TOML.
"""

# Underscore-aliased so `from time_dweller.config import *` (the package
# re-export in time_dweller/__init__.py) only surfaces the constants +
# Settings/Palette, not these helpers.
from __future__ import annotations

import dataclasses as _dataclasses
import tomllib as _tomllib
from dataclasses import MISSING as _MISSING
from dataclasses import dataclass as _dataclass
from dataclasses import field as _field
from typing import Any as _Any
from typing import TypeVar as _TypeVar
from typing import cast as _cast

# Screen and game settings
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60
GAME_TITLE = "Time Dweller"

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
DARK_RED = (139, 0, 0)  # health bar background and permanent splatters
ORANGE = (255, 165, 0)  # 2HP enemies
YELLOW = (255, 255, 0)  # 1HP enemies, bullets, and aim lines
GREEN = (0, 255, 0)
DARK_GREEN = (0, 100, 0)  # power-up circle
BLUE = (0, 0, 255)  # player color
LIGHT_BLUE = (173, 216, 230)  # UI text color
GRAY = (128, 128, 128)
SAND_DUST_COLOR = (200, 170, 130, 150)  # tan with alpha for dust
WATER_RIPPLE_COLOR = (150, 180, 255, 100)  # light blue with alpha for ripples

# Player settings
PLAYER_RADIUS = 10
PLAYER_ORIGINAL_SPEED = 7
PLAYER_MAX_HEALTH = 5
INITIAL_PLAYER_SHOTS_PER_SECOND = 5.0
PLAYER_BASE_BULLET_SPREAD_DEGREES = 5.0
PLAYER_SPREAD_INCREASE_PER_BOOST = 1.0
PLAYER_AIM_LINE_LENGTH = 150
PLAYER_AIM_LINE_DOTS = 15

# Enemy settings
ENEMY_RADIUS = 8
ENEMY_ORIGINAL_SPEED = 1.5
INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES = 120
MAX_ENEMIES = 15
ENEMY_MIN_HEALTH = 1
ENEMY_MAX_HEALTH = 3
ENEMY_SPAWN_RATE_INCREASE_PER_SECOND = 0.01
ENEMY_SPEED_INCREASE_PER_BOOST = 0.07  # 7% increase

# Bullet settings
BULLET_RADIUS = 5
BULLET_SPEED = 15

# Power-up settings (fire rate boost)
POWERUP_FIRE_RATE_BOOST_AMOUNT = 0.85
POWERUP_LIFESPAN_MS = 6000
POWERUP_BLINK_START_OFFSET_MS = 1000
POWERUP_BLINK_INTERVAL_MS = 200
POWERUP_SPAWN_MIN_INTERVAL_MS = 5000
POWERUP_SPAWN_MAX_INTERVAL_MS = 15000
POWERUP_ICON_RADIUS = 10
POWERUP_GLOW_COLOR = (*YELLOW, 70)  # yellow with transparency for glow
POWERUP_GLOW_PULSE_FREQUENCY_HZ = 0.75  # full pulses per second
POWERUP_GLOW_MAX_EXTRA_RADIUS = 4  # max pixels glow expands beyond icon

# Explosion settings
EXPLOSION_DURATION_FRAMES = 20
EXPLOSION_MAX_RADIUS = 30

# Permanent blood splatter settings
PERMANENT_SPLATTER_COUNT = 10
PERMANENT_SPLATTER_MIN_SIZE = 1
PERMANENT_SPLATTER_MAX_SIZE = 3
PERMANENT_SPLATTER_MAX_OFFSET_RADIUS = ENEMY_RADIUS * 3.5
PERMANENT_SPLATTER_WATER_LIFESPAN_MS = 500  # lifespan on water

# Biome interaction particle settings
DUST_PARTICLE_COUNT_PER_STEP = 2
DUST_PARTICLE_LIFESPAN_MS = 300
DUST_PARTICLE_SPEED_MAX = 1.0
DUST_PARTICLE_SIZE = 2

RIPPLE_PARTICLE_COUNT_PER_STEP = 1
RIPPLE_PARTICLE_LIFESPAN_MS = 600
RIPPLE_EXPAND_SPEED = 0.3
RIPPLE_MAX_RADIUS = 15
RIPPLE_INITIAL_ALPHA = 100

# File paths for persistent data
LEADERBOARD_FILE = "time_dweller_leaderboard.json"
LAST_PLAYER_FILE = "time_dweller_last_player.json"
MUSIC_FILE = "your_8bit_music.ogg"

# Game states
STATE_MENU = "menu"
STATE_GET_NAME = "get_name"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_PAUSED = "paused"

# Map and biome constants
TILE_SIZE = 40
MAP_WIDTH_TILES = SCREEN_WIDTH // TILE_SIZE
MAP_HEIGHT_TILES = SCREEN_HEIGHT // TILE_SIZE
BIOME_GRASSLAND = 0
BIOME_SAND = 1
BIOME_WATER = 2
BIOME_COLORS = {
  BIOME_GRASSLAND: (50, 150, 50),
  BIOME_SAND: (210, 180, 140),
  BIOME_WATER: (100, 149, 237),
}
BIOME_SPEED_MODIFIERS = {
  BIOME_GRASSLAND: 1.0,
  BIOME_SAND: 0.75,
  BIOME_WATER: 0.5,
}
# Texture/detail colors for biomes (static visual details)
GRASS_DETAIL_COLOR = (40, 120, 40)
SAND_DETAIL_COLOR = (190, 160, 120)
WATER_DETAIL_COLOR = (120, 169, 255, 100)  # with alpha for blending

# Health bar constants
UI_PLAYER_HEALTH_BAR_X = 10
UI_PLAYER_HEALTH_BAR_Y = 10
UI_PLAYER_HEALTH_BAR_WIDTH = 150
UI_PLAYER_HEALTH_BAR_HEIGHT = 20
UI_PLAYER_HEALTH_TEXT_SIZE = 16
ENEMY_HP_BAR_ACTUAL_HEIGHT = 7
HP_BAR_PADDING_ABOVE_SPRITE = 3

# Menu settings
MENU_ITEM_FONT_SIZE = 40
MENU_ITEM_SPACING = 60
MENU_TEXT_COLOR = WHITE
MENU_HIGHLIGHT_COLOR = GREEN
MENU_BACKGROUND_ALPHA = 128

# ---------------------------------------------------------------------------
# Typed, TOML-loadable wrappers around the tuning + palette (commit 13).
# ---------------------------------------------------------------------------
# The raw constants above remain the single source of truth during the
# refactor: every module still reads them off `time_dweller.config`. Settings
# and Palette wrap the user-tunable subset as typed dataclasses loaded from a
# cwd-relative config.toml via tomllib; `Settings.load` falls back to the
# dataclass defaults when the file is missing or unparseable. main() loads
# Settings into `world.settings` (the keystone holds it, per the architecture
# target), but entities still read the raw constants for now -- wiring them to
# consume `world.settings` is a follow-up, so edits to config.toml do not yet
# affect gameplay.

CONFIG_FILE = "config.toml"


def _field_default(f: _dataclasses.Field[_Any]) -> _Any:
  """The default value for a dataclass field (plain default or factory result)."""
  if f.default is not _MISSING:
    return f.default
  if f.default_factory is not _MISSING:
    return f.default_factory()
  return None


def _coerce(default: _Any, value: _Any) -> _Any:
  """Coerce a TOML-decoded value to the field's type when needed.

  TOML arrays decode as lists, but the colour fields are tuples -- flip lists
  back to tuples when the default is a tuple."""
  if isinstance(default, tuple) and isinstance(value, list):
    return tuple(value)
  return value


_T = _TypeVar("_T", bound="_TomlDataclass")


@_dataclass
class _TomlDataclass:
  """Mixin adding dict (de)serialisation to a flat (or single-nested) dataclass.

  ``to_dict`` deep-copies via :func:`dataclasses.asdict` (tuples preserved).
  ``from_dict`` falls back to each field's default for missing keys (so a
  partial file only overrides the keys it lists) and recurses into nested
  dataclass fields (e.g. ``Settings.palette``) via that type's ``from_dict``.
  """

  def to_dict(self) -> dict[str, _Any]:
    return _dataclasses.asdict(self)

  @classmethod
  def from_dict(cls: type[_T], data: dict[str, _Any] | None) -> _T:
    data = data or {}
    kwargs: dict[str, _Any] = {}
    for f in _dataclasses.fields(cls):
      default = _field_default(f)
      if _dataclasses.is_dataclass(default):
        nested = _cast(type[_TomlDataclass], type(default))
        kwargs[f.name] = nested.from_dict(data.get(f.name) or {})
      else:
        kwargs[f.name] = _coerce(default, data.get(f.name, default))
    return cls(**kwargs)


@_dataclass
class Palette(_TomlDataclass):
  """The colour palette (RGB(A) tuples), TOML-loadable."""

  white: tuple[int, ...] = WHITE
  black: tuple[int, ...] = BLACK
  red: tuple[int, ...] = RED
  dark_red: tuple[int, ...] = DARK_RED
  orange: tuple[int, ...] = ORANGE
  yellow: tuple[int, ...] = YELLOW
  green: tuple[int, ...] = GREEN
  dark_green: tuple[int, ...] = DARK_GREEN
  blue: tuple[int, ...] = BLUE
  light_blue: tuple[int, ...] = LIGHT_BLUE
  gray: tuple[int, ...] = GRAY
  sand_dust: tuple[int, ...] = SAND_DUST_COLOR
  water_ripple: tuple[int, ...] = WATER_RIPPLE_COLOR
  powerup_glow: tuple[int, ...] = POWERUP_GLOW_COLOR
  grass_detail: tuple[int, ...] = GRASS_DETAIL_COLOR
  sand_detail: tuple[int, ...] = SAND_DETAIL_COLOR
  water_detail: tuple[int, ...] = WATER_DETAIL_COLOR
  menu_text: tuple[int, ...] = MENU_TEXT_COLOR
  menu_highlight: tuple[int, ...] = MENU_HIGHLIGHT_COLOR


@_dataclass
class Settings(_TomlDataclass):
  """The user-tunable runtime settings (screen, gameplay tuning, palette).

  Defaults mirror the raw constants in this module; :meth:`load` overrides them
  from a cwd-relative config.toml, falling back to defaults on a missing or
  unparseable file."""

  screen_width: int = SCREEN_WIDTH
  screen_height: int = SCREEN_HEIGHT
  fps: int = FPS
  game_title: str = GAME_TITLE

  player_radius: int = PLAYER_RADIUS
  player_original_speed: int = PLAYER_ORIGINAL_SPEED
  player_max_health: int = PLAYER_MAX_HEALTH
  initial_player_shots_per_second: float = INITIAL_PLAYER_SHOTS_PER_SECOND
  player_base_bullet_spread_degrees: float = PLAYER_BASE_BULLET_SPREAD_DEGREES
  player_spread_increase_per_boost: float = PLAYER_SPREAD_INCREASE_PER_BOOST
  player_aim_line_length: int = PLAYER_AIM_LINE_LENGTH
  player_aim_line_dots: int = PLAYER_AIM_LINE_DOTS

  enemy_radius: int = ENEMY_RADIUS
  enemy_original_speed: float = ENEMY_ORIGINAL_SPEED
  initial_enemy_spawn_interval_frames: int = INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES
  max_enemies: int = MAX_ENEMIES
  enemy_min_health: int = ENEMY_MIN_HEALTH
  enemy_max_health: int = ENEMY_MAX_HEALTH
  enemy_spawn_rate_increase_per_second: float = ENEMY_SPAWN_RATE_INCREASE_PER_SECOND
  enemy_speed_increase_per_boost: float = ENEMY_SPEED_INCREASE_PER_BOOST

  bullet_radius: int = BULLET_RADIUS
  bullet_speed: int = BULLET_SPEED

  powerup_fire_rate_boost_amount: float = POWERUP_FIRE_RATE_BOOST_AMOUNT
  powerup_lifespan_ms: int = POWERUP_LIFESPAN_MS
  powerup_blink_start_offset_ms: int = POWERUP_BLINK_START_OFFSET_MS
  powerup_blink_interval_ms: int = POWERUP_BLINK_INTERVAL_MS
  powerup_spawn_min_interval_ms: int = POWERUP_SPAWN_MIN_INTERVAL_MS
  powerup_spawn_max_interval_ms: int = POWERUP_SPAWN_MAX_INTERVAL_MS
  powerup_icon_radius: int = POWERUP_ICON_RADIUS
  powerup_glow_pulse_frequency_hz: float = POWERUP_GLOW_PULSE_FREQUENCY_HZ
  powerup_glow_max_extra_radius: int = POWERUP_GLOW_MAX_EXTRA_RADIUS

  explosion_duration_frames: int = EXPLOSION_DURATION_FRAMES
  explosion_max_radius: int = EXPLOSION_MAX_RADIUS

  permanent_splatter_count: int = PERMANENT_SPLATTER_COUNT
  permanent_splatter_min_size: int = PERMANENT_SPLATTER_MIN_SIZE
  permanent_splatter_max_size: int = PERMANENT_SPLATTER_MAX_SIZE
  permanent_splatter_max_offset_radius: float = PERMANENT_SPLATTER_MAX_OFFSET_RADIUS
  permanent_splatter_water_lifespan_ms: int = PERMANENT_SPLATTER_WATER_LIFESPAN_MS

  dust_particle_count_per_step: int = DUST_PARTICLE_COUNT_PER_STEP
  dust_particle_lifespan_ms: int = DUST_PARTICLE_LIFESPAN_MS
  dust_particle_speed_max: float = DUST_PARTICLE_SPEED_MAX
  dust_particle_size: int = DUST_PARTICLE_SIZE

  ripple_particle_count_per_step: int = RIPPLE_PARTICLE_COUNT_PER_STEP
  ripple_particle_lifespan_ms: int = RIPPLE_PARTICLE_LIFESPAN_MS
  ripple_expand_speed: float = RIPPLE_EXPAND_SPEED
  ripple_max_radius: int = RIPPLE_MAX_RADIUS
  ripple_initial_alpha: int = RIPPLE_INITIAL_ALPHA

  menu_background_alpha: int = MENU_BACKGROUND_ALPHA

  palette: Palette = _field(default_factory=Palette)

  @classmethod
  def load(cls, path: str) -> Settings:
    """Load settings from a cwd-relative TOML file, falling back to defaults.

    Returns the default :class:`Settings` when the file is missing
    (:class:`OSError`) or unparseable (:class:`tomllib.TOMLDecodeError`); a
    partial file only overrides the keys it lists."""
    try:
      with open(path, "rb") as fh:
        data = _tomllib.load(fh)
    except (OSError, _tomllib.TOMLDecodeError):
      return cls()
    return cls.from_dict(data)
