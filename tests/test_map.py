"""Tests for the procedural map generation + biome lookup helpers."""

import pytest


def test_generate_map_data_dimensions(dweller):
  gen = dweller["generate_map_data"]
  md = gen()
  assert len(md) == dweller["MAP_HEIGHT_TILES"]
  assert all(len(row) == dweller["MAP_WIDTH_TILES"] for row in md)


def test_generate_map_data_tile_codes_in_range(dweller):
  gen = dweller["generate_map_data"]
  valid = {dweller["BIOME_GRASSLAND"], dweller["BIOME_SAND"], dweller["BIOME_WATER"]}
  md = gen()
  for row in md:
    for tile in row:
      assert tile in valid


def test_get_tile_biome_lookup_matches_grid(dweller):
  gen, get = dweller["generate_map_data"], dweller["get_tile_biome"]
  ts = dweller["TILE_SIZE"]
  md = gen()
  # Sample the centre of a few tiles and confirm it matches the grid.
  for ty in (0, dweller["MAP_HEIGHT_TILES"] // 2, dweller["MAP_HEIGHT_TILES"] - 1):
    for tx in (0, dweller["MAP_WIDTH_TILES"] // 2, dweller["MAP_WIDTH_TILES"] - 1):
      cx, cy = tx * ts + ts // 2, ty * ts + ts // 2
      assert get(cx, cy, md) == md[ty][tx]


def test_get_tile_biome_clamps_negative_and_overflow(dweller):
  gen, get = dweller["generate_map_data"], dweller["get_tile_biome"]
  md = gen()
  w = dweller["MAP_WIDTH_TILES"]
  h = dweller["MAP_HEIGHT_TILES"]
  ts = dweller["TILE_SIZE"]
  # Far negative -> top-left tile; far past the edge -> bottom-right tile.
  assert get(-999, -999, md) == md[0][0]
  assert get((w - 1) * ts + ts // 2, (h - 1) * ts + ts // 2, md) == md[h - 1][w - 1]


def test_get_tile_biome_origin(dweller):
  gen, get = dweller["generate_map_data"], dweller["get_tile_biome"]
  md = gen()
  assert get(0, 0, md) == md[0][0]