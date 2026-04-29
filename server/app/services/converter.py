import json
from pathlib import Path
from fastapi import HTTPException

_RATES_PATH = Path(__file__).parent.parent / "data" / "rates.json"


def _load_rates() -> dict:
    with open(_RATES_PATH) as f:
        return json.load(f)


_RATES = _load_rates()

VALID_UNITS = {
    "rate": {"percent", "decimal", "bps"},
    "time": {"days", "months", "quarters", "years"},
    "currency": {"USD", "EUR", "ILS", "GBP"},
}


def convert(value: float, from_unit: str, to_unit: str, category: str) -> dict:
    if category not in _RATES:
        raise HTTPException(status_code=422, detail=f"Unknown category '{category}'. Valid: {list(_RATES.keys())}")
    if from_unit == to_unit:
        return {"result": value, "factor": 1.0}
    valid = VALID_UNITS.get(category, set())
    if from_unit not in valid:
        raise HTTPException(status_code=422, detail=f"Unknown unit '{from_unit}' for category '{category}'. Valid: {sorted(valid)}")
    if to_unit not in valid:
        raise HTTPException(status_code=422, detail=f"Unknown unit '{to_unit}' for category '{category}'. Valid: {sorted(valid)}")
    key = f"{from_unit}_to_{to_unit}"
    factor = _RATES[category].get(key)
    if factor is None:
        raise HTTPException(status_code=422, detail=f"No conversion factor for {from_unit} → {to_unit}")
    return {"result": value * factor, "factor": factor}
