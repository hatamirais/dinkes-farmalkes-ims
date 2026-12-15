from datetime import date
from decimal import Decimal
import calendar
import json
import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.query_params import (
    MIN_YEAR,
    MAX_YEAR,
    clean_search_term,
    parse_id_param,
    parse_int_param,
    parse_month_param,
    parse_year_param,
)
from apps.core.decorators import (
    delegated_approval_fallback,
    module_scope_required,
    perm_required,
)
from apps.core.decimal_validation import format_price_input
from apps.core.rate_limits import lplpo_import_ratelimit
from apps.distribution.models import Distribution, DistributionItem
from apps.distribution.services import assign_default_distribution_staff
from apps.items.models import Facility, Item
from apps.puskesmas.inventory_locking import serialize_facility_document
from apps.stock.models import Stock
from apps.users.access import (
    get_active_authority_delegation,
    has_authority_exercise,
    has_module_permission,
    has_module_scope,
    is_super_admin,
    record_authority_exercise,
    resolve_approval_authority,
)
from apps.users.models import ModuleAccess, User

from .access import (
    can_access_lplpo_cross_facility as _can_access_lplpo_cross_facility,
    scope_lplpo_queue,
)
from .forms import (
    LPLPOCreateForm,
    LPLPOImportForm,
    LPLPOItemPuskesmasForm,
    LPLPOItemReviewForm,
    RejectLPLPOForm,
)
from .models import (
    LPLPO,
    LPLPOItem,
    format_lplpo_period_label,
    get_active_lplpo_year,
    get_indonesian_month_name,
    get_next_required_lplpo_period,
    get_penerimaan_for_facility_period,
    get_penerimaan_unit_prices_for_facility_period,
    get_previous_lplpo,
    is_january_bootstrap_period,
    sync_receiving_to_editable_lplpo,
)
from .xlsx_io import apply_lplpo_workbook_import, export_lplpo_workbook

logger = logging.getLogger(__name__)
security_logger = logging.getLogger("security")

ADMIN_REJECTABLE_STATUSES = {
    LPLPO.Status.SUBMITTED,
    LPLPO.Status.PIC_VERIFIED,
    LPLPO.Status.REVIEWED,
    LPLPO.Status.REJECTED_PIC,
    LPLPO.Status.APPROVED,
}


def _refresh_editable_lplpo_from_puskesmas_sources(lplpo_obj):
    """Refresh draft/rejected LPLPO source-backed fields from same-period Puskesmas data."""
    from apps.puskesmas.models import PuskesmasConsumption, PuskesmasReceiptConfirmation
    from apps.puskesmas.services import sync_consumption_to_editable_lplpo

    if lplpo_obj.inventory_backed:
        from apps.puskesmas.inventory_reporting import sync_inventory_lplpo
        with transaction.atomic():
            sync_inventory_lplpo(lplpo_obj)
        return lplpo_obj

    has_confirmed_receipts = PuskesmasReceiptConfirmation.objects.filter(
        facility=lplpo_obj.facility,
        received_date__year=lplpo_obj.tahun,
        received_date__month=lplpo_obj.bulan,
        status=PuskesmasReceiptConfirmation.ReceiptStatus.CONFIRMED,
    ).exists()
    has_consumption = PuskesmasConsumption.objects.filter(
        facility=lplpo_obj.facility,
        bulan=lplpo_obj.bulan,
        tahun=lplpo_obj.tahun,
    ).exists()

    if not has_confirmed_receipts and not has_consumption:
        return lplpo_obj

    with transaction.atomic():
        lplpo_obj = LPLPO.objects.select_for_update().get(pk=lplpo_obj.pk)
        if has_confirmed_receipts:
            sync_receiving_to_editable_lplpo(
                facility=lplpo_obj.facility,
                bulan=lplpo_obj.bulan,
                tahun=lplpo_obj.tahun,
            )
        if has_consumption:
            sync_consumption_to_editable_lplpo(
                facility=lplpo_obj.facility,
                bulan=lplpo_obj.bulan,
                tahun=lplpo_obj.tahun,
            )

    return LPLPO.objects.select_related("facility").get(pk=lplpo_obj.pk)


def _get_required_facility(user):
    if is_super_admin(user):
        return None

    facility = getattr(user, "facility", None)
    if not facility:
        raise PermissionDenied("Akun Anda belum terhubung ke fasilitas.")
    return facility


def _check_facility_access_for_user(user, lplpo_obj, *, route_kind):
    """
    Enforce per-facility access for facility-bound roles.
    """
    if is_super_admin(user):
        return None

    if _can_access_lplpo_cross_facility(
        user,
        route_kind=route_kind,
        status=lplpo_obj.status,
    ):
        return None

    facility = _get_required_facility(user)
    if lplpo_obj.facility_id != facility.pk:
        raise PermissionDenied("Anda tidak memiliki akses ke LPLPO ini.")
    return None


def _check_facility_access(request, lplpo_obj, *, route_kind):
    return _check_facility_access_for_user(
        request.user,
        lplpo_obj,
        route_kind=route_kind,
    )


def _check_instalasi_farmasi_access(request):
    """Reject PUSKESMAS users from review/finalize workflow steps."""
    if request.user.role == User.Role.PUSKESMAS:
        messages.error(
            request,
            "Aksi ini hanya tersedia untuk petugas Instalasi Farmasi.",
        )
        return redirect("lplpo:lplpo_my_list")
    return None


def _has_lplpo_operate_access(user):
    return user.role != User.Role.PUSKESMAS and has_module_scope(
        user, ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE
    )


def _has_lplpo_approve_access(user):
    return user.role != User.Role.PUSKESMAS and (
        has_module_scope(
            user,
            ModuleAccess.Module.LPLPO,
            ModuleAccess.Scope.APPROVE,
        )
        or bool(
            get_active_authority_delegation(
                user,
                ModuleAccess.Module.LPLPO,
            )
        )
    )


def _is_admin_role(user):
    return getattr(user, "role", None) == User.Role.ADMIN


def _can_admin_reject_lplpo(user, lplpo_obj):
    return (
        _is_admin_role(user)
        and lplpo_obj.status in ADMIN_REJECTABLE_STATUSES
        and not lplpo_obj.distribution_id
    )


def _can_create_manual_lplpo_distribution(user):
    return bool(
        getattr(user, "is_superuser", False)
        or user.has_perm("distribution.add_distribution")
        or has_module_permission(user, "distribution.add_distribution")
    )


def _check_puskesmas_creator_access(request):
    """Restrict create flow to PUSKESMAS operators and super admin."""
    if is_super_admin(request.user):
        return
    if request.user.role != User.Role.PUSKESMAS:
        raise PermissionDenied("Hanya operator Puskesmas yang dapat membuat LPLPO.")


def _check_puskesmas_draft_action_access(request):
    """Restrict draft LPLPO mutations to PUSKESMAS operators and super admin."""
    if is_super_admin(request.user):
        return
    if request.user.role != User.Role.PUSKESMAS:
        raise PermissionDenied(
            "Hanya operator Puskesmas yang dapat mengubah LPLPO draft."
        )


def _get_submission_month_choices():
    return [(str(month), get_indonesian_month_name(month)) for month in range(1, 13)]


def _resolve_lplpo_create_facility(form, user):
    facility = getattr(user, "facility", None)
    if is_super_admin(user) or not facility:
        facility = form.cleaned_data.get("facility")
    return facility


def _log_lplpo_xlsx_event(level, event, *, request, lplpo_obj=None, **extra):
    payload = {
        "event": event,
        "username": getattr(request.user, "username", "anonymous"),
    }
    if lplpo_obj is not None:
        payload.update(
            {
                "lplpo_id": lplpo_obj.pk,
                "document_number": lplpo_obj.document_number,
                "facility_id": lplpo_obj.facility_id,
                "bulan": lplpo_obj.bulan,
                "tahun": lplpo_obj.tahun,
                "status": lplpo_obj.status,
            }
        )
    payload.update(extra)
    getattr(security_logger, level)(json.dumps(payload, sort_keys=True))


def _split_requested_quantities(requested_quantity, approved_splits):
    requested_quantity = Decimal(requested_quantity or 0)
    approved_total = sum(approved_splits, Decimal("0"))
    if requested_quantity == approved_total:
        return approved_splits
    if approved_total <= 0:
        return [Decimal("0") for _split in approved_splits]

    requested_splits = []
    remaining_requested = requested_quantity
    remaining_approved = approved_total
    for approved_quantity in approved_splits[:-1]:
        if remaining_requested <= 0 or remaining_approved <= 0:
            requested_split = Decimal("0")
        else:
            requested_split = (
                remaining_requested * approved_quantity / remaining_approved
            ).quantize(Decimal("0.01"))
            requested_split = min(requested_split, remaining_requested)
        requested_split = requested_split if requested_split > 0 else Decimal("0")
        requested_splits.append(requested_split)
        remaining_requested -= requested_split
        remaining_approved -= approved_quantity
    requested_splits.append(
        remaining_requested if remaining_requested > 0 else Decimal("0")
    )
    return requested_splits


def _allocate_lplpo_stock_layers(lplpo_item):
    remaining_quantity = Decimal(lplpo_item.pemberian_jumlah or 0)
    allocations = []
    if remaining_quantity <= 0:
        return allocations

    stock_layers = (
        Stock.objects.select_related("item", "sumber_dana")
        .filter(item=lplpo_item.item, quantity__gt=F("reserved"))
        .filter(
            Q(expiry_date__isnull=True) | Q(expiry_date__gt=timezone.localdate())
        )
        .order_by(
            F("expiry_date").asc(nulls_last=True),
            "item__nama_barang",
            "batch_lot",
            "source_document_number",
            "pk",
        )
    )
    for stock in stock_layers:
        available_quantity = stock.available_quantity
        if available_quantity <= 0:
            continue
        allocated_quantity = min(remaining_quantity, available_quantity)
        allocations.append((stock, allocated_quantity))
        remaining_quantity -= allocated_quantity
        if remaining_quantity <= 0:
            break

    if remaining_quantity > 0:
        raise ValueError(
            f"Stok gudang tidak cukup untuk {lplpo_item.item.nama_barang}. "
            f"Dibutuhkan {lplpo_item.pemberian_jumlah}, kurang {remaining_quantity}."
        )

    return allocations


def _create_lplpo_distribution(lplpo_obj, *, actor, processed_at):
    items_with_pemberian = list(
        lplpo_obj.items.filter(pemberian_jumlah__gt=0).select_related("item")
    )
    if not items_with_pemberian:
        raise ValueError("Tidak ada item dengan pemberian > 0 untuk dibuatkan distribusi.")

    dist = Distribution.objects.create(
        distribution_type=Distribution.DistributionType.LPLPO,
        facility=lplpo_obj.facility,
        request_date=date(lplpo_obj.tahun, lplpo_obj.bulan, 1),
        status=Distribution.Status.DRAFT,
        created_by=actor,
        notes=f"Dibuat otomatis dari LPLPO {lplpo_obj.document_number}.",
    )

    distribution_items = []
    for li in items_with_pemberian:
        allocations = _allocate_lplpo_stock_layers(li)
        requested_splits = _split_requested_quantities(
            li.permintaan_jumlah,
            [allocated_quantity for _stock, allocated_quantity in allocations],
        )
        for (stock, allocated_quantity), requested_quantity in zip(
            allocations,
            requested_splits,
        ):
            distribution_items.append(
                DistributionItem(
                    distribution=dist,
                    item=li.item,
                    quantity_requested=requested_quantity,
                    quantity_approved=allocated_quantity,
                    stock=stock,
                )
            )

    DistributionItem.objects.bulk_create(distribution_items)
    assign_default_distribution_staff(dist, actor)

    lplpo_obj.status = LPLPO.Status.APPROVED
    lplpo_obj.approved_by = actor
    lplpo_obj.approved_at = processed_at
    lplpo_obj.rejection_reason = ""
    lplpo_obj.distribution = dist
    lplpo_obj.save(
        update_fields=[
            "status",
            "approved_by",
            "approved_at",
            "rejection_reason",
            "distribution",
            "updated_at",
        ]
    )

    return dist


def _get_filtered_lplpo_queryset(request, *, submitted_only=True):
    queryset = LPLPO.objects.select_related(
        "facility",
        "created_by",
        "verified_by",
        "reviewed_by",
        "approved_by",
        "distribution",
    )
    if submitted_only:
        queryset = queryset.filter(submitted_at__isnull=False)
    queryset = queryset.order_by("-submitted_at", "-tahun", "-bulan", "facility__name")

    q = clean_search_term(request.GET.get("q", ""))
    if q:
        queryset = queryset.filter(
            Q(document_number__icontains=q) | Q(facility__name__icontains=q)
        )

    status = clean_search_term(request.GET.get("status", ""), 50)
    if status:
        queryset = queryset.filter(status=status)

    month_value = parse_month_param(request.GET.get("submitted_month"))
    submitted_month = str(month_value) if month_value else ""
    if month_value:
        queryset = queryset.filter(submitted_at__month=month_value)

    year_value = parse_year_param(request.GET.get("submitted_year"))
    submitted_year = str(year_value) if year_value else ""
    if year_value:
        queryset = queryset.filter(submitted_at__year=year_value)

    queryset = scope_lplpo_queue(queryset, request.user)

    return queryset, {
        "search": q,
        "selected_status": status,
        "selected_submitted_month": submitted_month,
        "selected_submitted_year": submitted_year,
        "status_choices": LPLPO.Status.choices,
        "submission_month_choices": _get_submission_month_choices(),
    }


# ══════════════════════════ List Views ══════════════════════════


@login_required
@perm_required("lplpo.view_lplpo")
def lplpo_list(request):
    """LPLPO list for Instalasi Farmasi staff, with super admin access to all statuses."""
    if getattr(request.user, "role", "") == User.Role.PUSKESMAS:
        return redirect("lplpo:lplpo_my_list")

    queryset, filter_context = _get_filtered_lplpo_queryset(
        request,
        submitted_only=not is_super_admin(request.user),
    )

    paginator = Paginator(queryset, 25)
    page = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "lplpo/lplpo_list.html",
        {
            "lplpos": page,
            **filter_context,
            "is_all": True,
            "can_manage_all_lplpo": is_super_admin(request.user),
            "can_create_manual_lplpo_distribution": _can_create_manual_lplpo_distribution(
                request.user
            ),
        },
    )


@login_required
@perm_required("lplpo.view_lplpo")
def lplpo_my_list(request):
    """Own-facility LPLPOs — for Puskesmas operators."""
    if not request.user.facility:
        messages.warning(
            request,
            "Akun Anda belum terhubung ke fasilitas. Hubungi administrator.",
        )
        return render(
            request,
            "lplpo/lplpo_list.html",
            {"lplpos": [], "is_all": False, "status_choices": LPLPO.Status.choices},
        )

    queryset = LPLPO.objects.filter(facility=request.user.facility).select_related(
        "facility", "created_by"
    ).order_by("-tahun", "-bulan")

    status = clean_search_term(request.GET.get("status", ""), 50)
    if status:
        queryset = queryset.filter(status=status)

    paginator = Paginator(queryset, 25)
    page = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "lplpo/lplpo_list.html",
        {
            "lplpos": page,
            "selected_status": status,
            "status_choices": LPLPO.Status.choices,
            "is_all": False,
            "can_create_manual_lplpo_distribution": False,
        },
    )


# ══════════════════════════ Create ══════════════════════════


@login_required
@perm_required("lplpo.add_lplpo")
@serialize_facility_document("lplpo.LPLPO")
def lplpo_create(request):
    """Create a new LPLPO for a given period. Auto-generates all item lines."""
    _check_puskesmas_creator_access(request)

    if request.method == "POST":
        form = LPLPOCreateForm(request.POST, user=request.user)
        if form.is_valid():
            bulan = int(form.cleaned_data["bulan"])
            tahun = int(form.cleaned_data["tahun"])

            # Determine facility
            facility = _resolve_lplpo_create_facility(form, request.user)

            if not facility:
                messages.error(
                    request,
                    "Pilih fasilitas puskesmas atau hubungi administrator untuk menghubungkan akun Anda.",
                )
                return render(request, "lplpo/lplpo_create.html", {"form": form})

            with transaction.atomic():
                Facility.objects.select_for_update().get(pk=facility.pk)

                server_date = timezone.localdate()
                active_year = get_active_lplpo_year(server_date)
                expected_year, expected_month = get_next_required_lplpo_period(
                    facility, server_date=server_date
                )
                if expected_month is None:
                    form.add_error(
                        None,
                        f"Semua LPLPO tahun {active_year} untuk {facility.name} sudah dibuat.",
                    )
                    return render(request, "lplpo/lplpo_create.html", {"form": form})

                if tahun != expected_year or bulan != expected_month:
                    required_period = format_lplpo_period_label(
                        expected_month, expected_year
                    )
                    if tahun != expected_year:
                        form.add_error(
                            "tahun",
                            f"Periode LPLPO berikutnya adalah {required_period}.",
                        )
                    if bulan != expected_month:
                        form.add_error(
                            "bulan",
                            f"Periode berikutnya yang wajib dibuat adalah {required_period}.",
                        )
                    return render(request, "lplpo/lplpo_create.html", {"form": form})

                # Check uniqueness after row lock to avoid double-create races.
                if LPLPO.objects.filter(
                    facility=facility, bulan=bulan, tahun=tahun
                ).exists():
                    form.add_error(
                        "bulan",
                        f"LPLPO untuk {facility.name} periode "
                        f"{format_lplpo_period_label(bulan, tahun)} sudah ada.",
                    )
                    return render(request, "lplpo/lplpo_create.html", {"form": form})

                from apps.puskesmas.opname_lplpo import link_count, require_reconciled_count, supports_inventory_binding
                try:
                    count_revision = require_reconciled_count(facility.pk, tahun, bulan)
                    if count_revision and not supports_inventory_binding(facility, tahun, bulan):
                        raise ValidationError("LPLPO bulan Stock Opname harus terikat ke jurnal inventaris.")
                except ValidationError as exc:
                    form.add_error(None, exc)
                    return render(request, "lplpo/lplpo_create.html", {"form": form, "opname_required": True})

                lplpo = LPLPO.objects.create(
                    facility=facility,
                    bulan=bulan,
                    tahun=tahun,
                    status=LPLPO.Status.DRAFT,
                    created_by=request.user,
                    notes=form.cleaned_data.get("notes", ""),
                )

                # Auto-fill stock_awal from previous LPLPO — skip for January
                # because January is the yearly bootstrap baseline and stock_awal
                # must be entered manually from facility opening records.
                prev_lplpo = get_previous_lplpo(facility, bulan, tahun)
                prev_stock = {}
                prev_unit_prices = {}
                if prev_lplpo and not is_january_bootstrap_period(
                    bulan, tahun, server_date=server_date
                ):
                    for pi in prev_lplpo.items.only(
                        "item_id", "stock_keseluruhan", "harga_satuan"
                    ).all():
                        prev_stock[pi.item_id] = pi.stock_keseluruhan
                        prev_unit_prices[pi.item_id] = pi.harga_satuan

                penerimaan_data = get_penerimaan_for_facility_period(
                    facility, bulan, tahun
                )
                harga_satuan_data = get_penerimaan_unit_prices_for_facility_period(
                    facility, bulan, tahun
                )
                from apps.puskesmas.services import get_consumption_for_facility_period

                pemakaian_data = get_consumption_for_facility_period(
                    facility=facility,
                    bulan=bulan,
                    tahun=tahun,
                )

                # Generate one LPLPOItem per active Item
                active_items = Item.objects.filter(is_active=True).order_by(
                    "kategori__sort_order", "nama_barang"
                )

                lplpo_items = []
                for item in active_items:
                    stock_awal = prev_stock.get(item.pk, 0)
                    penerimaan = penerimaan_data.get(item.pk, 0)
                    has_auto_fill = item.pk in penerimaan_data
                    harga_satuan = harga_satuan_data.get(
                        item.pk,
                        prev_unit_prices.get(item.pk, Decimal("0")),
                    )

                    li = LPLPOItem(
                        lplpo=lplpo,
                        item=item,
                        stock_awal=stock_awal,
                        penerimaan=penerimaan,
                        harga_satuan=harga_satuan,
                        pemakaian=pemakaian_data.get(item.pk, 0),
                        penerimaan_auto_filled=has_auto_fill,
                    )
                    li.compute_fields()
                    lplpo_items.append(li)

                LPLPOItem.objects.bulk_create(lplpo_items)
                opening_adopted = False
                if bulan == 1:
                    from apps.puskesmas.inventory_models import PuskesmasOpeningVerification
                    if PuskesmasOpeningVerification.objects.filter(facility=facility, year=tahun, status="POSTED").exists():
                        from apps.puskesmas.inventory_reporting import adopt_opening, adoption_digest
                        try:
                            adopt_opening(user=request.user, lplpo_id=lplpo.pk, digest=adoption_digest(lplpo))
                            opening_adopted = True
                        except ValidationError as exc:
                            transaction.set_rollback(True)
                            form.add_error(None, exc)
                            return render(request, "lplpo/lplpo_create.html", {"form": form})
                if not opening_adopted and (bulan != 1 or count_revision) and prev_lplpo and prev_lplpo.inventory_backed:
                    from apps.puskesmas.inventory_models import PuskesmasLPLPOInventoryBinding
                    from apps.puskesmas.inventory_reporting import sync_inventory_lplpo
                    PuskesmasLPLPOInventoryBinding.objects.create(lplpo=lplpo,
                        opening=prev_lplpo.inventory_binding.opening, previous_values=[], actor=request.user)
                    sync_inventory_lplpo(lplpo)

                try:
                    link_count(lplpo, count_revision, request.user)
                except ValidationError as exc:
                    transaction.set_rollback(True)
                    form.add_error(None, exc)
                    return render(request, "lplpo/lplpo_create.html", {"form": form, "opname_required": True})

            if is_super_admin(request.user):
                logger.info(
                    "super_admin_created_lplpo",
                    extra={
                        "user_id": request.user.pk,
                        "facility_id": facility.pk,
                        "lplpo_id": lplpo.pk,
                        "bulan": bulan,
                        "tahun": tahun,
                    },
                )
            messages.success(
                request,
                f"LPLPO {lplpo.document_number} berhasil dibuat dengan {len(lplpo_items)} item.",
            )
            return redirect("lplpo:lplpo_detail", pk=lplpo.pk)
    else:
        form = LPLPOCreateForm(user=request.user)

    return render(request, "lplpo/lplpo_create.html", {"form": form})


@login_required
@perm_required("lplpo.view_lplpo")
def api_prefill_penerimaan(request):
    """AJAX helper returning penerimaan totals for a facility and period."""
    if request.method != "GET":
        return JsonResponse({"detail": "Method not allowed."}, status=405)

    facility = None
    if is_super_admin(request.user):
        facility_id = parse_id_param(request.GET.get("facility"))
        if request.GET.get("facility") and facility_id is None:
            return JsonResponse({"detail": "Invalid facility."}, status=400)
        if facility_id:
            facility = get_object_or_404(
                Facility,
                pk=facility_id,
                facility_type="PUSKESMAS",
                is_active=True,
            )
    else:
        if request.user.role != User.Role.PUSKESMAS:
            if not has_module_scope(
                request.user, ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE
            ):
                return JsonResponse({"detail": "Insufficient permissions."}, status=403)
        try:
            facility = _get_required_facility(request.user)
        except PermissionDenied:
            return JsonResponse({"detail": "Akun Anda belum terhubung ke fasilitas."}, status=403)

    if not facility:
        return JsonResponse(
            {"detail": "Facility is required for penerimaan prefill."},
            status=400,
        )

    bulan = parse_int_param(request.GET.get("bulan"))
    tahun = parse_int_param(request.GET.get("tahun"))
    if bulan is None or tahun is None:
        return JsonResponse({"detail": "Invalid bulan or tahun."}, status=400)

    if bulan < 1 or bulan > 12:
        return JsonResponse({"detail": "Bulan harus antara 1 dan 12."}, status=400)
    if tahun < MIN_YEAR or tahun > MAX_YEAR:
        return JsonResponse(
            {"detail": f"Tahun harus antara {MIN_YEAR} dan {MAX_YEAR}."}, status=400
        )

    data = get_penerimaan_for_facility_period(facility, bulan, tahun)
    unit_price_data = get_penerimaan_unit_prices_for_facility_period(
        facility, bulan, tahun
    )
    return JsonResponse(
        {
            "facility_id": facility.pk,
            "bulan": bulan,
            "tahun": tahun,
            "items": {str(item_id): str(total) for item_id, total in data.items()},
            "unit_prices": {
                str(item_id): format_price_input(total)
                for item_id, total in unit_price_data.items()
            },
        }
    )


# ══════════════════════════ Detail ══════════════════════════


@login_required
@perm_required("lplpo.view_lplpo")
def lplpo_detail(request, pk):
    """Read-only full view of an LPLPO."""
    lplpo = get_object_or_404(
        LPLPO.objects.select_related(
            "facility",
            "created_by",
            "verified_by",
            "reviewed_by",
            "approved_by",
            "distribution",
        ),
        pk=pk,
    )

    # Enforce facility scope for PUSKESMAS role
    denied = _check_facility_access(request, lplpo, route_kind="detail")
    if denied:
        return denied

    items = lplpo.items.select_related(
        "item", "item__satuan", "item__kategori"
    ).order_by("item__kategori__sort_order", "item__nama_barang")

    can_review = _has_lplpo_operate_access(request.user)
    can_approve = _has_lplpo_approve_access(request.user)
    can_admin_reject = _can_admin_reject_lplpo(request.user, lplpo)

    # Group items by category for display
    grouped_items = {}
    for li in items:
        cat_name = li.item.kategori.name if li.item.kategori else "Lainnya"
        grouped_items.setdefault(cat_name, []).append(li)

    return render(
        request,
        "lplpo/lplpo_detail.html",
        {
            "lplpo": lplpo,
            "grouped_items": grouped_items,
            "items": items,
            "can_review": can_review,
            "can_approve": can_approve,
            "can_admin_reject": can_admin_reject,
            "can_manage_draft": is_super_admin(request.user)
            or request.user.role == User.Role.PUSKESMAS,
        },
    )


# ══════════════════════════ Edit (Puskesmas) ══════════════════════════


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
@serialize_facility_document("lplpo.LPLPO")
def lplpo_edit(request, pk):
    """Puskesmas fills their columns — only DRAFT or PIC-rejected status."""
    _check_puskesmas_draft_action_access(request)

    lplpo_obj = get_object_or_404(LPLPO.objects.select_related("facility"), pk=pk)

    if lplpo_obj.status not in (
        LPLPO.Status.DRAFT,
        LPLPO.Status.REJECTED_PUSKESMAS,
    ):
        messages.error(
            request,
            "Hanya LPLPO berstatus Draft atau Ditolak yang dapat diedit.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    # Enforce facility scope
    denied = _check_facility_access(request, lplpo_obj, route_kind="draft_mutation")
    if denied:
        return denied

    lplpo_obj = _refresh_editable_lplpo_from_puskesmas_sources(lplpo_obj)
    from apps.puskesmas.opname_lplpo import is_gated
    physical_locked = is_gated(lplpo_obj.facility_id, lplpo_obj.tahun, lplpo_obj.bulan)
    items_qs = lplpo_obj.items.select_related(
        "item", "item__satuan", "item__kategori"
    ).order_by("item__kategori__sort_order", "item__nama_barang")

    # January of the active server year is the manual opening-balance bootstrap.
    is_january_bootstrap = is_january_bootstrap_period(
        lplpo_obj.bulan, lplpo_obj.tahun
    )
    from apps.puskesmas.models import PuskesmasConsumption
    from apps.puskesmas.services import get_consumption_for_facility_period

    linked_consumption = PuskesmasConsumption.objects.filter(
        facility=lplpo_obj.facility,
        bulan=lplpo_obj.bulan,
        tahun=lplpo_obj.tahun,
    ).first()

    has_consumption_source = linked_consumption is not None

    penerimaan_data = get_penerimaan_for_facility_period(
        lplpo_obj.facility,
        lplpo_obj.bulan,
        lplpo_obj.tahun,
    )
    harga_satuan_data = get_penerimaan_unit_prices_for_facility_period(
        lplpo_obj.facility,
        lplpo_obj.bulan,
        lplpo_obj.tahun,
    )
    pemakaian_data = get_consumption_for_facility_period(
        facility=lplpo_obj.facility,
        bulan=lplpo_obj.bulan,
        tahun=lplpo_obj.tahun,
    )

    # Check if previous LPLPO exists (to lock stock_awal after January bootstrap)
    prev_lplpo = get_previous_lplpo(
        lplpo_obj.facility, lplpo_obj.bulan, lplpo_obj.tahun
    )
    has_prev = prev_lplpo is not None
    stock_awal_locked = has_prev and not is_january_bootstrap
    has_form_errors = False

    if request.method == "POST":
        all_valid = True
        forms_data = []
        for li in items_qs:
            f = LPLPOItemPuskesmasForm(
                request.POST, instance=li, prefix=f"item_{li.pk}", physical_locked=physical_locked,
            )
            if f.is_valid():
                forms_data.append(f)
            else:
                all_valid = False
                forms_data.append(f)

        if all_valid:
            updated_objs = []
            for f in forms_data:
                obj = f.save(commit=False)
                if has_consumption_source:
                    obj.pemakaian = pemakaian_data.get(obj.item_id, 0)
                if obj.item_id in penerimaan_data and not lplpo_obj.inventory_backed:
                    obj.penerimaan = penerimaan_data[obj.item_id]
                    obj.harga_satuan = harga_satuan_data.get(obj.item_id, obj.harga_satuan)
                    obj.penerimaan_auto_filled = True
                obj.compute_fields()
                updated_objs.append(obj)

            if updated_objs:
                LPLPOItem.objects.bulk_update(
                    updated_objs,
                    fields=[
                        "stock_awal",
                        "penerimaan",
                        "harga_satuan",
                        "pemakaian",
                        "stock_gudang_puskesmas",
                        "waktu_kosong",
                        "permintaan_alasan",
                        "persediaan",
                        "stock_keseluruhan",
                        "stock_optimum",
                        "jumlah_kebutuhan",
                        "permintaan_jumlah",
                        "penerimaan_auto_filled",
                    ],
                )

            if lplpo_obj.inventory_backed:
                from apps.puskesmas.inventory_reporting import sync_inventory_lplpo
                sync_inventory_lplpo(lplpo_obj)

            if is_super_admin(request.user):
                logger.info(
                    "super_admin_updated_lplpo_draft",
                    extra={
                        "user_id": request.user.pk,
                        "facility_id": lplpo_obj.facility_id,
                        "lplpo_id": lplpo_obj.pk,
                        "status": lplpo_obj.status,
                    },
                )
            messages.success(request, f"LPLPO {lplpo_obj.document_number} berhasil disimpan.")
            return redirect("lplpo:lplpo_detail", pk=pk)

        has_form_errors = True
        messages.error(
            request,
            "Data LPLPO belum tersimpan. Periksa kembali kolom yang bermasalah.",
        )
    else:
        forms_data = [
            LPLPOItemPuskesmasForm(instance=li, prefix=f"item_{li.pk}", physical_locked=physical_locked)
            for li in items_qs
        ]
    # Build (item, form) pairs grouped by category
    item_forms = list(zip(items_qs, forms_data))
    grouped = {}
    for li, f in item_forms:
        cat_name = li.item.kategori.name if li.item.kategori else "Lainnya"
        grouped.setdefault(cat_name, []).append((li, f))

    return render(
        request,
        "lplpo/lplpo_edit.html",
        {
            "lplpo": lplpo_obj,
            "grouped": grouped,
            "has_prev": has_prev,
            "stock_awal_locked": stock_awal_locked,
            "is_january_bootstrap": is_january_bootstrap,
            "has_form_errors": has_form_errors,
            "linked_consumption": linked_consumption,
        },
    )


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
def lplpo_export_xlsx(request, pk):
    _check_puskesmas_draft_action_access(request)

    lplpo_obj = get_object_or_404(
        LPLPO.objects.select_related("facility"),
        pk=pk,
    )
    denied = _check_facility_access(request, lplpo_obj, route_kind="draft_mutation")
    if denied:
        _log_lplpo_xlsx_event(
            "warning",
            "lplpo_xlsx_export_denied",
            request=request,
            lplpo_obj=lplpo_obj,
            reason="facility_access_denied",
        )
        return denied

    if lplpo_obj.status not in (
        LPLPO.Status.DRAFT,
        LPLPO.Status.REJECTED_PUSKESMAS,
    ):
        _log_lplpo_xlsx_event(
            "warning",
            "lplpo_xlsx_export_denied",
            request=request,
            lplpo_obj=lplpo_obj,
            reason="invalid_status",
        )
        messages.error(
            request,
            "Hanya LPLPO berstatus Draft atau Ditolak yang dapat diekspor untuk pengisian offline.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    response = export_lplpo_workbook(lplpo_obj)
    _log_lplpo_xlsx_event(
        "info",
        "lplpo_xlsx_export_succeeded",
        request=request,
        lplpo_obj=lplpo_obj,
    )
    return response


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
@lplpo_import_ratelimit
@serialize_facility_document("lplpo.LPLPO")
def lplpo_import_xlsx(request, pk):
    _check_puskesmas_draft_action_access(request)

    lplpo_obj = get_object_or_404(
        LPLPO.objects.select_related("facility"),
        pk=pk,
    )
    denied = _check_facility_access(request, lplpo_obj, route_kind="draft_mutation")
    if denied:
        _log_lplpo_xlsx_event(
            "warning",
            "lplpo_xlsx_import_denied",
            request=request,
            lplpo_obj=lplpo_obj,
            reason="facility_access_denied",
        )
        return denied

    if lplpo_obj.status not in (
        LPLPO.Status.DRAFT,
        LPLPO.Status.REJECTED_PUSKESMAS,
    ):
        _log_lplpo_xlsx_event(
            "warning",
            "lplpo_xlsx_import_denied",
            request=request,
            lplpo_obj=lplpo_obj,
            reason="invalid_status",
        )
        messages.error(
            request,
            "Hanya LPLPO berstatus Draft atau Ditolak yang dapat diimpor dari XLSX.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    if request.method == "POST":
        form = LPLPOImportForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                with transaction.atomic():
                    lplpo_locked = LPLPO.objects.select_for_update().get(pk=lplpo_obj.pk)
                    if lplpo_locked.status not in (
                        LPLPO.Status.DRAFT,
                        LPLPO.Status.REJECTED_PUSKESMAS,
                    ):
                        messages.error(
                            request,
                            "Hanya LPLPO berstatus Draft atau Ditolak yang dapat diimpor dari XLSX.",
                        )
                        return redirect("lplpo:lplpo_detail", pk=pk)

                    updated_lines = apply_lplpo_workbook_import(
                        uploaded_file=form.cleaned_data["xlsx_file"],
                        lplpo_obj=lplpo_locked,
                    )
                    LPLPOItem.objects.bulk_update(
                        updated_lines,
                        fields=[
                            "stock_awal",
                            "penerimaan",
                            "harga_satuan",
                            "stock_gudang_puskesmas",
                            "waktu_kosong",
                            "permintaan_jumlah",
                            "permintaan_alasan",
                            "penerimaan_auto_filled",
                            "persediaan",
                            "stock_keseluruhan",
                            "stock_optimum",
                            "jumlah_kebutuhan",
                        ],
                    )
            except ValidationError as exc:
                _log_lplpo_xlsx_event(
                    "warning",
                    "lplpo_xlsx_import_failed",
                    request=request,
                    lplpo_obj=lplpo_obj,
                    reason=str(exc),
                )
                messages.error(request, exc.messages[0])
            except Exception:
                logger.exception("LPLPO XLSX import failed")
                _log_lplpo_xlsx_event(
                    "error",
                    "lplpo_xlsx_import_failed",
                    request=request,
                    lplpo_obj=lplpo_obj,
                    reason="unexpected_error",
                )
                messages.error(
                    request,
                    "Import XLSX gagal karena kesalahan internal.",
                )
            else:
                _log_lplpo_xlsx_event(
                    "info",
                    "lplpo_xlsx_import_succeeded",
                    request=request,
                    lplpo_obj=lplpo_obj,
                    updated_items=len(updated_lines),
                )
                messages.success(
                    request,
                    f"Import XLSX berhasil untuk {len(updated_lines)} item pada LPLPO {lplpo_obj.document_number}.",
                )
                return redirect("lplpo:lplpo_detail", pk=pk)
    else:
        form = LPLPOImportForm()

    return render(
        request,
        "lplpo/lplpo_import.html",
        {
            "form": form,
            "lplpo": lplpo_obj,
        },
    )


# ══════════════════════════ Submit ══════════════════════════


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
@serialize_facility_document("lplpo.LPLPO")
def lplpo_submit(request, pk):
    """Transition DRAFT/PIC rejection → SUBMITTED."""
    _check_puskesmas_draft_action_access(request)

    lplpo_obj = get_object_or_404(LPLPO, pk=pk)
    denied = _check_facility_access(request, lplpo_obj, route_kind="draft_mutation")
    if denied:
        return denied
    if request.method != "POST":
        return redirect("lplpo:lplpo_detail", pk=pk)

    if lplpo_obj.status not in (
        LPLPO.Status.DRAFT,
        LPLPO.Status.REJECTED_PUSKESMAS,
    ):
        messages.error(
            request,
            "Hanya LPLPO berstatus Draft atau Ditolak yang dapat diajukan.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    from apps.puskesmas.inventory_reporting import assert_inventory_submission
    from apps.puskesmas.opname_lplpo import link_count, require_reconciled_count
    try:
        with transaction.atomic():
            count_revision = require_reconciled_count(lplpo_obj.facility_id, lplpo_obj.tahun, lplpo_obj.bulan)
            assert_inventory_submission(lplpo_obj)
            link_count(lplpo_obj, count_revision, request.user)
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
        return redirect("lplpo:lplpo_detail", pk=pk)

    zero_pemakaian_count = lplpo_obj.items.filter(pemakaian=0).count()
    if zero_pemakaian_count:
        messages.warning(
            request,
            f"{zero_pemakaian_count} item memiliki pemakaian 0. Pastikan data sudah benar sebelum diajukan.",
        )

    with transaction.atomic():
        lplpo_obj = LPLPO.objects.select_for_update().get(pk=lplpo_obj.pk)
        lplpo_obj.status = LPLPO.Status.SUBMITTED
        lplpo_obj.rejection_reason = ""
        lplpo_obj.submitted_at = timezone.now()
        lplpo_obj.verified_by = None
        lplpo_obj.verified_at = None
        lplpo_obj.reviewed_by = None
        lplpo_obj.reviewed_at = None
        lplpo_obj.approved_by = None
        lplpo_obj.approved_at = None
        lplpo_obj.save(
            update_fields=[
                "status",
                "rejection_reason",
                "submitted_at",
                "verified_by",
                "verified_at",
                "reviewed_by",
                "reviewed_at",
                "approved_by",
                "approved_at",
                "updated_at",
            ]
        )

    if is_super_admin(request.user):
        logger.info(
            "super_admin_submitted_lplpo",
            extra={
                "user_id": request.user.pk,
                "facility_id": lplpo_obj.facility_id,
                "lplpo_id": lplpo_obj.pk,
            },
        )
    messages.success(request, f"LPLPO {lplpo_obj.document_number} berhasil diajukan.")
    return redirect("lplpo:lplpo_detail", pk=pk)


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
def lplpo_verify(request, pk):
    """PIC verification gate for submitted LPLPO before detailed review."""
    denied = _check_instalasi_farmasi_access(request)
    if denied:
        return denied

    if request.method != "POST":
        return redirect("lplpo:lplpo_detail", pk=pk)

    with transaction.atomic():
        lplpo_obj = get_object_or_404(
            LPLPO.objects.select_for_update(),
            pk=pk,
        )
        denied = _check_facility_access(request, lplpo_obj, route_kind="instalasi_verify")
        if denied:
            return denied

        if lplpo_obj.status != LPLPO.Status.SUBMITTED:
            messages.error(
                request,
                "Hanya LPLPO berstatus Diajukan yang dapat diverifikasi oleh PIC.",
            )
            return redirect("lplpo:lplpo_detail", pk=pk)

        lplpo_obj.status = LPLPO.Status.PIC_VERIFIED
        lplpo_obj.verified_by = request.user
        lplpo_obj.verified_at = timezone.now()
        lplpo_obj.rejection_reason = ""
        lplpo_obj.save(
            update_fields=[
                "status",
                "verified_by",
                "verified_at",
                "rejection_reason",
                "updated_at",
            ]
        )

    messages.success(
        request,
        f"LPLPO {lplpo_obj.document_number} berhasil diverifikasi oleh PIC.",
    )
    return redirect("lplpo:lplpo_detail", pk=pk)


@login_required
@perm_required("lplpo.change_lplpo")
@delegated_approval_fallback(ModuleAccess.Module.LPLPO)
def lplpo_reject(request, pk):
    """Reject submitted LPLPO back to Puskesmas or reviewed LPLPO back to PIC."""
    denied = _check_instalasi_farmasi_access(request)
    if denied:
        return denied

    if request.method != "POST":
        return redirect("lplpo:lplpo_detail", pk=pk)

    form = RejectLPLPOForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Alasan penolakan wajib diisi.")
        return redirect("lplpo:lplpo_detail", pk=pk)

    with transaction.atomic():
        # Keep the same lock order as lplpo_finalize: delegation first, then
        # the workflow row. This prevents concurrent legacy reject/finalize
        # requests from deadlocking each other.
        authority_decision = resolve_approval_authority(
            request.user,
            ModuleAccess.Module.LPLPO,
            role_gated=False,
            for_update=True,
        )
        actor = authority_decision.actor or request.user
        lplpo_obj = get_object_or_404(
            LPLPO.objects.select_for_update(),
            pk=pk,
        )
        denied = _check_facility_access_for_user(
            actor,
            lplpo_obj,
            route_kind="instalasi_reject",
        )
        if denied:
            return denied

        if _can_admin_reject_lplpo(actor, lplpo_obj):
            authority_decision = None
            lplpo_obj.status = LPLPO.Status.REJECTED_PUSKESMAS
            lplpo_obj.verified_by = None
            lplpo_obj.verified_at = None
            lplpo_obj.reviewed_by = None
            lplpo_obj.reviewed_at = None
            lplpo_obj.approved_by = None
            lplpo_obj.approved_at = None
            success_message = (
                f"LPLPO {lplpo_obj.document_number} berhasil dikembalikan ke Puskesmas."
            )
            update_fields = [
                "status",
                "rejection_reason",
                "verified_by",
                "verified_at",
                "reviewed_by",
                "reviewed_at",
                "approved_by",
                "approved_at",
                "updated_at",
            ]
        elif lplpo_obj.status == LPLPO.Status.SUBMITTED:
            authority_decision = None
            if not _has_lplpo_operate_access(actor):
                raise PermissionDenied(
                    "Anda tidak memiliki akses untuk menolak LPLPO ini."
                )
            lplpo_obj.status = LPLPO.Status.REJECTED_PUSKESMAS
            success_message = (
                f"LPLPO {lplpo_obj.document_number} berhasil dikembalikan ke Puskesmas."
            )
            update_fields = [
                "status",
                "rejection_reason",
                "approved_by",
                "approved_at",
                "updated_at",
            ]
        elif lplpo_obj.status == LPLPO.Status.REVIEWED:
            if not _has_lplpo_approve_access(actor):
                raise PermissionDenied(
                    "Anda tidak memiliki akses untuk menolak LPLPO ini."
                )
            if not authority_decision.allowed:
                raise PermissionDenied(
                    "Anda tidak memiliki wewenang untuk menolak LPLPO ini."
                )
            lplpo_obj.status = LPLPO.Status.REJECTED_PIC
            lplpo_obj.approved_by = None
            lplpo_obj.approved_at = None
            success_message = (
                f"LPLPO {lplpo_obj.document_number} berhasil dikembalikan ke PIC."
            )
            update_fields = [
                "status",
                "rejection_reason",
                "approved_by",
                "approved_at",
                "updated_at",
            ]
        else:
            messages.error(
                request,
                (
                    "Hanya LPLPO berstatus Diajukan atau Ditinjau PIC yang dapat "
                    "ditolak. Admin dapat menolak LPLPO aktif yang belum memiliki "
                    "distribusi."
                ),
            )
            return redirect("lplpo:lplpo_detail", pk=pk)

        lplpo_obj.rejection_reason = form.cleaned_data["rejection_reason"]
        lplpo_obj.save(update_fields=update_fields)
        if authority_decision is not None:
            record_authority_exercise(
                authority_decision,
                actor=actor,
                module=ModuleAccess.Module.LPLPO,
                action="reject_legacy",
                target=lplpo_obj,
                exercised_at=lplpo_obj.updated_at,
            )

    messages.success(request, success_message)
    # Rejection hands the document back to another workflow owner. Its new
    # stage may no longer be readable by the actor who just rejected it.
    if not (
        is_super_admin(actor)
        or _can_access_lplpo_cross_facility(
            actor, route_kind="detail", status=lplpo_obj.status
        )
        or actor.facility_id == lplpo_obj.facility_id
    ):
        return redirect("lplpo:lplpo_list")
    return redirect("lplpo:lplpo_detail", pk=pk)


# ══════════════════════════ Review (Instalasi Farmasi) ══════════════════════════


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
def lplpo_review(request, pk):
    """PIC fills granted quantities and immediately creates the draft Distribution."""
    denied = _check_instalasi_farmasi_access(request)
    if denied:
        return denied

    lplpo_obj = get_object_or_404(LPLPO.objects.select_related("facility"), pk=pk)
    denied = _check_facility_access(request, lplpo_obj, route_kind="instalasi_review")
    if denied:
        return denied

    if lplpo_obj.status not in (
        LPLPO.Status.PIC_VERIFIED,
        LPLPO.Status.REJECTED_PIC,
    ):
        messages.error(
            request,
            "Hanya LPLPO yang sudah diverifikasi PIC atau dikembalikan Kepala yang dapat ditinjau.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    items_qs = lplpo_obj.items.select_related(
        "item", "item__satuan", "item__kategori"
    ).order_by("item__kategori__sort_order", "item__nama_barang")

    # Get current warehouse stock for each item
    warehouse_stock = {}
    stock_entries = (
        Stock.objects.filter(item__in=[li.item for li in items_qs])
        .filter(Q(expiry_date__isnull=True) | Q(expiry_date__gt=timezone.localdate()))
        .annotate(
            available_quantity=ExpressionWrapper(
                F("quantity") - F("reserved"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )
        .values("item_id")
        .annotate(total_qty=Sum("available_quantity"))
    )
    for entry in stock_entries:
        warehouse_stock[entry["item_id"]] = entry["total_qty"] or Decimal("0")

    if request.method == "POST":
        all_valid = True
        forms_data = []
        for li in items_qs:
            form = LPLPOItemReviewForm(
                request.POST, instance=li, prefix=f"review_{li.pk}"
            )
            if not form.is_valid():
                all_valid = False
            forms_data.append(form)

        if all_valid:
            try:
                with transaction.atomic():
                    lplpo_obj = LPLPO.objects.select_for_update().get(pk=lplpo_obj.pk)
                    if lplpo_obj.status not in (
                        LPLPO.Status.PIC_VERIFIED,
                        LPLPO.Status.REJECTED_PIC,
                    ):
                        messages.error(
                            request,
                            "Hanya LPLPO yang sudah diverifikasi PIC atau sedang revisi PIC yang dapat ditinjau.",
                        )
                        return redirect("lplpo:lplpo_detail", pk=pk)
                    if lplpo_obj.distribution_id:
                        messages.info(
                            request,
                            "Dokumen distribusi untuk LPLPO ini sudah dibuat sebelumnya.",
                        )
                        return redirect(
                            "distribution:distribution_detail",
                            pk=lplpo_obj.distribution_id,
                        )

                    for form in forms_data:
                        form.save()

                    processed_at = timezone.now()
                    lplpo_obj.reviewed_by = request.user
                    lplpo_obj.reviewed_at = processed_at
                    lplpo_obj.rejection_reason = ""
                    lplpo_obj.save(
                        update_fields=[
                            "reviewed_by",
                            "reviewed_at",
                            "rejection_reason",
                            "updated_at",
                        ]
                    )
                    dist = _create_lplpo_distribution(
                        lplpo_obj,
                        actor=request.user,
                        processed_at=processed_at,
                    )
            except IntegrityError:
                logger.exception("LPLPO distribution creation failed")
                messages.error(
                    request,
                    "Terjadi kesalahan saat memproses LPLPO. Silakan coba lagi.",
                )
                return redirect("lplpo:lplpo_detail", pk=pk)
            except ValueError as exc:
                messages.error(
                    request,
                    f"Terjadi kesalahan saat memproses LPLPO: {exc}",
                )
                return redirect("lplpo:lplpo_detail", pk=pk)

            messages.success(
                request,
                f"LPLPO {lplpo_obj.document_number} berhasil ditinjau. "
                f"Distribusi {dist.display_identifier} telah dibuat sebagai Draft.",
            )
            return redirect("distribution:distribution_detail", pk=dist.pk)
    else:
        forms_data = [
            LPLPOItemReviewForm(instance=li, prefix=f"review_{li.pk}")
            for li in items_qs
        ]

    item_forms = []
    for li, form in zip(items_qs, forms_data):
        item_forms.append(
            {
                "item_obj": li,
                "form": form,
                "stock_gudang": warehouse_stock.get(li.item_id, Decimal("0")),
            }
        )

    grouped = {}
    for entry in item_forms:
        cat_name = (
            entry["item_obj"].item.kategori.name
            if entry["item_obj"].item.kategori
            else "Lainnya"
        )
        grouped.setdefault(cat_name, []).append(entry)

    return render(
        request,
        "lplpo/lplpo_review.html",
        {
            "lplpo": lplpo_obj,
            "grouped": grouped,
        },
    )


# ══════════════════════════ Finalize ══════════════════════════


@login_required
@perm_required("lplpo.change_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.APPROVE)
def lplpo_finalize(request, pk):
    """Legacy fallback to finalize older reviewed LPLPO rows."""
    denied = _check_instalasi_farmasi_access(request)
    if denied:
        return denied

    lplpo_obj = get_object_or_404(LPLPO.objects.select_related("facility"), pk=pk)
    denied = _check_facility_access(request, lplpo_obj, route_kind="instalasi_finalize")
    if denied:
        return denied
    if request.method != "POST":
        return redirect("lplpo:lplpo_detail", pk=pk)

    if lplpo_obj.status != LPLPO.Status.REVIEWED:
        messages.error(
            request, "Hanya LPLPO berstatus Ditinjau PIC yang dapat disetujui."
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    if lplpo_obj.distribution_id:
        messages.info(
            request,
            "Dokumen distribusi untuk LPLPO ini sudah dibuat sebelumnya.",
        )
        return redirect("distribution:distribution_detail", pk=lplpo_obj.distribution_id)

    try:
        with transaction.atomic():
            decision = resolve_approval_authority(
                request.user,
                ModuleAccess.Module.LPLPO,
                role_gated=False,
                for_update=True,
            )
            if not decision.allowed:
                raise PermissionDenied("Anda tidak memiliki wewenang persetujuan LPLPO.")
            actor = decision.actor or request.user
            lplpo_obj = LPLPO.objects.select_for_update().get(pk=lplpo_obj.pk)
            _check_facility_access_for_user(
                actor,
                lplpo_obj,
                route_kind="instalasi_finalize",
            )
            if lplpo_obj.status != LPLPO.Status.REVIEWED:
                messages.error(
                    request, "Hanya LPLPO berstatus Ditinjau PIC yang dapat disetujui."
                )
                return redirect("lplpo:lplpo_detail", pk=pk)
            if lplpo_obj.distribution_id:
                messages.info(
                    request,
                    "Dokumen distribusi untuk LPLPO ini sudah dibuat sebelumnya.",
                )
                return redirect(
                    "distribution:distribution_detail",
                    pk=lplpo_obj.distribution_id,
                )
            dist = _create_lplpo_distribution(
                lplpo_obj,
                actor=actor,
                processed_at=timezone.now(),
            )
            lplpo_obj.refresh_from_db(fields=("approved_at",))
            record_authority_exercise(
                decision,
                actor=actor,
                module=ModuleAccess.Module.LPLPO,
                action="finalize_legacy",
                target=lplpo_obj,
                exercised_at=lplpo_obj.approved_at,
            )

    except IntegrityError:
        logger.exception("LPLPO distribution creation failed")
        messages.error(
            request,
            "Terjadi kesalahan saat memproses LPLPO. Silakan coba lagi.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)
    except ValueError as exc:
        messages.error(request, f"Terjadi kesalahan saat memfinalisasi LPLPO: {exc}")
        return redirect("lplpo:lplpo_detail", pk=pk)

    messages.success(
        request,
        f"LPLPO {lplpo_obj.document_number} disetujui. "
        f"Distribusi {dist.display_identifier} telah dibuat sebagai Draft.",
    )
    return redirect("distribution:distribution_detail", pk=dist.pk)


# ══════════════════════════ Print ══════════════════════════


@login_required
@perm_required("lplpo.view_lplpo")
def lplpo_print(request, pk):
    """Print-friendly HTML version of the LPLPO."""
    lplpo_obj = get_object_or_404(
        LPLPO.objects.select_related(
            "facility",
            "created_by",
            "verified_by",
            "reviewed_by",
            "approved_by",
        ),
        pk=pk,
    )
    denied = _check_facility_access(request, lplpo_obj, route_kind="print")
    if denied:
        return denied

    items = lplpo_obj.items.select_related(
        "item", "item__satuan", "item__kategori"
    ).order_by("item__kategori__sort_order", "item__nama_barang")

    grouped_items = {}
    for li in items:
        cat_name = li.item.kategori.name if li.item.kategori else "Lainnya"
        grouped_items.setdefault(cat_name, []).append(li)

    return render(
        request,
        "lplpo/lplpo_print.html",
        {
            "lplpo": lplpo_obj,
            "grouped_items": grouped_items,
        },
    )


@login_required
@perm_required("lplpo.view_lplpo")
def lplpo_print_report(request):
    """Print-friendly report for submitted LPLPO queue."""
    if getattr(request.user, "role", "") == "PUSKESMAS":
        return redirect("lplpo:lplpo_my_list")

    queryset, filter_context = _get_filtered_lplpo_queryset(request)

    return render(
        request,
        "lplpo/lplpo_report_print.html",
        {
            "lplpos": queryset,
            **filter_context,
        },
    )


# ══════════════════════════ Delete ══════════════════════════


@login_required
@perm_required("lplpo.delete_lplpo")
@module_scope_required(ModuleAccess.Module.LPLPO, ModuleAccess.Scope.OPERATE)
@serialize_facility_document("lplpo.LPLPO")
def lplpo_delete(request, pk):
    """Delete a DRAFT LPLPO document."""
    _check_puskesmas_draft_action_access(request)

    lplpo_obj = get_object_or_404(LPLPO, pk=pk)

    if request.method != "POST":
        return redirect("lplpo:lplpo_detail", pk=pk)

    # Enforce facility scope
    denied = _check_facility_access(request, lplpo_obj, route_kind="draft_mutation")
    if denied:
        return denied

    if lplpo_obj.status not in (
        LPLPO.Status.DRAFT,
        LPLPO.Status.REJECTED_PUSKESMAS,
    ):
        messages.error(
            request,
            "Hanya LPLPO berstatus Draft atau Ditolak yang dapat dihapus.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)

    if lplpo_obj.inventory_backed:
        messages.error(request, "LPLPO berbasis inventaris dan riwayat adopsinya harus dipertahankan.")
        return redirect("lplpo:lplpo_detail", pk=pk)
    doc_number = lplpo_obj.document_number
    facility_id = lplpo_obj.facility_id
    if has_authority_exercise(lplpo_obj):
        messages.error(
            request,
            "LPLPO tidak dapat dihapus karena memiliki riwayat penggunaan delegasi wewenang.",
        )
        return redirect("lplpo:lplpo_detail", pk=pk)
    lplpo_obj.delete()
    if is_super_admin(request.user):
        logger.info(
            "super_admin_deleted_lplpo",
            extra={
                "user_id": request.user.pk,
                "facility_id": facility_id,
                "document_number": doc_number,
            },
        )
    messages.success(request, f"LPLPO {doc_number} berhasil dihapus.")

    if request.user.role == User.Role.PUSKESMAS:
        return redirect("lplpo:lplpo_my_list")
    return redirect("lplpo:lplpo_list")
