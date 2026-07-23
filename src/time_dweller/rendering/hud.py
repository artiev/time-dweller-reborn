"""HUD health-bar drawing for Time Dweller.

:func:`draw_health_bar` paints a colour-coded health bar (green / yellow / red
by fill ratio) with an optional ``"current / max"`` text label. Colours and the
default text size come from :mod:`time_dweller.config`.
"""

import pygame

from time_dweller.config import (
  DARK_RED,
  GRAY,
  GREEN,
  RED,
  UI_PLAYER_HEALTH_TEXT_SIZE,
  WHITE,
  YELLOW,
)

# A pygame RGB colour.
Color = tuple[int, int, int]


def draw_health_bar(
  surface: pygame.Surface,
  current_hp: int,
  max_hp: int,
  x: int,
  y: int,
  width: int,
  height: int,
  outline_color: Color = GRAY,
  show_text: bool = False,
  text_color: Color = WHITE,
  text_font_size: int = UI_PLAYER_HEALTH_TEXT_SIZE,
) -> None:
  """Draw a colour-coded health bar (green/yellow/red) with optional text."""
  if current_hp < 0:
    current_hp = 0
  fill_ratio = current_hp / max_hp
  fill_width = int(width * fill_ratio)
  outline_rect = pygame.Rect(x, y, width, height)
  fill_rect = pygame.Rect(x, y, fill_width, height)
  if fill_ratio > 0.6:
    bar_color = GREEN
  elif fill_ratio > 0.3:
    bar_color = YELLOW
  else:
    bar_color = RED
  pygame.draw.rect(surface, DARK_RED, outline_rect)
  pygame.draw.rect(surface, bar_color, fill_rect)
  pygame.draw.rect(surface, outline_color, outline_rect, 2)
  if show_text:
    hp_text = f"{current_hp} / {max_hp}"
    font = pygame.font.Font(None, text_font_size)
    text_surf = font.render(hp_text, True, text_color)
    text_rect = text_surf.get_rect(center=outline_rect.center)
    surface.blit(text_surf, text_rect)
