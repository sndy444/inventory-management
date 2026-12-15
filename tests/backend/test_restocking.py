"""
Tests for restocking order API endpoints.
"""
import pytest


class TestRestockingEndpoints:
    """Test suite for restocking-related endpoints."""

    def _forecasts(self, client):
        return {f["item_sku"]: f for f in client.get("/api/demand").json()}

    def test_demand_includes_pricing_fields(self, client):
        """Test that demand forecasts expose unit cost and lead time."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert isinstance(forecast["unit_cost"], (int, float))
            assert isinstance(forecast["lead_time_days"], int)
            assert forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] > 0

    def test_create_restocking_order(self, client):
        """Test submitting an order uses server-side prices and the longest lead time."""
        forecasts = self._forecasts(client)
        skus = list(forecasts)[:2]
        items = [{"sku": s, "quantity": 5} for s in skus]
        expected_total = sum(5 * forecasts[s]["unit_cost"] for s in skus)
        expected_lead = max(forecasts[s]["lead_time_days"] for s in skus)

        response = client.post(
            "/api/restocking-orders", json={"items": items, "budget": expected_total + 100}
        )
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert abs(order["total_cost"] - expected_total) < 0.01
        assert order["lead_time_days"] == expected_lead
        assert "T" in order["submitted_date"]
        assert "T" in order["expected_delivery"]

    def test_create_order_over_budget(self, client):
        """Test that an order exceeding the budget is rejected."""
        sku = next(iter(self._forecasts(client)))
        response = client.post(
            "/api/restocking-orders", json={"items": [{"sku": sku, "quantity": 1000}], "budget": 1}
        )
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_create_order_empty_items(self, client):
        """Test that an order with no items is rejected."""
        response = client.post("/api/restocking-orders", json={"items": [], "budget": 1000})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_order_invalid_quantity(self, client):
        """Test that non-positive quantities are rejected."""
        sku = next(iter(self._forecasts(client)))
        response = client.post(
            "/api/restocking-orders", json={"items": [{"sku": sku, "quantity": 0}], "budget": 1000}
        )
        assert response.status_code == 400

    def test_create_order_unknown_sku(self, client):
        """Test that SKUs outside the demand forecast are rejected."""
        response = client.post(
            "/api/restocking-orders",
            json={"items": [{"sku": "NOPE-000", "quantity": 1}], "budget": 1000},
        )
        assert response.status_code == 400

    def test_get_restocking_orders_newest_first(self, client):
        """Test that submitted orders are listed, newest first."""
        sku = next(iter(self._forecasts(client)))
        body = {"items": [{"sku": sku, "quantity": 1}], "budget": 100000}
        first = client.post("/api/restocking-orders", json=body).json()
        second = client.post("/api/restocking-orders", json=body).json()

        response = client.get("/api/restocking-orders")
        assert response.status_code == 200

        ids = [o["id"] for o in response.json()]
        assert ids.index(second["id"]) < ids.index(first["id"])
