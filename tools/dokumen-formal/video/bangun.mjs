#!/usr/bin/env bun
/**
 * bangun.mjs - builds the IMS step-by-step guide video series (DRAFT) with local TTS.
 *
 *   bun tools/dokumen-formal/video/bangun.mjs [options]        (or bangun.sh, which sets defaults)
 *
 * Options:
 *   --episode N         build only episode N (repeatable); default: all episodes
 *   --check             validate scripts only (labels, step counts, text rules); no TTS, no render
 *   --no-render         stop after narration, props, lint, and the player (no MP4)
 *   --still N           render still frame N of each selected episode to keluaran/still/ (after narration)
 *   --qa                after rendering: contact sheet, browser check (cek), and MP4 QC (periksa) per episode
 *   --parallel N        render workers (default 2)
 *   --crf N             x264 CRF override
 *   --draft             JPEG frame capture (faster, lower quality; for previews only)
 *   --cache-segments    reuse identical video segments between renders (awvd --cache-segmen)
 *   --player-only       rebuild only keluaran/pemutar.html from existing episode data
 *   --help
 *
 * Environment:
 *   AWVD_DIR                    awvd checkout (default: ../awvd next to this repository)
 *   AWVD_SHERPA_BIN             sherpa-onnx-offline-tts binary (default: ~/awvd-tts/sherpa-onnx/bin/...)
 *   AWVD_MODEL_SUPERTONIC3      Supertonic 3 int8 model folder (default: ~/awvd-tts/models/...)
 *
 * Pipeline per episode (skrip/eNN-*.json is the single source of truth):
 *   1. validate: every focus label must exist in docs/dokumen-formal/screenshots/manifest.json, every
 *      chapter must exist in docs/dokumen-formal/peta-bab.md with the same title and step count
 *   2. narration: awvd narasi (sherpa-onnx + Supertonic 3, character Nusa). One WAV per sentence is frozen
 *      in .cache/narasi-cache (git-ignored); narasi-manifest.json (tracked) records the hashes
 *   3. timing: sentence start frames come from the word timing (kata.json), so the camera moves with the voice
 *   4. composition: komposisi/index.html + panduan.js (derived from awvd templates/panduan-langkah)
 *   5. awvd audio -> campuran.wav, awvd render -> keluaran/eNN-<slug>.mp4 (separate .vtt, no soft subtitle)
 *   6. keluaran/pemutar.html: one static player page for the whole series
 * Everything under keluaran/ and .cache/ is git-ignored. No network access is used by any step.
 */
import { parseArgs } from "node:util";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, relative, resolve } from "node:path";
import { createRequire } from "node:module";

// ------------------------------------------------------------------ paths and options
const HERE = import.meta.dir;
const ROOT = resolve(HERE, "../../..");
const AWVD_DIR = resolve(process.env.AWVD_DIR || join(ROOT, "..", "awvd"));
const AWVD = join(AWVD_DIR, "scripts");
const SHOTS = join(ROOT, "docs/dokumen-formal/screenshots");
const PETA_BAB = join(ROOT, "docs/dokumen-formal/peta-bab.md");
const PROFILE = join(ROOT, "docs/dokumen-formal.profil.json");
const CACHE = join(HERE, ".cache");
const OUT = join(HERE, "keluaran");
const NARRATION_MANIFEST = join(HERE, "narasi-manifest.json");

const { values: opt } = parseArgs({
  options: {
    episode: { type: "string", multiple: true },
    check: { type: "boolean" },
    "no-render": { type: "boolean" },
    still: { type: "string", multiple: true },
    qa: { type: "boolean" },
    parallel: { type: "string", default: "2" },
    crf: { type: "string" },
    draft: { type: "boolean" },
    "cache-segments": { type: "boolean" },
    "player-only": { type: "boolean" },
    help: { type: "boolean", short: "h" },
  },
});
if (opt.help) {
  console.log(readFileSync(import.meta.path, "utf8").split("*/")[0].replace(/^#!.*\n\/\*\*?\n?/, ""));
  process.exit(0);
}

const FPS = 30;
const LEAD = 10; // PanduanLangkah LEAD: frames before the first sentence of a scene
const TAIL = 10; // PanduanLangkah TAIL: frames after the last sentence
const PRE = 8; // visuals start this many frames before the first word of a sentence
const MIN_SENTENCE_FRAMES = 20;
const SERIES_TITLE = "Sistem Manajemen Inventaris Farmasi dan Alat Kesehatan";
const NUMBER_WORDS = ["nol", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "sebelas", "dua belas", "tiga belas", "empat belas", "lima belas", "enam belas", "tujuh belas", "delapan belas", "sembilan belas", "dua puluh"];

const sha = (b) => createHash("sha256").update(b).digest("hex");
const readJson = (p) => JSON.parse(readFileSync(p, "utf8"));
const writeJson = (p, o) => { mkdirSync(resolve(p, ".."), { recursive: true }); writeFileSync(p, JSON.stringify(o, null, 2) + "\n"); };
const pad2 = (n) => String(n).padStart(2, "0");
const mmss = (s) => { const r = Math.round(s); return `${Math.floor(r / 60)}:${pad2(r % 60)}`; };
function fail(message, code = 1) { console.error(`bangun.mjs: ${message}`); process.exit(code); }

function run(cmd, { capture = false, env = {}, cwd = HERE } = {}) {
  const r = Bun.spawnSync(cmd, { cwd, env: { ...process.env, ...env }, stdout: capture ? "pipe" : "inherit", stderr: capture ? "pipe" : "inherit" });
  return { code: r.exitCode, out: capture ? r.stdout.toString() : "", err: capture ? r.stderr.toString() : "" };
}

// ------------------------------------------------------------------ prerequisites
function setDefaultTtsEnv() {
  const tts = join(homedir(), "awvd-tts");
  if (!process.env.AWVD_SHERPA_BIN && existsSync(join(tts, "sherpa-onnx/bin/sherpa-onnx-offline-tts"))) {
    process.env.AWVD_SHERPA_BIN = join(tts, "sherpa-onnx/bin/sherpa-onnx-offline-tts");
  }
  if (!process.env.AWVD_MODEL_SUPERTONIC3 && existsSync(join(tts, "models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11"))) {
    process.env.AWVD_MODEL_SUPERTONIC3 = join(tts, "models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11");
  }
}
function checkPrerequisites({ needTts, needRender }) {
  for (const f of ["narasi.mjs", "render.mjs", "runtime.js", "audio.mjs"]) {
    if (!existsSync(join(AWVD, f))) fail(`AWVD_DIR does not look like an awvd checkout (missing scripts/${f}): ${AWVD_DIR}`);
  }
  if (!existsSync(join(AWVD_DIR, "node_modules"))) fail(`awvd dependencies are not installed: run "bun install --frozen-lockfile" in ${AWVD_DIR}`);
  if (needTts) {
    setDefaultTtsEnv();
    for (const v of ["AWVD_SHERPA_BIN", "AWVD_MODEL_SUPERTONIC3"]) {
      if (!process.env[v] || !existsSync(process.env[v])) fail(`${v} is not set or does not exist (see tools/dokumen-formal/video/README.md, section Prasyarat)`);
    }
  }
  if (needRender) for (const b of ["ffmpeg", "ffprobe"]) if (run(["which", b], { capture: true }).code !== 0) fail(`${b} not found in PATH`);
}

// ------------------------------------------------------------------ inputs
const profile = readJson(PROFILE);
const version = readFileSync(join(ROOT, "VERSION"), "utf8").trim();
if (!/^\d+\.\d+\.\d+$/.test(version)) fail(`invalid VERSION: ${version}`);
if (profile.produk?.versi !== version) console.warn(`warning: profile product version ${profile.produk?.versi} differs from VERSION ${version}`);
const shotManifest = readJson(join(SHOTS, "manifest.json"));
const shotById = Object.fromEntries(shotManifest.map((e) => [e.id, e]));

function loadSeries() {
  const dir = join(HERE, "skrip");
  const files = readdirSync(dir).filter((f) => /^e\d\d-.+\.json$/.test(f)).sort();
  const episodes = files.map((f) => ({ ...readJson(join(dir, f)), file: f }));
  episodes.forEach((e, i) => {
    if (e.episode !== i + 1) fail(`${e.file}: episode number ${e.episode} breaks the sequence (expected ${i + 1})`);
    if (e.file !== `e${pad2(e.episode)}-${e.slug}.json`) fail(`${e.file}: file name must be e${pad2(e.episode)}-${e.slug}.json`);
  });
  return episodes;
}

function loadChapterMap() {
  const text = readFileSync(PETA_BAB, "utf8");
  const parts = text.split(/\n(?=#### T-[A-Z]+-\d+ )/).slice(1);
  const map = new Map();
  for (const part of parts) {
    const head = part.split("\n", 1)[0].match(/^#### (T-[A-Z]+-\d+) (.+)$/);
    if (!head) continue;
    const body = part.split(/\n## /, 1)[0];
    map.set(head[1], { title: head[2].trim(), steps: (body.match(/^ {2}\d+\. /gm) || []).length });
  }
  return map;
}

// ------------------------------------------------------------------ validation
const RAW_DIGIT = /\d/;
function spoken(text) {
  const out = text.replace(/\s*\/\s*/g, " atau ").replace(/[()]/g, "").replace(/\s+/g, " ").trim();
  return out;
}
function sentenceFor(text, reading) {
  const speak = reading ?? spoken(text);
  return { teks: text, ...(speak !== text ? { bacaan: speak } : {}) };
}

function validateEpisode(ep, chapters) {
  const errors = [];
  const warnings = [];
  const tag = `e${pad2(ep.episode)}`;
  const chapterIds = new Set();
  for (const b of ep.bab) {
    chapterIds.add(b.id);
    const ref = chapters.get(b.id);
    if (!ref) { errors.push(`${tag}: chapter ${b.id} is not in peta-bab.md`); continue; }
    if (ref.title !== b.judul) errors.push(`${tag}: chapter ${b.id} title "${b.judul}" differs from peta-bab.md "${ref.title}"`);
    if (!b.tujuan || [...b.tujuan].length > 75) errors.push(`${tag}: ${b.id} tujuan is empty or longer than 75 characters (${[...(b.tujuan || "")].length})`);
  }
  const stepCount = {};
  ep.adegan.forEach((a, i) => {
    const where = `${tag} scene ${i + 1} (${a.bab})`;
    if (!chapterIds.has(a.bab)) errors.push(`${where}: unknown chapter`);
    const shot = shotById[a.layar];
    if (!shot) { errors.push(`${where}: screen ${a.layar} is not in the screenshot manifest`); return; }
    if (!existsSync(join(SHOTS, `${a.layar}.png`))) errors.push(`${where}: ${a.layar}.png is missing (copy the screenshots into docs/dokumen-formal/screenshots/)`);
    const labels = shot.boxes.map((x) => x.label);
    if (!a.kalimat?.length) errors.push(`${where}: no sentences`);
    for (const k of a.kalimat || []) {
      if (k.fokus != null && !labels.includes(k.fokus)) errors.push(`${where}: focus label "${k.fokus}" is not in ${a.layar}; available: ${labels.join(" | ")}`);
      if (typeof k.teks !== "string" || !k.teks.trim()) errors.push(`${where}: empty sentence`);
      else {
        if ([...k.teks].length > 84) errors.push(`${where}: sentence longer than 84 characters: ${k.teks}`);
        if (/[<>]/.test(k.teks)) errors.push(`${where}: "<" or ">" is not allowed: ${k.teks}`);
        if (RAW_DIGIT.test(k.teks) && !k.bacaan) errors.push(`${where}: digits without "bacaan": ${k.teks}`);
        if (k.bacaan && RAW_DIGIT.test(k.bacaan)) errors.push(`${where}: "bacaan" still has digits: ${k.bacaan}`);
      }
      if (k.langkah != null) {
        stepCount[a.bab] = (stepCount[a.bab] || 0) + 1;
        if ([...k.langkah].length > 56) errors.push(`${where}: step label longer than 56 characters: ${k.langkah}`);
      }
    }
  });
  for (const b of ep.bab) {
    const ref = chapters.get(b.id);
    if (ref && (stepCount[b.id] || 0) !== ref.steps) errors.push(`${tag}: ${b.id} has ${stepCount[b.id] || 0} numbered steps, peta-bab.md has ${ref.steps}`);
    if (!ep.adegan.some((a) => a.bab === b.id)) errors.push(`${tag}: chapter ${b.id} has no scene`);
  }
  return { errors, warnings };
}

// ------------------------------------------------------------------ scenes (narration + composition share them)
function numberWord(n) { return NUMBER_WORDS[n] ?? String(n); }

function buildScenes(ep, series) {
  const n = ep.episode;
  const next = series[n] || null;
  const scenes = [];
  const id = () => `e${pad2(n)}-s${String(scenes.length + 1).padStart(3, "0")}`;
  const untuk = ep.untuk.replace(/^Untuk /, "untuk ");
  scenes.push({
    id: id(), jenis: "pembuka",
    judul: `Episode ${n}: ${ep.judul}`,
    subjudul: `Panduan ${SERIES_TITLE}, versi ${version}. Status: DRAF.`,
    kalimat: [
      sentenceFor(`Video panduan ${SERIES_TITLE}.`),
      sentenceFor(`Episode ${n}: ${ep.judul}.`, `Episode ${numberWord(n)}: ${spoken(ep.judul)}.`),
      sentenceFor(`Episode ini ${untuk}.`),
      sentenceFor("Suara dalam video ini sintetis, dihasilkan komputer."),
      sentenceFor("Video ini masih berstatus draf."),
    ],
  });
  ep.bab.forEach((b, i) => {
    scenes.push({
      id: id(), jenis: "kartu", bab: b.id,
      kalimat: [
        sentenceFor(`Bab ${i + 1}: ${b.judul}.`, `Bab ${numberWord(i + 1)}: ${spoken(b.judul)}.`),
        sentenceFor(`Tujuan: ${/^[A-Z]{2}/.test(b.tujuan) ? b.tujuan : b.tujuan.replace(/^./, (c) => c.toLowerCase())}`.replace(/\.?$/, ".")),
      ],
    });
    for (const a of ep.adegan.filter((x) => x.bab === b.id)) {
      scenes.push({
        id: id(), jenis: "layar", bab: b.id, layar: a.layar,
        kalimat: a.kalimat.map((k) => ({ ...sentenceFor(k.teks, k.bacaan), ...(k.fokus ? { fokus: k.fokus } : {}), ...(k.langkah ? { langkah: k.langkah } : {}) })),
      });
    }
  });
  scenes.push({
    id: id(), jenis: "penutup",
    judul: `Episode ${n} selesai`,
    subjudul: `Aplikasi versi ${version}. Status: DRAF, belum disahkan.`,
    kalimat: [
      sentenceFor(`Episode ${n} selesai.`, `Episode ${numberWord(n)} selesai.`),
      sentenceFor(`Panduan ini untuk aplikasi versi ${version}.`, `Panduan ini untuk aplikasi versi ${version.split(".").map((d) => numberWord(Number(d))).join(" titik ")}.`),
      sentenceFor("Status panduan masih draf."),
      sentenceFor(next ? `Episode berikutnya: ${next.judul}.` : "Ini episode terakhir dalam seri.", next ? `Episode berikutnya: ${spoken(next.judul)}.` : undefined),
    ],
  });
  for (const s of scenes) for (const k of s.kalimat) {
    if ([...k.teks].length > 84) throw new Error(`${s.id}: generated sentence longer than 84 characters: ${k.teks}`);
  }
  return scenes;
}

function buildNarrationScript(scenes) {
  return {
    versi: 1, fps: FPS, bahasa: "id", klasifikasi: "publik", jenisKonten: "umum",
    catatan: "Generated by tools/dokumen-formal/video/bangun.mjs from skrip/*.json. Do not edit by hand.",
    audiens: ["umum", "lansia"],
    // pinjamMaks 0.3 s (the awvd maximum): a cue cut at a comma may borrow up to 0.3 s from the next cue of the same sentence
    caption: { maksKarakter: 42, maksBaris: 2, tahanMaks: 1.2, pinjamMaks: 0.3 },
    suara: { mesin: "sherpa-onnx", konfigurasi: "../../suara.json", cache: "../narasi-cache", jedaAwal: 0.33, jedaKalimat: 0.7, jedaAdegan: 0.33 },
    penutur: { narator: { nama: "Nusa", karakter: "nusa" } },
    adegan: scenes.map((s) => ({ id: s.id, kalimat: s.kalimat.map((k) => (k.bacaan ? { teks: k.teks, bacaan: k.bacaan } : k.teks)) })),
  };
}

// ------------------------------------------------------------------ narration
function narrate(ep, dir, scenes) {
  const script = buildNarrationScript(scenes);
  const scriptPath = join(dir, "naskah.json");
  const outDir = join(dir, "narasi-out");
  writeJson(scriptPath, script);
  rmSync(outDir, { recursive: true, force: true });
  const t0 = Date.now();
  const r = run(["bun", join(AWVD, "narasi.mjs"), scriptPath, "--out", outDir], { capture: true });
  const seconds = (Date.now() - t0) / 1000;
  writeFileSync(join(dir, "narasi.log"), `${r.out}\n${r.err}`);
  process.stdout.write(r.out.split("\n").slice(-12).join("\n") + "\n");
  if (r.code !== 0) {
    const lines = [];
    if (existsSync(join(outDir, "laporan.json"))) {
      const rep = readJson(join(outDir, "laporan.json"));
      for (const g of rep.gagal || []) lines.push(typeof g === "string" ? g : JSON.stringify(g));
    }
    return { failed: true, seconds, lines, detail: r.err.split("\n").slice(-12).join("\n"), log: relative(ROOT, join(dir, "narasi.log")) };
  }
  return { outDir, seconds, report: readJson(join(outDir, "laporan.json")), words: readJson(join(outDir, "kata.json")) };
}

function updateNarrationManifest(ep, scenes, nar, scriptSha) {
  const manifest = existsSync(NARRATION_MANIFEST) ? readJson(NARRATION_MANIFEST) : null;
  const mk = {
    versi: 1,
    catatan: "Narration hashes. The WAV files stay in tools/dokumen-formal/video/.cache/narasi-cache (git-ignored). A sentence whose text, voice, and speed are unchanged is reused from that cache without calling the engine. If the cache is lost, re-synthesis may differ slightly (the engine is not deterministic), so segment hashes are expected to change then; render again.",
    motor: "sherpa-onnx (k2-fsa) with Supertonic 3 int8 (Supertone)",
    suara: { karakter: "nusa", nama: "Nusa", speaker: 0, kecepatan: 0.85, jedaAntarKalimatMs: 700 },
    label: "Suara dalam video ini sintetis (dihasilkan komputer).",
    episode: manifest?.episode ?? {},
  };
  const prev = mk.episode[`e${pad2(ep.episode)}`];
  const segments = nar.report.segmen.map((s) => ({ id: s.id, sha256: s.sha256, durasiDetik: s.durasi }));
  const changed = [];
  if (prev && prev.skripSha256 === scriptSha) for (const s of segments) {
    const old = prev.segmen.find((q) => q.id === s.id);
    if (old && old.sha256 !== s.sha256) changed.push(s.id);
  }
  if (changed.length) console.warn(`warning: ${changed.length} segment(s) with identical text produced different audio than the manifest records (cache rebuilt): ${changed.slice(0, 5).join(", ")}`);
  const sentences = [];
  scenes.forEach((s) => s.kalimat.forEach((k, i) => sentences.push({ id: `${s.id}#${i + 1}`, ucapSha256: sha(k.bacaan ?? k.teks) })));
  mk.episode[`e${pad2(ep.episode)}`] = {
    skripSha256: scriptSha,
    kalimat: sentences.length,
    durasiFrame: nar.words.durasiFrame,
    cpsMaks: nar.report.ringkasan.cpsMaks,
    segmen: segments,
    kalimatHash: sentences,
  };
  writeJson(NARRATION_MANIFEST, mk);
}

// ------------------------------------------------------------------ timing from word timestamps
function computeDurations(scenes, words) {
  for (const s of scenes) {
    const info = words.adegan.find((a) => a.id === s.id);
    if (!info) fail(`scene ${s.id} is missing from kata.json`);
    const starts = s.kalimat.map((k, i) => {
      const w = words.kata.filter((x) => x.adegan === s.id && x.kalimat === i);
      if (!w.length) fail(`sentence ${s.id}#${i + 1} has no words in kata.json: ${k.teks}`);
      const local = Math.min(...w.map((x) => x.mulaiFrame)) - info.mulaiFrame;
      if (local < 0 || local >= info.durasiFrame) fail(`sentence ${s.id}#${i + 1}: word frame ${local} is outside the scene (0..${info.durasiFrame})`);
      return local;
    });
    const begin = [LEAD];
    for (let i = 1; i < starts.length; i++) begin.push(Math.max(begin[i - 1] + MIN_SENTENCE_FRAMES, starts[i] - PRE));
    s.kalimat.forEach((k, i) => {
      const end = i + 1 < begin.length ? begin[i + 1] : info.durasiFrame - TAIL;
      if (end - begin[i] < MIN_SENTENCE_FRAMES) fail(`sentence ${s.id}#${i + 1} is too short on screen (${end - begin[i]} frames); lengthen the scene or shorten the previous sentence`);
      k.frames = end - begin[i];
    });
    s.durFrame = info.durasiFrame;
  }
}

// ------------------------------------------------------------------ screenshots -> template manifest
function pngSize(path) {
  const b = readFileSync(path);
  if (b.length < 24 || b.readUInt32BE(0) !== 0x89504e47) fail(`not a PNG: ${path}`);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function templateManifest(screenIds) {
  const entries = [];
  const offImage = new Map();
  for (const id of screenIds) {
    const e = shotById[id];
    const size = pngSize(join(SHOTS, `${id}.png`));
    const scale = e.viewport.scale || 1;
    const boxes = [];
    for (const b of e.boxes) {
      let x = b.x * scale, y = b.y * scale, w = b.w * scale, h = b.h * scale;
      const area = w * h;
      const x2 = Math.min(x + w, size.w), y2 = Math.min(y + h, size.h);
      x = Math.max(0, x); y = Math.max(0, y);
      const cw = x2 - x, ch = y2 - y;
      if (cw <= 4 || ch <= 4 || (cw * ch) / area < 0.4) { offImage.set(`${id}|${b.label}`, `${Math.round(b.x * scale)},${Math.round(b.y * scale)} ${Math.round(w)}x${Math.round(h)} vs image ${size.w}x${size.h}`); continue; }
      boxes.push({ label: b.label, x: Math.round(x), y: Math.round(y), w: Math.round(cw), h: Math.round(ch) });
    }
    entries.push({ id, berkas: `tangkapan/${id}.png`, lebar: size.w, tinggi: size.h, kotak: boxes });
  }
  return { tangkapan: entries, offImage };
}

// ------------------------------------------------------------------ composition props
function buildProps(ep, scenes, nar, audience, plan) {
  const used = [...new Set(scenes.filter((s) => s.layar).map((s) => s.layar))];
  const manifest = templateManifest(used);
  const warnings = [];
  const adegan = scenes.map((s) => ({
    jenis: s.jenis,
    ...(s.bab ? { bab: s.bab } : {}),
    ...(s.layar ? { layar: s.layar } : {}),
    ...(s.judul ? { judul: s.judul } : {}),
    ...(s.subjudul ? { subjudul: s.subjudul } : {}),
    kalimat: s.kalimat.map((k) => {
      const o = { teks: k.teks, durasi: k.frames / FPS };
      if (k.fokus) {
        const key = `${s.layar}|${k.fokus}`;
        if (manifest.offImage.has(key)) warnings.push(`focus box "${k.fokus}" on ${s.layar} lies outside the screenshot (${manifest.offImage.get(key)}); the sentence has no highlight`);
        else o.fokus = k.fokus;
      }
      if (k.langkah) {
        o.langkah = k.langkah;
        if (/^(Baca|Periksa|Pastikan|Lihat|Catat)\b/.test(k.langkah)) o.klik = false;
      }
      return o;
    }),
  }));
  const org = profile.organisasi;
  const props = {
    fps: FPS,
    judul: `Episode ${ep.episode}: ${ep.judul}`,
    organisasi: org.nama,
    bahasa: "id",
    profil: ["umum", "lansia"],
    konteks: "ponselLanskap",
    gerak: "standar",
    narasi: "sintetis",
    untuk: ep.untuk,
    tandaStatus: "DRAF",
    kredit: [
      org.unit_kerja,
      "Suara: Nusa, suara sintetis (Supertonic 3)",
      "Mesin suara: sherpa-onnx",
      "Tangkapan layar: data contoh (fiktif)",
      "Dibuat dengan awvd",
    ],
    bab: ep.bab.map((b, i) => ({ id: b.id, judul: b.judul, ringkas: b.tujuan })),
    adegan,
    manifest: { tangkapan: manifest.tangkapan },
  };
  props.audiensEfektif = plan.PL.profilEfektif(props.profil, audience);
  return { props, warnings };
}

// ------------------------------------------------------------------ loading the browser-side planner in Bun
function loadPlanner() {
  const saved = globalThis.window;
  globalThis.window = { location: { search: "" } };
  try {
    const req = createRequire(import.meta.url);
    return { RT: req(join(AWVD, "runtime.js")), PL: req(join(HERE, "komposisi/panduan.js")) };
  } finally {
    if (saved === undefined) delete globalThis.window; else globalThis.window = saved;
  }
}

// ------------------------------------------------------------------ working folder for the renderer
function prepareWork(dir, props) {
  const work = join(dir, "work");
  mkdirSync(work, { recursive: true });
  copyFileSync(join(HERE, "komposisi/index.html"), join(work, "index.html"));
  copyFileSync(join(HERE, "komposisi/panduan.js"), join(work, "panduan.js"));
  copyFileSync(join(AWVD, "runtime.js"), join(work, "runtime.js"));
  const link = join(work, "tangkapan");
  rmSync(link, { force: true });
  symlinkSync(SHOTS, link);
  writeJson(join(work, "props.json"), props);
  return work;
}

// ------------------------------------------------------------------ player data
function playerData(ep, scenes, rencana, props) {
  const chapters = [];
  let cur = null;
  const begin = (id, code, title, goal, frame) => { cur = { id, kode: code, judul: title, tujuan: goal, mulai: frame / FPS, kalimat: [] }; chapters.push(cur); };
  rencana.adegan.forEach((A) => {
    if (A.jenis === "pembuka") begin("pengantar", "", "Pengantar", "", A.mulai);
    else if (A.jenis === "kartu") { const b = ep.bab.find((x) => x.id === A.bab); begin(b.id, b.id, b.judul, b.tujuan, A.mulai); }
    else if (A.jenis === "penutup") begin("penutup", "", "Penutup", "", A.mulai);
    A.kalimat.forEach((k) => cur.kalimat.push({ mulai: Math.round(((A.mulai + k.mulai) / FPS) * 100) / 100, teks: k.teks, nomor: k.nomor || 0 }));
  });
  chapters.forEach((c, i) => { c.akhir = i + 1 < chapters.length ? chapters[i + 1].mulai : rencana.total / FPS; });
  return {
    episode: ep.episode, slug: ep.slug, judul: ep.judul, untuk: ep.untuk,
    mp4: `e${pad2(ep.episode)}-${ep.slug}.mp4`, poster: `e${pad2(ep.episode)}-${ep.slug}.png`, vtt: `e${pad2(ep.episode)}-${ep.slug}.vtt`,
    durasi: rencana.total / FPS, bab: chapters,
  };
}

function buildPlayer(items) {
  const tpl = readFileSync(join(HERE, "pemutar.template.html"), "utf8");
  const data = { judul: `Panduan video ${SERIES_TITLE}`, versi: version, status: "DRAF", episode: items };
  const json = JSON.stringify(data).replace(/</g, "\\u003c").replace(new RegExp(String.fromCharCode(8232), "g"), "\\u2028").replace(new RegExp(String.fromCharCode(8233), "g"), "\\u2029");
  if (!tpl.includes("/*DATA*/null")) fail("pemutar.template.html has no /*DATA*/null marker");
  mkdirSync(OUT, { recursive: true });
  writeFileSync(join(OUT, "pemutar.html"), tpl.replace("/*DATA*/null", json).replace("__VERSI__", version));
  console.log(`player: ${relative(ROOT, join(OUT, "pemutar.html"))} (${items.length} episode(s))`);
}

// ------------------------------------------------------------------ one episode
function cueVtt(path) { return readFileSync(path, "utf8"); }

// Remove cue markup such as <c.x> or <00:00:01.000> without regex, keeping only the text.
function stripCueTags(s) {
  let out = "";
  let inTag = false;
  for (const ch of s) {
    if (ch === "<") inTag = true;
    else if (ch === ">") inTag = false;
    else if (!inTag) out += ch;
  }
  return out;
}

function parseVtt(text) {
  const cues = [];
  const seconds = (h, m, sec, ms) => (h ? parseInt(h, 10) : 0) * 3600 + parseInt(m, 10) * 60 + parseInt(sec, 10) + parseInt(ms, 10) / 1000;
  for (const block of text.split(/\r?\n\r?\n/)) {
    const m = block.match(/(\d\d:)?(\d\d):(\d\d)\.(\d\d\d) --> (\d\d:)?(\d\d):(\d\d)\.(\d\d\d)[^\n]*\n([\s\S]+)/);
    if (!m) continue;
    cues.push({ mulai: Math.round(seconds(m[1]?.slice(0, 2), m[2], m[3], m[4]) * 1000) / 1000, akhir: Math.round(seconds(m[5]?.slice(0, 2), m[6], m[7], m[8]) * 1000) / 1000, teks: stripCueTags(m[9]).replace(/\s*\n\s*/g, " ").trim() });
  }
  return cues;
}

function buildEpisode(ep, series, ctx) {
  const tag = `e${pad2(ep.episode)}`;
  const dir = join(CACHE, tag);
  mkdirSync(dir, { recursive: true });
  console.log(`\n=== episode ${ep.episode}: ${ep.judul} ===`);
  const scenes = buildScenes(ep, series);
  const sentenceCount = scenes.reduce((n, s) => n + s.kalimat.length, 0);
  const scriptSha = sha(JSON.stringify(buildNarrationScript(scenes)));
  const timing = { episode: ep.episode, sentences: sentenceCount };

  const nar = narrate(ep, dir, scenes);
  if (nar.failed) {
    console.error(`narration FAILED for episode ${ep.episode} after ${Math.round(nar.seconds)} s (log: ${nar.log})`);
    nar.lines.slice(0, 60).forEach((l) => console.error("  lint failure: " + l));
    if (!nar.lines.length) console.error(nar.detail);
    return null;
  }
  timing.ttsSeconds = Math.round(nar.seconds * 10) / 10;
  updateNarrationManifest(ep, scenes, nar, scriptSha);
  console.log(`narration: ${sentenceCount} sentences, ${timing.ttsSeconds} s, cps max ${nar.report.ringkasan.cpsMaks}, failures ${nar.report.ringkasan.gagal}, warnings ${nar.report.ringkasan.peringatan}`);

  computeDurations(scenes, nar.words);
  const { props, warnings } = buildProps(ep, scenes, nar, ctx.audience, ctx);
  warnings.forEach((w) => console.warn(`warning: ${w}`));
  const rencana = ctx.PL.rencana(props, { durasiBaca: ctx.RT.durasiBaca });
  if (rencana.total !== nar.words.durasiFrame) fail(`plan total ${rencana.total} frames differs from narration ${nar.words.durasiFrame} frames`);
  const work = prepareWork(dir, props);
  const duration = rencana.total / FPS;
  console.log(`plan: ${rencana.total} frames, ${mmss(duration)} (${duration.toFixed(1)} s), ${props.bab.length} chapters`);
  if (duration > 600) console.warn(`DURATION WARNING: episode ${ep.episode} is ${mmss(duration)}, over the 10 minute ceiling`);
  else if (duration > 360) console.warn(`duration notice: episode ${ep.episode} is ${mmss(duration)}, over the 6 minute target`);

  const lint = run(["bun", join(AWVD, "lint-komposisi.mjs"), join(work, "index.html")], { capture: true });
  writeFileSync(join(dir, "lint-komposisi.log"), lint.out + lint.err);
  console.log(`lint-komposisi: exit ${lint.code} ${lint.out.trim().split("\n").slice(-1)[0] || ""}`);

  mkdirSync(OUT, { recursive: true });
  const base = `${tag}-${ep.slug}`;
  const vttPath = join(OUT, `${base}.vtt`);
  writeFileSync(vttPath, cueVtt(join(nar.outDir, "caption.vtt")));
  const summary = {
    episode: ep.episode, slug: ep.slug, judul: ep.judul, frames: rencana.total, durationSeconds: duration, sentences: sentenceCount,
    ttsSeconds: timing.ttsSeconds, cpsMax: nar.report.ringkasan.cpsMaks, lintCaptionFailures: nar.report.ringkasan.gagal,
    lintCaptionWarnings: nar.report.ringkasan.peringatan, lintKomposisiExit: lint.code, offImageFocus: warnings.length, renderSeconds: null, qa: {},
  };
  const data = playerData(ep, scenes, rencana, props);
  data.cues = parseVtt(readFileSync(vttPath, "utf8"));

  if (!opt["no-render"]) {
    const mix = join(dir, "campuran.wav");
    const audio = run(["bun", join(AWVD, "audio.mjs"), join(nar.outDir, "rencana-audio.json"), "--fps", String(FPS), "--out", mix], { capture: true });
    if (audio.code !== 0) fail(`awvd audio failed for episode ${ep.episode}: ${audio.err}`);
    const mp4 = join(OUT, `${base}.mp4`);
    if (opt.still?.length) {
      mkdirSync(join(OUT, "still"), { recursive: true });
      for (const f of opt.still) {
        const r = run(["bun", join(AWVD, "render.mjs"), join(work, "index.html"), "--props-file", join(work, "props.json"), "--still", f, "--out", join(OUT, "still", `${tag}-f${String(f).padStart(6, "0")}.png`)]);
        if (r.code !== 0) fail(`still ${f} failed for episode ${ep.episode}`);
      }
      return { summary, data };
    }
    const args = ["bun", join(AWVD, "render.mjs"), join(work, "index.html"), "--props-file", join(work, "props.json"), "--out", mp4,
      "--audio", mix, "--kenyaringan", "web", "--paralel", opt.parallel];
    if (opt.crf) args.push("--crf", opt.crf);
    if (opt.draft) args.push("--tangkap", "jpeg");
    if (opt["cache-segments"]) args.push("--cache-segmen");
    const t0 = Date.now();
    const r = run(args);
    summary.renderSeconds = Math.round((Date.now() - t0) / 100) / 10;
    if (r.code !== 0) fail(`render failed for episode ${ep.episode} (exit ${r.code})`);
    writeFileSync(`${mp4}.sha256`, `${sha(readFileSync(mp4))}  ${base}.mp4\n`);
    // poster frame for the player (the first video frame is dark because of the fade-in)
    const poster = run(["bun", join(AWVD, "render.mjs"), join(work, "index.html"), "--props-file", join(work, "props.json"), "--still", "75", "--out", join(OUT, `${base}.png`)], { capture: true });
    if (poster.code !== 0) console.warn(`warning: poster frame failed for episode ${ep.episode}`);
    console.log(`render: ${relative(ROOT, mp4)} in ${summary.renderSeconds} s`);
    if (opt.qa) summary.qa = runQa(ep, work, mp4, vttPath, rencana);
  }
  return { summary, data };
}

// ------------------------------------------------------------------ quality checks
function runQa(ep, work, mp4, vttPath, rencana) {
  const tag = `e${pad2(ep.episode)}`;
  const qaDir = join(OUT, "qa");
  mkdirSync(qaDir, { recursive: true });
  const result = {};
  const pick = rencana.adegan.filter((A) => A.jenis === "layar").map((A) => A.mulai + A.kalimat[0].mulai + 36);
  const frames = [0, rencana.adegan[1].mulai + 20, ...pick, rencana.total - 15];
  const step = Math.max(1, Math.ceil(frames.length / 24));
  const chosen = frames.filter((_, i) => i % step === 0).slice(0, 40).map((f) => Math.min(f, rencana.total - 1));
  const sheet = run(["bun", join(AWVD, "lembar.mjs"), join(work, "index.html"), "--props-file", join(work, "props.json"), "--frame", chosen.join(","), "--kolom", "4", "--lebar-sel", "480", "--out", join(qaDir, `${tag}-lembar.png`)], { capture: true });
  result.contactSheet = { exit: sheet.code, frames: chosen.length };
  const cek = run(["bun", join(AWVD, "cek.mjs"), join(work, "index.html"), "--props-file", join(work, "props.json"), "--sampel", "24"], { capture: true });
  writeFileSync(join(qaDir, `${tag}-cek.txt`), cek.out + cek.err);
  result.cek = { exit: cek.code, tail: (cek.out || cek.err).trim().split("\n").slice(-3).join(" | ") };
  const qc = run(["bun", join(AWVD, "periksa.mjs"), mp4, "--subtitle", vttPath, "--kenyaringan", "web", "--jenis", "penjelasan", "--cps", "14"], { capture: true });
  writeFileSync(join(qaDir, `${tag}-periksa.txt`), qc.out + qc.err);
  result.periksa = { exit: qc.code, tail: (qc.out || qc.err).trim().split("\n").slice(-4).join(" | ") };
  console.log(`qa e${pad2(ep.episode)}: contact sheet ${sheet.code}, cek ${cek.code}, periksa ${qc.code}`);
  return result;
}

// ------------------------------------------------------------------ main
const series = loadSeries();
const chapters = loadChapterMap();
let selected = series;
if (opt.episode?.length) {
  const want = new Set(opt.episode.map(Number));
  selected = series.filter((e) => want.has(e.episode));
  if (selected.length !== want.size) fail(`unknown episode in --episode ${opt.episode.join(",")}`);
}

let problems = 0;
for (const ep of series) {
  const { errors, warnings } = validateEpisode(ep, chapters);
  warnings.forEach((w) => console.warn("warning: " + w));
  errors.forEach((e) => console.error("error: " + e));
  problems += errors.length;
}
if (problems) fail(`${problems} script error(s)`, 2);
console.log(`scripts valid: ${series.length} episodes, ${series.reduce((n, e) => n + e.adegan.reduce((m, a) => m + a.kalimat.length, 0), 0)} screen sentences, version ${version}`);
if (opt.check) process.exit(0);

if (opt["player-only"]) {
  const items = series.map((e) => join(CACHE, `e${pad2(e.episode)}`, "player.json")).filter(existsSync).map(readJson);
  buildPlayer(items);
  process.exit(0);
}

checkPrerequisites({ needTts: true, needRender: !opt["no-render"] });
const audience = readJson(join(AWVD_DIR, "data", "audiens.json"));
const { RT, PL } = loadPlanner();
const ctx = { audience, RT, PL };

const summaries = [];
let failedEpisodes = 0;
for (const ep of selected) {
  const built = buildEpisode(ep, series, ctx);
  if (!built) { failedEpisodes++; continue; }
  const { summary, data } = built;
  summaries.push(summary);
  writeJson(join(CACHE, `e${pad2(ep.episode)}`, "player.json"), data);
  writeJson(join(CACHE, `e${pad2(ep.episode)}`, "summary.json"), summary);
}
const items = series.map((e) => join(CACHE, `e${pad2(e.episode)}`, "player.json")).filter(existsSync).map(readJson);
buildPlayer(items);
writeJson(join(OUT, "ringkasan.json"), series.map((e) => { const p = join(CACHE, `e${pad2(e.episode)}`, "summary.json"); return existsSync(p) ? readJson(p) : { episode: e.episode, built: false }; }));

console.log("\nsummary:");
let qaFindings = 0;
for (const s of summaries) {
  console.log(`  e${pad2(s.episode)} ${mmss(s.durationSeconds)}  ${s.sentences} sentences  tts ${s.ttsSeconds} s  render ${s.renderSeconds ?? "-"} s  cps max ${s.cpsMax}  lint-komposisi ${s.lintKomposisiExit}  ${s.judul}`);
  for (const [k, v] of Object.entries(s.qa || {})) if (v.exit) { qaFindings++; console.log(`      qa ${k}: exit ${v.exit} ${v.tail || ""}`); }
}
if (failedEpisodes) { console.error(`${failedEpisodes} episode(s) failed (see messages above)`); process.exit(1); }
if (qaFindings) process.exit(3);
