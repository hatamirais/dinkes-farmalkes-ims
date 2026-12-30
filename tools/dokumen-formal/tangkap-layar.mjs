#!/usr/bin/env node
/**
 * Repeatable screenshot capture for the formal guide, SOP and video material.
 *
 * Visits every screen listed in a JSON file, logs in per role, saves PNG files named
 * UI-<NNN>-<slug>[-mobile].png and writes manifest.json with the pixel box of every highlighted element.
 *
 * Run against a throw-away capture database only (see jalankan-lokal.sh and README.md). The script never
 * touches the database; it only drives a browser against BASE_URL.
 *
 * Environment:
 *   BASE_URL                    default http://127.0.0.1:18080 (must be a loopback host)
 *   DOCUMENT_CAPTURE_PASSWORD   password of the synthetic accounts (read, never printed or written)
 *   OUTPUT_GROUP                group name (inti, gudang, puskesmas, ...). Group runs write manifest.<group>.json and only
 *                               touch the PNG files of their own screens, so groups can run in parallel
 *                               (different ports and databases, or different worktrees). Without it the run writes
 *                               manifest.json (single-run mode, used for the bundled example list).
 *   SCREENS_FILE                default tools/dokumen-formal/out/screens.<group>.json (built by
 *                               "manage.py build_capture_screens" from docs/dokumen-formal/screens.json) when
 *                               OUTPUT_GROUP is set; otherwise the bundled tools/dokumen-formal/screens.contoh.json
 *   ACCOUNTS_FILE               default tools/dokumen-formal/akun-contoh.json (role -> username, no passwords)
 *   OUT_DIR                     default docs/dokumen-formal/screenshots
 *   FIXTURES_DIR                default tools/dokumen-formal/out/fixtures (CSV files for the "upload" action)
 *   REPORT_DIR                  default tools/dokumen-formal/out (capture-report.<group>.json is written there)
 *   CHROME_BIN                  Chrome/Chromium executable (default: Playwright's own browser build)
 *
 * Command line:
 *   --only UI-001,UI-002        capture only these screens (screen number or full entry id). The group manifest keeps
 *                               every other entry and PNG; only the listed entries are replaced.
 *   --partial                   write the screens that captured cleanly even when others failed (the exit code is
 *                               still 1). Without it any problem leaves the previous output untouched.
 *
 * Screen list format (English keys; the Indonesian aliases route/peran/deskripsi/sorot/pemilih are accepted):
 *   { "screens": [ {
 *       "id": "UI-001", "slug": "login", "route": "/login/", "role": "ANONYMOUS" | one of the ACCOUNTS_FILE roles,
 *       "description": "...", "viewports": ["desktop", "mobile"],        // default ["desktop"]
 *       "actions": [ {"type": "fill|select|click|press|wait|upload", "selector": "...", "value": "..."} ],
 *                                       // upload: value is a file name inside FIXTURES_DIR
 *       "wait_for": "css selector", "full_page": false, "expect_status": 200,
 *       "highlights": [ {"label": "Username field", "selector": "#id_username"} ]
 *   } ] }
 *
 * Output safety: files are written to a scratch folder (named after the process id) and moved into OUT_DIR only when
 * every screen succeeded (or, with --partial, for the screens that succeeded); the manifest is replaced last. A failed
 * run leaves the previous output untouched. Files of other groups are never touched in group mode.
 * Exit code: 0 success, 1 capture problem (missing selector, unexpected status), 2 usage/setup problem.
 */
import { chromium } from "playwright";
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, "..", "..");
const BASE_URL = (process.env.BASE_URL ?? "http://127.0.0.1:18080").replace(/\/+$/, "");
const OUT_DIR = resolve(process.env.OUT_DIR ?? join(REPO, "docs", "dokumen-formal", "screenshots"));
const ACCOUNTS_FILE = resolve(process.env.ACCOUNTS_FILE ?? join(HERE, "akun-contoh.json"));
const GENERATED_DIR = join(HERE, "out");
const FIXTURES_DIR = resolve(process.env.FIXTURES_DIR ?? join(GENERATED_DIR, "fixtures"));
const REPORT_DIR = resolve(process.env.REPORT_DIR ?? GENERATED_DIR);
const GROUP = process.env.OUTPUT_GROUP ?? "";
if (GROUP && !/^[a-z0-9_-]+$/.test(GROUP)) fail(2, `OUTPUT_GROUP must match [a-z0-9_-]+ (got "${GROUP}")`);
const MANIFEST_NAME = GROUP ? `manifest.${GROUP}.json` : "manifest.json";
const SCREENS_FILE = resolve(
  process.env.SCREENS_FILE ?? (GROUP ? join(GENERATED_DIR, `screens.${GROUP}.json`) : join(HERE, "screens.contoh.json")),
);

function parseArguments(argv) {
  const options = { only: null, partial: false };
  for (let index = 0; index < argv.length; index += 1) {
    const argument = argv[index];
    if (argument === "--partial") options.partial = true;
    else if (argument === "--only" || argument.startsWith("--only=")) {
      const value = argument === "--only" ? argv[++index] : argument.slice("--only=".length);
      if (!value) fail(2, "--only needs a comma-separated list of screen ids");
      options.only = value.split(",").map((part) => part.trim()).filter(Boolean);
    } else fail(2, `unknown argument ${argument}`);
  }
  return options;
}
const OPTIONS = parseArguments(process.argv.slice(2));

const VIEWPORTS = {
  desktop: { name: "desktop", width: 1920, height: 1080, scale: 1, mobile: false },
  mobile: { name: "mobile", width: 390, height: 844, scale: 2, mobile: true },
};
const LOOPBACK = new Set(["127.0.0.1", "localhost", "[::1]", "::1"]);

function fail(code, message) {
  console.error(`error: ${message}`);
  process.exit(code);
}

const pick = (object, ...keys) => {
  for (const key of keys) if (object?.[key] !== undefined) return object[key];
  return undefined;
};

function readJson(path, label) {
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch (error) {
    return fail(2, `cannot read ${label} (${path}): ${error.message}`);
  }
}

if (!LOOPBACK.has(new URL(BASE_URL).hostname)) {
  fail(2, `BASE_URL must point to a loopback host (got ${BASE_URL}); capture data is synthetic and local only`);
}

const accounts = readJson(ACCOUNTS_FILE, "accounts file").roles ?? {};
const screenList = readJson(SCREENS_FILE, "screen list");
const allScreens = (Array.isArray(screenList) ? screenList : (screenList.screens ?? screenList.layar ?? [])).map(normalizeScreen);
if (!allScreens.length) fail(2, `no screens in ${SCREENS_FILE}`);
const screens = selectScreens(allScreens, OPTIONS.only);

function selectScreens(list, only) {
  if (!only) return list;
  const wanted = only.map((value) => value.toUpperCase());
  const names = (screen) => [screen.id.toUpperCase(), `${screen.id}-${screen.slug}`.toUpperCase()];
  const unknown = wanted.filter((value) => !list.some((screen) => names(screen).includes(value)));
  if (unknown.length) fail(2, `--only names unknown screen(s) in ${SCREENS_FILE}: ${unknown.join(", ")}`);
  return list.filter((screen) => names(screen).some((name) => wanted.includes(name)));
}

function normalizeScreen(raw, index) {
  const id = pick(raw, "id");
  const slug = pick(raw, "slug");
  const route = pick(raw, "route", "rute");
  if (!id || !slug || !route) fail(2, `screen #${index + 1} needs id, slug and route`);
  return {
    id,
    slug,
    route,
    role: pick(raw, "role", "peran") ?? "ANONYMOUS",
    description: pick(raw, "description", "deskripsi") ?? "",
    title: pick(raw, "title") ?? "",
    module: pick(raw, "module") ?? "",
    chapters: pick(raw, "chapters") ?? [],
    viewports: pick(raw, "viewports") ?? [pick(raw, "viewport") ?? "desktop"],
    actions: pick(raw, "actions", "aksi") ?? [],
    waitFor: pick(raw, "wait_for", "tunggu"),
    fullPage: Boolean(pick(raw, "full_page")),
    expectStatus: pick(raw, "expect_status") ?? 200,
    highlights: (pick(raw, "highlights", "sorot", "boxes") ?? []).map((box) => ({
      label: pick(box, "label"),
      selector: pick(box, "selector", "pemilih"),
    })),
  };
}

const password = process.env.DOCUMENT_CAPTURE_PASSWORD ?? "";
const roles = [...new Set(screens.map((screen) => screen.role))];
for (const role of roles) {
  if (role !== "ANONYMOUS" && !accounts[role]) fail(2, `role ${role} is not in ${ACCOUNTS_FILE}`);
}
if (roles.some((role) => role !== "ANONYMOUS") && !password) {
  fail(2, "DOCUMENT_CAPTURE_PASSWORD is not set (needed to log in as the synthetic accounts)");
}
for (const screen of screens) {
  for (const viewportName of screen.viewports) {
    if (!VIEWPORTS[viewportName]) fail(2, `${screen.id}: unknown viewport "${viewportName}"`);
  }
}

const STABLE_CSS = `*, *::before, *::after { animation: none !important; transition: none !important; caret-color: transparent !important; scroll-behavior: auto !important; }`;
const blockedRequests = new Set();
const pageErrors = [];
const problems = []; // { id, message }; id is null for problems that affect a whole context

async function newContext(browser, viewport) {
  const context = await browser.newContext({
    viewport: { width: viewport.width, height: viewport.height },
    deviceScaleFactor: viewport.scale,
    isMobile: viewport.mobile,
    hasTouch: viewport.mobile,
    locale: "id-ID",
    timezoneId: "Asia/Jakarta",
    colorScheme: "light",
    reducedMotion: "reduce",
    acceptDownloads: false,
  });
  // Network isolation: only the local application may be reached. Everything else is aborted and recorded.
  await context.route(/^https?:\/\//, (route) => {
    const url = new URL(route.request().url());
    if (LOOPBACK.has(url.hostname)) return route.continue();
    blockedRequests.add(url.origin);
    return route.abort();
  });
  context.on("page", (page) => {
    page.on("pageerror", (error) => pageErrors.push(`${page.url()}: ${String(error).slice(0, 200)}`));
  });
  return context;
}

async function settle(page) {
  await page.addStyleTag({ content: STABLE_CSS }).catch(() => {});
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.evaluate(() => document.fonts?.ready).catch(() => {});
  await page.waitForTimeout(200);
}

async function login(page, role) {
  await page.goto(`${BASE_URL}/login/`, { waitUntil: "domcontentloaded" });
  await page.locator("#id_username").fill(accounts[role]);
  await page.locator("#id_password").fill(password);
  await Promise.all([
    page.waitForURL((url) => url.pathname !== "/login/", { timeout: 20_000 }).catch(() => null),
    page.locator("button[type='submit']").click(),
  ]);
  await page.waitForLoadState("domcontentloaded");
  if (new URL(page.url()).pathname === "/login/") {
    throw new Error(`login failed for role ${role} (check the seeded accounts and the password variable)`);
  }
}

function fixturePath(name) {
  const path = resolve(FIXTURES_DIR, String(name ?? ""));
  if (!path.startsWith(FIXTURES_DIR + sep) || basename(path) !== String(name)) {
    throw new Error(`upload file "${name}" must be a plain file name inside ${FIXTURES_DIR}`);
  }
  if (!existsSync(path)) throw new Error(`upload file "${name}" not found in ${FIXTURES_DIR}`);
  return path;
}

async function runActions(page, actions) {
  for (const action of actions) {
    const target = action.selector ? page.locator(action.selector).first() : null;
    if (action.type === "fill") await target.fill(String(action.value ?? ""));
    else if (action.type === "select") await target.selectOption(String(action.value));
    else if (action.type === "click") await target.click();
    else if (action.type === "press") await page.keyboard.press(String(action.value));
    else if (action.type === "wait") await page.waitForTimeout(Number(action.value ?? 300));
    else if (action.type === "upload") await target.setInputFiles(fixturePath(action.value));
    else throw new Error(`unknown action type "${action.type}"`);
    await page.waitForTimeout(150);
  }
}

async function measureBoxes(page, screen, entryId) {
  const boxes = [];
  const missing = [];
  const offset = await page.evaluate(() => ({ x: window.scrollX, y: window.scrollY }));
  for (const highlight of screen.highlights) {
    const locator = page.locator(highlight.selector).first();
    const box = (await locator.count()) ? await locator.boundingBox().catch(() => null) : null;
    if (!box || box.width < 1 || box.height < 1) {
      missing.push(highlight.label);
      continue;
    }
    // boundingBox() is relative to the viewport; full-page images use page coordinates.
    const x = box.x + (screen.fullPage ? offset.x : 0);
    const y = box.y + (screen.fullPage ? offset.y : 0);
    boxes.push({ label: highlight.label, x: Math.round(x), y: Math.round(y), w: Math.round(box.width), h: Math.round(box.height) });
  }
  if (missing.length) {
    const available = boxes.map((box) => box.label);
    problems.push({
      id: entryId,
      message:
        `selector not found for label(s) ${missing.map((label) => `"${label}"`).join(", ")}; ` +
        `available labels on this screen: ${available.length ? available.join(", ") : "(none)"}`,
    });
  }
  return boxes;
}

async function captureScreen(context, screen, viewport, scratch, manifest) {
  const entryId = `${screen.id}-${screen.slug}${viewport.name === "mobile" ? "-mobile" : ""}`;
  const page = await context.newPage();
  try {
    const response = await page.goto(BASE_URL + screen.route, { waitUntil: "load" });
    const status = response?.status() ?? 0;
    if (status !== screen.expectStatus) {
      problems.push({ id: entryId, message: `${screen.route} answered HTTP ${status}, expected ${screen.expectStatus}` });
    }
    await settle(page);
    if (screen.waitFor) await page.locator(screen.waitFor).first().waitFor({ timeout: 10_000 });
    await runActions(page, screen.actions);
    await settle(page);
    await page.evaluate(() => document.activeElement?.blur?.()).catch(() => {});
    await page.mouse.move(0, viewport.height - 1).catch(() => {});
    const boxes = await measureBoxes(page, screen, entryId);
    await page.screenshot({ path: join(scratch, `${entryId}.png`), fullPage: screen.fullPage });
    manifest.push({
      id: entryId,
      screen: screen.id,
      route: screen.route,
      role: screen.role,
      description: screen.description,
      ...(screen.title ? { title: screen.title } : {}),
      ...(screen.module ? { module: screen.module } : {}),
      ...(screen.chapters.length ? { chapters: screen.chapters } : {}),
      viewport: { name: viewport.name, width: viewport.width, height: viewport.height, scale: viewport.scale },
      full_page: screen.fullPage,
      boxes,
    });
    console.log(`  ok  ${entryId}  (${boxes.length}/${screen.highlights.length} boxes)`);
  } catch (error) {
    problems.push({ id: entryId, message: error.message.split("\n")[0] });
  } finally {
    await page.close();
  }
}

async function main() {
  console.log(`screens: ${SCREENS_FILE}`);
  const scratch = join(dirname(OUT_DIR), `.screenshots-scratch-${process.pid}`);
  rmSync(scratch, { recursive: true, force: true });
  mkdirSync(scratch, { recursive: true });

  const launchOptions = { args: ["--lang=id-ID", "--font-render-hinting=none", "--disable-lcd-text"] };
  if (process.env.CHROME_BIN) launchOptions.executablePath = process.env.CHROME_BIN;
  const browser = await chromium.launch(launchOptions).catch((error) => {
    rmSync(scratch, { recursive: true, force: true });
    return fail(2, `cannot start the browser (${error.message.split("\n")[0]}). Run "bun run playwright:install" or set CHROME_BIN.`);
  });

  const manifest = [];
  try {
    for (const viewport of Object.values(VIEWPORTS)) {
      const wanted = screens.filter((screen) => screen.viewports.includes(viewport.name));
      for (const role of roles) {
        const group = wanted.filter((screen) => screen.role === role);
        if (!group.length) continue;
        console.log(`${viewport.name} / ${role}`);
        const context = await newContext(browser, viewport);
        try {
          if (role !== "ANONYMOUS") {
            const loginPage = await context.newPage();
            await login(loginPage, role);
            await loginPage.close();
          }
          for (const screen of group) await captureScreen(context, screen, viewport, scratch, manifest);
        } catch (error) {
          problems.push({ id: null, message: `${viewport.name}/${role}: ${error.message.split("\n")[0]}` });
        } finally {
          await context.close();
        }
      }
    }
  } finally {
    await browser.close();
  }

  if (blockedRequests.size) console.log(`blocked non-local origins: ${[...blockedRequests].join(", ")}`);
  if (pageErrors.length) console.log(`page errors (${pageErrors.length}):\n  ${pageErrors.slice(0, 10).join("\n  ")}`);

  const failedIds = new Set(problems.filter((problem) => problem.id).map((problem) => problem.id));
  const clean = manifest.filter((entry) => !failedIds.has(entry.id));
  writeReport(clean, failedIds);

  if (problems.length) {
    console.error(`\n${problems.length} problem(s) in ${failedIds.size} screen(s):`);
    for (const problem of problems) console.error(`  - ${problem.id ? `${problem.id}: ` : ""}${problem.message}`);
    if (!OPTIONS.partial) {
      rmSync(scratch, { recursive: true, force: true });
      console.error("previous output left untouched (use --partial to keep the screens that captured cleanly)");
      process.exit(1);
    }
  }

  publish(scratch, clean, problems.length === 0);
  rmSync(scratch, { recursive: true, force: true });
  if (problems.length) process.exit(1);
}

function writeReport(clean, failedIds) {
  mkdirSync(REPORT_DIR, { recursive: true });
  const failures = [...failedIds].sort().map((id) => ({
    id,
    reasons: problems.filter((problem) => problem.id === id).map((problem) => problem.message),
  }));
  const report = {
    group: GROUP || null,
    screens_file: SCREENS_FILE,
    only: OPTIONS.only,
    attempted: screens.length,
    clean: clean.length,
    failed: failures,
    context_problems: problems.filter((problem) => !problem.id).map((problem) => problem.message),
  };
  writeFileSync(join(REPORT_DIR, `capture-report${GROUP ? `.${GROUP}` : ""}.json`), JSON.stringify(report, null, 2) + "\n");
}

/**
 * Move the clean screens into OUT_DIR. Group runs replace only their own entries: a full clean run drops
 * entries that are no longer in the screen list; --only and --partial runs keep every other entry.
 */
function publish(scratch, clean, wholeRunClean) {
  mkdirSync(OUT_DIR, { recursive: true });
  const manifestPath = join(OUT_DIR, MANIFEST_NAME);
  const previous = existsSync(manifestPath) ? readJson(manifestPath, "existing manifest") : [];
  const replaceAll = !OPTIONS.only && wholeRunClean;
  const merged = new Map(replaceAll ? [] : previous.map((entry) => [entry.id, entry]));
  for (const entry of clean) merged.set(entry.id, entry);
  const entries = [...merged.values()].sort((a, b) => a.id.localeCompare(b.id));
  for (const entry of clean) renameSync(join(scratch, `${entry.id}.png`), join(OUT_DIR, `${entry.id}.png`));
  if (replaceAll) {
    for (const entry of previous) {
      if (!merged.has(entry.id)) rmSync(join(OUT_DIR, `${entry.id}.png`), { force: true });
    }
  }
  const staged = join(scratch, MANIFEST_NAME);
  writeFileSync(staged, JSON.stringify(entries, null, 2) + "\n");
  renameSync(staged, manifestPath);
  console.log(`\n${clean.length} screenshot(s) written; ${MANIFEST_NAME} now lists ${entries.length} entries in ${OUT_DIR}`);
}

await main();
