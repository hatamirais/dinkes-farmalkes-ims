import logging

from django.db import migrations

logger = logging.getLogger(__name__)

def fix_nonpositive_quantities(apps, schema_editor):
    """Stop the upgrade if existing quantities need an operator's decision."""
    Item = apps.get_model("recall", "RecallItem")
    db_alias = schema_editor.connection.alias
    violating = list(
        Item.objects.using(db_alias)
        .filter(quantity__lte=0)
        .order_by("recall_id", "pk")
        .values_list("recall_id", "pk", "recall__status", "quantity")
    )
    total = len(violating)
    message = f"recall 0004: {total} RecallItem row(s) with quantity <= 0"
    print(f"\n  {message}", end="")
    logger.warning(message)
    if violating:
        raise RuntimeError(
            "Cannot add the quantity > 0 constraint for RecallItem. "
            "Correct Draft documents through the edit workflow and review "
            "other statuses with the workflow owner before migrating. "
            f"(document ID, line ID, status, quantity): {violating}"
        )


class Migration(migrations.Migration):

    dependencies = [
        ("recall", "0003_alter_recall_document_number"),
    ]

    operations = [
        migrations.RunPython(fix_nonpositive_quantities, migrations.RunPython.noop),
    ]
