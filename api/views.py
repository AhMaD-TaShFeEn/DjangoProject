import sys
import platform
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, Count
from django.http import HttpResponse
from django.db.models import DecimalField
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.db.models import Sum, Count, Q, IntegerField, Value
from django.db.models.functions import Coalesce
from django.utils.dateparse import parse_date
from django.contrib.auth.decorators import login_required

from .models import Order, Address, OrderLine
from .serializers import (
    OrderDetailSerializer,
    OrderLinePatchSerializer,
    OrderLineCreateRequestSerializer,
)


from django.shortcuts import render, redirect
from django.urls import reverse
from urllib.parse import urlencode

from .forms import (
    OrdersSearchForm, OrderDetailForm,
    RevenueByCategoryForm, CancellationRateForm,
    OrderLineCreateForm, OrderLinePatchForm, OrderLineDeleteForm
)


import pkgutil
import django
from django.conf import settings
from django.urls import reverse
from rest_framework.test import APIRequestFactory
from rest_framework.request import Request

factory = APIRequestFactory()

def safe_parse_date(value: str):
    """
    Django 6 may raise ValueError for invalid ISO dates.
    We normalize behavior: return None for invalid input.
    """
    if not value:
        return None
    try:
        return parse_date(value)
    except ValueError:
        return None

@login_required
def home(request):
    context = {
        "orders_search_form": OrdersSearchForm(),
        "order_detail_form": OrderDetailForm(),
        "revenue_form": RevenueByCategoryForm(),
        "cancel_rate_form": CancellationRateForm(),
        "create_line_form": OrderLineCreateForm(),
        "patch_line_form": OrderLinePatchForm(),
        "delete_line_form": OrderLineDeleteForm(),
    }
    return render(request, "api/home.html", context)

def ui_orders_search(request):
    form = OrdersSearchForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"orders_search_form": form})

    params = {k: v for k, v in form.cleaned_data.items() if v not in [None, "", False]}
    # dates need isoformat
    if "start" in params: params["start"] = params["start"].isoformat()
    if "end" in params: params["end"] = params["end"].isoformat()

    url = "/api/orders/?" + urlencode(params)
    return redirect(url)


def ui_order_detail(request):
    form = OrderDetailForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"order_detail_form": form})
    return redirect(f"/api/orders/{form.cleaned_data['order_id']}/")


def ui_revenue_by_category(request):
    form = RevenueByCategoryForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"revenue_form": form})

    params = {k: v for k, v in form.cleaned_data.items() if v not in [None, ""]}
    if "start" in params: params["start"] = params["start"].isoformat()
    if "end" in params: params["end"] = params["end"].isoformat()

    return redirect("/api/analytics/revenue-by-category/?" + urlencode(params))


def ui_cancellation_rate(request):
    form = CancellationRateForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"cancel_rate_form": form})

    params = {k: v for k, v in form.cleaned_data.items() if v not in [None, ""]}
    if "start" in params: params["start"] = params["start"].isoformat()
    if "end" in params: params["end"] = params["end"].isoformat()

    return redirect("/api/analytics/cancellation-rate-by-state/?" + urlencode(params))

def ui_create_order_line(request):
    form = OrderLineCreateForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"create_line_form": form})

    cd = form.cleaned_data
    payload = {
        "order_id": cd["order_id"],
        "order_date": cd["order_date"].isoformat(),
        "sales_channel": cd["sales_channel"],
        "fulfilment": cd["fulfilment"],
        "ship_service_level": cd["ship_service_level"],
        "fulfilled_by": cd.get("fulfilled_by") or "",
        "is_b2b": bool(cd.get("is_b2b")),
        "address": {
            "city": cd.get("city") or "",
            "state": cd.get("state") or "",
            "postal_code": cd.get("postal_code") or "",
            "country": cd.get("country") or "",
        },
        "line": {
            "status": cd["status"],
            "courier_status": cd.get("courier_status") or "",
            "category": cd.get("category") or "",
            "size": cd.get("size") or "",
            "sku": cd.get("sku") or "",
            "asin": cd.get("asin") or "",
            "style": cd.get("style") or "",
            "qty": cd["qty"],
            "currency": cd.get("currency") or "",
            "amount": str(cd["amount"]) if cd.get("amount") is not None else None,
            "promotion_ids_raw": cd.get("promotion_ids_raw") or "",
        },
    }

    drf_request = factory.post("/api/order-lines/", payload, format="json")
    response = create_order_line(drf_request)  # calls your existing DRF view

    # Re-render homepage with response shown
    context = {
        "create_line_form": OrderLineCreateForm(),
        "create_line_result": getattr(response, "data", None),
        "orders_search_form": OrdersSearchForm(),
        "order_detail_form": OrderDetailForm(),
        "revenue_form": RevenueByCategoryForm(),
        "cancel_rate_form": CancellationRateForm(),
        "patch_line_form": OrderLinePatchForm(),
        "delete_line_form": OrderLineDeleteForm(),
    }
    return render(request, "api/home.html", context)


def ui_patch_order_line(request):
    form = OrderLinePatchForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"patch_line_form": form})

    line_id = form.cleaned_data["line_id"]
    payload = {k: v for k, v in form.cleaned_data.items() if k != "line_id" and v not in [None, ""]}

    drf_request = factory.patch(f"/api/order-lines/{line_id}/", payload, format="json")
    response = patch_order_line(drf_request, line_id=line_id)

    context = {
        "patch_line_form": OrderLinePatchForm(),
        "patch_line_result": getattr(response, "data", None),
        "orders_search_form": OrdersSearchForm(),
        "order_detail_form": OrderDetailForm(),
        "revenue_form": RevenueByCategoryForm(),
        "cancel_rate_form": CancellationRateForm(),
        "create_line_form": OrderLineCreateForm(),
        "delete_line_form": OrderLineDeleteForm(),
    }
    return render(request, "api/home.html", context)


def ui_delete_order_line(request):
    form = OrderLineDeleteForm(request.POST)
    if not form.is_valid():
        return render(request, "api/home.html", {"delete_line_form": form})

    line_id = form.cleaned_data["line_id"]
    drf_request = factory.delete(f"/api/order-lines/{line_id}/delete/")
    response = delete_order_line(drf_request, line_id=line_id)

    context = {
        "delete_line_form": OrderLineDeleteForm(),
        "delete_line_result": getattr(response, "data", None),
        "orders_search_form": OrdersSearchForm(),
        "order_detail_form": OrderDetailForm(),
        "revenue_form": RevenueByCategoryForm(),
        "cancel_rate_form": CancellationRateForm(),
        "create_line_form": OrderLineCreateForm(),
        "patch_line_form": OrderLinePatchForm(),
    }
    return render(request, "api/home.html", context)


# -------------------------
# Endpoint 2: Order detail
# GET /api/orders/<order_id>/
# -------------------------
@api_view(["GET"])
def order_detail(request, order_id: str):
    try:
        order = (
            Order.objects
            .select_related("address")
            .prefetch_related("lines")
            .get(order_id=order_id)
        )
    except Order.DoesNotExist:
        return Response({"detail": "Order not found"}, status=status.HTTP_404_NOT_FOUND)

    data = OrderDetailSerializer(order).data
    return Response(data)


# -------------------------
# Endpoint 5: Create OrderLine
# POST /api/order-lines/
# -------------------------
@api_view(["POST"])
def create_order_line(request):
    payload = OrderLineCreateRequestSerializer(data=request.data)
    payload.is_valid(raise_exception=True)
    v = payload.validated_data

    order_id = v["order_id"]
    address_data = v["address"]
    line_data = v["line"]

    # Normalize optional text fields
    fulfilled_by = (v.get("fulfilled_by") or "").strip() or None

    with transaction.atomic():
        order, created = Order.objects.get_or_create(
            order_id=order_id,
            defaults={
                "order_date": v["order_date"],
                "sales_channel": v["sales_channel"],
                "fulfilment": v["fulfilment"],
                "ship_service_level": v["ship_service_level"],
                "fulfilled_by": fulfilled_by,
                "is_b2b": v.get("is_b2b", False),
            },
        )

        # If order already exists, we update its fields (keep it simple & deterministic)
        if not created:
            order.order_date = v["order_date"]
            order.sales_channel = v["sales_channel"]
            order.fulfilment = v["fulfilment"]
            order.ship_service_level = v["ship_service_level"]
            order.fulfilled_by = fulfilled_by
            order.is_b2b = v.get("is_b2b", order.is_b2b)
            order.save()

        Address.objects.update_or_create(
            order=order,
            defaults=address_data,
        )

        line = OrderLine.objects.create(
            order=order,
            status=line_data["status"],
            courier_status=(line_data.get("courier_status") or "").strip() or None,
            style=(line_data.get("style") or "").strip() or None,
            sku=(line_data.get("sku") or "").strip() or None,
            asin=(line_data.get("asin") or "").strip() or None,
            category=(line_data.get("category") or "").strip() or None,
            size=(line_data.get("size") or "").strip() or None,
            qty=line_data["qty"],
            currency=(line_data.get("currency") or "").strip() or None,
            amount=line_data.get("amount"),
            promotion_ids_raw=(line_data.get("promotion_ids_raw") or "").strip() or None,
        )

    return Response(
        {"created": True, "order_id": order.order_id, "line_id": line.id},
        status=status.HTTP_201_CREATED,
    )


# -------------------------
# Endpoint 6A: Update OrderLine
# PATCH /api/order-lines/<id>/
# -------------------------
@api_view(["PATCH"])
def patch_order_line(request, line_id: int):
    try:
        line = OrderLine.objects.get(pk=line_id)
    except OrderLine.DoesNotExist:
        return Response({"detail": "OrderLine not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = OrderLinePatchSerializer(line, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()

    return Response({"updated": True, "id": line.id, **serializer.data})


# -------------------------
# Endpoint 6B: Delete OrderLine
# DELETE /api/order-lines/<id>/
# -------------------------
@api_view(["DELETE"])
def delete_order_line(request, line_id: int):
    try:
        line = OrderLine.objects.get(pk=line_id)
    except OrderLine.DoesNotExist:
        return Response({"detail": "OrderLine not found"}, status=status.HTTP_404_NOT_FOUND)

    line.delete()
    return Response({"deleted": True, "id": line_id}, status=status.HTTP_200_OK)



@api_view(["GET"])
def orders_search(request):
    """
    GET /api/orders/?start=&end=&state=&category=&status=&b2b=&min_amount=&limit=&offset=
    Returns Orders with summary annotations (line_count, total_qty, total_amount).
    """
    # --- parse & validate query params ---
    start_raw = request.query_params.get("start")
    end_raw = request.query_params.get("end")
    state = request.query_params.get("state")
    category = request.query_params.get("category")
    status_q = request.query_params.get("status")
    b2b_raw = request.query_params.get("b2b")
    min_amount_raw = request.query_params.get("min_amount")

    limit_raw = request.query_params.get("limit", "50")
    offset_raw = request.query_params.get("offset", "0")

    start = safe_parse_date(start_raw) if start_raw else None
    end = safe_parse_date(end_raw) if end_raw else None

    if start_raw and start is None:
        return Response({"detail": "Invalid 'start' date. Use YYYY-MM-DD."}, status=400)
    if end_raw and end is None:
        return Response({"detail": "Invalid 'end' date. Use YYYY-MM-DD."}, status=400)
    if start and end and start > end:
        return Response({"detail": "'start' cannot be after 'end'."}, status=400)

    try:
        limit = int(limit_raw)
        offset = int(offset_raw)
    except ValueError:
        return Response({"detail": "'limit' and 'offset' must be integers."}, status=400)

    if limit < 1 or limit > 200:
        return Response({"detail": "'limit' must be between 1 and 200."}, status=400)
    if offset < 0:
        return Response({"detail": "'offset' must be >= 0."}, status=400)

    b2b = None
    if b2b_raw is not None:
        v = str(b2b_raw).strip().lower()
        if v in {"true", "1", "yes", "y"}:
            b2b = True
        elif v in {"false", "0", "no", "n"}:
            b2b = False
        else:
            return Response({"detail": "Invalid 'b2b'. Use true/false."}, status=400)

    min_amount = None
    if min_amount_raw is not None:
        try:
            min_amount = Decimal(str(min_amount_raw))
        except Exception:
            return Response({"detail": "Invalid 'min_amount'. Use a decimal."}, status=400)
        if min_amount < 0:
            return Response({"detail": "'min_amount' must be >= 0."}, status=400)

    # --- base queryset ---
    qs = Order.objects.select_related("address").all()

    if start:
        qs = qs.filter(order_date__gte=start)
    if end:
        qs = qs.filter(order_date__lte=end)
    if b2b is not None:
        qs = qs.filter(is_b2b=b2b)
    if state:
        qs = qs.filter(address__state__iexact=state)

    # Filtering through OrderLine joins:
    if category:
        qs = qs.filter(lines__category__iexact=category)
    if status_q:
        qs = qs.filter(lines__status__iexact=status_q)

    # Annotate summaries:
    qs = qs.annotate(
        line_count=Count("lines", distinct=True),
        total_qty=Coalesce(Sum("lines__qty"), Value(0), output_field=IntegerField()),
        total_amount=Coalesce(
            Sum("lines__amount"),
            Value(0),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
    )


    if min_amount is not None:
        qs = qs.filter(total_amount__gte=min_amount)

    # Stable ordering (most recent first, then id)
    qs = qs.order_by("-order_date", "order_id")

    total_count = qs.count()
    page = qs[offset: offset + limit]

    # Use your existing list serializer (it expects annotations exist)
    from .serializers import OrderListSerializer  # local import to avoid circular issues
    data = OrderListSerializer(page, many=True).data

    return Response(
        {
            "count": total_count,
            "limit": limit,
            "offset": offset,
            "results": data,
        }
    )

@api_view(["GET"])
def revenue_by_category(request):
    """
    GET /api/analytics/revenue-by-category/?start=&end=&state=&top=
    """
    start_raw = request.query_params.get("start")
    end_raw = request.query_params.get("end")
    state = request.query_params.get("state")
    top_raw = request.query_params.get("top", "10")

    start = safe_parse_date(start_raw) if start_raw else None
    end = safe_parse_date(end_raw) if end_raw else None
    if start_raw and start is None:
        return Response({"detail": "Invalid 'start' date. Use YYYY-MM-DD."}, status=400)
    if end_raw and end is None:
        return Response({"detail": "Invalid 'end' date. Use YYYY-MM-DD."}, status=400)
    if start and end and start > end:
        return Response({"detail": "'start' cannot be after 'end'."}, status=400)

    try:
        top = int(top_raw)
    except ValueError:
        return Response({"detail": "'top' must be an integer."}, status=400)
    if top < 1 or top > 50:
        return Response({"detail": "'top' must be between 1 and 50."}, status=400)

    qs = OrderLine.objects.select_related("order", "order__address")

    if start:
        qs = qs.filter(order__order_date__gte=start)
    if end:
        qs = qs.filter(order__order_date__lte=end)
    if state:
        qs = qs.filter(order__address__state__iexact=state)

    rows = (
        qs.values("category")
        .annotate(
            total_amount=Coalesce(
                Sum("amount"),
                Value(0),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
            total_qty=Coalesce(Sum("qty"), Value(0), output_field=IntegerField()),
            order_count=Count("order", distinct=True),
        )
        .order_by("-total_amount")[:top]
    )

    return Response(
        {
            "start": start_raw,
            "end": end_raw,
            "state": state,
            "rows": list(rows),
        }
    )


@api_view(["GET"])
def cancellation_rate_by_state(request):
    """
    GET /api/analytics/cancellation-rate-by-state/?start=&end=&category=&top=
    """
    start_raw = request.query_params.get("start")
    end_raw = request.query_params.get("end")
    category = request.query_params.get("category")
    top_raw = request.query_params.get("top", "10")

    start = safe_parse_date(start_raw) if start_raw else None
    end = safe_parse_date(end_raw) if end_raw else None
    if start_raw and start is None:
        return Response({"detail": "Invalid 'start' date. Use YYYY-MM-DD."}, status=400)
    if end_raw and end is None:
        return Response({"detail": "Invalid 'end' date. Use YYYY-MM-DD."}, status=400)
    if start and end and start > end:
        return Response({"detail": "'start' cannot be after 'end'."}, status=400)

    try:
        top = int(top_raw)
    except ValueError:
        return Response({"detail": "'top' must be an integer."}, status=400)
    if top < 1 or top > 50:
        return Response({"detail": "'top' must be between 1 and 50."}, status=400)

    qs = OrderLine.objects.select_related("order__address")

    if start:
        qs = qs.filter(order__order_date__gte=start)
    if end:
        qs = qs.filter(order__order_date__lte=end)
    if category:
        qs = qs.filter(category__iexact=category)

    # Status normalization: we treat 'Cancelled' as cancelled; and any status containing 'Returned' as returned.
    # If your dataset has different variants, we can expand these rules later.
    rows = (
        qs.values("order__address__state")
        .annotate(
            total_lines=Count("id"),
            cancelled_lines=Count("id", filter=Q(status__iexact="Cancelled")),
            returned_lines=Count("id", filter=Q(status__icontains="Returned")),
        )
        .order_by("-total_lines")[:top]
    )

    # Add rates (safe division)
    out = []
    for r in rows:
        total = r["total_lines"] or 0
        cancelled = r["cancelled_lines"] or 0
        returned = r["returned_lines"] or 0
        out.append(
            {
                "state": r["order__address__state"],
                "total_lines": total,
                "cancelled_lines": cancelled,
                "returned_lines": returned,
                "cancel_rate": (cancelled / total) if total else 0.0,
                "return_rate": (returned / total) if total else 0.0,
            }
        )

    return Response(
        {
            "start": start_raw,
            "end": end_raw,
            "category": category,
            "rows": out,
        }
    )
