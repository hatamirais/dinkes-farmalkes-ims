from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.core.query_params import clean_search_term
from apps.core.decorators import module_scope_required, perm_required
from apps.core.models import DocumentNumberRule
from apps.core.numbering import issue_document_number, void_document_number
from apps.stock.models import Stock, Transaction
from apps.users.access import (
    can_approve_module_change,
    has_authority_exercise,
    record_authority_exercise,
    resolve_approval_authority,
)
from apps.users.models import ModuleAccess

from .forms import RecallForm, RecallItemFormSet
from .models import Recall


@login_required
def recall_list(request):
    queryset = Recall.objects.select_related("supplier", "created_by").order_by(
        "-recall_date"
    )

    search = clean_search_term(request.GET.get("q", ""))
    if search:
        queryset = queryset.filter(
            Q(document_number__icontains=search) | Q(supplier__name__icontains=search)
        )

    status = clean_search_term(request.GET.get("status"), 50)
    if status:
        queryset = queryset.filter(status=status)

    paginator = Paginator(queryset, 25)
    recalls = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "recall/recall_list.html",
        {
            "recalls": recalls,
            "search": search,
            "selected_status": status or "",
            "status_choices": Recall.Status.choices,
        },
    )


@login_required
@perm_required("recall.add_recall")
def recall_create(request):
    if request.method == "POST":
        form = RecallForm(request.POST)
        formset = RecallItemFormSet(request.POST, prefix="items")

        if form.is_valid() and formset.is_valid():
            recall = form.save(commit=False)
            recall.created_by = request.user
            recall.status = Recall.Status.DRAFT
            recall.save()

            formset.instance = recall
            formset.save()

            messages.success(
                request,
                "Draft recall berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan.",
            )
            return redirect("recall:recall_detail", pk=recall.pk)
    else:
        form = RecallForm()
        formset = RecallItemFormSet(prefix="items")

    return render(
        request,
        "recall/recall_form.html",
        {
            "form": form,
            "formset": formset,
            "title": "Buat Recall Baru",
            "is_edit": False,
        },
    )


@login_required
@perm_required("recall.change_recall")
def recall_edit(request, pk):
    recall = get_object_or_404(Recall, pk=pk)

    if request.method == "POST":
        with transaction.atomic():
            recall = Recall.objects.select_for_update().get(pk=pk)
            if recall.status not in (Recall.Status.DRAFT, Recall.Status.SUBMITTED):
                messages.error(request, "Hanya recall Draft/Diajukan yang dapat diubah.")
                return redirect("recall:recall_detail", pk=recall.pk)

            form = RecallForm(request.POST, instance=recall)
            formset = RecallItemFormSet(request.POST, instance=recall, prefix="items")

            if form.is_valid() and formset.is_valid():
                form.save()
                formset.save()
                messages.success(
                    request,
                    f"Recall {recall.document_number or 'draft'} berhasil diperbarui.",
                )
                return redirect("recall:recall_detail", pk=recall.pk)
    else:
        if recall.status not in (Recall.Status.DRAFT, Recall.Status.SUBMITTED):
            messages.error(request, "Hanya recall Draft/Diajukan yang dapat diubah.")
            return redirect("recall:recall_detail", pk=recall.pk)
        form = RecallForm(instance=recall)
        formset = RecallItemFormSet(instance=recall, prefix="items")

    return render(
        request,
        "recall/recall_form.html",
        {
            "form": form,
            "formset": formset,
            "title": f"Edit Recall {recall.document_number or 'draft'}",
            "is_edit": True,
            "recall": recall,
        },
    )


@login_required
def recall_detail(request, pk):
    recall = get_object_or_404(
        Recall.objects.select_related("supplier", "created_by", "verified_by"),
        pk=pk,
    )
    items = recall.items.select_related(
        "item",
        "item__satuan",
        "stock",
        "stock__location",
        "stock__sumber_dana",
    )

    return render(
        request,
        "recall/recall_detail.html",
        {
            "recall": recall,
            "items": items,
            "can_step_back_to_verified": (
                recall.status == Recall.Status.COMPLETED
                and can_approve_module_change(
                    request.user, ModuleAccess.Module.RECALL, "recall.change_recall"
                )
            ),
        },
    )


@login_required
@perm_required("recall.change_recall")
def recall_submit(request, pk):
    recall = get_object_or_404(Recall, pk=pk)
    if request.method != "POST":
        return redirect("recall:recall_detail", pk=pk)

    if recall.status != Recall.Status.DRAFT:
        messages.error(request, "Hanya recall Draft yang dapat diajukan.")
        return redirect("recall:recall_detail", pk=pk)

    if not recall.items.exists():
        messages.error(request, "Tambahkan minimal 1 item sebelum mengajukan recall.")
        return redirect("recall:recall_detail", pk=pk)

    try:
        with transaction.atomic():
            recall = Recall.objects.select_for_update().get(pk=recall.pk)
            issue_document_number(
                DocumentNumberRule.Key.RECALL,
                business_date=recall.recall_date,
                target=recall,
                actor=request.user,
            )
            recall.status = Recall.Status.SUBMITTED
            recall.save(update_fields=["status", "updated_at"])
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
        return redirect("recall:recall_detail", pk=pk)
    messages.success(request, f"Recall {recall.document_number} berhasil diajukan.")
    return redirect("recall:recall_detail", pk=pk)


@login_required
@perm_required("recall.change_recall")
@module_scope_required(ModuleAccess.Module.RECALL, ModuleAccess.Scope.APPROVE)
def recall_verify(request, pk):
    recall = get_object_or_404(Recall, pk=pk)
    if request.method != "POST":
        return redirect("recall:recall_detail", pk=pk)

    if recall.status != Recall.Status.SUBMITTED:
        messages.error(
            request, "Hanya recall berstatus Diajukan yang dapat diverifikasi."
        )
        return redirect("recall:recall_detail", pk=pk)

    recall_items = list(recall.items.select_related("item", "stock"))
    if not recall_items:
        messages.error(request, "Recall tidak memiliki item untuk diverifikasi.")
        return redirect("recall:recall_detail", pk=pk)

    try:
        with transaction.atomic():
            decision = resolve_approval_authority(
                request.user,
                ModuleAccess.Module.RECALL,
                role_gated=False,
                for_update=True,
            )
            if not decision.allowed:
                raise PermissionDenied("Anda tidak memiliki wewenang verifikasi recall.")
            recall = Recall.objects.select_for_update().get(pk=recall.pk)
            if recall.status != Recall.Status.SUBMITTED:
                messages.error(
                    request, "Hanya recall berstatus Diajukan yang dapat diverifikasi."
                )
                return redirect("recall:recall_detail", pk=pk)
            recall_items = list(recall.items.select_related("item", "stock"))
            # Lock every affected stock row in one query ordered by primary key
            # so concurrent workflows acquire row locks in the same order.
            locked_stocks = {
                locked.pk: locked
                for locked in Stock.objects.select_for_update()
                .filter(pk__in={recall_item.stock_id for recall_item in recall_items})
                .order_by("pk")
            }
            for recall_item in recall_items:
                stock = locked_stocks.get(recall_item.stock_id)
                if stock is None:
                    raise Stock.DoesNotExist(
                        f"Batch stok untuk {recall_item.item.nama_barang} tidak ditemukan."
                    )

                if stock.item_id != recall_item.item_id:
                    raise ValueError(
                        f"Batch stok tidak sesuai untuk item {recall_item.item.nama_barang}."
                    )

                if recall_item.quantity > stock.available_quantity:
                    raise ValueError(
                        f"Stok tidak cukup untuk {recall_item.item.nama_barang}. "
                        f"Tersedia {stock.available_quantity}, diminta {recall_item.quantity}."
                    )

                stock.quantity = stock.quantity - recall_item.quantity
                stock.save(update_fields=["quantity", "updated_at"])

                Transaction.objects.create(
                    transaction_type=Transaction.TransactionType.OUT,
                    item=recall_item.item,
                    location=stock.location,
                    batch_lot=stock.batch_lot,
                    quantity=recall_item.quantity,
                    unit_price=stock.unit_price,
                    source_document_number=stock.source_document_number,
                    sumber_dana=stock.sumber_dana,
                    reference_type=Transaction.ReferenceType.RECALL,
                    reference_id=recall.id,
                    user=decision.actor,
                    notes=f"Recall {recall.document_number}: {recall_item.notes}".strip(),
                )

            recall.status = Recall.Status.VERIFIED
            recall.verified_by = decision.actor
            recall.verified_at = timezone.now()
            recall.save(
                update_fields=["status", "verified_by", "verified_at", "updated_at"]
            )
            record_authority_exercise(
                decision,
                actor=decision.actor,
                module=ModuleAccess.Module.RECALL,
                action="verify",
                target=recall,
                exercised_at=recall.verified_at,
            )

    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("recall:recall_detail", pk=pk)

    messages.success(
        request,
        f"Recall {recall.document_number} berhasil diverifikasi dan stok diperbarui.",
    )
    return redirect("recall:recall_detail", pk=pk)


@login_required
@perm_required("recall.change_recall")
@module_scope_required(ModuleAccess.Module.RECALL, ModuleAccess.Scope.APPROVE)
def recall_complete(request, pk):
    recall = get_object_or_404(Recall, pk=pk)
    if request.method != "POST":
        return redirect("recall:recall_detail", pk=pk)

    if recall.status != Recall.Status.VERIFIED:
        messages.error(
            request, "Hanya recall terverifikasi yang dapat ditandai selesai."
        )
        return redirect("recall:recall_detail", pk=pk)

    with transaction.atomic():
        decision = resolve_approval_authority(
            request.user,
            ModuleAccess.Module.RECALL,
            role_gated=False,
            for_update=True,
        )
        if not decision.allowed:
            raise PermissionDenied("Anda tidak memiliki wewenang penyelesaian recall.")
        recall = Recall.objects.select_for_update().get(pk=recall.pk)
        if recall.status != Recall.Status.VERIFIED:
            messages.error(
                request, "Hanya recall terverifikasi yang dapat ditandai selesai."
            )
            return redirect("recall:recall_detail", pk=pk)
        recall.status = Recall.Status.COMPLETED
        recall.completed_by = decision.actor
        recall.completed_at = timezone.now()
        recall.save(
            update_fields=["status", "completed_by", "completed_at", "updated_at"]
        )
        record_authority_exercise(
            decision,
            actor=decision.actor,
            module=ModuleAccess.Module.RECALL,
            action="complete",
            target=recall,
            exercised_at=recall.completed_at,
        )
    messages.success(request, f"Recall {recall.document_number} ditandai selesai.")
    return redirect("recall:recall_detail", pk=pk)


@login_required
@perm_required("recall.change_recall")
def recall_reset_to_draft(request, pk):
    recall = get_object_or_404(Recall, pk=pk)
    if request.method != "POST":
        return redirect("recall:recall_detail", pk=pk)

    if recall.status == Recall.Status.SUBMITTED:
        recall.status = Recall.Status.DRAFT
        recall.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Recall {recall.document_number} dikembalikan ke Draft.")
        return redirect("recall:recall_detail", pk=pk)

    if recall.status in {Recall.Status.VERIFIED, Recall.Status.COMPLETED}:
        messages.error(
            request,
            "Recall yang sudah memotong stok tidak dapat dikembalikan ke Draft.",
        )
        return redirect("recall:recall_detail", pk=pk)

    messages.error(request, "Status recall saat ini tidak dapat dikembalikan ke Draft.")
    return redirect("recall:recall_detail", pk=pk)


@login_required
@perm_required("recall.change_recall")
def recall_step_back(request, pk):
    recall = get_object_or_404(Recall, pk=pk)
    if request.method != "POST":
        return redirect("recall:recall_detail", pk=pk)

    if recall.status == Recall.Status.SUBMITTED:
        recall.status = Recall.Status.DRAFT
        recall.save(update_fields=["status", "updated_at"])
    elif recall.status == Recall.Status.COMPLETED:
        if not can_approve_module_change(
            request.user, ModuleAccess.Module.RECALL, "recall.change_recall"
        ):
            raise PermissionDenied(
                "Anda tidak memiliki level akses modul yang diperlukan."
            )
        recall.status = Recall.Status.VERIFIED
        recall.completed_by = None
        recall.completed_at = None
        recall.save(
            update_fields=["status", "completed_by", "completed_at", "updated_at"]
        )
    else:
        if recall.status == Recall.Status.VERIFIED:
            messages.error(
                request,
                "Recall terverifikasi tidak dapat dikembalikan ke status sebelumnya karena stok sudah diperbarui.",
            )
        else:
            messages.error(
                request,
                "Status recall saat ini tidak memiliki status sebelumnya.",
            )
        return redirect("recall:recall_detail", pk=pk)

    messages.success(
        request,
        f"Recall {recall.document_number} dikembalikan ke status {recall.get_status_display()}.",
    )
    return redirect("recall:recall_detail", pk=pk)


@login_required
@perm_required("recall.delete_recall")
def recall_delete(request, pk):
    recall = get_object_or_404(Recall, pk=pk)
    if request.method != "POST":
        return redirect("recall:recall_detail", pk=pk)

    if recall.status != Recall.Status.DRAFT:
        messages.error(request, "Hanya recall Draft yang dapat dihapus.")
        return redirect("recall:recall_detail", pk=pk)

    doc_number = recall.document_number
    with transaction.atomic():
        recall = Recall.objects.select_for_update().get(pk=recall.pk)
        if has_authority_exercise(recall):
            messages.error(
                request,
                "Recall tidak dapat dihapus karena memiliki riwayat penggunaan delegasi wewenang.",
            )
            return redirect("recall:recall_detail", pk=pk)
        void_document_number(
            recall,
            actor=request.user,
            reason="Recall dihapus dari status Draft.",
        )
        recall.delete()
    messages.success(request, f"Recall {doc_number} berhasil dihapus.")
    return redirect("recall:recall_list")
