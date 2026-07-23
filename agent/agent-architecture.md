# Agent Architecture File — time-dweller-reborn

> Project-specific "need to know" that accompanies `agent-behaviour.md`.
> **Constantly revised** as the project evolves so it always reflects current
> state. The behaviour file is the semi-static *how*; this file is the living
> *what* of this project.

## Project definition

**Time Dweller** — a tiny "retro" arcade shooter (pygame-ce). Simple gameplay,
gets challenging. Enemies spawn at edges and only move when the player moves
(they keep spawning regardless). Run-and-gun with a boost. Originally
AI-generated with Gemini; reborn as a maintained, layered, tested, typed
installable package (`src/time_dweller/`).

## Stack

- **Python:** 3.12 (floor: >=3.12). venv at `./.venv/` (Python 3.12.13).
- **Run model:** installable package, **src-layout** (hatchling). Install via
  `pip install -e '.[dev]'`; run via `python -m time_dweller` or the
  `time-dweller` console script (entry point `time_dweller.main:main`).
- **Tooling:** ruff (lint only — its formatter can't do the 2-space house
  style), yapf (formatter, 2-space, targets `src/time_dweller`), mypy (strict on
  `time_dweller.*`), pytest + pytest-cov + hypothesis, pre-commit, GitHub
  Actions CI. Gate (every commit): `ruff check .`,
  `yapf --diff --recursive src/time_dweller`, `mypy src/time_dweller`, `pytest`
  (coverage gate ≥80% on logic, excluding `rendering/*` + entry points).
- **README:** Markdown (`README.md`).

## Dependencies (locked)

| dep          | version             | role                              |
|--------------|---------------------|-----------------------------------|
| pygame-ce    | 2.5.7 (SDL 2.32.10) | runtime — the game (drop-in for `pygame`; imports as `pygame`) |
| rich         | 15.0.0              | runtime — logging renderer (house standard) |
| pytest       | 9.1.1               | dev — test runner                 |
| pytest-cov   | 7.1.0               | dev — coverage gate               |
| hypothesis   | 6.161.0             | dev — property tests              |
| ruff         | 0.15.22             | dev — linter (lint only)          |
| mypy         | 2.3.0               | dev — type checker (strict on the package) |
| yapf          | 0.43.0              | dev — formatter (2-space house style) |
| pre-commit   | 4.6.1               | dev — git hooks                   |

stdlib in use: `random`, `math`, `json`, `os`, `logging`, `sys`, `pathlib`,
`tomllib` (3.12+), `importlib.resources` (asset loading), `dataclasses`,
`types`.

## File layout

- `src/time_dweller/` — the package:
  - `__init__.py` — re-exports the public API (constants via `import *`, classes
    + functions listed in `__all__`, plus `pygame` for `time_dweller.pygame`).
  - `__main__.py` — `python -m time_dweller` → `main()`.
  - `main.py` — wires `Settings` + `World` + `FSMContext` + `GameLoop`, loads
    music, runs.
  - `config.py` — raw constants (single source of truth) + `Settings` /
    `Palette` dataclasses with TOML load (`Settings.load`).
  - `log.py` — `_RichFeatureHandler`, `configure_logging`, `get_logger`,
    `_log_audio`, `_log_saves`.
  - `persistence.py` — leaderboard + last-player (`_atomic_write_json`).
  - `world.py` — `World`: shared gameplay state + `reset_round()` (keystone).
  - `engine.py` — `GameLoop`: clock, dt, event pump, `display.flip()`, state
    dispatch; `tick(events=None)` seam for the sim.
  - `state.py` — `State` + `FSMContext` + `Menu`/`GetName`/`Playing`/`Paused`/
    `GameOver`.
  - `entities/` — `bullet`, `particles`, `player`, `enemy`, `powerups`.
  - `rendering/` — `text`, `map`, `hud`. Draw functions live here, but `map.py`
    also houses the biome *logic* (`generate_map_data`, `get_tile_biome`); the
    whole package is excluded from coverage (see Known smells).
  - `assets/` — packaged `music/your_8bit_music.ogg` + `text/music_credittxt`,
    resolved via `importlib.resources` by `assets/__init__.py:AssetRegistry`.
- `config.toml` — cwd-relative user overrides (flat scalars + `[palette]`);
    defaults as fallback on missing/malformed.
- `dweller-ai-py` — minified code-golf variant of the same game (curiosity
  artifact, not canonical; do not edit as source).
- `archives/` — older versions (alpha/beta/charlie/final-cut). **Gitignored.**
- `agent/` — `agent-behaviour.md`, `agent-architecture.md` (this file),
  `agent-history.md`.
- `tests/` — pytest suite (logic + hypothesis + headless sim + smoke boot).
- `time_dweller_leaderboard.json`, `time_dweller_last_player.json` — runtime
  state. **Gitignored** (regenerated on first run; no seed shipped).
- `.github/workflows/ci.yml`, `.pre-commit-config.yaml`, `pyproject.toml` —
  tooling.

The single-file `dweller.py` this project started from was deleted at the
cutover (commit 15); `time_dweller` is the sole import surface.

## Architecture

Layered package. `World` (`world.py`) is the keystone — it holds the shared
per-frame / per-round state every entity and state reads (`dt`, `map_data`,
`enemy_speed_factor`, all eight sprite groups, the per-round stats/spawn
timers, `settings`), with `reset_round()` as the single round-start empty-
groups + zero-stats + regen-map path.

- `engine.GameLoop` owns the clock, dt, the event pump, and `display.flip()`,
  and dispatches each frame to the current `state.State`. `tick(events=None)`
  is the seam the headless sim uses to inject synthetic events; `run` loops
  until the context's `running` flag clears. Event-driven transitions
  (returned by `handle_event`) apply before this frame's update/draw;
  logic-driven transitions (returned by `update`, i.e. the player dying)
  apply after draw so the death frame still renders.
- `state.py` FSM: `MenuState` / `GetNameState` / `PlayingState` /
  `PausedState` / `GameOverState`, each with `on_enter` / `handle_event` /
  `update` / `draw`. UI locals that were `main()` locals live on the relevant
  state objects; cross-state bits (`player_name`, `leaderboard`, `running`)
  ride `FSMContext`.
- `entities/` hold a `world` reference at construction and read
  `world.dt` / `world.map_data` / `world.enemy_speed_factor` off it (sprite
  groups forward args to every sprite's `update`, so `world` can't go through
  the group call).
- `rendering/` holds the draw functions (`draw_text`, `draw_text_menu_item`,
  `draw_map_on_surface`, `draw_health_bar`) plus the biome logic
  (`generate_map_data`, `get_tile_biome`) in `map.py`. The biome logic is pure
  and tested (`tests/test_map.py`), but the whole `rendering/` package is
  omitted from the coverage gate (see Known smells).
- `config.Settings` / `Palette` wrap the tuning constants and load overrides
  from `config.toml` via `tomllib` (defaults as fallback).

Biome system: tile codes for grass/sand/water; `generate_map_data` builds a
procedural grid; `get_tile_biome` resolves a world coord to a tile; movement
on water costs speed (see `Player`/`Enemy` water handling).

## Project-specific conventions

- **Section dividers:** `# --- Section Name ---` is used in `pyproject.toml`;
  `src/` uses it sparingly (e.g. the long-dash block around the `Settings`
  dataclass in `config.py`).
- **Game state strings:** `menu`, `get_name`, `playing`, `game_over`,
  `paused` — the FSM states in `state.py`.
- **Domain vocabulary (seed):** player, enemy, bullet, boost (fire-rate +
  spread), power-up, explosion, splatter (permanent blood mark), dust
  particle, ripple particle, biome (grass / sand / water), leaderboard,
  last-player-name. Reuse these terms; evolve the list here as the project
  grows.

## Known smells (flagged, not fixed)

Kept here so a future pass can find them; each preserves current behaviour and
fixing it is a deliberate follow-up, not a drive-by.

- **`FireRatePowerUp.apply_effect` writes `world.enemy_speed_factor` directly**
  (`entities/powerups.py`) — a cross-domain write through the World (a
  powerup shouldn't own the enemy-balance knob). Pinned by
  `tests/test_powerups.py`. Decoupling via an event queue is the follow-up.
- **`draw_map_on_surface` mutates the global RNG** (`rendering/map.py`) — it
  re-seeds the global stream per tile (`random.seed(tile_index)` then
  `random.randint` for speckles / sand lines / water ripples) so the procedural
  textures are deterministic, then re-randomises it at the end
  (`random.seed()`). Mutating the global RNG from a draw function couples
  rendering to the game RNG and makes draw order observable; fixing it with a
  local `random.Random` would change the per-tile textures. Flagged with a
  `TODO` in the source. The map-gen-determinism property test seeds around the
  call to stop the mutation leaking across tests.
- **Music starts in `MenuState.on_enter`, guarded by `get_busy()`**
  (`state.py`) — the `if not pygame.mixer.music.get_busy()` guard means
  returning to the menu (from pause / game-over) does not restart the track.
  The guard is load-bearing; do not remove it.
- **`AssetRegistry` lives in `assets/__init__.py`, not a sibling `assets.py`**
  — Python resolves `time_dweller.assets` to the package directory, so a
  sibling `assets.py` would be shadowed and unimportable. Documented in the
  module docstring; the original plan sketched `assets.py`.
- **`Settings` / `Palette` are staged wiring** (`config.py` / `world.py`) —
  `World.settings` holds a `Settings` instance loaded from `config.toml`, but
  the entities still read the raw constants from `config.py`, not
  `world.settings`. The TOML overrides therefore do not yet affect gameplay;
  wiring `world.settings` into the entities is a follow-up (documented in
  `config.toml`).
- **The coverage gate omits `rendering/*`, which contains tested logic**
  (`pyproject.toml`) — the `--cov` `omit` drops the whole `rendering/` package
  to avoid requiring headless draw coverage, but `map.py`'s `generate_map_data`
  / `get_tile_biome` are pure logic covered by `tests/test_map.py`. Excluding
  them keeps the gate honest about the *non-rendering* logic it measures, at
  the cost of not counting that tested biome logic toward the percentage.

## Discrepancies vs `agent-behaviour.md` — all resolved

Found during the onboarding review (2026-07-23); all six were resolved on the
`feature/dweller-conformance` branch (atomic commits, in safe order). Kept
here as a record of what was adapted.

- **Indentation (was #1):** the original `dweller.py` used **4 spaces**; house
  style is **2 spaces** (behaviour §3). Resolved by a tokenizer-aware re-indent:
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
- **Not importable / no `__main__` guard (was #6):** execution is wrapped in
  `def main()` + `if __name__ == "__main__": main()`, so the package is
  importable without starting the game; `tests/conftest.py` imports it
  directly (the exec-head workaround is gone).

## Testing

`tests/` holds the pytest suite (61 tests, all passing; coverage 83.84% on
logic). Run via `./.venv/bin/python -m pytest` (the `addopts` apply the
`--cov=time_dweller --cov-fail-under=80` gate; rendering/* and the entry
points are omitted). Coverage:

- `test_leaderboard.py` — leaderboard save/load roundtrip, corrupt-file
  tolerance, descending sort, top-5 slice return; last-player-name save/load.
- `test_map.py` — `generate_map_data` dimensions + tile codes in range;
  `get_tile_biome` lookup + negative/overflow clamping.
- `test_entities.py` — `Player` (damage clamp, fire-rate boost + clamp, reset,
  fire-rate gating, move/clamp), `Enemy` (HP/colour mapping, off-screen spawn,
  lethal vs non-lethal death bookkeeping), `Bullet` (movement, off-screen
  kill).
- `test_state.py` — FSM transitions (menu → get-name → playing, get-name Enter
  reset paths, pause resume/menu, game-over → menu).
- `test_settings.py` — `Settings` / `Palette` TOML load: missing/corrupt
  defaults, overrides + defaults, round-trip, hypothesis (int override +
  default, palette round-trip).
- `test_properties.py` — hypothesis properties: map-gen determinism under a
  seed, leaderboard sort invariant, biome clamp at edges, player-movement
  clamp within screen.
- `test_sim.py` — headless seeded FSM sim (menu → get-name → playing → engage
  → quit), forced death (enemies on a stationary player → GameOverState +
  saved leaderboard), deterministic bullet kill (+10 score), GameOverState
  RETURN → MenuState.
- `test_powerups.py` — `FireRatePowerUp.apply_effect` (fire-rate + enemy-speed
  write), `update` glow branch while alive, despawn past lifespan.
- `test_log.py` — `configure_logging` / `get_logger` naming.
- `test_assets.py` — `AssetRegistry` music/text resolve + miss, sprite/sound
  stub round-trip.
- `test_smoke_boot.py` — runs `python -m time_dweller` as a real subprocess
  under SDL dummy drivers and confirms it boots (marked `smoke`).

`time_dweller` is importable (execution is guarded behind
`if __name__ == "__main__": main()`), so `conftest.py` imports it directly,
initialises pygame headless (SDL dummy drivers), sets a display, and stashes
the runtime `World` on `time_dweller._world` (a test seam). The `td` fixture
returns the module object, so tests use plain attribute access
(`td.Player`, `td.SCREEN_WIDTH`, …); the `isolated_cwd` fixture runs
leaderboard/last-player I/O in a temp dir.
