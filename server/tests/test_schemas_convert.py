import pytest
from pydantic import ValidationError

from app.schemas.convert import ConvertRequest, ConvertResponse


class TestConvertRequest:
    def test_valid_rate_category(self):
        req = ConvertRequest(value=100.0, from_unit="usd", to_unit="eur", category="rate")
        assert req.value == 100.0
        assert req.from_unit == "usd"
        assert req.to_unit == "eur"
        assert req.category == "rate"

    def test_valid_time_category(self):
        req = ConvertRequest(value=60.0, from_unit="seconds", to_unit="minutes", category="time")
        assert req.category == "time"

    def test_valid_currency_category(self):
        req = ConvertRequest(value=1.0, from_unit="usd", to_unit="gbp", category="currency")
        assert req.category == "currency"

    def test_invalid_category_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            ConvertRequest(value=1.0, from_unit="km", to_unit="mi", category="distance")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("category",) for e in errors)

    def test_missing_value_rejected(self):
        with pytest.raises(ValidationError):
            ConvertRequest(from_unit="usd", to_unit="eur", category="currency")

    def test_missing_from_unit_rejected(self):
        with pytest.raises(ValidationError):
            ConvertRequest(value=1.0, to_unit="eur", category="currency")

    def test_missing_to_unit_rejected(self):
        with pytest.raises(ValidationError):
            ConvertRequest(value=1.0, from_unit="usd", category="currency")

    def test_missing_category_rejected(self):
        with pytest.raises(ValidationError):
            ConvertRequest(value=1.0, from_unit="usd", to_unit="eur")

    def test_value_coerced_from_int(self):
        req = ConvertRequest(value=5, from_unit="a", to_unit="b", category="rate")
        assert isinstance(req.value, float)
        assert req.value == 5.0

    def test_negative_value_allowed(self):
        req = ConvertRequest(value=-10.5, from_unit="a", to_unit="b", category="time")
        assert req.value == -10.5

    def test_zero_value_allowed(self):
        req = ConvertRequest(value=0, from_unit="a", to_unit="b", category="rate")
        assert req.value == 0.0


class TestConvertResponse:
    def test_valid_response(self):
        resp = ConvertResponse(result=85.0, factor=0.85)
        assert resp.result == 85.0
        assert resp.factor == 0.85

    def test_missing_result_rejected(self):
        with pytest.raises(ValidationError):
            ConvertResponse(factor=0.85)

    def test_missing_factor_rejected(self):
        with pytest.raises(ValidationError):
            ConvertResponse(result=85.0)

    def test_result_coerced_from_int(self):
        resp = ConvertResponse(result=100, factor=1)
        assert isinstance(resp.result, float)
        assert isinstance(resp.factor, float)

    def test_zero_factor_allowed(self):
        resp = ConvertResponse(result=0.0, factor=0.0)
        assert resp.factor == 0.0
