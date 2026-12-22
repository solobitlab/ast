"""
Per-session cost estimate from the recorded tokens.

Prices are in US$ per 1 million tokens and can be overridden/extended in
~/.aisessiontool/settings.json, key "pricing" (e.g. {"gemini-3.8-flash": {"input": 1.5, "output": 9}}).
The key matches the longest prefix of the model name. Models without a price get no estimate.

Sources of the default values (checked in 2026-12):
  - Claude: official Anthropic price table (cache read per model; cache write = 1.25x input, 5 min TTL).
  - Gemini 3.5 Flash: Google Cloud (global region). Gemini 3.8 Flash had no published price.
The value is an ESTIMATE based on API prices: subscription plans (e.g. Claude Pro/Max,
Gemini Code Assist) are not charged per token.
"""

from typing import Dict, Optional, Tuple

from .i18n import _

PRICING_UPDATED = "2026-12"

DEFAULT_PRICES: Dict[str, Dict[str, float]] = {
    # Claude (input, output, cache_read; cache_write = 1.25 x input)
    "claude-fable-5-2": {"input": 8.0, "output": 40.0, "cache_read": 0.20},
    "claude-mythos-5-2": {"input": 8.0, "output": 40.0, "cache_read": 0.20},
    "claude-fable-5-1": {"input": 10.0, "output": 50.0, "cache_read": 0.25},
    "claude-fable-5": {"input": 10.0, "output": 50.0},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_read": 0.20},
    "claude-opus-5": {"input": 5.0, "output": 25.0},
    "claude-opus-4": {"input": 5.0, "output": 25.0},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.10},
    "claude-sonnet-5": {"input": 2.0, "output": 10.0},
    "claude-sonnet-4": {"input": 3.0, "output": 15.0},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50},
    "claude-haiku-4": {"input": 1.0, "output": 5.0},
    # Gemini (cache_read = "cached input"; reasoning billed as output)
    "gemini-3.5-flash": {"input": 1.50, "output": 9.0, "cache_read": 0.15},
}


def _load_prices() -> Dict[str, Dict[str, float]]:
    prices = dict(DEFAULT_PRICES)
    try:
        from .config import load_settings
        custom = load_settings().get("pricing") or {}
        if isinstance(custom, dict):
            for k, v in custom.items():
                if isinstance(v, dict):
                    prices[str(k).lower()] = {kk: float(vv) for kk, vv in v.items() if isinstance(vv, (int, float))}
    except Exception:
        pass
    return prices


def price_for(model: str, prices: Optional[Dict[str, Dict[str, float]]] = None) -> Optional[Dict[str, float]]:
    """Model price by the longest registered prefix (None if unknown)."""
    if not model:
        return None
    prices = prices if prices is not None else _load_prices()
    m = model.lower()
    best = ""
    for key in prices:
        if m.startswith(key) and len(key) > len(best):
            best = key
    return prices[best] if best else None


def cost_of_usage(model: str, usage: Dict[str, int], prices=None) -> Optional[float]:
    p = price_for(model, prices)
    if not p:
        return None
    inp = p.get("input", 0.0)
    out = p.get("output", 0.0)
    cache_read = p.get("cache_read", inp * 0.1)
    cache_write = p.get("cache_write", inp * 1.25)
    total = (
        usage.get("input", 0) * inp
        + usage.get("output", 0) * out
        + usage.get("reasoning", 0) * out
        + usage.get("cache_read", 0) * cache_read
        + usage.get("cache_write", 0) * cache_write
    )
    return total / 1_000_000


def session_cost(session, prices=None) -> Tuple[Optional[float], bool]:
    """
    Estimated session cost in US$. Returns (cost, complete): `complete` is False when
    some model used has no price (the cost covers only the known models; None if none).
    """
    prices = prices if prices is not None else _load_prices()
    total = 0.0
    known = False
    complete = True
    for model, usage in (session.usage_by_model or {}).items():
        c = cost_of_usage(model, usage, prices)
        if c is None:
            if any(usage.values()):
                complete = False
            continue
        known = True
        total += c
    return (total if known else None), complete


def fmt_tokens(n: int) -> str:
    n = int(n or 0)
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def fmt_cost(cost: Optional[float], complete: bool = True) -> str:
    if cost is None:
        return _("no price")
    s = f"US$ {cost:,.2f}" if cost >= 0.01 else "< US$ 0.01"
    return s if complete else s + "+"


def short_model(model: str) -> str:
    """Short name for tables: claude-opus-5-5 -> opus-5-5, gemini-3.8-flash -> 3.8-flash."""
    m = (model or "").lower()
    for prefix in ("claude-", "gemini-", "models/"):
        if m.startswith(prefix):
            m = m[len(prefix):]
    return m
