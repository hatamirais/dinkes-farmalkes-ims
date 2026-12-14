import fs from "node:fs";
import { expect, test } from "playwright/test";
import { getRoleCredentials, loadLocalConfig, resolveRole } from "../scripts/playwright/common.mjs";

const hasLocalAccount = fs.existsSync(new URL("../.env.playwright.local", import.meta.url));

test.use({ headless: true });
test.skip(!hasLocalAccount, "Requires the repository's local Playwright account configuration.");

test("Rincian shows htmx errors without a request context and recovers on retry", async ({ page }) => {
  const credentials = getRoleCredentials(resolveRole("AUDITOR"), loadLocalConfig());
  await page.goto("/login/?next=/reports/");
  await page.locator("#id_username").fill(credentials.username);
  await page.locator("#id_password").fill(credentials.password);
  await page.locator('button[type="submit"]').click();
  await expect(page).toHaveURL(/\/reports\/$/);

  const form = page.locator("#rincianFilterForm");
  const submit = form.getByRole("button", { name: "Terapkan Filter" });
  const error = page.locator("#rincian-request-error");
  const results = page.locator("#rincian-results");
  const previousResults = await results.innerText();
  await expect(error).toBeHidden();

  // An invalid URL fails in htmx before its normal request handlers run.
  await form.evaluate((element) => element.setAttribute("hx-get", "http://["));
  await submit.click();
  await expect(error).toBeVisible();
  expect(await results.innerText()).toBe(previousResults);

  await form.evaluate((element) => element.setAttribute("hx-get", (element as HTMLFormElement).action));
  const retry = page.waitForResponse((response) => response.request().headers()["hx-request"] === "true");
  await submit.click();
  expect((await retry).ok()).toBe(true);
  await expect(error).toBeHidden();
});
