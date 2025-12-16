from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models


class Order(models.Model):
    order_id = models.CharField(max_length=32, unique=True, db_index=True)

    order_date = models.DateField(db_index=True)
    fulfilment = models.CharField(max_length=40, db_index=True)
    sales_channel = models.CharField(max_length=40, db_index=True)
    ship_service_level = models.CharField(max_length=60, db_index=True)
    fulfilled_by = models.CharField(max_length=60, null=True, blank=True, db_index=True)
    is_b2b = models.BooleanField(default=False, db_index=True)

    def __str__(self) -> str:
        return self.order_id


class Address(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="address")

    city = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    state = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    postal_code = models.CharField(max_length=20, null=True, blank=True, db_index=True)
    country = models.CharField(max_length=40, null=True, blank=True, db_index=True)

    def __str__(self) -> str:
        parts = [self.city, self.state, self.postal_code, self.country]
        return " / ".join([p for p in parts if p])


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines", db_index=True)

    status = models.CharField(max_length=50, db_index=True)
    courier_status = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    style = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    sku = models.CharField(max_length=60, null=True, blank=True, db_index=True)
    asin = models.CharField(max_length=20, null=True, blank=True, db_index=True)

    category = models.CharField(max_length=80, null=True, blank=True, db_index=True)
    size = models.CharField(max_length=30, null=True, blank=True, db_index=True)

    qty = models.IntegerField(validators=[MinValueValidator(0)], db_index=True)

    currency = models.CharField(max_length=10, null=True, blank=True, db_index=True)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )

    promotion_ids_raw = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["category", "status"]),
            models.Index(fields=["sku", "category"]),
        ]

    def __str__(self) -> str:
        return f"{self.order.order_id} | {self.category or '-'} | qty={self.qty}"
