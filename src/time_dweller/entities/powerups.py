"""The fire-rate power-up entity for Time Dweller.

:class:`FireRatePowerUp` is a pickup that boosts the player's fire rate and
bullet spread and speeds enemies up for the rest of the round. It animates a
pulsing glow, blinks near end of life, and despawns when expired. Tuning
constants come from :mod:`time_dweller.config`.

Known smell (flagged, not fixed here): ``apply_effect`` writes the enemy-balance
knob ``world.enemy_speed_factor`` directly -- a cross-domain write through the
World. A decoupled event-queue is a follow-up; keeping it now preserves round
behaviour.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from time_dweller.config import (
  DARK_GREEN,
  ENEMY_SPEED_INCREASE_PER_BOOST,
  PLAYER_SPREAD_INCREASE_PER_BOOST,
  POWERUP_BLINK_INTERVAL_MS,
  POWERUP_BLINK_START_OFFSET_MS,
  POWERUP_FIRE_RATE_BOOST_AMOUNT,
  POWERUP_GLOW_COLOR,
  POWERUP_GLOW_MAX_EXTRA_RADIUS,
  POWERUP_GLOW_PULSE_FREQUENCY_HZ,
  POWERUP_ICON_RADIUS,
  POWERUP_LIFESPAN_MS,
  YELLOW,
)
from time_dweller.world import World

if TYPE_CHECKING:
  from time_dweller.entities.player import Player


class FireRatePowerUp(pygame.sprite.Sprite):
  """A pickup that boosts fire rate and spread, and speeds enemies up."""

  rect: pygame.Rect

  def __init__(self, world: World, center_pos: tuple[int, int]) -> None:
    """Build the power-up icon and glow image at center_pos and start its lifespan timer."""
    super().__init__()
    self.world = world
    self.image_orig = pygame.Surface([POWERUP_ICON_RADIUS * 2, POWERUP_ICON_RADIUS * 2],
                                     pygame.SRCALPHA)
    pygame.draw.circle(self.image_orig, DARK_GREEN, (POWERUP_ICON_RADIUS, POWERUP_ICON_RADIUS),
                       POWERUP_ICON_RADIUS)
    triangle_points = [
      (POWERUP_ICON_RADIUS, POWERUP_ICON_RADIUS * 0.3),
      (POWERUP_ICON_RADIUS * 0.5, POWERUP_ICON_RADIUS * 1.5),
      (POWERUP_ICON_RADIUS * 1.5, POWERUP_ICON_RADIUS * 1.5),
    ]
    pygame.draw.polygon(self.image_orig, YELLOW, triangle_points)

    # Glow animation attributes
    self.glow_angular_frequency = 2 * math.pi * POWERUP_GLOW_PULSE_FREQUENCY_HZ
    self.glow_max_extra_radius = POWERUP_GLOW_MAX_EXTRA_RADIUS
    self.glow_color = POWERUP_GLOW_COLOR

    # Initial image setup (will be updated in update method)
    self.image = self.image_orig.copy()
    self.rect = self.image.get_rect(center=center_pos)
    self.spawn_time_ms = pygame.time.get_ticks()
    self.visible = True
    self.last_blink_toggle_ms = pygame.time.get_ticks()

  def update(self) -> None:
    """Animate the glow, blink near end of life, and despawn when expired."""
    current_time_ms = pygame.time.get_ticks()
    elapsed_ms = current_time_ms - self.spawn_time_ms

    # Despawn
    if elapsed_ms > POWERUP_LIFESPAN_MS:
      self.kill()
      return

    # Blinking
    if (elapsed_ms > POWERUP_LIFESPAN_MS - POWERUP_BLINK_START_OFFSET_MS
        and current_time_ms - self.last_blink_toggle_ms > POWERUP_BLINK_INTERVAL_MS):
      self.visible = not self.visible
      self.last_blink_toggle_ms = current_time_ms

    # Update image with glow if visible
    if self.visible:
      # Calculate current glow radius offset for pulsing effect
      time_seconds = current_time_ms / 1000.0
      phase = time_seconds * self.glow_angular_frequency
      current_glow_offset = self.glow_max_extra_radius * (0.5 + 0.5 * math.sin(phase))

      # Create a new surface large enough for the icon and its max glow
      glow_surface_size = (POWERUP_ICON_RADIUS + self.glow_max_extra_radius) * 2
      temp_image = pygame.Surface((glow_surface_size, glow_surface_size), pygame.SRCALPHA)

      glow_center_on_temp = (glow_surface_size // 2, glow_surface_size // 2)

      # Draw the glow circle
      pygame.draw.circle(temp_image, self.glow_color, glow_center_on_temp,
                         POWERUP_ICON_RADIUS + int(current_glow_offset))

      # Blit the original icon on top of the glow, centered on the temp surface
      icon_topleft_on_temp = (glow_center_on_temp[0] - POWERUP_ICON_RADIUS,
                              glow_center_on_temp[1] - POWERUP_ICON_RADIUS)
      temp_image.blit(self.image_orig, icon_topleft_on_temp)

      self.image = temp_image
      # Keep the original rect center
      current_center = self.rect.center
      self.rect = self.image.get_rect(center=current_center)
    else:
      # If not visible (during blink), use a tiny transparent surface
      self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
      current_center = self.rect.center
      self.rect = self.image.get_rect(center=current_center)

  def apply_effect(self, player_obj: Player) -> None:
    """Apply the fire rate and spread boost to the player, and increase enemy speed."""
    player_obj.increase_fire_rate_and_spread(POWERUP_FIRE_RATE_BOOST_AMOUNT,
                                             PLAYER_SPREAD_INCREASE_PER_BOOST)
    self.world.enemy_speed_factor *= (1 + ENEMY_SPEED_INCREASE_PER_BOOST)
