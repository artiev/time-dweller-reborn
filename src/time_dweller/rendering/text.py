"""Text rendering helpers for Time Dweller.

Two text-drawing primitives: :func:`draw_text_menu_item` (a menu row with an
active-state highlight and a translucent background) and :func:`draw_text`
(general-purpose text with an optional background rectangle). Both render via
pygame's default font and return the blitted text rectangle so callers can do
hit-testing. Colours and menu defaults come from :mod:`time_dweller.config`.
"""

import pygame

from time_dweller.config import BLACK, MENU_BACKGROUND_ALPHA, MENU_HIGHLIGHT_COLOR, WHITE

# A pygame RGB(A) colour.
Color = tuple[int, ...]


def draw_text_menu_item(
  surface: pygame.Surface,
  text: str,
  x: int,
  y: int,
  size: int,
  color: Color,
  is_active: bool,
  is_centered: bool = False,
  background_color: Color | None = BLACK,
  background_alpha: int = MENU_BACKGROUND_ALPHA,
) -> pygame.Rect:
  """Draw a menu item, highlighting if active, and return its collision rect."""
  prefix = "> " if is_active else "  "
  final_text = prefix + text
  final_color = MENU_HIGHLIGHT_COLOR if is_active else color
  font = pygame.font.Font(None, size)
  text_surf = font.render(final_text, True, final_color)
  text_rect = text_surf.get_rect()
  if is_centered:
    text_rect.center = (x, y)
  else:
    text_rect.topleft = (x, y)
  bg_rect_inflated = text_rect.inflate(10, 5)
  if background_color:
    bg_surface = pygame.Surface(bg_rect_inflated.size, pygame.SRCALPHA)
    bg_surface.fill((*background_color[:3], background_alpha))
    surface.blit(bg_surface, bg_rect_inflated.topleft)
  surface.blit(text_surf, text_rect)
  return text_rect


def draw_text(
  surface: pygame.Surface,
  text: str,
  size: int,
  x: int,
  y: int,
  color: Color = WHITE,
  font_name: str | None = None,
  center_aligned: bool = False,
  rect_background: Color | None = None,
) -> pygame.Rect:
  """Render and draw general text onto a given surface."""
  font = pygame.font.Font(font_name, size) if font_name else pygame.font.Font(None, size)
  text_surface = font.render(text, True, color)
  text_rect = text_surface.get_rect()
  if center_aligned:
    text_rect.center = (x, y)
  else:
    text_rect.topleft = (x, y)
  if rect_background:
    bg_rect = text_rect.inflate(8, 4)
    if len(rect_background) == 4:
      bg_surface = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
      bg_surface.fill(rect_background)
      surface.blit(bg_surface, bg_rect.topleft)
    else:
      pygame.draw.rect(surface, rect_background, bg_rect)
  surface.blit(text_surface, text_rect)
  return text_rect
