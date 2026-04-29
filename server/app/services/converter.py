import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from fastapi import HTTPException

_RATES_PATH = Path(__file__).parent.parent / "data" / "rates.json"

VALID_UNITS = {
    "rate": {"percent", "decimal", "bps"},
    "time": {"days", "months", "quarters", "years"},
    "currency": {"USD", "EUR", "ILS", "GBP"},
}

# ---------------------------------------------------------------------------
# Static fallback rates (rate + time categories, and currency backup)
# ---------------------------------------------------------------------------

def _load_static() -> dict:
    with open(_RATES_PATH) as f:
        return json.load(f)

_STATIC = _load_static()

# ---------------------------------------------------------------------------
# Live FX cache — refreshes every hour via open.er-api.com (no key needed)
# ---------------------------------------------------------------------------

_FX_CACHE: dict[str, float] = {}
_FX_CACHE_TS: float = 0.0
_FX_CACHE_TTL: float = 3600.0          # 1 hour
_FX_API = "https://open.er-api.com/v6/latest/USD"
_FX_TIMEOUT = 5                         # seconds

_SUPPORTED_CURRENCIES = {"USD", "EUR", "ILS", "GBP"}


def _fetch_live_fx() -> dict[str, float]:
    """Fetch latest rates vs USD from open.er-api.com. Returns {CURRENCY: rate_vs_usd}."""
    req = urllib.request.Request(_FX_API, headers={"User-Agent": "financial-calculator/1.0"})
    with urllib.request.urlopen(req, timeout=_FX_TIMEOUT) as resp:
        data = json.loads(resp.read())
    if data.get("result") != "success":
        raise ValueError(f"API returned non-success: {data.get('result')}")
    rates = data["rates"]   # e.g. {"EUR": 0.92, "ILS": 3.65, "GBP": 0.79, ...}
    return {k: float(v) for k, v in rates.items() if k in _SUPPORTED_CURRENCIES}


def _get_fx_rates() -> dict[str, float]:
    """Return cached live FX rates, refreshing if stale. Falls back to static on error."""
    global _FX_CACHE, _FX_CACHE_TS
    now = time.time()
    if now - _FX_CACHE_TS < _FX_CACHE_TTL and _FX_CACHE:
        return _FX_CACHE
    try:
        fresh = _fetch_live_fx()
        _FX_CACHE = fresh
        _FX_CACHE_TS = now
        return _FX_CACHE
    except Exception:
        # Network unavailable or API down — fall back to static rates
        if _FX_CACHE:
            return _FX_CACHE   # use stale cache rather than nothing
        return {}              # will trigger static fallback below


def _get_currency_factor(from_unit: str, to_unit: str) -> float:
    """
    Derive cross-rate from live USD-base rates.
    factor = (from → USD) × (USD → to) = (1/from_usd) × to_usd
    Falls back to static rates.json if live rates unavailable.
    """
    fx = _get_fx_rates()

    if fx:
        # All rates are vs USD base.  USD rate is 1.0 by definition.
        from_vs_usd = fx.get(from_unit, 1.0 if from_unit == "USD" else None)
        to_vs_usd   = fx.get(to_unit,   1.0 if to_unit   == "USD" else None)
        if from_vs_usd and to_vs_usd:
            factor = to_vs_usd / from_vs_usd
            return factor

    # Fallback: static rates.json
    key = f"{from_unit}_to_{to_unit}"
    factor = _STATIC["currency"].get(key)
    if factor is None:
        raise HTTPException(
            status_code=422,
            detail=f"No conversion factor for {from_unit} → {to_unit} (live + static both unavailable)",
        )
    return factor


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def convert(value: float, from_unit: str, to_unit: str, category: str) -> dict:
    if category not in ("rate", "time", "currency"):
        raise HTTPException(
            status_code=422,
            detail=f"Unknown category '{category}'. Valid: ['rate', 'time', 'currency']",
        )
    if from_unit == to_unit:
        return {"result": value, "factor": 1.0}

    valid = VALID_UNITS.get(category, set())
    if from_unit not in valid:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown unit '{from_unit}' for category '{category}'. Valid: {sorted(valid)}",
        )
    if to_unit not in valid:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown unit '{to_unit}' for category '{category}'. Valid: {sorted(valid)}",
        )

    if category == "currency":
        factor = _get_currency_factor(from_unit, to_unit)
    else:
        key = f"{from_unit}_to_{to_unit}"
        factor = _STATIC[category].get(key)
        if factor is None:
            raise HTTPException(
                status_code=422,
                detail=f"No conversion factor for {from_unit} → {to_unit}",
            )

    return {"result": round(value * factor, 8), "factor": round(factor, 8)}
