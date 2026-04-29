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

    # -----------------------------------------------------------------------
    # Variable key validation
    # -----------------------------------------------------------------------

    def test_valid_variable_key_accepted(self):
        req = EvaluateRequest(expression="rate", variables={"rate": 0.05})
        assert req.variables["rate"] == 0.05

    def test_variable_key_with_underscore_prefix_accepted(self):
        req = EvaluateRequest(expression="_x + 1", variables={"_x": 3.0})
        assert req.variables["_x"] == 3.0

    def test_variable_key_with_digits_accepted(self):
        req = EvaluateRequest(expression="var1", variables={"var1": 7.0})
        assert req.variables["var1"] == 7.0

    def test_variable_key_with_space_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="x", variables={"x y": 1.0})
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("variables",) for e in errors)

    def test_variable_key_with_semicolon_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(
                expression="x",
                variables={"y; __import__('os').system('id')": 1.0},
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("variables",) for e in errors)

    def test_variable_key_starting_with_digit_rejected(self):
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="x", variables={"1x": 1.0})
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("variables",) for e in errors)

    def test_variable_key_dunder_reserved(self):
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="x", variables={"__import__": 1.0})
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("variables",) for e in errors)

    def test_variable_key_exceeding_64_chars_rejected(self):
        long_key = "a" * 65
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression="x", variables={long_key: 1.0})
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("variables",) for e in errors)

    def test_variable_key_exactly_64_chars_accepted(self):
        key = "a" * 64
        req = EvaluateRequest(expression=key, variables={key: 1.0})
        assert key in req.variables

    # -----------------------------------------------------------------------
    # Combined-length guard
    # -----------------------------------------------------------------------

    def test_combined_length_within_limit_accepted(self):
        # expression=10 chars, one variable "x = 1.0" = 7 chars => well within 2000
        req = EvaluateRequest(expression="x + 1.0", variables={"x": 1.0})
        assert req.expression == "x + 1.0"

    def test_combined_length_exceeds_limit_rejected(self):
        # expression alone is 1000 chars (max); add variables to push it over 2000
        expr = "x" * 1000
        # Each variable assignment: "var_NNN = 1.0" ~ 13 chars; 80 of them ~ 1040 chars
        variables = {f"var{i:03d}": 1.0 for i in range(80)}
        with pytest.raises(ValidationError) as exc_info:
            EvaluateRequest(expression=expr, variables=variables)
        errors = exc_info.value.errors()
        assert any("Combined length" in str(e.get("msg", "")) for e in errors)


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
