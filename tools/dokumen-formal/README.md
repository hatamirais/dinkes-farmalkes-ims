# Perangkat Dokumen Formal: Data Sintetis dan Tangkap Layar

Perangkat ini menghasilkan tangkapan layar yang dapat diulang untuk panduan pengguna, SOP, dan video panduan. Semua gambar diambil dari aplikasi lokal yang berisi **data sintetis**. Perangkat ini tidak pernah menyentuh basis data atau server produksi.

## Isi folder

| Berkas | Fungsi |
| --- | --- |
| `../../backend/apps/core/management/commands/seed_document_capture.py` | Perintah Django yang mengisi basis data tangkap dengan data contoh melalui alur kerja aplikasi sendiri |
| `../../backend/apps/core/management/commands/build_capture_screens.py` | Perintah Django yang mengubah `docs/dokumen-formal/screens.json` (nama URL, argumen, token data) menjadi daftar layar skrip tangkap per kelompok, dan menulis berkas CSV unggahan sintetis |
| `../../backend/apps/core/document_capture_lookup.py` | Pencarian tetap dari token data (misalnya `@lplpo_1`) ke baris yang diisi pengisi data, dan pemeriksaan bahwa setiap keadaan data (`data_state`) ada |
| `jalankan-lokal.sh` | Membuat ulang basis data tangkap, mengisi data, menjalankan server lokal, membangun daftar layar, menangkap per kelompok, menggabung manifest, lalu menghentikan server |
| `tangkap-layar.mjs` | Skrip Playwright: masuk per peran, membuka setiap layar, menyimpan PNG dan manifest per kelompok |
| `gabung-manifest.mjs` | Menggabung `manifest.<kelompok>.json` menjadi `manifest.json`; gagal bila id ganda atau PNG hilang |
| `akun-contoh.json` | Nama pengguna akun contoh per peran (tanpa kata sandi); diuji agar selalu sama dengan perintah pengisi data |
| `screens.contoh.json` | Daftar contoh 5 layar (format skrip tangkap), dipakai bila `SCREENS_FILE` diisi tanpa `OUTPUT_GROUP` |
| `buat-pdf.sh` | Membangun panduan pengguna dan SOP (PDF draf) ke `docs/dokumen-formal/keluaran/` beserta `SHA256SUMS` |
| `pdf/` | Generator PDF (Python, pustaka standar): `dokumen_lib.py` (profil, pembersih teks, penanda gambar, Chrome), `parse_peta.py` (pengurai ketat peta-bab, peta-sop, panduan-umum), `panduan.py` + `panduan.css`, `sop.py` + `sop.css`, `base.css` |
| `out/` | Keluaran buatan (tidak masuk git): `screens.<kelompok>.json`, `fixtures/` (CSV unggahan), `capture-report.<kelompok>.json`, `private-media-<akhiran>/` |
| `video/` | Seri video panduan (DRAF) dengan suara sintetis lokal: skrip, komposisi, dan perintah `video/bangun.sh`; lihat `video/README.md` |

Keluaran gambar: `docs/dokumen-formal/screenshots/UI-<NNN>-<slug>.png` (layar seluler diberi akhiran `-mobile`), `manifest.<kelompok>.json` per kelompok, dan `manifest.json` hasil gabungan. Folder itu dihasilkan skrip dan tidak diedit tangan. PNG tidak masuk git (`.gitignore`); manifest boleh dilacak.

## Prasyarat

- Python dengan dependensi `backend/requirements.txt` terpasang (Django 6, psycopg2).
- PostgreSQL 16 yang dapat dijangkau di alamat lokal (`127.0.0.1`), dengan akun yang boleh membuat dan menghapus basis data. Skrip menolak host selain alamat lokal.
- `psql`, `curl`, dan Node.js 24 atau lebih baru.
- Playwright: jalankan `bun ci` di akar repo, lalu `bunx playwright install chromium` bila belum ada peramban. Alternatif: isi `CHROME_BIN` dengan jalur Chrome atau Chromium yang sudah terpasang.
- Redis tidak diperlukan (`REDIS_URL` dikosongkan).

## Perintah

Dari akar repo (atau salinan kerja):

```bash
export DB_PASSWORD='...'                    # kata sandi PostgreSQL; tidak dicetak
export DOCUMENT_CAPTURE_PASSWORD='...'      # kata sandi semua akun contoh; pilih sendiri, tidak disimpan
export DB_PORT=5432 PORT=18080              # sesuaikan bila perlu
bash tools/dokumen-formal/jalankan-lokal.sh
```

Variabel lain (semua opsional): `CAPTURE_SUFFIX` (default `dok1`, basis data menjadi `ims_capture_<akhiran>`), `DB_HOST`, `DB_USER`, `PYTHON`, `PSQL`, `NODE`, `CHROME_BIN`, `CAPTURE_GROUPS`, `ONLY`, `PARTIAL`, `REUSE_DB`, `SCREENS_FILE`, `OUT_DIR`, `PRIVATE_MEDIA_ROOT`, `SKIP_CAPTURE=1` (hanya mengisi data dan menyalakan server, untuk melihat aplikasi dengan tangan; hentikan dengan Ctrl-C).

Langkah yang dijalankan skrip:

1. Menghapus dan membuat ulang basis data `ims_capture_<akhiran>` (dilewati bila `REUSE_DB=1`).
2. `manage.py migrate`, lalu `manage.py seed_document_capture` (juga dilewati bila `REUSE_DB=1`).
3. `runserver` pada `127.0.0.1:<PORT>`; PID disimpan dan hanya proses itu yang dihentikan saat skrip selesai.
4. `manage.py build_capture_screens`: mengubah `screens.json` menjadi `out/screens.<kelompok>.json` untuk kelompok `inti`, `gudang`, dan `puskesmas`, serta menulis `out/fixtures/*.csv`.
5. `tangkap-layar.mjs` dengan `OUTPUT_GROUP=<kelompok>` untuk setiap kelompok di `CAPTURE_GROUPS` (default `inti gudang puskesmas`), berurutan.
6. `gabung-manifest.mjs`: menggabung manifest kelompok menjadi `manifest.json`.

### Kelompok layar

| Kelompok | Modul |
| --- | --- |
| `inti` | core, users, items, stock, reports, mobile |
| `gudang` | receiving, procurement, distribution, allocation, recall, expired, stock_opname |
| `puskesmas` | puskesmas, lplpo |

Setiap kelompok menulis berkas yang berbeda (`manifest.<kelompok>.json` dan PNG layarnya sendiri), sehingga tiga eksekutor dapat menangkap secara paralel dari salinan kerja atau port yang berbeda. Beri tiap eksekutor `CAPTURE_SUFFIX` dan `PORT` sendiri.

### Mengulang sebagian layar

```bash
# Gunakan basis data yang sudah terisi, tangkap ulang dua layar kelompok gudang.
REUSE_DB=1 CAPTURE_GROUPS=gudang ONLY=UI-052,UI-053 PARTIAL=1 bash tools/dokumen-formal/jalankan-lokal.sh
```

`--only` (lewat `ONLY`) hanya mengganti entri yang disebut di `manifest.<kelompok>.json`; entri dan PNG lain tetap. `--partial` (lewat `PARTIAL=1`) menyimpan layar yang berhasil walaupun layar lain gagal; kode keluar tetap 1. Tanpa `--partial`, satu masalah saja membiarkan keluaran lama utuh. Setiap eksekusi menulis `out/capture-report.<kelompok>.json` berisi jumlah layar bersih dan alasan kegagalan per id.

Perintah terpisah bila perlu:

```bash
# Hanya mengisi data (basis data tangkap yang sudah dimigrasi dan kosong)
DB_NAME=ims_capture_dok1 DJANGO_DEBUG=True DOCUMENT_CAPTURE=1 DOCUMENT_CAPTURE_PASSWORD='...' \
  FEATURE_ALLOCATION_UI_ENABLED=True python backend/manage.py seed_document_capture

# Hanya membangun daftar layar dari basis data yang sudah terisi (pengaman yang sama dengan pengisi data)
DB_NAME=ims_capture_dok1 DJANGO_DEBUG=True DOCUMENT_CAPTURE=1 DOCUMENT_CAPTURE_PASSWORD='...' \
  python backend/manage.py build_capture_screens

# Hanya menangkap satu kelompok dari server yang sudah berjalan
BASE_URL=http://127.0.0.1:18080 DOCUMENT_CAPTURE_PASSWORD='...' OUTPUT_GROUP=inti \
  node tools/dokumen-formal/tangkap-layar.mjs --only UI-001,UI-004

# Menggabung manifest kelompok
node tools/dokumen-formal/gabung-manifest.mjs
```

## Dari `screens.json` ke daftar layar

`docs/dokumen-formal/screens.json` adalah inventaris perencanaan: nama URL, argumen, peran, keadaan data, dan label dengan saran pemilih. `build_capture_screens`:

- mengubah `url_name` dan `args` menjadi rute nyata dengan `reverse()`; token `@nama` diganti nilai dari basis data tangkap lewat pencarian tetap di `document_capture_lookup.py` (status dan fasilitas, bukan tebakan). Token yang sama dapat menunjuk dokumen berbeda menurut `data_state` layar (misalnya `@dist_khusus` pada status Draft, Diajukan, atau Terverifikasi);
- memetakan peran `ANON` menjadi `ANONYMOUS`; peran lain harus ada di `akun-contoh.json`;
- memeriksa bahwa setiap `data_state` yang dipakai layar ada di basis data, lalu menulis daftar layar per kelompok: `id` (misalnya `UI-001`), `slug`, `route`, `role`, `viewport`, `description`, `highlights[{label, selector}]`, serta `module`, `title`, `data_state`, dan `chapters` untuk jejak;
- meneruskan apa adanya kolom opsional `actions`, `wait_for`, `expect_status`, dan `full_page` bila ada di `screens.json`, agar eksekutor tangkap dapat menambahkannya per layar;
- gagal dengan pesan jelas untuk token tak dikenal, URL yang tidak dapat dibalik, peran atau modul tak dikenal, dan keadaan data yang tidak ada;
- menulis dua berkas CSV sintetis di `out/fixtures/` untuk keadaan `csv_pengguna_diunggah` (`users-import.csv`) dan `csv_penerimaan` (`receiving-import.csv`), dan memvalidasinya dengan kode impor aplikasi. Kata sandi di CSV pengguna acak dan tidak dipakai (akun tidak pernah dibuat). Pratinjau impor hanya muncul setelah berkas diunggah, jadi layarnya memakai aksi `upload` (lihat bawah).

Dua catatan data: argumen `number` pada `puskesmas:opname_print` bernilai `"1"` di `screens.json`, tetapi revisi 1 selalu fase Penghitungan yang ditolak halaman cetak; perintah ini mengganti dengan nomor revisi tertutup pertama. Token `@lokasi_1` berarti kunci lokasi `warehouse` (Gudang Puskesmas).

## Pengaman

`seed_document_capture` menolak jalan (galat keras, tanpa menulis apa pun) bila salah satu syarat tidak terpenuhi:

- nama basis data tidak diawali `ims_capture`;
- `DOCUMENT_CAPTURE=1` tidak diset;
- `DEBUG` mati (set `DJANGO_DEBUG=True`);
- `DOCUMENT_CAPTURE_PASSWORD` kosong;
- basis data sudah berisi pengguna. Perintah ini **tidak idempoten**: ia hanya berjalan pada basis data kosong. Untuk mengulang, buat ulang basis data (yang dilakukan `jalankan-lokal.sh`).

Pengaman lain:

- Kata sandi hanya dibaca dari lingkungan; tidak ada kata sandi di repo, log, atau manifest.
- Semua akun berakhiran `(contoh)` dengan surel `@example.org`; semua nama fasilitas, pemasok, dan barang fiktif. Nama instansi pada pengaturan sistem sengaja netral; ganti dengan nama resmi bila instansi menyetujui.
- `tangkap-layar.mjs` memblokir semua permintaan ke host selain loopback dan menolak `BASE_URL` non-loopback.
- `build_capture_screens` memakai pengaman yang sama dengan pengisi data (nama basis data, `DOCUMENT_CAPTURE=1`, `DEBUG`, kata sandi akun) dan hanya membaca basis data.
- Lampiran contoh penerimaan ditulis ke `PRIVATE_MEDIA_ROOT` (default `tools/dokumen-formal/out/private-media-<akhiran>` pada `jalankan-lokal.sh`), bukan ke folder repo.
- Data stok dibuat lewat layanan dan tampilan aplikasi sendiri (impor CSV penerimaan, layanan distribusi, alokasi, dan sebagainya), bukan penyimpanan stok langsung, sehingga `stock.Transaction` tetap konsisten.
- Tanggal dokumen yang diproses lewat alur kerja memakai hari ini (layanan memakai `timezone.now()`), sehingga log transaksi pada tangkapan menunjukkan tanggal dan jam pengisian data yang sama. Tanggal batch dan masa kedaluwarsa dibuat relatif terhadap hari ini.

## Format `screens.json`

Daftar layar ditulis sebagai `{"screens": [...]}`; `build_capture_screens` menghasilkannya dari `screens.json`. Setiap layar:

| Kunci | Arti |
| --- | --- |
| `id`, `slug`, `route` | Nomor (`UI-001`), nama berkas, dan rute berakhiran `/` |
| `role` | `ANONYMOUS` atau salah satu peran di `akun-contoh.json` (`ADMIN`, `KEPALA`, `ADMIN_UMUM`, `GUDANG`, `GUDANG2`, `AUDITOR`, `PUSKESMAS`, `PUSKESMAS_MELATI`, `PUSKESMAS_KENANGA`, `PUSKESMAS_DAHLIA`) |
| `description` | Keterangan layar, disalin ke manifest |
| `viewport` atau `viewports` | `"desktop"` (1920x1080, skala 1), `"mobile"` (390x844, skala 2), atau daftar keduanya |
| `actions` | Langkah sebelum tangkapan: `fill`, `select`, `click`, `press`, `wait`, `upload` dengan `selector` dan `value`. Untuk `upload`, `value` adalah nama berkas polos di `out/fixtures/` (atau `FIXTURES_DIR`); jalur lain ditolak |
| `wait_for` | Pemilih CSS yang ditunggu sebelum tangkapan |
| `full_page` | `true` untuk satu halaman penuh (kotak memakai koordinat halaman) |
| `expect_status` | Status HTTP yang diharapkan (default 200) |
| `highlights` | Daftar `{label, selector}` untuk elemen yang disorot; kotak dihitung dari `locator.boundingBox()` |

Bila pemilih sebuah label tidak ditemukan (atau status HTTP tidak sesuai), skrip berhenti dengan kode 1, menyebut label yang hilang dan label yang tersedia pada layar itu, dan **tidak mengubah keluaran lama** (kecuali dengan `--partial`, yang hanya menyimpan layar yang bersih).

Entri manifest: `id` (nama berkas tanpa `.png`), `screen`, `route`, `role`, `description`, `title`, `module`, `chapters` (bila ada), `viewport` (`name`, `width`, `height`, `scale`), `full_page`, dan `boxes` (`label`, `x`, `y`, `w`, `h`, dalam piksel CSS).

## Aman diulang

Skrip menulis ke folder sementara bernama menurut PID, lalu memindahkan PNG layar yang bersih ke folder keluaran dan mengganti manifest kelompok paling akhir. Eksekusi kelompok penuh yang bersih juga menghapus PNG entri lama yang tidak ada lagi di daftar; eksekusi `--only` dan `--partial` mempertahankan semua entri lain. Berkas kelompok lain tidak pernah disentuh.

## Menghasilkan ulang setelah setiap rilis (gerbang D9)

1. Periksa catatan rilis dan `VERSION`; tentukan apakah ada perubahan layar, menu, alur, hak akses, atau aturan data.
2. Bila ada, jalankan `jalankan-lokal.sh` pada kode rilis tersebut. Bila seeder gagal karena model atau alur berubah, perbaiki `seed_document_capture.py` lebih dulu; jalankan uji `apps.core.tests.test_seed_document_capture`.
3. Lihat setiap PNG dan bandingkan kotak di manifest dengan elemennya. Catat bug yang terlihat; jangan disembunyikan.
4. Terbitkan ulang panduan, SOP, dan video yang terdampak. Bila rilis tidak berdampak, catat "tidak berdampak pada dokumen" di catatan rilis.

## Uji

```bash
python backend/manage.py test apps.core.tests.test_seed_document_capture
```

Uji mencakup penolakan pada nama basis data bukan tangkap, tanpa `DEBUG`, dan tanpa variabel lingkungan; kesesuaian `akun-contoh.json`; konsistensi `screens.json` (token, keadaan data, modul, dan peran dikenal); satu uji asap yang menjalankan seluruh pengisi data di basis data uji dengan pengaman dimatikan; serta uji `build_capture_screens` (pengaman, pesan galat, dan resolusi seluruh 141 layar setelah pengisian data).

## Keadaan data yang diisi

Selain data dasar, pengisi data membuat: penerimaan dengan lampiran contoh dan satu penerimaan dibatalkan; SPJ disetujui dengan rencana terbuka dan rencana diterima sebagian; delegasi wewenang aktif (Plh.) untuk modul Distribusi; LPLPO Puskesmas Anggrek Siap Distribusi dan draf, LPLPO Dahlia yang dapat diadopsi saldo awalnya; pratinjau saldo awal (Kenanga) dan saldo awal diajukan; pemakaian draf; penarikan kedaluwarsa Puskesmas; Stock Opname Puskesmas fase Penghitungan (bulan berjalan) dan ditutup dengan selisih beserta satu permintaan tindakan menunggu keputusan (Januari). Pengisian Stock Opname Puskesmas butuh tanggal sesudah 31 Januari tahun berjalan.

## Ketidaksesuaian peran yang diketahui

`build_capture_screens` tidak mengubah peran di `screens.json`. Tahap tangkap perlu memperbaikinya di inventaris bila layar tidak dapat dibuka: pratinjau saldo awal berstatus Draft (UI-116) hanya terlihat oleh penyusunnya (operator Puskesmas, mis. `PUSKESMAS_KENANGA`), Petugas Gudang hanya melihat pengajuan, posting, dan penolakan; membuat saldo awal (UI-115) hanya untuk operator Puskesmas atau Admin; halaman adopsi saldo awal (UI-140) hanya untuk operator Puskesmas atau Admin (dokumen adopsi milik Dahlia, `PUSKESMAS_DAHLIA`).


## Membuat PDF panduan dan SOP

```bash
bash tools/dokumen-formal/buat-pdf.sh
```

- Mesin: HTML dicetak oleh `google-chrome --headless --print-to-pdf` dari berkas lokal; tidak ada akses jaringan. Prasyarat: Python 3 (pustaka standar saja), Google Chrome, dan `pdftotext`/`pdfinfo` (poppler-utils).
- Masukan (sumber tunggal): `docs/dokumen-formal.profil.json`, `VERSION`, `docs/dokumen-formal/peta-bab.md`, `peta-sop.md`, `panduan-umum.md`, dan `docs/dokumen-formal/screenshots/manifest.json` beserta PNG-nya (buat dengan `jalankan-lokal.sh`).
- Pengurai bersifat ketat: bab yang rusak (kolom wajib hilang, langkah tidak berurutan, label kotak tidak ada di manifest) menghentikan build dengan pesan yang jelas. Teks internal (nama rute, id layar, kode izin) disaring; bila masih tersisa, build gagal.
- Halaman daftar isi memakai dua putaran cetak untuk nomor halaman.
- Keluaran: `docs/dokumen-formal/keluaran/panduan-pengguna-v<aplikasi>-draf-<dokumen>.pdf`, `sop-v<aplikasi>-draf-<dokumen>.pdf`, dan `SHA256SUMS`. Folder itu tidak masuk git.
- Bagan alir SOP dibuat dari kolom Simbol (proses, keputusan, dokumen) dan Alur di `peta-sop.md`; lajur diambil dari baris "Pelaksana:".
