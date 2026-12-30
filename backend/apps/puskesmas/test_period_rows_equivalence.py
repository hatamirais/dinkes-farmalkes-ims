"""Equivalence of the database-aggregated period_rows against the former per-movement fold."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext

from apps.core.decimal_validation import multiply_decimals, sum_decimals
from apps.distribution.models import Distribution, DistributionItem
from apps.items.models import Category, Facility, Item, Unit
from apps.users.models import User

from .expiry import post_expiry
from .inventory import post_receipt
from .inventory_models import (
    PuskesmasInventoryAccount, PuskesmasInventoryLayer, PuskesmasInventoryMovement,
    PuskesmasInventoryPosting,
)
from .inventory_reporting import KINDS, period_rows
from .models import (
    PuskesmasConsumption, PuskesmasConsumptionEntry, PuskesmasReceiptConfirmation,
    PuskesmasReceiptConfirmationItem,
)
from .consumption_inventory import finalize_consumption, snapshot, snapshot_digest
from .opname import group_key
from .opname_models import OpnameRevision
from .test_consumption_inventory import ConsumptionFixture
from .test_opname import OpnameFixture


# Frozen copy of the pre-aggregation implementation; do not modify.
def legacy_period_rows(facility_ids, year, month, start_month=None):
    from .consumption_inventory import month_end
    start, end = date(year, start_month or month, 1), month_end(year, month)
    if start > end:
        raise ValidationError("Bulan awal harus sebelum atau sama dengan bulan batas.")
    rows = {}
    layers = {}
    accounts = list(PuskesmasInventoryAccount.objects.filter(facility_id__in=facility_ids,
        effective_date__lte=start).select_related("facility"))
    covered_ids = [account.facility_id for account in accounts]
    movements = PuskesmasInventoryMovement.objects.filter(
        posting__facility_id__in=covered_ids, posting__effective_date__lte=end
    ).select_related("posting__reversal_of__opname_action", "posting__opname_action",
        "layer__item__satuan", "layer__item__kategori", "layer__posting", "layer__sumber_dana").order_by("pk")
    for movement in movements:
        layer, posting = movement.layer, movement.posting
        key = (posting.facility_id, layer.item_id)
        if key not in rows:
            rows[key] = dict(facility_id=key[0], item=layer.item,
                **{f"{kind}_{unit}": Decimal(0) for kind in KINDS
                   for unit in ("quantity", "value")}, layers=[])
        row = rows[key]
        quantity = movement.quantity_delta
        value = multiply_decimals(quantity, movement.unit_price)
        # Initial Jan-1 verification is the boundary, never January receipt income.
        if posting.effective_date < start or (posting.opening_id and posting.effective_date == start):
            kind, sign = "opening", 1
        elif posting.receipt_id or (posting.opname_action_id and posting.opname_action.kind == "RECEIPT"):
            kind, sign = "receipts", 1
        elif posting.expiry_revision_id or (posting.reversal_of_id and posting.reversal_of.expiry_revision_id):
            kind, sign = "expiry", -1
        elif posting.opname_action_id or (posting.reversal_of_id and posting.reversal_of.opname_action_id):
            kind, sign = "adjustment", -1
            row["adjustment_occurred"] = True
        else:
            kind, sign = "consumption", -1
        row[f"{kind}_quantity"] += sign * quantity
        row[f"{kind}_value"] = sum_decimals([row[f"{kind}_value"], multiply_decimals(sign, value)])
        row["closing_quantity"] += quantity
        row["closing_value"] = sum_decimals([row["closing_value"], value])
        if layer.pk not in layers:
            detail = {"layer": layer, "quantity": Decimal(0), "value": Decimal(0)}
            layers[layer.pk] = detail
            row["layers"].append(detail)
        layers[layer.pk]["quantity"] += quantity
        layers[layer.pk]["value"] = sum_decimals([layers[layer.pk]["value"], value])
    return sorted(rows.values(), key=lambda row: (row["item"].nama_barang, row["facility_id"])), accounts


def category_totals(rows):
    categories = {}
    for row in rows:
        category = row["item"].kategori
        name = category.name if category else "Lainnya"



DECIMAL_KEYS = {f"{kind}_{unit}" for kind in KINDS for unit in ("quantity", "value")}
PERIODS = [
    (2025, 1, None), (2025, 6, None), (2025, 12, None),
    (2026, 1, None), (2026, 2, None), (2026, 2, 1), (2026, 3, None), (2026, 3, 2),
    (2026, 3, 1), (2026, 12, None), (2026, 12, 1), (2026, 12, 12),
]


def comparable_layer(layer):
    return (layer.pk, layer.item_id, layer.posting_id, layer.sumber_dana_id, layer.opening_line_id,
            layer.receipt_line_id, layer.batch_lot, layer.expiry_date, str(layer.unit_price),
            layer.item.satuan_id, layer.item.kategori_id)


def comparable(rows):
    """Full structure with Decimal scale preserved (str), so 1.0 and 1.00 differ."""
    result = []
    for row in rows:
        item = row["item"]
        entry = {"item": (item.pk, item.nama_barang, item.satuan_id, item.kategori_id,
                          item.satuan.name, item.kategori.name if item.kategori else None)}
        for key, value in row.items():
            if key == "item":
                continue
            if key == "layers":
                entry[key] = [(comparable_layer(detail["layer"]), sorted(detail),
                               str(detail["quantity"]), str(detail["value"])) for detail in value]
            elif key in DECIMAL_KEYS:
                assert isinstance(value, Decimal), key
                entry[key] = str(value)
            else:
                entry[key] = value
        result.append(entry)
    return result


@override_settings(RATELIMIT_ENABLE=False)
class PeriodRowsEquivalenceTests(OpnameFixture, TestCase):
    def setUp(self):
        super().setUp()
        unit = self.item.satuan
        category2 = Category.objects.create(code="PR-CAT2", name="Alat Kesehatan")
        self.item2 = Item.objects.create(kode_barang="PR-ITEM2", nama_barang="Alpha Item", satuan=unit,
                                         kategori=category2, requires_expiry_date=False)
        # Same display name as self.item: ordering must fall back to first appearance.
        self.item3 = Item.objects.create(kode_barang="PR-ITEM3", nama_barang=self.item.nama_barang,
                                         satuan=unit, kategori=self.item.kategori, requires_expiry_date=False)
        self.operator_other = User.objects.create_user(username="pr-operator-other", role="PUSKESMAS",
                                                       facility=self.other)
        rows = [self.row("a", "7.5", "4"), self.row("b", "123.456789012345", "3"), self.row("c", "0", "5"),
                self.row("d", "33.3333333333", "2")]
        rows[1]["item"], rows[2]["item"], rows[3]["item"] = self.item2, self.item3, self.item2
        opening = self.opening_for(self.operator_other, self.other, 2026, rows)
        self.post(opening)
        self.third = Facility.objects.create(code="PR-THIRD", name="Third Puskesmas", facility_type="PUSKESMAS")
        self.operator_third = User.objects.create_user(username="pr-operator-third", role="PUSKESMAS",
                                                       facility=self.third)
        # Opening dated 2025-01-01: earlier than every later period start.
        self.post(self.opening_for(self.operator_third, self.third, 2025,
                                   [self.row("t1", "1.000000000000001", "6"), self.row("t2", "9", "1")]))
        self.uncovered = Facility.objects.create(code="PR-NOACC", name="No Account", facility_type="PUSKESMAS")
        self.facility_ids = [self.facility.pk, self.other.pk, self.third.pk, self.uncovered.pk]
        self.build_history()

    def opening_for(self, operator, facility, year, rows):
        from .inventory import prepare_opening, submit_opening
        opening = prepare_opening(user=operator, facility_id=facility.pk, year=year,
                                  reference="Bukti", notes="", rows=rows)
        return submit_opening(user=operator, opening_id=opening.pk, digest=opening.digest)

    def synthetic_receipt(self, facility, item, received_date, quantity, price):
        distribution = Distribution.objects.create(facility=facility, status="DISTRIBUTED",
            distribution_type="LPLPO", request_date=received_date, distributed_date=received_date,
            created_by=self.admin)
        receipt = PuskesmasReceiptConfirmation.objects.create(facility=facility, distribution=distribution,
            status="CONFIRMED", received_date=received_date, created_by=self.admin)
        line = PuskesmasReceiptConfirmationItem.objects.create(sbbk=receipt, item=item,
            quantity=Decimal(quantity), unit_price=Decimal(price), batch_lot="SYN")
        posting = PuskesmasInventoryPosting.objects.create(facility=facility, receipt=receipt,
            effective_date=received_date, actor=self.admin, digest=uuid4().hex)
        layer = PuskesmasInventoryLayer.objects.create(posting=posting, receipt_line=line, item=item,
            unit_price=Decimal(price), batch_lot="SYN")
        PuskesmasInventoryMovement.objects.create(posting=posting, layer=layer,
            quantity_delta=Decimal(quantity), unit_price=Decimal(price))
        return posting, layer

    def synthetic_reversal(self, posting, layer, effective_date, quantity, price):
        """A reversal posting is classified as consumption; its price may differ from the layer's."""
        reversal = PuskesmasInventoryPosting.objects.create(facility=posting.facility, reversal_of=posting,
            effective_date=effective_date, actor=self.admin, digest=uuid4().hex)
        PuskesmasInventoryMovement.objects.create(posting=reversal, layer=layer,
            quantity_delta=Decimal(quantity), unit_price=Decimal(price))
        return reversal

    def build_history(self):
        # Real workflows on the primary facility: receipt, consumption, expiry, opname receipt correction.
        receipt, line, source = self.receipt()
        source.issued_expiry_date = line.expiry_date = date(2026, 9, 30)
        source.save(update_fields=["issued_expiry_date"])
        line.save(update_fields=["expiry_date"])
        post_receipt(receipt=receipt, user=self.operator)
        february = PuskesmasConsumption.objects.create(facility=self.facility, tahun=2026, bulan=2,
                                                       created_by=self.operator)
        PuskesmasConsumptionEntry.objects.create(consumption=february, item=self.item,
                                                 subunit=self.subunit, quantity=4)
        finalize_consumption(user=self.operator, consumption_id=february.pk,
                             digest=snapshot_digest(february, snapshot(february)))
        count = self.count([self.observation(6)], month=2)
        closed = self.close(count, self.verifier)
        case = next(row for row in closed.comparison["rows"] if row["open"])
        layer = PuskesmasInventoryLayer.objects.get(receipt_line=line)
        self.approve(count, self.request(count, "RECEIPT", case_key=case["key"], layer_id=layer.pk, quantity=1))
        self.assertEqual(self.close(count).state, OpnameRevision.State.RECONCILED)
        # Expiry withdrawal followed by its void (a reversal posting) in March.
        march_receipt, march_line, march_source = self.receipt(price=Decimal("77.7777777777"),
                                                               received_date=date(2026, 3, 1))
        march_source.issued_expiry_date = march_line.expiry_date = date(2027, 3, 31)
        march_source.save(update_fields=["issued_expiry_date"])
        march_line.save(update_fields=["expiry_date"])
        post_receipt(receipt=march_receipt, user=self.operator)
        first_layer = PuskesmasInventoryLayer.objects.get(receipt_line=march_line)
        withdrawal = post_expiry(user=self.operator, facility_id=self.facility.pk,
            effective_date=date(2026, 3, 10), reference="Bukti", reason="Batch ditarik dari stok",
            entries=[dict(layer_id=first_layer.pk, quantity=1)], request_key=uuid4())
        post_expiry(user=self.operator, facility_id=self.facility.pk, effective_date=date(2026, 3, 10),
            reference="Bukti", reason="Penarikan dibatalkan setelah pemeriksaan", entries=[],
            expiry_id=withdrawal.expiry_id, expected_digest=withdrawal.digest, void=True)
        post_expiry(user=self.operator, facility_id=self.facility.pk, effective_date=date(2026, 3, 20),
            reference="Bukti", reason="Batch ditarik dari stok",
            entries=[dict(layer_id=first_layer.pk, quantity=2)], request_key=uuid4())
        # Opname adjustments: one reversed in March, one left standing in April.
        from django.db.models import Sum
        from .inventory_models import PuskesmasInventoryBalance

        def shortfall_adjustment(month, reverse):
            held = PuskesmasInventoryBalance.objects.filter(layer__posting__facility=self.facility,
                layer__item=self.item).aggregate(total=Sum("quantity"))["total"]
            zero_use = PuskesmasConsumption.objects.create(facility=self.facility, tahun=2026, bulan=month,
                                                           created_by=self.operator)
            finalize_consumption(user=self.operator, consumption_id=zero_use.pk,
                                 digest=snapshot_digest(zero_use, snapshot(zero_use)))
            count = self.count([self.observation(int(held) - 1)], month=month)
            frozen = self.close(count, self.verifier)
            case = next(row for row in frozen.comparison["rows"] if row["open"])
            target = next(balance.layer for balance in PuskesmasInventoryBalance.objects.filter(
                layer__posting__facility=self.facility, layer__item=self.item, quantity__gt=0
            ).select_related("layer").order_by("pk")
                if (balance.layer.item_id, balance.layer.batch_lot,
                    balance.layer.expiry_date.isoformat() if balance.layer.expiry_date else "") == group_key(case))
            action = self.request(count, "ADJUST", case_key=case["key"], layer_id=target.pk, quantity=1,
                                  incident_date=date(2026, month, 14))
            posting = self.approve(count, action).posting
            if reverse:
                self.approve(count, self.request(count, "REVERSE", reverse_id=action.pk))
            self.close(count, self.verifier if reverse else None)
            return posting

        shortfall_adjustment(3, reverse=True)
        shortfall_adjustment(4, reverse=False)
        # Synthetic postings: fractional quantities and prices, several layers per item, on several
        # facilities and dates (before, inside and after the tested periods).
        base, base_layer = self.synthetic_receipt(self.other, self.item2, date(2026, 1, 15), "2.75",
                                                  "33.333333333333333")
        self.synthetic_receipt(self.other, self.item2, date(2026, 2, 3), "0.25", "1234567890123.123456789012345")
        self.synthetic_receipt(self.other, self.item, date(2026, 3, 5), "11.11", "0.000000000000001")
        self.synthetic_reversal(base, base_layer, date(2026, 2, 20), "-1.25", "40.000000000000007")
        t_base, t_layer = self.synthetic_receipt(self.third, self.item3, date(2025, 3, 9), "5.5", "12.5")
        self.synthetic_receipt(self.third, self.item3, date(2025, 11, 30), "5.55", "12.55")
        self.synthetic_receipt(self.third, self.item, date(2026, 6, 1), "3", "10")
        self.synthetic_reversal(t_base, t_layer, date(2026, 1, 1), "-0.5", "12.5")
        # A posting in an uncovered facility must never surface.
        self.synthetic_receipt(self.uncovered, self.item, date(2026, 1, 10), "9", "9")

    def assert_equivalent(self, ids, year, month, start_month=None):
        legacy_rows, legacy_accounts = legacy_period_rows(ids, year, month, start_month)
        rows, accounts = period_rows(ids, year, month, start_month)
        label = (ids, year, month, start_month)
        self.assertEqual([a.pk for a in accounts], [a.pk for a in legacy_accounts], label)
        self.assertEqual(comparable(rows), comparable(legacy_rows), label)
        # Same Python types and no lazy loading from templates.
        with self.assertNumQueries(0):
            for row in rows:
                row["item"].satuan, row["item"].kategori
                for detail in row["layers"]:
                    self.assertIsInstance(detail["layer"], PuskesmasInventoryLayer)
                    detail["layer"].item.satuan, detail["layer"].item.kategori
                    detail["layer"].posting, detail["layer"].sumber_dana
        return rows

    def test_scenario_exercises_every_classification(self):
        rows, _ = legacy_period_rows(self.facility_ids, 2026, 12, 1)
        by_facility = {}
        for row in rows:
            by_facility.setdefault(row["facility_id"], []).append(row)
        self.assertNotIn(self.uncovered.pk, by_facility)
        self.assertEqual(set(by_facility), {self.facility.pk, self.other.pk, self.third.pk})
        main = by_facility[self.facility.pk][0]
        for kind in ("opening", "receipts", "consumption", "expiry", "adjustment"):
            self.assertNotEqual(main[f"{kind}_quantity"], 0, kind)
        self.assertTrue(main["adjustment_occurred"])
        self.assertGreater(len(main["layers"]), 2)
        # Several items (two with the same name: stable tie-break) in one facility.
        other_rows = by_facility[self.other.pk]
        self.assertGreaterEqual(len(other_rows), 3)
        self.assertEqual(len({row["item"].nama_barang for row in other_rows}), 2)

    def test_all_periods_and_facility_selections_match_legacy(self):
        selections = [self.facility_ids, [self.facility.pk], [self.other.pk], [self.third.pk],
                      [self.uncovered.pk], [self.third.pk, self.facility.pk], list(reversed(self.facility_ids)), []]
        for ids in selections:
            for year, month, start_month in PERIODS:
                with self.subTest(ids=ids, period=(year, month, start_month)):
                    self.assert_equivalent(ids, year, month, start_month)

    def test_opening_on_period_start_versus_earlier_date(self):
        # Opening posted on 2026-01-01: boundary (still opening) for January, earlier for February.
        january = self.assert_equivalent([self.other.pk], 2026, 1)
        february = self.assert_equivalent([self.other.pk], 2026, 2, 1)
        shifted = self.assert_equivalent([self.other.pk], 2026, 2)
        self.assertEqual(sum(row["opening_quantity"] for row in january), Decimal("14"))
        self.assertEqual(sum(row["receipts_quantity"] for row in january), Decimal("2.75"))
        self.assertEqual(sum(row["receipts_quantity"] for row in february), Decimal("3.00"))
        self.assertGreater(sum(row["opening_quantity"] for row in shifted), Decimal("14"))

    def test_reversal_of_synthetic_receipt_moves_into_opening_when_pre_period(self):
        rows = self.assert_equivalent([self.other.pk], 2026, 3)
        self.assertTrue(rows)
        legacy, _ = legacy_period_rows([self.other.pk], 2026, 3)
        self.assertEqual(comparable(rows), comparable(legacy))

    def test_scale_of_decimal_outputs_is_unchanged(self):
        rows, _ = period_rows([self.facility.pk, self.other.pk, self.third.pk], 2026, 3, 2)
        legacy, _ = legacy_period_rows([self.facility.pk, self.other.pk, self.third.pk], 2026, 3, 2)
        for new, old in zip(rows, legacy, strict=True):
            for key in DECIMAL_KEYS:
                self.assertEqual(new[key].as_tuple().exponent, old[key].as_tuple().exponent, key)
            for new_detail, old_detail in zip(new["layers"], old["layers"], strict=True):
                for key in ("quantity", "value"):
                    self.assertEqual(new_detail[key].as_tuple().exponent, old_detail[key].as_tuple().exponent)

    def test_invalid_range_still_rejected(self):
        with self.assertRaises(ValidationError):
            period_rows(self.facility_ids, 2026, 1, 3)

    def test_pre_period_movement_count_does_not_change_query_count(self):
        facility = self.third

        def queries():
            with CaptureQueriesContext(connection) as context:
                period_rows([facility.pk], 2026, 12)
            return len(context)

        baseline = queries()
        # Covered accounts, combined journal statement, and layer details.
        self.assertEqual(baseline, 3)
        for index in range(40):
            _, layer = self.synthetic_receipt(facility, self.item2, date(2026, 1 + index % 6, 1 + index % 27),
                                              f"{index + 1}.25", f"{index + 1}.5")
            self.synthetic_reversal(PuskesmasInventoryPosting.objects.get(pk=layer.posting_id), layer,
                                    date(2026, 7, 1 + index % 20), "-0.25", f"{index}.75")
        self.assertEqual(queries(), baseline)
        self.assert_equivalent([facility.pk], 2026, 12)


class PeriodRowsConcurrencyTests(ConsumptionFixture, TransactionTestCase):
    def test_report_uses_one_ledger_snapshot(self):
        receipt, _, _ = self.receipt(received_date=date(2026, 1, 15))
        self.consumption.entries.all().delete()
        january_digest = snapshot_digest(self.consumption, snapshot(self.consumption))
        february = PuskesmasConsumption.objects.create(
            facility=self.facility, tahun=2026, bulan=2, created_by=self.operator,
        )
        PuskesmasConsumptionEntry.objects.create(
            consumption=february, item=self.item, subunit=self.subunit, quantity=22,
        )
        february_digest = snapshot_digest(february, snapshot(february))

        def post_movements():
            try:
                post_receipt(receipt=receipt, user=self.operator)
                finalize_consumption(
                    user=self.operator, consumption_id=self.consumption.pk, digest=january_digest,
                )
                finalize_consumption(
                    user=self.operator, consumption_id=february.pk, digest=february_digest,
                )
            finally:
                connections.close_all()

        posted = False
        movement_table = connection.ops.quote_name(PuskesmasInventoryMovement._meta.db_table)

        def commit_after_first_movement_query(execute, sql, params, many, context):
            nonlocal posted
            result = execute(sql, params, many, context)
            if not posted and movement_table in sql:
                posted = True
                with ThreadPoolExecutor(max_workers=1) as worker:
                    worker.submit(post_movements).result(timeout=20)
            return result

        ids = [self.facility.pk]
        with connection.execute_wrapper(commit_after_first_movement_query):
            before, _ = period_rows(ids, 2026, 2)
        after, _ = period_rows(ids, 2026, 2)

        self.assertTrue(posted)
        balance_columns = ("opening_quantity", "consumption_quantity", "closing_quantity")
        self.assertEqual(tuple(before[0][field] for field in balance_columns), (20, 0, 20))
        self.assertEqual(tuple(after[0][field] for field in balance_columns), (23, 22, 1))
