"""
Unit tests for server/app/services/evaluator.py.

Each test verifies one aspect of the evaluate() contract:
- Correct numeric result with float cast
- Both uppercase and lowercase function aliases work
- Error path returns result=None with a populated error string
- Division-by-zero text is normalised
- result=None on no-value expression
- Outer exception fallback
- Thread-safety smoke test (fresh interpreter per call)
"""

import math
import threading
import pytest

from app.services.evaluator import evaluate, _extract_error


# ---------------------------------------------------------------------------
# Happy-path: numeric results
# ---------------------------------------------------------------------------

class TestEvaluateHappyPath:
    def test_simple_arithmetic(self):
        r = evaluate("1 + 2")
        assert r["error"] is None
        assert r["result"] == 3.0
        assert r["parsed"] == "1 + 2"

    def test_result_is_float(self):
        r = evaluate("10 / 4")
        assert isinstance(r["result"], float)
        assert r["result"] == 2.5

    def test_pv_lowercase(self):
        """pv(0.05, 10, -100) should be approximately 772.17."""
        r = evaluate("pv(0.05, 10, -100)")
        assert r["error"] is None
        assert math.isclose(r["result"], 772.1734929184817, rel_tol=1e-6)

    def test_pv_uppercase_alias(self):
        """PV() uppercase alias must produce the same result as pv()."""
        lower = evaluate("pv(0.05, 10, -100)")
        upper = evaluate("PV(0.05, 10, -100)")
        assert lower["result"] == upper["result"]

    def test_fv_lowercase(self):
        r = evaluate("fv(0.05, 10, -100, 0)")
        assert r["error"] is None
        assert math.isclose(r["result"], 1257.7892534678849, rel_tol=1e-6)

    def test_fv_uppercase_alias(self):
        assert evaluate("FV(0.05, 10, -100, 0)")["result"] == \
               evaluate("fv(0.05, 10, -100, 0)")["result"]

    def test_pmt_lowercase(self):
        r = evaluate("pmt(0.05/12, 360, 200000)")
        assert r["error"] is None
        assert r["result"] < 0  # outflow

    def test_pmt_uppercase_alias(self):
        assert evaluate("PMT(0.05/12, 360, 200000)")["result"] == \
               evaluate("pmt(0.05/12, 360, 200000)")["result"]

    def test_nper_lowercase(self):
        r = evaluate("nper(0.05/12, -1000, 100000)")
        assert r["error"] is None
        assert r["result"] > 0

    def test_nper_uppercase_alias(self):
        assert evaluate("NPER(0.05/12, -1000, 100000)")["result"] == \
               evaluate("nper(0.05/12, -1000, 100000)")["result"]

    def test_rate_lowercase(self):
        r = evaluate("rate(360, -1000, 100000)")
        assert r["error"] is None
        assert r["result"] > 0

    def test_rate_uppercase_alias(self):
        assert evaluate("RATE(360, -1000, 100000)")["result"] == \
               evaluate("rate(360, -1000, 100000)")["result"]

    def test_npv_lowercase(self):
        r = evaluate("npv(0.1, [-1000, 300, 400, 500])")
        assert r["error"] is None

    def test_npv_uppercase_alias(self):
        assert evaluate("NPV(0.1, [-1000, 300, 400, 500])")["result"] == \
               evaluate("npv(0.1, [-1000, 300, 400, 500])")["result"]

    def test_irr_lowercase(self):
        r = evaluate("irr([-1000, 200, 300, 400, 500])")
        assert r["error"] is None
        assert r["result"] > 0

    def test_irr_uppercase_alias(self):
        assert evaluate("IRR([-1000, 200, 300, 400, 500])")["result"] == \
               evaluate("irr([-1000, 200, 300, 400, 500])")["result"]

    def test_roi_lowercase(self):
        r = evaluate("roi(500, 1000)")
        assert r["error"] is None
        assert math.isclose(r["result"], 0.5, rel_tol=1e-9)

    def test_roi_uppercase_alias(self):
        assert evaluate("ROI(500, 1000)")["result"] == \
               evaluate("roi(500, 1000)")["result"]

    def test_cagr_lowercase(self):
        r = evaluate("cagr(1000, 2000, 5)")
        assert r["error"] is None
        assert math.isclose(r["result"], 2 ** 0.2 - 1, rel_tol=1e-9)

    def test_cagr_uppercase_alias(self):
        assert evaluate("CAGR(1000, 2000, 5)")["result"] == \
               evaluate("cagr(1000, 2000, 5)")["result"]


# ---------------------------------------------------------------------------
# Error paths
# ---------------------------------------------------------------------------

class TestEvaluateErrorPath:
    def test_undefined_name_returns_error(self):
        r = evaluate("undefined_function(1, 2)")
        assert r["result"] is None
        assert r["error"] is not None
        assert isinstance(r["error"], str)
        assert r["parsed"] == "undefined_function(1, 2)"

    def test_syntax_error_returns_error(self):
        r = evaluate("((( unbalanced")
        assert r["result"] is None
        assert r["error"] is not None

    def test_no_result_expression(self):
        """An assignment statement returns None from asteval."""
        r = evaluate("x = 5")
        assert r["result"] is None
        assert r["error"] == "Expression produced no result"

    def test_empty_string(self):
        r = evaluate("")
        assert r["result"] is None
        assert r["error"] == "Expression produced no result"

    def test_parsed_field_echoes_input(self):
        expr = "roi(100, 0)"
        r = evaluate(expr)
        assert r["parsed"] == expr


# ---------------------------------------------------------------------------
# Division by zero normalisation
# ---------------------------------------------------------------------------

class TestDivisionByZeroNormalisation:
    def test_roi_zero_cost_normalised(self):
        """roi(100, 0) raises ZeroDivisionError; error text must be normalised."""
        r = evaluate("roi(100, 0)")
        assert r["result"] is None
        assert r["error"] == "Division by zero"

    def test_pmt_zero_nper_normalised(self):
        """pmt(0.05, 0, 1000) raises ZeroDivisionError."""
        r = evaluate("pmt(0.05, 0, 1000)")
        assert r["result"] is None
        assert r["error"] == "Division by zero"


# ---------------------------------------------------------------------------
# _extract_error helper
# ---------------------------------------------------------------------------

class TestExtractError:
    def test_extracts_message_part(self):
        """_extract_error should return the string in index [1] of the tuple."""
        class FakeHolder:
            def get_error(self):
                return ("ExceptionType", "something went wrong")
        assert _extract_error([FakeHolder()]) == "something went wrong"

    def test_fallback_on_missing_index(self):
        class FakeHolder:
            def get_error(self):
                return ("OnlyOneElement",)
        result = _extract_error([FakeHolder()])
        assert "OnlyOneElement" in result

    def test_zero_division_normalisation_via_message(self):
        """Any message containing 'ZeroDivisionError' is normalised."""
        class FakeHolder:
            def get_error(self):
                return (
                    "ZeroDivisionError",
                    "roi(100, 0)\nZeroDivisionError: cost must not be zero",
                )
        assert _extract_error([FakeHolder()]) == "Division by zero"


# ---------------------------------------------------------------------------
# Thread-safety smoke test
# ---------------------------------------------------------------------------

class TestThreadSafety:
    def test_concurrent_calls_produce_correct_results(self):
        """
        Spawn 20 threads each evaluating a different expression.
        All results must be correct — no cross-contamination from shared state.
        """
        errors = []
        results = {}
        lock = threading.Lock()

        def worker(idx):
            expr = f"roi({idx * 10}, {idx * 100 + 1})"
            expected = (idx * 10) / (idx * 100 + 1)
            r = evaluate(expr)
            with lock:
                if r["error"] is not None:
                    errors.append(f"Thread {idx}: unexpected error: {r['error']}")
                elif not math.isclose(r["result"], expected, rel_tol=1e-9):
                    errors.append(
                        f"Thread {idx}: expected {expected}, got {r['result']}"
                    )
                results[idx] = r["result"]

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(1, 21)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors, "\n".join(errors)
        assert len(results) == 20


# ---------------------------------------------------------------------------
# Variable injection via symtable (not string concatenation)
# ---------------------------------------------------------------------------

class TestVariableInjection:
    def test_single_variable_resolved(self):
        r = evaluate("x * 2", variables={"x": 5.0})
        assert r["error"] is None
        assert r["result"] == 10.0

    def test_multiple_variables_resolved(self):
        r = evaluate("a + b", variables={"a": 3.0, "b": 7.0})
        assert r["error"] is None
        assert r["result"] == 10.0

    def test_variable_used_in_financial_function(self):
        r = evaluate("pv(rate, nper, pmt_val)", variables={"rate": 0.05, "nper": 10.0, "pmt_val": -100.0})
        assert r["error"] is None
        assert r["result"] is not None

    def test_no_variables_kwarg_still_works(self):
        """Passing variables=None must not break existing call sites."""
        r = evaluate("1 + 1", variables=None)
        assert r["result"] == 2.0
        assert r["error"] is None

    def test_empty_variables_dict_still_works(self):
        r = evaluate("3 * 4", variables={})
        assert r["result"] == 12.0
        assert r["error"] is None

    def test_variables_do_not_leak_between_calls(self):
        """Each call gets a fresh interpreter — variables from one call must not
        bleed into a subsequent call."""
        r1 = evaluate("x", variables={"x": 42.0})
        r2 = evaluate("x")  # no variables — x should be undefined
        assert r1["result"] == 42.0
        assert r2["result"] is None
        assert r2["error"] is not None  # undefined name error


# ---------------------------------------------------------------------------
# DoS mitigation — bounds surfaced through evaluate()
# ---------------------------------------------------------------------------

class TestDoSMitigation:
    def test_npv_oversized_list_returns_error(self):
        """npv() with more than MAX_CASH_FLOWS entries must surface a ValueError."""
        # asteval evaluates [1.0] * 10001 inside the sandbox and passes the list to npv.
        expr = "npv(0.05, [1.0] * 10001)"
        r = evaluate(expr)
        assert r["result"] is None
        assert r["error"] is not None

    def test_pv_oversized_nper_returns_error(self):
        """pv() with nper > MAX_NPER must surface a ValueError."""
        expr = "pv(0.05, 100001, -100)"
        r = evaluate(expr)
        assert r["result"] is None
        assert r["error"] is not None
