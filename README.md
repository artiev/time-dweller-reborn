# Time Dweller

A tiny "retro" arcade shooter with simple gameplay that gets challenging fast.
Enemies spawn at the edges and **only move when you move** — but they keep
spawning whether you move or not. You can only run and gun, and the boost will
save your bacon (at a cost).

Originally AI-generated with Gemini as a bit of fun; reborn as a maintained
project.

---

## User

### Requirements

- Python 3.9+
- `pygame` (and `rich` for dev logging)

### Install & run

```bash
# from the project root
python3.9 -m venv .venv
. .venv/bin/activate
pip install pygame rich

./.venv/bin/python dweller.py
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
from [Pixabay](https://pixabay.com/music/).

### Runtime state

`time_dweller_leaderboard.json` and `time_dweller_last_player.json` are
per-machine runtime state — they are gitignored and regenerated on first run.

---

## Developer

### Project layout

```
dweller.py                      # the game (canonical source, ~960 lines)
dweller-ai-py                   # minified code-golf variant (curiosity, not source)
archives/                       # older alpha/beta/charlie/final-cut versions (gitignored)
agent/                          # agent contract + project facts + running log
  agent-behaviour.md            #   how the agent works (project-agnostic, semi-static)
  agent-architecture.md         #   project-specific facts (stack, deps, layout, architecture)
  agent-history.md              #   running log of decisions/commits/bug-hunts
tests/                          # pytest suite
your_8bit_music.ogg             # music asset
music_credittxt                 # music credit
pyproject.toml                  # dev deps + pytest config only (no package)
```

### Environment

- **Python 3.9.6** in `./.venv/` (floor: 3.9+). Always run through the venv:
  `./.venv/bin/python`, `./.venv/bin/pytest`.
- **Runtime deps:** `pygame`, `rich`. **Dev:** `pytest`.
- **Run model:** loose single-file script — `./.venv/bin/python dweller.py`.
  No package, no entry point, no `pip install -e`.

### Tests

```bash
./.venv/bin/python -m pytest            # run the suite
./.venv/bin/python -m pytest -v         # verbose
```

The suite covers pure logic (leaderboard save/load, spawn-interval & bullet-
spread math, collisions, map/biome generation) plus a **headless smoke boot**
that initializes pygame with `SDL_VIDEODRIVER=dummy` / `SDL_AUDIODRIVER=dummy`
and ticks a few frames without a display.

To smoke-run the game itself headless:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python dweller.py
```

### Agent conventions

Read `agent/agent-behaviour.md` before touching code — it defines the stack,
coding/comment/logging/git/commit conventions, the commit-by-commit workflow,
and the bug-hunt protocol. Project-specific facts (deps, architecture, the
current list of code-vs-rules discrepancies) live in
`agent/agent-architecture.md`; the running log is `agent/agent-history.md`.

Style highlights (see the behaviour file for the full rules):

- **PEP 8**, with a deliberate house exception: **2-space indentation**.
- Clear, stateful names; reuse the established domain vocabulary (player,
  enemy, bullet, boost, power-up, explosion, splatter, biome, …).
- Module + function/class docstrings; comments explain *why*, not *what*.
- Diagnostics via `rich`-rendered logging, not `print()`.
- Atomic file writes for state (write-temp + `os.replace`).

> **Note:** `dweller.py` predates these rules and initially diverged in a few
> places (4-space indent, missing docstrings, `print()` diagnostics,
> non-atomic saves, import order, no `__main__` guard). All six were resolved
> on the `feature/dweller-conformance` branch as dedicated atomic commits —
> see `agent/agent-architecture.md` → "Discrepancies … all resolved" and
> `agent/agent-history.md` for the record.

### Architecture of `dweller.py`

Top to bottom: module constants (~92) → helper functions (text drawing,
leaderboard/last-player save/load, map generation, biome lookup, health bar,
logging setup) → entity classes (`Player`, `Enemy`, `Bullet`,
`FireRatePowerUp`, `Explosion`, `PermanentSplatterMark`, `DustParticle`,
`RippleParticle`) → `def main()` (guarded by `if __name__ == "__main__":`):
pygame init preflight → game state machine (`menu`, `get_name`, `playing`,
`game_over`, `paused`) → music load → main loop (event handling → state
drawing & logic). Full breakdown in `agent/agent-architecture.md`.