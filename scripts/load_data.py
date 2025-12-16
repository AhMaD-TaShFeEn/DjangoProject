import csv
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from datetime import datetime

import django
from django.db import transaction

# --- Django setup (so we can run this as a plain script) ---
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

# IMPORTANT: change 'config' below if your project module is named differently
os_env_module = "config.settings"
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", os_env_module)
django.setup()

from api.models import Order, Address, OrderLine  # noqa: E402


CSV_PATH = BASE_DIR / "data" / "Amazon_Sale_Report_stratified_10000.csv"


def parse_bool(value: str) -> bool:
    if value is None:
        return False
    v = str(value).strip().lower()
    return v in {"true", "1", "yes", "y"}


def parse_int(value: str, default: int = 0) -> int:
    if value is None:
        return default
    v = str(value).strip()
    if v == "":
        return default
    try:
        return int(float(v))
    except ValueError:
        return default


def parse_decimal(value: str):
    """
    Returns Decimal or None if empty/invalid.
    """
    if value is None:
        return None
    v = str(value).strip()
    if v == "":
        return None
    try:
        return Decimal(v)
    except (InvalidOperation, ValueError):
        return None


def parse_date_mmddyy(value: str):
    """
    CSV Date is like '06-29-22' (MM-DD-YY).
    """
    v = (value or "").strip()
    if not v:
        return None
    try:
        return datetime.strptime(v, "%m-%d-%y").date()
    except ValueError:
        return None


def main():
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"CSV not found at: {CSV_PATH}\n"
            f"Put your file at: data/Amazon_Sale_Report_stratified_10000.csv"
        )

    # Optional: clean slate for reproducibility (recommended for coursework demo)
    print("Clearing existing data...")
    OrderLine.objects.all().delete()
    Address.objects.all().delete()
    Order.objects.all().delete()

    print(f"Loading CSV: {CSV_PATH}")
    order_cache = {}  # order_id -> Order instance (in-memory cache to reduce DB hits)

    lines_to_create = []
    batch_size = 1000

    created_orders = 0
    created_addresses = 0
    created_lines = 0
    skipped_rows = 0

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        # Sanity check: make sure critical columns exist
        required_cols = {
            "Order ID",
            "Date",
            "Status",
            "Fulfilment",
            "Sales Channel ",  # NOTE: trailing space is real in this dataset
            "ship-service-level",
            "Qty",
            "Amount",
            "currency",
            "ship-city",
            "ship-state",
            "ship-postal-code",
            "ship-country",
            "B2B",
        }
        missing = [c for c in required_cols if c not in reader.fieldnames]
        if missing:
            raise ValueError(
                "CSV is missing expected columns:\n"
                + "\n".join(missing)
                + "\n\nFound columns:\n"
                + ", ".join(reader.fieldnames or [])
            )

        for row in reader:
            order_id = (row.get("Order ID") or "").strip()
            if not order_id:
                skipped_rows += 1
                continue

            order_date = parse_date_mmddyy(row.get("Date"))
            if order_date is None:
                # Bad/missing date -> skip row (better than corrupting DB)
                skipped_rows += 1
                continue

            fulfilment = (row.get("Fulfilment") or "").strip()
            sales_channel = (row.get("Sales Channel ") or "").strip()
            ship_service_level = (row.get("ship-service-level") or "").strip()
            fulfilled_by = (row.get("fulfilled-by") or "").strip() or None
            is_b2b = parse_bool(row.get("B2B"))

            # Order: create once per order_id
            order = order_cache.get(order_id)
            if order is None:
                order = Order.objects.create(
                    order_id=order_id,
                    order_date=order_date,
                    fulfilment=fulfilment,
                    sales_channel=sales_channel,
                    ship_service_level=ship_service_level,
                    fulfilled_by=fulfilled_by,
                    is_b2b=is_b2b,
                )
                order_cache[order_id] = order
                created_orders += 1

                # Address: created once per order
                Address.objects.create(
                    order=order,
                    city=(row.get("ship-city") or "").strip() or None,
                    state=(row.get("ship-state") or "").strip() or None,
                    postal_code=(row.get("ship-postal-code") or "").strip() or None,
                    country=(row.get("ship-country") or "").strip() or None,
                )
                created_addresses += 1

            # OrderLine fields
            line = OrderLine(
                order=order,
                status=(row.get("Status") or "").strip(),
                courier_status=(row.get("Courier Status") or "").strip() or None,
                style=(row.get("Style") or "").strip() or None,
                sku=(row.get("SKU") or "").strip() or None,
                asin=(row.get("ASIN") or "").strip() or None,
                category=(row.get("Category") or "").strip() or None,
                size=(row.get("Size") or "").strip() or None,
                qty=parse_int(row.get("Qty"), default=0),
                currency=(row.get("currency") or "").strip() or None,
                amount=parse_decimal(row.get("Amount")),
                promotion_ids_raw=(row.get("promotion-ids") or "").strip() or None,
            )
            lines_to_create.append(line)

            if len(lines_to_create) >= batch_size:
                with transaction.atomic():
                    OrderLine.objects.bulk_create(lines_to_create, batch_size=batch_size)
                created_lines += len(lines_to_create)
                lines_to_create.clear()

        # Final flush
        if lines_to_create:
            with transaction.atomic():
                OrderLine.objects.bulk_create(lines_to_create, batch_size=batch_size)
            created_lines += len(lines_to_create)
            lines_to_create.clear()

    print("\n✅ Done.")
    print(f"Orders created:    {created_orders}")
    print(f"Addresses created: {created_addresses}")
    print(f"Lines created:     {created_lines}")
    print(f"Rows skipped:      {skipped_rows}")
    print("\nTip: next step is to confirm counts in Django shell or admin.")


if __name__ == "__main__":
    main()
