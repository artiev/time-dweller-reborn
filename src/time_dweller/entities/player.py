"""The player entity for Time Dweller.

:class:`Player` moves with biome-scaled speed, auto-fires toward the cursor on
a fire-interval gate with bullet spread, takes damage, and draws its own health
bar and aim-spread lines. Shared per-frame/round state (``map_data``, the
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
  BLUE,
  DUST_PARTICLE_COUNT_PER_STEP,
  FPS,
  INITIAL_PLAYER_SHOTS_PER_SECOND,
  PLAYER_AIM_LINE_DOTS,
  PLAYER_AIM_LINE_LENGTH,
  PLAYER_BASE_BULLET_SPREAD_DEGREES,
  PLAYER_MAX_HEALTH,
  PLAYER_ORIGINAL_SPEED,
  PLAYER_RADIUS,
  RIPPLE_PARTICLE_COUNT_PER_STEP,
  SCREEN_HEIGHT,
  SCREEN_WIDTH,
  UI_PLAYER_HEALTH_BAR_HEIGHT,
  UI_PLAYER_HEALTH_BAR_WIDTH,
  UI_PLAYER_HEALTH_BAR_X,
  UI_PLAYER_HEALTH_BAR_Y,
  UI_PLAYER_HEALTH_TEXT_SIZE,
  WHITE,
  YELLOW,
)
from time_dweller.entities.bullet import Bullet
from time_dweller.entities.particles import DustParticle, RippleParticle
from time_dweller.rendering.hud import draw_health_bar
from time_dweller.rendering.map import get_tile_biome
from time_dweller.world import World

# A pygame sprite group. Parameterised to satisfy mypy's disallow_any_generics.
SpriteGroup = pygame.sprite.Group[pygame.sprite.Sprite]


class Player(pygame.sprite.Sprite):
  """The player sprite: moves, auto-fires toward the cursor, and takes damage."""

  # pygame.sprite.Sprite.rect is typed `FRect | Rect | None`; every entity below
  # assigns a Rect in __init__ and reads .center/.centerx/etc. off it, so narrow
  # the attribute to pygame.Rect for mypy (avoids union-attr errors site-wide).
  rect: pygame.Rect

  def __init__(self, world: World) -> None:
    """Initialise the player centred on screen at full health with base fire rate."""
    super().__init__()
    self.world = world
    self.image = pygame.Surface([PLAYER_RADIUS * 2, PLAYER_RADIUS * 2], pygame.SRCALPHA)
    pygame.draw.circle(self.image, BLUE, (PLAYER_RADIUS, PLAYER_RADIUS), PLAYER_RADIUS)
    self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    self.pos = pygame.math.Vector2(self.rect.center)
    self.original_speed = PLAYER_ORIGINAL_SPEED
    self.max_health = PLAYER_MAX_HEALTH
    self.current_health = self.max_health
    self.fire_interval_frames = FPS / INITIAL_PLAYER_SHOTS_PER_SECOND
    self.last_shot_frame = -self.fire_interval_frames
    self.base_bullet_spread_degrees = PLAYER_BASE_BULLET_SPREAD_DEGREES
    self.current_bullet_spread_degrees = self.base_bullet_spread_degrees

  def update(self, dx: float, dy: float) -> bool:  # type: ignore[override]
    """Move by (dx, dy) scaled by biome speed, clamp to the screen, and spawn step particles.

    Return True if moved.
    """
    current_biome = get_tile_biome(self.pos.x, self.pos.y, self.world.map_data)
    speed_modifier = BIOME_SPEED_MODIFIERS.get(current_biome, 1.0)
    current_speed = self.original_speed * speed_modifier
    moved = False
    if dx != 0 or dy != 0:
      move_vector = pygame.math.Vector2(dx, dy)
      if move_vector.length_squared() > 0:
        move_vector = move_vector.normalize() * current_speed
      self.pos += move_vector
      self.pos.x = max(PLAYER_RADIUS, min(self.pos.x, SCREEN_WIDTH - PLAYER_RADIUS))
      self.pos.y = max(PLAYER_RADIUS, min(self.pos.y, SCREEN_HEIGHT - PLAYER_RADIUS))
      self.rect.center = self.pos
      moved = True
      if current_biome == BIOME_SAND:
        for _ in range(DUST_PARTICLE_COUNT_PER_STEP):
          dust = DustParticle(self.world, self.rect.midbottom)
          self.world.all_sprites.add(dust)
          self.world.dust_particles.add(dust)
      elif current_biome == BIOME_WATER:
        for _ in range(RIPPLE_PARTICLE_COUNT_PER_STEP):
          ripple = RippleParticle(self.world, self.rect.center)
          self.world.all_sprites.add(ripple)
          self.world.ripple_particles.add(ripple)
    return moved

  def attempt_shoot(self, current_game_frame: float, target_pos: tuple[int, int],
                    all_sprites_group: SpriteGroup, bullets_group: SpriteGroup) -> bool:
    """Fire a spread bullet toward target_pos if the fire interval has elapsed.

    Return True if fired.
    """
    if (current_game_frame - self.last_shot_frame) >= self.fire_interval_frames:
      base_direction_vector = pygame.math.Vector2(target_pos) - self.pos
      if base_direction_vector.length_squared() == 0:
        base_direction_vector = pygame.math.Vector2(0, -1)
      else:
        base_direction_vector = base_direction_vector.normalize()
      spread_angle_offset = random.uniform(-self.current_bullet_spread_degrees / 2,
                                           self.current_bullet_spread_degrees / 2)
      final_bullet_direction = base_direction_vector.rotate(spread_angle_offset)
      bullet = Bullet(self.world, self.pos.copy(), final_bullet_direction)
      all_sprites_group.add(bullet)
      bullets_group.add(bullet)
      self.last_shot_frame = current_game_frame
      return True
    return False

  def take_damage(self, amount: int) -> None:
    """Reduce current_health by amount, clamped at zero."""
    self.current_health -= amount
    if self.current_health < 0:
      self.current_health = 0

  def draw_player_health_bar(self, surface: pygame.Surface) -> None:
    """Draw the player health bar in the top-left HUD."""
    draw_health_bar(surface,
                    self.current_health,
                    self.max_health,
                    UI_PLAYER_HEALTH_BAR_X,
                    UI_PLAYER_HEALTH_BAR_Y,
                    UI_PLAYER_HEALTH_BAR_WIDTH,
                    UI_PLAYER_HEALTH_BAR_HEIGHT,
                    show_text=True,
                    text_color=WHITE,
                    text_font_size=UI_PLAYER_HEALTH_TEXT_SIZE)

  def increase_fire_rate_and_spread(self, fire_rate_factor: float, spread_increase: float) -> None:
    """Multiply the fire interval by factor (floored at one frame) and widen bullet spread."""
    self.fire_interval_frames *= fire_rate_factor
    self.fire_interval_frames = max(1, self.fire_interval_frames)
    self.current_bullet_spread_degrees += spread_increase

  def reset(self) -> None:
    """Restore position, health, fire rate, and spread to their starting values."""
    self.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
    self.pos = pygame.math.Vector2(self.rect.center)
    self.current_health = self.max_health
    self.fire_interval_frames = FPS / INITIAL_PLAYER_SHOTS_PER_SECOND
    self.last_shot_frame = -self.fire_interval_frames
    self.current_bullet_spread_degrees = self.base_bullet_spread_degrees

  def draw_bullet_spread_lines(self, surface: pygame.Surface, mouse_pos: tuple[int, int]) -> None:
    """Draw the two dotted aim lines showing the current bullet spread."""
    if self.current_health <= 0:
      return
    base_direction_vector = pygame.math.Vector2(mouse_pos) - self.pos
    if base_direction_vector.length_squared() == 0:
      base_direction_vector = pygame.math.Vector2(0, -1)
    base_direction_vector.normalize_ip()
    half_spread_angle = self.current_bullet_spread_degrees / 2
    spread_vec1 = base_direction_vector.rotate(-half_spread_angle)
    spread_vec2 = base_direction_vector.rotate(half_spread_angle)
    for vec in [spread_vec1, spread_vec2]:
      for i in range(PLAYER_AIM_LINE_DOTS):
        dist_along_line = (
          i /
          (PLAYER_AIM_LINE_DOTS - 1 if PLAYER_AIM_LINE_DOTS > 1 else 1)) * PLAYER_AIM_LINE_LENGTH
        dot_pos_x = self.pos.x + vec.x * dist_along_line
        dot_pos_y = self.pos.y + vec.y * dist_along_line
        alpha = max(0, 255 * (1 - (dist_along_line / PLAYER_AIM_LINE_LENGTH)))
        dot_surface = pygame.Surface((2, 2), pygame.SRCALPHA)
        pygame.draw.circle(dot_surface, (*YELLOW, int(alpha)), (1, 1), 1)
        surface.blit(dot_surface, (int(dot_pos_x) - 1, int(dot_pos_y) - 1))
