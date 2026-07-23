"""Time Dweller — a tiny retro arcade shooter.

The game is being refactored out of the legacy single-file ``dweller.py`` into
this layered package (engine / state / entities / rendering / config / assets).
During the refactor ``dweller.py`` remains the import surface and re-exports
names from here; it is deleted at the cutover. See ``agent/agent-
architecture.md`` for the current layout and ``agent/agent-history.md`` for the
commit-by-commit progress.
"""

__version__ = "0.1.0"
