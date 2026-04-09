import sys
from pathlib import Path
from typing import Any

import structlog
from data_post_processing.config import settings
# from data_post_processing.log_capture import capture_processing_logs


def configure_logging() -> None:
    """Configure structlog for the application."""
    if settings.log_format == "json":
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer(colors=True)
        ]

    structlog.configure(
        processors=processors,  # type: ignore[arg-type]
        wrapper_class=structlog.make_filtering_bound_logger(
            settings.log_level
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )


def get_file_logger(filename: str = "debug") -> structlog.BoundLogger:
    """" Provide a bound logger to output to a file """
    logger = structlog.wrap_logger(
        structlog.WriteLogger(
            file=Path("logs/"+filename).with_suffix(".log").open("wt")
          ),
        # wrapper_class=structlog.BoundLogger,
        wrapper_class=structlog.make_filtering_bound_logger(
            settings.log_level
        ),
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            # structlog.processors.LogfmtRenderer(key_order=["timestamp"]),
            structlog.dev.ConsoleRenderer(colors=False),
        ]
    )
    return logger


def get_logger() -> structlog.BoundLogger:
    """Get a structlog logger."""
    return structlog.get_logger()
