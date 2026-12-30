from itertools import groupby
from operator import itemgetter

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Case, F, Q, When
from django.db.models.functions import Coalesce, TruncDate
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.vary import vary_on_headers

from apps.core.date_ranges import local_day_start, through_local_day
from apps.core.decimal_validation import multiply_decimals, sum_decimals
from apps.core.decorators import module_scope_required, perm_required
from apps.core.models import DocumentNumberIssue
from apps.core.query_params import parse_id_param
from apps.core.rate_limits import report_export_ratelimit
from apps.distribution.models import Distribution
from apps.stock.models import Transaction
from apps.users.models import ModuleAccess

from .exports import (
    export_numbering_history_excel,
    export_rekap_excel,
    export_rincian_analysis_excel,
    export_rincian_excel,
)
from .forms import InventoryReportFilterForm, NumberingHistoryFilterForm, RincianReportFilterForm
from .inventory import (
    RINCIAN_COLUMNS, RINCIAN_LAYOUTS, RINCIAN_SORTS, UNKNOWN_FUNDING,
    annotate_inventory_totals, paginate_rincian, rincian_inventory_rows,
)


_PENGELUARAN_REPORT_TAB_URL_NAMES = {
    '': 'reports:pengeluaran',
    Distribution.DistributionType.SPECIAL_REQUEST: 'reports:pengeluaran',
    'ALLOCATION': 'reports:pengeluaran',
    Distribution.DistributionType.LPLPO: 'reports:pengeluaran',
}


@login_required
@perm_required("reports.view_reports")
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
@report_export_ratelimit
@vary_on_headers("HX-Request", "HX-Target")
def reports_index(request):
    form = RincianReportFilterForm(request.GET)
    context = {"form": form, "report_data": [], "report_groups": []}
    output = request.GET.get("format")
    if form.is_valid():
        filters = form.cleaned_data
        start_date, end_date = filters["start_date"], filters["end_date"]
        criteria = {
            "Pencarian": filters["q"] or "—",
            "Lokasi": str(filters["location"] or "Semua Lokasi"),
            "Sumber Dana": form.funding_labels[filters["sumber_dana"]],
            "Kategori": str(filters["category"] or "Semua Kategori"),
            "Urutan": RINCIAN_SORTS[filters["sort"]][0],
        }
        grouped = output in {"excel", "print"} or filters["sort"] == "kategori"
        rows = rincian_inventory_rows(filters, grouped=grouped)
        if output == "excel":
            return export_rincian_excel(rows.iterator(), start_date, end_date, criteria=criteria)
        if output == "excel-analysis":
            return export_rincian_analysis_excel(rows.iterator(), start_date, end_date, criteria)

        applied_query = {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "sort": filters["sort"],
            "layout": filters["layout"],
            "page_size": filters["page_size"],
        }
        if filters["location"]:
            applied_query["location"] = filters["location"].pk
        if filters["category"]:
            applied_query["category"] = filters["category"].pk
        if filters["q"]:
            applied_query["q"] = filters["q"]
        if filters["sumber_dana"]:
            applied_query["sumber_dana"] = filters["sumber_dana"]
        context.update(
            applied_query=applied_query, report_start=start_date, report_end=end_date,
            criteria=criteria, layout=filters["layout"],
        )

        if output == "print":
            context.update(print_mode=True, layout="lengkap")
            report_data = list(rows)
            columns = RINCIAN_COLUMNS
            first_row = 1
        else:
            page = paginate_rincian(rows, filters["page_size"], request.GET.get("page"))
            context.update(
                page_obj=page, page_range=page.paginator.get_elided_page_range(page.number),
            )
            report_data = list(page.object_list)
            layout_types = RINCIAN_LAYOUTS[filters["layout"]][1]
            columns = [
                column for column in RINCIAN_COLUMNS
                if column[2] in layout_types or column[0] == "ending_stock"
            ]
            if filters["layout"] == "operasional":
                columns.insert(1, ("batch_lot", "Identitas Persediaan", "identity"))
            first_row = page.start_index()

        for row_number, row in enumerate(report_data, first_row):
            row["row_number"] = row_number
            row["cells"] = [(kind, row[key], key) for key, _, kind in columns]
        report_groups = (
            [(category or "KATEGORI TIDAK DIKETAHUI", list(group))
             for category, group in groupby(report_data, itemgetter("item__kategori__name"))]
            if grouped else [(None, report_data)]
        )
        context.update(
            report_data=report_data, report_groups=report_groups,
            columns=columns, column_count=len(columns) + 1,
        )

    target = request.headers.get("HX-Target", "").removeprefix("section#")
    if request.headers.get("HX-Request") == "true" and target == "rincian-results":
        return render(request, "reports/_rincian_results.html", context)
    return render(request, "reports/index.html", context)


def _numbering_status_badge(status):
    return (
        'bg-danger-subtle text-danger-emphasis'
        if status == DocumentNumberIssue.Status.VOID
        else 'bg-success-subtle text-success-emphasis'
    )


def _numbering_workflow_url(target):
    if target is None:
        return ''
    route_by_label = {
        'allocation.Allocation': 'allocation:allocation_detail',
        'distribution.Distribution': 'distribution:distribution_detail',
        'procurement.ProcurementContract': 'procurement:contract_detail',
        'procurement.ProcurementAmendment': 'procurement:amendment_detail',
        'recall.Recall': 'recall:recall_detail',
        'expired.Expired': 'expired:expired_detail',
        'stock.StockTransfer': 'stock:transfer_detail',
        'stock_opname.StockOpname': 'stock_opname:opname_detail',
    }
    if target._meta.label == 'receiving.Receiving':
        route_name = (
            'receiving:receiving_plan_detail'
            if target.is_planned
            else 'receiving:receiving_detail'
        )
    else:
        route_name = route_by_label.get(target._meta.label)
    return reverse(route_name, args=[target.pk]) if route_name else ''


NUMBERING_HISTORY_PAGE_SIZE = 50


def _numbering_history_rows(issues):
    """Build display rows for already-fetched issues, resolving targets per content type."""
    targets_by_key = {}
    ids_by_content_type = {}
    for issue in issues:
        ids_by_content_type.setdefault(issue.content_type_id, []).append(issue.object_id)
    processed_content_type_ids = set()
    for issue in issues:
        content_type_id = issue.content_type_id
        if content_type_id in processed_content_type_ids:
            continue
        processed_content_type_ids.add(content_type_id)
        model_class = issue.content_type.model_class()
        if model_class is None:
            continue
        for object_id, target in model_class.objects.in_bulk(
            ids_by_content_type[content_type_id]
        ).items():
            targets_by_key[(content_type_id, object_id)] = target

    history_rows = []
    for issue in issues:
        target = targets_by_key.get((issue.content_type_id, issue.object_id))
        is_void = issue.status == DocumentNumberIssue.Status.VOID
        actor = issue.issued_by
        actor_name = '-'
        if actor is not None:
            actor_name = actor.full_name or actor.username
        void_actor = issue.voided_by
        void_actor_name = 'Pelaku tidak diketahui' if is_void else '-'
        if void_actor is not None:
            void_actor_name = void_actor.full_name or void_actor.username
        target_status = '-'
        if target is not None and hasattr(target, 'get_status_display'):
            target_status = target.get_status_display()

        history_rows.append(
            {
                'document_number': issue.document_number,
                'rule_label': issue.rule_label_snapshot,
                'issue_status': issue.get_status_display(),
                'is_void': is_void,
                'status_badge_class': _numbering_status_badge(issue.status),
                'target_status': target_status,
                'business_date': issue.business_date,
                'period_key': issue.period_key or '-',
                'sequence_value': issue.sequence_value,
                'issued_at': issue.issued_at,
                'issued_by': actor_name,
                'voided_at': issue.voided_at,
                'voided_by': void_actor_name,
                'void_reason': issue.void_reason or (
                    'Alasan tidak diketahui' if is_void else '-'
                ),
                'target_label': issue.target_label,
                'workflow_url': _numbering_workflow_url(target),
            }
        )
    return history_rows


@login_required
@perm_required('reports.view_reports')
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
@report_export_ratelimit
def reports_numbering_history(request):
    # The page number is not a filter: a bare ?page=N keeps the default filters.
    filter_data = request.GET.copy()
    filter_data.pop('page', None)
    form = NumberingHistoryFilterForm(
        filter_data or NumberingHistoryFilterForm.get_default_initial()
    )
    history_rows = []
    history_total = 0
    history_page = None
    history_page_range = ()
    applied_query = {}
    selected_rule_label = ''
    output = request.GET.get('format')
    print_mode = output == 'print'

    if form.is_valid():
        rule_key = form.cleaned_data.get('rule_key')
        year = form.cleaned_data.get('year')
        applied_query['year'] = year
        selected_rule_label = dict(form.fields['rule_key'].choices).get(
            rule_key,
            '',
        )

        qs = (
            DocumentNumberIssue.objects.select_related(
                'rule', 'content_type', 'issued_by', 'voided_by'
            )
            .filter(business_date__year=year)
            .order_by(
                '-business_date',
                F('issued_at').desc(nulls_last=True),
                '-id',
            )
        )

        if rule_key:
            applied_query['rule_key'] = rule_key
            qs = qs.filter(rule__key=rule_key)

        if output == 'excel' or print_mode:
            # Exports and the print view always contain every filtered row.
            history_rows = _numbering_history_rows(list(qs))
            for number, row in enumerate(history_rows, 1):
                row['row_number'] = number
            history_total = len(history_rows)
            if output == 'excel' and history_rows:
                return export_numbering_history_excel(
                    history_rows,
                    year,
                    selected_rule_label,
                )
        else:
            paginator = Paginator(qs, NUMBERING_HISTORY_PAGE_SIZE)
            history_page = paginator.get_page(request.GET.get('page'))
            history_page_range = tuple(
                paginator.get_elided_page_range(history_page.number, on_each_side=2, on_ends=1)
            )
            history_total = paginator.count
            history_rows = _numbering_history_rows(list(history_page.object_list))
            for number, row in enumerate(history_rows, history_page.start_index()):
                row['row_number'] = number

    context = {
        'form': form,
        'history_rows': history_rows,
        'history_total': history_total,
        'history_page': history_page,
        'history_page_range': history_page_range,
        'applied_query': applied_query,
        'print_mode': print_mode,
        'selected_rule_label': selected_rule_label,
    }
    return render(request, 'reports/numbering_history.html', context)

@login_required
@perm_required('reports.view_reports')
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
@report_export_ratelimit
def reports_rekap(request):
    from apps.items.models import FundingSource
    from decimal import Decimal

    form = InventoryReportFilterForm(request.GET or InventoryReportFilterForm.get_default_initial())

    all_sumber_dana = FundingSource.objects.filter(is_active=True).order_by('code')

    funding_ids = map(parse_id_param, request.GET.getlist('sumber_dana'))
    selected_sd_ids = [funding_id for funding_id in funding_ids if funding_id is not None]

    rekap_data = []
    grand_totals = {
        'saldo_awal': Decimal('0'),
        'nilai_terima': Decimal('0'),
        'nilai_distribusi': Decimal('0'),
        'nilai_ed': Decimal('0'),
        'saldo_akhir': Decimal('0'),
    }

    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')

        base_qs = Transaction.objects.all()
        if selected_sd_ids:
            base_qs = base_qs.filter(sumber_dana_id__in=selected_sd_ids)
        categories = base_qs.values(
            'sumber_dana_id',
            'sumber_dana__name',
            'item__kategori_id',
            'item__kategori__name',
            'item__kategori__sort_order',
        )
        qs = annotate_inventory_totals(categories, start_date, end_date, by_value=True).order_by(
            'sumber_dana__name', 'sumber_dana_id', 'item__kategori__sort_order', 'item__kategori__name'
        )

        # Group data by sumber_dana for template rendering
        sd_groups = {}
        for row in qs:
            sd_name = row['sumber_dana__name'] or 'TIDAK DIKETAHUI'
            sd_id = row['sumber_dana_id']
            detail_query = {
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'sumber_dana': sd_id if sd_id is not None else UNKNOWN_FUNDING,
                'layout': 'audit',
            }
            if sd_id not in sd_groups:
                sd_groups[sd_id] = {
                    'sd_id': sd_id,
                    'sd_name': sd_name,
                    'detail_url': reverse('reports:index', query=detail_query),
                    'categories': [],
                    'subtotal_saldo_awal': Decimal('0'),
                    'subtotal_nilai_terima': Decimal('0'),
                    'subtotal_nilai_distribusi': Decimal('0'),
                    'subtotal_nilai_ed': Decimal('0'),
                    'subtotal_saldo_akhir': Decimal('0'),
                }

            saldo_awal = row['initial_stock'] or Decimal('0')
            nilai_terima = row['received'] or Decimal('0')
            nilai_distribusi = row['distributed'] or Decimal('0')
            nilai_ed = row['expired'] or Decimal('0')
            negative_nilai_distribusi = multiply_decimals(
                nilai_distribusi, Decimal("-1")
            )
            negative_nilai_ed = multiply_decimals(nilai_ed, Decimal("-1"))
            saldo_akhir = sum_decimals(
                [saldo_awal, nilai_terima, negative_nilai_distribusi, negative_nilai_ed]
            )

            # Skip zero rows
            if saldo_awal == 0 and nilai_terima == 0 and nilai_distribusi == 0 and nilai_ed == 0:
                continue

            category_row = {
                'kategori': row['item__kategori__name'] or 'Lainnya',
                'detail_url': reverse('reports:index', query={
                    **detail_query, 'category': row['item__kategori_id'],
                }),
                'saldo_awal': saldo_awal,
                'nilai_terima': nilai_terima,
                'nilai_distribusi': nilai_distribusi,
                'nilai_ed': nilai_ed,
                'saldo_akhir': saldo_akhir,
            }
            group = sd_groups[sd_id]
            group['categories'].append(category_row)

            # Accumulate subtotals
            group['subtotal_saldo_awal'] = sum_decimals(
                [group['subtotal_saldo_awal'], saldo_awal]
            )
            group['subtotal_nilai_terima'] = sum_decimals(
                [group['subtotal_nilai_terima'], nilai_terima]
            )
            group['subtotal_nilai_distribusi'] = sum_decimals(
                [group['subtotal_nilai_distribusi'], nilai_distribusi]
            )
            group['subtotal_nilai_ed'] = sum_decimals(
                [group['subtotal_nilai_ed'], nilai_ed]
            )
            group['subtotal_saldo_akhir'] = sum_decimals(
                [group['subtotal_saldo_akhir'], saldo_akhir]
            )

        # Build final list and grand totals
        for group in sd_groups.values():
            if group['categories']:
                rekap_data.append(group)
                grand_totals['saldo_awal'] = sum_decimals(
                    [grand_totals['saldo_awal'], group['subtotal_saldo_awal']]
                )
                grand_totals['nilai_terima'] = sum_decimals(
                    [grand_totals['nilai_terima'], group['subtotal_nilai_terima']]
                )
                grand_totals['nilai_distribusi'] = sum_decimals(
                    [grand_totals['nilai_distribusi'], group['subtotal_nilai_distribusi']]
                )
                grand_totals['nilai_ed'] = sum_decimals(
                    [grand_totals['nilai_ed'], group['subtotal_nilai_ed']]
                )
                grand_totals['saldo_akhir'] = sum_decimals(
                    [grand_totals['saldo_akhir'], group['subtotal_saldo_akhir']]
                )

    # Excel export path
    if request.GET.get('format') == 'excel' and rekap_data:
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        return export_rekap_excel(rekap_data, grand_totals, start_date, end_date)

    context = {
        'form': form,
        'rekap_data': rekap_data,
        'grand_totals': grand_totals,
        'all_sumber_dana': all_sumber_dana,
        'selected_sd_ids': selected_sd_ids,
    }
    return render(request, 'reports/rekap.html', context)

@login_required
@perm_required('reports.view_reports')
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
@report_export_ratelimit
def reports_penerimaan_hibah(request):
    from apps.receiving.models import ReceivingItem
    from .exports import export_penerimaan_hibah_excel

    form = InventoryReportFilterForm(request.GET or InventoryReportFilterForm.get_default_initial())
    report_data = []

    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')

        completed_statuses = ['RECEIVED', 'CLOSED', 'VERIFIED']

        qs = ReceivingItem.objects.filter(
            receiving__receiving_type='GRANT',
            receiving__receiving_date__range=[start_date, end_date],
            receiving__status__in=completed_statuses,
        ).select_related(
            'receiving', 'receiving__sumber_dana', 'item', 'item__satuan',
        ).order_by(
            'receiving__receiving_date', 'receiving__document_number', 'item__nama_barang',
        )

        for ri in qs:
            report_data.append({
                'document_number': ri.receiving.document_number,
                'receiving_date': ri.receiving.receiving_date,
                'grant_origin': ri.receiving.grant_origin,
                'sumber_dana': ri.receiving.sumber_dana.name if ri.receiving.sumber_dana else '-',
                'nama_barang': ri.item.nama_barang,
                'satuan': ri.item.satuan.name if ri.item.satuan else '-',
                'batch_lot': ri.batch_lot,
                'expiry_date': ri.expiry_date,
                'unit_price': ri.unit_price,
                'quantity': ri.quantity,
                'total_price': multiply_decimals(ri.quantity, ri.unit_price),
            })

        if request.GET.get('format') == 'excel' and report_data:
            return export_penerimaan_hibah_excel(report_data, start_date, end_date)

    total_quantity = sum(r['quantity'] for r in report_data)
    total_value = sum_decimals(r['total_price'] for r in report_data)

    context = {
        'form': form,
        'report_data': report_data,
        'total_quantity': total_quantity,
        'total_value': total_value,
    }
    return render(request, 'reports/penerimaan_hibah.html', context)

@login_required
@perm_required('reports.view_reports')
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
@report_export_ratelimit
def reports_pengadaan(request):
    from apps.receiving.models import ReceivingItem
    from .exports import export_pengadaan_excel

    form = InventoryReportFilterForm(request.GET or InventoryReportFilterForm.get_default_initial())
    report_data = []

    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')

        completed_statuses = ['PARTIAL', 'RECEIVED', 'CLOSED', 'VERIFIED']

        qs = ReceivingItem.objects.annotate(
            actual_receiving_date=Coalesce(
                TruncDate('received_at'),
                F('receiving__receiving_date'),
            )
        ).filter(
            # Same rows as filtering the Coalesce(TruncDate(received_at), receiving_date)
            # annotation by date, expressed as a sargable range on received_at.
            (Q(received_at__gte=local_day_start(start_date))
             & through_local_day("received_at", end_date))
            | Q(
                received_at__isnull=True,
                receiving__receiving_date__range=[start_date, end_date],
            ),
            receiving__receiving_type='PROCUREMENT',
            receiving__status__in=completed_statuses,
        ).select_related(
            'receiving', 'receiving__supplier', 'receiving__sumber_dana', 'receiving__contract',
            'item', 'item__satuan',
        ).order_by(
            'actual_receiving_date', 'receiving__document_number', 'item__nama_barang',
        )

        for ri in qs:
            report_data.append({
                'document_number': ri.receiving.document_number,
                'receiving_date': ri.actual_receiving_date,
                'supplier': ri.receiving.supplier.name if ri.receiving.supplier else '-',
                'contract_document_number': ri.receiving.contract.document_number if getattr(ri.receiving, 'contract', None) else '-',
                'sumber_dana': ri.receiving.sumber_dana.name if ri.receiving.sumber_dana else '-',
                'nama_barang': ri.item.nama_barang,
                'satuan': ri.item.satuan.name if ri.item.satuan else '-',
                'batch_lot': ri.batch_lot,
                'expiry_date': ri.expiry_date,
                'unit_price': ri.unit_price,
                'quantity': ri.quantity,
                'total_price': multiply_decimals(ri.quantity, ri.unit_price),
            })

        if request.GET.get('format') == 'excel' and report_data:
            return export_pengadaan_excel(report_data, start_date, end_date)

    total_quantity = sum(r['quantity'] for r in report_data)
    total_value = sum_decimals(r['total_price'] for r in report_data)

    context = {
        'form': form,
        'report_data': report_data,
        'total_quantity': total_quantity,
        'total_value': total_value,
    }
    return render(request, 'reports/pengadaan.html', context)

@login_required
@perm_required('reports.view_reports')
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
@report_export_ratelimit
def reports_kadaluarsa(request):
    from apps.expired.models import ExpiredItem
    from .exports import export_kadaluarsa_excel

    form = InventoryReportFilterForm(request.GET or InventoryReportFilterForm.get_default_initial())
    report_data = []

    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')

        qs = ExpiredItem.objects.filter(
            expired__report_date__range=[start_date, end_date],
            expired__status='DISPOSED',
        ).select_related(
            'expired', 'item', 'item__satuan', 'stock', 'stock__sumber_dana',
        ).order_by(
            'expired__report_date', 'expired__document_number', 'item__nama_barang',
        )

        for ei in qs:
            unit_price = ei.stock.unit_price if ei.stock else 0
            report_data.append({
                'document_number': ei.expired.document_number,
                'report_date': ei.expired.report_date,
                'nama_barang': ei.item.nama_barang,
                'satuan': ei.item.satuan.name if ei.item.satuan else '-',
                'batch_lot': ei.stock.batch_lot if ei.stock else '-',
                'expiry_date': ei.stock.expiry_date if ei.stock else None,
                'sumber_dana': ei.stock.sumber_dana.name if ei.stock and ei.stock.sumber_dana else '-',
                'unit_price': unit_price,
                'quantity': ei.quantity,
                'total_price': multiply_decimals(ei.quantity, unit_price),
                'notes': ei.notes,
            })

        if request.GET.get('format') == 'excel' and report_data:
            return export_kadaluarsa_excel(report_data, start_date, end_date)

    total_quantity = sum(r['quantity'] for r in report_data)
    total_value = sum_decimals(r['total_price'] for r in report_data)

    context = {
        'form': form,
        'report_data': report_data,
        'total_quantity': total_quantity,
        'total_value': total_value,
    }
    return render(request, 'reports/kadaluarsa.html', context)

@login_required
@perm_required('reports.view_reports')
@module_scope_required(ModuleAccess.Module.REPORTS, ModuleAccess.Scope.VIEW)
def reports_pengeluaran(request):
    return render_pengeluaran_report(request)


@report_export_ratelimit
def render_pengeluaran_report(
    request,
    *,
    forced_distribution_type='',
    base_report_url_name='reports:pengeluaran',
    tab_url_names=None,
):
    from apps.distribution.models import DistributionItem
    from .forms import PengeluaranReportFilterForm
    from .exports import export_pengeluaran_excel

    initial_data = PengeluaranReportFilterForm.get_default_initial()
    effective_querydict = request.GET.copy()
    for key, value in initial_data.items():
        if not effective_querydict.get(key):
            effective_querydict[key] = value
    if forced_distribution_type:
        effective_querydict['distribution_type'] = forced_distribution_type

    form = PengeluaranReportFilterForm(effective_querydict)
    report_data = []
    active_distribution_type = forced_distribution_type or effective_querydict.get('distribution_type', '') or ''
    selected_distribution_type_label = dict(
        PengeluaranReportFilterForm.base_fields['distribution_type'].choices
    ).get(active_distribution_type, 'Semua Distribusi')
    selected_facility_name = 'Semua Fasilitas'

    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        distribution_type = forced_distribution_type or form.cleaned_data.get('distribution_type')
        facility = form.cleaned_data.get('facility')
        selected_facility_name = facility.name if facility else 'Semua Fasilitas'
        active_distribution_type = distribution_type or ''
        selected_distribution_type_label = dict(form.fields['distribution_type'].choices).get(
            active_distribution_type,
            'Semua Distribusi',
        )

        qs = DistributionItem.objects.filter(
            distribution__status=Distribution.Status.DISTRIBUTED,
        ).annotate(
            report_date=Case(
                When(
                    distribution__import_batch__isnull=False,
                    then=F('distribution__distributed_date'),
                ),
                default=F('distribution__request_date'),
            ),
        ).filter(
            report_date__range=(start_date, end_date),
        ).select_related(
            'distribution', 'distribution__facility',
            'item', 'item__satuan', 'stock', 'stock__sumber_dana',
        ).order_by(
            'report_date', 'distribution__document_number', 'item__nama_barang',
        )

        if facility:
            qs = qs.filter(distribution__facility=facility)

        if distribution_type == 'ALLOCATION':
            qs = qs.filter(distribution__allocation__isnull=False)
        elif distribution_type:
            qs = qs.filter(distribution__distribution_type=distribution_type)

        for di in qs:
            qty = di.quantity_approved if di.quantity_approved is not None else di.quantity_requested
            unit_price = di.stock.unit_price if di.stock else 0
            report_data.append({
                'document_number': di.distribution.document_number,
                'report_date': di.report_date,
                'facility_name': di.distribution.facility.name if di.distribution.facility else '-',
                'nama_barang': di.item.nama_barang,
                'satuan': di.item.satuan.name if di.item.satuan else '-',
                'batch_lot': di.stock.batch_lot if di.stock else '-',
                'expiry_date': di.stock.expiry_date if di.stock else None,
                'sumber_dana': di.stock.sumber_dana.name if di.stock and di.stock.sumber_dana else '-',
                'unit_price': unit_price,
                'quantity': qty,
                'total_price': multiply_decimals(qty, unit_price),
            })

        if request.GET.get('format') == 'excel' and report_data:
            return export_pengeluaran_excel(
                report_data,
                start_date,
                end_date,
                selected_facility_name,
                selected_distribution_type_label,
            )

    if tab_url_names is None:
        tab_url_names = _PENGELUARAN_REPORT_TAB_URL_NAMES

    tab_choices = PengeluaranReportFilterForm.base_fields['distribution_type'].choices
    tab_base_params = effective_querydict.copy()
    tab_base_params.pop('format', None)
    tab_base_params.pop('distribution_type', None)
    tabs = []
    for value, label in tab_choices:
        tab_params = tab_base_params.copy()
        if value:
            tab_params['distribution_type'] = value
        tab_url = reverse(tab_url_names.get(value, base_report_url_name))
        encoded_params = tab_params.urlencode()
        if encoded_params:
            tab_url = f'{tab_url}?{encoded_params}'
        tabs.append(
            {
                'value': value,
                'label': label,
                'url': tab_url,
                'active': value == active_distribution_type,
            }
        )

    total_quantity = sum(r['quantity'] for r in report_data)
    total_value = sum_decimals(r['total_price'] for r in report_data)

    context = {
        'form': form,
        'report_data': report_data,
        'total_quantity': total_quantity,
        'total_value': total_value,
        'tabs': tabs,
        'active_distribution_type': active_distribution_type,
        'selected_distribution_type_label': selected_distribution_type_label,
        'selected_facility_name': selected_facility_name,
        'base_report_url_name': base_report_url_name,
    }
    return render(request, 'reports/pengeluaran.html', context)
