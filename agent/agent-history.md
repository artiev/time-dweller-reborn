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
