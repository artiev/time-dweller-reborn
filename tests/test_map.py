"""Tests for the procedural map generation + biome lookup helpers."""



def test_generate_map_data_dimensions(td):
  gen = td.generate_map_data
  md = gen()
  assert len(md) == td.MAP_HEIGHT_TILES
  assert all(len(row) == td.MAP_WIDTH_TILES for row in md)


def test_generate_map_data_tile_codes_in_range(td):
  gen = td.generate_map_data
  valid = {td.BIOME_GRASSLAND, td.BIOME_SAND, td.BIOME_WATER}
  md = gen()
  for row in md:
    for tile in row:
      assert tile in valid


def test_get_tile_biome_lookup_matches_grid(td):
  gen, get = td.generate_map_data, td.get_tile_biome
  ts = td.TILE_SIZE
  md = gen()
  # Sample the centre of a few tiles and confirm it matches the grid.
  for ty in (0, td.MAP_HEIGHT_TILES // 2, td.MAP_HEIGHT_TILES - 1):
    for tx in (0, td.MAP_WIDTH_TILES // 2, td.MAP_WIDTH_TILES - 1):
      cx, cy = tx * ts + ts // 2, ty * ts + ts // 2
      assert get(cx, cy, md) == md[ty][tx]


def test_get_tile_biome_clamps_negative_and_overflow(td):
  gen, get = td.generate_map_data, td.get_tile_biome
  md = gen()
  w = td.MAP_WIDTH_TILES
  h = td.MAP_HEIGHT_TILES
  ts = td.TILE_SIZE
  # Far negative -> top-left tile; far past the edge -> bottom-right tile.
  assert get(-999, -999, md) == md[0][0]
  assert get((w - 1) * ts + ts // 2, (h - 1) * ts + ts // 2, md) == md[h - 1][w - 1]


def test_get_tile_biome_origin(td):
  gen, get = td.generate_map_data, td.get_tile_biome
  md = gen()
  assert get(0, 0, md) == md[0][0]
