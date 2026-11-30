"""Utilities shared by the labs.

Usage in a lab:
    from tools.claude_helpers import client, MODELS, ask, show_usage

Credentials: the SDK resolves them on its own (ANTHROPIC_API_KEY in .env, ANTHROPIC_AUTH_TOKEN,
or an `ant auth login` profile). Never write the key in the code.
"""
from __future__ import annotations

import os
from pathlib import Path

try:  # optional .env
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
except ImportError:  # pragma: no cover
    pass

import anthropic

MODELS = {
    "opus": "claude-opus-5-5",      # repo default
    "sonnet": "claude-sonnet-5-5",
    "haiku": "claude-haiku-5-5",
    "fable": "claude-fable-5-2",    # the most capable; priced above Opus
}

# USD per million tokens (input, output, cache_read). Source: public pricing, Nov 2026.
# Check the pricing page before using these for real decisions.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, None),
    "claude-fable-5-2": (8.00, 40.00, 0.20),
}
CACHE_WRITE_MULTIPLIER = 1.25  # 5-min TTL cache write ≈ 1.25x input

client = anthropic.Anthropic()


def text_of(response) -> str:
    """Concatenates the text blocks of a response (ignores thinking/tool_use)."""
    return "".join(b.text for b in response.content if b.type == "text")


def ask(prompt: str, *, system: str | None = None, model: str = MODELS["opus"],
        effort: str | None = None, max_tokens: int = 16000, **kwargs) -> str:
    """Simple single-turn call. Returns only the text."""
    params = dict(model=model, max_tokens=max_tokens,
                  messages=[{"role": "user", "content": prompt}], **kwargs)
    if system:
        params["system"] = system
    if effort:
        params["output_config"] = {**params.get("output_config", {}), "effort": effort}
    response = client.messages.create(**params)
    if response.stop_reason == "refusal":
        return f"[refusal] {getattr(response, 'stop_details', None)}"
    return text_of(response)


def estimate_cost(usage, model: str) -> float:
    """Approximate cost in USD of a response, computed from response.usage."""
    p_in, p_out, p_cache = PRICES.get(model, (0, 0, 0))
    p_cache = p_cache if p_cache is not None else p_in * 0.1
    cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
    cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
    return (usage.input_tokens * p_in
            + cache_write * p_in * CACHE_WRITE_MULTIPLIER
            + cache_read * p_cache
            + usage.output_tokens * p_out) / 1_000_000


def show_usage(response, label: str = "") -> None:
    """Prints the tokens, cache usage, and estimated cost of a response."""
    u = response.usage
    cost = estimate_cost(u, response.model)
    print(f"{label or response.model}: in={u.input_tokens} out={u.output_tokens} "
          f"cache_write={getattr(u, 'cache_creation_input_tokens', 0) or 0} "
          f"cache_read={getattr(u, 'cache_read_input_tokens', 0) or 0} "
          f"≈ ${cost:.5f}  stop={response.stop_reason}")


def require_key() -> None:
    """Friendly warning if no credentials are configured."""
    if not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        print("⚠️  I don't see ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN. If you use `ant auth login`, you can ignore this;"
              " otherwise, copy .env.example to .env and fill it in.")
