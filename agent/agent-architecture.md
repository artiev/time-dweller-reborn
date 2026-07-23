# Agent Architecture File — time-dweller-reborn

> Project-specific "need to know" that accompanies `agent-behaviour.md`.
> **Constantly revised** as the project evolves so it always reflects current
> state. The behaviour file is the semi-static *how*; this file is the living
> *what* of this project.

## Project definition

**Time Dweller** — a tiny "retro" arcade shooter (pygame). Simple gameplay,
gets challenging. Enemies spawn at edges and only move when the player moves
(they keep spawning regardless). Run-and-gun with a boost. Single canonical
source file `dweller.py`. Originally AI-generated with Gemini; reborn as a
maintained project.

## Stack

- **Python:** 3.9.6 (floor: 3.9+). venv at `./.venv/` (Python 3.9.6).
- **Run model:** loose single-file script. Run via
  `./.venv/bin/python dweller.py`. No `src/` package, no entry point, no
  `pip install -e`. A lightweight `pyproject.toml` declares dev deps + pytest
  config only.
- **README:** Markdown (`README.md`).

## Dependencies (locked)

| dep          | version             | role                              |
|--------------|---------------------|-----------------------------------|
| pygame       | 2.6.1 (SDL 2.28.4)  | runtime — the game                |
| rich         | 15.0.0              | runtime — logging renderer (house standard) |
| pytest       | 8.4.2               | dev — test runner                 |

stdlib in use: `random`, `math`, `json`, `os`.

## File layout

- `dweller.py` — the game (canonical source, ~960 lines).
- `dweller-ai-py` — minified code-golf variant of the same game (curiosity
  artifact, not canonical; do not edit as source).
- `archives/` — older versions (alpha/beta/charlie/final-cut). **Gitignored.**
- `agent/` — `agent-behaviour.md`, `agent-architecture.md` (this file),
  `agent-history.md`.
- `tests/` — pytest suite.
- `your_8bit_music.ogg` — music asset (committed).
- `music_credittxt` — music credit/notes (committed).
- `time_dweller_leaderboard.json`, `time_dweller_last_player.json` — runtime
  state. **Gitignored** (regenerated on first run; no seed shipped).

## Architecture of `dweller.py`

Logical split, top to bottom:

1. **Module constants** (~92 `UPPER_SNAKE`): screen/FPS, colors, player/enemy/
   bullet/powerup/explosion/particle settings, biome tile codes.
2. **Helper functions:** `draw_text_menu_item`, `draw_text`, leaderboard
   save/load (`load_leaderboard`, `save_leaderboard`,
   `add_score_to_leaderboard`), last-player name save/load
   (`load_last_player_name`, `save_last_player_name`), map generation
   (`generate_map_data`), biome lookup (`get_tile_biome`),
   `draw_map_on_surface`, `draw_health_bar`.
3. **Classes:** `Player`, `Enemy`, `Bullet`, `FireRatePowerUp`, `Explosion`,
   `PermanentSplatterMark`, `DustParticle`, `RippleParticle`.
4. **Pygame initialization.**
5. **Game variables / state machine** — states: `menu`, `get_name`,
   `playing`, `game_over`, `paused`.
6. **Music** load (with `print()`-based warnings/errors — see discrepancies).
7. **Main game loop** — event handling → game state drawing & logic.

Biome system: tile codes for grass/sand/water; `generate_map_data` builds a
procedural grid; `get_tile_biome` resolves a world coord to a tile; movement
on water costs speed (see `Player`/`Enemy` water handling).

## Project-specific conventions

- **Section dividers:** `# --- Section Name ---` (the existing convention in
  `dweller.py`; 13 of them). New code uses the same.
- **Game state strings:** `menu`, `get_name`, `playing`, `game_over`,
  `paused`.
- **Domain vocabulary (seed):** player, enemy, bullet, boost (fire-rate +
  spread), power-up, explosion, splatter (permanent blood mark), dust
  particle, ripple particle, biome (grass / sand / water), leaderboard,
  last-player-name. Reuse these terms; evolve the list here as the project
  grows.

## Current discrepancies vs `agent-behaviour.md`

Found during the onboarding review (2026-07-23). Each is flagged, not
force-fixed; adapt per the §2 branching + commit strategy.

- **Indentation:** `dweller.py` uses **4 spaces**; house style is **2 spaces**
  (behaviour §3). Offer a full re-indent refactor.
- **Module docstring:** `dweller.py` has none (behaviour §4). Add one.
- **Function/class docstrings:** only ~5 of ~21 have them
  (`draw_text_menu_item`, `draw_text`, `draw_map_on_surface`,
  `FireRatePowerUp.apply_effect`, `Enemy` water check) (behaviour §4). Add the
  rest.
- **Diagnostics:** `print()` at `dweller.py:187,200` (save errors) and
  `:683–685,814` (music load/play) — should be `rich` logging (non-fatal) or
  stderr+exit (preflight) per behaviour §5.
- **Atomic saves:** `save_leaderboard` / `save_last_player_name` use plain
  `json.dump`, not write-temp + `os.replace` (behaviour §3).
- **Import order:** `dweller.py` leads with `import pygame` then stdlib;
  stdlib should lead (behaviour §3).
- **Not importable / no `__main__` guard:** `dweller.py` runs `pygame.init()`
  and the main loop at module level, so it can't be `import`ed without starting
  the game. The test suite works around this by exec'ing the head of the file
  (see `tests/conftest.py`). A proper `if __name__ == "__main__":` guard is a
  flagged refactor offer.

## Testing

`tests/` holds the pytest suite (31 tests, all passing). Run via
`./.venv/bin/python -m pytest`. Coverage:

- `test_leaderboard.py` — leaderboard save/load roundtrip, corrupt-file
  tolerance, descending sort, top-5 slice return; last-player-name save/load.
- `test_map.py` — `generate_map_data` dimensions + tile codes in range;
  `get_tile_biome` lookup + negative/overflow clamping.
- `test_entities.py` — `Player` (damage clamp, fire-rate boost + clamp, reset,
  fire-rate gating, move/clamp), `Enemy` (HP/colour mapping, off-screen spawn,
  lethal vs non-lethal death bookkeeping), `Bullet` (movement, off-screen
  kill).
- `test_smoke_boot.py` — runs `dweller.py` as a real subprocess under SDL
  dummy drivers and confirms it boots + ticks the loop without crashing
  (marked `smoke`).

Because `dweller.py` has no `__main__` guard, `conftest.py` execs the file's
head (everything before `pygame.init()`) into a namespace and injects the two
post-init globals (`current_game_map_data`, `current_enemy_speed_factor`) that
class methods reference. This tests the real functions/classes without
modifying the canonical source.