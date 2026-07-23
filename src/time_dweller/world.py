"""The World: shared gameplay state passed to every entity and state.

Keystone of the refactor. Holds the per-frame state (``dt``), the biome map
(``map_data``), the enemy speed factor, all eight sprite groups, and the
per-round gameplay stats/spawn timers. These migrated out of ``dweller.py``'s
module globals and ``main()`` locals one commit at a time:

- commits 7-9 moved ``dt`` / ``enemy_speed_factor`` / ``map_data`` off module
  globals (entities read them off ``self.world``);
- commit 10 extracted the entity classes into ``time_dweller.entities``;
- commit 11a (this commit) gave the World full ownership of all eight sprite
  groups (the five that were ``main()`` locals -- enemies/bullets/powerups/
  explosions/permanent_splatters -- joined the three already mirrored) and
  moved the per-round gameplay stats here, with :meth:`reset_round` as the
  single empty-groups + zero-stats + regen-map path. ``main()`` now reads and
  writes these off ``world.*`` instead of its own locals.

``main()`` still owns the event loop / clock / dt (that moves to
``engine.GameLoop`` at commit 12) and the UI locals (``current_player_name``,
``input_active``, ``selected_menu_option_idx``, ``current_options_list``, the
two-frame menu rect cache, ``menu_background_map_data``) -- those move into the
per-state FSM objects at commit 11b.
"""

import random
from dataclasses import dataclass, field

import pygame

from time_dweller.config import (
  INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES,
  POWERUP_SPAWN_MAX_INTERVAL_MS,
  POWERUP_SPAWN_MIN_INTERVAL_MS,
  Settings,
)
from time_dweller.rendering.map import MapData, generate_map_data

# A pygame sprite group, parameterised for mypy's disallow_any_generics.
SpriteGroup = pygame.sprite.Group[pygame.sprite.Sprite]


@dataclass
class World:
  """Shared gameplay state: per-frame dt, the biome map, the enemy speed
  factor, all eight sprite groups, and the per-round stats/spawn timers.

  Mirrors dweller.py's module globals + main() locals during the refactor;
  ``reset_round`` is the single round-start reset path."""

  # Per-frame / per-round shared state (migrated off module globals, commits 7-9).
  dt: float = 0.0
  map_data: MapData = field(default_factory=generate_map_data)
  enemy_speed_factor: float = 1.0
  # User-tunable runtime settings loaded from config.toml (commit 13). Held on
  # the keystone per the architecture target; entities still read the raw
  # config constants for now, so this is staged wiring -- a follow-up points
  # them at `world.settings`.
  settings: Settings = field(default_factory=Settings)

  # All eight sprite groups (full ownership as of commit 11a). The three that
  # Player/Enemy update spawn particles into (all_sprites/dust_particles/
  # ripple_particles) were mirrored here in commit 9; the other five were
  # main() locals until this commit.
  all_sprites: SpriteGroup = field(default_factory=pygame.sprite.Group)
  enemies: SpriteGroup = field(default_factory=pygame.sprite.Group)
  bullets: SpriteGroup = field(default_factory=pygame.sprite.Group)
  powerups: SpriteGroup = field(default_factory=pygame.sprite.Group)
  explosions: SpriteGroup = field(default_factory=pygame.sprite.Group)
  permanent_splatters: SpriteGroup = field(default_factory=pygame.sprite.Group)
  dust_particles: SpriteGroup = field(default_factory=pygame.sprite.Group)
  ripple_particles: SpriteGroup = field(default_factory=pygame.sprite.Group)

  # Per-round gameplay stats + spawn timers (zeroed by reset_round).
  score: int = 0
  game_frame_counter: int = 0
  enemy_spawn_timer_frames: float = 0.0
  current_enemy_spawn_interval_frames: float = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
  next_powerup_spawn_time_ms: int = 0
  enemies_killed_session: int = 0
  powerups_collected_session: int = 0
  total_active_play_time_ms: int = 0
  current_segment_start_time_ms: int = 0

  def reset_round(self, current_time_ms: int) -> None:
    """Empty every group, zero the per-round stats, regen the map, and reseed
    spawn timing -- the single round-start reset path.

    The caller re-adds the player (``player.reset(); world.all_sprites.add(
    player)``) afterwards; the player stays a ``main()`` local until the FSM
    extraction (commit 11b) so the World doesn't need a back-reference to it.
    """
    self.all_sprites.empty()
    self.enemies.empty()
    self.bullets.empty()
    self.powerups.empty()
    self.explosions.empty()
    self.permanent_splatters.empty()
    self.dust_particles.empty()
    self.ripple_particles.empty()
    self.score = 0
    self.game_frame_counter = 0
    self.enemy_spawn_timer_frames = 0.0
    self.current_enemy_spawn_interval_frames = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
    self.enemies_killed_session = 0
    self.powerups_collected_session = 0
    self.total_active_play_time_ms = 0
    self.current_segment_start_time_ms = current_time_ms
    self.enemy_speed_factor = 1.0
    self.map_data = generate_map_data()
    self.next_powerup_spawn_time_ms = current_time_ms + random.randint(
      POWERUP_SPAWN_MIN_INTERVAL_MS, POWERUP_SPAWN_MAX_INTERVAL_MS)
