"""Integration tests for the /convert and /evaluate router endpoints.

The routers are not mounted in app.main, so we create a minimal FastAPI app
here to host them. This exercises every line in app/routers/convert.py and
app/routers/evaluate.py through the HTTP layer.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers.convert import router as convert_router
from app.routers.evaluate import router as evaluate_router


@pytest.fixture(scope="module")
def client() -> TestClient:
    """Spin up a test app that mounts both routers."""
    app = FastAPI()
    app.include_router(convert_router)
    app.include_router(evaluate_router)
    return TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# /convert endpoint
# ---------------------------------------------------------------------------

class TestConvertEndpoint:
    def test_successful_conversion_returns_200(self, client):
        resp = client.post(
            "/convert",
            json={"value": 100.0, "from_unit": "percent", "to_unit": "decimal", "category": "rate"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert pytest.approx(body["result"], rel=1e-6) == 1.0
        assert body["factor"] == 0.01

    def test_currency_conversion_returns_200(self, client):
        resp = client.post(
            "/convert",
            json={"value": 100.0, "from_unit": "USD", "to_unit": "EUR", "category": "currency"},
        )
        assert resp.status_code == 200
        assert resp.json()["factor"] == 0.92

    def test_time_conversion_returns_200(self, client):
        resp = client.post(
            "/convert",
            json={"value": 365.0, "from_unit": "days", "to_unit": "years", "category": "time"},
        )
        assert resp.status_code == 200
        assert resp.json()["result"] is not None

    def test_identity_conversion_returns_factor_one(self, client):
        resp = client.post(
            "/convert",
            json={"value": 42.0, "from_unit": "USD", "to_unit": "USD", "category": "currency"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["result"] == 42.0
        assert body["factor"] == 1.0

    def test_unknown_category_returns_422(self, client):
        resp = client.post(
            "/convert",
            json={"value": 1.0, "from_unit": "a", "to_unit": "b", "category": "bogus"},
        )
        assert resp.status_code == 422

    def test_unknown_from_unit_returns_422(self, client):
        resp = client.post(
            "/convert",
            json={"value": 1.0, "from_unit": "UNKNOWN", "to_unit": "USD", "category": "currency"},
        )
        assert resp.status_code == 422

    def test_unknown_to_unit_returns_422(self, client):
        resp = client.post(
            "/convert",
            json={"value": 1.0, "from_unit": "USD", "to_unit": "UNKNOWN", "category": "currency"},
        )
        assert resp.status_code == 422

    def test_missing_body_returns_422(self, client):
        resp = client.post("/convert", json={})
        assert resp.status_code == 422

    def test_invalid_category_field_returns_422(self, client):
        """ConvertRequest schema rejects unknown category literals."""
        resp = client.post(
            "/convert",
            json={"value": 1.0, "from_unit": "USD", "to_unit": "EUR", "category": "distance"},
        )
        assert resp.status_code == 422

    def test_response_has_result_and_factor_keys(self, client):
        resp = client.post(
            "/convert",
            json={"value": 1.0, "from_unit": "bps", "to_unit": "decimal", "category": "rate"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "result" in body
        assert "factor" in body


# ---------------------------------------------------------------------------
# /evaluate endpoint
# ---------------------------------------------------------------------------

class TestEvaluateEndpoint:
    def test_simple_arithmetic_returns_200(self, client):
        resp = client.post(
            "/evaluate",
            json={"expression": "1 + 2"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["result"] == 3.0
        assert body["error"] is None
        assert body["parsed"] == "1 + 2"

    def test_financial_function_pv(self, client):
        resp = client.post(
            "/evaluate",
            json={"expression": "pv(0.05, 10, -100)"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["error"] is None
        assert body["result"] is not None

    def test_expression_with_variables(self, client):
        """Variables dict should be injected as assignments before the expression."""
        resp = client.post(
            "/evaluate",
            json={"expression": "x * 2", "variables": {"x": 5}},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["error"] is None
        assert body["result"] == 10.0

    def test_expression_with_multiple_variables(self, client):
        resp = client.post(
            "/evaluate",
            json={"expression": "a + b", "variables": {"a": 3, "b": 7}},
        )
        assert resp.status_code == 200
        assert resp.json()["result"] == 10.0

    def test_invalid_expression_returns_200_with_error(self, client):
        """Evaluate always returns HTTP 200; errors are in the body."""
        resp = client.post(
            "/evaluate",
            json={"expression": "undefined_fn(1, 2)"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["result"] is None
        assert body["error"] is not None

    def test_no_variables_field_is_optional(self, client):
        resp = client.post(
            "/evaluate",
            json={"expression": "3 * 4"},
        )
        assert resp.status_code == 200
        assert resp.json()["result"] == 12.0

    def test_missing_expression_returns_422(self, client):
        resp = client.post("/evaluate", json={})
        assert resp.status_code == 422

    def test_parsed_field_echoes_expression(self, client):
        expr = "roi(100, 200)"
        resp = client.post("/evaluate", json={"expression": expr})
        assert resp.status_code == 200
        assert resp.json()["parsed"] == expr

    def test_division_by_zero_normalised(self, client):
        resp = client.post(
            "/evaluate",
            json={"expression": "roi(100, 0)"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["result"] is None
        assert body["error"] == "Division by zero"
