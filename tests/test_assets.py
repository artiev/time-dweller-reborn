"""Tests for the AssetRegistry (commit 14, exercised post-cutover in 15b).

The registry resolves packaged assets via importlib.resources, so these tests
need no pygame init -- importing ``time_dweller.assets`` pulls in the package
(which imports pygame) but never calls ``pygame.init()``.
"""

from time_dweller.assets import AssetRegistry


def test_music_path_resolves_packaged_ogg():
  path = AssetRegistry().music_path("your_8bit_music.ogg")
  assert path is not None and path.endswith("your_8bit_music.ogg")


def test_music_path_missing_returns_none():
  assert AssetRegistry().music_path("nope.ogg") is None


def test_load_text_reads_credits():
  text = AssetRegistry().load_text("music_credittxt")
  assert text is not None and len(text) > 0


def test_load_text_missing_returns_none():
  assert AssetRegistry().load_text("nope.txt") is None


def test_sprite_and_sound_stubs_roundtrip():
  registry = AssetRegistry()
  registry.register_sprite("hero", "SURFACE")
  registry.register_sound("boom", "SOUND")
  assert registry.sprite("hero") == "SURFACE"
  assert registry.sound("boom") == "SOUND"
  assert registry.sprite("missing") is None
  assert registry.sound("missing") is None
