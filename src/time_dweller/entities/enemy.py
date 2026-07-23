"""The enemy entity for Time Dweller.

:class:`Enemy` spawns just off a random screen edge with 1-3 HP (colour-coded),
chases the player at biome-scaled speed scaled by the round's accumulated boost
factor (``world.enemy_speed_factor``), and on death spawns an explosion plus
permanent blood splatters. Shared state (``map_data``, ``enemy_speed_factor``,
particle groups) is read off ``self.world``. Tuning constants come from
:mod:`time_dweller.config`; rendering helpers from
:mod:`time_dweller.rendering`.
"""

from __future__ import annotations

import random

import pygame

from time_dweller.config import (
  BIOME_SAND,
  BIOME_SPEED_MODIFIERS,
  BIOME_WATER,
  DARK_RED,
  DUST_PARTICLE_COUNT_PER_STEP,
  ENEMY_HP_BAR_ACTUAL_HEIGHT,
  ENEMY_MAX_HEALTH,
  ENEMY_MIN_HEALTH,
  ENEMY_ORIGINAL_SPEED,
  ENEMY_RADIUS,
  HP_BAR_PADDING_ABOVE_SPRITE,
  ORANGE,
  PERMANENT_SPLATTER_COUNT,
  PERMANENT_SPLATTER_MAX_OFFSET_RADIUS,
  PERMANENT_SPLATTER_MAX_SIZE,
  PERMANENT_SPLATTER_MIN_SIZE,
  RED,
  RIPPLE_PARTICLE_COUNT_PER_STEP,
  SCREEN_HEIGHT,
  SCREEN_WIDTH,
  YELLOW,
)
from time_dweller.entities.particles import (
  DustParticle,
  Explosion,
  PermanentSplatterMark,
  RippleParticle,
)
from time_dweller.rendering.hud import draw_health_bar
from time_dweller.rendering.map import get_tile_biome
from time_dweller.world import World

# A pygame sprite group. Parameterised to satisfy mypy's disallow_any_generics.
SpriteGroup = pygame.sprite.Group[pygame.sprite.Sprite]


class Enemy(pygame.sprite.Sprite):
  """An enemy sprite that spawns off-screen and chases the player."""

  rect: pygame.Rect

  def __init__(self, world: World) -> None:
    """Give the enemy random HP (1-3) with a matching colour, and spawn just off a random screen edge."""
    super().__init__()
    self.world = world
    self.max_health = random.randint(ENEMY_MIN_HEALTH, ENEMY_MAX_HEALTH)
    self.current_health = self.max_health
    if self.max_health == 3:
      self.color = RED
    elif self.max_health == 2:
      self.color = ORANGE
    else:
      self.color = YELLOW
    self.image = pygame.Surface([ENEMY_RADIUS * 2, ENEMY_RADIUS * 2], pygame.SRCALPHA)
    pygame.draw.circle(self.image, self.color, (ENEMY_RADIUS, ENEMY_RADIUS), ENEMY_RADIUS)
    edge = random.choice(['top', 'bottom', 'left', 'right'])
    if edge == 'top':
      x, y = random.randint(ENEMY_RADIUS, SCREEN_WIDTH - ENEMY_RADIUS), -ENEMY_RADIUS
    elif edge == 'bottom':
      x, y = random.randint(ENEMY_RADIUS,
                            SCREEN_WIDTH - ENEMY_RADIUS), SCREEN_HEIGHT + ENEMY_RADIUS
    elif edge == 'left':
      x, y = -ENEMY_RADIUS, random.randint(ENEMY_RADIUS, SCREEN_HEIGHT - ENEMY_RADIUS)
    else:
      x, y = SCREEN_WIDTH + ENEMY_RADIUS, random.randint(ENEMY_RADIUS,
                                                         SCREEN_HEIGHT - ENEMY_RADIUS)
    self.rect = self.image.get_rect(center=(x, y))
    self.pos = pygame.math.Vector2(self.rect.center)
    self.original_speed = ENEMY_ORIGINAL_SPEED

  def update(self, player_pos: pygame.math.Vector2) -> None:
    """Chase the player at biome-scaled speed (using the world speed factor) and spawn step particles."""
    current_biome = get_tile_biome(self.pos.x, self.pos.y, self.world.map_data)
    speed_modifier = BIOME_SPEED_MODIFIERS.get(current_biome, 1.0)
    # Enemy speed scales with the round's accumulated boost factor (world state).
    effective_original_speed = self.original_speed * self.world.enemy_speed_factor
    current_speed = effective_original_speed * speed_modifier

    direction_to_player = (player_pos - self.pos)
    if direction_to_player.length_squared() > 0:
      direction_to_player = direction_to_player.normalize()
      self.pos += direction_to_player * current_speed
      self.rect.center = self.pos
      if current_biome == BIOME_SAND:
        for _ in range(DUST_PARTICLE_COUNT_PER_STEP // 2):
          dust = DustParticle(self.world, self.rect.midbottom)
          self.world.all_sprites.add(dust)
          self.world.dust_particles.add(dust)
      elif current_biome == BIOME_WATER:
        for _ in range(RIPPLE_PARTICLE_COUNT_PER_STEP):
          ripple = RippleParticle(self.world, self.rect.center)
          self.world.all_sprites.add(ripple)
          self.world.ripple_particles.add(ripple)

  def take_damage(self,
                  amount: int,
                  all_sprites_group: SpriteGroup,
                  explosions_group: SpriteGroup,
                  permanent_splatters_group: SpriteGroup,
                  killing_bullet_direction: pygame.math.Vector2 | None = None) -> bool:
    """Apply damage; on death spawn an explosion and splatters, kill self, and return True."""
    self.current_health -= amount
    if self.current_health <= 0:
      explosion = Explosion(self.world, self.rect.center)
      all_sprites_group.add(explosion)
      explosions_group.add(explosion)
      base_splatter_dir = killing_bullet_direction
      if not base_splatter_dir:
        random_dir_vec = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1))
        if random_dir_vec.length_squared() == 0:
          base_splatter_dir = pygame.math.Vector2(0, -1)
        else:
          base_splatter_dir = random_dir_vec.normalize()
      for _ in range(PERMANENT_SPLATTER_COUNT):
        angle_offset = random.uniform(-180, 180)
        distance_offset = random.uniform(0, PERMANENT_SPLATTER_MAX_OFFSET_RADIUS)
        offset_vector = base_splatter_dir.rotate(angle_offset) * distance_offset
        splatter_pos = self.rect.center + offset_vector
        splatter_size = random.randint(PERMANENT_SPLATTER_MIN_SIZE, PERMANENT_SPLATTER_MAX_SIZE)

        # Determine biome at splatter position for lifespan
        splatter_biome = get_tile_biome(splatter_pos[0], splatter_pos[1], self.world.map_data)

        mark = PermanentSplatterMark(self.world, splatter_pos, splatter_size, DARK_RED,
                                     splatter_biome)
        all_sprites_group.add(mark)
        permanent_splatters_group.add(mark)
      self.kill()
      return True
    return False

  def draw_health_bar(self, surface: pygame.Surface) -> None:
    """Draw the enemy small health bar above its sprite."""
    bar_width = ENEMY_RADIUS * 2.5
    bar_x = self.rect.centerx - bar_width / 2
    bar_y = self.rect.top - HP_BAR_PADDING_ABOVE_SPRITE - ENEMY_HP_BAR_ACTUAL_HEIGHT
    # draw_health_bar takes int geometry; the fractional bar_x/y/width are
    # truncated, matching what pygame.Rect would do with float args.
    draw_health_bar(surface,
                    self.current_health,
                    self.max_health,
                    int(bar_x),
                    int(bar_y),
                    int(bar_width),
                    ENEMY_HP_BAR_ACTUAL_HEIGHT,
                    show_text=False)
