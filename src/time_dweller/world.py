"""The World: shared gameplay state passed to every entity.

Keystone of the refactor. Holds the per-frame and per-round state that entity
``update``/``draw`` methods read -- ``dt``, ``map_data``,
``enemy_speed_factor`` -- plus the sprite groups that gameplay entities spawn
into. These migrated out of ``dweller.py``'s module globals one at a time
(commits 7-9): each migration wrote the global's value into the World, swapped
the entity read to ``self.world.<field>``, then removed the global. ``main()``
builds a ``World`` and passes it to every entity constructor; entities hold it
as ``self.world`` and read their shared state off it. The remaining sprite
groups (enemies/bullets/powerups/explosions/permanent_splatters) stay as
``main()`` locals until ``main()`` becomes a thin driver (commits 11-12).
"""

from dataclasses import dataclass, field

import pygame

from time_dweller.rendering.map import MapData, generate_map_data


@dataclass
class World:
  """Shared gameplay state: per-frame dt, the biome map, the enemy speed
  factor, and the sprite groups that gameplay entities spawn into. Mirrors
  dweller.py's module globals during the refactor."""

  dt: float = 0.0
  map_data: MapData = field(default_factory=generate_map_data)
  enemy_speed_factor: float = 1.0
  # Sprite groups that Player/Enemy update methods spawn particles into. main()
  # builds its own group locals and mirrors these three into the World so the
  # entities (which hold a `world` reference) add to the same groups main() draws.
  all_sprites: pygame.sprite.Group[pygame.sprite.Sprite] = field(
    default_factory=pygame.sprite.Group)
  dust_particles: pygame.sprite.Group[pygame.sprite.Sprite] = field(
    default_factory=pygame.sprite.Group)
  ripple_particles: pygame.sprite.Group[pygame.sprite.Sprite] = field(
    default_factory=pygame.sprite.Group)
