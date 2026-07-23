"""Transient particle and effect entities for Time Dweller.

Four short-lived sprite effects: :class:`Explosion` (expanding-circle death
animation), :class:`PermanentSplatterMark` (persistent blood that fades only
on water), :class:`DustParticle` (sand kick-up), and :class:`RippleParticle`
(expanding water ripple). Each holds a ``world`` reference; the ripple reads
``world.dt`` to expand smoothly. Tuning constants come from
:mod:`time_dweller.config`.
"""

from __future__ import annotations

import random

import pygame

from time_dweller.config import (
  BIOME_WATER,
  DUST_PARTICLE_LIFESPAN_MS,
  DUST_PARTICLE_SIZE,
  DUST_PARTICLE_SPEED_MAX,
  EXPLOSION_DURATION_FRAMES,
  EXPLOSION_MAX_RADIUS,
  FPS,
  PERMANENT_SPLATTER_WATER_LIFESPAN_MS,
  RIPPLE_EXPAND_SPEED,
  RIPPLE_INITIAL_ALPHA,
  RIPPLE_MAX_RADIUS,
  RIPPLE_PARTICLE_LIFESPAN_MS,
  SAND_DUST_COLOR,
  WATER_RIPPLE_COLOR,
)
from time_dweller.world import World


class Explosion(pygame.sprite.Sprite):
  """A short expanding-circle animation played on enemy death."""

  rect: pygame.Rect
  image: pygame.Surface

  def __init__(self, world: World, center_coords: tuple[int, int]) -> None:
    """Initialise the explosion animation centred at center_coords."""
    super().__init__()
    self.world = world
    self.center = center_coords
    self.current_frame_index = 0
    self.animation_speed_delay = FPS // EXPLOSION_DURATION_FRAMES
    self.image = pygame.Surface([EXPLOSION_MAX_RADIUS * 2, EXPLOSION_MAX_RADIUS * 2],
                                pygame.SRCALPHA)
    self.rect = self.image.get_rect(center=self.center)
    self.game_frame_tick_counter = 0

  def update(self) -> None:
    """Advance the expanding-circle animation one frame and kill self when finished."""
    self.game_frame_tick_counter += 1
    if self.game_frame_tick_counter >= self.animation_speed_delay:
      self.current_frame_index += 1
      self.game_frame_tick_counter = 0
      if self.current_frame_index >= EXPLOSION_DURATION_FRAMES:
        self.kill()
        return
    self.image.fill((0, 0, 0, 0))
    progress_ratio = self.current_frame_index / EXPLOSION_DURATION_FRAMES
    current_radius = int(EXPLOSION_MAX_RADIUS * progress_ratio)
    current_alpha = int(255 * (1 - progress_ratio))
    center_point = (EXPLOSION_MAX_RADIUS, EXPLOSION_MAX_RADIUS)
    pygame.draw.circle(self.image, (255, 255, 0, current_alpha), center_point, current_radius)
    if current_radius > 5:
      pygame.draw.circle(self.image, (255, 100, 0, current_alpha), center_point,
                         int(current_radius * 0.7))
    if current_radius > 10:
      pygame.draw.circle(self.image, (255, 0, 0, current_alpha // 2), center_point,
                         int(current_radius * 0.4))
    self.rect = self.image.get_rect(center=self.center)


class PermanentSplatterMark(pygame.sprite.Sprite):
  """A persistent blood splatter that fades only on water."""

  rect: pygame.Rect

  def __init__(self, world: World, pos: pygame.math.Vector2, size: int,
               color: tuple[int, int, int], biome_type: int) -> None:
    """Create a splatter of given size and colour whose lifespan depends on biome."""
    super().__init__()
    self.world = world
    self.image = pygame.Surface([size * 2, size * 2], pygame.SRCALPHA)
    pygame.draw.circle(self.image, color, (size, size), size)
    self.rect = self.image.get_rect(center=pos)
    self.biome_type = biome_type
    self.spawn_time_ms = pygame.time.get_ticks()
    if self.biome_type == BIOME_WATER:
      self.lifespan_ms = PERMANENT_SPLATTER_WATER_LIFESPAN_MS
    else:
      self.lifespan_ms = -1  # Effectively infinite, or a very large number

  def update(self) -> None:
    """Handle lifespan if on water."""
    # Only check lifespan if it's set (i.e., on water)
    if self.lifespan_ms > 0 and pygame.time.get_ticks() - self.spawn_time_ms > self.lifespan_ms:
      self.kill()


class DustParticle(pygame.sprite.Sprite):
  """A transient dust puff kicked up on sand."""

  rect: pygame.Rect
  image: pygame.Surface

  def __init__(self, world: World, pos: tuple[int, int]) -> None:
    """Create a dust puff at pos with a random upward velocity and lifespan."""
    super().__init__()
    self.world = world
    self.pos = pygame.math.Vector2(pos)
    self.vel = pygame.math.Vector2(random.uniform(-0.5, 0.5), random.uniform(
      -0.5, -0.1)) * DUST_PARTICLE_SPEED_MAX
    self.spawn_time_ms = pygame.time.get_ticks()
    self.lifespan_ms = DUST_PARTICLE_LIFESPAN_MS + random.randint(-50, 50)
    self.size = DUST_PARTICLE_SIZE
    self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
    self.image.fill(SAND_DUST_COLOR)
    self.rect = self.image.get_rect(center=self.pos)

  def update(self) -> None:
    """Drift, fade out, and kill self when the lifespan ends."""
    self.pos += self.vel
    self.rect.center = self.pos
    elapsed_ms = pygame.time.get_ticks() - self.spawn_time_ms
    if elapsed_ms > self.lifespan_ms:
      self.kill()
    else:
      alpha = max(0, 255 * (1 - (elapsed_ms / self.lifespan_ms)))
      self.image.set_alpha(int(alpha))


class RippleParticle(pygame.sprite.Sprite):
  """A transient expanding ripple drawn on water."""

  rect: pygame.Rect
  image: pygame.Surface

  def __init__(self, world: World, center_pos: tuple[int, int]) -> None:
    """Create an expanding ripple centred at center_pos."""
    super().__init__()
    self.world = world
    self.center_pos = pygame.math.Vector2(center_pos)
    self.current_radius: float = 1
    self.max_radius = RIPPLE_MAX_RADIUS
    self.expand_speed = RIPPLE_EXPAND_SPEED
    self.spawn_time_ms = pygame.time.get_ticks()
    self.lifespan_ms = RIPPLE_PARTICLE_LIFESPAN_MS
    self.initial_alpha = RIPPLE_INITIAL_ALPHA
    self.image = pygame.Surface((self.max_radius * 2, self.max_radius * 2), pygame.SRCALPHA)
    self.rect = self.image.get_rect(center=self.center_pos)

  def update(self) -> None:
    """Expand the ripple, fade it, and kill self at max radius or lifespan."""
    elapsed_ms = pygame.time.get_ticks() - self.spawn_time_ms
    if elapsed_ms > self.lifespan_ms or self.current_radius >= self.max_radius:
      self.kill()
      return
    self.current_radius += self.expand_speed * (FPS * self.world.dt)
    self.current_radius = min(self.current_radius, self.max_radius)
    life_ratio = elapsed_ms / self.lifespan_ms
    alpha = int(self.initial_alpha * (1 - life_ratio) *
                (1 - (self.current_radius / self.max_radius)**2))
    alpha = max(0, min(alpha, 255))
    self.image.fill((0, 0, 0, 0))
    if self.current_radius > 0:
      pygame.draw.circle(self.image, (*WATER_RIPPLE_COLOR[:3], alpha),
                         (self.max_radius, self.max_radius), int(self.current_radius), 1)
    self.rect = self.image.get_rect(center=self.center_pos)
