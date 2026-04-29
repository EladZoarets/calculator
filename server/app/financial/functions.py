"""
Core financial functions library.

All functions are pure Python (stdlib only). Time-value-of-money (TVM) formulas
follow the standard sign convention: cash outflows are negative, inflows positive.
The `when` parameter selects end-of-period (0) or beginning-of-period (1) payments.

DoS mitigations
----------------
- ``MAX_CASH_FLOWS``: maximum list length accepted by ``npv`` and ``irr`` to
  prevent O(n) iteration over adversarially large lists (e.g. [1]*10_000_000).
- ``MAX_NPER``: cap on the ``nper`` argument accepted by ``pv``, ``fv``,
  ``pmt``, and ``nper`` to prevent ``(1+rate)**nper`` from producing arbitrarily
  large integers that peg the CPU (e.g. ``2**10_000_000``).
"""

import math

# Maximum number of cash-flow entries accepted by npv() and irr().
MAX_CASH_FLOWS = 10_000

# Maximum absolute value of nper accepted by pv(), fv(), pmt(), and nper().
MAX_NPER = 100_000


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _check_nper(nper_val) -> None:
    """Raise ValueError if |nper_val| exceeds MAX_NPER.

    Prevents ``(1 + rate) ** nper`` from generating arbitrarily large integers
    that would peg the CPU (e.g. ``2 ** 10_000_000``).
    """
    if abs(nper_val) > MAX_NPER:
        raise ValueError(
            f"nper {nper_val} exceeds maximum of {MAX_NPER}"
        )


def _annuity_factor(rate: float, nper: int, when: int) -> float:
    """Return (factor - 1) / rate, adjusted for beginning-of-period if when=1."""
    factor = (1 + rate) ** nper
    base = (factor - 1) / rate
    if when == 1:
        base *= (1 + rate)
    return base, factor


# ---------------------------------------------------------------------------
# Present Value
# ---------------------------------------------------------------------------

def pv(rate: float, nper: int, pmt: float, fv: float = 0, when: int = 0) -> float:
    """
    Present Value.

    Returns the current value of a stream of equal payments (pmt) and a lump-sum
    future value (fv) discounted at the given periodic interest rate.

    Parameters
    ----------
    rate : periodic interest rate
    nper : total number of payment periods
    pmt  : payment per period (negative = cash outflow)
    fv   : future value (default 0)
    when : 0 = end of period (default), 1 = beginning of period
    """
    _check_nper(nper)
    if rate == 0:
        return -(pmt * nper + fv)
    annuity, factor = _annuity_factor(rate, nper, when)
    return -(pmt * annuity + fv) / factor


# ---------------------------------------------------------------------------
# Future Value
# ---------------------------------------------------------------------------

def fv(rate: float, nper: int, pmt: float, pv: float = 0, when: int = 0) -> float:
    """
    Future Value.

    Returns the value at the end of nper periods given a stream of equal payments
    and an initial present value.

    Parameters
    ----------
    rate : periodic interest rate
    nper : total number of payment periods
    pmt  : payment per period (negative = cash outflow)
    pv   : present value (default 0)
    when : 0 = end of period (default), 1 = beginning of period
    """
    _check_nper(nper)
    if rate == 0:
        return -(pmt * nper + pv)
    annuity, factor = _annuity_factor(rate, nper, when)
    return -(pv * factor + pmt * annuity)


# ---------------------------------------------------------------------------
# Payment per Period
# ---------------------------------------------------------------------------

def pmt(rate: float, nper: int, pv: float, fv: float = 0, when: int = 0) -> float:
    """
    Payment per Period.

    Computes the fixed periodic payment required to fully amortise a loan
    (present value pv) over nper periods at the given rate with a remaining
    balloon payment fv.

    Parameters
    ----------
    rate : periodic interest rate
    nper : total number of payment periods
    pv   : present value / loan principal
    fv   : future value (balloon, default 0)
    when : 0 = end of period (default), 1 = beginning of period

    Raises
    ------
    ZeroDivisionError : when rate != 0 and nper == 0
    ValueError        : when nper == 0 and rate == 0
    """
    _check_nper(nper)
    if nper == 0:
        raise ZeroDivisionError("nper must not be zero")
    if rate == 0:
        return -(pv + fv) / nper
    annuity, factor = _annuity_factor(rate, nper, when)
    return -rate * (pv * factor + fv) / (factor - 1)


# ---------------------------------------------------------------------------
# Number of Periods
# ---------------------------------------------------------------------------

def nper(rate: float, pmt: float, pv: float, fv: float = 0, when: int = 0) -> float:
    """
    Number of Periods.

    Solves TVM for nper given rate, pmt, pv, and fv.

    Parameters
    ----------
    rate : periodic interest rate
    pmt  : payment per period
    pv   : present value
    fv   : future value (default 0)
    when : 0 = end of period (default), 1 = beginning of period

    Raises
    ------
    ZeroDivisionError : if pmt == 0 and rate == 0
    ValueError        : if the logarithm argument is non-positive
    """
    if rate == 0:
        if pmt == 0:
            raise ZeroDivisionError("pmt must not be zero when rate is zero")
        return -(pv + fv) / pmt

    # Adjust pmt for beginning-of-period
    pmt_adj = pmt * (1 + rate * when)

    numerator = pmt_adj - fv * rate
    denominator = pmt_adj + pv * rate

    if denominator == 0:
        raise ZeroDivisionError("Degenerate case: pmt + pv*rate == 0")

    ratio = numerator / denominator
    if ratio <= 0:
        raise ValueError(
            f"Cannot compute nper: logarithm argument {ratio} is non-positive. "
            "Check the sign/magnitude of pmt relative to pv and fv."
        )

    return math.log(ratio) / math.log(1 + rate)


# ---------------------------------------------------------------------------
# Interest Rate per Period
# ---------------------------------------------------------------------------

def rate(
    nper: int,
    pmt: float,
    pv: float,
    fv: float = 0,
    when: int = 0,
    guess: float = 0.1,
) -> float:
    """
    Interest Rate per Period.

    Uses Newton-Raphson iteration to solve the TVM equation for the periodic
    interest rate.

    Parameters
    ----------
    nper  : total number of payment periods
    pmt   : payment per period
    pv    : present value
    fv    : future value (default 0)
    when  : 0 = end of period (default), 1 = beginning of period
    guess : initial guess for the rate (default 0.10)

    Raises
    ------
    ValueError : if no convergence within 1000 iterations
    """
    MAX_ITER = 1000
    TOL = 1e-7

    r = guess
    for _ in range(MAX_ITER):
        factor = (1 + r) ** nper
        d_factor = nper * (1 + r) ** (nper - 1)

        if when == 1:
            pmt_factor = pmt * (1 + r) * (factor - 1) / r
            d_pmt_factor = pmt * (
                (factor - 1) / r
                + (1 + r) * (d_factor * r - (factor - 1)) / (r ** 2)
            )
        else:
            pmt_factor = pmt * (factor - 1) / r
            d_pmt_factor = pmt * (d_factor * r - (factor - 1)) / (r ** 2)

        f = pv * factor + pmt_factor + fv
        df = pv * d_factor + d_pmt_factor

        if df == 0:
            break

        r_new = r - f / df
        if abs(r_new - r) < TOL:
            return r_new
        r = r_new

    raise ValueError(
        f"rate() did not converge after {MAX_ITER} iterations. "
        "Try a different initial guess."
    )


# ---------------------------------------------------------------------------
# Net Present Value
# ---------------------------------------------------------------------------

def npv(rate: float, cash_flows: list) -> float:
    """
    Net Present Value.

    Discounts each cash flow at the given rate: sum(cf[i] / (1+rate)^(i+1))
    for i in range(len(cash_flows)).

    Parameters
    ----------
    rate       : discount rate per period
    cash_flows : list of cash flows (index 0 = first future period)

    Raises
    ------
    ValueError : if rate == -1 (division by zero in discount factor)
    """
    if len(cash_flows) > MAX_CASH_FLOWS:
        raise ValueError(
            f"cash_flows list exceeds maximum length of {MAX_CASH_FLOWS}"
        )
    if rate == -1:
        raise ValueError("rate must not equal -1 (division by zero)")
    total = 0.0
    for i, cf in enumerate(cash_flows):
        total += cf / (1 + rate) ** (i + 1)
    return total


# ---------------------------------------------------------------------------
# Internal Rate of Return
# ---------------------------------------------------------------------------

def irr(cash_flows: list) -> float:
    """
    Internal Rate of Return.

    Finds the discount rate that makes NPV == 0 using Newton-Raphson iteration.

    Parameters
    ----------
    cash_flows : list of cash flows; must contain at least one sign change to
                 guarantee convergence.

    Raises
    ------
    ValueError : if no convergence within 1000 iterations
    """
    if len(cash_flows) > MAX_CASH_FLOWS:
        raise ValueError(
            f"cash_flows list exceeds maximum length of {MAX_CASH_FLOWS}"
        )

    MAX_ITER = 1000
    TOL = 1e-7

    # Initial guess: 10% or derived from first two cash flows
    r = 0.1

    for _ in range(MAX_ITER):
        try:
            npv_val = 0.0
            d_npv = 0.0
            for i, cf in enumerate(cash_flows):
                t = i + 1
                denom = (1 + r) ** t
                npv_val += cf / denom
                d_npv -= t * cf / ((1 + r) ** (t + 1))
        except (OverflowError, ZeroDivisionError):
            raise ValueError(
                f"irr() did not converge after {MAX_ITER} iterations. "
                "Ensure cash flows contain at least one sign change."
            )

        if d_npv == 0:
            break

        r_new = r - npv_val / d_npv
        if abs(r_new - r) < TOL:
            return r_new
        r = r_new

    raise ValueError(
        f"irr() did not converge after {MAX_ITER} iterations. "
        "Ensure cash flows contain at least one sign change."
    )


# ---------------------------------------------------------------------------
# Return on Investment
# ---------------------------------------------------------------------------

def roi(net_gain: float, cost: float) -> float:
    """
    Return on Investment.

    Computes net_gain / cost.

    Parameters
    ----------
    net_gain : profit or loss (can be negative)
    cost     : total cost / initial investment

    Raises
    ------
    ZeroDivisionError : if cost == 0
    """
    if cost == 0:
        raise ZeroDivisionError("cost must not be zero")
    return net_gain / cost


# ---------------------------------------------------------------------------
# Compound Annual Growth Rate
# ---------------------------------------------------------------------------

def cagr(beginning: float, ending: float, years: float) -> float:
    """
    Compound Annual Growth Rate.

    Computes (ending / beginning) ^ (1 / years) - 1.

    Parameters
    ----------
    beginning : starting value
    ending    : ending value
    years     : number of years

    Raises
    ------
    ZeroDivisionError : if beginning == 0 or years == 0
    ValueError        : if ending / beginning is negative (complex result)
    """
    if beginning == 0:
        raise ZeroDivisionError("beginning value must not be zero")
    if years == 0:
        raise ZeroDivisionError("years must not be zero")
    ratio = ending / beginning
    if ratio < 0:
        raise ValueError("ending / beginning must be non-negative for CAGR")
    return ratio ** (1 / years) - 1
