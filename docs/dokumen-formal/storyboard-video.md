# Storyboard Video Panduan IMS (DRAFT)

> DRAFT perencanaan. Bukan naskah final. Narasi memakai suara sintetis lokal (sherpa-onnx); setiap video wajib berlabel "suara sintetis". Aplikasi hanya mengelola logistik dan persediaan barang kesehatan; tidak ada nasihat medis atau dosis dalam narasi.

## Aturan yang dipakai

- Satu bab video per bab tugas panduan (ID sama). Satu langkah satu tindakan; nomor lencana = nomor langkah.
- Kalimat `teks` paling banyak 84 karakter; `langkah` paling banyak 56 karakter; `fokus` = label kotak pada manifest tangkapan layar (sama dengan label di `screens.json`).
- Kecepatan baca: durasi kalimat = karakter / 13 + 0,8 detik, sehingga teks tampil dengan kerapatan paling banyak 14 karakter per detik (profil lansia, di bawah batas umum 17).
- `bacaan` adalah ejaan untuk TTS (singkatan dieja, mis. LPLPO menjadi "el pe el pe o").
- Tiap adegan 2 sampai 4 kalimat. Adegan `layar` memakai tangkapan `UI-NNN-...` dari `screens.json`. Adegan `kartu` membuka tiap bab dan `penutup` menutup.
- Kalimat yang ditandai `[MED]` memuat istilah bernuansa medis. Aplikasi ini bukan konten medis: `jenisKonten` diusulkan `umum` (logistik). Untuk bab yang memuat istilah label seperti Terapi Obat (T-ITM-02), diusulkan `kesehatan` dengan kalimat tetap berupa petunjuk menu, bukan saran klinis. Nilai `medis` tidak dipakai (ditolak TTS lokal).
- Kalimat yang dipotong otomatis dari teks panduan ditandai `[pangkas]` dan harus ditulis ulang manual sebelum produksi.
- Storyboard ini rancangan tahap 1. Naskah produksi yang dipakai video ada di `tools/dokumen-formal/video/skrip/*.json`; di sana semua kalimat `[pangkas]` sudah ditulis ulang dan episode dibagi ulang menjadi 14 episode.

## Ringkasan durasi

| Bagian | Bab | Jumlah bab | Perkiraan durasi |
|---|---|---|---|
| Bagian 1. Dasar untuk semua pengguna | T-GEN-01 dan lainnya | 3 | 2.8 menit |
| Bagian 2. Admin dan Kepala Instalasi | T-SET-01 dan lainnya | 13 | 9.8 menit |
| Bagian 3. Petugas Gudang dan Admin Umum | T-ITM-01 dan lainnya | 36 | 24.6 menit |
| Bagian 4. Auditor dan laporan | T-EXP-04 dan lainnya | 4 | 2.1 menit |
| Bagian 5. Operator Puskesmas | T-PKM-01 dan lainnya | 12 | 9.2 menit |
| Bagian 6. IMS Mobile | T-MOB-01 dan lainnya | 2 | 1.4 menit |
| **Total** | | 70 | **50 menit (0.8 jam)** |

Jumlah adegan: 293. Jumlah kalimat narasi: 613. Kalimat bertanda `[pangkas]`: 74. Kalimat bertanda `[MED]`: 0.

Durasi sudah termasuk jeda 1,0 detik per adegan. Estimasi kasar; durasi akhir ditentukan keluaran TTS.

## Usulan jenisKonten

| Bab | jenisKonten | Alasan |
|---|---|---|
| T-ITM-02 | kesehatan | Memuat istilah label (mis. Terapi Obat) atau kata terkait obat; hanya petunjuk menu, tanpa saran klinis atau dosis |
| Semua bab lain | umum | Petunjuk memakai aplikasi logistik dan persediaan; tidak ada konten medis |

## Kalimat yang ditandai [MED]

- Tidak ada kalimat narasi yang memuat kata obat, dosis, terapi, pasien, resep, vaksin, klinis, atau medis. Pengecualian: label layar `Terapi Obat` pada T-ITM-02 hanya disebut sebagai nama kolom bila perlu.

## Bagian 1. Dasar untuk semua pengguna

### T-GEN-01 Masuk ke aplikasi dan keluar (perkiraan 54 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 1. Masuk ke aplikasi dan keluar. | Bab 1. Masuk ke aplikasi dan keluar. | - | - | 3.6 |
| 1.2 |  |  | Tujuan: Masuk ke IMS dengan akun sendiri, mengenali pesan galat masuk. | Tujuan: Masuk ke i em es dengan akun sendiri, mengenali pesan galat masuk. | - | - | 6.2 |
| 2.1 | layar | `UI-001-login` | Buka alamat aplikasi. Halaman masuk tampil. | Buka alamat aplikasi. Halaman masuk tampil. | Kolom Nama Pengguna | 1. Buka alamat aplikasi. Halaman Selamat Datang tampil | 4.1 |
| 2.2 |  |  | Ketik nama pengguna Anda pada kolom Nama Pengguna. | Ketik nama pengguna Anda pada kolom Nama Pengguna. | Kolom Nama Pengguna | 2. Ketik nama pengguna Anda pada kolom Nama Pengguna | 4.6 |
| 2.3 |  |  | Ketik kata sandi pada kolom Kata Sandi. [pangkas] | Ketik kata sandi pada kolom Kata Sandi. | Kolom Kata Sandi | 3. Ketik kata sandi pada kolom Kata Sandi. Tekan ikon mata | 3.8 |
| 2.4 |  |  | Tekan tombol Masuk. | Tekan tombol Masuk. | Tombol Masuk | 4. Tekan tombol Masuk | 2.3 |
| 3.1 | layar | `UI-004-dasbor-gudang` | Anda berada di halaman Dashboard. | Anda berada di halaman Dashboard. | - | - | 3.3 |
| 3.2 |  |  | Setelah berhasil, dashboard tampil. Untuk keluar, buka menu nama Anda di kanan atas. [pangkas] | Setelah berhasil, dashboard tampil. Untuk keluar, buka menu nama Anda di kanan atas. | Menu pengguna | 5. Setelah berhasil, Dashboard tampil. Untuk keluar | 7.3 |
| 4.1 | layar | `UI-006-menu-pengguna` | Anda berada di halaman Menu pengguna. | Anda berada di halaman Menu pengguna. | - | - | 3.6 |
| 4.2 |  |  | Pilih Keluar. | Pilih Keluar. | Menu Keluar | 6. Pilih Keluar | 1.8 |
| 5.1 | penutup | - | Dashboard tampil dan menu samping menyesuaikan jabatan Anda. | Dashboard tampil dan menu samping menyesuaikan jabatan Anda. | - | - | 5.4 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-GEN-02 Mengubah kata sandi sendiri (perkiraan 56 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 2. Mengubah kata sandi sendiri. | Bab 2. Mengubah kata sandi sendiri. | - | - | 3.5 |
| 1.2 |  |  | Tujuan: Mengganti kata sandi akun sendiri sesuai kebijakan sandi sistem. | Tujuan: Mengganti kata sandi akun sendiri sesuai kebijakan sandi sistem. | - | - | 6.3 |
| 2.1 | layar | `UI-006-menu-pengguna` | Anda berada di halaman Menu pengguna. | Anda berada di halaman Menu pengguna. | - | - | 3.6 |
| 2.2 |  |  | Buka menu nama Anda di kanan atas, pilih Ubah Kata Sandi. | Buka menu nama Anda di kanan atas, pilih Ubah Kata Sandi. | Menu Ubah Kata Sandi | 1. Buka menu nama Anda di kanan atas, pilih Ubah Kata Sandi | 5.2 |
| 3.1 | layar | `UI-007-ubah-sandi` | Ketik kata sandi lama pada Kata Sandi Lama. | Ketik kata sandi lama pada Kata Sandi Lama. | Kolom Kata Sandi Lama | 2. Ketik kata sandi lama pada Kata Sandi Lama | 4.1 |
| 3.2 |  |  | Ketik kata sandi baru pada Kata Sandi Baru. [pangkas] | Ketik kata sandi baru pada Kata Sandi Baru. | Kolom Kata Sandi Baru | 3. Ketik kata sandi baru pada Kata Sandi Baru. Minimal 10 | 4.1 |
| 3.3 |  |  | Ketik ulang kata sandi baru pada Konfirmasi Kata Sandi Baru. [pangkas] | Ketik ulang kata sandi baru pada Konfirmasi Kata Sandi Baru. | Kolom Konfirmasi Kata Sandi Baru | 4. Ketik ulang kata sandi baru pada Konfirmasi Kata Sandi | 5.4 |
| 3.4 |  |  | Tekan Simpan Kata Sandi Baru. | Tekan Simpan Kata Sandi Baru. | Tombol Simpan Kata Sandi Baru | 5. Tekan Simpan Kata Sandi Baru | 3.0 |
| 4.1 | layar | `UI-008-ubah-sandi-selesai` | Anda berada di halaman Kata Sandi Berhasil Diubah. | Anda berada di halaman Kata Sandi Berhasil Diubah. | - | - | 4.6 |
| 4.2 |  |  | Halaman Kata Sandi Berhasil Diubah tampil. | Halaman Kata Sandi Berhasil Diubah tampil. | Pesan sukses | 6. Halaman Kata Sandi Berhasil Diubah tampil | 4.0 |
| 5.1 | penutup | - | Halaman 'Kata Sandi Berhasil Diubah' tampil. | Halaman 'Kata Sandi Berhasil Diubah' tampil. | - | - | 4.2 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-GEN-03 Mengenal Dashboard, menu samping, dan lonceng notifikasi (perkiraan 57 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 3. Mengenal Dashboard, menu samping, dan lonceng notifikasi. | Bab 3. Mengenal Dashboard, menu samping, dan lonceng notifikasi. | - | - | 5.7 |
| 1.2 |  |  | Tujuan: Mengenali bagian layar utama agar mudah menemukan menu. | Tujuan: Mengenali bagian layar utama agar mudah menemukan menu. | - | - | 5.6 |
| 2.1 | layar | `UI-004-dasbor-gudang` | Menu di sisi kiri dikelompokkan: Menu Utama, Master Data, Transaksi. [pangkas] | Menu di sisi kiri dikelompokkan: Menu Utama, Master Data, Transaksi. | Menu samping | 1. Menu di sisi kiri dikelompokkan: Menu Utama | 6.0 |
| 2.2 |  |  | Bagian Transaksi Terakhir menampilkan mutasi stok terbaru. [pangkas] | Bagian Transaksi Terakhir menampilkan mutasi stok terbaru. | Tabel Transaksi Terakhir | 2. Bagian Transaksi Terakhir menampilkan mutasi stok | 5.3 |
| 2.3 |  |  | Bagian Aksi Cepat memuat pintasan ke Buat Penerimaan, Buat Permintaan Khusus. [pangkas] | Bagian Aksi Cepat memuat pintasan ke Buat Penerimaan, Buat Permintaan Khusus. | Kartu Aksi Cepat | 3. Bagian Aksi Cepat memuat pintasan ke Buat Penerimaan | 6.7 |
| 2.4 |  |  | Ikon lonceng menampilkan jumlah aktivitas yang perlu diperiksa. [pangkas] | Ikon lonceng menampilkan jumlah aktivitas yang perlu diperiksa. | Lonceng notifikasi | 4. Ikon lonceng menampilkan jumlah aktivitas yang perlu | 5.6 |
| 3.1 | layar | `UI-005-dasbor-puskesmas` | Anda berada di halaman Dashboard Puskesmas. | Anda berada di halaman Dashboard Puskesmas. | - | - | 4.1 |
| 3.2 |  |  | Operator Puskesmas melihat Dashboard Puskesmas: ringkasan LPLPO. [pangkas] | Operator Puskesmas melihat Dashboard Puskesmas: ringkasan el pe el pe o. | Ringkasan LPLPO Puskesmas | 5. Operator Puskesmas melihat Dashboard Puskesmas: | 5.7 |
| 4.1 | penutup | - | Anda dapat menemukan menu, pintasan, dan notifikasi. | Anda dapat menemukan menu, pintasan, dan notifikasi. | - | - | 4.8 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

## Bagian 2. Admin dan Kepala Instalasi

### T-SET-01 Mengatur identitas sistem (Pengaturan Umum) (perkiraan 39 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 4. Mengatur identitas sistem (Pengaturan Umum). | Bab 4. Mengatur identitas sistem (Pengaturan Umum). | - | - | 4.7 |
| 1.2 |  |  | Tujuan: Mengubah nama platform, nama fasilitas, alamat, telepon. | Tujuan: Mengubah nama platform, nama fasilitas, alamat, telepon. | - | - | 5.7 |
| 2.1 | layar | `UI-009-pengaturan-umum` | Buka menu Pengaturan lalu Umum di bagian Konfigurasi. | Buka menu Pengaturan lalu Umum di bagian Konfigurasi. | Kolom Platform label | 1. Buka menu Pengaturan lalu Umum di bagian Konfigurasi | 4.9 |
| 2.2 |  |  | Isi Platform label, Facility name, dan Header title. [pangkas] | Isi Platform label, Facility name, dan Header title. | Kolom Facility name | 2. Isi Platform label, Facility name | 4.8 |
| 2.3 |  |  | Bila perlu, pilih berkas gambar pada Logo. [pangkas] | Bila perlu, pilih berkas gambar pada Logo. | Kolom Logo | 3. Bila perlu, pilih berkas gambar pada Logo. Biarkan | 4.0 |
| 2.4 |  |  | Tekan Simpan Pengaturan Umum. | Tekan Simpan Pengaturan Umum. | Tombol Simpan Pengaturan Umum | 4. Tekan Simpan Pengaturan Umum | 3.0 |
| 3.1 | penutup | - | Pesan 'Pengaturan umum berhasil diperbarui.' tampil; nama. [pangkas] | Pesan 'Pengaturan umum berhasil diperbarui.' tampil; nama. | - | - | 5.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-SET-02 Mengatur format penomoran dokumen (perkiraan 43 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 5. Mengatur format penomoran dokumen. | Bab 5. Mengatur format penomoran dokumen. | - | - | 4.0 |
| 1.2 |  |  | Tujuan: Mengatur templat nomor resmi, periode reset urutan. | Tujuan: Mengatur templat nomor resmi, periode reset urutan. | - | - | 5.3 |
| 2.1 | layar | `UI-010-pengaturan-penomoran` | Buka Pengaturan, pilih Penomoran. [pangkas] | Buka Pengaturan, pilih Penomoran. | Baris aturan Penerimaan | 1. Buka Pengaturan, pilih Penomoran. Daftar aturan per | 3.3 |
| 2.2 |  |  | Ubah Template nomor. [pangkas] | Ubah Template nomor. | Kolom Template | 2. Ubah Template nomor. Hanya tanda {seq}, {year} | 2.3 |
| 2.3 |  |  | Pilih Reset urutan: Tidak pernah, Tahunan, atau Bulanan. | Pilih Reset urutan: Tidak pernah, Tahunan, atau Bulanan. | Pilihan Reset urutan | 3. Pilih Reset urutan: Tidak pernah, Tahunan, atau Bulanan | 5.1 |
| 2.4 |  |  | Isi Minimum digit urutan . | Isi Minimum digit urutan . | Kolom Minimum digit urutan | 4. Isi Minimum digit urutan  | 2.8 |
| 3.1 | layar | `UI-010-pengaturan-penomoran` | Anda berada di halaman Pengaturan Penomoran. | Anda berada di halaman Pengaturan Penomoran. | - | - | 4.2 |
| 3.2 |  |  | Tekan Simpan Pengaturan Penomoran. | Tekan Simpan Pengaturan Penomoran. | Tombol Simpan Pengaturan Penomoran | 5. Tekan Simpan Pengaturan Penomoran | 3.4 |
| 4.1 | penutup | - | Pesan 'Pengaturan penomoran berhasil diperbarui.' tampil. | Pesan 'Pengaturan penomoran berhasil diperbarui.' tampil. | - | - | 5.2 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-USR-01 Membuat akun pengguna baru (perkiraan 49 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 6. Membuat akun pengguna baru. | Bab 6. Membuat akun pengguna baru. | - | - | 3.4 |
| 1.2 |  |  | Tujuan: Menambahkan akun pengguna dengan jabatan. | Tujuan: Menambahkan akun pengguna dengan jabatan. | - | - | 4.6 |
| 2.1 | layar | `UI-011-pengguna-daftar` | Anda berada di halaman Manajemen Pengguna. | Anda berada di halaman Manajemen Pengguna. | - | - | 4.0 |
| 2.2 |  |  | Buka Manajemen Pengguna di bagian Administrasi, tekan Tambah Pengguna. [pangkas] | Buka Manajemen Pengguna di bagian Administrasi, tekan Tambah Pengguna. | Tombol Tambah Pengguna | 1. Buka Manajemen Pengguna di bagian Administrasi | 6.2 |
| 3.1 | layar | `UI-012-pengguna-tambah` | Isi Nama pengguna . | Isi Nama pengguna . | Kolom Nama pengguna | 2. Isi Nama pengguna  | 2.3 |
| 3.2 |  |  | Pilih Jabatan. | Pilih Jabatan. | Pilihan Jabatan | 3. Pilih Jabatan. Bila Operator Puskesmas, pilih Facility  | 1.9 |
| 3.3 |  |  | Isi Password dan konfirmasinya. [pangkas] | Isi Password dan konfirmasinya. | Kolom Password | 4. Isi Password dan konfirmasinya. Minimal 10 karakter | 3.2 |
| 3.4 |  |  | Buka tab Akses Modul. [pangkas] | Buka tab Akses Modul. | Tab Akses Modul | 5. Buka tab Akses Modul di bagian atas formulir Nilai awal mengikuti | 2.9 |
| 4.1 | layar | `UI-012-pengguna-tambah` | Anda berada di halaman Tambah Pengguna. | Anda berada di halaman Tambah Pengguna. | - | - | 3.8 |
| 4.2 |  |  | Tekan Simpan. | Tekan Simpan. | Tombol Simpan | 6. Tekan Simpan | 1.8 |
| 5.1 | penutup | - | Pesan 'User <nama> berhasil ditambahkan.' tampil dan pengguna muncul di daftar. | Pesan 'User <nama> berhasil ditambahkan.' tampil dan pengguna muncul di daftar. | - | - | 6.9 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-USR-02 Mengubah, menonaktifkan, mereset kata sandi, dan menghapus pengguna (perkiraan 80 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 7. Mengubah, menonaktifkan, mereset kata sandi, dan menghapus pengguna. | Bab 7. Mengubah, menonaktifkan, mereset kata sandi, dan menghapus pengguna. | - | - | 6.6 |
| 1.2 |  |  | Tujuan: Memelihara akun yang ada: memperbarui data, mengaktifkan. | Tujuan: Memelihara akun yang ada: memperbarui data, mengaktifkan. | - | - | 5.8 |
| 2.1 | layar | `UI-011-pengguna-daftar` | Anda berada di halaman Manajemen Pengguna. | Anda berada di halaman Manajemen Pengguna. | - | - | 4.0 |
| 2.2 |  |  | Pada daftar, cari pengguna lalu tekan Lihat Detail atau Edit. [pangkas] | Pada daftar, cari pengguna lalu tekan Lihat Detail atau Edit. | Tabel pengguna | 1. Pada daftar, cari pengguna lalu tekan Lihat Detail | 5.5 |
| 3.1 | layar | `UI-013-pengguna-detail` | Anda berada di halaman Detail Pengguna. | Anda berada di halaman Detail Pengguna. | - | - | 3.8 |
| 3.2 |  |  | Detail menampilkan profil, Akses Modul , dan Riwayat Delegasi Wewenang. [pangkas] | Detail menampilkan profil, Akses Modul , dan Riwayat Delegasi Wewenang. | Tombol Edit | 2. Detail menampilkan profil, Akses Modul | 6.3 |
| 4.1 | layar | `UI-014-pengguna-edit` | Ubah data atau akses modul, lalu tekan Simpan. [pangkas] | Ubah data atau akses modul, lalu tekan Simpan. | Tombol Simpan | 3. Ubah data atau akses modul | 4.3 |
| 4.2 |  |  | Untuk mengganti kata sandi pengguna, tekan Reset Password. [pangkas] | Untuk mengganti kata sandi pengguna, tekan Reset Password. | Tombol Reset Password | 4. Untuk mengganti kata sandi pengguna | 5.3 |
| 5.1 | layar | `UI-015-pengguna-reset-sandi` | Anda berada di halaman Reset Password (dialog). | Anda berada di halaman Reset Password (dialog). | - | - | 4.4 |
| 5.2 |  |  | Isi Password Baru dan Konfirmasi Password, lalu tekan Reset Password. [pangkas] | Isi Password Baru dan Konfirmasi Password, lalu tekan Reset Password. | Tombol Reset Password | 5. Isi Password Baru dan Konfirmasi Password | 6.1 |
| 6.1 | layar | `UI-016-pengguna-pilih-massal` | Anda berada di halaman Aksi massal pengguna. | Anda berada di halaman Aksi massal pengguna. | - | - | 4.2 |
| 6.2 |  |  | Untuk beberapa akun sekaligus, centang barisnya lalu pilih Aktifkan, Nonaktifkan. [pangkas] | Untuk beberapa akun sekaligus, centang barisnya lalu pilih Aktifkan, Nonaktifkan. | Tombol Nonaktifkan | 6. Untuk beberapa akun sekaligus, centang barisnya | 7.0 |
| 7.1 | penutup | - | Pesan sukses sesuai tindakan, misalnya 'User <nama> berhasil diperbarui.'. [pangkas] | Pesan sukses sesuai tindakan, misalnya 'User <nama> berhasil diperbarui.'. | - | - | 6.5 |
| 7.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-USR-03 Menambah banyak pengguna dengan impor CSV (perkiraan 52 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 8. Menambah banyak pengguna dengan impor CSV. | Bab 8. Menambah banyak pengguna dengan impor ce es ve. | - | - | 4.6 |
| 1.2 |  |  | Tujuan: Membuat hingga 25 akun sekaligus dari berkas CSV dengan pratinjau. | Tujuan: Membuat hingga 25 akun sekaligus dari berkas ce es ve dengan pratinjau. | - | - | 6.5 |
| 2.1 | layar | `UI-011-pengguna-daftar` | Anda berada di halaman Manajemen Pengguna. | Anda berada di halaman Manajemen Pengguna. | - | - | 4.0 |
| 2.2 |  |  | Pada Manajemen Pengguna tekan Import CSV. | Pada Manajemen Pengguna tekan Import ce es ve. | Tombol Import CSV | 1. Pada Manajemen Pengguna tekan Import CSV | 4.0 |
| 3.1 | layar | `UI-017-pengguna-import` | Unduh templat CSV dari halaman ini lalu isi sesuai panduan kolom. [pangkas] | Unduh templat ce es ve dari halaman ini lalu isi sesuai panduan kolom. | Tautan unduh template | 2. Unduh templat CSV dari halaman ini | 5.8 |
| 3.2 |  |  | Pilih berkas CSV yang sudah diisi, lalu tekan Validasi dan Pratinjau. [pangkas] | Pilih berkas ce es ve yang sudah diisi, lalu tekan Validasi dan Pratinjau. | Tombol Validasi dan Pratinjau | 3. Pilih berkas CSV yang sudah diisi | 6.1 |
| 4.1 | layar | `UI-018-pengguna-import-pratinjau` | Anda berada di halaman Pratinjau import pengguna. | Anda berada di halaman Pratinjau import pengguna. | - | - | 4.6 |
| 4.2 |  |  | Periksa pratinjau. [pangkas] | Periksa pratinjau. | Tombol Konfirmasi Import | 4. Periksa pratinjau. Bila benar | 2.2 |
| 5.1 | penutup | - | Pesan '<n> pengguna berhasil diimpor.' atau 'Import dibatalkan.'. | Pesan '<n> pengguna berhasil diimpor.' atau 'Import dibatalkan.'. | - | - | 5.8 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-USR-04 Memberi wewenang Plh. Kepala Instalasi (delegasi) (perkiraan 60 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 9. Memberi wewenang Plh. Kepala Instalasi (delegasi). | Bab 9. Memberi wewenang pelaksana harian Kepala Instalasi (delegasi). | - | - | 5.2 |
| 1.2 |  |  | Tujuan: Menugaskan Admin Umum atau Petugas Gudang sebagai Plh. | Tujuan: Menugaskan Admin Umum atau Petugas Gudang sebagai pelaksana harian | - | - | 5.6 |
| 2.1 | layar | `UI-019-delegasi-daftar` | Anda berada di halaman Delegasi Wewenang. | Anda berada di halaman Delegasi Wewenang. | - | - | 4.0 |
| 2.2 |  |  | Buka Delegasi Wewenang di bagian Administrasi, tekan Buat Delegasi. [pangkas] | Buka Delegasi Wewenang di bagian Administrasi, tekan Buat Delegasi. | Tombol Buat Delegasi | 1. Buka Delegasi Wewenang di bagian Administrasi | 6.0 |
| 3.1 | layar | `UI-020-delegasi-buat` | Pilih orangnya pada Pelaksana Harian. | Pilih orangnya pada Pelaksana Harian. | Pilihan Pelaksana Harian | 2. Pilih orangnya pada Pelaksana Harian | 3.6 |
| 3.2 |  |  | Centang satu atau lebih Modul yang Didelegasikan. | Centang satu atau lebih Modul yang Didelegasikan. | Pilihan Modul yang Didelegasikan | 3. Centang satu atau lebih Modul yang Didelegasikan | 4.6 |
| 3.3 |  |  | Pilih Durasi: 'Sampai waktu tertentu' atau 'Berlaku sampai dicabut'. [pangkas] | Pilih Durasi: 'Sampai waktu tertentu' atau 'Berlaku sampai dicabut'. | Pilihan Durasi | 4. Pilih Durasi: 'Sampai waktu tertentu' | 6.0 |
| 3.4 |  |  | Tulis Alasan / Dasar Penugasan, misalnya nomor surat tugas. [pangkas] | Tulis Alasan / Dasar Penugasan, misalnya nomor surat tugas. | Kolom Alasan | 5. Tulis Alasan / Dasar Penugasan | 5.3 |
| 4.1 | layar | `UI-020-delegasi-buat` | Anda berada di halaman Buat Delegasi Wewenang. | Anda berada di halaman Buat Delegasi Wewenang. | - | - | 4.3 |
| 4.2 |  |  | Tekan Simpan Delegasi. | Tekan Simpan Delegasi. | Tombol Simpan Delegasi | 6. Tekan Simpan Delegasi | 2.5 |
| 5.1 | penutup | - | Pesan '<n> delegasi wewenang berhasil dijadwalkan.'. | Pesan '<n> delegasi wewenang berhasil dijadwalkan.'. | - | - | 4.8 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-USR-05 Mencabut delegasi wewenang (perkiraan 36 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 10. Mencabut delegasi wewenang. | Bab 10. Mencabut delegasi wewenang. | - | - | 3.5 |
| 1.2 |  |  | Tujuan: Mengakhiri lebih awal delegasi yang masih aktif atau terjadwal. | Tujuan: Mengakhiri lebih awal delegasi yang masih aktif atau terjadwal. | - | - | 6.3 |
| 2.1 | layar | `UI-019-delegasi-daftar` | Anda berada di halaman Delegasi Wewenang. | Anda berada di halaman Delegasi Wewenang. | - | - | 4.0 |
| 2.2 |  |  | Pada Delegasi Wewenang, cari delegasi lalu tekan Cabut. | Pada Delegasi Wewenang, cari delegasi lalu tekan Cabut. | Tombol Cabut | 1. Pada Delegasi Wewenang, cari delegasi lalu tekan Cabut | 5.0 |
| 3.1 | layar | `UI-021-delegasi-cabut` | Tulis Alasan Pencabutan. | Tulis Alasan Pencabutan. | Kolom Alasan Pencabutan | 2. Tulis Alasan Pencabutan | 2.6 |
| 3.2 |  |  | Tekan Cabut Delegasi. | Tekan Cabut Delegasi. | Tombol Cabut Delegasi | 3. Tekan Cabut Delegasi | 2.4 |
| 4.1 | penutup | - | Pesan 'Delegasi wewenang berhasil dicabut.' tampil. | Pesan 'Delegasi wewenang berhasil dicabut.' tampil. | - | - | 4.7 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-SPJ-02 Menyetujui SPJ atau amandemen (perkiraan 30 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 26. Menyetujui SPJ atau amandemen. | Bab 26. Menyetujui es pe je atau amandemen. | - | - | 3.7 |
| 1.2 |  |  | Tujuan: Memberi persetujuan sehingga rencana penerimaan terbentuk. | Tujuan: Memberi persetujuan sehingga rencana penerimaan terbentuk. | - | - | 5.9 |
| 2.1 | layar | `UI-047-spj-detail` | Buka detail SPJ berstatus Diajukan, periksa isi. | Buka detail es pe je berstatus Diajukan, periksa isi. | Tabel barang | 1. Buka detail SPJ berstatus Diajukan, periksa isi | 4.5 |
| 2.2 |  |  | Tekan Setujui. | Tekan Setujui. | Tombol Setujui | 2. Tekan Setujui | 1.9 |
| 3.1 | penutup | - | Status Disetujui; satu rencana penerimaan terbuka terbentuk/ tersinkron; stok belum. [pangkas] | Status Disetujui; satu rencana penerimaan terbuka terbentuk/ tersinkron; stok belum. | - | - | 7.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-03 Menyetujui atau mengembalikan distribusi (perkiraan 33 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 30. Menyetujui atau mengembalikan distribusi. | Bab 30. Menyetujui atau mengembalikan distribusi. | - | - | 4.6 |
| 1.2 |  |  | Tujuan: Kepala atau Plh. | Tujuan: Kepala atau pelaksana harian | - | - | 2.6 |
| 2.1 | layar | `UI-054-dist-detail-diajukan` | Buka dokumen Diajukan dan periksa barang serta jumlah. | Buka dokumen Diajukan dan periksa barang serta jumlah. | Tabel barang | 1. Buka dokumen Diajukan dan periksa barang serta jumlah | 5.0 |
| 2.2 |  |  | Tekan Setujui untuk mencadangkan stok. | Tekan Setujui untuk mencadangkan stok. | Tombol Setujui | 2. Tekan Setujui untuk mencadangkan stok | 3.7 |
| 2.3 |  |  | Atau tekan Kembalikan ke Petugas dan setujui konfirmasi. | Atau tekan Kembalikan ke Petugas dan setujui konfirmasi. | Tombol Kembalikan ke Petugas | 3. Atau tekan Kembalikan ke Petugas | 4.5 |
| 3.1 | penutup | - | Status Terverifikasi dan stok tercadangkan ; stok fisik belum berkurang. | Status Terverifikasi dan stok tercadangkan ; stok fisik belum berkurang. | - | - | 6.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-ALK-02 Mengajukan, menyetujui, atau menolak alokasi (perkiraan 41 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 37. Mengajukan, menyetujui, atau menolak alokasi. | Bab 37. Mengajukan, menyetujui, atau menolak alokasi. | - | - | 4.9 |
| 1.2 |  |  | Tujuan: Mengajukan alokasi dan memutuskan persetujuannya. | Tujuan: Mengajukan alokasi dan memutuskan persetujuannya. | - | - | 5.2 |
| 2.1 | layar | `UI-066-alokasi-detail-draft` | Anda berada di halaman Detail Alokasi (Draft). | Anda berada di halaman Detail Alokasi (Draft). | - | - | 4.3 |
| 2.2 |  |  | Petugas menekan Ajukan pada detail alokasi . | Petugas menekan Ajukan pada detail alokasi . | Tombol Ajukan | 1. Petugas menekan Ajukan pada detail alokasi  | 4.2 |
| 3.1 | layar | `UI-067-alokasi-detail-diajukan` | Kepala memeriksa matriks lalu menekan Setujui. | Kepala memeriksa matriks lalu menekan Setujui. | Tombol Setujui | 2. Kepala memeriksa matriks lalu menekan Setujui | 4.3 |
| 3.2 |  |  | Atau Tolak; alokasi kembali ke Draft. | Atau Tolak; alokasi kembali ke Draft. | Tombol Tolak | 3. Atau Tolak; alokasi kembali ke Draft | 3.6 |
| 4.1 | penutup | - | Disetujui: distribusi anak per Puskesmas dibuat berstatus Terverifikasi dengan. [pangkas] | Disetujui: distribusi anak per Puskesmas dibuat berstatus Terverifikasi dengan. | - | - | 6.9 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCL-02 Memverifikasi recall dan menandainya selesai (perkiraan 39 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 41. Memverifikasi recall dan menandainya selesai. | Bab 41. Memverifikasi recall dan menandainya selesai. | - | - | 4.9 |
| 1.2 |  |  | Tujuan: Memverifikasi (stok berkurang) dan menutup recall. | Tujuan: Memverifikasi (stok berkurang) dan menutup recall. | - | - | 5.3 |
| 2.1 | layar | `UI-072-recall-detail-diajukan` | Anda berada di halaman Detail Recall (Diajukan). | Anda berada di halaman Detail Recall (Diajukan). | - | - | 4.5 |
| 2.2 |  |  | Periksa barang lalu tekan Verifikasi. | Periksa barang lalu tekan Verifikasi. | Tombol Verifikasi | 1. Periksa barang lalu tekan Verifikasi | 3.6 |
| 3.1 | layar | `UI-073-recall-detail-verifikasi` | Anda berada di halaman Detail Recall (Terverifikasi). | Anda berada di halaman Detail Recall (Terverifikasi). | - | - | 4.9 |
| 3.2 |  |  | Setelah proses fisik selesai, tekan Tandai Selesai. | Setelah proses fisik selesai, tekan Tandai Selesai. | Tombol Tandai Selesai | 2. Setelah proses fisik selesai, tekan Tandai Selesai | 4.7 |
| 4.1 | penutup | - | Verifikasi mengurangi stok ; status Selesai. | Verifikasi mengurangi stok ; status Selesai. | - | - | 4.2 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-EXP-03 Memverifikasi dan menandai dimusnahkan (perkiraan 43 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 44. Memverifikasi dan menandai dimusnahkan. | Bab 44. Memverifikasi dan menandai dimusnahkan. | - | - | 4.4 |
| 1.2 |  |  | Tujuan: Mengeluarkan barang kedaluwarsa dari stok lalu mencatat pemusnahan. | Tujuan: Mengeluarkan barang kedaluwarsa dari stok lalu mencatat pemusnahan. | - | - | 6.6 |
| 2.1 | layar | `UI-078-exp-detail-diajukan` | Anda berada di halaman Detail Kedaluwarsa (Diajukan). | Anda berada di halaman Detail Kedaluwarsa (Diajukan). | - | - | 4.9 |
| 2.2 |  |  | Kepala memeriksa lalu menekan Verifikasi; stok berkurang. | Kepala memeriksa lalu menekan Verifikasi; stok berkurang. | Tombol Verifikasi | 1. Kepala memeriksa lalu menekan Verifikasi; stok berkurang | 5.2 |
| 3.1 | layar | `UI-079-exp-detail-verified` | Anda berada di halaman Detail Kedaluwarsa (Terverifikasi). | Anda berada di halaman Detail Kedaluwarsa (Terverifikasi). | - | - | 5.3 |
| 3.2 |  |  | Petugas menekan Tandai Dimusnahkan setelah pemusnahan fisik. [pangkas] | Petugas menekan Tandai Dimusnahkan setelah pemusnahan fisik. | Tombol Tandai Dimusnahkan | 2. Petugas menekan Tandai Dimusnahkan setelah pemusnahan | 5.4 |
| 4.1 | penutup | - | Verifikasi: transaksi keluar tercatat. | Verifikasi: transaksi keluar tercatat. | - | - | 3.7 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-03 Menyetujui atau menolak Permintaan Barang (perkiraan 41 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 56. Menyetujui atau menolak Permintaan Barang. | Bab 56. Menyetujui atau menolak Permintaan Barang. | - | - | 4.6 |
| 1.2 |  |  | Tujuan: Kepala menyetujui sehingga distribusi Permintaan Khusus Draft dibuat. | Tujuan: Kepala menyetujui sehingga distribusi Permintaan Khusus Draft dibuat. | - | - | 6.7 |
| 2.1 | layar | `UI-104-pkm-minta-detail-diajukan` | Periksa isi permintaan. | Periksa isi permintaan. | Tabel barang | 1. Periksa isi permintaan | 2.6 |
| 2.2 |  |  | Tekan Setujui Permintaan atau Tolak . | Tekan Setujui Permintaan atau Tolak . | Tombol Setujui Permintaan | 2. Tekan Setujui Permintaan atau Tolak  | 3.6 |
| 3.1 | layar | `UI-105-pkm-minta-detail-setuju` | Anda berada di halaman Detail Permintaan (Disetujui). | Anda berada di halaman Detail Permintaan (Disetujui). | - | - | 4.9 |
| 3.2 |  |  | Tekan Lihat Distribusi untuk melanjutkan di T-DST-02. | Tekan Lihat Distribusi untuk melanjutkan di T-DST-02. | Tombol Lihat Distribusi | 3. Tekan Lihat Distribusi untuk melanjutkan di T-DST-02 | 4.9 |
| 4.1 | penutup | - | Disetujui: distribusi Permintaan Khusus Draft dibuat untuk Puskesmas. | Disetujui: distribusi Permintaan Khusus Draft dibuat untuk Puskesmas. | - | - | 6.1 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

## Bagian 3. Petugas Gudang dan Admin Umum

### T-ITM-01 Mencari dan mengekspor daftar barang (perkiraan 36 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 11. Mencari dan mengekspor daftar barang. | Bab 11. Mencari dan mengekspor daftar barang. | - | - | 4.3 |
| 1.2 |  |  | Tujuan: Menemukan barang di master data dan mengunduh daftarnya. | Tujuan: Menemukan barang di master data dan mengunduh daftarnya. | - | - | 5.7 |
| 2.1 | layar | `UI-022-barang-daftar` | Buka Barang di bagian Master Data. | Buka Barang di bagian Master Data. | Tabel barang | 1. Buka Barang di bagian Master Data | 3.4 |
| 2.2 |  |  | Ketik nama atau kode pada kolom pencarian, lalu tekan Enter. [pangkas] | Ketik nama atau kode pada kolom pencarian, lalu tekan Enter. | Kolom pencarian | 2. Ketik nama atau kode pada kolom pencarian | 5.4 |
| 2.3 |  |  | Tekan Export XLSX untuk mengunduh daftar hasil pencarian. | Tekan Export eks el es eks untuk mengunduh daftar hasil pencarian. | Tombol Export XLSX | 3. Tekan Export XLSX untuk mengunduh daftar hasil pencarian | 4.8 |
| 3.1 | penutup | - | Daftar barang tersaring tampil; berkas unduhan tersimpan di komputer. | Daftar barang tersaring tampil; berkas unduhan tersimpan di komputer. | - | - | 6.1 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-ITM-02 Menambah barang baru (perkiraan 41 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 12. Menambah barang baru. | Bab 12. Menambah barang baru. | - | - | 3.0 |
| 1.2 |  |  | Tujuan: Mendaftarkan barang baru ke master data agar dapat dipakai pada penerimaan. | Tujuan: Mendaftarkan barang baru ke master data agar dapat dipakai pada penerimaan. | - | - | 7.2 |
| 2.1 | layar | `UI-022-barang-daftar` | Anda berada di halaman Daftar Barang. | Anda berada di halaman Daftar Barang. | - | - | 3.6 |
| 2.2 |  |  | Pada Barang tekan Tambah Barang. | Pada Barang tekan Tambah Barang. | Tombol Tambah Barang | 1. Pada Barang tekan Tambah Barang | 3.3 |
| 3.1 | layar | `UI-023-barang-tambah` | Isi Nama barang. | Isi Nama barang. | Kolom Nama barang | 2. Isi Nama barang. Kode barang dibuat otomatis oleh sistem | 2.0 |
| 3.2 |  |  | Pilih Satuan dan Kategori. [pangkas] | Pilih Satuan dan Kategori. | Pilihan Satuan | 3. Pilih Satuan dan Kategori. Bila belum ada | 2.8 |
| 3.3 |  |  | Atur Minimum stock bila perlu peringatan stok rendah. | Atur Minimum stock bila perlu peringatan stok rendah. | Kolom Minimum stock | 4. Atur Minimum stock bila perlu peringatan stok rendah | 4.9 |
| 3.4 |  |  | Tekan Simpan. | Tekan Simpan. | Tombol Simpan | 5. Tekan Simpan | 1.8 |
| 4.1 | penutup | - | Pesan sukses; barang muncul pada daftar dengan kode otomatis. | Pesan sukses; barang muncul pada daftar dengan kode otomatis. | - | - | 5.5 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-ITM-03 Mengubah atau menonaktifkan barang (perkiraan 45 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 13. Mengubah atau menonaktifkan barang. | Bab 13. Mengubah atau menonaktifkan barang. | - | - | 4.1 |
| 1.2 |  |  | Tujuan: Memperbaiki data barang atau menonaktifkannya (hapus lunak) agar tidak. | Tujuan: Memperbaiki data barang atau menonaktifkannya (hapus lunak) agar tidak. | - | - | 6.9 |
| 2.1 | layar | `UI-022-barang-daftar` | Anda berada di halaman Daftar Barang. | Anda berada di halaman Daftar Barang. | - | - | 3.6 |
| 2.2 |  |  | Cari barang lalu tekan Edit pada barisnya. | Cari barang lalu tekan Edit pada barisnya. | Tabel barang | 1. Cari barang lalu tekan Edit pada barisnya | 4.0 |
| 3.1 | layar | `UI-024-barang-edit` | Anda berada di halaman Ubah Barang. | Anda berada di halaman Ubah Barang. | - | - | 3.5 |
| 3.2 |  |  | Ubah data lalu tekan Simpan. | Ubah data lalu tekan Simpan. | Tombol Simpan | 2. Ubah data lalu tekan Simpan | 3.0 |
| 4.1 | layar | `UI-025-barang-hapus` | Anda berada di halaman Nonaktifkan Barang. | Anda berada di halaman Nonaktifkan Barang. | - | - | 4.0 |
| 4.2 |  |  | Untuk menonaktifkan, pilih Hapus pada barisnya lalu konfirmasi. [pangkas] | Untuk menonaktifkan, pilih Hapus pada barisnya lalu konfirmasi. | Tombol Hapus | 3. Untuk menonaktifkan, pilih Hapus pada barisnya | 5.6 |
| 5.1 | penutup | - | Barang diperbarui. | Barang diperbarui. | - | - | 2.2 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-STK-01 Melihat stok, mencari, dan mengekspor (perkiraan 33 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 14. Melihat stok, mencari, dan mengekspor. | Bab 14. Melihat stok, mencari, dan mengekspor. | - | - | 4.3 |
| 1.2 |  |  | Tujuan: Mengetahui jumlah fisik, cadangan (reserved), dan tersedia per barang. | Tujuan: Mengetahui jumlah fisik, cadangan (reserved), dan tersedia per barang. | - | - | 6.8 |
| 2.1 | layar | `UI-027-stok-daftar` | Buka Stok di bagian Master Data. | Buka Stok di bagian Master Data. | Tabel stok | 1. Buka Stok di bagian Master Data | 3.3 |
| 2.2 |  |  | Gunakan kolom pencarian atau filter lokasi untuk mempersempit daftar. [pangkas] | Gunakan kolom pencarian atau filter lokasi untuk mempersempit daftar. | Filter lokasi | 2. Gunakan kolom pencarian atau filter lokasi untuk | 6.1 |
| 2.3 |  |  | Tekan Unduh CSV untuk mengunduh hasil. | Tekan Unduh ce es ve untuk mengunduh hasil. | Tombol Unduh CSV | 3. Tekan Unduh CSV untuk mengunduh hasil | 3.8 |
| 3.1 | penutup | - | Stok tampil per lapisan . | Stok tampil per lapisan . | - | - | 2.7 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-STK-02 Membaca Kartu Stok dan mencetaknya (perkiraan 39 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 15. Membaca Kartu Stok dan mencetaknya. | Bab 15. Membaca Kartu Stok dan mencetaknya. | - | - | 4.1 |
| 1.2 |  |  | Tujuan: Menelusuri semua mutasi satu barang sepanjang waktu dan mencetak kartu stok. | Tujuan: Menelusuri semua mutasi satu barang sepanjang waktu dan mencetak kartu stok. | - | - | 7.3 |
| 2.1 | layar | `UI-028-kartu-stok-pilih` | Anda berada di halaman Kartu Stok (pilih barang). | Anda berada di halaman Kartu Stok (pilih barang). | - | - | 4.6 |
| 2.2 |  |  | Buka Kartu Stok di bagian Transaksi Stok, pilih barang. | Buka Kartu Stok di bagian Transaksi Stok, pilih barang. | Daftar barang | 1. Buka Kartu Stok di bagian Transaksi Stok, pilih barang | 5.0 |
| 3.1 | layar | `UI-029-kartu-stok-detail` | Periksa tabel mutasi dan saldo. | Periksa tabel mutasi dan saldo. | Tabel mutasi | 2. Periksa tabel mutasi dan saldo | 3.2 |
| 3.2 |  |  | Tekan Cetak untuk halaman cetak. | Tekan Cetak untuk halaman cetak. | Tombol Cetak | 3. Tekan Cetak untuk halaman cetak | 3.3 |
| 4.1 | penutup | - | Kartu stok barang tampil dan siap dicetak. | Kartu stok barang tampil dan siap dicetak. | - | - | 4.0 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-STK-03 Melihat Log Transaksi stok (perkiraan 28 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 16. Melihat Log Transaksi stok. | Bab 16. Melihat Log Transaksi stok. | - | - | 3.5 |
| 1.2 |  |  | Tujuan: Memeriksa catatan transaksi stok (ledger) tanpa dapat mengubahnya. | Tujuan: Memeriksa catatan transaksi stok (ledger) tanpa dapat mengubahnya. | - | - | 6.5 |
| 2.1 | layar | `UI-030-log-transaksi` | Buka Log Transaksi. | Buka Log Transaksi. | Tabel transaksi | 1. Buka Log Transaksi | 2.3 |
| 2.2 |  |  | Ketik kata kunci dan pilih tipe transaksi, lalu tekan tombol cari. | Ketik kata kunci dan pilih tipe transaksi, lalu tekan tombol cari. | Filter jenis transaksi | 2. Ketik kode, nama, batch, atau catatan | 3.3 |
| 3.1 | penutup | - | Daftar transaksi Masuk, Keluar, Penyesuaian, dan Retur tampil; catatan tidak dapat diubah . | Daftar transaksi Masuk, Keluar, Penyesuaian, dan Retur tampil; catatan tidak dapat diubah . | - | - | 6.0 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-STK-04 Memindahkan stok antarlokasi (Mutasi Lokasi) (perkiraan 54 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 17. Memindahkan stok antarlokasi (Mutasi Lokasi). | Bab 17. Memindahkan stok antarlokasi (Mutasi Lokasi). | - | - | 4.9 |
| 1.2 |  |  | Tujuan: Memindahkan stok dari satu lokasi gudang ke lokasi lain. | Tujuan: Memindahkan stok dari satu lokasi gudang ke lokasi lain. | - | - | 5.7 |
| 2.1 | layar | `UI-031-mutasi-daftar` | Anda berada di halaman Daftar Mutasi Lokasi. | Anda berada di halaman Daftar Mutasi Lokasi. | - | - | 4.2 |
| 2.2 |  |  | Buka Mutasi Lokasi, tekan Buat Mutasi. | Buka Mutasi Lokasi, tekan Buat Mutasi. | Tombol Buat Mutasi | 1. Buka Mutasi Lokasi, tekan Buat Mutasi | 3.7 |
| 3.1 | layar | `UI-032-mutasi-buat` | Isi tanggal mutasi, lalu pilih lokasi asal dan tujuan. | Isi tanggal mutasi, lalu pilih lokasi asal dan tujuan. | Pilihan lokasi asal | 2. Isi Tanggal Mutasi | 3.0 |
| 3.2 |  |  | Isi kuantitas mutasi pada baris batch yang dipindahkan. | Isi kuantitas mutasi pada baris batch yang dipindahkan. | Kolom Kuantitas Mutasi | 3. Tabel Daftar Stok di Lokasi Asal | 4.0 |
| 3.3 |  |  | Tekan Simpan Draft. [pangkas] | Tekan Simpan Draft. | Tombol Simpan Draft | 4. Tekan Simpan Draft. Draft belum bernomor | 2.3 |
| 4.1 | layar | `UI-033-mutasi-detail` | Anda berada di halaman Detail Mutasi Lokasi (Draft). | Anda berada di halaman Detail Mutasi Lokasi (Draft). | - | - | 4.8 |
| 4.2 |  |  | Periksa detail, lalu tekan Selesaikan Mutasi dan setujui konfirmasi. [pangkas] | Periksa detail, lalu tekan Selesaikan Mutasi dan setujui konfirmasi. | Tombol Selesaikan Mutasi | 5. Periksa detail, lalu tekan Selesaikan Mutasi | 6.0 |
| 5.1 | penutup | - | Status Selesai; nomor mutasi terbit; stok berpindah dengan pasangan transaksi. [pangkas] | Status Selesai; nomor mutasi terbit; stok berpindah dengan pasangan transaksi. | - | - | 6.8 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-STK-05 Memeriksa stok Puskesmas dari sisi Instalasi (perkiraan 28 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 18. Memeriksa stok Puskesmas dari sisi Instalasi. | Bab 18. Memeriksa stok Puskesmas dari sisi Instalasi. | - | - | 4.9 |
| 1.2 |  |  | Tujuan: Melihat stok Puskesmas (hanya baca) untuk keperluan pemantauan. | Tujuan: Melihat stok Puskesmas (hanya baca) untuk keperluan pemantauan. | - | - | 6.3 |
| 2.1 | layar | `UI-034-stok-puskesmas-ifk` | Buka Stok Puskesmas di bagian Master Data. | Buka Stok Puskesmas di bagian Master Data. | Filter Puskesmas | 1. Buka Stok Puskesmas di bagian Master Data | 4.0 |
| 2.2 |  |  | Pilih Puskesmas dan baca tabel stok. | Pilih Puskesmas dan baca tabel stok. | Tabel stok | 2. Pilih Puskesmas dan baca tabel stok | 3.6 |
| 3.1 | penutup | - | Stok digital Puskesmas tampil . | Stok digital Puskesmas tampil . | - | - | 3.2 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-STK-06 Mengimpor saldo awal gudang IFK (Admin) (perkiraan 32 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 19. Mengimpor saldo awal gudang IFK (Admin). | Bab 19. Mengimpor saldo awal gudang i ef ka (Admin). | - | - | 4.5 |
| 1.2 |  |  | Tujuan: Memasukkan stok awal gudang dari CSV sekali pada saat go-live. | Tujuan: Memasukkan stok awal gudang dari ce es ve sekali pada saat go-live. | - | - | 6.2 |
| 2.1 | layar | `UI-035-admin-saldo-awal` | Buka Admin Panel, pilih Stocks, lalu Import Saldo Awal. | Buka Admin Panel, pilih Stocks, lalu Import Saldo Awal. | Panduan format CSV | 1. Buka Admin Panel, pilih Stocks, lalu Import Saldo Awal | 5.0 |
| 2.2 |  |  | Pilih berkas CSV lalu ikuti pratinjau dan konfirmasi. | Pilih berkas ce es ve lalu ikuti pratinjau dan konfirmasi. | Kolom unggah | 2. Pilih berkas CSV lalu ikuti pratinjau dan konfirmasi | 4.9 |
| 3.1 | penutup | - | Stok awal terposting sebagai transaksi saldo awal . | Stok awal terposting sebagai transaksi saldo awal . | - | - | 4.7 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCV-01 Mencatat penerimaan barang reguler (perkiraan 55 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 20. Mencatat penerimaan barang reguler. | Bab 20. Mencatat penerimaan barang reguler. | - | - | 4.1 |
| 1.2 |  |  | Tujuan: Memasukkan barang yang diterima ke gudang sehingga stok bertambah. | Tujuan: Memasukkan barang yang diterima ke gudang sehingga stok bertambah. | - | - | 6.5 |
| 2.1 | layar | `UI-036-terima-daftar` | Anda berada di halaman Penerimaan Barang. | Anda berada di halaman Penerimaan Barang. | - | - | 4.0 |
| 2.2 |  |  | Buka Penerimaan > Buat Penerimaan. | Buka Penerimaan > Buat Penerimaan. | Tombol Buat Penerimaan | 1. Buka Penerimaan > Buat Penerimaan | 3.4 |
| 3.1 | layar | `UI-037-terima-buat` | Isi tanggal, tipe penerimaan, supplier, dan sumber dana. | Isi tanggal, tipe penerimaan, supplier, dan sumber dana. | Pilihan tipe penerimaan | 2. Isi tanggal, tipe penerimaan, supplier, dan sumber dana | 5.1 |
| 3.2 |  |  | Tambahkan baris barang: jumlah, batch/lot, tanggal kedaluwarsa, harga, dan lokasi. [pangkas] | Tambahkan baris barang: jumlah, batch/lot, tanggal kedaluwarsa, harga, dan lokasi. | Tabel baris barang | 3. Tambahkan baris barang: jumlah, batch/lot | 7.1 |
| 3.3 |  |  | Periksa isian, lalu tekan Simpan. | Periksa isian, lalu tekan Simpan. | Tombol Simpan | 4. Periksa isian, lalu tekan Simpan | 4.3 |
| 4.1 | layar | `UI-038-terima-detail` | Anda berada di halaman Detail Penerimaan. | Anda berada di halaman Detail Penerimaan. | - | - | 4.0 |
| 4.2 |  |  | Periksa detail yang tampil. | Periksa detail yang tampil. | Nomor dokumen | 5. Periksa detail yang tampil | 2.9 |
| 5.1 | penutup | - | Penerimaan langsung berstatus Terverifikasi, nomor terbit, stok. [pangkas] | Penerimaan langsung berstatus Terverifikasi, nomor terbit, stok. | - | - | 5.7 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCV-02 Mengoreksi atau membatalkan penerimaan (perkiraan 36 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 21. Mengoreksi atau membatalkan penerimaan. | Bab 21. Mengoreksi atau membatalkan penerimaan. | - | - | 4.4 |
| 1.2 |  |  | Tujuan: Memperbaiki atau membatalkan penerimaan yang salah catat melalui pembalikan. | Tujuan: Memperbaiki atau membatalkan penerimaan yang salah catat melalui pembalikan. | - | - | 7.3 |
| 2.1 | layar | `UI-038-terima-detail` | Buka detail penerimaan, tekan Edit untuk koreksi. | Buka detail penerimaan, tekan Edit untuk koreksi. | Tombol Edit | 1. Buka detail penerimaan, tekan Edit untuk koreksi | 4.6 |
| 2.2 |  |  | Untuk membatalkan, tekan Batalkan dan isi Alasan Pembatalan. | Untuk membatalkan, tekan Batalkan dan isi Alasan Pembatalan. | Tombol Batalkan | 2. Untuk membatalkan, tekan Batalkan | 6.4 |
| 3.1 | penutup | - | Perubahan diposting sebagai pembalikan dan transaksi baru; riwayat tetap utuh. | Perubahan diposting sebagai pembalikan dan transaksi baru; riwayat tetap utuh. | - | - | 6.8 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCV-03 Mengimpor penerimaan dari CSV (perkiraan 48 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 22. Mengimpor penerimaan dari CSV. | Bab 22. Mengimpor penerimaan dari ce es ve. | - | - | 3.7 |
| 1.2 |  |  | Tujuan: Memasukkan banyak baris penerimaan sekaligus lewat CSV dengan pratinjau. | Tujuan: Memasukkan banyak baris penerimaan sekaligus lewat ce es ve dengan pratinjau. | - | - | 7.0 |
| 2.1 | layar | `UI-039-terima-impor` | Anda berada di halaman Import Penerimaan CSV. | Anda berada di halaman Import Penerimaan ce es ve. | - | - | 4.0 |
| 2.2 |  |  | Buka bagian 1 dan unduh templat CSV. | Buka bagian 1 dan unduh templat ce es ve. | Bagian Unduh Template dan Panduan CSV | 1. Buka bagian 1 dan unduh templat CSV | 2.6 |
| 3.1 | layar | `UI-039-terima-impor` | Pilih File CSV dan tulis Alasan Import. | Pilih File ce es ve dan tulis Alasan Import. | Kolom unggah | 2. Pilih File CSV dan tulis Alasan Import | 4.6 |
| 3.2 |  |  | Tekan Validasi dan Pratinjau. | Tekan Validasi dan Pratinjau. | Tombol Validasi dan Pratinjau | 3. Tekan Validasi dan Pratinjau | 3.0 |
| 4.1 | layar | `UI-040-terima-impor-pratinjau` | Anda berada di halaman Pratinjau Import Penerimaan. | Anda berada di halaman Pratinjau Import Penerimaan. | - | - | 4.7 |
| 4.2 |  |  | Periksa pratinjau lalu tekan Konfirmasi dan Posting Stok . [pangkas] | Periksa pratinjau lalu tekan Konfirmasi dan Posting Stok . | Tombol Konfirmasi dan Posting Stok | 4. Periksa pratinjau lalu tekan Konfirmasi | 5.3 |
| 5.1 | penutup | - | Stok diposting; pesan jumlah dokumen dan baris. | Stok diposting; pesan jumlah dokumen dan baris. | - | - | 4.4 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCV-04 Menerima barang dari rencana penerimaan (SPJ) (perkiraan 50 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 23. Menerima barang dari rencana penerimaan (SPJ). | Bab 23. Menerima barang dari rencana penerimaan (es pe je). | - | - | 5.0 |
| 1.2 |  |  | Tujuan: Mencatat kedatangan barang sesuai SPJ yang disetujui, sebagian atau lengkap. | Tujuan: Mencatat kedatangan barang sesuai es pe je yang disetujui, sebagian atau lengkap. | - | - | 7.3 |
| 2.1 | layar | `UI-041-rencana-daftar` | Anda berada di halaman Rencana Penerimaan. | Anda berada di halaman Rencana Penerimaan. | - | - | 4.0 |
| 2.2 |  |  | Buka Rencana Penerimaan, pilih rencana. | Buka Rencana Penerimaan, pilih rencana. | Tabel rencana | 1. Buka Rencana Penerimaan, pilih rencana | 3.8 |
| 3.1 | layar | `UI-042-rencana-detail` | Anda berada di halaman Detail Rencana Penerimaan. | Anda berada di halaman Detail Rencana Penerimaan. | - | - | 4.6 |
| 3.2 |  |  | Tekan Terima Barang. | Tekan Terima Barang. | Tombol Terima Barang | 2. Tekan Terima Barang | 2.3 |
| 4.1 | layar | `UI-043-rencana-terima` | Isi Kuantitas Diterima, Batch/Lot, Tanggal Kedaluwarsa, Harga Satuan. [pangkas] | Isi Kuantitas Diterima, Batch/Lot, Tanggal Kedaluwarsa, Harga Satuan. | Kolom Kuantitas Diterima | 3. Isi Kuantitas Diterima, Batch/Lot, Tanggal Kedaluwarsa | 6.1 |
| 4.2 |  |  | Tekan Simpan Penerimaan. | Tekan Simpan Penerimaan. | Tombol Simpan Penerimaan | 4. Tekan Simpan Penerimaan | 2.6 |
| 5.1 | penutup | - | Status berubah Diterima Sebagian atau Diterima Lengkap; stok bertambah. | Status berubah Diterima Sebagian atau Diterima Lengkap; stok bertambah. | - | - | 6.3 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCV-05 Menutup sisa rencana penerimaan (perkiraan 39 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 24. Menutup sisa rencana penerimaan. | Bab 24. Menutup sisa rencana penerimaan. | - | - | 3.9 |
| 1.2 |  |  | Tujuan: Menghentikan sisa barang yang tidak akan datang dengan alasan tercatat. | Tujuan: Menghentikan sisa barang yang tidak akan datang dengan alasan tercatat. | - | - | 6.9 |
| 2.1 | layar | `UI-042-rencana-detail` | Anda berada di halaman Detail Rencana Penerimaan. | Anda berada di halaman Detail Rencana Penerimaan. | - | - | 4.6 |
| 2.2 |  |  | Pada detail rencana dari SPJ tekan Buat Amandemen. | Pada detail rencana dari es pe je tekan Buat Amandemen. | Tombol Buat Amandemen | 1. Pada detail rencana tekan Buat Amandemen | 3.6 |
| 3.1 | layar | `UI-044-rencana-tutup-sisa` | Rencana dari SPJ dialihkan ke Buat Amandemen SPJ. | Rencana dari es pe je dialihkan ke Buat Amandemen es pe je. | - | - | 4.0 |
| 3.2 |  |  | Ubah Qty Kontrak Baru, isi Notes, lalu Simpan. | Ubah Qty Kontrak Baru, isi Notes, lalu Simpan. | Kolom Notes | 2. Ubah Qty Kontrak Baru, isi Notes, lalu Simpan | 5.7 |
| 4.1 | penutup | - | Sisa disesuaikan lewat amandemen; rencana disinkronkan setelah disetujui. | Sisa disesuaikan lewat amandemen; rencana disinkronkan setelah disetujui. | - | - | 3.3 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-SPJ-01 Membuat dan mengajukan SPJ / pengadaan (perkiraan 46 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 25. Membuat dan mengajukan SPJ / pengadaan. | Bab 25. Membuat dan mengajukan es pe je / pengadaan. | - | - | 4.4 |
| 1.2 |  |  | Tujuan: Menyusun dokumen pengadaan dan mengajukannya agar nomor internal terbit. | Tujuan: Menyusun dokumen pengadaan dan mengajukannya agar nomor internal terbit. | - | - | 7.0 |
| 2.1 | layar | `UI-045-spj-daftar` | Anda berada di halaman SPJ / Pengadaan. | Anda berada di halaman es pe je / Pengadaan. | - | - | 3.8 |
| 2.2 |  |  | Buka SPJ / Pengadaan > Buat SPJ. | Buka es pe je / Pengadaan > Buat es pe je. | Tombol Buat SPJ | 1. Buka SPJ / Pengadaan > Buat SPJ | 3.3 |
| 3.1 | layar | `UI-046-spj-buat` | Pilih supplier dan sumber dana; isi nomor dokumen eksternal bila ada. [pangkas] | Pilih supplier dan sumber dana; isi nomor dokumen eksternal bila ada. | Pilihan supplier | 2. Pilih supplier dan sumber dana; isi nomor dokumen | 6.1 |
| 3.2 |  |  | Isi baris barang, jumlah, dan harga. | Isi baris barang, jumlah, dan harga. | Baris barang | 3. Isi baris barang, jumlah, dan harga | 3.6 |
| 3.3 |  |  | Tekan Simpan , lalu Ajukan dari detail. | Tekan Simpan , lalu Ajukan dari detail. | Tombol Simpan | 4. Tekan Simpan , lalu Ajukan dari detail | 3.8 |
| 4.1 | penutup | - | Draft tersimpan; saat diajukan nomor SPJ internal terbit dan status Diajukan. | Draft tersimpan; saat diajukan nomor es pe je internal terbit dan status Diajukan. | - | - | 6.7 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-SPJ-03 Membuat amandemen SPJ, menutup, atau membatalkan SPJ (perkiraan 35 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 27. Membuat amandemen SPJ, menutup, atau membatalkan SPJ. | Bab 27. Membuat amandemen es pe je, menutup, atau membatalkan es pe je. | - | - | 5.5 |
| 1.2 |  |  | Tujuan: Mengubah SPJ yang telah disetujui lewat amandemen, atau menutup/membatalkan. | Tujuan: Mengubah es pe je yang telah disetujui lewat amandemen, atau menutup/membatalkan. | - | - | 7.3 |
| 2.1 | layar | `UI-048-spj-amandemen` | Anda berada di halaman Buat Amandemen SPJ. | Anda berada di halaman Buat Amandemen es pe je. | - | - | 4.0 |
| 2.2 |  |  | Pada detail SPJ tekan Buat Amandemen; ubah baris, simpan, lalu ajukan. | Pada detail es pe je tekan Buat Amandemen; ubah baris, simpan, lalu ajukan. | Baris amandemen | 1. Pada detail SPJ tekan Buat Amandemen | 6.7 |
| 3.1 | penutup | - | Nomor amandemen terbit saat diajukan; setelah disetujui Kepala. [pangkas] | Nomor amandemen terbit saat diajukan; setelah disetujui Kepala. | - | - | 5.6 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-01 Membuat distribusi Permintaan Khusus (perkiraan 44 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 28. Membuat distribusi Permintaan Khusus. | Bab 28. Membuat distribusi Permintaan Khusus. | - | - | 4.3 |
| 1.2 |  |  | Tujuan: Menyusun dokumen pengeluaran barang ke fasilitas tanpa melalui LPLPO. | Tujuan: Menyusun dokumen pengeluaran barang ke fasilitas tanpa melalui el pe el pe o. | - | - | 6.7 |
| 2.1 | layar | `UI-050-dist-khusus-daftar` | Anda berada di halaman Permintaan Khusus. | Anda berada di halaman Permintaan Khusus. | - | - | 4.0 |
| 2.2 |  |  | Buka Permintaan Khusus, tekan Buat Permintaan Khusus. | Buka Permintaan Khusus, tekan Buat Permintaan Khusus. | Tombol Buat Permintaan Khusus | 1. Buka Permintaan Khusus, tekan Buat Permintaan Khusus | 4.9 |
| 3.1 | layar | `UI-051-dist-khusus-buat` | Pilih fasilitas tujuan dan Petugas . | Pilih fasilitas tujuan dan Petugas . | Pilihan Fasilitas tujuan | 2. Pilih fasilitas tujuan dan Petugas  | 3.6 |
| 3.2 |  |  | Tambahkan baris barang, jumlah diminta, dan batch stok. | Tambahkan baris barang, jumlah diminta, dan batch stok. | Tabel baris barang | 3. Tambahkan baris barang, jumlah diminta, dan batch stok | 5.0 |
| 3.3 |  |  | Tekan Simpan. | Tekan Simpan. | Tombol Simpan | 4. Tekan Simpan | 1.8 |
| 4.1 | penutup | - | Distribusi tersimpan sebagai Draft tanpa nomor dan tanpa mengurangi stok. | Distribusi tersimpan sebagai Draft tanpa nomor dan tanpa mengurangi stok. | - | - | 6.4 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-02 Menyiapkan dan mengajukan distribusi ke Kepala (perkiraan 41 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 29. Menyiapkan dan mengajukan distribusi ke Kepala. | Bab 29. Menyiapkan dan mengajukan distribusi ke Kepala. | - | - | 5.0 |
| 1.2 |  |  | Tujuan: Memeriksa dokumen lalu menyatakannya siap. | Tujuan: Memeriksa dokumen lalu menyatakannya siap. | - | - | 4.6 |
| 2.1 | layar | `UI-052-dist-detail-draft` | Anda berada di halaman Detail Distribusi (Draft). | Anda berada di halaman Detail Distribusi (Draft). | - | - | 4.6 |
| 2.2 |  |  | Buka detail distribusi Draft, tekan Siap untuk Diajukan. | Buka detail distribusi Draft, tekan Siap untuk Diajukan. | Tombol Siap untuk Diajukan | 1. Buka detail distribusi Draft, tekan Siap untuk Diajukan | 5.1 |
| 3.1 | layar | `UI-053-dist-detail-prepared` | Anda berada di halaman Detail Distribusi (Siap diajukan). | Anda berada di halaman Detail Distribusi (Siap diajukan). | - | - | 5.2 |
| 3.2 |  |  | Tekan Ajukan ke Kepala. | Tekan Ajukan ke Kepala. | Tombol Ajukan ke Kepala | 2. Tekan Ajukan ke Kepala | 2.6 |
| 4.1 | penutup | - | Status berubah Disiapkan lalu Diajukan; nomor dokumen terbit saat diajukan. | Status berubah Disiapkan lalu Diajukan; nomor dokumen terbit saat diajukan. | - | - | 6.6 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-04 Mendistribusikan barang dan mencetak SBBK (perkiraan 57 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 31. Mendistribusikan barang dan mencetak SBBK. | Bab 31. Mendistribusikan barang dan mencetak es be be ka. | - | - | 4.6 |
| 1.2 |  |  | Tujuan: Menyatakan barang keluar sehingga stok fisik berkurang. | Tujuan: Menyatakan barang keluar sehingga stok fisik berkurang. | - | - | 5.6 |
| 2.1 | layar | `UI-055-dist-detail-verified` | Anda berada di halaman Detail Distribusi (Terverifikasi). | Anda berada di halaman Detail Distribusi (Terverifikasi). | - | - | 5.2 |
| 2.2 |  |  | Buka distribusi Terverifikasi, tekan Distribusikan. | Buka distribusi Terverifikasi, tekan Distribusikan. | Tombol Distribusikan | 1. Buka distribusi Terverifikasi, tekan Distribusikan | 4.7 |
| 3.1 | layar | `UI-056-dist-konfirmasi` | Anda berada di halaman Konfirmasi Distribusi (dialog). | Anda berada di halaman Konfirmasi Distribusi (dialog). | - | - | 5.0 |
| 3.2 |  |  | Pada dialog Konfirmasi Distribusi tekan Ya, Distribusikan. [pangkas] | Pada dialog Konfirmasi Distribusi tekan Ya, Distribusikan. | Tombol Ya, Distribusikan | 2. Pada dialog Konfirmasi Distribusi tekan Ya | 5.3 |
| 4.1 | layar | `UI-057-dist-detail-selesai` | Anda berada di halaman Detail Distribusi (Didistribusikan). | Anda berada di halaman Detail Distribusi (Didistribusikan). | - | - | 5.3 |
| 4.2 |  |  | Tekan Cetak SBBK untuk mencetak surat bukti barang keluar. [pangkas] | Tekan Cetak es be be ka untuk mencetak surat bukti barang keluar. | Tombol Cetak SBBK | 3. Tekan Cetak SBBK untuk mencetak surat bukti barang | 5.3 |
| 5.1 | penutup | - | Status Terdistribusi; stok fisik berkurang; transaksi keluar tercatat. | Status Terdistribusi; stok fisik berkurang; transaksi keluar tercatat. | - | - | 7.3 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-05 Membatalkan, mengembalikan ke Draft, atau menghapus distribusi (perkiraan 38 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 32. Membatalkan, mengembalikan ke Draft, atau menghapus distribusi. | Bab 32. Membatalkan, mengembalikan ke Draft, atau menghapus distribusi. | - | - | 6.3 |
| 1.2 |  |  | Tujuan: Memperbaiki dokumen yang salah selama belum selesai. | Tujuan: Memperbaiki dokumen yang salah selama belum selesai. | - | - | 5.4 |
| 2.1 | layar | `UI-053-dist-detail-prepared` | Gunakan Kembalikan ke Draft atau Kembali ke status sebelumnya sesuai kebutuhan. [pangkas] | Gunakan Kembalikan ke Draft atau Kembali ke status sebelumnya sesuai kebutuhan. | Kolom status | 1. Gunakan Kembalikan ke Draft | 6.9 |
| 2.2 |  |  | Gunakan Hapus Dokumen hanya untuk Draft; nomor yang sudah terbit tidak dipakai. [pangkas] | Gunakan Hapus Dokumen hanya untuk Draft; nomor yang sudah terbit tidak dipakai. | Kolom status | 2. Gunakan Hapus Dokumen hanya untuk Draft; nomor yang | 6.9 |
| 3.1 | penutup | - | Status berubah atau dokumen dihapus/dibatalkan; reservasi dilepas bila ada. | Status berubah atau dokumen dihapus/dibatalkan; reservasi dilepas bila ada. | - | - | 6.6 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-06 Mengimpor distribusi dari CSV (perkiraan 30 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 33. Mengimpor distribusi dari CSV. | Bab 33. Mengimpor distribusi dari ce es ve. | - | - | 3.7 |
| 1.2 |  |  | Tujuan: Memasukkan distribusi historis lewat CSV dengan pratinjau. | Tujuan: Memasukkan distribusi historis lewat ce es ve dengan pratinjau. | - | - | 5.9 |
| 2.1 | layar | `UI-058-dist-impor` | Buka bagian Unduh Template, isi, unggah, dan tulis alasan. | Buka bagian Unduh Template, isi, unggah, dan tulis alasan. | Bagian Unduh Template dan Panduan CSV | 1. Buka bagian Unduh Template, isi, unggah | 4.3 |
| 2.2 |  |  | Tekan Validasi dan Pratinjau lalu Konfirmasi dan Posting Stok . [pangkas] | Tekan Validasi dan Pratinjau lalu Konfirmasi dan Posting Stok . | Tombol Validasi dan Pratinjau | 2. Tekan Validasi dan Pratinjau lalu Konfirmasi | 5.6 |
| 3.1 | penutup | - | Distribusi diposting dan stok berkurang. | Distribusi diposting dan stok berkurang. | - | - | 3.9 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-07 Membuat distribusi LPLPO manual (perkiraan 32 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 34. Membuat distribusi LPLPO manual. | Bab 34. Membuat distribusi el pe el pe o manual. | - | - | 3.9 |
| 1.2 |  |  | Tujuan: Membuat dokumen distribusi bertipe LPLPO tanpa dokumen LPLPO Puskesmas. | Tujuan: Membuat dokumen distribusi bertipe el pe el pe o tanpa dokumen el pe el pe o Puskesmas. | - | - | 6.9 |
| 2.1 | layar | `UI-060-dist-lplpo-manual` | Anda berada di halaman Buat Distribusi LPLPO Manual. | Anda berada di halaman Buat Distribusi el pe el pe o Manual. | - | - | 4.8 |
| 2.2 |  |  | Dari Daftar LPLPO tekan Buat Distribusi LPLPO, isi baris, simpan. | Dari Daftar el pe el pe o tekan Buat Distribusi el pe el pe o, isi baris, simpan. | Pilihan fasilitas | 1. Dari Daftar LPLPO tekan Buat Distribusi | 6.5 |
| 3.1 | penutup | - | Distribusi LPLPO Draft tersimpan. | Distribusi el pe el pe o Draft tersimpan. | - | - | 3.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-DST-08 Melihat laporan distribusi (perkiraan 27 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 35. Melihat laporan distribusi. | Bab 35. Melihat laporan distribusi. | - | - | 3.5 |
| 1.2 |  |  | Tujuan: Membaca laporan distribusi per jenis (umum, permintaan khusus, alokasi. | Tujuan: Membaca laporan distribusi per jenis (umum, permintaan khusus, alokasi. | - | - | 6.9 |
| 2.1 | layar | `UI-059-dist-laporan` | Anda berada di halaman Laporan Distribusi. | Anda berada di halaman Laporan Distribusi. | - | - | 4.0 |
| 2.2 |  |  | Pilih periode dan jenis, lalu baca tabel. | Pilih periode dan jenis, lalu baca tabel. | Tabel laporan | 1. Pilih periode dan jenis, lalu baca tabel | 4.0 |
| 3.1 | penutup | - | Laporan tampil. | Laporan tampil. | - | - | 2.0 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-ALK-01 Membuat alokasi barang ke banyak Puskesmas (perkiraan 68 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 36. Membuat alokasi barang ke banyak Puskesmas. | Bab 36. Membuat alokasi barang ke banyak Puskesmas. | - | - | 4.7 |
| 1.2 |  |  | Tujuan: Membagi barang tertentu ke beberapa fasilitas dalam satu dokumen lewat. | Tujuan: Membagi barang tertentu ke beberapa fasilitas dalam satu dokumen lewat. | - | - | 6.9 |
| 2.1 | layar | `UI-061-alokasi-daftar` | Anda berada di halaman Daftar Alokasi. | Anda berada di halaman Daftar Alokasi. | - | - | 3.7 |
| 2.2 |  |  | Buka Alokasi > Buat Alokasi. | Buka Alokasi > Buat Alokasi. | Tombol Buat Alokasi | 1. Buka Alokasi > Buat Alokasi | 3.0 |
| 3.1 | layar | `UI-062-alokasi-langkah1` | Anda berada di halaman Alokasi: Info Umum. | Anda berada di halaman Alokasi: Info Umum. | - | - | 4.0 |
| 3.2 |  |  | Langkah 1 Info Umum: isi judul alokasi dan pilih fasilitas. | Langkah 1 Info Umum: isi judul alokasi dan pilih fasilitas. | Kolom judul alokasi | 2. Langkah 1 Info Umum: isi judul dan fasilitas | 4.6 |
| 4.1 | layar | `UI-063-alokasi-langkah2` | Anda berada di halaman Alokasi: Pilih Item. | Anda berada di halaman Alokasi: Pilih Item. | - | - | 4.1 |
| 4.2 |  |  | Langkah 2 Pilih Item: pilih barang dan batch stok. | Langkah 2 Pilih Item: pilih barang dan batch stok. | Pilihan barang | 3. Langkah 2 Pilih Item: pilih barang | 3.5 |
| 5.1 | layar | `UI-064-alokasi-langkah3` | Anda berada di halaman Alokasi: Alokasi per Fasilitas. | Anda berada di halaman Alokasi: Alokasi per Fasilitas. | - | - | 5.0 |
| 5.2 |  |  | Langkah 3 Alokasi per Fasilitas: isi jumlah tiap fasilitas. [pangkas] | Langkah 3 Alokasi per Fasilitas: isi jumlah tiap fasilitas. | Matriks alokasi | 4. Langkah 3 Alokasi per Fasilitas: isi jumlah tiap | 5.3 |
| 6.1 | layar | `UI-065-alokasi-langkah4` | Anda berada di halaman Alokasi: Review & Simpan. | Anda berada di halaman Alokasi: Review & Simpan. | - | - | 4.5 |
| 6.2 |  |  | Langkah 4 Review & Simpan: periksa dan tekan Simpan. | Langkah 4 Review & Simpan: periksa dan tekan Simpan. | Tombol Simpan | 5. Langkah 4 Review & Simpan: periksa dan tekan Simpan | 4.8 |
| 7.1 | penutup | - | Alokasi Draft tersimpan tanpa nomor. | Alokasi Draft tersimpan tanpa nomor. | - | - | 3.6 |
| 7.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-ALK-03 Menyiapkan dan menyerahkan distribusi anak alokasi (perkiraan 35 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 38. Menyiapkan dan menyerahkan distribusi anak alokasi. | Bab 38. Menyiapkan dan menyerahkan distribusi anak alokasi. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Menyelesaikan pengiriman tiap Puskesmas dari alokasi yang disetujui. | Tujuan: Menyelesaikan pengiriman tiap Puskesmas dari alokasi yang disetujui. | - | - | 6.6 |
| 2.1 | layar | `UI-068-alokasi-detail-anak` | Pada daftar distribusi anak, tekan Siapkan untuk satu Puskesmas. [pangkas] | Pada daftar distribusi anak, tekan Siapkan untuk satu Puskesmas. | Tombol Siapkan | 1. Pada daftar distribusi anak | 5.7 |
| 2.2 |  |  | Setelah barang dikirim tekan Konfirmasi Kirim. | Setelah barang dikirim tekan Konfirmasi Kirim. | Daftar distribusi anak | 2. Setelah barang dikirim tekan Konfirmasi Kirim | 4.1 |
| 3.1 | penutup | - | Kartu berstatus Terkirim, stok berkurang; alokasi menjadi Sebagian Terpenuhi. | Kartu berstatus Terkirim, stok berkurang; alokasi menjadi Sebagian Terpenuhi. | - | - | 7.2 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-ALK-04 Mengembalikan, mereset, atau menghapus alokasi (perkiraan 29 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 39. Mengembalikan, mereset, atau menghapus alokasi. | Bab 39. Mengembalikan, mereset, atau menghapus alokasi. | - | - | 5.0 |
| 1.2 |  |  | Tujuan: Memperbaiki alokasi yang belum selesai. | Tujuan: Memperbaiki alokasi yang belum selesai. | - | - | 4.4 |
| 2.1 | layar | `UI-066-alokasi-detail-draft` | Anda berada di halaman Detail Alokasi (Draft). | Anda berada di halaman Detail Alokasi (Draft). | - | - | 4.3 |
| 2.2 |  |  | Gunakan tombol kembali status atau hapus pada detail sesuai status. [pangkas] | Gunakan tombol kembali status atau hapus pada detail sesuai status. | Tombol Edit | 1. Gunakan tombol kembali status | 6.0 |
| 3.1 | penutup | - | Status mundur/ dokumen dihapus. | Status mundur/ dokumen dihapus. | - | - | 3.2 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RCL-01 Membuat dan mengajukan recall / retur (perkiraan 40 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 40. Membuat dan mengajukan recall / retur. | Bab 40. Membuat dan mengajukan recall / retur. | - | - | 4.3 |
| 1.2 |  |  | Tujuan: Mencatat penarikan barang dari stok (mis. | Tujuan: Mencatat penarikan barang dari stok (mis. | - | - | 4.6 |
| 2.1 | layar | `UI-069-recall-daftar` | Anda berada di halaman Recall / Retur. | Anda berada di halaman Recall / Retur. | - | - | 3.7 |
| 2.2 |  |  | Buka Recall / Retur > Buat Dokumen Recall. | Buka Recall / Retur > Buat Dokumen Recall. | Tombol Buat Dokumen Recall | 1. Buka Recall / Retur > Buat Dokumen Recall | 3.4 |
| 3.1 | layar | `UI-070-recall-buat` | Isi tanggal, supplier, dan baris barang. | Isi tanggal, supplier, dan baris barang. | Pilihan supplier | 2. Isi tanggal, supplier, dan baris barang | 3.6 |
| 3.2 |  |  | Tekan Simpan. | Tekan Simpan. | Tombol Simpan | 3. Tekan Simpan | 1.8 |
| 4.1 | layar | `UI-071-recall-detail-draft` | Anda berada di halaman Detail Recall (Draft). | Anda berada di halaman Detail Recall (Draft). | - | - | 4.3 |
| 4.2 |  |  | Tekan Ajukan; nomor recall terbit. | Tekan Ajukan; nomor recall terbit. | Tombol Ajukan | 4. Tekan Ajukan; nomor recall terbit | 3.4 |
| 5.1 | penutup | - | Status Diajukan dengan nomor. | Status Diajukan dengan nomor. | - | - | 3.0 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-EXP-01 Memantau barang mendekati kedaluwarsa (perkiraan 29 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 42. Memantau barang mendekati kedaluwarsa. | Bab 42. Memantau barang mendekati kedaluwarsa. | - | - | 4.3 |
| 1.2 |  |  | Tujuan: Menemukan batch yang sudah atau akan kedaluwarsa. | Tujuan: Menemukan batch yang sudah atau akan kedaluwarsa. | - | - | 5.2 |
| 2.1 | layar | `UI-074-exp-pantau` | Buka Pemantauan Kedaluwarsa . | Buka Pemantauan Kedaluwarsa . | Tabel batch | 1. Buka Pemantauan Kedaluwarsa  | 3.0 |
| 2.2 |  |  | Centang batch yang akan diproses lalu tekan Buat Dokumen dari Pilihan. [pangkas] | Centang batch yang akan diproses lalu tekan Buat Dokumen dari Pilihan. | Tombol Buat Dokumen dari Pilihan | 2. Centang batch yang akan diproses | 6.2 |
| 3.1 | penutup | - | Dokumen kedaluwarsa Draft dibuat dari pilihan. | Dokumen kedaluwarsa Draft dibuat dari pilihan. | - | - | 4.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-EXP-02 Membuat dan mengajukan dokumen barang kedaluwarsa (perkiraan 46 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 43. Membuat dan mengajukan dokumen barang kedaluwarsa. | Bab 43. Membuat dan mengajukan dokumen barang kedaluwarsa. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Mendokumentasikan barang kedaluwarsa sebelum dikeluarkan dari stok. | Tujuan: Mendokumentasikan barang kedaluwarsa sebelum dikeluarkan dari stok. | - | - | 6.6 |
| 2.1 | layar | `UI-075-exp-daftar` | Anda berada di halaman Daftar Dokumen Kedaluwarsa. | Anda berada di halaman Daftar Dokumen Kedaluwarsa. | - | - | 4.6 |
| 2.2 |  |  | Buka Kedaluwarsa > Buat Dokumen. | Buka Kedaluwarsa > Buat Dokumen. | Tombol Buat Dokumen | 1. Buka Kedaluwarsa > Buat Dokumen | 3.3 |
| 3.1 | layar | `UI-076-exp-buat` | Anda berada di halaman Buat Dokumen Kedaluwarsa. | Anda berada di halaman Buat Dokumen Kedaluwarsa. | - | - | 4.5 |
| 3.2 |  |  | Isi tanggal laporan dan baris stok; simpan. | Isi tanggal laporan dan baris stok; simpan. | Baris barang | 2. Isi tanggal laporan dan baris stok; simpan | 4.1 |
| 4.1 | layar | `UI-077-exp-detail-draft` | Anda berada di halaman Detail Kedaluwarsa (Draft). | Anda berada di halaman Detail Kedaluwarsa (Draft). | - | - | 4.6 |
| 4.2 |  |  | Tekan Ajukan; nomor terbit. | Tekan Ajukan; nomor terbit. | Tombol Ajukan | 3. Tekan Ajukan; nomor terbit | 2.9 |
| 5.1 | penutup | - | Dokumen Diajukan. | Dokumen Diajukan. | - | - | 2.1 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-OPN-01 Membuat dan memulai stock opname IFK (perkiraan 46 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 46. Membuat dan memulai stock opname IFK. | Bab 46. Membuat dan memulai stock opname i ef ka. | - | - | 4.3 |
| 1.2 |  |  | Tujuan: Menyiapkan hitung fisik gudang. | Tujuan: Menyiapkan hitung fisik gudang. | - | - | 3.8 |
| 2.1 | layar | `UI-081-opn-daftar` | Anda berada di halaman Stock Opname. | Anda berada di halaman Stock Opname. | - | - | 3.6 |
| 2.2 |  |  | Buka Stock Opname > Buat Baru. | Buka Stock Opname > Buat Baru. | Tombol Buat Baru | 1. Buka Stock Opname > Buat Baru | 3.3 |
| 3.1 | layar | `UI-082-opn-buat` | Anda berada di halaman Buat Stock Opname. | Anda berada di halaman Buat Stock Opname. | - | - | 4.0 |
| 3.2 |  |  | Isi periode dan kategori barang; simpan. | Isi periode dan kategori barang; simpan. | Kolom periode selesai | 2. Isi periode dan kategori barang; simpan | 3.2 |
| 4.1 | layar | `UI-083-opn-detail-draft` | Anda berada di halaman Detail Opname (Draft). | Anda berada di halaman Detail Opname (Draft). | - | - | 4.3 |
| 4.2 |  |  | Tekan Mulai Opname; sistem mengambil foto stok dan menerbitkan nomor. [pangkas] | Tekan Mulai Opname; sistem mengambil foto stok dan menerbitkan nomor. | Tombol Mulai Opname | 3. Tekan Mulai Opname; sistem mengambil foto stok | 6.1 |
| 5.1 | penutup | - | Status Sedang Berjalan; nomor terbit; baris stok sistem terisi. | Status Sedang Berjalan; nomor terbit; baris stok sistem terisi. | - | - | 5.6 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-OPN-02 Memasukkan hasil hitung fisik (perkiraan 35 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 47. Memasukkan hasil hitung fisik. | Bab 47. Memasukkan hasil hitung fisik. | - | - | 3.7 |
| 1.2 |  |  | Tujuan: Mengisi hasil hitung per barang/batch. | Tujuan: Mengisi hasil hitung per barang/batch. | - | - | 4.3 |
| 2.1 | layar | `UI-085-opn-detail-berjalan` | Anda berada di halaman Detail Opname (Sedang Berjalan). | Anda berada di halaman Detail Opname (Sedang Berjalan). | - | - | 5.0 |
| 2.2 |  |  | Tekan Input Hitung. | Tekan Input Hitung. | Tombol Input Hitung | 1. Tekan Input Hitung | 2.3 |
| 3.1 | layar | `UI-084-opn-input` | Anda berada di halaman Input Hitung Opname. | Anda berada di halaman Input Hitung Opname. | - | - | 4.1 |
| 3.2 |  |  | Isi Stok Fisik tiap baris lalu Simpan. | Isi Stok Fisik tiap baris lalu Simpan. | Kolom Stok Fisik | 2. Isi Stok Fisik tiap baris lalu Simpan | 3.9 |
| 4.1 | penutup | - | Hitungan tersimpan; selisih tampil di detail. | Hitungan tersimpan; selisih tampil di detail. | - | - | 4.3 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-OPN-03 Menyelesaikan opname dan mencetak laporan selisih (perkiraan 38 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 48. Menyelesaikan opname dan mencetak laporan selisih. | Bab 48. Menyelesaikan opname dan mencetak laporan selisih. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Menutup hitung; selisih membutuhkan persetujuan Kepala; stok tidak berubah. | Tujuan: Menutup hitung; selisih membutuhkan persetujuan Kepala; stok tidak berubah. | - | - | 7.2 |
| 2.1 | layar | `UI-085-opn-detail-berjalan` | Anda berada di halaman Detail Opname (Sedang Berjalan). | Anda berada di halaman Detail Opname (Sedang Berjalan). | - | - | 5.0 |
| 2.2 |  |  | Tekan Selesaikan. | Tekan Selesaikan. | Tombol Selesaikan | 1. Tekan Selesaikan | 2.1 |
| 3.1 | layar | `UI-086-opn-detail-selesai` | Anda berada di halaman Detail Opname (Selesai). | Anda berada di halaman Detail Opname (Selesai). | - | - | 4.4 |
| 3.2 |  |  | Cetak dengan Cetak Opname atau Cetak Selisih. | Cetak dengan Cetak Opname atau Cetak Selisih. | Tombol Cetak Selisih | 2. Cetak dengan Cetak Opname atau Cetak Selisih | 4.3 |
| 4.1 | penutup | - | Status Selesai. | Status Selesai. | - | - | 2.0 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-06 Menyiapkan dan memverifikasi saldo awal Puskesmas (perkiraan 63 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 59. Menyiapkan dan memverifikasi saldo awal Puskesmas. | Bab 59. Menyiapkan dan memverifikasi saldo awal Puskesmas. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Memasukkan stok awal Puskesmas lewat CSV. | Tujuan: Memasukkan stok awal Puskesmas lewat ce es ve. | - | - | 4.6 |
| 2.1 | layar | `UI-114-pkm-saldo-list` | Anda berada di halaman Saldo Awal Puskesmas. | Anda berada di halaman Saldo Awal Puskesmas. | - | - | 4.2 |
| 2.2 |  |  | Buka Saldo Awal Puskesmas, tekan Siapkan Saldo Awal Pertama. [pangkas] | Buka Saldo Awal Puskesmas, tekan Siapkan Saldo Awal Pertama. | Tombol Siapkan Saldo Awal Pertama | 1. Buka Saldo Awal Puskesmas, tekan Siapkan Saldo Awal | 5.4 |
| 3.1 | layar | `UI-115-pkm-saldo-buat` | Buka bagian Unduh Template dan Panduan CSV, tekan Unduh template CSV, isi, lalu unggah. | Buka bagian Unduh Template dan Panduan ce es ve, tekan Unduh template ce es ve, isi, lalu unggah. | Bagian Unduh Template dan Panduan CSV | 2. Buka bagian 1. Unduh Template dan Panduan CSV, tekan Unduh template CSV | 4.1 |
| 3.2 |  |  | Tekan Validasi dan Pratinjau. | Tekan Validasi dan Pratinjau. | Tombol Validasi dan Pratinjau | 3. Tekan Validasi dan Pratinjau | 3.0 |
| 4.1 | layar | `UI-116-pkm-saldo-pratinjau` | Anda berada di halaman Pratinjau Saldo Awal. | Anda berada di halaman Pratinjau Saldo Awal. | - | - | 4.2 |
| 4.2 |  |  | Periksa pratinjau lalu tekan Ajukan untuk Verifikasi . | Periksa pratinjau lalu tekan Ajukan untuk Verifikasi . | Tombol Ajukan untuk Verifikasi | 4. Periksa pratinjau lalu tekan Ajukan untuk Verifikasi  | 5.0 |
| 5.1 | layar | `UI-117-pkm-saldo-verif` | Anda berada di halaman Verifikasi Saldo Awal (peninjau). | Anda berada di halaman Verifikasi Saldo Awal (peninjau). | - | - | 5.1 |
| 5.2 |  |  | Peninjau berbeda menekan Verifikasi dan Posting atau Tolak Pengajuan. [pangkas] | Peninjau berbeda menekan Verifikasi dan Posting atau Tolak Pengajuan. | Tombol Verifikasi dan Posting | 5. Peninjau berbeda menekan Verifikasi dan Posting | 6.1 |
| 6.1 | penutup | - | Saldo awal Diposting; stok dan jurnal Puskesmas bertambah; Puskesmas dapat. [pangkas] | Saldo awal Diposting; stok dan jurnal Puskesmas bertambah; Puskesmas dapat. | - | - | 6.6 |
| 6.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-LPL-03 Memverifikasi awal LPLPO atau menolak ke Puskesmas (perkiraan 52 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 67. Memverifikasi awal LPLPO atau menolak ke Puskesmas. | Bab 67. Memverifikasi awal el pe el pe o atau menolak ke Puskesmas. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: PIC Gudang memeriksa kelengkapan dan memverifikasi atau mengembalikannya. | Tujuan: pik Gudang memeriksa kelengkapan dan memverifikasi atau mengembalikannya. | - | - | 7.0 |
| 2.1 | layar | `UI-131-lplpo-daftar` | Anda berada di halaman Daftar LPLPO. | Anda berada di halaman Daftar el pe el pe o. | - | - | 3.6 |
| 2.2 |  |  | Buka LPLPO, saring status Diajukan, pilih dokumen. | Buka el pe el pe o, saring status Diajukan, pilih dokumen. | Tabel LPLPO | 1. Buka LPLPO, saring status Diajukan, pilih dokumen | 4.6 |
| 3.1 | layar | `UI-136-lplpo-detail-diajukan` | Anda berada di halaman Detail LPLPO (Diajukan). | Anda berada di halaman Detail el pe el pe o (Diajukan). | - | - | 4.4 |
| 3.2 |  |  | Periksa isi; tekan Verifikasi Awal PIC. | Periksa isi; tekan Verifikasi Awal pik. | Tombol Verifikasi Awal PIC | 2. Periksa isi; tekan Verifikasi Awal PIC | 3.8 |
| 4.1 | layar | `UI-137-lplpo-tolak` | Anda berada di halaman Tolak ke Puskesmas. | Anda berada di halaman Tolak ke Puskesmas. | - | - | 4.0 |
| 4.2 |  |  | Bila tidak sesuai, tekan Tolak, isi Alasan Penolakan, lalu tekan Tolak LPLPO. | Bila tidak sesuai, tekan Tolak, isi Alasan Penolakan, lalu tekan Tolak el pe el pe o. | Tombol Tolak LPLPO | 4. Pada jendela Tolak LPLPO ke Puskesmas, isi Alasan Penolakan lalu tekan Tolak LPLPO | 5.3 |
| 5.1 | penutup | - | Terverifikasi PIC, atau Ditolak ke Puskesmas dengan alasan. | Terverifikasi pik, atau Ditolak ke Puskesmas dengan alasan. | - | - | 5.3 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-LPL-04 Meninjau, mengisi pemberian, dan membuat distribusi LPLPO (perkiraan 49 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 68. Meninjau, mengisi pemberian, dan membuat distribusi LPLPO. | Bab 68. Meninjau, mengisi pemberian, dan membuat distribusi el pe el pe o. | - | - | 5.9 |
| 1.2 |  |  | Tujuan: PIC Gudang menetapkan jumlah pemberian per barang sehingga distribusi draft. | Tujuan: pik Gudang menetapkan jumlah pemberian per barang sehingga distribusi draft. | - | - | 7.3 |
| 2.1 | layar | `UI-138-lplpo-review` | Buka LPLPO Terverifikasi PIC, tekan Tinjau & Isi Pemberian. [pangkas] | Buka el pe el pe o Terverifikasi pik, tekan Tinjau & Isi Pemberian. | Tabel barang | 1. Buka LPLPO Terverifikasi PIC | 5.3 |
| 2.2 |  |  | Isi Pemberian tiap barang. | Isi Pemberian tiap barang. | Kolom Pemberian | 2. Isi Pemberian tiap barang | 2.8 |
| 2.3 |  |  | Tekan Simpan & Buat Distribusi. | Tekan Simpan & Buat Distribusi. | Tombol Simpan & Buat Distribusi | 3. Tekan Simpan & Buat Distribusi | 3.2 |
| 3.1 | layar | `UI-139-lplpo-detail-siap` | Anda berada di halaman Detail LPLPO (Siap Distribusi). | Anda berada di halaman Detail el pe el pe o (Siap Distribusi). | - | - | 5.0 |
| 3.2 |  |  | Status Siap Distribusi; lanjutkan di T-DST-02 sampai T-DST-04. [pangkas] | Status Siap Distribusi; lanjutkan di T-DST-02 sampai T-DST-04. | Kolom status | 4. Status Siap Distribusi; lanjutkan di T-DST-02 sampai | 5.6 |
| 4.1 | penutup | - | LPLPO Siap Distribusi dan dokumen Distribusi tipe LPLPO Draft terbentuk. | el pe el pe o Siap Distribusi dan dokumen Distribusi tipe el pe el pe o Draft terbentuk. | - | - | 6.3 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-LPL-05 Mengadopsi saldo awal terverifikasi ke LPLPO (perkiraan 31 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 69. Mengadopsi saldo awal terverifikasi ke LPLPO. | Bab 69. Mengadopsi saldo awal terverifikasi ke el pe el pe o. | - | - | 4.9 |
| 1.2 |  |  | Tujuan: Menyelaraskan LPLPO terikat jurnal dengan saldo awal Puskesmas yang sudah. | Tujuan: Menyelaraskan el pe el pe o terikat jurnal dengan saldo awal Puskesmas yang sudah. | - | - | 7.1 |
| 2.1 | layar | `UI-140-lplpo-adopsi` | Buka halaman adopsi dari LPLPO terkait. | Buka halaman adopsi dari el pe el pe o terkait. | Tabel perbandingan | 1. Buka halaman adopsi dari LPLPO terkait | 3.8 |
| 2.2 |  |  | Periksa perbandingan, lalu tekan Konfirmasi Adopsi. | Periksa perbandingan, lalu tekan Konfirmasi Adopsi. | Tombol Konfirmasi Adopsi | 3. Tekan Konfirmasi Adopsi | 4.7 |
| 3.1 | penutup | - | Saldo awal LPLPO sesuai saldo awal terverifikasi. | Saldo awal el pe el pe o sesuai saldo awal terverifikasi. | - | - | 4.6 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

## Bagian 4. Auditor dan laporan

### T-EXP-04 Membaca laporan audit kedaluwarsa (perkiraan 26 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 45. Membaca laporan audit kedaluwarsa. | Bab 45. Membaca laporan audit kedaluwarsa. | - | - | 4.0 |
| 1.2 |  |  | Tujuan: Melihat riwayat dokumen kedaluwarsa untuk audit, dengan CSV dan cetak. | Tujuan: Melihat riwayat dokumen kedaluwarsa untuk audit, dengan ce es ve dan cetak. | - | - | 6.8 |
| 2.1 | layar | `UI-080-exp-audit` | Tekan Generate Expired Audit Report; atur filter. | Tekan Generate Expired Audit Report; atur filter. | Pilihan Basis Tanggal | 1. Tekan Generate Expired Audit Report | 3.7 |
| 2.2 |  |  | Tekan Download CSV atau Print / Save PDF. | Tekan Download ce es ve atau Print / Save PDF. | Tombol Download CSV | 2. Tekan Download CSV atau Print / Save PDF | 2.4 |
| 3.1 | penutup | - | Laporan tampil dan dapat diunduh. | Laporan tampil dan dapat diunduh. | - | - | 3.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RPT-01 Membaca laporan persediaan (rincian dan rekap) (perkiraan 35 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 49. Membaca laporan persediaan (rincian dan rekap). | Bab 49. Membaca laporan persediaan (rincian dan rekap). | - | - | 5.0 |
| 1.2 |  |  | Tujuan: Melihat posisi persediaan menurut filter periode, lokasi, dan sumber dana. | Tujuan: Melihat posisi persediaan menurut filter periode, lokasi, dan sumber dana. | - | - | 7.1 |
| 2.1 | layar | `UI-087-lap-indeks` | Buka Laporan > Persediaan . | Buka Laporan > Persediaan . | Filter periode | 1. Buka Laporan > Persediaan  | 2.9 |
| 2.2 |  |  | Atur filter lalu baca tabel. | Atur filter lalu baca tabel. | Tabel laporan | 2. Atur filter lalu baca tabel | 3.0 |
| 3.1 | layar | `UI-088-lap-rekap` | Anda berada di halaman Laporan: Persediaan (Rekap). | Anda berada di halaman Laporan: Persediaan (Rekap). | - | - | 4.7 |
| 3.2 |  |  | Buka Persediaan untuk ringkasan. | Buka Persediaan untuk ringkasan. | Tabel rekap | 3. Buka Persediaan untuk ringkasan | 3.3 |
| 4.1 | penutup | - | Laporan tampil . | Laporan tampil . | - | - | 2.0 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RPT-02 Membaca laporan penerimaan hibah, pengadaan, kadaluarsa, dan pengeluaran (perkiraan 37 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 50. Membaca laporan penerimaan hibah, pengadaan, kadaluarsa, dan pengeluaran. | Bab 50. Membaca laporan penerimaan hibah, pengadaan, kadaluarsa, dan pengeluaran. | - | - | 7.0 |
| 1.2 |  |  | Tujuan: Memeriksa laporan transaksi per jenis. | Tujuan: Memeriksa laporan transaksi per jenis. | - | - | 4.3 |
| 2.1 | layar | `UI-090-lap-hibah` | Anda berada di halaman Laporan Penerimaan Hibah. | Anda berada di halaman Laporan Penerimaan Hibah. | - | - | 4.5 |
| 2.2 |  |  | Pilih laporan dari menu Laporan; atur periode. | Pilih laporan dari menu Laporan; atur periode. | Filter periode | 1. Pilih laporan dari menu Laporan; atur periode | 4.3 |
| 3.1 | layar | `UI-093-lap-pengeluaran` | Anda berada di halaman Laporan Pengeluaran. | Anda berada di halaman Laporan Pengeluaran. | - | - | 4.1 |
| 3.2 |  |  | Baca tabel dan unduh bila tersedia. | Baca tabel dan unduh bila tersedia. | Tabel laporan | 2. Baca tabel dan unduh bila tersedia | 3.5 |
| 4.1 | penutup | - | Laporan tampil. | Laporan tampil. | - | - | 2.0 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-RPT-03 Memeriksa Riwayat Penomoran dokumen (perkiraan 30 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 51. Memeriksa Riwayat Penomoran dokumen. | Bab 51. Memeriksa Riwayat Penomoran dokumen. | - | - | 4.2 |
| 1.2 |  |  | Tujuan: Melihat nomor resmi yang pernah terbit. | Tujuan: Melihat nomor resmi yang pernah terbit. | - | - | 4.4 |
| 2.1 | layar | `UI-089-lap-penomoran` | Buka Riwayat Penomoran; saring jenis dokumen. | Buka Riwayat Penomoran; saring jenis dokumen. | Filter jenis | 1. Buka Riwayat Penomoran; saring jenis dokumen | 4.3 |
| 2.2 |  |  | Baca nomor, tanggal, dan status. | Baca nomor, tanggal, dan status. | Tabel riwayat | 2. Baca nomor, tanggal, dan status | 3.3 |
| 3.1 | penutup | - | Riwayat nomor tampil; nomor tidak pernah dipakai ulang termasuk setelah dibatalkan . | Riwayat nomor tampil; nomor tidak pernah dipakai ulang termasuk setelah dibatalkan . | - | - | 7.3 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

## Bagian 5. Operator Puskesmas

### T-PKM-01 Mengelola Poli/Pustu (subunit) Puskesmas (perkiraan 39 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 54. Mengelola Poli/Pustu (subunit) Puskesmas. | Bab 54. Mengelola Poli/Pustu (subunit) Puskesmas. | - | - | 4.6 |
| 1.2 |  |  | Tujuan: Mendaftarkan ruang tindakan atau pustu yang tercatat dalam pemakaian. | Tujuan: Mendaftarkan ruang tindakan atau pustu yang tercatat dalam pemakaian. | - | - | 6.7 |
| 2.1 | layar | `UI-099-pkm-subunit-daftar` | Anda berada di halaman Poli/Pustu Puskesmas. | Anda berada di halaman Poli/Pustu Puskesmas. | - | - | 4.2 |
| 2.2 |  |  | Buka Poli/Pustu Puskesmas > tambah. | Buka Poli/Pustu Puskesmas > tambah. | Tombol Tambah | 1. Buka Poli/Pustu Puskesmas > tambah | 3.5 |
| 3.1 | layar | `UI-100-pkm-subunit-buat` | Anda berada di halaman Tambah Poli/Pustu. | Anda berada di halaman Tambah Poli/Pustu. | - | - | 4.0 |
| 3.2 |  |  | Isi nama dan jenis lalu Simpan. | Isi nama dan jenis lalu Simpan. | Pilihan Jenis | 2. Isi nama dan jenis lalu Simpan | 3.2 |
| 4.1 | penutup | - | Subunit muncul pada daftar dan dapat dipakai pada pemakaian. | Subunit muncul pada daftar dan dapat dipakai pada pemakaian. | - | - | 5.4 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-02 Membuat dan mengajukan Permintaan Barang Puskesmas (perkiraan 46 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 55. Membuat dan mengajukan Permintaan Barang Puskesmas. | Bab 55. Membuat dan mengajukan Permintaan Barang Puskesmas. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Meminta barang ke Instalasi di luar siklus LPLPO. | Tujuan: Meminta barang ke Instalasi di luar siklus el pe el pe o. | - | - | 5.2 |
| 2.1 | layar | `UI-101-pkm-minta-daftar` | Anda berada di halaman Permintaan Barang. | Anda berada di halaman Permintaan Barang. | - | - | 4.0 |
| 2.2 |  |  | Buka Permintaan Barang > Buat Permintaan. | Buka Permintaan Barang > Buat Permintaan. | Tombol Buat Permintaan | 1. Buka Permintaan Barang > Buat Permintaan | 4.0 |
| 3.1 | layar | `UI-102-pkm-minta-buat` | Anda berada di halaman Buat Permintaan Barang. | Anda berada di halaman Buat Permintaan Barang. | - | - | 4.3 |
| 3.2 |  |  | Isi baris barang dan jumlah; Simpan. | Isi baris barang dan jumlah; Simpan. | Baris barang | 2. Isi baris barang dan jumlah; Simpan | 3.6 |
| 4.1 | layar | `UI-103-pkm-minta-detail-draft` | Anda berada di halaman Detail Permintaan (Draft). | Anda berada di halaman Detail Permintaan (Draft). | - | - | 4.6 |
| 4.2 |  |  | Tekan Ajukan. | Tekan Ajukan. | Tombol Ajukan | 3. Tekan Ajukan | 1.8 |
| 5.1 | penutup | - | Status Diajukan dan menunggu persetujuan Kepala. | Status Diajukan dan menunggu persetujuan Kepala. | - | - | 4.5 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-04 Mengonfirmasi penerimaan barang di Puskesmas (perkiraan 47 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 57. Mengonfirmasi penerimaan barang di Puskesmas. | Bab 57. Mengonfirmasi penerimaan barang di Puskesmas. | - | - | 4.9 |
| 1.2 |  |  | Tujuan: Mengecek barang yang tiba dan menyimpan konfirmasi; hanya yang. | Tujuan: Mengecek barang yang tiba dan menyimpan konfirmasi; hanya yang. | - | - | 6.3 |
| 2.1 | layar | `UI-106-pkm-terima-daftar` | Anda berada di halaman Konfirmasi Penerimaan. | Anda berada di halaman Konfirmasi Penerimaan. | - | - | 4.3 |
| 2.2 |  |  | Tekan Konfirmasi pada distribusi yang menunggu, atau tekan Buka Form Konfirmasi. | Tekan Konfirmasi pada distribusi yang menunggu, atau tekan Buka Form Konfirmasi. | Tautan Konfirmasi distribusi | 1. Tekan Konfirmasi pada distribusi yang menunggu | 3.8 |
| 3.1 | layar | `UI-107-pkm-terima-buat` | Tekan Muat Checklist untuk memuat barang dari distribusi. | Tekan Muat Checklist untuk memuat barang dari distribusi. | Tombol Muat Checklist | 2. Tekan Muat Checklist untuk memuat barang dari distribusi | 5.2 |
| 3.2 | layar | `UI-301-pkm-terima-checklist` | Centang Sesuai pada tiap barang yang benar-benar diterima. | Centang Sesuai pada tiap barang yang benar-benar diterima. | Daftar checklist | 3. Centang Sesuai pada tiap barang yang diterima | 3.6 |
| 3.3 |  |  | Tekan Simpan Draft untuk menyimpan sementara, atau Simpan Konfirmasi bila semua baris sesuai. [pangkas] | Tekan Simpan Draft untuk menyimpan sementara, atau Simpan Konfirmasi bila semua baris sesuai. | Tombol Simpan Konfirmasi | 5. Tekan Simpan Konfirmasi bila semua baris sudah dicentang | 4.3 |
| 4.1 | penutup | - | Status Terkonfirmasi; stok digital Puskesmas bertambah dan masuk penerimaan LPLPO. | Status Terkonfirmasi; stok digital Puskesmas bertambah dan masuk penerimaan el pe el pe o. | - | - | 7.1 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-05 Mencatat pemakaian rinci dan memfinalisasi bulan (perkiraan 43 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 58. Mencatat pemakaian rinci dan memfinalisasi bulan. | Bab 58. Mencatat pemakaian rinci dan memfinalisasi bulan. | - | - | 5.2 |
| 1.2 |  |  | Tujuan: Mengisi pemakaian harian per subunit. | Tujuan: Mengisi pemakaian harian per subunit. | - | - | 4.3 |
| 2.1 | layar | `UI-108-pkm-pakai-daftar` | Anda berada di halaman Pemakaian Rinci Puskesmas. | Anda berada di halaman Pemakaian Rinci Puskesmas. | - | - | 4.6 |
| 2.2 |  |  | Buka Input Pemakaian > Buat Dokumen. | Buka Input Pemakaian > Buat Dokumen. | Tombol Buat Dokumen | 1. Buka Input Pemakaian > Buat Dokumen | 3.6 |
| 3.1 | layar | `UI-302-pkm-pakai-buat` | Pilih bulan; matriks barang dan subunit langsung tampil. | Pilih bulan; matriks barang dan subunit langsung tampil. | Pilihan bulan | 2. Pilih bulan; matriks langsung tampil | 5.1 |
| 3.2 |  |  | Isi jumlah pemakaian dan tekan Simpan Pemakaian. | Isi jumlah pemakaian dan tekan Simpan Pemakaian. | Matriks pemakaian | 3. Isi jumlah pemakaian dan tekan Simpan Pemakaian | 3.3 |
| 3.3 | layar | `UI-109-pkm-pakai-detail` | Setelah lengkap pada akhir bulan, tekan Finalisasi. | Setelah lengkap pada akhir bulan, tekan Finalisasi. | Tombol Finalisasi | 5. Setelah lengkap pada akhir bulan, tekan Finalisasi | 4.7 |
| 4.1 | penutup | - | Pemakaian bulan terkunci dan dapat dipakai LPLPO. | Pemakaian bulan terkunci dan dapat dipakai el pe el pe o. | - | - | 4.6 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-07 Mencatat penarikan barang kedaluwarsa di Puskesmas (perkiraan 54 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 60. Mencatat penarikan barang kedaluwarsa di Puskesmas. | Bab 60. Mencatat penarikan barang kedaluwarsa di Puskesmas. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Mengurangi stok Puskesmas atas barang kedaluwarsa sesuai lapisan. | Tujuan: Mengurangi stok Puskesmas atas barang kedaluwarsa sesuai lapisan. | - | - | 6.4 |
| 2.1 | layar | `UI-110-pkm-kdl-daftar` | Anda berada di halaman Kedaluwarsa Puskesmas. | Anda berada di halaman Kedaluwarsa Puskesmas. | - | - | 4.3 |
| 2.2 |  |  | Buka Kedaluwarsa, tekan Catat penarikan. | Buka Kedaluwarsa, tekan Catat penarikan. | Tombol Catat penarikan | 1. Buka Kedaluwarsa, tekan Catat penarikan | 3.9 |
| 3.1 | layar | `UI-111-pkm-kdl-buat` | Isi tanggal penarikan dan jumlah pada lapisan yang kedaluwarsa. [pangkas] | Isi tanggal penarikan dan jumlah pada lapisan yang kedaluwarsa. | Kolom tanggal penarikan | 2. Isi tanggal penarikan dan jumlah pada lapisan yang | 5.6 |
| 3.2 |  |  | Tekan Simpan dan kurangi stok. | Tekan Simpan dan kurangi stok. | Tombol Simpan dan kurangi stok | 3. Tekan Simpan dan kurangi stok | 3.1 |
| 4.1 | layar | `UI-112-pkm-kdl-koreksi` | Anda berada di halaman Koreksi / batalkan penarikan. | Anda berada di halaman Koreksi / batalkan penarikan. | - | - | 4.8 |
| 4.2 |  |  | Untuk koreksi, buka dokumen, isi alasan, tekan Batalkan penarikan dengan alasan. [pangkas] | Untuk koreksi, buka dokumen, isi alasan, tekan Batalkan penarikan dengan alasan. | Tombol Batalkan penarikan dengan alasan | 5. Untuk koreksi, buka dokumen, isi alasan | 7.0 |
| 5.1 | penutup | - | Stok berkurang; laporan terdampak disimpan dengan jejak revisi. | Stok berkurang; laporan terdampak disimpan dengan jejak revisi. | - | - | 5.6 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-08 Memeriksa stok Puskesmas sendiri (perkiraan 26 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 61. Memeriksa stok Puskesmas sendiri. | Bab 61. Memeriksa stok Puskesmas sendiri. | - | - | 4.0 |
| 1.2 |  |  | Tujuan: Mengecek stok digital fasilitas sendiri. | Tujuan: Mengecek stok digital fasilitas sendiri. | - | - | 4.5 |
| 2.1 | layar | `UI-113-pkm-stok` | Anda berada di halaman Stok Puskesmas (cek mandiri). | Anda berada di halaman Stok Puskesmas (cek mandiri). | - | - | 4.8 |
| 2.2 |  |  | Buka Stok Puskesmas. | Buka Stok Puskesmas. | Tabel stok | 1. Buka Stok Puskesmas | 2.3 |
| 3.1 | penutup | - | Stok per barang/batch tampil dari jurnal. | Stok per barang/batch tampil dari jurnal. | - | - | 4.0 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-09 Menghitung Stock Opname Puskesmas dan menutup hasil (perkiraan 82 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 62. Menghitung Stock Opname Puskesmas dan menutup hasil. | Bab 62. Menghitung Stock Opname Puskesmas dan menutup hasil. | - | - | 5.4 |
| 1.2 |  |  | Tujuan: Menghitung fisik per lokasi pada batas bulan. | Tujuan: Menghitung fisik per lokasi pada batas bulan. | - | - | 4.9 |
| 2.1 | layar | `UI-118-pkm-opn-daftar` | Anda berada di halaman Stock Opname Puskesmas. | Anda berada di halaman Stock Opname Puskesmas. | - | - | 4.3 |
| 2.2 |  |  | Buka Stock Opname Puskesmas, tekan Mulai hitung. | Buka Stock Opname Puskesmas, tekan Mulai hitung. | Tombol Mulai hitung | 1. Buka Stock Opname Puskesmas, tekan Mulai hitung | 4.5 |
| 3.1 | layar | `UI-119-pkm-opn-mulai` | Anda berada di halaman Mulai Stock Opname. | Anda berada di halaman Mulai Stock Opname. | - | - | 4.0 |
| 3.2 |  |  | Pilih tahun dan bulan, lalu Simpan. | Pilih tahun dan bulan, lalu Simpan. | Pilihan bulan | 2. Pilih tahun dan bulan, lalu Simpan | 3.5 |
| 4.1 | layar | `UI-120-pkm-opn-detail` | Anda berada di halaman Detail Stock Opname. | Anda berada di halaman Detail Stock Opname. | - | - | 4.1 |
| 4.2 |  |  | Pada detail, tekan Isi hitungan pada tiap lokasi di Cakupan lokasi. | Pada detail, tekan Isi hitungan pada tiap lokasi di Cakupan lokasi. | Cakupan lokasi | 3. Pada detail, tekan Isi hitungan pada tiap lokasi | 4.5 |
| 5.1 | layar | `UI-121-pkm-opn-lokasi` | Anda berada di halaman Hitungan per Lokasi. | Anda berada di halaman Hitungan per Lokasi. | - | - | 4.1 |
| 5.2 |  |  | Tekan Tambah hasil hitung. | Tekan Tambah hasil hitung. | Tombol Tambah hasil hitung | 4. Tekan Tambah hasil hitung | 2.8 |
| 6.1 | layar | `UI-122-pkm-opn-barang` | Anda berada di halaman Tambah Hasil Hitung. | Anda berada di halaman Tambah Hasil Hitung. | - | - | 4.1 |
| 6.2 |  |  | Isi barang, jumlah terhitung, dan kondisi; Simpan. | Isi barang, jumlah terhitung, dan kondisi; Simpan. | Kolom jumlah terhitung | 5. Isi barang, jumlah terhitung, dan kondisi; Simpan | 4.6 |
| 7.1 | layar | `UI-121-pkm-opn-lokasi` | Anda berada di halaman Hitungan per Lokasi. | Anda berada di halaman Hitungan per Lokasi. | - | - | 4.1 |
| 7.2 |  |  | Tekan Simpan lokasi. | Tekan Simpan lokasi. | Tombol Simpan lokasi | 6. Tekan Simpan lokasi | 2.3 |
| 8.1 | layar | `UI-120-pkm-opn-detail` | Anda berada di halaman Detail Stock Opname. | Anda berada di halaman Detail Stock Opname. | - | - | 4.1 |
| 8.2 |  |  | Selama ada hambatan pada Perbandingan sementara, tombol penutup belum tampil; bila tidak ada hambatan, tekan Tutup hasil hitung. | Selama ada hambatan pada Perbandingan sementara, tombol penutup belum tampil; bila tidak ada hambatan, tekan Tutup hasil hitung. | Peringatan perbandingan sementara | 7. Periksa Perbandingan sementara; bila tidak ada hambatan, tekan Tutup hasil hitung | 4.6 |
| 9.1 | penutup | - | Hitungan ditutup; revisi dapat dicetak. | Hitungan ditutup; revisi dapat dicetak. | - | - | 3.8 |
| 9.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-10 Menindaklanjuti selisih opname Puskesmas (perkiraan 60 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 63. Menindaklanjuti selisih opname Puskesmas. | Bab 63. Menindaklanjuti selisih opname Puskesmas. | - | - | 4.6 |
| 1.2 |  |  | Tujuan: Mengajukan tindakan rekonsiliasi (pengurangan hilang/rusak. | Tujuan: Mengajukan tindakan rekonsiliasi (pengurangan hilang/rusak. | - | - | 6.0 |
| 2.1 | layar | `UI-120-pkm-opn-detail` | Anda berada di halaman Detail Stock Opname. | Anda berada di halaman Detail Stock Opname. | - | - | 4.1 |
| 2.2 |  |  | Operator membuka selisih dan menambah bukti. | Operator membuka selisih dan menambah bukti. | Tabel perbandingan | 1. Operator membuka selisih dan menambah bukti | 4.2 |
| 3.1 | layar | `UI-123-pkm-opn-tindakan` | Anda berada di halaman Ajukan Tindakan Rekonsiliasi. | Anda berada di halaman Ajukan Tindakan Rekonsiliasi. | - | - | 4.8 |
| 3.2 |  |  | Operator memilih jenis tindakan , isi alasan, Simpan. | Operator memilih jenis tindakan , isi alasan, Simpan. | Pilihan jenis tindakan | 2. Operator memilih jenis tindakan , isi alasan, Simpan | 4.9 |
| 4.1 | layar | `UI-124-pkm-opn-putus` | Anda berada di halaman Tinjau Permintaan Tindakan. | Anda berada di halaman Tinjau Permintaan Tindakan. | - | - | 4.6 |
| 4.2 |  |  | Peninjau Gudang meninjau dan memutuskan. | Peninjau Gudang meninjau dan memutuskan. | Rincian permintaan | 3. Peninjau Gudang meninjau dan memutuskan | 3.9 |
| 5.1 | layar | `UI-125-pkm-opn-cetak` | Anda berada di halaman Cetak Revisi Stock Opname. | Anda berada di halaman Cetak Revisi Stock Opname. | - | - | 4.6 |
| 5.2 |  |  | Cetak revisi bila perlu. | Cetak revisi bila perlu. | Tabel perbandingan | 4. Cetak revisi bila perlu | 2.6 |
| 6.1 | penutup | - | Tindakan disetujui diposting sebagai penyesuaian; hitungan Direkonsiliasi. | Tindakan disetujui diposting sebagai penyesuaian; hitungan Direkonsiliasi. | - | - | 6.5 |
| 6.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-PKM-11 Membaca laporan Puskesmas dan Persediaan Puskesmas (perkiraan 61 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 64. Membaca laporan Puskesmas dan Persediaan Puskesmas. | Bab 64. Membaca laporan Puskesmas dan Persediaan Puskesmas. | - | - | 5.3 |
| 1.2 |  |  | Tujuan: Melihat riwayat penerimaan, riwayat pemakaian, rincian. | Tujuan: Melihat riwayat penerimaan, riwayat pemakaian, rincian. | - | - | 5.6 |
| 2.1 | layar | `UI-126-pkm-lap-terima` | Anda berada di halaman Laporan: Riwayat Penerimaan. | Anda berada di halaman Laporan: Riwayat Penerimaan. | - | - | 4.7 |
| 2.2 |  |  | Buka Laporan Puskesmas > Riwayat Penerimaan. | Buka Laporan Puskesmas > Riwayat Penerimaan. | Tabel laporan | 1. Buka Laporan Puskesmas > Riwayat Penerimaan | 4.2 |
| 3.1 | layar | `UI-127-pkm-lap-pakai` | Anda berada di halaman Laporan: Riwayat Pemakaian. | Anda berada di halaman Laporan: Riwayat Pemakaian. | - | - | 4.6 |
| 3.2 |  |  | Atau Riwayat Pemakaian. | Atau Riwayat Pemakaian. | Tabel laporan | 2. Atau Riwayat Pemakaian | 2.6 |
| 4.1 | layar | `UI-128-pkm-lap-persediaan` | Anda berada di halaman Laporan: Rincian Laporan Persediaan. | Anda berada di halaman Laporan: Rincian Laporan Persediaan. | - | - | 5.3 |
| 4.2 |  |  | Atau Rincian Laporan Persediaan. | Atau Rincian Laporan Persediaan. | Tabel laporan | 3. Atau Rincian Laporan Persediaan | 3.3 |
| 5.1 | layar | `UI-129-pkm-lap-rekap` | Anda berada di halaman Laporan: Rekap Laporan Persediaan. | Anda berada di halaman Laporan: Rekap Laporan Persediaan. | - | - | 5.2 |
| 5.2 |  |  | Staf Instalasi melihat Rekap Laporan Persediaan. | Staf Instalasi melihat Rekap Laporan Persediaan. | Tabel rekap | 4. Staf Instalasi melihat Rekap Laporan Persediaan | 4.5 |
| 6.1 | penutup | - | Laporan tampil; Stok Akhir Digital dihitung dari baseline dan penyesuaian. | Laporan tampil; Stok Akhir Digital dihitung dari baseline dan penyesuaian. | - | - | 6.5 |
| 6.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-LPL-01 Membuat LPLPO bulanan Puskesmas (perkiraan 35 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 65. Membuat LPLPO bulanan Puskesmas. | Bab 65. Membuat el pe el pe o bulanan Puskesmas. | - | - | 3.9 |
| 1.2 |  |  | Tujuan: Membuat dokumen LPLPO untuk bulan berjalan dari pemakaian terfinalisasi. | Tujuan: Membuat dokumen el pe el pe o untuk bulan berjalan dari pemakaian terfinalisasi. | - | - | 7.0 |
| 2.1 | layar | `UI-132-lplpo-saya` | Anda berada di halaman LPLPO Saya. | Anda berada di halaman el pe el pe o Saya. | - | - | 3.4 |
| 2.2 |  |  | Buka LPLPO > Buat LPLPO. | Buka el pe el pe o > Buat el pe el pe o. | Tombol Buat LPLPO | 1. Buka LPLPO > Buat LPLPO | 2.6 |
| 3.1 | layar | `UI-133-lplpo-buat` | Pilih bulan dan tahun. | Pilih bulan dan tahun. | Pilihan bulan | 2. Pilih bulan dan tahun | 2.5 |
| 3.2 |  |  | Tekan Simpan. | Tekan Simpan. | Tombol Simpan | 3. Tekan Simpan | 1.8 |
| 4.1 | penutup | - | LPLPO Draft terbentuk dengan barang dan saldo awal terisi dari jurnal. | el pe el pe o Draft terbentuk dengan barang dan saldo awal terisi dari jurnal. | - | - | 6.2 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-LPL-02 Mengisi LPLPO dan mengajukannya (perkiraan 37 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 66. Mengisi LPLPO dan mengajukannya. | Bab 66. Mengisi el pe el pe o dan mengajukannya. | - | - | 3.9 |
| 1.2 |  |  | Tujuan: Melengkapi data LPLPO (langsung atau lewat XLSX). | Tujuan: Melengkapi data el pe el pe o (langsung atau lewat eks el es eks). | - | - | 5.2 |
| 2.1 | layar | `UI-134-lplpo-edit` | Buka LPLPO Draft lalu tekan Isi Data. | Buka el pe el pe o Draft lalu tekan Isi Data. | Tabel barang LPLPO | 1. Buka LPLPO Draft lalu tekan Isi Data | 2.9 |
| 2.2 |  |  | Untuk isian luring: Export XLSX, isi, lalu Import XLSX. | Untuk isian luring: Export eks el es eks, isi, lalu Import eks el es eks. | Tombol Export XLSX | 2. Untuk isian luring: Export XLSX, isi, lalu Import XLSX | 5.0 |
| 2.3 |  |  | Isi kolom, lalu Simpan. | Isi kolom, lalu Simpan. | Tombol Simpan | 3. Isi kolom, lalu Simpan | 2.6 |
| 3.1 | layar | `UI-135-lplpo-detail-draft` | Anda berada di halaman Detail LPLPO (Draft). | Anda berada di halaman Detail el pe el pe o (Draft). | - | - | 4.2 |
| 3.2 |  |  | Tekan Ajukan. | Tekan Ajukan. | Tombol Ajukan | 4. Tekan Ajukan | 1.8 |
| 4.1 | penutup | - | Status Diajukan; menunggu verifikasi PIC Gudang. | Status Diajukan; menunggu verifikasi pik Gudang. | - | - | 4.5 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-LPL-06 Mencetak LPLPO (perkiraan 23 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 70. Mencetak LPLPO. | Bab 70. Mencetak el pe el pe o. | - | - | 2.6 |
| 1.2 |  |  | Tujuan: Mencetak LPLPO atau rekap LPLPO. | Tujuan: Mencetak el pe el pe o atau rekap el pe el pe o. | - | - | 3.9 |
| 2.1 | layar | `UI-141-lplpo-cetak` | Anda berada di halaman Cetak LPLPO. | Anda berada di halaman Cetak el pe el pe o. | - | - | 3.5 |
| 2.2 |  |  | Buka detail LPLPO lalu tekan tombol cetak. | Buka detail el pe el pe o lalu tekan tombol cetak. | Tabel barang | 1. Buka detail LPLPO lalu tekan tombol cetak | 4.0 |
| 3.1 | penutup | - | Halaman cetak tampil. | Halaman cetak tampil. | - | - | 2.4 |
| 3.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

## Bagian 6. IMS Mobile

### T-MOB-01 Memeriksa stok lewat IMS Mobile (perkiraan 36 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 52. Memeriksa stok lewat IMS Mobile. | Bab 52. Memeriksa stok lewat i em es Mobile. | - | - | 3.9 |
| 1.2 |  |  | Tujuan: Mencari stok dan kartu stok dari ponsel. | Tujuan: Mencari stok dan kartu stok dari ponsel. | - | - | 4.5 |
| 2.1 | layar | `UI-094-mob-stok` | Buka IMS Mobile . | Buka i em es Mobile . | Kolom Cari stok | 1. Buka IMS Mobile . Daftar Stok Barang tampil | 2.1 |
| 2.2 |  |  | Ketuk Filter detail untuk memilih lokasi, dana, dan tipe; chip Expired. [pangkas] | Ketuk Filter detail untuk memilih lokasi, dana, dan tipe; chip Expired. | Tombol Filter detail | 2. Ketuk Filter detail untuk memilih lokasi, dana | 6.3 |
| 3.1 | layar | `UI-095-mob-kartu` | Anda berada di halaman IMS Mobile: Kartu Stok. | Anda berada di halaman i em es Mobile: Kartu Stok. | - | - | 4.3 |
| 3.2 |  |  | Ketuk barang untuk membuka kartu stok per batch. | Ketuk barang untuk membuka kartu stok per batch. | Ringkasan Tersedia | 3. Ketuk barang untuk membuka kartu stok per batch | 4.5 |
| 4.1 | penutup | - | Stok dan batch tampil . | Stok dan batch tampil . | - | - | 2.6 |
| 4.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |

### T-MOB-02 Menyetujui distribusi atau verifikasi kedaluwarsa lewat ponsel (perkiraan 50 detik)

| Adegan | Jenis | Layar | Kalimat (teks) | bacaan | fokus | langkah | detik |
|---|---|---|---|---|---|---|---|
| 1.1 | kartu | - | Bab 53. Menyetujui distribusi atau verifikasi kedaluwarsa lewat ponsel. | Bab 53. Menyetujui distribusi atau verifikasi kedaluwarsa lewat ponsel. | - | - | 6.3 |
| 1.2 |  |  | Tujuan: Kepala atau Plh. | Tujuan: Kepala atau pelaksana harian | - | - | 2.6 |
| 2.1 | layar | `UI-096-mob-setuju-inbox` | Buka tab Persetujuan; baca jumlah dokumen menunggu. | Buka tab Persetujuan; baca jumlah dokumen menunggu. | Jumlah menunggu | 1. Buka tab Persetujuan; baca jumlah dokumen menunggu | 4.7 |
| 2.2 |  |  | Ketuk Tinjau distribusi. | Ketuk Tinjau distribusi. | Tombol Tinjau distribusi | 2. Ketuk Tinjau distribusi | 2.6 |
| 3.1 | layar | `UI-097-mob-setuju-detail` | Anda berada di halaman IMS Mobile: Persetujuan Distribusi. | Anda berada di halaman i em es Mobile: Persetujuan Distribusi. | - | - | 5.3 |
| 3.2 |  |  | Periksa barang lalu ketuk Setujui dan konfirmasi. | Periksa barang lalu ketuk Setujui dan konfirmasi. | Tombol Setujui | 3. Periksa barang lalu ketuk Setujui dan konfirmasi | 4.6 |
| 4.1 | layar | `UI-098-mob-exp-detail` | Anda berada di halaman IMS Mobile: Verifikasi Kedaluwarsa. | Anda berada di halaman i em es Mobile: Verifikasi Kedaluwarsa. | - | - | 5.3 |
| 4.2 |  |  | Untuk kedaluwarsa, ketuk Verifikasi & Keluarkan dari Stok; stok langsung berkurang. [pangkas] | Untuk kedaluwarsa, ketuk Verifikasi & Keluarkan dari Stok; stok langsung berkurang. | Tombol Verifikasi & Keluarkan dari Stok | 4. Untuk kedaluwarsa, ketuk Verifikasi & Keluarkan dari | 7.2 |
| 5.1 | penutup | - | Distribusi: stok dicadangkan. | Distribusi: stok dicadangkan. | - | - | 3.0 |
| 5.2 |  |  | Sampai jumpa pada bab berikutnya. | Sampai jumpa pada bab berikutnya. | - | - | 3.3 |
