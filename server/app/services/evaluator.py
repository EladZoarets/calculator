"""
Evaluator service — wraps asteval's Interpreter to safely evaluate
financial expressions using the functions defined in app.financial.functions.

A fresh Interpreter instance is created for every evaluate() call to prevent
state pollution between requests (the interpreter is not thread-safe when
reused across calls).

DoS mitigations
----------------
1. ``max_time=5.0`` on the Interpreter raises an exception if a single
   expression pegs the CPU for more than 5 seconds inside asteval.
2. The entire evaluation is submitted to a bounded ThreadPoolExecutor and
   waited on with a 5-second timeout (belt-and-suspenders: catches cases
   where asteval's internal timer misses an edge case such as a giant integer
   exponentiation happening before the first AST node is visited).

Notes on asteval error handling
--------------------------------
asteval exposes two error attributes:
- ``interp.error``     : list of ExceptionHolder objects (structured, has get_error())
- ``interp.error_msg`` : a joined string representation (not structured)

We check ``interp.error`` (non-empty list) to detect errors and pass the list
to ``_extract_error`` which calls ``get_error()`` on the first holder.
"""

import concurrent.futures
from typing import Optional

from asteval import Interpreter

from app.financial.functions import cagr, fv, irr, npv, nper, pmt, pv, rate, roi

# All financial functions registered under both uppercase and lowercase aliases.
_FINANCIAL_FUNCTIONS = {
    "pv": pv,
    "fv": fv,
    "pmt": pmt,
    "nper": nper,
    "rate": rate,
    "npv": npv,
    "irr": irr,
    "roi": roi,
    "cagr": cagr,
}

# Belt-and-suspenders: a small thread pool used to enforce a wall-clock timeout
# on every evaluate() call, independent of asteval's own max_time mechanism.
_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=4)
EVAL_TIMEOUT = 5.0  # seconds


def _extract_error(error_list) -> str:
    """
    Extract a human-readable error string from an asteval error list.

    Each element is an asteval ``ExceptionHolder``; ``get_error()`` returns a
    2-tuple ``(exception_type_name, message_string)``.

    Attempts ``error_list[0].get_error()[1]`` (the message part of the tuple)
    and falls back to ``str(error_list[0].get_error())``.  Any text that
    contains "ZeroDivisionError" is normalised to "Division by zero".
    """
    try:
        message = error_list[0].get_error()[1]
    except (IndexError, TypeError):
        message = str(error_list[0].get_error())

    if "ZeroDivisionError" in str(message):
        return "Division by zero"

    return str(message)


def _do_evaluate(expression: str, variables: Optional[dict[str, float]] = None, original: Optional[str] = None) -> dict:
    """
    Inner evaluation logic executed inside the thread pool.

    Parameters
    ----------
    expression : str
        The expression to evaluate.
    variables : dict | None
        Optional mapping of variable names to float values injected into the
        interpreter's symbol table before evaluation.

    Returns
    -------
    dict with keys:  result, error, parsed
    """
    interp = Interpreter(no_print=True, max_time=5.0)

    for name, func in _FINANCIAL_FUNCTIONS.items():
        interp.symtable[name.lower()] = func
        interp.symtable[name.upper()] = func

    # Inject user variables directly — no string concatenation.
    if variables:
        for k, v in variables.items():
            interp.symtable[k] = v

    # Translate ^ to ** so users can write 5^2 instead of 5**2.
    # Financial expressions never contain string literals, so a plain replace is safe.
    display_expr = original or expression
    expression = expression.replace("^", "**")

    result = interp(expression)

    if interp.error:
        return {
            "result": None,
            "error": _extract_error(interp.error),
            "parsed": display_expr,
        }

    if result is None:
        return {
            "result": None,
            "error": "Expression produced no result",
            "parsed": display_expr,
        }

    return {"result": float(result), "error": None, "parsed": display_expr}


def evaluate(expression: str, variables: Optional[dict[str, float]] = None) -> dict:
    """
    Evaluate a financial expression string and return a result dict.

    The call is dispatched to a ThreadPoolExecutor and capped at EVAL_TIMEOUT
    seconds of wall-clock time.  asteval's own ``max_time`` parameter provides
    a second, independent CPU-time guard inside the worker thread.

    Parameters
    ----------
    expression : str
        The expression to evaluate, e.g. ``"PV(0.05, 10, -1000)"``.
    variables : Optional[dict[str, float]]
        Optional named variable bindings injected directly into the
        interpreter's symtable — no string concatenation is used, so
        malicious key names cannot escape the sandbox.

    Returns
    -------
    dict with keys:
        result  : float | None
        error   : str | None
        parsed  : str   (the original expression, echoed back)
    """
    future = _EXECUTOR.submit(_do_evaluate, expression, variables, expression)
    try:
        return future.result(timeout=EVAL_TIMEOUT)
    except concurrent.futures.TimeoutError:
        return {
            "result": None,
            "error": "Evaluation timed out — expression too complex",
            "parsed": expression,
        }
    except Exception as e:  # noqa: BLE001
        return {"result": None, "error": str(e), "parsed": expression}
