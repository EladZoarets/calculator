"""Unit tests for app.services.converter.convert()."""

import pytest
from fastapi import HTTPException

from app.services.converter import convert


# ---------------------------------------------------------------------------
# Identity conversions (from_unit == to_unit)
# ---------------------------------------------------------------------------

class TestIdentityConversion:
    def test_rate_identity(self):
        result = convert(5.0, "percent", "percent", "rate")
        assert result == {"result": 5.0, "factor": 1.0}

    def test_time_identity(self):
        result = convert(30.0, "days", "days", "time")
        assert result == {"result": 30.0, "factor": 1.0}

    def test_currency_identity(self):
        result = convert(100.0, "USD", "USD", "currency")
        assert result == {"result": 100.0, "factor": 1.0}

    def test_identity_factor_is_exactly_one(self):
        result = convert(0.0, "bps", "bps", "rate")
        assert result["factor"] == 1.0


# ---------------------------------------------------------------------------
# Rate conversions — all 6 directional pairs
# ---------------------------------------------------------------------------

class TestRateConversions:
    def test_percent_to_decimal(self):
        result = convert(50.0, "percent", "decimal", "rate")
        assert pytest.approx(result["result"], rel=1e-6) == 0.5
        assert result["factor"] == 0.01

    def test_decimal_to_percent(self):
        result = convert(0.5, "decimal", "percent", "rate")
        assert pytest.approx(result["result"], rel=1e-6) == 50.0
        assert result["factor"] == 100.0

    def test_percent_to_bps(self):
        result = convert(1.0, "percent", "bps", "rate")
        assert pytest.approx(result["result"], rel=1e-6) == 100.0
        assert result["factor"] == 100.0

    def test_bps_to_percent(self):
        result = convert(100.0, "bps", "percent", "rate")
        assert pytest.approx(result["result"], rel=1e-6) == 1.0
        assert result["factor"] == 0.01

    def test_decimal_to_bps(self):
        result = convert(0.01, "decimal", "bps", "rate")
        assert pytest.approx(result["result"], rel=1e-6) == 100.0
        assert result["factor"] == 10000.0

    def test_bps_to_decimal(self):
        result = convert(100.0, "bps", "decimal", "rate")
        assert pytest.approx(result["result"], rel=1e-6) == 0.01
        assert result["factor"] == 0.0001


# ---------------------------------------------------------------------------
# Time conversions — representative pairs covering all four units
# ---------------------------------------------------------------------------

class TestTimeConversions:
    def test_days_to_months(self):
        result = convert(365.0, "days", "months", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 365.0 * 0.032855
        assert result["factor"] == 0.032855

    def test_months_to_days(self):
        result = convert(12.0, "months", "days", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 12.0 * 30.4375
        assert result["factor"] == 30.4375

    def test_days_to_quarters(self):
        result = convert(91.0, "days", "quarters", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 91.0 * 0.010952

    def test_quarters_to_days(self):
        result = convert(4.0, "quarters", "days", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 4.0 * 91.3125

    def test_days_to_years(self):
        result = convert(365.25, "days", "years", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 365.25 * 0.002738

    def test_years_to_days(self):
        result = convert(1.0, "years", "days", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 365.25

    def test_months_to_quarters(self):
        result = convert(3.0, "months", "quarters", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 3.0 * 0.333333

    def test_quarters_to_months(self):
        result = convert(4.0, "quarters", "months", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 12.0

    def test_months_to_years(self):
        result = convert(12.0, "months", "years", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 12.0 * 0.083333

    def test_years_to_months(self):
        result = convert(1.0, "years", "months", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 12.0

    def test_quarters_to_years(self):
        result = convert(4.0, "quarters", "years", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 1.0

    def test_years_to_quarters(self):
        result = convert(1.0, "years", "quarters", "time")
        assert pytest.approx(result["result"], rel=1e-4) == 4.0


# ---------------------------------------------------------------------------
# Currency conversions — representative pairs covering USD/EUR/ILS/GBP
# ---------------------------------------------------------------------------

class TestCurrencyConversions:
    def test_usd_to_eur(self):
        result = convert(100.0, "USD", "EUR", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 92.0
        assert result["factor"] == 0.92

    def test_eur_to_usd(self):
        result = convert(100.0, "EUR", "USD", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 108.7
        assert result["factor"] == 1.087

    def test_usd_to_ils(self):
        result = convert(10.0, "USD", "ILS", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 37.1
        assert result["factor"] == 3.71

    def test_ils_to_usd(self):
        result = convert(100.0, "ILS", "USD", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 26.95
        assert result["factor"] == 0.2695

    def test_usd_to_gbp(self):
        result = convert(100.0, "USD", "GBP", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 79.0
        assert result["factor"] == 0.79

    def test_gbp_to_usd(self):
        result = convert(100.0, "GBP", "USD", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 126.6
        assert result["factor"] == 1.266

    def test_eur_to_ils(self):
        result = convert(1.0, "EUR", "ILS", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 4.039
        assert result["factor"] == 4.039

    def test_ils_to_eur(self):
        result = convert(100.0, "ILS", "EUR", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 24.76
        assert result["factor"] == 0.2476

    def test_eur_to_gbp(self):
        result = convert(100.0, "EUR", "GBP", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 86.0
        assert result["factor"] == 0.86

    def test_gbp_to_eur(self):
        result = convert(100.0, "GBP", "EUR", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 116.3
        assert result["factor"] == 1.163

    def test_ils_to_gbp(self):
        result = convert(100.0, "ILS", "GBP", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 21.3
        assert result["factor"] == 0.213

    def test_gbp_to_ils(self):
        result = convert(1.0, "GBP", "ILS", "currency")
        assert pytest.approx(result["result"], rel=1e-6) == 4.696
        assert result["factor"] == 4.696


# ---------------------------------------------------------------------------
# Error cases
# ---------------------------------------------------------------------------

class TestErrorCases:
    def test_unknown_category_raises_422(self):
        with pytest.raises(HTTPException) as exc_info:
            convert(1.0, "USD", "EUR", "unknown_cat")
        assert exc_info.value.status_code == 422
        assert "unknown_cat" in exc_info.value.detail

    def test_unknown_from_unit_raises_422(self):
        with pytest.raises(HTTPException) as exc_info:
            convert(1.0, "RUBBLE", "USD", "currency")
        assert exc_info.value.status_code == 422
        assert "RUBBLE" in exc_info.value.detail

    def test_unknown_to_unit_raises_422(self):
        with pytest.raises(HTTPException) as exc_info:
            convert(1.0, "USD", "RUBBLE", "currency")
        assert exc_info.value.status_code == 422
        assert "RUBBLE" in exc_info.value.detail

    def test_unknown_rate_from_unit_raises_422(self):
        with pytest.raises(HTTPException) as exc_info:
            convert(1.0, "ppm", "decimal", "rate")
        assert exc_info.value.status_code == 422

    def test_unknown_time_to_unit_raises_422(self):
        with pytest.raises(HTTPException) as exc_info:
            convert(1.0, "days", "seconds", "time")
        assert exc_info.value.status_code == 422

    def test_completely_unknown_category_message_lists_valid(self):
        with pytest.raises(HTTPException) as exc_info:
            convert(1.0, "a", "b", "bogus")
        assert exc_info.value.status_code == 422
        assert "bogus" in exc_info.value.detail
