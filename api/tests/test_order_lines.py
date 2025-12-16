from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from api.models import Order, Address, OrderLine


class TestOrderLinesEndpoints(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.o1 = Order.objects.create(
            order_id="ORD-POST-001",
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
        cls.line = OrderLine.objects.create(
            order=cls.o1,
            status="Shipped",
            courier_status="Delivered",
            category="T-shirt",
            size="M",
            sku="SKU-X",
            qty=1,
            currency="INR",
            amount=Decimal("499.00"),
            promotion_ids_raw=None,
        )

    def setUp(self):
        self.client = APIClient()

    def test_post_create_order_line_creates_line(self):
        payload = {
            "order_id": "ORD-NEW-001",
            "order_date": "2022-06-10",
            "sales_channel": "Amazon.in",
            "fulfilment": "Merchant",
            "ship_service_level": "Standard",
            "fulfilled_by": "",
            "is_b2b": False,
            "address": {
                "city": "Delhi",
                "state": "DELHI",
                "postal_code": "110001",
                "country": "IN",
            },
            "line": {
                "status": "Shipped",
                "courier_status": "Delivered",
                "category": "Shoes",
                "size": "9",
                "qty": 2,
                "currency": "INR",
                "amount": "1999.00",
                "promotion_ids_raw": "PROMO1",
            },
        }
        resp = self.client.post("/api/order-lines/", payload, format="json")
        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertTrue(data["created"])
        self.assertEqual(data["order_id"], "ORD-NEW-001")

        self.assertEqual(Order.objects.filter(order_id="ORD-NEW-001").count(), 1)
        self.assertEqual(Address.objects.filter(order__order_id="ORD-NEW-001").count(), 1)
        self.assertEqual(OrderLine.objects.filter(order__order_id="ORD-NEW-001").count(), 1)

    def test_post_create_rejects_negative_amount(self):
        payload = {
            "order_id": "ORD-NEW-002",
            "order_date": "2022-06-10",
            "sales_channel": "Amazon.in",
            "fulfilment": "Merchant",
            "ship_service_level": "Standard",
            "is_b2b": False,
            "address": {"city": "X", "state": "Y", "postal_code": "Z", "country": "IN"},
            "line": {"status": "Shipped", "qty": 1, "amount": "-1.00"},
        }
        resp = self.client.post("/api/order-lines/", payload, format="json")
        self.assertEqual(resp.status_code, 400)

    def test_patch_order_line_updates_status(self):
        resp = self.client.patch(f"/api/order-lines/{self.line.id}/", {"status": "Cancelled"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.line.refresh_from_db()
        self.assertEqual(self.line.status, "Cancelled")

    def test_patch_order_line_not_found(self):
        resp = self.client.patch("/api/order-lines/999999/", {"status": "Cancelled"}, format="json")
        self.assertEqual(resp.status_code, 404)

    def test_delete_order_line(self):
        line_id = self.line.id
        resp = self.client.delete(f"/api/order-lines/{line_id}/delete/")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(OrderLine.objects.filter(id=line_id).exists())

    def test_delete_order_line_not_found(self):
        resp = self.client.delete("/api/order-lines/999999/delete/")
        self.assertEqual(resp.status_code, 404)
