# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Message-only logging used by compatibility console workflows."""

from __future__ import annotations

import logging
import sys

LOGGER_NAME = "asa_35mm_of_music.compatibility"
_HANDLER_MARKER = "_asa_compatibility_handler"


class _MaximumLevelFilter(logging.Filter):
    """Allows records no more severe than a configured logging level."""

    def __init__(self, maximum_level: int) -> None:
        """Stores the inclusive maximum level."""

        super().__init__()
        self._maximum_level = maximum_level

    def filter(self, record: logging.LogRecord) -> bool:
        """Returns whether ``record`` belongs on the success stream."""

        return record.levelno <= self._maximum_level


class _CompatibilityHandler(logging.Handler):
    """Writes plain messages with optional legacy output controls."""

    def __init__(self, stream_name: str) -> None:
        """Stores the standard-stream name resolved at emission time."""

        super().__init__()
        self._stream_name = stream_name
        setattr(self, _HANDLER_MARKER, True)

    def emit(self, record: logging.LogRecord) -> None:
        """Writes one formatted record to the current standard stream."""

        stream = getattr(sys, self._stream_name)
        try:
            message = self.format(record)
            end = getattr(record, "end", "\n")
            stream.write(f"{message}{end}")
            if getattr(record, "flush", False):
                stream.flush()
        except (OSError, ValueError):
            self.handleError(record)


def get_compatibility_logger() -> logging.Logger:
    """Returns the logger used for legacy console output.

    Returns:
        Process-wide compatibility logger.
    """

    return logging.getLogger(LOGGER_NAME)


def configure_compatibility_logging() -> logging.Logger:
    """Configures duplicate-safe message-only stdout and stderr handlers.

    Returns:
        Configured compatibility logger.
    """

    logger = get_compatibility_logger()
    for handler in tuple(logger.handlers):
        if getattr(handler, _HANDLER_MARKER, False):
            logger.removeHandler(handler)
            handler.close()

    formatter = logging.Formatter("%(message)s")
    stdout_handler = _CompatibilityHandler("stdout")
    stdout_handler.setLevel(logging.DEBUG)
    stdout_handler.addFilter(_MaximumLevelFilter(logging.WARNING - 1))
    stdout_handler.setFormatter(formatter)

    stderr_handler = _CompatibilityHandler("stderr")
    stderr_handler.setLevel(logging.WARNING)
    stderr_handler.setFormatter(formatter)

    logger.addHandler(stdout_handler)
    logger.addHandler(stderr_handler)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    return logger


def report(
    message: str,
    *,
    level: int = logging.INFO,
    end: str = "\n",
    flush: bool = False,
) -> None:
    """Logs one plain compatibility message to its level-specific stream.

    Args:
        message: User-visible message without a logging prefix.
        level: Logging level selecting stdout or stderr.
        end: Legacy line terminator, including support for progress updates.
        flush: Whether to flush the selected stream immediately.
    """

    logger = get_compatibility_logger()
    if not any(getattr(handler, _HANDLER_MARKER, False) for handler in logger.handlers):
        configure_compatibility_logging()
    logger.log(level, message, extra={"end": end, "flush": flush})


__all__ = [
    "LOGGER_NAME",
    "configure_compatibility_logging",
    "get_compatibility_logger",
    "report",
]
