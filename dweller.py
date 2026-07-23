"""Time Dweller -- a tiny retro arcade shooter (pygame).

A player runs and guns against enemies that only move when the player
moves. This single module holds the constants, helpers, entity classes,
and the main loop. Run with `python dweller.py`.
"""

import json
import logging
import math
import os
import random
import sys

import pygame
from rich.console import Console
from rich.text import Text

# --- Logging ---
# One logging style, configured once at startup via configure_logging() and
# re-callable (it clears existing handlers so toggling verbosity never stacks).
# Format: "<symbol> <feature> . <message>" -- a coloured severity symbol, the
# short feature name (the logger suffix after "time_dweller."), and the
# message. Rendered via rich with highlight=False so messages aren't
# auto-styled. See agent-behaviour.md section 5.
_LOG_PARENT = "time_dweller"
_LOG_SYMBOL = {
  logging.DEBUG: "·", logging.INFO: "·",
  logging.WARNING: "⚠", logging.ERROR: "✗", logging.CRITICAL: "✗",
}
_LOG_STYLE = {
  logging.DEBUG: "dim", logging.INFO: "dim",
  logging.WARNING: "yellow", logging.ERROR: "bold red",
  logging.CRITICAL: "bold red",
}
_console = Console(highlight=False)


def _feature_name(record):
  """Return the short feature name from a log record's logger name."""
  prefix = _LOG_PARENT + "."
  return record.name[len(prefix):] if record.name.startswith(prefix) else record.name


class _RichFeatureHandler(logging.Handler):
  """Renders "<symbol> <feature> . <message>" via rich, colouring the symbol."""

  def __init__(self, verbose=False):
    super().__init__(logging.DEBUG if verbose else logging.INFO)
    self.setFormatter(logging.Formatter("%(message)s"))

  def emit(self, record):
    try:
      text = Text(f"{_LOG_SYMBOL.get(record.levelno, '·')} "
                  f"{_feature_name(record)} · {self.format(record)}")
      text.stylize(_LOG_STYLE.get(record.levelno, "dim"), 0, 1)
      _console.print(text)
    except Exception:
      self.handleError(record)


def configure_logging(verbose=False):
  """Install the single rich handler on the time_dweller logger. Re-callable."""
  logger = logging.getLogger(_LOG_PARENT)
  logger.setLevel(logging.DEBUG if verbose else logging.INFO)
  for handler in list(logger.handlers):
    logger.removeHandler(handler)
  logger.addHandler(_RichFeatureHandler(verbose=verbose))
  logger.propagate = False
  return logger


def get_logger(feature):
  """Return a feature logger under the time_dweller parent."""
  return logging.getLogger(f"{_LOG_PARENT}.{feature}")


_log_saves = get_logger("saves")
_log_audio = get_logger("audio")


# --- Constants ---
# Screen and Game settings
SCREEN_WIDTH = 1200 
SCREEN_HEIGHT = 800
FPS = 60
GAME_TITLE = "Time Dweller"

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
DARK_RED = (139, 0, 0) # Used for health bar background and permanent splatters
ORANGE = (255, 165, 0) # For 2HP enemies
YELLOW = (255, 255, 0) # For 1HP enemies, bullets, and AIM LINES
GREEN = (0, 255, 0)
DARK_GREEN = (0, 100, 0) # For power-up circle
BLUE = (0, 0, 255) # Player color
LIGHT_BLUE = (173, 216, 230) # UI text color
GRAY = (128, 128, 128)
SAND_DUST_COLOR = (200, 170, 130, 150) # Tan with alpha for dust
WATER_RIPPLE_COLOR = (150, 180, 255, 100) # Light blue with alpha for ripples


# Player settings
PLAYER_RADIUS = 10
PLAYER_ORIGINAL_SPEED = 7 
PLAYER_MAX_HEALTH = 5
INITIAL_PLAYER_SHOTS_PER_SECOND = 5.0 
PLAYER_BASE_BULLET_SPREAD_DEGREES = 5.0 
PLAYER_SPREAD_INCREASE_PER_BOOST = 1.0 
PLAYER_AIM_LINE_LENGTH = 150 
PLAYER_AIM_LINE_DOTS = 15 

# Enemy settings
ENEMY_RADIUS = 8
ENEMY_ORIGINAL_SPEED = 1.5 
INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES = 120 
MAX_ENEMIES = 15 
ENEMY_MIN_HEALTH = 1
ENEMY_MAX_HEALTH = 3
ENEMY_SPAWN_RATE_INCREASE_PER_SECOND = 0.01 
ENEMY_SPEED_INCREASE_PER_BOOST = 0.07 # 7% increase

# Bullet settings
BULLET_RADIUS = 5
BULLET_SPEED = 15 

# Power-up settings (Fire Rate Boost)
POWERUP_FIRE_RATE_BOOST_AMOUNT = 0.85 
POWERUP_LIFESPAN_MS = 6000 
POWERUP_BLINK_START_OFFSET_MS = 1000 
POWERUP_BLINK_INTERVAL_MS = 200 
POWERUP_SPAWN_MIN_INTERVAL_MS = 5000 
POWERUP_SPAWN_MAX_INTERVAL_MS = 15000 
POWERUP_ICON_RADIUS = 10 
POWERUP_GLOW_COLOR = (*YELLOW, 70) # Yellow with some transparency for glow
POWERUP_GLOW_PULSE_FREQUENCY_HZ = 0.75 # How many full pulses per second
POWERUP_GLOW_MAX_EXTRA_RADIUS = 4 # Max pixels glow expands beyond icon

# Explosion settings
EXPLOSION_DURATION_FRAMES = 20 
EXPLOSION_MAX_RADIUS = 30 

# --- Permanent Blood Splatter Settings ---
PERMANENT_SPLATTER_COUNT = 10 
PERMANENT_SPLATTER_MIN_SIZE = 1   
PERMANENT_SPLATTER_MAX_SIZE = 3   
PERMANENT_SPLATTER_MAX_OFFSET_RADIUS = ENEMY_RADIUS * 3.5 
PERMANENT_SPLATTER_WATER_LIFESPAN_MS = 500 # Lifespan on water

# Biome Interaction Particle Settings
DUST_PARTICLE_COUNT_PER_STEP = 2
DUST_PARTICLE_LIFESPAN_MS = 300
DUST_PARTICLE_SPEED_MAX = 1.0
DUST_PARTICLE_SIZE = 2

RIPPLE_PARTICLE_COUNT_PER_STEP = 1
RIPPLE_PARTICLE_LIFESPAN_MS = 600
RIPPLE_EXPAND_SPEED = 0.3
RIPPLE_MAX_RADIUS = 15
RIPPLE_INITIAL_ALPHA = 100

# File paths for persistent data
LEADERBOARD_FILE = "time_dweller_leaderboard.json"
LAST_PLAYER_FILE = "time_dweller_last_player.json"
MUSIC_FILE = "your_8bit_music.ogg" 

# Game States
STATE_MENU = "menu"
STATE_GET_NAME = "get_name" 
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_PAUSED = "paused" 

# Map and Biome Constants
TILE_SIZE = 40 
MAP_WIDTH_TILES = SCREEN_WIDTH // TILE_SIZE 
MAP_HEIGHT_TILES = SCREEN_HEIGHT // TILE_SIZE 
BIOME_GRASSLAND = 0
BIOME_SAND = 1
BIOME_WATER = 2
BIOME_COLORS = {
    BIOME_GRASSLAND: (50, 150, 50), 
    BIOME_SAND: (210, 180, 140),    
    BIOME_WATER: (100, 149, 237)  
}
BIOME_SPEED_MODIFIERS = {
    BIOME_GRASSLAND: 1.0, 
    BIOME_SAND: 0.75,     
    BIOME_WATER: 0.5      
}
# Texture/detail colors for biomes (static visual details)
GRASS_DETAIL_COLOR = (40, 120, 40)
SAND_DETAIL_COLOR = (190, 160, 120)
WATER_DETAIL_COLOR = (120, 169, 255, 100) # With alpha for blending

# Health Bar Constants
UI_PLAYER_HEALTH_BAR_X = 10
UI_PLAYER_HEALTH_BAR_Y = 10
UI_PLAYER_HEALTH_BAR_WIDTH = 150
UI_PLAYER_HEALTH_BAR_HEIGHT = 20
UI_PLAYER_HEALTH_TEXT_SIZE = 16
ENEMY_HP_BAR_ACTUAL_HEIGHT = 7  
HP_BAR_PADDING_ABOVE_SPRITE = 3 

# Menu Settings
MENU_ITEM_FONT_SIZE = 40
MENU_ITEM_SPACING = 60
MENU_TEXT_COLOR = WHITE
MENU_HIGHLIGHT_COLOR = GREEN
MENU_BACKGROUND_ALPHA = 128 


# --- Helper Functions ---
def draw_text_menu_item(surface, text, x, y, size, color, is_active, is_centered=False, background_color=BLACK, background_alpha=MENU_BACKGROUND_ALPHA):
    """Draws a menu item, highlighting if active, and returns its collision rectangle."""
    prefix = "> " if is_active else "  "
    final_text = prefix + text
    final_color = MENU_HIGHLIGHT_COLOR if is_active else color
    font = pygame.font.Font(None, size)
    text_surf = font.render(final_text, True, final_color)
    text_rect = text_surf.get_rect() 
    if is_centered: text_rect.center = (x, y)
    else: text_rect.topleft = (x, y) 
    bg_rect_inflated = text_rect.inflate(10, 5) 
    if background_color:
        bg_surface = pygame.Surface(bg_rect_inflated.size, pygame.SRCALPHA)
        bg_surface.fill((*background_color[:3], background_alpha)) 
        surface.blit(bg_surface, bg_rect_inflated.topleft)
    surface.blit(text_surf, text_rect)
    return text_rect 

def draw_text(surface, text, size, x, y, color=WHITE, font_name=None, center_aligned=False, rect_background=None):
    """Renders and draws general text onto a given surface."""
    if font_name: font = pygame.font.Font(font_name, size)
    else: font = pygame.font.Font(None, size)
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    if center_aligned: text_rect.center = (x, y)
    else: text_rect.topleft = (x, y)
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

# --- Data Handling Functions ---
def load_leaderboard():
    """Load and return the saved leaderboard list, or [] if missing or corrupt."""
    if not os.path.exists(LEADERBOARD_FILE): return []
    try:
        with open(LEADERBOARD_FILE, 'r') as f: return json.load(f)
    except: return []
def _atomic_write_json(path, data):
    """Write `data` as JSON to `path` atomically (temp file + os.replace)."""
    tmp = path + ".tmp"
    try:
        with open(tmp, 'w') as f:
            json.dump(data, f, indent=4)
        os.replace(tmp, path)
    except (IOError, OSError):
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise


def save_leaderboard(leaderboard_data):
    """Persist the leaderboard list to disk atomically."""
    try:
        _atomic_write_json(LEADERBOARD_FILE, leaderboard_data)
    except IOError:
        _log_saves.error("Could not save leaderboard.")
def add_score_to_leaderboard(name, score, leaderboard_data):
    """Append a score, sort descending, and return the top five."""
    leaderboard_data.append({"name": name, "score": score})
    leaderboard_data.sort(key=lambda item: item["score"], reverse=True)
    return leaderboard_data[:5]
def load_last_player_name():
    """Return the last player name, or "" if missing or corrupt."""
    if not os.path.exists(LAST_PLAYER_FILE): return ""
    try:
        with open(LAST_PLAYER_FILE, 'r') as f: data = json.load(f); return data.get("last_name", "")
    except: return ""
def save_last_player_name(name):
    """Persist the last player name to disk atomically."""
    try:
        _atomic_write_json(LAST_PLAYER_FILE, {"last_name": name})
    except IOError:
        _log_saves.error("Could not save last player name.")

# --- Map Generation and Drawing ---
def generate_map_data():
    """Build and return a random biome grid of grass, sand, and water patches."""
    map_data = [[BIOME_GRASSLAND for _ in range(MAP_WIDTH_TILES)] for _ in range(MAP_HEIGHT_TILES)]
    num_patches = int(20 * (SCREEN_WIDTH/800)) 
    for _ in range(num_patches):
        biome = random.choice([BIOME_SAND, BIOME_WATER, BIOME_GRASSLAND, BIOME_GRASSLAND, BIOME_GRASSLAND])
        patch_size_x = random.randint(3, MAP_WIDTH_TILES // 3)
        patch_size_y = random.randint(3, MAP_HEIGHT_TILES // 3)
        start_x = random.randint(0, MAP_WIDTH_TILES - patch_size_x)
        start_y = random.randint(0, MAP_HEIGHT_TILES - patch_size_y)
        for r in range(start_y, start_y + patch_size_y):
            for c in range(start_x, start_x + patch_size_x):
                if 0 <= r < MAP_HEIGHT_TILES and 0 <= c < MAP_WIDTH_TILES:
                    map_data[r][c] = biome
    return map_data
def get_tile_biome(x, y, map_data):
    """Return the biome code at world coord (x, y), clamped to the grid edges."""
    tile_x = int(x // TILE_SIZE); tile_y = int(y // TILE_SIZE)
    tile_x = max(0, min(tile_x, MAP_WIDTH_TILES - 1))
    tile_y = max(0, min(tile_y, MAP_HEIGHT_TILES - 1))
    return map_data[tile_y][tile_x]

def draw_map_on_surface(surface, map_data):
    """Draws the biome map with static procedural textures and edge blending."""
    edge_blend_width = TILE_SIZE // 6 
    for row_index, row in enumerate(map_data):
        for col_index, biome_type in enumerate(row):
            tile_rect = pygame.Rect(col_index * TILE_SIZE, row_index * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            base_color = BIOME_COLORS.get(biome_type, BLACK)
            pygame.draw.rect(surface, base_color, tile_rect)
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
                                     (tile_rect.left, tile_rect.top + start_y_offset + math.sin(col_index*0.5+i*math.pi)*3), 
                                     (tile_rect.right, tile_rect.top + start_y_offset + math.sin(col_index*0.5+i*math.pi+1)*3), 1)
            elif biome_type == BIOME_WATER:
                for _ in range(2): 
                    circle_radius = random.randint(TILE_SIZE // 8, TILE_SIZE // 4)
                    circle_x = tile_rect.centerx + random.randint(-TILE_SIZE // 4, TILE_SIZE // 4)
                    circle_y = tile_rect.centery + random.randint(-TILE_SIZE // 4, TILE_SIZE // 4)
                    temp_surf = pygame.Surface((circle_radius*2, circle_radius*2), pygame.SRCALPHA)
                    pygame.draw.circle(temp_surf, WATER_DETAIL_COLOR, (circle_radius, circle_radius), circle_radius)
                    surface.blit(temp_surf, (circle_x - circle_radius, circle_y - circle_radius))
            if col_index + 1 < MAP_WIDTH_TILES and map_data[row_index][col_index + 1] != biome_type:
                neighbor_color = BIOME_COLORS.get(map_data[row_index][col_index+1], BLACK)
                blend_surf = pygame.Surface((edge_blend_width, TILE_SIZE), pygame.SRCALPHA)
                blend_surf.fill((*neighbor_color[:3], 100)) 
                surface.blit(blend_surf, (tile_rect.right - edge_blend_width, tile_rect.top))
            if col_index > 0 and map_data[row_index][col_index - 1] != biome_type:
                neighbor_color = BIOME_COLORS.get(map_data[row_index][col_index-1], BLACK)
                blend_surf = pygame.Surface((edge_blend_width, TILE_SIZE), pygame.SRCALPHA)
                blend_surf.fill((*neighbor_color[:3], 100))
                surface.blit(blend_surf, (tile_rect.left, tile_rect.top))
            if row_index + 1 < MAP_HEIGHT_TILES and map_data[row_index + 1][col_index] != biome_type:
                neighbor_color = BIOME_COLORS.get(map_data[row_index+1][col_index], BLACK)
                blend_surf = pygame.Surface((TILE_SIZE, edge_blend_width), pygame.SRCALPHA)
                blend_surf.fill((*neighbor_color[:3], 100))
                surface.blit(blend_surf, (tile_rect.left, tile_rect.bottom - edge_blend_width))
            if row_index > 0 and map_data[row_index - 1][col_index] != biome_type:
                neighbor_color = BIOME_COLORS.get(map_data[row_index-1][col_index], BLACK)
                blend_surf = pygame.Surface((TILE_SIZE, edge_blend_width), pygame.SRCALPHA)
                blend_surf.fill((*neighbor_color[:3], 100))
                surface.blit(blend_surf, (tile_rect.left, tile_rect.top))
    random.seed() 

# --- Health Bar Drawing ---
def draw_health_bar(surface, current_hp, max_hp, x, y, width, height, outline_color=GRAY, show_text=False, text_color=WHITE, text_font_size=UI_PLAYER_HEALTH_TEXT_SIZE):
    """Draw a colour-coded health bar (green/yellow/red) with optional text."""
    if current_hp < 0: current_hp = 0
    fill_ratio = current_hp / max_hp
    fill_width = int(width * fill_ratio)
    outline_rect = pygame.Rect(x, y, width, height)
    fill_rect = pygame.Rect(x, y, fill_width, height)
    if fill_ratio > 0.6: bar_color = GREEN
    elif fill_ratio > 0.3: bar_color = YELLOW
    else: bar_color = RED
    pygame.draw.rect(surface, DARK_RED, outline_rect)
    pygame.draw.rect(surface, bar_color, fill_rect)
    pygame.draw.rect(surface, outline_color, outline_rect, 2)
    if show_text:
        hp_text = f"{current_hp} / {max_hp}"
        font = pygame.font.Font(None, text_font_size)
        text_surf = font.render(hp_text, True, text_color)
        text_rect = text_surf.get_rect(center=outline_rect.center)
        surface.blit(text_surf, text_rect)

# --- Classes ---
class Player(pygame.sprite.Sprite):
    """The player sprite: moves, auto-fires toward the cursor, and takes damage."""
    def __init__(self):
        """Initialise the player centred on screen at full health with base fire rate."""
        super().__init__()
        self.image = pygame.Surface([PLAYER_RADIUS * 2, PLAYER_RADIUS * 2], pygame.SRCALPHA)
        pygame.draw.circle(self.image, BLUE, (PLAYER_RADIUS, PLAYER_RADIUS), PLAYER_RADIUS)
        self.rect = self.image.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.pos = pygame.math.Vector2(self.rect.center)
        self.original_speed = PLAYER_ORIGINAL_SPEED
        self.max_health = PLAYER_MAX_HEALTH
        self.current_health = self.max_health
        self.fire_interval_frames = FPS / INITIAL_PLAYER_SHOTS_PER_SECOND
        self.last_shot_frame = -self.fire_interval_frames
        self.base_bullet_spread_degrees = PLAYER_BASE_BULLET_SPREAD_DEGREES
        self.current_bullet_spread_degrees = self.base_bullet_spread_degrees
    def update(self, dx, dy, map_data, particle_groups): 
        """Move by (dx, dy) scaled by biome speed, clamp to the screen, and spawn step particles. Return True if moved."""
        current_biome = get_tile_biome(self.pos.x, self.pos.y, map_data)
        speed_modifier = BIOME_SPEED_MODIFIERS.get(current_biome, 1.0)
        current_speed = self.original_speed * speed_modifier
        moved = False
        if dx != 0 or dy != 0:
            move_vector = pygame.math.Vector2(dx, dy)
            if move_vector.length_squared() > 0: move_vector = move_vector.normalize() * current_speed
            self.pos += move_vector
            self.pos.x = max(PLAYER_RADIUS, min(self.pos.x, SCREEN_WIDTH - PLAYER_RADIUS))
            self.pos.y = max(PLAYER_RADIUS, min(self.pos.y, SCREEN_HEIGHT - PLAYER_RADIUS))
            self.rect.center = self.pos
            moved = True
            if current_biome == BIOME_SAND:
                for _ in range(DUST_PARTICLE_COUNT_PER_STEP):
                    dust = DustParticle(self.rect.midbottom)
                    particle_groups['all_sprites'].add(dust); particle_groups['dust_particles'].add(dust)
            elif current_biome == BIOME_WATER:
                for _ in range(RIPPLE_PARTICLE_COUNT_PER_STEP):
                    ripple = RippleParticle(self.rect.center)
                    particle_groups['all_sprites'].add(ripple); particle_groups['ripple_particles'].add(ripple)
        return moved
    def attempt_shoot(self, current_game_frame, target_pos, all_sprites_group, bullets_group):
        """Fire a spread bullet toward target_pos if the fire interval has elapsed. Return True if fired."""
        if (current_game_frame - self.last_shot_frame) >= self.fire_interval_frames:
            base_direction_vector = pygame.math.Vector2(target_pos) - self.pos
            if base_direction_vector.length_squared() == 0: base_direction_vector = pygame.math.Vector2(0, -1)
            else: base_direction_vector = base_direction_vector.normalize()
            spread_angle_offset = random.uniform(-self.current_bullet_spread_degrees / 2, self.current_bullet_spread_degrees / 2)
            final_bullet_direction = base_direction_vector.rotate(spread_angle_offset)
            bullet = Bullet(self.pos.copy(), final_bullet_direction)
            all_sprites_group.add(bullet); bullets_group.add(bullet)
            self.last_shot_frame = current_game_frame
            return True
        return False
    def take_damage(self, amount):
        """Reduce current_health by amount, clamped at zero."""
        self.current_health -= amount
        if self.current_health < 0: self.current_health = 0
    def draw_player_health_bar(self, surface):
        """Draw the player health bar in the top-left HUD."""
        draw_health_bar(surface, self.current_health, self.max_health, 
                        UI_PLAYER_HEALTH_BAR_X, UI_PLAYER_HEALTH_BAR_Y, 
                        UI_PLAYER_HEALTH_BAR_WIDTH, UI_PLAYER_HEALTH_BAR_HEIGHT, 
                        show_text=True, text_color=WHITE, text_font_size=UI_PLAYER_HEALTH_TEXT_SIZE)
    def increase_fire_rate_and_spread(self, fire_rate_factor, spread_increase):
        """Multiply the fire interval by factor (floored at one frame) and widen bullet spread."""
        self.fire_interval_frames *= fire_rate_factor
        self.fire_interval_frames = max(1, self.fire_interval_frames)
        self.current_bullet_spread_degrees += spread_increase
    def reset(self):
        """Restore position, health, fire rate, and spread to their starting values."""
        self.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.pos = pygame.math.Vector2(self.rect.center)
        self.current_health = self.max_health
        self.fire_interval_frames = FPS / INITIAL_PLAYER_SHOTS_PER_SECOND
        self.last_shot_frame = -self.fire_interval_frames
        self.current_bullet_spread_degrees = self.base_bullet_spread_degrees
    def draw_bullet_spread_lines(self, surface, mouse_pos):
        """Draw the two dotted aim lines showing the current bullet spread."""
        if self.current_health <= 0: return 
        base_direction_vector = pygame.math.Vector2(mouse_pos) - self.pos
        if base_direction_vector.length_squared() == 0: base_direction_vector = pygame.math.Vector2(0, -1) 
        base_direction_vector.normalize_ip()
        half_spread_angle = self.current_bullet_spread_degrees / 2
        spread_vec1 = base_direction_vector.rotate(-half_spread_angle) 
        spread_vec2 = base_direction_vector.rotate(half_spread_angle) 
        for vec in [spread_vec1, spread_vec2]:
            for i in range(PLAYER_AIM_LINE_DOTS):
                dist_along_line = (i / (PLAYER_AIM_LINE_DOTS -1 if PLAYER_AIM_LINE_DOTS > 1 else 1)) * PLAYER_AIM_LINE_LENGTH
                dot_pos_x = self.pos.x + vec.x * dist_along_line
                dot_pos_y = self.pos.y + vec.y * dist_along_line
                alpha = max(0, 255 * (1 - (dist_along_line / PLAYER_AIM_LINE_LENGTH)))
                dot_surface = pygame.Surface((2, 2), pygame.SRCALPHA) 
                pygame.draw.circle(dot_surface, (*YELLOW, int(alpha)), (1, 1), 1) 
                surface.blit(dot_surface, (int(dot_pos_x) - 1, int(dot_pos_y) - 1))

class Enemy(pygame.sprite.Sprite):
    """An enemy sprite that spawns off-screen and chases the player."""
    def __init__(self):
        """Give the enemy random HP (1-3) with a matching colour, and spawn just off a random screen edge."""
        super().__init__()
        self.max_health = random.randint(ENEMY_MIN_HEALTH, ENEMY_MAX_HEALTH)
        self.current_health = self.max_health
        if self.max_health == 3: self.color = RED
        elif self.max_health == 2: self.color = ORANGE
        else: self.color = YELLOW
        self.image = pygame.Surface([ENEMY_RADIUS * 2, ENEMY_RADIUS * 2], pygame.SRCALPHA)
        pygame.draw.circle(self.image, self.color, (ENEMY_RADIUS, ENEMY_RADIUS), ENEMY_RADIUS)
        edge = random.choice(['top', 'bottom', 'left', 'right'])
        if edge == 'top': x, y = random.randint(ENEMY_RADIUS, SCREEN_WIDTH - ENEMY_RADIUS), -ENEMY_RADIUS
        elif edge == 'bottom': x, y = random.randint(ENEMY_RADIUS, SCREEN_WIDTH - ENEMY_RADIUS), SCREEN_HEIGHT + ENEMY_RADIUS
        elif edge == 'left': x, y = -ENEMY_RADIUS, random.randint(ENEMY_RADIUS, SCREEN_HEIGHT - ENEMY_RADIUS)
        else: x, y = SCREEN_WIDTH + ENEMY_RADIUS, random.randint(ENEMY_RADIUS, SCREEN_HEIGHT - ENEMY_RADIUS)
        self.rect = self.image.get_rect(center=(x,y))
        self.pos = pygame.math.Vector2(self.rect.center)
        self.original_speed = ENEMY_ORIGINAL_SPEED
    def update(self, player_pos, map_data, particle_groups): 
        """Chase the player at biome-scaled speed (using the global speed factor) and spawn step particles."""
        current_biome = get_tile_biome(self.pos.x, self.pos.y, map_data)
        speed_modifier = BIOME_SPEED_MODIFIERS.get(current_biome, 1.0)
        # Use global current_enemy_speed_factor
        effective_original_speed = self.original_speed * current_enemy_speed_factor 
        current_speed = effective_original_speed * speed_modifier
        
        direction_to_player = (player_pos - self.pos)
        if direction_to_player.length_squared() > 0:
            direction_to_player = direction_to_player.normalize()
            self.pos += direction_to_player * current_speed
            self.rect.center = self.pos
            if current_biome == BIOME_SAND:
                for _ in range(DUST_PARTICLE_COUNT_PER_STEP // 2): 
                    dust = DustParticle(self.rect.midbottom)
                    particle_groups['all_sprites'].add(dust); particle_groups['dust_particles'].add(dust)
            elif current_biome == BIOME_WATER:
                for _ in range(RIPPLE_PARTICLE_COUNT_PER_STEP):
                    ripple = RippleParticle(self.rect.center)
                    particle_groups['all_sprites'].add(ripple); particle_groups['ripple_particles'].add(ripple)
    def take_damage(self, amount, all_sprites_group, explosions_group, permanent_splatters_group, killing_bullet_direction=None):
        """Apply damage; on death spawn an explosion and splatters, kill self, and return True."""
        self.current_health -= amount
        if self.current_health <= 0:
            explosion = Explosion(self.rect.center)
            all_sprites_group.add(explosion); explosions_group.add(explosion)
            base_splatter_dir = killing_bullet_direction
            if not base_splatter_dir:
                random_dir_vec = pygame.math.Vector2(random.uniform(-1,1), random.uniform(-1,1))
                if random_dir_vec.length_squared() == 0: base_splatter_dir = pygame.math.Vector2(0,-1)
                else: base_splatter_dir = random_dir_vec.normalize()
            for _ in range(PERMANENT_SPLATTER_COUNT):
                angle_offset = random.uniform(-180, 180)
                distance_offset = random.uniform(0, PERMANENT_SPLATTER_MAX_OFFSET_RADIUS)
                offset_vector = base_splatter_dir.rotate(angle_offset) * distance_offset
                splatter_pos = self.rect.center + offset_vector
                splatter_size = random.randint(PERMANENT_SPLATTER_MIN_SIZE, PERMANENT_SPLATTER_MAX_SIZE)
                
                # Determine biome at splatter position for lifespan
                splatter_biome = get_tile_biome(splatter_pos[0], splatter_pos[1], current_game_map_data) # Use current_game_map_data
                
                mark = PermanentSplatterMark(splatter_pos, splatter_size, DARK_RED, splatter_biome)
                all_sprites_group.add(mark); permanent_splatters_group.add(mark)
            self.kill()
            return True 
        return False 
    def draw_health_bar(self, surface):
        """Draw the enemy small health bar above its sprite."""
        bar_width = ENEMY_RADIUS * 2.5
        bar_x = self.rect.centerx - bar_width / 2
        bar_y = self.rect.top - HP_BAR_PADDING_ABOVE_SPRITE - ENEMY_HP_BAR_ACTUAL_HEIGHT
        draw_health_bar(surface, self.current_health, self.max_health, 
                        bar_x, bar_y, bar_width, ENEMY_HP_BAR_ACTUAL_HEIGHT, 
                        show_text=False)

class Bullet(pygame.sprite.Sprite):
    """A player bullet that travels in a fixed direction and dies off-screen."""
    def __init__(self, start_pos, direction_vector):
        """Create a bullet at start_pos moving along direction_vector."""
        super().__init__()
        self.image = pygame.Surface([BULLET_RADIUS * 2, BULLET_RADIUS * 2], pygame.SRCALPHA)
        pygame.draw.circle(self.image, YELLOW, (BULLET_RADIUS, BULLET_RADIUS), BULLET_RADIUS)
        self.rect = self.image.get_rect(center=start_pos)
        self.pos = pygame.math.Vector2(start_pos)
        self.direction = direction_vector
        self.speed = BULLET_SPEED
    def update(self):
        """Advance by speed and kill self when off-screen."""
        self.pos += self.direction * self.speed
        self.rect.center = self.pos
        if not (0 < self.rect.centerx < SCREEN_WIDTH and 0 < self.rect.centery < SCREEN_HEIGHT):
            self.kill()

class FireRatePowerUp(pygame.sprite.Sprite):
    """A pickup that boosts fire rate and spread, and speeds enemies up."""
    def __init__(self, center_pos):
        """Build the power-up icon and glow image at center_pos and start its lifespan timer."""
        super().__init__()
        self.image_orig = pygame.Surface([POWERUP_ICON_RADIUS * 2, POWERUP_ICON_RADIUS * 2], pygame.SRCALPHA)
        pygame.draw.circle(self.image_orig, DARK_GREEN, (POWERUP_ICON_RADIUS, POWERUP_ICON_RADIUS), POWERUP_ICON_RADIUS)
        triangle_points = [
            (POWERUP_ICON_RADIUS, POWERUP_ICON_RADIUS * 0.3),
            (POWERUP_ICON_RADIUS * 0.5, POWERUP_ICON_RADIUS * 1.5),
            (POWERUP_ICON_RADIUS * 1.5, POWERUP_ICON_RADIUS * 1.5)
        ]
        pygame.draw.polygon(self.image_orig, YELLOW, triangle_points)
        
        # Glow animation attributes
        self.glow_angular_frequency = 2 * math.pi * POWERUP_GLOW_PULSE_FREQUENCY_HZ
        self.glow_max_extra_radius = POWERUP_GLOW_MAX_EXTRA_RADIUS
        self.glow_color = POWERUP_GLOW_COLOR
        
        # Initial image setup (will be updated in update method)
        self.image = self.image_orig.copy() 
        self.rect = self.image.get_rect(center=center_pos)
        self.spawn_time_ms = pygame.time.get_ticks()
        self.visible = True
        self.last_blink_toggle_ms = pygame.time.get_ticks()

    def update(self):
        """Animate the glow, blink near end of life, and despawn when expired."""
        current_time_ms = pygame.time.get_ticks()
        elapsed_ms = current_time_ms - self.spawn_time_ms

        # Despawn
        if elapsed_ms > POWERUP_LIFESPAN_MS: self.kill(); return

        # Blinking
        if elapsed_ms > POWERUP_LIFESPAN_MS - POWERUP_BLINK_START_OFFSET_MS:
            if current_time_ms - self.last_blink_toggle_ms > POWERUP_BLINK_INTERVAL_MS:
                self.visible = not self.visible
                self.last_blink_toggle_ms = current_time_ms
        
        # Update image with glow if visible
        if self.visible:
            # Calculate current glow radius offset for pulsing effect
            time_seconds = current_time_ms / 1000.0
            phase = time_seconds * self.glow_angular_frequency
            current_glow_offset = self.glow_max_extra_radius * (0.5 + 0.5 * math.sin(phase))
            
            # Create a new surface large enough for the icon and its max glow
            glow_surface_size = (POWERUP_ICON_RADIUS + self.glow_max_extra_radius) * 2
            temp_image = pygame.Surface((glow_surface_size, glow_surface_size), pygame.SRCALPHA)
            
            glow_center_on_temp = (glow_surface_size // 2, glow_surface_size // 2)
            
            # Draw the glow circle
            pygame.draw.circle(temp_image, self.glow_color, glow_center_on_temp, POWERUP_ICON_RADIUS + int(current_glow_offset))
            
            # Blit the original icon on top of the glow, centered on the temp surface
            icon_topleft_on_temp = (glow_center_on_temp[0] - POWERUP_ICON_RADIUS, glow_center_on_temp[1] - POWERUP_ICON_RADIUS)
            temp_image.blit(self.image_orig, icon_topleft_on_temp)
            
            self.image = temp_image
            # Keep the original rect center
            current_center = self.rect.center 
            self.rect = self.image.get_rect(center=current_center)
        else:
            # If not visible (during blink), use a tiny transparent surface
            self.image = pygame.Surface((1,1), pygame.SRCALPHA)
            current_center = self.rect.center
            self.rect = self.image.get_rect(center=current_center)


    def apply_effect(self, player_obj):
        """Applies the fire rate and spread boost to the player, and increases enemy speed."""
        global current_enemy_speed_factor # Allow modification of global variable
        player_obj.increase_fire_rate_and_spread(POWERUP_FIRE_RATE_BOOST_AMOUNT, PLAYER_SPREAD_INCREASE_PER_BOOST)
        current_enemy_speed_factor *= (1 + ENEMY_SPEED_INCREASE_PER_BOOST)


class Explosion(pygame.sprite.Sprite):
    """A short expanding-circle animation played on enemy death."""
    def __init__(self, center_coords):
        """Initialise the explosion animation centred at center_coords."""
        super().__init__()
        self.center = center_coords
        self.current_frame_index = 0
        self.animation_speed_delay = FPS // EXPLOSION_DURATION_FRAMES 
        self.image = pygame.Surface([EXPLOSION_MAX_RADIUS * 2, EXPLOSION_MAX_RADIUS * 2], pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=self.center)
        self.game_frame_tick_counter = 0
    def update(self):
        """Advance the expanding-circle animation one frame and kill self when finished."""
        self.game_frame_tick_counter +=1
        if self.game_frame_tick_counter >= self.animation_speed_delay:
            self.current_frame_index += 1
            self.game_frame_tick_counter = 0 
            if self.current_frame_index >= EXPLOSION_DURATION_FRAMES: self.kill(); return
        self.image.fill((0,0,0,0)) 
        progress_ratio = self.current_frame_index / EXPLOSION_DURATION_FRAMES
        current_radius = int(EXPLOSION_MAX_RADIUS * progress_ratio)
        current_alpha = int(255 * (1 - progress_ratio)) 
        center_point = (EXPLOSION_MAX_RADIUS, EXPLOSION_MAX_RADIUS)
        pygame.draw.circle(self.image, (255, 255, 0, current_alpha), center_point, current_radius)
        if current_radius > 5: pygame.draw.circle(self.image, (255, 100, 0, current_alpha), center_point, int(current_radius * 0.7))
        if current_radius > 10: pygame.draw.circle(self.image, (255,0,0,current_alpha//2), center_point, int(current_radius*0.4))
        self.rect = self.image.get_rect(center=self.center)

class PermanentSplatterMark(pygame.sprite.Sprite):
    """A persistent blood splatter that fades only on water."""
    def __init__(self, pos, size, color, biome_type): # Added biome_type
        """Create a splatter of given size and colour whose lifespan depends on biome."""
        super().__init__()
        self.image = pygame.Surface([size * 2, size * 2], pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (size, size), size)
        self.rect = self.image.get_rect(center=pos)
        self.biome_type = biome_type
        self.spawn_time_ms = pygame.time.get_ticks()
        if self.biome_type == BIOME_WATER:
            self.lifespan_ms = PERMANENT_SPLATTER_WATER_LIFESPAN_MS
        else:
            self.lifespan_ms = -1 # Effectively infinite, or a very large number

    def update(self):
        """Handles lifespan if on water."""
        if self.lifespan_ms > 0: # Only check lifespan if it's set (i.e., on water)
            if pygame.time.get_ticks() - self.spawn_time_ms > self.lifespan_ms:
                self.kill()


class DustParticle(pygame.sprite.Sprite):
    """A transient dust puff kicked up on sand."""
    def __init__(self, pos):
        """Create a dust puff at pos with a random upward velocity and lifespan."""
        super().__init__()
        self.pos = pygame.math.Vector2(pos)
        self.vel = pygame.math.Vector2(random.uniform(-0.5, 0.5), random.uniform(-0.5, -0.1)) * DUST_PARTICLE_SPEED_MAX
        self.spawn_time_ms = pygame.time.get_ticks()
        self.lifespan_ms = DUST_PARTICLE_LIFESPAN_MS + random.randint(-50, 50)
        self.size = DUST_PARTICLE_SIZE
        self.image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
        self.image.fill(SAND_DUST_COLOR) 
        self.rect = self.image.get_rect(center=self.pos)
    def update(self):
        """Drift, fade out, and kill self when the lifespan ends."""
        self.pos += self.vel
        self.rect.center = self.pos
        elapsed_ms = pygame.time.get_ticks() - self.spawn_time_ms
        if elapsed_ms > self.lifespan_ms: self.kill()
        else: 
            alpha = max(0, 255 * (1 - (elapsed_ms / self.lifespan_ms)))
            self.image.set_alpha(int(alpha))

class RippleParticle(pygame.sprite.Sprite):
    """A transient expanding ripple drawn on water."""
    def __init__(self, center_pos):
        """Create an expanding ripple centred at center_pos."""
        super().__init__()
        self.center_pos = pygame.math.Vector2(center_pos)
        self.current_radius = 1
        self.max_radius = RIPPLE_MAX_RADIUS
        self.expand_speed = RIPPLE_EXPAND_SPEED
        self.spawn_time_ms = pygame.time.get_ticks()
        self.lifespan_ms = RIPPLE_PARTICLE_LIFESPAN_MS
        self.initial_alpha = RIPPLE_INITIAL_ALPHA
        self.image = pygame.Surface((self.max_radius * 2, self.max_radius * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=self.center_pos)
    def update(self):
        """Expand the ripple, fade it, and kill self at max radius or lifespan."""
        elapsed_ms = pygame.time.get_ticks() - self.spawn_time_ms
        if elapsed_ms > self.lifespan_ms or self.current_radius >= self.max_radius: self.kill(); return
        self.current_radius += self.expand_speed * (FPS * dt) 
        self.current_radius = min(self.current_radius, self.max_radius)
        life_ratio = elapsed_ms / self.lifespan_ms
        alpha = int(self.initial_alpha * (1 - life_ratio) * (1 - (self.current_radius / self.max_radius)**2 ))
        alpha = max(0, min(alpha, 255))
        self.image.fill((0,0,0,0)) 
        if self.current_radius > 0:
            pygame.draw.circle(self.image, (*WATER_RIPPLE_COLOR[:3], alpha), 
                               (self.max_radius, self.max_radius), int(self.current_radius), 1) 
        self.rect = self.image.get_rect(center=self.center_pos)

    
def main():
    """Run the Time Dweller game: init, state machine, and main loop."""
    global current_enemy_speed_factor, current_game_map_data, dt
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
    dt = 0

    # --- Game Variables ---
    game_state = STATE_MENU
    current_player_name = load_last_player_name()
    input_active = False
    leaderboard = load_leaderboard()
    menu_background_map_data = generate_map_data()
    current_game_map_data = generate_map_data()

    all_sprites = pygame.sprite.Group()
    enemies = pygame.sprite.Group()
    bullets = pygame.sprite.Group()
    powerups = pygame.sprite.Group()
    explosions = pygame.sprite.Group()
    permanent_splatters = pygame.sprite.Group()
    dust_particles = pygame.sprite.Group() 
    ripple_particles = pygame.sprite.Group() 

    player = Player()

    # Gameplay Statistics (reset per round)
    enemies_killed_session = 0
    powerups_collected_session = 0
    total_active_play_time_ms = 0 
    current_segment_start_time_ms = 0 
    current_enemy_speed_factor = 1.0 # Global factor for enemy speed increase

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
                            current_enemy_speed_factor = 1.0 
                            current_enemy_spawn_interval_frames = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
                            current_game_map_data = generate_map_data()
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
                         current_enemy_speed_factor = 1.0 
                         current_enemy_spawn_interval_frames = float(INITIAL_ENEMY_SPAWN_INTERVAL_FRAMES)
                         current_game_map_data = generate_map_data()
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
        
            particle_groups = {
                'all_sprites': all_sprites, 
                'dust_particles': dust_particles, 
                'ripple_particles': ripple_particles
            }
            if player.update(player_dx, player_dy, current_game_map_data, particle_groups): player_moved_this_frame = True
            if player_moved_this_frame and player.current_health > 0:
                player.attempt_shoot(game_frame_counter, mouse_pos, all_sprites, bullets)

            current_enemy_spawn_interval_frames *= (1.0 - (ENEMY_SPAWN_RATE_INCREASE_PER_SECOND * dt))
            current_enemy_spawn_interval_frames = max(current_enemy_spawn_interval_frames, FPS / 10)
            enemy_spawn_timer_frames += FPS * dt 
            if enemy_spawn_timer_frames >= current_enemy_spawn_interval_frames and len(enemies) < MAX_ENEMIES:
                new_enemy = Enemy(); all_sprites.add(new_enemy); enemies.add(new_enemy)
                enemy_spawn_timer_frames = 0.0

            if current_time_ms >= next_powerup_spawn_time_ms:
                if not any(isinstance(s, FireRatePowerUp) for s in powerups):
                    pu_x = random.randint(POWERUP_ICON_RADIUS, SCREEN_WIDTH - POWERUP_ICON_RADIUS)
                    pu_y = random.randint(POWERUP_ICON_RADIUS, SCREEN_HEIGHT - POWERUP_ICON_RADIUS)
                    new_powerup = FireRatePowerUp((pu_x, pu_y))
                    all_sprites.add(new_powerup); powerups.add(new_powerup)
                next_powerup_spawn_time_ms = current_time_ms + random.randint(POWERUP_SPAWN_MIN_INTERVAL_MS, POWERUP_SPAWN_MAX_INTERVAL_MS)

            bullets.update(); powerups.update(); explosions.update(); dust_particles.update(); ripple_particles.update(); permanent_splatters.update() # Added permanent_splatters update
            if player_moved_this_frame:
                for enemy_obj in enemies: enemy_obj.update(player.pos, current_game_map_data, particle_groups)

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
            draw_map_on_surface(screen, current_game_map_data)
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
