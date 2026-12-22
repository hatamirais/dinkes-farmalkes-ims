from unicodedata import normalize

from django import forms
from django.utils import timezone

from apps.core.date_ranges import REPORT_RANGE_TOO_LONG_MESSAGE, range_exceeds_months
from apps.core.query_params import MAX_YEAR, MIN_YEAR
from apps.distribution.models import Distribution
from apps.items.models import Category, FundingSource, Location

from .inventory import RINCIAN_LAYOUTS, RINCIAN_SORTS, UNKNOWN_FUNDING

ALLOCATION_ORIGIN_FILTER = "ALLOCATION"

class InventoryReportFilterForm(forms.Form):
    start_date = forms.DateField(
        label='Tanggal Mulai',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'ims-control'})
    )
    end_date = forms.DateField(
        label='Tanggal Akhir',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'ims-control'})
    )

    def clean(self):
        cleaned_data = super().clean()
        for name in ('start_date', 'end_date'):
            value = cleaned_data.get(name)
            if value is not None and not MIN_YEAR <= value.year <= MAX_YEAR:
                self.add_error(name, f'Tahun harus antara {MIN_YEAR} dan {MAX_YEAR}.')
        start = cleaned_data.get('start_date')
        end = cleaned_data.get('end_date')

        if start and end and start > end:
            raise forms.ValidationError("Tanggal mulai tidak boleh lebih dari tanggal akhir.")
        if start and end and range_exceeds_months(start, end):
            # add_error keeps subclass checks (such as the year bounds) running.
            self.add_error(None, REPORT_RANGE_TOO_LONG_MESSAGE)

        return cleaned_data

    @classmethod
    def get_default_initial(cls):
        now = timezone.now().date()
        start_date = now.replace(day=1)
        return {
            'start_date': start_date,
            'end_date': now
        }


class RincianReportFilterForm(InventoryReportFilterForm):
    start_date = forms.DateField(
        label="Tanggal Mulai", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
    )
    end_date = forms.DateField(
        label="Tanggal Akhir", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
    )
    q = forms.CharField(
        label="Pencarian", max_length=255, required=False,
        widget=forms.SearchInput(attrs={"placeholder": "Nama, kode, batch, dokumen"}),
    )
    location = forms.ModelChoiceField(
        label="Lokasi", queryset=Location.objects.order_by("code"),
        required=False, empty_label="Semua Lokasi",
    )
    sumber_dana = forms.ChoiceField(label="Sumber Dana", required=False)
    category = forms.ModelChoiceField(
        label="Kategori", queryset=Category.objects.all(), required=False, empty_label="Semua Kategori",
    )
    layout = forms.ChoiceField(
        label="Tampilan", choices=[(key, value[0]) for key, value in RINCIAN_LAYOUTS.items()],
    )
    sort = forms.ChoiceField(
        label="Urutkan", choices=[(key, value[0]) for key, value in RINCIAN_SORTS.items()],
    )
    page_size = forms.TypedChoiceField(
        label="Baris per halaman", choices=[(size, size) for size in (25, 50, 100, 200)], coerce=int,
    )

    def __init__(self, data):
        defaults = {"layout": "operasional", "sort": "kategori", "page_size": 50}
        if "start_date" not in data and "end_date" not in data:
            today = timezone.localdate()
            defaults.update(start_date=today.replace(day=1), end_date=today)
        data = data.copy()
        for name, value in defaults.items():
            data.setdefault(name, value)
        super().__init__(data)
        self.funding_labels = {
            "": "Semua Dana",
            UNKNOWN_FUNDING: "Tanpa Sumber Dana",
            **{str(source.pk): str(source) for source in FundingSource.objects.order_by("code")},
        }
        self.fields["sumber_dana"].choices = list(self.funding_labels.items())

    def clean_q(self):
        return self.fields["q"].clean(normalize("NFC", self.cleaned_data["q"]))


class PengeluaranReportFilterForm(InventoryReportFilterForm):
    distribution_type = forms.ChoiceField(
        label='Jenis Distribusi',
        required=False,
        choices=[
            ('', 'Semua Distribusi'),
            (Distribution.DistributionType.SPECIAL_REQUEST, 'Permintaan Khusus'),
            (ALLOCATION_ORIGIN_FILTER, 'Asal Alokasi'),
            (Distribution.DistributionType.LPLPO, 'LPLPO'),
        ],
        widget=forms.HiddenInput(),
    )
    facility = forms.ModelChoiceField(
        label='Fasilitas',
        queryset=None,
        required=False,
        empty_label='Semua Fasilitas',
        widget=forms.Select(attrs={'class': 'ims-control'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.items.models import Facility
        self.fields['facility'].queryset = Facility.objects.filter(is_active=True).order_by('name')

    @classmethod
    def get_default_initial(cls):
        initial = super().get_default_initial()
        initial['distribution_type'] = ''
        return initial


class NumberingHistoryFilterForm(forms.Form):
    rule_key = forms.ChoiceField(
        label='Jenis Dokumen',
        required=False,
        choices=[('', 'Semua Dokumen')],
        widget=forms.Select(attrs={'class': 'ims-control'}),
    )
    year = forms.IntegerField(
        label='Tahun',
        min_value=1000,
        max_value=9999,
        widget=forms.NumberInput(attrs={'class': 'ims-control', 'placeholder': '2026'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.core.models import DocumentNumberRule

        self.fields['rule_key'].choices = [('', 'Semua Dokumen'), *list(
            DocumentNumberRule.objects.order_by('label', 'key').values_list('key', 'label')
        )]

    @classmethod
    def get_default_initial(cls):
        return {
            'rule_key': '',
            'year': timezone.now().year,
        }
