import json
import logging
from csv import Error as CSVError

from django.contrib import admin
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import path
from django.utils.decorators import method_decorator
from django import forms

import csv

from apps.core.rate_limits import receiving_mutation_ratelimit
from apps.core.stock_csv_import import can_import_stock
from apps.users.models import ModuleAccess

from .csv_import import RECEIVING_CSV_HEADERS, post_legacy_receiving_csv
from .models import (
    Receiving,
    ReceivingItem,
    ReceivingDocument,
    ReceivingOrderItem,
    ReceivingTypeOption,
)
from apps.core.upload_validation import validate_csv_upload, validate_receiving_document_upload


logger = logging.getLogger("security")
CSV_IMPORT_MAX_SIZE_BYTES = 2 * 1024 * 1024
RECEIVING_DOCUMENT_MAX_SIZE_BYTES = 10 * 1024 * 1024

# ── Inlines ────────────────────────────────────────────────


class DraftReceivingInlineMixin:
    def _parent_is_draft(self, obj):
        return obj is None or obj.status == Receiving.Status.DRAFT

    def has_add_permission(self, request, obj=None):
        return super().has_add_permission(request, obj) and self._parent_is_draft(obj)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and self._parent_is_draft(obj)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and self._parent_is_draft(obj)


class ReceivingItemInline(DraftReceivingInlineMixin, admin.TabularInline):
    model = ReceivingItem
    extra = 1
    fields = ("item", "quantity", "batch_lot", "expiry_date", "unit_price", "location")
    raw_id_fields = ("item",)


class ReceivingOrderItemInline(DraftReceivingInlineMixin, admin.TabularInline):
    model = ReceivingOrderItem
    extra = 1
    fields = (
        "item",
        "planned_quantity",
        "received_quantity",
        "unit_price",
        "is_cancelled",
    )
    readonly_fields = ("received_quantity",)
    raw_id_fields = ("item",)


class ReceivingDocumentInlineForm(forms.ModelForm):
    class Meta:
        model = ReceivingDocument
        fields = "__all__"
        widgets = {
            "file": forms.FileInput(),
        }

    def clean_file(self):
        uploaded_file = self.cleaned_data.get("file")
        if uploaded_file and not hasattr(uploaded_file, "url"):
            self.cleaned_file_type = validate_receiving_document_upload(
                uploaded_file,
                max_size_bytes=RECEIVING_DOCUMENT_MAX_SIZE_BYTES,
            )
        return uploaded_file

    def save(self, commit=True):
        instance = super().save(commit=False)
        uploaded_file = self.cleaned_data.get("file")
        if uploaded_file and not hasattr(uploaded_file, "url"):
            instance.file_name = uploaded_file.name
            instance.file_type = getattr(self, "cleaned_file_type", instance.file_type)
        if commit:
            instance.save()
        return instance


class ReceivingDocumentInline(admin.TabularInline):
    model = ReceivingDocument
    form = ReceivingDocumentInlineForm
    extra = 0
    fields = ("file", "file_name", "file_type")


@admin.register(ReceivingTypeOption)
class ReceivingTypeOptionAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "is_active",
        "is_system",
        "requires_supplier",
        "sort_order",
        "created_at",
    )
    list_filter = ("is_active", "is_system", "requires_supplier")
    search_fields = ("code", "name")
    ordering = ("sort_order", "name")

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(super().get_readonly_fields(request, obj))
        readonly_fields.append("is_system")
        if obj and obj.is_system:
            readonly_fields.append("code")
        return readonly_fields

    def has_delete_permission(self, request, obj=None):
        has_permission = super().has_delete_permission(request, obj)
        if obj and obj.is_system:
            return False
        return has_permission

    def delete_queryset(self, request, queryset):
        if queryset.filter(is_system=True).exists():
            raise PermissionDenied("System receiving types cannot be deleted.")
        super().delete_queryset(request, queryset)


# ── CSV Import Form ────────────────────────────────────────


class ReceivingCSVImportForm(forms.Form):
    csv_file = forms.FileField(
        label="File CSV",
        help_text="Format: import_group, receiving_type, receiving_date, "
        "supplier_code, sumber_dana_code, location_code, item_code, "
        "quantity, batch_lot, expiry_date, unit_price",
    )

    def clean_csv_file(self):
        csv_file = self.cleaned_data.get("csv_file")
        return validate_csv_upload(
            csv_file,
            max_size_bytes=CSV_IMPORT_MAX_SIZE_BYTES,
        )


# ── Admin ──────────────────────────────────────────────────


@admin.register(Receiving)
class ReceivingAdmin(admin.ModelAdmin):
    list_display = (
        "document_number",
        "import_group",
        "receiving_type",
        "receiving_date",
        "supplier",
        "sumber_dana",
        "status",
        "created_by",
    )
    list_filter = ("receiving_type", "status", "sumber_dana")
    search_fields = ("document_number", "supplier__name", "paper_reference")
    date_hierarchy = "receiving_date"
    inlines = [ReceivingOrderItemInline, ReceivingItemInline, ReceivingDocumentInline]
    raw_id_fields = ("supplier", "created_by")
    readonly_fields = (
        "document_number",
        "paper_reference",
        "import_group",
        "status",
        "verified_by",
        "verified_at",
        "approved_by",
        "approved_at",
        "closed_by",
        "closed_at",
        "closed_reason",
        "cancelled_by",
        "cancelled_at",
        "cancel_reason",
    )
    actions = None
    list_per_page = 25

    change_list_template = "admin/receiving/receiving_changelist.html"

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(super().get_readonly_fields(request, obj))
        if obj is not None and obj.status != Receiving.Status.DRAFT:
            readonly_fields.extend(
                field.name for field in self.model._meta.fields if field.editable
            )
        return tuple(dict.fromkeys(readonly_fields))

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.status != Receiving.Status.DRAFT:
            return False
        return super().has_delete_permission(request, obj)

    def save_formset(self, request, form, formset, change):
        if formset.model is not ReceivingDocument:
            return super().save_formset(request, form, formset, change)

        instances = formset.save(commit=False)
        for deleted in formset.deleted_objects:
            deleted.delete()

        for instance in instances:
            is_new = instance.pk is None
            instance.save()
            security_logger_payload = {
                "event": "receiving_document_upload_succeeded",
                "username": request.user.username,
                "receiving_id": instance.receiving_id,
                "document_id": instance.pk,
                "filename": instance.file_name,
                "mime_type": instance.file_type,
                "created": is_new,
            }
            logger.info(json.dumps(security_logger_payload, sort_keys=True))

        formset.save_m2m()

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "export-csv-template/",
                self.admin_site.admin_view(self.export_csv_template_view),
                name="receiving_export_csv_template",
            ),
            path(
                "import-csv/",
                self.admin_site.admin_view(self.import_csv_view),
                name="receiving_import_csv",
            ),
        ]
        return custom_urls + urls

    def can_import(self, request):
        return self.has_add_permission(request) and can_import_stock(
            request.user, ModuleAccess.Module.RECEIVING,
        )

    def changelist_view(self, request, extra_context=None):
        return super().changelist_view(
            request, {**(extra_context or {}), "can_import_csv": self.can_import(request)},
        )

    def export_csv_template_view(self, request):
        """Download the CSV template accepted by the custom receiving importer."""
        if not self.can_import(request):
            logger.warning(
                json.dumps(
                    {
                        "event": "receiving_csv_template_export_denied",
                        "username": getattr(request.user, "username", "anonymous"),
                    },
                    sort_keys=True,
                )
            )
            raise PermissionDenied

        response = HttpResponse(
            content_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="receiving_template.csv"'
            },
        )
        writer = csv.writer(response)
        writer.writerow(RECEIVING_CSV_HEADERS)
        logger.info(
            json.dumps(
                {
                    "event": "receiving_csv_template_exported",
                    "username": request.user.username,
                },
                sort_keys=True,
            )
        )
        return response

    @method_decorator(receiving_mutation_ratelimit)
    def import_csv_view(self, request):
        """Custom CSV import view for bulk receiving + stock creation."""
        if not self.can_import(request):
            logger.warning(
                json.dumps(
                    {
                        "event": "receiving_csv_import_denied",
                        "username": getattr(request.user, "username", "anonymous"),
                    },
                    sort_keys=True,
                )
            )
            raise PermissionDenied

        if request.method == "POST":
            form = ReceivingCSVImportForm(request.POST, request.FILES)
            if form.is_valid():
                try:
                    result = self._process_csv(
                        form.cleaned_data["csv_file"],
                        request.user,
                    )
                    logger.info(
                        json.dumps(
                            {
                                "event": "receiving_csv_import_succeeded",
                                "filename": form.cleaned_data["csv_file"].name,
                                "receivings": result["receivings"],
                                "items": result["items"],
                                "stock": result["stock"],
                                "transactions": result["transactions"],
                                "username": request.user.username,
                            },
                            sort_keys=True,
                        )
                    )
                    messages.success(
                        request,
                        f"Import berhasil: {result['receivings']} penerimaan, "
                        f"{result['items']} item, {result['stock']} stok, "
                        f"{result['transactions']} transaksi dibuat.",
                    )
                    return redirect("..")
                except (UnicodeDecodeError, CSVError, ValueError, ValidationError) as exc:
                    logger.warning(
                        json.dumps(
                            {
                                "event": "receiving_csv_import_failed",
                                "filename": form.cleaned_data["csv_file"].name,
                                "reason": str(exc),
                                "username": request.user.username,
                            },
                            sort_keys=True,
                        )
                    )
                    messages.error(request, f"Import gagal: {exc}")
                except Exception:
                    logger.exception(
                        json.dumps(
                            {
                                "event": "receiving_csv_import_crashed",
                                "filename": form.cleaned_data["csv_file"].name,
                                "username": request.user.username,
                            },
                            sort_keys=True,
                        )
                    )
                    messages.error(request, "Import gagal karena kesalahan internal.")
        else:
            form = ReceivingCSVImportForm()

        return render(
            request,
            "admin/receiving/csv_import.html",
            {
                "form": form,
                "title": "Import Penerimaan dari CSV",
                "opts": self.model._meta,
            },
        )

    def _process_csv(self, csv_file, user):
        return post_legacy_receiving_csv(csv_file, user)
