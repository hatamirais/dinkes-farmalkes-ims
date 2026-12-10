from datetime import date

from django import forms
from django.core.validators import MinValueValidator
from django.db.models import F
from django.forms import BaseInlineFormSet, inlineformset_factory

from apps.core.decimal_validation import validate_finite_decimal
from apps.users.models import User

from .models import Distribution, DistributionItem
from apps.stock.models import Stock


class DistributionDeliveryDateFilterForm(forms.Form):
    delivered_from = forms.DateField(
        label="Distribusi dari",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date", "min": "1000-01-01"}),
        validators=[MinValueValidator(date(1000, 1, 1), message="Tahun tanggal tidak valid.")],
    )
    delivered_to = forms.DateField(
        label="Distribusi sampai",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date", "min": "1000-01-01"}),
        validators=[MinValueValidator(date(1000, 1, 1), message="Tahun tanggal tidak valid.")],
    )

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("delivered_from")
        end = cleaned_data.get("delivered_to")
        if start and end and start > end:
            self.add_error("delivered_to", "Tanggal akhir tidak boleh sebelum tanggal awal.")
        return cleaned_data


class StockByItemSelect(forms.Select):
    def create_option(
        self, name, value, label, selected, index, subindex=None, attrs=None
    ):
        option = super().create_option(
            name, value, label, selected, index, subindex=subindex, attrs=attrs
        )
        instance = getattr(value, "instance", None)
        if instance is not None and getattr(instance, "item_id", None):
            option.setdefault("attrs", {})["data-item-id"] = str(instance.item_id)
        return option


class DistributionForm(forms.ModelForm):
    assigned_staff = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(is_active=True).order_by("full_name", "username"),
        required=False,
        label="Petugas",
        widget=forms.CheckboxSelectMultiple,
        help_text="Pilih petugas yang terlibat dalam proses distribusi ini.",
    )

    class Meta:
        model = Distribution
        fields = [
            "distribution_type",
            "request_date",
            "facility",
            "program",
            "notes",
        ]
        widgets = {
            "distribution_type": forms.Select(attrs={"class": "ims-control"}),
            "request_date": forms.DateInput(
                attrs={"class": "ims-control", "type": "date"}
            ),
            "facility": forms.Select(attrs={"class": "ims-control"}),
            "program": forms.TextInput(
                attrs={
                    "class": "ims-control",
                    "placeholder": "Contoh: TB, HIV, Imunisasi",
                }
            ),
            "notes": forms.Textarea(attrs={"class": "ims-control", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        self.forced_distribution_type = kwargs.pop("forced_distribution_type", None)
        super().__init__(*args, **kwargs)
        self.fields["program"].required = False
        if self.instance.pk and self.instance.document_number:
            self.fields["request_date"].disabled = True
            self.fields["request_date"].help_text = (
                "Tanggal permintaan dikunci setelah nomor dokumen diterbitkan."
            )
        if self.instance.pk:
            self.fields["distribution_type"].required = False
        # Remove LPLPO from manual selection unless this is a generated LPLPO distribution
        if not self._is_generated_lplpo_distribution():
            self.fields["distribution_type"].choices = [
                choice
                for choice in self.fields["distribution_type"].choices
                if choice[0] != Distribution.DistributionType.LPLPO
            ]
        if self.forced_distribution_type:
            self.fields["distribution_type"].required = False
            self.fields["distribution_type"].initial = self.forced_distribution_type
        if self.instance.pk:
            self.fields[
                "assigned_staff"
            ].initial = self.instance.staff_assignments.values_list(
                "user_id", flat=True
            )
        elif user is not None:
            self.fields["assigned_staff"].initial = [user.pk]

    def _is_generated_lplpo_distribution(self):
        return bool(
            self.instance.pk and self.instance.is_generated_lplpo_distribution
        )

    def clean_distribution_type(self):
        if self.forced_distribution_type:
            return self.forced_distribution_type
        distribution_type = self.cleaned_data.get("distribution_type")
        if distribution_type:
            return distribution_type
        if self.instance.pk:
            return self.instance.distribution_type
        return distribution_type

    def _get_effective_distribution_type(self):
        if self.forced_distribution_type:
            return self.forced_distribution_type
        if self.instance.pk:
            return self.instance.distribution_type
        return None

    def clean(self):
        cleaned_data = super().clean()
        submitted_distribution_type = self.data.get(
            self.add_prefix("distribution_type")
        )
        if submitted_distribution_type is not None:
            submitted_distribution_type = str(submitted_distribution_type)
        if (
            submitted_distribution_type == Distribution.DistributionType.LPLPO
            and not self._is_generated_lplpo_distribution()
        ):
            self.add_error(
                "distribution_type",
                "Distribusi tipe LPLPO hanya dapat dibuat dari dokumen LPLPO yang sudah diajukan oleh Puskesmas.",
            )
        return cleaned_data


class DistributionItemForm(forms.ModelForm):
    LOCKED_LPLPO_HELP_TEXT = (
        "Jumlah untuk distribusi hasil review LPLPO dikunci dan hanya dapat diubah "
        "dari dokumen LPLPO sumber."
    )

    class Meta:
        model = DistributionItem
        fields = ["item", "quantity_requested", "quantity_approved", "stock", "notes"]
        widgets = {
            "item": forms.Select(
                attrs={
                    "class": "ims-control form-select-sm js-typeahead-select js-item-select"
                }
            ),
            "quantity_requested": forms.NumberInput(
                attrs={"class": "ims-control form-control-sm", "min": "1"}
            ),
            "quantity_approved": forms.NumberInput(
                attrs={"class": "ims-control form-control-sm", "min": "0"}
            ),
            "stock": StockByItemSelect(
                attrs={"class": "ims-control form-select-sm js-stock-select"}
            ),
            "notes": forms.TextInput(attrs={"class": "ims-control form-control-sm"}),
        }

    def __init__(self, *args, **kwargs):
        self.lock_quantity_fields = kwargs.pop("lock_quantity_fields", False)
        super().__init__(*args, **kwargs)
        self.fields["item"].label_from_instance = lambda obj: obj.picker_label
        if "quantity_approved" in self.fields:
            self.fields["quantity_approved"].required = False
        self.fields["stock"].required = False
        self.fields["notes"].required = False
        # FEFO default: only show batches with available stock, ordered by earliest expiry
        self.fields["stock"].queryset = (
            Stock.objects.select_related("item", "sumber_dana")
            .filter(quantity__gt=F("reserved"))
            .order_by(F("expiry_date").asc(nulls_last=True), "item_id", "batch_lot")
        )
        self.fields["stock"].label_from_instance = lambda obj: obj.picker_label
        if self.lock_quantity_fields:
            for field_name in ("item", "quantity_requested", "quantity_approved"):
                self.fields[field_name].disabled = True
                existing_class = self.fields[field_name].widget.attrs.get("class", "")
                self.fields[field_name].widget.attrs["class"] = (
                    f"{existing_class} bg-body-tertiary".strip()
                )
            self.fields["quantity_requested"].help_text = self.LOCKED_LPLPO_HELP_TEXT
            self.fields["quantity_approved"].help_text = self.LOCKED_LPLPO_HELP_TEXT

    def clean(self):
        cleaned_data = super().clean()
        item = cleaned_data.get("item")
        stock = cleaned_data.get("stock")
        quantity_requested = cleaned_data.get("quantity_requested")
        quantity_approved = cleaned_data.get("quantity_approved")

        if quantity_requested is not None:
            try:
                quantity_requested = validate_finite_decimal(
                    quantity_requested,
                    field_label="Jumlah",
                )
                cleaned_data["quantity_requested"] = quantity_requested
            except forms.ValidationError as exc:
                self.add_error("quantity_requested", exc)
                quantity_requested = None

        if quantity_approved is not None:
            try:
                quantity_approved = validate_finite_decimal(
                    quantity_approved,
                    field_label="Jumlah disetujui",
                )
                cleaned_data["quantity_approved"] = quantity_approved
            except forms.ValidationError as exc:
                self.add_error("quantity_approved", exc)
                quantity_approved = None

        if stock and item and stock.item_id != item.id:
            self.add_error(
                "stock", "Batch stok harus sesuai dengan barang yang dipilih."
            )

        if (
            quantity_requested is not None
            and quantity_requested <= 0
            and not (self.lock_quantity_fields and quantity_requested == 0)
        ):
            self.add_error("quantity_requested", "Jumlah harus lebih dari 0.")

        if quantity_approved is not None and quantity_approved <= 0:
            self.add_error(
                "quantity_approved", "Jumlah disetujui harus lebih dari 0."
            )

        if (
            stock is not None
            and quantity_approved is not None
            and quantity_approved > stock.available_quantity
        ):
            self.add_error(
                "quantity_approved",
                "Jumlah disetujui melebihi stok batch yang tersedia.",
            )

        return cleaned_data


class LockedLPLPODistributionItemBaseFormSet(BaseInlineFormSet):
    structure_locked_error = (
        "Baris distribusi hasil LPLPO tidak dapat ditambah, dihapus, atau diganti "
        "pada tahap pemilihan batch."
    )

    def clean(self):
        super().clean()

        if self.total_form_count() != self.initial_form_count():
            raise forms.ValidationError(self.structure_locked_error)

        if any(self.errors):
            return

        for form in self.forms:
            if form.cleaned_data.get("DELETE"):
                raise forms.ValidationError(self.structure_locked_error)
            if not form.instance.pk:
                raise forms.ValidationError(self.structure_locked_error)


DistributionItemFormSet = inlineformset_factory(
    Distribution,
    DistributionItem,
    form=DistributionItemForm,
    extra=3,
    can_delete=True,
)

LockedLPLPODistributionItemFormSet = inlineformset_factory(
    Distribution,
    DistributionItem,
    form=DistributionItemForm,
    formset=LockedLPLPODistributionItemBaseFormSet,
    extra=0,
    can_delete=False,
)
