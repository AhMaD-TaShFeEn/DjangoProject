from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from api.models import Order, Address, OrderLine


class TestOrdersEndpoints(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Order A: Maharashtra, T-shirt, Shipped
        cls.o1 = Order.objects.create(
            order_id="ORD-001",
            order_date=date(2022, 6, 10),
            sales_channel="Amazon.in",
            fulfilment="Merchant",
            ship_service_level="Standard",
            fulfilled_by=None,
            is_b2b=False,
        )
        Address.objects.create(
            order=cls.o1,
            city="Mumbai",
            state="MAHARASHTRA",
            postal_code="400001",
            country="IN",
        )
        OrderLine.objects.create(
            order=cls.o1,
            status="Shipped",
            courier_status="Delivered",
            category="T-shirt",
            size="M",
            sku="SKU-TS-01",
            qty=2,
            currency="INR",
            amount=Decimal("499.00"),
            promotion_ids_raw=None,
        )
        OrderLine.objects.create(
            order=cls.o1,
            status="Shipped",
            courier_status="Delivered",
            category="T-shirt",
            size="L",
            sku="SKU-TS-02",
            qty=1,
            currency="INR",
            amount=Decimal("599.00"),
            promotion_ids_raw=None,
        )

        # Order B: Delhi, Shoes, Cancelled
        cls.o2 = Order.objects.create(
            order_id="ORD-002",
            order_date=date(2022, 5, 20),
            sales_channel="Amazon.in",
            fulfilment="Amazon",
            ship_service_level="Expedited",
            fulfilled_by="AMAZON",
            is_b2b=True,
        )
        Address.objects.create(
            order=cls.o2,
            city="Delhi",
            state="DELHI",
            postal_code="110001",
            country="IN",
        )
        OrderLine.objects.create(
            order=cls.o2,
            status="Cancelled",
            courier_status="",
            category="Shoes",
            size="9",
            sku="SKU-SH-01",
            qty=1,
            currency="INR",
            amount=Decimal("1999.00"),
            promotion_ids_raw="PROMO1",
        )

    def setUp(self):
        self.client = APIClient()

    def test_order_detail_success(self):
        resp = self.client.get(f"/api/orders/{self.o1.order_id}/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertEqual(data["order_id"], "ORD-001")
        self.assertIn("address", data)
        self.assertIn("lines", data)
        self.assertIn("summary", data)

        self.assertEqual(data["address"]["state"], "MAHARASHTRA")
        self.assertEqual(len(data["lines"]), 2)
        self.assertEqual(data["summary"]["line_count"], 2)
        self.assertEqual(data["summary"]["total_qty"], 3)

    def test_order_detail_not_found(self):
        resp = self.client.get("/api/orders/ORD-DOES-NOT-EXIST/")
        self.assertEqual(resp.status_code, 404)

    def test_orders_search_basic(self):
        resp = self.client.get("/api/orders/?limit=10")
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertIn("count", payload)
        self.assertIn("results", payload)
        self.assertGreaterEqual(payload["count"], 2)

    def test_orders_search_filter_state_and_category(self):
        resp = self.client.get("/api/orders/?state=MAHARASHTRA&category=T-shirt&limit=10")
        self.assertEqual(resp.status_code, 200)
        results = resp.json()["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["order_id"], "ORD-001")

    def test_orders_search_min_amount_filter(self):
        # ORD-001 total amount = 499 + 599 = 1098
        resp = self.client.get("/api/orders/?min_amount=1100&limit=10")
        self.assertEqual(resp.status_code, 200)
        results = resp.json()["results"]
        # ORD-001 should be filtered out; ORD-002 has 1999
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["order_id"], "ORD-002")

    def test_orders_search_invalid_date(self):
        resp = self.client.get("/api/orders/?start=2022-99-99")
        self.assertEqual(resp.status_code, 400)

    def test_orders_search_start_after_end(self):
        resp = self.client.get("/api/orders/?start=2022-06-30&end=2022-06-01")
        self.assertEqual(resp.status_code, 400)

    def test_orders_search_invalid_limit(self):
        resp = self.client.get("/api/orders/?limit=9999")
        self.assertEqual(resp.status_code, 400)
