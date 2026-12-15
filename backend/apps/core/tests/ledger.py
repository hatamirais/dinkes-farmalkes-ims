"""Test-only escape hatch for the append-only stock ledger.

Production code must never update or delete ``stock.Transaction`` rows. Some
tests need to rewrite history on purpose (back-dating rows, simulating legacy
data). They use ``unguarded_ledger()``, which returns a plain queryset that
skips the ledger guard of ``Transaction.objects``.
"""

from django.db import models

from apps.stock.models import Transaction


def unguarded_ledger():
    return models.QuerySet(model=Transaction)


class UnguardedTransaction:
    """Stand-in for the historical ``Transaction`` model in migration tests.

    Real migrations run against migration-state models, which have no ledger
    guard. Tests that call a migration function directly pass this object so
    ``.objects`` hands out plain querysets while everything else (enums,
    constructors) still comes from the real model.
    """

    def __init__(self):
        manager = models.Manager()
        manager.model = Transaction
        self.objects = manager

    def __getattr__(self, name):
        return getattr(Transaction, name)

    def __call__(self, *args, **kwargs):
        return Transaction(*args, **kwargs)
