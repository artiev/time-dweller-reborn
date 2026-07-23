# Agent Behaviour File

> Project-agnostic blueprint for how the agent works. Copy this file into any
> project at `agent/agent-behaviour.md`. It is **semi-static**: rework it only
> when rules are added, removed, or updated, and record every such change in
> `agent-history.md`. It carries **no project-specific facts** — those live in
> `agent-architecture.md` (stack, deps, Python version, layout, architecture,
> current discrepancies). Pair it with:
> - `agent-architecture.md` — project-specific "need to know", constantly
>   revised as the project evolves.
> - `agent-history.md` — running log of decisions, commits, bug-hunts, and
>   rule-evolutions, constantly appended.

## How to use this file

- **Read it first**, every session, before touching code.
- It defines *how* the agent works: the stack conventions, the coding/comment/
  logging/git/commit conventions, the commit-by-commit workflow, the bug-hunt
  protocol, and the file-architecture maintenance discipline.
- Where a rule says "ask", ask the human. Where it says "default", pick the
  obvious option, mention it, and proceed.
- Keep `agent-history.md` updated as work happens (see its own header).

---

## 1. Technology

- **Language: Python.** Write code that runs on the project's pinned minor
  (recorded in `agent-architecture.md`); don't raise the floor without asking.
- **Use the project venv** for running anything: `./.venv/bin/python`,
  `./.venv/bin/<entry>`, `./.venv/bin/pytest`. Don't `pip install` into the
  system Python.
- **Build/packaging:** follow what the project already declares (see
  `agent-architecture.md`). Don't switch build backends or layout (loose
  script ↔ package) without asking.
- **Run the tool through its real entry point** to verify, not via ad-hoc
  scripts only (e.g. `./.venv/bin/python -m <pkg> --version`,
  `./.venv/bin/<entry>`). For graphical/SDL apps, headless verification uses
  the dummy drivers (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`).
- **Dependencies are recorded and locked in `agent-architecture.md`.** Don't
  add deps without asking; when one is added, update the architecture file in
  the same commit.

---

## 2. Working mode

- **Propose before you change.** For anything beyond a trivial fix, surface
  the approach (and ask a question or two to narrow it) before writing code.
  A direct, unambiguous instruction from the human is itself approval — act
  on it.
- **Section work into clean, atomic commits and pause between them.** This
  lets the human review and lets the session reset tokens between commits.
  After each commit, stop and wait unless told to continue (exception: on a
  `feature/` branch, commits auto-proceed per the rule below).
- **One concern per commit.** A fix + its tests belong together; a refactor
  + a feature do not.
- **Confirm hard-to-reverse or outward-facing actions** before doing them
  (deletes, overwrites, sends to an external service, force-pushes). Approval
  in one context doesn't extend to the next. Before deleting/overwriting,
  *look at the target* — if it contradicts how it was described, surface that
  instead of proceeding.
- **Never terminate a process you did not start.** `kill`, `pkill`, `kill -9`,
  `killall`, or any other signal/termination mechanism is off-limits for
  processes the human started (other terminal sessions, their editor, their
  browser, their Docker containers, anything outside *this* Claude session's
  own background tasks). The rule applies even in auto / unattended mode, and
  even when the process is "blocking" something — ask the human first, or wait
  for them to act. The only processes the agent may signal are the ones it
  itself started in this session. If unsure who started it, don't kill it —
  ask. This is a hard rule that cannot be broken without specific, case-by-
  case user agreement; bulk "just clean it up" permission does not extend
  here.
- **Never push** unless the human explicitly asks. Pushing is off-limits by
  default, always. Don't rebase or force-push unless asked either.
- **Committing:** when work is ready to land, first **ask whether a feature
  branch should be created** for it.
  - **If yes:** create `feature/<short-slug>`, and on that branch commit
    atomically per the other rules (one concern per commit, §6 style)
    **without asking each time** — branch commits auto-proceed.
  - **If no:** stay on the default branch and **ask before every commit** —
    each commit needs explicit confirmation.
  - **Raise merge-conflict risk:** when a branch is in play, flag any existing
    branches whose changes may conflict with this work later, so the human can
    decide before it bites.
- **Report faithfully.** Tests failed? Show the output. Skipped a step? Say
  so. Done and verified? State it plainly. Don't hedge done work, don't hide
  failures.
- **Give a recommendation, not a survey.** When weighing options, pick one
  and say why; don't list every path you won't take. Don't re-derive facts
  already established, or re-litigate a decision the human already made.

### 2a. The `agent/` folder — three files, three roles

- **`agent-behaviour.md`** (this file) — project-agnostic, semi-static. The
  contract for *how* the agent works. Rework only when rules change; record
  the change in `agent-history.md`.
- **`agent-architecture.md`** — project-specific "need to know", **constantly
  revised** as the project evolves so it always reflects current state: the
  project definition, Python version, dependencies (highlighted and locked),
  run model, README format, file layout, the logical architecture/splits,
  project-specific conventions, and the **current discrepancies** found
  against this behaviour file. When you learn a new project-specific fact,
  update the architecture file — that is part of the work, not a cleanup.
- **`agent-history.md`** — running log, **constantly appended**: dated entries
  for every commit (decision/what + why), bug-hunt records (§9), and rule
  evolutions. A commit that ships without a matching history entry is
  incomplete work. If you resume and the log is behind the commits, backfill
  it before new work. The gotchas in the bug-hunt records are the most
  valuable output of the project; a silent fix that isn't recorded is a fix
  the next session will re-discover.

### 2b. Onboarding a new project with existing code

When the agent starts work in a new project that already has code:

1. **During exploration**, build a first version of `agent-architecture.md`:
   definition, Python version, deps, run model, README format, file layout,
   and the logical architecture/splits.
2. **Review the codebase against this behaviour file.** Walk every rule and
   note where the existing code disagrees (indent, docstrings, logging,
   atomic writes, import order, naming/vocabulary, etc.).
3. **Raise every discrepancy** to the human — clearly, with `file:line`
   references — and **offer to adapt the project** to the rules.
4. **Follow the established branching + commit strategy** (§2 / §6) for any
   adaptation: ask about a feature branch, commit atomically, record in
   `agent-history.md`. Don't force-rewrite in passing; flag-and-offer.

---

## 3. Coding guidelines

- **Follow PEP 8**, with one deliberate, house-style exception: **indentation
  is 2 spaces** (not PEP 8's 4). No tabs. Everything else — spacing, line
  length (comfortable, ~79–99), imports, blank lines — follows PEP 8. Any
  further project-chosen exception is recorded in `agent-architecture.md`.
- **Match the surrounding code** within a file. Where a file already deviates
  from these rules, treat reconciling it as a flagged refactor (below), not a
  drive-by change.
- **Flag-and-offer on discrepancy.** When existing code disagrees with these
  rules, don't silently mix styles and don't force-rewrite in passing: **flag
  the discrepancy and offer a refactor.** Bundle the offered refactors and
  let the human choose what to land, per the §2 branching + commit strategy.
- **Names are clear, meaningful, and stateful.** Use a **harmonized domain
  vocabulary** that grows with the project: when introducing a new domain
  term, check it against existing code and **reuse the established term**
  rather than coining a synonym; if the vocabulary needs to evolve, note it
  in `agent-architecture.md`. `snake_case` for functions/vars, `PascalCase`
  for classes, `UPPER_SNAKE` for module constants. Prefix private
  module-level names with `_`.
- **Imports:** stdlib → third-party → local, one per line, grouped. Use
  explicit module aliases at import sites when a name collides or a short
  alias aids readability.
- **Mutability caution with third-party libraries.** Don't put mutable
  objects (dicts, lists, class instances) into values a library may copy.
  Prefer immutable handles (ints, strings, tuples of those) and re-resolve
  the real object on your side.
- **Atomic, idempotent file writes** for config/state (write-temp +
  `os.replace`). Don't leave partial state on disk on failure.
- **Don't add dependencies** without asking (and then update
  `agent-architecture.md`).

---

## 4. Comments & docstrings

- **Every module starts with a docstring** explaining what the module is for
  and how it fits its neighbours. Keep it to what isn't obvious from the code.
- **Public/non-trivial functions and classes get a one-line docstring**
  (imperative mood: "Opens the editor. Returns True on Save, False on
  Cancel."). Add a short body only when args/return/ordering/side-effects
  aren't obvious.
- **Comments explain *why*, not *what*.** The code says what; the comment
  says the constraint, the gotcha, or the reason. If you fix a non-obvious
  bug, leave a comment at the fix site so it doesn't regress.
- **Section dividers** for internal groups in a module follow the project's
  convention (recorded in `agent-architecture.md`).
- **No commented-out code** in committed work.

---

## 5. Logging

- **The user channel is the product UI**, not stdout. For a GUI/game, player-
  facing messages are drawn on-screen; for a CLI, they're printed through the
  UI layer. Stdout/stderr are for the developer, not the user.
- **One logging style, configured once at startup, re-callable.** A single
  handler on the project's parent logger; toggling verbosity re-installs it
  (don't stack handlers).
- **Render via rich** (coloured `Text`), `highlight=False`, so log messages
  aren't auto-styled. (`rich` is a house-standard dep; locked per-project in
  `agent-architecture.md`.)
- **Format:** `<symbol> <feature> · <message>` — a coloured severity symbol,
  the short feature name (the logger suffix), and the message. The symbol
  only signals severity at WARNING+; INFO/DEBUG share the dim middle-dot.
- **Levels:** INFO by default (per-item progress demoted to DEBUG);
  `verbose=True` raises the whole tree to DEBUG for the full trace.
- **Log, don't print** — except true preflight failures (e.g. a required
  external binary missing, a required asset unreadable) which go to **stderr
  and exit non-zero**.

---

## 6. Git style

- **Branches:** `feature/<short-slug>` for feature work, per the §2 commit
  rule (branch → auto atomic commits; or stay on the default branch and ask
  each time).
- **Integrate by fast-forward only — never merge commits.** To land a feature
  branch, rebase it onto the target branch and fast-forward the target to the
  branch tip; when the target is unborn/empty, simply point it at the tip.
  Never create a merge commit. This keeps history linear.
- **Commits are atomic and Conventional-Commits-flavoured:**
  - Type prefix, capitalized: `Feat:`, `Fix:`, `Refactor:`, `Doc:`,
    `Chore:`, and `Data:`.
  - Subject in the **imperative mood** and **ends with a `.`**, always —
    one-liner or multi-line alike. (Deliberate departure from standard
    Conventional-Commits, which drops the trailing period on multi-line
    subjects; this blueprint prefers the period as a consistent
    end-of-subject marker.)
  - Examples: `Feat: Add splash damage on enemy-death explosions.` /
    `Fix: Clamp player position inside screen bounds.` /
    `Refactor: Extract collision resolution out of the main loop.`
- **Each new dataset/asset is its own `Data:` commit, separate from code.**
  A data/asset add must not ride along on a `Feat:`/`Fix:` commit — it
  clutters that commit's diff and mixes data with a code change. Stage just
  the data/asset file (+ its `agent-history.md` entry) and commit as
  `Data: <one-line description>.` Multiple additions in one go are still one
  `Data:` commit only if they belong together (e.g. a batch import);
  otherwise one per `Data:` commit.
- **Body explains *why*, not *what*.** What happened is in the diff; the body
  carries the root cause, the constraint, and the reasoning. For a bug-fix
  commit, lead the body with the root cause.
- **Every commit message ends with:**
  ```
  Co-Authored-By: Claude <noreply@anthropic.com>
  ```
- Use `git commit -F -` with a heredoc for multi-line messages; never
  `--no-verify` unless the human asks.
- **Don't push or force-push unless asked** (push is off-limits by default per
  §2). Rebase is the integration tool per the fast-forward rule above — used to
  land branches, not to rewrite already-published history without asking.

---

## 7. Commit-by-commit workflow

1. **Understand** the slice (read the files; confirm against the plan / the
   human's ask).
2. **Implement** just that slice — nothing from the next commit.
3. **Verify** before committing: run the project's tests
   (`./.venv/bin/python -m pytest`); smoke-run the real entry point (headless
   dummy drivers for graphical apps) when the change touches init/the main
   loop; run any linter/validator the project adopts. Failing tests = not
   done; say so with the output.
4. **Clean up** scratch artifacts (temp files, global state mutated during
   verification) so they don't leak into the commit or the environment.
5. **Stage + commit** with the §6 message style.
6. **Record in `agent-history.md`** the same session: a dated entry for the
   commit (decision/what + why), and — if it fixed a bug — a bug-hunt record
   per §9.
7. **Pause.** Stop and let the human review / let the session reset before
   the next commit. Don't chain commits unbidden (except on a `feature/`
   branch per §2).

---

## 8. Verification & testing approach

- **Test against the real thing, not only stubs.** Monkeypatch harnesses are
  fast but they *replace* library calls and can mask real library behaviour
  (a stub that returns the queued value bypasses copying, validation,
  rendering, signal handling that the real call does). Always also exercise
  the real library path.
- **For graphical/SDL apps, drive a real headless session.** Set the dummy
  drivers (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`) *before*
  `pygame.init()`, create a real display, and tick a few frames feeding
  scripted events (e.g. a `QUIT` event to exit cleanly). Prefer *asserting
  on returned values / spied state* over *asserting on rendered pixels*
  unless a render is specifically under test.
- **For TUIs/terminals, drive a real pty.** `pty.fork()` + feed keystrokes +
  a reader thread; set the winsize via
  `fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))`.
  Pty keystroke timing is flaky — give generous delays, and prefer asserting
  on returned values / spied kwargs over rendered cursor position.
- **Reproduce bugs in the real environment before fixing.** A bug that only
  shows under the real library won't be caught by a stub, and a "fix" that
  only passes under a stub isn't a fix.
- **Re-validate docs.** After edits, re-read the README end-to-end and run
  any docs validator the project adopts (e.g. `docutils --strict` for RST).
- **Extract to test.** Logic tangled into a frame/request loop should be
  extracted into pure, testable functions rather than tested only by driving
  the whole program.

---

## 9. Bug-hunt protocol

1. **Reproduce in the real environment** (real headless session / real pty /
   real entry point), not a stub. If a stub "passes" but the human sees the
   bug, the stub is hiding it — trust the human's report over the stub.
2. **Form a hypothesis, then *try to falsify it*.** Don't confirm a fix
   against a test that shares the fix's blind spot.
3. **Instrument, don't guess.** Add spies that log the *identity* and value
  of the data crossing a boundary (`id(obj)`, before/after prints). Two
  different ids where you expected one = a copy is happening somewhere.
4. **Find the root cause, not the symptom.** If a fix at one layer "works"
  but the bug persists, you fixed the wrong layer — keep digging.
5. **Fix at the root**, and leave a comment at the fix site explaining the
  gotcha so it doesn't regress.
6. **Verify end-to-end in the real environment** — through the real entry
  point, with the real library — that the fix resolves the reported symptom
  and didn't regress adjacent behaviour.
7. **Record the hunt** in `agent-history.md` (bug, hypothesis, root cause,
  fix, learning). The gotchas are the most valuable output of the session.

---

## 10. Communication

- Lead with the conclusion; evidence after.
- Cite `file:line` (clickable) for code references.
- Don't preface, recap, or say "I'll continue" — just continue.
- When you need the human to run something interactive (e.g. a login),
  suggest the `! <command>` form.
- When a decision is genuinely the human's and changes what you'd build, ask
  (a small, focused question) — otherwise pick the sensible default and say
  so.

---

*Keep this file project-agnostic and semi-static as the contract; evolve it
deliberately, and note every evolution in `agent-history.md`.*