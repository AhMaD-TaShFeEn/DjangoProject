from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from api.models import Order, Address, OrderLine


class TestAnalyticsEndpoints(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Maharashtra: 2 lines, 1 cancelled
        o1 = Order.objects.create(
            order_id="ORD-A1",
            order_date=date(2022, 6, 10),
            sales_channel="Amazon.in",
            fulfilment="Merchant",
            ship_service_level="Standard",
            fulfilled_by=None,
            is_b2b=False,
        )
        Address.objects.create(order=o1, city="Mumbai", state="MAHARASHTRA", postal_code="400001", country="IN")
        OrderLine.objects.create(order=o1, status="Shipped", category="T-shirt", qty=2, amount=Decimal("500.00"))
        OrderLine.objects.create(order=o1, status="Cancelled", category="T-shirt", qty=1, amount=Decimal("250.00"))

        # Delhi: 1 line, returned-like
        o2 = Order.objects.create(
            order_id="ORD-A2",
            order_date=date(2022, 5, 20),
            sales_channel="Amazon.in",
            fulfilment="Amazon",
            ship_service_level="Expedited",
            fulfilled_by="AMAZON",
            is_b2b=True,
        )
        Address.objects.create(order=o2, city="Delhi", state="DELHI", postal_code="110001", country="IN")
        OrderLine.objects.create(order=o2, status="Returned to Seller", category="Shoes", qty=1, amount=Decimal("2000.00"))

    def setUp(self):
        self.client = APIClient()

    def test_revenue_by_category_top(self):
        resp = self.client.get("/api/analytics/revenue-by-category/?top=10")
        self.assertEqual(resp.status_code, 200)
        rows = resp.json()["rows"]
        self.assertTrue(len(rows) >= 2)

        # Shoes total should be 2000, T-shirt total should be 750 -> Shoes should come first
        self.assertEqual(rows[0]["category"], "Shoes")

    def test_revenue_by_category_state_filter(self):
        resp = self.client.get("/api/analytics/revenue-by-category/?state=MAHARASHTRA&top=10")
        self.assertEqual(resp.status_code, 200)
        rows = resp.json()["rows"]
        # Only T-shirt should appear for Maharashtra
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category"], "T-shirt")

    def test_cancellation_rate_by_state(self):
        resp = self.client.get("/api/analytics/cancellation-rate-by-state/?top=10")
        self.assertEqual(resp.status_code, 200)
        rows = resp.json()["rows"]
        # Should include at least Maharashtra and Delhi
        states = {r["state"] for r in rows}
        self.assertIn("MAHARASHTRA", states)
        self.assertIn("DELHI", states)

        mh = [r for r in rows if r["state"] == "MAHARASHTRA"][0]
        # Maharashtra total_lines = 2, cancelled_lines = 1
        self.assertEqual(mh["total_lines"], 2)
        self.assertEqual(mh["cancelled_lines"], 1)
        self.assertAlmostEqual(mh["cancel_rate"], 0.5, places=6)

    def test_analytics_invalid_top(self):
        resp = self.client.get("/api/analytics/revenue-by-category/?top=9999")
        self.assertEqual(resp.status_code, 400)

    def test_analytics_invalid_date(self):
        resp = self.client.get("/api/analytics/cancellation-rate-by-state/?start=2022-99-99")
        self.assertEqual(resp.status_code, 400)
