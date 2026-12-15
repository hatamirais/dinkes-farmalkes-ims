"""Excel export helpers for the reports module."""
from decimal import Decimal
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill, numbers
from openpyxl.utils import get_column_letter

from apps.core.decimal_validation import (
    SOURCE_PRICE_DECIMAL_PLACES,
    SOURCE_VALUE_DECIMAL_PLACES,
    sum_decimals,
)
from apps.core.xlsx_exports import escape_xlsx_formula

from .inventory import RINCIAN_COLUMNS


# Shared styles
HEADER_FONT = Font(bold=True, size=11)
HEADER_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
SD_HEADER_FILL = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
TOTAL_FILL = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")
CATEGORY_FILL = PatternFill(start_color="E2E3E5", end_color="E2E3E5", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)
CENTER_ALIGNMENT = Alignment(horizontal="center")
RIGHT_ALIGNMENT = Alignment(horizontal="right")
IDR_FORMAT = '#,##0.00'
WHOLE_QUANTITY_FORMAT = '#,##0'
TEXT_FORMAT = '@'


def _cell_value(value):
    return escape_xlsx_formula(value)


def _local_datetime_text(value):
    if value is None:
        return "-"
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    return value.strftime("%d/%m/%Y %H:%M")


def _decimal_text(value, *, decimal_places):
    decimal_value = Decimal(str(value or 0))
    label = format(decimal_value, "f")
    if "." in label:
        whole, fractional = label.split(".", 1)
        fractional = fractional[:decimal_places].rstrip("0")
        return f"{whole}.{fractional}" if fractional else whole
    return label


def _set_decimal_text(cell, value, *, decimal_places):
    cell.value = _decimal_text(value, decimal_places=decimal_places)
    cell.number_format = TEXT_FORMAT
    cell.alignment = Alignment(horizontal="right")
    return cell


def _apply_header_row(ws, row_num, values, col_widths=None):
    """Apply header styling to a row."""
    for col_idx, val in enumerate(values, 1):
        cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    if col_widths:
        for col_idx, w in enumerate(col_widths, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = w


def _apply_border(ws, row_num, col_count):
    """Apply borders to all cells in a row."""
    for col_idx in range(1, col_count + 1):
        ws.cell(row=row_num, column=col_idx).border = THIN_BORDER


def _make_response(wb, filename):
    """Return an HttpResponse streaming the workbook as .xlsx."""
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def _wo_cell(sheet, value, *, font=None, fill=None, alignment=None, border=None, number_format=None):
    """Build a styled cell for a write-only worksheet."""
    cell = WriteOnlyCell(sheet, value=value)
    if font is not None:
        cell.font = font
    if fill is not None:
        cell.fill = fill
    if alignment is not None:
        cell.alignment = alignment
    if border is not None:
        cell.border = border
    if number_format is not None:
        cell.number_format = number_format
    return cell


def _wo_decimal_text_cell(sheet, value, *, decimal_places, border=None):
    """Write-only twin of ``_set_decimal_text``: exact decimal text, right aligned."""
    return _wo_cell(
        sheet,
        _decimal_text(value, decimal_places=decimal_places),
        border=border,
        number_format=TEXT_FORMAT,
        alignment=RIGHT_ALIGNMENT,
    )


def _wo_header_row(sheet, values):
    """Append a styled header row to a write-only sheet (widths are set by the caller)."""
    sheet.append([
        _wo_cell(
            sheet,
            _cell_value(val),
            font=HEADER_FONT,
            fill=HEADER_FILL,
            alignment=HEADER_ALIGNMENT,
            border=THIN_BORDER,
        )
        for val in values
    ])


def _set_column_widths(sheet, col_widths):
    for col_idx, width in enumerate(col_widths, 1):
        sheet.column_dimensions[get_column_letter(col_idx)].width = width


def _add_inventory_criteria(workbook, start_date, end_date, criteria, row_count):
    sheet = workbook.create_sheet("Kriteria Laporan")
    _set_column_widths(sheet, [22, 60])
    _wo_header_row(sheet, ["Kriteria", "Nilai"])
    for label, value in (
        ("Tanggal Mulai", start_date.isoformat()),
        ("Tanggal Akhir", end_date.isoformat()),
        *criteria.items(),
        ("Jumlah Baris", row_count),
    ):
        sheet.append([label, _cell_value(value)])


def export_rincian_excel(report_data, start_date, end_date, *, criteria):
    """Export the Rincian (detail) report to Excel.

    Uses a write-only workbook so rows are streamed to the file as they are
    produced instead of being held as cell objects for the whole ledger.
    """
    wb = Workbook(write_only=True)
    ws = wb.create_sheet("Laporan Rincian")

    headers = ["No", *(label for _, label, _ in RINCIAN_COLUMNS)]
    col_widths = [6, 30, 10, 22, 15, 20, 14, 18, 18, 14, 14, 14, 14, 14, 14, 14]
    _set_column_widths(ws, col_widths)
    ws.merged_cells.add("A1:P1")
    ws.merged_cells.add("A2:P2")

    # Title rows
    ws.append([_wo_cell(
        ws,
        _cell_value("LAPORAN PERSEDIAAN OBAT DAN PERBEKALAN KESEHATAN (RINCIAN)"),
        font=Font(bold=True, size=14),
        alignment=CENTER_ALIGNMENT,
    )])
    ws.append([_wo_cell(
        ws,
        _cell_value(f"Periode: {start_date} s/d {end_date}"),
        font=Font(bold=True, size=11),
        alignment=CENTER_ALIGNMENT,
    )])
    ws.append([])
    _wo_header_row(ws, headers)

    row_num = 5
    current_category = None
    item_counter = 0
    row_count = 0
    category_font = Font(bold=True, size=11)

    for row in report_data:
        cat = row.get('item__kategori__name', 'Lainnya')
        if cat != current_category:
            current_category = cat
            item_counter = 0
            # Category row
            ws.merged_cells.add(f"A{row_num}:P{row_num}")
            ws.append([
                _wo_cell(
                    ws,
                    _cell_value(cat or "KATEGORI TIDAK DIKETAHUI"),
                    font=category_font,
                    fill=CATEGORY_FILL,
                    border=THIN_BORDER,
                ),
                *(_wo_cell(ws, None, border=THIN_BORDER) for _ in range(2, 17)),
            ])
            row_num += 1

        item_counter += 1
        row_count += 1
        expiry = row.get('expiry_date')
        if expiry and hasattr(expiry, 'strftime'):
            expiry = expiry.strftime("%d/%m/%Y")
        else:
            expiry = "-"

        values = [
            item_counter,
            row.get('item__nama_barang', ''),
            row.get('item__satuan__name', ''),
            row.get('location_label', row.get('location__name', '')),
            row.get('batch_lot', ''),
            row.get('source_document_number', ''),
            expiry,
            row.get('sumber_dana__name', ''),
            row.get('unit_price', 0),
            row.get('initial_stock', 0),
            row.get('received', 0),
            row.get('transfer_in', 0),
            row.get('distributed', 0),
            row.get('transfer_out', 0),
            row.get('expired', 0),
            row.get('ending_stock', 0),
        ]
        cells = []
        for col_idx, val in enumerate(values, 1):
            if col_idx == 9:
                cells.append(_wo_decimal_text_cell(
                    ws, val, decimal_places=SOURCE_PRICE_DECIMAL_PLACES, border=THIN_BORDER,
                ))
            elif col_idx >= 10:
                cells.append(_wo_cell(
                    ws, _cell_value(val), border=THIN_BORDER,
                    number_format=WHOLE_QUANTITY_FORMAT, alignment=RIGHT_ALIGNMENT,
                ))
            elif col_idx == 1:
                cells.append(_wo_cell(
                    ws, _cell_value(val), border=THIN_BORDER, alignment=CENTER_ALIGNMENT,
                ))
            else:
                cells.append(_wo_cell(ws, _cell_value(val), border=THIN_BORDER))
        ws.append(cells)
        row_num += 1

    _add_inventory_criteria(wb, start_date, end_date, criteria, row_count)
    filename = f"Laporan_Rincian_{start_date}_{end_date}.xlsx"
    return _make_response(wb, filename)


def export_rincian_analysis_excel(report_data, start_date, end_date, criteria):
    """Export a flat sheet with the filtered stock layers in screen sort order."""
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet("Data Persediaan")
    columns = (
        ("item__kode_barang", "Kode Barang", "text"),
        ("item__kategori__name", "Kategori", "text"),
        ("location__code", "Kode Lokasi", "text"),
        ("sumber_dana__code", "Kode Sumber Dana", "text"),
        *RINCIAN_COLUMNS,
    )
    headers = [label for _, label, _ in columns]
    _set_column_widths(sheet, [max(20, len(label) + 3) for label in headers])
    sheet.freeze_panes = "A2"
    _wo_header_row(sheet, headers)
    row_count = 0
    for row_count, row in enumerate(report_data, 1):
        cells = []
        for key, _, kind in columns:
            value = row[key]
            if kind == "price" and value is not None:
                cells.append(_wo_decimal_text_cell(
                    sheet, value, decimal_places=SOURCE_PRICE_DECIMAL_PLACES,
                ))
            elif kind == "quantity":
                cells.append(_wo_cell(
                    sheet, _cell_value(value), number_format=WHOLE_QUANTITY_FORMAT,
                ))
            elif kind == "date":
                cells.append(_wo_cell(sheet, _cell_value(value), number_format="yyyy-mm-dd"))
            else:
                cells.append(_wo_cell(sheet, _cell_value(value)))
        sheet.append(cells)
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{row_count + 1}"
    _add_inventory_criteria(workbook, start_date, end_date, criteria, row_count)
    return _make_response(workbook, f"Data_Persediaan_{start_date}_{end_date}.xlsx")


def export_rekap_excel(rekap_data, grand_totals, start_date, end_date):
    """Export the Rekap (summary) report to Excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Laporan Rekap"

    # Title rows
    ws.merge_cells("A1:G1")
    title_cell = ws.cell(
        row=1,
        column=1,
        value=_cell_value("LAPORAN PERSEDIAAN OBAT DAN PERBEKALAN KESEHATAN (REKAP)"),
    )
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal="center")

    ws.merge_cells("A2:G2")
    period_cell = ws.cell(
        row=2,
        column=1,
        value=_cell_value(f"Periode: {start_date} s/d {end_date}"),
    )
    period_cell.font = Font(bold=True, size=11)
    period_cell.alignment = Alignment(horizontal="center")

    # Headers
    headers = [
        "No", "Uraian", "Saldo Awal (Rp)", "Nilai Terima (Rp)",
        "Nilai Distribusi (Rp)", "Nilai ED/Rusak (Rp)", "Saldo Akhir (Rp)"
    ]
    col_widths = [6, 28, 24, 24, 24, 24, 24]
    _apply_header_row(ws, 4, headers, col_widths)

    row_num = 5
    for sd_group in rekap_data:
        # Sumber Dana subtotal header
        sd_values = [
            "",
            sd_group['sd_name'],
            sd_group['subtotal_saldo_awal'],
            sd_group['subtotal_nilai_terima'],
            sd_group['subtotal_nilai_distribusi'],
            sd_group['subtotal_nilai_ed'],
            sd_group['subtotal_saldo_akhir'],
        ]
        for col_idx, val in enumerate(sd_values, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
            cell.font = Font(bold=True)
            cell.fill = SD_HEADER_FILL
            cell.border = THIN_BORDER
            if col_idx >= 3:
                _set_decimal_text(cell, val, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)
        row_num += 1

        # Category rows
        for idx, cat in enumerate(sd_group['categories'], 1):
            cat_values = [
                idx,
                cat['kategori'],
                cat['saldo_awal'],
                cat['nilai_terima'],
                cat['nilai_distribusi'],
                cat['nilai_ed'],
                cat['saldo_akhir'],
            ]
            for col_idx, val in enumerate(cat_values, 1):
                cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
                cell.border = THIN_BORDER
                if col_idx >= 3:
                    _set_decimal_text(cell, val, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)
                elif col_idx == 1:
                    cell.alignment = Alignment(horizontal="center")
            row_num += 1

    # Grand total row
    total_values = [
        "",
        "Total",
        grand_totals.get('saldo_awal', 0),
        grand_totals.get('nilai_terima', 0),
        grand_totals.get('nilai_distribusi', 0),
        grand_totals.get('nilai_ed', 0),
        grand_totals.get('saldo_akhir', 0),
    ]
    for col_idx, val in enumerate(total_values, 1):
        cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
        cell.font = Font(bold=True)
        cell.fill = TOTAL_FILL
        cell.border = THIN_BORDER
        if col_idx >= 3:
            _set_decimal_text(cell, val, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)
        elif col_idx == 2:
            cell.alignment = Alignment(horizontal="center")

    filename = f"Laporan_Rekap_{start_date}_{end_date}.xlsx"
    return _make_response(wb, filename)


def export_numbering_history_excel(history_rows, year, rule_label):
    """Export numbering history report to Excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Riwayat Penomoran"

    ws.merge_cells("A1:L1")
    title_cell = ws.cell(
        row=1,
        column=1,
        value=_cell_value("LAPORAN RIWAYAT PENOMORAN DOKUMEN"),
    )
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal="center")

    ws.merge_cells("A2:L2")
    filter_text = f"Tahun: {year}"
    if rule_label:
        filter_text += f" | Jenis Dokumen: {rule_label}"
    period_cell = ws.cell(row=2, column=1, value=_cell_value(filter_text))
    period_cell.font = Font(bold=True, size=11)
    period_cell.alignment = Alignment(horizontal="center")

    headers = [
        "No",
        "No. Dokumen",
        "Rule",
        "Status Nomor",
        "Status Workflow",
        "Tanggal Bisnis",
        "Urutan",
        "Diterbitkan",
        "Diterbitkan Oleh",
        "Dibatalkan",
        "Dibatalkan Oleh",
        "Alasan Pembatalan",
    ]
    col_widths = [6, 24, 24, 18, 28, 26, 22, 20, 24, 20, 24, 40]
    _apply_header_row(ws, 4, headers, col_widths)

    row_num = 5
    for idx, row in enumerate(history_rows, 1):
        values = [
            idx,
            row.get("document_number", ""),
            row.get("rule_label", ""),
            row.get("issue_status", ""),
            row.get("target_status", ""),
            row.get("business_date").strftime("%d/%m/%Y") if row.get("business_date") else "-",
            row.get("sequence_value", ""),
            _local_datetime_text(row.get("issued_at")),
            row.get("issued_by", "-"),
            _local_datetime_text(row.get("voided_at")),
            row.get("voided_by", "-"),
            row.get("void_reason", "-"),
        ]
        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
            cell.border = THIN_BORDER
            if col_idx in (1, 8, 10):
                cell.alignment = Alignment(horizontal="center")
        row_num += 1

    filename = f"Riwayat_Penomoran_{year}.xlsx"
    return _make_response(wb, filename)


def _export_penerimaan_excel(report_data, start_date, end_date, title, filename_prefix,
                              headers, col_widths, row_builder):
    """Shared export logic for Penerimaan Hibah and Pengadaan reports."""
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]  # Excel sheet name max 31 chars

    col_count = len(headers)
    last_col = get_column_letter(col_count)

    # Title rows
    ws.merge_cells(f"A1:{last_col}1")
    title_cell = ws.cell(row=1, column=1, value=_cell_value(title))
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal="center")

    ws.merge_cells(f"A2:{last_col}2")
    period_cell = ws.cell(
        row=2,
        column=1,
        value=_cell_value(f"Periode: {start_date} s/d {end_date}"),
    )
    period_cell.font = Font(bold=True, size=11)
    period_cell.alignment = Alignment(horizontal="center")

    _apply_header_row(ws, 4, headers, col_widths)

    row_num = 5
    total_qty = Decimal("0")
    total_value = Decimal("0")

    for idx, row in enumerate(report_data, 1):
        values = row_builder(idx, row)
        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
            cell.border = THIN_BORDER
            # Last three cols are unit price, qty, and total value.
            if col_idx == col_count - 2:
                _set_decimal_text(cell, val, decimal_places=SOURCE_PRICE_DECIMAL_PLACES)
            elif col_idx == col_count:
                _set_decimal_text(cell, val, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)
            elif col_idx == col_count - 1:
                cell.number_format = IDR_FORMAT
                cell.alignment = Alignment(horizontal="right")
            elif col_idx == 1:
                cell.alignment = Alignment(horizontal="center")
        total_qty += Decimal(str(row.get('quantity', 0) or 0))
        total_value = sum_decimals([total_value, row.get('total_price', 0)])
        row_num += 1

    # Total row
    for col_idx in range(1, col_count + 1):
        cell = ws.cell(row=row_num, column=col_idx)
        cell.font = Font(bold=True)
        cell.fill = TOTAL_FILL
        cell.border = THIN_BORDER
    ws.cell(row=row_num, column=1, value=_cell_value("")).font = Font(bold=True)
    ws.cell(row=row_num, column=2, value=_cell_value("TOTAL")).font = Font(bold=True)
    qty_cell = ws.cell(row=row_num, column=col_count - 1, value=total_qty)
    qty_cell.number_format = IDR_FORMAT
    qty_cell.alignment = Alignment(horizontal="right")
    val_cell = ws.cell(row=row_num, column=col_count, value=total_value)
    _set_decimal_text(val_cell, total_value, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)

    filename = f"{filename_prefix}_{start_date}_{end_date}.xlsx"
    return _make_response(wb, filename)


def export_penerimaan_hibah_excel(report_data, start_date, end_date):
    """Export the Penerimaan Hibah report to Excel."""
    headers = [
        "No", "No. Dokumen", "Nama Barang", "Satuan", "Batch",
        "Kedaluwarsa", "Harga Satuan (Rp)", "Jumlah Diterima", "Total Nilai (Rp)"
    ]
    col_widths = [6, 22, 30, 10, 15, 14, 20, 16, 22]

    def row_builder(idx, row):
        expiry = row.get('expiry_date')
        if expiry and hasattr(expiry, 'strftime'):
            expiry = expiry.strftime("%d/%m/%Y")
        else:
            expiry = "-"
        return [
            idx,
            row.get('document_number', ''),
            row.get('nama_barang', ''),
            row.get('satuan', ''),
            row.get('batch_lot', ''),
            expiry,
            row.get('unit_price', 0),
            row.get('quantity', 0),
            row.get('total_price', 0),
        ]

    return _export_penerimaan_excel(
        report_data, start_date, end_date,
        "LAPORAN PENERIMAAN HIBAH PROVINSI",
        "Laporan_Penerimaan_Hibah",
        headers, col_widths, row_builder,
    )


def export_pengadaan_excel(report_data, start_date, end_date):
    """Export the Penerimaan Pengadaan report to Excel."""
    headers = [
        "No", "No. Dokumen", "No. SPJ", "Supplier", "Nama Barang", "Satuan", "Batch",
        "Kedaluwarsa", "Harga Satuan (Rp)", "Jumlah Diterima", "Total Nilai (Rp)"
    ]
    col_widths = [6, 22, 22, 24, 30, 10, 15, 14, 20, 16, 22]

    def row_builder(idx, row):
        expiry = row.get('expiry_date')
        if expiry and hasattr(expiry, 'strftime'):
            expiry = expiry.strftime("%d/%m/%Y")
        else:
            expiry = "-"
        return [
            idx,
            row.get('document_number', ''),
            row.get('contract_document_number', ''),
            row.get('supplier', ''),
            row.get('nama_barang', ''),
            row.get('satuan', ''),
            row.get('batch_lot', ''),
            expiry,
            row.get('unit_price', 0),
            row.get('quantity', 0),
            row.get('total_price', 0),
        ]

    return _export_penerimaan_excel(
        report_data, start_date, end_date,
        "LAPORAN PENERIMAAN PENGADAAN",
        "Laporan_Penerimaan_Pengadaan",
        headers, col_widths, row_builder,
    )


def export_kadaluarsa_excel(report_data, start_date, end_date):
    """Export the Kadaluarsa (expired/damaged) report to Excel."""
    headers = [
        "No", "No. Dokumen", "Nama Barang", "Satuan", "Batch",
        "Kedaluwarsa", "Sumber Dana", "Harga Satuan (Rp)",
        "Jumlah", "Total Nilai (Rp)"
    ]
    col_widths = [6, 22, 30, 10, 15, 14, 18, 20, 14, 22]

    def row_builder(idx, row):
        expiry = row.get('expiry_date')
        if expiry and hasattr(expiry, 'strftime'):
            expiry = expiry.strftime("%d/%m/%Y")
        else:
            expiry = "-"
        return [
            idx,
            row.get('document_number', ''),
            row.get('nama_barang', ''),
            row.get('satuan', ''),
            row.get('batch_lot', ''),
            expiry,
            row.get('sumber_dana', ''),
            row.get('unit_price', 0),
            row.get('quantity', 0),
            row.get('total_price', 0),
        ]

    return _export_penerimaan_excel(
        report_data, start_date, end_date,
        "LAPORAN KADALUARSA / RUSAK",
        "Laporan_Kadaluarsa",
        headers, col_widths, row_builder,
    )


def export_pengeluaran_excel(
    report_data,
    start_date,
    end_date,
    facility_name='Semua Fasilitas',
    distribution_type_label='Semua Distribusi',
):
    """Export the Pengeluaran (distribution) report to Excel."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Laporan Pengeluaran"

    headers = [
        "No", "No. Dokumen", "Fasilitas", "Nama Barang", "Satuan", "Batch",
        "Kedaluwarsa", "Sumber Dana", "Harga Satuan (Rp)", "Jumlah", "Total Nilai (Rp)",
        "Tanggal Acuan",
    ]
    col_widths = [6, 22, 24, 30, 10, 15, 14, 18, 20, 14, 22, 16]
    col_count = len(headers)
    unit_price_col, quantity_col, total_value_col = 9, 10, 11
    last_col = get_column_letter(col_count)

    # Title rows
    ws.merge_cells(f"A1:{last_col}1")
    title_cell = ws.cell(
        row=1,
        column=1,
        value=_cell_value("LAPORAN PENGELUARAN / DISTRIBUSI"),
    )
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(horizontal="center")

    ws.merge_cells(f"A2:{last_col}2")
    period_cell = ws.cell(
        row=2,
        column=1,
        value=_cell_value(
            f"Periode: {start_date} s/d {end_date} | "
            f"Fasilitas: {facility_name} | Jenis Distribusi: {distribution_type_label}"
        ),
    )
    period_cell.font = Font(bold=True, size=11)
    period_cell.alignment = Alignment(horizontal="center")

    _apply_header_row(ws, 4, headers, col_widths)

    row_num = 5
    total_qty = 0
    total_value = 0

    for idx, row in enumerate(report_data, 1):
        expiry = row.get('expiry_date')
        if expiry and hasattr(expiry, 'strftime'):
            expiry = expiry.strftime("%d/%m/%Y")
        else:
            expiry = "-"
        report_date = row.get('report_date')
        values = [
            idx,
            row.get('document_number', ''),
            row.get('facility_name', ''),
            row.get('nama_barang', ''),
            row.get('satuan', ''),
            row.get('batch_lot', ''),
            expiry,
            row.get('sumber_dana', ''),
            row.get('unit_price', 0),
            row.get('quantity', 0),
            row.get('total_price', 0),
            report_date.strftime("%d/%m/%Y") if report_date else "-",
        ]
        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row_num, column=col_idx, value=_cell_value(val))
            cell.border = THIN_BORDER
            if col_idx == unit_price_col:
                _set_decimal_text(cell, val, decimal_places=SOURCE_PRICE_DECIMAL_PLACES)
            elif col_idx == total_value_col:
                _set_decimal_text(cell, val, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)
            elif col_idx == quantity_col:
                cell.number_format = IDR_FORMAT
                cell.alignment = Alignment(horizontal="right")
            elif col_idx == 1:
                cell.alignment = Alignment(horizontal="center")
        total_qty += Decimal(str(row.get('quantity', 0) or 0))
        total_value = sum_decimals([total_value, row.get('total_price', 0)])
        row_num += 1

    # Total row
    for col_idx in range(1, col_count + 1):
        cell = ws.cell(row=row_num, column=col_idx)
        cell.font = Font(bold=True)
        cell.fill = TOTAL_FILL
        cell.border = THIN_BORDER
    ws.cell(row=row_num, column=2, value=_cell_value("TOTAL")).font = Font(bold=True)
    qty_cell = ws.cell(row=row_num, column=quantity_col, value=total_qty)
    qty_cell.number_format = IDR_FORMAT
    qty_cell.alignment = Alignment(horizontal="right")
    val_cell = ws.cell(row=row_num, column=total_value_col, value=total_value)
    _set_decimal_text(val_cell, total_value, decimal_places=SOURCE_VALUE_DECIMAL_PLACES)

    safe_distribution_type = distribution_type_label.replace(' ', '_').replace('/', '_')
    filename = f"Laporan_Pengeluaran_{safe_distribution_type}_{start_date}_{end_date}.xlsx"
    return _make_response(wb, filename)
