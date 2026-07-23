"""Tests for the Player / Enemy / Bullet entity classes.

These instantiate the real classes from dweller.py (via the ``dweller``
fixture, with pygame initialised headless) and exercise their pure logic —
damage, fire-rate gating, movement/clamping, lethal-death bookkeeping —
asserting on returned values and group membership rather than rendered pixels.
"""

import pytest


@pytest.fixture
def groups(dweller):
  pygame = dweller.pygame
  Particle = dweller  # namespace alias for readability
  all_sprites = pygame.sprite.Group()
  bullets = pygame.sprite.Group()
  enemies = pygame.sprite.Group()
  explosions = pygame.sprite.Group()
  splatters = pygame.sprite.Group()
  dust = pygame.sprite.Group()
  ripples = pygame.sprite.Group()
  particle_groups = {
    "all_sprites": all_sprites,
    "dust_particles": dust,
    "ripple_particles": ripples,
  }
  return {
    "all_sprites": all_sprites,
    "bullets": bullets,
    "enemies": enemies,
    "explosions": explosions,
    "splatters": splatters,
    "dust": dust,
    "ripples": ripples,
    "particle_groups": particle_groups,
  }


# --- Player -----------------------------------------------------------------

def test_player_starts_at_full_health_and_centred(dweller):
  Player = dweller.Player
  p = Player(dweller._world)
  assert p.current_health == p.max_health == dweller.PLAYER_MAX_HEALTH
  assert p.rect.center == (dweller.SCREEN_WIDTH // 2, dweller.SCREEN_HEIGHT // 2)
  assert p.fire_interval_frames == dweller.FPS / dweller.INITIAL_PLAYER_SHOTS_PER_SECOND


def test_player_take_damage_clamps_to_zero(dweller):
  p = dweller.Player(dweller._world)
  p.take_damage(3)
  assert p.current_health == 2
  p.take_damage(100)
  assert p.current_health == 0


def test_player_increase_fire_rate_and_spread(dweller):
  p = dweller.Player(dweller._world)
  base = p.fire_interval_frames
  p.increase_fire_rate_and_spread(dweller.POWERUP_FIRE_RATE_BOOST_AMOUNT,
                                  dweller.PLAYER_SPREAD_INCREASE_PER_BOOST)
  assert p.fire_interval_frames == pytest.approx(base * dweller.POWERUP_FIRE_RATE_BOOST_AMOUNT)
  assert p.current_bullet_spread_degrees == dweller.PLAYER_BASE_BULLET_SPREAD_DEGREES + dweller.PLAYER_SPREAD_INCREASE_PER_BOOST


def test_player_fire_rate_clamps_to_at_least_one_frame(dweller):
  p = dweller.Player(dweller._world)
  # Repeatedly boosting would otherwise drive the interval below 1.
  for _ in range(50):
    p.increase_fire_rate_and_spread(dweller.POWERUP_FIRE_RATE_BOOST_AMOUNT, 0.0)
  assert p.fire_interval_frames >= 1


def test_player_reset_restores_state(dweller):
  p = dweller.Player(dweller._world)
  p.take_damage(4)
  p.increase_fire_rate_and_spread(dweller.POWERUP_FIRE_RATE_BOOST_AMOUNT,
                                  dweller.PLAYER_SPREAD_INCREASE_PER_BOOST)
  p.reset()
  assert p.current_health == dweller.PLAYER_MAX_HEALTH
  assert p.fire_interval_frames == dweller.FPS / dweller.INITIAL_PLAYER_SHOTS_PER_SECOND
  assert p.current_bullet_spread_degrees == dweller.PLAYER_BASE_BULLET_SPREAD_DEGREES
  assert p.rect.center == (dweller.SCREEN_WIDTH // 2, dweller.SCREEN_HEIGHT // 2)


def test_player_attempt_shoot_fires_then_gates_by_interval(dweller, groups):
  p = dweller.Player(dweller._world)
  pg = groups["particle_groups"]
  all_sprites, bullets = groups["all_sprites"], groups["bullets"]
  interval = p.fire_interval_frames

  # First shot: last_shot_frame starts at -interval, so frame 0 is exactly ready.
  assert p.attempt_shoot(0, (dweller.SCREEN_WIDTH, 0), all_sprites, bullets) is True
  assert len(bullets.sprites()) == 1
  # Same frame / before interval elapses: gated off.
  assert p.attempt_shoot(interval - 0.01, (dweller.SCREEN_WIDTH, 0), all_sprites, bullets) is False
  assert len(bullets.sprites()) == 1
  # After a full interval: fires again.
  assert p.attempt_shoot(interval, (dweller.SCREEN_WIDTH, 0), all_sprites, bullets) is True
  assert len(bullets.sprites()) == 2
  # Bullet is a real Bullet instance and joined all_sprites too.
  assert all(b in all_sprites for b in bullets)


def test_player_update_moves_and_clamps(dweller, groups):
  p = dweller.Player(dweller._world)
  md = dweller.current_game_map_data
  start = p.pos.copy()
  moved = p.update(1, 0, md, groups["particle_groups"])
  assert moved is True
  assert p.pos.x > start.x
  # No input -> no move, returns False.
  before = p.pos.copy()
  assert p.update(0, 0, md, groups["particle_groups"]) is False
  assert p.pos == before


def test_player_update_clamps_inside_screen(dweller, groups):
  p = dweller.Player(dweller._world)
  md = dweller.current_game_map_data
  # Park at the right edge, then push further right.
  p.pos.x = dweller.SCREEN_WIDTH
  p.rect.center = p.pos
  p.update(1, 0, md, groups["particle_groups"])
  assert p.pos.x <= dweller.SCREEN_WIDTH - dweller.PLAYER_RADIUS
  assert p.pos.x >= dweller.PLAYER_RADIUS


# --- Enemy ------------------------------------------------------------------

def test_enemy_health_in_range_and_colour_mapped(dweller):
  Enemy = dweller.Enemy
  for _ in range(200):  # sample to cover 1/2/3 HP via random.randint
    e = Enemy(dweller._world)
    assert dweller.ENEMY_MIN_HEALTH <= e.max_health <= dweller.ENEMY_MAX_HEALTH
    if e.max_health == 3:
      assert e.color == dweller.RED
    elif e.max_health == 2:
      assert e.color == dweller.ORANGE
    else:
      assert e.color == dweller.YELLOW


def test_enemy_spawns_offscreen_on_an_edge(dweller):
  sw, sh = dweller.SCREEN_WIDTH, dweller.SCREEN_HEIGHT
  for _ in range(200):
    e = dweller.Enemy(dweller._world)
    cx, cy = e.rect.center
    assert cx < 0 or cx > sw or cy < 0 or cy > sh


def test_enemy_take_damage_non_lethal_stays_alive(dweller, groups):
  e = dweller.Enemy(dweller._world)
  # Force a known high HP so one damage isn't lethal.
  e.max_health = e.current_health = 3
  groups["enemies"].add(e)
  groups["all_sprites"].add(e)
  assert e.alive()  # in a group (Sprite.alive means "in >=1 group")
  died = e.take_damage(1, groups["all_sprites"], groups["explosions"], groups["splatters"])
  assert died is False
  assert e.current_health == 2
  assert e.alive()  # non-lethal hit doesn't kill() it out of its groups


def test_enemy_take_damage_lethal_kills_and_spawns_fx(dweller, groups):
  e = dweller.Enemy(dweller._world)
  e.max_health = e.current_health = 1
  groups["enemies"].add(e)
  groups["all_sprites"].add(e)
  died = e.take_damage(1, groups["all_sprites"], groups["explosions"], groups["splatters"])
  assert died is True
  assert not e.alive()
  assert e not in groups["enemies"]
  # Death spawns at least one explosion and one permanent splatter mark.
  assert len(groups["explosions"]) >= 1
  assert len(groups["splatters"]) >= 1


# --- Bullet -----------------------------------------------------------------

def test_bullet_starts_at_given_position(dweller):
  Bullet = dweller.Bullet
  import pygame
  b = Bullet(dweller._world, pygame.math.Vector2(100, 200), pygame.math.Vector2(1, 0))
  assert b.rect.center == (100, 200)


def test_bullet_update_moves_along_direction(dweller):
  import pygame
  Bullet = dweller.Bullet
  b = Bullet(dweller._world, pygame.math.Vector2(100, 200), pygame.math.Vector2(1, 0))
  start = b.pos.copy()
  b.update()
  assert b.pos.x == pytest.approx(start.x + dweller.BULLET_SPEED)
  assert b.pos.y == pytest.approx(start.y)


def test_bullet_update_kills_offscreen(dweller):
  import pygame
  Bullet = dweller.Bullet
  # Aim straight right from the right edge -> one step puts it off-screen.
  b = Bullet(dweller._world, pygame.math.Vector2(dweller.SCREEN_WIDTH - 1, 400), pygame.math.Vector2(1, 0))
  b.update()
  assert not b.alive()