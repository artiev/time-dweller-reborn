"""Tests for FireRatePowerUp (commit 15b coverage of the powerup logic).

``apply_effect`` is the known cross-domain-write smell (it writes
``world.enemy_speed_factor``); these tests pin its observable behaviour so a
future decoupling can't silently change it.
"""

import pygame

from time_dweller.config import POWERUP_LIFESPAN_MS


def test_apply_effect_boosts_fire_rate_and_enemy_speed(td):
  world = td.World()
  player = td.Player(world)
  world.enemy_speed_factor = 1.0
  fire_interval_before = player.fire_interval_frames
  powerup = td.FireRatePowerUp(world, (100, 100))
  powerup.apply_effect(player)
  assert player.fire_interval_frames < fire_interval_before
  assert world.enemy_speed_factor > 1.0


def test_powerup_update_animates_glow_while_alive(td):
  world = td.World()
  powerup = td.FireRatePowerUp(world, (100, 100))
  world.powerups.add(powerup)
  powerup.update()  # young -> glow branch, still alive, recentered
  assert powerup.alive()
  assert powerup.rect.center == (100, 100)


def test_powerup_update_despawns_after_lifespan(td):
  world = td.World()
  powerup = td.FireRatePowerUp(world, (100, 100))
  # Age it past the lifespan so update() despawns (kill) it.
  powerup.spawn_time_ms = pygame.time.get_ticks() - (POWERUP_LIFESPAN_MS + 1000)
  world.powerups.add(powerup)
  world.all_sprites.add(powerup)
  powerup.update()
  assert not powerup.alive()
