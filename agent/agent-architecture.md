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
6. **Music** load (warnings/errors via the `audio` feature logger — see
   `configure_logging` / `get_logger`).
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

## Discrepancies vs `agent-behaviour.md` — all resolved

Found during the onboarding review (2026-07-23); all six were resolved on the
`feature/dweller-conformance` branch (atomic commits, in safe order). Kept
here as a record of what was adapted.

- **Indentation (was #1):** `dweller.py` used **4 spaces**; house style is
  **2 spaces** (behaviour §3). Resolved by a tokenizer-aware re-indent:
  block indentation recomputed as `depth * 2` (so the already-2-space logging
  section was left byte-identical and the 4-space sections halved), with
  continuation-line alignment preserved as `new_base + (orig - orig_base)`.
- **Module docstring (was #2):** added a module docstring.
- **Function/class docstrings (was #2):** added one-line imperative docstrings
  to every public function, class, and non-trivial method.
- **Diagnostics (was #3):** replaced the `print()` save/music diagnostics with
  rich-rendered logging (`_RichFeatureHandler`, `configure_logging`,
  `get_logger`); `pygame.init()`/`mixer.init()` is now a preflight that goes to
  stderr + `sys.exit(1)` on `pygame.error` (behaviour §5).
- **Atomic saves (was #4):** `save_leaderboard` / `save_last_player_name` now
  route through `_atomic_write_json` (write-temp + `os.replace`) (behaviour
  §3).
- **Import order (was #5):** stdlib now leads, then `pygame`, then `rich`
  (behaviour §3).
- **Not importable / no `__main__` guard (was #6):** execution is now wrapped
  in `def main()` + `if __name__ == "__main__": main()`, so `dweller.py` is
  importable without starting the game; `tests/conftest.py` imports it
  directly (the exec-head workaround is gone).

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

`dweller.py` is importable (execution is guarded behind `if __name__ ==
"__main__": main()`), so `conftest.py` imports it directly, initialises pygame
headless (SDL dummy drivers), and injects the three module globals that
entity methods read at runtime (`current_game_map_data`,
`current_enemy_speed_factor`, `dt`) — these are normally assigned inside
`main()`, which the tests never call. The `dweller` fixture returns the module
object, so tests use plain attribute access (`dweller.Player`,
`dweller.SCREEN_WIDTH`, …).