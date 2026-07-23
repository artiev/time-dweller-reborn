# Agent History — time-dweller-reborn

> Running log, **constantly appended**. One dated entry per commit (what +
> why), plus bug-hunt records (per behaviour §9) and rule-evolution notes. If
> you resume and the log is behind the commits, backfill before new work. The
> bug-hunt gotchas are the most valuable output of the project.

## 2026-07-23 — Session 1: agent folder established

- **What:** Created the `agent/` folder with three files:
  - `agent-behaviour.md` — project-agnostic, semi-static blueprint (10
    sections + §2a file-roles + §2b new-project onboarding).
  - `agent-architecture.md` — project-specific "need to know" for
    time-dweller-reborn (definition, stack, deps, layout, architecture,
    conventions, current discrepancies).
  - `agent-history.md` — this running log.
- **Why:** the human wanted a behavioural contract distilled from the
  randonneur `agent/` folder, adapted to this project. The original template
  mixed generic rules with project-specific examples; we split them so the
  behaviour file is a reusable blueprint and the architecture file holds the
  living project facts.
- **Decisions made (rule-by-rule):**
  - §1 Technology: loose-script run model; deps recorded in architecture.
  - §2 Working mode: revised the commit/push rule — never push; on the
    default branch ask before every commit; on a `feature/` branch commits
    auto-proceed; ask up front whether a feature branch is needed; flag
    merge-conflict risk with existing branches.
  - §2a/§2b: three-file split (behaviour / architecture / history);
    onboarding rule — build architecture file during exploration, review
    codebase against behaviour, raise every discrepancy, offer to adapt per
    branching + commit strategy.
  - §3 Coding: PEP 8 with a deliberate 2-space-indent house exception;
    flag-and-offer on discrepancy; clear/stateful names + harmonized domain
    vocabulary; atomic writes; no deps without asking.
  - §4 Comments: module + function docstrings, why-not-what comments,
    `# --- Name ---` dividers (project convention, recorded in architecture).
  - §5 Logging: screen is the user channel; `rich`-rendered stdlib logging
    (house standard); preflight failures to stderr + non-zero exit.
  - §6 Git: conventional-commits with trailing period; `Data:` commit per
    new dataset/asset; `Co-Authored-By` trailer; no push/rebase/force-push
    unless asked.
  - §7–§10: adapted verification (real headless pygame / pty), generic
    bug-hunt protocol, generic communication rules.
- **Discrepancies raised (not yet fixed):** see `agent-architecture.md` →
  "Current discrepancies" (4-space indent, missing docstrings, `print()`
  diagnostics, non-atomic saves, import order, no tests). To be offered as
  refactors next, per the branching + commit strategy.
- **Not committed:** no git commits made this session (none requested).
  Files are written to the working tree only.

## 2026-07-23 — Session 1 (continued): README rewrite + pytest suite

- **README rewrite:** replaced the stub `README.md` with User and Developer
  sections. User: requirements, install/run, controls table, core mechanics
  (run-and-gun auto-fire, enemies-move-when-you-move, colour-coded HP, the
  boost trade-off), tips, music credit, runtime-state note. Developer: project
  layout, environment (Python 3.9.6 venv, deps, loose-script run model), tests
  (how to run, what's covered, headless smoke-run command), agent-conventions
  pointer + style highlights, the `dweller.py` architecture summary, and a
  note pointing at the flagged discrepancies.
- **pytest suite added** (31 tests, all passing):
  - Installed `pytest 8.4.2` + `rich 15.0.0` into the venv (rich is a
    house-standard dep per behaviour §5).
  - Added `pyproject.toml` (lightweight: project metadata + dev/runtime
    optional-deps + pytest config + `smoke` marker; no package, no entry
    point, no build-system, per the loose-script run model).
  - `.gitignore`: added `time_dweller_leaderboard.json`,
    `time_dweller_last_player.json` (runtime state, regenerated per machine),
    plus `__pycache__/` and `.pytest_cache/`.
  - `tests/conftest.py` execs the head of `dweller.py` (everything before
    `pygame.init()`) into a namespace and injects the two post-init globals
    (`current_game_map_data`, `current_enemy_speed_factor`) that class methods
    reference. This tests the real code without modifying the canonical source
    (which has no `__main__` guard — a flagged refactor, not a drive-by fix).
  - `tests/test_leaderboard.py`, `tests/test_map.py`, `tests/test_entities.py`
    cover the pure logic; `tests/test_smoke_boot.py` runs the game as a real
    subprocess under SDL dummy drivers and asserts it boots + ticks without
    crashing.
- **Test-design corrections worth recording (gotchas):**
  - `add_score_to_leaderboard` does **not** truncate its input list in place —
    it appends + sorts in place, then **returns** `leaderboard_data[:5]`. The
    cap takes effect at the call site (`leaderboard = add_score_to_leaderboard(...)`
    reassigns to the slice). Tests must assert on the return value, not the
    input list length.
  - `pygame.sprite.Sprite.alive()` means "is in ≥1 group", **not** "health > 0".
    A non-lethal `take_damage` only `kill()`s on lethal hits; to assert
    "stays alive" for a non-lethal hit, the sprite must first be added to a
    group.
- **Architecture file updated:** deps marked installed with versions; the "no
  tests" discrepancy removed and a Testing section added; added a new flagged
  discrepancy — `dweller.py` has no `__main__` guard (not importable without
  starting the game).
- **Not committed:** still no git commits (none requested).

## 2026-07-23 — Session 1 (continued): discrepancy refactors on feature/dweller-conformance

Branch `feature/dweller-conformance` created (auto-commit per §2). The repo
had no commits, so the baseline was committed first as atomic foundational
commits: initial game import + .gitignore; agent contract files; README
rewrite; pyproject + pytest suite (31 tests green). Then the six flagged
discrepancies, in safe order, each its own atomic commit + this log entry.

### Commit — Refactor: Reorder imports stdlib-first in dweller.py.
- **What:** Moved the stdlib imports (`json`, `math`, `os`, `random`) ahead of
  `pygame`, grouped stdlib → third-party with a blank line between, and
  dropped the two inline "what" comments.
- **Why:** PEP 8 / behaviour §3 wants stdlib leading; `dweller.py` led with
  `import pygame`. Discrepancy #5.
- **Verified:** `pytest` 31 passed.

### Commit — Refactor: Make state saves atomic via write-temp and os.replace.
- **What:** Added a private `_atomic_write_json(path, data)` helper (write to
  `path + ".tmp"`, `json.dump`, `os.replace` onto the target; on failure remove
  the temp and re-raise) and routed `save_leaderboard` / `save_last_player_name`
  through it. The `print`-on-error stays for now (discrepancy #3 swaps it for
  logging).
- **Why:** behaviour §3 wants atomic, idempotent state writes so a crash
  mid-save can't leave a partial/corrupt leaderboard or last-player file.
  Discrepancy #4.
- **Verified:** `pytest` 31 passed (save/load roundtrip still green).

### Commit — Doc: Add module and function/class docstrings to dweller.py.
- **What:** Added a module docstring and one-line imperative docstrings to every
  public module function, every class, and every non-trivial method (40 added;
  the five that already had docstrings were left alone). Done via a deterministic
  insert script keyed on (class, name) so the four colliding `def update(self):`
  methods each got the right per-class docstring.
- **Why:** behaviour §4 wants a module docstring and one-line docstrings on
  public/non-trivial functions and classes. Discrepancy #2.
- **Verified:** `ast.parse` OK; `pytest` 31 passed.

### Commit — Refactor: Replace print diagnostics with rich logging.
- **What:** Added a `# --- Logging ---` section: a `_RichFeatureHandler` that
  renders `<symbol> <feature> · <message>` via rich (coloured symbol,
  `highlight=False`), `configure_logging(verbose)` (single handler, re-callable,
  clears old handlers so toggling never stacks), and `get_logger(feature)`.
  Added `_log_saves` / `_log_audio` feature loggers. Replaced the four `print()`
  diagnostics (two save errors, music loaded/not-found/load-error, music
  play-error) with `_log.error` / `_log.warning` / `_log.info`. Made
  `pygame.init()`/`mixer.init()` a preflight: on `pygame.error`, print to
  stderr and `sys.exit(1)`. `configure_logging()` is called at startup.
- **Why:** behaviour §5 — screen is the user channel; diagnostics go through
  rich-rendered logging, not `print()`; preflight failures go to stderr + exit
  non-zero. Discrepancy #3.
- **Gotcha:** moving `pygame.init()` inside a `try:` broke the test harness —
  `conftest._split_head` anchored on the `pygame.init()` line, which is now
  indented inside the try, so the exec'd head ended at a bare `try:` and raised
  IndentationError. Re-anchored the split on the `# --- Pygame Initialization ---`
  divider (the start of the execution section). This is temporary; discrepancy #6
  (the `__main__` guard) will replace the exec-head hack with a direct import.
- **Verified:** `ast.parse` OK; `pytest` 31 passed (incl. headless smoke boot,
  which exercises the real `configure_logging` + music logging path).
### Commit — Refactor: Guard dweller.py execution behind __main__.
- **What:** Wrapped the execution section of dweller.py (from the `# --- Pygame
  Initialization ---` divider through EOF — pygame preflight, state setup, the
  state machine, music loading, and the main loop) in a `def main():` function,
  declaring `global current_enemy_speed_factor, current_game_map_data, dt` as
  its first line (those three module globals are assigned in `main()` and read
  by entity methods), re-indented the block by +4 spaces, and appended
  `if __name__ == "__main__": main()`. Rewrote `tests/conftest.py` to drop the
  exec-head hack and `import dweller as _dweller` directly (now safe because
  execution is guarded), then converted the three logic test files from
  `dweller["X"]` dict access to `dweller.X` attribute access (the fixture now
  returns the module object, not a namespace dict). Updated the smoke-boot test
  docstring (the `__main__` guard is exactly why the subprocess launch still
  works while a plain import no longer starts the game).
- **Why:** behaviour §3 wants importable, side-effect-free modules; a script
  that runs the game on import can't be unit-tested directly. Discrepancy #6.
- **Gotcha:** `main()` reads/writes three module globals that the class methods
  also reference (`current_enemy_speed_factor`, `current_game_map_data`, `dt`),
  so it must `global`-declare them or `main()` would create locals and the
  methods would read stale module-level values. The `dweller` fixture has to
  re-inject those three globals itself, since they're normally set inside
  `main()` which the tests never call.
- **Verified:** `ast.parse` OK; `pytest` 31 passed (logic + headless smoke
  boot — the smoke boot exercises the real `main()` path via subprocess).

### Commit — Refactor: Re-indent dweller.py to 2-space house style.
- **What:** Re-indented all of `dweller.py` from 4-space to 2-space block
  indentation (house style, behaviour §3). Done with a tokenizer-aware script:
  block indentation is recomputed as `depth * 2` (tokenize INDENT/DEDENT give
  the nesting depth per line), and continuation-line alignment is preserved as
  `new_base + (orig_indent - orig_base)` so paren-aligned args keep their
  relative position. 852 lines changed, all pure whitespace.
- **Why:** behaviour §3 mandates 2-space indentation; the file was 4-space
  (except the logging section added in #3, which was already 2-space — so the
  file was mixed). Discrepancy #1, the last of the six.
- **Gotcha:** the file was *mixed* 2/4-space (the #3 logging section was
  already 2-space), so a naive "halve every line's leading whitespace" would
  have corrupted the 2-space parts (e.g. depth-2 lines at 4 would have stayed
  4 instead of staying at their correct 4, and depth-1 lines at 2 would have
  become 1). Recomputing from nesting depth instead of scaling the raw indent
  is what made the already-conforming logging section come out byte-identical
  (verified). Continuation lines aligned under opening parens land on odd
  columns (e.g. 25, 27) — that's paren alignment, not block indent, so it's
  expected and not a 2-space violation.
- **Verified:** `ast.parse` OK; `pytest` 31 passed (incl. headless smoke boot,
  which exercises the real `main()` path end to end). Diff is 852+/852- with
  no content changes; logging region (L26-78) byte-identical to pre-refactor.
- **Architecture:** all six discrepancies now resolved; updated
  `agent-architecture.md` ("Discrepancies … all resolved") and the README
  developer note + architecture sketch accordingly.

### Commit — Doc: Add fast-forward-only integration rule to the git section.
- **What:** Added a §6 rule: integrate feature branches by fast-forward only —
  rebase onto the target and fast-forward the target to the tip (or point an
  unborn/empty target at the tip); never create a merge commit. Reconciled the
  existing "don't rebase/force-push unless asked" line so rebase is framed as
  the landing tool, not a history-rewrite tool.
- **Why:** user stated this as a hard rule while planning the architecture
  refactor ("rebase is a rule, never merge, always fast forward"). Recorded in
  memory as `git-fast-forward-no-merge`.
- **Verified:** no code change; behaviour file edit only.

## Session 2 — 2026-07-23 — architecture refactor (feature/architecture)

Branched `feature/architecture` off `main` (which was fast-forwarded from
`feature/dweller-conformance` — never merge, always fast-forward). 16-commit
plan approved: split `dweller.py` into a layered `src/time_dweller/` package
(engine / state / entities / rendering / config / assets) with ruff+mypy+yapf+
pytest-cov+hypothesis+pre-commit+CI, Python 3.12, pygame-ce, dataclass+TOML
config, AssetRegistry. Strategy: `dweller.py` stays the import surface and
re-exports from the package; it thins to a shim then is deleted at the
cutover. Keystone is a `World` context object that absorbs the three mutable
module globals (`dt`, `current_game_map_data`, `current_enemy_speed_factor`).

### Commit — Chore: Add packaging, tooling, and the package skeleton.
- **What:** Recreated `.venv` with Python 3.12.13 (was 3.9.6). New
  `pyproject.toml`: hatchling build backend, src-layout
  (`packages = ["src/time_dweller"]`), runtime deps `pygame-ce>=2.5` + `rich`,
  dev extras `pytest/pytest-cov/hypothesis/ruff/mypy/yapf/pre-commit`,
  `requires-python = ">=3.12"`. Ruff lint-only (select E/F/W/I/UP/B/SIM/PIE/RUF,
  ignore E501) with `dweller.py` + `tests/` excluded until the cutover. yapf
  formatter configured 2-space (`indent_width=2`, `continuation_indent_width=2`,
  `column_limit=99`). mypy strict on `time_dweller.*`, `dweller` set to
  `follow_imports="skip"` (legacy untyped file imported by the `__main__`
  stub), `pygame`/`pygame_ce` `ignore_missing_imports`. Added
  `.pre-commit-config.yaml` (ruff check + yapf --diff + mypy + generic hooks,
  all `language: system`, `dweller.py`/`tests/` excluded from the mutators)
  and `.github/workflows/ci.yml` (3.12, `pip install -e .[dev]`, ruff + yapf +
  mypy + pytest with dummy SDL drivers). Created `src/time_dweller/__init__.py`
  + `__main__.py` (entry stub that adds the repo root to `sys.path` and calls
  `dweller.main`; repoints to `time_dweller.main:main` at commit 12). Updated
  `.gitignore` for build/cache artifacts. Updated `agent-architecture.md`
  stack/deps/layout to the new reality.
- **Why:** start of the long architecture refactor; lock the tooling + package
  shape up front so every later commit lands into a gated, installable
  package. Plan commit 1.
- **Gotcha — ruff format can't do 2-space.** The plan assumed "ruff is the
  formatter that honors 2-space indent." It does not: ruff's formatter is
  black-compatible and forces 4-space (or tabs); there is no `indent-width`
  field (confirmed empirically — `ruff format --diff` wanted to convert the
  2-space `__main__.py` to 4-space). ruff *lint* is fine with 2-space (no
  E111/E112 indent errors). Resolution, chosen by the user: **ruff for lint
  only, yapf for formatting (2-space)**. So the gate is `ruff check` + `yapf
  --diff`, NOT `ruff format`. Recorded in `agent-architecture.md` stack.
- **Gotcha — mypy followed the `dweller` import.** `mypy src/time_dweller`
  analyzed the legacy `dweller.py` (161 errors) because `__main__.py` imports
  it; `exclude` only stops top-level targets, not followed imports. Fixed with
  a `[[tool.mypy.overrides]] module = ["dweller"] follow_imports = "skip"`,
  which makes `dweller.main` `Any` and clears the untyped-call errors.
- **Gotcha — zsh globbed `.[dev]`.** `pip install -e .[dev]` failed with "no
  matches found"; quote it as `pip install -e '.[dev]'`.
- **Verified:** `pytest` 31 passed; `python -m time_dweller` boots to the menu
  headless (music loads via the rich logger, no traceback); `ruff check .`
  clean; `yapf --diff --recursive src/time_dweller` clean; `mypy
  src/time_dweller` clean (2 files).

### Commit — Refactor: Extract constants to time_dweller.config.
- **What:** Moved every non-logging module constant (screen/FPS, colours,
  player/enemy/bullet/powerup/explosion/splatter/particle tuning, file paths,
  game states, biome map+colours+speed modifiers, health-bar UI, menu settings)
  from `dweller.py` to `src/time_dweller/config.py` (2-space, yapf-clean).
  `dweller.py` now does `from time_dweller.config import *` (facade re-export)
  so all call sites and the 31 tests that read `dweller.SCREEN_WIDTH` etc. keep
  working untouched. The logging constants (`_LOG_PARENT`, `_LOG_SYMBOL`,
  `_LOG_STYLE`, `_console`) stay in `dweller.py` — they move with the logging
  code at the next commit.
- **Why:** plan commit 2. Constants must land in `config.py` before
  log/persistence/rendering so those modules import from `config.py` directly
  instead of back from `dweller.py` (avoids circular imports).
- **Gotcha — derived constants:** `MAP_WIDTH_TILES`/`MAP_HEIGHT_TILES` (from
  `SCREEN_WIDTH`/`SCREEN_HEIGHT`/`TILE_SIZE`), `PERMANENT_SPLATTER_MAX_OFFSET_
  RADIUS` (from `ENEMY_RADIUS`), `POWERUP_GLOW_COLOR` (from `YELLOW`), and
  `MENU_TEXT_COLOR`/`MENU_HIGHLIGHT_COLOR` (from `WHITE`/`GREEN`) all derive
  from other constants — moving the whole block together preserves the
  definition order, so the derivations still resolve.
- **Gotcha — `import *` leakage is harmless here:** `config.py` has no imports
  yet, so `from time_dweller.config import *` brings exactly the constants.
  When `config.py` later gains `from dataclasses import dataclass` (commit 6)
  and `tomllib` (commit 13), `import *` would also bind `dataclass`/`tomllib`
  in `dweller` — harmless (no collision) and `dweller.py` is excluded from the
  lint gate anyway. Deleted at the cutover.
- **Verified:** `ruff check .` clean; `yapf --diff --recursive src/time_dweller`
  clean; `mypy src/time_dweller` clean (3 files); `pytest` 31 passed;
  `python -m time_dweller` boots headless.

### Commit — Refactor: Extract logging into time_dweller.log.
- **What:** Moved `_LOG_PARENT`, `_LOG_SYMBOL`, `_LOG_STYLE`, `_console`,
  `_feature_name`, `_RichFeatureHandler`, `configure_logging`, `get_logger`,
  and the `_log_saves`/`_log_audio` feature loggers from `dweller.py` into
  `src/time_dweller/log.py` (2-space, yapf-clean, fully type-annotated for
  strict mypy). `dweller.py` now re-exports the names it still uses
  (`configure_logging`, `get_logger`, `_log_saves`, `_log_audio`) via an
  explicit `from time_dweller.log import (...)`. The now-dead stdlib/rich
  imports (`logging`, `rich.console.Console`, `rich.text.Text`) were removed
  from `dweller.py` — they were only used by the moved logging code.
- **Why:** plan commit 3. Logging is self-contained (no dependency on the game
  constants), so it extracts cleanly after `config.py` and before
  `persistence.py`/`rendering` (which will use `get_logger`/`_log_saves`).
- **Gotcha — `import *` skips underscore names:** `from time_dweller.log
  import *` would only bind `configure_logging`/`get_logger` (the non-underscore
  names), not `_log_saves`/`_log_audio`/`_console`/`_LOG_*`. So the re-export is
  an *explicit* named import listing exactly what `dweller.py`'s call sites
  touch, not a star import. (The config re-export at commit 2 could use `*`
  because config has no underscore-prefixed names `dweller.py` needs.)
- **Gotcha — strict mypy on a module with rich:** rich ships `py.typed`, so
  `Console`/`Text` type-check without `ignore_missing_imports` (only
  `pygame`/`pygame_ce` need that override). Added annotations
  (`dict[int, str]`, `logging.LogRecord`, `-> logging.Logger`, etc.) so
  `mypy --strict time_dweller.log` passes.
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy
  src/time_dweller` clean (4 files); `pytest` 31 passed; headless
  `python -m time_dweller` boots and the `· audio · Loaded music` line proves
  the rich handler fires through the re-export.

### Commit — Refactor: Extract persistence into time_dweller.persistence.
- **What:** Moved `load_leaderboard`, `save_leaderboard`,
  `add_score_to_leaderboard`, `load_last_player_name`, `save_last_player_name`,
  and `_atomic_write_json` from `dweller.py` into
  `src/time_dweller/persistence.py` (2-space, yapf-clean, fully type-annotated
  for strict mypy; `ScoreEntry = dict[str, Any]` alias for a leaderboard row).
  Imports `LEADERBOARD_FILE`/`LAST_PLAYER_FILE` from `time_dweller.config`
  and `_log_saves` from `time_dweller.log` — no back-import into `dweller.py`.
  `dweller.py` re-exports the six names via an explicit named import. The
  now-dead `import json` was removed from `dweller.py` (`os` stays — the music
  load still uses `os.path.exists`).
- **Why:** plan commit 4. Persistence depends only on config paths + the saves
  logger, both already extracted, so it lands cleanly after log and before
  rendering.
- **Gotcha — bare `except:` → typed excepts:** the legacy loaders used bare
  `except:` (returns `[]`/`""` on any error). ruff `E722` forbids bare except
  in the linted package, so the new code catches
  `(OSError, json.JSONDecodeError, ValueError)` — the realistic corrupt/missing
  cases. Behavior for those cases is unchanged (return default); the only
  difference is a truly exotic non-`Exception` error would now propagate
  instead of being swallowed, which is desirable.
- **Gotcha — ruff modernisation rules applied:** `UP024` (`IOError`→`OSError`,
  since `IOError` is a 3.x alias), `UP015` (drop the default `"r"` mode arg),
  `SIM105` (the temp-cleanup `try/except OSError: pass` →
  `contextlib.suppress(OSError)`). All behavior-preserving.
- **Gotcha — `json.load` returns `Any`:** strict mypy `no-any-return` would
  flag returning it directly, so the loaders `cast(...)` the result to
  `list[ScoreEntry]` / `dict[str, Any]` before returning.
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy
  src/time_dweller` clean (5 files); `pytest` 31 passed (incl. the leaderboard
  roundtrip/corrupt-file/sort tests); headless `python -m time_dweller` boots.

### Commit — Refactor: Extract rendering into time_dweller.rendering.
- **What:** Split the three rendering concerns out of `dweller.py` into a new
  `src/time_dweller/rendering/` subpackage:
  - `text.py` — `draw_text`, `draw_text_menu_item`.
  - `map.py` — `generate_map_data`, `get_tile_biome`, `draw_map_on_surface`
    (with a `MapData = list[list[int]]` alias).
  - `hud.py` — `draw_health_bar`.
  - `__init__.py` re-exports all six names with an `__all__`.
  All fully type-annotated for strict mypy; constants imported from
  `time_dweller.config` (no back-imports). `dweller.py` re-exports the six
  names via explicit named imports (text from `rendering.text`, map trio from
  `rendering.map`, hud from `rendering.hud`). Function signatures are
  unchanged, so every call site in `main()` and the map tests keep working.
  `math`/`random` stay imported in `dweller.py` (entities + main loop still
  use them).
- **Why:** plan commit 5. Rendering depends only on config constants, so it
  extracts cleanly after persistence. This is the first *subpackage* and the
  first module that mutates the global RNG (flagged, see below).
- **Gotcha — `draw_map_on_surface` global-RNG mutation (flagged, not fixed):**
  the function reseeds the *global* `random` stream per tile
  (`random.seed(row*W + col + len(map))`) so the procedural textures are
  deterministic, then calls `random.seed()` at the end to re-randomise.
  Mutating the global RNG from a draw function couples rendering to game RNG
  and makes draw order observable. A `# TODO` was added rather than fixing it
  — switching to a local `random.Random` would change the per-tile textures
  (a visible regression), so it's deferred to a follow-up pass.
- **Gotcha — ruff modernisations applied:** `SIM108` (the `if font_name: …
  else: …` font selection → ternary), `I001` (import sorting), `W292` (trailing
  newlines). yapf then reformatted the multi-name imports to one-per-line and
  reflowed a few long `pygame.draw.line`/`circle` calls. All behavior-
  preserving.
- **Gotcha — pygame is `Any` under mypy:** with `ignore_missing_imports` on
  pygame, `pygame.Surface`/`pygame.Rect`/`pygame.font.Font` are all `Any`, so
  the rendering functions type-check trivially at the pygame boundary (return
  type `pygame.Rect` is `Any`, so `warn_return_any` doesn't fire). The
  non-pygame parts (loops, `math.sin`, colour tuples) are plain Python and
  annotated normally.
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy src/time_dweller`
  clean (9 files); `pytest` 31 passed (incl. map gen/lookup tests);
  headless `python -m time_dweller` boots.

### Commit — Refactor: Introduce World keystone; thread `world` through entities.
- **What:** Added `src/time_dweller/world.py` with a `World` dataclass
  (`dt: float`, `map_data: MapData`, `enemy_speed_factor: float`, defaults
  mirroring the round-start values; `map_data` defaults to a generated map via
  `field(default_factory=generate_map_data)`). Gave every entity constructor a
  **required first `world` param** that it stores as `self.world`:
  `Player`, `Enemy`, `Bullet`, `FireRatePowerUp`, `Explosion`,
  `PermanentSplatterMark`, `DustParticle`, `RippleParticle`. Updated every
  construction site to pass `world` — internal sites use the owning entity's
  `self.world` (e.g. `Bullet(self.world, …)` in `Player.attempt_shoot`,
  `DustParticle(self.world, …)` in `Player`/`Enemy.update`,
  `Explosion`/`PermanentSplatterMark(self.world, …)` in `Enemy.take_damage`),
  and `main()` builds `world = World()` and passes it to `Player`/`Enemy`/
  `FireRatePowerUp`. `dweller.py` re-exports `World`. `conftest` builds
  `dweller._world = dweller.World()`; `test_entities.py` passes
  `dweller._world` to every `Player`/`Enemy`/`Bullet` construction.
- **Why:** plan commit 6 — the keystone. Entity `update()` methods are called
  via pygame sprite groups, which forward args to every sprite, so `world`
  can't be passed through the group call; entities must hold the reference.
  Threading `self.world` *before* any read migrates keeps each of the
  global→world migrations (commits 7-9) a small, always-green flip.
- **Deviation from plan (noted):** the plan had commit 6 also introduce
  `Settings`/`Palette` dataclasses and have `main()` mirror the 3 globals into
  the World. Deferred both: `Settings`/`Palette` have no consumer until commit
  13 (`Settings.load`), so introducing them now would be dead code — they land
  with their first consumer. The global→World mirroring is deferred to
  commits 7/8/9, where each migration writes the global's value into the
  World *and* flips the entity read in the same commit (self-contained, no
  half-migrated state). So in this commit entities store `self.world` but do
  not read it, and the module globals remain the sole source of truth — pure
  structural plumbing, zero behavior change.
- **Gotcha — constructor param order:** `world` is the **first** positional
  param of every entity (e.g. `Bullet(world, start_pos, direction)`), not the
  last. Consistent across all 8 classes and makes the "entities live in a
  World" relationship read first at every construction site. The test
  construction sites were updated to match (`Bullet(dweller._world, pos, dir)`).
- **Gotcha — `MapData` alias imported into world.py:** `world.py` imports
  `MapData` (the `list[list[int]]` alias) and `generate_map_data` from
  `time_dweller.rendering.map`. No cycle: rendering.map → config; world →
  rendering.map + config. world is otherwise a leaf (only `dataclasses`).
- **Gotcha — conftest keeps the 3 globals:** tests still read
  `dweller.current_game_map_data` directly (e.g. the player move/clamp tests),
  so conftest still sets the 3 module globals *and* builds `_world`. The
  globals are removed one per commit in 7-9 (each removal also updates any
  test still reading that global).
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy src/time_dweller`
  clean (10 files); `pytest` 31 passed; headless `python -m time_dweller` boots.

### Commit — Refactor: Migrate dt to world.dt.
- **What:** `RippleParticle.update` now reads `self.world.dt` instead of the
  module global `dt`. `main()` sets `world.dt = dt` each frame (right after
  the `clock.tick`/clamp), mirroring the local into the World. Removed the
  `dt` global: dropped `dt` from `main()`'s `global` declaration and removed
  the `dt = 0` global init (the per-frame `dt` is now a plain `main()` local,
  set at the top of the loop). `conftest` no longer sets `_dweller.dt`; it sets
  `_dweller._world.dt = 1.0 / FPS` instead (the mirror), and the docstring
  was updated.
- **Why:** plan commit 7 — first of the three global→World migrations. `dt`
  was the smallest (only one module-global read: `RippleParticle.update`).
- **Gotcha — `dt` was both a global and a `main()` local:** the per-frame
  `dt` (`clock.tick(FPS)/1000.0`) is used directly in `main()` for the spawn-
  rate/spawn-timer math (lines 681/683), so it stays a `main()` local; only
  the *module-global* `dt` (read by `RippleParticle.update`) is removed. After
  dropping `dt` from the `global` declaration, the `dt = 0` line became a
  dead local init (overwritten in the loop before any read), so it was removed
  too.
- **Gotcha — no test reads `dweller.dt`:** only `conftest` set it, and no test
  calls `RippleParticle.update` directly (ripples spawn during gameplay, which
  the unit tests never enter; the smoke boot only reaches the menu). So
  `_world.dt`'s value is never observed by the suite — setting it in conftest
  is belt-and-braces for any future ripple test.
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy src/time_dweller`
  clean (10 files); `pytest` 31 passed; headless `python -m time_dweller` boots;
  no `dweller.dt` references remain anywhere.

### Commit — Refactor: Migrate enemy_speed_factor to world.
- **What:** `Enemy.update` reads `self.world.enemy_speed_factor` instead of
  the module global. `FireRatePowerUp.apply_effect` writes
  `self.world.enemy_speed_factor *= (1 + ENEMY_SPEED_INCREASE_PER_BOOST)`
  instead of mutating the global (the `global current_enemy_speed_factor`
  declaration is gone). `main()` now sets `world.enemy_speed_factor = 1.0` at
  round start and in both reset blocks (was `current_enemy_speed_factor =
  1.0`); `current_enemy_speed_factor` was dropped from `main()`'s `global`
  declaration. `conftest` sets `_world.enemy_speed_factor = 1.0` instead of
  the module global; docstring updated.
- **Why:** plan commit 8 — second global→World migration. The factor is
  shared round state read by every enemy and written by the power-up, so it
  belongs on the World all entities already hold a reference to.
- **Gotcha — cross-domain write preserved (known smell):** `apply_effect`
  writes enemy-balance state (`world.enemy_speed_factor`) from a player-
  pickup entity. That's the same cross-domain coupling as before (it was a
  `global` write); moving it to `self.world` doesn't worsen it but doesn't
  fix it either. Flagged as a known smell for a follow-up pass (the plan's
  out-of-scope list), not addressed here — behavior is identical.
- **Gotcha — `main()` only ever *wrote* the global:** no `main()` code read
  `current_enemy_speed_factor` (only `Enemy.update` did), so the three
  assignments in `main()` were pure keep-in-sync writes. They became
  `world.enemy_speed_factor = 1.0` writes, and the global was removed whole.
- **Gotcha — no test reads the global:** only `conftest` set it, and no unit
  test exercises `Enemy.update`'s speed-factor path or `apply_effect` (the
  enemy tests force HP/position but don't drive movement through `update` with
  a non-1.0 factor). So `_world.enemy_speed_factor = 1.0` is belt-and-braces.
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy src/time_dweller`
  clean (10 files); `pytest` 31 passed; headless `python -m time_dweller` boots;
  no `current_enemy_speed_factor` references remain anywhere.

### Commit — Refactor: Migrate map_data to world; unify update signatures.
- **What:** `World` gained the three sprite groups that gameplay entities spawn
  particles into (`all_sprites`, `dust_particles`, `ripple_particles` — typed
  `pygame.sprite.Group[pygame.sprite.Sprite]`, default-factory). `main()`
  builds its eight group locals as before, then mirrors those three into the
  World (`world.all_sprites = all_sprites`, etc.) so entities add to the same
  groups main() draws. The `current_game_map_data` module global is gone:
  `main()` sets `world.map_data = generate_map_data()` at init and in both
  reset blocks, and draws via `draw_map_on_surface(screen, world.map_data)`;
  `main()`'s `global` declaration is removed entirely (no module globals left).
  `Player.update(self, dx, dy)` and `Enemy.update(self, player_pos)` dropped
  their loose `map_data`/`particle_groups` params and now pull `map_data` and
  the particle groups from `self.world`. `Enemy.take_damage` reads
  `self.world.map_data`. The per-frame `particle_groups` dict in the loop is
  removed. `conftest` builds `_world.map_data` (and the other round fields)
  instead of the module global; docstring updated. The two player-update tests
  drop the `md = dweller.current_game_map_data` line and the extra update
  args (signature change), and no longer request the `groups` fixture.
- **Why:** plan commit 9 — third and last global→World migration, and the
  cleanup it enables: `Player`/`Enemy.update` no longer thread `map_data` and
  a `particle_groups` dict through every call; they read their world. With
  this, all three mutable module globals are gone and entities fully live in
  the World.
- **Gotcha — group identity vs. the gates (de-risked with an ad-hoc sim):**
  the smoke boot only reaches the menu and the entity tests use their own
  `groups` fixture, so neither gate exercises `Player.update`/`Enemy.update`
  spawning into `world.all_sprites` during real gameplay — a group-identity
  bug (two different group objects) would pass the gates but break the game.
  Built a throwaway headless gameplay sim (`_sim_commit9.py`, run then
  deleted, not committed) that monkeypatches `pygame.event.get`/`key.get_
  pressed`/`time.Clock` to drive `main()` through menu → get_name → playing →
  movement → quit. Baseline-passed on the pre-commit code, then passed again
  after the rewrite — confirming the mirrored groups are the same objects
  main() draws and the unified update path works end to end.
- **Gotcha — mirror, not ownership, for three of eight groups:** `main()` keeps
  all eight group locals (enemies/bullets/powerups/explosions/permanent_
  splatters are only used by main(), not by entity update methods) and mirrors
  the three particle groups into the World. Full ownership of all eight groups
  by the World lands when `main()` becomes a thin driver (commits 11-12);
  doing it now would bloat this commit without a consumer. The mirror keeps
  single object identity (no duplication risk) because `world.all_sprites =
  all_sprites` makes them the same object.
- **Gotcha — mypy strict needs `Group` parameterized:** `disallow_any_generics`
  (part of strict) flags bare `pygame.sprite.Group`. pygame-ce ships enough
  type info for mypy to see `Group` as generic, so the fields are annotated
  `Group[pygame.sprite.Sprite]` (entities are `Sprite` subclasses, so this is
  precise; the bare `pygame.sprite.Group` value in `default_factory=` is a
  value reference, not an annotation, so it's not flagged).
- **Gotcha — `Enemy.take_damage` signature unchanged:** it still takes the
  caller's `all_sprites_group`/`explosions_group`/`permanent_splatters_group`
  (the enemy take-damage tests pass their own `groups` fixture groups and
  assert membership on those), so only its internal `map_data` read migrated.
- **Verified:** `ruff check .` clean; `yapf --diff` clean; `mypy src/time_dweller`
  clean (10 files); `pytest` 31 passed; headless `python -m time_dweller` boots;
  ad-hoc gameplay sim passes (menu→playing→quit, no exception); no
  `current_game_map_data` references remain anywhere.


---

## Commit 10 — extract `entities/{bullet,particles,player,enemy,powerups}.py`

- **What:** Moved the eight gameplay entity classes out of `dweller.py` into a
  new `src/time_dweller/entities/` subpackage: `bullet.py` (`Bullet`),
  `particles.py` (`Explosion`, `PermanentSplatterMark`, `DustParticle`,
  `RippleParticle`), `player.py` (`Player`), `enemy.py` (`Enemy`),
  `powerups.py` (`FireRatePowerUp`), plus `__init__.py` re-exporting all eight.
  `dweller.py` now re-exports them via `from time_dweller.entities import (...)`
  and the class bodies are gone; `import math` dropped (only the entities used
  it; `main()` uses `os`/`random`/`sys`/`pygame`). No signature or behaviour
  changes — the classes already took `world` (commit 6) and read shared state
  off it (commits 7-9).
- **Why:** plan commit 10 — the mechanical file-move half of the entity
  extraction. Splits the 375-line class block out of the legacy facade so each
  concern has its own module, and brings the entities under strict mypy (they
  join the gated `time_dweller.*` package, so they had to be fully annotated).
- **Gotcha — pygame-ce ships real stubs (pygame is NOT `Any`):** earlier
  commits assumed `ignore_missing_imports` made pygame `Any`, but pygame-ce
  includes `.pyi` stubs, so mypy resolves real types. Two consequences:
  (1) `pygame.sprite.Sprite.rect`/`.image` are typed `FRect | Rect | None` /
  `Surface | None` (sprites don't require them), so every `self.rect.center`/
  `self.image.fill` in `update()` flagged `union-attr`. Fixed with class-level
  `rect: pygame.Rect` (all eight classes) and `image: pygame.Surface` (the
  three classes that read `self.image` in `update` without a fresh assignment
  narrowing it first: `Explosion`, `DustParticle`, `RippleParticle`).
  (2) `Surface.get_rect() -> Rect` is non-Optional, so the `None` came purely
  from the `Sprite` property — rendering modules dodged it by using local
  `rect` vars, not `self.rect`.
- **Gotcha — `Player.update` `[override]`:** `Sprite.update` is typed
  `(*args, **kwargs) -> None`; `Player.update` returns `bool` (tests assert
  `is True`/`is False`), so mypy flags the signature mismatch. Annotated with
  `# type: ignore[override]` — the bool return is harmless (pygame ignores
  `group.update()` return values) and required by the tests.
- **Gotcha — enemy health-bar geometry is float:** `Enemy.draw_health_bar`
  computes `bar_x`/`bar_y`/`bar_width` as floats; `draw_health_bar` takes
  `int` geometry. Int-cast at the call site (`int(bar_x)` etc.) — behaviour
  preserved, since `pygame.Rect` truncates float args the same way. Widening
  `hud.py`'s signature was out of scope for an entities-only commit.
- **Gotcha — `RippleParticle.current_radius` int→float:** initialised
  `self.current_radius = 1` (inferred `int`) then `+= self.expand_speed *
  (FPS * self.world.dt)` (float) flagged `assignment`. Annotated
  `self.current_radius: float = 1` (it becomes float on the first update
  anyway).
- **Gotcha — `FireRatePowerUp.apply_effect` cross-domain write (flagged,
  not fixed):** it still writes `world.enemy_speed_factor` directly — a smell
  noted in `powerups.py`'s module docstring, deferred to a follow-up
  event-queue pass (out of scope now).
- **Gotcha — `end-of-file-fixer` dirty-tree side effect:** running
  `pre-commit run --all-files` to check the gate triggered the
  `end-of-file-fixer` hook, which added trailing newlines to 8 config/doc
  files committed without them in commits 1-9 (pre-commit wasn't installed
  then, so the manual gate missed EOF newlines). Reverted those 8 files to
  keep this commit scoped to entities; tree-wide trailing-newline hygiene is
  deferred to commit 16 (final lint).
- **Verified:** `ruff check .` clean; `yapf --diff --recursive src/time_dweller`
  clean; `mypy src/time_dweller` clean (16 files, `entities.*` strict-clean);
  `pytest` 31 passed; headless `python -m time_dweller` boots to menu and
  loads music (real `main()` loop exercises all entities); `pre-commit run`
  on staged files passes. Pure file-move (no logic/signature change) so the
  throwaway gameplay sim from commit 9 wasn't re-run.

## Commit 11a — World takes full ownership of the eight sprite groups + per-round stats; `reset_round` is the single reset path

- **What:** Expanded `World` from the three mirrored fields (commits 7-9) to full
  ownership of all eight sprite groups (`enemies`/`bullets`/`powerups`/
  `explosions`/`permanent_splatters` joined the already-mirrored `all_sprites`/
  `dust_particles`/`ripple_particles`) and moved the ten per-round gameplay
  stats/spawn timers out of `main()` locals (`score`, `game_frame_counter`,
  `enemy_spawn_timer_frames`, `current_enemy_spawn_interval_frames`,
  `next_powerup_spawn_time_ms`, `enemies_killed_session`,
  `powerups_collected_session`, `total_active_play_time_ms`,
  `current_segment_start_time_ms`, plus `enemy_speed_factor` which was already
  here). Added `World.reset_round(current_time_ms)`: empties all eight groups,
  zeroes the stats, regens the map, reseeds powerup-spawn timing, and resets
  `enemy_speed_factor` — the single round-start reset path that dedupes the two
  identical reset blocks that were in `main()`'s STATE_GET_NAME branch (the
  `input_active` and non-`input_active` RETURN paths). `main()` now reads and
  writes all of these off `world.*` (17 identifiers prefixed `world.`) with no
  group locals and no mirror; the caller does `player.reset();
  world.all_sprites.add(player)` after `reset_round` (the player stays a
  `main()` local so `World` needs no back-reference to it).
- **Why:** This is the group-ownership consolidation the plan flagged as a
  hazard: with `World` owning every group, `reset_round` is the only place that
  empties them, killing the risk of two reset paths drifting. It also sets up
  commit 11b (the FSM), where every state transition's round-reset routes
  through `reset_round` + the target state's `on_enter`, and commit 12
  (`engine.GameLoop`), which moves the clock/dt/event pump off `main()`. The
  UI locals (`current_player_name`, `input_active`, `selected_menu_option_idx`,
  `current_options_list`, the two-frame menu rect cache,
  `menu_background_map_data`) deliberately stay as `main()` locals here — they
  move into the per-state FSM objects at 11b.
- **Gotcha — the throwaway sim inspected the wrong `World` instance:** the
  commit-9 discipline requires a headless gameplay sim to prove the PLAYING
  loop runs through `world.*` without exception (the smoke boot only reaches
  the menu and the entity tests use their own `groups` fixture, so neither gate
  exercises `Player.update`/`Enemy.update` spawning into `world.all_sprites`
  during real gameplay). The first sim built its own `dweller._world = World()`
  and inspected it post-run — but `main()` constructs its OWN `world = World()`
  (a separate instance), so the sim read an empty world (`game_frame_counter`
  0, `player_in_all_sprites` False) and falsely concluded PLAYING never ran.
  `reset_round_calls=1` was the tell that the transition HAD fired on main's
  world. Fixed by wrapping `World.__init__` to stash the most-recently-constructed
  instance (main's) and inspecting that: `game_frame_counter=302`,
  `enemies_spawned=2`, `player_in_all_sprites=True`, `reset_round_calls=1`,
  no crash for 305 frames — the spawn/shoot/bullet-update/collision draw path
  through `world.*` is exercised.
- **Gotcha — regex `world.`-prefix false matches in `main()`:** the migration
  prefixed 17 bare identifiers with `world.`. A negative-lookbehind
  `(?<!world\.)` guard didn't cover string literals, so `score` inside the
  leaderboard dict key `entry['score']` and four comments were falsely
  rewritten to `world.score`. Found 5 false matches total; fixed with
  exact-match replacements, then grepped to confirm no bare migrated
  identifiers, no double-prefix `world.world.`, and no remaining false matches.
- **Gotcha — sim `key.get_pressed` needed a `defaultdict`:** `main()` indexes
  `keys[pygame.K_w]` etc.; a plain dict stub raised `KeyError` on keys not in
  it. Used `defaultdict(int, {K_s: 1})` so unmapped keys read 0.
- **Verified:** `ruff check .` clean; `yapf --diff --recursive src/time_dweller`
  clean; `mypy src/time_dweller` clean (16 files, `world` strict-clean);
  `pytest` 31 passed; headless `python dweller.py` boots to menu and loads
  music; throwaway gameplay sim reaches PLAYING (302 frames, enemies spawn,
  no crash) then deleted. `pre-commit run` on staged files passes.

## Commit 11b — extract `state.py` FSM (State base + Menu/GetName/Playing/Paused/GameOver); `main()` becomes a thin driver

- **What:** Extracted the five game states into `src/time_dweller/state.py`: a
  `State` base (`on_enter`/`begin_frame`/`handle_event`/`update`/`draw`) and
  `MenuState`, `GetNameState`, `PlayingState`, `PausedState`, `GameOverState`,
  plus a small `FSMContext` dataclass holding the cross-state shared state
  (`world`, `player`, `leaderboard`, `player_name`, `running`). The UI locals
  that were `main()` locals moved onto the state objects: `input_active` and
  `selected_idx` onto GetName/Pause/GameOver; `menu_background_map_data` onto
  MenuState; the two-frame menu rect cache (`_rects_drawn`/`_rects_from_last`,
  swapped by `begin_frame`) onto each menu-bearing state; `player_name` and
  `leaderboard` onto `FSMContext` (reassigned by get-name typing and player
  death respectively). `dweller.main()` is now a thin driver: it owns pygame
  init, the screen, the clock/dt, the event pump, and `display.flip()`, and
  dispatches to the current state. `dweller.py` re-exports the state classes.
- **Why:** This is the state-machine extraction the plan flagged as the hardest
  module. It separates per-state event handling, update logic, and drawing from
  the driver loop, so each state is independently testable (the new
  `tests/test_state.py` covers the get-name reset paths and menu transitions)
  and the clock/event pump can move to `engine.GameLoop` at commit 12 with the
  state objects already in place.
- **Design — event vs logic transitions:** `handle_event` returns a new state
  for event-driven transitions (menu->get-name, ESC pause, RETURN resume); the
  driver applies it immediately, before this frame's `update`/`draw` — matching
  the legacy mid-loop `game_state` reassignment where the same frame's draw
  uses the new state. `update` returns a new state for the logic-driven
  transition (player death -> game-over); the driver applies it AFTER `draw` so
  the death frame still renders the playing scene, matching the legacy block
  where the round's draw runs after the death detection. `QUIT` and the menu
  Exit option flip `ctx.running` instead of returning a state.
- **Design — fresh vs resume round-reset:** `PlayingState.on_enter` does the
  full `reset_round` + `player.reset` + `all_sprites.add(player)` only for a
  *fresh* game (`fresh=True`, from the get-name RETURN); a resume from pause
  (`fresh=False`) just re-bases `current_segment_start_time_ms`, so a paused
  round resumes with its score/groups intact. This is the one deliberate
  deviation from the plan's literal "target state's `on_enter` does the reset"
  — a single `on_enter` can't both reset-and-respawn (new game) and
  preserve-and-resume (pause), so the `fresh` flag selects between them. The
  two identical legacy STATE_GET_NAME reset blocks (modulo `input_active`)
  collapse into one `GetNameState.handle_event` RETURN path that returns
  `PlayingState(ctx, fresh=True)`; the new test covers both `input_active`
  states.
- **Gotcha — pygame-ce real stubs (again):** `pygame.sprite.Group[Sprite]`
  iteration and `spritecollide` yield `Sprite`, not the subclass, so
  `enemy_hit.take_damage`/`max_health`, `bullet_obj.direction`,
  `p_up.apply_effect`, `enemy_obj.draw_health_bar` flagged `attr-defined`. The
  World groups can't be typed `Group[Enemy]` etc. because `world.py` importing
  the entities would be circular (entities import `World`). Fixed with
  `cast(list[Enemy], ...)` / `cast(list[Bullet], ...)` /
  `cast(list[FireRatePowerUp], ...)` at the use sites — same pattern as the
  commit-10 enemy health-bar int-casts, no runtime cost, behaviour preserved.
- **Gotcha — float coords vs `draw_text`/`draw_text_menu_item` `int` params:**
  the legacy `main()` passed `SCREEN_WIDTH * 0.25` (float) etc. to the
  rendering helpers, which take `int` x/y. `dweller.py` is mypy-excluded so it
  was never caught; `state.py` is strict. Every one of these is a whole number
  (1200x800 divides evenly: 0.25->300, 0.15->120, 0.35->280, 0.65->520, ...),
  so `int(...)` is pixel-identical. Int-cast at the call sites rather than
  widening the rendering signatures (kept stable since commit 5).
- **Gotcha — `ClassVar` for the option lists:** `main_menu_options`/
  `pause_menu_options`/`game_over_menu_options` are read-only class constants
  but ruff `RUF012` flags mutable default class attributes. Annotated
  `ClassVar[OptionList]` (never mutated; iterated/indexed only).
- **Gotcha — `from __future__ import annotations` for the `State` self-reference:**
  the base `State.handle_event`/`update` return annotation `State | None`
  references `State` inside its own class body — a `NameError` without lazy
  annotations. The future import makes them strings; dataclass field types
  resolve fine. Return types are `State | None` in the base (default `None`) so
  subclass overrides are covariant — no `[override]` noise.
- **Gotcha — `GameOverState` does NOT subclass `PausedState`:** an earlier
  draft inherited PausedState's stats+menu draw and overrode
  `pause_menu_options` as a property — too clever for mypy (property override)
  and fragile. Made GameOverState a direct `State` subclass with its own draw
  (duplicating the small stats block is clearer than the inheritance hack).
- **Gotcha — the sim must capture `main()`'s `FSMContext`, not build its own**
  (same trap as commit 11a's `World`): wrapped `FSMContext.__init__` and
  `World.__init__` to stash the instances main() builds.
- **Gotcha — forcing a player death in the sim:** the player only dies via the
  enemy-collision path in `PlayingState.update`, and auto-fired bullets kill a
  spawned enemy before it can collide. Fixed by holding the move key only for
  the early playing frames (exercise movement+fire) then releasing it so the
  player is stationary when an enemy is spawned on top of it at the death frame
  — no bullets, guaranteed collision, deterministic game-over.
- **Verified:** `ruff check .` clean; `yapf --diff --recursive src/time_dweller`
  clean; `mypy src/time_dweller` clean (17 files, `state` strict-clean — the
  hardest module, budgeted); `pytest` 36 passed (31 existing + 5 new in
  `tests/test_state.py`); headless `python dweller.py` boots to menu and loads
  music; throwaway FSM sim drives menu -> get_name -> playing -> pause ->
  resume -> playing -> death -> game_over -> menu -> exit with no crash, fresh
  round started, death score saved, loop stops on Exit, pause time banked —
  then deleted. `pre-commit run` on staged files passes.

## Commit 12 — extract `engine.py` (GameLoop) + `main.py`; `dweller.py` thins to a shim; console script lands

- **What:** Extracted the per-frame mechanics out of ``dweller.main()`` into
  ``src/time_dweller/engine.py`` :class:`GameLoop` -- it owns the clock tick,
  dt, the event pump, and ``display.flip()``, and dispatches each frame to the
  current :class:`time_dweller.state.State`. ``tick(events=None)`` processes
  one frame; passing ``events`` injects them instead of reading
  :func:`pygame.event.get` (the test/sim seam). ``run`` enters the initial
  state then loops ``tick`` until ``ctx.running`` clears. The event-vs-logic
  transition ordering from commit 11b is preserved: ``handle_event``
  transitions apply before the frame's ``update``/``draw``; the ``update``
  transition (player death) applies after ``draw``. ``src/time_dweller/main.py``
  :func:`main` wires pygame init + the World/FSMContext/music + a ``GameLoop``
  starting in ``MenuState`` -- the real entry point. ``__main__.py`` repointed
  from the legacy ``dweller.main`` delegation to ``time_dweller.main:main``
  (the sys.path/repo-root hack is gone). ``pyproject.toml`` gained
  ``[project.scripts] time-dweller = "time_dweller.main:main"``. ``dweller.py``
  thinned to a pure facade: its ``main()`` driver is gone (re-exported from
  ``time_dweller.main``), ``GameLoop`` re-exported, and the now-dead
  ``import os``/``random``/``sys`` dropped (``import pygame`` stays -- tests
  read ``dweller.pygame``); the module docstring now says "thin facade".
- **Why:** Separates the driver (clock/event pump) from the wiring (init +
  construction) and from the per-state logic (commit 11b), so the loop is
  independently drivable via the ``tick`` seam -- the foundation for the
  headless integration sim and hypothesis tests at commit 15. The console
  script and ``python -m time_dweller`` are now first-class entry points;
  ``dweller.py`` is one step from deletion.
- **Gotcha — editable reinstall needed for the console script:** adding
  ``[project.scripts]`` only generates the ``time-dweller`` launcher at install
  time, so ``pip install -e . --no-deps`` was re-run before verifying the
  script boots.
- **Gotcha — the sim drives ``tick(events=...)`` directly, not
  ``pygame.event.get``:** the commit-11b sim monkeypatched ``pygame.event.get``;
  the commit-12 sim instead builds a ``GameLoop`` and passes each frame's
  events to ``tick``, proving the new seam works without that monkeypatch.
  Same force-death trick (release the move key at frame 19 so the spawned
  enemy isn't auto-shot before it collides with the stationary 1-HP player).
- **Verified:** ``ruff check .`` clean; ``yapf --diff --recursive
  src/time_dweller`` clean; ``mypy src/time_dweller`` clean (19 files,
  ``engine``/``main`` strict-clean); ``pytest`` 36 passed (incl. the
  subprocess smoke boot of ``dweller.py``); all three entry points boot
  headless and load music -- ``python -m time_dweller``, the ``time-dweller``
  console script, and ``python dweller.py``; throwaway ``GameLoop.tick``
  sim drives menu -> get_name -> playing -> pause -> resume -> death ->
  game_over -> menu -> exit with no crash, fresh round started, death score
  saved, loop stops on Exit, time banked -- then deleted. ``pre-commit run``
  on staged files passes.

## Commit 13 — `config.toml` + `Settings`/`Palette` TOML loading

- **What:** Added typed, TOML-loadable wrappers around the user-tunable subset
  of the raw constants in ``src/time_dweller/config.py``: a ``Palette``
  dataclass (the RGB(A) colours) and a ``Settings`` dataclass (screen + gameplay
  tuning + a nested ``palette``), both subclassing a small ``_TomlDataclass``
  mixin that provides ``to_dict`` (``dataclasses.asdict``) and ``from_dict``
  (per-field default fallback + list→tuple coercion for colours + recursion
  into the nested palette). ``Settings.load(path)`` reads a cwd-relative
  ``config.toml`` via ``tomllib`` and falls back to the defaults on a missing
  file (``OSError``) or a parse error (``tomllib.TOMLDecodeError``); a partial
  file only overrides the keys it lists. Shipped a sample ``config.toml`` at
  the repo root (defaults, documenting the format). ``World`` gained a
  ``settings: Settings`` field and ``main()`` loads it
  (``World(settings=Settings.load(CONFIG_FILE))``).
- **Why:** The plan put ``Settings``/``Palette`` at commit 6, but commit 6 as
  executed only added the raw ``World`` keystone (the dataclasses were
  deferred). This commit lands them together with the TOML loader (the
  plan's commit-13 scope), so config is typed and round-trippable. The raw
  constants stay the single source of truth: entities still read them off
  ``time_dweller.config``, so ``world.settings`` is *staged wiring* — held on
  the keystone per the architecture target but not yet consumed. Wiring
  entities to ``world.settings`` (so ``config.toml`` actually affects
  gameplay) is an explicit follow-up, not in the 16-commit plan.
- **Gotcha — helper imports underscore-aliased to keep the facade clean:**
  ``dweller.py`` does ``from time_dweller.config import *``; the dataclass/TOML
  helpers (``dataclasses``, ``tomllib``, ``dataclass``, ``field``, ``cast``,
  ``TypeVar``, ``Any``) are imported as ``_dataclasses``/``_tomllib``/``_dataclass``
  /``_field``/``_cast``/``_TypeVar``/``_Any`` so only the constants +
  ``Settings``/``Palette``/``CONFIG_FILE`` are re-exported.
- **Gotcha — ``from __future__ import annotations`` for the self-reference:**
  ``Settings.load`` is annotated ``-> Settings`` inside the ``Settings`` body;
  the future import makes that a lazy string (fixes ruff F821). The dataclass
  field annotations (``tuple[int, ...]`` etc.) resolve fine as strings.
- **Gotcha — ``_TomlDataclass`` is itself a (field-less) ``@dataclass``:** that
  is what makes mypy accept ``dataclasses.asdict(self)`` and
  ``dataclasses.fields(cls)`` (they require a ``DataclassInstance``); the
  subclass dataclasses inherit nothing and add their own fields.
- **Gotcha — colours are ``tuple[int, ...]`` and TOML arrays decode as
  lists:** ``_coerce`` flips lists back to tuples when the default is a tuple,
  so ``[255,0,0]`` in ``config.toml`` loads as ``(255,0,0)`` and the
  ``from_dict(to_dict(s)) == s`` round-trip holds (``asdict`` preserves
  tuples).
- **Gotcha — config.toml is flat for scalars, ``[palette]`` table for
  colours:** ``from_dict`` only recurses one level (the nested-dataclass
  branch), so scalar keys must be top-level; only the ``palette`` field uses a
  TOML table.
- **Verified:** ``ruff check`` (package + the explicitly-passed
  ``tests/test_settings.py``, which bypasses ``extend-exclude``) clean;
  ``yapf`` clean; ``mypy src/time_dweller`` clean (19 files); ``pytest`` 43
  passed (36 prior + 7 new: missing-file/corrupt-file defaults, override +
  default-preservation, defaults round-trip, and three hypothesis properties —
  int-override-or-default, int-override round-trip, palette round-trip); the
  subprocess smoke boot (cwd=tmp_path, no ``config.toml`` → defaults) passes;
  a manual headless ``python -m time_dweller`` from the repo root (where
  ``config.toml`` is present and loaded) boots clean with no stderr.
  ``pre-commit run`` on staged files passes.

## Commit 14 — `AssetRegistry` + music decoupling; assets move into the package

- **What:** Added :class:`time_dweller.assets.AssetRegistry` (in the package
  ``__init__``) that resolves packaged assets to filesystem paths via
  :mod:`importlib.resources` (``music_path`` -> path string for
  ``pygame.mixer.music.load``; ``load_text`` -> UTF-8; ``register_sprite``/
  ``register_sound`` stubbed for the future asset set). Moved
  ``your_8bit_music.ogg`` -> ``src/time_dweller/assets/music/`` and
  ``music_credittxt`` -> ``src/time_dweller/assets/text/`` (both were untracked
  at the repo root; this commit adds them inside the package, with
  ``__init__.py`` for the three new packages). ``main()`` now loads music
  through the registry (``assets.music_path(MUSIC_FILE)``) instead of
  ``os.path.exists`` + a cwd-relative path. Moved ``pygame.mixer.music.play(
  -1)`` out of ``MenuState.draw`` into ``MenuState.on_enter``, **keeping the
  ``if not pygame.mixer.music.get_busy()`` guard** so returning to menu does
  not restart the track; the ``try/except pygame.error`` now also covers the
  no-track-loaded case (the old ``os.path.exists`` pre-check is gone).
- **Why:** Decouples assets from the cwd (the game ships its music inside the
  wheel and finds it via ``importlib.resources``, so it runs the same from any
  cwd -- the smoke boot from ``tmp_path`` now actually loads the track instead
  of running silent). Moving the play to ``on_enter`` runs it once on entry
  instead of every frame, with no behaviour change for the restart guard.
- **Gotcha — the registry lives in the package ``__init__``, not a sibling
  ``assets.py``:** the plan sketched an ``assets.py`` module alongside an
  ``assets/`` package, but Python resolves ``time_dweller.assets`` to the
  package directory and would shadow a sibling ``assets.py`` (making
  ``from time_dweller.assets import AssetRegistry`` unimportable). Putting the
  registry in ``assets/__init__.py`` keeps that import surface and lets the
  ``music``/``text`` sub-packages coexist. (Deviation from the plan's layout;
  flagged here, agent-architecture.md reconciled at commit 16.)
- **Gotcha — no hatchling ``force-include`` needed:** the assets live *inside*
  ``src/time_dweller/assets/``, which is under the declared
  ``packages = ["src/time_dweller"]``, so hatchling ships them automatically.
  A built wheel contains ``time_dweller/assets/music/your_8bit_music.ogg``
  (1.8 MB) and ``time_dweller/assets/text/music_credittxt``. ``force-include``
  would only be needed for assets outside the package tree (plan's wording
  assumed that); skipped here to avoid double-inclusion.
- **Gotcha — ``state.py`` lost its last ``os``/``MUSIC_FILE`` uses:** the play
  block was the only ``os.path.exists`` / ``MUSIC_FILE`` reference in
  ``state.py``, so both ``import os`` and the ``MUSIC_FILE`` import were
  removed (ruff F401). ``main()`` likewise dropped ``import os`` (music is now
  resolved via the registry, not ``os.path.exists``).
- **Gotcha — on_enter music play under an uninitialised mixer is harmless:**
  the unit tests initialise ``pygame`` + display but not the mixer, so
  ``MenuState.on_enter``'s ``music.play(-1)`` raises ``pygame.error`` and is
  caught + logged (non-fatal); the state-transition tests still pass.
- **Verified:** ``ruff``/``yapf``/``mypy`` clean (22 files); ``pytest`` 43
  passed; editable reinstall picked up the new ``time_dweller.assets``
  subpackage; a built wheel ships the ``.ogg`` + credits; a headless
  ``python -m time_dweller`` boots and logs ``audio · Loaded music
  'your_8bit_music.ogg'.`` (no traceback); ``AssetRegistry`` resolves the
  music path and the credits text (325 bytes) and returns ``None`` for a
  missing key. ``pre-commit run`` on staged files passes.

## Commit 15a — cutover: re-point the suite at `time_dweller`, delete `dweller.py`

- **What:** The test suite + tooling now target the package directly; the
  legacy facade is gone.
  - ``time_dweller/__init__.py`` re-exports the public API (config constants
    via ``import *``; ``World``/``Player``/``Enemy``/``Bullet``/entities;
    rendering + persistence helpers; ``FSMContext`` + the five states +
    ``State``; ``GameLoop``; ``Settings``/``Palette``/``CONFIG_FILE``; and
    ``pygame`` so ``td.pygame`` works) with an explicit ``__all__`` so mypy's
    ``no_implicit_reexport`` treats the class/function re-exports as public.
  - ``tests/conftest.py``: ``import time_dweller as _td``; the session fixture
    is renamed ``dweller`` -> ``td`` and returns the package, stashing the
    runtime world on ``time_dweller._world`` (the same test seam the
    pre-cutover suite used on the dweller module).
  - The five logic test files were re-pointed ``dweller`` -> ``td`` (whole-
    word) and their docstrings fixed to say ``time_dweller``; two pre-existing
    dead locals the rename exposed (``Particle``, ``pg`` in ``test_entities``)
    were removed.
  - ``tests/test_smoke_boot.py`` repointed from ``python dweller.py`` to
    ``python -m time_dweller`` (the console-script / ``__main__`` entry point).
  - Deleted ``dweller.py``.
  - ``pyproject.toml``: dropped ``dweller.py`` from ruff ``extend-exclude``
    and mypy ``exclude`` and removed the ``dweller`` mypy override /
    per-file-ignores (the file is gone); removed ``tests`` from ruff
    ``extend-exclude`` so the whole repo lints. ``.pre-commit-config.yaml``:
    dropped the ``dweller.py``/``tests`` exclusion from the whitespace hooks
    (tests are first-class now; ``end-of-file-fixer`` auto-skips the binary
    ``.ogg`` via ``identify``).
- **Why:** The cutover the whole refactor built toward: the package is the
  sole import surface, the facade is deleted, and the suite + lint/type gates
  cover the whole tree uniformly. Split from 15b (new tests + coverage gate)
  so each lands green and atomic.
- **Gotcha — ``__all__`` + ``import *`` for the re-export under
  ``no_implicit_reexport``:** the explicit class/function re-exports are listed
  in ``__all__`` (mypy treats them as re-exported; ruff treats them as used,
  no F401). The config constants come in via ``from time_dweller.config import
  *`` and are reachable as ``time_dweller.SCREEN_WIDTH`` at runtime; they are
  not in ``__all__``, which is fine because no mypy-checked module imports
  constants from the top-level package (submodules import
  ``time_dweller.config`` directly) and tests (which use ``td.SCREEN_WIDTH``,
  attribute access) are mypy-excluded. An earlier ``as``-alias form
  (``World as World``) worked but ruff's isort split each onto its own
  ``from`` block; ``__all__`` + plain imports reads cleaner.
- **Gotcha — ``conftest``'s ``import time_dweller`` is E402 by design:** it
  follows the ``sys.path.insert`` that puts the repo root on the path, so it
  carries ``# noqa: E402`` (pre-cutover this was hidden by the tests ruff
  exclude).
- **Gotcha — source docstrings still mention ``dweller.py``:** several module
  docstrings (config/world/state/main) describe the facade in present tense
  ("``dweller.py`` re-exports ... during the refactor"). Post-cutover those are
  anachronistic; they are reconciled in commit 16's docs pass, not drive-by
  here.
- **Verified:** ``ruff check .`` (whole repo, tests included) clean;
  ``yapf --diff --recursive src/time_dweller`` clean; ``mypy src/time_dweller``
  clean (22 files); ``pytest`` 43 passed (incl. the smoke boot now via
  ``python -m time_dweller``); no ``dweller`` references remain in
  src/tests/pyproject/CI/pre-commit (only historical mentions in source
  docstrings + agent docs). ``pre-commit run`` on staged files passes.

## Commit 15b — hypothesis + FSM sim + coverage gate

- **What:** Added five test modules and a pytest-cov 80% gate (the test-expansion
  half of commit 15; the cutover half landed as 15a):
  - ``tests/test_properties.py`` — four hypothesis properties: map-gen
    determinism under a seeded RNG (seed, gen, seed, gen -> equal, saving/
    restoring the global RNG state around each example), the leaderboard sort
    invariant (any add sequence leaves the board non-increasing), the biome
    clamp (any int x/y maps to a real tile in the grid), and the player-
    movement clamp (any non-zero step ends in bounds).
  - ``tests/test_sim.py`` — the headless seeded FSM sim: menu -> get-name ->
    playing -> engage -> quit via ``GameLoop.tick(events=[...])`` with a stub
    clock and monkeypatched ``key.get_pressed``/``mouse.get_pos``/
    ``mixer.music.get_busy``; a forced-death pass (five enemies on a stationary
    player -> GameOverState + leaderboard saved); a deterministic bullet-kill
    test (1-HP enemy + a bullet -> +10 score); and a GameOverState.handle_event
    unit test (RETURN -> MenuState).
  - ``tests/test_log.py`` — ``configure_logging`` returns the parent logger;
    ``get_logger`` is namespaced under it.
  - ``tests/test_assets.py`` — ``AssetRegistry.music_path``/``load_text``
    resolve+miss, and the sprite/sound stubs round-trip.
  - ``tests/test_powerups.py`` — ``apply_effect`` boosts fire rate and writes
    ``world.enemy_speed_factor``; ``update`` runs the glow branch while alive
    and despawns past lifespan.
  - ``pyproject.toml``: ``[tool.coverage.run]`` with ``source`` + ``omit``
    (``*/rendering/*``, ``main.py``, ``__main__.py``) and pytest ``addopts``
    ``--cov=time_dweller --cov-report=term-missing --cov-fail-under=80``.
- **Why:** The plan's commit-15 spec: hypothesis property tests + the headless
    seeded FSM sim + an 80% coverage gate on logic excluding rendering/entry.
    Splitting 15 into 15a (cutover) and 15b (tests) keeps each commit atomic
    and green.
- **Gotcha — ``@given`` evaluates at import time, before fixtures are injected:**
  the player-clamp decorator originally referenced ``td.SCREEN_WIDTH``, an
  undefined name at decorator-evaluation time (F821). Fixed by importing the
  constants at module top (``from time_dweller.config import ...``) and using
  those names in the decorator; the same names are re-exported on ``td`` at
  runtime for the in-test assertions.
- **Gotcha — the player clamp only runs when the player actually moves:**
  ``Player.update(0, 0)`` leaves an out-of-bounds start untouched (the
  ``if dx != 0 or dy != 0`` gate), so the property asserts the bounds only
  when ``update`` reports a move (``if player.update(dx, dy):``), matching the
  real contract.
- **Gotcha — enemies dying on player-collision don't award score:** only the
  bullet-kill path (``world.score += 10``) scores; the player-collision path
  kills the enemy (``take_damage(max+1)``) and damages the player but adds no
  score. So the organic sim asserts the round *engages* enemies (score > 0 OR
  damage taken), not score specifically, and a separate deterministic
  bullet-kill test pins the score path. The sim also speeds enemies up via
  ``world.enemy_speed_factor`` (a seam ``Enemy.update`` reads), forces frequent
  spawns, and suppresses powerup spawns (``next_powerup_spawn_time_ms =
  10**12``) for a deterministic, fast engagement.
- **Gotcha — ``Sprite.alive()`` is group membership, not "not despawned":** a
  freshly constructed sprite in no groups reports ``alive() == False``, so the
  powerup glow test adds the powerup to ``world.powerups`` before ``update()``
  and then asserts ``alive()`` (the glow branch does not kill it).
- **Gotcha — the coverage gate is close to the line at first:** the initial
  run sat at 80.71% with ``powerups.py`` at 22% (the ``apply_effect``/``update``
  logic). Adding ``test_powerups.py`` lifted ``powerups.py`` to 90% and the
  total to 83.84%, giving the gate headroom.
- **Verified:** ``ruff check .`` clean; ``yapf --diff --recursive
  src/time_dweller`` clean; ``mypy src/time_dweller`` clean (22 files);
  ``pytest`` 61 passed; coverage 83.84% (gate ≥80%); headless smoke boot via
  ``python -m time_dweller`` loads music (RC 0); ``pre-commit run`` on staged
  files passes.

## Commit 16 — docs + final lint

- **What:** Reconciled the docs to the final package layout and ran the final
  lint pass:
  - ``README.md`` rewritten to the installable-package reality (Python 3.12,
    ``pip install -e .[dev]``, ``time-dweller`` / ``python -m time_dweller``,
    packaged assets via importlib.resources, ``config.toml`` overrides, the
    new project-layout tree, the coverage gate, the layered architecture).
    The single-file install/run instructions and the ``dweller.py``-era
    layout/notes are gone.
  - ``agent/agent-architecture.md`` rewritten: stack / file layout /
    architecture / testing sections now describe the package (not
    ``dweller.py``); added a **Known smells** section aggregating the five
    flagged-but-not-fixed items (FireRatePowerUp cross-domain write,
    ``draw_map_on_surface`` global-RNG TODO, music ``on_enter`` ``get_busy()``
    guard, AssetRegistry-in-``__init__`` deviation, Settings staged-wiring
    follow-up); the conformance "discrepancies" record is kept as history.
  - Source docstrings de-anachronised: ``config.py`` (no longer "dweller.py
    re-exports during the refactor"), ``world.py`` (the forward-looking
    refactor narrative about commits 11b/12 as future -> final-state
    description; the ``Mirrors dweller.py`` line -> ``Carries the shared
    gameplay state``), ``main.py`` (dropped "dweller.py re-exports main until
    the cutover").
- **Why:** The plan's commit-16 spec: update README + agent-architecture to
  the new layout, record the known smells, and run the final green gate. The
  source-docstring reconciliation was flagged as deferred in 15a (several
  docstrings still described the facade in present tense post-cutover).
- **Gotcha — end-of-file-fixer on the rewritten markdown:** ``Write``-ing
  ``README.md`` / ``agent-architecture.md`` without a trailing newline tripped
  the pre-commit ``end-of-file-fixer``; re-staged after the fix and re-ran
  pre-commit to green.
- **Verified:** ``ruff check .`` clean; ``yapf --diff --recursive
  src/time_dweller`` clean; ``mypy src/time_dweller`` clean (22 files);
  ``pytest`` 61 passed, coverage 83.84% (gate ≥80%); ``pre-commit run`` on
  staged files passes. The refactor is complete: 16 commits, all green.
