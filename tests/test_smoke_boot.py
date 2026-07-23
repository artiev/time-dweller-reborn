"""Headless smoke-boot test: runs dweller.py for real as a subprocess under
SDL dummy drivers and confirms it initialises and ticks the main loop without
crashing. dweller.py now guards its execution behind ``if __name__ ==
"__main__": main()``, so importing it (as the unit tests do) won't start the
game -- this test launches it as a script instead. We can't drive its event
loop from outside (it only exits on a QUIT event), so we start it, give it
time to boot and run frames, then assert it was still alive (i.e. it didn't
crash on init) and produced no traceback on stderr. We started the process,
so we terminate it for cleanup.
"""

import os
import subprocess
import sys
import time

import pytest

ROOT = (os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VENV_PY = os.path.join(ROOT, ".venv", "bin", "python")


@pytest.mark.smoke
def test_dweller_boots_headless(tmp_path):
  if not os.path.exists(VENV_PY):
    pytest.skip("project venv not found at .venv/bin/python")
  env = dict(os.environ)
  env["SDL_VIDEODRIVER"] = "dummy"
  env["SDL_AUDIODRIVER"] = "dummy"
  proc = subprocess.Popen(
    [VENV_PY, os.path.join(ROOT, "dweller.py")],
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
        f"dweller.py exited early (rc={proc.returncode}) instead of running.\n"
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