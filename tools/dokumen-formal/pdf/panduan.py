# -*- coding: utf-8 -*-
"""Builds the user guide PDF (A4 portrait) from the single sources:
profile JSON, VERSION, peta-bab.md, panduan-umum.md and the screenshot manifest.

Usage: python3 panduan.py [--html-only]
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dokumen_lib import (FORMAL, HERE, OUT_DIR, ROOT, EMPTY, Shots, app_version, chapter_ref_map, clean, compress_numbers,
                         date_id, die, esc, figure_html, html_to_pdf, inline_html, is_draft, is_placeholder, leftover_internal,
                         load_profile, locate_pages, pdf_name, pdf_pages, pdf_page_texts, refs_to_numbers, write_text)
from parse_peta import parse_bab, parse_umum, ROLE_NAMES

REQUIRED_UMUM = ["Cara memakai panduan", "Sekilas aplikasi", "Peran pengguna", "Cara membaca hak akses", "Persiapan"]
LEVEL_CLASS = {"Tidak Ada": "lv-0", "Lihat": "lv-1", "Operasional": "lv-2", "Persetujuan": "lv-3", "Kelola": "lv-4"}


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def fmt(text, idmap):
    """Clean one reader-facing string and render its inline markup."""
    t = refs_to_numbers(clean(text), idmap)
    left = leftover_internal(t)
    if left:
        die("internal token(s) left in reader text: %s | %s" % (left, t[:160]))
    return inline_html(t)


def placeholder_html(value):
    """Profile values that are still `[...]` placeholders stay visible, highlighted."""
    if is_placeholder(value):
        return '<span class="placeholder">%s</span>' % esc(value)
    return esc(value)


def split_bullets(text):
    return [x.strip() for x in re.split(r";\s+", text) if x.strip()]


# ------------------------------------------------------------------------------------------- sections

def cover_html(profile, ver, doc_title):
    org = profile["organisasi"]
    dok = profile["dokumen"]
    logo = org.get("logo", "")
    logo_path = os.path.join(ROOT, logo) if logo and not is_placeholder(logo) else None
    if logo_path and os.path.isfile(logo_path):
        logo_html = '<img class="logo-img" src="file://%s" alt="Logo">' % esc(logo_path)
    else:
        logo_html = '<div class="logo">Logo instansi<br>(menunggu berkas resmi)</div>'
    draft = is_draft(profile)
    rows = [
        ("Versi aplikasi", "v" + ver),
        ("Versi dokumen", dok["versi"]),
        ("Tanggal", date_id(dok.get("tanggal_pembuatan"))),
        ("Status", "DRAF (belum disahkan)" if draft else "Disahkan"),
    ]
    tbl = "".join("<tr><th>%s</th><td>%s</td></tr>" % (esc(k), esc(v)) for k, v in rows)
    note = '<div class="draf-big">DRAF</div><div class="draf-note">Dokumen ini belum disahkan dan dapat berubah.</div>' if draft else ""
    return ('<section class="cover">%s<div class="org">%s<br>%s<br>%s</div>'
            '<h1>%s</h1><h2>%s</h2>%s<table class="ident">%s</table></section>'
            % (logo_html, esc(org["nama_induk"]), esc(org["unit_kerja"]), esc(org["nama"]), esc(doc_title),
               esc(profile["produk"]["nama"]), note, tbl))


def reader_map_html(bab, idmap):
    chapters = bab["chapters"]
    rows = []
    for role in ROLE_NAMES:
        nums = [c["number"] for c in chapters if role in c["readers"]]
        first = [c["number"] for c in chapters if role in c["readers"] and c["group"] == "core"]
        rows.append("<tr><td><strong>%s</strong></td><td style='text-align:center'>%d</td><td>Bab %s</td></tr>" % (
            esc(role), len(nums), esc(compress_numbers(nums))))
    return ('<table class="plain"><tr><th style="width:36mm">Pembaca</th><th style="width:20mm">Jumlah bab</th>'
            '<th>Bab yang relevan</th></tr>%s</table>' % "".join(rows))


def blocks_html(blocks, idmap):
    out = []
    for kind, val in blocks:
        if kind == "p":
            out.append("<p>%s</p>" % fmt(val, idmap))
        elif kind == "ul":
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % fmt(x, idmap) for x in val))
        elif kind == "h3":
            out.append('<h3 class="sub">%s</h3>' % esc(val))
        elif kind == "table_rows":
            rows = [r for r in val if not all(re.fullmatch(r"-+", c) for c in r)]
            head, body = rows[0], rows[1:]
            out.append('<table class="plain"><tr>%s</tr>%s</table>' % (
                "".join("<th>%s</th>" % esc(h) for h in head),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % fmt(c, idmap) for c in r) for r in body)))
    return "".join(out)


def split_table(blocks):
    """Return (blocks_before_table, table_rows, blocks_after) for a section with exactly one table."""
    for i, (k, v) in enumerate(blocks):
        if k == "table_rows":
            return blocks[:i], [r for r in v if not all(re.fullmatch(r"-+", c) for c in r)], blocks[i + 1:]
    return blocks, None, []


def overview_html(umum, bab, idmap):
    blocks = umum["Sekilas aplikasi"]
    before, rows, after = split_table(blocks)
    if rows is None:
        die("panduan-umum.md: tabel 'Kegunaan tiap kelompok' tidak ada di bagian Sekilas aplikasi")
    uses = {r[0]: r[1] for r in rows[1:]}
    titles = [g["title"] for g in bab["groups"]]
    missing = [t for t in titles if t not in uses]
    if missing:
        die("panduan-umum.md: kelompok tanpa keterangan kegunaan: " + "; ".join(missing))
    extra = [t for t in uses if t not in titles]
    if extra:
        die("panduan-umum.md: kelompok yang tidak ada di peta bab: " + "; ".join(extra))
    trs = []
    for g in bab["groups"]:
        nums = [c["number"] for c in g["chapters"]]
        trs.append("<tr><td><strong>%s</strong></td><td>%s</td><td style='white-space:nowrap'>Bab %s</td></tr>" % (
            esc(g["title"]), fmt(uses[g["title"]], idmap), esc(compress_numbers(nums))))
    tbl = '<table class="plain"><tr><th style="width:45mm">Kelompok bab</th><th>Kegunaan</th><th style="width:22mm">Bab</th></tr>%s</table>' % "".join(trs)
    return blocks_html(before, idmap) + tbl + blocks_html(after, idmap)


def roles_html(umum, bab, idmap):
    before, rows, after = split_table(umum["Peran pengguna"])
    tbl = ""
    if rows:
        tbl = '<table class="plain"><tr>%s</tr>%s</table>' % (
            "".join("<th>%s</th>" % esc(h) for h in rows[0]),
            "".join("<tr><td><strong>%s</strong></td><td>%s</td></tr>" % (esc(r[0]), fmt(r[1], idmap)) for r in rows[1:]))
    return blocks_html(before, idmap) + tbl + blocks_html(after, idmap)


def access_table_html(bab):
    roles = bab["roles"]
    head = "<tr><th>Modul</th>%s</tr>" % "".join("<th>%s</th>" % esc(r) for r in roles)
    rows = []
    for a in bab["access"]:
        cells = "".join('<td class="%s">%s</td>' % (LEVEL_CLASS.get(lv, ""), esc(lv)) for lv in a["levels"])
        rows.append("<tr><td>%s</td>%s</tr>" % (esc(a["module"]), cells))
    return '<table class="acc">%s%s</table>' % (head, "".join(rows))


def fail_row(raw, idmap):
    """'Pesan/gejala "X": Y' -> (X, Y). Falls back to splitting at the first ': '."""
    t = clean(raw)
    m = re.match(r'^(?:Pesan/gejala|Pesan|Gejala)\s*(.*?)"?:\s+(.+)$', t)
    m2 = re.match(r'^(?:Pesan/gejala|Pesan|Gejala)\s*(".*?")\s*:\s+(.+)$', t)
    if m2:
        a, b = m2.group(1), m2.group(2)
    elif m:
        a, b = m.group(1), m.group(2)
    else:
        a, b = "", t
    return fmt(a.strip() or "Lihat keterangan di sebelah kanan", idmap), fmt(b, idmap)


def chapter_html(ch, shots, idmap, mark):
    num = ch["number"]
    parts = []
    head = '<h2>%s<span class="no">Bab %d</span>%s</h2>' % (mark("bab-%d" % num), num, esc(clean(ch["title"])))
    parts.append('<section class="bab" id="bab-%d">' % num)

    siapa = clean(ch["siapa"])
    siapa = re.sub(r"^Peran bawaan yang memenuhi:\s*", "Jabatan (pengaturan bawaan): ", siapa)
    siapa = re.sub(r";\s*syarat modul (.+?) minimal (\w+)", r", dengan akses modul \1 minimal \2", siapa)
    sebelum = split_bullets(clean(ch["sebelum"]))
    meta = [("Tujuan", "<p style='margin:0'>%s</p>" % fmt(ch["tujuan"], idmap)),
            ("Siapa", "<p style='margin:0'>%s</p>" % fmt(siapa, idmap)),
            ("Sebelum mulai", "<ul>%s</ul>" % "".join("<li>%s</li>" % fmt(x, idmap) for x in sebelum))]
    parts.append('<div class="bab-head">'+head+'<table class="meta">%s</table><h3>Langkah</h3></div>' % "".join(
        "<tr><th>%s</th><td>%s</td></tr>" % (k, v) for k, v in meta))

    # group consecutive steps by screen; the figure follows the last step of a run
    runs = []
    for st in ch["steps"]:
        if st["shot"] is None and runs:
            runs[-1]["steps"].append(st)
        elif runs and runs[-1]["shot"] == st["shot"]:
            runs[-1]["steps"].append(st)
        else:
            runs.append({"shot": st["shot"], "steps": [st]})
    shown = set()
    fig_no = 0
    for run in runs:
        for st in run["steps"]:
            parts.append('<div class="step"><div class="n">%d</div><div class="x">%s</div></div>' % (st["n"], fmt(st["text"], idmap)))
        if run["shot"]:
            marks = [(st["n"], st["label"]) for st in run["steps"] if st["shot"]]
            fig_no += 1
            shot = shots.get(run["shot"])
            shown.add(shot["id"])
            parts.append(figure_html(shots, run["shot"], marks, "Gambar %d.%d." % (num, fig_no),
                                     clean(shot["title"]), clean(shot["description"])))
    extra = [g for g in ch["gambar"] if shots.get(g)["id"] not in shown]
    if extra:
        parts.append("<h3>Tampilan terkait</h3>")
        for g in extra:
            fig_no += 1
            shot = shots.get(g)
            shown.add(shot["id"])
            parts.append(figure_html(shots, g, [], "Gambar %d.%d." % (num, fig_no), clean(shot["title"]), clean(shot["description"])))

    parts.append('<div class="callout ok"><span class="lbl">Hasil yang terlihat</span>%s</div>' % fmt(ch["hasil"], idmap))
    note = ch["perhatikan"]
    if ch["pemilik"]:
        note = (note + " " if note else "") + "Sebagian ketentuan pada bab ini mengikuti kebijakan instansi; tanyakan kepada pengelola aplikasi bila ragu."
    if note:
        parts.append('<div class="callout warn"><span class="lbl">Perhatikan</span>%s</div>' % fmt(note, idmap))
    if ch["gagal"]:
        rows = []
        for raw in ch["gagal"]:
            a, b = fail_row(raw, idmap)
            rows.append("<tr><td>%s</td><td>%s</td></tr>" % (a, b))
        parts.append("<h3>Jika gagal</h3><table class='fail'><tr><th>Pesan atau gejala</th><th>Yang perlu dilakukan</th></tr>%s</table>" % "".join(rows))
    parts.append("</section>")
    return "".join(parts)


def part_html(g, letter, idmap, mark):
    items = "".join("<li>Bab %d. %s</li>" % (c["number"], esc(clean(c["title"]))) for c in g["chapters"])
    return ('<div class="part">%s<h1><small>BAGIAN %s</small>%s</h1><div class="contents"><ul>%s</ul></div>' % (
        mark("part-" + g["key"]), letter, esc(g["title"]), items))


def faq_html(bab, idmap):
    out = []
    for q, a in bab["faq"]:
        out.append('<div class="faq"><div class="q">%s</div><div>%s</div></div>' % (fmt(q, idmap), fmt(a, idmap)))
    return "".join(out)


def trouble_html(bab, idmap):
    by_id = {c["id"]: c for c in bab["chapters"]}
    group_title = {g["key"]: g["title"] for g in bab["groups"]}
    order = [g["key"] for g in bab["groups"]]
    buckets = {}
    for t in bab["trouble"]:
        ids = re.findall(r"T-[A-Z]{3}-\d{2}", t["bab"])
        key = by_id[ids[0]]["group"] if ids else "core"
        buckets.setdefault(key, []).append(t)
    rows = []
    for key in order:
        if key not in buckets:
            continue
        rows.append('<tr class="grp"><td colspan="3">%s</td></tr>' % esc(group_title[key]))
        for t in buckets[key]:
            ids = re.findall(r"T-[A-Z]{3}-\d{2}", t["bab"])
            babs = ", ".join(str(by_id[i]["number"]) for i in ids)
            solusi = clean(t["solusi"])
            rows.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (fmt(t["gejala"], idmap), fmt(solusi, idmap), esc(babs)))
    return ('<table class="trouble"><tr><th style="width:40%%">Gejala di layar</th><th>Penyebab dan cara mengatasi</th>'
            '<th>Bab</th></tr>%s</table>' % "".join(rows))


def glossary_html(bab, idmap):
    items = sorted(bab["glossary"], key=lambda kv: kv[0].lower())
    return '<dl class="glossary">%s</dl>' % "".join("<dt>%s</dt><dd>%s</dd>" % (fmt(k, idmap), fmt(v, idmap)) for k, v in items)


def contact_html(profile):
    org, prod, dev = profile["organisasi"], profile["produk"], profile.get("pengembang", {})
    rows = [
        ("Unit pengelola", "%s, %s" % (org["nama"], org["unit_kerja"])),
        ("Alamat", org.get("alamat", "")),
        ("Telepon atau surel", org.get("kontak", "")),
        ("Situs resmi", org.get("situs", "")),
        ("Alamat aplikasi", prod.get("url_produksi", "")),
        ("Pengembang", dev.get("atribusi", "")),
        ("Situs pengembang", dev.get("url", "")),
    ]
    tr = "".join("<tr><th style='width:42mm'>%s</th><td>%s</td></tr>" % (esc(k), placeholder_html(v)) for k, v in rows)
    return ("<p>Hubungi unit pengelola bila Anda tidak dapat masuk, perlu akses tambahan, atau menemukan layar yang tidak sesuai dengan panduan ini. "
            "Isian yang masih berupa kurung siku akan dilengkapi oleh instansi sebelum dokumen disahkan.</p>"
            "<table class='plain'>%s</table>" % tr)


def history_html(profile, ver):
    dok = profile["dokumen"]
    status = "Draf awal, belum disahkan" if is_draft(profile) else "Disahkan"
    return ("<table class='plain'><tr><th>Versi dokumen</th><th>Tanggal</th><th>Versi aplikasi</th><th>Keterangan</th></tr>"
            "<tr><td>%s</td><td>%s</td><td>v%s</td><td>%s. Cakupan: semua modul aplikasi.</td></tr></table>"
            % (esc(dok["versi"]), esc(date_id(dok.get("tanggal_pembuatan"))), esc(ver), esc(status)))


# --------------------------------------------------------------------------------------------- assembly

def build_html(profile, ver, bab, umum, shots, pages=None, markers=False):
    """pages: {marker_id: page_number} for the table of contents (None in the first pass)."""
    idmap = chapter_ref_map(bab["chapters"])
    dok = profile["dokumen"]
    doc_title = "Panduan Pengguna"
    draft = is_draft(profile)

    def mark(mid):
        return '<span class="pgmark">@@%s@@</span>' % mid if markers else ""

    def pg(mid):
        return str(pages.get(mid, "")) if pages else "00"

    css = read("base.css") + read("panduan.css")
    hdr_left = "%s IMS · %s" % (doc_title, profile["organisasi"]["nama"])
    hdr_right = ("DRAF · Aplikasi v%s · Dokumen %s" % (ver, dok["versi"])) if draft else ("Aplikasi v%s · Dokumen %s" % (ver, dok["versi"]))
    ftr_left = "%s · %s" % (profile["organisasi"]["nama"], "Dokumen DRAF, belum disahkan" if draft else "Disahkan")
    css = (css.replace("var(--hdr-left)", '"%s"' % hdr_left).replace("var(--hdr-right)", '"%s"' % hdr_right)
              .replace("var(--ftr-left)", '"%s"' % ftr_left))

    body = [cover_html(profile, ver, doc_title)]

    # table of contents entries (page numbers filled in the second pass)
    toc = []

    def top(title, mid):
        toc.append('<div class="row top"><span class="t">%s</span><span class="dots"></span><span class="p">%s</span></div>' % (esc(title), pg(mid)))

    top("Cara memakai panduan", "sec-cara")
    top("Sekilas aplikasi", "sec-sekilas")
    top("Peran dan hak akses", "sec-peran")
    top("Persiapan", "sec-persiapan")
    for i, g in enumerate(bab["groups"]):
        letter = chr(ord("A") + i)
        toc.append('<div class="row part"><span class="t">Bagian %s. %s</span><span class="dots"></span><span class="p">%s</span></div>' % (
            letter, esc(g["title"]), pg("part-" + g["key"])))
        for c in g["chapters"]:
            toc.append('<div class="row ch"><span class="t">Bab %d. %s</span><span class="dots"></span><span class="p">%s</span></div>' % (
                c["number"], esc(clean(c["title"])), pg("bab-%d" % c["number"])))
    top("Tanya jawab", "sec-faq")
    top("Pemecahan masalah", "sec-trouble")
    top("Glosarium", "sec-glosarium")
    top("Kontak", "sec-kontak")
    top("Riwayat versi", "sec-riwayat")
    body.append('<h1 class="sec">Daftar isi</h1><div class="toc">%s</div>' % "".join(toc))

    for name in REQUIRED_UMUM:
        if name not in umum:
            die("panduan-umum.md: bagian wajib tidak ada: " + name)

    body.append('<h1 class="sec newpage">%sCara memakai panduan</h1>' % mark("sec-cara"))
    body.append(blocks_html(umum["Cara memakai panduan"], idmap))
    body.append('<h3 class="sub">Bab mana yang perlu dibaca</h3><p>Pilih bab sesuai jabatan Anda. Daftar ini dihitung dari kewenangan yang tercantum pada setiap bab.</p>')
    body.append(reader_map_html(bab, idmap))

    body.append('<h1 class="sec newpage">%sSekilas aplikasi</h1>' % mark("sec-sekilas"))
    body.append(overview_html(umum, bab, idmap))

    body.append('<h1 class="sec newpage">%sPeran dan hak akses</h1>' % mark("sec-peran"))
    body.append(roles_html(umum, bab, idmap))
    body.append('<h3 class="sub">Tingkat akses bawaan per modul</h3>')
    body.append(access_table_html(bab))
    body.append('<div style="height:3mm"></div>')
    body.append(blocks_html(umum["Cara membaca hak akses"], idmap))

    body.append('<h1 class="sec newpage">%sPersiapan</h1>' % mark("sec-persiapan"))
    body.append(blocks_html(umum["Persiapan"], idmap))

    for i, g in enumerate(bab["groups"]):
        letter = chr(ord("A") + i)
        body.append(part_html(g, letter, idmap, mark))
        for c in g["chapters"]:
            body.append(chapter_html(c, shots, idmap, mark))
        body.append("</div>")

    body.append('<h1 class="sec newpage">%sTanya jawab</h1>' % mark("sec-faq"))
    body.append(faq_html(bab, idmap))
    body.append('<h1 class="sec newpage">%sPemecahan masalah</h1>' % mark("sec-trouble"))
    body.append("<p>Tabel berikut memuat pesan atau gejala yang mungkin tampil beserta cara mengatasinya. Angka pada kolom Bab menunjuk ke bab yang menjelaskan tugasnya.</p>")
    body.append(trouble_html(bab, idmap))
    body.append('<h1 class="sec newpage">%sGlosarium</h1>' % mark("sec-glosarium"))
    body.append(glossary_html(bab, idmap))
    body.append('<h1 class="sec newpage">%sKontak</h1>' % mark("sec-kontak"))
    body.append(contact_html(profile))
    body.append('<h1 class="sec" style="margin-top:10mm">%sRiwayat versi</h1>' % mark("sec-riwayat"))
    body.append(history_html(profile, ver))

    return ('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><title>%s IMS v%s</title><style>%s</style></head><body>%s</body></html>'
            % (esc(doc_title), esc(ver), css, "".join(body)))


def main():
    html_only = "--html-only" in sys.argv
    profile = load_profile()
    ver = app_version(profile)
    bab = parse_bab(os.path.join(FORMAL, "peta-bab.md"))
    umum = parse_umum(os.path.join(FORMAL, "panduan-umum.md"))
    os.makedirs(OUT_DIR, exist_ok=True)
    out_pdf = os.path.join(OUT_DIR, pdf_name("panduan-pengguna", ver, profile))

    shots = Shots()
    marker_ids = (["sec-cara", "sec-sekilas", "sec-peran", "sec-persiapan", "sec-faq", "sec-trouble", "sec-glosarium", "sec-kontak", "sec-riwayat"]
                  + ["part-" + g["key"] for g in bab["groups"]] + ["bab-%d" % c["number"] for c in bab["chapters"]])

    html1 = build_html(profile, ver, bab, umum, shots, pages=None, markers=True)
    if html_only:
        write_text(os.path.join(OUT_DIR, "panduan-debug.html"), html1)
        print("HTML written (debug).")
        return
    tmp1 = os.path.join(OUT_DIR, ".pass1.pdf")
    html_to_pdf(html1, tmp1)
    pages = locate_pages(tmp1, marker_ids)
    os.remove(tmp1)

    shots = Shots()
    html2 = build_html(profile, ver, bab, umum, shots, pages=pages, markers=False)
    html_to_pdf(html2, out_pdf)

    # verify the table of contents against the final PDF
    texts = pdf_page_texts(out_pdf)
    bad = []
    for c in bab["chapters"]:
        p = pages["bab-%d" % c["number"]]
        text = texts[p - 1].replace("\n", " ")
        if not re.search(r"Bab %d(?!\d)" % c["number"], text) or clean(c["title"])[:14] not in re.sub(r"\s+", " ", text):
            bad.append("Bab %d (expected page %d)" % (c["number"], p))
    if bad:
        print("WARNING: chapter headings not on the page listed in the table of contents: " + "; ".join(bad[:8]))
    print("Guide: %s (%d pages, %d chapters, %d screenshots used)" % (out_pdf, pdf_pages(out_pdf), len(bab["chapters"]), len(shots.used)))


if __name__ == "__main__":
    main()
