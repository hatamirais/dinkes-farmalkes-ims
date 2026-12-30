# -*- coding: utf-8 -*-
"""Strict parsers for the chapter map (peta-bab.md), the SOP map (peta-sop.md) and the general sections
(panduan-umum.md). A malformed block stops the build with a message that names the chapter and the line.
"""

import re

from dokumen_lib import die


# ---------------------------------------------------------------------------------------------- helpers

def _read_lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n")


def split_row(line):
    """'| a | b |' -> ['a', 'b']. Cells never contain a pipe in the sources."""
    t = line.strip()
    if not (t.startswith("|") and t.endswith("|")):
        return None
    return [c.strip() for c in t[1:-1].split("|")]


def parse_table(lines, start):
    """Parse a markdown table starting at lines[start] (header row). Returns (header, rows, next_index)."""
    header = split_row(lines[start])
    if header is None or start + 1 >= len(lines) or not re.fullmatch(r"\|[\s|:-]+\|", lines[start + 1].strip()):
        die("tabel markdown tidak lengkap pada baris %d" % (start + 1))
    rows = []
    i = start + 2
    while i < len(lines):
        r = split_row(lines[i])
        if r is None:
            break
        if len(r) != len(header):
            die("baris tabel %d memiliki %d kolom, seharusnya %d: %s" % (i + 1, len(r), len(header), lines[i][:120]))
        rows.append(r)
        i += 1
    return header, rows, i


def section_range(lines, heading_re, level="## "):
    """Return (start, end) line indexes of the first section whose heading matches heading_re."""
    start = None
    for i, l in enumerate(lines):
        if start is None:
            if l.startswith(level) and re.search(heading_re, l):
                start = i
        elif l.startswith(level) and not l.startswith(level + "#"):
            return start, i
    if start is None:
        die("bagian tidak ditemukan: " + heading_re)
    return start, len(lines)


# ---------------------------------------------------------------------------------------- chapter map

STEP_SCREEN_RE = re.compile(r"\s*\(layar `([^`]+)`, peran tangkap ([A-Z_0-9]+), kotak: ([^()]+?)\)\s*$")
STEP_NOSHOT_RE = re.compile(r"\s*\((?:tanpa|tidak ada) layar tangkap[^)]*\)\s*$")
FIELD_RE = re.compile(r"^- \*\*([^*]+)\*\*(?: \(.*?\))?:\s*(.*)$")
REQUIRED = ["Tujuan", "Siapa", "Sebelum mulai", "Langkah", "Gambar", "Hasil yang terlihat", "Jika gagal"]
ROLE_NAMES = ["Admin", "Kepala Instalasi", "Admin Umum", "Petugas Gudang", "Auditor", "Operator Puskesmas"]


def parse_chapter(cid, title, lines, first_line):
    """lines: the lines of one chapter block (after the heading). first_line: 1-based number of the block start."""
    fields = {}
    cur = None
    for off, raw in enumerate(lines):
        ln = first_line + off
        if not raw.strip():
            continue
        m = FIELD_RE.match(raw)
        if m:
            name = m.group(1).strip()
            cur = name
            fields.setdefault(name, {"inline": m.group(2).strip(), "sub": [], "line": ln})
            if name == "[pemilik]":
                fields[name]["sub"].append(m.group(2).strip())
            continue
        if raw.startswith("  ") and cur is not None:
            fields[cur]["sub"].append((ln, raw.strip()))
            continue
        die("%s: baris %d tidak dikenali (bukan bidang '- **Nama**: isi' atau sub-baris): %s" % (cid, ln, raw[:100]))
    for name in REQUIRED:
        if name not in fields:
            die("%s: bidang wajib '%s' tidak ada" % (cid, name))
    ch = {"id": cid, "title": title}
    for name in ("Tujuan", "Siapa", "Sebelum mulai", "Hasil yang terlihat"):
        if not fields[name]["inline"]:
            die("%s: bidang '%s' kosong" % (cid, name))
        if fields[name]["sub"]:
            die("%s: bidang '%s' tidak boleh punya sub-baris" % (cid, name))
    ch["tujuan"] = fields["Tujuan"]["inline"]
    ch["siapa"] = fields["Siapa"]["inline"]
    ch["sebelum"] = fields["Sebelum mulai"]["inline"]
    ch["hasil"] = fields["Hasil yang terlihat"]["inline"]
    ch["perhatikan"] = fields["Perhatikan"]["inline"] if "Perhatikan" in fields else ""
    ch["gambar"] = re.findall(r"`([^`]+)`", fields["Gambar"]["inline"])
    if not ch["gambar"]:
        die("%s: bidang 'Gambar' tidak memuat id layar" % cid)
    steps = []
    for ln, s in fields["Langkah"]["sub"]:
        m = re.match(r"^(\d+)\. (.+)$", s)
        if not m:
            die("%s: baris %d bukan langkah bernomor: %s" % (cid, ln, s[:100]))
        num, text = int(m.group(1)), m.group(2)
        if num != len(steps) + 1:
            die("%s: nomor langkah pada baris %d adalah %d, seharusnya %d" % (cid, ln, num, len(steps) + 1))
        shot = role = label = None
        ms = STEP_SCREEN_RE.search(text)
        if ms:
            shot, role, label = ms.group(1), ms.group(2), ms.group(3).strip()
            text = text[:ms.start()]
        else:
            if "(layar `" in text:
                die("%s: langkah %d (baris %d) memuat '(layar `' tetapi bentuknya salah: %s" % (cid, num, ln, text[-120:]))
            text = STEP_NOSHOT_RE.sub("", text)
        steps.append({"n": num, "text": text.strip(), "shot": shot, "label": label})
    if not steps:
        die("%s: tidak ada langkah" % cid)
    ch["steps"] = steps
    fails = []
    for ln, s in fields["Jika gagal"]["sub"]:
        if not s.startswith("- "):
            die("%s: baris %d bukan butir '- ' pada 'Jika gagal': %s" % (cid, ln, s[:100]))
        fails.append(s[2:].strip())
    if not fails and fields["Jika gagal"]["inline"]:
        fails.append(fields["Jika gagal"]["inline"])
    ch["gagal"] = fails
    ch["pemilik"] = [x for x in fields.get("[pemilik]", {}).get("sub", [])]
    return ch


def parse_bab(path):
    lines = _read_lines(path)
    out = {}

    # section 2: roles x modules
    s, e = section_range(lines, r"^## 2\.")
    i = next((k for k in range(s, e) if lines[k].startswith("| Modul |")), None)
    if i is None:
        die("peta-bab: tabel peran dan akses modul tidak ditemukan")
    header, rows, _ = parse_table(lines, i)
    out["roles"] = header[1:]
    out["access"] = []
    for r in rows:
        out["access"].append({"module": re.sub(r"\s*\(`[^`]+`\)", "", r[0]).strip(), "levels": r[1:]})
    for need in ROLE_NAMES:
        if need not in out["roles"]:
            die("peta-bab: peran '%s' tidak ada di tabel akses (ada: %s)" % (need, ", ".join(out["roles"])))

    # section 3: chapter list (id, title, module, readers, screens)
    s, e = section_range(lines, r"^## 3\.")
    i = next((k for k in range(s, e) if lines[k].startswith("| ID |")), None)
    if i is None:
        die("peta-bab: tabel daftar bab tidak ditemukan")
    header, rows, _ = parse_table(lines, i)
    listed = {r[0]: {"title": r[1], "module": r[2], "readers": r[3], "screens": r[4]} for r in rows}

    # section 4: chapter blocks grouped by module heading
    s, e = section_range(lines, r"^## 4\.")
    groups, chapters = [], []
    k = s + 1
    cur_group = None
    while k < e:
        l = lines[k]
        mg = re.match(r"^### (.+) \((\w+)\)\s*$", l)
        if mg:
            cur_group = {"title": mg.group(1).strip(), "key": mg.group(2), "chapters": []}
            groups.append(cur_group)
            k += 1
            continue
        mc = re.match(r"^#### (T-[A-Z]{3}-\d{2}) (.+)$", l)
        if mc:
            if cur_group is None:
                die("peta-bab: bab %s berada di luar kelompok modul (baris %d)" % (mc.group(1), k + 1))
            j = k + 1
            while j < e and not lines[j].startswith("#"):
                j += 1
            ch = parse_chapter(mc.group(1), mc.group(2).strip(), lines[k + 1:j], k + 2)
            ch["group"] = cur_group["key"]
            cur_group["chapters"].append(ch)
            chapters.append(ch)
            k = j
            continue
        k += 1
    if not chapters:
        die("peta-bab: tidak ada bab tugas")
    seen = set()
    for n, ch in enumerate(chapters, 1):
        if ch["id"] in seen:
            die("peta-bab: id bab ganda " + ch["id"])
        seen.add(ch["id"])
        ch["number"] = n
        meta = listed.get(ch["id"])
        if meta is None:
            die("peta-bab: bab %s ada di bagian 4 tetapi tidak di daftar bab (bagian 3)" % ch["id"])
        if meta["title"] != ch["title"]:
            die("peta-bab: judul bab %s berbeda antara bagian 3 dan 4" % ch["id"])
        readers = [x.strip() for x in re.split(r",\s*(?![^()]*\))", meta["readers"])]
        ch["readers"] = [r for r in ROLE_NAMES if r in readers]
        ch["readers_raw"] = meta["readers"]
    if set(listed) - seen:
        die("peta-bab: bab di daftar (bagian 3) tanpa isi: " + ", ".join(sorted(set(listed) - seen)))
    out["groups"] = groups
    out["chapters"] = chapters

    # section 5: FAQ
    s, e = section_range(lines, r"^## 5\.")
    faq, seenq = [], set()
    for l in lines[s + 1:e]:
        if not l.strip():
            continue
        m = re.match(r"^- \*\*(.+?)\*\* (.+)$", l)
        if not m:
            die("peta-bab: butir tanya jawab tidak dikenali: " + l[:100])
        q = m.group(1).strip()
        if q in seenq:
            continue
        seenq.add(q)
        faq.append((q, m.group(2).strip()))
    out["faq"] = faq

    # section 6: troubleshooting table
    s, e = section_range(lines, r"^## 6\.")
    i = next((k for k in range(s, e) if lines[k].startswith("| Gejala")), None)
    if i is None:
        die("peta-bab: tabel pemecahan masalah tidak ditemukan")
    header, rows, _ = parse_table(lines, i)
    if [h.lower() for h in header[:4]] != ["gejala di layar", "penyebab", "solusi", "bab"]:
        die("peta-bab: kolom tabel pemecahan masalah tidak sesuai: %s" % header)
    out["trouble"] = [{"gejala": r[0], "penyebab": r[1], "solusi": r[2], "bab": r[3]} for r in rows]
    for t in out["trouble"]:
        for cid in re.findall(r"T-[A-Z]{3}-\d{2}", t["bab"]):
            if cid not in seen:
                die("peta-bab: pemecahan masalah merujuk bab yang tidak ada: " + cid)

    # section 7: glossary
    s, e = section_range(lines, r"^## 7\.")
    gl = []
    for l in lines[s + 1:e]:
        if not l.strip():
            continue
        m = re.match(r"^- \*\*(.+?)\*\*: (.+)$", l)
        if not m:
            die("peta-bab: butir glosarium tidak dikenali: " + l[:100])
        gl.append((m.group(1).strip(), m.group(2).strip()))
    out["glossary"] = gl
    return out


# ------------------------------------------------------------------------------------- general sections

def parse_umum(path):
    """panduan-umum.md: '## Name' sections; each holds paragraphs and '- ' bullets (list of blocks)."""
    lines = _read_lines(path)
    sections, cur = {}, None
    for i, l in enumerate(lines):
        if l.startswith("# "):
            continue
        if l.startswith("## "):
            cur = l[3:].strip()
            sections[cur] = []
            continue
        if cur is None:
            continue
        if not l.strip():
            continue
        if l.startswith("- "):
            if sections[cur] and sections[cur][-1][0] == "ul":
                sections[cur][-1][1].append(l[2:].strip())
            else:
                sections[cur].append(("ul", [l[2:].strip()]))
        elif l.startswith("### "):
            sections[cur].append(("h3", l[4:].strip()))
        elif l.startswith("|"):
            if sections[cur] and sections[cur][-1][0] == "table_rows":
                sections[cur][-1][1].append(split_row(l))
            else:
                sections[cur].append(("table_rows", [split_row(l)]))
        else:
            sections[cur].append(("p", l.strip()))
    return sections


# ------------------------------------------------------------------------------------------- SOP map

SOP_COLUMNS = ["No", "Kegiatan", "Pelaksana", "Simbol", "Alur", "Kelengkapan", "Waktu (usulan)", "Output", "Keterangan"]
SYMBOLS = {"proses", "keputusan", "dokumen"}


def parse_sop(path):
    lines = _read_lines(path)
    s0 = next((i for i, l in enumerate(lines) if l.startswith("| Kode SOP |")), None)
    if s0 is None:
        die("peta-sop: tabel ringkasan tidak ditemukan")
    header, rows, _ = parse_table(lines, s0)
    summary = {r[0]: {"kode": r[0], "judul": r[1], "modul": r[2], "kegiatan": r[3], "bab": r[4]} for r in rows}

    heads = [(i, re.match(r"^## (SOP-[A-Z]{3})\. (.+)$", l)) for i, l in enumerate(lines)]
    heads = [(i, m) for i, m in heads if m]
    sops = []
    for idx, (i, m) in enumerate(heads):
        kode, judul = m.group(1), m.group(2).strip()
        end = heads[idx + 1][0] if idx + 1 < len(heads) else next(
            (k for k in range(i + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
        block = lines[i + 1:end]
        sop = {"kode": kode, "judul": judul}
        if kode not in summary:
            die("peta-sop: %s tidak ada di tabel ringkasan" % kode)
        # identity table
        a = next((k for k, l in enumerate(block) if l.startswith("| Butir |")), None)
        if a is None:
            die("%s: tabel identitas tidak ditemukan" % kode)
        _, irows, _ = parse_table(block, a)
        ident = {}
        for r in irows:
            mm = re.match(r"^(\d+)\. (.+)$", r[0])
            if not mm:
                die("%s: butir identitas tidak dikenali: %s" % (kode, r[0]))
            ident[int(mm.group(1))] = r[1]
        if sorted(ident) != list(range(1, 14)):
            die("%s: butir identitas harus 1 sampai 13, ada: %s" % (kode, sorted(ident)))
        sop["ident"] = ident
        # Pelaksana line and status flow
        pel = next((l for l in block if l.startswith("Pelaksana:")), None)
        if pel is None:
            die("%s: baris 'Pelaksana:' tidak ditemukan" % kode)
        sop["pelaksana"] = [x.strip().rstrip(".") for x in pel[len("Pelaksana:"):].split(",") if x.strip()]
        alur = next((l for l in block if l.startswith("Alur status")), "")
        sop["alur_status"] = alur
        # procedure table
        b = next((k for k, l in enumerate(block) if l.startswith("| No |")), None)
        if b is None:
            die("%s: tabel prosedur tidak ditemukan" % kode)
        header, prow, _ = parse_table(block, b)
        if header != SOP_COLUMNS:
            die("%s: kolom tabel prosedur harus %s; ditemukan %s" % (kode, SOP_COLUMNS, header))
        steps = []
        for r in prow:
            if not r[0].isdigit() or int(r[0]) != len(steps) + 1:
                die("%s: nomor kegiatan %s tidak berurutan" % (kode, r[0]))
            rec = dict(zip(["no", "kegiatan", "pelaksana", "simbol", "alur", "kelengkapan", "waktu", "output", "ket"], r))
            rec["no"] = int(rec["no"])
            if rec["simbol"] not in SYMBOLS:
                die("%s: simbol kegiatan %d harus %s, ditemukan '%s'" % (kode, rec["no"], sorted(SYMBOLS), rec["simbol"]))
            if "usulan" not in rec["waktu"].lower():
                die("%s: nilai waktu kegiatan %d tidak ditandai 'usulan': %s" % (kode, rec["no"], rec["waktu"]))
            steps.append(rec)
        sop["steps"] = steps
        if int(summary[kode]["kegiatan"]) != len(steps):
            die("%s: ringkasan menyebut %s kegiatan tetapi tabel memuat %d" % (kode, summary[kode]["kegiatan"], len(steps)))
        ref = next((l for l in block if l.startswith("Bab panduan terkait:")), "")
        sop["bab"] = re.findall(r"T-[A-Z]{3}-\d{2}", ref)
        if not sop["bab"]:
            die("%s: 'Bab panduan terkait' kosong" % kode)
        sops.append(sop)
    if len(sops) != len(summary):
        die("peta-sop: %d SOP di tabel ringkasan tetapi %d bagian SOP" % (len(summary), len(sops)))
    return sops
