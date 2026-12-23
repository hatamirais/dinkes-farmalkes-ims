import logging

from django.db import migrations
from django.db.models import F

logger = logging.getLogger(__name__)


def clamp_reserved_to_quantity(apps, schema_editor):
    """Clamp excess reservations only on stock without recorded commitments."""
    Stock = apps.get_model("stock", "Stock")
    DistributionItem = apps.get_model("distribution", "DistributionItem")
    db_alias = schema_editor.connection.alias
    stocks = Stock.objects.using(db_alias)
    violating = list(
        stocks.filter(reserved__gt=F("quantity"))
        .select_for_update()
        .order_by("pk")
        .values_list("pk", "quantity", "reserved")
    )
    count = len(violating)
    message = f"stock 0016: {count} stock row(s) with reserved > quantity"
    print(f"\n  {message}", end="")
    logger.warning(message)
    if not count:
        return

    stock_ids = [stock_id for stock_id, _, _ in violating]
    commitments = list(
        DistributionItem.objects.using(db_alias)
        .filter(stock_id__in=stock_ids, reserved_quantity__gt=0)
        .order_by("stock_id", "distribution_id", "pk")
        .values_list("stock_id", "distribution_id", "pk", "reserved_quantity")
    )
    if commitments:
        raise RuntimeError(
            "Cannot clamp stock reservations with recorded distribution commitments. "
            "Reconcile the affected documents before migrating. "
            f"(stock ID, distribution ID, line ID, reserved quantity): {commitments}"
        )

    for stock_id, quantity, reserved in violating:
        logger.warning(
            "stock 0016: clamping reserved of stock %s from %s to %s",
            stock_id,
            reserved,
            quantity,
        )
    stocks.filter(pk__in=stock_ids).update(reserved=F("quantity"))


class Migration(migrations.Migration):

    dependencies = [
        ("stock", "0015_widen_source_price_precision"),
        ("distribution", "0016_stock_csv_import"),
    ]

    operations = [
        migrations.RunPython(clamp_reserved_to_quantity, migrations.RunPython.noop),
    ]
