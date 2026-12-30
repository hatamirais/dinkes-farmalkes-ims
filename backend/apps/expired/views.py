from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from datetime import timedelta

from apps.core.query_params import clean_search_term, parse_id_param
from apps.core.decorators import module_scope_required, perm_required
from apps.core.models import DocumentNumberRule
from apps.core.expiry_monitoring import expiry_display, expiry_levels, expiry_level_filter
from apps.core.numbering import issue_document_number, void_document_number
from apps.items.models import Location
from apps.stock.models import Stock
from apps.users.access import (
    can_approve_module_change,
    can_approve_workflow,
    get_delegated_signature,
    has_authority_exercise,
    has_module_scope,
    record_authority_exercise,
    resolve_approval_authority,
)
from apps.users.models import ModuleAccess, User

from .forms import ExpiredAuditReportFilterForm, ExpiredForm, ExpiredItemFormSet
from .models import Expired, ExpiredItem
from .services import (
    ExpiredWorkflowError,
    build_expired_audit_report,
    execute_expired_verification,
    export_expired_audit_report_csv,
)


def _build_expired_audit_filter_form(request):
    if request.GET:
        return ExpiredAuditReportFilterForm(request.GET)
    return ExpiredAuditReportFilterForm(
        initial=ExpiredAuditReportFilterForm.get_default_initial()
    )


def _can_approve_expired_actions(user):
    return can_approve_workflow(
        user,
        ModuleAccess.Module.EXPIRED,
    )


def _can_dispose_expired_actions(user):
    if not getattr(user, "is_authenticated", False):
        return False

    if user.role not in {User.Role.ADMIN, User.Role.KEPALA, User.Role.GUDANG}:
        return False

    return has_module_scope(
        user,
        ModuleAccess.Module.EXPIRED,
        ModuleAccess.Scope.OPERATE,
    )


@login_required
def expired_list(request):
    queryset = Expired.objects.select_related("created_by").order_by("-report_date")
    audit_form = _build_expired_audit_filter_form(request)

    search = clean_search_term(request.GET.get("q", ""))
    if search:
        queryset = queryset.filter(document_number__icontains=search)

    status = clean_search_term(request.GET.get("status"), 50)
    if status:
        queryset = queryset.filter(status=status)

    paginator = Paginator(queryset, 25)
    items = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "expired/expired_list.html",
        {
            "expired_items": items,
            "search": search,
            "selected_status": status or "",
            "status_choices": Expired.Status.choices,
            "audit_form": audit_form,
        },
    )


@login_required
@perm_required("expired.add_expired")
def expired_create(request):
    if request.method == "POST":
        form = ExpiredForm(request.POST)
        formset = ExpiredItemFormSet(request.POST, prefix="items")

        if form.is_valid() and formset.is_valid():
            expired_doc = form.save(commit=False)
            expired_doc.created_by = request.user
            expired_doc.status = Expired.Status.DRAFT
            expired_doc.save()

            formset.instance = expired_doc
            formset.save()

            messages.success(
                request,
                "Draft dokumen kedaluwarsa berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan.",
            )
            return redirect("expired:expired_detail", pk=expired_doc.pk)
    else:
        form = ExpiredForm()
        stock_ids_param = request.GET.get("stocks", "").strip()
        initial_rows = []
        if stock_ids_param:
            stock_ids = [
                parsed
                for parsed in (
                    parse_id_param(v) for v in stock_ids_param.split(",")[:200]
                )
                if parsed is not None
            ]

            selected_stocks = (
                Stock.objects.filter(pk__in=stock_ids)
                .select_related("item")
                .filter(quantity__gt=F("reserved"))
                .annotate(
                    pending_quantity=Coalesce(
                        Sum(
                            "expired_items__quantity",
                            filter=Q(
                                expired_items__expired__status=Expired.Status.SUBMITTED
                            ),
                        ),
                        Value(0),
                        output_field=DecimalField(max_digits=12, decimal_places=2),
                    ),
                    actionable_quantity=ExpressionWrapper(
                        F("quantity") - F("reserved") - F("pending_quantity"),
                        output_field=DecimalField(max_digits=12, decimal_places=2),
                    ),
                )
            )
            for stock in selected_stocks:
                if stock.actionable_quantity <= 0:
                    continue
                initial_rows.append(
                    {
                        "item": stock.item_id,
                        "stock": stock.id,
                        "quantity": stock.actionable_quantity,
                    }
                )

        formset = ExpiredItemFormSet(prefix="items", initial=initial_rows)
        if initial_rows:
            formset.extra = len(initial_rows)

    return render(
        request,
        "expired/expired_form.html",
        {
            "form": form,
            "formset": formset,
            "title": "Buat Dokumen Expired",
            "is_edit": False,
        },
    )


@login_required
@perm_required("expired.view_expired")
def expired_alerts(request):
    """Monitoring stok kedaluwarsa/mendekati kedaluwarsa yang belum diproses."""
    today = timezone.now().date()
    threshold = today + timedelta(days=90)

    queryset = (
        Stock.objects.select_related(
            "item", "item__kategori", "location", "sumber_dana"
        )
        .filter(quantity__gt=F("reserved"))
        .filter(expiry_date__isnull=False, expiry_date__lte=threshold)
        .annotate(
            pending_quantity=Coalesce(
                Sum(
                    "expired_items__quantity",
                    filter=Q(expired_items__expired__status=Expired.Status.SUBMITTED),
                ),
                Value(0),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
            available_qty=ExpressionWrapper(
                F("quantity") - F("reserved"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
            actionable_quantity=ExpressionWrapper(
                F("quantity") - F("reserved") - F("pending_quantity"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        )
    )

    search = clean_search_term(request.GET.get("q", ""))
    if search:
        queryset = queryset.filter(
            Q(item__kode_barang__icontains=search)
            | Q(item__nama_barang__icontains=search)
            | Q(item__kategori__name__icontains=search)
            | Q(batch_lot__icontains=search)
        )

    location_id = parse_id_param(request.GET.get("location"))
    location = str(location_id) if location_id else ""
    if location_id:
        queryset = queryset.filter(location_id=location_id)

    level = request.GET.get("level", "all").strip()
    queryset = queryset.filter(expiry_level_filter("expiry_date", level, today))

    pending_only = request.GET.get("pending", "1") == "1"
    if pending_only:
        queryset = queryset.filter(actionable_quantity__gt=0)

    sort = request.GET.get("sort", "expiry").strip()
    direction = request.GET.get("dir", "asc").strip().lower()
    sort_map = {
        "code": "item__kode_barang",
        "name": "item__nama_barang",
        "category": "item__kategori__name",
        "batch": "batch_lot",
        "location": "location__name",
        "expiry": "expiry_date",
        "available": "available_qty",
        "processed": "pending_quantity",
    }
    sort_field = sort_map.get(sort, "expiry_date")
    if direction == "desc":
        sort_field = f"-{sort_field}"

    queryset = queryset.order_by(
        sort_field, "expiry_date", "item__nama_barang", "batch_lot"
    )

    base_params = request.GET.copy()

    def _build_sort_url(sort_key):
        params = base_params.copy()
        params.pop("page", None)
        if sort == sort_key:
            params["dir"] = "desc" if direction == "asc" else "asc"
        else:
            params["sort"] = sort_key
            params["dir"] = "asc"
        return f"?{params.urlencode()}"

    sort_urls = {
        "code": _build_sort_url("code"),
        "name": _build_sort_url("name"),
        "category": _build_sort_url("category"),
        "batch": _build_sort_url("batch"),
        "location": _build_sort_url("location"),
        "expiry": _build_sort_url("expiry"),
        "available": _build_sort_url("available"),
        "processed": _build_sort_url("processed"),
    }

    rows = []
    for stock in queryset:
        rows.append(
            {
                "stock": stock,
                "available": stock.available_qty,
                "pending_quantity": stock.pending_quantity,
                "actionable": max(stock.actionable_quantity, 0),
                **expiry_display(stock.expiry_date, today),
            }
        )

    paginator = Paginator(rows, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    locations = []
    for loc in Location.objects.filter(is_active=True).order_by("code"):
        locations.append(
            {
                "id": loc.id,
                "name": loc.name,
                "selected": "selected" if location == str(loc.id) else "",
            }
        )

    return render(
        request,
        "expired/expired_alerts.html",
        {
            "items": page_obj,
            "search": search,
            "locations": locations,
            "selected_location": location,
            "selected_level": level,
            "expiry_levels": expiry_levels(90),
            "pending_only": pending_only,
            "selected_sort": sort,
            "selected_dir": direction,
            "sort_urls": sort_urls,
            "today": today,
        },
    )


@login_required
@perm_required("expired.change_expired")
def expired_edit(request, pk):
    expired_doc = get_object_or_404(Expired, pk=pk)

    if request.method == "POST":
        with transaction.atomic():
            expired_doc = Expired.objects.select_for_update().get(pk=pk)
            if expired_doc.status not in (
                Expired.Status.DRAFT,
                Expired.Status.SUBMITTED,
            ):
                messages.error(request, "Hanya dokumen Draft/Diajukan yang dapat diubah.")
                return redirect("expired:expired_detail", pk=expired_doc.pk)

            form = ExpiredForm(request.POST, instance=expired_doc)
            formset = ExpiredItemFormSet(
                request.POST, instance=expired_doc, prefix="items"
            )

            if form.is_valid() and formset.is_valid():
                form.save()
                formset.save()
                messages.success(
                    request,
                    f"Dokumen {expired_doc.document_number or 'draft'} berhasil diperbarui.",
                )
                return redirect("expired:expired_detail", pk=expired_doc.pk)
    else:
        if expired_doc.status not in (Expired.Status.DRAFT, Expired.Status.SUBMITTED):
            messages.error(request, "Hanya dokumen Draft/Diajukan yang dapat diubah.")
            return redirect("expired:expired_detail", pk=expired_doc.pk)
        form = ExpiredForm(instance=expired_doc)
        formset = ExpiredItemFormSet(instance=expired_doc, prefix="items")

    return render(
        request,
        "expired/expired_form.html",
        {
            "form": form,
            "formset": formset,
            "title": f"Edit Dokumen {expired_doc.document_number or 'draft'}",
            "is_edit": True,
            "expired_doc": expired_doc,
        },
    )


@login_required
def expired_detail(request, pk):
    expired_doc = get_object_or_404(
        Expired.objects.select_related("created_by", "verified_by", "disposed_by"),
        pk=pk,
    )
    items = expired_doc.items.select_related(
        "item",
        "item__satuan",
        "stock",
        "stock__location",
        "stock__sumber_dana",
    )

    return render(
        request,
        "expired/expired_detail.html",
        {
            "expired_doc": expired_doc,
            "items": items,
            "can_approve_expired_actions": _can_approve_expired_actions(request.user),
            "can_dispose_expired_actions": _can_dispose_expired_actions(request.user),
            "can_step_back_to_verified": (
                expired_doc.status == Expired.Status.DISPOSED
                and can_approve_module_change(
                    request.user, ModuleAccess.Module.EXPIRED, "expired.change_expired"
                )
            ),
        },
    )


@login_required
def expired_print(request, pk):
    expired_doc = get_object_or_404(
        Expired.objects.select_related("created_by", "verified_by", "disposed_by"),
        pk=pk,
    )
    items = list(
        expired_doc.items.select_related(
            "item",
            "item__satuan",
            "stock",
            "stock__location",
            "stock__sumber_dana",
        )
    )
    total_quantity = sum((item.quantity for item in items), Decimal("0"))

    return render(
        request,
        "expired/expired_print.html",
        {
            "expired_doc": expired_doc,
            "items": items,
            "total_quantity": total_quantity,
            "print_date": timezone.now(),
            "delegated_signature": get_delegated_signature(
                expired_doc,
                action="verify",
                actor=expired_doc.verified_by,
                exercised_at=expired_doc.verified_at,
            ),
        },
    )


@login_required
@perm_required("expired.view_expired")
def expired_audit_report(request):
    form = _build_expired_audit_filter_form(request)
    if not form.is_valid():
        messages.error(request, "Filter laporan audit kedaluwarsa tidak valid.")
        return redirect("expired:expired_list")

    export_format = clean_search_term(request.GET.get("format", "")).lower()
    if export_format not in {"csv", "print"}:
        return HttpResponseBadRequest("Format export tidak valid.")

    report_data = build_expired_audit_report(form.cleaned_data)
    if export_format == "csv":
        return export_expired_audit_report_csv(report_data)

    kepala_instalasi = (
        User.objects.filter(role=User.Role.KEPALA, is_active=True)
        .order_by("full_name", "username")
        .first()
    )

    return render(
        request,
        "expired/expired_audit_report_print.html",
        {
            "report_data": report_data,
            "filters": form.cleaned_data,
            "generated_at": timezone.now(),
            "generated_by": request.user,
            "kepala_instalasi": kepala_instalasi,
        },
    )


@login_required
@perm_required("expired.change_expired")
def expired_submit(request, pk):
    expired_doc = get_object_or_404(Expired, pk=pk)
    if request.method != "POST":
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status != Expired.Status.DRAFT:
        messages.error(request, "Hanya dokumen Draft yang dapat diajukan.")
        return redirect("expired:expired_detail", pk=pk)

    if not expired_doc.items.exists():
        messages.error(request, "Tambahkan minimal 1 item sebelum mengajukan dokumen.")
        return redirect("expired:expired_detail", pk=pk)

    try:
        with transaction.atomic():
            expired_doc = Expired.objects.select_for_update().get(pk=expired_doc.pk)
            issue_document_number(
                DocumentNumberRule.Key.EXPIRED,
                business_date=expired_doc.report_date,
                target=expired_doc,
                actor=request.user,
            )
            expired_doc.status = Expired.Status.SUBMITTED
            expired_doc.save(update_fields=["status", "updated_at"])
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
        return redirect("expired:expired_detail", pk=pk)
    messages.success(
        request, f"Dokumen {expired_doc.document_number} berhasil diajukan."
    )
    return redirect("expired:expired_detail", pk=pk)


@login_required
@perm_required("expired.change_expired")
@module_scope_required(ModuleAccess.Module.EXPIRED, ModuleAccess.Scope.APPROVE)
def expired_verify(request, pk):
    if not _can_approve_expired_actions(request.user):
        raise PermissionDenied("Anda tidak memiliki izin untuk memverifikasi dokumen ini.")

    expired_doc = get_object_or_404(Expired, pk=pk)
    if request.method != "POST":
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status != Expired.Status.SUBMITTED:
        messages.error(
            request, "Hanya dokumen berstatus Diajukan yang dapat diverifikasi."
        )
        return redirect("expired:expired_detail", pk=pk)

    try:
        with transaction.atomic():
            decision = resolve_approval_authority(
                request.user,
                ModuleAccess.Module.EXPIRED,
                role_gated=True,
                for_update=True,
            )
            if not decision.allowed:
                raise PermissionDenied(
                    "Hanya Kepala Instalasi, Admin, atau Plh. yang berwenang dapat memverifikasi dokumen ini."
                )
            expired_doc = execute_expired_verification(expired_doc, decision.actor)
            record_authority_exercise(
                decision,
                actor=decision.actor,
                module=ModuleAccess.Module.EXPIRED,
                action="verify",
                target=expired_doc,
                exercised_at=expired_doc.verified_at,
            )
    except ExpiredWorkflowError as exc:
        messages.error(request, str(exc))
        return redirect("expired:expired_detail", pk=pk)

    messages.success(
        request,
        f"Dokumen {expired_doc.document_number} berhasil diverifikasi dan stok diperbarui.",
    )
    return redirect("expired:expired_detail", pk=pk)


@login_required
@perm_required("expired.change_expired")
@module_scope_required(ModuleAccess.Module.EXPIRED, ModuleAccess.Scope.OPERATE)
def expired_dispose(request, pk):
    if not _can_dispose_expired_actions(request.user):
        raise PermissionDenied(
            "Anda tidak memiliki izin untuk menandai dokumen ini sebagai dimusnahkan."
        )

    expired_doc = get_object_or_404(Expired, pk=pk)
    if request.method != "POST":
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status != Expired.Status.VERIFIED:
        messages.error(
            request, "Hanya dokumen terverifikasi yang dapat ditandai dimusnahkan."
        )
        return redirect("expired:expired_detail", pk=pk)

    expired_doc.status = Expired.Status.DISPOSED
    expired_doc.disposed_by = request.user
    expired_doc.disposed_at = timezone.now()
    expired_doc.save(
        update_fields=["status", "disposed_by", "disposed_at", "updated_at"]
    )
    messages.success(
        request, f"Dokumen {expired_doc.document_number} ditandai dimusnahkan."
    )
    return redirect("expired:expired_detail", pk=pk)


@login_required
@perm_required("expired.change_expired")
def expired_reset_to_draft(request, pk):
    expired_doc = get_object_or_404(Expired, pk=pk)
    if request.method != "POST":
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status == Expired.Status.SUBMITTED:
        expired_doc.status = Expired.Status.DRAFT
        expired_doc.save(update_fields=["status", "updated_at"])
        messages.success(
            request,
            f"Dokumen {expired_doc.document_number} dikembalikan ke Draft.",
        )
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status in {Expired.Status.VERIFIED, Expired.Status.DISPOSED}:
        messages.error(
            request,
            "Dokumen yang sudah memotong stok tidak dapat dikembalikan ke Draft.",
        )
        return redirect("expired:expired_detail", pk=pk)

    messages.error(request, "Status dokumen saat ini tidak dapat dikembalikan ke Draft.")
    return redirect("expired:expired_detail", pk=pk)


@login_required
@perm_required("expired.change_expired")
def expired_step_back(request, pk):
    expired_doc = get_object_or_404(Expired, pk=pk)
    if request.method != "POST":
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status == Expired.Status.SUBMITTED:
        expired_doc.status = Expired.Status.DRAFT
        expired_doc.save(update_fields=["status", "updated_at"])
    elif expired_doc.status == Expired.Status.DISPOSED:
        if not can_approve_module_change(
            request.user, ModuleAccess.Module.EXPIRED, "expired.change_expired"
        ):
            raise PermissionDenied(
                "Anda tidak memiliki level akses modul yang diperlukan."
            )
        expired_doc.status = Expired.Status.VERIFIED
        expired_doc.disposed_by = None
        expired_doc.disposed_at = None
        expired_doc.save(
            update_fields=["status", "disposed_by", "disposed_at", "updated_at"]
        )
    else:
        if expired_doc.status == Expired.Status.VERIFIED:
            messages.error(
                request,
                "Dokumen terverifikasi tidak dapat dikembalikan ke status sebelumnya karena stok sudah diperbarui.",
            )
        else:
            messages.error(
                request,
                "Status dokumen saat ini tidak memiliki status sebelumnya.",
            )
        return redirect("expired:expired_detail", pk=pk)

    messages.success(
        request,
        f"Dokumen {expired_doc.document_number} dikembalikan ke status {expired_doc.get_status_display()}.",
    )
    return redirect("expired:expired_detail", pk=pk)


@login_required
@perm_required("expired.delete_expired")
def expired_delete(request, pk):
    expired_doc = get_object_or_404(Expired, pk=pk)
    if request.method != "POST":
        return redirect("expired:expired_detail", pk=pk)

    if expired_doc.status != Expired.Status.DRAFT:
        messages.error(request, "Hanya dokumen Draft yang dapat dihapus.")
        return redirect("expired:expired_detail", pk=pk)

    doc_number = expired_doc.document_number
    with transaction.atomic():
        expired_doc = Expired.objects.select_for_update().get(pk=expired_doc.pk)
        if has_authority_exercise(expired_doc):
            messages.error(
                request,
                "Dokumen tidak dapat dihapus karena memiliki riwayat penggunaan delegasi wewenang.",
            )
            return redirect("expired:expired_detail", pk=pk)
        void_document_number(
            expired_doc,
            actor=request.user,
            reason="Dokumen kedaluwarsa dihapus dari status Draft.",
        )
        expired_doc.delete()
    messages.success(request, f"Dokumen {doc_number} berhasil dihapus.")
    return redirect("expired:expired_list")
