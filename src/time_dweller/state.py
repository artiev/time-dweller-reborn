"""The finite-state machine for Time Dweller's game states.

Each state (menu, get-name, playing, paused, game-over) is an object with
``on_enter`` / ``handle_event`` / ``update`` / ``draw`` methods. The driver loop
(commits 11b: ``dweller.main``; commit 12: ``engine.GameLoop``) owns the clock,
dt, event pump, and ``display.flip()``, and dispatches to the current state:

- ``handle_event`` may return a new state (an event-driven transition, e.g.
  menu -> get-name, ESC pause, RETURN resume). The driver applies it
  immediately -- before this frame's ``update``/``draw`` -- matching the legacy
  behaviour where ``game_state`` is reassigned mid-event-loop and the same
  frame's draw uses the new state.
- ``update`` may return a new state (a logic-driven transition: the player
  dying -> game-over). The driver applies it AFTER this frame's ``draw`` so the
  death frame still draws the playing scene, matching the legacy block where the
  round's draw runs after the death detection.

Round-resets go through :meth:`time_dweller.world.World.reset_round`.
``PlayingState.on_enter`` does the full reset+respawn only for a *fresh* game
(``fresh=True`` from the get-name transition); a resume from pause
(``fresh=False``) just re-bases the play-time segment clock, so a paused round
resumes with its score/groups intact. The UI locals that were ``main()``
locals -- ``current_player_name``, ``input_active``, ``selected_menu_option_idx``,
``current_options_list``, the two-frame menu rect cache, ``menu_background_map_data``
-- live on the relevant state objects now; the cross-state ones (``player_name``,
``leaderboard``, ``running``) ride a small :class:`FSMContext`.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import ClassVar, cast

import pygame

from time_dweller.config import (
  BLACK,
  ENEMY_SPAWN_RATE_INCREASE_PER_SECOND,
  FPS,
  GAME_TITLE,
  GRAY,
  LIGHT_BLUE,
  MAX_ENEMIES,
  MENU_ITEM_FONT_SIZE,
  MENU_ITEM_SPACING,
  MENU_TEXT_COLOR,
  POWERUP_ICON_RADIUS,
  POWERUP_SPAWN_MAX_INTERVAL_MS,
  POWERUP_SPAWN_MIN_INTERVAL_MS,
  RED,
  SCREEN_HEIGHT,
  SCREEN_WIDTH,
  WHITE,
  YELLOW,
)
from time_dweller.entities import Bullet, Enemy, FireRatePowerUp, Player
from time_dweller.log import _log_audio
from time_dweller.persistence import (
  ScoreEntry,
  add_score_to_leaderboard,
  save_last_player_name,
  save_leaderboard,
)
from time_dweller.rendering.map import draw_map_on_surface, generate_map_data
from time_dweller.rendering.text import draw_text, draw_text_menu_item
from time_dweller.world import World

# A menu's option strings.
OptionList = list[str]


@dataclass
class FSMContext:
  """Shared state held by every state object: the world, the player, the
  leaderboard, the current player name, and the running flag.

  ``player_name`` and ``leaderboard`` are reassigned by states (get-name types
  the name; a player death appends a score), so they live here rather than on
  any single state. ``running`` is flipped to False on window-close or the menu
  Exit option; the driver loop checks it.
  """

  world: World
  player: Player
  leaderboard: list[ScoreEntry]
  player_name: str
  running: bool = True


class State:
  """Base class for the five game states.

  ``handle_event``/``update`` return ``None`` to stay in the current state, or a
  new :class:`State` to transition. ``begin_frame`` swaps the two-frame menu
  rect cache (last frame's drawn rects become this frame's hover hit-test
  rects); states without menus leave the cache empty so it's a no-op.
  """

  def __init__(self, ctx: FSMContext) -> None:
    self.ctx = ctx
    # Two-frame menu rect cache: _rects_drawn is populated during draw();
    # _rects_from_last (the previous frame's) is what handle_event() hit-tests
    # mouse clicks against. begin_frame() swaps them.
    self._rects_drawn: dict[str, pygame.Rect] = {}
    self._rects_from_last: dict[str, pygame.Rect] = {}

  def on_enter(self, current_time_ms: int) -> None:
    """Hook run once on becoming the active state (override as needed)."""
    return None

  def begin_frame(self) -> None:
    """Swap the menu rect cache: last frame's drawn rects become this frame's hover rects."""
    self._rects_from_last = self._rects_drawn.copy()
    self._rects_drawn.clear()

  def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int],
                   current_time_ms: int) -> State | None:
    """Handle one event; return a new state to transition, or None to stay."""
    return None

  def update(self, dt: float, current_time_ms: int, mouse_pos: tuple[int, int]) -> State | None:
    """Per-frame logic; return a new state to transition (applied after draw), or None."""
    return None

  def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int],
           current_time_ms: int) -> None:
    """Render this state to the screen."""


class MenuState(State):
  """The main menu: title, Start/Exit options, and the leaderboard."""

  main_menu_options: ClassVar[OptionList] = ["Start New Game", "Exit"]

  def __init__(self, ctx: FSMContext) -> None:
    super().__init__(ctx)
    self.selected_idx: int = 0
    self.menu_background_map_data = generate_map_data()

  def on_enter(self, current_time_ms: int) -> None:
    """Regenerate the menu background map, reset the selection, and start the
    music if it is not already playing.

    The ``get_busy()`` guard means returning to the menu (e.g. from pause or
    game-over) does not restart the track -- the regression to avoid. The play
    was in ``draw`` pre-refactor; commit 14 moved it here so it runs once on
    entry instead of every frame. If no track was loaded at startup (music file
    absent), ``play`` raises and the error is logged, leaving the game silent.
    """
    self.selected_idx = 0
    self.menu_background_map_data = generate_map_data()
    if not pygame.mixer.music.get_busy():
      try:
        pygame.mixer.music.play(-1)
      except pygame.error as e:
        _log_audio.error(f"Could not play music: {e}")

  def _select_option(self, option_text: str) -> State | None:
    """Start a new game (-> get-name) or quit, based on the chosen option."""
    if option_text == "Start New Game":
      return GetNameState(self.ctx)
    if option_text == "Exit":
      self.ctx.running = False
    return None

  def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int],
                   current_time_ms: int) -> State | None:
    if event.type == pygame.KEYDOWN:
      if event.key == pygame.K_UP or event.key == pygame.K_w:
        self.selected_idx = (self.selected_idx - 1) % len(self.main_menu_options)
      elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
        self.selected_idx = (self.selected_idx + 1) % len(self.main_menu_options)
      elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
        return self._select_option(self.main_menu_options[self.selected_idx])
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      for i, option_text in enumerate(self.main_menu_options):
        if option_text in self._rects_from_last and self._rects_from_last[
            option_text].collidepoint(mouse_pos):
          self.selected_idx = i
          return self._select_option(option_text)
    return None

  def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int],
           current_time_ms: int) -> None:
    surface.fill(BLACK)
    draw_map_on_surface(surface, self.menu_background_map_data)
    title_x_pos = int(SCREEN_WIDTH * 0.25)
    menu_items_x_pos = int(SCREEN_WIDTH * 0.05)
    draw_text(surface,
              GAME_TITLE,
              60,
              title_x_pos,
              int(SCREEN_HEIGHT * 0.15),
              YELLOW,
              center_aligned=True,
              rect_background=(0, 0, 0, 180))
    menu_y_start_pos = int(SCREEN_HEIGHT * 0.35)
    for i, option_text_str in enumerate(self.main_menu_options):
      is_keyboard_selected = (i == self.selected_idx)
      is_mouse_hovered = (option_text_str in self._rects_from_last
                          and self._rects_from_last[option_text_str].collidepoint(mouse_pos))
      is_active_for_draw = is_keyboard_selected or is_mouse_hovered
      rect = draw_text_menu_item(surface,
                                 option_text_str,
                                 menu_items_x_pos,
                                 menu_y_start_pos + i * MENU_ITEM_SPACING,
                                 MENU_ITEM_FONT_SIZE,
                                 MENU_TEXT_COLOR,
                                 is_active_for_draw,
                                 is_centered=False)
      self._rects_drawn[option_text_str] = rect
    leaderboard_x_pos = int(SCREEN_WIDTH * 0.75)
    draw_text(surface,
              "Leaderboard:",
              36,
              leaderboard_x_pos,
              int(SCREEN_HEIGHT * 0.15),
              LIGHT_BLUE,
              center_aligned=True,
              rect_background=(0, 0, 0, 128))
    if self.ctx.leaderboard:
      for i, entry in enumerate(self.ctx.leaderboard):
        draw_text(surface,
                  f"{i + 1}. {entry['name']}: {entry['score']}",
                  28,
                  leaderboard_x_pos,
                  int(SCREEN_HEIGHT * 0.25) + i * 45,
                  WHITE,
                  center_aligned=True,
                  rect_background=(0, 0, 0, 100))
    else:
      draw_text(surface,
                "No scores yet!",
                28,
                leaderboard_x_pos,
                int(SCREEN_HEIGHT * 0.25) + 15,
                GRAY,
                center_aligned=True,
                rect_background=(0, 0, 0, 100))


class GetNameState(State):
  """The name-entry screen: type a name, Enter to start a fresh game."""

  def __init__(self, ctx: FSMContext) -> None:
    super().__init__(ctx)
    self.input_active: bool = True
    self.selected_idx: int = 0

  def on_enter(self, current_time_ms: int) -> None:
    """Activate the input box and reset the (unused-here) menu selection."""
    self.input_active = True
    self.selected_idx = 0

  def _start_game(self) -> State:
    """Save the name (defaulting to 'Player' if blank) and start a fresh game."""
    if self.ctx.player_name.strip() == "":
      self.ctx.player_name = "Player"
    save_last_player_name(self.ctx.player_name)
    return PlayingState(self.ctx, fresh=True)

  def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int],
                   current_time_ms: int) -> State | None:
    if event.type == pygame.KEYDOWN:
      # RETURN starts the game whether the input box is active or not (the two
      # legacy reset paths were identical modulo input_active).
      if event.key == pygame.K_RETURN:
        return self._start_game()
      if self.input_active:
        if event.key == pygame.K_BACKSPACE:
          self.ctx.player_name = self.ctx.player_name[:-1]
        elif len(self.ctx.player_name) < 15:
          self.ctx.player_name += event.unicode
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      input_box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 25, 300, 50)
      self.input_active = input_box_rect.collidepoint(mouse_pos)
    return None

  def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int],
           current_time_ms: int) -> None:
    surface.fill(BLACK)
    draw_text(surface,
              "Enter Your Name:",
              48,
              SCREEN_WIDTH // 2,
              SCREEN_HEIGHT // 3,
              WHITE,
              center_aligned=True)
    input_box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 25, 300, 50)
    box_color = LIGHT_BLUE if self.input_active else WHITE
    pygame.draw.rect(surface, box_color, input_box_rect, 2)
    name_text_surface = pygame.font.Font(None, 40).render(self.ctx.player_name, True, WHITE)
    name_text_y_pos = input_box_rect.y + (input_box_rect.height -
                                          name_text_surface.get_height()) // 2
    surface.blit(name_text_surface, (input_box_rect.x + 5, name_text_y_pos))
    draw_text(surface,
              "Press Enter to Start",
              30,
              SCREEN_WIDTH // 2,
              SCREEN_HEIGHT // 2 + 50,
              GRAY,
              center_aligned=True)


class PlayingState(State):
  """The active round: movement, auto-fire, spawns, collisions, scoring."""

  def __init__(self, ctx: FSMContext, fresh: bool = False) -> None:
    super().__init__(ctx)
    # fresh=True -> on_enter starts a brand-new round (from get-name); fresh=False
    # -> on_enter just re-bases the play-time clock (resume from pause).
    self.fresh = fresh

  def on_enter(self, current_time_ms: int) -> None:
    """Start a fresh round (reset + respawn) or re-base the segment clock (resume)."""
    if self.fresh:
      self.ctx.world.reset_round(current_time_ms)
      self.ctx.player.reset()
      self.ctx.world.all_sprites.add(self.ctx.player)
    else:
      self.ctx.world.current_segment_start_time_ms = current_time_ms

  def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int],
                   current_time_ms: int) -> State | None:
    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
      return PausedState(self.ctx)
    return None

  def update(self, dt: float, current_time_ms: int, mouse_pos: tuple[int, int]) -> State | None:
    world = self.ctx.world
    player = self.ctx.player
    world.game_frame_counter += 1
    player_moved_this_frame = False
    keys = pygame.key.get_pressed()
    player_dx, player_dy = 0, 0
    if keys[pygame.K_w] or keys[pygame.K_UP]:
      player_dy = -1
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
      player_dy = 1
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
      player_dx = -1
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
      player_dx = 1

    if player.update(player_dx, player_dy):
      player_moved_this_frame = True
    if player_moved_this_frame and player.current_health > 0:
      player.attempt_shoot(world.game_frame_counter, mouse_pos, world.all_sprites, world.bullets)

    world.current_enemy_spawn_interval_frames *= (1.0 -
                                                  (ENEMY_SPAWN_RATE_INCREASE_PER_SECOND * dt))
    world.current_enemy_spawn_interval_frames = max(world.current_enemy_spawn_interval_frames,
                                                    FPS / 10)
    world.enemy_spawn_timer_frames += FPS * dt
    if (world.enemy_spawn_timer_frames >= world.current_enemy_spawn_interval_frames
        and len(world.enemies) < MAX_ENEMIES):
      new_enemy = Enemy(world)
      world.all_sprites.add(new_enemy)
      world.enemies.add(new_enemy)
      world.enemy_spawn_timer_frames = 0.0

    if current_time_ms >= world.next_powerup_spawn_time_ms:
      if not any(isinstance(s, FireRatePowerUp) for s in world.powerups):
        pu_x = random.randint(POWERUP_ICON_RADIUS, SCREEN_WIDTH - POWERUP_ICON_RADIUS)
        pu_y = random.randint(POWERUP_ICON_RADIUS, SCREEN_HEIGHT - POWERUP_ICON_RADIUS)
        new_powerup = FireRatePowerUp(world, (pu_x, pu_y))
        world.all_sprites.add(new_powerup)
        world.powerups.add(new_powerup)
      world.next_powerup_spawn_time_ms = current_time_ms + random.randint(
        POWERUP_SPAWN_MIN_INTERVAL_MS, POWERUP_SPAWN_MAX_INTERVAL_MS)

    world.bullets.update()
    world.powerups.update()
    world.explosions.update()
    world.dust_particles.update()
    world.ripple_particles.update()
    world.permanent_splatters.update()
    if player_moved_this_frame:
      for enemy_obj in world.enemies:
        enemy_obj.update(player.pos)

    collected_powerups = cast(
      list[FireRatePowerUp],
      pygame.sprite.spritecollide(player, world.powerups, True, pygame.sprite.collide_circle))
    for p_up in collected_powerups:
      p_up.apply_effect(player)
      world.powerups_collected_session += 1

    for bullet_obj in cast(list[Bullet], list(world.bullets)):
      hit_enemies_list = cast(
        list[Enemy],
        pygame.sprite.spritecollide(bullet_obj, world.enemies, False,
                                    pygame.sprite.collide_circle))
      if hit_enemies_list:
        enemy_hit = hit_enemies_list[0]
        if enemy_hit.alive():
          if enemy_hit.take_damage(1, world.all_sprites, world.explosions,
                                   world.permanent_splatters, bullet_obj.direction):
            world.score += 10
            world.enemies_killed_session += 1
          bullet_obj.kill()

    if player.current_health > 0:
      collided_enemies_with_player = cast(
        list[Enemy],
        pygame.sprite.spritecollide(player, world.enemies, False, pygame.sprite.collide_circle))
      for enemy_collided in collided_enemies_with_player:
        player.take_damage(1)
        if enemy_collided.alive() and enemy_collided.take_damage(
            enemy_collided.max_health + 1, world.all_sprites, world.explosions,
            world.permanent_splatters, None):
          world.enemies_killed_session += 1
        if player.current_health <= 0:
          segment_duration = current_time_ms - world.current_segment_start_time_ms
          world.total_active_play_time_ms += segment_duration
          self.ctx.leaderboard = add_score_to_leaderboard(self.ctx.player_name, world.score,
                                                          self.ctx.leaderboard)
          save_leaderboard(self.ctx.leaderboard)
          return GameOverState(self.ctx)
    return None

  def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int],
           current_time_ms: int) -> None:
    world = self.ctx.world
    player = self.ctx.player
    surface.fill(BLACK)
    draw_map_on_surface(surface, world.map_data)
    world.all_sprites.draw(surface)
    if player.current_health > 0:
      player.draw_bullet_spread_lines(surface, mouse_pos)
    player.draw_player_health_bar(surface)
    for enemy_obj in cast(list[Enemy], list(world.enemies)):
      if enemy_obj.alive():
        enemy_obj.draw_health_bar(surface)

    draw_text(surface,
              f"Score: {world.score}",
              30,
              SCREEN_WIDTH - 120,
              10,
              WHITE,
              rect_background=(0, 0, 0, 100))
    spawns_per_second = FPS / world.current_enemy_spawn_interval_frames
    draw_text(surface,
              f"Spawn: {spawns_per_second:.1f}/s",
              20,
              10,
              SCREEN_HEIGHT - 50,
              WHITE,
              rect_background=BLACK)
    player_fire_rate_text = (f"Fire Rate: {FPS / player.fire_interval_frames:.1f}/s "
                             f"(Spread: {player.current_bullet_spread_degrees:.0f}°)")
    draw_text(surface,
              player_fire_rate_text,
              20,
              10,
              SCREEN_HEIGHT - 25,
              WHITE,
              rect_background=BLACK)


class PausedState(State):
  """The pause overlay: stats and Resume/Main-Menu options."""

  pause_menu_options: ClassVar[OptionList] = ["Resume", "Main Menu"]

  def __init__(self, ctx: FSMContext) -> None:
    super().__init__(ctx)
    self.selected_idx: int = 0

  def on_enter(self, current_time_ms: int) -> None:
    """Bank the play-time segment so far and reset the menu selection."""
    segment_duration = current_time_ms - self.ctx.world.current_segment_start_time_ms
    self.ctx.world.total_active_play_time_ms += segment_duration
    self.selected_idx = 0

  def _select_option(self, option_text: str, current_time_ms: int) -> State | None:
    """Resume (-> playing, fresh=False) or return to the main menu."""
    if option_text == "Resume":
      return PlayingState(self.ctx, fresh=False)
    if option_text == "Main Menu":
      return MenuState(self.ctx)
    return None

  def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int],
                   current_time_ms: int) -> State | None:
    if event.type == pygame.KEYDOWN:
      if event.key == pygame.K_ESCAPE:
        return PlayingState(self.ctx, fresh=False)
      if event.key == pygame.K_UP or event.key == pygame.K_w:
        self.selected_idx = (self.selected_idx - 1) % len(self.pause_menu_options)
      elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
        self.selected_idx = (self.selected_idx + 1) % len(self.pause_menu_options)
      elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
        return self._select_option(self.pause_menu_options[self.selected_idx], current_time_ms)
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      for i, option_text in enumerate(self.pause_menu_options):
        if option_text in self._rects_from_last and self._rects_from_last[
            option_text].collidepoint(mouse_pos):
          self.selected_idx = i
          return self._select_option(option_text, current_time_ms)
    return None

  def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int],
           current_time_ms: int) -> None:
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))
    draw_text(surface,
              "Game Paused",
              72,
              SCREEN_WIDTH // 2,
              int(SCREEN_HEIGHT * 0.2),
              YELLOW,
              center_aligned=True)
    self._draw_stats_and_menu(surface, mouse_pos)

  def _draw_stats_and_menu(self, surface: pygame.Surface, mouse_pos: tuple[int, int]) -> None:
    """Draw the shared pause/game-over stats block and the options menu."""
    world = self.ctx.world
    display_time_ms = world.total_active_play_time_ms
    time_played_seconds = display_time_ms / 1000.0
    stats_y_start = int(SCREEN_HEIGHT * 0.35)
    stats_font_size = 28
    draw_text(surface,
              f"Time Played: {time_played_seconds:.1f}s",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start,
              WHITE,
              center_aligned=True)
    draw_text(surface,
              f"Enemies Killed: {world.enemies_killed_session}",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start + 35,
              WHITE,
              center_aligned=True)
    draw_text(surface,
              f"Boosts Picked Up: {world.powerups_collected_session}",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start + 70,
              WHITE,
              center_aligned=True)
    score_label = "Current Score: "
    draw_text(surface,
              f"{score_label}{world.score}",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start + 105,
              YELLOW,
              center_aligned=True)
    self._draw_menu_items(surface, mouse_pos)

  def _draw_menu_items(self, surface: pygame.Surface, mouse_pos: tuple[int, int]) -> None:
    """Draw this state's option list and cache the rects for next frame's hover."""
    menu_y_start_pos = int(SCREEN_HEIGHT * 0.65)
    menu_items_x_pos = SCREEN_WIDTH // 2
    for i, option_text_str in enumerate(self.pause_menu_options):
      is_keyboard_selected = (i == self.selected_idx)
      is_mouse_hovered = (option_text_str in self._rects_from_last
                          and self._rects_from_last[option_text_str].collidepoint(mouse_pos))
      is_active_for_draw = is_keyboard_selected or is_mouse_hovered
      rect = draw_text_menu_item(surface,
                                 option_text_str,
                                 menu_items_x_pos,
                                 menu_y_start_pos + i * MENU_ITEM_SPACING,
                                 MENU_ITEM_FONT_SIZE,
                                 MENU_TEXT_COLOR,
                                 is_active_for_draw,
                                 is_centered=True)
      self._rects_drawn[option_text_str] = rect


class GameOverState(State):
  """The game-over overlay: final stats and a single Main-Menu option.

  Renders the same stats block as the pause overlay but with a "Game Over"
  title in red, a larger "Final Score:" line, and a single option. ``on_enter``
  just resets the selection -- the leaderboard save + play-time banking happen
  in :meth:`PlayingState.update` at the moment of death (matching the legacy
  death block ordering).
  """

  game_over_menu_options: ClassVar[OptionList] = ["Main Menu"]

  def __init__(self, ctx: FSMContext) -> None:
    super().__init__(ctx)
    self.selected_idx: int = 0

  def on_enter(self, current_time_ms: int) -> None:
    """Reset the menu selection (the death-side effects already ran in PlayingState)."""
    self.selected_idx = 0

  def handle_event(self, event: pygame.event.Event, mouse_pos: tuple[int, int],
                   current_time_ms: int) -> State | None:
    if event.type == pygame.KEYDOWN:
      if (event.key == pygame.K_ESCAPE or event.key == pygame.K_m or event.key == pygame.K_RETURN
          or event.key == pygame.K_SPACE):
        return MenuState(self.ctx)
    elif (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
          and self.game_over_menu_options[0] in self._rects_from_last
          and self._rects_from_last[self.game_over_menu_options[0]].collidepoint(mouse_pos)):
      return MenuState(self.ctx)
    return None

  def draw(self, surface: pygame.Surface, mouse_pos: tuple[int, int],
           current_time_ms: int) -> None:
    world = self.ctx.world
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    surface.blit(overlay, (0, 0))
    draw_text(surface,
              "Game Over",
              72,
              SCREEN_WIDTH // 2,
              int(SCREEN_HEIGHT * 0.2),
              RED,
              center_aligned=True)
    display_time_ms = world.total_active_play_time_ms
    time_played_seconds = display_time_ms / 1000.0
    stats_y_start = int(SCREEN_HEIGHT * 0.35)
    stats_font_size = 28
    draw_text(surface,
              f"Time Played: {time_played_seconds:.1f}s",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start,
              WHITE,
              center_aligned=True)
    draw_text(surface,
              f"Enemies Killed: {world.enemies_killed_session}",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start + 35,
              WHITE,
              center_aligned=True)
    draw_text(surface,
              f"Boosts Picked Up: {world.powerups_collected_session}",
              stats_font_size,
              SCREEN_WIDTH // 2,
              stats_y_start + 70,
              WHITE,
              center_aligned=True)
    draw_text(surface,
              f"Final Score: {world.score}",
              stats_font_size + 4,
              SCREEN_WIDTH // 2,
              stats_y_start + 105,
              YELLOW,
              center_aligned=True)
    menu_y_start_pos = int(SCREEN_HEIGHT * 0.65)
    menu_items_x_pos = SCREEN_WIDTH // 2
    for i, option_text_str in enumerate(self.game_over_menu_options):
      is_keyboard_selected = (i == self.selected_idx)
      is_mouse_hovered = (option_text_str in self._rects_from_last
                          and self._rects_from_last[option_text_str].collidepoint(mouse_pos))
      is_active_for_draw = is_keyboard_selected or is_mouse_hovered
      rect = draw_text_menu_item(surface,
                                 option_text_str,
                                 menu_items_x_pos,
                                 menu_y_start_pos + i * MENU_ITEM_SPACING,
                                 MENU_ITEM_FONT_SIZE,
                                 MENU_TEXT_COLOR,
                                 is_active_for_draw,
                                 is_centered=True)
      self._rects_drawn[option_text_str] = rect
