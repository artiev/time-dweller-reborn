"""Headless smoke-boot test: runs the game for real as a subprocess under SDL
dummy drivers and confirms it initialises and ticks the main loop without
crashing. Post-cutover (commit 15) the game is booted via ``python -m
time_dweller`` (the same entry point the ``time-dweller`` console script and
``main()`` use); the legacy ``dweller.py`` script is gone. We can't drive its
event loop from outside (it only exits on a QUIT event), so we start it, give
it time to boot and run frames, then assert it was still alive (i.e. it didn't
crash on init) and produced no traceback on stderr. We started the process, so
we terminate it for cleanup.
"""

import os
import subprocess
import time

import pytest

ROOT = (os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")


@pytest.mark.smoke
def test_time_dweller_boots_headless(tmp_path):
  if not os.path.exists(VENV_PY):
    pytest.skip("project venv not found at .venv/bin/python")
  env = dict(os.environ)
  env["SDL_VIDEODRIVER"] = "dummy"
  env["SDL_AUDIODRIVER"] = "dummy"
  proc = subprocess.Popen(
    [VENV_PY, "-m", "time_dweller"],
    cwd=str(tmp_path),
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
  )
  try:
    # Let it init pygame, load music, and tick the main loop for a bit.
    time.sleep(1.5)
    if proc.poll() is not None:
      out, err = proc.communicate(timeout=5)
      pytest.fail(
        f"python -m time_dweller exited early (rc={proc.returncode}) instead of running.\n"
        f"stderr:\n{err}\nstdout:\n{out}"
      )
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
      proc.kill()
      proc.wait(timeout=5)

  # Still alive at the 1.5s mark => it booted and was ticking. Confirm no
  # traceback leaked to stderr after a clean terminate.
  out, err = proc.communicate(timeout=5)
  assert "Traceback" not in err, f"stderr contained a traceback:\n{err}"
