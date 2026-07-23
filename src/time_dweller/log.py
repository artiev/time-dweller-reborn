"""Rich-rendered logging for Time Dweller.

One logging style, configured once at startup via :func:`configure_logging`
(re-callable: it clears existing handlers so toggling verbosity never stacks).
Format: ``"<symbol> <feature> . <message>"`` -- a coloured severity symbol,
the short feature name (the logger suffix after ``"time_dweller."``), and the
message. Rendered via rich with ``highlight=False`` so messages are not
auto-styled. See agent-behaviour.md section 5.
"""

import logging

from rich.console import Console
from rich.text import Text

_LOG_PARENT = "time_dweller"
_LOG_SYMBOL: dict[int, str] = {
  logging.DEBUG: "·",
  logging.INFO: "·",
  logging.WARNING: "⚠",
  logging.ERROR: "✗",
  logging.CRITICAL: "✗",
}
_LOG_STYLE: dict[int, str] = {
  logging.DEBUG: "dim",
  logging.INFO: "dim",
  logging.WARNING: "yellow",
  logging.ERROR: "bold red",
  logging.CRITICAL: "bold red",
}
_console: Console = Console(highlight=False)


def _feature_name(record: logging.LogRecord) -> str:
  """Return the short feature name from a log record's logger name."""
  prefix = _LOG_PARENT + "."
  return record.name[len(prefix):] if record.name.startswith(prefix) else record.name


class _RichFeatureHandler(logging.Handler):
  """Renders ``<symbol> <feature> . <message>`` via rich, colouring the symbol."""

  def __init__(self, verbose: bool = False) -> None:
    super().__init__(logging.DEBUG if verbose else logging.INFO)
    self.setFormatter(logging.Formatter("%(message)s"))

  def emit(self, record: logging.LogRecord) -> None:
    try:
      text = Text(f"{_LOG_SYMBOL.get(record.levelno, '·')} "
                  f"{_feature_name(record)} · {self.format(record)}")
      text.stylize(_LOG_STYLE.get(record.levelno, "dim"), 0, 1)
      _console.print(text)
    except Exception:
      self.handleError(record)


def configure_logging(verbose: bool = False) -> logging.Logger:
  """Install the single rich handler on the time_dweller logger. Re-callable."""
  logger = logging.getLogger(_LOG_PARENT)
  logger.setLevel(logging.DEBUG if verbose else logging.INFO)
  for handler in list(logger.handlers):
    logger.removeHandler(handler)
  logger.addHandler(_RichFeatureHandler(verbose=verbose))
  logger.propagate = False
  return logger


def get_logger(feature: str) -> logging.Logger:
  """Return a feature logger under the time_dweller parent."""
  return logging.getLogger(f"{_LOG_PARENT}.{feature}")


_log_saves: logging.Logger = get_logger("saves")
_log_audio: logging.Logger = get_logger("audio")
