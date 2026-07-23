"""Game constants for Time Dweller.

Raw module-level constants (screen, colours, gameplay tuning, biomes, UI,
files, game states). These are the single source of truth; ``dweller.py``
re-exports them during the refactor, and a later commit wraps the tuning
subset into typed ``Settings``/``Palette`` dataclasses loaded from TOML.
"""

# Screen and game settings
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60
GAME_TITLE = "Time Dweller"

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
DARK_RED = (139, 0, 0)  # health bar background and permanent splatters
ORANGE = (255, 165, 0)  # 2HP enemies
YELLOW = (255, 255, 0)  # 1HP enemies, bullets, and aim lines
GREEN = (0, 255, 0)
DARK_GREEN = (0, 100, 0)  # power-up circle
BLUE = (0, 0, 255)  # player color
LIGHT_BLUE = (173, 216, 230)  # UI text color
GRAY = (128, 128, 128)
SAND_DUST_COLOR = (200, 170, 130, 150)  # tan with alpha for dust
WATER_RIPPLE_COLOR = (150, 180, 255, 100)  # light blue with alpha for ripples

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
ENEMY_SPEED_INCREASE_PER_BOOST = 0.07  # 7% increase

# Bullet settings
BULLET_RADIUS = 5
BULLET_SPEED = 15

# Power-up settings (fire rate boost)
POWERUP_FIRE_RATE_BOOST_AMOUNT = 0.85
POWERUP_LIFESPAN_MS = 6000
POWERUP_BLINK_START_OFFSET_MS = 1000
POWERUP_BLINK_INTERVAL_MS = 200
POWERUP_SPAWN_MIN_INTERVAL_MS = 5000
POWERUP_SPAWN_MAX_INTERVAL_MS = 15000
POWERUP_ICON_RADIUS = 10
POWERUP_GLOW_COLOR = (*YELLOW, 70)  # yellow with transparency for glow
POWERUP_GLOW_PULSE_FREQUENCY_HZ = 0.75  # full pulses per second
POWERUP_GLOW_MAX_EXTRA_RADIUS = 4  # max pixels glow expands beyond icon

# Explosion settings
EXPLOSION_DURATION_FRAMES = 20
EXPLOSION_MAX_RADIUS = 30

# Permanent blood splatter settings
PERMANENT_SPLATTER_COUNT = 10
PERMANENT_SPLATTER_MIN_SIZE = 1
PERMANENT_SPLATTER_MAX_SIZE = 3
PERMANENT_SPLATTER_MAX_OFFSET_RADIUS = ENEMY_RADIUS * 3.5
PERMANENT_SPLATTER_WATER_LIFESPAN_MS = 500  # lifespan on water

# Biome interaction particle settings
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

# Game states
STATE_MENU = "menu"
STATE_GET_NAME = "get_name"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_PAUSED = "paused"

# Map and biome constants
TILE_SIZE = 40
MAP_WIDTH_TILES = SCREEN_WIDTH // TILE_SIZE
MAP_HEIGHT_TILES = SCREEN_HEIGHT // TILE_SIZE
BIOME_GRASSLAND = 0
BIOME_SAND = 1
BIOME_WATER = 2
BIOME_COLORS = {
  BIOME_GRASSLAND: (50, 150, 50),
  BIOME_SAND: (210, 180, 140),
  BIOME_WATER: (100, 149, 237),
}
BIOME_SPEED_MODIFIERS = {
  BIOME_GRASSLAND: 1.0,
  BIOME_SAND: 0.75,
  BIOME_WATER: 0.5,
}
# Texture/detail colors for biomes (static visual details)
GRASS_DETAIL_COLOR = (40, 120, 40)
SAND_DETAIL_COLOR = (190, 160, 120)
WATER_DETAIL_COLOR = (120, 169, 255, 100)  # with alpha for blending

# Health bar constants
UI_PLAYER_HEALTH_BAR_X = 10
UI_PLAYER_HEALTH_BAR_Y = 10
UI_PLAYER_HEALTH_BAR_WIDTH = 150
UI_PLAYER_HEALTH_BAR_HEIGHT = 20
UI_PLAYER_HEALTH_TEXT_SIZE = 16
ENEMY_HP_BAR_ACTUAL_HEIGHT = 7
HP_BAR_PADDING_ABOVE_SPRITE = 3

# Menu settings
MENU_ITEM_FONT_SIZE = 40
MENU_ITEM_SPACING = 60
MENU_TEXT_COLOR = WHITE
MENU_HIGHLIGHT_COLOR = GREEN
MENU_BACKGROUND_ALPHA = 128
