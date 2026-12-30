# Temuan tangkap layar: kelompok inti (core, users, items, stock, reports, mobile)

Dasar: aplikasi versi 2.5.0, komit dasar `2f66d91`, 47 layar kelompok `inti`. Dicatat saat tahap 2b; kode aplikasi tidak diubah. Semua baris adalah temuan tingkat layar; keputusan perbaikan ada pada pemilik. Lokasi kode relatif terhadap `backend/`.

## Temuan aplikasi

| No | Layar | Yang terlihat | Lokasi di kode |
| --- | --- | --- | --- |
| 1 | UI-001, UI-002 | Pesan galat masuk "Invalid username or password" berbahasa Inggris dan muncul tiga kali (kotak peringatan, di bawah kolom Nama Pengguna, di bawah kolom Kata Sandi). Akun nonaktif memakai pesan yang sama. | `templates/registration/login.html` baris 39, 51, 61; `apps/core/forms.py` baris 15-16 |
| 2 | UI-003 | Halaman akun terkunci memuat "Account locked, try again in 30 minutes." dan status "Locked" berbahasa Inggris di tengah teks Indonesia. | `templates/registration/lockout.html`; `config/settings.py` (`AXES_LOCKOUT_TEMPLATE`) |
| 3 | UI-009 | Label Pengaturan Umum berbahasa Inggris: Platform label, Facility name, Facility phone, Header title, Facility address. | `apps/core/models.py` (`SystemSettings`, tanpa `verbose_name`); `apps/core/forms.py` (`SystemSettingsForm`) |
| 4 | UI-012, UI-014 | Formulir pengguna mencampur bahasa: "Full name", "Facility", "Password", "Konfirmasi Password" bersama "Nama pengguna", "Jabatan", "Alamat email". | `apps/users/forms.py` (`UserCreateForm`, `UserUpdateForm`, `labels`) |
| 5 | UI-023, UI-024 | Label "Minimum stock" dan "Description" serta teks bantu "Designated program item [P]", "Designated essential item [E]", "Threshold for low stock alerts" berbahasa Inggris; "Barang esensial [E]" tampil sebagai kotak centang sedangkan opsi sejenis berupa saklar. | `apps/items/models.py` (`Item.help_text`, field `minimum_stock`, `description`); `apps/items/forms.py` |
| 6 | UI-026 | Auditor (hanya Lihat) melihat tombol Tambah Barang, Export XLSX, ikon ubah dan hapus. Membuka `/items/create/`, `/items/<pk>/edit/`, dan `/items/<pk>/delete/` menghasilkan 403 (diuji dengan akun Auditor contoh). Bab T-ITM-01 sebelumnya keliru menyatakan tombol ubah tidak tampil. | `templates/items/item_list.html` baris 16-20, 143-146 (tanpa pemeriksaan izin); `apps/items/views.py` (`perm_required`) |
| 7 | UI-025 | Tombol Hapus barang menonaktifkan barang tanpa memeriksa stok berjalan atau dokumen terbuka; hanya pesan sukses "Barang ... berhasil dihapus." | `apps/items/views.py` baris 251-262 (`item_delete`) |
| 8 | UI-032 | Kolom Tanggal Mutasi tampil kosong ("mm/dd/yyyy") padahal wajib. Nilai awal dirender "15-12-2026", format yang tidak valid untuk `<input type="date">`, sehingga pengguna harus memilih tanggal sendiri. | `apps/stock/models.py` baris 358 (`default=timezone.now`); `apps/stock/forms.py` baris 32-34 (`DateInput type=date`) |
| 9 | UI-030 | Tidak ada saringan tanggal (hanya pencarian dan tipe), berbeda dari rancangan bab sebelumnya. Judul bilah atas "Kartu Stok" sama dengan halaman Kartu Stok, sedangkan judul kartunya "Log Transaksi (Seluruh Mutasi)". | `apps/stock/views.py` baris 727-760 (`transaction_list`); `templates/stock/transaction_list.html` baris 2-3 |
| 10 | UI-028, UI-029, UI-032, UI-087 | Format tampilan tidak seragam: angka stok "Stok: 7450 Tablet" tanpa pemisah ribuan pada hasil pencarian Kartu Stok tetapi "7.450" di tempat lain; tanggal asli peramban `mm/dd/yyyy` pada Tanggal Mutasi dan filter laporan, `dd/mm/yyyy` pada Kartu Stok dan delegasi. | `static/js/app.js` baris 596; templat tanggal masing-masing |
| 11 | UI-034 | Sisipan berbahasa Inggris: "Report Ledger" dan "Tab aktif: Stock". | `templates/stock/puskesmas_stock.html` baris 14, 19 |
| 12 | UI-035 | Halaman admin Import Saldo Awal sebagian berbahasa Inggris: "File to import:", "Format:", "SUBMIT", "Cancel", "CONFIRM IMPORT", "Upload another file", "This importer will import the following fields"; tautan "Download Template Saldo Awal" di daftar Stocks. | `templates/admin/stock/opening_balance_csv_import.html` baris 118-120, 189-197; `templates/admin/stock/stock_changelist.html` baris 6-12 |
| 13 | UI-026, UI-087 s.d. UI-093 | Menu samping Auditor hanya memuat Laporan, tetapi tombol "Mobile" tampil dan `/mobile/` membuka daftar stok (Auditor berhak Lihat Stok), begitu pula `/stock/transactions/`. Menu dan akses tidak sejalan. | `templates/base_tailwind.html` baris 137; `apps/mobile/views.py` (`home`, `stock_list`); `templates/components/navigation/desktop_navigation.html` |
| 14 | UI-087 | Tajuk kolom "Didistribusi" terpotong menjadi "Didistrib usi" pada lebar 1920 px; tabel berada dalam wadah gulir sehingga baris di bawahnya tidak tampil tanpa menggulir. | `templates/reports/_rincian_screen_table.html`; wadah `.ims-rincian-scroll` |
| 15 | UI-088, UI-090 s.d. UI-093 | Kolom Tanggal Mulai dan Tanggal Akhir kosong secara bawaan (laporan memuat semua data), berbeda dari Persediaan (Rincian) yang memakai bulan berjalan. | `apps/reports/views.py` |
| 16 | UI-017, UI-035 | Teks "Choose File / No file chosen" berasal dari bahasa peramban, bukan templat; bahasa tampilan peramban pada mesin tangkap adalah Inggris. | peramban (bukan kode aplikasi); alat `tools/dokumen-formal/tangkap-layar.mjs` |

## Catatan alat tangkap

| No | Layar | Catatan |
| --- | --- | --- |
| A | UI-002, UI-003 | Setiap penangkapan UI-002 menambah satu kegagalan masuk. Pada basis data yang dipakai ulang (`REUSE_DB=1`) jalankan `manage.py axes_reset` sebelum penangkapan; pada basis data baru tidak perlu. |
| B | UI-003 | Keadaan terkunci dibuat oleh `seed_document_capture` (fungsi `seed_login_lockout`) untuk akun sintetis `akun.terkunci.contoh` lewat tampilan masuk sebenarnya, sehingga akun tangkap lain tetap dapat masuk. |
| C | UI-010, UI-014, UI-020, UI-022, UI-023, UI-024, UI-026, UI-027, UI-030, UI-032, UI-034, UI-089, UI-091 | Ditangkap `full_page`; menu samping tetap setinggi jendela sehingga area di bawahnya kosong pada PNG. Tabel dengan gulir dalam (UI-022, UI-026, UI-027, UI-034, UI-087) disorot lewat wadah gulirnya, bukan tabelnya. |
| D | UI-094 s.d. UI-098 | Spanduk hijau "Pasang IMS Mobile" ("Gunakan menu browser, lalu pilih instal atau tambahkan ke layar utama.") tampil di atas setiap layar mobile dan dapat ditutup; tombol **Pasang** hanya muncul bila peramban menawarkannya. Pada layar 390 px teks isian pencarian terpotong ("Cari barang, batch, dokume") dan area isi tertutup tombol aksi tetap di bawah (UI-098). |
