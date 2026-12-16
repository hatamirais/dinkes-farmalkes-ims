# Seri video panduan (DRAF) dengan suara sintetis lokal

Folder ini membangun seri video panduan pengguna Sistem Manajemen Inventaris Farmasi dan Alat Kesehatan (IMS) dari tangkapan layar data contoh. Seri terdiri dari 14 episode pendek, dikelompokkan menurut bab tugas pada panduan tertulis (`docs/dokumen-formal/peta-bab.md`). Semua video berstatus **DRAF**: belum disahkan, dan suaranya **dihasilkan komputer (sintetis)**.

Tidak ada layanan daring yang dipakai. Teks narasi tidak pernah dikirim ke luar mesin ini.

## Isi folder

| Berkas | Fungsi |
| --- | --- |
| `skrip/eNN-<slug>.json` | Sumber kebenaran per episode: bab, adegan (satu layar per adegan), dan kalimat `{teks, bacaan, fokus, langkah}` |
| `suara.json` | Katalog suara proyek: mesin Supertonic 3, karakter Nusa (kecepatan 0,85, jeda antar kalimat 700 ms), dan kamus singkatan |
| `komposisi/index.html`, `komposisi/panduan.js` | Komposisi video (turunan templat `panduan-langkah` milik awvd, dengan tiga perubahan lokal yang dicatat di kepala `panduan.js`) |
| `pemutar.template.html` | Templat halaman pemutar seri (statis, tanpa dependensi) |
| `bangun.mjs`, `bangun.sh` | Perintah pembangunan: validasi, narasi, jadwal, komposisi, render, pemutar |
| `narasi-manifest.json` | Hash narasi yang dilacak git (teks ucapan, hash segmen audio, durasi, cps maksimum) |
| `.cache/` | Cache narasi (WAV beku), props, dan berkas kerja. Diabaikan git |
| `keluaran/` | MP4, VTT, pemutar, dan hasil pemeriksaan. Diabaikan git; MP4 tidak masuk repo |

## Prasyarat

1. **Bun** dan **ffmpeg/ffprobe** di `PATH`; Chrome atau Chromium (dipakai awvd untuk menangkap frame).
2. **awvd** (renderer video) di folder sendiri, dengan dependensinya:
   ```bash
   git clone <alamat repo awvd> /home/datarme/dataexclude/github-uunx/awvd   # bila belum ada
   cd /home/datarme/dataexclude/github-uunx/awvd && bun install --frozen-lockfile
   export AWVD_DIR=/home/datarme/dataexclude/github-uunx/awvd
   ```
   Bila `AWVD_DIR` tidak diisi, `bangun.sh` memakai folder `awvd` di samping repo ini.
3. **sherpa-onnx** (biner CLI `sherpa-onnx-offline-tts`, paket "shared" untuk Linux x64) dan model **Supertonic 3 int8** dari rilis resmi sherpa-onnx. Versi yang dipakai membangun seri ini: sherpa-onnx 2.0.1 dan `sherpa-onnx-supertonic-3-tts-int8-2026-05-11`. Lokasi pasang yang diasumsikan `bangun.sh`:
   ```bash
   export AWVD_SHERPA_BIN=$HOME/awvd-tts/sherpa-onnx/bin/sherpa-onnx-offline-tts
   export AWVD_MODEL_SUPERTONIC3=$HOME/awvd-tts/models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11
   ```
   Biner mencari pustakanya di `../lib` di samping `bin/`. Pemasangan dilakukan sekali oleh pemilik mesin; skrip ini tidak mengunduh atau memasang apa pun.
4. Tangkapan layar di `docs/dokumen-formal/screenshots/` (PNG dan `manifest.json`). PNG tidak masuk git; buat ulang dengan `tools/dokumen-formal/jalankan-lokal.sh` atau salin dari salinan kerja yang sudah memilikinya.

## Perintah

Dari akar repo:

```bash
tools/dokumen-formal/video/bangun.sh --check                 # hanya validasi skrip (tanpa TTS dan render)
tools/dokumen-formal/video/bangun.sh --no-render             # narasi, jadwal, lint, dan pemutar tanpa MP4
tools/dokumen-formal/video/bangun.sh --episode 14            # satu episode sampai MP4
tools/dokumen-formal/video/bangun.sh --qa                    # seluruh seri, dengan lembar kontak, cek, dan periksa
tools/dokumen-formal/video/bangun.sh --episode 3 --still 900 # satu frame PNG ke keluaran/still/
tools/dokumen-formal/video/bangun.sh --player-only           # bangun ulang keluaran/pemutar.html saja
```

Opsi lain: `--parallel N` (bawaan 2), `--crf N`, `--draft` (tangkapan JPEG, hanya untuk pratinjau), `--cache-segments`. Perintah berat dijalankan lewat `ci-lokal` dengan `--batas` yang longgar, misalnya:

```bash
ci-lokal --kunci dokvideo --batas 21600 -- \
  tools/dokumen-formal/video/bangun.sh --qa
```

Narasi memakai cache beku: kalimat yang teks ucapan, suara, dan kecepatannya tidak berubah dipakai ulang tanpa memanggil mesin. Mengubah `kecepatan` atau jeda di `suara.json` mengubah kunci cache semua kalimat.

## Alur

1. **Validasi** (gagal dengan kode 2): setiap label `fokus` harus ada di `manifest.json` tangkapan layar untuk layar yang sama; setiap bab harus ada di `peta-bab.md` dengan judul sama; jumlah kalimat bernomor (`langkah`) tiap bab harus sama dengan jumlah langkah bab itu di panduan tertulis; angka pada teks wajib memakai `bacaan`; teks paling panjang 84 karakter dan label langkah paling panjang 56 karakter.
2. **Narasi**: `awvd narasi` dengan mesin `sherpa-onnx` dan karakter Nusa. Lint caption (cps paling tinggi 14, profil lansia) harus lolos.
3. **Jadwal**: awal tiap kalimat di layar diambil dari waktu kata (`kata.json`), sehingga kamera, sorotan, dan panel langkah bergerak mengikuti suara.
4. **Render**: 1920x1080, 30 fps, H.264 dan AAC, kenyaringan `web` (-16 LUFS), `--paralel 2`. Ukuran teks mengikuti profil paling ketat (umum dan lansia, pengali 1,5). Tidak ada subtitle lunak di MP4; VTT disajikan terpisah.
5. **Pemutar**: `keluaran/pemutar.html` memuat seluruh seri: navigasi episode dan bab (juga lewat papan ketik), transkrip penuh per bab, caption dari data tertanam, tautan unduh MP4 dan VTT, label suara sintetis, versi aplikasi, dan pemberitahuan DRAF. Taruh MP4 dan VTT satu folder dengan halaman ini.

Setiap episode dibuka dengan kartu judul (disertai kalimat bahwa suara sintetis), memuat satu kartu bab dan adegan layar per bab, dan ditutup dengan kartu penutup yang menyebut versi aplikasi, status DRAF, dan kredit suara sintetis.

## Mengubah skrip

Sunting `skrip/eNN-<slug>.json` lalu jalankan `bangun.sh --check`. Aturan penulisan:

- Satu kalimat bernomor (`langkah`) untuk tiap langkah di panduan tertulis; kalimat penjelas tambahan tidak diberi `langkah`.
- `fokus` harus label persis seperti di `manifest.json` untuk layar adegan itu. Label yang hilang menghentikan pembangunan.
- Hindari kata yang dapat terbaca sebagai nasihat medis. Narasi berjenis konten "umum"; awvd memperingatkan kata seperti obat, terapi, dosis, vaksin, dan gejala, dan seri ini tidak memakainya dalam narasi.
- Singkatan baru (misalnya nama menu) ditambahkan ke `kamus` di `suara.json` atau diberi `bacaan`.
- Kalimat yang diucapkan harus lolos batas 14 karakter per detik; bila lint cps gagal, ringkas kalimat atau pecah menjadi dua.

## Lisensi dan kewajiban

- **sherpa-onnx**: Apache-2.0.
- **Bobot Supertonic 3**: OpenRAIL-M. Kewajiban yang berlaku untuk seri ini: konten harus dinyatakan sebagai suara sintetis (kalimat pembuka, kartu penutup, kredit, dan pemutar memuat pernyataan itu); dilarang dipakai untuk nasihat atau interpretasi medis (seri ini hanya menjelaskan cara memakai aplikasi); dilarang menirukan orang tertentu (Nusa adalah preset, bukan suara orang nyata); pembatasan ikut berlaku bila bobot didistribusikan ulang.
- **awvd** dan turunan komposisi di `komposisi/`: MIT (AhliWeb).
- Tangkapan layar berisi data contoh (fiktif); tidak ada data pasien atau data nyata.

## Batasan yang perlu diketahui

- Mutu suara sintetis (kewajaran, pelafalan istilah Inggris pada label antarmuka seperti "Receiving type") harus dinilai oleh pendengar manusia sebelum video dipakai.
- Waktu kata dari awvd berupa estimasi berjangkar jeda, bukan penyelarasan paksa; sorot kata tidak dipakai.
- Mesin TTS tidak deterministik: bila cache hilang, sintesis ulang dapat menghasilkan audio yang sedikit berbeda dan hash di `narasi-manifest.json` akan berubah.
- Kotak sorotan yang berada di luar gambar tangkapan (misalnya tombol di bawah lipatan layar) tidak disorot; kalimatnya tetap diucapkan. Pembangun mencetak peringatannya.
