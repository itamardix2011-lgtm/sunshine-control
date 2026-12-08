import pytest
from fastapi import HTTPException

from core.rate_limit import SlidingWindowLimiter


def test_limiter_blocks_after_limit():
    limiter = SlidingWindowLimiter(limit=2, window_seconds=60)

    limiter.check("ip", now=0)
    limiter.check("ip", now=1)

    with pytest.raises(HTTPException) as error:
        limiter.check("ip", now=2)

    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "58"


def test_limiter_allows_again_after_window():
    limiter = SlidingWindowLimiter(limit=1, window_seconds=10)

    limiter.check("ip", now=0)
    limiter.check("ip", now=11)

    with pytest.raises(HTTPException):
        limiter.check("ip", now=12)


def test_limiter_keeps_keys_independent():
    limiter = SlidingWindowLimiter(limit=1, window_seconds=60)

    limiter.check("ip-a", now=0)
    limiter.check("ip-b", now=0)

    with pytest.raises(HTTPException):
        limiter.check("ip-a", now=1)
