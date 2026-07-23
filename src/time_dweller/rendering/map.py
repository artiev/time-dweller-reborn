"""Biome map generation and drawing for Time Dweller.

:func:`generate_map_data` builds a random grid of grass/sand/water patches;
:func:`get_tile_biome` resolves a world coordinate to a tile code (clamped to
the grid edges); :func:`draw_map_on_surface` paints the grid with static
procedural textures and edge blending. Tile/biome constants come from
:mod:`time_dweller.config`.
"""

import math
import random

import pygame

from time_dweller.config import (
  BIOME_COLORS,
  BIOME_GRASSLAND,
  BIOME_SAND,
  BIOME_WATER,
  BLACK,
  GRASS_DETAIL_COLOR,
  MAP_HEIGHT_TILES,
  MAP_WIDTH_TILES,
  SAND_DETAIL_COLOR,
  SCREEN_WIDTH,
  TILE_SIZE,
  WATER_DETAIL_COLOR,
)

# A biome grid: rows of tile codes (BIOME_GRASSLAND / BIOME_SAND / BIOME_WATER).
MapData = list[list[int]]


def generate_map_data() -> MapData:
  """Build and return a random biome grid of grass, sand, and water patches."""
  map_data = [[BIOME_GRASSLAND for _ in range(MAP_WIDTH_TILES)] for _ in range(MAP_HEIGHT_TILES)]
  num_patches = int(20 * (SCREEN_WIDTH / 800))
  for _ in range(num_patches):
    biome = random.choice(
      [BIOME_SAND, BIOME_WATER, BIOME_GRASSLAND, BIOME_GRASSLAND, BIOME_GRASSLAND])
    patch_size_x = random.randint(3, MAP_WIDTH_TILES // 3)
    patch_size_y = random.randint(3, MAP_HEIGHT_TILES // 3)
    start_x = random.randint(0, MAP_WIDTH_TILES - patch_size_x)
    start_y = random.randint(0, MAP_HEIGHT_TILES - patch_size_y)
    for r in range(start_y, start_y + patch_size_y):
      for c in range(start_x, start_x + patch_size_x):
        if 0 <= r < MAP_HEIGHT_TILES and 0 <= c < MAP_WIDTH_TILES:
          map_data[r][c] = biome
  return map_data


def get_tile_biome(x: float, y: float, map_data: MapData) -> int:
  """Return the biome code at world coord (x, y), clamped to the grid edges."""
  tile_x = int(x // TILE_SIZE)
  tile_y = int(y // TILE_SIZE)
  tile_x = max(0, min(tile_x, MAP_WIDTH_TILES - 1))
  tile_y = max(0, min(tile_y, MAP_HEIGHT_TILES - 1))
  return map_data[tile_y][tile_x]


def draw_map_on_surface(surface: pygame.Surface, map_data: MapData) -> None:
  """Draw the biome map with static procedural textures and edge blending."""
  edge_blend_width = TILE_SIZE // 6
  for row_index, row in enumerate(map_data):
    for col_index, biome_type in enumerate(row):
      tile_rect = pygame.Rect(col_index * TILE_SIZE, row_index * TILE_SIZE, TILE_SIZE, TILE_SIZE)
      base_color = BIOME_COLORS.get(biome_type, BLACK)
      pygame.draw.rect(surface, base_color, tile_rect)
      # TODO: this reseeds the *global* random stream per tile so the procedural
      # textures are deterministic, then re-randomises it at the end. Mutating
      # the global RNG from a draw function is a smell (it couples rendering to
      # game RNG and makes draw order observable). Flagged, not fixed — fixing
      # it (a local Random instance) would change the per-tile textures.
      random.seed(row_index * MAP_WIDTH_TILES + col_index + len(map_data))
      if biome_type == BIOME_GRASSLAND:
        for _ in range(5):
          speckle_x = tile_rect.x + random.randint(0, TILE_SIZE - 2)
          speckle_y = tile_rect.y + random.randint(0, TILE_SIZE - 2)
          pygame.draw.rect(surface, GRASS_DETAIL_COLOR, (speckle_x, speckle_y, 2, 2))
      elif biome_type == BIOME_SAND:
        for i in range(2):
          start_y_offset = random.randint(TILE_SIZE // 4, TILE_SIZE * 3 // 4)
          pygame.draw.line(surface, SAND_DETAIL_COLOR,
                           (tile_rect.left, tile_rect.top + start_y_offset +
                            math.sin(col_index * 0.5 + i * math.pi) * 3),
                           (tile_rect.right, tile_rect.top + start_y_offset +
                            math.sin(col_index * 0.5 + i * math.pi + 1) * 3), 1)
      elif biome_type == BIOME_WATER:
        for _ in range(2):
          circle_radius = random.randint(TILE_SIZE // 8, TILE_SIZE // 4)
          circle_x = tile_rect.centerx + random.randint(-TILE_SIZE // 4, TILE_SIZE // 4)
          circle_y = tile_rect.centery + random.randint(-TILE_SIZE // 4, TILE_SIZE // 4)
          temp_surf = pygame.Surface((circle_radius * 2, circle_radius * 2), pygame.SRCALPHA)
          pygame.draw.circle(temp_surf, WATER_DETAIL_COLOR, (circle_radius, circle_radius),
                             circle_radius)
          surface.blit(temp_surf, (circle_x - circle_radius, circle_y - circle_radius))
      if col_index + 1 < MAP_WIDTH_TILES and map_data[row_index][col_index + 1] != biome_type:
        neighbor_color = BIOME_COLORS.get(map_data[row_index][col_index + 1], BLACK)
        blend_surf = pygame.Surface((edge_blend_width, TILE_SIZE), pygame.SRCALPHA)
        blend_surf.fill((*neighbor_color[:3], 100))
        surface.blit(blend_surf, (tile_rect.right - edge_blend_width, tile_rect.top))
      if col_index > 0 and map_data[row_index][col_index - 1] != biome_type:
        neighbor_color = BIOME_COLORS.get(map_data[row_index][col_index - 1], BLACK)
        blend_surf = pygame.Surface((edge_blend_width, TILE_SIZE), pygame.SRCALPHA)
        blend_surf.fill((*neighbor_color[:3], 100))
        surface.blit(blend_surf, (tile_rect.left, tile_rect.top))
      if row_index + 1 < MAP_HEIGHT_TILES and map_data[row_index + 1][col_index] != biome_type:
        neighbor_color = BIOME_COLORS.get(map_data[row_index + 1][col_index], BLACK)
        blend_surf = pygame.Surface((TILE_SIZE, edge_blend_width), pygame.SRCALPHA)
        blend_surf.fill((*neighbor_color[:3], 100))
        surface.blit(blend_surf, (tile_rect.left, tile_rect.bottom - edge_blend_width))
      if row_index > 0 and map_data[row_index - 1][col_index] != biome_type:
        neighbor_color = BIOME_COLORS.get(map_data[row_index - 1][col_index], BLACK)
        blend_surf = pygame.Surface((TILE_SIZE, edge_blend_width), pygame.SRCALPHA)
        blend_surf.fill((*neighbor_color[:3], 100))
        surface.blit(blend_surf, (tile_rect.left, tile_rect.top))
  random.seed()
