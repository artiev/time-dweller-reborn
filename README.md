# Time Dweller

A tiny "retro" arcade shooter with simple gameplay that gets challenging fast.
Enemies spawn at the edges and **only move when you move** — but they keep
spawning whether you move or not. You can only run and gun, and the boost will
save your bacon (at a cost).

Originally AI-generated with Gemini as a bit of fun; reborn as a maintained,
layered, tested, typed package.

---

## User

### Requirements

- Python 3.12+
- `pygame-ce`, `rich` (installed automatically with the package)

### Install & run

```bash
# from the project root
python3.12 -m venv .venv
. .venv/bin/activate
pip install -e .[dev]          # installs the game + dev tooling (ruff, mypy, …)

time-dweller                  # console script, OR:
./.venv/bin/python -m time_dweller
```

The game opens on the **menu**. Enter your name, then start hunting.

### How to play

| Action          | Control                          |
|-----------------|----------------------------------|
| Move            | `W` `A` `S` `D` or arrow keys    |
| Aim             | Mouse cursor                     |
| Shoot           | Automatic — fires toward the cursor while you move |
| Pause / resume  | `Esc` (resume also: `M` / `Enter` / click) |
| Menu navigation | `W`/`S` or ↑/↓, then `Enter`/`Space` or left-click |
| Name entry      | Type, `Backspace` to delete, `Enter` to confirm |

**Core mechanics:**

- **Run and gun.** You auto-fire toward the mouse cursor, but only while you're
  moving. Stand still and you stop shooting — but enemies stop too.
- **Enemies move when you move.** Every step you take, the horde steps too.
  Position carefully.
- **Enemy health is colour-coded:** yellow = 1 HP, orange = 2 HP, red = 3 HP.
- **Boost (fire-rate power-up).** Picking it up raises your fire rate and
  bullet spread — **but also speeds the enemies up.** A trade-off: more
  dakka, more danger.
- **Health.** You start with 5 HP (bar, top-left). Touch an enemy and you
  take damage.
- **Score.** +10 per enemy killed. The top 5 scores are kept in a local
  leaderboard; your name is remembered between runs.

### Tips

- Enemies spawn at the edge, so beware.
- Enemies only move when you move, but they keep spawning whether you move or
  not.
- You can only run and gun.
- Boost will save your bacon — but it makes the horde faster too.

### Music

Music by
[NoCopyrightSound633](https://pixabay.com/users/nocopyrightsound633-47610058/?utm_source=link-attribution&utm_medium=referral&utm_campaign=music&utm_content=323176)
from [Pixabay](https://pixabay.com/music/). The track
(`your_8bit_music.ogg`) and the credit file ship inside the package
(`time_dweller.assets.music` / `time_dweller.assets.text`) and are resolved at
runtime via `importlib.resources`, so the game no longer reads them off the
cwd.

### Runtime state

`time_dweller_leaderboard.json` and `time_dweller_last_player.json` are
per-machine runtime state written to the cwd — they are gitignored and
regenerated on first run. `config.toml` (also cwd-relative) overrides the
tuning defaults baked into `time_dweller.config.Settings` / `Palette`; a
missing or malformed file falls back to the defaults.

---

## Developer

### Project layout

```
src/time_dweller/               # the game (src-layout, installable)
  __init__.py                   # re-exports the public API
  __main__.py                   # python -m time_dweller -> main()
  main.py                       # wires Settings + World + GameLoop, runs
  config.py                     # constants + Settings/Palette dataclasses (TOML)
  log.py                        # _RichFeatureHandler, configure_logging, get_logger
  persistence.py                # leaderboard + last-player (atomic writes)
  world.py                      # World: shared gameplay state + reset_round()
  engine.py                     # GameLoop: clock, dt, event pump, dispatch
  state.py                      # FSM: State + Menu/GetName/Playing/Paused/GameOver
  entities/                     # bullet, particles, player, enemy, powerups
  rendering/                    # text, map, hud (draw-only; excluded from coverage)
  assets/                       # packaged music + text, resolved via importlib.resources
config.toml                     # cwd-relative user overrides (defaults as fallback)
tests/                          # pytest + hypothesis + headless sim
agent/                          # agent contract + project facts + running log
  agent-behaviour.md            #   how the agent works (project-agnostic, semi-static)
  agent-architecture.md         #   project-specific facts (stack, deps, layout, architecture)
  agent-history.md              #   running log of decisions/commits/bug-hunts
pyproject.toml                  # hatchling, ruff, yapf, mypy, pytest-cov, hypothesis
.pre-commit-config.yaml         # trailing-whitespace / eof / ruff / yapf / mypy
.github/workflows/ci.yml        # ruff + mypy + pytest
```

The single-file `dweller.py` this project started from was deleted at the
cutover (commit 15) — `time_dweller` is now the sole import surface.

### Environment

- **Python 3.12** in `./.venv/`. Always run through the venv:
  `./.venv/bin/python`, `./.venv/bin/pytest`, `./.venv/bin/ruff`,
  `./.venv/bin/mypy`.
- **Runtime deps:** `pygame-ce`, `rich`. **Dev:** `pytest`, `pytest-cov`,
  `hypothesis`, `ruff`, `mypy`, `yapf`, `pre-commit` (all via
  `pip install -e .[dev]`).
- **Run model:** installable src-layout package with a `time-dweller` console
  script and `python -m time_dweller`.

### Tests

```bash
./.venv/bin/python -m pytest            # run the suite (coverage gate ≥80% on logic)
./.venv/bin/python -m pytest -v         # verbose
```

The suite covers pure logic (leaderboard save/load, spawn-interval & bullet-
spread math, collisions, map/biome generation), hypothesis property tests
(map-gen determinism, leaderboard sort invariant, biome clamp, player-
movement clamp), a headless seeded FSM sim (menu → get-name → playing →
engage → quit, forced death, deterministic bullet kill), plus a **headless
smoke boot** that launches `python -m time_dweller` with
`SDL_VIDEODRIVER=dummy` / `SDL_AUDIODRIVER=dummy` and confirms it boots.

To smoke-run the game itself headless:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m time_dweller
```

### Agent conventions

Read `agent/agent-behaviour.md` before touching code — it defines the stack,
coding/comment/logging/git/commit conventions, the commit-by-commit workflow,
and the bug-hunt protocol. Project-specific facts (deps, architecture, the
list of known smells) live in `agent/agent-architecture.md`; the running log is
`agent/agent-history.md`.

Style highlights (see the behaviour file for the full rules):

- **PEP 8**, with a deliberate house exception: **2-space indentation**
  (enforced by `yapf`; `ruff` is lint-only).
- Clear, stateful names; reuse the established domain vocabulary (player,
  enemy, bullet, boost, power-up, explosion, splatter, biome, …).
- Module + function/class docstrings; comments explain *why*, not *what*.
- Diagnostics via `rich`-rendered logging, not `print()`.
- Atomic file writes for state (write-temp + `os.replace`).

### Architecture

Layered package; `World` (`world.py`) is the keystone — it holds the shared
per-frame / per-round state every entity and state reads, with `reset_round()`
as the single round-start path. `engine.GameLoop` drives the clock, dt, event
pump, and display flip, dispatching each frame to the current `state.State`
(menu / get-name / playing / paused / game-over); states return a new state to
transition. Entities (`entities/`) hold a `world` reference at construction and
read `world.dt` / `world.map_data` / `world.enemy_speed_factor` off it.
Rendering (`rendering/`) is pure draw code. `config.Settings` / `Palette` load
tuning from `config.toml` (TOML, defaults as fallback). Full breakdown in
`agent/agent-architecture.md`.
