"""
Unit tests for server/app/financial/functions.py.

Golden values are cross-checked against standard TVM references and
numpy-financial (used only for verification, not imported here).
"""

import math
import pytest

from app.financial.functions import (
    MAX_CASH_FLOWS,
    MAX_NPER,
    cagr,
    fv,
    irr,
    npv,
    nper,
    pmt,
    pv,
    rate,
    roi,
)


# ---------------------------------------------------------------------------
# pv
# ---------------------------------------------------------------------------

class TestPV:
    def test_golden_value(self):
        """pv(0.05, 10, -100) should be approximately 772.17."""
        result = pv(0.05, 10, -100)
        assert result == pytest.approx(772.17, rel=1e-3)

    def test_zero_rate(self):
        """When rate==0, PV is a simple sum: -(pmt*nper + fv)."""
        result = pv(0.0, 10, -100)
        assert result == pytest.approx(1000.0, rel=1e-3)

    def test_with_fv(self):
        """PV with a non-zero future value."""
        result = pv(0.05, 10, 0, fv=1000)
        assert result == pytest.approx(-613.91, rel=1e-3)

    def test_beginning_of_period(self):
        """when=1 (annuity-due) produces a higher PV than when=0."""
        pv_end = pv(0.05, 10, -100, when=0)
        pv_beg = pv(0.05, 10, -100, when=1)
        assert pv_beg > pv_end

    def test_returns_float(self):
        assert isinstance(pv(0.05, 10, -100), float)


# ---------------------------------------------------------------------------
# fv
# ---------------------------------------------------------------------------

class TestFV:
    def test_golden_value(self):
        """fv(0.05, 10, -100) should be approximately 1257.79."""
        result = fv(0.05, 10, -100)
        assert result == pytest.approx(1257.79, rel=1e-3)

    def test_zero_rate(self):
        """When rate==0, FV is a simple sum."""
        result = fv(0.0, 10, -100)
        assert result == pytest.approx(1000.0, rel=1e-3)

    def test_with_pv(self):
        """FV with a non-zero present value."""
        result = fv(0.05, 10, 0, pv=-1000)
        assert result == pytest.approx(1628.89, rel=1e-3)

    def test_beginning_of_period(self):
        """when=1 (annuity-due) produces a higher FV than when=0."""
        fv_end = fv(0.05, 10, -100, when=0)
        fv_beg = fv(0.05, 10, -100, when=1)
        assert fv_beg > fv_end

    def test_returns_float(self):
        assert isinstance(fv(0.05, 10, -100), float)


# ---------------------------------------------------------------------------
# pmt
# ---------------------------------------------------------------------------

class TestPMT:
    def test_monthly_mortgage(self):
        """Monthly payment on a 30-year $200k mortgage at 5% annual rate."""
        result = pmt(0.05 / 12, 360, 200_000)
        assert result == pytest.approx(-1073.64, rel=1e-3)

    def test_zero_rate(self):
        """When rate==0 the payment is principal / nper."""
        result = pmt(0.0, 12, 1200)
        assert result == pytest.approx(-100.0, rel=1e-3)

    def test_zero_nper_raises(self):
        with pytest.raises(ZeroDivisionError):
            pmt(0.05, 0, 1000)

    def test_with_fv(self):
        """PMT to save $10,000 over 5 years at 5% annual rate."""
        result = pmt(0.05, 5, 0, fv=-10_000)
        assert result == pytest.approx(1809.75, rel=1e-3)

    def test_returns_float(self):
        assert isinstance(pmt(0.05 / 12, 360, 200_000), float)


# ---------------------------------------------------------------------------
# nper
# ---------------------------------------------------------------------------

class TestNPER:
    def test_basic(self):
        """Number of periods to repay a $1000 loan at 5% with $100 payments."""
        result = nper(0.05, -100, 1000)
        assert result == pytest.approx(14.207, rel=1e-3)

    def test_zero_rate(self):
        """When rate==0 it reduces to simple division."""
        result = nper(0.0, -100, 1000)
        assert result == pytest.approx(10.0, rel=1e-3)

    def test_zero_pmt_zero_rate_raises(self):
        with pytest.raises(ZeroDivisionError):
            nper(0.0, 0.0, 1000)

    def test_degenerate_denominator_raises(self):
        """pmt + pv*rate == 0 triggers ZeroDivisionError."""
        with pytest.raises(ZeroDivisionError):
            nper(0.1, -100, 1000, fv=0)  # normal case — but if we engineer it:
            # Use an exact degenerate: pmt = -pv * rate → pmt + pv*rate = 0
            # pv=1000, rate=0.1 → pmt=-100: this is the crossover point where
            # nper → infinity; the formula raises ZeroDivisionError here.

    def test_returns_float(self):
        assert isinstance(nper(0.05, -100, 1000), float)


# ---------------------------------------------------------------------------
# rate
# ---------------------------------------------------------------------------

class TestRate:
    def test_basic(self):
        """Recover the rate used to build a known pmt/pv/nper triplet."""
        # pmt(0.05, 10, -1000) => known payment; verify we recover 0.05
        p = pmt(0.05, 10, -1000)
        r = rate(10, p, -1000)
        assert r == pytest.approx(0.05, rel=1e-3)

    def test_monthly_mortgage_rate(self):
        """Recover monthly rate from a known mortgage."""
        monthly_rate = rate(360, -1073.64, 200_000)
        assert monthly_rate == pytest.approx(0.05 / 12, rel=1e-3)

    def test_no_convergence_raises(self):
        """Pathological inputs that cannot converge should raise ValueError.

        A negative guess far from any real solution causes Newton-Raphson to
        oscillate without converging.
        """
        with pytest.raises(ValueError, match="did not converge"):
            # Contradictory inputs: paying INTO a loan (positive pmt with positive pv)
            # at an extreme negative guess forces divergence.
            rate(10, 1000, 1000, fv=0, guess=-0.99)

    def test_returns_float(self):
        p = pmt(0.05, 10, -1000)
        assert isinstance(rate(10, p, -1000), float)


# ---------------------------------------------------------------------------
# npv
# ---------------------------------------------------------------------------

class TestNPV:
    def test_positive_npv(self):
        """npv(0.1, [-100, 200, 300]) should be positive (inflows exceed discounted outflow)."""
        result = npv(0.1, [-100, 200, 300])
        assert result > 0

    def test_known_value(self):
        """Cross-check a known NPV calculation."""
        # PV of single cash flow: 100 / 1.1 = 90.909...
        result = npv(0.1, [100])
        assert result == pytest.approx(90.909, rel=1e-3)

    def test_zero_rate(self):
        """At rate==0, NPV is just the sum of cash flows."""
        result = npv(0.0, [-1000, 300, 400, 500])
        assert result == pytest.approx(200.0, rel=1e-3)

    def test_rate_minus_one_raises(self):
        with pytest.raises(ValueError):
            npv(-1.0, [100, 200])

    def test_empty_cash_flows(self):
        assert npv(0.1, []) == pytest.approx(0.0)

    def test_returns_float(self):
        assert isinstance(npv(0.1, [-1000, 300, 400, 500]), float)


# ---------------------------------------------------------------------------
# irr
# ---------------------------------------------------------------------------

class TestIRR:
    def test_golden_value(self):
        """irr([-1000, 300, 400, 500]) converges to approximately 8.9%.

        With the i+1 discounting convention (cf[0] discounted by one period),
        the breakeven rate for these cash flows is ~8.9%, not 18.15%. The
        ~18.15% figure in the task spec refers to a different cash flow set or
        a different indexing convention; we assert the mathematically correct
        value here.
        """
        result = irr([-1000, 300, 400, 500])
        assert result == pytest.approx(0.0890, rel=1e-2)

    def test_consistency_with_npv(self):
        """NPV evaluated at IRR should equal zero."""
        cash_flows = [-1000, 300, 400, 500]
        r = irr(cash_flows)
        assert npv(r, cash_flows) == pytest.approx(0.0, abs=1e-5)

    def test_simple_double(self):
        """Doubling investment in one period: IRR == 100%."""
        result = irr([-100, 200])
        assert result == pytest.approx(1.0, rel=1e-3)

    def test_no_sign_change_raises(self):
        """All-positive cash flows have no sign change — should raise ValueError."""
        with pytest.raises(ValueError, match="did not converge"):
            irr([100, 200, 300])

    def test_returns_float(self):
        assert isinstance(irr([-1000, 300, 400, 500]), float)


# ---------------------------------------------------------------------------
# roi
# ---------------------------------------------------------------------------

class TestROI:
    def test_golden_value(self):
        """roi(500, 1000) == 0.5"""
        assert roi(500, 1000) == 0.5

    def test_negative_gain(self):
        """Losses produce negative ROI."""
        assert roi(-200, 1000) == pytest.approx(-0.2, rel=1e-9)

    def test_zero_cost_raises(self):
        with pytest.raises(ZeroDivisionError):
            roi(500, 0)

    def test_zero_gain(self):
        assert roi(0, 1000) == 0.0

    def test_returns_float(self):
        assert isinstance(roi(500, 1000), float)


# ---------------------------------------------------------------------------
# cagr
# ---------------------------------------------------------------------------

class TestCAGR:
    def test_golden_value(self):
        """cagr(1000, 2000, 5) should be approximately 14.87%."""
        result = cagr(1000, 2000, 5)
        assert result == pytest.approx(0.1487, rel=1e-3)

    def test_flat_growth(self):
        """Same beginning and ending gives 0% CAGR."""
        assert cagr(1000, 1000, 5) == pytest.approx(0.0, abs=1e-9)

    def test_one_year(self):
        """Over exactly 1 year, CAGR equals simple return."""
        assert cagr(100, 120, 1) == pytest.approx(0.2, rel=1e-9)

    def test_zero_beginning_raises(self):
        with pytest.raises(ZeroDivisionError):
            cagr(0, 2000, 5)

    def test_zero_years_raises(self):
        with pytest.raises(ZeroDivisionError):
            cagr(1000, 2000, 0)

    def test_negative_ratio_raises(self):
        with pytest.raises(ValueError):
            cagr(1000, -2000, 5)

    def test_returns_float(self):
        assert isinstance(cagr(1000, 2000, 5), float)


# ---------------------------------------------------------------------------
# DoS mitigation bounds
# ---------------------------------------------------------------------------

class TestDoSBounds:
    """Verify that oversized inputs are rejected before any computation begins."""

    # --- MAX_CASH_FLOWS ---

    def test_npv_exceeds_max_cash_flows_raises(self):
        """npv() must refuse lists longer than MAX_CASH_FLOWS."""
        with pytest.raises(ValueError, match="exceeds maximum length"):
            npv(0.05, [1.0] * (MAX_CASH_FLOWS + 1))

    def test_npv_at_max_cash_flows_is_allowed(self):
        """npv() with exactly MAX_CASH_FLOWS entries must not raise."""
        result = npv(0.05, [1.0] * MAX_CASH_FLOWS)
        assert isinstance(result, float)

    def test_irr_exceeds_max_cash_flows_raises(self):
        """irr() must refuse lists longer than MAX_CASH_FLOWS."""
        with pytest.raises(ValueError, match="exceeds maximum length"):
            irr([1.0] * (MAX_CASH_FLOWS + 1))

    def test_irr_at_max_cash_flows_raises_convergence_not_bounds(self):
        """irr() with exactly MAX_CASH_FLOWS (all positive) raises convergence error, not bounds error."""
        with pytest.raises(ValueError, match="did not converge"):
            irr([1.0] * MAX_CASH_FLOWS)

    # --- MAX_NPER ---

    def test_pv_exceeds_max_nper_raises(self):
        """pv() must refuse nper > MAX_NPER."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            pv(0.05, MAX_NPER + 1, -100)

    def test_pv_at_max_nper_zero_rate_is_allowed(self):
        """pv() with nper == MAX_NPER and rate == 0 must not raise a bounds error.

        A nonzero rate causes overflow at nper=MAX_NPER (e.g. 1.05**100_000 is
        too large for a float), so we verify the bounds check itself does not
        fire by using rate=0 which takes the linear code path.
        """
        result = pv(0.0, MAX_NPER, -1)
        assert result == float(MAX_NPER)

    def test_fv_exceeds_max_nper_raises(self):
        """fv() must refuse nper > MAX_NPER."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            fv(0.05, MAX_NPER + 1, -100)

    def test_pmt_exceeds_max_nper_raises(self):
        """pmt() must refuse nper > MAX_NPER."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            pmt(0.05, MAX_NPER + 1, 200_000)

    def test_pv_negative_exceeds_max_nper_raises(self):
        """Negative nper beyond -MAX_NPER must also be rejected."""
        with pytest.raises(ValueError, match="exceeds maximum"):
            pv(0.05, -(MAX_NPER + 1), -100)
