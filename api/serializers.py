from django.db.models import Sum, Count
from rest_framework import serializers
from .models import Order, Address, OrderLine


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ["city", "state", "postal_code", "country"]


class OrderLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderLine
        fields = [
            "id",
            "status",
            "courier_status",
            "style",
            "sku",
            "asin",
            "category",
            "size",
            "qty",
            "currency",
            "amount",
            "promotion_ids_raw",
        ]


class OrderListSerializer(serializers.ModelSerializer):
    """
    List view serializer. Assumes the queryset is annotated with:
    line_count, total_qty, total_amount
    """
    state = serializers.CharField(source="address.state", allow_null=True)

    line_count = serializers.IntegerField(read_only=True)
    total_qty = serializers.IntegerField(read_only=True)
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "order_id",
            "order_date",
            "sales_channel",
            "fulfilment",
            "ship_service_level",
            "fulfilled_by",
            "is_b2b",
            "state",
            "line_count",
            "total_qty",
            "total_amount",
        ]


class OrderDetailSerializer(serializers.ModelSerializer):
    address = AddressSerializer()
    lines = OrderLineSerializer(many=True)

    summary = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "order_id",
            "order_date",
            "sales_channel",
            "fulfilment",
            "ship_service_level",
            "fulfilled_by",
            "is_b2b",
            "address",
            "lines",
            "summary",
        ]

    def get_summary(self, obj: Order):
        # This avoids extra DB work if lines are prefetched.
        lines = getattr(obj, "lines", None)
        if hasattr(lines, "all"):
            qs = obj.lines.all()
        else:
            qs = obj.lines.all()

        agg = qs.aggregate(
            line_count=Count("id"),
            total_qty=Sum("qty"),
            total_amount=Sum("amount"),
        )
        return {
            "line_count": agg["line_count"] or 0,
            "total_qty": agg["total_qty"] or 0,
            "total_amount": agg["total_amount"],
        }


# ---------- POST /api/order-lines/ payload serializers ----------

class OrderCreateSerializer(serializers.Serializer):
    order_id = serializers.CharField(max_length=32)
    order_date = serializers.DateField()
    sales_channel = serializers.CharField(max_length=40)
    fulfilment = serializers.CharField(max_length=40)
    ship_service_level = serializers.CharField(max_length=60)
    fulfilled_by = serializers.CharField(max_length=60, allow_blank=True, required=False)
    is_b2b = serializers.BooleanField(required=False, default=False)


class OrderLineCreateInnerSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=50)
    courier_status = serializers.CharField(max_length=50, allow_blank=True, required=False)
    style = serializers.CharField(max_length=80, allow_blank=True, required=False)
    sku = serializers.CharField(max_length=60, allow_blank=True, required=False)
    asin = serializers.CharField(max_length=20, allow_blank=True, required=False)
    category = serializers.CharField(max_length=80, allow_blank=True, required=False)
    size = serializers.CharField(max_length=30, allow_blank=True, required=False)
    qty = serializers.IntegerField(min_value=0)
    currency = serializers.CharField(max_length=10, allow_blank=True, required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True, min_value=0)
    promotion_ids_raw = serializers.CharField(required=False, allow_blank=True)


class OrderLineCreateRequestSerializer(serializers.Serializer):
    order_id = serializers.CharField(max_length=32)
    order_date = serializers.DateField()
    sales_channel = serializers.CharField(max_length=40)
    fulfilment = serializers.CharField(max_length=40)
    ship_service_level = serializers.CharField(max_length=60)
    fulfilled_by = serializers.CharField(max_length=60, allow_blank=True, required=False)
    is_b2b = serializers.BooleanField(required=False, default=False)

    address = AddressSerializer()
    line = OrderLineCreateInnerSerializer()


class OrderLinePatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderLine
        fields = ["status", "courier_status", "qty", "amount", "currency"]
        extra_kwargs = {
            "status": {"required": False},
            "courier_status": {"required": False},
            "qty": {"required": False},
            "amount": {"required": False},
            "currency": {"required": False},
        }
