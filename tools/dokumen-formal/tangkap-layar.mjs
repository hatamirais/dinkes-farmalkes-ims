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
 *   SCREENS_FILE                default docs/dokumen-formal/screens.json, else tools/dokumen-formal/screens.contoh.json
 *   ACCOUNTS_FILE               default tools/dokumen-formal/akun-contoh.json (role -> username, no passwords)
 *   OUT_DIR                     default docs/dokumen-formal/screenshots
 *   CHROME_BIN                  Chrome/Chromium executable (default: Playwright's own browser build)
 *
 * Screen list format (English keys; the Indonesian aliases route/peran/deskripsi/sorot/pemilih are accepted):
 *   { "screens": [ {
 *       "id": "UI-001", "slug": "login", "route": "/login/", "role": "ANONYMOUS" | one of the ACCOUNTS_FILE roles,
 *       "description": "...", "viewports": ["desktop", "mobile"],        // default ["desktop"]
 *       "actions": [ {"type": "fill|select|click|press|wait", "selector": "...", "value": "..."} ],
 *       "wait_for": "css selector", "full_page": false, "expect_status": 200,
 *       "highlights": [ {"label": "Username field", "selector": "#id_username"} ]
 *   } ] }
 *
 * Output safety: files are written to a scratch folder and moved into OUT_DIR only when every screen
 * succeeded, replacing UI-*.png and manifest.json there. A failed run leaves the previous output untouched.
 * Exit code: 0 success, 1 capture problem (missing selector, unexpected status), 2 usage/setup problem.
 */
import { chromium } from "playwright";
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, "..", "..");
const BASE_URL = (process.env.BASE_URL ?? "http://127.0.0.1:18080").replace(/\/+$/, "");
const OUT_DIR = resolve(process.env.OUT_DIR ?? join(REPO, "docs", "dokumen-formal", "screenshots"));
const ACCOUNTS_FILE = resolve(process.env.ACCOUNTS_FILE ?? join(HERE, "akun-contoh.json"));
const SCREENS_FILE = resolve(
  process.env.SCREENS_FILE ??
    [join(REPO, "docs", "dokumen-formal", "screens.json"), join(HERE, "screens.contoh.json")].find(existsSync) ??
    join(HERE, "screens.contoh.json"),
);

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
const screens = (Array.isArray(screenList) ? screenList : (screenList.screens ?? screenList.layar ?? [])).map(normalizeScreen);
if (!screens.length) fail(2, `no screens in ${SCREENS_FILE}`);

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
const problems = [];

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

async function runActions(page, actions) {
  for (const action of actions) {
    const target = action.selector ? page.locator(action.selector).first() : null;
    if (action.type === "fill") await target.fill(String(action.value ?? ""));
    else if (action.type === "select") await target.selectOption(String(action.value));
    else if (action.type === "click") await target.click();
    else if (action.type === "press") await page.keyboard.press(String(action.value));
    else if (action.type === "wait") await page.waitForTimeout(Number(action.value ?? 300));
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
    problems.push(
      `${entryId}: selector not found for label(s) ${missing.map((label) => `"${label}"`).join(", ")}; ` +
        `available labels on this screen: ${available.length ? available.join(", ") : "(none)"}`,
    );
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
      problems.push(`${entryId}: ${screen.route} answered HTTP ${status}, expected ${screen.expectStatus}`);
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
      viewport: { name: viewport.name, width: viewport.width, height: viewport.height, scale: viewport.scale },
      full_page: screen.fullPage,
      boxes,
    });
    console.log(`  ok  ${entryId}  (${boxes.length}/${screen.highlights.length} boxes)`);
  } catch (error) {
    problems.push(`${entryId}: ${error.message.split("\n")[0]}`);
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
          problems.push(`${viewport.name}/${role}: ${error.message.split("\n")[0]}`);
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

  if (problems.length) {
    rmSync(scratch, { recursive: true, force: true });
    console.error(`\n${problems.length} problem(s); previous output left untouched:`);
    for (const problem of problems) console.error(`  - ${problem}`);
    process.exit(1);
  }

  manifest.sort((a, b) => a.id.localeCompare(b.id));
  writeFileSync(join(scratch, "manifest.json"), JSON.stringify(manifest, null, 2) + "\n");
  mkdirSync(OUT_DIR, { recursive: true });
  for (const name of readdirSync(OUT_DIR)) {
    if (/^UI-.*\.png$/.test(name) || name === "manifest.json") rmSync(join(OUT_DIR, name));
  }
  for (const name of readdirSync(scratch)) renameSync(join(scratch, name), join(OUT_DIR, name));
  rmSync(scratch, { recursive: true, force: true });
  console.log(`\n${manifest.length} screenshots and manifest.json written to ${OUT_DIR}`);
}

await main();
