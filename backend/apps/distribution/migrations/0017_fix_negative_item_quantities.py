import logging

from django.db import migrations
from django.db.models import Q
from decimal import Decimal

logger = logging.getLogger(__name__)

MARKER = "[Data fix #350: {field} was {old}; review before submitting]"


def fix_negative_quantities(apps, schema_editor):
    """Audit negative distribution item quantities before the check constraints.

    Zero is a valid value here (LPLPO-derived lines may request zero), so only
    negative values are violations.

    - ``reserved_quantity`` is bookkeeping for stock reservation: negative
      values are clamped to zero on any document status.
    - ``quantity_requested`` / ``quantity_approved`` on Draft documents are reset
      to zero / NULL (not approved) and the row note records the original value.
    - Negative requested/approved quantities on documents past Draft already
      drove workflow decisions, so the migration stops and reports them for
      manual review instead of rewriting history.
    """
    DistributionItem = apps.get_model("distribution", "DistributionItem")
    db_alias = schema_editor.connection.alias
    items = DistributionItem.objects.using(db_alias)

    negative_reserved = items.filter(reserved_quantity__lt=0)
    reserved_count = negative_reserved.count()
    negative_requested = items.filter(quantity_requested__lt=0)
    requested_count = negative_requested.count()
    negative_approved = items.filter(quantity_approved__lt=0)
    approved_count = negative_approved.count()
    message = (
        "distribution 0017: negative rows "
        f"reserved_quantity={reserved_count}, "
        f"quantity_requested={requested_count}, "
        f"quantity_approved={approved_count}"
    )
    print(f"\n  {message}", end="")
    logger.warning(message)

    non_draft = list(
        items.filter(Q(quantity_requested__lt=0) | Q(quantity_approved__lt=0))
        .exclude(distribution__status="DRAFT")
        .values_list("pk", flat=True)
    )
    if non_draft:
        raise RuntimeError(
            "Cannot add the non-negative quantity constraints: DistributionItem "
            f"rows {non_draft} belong to documents that are no longer Draft and "
            "have negative requested/approved quantities. Review them manually "
            "before migrating."
        )

    if reserved_count:
        negative_reserved.update(reserved_quantity=Decimal("0"))

    for row in negative_requested:
        marker = MARKER.format(field="quantity_requested", old=row.quantity_requested)
        row.notes = f"{row.notes} {marker}".strip()
        row.quantity_requested = Decimal("0")
        row.save(update_fields=["quantity_requested", "notes"])

    for row in items.filter(quantity_approved__lt=0):
        marker = MARKER.format(field="quantity_approved", old=row.quantity_approved)
        row.notes = f"{row.notes} {marker}".strip()
        row.quantity_approved = None
        row.save(update_fields=["quantity_approved", "notes"])


class Migration(migrations.Migration):

    dependencies = [
        ("distribution", "0016_stock_csv_import"),
    ]

    operations = [
        migrations.RunPython(fix_negative_quantities, migrations.RunPython.noop),
    ]
