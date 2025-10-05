"""
Logging configuration for the Martech Engine application.
Provides centralized logging setup with structured output using structlog.
"""

import logging
import sys
import structlog
from structlog.types import Processor
from typing import Optional

from app.core.config import settings

def setup_logging(log_level: str = "INFO"):
    """
    Set up structured logging for the application.
    """
    log_level = log_level.upper()
    
    # These processors will be used by both development and production logs
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # Determine the final processor based on the configured log format.
    if settings.LOG_FORMAT.lower() == "console":
        # Use a human-readable console renderer for development.
        final_processor = structlog.dev.ConsoleRenderer()
    else:
        # Use a JSON renderer for production environments.
        final_processor = structlog.processors.JSONRenderer()

    # Configure the underlying standard logging formatter.
    formatter = structlog.stdlib.ProcessorFormatter(
        # These processors run ONLY on log entries that do NOT originate from structlog.
        foreign_pre_chain=shared_processors,
        # This processor runs on ALL log entries after the processors listed in `structlog.configure`.
        processor=final_processor,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(log_level)

    # Disable uvicorn's access logger to prevent duplicate logs
    logging.getLogger("uvicorn.access").handlers = []
    logging.getLogger("uvicorn.access").propagate = False


def get_logger(name: Optional[str] = None) -> structlog.stdlib.BoundLogger:
    """
    Get a configured structlog logger.

    Args:
        name: Logger name, defaults to the calling module name.

    Returns:
        A configured structlog logger.
    """
    if name is None:
        import inspect
        frame = inspect.currentframe()
        if frame and frame.f_back:
            name = frame.f_back.f_globals.get('__name__', 'app')
        else:
            name = 'app'

    return structlog.get_logger(name)




