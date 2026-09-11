import pytest

from app.services.concurrency import ConcurrencyLimiter


@pytest.mark.asyncio
async def test_acquire_succeeds_under_limit():
    limiter = ConcurrencyLimiter(limit=2)
    assert await limiter.try_acquire() is True
    assert limiter.in_flight == 1


@pytest.mark.asyncio
async def test_acquire_fails_at_limit():
    limiter = ConcurrencyLimiter(limit=1)
    await limiter.try_acquire()
    assert await limiter.try_acquire() is False


@pytest.mark.asyncio
async def test_release_frees_a_slot():
    limiter = ConcurrencyLimiter(limit=1)
    await limiter.try_acquire()
    await limiter.release()
    assert limiter.in_flight == 0
    assert await limiter.try_acquire() is True


@pytest.mark.asyncio
async def test_release_never_goes_negative():
    limiter = ConcurrencyLimiter(limit=1)
    await limiter.release()  # release without a prior acquire
    assert limiter.in_flight == 0


@pytest.mark.asyncio
async def test_concurrent_acquisitions_never_exceed_limit():
    import asyncio

    limiter = ConcurrencyLimiter(limit=3)
    results = await asyncio.gather(*[limiter.try_acquire() for _ in range(10)])

    assert sum(results) == 3  # exactly 3 succeeded
    assert limiter.in_flight == 3
