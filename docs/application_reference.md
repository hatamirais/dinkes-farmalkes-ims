# Referensi Fungsional Aplikasi

Rincian kapabilitas, modul, workflow, penomoran, dan keamanan yang dipindahkan dari README utama saat penataan dokumentasi. Pemindahan ini mempertahankan deskripsi yang ada; bukan audit ulang seluruh perilaku aplikasi.

Gunakan [SYSTEM_MODEL.md](../SYSTEM_MODEL.md) untuk kontrak teknis skema, route, izin, dan checkpoint stok; kode tetap menjadi sumber kebenaran. Setup dan tooling ada di [panduan developer](developer_guide.md), format import di [panduan CSV](../backend/seed/README.md).

## Gambaran Singkat

Import pengguna tersedia di **Manajemen Pengguna → Import CSV** (`/users/import/`),
dengan izin tambah pengguna. Unduh template dari halaman tersebut, isi password
awal tiap pengguna, validasi pratinjau, lalu konfirmasi. Import hanya membuat akun
baru dengan akses bawaan jabatan; satu baris tidak valid membatalkan seluruh file.
Maksimal 25 pengguna / 1 MiB; perubahan password saat login pertama tidak wajib.
Lihat [format dan aturan CSV](../backend/seed/README.md#user-creation-csv-main-application).
Deployment memerlukan `python manage.py migrate` dan penjadwalan
`python manage.py cleanup_user_imports` setiap 15 menit untuk menghapus pratinjau
kedaluwarsa beserta hash password-nya.

Solusi ini membantu proses inventaris berjalan lebih konsisten melalui alur dokumen yang terstruktur, kontrol akses berbasis peran, dan jejak mutasi stok yang tidak dapat diubah. Platform ini relevan untuk operasional gudang kesehatan yang membutuhkan akurasi batch, keterlacakan sumber dana, dan disiplin administrasi.

## Teknologi Inti

| Lapisan | Teknologi |
| --- | --- |
| Bahasa | Python 3.13+ |
| Framework | Django 6.1.4 |
| Database | PostgreSQL 16 |
| Cache/Broker | Redis when configured; LocMemCache fallback |
| Antarmuka | Django Templates + Tailwind CSS; Bootstrap JavaScript untuk interaksi desktop, Bootstrap Icons, Flatpickr 4.6.13 untuk delegasi; Django Admin memakai CSS native |
| Static Files | WhiteNoise serving collected static assets |
| Form | Bound fields Django + renderer proyek `tailwind_field` / `tailwind_widget` |
| Import Data | django-import-export |
| Keamanan & Audit | django-axes + django-ratelimit + django-auditlog |

## Kapabilitas Utama

- Pengelolaan master barang dan data referensi seperti satuan, kategori, program, terapi obat, sumber dana, lokasi, supplier, dan fasilitas. Barang dapat ditandai sebagai program item `[P]` atau esensial `[E]`, dapat dipetakan ke satu atau lebih kelompok terapi obat untuk kebutuhan pelaporan, dan kini juga menyimpan penanda apakah batch stoknya wajib memiliki tanggal kedaluwarsa.
- Pencatatan stok per batch dengan pendekatan FEFO untuk batch bertanggal kedaluwarsa, sambil tetap mendukung batch tanpa kedaluwarsa yang disimpan sebagai `NULL` dan ditaruh setelah batch bertanggal pada pemilihan stok.
- Alur kerja end-to-end untuk penerimaan, distribusi, recall, barang kedaluwarsa, transfer stok, dan stock opname.
- Tipe penerimaan memakai lookup `ReceivingTypeOption` untuk tipe sistem (`Pengadaan`, `Hibah`) dan tipe kustom, termasuk quick-create dari form penerimaan.
- Pelaporan LPLPO bulanan dan pengajuan permintaan barang secara ad-hoc dari Puskesmas, dengan pembuatan dokumen yang terkunci berurutan dari Januari pada tahun server aktif. Januari diperlakukan sebagai bootstrap tahunan: `stock_awal` tetap diisi manual, sedangkan `penerimaan` dan `harga_satuan` dapat diusulkan dari konfirmasi penerimaan Puskesmas Januari yang sudah `CONFIRMED` memakai total kuantitas dan rata-rata tertimbang harga per item, namun tetap editable oleh operator. Bulan berikutnya membawa carry-over `sisa stok` bulan sebelumnya ke `stock_awal` termasuk bila bernilai negatif, mengisi `penerimaan` dari konfirmasi penerimaan Puskesmas bulan berjalan, dan mengisi `harga_satuan` dari rata-rata tertimbang harga konfirmasi penerimaan bulan berjalan lalu fallback ke harga bulan sebelumnya bila tidak ada penerimaan baru.
- Log `Transaction` yang imutabel untuk seluruh pergerakan stok, sehingga histori tetap terjaga.
- Pengendalian akses melalui kombinasi permission Django dan `ModuleAccess` per pengguna.
- Delegasi wewenang Plh. Kepala Instalasi yang spesifik per modul melalui menu `Administrasi > Delegasi Wewenang`, dengan pilihan periode tertentu atau `Berlaku sampai dicabut`. Delegasi tidak mengubah role pengguna, tidak membuka konfigurasi/Admin Panel, tetap tunduk pada isolasi fasilitas/objek, dan setiap pemakaian wewenang menyimpan snapshot audit aktor yang sebenarnya. Akun `ADMIN_UMUM`/`GUDANG` dapat diberi fasilitas opsional untuk delegasi Puskesmas/LPLPO, sedangkan role `PUSKESMAS` tetap tidak dapat dipilih sebagai delegat. Dokumen workflow yang sudah memiliki riwayat penggunaan delegasi tidak dapat dihapus permanen. Distribusi turunan Allocation menampilkan identitas Plh. dari exercise approval induk, dan delegasi Stock Opname dapat mencapai checkpoint penyelesaian berselisih tanpa menaikkan scope permanen pengguna.
- Jejak audit perubahan objek penting melalui `django-auditlog`, dengan webview awal tersedia di Django Admin `/admin/` untuk pengguna staff/admin yang berwenang.
- Surface mobile/PWA tersedia di `/mobile/` untuk cek stok serta antrean persetujuan Distribusi dan Kedaluwarsa bagi Kepala/Admin. Link desktop dan pintasan PWA mengarah ke `/mobile/`: pengguna dengan akses stok masuk ke stok, pengguna approval-only masuk ke antrean, dan pengguna tanpa keduanya menerima 403. Surface ini memakai sesi login, CSRF, role gate, dan module scope yang sama dengan aplikasi utama; tindakan persetujuan tetap online-only.
- Compose lokal mengikat Redis ke `127.0.0.1:6379` agar cache dapat dipakai dari host development tanpa membuka Redis unauthenticated ke jaringan LAN. Untuk deployment, gunakan Redis pada private network dan/atau aktifkan autentikasi lalu isi kredensialnya di `REDIS_URL`.
- Dukungan import CSV dari Django Admin, termasuk endpoint khusus `Saldo Awal` di Stock Admin untuk bootstrap stok awal dengan tahap pratinjau/konfirmasi sebelum menulis `Transaction(IN, reference_type=INITIAL_IMPORT)`, serta endpoint penerimaan barang yang mengelompokkan baris per `import_group`. Pratinjau Saldo Awal disimpan sebagai berkas privat (terikat pengunggah, kedaluwarsa 30 menit, dibersihkan oleh `cleanup_import_previews`), dan import penerimaan Admin legacy memakai validasi yang sama dengan import aplikasi (master data aktif, tanggal tidak di masa depan, grup belum diposting) tanpa pratinjau atau catatan batch. Setelah satu grup lolos validasi, sistem menerbitkan nomor Receiving resmi dan langsung membentuk stok serta `Transaction(IN)` dalam transaksi yang sama. Baris import penerimaan dapat membawa override sumber dana per item; layer sumber dana/dokumen yang benar-benar diposting disimpan pada `ReceivingItem` agar koreksi/batal penerimaan membalik stok dari layer aktual tersebut. Reimport Saldo Awal tetap memakai `document_number` karena nomor saldo awal adalah identitas source layer-nya sendiri. Stok disimpan sebagai layer `item + lokasi + batch + sumber dana + source_document_number` agar harga dari dokumen berbeda tidak dirata-ratakan. Harga satuan layer Saldo Awal disimpan hingga 15 angka desimal di stok dan ledger. Distribusi dan inventaris Puskesmas mempertahankan harga layer tersebut sehingga nilai `quantity * unit_price` dapat direkonsiliasi dengan data sumber; halaman web dapat membulatkan tampilan, sementara ekspor laporan mempertahankan presisi tersimpan. Kolom `expiry_date` pada import penerimaan dan saldo awal kini opsional hanya untuk barang yang ditandai tidak memerlukan kedaluwarsa; untuk barang lain kolom tersebut tetap wajib.
- Super Admin dan Kepala Instalasi dengan scope persetujuan modul dapat mengimpor transaksi melalui **Import Penerimaan** dan **Import Distribusi**. Unduh template, isi nomor dokumen asli, unggah, lalu konfirmasi pratinjau. Detail menyimpan sumber dokumen, petugas, dan alasan import. Stok diposting pada tanggal konfirmasi dan tanggal pada dokumen asli tetap tercatat. Pilih transaksi yang belum tercakup dalam saldo stok IMS. [Panduan CSV](../backend/seed/README.md#warehouse-movement-imports)
- **Import Distribusi** tersedia di Riwayat Pengeluaran dan Permintaan Khusus, termasuk bagi Plh. Kepala Instalasi dengan delegasi Distribusi aktif. Riwayat Pengeluaran menampilkan dokumen yang paling baru dibuat di atas, menampilkan nomor SBBK asli, dan dapat difilter berdasarkan tanggal distribusi. Kolom **Tanggal Acuan** di Laporan Pengeluaran dan Excel memakai tanggal distribusi untuk dokumen impor dan tanggal permintaan untuk dokumen lainnya.

## Modul Saat Ini

### Modul aktif

- `items`: CRUD master barang dan lookup, kode internal `kode_barang`, barcode opsional untuk kesiapan pemindaian, filter daftar termasuk atribut esensial `[E]`, export XLSX daftar barang terfilter untuk kebutuhan operasional, endpoint AJAX untuk pembuatan referensi cepat, serta pengelompokan multi-nilai `Terapi Obat` untuk pelaporan.
- `stock`: daftar stok, daftar transaksi, kartu stok, pencarian stok per lokasi, alur transfer stok antar lokasi, import admin-only `Saldo Awal`, serta halaman baca-saja `Stok Puskesmas` untuk membantu Instalasi Farmasi memantau snapshot stok per Puskesmas dari LPLPO terakhir yang disesuaikan dengan konfirmasi penerimaan terkonfirmasi dan pemakaian rinci setelahnya. Ringkasan dan tabel stok kini membedakan `stok fisik`, `reserved`, dan `stok tersedia` agar komitmen outbound tidak tertukar dengan saldo fisik.
  Pada halaman **Stok Barang**, terapkan filter lalu pilih **Unduh CSV** untuk mengunduh seluruh baris yang cocok dari semua halaman. Setiap kombinasi batch dan dokumen sumber tetap terpisah sesuai tabel. CSV menyimpan kuantitas dengan presisi penuh dan mengosongkan tanggal untuk barang tanpa kedaluwarsa. Jika tidak ada hasil, CSV berisi baris judul kolom saja.
- `mobile`: surface PWA server-rendered untuk penggunaan layar kecil. Menyediakan pencarian stok berbasis barang, detail batch/lokasi, serta tab `Persetujuan` bagi Kepala/Admin dengan scope `APPROVE` untuk meninjau dan menyetujui/menolak distribusi atau memverifikasi barang kedaluwarsa. Persetujuan distribusi mereservasi stok, sedangkan verifikasi kedaluwarsa langsung memotong stok dan membuat `Transaction(OUT)`; final distribusi dan disposal fisik tetap dilakukan petugas/Gudang.
- `receiving`: alur penerimaan reguler dan rencana penerimaan, endpoint admin untuk import CSV penerimaan beserta template CSV-nya, quick-create referensi dari form, tipe penerimaan kustom, serta lampiran dokumen yang disimpan di private storage dan diunduh lewat route terautentikasi pada detail penerimaan. Untuk pengadaan baru, rencana penerimaan procurement hanya dibuat otomatis dari kontrak SPJ yang disetujui; route create rencana manual diarahkan ke form SPJ, sedangkan dokumen `Receiving(is_planned=True, contract IS NULL)` lama tetap berjalan sebagai scope kompatibilitas untuk penyelesaian.
- `procurement`: sumber kebenaran internal untuk pengadaan dan dokumen amandemennya. Nomor internal IMS diterbitkan saat submit, sedangkan satu `Nomor Dokumen Eksternal` opsional dapat dicatat dari aplikasi lain sebagai referensi dan dapat dicari dari daftar pengadaan. Nomor amandemen memakai rule umum tanpa token parent, dengan default `SPJ/{year}/{month}/{seq}` dan counter bulanan bersama. Form tidak menerima override nomor internal. Form pengadaan juga mendukung quick-create supplier dan sumber dana tanpa meninggalkan halaman create/edit. Approval kontrak atau amandemen oleh Kepala/Admin akan menyinkronkan tepat satu rencana penerimaan procurement terbuka tanpa memutasi stok sampai barang benar-benar diterima; pengadaan dapat dibatalkan secara soft-cancel sebelum realisasi penerimaan, dan role `GUDANG` dapat membuat/mengajukan/membatalkan dokumen tetapi tidak dapat menyetujui SPJ atau amandemen.
- `distribution`: alur persiapan, pengajuan, verifikasi, hingga distribusi dengan penugasan petugas per dokumen. Distribusi reguler dan permintaan khusus kini menempatkan kontrol tahap persiapan pada petugas yang ditugaskan, sementara approver memverifikasi dokumen yang sudah diajukan sebelum distribusi. Verifikasi menjadi titik reservasi stok: batch yang dipilih dibooking pada `Stock.reserved`, perubahan mundur atau pembatalan melepas booking tersebut untuk distribusi standalone, dan distribusi akhir oleh petugas yang ditugaskan mengurangi stok fisik sekaligus membersihkan reservasinya. Child distribution hasil Allocation tetap dikelola dari alokasi induk dan tidak memakai reset/step-back generik di modul distribusi. Reset, step-back, delete, dan distribusi akhir untuk dokumen standalone mengikuti rule otorisasi object-level yang sama dengan edit/persiapan/pengajuan: petugas yang ditugaskan berwenang, dan approver menjadi fallback hanya bila belum ada penugasan petugas. Permintaan khusus kini juga menampilkan kolom stok tersedia eksplisit per item. Distribusi draft yang dihasilkan dari LPLPO mengunci baris item serta kuantitas diminta/disetujui pada layar edit agar tahap tersebut dipakai khusus untuk pemilihan batch, catatan, dan petugas, dan dapat dibatalkan oleh petugas yang ditugaskan atau fallback approver dengan scope LPLPO `OPERATE` untuk mengembalikan LPLPO induk ke Puskesmas sebelum distribusi selesai. Untuk kebutuhan rollout atau catch-up tengah tahun, Instalasi Farmasi juga dapat membuat distribusi LPLPO manual dari modul distribusi tanpa harus menunggu backfill dokumen LPLPO bulanan; distribusi manual ini tetap masuk bucket nomor dan laporan LPLPO, tetapi tidak terhubung ke dokumen LPLPO sumber.
- `allocation`: perencanaan dan orkestrasi pra-distribusi. Lifecycle `DRAFT -> SUBMITTED -> APPROVED` membuat satu child `Distribution(type=SPECIAL_REQUEST, allocation_id=<parent>)` per fasilitas pada saat approval, menerbitkan nomor dari urutan Permintaan Khusus yang sama dengan dokumen standalone, sekaligus membooking stok batch. Child tampil pada laporan Permintaan Khusus umum dan laporan asal Alokasi, tetapi tetap dikelola dari induknya. Allocation yang sudah disetujui dapat dikembalikan ke Submitted oleh approver, yang melepas reservasi, menandai nomor child sebagai VOID, lalu menghapus child agar approval dapat diulang. Pengurangan stok fisik ditangguhkan ke konfirmasi pengiriman per distribusi.
- `recall`: alur retur ke supplier dari draft sampai selesai.
- `expired`: alur penanganan barang kedaluwarsa dari draft sampai disposal, termasuk halaman alert kedaluwarsa.
- `stock_opname`: proses hitung fisik dan cetak laporan selisih. Dokumen hanya dapat diselesaikan setelah seluruh baris snapshot dihitung, sistem menyimpan petugas penyelesai beserta waktu penyelesaiannya, membekukan `Stok Update` pada setiap baris saat selesai, dan setiap baris hasil snapshot memiliki cap waktu `created_at` / `updated_at`.
- `puskesmas`: pengajuan permintaan barang ad-hoc dari unit Puskesmas, konfirmasi penerimaan barang yang benar-benar diterima dari Instalasi Farmasi, master subunit layanan per fasilitas, input pemakaian rinci bulanan per ruang tindakan / Puskesmas pembantu, dan halaman cek stok mandiri berbasis LPLPO. Seluruh surface operasional modul ini sekarang mewajibkan `facility` pada akun untuk semua non-superuser dan selalu membatasi akses objek ke fasilitas akun tersebut. Halaman cek stok mandiri hanya untuk operator Puskesmas dan membandingkan stok digital `stock_keseluruhan` dengan stok fisik `stock_gudang_puskesmas` dari LPLPO terbaru yang tidak ditolak, tanpa memutasi stok. Konfirmasi penerimaan menjadi sumber kebenaran `penerimaan` LPLPO, sementara pemakaian rinci menjadi sumber kebenaran `pemakaian` LPLPO. Dokumen linked receipt confirmation baru memakai checklist tetap per baris `DistributionItem`: operator dapat `Simpan Draft` saat barang belum lengkap dan status draft diberi label jelas pada daftar/detail, sedangkan `Simpan Konfirmasi` hanya berhasil bila semua baris distribusi sudah dicentang sesuai fisik. Hanya dokumen berstatus `CONFIRMED` yang ikut mengisi LPLPO. Dokumen konfirmasi lama hasil migrasi tetap dapat diedit tanpa tautan `distribution` / `distribution_item`, tetapi dokumen baru tetap wajib memakai tautan distribusi.
- `lplpo`: pelaporan pemakaian dan permintaan rutin bulanan dari Puskesmas, termasuk pelacakan `harga_satuan` per baris untuk valuasi aset pada rekap persediaan. Untuk Februari dan seterusnya, autofill `penerimaan` dan `harga_satuan` kini bersumber dari konfirmasi penerimaan Puskesmas bulan berjalan, bukan dari `Distribution`. Saat operator membuka atau menyimpan ulang dokumen `DRAFT` / `REJECTED_PUSKESMAS`, sistem juga me-refresh nilai sumber bulan yang sama dari konfirmasi penerimaan terkonfirmasi dan pemakaian rinci yang sudah ada agar draft lama tidak tertinggal dari data operasional terbaru. Dokumen `DRAFT` / `REJECTED_PUSKESMAS` kini juga mendukung alur input offline berbasis XLSX: operator tetap membuat LPLPO bulanan melalui flow situs biasa, lalu dapat mengekspor workbook dokumen tersebut, mengisi kolom editable secara offline, dan mengimpornya kembali ke dokumen yang sama.
  Super Admin tetap dapat mengelola LPLPO lintas fasilitas. Untuk non-superuser, stage Puskesmas (`DRAFT`, `REJECTED_PUSKESMAS`, edit, submit, delete, XLSX import/export, dan helper prefill) tetap terkunci ke fasilitas akun sendiri. Stage proses Instalasi Farmasi bersifat lintas fasilitas secara terbatas: `GUDANG` memverifikasi/menolak dokumen `SUBMITTED` dan meninjau dokumen `PIC_VERIFIED` / `REJECTED_PIC`, sedangkan `KEPALA` hanya memakai akses lintas fasilitas pada jalur kompatibilitas legacy `REVIEWED/finalize` serta visibilitas historis `APPROVED` / `CLOSED`. Selama delegasi LPLPO aktif, `GUDANG` yang terhubung ke fasilitas juga melihat dokumen legacy `REVIEWED` milik fasilitasnya sendiri tanpa membuka data `REVIEWED` fasilitas lain. Pengguna dengan role tepat `ADMIN` (bukan `ADMIN_UMUM`) dapat menolak LPLPO aktif yang belum memiliki distribusi kembali ke Puskesmas, termasuk dari tahap `PIC_VERIFIED`.
- Laporan Puskesmas (`Riwayat Penerimaan`, `Riwayat Pemakaian`, `Rincian Persediaan`, dan `Rekap Persediaan`) memakai scope modul khusus `puskesmas_reports` (minimal VIEW), dengan default VIEW untuk operator dan NONE untuk staf. Operator hanya membaca Puskesmas aktif miliknya. Staf internal yang diberi scope tersebut dan izin Django `users.select_puskesmas_report_facility` dapat memilih fasilitas; agregasi semua fasilitas juga memerlukan `users.aggregate_puskesmas_reports`. Superuser tetap memiliki seluruh cakupan. Izin Reports umum tidak memberi akses laporan ini. `Riwayat Penerimaan` menampilkan histori konfirmasi penerimaan Puskesmas berstatus `CONFIRMED` (draft tidak ditampilkan), bukan histori dispatch distribusi dari Instalasi Farmasi. `Rincian Persediaan` menghitung stok dari LPLPO terakhir yang dapat dipakai dalam periode terpilih, ditambah konfirmasi penerimaan `CONFIRMED` setelah bulan baseline, lalu dikurangi pemakaian rinci setelah bulan baseline.
- `users`: manajemen pengguna, pengaturan cakupan akses modul, serta delegasi wewenang sementara pada `/users/acting-authority/` untuk `ADMIN`/`KEPALA`. Form delegasi memakai pemilih tanggal/waktu lokal berbahasa Indonesia dengan tampilan 24 jam yang konsisten, sementara nilai yang dikirim tetap dalam format HTML/Django `YYYY-MM-DDTHH:mm`.

- `core`: dashboard, middleware akses panel admin, pengaturan sistem (branding, header dokumen, nama fasilitas, serta rule penomoran seluruh dokumen non-Puskesmas) yang hanya dapat diakses oleh `ADMIN` dan `KEPALA`, ledger penerbitan/VOID nomor resmi, dan handler error terpusat untuk `400/403/404/500` plus halaman maintenance `503`. Role `AUDITOR` tetap memakai scope baca modul untuk akses halaman, tetapi navigasi sidebar difokuskan ke grup `Laporan` dan dashboard menyembunyikan komponen drill-through yang langsung membuka menu operasional.
- **Persediaan Instalasi Farmasi** menampilkan kuantitas per lapisan stok di **Rincian** (`/reports/`) dan nilai per kategori serta sumber dana di **Rekap** (`/reports/rekap/`). Pengiriman hasil Alokasi masuk ke kolom distribusi saat konfirmasi pengiriman memotong stok. Barang atau sumber dana yang berbeda tetap dihitung terpisah meski namanya sama. Halaman, cetak, dan Excel memakai hasil perhitungan yang sama. Rincian menampilkan kuantitas sebagai bilangan bulat pada halaman, cetak, dan Excel. Perhitungan dan nilai sel Excel tetap menggunakan kuantitas dengan presisi aslinya.
  Baris filter utama Rincian berisi periode, sumber dana, dan kategori. Buka **Filter Lanjutan** untuk memilih lokasi atau mencari berdasarkan nama atau kode barang, batch, dan dokumen sumber. Ringkasan di atas tabel menunjukkan kriteria yang telah diterapkan dan jumlah hasil. Pilih **Mutasi Stok** untuk saldo, pergerakan, dan identitas ringkas per lapisan, **Audit Batch** untuk rincian sumber, atau **Semua Kolom**. Pengaturan tampilan, urutan, dan jumlah baris menggunakan hasil filter yang sedang ditampilkan. Gulir di dalam tabel untuk memeriksa data. Kepala tabel dan nama barang tetap terlihat, sementara navigasi halaman berada di bawah area gulir.
  Dari **Ekspor Excel**, pilih **Format Laporan** untuk susunan per kategori atau **Data Analisis** untuk satu baris per lapisan stok dengan kode identitas dan urutan tabel. Kedua unduhan menyertakan sheet **Kriteria Laporan**. **Cetak Laporan** membuka tampilan lengkap dengan kop, ruang tanda tangan Kepala Instalasi Farmasi, dan blok **Dicetak oleh** yang memuat nama dan NIP dari akun yang membuka pratinjau. Cetak dan kedua unduhan mencakup semua baris yang cocok dengan filter. Klik nama sumber dana atau kategori pada Rekap untuk membuka Rincian Audit Batch pada periode yang sama.
- `reports` juga menyediakan laporan `penerimaan hibah`, `pengadaan`, `kadaluarsa`, dan `pengeluaran`. Laporan persediaan mengklasifikasikan `INITIAL_IMPORT` berdasarkan tanggal efektif Saldo Awal. Impor efektif pada atau sebelum awal periode masuk saldo awal, sedangkan impor efektif setelah awal hingga akhir periode masuk penerimaan. Tahun berikutnya membawa saldo akhir ledger tanpa re-import. Riwayat penomoran membaca ledger resmi termasuk nomor VOID. Laporan `pengeluaran` tersedia sebagai ringkasan gabungan di `/reports/pengeluaran/`, sedangkan riwayat distribusi menyediakan endpoint khusus di `/distribution/report/`, `/distribution/report/special-requests/`, `/distribution/report/allocation/`, dan `/distribution/report/lplpo/`.

- **Riwayat Penomoran** menampilkan 50 nomor per halaman, termasuk nomor VOID. Tautan halaman mempertahankan jenis dokumen dan tahun yang dipilih. **Cetak** membuka tab baru dengan semua nomor yang cocok dengan filter yang sudah diterapkan, dan **Export Excel** mengunduh semua hasil jika ada nomor yang cocok.

## Ringkasan Workflow

Notifikasi aktivitas LPLPO hanya menghitung dokumen yang dapat dibuka melalui antrean dan detail serta dapat diproses sesuai wewenang pengguna. Kepala menerima notifikasi tahap legacy `REVIEWED`, bukan pengajuan baru yang diproses PIC. Notifikasi legacy untuk delegat mengikuti fasilitas sendiri dan delegasi yang masih aktif; dokumen historis `APPROVED` / `CLOSED` tidak dihitung sebagai aktivitas tertunda.

Notifikasi `Saldo Awal Puskesmas` menghitung pengajuan menunggu verifikasi dari Puskesmas aktif untuk superuser atau petugas GUDANG dengan akses modul LPLPO OPERATE atau lebih tinggi. Pengajuan yang disiapkan sendiri tidak dihitung. Tautan membuka antrean pengajuan yang dapat diperiksa; Kepala tidak mendapat kewenangan pemeriksaan saldo awal hanya dari jabatannya.

Menu Saldo Awal Puskesmas berada di kelompok Administrasi pada sidebar desktop, termasuk untuk operator Puskesmas. Kelompok ini juga ditampilkan bila saldo awal merupakan satu-satunya menu administrasi yang diizinkan.

Kepala dengan akses modul LPLPO VIEW atau lebih tinggi dapat membuka menu Saldo Awal Puskesmas untuk membaca pengajuan berstatus Menunggu verifikasi, Ditolak, dan Diposting di seluruh Puskesmas aktif. Pratinjau pribadi dan pengajuan Dibatalkan tidak ditampilkan. Akses pengawasan ini tidak mengizinkan unggah, unduh template, pengajuan, pembatalan, penolakan, atau posting, dan tetap bersifat baca saja. Lonceng Kepala menampilkan informasi Saldo Awal Menunggu Verifikasi untuk pengajuan SUBMITTED dari Puskesmas aktif; tautannya membuka daftar baca saja dan hilang dari hitungan setelah pengajuan ditolak atau diposting.

Setelah penolakan LPLPO berhasil, pengguna kembali ke detail bila masih berhak membacanya pada status baru; jika tidak, pengguna kembali ke daftar LPLPO dengan pesan berhasil. Penolakan tidak membuka akses lintas fasilitas pada tahap perbaikan Puskesmas.

- Receiving terencana manual legacy: `DRAFT -> SUBMITTED -> APPROVED -> PARTIAL/RECEIVED -> CLOSED`; receiving plan procurement baru mengikuti approval kontrak/amandemen SPJ lalu dieksekusi pada status `APPROVED -> PARTIAL/RECEIVED -> CLOSED` tanpa approval receiving terpisah, dan penutupan sisa untuk dokumen SPJ dilakukan melalui amandemen pengadaan.
- Receiving reguler, tipe kustom, atau hasil import: umumnya tercatat sebagai `VERIFIED` setelah posting.
- Procurement contract: `DRAFT -> SUBMITTED -> APPROVED -> CLOSED`, dengan soft-cancel `DRAFT/SUBMITTED/APPROVED -> CANCELLED` hanya sebelum rencana penerimaan tertaut masuk `PARTIAL` / `RECEIVED` / `CLOSED` atau memiliki realisasi penerimaan; amendment: `DRAFT -> SUBMITTED -> APPROVED`. Approval Kepala/Admin hanya menyinkronkan rencana penerimaan procurement, tidak memutasi stok; role `GUDANG` tidak menjalankan checkpoint approval.
- Distribution: `DRAFT/REJECTED -> PREPARED -> SUBMITTED -> VERIFIED -> DISTRIBUTED`. Verifikasi oleh Kepala/Admin dengan module scope `APPROVE` membooking stok pada batch terpilih, reset/step-back/delete/reversal melepas booking tersebut untuk distribusi standalone, dan distribusi akhir mengurangi stok fisik sekaligus mengosongkan reservasi. Distribution hasil approval Allocation langsung dibuat pada status `VERIFIED` dengan stok batch terkait sudah dibooking dan hanya boleh dibatalkan lewat step-back Allocation induk.
- Allocation: `DRAFT -> SUBMITTED -> APPROVED -> PARTIALLY_FULFILLED -> FULFILLED`, dapat berakhir `REJECTED`. Child distributions otomatis dibuat saat approval dan dihapus saat step-back ke SUBMITTED.
- Recall: `DRAFT -> SUBMITTED -> VERIFIED -> COMPLETED`
- Expired: `DRAFT -> SUBMITTED -> VERIFIED -> DISPOSED`. Kepala/Admin verifies and posts the stock-out; Gudang/Kepala/Admin may mark verified documents as disposed/finalized.
- Tombol **Kembali ke Terverifikasi** pada Recall `COMPLETED` dan Expired `DISPOSED` mengikuti pemeriksaan yang sama dengan saat tindakan dikirim. Pengguna memerlukan izin mengubah dokumen dan scope `APPROVE` atau delegasi approval aktif pada modul terkait. Superuser dapat menjalankan tindakan ini.
- Stock transfer: `DRAFT -> COMPLETED`
- Stock opname: `DRAFT -> IN_PROGRESS -> COMPLETED`. Status `COMPLETED` hanya diberikan setelah seluruh baris snapshot sudah memiliki `actual_quantity`, lalu sistem merekam `completed_by`, `completed_at`, dan kuantitas stok update saat penyelesaian agar laporan selesai tidak berubah oleh mutasi stok setelahnya.
- Distribution: `DRAFT/REJECTED -> PREPARED -> SUBMITTED -> VERIFIED -> DISTRIBUTED`. Petugas yang ditugaskan menyiapkan dokumen, approver memverifikasi, lalu petugas yang ditugaskan menjalankan distribusi akhir; approver menjadi fallback hanya bila belum ada penugasan petugas. `VERIFIED` adalah titik reservasi stok operasional untuk distribusi reguler, special request, LPLPO manual, LPLPO generated, dan child distribution allocation. Distribution hasil approval Allocation tetap langsung dibuat pada status `VERIFIED`, tetapi reversal-nya harus lewat Allocation induk, bukan reset/step-back generik distribusi. Untuk distribution draft hasil LPLPO, nilai `quantity_requested` dan `quantity_approved` tetap mengikuti hasil LPLPO sumber selama tahap edit; pengguna hanya memilih batch stok dan melengkapi metadata persiapan. Distribusi LPLPO manual yang dibuat dari modul distribution tetap mengikuti workflow distribusi biasa dan tetap bisa diedit selama masih draft/ditolak karena tidak membawa dokumen sumber LPLPO.
- LPLPO: `DRAFT -> SUBMITTED -> PIC_VERIFIED -> APPROVED -> CLOSED` untuk alur aktif. Setelah PIC Gudang meninjau dan menetapkan `pemberian`, sistem langsung membuat dokumen Distribution LPLPO draft dan menandai LPLPO siap distribusi. Status `REVIEWED` dan `REJECTED_PIC` dipertahankan hanya sebagai kompatibilitas untuk dokumen lama yang belum selesai pada alur sebelumnya. Role `ADMIN` memiliki override untuk menolak LPLPO aktif yang belum memiliki distribusi kembali ke `REJECTED_PUSKESMAS` dari tahap pra-distribusi lanjutan seperti `PIC_VERIFIED`; `ADMIN_UMUM` tidak mendapat override ini. Selama distribusi hasil tinjauan itu belum selesai, petugas distribusi yang ditugaskan atau fallback approver dengan scope LPLPO `OPERATE` dapat membatalkan distribusi tersebut dan mengembalikan LPLPO ke `REJECTED_PUSKESMAS` dengan alasan revisi.
  `Rekap Laporan Persediaan` Puskesmas kini merangkum dimensi nilai aset per kategori dari `harga_satuan` LPLPO.
  Filter `Rincian` dan `Rekap Laporan Persediaan` Puskesmas memakai periode tahunan, triwulan, atau semester.
  `Rincian Persediaan` memakai label `Stok Akhir Digital`, menampilkan baseline LPLPO per fasilitas (termasuk status Draft), batas akhir perhitungan, rentang serta jumlah baris penerimaan/pemakaian yang disertakan, dan fasilitas tanpa baseline yang dilewati. Periode menentukan posisi stok sampai bulan batas, bukan hanya mutasi selama triwulan/semester. Nomor baris berlanjut antar kategori. Excel menyertakan sheet `Sumber dan Cakupan`; hasil kosong tetap dapat diekspor dengan penjelasan penyebabnya. Jumlah barang negatif pada semua fasilitas dihitung setelah agregasi, sehingga saldo antar fasilitas dapat saling menutup. Hak akses tetap mengikuti aturan laporan yang ada.
  LPLPO tidak lagi memakai kolom `pembelian_puskesmas`; `persediaan` dihitung dari `stock_awal + penerimaan`, sehingga sisa stok negatif menjadi indikator langsung bila input stok tidak konsisten.
  Kolom `pemakaian` LPLPO kini dibaca dari modul `Pemakaian Rinci Puskesmas` per fasilitas/periode dan tidak lagi diedit langsung di layar LPLPO.
- Puskesmas Request: `DRAFT -> SUBMITTED -> APPROVED -> REJECTED`

## Penomoran Dokumen Resmi

- Menu Pengaturan dipisah menjadi `/settings/` untuk branding/identitas umum dan `/settings/numbering/` untuk template, periode reset (`tidak pernah`, tahunan, bulanan), serta minimum digit urutan setiap rule non-Puskesmas. Counter internal tidak dapat diedit dari UI. Seluruh rule memakai placeholder umum `{seq}`, `{year}`, dan `{month}` sesuai kebutuhannya; tidak ada placeholder khusus workflow.
- Nomor diterbitkan secara atomik dari `DocumentNumberSequence` dan dicatat pada `DocumentNumberIssue`. Periode memakai tanggal bisnis dokumen; `created_at` hanya menjadi waktu audit server. Nomor yang sudah diterbitkan tidak pernah dipakai ulang, dan pembatalan/penghapusan yang membatalkan dokumen resmi mengubah ledger menjadi `VOID`.
- Nomor pada riwayat Distribusi tipe lama `BORROW_RS` dan `SWAP_RS` tetap dianggap terpakai secara global. Kedua tipe yang sudah tidak aktif itu tidak diberi rule baru atau metadata ledger buatan; generator dan preview langsung melewati nomor historisnya.
- Checkpoint penerbitan: Allocation saat submit; child Allocation saat approval induk; Distribution LPLPO/Permintaan Khusus saat submit; SPJ/amandemen saat submit; rencana Receiving procurement saat approval SPJ; rencana Receiving manual legacy saat submit; Receiving reguler/CSV saat posting stok berhasil; Recall/Expired saat submit; Stock Opname saat mulai (`period_end`); dan Stock Transfer saat completion.
- Form operasional tidak menerima nomor resmi manual. Dokumen yang belum mencapai checkpoint menyimpan `document_number=NULL` dan ditampilkan sebagai `Belum diterbitkan`.
- Penomoran Puskesmas dan LPLPO induk tetap memakai mekanisme modul masing-masing dan tidak dikelola oleh rule ini.

## Model Data Singkat

- Tabel inti inventaris: `items`, `stock`, `transactions`
- Header dokumen: `procurement_contracts`, `procurement_amendments`, `receivings`, `distributions`, `allocations`, `recalls`, `expired_docs`, `stock_transfers`, `stock_opnames`
- Baris dokumen: `procurement_contract_lines`, `procurement_amendment_lines`, `receiving_items`, `receiving_order_items`, `distribution_items`, `allocation_items`, `allocation_item_facilities`, `recall_items`, `expired_items`, `stock_transfer_items`, `stock_opname_items`
- Penugasan petugas: `distribution_staff_assignments`, `allocation_staff_assignments`
- Penghubung fasilitas alokasi: `allocation_facilities`
- Tabel otorisasi: `users`, `user_module_accesses`

Rincian skema kanonis tersedia di `SYSTEM_MODEL.md`.

## Keamanan

- Perlindungan brute-force login menggunakan `django-axes`, dengan lockout berbasis username dan IP sumber yang di-resolve melalui resolver trusted-proxy aplikasi. Counter username memblokir percobaan terdistribusi terhadap satu akun; counter IP sumber memblokir password spraying dari satu asal jaringan.
- Halaman login tetap memakai Django `LoginView` dan form autentikasi proyek berbasis `AuthenticationForm`; template Tailwind merender bound fields dari form tersebut agar validasi, atribut widget, dan error tetap berasal dari form sumber.
- Log autentikasi dan error terpusat mengambil IP klien dari `REMOTE_ADDR` secara default. Header `X-Forwarded-For` hanya dipakai bila request datang dari proxy yang tercantum di `AUTH_AUDIT_TRUSTED_PROXIES`, sehingga client langsung tidak dapat memalsukan IP audit lewat header tersebut.
- Deployment di belakang reverse proxy harus mengisi `AUTH_AUDIT_TRUSTED_PROXIES` dengan IP/CIDR proxy langsung yang tepercaya sebelum mengandalkan lockout IP. Jika tidak, `REMOTE_ADDR` dapat menjadi IP proxy bersama dan kegagalan login dari beberapa username dapat mengunci semua pengguna di balik proxy tersebut selama cooldown Axes.
- Rate limiting untuk endpoint POST sensitif seperti login, perubahan password, mutasi master barang, dan aksi manajemen pengguna menggunakan `django-ratelimit`.
- Riwayat create/update/delete model penting dicatat melalui `django-auditlog` pada tabel `LogEntry` dan dapat dilihat dari `/admin/`. Auditlog melengkapi, bukan menggantikan, log keamanan terstruktur dan `Transaction` sebagai ledger mutasi stok.
- Endpoint simpan/edit/hapus konfirmasi penerimaan Puskesmas dibatasi melalui `django-ratelimit` dengan knob environment `PUSKESMAS_RECEIPT_CONFIRMATION_MUTATION_RATE_LIMIT`; pratinjau pemuatan checklist distribusi pada form buat memakai `GET` non-mutasi dan tidak dihitung ke kuota ini. Nama lama `PUSKESMAS_SBBK_MUTATION_RATE_LIMIT` tetap diterima sebagai fallback kompatibilitas.
- Endpoint mutasi pemakaian rinci Puskesmas juga dibatasi melalui `django-ratelimit` dengan knob environment `PUSKESMAS_CONSUMPTION_MUTATION_RATE_LIMIT`.
- Endpoint mutasi master barang dan quick-create lookup `items`, serta quick-create supplier/sumber dana pada form receiving dan procurement, dibatasi melalui `django-ratelimit` dengan knob environment `ITEM_MUTATION_RATE_LIMIT`, terpisah dari kuota mutasi modul `users`.
- Endpoint koreksi/batal penerimaan reguler dibatasi melalui `django-ratelimit` dengan knob environment `RECEIVING_MUTATION_RATE_LIMIT`; koreksi stok dilakukan dengan transaksi pembalik append-only, bukan menghapus ledger lama, dan hanya jalur koreksi yang boleh memakai ulang layer stok nol untuk memperbaiki metadata expiry/harga.
- Endpoint import XLSX LPLPO (`/lplpo/<pk>/import-xlsx/`) dibatasi melalui `django-ratelimit` dengan knob environment `LPLPO_IMPORT_RATE_LIMIT`.
- Laporan Instalasi Farmasi, keempat varian Pengeluaran di Distribusi, dan lima laporan Puskesmas berbagi kuota per pengguna lewat `REPORT_EXPORT_RATE_LIMIT` (default `20/m`). Kuota menghitung permintaan laporan dengan nilai `format` terisi, GET untuk unduhan XLSX daftar barang, dan GET serta HEAD untuk unduhan CSV stok.
- Filter Rincian, Rekap, Penerimaan Hibah, Pengadaan, Kadaluarsa, Pengeluaran, dan Riwayat Penerimaan Puskesmas menggunakan rentang tanggal inklusif. Tanggal akhir harus lebih awal dari tanggal mulai ditambah 24 bulan kalender.
- Validasi kata sandi kuat dengan minimum 10 karakter dan validator kustom tambahan.
- Kombinasi pengamanan sesi dan CSRF dengan `HttpOnly` serta `SameSite=Lax`.
- Hardening produksi aktif saat `DJANGO_DEBUG=False`, termasuk secure cookie dan header keamanan terkait. Nama generik `DEBUG` hanya dipertahankan sebagai fallback kompatibilitas; `DJANGO_DEBUG` selalu diprioritaskan agar tidak berbenturan dengan environment variable milik tool lain.
- Static asset produksi dilayani melalui WhiteNoise dari hasil `collectstatic`, sehingga Django Admin `/admin/` dan UI aplikasi tetap memuat CSS/JavaScript ketika tidak ada web server eksternal yang melayani `/static/`.
- Redis cache tidak boleh dipublikasikan tanpa autentikasi ke interface jaringan publik/LAN. Compose development hanya membuka Redis pada loopback host; deployment harus memakai private network dan/atau Redis dengan password/TLS sesuai infrastruktur.
- Lampiran `ReceivingDocument` tidak lagi mengandalkan `MEDIA_URL`; file disimpan di `PRIVATE_MEDIA_ROOT` dan hanya diakses melalui endpoint unduh yang membutuhkan login + permission `receiving.view_receiving`.
- Dukungan `CSRF_TRUSTED_ORIGINS`, backend email berbasis environment, dan batas field upload yang dinaikkan untuk form LPLPO berukuran besar.
- Error umum `400/403/404/500` dirender lewat halaman khusus yang konsisten, mencatat event ke logger aplikasi, dan menyediakan tombol kembali ke halaman sebelumnya dengan fallback dinamis ke login atau dashboard.
- Route `/maintenance/` tersedia sebagai halaman maintenance/manual preview dengan status `503 Service Unavailable`.

## Detail Alokasi

Daftar Alokasi menampilkan kolom Judul Alokasi dan mendukung pencarian berdasarkan judul. Judul wajib diisi saat membuat, menyunting, atau mengajukan draf. Alokasi lama tanpa judul ditampilkan dengan tanda pisah pada daftar.

Saat membuat alokasi baru, akun pembuat otomatis tercentang sebagai Petugas. Pembuat dapat menghapus centang tersebut sebelum menyimpan draf. Pengajuan alokasi memerlukan minimal satu Petugas.

Allocation drafts persist the facility matrix on the first save. Invalid quantities or facility selections return form errors without saving partial changes.

Allocation approval copies all assigned Petugas to every generated distribution. Detail and SBBK display every assigned name, including all names under Yang Menyerahkan. Historical children without assignments display the current parent staff; new children retain the approval-time staff selection. Step-back and re-approval regenerate that selection.
## Puskesmas opening inventory foundation

`/puskesmas/saldo-awal/` provides a separate first-January opening workflow:
facility operator uploads and previews original-price stock layers, submits, and
an independent superuser or GUDANG with LPLPO module scope OPERATE or higher
verifies/posts. Scope includes warehouse, treatment rooms and Pustu. Unknown
optional provenance is explicit; missing original cost or required expiry blocks
posting. Only verified data becomes inventory.

Initialized facilities post confirmed linked receipts exactly once using issued
distribution snapshots. Posted receipts cannot be directly changed/deleted.
Feature 2 adds the staged consumption/LPLPO integration described below. The
journal is still incomplete and must not be treated as current available stock.
Annual reconciliation posting remains deferred.
The creator may use `Batalkan Pratinjau` on a draft, including an expired preview.
After confirmation the application retains the rows with status `Dibatalkan` and
records the cancellation actor/time. The operator can upload a fresh CSV. This
action is available only while the document remains a draft.
The opening detail explains its total as quantity multiplied by unit price and
shows Rupiah values with two decimal display places. Where prices are missing,
the value is labelled as a subtotal and identifies the excluded row count.
Opening years display as calendar years without thousands grouping. The warning
explains that consumption recording is incomplete and directs operators to the
existing LPLPO and inventory reports.
The template download uses the selected facility/year for historical issued
item/batch/expiry/price metadata, then adds warehouse identities not already
offered (including warehouse rows with zero quantity). All quantities stay blank.
Warehouse references are candidates, not evidence of delivery or facility ownership.
Operators fill verified
remaining quantities; unused blank-quantity rows are skipped and empty submissions
are rejected. Names/units are reference columns. The zero-stock checkbox has been
removed; source-linked rows are checked against their protected distribution or
warehouse identity reference before posting. Manual additions remain supported.
Whole-facility and January 1 cutoff guidance appears as plain text on the upload
form, with no additional operator confirmation checkbox.
Opening posting never deducts warehouse stock. The downloaded CSV omits source
document numbers, which are resolved internally for linked rows. Operator notes
start blank; factual missing-source/candidate notes are added internally at import
when no operator note is supplied. Manual rows require a note for unknown provenance.
See the [decision record](puskesmas-opening-inventory-design.md) and
[CSV contract](../backend/seed/README.md#puskesmas-initial-opening-csv-feature-1).

## Puskesmas monthly consumption and inventory

Pemakaian Rinci retains editable monthly Poli/Pustu drafts and an audit trail.
The new posting engine allocates actual monthly use at month end using FEFO and
original layer costs. Corrections retain prior revisions and exact reversal/
replacement movements. Shortage holds the whole finalization; submitted LPLPO
and later finalized months prevent unsupported historical correction.

New January LPLPO uses a posted verified opening automatically. Existing editable
January LPLPO offers a difference preview and explicit adoption, retaining prior
values and requests. Bound later months carry journal balances; derived quantities
cannot be manually/offline overridden. The single harga_satuan column is hidden
for bound documents, with historical prices retained. Legacy documents keep their
existing behavior.

Persediaan Puskesmas (`/puskesmas/persediaan/`) shows interval item quantities and
values, expandable original-price layers and category totals under the existing
dedicated report/facility policy. Print and Excel use the same journal accounting;
Excel exact amounts are text to preserve precision. Facilities without a verified
opening use labelled historical LPLPO fallback where available; facilities without
either source are excluded with an explanation. Persediaan explores item/layer
details, Rincian is the formal quantity report and Rekap is the category/value
report. All share per-facility source selection and retain their own URLs. Journal
coverage takes precedence without requiring LPLPO or adoption. Shared links
preserve year/month interval/facility. Source/opening reference, cutoff and missing
finalizations appear in HTML/print/Excel; finalized zero use differs from missing
finalization. Historical values retain per-document LPLPO price semantics.

Operational consumption finalization and bound submission now integrate the
Puskesmas expiry module below. Reports remain incomplete for physical counts and
unsupported adjustments/returns. See the [Feature 2 record](puskesmas-fefo-consumption-design.md).

## Stock Opname dan Rekonsiliasi Puskesmas

Buka **Stock Opname Puskesmas** di menu Puskesmas. Pilih bulan dan lokasi
nonaktif yang masih menyimpan stok. Gudang, Poli aktif, dan Pustu aktif
tercantum otomatis. Masukkan hasil hitung tiap lokasi dengan batch dan
kedaluwarsa yang diketahui, lalu konfirmasi bahwa lokasi selesai dihitung.
Lokasi tanpa stok tetap memerlukan konfirmasi.

Perbandingan memakai batas akhir hari terakhir bulan laporan. Jika lokasi
dihitung pada waktu yang berbeda, catat bukti mutasi yang menjelaskan jumlah
stok pada tanggal batas. Catat bukti konversi jika satuan pengamatan berbeda
dari satuan inventaris. Jumlah digital berasal dari jurnal fasilitas.

Operator dapat menutup hitungan yang sesuai. Peninjau Gudang yang ditugaskan
dapat menutup hitungan lengkap dengan selisih terbuka dan meninjau buktinya.
Operator dapat mengajukan koreksi penerimaan, pengurangan akibat hilang atau
rusak, atau pembukaan ulang. Masing-masing tindakan memerlukan persetujuan
tersendiri. Riwayat revisi yang ditutup dapat dilihat dan dicetak.

Mulai dari bulan aktivasi fasilitas, pembuatan dan pengajuan LPLPO memerlukan
hitungan bulan yang sama yang sudah direkonsiliasi. Selisih terbuka tetap
menghalangi proses. LPLPO memakai jumlah fisik bagian gudang dari Stock
Opname. Rincian Poli dan Pustu tetap tercatat pada dokumen hitung.

## Kedaluwarsa Puskesmas

`/puskesmas/kedaluwarsa/` monitors dated facility stock using a selectable window
(default 30 days). Alerts never deduct stock. Authorized own-facility operators
and Super Admin explicitly select original-price layers, whole quantities and
actual withdrawal date, give a reason and confirm posting without a reviewer.
This removes stock from use as a separate expiry outflow; it does not certify
physical disposal or return. Detail retains all revisions, costs, actors/times.

The monitor reuses Instalasi Farmasi expiry labels and adds search, category,
status, ordering and page-size controls. ED day is labelled `Hari ED` in the
critical range (0–30 days); this label does not change monthly closing rules.
Withdrawal entry uses the same searchable item-first batch selector as Instalasi
Farmasi, including added rows. Batch choices show source, funding and exact
original price. Puskesmas keeps its own facility journal and has no IF approval
route; the shared controls do not share stock deductions.

Reasoned correction/VOID preserves the original date and appends reversal and
replacement. Same-month finalized consumption is recalculated and editable bound
LPLPO/carries follow atomically. Submitted affected LPLPO, later finalized months,
shortage or unresolved expiry holds the entire change. Remaining expired-by-cutoff
journal quantities must be withdrawn explicitly before finalization, even zero
use; no automatic write-off or expired allocation. Persediaan/Rekap/Excel separate
expiry from medical use; bound LPLPO exposes readonly `kedaluwarsa` and subtracts
it from closing. Physical discrepancies remain separate Stock Opname work.
