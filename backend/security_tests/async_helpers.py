"""Run await-only unit coroutines that do not schedule loop work.

Use only when every awaited dependency is an immediate in-memory object or
AsyncMock. This is not a replacement for real event-loop integration tests.
"""

from collections.abc import Coroutine
from typing import Any


def run_immediate(awaitable: Coroutine[Any, Any, Any]) -> Any:
    """Drive a coroutine that must complete without yielding to an event loop."""

    iterator = awaitable.__await__()
    try:
        try:
            iterator.send(None)
        except StopIteration as completed:
            return completed.value
        raise AssertionError("Coroutine suspended; it requires a running event loop")
    finally:
        iterator.close()
