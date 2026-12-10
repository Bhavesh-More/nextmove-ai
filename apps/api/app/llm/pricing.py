# USD per 1M tokens (input, output). Source: console.groq.com/docs/models at implementation time;
# prices change, so this is an *estimate* table and unknown models return None.
PRICING_PER_M: dict[str, tuple[float, float]] = {
    "openai/gpt-oss-120b": (0.33, 0.71),
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float | None:
    price = PRICING_PER_M.get(model)
    if price is None:
        return None
    return (prompt_tokens * price[0] + completion_tokens * price[1]) / 1_000_000
