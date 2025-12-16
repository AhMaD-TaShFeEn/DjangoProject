from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models


class Order(models.Model):
    """
    Represents an overall order (Order ID repeats in the CSV across multiple line-items).
    """
    order_id = models.CharField(max_length=32, unique=True, db_index=True)

    order_date = models.DateField(db_index=True)  # CSV: Date (MM-DD-YY)
    fulfilment = models.CharField(max_length=40, db_index=True)  # CSV: Fulfilment
    sales_channel = models.CharField(max_length=40, db_index=True)  # CSV: Sales Channel (has trailing space in header)
    ship_service_level = models.CharField(max_length=60, db_index=True)  # CSV: ship-service-level
    fulfilled_by = models.CharField(max_length=60, null=True, blank=True, db_index=True)  # CSV: fulfilled-by
    is_b2b = models.BooleanField(default=False, db_index=True)  # CSV: B2B

    def __str__(self) -> str:
        return self.order_id


class Address(models.Model):
    """
    Shipping address for an order (treated as 1-to-1 for this dataset).
    """
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="address")

    city = models.CharField(max_length=80, null=True, blank=True, db_index=True)  # CSV: ship-city
    state = models.CharField(max_length=80, null=True, blank=True, db_index=True)  # CSV: ship-state
    postal_code = models.CharField(max_length=20, null=True, blank=True, db_index=True)  # CSV: ship-postal-code
    country = models.CharField(max_length=40, null=True, blank=True, db_index=True)  # CSV: ship-country

    def __str__(self) -> str:
        parts = [self.city, self.state, self.postal_code, self.country]
        return " / ".join([p for p in parts if p])


class OrderLine(models.Model):
    """
    One row per CSV line-item.
    """
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines", db_index=True)

    status = models.CharField(max_length=50, db_index=True)  # CSV: Status
    courier_status = models.CharField(max_length=50, null=True, blank=True, db_index=True)  # CSV: Courier Status

    style = models.CharField(max_length=80, null=True, blank=True, db_index=True)  # CSV: Style
    sku = models.CharField(max_length=60, null=True, blank=True, db_index=True)  # CSV: SKU
    asin = models.CharField(max_length=20, null=True, blank=True, db_index=True)  # CSV: ASIN

    category = models.CharField(max_length=80, null=True, blank=True, db_index=True)  # CSV: Category
    size = models.CharField(max_length=30, null=True, blank=True, db_index=True)  # CSV: Size

    qty = models.IntegerField(validators=[MinValueValidator(0)], db_index=True)  # CSV: Qty

    currency = models.CharField(max_length=10, null=True, blank=True, db_index=True)  # CSV: currency
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )  # CSV: Amount

    promotion_ids_raw = models.TextField(null=True, blank=True)  # CSV: promotion-ids

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["category", "status"]),
            models.Index(fields=["sku", "category"]),
        ]

    def __str__(self) -> str:
        return f"{self.order.order_id} | {self.category or '-'} | qty={self.qty}"
