"""Tests for the logging facade (commit 3, exercised post-cutover in 15b)."""

from time_dweller.log import _LOG_PARENT, configure_logging, get_logger


def test_configure_logging_returns_parent_logger():
  logger = configure_logging()
  assert logger.name == _LOG_PARENT == "time_dweller"


def test_get_logger_is_namespaced_under_parent():
  assert get_logger("audio").name == "time_dweller.audio"
  assert get_logger("saves").name == "time_dweller.saves"
