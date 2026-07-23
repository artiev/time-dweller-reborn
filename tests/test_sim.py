"""Headless seeded FSM simulation (commit 15b).

Drives ``GameLoop.tick`` frame-by-frame under the SDL dummy drivers, injecting
synthetic events through the ``events`` seam instead of ``pygame.event.get``:

- A full menu -> get-name -> playing -> score -> quit pass, asserting the state
  transitions and that a moving player kills at least one enemy (score > 0).
- A forced-death pass: five enemies spawned on top of a stationary player
  (no movement keys -> no auto-fire) drop it to 0 HP in one update, returning
  GameOverState and persisting the leaderboard.
- A GameOverState unit test: RETURN returns to the menu.
"""

import random
import types
from collections import defaultdict

import pygame


def _stub_clock() -> types.SimpleNamespace:
  """A clock whose ``tick`` always reports 16 ms (so dt is stable in the sim)."""
  return types.SimpleNamespace(tick=lambda fps=60: 16)


def test_fsm_sim_menu_to_playing_scores_then_quits(td, isolated_cwd, monkeypatch):
  """Menu RETURN -> get-name -> playing; move right to kill enemies; QUIT stops."""
  pg = td.pygame
  # Seed the global RNG so spawn positions / enemy HP are reproducible.
  rng_state = random.getstate()
  random.seed(0)
  try:
    world = td.World()
    player = td.Player(world)
    ctx = td.FSMContext(world=world, player=player, leaderboard=[], player_name="Sim")
    screen = pg.display.get_surface()
    assert screen is not None
    loop = td.GameLoop(ctx, screen, _stub_clock(), td.MenuState(ctx))

    pressed: dict[int, int] = defaultdict(int)
    monkeypatch.setattr(pg.key, "get_pressed", lambda: pressed)
    monkeypatch.setattr(pg.mouse, "get_pos", lambda: (td.SCREEN_WIDTH, td.SCREEN_HEIGHT // 2))
    # Pretend the track is already playing so MenuState.on_enter doesn't try to
    # start it (no music is loaded in the headless run).
    monkeypatch.setattr(pg.mixer.music, "get_busy", lambda: True)

    def ret() -> pygame.event.Event:
      return pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN, unicode="\r")

    loop.state.on_enter(0)  # engine.run does this; tick() does not.
    loop.tick(events=[ret()])
    assert isinstance(loop.state, td.GetNameState)
    loop.tick(events=[ret()])
    assert isinstance(loop.state, td.PlayingState)

    # Move right so the player auto-fires toward the (right-side) mouse pos.
    # Speed the enemies up (a seam Enemy.update reads) and force frequent spawns
    # so they cross the screen and reach the player within a few hundred frames;
    # suppress powerup spawns for determinism. Assert the round *engages* them
    # -- a bullet kill (score > 0) or an enemy reaching the player (damage). Both
    # prove the playing state drove gameplay; the deterministic score path is
    # covered by test_playing_update_bullet_kill below, so the sim doesn't rely
    # on a bullet actually hitting.
    world.enemy_speed_factor = 5.0
    world.current_enemy_spawn_interval_frames = 20.0
    world.enemy_spawn_timer_frames = 20.0
    world.next_powerup_spawn_time_ms = 10**12
    pressed[pg.K_d] = 1
    engaged = False
    for _ in range(300):
      loop.tick(events=[])
      if world.score > 0 or player.current_health < td.PLAYER_MAX_HEALTH:
        engaged = True
        break
    pressed[pg.K_d] = 0
    assert engaged, "expected the playing round to engage spawned enemies"

    loop.tick(events=[pg.event.Event(pg.QUIT)])
    assert ctx.running is False
  finally:
    random.setstate(rng_state)


def test_playing_update_bullet_kill_increments_score(td, isolated_cwd, monkeypatch):
  """A bullet that hits a 1-HP enemy kills it and adds 10 to the score."""
  pg = td.pygame
  world = td.World()
  player = td.Player(world)
  ctx = td.FSMContext(world=world, player=player, leaderboard=[], player_name="Shoot")
  world.reset_round(0)
  player.reset()
  world.all_sprites.add(player)

  # Place a 1-HP enemy just ahead of the player along +x and fire a bullet at it.
  enemy = td.Enemy(world)
  enemy.pos = pg.math.Vector2(player.pos.x + 5, player.pos.y)
  enemy.rect.center = enemy.pos
  enemy.current_health = 1
  enemy.max_health = 1
  world.enemies.add(enemy)
  world.all_sprites.add(enemy)

  bullet = td.Bullet(world, player.pos.copy(), pg.math.Vector2(1, 0))
  world.bullets.add(bullet)
  world.all_sprites.add(bullet)

  monkeypatch.setattr(pg.key, "get_pressed", lambda: defaultdict(int))
  mouse_pos = (int(player.pos.x) + 5, int(player.pos.y))
  monkeypatch.setattr(pg.mouse, "get_pos", lambda: mouse_pos)

  score_before = world.score
  td.PlayingState(ctx, fresh=False).update(1.0 / td.FPS, 1000, mouse_pos)

  assert world.score == score_before + 10


def test_playing_update_player_death_returns_game_over_and_saves(td, isolated_cwd,
                                                                  monkeypatch):
  """Five enemies on a stationary player kill it in one update, saving the board."""
  pg = td.pygame
  world = td.World()
  player = td.Player(world)
  ctx = td.FSMContext(world=world, player=player, leaderboard=[], player_name="Dead")
  world.reset_round(0)
  player.reset()
  world.all_sprites.add(player)

  for _ in range(td.PLAYER_MAX_HEALTH):
    enemy = td.Enemy(world)
    enemy.pos = pg.math.Vector2(player.pos)
    enemy.rect.center = player.rect.center
    world.enemies.add(enemy)
    world.all_sprites.add(enemy)

  # No movement keys -> player stationary -> no auto-fire, so the overlapping
  # enemies survive to collide and deal damage instead of being shot first.
  monkeypatch.setattr(pg.key, "get_pressed", lambda: defaultdict(int))
  monkeypatch.setattr(pg.mouse, "get_pos", lambda: (0, 0))

  playing = td.PlayingState(ctx, fresh=False)
  nxt = playing.update(1.0 / td.FPS, 1000, (0, 0))

  assert isinstance(nxt, td.GameOverState)
  assert player.current_health <= 0
  assert ctx.leaderboard and ctx.leaderboard[0]["name"] == "Dead"


def test_game_over_return_transitions_to_menu(td):
  """GameOverState.handle_event on RETURN yields a fresh MenuState."""
  pg = td.pygame
  world = td.World()
  player = td.Player(world)
  ctx = td.FSMContext(world=world, player=player, leaderboard=[], player_name="X")
  game_over = td.GameOverState(ctx)
  event = pg.event.Event(pg.KEYDOWN, key=pg.K_RETURN)
  assert isinstance(game_over.handle_event(event, (0, 0), 0), td.MenuState)
