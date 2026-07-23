"""Player bullet entity for Time Dweller.

A :class:`Bullet` is a player-fired projectile that travels in a fixed
direction at constant speed and removes itself once it leaves the screen.
Tuning constants come from :mod:`time_dweller.config`; the shared per-frame
state lives on :class:`time_dweller.world.World` (the bullet stores the
``world`` reference for symmetry with the other entities).
"""

from __future__ import annotations

import pygame

from time_dweller.config import BULLET_RADIUS, BULLET_SPEED, SCREEN_HEIGHT, SCREEN_WIDTH, YELLOW
from time_dweller.world import World


class Bullet(pygame.sprite.Sprite):
  """A player bullet that travels in a fixed direction and dies off-screen."""

  rect: pygame.Rect

  def __init__(self, world: World, start_pos: pygame.math.Vector2,
               direction_vector: pygame.math.Vector2) -> None:
    """Create a bullet at start_pos moving along direction_vector."""
    super().__init__()
    self.world = world
    self.image = pygame.Surface([BULLET_RADIUS * 2, BULLET_RADIUS * 2], pygame.SRCALPHA)
    pygame.draw.circle(self.image, YELLOW, (BULLET_RADIUS, BULLET_RADIUS), BULLET_RADIUS)
    self.rect = self.image.get_rect(center=start_pos)
    self.pos = pygame.math.Vector2(start_pos)
    self.direction = direction_vector
    self.speed = BULLET_SPEED

  def update(self) -> None:
    """Advance by speed and kill self when off-screen."""
    self.pos += self.direction * self.speed
    self.rect.center = self.pos
    if not (0 < self.rect.centerx < SCREEN_WIDTH and 0 < self.rect.centery < SCREEN_HEIGHT):
      self.kill()
