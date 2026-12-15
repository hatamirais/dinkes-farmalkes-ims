# Peta Bab Panduan Pengguna IMS (DRAFT)

> DRAFT perencanaan isi. Bukan dokumen resmi. Tidak ada nomor, tanggal berlaku, pengesahan, atau nama pejabat. Semua data contoh bersifat sintetis dan ditandai "(contoh)".

## Metadata

| Butir | Nilai |
|---|---|
| Aplikasi | Healthcare IMS (`dinkes-farmalkes-ims`), versi 2.5.0 (berkas `VERSION`) |
| Acuan kode | commit `2f66d91` pada cabang `main`; cabang kerja `docs/dokumen-formal-persiapan` |
| Organisasi pemakai | UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat |
| Sifat dokumen | Peta bab (inventaris isi) untuk Panduan PDF, SOP PDF, dan panduan video |
| Jumlah bab tugas | 70 |
| Jumlah layar yang perlu ditangkap | 143 (lihat `screens.json`) |
| Penulis | Agen (analisis kode saja; aplikasi tidak dijalankan) |
| Penanda | `[cek]` = belum pasti dari kode atau tampilan; semua dikumpulkan di bagian Pertanyaan terbuka |

Seluruh isi diturunkan dari kode pada commit di atas (templat, `views.py`, `urls.py`, `models.py`, `access.py`, `decorators.py`). Label tombol di antara tanda tebal mengikuti templat. Karena aplikasi tidak dijalankan, tampilan akhir (urutan kolom, teks galat di layar) harus dicocokkan saat penangkapan layar.

## 1. Cara memakai panduan (peta pembaca)

Panduan dibagi menurut tugas. Pembaca memilih bagian sesuai jabatannya. Daftar di bawah dihitung dari tabel akses bawaan (bagian 2) dan dapat berbeda bila Admin mengubah akses modul pengguna tertentu.

| Pembaca | Mulai dari bab | Catatan |
|---|---|---|
| Admin (`ADMIN`) | T-GEN-01, T-GEN-02, T-GEN-03, T-SET-01, T-SET-02, T-USR-01, T-USR-02, T-USR-03, T-USR-04, T-USR-05, T-ITM-01, T-ITM-02, T-ITM-03, T-STK-01 ... | 65 bab |
| Kepala Instalasi (`KEPALA`) | T-GEN-01, T-GEN-02, T-GEN-03, T-SET-01, T-SET-02, T-USR-04, T-USR-05, T-ITM-01, T-STK-01, T-STK-02, T-STK-03, T-STK-05, T-RCV-01, T-RCV-02 ... | 54 bab |
| Admin Umum (`ADMIN_UMUM`) | T-GEN-01, T-GEN-02, T-GEN-03, T-ITM-01, T-STK-01, T-STK-02, T-STK-03, T-STK-05, T-RCV-01, T-RCV-04, T-RCV-05, T-SPJ-01, T-SPJ-03, T-DST-01 ... | 28 bab |
| Petugas Gudang (`GUDANG`) | T-GEN-01, T-GEN-02, T-GEN-03, T-ITM-01, T-STK-01, T-STK-02, T-STK-03, T-STK-04, T-STK-05, T-RCV-01, T-RCV-02, T-RCV-04, T-RCV-05, T-SPJ-01 ... | 44 bab |
| Auditor (`AUDITOR`) | T-GEN-01, T-GEN-02, T-GEN-03, T-ITM-01, T-STK-01, T-STK-02, T-STK-03, T-STK-05, T-DST-08, T-EXP-01, T-EXP-04, T-RPT-01, T-RPT-02, T-RPT-03 ... | 16 bab |
| Operator Puskesmas (`PUSKESMAS`) | T-GEN-01, T-GEN-02, T-GEN-03, T-PKM-01, T-PKM-02, T-PKM-04, T-PKM-05, T-PKM-07, T-PKM-08, T-PKM-09, T-PKM-10, T-PKM-11, T-LPL-01, T-LPL-02 ... | 15 bab |

Aturan umum bacaan: setiap bab berurut Tujuan, Siapa, Sebelum mulai, Langkah, Gambar, Hasil yang terlihat, Perhatikan, Jika gagal. Satu langkah satu tindakan. Nama tombol dan menu ditebalkan persis seperti di layar.

## 2. Peran dan akses modul (dihitung dari kode)

Sumber: `backend/apps/users/models.py` (`User.Role`, `ModuleAccess.Module`, `ModuleAccess.Scope`) dan `backend/apps/users/access.py` (`ROLE_DEFAULT_SCOPES`). Tabel dibuat oleh skrip yang membaca kedua berkas itu, bukan disalin tangan. Skop berurutan: Tidak Ada (NONE) < Lihat (VIEW) < Operasional (OPERATE) < Persetujuan (APPROVE) < Kelola (MANAGE). Admin dapat menimpa skop per pengguna (bagian Akses Modul), dan Superuser melewati semua pemeriksaan.

| Modul | Admin | Kepala Instalasi | Admin Umum | Petugas Gudang | Auditor | Operator Puskesmas |
|---|---|---|---|---|---|---|
| Manajemen User (`users`) | Kelola | Lihat | Tidak Ada | Tidak Ada | Tidak Ada | Tidak Ada |
| Master Barang (`items`) | Kelola | Lihat | Lihat | Lihat | Lihat | Tidak Ada |
| Stok (`stock`) | Kelola | Lihat | Lihat | Operasional | Lihat | Tidak Ada |
| Penerimaan (`receiving`) | Kelola | Persetujuan | Operasional | Operasional | Lihat | Tidak Ada |
| SPJ / Pengadaan (`procurement`) | Kelola | Persetujuan | Operasional | Operasional | Lihat | Tidak Ada |
| Distribusi (`distribution`) | Kelola | Persetujuan | Operasional | Operasional | Lihat | Tidak Ada |
| Alokasi (`allocation`) | Kelola | Persetujuan | Operasional | Operasional | Lihat | Tidak Ada |
| Recall / Retur (`recall`) | Kelola | Persetujuan | Tidak Ada | Operasional | Lihat | Tidak Ada |
| Kadaluarsa (`expired`) | Kelola | Persetujuan | Tidak Ada | Operasional | Lihat | Tidak Ada |
| Stock Opname (`stock_opname`) | Kelola | Persetujuan | Tidak Ada | Operasional | Lihat | Tidak Ada |
| Laporan (`reports`) | Kelola | Lihat | Lihat | Lihat | Lihat | Tidak Ada |
| Laporan Puskesmas (`puskesmas_reports`) | Tidak Ada | Tidak Ada | Tidak Ada | Tidak Ada | Tidak Ada | Lihat |
| Admin Panel (`admin_panel`) | Kelola | Tidak Ada | Tidak Ada | Tidak Ada | Tidak Ada | Tidak Ada |
| Permintaan Puskesmas (`puskesmas`) | Kelola | Persetujuan | Lihat | Lihat | Lihat | Operasional |
| LPLPO (`lplpo`) | Kelola | Persetujuan | Lihat | Operasional | Lihat | Operasional |

Catatan aturan akses (dari `core/decorators.py`, `users/access.py`, dan AGENTS.md per aplikasi):

- Dua lapis terpisah: izin Django (`has_perm`) dan skop modul (`ModuleAccess`). `perm_required` meloloskan pengguna bila punya izin Django atau skop modul yang setara (lihat: VIEW; tambah/ubah/hapus: OPERATE; untuk modul Manajemen User, selain lihat: MANAGE). Penolakan: "Anda tidak memiliki izin untuk mengakses halaman ini." atau "Anda tidak memiliki level akses modul yang diperlukan."
- Persetujuan Kepala (verifikasi distribusi, verifikasi kedaluwarsa, persetujuan SPJ dan amandemen, penyelesaian selisih opname IFK, finalisasi LPLPO lama) dibatasi pada Admin atau Kepala dengan skop Persetujuan, superuser, atau Plh. Kepala Instalasi yang sah. Persetujuan Recall hanya lewat skop Persetujuan.
- Plh. Kepala Instalasi: hanya Admin Umum atau Petugas Gudang aktif dengan minimal skop Lihat pada modul bersangkutan; Operator Puskesmas tidak pernah memenuhi syarat; delegasi Permintaan Puskesmas/LPLPO memerlukan tautan ke Puskesmas aktif; satu modul satu delegasi pada satu waktu.
- Operator Puskesmas dibatasi pada fasilitas sendiri. Pengecualian saldo awal Puskesmas: superuser atau Petugas Gudang dengan skop LPLPO Operasional, penyusun dan peninjau harus berbeda.
- Halaman Pengaturan (`/settings/`, `/settings/numbering/`) hanya untuk superuser, Admin, dan Kepala Instalasi.
- Pembuatan akun jabatan Admin hanya lewat perintah server (`createsuperuser`); akun superuser otomatis berjabatan Admin.
- Laporan Puskesmas memakai skop terpisah `puskesmas_reports`; staf Instalasi memerlukan izin `users.select_puskesmas_report_facility` atau `users.aggregate_puskesmas_reports` untuk memilih fasilitas atau agregat. Bawaan tabel menunjukkan skop itu hanya untuk Operator Puskesmas [cek: apakah staf Instalasi diberi izin ini di produksi].

## 3. Daftar bab tugas

| ID | Judul | Modul | Pembaca utama | Layar |
|---|---|---|---|---|
| T-GEN-01 | Masuk ke aplikasi dan keluar | core | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas | 5 |
| T-GEN-02 | Mengubah kata sandi sendiri | core | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas | 3 |
| T-GEN-03 | Mengenal Dashboard, menu samping, dan lonceng notifikasi | core | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas | 2 |
| T-SET-01 | Mengatur identitas sistem (Pengaturan Umum) | core | Admin, Kepala Instalasi | 1 |
| T-SET-02 | Mengatur format penomoran dokumen | core | Admin, Kepala Instalasi | 1 |
| T-USR-01 | Membuat akun pengguna baru | users | Admin | 2 |
| T-USR-02 | Mengubah, menonaktifkan, mereset kata sandi, dan menghapus pengguna | users | Admin | 5 |
| T-USR-03 | Menambah banyak pengguna dengan impor CSV | users | Admin | 3 |
| T-USR-04 | Memberi wewenang Plh. Kepala Instalasi (delegasi) | users | Admin, Kepala Instalasi | 2 |
| T-USR-05 | Mencabut delegasi wewenang | users | Admin, Kepala Instalasi | 2 |
| T-ITM-01 | Mencari dan mengekspor daftar barang | items | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 2 |
| T-ITM-02 | Menambah barang baru | items | Admin | 2 |
| T-ITM-03 | Mengubah atau menonaktifkan barang | items | Admin | 3 |
| T-STK-01 | Melihat stok, mencari, dan mengekspor | stock | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 1 |
| T-STK-02 | Membaca Kartu Stok dan mencetaknya | stock | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 2 |
| T-STK-03 | Melihat Log Transaksi stok | stock | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 1 |
| T-STK-04 | Memindahkan stok antarlokasi (Mutasi Lokasi) | stock | Admin, Petugas Gudang | 3 |
| T-STK-05 | Memeriksa stok Puskesmas dari sisi Instalasi | stock | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 1 |
| T-STK-06 | Mengimpor saldo awal gudang IFK (Admin) | stock | Admin | 1 |
| T-RCV-01 | Mencatat penerimaan barang reguler | receiving | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-RCV-02 | Mengoreksi atau membatalkan penerimaan | receiving | Admin, Kepala Instalasi, Petugas Gudang | 1 |
| T-RCV-03 | Mengimpor penerimaan dari CSV | receiving | Kepala Instalasi (skop Persetujuan), superuser | 2 |
| T-RCV-04 | Menerima barang dari rencana penerimaan (SPJ) | receiving | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-RCV-05 | Menutup sisa rencana penerimaan | receiving | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-SPJ-01 | Membuat dan mengajukan SPJ / pengadaan | procurement | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-SPJ-02 | Menyetujui SPJ atau amandemen | procurement | Admin, Kepala Instalasi, Plh. | 1 |
| T-SPJ-03 | Membuat amandemen SPJ, menutup, atau membatalkan SPJ | procurement | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-DST-01 | Membuat distribusi Permintaan Khusus | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-DST-02 | Menyiapkan dan mengajukan distribusi ke Kepala | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-DST-03 | Menyetujui atau mengembalikan distribusi | distribution | Admin, Kepala Instalasi, Plh. | 1 |
| T-DST-04 | Mendistribusikan barang dan mencetak SBBK | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-DST-05 | Membatalkan, mengembalikan ke Draft, atau menghapus distribusi | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-DST-06 | Mengimpor distribusi dari CSV | distribution | Kepala Instalasi (skop Persetujuan), Plh., superuser | 1 |
| T-DST-07 | Membuat distribusi LPLPO manual | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-DST-08 | Melihat laporan distribusi | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 2 |
| T-ALK-01 | Membuat alokasi barang ke banyak Puskesmas | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 5 |
| T-ALK-02 | Mengajukan, menyetujui, atau menolak alokasi | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-ALK-03 | Menyiapkan dan menyerahkan distribusi anak alokasi | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-ALK-04 | Mengembalikan, mereset, atau menghapus alokasi | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-RCL-01 | Membuat dan mengajukan recall / retur | recall | Admin, Kepala Instalasi, Petugas Gudang | 3 |
| T-RCL-02 | Memverifikasi recall dan menandainya selesai | recall | Admin, Kepala Instalasi, Plh. | 2 |
| T-EXP-01 | Memantau barang mendekati kedaluwarsa | expired | Admin, Kepala Instalasi, Petugas Gudang, Auditor | 1 |
| T-EXP-02 | Membuat dan mengajukan dokumen barang kedaluwarsa | expired | Admin, Kepala Instalasi, Petugas Gudang | 3 |
| T-EXP-03 | Memverifikasi dan menandai dimusnahkan | expired | Admin, Kepala Instalasi, Petugas Gudang | 2 |
| T-EXP-04 | Membaca laporan audit kedaluwarsa | expired | Admin, Kepala Instalasi, Petugas Gudang, Auditor | 1 |
| T-OPN-01 | Membuat dan memulai stock opname IFK | stock_opname | Admin, Kepala Instalasi, Petugas Gudang | 3 |
| T-OPN-02 | Memasukkan hasil hitung fisik | stock_opname | Admin, Kepala Instalasi, Petugas Gudang | 2 |
| T-OPN-03 | Menyelesaikan opname dan mencetak laporan selisih | stock_opname | Admin, Kepala Instalasi, Petugas Gudang | 2 |
| T-RPT-01 | Membaca laporan persediaan (rincian dan rekap) | reports | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 2 |
| T-RPT-02 | Membaca laporan penerimaan hibah, pengadaan, kadaluarsa, dan pengeluaran | reports | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 4 |
| T-RPT-03 | Memeriksa Riwayat Penomoran dokumen | reports | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 1 |
| T-MOB-01 | Memeriksa stok lewat IMS Mobile | mobile | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 2 |
| T-MOB-02 | Menyetujui distribusi atau verifikasi kedaluwarsa lewat ponsel | mobile | Admin, Kepala Instalasi | 3 |
| T-PKM-01 | Mengelola Poli/Pustu (subunit) Puskesmas | puskesmas | Admin, Kepala Instalasi, Operator Puskesmas | 2 |
| T-PKM-02 | Membuat dan mengajukan Permintaan Barang Puskesmas | puskesmas | Admin, Kepala Instalasi, Operator Puskesmas | 3 |
| T-PKM-03 | Menyetujui atau menolak Permintaan Barang | puskesmas | Admin, Kepala Instalasi | 2 |
| T-PKM-04 | Mengonfirmasi penerimaan barang di Puskesmas | puskesmas | Admin, Kepala Instalasi, Operator Puskesmas | 2 |
| T-PKM-05 | Mencatat pemakaian rinci dan memfinalisasi bulan | puskesmas | Admin, Kepala Instalasi, Operator Puskesmas | 2 |
| T-PKM-06 | Menyiapkan dan memverifikasi saldo awal Puskesmas | puskesmas | Petugas Gudang, Admin | 4 |
| T-PKM-07 | Mencatat penarikan barang kedaluwarsa di Puskesmas | puskesmas | Admin, Kepala Instalasi, Operator Puskesmas | 3 |
| T-PKM-08 | Memeriksa stok Puskesmas sendiri | puskesmas | Operator Puskesmas | 1 |
| T-PKM-09 | Menghitung Stock Opname Puskesmas dan menutup hasil | puskesmas | Operator Puskesmas | 5 |
| T-PKM-10 | Menindaklanjuti selisih opname Puskesmas | puskesmas | Operator Puskesmas, Petugas Gudang | 4 |
| T-PKM-11 | Membaca laporan Puskesmas dan Persediaan Puskesmas | puskesmas | Operator Puskesmas, Petugas Gudang, Kepala Instalasi, Admin | 5 |
| T-LPL-01 | Membuat LPLPO bulanan Puskesmas | lplpo | Operator Puskesmas | 2 |
| T-LPL-02 | Mengisi LPLPO dan mengajukannya | lplpo | Operator Puskesmas | 2 |
| T-LPL-03 | Memverifikasi awal LPLPO atau menolak ke Puskesmas | lplpo | Petugas Gudang, Admin | 3 |
| T-LPL-04 | Meninjau, mengisi pemberian, dan membuat distribusi LPLPO | lplpo | Petugas Gudang, Admin | 2 |
| T-LPL-05 | Mengadopsi saldo awal terverifikasi ke LPLPO | lplpo | Petugas Gudang, Admin | 1 |
| T-LPL-06 | Mencetak LPLPO | lplpo | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas | 1 |

Jumlah bab per modul: core=5, users=5, items=3, stock=6, receiving=5, procurement=3, distribution=8, allocation=4, recall=2, expired=4, stock_opname=3, puskesmas=11, lplpo=6, reports=3, mobile=2. Total 70.

## 4. Bab tugas

### Umum dan Pengaturan (core)

#### T-GEN-01 Masuk ke aplikasi dan keluar

- **Tujuan**: Masuk ke IMS dengan akun sendiri, mengenali pesan galat masuk, lalu keluar dengan aman.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas. Semua pengguna dengan akun aktif.
- **Sebelum mulai**: Alamat resmi aplikasi dari administrator (panduan ini memakai alamat contoh `https://ims.example.go.id`) [pemilik]; Nama pengguna dan kata sandi dari administrator
- **Rute (nama URL dan path)**: `login` `/login/`; `logout` `/logout/`; `dashboard` `/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka alamat aplikasi. Halaman **Selamat Datang** tampil. (layar `UI-001-login`, peran tangkap ANON, kotak: Kolom Nama Pengguna)
  2. Ketik nama pengguna Anda pada kolom **Nama Pengguna**. (layar `UI-001-login`, peran tangkap ANON, kotak: Kolom Nama Pengguna)
  3. Ketik kata sandi pada kolom **Kata Sandi** (teks bantu: "Minimal 10 karakter sesuai kebijakan sistem"). Tekan ikon mata bila ingin melihat huruf yang diketik. (layar `UI-001-login`, peran tangkap ANON, kotak: Kolom Kata Sandi)
  4. Tekan tombol **Masuk**. (layar `UI-001-login`, peran tangkap ANON, kotak: Tombol Masuk)
  5. Setelah berhasil, **Dashboard** tampil. Untuk keluar, buka menu nama Anda di kanan atas lalu pilih **Keluar**. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Menu pengguna)
  6. Pilih **Keluar**. (layar `UI-006-menu-pengguna`, peran tangkap GUDANG, kotak: Menu Keluar)
- **Gambar**: `UI-001-login`, `UI-004-dasbor-gudang`, `UI-006-menu-pengguna`, `UI-002-login-gagal`, `UI-003-akun-terkunci`
- **Hasil yang terlihat**: Dashboard tampil dan menu samping menyesuaikan jabatan Anda. Setelah **Keluar**, halaman masuk tampil kembali.
- **Jika gagal**:
  - Pesan/gejala "Invalid username or password. Periksa kembali kredensial Anda lalu coba lagi.": Nama pengguna atau kata sandi salah. Periksa huruf besar-kecil. Pesan ini tampil dalam bahasa Inggris pada versi 2.5.0, di kotak peringatan merah di atas formulir dan di bawah kedua kolom; akun nonaktif juga memperoleh pesan yang sama.
  - Pesan/gejala "Akun Terkunci Sementara - "Account locked, try again in N minutes." (berbahasa Inggris) / "Akses sementara dihentikan"": Halaman ini juga memuat kotak **Status** "Locked", **Durasi** "30 Menit", **Tindakan** "Hubungi Admin", dan tombol **Kembali ke Halaman Masuk**. Lima kali gagal masuk mengunci akun selama 30 menit (AXES_FAILURE_LIMIT=5, AXES_COOLOFF_TIME=0,5 jam). Tunggu atau hubungi administrator.
  - Pesan/gejala "Terlalu banyak percobaan pada aksi ini" (halaman 429): Batas percobaan masuk 10 per menit (LOGIN_RATE_LIMIT). Tunggu satu menit.
  - Pesan/gejala "Sesi berakhir sendiri": Sesi berlaku 1 jam sejak aktivitas terakhir dan berakhir saat peramban ditutup (SESSION_COOKIE_AGE=3600).

#### T-GEN-02 Mengubah kata sandi sendiri

- **Tujuan**: Mengganti kata sandi akun sendiri sesuai kebijakan sandi sistem.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas. Semua pengguna yang sudah masuk.
- **Sebelum mulai**: Sudah masuk (T-GEN-01)
- **Rute (nama URL dan path)**: `password_change` `/password/change/`; `password_change_done` `/password/change/done/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu nama Anda di kanan atas, pilih **Ubah Kata Sandi**. (layar `UI-006-menu-pengguna`, peran tangkap GUDANG, kotak: Menu Ubah Kata Sandi)
  2. Ketik kata sandi lama pada **Kata Sandi Lama**. (layar `UI-007-ubah-sandi`, peran tangkap GUDANG, kotak: Kolom Kata Sandi Lama)
  3. Ketik kata sandi baru pada **Kata Sandi Baru**. Minimal 10 karakter. (layar `UI-007-ubah-sandi`, peran tangkap GUDANG, kotak: Kolom Kata Sandi Baru)
  4. Ketik ulang kata sandi baru pada **Konfirmasi Kata Sandi Baru**. (layar `UI-007-ubah-sandi`, peran tangkap GUDANG, kotak: Kolom Konfirmasi Kata Sandi Baru)
  5. Tekan **Simpan Kata Sandi Baru**. (layar `UI-007-ubah-sandi`, peran tangkap GUDANG, kotak: Tombol Simpan Kata Sandi Baru)
  6. Halaman **Kata Sandi Berhasil Diubah** tampil. (layar `UI-008-ubah-sandi-selesai`, peran tangkap GUDANG, kotak: Pesan sukses)
- **Gambar**: `UI-006-menu-pengguna`, `UI-007-ubah-sandi`, `UI-008-ubah-sandi-selesai`
- **Hasil yang terlihat**: Halaman 'Kata Sandi Berhasil Diubah' tampil. Gunakan kata sandi baru saat masuk berikutnya.
- **Jika gagal**:
  - Pesan/gejala "Password harus mengandung setidaknya satu huruf besar (A-Z) / huruf kecil (a-z) / angka (0-9) / karakter spesial": Kata sandi baru kurang memenuhi aturan (StrongPasswordValidator).
  - Pesan/gejala "Kata sandi terlalu umum / hanya angka / mirip data akun / kurang dari 10 karakter": Aturan bawaan Django (CommonPassword, Numeric, UserAttributeSimilarity, MinimumLength=10).
  - Pesan/gejala "Halaman 429": Pengubahan kata sandi dibatasi lima kali per menit (PASSWORD_CHANGE_RATE_LIMIT, nilai bawaan 5/m) dan halaman "Terlalu banyak percobaan pada aksi ini" tampil; tunggu satu menit lalu ulangi.

#### T-GEN-03 Mengenal Dashboard, menu samping, dan lonceng notifikasi

- **Tujuan**: Mengenali bagian layar utama agar mudah menemukan menu dan pekerjaan yang menunggu.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas. Semua pengguna. Isi Dashboard dan menu bergantung pada jabatan dan akses modul.
- **Sebelum mulai**: Sudah masuk (T-GEN-01)
- **Rute (nama URL dan path)**: `dashboard` `/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Menu di sisi kiri dikelompokkan: **Menu Utama**, **Master Data**, **Transaksi**, **Transaksi Stok**, **Laporan**, **Administrasi**, **Konfigurasi**. Hanya menu yang boleh Anda buka yang tampil. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Menu samping)
  2. Bagian **Transaksi Terakhir** menampilkan 10 mutasi stok terbaru (kolom Tanggal, Tipe, Barang, Kuantitas); tombol **Lihat Semua** membuka Log Transaksi. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Tabel Transaksi Terakhir)
  3. Bagian **Aksi Cepat** memuat pintasan **Buat Penerimaan**, **Buat Permintaan Khusus**, **Buat Mutasi Lokasi** (bila akses Anda cukup), dan **Lihat Transaksi**. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Kartu Aksi Cepat)
  4. Ikon lonceng menampilkan jumlah aktivitas yang perlu diperiksa. Tekan untuk melihat daftar modul beserta jumlahnya dan tautan **Lihat Dashboard**; bila kosong tampil "Tidak ada aktivitas baru". Operator Puskesmas hanya melihat lonceng bila ada aktivitas. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Lonceng notifikasi)
  5. Operator Puskesmas melihat Dashboard Puskesmas: ringkasan LPLPO dan permintaan barang fasilitas sendiri, dengan tombol **Buat LPLPO**, **Lihat LPLPO**, dan **Buat Permintaan**. (layar `UI-005-dasbor-puskesmas`, peran tangkap PUSKESMAS, kotak: Ringkasan LPLPO Puskesmas)
- **Gambar**: `UI-004-dasbor-gudang`, `UI-005-dasbor-puskesmas`
- **Hasil yang terlihat**: Anda dapat menemukan menu, pintasan, dan notifikasi.
- **Perhatikan**: Auditor melihat menu samping khusus laporan. Dashboard Auditor berupa halaman **Laporan** dengan **Daftar Laporan** (Riwayat Penomoran, Rekapitulasi, Penerimaan Hibah, Pengadaan, Kadaluarsa, Pengeluaran), tanpa tabel transaksi. Bagian **Mendekati Kedaluwarsa** (batch yang kedaluwarsa dalam 90 hari) tampil bagi pengguna yang berhak melihat modul Kadaluarsa.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin untuk mengakses dashboard inventaris.": Jabatan tidak punya akses modul yang diperlukan Dashboard (403).
  - Pesan/gejala "Akun Anda belum terhubung ke fasilitas puskesmas.": Operator Puskesmas belum dikaitkan ke fasilitas; hubungi administrator (T-USR-02).

#### T-SET-01 Mengatur identitas sistem (Pengaturan Umum)

- **Tujuan**: Mengubah nama platform, nama fasilitas, alamat, telepon, judul header laporan, dan logo yang tampil di aplikasi dan cetakan.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Hanya Super Admin (`ADMIN`/superuser) dan Kepala Instalasi. Tidak memakai fallback skop modul (core/AGENTS.md).
- **Sebelum mulai**: Berkas logo PNG/gambar bila ingin mengganti logo
- **Rute (nama URL dan path)**: `settings` `/settings/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengaturan** lalu **Umum** di bagian **Konfigurasi**. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Kolom Platform label)
  2. Isi **Platform label**, **Facility name**, dan **Header title**. Ketiganya wajib. **Facility phone** dan **Facility address** boleh dikosongkan. Label bidang ini tampil dalam bahasa Inggris pada versi 2.5.0. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Kolom Facility name)
  3. Bila perlu, pilih berkas gambar pada **Logo** (PNG, JPG, JPEG, atau WEBP; maksimal 2 MiB). Biarkan kosong bila tidak ada logo khusus. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Kolom Logo)
  4. Tekan **Simpan Pengaturan Umum**. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Tombol Simpan Pengaturan Umum)
- **Gambar**: `UI-009-pengaturan-umum`
- **Hasil yang terlihat**: Pesan 'Pengaturan umum berhasil diperbarui.' tampil; nama dan logo baru muncul di menu dan cetakan.
- **Jika gagal**:
  - Pesan/gejala "Logo harus berupa file gambar, bukan URL.": Unggah berkas gambar, jangan tempel alamat web.
  - Pesan/gejala "Anda tidak memiliki level akses modul yang diperlukan / izin": Akun bukan Admin atau Kepala (403).

#### T-SET-02 Mengatur format penomoran dokumen

- **Tujuan**: Mengatur templat nomor resmi, periode reset urutan, dan jumlah digit untuk 10 jenis dokumen.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Hanya Super Admin dan Kepala Instalasi.
- **Sebelum mulai**: Memahami bahwa nomor yang sudah terbit tidak berubah dan tidak dipakai ulang
- **Rute (nama URL dan path)**: `numbering_settings` `/settings/numbering/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Pengaturan**, pilih **Penomoran**. Daftar aturan per jenis dokumen tampil (Alokasi, Distribusi LPLPO, Permintaan Khusus, SPJ / Kontrak, Amandemen SPJ, Penerimaan, Recall, Kedaluwarsa, Mutasi Lokasi, Stock Opname). (layar `UI-010-pengaturan-penomoran`, peran tangkap KEPALA, kotak: Baris aturan Penerimaan)
  2. Ubah **Template** nomor. Hanya tanda `{seq}`, `{year}`, `{month}` yang didukung. (layar `UI-010-pengaturan-penomoran`, peran tangkap KEPALA, kotak: Kolom Template)
  3. Pilih **Reset urutan**: Tidak pernah, Tahunan, atau Bulanan. (layar `UI-010-pengaturan-penomoran`, peran tangkap KEPALA, kotak: Pilihan Reset urutan)
  4. Isi **Minimum digit urutan** (1 sampai 12). (layar `UI-010-pengaturan-penomoran`, peran tangkap KEPALA, kotak: Kolom Minimum digit urutan)
  5. Tekan **Simpan Pengaturan Penomoran**. (layar `UI-010-pengaturan-penomoran`, peran tangkap KEPALA, kotak: Tombol Simpan Pengaturan Penomoran)
- **Gambar**: `UI-010-pengaturan-penomoran`
- **Hasil yang terlihat**: Pesan 'Pengaturan penomoran berhasil diperbarui.' tampil. Dokumen berikutnya memakai format baru.
- **Jika gagal**:
  - Pesan/gejala "Galat validasi templat (mis. token tidak dikenal atau tidak memuat {seq})": Perbaiki templat. Pesan yang dapat tampil: "Template nomor dokumen wajib diisi.", "Kurung kurawal pada template tidak valid.", "Placeholder tidak didukung: ...", "Format dan konversi placeholder tidak didukung.", "Template harus memuat {seq} tepat satu kali.", "Rule tahunan harus memuat {year} tepat satu kali.", "Rule bulanan harus memuat {year} dan {month}, masing-masing tepat satu kali.", dan "Hasil template pada urutan maksimum melebihi batas 100 karakter."
  - Pesan/gejala "Nomor tidak bisa diubah manual pada dokumen": Hitungan urutan internal; pengguna tidak mengisi nomor (core/AGENTS.md).

### Pengguna, Akses, dan Delegasi (users)

#### T-USR-01 Membuat akun pengguna baru

- **Tujuan**: Menambahkan akun pengguna dengan jabatan, fasilitas (bila Operator Puskesmas), dan akses modul.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Manajemen User minimal Kelola; izin Django: users.add_user (modul Manajemen User perlu Kelola). Pembuatan jabatan Admin tidak tersedia di aplikasi (hanya perintah server).
- **Sebelum mulai**: Data pengguna: nama pengguna unik, email unik (opsional), nama lengkap, NIP; Untuk Operator Puskesmas: fasilitas Puskesmas aktif sudah ada
- **Rute (nama URL dan path)**: `users:user_list` `/users/`; `users:user_create` `/users/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Manajemen Pengguna** di bagian **Administrasi**, tekan **Tambah Pengguna**. (layar `UI-011-pengguna-daftar`, peran tangkap ADMIN, kotak: Tombol Tambah Pengguna)
  2. Isi **Nama pengguna** (huruf, angka, dan @ . + - _; maksimal 150 karakter), lalu **Full name** (nama lengkap), **NIP**, dan **Alamat email** bila ada. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Kolom Nama pengguna)
  3. Pilih **Jabatan**. Bila Operator Puskesmas, pilih **Facility** (wajib). (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Pilihan Jabatan)
  4. Isi **Password** dan konfirmasinya. Minimal 10 karakter dengan huruf besar, huruf kecil, angka, dan karakter khusus. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Kolom Password)
  5. Buka tab **Akses Modul** di bagian atas formulir (tab **Profil** tampil lebih dulu). Nilai awal mengikuti jabatan; ubah hanya bila perlu. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Tab Akses Modul)
  6. Tekan **Simpan**. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Tombol Simpan)
- **Gambar**: `UI-011-pengguna-daftar`, `UI-012-pengguna-tambah`
- **Hasil yang terlihat**: Pesan 'User <nama> berhasil ditambahkan.' tampil dan pengguna muncul di daftar.
- **Jika gagal**:
  - Pesan/gejala "Username sudah digunakan. / Email sudah digunakan.": Gunakan nama atau email lain.
  - Pesan/gejala "Fasilitas wajib dipilih untuk Operator Puskesmas. / Fasilitas harus berjenis Puskesmas.": Pilih fasilitas berjenis Puskesmas.
  - Pesan/gejala "Role Admin hanya dapat dibuat melalui CLI server.": Jabatan Admin tidak dibuat lewat formulir.
  - Pesan/gejala "Konfirmasi password tidak sama.": Ketik ulang kedua kolom password.

#### T-USR-02 Mengubah, menonaktifkan, mereset kata sandi, dan menghapus pengguna

- **Tujuan**: Memelihara akun yang ada: memperbarui data, mengaktifkan atau menonaktifkan, mereset kata sandi, dan menghapus akun yang tidak terpakai.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Manajemen User minimal Kelola; izin Django: users.change_user / users.delete_user.
- **Sebelum mulai**: Akun yang dikelola bukan akun Admin (akun Admin hanya dapat dikelola superuser)
- **Rute (nama URL dan path)**: `users:user_list` `/users/`; `users:user_detail` `/users/<pk>/`; `users:user_update` `/users/<pk>/edit/`; `users:user_toggle_active` `/users/<pk>/toggle-active/`; `users:user_reset_password` `/users/<pk>/reset-password/`; `users:user_delete` `/users/<pk>/delete/`; `users:user_bulk_action` `/users/bulk-action/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada daftar, cari pengguna lalu klik namanya untuk membuka detail, atau tekan ikon **Ubah <nama pengguna>** pada barisnya. Saklar pada kolom status mengaktifkan atau menonaktifkan akun langsung. Tombol **Export** mengunduh daftar pengguna sebagai CSV (kolom Username, Nama Lengkap, NIP, Email, Jabatan, Fasilitas, Status, Login Terakhir). (layar `UI-011-pengguna-daftar`, peran tangkap ADMIN, kotak: Tabel pengguna)
  2. Detail menampilkan profil, **Akses Modul (UAC)**, dan **Riwayat Delegasi Wewenang**. Tekan **Edit** untuk mengubah. (layar `UI-013-pengguna-detail`, peran tangkap ADMIN, kotak: Tombol Edit)
  3. Ubah data atau akses modul, lalu tekan **Simpan**. **Reset ke Default** mengembalikan akses mengikuti jabatan. (layar `UI-014-pengguna-edit`, peran tangkap ADMIN, kotak: Tombol Simpan)
  4. Untuk mengganti kata sandi pengguna, tekan **Reset Password** pada panel **Info Akun** di halaman edit. (layar `UI-014-pengguna-edit`, peran tangkap ADMIN, kotak: Tombol Reset Password)
  5. Isi **Password Baru** dan **Konfirmasi Password**, lalu tekan **Reset Password**. (layar `UI-015-pengguna-reset-sandi`, peran tangkap ADMIN, kotak: Tombol Reset Password)
  6. Untuk beberapa akun sekaligus, centang kotak pada barisnya; bilah aksi "N dipilih" muncul dengan tombol **Aktifkan**, **Nonaktifkan**, dan **Hapus**. Tombol **Hapus <nama pengguna>** pada baris menghapus satu akun. (layar `UI-016-pengguna-pilih-massal`, peran tangkap ADMIN, kotak: Tombol Nonaktifkan)
- **Gambar**: `UI-011-pengguna-daftar`, `UI-013-pengguna-detail`, `UI-014-pengguna-edit`, `UI-015-pengguna-reset-sandi`, `UI-016-pengguna-pilih-massal`
- **Hasil yang terlihat**: Pesan sukses sesuai tindakan, misalnya 'User <nama> berhasil diperbarui.' atau 'Password untuk <nama> berhasil direset.'.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak dapat menonaktifkan akun Anda sendiri. / Anda tidak dapat menghapus akun Anda sendiri.": Gunakan akun admin lain.
  - Pesan/gejala "User aktif tidak dapat dihapus. Nonaktifkan terlebih dahulu.": Nonaktifkan akun, lalu hapus.
  - Pesan/gejala "User ... tidak dapat dihapus karena masih memiliki data terkait di sistem": Akun sudah pernah dipakai; nonaktifkan saja.
  - Pesan/gejala "Akun admin hanya dapat dikelola oleh superuser.": Hanya superuser yang dapat mengubah akun Admin.
  - Pesan/gejala "Password baru harus diisi. / Konfirmasi password tidak sama.": Lengkapi kedua kolom.

#### T-USR-03 Menambah banyak pengguna dengan impor CSV

- **Tujuan**: Membuat hingga 25 akun sekaligus dari berkas CSV dengan pratinjau dan konfirmasi.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Manajemen User minimal Kelola; izin Django: users.add_user.
- **Sebelum mulai**: Berkas CSV UTF-8 maksimal 1 MiB, maksimal 25 baris, dengan header persis: username, full_name, nip, email, role, facility_code, is_active, password
- **Rute (nama URL dan path)**: `users:user_import_csv` `/users/import/`; `users:user_import_csv_template` `/users/import/template/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Manajemen Pengguna** tekan **Import CSV**. (layar `UI-011-pengguna-daftar`, peran tangkap ADMIN, kotak: Tombol Import CSV)
  2. Unduh templat CSV dari halaman ini lalu isi sesuai panduan kolom. (layar `UI-017-pengguna-import`, peran tangkap ADMIN, kotak: Tautan unduh template)
  3. Pilih berkas CSV yang sudah diisi, lalu tekan **Validasi dan Pratinjau**. (layar `UI-017-pengguna-import`, peran tangkap ADMIN, kotak: Tombol Validasi dan Pratinjau)
  4. Periksa pratinjau. Bila benar, tekan **Konfirmasi Import**. Untuk membatalkan, tekan **Batalkan Import**. (layar `UI-018-pengguna-import-pratinjau`, peran tangkap ADMIN, kotak: Tombol Konfirmasi Import)
- **Gambar**: `UI-011-pengguna-daftar`, `UI-017-pengguna-import`, `UI-018-pengguna-import-pratinjau`
- **Hasil yang terlihat**: Pesan '<n> pengguna berhasil diimpor.' atau 'Import dibatalkan.'. Pratinjau berlaku 15 menit.
- **Perhatikan**: Impor hanya membuat pengguna baru dengan skop bawaan jabatan; jabatan Admin tidak dapat diimpor (users/AGENTS.md).
- **Jika gagal**:
  - Pesan/gejala "Header CSV harus tepat: ...": Pakai templat; jangan ubah nama atau urutan kolom.
  - Pesan/gejala "Maksimal 25 pengguna per file. / File CSV melebihi 1 MiB.": Pecah berkas.
  - Pesan/gejala "Username atau email duplikat dalam CSV.": Hapus baris ganda.
  - Pesan/gejala "Pratinjau kedaluwarsa. Unggah kembali CSV.": Pratinjau lebih dari 15 menit; unggah ulang.
  - Pesan/gejala "facility_code: Kode Puskesmas aktif tidak ditemukan. / Jabatan ini tidak boleh memiliki fasilitas.": Isi kode Puskesmas aktif hanya untuk jabatan yang memerlukannya.

#### T-USR-04 Memberi wewenang Plh. Kepala Instalasi (delegasi)

- **Tujuan**: Menugaskan Admin Umum atau Petugas Gudang sebagai Plh. Kepala Instalasi untuk modul tertentu pada periode tertentu atau sampai dicabut.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Superuser, Admin, dan Kepala Instalasi. Kepala hanya dapat mendelegasikan modul yang ia sendiri berhak menyetujui (skop Persetujuan).
- **Sebelum mulai**: Calon pelaksana harian: pengguna aktif berjabatan Admin Umum atau Petugas Gudang dengan akses minimal Lihat pada modul yang didelegasikan; Untuk modul Permintaan Puskesmas atau LPLPO: pelaksana harian harus terhubung ke Puskesmas aktif
- **Rute (nama URL dan path)**: `users:authority_delegation_list` `/users/acting-authority/`; `users:authority_delegation_create` `/users/acting-authority/new/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Delegasi Wewenang** di bagian **Administrasi**, tekan **Buat Delegasi**. (layar `UI-019-delegasi-daftar`, peran tangkap KEPALA, kotak: Tombol Buat Delegasi)
  2. Pilih orangnya pada **Pelaksana Harian**. (layar `UI-020-delegasi-buat`, peran tangkap KEPALA, kotak: Pilihan Pelaksana Harian)
  3. Centang satu atau lebih **Modul yang Didelegasikan**. (layar `UI-020-delegasi-buat`, peran tangkap KEPALA, kotak: Pilihan Modul yang Didelegasikan)
  4. Pilih **Durasi**: 'Sampai waktu tertentu' atau 'Berlaku sampai dicabut'. Isi **Mulai Berlaku** dan **Berakhir** bila durasi tertentu. (layar `UI-020-delegasi-buat`, peran tangkap KEPALA, kotak: Pilihan Durasi)
  5. Tulis **Alasan / Dasar Penugasan**, misalnya nomor surat tugas. (layar `UI-020-delegasi-buat`, peran tangkap KEPALA, kotak: Kolom Alasan)
  6. Tekan **Simpan Delegasi**. (layar `UI-020-delegasi-buat`, peran tangkap KEPALA, kotak: Tombol Simpan Delegasi)
- **Gambar**: `UI-019-delegasi-daftar`, `UI-020-delegasi-buat`
- **Hasil yang terlihat**: Pesan '<n> delegasi wewenang berhasil dijadwalkan.'. Delegasi tampil di daftar; setelah waktu mulai, pelaksana harian dapat memakai wewenang persetujuan modul itu dan tanda tangan tercatat sebagai 'Plh. Kepala Instalasi'.
- **Perhatikan**: Delegasi tidak memberi akses pengaturan, manajemen pengguna, Admin Panel, atau modul lain (users/AGENTS.md). Istilah di layar: 'Plh. Kepala Instalasi' dan 'Pelaksana Harian'. Dalam panduan 'Plh.' (Pelaksana Harian) dibedakan dari 'Plt.' (Pelaksana Tugas); aplikasi memakai 'Plh.' [pemilik].
- **Jika gagal**:
  - Pesan/gejala "Pelaksana Harian harus merupakan Admin Umum atau Petugas Gudang yang masih aktif.": Pilih pengguna dengan jabatan yang sesuai.
  - Pesan/gejala "... tidak memiliki akses Lihat pada salah satu modul yang dipilih.": Beri akses modul terlebih dahulu (T-USR-02).
  - Pesan/gejala "Periode bertumpang tindih dengan delegasi pada modul: ...": Satu modul hanya boleh punya satu delegasi aktif atau terjadwal pada satu waktu.
  - Pesan/gejala "Waktu berakhir wajib diisi untuk durasi tertentu. / Waktu berakhir harus setelah waktu mulai.": Lengkapi tanggal.
  - Pesan/gejala "Pelaksana Harian harus terhubung ke fasilitas Puskesmas aktif untuk delegasi Puskesmas/LPLPO.": Kaitkan fasilitas pada akun pelaksana.
  - Pesan/gejala "Hanya Kepala Instalasi atau Admin yang dapat mengelola delegasi wewenang.": Akun Anda tidak berhak (403).

#### T-USR-05 Mencabut delegasi wewenang

- **Tujuan**: Mengakhiri lebih awal delegasi yang masih aktif atau terjadwal.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Superuser, Admin, Kepala Instalasi (dengan kewenangan modul terkait).
- **Sebelum mulai**: Delegasi berstatus aktif atau terjadwal (belum berakhir dan belum dicabut)
- **Rute (nama URL dan path)**: `users:authority_delegation_list` `/users/acting-authority/`; `users:authority_delegation_revoke` `/users/acting-authority/<pk>/revoke/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Delegasi Wewenang**, cari delegasi lalu tekan **Cabut**. (layar `UI-019-delegasi-daftar`, peran tangkap KEPALA, kotak: Tombol Cabut)
  2. Tulis **Alasan Pencabutan**. (layar `UI-021-delegasi-cabut`, peran tangkap KEPALA, kotak: Kolom Alasan Pencabutan)
  3. Tekan **Cabut Delegasi**. (layar `UI-021-delegasi-cabut`, peran tangkap KEPALA, kotak: Tombol Cabut Delegasi)
- **Gambar**: `UI-019-delegasi-daftar`, `UI-021-delegasi-cabut`
- **Hasil yang terlihat**: Pesan 'Delegasi wewenang berhasil dicabut.' tampil. Pelaksana harian kehilangan wewenang seketika.
- **Jika gagal**:
  - Pesan/gejala "Delegasi ini sudah dicabut sebelumnya.": Tidak perlu tindakan.
  - Pesan/gejala "Delegasi ini sudah berakhir dan tidak dapat dicabut.": Delegasi berakhir sendiri pada waktunya.

### Master Barang (items)

#### T-ITM-01 Mencari dan mengekspor daftar barang

- **Tujuan**: Menemukan barang di master data dan mengunduh daftarnya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Master Barang minimal Lihat; izin Django: items.view_item.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `items:item_list` `/items/`; `items:item_export` `/items/export/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Barang** di bagian **Master Data**. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tabel barang)
  2. Ketik kode, barcode, atau nama barang pada kolom **Pencarian**; saring juga dengan **Kategori**, **Tipe**, **Esensial**, atau **Terapi Obat**, lalu tekan tombol cari (ikon kaca pembesar). (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Kolom pencarian)
  3. Tekan **Export XLSX** untuk mengunduh daftar hasil pencarian. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tombol Export XLSX)
- **Gambar**: `UI-022-barang-daftar`, `UI-026-barang-auditor`
- **Hasil yang terlihat**: Daftar barang tersaring tampil; berkas unduhan tersimpan di komputer.
- **Perhatikan**: Auditor (hanya berhak Lihat) melihat daftar yang sama, termasuk tombol **Tambah Barang** serta ikon ubah dan hapus, tetapi membuka Tambah, Ubah, atau Hapus menghasilkan halaman 403. Auditor memakai halaman ini hanya untuk membaca dan mengekspor.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin untuk mengakses halaman ini.": Jabatan Anda tidak punya akses Lihat Master Barang (misal Operator Puskesmas).

#### T-ITM-02 Menambah barang baru

- **Tujuan**: Mendaftarkan barang baru ke master data agar dapat dipakai pada penerimaan dan distribusi.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Master Barang minimal Operasional; izin Django: items.add_item. Pada pengaturan bawaan hanya Admin yang memiliki akses Kelola Master Barang; jabatan lain dapat diberi akses tambahan oleh Admin.
- **Sebelum mulai**: Satuan, Kategori, Program, dan Terapi Obat sudah ada, atau dibuat lewat tombol tambah cepat di formulir
- **Rute (nama URL dan path)**: `items:item_create` `/items/create/`; `items:quick_create_unit` `/items/api/quick-create-unit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Barang** tekan **Tambah Barang**. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tombol Tambah Barang)
  2. Isi **Nama barang**. **Barcode** boleh dikosongkan. Kode barang dibuat otomatis oleh sistem. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Kolom Nama barang)
  3. Pilih **Satuan** dan **Kategori**. Bila belum ada, tekan **Tambah Satuan** atau **Tambah Kategori** di samping judul kolom. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Pilihan Satuan)
  4. Atur **Barang program [P]**, **Barang esensial [E]**, **Program**, dan **Terapi Obat** bila berlaku; **Memerlukan tanggal kedaluwarsa** aktif secara bawaan. Atur **Minimum stock** bila perlu peringatan stok rendah. Label **Minimum stock** dan **Description** serta teks bantu di bawah beberapa kolom tampil dalam bahasa Inggris. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Kolom Minimum stock)
  5. Tekan **Simpan**. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Tombol Simpan)
- **Gambar**: `UI-022-barang-daftar`, `UI-023-barang-tambah`
- **Hasil yang terlihat**: Pesan sukses; barang muncul pada daftar dengan kode otomatis.
- **Jika gagal**:
  - Pesan/gejala "Kolom wajib kosong atau nilai tidak valid (galat di bawah kolom)": Lengkapi kolom bertanda wajib.
  - Pesan/gejala "Item dengan Barcode telah ada.": Barcode harus unik; kosongkan bila tidak dipakai. Nama barang yang sama tidak ditolak aplikasi, jadi periksa daftar sebelum menyimpan.
  - Pesan/gejala "Bidang ini tidak boleh kosong. / Minimum stok tidak boleh kurang dari 0.": Lengkapi Nama barang, Satuan, dan Kategori; isi Minimum stock dengan angka 0 atau lebih.

#### T-ITM-03 Mengubah atau menonaktifkan barang

- **Tujuan**: Memperbaiki data barang atau menonaktifkannya (hapus lunak) agar tidak dipakai lagi tanpa menghapus riwayat.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Master Barang minimal Operasional; izin Django: items.change_item / items.delete_item.
- **Sebelum mulai**: Barang sudah ada
- **Rute (nama URL dan path)**: `items:item_update` `/items/<pk>/edit/`; `items:item_delete` `/items/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Cari barang lalu tekan ikon **Ubah <nama barang>** pada barisnya. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tabel barang)
  2. Ubah data lalu tekan **Simpan**. (layar `UI-024-barang-edit`, peran tangkap ADMIN, kotak: Tombol Simpan)
  3. Untuk menonaktifkan, tekan ikon **Hapus <nama barang>** pada barisnya. Halaman **Konfirmasi Penghapusan** bertanya "Apakah Anda yakin ingin menghapus barang berikut?"; tekan **Hapus** (atau **Batal**). (layar `UI-025-barang-hapus`, peran tangkap ADMIN, kotak: Tombol Hapus)
- **Gambar**: `UI-022-barang-daftar`, `UI-024-barang-edit`, `UI-025-barang-hapus`
- **Hasil yang terlihat**: Barang diperbarui. Setelah **Hapus**, barang berstatus nonaktif (is_active=False) dan tidak muncul untuk dokumen baru, tetapi riwayat tetap ada.
- **Jika gagal**:
  - Pesan/gejala "(tidak ada pesan penolakan)": Aplikasi tidak memeriksa stok atau dokumen terbuka sebelum menonaktifkan; pastikan barang tidak sedang dipakai sebelum menekan Hapus. Pesan sukses: "Barang "<nama>" berhasil dihapus." [pemilik]

### Stok, Kartu Stok, dan Mutasi (stock)

#### T-STK-01 Melihat stok, mencari, dan mengekspor

- **Tujuan**: Mengetahui jumlah fisik, cadangan (reserved), dan tersedia per barang, lokasi, batch, dan sumber dana.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `stock:stock_list` `/stock/`; `stock:stock_export_csv` `/stock/export/csv/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stok** di bagian **Master Data**. (layar `UI-027-stok-daftar`, peran tangkap GUDANG, kotak: Tabel stok)
  2. Gunakan **Pencarian**, **Lokasi**, **Sumber Dana**, **ED Dari**, atau **ED Sampai**, lalu tekan **Filter**. Tombol cepat **Semua**, **Kedaluwarsa**, **≤90 Hari**, dan **Aman** (dengan jumlah) menyaring menurut batas kedaluwarsa. (layar `UI-027-stok-daftar`, peran tangkap GUDANG, kotak: Filter lokasi)
  3. Tekan **Unduh CSV** untuk mengunduh hasil. (layar `UI-027-stok-daftar`, peran tangkap GUDANG, kotak: Tombol Unduh CSV)
- **Gambar**: `UI-027-stok-daftar`
- **Hasil yang terlihat**: Stok tampil per lapisan dengan kolom Barang, Lokasi, Batch / Lot (beserta nomor dokumen sumber), Tanggal Kedaluwarsa, Stok Fisik, Reserved, Stok Tersedia, dan Sumber Dana. Tersedia = Fisik - Reserved. Bila tidak ada yang cocok: "Belum ada data stok yang cocok dengan filter."
- **Perhatikan**: Stok yang kedaluwarsa lebih awal diprioritaskan (FEFO); tanpa tanggal kedaluwarsa disusun paling akhir.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin untuk mengakses halaman ini.": Jabatan tanpa akses Lihat Stok.

#### T-STK-02 Membaca Kartu Stok dan mencetaknya

- **Tujuan**: Menelusuri semua mutasi satu barang sepanjang waktu dan mencetak kartu stok.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Barang punya riwayat transaksi
- **Rute (nama URL dan path)**: `stock:stock_card_select` `/stock/stock-card/`; `stock:stock_card_detail` `/stock/stock-card/<item_id>/`; `stock:stock_card_print` `/stock/stock-card/<item_id>/print/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Kartu Stok** di bagian **Transaksi Stok**, pilih barang. (layar `UI-028-kartu-stok-pilih`, peran tangkap GUDANG, kotak: Daftar barang)
  2. Periksa tabel mutasi dan saldo. (layar `UI-029-kartu-stok-detail`, peran tangkap GUDANG, kotak: Tabel mutasi)
  3. Tekan **Cetak** untuk halaman cetak. (layar `UI-029-kartu-stok-detail`, peran tangkap GUDANG, kotak: Tombol Cetak)
- **Gambar**: `UI-028-kartu-stok-pilih`, `UI-029-kartu-stok-detail`
- **Hasil yang terlihat**: Kartu stok barang tampil dan siap dicetak.
- **Perhatikan**: Judul bilah atas halaman Log Transaksi juga tertulis "Kartu Stok" (judul kartunya "Log Transaksi (Seluruh Mutasi)"); keduanya halaman berbeda.
- **Jika gagal**:
  - Pesan/gejala "Barang tidak ditemukan": Pilih barang dari daftar.

#### T-STK-03 Melihat Log Transaksi stok

- **Tujuan**: Memeriksa catatan transaksi stok (ledger) tanpa dapat mengubahnya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_transaction.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `stock:transaction_list` `/stock/transactions/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Log Transaksi**. (layar `UI-030-log-transaksi`, peran tangkap GUDANG, kotak: Tabel transaksi)
  2. Ketik kode, nama, batch, atau catatan pada kolom pencarian dan/atau pilih tipe (**Semua Tipe**, **Masuk**, **Keluar**, **Penyesuaian**, **Retur**), lalu tekan tombol cari. Tidak ada saringan tanggal. (layar `UI-030-log-transaksi`, peran tangkap GUDANG, kotak: Filter jenis transaksi)
- **Gambar**: `UI-030-log-transaksi`
- **Hasil yang terlihat**: Daftar transaksi (Masuk, Keluar, Penyesuaian, Retur) tampil terbaru di atas, 25 per halaman, dengan kolom Tanggal, Tipe, Barang, Batch/Lot, Lokasi, Kuantitas, Ref, Pengguna, dan Catatan; catatan tidak dapat diubah (ledger hanya-tambah).
- **Jika gagal**: Bila tidak ada yang cocok, tabel menampilkan "Belum ada transaksi".

#### T-STK-04 Memindahkan stok antarlokasi (Mutasi Lokasi)

- **Tujuan**: Memindahkan stok dari satu lokasi gudang ke lokasi lain dan menerbitkan nomor mutasi.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Petugas Gudang; syarat modul Stok minimal Operasional; izin Django: stock.add_stocktransfer, stock.change_stocktransfer.
- **Sebelum mulai**: Stok ada di lokasi asal; Lokasi tujuan aktif dan berbeda dari lokasi asal
- **Rute (nama URL dan path)**: `stock:transfer_list` `/stock/transfers/`; `stock:transfer_create` `/stock/transfers/create/`; `stock:transfer_detail` `/stock/transfers/<id>/`; `stock:transfer_complete` `/stock/transfers/<id>/complete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Mutasi Lokasi**, tekan **Buat Mutasi**. (layar `UI-031-mutasi-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Mutasi)
  2. Isi **Tanggal Mutasi** (kolom tampil kosong "mm/dd/yyyy" dan wajib dipilih), lalu pilih **Lokasi Asal** dan **Lokasi Tujuan**; **Catatan Dokumen** boleh dikosongkan. (layar `UI-032-mutasi-buat`, peran tangkap GUDANG, kotak: Pilihan lokasi asal)
  3. Tabel **Daftar Stok di Lokasi Asal** tampil setelah lokasi asal dipilih (dapat dicari lewat **Cari Stok**). Isi **Kuantitas Mutasi** pada baris batch yang dipindahkan, tidak lebih dari kolom **Tersedia**; tombol panah di sampingnya mengisi seluruh jumlah tersedia. (layar `UI-032-mutasi-buat`, peran tangkap GUDANG, kotak: Kolom Kuantitas Mutasi)
  4. Tekan **Simpan Draft**. Draft belum bernomor dan belum memindahkan stok. (layar `UI-032-mutasi-buat`, peran tangkap GUDANG, kotak: Tombol Simpan Draft)
  5. Periksa detail, lalu tekan **Selesaikan Mutasi** dan setujui konfirmasi. (layar `UI-033-mutasi-detail`, peran tangkap GUDANG, kotak: Tombol Selesaikan Mutasi)
- **Gambar**: `UI-031-mutasi-daftar`, `UI-032-mutasi-buat`, `UI-033-mutasi-detail`
- **Hasil yang terlihat**: Setelah Simpan Draft: "Draft mutasi lokasi berhasil dibuat. Nomor dokumen akan diterbitkan saat diselesaikan." Setelah Selesaikan Mutasi: "Mutasi lokasi <nomor> selesai diproses." Status Selesai; nomor mutasi terbit; stok berpindah dengan pasangan transaksi keluar dan masuk. Tidak dapat dibatalkan.
- **Perhatikan**: Konfirmasi di layar: 'Selesaikan mutasi ini? Stok akan dipindahkan dan tidak bisa dibatalkan.'
- **Jika gagal**:
  - Pesan/gejala "Stok tidak cukup untuk <barang> batch <batch>. / Batch <batch> tidak berada di lokasi asal dokumen. / Jumlah mutasi melebihi stok tersedia untuk <barang> batch <batch>.": Kurangi jumlah atau periksa stok tersedia (T-STK-01).
  - Pesan/gejala "Pilih minimal satu item dengan jumlah mutasi valid (> 0). / Periksa kembali baris mutasi yang tidak valid.": Isi jumlah pada sedikitnya satu baris.
  - Pesan/gejala "Lokasi tujuan harus berbeda dari lokasi asal.": Pilih lokasi berbeda.

#### T-STK-05 Memeriksa stok Puskesmas dari sisi Instalasi

- **Tujuan**: Melihat stok Puskesmas (hanya baca) untuk keperluan pemantauan.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Puskesmas memiliki LPLPO pada tahun yang dipilih yang sudah diajukan atau lebih lanjut (dasar perhitungan); Puskesmas tanpa dasar itu tidak tampil. Operator Puskesmas tidak dapat membuka halaman ini
- **Rute (nama URL dan path)**: `stock:puskesmas_stock` `/stock/puskesmas-stock/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stok Puskesmas** di bagian **Master Data**. (layar `UI-034-stok-puskesmas-ifk`, peran tangkap GUDANG, kotak: Filter Puskesmas)
  2. Pilih **Tahun** dan **Puskesmas** (atau cari barang pada **Cari Barang**), tekan **Terapkan Filter**, lalu pilih tab **Penerimaan**, **Pemakaian**, atau **Stok Saat Ini** dan baca tabel. **Reset** mengosongkan saringan. (layar `UI-034-stok-puskesmas-ifk`, peran tangkap GUDANG, kotak: Tabel stok)
- **Gambar**: `UI-034-stok-puskesmas-ifk`
- **Hasil yang terlihat**: Tab **Stok Saat Ini** menampilkan stok digital Puskesmas (hanya baca). Menurut keterangan di layar, stok dihitung dari sisa stok LPLPO terakhir yang dapat dipakai, ditambah penerimaan terkonfirmasi setelahnya, lalu dikurangi pemakaian rinci setelahnya.
- **Jika gagal**: Bila tidak ada data, tampil "Tidak ada data untuk tab ini." Operator Puskesmas memperoleh 403 ("Operator Puskesmas tidak dapat mengakses stok Puskesmas lintas fasilitas.").

#### T-STK-06 Mengimpor saldo awal gudang IFK (Admin)

- **Tujuan**: Memasukkan stok awal gudang dari CSV sekali pada saat go-live.
- **Siapa**: Peran bawaan yang memenuhi: Admin. Hanya Admin/superuser (Admin Django).
- **Sebelum mulai**: Template CSV 'Download Template Saldo Awal'; Kode sumber dana, lokasi, dan barang sudah ada
- **Rute (nama URL dan path)**: `admin:stock_opening_balance_import_csv` `/admin/stock/stock/opening-balance/import-csv/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka Admin Panel, pilih **Stocks**, lalu **Import Saldo Awal**. (layar `UI-035-admin-saldo-awal`, peran tangkap ADMIN, kotak: Format CSV)
  2. Di bawah tabel panduan kolom, pilih berkas CSV pada **File to import** (format **csv**) lalu tekan **SUBMIT**. Halaman Konfirmasi Import menampilkan pratinjau dengan tombol **CONFIRM IMPORT** (atau **Cancel**). Halaman admin ini berbahasa Inggris sebagian dan hanya untuk Admin. (layar `UI-035-admin-saldo-awal`, peran tangkap ADMIN, kotak: Kolom unggah)
- **Gambar**: `UI-035-admin-saldo-awal`
- **Hasil yang terlihat**: Stok awal terposting sebagai transaksi saldo awal (lapisan per dokumen sumber).
- **Jika gagal**:
  - Pesan/gejala "document_number/effective_date tidak konsisten dalam satu dokumen": Satu dokumen satu tanggal efektif (panduan kolom di halaman).

### Penerimaan (receiving)

#### T-RCV-01 Mencatat penerimaan barang reguler

- **Tujuan**: Memasukkan barang yang diterima ke gudang sehingga stok bertambah dan nomor penerimaan terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Penerimaan minimal Operasional; izin Django: receiving.add_receiving.
- **Sebelum mulai**: Dokumen asal barang (faktur, surat jalan, atau berita acara); Supplier, Sumber Dana, dan Tipe Penerimaan sudah ada (bila belum, tambahkan lewat tombol **Tambah Supplier**, **Tambah Sumber Dana**, atau **Tambah Tipe Penerimaan** di formulir); Barang dan Lokasi sudah ada di master.
- **Rute (nama URL dan path)**: `receiving:receiving_list` `/receiving/`; `receiving:receiving_create` `/receiving/create/`; `receiving:receiving_detail` `/receiving/<pk>/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Penerimaan** > **Buat Penerimaan**. Halaman **Daftar Penerimaan** tampil; tekan tombol **Buat Penerimaan** di kanan atas. (layar `UI-036-terima-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Penerimaan)
  2. Pilih **Receiving type** (tipe penerimaan, misalnya Pengadaan atau Hibah) dan isi **Receiving date** (tanggal penerimaan, format DD/MM/YYYY). (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Pilihan tipe penerimaan)
  3. Pilih **Supplier** (wajib untuk tipe Pengadaan) dan **Sumber dana**; isi **Notes** bila perlu. (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Pilihan sumber dana)
  4. Pada **Item Penerimaan**, isi tiap baris: **Barang**, **Kuantitas**, **Batch/Lot**, **Tanggal Kedaluwarsa** (jika wajib), **Harga Satuan**, dan **Lokasi**. Tekan **Tambah Baris** bila barang lebih dari tiga. (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Tabel baris barang)
  5. Tekan **Simpan**. (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
  6. Periksa nomor dokumen, status, dan daftar item pada halaman detail yang tampil. (layar `UI-038-terima-detail`, peran tangkap GUDANG, kotak: Nomor dokumen)
- **Gambar**: `UI-036-terima-daftar`, `UI-037-terima-buat`, `UI-038-terima-detail`
- **Hasil yang terlihat**: Pesan "Penerimaan RCV-... berhasil dibuat." Penerimaan langsung berstatus **Terverifikasi**, nomor dokumen terbit, stok dan transaksi masuk tercatat.
- **Perhatikan**: Nomor dokumen tidak diisi pengguna; nomor terbit otomatis saat stok diposting. Lampiran dokumen tidak dapat diunggah dari formulir ini; lampiran yang sudah tercatat tampil pada detail di bagian **Lampiran Dokumen** dengan tombol **Unduh**. Label sebagian kolom formulir tampil berbahasa Inggris (Receiving type, Receiving date, Supplier, Notes); panduan menulisnya apa adanya.
- **Jika gagal**:
  - Pesan/gejala "Tipe penerimaan wajib dipilih." atau "Supplier wajib diisi untuk tipe penerimaan ini.": Pilih tipe penerimaan; untuk tipe yang mewajibkan supplier (misalnya Pengadaan), pilih Supplier.
  - Pesan/gejala "Tanggal kedaluwarsa wajib diisi untuk barang ini.": Isi tanggal kedaluwarsa bila barang bertanda 'Memerlukan tanggal kedaluwarsa' di Master Barang.
  - Pesan/gejala "Jumlah harus lebih dari 0." atau "Harga satuan tidak boleh negatif.": Perbaiki angka pada baris yang ditandai.
  - Pesan/gejala "Kuantitas wajib diisi." atau "Tambahkan minimal satu item sebelum menyimpan.": Lengkapi baris barang; baris kosong diabaikan.
- **[pemilik]**: Label berbahasa Inggris pada formulir (lihat Pertanyaan terbuka Global 2) dan bantuan teks 'Required for PROCUREMENT type' di bawah Supplier. Siapa yang mengunggah lampiran dokumen penerimaan (hanya tersedia di Django Admin, lihat temuan `temuan/gudang.md`).

#### T-RCV-02 Mengoreksi atau membatalkan penerimaan

- **Tujuan**: Memperbaiki atau membatalkan penerimaan yang salah catat melalui pembalikan ledger (bukan mengubah riwayat).
- **Siapa**: Admin, Kepala Instalasi, atau Petugas Gudang dengan skop Penerimaan minimal Operasional; izin Django: receiving.change_receiving dan receiving.delete_receiving. Admin Umum tidak melihat tombolnya. Hanya untuk penerimaan berstatus **Terverifikasi**.
- **Sebelum mulai**: Penerimaan sudah Terverifikasi; barang belum terpakai atau dicadangkan sehingga stok masih cukup untuk dibalik.
- **Rute (nama URL dan path)**: `receiving:receiving_edit` `/receiving/<pk>/edit/`; `receiving:receiving_delete` `/receiving/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail penerimaan, tekan **Edit** untuk koreksi. Halaman **Edit Penerimaan RCV-...** tampil dengan kolom wajib **Alasan Koreksi**; tanggal penerimaan tidak dapat diubah karena nomor sudah terbit. (layar `UI-038-terima-detail`, peran tangkap GUDANG, kotak: Tombol Edit)
  2. Ubah tipe, supplier, sumber dana, catatan, atau baris barang, isi **Alasan Koreksi**, lalu simpan. Koreksi memposting pembalikan stok lama dan transaksi baru.
  3. Untuk membatalkan, tekan **Batalkan** pada detail. Halaman **Batalkan Penerimaan** menampilkan peringatan; isi **Alasan Pembatalan** lalu tekan **Batalkan Penerimaan** (tombol **Kembali** membatalkan niat). (layar `UI-038-terima-detail`, peran tangkap GUDANG, kotak: Tombol Batalkan)
- **Gambar**: `UI-038-terima-detail`
- **Hasil yang terlihat**: Pesan "Penerimaan RCV-... berhasil dikoreksi." atau "... berhasil dibatalkan." Pembatalan mengubah status menjadi **Dibatalkan**; stok dikurangi lewat transaksi koreksi dan riwayat awal tetap tersimpan. Nomor dokumen yang sudah terbit tidak dipakai ulang.
- **Perhatikan**: Peringatan di halaman batal: "Pembatalan akan mengurangi stok dari penerimaan ini dan menambahkan transaksi koreksi. Riwayat transaksi awal tetap disimpan."
- **Jika gagal**:
  - Pesan/gejala "Hanya penerimaan terverifikasi yang dapat dikoreksi." atau "Hanya penerimaan terverifikasi yang dapat dibatalkan.": Dokumen sudah dibatalkan atau belum terverifikasi.
  - Pesan/gejala "Stok <barang> batch <batch> tidak cukup untuk dikoreksi karena sudah dipakai atau direservasi.": Barang sudah keluar atau dicadangkan; koreksi atau pembatalan tidak dapat dilakukan sampai pemakaian itu dibatalkan.
  - Pesan/gejala "Status penerimaan sudah berubah dan tidak dapat dikoreksi.": Muat ulang halaman detail.
  - Pesan/gejala "Anda tidak memiliki akses untuk mengoreksi penerimaan ini.": Peran Anda tidak termasuk Admin, Kepala Instalasi, atau Petugas Gudang.

#### T-RCV-03 Mengimpor penerimaan dari CSV

- **Tujuan**: Memasukkan banyak baris penerimaan sekaligus lewat CSV dengan pratinjau.
- **Siapa**: Hanya superuser aktif atau Kepala Instalasi dengan skop Persetujuan Penerimaan. Pengguna berjabatan Admin tanpa status superuser tidak memiliki wewenang ini (kode `core/stock_csv_import.py`). Tombol **Import Penerimaan** tampil bagi yang berwenang.
- **Sebelum mulai**: Berkas CSV UTF-8, maksimal 2 MiB, memakai templat dari halaman; Alasan Import (maksimal 500 karakter).
- **Rute (nama URL dan path)**: `receiving:import_csv` `/receiving/import/`; `receiving:import_csv_template` `/receiving/import/template/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada halaman **Daftar Penerimaan** tekan **Import Penerimaan** (tampil bagi Kepala; tidak tampil bagi Petugas Gudang). Halaman **Import Penerimaan** memiliki dua bagian: **1. Unduh Template dan Panduan CSV** dan **2. Impor Data Penerimaan**. (layar `UI-039-terima-impor`, peran tangkap KEPALA, kotak: Bagian Unduh Template dan Panduan CSV)
  2. Buka bagian 1, tekan **Unduh template CSV**, isi sesuai tabel panduan kolom, lalu simpan sebagai CSV UTF-8. (layar `UI-039-terima-impor`, peran tangkap KEPALA, kotak: Bagian Unduh Template dan Panduan CSV)
  3. Pada bagian 2, pilih berkas di **File CSV** dan tulis **Alasan Import**. (layar `UI-039-terima-impor`, peran tangkap KEPALA, kotak: Kolom unggah)
  4. Tekan **Validasi dan Pratinjau**. (layar `UI-039-terima-impor`, peran tangkap KEPALA, kotak: Tombol Validasi dan Pratinjau)
  5. Periksa **Pratinjau N dokumen** (Grup, No. Dokumen Asli, Jumlah Masuk, Tanggal Penerimaan, Barang, Lapisan Stok), lalu tekan **Konfirmasi dan Posting Stok** sebelum batas waktu yang tertulis (15 menit). (layar `UI-040-terima-impor-pratinjau`, peran tangkap KEPALA, kotak: Tombol Konfirmasi dan Posting Stok)
- **Gambar**: `UI-039-terima-impor`, `UI-040-terima-impor-pratinjau`
- **Hasil yang terlihat**: Pesan "N dokumen berhasil diposting ke stok." Stok masuk dicatat pada tanggal konfirmasi; nomor dan tanggal dokumen asli tetap tercatat.
- **Jika gagal**:
  - Pesan/gejala "File CSV melebihi 2 MiB." atau "File CSV harus menggunakan encoding UTF-8.": Simpan ulang berkas dari templat sebagai CSV UTF-8 dan kecilkan ukuran.
  - Pesan/gejala "Gunakan judul kolom dari template: ...": Jangan mengubah nama atau urutan kolom.
  - Pesan/gejala "File CSV harus berisi minimal satu baris data.": Isi sedikitnya satu baris.
  - Pesan/gejala "Pratinjau kedaluwarsa. Unggah kembali CSV." atau "Pratinjau tidak tersedia atau sudah digunakan.": Ulangi dari **Validasi dan Pratinjau** (batas 15 menit; satu pratinjau hanya dapat dikonfirmasi sekali).
  - Pesan/gejala "Anda tidak memiliki izin untuk mengimpor transaksi stok.": Akun bukan superuser atau Kepala berwenang.
- **Perhatikan (galat per baris)**: Galat data tampil dengan awalan "Baris N: ...", misalnya "Baris N: ... tidak ditemukan" (kode barang atau lokasi tidak dikenal), "tanggal_penerimaan tidak boleh di masa depan.", "... wajib diisi untuk item ..." (tanggal kedaluwarsa), dan "jumlah kolom tidak sesuai header."; perbaiki baris yang disebut lalu ulangi validasi.

#### T-RCV-04 Menerima barang dari rencana penerimaan (SPJ)

- **Tujuan**: Mencatat kedatangan barang sesuai SPJ yang disetujui, sebagian atau lengkap.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; izin Django: receiving.add_receiving.
- **Sebelum mulai**: SPJ berstatus Disetujui (rencana penerimaan terbentuk otomatis dan tampil di **Rencana Penerimaan** berstatus **Disetujui** atau **Diterima Sebagian**).
- **Rute (nama URL dan path)**: `receiving:receiving_plan_list` `/receiving/plans/`; `receiving:receiving_plan_detail` `/receiving/plans/<pk>/`; `receiving:receiving_plan_receive` `/receiving/plans/<pk>/receive/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Penerimaan** > **Rencana Penerimaan**, lalu pilih nomor rencana. Halaman memuat catatan bahwa rencana dibuat dari SPJ / Pengadaan yang disetujui. (layar `UI-041-rencana-daftar`, peran tangkap GUDANG, kotak: Tabel rencana)
  2. Pada detail, periksa **Item Rencana** (Rencana, Diterima, Sisa), lalu tekan **Terima Barang**. (layar `UI-042-rencana-detail`, peran tangkap GUDANG, kotak: Tombol Terima Barang)
  3. Pada halaman **Terima Barang dari Rencana**, isi tiap baris yang datang: **Kuantitas Diterima**, **Batch/Lot**, **Tanggal Kedaluwarsa**, **Harga Satuan**, dan **Lokasi**. Kolom **Sisa Rencana** menunjukkan batas jumlah; biarkan 0 untuk barang yang belum datang. (layar `UI-043-rencana-terima`, peran tangkap GUDANG, kotak: Kolom Kuantitas Diterima)
  4. Tekan **Simpan Penerimaan**. (layar `UI-043-rencana-terima`, peran tangkap GUDANG, kotak: Tombol Simpan Penerimaan)
- **Gambar**: `UI-041-rencana-daftar`, `UI-042-rencana-detail`, `UI-043-rencana-terima`
- **Hasil yang terlihat**: Pesan "Penerimaan RCV-... berhasil dicatat." Status rencana menjadi **Diterima Sebagian** atau **Diterima Lengkap**; stok bertambah; riwayat penerimaan tampil di detail rencana.
- **Perhatikan**: Rencana baru tidak dapat dibuat dari menu Penerimaan; alamat pembuatan rencana dialihkan ke formulir SPJ dengan pesan "Rencana penerimaan pengadaan baru dibuat melalui SPJ / Pengadaan." Rencana manual lama (tanpa SPJ) tetap dapat diterima.
- **Jika gagal**:
  - Pesan/gejala "Jumlah melebihi sisa pesanan.": Isi tidak lebih dari kolom Sisa Rencana.
  - Pesan/gejala "Lokasi wajib dipilih.", "Batch/Lot wajib diisi.", "Harga satuan wajib diisi.": Lengkapi kolom pada baris yang jumlah diterimanya lebih dari 0.
  - Pesan/gejala "Tanggal kedaluwarsa wajib diisi untuk barang ini.": Isi tanggal kedaluwarsa.
  - Pesan/gejala "Periksa kembali isian penerimaan.": Ada galat di bawah kolom; perbaiki lalu simpan.
  - Pesan/gejala "Rencana tidak memiliki item aktif untuk diterima.": Semua item sudah dibatalkan atau diterima.
  - Pesan/gejala "Status rencana penerimaan sudah berubah dan tidak dapat menerima barang.": Muat ulang halaman rencana.

#### T-RCV-05 Menutup sisa rencana penerimaan

- **Tujuan**: Menghentikan sisa barang yang tidak akan datang dengan alasan tercatat.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; izin Django: receiving.change_receiving untuk rencana lama; amandemen SPJ memerlukan izin pengadaan (lihat T-SPJ-03).
- **Sebelum mulai**: Rencana berstatus Disetujui atau Diterima Sebagian dan masih memiliki sisa.
- **Rute (nama URL dan path)**: `receiving:receiving_plan_close_items` `/receiving/plans/<pk>/close-items/`; `receiving:receiving_plan_close` `/receiving/plans/<pk>/close/`; `procurement:amendment_create` `/procurement/<pk>/amend/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada detail rencana dari SPJ, tekan **Buat Amandemen**. Tombol **Tutup Sisa** tidak tampil untuk rencana dari SPJ. (layar `UI-042-rencana-detail`, peran tangkap GUDANG, kotak: Tombol Buat Amandemen)
  2. Pada formulir **Buat Amandemen SPJ**, ubah **Qty Kontrak Baru** pada baris yang sisanya tidak akan datang (tidak boleh lebih kecil dari jumlah yang sudah diterima), isi **Notes** bila perlu, lalu tekan **Simpan**. Ajukan dan setujui amandemen sesuai bab T-SPJ-03. (layar `UI-044-rencana-tutup-sisa`, peran tangkap GUDANG, kotak: Kolom Notes)
  3. Untuk rencana manual lama (tanpa SPJ), tombol **Tutup Sisa** pada detail rencana membuka tabel penutupan sisa: centang **Batalkan**, isi **Alasan Pembatalan** tiap baris, lalu tekan **Tutup Sisa**. (tidak ada layar tangkap; data contoh tidak memuat rencana lama)
- **Gambar**: `UI-042-rencana-detail`, `UI-044-rencana-tutup-sisa`
- **Hasil yang terlihat**: Rencana dari SPJ: rencana disinkronkan setelah amandemen disetujui Kepala. Rencana lama: pesan "Rencana penerimaan RCV-... ditutup."
- **Perhatikan**: Alamat `/receiving/plans/<pk>/close-items/` untuk rencana dari SPJ dialihkan ke formulir amandemen dengan pesan "Rencana penerimaan dari SPJ harus ditutup melalui amandemen pengadaan." (layar `UI-044-rencana-tutup-sisa` memperlihatkan pesan ini).
- **Jika gagal**:
  - Pesan/gejala "Alasan pembatalan wajib diisi." (rencana lama): Isi alasan pada baris yang dicentang.
  - Pesan/gejala "Masih ada item bersisa yang belum dibatalkan. Tandai item tersebut untuk menutup rencana." (rencana lama): Centang semua baris yang masih bersisa.
  - Pesan/gejala "Hanya rencana penerimaan disetujui/parsial yang dapat ditutup.": Status rencana tidak memungkinkan.
  - Pesan/gejala "Jumlah revisi untuk <barang> tidak boleh lebih kecil dari jumlah yang sudah diterima (N).": Naikkan Qty Kontrak Baru.
- **[pemilik]**: Apakah petugas masih membutuhkan penjelasan tentang rencana lama (tanpa SPJ) di panduan, atau cukup alur amandemen.

### SPJ / Pengadaan (procurement)

#### T-SPJ-01 Membuat dan mengajukan SPJ / pengadaan

- **Tujuan**: Menyusun dokumen pengadaan dan mengajukannya agar nomor internal terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul SPJ / Pengadaan minimal Operasional; izin Django: kebijakan pengadaan (can_create_contract, can_change_contract).
- **Sebelum mulai**: Supplier dan Sumber Dana tersedia (tombol **Tambah Supplier** dan **Tambah Sumber Dana** ada di formulir); Nomor Dokumen Eksternal (opsional) dari aplikasi lain.
- **Rute (nama URL dan path)**: `procurement:contract_list` `/procurement/`; `procurement:contract_create` `/procurement/create/`; `procurement:contract_submit` `/procurement/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Penerimaan** > **SPJ / Pengadaan**, lalu tekan **Buat SPJ**. Daftar memuat kolom Nomor Internal IMS, Nomor Eksternal, Tanggal, Supplier, Sumber Dana, Baris, Amandemen, Status, dan Aksi. (layar `UI-045-spj-daftar`, peran tangkap GUDANG, kotak: Tombol Buat SPJ)
  2. Isi **Contract date**, pilih **Supplier** dan **Sumber dana**, dan isi **Nomor Dokumen Eksternal** bila ada. (layar `UI-046-spj-buat`, peran tangkap GUDANG, kotak: Pilihan supplier)
  3. Pada **Baris Kontrak**, isi **Barang**, **Jumlah Awal**, **Harga Awal**, dan **Catatan** per baris; tekan **Tambah Baris** untuk baris berikutnya. (layar `UI-046-spj-buat`, peran tangkap GUDANG, kotak: Baris barang)
  4. Tekan **Simpan**; dokumen tersimpan sebagai Draft. (layar `UI-046-spj-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
  5. Pada detail SPJ tekan **Ajukan** (di samping **Edit**, selama masih Draft). (layar `UI-047-spj-detail`, peran tangkap KEPALA, kotak: Tabel barang)
- **Gambar**: `UI-045-spj-daftar`, `UI-046-spj-buat`
- **Hasil yang terlihat**: Setelah simpan: "Draft kontrak berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." Setelah diajukan: "Kontrak SPJ-... berhasil diajukan." dan status **Diajukan**.
- **Perhatikan**: Label **Contract date** tampil berbahasa Inggris. Layar detail yang ditangkap (UI-047) memperlihatkan SPJ yang sudah diajukan, dilihat Kepala; tombol **Ajukan** tampil pada SPJ Draft.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin ...": Jabatan tanpa akses SPJ.
  - Pesan/gejala "Tambahkan minimal 1 baris kontrak sebelum diajukan.": Tambahkan baris barang.
  - Pesan/gejala "Hanya kontrak Draft yang dapat diubah." atau "Hanya kontrak Draft yang dapat diajukan.": Dokumen sudah diajukan; muat ulang halaman.

#### T-SPJ-02 Menyetujui SPJ atau amandemen

- **Tujuan**: Memberi persetujuan sehingga rencana penerimaan terbentuk.
- **Siapa**: Admin atau Kepala Instalasi dengan skop Persetujuan SPJ / Pengadaan, atau Plh. Kepala Instalasi bermodul SPJ. Petugas Gudang tidak dapat menyetujui.
- **Sebelum mulai**: SPJ berstatus Diajukan.
- **Rute (nama URL dan path)**: `procurement:contract_approve` `/procurement/<pk>/approve/`; `procurement:amendment_approve` `/procurement/amendments/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail SPJ berstatus Diajukan, periksa **Ringkasan Kontrak vs Realisasi**. (layar `UI-047-spj-detail`, peran tangkap KEPALA, kotak: Tabel barang)
  2. Tekan **Setujui**. (layar `UI-047-spj-detail`, peran tangkap KEPALA, kotak: Tombol Setujui)
  3. Untuk amandemen, buka detail amandemen berstatus Diajukan dan tekan **Setujui** dengan cara yang sama.
- **Gambar**: `UI-047-spj-detail`
- **Hasil yang terlihat**: SPJ: "Kontrak SPJ-... disetujui dan rencana penerimaan dibuat otomatis." Amandemen: "Amandemen ... disetujui dan rencana penerimaan diperbarui." Stok belum berubah sampai barang diterima.
- **Jika gagal**:
  - Pesan/gejala "Hanya Kepala Instalasi, Admin, atau Plh. yang berwenang dapat menyetujui SPJ." (amandemen: "... menyetujui amandemen SPJ."): Gunakan akun berwenang.
  - Pesan/gejala "Hanya kontrak Diajukan yang dapat disetujui.": Status sudah berubah; muat ulang halaman.
  - Pesan/gejala "Jumlah revisi untuk <barang> tidak boleh lebih kecil dari jumlah yang sudah diterima (N).": Amandemen harus diperbaiki dan diajukan ulang.

#### T-SPJ-03 Membuat amandemen SPJ, menutup, atau membatalkan SPJ

- **Tujuan**: Mengubah SPJ yang telah disetujui lewat amandemen, atau menutup atau membatalkannya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul SPJ / Pengadaan minimal Operasional.
- **Sebelum mulai**: SPJ berstatus Disetujui dan belum ditutup (untuk amandemen dan Tutup Kontrak); SPJ Draft, Diajukan, atau Disetujui tanpa realisasi penerimaan (untuk Batalkan SPJ).
- **Rute (nama URL dan path)**: `procurement:amendment_create` `/procurement/<pk>/amend/`; `procurement:amendment_submit` `/procurement/amendments/<pk>/submit/`; `procurement:contract_close` `/procurement/<pk>/close/`; `procurement:contract_cancel` `/procurement/<pk>/cancel/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada detail SPJ berstatus Disetujui tekan **Buat Amandemen**. (layar `UI-047-spj-detail`, peran tangkap KEPALA, kotak: Tabel barang)
  2. Pada **Baris Amandemen**, pilih **Baris Kontrak**, isi **Qty Kontrak Baru**, **Harga Baru**, dan **Catatan**; isi **Amendment date** dan **Notes** bila perlu; tekan **Simpan**. (layar `UI-048-spj-amandemen`, peran tangkap GUDANG, kotak: Baris amandemen)
  3. Pada detail amandemen tekan **Ajukan**; setelah itu Kepala menekan **Setujui** (T-SPJ-02). (layar `UI-048-spj-amandemen`, peran tangkap GUDANG, kotak: Tombol Simpan)
  4. Untuk menutup kontrak yang seluruh rencananya sudah diterima atau dibatalkan, tekan **Tutup Kontrak** pada detail SPJ.
  5. Untuk membatalkan, isi kolom **Alasan pembatalan SPJ** pada detail SPJ lalu tekan **Batalkan SPJ** dan setujui konfirmasi "Batalkan SPJ ini?".
- **Gambar**: `UI-047-spj-detail`, `UI-048-spj-amandemen`
- **Hasil yang terlihat**: "Draft amandemen berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." Nomor amandemen terbit saat diajukan; setelah disetujui Kepala, rencana penerimaan disinkronkan. "Kontrak SPJ-... berhasil ditutup." atau "SPJ SPJ-... berhasil dibatalkan."
- **Jika gagal**:
  - Pesan/gejala "Rencana penerimaan masih memiliki sisa aktif. Tutup sisa atau selesaikan penerimaan terlebih dahulu.": Selesaikan penerimaan atau kurangi sisa lewat amandemen sebelum **Tutup Kontrak**.
  - Pesan/gejala "SPJ yang sudah memiliki realisasi penerimaan tidak dapat dibatalkan. Gunakan amandemen atau penutupan kontrak.": Batalkan hanya sebelum ada penerimaan.
  - Pesan/gejala "Hanya SPJ Draft, Diajukan, atau Disetujui yang dapat dibatalkan." atau "Alasan pembatalan wajib diisi.": Isi alasan; periksa status.
  - Pesan/gejala "Amandemen hanya dapat dibuat untuk kontrak yang sudah disetujui." atau "Kontrak yang sudah ditutup tidak dapat diamandemen.": Kontrak tidak lagi menerima amandemen.
  - Pesan/gejala "Tambahkan minimal 1 baris amandemen sebelum diajukan.": Tambahkan baris amandemen.

### Distribusi (distribution)

#### T-DST-01 Membuat distribusi Permintaan Khusus

- **Tujuan**: Menyusun dokumen pengeluaran barang ke fasilitas tanpa melalui LPLPO.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.add_distribution.
- **Sebelum mulai**: Fasilitas tujuan aktif (bila belum ada, tombol **Tambah Fasilitas** tersedia di formulir); stok tersedia pada barang yang diminta.
- **Rute (nama URL dan path)**: `distribution:special_request_list` `/distribution/special-requests/`; `distribution:special_request_create` `/distribution/special-requests/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengeluaran** > **Permintaan Khusus**, lalu tekan **Buat Permintaan Khusus**. (layar `UI-050-dist-khusus-daftar`, peran tangkap GUDANG2, kotak: Tombol Buat Permintaan Khusus)
  2. Isi **Request date**, pilih **Facility** (fasilitas tujuan), dan isi **Program** serta **Notes** bila perlu. (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Pilihan Fasilitas tujuan)
  3. Pada **Petugas**, centang staf yang akan menyiapkan dokumen; minimal satu petugas diperlukan sebelum dokumen diajukan. (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Pilihan Petugas)
  4. Pada **Item Distribusi**, isi **Barang**, **Kuantitas Diminta**, **Kuantitas Disetujui**, dan pilih **Stok (Batch)**; kolom **Stok Tersedia** menampilkan stok yang masih dapat dialokasikan. (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Tabel baris barang)
  5. Tekan **Simpan**. (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
- **Gambar**: `UI-050-dist-khusus-daftar`, `UI-051-dist-khusus-buat`
- **Hasil yang terlihat**: "Draft permintaan khusus berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." Distribusi tersimpan sebagai **Draft** tanpa nomor dan tanpa mengurangi stok.
- **Perhatikan**: Layar daftar **Riwayat Distribusi** (`/distribution/`) tidak memiliki tombol pembuatan; dokumen dibuat dari **Permintaan Khusus**. Label **Request date**, **Facility**, **Program**, dan **Notes** tampil berbahasa Inggris. Tangkapan layar daftar memakai Petugas Gudang Kedua supaya tombol **Import Distribusi** (khusus pemegang wewenang atau Plh.) tidak ikut tampil.
- **Jika gagal**:
  - Pesan/gejala "Jumlah harus lebih dari 0." atau "Jumlah disetujui harus lebih dari 0.": Perbaiki angka pada baris.
  - Pesan/gejala "Jumlah disetujui melebihi stok batch yang tersedia.": Kurangi jumlah atau pilih batch lain (tersedia = fisik dikurangi reserved).
  - Pesan/gejala "Batch stok harus sesuai dengan barang yang dipilih.": Pilih batch dari barang yang sama.

#### T-DST-02 Menyiapkan dan mengajukan distribusi ke Kepala

- **Tujuan**: Memeriksa dokumen lalu menyatakannya siap, kemudian mengajukannya agar nomor terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.change_distribution. Penyiap adalah petugas yang ditugaskan (kolom **Petugas**) atau, bila tidak ada, pengguna dengan skop Persetujuan.
- **Sebelum mulai**: Distribusi berstatus Draft atau Ditolak.
- **Rute (nama URL dan path)**: `distribution:distribution_prepare` `/distribution/<pk>/prepare/`; `distribution:distribution_submit` `/distribution/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail distribusi Draft (dari **Riwayat Distribusi** atau **Permintaan Khusus**), periksa daftar item, lalu tekan **Siap untuk Diajukan**. Tombol **Ubah** tersedia untuk memperbaiki isi. (layar `UI-052-dist-detail-draft`, peran tangkap GUDANG, kotak: Tombol Siap untuk Diajukan)
  2. Status berubah menjadi **Disiapkan**. Tekan **Ajukan ke Kepala**. (layar `UI-053-dist-detail-prepared`, peran tangkap GUDANG, kotak: Tombol Ajukan ke Kepala)
- **Gambar**: `UI-052-dist-detail-draft`, `UI-053-dist-detail-prepared`, `UI-049-dist-daftar`
- **Hasil yang terlihat**: Status **Draft** menjadi **Disiapkan**, lalu **Diajukan**; nomor dokumen terbit saat diajukan (format contoh 440/14/KD.F/2026). Pesan "Distribusi ... berhasil diajukan."
- **Perhatikan**: Status yang tampil adalah **Disiapkan** (bukan "Siap untuk Diajukan"; itu nama tombol). Daftar **Riwayat Distribusi** menampilkan semua dokumen dan kolom Status.
- **Jika gagal**:
  - Pesan/gejala "Distribusi tidak memiliki item untuk ..." atau "Tambahkan minimal 1 item sebelum mengajukan distribusi.": Tambahkan item lewat **Ubah**.
  - Pesan/gejala "Pilih minimal 1 staf terlibat sebelum mengajukan distribusi.": Pilih petugas lewat **Ubah**.
  - Pesan/gejala "Item <barang>: batch stok harus dipilih sebelum ..." atau "Item <barang>: jumlah disetujui harus diisi dan lebih dari 0.": Lengkapi baris item.
  - Pesan/gejala "Hanya distribusi berstatus Disiapkan yang dapat diajukan." atau "Hanya distribusi Draft atau Ditolak yang dapat ditandai siap.": Status sudah berubah; muat ulang halaman.
  - Pesan/gejala "Hanya petugas yang ditugaskan yang dapat menyiapkan distribusi ini." (atau "... mengajukan distribusi ini."): Gunakan akun petugas yang ditugaskan.

#### T-DST-03 Menyetujui atau mengembalikan distribusi

- **Tujuan**: Kepala atau Plh. menyetujui sehingga stok dicadangkan, atau mengembalikan ke petugas.
- **Siapa**: Admin atau Kepala Instalasi dengan skop Persetujuan Distribusi, atau Plh. Kepala Instalasi bermodul Distribusi; izin Django: distribution.change_distribution.
- **Sebelum mulai**: Distribusi Diajukan.
- **Rute (nama URL dan path)**: `distribution:distribution_verify` `/distribution/<pk>/verify/`; `distribution:distribution_reject` `/distribution/<pk>/reject/`; `mobile:distribution_approve` `/mobile/approvals/distributions/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka dokumen Diajukan dan periksa barang serta jumlah pada **Daftar Item Permintaan Khusus**. (layar `UI-054-dist-detail-diajukan`, peran tangkap KEPALA, kotak: Tabel barang)
  2. Tekan **Setujui** untuk mencadangkan stok. (layar `UI-054-dist-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Setujui)
  3. Atau tekan **Kembalikan ke Petugas** dan setujui konfirmasi "Yakin ingin mengembalikan distribusi ini ke petugas yang ditugaskan?". Tidak ada kolom alasan. (layar `UI-054-dist-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Kembalikan ke Petugas)
- **Gambar**: `UI-054-dist-detail-diajukan`
- **Hasil yang terlihat**: "Distribusi ... berhasil diverifikasi." Status **Terverifikasi** dan stok tercadangkan (reserved); stok fisik belum berkurang. Bila dikembalikan: "Distribusi ... ditolak." dengan status **Ditolak**; petugas dapat memperbaiki dan mengajukan ulang.
- **Perhatikan**: Alternatif di ponsel: bab T-MOB-02. Pesan sistem memakai kata "diverifikasi" untuk status yang di layar tertulis **Terverifikasi**.
- **Jika gagal**:
  - Pesan/gejala "Stok tidak cukup untuk <barang>. Tersedia X, disetujui Y.": Minta petugas mengubah jumlah atau batch (**Kembalikan ke Petugas**).
  - Pesan/gejala "Item <barang>: batch stok harus dipilih sebelum verifikasi.": Kembalikan ke petugas untuk melengkapi batch.
  - Pesan/gejala "Hanya Kepala Instalasi atau Admin yang dapat menyetujui distribusi." atau "Hanya Kepala Instalasi, Admin, atau Plh. yang berwenang dapat menyetujui distribusi.": Gunakan akun berwenang.
  - Pesan/gejala "Hanya distribusi berstatus Diajukan yang dapat diverifikasi.": Status sudah berubah; muat ulang halaman.

#### T-DST-04 Mendistribusikan barang dan mencetak SBBK

- **Tujuan**: Menyatakan barang keluar sehingga stok fisik berkurang dan mencetak Surat Bukti Barang Keluar (SBBK).
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.change_distribution. Hanya petugas yang ditugaskan (atau pengguna berskop Persetujuan bila tidak ada petugas).
- **Sebelum mulai**: Distribusi Terverifikasi.
- **Rute (nama URL dan path)**: `distribution:distribution_distribute` `/distribution/<pk>/distribute/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka distribusi Terverifikasi, tekan **Distribusikan**. (layar `UI-055-dist-detail-verified`, peran tangkap GUDANG, kotak: Tombol Distribusikan)
  2. Pada dialog **Konfirmasi Distribusi** baca peringatan "Stok akan dikurangi secara permanen", lalu tekan **Ya, Distribusikan** (atau **Batal**). (layar `UI-056-dist-konfirmasi`, peran tangkap GUDANG, kotak: Tombol Ya, Distribusikan)
  3. Tekan **Cetak SBBK** untuk mencetak surat bukti barang keluar; tombol ini membuka dialog cetak peramban dan tersedia pada status Disiapkan dan Terverifikasi serta sesudah dokumen disetujui. (layar `UI-057-dist-detail-selesai`, peran tangkap GUDANG, kotak: Tombol Cetak SBBK)
- **Gambar**: `UI-055-dist-detail-verified`, `UI-056-dist-konfirmasi`, `UI-057-dist-detail-selesai`
- **Hasil yang terlihat**: "Distribusi ... berhasil didistribusikan dan stok diperbarui." Status **Terdistribusi**; stok fisik berkurang; transaksi keluar tercatat; di detail muncul **Didistribusikan** (oleh dan tanggal) serta **Tgl Distribusi**. Lembar cetak berjudul "SURAT BUKTI BARANG KELUAR (SBBK)" memuat nomor dokumen, unit penerima, bulan, program, petugas, dan daftar barang.
- **Jika gagal**:
  - Pesan/gejala "Stok fisik tidak cukup untuk <barang>. Tersedia X, disetujui Y.": Periksa stok; koordinasikan dengan Kepala.
  - Pesan/gejala "Hanya distribusi berstatus Diverifikasi yang dapat didistribusikan." atau "Status distribusi sudah berubah. Muat ulang halaman.": Muat ulang halaman; dokumen sudah diproses.
  - Pesan/gejala "Anda tidak memiliki akses untuk mendistribusikan dokumen ini.": Hanya petugas yang ditugaskan.
- **[pemilik]**: Nama resmi dokumen SBBK di instansi dan bentuk tanda tangan pada cetakan (judul cetakan di aplikasi: SURAT BUKTI BARANG KELUAR (SBBK)).

#### T-DST-05 Membatalkan, mengembalikan ke Draft, atau menghapus distribusi

- **Tujuan**: Memperbaiki dokumen yang salah selama belum selesai.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.change_distribution dan delete_distribution. Hanya petugas yang ditugaskan (atau pengguna berskop Persetujuan bila tidak ada petugas).
- **Sebelum mulai**: Dokumen belum Terdistribusi.
- **Rute (nama URL dan path)**: `distribution:distribution_reset_to_draft` `/distribution/<pk>/reset-to-draft/`; `distribution:distribution_step_back` `/distribution/<pk>/step-back/`; `distribution:distribution_delete` `/distribution/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada panel **Aksi Permintaan Khusus** (atau **Aksi Distribusi**) tekan **Kembalikan ke Draft** (konfirmasi "Kembalikan status distribusi ke Draft?") atau **Kembali ke status sebelumnya** (konfirmasi "Kembalikan ke status sebelumnya?"). (layar `UI-053-dist-detail-prepared`, peran tangkap GUDANG, kotak: Kolom status)
  2. Tekan **Hapus Dokumen** hanya untuk Draft atau Ditolak (konfirmasi "Hapus distribusi ini? Tindakan ini tidak dapat dibatalkan."); nomor yang sudah terbit tidak dipakai ulang. (layar `UI-052-dist-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ubah)
- **Gambar**: `UI-053-dist-detail-prepared`, `UI-052-dist-detail-draft`
- **Hasil yang terlihat**: Langkah mundur: Disiapkan ke Draft, Diajukan ke Disiapkan, Terverifikasi ke Diajukan (reservasi stok dilepas), Ditolak ke Diajukan. Pesan "Distribusi ... dikembalikan ke status <status>." atau "Distribusi ... berhasil dihapus."
- **Jika gagal**:
  - Pesan/gejala "Distribusi yang sudah didistribusikan tidak dapat dikembalikan ke Draft." (atau "... ke status sebelumnya."): Dokumen sudah Terdistribusi; koreksi lewat alur resmi lain.
  - Pesan/gejala "Hanya distribusi berstatus Draft atau Ditolak yang dapat dihapus.": Kembalikan ke Draft dahulu.
  - Pesan/gejala "Distribusi tidak dapat dihapus karena memiliki riwayat penggunaan delegasi wewenang.": Dokumen yang diproses Plh. dipertahankan.
  - Pesan/gejala "Distribusi alokasi tidak dapat dikembalikan ... Gunakan step-back pada alokasi induk.": Distribusi anak alokasi diatur lewat alokasi induk (T-ALK-04).
  - Pesan/gejala "Anda tidak memiliki akses untuk mengubah distribusi ini.": Bukan petugas yang ditugaskan.

#### T-DST-06 Mengimpor distribusi dari CSV

- **Tujuan**: Memasukkan distribusi historis lewat CSV dengan pratinjau.
- **Siapa**: Superuser aktif, Kepala Instalasi dengan skop Persetujuan Distribusi, atau Plh. Kepala Instalasi bermodul Distribusi. Pengguna berjabatan Admin tanpa status superuser tidak berwenang. Tombol **Import Distribusi** tampil pada **Riwayat Distribusi** dan **Permintaan Khusus** bagi yang berwenang.
- **Sebelum mulai**: CSV UTF-8 maksimal 2 MiB dari templat; Alasan Import.
- **Rute (nama URL dan path)**: `distribution:import_csv` `/distribution/import/`; `distribution:import_csv_template` `/distribution/import/template/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Riwayat Distribusi** tekan **Import Distribusi**, buka bagian **1. Unduh Template dan Panduan CSV**, tekan **Unduh template CSV**, dan isi berkas. (layar `UI-058-dist-impor`, peran tangkap KEPALA, kotak: Bagian Unduh Template dan Panduan CSV)
  2. Pada bagian **2. Impor Data Distribusi**, pilih **File CSV** dan tulis **Alasan Import**. (layar `UI-058-dist-impor`, peran tangkap KEPALA, kotak: Kolom unggah)
  3. Tekan **Validasi dan Pratinjau**, periksa pratinjau, lalu tekan **Konfirmasi dan Posting Stok** (15 menit). (layar `UI-058-dist-impor`, peran tangkap KEPALA, kotak: Tombol Validasi dan Pratinjau)
- **Gambar**: `UI-058-dist-impor`
- **Hasil yang terlihat**: "N dokumen berhasil diposting ke stok." Distribusi diposting dan stok berkurang pada tanggal konfirmasi; nomor dan tanggal dokumen asli tetap tercatat.
- **Perhatikan**: Layar pratinjau mengikuti T-RCV-03 (UI-040) dengan kolom untuk distribusi; tidak ditangkap terpisah.
- **Jika gagal**:
  - Pesan/gejala "File CSV melebihi 2 MiB." / "File CSV harus menggunakan encoding UTF-8." / "Gunakan judul kolom dari template: ...": Perbaiki CSV dari templat.
  - Pesan/gejala "Stok tidak cukup ..." atau pesan "Baris N: ..." : Perbaiki baris yang disebut dan ulangi.
  - Pesan/gejala "Pratinjau kedaluwarsa. Unggah kembali CSV.": Ulangi validasi (batas 15 menit).
  - Pesan/gejala "Anda tidak memiliki izin untuk mengimpor transaksi stok.": Akun tidak berwenang.

#### T-DST-07 Membuat distribusi LPLPO manual

- **Tujuan**: Membuat dokumen distribusi bertipe LPLPO tanpa dokumen LPLPO Puskesmas.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.add_distribution. Tombol pembuatan tampil di daftar LPLPO lengkap bagi yang berwenang.
- **Sebelum mulai**: Fasilitas tujuan ditentukan; stok tersedia.
- **Rute (nama URL dan path)**: `distribution:manual_lplpo_create` `/distribution/lplpo/create/`; `distribution:distribution_return_lplpo_to_puskesmas` `/distribution/<pk>/return-lplpo-to-puskesmas/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengeluaran** > **Daftar LPLPO** dan tekan **Buat Distribusi LPLPO**. Formulir **Buat Distribusi LPLPO** tampil. (layar `UI-060-dist-lplpo-manual`, peran tangkap GUDANG, kotak: Pilihan fasilitas)
  2. Pilih **Facility**, isi **Request date**, **Program**, **Notes**, serta **Petugas**. (layar `UI-060-dist-lplpo-manual`, peran tangkap GUDANG, kotak: Pilihan fasilitas)
  3. Isi **Item Distribusi** (barang, kuantitas diminta, kuantitas disetujui, batch). (layar `UI-060-dist-lplpo-manual`, peran tangkap GUDANG, kotak: Tabel baris barang)
  4. Tekan **Simpan**. (layar `UI-060-dist-lplpo-manual`, peran tangkap GUDANG, kotak: Tombol Simpan)
- **Gambar**: `UI-060-dist-lplpo-manual`
- **Hasil yang terlihat**: "Draft distribusi LPLPO berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." Alur selanjutnya sama dengan T-DST-02 sampai T-DST-04. Untuk distribusi hasil tinjauan LPLPO Puskesmas, detail memiliki tombol **Batalkan & Kembalikan ke Puskesmas** yang membuka dialog **Kembalikan LPLPO ke Puskesmas** (kolom **Alasan Penolakan**, tombol **Batalkan Distribusi**) dan mengembalikan LPLPO ke Puskesmas.
- **Perhatikan**: Distribusi hasil generate LPLPO tidak dapat dihapus; pakai aksi **Batalkan & Kembalikan ke Puskesmas**. Aksi itu memerlukan skop LPLPO Operasional.
- **Jika gagal**:
  - Pesan/gejala "Alasan penolakan wajib diisi.": Isi **Alasan Penolakan** pada dialog.
  - Pesan/gejala "Hanya distribusi LPLPO yang masih menunggu proses distribusi yang dapat dikembalikan ke Puskesmas.": Dokumen sudah diproses.
  - Pesan/gejala "Distribusi tipe LPLPO hanya dapat dibuat dari dokumen LPLPO yang sudah diajukan oleh Puskesmas.": Pakai jalur manual yang benar, bukan formulir distribusi umum.
- **[pemilik]**: Kapan jalur manual dipakai dibanding LPLPO biasa (kode tidak menjelaskan alasannya); mohon konfirmasi apakah panduan perlu menjelaskannya kepada petugas.

#### T-DST-08 Melihat laporan distribusi

- **Tujuan**: Membaca laporan distribusi per jenis (umum, permintaan khusus, alokasi, LPLPO).
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk.
- **Rute (nama URL dan path)**: `distribution:distribution_report` `/distribution/report/`; `distribution:distribution_report_special_request` `/distribution/report/special-requests/`; `distribution:distribution_report_allocation` `/distribution/report/allocation/`; `distribution:distribution_report_lplpo` `/distribution/report/lplpo/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Riwayat Distribusi** tekan **Laporan Pengeluaran**. Halaman **Laporan Pengeluaran / Distribusi** memiliki tab **Semua Distribusi**, **Permintaan Khusus**, **Asal Alokasi**, dan **LPLPO**. (layar `UI-049-dist-daftar`, peran tangkap GUDANG2, kotak: Tombol Laporan Pengeluaran)
  2. Pilih **Tanggal Mulai**, **Tanggal Akhir**, dan **Fasilitas**, lalu tekan **Terapkan Filter** (atau **Reset**). (layar `UI-059-dist-laporan`, peran tangkap KEPALA, kotak: Tombol Terapkan Filter)
  3. Baca tabel (No. Dokumen, Tanggal Acuan, Fasilitas, Nama Barang, Satuan, Batch, Kedaluwarsa, Sumber Dana, Harga Satuan, Jumlah, Total Nilai) dan baris **TOTAL**; tombol **Cetak Laporan** dan **Export Excel** tersedia. (layar `UI-059-dist-laporan`, peran tangkap KEPALA, kotak: Tabel laporan)
- **Gambar**: `UI-049-dist-daftar`, `UI-059-dist-laporan`
- **Hasil yang terlihat**: Laporan tampil dengan total jumlah dan total nilai.
- **Jika gagal**: Tidak ada pesan khusus; bila tabel kosong, periksa filter tanggal dan fasilitas. Pesan "Anda tidak memiliki izin untuk mengakses halaman ini." bila jabatan tanpa akses Laporan.

### Alokasi (allocation)

#### T-ALK-01 Membuat alokasi barang ke banyak Puskesmas

- **Tujuan**: Membagi barang tertentu ke beberapa fasilitas dalam satu dokumen lewat wizard 4 langkah.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Alokasi minimal Operasional; izin Django: allocation.add_allocation.
- **Sebelum mulai**: Stok tersedia; fasilitas tujuan aktif.
- **Rute (nama URL dan path)**: `allocation:allocation_list` `/allocation/`; `allocation:allocation_create` `/allocation/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengeluaran** > **Alokasi**, lalu tekan **Buat Alokasi**. (layar `UI-061-alokasi-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Alokasi)
  2. Langkah **1 Info Umum**: isi **Judul Alokasi** (wajib), **Allocation date**, **Referensi** (opsional), dan **Notes**; pilih **Fasilitas Tujuan** (kolom pencarian, tombol **Pilih Semua** dan **Bersihkan**) dan **Petugas**. Tekan **Selanjutnya**. Tidak ada kolom sumber dana pada langkah ini. (layar `UI-062-alokasi-langkah1`, peran tangkap GUDANG, kotak: Kolom judul alokasi)
  3. Langkah **2 Pilih Item**: ketik nama barang di **Cari barang...**, lalu buka **Stok (Batch)** dan centang satu atau lebih batch; satu barang dapat dipecah ke beberapa batch. Tekan **Tambah Baris** untuk barang lain. (layar `UI-063-alokasi-langkah2`, peran tangkap GUDANG, kotak: Pilihan batch stok)
  4. Langkah **3 Alokasi per Fasilitas**: isi jumlah tiap fasilitas pada matriks; kolom **Total** menjadi merah bila melebihi **Stok Tersedia**. (layar `UI-064-alokasi-langkah3`, peran tangkap GUDANG, kotak: Matriks alokasi)
  5. Langkah **4 Review & Simpan**: periksa **Info Umum** serta **Item & Alokasi**, lalu tekan **Simpan** (tombol **Sebelumnya** untuk kembali). (layar `UI-065-alokasi-langkah4`, peran tangkap GUDANG, kotak: Tombol Simpan)
- **Gambar**: `UI-061-alokasi-daftar`, `UI-062-alokasi-langkah1`, `UI-063-alokasi-langkah2`, `UI-064-alokasi-langkah3`, `UI-065-alokasi-langkah4`
- **Hasil yang terlihat**: "Draft alokasi berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." Alokasi **Draft** tersimpan tanpa nomor.
- **Perhatikan**: Label **Allocation date** dan **Notes** tampil berbahasa Inggris. Daftar alokasi memuat kolom No. Dokumen, Tanggal, Judul Alokasi, Status, Progress, Dibuat oleh, dan Aksi.
- **Jika gagal**:
  - Pesan/gejala "Judul alokasi wajib diisi." (peringatan di layar saat menekan Selanjutnya): Isi judul.
  - Pesan/gejala "Pilih minimal 1 fasilitas pada Step 1 dan minimal 1 item dengan batch pada Step 2 sebelum lanjut ke Step 3.": Pilih fasilitas dan batch.
  - Pesan/gejala "Item <barang>: total alokasi (N) melebihi stok tersedia (M).": Kurangi jumlah (muncul saat Ajukan).
  - Pesan/gejala "Data matriks alokasi tidak valid." atau "Fasilitas atau barang matriks alokasi tidak valid.": Ulangi pengisian matriks dari langkah 3.

#### T-ALK-02 Mengajukan, menyetujui, atau menolak alokasi

- **Tujuan**: Mengajukan alokasi dan memutuskan persetujuannya.
- **Siapa**: Mengajukan: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang dengan skop Operasional Alokasi. Menyetujui atau menolak: Admin atau Kepala dengan skop Persetujuan, atau Plh. Kepala Instalasi bermodul Alokasi.
- **Sebelum mulai**: Alokasi Draft atau Diajukan.
- **Rute (nama URL dan path)**: `allocation:allocation_submit` `/allocation/<pk>/submit/`; `allocation:allocation_approve` `/allocation/<pk>/approve/`; `allocation:allocation_reject` `/allocation/<pk>/reject/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Petugas menekan **Ajukan** pada detail alokasi Draft dan menyetujui konfirmasi "Ajukan alokasi ini untuk persetujuan?"; nomor ALK-... terbit. Tombol **Edit** dan **Hapus** tersedia selama Draft. (layar `UI-066-alokasi-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ajukan)
  2. Kepala memeriksa matriks lalu menekan **Setujui** dan menyetujui konfirmasi "Setujui alokasi ini? Distribusi per fasilitas akan dibuat otomatis." (layar `UI-067-alokasi-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Setujui)
  3. Atau tekan **Tolak**; pada dialog **Tolak Alokasi** isi **Alasan Penolakan** (wajib) lalu tekan **Tolak**. Alokasi kembali ke Draft. (layar `UI-067-alokasi-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Tolak)
- **Gambar**: `UI-066-alokasi-detail-draft`, `UI-067-alokasi-detail-diajukan`
- **Hasil yang terlihat**: "Alokasi ALK-... berhasil diajukan." Disetujui: "Alokasi ALK-... disetujui. Distribusi per fasilitas berhasil dibuat otomatis."; status **Disetujui**, distribusi anak per Puskesmas berstatus **Terverifikasi** dengan nomor tersendiri. Ditolak: "Alokasi ALK-... ditolak dan dikembalikan ke Draft."
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki wewenang persetujuan alokasi." / "Anda tidak memiliki wewenang penolakan alokasi.": Gunakan akun Kepala, Admin, atau Plh.
  - Pesan/gejala "Alasan penolakan wajib diisi.": Isi alasan pada dialog.
  - Pesan/gejala "Hanya alokasi berstatus Diajukan yang dapat disetujui." (atau "... ditolak."): Status sudah berubah; muat ulang halaman.
  - Pesan/gejala "Judul alokasi wajib diisi sebelum diajukan.", "Pilih minimal 1 fasilitas tujuan sebelum mengajukan alokasi.", "Pilih minimal 1 petugas sebelum mengajukan alokasi.": Lengkapi lewat **Edit**.
  - Pesan/gejala "Stok tidak cukup untuk <barang>. Tersedia X, dialokasikan Y.": Kurangi jumlah alokasi.

#### T-ALK-03 Menyiapkan dan menyerahkan distribusi anak alokasi

- **Tujuan**: Menyelesaikan pengiriman tiap Puskesmas dari alokasi yang disetujui.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Alokasi minimal Operasional; izin Django: allocation.change_allocation.
- **Sebelum mulai**: Alokasi Disetujui atau Sebagian Terpenuhi.
- **Rute (nama URL dan path)**: `allocation:allocation_distribution_prepare` `/allocation/<pk>/distributions/<dist_pk>/prepare/`; `allocation:allocation_distribution_deliver` `/allocation/<pk>/distributions/<dist_pk>/deliver/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada bagian **Tracking Distribusi** di detail alokasi, tiap Puskesmas memiliki satu kartu. Tekan **Siapkan** pada kartu yang barangnya akan disiapkan dan setujui konfirmasi "Siapkan distribusi ke <fasilitas>?". (layar `UI-068-alokasi-detail-anak`, peran tangkap GUDANG, kotak: Tombol Siapkan)
  2. Setelah barang dikirim, kartu menampilkan **Konfirmasi Kirim**; tekan dan setujui "Konfirmasi pengiriman ke <fasilitas>? Stok akan dikurangi." Kartu berubah menjadi **Terkirim**. (layar `UI-068-alokasi-detail-anak`, peran tangkap GUDANG, kotak: Daftar distribusi anak)
- **Gambar**: `UI-068-alokasi-detail-anak`
- **Hasil yang terlihat**: "Distribusi ... ke <fasilitas> ditandai disiapkan." lalu "Distribusi ... ke <fasilitas> berhasil dikirim. Stok telah dikurangi." Judul bagian menampilkan jumlah terkirim, misalnya "(N/M terkirim)"; status alokasi menjadi **Sebagian Terpenuhi** lalu **Terpenuhi**.
- **Perhatikan**: Distribusi anak juga terbaca di modul Distribusi (tombol **Lihat Alokasi Induk**, **Siapkan Barang**, **Distribusikan** hanya untuk yang berhak pada modul Alokasi). Distribusi anak alokasi dikecualikan dari IMS Mobile.
- **Jika gagal**:
  - Pesan/gejala "Hanya distribusi berstatus 'Terverifikasi' yang dapat disiapkan." atau "Hanya distribusi berstatus 'Disiapkan' yang dapat dikirim.": Ikuti urutan Siapkan lalu Konfirmasi Kirim.
  - Pesan/gejala "Stok fisik tidak cukup untuk <barang>. Tersedia X, dibutuhkan Y.": Periksa stok; koordinasikan dengan Kepala.

#### T-ALK-04 Mengembalikan, mereset, atau menghapus alokasi

- **Tujuan**: Memperbaiki alokasi yang belum selesai.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Alokasi minimal Operasional. Tombol **Kembali ke status sebelumnya** (dari Disetujui) hanya tampil bagi pemegang wewenang persetujuan.
- **Sebelum mulai**: Alokasi belum Terpenuhi.
- **Rute (nama URL dan path)**: `allocation:allocation_step_back` `/allocation/<pk>/step-back/`; `allocation:allocation_reset_to_draft` `/allocation/<pk>/reset-to-draft/`; `allocation:allocation_delete` `/allocation/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada detail Draft tersedia **Edit**, **Ajukan**, dan **Hapus** (konfirmasi "Hapus alokasi ini? Tindakan ini tidak dapat dibatalkan."). Pada status Diajukan tersedia **Kembali ke Draft** (konfirmasi "Kembalikan alokasi ke Draft?"). Pada status Disetujui, pemegang wewenang melihat **Kembali ke status sebelumnya** (konfirmasi "Kembalikan alokasi ini ke status Diajukan? Distribusi turunan yang belum terkirim akan dihapus."). (layar `UI-066-alokasi-detail-draft`, peran tangkap GUDANG, kotak: Tombol Edit)
- **Gambar**: `UI-066-alokasi-detail-draft`
- **Hasil yang terlihat**: "Alokasi ALK-... dikembalikan ke Draft." atau "... dikembalikan ke status Diajukan." atau "Alokasi ... berhasil dihapus."
- **Jika gagal**:
  - Pesan/gejala "Hanya alokasi berstatus Draft atau Ditolak yang dapat dihapus.": Kembalikan ke Draft dahulu.
  - Pesan/gejala "Alokasi tidak dapat dihapus karena memiliki riwayat penggunaan delegasi wewenang.": Dokumen yang diproses Plh. dipertahankan.
  - Pesan/gejala "Hanya alokasi berstatus Disetujui yang dapat dikembalikan ke Diajukan.", "Status alokasi saat ini tidak dapat dikembalikan ke Draft.", atau "Hanya alokasi Draft yang dapat diubah.": Status tidak memungkinkan tindakan.
  - Pesan/gejala "Anda tidak memiliki wewenang untuk mengembalikan alokasi.": Hanya pemegang wewenang persetujuan.

### Recall / Retur (recall)

#### T-RCL-01 Membuat dan mengajukan recall / retur

- **Tujuan**: Mencatat penarikan barang dari stok untuk dikembalikan ke supplier (misalnya karena mutu) dan mengajukannya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Recall / Retur minimal Operasional; izin Django: recall.add_recall.
- **Sebelum mulai**: Stok barang dan batch ada; supplier tersedia.
- **Rute (nama URL dan path)**: `recall:recall_list` `/recall/`; `recall:recall_create` `/recall/create/`; `recall:recall_submit` `/recall/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengeluaran** > **Recall / Retur**, lalu tekan **Buat Dokumen Recall**. (layar `UI-069-recall-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Dokumen Recall)
  2. Isi **Recall date** dan pilih **Supplier** (wajib); isi **Notes** bila perlu. Tidak ada pilihan jenis recall. (layar `UI-070-recall-buat`, peran tangkap GUDANG, kotak: Pilihan supplier)
  3. Pada **Item Recall**, isi **Barang**, **Batch Stok**, **Kuantitas**, dan **Alasan** per baris. (layar `UI-070-recall-buat`, peran tangkap GUDANG, kotak: Baris barang)
  4. Tekan **Simpan**. (layar `UI-070-recall-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
  5. Pada detail Draft tekan **Ajukan**; nomor recall terbit. (layar `UI-071-recall-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ajukan)
- **Gambar**: `UI-069-recall-daftar`, `UI-070-recall-buat`, `UI-071-recall-detail-draft`
- **Hasil yang terlihat**: "Draft recall berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." lalu "Recall REC-... berhasil diajukan." dengan status **Diajukan**.
- **Perhatikan**: Label **Recall date** dan **Notes** tampil berbahasa Inggris. Daftar memuat kolom No. Dokumen, Tanggal, Supplier, Status, dan Dibuat oleh. Detail Draft juga memiliki **Ubah** dan **Hapus**.
- **Jika gagal**:
  - Pesan/gejala "Tambahkan minimal 1 item sebelum mengajukan recall.": Tambahkan baris item lewat **Ubah**.
  - Pesan/gejala "Jumlah harus lebih dari 0." atau "Batch stok harus sesuai dengan barang yang dipilih.": Perbaiki baris.
  - Pesan/gejala "Hanya recall Draft yang dapat diajukan.": Status sudah berubah.
- **[pemilik]**: Istilah untuk pembaca awam: kode memakai "Recall / Retur" dan hanya mengenal pengembalian ke supplier; mohon konfirmasi bahwa panduan memakai penjelasan itu.

#### T-RCL-02 Memverifikasi recall dan menandainya selesai

- **Tujuan**: Memverifikasi (stok berkurang) dan menutup recall.
- **Siapa**: Admin atau Kepala Instalasi dengan skop Persetujuan Recall, atau Plh. Kepala Instalasi bermodul Recall; izin Django: recall.change_recall. Petugas Gudang (skop Operasional) tidak dapat memverifikasi atau menandai selesai, walaupun tombolnya tampil pada detail.
- **Sebelum mulai**: Recall Diajukan.
- **Rute (nama URL dan path)**: `recall:recall_verify` `/recall/<pk>/verify/`; `recall:recall_complete` `/recall/<pk>/complete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Periksa barang lalu tekan **Verifikasi** dan setujui konfirmasi "Verifikasi recall? Stok akan dikurangi dan tidak dapat dibatalkan." (layar `UI-072-recall-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Verifikasi)
  2. Setelah proses fisik selesai, tekan **Tandai Selesai** dan setujui "Tandai recall ini selesai?". (layar `UI-073-recall-detail-verifikasi`, peran tangkap KEPALA, kotak: Tombol Tandai Selesai)
- **Gambar**: `UI-072-recall-detail-diajukan`, `UI-073-recall-detail-verifikasi`
- **Hasil yang terlihat**: "Recall REC-... berhasil diverifikasi dan stok diperbarui." (stok berkurang lewat transaksi keluar; status **Terverifikasi**); lalu "Recall REC-... ditandai selesai." (status **Selesai**). Recall Terverifikasi tidak dapat dikembalikan ke status sebelumnya; recall **Selesai** dapat dikembalikan ke Terverifikasi lewat **Kembali ke Terverifikasi**.
- **Jika gagal**:
  - Pesan/gejala "Stok tidak cukup untuk <barang>. Tersedia X, diminta Y.": Periksa stok atau ubah jumlah.
  - Pesan/gejala "Anda tidak memiliki level akses modul yang diperlukan." atau "Anda tidak memiliki wewenang verifikasi recall.": Akun tanpa skop Persetujuan Recall.
  - Pesan/gejala "Recall tidak memiliki item untuk diverifikasi.", "Hanya recall berstatus Diajukan yang dapat diverifikasi.", "Hanya recall terverifikasi yang dapat ditandai selesai.": Periksa isi dan status dokumen.
  - Pesan/gejala "Recall yang sudah memotong stok tidak dapat dikembalikan ke Draft." atau "Recall terverifikasi tidak dapat dikembalikan ke status sebelumnya karena stok sudah diperbarui.": Koreksi lewat alur resmi lain.

### Kedaluwarsa (expired)

#### T-EXP-01 Memantau barang mendekati kedaluwarsa

- **Tujuan**: Menemukan batch yang sudah atau akan kedaluwarsa dan membuat dokumen darinya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang, Auditor; syarat modul Kadaluarsa minimal Lihat; izin Django: expired.view_expired. Membuat dokumen memerlukan izin expired.add_expired (Auditor tidak memilikinya).
- **Sebelum mulai**: Stok bertanggal kedaluwarsa.
- **Rute (nama URL dan path)**: `expired:expired_alerts` `/expired/alerts/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengeluaran** > **Pemantauan Kedaluwarsa**. Halaman **Stok Mendekati/Kedaluwarsa** menampilkan stok yang sudah kedaluwarsa atau akan kedaluwarsa dalam 90 hari; gunakan pencarian, **Semua Lokasi**, **Semua level**, dan **Tampilkan yang belum diproses** (atau **Tampilkan semua**) untuk menyaring. (layar `UI-074-exp-pantau`, peran tangkap GUDANG, kotak: Filter tingkat)
  2. Baca tabel: Kode, Nama Barang, Kategori, Batch/Lot, Lokasi, Tanggal Kedaluwarsa, Sisa Hari, Tersedia, dan Status Proses (Belum diajukan, Sebagian diajukan, Sudah diajukan). (layar `UI-074-exp-pantau`, peran tangkap GUDANG, kotak: Tabel batch)
  3. Centang batch yang akan diproses lalu tekan **Buat Dokumen dari Pilihan** (tombol aktif setelah ada pilihan). (layar `UI-074-exp-pantau`, peran tangkap GUDANG, kotak: Tombol Buat Dokumen dari Pilihan)
- **Gambar**: `UI-074-exp-pantau`
- **Hasil yang terlihat**: Formulir **Buat Dokumen Expired** terbuka dengan baris dari batch yang dipilih. Pilihan level: **Semua level**, **Sudah kedaluwarsa**, **Mendekati kedaluwarsa (≤ 90 hari)**, **Kritis (0–30 hari, termasuk hari ED)**.
- **Perhatikan**: Tautan **Daftar Dokumen** membuka daftar dokumen kedaluwarsa.
- **Jika gagal**: Tidak ada pesan khusus; bila daftar kosong, ubah filter **Tampilkan yang belum diproses** menjadi **Tampilkan semua**.

#### T-EXP-02 Membuat dan mengajukan dokumen barang kedaluwarsa

- **Tujuan**: Mendokumentasikan barang kedaluwarsa sebelum dikeluarkan dari stok.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Kadaluarsa minimal Operasional; izin Django: expired.add_expired.
- **Sebelum mulai**: Stok kedaluwarsa tercatat.
- **Rute (nama URL dan path)**: `expired:expired_create` `/expired/create/`; `expired:expired_submit` `/expired/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengeluaran** > **Kedaluwarsa**. Halaman **Daftar Pemusnahan (Kedaluwarsa)** tampil; tekan **Buat Dokumen**. (layar `UI-075-exp-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Dokumen)
  2. Pada **Buat Dokumen Expired**, isi **Report date** dan **Notes**. (layar `UI-076-exp-buat`, peran tangkap GUDANG, kotak: Kolom tanggal laporan)
  3. Pada **Item Kedaluwarsa**, isi **Barang**, **Batch Stok**, **Kuantitas**, dan **Keterangan**; tekan **Simpan**. (layar `UI-076-exp-buat`, peran tangkap GUDANG, kotak: Baris barang)
  4. Pada detail Draft tekan **Ajukan** dan setujui "Ajukan dokumen ini?"; nomor terbit. (layar `UI-077-exp-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ajukan)
- **Gambar**: `UI-075-exp-daftar`, `UI-076-exp-buat`, `UI-077-exp-detail-draft`
- **Hasil yang terlihat**: "Draft dokumen kedaluwarsa berhasil dibuat. Nomor dokumen akan diterbitkan saat diajukan." lalu "Dokumen EXP-... berhasil diajukan." (status **Diajukan**).
- **Perhatikan**: Label **Report date** dan **Notes** tampil berbahasa Inggris. Daftar memuat tombol **Generate Expired Audit Report**, **Stok Mendekati/Kedaluwarsa**, dan **Buat Dokumen**. Detail Draft memiliki juga **Ubah** dan **Hapus** (konfirmasi hapus draft).
- **Jika gagal**:
  - Pesan/gejala "Jumlah melebihi stok yang masih bisa diproses. Sisa tersedia X setelah dikurangi dokumen kedaluwarsa yang masih diajukan sebanyak Y.": Kurangi jumlah.
  - Pesan/gejala "Tambahkan minimal 1 item sebelum mengajukan dokumen.": Tambahkan item lewat **Ubah**.
  - Pesan/gejala "Hanya dokumen Draft yang dapat diajukan.": Status sudah berubah.

#### T-EXP-03 Memverifikasi dan menandai dimusnahkan

- **Tujuan**: Mengeluarkan barang kedaluwarsa dari stok lalu mencatat pemusnahan.
- **Siapa**: Verifikasi: Admin atau Kepala dengan skop Persetujuan Kedaluwarsa, atau Plh. Kepala Instalasi bermodul Kedaluwarsa. **Tandai Dimusnahkan**: Admin, Kepala, atau Petugas Gudang dengan skop Operasional Kedaluwarsa. Tombol hanya tampil bagi yang berwenang.
- **Sebelum mulai**: Dokumen Diajukan.
- **Rute (nama URL dan path)**: `expired:expired_verify` `/expired/<pk>/verify/`; `expired:expired_dispose` `/expired/<pk>/dispose/`; `mobile:expired_approve` `/mobile/approvals/expired/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Kepala memeriksa dokumen lalu menekan **Verifikasi** dan menyetujui "Verifikasi dokumen ini? Stok akan dikurangi sesuai item yang di...". (layar `UI-078-exp-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Verifikasi)
  2. Petugas menekan **Tandai Dimusnahkan** setelah pemusnahan fisik dan menyetujui "Tandai dokumen ini sebagai dimusnahkan?". (layar `UI-079-exp-detail-verified`, peran tangkap GUDANG, kotak: Tombol Tandai Dimusnahkan)
- **Gambar**: `UI-078-exp-detail-diajukan`, `UI-079-exp-detail-verified`
- **Hasil yang terlihat**: "Dokumen EXP-... berhasil diverifikasi dan stok diperbarui." (transaksi keluar tercatat; status **Terverifikasi**); lalu "Dokumen EXP-... ditandai dimusnahkan." Status akhir tampil sebagai **Keluar dari Stock**.
- **Perhatikan**: Alternatif di ponsel: T-MOB-02. Dokumen Terverifikasi tidak dapat dikembalikan ke Draft karena stok sudah dikurangi; dokumen **Keluar dari Stock** dapat dikembalikan ke Terverifikasi lewat **Kembali ke Terverifikasi**.
- **Jika gagal**:
  - Pesan/gejala "Dokumen yang sudah memotong stok tidak dapat dikembalikan ke Draft." atau "Dokumen terverifikasi tidak dapat dikembalikan ke status sebelumnya karena stok sudah diperbarui.": Koreksi lewat alur resmi.
  - Pesan/gejala "Stok tidak cukup untuk <barang>. Tersedia X, diminta Y.": Periksa stok.
  - Pesan/gejala "Anda tidak memiliki izin untuk memverifikasi dokumen ini." atau "Hanya Kepala Instalasi, Admin, atau Plh. yang berwenang dapat memverifikasi dokumen ini.": Gunakan akun berwenang.
  - Pesan/gejala "Hanya dokumen terverifikasi yang dapat ditandai dimusnahkan.": Verifikasi dahulu.
- **[pemilik]**: Apakah label status akhir **Keluar dari Stock** (untuk DISPOSED) dipertahankan atau diganti istilah resmi (misalnya Dimusnahkan) pada panduan.

#### T-EXP-04 Membaca laporan audit kedaluwarsa

- **Tujuan**: Melihat riwayat dokumen kedaluwarsa untuk audit, dengan CSV dan cetak.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang, Auditor; syarat modul Kadaluarsa minimal Lihat; izin Django: expired.view_expired.
- **Sebelum mulai**: Sudah masuk.
- **Rute (nama URL dan path)**: `expired:expired_audit_report` `/expired/audit-report/`; `expired:expired_print` `/expired/<pk>/print/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Kedaluwarsa**, lalu tekan **Generate Expired Audit Report**. Dialog **Generate Expired Audit Report** tampil. (layar `UI-080-exp-audit`, peran tangkap AUDITOR, kotak: Judul dialog)
  2. Pilih **Basis Tanggal** (Tanggal Pemusnahan, Tanggal Verifikasi, atau Tanggal Dibuat), isi **Tanggal Mulai**, **Tanggal Selesai**, dan saring **Lokasi**, **Sumber Dana**, atau **Barang** bila perlu. (layar `UI-080-exp-audit`, peran tangkap AUDITOR, kotak: Pilihan Basis Tanggal)
  3. Tekan **Download CSV** atau **Print / Save PDF** (atau **Batal**). (layar `UI-080-exp-audit`, peran tangkap AUDITOR, kotak: Tombol Download CSV)
- **Gambar**: `UI-080-exp-audit`
- **Hasil yang terlihat**: **Download CSV** mengunduh berkas CSV; **Print / Save PDF** membuka laporan siap cetak. Dokumen individual dapat dicetak dari alamat cetak dokumen.
- **Perhatikan**: Tidak ada halaman laporan yang dibuka langsung dari menu; alamat `/expired/audit-report/` tanpa filter dari dialog dialihkan ke daftar dengan pesan "Filter laporan audit kedaluwarsa tidak valid." Judul dialog dan tombolnya berbahasa Inggris.
- **Jika gagal**:
  - Pesan/gejala "Filter laporan audit kedaluwarsa tidak valid.": Buka laporan lewat dialog dan isi tanggal dengan benar.
  - Pesan/gejala "Tanggal mulai tidak boleh lebih dari tanggal selesai.": Perbaiki rentang tanggal.
  - Pesan/gejala "Format export tidak valid." (halaman galat): Gunakan tombol **Download CSV** atau **Print / Save PDF**.

### Stock Opname IFK (stock_opname)

#### T-OPN-01 Membuat dan memulai stock opname IFK

- **Tujuan**: Menyiapkan hitung fisik gudang dan membekukan stok sistem sebagai pembanding.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Stock Opname minimal Operasional; izin Django: stock_opname.add_stockopname, change_stockopname.
- **Sebelum mulai**: Jadwal hitung dan petugas penghitung ditentukan.
- **Rute (nama URL dan path)**: `stock_opname:opname_create` `/stock-opname/create/`; `stock_opname:opname_start` `/stock-opname/<pk>/start/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Stock Opname**, lalu tekan **Buat Baru**. (layar `UI-081-opn-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Baru)
  2. Pilih **Tipe Periode**, isi **Tanggal Mulai** dan **Tanggal Selesai**, centang **Kategori Barang** yang akan dihitung, centang **Ditugaskan Kepada**, dan isi **Catatan**; tekan **Simpan**. Lokasi tidak dipilih di sini. (layar `UI-082-opn-buat`, peran tangkap GUDANG, kotak: Kolom periode selesai)
  3. Pada detail Draft tekan **Mulai Opname** dan setujui "Mulai stock opname?"; sistem mengambil foto stok (snapshot) dan menerbitkan nomor berdasarkan tanggal selesai periode. (layar `UI-083-opn-detail-draft`, peran tangkap GUDANG, kotak: Tombol Mulai Opname)
- **Gambar**: `UI-081-opn-daftar`, `UI-082-opn-buat`, `UI-083-opn-detail-draft`
- **Hasil yang terlihat**: "Draft Stock Opname berhasil dibuat. Nomor dokumen akan diterbitkan saat dimulai." lalu "Stock Opname dimulai. N item stok berhasil di-snapshot." Status **Sedang Berjalan**; nomor terbit (contoh SO-202612-00001).
- **Perhatikan**: Daftar memuat kolom No. Dokumen, Periode, Tanggal, Status, Dibuat Oleh, Ditugaskan Kepada, Tanggal Dibuat, dan Aksi (**Ubah** dan **Hapus** hanya untuk Draft).
- **Jika gagal**:
  - Pesan/gejala "Tanggal mulai tidak boleh lebih besar dari tanggal selesai.": Perbaiki periode.
  - Pesan/gejala "Stock Opname ini sudah dimulai atau diselesaikan.": Muat ulang halaman.
  - Pesan/gejala "Stock Opname gagal dimulai. Silakan coba lagi.": Ulangi; bila berulang laporkan ke Admin.
- **[pemilik]**: Kode tidak memuat aturan yang melarang dua opname berjalan bersamaan pada kategori atau periode yang sama; apakah aturan itu diperlukan menjadi keputusan pemilik.

#### T-OPN-02 Memasukkan hasil hitung fisik

- **Tujuan**: Mengisi hasil hitung per barang atau batch.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Stock Opname minimal Operasional; izin Django: stock_opname.change_stockopnameitem.
- **Sebelum mulai**: Opname Sedang Berjalan.
- **Rute (nama URL dan path)**: `stock_opname:opname_input` `/stock-opname/<pk>/input/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada detail opname tekan **Input Hitung**. (layar `UI-085-opn-detail-berjalan`, peran tangkap GUDANG, kotak: Tombol Input Hitung)
  2. Pilih **Lokasi** (atau biarkan **Semua Lokasi**). Tabel memuat Lokasi, Nama Barang, Tanggal Kedaluwarsa, Batch/Lot, Sumber Dana, Harga Satuan, Satuan, **Stok Sistem**, **Stok Update**, **Stok Fisik**, dan **Catatan**. (layar `UI-084-opn-input`, peran tangkap GUDANG, kotak: Pilihan lokasi)
  3. Isi **Stok Fisik** tiap baris hasil hitung (kosongkan baris yang belum dihitung) lalu tekan **Simpan**. (layar `UI-084-opn-input`, peran tangkap GUDANG, kotak: Kolom Stok Fisik)
- **Gambar**: `UI-085-opn-detail-berjalan`, `UI-084-opn-input`
- **Hasil yang terlihat**: "N item berhasil diperbarui." Detail menampilkan "N / M item dihitung" dan jumlah selisih; **Refresh Stok Update** memuat ulang kolom Stok Update terbaru.
- **Jika gagal**:
  - Pesan/gejala "Jumlah aktual harus berupa angka yang valid." atau "Jumlah aktual tidak boleh kurang dari 0.": Perbaiki angka pada baris yang ditandai.
  - Pesan/gejala "Beberapa input jumlah aktual tidak valid. Periksa data yang ditandai.": Perbaiki semua baris bertanda galat.
  - Pesan/gejala "Stock Opname ini sudah diselesaikan atau belum dimulai.": Input hanya untuk opname Sedang Berjalan.

#### T-OPN-03 Menyelesaikan opname dan mencetak laporan selisih

- **Tujuan**: Menutup hitung; selisih membutuhkan persetujuan Kepala; stok tidak berubah otomatis.
- **Siapa**: Admin, Kepala Instalasi, Petugas Gudang. Tanpa selisih: skop Operasional Stock Opname. Dengan selisih: Admin atau Kepala dengan skop Persetujuan, atau Plh. Kepala Instalasi bermodul Stock Opname.
- **Sebelum mulai**: Seluruh baris sudah dihitung.
- **Rute (nama URL dan path)**: `stock_opname:opname_complete` `/stock-opname/<pk>/complete/`; `stock_opname:opname_print` `/stock-opname/<pk>/print/`; `stock_opname:opname_report_print` `/stock-opname/<pk>/report/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Tekan **Selesaikan** dan setujui "Selesaikan stock opname ini?". (layar `UI-085-opn-detail-berjalan`, peran tangkap GUDANG, kotak: Tombol Selesaikan)
  2. Cetak dengan **Cetak Opname** (laporan hitung) atau **Cetak Selisih** (hanya tampil bila ada selisih). (layar `UI-086-opn-detail-selesai`, peran tangkap KEPALA, kotak: Tombol Cetak Selisih)
- **Gambar**: `UI-085-opn-detail-berjalan`, `UI-086-opn-detail-selesai`
- **Hasil yang terlihat**: "Stock Opname SO-... telah diselesaikan." Status **Selesai**. Penyesuaian stok TIDAK dibuat otomatis: tindak lanjut selisih lewat alur resmi lain.
- **Perhatikan**: Opname IFK tidak menyesuaikan stok atau ledger. Kolom **Stok Update** adalah stok sistem terkini saat opname diselesaikan.
- **Jika gagal**:
  - Pesan/gejala "Stock Opname belum dapat diselesaikan karena belum ada item yang dihitung." atau "... masih ada item yang belum dihitung.": Lengkapi hitungan lewat **Input Hitung**.
  - Pesan/gejala "Stock Opname dengan selisih hanya dapat diselesaikan oleh approver.": Minta Kepala atau Plh. menyelesaikan.
  - Pesan/gejala "Anda tidak memiliki akses operasional untuk menyelesaikan Stock Opname.": Akun tanpa skop Operasional.
  - Pesan/gejala "Stock Opname gagal diselesaikan. Silakan coba lagi.": Ulangi; bila berulang laporkan.
- **[pemilik]**: Bagaimana selisih ditindaklanjuti setelah opname (prosedur di luar aplikasi: berita acara, penyesuaian stok).

### Puskesmas (puskesmas)

#### T-PKM-01 Mengelola Poli/Pustu (subunit) Puskesmas

- **Tujuan**: Mendaftarkan ruang tindakan atau pustu yang menjadi kolom pada pemakaian rinci.
- **Siapa**: Operator Puskesmas untuk fasilitas akun sendiri, dan Admin (memilih Puskesmas). Kepala Instalasi, Admin Umum, Petugas Gudang, dan Auditor tidak dapat membuat, mengubah, atau menghapus (`_check_puskesmas_consumption_creator_access`). Izin Django: puskesmas.add_puskesmassubunit.
- **Sebelum mulai**: Akun operator terhubung ke Puskesmas aktif.
- **Rute (nama URL dan path)**: `puskesmas:subunit_list` `/puskesmas/subunit/`; `puskesmas:subunit_create` `/puskesmas/subunit/buat/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Poli/Pustu Puskesmas**, tekan **Tambah Poli/Pustu**. (layar `UI-099-pkm-subunit-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Tambah)
  2. Isi **Nama Poli/Pustu** (paling banyak 120 karakter). (layar `UI-100-pkm-subunit-buat`, peran tangkap PUSKESMAS, kotak: Kolom Nama)
  3. Pilih **Jenis Poli/Pustu**: Ruang Tindakan atau Puskesmas Pembantu. Biarkan **Aktif** menyala. (layar `UI-100-pkm-subunit-buat`, peran tangkap PUSKESMAS, kotak: Pilihan Jenis)
  4. Tekan **Simpan Poli/Pustu**. (layar `UI-100-pkm-subunit-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan)
- **Gambar**: `UI-099-pkm-subunit-daftar`, `UI-100-pkm-subunit-buat`
- **Hasil yang terlihat**: Pesan "Poli/Pustu (nama) berhasil dibuat."; subunit muncul pada daftar dan menjadi kolom pada pemakaian rinci. Setiap baris daftar punya tombol **Ubah** dan **Hapus**.
- **Perhatikan**: Subunit yang sudah dipakai pada data pemakaian tidak dapat dihapus; nonaktifkan lewat **Ubah**.
- **Jika gagal**:
  - Pesan "Akun operator belum terhubung ke fasilitas puskesmas.": Hubungi administrator untuk menautkan akun.
  - Pesan "Poli/Pustu tidak dapat dihapus karena sudah dipakai pada data pemakaian. Nonaktifkan entri ini sebagai gantinya.": Pakai **Ubah** dan matikan **Aktif**.
  - Pesan "Nama Poli/Pustu tidak boleh lebih dari 120 karakter.": Persingkat nama.

#### T-PKM-02 Membuat dan mengajukan Permintaan Barang Puskesmas

- **Tujuan**: Meminta barang ke Instalasi di luar siklus LPLPO.
- **Siapa**: Hanya Operator Puskesmas (peran Operator Puskesmas; pesan "Hanya operator Puskesmas yang dapat membuat permintaan khusus." untuk peran lain). Terbatas pada fasilitas sendiri. Izin Django: puskesmas.add_puskesmasrequest.
- **Sebelum mulai**: Akun terhubung ke Puskesmas aktif.
- **Rute (nama URL dan path)**: `puskesmas:request_list` `/puskesmas/permintaan/`; `puskesmas:request_create` `/puskesmas/permintaan/buat/`; `puskesmas:request_submit` `/puskesmas/permintaan/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Permintaan Barang**, tekan **Buat Permintaan**. (layar `UI-101-pkm-minta-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Buat Permintaan)
  2. Isi **Tanggal Permintaan** dan **Catatan**. Nomor dokumen boleh dikosongkan (dibuat otomatis). (layar `UI-102-pkm-minta-buat`, peran tangkap PUSKESMAS, kotak: Kolom catatan)
  3. Pada **Daftar Barang**, ketik nama pada kolom **Barang**, isi **Jumlah Diminta**; tekan **Tambah Baris** bila perlu. (layar `UI-102-pkm-minta-buat`, peran tangkap PUSKESMAS, kotak: Baris barang)
  4. Tekan **Simpan Draft**. (layar `UI-102-pkm-minta-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan)
  5. Pada detail permintaan Draft, tekan **Ajukan Permintaan**. (layar `UI-103-pkm-minta-detail-draft`, peran tangkap PUSKESMAS, kotak: Tombol Ajukan)
- **Gambar**: `UI-101-pkm-minta-daftar`, `UI-102-pkm-minta-buat`, `UI-103-pkm-minta-detail-draft`
- **Hasil yang terlihat**: Pesan "Permintaan (nomor) berhasil diajukan."; status Diajukan dan menunggu persetujuan (T-PKM-03).
- **Perhatikan**: Draft dan Ditolak dapat diubah (**Edit**) atau dihapus (**Hapus**). Permintaan Diajukan dapat dikembalikan dengan **Kembalikan ke Draft** oleh pembuatnya sebelum diproses.
- **Jika gagal**:
  - Pesan "Jumlah harus lebih dari 0.": Isi jumlah diminta dengan angka positif.
  - Pesan "Tambahkan minimal 1 item sebelum mengajukan permintaan.": Isi sedikitnya satu baris barang.
  - Pesan "Hanya permintaan berstatus Draft yang dapat diajukan.": Kembalikan ke Draft dahulu.

#### T-PKM-03 Menyetujui atau menolak Permintaan Barang

- **Tujuan**: Menyetujui sehingga Distribusi Permintaan Khusus berstatus Draft dibuat, atau menolak dengan alasan.
- **Siapa**: Admin. Kepala Instalasi atau Plh. hanya bila akun terhubung ke Puskesmas pemilik permintaan, karena pemeriksaan fasilitas (`_check_request_facility_access`) berlaku juga bagi penyetuju; tanpa tautan itu muncul halaman 403 "Akun Anda belum terhubung ke fasilitas puskesmas." Syarat tambahan: skop modul Permintaan Puskesmas minimal Persetujuan dan izin puskesmas.change_puskesmasrequest. Operator Puskesmas tidak dapat memutuskan.
- **Sebelum mulai**: Permintaan berstatus Diajukan.
- **Rute (nama URL dan path)**: `puskesmas:request_detail` `/puskesmas/permintaan/<pk>/`; `puskesmas:request_approve` `/puskesmas/permintaan/<pk>/approve/`; `puskesmas:request_reject` `/puskesmas/permintaan/<pk>/reject/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Periksa isi permintaan pada **Daftar Barang**; isi kolom **Disetujui** minimal satu baris dengan angka lebih dari 0. (layar `UI-104-pkm-minta-detail-diajukan`, peran tangkap ADMIN, kotak: Tabel barang)
  2. Tekan **Setujui Permintaan**. (layar `UI-104-pkm-minta-detail-diajukan`, peran tangkap ADMIN, kotak: Tombol Setujui Permintaan)
  3. Untuk menolak, tekan **Tolak**; pada jendela **Tolak Permintaan** isi **Alasan penolakan (opsional)**, lalu tekan **Tolak Permintaan**. (layar `UI-104-pkm-minta-detail-diajukan`, peran tangkap ADMIN, kotak: Tombol Tolak)
  4. Setelah disetujui, tekan **Lihat Distribusi** untuk melanjutkan di T-DST-02. (layar `UI-105-pkm-minta-detail-setuju`, peran tangkap ADMIN, kotak: Tombol Lihat Distribusi)
- **Gambar**: `UI-104-pkm-minta-detail-diajukan`, `UI-105-pkm-minta-detail-setuju`
- **Hasil yang terlihat**: Disetujui: pesan "Permintaan (nomor) disetujui. Distribusi (nomor) telah dibuat sebagai Draft." dan pita status Disetujui. Ditolak: pesan "Permintaan (nomor) ditolak." dan status Ditolak.
- **Jika gagal**:
  - Pesan "Isi jumlah disetujui (> 0) untuk minimal 1 item sebelum menyetujui.": Isi kolom **Disetujui**.
  - Pesan "Hanya permintaan berstatus Diajukan yang dapat disetujui." atau "... ditolak.": Muat ulang; permintaan sudah diputuskan.
  - Halaman 403 "Akun Anda belum terhubung ke fasilitas puskesmas.": Gunakan akun Admin atau minta administrator menautkan akun.

#### T-PKM-04 Mengonfirmasi penerimaan barang di Puskesmas

- **Tujuan**: Mengecek barang yang tiba dan menyimpan konfirmasi; hanya yang terkonfirmasi masuk ke penerimaan LPLPO.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri (izin puskesmas.add_puskesmasreceiptconfirmation; skop modul Permintaan Puskesmas minimal Operasional).
- **Sebelum mulai**: Ada distribusi ke Puskesmas berstatus Didistribusikan yang belum punya konfirmasi (daftar **Distribusi Menunggu Konfirmasi**).
- **Rute (nama URL dan path)**: `puskesmas:receiving_list` `/puskesmas/penerimaan/`; `puskesmas:receiving_create` `/puskesmas/penerimaan/buat/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Konfirmasi Penerimaan**. Pada tabel **Distribusi Menunggu Konfirmasi**, tekan **Konfirmasi** pada distribusi yang dimaksud, atau tekan **Buka Form Konfirmasi**. (layar `UI-106-pkm-terima-daftar`, peran tangkap PUSKESMAS, kotak: Tautan Konfirmasi distribusi)
  2. Bila memakai **Buka Form Konfirmasi**, ketik atau pilih distribusi pada **Distribusi Sumber**, lalu tekan **Muat Checklist**. (layar `UI-107-pkm-terima-buat`, peran tangkap PUSKESMAS, kotak: Pilihan Distribusi Sumber)
  3. Periksa daftar barang pada **Checklist Konfirmasi Penerimaan** (jumlah, harga satuan, batch, kedaluwarsa dari distribusi) dan centang **Sesuai** pada tiap barang yang benar-benar diterima. Jumlah tidak diubah di sini. (layar `UI-301-pkm-terima-checklist`, peran tangkap PUSKESMAS, kotak: Daftar checklist)
  4. Bila ada barang kurang atau berbeda, isi **Catatan** pada bagian **Catatan Selisih**. Tekan **Simpan Draft** untuk menyimpan sementara. (layar `UI-301-pkm-terima-checklist`, peran tangkap PUSKESMAS, kotak: Tombol Simpan Draft)
  5. Bila semua baris sudah dicentang, tekan **Simpan Konfirmasi**. (layar `UI-301-pkm-terima-checklist`, peran tangkap PUSKESMAS, kotak: Tombol Simpan Konfirmasi)
- **Gambar**: `UI-106-pkm-terima-daftar`, `UI-107-pkm-terima-buat`, `UI-301-pkm-terima-checklist`
- **Hasil yang terlihat**: Pesan "Konfirmasi penerimaan (nomor) berhasil dibuat."; status Terkonfirmasi; penerimaan masuk ke LPLPO dan stok jurnal Puskesmas. Konfirmasi yang belum lengkap tampil sebagai Draft ("Draft: barang belum lengkap").
- **Jika gagal**:
  - Pesan "Semua baris harus dicentang untuk menyimpan konfirmasi final. Gunakan Simpan Draft bila barang belum lengkap.": Centang semua baris atau pilih **Simpan Draft**.
  - Pesan "Distribusi sumber wajib dipilih.": Pilih distribusi dahulu lalu **Muat Checklist**.
  - Pesan "Distribusi ini sudah memiliki konfirmasi penerimaan.": Buka konfirmasi yang ada dari daftar.
  - Pesan "Checklist konfirmasi tidak lengkap. Muat ulang baris distribusi lalu coba lagi.": Tekan **Muat Checklist** lagi.
  - Pesan "Hanya distribusi berstatus terdistribusi yang dapat dikonfirmasi.": Tunggu Instalasi menyelesaikan distribusi.

#### T-PKM-05 Mencatat pemakaian rinci dan memfinalisasi bulan

- **Tujuan**: Mengisi pemakaian per barang dan poli/pustu lalu mengunci bulan agar dipakai LPLPO.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri (pesan "Pemakaian hanya dapat dikelola operator fasilitas sendiri." untuk peran lain). Izin Django: puskesmas.add_puskesmasconsumption dan change_.
- **Sebelum mulai**: Saldo awal terverifikasi (T-PKM-06); pencatatan kedaluwarsa lengkap (T-PKM-07); minimal satu Poli/Pustu aktif (T-PKM-01).
- **Rute (nama URL dan path)**: `puskesmas:consumption_list` `/puskesmas/pemakaian/`; `puskesmas:consumption_create` `/puskesmas/pemakaian/buat/`; `puskesmas:consumption_finalize` `/puskesmas/pemakaian/<pk>/finalisasi/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Input Pemakaian**, tekan **Buat Dokumen**. (layar `UI-108-pkm-pakai-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Buat Dokumen)
  2. Pilih **Bulan**; **Tahun** terisi tahun berjalan. Matriks barang dan poli/pustu langsung tampil (operator tidak memakai tombol Muat Matriks). (layar `UI-302-pkm-pakai-buat`, peran tangkap PUSKESMAS, kotak: Pilihan bulan)
  3. Isi jumlah pemakaian bilangan bulat pada tiap sel **Matriks Pemakaian**, lalu tekan **Simpan Pemakaian**. (layar `UI-302-pkm-pakai-buat`, peran tangkap PUSKESMAS, kotak: Matriks pemakaian)
  4. Untuk mengubah draf, buka dokumen dari daftar dan tekan **Ubah**; simpan dengan **Simpan Perubahan**. (layar `UI-109-pkm-pakai-detail`, peran tangkap PUSKESMAS, kotak: Tombol Ubah)
  5. Pada hari terakhir bulan atau sesudahnya, setelah penarikan kedaluwarsa tercatat, tekan **Finalisasi**. (layar `UI-109-pkm-pakai-detail`, peran tangkap PUSKESMAS, kotak: Tombol Finalisasi)
- **Gambar**: `UI-108-pkm-pakai-daftar`, `UI-302-pkm-pakai-buat`, `UI-109-pkm-pakai-detail`
- **Hasil yang terlihat**: Pesan "Pemakaian difinalisasi dengan alokasi harga asli."; status inventaris "Diposting · revisi 1" dan jumlah dikurangkan dari stok lapisan.
- **Perhatikan**: Setelah finalisasi, **Ubah** menampilkan kolom **Alasan penandaan / koreksi** (alasan koreksi wajib); koreksi disimpan sebagai revisi baru dengan pesan "Koreksi pemakaian dan LPLPO disimpan dengan jejak revisi." Dokumen yang sudah punya revisi tidak dapat dihapus. Tautan **Periksa kedaluwarsa** pada detail menuju T-PKM-07.
- **Jika gagal**:
  - Pesan "Pemakaian belum dapat difinalisasi sebelum hari terakhir bulan.": Tunggu hari terakhir bulan.
  - Pesan "Saldo awal terverifikasi untuk periode ini belum tersedia.": Selesaikan T-PKM-06.
  - Pesan "Simpan draf pemakaian terlebih dahulu sebelum finalisasi.": Simpan dokumen lebih dulu.
  - Pesan "Pemakaian (bulan/tahun) belum difinalisasi, termasuk bila nihil.": Finalisasi bulan sebelumnya dahulu.
  - Pesan tentang batch kedaluwarsa ("... kedaluwarsa ...; selesaikan aturan/alur kedaluwarsa ..."): Catat penarikan di T-PKM-07.
  - Pesan "Barang #(nomor): pemakaian (jumlah), kekurangan (jumlah). Draf tetap tersedia.": Kurangi pemakaian atau periksa saldo.
  - Pesan "Alasan koreksi wajib diisi.": Isi **Alasan penandaan / koreksi**.
  - Pesan "Tambahkan minimal 1 Poli/Pustu aktif sebelum menyimpan pemakaian.": Selesaikan T-PKM-01.

#### T-PKM-06 Menyiapkan dan memverifikasi saldo awal Puskesmas

- **Tujuan**: Memasukkan stok awal Puskesmas (per 1 Januari) lewat CSV, lalu diperiksa petugas berbeda sebelum diposting.
- **Siapa**: Penyiap: Operator Puskesmas untuk fasilitas sendiri, atau Admin. Peninjau: Petugas Gudang dengan skop LPLPO minimal Operasional, atau Admin; peninjau harus orang berbeda dari penyiap ("Penyiap tidak boleh memverifikasi pengajuannya sendiri."). Petugas Gudang tidak dapat menyiapkan saldo awal. Kepala hanya melihat.
- **Sebelum mulai**: Puskesmas belum punya saldo awal terverifikasi; berkas CSV dari templat; dua akun berbeda.
- **Rute (nama URL dan path)**: `puskesmas:opening_list` `/puskesmas/saldo-awal/`; `puskesmas:opening_template` `/puskesmas/saldo-awal/template/`; `puskesmas:opening_create` `/puskesmas/saldo-awal/buat/`; `puskesmas:opening_detail` `/puskesmas/saldo-awal/<pk>/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Operator membuka **Saldo Awal Puskesmas** (menu Administrasi), tekan **Siapkan Saldo Awal Pertama**. (layar `UI-114-pkm-saldo-list`, peran tangkap PUSKESMAS_KENANGA, kotak: Tombol Siapkan Saldo Awal Pertama)
  2. Buka bagian **1. Unduh Template dan Panduan CSV**, tekan **Unduh template CSV**, isi berkas sesuai panduan kolom. (layar `UI-115-pkm-saldo-buat`, peran tangkap PUSKESMAS_KENANGA, kotak: Bagian Unduh Template dan Panduan CSV)
  3. Pada bagian **2. Impor Data Saldo Awal**, isi **Referensi bukti verifikasi** dan pilih berkas pada **CSV saldo awal**. (layar `UI-115-pkm-saldo-buat`, peran tangkap PUSKESMAS_KENANGA, kotak: Kolom unggah)
  4. Tekan **Validasi dan Pratinjau**. (layar `UI-115-pkm-saldo-buat`, peran tangkap PUSKESMAS_KENANGA, kotak: Tombol Validasi dan Pratinjau)
  5. Periksa tabel pratinjau dan **Total nilai saldo awal**; tekan **Ajukan untuk Verifikasi** (pratinjau berlaku 24 jam) atau **Batalkan Pratinjau**. (layar `UI-116-pkm-saldo-pratinjau`, peran tangkap PUSKESMAS_KENANGA, kotak: Tombol Ajukan untuk Verifikasi)
  6. Peninjau (Petugas Gudang atau Admin) membuka pengajuan berstatus Menunggu verifikasi, memeriksa tabel, mencentang pernyataan pemeriksaan, lalu menekan **Verifikasi dan Posting**. (layar `UI-117-pkm-saldo-verif`, peran tangkap GUDANG, kotak: Tombol Verifikasi dan Posting)
  7. Bila tidak sesuai, peninjau mengisi **Alasan penolakan** lalu menekan **Tolak Pengajuan**. (layar `UI-117-pkm-saldo-verif`, peran tangkap GUDANG, kotak: Tombol Tolak Pengajuan)
- **Gambar**: `UI-114-pkm-saldo-list`, `UI-115-pkm-saldo-buat`, `UI-116-pkm-saldo-pratinjau`, `UI-117-pkm-saldo-verif`
- **Hasil yang terlihat**: Saldo awal berstatus Diposting; stok dan jurnal Puskesmas terisi; Puskesmas dapat memfinalisasi pemakaian.
- **Perhatikan**: Status: Pratinjau, Menunggu verifikasi, Ditolak, Diposting, Dibatalkan. Pembatalan hanya oleh penyiap dan hanya untuk Pratinjau yang belum diajukan ("Hanya penyiap pratinjau yang dapat membatalkannya."; "Hanya pratinjau yang belum diajukan dapat dibatalkan.").
- **Jika gagal**:
  - Pesan "Penyiap tidak boleh memverifikasi pengajuannya sendiri.": Gunakan akun peninjau lain.
  - Pesan "Pratinjau kedaluwarsa atau bukan milik Anda. Unggah ulang." atau "Isi pratinjau berubah. Unggah ulang.": Unggah CSV lagi.
  - Pesan "Header CSV harus sesuai template dan urutannya." atau "CSV harus berisi setidaknya satu baris dengan jumlah stok positif. Baris quantity kosong dilewati.": Perbaiki berkas dari templat.
  - Pesan "Referensi verifikasi wajib diisi.": Isi **Referensi bukti verifikasi**.
  - Pesan "Alasan penolakan wajib diisi.": Isi alasan saat menolak.
  - Pesan "Saldo awal pertama sudah diposting. Rekonsiliasi tahunan belum tersedia.": Puskesmas sudah punya saldo awal; aplikasi belum menyediakan koreksi tahunan. Untuk LPLPO Januari lama gunakan T-LPL-05.
  - Pesan "Verifikasi memerlukan Superuser atau GUDANG dengan akses LPLPO OPERATE.": Gunakan akun yang berwenang.

#### T-PKM-07 Mencatat penarikan barang kedaluwarsa di Puskesmas

- **Tujuan**: Mengurangi stok Puskesmas atas barang kedaluwarsa sesuai lapisan dan tanggal, dengan jejak revisi.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri (izin puskesmas.add_puskesmasexpiry). Penandaan dilakukan operator tanpa persetujuan terpisah.
- **Sebelum mulai**: Tanggal penarikan tercakup saldo awal terverifikasi; tanggal bukan masa depan.
- **Rute (nama URL dan path)**: `puskesmas:expiry_list` `/puskesmas/kedaluwarsa/`; `puskesmas:expiry_create` `/puskesmas/kedaluwarsa/buat/`; `puskesmas:expiry_edit` `/puskesmas/kedaluwarsa/<pk>/koreksi/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Kedaluwarsa Puskesmas**; tinjau batch dalam jendela peringatan, lalu tekan **Catat penarikan**. (layar `UI-110-pkm-kdl-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Catat penarikan)
  2. Isi **Tanggal aktual penarikan dari stok** dan, bila ada, **Referensi bukti**. (layar `UI-111-pkm-kdl-buat`, peran tangkap PUSKESMAS, kotak: Kolom tanggal penarikan)
  3. Pada kotak **Barang**, pilih barang, pilih **Batch / lapisan stok**, isi **Jumlah ditarik**; tekan **Tambah lapisan** untuk baris lain. (layar `UI-111-pkm-kdl-buat`, peran tangkap PUSKESMAS, kotak: Daftar lapisan)
  4. Centang pernyataan pemastian, lalu tekan **Simpan dan kurangi stok**. Sistem meminta konfirmasi. (layar `UI-111-pkm-kdl-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan dan kurangi stok)
  5. Untuk koreksi, buka dokumen dari daftar, isi **Alasan penandaan / koreksi**, lalu tekan **Simpan dan kurangi stok** (koreksi) atau **Batalkan penarikan dengan alasan**. (layar `UI-112-pkm-kdl-koreksi`, peran tangkap PUSKESMAS, kotak: Tombol Batalkan penarikan dengan alasan)
- **Gambar**: `UI-110-pkm-kdl-daftar`, `UI-111-pkm-kdl-buat`, `UI-112-pkm-kdl-koreksi`
- **Hasil yang terlihat**: Stok berkurang; dokumen tampil pada **Dokumen penarikan** dengan nomor revisi; pemakaian bulan sama dihitung ulang secara atomik.
- **Jika gagal**:
  - Pesan "Tanggal penarikan harus tanggal aktual, tidak boleh di masa depan.": Gunakan tanggal hari ini atau lampau.
  - Pesan "Tanggal penarikan belum tercakup saldo awal terverifikasi.": Selesaikan T-PKM-06.
  - Pesan "LPLPO terdampak sudah diajukan; kembalikan melalui alur berwenang dahulu.": Minta PIC menolak LPLPO.
  - Pesan "Jumlah penarikan melebihi saldo jurnal lapisan.": Kurangi jumlah.

#### T-PKM-08 Memeriksa stok Puskesmas sendiri

- **Tujuan**: Membandingkan stok digital pada LPLPO terakhir dengan stok fisik gudang Puskesmas yang tercatat pada dokumen yang sama (cek stok mandiri).
- **Siapa**: Hanya Operator Puskesmas untuk fasilitas sendiri ("Halaman stok ini hanya untuk operator Puskesmas.").
- **Sebelum mulai**: Puskesmas sudah memiliki LPLPO pada tahun yang dipilih.
- **Rute (nama URL dan path)**: `puskesmas:stock_current` `/puskesmas/stok/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stok Puskesmas**. Pilih **Tahun**, ketik kode atau nama pada **Cari barang**, atau pilih **Status selisih**, lalu tekan **Filter**. (layar `UI-113-pkm-stok`, peran tangkap PUSKESMAS, kotak: Filter)
  2. Baca tabel: Kode Barang, Nama Barang, Kategori, Satuan, Stok Digital, Stok Fisik, Selisih, Status (Sesuai atau Perlu Dicek). (layar `UI-113-pkm-stok`, peran tangkap PUSKESMAS, kotak: Tabel stok)
- **Gambar**: `UI-113-pkm-stok`
- **Hasil yang terlihat**: Ringkasan **Baris Barang**, **Ada Selisih**, **Total Digital**, **Total Fisik**, dan tabel per barang. Halaman ini tidak membaca jurnal inventaris; sumbernya LPLPO terakhir.
- **Jika gagal**:
  - Pesan "Pilihan tahun tidak valid." atau "Pilihan status selisih tidak valid.": Pilih ulang dari daftar.
  - Halaman 403 "Halaman stok ini hanya untuk operator Puskesmas.": Gunakan akun operator.

#### T-PKM-09 Menghitung Stock Opname Puskesmas dan menutup hasil

- **Tujuan**: Menghitung fisik per lokasi pada batas bulan, membandingkan dengan stok digital, dan menutup hitungan.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri. Bila ada selisih terbuka, penutupan hanya oleh peninjau Gudang yang ditugaskan ("Selisih terbuka hanya dapat ditutup oleh peninjau Gudang yang ditugaskan.").
- **Sebelum mulai**: Saldo awal terverifikasi. Stock Opname menjadi syarat LPLPO hanya mulai bulan pertama yang diaktifkan untuk Puskesmas itu; aktivasi dilakukan administrator lewat perintah `activate_puskesmas_opname` (bukan layar).
- **Rute (nama URL dan path)**: `puskesmas:opname_list` `/puskesmas/stock-opname/`; `puskesmas:opname_start` `/puskesmas/stock-opname/mulai/`; `puskesmas:opname_detail` `/puskesmas/stock-opname/<pk>/`; `puskesmas:opname_location` `/puskesmas/stock-opname/<pk>/lokasi/<key>/`; `puskesmas:opname_observation` `/puskesmas/stock-opname/<pk>/lokasi/<key>/barang/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stock Opname Puskesmas**, tekan **Mulai hitung**. (layar `UI-118-pkm-opn-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Mulai hitung)
  2. Isi **Tahun** dan **Bulan**, lalu tekan **Simpan**. (layar `UI-119-pkm-opn-mulai`, peran tangkap PUSKESMAS, kotak: Pilihan bulan)
  3. Pada detail, lihat **Cakupan lokasi**; tekan **Isi hitungan** pada tiap lokasi (gudang, ruang tindakan, pustu). (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Cakupan lokasi)
  4. Pada halaman lokasi, tekan **Tambah hasil hitung**. (layar `UI-121-pkm-opn-lokasi`, peran tangkap PUSKESMAS, kotak: Tombol Tambah hasil hitung)
  5. Pilih **Barang**, isi **Jumlah terhitung** dan **Kondisi dan penyimpanan**, lalu tekan **Simpan**. (layar `UI-122-pkm-opn-barang`, peran tangkap PUSKESMAS, kotak: Kolom jumlah terhitung)
  6. Kembali ke halaman lokasi: isi **Waktu hitung aktual** dan **Bukti cakupan mutasi atau konfirmasi tidak ada mutasi**, centang **Lokasi selesai dihitung**, lalu tekan **Simpan lokasi**. (layar `UI-121-pkm-opn-lokasi`, peran tangkap PUSKESMAS, kotak: Tombol Simpan lokasi)
  7. Pada detail, periksa **Perbandingan pada batas bulan**. Selama kotak **Perbandingan sementara** menampilkan hambatan (lokasi belum dikonfirmasi atau akhir hari terakhir bulan belum lewat), tombol penutup belum muncul. (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Peringatan perbandingan sementara)
  8. Bila tidak ada hambatan, tekan **Tutup hasil hitung**. Tombol ini tidak tampil pada layar contoh karena hambatan di atas. (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Tabel perbandingan)
- **Gambar**: `UI-118-pkm-opn-daftar`, `UI-119-pkm-opn-mulai`, `UI-120-pkm-opn-detail`, `UI-121-pkm-opn-lokasi`, `UI-122-pkm-opn-barang`
- **Hasil yang terlihat**: Pesan "Perbandingan Stock Opname disimpan."; status revisi menjadi Direkonsiliasi (tanpa selisih) atau Ditutup dengan selisih; revisi dapat dicetak lewat **Cetak revisi (nomor)** pada **Riwayat penutupan**. Selisih terbuka menahan LPLPO sampai diselesaikan (T-PKM-10).
- **Perhatikan**: Status revisi: Penghitungan, Ditutup dengan selisih, Direkonsiliasi. Setiap penyimpanan lokasi dapat membentuk nomor revisi baru. Revisi yang sudah ditutup hanya dapat diubah lewat tindakan Pembukaan ulang.
- **Jika gagal**:
  - Pesan "Waktu penghitungan aktual diperlukan.": Isi waktu hitung.
  - Pesan "Catat bukti penyesuaian mutasi atau konfirmasi tidak ada mutasi sampai batas bulan.": Isi kolom bukti.
  - Pesan "Jumlah hasil hitung harus bilangan bulat nonnegatif.": Isi angka bulat 0 atau lebih.
  - Pesan "Jurnal berubah. Tinjau perbandingan terbaru sebelum menutup hitungan.": Muat ulang detail dan periksa perbandingan.
  - Pesan "Revisi ini telah ditutup. Ajukan pembukaan ulang untuk mengubah hitungan.": Gunakan T-PKM-10 (Pembukaan ulang).
  - Pesan saat mengajukan LPLPO: "Buat dan rekonsiliasi Stock Opname bulan ini sebelum melanjutkan LPLPO." atau "Selesaikan hitungan dan rekonsiliasi Stock Opname bulan ini.": Selesaikan opname lebih dulu.

#### T-PKM-10 Menindaklanjuti selisih opname Puskesmas

- **Tujuan**: Mengajukan tindakan rekonsiliasi atas selisih terbuka dan meninjaunya.
- **Siapa**: Pengusul: Operator Puskesmas fasilitas sendiri. Peninjau: Petugas Gudang yang ditugaskan untuk fasilitas itu dan berbeda dari pengusul.
- **Sebelum mulai**: Hitungan ditutup dengan selisih terbuka (status Ditutup dengan selisih).
- **Rute (nama URL dan path)**: `puskesmas:opname_case` `/puskesmas/stock-opname/<pk>/selisih/<key>/`; `puskesmas:opname_action` `/puskesmas/stock-opname/<pk>/tindakan/`; `puskesmas:opname_decide` `/puskesmas/stock-opname/<pk>/tindakan/<id>/`; `puskesmas:opname_print` `/puskesmas/stock-opname/<pk>/cetak/<n>/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Perbandingan pada batas bulan**, baris berstatus **Selisih terbuka** punya tautan **Catat bukti**; isi **Bukti atau hasil penyelidikan**. (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Tabel perbandingan)
  2. Pada bagian **Penyelidikan dan keputusan**, tekan **Ajukan tindakan**. Pilih **Tindakan**: **Pengurangan karena hilang atau rusak**, **Koreksi kelebihan penerimaan**, **Pembalikan penyesuaian**, atau **Pembukaan ulang**. Isi **Alasan** dan **Referensi bukti**, lalu **Simpan**. (layar `UI-123-pkm-opn-tindakan`, peran tangkap PUSKESMAS, kotak: Pilihan jenis tindakan)
  3. Peninjau Gudang menekan **Tinjau permintaan**, memeriksa **Pengusul**, **Alasan**, dan **Referensi**, memilih **Keputusan** (**Setujui** atau **Tolak**), mengisi **Alasan penolakan** bila menolak, lalu menekan **Simpan**. (layar `UI-124-pkm-opn-putus`, peran tangkap GUDANG, kotak: Pilihan keputusan)
  4. Cetak revisi dengan **Cetak revisi (nomor)** pada **Riwayat penutupan**. (layar `UI-125-pkm-opn-cetak`, peran tangkap PUSKESMAS, kotak: Tabel perbandingan)
- **Gambar**: `UI-120-pkm-opn-detail`, `UI-123-pkm-opn-tindakan`, `UI-124-pkm-opn-putus`, `UI-125-pkm-opn-cetak`
- **Hasil yang terlihat**: Tindakan yang disetujui diposting ("Jurnal (nomor)"); setelah semua selisih selesai hitungan Direkonsiliasi. Tindakan tanpa keputusan tampil "Menunggu peninjau berwenang".
- **Jika gagal**:
  - Pesan "Pengurangan melebihi kekurangan terhitung pada barang dan batch ini.": Kurangi jumlah.
  - Pesan "Permintaan sudah diputuskan.": Muat ulang.
  - Pesan "Bukti hitung atau jurnal berubah. Ajukan permintaan baru.": Ajukan ulang.
  - Pesan "LPLPO terdampak sudah diajukan. Gunakan alur pengembalian LPLPO terlebih dahulu.": Minta PIC menolak LPLPO.

#### T-PKM-11 Membaca laporan Puskesmas dan Persediaan Puskesmas

- **Tujuan**: Melihat riwayat penerimaan, riwayat pemakaian, rincian dan rekap persediaan, serta Stok Akhir Digital.
- **Siapa**: Operator Puskesmas (skop **Laporan Puskesmas** Lihat bawaan) untuk fasilitas sendiri, dan Admin. Peran lain (Petugas Gudang, Kepala Instalasi, Admin Umum, Auditor) bawaan tidak memiliki skop ini; hanya setelah Admin memberi skop Laporan Puskesmas minimal Lihat dan izin `users.select_puskesmas_report_facility` (memilih fasilitas) serta `users.aggregate_puskesmas_reports` (rekap semua fasilitas). Tanpa itu halaman menampilkan 403.
- **Sebelum mulai**: Baseline saldo awal tersedia; fasilitas tanpa baseline dikecualikan dari perhitungan, bukan dihitung nol.
- **Rute (nama URL dan path)**: `puskesmas:report_penerimaan` `/puskesmas/laporan/penerimaan/`; `puskesmas:report_pemakaian` `/puskesmas/laporan/pemakaian/`; `puskesmas:report_persediaan` `/puskesmas/laporan/persediaan/`; `puskesmas:report_rekap_persediaan` `/puskesmas/laporan/rekap-persediaan/`; `puskesmas:inventory_report` `/puskesmas/persediaan/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Laporan Puskesmas** > **Riwayat Penerimaan**; atur **Tanggal Mulai** dan **Tanggal Akhir**, tekan **Terapkan Filter**. (layar `UI-126-pkm-lap-terima`, peran tangkap PUSKESMAS, kotak: Filter)
  2. Atau **Riwayat Pemakaian** (pilih **Tahun** dan **Bulan**; berisi pemakaian LPLPO yang sudah Didistribusi atau Ditutup). (layar `UI-127-pkm-lap-pakai`, peran tangkap PUSKESMAS, kotak: Tabel laporan)
  3. Atau **Rincian Laporan Persediaan** dengan pilihan **Periode**; tombol **Lihat persediaan dan lapisan**, **Rincian**, dan **Rekap** memilih tampilan. (layar `UI-128-pkm-lap-persediaan`, peran tangkap PUSKESMAS, kotak: Tabel laporan)
  4. Admin (atau staf yang diberi hak agregat) membuka **Rekap Laporan Persediaan** dan dapat memilih **Fasilitas**. (layar `UI-129-pkm-lap-rekap`, peran tangkap ADMIN, kotak: Tabel rekap)
  5. Untuk harga asli per lapisan, buka **Persediaan Puskesmas** dan tekan **Tampilkan**. (layar `UI-130-pkm-persediaan`, peran tangkap PUSKESMAS, kotak: Tabel persediaan)
- **Gambar**: `UI-126-pkm-lap-terima`, `UI-127-pkm-lap-pakai`, `UI-128-pkm-lap-persediaan`, `UI-129-pkm-lap-rekap`, `UI-130-pkm-persediaan`
- **Hasil yang terlihat**: Laporan tampil; setiap laporan punya **Cetak Laporan** dan **Export Excel**; Persediaan Puskesmas punya **Excel** dan **Versi cetak seluruh hasil**. Stok Akhir Digital dihitung dari baseline, penerimaan, pemakaian finalisasi, penarikan kedaluwarsa, dan penyesuaian opname; peringatan **Belum lengkap** muncul bila pemakaian belum difinalisasi.
- **Jika gagal**:
  - Halaman 403: Akun belum memiliki skop Laporan Puskesmas atau hak pilih fasilitas; hubungi Admin.
  - Pesan "Tanggal mulai tidak boleh lebih dari tanggal akhir.": Perbaiki rentang tanggal.

### LPLPO (lplpo)

#### T-LPL-01 Membuat LPLPO bulanan Puskesmas

- **Tujuan**: Membuat dokumen LPLPO untuk periode berikutnya yang wajib dibuat.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri (izin lplpo.add_lplpo; skop LPLPO Operasional).
- **Sebelum mulai**: Pembuatan berurutan dari Januari pada tahun server aktif; pemakaian bulan sebelumnya sudah difinalisasi (T-PKM-05).
- **Rute (nama URL dan path)**: `lplpo:lplpo_my_list` `/lplpo/my/`; `lplpo:lplpo_create` `/lplpo/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **LPLPO** (**LPLPO Saya**), tekan **Buat LPLPO Baru**. (layar `UI-132-lplpo-saya`, peran tangkap PUSKESMAS, kotak: Tombol Buat LPLPO)
  2. Pilih **Bulan**; petunjuk di bawahnya menyebut periode berikutnya yang wajib dibuat. **Tahun** terkunci pada tahun server. (layar `UI-133-lplpo-buat`, peran tangkap PUSKESMAS, kotak: Pilihan bulan)
  3. Isi **Catatan** bila perlu, lalu tekan **Buat LPLPO**. (layar `UI-133-lplpo-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan)
- **Gambar**: `UI-132-lplpo-saya`, `UI-133-lplpo-buat`
- **Hasil yang terlihat**: Pesan "LPLPO (nomor) berhasil dibuat dengan (jumlah) item."; LPLPO Draft dengan barang, saldo awal, penerimaan, dan pemakaian terisi dari jurnal dan pemakaian rinci.
- **Jika gagal**:
  - Pesan "Periode berikutnya yang wajib dibuat adalah (bulan tahun).": Pilih bulan tersebut.
  - Pesan "LPLPO baru hanya dapat dibuat untuk tahun server aktif (tahun).": Pilih tahun yang ditampilkan.
  - Pesan "Semua LPLPO tahun (tahun) untuk (Puskesmas) sudah dibuat.": Tidak ada periode yang dapat dibuat.

#### T-LPL-02 Mengisi LPLPO dan mengajukannya

- **Tujuan**: Melengkapi data LPLPO (langsung atau lewat XLSX) lalu mengajukan ke Instalasi.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri (izin lplpo.change_lplpo).
- **Sebelum mulai**: LPLPO berstatus Draft atau Ditolak ke Puskesmas; pemakaian bulan itu sudah difinalisasi; Stock Opname bulan itu sudah direkonsiliasi bila fasilitas sudah diaktifkan.
- **Rute (nama URL dan path)**: `lplpo:lplpo_edit` `/lplpo/<pk>/edit/`; `lplpo:lplpo_export_xlsx` `/lplpo/<pk>/export-xlsx/`; `lplpo:lplpo_import_xlsx` `/lplpo/<pk>/import-xlsx/`; `lplpo:lplpo_submit` `/lplpo/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka LPLPO Draft lalu tekan **Isi Data**. (layar `UI-135-lplpo-detail-draft`, peran tangkap PUSKESMAS, kotak: Tabel barang)
  2. Untuk isian luring: **Export XLSX**, isi, lalu **Import XLSX**. (layar `UI-134-lplpo-edit`, peran tangkap PUSKESMAS, kotak: Tombol Export XLSX)
  3. Isi kolom yang dapat diubah: **Hari Kosong**, **Stok Gudang** (bila belum terkunci oleh Stock Opname), **Jml Diminta**, dan **Alasan**; kolom Stock Awal, Penerimaan, dan Pemakaian terisi otomatis dan terkunci pada LPLPO berbasis inventaris. (layar `UI-134-lplpo-edit`, peran tangkap PUSKESMAS, kotak: Tabel barang LPLPO)
  4. Tekan **Simpan**. (layar `UI-134-lplpo-edit`, peran tangkap PUSKESMAS, kotak: Tombol Simpan)
  5. Pada detail tekan **Ajukan**. (layar `UI-135-lplpo-detail-draft`, peran tangkap PUSKESMAS, kotak: Tombol Ajukan)
- **Gambar**: `UI-134-lplpo-edit`, `UI-135-lplpo-detail-draft`
- **Hasil yang terlihat**: Pesan "LPLPO (nomor) berhasil diajukan."; status Diajukan; menunggu verifikasi PIC Gudang. Bila ada item berpemakaian 0 muncul peringatan "(jumlah) item memiliki pemakaian 0. Pastikan data sudah benar sebelum diajukan."
- **Perhatikan**: Dokumen yang ditolak PIC tampil sebagai Ditolak ke Puskesmas dan dapat diperbaiki lalu diajukan ulang. Detail Draft juga punya **Hapus** dan **Cetak**.
- **Jika gagal**:
  - Pesan "Data LPLPO belum tersimpan. Periksa kembali kolom yang bermasalah.": Perbaiki kolom bertanda galat.
  - Pesan "Stok fisik gudang berasal dari Stock Opname dan terkunci.": Jangan ubah kolom Stok Gudang.
  - Pesan "Selesaikan hitungan dan rekonsiliasi Stock Opname bulan ini." atau "Buat dan rekonsiliasi Stock Opname bulan ini sebelum melanjutkan LPLPO.": Selesaikan T-PKM-09 dan T-PKM-10.
  - Pesan "Hanya LPLPO berstatus Draft atau Ditolak yang dapat diajukan.": Dokumen sudah diproses.

#### T-LPL-03 Memverifikasi awal LPLPO atau menolak ke Puskesmas

- **Tujuan**: PIC Gudang memeriksa kelengkapan lalu memverifikasi atau mengembalikan LPLPO.
- **Siapa**: Petugas Gudang dengan skop LPLPO minimal Operasional (melihat dan memproses LPLPO Diajukan semua Puskesmas), dan Admin (dapat menolak juga pada tahap Terverifikasi PIC). Admin Umum dan Operator Puskesmas tidak. Izin Django: lplpo.change_lplpo.
- **Sebelum mulai**: LPLPO berstatus Diajukan.
- **Rute (nama URL dan path)**: `lplpo:lplpo_list` `/lplpo/`; `lplpo:lplpo_verify` `/lplpo/<pk>/verify/`; `lplpo:lplpo_reject` `/lplpo/<pk>/reject/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Daftar LPLPO** (**LPLPO Diajukan Puskesmas**), saring **Status**, pilih dokumen. (layar `UI-131-lplpo-daftar`, peran tangkap GUDANG, kotak: Tabel LPLPO)
  2. Periksa isi; tekan **Verifikasi Awal PIC**. (layar `UI-136-lplpo-detail-diajukan`, peran tangkap GUDANG, kotak: Tombol Verifikasi Awal PIC)
  3. Bila tidak sesuai, tekan **Tolak**. (layar `UI-136-lplpo-detail-diajukan`, peran tangkap GUDANG, kotak: Tombol Tolak)
  4. Pada jendela **Tolak LPLPO ke Puskesmas**, isi **Alasan Penolakan** (wajib) lalu tekan **Tolak LPLPO**. (layar `UI-137-lplpo-tolak`, peran tangkap GUDANG, kotak: Tombol Tolak LPLPO)
- **Gambar**: `UI-131-lplpo-daftar`, `UI-136-lplpo-detail-diajukan`, `UI-137-lplpo-tolak`
- **Hasil yang terlihat**: Pesan "LPLPO (nomor) berhasil diverifikasi oleh PIC." dan status Terverifikasi PIC; atau status Ditolak ke Puskesmas dengan alasan.
- **Jika gagal**:
  - Pesan "Alasan penolakan wajib diisi.": Isi alasan.
  - Pesan "Hanya LPLPO berstatus Diajukan yang dapat diverifikasi oleh PIC.": Muat ulang; dokumen sudah diproses.
  - Pesan "Aksi ini hanya tersedia untuk petugas Instalasi Farmasi.": Operator Puskesmas tidak memiliki aksi ini.

#### T-LPL-04 Meninjau, mengisi pemberian, dan membuat distribusi LPLPO

- **Tujuan**: PIC Gudang menetapkan jumlah pemberian per barang sehingga Distribusi Draft terbentuk.
- **Siapa**: Petugas Gudang dengan skop LPLPO minimal Operasional, dan Admin (izin lplpo.change_lplpo).
- **Sebelum mulai**: LPLPO berstatus Terverifikasi PIC (atau Revisi Tinjauan PIC lama).
- **Rute (nama URL dan path)**: `lplpo:lplpo_review` `/lplpo/<pk>/review/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka LPLPO Terverifikasi PIC, tekan **Tinjau & Isi Pemberian**. (layar `UI-138-lplpo-review`, peran tangkap GUDANG, kotak: Tabel barang)
  2. Isi **Pemberian** tiap barang (terisi usulan awal) dan **Alasan Pemberian** bila berbeda dari permintaan; kolom **Stok Tersedia IF** menjadi acuan. (layar `UI-138-lplpo-review`, peran tangkap GUDANG, kotak: Kolom Pemberian)
  3. Tekan **Simpan & Buat Distribusi**. (layar `UI-138-lplpo-review`, peran tangkap GUDANG, kotak: Tombol Simpan & Buat Distribusi)
  4. Detail menampilkan pita **Siap Distribusi** dan tautan **Lihat Distribusi**; lanjutkan di T-DST-02 sampai T-DST-04. (layar `UI-139-lplpo-detail-siap`, peran tangkap GUDANG, kotak: Kolom status)
- **Gambar**: `UI-138-lplpo-review`, `UI-139-lplpo-detail-siap`
- **Hasil yang terlihat**: Pesan "LPLPO (nomor) berhasil ditinjau. Distribusi (nomor) telah dibuat sebagai Draft."; status Siap Distribusi. Setelah distribusi selesai LPLPO otomatis Ditutup.
- **Perhatikan**: Status Ditinjau PIC dan Revisi Tinjauan PIC adalah kompatibilitas dokumen lama; jalur persetujuan Kepala (finalisasi) hanya untuk dokumen lama dan tidak diuraikan.
- **Jika gagal**:
  - Pesan "Hanya LPLPO yang sudah diverifikasi PIC atau dikembalikan Kepala yang dapat ditinjau.": Verifikasi dahulu (T-LPL-03).
  - Pesan "Terjadi kesalahan saat memproses LPLPO: (rincian)": Baca rincian; biasanya stok tersedia tidak mencukupi untuk pemberian.

#### T-LPL-05 Mengadopsi saldo awal terverifikasi ke LPLPO

- **Tujuan**: Mengganti saldo awal manual pada LPLPO Januari lama dengan saldo awal Puskesmas yang sudah terverifikasi; nilai sebelumnya tetap tersimpan sebagai riwayat.
- **Siapa**: Operator Puskesmas untuk fasilitas sendiri atau Admin. Petugas Gudang tidak dapat mengadopsi (hanya peran Operator Puskesmas atau Admin lolos `_check_puskesmas_draft_action_access`). Syarat: izin lplpo.change_lplpo dan skop LPLPO minimal Operasional.
- **Sebelum mulai**: Saldo awal sudah Diposting (T-PKM-06); LPLPO bulan Januari berstatus Draft atau Ditolak ke Puskesmas dan belum berbasis inventaris.
- **Rute (nama URL dan path)**: `puskesmas:opening_adoption` `/puskesmas/lplpo/<pk>/adopsi/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail LPLPO Januari terkait dan tekan **Bandingkan / Adopsi Saldo Awal Terverifikasi** (tombol hanya tampil pada LPLPO Januari yang memenuhi syarat). (tanpa layar tangkap; tombol berada di bagian atas detail LPLPO)
  2. Periksa tabel **Awal LPLPO** dan **Awal terverifikasi** pada **Adopsi Saldo Awal Terverifikasi**. (layar `UI-140-lplpo-adopsi`, peran tangkap PUSKESMAS_DAHLIA, kotak: Tabel perbandingan)
  3. Tekan **Konfirmasi Adopsi**. (layar `UI-140-lplpo-adopsi`, peran tangkap PUSKESMAS_DAHLIA, kotak: Tombol Konfirmasi Adopsi)
- **Gambar**: `UI-140-lplpo-adopsi`
- **Hasil yang terlihat**: Pesan "Saldo awal terverifikasi diadopsi; nilai sebelumnya dipertahankan dalam riwayat."; LPLPO menjadi berbasis inventaris dan Stock Awal mengikuti saldo awal terverifikasi.
- **Jika gagal**:
  - Pesan "LPLPO yang sudah ada dalam periode aktivasi harus terikat ke jurnal inventaris.": Hubungi administrator.
  - Halaman 403 bagi Petugas Gudang: Gunakan akun Operator Puskesmas.

#### T-LPL-06 Mencetak LPLPO

- **Tujuan**: Mencetak LPLPO atau rekap LPLPO.
- **Siapa**: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, dan Operator Puskesmas; syarat modul LPLPO minimal Lihat; izin Django: lplpo.view_lplpo. Operator hanya dokumen fasilitas sendiri; Petugas Gudang hanya LPLPO yang sudah Diajukan atau lebih lanjut.
- **Sebelum mulai**: LPLPO dapat dilihat oleh akun.
- **Rute (nama URL dan path)**: `lplpo:lplpo_print` `/lplpo/<pk>/print/`; `lplpo:lplpo_print_report` `/lplpo/print-report/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail LPLPO lalu tekan **Cetak** (daftar LPLPO punya **Cetak Laporan** untuk rekap). (layar `UI-141-lplpo-cetak`, peran tangkap PUSKESMAS, kotak: Tabel barang)
  2. Pada halaman cetak, tekan **Cetak Halaman Ini**.
- **Gambar**: `UI-141-lplpo-cetak`
- **Hasil yang terlihat**: Halaman cetak "Laporan Pemakaian dan Lembar Permintaan Obat (LPLPO)" dengan blok tanda tangan Kepala UPTD Instalasi Farmasi, Kepala Puskesmas, dan Petugas Farmasi.
- **Jika gagal**: Halaman 403 bila dokumen bukan milik fasilitas akun atau belum Diajukan (untuk Petugas Gudang).

### Laporan (reports)

#### T-RPT-01 Membaca laporan persediaan (rincian dan rekap)

- **Tujuan**: Melihat posisi persediaan menurut filter periode, lokasi, dan sumber dana.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `reports:index` `/reports/`; `reports:rekap` `/reports/rekap/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Laporan** > **Persediaan (Rincian)**. Filter periode berisi **Tanggal Mulai**, **Tanggal Akhir**, **Sumber Dana**, **Kategori**, dan **Filter Lanjutan** (pencarian dan lokasi). (layar `UI-087-lap-indeks`, peran tangkap AUDITOR, kotak: Filter periode)
  2. Tekan **Terapkan Filter**, atur **Tampilan** (Mutasi Stok, Audit Batch, Semua Kolom) dan **Urutkan**, lalu baca tabel (No, Nama Barang, Identitas Persediaan, Harga Satuan, Stok Awal, Diterima, Transfer Masuk, Didistribusi, Transfer Keluar, ED/Rusak, Stok Akhir). **Cetak Laporan** membuka halaman cetak; **Ekspor Excel** menawarkan **Format Laporan** dan **Data Analisis**. (layar `UI-087-lap-indeks`, peran tangkap AUDITOR, kotak: Tabel laporan)
  3. Buka **Persediaan (Rekap)** untuk ringkasan per sumber dana dan kategori (Saldo Awal, Nilai Terima, Nilai Distribusi, Nilai ED/Rusak, Saldo Akhir); tersedia **Cetak Laporan** dan **Export Excel**. (layar `UI-088-lap-rekap`, peran tangkap AUDITOR, kotak: Tabel rekap)
- **Gambar**: `UI-087-lap-indeks`, `UI-088-lap-rekap`
- **Hasil yang terlihat**: Laporan tampil (pembaruan hasil bisa lewat HTMX tanpa muat ulang).
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin ...": Jabatan tanpa akses Laporan.

#### T-RPT-02 Membaca laporan penerimaan hibah, pengadaan, kadaluarsa, dan pengeluaran

- **Tujuan**: Memeriksa laporan transaksi per jenis.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `reports:penerimaan_hibah` `/reports/penerimaan-hibah/`; `reports:pengadaan` `/reports/pengadaan/`; `reports:kadaluarsa` `/reports/kadaluarsa/`; `reports:pengeluaran` `/reports/pengeluaran/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pilih laporan dari menu **Laporan**; atur periode. (layar `UI-090-lap-hibah`, peran tangkap AUDITOR, kotak: Filter periode)
  2. Baca tabel dan unduh bila tersedia. Setiap laporan memiliki tombol **Terapkan Filter**, **Reset**, **Cetak Laporan**, dan **Export Excel**; laporan Pengeluaran menambah saringan **Fasilitas** dan tab **Semua Distribusi**, **Permintaan Khusus**, **Asal Alokasi**, **LPLPO**. (layar `UI-093-lap-pengeluaran`, peran tangkap AUDITOR, kotak: Tabel laporan)
- **Gambar**: `UI-090-lap-hibah`, `UI-093-lap-pengeluaran`, `UI-091-lap-pengadaan`, `UI-092-lap-kadaluarsa`
- **Hasil yang terlihat**: Laporan tampil.
- **Jika gagal**: Tidak ada pesan galat khusus; bila tidak ada data, tabel kosong (rekap: "Tidak ada data untuk periode ini.").

#### T-RPT-03 Memeriksa Riwayat Penomoran dokumen

- **Tujuan**: Melihat nomor resmi yang pernah terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `reports:numbering_history` `/reports/riwayat-penomoran/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Riwayat Penomoran**; saring **Jenis Dokumen** dan **Tahun**, lalu tekan **Terapkan Filter**. **Cetak** dan **Export Excel** tersedia. (layar `UI-089-lap-penomoran`, peran tangkap ADMIN, kotak: Filter jenis)
  2. Baca kolom No. Dokumen, Rule, Status Nomor (Diterbitkan atau Dibatalkan), Status Workflow, Tanggal Bisnis, Urutan, Diterbitkan, dan Dibatalkan (dengan alasan); **Buka** membuka dokumennya. (layar `UI-089-lap-penomoran`, peran tangkap ADMIN, kotak: Tabel riwayat)
- **Gambar**: `UI-089-lap-penomoran`
- **Hasil yang terlihat**: Riwayat nomor tampil; nomor tidak pernah dipakai ulang termasuk setelah dibatalkan (VOID).
- **Jika gagal**: Bila tidak ada data, tampil "Tidak ada riwayat penomoran untuk filter yang dipilih."

### IMS Mobile (mobile)

#### T-MOB-01 Memeriksa stok lewat IMS Mobile

- **Tujuan**: Mencari stok dan kartu stok dari ponsel.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Ponsel terhubung internet; sudah masuk; Tombol **Pasang** untuk menambah ke layar utama (opsional; spanduk hijau "Pasang IMS Mobile" dapat ditutup, dan tombol Pasang hanya tampil bila peramban menawarkannya)
- **Rute (nama URL dan path)**: `mobile:home` `/mobile/`; `mobile:stock_list` `/mobile/stocks/`; `mobile:stock_card` `/mobile/stocks/<item_id>/card/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **IMS Mobile** (tombol **Mobile** di bilah atas versi desktop). Daftar **Stok Barang** tampil. (layar `UI-094-mob-stok`, peran tangkap GUDANG, kotak: Kolom Cari stok)
  2. Ketuk **Filter detail** untuk memilih lokasi, dana, dan tipe; chip **Expired** dan **Aman** menyaring cepat. (layar `UI-094-mob-stok`, peran tangkap GUDANG, kotak: Tombol Filter detail)
  3. Ketuk barang untuk membuka kartu stok per batch. (layar `UI-095-mob-kartu`, peran tangkap GUDANG, kotak: Ringkasan Tersedia)
- **Gambar**: `UI-094-mob-stok`, `UI-095-mob-kartu`
- **Hasil yang terlihat**: Stok dan batch tampil (Fisik, Reserved, Tersedia).
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki akses ke IMS Mobile.": Jabatan tanpa Lihat Stok maupun wewenang persetujuan.

#### T-MOB-02 Menyetujui distribusi atau verifikasi kedaluwarsa lewat ponsel

- **Tujuan**: Kepala atau Plh. memutuskan dokumen dari ponsel.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Wewenang yang sama dengan versi desktop (Admin/Kepala skop Persetujuan atau Plh.). Alokasi anak tidak tampil di mobile.
- **Sebelum mulai**: Dokumen distribusi Diajukan atau dokumen kedaluwarsa Diajukan
- **Rute (nama URL dan path)**: `mobile:approval_inbox` `/mobile/approvals/`; `mobile:distribution_approve` `/mobile/approvals/distributions/<pk>/approve/`; `mobile:expired_approve` `/mobile/approvals/expired/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka tab **Persetujuan**; baca jumlah dokumen menunggu. (layar `UI-096-mob-setuju-inbox`, peran tangkap KEPALA, kotak: Jumlah menunggu)
  2. Ketuk **Tinjau distribusi**. (layar `UI-096-mob-setuju-inbox`, peran tangkap KEPALA, kotak: Tombol Tinjau distribusi)
  3. Periksa barang lalu ketuk **Setujui** (atau **Kembalikan**) dan konfirmasi. (layar `UI-097-mob-setuju-detail`, peran tangkap KEPALA, kotak: Tombol Setujui)
  4. Untuk kedaluwarsa, ketuk **Verifikasi & Keluarkan dari Stok**; stok langsung berkurang. (layar `UI-098-mob-exp-detail`, peran tangkap KEPALA, kotak: Tombol Verifikasi & Keluarkan dari Stok)
- **Gambar**: `UI-096-mob-setuju-inbox`, `UI-097-mob-setuju-detail`, `UI-098-mob-exp-detail`
- **Hasil yang terlihat**: Distribusi: stok dicadangkan. Kedaluwarsa: stok dikurangi dan tidak dapat dikembalikan ke Draft.
- **Perhatikan**: Pesan konfirmasi di layar: 'Setujui distribusi ini dan reservasi stok yang dipilih?' dan 'Verifikasi dokumen ini? Stok akan langsung dikurangi dan transaksi OUT dibuat.'
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki akses ke IMS Mobile.": Tidak berwenang.

## 5. Kumpulan FAQ (kandidat)

- **Mengapa menu yang saya butuhkan tidak tampil?** Menu mengikuti jabatan dan akses modul Anda (bagian 2). Minta Admin memeriksa Akses Modul pada akun Anda.
- **Saya lupa kata sandi.** Tidak ada pemulihan mandiri. Hubungi Admin untuk Reset Password (T-USR-02); setelah itu ubah kata sandi (T-GEN-02).
- **Apa beda Draft dan dokumen bernomor?** Draft belum memiliki nomor resmi dan tidak menggerakkan stok. Nomor terbit pada titik tertentu (mis. saat Ajukan atau saat posting) dan tidak dipakai ulang, bahkan setelah dibatalkan.
- **Mengapa stok tidak berkurang setelah Kepala menyetujui distribusi?** Persetujuan hanya mencadangkan stok (reserved). Stok fisik berkurang saat petugas menekan Distribusikan (T-DST-04).
- **Bisakah saya menghapus catatan stok yang salah?** Tidak. Catatan transaksi stok hanya bertambah. Koreksi dilakukan lewat pembalikan atau alur resmi (T-RCV-02).
- **Mengapa stok tersedia lebih kecil dari stok fisik?** Tersedia = Fisik dikurangi Reserved (dicadangkan oleh distribusi terverifikasi).
- **Siapa yang boleh menyetujui bila Kepala tidak ada?** Plh. Kepala Instalasi yang ditugaskan lewat Delegasi Wewenang untuk modul bersangkutan (T-USR-04).
- **Mengapa LPLPO tidak bisa diajukan?** Pemakaian bulan belum difinalisasi, atau Stock Opname Puskesmas bulan itu belum direkonsiliasi (T-PKM-05, T-PKM-09).
- **Mengapa tombol Finalisasi pemakaian ditolak?** Syarat: saldo awal terverifikasi, hari terakhir bulan, dan cakupan kedaluwarsa lengkap (T-PKM-05).
- **Apakah menyelesaikan Stock Opname gudang mengubah stok?** Tidak. Opname IFK mencatat hitungan dan selisih tetapi tidak menyesuaikan stok otomatis (T-OPN-03).
- **Berapa lama saya bisa tidak aktif sebelum keluar sendiri?** Sesi 1 jam sejak aktivitas terakhir (T-GEN-01).
- **Bagaimana memakai aplikasi di ponsel?** Gunakan IMS Mobile (T-MOB-01, T-MOB-02); tombol Pasang menambahkannya ke layar utama.
- **Saya lupa kata sandi.** Halaman masuk menyebut 'Hubungi administrator'. Tidak ada tautan reset mandiri; administrator memakai fitur Reset Password (T-USR-02).
- **Mengapa saya tidak melihat menu Manajemen Pengguna?** Hanya jabatan dengan akses Manajemen User (Admin; Kepala hanya melihat) yang melihat menu itu.
- **Apa bedanya Plh. dan Plt.?** Di aplikasi ini sebutannya Plh. Kepala Instalasi (Pelaksana Harian). Dokumen memakai istilah aplikasi.

## 6. Kandidat Pemecahan Masalah (gejala, penyebab, solusi)

| Gejala di layar | Penyebab | Solusi | Bab |
|---|---|---|---|
| Invalid username or password. Periksa kembali kredensial Anda lalu coba lagi. | Lihat bab | Nama pengguna atau kata sandi salah. Periksa huruf besar-kecil; pesan ini tampil dalam bahasa Inggris [cek]. | T-GEN-01 |
| Akun Terkunci Sementara - "Account locked, try again in N minutes." (berbahasa Inggris) / "Akses sementara dihentikan" | Lihat bab | Lima kali gagal masuk mengunci akun selama 30 menit (AXES_FAILURE_LIMIT=5, AXES_COOLOFF_TIME=0,5 jam). Tunggu atau hubungi administrator. | T-GEN-01 |
| Halaman 429 (terlalu banyak permintaan) | Lihat bab | Batas percobaan masuk 10 per menit (LOGIN_RATE_LIMIT). Tunggu satu menit. | T-GEN-01 |
| Sesi berakhir sendiri | Lihat bab | Sesi berlaku 1 jam sejak aktivitas terakhir dan berakhir saat peramban ditutup (SESSION_COOKIE_AGE=3600). | T-GEN-01 |
| Password harus mengandung setidaknya satu huruf besar (A-Z) / huruf kecil (a-z) / angka (0-9) / karakter spesial | Lihat bab | Kata sandi baru kurang memenuhi aturan (StrongPasswordValidator). | T-GEN-02 |
| Kata sandi terlalu umum / hanya angka / mirip data akun / kurang dari 10 karakter | Lihat bab | Aturan bawaan Django (CommonPassword, Numeric, UserAttributeSimilarity, MinimumLength=10). | T-GEN-02 |
| Halaman 429 | Lihat bab | Pengubahan kata sandi dibatasi (PASSWORD_CHANGE_RATE_LIMIT); tunggu lalu ulangi. | T-GEN-02 |
| Anda tidak memiliki izin untuk mengakses dashboard inventaris. | Lihat bab | Jabatan tidak punya akses modul yang diperlukan Dashboard (403). | T-GEN-03 |
| Akun Anda belum terhubung ke fasilitas puskesmas. | Lihat bab | Operator Puskesmas belum dikaitkan ke fasilitas; hubungi administrator (T-USR-02). | T-GEN-03 |
| Logo harus berupa file gambar, bukan URL. | Lihat bab | Unggah berkas gambar, jangan tempel alamat web. | T-SET-01 |
| Anda tidak memiliki level akses modul yang diperlukan / izin | Lihat bab | Akun bukan Admin atau Kepala (403). | T-SET-01 |
| Galat validasi templat (mis. token tidak dikenal atau tidak memuat {seq}) | Lihat bab | Perbaiki templat sesuai pratinjau [cek: pesan galat templat belum dibaca]. | T-SET-02 |
| Nomor tidak bisa diubah manual pada dokumen | Lihat bab | Hitungan urutan internal; pengguna tidak mengisi nomor (core/AGENTS.md). | T-SET-02 |
| Username sudah digunakan. / Email sudah digunakan. | Lihat bab | Gunakan nama atau email lain. | T-USR-01 |
| Fasilitas wajib dipilih untuk Operator Puskesmas. / Fasilitas harus berjenis Puskesmas. | Lihat bab | Pilih fasilitas berjenis Puskesmas. | T-USR-01 |
| Role Admin hanya dapat dibuat melalui CLI server. | Lihat bab | Jabatan Admin tidak dibuat lewat formulir. | T-USR-01 |
| Konfirmasi password tidak sama. | Lihat bab | Ketik ulang kedua kolom password. | T-USR-01 |
| Anda tidak dapat menonaktifkan akun Anda sendiri. / Anda tidak dapat menghapus akun Anda sendiri. | Lihat bab | Gunakan akun admin lain. | T-USR-02 |
| User aktif tidak dapat dihapus. Nonaktifkan terlebih dahulu. | Lihat bab | Nonaktifkan akun, lalu hapus. | T-USR-02 |
| User ... tidak dapat dihapus karena masih memiliki data terkait di sistem | Lihat bab | Akun sudah pernah dipakai; nonaktifkan saja. | T-USR-02 |
| Akun admin hanya dapat dikelola oleh superuser. | Lihat bab | Hanya superuser yang dapat mengubah akun Admin. | T-USR-02 |
| Password baru harus diisi. / Konfirmasi password tidak sama. | Lihat bab | Lengkapi kedua kolom. | T-USR-02 |
| Header CSV harus tepat: ... | Lihat bab | Pakai templat; jangan ubah nama atau urutan kolom. | T-USR-03 |
| Maksimal 25 pengguna per file. / File CSV melebihi 1 MiB. | Lihat bab | Pecah berkas. | T-USR-03 |
| Username atau email duplikat dalam CSV. | Lihat bab | Hapus baris ganda. | T-USR-03 |
| Pratinjau kedaluwarsa. Unggah kembali CSV. | Lihat bab | Pratinjau lebih dari 15 menit; unggah ulang. | T-USR-03 |
| facility_code: Kode Puskesmas aktif tidak ditemukan. / Jabatan ini tidak boleh memiliki fasilitas. | Lihat bab | Isi kode Puskesmas aktif hanya untuk jabatan yang memerlukannya. | T-USR-03 |
| Pelaksana Harian harus merupakan Admin Umum atau Petugas Gudang yang masih aktif. | Lihat bab | Pilih pengguna dengan jabatan yang sesuai. | T-USR-04 |
| ... tidak memiliki akses Lihat pada salah satu modul yang dipilih. | Lihat bab | Beri akses modul terlebih dahulu (T-USR-02). | T-USR-04 |
| Periode bertumpang tindih dengan delegasi pada modul: ... | Lihat bab | Satu modul hanya boleh punya satu delegasi aktif atau terjadwal pada satu waktu. | T-USR-04 |
| Waktu berakhir wajib diisi untuk durasi tertentu. / Waktu berakhir harus setelah waktu mulai. | Lihat bab | Lengkapi tanggal. | T-USR-04 |
| Pelaksana Harian harus terhubung ke fasilitas Puskesmas aktif untuk delegasi Puskesmas/LPLPO. | Lihat bab | Kaitkan fasilitas pada akun pelaksana. | T-USR-04 |
| Hanya Kepala Instalasi atau Admin yang dapat mengelola delegasi wewenang. | Lihat bab | Akun Anda tidak berhak (403). | T-USR-04 |
| Delegasi ini sudah dicabut sebelumnya. | Lihat bab | Tidak perlu tindakan. | T-USR-05 |
| Delegasi ini sudah berakhir dan tidak dapat dicabut. | Lihat bab | Delegasi berakhir sendiri pada waktunya. | T-USR-05 |
| Anda tidak memiliki izin untuk mengakses halaman ini. | Lihat bab | Jabatan Anda tidak punya akses Lihat Master Barang (misal Operator Puskesmas). | T-ITM-01 |
| Kolom wajib kosong atau nilai tidak valid (galat di bawah kolom) | Lihat bab | Lengkapi kolom bertanda wajib. | T-ITM-02 |
| Kode atau nama barang sudah ada | Lihat bab | Cek duplikasi sebelum menyimpan [cek: pesan tepat belum diinventarisasi]. | T-ITM-02 |
| Barang tidak dapat dihapus karena masih dipakai (bila ada) | Lihat bab | Nonaktifkan saja [cek: perilaku item_delete dengan stok berjalan belum dibaca] | T-ITM-03 |
| Anda tidak memiliki izin untuk mengakses halaman ini. | Lihat bab | Jabatan tanpa akses Lihat Stok. | T-STK-01 |
| Barang tidak ditemukan | Lihat bab | Pilih barang dari daftar. | T-STK-02 |
| Stok tidak mencukupi / lapisan tidak ditemukan (pesan dari transfer_complete) | Lihat bab | Kurangi jumlah atau periksa stok tersedia (T-STK-01). | T-STK-04 |
| Lokasi asal dan tujuan sama | Lihat bab | Pilih lokasi berbeda [cek: pesan tepat]. | T-STK-04 |
| document_number/effective_date tidak konsisten dalam satu dokumen | Lihat bab | Satu dokumen satu tanggal efektif (panduan kolom di halaman). | T-STK-06 |
| Tipe penerimaan wajib dipilih. / Supplier wajib diisi untuk tipe penerimaan ini. | Tipe belum dipilih, atau tipe yang mewajibkan supplier dipilih tanpa Supplier. | Pilih tipe penerimaan; untuk tipe seperti Pengadaan pilih juga Supplier. | T-RCV-01 |
| Tanggal kedaluwarsa wajib diisi untuk barang ini. | Barang bertanda 'Memerlukan tanggal kedaluwarsa' di Master Barang. | Isi Tanggal Kedaluwarsa pada baris yang ditandai. | T-RCV-01 |
| Jumlah harus lebih dari 0. / Harga satuan tidak boleh negatif. / Kuantitas wajib diisi. | Angka pada baris item tidak valid. | Perbaiki angka pada baris yang ditandai. | T-RCV-01 |
| Hanya penerimaan terverifikasi yang dapat dikoreksi. / ... dibatalkan. | Penerimaan sudah dibatalkan atau belum terverifikasi. | Periksa status pada halaman detail. | T-RCV-02 |
| Stok <barang> batch <batch> tidak cukup untuk dikoreksi karena sudah dipakai atau direservasi. | Barang dari penerimaan itu sudah keluar atau dicadangkan. | Koreksi atau pembatalan tidak dapat dilakukan sebelum pemakaian itu dibatalkan. | T-RCV-02 |
| File CSV melebihi 2 MiB. / File CSV harus menggunakan encoding UTF-8. / Gunakan judul kolom dari template: ... | Berkas tidak sesuai templat. | Unduh templat terbaru, isi, dan simpan sebagai CSV UTF-8 (maksimal 2 MiB). | T-RCV-03 |
| Pratinjau kedaluwarsa. Unggah kembali CSV. / Pratinjau tidak tersedia atau sudah digunakan. | Pratinjau hanya berlaku 15 menit dan hanya dapat dikonfirmasi sekali. | Ulangi dari Validasi dan Pratinjau. | T-RCV-03 |
| Anda tidak memiliki izin untuk mengimpor transaksi stok. | Akun bukan superuser atau Kepala (skop Persetujuan Penerimaan). | Minta Kepala Instalasi mengimpor. | T-RCV-03 |
| Jumlah melebihi sisa pesanan. / Jumlah penerimaan untuk <barang> melebihi sisa pesanan. | Kuantitas Diterima lebih besar dari Sisa Rencana. | Isi tidak lebih dari kolom Sisa Rencana. | T-RCV-04 |
| Lokasi wajib dipilih. / Batch/Lot wajib diisi. / Harga satuan wajib diisi. | Baris yang diterima belum lengkap. | Lengkapi kolom pada baris berjumlah lebih dari 0. | T-RCV-04 |
| Rencana penerimaan dari SPJ harus ditutup melalui amandemen pengadaan. | Rencana dari SPJ tidak memiliki tombol Tutup Sisa. | Buat Amandemen SPJ (T-SPJ-03). | T-RCV-05 |
| Alasan pembatalan wajib diisi. / Masih ada item bersisa yang belum dibatalkan. Tandai item tersebut untuk menutup rencana. | Penutupan sisa rencana lama (tanpa SPJ) belum lengkap. | Centang baris yang bersisa dan isi alasannya. | T-RCV-05 |
| Tambahkan minimal 1 baris kontrak sebelum diajukan. | SPJ Draft tanpa baris. | Tambahkan baris barang, lalu Ajukan. | T-SPJ-01 |
| Hanya Kepala Instalasi, Admin, atau Plh. yang berwenang dapat menyetujui SPJ. | Akun tanpa wewenang persetujuan SPJ. | Gunakan akun Kepala, Admin, atau Plh. | T-SPJ-02 |
| SPJ yang sudah memiliki realisasi penerimaan tidak dapat dibatalkan. Gunakan amandemen atau penutupan kontrak. | Sudah ada barang yang diterima dari SPJ itu. | Pakai Buat Amandemen atau Tutup Kontrak. | T-SPJ-03 |
| Rencana penerimaan masih memiliki sisa aktif. Tutup sisa atau selesaikan penerimaan terlebih dahulu. | Tutup Kontrak ditekan saat rencana masih bersisa. | Selesaikan penerimaan atau kurangi sisa lewat amandemen. | T-SPJ-03 |
| Jumlah disetujui melebihi stok batch yang tersedia. | Jumlah melebihi stok tersedia (fisik dikurangi reserved). | Kurangi jumlah atau pilih batch lain. | T-DST-01 |
| Pilih minimal 1 staf terlibat sebelum mengajukan distribusi. / Tambahkan minimal 1 item sebelum mengajukan distribusi. | Dokumen belum lengkap saat diajukan. | Lengkapi petugas atau item lewat Ubah. | T-DST-02 |
| Hanya distribusi berstatus Disiapkan yang dapat diajukan. (dan pesan 'Hanya distribusi ... yang dapat ...' lain) | Status dokumen sudah berubah. | Muat ulang halaman; ikuti alur status. | T-DST-02 |
| Stok tidak cukup untuk <barang>. Tersedia X, disetujui Y. | Stok tersedia tidak mencukupi saat persetujuan. | Minta petugas mengubah jumlah atau batch (Kembalikan ke Petugas). | T-DST-03 |
| Hanya Kepala Instalasi atau Admin yang dapat menyetujui distribusi. | Akun tanpa wewenang persetujuan. | Gunakan akun berwenang. | T-DST-03 |
| Stok fisik tidak cukup untuk <barang>. Tersedia X, disetujui Y. | Stok fisik kurang saat Distribusikan. | Periksa stok; koordinasikan dengan Kepala. | T-DST-04 |
| Distribusi yang sudah didistribusikan tidak dapat dikembalikan ke Draft. | Dokumen sudah Terdistribusi. | Koreksi lewat alur resmi lain. | T-DST-05 |
| Hanya distribusi berstatus Draft atau Ditolak yang dapat dihapus. | Dokumen sudah diajukan atau disetujui. | Kembalikan ke Draft terlebih dahulu. | T-DST-05 |
| File CSV melebihi 2 MiB. / Gunakan judul kolom dari template: ... / Stok tidak cukup ... | CSV distribusi tidak sesuai templat atau stok kurang. | Perbaiki CSV dan ulangi. | T-DST-06 |
| Alasan penolakan wajib diisi. | Dialog Kembalikan LPLPO ke Puskesmas dikirim tanpa alasan. | Isi Alasan Penolakan. | T-DST-07 |
| Item <barang>: total alokasi (N) melebihi stok tersedia (M). | Total pada matriks melebihi stok batch; kolom Total merah. | Kurangi jumlah. | T-ALK-01 |
| Judul alokasi wajib diisi. / Pilih minimal 1 fasilitas pada Step 1 dan minimal 1 item dengan batch pada Step 2 sebelum lanjut ke Step 3. | Langkah wizard belum lengkap. | Isi judul, pilih fasilitas dan batch. | T-ALK-01 |
| Anda tidak memiliki wewenang persetujuan alokasi. | Akun tanpa wewenang persetujuan. | Gunakan akun Kepala, Admin, atau Plh. | T-ALK-02 |
| Alasan penolakan wajib diisi. (dialog Tolak Alokasi) | Alasan kosong. | Isi Alasan Penolakan. | T-ALK-02 |
| Stok fisik tidak cukup untuk <barang>. Tersedia X, dibutuhkan Y. | Stok kurang saat Konfirmasi Kirim. | Periksa stok; koordinasikan dengan Kepala. | T-ALK-03 |
| Stok tidak cukup untuk <barang>. Tersedia X, diminta Y. | Jumlah recall melebihi stok. | Periksa stok atau ubah jumlah. | T-RCL-01 |
| Anda tidak memiliki wewenang verifikasi recall. / ... level akses modul yang diperlukan | Akun tanpa skop Persetujuan Recall. | Gunakan akun Admin atau Kepala, atau Plh. | T-RCL-02 |
| Jumlah melebihi stok yang masih bisa diproses. Sisa tersedia X setelah dikurangi dokumen kedaluwarsa yang masih diajukan sebanyak Y. | Sebagian stok sudah ada pada dokumen kedaluwarsa lain. | Kurangi jumlah. | T-EXP-02 |
| Dokumen yang sudah memotong stok tidak dapat dikembalikan ke Draft. | Dokumen sudah diverifikasi. | Koreksi lewat alur resmi. | T-EXP-03 |
| Filter laporan audit kedaluwarsa tidak valid. | Alamat laporan dibuka tanpa filter dari dialog. | Buka lewat tombol Generate Expired Audit Report. | T-EXP-04 |
| Tanggal mulai tidak boleh lebih besar dari tanggal selesai. | Periode Stock Opname terbalik. | Perbaiki tanggal. | T-OPN-01 |
| Jumlah aktual harus berupa angka yang valid. / Jumlah aktual tidak boleh kurang dari 0. | Isian Stok Fisik tidak valid. | Perbaiki angka pada baris ditandai. | T-OPN-02 |
| Stock Opname dengan selisih hanya dapat diselesaikan oleh approver. | Ada selisih; akun tanpa skop Persetujuan. | Minta Kepala atau Plh. menyelesaikan. | T-OPN-03 |
| Stock Opname belum dapat diselesaikan karena belum ada item yang dihitung. / ... masih ada item yang belum dihitung. | Masih ada baris tanpa Stok Fisik. | Lengkapi lewat Input Hitung. | T-OPN-03 |
| Anda tidak memiliki izin ... | Lihat bab | Jabatan tanpa akses Laporan. | T-RPT-01 |
| Anda tidak memiliki akses ke IMS Mobile. | Lihat bab | Jabatan tanpa Lihat Stok maupun wewenang persetujuan. | T-MOB-01 |
| Anda tidak memiliki akses ke IMS Mobile. | Lihat bab | Tidak berwenang. | T-MOB-02 |
| Nama duplikat atau fasilitas belum terhubung | Lihat bab | Hubungi administrator. | T-PKM-01 |
| Permintaan kosong atau jumlah tidak valid | Lihat bab | Isi sedikitnya satu baris. | T-PKM-02 |
| Hanya pemegang wewenang persetujuan modul Permintaan Puskesmas | Lihat bab | Gunakan akun Kepala/Plh. | T-PKM-03 |
| Jumlah melebihi kiriman/ checklist kosong | Lihat bab | Muat ulang checklist. | T-PKM-04 |
| Saldo awal belum terverifikasi | Lihat bab | Selesaikan T-PKM-06. | T-PKM-05 |
| Belum hari terakhir bulan / cakupan kedaluwarsa belum lengkap | Lihat bab | Tunggu atau lengkapi T-PKM-07. | T-PKM-05 |
| Penyusun dan peninjau sama | Lihat bab | Gunakan akun lain. | T-PKM-06 |
| Pratinjau kedaluwarsa | Lihat bab | Unggah ulang (24 jam). | T-PKM-06 |
| Puskesmas sudah punya saldo awal | Lihat bab | Gunakan alur adopsi/koreksi [cek]. | T-PKM-06 |
| Tanggal penarikan harus tanggal aktual, tidak boleh di masa depan. | Lihat bab | Gunakan tanggal hari ini atau lampau. | T-PKM-07 |
| Tanggal penarikan belum tercakup saldo awal terverifikasi. | Lihat bab | Selesaikan T-PKM-06. | T-PKM-07 |
| LPLPO terdampak sudah diajukan; kembalikan melalui alur berwenang dahulu. | Lihat bab | Minta PIC menolak LPLPO. | T-PKM-07 |
| Jumlah penarikan melebihi saldo jurnal lapisan. | Lihat bab | Kurangi jumlah. | T-PKM-07 |
| Fasilitas belum terhubung | Lihat bab | Hubungi administrator. | T-PKM-08 |
| Waktu penghitungan aktual diperlukan. | Lihat bab | Isi waktu hitung. | T-PKM-09 |
| Jurnal berubah. Tinjau perbandingan terbaru sebelum menutup hitungan. | Lihat bab | Muat ulang perbandingan. | T-PKM-09 |
| Selisih terbuka hanya dapat ditutup oleh peninjau Gudang yang ditugaskan. | Lihat bab | Minta peninjau Gudang. | T-PKM-09 |
| Buat dan rekonsiliasi Stock Opname bulan ini sebelum melanjutkan LPLPO. | Lihat bab | Selesaikan opname sebelum LPLPO. | T-PKM-09 |
| Pengurangan melebihi kekurangan terhitung pada barang dan batch ini. | Lihat bab | Kurangi jumlah. | T-PKM-10 |
| Permintaan sudah diputuskan. | Lihat bab | Muat ulang. | T-PKM-10 |
| Bukti hitung atau jurnal berubah. Ajukan permintaan baru. | Lihat bab | Ajukan ulang. | T-PKM-10 |
| Anda tidak memiliki izin ... | Lihat bab | Tidak punya skop Laporan Puskesmas. | T-PKM-11 |
| Bulan harus berurutan dari Januari / bulan sebelumnya belum diajukan | Lihat bab | Buat bulan yang tertinggal dahulu [cek: pesan tepat]. | T-LPL-01 |
| Pemakaian bulan belum difinalisasi | Lihat bab | Selesaikan T-PKM-05. | T-LPL-02 |
| Stock Opname bulan ini belum direkonsiliasi | Lihat bab | Selesaikan T-PKM-09/10. | T-LPL-02 |
| Alasan penolakan wajib diisi | Lihat bab | Isi alasan. | T-LPL-03 |
| Pemberian melebihi stok tersedia | Lihat bab | Sesuaikan. | T-LPL-04 |
| LPLPO yang sudah ada dalam periode aktivasi harus terikat ke jurnal inventaris. | Lihat bab | Hubungi administrator. | T-LPL-05 |

## 7. Glosarium (untuk pembaca awam)

- **IFK / Instalasi Farmasi**: Unit gudang dan pengelola logistik yang menerima, menyimpan, dan mendistribusikan barang ke Puskesmas.
- **Puskesmas**: Fasilitas pelayanan kesehatan tingkat pertama penerima barang dari Instalasi.
- **Pustu (Puskesmas Pembantu) dan Poli**: Subunit Puskesmas yang pemakaiannya dicatat terpisah (menu Poli/Pustu Puskesmas).
- **LPLPO**: Laporan pemakaian dan lembar permintaan barang bulanan dari Puskesmas. Singkatan aplikasi; kepanjangan resmi dikonfirmasi pemilik [cek].
- **SBBK**: Surat Bukti Barang Keluar, dicetak setelah barang didistribusikan.
- **SPJ / Pengadaan**: Dokumen pengadaan (kontrak) yang setelah disetujui membentuk rencana penerimaan.
- **Amandemen**: Perubahan resmi atas SPJ yang sudah disetujui.
- **Sumber Dana**: Asal dana barang (mis. anggaran atau hibah); setiap lapisan stok membawa sumber dananya.
- **Batch/Lot**: Nomor kelompok produksi barang.
- **Kedaluwarsa (ED)**: Tanggal batas pakai barang.
- **FEFO**: First Expired, First Out: barang yang lebih cepat kedaluwarsa dikeluarkan lebih dulu; tanpa tanggal kedaluwarsa paling akhir.
- **Stok Fisik, Reserved, Tersedia**: Fisik = jumlah di gudang; Reserved = dicadangkan oleh distribusi terverifikasi; Tersedia = Fisik dikurangi Reserved.
- **Lapisan stok**: Satu baris stok unik per barang, lokasi, batch, sumber dana, dan nomor dokumen sumber.
- **Ledger / Transaksi**: Buku catatan mutasi stok yang hanya bertambah.
- **Draft**: Dokumen yang belum diajukan, belum bernomor, belum menggerakkan stok.
- **Skop modul (module scope)**: Tingkat akses per modul: Tidak Ada, Lihat, Operasional, Persetujuan, Kelola.
- **Izin Django**: Izin bawaan per tindakan (lihat, tambah, ubah, hapus) yang bekerja berdampingan dengan skop modul.
- **Plh. (Pelaksana Harian) / Plt. (Pelaksana Tugas)**: Aplikasi memakai istilah Plh. Kepala Instalasi untuk pejabat yang menjalankan wewenang persetujuan sementara. Istilah resmi dikonfirmasi pemilik [cek].
- **Delegasi Wewenang**: Penugasan Plh. per modul dengan periode dan alasan.
- **PIC Gudang**: Petugas Gudang yang memverifikasi dan meninjau LPLPO.
- **Saldo Awal (Puskesmas)**: Stok awal Puskesmas yang disahkan lewat verifikasi dua orang berbeda sebagai dasar perhitungan stok digital.
- **Stok Akhir Digital**: Saldo laporan hasil hitung dari baseline dan jurnal, bukan hitungan fisik.
- **Stock Opname**: Hitung fisik stok dan pembandingan dengan catatan sistem.
- **Rekonsiliasi**: Penyelesaian selisih hitung dengan tindakan beralasan dan bukti.
- **Recall / Retur**: Penarikan barang dari stok karena kebijakan atau mutu, atau pengembalian.
- **Mutasi Lokasi**: Pemindahan stok antarlokasi di gudang.
- **Jenis penomoran**: Aturan nomor dokumen resmi: templat, reset urutan (Tidak pernah/Tahunan/Bulanan), minimum digit.

## 8. Indeks layar dan bab

| ID layar | Peran | Layar | Dipakai pada bab |
|---|---|---|---|
| `UI-001-login` | ANON | Masuk | T-GEN-01 |
| `UI-002-login-gagal` | ANON | Masuk (gagal) | T-GEN-01 |
| `UI-003-akun-terkunci` | ANON | Akun Terkunci | T-GEN-01 |
| `UI-004-dasbor-gudang` | GUDANG | Dashboard | T-GEN-01, T-GEN-03 |
| `UI-005-dasbor-puskesmas` | PUSKESMAS | Dashboard Puskesmas | T-GEN-03 |
| `UI-006-menu-pengguna` | GUDANG | Menu pengguna | T-GEN-01, T-GEN-02 |
| `UI-007-ubah-sandi` | GUDANG | Ubah Kata Sandi | T-GEN-02 |
| `UI-008-ubah-sandi-selesai` | GUDANG | Kata Sandi Berhasil Diubah | T-GEN-02 |
| `UI-009-pengaturan-umum` | KEPALA | Pengaturan Umum | T-SET-01 |
| `UI-010-pengaturan-penomoran` | KEPALA | Pengaturan Penomoran | T-SET-02 |
| `UI-011-pengguna-daftar` | ADMIN | Manajemen Pengguna | T-USR-01, T-USR-02, T-USR-03 |
| `UI-012-pengguna-tambah` | ADMIN | Tambah Pengguna | T-USR-01 |
| `UI-013-pengguna-detail` | ADMIN | Detail Pengguna | T-USR-02 |
| `UI-014-pengguna-edit` | ADMIN | Ubah Pengguna | T-USR-02 |
| `UI-015-pengguna-reset-sandi` | ADMIN | Reset Password (dialog) | T-USR-02 |
| `UI-016-pengguna-pilih-massal` | ADMIN | Aksi massal pengguna | T-USR-02 |
| `UI-017-pengguna-import` | ADMIN | Import Pengguna CSV | T-USR-03 |
| `UI-018-pengguna-import-pratinjau` | ADMIN | Pratinjau import pengguna | T-USR-03 |
| `UI-019-delegasi-daftar` | KEPALA | Delegasi Wewenang | T-USR-04, T-USR-05 |
| `UI-020-delegasi-buat` | KEPALA | Buat Delegasi Wewenang | T-USR-04 |
| `UI-021-delegasi-cabut` | KEPALA | Cabut Delegasi Wewenang | T-USR-05 |
| `UI-022-barang-daftar` | ADMIN | Daftar Barang | T-ITM-01, T-ITM-02, T-ITM-03 |
| `UI-023-barang-tambah` | ADMIN | Tambah Barang | T-ITM-02 |
| `UI-024-barang-edit` | ADMIN | Ubah Barang | T-ITM-03 |
| `UI-025-barang-hapus` | ADMIN | Nonaktifkan Barang | T-ITM-03 |
| `UI-026-barang-auditor` | AUDITOR | Daftar Barang (Auditor) | T-ITM-01 |
| `UI-027-stok-daftar` | GUDANG | Daftar Stok | T-STK-01 |
| `UI-028-kartu-stok-pilih` | GUDANG | Kartu Stok (pilih barang) | T-STK-02 |
| `UI-029-kartu-stok-detail` | GUDANG | Kartu Stok (rincian) | T-STK-02 |
| `UI-030-log-transaksi` | GUDANG | Log Transaksi | T-STK-03 |
| `UI-031-mutasi-daftar` | GUDANG | Daftar Mutasi Lokasi | T-STK-04 |
| `UI-032-mutasi-buat` | GUDANG | Buat Mutasi Lokasi | T-STK-04 |
| `UI-033-mutasi-detail` | GUDANG | Detail Mutasi Lokasi (Draft) | T-STK-04 |
| `UI-034-stok-puskesmas-ifk` | GUDANG | Stok Puskesmas (tampilan Instalasi) | T-STK-05 |
| `UI-035-admin-saldo-awal` | ADMIN | Import Saldo Awal Stok (Admin Django) | T-STK-06 |
| `UI-036-terima-daftar` | GUDANG | Penerimaan Barang | T-RCV-01 |
| `UI-037-terima-buat` | GUDANG | Buat Penerimaan | T-RCV-01 |
| `UI-038-terima-detail` | GUDANG | Detail Penerimaan | T-RCV-01, T-RCV-02 |
| `UI-039-terima-impor` | KEPALA | Import Penerimaan CSV | T-RCV-03 |
| `UI-040-terima-impor-pratinjau` | KEPALA | Pratinjau Import Penerimaan | T-RCV-03 |
| `UI-041-rencana-daftar` | GUDANG | Rencana Penerimaan | T-RCV-04 |
| `UI-042-rencana-detail` | GUDANG | Detail Rencana Penerimaan | T-RCV-04, T-RCV-05 |
| `UI-043-rencana-terima` | GUDANG | Terima Barang dari Rencana | T-RCV-04 |
| `UI-044-rencana-tutup-sisa` | GUDANG | Tutup Sisa Rencana dari SPJ (dialihkan ke Amandemen) | T-RCV-05 |
| `UI-045-spj-daftar` | GUDANG | SPJ / Pengadaan | T-SPJ-01 |
| `UI-046-spj-buat` | GUDANG | Buat SPJ | T-SPJ-01 |
| `UI-047-spj-detail` | KEPALA | Detail SPJ (diajukan) | T-SPJ-01, T-SPJ-02, T-SPJ-03 |
| `UI-048-spj-amandemen` | GUDANG | Buat Amandemen SPJ | T-SPJ-03 |
| `UI-049-dist-daftar` | GUDANG2 | Riwayat Distribusi | T-DST-02, T-DST-08 |
| `UI-050-dist-khusus-daftar` | GUDANG2 | Permintaan Khusus | T-DST-01 |
| `UI-051-dist-khusus-buat` | GUDANG | Buat Permintaan Khusus | T-DST-01 |
| `UI-052-dist-detail-draft` | GUDANG | Detail Distribusi (Draft) | T-DST-02, T-DST-05 |
| `UI-053-dist-detail-prepared` | GUDANG | Detail Distribusi (Siap diajukan) | T-DST-02, T-DST-05 |
| `UI-054-dist-detail-diajukan` | KEPALA | Detail Distribusi (Diajukan) | T-DST-03 |
| `UI-055-dist-detail-verified` | GUDANG | Detail Distribusi (Terverifikasi) | T-DST-04 |
| `UI-056-dist-konfirmasi` | GUDANG | Konfirmasi Distribusi (dialog) | T-DST-04 |
| `UI-057-dist-detail-selesai` | GUDANG | Detail Distribusi (Didistribusikan) | T-DST-04 |
| `UI-058-dist-impor` | KEPALA | Import Distribusi CSV | T-DST-06 |
| `UI-059-dist-laporan` | KEPALA | Laporan Distribusi | T-DST-08 |
| `UI-060-dist-lplpo-manual` | GUDANG | Buat Distribusi LPLPO Manual | T-DST-07 |
| `UI-061-alokasi-daftar` | GUDANG | Daftar Alokasi | T-ALK-01 |
| `UI-062-alokasi-langkah1` | GUDANG | Alokasi: Info Umum | T-ALK-01 |
| `UI-063-alokasi-langkah2` | GUDANG | Alokasi: Pilih Item | T-ALK-01 |
| `UI-064-alokasi-langkah3` | GUDANG | Alokasi: Alokasi per Fasilitas | T-ALK-01 |
| `UI-065-alokasi-langkah4` | GUDANG | Alokasi: Review & Simpan | T-ALK-01 |
| `UI-066-alokasi-detail-draft` | GUDANG | Detail Alokasi (Draft) | T-ALK-02, T-ALK-04 |
| `UI-067-alokasi-detail-diajukan` | KEPALA | Detail Alokasi (Diajukan) | T-ALK-02 |
| `UI-068-alokasi-detail-anak` | GUDANG | Detail Alokasi (Disetujui, distribusi anak) | T-ALK-03 |
| `UI-069-recall-daftar` | GUDANG | Recall / Retur | T-RCL-01 |
| `UI-070-recall-buat` | GUDANG | Buat Recall | T-RCL-01 |
| `UI-071-recall-detail-draft` | GUDANG | Detail Recall (Draft) | T-RCL-01 |
| `UI-072-recall-detail-diajukan` | KEPALA | Detail Recall (Diajukan) | T-RCL-02 |
| `UI-073-recall-detail-verifikasi` | KEPALA | Detail Recall (Terverifikasi) | T-RCL-02 |
| `UI-074-exp-pantau` | GUDANG | Pemantauan Kedaluwarsa | T-EXP-01 |
| `UI-075-exp-daftar` | GUDANG | Daftar Dokumen Kedaluwarsa | T-EXP-02 |
| `UI-076-exp-buat` | GUDANG | Buat Dokumen Kedaluwarsa | T-EXP-02 |
| `UI-077-exp-detail-draft` | GUDANG | Detail Kedaluwarsa (Draft) | T-EXP-02 |
| `UI-078-exp-detail-diajukan` | KEPALA | Detail Kedaluwarsa (Diajukan) | T-EXP-03 |
| `UI-079-exp-detail-verified` | GUDANG | Detail Kedaluwarsa (Terverifikasi) | T-EXP-03 |
| `UI-080-exp-audit` | AUDITOR | Dialog Generate Expired Audit Report (pada Daftar Kedaluwarsa) | T-EXP-04 |
| `UI-081-opn-daftar` | GUDANG | Stock Opname | T-OPN-01 |
| `UI-082-opn-buat` | GUDANG | Buat Stock Opname | T-OPN-01 |
| `UI-083-opn-detail-draft` | GUDANG | Detail Opname (Draft) | T-OPN-01 |
| `UI-084-opn-input` | GUDANG | Input Hitung Opname | T-OPN-02 |
| `UI-085-opn-detail-berjalan` | GUDANG | Detail Opname (Sedang Berjalan) | T-OPN-02, T-OPN-03 |
| `UI-086-opn-detail-selesai` | KEPALA | Detail Opname (Selesai) | T-OPN-03 |
| `UI-087-lap-indeks` | AUDITOR | Laporan: Persediaan (Rincian) | T-RPT-01 |
| `UI-088-lap-rekap` | AUDITOR | Laporan: Persediaan (Rekap) | T-RPT-01 |
| `UI-089-lap-penomoran` | ADMIN | Riwayat Penomoran | T-RPT-03 |
| `UI-090-lap-hibah` | AUDITOR | Laporan Penerimaan Hibah | T-RPT-02 |
| `UI-091-lap-pengadaan` | AUDITOR | Laporan Pengadaan | T-RPT-02 |
| `UI-092-lap-kadaluarsa` | AUDITOR | Laporan Kadaluarsa | T-RPT-02 |
| `UI-093-lap-pengeluaran` | AUDITOR | Laporan Pengeluaran | T-RPT-02 |
| `UI-094-mob-stok` | GUDANG | IMS Mobile: Stok Barang | T-MOB-01 |
| `UI-095-mob-kartu` | GUDANG | IMS Mobile: Kartu Stok | T-MOB-01 |
| `UI-096-mob-setuju-inbox` | KEPALA | IMS Mobile: Persetujuan | T-MOB-02 |
| `UI-097-mob-setuju-detail` | KEPALA | IMS Mobile: Persetujuan Distribusi | T-MOB-02 |
| `UI-098-mob-exp-detail` | KEPALA | IMS Mobile: Verifikasi Kedaluwarsa | T-MOB-02 |
| `UI-099-pkm-subunit-daftar` | PUSKESMAS | Poli/Pustu Puskesmas | T-PKM-01 |
| `UI-100-pkm-subunit-buat` | PUSKESMAS | Tambah Poli/Pustu | T-PKM-01 |
| `UI-101-pkm-minta-daftar` | PUSKESMAS | Permintaan Barang | T-PKM-02 |
| `UI-102-pkm-minta-buat` | PUSKESMAS | Buat Permintaan Barang | T-PKM-02 |
| `UI-103-pkm-minta-detail-draft` | PUSKESMAS | Detail Permintaan (Draft) | T-PKM-02 |
| `UI-104-pkm-minta-detail-diajukan` | ADMIN | Detail Permintaan (Diajukan) | T-PKM-03 |
| `UI-105-pkm-minta-detail-setuju` | ADMIN | Detail Permintaan (Disetujui) | T-PKM-03 |
| `UI-106-pkm-terima-daftar` | PUSKESMAS | Konfirmasi Penerimaan | T-PKM-04 |
| `UI-107-pkm-terima-buat` | PUSKESMAS | Buat Konfirmasi Penerimaan | T-PKM-04 |
| `UI-301-pkm-terima-checklist` | PUSKESMAS | Checklist Konfirmasi Penerimaan | T-PKM-04 |
| `UI-108-pkm-pakai-daftar` | PUSKESMAS | Pemakaian Rinci Puskesmas | T-PKM-05 |
| `UI-109-pkm-pakai-detail` | PUSKESMAS | Detail Pemakaian | T-PKM-05 |
| `UI-302-pkm-pakai-buat` | PUSKESMAS | Buat Pemakaian Rinci | T-PKM-05 |
| `UI-110-pkm-kdl-daftar` | PUSKESMAS | Kedaluwarsa Puskesmas | T-PKM-07 |
| `UI-111-pkm-kdl-buat` | PUSKESMAS | Catat Penarikan Kedaluwarsa | T-PKM-07 |
| `UI-112-pkm-kdl-koreksi` | PUSKESMAS | Koreksi / batalkan penarikan | T-PKM-07 |
| `UI-113-pkm-stok` | PUSKESMAS | Stok Puskesmas (cek mandiri) | T-PKM-08 |
| `UI-114-pkm-saldo-list` | PUSKESMAS_KENANGA | Saldo Awal Puskesmas | T-PKM-06 |
| `UI-115-pkm-saldo-buat` | PUSKESMAS_KENANGA | Siapkan Saldo Awal | T-PKM-06 |
| `UI-116-pkm-saldo-pratinjau` | PUSKESMAS_KENANGA | Pratinjau Saldo Awal | T-PKM-06 |
| `UI-117-pkm-saldo-verif` | GUDANG | Verifikasi Saldo Awal (peninjau) | T-PKM-06 |
| `UI-118-pkm-opn-daftar` | PUSKESMAS | Stock Opname Puskesmas | T-PKM-09 |
| `UI-119-pkm-opn-mulai` | PUSKESMAS | Mulai Stock Opname | T-PKM-09 |
| `UI-120-pkm-opn-detail` | PUSKESMAS | Detail Stock Opname | T-PKM-09, T-PKM-10 |
| `UI-121-pkm-opn-lokasi` | PUSKESMAS | Hitungan per Lokasi | T-PKM-09 |
| `UI-122-pkm-opn-barang` | PUSKESMAS | Tambah Hasil Hitung | T-PKM-09 |
| `UI-123-pkm-opn-tindakan` | PUSKESMAS | Ajukan Tindakan Rekonsiliasi | T-PKM-10 |
| `UI-124-pkm-opn-putus` | GUDANG | Tinjau Permintaan Tindakan | T-PKM-10 |
| `UI-125-pkm-opn-cetak` | PUSKESMAS | Cetak Revisi Stock Opname | T-PKM-10 |
| `UI-126-pkm-lap-terima` | PUSKESMAS | Laporan: Riwayat Penerimaan | T-PKM-11 |
| `UI-127-pkm-lap-pakai` | PUSKESMAS | Laporan: Riwayat Pemakaian | T-PKM-11 |
| `UI-128-pkm-lap-persediaan` | PUSKESMAS | Laporan: Rincian Laporan Persediaan | T-PKM-11 |
| `UI-129-pkm-lap-rekap` | ADMIN | Laporan: Rekap Laporan Persediaan | T-PKM-11 |
| `UI-130-pkm-persediaan` | PUSKESMAS | Persediaan Puskesmas | T-PKM-11 |
| `UI-131-lplpo-daftar` | GUDANG | Daftar LPLPO | T-LPL-03 |
| `UI-132-lplpo-saya` | PUSKESMAS | LPLPO Saya | T-LPL-01 |
| `UI-133-lplpo-buat` | PUSKESMAS | Buat LPLPO | T-LPL-01 |
| `UI-134-lplpo-edit` | PUSKESMAS | Ubah LPLPO (Draft) | T-LPL-02 |
| `UI-135-lplpo-detail-draft` | PUSKESMAS | Detail LPLPO (Draft) | T-LPL-02 |
| `UI-136-lplpo-detail-diajukan` | GUDANG | Detail LPLPO (Diajukan) | T-LPL-03 |
| `UI-137-lplpo-tolak` | GUDANG | Tolak ke Puskesmas | T-LPL-03 |
| `UI-138-lplpo-review` | GUDANG | Tinjau & Isi Pemberian | T-LPL-04 |
| `UI-139-lplpo-detail-siap` | GUDANG | Detail LPLPO (Siap Distribusi) | T-LPL-04 |
| `UI-140-lplpo-adopsi` | PUSKESMAS_DAHLIA | Adopsi Saldo Awal untuk LPLPO | T-LPL-05 |
| `UI-141-lplpo-cetak` | PUSKESMAS | Cetak LPLPO | T-LPL-06 |

## 9. Pertanyaan terbuka

### Global

1. Alamat produksi aplikasi dan akun contoh pelatihan: ditentukan pemilik; panduan memakai alamat contoh `https://ims.example.go.id` [pemilik].
2. Label formulir berbahasa Inggris (mis. Receiving date, Receiving type, Supplier, Notes, Quantity requested, Distribution type, Facility, Platform label, Facility name, Header title, Full name): panduan mengutip apa adanya atau menunggu perbaikan UI? Temuan dari `forms` ModelForm tanpa verbose_name.
3. Pesan galat masuk 'Invalid username or password' dan teks kunci akun 'Account locked, try again in 30 minutes.' berbahasa Inggris pada templat (login.html, lockout.html): panduan mengutipnya apa adanya sampai UI diperbaiki. [pemilik]
4. Kepanjangan resmi LPLPO dan istilah Plh. atau Plt.: mengikuti pemilik.
5. Dasar hukum SOP, nomor, tanggal berlaku, pengesahan: seluruhnya diisi pemilik; agen tidak mengisi.
6. Prosedur luar aplikasi (pemusnahan fisik, berita acara, penyesuaian stok setelah selisih opname IFK) belum terdokumentasi di repo.
7. Semua nilai waktu tolok ukur pada peta-sop.md adalah usulan.

### Per bab

1. (T-GEN-01) Teks galat masuk dan kunci akun berbahasa Inggris (lihat Global 3); label kolom "Nama Pengguna" dan "Kata Sandi" sudah terkonfirmasi di layar. [pemilik]
2. (T-SET-01) Label Pengaturan Umum tampil berbahasa Inggris (Platform label, Facility name, Facility phone, Header title, Facility address); dikutip apa adanya. [pemilik]
3. (T-USR-01) Label "Full name", "Facility", "Password" pada formulir pengguna campur bahasa; dikutip apa adanya. [pemilik]
4. (T-USR-04) Ejaan resmi 'Plh.' dan relevansi sembilan modul yang dapat didelegasikan bagi Instalasi. [pemilik]
5. (T-ITM-01) Auditor melihat tombol Tambah Barang, Export XLSX, ubah, dan hapus tetapi memperoleh 403 saat membukanya; panduan menyatakan Auditor hanya membaca. Apakah UI akan diperbaiki sebelum panduan terbit? [pemilik]
6. (T-ITM-02) Penjelasan istilah 'Terapi Obat' dan 'Program' untuk pembaca awam (istilah umum, bukan nasihat medis). [pemilik]
7. (T-ITM-03) Tombol Hapus barang menonaktifkan tanpa memeriksa stok atau dokumen terbuka; apakah panduan perlu aturan tambahan (mis. stok nol dahulu)? [pemilik]
8. (T-STK-06) Halaman admin Import Saldo Awal berbahasa Inggris sebagian (File to import, SUBMIT, CONFIRM IMPORT, Cancel); dikutip apa adanya. [pemilik]
9. (T-RCV-01) [pemilik] Label berbahasa Inggris pada formulir penerimaan (Receiving type, Receiving date, Notes) dan bantuan teks 'Required for PROCUREMENT type': panduan mengutip apa adanya atau menunggu perbaikan UI?
10. (T-RCV-01) [pemilik] Lampiran dokumen penerimaan hanya dapat ditambahkan lewat Django Admin (tidak ada unggahan di formulir Buat Penerimaan); siapa yang diberi akses itu dan apakah panduan menyebutnya?
11. (T-RCV-03, T-DST-06) [pemilik] Impor CSV hanya untuk superuser, Kepala (skop Persetujuan), atau Plh. (distribusi); Admin tanpa status superuser tidak berwenang. Apakah pembatasan ini sesuai kebijakan instansi?
12. (T-RCV-05) [pemilik] Rencana penerimaan manual lama (tanpa SPJ) tidak dapat dibuat lagi; apakah petugas masih memerlukan penjelasan Tutup Sisa untuk rencana lama?
13. (T-SPJ-01) [pemilik] Label berbahasa Inggris 'Contract date' dan 'Amendment date' pada formulir SPJ dan amandemen.
14. (T-SPJ-02) [pemilik] Siapa yang menyetujui SPJ bila Kepala dan Plh. tidak ada; apakah Admin boleh menyetujui (kode mengizinkan Admin)?
15. (T-SPJ-03) [pemilik] Kapan memakai Tutup Kontrak dibanding Amandemen; prosedur instansi untuk SPJ yang tidak jadi dilaksanakan.
16. (T-DST-01) [pemilik] Label berbahasa Inggris pada formulir distribusi (Request date, Facility, Program, Notes); daftar Riwayat Distribusi tidak memiliki tombol buat dokumen.
17. (T-DST-02) Penyiap dokumen adalah petugas yang ditugaskan (kolom Petugas); apakah petugas yang ditugaskan dan penyiap barang selalu orang yang sama di Instalasi?
18. (T-DST-03) Kembalikan ke Petugas tidak memiliki kolom alasan; apakah alasan penolakan perlu dicatat di luar aplikasi?
19. (T-DST-04) [pemilik] Nama resmi dokumen SBBK dan tanda tangan pada cetakan (di aplikasi: SURAT BUKTI BARANG KELUAR (SBBK)); pesan galat memakai kata 'Diverifikasi' sedangkan status tampil 'Terverifikasi'.
20. (T-DST-05) Dokumen yang sudah Terdistribusi tidak dapat dikembalikan atau dihapus; prosedur koreksinya (retur atau penyesuaian) belum terdokumentasi.
21. (T-DST-07) [pemilik] Kapan jalur Buat Distribusi LPLPO (manual) dipakai dibanding LPLPO biasa; tombolnya hanya ada pada Daftar LPLPO, tidak pada menu Distribusi.
22. (T-ALK-01) [pemilik] Label berbahasa Inggris 'Allocation date' dan 'Notes'; kolom Total hanya berwarna merah saat melebihi stok, penolakan baru terjadi saat Ajukan.
23. (T-ALK-02) Penolakan alokasi mengembalikan alokasi ke Draft (bukan status Ditolak); tampilan 'Edit & Ajukan Ulang' hanya untuk data lama berstatus Ditolak.
24. (T-ALK-03) Distribusi anak alokasi dikecualikan dari IMS Mobile; apakah pengiriman Puskesmas dilakukan hanya dari desktop?
25. (T-ALK-04) Koreksi alokasi yang distribusi anaknya sudah terkirim tidak dijelaskan di aplikasi; prosedur koreksinya belum terdokumentasi.
26. (T-RCL-01) [pemilik] Istilah untuk pembaca awam: Recall / Retur hanya dikenali sebagai pengembalian ke supplier; label berbahasa Inggris 'Recall date' dan 'Notes'.
27. (T-RCL-02) [pemilik] Siapa yang berwenang memverifikasi dan menandai Selesai dokumen Recall mengikuti kebijakan instansi; panduan mengikuti kewenangan yang ditetapkan.
28. (T-EXP-04) Auditor melihat tombol Buat Dokumen pada Daftar Kedaluwarsa tetapi pembuatan ditolak (403); apakah tombol perlu disembunyikan (lihat temuan/gudang.md)?
29. (T-EXP-03) [pemilik] Label status akhir 'Keluar dari Stock' (untuk dimusnahkan) dipertahankan atau diganti istilah resmi.
30. (T-OPN-01) [pemilik] Kode tidak melarang dua opname berjalan bersamaan pada kategori atau periode yang sama.
31. (T-OPN-03) [pemilik] Bagaimana selisih ditindaklanjuti setelah opname (prosedur di luar aplikasi: berita acara, penyesuaian stok).
32. (T-PKM-01) Pesan galat bila nama Poli/Pustu sama dengan yang sudah ada (batasan unik di model) belum diuji; mungkin masih bawaan Django berbahasa Inggris.
33. (T-PKM-03) [pemilik] Siapa yang menyetujui permintaan khusus Puskesmas (Kepala Instalasi, Plh., atau Admin) dan apakah akun Kepala perlu ditautkan ke Puskesmas; Kepala tanpa tautan Puskesmas saat ini tidak dapat membuka detail permintaan.
34. (T-PKM-04) Label bidang "Distribution" dan "Notes" berbahasa Inggris, dan kotak Distribusi Sumber bernama "Cari barang" (placeholder), pada formulir konfirmasi penerimaan; panduan menyebut nama yang tampil. [pemilik] diperbaiki di UI atau dikutip apa adanya.
35. (T-PKM-05) [pemilik] Kebijakan koreksi pemakaian setelah LPLPO diajukan; pesan "Bulan berikutnya sudah difinalisasi; pembukaan ulang lintas periode belum tersedia." menunjukkan koreksi lintas periode belum didukung.
36. (T-PKM-06) [pemilik] Tidak ada koreksi atau rekonsiliasi tahunan setelah saldo awal Diposting ("Rekonsiliasi tahunan belum tersedia"); prosedur luar aplikasi belum ada.
37. (T-PKM-09) [pemilik] Aktivasi Stock Opname per Puskesmas hanya lewat perintah administrator `activate_puskesmas_opname`; siapa menjalankan dan kapan bulan pertama ditetapkan.
38. (T-PKM-09) Tombol **Tutup hasil hitung** hanya tampil bila akhir hari terakhir bulan sudah lewat dan semua lokasi dikonfirmasi; belum tertangkap pada layar (data contoh berada pada bulan berjalan).
39. (T-PKM-09) [pemilik] Setiap penyimpanan lokasi membentuk revisi baru sehingga cetakan menampilkan "Revisi 6" untuk satu penutupan; apakah penomoran itu dimaksudkan.
40. (T-PKM-10) Langkah rinci tindakan Pembalikan penyesuaian dan Pembukaan ulang belum dijabarkan (hanya disebut sebagai pilihan).
41. (T-PKM-11) [pemilik] Staf (Gudang, Kepala, Admin Umum, Auditor) tidak punya skop Laporan Puskesmas bawaan; siapa yang diberi skop dan izin pilih fasilitas atau agregat.
42. (T-PKM-11) Isi hasil cetak dan Excel tiap laporan belum ditangkap.
43. (T-LPL-02) Format kolom dan pesan galat impor XLSX belum diinventarisasi.
44. (T-LPL-04) Pesan galat tepat bila Pemberian melebihi stok tersedia belum ditemukan di form; yang tampil dibaca dari "Terjadi kesalahan saat memproses LPLPO: (rincian)".
45. (T-LPL-05) Tautan adopsi pada detail LPLPO tidak punya layar tangkap sendiri (hanya halaman adopsi).
46. (T-LPL-06) Isi cetak rekap LPLPO (`lplpo:lplpo_print_report`) belum ditangkap.
