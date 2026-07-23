"""Tests for the TOML-loadable Settings/Palette (commit 13).

Settings.load reads a cwd-relative config.toml via tomllib and falls back to
the dataclass defaults on a missing (OSError) or unparseable
(TOMLDecodeError) file; from_dict only overrides the keys a partial file
lists. The hypothesis properties check the dict round-trip (to_dict/from_dict)
and the override-or-default semantics.
"""

from hypothesis import given
from hypothesis import strategies as st

# A few int tuning fields + value strategies for the hypothesis properties.
_INT_FIELDS = {
  "fps": st.integers(min_value=10, max_value=240),
  "player_max_health": st.integers(min_value=1, max_value=20),
  "max_enemies": st.integers(min_value=1, max_value=50),
  "bullet_speed": st.integers(min_value=1, max_value=60),
  "explosion_max_radius": st.integers(min_value=1, max_value=80),
}

_COLOR = st.tuples(st.integers(0, 255), st.integers(0, 255), st.integers(0, 255))


def test_load_missing_file_returns_defaults(dweller, isolated_cwd):
  assert dweller.Settings.load("does_not_exist.toml") == dweller.Settings()


def test_load_corrupt_file_returns_defaults(dweller, tmp_path):
  bad = tmp_path / "bad.toml"
  bad.write_text("this is = = not valid toml [[[")
  assert dweller.Settings.load(str(bad)) == dweller.Settings()


def test_load_overrides_and_preserves_defaults(dweller, tmp_path):
  cfg = tmp_path / "c.toml"
  cfg.write_text("fps = 30\n"
                 "player_max_health = 9\n"
                 "[palette]\n"
                 "white = [1, 2, 3]\n")
  s = dweller.Settings.load(str(cfg))
  assert s.fps == 30
  assert s.player_max_health == 9
  assert s.palette.white == (1, 2, 3)
  # Untouched keys keep their defaults.
  assert s.max_enemies == dweller.MAX_ENEMIES
  assert s.palette.red == dweller.RED


def test_defaults_round_trip(dweller):
  s = dweller.Settings()
  assert dweller.Settings.from_dict(s.to_dict()) == s


@given(d=st.fixed_dictionaries({}, optional=_INT_FIELDS))
def test_from_dict_int_overrides_and_defaults(dweller, d):
  s = dweller.Settings.from_dict(d)
  defaults = dweller.Settings()
  for name in _INT_FIELDS:
    assert getattr(s, name) == (d[name] if name in d else getattr(defaults, name))
  # Palette is untouched when no [palette] table is present.
  assert s.palette == dweller.Palette()


@given(d=st.fixed_dictionaries({}, optional=_INT_FIELDS))
def test_int_overrides_round_trip(dweller, d):
  s = dweller.Settings.from_dict(d)
  assert dweller.Settings.from_dict(s.to_dict()) == s


@given(white=_COLOR, red=_COLOR, blue=_COLOR)
def test_palette_round_trip(dweller, white, red, blue):
  p = dweller.Palette(white=white, red=red, blue=blue)
  assert dweller.Palette.from_dict(p.to_dict()) == p
