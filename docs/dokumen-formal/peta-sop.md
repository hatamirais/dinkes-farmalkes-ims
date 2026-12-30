# Peta SOP Instalasi Farmasi untuk IMS (DRAFT)

> DRAFT perencanaan. Bukan SOP resmi. Agen tidak mengisi nomor SOP, tanggal, pengesahan, atau dasar hukum; semua butir itu bertanda `[diisi pemilik]`. Seluruh nilai waktu pada kolom Mutu baku adalah **usulan** untuk dibahas pemilik proses. Status dan transisi diambil dari `models.py` dan `views.py` pada commit `2f66d91` (versi 2.5.0).

## Kerangka

Kerangka mengikuti Peraturan Menteri PAN-RB Nomor 35 Tahun 2012 (butir identitas dan tabel prosedur). Setiap SOP memuat 13 butir identitas, bagan peran, tabel kegiatan dengan Mutu baku (Kelengkapan, Waktu, Output), serta Keterkaitan, Peringatan, Kualifikasi Pelaksana, Peralatan, dan Pencatatan dan Pendataan. Sumber isi kegiatan adalah perilaku aplikasi pada kode; proses di luar aplikasi (pemusnahan fisik, berita acara) ditandai `[cek]`.

Kolom **Simbol** (`proses`, `keputusan`, `dokumen`) dan **Alur** (`-`, `opsional`, atau `Pertanyaan?; Ya: N; Tidak: M` dengan M berupa nomor kegiatan atau `selesai`) dipakai generator PDF untuk menggambar bagan alir lajur per pelaksana; keduanya tidak tampil di tabel kegiatan.

| Kode SOP | Judul | Modul inti | Kegiatan | Bab panduan |
|---|---|---|---|---|
| SOP-RCV | Penerimaan Barang di Gudang Instalasi Farmasi | receiving | 8 | T-SPJ-01, T-SPJ-02, T-SPJ-03, T-RCV-01, T-RCV-02, T-RCV-03, T-RCV-04, T-RCV-05 |
| SOP-DST | Distribusi dan Permintaan Barang (Permintaan Khusus Puskesmas) | distribution | 8 | T-PKM-02, T-PKM-03, T-DST-01, T-DST-02, T-DST-03, T-DST-04, T-DST-05, T-MOB-02 |
| SOP-ALK | Alokasi Barang ke Banyak Puskesmas | allocation | 6 | T-ALK-01, T-ALK-02, T-ALK-03, T-ALK-04 |
| SOP-RCL | Recall / Retur Barang | recall | 5 | T-RCL-01, T-RCL-02 |
| SOP-EXP | Pemusnahan Barang Kedaluwarsa | expired | 5 | T-EXP-01, T-EXP-02, T-EXP-03, T-EXP-04, T-MOB-02 |
| SOP-OPN | Stock Opname Gudang Instalasi Farmasi | stock_opname | 6 | T-OPN-01, T-OPN-02, T-OPN-03 |
| SOP-LPL | LPLPO Puskesmas (Laporan Pemakaian dan Lembar Permintaan Obat) | lplpo | 7 | T-PKM-05, T-LPL-01, T-LPL-02, T-LPL-03, T-LPL-04, T-LPL-05, T-LPL-06, T-DST-02, T-DST-03, T-DST-04, T-PKM-04 |
| SOP-PKM | Stok Awal dan Stock Opname Puskesmas | puskesmas | 9 | T-PKM-06, T-PKM-09, T-PKM-10, T-PKM-07, T-PKM-08, T-PKM-11 |
| SOP-USR | Pengelolaan Pengguna dan Delegasi Plh. Kepala Instalasi | users | 7 | T-USR-01, T-USR-02, T-USR-03, T-USR-04, T-USR-05 |
| SOP-MUT | Mutasi Lokasi (Pemindahan Stok Antar Lokasi Gudang) | stock | 4 | T-STK-04 |

Jumlah SOP: 10. Jumlah kegiatan prosedur: 65.

## SOP-RCV. Penerimaan Barang di Gudang Instalasi Farmasi

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Penerimaan Barang di Gudang Instalasi Farmasi |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Mutasi Lokasi (stok berpindah gudang); SOP Distribusi (barang keluar); Laporan Penerimaan Hibah dan Pengadaan |
| 10. Peringatan | Penerimaan hanya sesuai dokumen asal; selisih fisik dibahas sebelum dicatat; Jangan menghapus atau mengubah catatan transaksi lama; gunakan koreksi/pembalikan; Tanggal kedaluwarsa wajib bagi barang yang memerlukannya |
| 11. Kualifikasi pelaksana | Terlatih memakai aplikasi IMS (modul Penerimaan, SPJ); Memahami jenis sumber dana dan dokumen penerimaan; Berjenjang: Petugas Gudang operasional; Kepala menyetujui |
| 12. Peralatan | Komputer/ponsel terhubung internet; Akun IMS aktif; Pemindai atau kamera untuk lampiran (opsional); Rak/lokasi gudang berlabel |
| 13. Pencatatan dan pendataan | Nomor penerimaan (aturan penomoran Penerimaan); Lampiran dokumen di detail penerimaan; Laporan Penerimaan Hibah / Pengadaan; Kartu Stok |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang, Admin Umum, Kepala Instalasi / Plh..

Alur status (dari model): Penerimaan reguler langsung berstatus Terverifikasi (DRAFT dan SUBMITTED tidak dipakai pada jalur reguler). Rencana penerimaan dari SPJ: APPROVED > PARTIAL (Diterima Sebagian) > RECEIVED (Diterima Lengkap) > CLOSED; dapat CANCELLED.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Menyusun SPJ / pengadaan: pemasok, sumber dana, barang, jumlah, harga | Petugas Gudang / Admin Umum | proses | - | Dokumen pengadaan eksternal (bila ada) | 30 menit (usulan) | SPJ Draft | Opsional bila barang datang tanpa SPJ |
| 2 | Mengajukan SPJ; nomor internal terbit | Petugas Gudang / Admin Umum | dokumen | - | SPJ lengkap | 5 menit (usulan) | SPJ Diajukan bernomor | - |
| 3 | Memeriksa dan menyetujui SPJ | Kepala Instalasi / Plh. | proses | - | SPJ Diajukan | 1 hari kerja (usulan) | SPJ Disetujui; rencana penerimaan terbentuk | Persetujuan hanya Kepala/Admin/Plh. |
| 4 | Barang tiba: periksa fisik terhadap dokumen (jumlah, batch/lot, tanggal kedaluwarsa, kondisi) | Petugas Gudang | proses | - | Surat jalan/faktur, barang | 30 menit per pengiriman (usulan) | Hasil pemeriksaan fisik | Tolak barang yang tidak sesuai di luar aplikasi |
| 5 | Mencatat penerimaan (Terima Barang dari rencana atau Buat Penerimaan reguler); unggah lampiran | Petugas Gudang / Admin Umum | dokumen | - | Hasil pemeriksaan, lokasi simpan, harga satuan | 20 menit (usulan) | Penerimaan Terverifikasi bernomor; stok bertambah; transaksi masuk | Lapisan stok unik per barang-lokasi-batch-sumber dana-nomor sumber |
| 6 | Menyimpan barang sesuai lokasi yang dicatat | Petugas Gudang | proses | - | Lokasi gudang | 15 menit (usulan) | Barang di lokasi | FEFO saat pengeluaran |
| 7 | Menutup sisa rencana (bila sisa tidak akan datang) dengan alasan | Petugas Gudang / Admin Umum | proses | opsional | Alasan pembatalan | 10 menit (usulan) | Rencana ditutup | Dokumen SPJ: lewat amandemen |
| 8 | Mengoreksi atau membatalkan penerimaan salah catat (pembalikan ledger) | Petugas Gudang / Admin / Kepala | proses | opsional | Alasan | 15 menit (usulan) | Transaksi pembalik | Tidak mengubah riwayat |

Bab panduan terkait: T-SPJ-01, T-SPJ-02, T-SPJ-03, T-RCV-01, T-RCV-02, T-RCV-03, T-RCV-04, T-RCV-05.

Butir `[cek]`: Dasar hukum dan nomor SOP diisi pemilik; Tolok ukur waktu seluruhnya usulan.

## SOP-DST. Distribusi dan Permintaan Barang (Permintaan Khusus Puskesmas)

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Distribusi dan Permintaan Barang (Permintaan Khusus Puskesmas) |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Alokasi (distribusi massal); SOP LPLPO Puskesmas; SOP Penerimaan Barang |
| 10. Peringatan | Stok fisik berkurang hanya pada Konfirmasi Distribusi, bukan pada persetujuan; Dokumen bernomor tidak dihapus; nomor tidak dipakai ulang; Persetujuan hanya oleh Kepala/Admin atau Plh. yang sah |
| 11. Kualifikasi pelaksana | Memahami FEFO dan reservasi stok; Terlatih IMS modul Distribusi; Kepala: wewenang persetujuan; Plh.: surat penugasan |
| 12. Peralatan | Komputer/ponsel; Akun IMS; Printer untuk SBBK |
| 13. Pencatatan dan pendataan | Nomor distribusi; SBBK; Laporan Distribusi; Kartu Stok |

### Pelaksana dan status dokumen

Pelaksana: Operator Puskesmas, Kepala Instalasi / Plh., Petugas Gudang.

Alur status (dari model): Permintaan Puskesmas: DRAFT > SUBMITTED > APPROVED / REJECTED. Distribusi: DRAFT atau REJECTED > PREPARED (Siap untuk Diajukan) > SUBMITTED (Diajukan) > VERIFIED (Terverifikasi, stok tercadangkan) > DISTRIBUTED (Didistribusikan, stok berkurang). Penolakan oleh Kepala mengembalikan ke petugas (REJECTED).

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Membuat dan mengajukan Permintaan Barang | Operator Puskesmas | proses | - | Kebutuhan barang | 30 menit (usulan) | Permintaan Diajukan | - |
| 2 | Memeriksa dan menyetujui atau menolak Permintaan | Kepala Instalasi / Plh. | keputusan | Permintaan disetujui?; Ya: 3; Tidak: selesai | Permintaan Diajukan | 1 hari kerja (usulan) | Distribusi Permintaan Khusus Draft (bila disetujui) | Skop Persetujuan Permintaan Puskesmas |
| 3 | Menyusun distribusi: fasilitas, petugas, barang, batch | Petugas Gudang / Admin Umum | proses | - | Stok tersedia | 30 menit (usulan) | Distribusi Draft | Pilih batch sesuai FEFO |
| 4 | Menyatakan siap lalu mengajukan ke Kepala; nomor terbit | Petugas Gudang (yang ditugaskan) | dokumen | - | Dokumen lengkap | 10 menit (usulan) | Distribusi Diajukan bernomor | - |
| 5 | Menyetujui (verifikasi) dan mencadangkan stok, atau mengembalikan ke petugas | Kepala Instalasi / Plh. | keputusan | Distribusi disetujui?; Ya: 6; Tidak: 3 | Distribusi Diajukan | 1 hari kerja (usulan) | Terverifikasi dan reserved; atau Ditolak | Dapat lewat ponsel (IMS Mobile) |
| 6 | Menyiapkan fisik barang, mengemas, dan mendistribusikan; cetak SBBK | Petugas Gudang | dokumen | - | Distribusi Terverifikasi | 1 jam (usulan) | Didistribusikan; stok fisik berkurang; SBBK dicetak | Konfirmasi Distribusi tidak dapat dibatalkan |
| 7 | Menyerahkan barang beserta SBBK ke Puskesmas | Petugas Gudang | proses | - | SBBK | Sesuai jadwal pengantaran (usulan) | SBBK diterima | - |
| 8 | Puskesmas mengonfirmasi penerimaan | Operator Puskesmas | proses | - | Barang dan SBBK | 30 menit (usulan) | Konfirmasi Terkonfirmasi | Lihat SOP-LPL |

Bab panduan terkait: T-PKM-02, T-PKM-03, T-DST-01, T-DST-02, T-DST-03, T-DST-04, T-DST-05, T-MOB-02.

## SOP-ALK. Alokasi Barang ke Banyak Puskesmas

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Alokasi Barang ke Banyak Puskesmas |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Distribusi; SOP Penerimaan Barang |
| 10. Peringatan | Total alokasi tidak boleh melebihi stok tersedia; Distribusi anak tidak tampil di aplikasi mobile |
| 11. Kualifikasi pelaksana | Terlatih IMS modul Alokasi; Memahami prioritas program |
| 12. Peralatan | Komputer; Akun IMS |
| 13. Pencatatan dan pendataan | Nomor alokasi dan nomor distribusi anak; Laporan Distribusi - Alokasi |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang, Kepala Instalasi / Plh..

Alur status (dari model): Alokasi: DRAFT > SUBMITTED > APPROVED > PARTIALLY_FULFILLED (Sebagian Terpenuhi) > FULFILLED (Terpenuhi); penolakan mengembalikan ke DRAFT. Distribusi anak dibuat Terverifikasi saat persetujuan induk.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Menentukan barang dan fasilitas penerima | Petugas Gudang | proses | - | Rencana alokasi | 1 jam (usulan) | Matriks alokasi | - |
| 2 | Membuat alokasi lewat wizard 4 langkah dan menyimpan | Petugas Gudang / Admin Umum | proses | - | Matriks alokasi | 30 menit (usulan) | Alokasi Draft | - |
| 3 | Mengajukan alokasi; nomor terbit | Petugas Gudang / Admin Umum | proses | - | Alokasi lengkap | 5 menit (usulan) | Alokasi Diajukan | - |
| 4 | Menyetujui atau menolak | Kepala Instalasi / Plh. | keputusan | Alokasi disetujui?; Ya: 5; Tidak: 2 | Alokasi Diajukan | 1 hari kerja (usulan) | Disetujui + distribusi anak bernomor; atau Draft | Nomor anak terbit saat persetujuan |
| 5 | Menyiapkan tiap distribusi anak | Petugas Gudang | proses | - | Distribusi anak Terverifikasi | 30 menit per Puskesmas (usulan) | Siap kirim | - |
| 6 | Mendistribusikan tiap anak; cetak SBBK | Petugas Gudang | dokumen | - | Barang disiapkan | Sesuai jadwal (usulan) | Anak Didistribusikan; alokasi Sebagian Terpenuhi/Terpenuhi | - |

Bab panduan terkait: T-ALK-01, T-ALK-02, T-ALK-03, T-ALK-04.

## SOP-RCL. Recall / Retur Barang

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Recall / Retur Barang |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Pemusnahan Kedaluwarsa; SOP Distribusi |
| 10. Peringatan | Verifikasi mengurangi stok langsung dan tidak dapat dibatalkan; Jangan mengedarkan barang yang sedang direcall |
| 11. Kualifikasi pelaksana | Terlatih IMS modul Recall |
| 12. Peralatan | Komputer; Akun IMS |
| 13. Pencatatan dan pendataan | Nomor recall; Dokumen pemberitahuan penarikan; Kartu Stok |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang, Kepala Instalasi / Plh..

Alur status (dari model): Recall: DRAFT > SUBMITTED > VERIFIED (stok berkurang) > COMPLETED (Selesai). Recall terverifikasi tidak dapat mundur.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Menerima informasi penarikan (mutu/kebijakan) dan mengidentifikasi stok terdampak | Petugas Gudang | proses | - | Pemberitahuan penarikan | 30 menit (usulan) | Daftar barang/batch | - |
| 2 | Membuat dokumen recall dan mengajukan; nomor terbit | Petugas Gudang | dokumen | - | Alasan, barang, jumlah | 20 menit (usulan) | Recall Diajukan | - |
| 3 | Memverifikasi recall (stok berkurang) | Kepala Instalasi (skop Persetujuan Recall) | proses | - | Recall Diajukan | 1 hari kerja (usulan) | Recall Terverifikasi; transaksi keluar | Tidak ada pengganti Plh. untuk Recall (skop saja) |
| 4 | Melaksanakan penarikan/pengembalian fisik | Petugas Gudang | proses | - | Barang fisik | Sesuai kasus (usulan) | Barang keluar gudang | - |
| 5 | Menandai selesai | Petugas Gudang / Kepala | dokumen | - | Bukti penarikan | 10 menit (usulan) | Recall Selesai | - |

Bab panduan terkait: T-RCL-01, T-RCL-02.

Butir `[cek]`: Apakah Kepala atau Admin menandai Selesai.

## SOP-EXP. Pemusnahan Barang Kedaluwarsa

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Pemusnahan Barang Kedaluwarsa |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Recall; Laporan Kadaluarsa dan Laporan Audit Kedaluwarsa |
| 10. Peringatan | Verifikasi langsung mengurangi stok; Pemusnahan fisik di luar aplikasi mengikuti ketentuan resmi |
| 11. Kualifikasi pelaksana | Terlatih IMS modul Kedaluwarsa; Memahami ketentuan pemusnahan |
| 12. Peralatan | Komputer/ponsel; Akun IMS; Printer |
| 13. Pencatatan dan pendataan | Nomor dokumen kedaluwarsa; Laporan Audit Kedaluwarsa (CSV/Cetak) |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang, Kepala Instalasi / Plh..

Alur status (dari model): Dokumen kedaluwarsa: DRAFT > SUBMITTED > VERIFIED (stok berkurang) > DISPOSED (tampil 'Keluar dari Stock').

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Memantau barang mendekati/melewati kedaluwarsa (horizon 90 hari) | Petugas Gudang | proses | - | Pemantauan Kedaluwarsa | Mingguan (usulan) | Daftar batch | - |
| 2 | Membuat dokumen dari pilihan; lengkapi dan ajukan; nomor terbit | Petugas Gudang | dokumen | - | Daftar batch terpilih | 20 menit (usulan) | Dokumen Diajukan | - |
| 3 | Memverifikasi dokumen (stok berkurang) | Kepala Instalasi / Plh. (juga lewat ponsel) | proses | - | Dokumen Diajukan | 1 hari kerja (usulan) | Terverifikasi; transaksi keluar | Tidak dapat kembali ke Draft |
| 4 | Melaksanakan pemusnahan fisik sesuai ketentuan | Petugas Gudang (dengan saksi sesuai ketentuan) | proses | - | Berita acara fisik di luar aplikasi [cek] | Sesuai jadwal (usulan) | Barang dimusnahkan | - |
| 5 | Menandai Dimusnahkan; cetak dokumen | Petugas Gudang | dokumen | - | Bukti pemusnahan | 10 menit (usulan) | Status Keluar dari Stock | - |

Bab panduan terkait: T-EXP-01, T-EXP-02, T-EXP-03, T-EXP-04, T-MOB-02.

Butir `[cek]`: Berita acara pemusnahan dan saksi: prosedur resmi di luar aplikasi.

## SOP-OPN. Stock Opname Gudang Instalasi Farmasi

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Stock Opname Gudang Instalasi Farmasi |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Penerimaan; SOP Distribusi (stok berubah selama hitung) |
| 10. Peringatan | Selesai opname tidak mengubah stok; Hindari transaksi selama hitung |
| 11. Kualifikasi pelaksana | Terlatih IMS modul Stock Opname |
| 12. Peralatan | Komputer; Lembar hitung; Printer |
| 13. Pencatatan dan pendataan | Nomor opname; Cetak Opname dan Cetak Selisih |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang, Kepala Instalasi / Plh..

Alur status (dari model): Stock Opname IFK: DRAFT > IN_PROGRESS (Sedang Berjalan) > COMPLETED. Menyelesaikan opname TIDAK menyesuaikan stok atau ledger.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Merencanakan periode dan lokasi hitung | Petugas Gudang | proses | - | Jadwal | 30 menit (usulan) | Rencana hitung | - |
| 2 | Membuat opname dan menekan Mulai Opname; nomor terbit dan stok sistem dibekukan sebagai pembanding | Petugas Gudang | proses | - | Rencana | 10 menit (usulan) | Opname Sedang Berjalan | - |
| 3 | Menghitung fisik di lokasi | Petugas Gudang (tim) | proses | - | Lembar hitung | Sesuai volume (usulan) | Angka fisik | - |
| 4 | Memasukkan Hitung Fisik | Petugas Gudang | proses | - | Angka fisik | Sesuai volume (usulan) | Selisih tampil | - |
| 5 | Menyelesaikan opname; bila ada selisih perlu persetujuan Kepala | Petugas Gudang; Kepala Instalasi / Plh. untuk selisih | proses | - | Hitung lengkap | 1 hari kerja (usulan) | Opname Selesai | Hitung sama: skop operasional cukup |
| 6 | Mencetak Opname dan Selisih; tindak lanjut selisih | Petugas Gudang / Kepala | dokumen | - | Cetak | 15 menit (usulan) | Dokumen cetak | Tindak lanjut di luar aplikasi [cek] |

Bab panduan terkait: T-OPN-01, T-OPN-02, T-OPN-03.

Butir `[cek]`: Prosedur penyesuaian stok setelah selisih disetujui.

## SOP-LPL. LPLPO Puskesmas (Laporan Pemakaian dan Lembar Permintaan Obat)

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | LPLPO Puskesmas (Laporan Pemakaian dan Lembar Permintaan Obat) |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Distribusi; SOP Stock Opname dan Stok Awal Puskesmas; SOP Pengelolaan Pengguna dan Delegasi |
| 10. Peringatan | LPLPO dibuat berurutan dari Januari pada tahun server aktif; Opname Puskesmas bulan itu harus direkonsiliasi sebelum LPLPO dilanjutkan [cek]; Nomor LPLPO induk berada di luar sistem penomoran pusat |
| 11. Kualifikasi pelaksana | Operator terlatih IMS dan istilah LPLPO; PIC Gudang berhak LPLPO operasional |
| 12. Peralatan | Komputer; Akun IMS; Excel/LibreOffice untuk XLSX |
| 13. Pencatatan dan pendataan | LPLPO di IMS; Distribusi LPLPO; SBBK; Konfirmasi Penerimaan |

### Pelaksana dan status dokumen

Pelaksana: Operator Puskesmas, Petugas Gudang, Kepala Instalasi / Plh..

Alur status (dari model): LPLPO: DRAFT > SUBMITTED (Diajukan) > PIC_VERIFIED (Terverifikasi PIC) > APPROVED (Siap Distribusi; distribusi draft dibuat) > DISTRIBUTED > CLOSED (otomatis saat distribusi selesai). Penolakan: REJECTED_PUSKESMAS (Ditolak ke Puskesmas). Status REVIEWED dan REJECTED_PIC hanya kompatibilitas dokumen lama.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Memfinalisasi pemakaian rinci bulan berjalan pada hari terakhir bulan | Operator Puskesmas | proses | - | Catatan pemakaian, saldo awal terverifikasi | Sesuai jumlah barang (usulan) | Pemakaian final | - |
| 2 | Membuat LPLPO bulan itu dan melengkapinya (dapat lewat XLSX) | Operator Puskesmas | proses | - | Pemakaian final | 1 jam (usulan) | LPLPO Draft | - |
| 3 | Mengajukan LPLPO | Operator Puskesmas | proses | - | LPLPO lengkap | 5 menit (usulan) | LPLPO Diajukan | - |
| 4 | Memverifikasi awal atau menolak ke Puskesmas (alasan wajib) | Petugas Gudang (PIC) | keputusan | LPLPO sesuai?; Ya: 5; Tidak: 2 | LPLPO Diajukan | 1 hari kerja (usulan) | Terverifikasi PIC atau Ditolak ke Puskesmas | - |
| 5 | Meninjau dan mengisi Pemberian; Simpan & Buat Distribusi | Petugas Gudang (PIC) | dokumen | - | Stok tersedia | 1 jam (usulan) | LPLPO Siap Distribusi + distribusi draft | Lihat SOP-DST |
| 6 | Menyelesaikan distribusi (verifikasi Kepala, distribusikan, SBBK) | Kepala Instalasi / Plh.; Petugas Gudang | proses | - | Distribusi LPLPO | Sesuai SOP-DST (usulan) | LPLPO Ditutup otomatis | - |
| 7 | Mengonfirmasi penerimaan barang di Puskesmas | Operator Puskesmas | proses | - | Barang dan SBBK | 30 menit (usulan) | Konfirmasi Terkonfirmasi; masuk penerimaan LPLPO bulan berikut | - |

Bab panduan terkait: T-PKM-05, T-LPL-01, T-LPL-02, T-LPL-03, T-LPL-04, T-LPL-05, T-LPL-06, T-DST-02, T-DST-03, T-DST-04, T-PKM-04.

Butir `[cek]`: Rujukan dasar hukum LPLPO dari pemilik.

## SOP-PKM. Stok Awal dan Stock Opname Puskesmas

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Stok Awal dan Stock Opname Puskesmas |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP LPLPO Puskesmas; SOP Pengelolaan Pengguna dan Delegasi (hak per fasilitas) |
| 10. Peringatan | Penyusun dan peninjau saldo awal harus berbeda; Fasilitas tanpa saldo awal terverifikasi tidak dihitung sebagai stok nol dalam laporan; Hasil hitung disimpan dengan revisi; perubahan memerlukan pembukaan ulang berwenang |
| 11. Kualifikasi pelaksana | Peninjau: Petugas Gudang dengan skop LPLPO operasional dan hak peninjau Stock Opname fasilitas; Operator terlatih |
| 12. Peralatan | Komputer; CSV templat; Printer |
| 13. Pencatatan dan pendataan | Dokumen saldo awal; Revisi hitungan dan tindakan; Laporan Puskesmas |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang, Operator Puskesmas.

Alur status (dari model): Saldo awal: DRAFT (Pratinjau) > SUBMITTED (Menunggu verifikasi) > POSTED (Diposting) / REJECTED / CANCELLED. Opname Puskesmas: COUNTING (Penghitungan) > CLOSED_OPEN (Ditutup dengan selisih) > RECONCILED (Direkonsiliasi). Tindakan: ADJUST, RECEIPT, REVERSE, REOPEN.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Penyusun mengunduh templat dan menyiapkan CSV saldo awal Puskesmas | Petugas Gudang (penyusun) | proses | - | Data stok awal | 1 jam (usulan) | Berkas CSV | - |
| 2 | Memvalidasi dan pratinjau; ajukan untuk verifikasi (berlaku 24 jam) | Petugas Gudang (penyusun) | proses | - | CSV | 20 menit (usulan) | Saldo Menunggu verifikasi | - |
| 3 | Peninjau berbeda memeriksa lalu Verifikasi dan Posting atau Tolak | Petugas Gudang (peninjau) | keputusan | Saldo awal disetujui?; Ya: 4; Tidak: selesai | Pratinjau | 30 menit (usulan) | Saldo Diposting atau Ditolak | Penyusun dan peninjau tidak boleh orang yang sama |
| 4 | Operator memulai Stock Opname Puskesmas untuk bulan tertentu | Operator Puskesmas | proses | - | Saldo awal terverifikasi | 10 menit (usulan) | Hitungan Penghitungan | - |
| 5 | Menghitung dan mencatat hasil hitung per lokasi dengan waktu hitung aktual | Operator Puskesmas | proses | - | Barang di Puskesmas | Sesuai volume (usulan) | Hasil hitung | - |
| 6 | Menutup hasil hitung | Operator Puskesmas (tanpa selisih) / peninjau Gudang (dengan selisih) | proses | - | Perbandingan bersih dari hambatan | 15 menit (usulan) | Ditutup / Ditutup dengan selisih | Peninjau ditugaskan per fasilitas |
| 7 | Mengajukan tindakan rekonsiliasi atas selisih dan bukti | Operator Puskesmas | proses | - | Bukti | 20 menit (usulan) | Permintaan tindakan | - |
| 8 | Meninjau dan memutuskan tindakan | Petugas Gudang peninjau (berbeda dari pengusul) | keputusan | Tindakan disetujui?; Ya: 9; Tidak: 7 | Permintaan dan bukti | 30 menit (usulan) | Disetujui/ditolak; Direkonsiliasi | - |
| 9 | Mencetak revisi hitungan | Operator Puskesmas / Gudang | dokumen | - | - | 5 menit (usulan) | Cetak revisi | - |

Bab panduan terkait: T-PKM-06, T-PKM-09, T-PKM-10, T-PKM-07, T-PKM-08, T-PKM-11.

Butir `[cek]`: Jalur pembukaan ulang (REOPEN) tidak dibahas.

## SOP-USR. Pengelolaan Pengguna dan Delegasi Plh. Kepala Instalasi

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Pengelolaan Pengguna dan Delegasi Plh. Kepala Instalasi |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | Semua SOP yang memakai persetujuan Plh. |
| 10. Peringatan | Jabatan Admin hanya dibuat lewat server; Delegasi tidak memberi akses pengaturan atau manajemen pengguna; Operator Puskesmas tidak dapat menjadi Plh. |
| 11. Kualifikasi pelaksana | Admin terlatih; Kepala memegang wewenang |
| 12. Peralatan | Komputer; Akun IMS |
| 13. Pencatatan dan pendataan | Daftar pengguna; Riwayat Delegasi Wewenang; catatan pelaksanaan wewenang bertanda 'Plh. Kepala Instalasi' |

### Pelaksana dan status dokumen

Pelaksana: Admin, Kepala Instalasi / Plh..

Alur status (dari model): Pengguna: aktif/nonaktif; akun aktif tidak dapat dihapus. Delegasi: terjadwal > aktif > berakhir atau dicabut.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Menerima permintaan akun (jabatan, fasilitas) | Admin | proses | - | Surat/permintaan tertulis [cek] | 15 menit (usulan) | Data pengguna | - |
| 2 | Membuat akun (atau impor CSV, maks 25) | Admin | proses | - | Data pengguna | 10 menit (usulan) | Akun aktif | - |
| 3 | Menyerahkan kata sandi awal secara aman | Admin | proses | - | - | 5 menit (usulan) | Pengguna dapat masuk | Pengguna wajib mengubah kata sandi |
| 4 | Mengubah akses modul bila perlu | Admin | proses | opsional | Persetujuan atasan | 10 menit (usulan) | Akses sesuai | Reset ke Default tersedia |
| 5 | Menonaktifkan akun yang tidak dipakai; reset sandi bila lupa | Admin | proses | opsional | Permintaan | 10 menit (usulan) | Akun nonaktif / sandi baru | Tidak dapat menghapus diri sendiri |
| 6 | Menugaskan Plh. Kepala Instalasi (modul, durasi, dasar surat tugas) | Kepala Instalasi / Admin | proses | opsional | Surat tugas | 15 menit (usulan) | Delegasi terjadwal/aktif | Hanya Admin Umum atau Petugas Gudang aktif |
| 7 | Mencabut delegasi bila perlu (alasan) | Kepala Instalasi / Admin | proses | opsional | Alasan | 5 menit (usulan) | Delegasi dicabut | Plh. kehilangan wewenang seketika |

Bab panduan terkait: T-USR-01, T-USR-02, T-USR-03, T-USR-04, T-USR-05.

## SOP-MUT. Mutasi Lokasi (Pemindahan Stok Antar Lokasi Gudang)

### Identitas (13 butir)

| Butir | Isi |
|---|---|
| 1. Logo dan nama instansi | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat (logo: berkas dari pemilik) |
| 2. Nomor SOP | [diisi pemilik] |
| 3. Tanggal pembuatan | [diisi pemilik] |
| 4. Tanggal revisi | [diisi pemilik] |
| 5. Tanggal efektif | [diisi pemilik] |
| 6. Disahkan oleh | [diisi pemilik] |
| 7. Judul SOP | Mutasi Lokasi (Pemindahan Stok Antar Lokasi Gudang) |
| 8. Dasar hukum | [diisi pemilik] |
| 9. Keterkaitan | SOP Stock Opname; SOP Penerimaan |
| 10. Peringatan | Mutasi selesai tidak dapat dibatalkan; Lokasi tujuan harus aktif dan berbeda |
| 11. Kualifikasi pelaksana | Terlatih IMS modul Stok |
| 12. Peralatan | Komputer |
| 13. Pencatatan dan pendataan | Nomor mutasi; Kartu Stok |

### Pelaksana dan status dokumen

Pelaksana: Petugas Gudang.

Alur status (dari model): Mutasi: DRAFT > COMPLETED (Selesai). Nomor terbit saat Selesaikan Mutasi.

### Prosedur

| No | Kegiatan | Pelaksana | Simbol | Alur | Kelengkapan | Waktu (usulan) | Output | Keterangan |
|---|---|---|---|---|---|---|---|---|
| 1 | Menentukan barang dan lokasi tujuan | Petugas Gudang | proses | - | Rencana tata letak | 15 menit (usulan) | Rencana | - |
| 2 | Membuat mutasi dan menyimpan draft | Petugas Gudang | dokumen | - | Stok di lokasi asal | 10 menit (usulan) | Mutasi Draft | - |
| 3 | Memindahkan fisik barang | Petugas Gudang | proses | - | Draft mutasi | Sesuai volume (usulan) | Barang di lokasi baru | - |
| 4 | Selesaikan Mutasi (tidak dapat dibatalkan) | Petugas Gudang | dokumen | - | Konfirmasi | 5 menit (usulan) | Mutasi Selesai bernomor; stok berpindah | - |

Bab panduan terkait: T-STK-04.

## Pertanyaan terbuka SOP

1. Pemilik menetapkan nomor, tanggal, pengesahan, dan dasar hukum tiap SOP.
2. Tolok ukur waktu seluruhnya usulan dan perlu dikonfirmasi dengan pelaksana.
3. Proses luar aplikasi: pemusnahan fisik dan saksi, penyesuaian stok setelah selisih opname IFK, pengantaran barang ke Puskesmas, penolakan fisik barang saat penerimaan.
4. SOP Mutasi Lokasi ditambahkan atas inisiatif agen (9 SOP wajib ditambah 1); pemilik dapat menolaknya.
5. Apakah SOP LPLPO dan SOP Distribusi digabung dalam satu dokumen SOP pada terbitan resmi?