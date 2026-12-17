"""In-memory sliding-window throttling for chatbot requests.

The window is per authenticated user and per process. This is intentionally
lightweight for the project deployment; a multi-worker deployment would move
the counters to Redis without changing the endpoint contract.
"""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, status

from app.core.config import settings

_WINDOW_SECONDS = 60

_hits: dict[int, deque[float]] = defaultdict(deque)
_lock = Lock()


def reset_rate_limits() -> None:
    """Clear all counters (used by tests)."""
    with _lock:
        _hits.clear()


def check_rate_limit(user_id: int) -> tuple[int, int]:
    """Record a request or raise 429. Returns ``(limit, remaining)``."""
    limit = settings.CHAT_RATE_LIMIT_PER_MINUTE
    if limit <= 0:
        return 0, 0

    now = time.monotonic()
    cutoff = now - _WINDOW_SECONDS

    with _lock:
        bucket = _hits[user_id]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= limit:
            retry_after = max(1, int(_WINDOW_SECONDS - (now - bucket[0])) + 1)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Too many chat requests. Please wait "
                    f"{retry_after} seconds and try again."
                ),
                headers={"Retry-After": str(retry_after)},
            )

        bucket.append(now)
        remaining = limit - len(bucket)

    return limit, remaining
