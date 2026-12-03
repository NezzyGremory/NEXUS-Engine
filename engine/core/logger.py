"""Engine logging built on the standard library ``logging`` module.

All engine loggers live under the ``nexus`` namespace, e.g. ``nexus.graphics``.
Use :func:`get_logger` inside subsystems and call :func:`configure_logging`
once at startup. The editor console can attach its own handler via
:func:`add_handler`.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT_LOGGER_NAME = "nexus"
_FORMAT = "%(asctime)s [%(levelname)-7s] %(name)s: %(message)s"
_configured_handlers: list[logging.Handler] = []


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a logger in the ``nexus`` namespace."""
    if not name:
        return logging.getLogger(ROOT_LOGGER_NAME)
    if name == ROOT_LOGGER_NAME or name.startswith(ROOT_LOGGER_NAME + "."):
        return logging.getLogger(name)
    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{name}")


def configure_logging(
    level: int | str = logging.INFO,
    log_file: str | Path | None = None,
    console: bool = True,
) -> logging.Logger:
    """(Re)configure the engine root logger. Safe to call repeatedly."""
    root = get_logger()
    reset_logging()
    root.setLevel(level)
    root.propagate = False
    formatter = logging.Formatter(_FORMAT)

    if console:
        add_handler(logging.StreamHandler(sys.stderr), formatter)
    if log_file is not None:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        add_handler(logging.FileHandler(path, encoding="utf-8"), formatter)
    return root


def add_handler(handler: logging.Handler, formatter: logging.Formatter | None = None) -> None:
    """Attach an extra handler (e.g. the editor console) to the engine logger."""
    handler.setFormatter(formatter or logging.Formatter(_FORMAT))
    get_logger().addHandler(handler)
    _configured_handlers.append(handler)


def reset_logging() -> None:
    """Remove and close every handler added through this module."""
    root = get_logger()
    for handler in _configured_handlers:
        root.removeHandler(handler)
        handler.close()
    _configured_handlers.clear()
