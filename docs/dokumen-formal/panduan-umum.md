# Bagian Umum Panduan Pengguna (sumber teks)

> Sumber teks untuk bagian umum Panduan Pengguna PDF: cara memakai panduan, sekilas aplikasi, peran, dan persiapan. Dibaca oleh `tools/dokumen-formal/pdf/panduan.py`. Fakta di sini diturunkan dari bab tugas di `peta-bab.md` (perilaku aplikasi versi pada berkas `VERSION`); angka dan daftar bab dihitung generator, bukan diketik di sini. Setiap judul `## ` di bawah wajib ada; generator berhenti bila ada yang hilang.

## Cara memakai panduan

Panduan ini ditulis untuk petugas yang bukan ahli komputer. Setiap bab menjelaskan satu tugas dan selalu memakai urutan yang sama, sehingga mudah dicari.

- **Tujuan**: apa yang dicapai bila tugas selesai.
- **Siapa**: jabatan yang boleh melakukan tugas itu. Bila jabatan Anda tidak tercantum, menu atau tombolnya tidak akan tampil atau akan ditolak.
- **Sebelum mulai**: hal yang harus siap lebih dulu, misalnya data atau tugas lain yang harus selesai.
- **Langkah**: satu langkah berisi satu tindakan. Nama tombol, menu, dan kolom ditulis **tebal** persis seperti yang tampil di layar.
- **Gambar**: tangkapan layar dengan kotak merah dan nomor. Nomor di gambar sama dengan nomor langkah di teks.
- **Hasil yang terlihat**: apa yang muncul bila berhasil.
- **Perhatikan**: kesalahan yang sering terjadi dan batasan yang perlu diketahui.
- **Jika gagal**: pesan yang mungkin muncul dan tindakan yang disarankan.

Semua data pada gambar adalah data contoh (fiktif); tidak ada data pegawai, pasien, atau fasilitas yang sebenarnya. Istilah yang belum dikenal dijelaskan di bagian Glosarium pada bagian akhir panduan.

## Sekilas aplikasi

Sistem Manajemen Inventaris Farmasi dan Alat Kesehatan (selanjutnya disebut IMS) adalah aplikasi berbasis web untuk mengelola persediaan obat dan alat kesehatan di Instalasi Farmasi dan Puskesmas. Aplikasi dibuka lewat peramban (browser); tidak ada program yang perlu dipasang di komputer.

Manfaat utama:

- Stok barang tercatat per barang, lokasi, nomor batch, tanggal kedaluwarsa, dan sumber dana, sehingga barang yang lebih cepat kedaluwarsa dikeluarkan lebih dulu.
- Setiap perpindahan stok meninggalkan catatan yang tidak dapat dihapus, sehingga riwayat barang dapat ditelusuri.
- Dokumen resmi (penerimaan, distribusi, alokasi, dan lain-lain) mendapat nomor otomatis dan melalui persetujuan sesuai jabatan.
- Puskesmas mengajukan permintaan dan Laporan Pemakaian dan Lembar Permintaan Obat (LPLPO) lewat aplikasi yang sama.
- Laporan persediaan, penerimaan, pengeluaran, dan kedaluwarsa dapat dilihat dan diekspor.

Contoh alur barang dari awal sampai akhir:

- Barang tiba di gudang Instalasi dan dicatat sebagai penerimaan, sehingga stok bertambah.
- Puskesmas mengajukan permintaan barang atau LPLPO bulanan.
- Kepala Instalasi atau Plh. Kepala Instalasi menyetujui, dan stok dicadangkan.
- Petugas Gudang mendistribusikan barang dan mencetak Surat Bukti Barang Keluar (SBBK); stok gudang berkurang.
- Puskesmas mengonfirmasi penerimaan barang di aplikasi.

Kegunaan tiap kelompok bab:

| Kelompok | Kegunaan |
|---|---|
| Umum dan Pengaturan | Masuk dan keluar, ubah kata sandi, mengenal tampilan utama, serta pengaturan identitas dan penomoran dokumen |
| Pengguna, Akses, dan Delegasi | Mengelola akun, akses modul, dan pelimpahan wewenang Plh. Kepala Instalasi |
| Master Barang | Daftar barang (obat dan alat kesehatan) beserta keterangannya |
| Stok, Kartu Stok, dan Mutasi | Melihat stok, riwayat per barang, dan memindahkan stok antarlokasi gudang |
| Penerimaan | Mencatat barang masuk ke gudang, termasuk koreksi dan penerimaan dari rencana |
| SPJ / Pengadaan | Menyusun dan menyetujui dokumen pengadaan yang menjadi dasar penerimaan |
| Distribusi | Menyiapkan, menyetujui, dan mengirim barang ke Puskesmas, serta mencetak SBBK |
| Alokasi | Membagi satu barang ke banyak Puskesmas sekaligus |
| Recall / Retur | Menarik atau mengembalikan barang yang bermasalah |
| Kedaluwarsa | Memantau barang yang mendekati kedaluwarsa dan mencatat pemusnahannya |
| Stock Opname IFK | Menghitung fisik stok gudang dan membandingkannya dengan catatan sistem |
| Puskesmas | Permintaan barang, pemakaian, saldo awal, stok, dan Stock Opname di Puskesmas |
| LPLPO | Laporan pemakaian dan permintaan bulanan Puskesmas beserta pemeriksaannya |
| Laporan | Laporan persediaan, penerimaan, pengeluaran, dan riwayat penomoran |
| IMS Mobile | Tampilan ringkas di ponsel untuk memeriksa stok dan menyetujui dokumen |

## Peran pengguna

Setiap akun memiliki satu jabatan. Jabatan menentukan menu yang tampil dan tindakan yang boleh dilakukan. Jabatan yang dikenal aplikasi:

| Jabatan | Tugas pokok |
|---|---|
| Admin | Mengelola akun pengguna, akses modul, dan data utama; dapat mengakses semua modul |
| Kepala Instalasi | Menyetujui dokumen (distribusi, SPJ, alokasi, kedaluwarsa, recall, selisih opname) dan mengatur pelimpahan wewenang |
| Admin Umum | Menyiapkan dokumen penerimaan, SPJ, distribusi, dan alokasi |
| Petugas Gudang | Mengerjakan transaksi gudang (penerimaan, mutasi, distribusi, recall, kedaluwarsa, opname) dan memeriksa LPLPO Puskesmas |
| Auditor | Hanya membaca stok, dokumen, dan laporan |
| Operator Puskesmas | Mengajukan permintaan, mencatat pemakaian, dan menyusun LPLPO untuk Puskesmas sendiri |

## Cara membaca hak akses

Hak akses diatur per modul dengan lima tingkat, dari yang terendah:

- **Tidak Ada**: menu modul tidak tampil dan halamannya ditolak.
- **Lihat**: hanya boleh membaca.
- **Operasional**: boleh membuat dan mengubah dokumen.
- **Persetujuan**: boleh menyetujui dokumen.
- **Kelola**: seluruh kewenangan modul.

Hal yang perlu diketahui:

- Tabel di atas adalah pengaturan bawaan jabatan. Admin dapat mengubah tingkat akses seorang pengguna, sehingga akses Anda dapat berbeda dari tabel.
- Pelimpahan wewenang: Kepala Instalasi atau Admin dapat menugaskan Plh. Kepala Instalasi untuk modul tertentu selama periode tertentu. Hanya Admin Umum atau Petugas Gudang aktif yang dapat ditugaskan; Operator Puskesmas tidak.
- Operator Puskesmas hanya dapat bekerja untuk Puskesmas tempat akunnya terhubung.
- Menu Pengaturan hanya untuk Admin dan Kepala Instalasi.
- Akun berjabatan Admin tidak dibuat lewat aplikasi; hubungi pengelola sistem.

## Persiapan

Sebelum memakai aplikasi, siapkan hal berikut:

- Komputer, laptop, tablet, atau ponsel dengan sambungan internet atau jaringan instansi.
- Peramban web yang masih diperbarui, misalnya Google Chrome, Microsoft Edge, atau Mozilla Firefox. Tampilan di ponsel memakai IMS Mobile (lihat T-MOB-01).
- Alamat resmi aplikasi dari administrator. Alamat resmi tercantum pada bagian Kontak di akhir panduan.
- Nama pengguna dan kata sandi awal dari Admin. Setiap akun dipakai oleh satu orang; jangan berbagi kata sandi.
- Kata sandi memiliki minimal 10 karakter, dan memuat huruf besar, huruf kecil, angka, dan karakter khusus. Ubah kata sandi awal setelah masuk pertama kali.
- Lima kali gagal masuk mengunci akun selama 30 menit. Sesi berakhir bila tidak ada aktivitas selama 1 jam.
- Tidak ada tautan lupa kata sandi. Bila lupa, minta Admin mereset kata sandi Anda.
