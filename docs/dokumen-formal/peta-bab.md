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
| Jumlah layar yang perlu ditangkap | 141 (lihat `screens.json`) |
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
| T-RCV-03 | Mengimpor penerimaan dari CSV | receiving | Kepala Instalasi, Admin | 3 |
| T-RCV-04 | Menerima barang dari rencana penerimaan (SPJ) | receiving | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-RCV-05 | Menutup sisa rencana penerimaan | receiving | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-SPJ-01 | Membuat dan mengajukan SPJ / pengadaan | procurement | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-SPJ-02 | Menyetujui SPJ atau amandemen | procurement | Admin, Kepala Instalasi | 1 |
| T-SPJ-03 | Membuat amandemen SPJ, menutup, atau membatalkan SPJ | procurement | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-DST-01 | Membuat distribusi Permintaan Khusus | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-DST-02 | Menyiapkan dan mengajukan distribusi ke Kepala | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-DST-03 | Menyetujui atau mengembalikan distribusi | distribution | Admin, Kepala Instalasi | 1 |
| T-DST-04 | Mendistribusikan barang dan mencetak SBBK | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 3 |
| T-DST-05 | Membatalkan, mengembalikan ke Draft, atau menghapus distribusi | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-DST-06 | Mengimpor distribusi dari CSV | distribution | Kepala Instalasi, Admin | 1 |
| T-DST-07 | Membuat distribusi LPLPO manual | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-DST-08 | Melihat laporan distribusi | distribution | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor | 1 |
| T-ALK-01 | Membuat alokasi barang ke banyak Puskesmas | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 5 |
| T-ALK-02 | Mengajukan, menyetujui, atau menolak alokasi | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 2 |
| T-ALK-03 | Menyiapkan dan menyerahkan distribusi anak alokasi | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-ALK-04 | Mengembalikan, mereset, atau menghapus alokasi | allocation | Admin, Kepala Instalasi, Admin Umum, Petugas Gudang | 1 |
| T-RCL-01 | Membuat dan mengajukan recall / retur | recall | Admin, Kepala Instalasi, Petugas Gudang | 3 |
| T-RCL-02 | Memverifikasi recall dan menandainya selesai | recall | Admin, Kepala Instalasi | 2 |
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
- **Sebelum mulai**: Alamat resmi aplikasi dari administrator [cek: alamat produksi belum diisi di profil]; Nama pengguna dan kata sandi dari administrator
- **Rute (nama URL dan path)**: `login` `/login/`; `logout` `/logout/`; `dashboard` `/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka alamat aplikasi. Halaman **Selamat Datang** tampil. (layar `UI-001-login`, peran tangkap ANON, kotak: Kolom Nama Pengguna)
  2. Ketik nama pengguna Anda pada kolom **Nama Pengguna**. (layar `UI-001-login`, peran tangkap ANON, kotak: Kolom Nama Pengguna)
  3. Ketik kata sandi pada kolom **Kata Sandi**. Tekan ikon mata bila ingin melihat huruf yang diketik. (layar `UI-001-login`, peran tangkap ANON, kotak: Kolom Kata Sandi)
  4. Tekan tombol **Masuk**. (layar `UI-001-login`, peran tangkap ANON, kotak: Tombol Masuk)
  5. Setelah berhasil, **Dashboard** tampil. Untuk keluar, buka menu nama Anda di kanan atas lalu pilih **Keluar**. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Menu pengguna)
  6. Pilih **Keluar**. (layar `UI-006-menu-pengguna`, peran tangkap GUDANG, kotak: Menu Keluar)
- **Gambar**: `UI-001-login`, `UI-004-dasbor-gudang`, `UI-006-menu-pengguna`, `UI-002-login-gagal`, `UI-003-akun-terkunci`
- **Hasil yang terlihat**: Dashboard tampil dan menu samping menyesuaikan jabatan Anda. Setelah **Keluar**, halaman masuk tampil kembali.
- **Jika gagal**:
  - Pesan/gejala "Invalid username or password. Periksa kembali kredensial Anda lalu coba lagi.": Nama pengguna atau kata sandi salah. Periksa huruf besar-kecil; pesan ini tampil dalam bahasa Inggris [cek].
  - Pesan/gejala "Akun Terkunci Sementara - "Account locked, try again in N minutes." (berbahasa Inggris) / "Akses sementara dihentikan"": Lima kali gagal masuk mengunci akun dan alamat jaringan selama 30 menit (AXES_FAILURE_LIMIT=5, AXES_COOLOFF_TIME=0,5 jam). Tunggu atau hubungi administrator.
  - Pesan/gejala "Halaman 429 (terlalu banyak permintaan)": Batas percobaan masuk 10 per menit (LOGIN_RATE_LIMIT). Tunggu satu menit.
  - Pesan/gejala "Sesi berakhir sendiri": Sesi berlaku 1 jam sejak aktivitas terakhir dan berakhir saat peramban ditutup (SESSION_COOKIE_AGE=3600).
- **[cek]**: Pesan galat masuk 'Invalid username or password' dan teks kunci akun 'Account locked, try again in N minutes.' berbahasa Inggris pada templat; apakah dokumen mengutipnya apa adanya atau menunggu perbaikan UI? | Label kolom masuk ditampilkan dari form.username.label dan form.password.label (nilai tepat dicocokkan saat tangkap layar; panduan memakai Nama Pengguna dan Kata Sandi).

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
  - Pesan/gejala "Halaman 429": Pengubahan kata sandi dibatasi (PASSWORD_CHANGE_RATE_LIMIT); tunggu lalu ulangi.
- **[cek]**: Nilai bawaan PASSWORD_CHANGE_RATE_LIMIT belum dibaca; dokumen cukup menyebut 'dibatasi'.

#### T-GEN-03 Mengenal Dashboard, menu samping, dan lonceng notifikasi

- **Tujuan**: Mengenali bagian layar utama agar mudah menemukan menu dan pekerjaan yang menunggu.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas. Semua pengguna. Isi Dashboard dan menu bergantung pada jabatan dan akses modul.
- **Sebelum mulai**: Sudah masuk (T-GEN-01)
- **Rute (nama URL dan path)**: `dashboard` `/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Menu di sisi kiri dikelompokkan: **Menu Utama**, **Master Data**, **Transaksi**, **Transaksi Stok**, **Laporan**, **Administrasi**, **Konfigurasi**. Hanya menu yang boleh Anda buka yang tampil. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Menu samping)
  2. Bagian **Transaksi Terakhir** menampilkan mutasi stok terbaru. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Tabel Transaksi Terakhir)
  3. Bagian **Aksi Cepat** memuat pintasan ke Buat Penerimaan, Buat Permintaan Khusus, dan Buat Mutasi Lokasi bila akses Anda cukup. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Kartu Aksi Cepat)
  4. Ikon lonceng menampilkan jumlah aktivitas yang perlu diperiksa. Tekan untuk melihat daftarnya. (layar `UI-004-dasbor-gudang`, peran tangkap GUDANG, kotak: Lonceng notifikasi)
  5. Operator Puskesmas melihat Dashboard Puskesmas: ringkasan LPLPO dan permintaan barang fasilitas sendiri. (layar `UI-005-dasbor-puskesmas`, peran tangkap PUSKESMAS, kotak: Ringkasan LPLPO Puskesmas)
- **Gambar**: `UI-004-dasbor-gudang`, `UI-005-dasbor-puskesmas`
- **Hasil yang terlihat**: Anda dapat menemukan menu, pintasan, dan notifikasi.
- **Perhatikan**: Auditor melihat menu samping khusus laporan dan Dashboard tanpa tautan ke menu operasional (users/AGENTS.md).
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin untuk mengakses dashboard inventaris.": Jabatan tidak punya akses modul yang diperlukan Dashboard (403).
  - Pesan/gejala "Akun Anda belum terhubung ke fasilitas puskesmas.": Operator Puskesmas belum dikaitkan ke fasilitas; hubungi administrator (T-USR-02).
- **[cek]**: Isi Dashboard Auditor dan Dashboard peran tanpa akses global belum ditangkap; tentukan layar tambahan bila perlu.

#### T-SET-01 Mengatur identitas sistem (Pengaturan Umum)

- **Tujuan**: Mengubah nama platform, nama fasilitas, alamat, telepon, judul header laporan, dan logo yang tampil di aplikasi dan cetakan.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Hanya Super Admin (`ADMIN`/superuser) dan Kepala Instalasi. Tidak memakai fallback skop modul (core/AGENTS.md).
- **Sebelum mulai**: Berkas logo PNG/gambar bila ingin mengganti logo
- **Rute (nama URL dan path)**: `settings` `/settings/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka menu **Pengaturan** lalu **Umum** di bagian **Konfigurasi**. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Kolom Platform label)
  2. Isi **Platform label**, **Facility name**, dan **Header title**. Ketiganya wajib. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Kolom Facility name)
  3. Bila perlu, pilih berkas gambar pada **Logo**. Biarkan kosong bila tidak ada logo khusus. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Kolom Logo)
  4. Tekan **Simpan Pengaturan Umum**. (layar `UI-009-pengaturan-umum`, peran tangkap KEPALA, kotak: Tombol Simpan Pengaturan Umum)
- **Gambar**: `UI-009-pengaturan-umum`
- **Hasil yang terlihat**: Pesan 'Pengaturan umum berhasil diperbarui.' tampil; nama dan logo baru muncul di menu dan cetakan.
- **Jika gagal**:
  - Pesan/gejala "Logo harus berupa file gambar, bukan URL.": Unggah berkas gambar, jangan tempel alamat web.
  - Pesan/gejala "Anda tidak memiliki level akses modul yang diperlukan / izin": Akun bukan Admin atau Kepala (403).
- **[cek]**: Label bidang formulir Pengaturan Umum diturunkan dari nama model dan kemungkinan tampil berbahasa Inggris ('Platform label', 'Facility name', 'Header title'); konfirmasi saat tangkap layar.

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
  - Pesan/gejala "Galat validasi templat (mis. token tidak dikenal atau tidak memuat {seq})": Perbaiki templat sesuai pratinjau [cek: pesan galat templat belum dibaca].
  - Pesan/gejala "Nomor tidak bisa diubah manual pada dokumen": Hitungan urutan internal; pengguna tidak mengisi nomor (core/AGENTS.md).
- **[cek]**: Pesan galat validasi templat penomoran (apps/core/numbering.py) belum diinventarisasi.

### Pengguna, Akses, dan Delegasi (users)

#### T-USR-01 Membuat akun pengguna baru

- **Tujuan**: Menambahkan akun pengguna dengan jabatan, fasilitas (bila Operator Puskesmas), dan akses modul.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Manajemen User minimal Kelola; izin Django: users.add_user (modul Manajemen User perlu Kelola). Pembuatan jabatan Admin tidak tersedia di aplikasi (hanya perintah server).
- **Sebelum mulai**: Data pengguna: nama pengguna unik, email unik (opsional), nama lengkap, NIP; Untuk Operator Puskesmas: fasilitas Puskesmas aktif sudah ada
- **Rute (nama URL dan path)**: `users:user_list` `/users/`; `users:user_create` `/users/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Manajemen Pengguna** di bagian **Administrasi**, tekan **Tambah Pengguna**. (layar `UI-011-pengguna-daftar`, peran tangkap ADMIN, kotak: Tombol Tambah Pengguna)
  2. Isi **Nama pengguna** (huruf, angka, dan @ . + - _; maksimal 150 karakter). (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Kolom Nama pengguna)
  3. Pilih **Jabatan**. Bila Operator Puskesmas, pilih **Facility** (wajib). (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Pilihan Jabatan)
  4. Isi **Password** dan konfirmasinya. Minimal 10 karakter dengan huruf besar, huruf kecil, angka, dan karakter khusus. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Kolom Password)
  5. Periksa bagian **Akses Modul**. Nilai awal mengikuti jabatan; ubah hanya bila perlu. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Bagian Akses Modul)
  6. Tekan **Simpan**. (layar `UI-012-pengguna-tambah`, peran tangkap ADMIN, kotak: Tombol Simpan)
- **Gambar**: `UI-011-pengguna-daftar`, `UI-012-pengguna-tambah`
- **Hasil yang terlihat**: Pesan 'User <nama> berhasil ditambahkan.' tampil dan pengguna muncul di daftar.
- **Jika gagal**:
  - Pesan/gejala "Username sudah digunakan. / Email sudah digunakan.": Gunakan nama atau email lain.
  - Pesan/gejala "Fasilitas wajib dipilih untuk Operator Puskesmas. / Fasilitas harus berjenis Puskesmas.": Pilih fasilitas berjenis Puskesmas.
  - Pesan/gejala "Role Admin hanya dapat dibuat melalui CLI server.": Jabatan Admin tidak dibuat lewat formulir.
  - Pesan/gejala "Konfirmasi password tidak sama.": Ketik ulang kedua kolom password.
- **[cek]**: Label 'Full name' dan 'Facility' pada formulir tampil dalam bahasa Inggris (label otomatis dari model).

#### T-USR-02 Mengubah, menonaktifkan, mereset kata sandi, dan menghapus pengguna

- **Tujuan**: Memelihara akun yang ada: memperbarui data, mengaktifkan atau menonaktifkan, mereset kata sandi, dan menghapus akun yang tidak terpakai.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Manajemen User minimal Kelola; izin Django: users.change_user / users.delete_user.
- **Sebelum mulai**: Akun yang dikelola bukan akun Admin (akun Admin hanya dapat dikelola superuser)
- **Rute (nama URL dan path)**: `users:user_list` `/users/`; `users:user_detail` `/users/<pk>/`; `users:user_update` `/users/<pk>/edit/`; `users:user_toggle_active` `/users/<pk>/toggle-active/`; `users:user_reset_password` `/users/<pk>/reset-password/`; `users:user_delete` `/users/<pk>/delete/`; `users:user_bulk_action` `/users/bulk-action/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada daftar, cari pengguna lalu tekan **Lihat Detail** atau **Edit**. (layar `UI-011-pengguna-daftar`, peran tangkap ADMIN, kotak: Tabel pengguna)
  2. Detail menampilkan profil, **Akses Modul (UAC)**, dan **Riwayat Delegasi Wewenang**. Tekan **Edit** untuk mengubah. (layar `UI-013-pengguna-detail`, peran tangkap ADMIN, kotak: Tombol Edit)
  3. Ubah data atau akses modul, lalu tekan **Simpan**. **Reset ke Default** mengembalikan akses mengikuti jabatan. (layar `UI-014-pengguna-edit`, peran tangkap ADMIN, kotak: Tombol Simpan)
  4. Untuk mengganti kata sandi pengguna, tekan **Reset Password**. (layar `UI-014-pengguna-edit`, peran tangkap ADMIN, kotak: Tombol Reset Password)
  5. Isi **Password Baru** dan **Konfirmasi Password**, lalu tekan **Reset Password**. (layar `UI-015-pengguna-reset-sandi`, peran tangkap ADMIN, kotak: Tombol Reset Password)
  6. Untuk beberapa akun sekaligus, centang barisnya lalu pilih **Aktifkan**, **Nonaktifkan**, atau **Hapus**. (layar `UI-016-pengguna-pilih-massal`, peran tangkap ADMIN, kotak: Tombol Nonaktifkan)
- **Gambar**: `UI-011-pengguna-daftar`, `UI-013-pengguna-detail`, `UI-014-pengguna-edit`, `UI-015-pengguna-reset-sandi`, `UI-016-pengguna-pilih-massal`
- **Hasil yang terlihat**: Pesan sukses sesuai tindakan, misalnya 'User <nama> berhasil diperbarui.' atau 'Password untuk <nama> berhasil direset.'.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak dapat menonaktifkan akun Anda sendiri. / Anda tidak dapat menghapus akun Anda sendiri.": Gunakan akun admin lain.
  - Pesan/gejala "User aktif tidak dapat dihapus. Nonaktifkan terlebih dahulu.": Nonaktifkan akun, lalu hapus.
  - Pesan/gejala "User ... tidak dapat dihapus karena masih memiliki data terkait di sistem": Akun sudah pernah dipakai; nonaktifkan saja.
  - Pesan/gejala "Akun admin hanya dapat dikelola oleh superuser.": Hanya superuser yang dapat mengubah akun Admin.
  - Pesan/gejala "Password baru harus diisi. / Konfirmasi password tidak sama.": Lengkapi kedua kolom.
- **[cek]**: Penghapusan massal dan ekspor CSV pengguna (users:user_export_csv) tidak diberi bab sendiri; apakah perlu?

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
- **Perhatikan**: Delegasi tidak memberi akses pengaturan, manajemen pengguna, Admin Panel, atau modul lain (users/AGENTS.md). Istilah di layar: 'Plh. Kepala Instalasi' dan 'Pelaksana Harian'. Dalam panduan 'Plh.' (Pelaksana Harian) dibedakan dari 'Plt.' (Pelaksana Tugas); aplikasi memakai 'Plh.' [cek: ejaan resmi oleh pemilik].
- **Jika gagal**:
  - Pesan/gejala "Pelaksana Harian harus merupakan Admin Umum atau Petugas Gudang yang masih aktif.": Pilih pengguna dengan jabatan yang sesuai.
  - Pesan/gejala "... tidak memiliki akses Lihat pada salah satu modul yang dipilih.": Beri akses modul terlebih dahulu (T-USR-02).
  - Pesan/gejala "Periode bertumpang tindih dengan delegasi pada modul: ...": Satu modul hanya boleh punya satu delegasi aktif atau terjadwal pada satu waktu.
  - Pesan/gejala "Waktu berakhir wajib diisi untuk durasi tertentu. / Waktu berakhir harus setelah waktu mulai.": Lengkapi tanggal.
  - Pesan/gejala "Pelaksana Harian harus terhubung ke fasilitas Puskesmas aktif untuk delegasi Puskesmas/LPLPO.": Kaitkan fasilitas pada akun pelaksana.
  - Pesan/gejala "Hanya Kepala Instalasi atau Admin yang dapat mengelola delegasi wewenang.": Akun Anda tidak berhak (403).
- **[cek]**: Daftar 9 modul yang dapat didelegasikan diambil dari APPROVAL_MODULE_CHOICES; konfirmasi bahwa semuanya relevan bagi Instalasi.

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
  2. Ketik nama atau kode pada kolom pencarian, lalu tekan Enter. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Kolom pencarian)
  3. Tekan **Export** untuk mengunduh daftar hasil pencarian. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tombol Export)
- **Gambar**: `UI-022-barang-daftar`, `UI-026-barang-auditor`
- **Hasil yang terlihat**: Daftar barang tersaring tampil; berkas unduhan tersimpan di komputer.
- **Perhatikan**: Auditor melihat daftar tanpa tombol ubah (screen barang-auditor).
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin untuk mengakses halaman ini.": Jabatan Anda tidak punya akses Lihat Master Barang (misal Operator Puskesmas).

#### T-ITM-02 Menambah barang baru

- **Tujuan**: Mendaftarkan barang baru ke master data agar dapat dipakai pada penerimaan dan distribusi.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Master Barang minimal Operasional; izin Django: items.add_item. Pada pengaturan bawaan hanya Admin yang memiliki akses Kelola Master Barang; jabatan lain dapat diberi akses tambahan oleh Admin.
- **Sebelum mulai**: Satuan, Kategori, Program, dan Terapi Obat sudah ada, atau dibuat lewat tombol tambah cepat di formulir
- **Rute (nama URL dan path)**: `items:item_create` `/items/create/`; `items:quick_create_unit` `/items/api/quick-create-unit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada **Barang** tekan **Tambah Barang**. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tombol Tambah Barang)
  2. Isi **Nama barang**. Kode barang dibuat otomatis oleh sistem. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Kolom Nama barang)
  3. Pilih **Satuan** dan **Kategori**. Bila belum ada, tekan tombol tambah di samping kolom. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Pilihan Satuan)
  4. Atur **Minimum stock** bila perlu peringatan stok rendah. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Kolom Minimum stock)
  5. Tekan **Simpan**. (layar `UI-023-barang-tambah`, peran tangkap ADMIN, kotak: Tombol Simpan)
- **Gambar**: `UI-022-barang-daftar`, `UI-023-barang-tambah`
- **Hasil yang terlihat**: Pesan sukses; barang muncul pada daftar dengan kode otomatis.
- **Jika gagal**:
  - Pesan/gejala "Kolom wajib kosong atau nilai tidak valid (galat di bawah kolom)": Lengkapi kolom bertanda wajib.
  - Pesan/gejala "Kode atau nama barang sudah ada": Cek duplikasi sebelum menyimpan [cek: pesan tepat belum diinventarisasi].
- **[cek]**: Label kolom formulir barang: sebagian berbahasa Indonesia ('Nama barang', 'Satuan', 'Barang program [P]', 'Barang esensial [E]', 'Memerlukan tanggal kedaluwarsa'), sisanya perlu diverifikasi saat tangkap layar. | Penjelasan istilah 'Terapi Obat' dan 'Program' untuk pembaca awam (kandungan obat: tandai sebagai istilah umum, bukan nasihat medis).

#### T-ITM-03 Mengubah atau menonaktifkan barang

- **Tujuan**: Memperbaiki data barang atau menonaktifkannya (hapus lunak) agar tidak dipakai lagi tanpa menghapus riwayat.
- **Siapa**: Peran bawaan yang memenuhi: Admin; syarat modul Master Barang minimal Operasional; izin Django: items.change_item / items.delete_item.
- **Sebelum mulai**: Barang sudah ada
- **Rute (nama URL dan path)**: `items:item_update` `/items/<pk>/edit/`; `items:item_delete` `/items/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Cari barang lalu tekan **Edit** pada barisnya. (layar `UI-022-barang-daftar`, peran tangkap ADMIN, kotak: Tabel barang)
  2. Ubah data lalu tekan **Simpan**. (layar `UI-024-barang-edit`, peran tangkap ADMIN, kotak: Tombol Simpan)
  3. Untuk menonaktifkan, pilih **Hapus** pada barisnya lalu konfirmasi. (layar `UI-025-barang-hapus`, peran tangkap ADMIN, kotak: Tombol Hapus)
- **Gambar**: `UI-022-barang-daftar`, `UI-024-barang-edit`, `UI-025-barang-hapus`
- **Hasil yang terlihat**: Barang diperbarui. Setelah **Hapus**, barang berstatus nonaktif (is_active=False) dan tidak muncul untuk dokumen baru, tetapi riwayat tetap ada.
- **Jika gagal**:
  - Pesan/gejala "Barang tidak dapat dihapus karena masih dipakai (bila ada)": Nonaktifkan saja [cek: perilaku item_delete dengan stok berjalan belum dibaca]
- **[cek]**: Perilaku item_delete saat barang masih punya stok atau dokumen terbuka.

### Stok, Kartu Stok, dan Mutasi (stock)

#### T-STK-01 Melihat stok, mencari, dan mengekspor

- **Tujuan**: Mengetahui jumlah fisik, cadangan (reserved), dan tersedia per barang, lokasi, batch, dan sumber dana.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `stock:stock_list` `/stock/`; `stock:stock_export_csv` `/stock/export/csv/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stok** di bagian **Master Data**. (layar `UI-027-stok-daftar`, peran tangkap GUDANG, kotak: Tabel stok)
  2. Gunakan kolom pencarian atau filter lokasi untuk mempersempit daftar. (layar `UI-027-stok-daftar`, peran tangkap GUDANG, kotak: Filter lokasi)
  3. Tekan **Export CSV** untuk mengunduh hasil. (layar `UI-027-stok-daftar`, peran tangkap GUDANG, kotak: Tombol Export CSV)
- **Gambar**: `UI-027-stok-daftar`
- **Hasil yang terlihat**: Stok tampil per lapisan (barang, lokasi, batch, sumber dana, nomor dokumen sumber). Tersedia = Fisik - Reserved.
- **Perhatikan**: Stok yang kedaluwarsa lebih awal diprioritaskan (FEFO); tanpa tanggal kedaluwarsa disusun paling akhir.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin untuk mengakses halaman ini.": Jabatan tanpa akses Lihat Stok.
- **[cek]**: Nama kolom dan filter pada stock_list diinventarisasi saat tangkap layar.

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
- **Jika gagal**:
  - Pesan/gejala "Barang tidak ditemukan": Pilih barang dari daftar.
- **[cek]**: Menu 'Kartu Stok' dan 'Log Transaksi' bertajuk sama 'Kartu Stok' pada judul halaman (stock_card_select dan transaction_list).

#### T-STK-03 Melihat Log Transaksi stok

- **Tujuan**: Memeriksa catatan transaksi stok (ledger) tanpa dapat mengubahnya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_transaction.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `stock:transaction_list` `/stock/transactions/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Log Transaksi**. (layar `UI-030-log-transaksi`, peran tangkap GUDANG, kotak: Tabel transaksi)
  2. Saring menurut jenis dan tanggal. (layar `UI-030-log-transaksi`, peran tangkap GUDANG, kotak: Filter jenis transaksi)
- **Gambar**: `UI-030-log-transaksi`
- **Hasil yang terlihat**: Daftar transaksi IN/OUT/ADJUST tampil; catatan tidak dapat diubah (ledger hanya-tambah).
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].

#### T-STK-04 Memindahkan stok antarlokasi (Mutasi Lokasi)

- **Tujuan**: Memindahkan stok dari satu lokasi gudang ke lokasi lain dan menerbitkan nomor mutasi.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Petugas Gudang; syarat modul Stok minimal Operasional; izin Django: stock.add_stocktransfer, stock.change_stocktransfer.
- **Sebelum mulai**: Stok ada di lokasi asal; Lokasi tujuan aktif dan berbeda dari lokasi asal
- **Rute (nama URL dan path)**: `stock:transfer_list` `/stock/transfers/`; `stock:transfer_create` `/stock/transfers/create/`; `stock:transfer_detail` `/stock/transfers/<id>/`; `stock:transfer_complete` `/stock/transfers/<id>/complete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Mutasi Lokasi**, tekan **Buat Mutasi**. (layar `UI-031-mutasi-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Mutasi)
  2. Pilih lokasi asal dan tujuan. (layar `UI-032-mutasi-buat`, peran tangkap GUDANG, kotak: Pilihan lokasi asal)
  3. Tambahkan baris barang, batch, dan jumlah. (layar `UI-032-mutasi-buat`, peran tangkap GUDANG, kotak: Baris barang)
  4. Tekan **Simpan Draft**. Draft belum bernomor dan belum memindahkan stok. (layar `UI-032-mutasi-buat`, peran tangkap GUDANG, kotak: Tombol Simpan Draft)
  5. Periksa detail, lalu tekan **Selesaikan Mutasi** dan setujui konfirmasi. (layar `UI-033-mutasi-detail`, peran tangkap GUDANG, kotak: Tombol Selesaikan Mutasi)
- **Gambar**: `UI-031-mutasi-daftar`, `UI-032-mutasi-buat`, `UI-033-mutasi-detail`
- **Hasil yang terlihat**: Status Selesai; nomor mutasi terbit; stok berpindah dengan pasangan transaksi keluar dan masuk. Tidak dapat dibatalkan.
- **Perhatikan**: Konfirmasi di layar: 'Selesaikan mutasi ini? Stok akan dipindahkan dan tidak bisa dibatalkan.'
- **Jika gagal**:
  - Pesan/gejala "Stok tidak mencukupi / lapisan tidak ditemukan (pesan dari transfer_complete)": Kurangi jumlah atau periksa stok tersedia (T-STK-01).
  - Pesan/gejala "Lokasi asal dan tujuan sama": Pilih lokasi berbeda [cek: pesan tepat].

#### T-STK-05 Memeriksa stok Puskesmas dari sisi Instalasi

- **Tujuan**: Melihat stok Puskesmas (hanya baca) untuk keperluan pemantauan.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Puskesmas sudah memiliki saldo awal terverifikasi (T-PKM-06)
- **Rute (nama URL dan path)**: `stock:puskesmas_stock` `/stock/puskesmas-stock/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stok Puskesmas** di bagian **Master Data**. (layar `UI-034-stok-puskesmas-ifk`, peran tangkap GUDANG, kotak: Filter Puskesmas)
  2. Pilih Puskesmas dan baca tabel stok. (layar `UI-034-stok-puskesmas-ifk`, peran tangkap GUDANG, kotak: Tabel stok)
- **Gambar**: `UI-034-stok-puskesmas-ifk`
- **Hasil yang terlihat**: Stok digital Puskesmas tampil (hanya baca).
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].
- **[cek]**: Sumber data halaman puskesmas_stock (jurnal inventaris atau stok IFK?) perlu dipastikan sebelum kalimat panduan dibuat.

#### T-STK-06 Mengimpor saldo awal gudang IFK (Admin)

- **Tujuan**: Memasukkan stok awal gudang dari CSV sekali pada saat go-live.
- **Siapa**: Peran bawaan yang memenuhi: Admin. Hanya Admin/superuser (Admin Django).
- **Sebelum mulai**: Template CSV 'Download Template Saldo Awal'; Kode sumber dana, lokasi, dan barang sudah ada
- **Rute (nama URL dan path)**: `admin:stock_opening_balance_import_csv` `/admin/stock/stock/opening-balance/import-csv/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka Admin Panel, pilih **Stocks**, lalu **Import Saldo Awal**. (layar `UI-035-admin-saldo-awal`, peran tangkap ADMIN, kotak: Format CSV)
  2. Pilih berkas CSV lalu ikuti pratinjau dan konfirmasi. (layar `UI-035-admin-saldo-awal`, peran tangkap ADMIN, kotak: Kolom unggah)
- **Gambar**: `UI-035-admin-saldo-awal`
- **Hasil yang terlihat**: Stok awal terposting sebagai transaksi saldo awal (lapisan per dokumen sumber).
- **Jika gagal**:
  - Pesan/gejala "document_number/effective_date tidak konsisten dalam satu dokumen": Satu dokumen satu tanggal efektif (panduan kolom di halaman).
- **[cek]**: Alur tombol pratinjau admin belum dibaca rinci; hanya format kolom yang diinventarisasi.

### Penerimaan (receiving)

#### T-RCV-01 Mencatat penerimaan barang reguler

- **Tujuan**: Memasukkan barang yang diterima ke gudang sehingga stok bertambah dan nomor penerimaan terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Penerimaan minimal Operasional; izin Django: receiving.add_receiving.
- **Sebelum mulai**: Dokumen asal barang (faktur/surat jalan/berita acara); Supplier dan Sumber Dana sudah ada atau dibuat lewat tombol tambah cepat; Barang sudah ada di master
- **Rute (nama URL dan path)**: `receiving:receiving_list` `/receiving/`; `receiving:receiving_create` `/receiving/create/`; `receiving:receiving_detail` `/receiving/<pk>/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Penerimaan** > **Buat Penerimaan**. (layar `UI-036-terima-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Penerimaan)
  2. Isi tanggal, tipe penerimaan, supplier, dan sumber dana. (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Pilihan tipe penerimaan)
  3. Tambahkan baris barang: jumlah, batch/lot, tanggal kedaluwarsa, harga, dan lokasi. (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Tabel baris barang)
  4. Lampirkan dokumen bila ada, lalu tekan **Simpan**. (layar `UI-037-terima-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
  5. Periksa detail yang tampil. (layar `UI-038-terima-detail`, peran tangkap GUDANG, kotak: Nomor dokumen)
- **Gambar**: `UI-036-terima-daftar`, `UI-037-terima-buat`, `UI-038-terima-detail`
- **Hasil yang terlihat**: Penerimaan langsung berstatus Terverifikasi, nomor terbit, stok dan transaksi masuk tercatat.
- **Jika gagal**:
  - Pesan/gejala "Galat kolom wajib / tanggal kedaluwarsa wajib untuk barang tertentu": Isi tanggal kedaluwarsa bila barang 'Memerlukan tanggal kedaluwarsa'.
  - Pesan/gejala "Nomor dokumen sumber sudah dipakai pada lapisan lain": Layer unik per barang, lokasi, batch, sumber dana, dan nomor dokumen sumber [cek: pesan tepat].
- **[cek]**: Label kolom formulir penerimaan tampil berbahasa Inggris ('Receiving date', 'Receiving type', 'Supplier', 'Notes') karena model tanpa verbose_name. | Aturan baris yang wajib (harga, batch) per tipe penerimaan.

#### T-RCV-02 Mengoreksi atau membatalkan penerimaan

- **Tujuan**: Memperbaiki atau membatalkan penerimaan yang salah catat melalui pembalikan ledger (bukan mengubah riwayat).
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; izin Django: receiving.change_receiving / receiving.delete_receiving. Superuser, Admin, Petugas Gudang, dan Kepala dengan akses Penerimaan operasional ke atas.
- **Sebelum mulai**: Penerimaan sudah Terverifikasi; Barang belum terpakai sehingga stok masih cukup untuk dibalik
- **Rute (nama URL dan path)**: `receiving:receiving_edit` `/receiving/<pk>/edit/`; `receiving:receiving_delete` `/receiving/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail penerimaan, tekan **Edit** untuk koreksi. (layar `UI-038-terima-detail`, peran tangkap GUDANG, kotak: Tombol Edit)
  2. Untuk membatalkan, pilih tombol batal dan isi alasan [cek: label tombol]. (layar `UI-038-terima-detail`, peran tangkap GUDANG, kotak: Tabel barang)
- **Gambar**: `UI-038-terima-detail`
- **Hasil yang terlihat**: Perubahan diposting sebagai pembalikan dan transaksi baru; riwayat tetap utuh.
- **Jika gagal**:
  - Pesan/gejala "Stok tidak cukup untuk membalik penerimaan": Barang sudah keluar; koreksi tidak dapat dilakukan [cek: pesan tepat].
- **[cek]**: Label tombol dan pesan saat koreksi/batal belum dibaca rinci (views.py receiving_edit/delete).

#### T-RCV-03 Mengimpor penerimaan dari CSV

- **Tujuan**: Memasukkan banyak baris penerimaan sekaligus lewat CSV dengan pratinjau.
- **Siapa**: Peran bawaan yang memenuhi: Kepala Instalasi, Admin. Hanya superuser aktif atau Kepala dengan skop Persetujuan Penerimaan.
- **Sebelum mulai**: Berkas CSV UTF-8 maksimal 2 MiB sesuai templat; Alasan impor
- **Rute (nama URL dan path)**: `receiving:import_csv` `/receiving/import/`; `receiving:import_csv_template` `/receiving/import/template/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Tekan **Import Penerimaan**. (layar `UI-036-terima-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Penerimaan)
  2. Unduh templat, isi, lalu unggah dan tulis alasan. (layar `UI-039-terima-impor`, peran tangkap KEPALA, kotak: Tautan template CSV)
  3. Tekan **Validasi dan Pratinjau**. (layar `UI-039-terima-impor`, peran tangkap KEPALA, kotak: Tombol Validasi dan Pratinjau)
  4. Periksa pratinjau lalu tekan **Konfirmasi dan Posting Stok** (berlaku 15 menit). (layar `UI-040-terima-impor-pratinjau`, peran tangkap KEPALA, kotak: Tombol Konfirmasi dan Posting Stok)
- **Gambar**: `UI-036-terima-daftar`, `UI-039-terima-impor`, `UI-040-terima-impor-pratinjau`
- **Hasil yang terlihat**: Stok diposting; pesan jumlah dokumen dan baris.
- **Jika gagal**:
  - Pesan/gejala "Berkas lebih dari 2 MiB / bukan UTF-8 / header salah": Gunakan templat.
  - Pesan/gejala "Pratinjau kedaluwarsa": Ulangi validasi (batas 15 menit).

#### T-RCV-04 Menerima barang dari rencana penerimaan (SPJ)

- **Tujuan**: Mencatat kedatangan barang sesuai SPJ yang disetujui, sebagian atau lengkap.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Penerimaan minimal Operasional; izin Django: receiving.add_receiving.
- **Sebelum mulai**: SPJ berstatus Disetujui (rencana penerimaan terbentuk otomatis)
- **Rute (nama URL dan path)**: `receiving:receiving_plan_list` `/receiving/plans/`; `receiving:receiving_plan_detail` `/receiving/plans/<pk>/`; `receiving:receiving_plan_receive` `/receiving/plans/<pk>/receive/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Rencana Penerimaan**, pilih rencana. (layar `UI-041-rencana-daftar`, peran tangkap GUDANG, kotak: Tabel rencana)
  2. Tekan **Terima Barang**. (layar `UI-042-rencana-detail`, peran tangkap GUDANG, kotak: Tombol Terima Barang)
  3. Isi **Kuantitas Diterima**, **Batch/Lot**, **Tanggal Kedaluwarsa**, **Harga Satuan**, dan **Lokasi** tiap baris. (layar `UI-043-rencana-terima`, peran tangkap GUDANG, kotak: Kolom Kuantitas Diterima)
  4. Tekan **Simpan Penerimaan**. (layar `UI-043-rencana-terima`, peran tangkap GUDANG, kotak: Tombol Simpan Penerimaan)
- **Gambar**: `UI-041-rencana-daftar`, `UI-042-rencana-detail`, `UI-043-rencana-terima`
- **Hasil yang terlihat**: Status berubah Diterima Sebagian atau Diterima Lengkap; stok bertambah.
- **Perhatikan**: Rencana manual lama (legacy) tetap dapat diterima; rencana manual baru dialihkan ke form SPJ.
- **Jika gagal**:
  - Pesan/gejala "Kuantitas melebihi sisa rencana": Isi sesuai kolom Sisa Rencana [cek: pesan tepat].

#### T-RCV-05 Menutup sisa rencana penerimaan

- **Tujuan**: Menghentikan sisa barang yang tidak akan datang dengan alasan tercatat.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Penerimaan minimal Operasional; izin Django: receiving.change_receiving.
- **Sebelum mulai**: Rencana berstatus Diterima Sebagian
- **Rute (nama URL dan path)**: `receiving:receiving_plan_close_items` `/receiving/plans/<pk>/close-items/`; `receiving:receiving_plan_close` `/receiving/plans/<pk>/close/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada detail rencana tekan **Tutup Sisa**. (layar `UI-042-rencana-detail`, peran tangkap GUDANG, kotak: Tombol Tutup Sisa)
  2. Centang **Batalkan** pada baris, isi **Alasan Pembatalan**, lalu simpan. (layar `UI-044-rencana-tutup-sisa`, peran tangkap GUDANG, kotak: Kolom Alasan Pembatalan)
- **Gambar**: `UI-042-rencana-detail`, `UI-044-rencana-tutup-sisa`
- **Hasil yang terlihat**: Sisa dibatalkan; rencana ditutup.
- **Perhatikan**: Untuk dokumen dari SPJ, penutupan sisa dilakukan lewat amandemen pengadaan (docs/application_reference.md).
- **Jika gagal**:
  - Pesan/gejala "Alasan wajib diisi bila baris dibatalkan": Isi alasan [cek: pesan tepat].
- **[cek]**: Apakah Tutup Sisa tersedia untuk rencana dari SPJ atau hanya legacy?

### SPJ / Pengadaan (procurement)

#### T-SPJ-01 Membuat dan mengajukan SPJ / pengadaan

- **Tujuan**: Menyusun dokumen pengadaan dan mengajukannya agar nomor internal terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul SPJ / Pengadaan minimal Operasional; izin Django: Kebijakan pengadaan (can_create_contract, can_change_contract).
- **Sebelum mulai**: Supplier dan Sumber Dana tersedia; Nomor Dokumen Eksternal (opsional) dari aplikasi lain
- **Rute (nama URL dan path)**: `procurement:contract_list` `/procurement/`; `procurement:contract_create` `/procurement/create/`; `procurement:contract_submit` `/procurement/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **SPJ / Pengadaan** > **Buat SPJ**. (layar `UI-045-spj-daftar`, peran tangkap GUDANG, kotak: Tombol Buat SPJ)
  2. Pilih supplier dan sumber dana; isi nomor dokumen eksternal bila ada. (layar `UI-046-spj-buat`, peran tangkap GUDANG, kotak: Pilihan supplier)
  3. Isi baris barang, jumlah, dan harga. (layar `UI-046-spj-buat`, peran tangkap GUDANG, kotak: Baris barang)
  4. Tekan **Simpan** (Draft), lalu **Ajukan** dari detail. (layar `UI-046-spj-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
- **Gambar**: `UI-045-spj-daftar`, `UI-046-spj-buat`
- **Hasil yang terlihat**: Draft tersimpan; saat diajukan nomor SPJ internal terbit dan status Diajukan.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin ...": Jabatan tanpa akses SPJ.
- **[cek]**: Label tombol 'Ajukan' di detail SPJ; aturan pembatalan sebelum realisasi.

#### T-SPJ-02 Menyetujui SPJ atau amandemen

- **Tujuan**: Memberi persetujuan sehingga rencana penerimaan terbentuk.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi. Admin atau Kepala (skop Persetujuan) atau Plh. Kepala Instalasi bermodul SPJ. Petugas Gudang tidak dapat menyetujui.
- **Sebelum mulai**: SPJ berstatus Diajukan
- **Rute (nama URL dan path)**: `procurement:contract_approve` `/procurement/<pk>/approve/`; `procurement:amendment_approve` `/procurement/amendments/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail SPJ berstatus Diajukan, periksa isi. (layar `UI-047-spj-detail`, peran tangkap KEPALA, kotak: Tabel barang)
  2. Tekan **Setujui**. (layar `UI-047-spj-detail`, peran tangkap KEPALA, kotak: Tombol Setujui)
- **Gambar**: `UI-047-spj-detail`
- **Hasil yang terlihat**: Status Disetujui; satu rencana penerimaan terbuka terbentuk/ tersinkron; stok belum berubah sampai barang diterima.
- **Jika gagal**:
  - Pesan/gejala "Hanya Admin/Kepala atau pelaksana harian yang dapat menyetujui": Gunakan akun berwenang.
- **[cek]**: Pesan penolakan role gate approval SPJ.

#### T-SPJ-03 Membuat amandemen SPJ, menutup, atau membatalkan SPJ

- **Tujuan**: Mengubah SPJ yang telah disetujui lewat amandemen, atau menutup/membatalkan.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul SPJ / Pengadaan minimal Operasional.
- **Sebelum mulai**: SPJ Disetujui
- **Rute (nama URL dan path)**: `procurement:amendment_create` `/procurement/<pk>/amend/`; `procurement:amendment_submit` `/procurement/amendments/<pk>/submit/`; `procurement:contract_close` `/procurement/<pk>/close/`; `procurement:contract_cancel` `/procurement/<pk>/cancel/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada detail SPJ tekan **Amandemen**; ubah baris atau alasan, simpan, lalu ajukan. (layar `UI-048-spj-amandemen`, peran tangkap GUDANG, kotak: Baris barang)
- **Gambar**: `UI-048-spj-amandemen`
- **Hasil yang terlihat**: Nomor amandemen terbit saat diajukan; setelah disetujui Kepala, rencana penerimaan disinkronkan.
- **Jika gagal**:
  - Pesan/gejala "SPJ hanya dapat dibatalkan selama rencana penerimaan belum dipakai; alasan wajib": Batalkan sebelum ada penerimaan.
- **[cek]**: Teks tombol Tutup dan Batal serta pesan galat pada procurement/views.py.

### Distribusi (distribution)

#### T-DST-01 Membuat distribusi Permintaan Khusus

- **Tujuan**: Menyusun dokumen pengeluaran barang ke fasilitas tanpa melalui LPLPO.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.add_distribution.
- **Sebelum mulai**: Fasilitas tujuan aktif; Stok tersedia pada barang yang diminta
- **Rute (nama URL dan path)**: `distribution:special_request_list` `/distribution/special-requests/`; `distribution:special_request_create` `/distribution/special-requests/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Permintaan Khusus**, tekan **Buat Permintaan Khusus**. (layar `UI-050-dist-khusus-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Permintaan Khusus)
  2. Pilih fasilitas tujuan dan **Petugas** (staf yang menyiapkan). (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Pilihan Fasilitas tujuan)
  3. Tambahkan baris barang, jumlah diminta, dan batch stok. (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Tabel baris barang)
  4. Tekan **Simpan**. (layar `UI-051-dist-khusus-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
- **Gambar**: `UI-050-dist-khusus-daftar`, `UI-051-dist-khusus-buat`
- **Hasil yang terlihat**: Distribusi tersimpan sebagai Draft tanpa nomor dan tanpa mengurangi stok.
- **Jika gagal**:
  - Pesan/gejala "Jumlah melebihi stok tersedia": Kurangi jumlah atau pilih batch lain (tersedia = fisik - reserved).
- **[cek]**: Label kolom formulir distribusi sebagian berbahasa Inggris ('Distribution type', 'Facility', 'Quantity requested').

#### T-DST-02 Menyiapkan dan mengajukan distribusi ke Kepala

- **Tujuan**: Memeriksa dokumen lalu menyatakannya siap, kemudian mengajukannya agar nomor terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.change_distribution. Penyiap adalah petugas yang ditugaskan (kolom Petugas) atau, bila tidak ada, pengguna dengan skop Persetujuan.
- **Sebelum mulai**: Distribusi berstatus Draft atau Ditolak
- **Rute (nama URL dan path)**: `distribution:distribution_prepare` `/distribution/<pk>/prepare/`; `distribution:distribution_submit` `/distribution/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail distribusi Draft, tekan **Siap untuk Diajukan**. (layar `UI-052-dist-detail-draft`, peran tangkap GUDANG, kotak: Tombol Siap untuk Diajukan)
  2. Tekan **Ajukan ke Kepala**. (layar `UI-053-dist-detail-prepared`, peran tangkap GUDANG, kotak: Tombol Ajukan ke Kepala)
- **Gambar**: `UI-052-dist-detail-draft`, `UI-053-dist-detail-prepared`, `UI-049-dist-daftar`
- **Hasil yang terlihat**: Status berubah Siap untuk Diajukan lalu Diajukan; nomor dokumen terbit saat diajukan.
- **Jika gagal**:
  - Pesan/gejala "Distribusi harus berstatus ... (pesan status tidak sesuai)": Muat ulang halaman; status sudah berubah.
- **[cek]**: Pesan galat spesifik di distribution/services.py untuk submit tanpa petugas atau tanpa batch.

#### T-DST-03 Menyetujui atau mengembalikan distribusi

- **Tujuan**: Kepala atau Plh. menyetujui sehingga stok dicadangkan, atau mengembalikan ke petugas.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi; izin Django: distribution.change_distribution + wewenang persetujuan. Admin/Kepala dengan skop Persetujuan Distribusi, atau Plh. Kepala Instalasi bermodul Distribusi.
- **Sebelum mulai**: Distribusi Diajukan
- **Rute (nama URL dan path)**: `distribution:distribution_verify` `/distribution/<pk>/verify/`; `distribution:distribution_reject` `/distribution/<pk>/reject/`; `mobile:distribution_approve` `/mobile/approvals/distributions/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka dokumen Diajukan dan periksa barang serta jumlah. (layar `UI-054-dist-detail-diajukan`, peran tangkap KEPALA, kotak: Tabel barang)
  2. Tekan **Setujui** untuk mencadangkan stok. (layar `UI-054-dist-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Setujui)
  3. Atau tekan **Kembalikan ke Petugas** dan isi alasan. (layar `UI-054-dist-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Kembalikan ke Petugas)
- **Gambar**: `UI-054-dist-detail-diajukan`
- **Hasil yang terlihat**: Status Terverifikasi dan stok tercadangkan (reserved); stok fisik belum berkurang. Bila dikembalikan, status Ditolak.
- **Perhatikan**: Alternatif di ponsel: bab T-MOB-02.
- **Jika gagal**:
  - Pesan/gejala "Stok tidak mencukupi untuk reservasi": Minta petugas mengubah jumlah/batch.
  - Pesan/gejala "Hanya Admin/Kepala atau pelaksana harian berwenang": Gunakan akun berwenang.
- **[cek]**: Teks kolom alasan penolakan (Kembalikan ke Petugas).

#### T-DST-04 Mendistribusikan barang dan mencetak SBBK

- **Tujuan**: Menyatakan barang keluar sehingga stok fisik berkurang dan mencetak Surat Bukti Barang Keluar.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.change_distribution.
- **Sebelum mulai**: Distribusi Terverifikasi
- **Rute (nama URL dan path)**: `distribution:distribution_distribute` `/distribution/<pk>/distribute/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka distribusi Terverifikasi, tekan **Distribusikan**. (layar `UI-055-dist-detail-verified`, peran tangkap GUDANG, kotak: Tombol Distribusikan)
  2. Pada dialog **Konfirmasi Distribusi** tekan **Ya, Distribusikan**. (layar `UI-056-dist-konfirmasi`, peran tangkap GUDANG, kotak: Tombol Ya, Distribusikan)
  3. Tekan **Cetak SBBK** untuk mencetak surat bukti barang keluar. (layar `UI-057-dist-detail-selesai`, peran tangkap GUDANG, kotak: Tombol Cetak SBBK)
- **Gambar**: `UI-055-dist-detail-verified`, `UI-056-dist-konfirmasi`, `UI-057-dist-detail-selesai`
- **Hasil yang terlihat**: Status Didistribusikan; stok fisik berkurang; transaksi keluar tercatat; SBBK dapat dicetak.
- **Jika gagal**:
  - Pesan/gejala "Stok fisik tidak cukup": Periksa stok; koordinasikan dengan Kepala.
- **[cek]**: Nama resmi dokumen SBBK dan isi cetak (templat distribution_print).

#### T-DST-05 Membatalkan, mengembalikan ke Draft, atau menghapus distribusi

- **Tujuan**: Memperbaiki dokumen yang salah selama belum selesai.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.change_distribution / delete_distribution.
- **Sebelum mulai**: Dokumen belum Didistribusikan
- **Rute (nama URL dan path)**: `distribution:distribution_reset_to_draft` `/distribution/<pk>/reset-to-draft/`; `distribution:distribution_step_back` `/distribution/<pk>/step-back/`; `distribution:distribution_delete` `/distribution/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Gunakan **Kembalikan ke Draft** atau **Kembali ke status sebelumnya** sesuai kebutuhan. (layar `UI-053-dist-detail-prepared`, peran tangkap GUDANG, kotak: Kolom status)
  2. Gunakan **Hapus Dokumen** hanya untuk Draft; nomor yang sudah terbit tidak dipakai ulang. (layar `UI-053-dist-detail-prepared`, peran tangkap GUDANG, kotak: Kolom status)
- **Gambar**: `UI-053-dist-detail-prepared`
- **Hasil yang terlihat**: Status berubah atau dokumen dihapus/dibatalkan; reservasi dilepas bila ada.
- **Jika gagal**:
  - Pesan/gejala "Dokumen yang sudah Didistribusikan tidak dapat diubah": Buat dokumen koreksi lewat alur resmi.
- **[cek]**: Aturan tepat langkah mundur dari Terverifikasi (melepas reservasi) dan hapus dokumen bernomor.

#### T-DST-06 Mengimpor distribusi dari CSV

- **Tujuan**: Memasukkan distribusi historis lewat CSV dengan pratinjau.
- **Siapa**: Peran bawaan yang memenuhi: Kepala Instalasi, Admin. Superuser atau Kepala (skop Persetujuan Distribusi) atau Plh. Kepala Instalasi.
- **Sebelum mulai**: CSV UTF-8 maksimal 2 MiB dari templat; Alasan impor
- **Rute (nama URL dan path)**: `distribution:import_csv` `/distribution/import/`; `distribution:import_csv_template` `/distribution/import/template/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Unduh templat, isi, unggah, dan tulis alasan. (layar `UI-058-dist-impor`, peran tangkap KEPALA, kotak: Tautan template CSV)
  2. Tekan **Validasi dan Pratinjau** lalu **Konfirmasi dan Posting Stok** (15 menit). (layar `UI-058-dist-impor`, peran tangkap KEPALA, kotak: Tombol Validasi dan Pratinjau)
- **Gambar**: `UI-058-dist-impor`
- **Hasil yang terlihat**: Distribusi diposting dan stok berkurang.
- **Jika gagal**:
  - Pesan/gejala "Header/ukuran/ stok kurang": Perbaiki CSV dan ulangi.

#### T-DST-07 Membuat distribusi LPLPO manual

- **Tujuan**: Membuat dokumen distribusi bertipe LPLPO tanpa dokumen LPLPO Puskesmas (jalur manual).
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Distribusi minimal Operasional; izin Django: distribution.add_distribution.
- **Sebelum mulai**: Fasilitas dan periode ditentukan
- **Rute (nama URL dan path)**: `distribution:manual_lplpo_create` `/distribution/lplpo/create/`; `distribution:distribution_return_lplpo_to_puskesmas` `/distribution/<pk>/return-lplpo-to-puskesmas/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka formulir distribusi LPLPO manual, pilih fasilitas, isi baris, simpan. (layar `UI-060-dist-lplpo-manual`, peran tangkap GUDANG, kotak: Pilihan fasilitas)
- **Gambar**: `UI-060-dist-lplpo-manual`
- **Hasil yang terlihat**: Distribusi LPLPO Draft tersimpan. Untuk distribusi hasil tinjauan LPLPO, petugas dapat memilih kembalikan ke Puskesmas dengan alasan revisi.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].
- **[cek]**: Kapan jalur manual dipakai dibanding LPLPO biasa; label tombol Kembalikan ke Puskesmas.

#### T-DST-08 Melihat laporan distribusi

- **Tujuan**: Membaca laporan distribusi per jenis (umum, permintaan khusus, alokasi, LPLPO).
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `distribution:distribution_report` `/distribution/report/`; `distribution:distribution_report_special_request` `/distribution/report/special-requests/`; `distribution:distribution_report_allocation` `/distribution/report/allocation/`; `distribution:distribution_report_lplpo` `/distribution/report/lplpo/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pilih periode dan jenis, lalu baca tabel. (layar `UI-059-dist-laporan`, peran tangkap KEPALA, kotak: Tabel laporan)
- **Gambar**: `UI-059-dist-laporan`
- **Hasil yang terlihat**: Laporan tampil.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].

### Alokasi (allocation)

#### T-ALK-01 Membuat alokasi barang ke banyak Puskesmas

- **Tujuan**: Membagi barang tertentu ke beberapa fasilitas dalam satu dokumen lewat wizard 4 langkah.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Alokasi minimal Operasional; izin Django: allocation.add_allocation.
- **Sebelum mulai**: Stok tersedia; Fasilitas tujuan aktif
- **Rute (nama URL dan path)**: `allocation:allocation_list` `/allocation/`; `allocation:allocation_create` `/allocation/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Alokasi** > **Buat Alokasi**. (layar `UI-061-alokasi-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Alokasi)
  2. Langkah 1 **Info Umum**: isi tanggal dan sumber dana. (layar `UI-062-alokasi-langkah1`, peran tangkap GUDANG, kotak: Kolom tanggal)
  3. Langkah 2 **Pilih Item**: pilih barang. (layar `UI-063-alokasi-langkah2`, peran tangkap GUDANG, kotak: Daftar pilihan barang)
  4. Langkah 3 **Alokasi per Fasilitas**: isi jumlah tiap fasilitas. (layar `UI-064-alokasi-langkah3`, peran tangkap GUDANG, kotak: Matriks alokasi)
  5. Langkah 4 **Review & Simpan**: periksa dan tekan **Simpan**. (layar `UI-065-alokasi-langkah4`, peran tangkap GUDANG, kotak: Tombol Simpan)
- **Gambar**: `UI-061-alokasi-daftar`, `UI-062-alokasi-langkah1`, `UI-063-alokasi-langkah2`, `UI-064-alokasi-langkah3`, `UI-065-alokasi-langkah4`
- **Hasil yang terlihat**: Alokasi Draft tersimpan tanpa nomor.
- **Jika gagal**:
  - Pesan/gejala "Total alokasi melebihi stok tersedia": Kurangi jumlah.
- **[cek]**: Aturan validasi matriks (allocation/AGENTS.md) dan pesan galat tepat.

#### T-ALK-02 Mengajukan, menyetujui, atau menolak alokasi

- **Tujuan**: Mengajukan alokasi dan memutuskan persetujuannya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang. Mengajukan: operasional Alokasi. Menyetujui/menolak: skop Persetujuan (Kepala/Admin) atau Plh.
- **Sebelum mulai**: Alokasi Draft/Diajukan
- **Rute (nama URL dan path)**: `allocation:allocation_submit` `/allocation/<pk>/submit/`; `allocation:allocation_approve` `/allocation/<pk>/approve/`; `allocation:allocation_reject` `/allocation/<pk>/reject/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Petugas menekan **Ajukan** pada detail alokasi (nomor terbit). (layar `UI-066-alokasi-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ajukan)
  2. Kepala memeriksa matriks lalu menekan **Setujui**. (layar `UI-067-alokasi-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Setujui)
  3. Atau **Tolak**; alokasi kembali ke Draft. (layar `UI-067-alokasi-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Tolak)
- **Gambar**: `UI-066-alokasi-detail-draft`, `UI-067-alokasi-detail-diajukan`
- **Hasil yang terlihat**: Disetujui: distribusi anak per Puskesmas dibuat berstatus Terverifikasi dengan nomor tersendiri. Ditolak: kembali Draft.
- **Jika gagal**:
  - Pesan/gejala "Hanya pemegang wewenang persetujuan": Gunakan akun Kepala atau Plh.
- **[cek]**: Label tombol Tolak dan Ajukan pada template.

#### T-ALK-03 Menyiapkan dan menyerahkan distribusi anak alokasi

- **Tujuan**: Menyelesaikan pengiriman tiap Puskesmas dari alokasi yang disetujui.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Alokasi minimal Operasional; izin Django: allocation.change_allocation.
- **Sebelum mulai**: Alokasi Disetujui
- **Rute (nama URL dan path)**: `allocation:allocation_distribution_prepare` `/allocation/<pk>/distributions/<dist_pk>/prepare/`; `allocation:allocation_distribution_deliver` `/allocation/<pk>/distributions/<dist_pk>/deliver/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pada daftar distribusi anak, tekan **Siapkan** untuk satu Puskesmas. (layar `UI-068-alokasi-detail-anak`, peran tangkap GUDANG, kotak: Tombol Siapkan)
  2. Setelah barang dikirim tekan **Distribusikan**. (layar `UI-068-alokasi-detail-anak`, peran tangkap GUDANG, kotak: Daftar distribusi anak)
- **Gambar**: `UI-068-alokasi-detail-anak`
- **Hasil yang terlihat**: Anak berstatus Didistribusikan, stok berkurang; alokasi menjadi Sebagian Terpenuhi atau Terpenuhi.
- **Jika gagal**:
  - Pesan/gejala "Stok kurang saat distribusi": Lakukan opname/penyesuaian lewat alur resmi.
- **[cek]**: Label tombol serah di halaman detail alokasi; apakah dibuat di mobile (tidak: anak alokasi dikecualikan dari mobile).

#### T-ALK-04 Mengembalikan, mereset, atau menghapus alokasi

- **Tujuan**: Memperbaiki alokasi yang belum selesai.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang; syarat modul Alokasi minimal Operasional.
- **Sebelum mulai**: Alokasi belum Terpenuhi
- **Rute (nama URL dan path)**: `allocation:allocation_step_back` `/allocation/<pk>/step-back/`; `allocation:allocation_reset_to_draft` `/allocation/<pk>/reset-to-draft/`; `allocation:allocation_delete` `/allocation/<pk>/delete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Gunakan tombol kembali status atau hapus pada detail sesuai status. (layar `UI-066-alokasi-detail-draft`, peran tangkap GUDANG, kotak: Tombol Edit)
- **Gambar**: `UI-066-alokasi-detail-draft`
- **Hasil yang terlihat**: Status mundur/ dokumen dihapus.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].
- **[cek]**: Syarat tepat tiap tombol mundur dan hapus.

### Recall / Retur (recall)

#### T-RCL-01 Membuat dan mengajukan recall / retur

- **Tujuan**: Mencatat penarikan barang dari stok (mis. mutu) dan mengajukannya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Recall / Retur minimal Operasional; izin Django: recall.add_recall.
- **Sebelum mulai**: Stok barang/batch ada
- **Rute (nama URL dan path)**: `recall:recall_list` `/recall/`; `recall:recall_create` `/recall/create/`; `recall:recall_submit` `/recall/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Recall / Retur** > **Buat Recall**. (layar `UI-069-recall-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Recall)
  2. Isi jenis, alasan, dan baris barang. (layar `UI-070-recall-buat`, peran tangkap GUDANG, kotak: Pilihan jenis recall)
  3. Tekan **Simpan**. (layar `UI-070-recall-buat`, peran tangkap GUDANG, kotak: Tombol Simpan)
  4. Tekan **Ajukan**; nomor recall terbit. (layar `UI-071-recall-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ajukan)
- **Gambar**: `UI-069-recall-daftar`, `UI-070-recall-buat`, `UI-071-recall-detail-draft`
- **Hasil yang terlihat**: Status Diajukan dengan nomor.
- **Jika gagal**:
  - Pesan/gejala "Jumlah melebihi stok": Kurangi.
- **[cek]**: Pilihan jenis recall (Recall vs Retur) dan istilah untuk awam; kalimat awam bukan nasihat medis.

#### T-RCL-02 Memverifikasi recall dan menandainya selesai

- **Tujuan**: Memverifikasi (stok berkurang) dan menutup recall.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi; syarat modul Recall / Retur minimal Persetujuan; izin Django: recall.change_recall. Skop Persetujuan Recall saja (tidak ada pengganti Plh.).
- **Sebelum mulai**: Recall Diajukan
- **Rute (nama URL dan path)**: `recall:recall_verify` `/recall/<pk>/verify/`; `recall:recall_complete` `/recall/<pk>/complete/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Periksa barang lalu tekan **Verifikasi**. (layar `UI-072-recall-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Verifikasi)
  2. Setelah proses fisik selesai, tekan **Tandai Selesai**. (layar `UI-073-recall-detail-verifikasi`, peran tangkap GUDANG, kotak: Tombol Tandai Selesai)
- **Gambar**: `UI-072-recall-detail-diajukan`, `UI-073-recall-detail-verifikasi`
- **Hasil yang terlihat**: Verifikasi mengurangi stok (transaksi keluar); status Selesai. Recall terverifikasi tidak dapat mundur.
- **Jika gagal**:
  - Pesan/gejala "Stok tidak mencukupi": Periksa stok.
- **[cek]**: Apakah Admin juga dapat menandai Selesai (OPERATE).

### Kedaluwarsa (expired)

#### T-EXP-01 Memantau barang mendekati kedaluwarsa

- **Tujuan**: Menemukan batch yang sudah atau akan kedaluwarsa dan membuat dokumen darinya.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang, Auditor; syarat modul Kadaluarsa minimal Lihat; izin Django: expired.view_expired.
- **Sebelum mulai**: Stok bertanggal kedaluwarsa
- **Rute (nama URL dan path)**: `expired:expired_alerts` `/expired/alerts/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Pemantauan Kedaluwarsa** (cakrawala 90 hari). (layar `UI-074-exp-pantau`, peran tangkap GUDANG, kotak: Tabel batch)
  2. Centang batch yang akan diproses lalu tekan **Buat Dokumen dari Pilihan**. (layar `UI-074-exp-pantau`, peran tangkap GUDANG, kotak: Tombol Buat Dokumen dari Pilihan)
- **Gambar**: `UI-074-exp-pantau`
- **Hasil yang terlihat**: Dokumen kedaluwarsa Draft dibuat dari pilihan.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].
- **[cek]**: Filter pada expired_alerts belum dibaca.

#### T-EXP-02 Membuat dan mengajukan dokumen barang kedaluwarsa

- **Tujuan**: Mendokumentasikan barang kedaluwarsa sebelum dikeluarkan dari stok.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Kadaluarsa minimal Operasional; izin Django: expired.add_expired.
- **Sebelum mulai**: Stok kedaluwarsa tercatat
- **Rute (nama URL dan path)**: `expired:expired_create` `/expired/create/`; `expired:expired_submit` `/expired/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Kedaluwarsa** > **Buat Dokumen**. (layar `UI-075-exp-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Dokumen)
  2. Isi tanggal laporan dan baris stok; simpan. (layar `UI-076-exp-buat`, peran tangkap GUDANG, kotak: Baris barang)
  3. Tekan **Ajukan**; nomor terbit. (layar `UI-077-exp-detail-draft`, peran tangkap GUDANG, kotak: Tombol Ajukan)
- **Gambar**: `UI-075-exp-daftar`, `UI-076-exp-buat`, `UI-077-exp-detail-draft`
- **Hasil yang terlihat**: Dokumen Diajukan.
- **Jika gagal**:
  - Pesan/gejala "Jumlah melebihi stok": Kurangi.

#### T-EXP-03 Memverifikasi dan menandai dimusnahkan

- **Tujuan**: Mengeluarkan barang kedaluwarsa dari stok lalu mencatat pemusnahan.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang. Verifikasi: Admin/Kepala skop Persetujuan atau Plh. Tandai Dimusnahkan: operasional Kedaluwarsa.
- **Sebelum mulai**: Dokumen Diajukan
- **Rute (nama URL dan path)**: `expired:expired_verify` `/expired/<pk>/verify/`; `expired:expired_dispose` `/expired/<pk>/dispose/`; `mobile:expired_approve` `/mobile/approvals/expired/<pk>/approve/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Kepala memeriksa lalu menekan **Verifikasi**; stok berkurang. (layar `UI-078-exp-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Verifikasi)
  2. Petugas menekan **Tandai Dimusnahkan** setelah pemusnahan fisik. (layar `UI-079-exp-detail-verified`, peran tangkap GUDANG, kotak: Tombol Tandai Dimusnahkan)
- **Gambar**: `UI-078-exp-detail-diajukan`, `UI-079-exp-detail-verified`
- **Hasil yang terlihat**: Verifikasi: transaksi keluar tercatat. Status akhir 'Keluar dari Stock' (DISPOSED).
- **Perhatikan**: Alternatif di ponsel: T-MOB-02.
- **Jika gagal**:
  - Pesan/gejala "Tidak dapat dikembalikan ke Draft setelah verifikasi": Koreksi lewat alur resmi.
- **[cek]**: Label status DISPOSED tampil 'Keluar dari Stock'; sebutkan pada panduan dan konfirmasi dengan pemilik.

#### T-EXP-04 Membaca laporan audit kedaluwarsa

- **Tujuan**: Melihat riwayat dokumen kedaluwarsa untuk audit, dengan CSV dan cetak.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang, Auditor; syarat modul Kadaluarsa minimal Lihat; izin Django: expired.view_expired.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `expired:expired_audit_report` `/expired/audit-report/`; `expired:expired_print` `/expired/<pk>/print/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka laporan audit; saring bila perlu. (layar `UI-080-exp-audit`, peran tangkap AUDITOR, kotak: Tabel laporan)
  2. Unduh **CSV** atau **Cetak**. (layar `UI-080-exp-audit`, peran tangkap AUDITOR, kotak: Tombol CSV)
- **Gambar**: `UI-080-exp-audit`
- **Hasil yang terlihat**: Laporan tampil dan dapat diunduh.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].

### Stock Opname IFK (stock_opname)

#### T-OPN-01 Membuat dan memulai stock opname IFK

- **Tujuan**: Menyiapkan hitung fisik gudang dan membekukan stok sistem sebagai pembanding.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Stock Opname minimal Operasional; izin Django: stock_opname.add_stockopname, change_stockopname.
- **Sebelum mulai**: Lokasi gudang dan jadwal hitung
- **Rute (nama URL dan path)**: `stock_opname:opname_create` `/stock-opname/create/`; `stock_opname:opname_start` `/stock-opname/<pk>/start/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stock Opname** > **Buat Opname**. (layar `UI-081-opn-daftar`, peran tangkap GUDANG, kotak: Tombol Buat Opname)
  2. Isi periode dan lokasi; simpan. (layar `UI-082-opn-buat`, peran tangkap GUDANG, kotak: Kolom periode)
  3. Tekan **Mulai Opname**; sistem mengambil foto stok dan menerbitkan nomor. (layar `UI-083-opn-detail-draft`, peran tangkap GUDANG, kotak: Tombol Mulai Opname)
- **Gambar**: `UI-081-opn-daftar`, `UI-082-opn-buat`, `UI-083-opn-detail-draft`
- **Hasil yang terlihat**: Status Sedang Berjalan; nomor terbit; baris stok sistem terisi.
- **Jika gagal**:
  - Pesan/gejala "Opname lain berjalan pada lokasi sama": Selesaikan dahulu [cek].
- **[cek]**: Aturan duplikat opname per lokasi/periode.

#### T-OPN-02 Memasukkan hasil hitung fisik

- **Tujuan**: Mengisi hasil hitung per barang/batch.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang; syarat modul Stock Opname minimal Operasional; izin Django: stock_opname.change_stockopnameitem.
- **Sebelum mulai**: Opname Sedang Berjalan
- **Rute (nama URL dan path)**: `stock_opname:opname_input` `/stock-opname/<pk>/input/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Tekan **Input Hitung**. (layar `UI-085-opn-detail-berjalan`, peran tangkap GUDANG, kotak: Tombol Input Hitung)
  2. Isi **Hitung Fisik** tiap baris lalu **Simpan**. (layar `UI-084-opn-input`, peran tangkap GUDANG, kotak: Kolom Hitung Fisik)
- **Gambar**: `UI-085-opn-detail-berjalan`, `UI-084-opn-input`
- **Hasil yang terlihat**: Hitungan tersimpan; selisih tampil di detail.
- **Jika gagal**:
  - Pesan/gejala "Nilai harus bilangan tidak negatif": Perbaiki angka.

#### T-OPN-03 Menyelesaikan opname dan mencetak laporan selisih

- **Tujuan**: Menutup hitung; selisih membutuhkan persetujuan Kepala; stok tidak berubah otomatis.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Petugas Gudang. Tanpa selisih: operasional Stock Opname. Dengan selisih: skop Persetujuan (Kepala/Admin) atau Plh.
- **Sebelum mulai**: Hitung fisik lengkap
- **Rute (nama URL dan path)**: `stock_opname:opname_complete` `/stock-opname/<pk>/complete/`; `stock_opname:opname_print` `/stock-opname/<pk>/print/`; `stock_opname:opname_report_print` `/stock-opname/<pk>/report/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Tekan **Selesaikan**. (layar `UI-085-opn-detail-berjalan`, peran tangkap GUDANG, kotak: Tombol Selesaikan)
  2. Cetak dengan **Cetak Opname** atau **Cetak Selisih**. (layar `UI-086-opn-detail-selesai`, peran tangkap KEPALA, kotak: Tombol Cetak Selisih)
- **Gambar**: `UI-085-opn-detail-berjalan`, `UI-086-opn-detail-selesai`
- **Hasil yang terlihat**: Status Selesai. Penyesuaian stok TIDAK dibuat otomatis: tindak lanjut selisih lewat alur resmi lain.
- **Perhatikan**: Opname IFK tidak menyesuaikan stok atau ledger (stock_opname/AGENTS.md).
- **Jika gagal**:
  - Pesan/gejala "Selisih memerlukan persetujuan Kepala": Minta Kepala/Plh. menyelesaikan.
- **[cek]**: Bagaimana selisih ditindaklanjuti setelah opname (prosedur luar aplikasi?).

### Puskesmas (puskesmas)

#### T-PKM-01 Mengelola Poli/Pustu (subunit) Puskesmas

- **Tujuan**: Mendaftarkan ruang tindakan atau pustu yang tercatat dalam pemakaian.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Operator Puskesmas; syarat modul Permintaan Puskesmas minimal Operasional; izin Django: puskesmas.add_puskesmassubunit. Terbatas pada fasilitas akun sendiri (non-superuser).
- **Sebelum mulai**: Akun terhubung ke Puskesmas aktif
- **Rute (nama URL dan path)**: `puskesmas:subunit_list` `/puskesmas/subunit/`; `puskesmas:subunit_create` `/puskesmas/subunit/buat/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Poli/Pustu Puskesmas** > tambah. (layar `UI-099-pkm-subunit-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Tambah)
  2. Isi nama dan jenis (Ruang Tindakan atau Puskesmas Pembantu) lalu **Simpan**. (layar `UI-100-pkm-subunit-buat`, peran tangkap PUSKESMAS, kotak: Pilihan Jenis)
- **Gambar**: `UI-099-pkm-subunit-daftar`, `UI-100-pkm-subunit-buat`
- **Hasil yang terlihat**: Subunit muncul pada daftar dan dapat dipakai pada pemakaian.
- **Jika gagal**:
  - Pesan/gejala "Nama duplikat atau fasilitas belum terhubung": Hubungi administrator.
- **[cek]**: Pesan galat subunit.

#### T-PKM-02 Membuat dan mengajukan Permintaan Barang Puskesmas

- **Tujuan**: Meminta barang ke Instalasi di luar siklus LPLPO.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Operator Puskesmas; syarat modul Permintaan Puskesmas minimal Operasional; izin Django: puskesmas.add_puskesmasrequest. Terbatas pada fasilitas sendiri.
- **Sebelum mulai**: Akun terhubung ke Puskesmas aktif
- **Rute (nama URL dan path)**: `puskesmas:request_list` `/puskesmas/permintaan/`; `puskesmas:request_create` `/puskesmas/permintaan/buat/`; `puskesmas:request_submit` `/puskesmas/permintaan/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Permintaan Barang** > **Buat Permintaan**. (layar `UI-101-pkm-minta-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Buat Permintaan)
  2. Isi baris barang dan jumlah; **Simpan**. (layar `UI-102-pkm-minta-buat`, peran tangkap PUSKESMAS, kotak: Baris barang)
  3. Tekan **Ajukan**. (layar `UI-103-pkm-minta-detail-draft`, peran tangkap PUSKESMAS, kotak: Tombol Ajukan)
- **Gambar**: `UI-101-pkm-minta-daftar`, `UI-102-pkm-minta-buat`, `UI-103-pkm-minta-detail-draft`
- **Hasil yang terlihat**: Status Diajukan dan menunggu persetujuan Kepala.
- **Perhatikan**: Dapat mengembalikan Draft lewat 'reset-draft' sebelum diproses [cek].
- **Jika gagal**:
  - Pesan/gejala "Permintaan kosong atau jumlah tidak valid": Isi sedikitnya satu baris.
- **[cek]**: Label tombol 'Ajukan' dan pesan galat permintaan.

#### T-PKM-03 Menyetujui atau menolak Permintaan Barang

- **Tujuan**: Kepala menyetujui sehingga distribusi Permintaan Khusus Draft dibuat.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi; syarat modul Permintaan Puskesmas minimal Persetujuan; izin Django: puskesmas.change_puskesmasrequest.
- **Sebelum mulai**: Permintaan Diajukan
- **Rute (nama URL dan path)**: `puskesmas:request_approve` `/puskesmas/permintaan/<pk>/approve/`; `puskesmas:request_reject` `/puskesmas/permintaan/<pk>/reject/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Periksa isi permintaan. (layar `UI-104-pkm-minta-detail-diajukan`, peran tangkap KEPALA, kotak: Tabel barang)
  2. Tekan **Setujui Permintaan** atau **Tolak** (alasan). (layar `UI-104-pkm-minta-detail-diajukan`, peran tangkap KEPALA, kotak: Tombol Setujui Permintaan)
  3. Tekan **Lihat Distribusi** untuk melanjutkan di T-DST-02. (layar `UI-105-pkm-minta-detail-setuju`, peran tangkap KEPALA, kotak: Tombol Lihat Distribusi)
- **Gambar**: `UI-104-pkm-minta-detail-diajukan`, `UI-105-pkm-minta-detail-setuju`
- **Hasil yang terlihat**: Disetujui: distribusi Permintaan Khusus Draft dibuat untuk Puskesmas. Ditolak: status Ditolak dengan alasan.
- **Jika gagal**:
  - Pesan/gejala "Hanya pemegang wewenang persetujuan modul Permintaan Puskesmas": Gunakan akun Kepala/Plh.
- **[cek]**: Label tombol Tolak dan kolom alasan.

#### T-PKM-04 Mengonfirmasi penerimaan barang di Puskesmas

- **Tujuan**: Mengecek barang yang tiba dan menyimpan konfirmasi; hanya yang terkonfirmasi masuk ke penerimaan LPLPO.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Operator Puskesmas; syarat modul Permintaan Puskesmas minimal Operasional; izin Django: puskesmas.add_puskesmasreceiptconfirmation.
- **Sebelum mulai**: Distribusi dari Instalasi sudah Didistribusikan
- **Rute (nama URL dan path)**: `puskesmas:receiving_list` `/puskesmas/penerimaan/`; `puskesmas:receiving_create` `/puskesmas/penerimaan/buat/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Konfirmasi Penerimaan** > buat baru. (layar `UI-106-pkm-terima-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Buat Konfirmasi)
  2. Tekan **Muat Checklist** untuk memuat barang dari distribusi. (layar `UI-107-pkm-terima-buat`, peran tangkap PUSKESMAS, kotak: Tombol Muat Checklist)
  3. Isi jumlah yang benar-benar diterima. (layar `UI-107-pkm-terima-buat`, peran tangkap PUSKESMAS, kotak: Daftar checklist)
  4. Tekan **Simpan Draft** untuk menyimpan sementara, atau **Simpan Konfirmasi** untuk menyelesaikan. (layar `UI-107-pkm-terima-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan Konfirmasi)
- **Gambar**: `UI-106-pkm-terima-daftar`, `UI-107-pkm-terima-buat`
- **Hasil yang terlihat**: Status Terkonfirmasi; stok digital Puskesmas bertambah dan masuk penerimaan LPLPO.
- **Jika gagal**:
  - Pesan/gejala "Jumlah melebihi kiriman/ checklist kosong": Muat ulang checklist.
- **[cek]**: Pesan galat tepat konfirmasi.

#### T-PKM-05 Mencatat pemakaian rinci dan memfinalisasi bulan

- **Tujuan**: Mengisi pemakaian harian per subunit lalu mengunci bulan agar dapat dipakai LPLPO.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Operator Puskesmas; syarat modul Permintaan Puskesmas minimal Operasional; izin Django: puskesmas.add_puskesmasconsumption, change_.
- **Sebelum mulai**: Saldo awal terverifikasi (T-PKM-06); Finalisasi dilakukan pada hari terakhir bulan; Cakupan kedaluwarsa lengkap
- **Rute (nama URL dan path)**: `puskesmas:consumption_list` `/puskesmas/pemakaian/`; `puskesmas:consumption_create` `/puskesmas/pemakaian/buat/`; `puskesmas:consumption_finalize` `/puskesmas/pemakaian/<pk>/finalisasi/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Input Pemakaian** > **Buat Dokumen**. (layar `UI-108-pkm-pakai-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Buat Dokumen)
  2. Tekan **Muat Matriks** untuk menampilkan barang dan subunit. (layar `UI-109-pkm-pakai-detail`, peran tangkap PUSKESMAS, kotak: Tombol Muat Matriks)
  3. Isi jumlah pemakaian dan simpan. (layar `UI-109-pkm-pakai-detail`, peran tangkap PUSKESMAS, kotak: Matriks pemakaian)
  4. Setelah lengkap pada akhir bulan, tekan **Finalisasi**. (layar `UI-109-pkm-pakai-detail`, peran tangkap PUSKESMAS, kotak: Tombol Finalisasi)
- **Gambar**: `UI-108-pkm-pakai-daftar`, `UI-109-pkm-pakai-detail`
- **Hasil yang terlihat**: Pemakaian bulan terkunci (final) dan dapat dipakai LPLPO.
- **Jika gagal**:
  - Pesan/gejala "Saldo awal belum terverifikasi": Selesaikan T-PKM-06.
  - Pesan/gejala "Belum hari terakhir bulan / cakupan kedaluwarsa belum lengkap": Tunggu atau lengkapi T-PKM-07.
- **[cek]**: Pesan galat finalisasi tepat; aturan perubahan setelah finalisasi (revisi).

#### T-PKM-06 Menyiapkan dan memverifikasi saldo awal Puskesmas

- **Tujuan**: Memasukkan stok awal Puskesmas lewat CSV, lalu diperiksa petugas Gudang yang berbeda sebelum diposting.
- **Siapa**: Peran bawaan yang memenuhi: Petugas Gudang, Admin. Penyusun dan peninjau: superuser atau Petugas Gudang dengan skop LPLPO operasional ke atas; penyusun dan peninjau harus orang berbeda. Kepala hanya melihat.
- **Sebelum mulai**: Puskesmas aktif belum punya saldo awal terverifikasi; Berkas CSV dari templat; Dua petugas berbeda
- **Rute (nama URL dan path)**: `puskesmas:opening_list` `/puskesmas/saldo-awal/`; `puskesmas:opening_template` `/puskesmas/saldo-awal/template/`; `puskesmas:opening_create` `/puskesmas/saldo-awal/buat/`; `puskesmas:opening_detail` `/puskesmas/saldo-awal/<pk>/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Saldo Awal Puskesmas**, tekan **Siapkan Saldo Awal Pertama**. (layar `UI-114-pkm-saldo-list`, peran tangkap GUDANG, kotak: Tombol Siapkan Saldo Awal Pertama)
  2. Tekan **Unduh template CSV**, isi, lalu unggah. (layar `UI-115-pkm-saldo-buat`, peran tangkap GUDANG, kotak: Tombol Unduh template CSV)
  3. Tekan **Validasi dan Pratinjau**. (layar `UI-115-pkm-saldo-buat`, peran tangkap GUDANG, kotak: Tombol Validasi dan Pratinjau)
  4. Periksa pratinjau lalu tekan **Ajukan untuk Verifikasi** (pratinjau kedaluwarsa 24 jam). (layar `UI-116-pkm-saldo-pratinjau`, peran tangkap GUDANG, kotak: Tombol Ajukan untuk Verifikasi)
  5. Peninjau berbeda menekan **Verifikasi dan Posting** atau **Tolak Pengajuan**. (layar `UI-117-pkm-saldo-verif`, peran tangkap GUDANG, kotak: Tombol Verifikasi dan Posting)
- **Gambar**: `UI-114-pkm-saldo-list`, `UI-115-pkm-saldo-buat`, `UI-116-pkm-saldo-pratinjau`, `UI-117-pkm-saldo-verif`
- **Hasil yang terlihat**: Saldo awal Diposting; stok dan jurnal Puskesmas bertambah; Puskesmas dapat memfinalisasi pemakaian.
- **Perhatikan**: Status: Pratinjau, Menunggu verifikasi, Ditolak, Diposting, Dibatalkan.
- **Jika gagal**:
  - Pesan/gejala "Penyusun dan peninjau sama": Gunakan akun lain.
  - Pesan/gejala "Pratinjau kedaluwarsa": Unggah ulang (24 jam).
  - Pesan/gejala "Puskesmas sudah punya saldo awal": Gunakan alur adopsi/koreksi [cek].
- **[cek]**: Pesan galat tepat tiap status; pembatalan oleh siapa.

#### T-PKM-07 Mencatat penarikan barang kedaluwarsa di Puskesmas

- **Tujuan**: Mengurangi stok Puskesmas atas barang kedaluwarsa sesuai lapisan dan tanggal, dengan jejak revisi.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Operator Puskesmas; syarat modul Permintaan Puskesmas minimal Operasional; izin Django: puskesmas.add_puskesmasexpiry.
- **Sebelum mulai**: Tanggal penarikan tercakup saldo awal terverifikasi; Tanggal bukan masa depan
- **Rute (nama URL dan path)**: `puskesmas:expiry_list` `/puskesmas/kedaluwarsa/`; `puskesmas:expiry_create` `/puskesmas/kedaluwarsa/buat/`; `puskesmas:expiry_edit` `/puskesmas/kedaluwarsa/<pk>/koreksi/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Kedaluwarsa**, tekan **Catat penarikan**. (layar `UI-110-pkm-kdl-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Catat penarikan)
  2. Isi tanggal penarikan dan jumlah pada lapisan yang kedaluwarsa. (layar `UI-111-pkm-kdl-buat`, peran tangkap PUSKESMAS, kotak: Kolom tanggal penarikan)
  3. Tekan **Simpan dan kurangi stok**. (layar `UI-111-pkm-kdl-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan dan kurangi stok)
  4. Untuk koreksi, buka dokumen, isi alasan, tekan **Koreksi / batalkan dengan alasan**. (layar `UI-112-pkm-kdl-koreksi`, peran tangkap PUSKESMAS, kotak: Tombol Koreksi / batalkan dengan alasan)
- **Gambar**: `UI-110-pkm-kdl-daftar`, `UI-111-pkm-kdl-buat`, `UI-112-pkm-kdl-koreksi`
- **Hasil yang terlihat**: Stok berkurang; laporan terdampak disimpan dengan jejak revisi.
- **Jika gagal**:
  - Pesan/gejala "Tanggal penarikan harus tanggal aktual, tidak boleh di masa depan.": Gunakan tanggal hari ini atau lampau.
  - Pesan/gejala "Tanggal penarikan belum tercakup saldo awal terverifikasi.": Selesaikan T-PKM-06.
  - Pesan/gejala "LPLPO terdampak sudah diajukan; kembalikan melalui alur berwenang dahulu.": Minta PIC menolak LPLPO.
  - Pesan/gejala "Jumlah penarikan melebihi saldo jurnal lapisan.": Kurangi jumlah.

#### T-PKM-08 Memeriksa stok Puskesmas sendiri

- **Tujuan**: Mengecek stok digital fasilitas sendiri.
- **Siapa**: Peran bawaan yang memenuhi: Operator Puskesmas. Hanya jabatan Operator Puskesmas (halaman cek mandiri).
- **Sebelum mulai**: Saldo awal terverifikasi
- **Rute (nama URL dan path)**: `puskesmas:stock_current` `/puskesmas/stok/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stok Puskesmas**. (layar `UI-113-pkm-stok`, peran tangkap PUSKESMAS, kotak: Tabel stok)
- **Gambar**: `UI-113-pkm-stok`
- **Hasil yang terlihat**: Stok per barang/batch tampil dari jurnal.
- **Jika gagal**:
  - Pesan/gejala "Fasilitas belum terhubung": Hubungi administrator.
- **[cek]**: Isi kolom halaman.

#### T-PKM-09 Menghitung Stock Opname Puskesmas dan menutup hasil

- **Tujuan**: Menghitung fisik per lokasi pada batas bulan, membandingkan dengan stok digital, dan menutup hitungan.
- **Siapa**: Peran bawaan yang memenuhi: Operator Puskesmas. Operator fasilitas sendiri; penutupan dengan selisih terbuka hanya oleh peninjau Gudang yang ditugaskan (OpnameAuthority).
- **Sebelum mulai**: Periode hitung sudah dimulai; Saldo awal terverifikasi
- **Rute (nama URL dan path)**: `puskesmas:opname_list` `/puskesmas/stock-opname/`; `puskesmas:opname_start` `/puskesmas/stock-opname/mulai/`; `puskesmas:opname_detail` `/puskesmas/stock-opname/<pk>/`; `puskesmas:opname_location` `/puskesmas/stock-opname/<pk>/lokasi/<key>/`; `puskesmas:opname_observation` `/puskesmas/stock-opname/<pk>/lokasi/<key>/barang/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Stock Opname Puskesmas**, tekan **Mulai hitung**. (layar `UI-118-pkm-opn-daftar`, peran tangkap PUSKESMAS, kotak: Tombol Mulai hitung)
  2. Pilih tahun dan bulan, lalu **Simpan**. (layar `UI-119-pkm-opn-mulai`, peran tangkap PUSKESMAS, kotak: Pilihan bulan)
  3. Pada detail, buka tiap lokasi di **Cakupan lokasi**. (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Cakupan lokasi)
  4. Tekan **Tambah hasil hitung**. (layar `UI-121-pkm-opn-lokasi`, peran tangkap PUSKESMAS, kotak: Tombol Tambah hasil hitung)
  5. Isi barang, jumlah terhitung, dan kondisi; **Simpan**. (layar `UI-122-pkm-opn-barang`, peran tangkap PUSKESMAS, kotak: Kolom jumlah terhitung)
  6. Tekan **Simpan lokasi**. (layar `UI-121-pkm-opn-lokasi`, peran tangkap PUSKESMAS, kotak: Tombol Simpan lokasi)
  7. Bila tidak ada hambatan, tekan **Tutup hasil hitung**. (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Tombol Tutup hasil hitung)
- **Gambar**: `UI-118-pkm-opn-daftar`, `UI-119-pkm-opn-mulai`, `UI-120-pkm-opn-detail`, `UI-121-pkm-opn-lokasi`, `UI-122-pkm-opn-barang`
- **Hasil yang terlihat**: Hitungan ditutup; revisi dapat dicetak. Selisih terbuka menahan LPLPO sampai diselesaikan.
- **Jika gagal**:
  - Pesan/gejala "Waktu penghitungan aktual diperlukan.": Isi waktu hitung.
  - Pesan/gejala "Jurnal berubah. Tinjau perbandingan terbaru sebelum menutup hitungan.": Muat ulang perbandingan.
  - Pesan/gejala "Selisih terbuka hanya dapat ditutup oleh peninjau Gudang yang ditugaskan.": Minta peninjau Gudang.
  - Pesan/gejala "Buat dan rekonsiliasi Stock Opname bulan ini sebelum melanjutkan LPLPO.": Selesaikan opname sebelum LPLPO.
- **[cek]**: Label tombol 'Tutup hasil hitung' dan alur status COUNTING/CLOSED_OPEN/RECONCILED perlu dicek di layar. | Apakah opname Puskesmas wajib untuk setiap LPLPO atau hanya sesudah aktivasi (opname_lplpo.activate).

#### T-PKM-10 Menindaklanjuti selisih opname Puskesmas

- **Tujuan**: Mengajukan tindakan rekonsiliasi (pengurangan hilang/rusak, koreksi penerimaan) dan meninjaunya.
- **Siapa**: Peran bawaan yang memenuhi: Operator Puskesmas, Petugas Gudang. Pengusul: operator Puskesmas; peninjau: petugas Gudang yang ditugaskan per fasilitas dan berbeda dari pengusul.
- **Sebelum mulai**: Hitungan ditutup dengan selisih (Ditutup dengan selisih)
- **Rute (nama URL dan path)**: `puskesmas:opname_case` `/puskesmas/stock-opname/<pk>/selisih/<key>/`; `puskesmas:opname_action` `/puskesmas/stock-opname/<pk>/tindakan/`; `puskesmas:opname_decide` `/puskesmas/stock-opname/<pk>/tindakan/<id>/`; `puskesmas:opname_print` `/puskesmas/stock-opname/<pk>/cetak/<n>/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Operator membuka selisih dan menambah bukti. (layar `UI-120-pkm-opn-detail`, peran tangkap PUSKESMAS, kotak: Tabel perbandingan)
  2. Operator memilih jenis tindakan (**Pengurangan karena hilang atau rusak**, **Koreksi kelebihan penerimaan**), isi alasan, **Simpan**. (layar `UI-123-pkm-opn-tindakan`, peran tangkap PUSKESMAS, kotak: Pilihan jenis tindakan)
  3. Peninjau Gudang meninjau dan memutuskan. (layar `UI-124-pkm-opn-putus`, peran tangkap GUDANG, kotak: Rincian permintaan)
  4. Cetak revisi bila perlu. (layar `UI-125-pkm-opn-cetak`, peran tangkap PUSKESMAS, kotak: Tabel perbandingan)
- **Gambar**: `UI-120-pkm-opn-detail`, `UI-123-pkm-opn-tindakan`, `UI-124-pkm-opn-putus`, `UI-125-pkm-opn-cetak`
- **Hasil yang terlihat**: Tindakan disetujui diposting sebagai penyesuaian; hitungan Direkonsiliasi.
- **Jika gagal**:
  - Pesan/gejala "Pengurangan melebihi kekurangan terhitung pada barang dan batch ini.": Kurangi jumlah.
  - Pesan/gejala "Permintaan sudah diputuskan.": Muat ulang.
  - Pesan/gejala "Bukti hitung atau jurnal berubah. Ajukan permintaan baru.": Ajukan ulang.
- **[cek]**: Teks tombol keputusan peninjau (Setujui/Tolak?) pada opname_form tampil 'Simpan' dan pilihan keputusan di form.

#### T-PKM-11 Membaca laporan Puskesmas dan Persediaan Puskesmas

- **Tujuan**: Melihat riwayat penerimaan, riwayat pemakaian, rincian dan rekap persediaan, serta Stok Akhir Digital.
- **Siapa**: Peran bawaan yang memenuhi: Operator Puskesmas, Petugas Gudang, Kepala Instalasi, Admin. Skop Laporan Puskesmas (operator sendiri) atau hak pilih fasilitas/agregat bagi staf (users.select_puskesmas_report_facility, users.aggregate_puskesmas_reports).
- **Sebelum mulai**: Baseline saldo awal tersedia; fasilitas tanpa baseline tidak dihitung
- **Rute (nama URL dan path)**: `puskesmas:report_penerimaan` `/puskesmas/laporan/penerimaan/`; `puskesmas:report_pemakaian` `/puskesmas/laporan/pemakaian/`; `puskesmas:report_persediaan` `/puskesmas/laporan/persediaan/`; `puskesmas:report_rekap_persediaan` `/puskesmas/laporan/rekap-persediaan/`; `puskesmas:inventory_report` `/puskesmas/persediaan/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Laporan Puskesmas** > **Riwayat Penerimaan**. (layar `UI-126-pkm-lap-terima`, peran tangkap PUSKESMAS, kotak: Tabel laporan)
  2. Atau **Riwayat Pemakaian**. (layar `UI-127-pkm-lap-pakai`, peran tangkap PUSKESMAS, kotak: Tabel laporan)
  3. Atau **Rincian Laporan Persediaan**. (layar `UI-128-pkm-lap-persediaan`, peran tangkap PUSKESMAS, kotak: Tabel laporan)
  4. Staf Instalasi melihat **Rekap Laporan Persediaan**. (layar `UI-129-pkm-lap-rekap`, peran tangkap GUDANG, kotak: Tabel rekap)
- **Gambar**: `UI-126-pkm-lap-terima`, `UI-127-pkm-lap-pakai`, `UI-128-pkm-lap-persediaan`, `UI-129-pkm-lap-rekap`, `UI-130-pkm-persediaan`
- **Hasil yang terlihat**: Laporan tampil; Stok Akhir Digital dihitung dari baseline dan penyesuaian.
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin ...": Tidak punya skop Laporan Puskesmas.
- **[cek]**: Cetak/Excel tiap laporan; fasilitas tanpa baseline dikecualikan, bukan nol.

### LPLPO (lplpo)

#### T-LPL-01 Membuat LPLPO bulanan Puskesmas

- **Tujuan**: Membuat dokumen LPLPO untuk bulan berjalan dari pemakaian terfinalisasi.
- **Siapa**: Peran bawaan yang memenuhi: Operator Puskesmas; izin Django: lplpo.add_lplpo. Operator Puskesmas fasilitas sendiri (skop LPLPO operasional).
- **Sebelum mulai**: Pemakaian bulan terfinalisasi (T-PKM-05); Pembuatan berurutan dari Januari pada tahun server aktif
- **Rute (nama URL dan path)**: `lplpo:lplpo_my_list` `/lplpo/my/`; `lplpo:lplpo_create` `/lplpo/create/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **LPLPO** > **Buat LPLPO**. (layar `UI-132-lplpo-saya`, peran tangkap PUSKESMAS, kotak: Tombol Buat LPLPO)
  2. Pilih bulan dan tahun. (layar `UI-133-lplpo-buat`, peran tangkap PUSKESMAS, kotak: Pilihan bulan)
  3. Tekan **Simpan**. (layar `UI-133-lplpo-buat`, peran tangkap PUSKESMAS, kotak: Tombol Simpan)
- **Gambar**: `UI-132-lplpo-saya`, `UI-133-lplpo-buat`
- **Hasil yang terlihat**: LPLPO Draft terbentuk dengan barang dan saldo awal terisi dari jurnal.
- **Jika gagal**:
  - Pesan/gejala "Bulan harus berurutan dari Januari / bulan sebelumnya belum diajukan": Buat bulan yang tertinggal dahulu [cek: pesan tepat].
- **[cek]**: Pesan galat urutan bulan dan pemakaian belum final.

#### T-LPL-02 Mengisi LPLPO dan mengajukannya

- **Tujuan**: Melengkapi data LPLPO (langsung atau lewat XLSX) lalu mengajukan ke Instalasi.
- **Siapa**: Peran bawaan yang memenuhi: Operator Puskesmas; izin Django: lplpo.change_lplpo. Operator Puskesmas fasilitas sendiri.
- **Sebelum mulai**: LPLPO Draft atau Ditolak ke Puskesmas; Pemakaian bulan terfinalisasi
- **Rute (nama URL dan path)**: `lplpo:lplpo_edit` `/lplpo/<pk>/edit/`; `lplpo:lplpo_export_xlsx` `/lplpo/<pk>/export-xlsx/`; `lplpo:lplpo_import_xlsx` `/lplpo/<pk>/import-xlsx/`; `lplpo:lplpo_submit` `/lplpo/<pk>/submit/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka LPLPO Draft lalu **Ubah**. (layar `UI-134-lplpo-edit`, peran tangkap PUSKESMAS, kotak: Tabel barang LPLPO)
  2. Untuk isian luring: **Export XLSX**, isi, lalu **Import XLSX**. (layar `UI-134-lplpo-edit`, peran tangkap PUSKESMAS, kotak: Tombol Export XLSX)
  3. Isi kolom, lalu **Simpan**. (layar `UI-134-lplpo-edit`, peran tangkap PUSKESMAS, kotak: Tombol Simpan)
  4. Tekan **Ajukan**. (layar `UI-135-lplpo-detail-draft`, peran tangkap PUSKESMAS, kotak: Tombol Ajukan)
- **Gambar**: `UI-134-lplpo-edit`, `UI-135-lplpo-detail-draft`
- **Hasil yang terlihat**: Status Diajukan; menunggu verifikasi PIC Gudang.
- **Perhatikan**: Dokumen ditolak PIC tampil sebagai 'Ditolak ke Puskesmas' dan dapat diperbaiki lalu diajukan ulang.
- **Jika gagal**:
  - Pesan/gejala "Pemakaian bulan belum difinalisasi": Selesaikan T-PKM-05.
  - Pesan/gejala "Stock Opname bulan ini belum direkonsiliasi": Selesaikan T-PKM-09/10.
- **[cek]**: Kolom yang boleh diisi manual vs otomatis di lplpo_edit.

#### T-LPL-03 Memverifikasi awal LPLPO atau menolak ke Puskesmas

- **Tujuan**: PIC Gudang memeriksa kelengkapan dan memverifikasi atau mengembalikannya.
- **Siapa**: Peran bawaan yang memenuhi: Petugas Gudang, Admin; izin Django: lplpo.change_lplpo. Petugas Gudang (PIC) dengan skop LPLPO operasional; Admin dapat menolak termasuk pada tahap Terverifikasi PIC; Admin Umum tidak.
- **Sebelum mulai**: LPLPO Diajukan
- **Rute (nama URL dan path)**: `lplpo:lplpo_list` `/lplpo/`; `lplpo:lplpo_verify` `/lplpo/<pk>/verify/`; `lplpo:lplpo_reject` `/lplpo/<pk>/reject/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **LPLPO**, saring status Diajukan, pilih dokumen. (layar `UI-131-lplpo-daftar`, peran tangkap GUDANG, kotak: Tabel LPLPO)
  2. Periksa isi; tekan **Verifikasi Awal PIC**. (layar `UI-136-lplpo-detail-diajukan`, peran tangkap GUDANG, kotak: Tombol Verifikasi Awal PIC)
  3. Bila tidak sesuai, tekan **Tolak ke Puskesmas** dan isi alasan. (layar `UI-137-lplpo-tolak`, peran tangkap GUDANG, kotak: Kolom alasan)
- **Gambar**: `UI-131-lplpo-daftar`, `UI-136-lplpo-detail-diajukan`, `UI-137-lplpo-tolak`
- **Hasil yang terlihat**: Terverifikasi PIC, atau Ditolak ke Puskesmas dengan alasan.
- **Jika gagal**:
  - Pesan/gejala "Alasan penolakan wajib diisi": Isi alasan.
- **[cek]**: Pesan galat verifikasi dan batasan facility-bound (staf Gudang terhubung fasilitas).

#### T-LPL-04 Meninjau, mengisi pemberian, dan membuat distribusi LPLPO

- **Tujuan**: PIC Gudang menetapkan jumlah pemberian per barang sehingga distribusi draft terbentuk.
- **Siapa**: Peran bawaan yang memenuhi: Petugas Gudang, Admin; izin Django: lplpo.change_lplpo. Petugas Gudang dengan skop LPLPO operasional.
- **Sebelum mulai**: LPLPO Terverifikasi PIC (atau Revisi Tinjauan PIC lama)
- **Rute (nama URL dan path)**: `lplpo:lplpo_review` `/lplpo/<pk>/review/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka LPLPO Terverifikasi PIC, tekan **Tinjau & Isi Pemberian**. (layar `UI-138-lplpo-review`, peran tangkap GUDANG, kotak: Tabel barang)
  2. Isi **Pemberian** tiap barang. (layar `UI-138-lplpo-review`, peran tangkap GUDANG, kotak: Kolom Pemberian)
  3. Tekan **Simpan & Buat Distribusi**. (layar `UI-138-lplpo-review`, peran tangkap GUDANG, kotak: Tombol Simpan & Buat Distribusi)
  4. Status **Siap Distribusi**; lanjutkan di T-DST-02 sampai T-DST-04. (layar `UI-139-lplpo-detail-siap`, peran tangkap GUDANG, kotak: Kolom status)
- **Gambar**: `UI-138-lplpo-review`, `UI-139-lplpo-detail-siap`
- **Hasil yang terlihat**: LPLPO Siap Distribusi dan dokumen Distribusi tipe LPLPO Draft terbentuk. Setelah distribusi selesai LPLPO otomatis Ditutup.
- **Perhatikan**: Status Ditinjau PIC dan Revisi Tinjauan PIC adalah kompatibilitas dokumen lama; jalur Kepala 'finalize' hanya legacy.
- **Jika gagal**:
  - Pesan/gejala "Pemberian melebihi stok tersedia": Sesuaikan.
- **[cek]**: Apakah panduan perlu bab jalur legacy REVIEWED/finalize.

#### T-LPL-05 Mengadopsi saldo awal terverifikasi ke LPLPO

- **Tujuan**: Menyelaraskan LPLPO terikat jurnal dengan saldo awal Puskesmas yang sudah diverifikasi.
- **Siapa**: Peran bawaan yang memenuhi: Petugas Gudang, Admin; izin Django: lplpo.change_lplpo. Perlu skop LPLPO operasional dan akses modul LPLPO [cek: decorator opening_adoption].
- **Sebelum mulai**: Saldo awal diposting (T-PKM-06); LPLPO Draft atau bergantung jurnal
- **Rute (nama URL dan path)**: `puskesmas:opening_adoption` `/puskesmas/lplpo/<pk>/adopsi/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka halaman adopsi dari LPLPO terkait. (layar `UI-140-lplpo-adopsi`, peran tangkap GUDANG, kotak: Tabel perbandingan)
  2. Tekan **Bandingkan / Adopsi Saldo Awal Terverifikasi**. (layar `UI-140-lplpo-adopsi`, peran tangkap GUDANG, kotak: Tombol Bandingkan / Adopsi Saldo Awal Terverifikasi)
- **Gambar**: `UI-140-lplpo-adopsi`
- **Hasil yang terlihat**: Saldo awal LPLPO sesuai saldo awal terverifikasi.
- **Jika gagal**:
  - Pesan/gejala "LPLPO yang sudah ada dalam periode aktivasi harus terikat ke jurnal inventaris.": Hubungi administrator.
- **[cek]**: Alur dan kapan tombol ini tampil.

#### T-LPL-06 Mencetak LPLPO

- **Tujuan**: Mencetak LPLPO atau rekap LPLPO.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor, Operator Puskesmas; syarat modul LPLPO minimal Lihat; izin Django: lplpo.view_lplpo.
- **Sebelum mulai**: LPLPO dapat dilihat oleh akun
- **Rute (nama URL dan path)**: `lplpo:lplpo_print` `/lplpo/<pk>/print/`; `lplpo:lplpo_print_report` `/lplpo/print-report/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka detail LPLPO lalu tekan tombol cetak. (layar `UI-141-lplpo-cetak`, peran tangkap PUSKESMAS, kotak: Tabel barang)
- **Gambar**: `UI-141-lplpo-cetak`
- **Hasil yang terlihat**: Halaman cetak tampil.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].
- **[cek]**: Label tombol cetak.

### Laporan (reports)

#### T-RPT-01 Membaca laporan persediaan (rincian dan rekap)

- **Tujuan**: Melihat posisi persediaan menurut filter periode, lokasi, dan sumber dana.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `reports:index` `/reports/`; `reports:rekap` `/reports/rekap/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Laporan** > **Persediaan (Rincian)**. (layar `UI-087-lap-indeks`, peran tangkap AUDITOR, kotak: Filter periode)
  2. Atur filter lalu baca tabel. (layar `UI-087-lap-indeks`, peran tangkap AUDITOR, kotak: Tabel laporan)
  3. Buka **Persediaan (Rekap)** untuk ringkasan. (layar `UI-088-lap-rekap`, peran tangkap AUDITOR, kotak: Tabel rekap)
- **Gambar**: `UI-087-lap-indeks`, `UI-088-lap-rekap`
- **Hasil yang terlihat**: Laporan tampil (pembaruan hasil bisa lewat HTMX tanpa muat ulang).
- **Jika gagal**:
  - Pesan/gejala "Anda tidak memiliki izin ...": Jabatan tanpa akses Laporan.
- **[cek]**: Filter dan kolom tepat laporan persediaan.

#### T-RPT-02 Membaca laporan penerimaan hibah, pengadaan, kadaluarsa, dan pengeluaran

- **Tujuan**: Memeriksa laporan transaksi per jenis.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `reports:penerimaan_hibah` `/reports/penerimaan-hibah/`; `reports:pengadaan` `/reports/pengadaan/`; `reports:kadaluarsa` `/reports/kadaluarsa/`; `reports:pengeluaran` `/reports/pengeluaran/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Pilih laporan dari menu **Laporan**; atur periode. (layar `UI-090-lap-hibah`, peran tangkap AUDITOR, kotak: Filter periode)
  2. Baca tabel dan unduh bila tersedia. (layar `UI-093-lap-pengeluaran`, peran tangkap AUDITOR, kotak: Tabel laporan)
- **Gambar**: `UI-090-lap-hibah`, `UI-093-lap-pengeluaran`, `UI-091-lap-pengadaan`, `UI-092-lap-kadaluarsa`
- **Hasil yang terlihat**: Laporan tampil.
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].
- **[cek]**: Tombol ekspor tiap laporan.

#### T-RPT-03 Memeriksa Riwayat Penomoran dokumen

- **Tujuan**: Melihat nomor resmi yang pernah terbit.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Laporan minimal Lihat; izin Django: reports.view_reports.
- **Sebelum mulai**: Sudah masuk
- **Rute (nama URL dan path)**: `reports:numbering_history` `/reports/riwayat-penomoran/`
- **Langkah** (tiap langkah: layar `UI-...`, kotak yang disorot):
  1. Buka **Riwayat Penomoran**; saring jenis dokumen. (layar `UI-089-lap-penomoran`, peran tangkap ADMIN, kotak: Filter jenis)
  2. Baca nomor, tanggal, dan status. (layar `UI-089-lap-penomoran`, peran tangkap ADMIN, kotak: Tabel riwayat)
- **Gambar**: `UI-089-lap-penomoran`
- **Hasil yang terlihat**: Riwayat nomor tampil; nomor tidak pernah dipakai ulang termasuk setelah dibatalkan (VOID).
- **Jika gagal**: Tidak ada pesan khusus yang diinventarisasi [cek].

### IMS Mobile (mobile)

#### T-MOB-01 Memeriksa stok lewat IMS Mobile

- **Tujuan**: Mencari stok dan kartu stok dari ponsel.
- **Siapa**: Peran bawaan yang memenuhi: Admin, Kepala Instalasi, Admin Umum, Petugas Gudang, Auditor; syarat modul Stok minimal Lihat; izin Django: stock.view_stock.
- **Sebelum mulai**: Ponsel terhubung internet; sudah masuk; Tombol **Pasang** untuk menambah ke layar utama (opsional)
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
| Akun Terkunci Sementara - "Account locked, try again in N minutes." (berbahasa Inggris) / "Akses sementara dihentikan" | Lihat bab | Lima kali gagal masuk mengunci akun dan alamat jaringan selama 30 menit (AXES_FAILURE_LIMIT=5, AXES_COOLOFF_TIME=0,5 jam). Tunggu atau hubungi administrator. | T-GEN-01 |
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
| Galat kolom wajib / tanggal kedaluwarsa wajib untuk barang tertentu | Lihat bab | Isi tanggal kedaluwarsa bila barang 'Memerlukan tanggal kedaluwarsa'. | T-RCV-01 |
| Nomor dokumen sumber sudah dipakai pada lapisan lain | Lihat bab | Layer unik per barang, lokasi, batch, sumber dana, dan nomor dokumen sumber [cek: pesan tepat]. | T-RCV-01 |
| Stok tidak cukup untuk membalik penerimaan | Lihat bab | Barang sudah keluar; koreksi tidak dapat dilakukan [cek: pesan tepat]. | T-RCV-02 |
| Berkas lebih dari 2 MiB / bukan UTF-8 / header salah | Lihat bab | Gunakan templat. | T-RCV-03 |
| Pratinjau kedaluwarsa | Lihat bab | Ulangi validasi (batas 15 menit). | T-RCV-03 |
| Kuantitas melebihi sisa rencana | Lihat bab | Isi sesuai kolom Sisa Rencana [cek: pesan tepat]. | T-RCV-04 |
| Alasan wajib diisi bila baris dibatalkan | Lihat bab | Isi alasan [cek: pesan tepat]. | T-RCV-05 |
| Anda tidak memiliki izin ... | Lihat bab | Jabatan tanpa akses SPJ. | T-SPJ-01 |
| Hanya Admin/Kepala atau pelaksana harian yang dapat menyetujui | Lihat bab | Gunakan akun berwenang. | T-SPJ-02 |
| SPJ hanya dapat dibatalkan selama rencana penerimaan belum dipakai; alasan wajib | Lihat bab | Batalkan sebelum ada penerimaan. | T-SPJ-03 |
| Jumlah melebihi stok tersedia | Lihat bab | Kurangi jumlah atau pilih batch lain (tersedia = fisik - reserved). | T-DST-01 |
| Distribusi harus berstatus ... (pesan status tidak sesuai) | Lihat bab | Muat ulang halaman; status sudah berubah. | T-DST-02 |
| Stok tidak mencukupi untuk reservasi | Lihat bab | Minta petugas mengubah jumlah/batch. | T-DST-03 |
| Hanya Admin/Kepala atau pelaksana harian berwenang | Lihat bab | Gunakan akun berwenang. | T-DST-03 |
| Stok fisik tidak cukup | Lihat bab | Periksa stok; koordinasikan dengan Kepala. | T-DST-04 |
| Dokumen yang sudah Didistribusikan tidak dapat diubah | Lihat bab | Buat dokumen koreksi lewat alur resmi. | T-DST-05 |
| Header/ukuran/ stok kurang | Lihat bab | Perbaiki CSV dan ulangi. | T-DST-06 |
| Total alokasi melebihi stok tersedia | Lihat bab | Kurangi jumlah. | T-ALK-01 |
| Hanya pemegang wewenang persetujuan | Lihat bab | Gunakan akun Kepala atau Plh. | T-ALK-02 |
| Stok kurang saat distribusi | Lihat bab | Lakukan opname/penyesuaian lewat alur resmi. | T-ALK-03 |
| Jumlah melebihi stok | Lihat bab | Kurangi. | T-RCL-01 |
| Stok tidak mencukupi | Lihat bab | Periksa stok. | T-RCL-02 |
| Jumlah melebihi stok | Lihat bab | Kurangi. | T-EXP-02 |
| Tidak dapat dikembalikan ke Draft setelah verifikasi | Lihat bab | Koreksi lewat alur resmi. | T-EXP-03 |
| Opname lain berjalan pada lokasi sama | Lihat bab | Selesaikan dahulu [cek]. | T-OPN-01 |
| Nilai harus bilangan tidak negatif | Lihat bab | Perbaiki angka. | T-OPN-02 |
| Selisih memerlukan persetujuan Kepala | Lihat bab | Minta Kepala/Plh. menyelesaikan. | T-OPN-03 |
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
| `UI-036-terima-daftar` | GUDANG | Penerimaan Barang | T-RCV-01, T-RCV-03 |
| `UI-037-terima-buat` | GUDANG | Buat Penerimaan | T-RCV-01 |
| `UI-038-terima-detail` | GUDANG | Detail Penerimaan | T-RCV-01, T-RCV-02 |
| `UI-039-terima-impor` | KEPALA | Import Penerimaan CSV | T-RCV-03 |
| `UI-040-terima-impor-pratinjau` | KEPALA | Pratinjau Import Penerimaan | T-RCV-03 |
| `UI-041-rencana-daftar` | GUDANG | Rencana Penerimaan | T-RCV-04 |
| `UI-042-rencana-detail` | GUDANG | Detail Rencana Penerimaan | T-RCV-04, T-RCV-05 |
| `UI-043-rencana-terima` | GUDANG | Terima Barang dari Rencana | T-RCV-04 |
| `UI-044-rencana-tutup-sisa` | GUDANG | Tutup Sisa Rencana | T-RCV-05 |
| `UI-045-spj-daftar` | GUDANG | SPJ / Pengadaan | T-SPJ-01 |
| `UI-046-spj-buat` | GUDANG | Buat SPJ | T-SPJ-01 |
| `UI-047-spj-detail` | KEPALA | Detail SPJ (diajukan) | T-SPJ-02 |
| `UI-048-spj-amandemen` | GUDANG | Buat Amandemen SPJ | T-SPJ-03 |
| `UI-049-dist-daftar` | GUDANG | Riwayat Distribusi | T-DST-02 |
| `UI-050-dist-khusus-daftar` | GUDANG | Permintaan Khusus | T-DST-01 |
| `UI-051-dist-khusus-buat` | GUDANG | Buat Permintaan Khusus | T-DST-01 |
| `UI-052-dist-detail-draft` | GUDANG | Detail Distribusi (Draft) | T-DST-02 |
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
| `UI-073-recall-detail-verifikasi` | GUDANG | Detail Recall (Terverifikasi) | T-RCL-02 |
| `UI-074-exp-pantau` | GUDANG | Pemantauan Kedaluwarsa | T-EXP-01 |
| `UI-075-exp-daftar` | GUDANG | Daftar Dokumen Kedaluwarsa | T-EXP-02 |
| `UI-076-exp-buat` | GUDANG | Buat Dokumen Kedaluwarsa | T-EXP-02 |
| `UI-077-exp-detail-draft` | GUDANG | Detail Kedaluwarsa (Draft) | T-EXP-02 |
| `UI-078-exp-detail-diajukan` | KEPALA | Detail Kedaluwarsa (Diajukan) | T-EXP-03 |
| `UI-079-exp-detail-verified` | GUDANG | Detail Kedaluwarsa (Terverifikasi) | T-EXP-03 |
| `UI-080-exp-audit` | AUDITOR | Laporan Audit Kedaluwarsa | T-EXP-04 |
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
| `UI-104-pkm-minta-detail-diajukan` | KEPALA | Detail Permintaan (Diajukan) | T-PKM-03 |
| `UI-105-pkm-minta-detail-setuju` | KEPALA | Detail Permintaan (Disetujui) | T-PKM-03 |
| `UI-106-pkm-terima-daftar` | PUSKESMAS | Konfirmasi Penerimaan | T-PKM-04 |
| `UI-107-pkm-terima-buat` | PUSKESMAS | Buat Konfirmasi Penerimaan | T-PKM-04 |
| `UI-108-pkm-pakai-daftar` | PUSKESMAS | Pemakaian Rinci Puskesmas | T-PKM-05 |
| `UI-109-pkm-pakai-detail` | PUSKESMAS | Detail Pemakaian | T-PKM-05 |
| `UI-110-pkm-kdl-daftar` | PUSKESMAS | Kedaluwarsa Puskesmas | T-PKM-07 |
| `UI-111-pkm-kdl-buat` | PUSKESMAS | Catat Penarikan Kedaluwarsa | T-PKM-07 |
| `UI-112-pkm-kdl-koreksi` | PUSKESMAS | Koreksi / batalkan penarikan | T-PKM-07 |
| `UI-113-pkm-stok` | PUSKESMAS | Stok Puskesmas (cek mandiri) | T-PKM-08 |
| `UI-114-pkm-saldo-list` | GUDANG | Saldo Awal Puskesmas | T-PKM-06 |
| `UI-115-pkm-saldo-buat` | GUDANG | Siapkan Saldo Awal | T-PKM-06 |
| `UI-116-pkm-saldo-pratinjau` | GUDANG | Pratinjau Saldo Awal | T-PKM-06 |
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
| `UI-129-pkm-lap-rekap` | GUDANG | Laporan: Rekap Laporan Persediaan | T-PKM-11 |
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
| `UI-140-lplpo-adopsi` | GUDANG | Adopsi Saldo Awal untuk LPLPO | T-LPL-05 |
| `UI-141-lplpo-cetak` | PUSKESMAS | Cetak LPLPO | T-LPL-06 |

## 9. Pertanyaan terbuka

### Global

1. Alamat produksi aplikasi dan akun contoh pelatihan: ditentukan pemilik; panduan memakai alamat contoh `https://ims.example.go.id` [cek].
2. Label formulir berbahasa Inggris (mis. Receiving date, Receiving type, Supplier, Notes, Quantity requested, Distribution type, Facility, Platform label, Facility name, Header title, Full name): panduan mengutip apa adanya atau menunggu perbaikan UI? Temuan dari `forms` ModelForm tanpa verbose_name.
3. Pesan galat masuk 'Invalid username or password' berbahasa Inggris.
4. Kepanjangan resmi LPLPO dan istilah Plh. atau Plt.: mengikuti pemilik.
5. Dasar hukum SOP, nomor, tanggal berlaku, pengesahan: seluruhnya diisi pemilik; agen tidak mengisi.
6. Prosedur luar aplikasi (pemusnahan fisik, berita acara, penyesuaian stok setelah selisih opname IFK) belum terdokumentasi di repo.
7. Semua nilai waktu tolok ukur pada peta-sop.md adalah usulan.
8. Data tangkap: apakah penangkapan layar boleh memicu penguncian akun (UI-003) pada basis data tangkap.

### Per bab

1. (T-GEN-01) Pesan galat masuk 'Invalid username or password' dan teks kunci akun 'Account locked, try again in N minutes.' berbahasa Inggris pada templat; apakah dokumen mengutipnya apa adanya atau menunggu perbaikan UI?
2. (T-GEN-01) Label kolom masuk ditampilkan dari form.username.label dan form.password.label (nilai tepat dicocokkan saat tangkap layar; panduan memakai Nama Pengguna dan Kata Sandi).
3. (T-GEN-02) Nilai bawaan PASSWORD_CHANGE_RATE_LIMIT belum dibaca; dokumen cukup menyebut 'dibatasi'.
4. (T-GEN-03) Isi Dashboard Auditor dan Dashboard peran tanpa akses global belum ditangkap; tentukan layar tambahan bila perlu.
5. (T-SET-01) Label bidang formulir Pengaturan Umum diturunkan dari nama model dan kemungkinan tampil berbahasa Inggris ('Platform label', 'Facility name', 'Header title'); konfirmasi saat tangkap layar.
6. (T-SET-02) Pesan galat validasi templat penomoran (apps/core/numbering.py) belum diinventarisasi.
7. (T-USR-01) Label 'Full name' dan 'Facility' pada formulir tampil dalam bahasa Inggris (label otomatis dari model).
8. (T-USR-02) Penghapusan massal dan ekspor CSV pengguna (users:user_export_csv) tidak diberi bab sendiri; apakah perlu?
9. (T-USR-04) Daftar 9 modul yang dapat didelegasikan diambil dari APPROVAL_MODULE_CHOICES; konfirmasi bahwa semuanya relevan bagi Instalasi.
10. (T-ITM-02) Label kolom formulir barang: sebagian berbahasa Indonesia ('Nama barang', 'Satuan', 'Barang program [P]', 'Barang esensial [E]', 'Memerlukan tanggal kedaluwarsa'), sisanya perlu diverifikasi saat tangkap layar.
11. (T-ITM-02) Penjelasan istilah 'Terapi Obat' dan 'Program' untuk pembaca awam (kandungan obat: tandai sebagai istilah umum, bukan nasihat medis).
12. (T-ITM-03) Perilaku item_delete saat barang masih punya stok atau dokumen terbuka.
13. (T-STK-01) Nama kolom dan filter pada stock_list diinventarisasi saat tangkap layar.
14. (T-STK-02) Menu 'Kartu Stok' dan 'Log Transaksi' bertajuk sama 'Kartu Stok' pada judul halaman (stock_card_select dan transaction_list).
15. (T-STK-05) Sumber data halaman puskesmas_stock (jurnal inventaris atau stok IFK?) perlu dipastikan sebelum kalimat panduan dibuat.
16. (T-STK-06) Alur tombol pratinjau admin belum dibaca rinci; hanya format kolom yang diinventarisasi.
17. (T-RCV-01) Label kolom formulir penerimaan tampil berbahasa Inggris ('Receiving date', 'Receiving type', 'Supplier', 'Notes') karena model tanpa verbose_name.
18. (T-RCV-01) Aturan baris yang wajib (harga, batch) per tipe penerimaan.
19. (T-RCV-02) Label tombol dan pesan saat koreksi/batal belum dibaca rinci (views.py receiving_edit/delete).
20. (T-RCV-05) Apakah Tutup Sisa tersedia untuk rencana dari SPJ atau hanya legacy?
21. (T-SPJ-01) Label tombol 'Ajukan' di detail SPJ; aturan pembatalan sebelum realisasi.
22. (T-SPJ-02) Pesan penolakan role gate approval SPJ.
23. (T-SPJ-03) Teks tombol Tutup dan Batal serta pesan galat pada procurement/views.py.
24. (T-DST-01) Label kolom formulir distribusi sebagian berbahasa Inggris ('Distribution type', 'Facility', 'Quantity requested').
25. (T-DST-02) Pesan galat spesifik di distribution/services.py untuk submit tanpa petugas atau tanpa batch.
26. (T-DST-03) Teks kolom alasan penolakan (Kembalikan ke Petugas).
27. (T-DST-04) Nama resmi dokumen SBBK dan isi cetak (templat distribution_print).
28. (T-DST-05) Aturan tepat langkah mundur dari Terverifikasi (melepas reservasi) dan hapus dokumen bernomor.
29. (T-DST-07) Kapan jalur manual dipakai dibanding LPLPO biasa; label tombol Kembalikan ke Puskesmas.
30. (T-ALK-01) Aturan validasi matriks (allocation/AGENTS.md) dan pesan galat tepat.
31. (T-ALK-02) Label tombol Tolak dan Ajukan pada template.
32. (T-ALK-03) Label tombol serah di halaman detail alokasi; apakah dibuat di mobile (tidak: anak alokasi dikecualikan dari mobile).
33. (T-ALK-04) Syarat tepat tiap tombol mundur dan hapus.
34. (T-RCL-01) Pilihan jenis recall (Recall vs Retur) dan istilah untuk awam; kalimat awam bukan nasihat medis.
35. (T-RCL-02) Apakah Admin juga dapat menandai Selesai (OPERATE).
36. (T-EXP-01) Filter pada expired_alerts belum dibaca.
37. (T-EXP-03) Label status DISPOSED tampil 'Keluar dari Stock'; sebutkan pada panduan dan konfirmasi dengan pemilik.
38. (T-OPN-01) Aturan duplikat opname per lokasi/periode.
39. (T-OPN-03) Bagaimana selisih ditindaklanjuti setelah opname (prosedur luar aplikasi?).
40. (T-RPT-01) Filter dan kolom tepat laporan persediaan.
41. (T-RPT-02) Tombol ekspor tiap laporan.
42. (T-PKM-01) Pesan galat subunit.
43. (T-PKM-02) Label tombol 'Ajukan' dan pesan galat permintaan.
44. (T-PKM-03) Label tombol Tolak dan kolom alasan.
45. (T-PKM-04) Pesan galat tepat konfirmasi.
46. (T-PKM-05) Pesan galat finalisasi tepat; aturan perubahan setelah finalisasi (revisi).
47. (T-PKM-06) Pesan galat tepat tiap status; pembatalan oleh siapa.
48. (T-PKM-08) Isi kolom halaman.
49. (T-PKM-09) Label tombol 'Tutup hasil hitung' dan alur status COUNTING/CLOSED_OPEN/RECONCILED perlu dicek di layar.
50. (T-PKM-09) Apakah opname Puskesmas wajib untuk setiap LPLPO atau hanya sesudah aktivasi (opname_lplpo.activate).
51. (T-PKM-10) Teks tombol keputusan peninjau (Setujui/Tolak?) pada opname_form tampil 'Simpan' dan pilihan keputusan di form.
52. (T-PKM-11) Cetak/Excel tiap laporan; fasilitas tanpa baseline dikecualikan, bukan nol.
53. (T-LPL-01) Pesan galat urutan bulan dan pemakaian belum final.
54. (T-LPL-02) Kolom yang boleh diisi manual vs otomatis di lplpo_edit.
55. (T-LPL-03) Pesan galat verifikasi dan batasan facility-bound (staf Gudang terhubung fasilitas).
56. (T-LPL-04) Apakah panduan perlu bab jalur legacy REVIEWED/finalize.
57. (T-LPL-05) Alur dan kapan tombol ini tampil.
58. (T-LPL-06) Label tombol cetak.
