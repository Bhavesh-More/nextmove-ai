import json
import logging

import httpx
import pytest

from app.core.config import Settings
from app.llm.errors import LLMAuthError, LLMRateLimitError, LLMServerError
from app.llm.groq import GroqClient
from app.llm.keys import KeyPool, collect_keys, parse_retry_hint

KEYS = ["gsk_AAAA_secret_one", "gsk_BBBB_secret_two", "gsk_CCCC_secret_three"]
BASE = "https://api.groq.com/openai/v1"
DAILY = "Rate limit reached for model `openai/gpt-oss-120b` on tokens per day (TPD): Limit 200000, Used 199900, Requested 2500. Please try again in 14m24s."
TPM = "Rate limit reached for model `openai/gpt-oss-120b` on tokens per minute (TPM): Limit 8000, Used 7900, Requested 2500. Please try again in 12.5s."


def ok(text: str = "hi") -> httpx.Response:
    body = {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}  # fmt: skip
    return httpx.Response(200, json=body)


def limited(message: str, retry_after: str | None = None) -> httpx.Response:
    return httpx.Response(
        429, json={"error": {"message": message}}, headers={"retry-after": retry_after} if retry_after else {}
    )


class Router:
    """Answers per API key so tests can script each key's behaviour independently."""

    def __init__(self, behaviour: dict[str, list[httpx.Response | Exception]]) -> None:
        self.behaviour = behaviour
        self.used: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        key = request.headers["authorization"].removeprefix("Bearer ")
        self.used.append(key)
        queue = self.behaviour[key]
        r = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(r, Exception):
            raise r
        return r


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def make(router: Router, keys=KEYS, clock: Clock | None = None, **kw):
    clock = clock or Clock()
    sleeps: list[float] = []

    async def fake_sleep(s: float) -> None:
        sleeps.append(s)
        clock.now += s

    c = GroqClient(api_keys=keys, base_url=BASE, model="openai/gpt-oss-120b", transport=httpx.MockTransport(router),
                   sleep=fake_sleep, clock=clock, **kw)  # fmt: skip
    return c, sleeps, clock


MSGS = [{"role": "user", "content": "hi"}]


# ---- parsing / configuration --------------------------------------------------------------------
@pytest.mark.parametrize(
    ("message", "seconds"),
    [("try again in 2m54.096s.", 174.096), ("Please try again in 1h2m3s", 3723), ("try again in 45s", 45), ("try again in 12.5s.", 12.5),
     ("try again in 6m0s", 360), ("no hint at all", None)],
)  # fmt: skip
def test_parse_retry_hint(message, seconds) -> None:
    got = parse_retry_hint(message)
    assert (got is None) if seconds is None else got == pytest.approx(seconds)


def test_collect_keys_merges_dedupes_and_ignores_blanks() -> None:
    assert collect_keys("k1", " k2 , k3,,k1 ,") == ["k1", "k2", "k3"]
    assert collect_keys("", "k2") == ["k2"]
    assert collect_keys("", "") == []


def test_settings_expose_all_configured_keys_in_order() -> None:
    s = Settings(_env_file=None, groq_api_key="k1", groq_api_keys="k2,k3, k4,k5,k6")
    assert s.all_groq_keys == ["k1", "k2", "k3", "k4", "k5", "k6"]


# ---- pool ---------------------------------------------------------------------------------------
def test_pool_sticks_to_a_key_until_it_is_limited_then_moves_on() -> None:
    clock = Clock()
    pool = KeyPool(["a", "b", "c"], clock)
    assert pool.acquire() == (0, "a") and pool.acquire() == (0, "a")  # sticky
    pool.mark_limited(0, 60)
    assert pool.acquire() == (1, "b")
    pool.mark_limited(1, 30)
    assert pool.acquire() == (2, "c")
    pool.mark_limited(2, 10)
    assert pool.acquire() is None
    assert pool.seconds_until_available() == pytest.approx(10)
    clock.now += 10
    assert pool.acquire() == (2, "c")  # soonest-recovering key comes back first
    clock.now += 25
    assert pool.acquire() is not None


def test_pool_never_reuses_rejected_keys_and_reports_when_none_remain() -> None:
    clock = Clock()
    pool = KeyPool(["a", "b"], clock)
    pool.mark_invalid(0)
    assert pool.acquire() == (1, "b")
    pool.mark_invalid(1)
    assert pool.acquire() is None and pool.seconds_until_available() is None  # nothing will ever recover
    clock.now += 10_000
    assert pool.acquire() is None


def test_pool_status_contains_no_key_material() -> None:
    pool = KeyPool(KEYS, Clock())
    pool.mark_limited(0, 100)
    pool.mark_invalid(1)
    status = pool.status()
    assert [s["state"] for s in status] == ["cooldown", "rejected", "active"]
    assert status[0]["available_in_s"] == pytest.approx(100)
    assert not any(k in json.dumps(status) for k in KEYS)
    assert "secret" not in repr(pool)


# ---- client rotation ----------------------------------------------------------------------------
async def test_daily_quota_switches_to_the_next_key_immediately_without_sleeping() -> None:
    router = Router({KEYS[0]: [limited(DAILY, "864")], KEYS[1]: [ok("from b")], KEYS[2]: [ok("from c")]})
    c, sleeps, _ = make(router)
    res = await c.chat(MSGS)
    assert res.content == "from b"
    assert router.used == [KEYS[0], KEYS[1]]  # tried a, switched to b
    assert sleeps == []  # a healthy key was available: no waiting
    await c.chat(MSGS)
    assert router.used[-1] == KEYS[1]  # sticks to the working key; a stays on cooldown


async def test_per_minute_limit_also_rotates_and_the_first_key_recovers_after_its_cooldown() -> None:
    router = Router({KEYS[0]: [limited(TPM, "12"), ok("a again")], KEYS[1]: [ok("from b")], KEYS[2]: [ok("c")]})
    c, sleeps, clock = make(router)
    assert (await c.chat(MSGS)).content == "from b"
    clock.now += 13  # a's 12 s cooldown has passed, but b is still fine so we stay on it
    assert (await c.chat(MSGS)).content == "from b"
    status = c.key_status()
    assert [s["state"] for s in status] == ["active", "active", "active"]


async def test_all_keys_exhausted_raises_with_the_soonest_recovery_time() -> None:
    router = Router(
        {
            KEYS[0]: [limited(DAILY)],
            KEYS[1]: [limited(DAILY.replace("14m24s", "9m0s"))],
            KEYS[2]: [limited(DAILY.replace("14m24s", "20m0s"))],
        }
    )
    c, sleeps, _ = make(router)
    with pytest.raises(LLMRateLimitError) as ei:
        await c.chat(MSGS)
    assert router.used == KEYS  # every key tried exactly once
    assert ei.value.retry_after == pytest.approx(540)  # b recovers first (9m)
    assert sleeps == []  # far beyond the wait cap: fail fast, do not hang the user


async def test_short_cooldowns_across_all_keys_are_waited_out() -> None:
    router = Router({k: [limited(TPM, "5"), ok("done")] for k in KEYS})
    c, sleeps, _ = make(router)
    assert (await c.chat(MSGS)).content == "done"
    assert len(sleeps) == 1 and 0 < sleeps[0] <= 5.01  # waited for the soonest key, not for all of them


async def test_rejected_key_is_dropped_for_good_and_the_next_is_used() -> None:
    bad = httpx.Response(401, json={"error": {"message": f"Invalid API Key {KEYS[0]}"}})
    router = Router({KEYS[0]: [bad], KEYS[1]: [ok("b")], KEYS[2]: [ok("c")]})
    c, _, clock = make(router)
    assert (await c.chat(MSGS)).content == "b"
    clock.now += 100_000
    await c.chat(MSGS)
    assert router.used.count(KEYS[0]) == 1  # never tried again
    assert c.key_status()[0]["state"] == "rejected"


async def test_all_keys_rejected_raises_auth_error_without_leaking_keys() -> None:
    bad = lambda k: httpx.Response(401, json={"error": {"message": f"Invalid API Key {k}"}})  # noqa: E731
    router = Router({k: [bad(k)] for k in KEYS})
    c, _, _ = make(router)
    with pytest.raises(LLMAuthError) as ei:
        await c.chat(MSGS)
    assert not any(k in str(ei.value) for k in KEYS)


async def test_server_errors_retry_on_the_same_key_instead_of_burning_through_keys() -> None:
    router = Router(
        {KEYS[0]: [httpx.Response(503, json={"error": {"message": "overloaded"}})], KEYS[1]: [ok()], KEYS[2]: [ok()]}
    )
    c, _, _ = make(router, max_retries=1)
    with pytest.raises(LLMServerError):
        await c.chat(MSGS)
    assert set(router.used) == {KEYS[0]}


async def test_usage_is_tracked_across_key_switches_and_keys_never_leak(caplog) -> None:
    caplog.set_level(logging.DEBUG)
    router = Router({KEYS[0]: [limited(DAILY, "864")], KEYS[1]: [ok()], KEYS[2]: [ok()]})
    c, _, _ = make(router)
    await c.chat(MSGS)
    assert c.usage.total_tokens == 15 and c.usage.requests == 1
    assert not any(k in caplog.text or k in repr(c) for k in KEYS)
    assert "switch" in caplog.text.lower()  # operators can see rotation happened (by index only)


async def test_single_key_behaviour_is_unchanged() -> None:
    router = Router({KEYS[0]: [limited(TPM, "3"), ok("later")]})
    c, sleeps, _ = make(router, keys=[KEYS[0]])
    assert (await c.chat(MSGS)).content == "later"
    assert sleeps == [3.0]


def test_client_requires_at_least_one_key_only_when_used() -> None:
    c = GroqClient(api_keys=[], base_url=BASE, model="m")
    assert c.key_status() == []


async def test_waiting_for_cooldowns_is_bounded_even_if_the_clock_never_advances() -> None:
    router = Router({KEYS[0]: [limited(TPM, "2")]})
    sleeps: list[float] = []

    async def stuck_sleep(s: float) -> None:
        sleeps.append(s)  # simulates a frozen clock: time never moves

    c = GroqClient(
        api_keys=[KEYS[0]],
        base_url=BASE,
        model="m",
        transport=httpx.MockTransport(router),
        sleep=stuck_sleep,
        clock=lambda: 1000.0,
    )
    with pytest.raises(LLMRateLimitError):
        await c.chat(MSGS)
    assert len(sleeps) <= 10  # never an unbounded busy loop
