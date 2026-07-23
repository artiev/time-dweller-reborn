"""Entry point for ``python -m time_dweller``: delegates to :func:`time_dweller.main.main`.

``python -m time_dweller`` runs this module, which calls the real entry point
in :mod:`time_dweller.main` (also the ``time-dweller`` console-script target).
"""

from time_dweller.main import main

if __name__ == "__main__":
  main()
