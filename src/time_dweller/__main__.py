"""Entry point for ``python -m time_dweller``.

Transitional: until the engine/main wiring lands, this delegates to the legacy
``dweller.main``. The repo root is added to ``sys.path`` so ``import dweller``
resolves regardless of the caller's cwd. Repointed to
``time_dweller.main:main`` in a later commit, then this shim shrinks away.
"""

import pathlib
import sys


def _run() -> None:
  """Boot the game via the legacy single-file entry point."""
  # src/time_dweller/__main__.py -> parents[2] is the repo root (where
  # dweller.py lives during the refactor).
  repo_root = pathlib.Path(__file__).resolve().parents[2]
  if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))
  from dweller import main  # deferred import is the point

  main()


if __name__ == "__main__":
  _run()
