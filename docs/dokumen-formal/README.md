# Dokumen Formal: Panduan Pengguna, SOP, dan Video Panduan

Folder ini menyiapkan tiga keluaran resmi untuk aplikasi **Sistem Manajemen Inventaris Farmasi dan Alat Kesehatan** di **UPTD Instalasi Farmasi, Dinas Kesehatan Kabupaten Kotawaringin Barat**:

| Keluaran | Bentuk | Pembaca |
| --- | --- | --- |
| Panduan Pengguna PDF | A4 tegak: sampul, cara memakai panduan, sekilas aplikasi, peran dan hak akses, persiapan, satu bab per tugas, tanya jawab, pemecahan masalah, glosarium, kontak, riwayat versi | Semua pengguna, per peran |
| SOP PDF | A4 mendatar, kerangka Permenpan-RB 35/2012: 13 unsur identitas, diagram alir lajur per pelaksana, tabel kegiatan dengan mutu baku, lembar pengesahan | Pelaksana dan pimpinan |
| Video panduan | MP4 1920×1080 30 fps, narasi suara sintetis lokal berlabel, takarir VTT, bab per tugas, pemutar HTML dengan navigasi bab dan transkrip | Pengguna baru |

Cakupan: **semua modul** aplikasi versi yang tertulis di `VERSION`. Status semua keluaran: **DRAF** sampai pejabat penetap mengesahkan.

## Isi folder

| Berkas | Isi |
| --- | --- |
| `../dokumen-formal.profil.json` | Profil organisasi: identitas, pejabat, pola nomor, dasar hukum, pengaturan video. Isian `[...]` menunggu data resmi dari instansi |
| `peta-bab.md` | Peta bab tugas panduan per modul dan per peran, diturunkan dari kode |
| `peta-sop.md` | Daftar prosedur SOP per alur kerja nyata, dengan pelaksana dan mutu baku usulan |
| `storyboard-video.md` | Rencana bab, adegan, dan narasi video |
| `screens.json` | Daftar layar yang ditangkap, beserta peran, data yang dibutuhkan, dan label elemen yang disorot |
| `screenshots/` | Tangkapan layar dan `manifest.json`, dihasilkan skrip dan tidak diedit tangan |
| `../../tools/dokumen-formal/` | Perangkat: data sintetis, runner lokal, skrip tangkap layar |

## Tahap produksi

| Tahap | Pekerjaan | Gerbang |
| --- | --- | --- |
| 1. Persiapan (PR ini) | Profil draf, peta bab, peta SOP, storyboard, daftar layar, perangkat data sintetis dan tangkap layar | D1 profil valid; uji perintah pengisi data |
| 2. Tangkap layar | Tangkap semua layar di `screens.json` dari aplikasi lokal berdata sintetis; tinjau setiap gambar; catat bug yang terlihat | D3 tangkapan aman; D10 manifest berlabel |
| 3. Panduan dan SOP | Generator HTML ke PDF lewat Chrome headless dari satu sumber data; penanda bernomor dari manifest | D4 PDF benar; D5 tanpa sisa; D9 versi aplikasi |
| 4. Video | Renderer awvd (templat `panduan-langkah`), narasi TTS lokal sherpa-onnx (Supertonic, bahasa Indonesia), takarir ≤ 14 cps profil lansia, pemutar HTML | `lint-komposisi`, `cek`, `lembar`, `periksa`; D10 |
| 5. Pengesahan | Pejabat penetap meninjau, menetapkan nomor dan tanggal efektif, menandatangani | D6; tanpa ini dokumen tetap DRAF |
| 6. Distribusi | PDF dan MP4 berversi dengan checksum SHA-256; MP4 sebagai aset rilis dan disajikan statis | D7, D8, uji `206` untuk MP4 publik |

Setiap rilis aplikasi yang mengubah layar, menu, alur, hak akses, atau aturan data memicu terbit ulang dokumen yang terdampak (D9). Rilis tanpa dampak dicatat "tidak berdampak pada dokumen" di catatan rilis.

## Aturan

- **Data sintetis saja.** Tangkapan layar dan video diambil dari basis data tangkap (`ims_capture*`) yang diisi perintah `seed_document_capture`. Perintah itu menolak jalan di basis data lain, tanpa `DEBUG`, atau tanpa `DOCUMENT_CAPTURE=1`. Tidak ada nama pegawai, pasien, atau NIK nyata.
- **Perilaku nyata.** Panduan hanya menjelaskan perilaku aplikasi yang berjalan. Fitur yang belum bekerja disebut apa adanya.
- **Pejabat dan nomor resmi diisi oleh instansi.** Agen tidak menebak nama pejabat, NIP, nomor SOP, atau tanggal efektif, dan tidak menandatangani.
- **Dasar hukum** diisi tanggal `diverifikasi_pada` hanya setelah teksnya diperiksa di sumber resmi (JDIH atau `peraturan.bpk.go.id`).
- **Narasi suara** memakai mesin TTS lokal; naskah tidak dikirim ke layanan daring. Suara sintetis diberi label di narasi, kredit, dan pemutar.
- **Waktu pada mutu baku SOP** yang diusulkan agen ditandai "usulan" sampai pemilik proses memvalidasinya.

## Data yang dibutuhkan dari instansi

| Butir | Tempat di profil |
| --- | --- |
| Kode instansi dan kode unit untuk penomoran SOP, nomor urut terakhir | `organisasi.kode_instansi`, `organisasi.kode_unit`, `dokumen.urut` |
| Alamat resmi, telepon atau surel, situs | `organisasi.alamat`, `organisasi.kontak`, `organisasi.situs` |
| Logo resmi dan izin pemakaiannya | `organisasi.logo` |
| Pejabat penetap dan pemeriksa: jabatan, nama, NIP, pangkat | `pejabat[]` |
| Dasar hukum bidang kefarmasian dan peraturan pembentukan UPTD | `dasar_hukum[]` |
| Alamat resmi aplikasi dan atribusi pengembang | `produk.url_produksi`, `pengembang` |

## Status persiapan

- Peta bab: 70 bab tugas untuk 15 modul, 141 layar (136 desktop, 5 seluler). Peta SOP: 10 prosedur, 65 kegiatan. Storyboard: 6 bagian per peran, sekitar 50 menit.
- Butir bertanda `[cek]` dan bagian "Pertanyaan terbuka" di `peta-bab.md` diselesaikan saat tangkap layar, dengan mencocokkan label dan pesan yang benar-benar tampil.
- Sebanyak 74 kalimat narasi bertanda `[pangkas]` perlu ditulis ulang sebelum produksi video.
- Perangkat tangkap sudah diuji pada 5 layar contoh (`tools/dokumen-formal/screens.contoh.json`). Pengubah dari `screens.json` (nama URL, argumen, dan token data) ke format layar skrip tangkap (rute, aksi, sorotan) tersedia sebagai perintah `build_capture_screens`; tangkap berjalan per kelompok (`inti`, `gudang`, `puskesmas`) dengan `manifest.<kelompok>.json` yang digabung menjadi `manifest.json`. Lihat `tools/dokumen-formal/README.md`.

## Temuan saat uji tangkap

Temuan ini perilaku aplikasi, bukan data. Panduan mengutip label persis seperti tampil sampai pengelola aplikasi memutuskan perbaikannya.

| Temuan | Layar |
| --- | --- |
| Label formulir berbahasa Inggris: "Receiving type", "Receiving date", "Supplier", "Notes", dan bantuan "Required for PROCUREMENT type". Pesan login "Invalid username or password" juga berbahasa Inggris | Buat Penerimaan, Masuk |
| Format angka berbeda antarlayar: dashboard "100,00", daftar stok "2.300" | Dashboard, Stok Barang |
| Tampilan seluler 390 px: tabel Transaksi Terakhir terpotong ke samping, dan spanduk "IMS Mobile tersedia" menutupi bagian atas | Dashboard seluler |
| Judul kolom "Didistribusi" terpecah menjadi dua baris | Laporan Persediaan |
| Kepala Instalasi tanpa fasilitas tertaut mendapat 403 saat menyetujui permintaan khusus Puskesmas | Permintaan khusus Puskesmas |
| Isian tanggal tampil `mm/dd/yyyy` mengikuti peramban, bukan aplikasi | Filter Stok dan Laporan |
