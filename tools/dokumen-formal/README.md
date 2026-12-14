# Perangkat Dokumen Formal: Data Sintetis dan Tangkap Layar

Perangkat ini menghasilkan tangkapan layar yang dapat diulang untuk panduan pengguna, SOP, dan video panduan. Semua gambar diambil dari aplikasi lokal yang berisi **data sintetis**. Perangkat ini tidak pernah menyentuh basis data atau server produksi.

## Isi folder

| Berkas | Fungsi |
| --- | --- |
| `../../backend/apps/core/management/commands/seed_document_capture.py` | Perintah Django yang mengisi basis data tangkap dengan data contoh melalui alur kerja aplikasi sendiri |
| `jalankan-lokal.sh` | Membuat ulang basis data tangkap, mengisi data, menjalankan server lokal, memanggil skrip tangkap, lalu menghentikan server |
| `tangkap-layar.mjs` | Skrip Playwright: masuk per peran, membuka setiap layar, menyimpan PNG dan `manifest.json` |
| `akun-contoh.json` | Nama pengguna akun contoh per peran (tanpa kata sandi); diuji agar selalu sama dengan perintah pengisi data |
| `screens.contoh.json` | Daftar contoh 5 layar, dipakai bila `docs/dokumen-formal/screens.json` belum ada |

Keluaran: `docs/dokumen-formal/screenshots/UI-<NNN>-<slug>.png` (layar seluler diberi akhiran `-mobile`) dan `docs/dokumen-formal/screenshots/manifest.json`. Folder itu dihasilkan skrip dan tidak diedit tangan.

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

Variabel lain (semua opsional): `CAPTURE_SUFFIX` (default `dok1`, basis data menjadi `ims_capture_<akhiran>`), `DB_HOST`, `DB_USER`, `PYTHON`, `PSQL`, `NODE`, `CHROME_BIN`, `SCREENS_FILE`, `OUT_DIR`, `SKIP_CAPTURE=1` (hanya mengisi data dan menyalakan server, untuk melihat aplikasi dengan tangan; hentikan dengan Ctrl-C).

Langkah yang dijalankan skrip:

1. Menghapus dan membuat ulang basis data `ims_capture_<akhiran>`.
2. `manage.py migrate`, lalu `manage.py seed_document_capture`.
3. `runserver` pada `127.0.0.1:<PORT>`; PID disimpan dan hanya proses itu yang dihentikan saat skrip selesai.
4. `tangkap-layar.mjs` dengan `BASE_URL=http://127.0.0.1:<PORT>`.

Perintah terpisah bila perlu:

```bash
# Hanya mengisi data (basis data tangkap yang sudah dimigrasi dan kosong)
DB_NAME=ims_capture_dok1 DJANGO_DEBUG=True DOCUMENT_CAPTURE=1 DOCUMENT_CAPTURE_PASSWORD='...' \
  FEATURE_ALLOCATION_UI_ENABLED=True python backend/manage.py seed_document_capture

# Hanya menangkap layar dari server yang sudah berjalan
BASE_URL=http://127.0.0.1:18080 DOCUMENT_CAPTURE_PASSWORD='...' node tools/dokumen-formal/tangkap-layar.mjs
```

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
- Data stok dibuat lewat layanan dan tampilan aplikasi sendiri (impor CSV penerimaan, layanan distribusi, alokasi, dan sebagainya), bukan penyimpanan stok langsung, sehingga `stock.Transaction` tetap konsisten.
- Tanggal dokumen yang diproses lewat alur kerja memakai hari ini (layanan memakai `timezone.now()`), sehingga log transaksi pada tangkapan menunjukkan tanggal dan jam pengisian data yang sama. Tanggal batch dan masa kedaluwarsa dibuat relatif terhadap hari ini.

## Format `screens.json`

Daftar layar ditulis sebagai `{"screens": [...]}`. Setiap layar:

| Kunci | Arti |
| --- | --- |
| `id`, `slug`, `route` | Nomor (`UI-001`), nama berkas, dan rute berakhiran `/` |
| `role` | `ANONYMOUS` atau salah satu peran di `akun-contoh.json` (`ADMIN`, `KEPALA`, `ADMIN_UMUM`, `GUDANG`, `GUDANG2`, `AUDITOR`, `PUSKESMAS`, `PUSKESMAS_MELATI`, `PUSKESMAS_KENANGA`, `PUSKESMAS_DAHLIA`) |
| `description` | Keterangan layar, disalin ke manifest |
| `viewports` | `["desktop"]` (1920x1080, skala 1), `["mobile"]` (390x844, skala 2), atau keduanya |
| `actions` | Langkah sebelum tangkapan: `fill`, `select`, `click`, `press`, `wait` dengan `selector` dan `value` |
| `wait_for` | Pemilih CSS yang ditunggu sebelum tangkapan |
| `full_page` | `true` untuk satu halaman penuh (kotak memakai koordinat halaman) |
| `expect_status` | Status HTTP yang diharapkan (default 200) |
| `highlights` | Daftar `{label, selector}` untuk elemen yang disorot; kotak dihitung dari `locator.boundingBox()` |

Bila pemilih sebuah label tidak ditemukan, skrip berhenti dengan kode 1, menyebut label yang hilang dan label yang tersedia pada layar itu, dan **tidak mengubah keluaran lama**.

Entri manifest: `id`, `screen`, `route`, `role`, `description`, `viewport` (`name`, `width`, `height`, `scale`), `full_page`, dan `boxes` (`label`, `x`, `y`, `w`, `h`, dalam piksel CSS).

## Aman diulang

Skrip menulis ke folder sementara, lalu mengganti `UI-*.png` dan `manifest.json` di folder keluaran hanya bila semua layar berhasil. Berkas lain di folder itu tidak disentuh.

## Menghasilkan ulang setelah setiap rilis (gerbang D9)

1. Periksa catatan rilis dan `VERSION`; tentukan apakah ada perubahan layar, menu, alur, hak akses, atau aturan data.
2. Bila ada, jalankan `jalankan-lokal.sh` pada kode rilis tersebut. Bila seeder gagal karena model atau alur berubah, perbaiki `seed_document_capture.py` lebih dulu; jalankan uji `apps.core.tests.test_seed_document_capture`.
3. Lihat setiap PNG dan bandingkan kotak di manifest dengan elemennya. Catat bug yang terlihat; jangan disembunyikan.
4. Terbitkan ulang panduan, SOP, dan video yang terdampak. Bila rilis tidak berdampak, catat "tidak berdampak pada dokumen" di catatan rilis.

## Uji

```bash
python backend/manage.py test apps.core.tests.test_seed_document_capture
```

Uji mencakup penolakan pada nama basis data bukan tangkap, tanpa `DEBUG`, dan tanpa variabel lingkungan; kesesuaian `akun-contoh.json`; serta satu uji asap yang menjalankan seluruh pengisi data di basis data uji dengan pengaman dimatikan.

## Yang belum diisi

Data contoh belum mencakup stock opname Puskesmas dan penarikan kedaluwarsa Puskesmas, serta pembatalan penerimaan. Tambahkan bila layar terkait dibutuhkan.
