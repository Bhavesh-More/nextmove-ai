"""API-key pool for quota-aware rotation.

Keys are used one at a time (sticky) until one hits a quota/rate limit, then the pool moves to the next
available key. A limited key cools down for the time the provider asked for; a rejected key (401/403) is
dropped for good. The pool never exposes key material through status(), repr() or logs.
"""

import re
import time
from collections.abc import Callable, Sequence
from typing import Any

_DURATION = re.compile(r"try again in\s+((?:\d+(?:\.\d+)?[hms])+)", re.IGNORECASE)
_PART = re.compile(r"(\d+(?:\.\d+)?)([hms])")
_UNIT = {"h": 3600.0, "m": 60.0, "s": 1.0}


def parse_retry_hint(message: str) -> float | None:
    """Groq error text says e.g. 'Please try again in 2m54.096s'. Returns seconds, or None if absent."""
    m = _DURATION.search(message)
    if not m:
        return None
    return sum(float(v) * _UNIT[u] for v, u in _PART.findall(m.group(1)))


def collect_keys(primary: str, extra_csv: str) -> list[str]:
    """Primary key first, then the comma-separated extras; blanks and duplicates dropped, order kept."""
    seen: list[str] = []
    for k in [primary, *extra_csv.split(",")]:
        k = k.strip()
        if k and k not in seen:
            seen.append(k)
    return seen


class KeyPool:
    def __init__(self, keys: Sequence[str], clock: Callable[[], float] = time.monotonic) -> None:
        self._keys = list(keys)
        self._clock = clock
        self._until = [0.0] * len(self._keys)  # cooldown deadline per key
        self._rejected = [False] * len(self._keys)
        self._cursor = 0

    def __len__(self) -> int:
        return len(self._keys)

    def __repr__(self) -> str:
        return f"KeyPool(keys={len(self._keys)})"

    def _available(self, i: int) -> bool:
        return not self._rejected[i] and self._until[i] <= self._clock()

    def acquire(self) -> tuple[int, str] | None:
        """The current key if usable, otherwise the next usable one (round-robin); None if all are unavailable."""
        n = len(self._keys)
        for offset in range(n):
            i = (self._cursor + offset) % n
            if self._available(i):
                self._cursor = i
                return i, self._keys[i]
        return None

    def all_keys(self) -> list[str]:
        """For internal redaction only; never log or return this."""
        return list(self._keys)

    def mark_limited(self, index: int, seconds: float) -> None:
        self._until[index] = max(self._until[index], self._clock() + max(seconds, 1.0))

    def mark_invalid(self, index: int) -> None:
        self._rejected[index] = True

    def seconds_until_available(self) -> float | None:
        """Seconds until some key can be used again; None when every key was rejected (nothing will recover)."""
        now = self._clock()
        waits = [max(0.0, self._until[i] - now) for i in range(len(self._keys)) if not self._rejected[i]]
        return min(waits) if waits else None

    def status(self) -> list[dict[str, Any]]:
        now = self._clock()
        out = []
        for i in range(len(self._keys)):
            if self._rejected[i]:
                out.append({"index": i + 1, "state": "rejected", "available_in_s": None})
            elif self._until[i] > now:
                out.append({"index": i + 1, "state": "cooldown", "available_in_s": self._until[i] - now})
            else:
                out.append({"index": i + 1, "state": "active", "available_in_s": 0.0})
        return out
