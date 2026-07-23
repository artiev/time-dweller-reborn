"""Time Dweller -- a tiny retro arcade shooter (pygame).

A player runs and guns against enemies that only move when the player
moves. This single module holds the constants, helpers, entity classes,
and the main loop. Run with `python dweller.py`.
"""

import os
import random
import sys

import pygame

# --- Logging ---
# Logging lives in time_dweller.log; re-exported here so dweller.py stays the
# import surface during the refactor (call sites use configure_logging(),
# _log_saves, _log_audio). The rich imports (Console, Text) are no longer
# needed directly in this file.
from time_dweller.log import (  # noqa: F401  (facade re-export)
  _log_audio, _log_saves, configure_logging, get_logger,
)

# --- Constants ---
# Constants live in time_dweller.config; re-exported here so dweller.py
# stays the import surface during the refactor (tests and call sites read
# them off this module). The logging constants (_LOG_*, _console) stay
# local until the log module is extracted.
from time_dweller.config import *  # noqa: F401,F403  (facade re-export)
from time_dweller.world import World  # noqa: F401  (facade re-export)


# --- Helper Functions ---
# Text rendering (draw_text, draw_text_menu_item) lives in
# time_dweller.rendering.text; re-exported here so dweller.py stays the import
# surface during the refactor.
from time_dweller.rendering.text import (  # noqa: F401  (facade re-export)
  draw_text, draw_text_menu_item,
)

  # --- Data Handling Functions ---
# Persistence (leaderboard + last-player name, atomic JSON writes) lives in
# time_dweller.persistence; re-exported here so dweller.py stays the import
# surface during the refactor.
from time_dweller.persistence import (  # noqa: F401  (facade re-export)
  _atomic_write_json, add_score_to_leaderboard, load_last_player_name,
  load_leaderboard, save_last_player_name, save_leaderboard,
)

    # --- Map Generation and Drawing ---
# Map generation/lookup/drawing lives in time_dweller.rendering.map; the HUD
# health bar in time_dweller.rendering.hud. Re-exported here so dweller.py
# stays the import surface during the refactor.
from time_dweller.rendering.hud import draw_health_bar  # noqa: F401  (facade)
from time_dweller.rendering.map import (  # noqa: F401  (facade re-export)
  draw_map_on_surface, generate_map_data, get_tile_biome,
)

    # --- Entity Classes ---
# The gameplay entities (Player, Enemy, Bullet, FireRatePowerUp, Explosion,
# PermanentSplatterMark, DustParticle, RippleParticle) live in
# time_dweller.entities; re-exported here so dweller.py stays the import
# surface during the refactor (tests and main() construct them off this
# module). Each class takes a `world` arg and reads shared state off it.
from time_dweller.entities import (  # noqa: F401  (facade re-export)
  Bullet, DustParticle, Enemy, Explosion, FireRatePowerUp,
  PermanentSplatterMark, Player, RippleParticle,
)


def main():
  """Run the Time Dweller game: init, state machine, and main loop."""
  # --- Pygame Initialization ---
  configure_logging()
  try:
    pygame.init()
    pygame.mixer.init()
  except pygame.error as e:
  # Preflight failure: a required subsystem won't start. Surface the reason
  # to the developer on stderr and exit non-zero (behaviour section 5).
    print(f"Fatal: pygame initialization failed: {e}", file=sys.stderr)
    sys.exit(1)
  screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
  pygame.display.set_caption(GAME_TITLE)
  clock = pygame.time.Clock()
  world = World()

  # --- Game Variables ---
  game_state = STATE_MENU
  current_player_name = load_last_player_name()
  input_active = False
  leaderboard = load_leaderboard()
  menu_background_map_data = generate_map_data()
  world.map_data = generate_map_data()

  all_sprites = pygame.sprite.Group()
  enemies = pygame.sprite.Group()
  bullets = pygame.sprite.Group()
  powerups = pygame.sprite.Group()
  explosions = pygame.sprite.Group()
  permanent_splatters = pygame.sprite.Group()
  dust_particles = pygame.sprite.Group()
  ripple_particles = pygame.sprite.Group()
  # The three groups that Player/Enemy update spawn particles into are mirrored
  # onto the World so entities (which hold a `world` ref) add to the same groups
  # main() draws. The other five stay as main() locals until main() thins.
  world.all_sprites = all_sprites
  world.dust_particles = dust_particles
  world.ripple_particles = ripple_particles

  player = Player(world)

  # Gameplay Statistics (reset per round)
  enemies_killed_session = 0
  powerups_collected_session = 0
  total_active_play_time_ms = 0 
  current_segment_start_time_ms = 0 
  world.enemy_speed_factor = 1.0  # Round factor for enemy speed increase

  score = 0
  game_frame_counter = 0
  enemy_spawn_timer_frames = 0.0
  current_enemy_spawn_interval_frames = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
  next_powerup_spawn_time_ms = 0

  # Menu Variables
  main_menu_options = ["Start New Game", "Exit"]
  pause_menu_options = ["Resume", "Main Menu"]
  game_over_menu_options = ["Main Menu"]
  selected_menu_option_idx = 0
  rects_drawn_this_frame_menu = {} 


  # --- Music ---
  try:
    if os.path.exists(MUSIC_FILE):
      pygame.mixer.music.load(MUSIC_FILE)
      _log_audio.info(f"Loaded music '{MUSIC_FILE}'.")
    else:
      _log_audio.warning(f"Music '{MUSIC_FILE}' not found; running silent.")
  except pygame.error as e:
    _log_audio.error(f"Could not load music: {e}")

    # --- Main Game Loop ---
  running = True
  while running:
    dt = clock.tick(FPS) / 1000.0
    if dt == 0: dt = 1/FPS
    world.dt = dt

    current_time_ms = pygame.time.get_ticks()
    mouse_pos = pygame.mouse.get_pos()

    rects_from_last_menu_draw = rects_drawn_this_frame_menu.copy()
    rects_drawn_this_frame_menu.clear() 

    # --- Event Handling ---
    for event in pygame.event.get():
      if event.type == pygame.QUIT: running = False

      if game_state == STATE_MENU:
        if event.type == pygame.KEYDOWN:
          if event.key == pygame.K_UP or event.key == pygame.K_w:
            selected_menu_option_idx = (selected_menu_option_idx - 1) % len(main_menu_options)
          elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
            selected_menu_option_idx = (selected_menu_option_idx + 1) % len(main_menu_options)
          elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
            if main_menu_options[selected_menu_option_idx] == "Start New Game":
              game_state = STATE_GET_NAME; input_active = True; selected_menu_option_idx = 0 
            elif main_menu_options[selected_menu_option_idx] == "Exit":
              running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
          for i, option_text in enumerate(main_menu_options):
            if option_text in rects_from_last_menu_draw and rects_from_last_menu_draw[option_text].collidepoint(mouse_pos):
              selected_menu_option_idx = i 
              if option_text == "Start New Game":
                game_state = STATE_GET_NAME; input_active = True; selected_menu_option_idx = 0
              elif option_text == "Exit":
                running = False
              break 

      elif game_state == STATE_GET_NAME:
        if event.type == pygame.KEYDOWN:
          if input_active:
            if event.key == pygame.K_RETURN:
              if current_player_name.strip() == "": current_player_name = "Player"
              save_last_player_name(current_player_name)
              game_state = STATE_PLAYING
              all_sprites.empty(); enemies.empty(); bullets.empty(); powerups.empty(); explosions.empty(); permanent_splatters.empty(); dust_particles.empty(); ripple_particles.empty()
              player.reset(); all_sprites.add(player)
              score = 0; game_frame_counter = 0; enemy_spawn_timer_frames = 0.0
              enemies_killed_session = 0; powerups_collected_session = 0 
              total_active_play_time_ms = 0 
              current_segment_start_time_ms = current_time_ms 
              world.enemy_speed_factor = 1.0 
              current_enemy_spawn_interval_frames = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
              world.map_data = generate_map_data()
              next_powerup_spawn_time_ms = current_time_ms + random.randint(POWERUP_SPAWN_MIN_INTERVAL_MS, POWERUP_SPAWN_MAX_INTERVAL_MS)
            elif event.key == pygame.K_BACKSPACE: current_player_name = current_player_name[:-1]
            else:
              if len(current_player_name) < 15: current_player_name += event.unicode
          elif event.key == pygame.K_RETURN: 
            if current_player_name.strip() == "": current_player_name = "Player"
            save_last_player_name(current_player_name)
            game_state = STATE_PLAYING
            all_sprites.empty(); enemies.empty(); bullets.empty(); powerups.empty(); explosions.empty(); permanent_splatters.empty(); dust_particles.empty(); ripple_particles.empty()
            player.reset(); all_sprites.add(player)
            score = 0; game_frame_counter = 0; enemy_spawn_timer_frames = 0.0
            enemies_killed_session = 0; powerups_collected_session = 0
            total_active_play_time_ms = 0
            current_segment_start_time_ms = current_time_ms
            world.enemy_speed_factor = 1.0 
            current_enemy_spawn_interval_frames = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
            world.map_data = generate_map_data()
            next_powerup_spawn_time_ms = current_time_ms + random.randint(POWERUP_SPAWN_MIN_INTERVAL_MS, POWERUP_SPAWN_MAX_INTERVAL_MS)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
          input_box_rect_get_name = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 25, 300, 50)
          if input_box_rect_get_name.collidepoint(mouse_pos): input_active = True
          else: input_active = False

      elif game_state == STATE_PLAYING:
        if event.type == pygame.KEYDOWN:
          if event.key == pygame.K_ESCAPE:
            game_state = STATE_PAUSED
            segment_duration = current_time_ms - current_segment_start_time_ms
            total_active_play_time_ms += segment_duration
            selected_menu_option_idx = 0 

      elif game_state == STATE_PAUSED:
        if event.type == pygame.KEYDOWN:
          if event.key == pygame.K_ESCAPE: 
            game_state = STATE_PLAYING
            current_segment_start_time_ms = current_time_ms 
          elif event.key == pygame.K_UP or event.key == pygame.K_w:
            selected_menu_option_idx = (selected_menu_option_idx - 1) % len(pause_menu_options)
          elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
            selected_menu_option_idx = (selected_menu_option_idx + 1) % len(pause_menu_options)
          elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
            if pause_menu_options[selected_menu_option_idx] == "Resume":
              game_state = STATE_PLAYING
              current_segment_start_time_ms = current_time_ms 
            elif pause_menu_options[selected_menu_option_idx] == "Main Menu":
              game_state = STATE_MENU; menu_background_map_data = generate_map_data(); selected_menu_option_idx = 0
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
          for i, option_text in enumerate(pause_menu_options):
            if option_text in rects_from_last_menu_draw and rects_from_last_menu_draw[option_text].collidepoint(mouse_pos):
              selected_menu_option_idx = i
              if option_text == "Resume":
                game_state = STATE_PLAYING
                current_segment_start_time_ms = current_time_ms
              elif option_text == "Main Menu":
                game_state = STATE_MENU; menu_background_map_data = generate_map_data(); selected_menu_option_idx = 0
              break

      elif game_state == STATE_GAME_OVER:
        if event.type == pygame.KEYDOWN:
          if event.key == pygame.K_ESCAPE or event.key == pygame.K_m or event.key == pygame.K_RETURN or event.key == pygame.K_SPACE: 
            game_state = STATE_MENU; menu_background_map_data = generate_map_data(); selected_menu_option_idx = 0 
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
          if game_over_menu_options[0] in rects_from_last_menu_draw and rects_from_last_menu_draw[game_over_menu_options[0]].collidepoint(mouse_pos):
            game_state = STATE_MENU; menu_background_map_data = generate_map_data(); selected_menu_option_idx = 0

            # --- Game State Drawing & Logic ---
    if game_state == STATE_MENU:
      screen.fill(BLACK)
      draw_map_on_surface(screen, menu_background_map_data)
      title_x_pos = SCREEN_WIDTH * 0.25 
      menu_items_x_pos = SCREEN_WIDTH * 0.05 
      draw_text(screen, GAME_TITLE, 60, title_x_pos, SCREEN_HEIGHT * 0.15, YELLOW, center_aligned=True, rect_background=(0,0,0,180))
      if not pygame.mixer.music.get_busy() and os.path.exists(MUSIC_FILE):
        try: pygame.mixer.music.play(-1)
        except pygame.error as e: _log_audio.error(f"Could not play music: {e}")
      menu_y_start_pos = SCREEN_HEIGHT * 0.35
      for i, option_text_str in enumerate(main_menu_options):
        is_keyboard_selected = (i == selected_menu_option_idx)
        is_mouse_hovered = (option_text_str in rects_from_last_menu_draw and 
                            rects_from_last_menu_draw[option_text_str].collidepoint(mouse_pos))
        is_active_for_draw = is_keyboard_selected or is_mouse_hovered
        rect = draw_text_menu_item(screen, option_text_str, menu_items_x_pos, menu_y_start_pos + i * MENU_ITEM_SPACING, 
                                   MENU_ITEM_FONT_SIZE, MENU_TEXT_COLOR, is_active_for_draw, is_centered=False)
        rects_drawn_this_frame_menu[option_text_str] = rect
      leaderboard_x_pos = SCREEN_WIDTH * 0.75
      draw_text(screen, "Leaderboard:", 36, leaderboard_x_pos, SCREEN_HEIGHT * 0.15, LIGHT_BLUE, center_aligned=True, rect_background=(0,0,0,128))
      if leaderboard:
        for i, entry in enumerate(leaderboard):
          draw_text(screen, f"{i+1}. {entry['name']}: {entry['score']}", 28, leaderboard_x_pos, SCREEN_HEIGHT * 0.25 + i * 45, WHITE, center_aligned=True, rect_background=(0,0,0,100))
      else:
        draw_text(screen, "No scores yet!", 28, leaderboard_x_pos, SCREEN_HEIGHT * 0.25 + 15, GRAY, center_aligned=True, rect_background=(0,0,0,100))

    elif game_state == STATE_GET_NAME:
      screen.fill(BLACK)
      draw_text(screen, "Enter Your Name:", 48, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, WHITE, center_aligned=True)
      input_box_rect_get_name = pygame.Rect(SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 25, 300, 50)
      box_color = LIGHT_BLUE if input_active else WHITE
      pygame.draw.rect(screen, box_color, input_box_rect_get_name, 2)
      name_text_surface = pygame.font.Font(None, 40).render(current_player_name, True, WHITE)
      name_text_y_pos = input_box_rect_get_name.y + (input_box_rect_get_name.height - name_text_surface.get_height()) // 2
      screen.blit(name_text_surface, (input_box_rect_get_name.x + 5, name_text_y_pos))
      draw_text(screen, "Press Enter to Start", 30, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50, GRAY, center_aligned=True)

    elif game_state == STATE_PLAYING:
      game_frame_counter += 1
      player_moved_this_frame = False
      keys = pygame.key.get_pressed()
      player_dx, player_dy = 0,0
      if keys[pygame.K_w] or keys[pygame.K_UP]: player_dy = -1
      if keys[pygame.K_s] or keys[pygame.K_DOWN]: player_dy = 1
      if keys[pygame.K_a] or keys[pygame.K_LEFT]: player_dx = -1
      if keys[pygame.K_d] or keys[pygame.K_RIGHT]: player_dx = 1

      if player.update(player_dx, player_dy): player_moved_this_frame = True
      if player_moved_this_frame and player.current_health > 0:
        player.attempt_shoot(game_frame_counter, mouse_pos, all_sprites, bullets)

      current_enemy_spawn_interval_frames *= (1.0 - (ENEMY_SPAWN_RATE_INCREASE_PER_SECOND * dt))
      current_enemy_spawn_interval_frames = max(current_enemy_spawn_interval_frames, FPS / 10)
      enemy_spawn_timer_frames += FPS * dt 
      if enemy_spawn_timer_frames >= current_enemy_spawn_interval_frames and len(enemies) < MAX_ENEMIES:
        new_enemy = Enemy(world); all_sprites.add(new_enemy); enemies.add(new_enemy)
        enemy_spawn_timer_frames = 0.0

      if current_time_ms >= next_powerup_spawn_time_ms:
        if not any(isinstance(s, FireRatePowerUp) for s in powerups):
          pu_x = random.randint(POWERUP_ICON_RADIUS, SCREEN_WIDTH - POWERUP_ICON_RADIUS)
          pu_y = random.randint(POWERUP_ICON_RADIUS, SCREEN_HEIGHT - POWERUP_ICON_RADIUS)
          new_powerup = FireRatePowerUp(world, (pu_x, pu_y))
          all_sprites.add(new_powerup); powerups.add(new_powerup)
        next_powerup_spawn_time_ms = current_time_ms + random.randint(POWERUP_SPAWN_MIN_INTERVAL_MS, POWERUP_SPAWN_MAX_INTERVAL_MS)

      bullets.update(); powerups.update(); explosions.update(); dust_particles.update(); ripple_particles.update(); permanent_splatters.update() # Added permanent_splatters update
      if player_moved_this_frame:
        for enemy_obj in enemies: enemy_obj.update(player.pos)

      collected_powerups = pygame.sprite.spritecollide(player, powerups, True, pygame.sprite.collide_circle)
      for p_up in collected_powerups: 
        p_up.apply_effect(player)
        powerups_collected_session +=1

      for bullet_obj in list(bullets):
        hit_enemies_list = pygame.sprite.spritecollide(bullet_obj, enemies, False, pygame.sprite.collide_circle)
        if hit_enemies_list:
          enemy_hit = hit_enemies_list[0]
          if enemy_hit.alive():
            if enemy_hit.take_damage(1, all_sprites, explosions, permanent_splatters, bullet_obj.direction):
              score += 10
              enemies_killed_session +=1
            bullet_obj.kill()

      if player.current_health > 0:
        collided_enemies_with_player = pygame.sprite.spritecollide(player, enemies, False, pygame.sprite.collide_circle)
        for enemy_collided in collided_enemies_with_player:
          player.take_damage(1)
          if enemy_collided.alive():
            if enemy_collided.take_damage(enemy_collided.max_health + 1, all_sprites, explosions, permanent_splatters, None):
              enemies_killed_session +=1 
          if player.current_health <= 0:
            segment_duration = current_time_ms - current_segment_start_time_ms
            total_active_play_time_ms += segment_duration
            leaderboard = add_score_to_leaderboard(current_player_name, score, leaderboard)
            save_leaderboard(leaderboard)
            game_state = STATE_GAME_OVER
            selected_menu_option_idx = 0 
            break 

      screen.fill(BLACK)
      draw_map_on_surface(screen, world.map_data)
      all_sprites.draw(screen) 
      if player.current_health > 0: 
        player.draw_bullet_spread_lines(screen, mouse_pos)
      player.draw_player_health_bar(screen)
      for enemy_obj in enemies: 
        if enemy_obj.alive(): enemy_obj.draw_health_bar(screen)

      draw_text(screen, f"Score: {score}", 30, SCREEN_WIDTH - 120, 10, WHITE, rect_background=(0,0,0,100))
      spawns_per_second = FPS / current_enemy_spawn_interval_frames
      draw_text(screen, f"Spawn: {spawns_per_second:.1f}/s", 20, 10, SCREEN_HEIGHT - 50, WHITE, rect_background=BLACK)
      player_fire_rate_text = f"Fire Rate: {FPS/player.fire_interval_frames:.1f}/s (Spread: {player.current_bullet_spread_degrees:.0f}°)"
      draw_text(screen, player_fire_rate_text, 20, 10, SCREEN_HEIGHT - 25, WHITE, rect_background=BLACK)

    elif game_state == STATE_PAUSED or game_state == STATE_GAME_OVER:
      overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
      overlay.fill((0, 0, 0, 180)) 
      screen.blit(overlay, (0,0))
      title_text = "Game Paused" if game_state == STATE_PAUSED else "Game Over"
      current_options_list = pause_menu_options if game_state == STATE_PAUSED else game_over_menu_options
      draw_text(screen, title_text, 72, SCREEN_WIDTH // 2, SCREEN_HEIGHT * 0.2, RED if game_state == STATE_GAME_OVER else YELLOW, center_aligned=True)
      display_time_ms = total_active_play_time_ms
      time_played_seconds = display_time_ms / 1000.0
      stats_y_start = SCREEN_HEIGHT * 0.35
      stats_font_size = 28
      draw_text(screen, f"Time Played: {time_played_seconds:.1f}s", stats_font_size, SCREEN_WIDTH // 2, stats_y_start, WHITE, center_aligned=True)
      draw_text(screen, f"Enemies Killed: {enemies_killed_session}", stats_font_size, SCREEN_WIDTH // 2, stats_y_start + 35, WHITE, center_aligned=True)
      draw_text(screen, f"Boosts Picked Up: {powerups_collected_session}", stats_font_size, SCREEN_WIDTH // 2, stats_y_start + 70, WHITE, center_aligned=True)
      # Display current score in Pause Menu, and Final Score in Game Over
      score_label = "Current Score: " if game_state == STATE_PAUSED else "Final Score: "
      score_y_offset = 105 # Shared y-offset for score line
      score_font_size_mod = 0 if game_state == STATE_PAUSED else 4 # Slightly larger for final score
      draw_text(screen, f"{score_label}{score}", stats_font_size + score_font_size_mod, SCREEN_WIDTH // 2, stats_y_start + score_y_offset, YELLOW, center_aligned=True)

      menu_y_start_pos = SCREEN_HEIGHT * 0.65
      menu_items_x_pos = SCREEN_WIDTH // 2 
      for i, option_text_str in enumerate(current_options_list):
        is_keyboard_selected = (i == selected_menu_option_idx)
        is_mouse_hovered = (option_text_str in rects_from_last_menu_draw and rects_from_last_menu_draw[option_text_str].collidepoint(mouse_pos))
        is_active_for_draw = is_keyboard_selected or is_mouse_hovered
        rect = draw_text_menu_item(screen, option_text_str, menu_items_x_pos, menu_y_start_pos + i * MENU_ITEM_SPACING, 
                                   MENU_ITEM_FONT_SIZE, MENU_TEXT_COLOR, is_active_for_draw, is_centered=True)
        rects_drawn_this_frame_menu[option_text_str] = rect

    pygame.display.flip()

  save_last_player_name(current_player_name)
  pygame.quit()


if __name__ == "__main__":
  main()
