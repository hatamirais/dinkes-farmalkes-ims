# -*- coding: utf-8 -*-
"""Shared library for the formal-document generators (user guide PDF and SOP PDF).

Everything organization-specific comes from files, never from code:
  - docs/dokumen-formal.profil.json      organization, officials, document status, legal basis, product version
  - VERSION                              application version
  - docs/dokumen-formal/peta-bab.md      chapter map (parsed by parse_peta.py)
  - docs/dokumen-formal/peta-sop.md      SOP map
  - docs/dokumen-formal/screenshots/     PNG screenshots and manifest.json (box coordinates by label)

Standard library only. PDFs are printed by headless Chrome from a local file:// page (no network).
"""

import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DOCS = os.path.join(ROOT, "docs")
FORMAL = os.path.join(DOCS, "dokumen-formal")
SHOTS = os.path.join(FORMAL, "screenshots")
OUT_DIR = os.path.join(FORMAL, "keluaran")

MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
          "September", "Oktober", "November", "Desember"]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
EMPTY = "[ ...... ]"


def die(msg):
    sys.stderr.write("ERROR: " + msg + "\n")
    sys.exit(1)


# ------------------------------------------------------------------------------------- profile and version

def load_profile():
    path = os.environ.get("PROFIL_DOKUMEN") or os.path.join(DOCS, "dokumen-formal.profil.json")
    if not os.path.isfile(path):
        die("profile not found: " + path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def app_version(profile):
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        ver = f.read().strip().lstrip("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", ver):
        die("VERSION is not X.Y.Z: " + ver)
    pv = str(profile.get("produk", {}).get("versi", "")).strip().lstrip("v")
    if pv != ver:
        die("produk.versi in the profile (%s) differs from VERSION (%s): update the profile first (gate D9)." % (pv, ver))
    return ver


def date_id(iso):
    """'2026-12-15' -> '15 Desember 2026'; anything else becomes the empty-field marker."""
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return EMPTY
    return "%d %s %s" % (int(m.group(3)), MONTHS[int(m.group(2)) - 1], m.group(1))


def is_placeholder(v):
    t = str(v).strip() if v is not None else ""
    return t == "" or bool(re.search(r"\[[^\]]*\]", t)) or bool(re.fullmatch(r"\.{3,}", t))


def is_draft(profile):
    return profile.get("dokumen", {}).get("status", "draft") == "draft"


def official(profile, role):
    for p in profile.get("pejabat", []):
        if p.get("peran") == role:
            return p
    return {}


def pdf_name(kind, app_ver, profile):
    status = "draf" if is_draft(profile) else "sah"
    return "%s-v%s-%s-%s.pdf" % (kind, app_ver, status, profile["dokumen"]["versi"])


# ---------------------------------------------------------------------------------------- text cleaning

# Internal annotations that must never reach a lay reader.
INTERNAL_RES = [
    re.compile(r"AGENTS\.md"),
    re.compile(r"\b_check_\w+"),
    re.compile(r"\b\w+\.py\b"),
    re.compile(r"\b[a-z_]+\.(?:add|change|delete|view|select|aggregate)_\w+"),
    re.compile(r"\b[A-Z][A-Z0-9]+(?:_[A-Z0-9]+)+\b"),
    re.compile(r"\b\w*Validator\b"),
    re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b"),
    re.compile(r"\b(?:has_perm|perm_required|ModuleAccess|AuthorityExercise|OpnameAuthority)\b"),
    re.compile(r"\bIzin Django\b|\bizin Django\b"),
    re.compile(r"\bUI-\d{3}"),
    re.compile(r"\bDjango\b|\bHTMX\b|\bledger\b|\b403\b|\bdi?tangkap\b|\bkode\s+`"),
    re.compile(r"(?<![\w.)\"])/[a-z][\w<>-]*/"),
]


def _has_internal(s):
    return any(r.search(s) for r in INTERNAL_RES)


def _drop_internal_parens(t):
    """Remove (...) groups that hold internal references; keep their non-internal ';' segments."""
    pat = re.compile(r"\s*\(([^()]*)\)")

    def repl(m):
        inner = m.group(1)
        if not _has_internal(inner):
            return m.group(0)
        keep = [seg.strip() for seg in inner.split(";") if seg.strip() and not _has_internal(seg)]
        return (" (" + "; ".join(keep) + ")") if keep else ""

    prev = None
    while prev != t:
        prev = t
        t = pat.sub(repl, t)
    return t


# Plain-language replacements for technical wording (applied before the lint).
LAY = [
    (re.compile(r"\s*\(ledger\)"), ""),
    (re.compile(r"ledger hanya-tambah"), "hanya bertambah"),
    (re.compile(r"\bledger\b"), "catatan stok"),
    (re.compile(r"\s*\(403\)"), ""),
    (re.compile(r"\b([Hh])alaman 403\b"), r"\1alaman penolakan akses"),
    (re.compile(r"memperoleh 403"), "ditolak aksesnya"),
    (re.compile(r"\b403\b"), "penolakan akses"),
    (re.compile(r"Admin Django|Django Admin"), "Admin Panel"),
]


def _split_top(t, sep):
    """Split on sep outside parentheses and double quotes."""
    out, depth, quote, cur = [], 0, False, []
    for ch in t:
        if ch == '"':
            quote = not quote
        elif ch == "(" and not quote:
            depth += 1
        elif ch == ")" and not quote:
            depth = max(0, depth - 1)
        if ch == sep and depth == 0 and not quote:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def clean(t):
    """Strip internal markers from reader-facing text: [cek]/[pemilik] tags, code references, backticks."""
    t = re.sub(r"\s*\[(?:cek|pemilik)[^\]]*\]", "", t)
    for rx, sub in LAY:
        t = rx.sub(sub, t)
    t = _drop_internal_parens(t)
    # top-level ';' segments that only carry internal references (e.g. "izin Django: users.add_user")
    segs = _split_top(t, ";")
    if len(segs) > 1:
        kept = [x for x in segs if not re.match(r"\s*[Ii]zin Django\b", x) and not _has_internal(re.sub(r"\([^()]*\)", "", x))]
        if kept and len(kept) != len(segs):
            t = "; ".join(x.strip() for x in kept)
            if segs[-1].rstrip().endswith(".") and not t.rstrip().endswith("."):
                t = t.rstrip() + "."
    sentences = re.split(r"(?<=[.!?])\s+", t)
    sentences = [x for x in sentences if not re.match(r"[Ii]zin Django\b", x)]
    t = " ".join(sentences)
    t = t.replace("`", "")
    t = re.sub(r"\(\s*\)", "", t)
    t = re.sub(r"\s+([.,;:])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip()
    return t


# CSV header names a user must type; they are part of the task, not internal code.
ALLOWED_TOKENS = {"full_name", "facility_code", "is_active", "document_number", "effective_date"}


def leftover_internal(t):
    """Return the internal-looking tokens still present in t (used as a build-time lint)."""
    found = [m.group(0) for r in INTERNAL_RES for m in r.finditer(t)]
    return [x for x in found if x not in ALLOWED_TOKENS]


def inline_html(text):
    """Escape and render **bold** and *italic*."""
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return t


def esc(t):
    return html.escape(str(t), quote=True)


# ----------------------------------------------------------------------------------------- screenshots

def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        die("not a PNG file: " + path)
    w, h = struct.unpack(">II", head[16:24])
    return w, h


class Shots:
    """Screenshot manifest access. Boxes are CSS px; multiply by viewport.scale for image px."""

    def __init__(self):
        path = os.path.join(SHOTS, "manifest.json")
        if not os.path.isfile(path):
            die("screenshot manifest not found: " + path)
        with open(path, encoding="utf-8") as f:
            self.manifest = json.load(f)
        self.by_id = {e["id"]: e for e in self.manifest}
        self.used = set()

    def resolve(self, sid):
        """Mobile captures carry a '-mobile' suffix in the manifest; the chapter map uses the short id."""
        if sid in self.by_id:
            return sid
        if sid + "-mobile" in self.by_id:
            return sid + "-mobile"
        die("screenshot id not in manifest: %s" % sid)

    def get(self, sid):
        return self.by_id[self.resolve(sid)]

    def image_path(self, sid):
        p = os.path.join(SHOTS, self.resolve(sid) + ".png")
        if not os.path.isfile(p):
            die("screenshot file missing: " + p)
        return p

    def box(self, sid, label):
        shot = self.get(sid)
        sid = shot["id"]
        for b in shot["boxes"]:
            if b["label"] == label:
                return b
        for b in shot["boxes"]:
            if b["label"].strip().lower() == label.strip().lower():
                return b
        die("label '%s' not found in %s; available labels: %s" % (label, sid, "; ".join(b["label"] for b in shot["boxes"])))


def figure_html(shots, sid, marks, number_prefix, caption, alt, max_w_mm=172, max_h_mm=118):
    """One figure. marks = [(step_number, label), ...]. Crops with CSS (no image library needed).

    Page coordinates: the image holds viewport.scale image px per CSS px; the page extent in CSS px is
    image_size / scale, which also covers full-page captures taller than the viewport.
    """
    shot = shots.get(sid)
    sid = shot["id"]
    shots.used.add(sid)
    path = shots.image_path(sid)
    iw, ih = png_size(path)
    scale = float(shot["viewport"].get("scale", 1)) or 1.0
    pw, ph = iw / scale, ih / scale          # page extent in CSS px
    vw = shot["viewport"]["width"]
    mobile = vw < 800

    # group steps by label so identical boxes are drawn once with several badges
    grouped = []
    for n, label in marks:
        b = shots.box(sid, label)
        for g in grouped:
            if g["label"] == b["label"]:
                g["nums"].append(n)
                break
        else:
            grouped.append({"label": b["label"], "box": b, "nums": [n]})

    hint = grouped if grouped else [{"box": b} for b in shot["boxes"]]
    if hint:
        x0 = min(g["box"]["x"] for g in hint)
        y0 = min(g["box"]["y"] for g in hint)
        x1 = max(g["box"]["x"] + g["box"]["w"] for g in hint)
        y1 = max(g["box"]["y"] + g["box"]["h"] for g in hint)
        if mobile:
            cx, cy, cw, ch = 0, 0, pw, min(ph, pw * 1.35)
            if y1 > ch:
                cy = min(max(y1 + 60 - ch, 0), ph - ch)
        else:
            cw = min(pw, max(x1 - x0 + 300, 900))
            ch = min(ph, max(y1 - y0 + 260, cw * 0.5))
            cx = min(max((x0 + x1) / 2 - cw / 2, 0), pw - cw)
            cy = min(max((y0 + y1) / 2 - ch / 2, 0), ph - ch)
    else:
        cx, cy, cw, ch = 0, 0, pw, (min(ph, pw * 0.62) if not mobile else min(ph, pw * 1.6))

    width_mm = min(max_w_mm, max_h_mm * cw / ch)
    if mobile:
        width_mm = min(width_mm, 62)
    img_w_pct = pw / cw * 100
    left_pct = -cx / cw * 100
    top_pct = -cy / ch * 100

    parts = []
    for g in grouped:
        b = g["box"]
        pad = 4 if (b["w"] >= 40 and b["h"] >= 24) else 9
        bx, by, bw, bh = b["x"] - pad, b["y"] - pad, b["w"] + 2 * pad, b["h"] + 2 * pad
        lx, ly = (bx - cx) / cw * 100, (by - cy) / ch * 100
        lw, lh = bw / cw * 100, bh / ch * 100
        parts.append('<span class="hl" style="left:%.2f%%;top:%.2f%%;width:%.2f%%;height:%.2f%%"></span>' % (lx, ly, lw, lh))
        # badges sit on the top-left corner of the box, pulled inside the figure
        bxp = min(max(lx, 0.8), 97)
        byp = min(max(ly, 0.8), 94)
        for k, n in enumerate(g["nums"]):
            parts.append('<span class="mk" style="left:calc(%.2f%% + %dpx);top:%.2f%%">%d</span>' % (bxp, k * 17, byp, n))

    legend = ""
    if grouped:
        items = "".join('<li><span class="mkl">%s</span> %s</li>' % (
            "/".join(str(n) for n in g["nums"]), esc(g["label"])) for g in grouped)
        legend = '<ul class="legend">%s</ul>' % items
    src = "file://" + path
    return ('<figure class="fig"><div class="shot" style="aspect-ratio:%.4f;width:%.1fmm"><img src="%s" alt="%s" '
            'style="width:%.3f%%;left:%.3f%%;top:%.3f%%">%s</div><figcaption><strong>%s</strong> %s</figcaption>%s</figure>'
            % (cw / ch, width_mm, esc(src), esc(alt), img_w_pct, left_pct, top_pct, "".join(parts),
               esc(number_prefix), inline_html(caption), legend))


# --------------------------------------------------------------------------------------------- Chrome

def find_chrome():
    c = os.environ.get("CHROME_BIN")
    if c and os.path.exists(c):
        return c
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    die("Chrome/Chromium not found; set CHROME_BIN.")


def html_to_pdf(html_text, pdf_out, tmp_root=None):
    """Print html_text with headless Chrome. The page only references local file:// resources."""
    chrome = find_chrome()
    with tempfile.TemporaryDirectory(prefix="dokumen-formal-", dir=tmp_root) as tmp:
        hp = os.path.join(tmp, "in.html")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(html_text)
        tmp_pdf = os.path.join(tmp, "out.pdf")
        cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
               "--no-pdf-header-footer", "--allow-file-access-from-files", "--disable-extensions",
               "--user-data-dir=" + os.path.join(tmp, "profile"), "--print-to-pdf=" + tmp_pdf, "file://" + hp]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
        if not os.path.isfile(tmp_pdf) or os.path.getsize(tmp_pdf) < 1000:
            die("Chrome failed to create the PDF: " + r.stderr.decode("utf-8", "replace")[-600:])
        shutil.copyfile(tmp_pdf, pdf_out)


def pdf_pages(pdf):
    out = subprocess.run(["pdfinfo", pdf], stdout=subprocess.PIPE, text=True, check=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", out).group(1))


def pdf_page_texts(pdf):
    """Text of each page (list index = page - 1)."""
    n = pdf_pages(pdf)
    out = subprocess.run(["pdftotext", "-layout", pdf, "-"], stdout=subprocess.PIPE, text=True, check=True).stdout
    pages = out.split("\f")
    if len(pages) > n:
        pages = pages[:n]
    return pages


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def chapter_ref_map(chapters):
    return {c["id"]: c["number"] for c in chapters}


def refs_to_numbers(text, idmap):
    """Replace chapter ids (T-XXX-NN, also 'T-PKM-09/10') by 'Bab N' for lay readers."""
    def pair(m):
        a = idmap.get("T-%s-%s" % (m.group(1), m.group(2)))
        b = idmap.get("T-%s-%s" % (m.group(1), m.group(3)))
        return "Bab %s dan Bab %s" % (a, b) if a and b else m.group(0)

    t = re.sub(r"T-([A-Z]{3})-(\d{2})/(\d{2})", pair, text)

    def single(m):
        n = idmap.get(m.group(0))
        return "Bab %d" % n if n else m.group(0)

    t = re.sub(r"T-[A-Z]{3}-\d{2}", single, t)
    return re.sub(r"\b([Bb])ab (Bab \d+)", r"\2", t)


def compress_numbers(nums):
    """[1,2,3,5,7,8] -> '1-3, 5, 7-8'."""
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else ("%d, %d" % (nums[i], nums[j]) if j == i + 1 else "%d–%d" % (nums[i], nums[j])))
        i = j + 1
    return ", ".join(out)


def locate_pages(pdf, marker_ids):
    """First-pass helper: find the page of each invisible '@@id@@' marker printed into the PDF."""
    pages = {}
    for i, t in enumerate(pdf_page_texts(pdf), 1):
        for m in re.finditer(r"@@([A-Za-z0-9_-]+)@@", t):
            pages.setdefault(m.group(1), i)
    missing = [m for m in marker_ids if m not in pages]
    if missing:
        die("page markers not found in the first-pass PDF: " + ", ".join(missing[:5]))
    return pages
