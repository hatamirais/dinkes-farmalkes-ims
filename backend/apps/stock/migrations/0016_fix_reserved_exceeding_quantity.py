import logging

from django.db import migrations
from django.db.models import F

logger = logging.getLogger(__name__)


def clamp_reserved_to_quantity(apps, schema_editor):
    """Audit stock rows where reserved exceeds quantity and clamp conservatively.

    The follow-up migration adds ``reserved <= quantity``. A reservation can
    never exceed the physical stock, so the reservation is clamped down to the
    physical quantity. Quantities and the ledger are never touched.
    """
    Stock = apps.get_model("stock", "Stock")
    db_alias = schema_editor.connection.alias
    violating = Stock.objects.using(db_alias).filter(reserved__gt=F("quantity"))
    count = violating.count()
    message = f"stock 0016: {count} stock row(s) with reserved > quantity"
    print(f"\n  {message}", end="")
    logger.warning(message)
    if count:
        for stock_id, quantity, reserved in violating.values_list(
            "pk", "quantity", "reserved"
        ):
            logger.warning(
                "stock 0016: clamping reserved of stock %s from %s to %s",
                stock_id,
                reserved,
                quantity,
            )
        violating.update(reserved=F("quantity"))


class Migration(migrations.Migration):

    dependencies = [
        ("stock", "0015_widen_source_price_precision"),
    ]

    operations = [
        migrations.RunPython(clamp_reserved_to_quantity, migrations.RunPython.noop),
    ]
