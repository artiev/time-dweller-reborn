"""Tests for the state FSM extracted in commit 11b.

These build a fresh FSMContext + GetNameState (via the ``td`` facade, with
pygame initialised headless) and exercise the get-name -> playing transition --
the two legacy STATE_GET_NAME reset paths that were identical modulo
``input_active`` are now one path in ``GetNameState.handle_event``; both must
start a fresh round through ``PlayingState.on_enter`` (``reset_round`` +
respawn). Assertions are on world state, not rendered pixels. ``isolated_cwd``
keeps the last-player-name save out of the repo.
"""


def _make_ctx(td, player_name="Test"):
  """Build a fresh world + player + FSMContext (not the shared td._world)."""
  world = td.World()
  player = td.Player(world)
  ctx = td.FSMContext(world=world,
                           player=player,
                           leaderboard=[],
                           player_name=player_name)
  return ctx, world, player


def _return_event(td):
  return td.pygame.event.Event(td.pygame.KEYDOWN,
                                    key=td.pygame.K_RETURN,
                                    unicode="\r")


def _dirty_world(td, world):
  """Pre-populate score/groups so a reset is observable (not a no-op)."""
  world.score = 999
  world.game_frame_counter = 42
  world.enemies.add(td.pygame.sprite.Sprite())
  world.all_sprites.add(td.pygame.sprite.Sprite())


def test_get_name_return_starts_fresh_round_when_input_active(td, isolated_cwd):
  ctx, world, player = _make_ctx(td)
  gns = td.GetNameState(ctx)
  gns.on_enter(0)
  assert gns.input_active is True
  _dirty_world(td, world)

  nxt = gns.handle_event(_return_event(td), (0, 0), 1000)
  assert isinstance(nxt, td.PlayingState)
  assert nxt.fresh is True
  nxt.on_enter(1000)

  # reset_round emptied the groups and zeroed the stats...
  assert world.score == 0
  assert world.game_frame_counter == 0
  assert len(world.enemies) == 0
  # ...and only the player was re-added to all_sprites.
  assert player in world.all_sprites
  assert len(world.all_sprites) == 1
  # The name was persisted (isolated_cwd keeps it in the temp dir).
  assert td.load_last_player_name() == "Test"


def test_get_name_return_starts_fresh_round_when_input_inactive(td, isolated_cwd):
  ctx, world, player = _make_ctx(td)
  gns = td.GetNameState(ctx)
  gns.on_enter(0)
  gns.input_active = False  # the second legacy path: RETURN with the input box inactive
  _dirty_world(td, world)

  nxt = gns.handle_event(_return_event(td), (0, 0), 1000)
  assert isinstance(nxt, td.PlayingState)
  assert nxt.fresh is True
  nxt.on_enter(1000)

  assert world.score == 0
  assert len(world.enemies) == 0
  assert player in world.all_sprites
  assert len(world.all_sprites) == 1


def test_get_name_return_defaults_blank_name_to_player(td, isolated_cwd):
  ctx, _world, _player = _make_ctx(td, player_name="   ")
  gns = td.GetNameState(ctx)

  nxt = gns.handle_event(_return_event(td), (0, 0), 1000)
  assert isinstance(nxt, td.PlayingState)
  assert ctx.player_name == "Player"
  assert td.load_last_player_name() == "Player"


def test_menu_start_option_transitions_to_get_name(td):
  ctx, _world, _player = _make_ctx(td)
  menu = td.MenuState(ctx)
  # "Start New Game" is index 0 (the default selected_idx).
  event = td.pygame.event.Event(td.pygame.KEYDOWN, key=td.pygame.K_RETURN)
  nxt = menu.handle_event(event, (0, 0), 0)
  assert isinstance(nxt, td.GetNameState)


def test_menu_exit_option_stops_running(td):
  ctx, _world, _player = _make_ctx(td)
  menu = td.MenuState(ctx)
  menu.selected_idx = 1  # "Exit"
  event = td.pygame.event.Event(td.pygame.KEYDOWN, key=td.pygame.K_RETURN)
  assert ctx.running is True
  nxt = menu.handle_event(event, (0, 0), 0)
  assert nxt is None
  assert ctx.running is False
