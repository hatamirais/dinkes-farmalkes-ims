# -*- coding: utf-8 -*-
"""Builds the SOP PDF (A4 landscape, PermenPAN-RB 35/2012 frame) from the profile, VERSION and peta-sop.md.

Per procedure: identity page (13 elements), swimlane flowchart (SVG), activity table with quality standards.
Every time value is marked "usulan" in the source and stays marked here. Number, effective date, signature and
stamp stay empty fields until an official approves (gate D6).

Usage: python3 sop.py [--html-only]
"""

import os
import re
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dokumen_lib import (EMPTY, FORMAL, HERE, OUT_DIR, app_version, clean, compress_numbers, date_id, die, esc, html_to_pdf,
                         inline_html, is_draft, is_placeholder, leftover_internal, load_profile, locate_pages, official,
                         pdf_name, pdf_pages, pdf_page_texts, refs_to_numbers, write_text)
from parse_peta import parse_bab, parse_sop


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


def fmt(text, idmap):
    t = refs_to_numbers(clean(text), idmap)
    left = leftover_internal(t)
    if left:
        die("internal token(s) left in SOP text: %s | %s" % (left, t[:160]))
    return inline_html(t)


def items_html(text, idmap):
    parts = [p.strip()[:1].upper() + p.strip()[1:] for p in re.split(r";\s+", clean(text)) if p.strip()]
    if len(parts) == 1:
        return fmt(parts[0], idmap)
    return "<ul>%s</ul>" % "".join("<li>%s</li>" % fmt(p, idmap) for p in parts)


def placeholder_html(value):
    if is_placeholder(value):
        return '<span class="placeholder">%s</span>' % esc(value)
    return esc(value)


# ------------------------------------------------------------------------------------------ lanes and flow

def lane_aliases(name):
    return [a.strip().rstrip(".") for a in re.split(r"\s*/\s*", name) if a.strip()]


def assign_lanes(sop):
    """Pick one swimlane per step from its executor text; lanes keep the order of first appearance."""
    lanes = sop["pelaksana"]
    alias = [(i, a.lower()) for i, ln in enumerate(lanes) for a in lane_aliases(ln)]
    used, assign = [], []
    for st in sop["steps"]:
        first = re.split(r"\s*[;/(]\s*", st["pelaksana"])[0].strip().lower()
        hit = None
        for i, a in sorted(alias, key=lambda x: -len(x[1])):
            if first.startswith(a) or a.startswith(first):
                hit = i
                break
        if hit is None:
            die("%s: executor '%s' of activity %d does not match any lane (%s)" % (sop["kode"], st["pelaksana"], st["no"], "; ".join(lanes)))
        if hit not in used:
            used.append(hit)
        assign.append(hit)
    order = {orig: k for k, orig in enumerate(used)}
    return [lanes[i] for i in used], [order[a] for a in assign]


def parse_flow(sop, n):
    """Return per-step edge specs: list of (target, label) with targets 1..n or n+1 for the end node."""
    edges = {}
    for st in sop["steps"]:
        i, alur, sym = st["no"], st["alur"], st["simbol"]
        outs, question = [], None
        if sym == "keputusan":
            parts = [p.strip() for p in alur.split(";")]
            if len(parts) != 3 or not parts[0].endswith("?"):
                die("%s: decision %d needs 'Question?; Ya: N; Tidak: M' in column Alur, found '%s'" % (sop["kode"], i, alur))
            question = parts[0]
            for p in parts[1:]:
                m = re.fullmatch(r"(Ya|Tidak):\s*(\d+|selesai)", p)
                if not m:
                    die("%s: bad branch '%s' in activity %d" % (sop["kode"], p, i))
                tgt = n + 1 if m.group(2) == "selesai" else int(m.group(2))
                if tgt < 1 or tgt > n + 1:
                    die("%s: branch target %s out of range in activity %d" % (sop["kode"], m.group(2), i))
                outs.append((tgt, m.group(1)))
        else:
            if alur not in ("-", "opsional"):
                die("%s: column Alur of activity %d must be '-' or 'opsional', found '%s'" % (sop["kode"], i, alur))
            outs.append((i + 1, ""))
        edges[i] = {"outs": outs, "question": question}
    return edges


def short_label(st, max_chars=92):
    t = clean(st["kegiatan"])
    t = re.split(r";\s+", t)[0]
    t = re.sub(r"\s*\([^)]*\)", "", t)
    if len(t) > max_chars:
        t = t[:max_chars].rsplit(" ", 1)[0] + "…"
    return t


def wrap(text, width):
    return textwrap.wrap(text, width=max(8, width), break_long_words=False) or [""]


def flow_svg(sop):
    n = len(sop["steps"])
    lanes, lane_of = assign_lanes(sop)
    nl = len(lanes)
    edges = parse_flow(sop, n)
    W = 1100.0
    lane_w = W / nl
    node_w = min(lane_w - 44, 340.0)
    header_h = 36.0
    term_h = 26.0
    gap = 18.0
    target_h = min(740.0, 560.0 + 28.0 * max(0, n - 5))
    avail = target_h - header_h - 2 * (term_h + gap)
    row_h = min(78.0, avail / n)
    node_h = row_h - gap
    font = 12.5
    chars = int(node_w * 0.88 / (font * 0.53))

    def cx(lane):
        return lane * lane_w + lane_w / 2

    # y positions: start terminator, n rows, end terminator
    y_start = header_h + 8
    y_rows = [y_start + term_h + gap + k * row_h for k in range(n)]
    y_end = y_rows[-1] + node_h + gap
    H = y_end + term_h + 8

    nodes = {}   # index -> dict(kind, cx, top, bottom, left, right, mid_y)
    nodes[0] = {"cx": cx(lane_of[0]), "top": y_start, "bottom": y_start + term_h, "w": 90.0}
    for k, st in enumerate(sop["steps"], 1):
        top = y_rows[k - 1]
        w = node_w
        nodes[k] = {"cx": cx(lane_of[k - 1]), "top": top, "bottom": top + node_h, "w": w}
    nodes[n + 1] = {"cx": cx(lane_of[-1]), "top": y_end, "bottom": y_end + term_h, "w": 90.0}
    for k, v in nodes.items():
        v["mid"] = (v["top"] + v["bottom"]) / 2
        v["left"] = v["cx"] - v["w"] / 2
        v["right"] = v["cx"] + v["w"] / 2

    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.0f %.0f" font-family="Liberation Sans, DejaVu Sans, Arial, sans-serif">' % (W, H)]
    out.append('<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#1b2430"/></marker></defs>')
    # lanes
    for i, name in enumerate(lanes):
        fill = "#f7f9fb" if i % 2 == 0 else "#ffffff"
        out.append('<rect x="%.1f" y="0" width="%.1f" height="%.1f" fill="%s" stroke="#8a95a5" stroke-width="1"/>' % (i * lane_w, lane_w, H, fill))
        out.append('<rect x="%.1f" y="0" width="%.1f" height="%.1f" fill="#0f5f66"/>' % (i * lane_w, lane_w, header_h))
        for j, ln in enumerate(wrap(name, int(lane_w / 7.2))[:2]):
            out.append('<text x="%.1f" y="%.1f" font-size="12.5" font-weight="700" fill="#fff" text-anchor="middle">%s</text>' % (
                cx(i), 15 + j * 14 if len(wrap(name, int(lane_w / 7.2))) > 1 else 22, esc(ln)))

    def text_block(x, y_mid, lines, size=font, color="#1b2430", weight="400"):
        lh = size * 1.18
        y0 = y_mid - (len(lines) - 1) * lh / 2 + size * 0.35
        return "".join('<text x="%.1f" y="%.1f" font-size="%.1f" fill="%s" font-weight="%s" text-anchor="middle">%s</text>' % (
            x, y0 + k * lh, size, color, weight, esc(ln)) for k, ln in enumerate(lines))

    # edges first (under the nodes)
    ed = []
    channel_use = {}
    for k in range(0, n + 1):
        if k == 0:
            specs = [(1, "")]
        else:
            specs = edges[k]["outs"]
        for tgt, label in specs:
            a, b = nodes[k], nodes[tgt]
            adjacent = tgt == k + 1
            if k > 0 and edges[k]["question"] is not None:
                # the branch that continues to the next row leaves from the bottom, the other from a side
                pass
            if adjacent:
                x1, y1 = a["cx"], a["bottom"]
                x2, y2 = b["cx"], b["top"]
                if abs(x1 - x2) < 1:
                    d = "M%.1f,%.1f L%.1f,%.1f" % (x1, y1, x2, y2)
                else:
                    ym = (y1 + y2) / 2
                    d = "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" % (x1, y1, x1, ym, x2, ym, x2, y2)
                lx, ly = x1 + 4, y1 + 10
            else:
                la, lb = (lane_of[k - 1] if k > 0 else lane_of[0]), (lane_of[tgt - 1] if tgt <= n else lane_of[-1])
                right = lb >= la
                xs = a["right"] if right else a["left"]
                xe = (b["left"] if lb > la else b["right"]) if lb != la else b["right"]
                if lb == la:
                    right = True
                    xs, xe = a["right"], b["right"]
                bound = (la + 1) * lane_w if right else la * lane_w
                used = channel_use.get((la, right), 0)
                channel_use[(la, right)] = used + 1
                ch = bound - 6 - 7 * used if right else bound + 6 + 7 * used
                d = "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" % (xs, a["mid"], ch, a["mid"], ch, b["mid"], xe, b["mid"])
                lx, ly = (xs + 4 if right else xs - 18), a["mid"] - 4
            ed.append('<path d="%s" fill="none" stroke="#1b2430" stroke-width="1.3" marker-end="url(#ar)"/>' % d)
            if label:
                ed.append('<text x="%.1f" y="%.1f" font-size="10.5" font-weight="700" fill="#8a1c1c">%s</text>' % (lx, ly, esc(label)))
    out.extend(ed)

    # nodes
    for lbl, idx in (("Mulai", 0), ("Selesai", n + 1)):
        v = nodes[idx]
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="#0f5f66" stroke="#0a4349"/>' % (
            v["left"], v["top"], v["w"], term_h, term_h / 2))
        out.append(text_block(v["cx"], v["mid"], [lbl], 11.5, "#fff", "700"))
    for k, st in enumerate(sop["steps"], 1):
        v = nodes[k]
        kind = st["simbol"]
        dash = ' stroke-dasharray="5,3"' if st["alur"] == "opsional" else ""
        if kind == "keputusan":
            lab = "%d. %s" % (k, edges[k]["question"])
            lines = wrap(lab, int(chars * 0.62))[:3]
            hh = node_h / 2
            pts = "%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" % (v["cx"], v["top"], v["right"], v["mid"], v["cx"], v["bottom"], v["left"], v["mid"])
            out.append('<polygon points="%s" fill="#fff4d6" stroke="#b58a00" stroke-width="1.4"/>' % pts)
        elif kind == "dokumen":
            lab = "%d. %s" % (k, short_label(st))
            lines = wrap(lab, chars)[:3]
            h = node_h
            out.append('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f T%.1f,%.1f Z" fill="#eef3f8" stroke="#44627a" stroke-width="1.4"%s/>' % (
                v["left"], v["top"], v["right"], v["top"], v["right"], v["bottom"] - 7,
                v["left"] + v["w"] * 0.75, v["bottom"] + 7, v["cx"], v["bottom"] - 3, v["left"], v["bottom"] - 7, dash))
        else:
            lab = "%d. %s" % (k, short_label(st))
            lines = wrap(lab, chars)[:3]
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="5" fill="#e3f1f2" stroke="#0f5f66" stroke-width="1.4"%s/>' % (
                v["left"], v["top"], v["w"], node_h, dash))
        out.append(text_block(v["cx"], v["mid"] - (1 if kind == "dokumen" else 0), lines))
    out.append("</svg>")
    return "".join(out)


def symbol_legend():
    def svg(inner, w=44, h=22):
        return '<svg width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (w * 1.3, h * 1.3, w, h, inner)
    term = svg('<rect x="1" y="3" width="42" height="16" rx="8" fill="#0f5f66"/>')
    proc = svg('<rect x="1" y="3" width="42" height="16" rx="3" fill="#e3f1f2" stroke="#0f5f66"/>')
    dec = svg('<polygon points="22,1 43,11 22,21 1,11" fill="#fff4d6" stroke="#b58a00"/>')
    doc = svg('<path d="M1,3 L43,3 L43,15 Q33,22 22,16 T1,15 Z" fill="#eef3f8" stroke="#44627a"/>')
    opt = svg('<rect x="1" y="3" width="42" height="16" rx="3" fill="#e3f1f2" stroke="#0f5f66" stroke-dasharray="4,2"/>')
    return ('<div class="legend-sym"><span>%s Mulai / Selesai</span><span>%s Kegiatan</span><span>%s Keputusan</span>'
            '<span>%s Dokumen atau keluaran</span><span>%s Kegiatan bila perlu</span></div>' % (term, proc, dec, doc, opt))


# ---------------------------------------------------------------------------------------------- sections

def logo_box(profile):
    return '<div class="logo">Logo instansi<br>(menunggu berkas resmi)</div>'


def kop_html(profile, sop, ver, idmap):
    org, dok = profile["organisasi"], profile["dokumen"]
    pen = official(profile, "penetap")
    nama_html = ""
    if pen.get("tampilkan_nama", True):
        nama_html = "<div>%s</div><div>%s</div>" % (placeholder_html(pen.get("nama", "")), placeholder_html(pen.get("identitas", "")))
    pembuatan = date_id(dok.get("tanggal_pembuatan"))
    revisi = ("Belum ada (versi pertama). Jadwal tinjau (usulan): %s" % date_id(dok.get("tanggal_revisi"))) if dok.get("tanggal_revisi") else "Belum ada"
    ident = sop["ident"]
    dasar = []
    for d in profile.get("dasar_hukum", []):
        mark = ""
        if not d.get("diverifikasi_pada"):
            mark = ' <span class="muted">(belum diverifikasi ke sumber resmi)</span>' if not is_placeholder(d["uraian"]) else ""
        dasar.append("<li>%s%s</li>" % (placeholder_html(d["uraian"]), mark))
    kop = ('<table class="kop">'
           '<tr><td class="instansi" rowspan="2">%s<div class="nm">%s<br>%s<br>%s</div></td>'
           '<td><span class="lbl">Nomor SOP</span><span class="field wide"></span><br><span class="lbl">Tanggal pembuatan</span>%s'
           '<br><span class="lbl">Tanggal revisi</span>%s<br><span class="lbl">Tanggal efektif</span><span class="field wide"></span></td>'
           '<td style="width:34%%"><span class="lbl">Disahkan oleh</span>%s'
           '<div class="signbox"><span class="stamp">stempel</span></div>%s</td></tr>'
           '<tr><td colspan="2" style="text-align:center"><span class="lbl">Judul SOP</span><strong style="font-size:13pt">%s</strong></td></tr></table>'
           % (logo_box(profile), esc(org["nama_induk"]), esc(org["unit_kerja"]), esc(org["nama"]),
              esc(pembuatan), esc(revisi), placeholder_html(pen.get("jabatan", "")), nama_html, esc(sop["judul"])))
    rows = [
        ("8. Dasar hukum", "<ul>%s</ul>" % "".join(dasar)),
        ("9. Keterkaitan", items_html(ident[9], idmap)),
        ("10. Peringatan", items_html(ident[10], idmap)),
        ("11. Kualifikasi pelaksana", items_html(ident[11], idmap)),
        ("12. Peralatan dan perlengkapan", items_html(ident[12], idmap)),
        ("13. Pencatatan dan pendataan", items_html(ident[13], idmap)),
    ]
    cells = ["<th>%s</th><td>%s</td>" % (esc(k), v) for k, v in rows]
    tbl = '<table class="elem">%s</table>' % "".join("<tr>%s</tr>" % "".join(cells[i:i + 2]) for i in range(0, len(cells), 2))
    return kop + tbl


def table_html(sop, idmap):
    head = ('<tr><th rowspan="2">No</th><th rowspan="2" style="width:30%">Kegiatan</th><th rowspan="2">Pelaksana</th>'
            '<th colspan="3">Mutu baku</th><th rowspan="2">Keterangan</th></tr>'
            '<tr><th>Kelengkapan</th><th>Waktu</th><th>Output</th></tr>')
    rows = []
    for st in sop["steps"]:
        waktu = fmt(re.sub(r"\s*\(usulan\)\s*$", "", st["waktu"], flags=re.I), idmap)
        rows.append('<tr><td class="no">%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s <span class="usulan">(usulan)</span></td><td>%s</td><td>%s</td></tr>' % (
            st["no"], fmt(st["kegiatan"], idmap), fmt(st["pelaksana"], idmap), fmt(st["kelengkapan"], idmap), waktu,
            fmt(st["output"], idmap), fmt(st["ket"] if st["ket"] != "-" else "", idmap) or "&ndash;"))
    return '<table class="act"><thead>%s</thead><tbody>%s</tbody></table>' % (head, "".join(rows))


def procedure_pages(profile, sop, ver, idmap, mark, bab_nums):
    refs = ", ".join("Bab %d" % idmap[i] for i in sop["bab"])
    pg1 = ('<div class="pg">%s<h1 class="sec">%s. %s</h1>%s</div>' % (mark("sop-" + sop["kode"]), esc(sop["kode"]), esc(sop["judul"]), kop_html(profile, sop, ver, idmap)))
    pg2 = ('<div class="pg"><h1 class="sec">Bagan alir %s</h1><div class="flow">%s</div>%s'
           '<p class="muted" style="margin-top:2mm;font-size:8pt">Pelaksana per lajur menurut kegiatan pertamanya. Nomor pada bagan sama dengan nomor kegiatan pada tabel.</p></div>'
           % (esc(sop["kode"]), flow_svg(sop), symbol_legend()))
    pg3 = ('<div class="pg"><h1 class="sec">Tabel kegiatan %s</h1>%s<p style="margin-top:2.5mm;font-size:8.5pt"><strong>Panduan terkait:</strong> %s.</p>'
           '<p class="muted" style="font-size:8pt">Seluruh nilai waktu pada kolom Waktu adalah usulan dan menunggu penetapan pemilik proses.</p></div>'
           % (esc(sop["kode"]), table_html(sop, idmap), esc(refs)))
    return pg1 + pg2 + pg3


def cover_pages(profile, sops, ver, pages, mark, pg):
    org, dok = profile["organisasi"], profile["dokumen"]
    draft = is_draft(profile)
    rows = [("Versi aplikasi", "v" + ver), ("Versi dokumen", dok["versi"]), ("Tanggal", date_id(dok.get("tanggal_pembuatan"))),
            ("Status", "DRAF (belum disahkan)" if draft else "Disahkan"), ("Kerangka", "Permenpan-RB Nomor 35 Tahun 2012")]
    tbl = "".join("<tr><th>%s</th><td>%s</td></tr>" % (esc(k), esc(v)) for k, v in rows)
    cover = ('<div class="pg"><div class="cover"><div class="logo">Logo instansi<br>(menunggu berkas resmi)</div>'
             '<div class="org">%s<br>%s<br>%s</div><h1>Standar Operasional Prosedur</h1><h2>%s</h2>%s'
             '<table class="ident">%s</table></div></div>'
             % (esc(org["nama_induk"]), esc(org["unit_kerja"]), esc(org["nama"]), esc(profile["produk"]["nama"]),
                '<div class="draf-big">DRAF</div>' if draft else "", tbl))
    toc = []
    for s in sops:
        toc.append('<div class="row"><span class="k">%s</span><span class="t">%s</span><span class="dots"></span><span class="p">%s</span></div>' % (
            esc(s["kode"]), esc(s["judul"]), pg("sop-" + s["kode"])))
    toc.insert(0, '<div class="row"><span class="k"></span><span class="t">Lembar pengesahan</span><span class="dots"></span><span class="p">%s</span></div>' % pg("sop-pengesahan"))
    toc_page = '<div class="pg"><h1 class="sec">Daftar prosedur</h1><div class="toc">%s</div></div>' % "".join(toc)
    return cover + toc_page


def approval_page(profile, mark):
    pen, per = official(profile, "penetap"), official(profile, "pemeriksa")

    def block(role_label, o):
        name = ""
        if o.get("tampilkan_nama", True):
            name = "<div>%s</div><div>%s</div><div>%s</div>" % (placeholder_html(o.get("nama", "")), placeholder_html(o.get("pangkat", "")), placeholder_html(o.get("identitas", "")))
        return ('<td><div class="role">%s</div><div>%s</div><div class="signbox"><span class="stamp">stempel</span></div>%s'
                '<div style="margin-top:2mm"><span class="lbl muted">Tempat dan tanggal penetapan:</span> %s, <span class="field"></span></div></td>'
                % (esc(role_label), placeholder_html(o.get("jabatan", "")), name, esc(profile["dokumen"].get("tempat_penetapan", ""))))

    pola = profile["dokumen"].get("pola_nomor", "")
    org = profile["organisasi"]
    shown = (pola.replace("{kode_instansi}", org.get("kode_instansi", "")).replace("{kode_unit}", org.get("kode_unit", ""))
             .replace("{urut:3}", "[urut]").replace("{bulan_romawi}", "[bulan]").replace("{tahun}", "[tahun]"))
    legal = []
    for d in profile.get("dasar_hukum", []):
        st = "belum diverifikasi ke sumber resmi" if not d.get("diverifikasi_pada") else "diverifikasi %s" % date_id(d["diverifikasi_pada"])
        legal.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (placeholder_html(d["uraian"]), placeholder_html(d.get("sumber_url", "")), esc(st)))
    return ('<div class="pg">%s<h1 class="sec">Lembar pengesahan</h1>'
            '<p>Dokumen ini berstatus DRAF. Nomor, tanggal efektif, tanda tangan, dan stempel diisi oleh pejabat penetap setelah SOP disahkan; '
            'tidak diisi oleh penyusun draf.</p>'
            '<table class="sign"><tr>%s%s</tr></table>'
            '<h2 class="sub">Pola nomor SOP</h2><p>%s <span class="muted">(nomor lengkap ditetapkan saat pengesahan)</span></p>'
            '<h2 class="sub">Dasar hukum</h2><table class="plain"><tr><th>Uraian</th><th>Sumber</th><th>Status verifikasi</th></tr>%s</table></div>'
            % (mark("sop-pengesahan"), block("Disahkan oleh (penetap)", pen), block("Diperiksa oleh (pemeriksa)", per), placeholder_html(shown), "".join(legal)))


def build_html(profile, ver, sops, idmap, pages=None, markers=False):
    dok = profile["dokumen"]
    draft = is_draft(profile)

    def mark(mid):
        return '<span class="pgmark">@@%s@@</span>' % mid if markers else ""

    def pg(mid):
        return str(pages.get(mid, "")) if pages else "00"

    css = read("base.css") + read("sop.css")
    hdr_left = "SOP IMS · %s" % profile["organisasi"]["nama"]
    hdr_right = "DRAF · Aplikasi v%s · Dokumen %s" % (ver, dok["versi"]) if draft else "Aplikasi v%s · Dokumen %s" % (ver, dok["versi"])
    ftr_left = "%s · %s" % (profile["organisasi"]["nama"], "Dokumen DRAF, belum disahkan" if draft else "Disahkan")
    css = (css.replace("var(--hdr-left)", '"%s"' % hdr_left).replace("var(--hdr-right)", '"%s"' % hdr_right)
              .replace("var(--ftr-left)", '"%s"' % ftr_left))
    body = ['<div class="watermark">DRAF</div>' if draft else ""]
    body.append(cover_pages(profile, sops, ver, pages, mark, pg))
    body.append(approval_page(profile, mark))
    for s in sops:
        body.append(procedure_pages(profile, s, ver, idmap, mark, None))
    return ('<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"><title>SOP IMS v%s</title><style>%s</style></head><body>%s</body></html>'
            % (esc(ver), css, "".join(body)))


def main():
    html_only = "--html-only" in sys.argv
    profile = load_profile()
    ver = app_version(profile)
    bab = parse_bab(os.path.join(FORMAL, "peta-bab.md"))
    idmap = {c["id"]: c["number"] for c in bab["chapters"]}
    sops = parse_sop(os.path.join(FORMAL, "peta-sop.md"))
    for s in sops:
        for cid in s["bab"]:
            if cid not in idmap:
                die("%s refers to a chapter that does not exist: %s" % (s["kode"], cid))
    os.makedirs(OUT_DIR, exist_ok=True)
    out_pdf = os.path.join(OUT_DIR, pdf_name("sop", ver, profile))
    marker_ids = ["sop-" + s["kode"] for s in sops] + ["sop-pengesahan"]
    html1 = build_html(profile, ver, sops, idmap, pages=None, markers=True)
    if html_only:
        write_text(os.path.join(OUT_DIR, "sop-debug.html"), html1)
        print("HTML written (debug).")
        return
    tmp1 = os.path.join(OUT_DIR, ".pass1-sop.pdf")
    html_to_pdf(html1, tmp1)
    pages = locate_pages(tmp1, marker_ids)
    os.remove(tmp1)
    html2 = build_html(profile, ver, sops, idmap, pages=pages, markers=False)
    html_to_pdf(html2, out_pdf)
    print("SOP: %s (%d pages, %d procedures, %d activities)" % (out_pdf, pdf_pages(out_pdf), len(sops), sum(len(s["steps"]) for s in sops)))


if __name__ == "__main__":
    main()
