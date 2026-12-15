import logging

from django.db import migrations
from decimal import Decimal

logger = logging.getLogger(__name__)

MIN_QUANTITY = Decimal("0.01")
MARKER = "[Data fix #350: quantity was {old}; review before submitting]"


def fix_nonpositive_quantities(apps, schema_editor):
    """Audit non-positive ExpiredItem quantities before the > 0 check constraint.

    Draft documents keep every row: the quantity is raised to the smallest
    valid value and the row note records the original value so the preparer
    must review it. Rows on documents past Draft already drove workflow
    decisions, so they are never rewritten; the migration stops and reports
    them for manual review instead.
    """
    Item = apps.get_model("expired", "ExpiredItem")
    db_alias = schema_editor.connection.alias
    violating = Item.objects.using(db_alias).filter(quantity__lte=0)
    total = violating.count()
    message = f"expired 0005: {total} ExpiredItem row(s) with quantity <= 0"
    print(f"\n  {message}", end="")
    logger.warning(message)
    if not total:
        return

    non_draft = list(
        violating.exclude(expired__status="DRAFT").values_list("pk", flat=True)
    )
    if non_draft:
        raise RuntimeError(
            f"Cannot add the quantity > 0 constraint: ExpiredItem rows {non_draft} "
            "belong to documents that are no longer Draft and have quantity <= 0. "
            "Review them manually before migrating."
        )

    for row in violating.filter(expired__status="DRAFT"):
        marker = MARKER.format(old=row.quantity)
        row.notes = f"{row.notes} {marker}".strip()
        row.quantity = MIN_QUANTITY
        row.save(update_fields=["quantity", "notes"])
        logger.warning("expired 0005: ExpiredItem %s raised to %s", row.pk, MIN_QUANTITY)


class Migration(migrations.Migration):

    dependencies = [
        ("expired", "0004_alter_expired_document_number"),
    ]

    operations = [
        migrations.RunPython(fix_nonpositive_quantities, migrations.RunPython.noop),
    ]
