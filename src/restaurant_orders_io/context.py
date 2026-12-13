"""Custom context managers for operation timing and lifecycle logging."""

from collections.abc import Iterator
from contextlib import contextmanager
import logging
from time import perf_counter

logger = logging.getLogger(__name__)


@contextmanager
def logged_operation(operation_name: str) -> Iterator[None]:
    """Log start, duration, and errors around a block of execution."""
    logger.info("%s started", operation_name)
    start_time = perf_counter()
    try:
        yield
    except Exception:
        elapsed = perf_counter() - start_time
        logger.exception("%s failed after %.6f s", operation_name, elapsed)
        raise
    else:
        elapsed = perf_counter() - start_time
        logger.info("%s finished in %.6f s", operation_name, elapsed)
