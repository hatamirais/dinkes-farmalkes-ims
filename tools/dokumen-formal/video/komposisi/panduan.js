/*!
 * Step-guide composition logic for the IMS video series.
 *
 * Derived from the awvd template templates/panduan-langkah/panduan.js (MIT, AhliWeb).
 * Pure and deterministic: arithmetic only, no DOM, Date, or Math.random; all motion is a function
 * of the frame number. Local changes against the template (everything else is unchanged):
 *   1. overview(): tall desktop screenshots (full-page captures) are fitted to the frame WIDTH and
 *      start at the top, so the camera can scroll down to a target instead of showing a thin strip.
 *   2. keadaanLayar(): camera, cursor, highlight, and click timings are compressed for sentences
 *      shorter than 75 frames (2.5 s), so very short sentences still finish their motion.
 *   3. kameraSasaran(): a target near the bottom or top edge may scroll past the image end, so it is not
 *      hidden under the step panel or the chapter head.
 * Public API names stay Indonesian because they are the contract of the awvd template
 * (PanduanLangkah.cariKotak, rencana, keadaanLayar, ...).
 */
(function (g) {
  "use strict";

  // ------------------------------------------------------------------ konstanta jadwal
  var LEAD = 10;          // frame fade-in dari gelap di awal adegan
  var TAIL = 10;          // frame fade-out ke gelap di akhir adegan
  var GERAK = 40;         // lama kamera berpindah ke kotak berikutnya (frame)
  var KURSOR_MULAI = 10;  // kursor mulai bergerak (frame setelah kalimat mulai)
  var KURSOR_LAMA = 30;   // lama kursor bergerak
  var SOROT_MULAI = 32;   // sorotan muncul saat kamera hampir tiba (GERAK = 40)
  var SOROT_LAMA = 8;
  var RIAK_MULAI = 44;    // klik: frame setelah kalimat mulai
  var RIAK_LAMA = 24;
  var PANEL_LAMA = 10;
  var HOLD_DETIK = 0.8;   // jeda napas setelah waktu baca
  var MIN_DETIK = 2.5;    // kalimat tidak lebih pendek dari ini (gerak kamera + klik selesai)
  var MAKS_DETIK = 9;
  var TETAP_DETIK = { pembuka: 4, kartu: 3, penutup: 4 }; // adegan tanpa narasi
  var MAKS_LANGKAH = 56;  // karakter teks panel (kira-kira dua baris pada ukuran lansia)
  var MAKS_TEKS = 84;     // karakter narasi (dua baris caption 42 karakter)
  var JENIS = ["pembuka", "kartu", "layar", "penutup"];

  function jepit(v, a, b) { return v < a ? a : v > b ? b : v; }
  function terhingga(n) { return typeof n === "number" && isFinite(n); }
  function keluarCubic(t) { t = jepit(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function masukKeluarCubic(t) { t = jepit(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function bulat(v, d) { var k = Math.pow(10, d || 0); return Math.round(v * k) / k; }

  // ------------------------------------------------------------------ manifest dan label
  function daftarLabel(t) {
    return t.kotak.map(function (k) { return '"' + k.label + '"'; }).join(", ");
  }

  function periksaManifest(manifest) {
    if (!manifest || !Array.isArray(manifest.tangkapan) || !manifest.tangkapan.length) {
      throw new Error("panduan: manifest harus memuat tangkapan[] yang tidak kosong");
    }
    var ids = {};
    manifest.tangkapan.forEach(function (t, i) {
      var a = "manifest.tangkapan[" + i + "]";
      if (!t || typeof t.id !== "string" || !t.id) throw new Error("panduan: " + a + ".id wajib berupa teks");
      if (ids[t.id]) throw new Error("panduan: " + a + '.id duplikat: "' + t.id + '"');
      ids[t.id] = true;
      if (typeof t.berkas !== "string" || !t.berkas) throw new Error("panduan: " + a + ".berkas wajib berupa teks");
      if (!(terhingga(t.lebar) && t.lebar > 0 && terhingga(t.tinggi) && t.tinggi > 0)) {
        throw new Error("panduan: " + a + ".lebar dan .tinggi wajib angka positif");
      }
      if (!Array.isArray(t.kotak)) throw new Error("panduan: " + a + ".kotak wajib larik");
      var labels = {};
      t.kotak.forEach(function (k, j) {
        var b = a + ".kotak[" + j + "]";
        if (!k || typeof k.label !== "string" || !k.label) throw new Error("panduan: " + b + ".label wajib berupa teks");
        if (labels[k.label]) throw new Error("panduan: " + b + '.label duplikat: "' + k.label + '"');
        labels[k.label] = true;
        if (!(terhingga(k.x) && terhingga(k.y) && terhingga(k.w) && terhingga(k.h) && k.w > 0 && k.h > 0)) {
          throw new Error("panduan: " + b + " harus punya x, y, w, h angka (w dan h positif)");
        }
        if (k.x < 0 || k.y < 0 || k.x + k.w > t.lebar || k.y + k.h > t.tinggi) {
          throw new Error("panduan: " + b + " (" + k.label + ") keluar dari gambar " + t.lebar + "x" + t.tinggi);
        }
      });
    });
    return manifest;
  }

  function cariKotak(manifest, idLayar, label) {
    var daftar = (manifest && manifest.tangkapan) || [];
    var t = null;
    for (var i = 0; i < daftar.length; i++) if (daftar[i].id === idLayar) { t = daftar[i]; break; }
    if (!t) {
      throw new Error('panduan: layar "' + idLayar + '" tidak ada di manifest. Layar yang tersedia: ' +
        (daftar.length ? daftar.map(function (x) { return '"' + x.id + '"'; }).join(", ") : "(tidak ada)"));
    }
    var kotak = t.kotak || [];
    for (var j = 0; j < kotak.length; j++) {
      if (kotak[j].label === label) {
        var k = kotak[j];
        return { label: k.label, x: k.x, y: k.y, w: k.w, h: k.h };
      }
    }
    throw new Error('panduan: label "' + label + '" tidak ada di layar "' + idLayar + '". Label yang tersedia: ' +
      (kotak.length ? daftarLabel(t) : "(tidak ada)"));
  }

  // ------------------------------------------------------------------ profil audiens
  // Nilai paling ketat dari beberapa profil (docs/visual-audiens.md §Aturan komposisi).
  // `tabel` = isi data/audiens.json; hanya atribut angka yang dipakai.
  function profilEfektif(profil, tabel) {
    var daftar = Array.isArray(profil) && profil.length ? profil : ["umum"];
    var p = (tabel && tabel.profil) || {};
    var r = null;
    daftar.forEach(function (nama) {
      if (!p[nama] || !p[nama].nilai) throw new Error('panduan: profil audiens "' + nama + '" tidak dikenal (ada: ' + Object.keys(p).join(", ") + ")");
      var n = p[nama].nilai;
      if (!r) { r = { profil: daftar.slice(), pengaliUkuranTeks: n.pengaliUkuranTeks, cps: n.cps, pengaliTempoAdegan: n.pengaliTempoAdegan, kontrasTeksMin: n.kontrasTeksMin }; return; }
      r.pengaliUkuranTeks = Math.max(r.pengaliUkuranTeks, n.pengaliUkuranTeks);
      r.cps = Math.min(r.cps, n.cps);
      r.pengaliTempoAdegan = Math.max(r.pengaliTempoAdegan, n.pengaliTempoAdegan);
      r.kontrasTeksMin = Math.max(r.kontrasTeksMin, n.kontrasTeksMin);
    });
    return r;
  }

  // ------------------------------------------------------------------ rencana (jadwal)
  function teksWajib(v, jalur) {
    if (typeof v !== "string" || !v.trim()) throw new Error("panduan: " + jalur + " wajib berupa teks yang tidak kosong");
    if (/[\u0000-\u001f]/.test(v)) throw new Error("panduan: " + jalur + " mengandung karakter kontrol");
    return v.replace(/\s+/g, " ").trim();
  }
  function panjang(s) { return Array.from(s).length; }

  /**
   * props: { fps?, judul, bab[{id,judul,ringkas?}], adegan[...], manifest, audiensEfektif?, gerak? }
   * opsi.durasiBaca: fungsi durasiBaca dari runtime.js (wajib; dipakai ulang, bukan ditiru).
   * Aturan durasi kalimat (detik) = jepit(karakter / cps, 2,5 .. 9) + 0,8, atau `durasi` bila
   * diberikan (mis. panjang audio narasi). Adegan tanpa kalimat memakai durasi tetap
   * (pembuka 4 s, kartu 3 s, penutup 4 s) dikali pengaliTempoAdegan profil.
   */
  function rencana(props, opsi) {
    opsi = opsi || {};
    var durasiBaca = opsi.durasiBaca;
    if (typeof durasiBaca !== "function") throw new Error("panduan: opsi.durasiBaca (runtime.js) wajib");
    if (!props || typeof props !== "object") throw new Error("panduan: props wajib objek");
    var fps = props.fps == null ? 30 : props.fps;
    if (!(Number.isInteger(fps) && fps > 0)) throw new Error("panduan: fps harus bilangan bulat positif");
    var manifest = periksaManifest(props.manifest);
    var audiens = props.audiensEfektif || { pengaliTempoAdegan: 1.4, cps: 14 };
    var cps = audiens.cps || 14, tempo = audiens.pengaliTempoAdegan || 1;
    if (!Array.isArray(props.bab) || !props.bab.length) throw new Error("panduan: bab[] wajib tidak kosong");
    if (!Array.isArray(props.adegan) || !props.adegan.length) throw new Error("panduan: adegan[] wajib tidak kosong");

    var babPeta = Object.create(null);
    var bab = props.bab.map(function (b, i) {
      var a = "bab[" + i + "]";
      var id = teksWajib(b && b.id, a + ".id");
      if (!/^[A-Za-z0-9_-]+$/.test(id)) throw new Error("panduan: " + a + '.id hanya boleh huruf, angka, "-" dan "_": "' + id + '"');
      if (babPeta[id]) throw new Error("panduan: " + a + '.id duplikat: "' + id + '"');
      var o = { id: id, judul: teksWajib(b.judul, a + ".judul"), ringkas: b.ringkas ? teksWajib(b.ringkas, a + ".ringkas") : "", nomor: i + 1,
        mulai: -1, akhir: -1, kalimat: [] };
      babPeta[id] = o;
      return o;
    });

    var nomorLangkah = Object.create(null);
    var t = 0;
    var adegan = props.adegan.map(function (a, i) {
      var j = "adegan[" + i + "]";
      if (!a || JENIS.indexOf(a.jenis) < 0) throw new Error("panduan: " + j + '.jenis harus salah satu dari ' + JENIS.join(", "));
      var A = { indeks: i, jenis: a.jenis, mulai: t, durasi: 0, bab: null, nomorBab: 0, totalBab: bab.length, layar: null, gambar: null, judul: "", subjudul: "", kalimat: [] };
      if (a.judul != null) A.judul = teksWajib(a.judul, j + ".judul");
      if (a.subjudul != null) A.subjudul = teksWajib(a.subjudul, j + ".subjudul");
      if (a.jenis === "kartu" || a.jenis === "layar") {
        var bb = babPeta[a.bab];
        if (!bb) throw new Error("panduan: " + j + '.bab "' + a.bab + '" tidak ada di bab[] (id yang ada: ' + bab.map(function (x) { return '"' + x.id + '"'; }).join(", ") + ")");
        A.bab = bb.id; A.nomorBab = bb.nomor;
        if (bb.mulai < 0) bb.mulai = t;
        if (a.jenis === "kartu") nomorLangkah[bb.id] = 0;
      }
      if (a.jenis === "layar") {
        var tg = null;
        for (var q = 0; q < manifest.tangkapan.length; q++) if (manifest.tangkapan[q].id === a.layar) tg = manifest.tangkapan[q];
        if (!tg) cariKotak(manifest, a.layar, ""); // melempar galat dengan daftar layar
        A.layar = tg.id; A.gambar = { berkas: tg.berkas, lebar: tg.lebar, tinggi: tg.tinggi };
        if (!Array.isArray(a.kalimat) || !a.kalimat.length) throw new Error("panduan: " + j + ".kalimat[] wajib tidak kosong untuk adegan layar");
      }
      var kal = Array.isArray(a.kalimat) ? a.kalimat : [];
      var offset = LEAD;
      A.kalimat = kal.map(function (k, n) {
        var p = j + ".kalimat[" + n + "]";
        if (!k || typeof k !== "object") throw new Error("panduan: " + p + " wajib objek");
        var teks = teksWajib(k.teks, p + ".teks");
        if (panjang(teks) > MAKS_TEKS) throw new Error("panduan: " + p + ".teks " + panjang(teks) + " karakter, maksimum " + MAKS_TEKS + " (dua baris caption 42 karakter)");
        var o = { teks: teks, bacaan: k.bacaan == null ? null : teksWajib(k.bacaan, p + ".bacaan"), fokus: null, kotak: null, langkah: null, nomor: 0, klik: false, teksPanel: null, mulai: offset, durasi: 0 };
        if (k.fokus != null) {
          if (a.jenis !== "layar") throw new Error("panduan: " + p + ".fokus hanya untuk adegan layar");
          o.fokus = teksWajib(k.fokus, p + ".fokus");
          o.kotak = cariKotak(manifest, A.layar, o.fokus); // fail-closed: label tak ada = galat
        }
        if (k.langkah != null) {
          if (a.jenis !== "layar") throw new Error("panduan: " + p + ".langkah hanya untuk adegan layar");
          o.langkah = teksWajib(k.langkah, p + ".langkah");
          if (panjang(o.langkah) > MAKS_LANGKAH) throw new Error("panduan: " + p + ".langkah " + panjang(o.langkah) + " karakter, maksimum " + MAKS_LANGKAH);
          nomorLangkah[A.bab] = (nomorLangkah[A.bab] || 0) + 1;
          o.nomor = nomorLangkah[A.bab];
          o.teksPanel = o.langkah;
          o.klik = !!o.fokus && k.klik !== false;
        } else if (a.jenis === "layar" && panjang(teks) <= MAKS_LANGKAH) {
          o.teksPanel = teks; // tanpa nomor: kalimat penjelas pendek
        }
        var detik;
        if (k.durasi != null) {
          if (!(terhingga(k.durasi) && k.durasi > 0)) throw new Error("panduan: " + p + ".durasi harus angka positif (detik)");
          detik = k.durasi;
        } else {
          detik = durasiBaca(teks, { cps: cps, min: MIN_DETIK, maks: MAKS_DETIK }).detik + HOLD_DETIK;
        }
        o.durasi = Math.max(1, Math.round(detik * fps));
        offset += o.durasi;
        return o;
      });
      if (A.kalimat.length) A.durasi = offset + TAIL;
      else A.durasi = LEAD + Math.round(TETAP_DETIK[a.jenis] * tempo * fps) + TAIL;
      t += A.durasi;
      if (A.bab && a.jenis === "layar") A.kalimat.forEach(function (k) { babPeta[A.bab].kalimat.push({ adegan: i, mulaiFrame: A.mulai + k.mulai, teks: k.teks, nomor: k.nomor, langkah: k.langkah }); });
      if (A.bab) babPeta[A.bab].akhir = A.mulai + A.durasi;
      return A;
    });
    bab.forEach(function (b) { if (b.mulai < 0) throw new Error('panduan: bab "' + b.id + '" tidak dipakai oleh adegan mana pun'); });

    // cue caption: satu per kalimat (detik), mengikuti jadwal yang sama dengan komposisi
    var cues = [];
    adegan.forEach(function (A) {
      A.kalimat.forEach(function (k) {
        var m = (A.mulai + k.mulai) / fps, akhir = (A.mulai + k.mulai + k.durasi) / fps;
        cues.push({ mulai: bulat(m, 3), akhir: bulat(akhir, 3), teks: k.teks });
      });
    });
    return { fps: fps, total: t, adegan: adegan, bab: bab, cues: cues, cps: cps };
  }

  // ------------------------------------------------------------------ kamera
  /**
   * Kamera menampilkan gambar dengan skala z: titik gambar (x, y) jatuh di layar pada
   * ((x - cx) * z + W/2, (y - cy) * z + ay). Gambar tidak pernah dibiarkan menyisakan tepi
   * kosong bila z cukup besar. Sasaran menaruh kotak di sekitar 40% tinggi bingkai supaya
   * panel langkah di sepertiga bawah tidak menutupinya.
   */
  function overview(gambar, bingkai) {
    // LOCAL CHANGE 1: wide-and-tall (full-page) captures fit the width and start at the top.
    if (gambar.lebar >= 1200 && gambar.tinggi * (bingkai.W / gambar.lebar) > bingkai.H * 1.15) {
      var zl = bingkai.W / gambar.lebar;
      return { cx: gambar.lebar / 2, cy: bingkai.H / (2 * zl), z: zl, ay: bingkai.H / 2 };
    }
    var z = Math.min(bingkai.W / gambar.lebar, bingkai.H / gambar.tinggi);
    return { cx: gambar.lebar / 2, cy: gambar.tinggi / 2, z: z, ay: bingkai.H / 2 };
  }

  function kameraSasaran(kotak, gambar, bingkai, opsi) {
    opsi = opsi || {};
    var W = bingkai.W, H = bingkai.H;
    var zmaks = opsi.zmaks || 1.6, fx = opsi.fraksiLebar || 0.5, fy = opsi.fraksiTinggi || 0.42, jangkar = opsi.jangkarY == null ? 0.4 : opsi.jangkarY;
    var o = overview(gambar, bingkai);
    var z = jepit(Math.min(fx * W / kotak.w, fy * H / kotak.h), o.z, zmaks * o.z);
    var cx = kotak.x + kotak.w / 2, cy = kotak.y + kotak.h / 2, ay = jangkar * H;
    var setW = W / (2 * z);
    if (gambar.lebar >= 2 * setW) cx = jepit(cx, setW, gambar.lebar - setW); else cx = gambar.lebar / 2;
    var cyMin = ay / z, cyMaks = gambar.tinggi - (H - ay) / z, cyIngin = cy;
    if (cyMin <= cyMaks) cy = jepit(cy, cyMin, cyMaks); else { cy = gambar.tinggi / 2; ay = H / 2; }
    // LOCAL CHANGE 3: a target near the bottom edge would sit under the step panel (y >= 806). Allow the
    // camera to scroll past the image end (the dark background shows below) so the target stays at the anchor.
    if (cyMin <= cyMaks && (kotak.y + kotak.h - cy) * z + ay > 770) cy = jepit(cyIngin, cyMin, gambar.tinggi);
    // The same for a target at the top edge: it would sit under the chapter head and the DRAFT tag (y < 150).
    if (cyMin <= cyMaks && (kotak.y - cy) * z + ay < 150) cy = jepit(cyIngin, 0, gambar.tinggi);
    return { cx: cx, cy: cy, z: z, ay: ay };
  }

  function antaraKamera(a, b, t) {
    return { cx: lerp(a.cx, b.cx, t), cy: lerp(a.cy, b.cy, t), ay: lerp(a.ay, b.ay, t), z: Math.exp(lerp(Math.log(a.z), Math.log(b.z), t)) };
  }
  function keLayar(kam, x, y, W) {
    return { x: (x - kam.cx) * kam.z + W / 2, y: (y - kam.cy) * kam.z + kam.ay };
  }

  // titik tujuan kursor di dalam kotak (koordinat gambar)
  function titikKursor(k) {
    // kotak lebar (kolom isian): ujung kanan bawah, agar ujung kursor tidak menutupi teks yang biasanya rata kiri
    return k.w <= 320 ? { x: k.x + k.w * 0.7, y: k.y + k.h * 0.7 } : { x: k.x + k.w * 0.93, y: k.y + k.h * 0.78 };
  }

  // ------------------------------------------------------------------ lencana langkah
  function beririsan(a, b) { return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h; }
  function didalam(a, area) { return a.x >= area.x && a.y >= area.y && a.x + a.w <= area.x + area.w && a.y + a.h <= area.y + area.h; }

  /**
   * Menaruh lencana bernomor (d x d) di LUAR rect sorotan, jadi tidak menutupi isi elemen
   * (termasuk labelnya). Urutan pilihan: kiri, atas-kiri, bawah-kiri, kanan; dipilih yang
   * seluruhnya di dalam `area` dan tidak menimpa `hindari` (panel). Bila semua gagal, lencana
   * diletakkan di atas-kiri lalu dijepit ke area (dilaporkan sisi: "terpaksa").
   */
  function posisiLencana(rect, d, area, hindari, jarak) {
    jarak = jarak == null ? 16 : jarak;
    var tengahY = rect.y + Math.round((Math.min(rect.h, 140) - d) / 2);
    var kandidat = [
      { sisi: "kiri", x: rect.x - d - jarak, y: tengahY },
      { sisi: "atas", x: rect.x, y: rect.y - d - jarak },
      { sisi: "bawah", x: rect.x, y: rect.y + rect.h + jarak },
      { sisi: "kanan", x: rect.x + rect.w + jarak, y: tengahY },
    ];
    for (var i = 0; i < kandidat.length; i++) {
      var c = kandidat[i], r = { x: c.x, y: c.y, w: d, h: d };
      if (didalam(r, area) && !beririsan(r, rect) && !(hindari && beririsan(r, hindari))) return { x: Math.round(c.x), y: Math.round(c.y), sisi: c.sisi };
    }
    return { x: Math.round(jepit(rect.x, area.x, area.x + area.w - d)), y: Math.round(jepit(rect.y - d - jarak, area.y, area.y + area.h - d)), sisi: "terpaksa" };
  }

  // ------------------------------------------------------------------ keadaan per frame
  function kalimatAktif(A, lokal) {
    var i = -1;
    for (var n = 0; n < A.kalimat.length; n++) if (lokal >= A.kalimat[n].mulai) i = n;
    return i;
  }

  function gelapAdegan(A, lokal) {
    var masuk = 1 - keluarCubic(lokal / LEAD);
    var keluar = keluarCubic((lokal - (A.durasi - TAIL)) / TAIL);
    return Math.max(masuk, keluar);
  }

  /**
   * Keadaan satu frame adegan `layar`. opsi: { W, H, gerak: "standar" | "kurangiGerak", pad }.
   * Hasil: { kamera, kalimat (indeks), sorot: {x,y,w,h,alfa,redup}|null, lencana: {nomor,x,y,sisi,alfa}|null,
   *   kursor: {x,y}, riak: {x,y,r,alfa}|null, panel: {teks,nomor,alfa}|null, gelap }
   * `kurangiGerak` (pola prefers-reduced-motion): kamera, kursor, dan sorotan berpindah seketika
   * (tanpa zoom, geser, atau riak); tirai gelap antar adegan tetap berupa pudar.
   */
  function keadaanLayar(A, lokal, opsi) {
    opsi = opsi || {};
    var W = opsi.W || 1920, H = opsi.H || 1080, kurang = opsi.gerak === "kurangiGerak", pad = opsi.pad == null ? 14 : opsi.pad;
    var bingkai = { W: W, H: H }, gambar = A.gambar;
    var awal = overview(gambar, bingkai);
    var sasaran = A.kalimat.map(function (k) { return k.kotak ? kameraSasaran(k.kotak, gambar, bingkai) : awal; });
    var kursorTitik = [], terakhir = { x: gambar.lebar * 0.72, y: gambar.tinggi * 0.7 };
    A.kalimat.forEach(function (k, n) {
      if (k.kotak && k.langkah) terakhir = titikKursor(k.kotak);
      kursorTitik[n] = terakhir;
    });
    var kursorAwal = { x: gambar.lebar * 0.72, y: gambar.tinggi * 0.7 };

    var i = kalimatAktif(A, lokal);
    var kamera, kursorGbr = kursorAwal, sorot = null, lencana = null, riak = null, panel = null;
    if (i < 0) {
      kamera = awal;
    } else {
      var k = A.kalimat[i], rel = lokal - k.mulai;
      // LOCAL CHANGE 2: motion timeline compressed for short sentences (scale 1 for >= 75 frames).
      var skala = Math.min(1, Math.max(0.3, k.durasi / 75)), relG = rel / skala;
      var dari = i === 0 ? awal : sasaran[i - 1];
      var tk = kurang ? 1 : masukKeluarCubic(relG / GERAK);
      kamera = antaraKamera(dari, sasaran[i], tk);
      var kDari = i === 0 ? kursorAwal : kursorTitik[i - 1], kKe = kursorTitik[i];
      var tc = kurang ? (relG >= KURSOR_MULAI ? 1 : 0) : masukKeluarCubic((relG - KURSOR_MULAI) / KURSOR_LAMA);
      kursorGbr = { x: lerp(kDari.x, kKe.x, tc), y: lerp(kDari.y, kKe.y, tc) };
      if (k.kotak) {
        var lanjutSama = i + 1 < A.kalimat.length && A.kalimat[i + 1].fokus === k.fokus;
        var masuk = keluarCubic((relG - SOROT_MULAI) / SOROT_LAMA);
        var keluar = lanjutSama ? 1 : 1 - keluarCubic((rel - (k.durasi - 6)) / 6);
        var alfa = masuk * keluar;
        if (alfa > 0) {
          var a = keLayar(kamera, k.kotak.x, k.kotak.y, W), z = kamera.z;
          var r = { x: Math.round(a.x - pad), y: Math.round(a.y - pad), w: Math.round(k.kotak.w * z + 2 * pad), h: Math.round(k.kotak.h * z + 2 * pad) };
          sorot = { x: r.x, y: r.y, w: r.w, h: r.h, alfa: bulat(alfa, 3), redup: r.w * r.h < 0.38 * W * H };
          if (k.nomor) lencana = { nomor: k.nomor, alfa: bulat(alfa, 3) };
        }
        if (k.klik && !kurang) {
          var p = (relG - RIAK_MULAI) / RIAK_LAMA;
          if (p >= 0 && p < 1) {
            var tt = keLayar(kamera, kKe.x, kKe.y, W);
            riak = { x: bulat(tt.x, 1), y: bulat(tt.y, 1), r: bulat(14 + 64 * keluarCubic(p), 1), alfa: bulat(1 - p, 3) };
          }
        }
      }
      if (k.teksPanel) panel = { teks: k.teksPanel, nomor: k.nomor, alfa: bulat(keluarCubic(rel / PANEL_LAMA), 3) };
    }
    var kursor = keLayar(kamera, kursorGbr.x, kursorGbr.y, W);
    return { kamera: kamera, kalimat: i, sorot: sorot, lencana: lencana, kursor: { x: bulat(kursor.x, 1), y: bulat(kursor.y, 1) }, riak: riak, panel: panel, gelap: bulat(gelapAdegan(A, lokal), 3) };
  }

  var api = {
    cariKotak: cariKotak, periksaManifest: periksaManifest, profilEfektif: profilEfektif, rencana: rencana,
    kameraSasaran: kameraSasaran, overview: overview, keadaanLayar: keadaanLayar, posisiLencana: posisiLencana,
    gelapAdegan: gelapAdegan, keLayar: keLayar, masukKeluarCubic: masukKeluarCubic, keluarCubic: keluarCubic,
    konstanta: { LEAD: LEAD, TAIL: TAIL, GERAK: GERAK, MAKS_LANGKAH: MAKS_LANGKAH, MAKS_TEKS: MAKS_TEKS, MIN_DETIK: MIN_DETIK, MAKS_DETIK: MAKS_DETIK, HOLD_DETIK: HOLD_DETIK, TETAP_DETIK: TETAP_DETIK },
  };
  g.PanduanLangkah = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
