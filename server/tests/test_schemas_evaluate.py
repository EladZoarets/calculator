"""
Unit tests for server/app/schemas/evaluate.py.

Covers:
- EvaluateRequest: valid construction, whitespace stripping, min/max length
  validation, default variables, explicit variable bindings.
- EvaluateResponse: all-None default, partial and full population.
"""

import pytest
from pydantic import ValidationError

from app.schemas.evaluate import EvaluateRequest, EvaluateResponse


# ---------------------------------------------------------------------------
# EvaluateRequest
# ---------------------------------------------------------------------------

class TestEvaluateRequest:
    def test_valid_minimal(self):
        req = EvaluateRequest(expression="1+1")
        assert req.expression == "1+1"
        assert req.variables == {}

    def test_expression_strip_whitespace(self):
        req = EvaluateRequest(expression="  2 * 3  ")
        assert req.expression == "2 * 3"

    def test_variables_explicit(self):
        req = EvaluateRequest(expression="x + y", variables={"x": 1.0, "y": 2.5})
        assert req.variables == {"x": 1.0, "y": 2.5}

    def test_variables_default_is_empty_dict(self):
        req1 = EvaluateRequest(expression="a")
        req2 = EvaluateRequest(expression="b")
        # Each instance gets its own dict, not a shared mutable default
        req1.variables["z"] = 9.0
        assert req2.variables == {}

    def test_expression_at_max_length(self):
        expr = "x" * 1000
        req = EvaluateRequest(expression=expr)
        assert len(req.expression) == 1000

    def test_expression_exceeds_max_length(self):
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="x" * 1001)
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("expression",) for e in errors)

    def test_expression_empty_string_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("expression",) for e in errors)

    def test_expression_whitespace_only_rejected(self):
        # strip_whitespace reduces "   " to "", which fails min_length=1
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="   ")
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("expression",) for e in errors)

    def test_expression_missing_raises(self):
        with pytest.raises(ValidationError):
            EvaluateRequest()  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# EvaluateResponse
# ---------------------------------------------------------------------------

class TestEvaluateResponse:
    def test_all_fields_default_to_none(self):
        resp = EvaluateResponse()
        assert resp.result is None
        assert resp.error is None
        assert resp.parsed is None

    def test_result_only(self):
        resp = EvaluateResponse(result=42.0)
        assert resp.result == 42.0
        assert resp.error is None
        assert resp.parsed is None

    def test_error_only(self):
        resp = EvaluateResponse(error="division by zero")
        assert resp.result is None
        assert resp.error == "division by zero"

    def test_full_population(self):
        resp = EvaluateResponse(result=3.14, error=None, parsed="pi")
        assert resp.result == 3.14
        assert resp.parsed == "pi"

    def test_result_accepts_zero(self):
        resp = EvaluateResponse(result=0.0)
        assert resp.result == 0.0

    def test_result_accepts_negative(self):
        resp = EvaluateResponse(result=-7.5)
        assert resp.result == -7.5
