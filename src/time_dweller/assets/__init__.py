"""Packaged game assets + the :class:`AssetRegistry` that resolves them.

Ships inside the wheel (hatchling ``force-include``) and resolved at runtime
via :mod:`importlib.resources`, so the game no longer reads assets off the
cwd. ``music`` / ``text`` are sub-packages alongside this module.

The registry lives in the package ``__init__`` (rather than a sibling
``assets.py`` module as the original plan sketched) because Python resolves
``time_dweller.assets`` to the package directory -- a sibling ``assets.py``
would be shadowed and unimportable. ``from time_dweller.assets import
AssetRegistry`` is the intended import surface either way.
"""

from __future__ import annotations

import importlib.resources as _resources
from typing import Any

_MUSIC_PACKAGE = "time_dweller.assets.music"
_TEXT_PACKAGE = "time_dweller.assets.text"


def _resolve(package: str, name: str) -> str | None:
  """Resolve a packaged resource to a filesystem path string, or None.

  pygame's music loader needs a real on-disk path (not a file object), so we
  resolve to ``str``; src-layout editable installs and extracted wheels both
  keep these as real files. Returns None if the package or resource is absent.
  """
  try:
    traversable = _resources.files(package).joinpath(name)
    if traversable.is_file():
      return str(traversable)
  except (ModuleNotFoundError, FileNotFoundError, OSError):
    pass
  return None


class AssetRegistry:
  """Resolve packaged assets to filesystem paths / read text, with caching.

  Music is resolved to a path string for :func:`pygame.mixer.music.load`;
  text assets are read as UTF-8; sprites/sounds are stubbed (register/lookup)
  for the future asset set -- there are no sprites or sounds to load yet.
  """

  def __init__(self) -> None:
    self._music_paths: dict[str, str] = {}
    self._text_cache: dict[str, str] = {}
    # Sprite/sound caches land with the real asset set (stubbed for now).
    self._sprites: dict[str, Any] = {}
    self._sounds: dict[str, Any] = {}

  def music_path(self, name: str) -> str | None:
    """Filesystem path to a packaged music file, or None if it is absent."""
    cached = self._music_paths.get(name)
    if cached is not None:
      return cached
    path = _resolve(_MUSIC_PACKAGE, name)
    if path is not None:
      self._music_paths[name] = path
    return path

  def load_text(self, name: str) -> str | None:
    """Read a packaged text asset as UTF-8, or None if absent (cached)."""
    if name in self._text_cache:
      return self._text_cache[name]
    path = _resolve(_TEXT_PACKAGE, name)
    if path is None:
      return None
    try:
      with open(path, encoding="utf-8") as fh:
        text = fh.read()
    except OSError:
      return None
    self._text_cache[name] = text
    return text

  # Stubs for the future sprite/sound asset set (no assets to load yet).
  def register_sprite(self, key: str, surface: Any) -> None:
    self._sprites[key] = surface

  def sprite(self, key: str) -> Any | None:
    return self._sprites.get(key)

  def register_sound(self, key: str, sound: Any) -> None:
    self._sounds[key] = sound

  def sound(self, key: str) -> Any | None:
    return self._sounds.get(key)
