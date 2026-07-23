"""Hypothesis property tests over the pure logic (commit 15b).

Map-gen determinism under a seed, the leaderboard sort invariant, the biome
clamp at arbitrary coordinates, and the player-movement clamp within the
screen. All use the ``td`` fixture for headless pygame + the runtime world.
"""

import random

from hypothesis import given
from hypothesis import strategies as st

# Module-level constants for the @given decorators, which evaluate at import
# time -- before the ``td`` fixture is injected, so ``td.SCREEN_WIDTH`` would
# be an undefined name there. The same names are re-exported on ``td`` at
# runtime, so the assertions inside the tests can use either form.
from time_dweller.config import PLAYER_RADIUS, SCREEN_HEIGHT, SCREEN_WIDTH


@given(seed=st.integers(min_value=0, max_value=100_000))
def test_generate_map_data_deterministic_under_seed(td, seed):
  """Seeding the global RNG before each call reproduces the same map."""
  state = random.getstate()
  try:
    random.seed(seed)
    first = td.generate_map_data()
    random.seed(seed)
    second = td.generate_map_data()
  finally:
    random.setstate(state)
  assert first == second


@given(scores=st.lists(st.integers(min_value=-100, max_value=1000), min_size=0,
                      max_size=20))
def test_add_score_keeps_board_sorted_descending(td, scores):
  """After any sequence of adds the board is sorted by score, descending."""
  board: list[dict[str, object]] = []
  for i, score in enumerate(scores):
    td.add_score_to_leaderboard(f"p{i}", score, board)
  seq = [e["score"] for e in board]
  assert seq == sorted(seq, reverse=True)


@given(x=st.integers(min_value=-10_000, max_value=10_000),
       y=st.integers(min_value=-10_000, max_value=10_000))
def test_get_tile_biome_clamps_into_grid(td, x, y):
  """Any (x, y), far negative or far past the edge, maps to a real tile."""
  md = td.generate_map_data()
  valid = {tile for row in md for tile in row}
  assert td.get_tile_biome(x, y, md) in valid


@given(x=st.floats(min_value=-200, max_value=SCREEN_WIDTH + 200,
                   allow_nan=False, allow_infinity=False),
       y=st.floats(min_value=-200, max_value=SCREEN_HEIGHT + 200,
                   allow_nan=False, allow_infinity=False),
       dx=st.floats(min_value=-20, max_value=20, allow_nan=False,
                    allow_infinity=False),
       dy=st.floats(min_value=-20, max_value=20, allow_nan=False,
                    allow_infinity=False))
def test_player_update_clamps_inside_screen(td, x, y, dx, dy):
  """From any start, any non-zero step, the player ends inside the playable bounds.

  The clamp in :meth:`Player.update` only runs when the player actually moves
  (``dx != 0 or dy != 0``); a stationary player at an out-of-bounds start is
  left untouched, so the bound is only asserted when ``update`` reports a move.
  """
  world = td.World()  # fresh world so particle spawns don't pollute td._world
  player = td.Player(world)
  player.pos = td.pygame.math.Vector2(x, y)
  player.rect.center = player.pos
  if player.update(dx, dy):
    assert PLAYER_RADIUS <= player.pos.x <= SCREEN_WIDTH - PLAYER_RADIUS
    assert PLAYER_RADIUS <= player.pos.y <= SCREEN_HEIGHT - PLAYER_RADIUS
