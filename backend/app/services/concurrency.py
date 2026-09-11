"""
Process-wide concurrency limiter for agent runs.

Deliberately implemented as a plain counter guarded by an asyncio.Lock
rather than reaching into asyncio.Semaphore's private _value attribute
(which several naive implementations do to get a non-blocking "try
acquire" — that's private API and not a stable contract). This gives
the platform a real, enforced concurrency ceiling so a burst of
dispatched tasks can't silently overwhelm the process or, in the
real-provider case, blow through external API rate limits.
"""
import asyncio

from app.core.config import get_settings
from app.core.exceptions import ConcurrencyLimitExceededError


class ConcurrencyLimiter:
    """Tracks in-flight run count against a configured ceiling."""

    def __init__(self, limit: int):
        self._limit = limit
        self._in_flight = 0
        self._lock = asyncio.Lock()

    async def try_acquire(self) -> bool:
        async with self._lock:
            if self._in_flight >= self._limit:
                return False
            self._in_flight += 1
            return True

    async def release(self) -> None:
        async with self._lock:
            self._in_flight = max(0, self._in_flight - 1)

    @property
    def in_flight(self) -> int:
        return self._in_flight

    @property
    def limit(self) -> int:
        return self._limit


_limiter: ConcurrencyLimiter | None = None


def get_limiter() -> ConcurrencyLimiter:
    global _limiter
    if _limiter is None:
        settings = get_settings()
        _limiter = ConcurrencyLimiter(settings.max_concurrent_runs)
    return _limiter


async def require_slot() -> None:
    """Raise ConcurrencyLimitExceededError if no slot is currently available."""
    limiter = get_limiter()
    if not await limiter.try_acquire():
        raise ConcurrencyLimitExceededError(limiter.limit)


async def release_slot() -> None:
    """Release a previously-acquired concurrency slot."""
    await get_limiter().release()
