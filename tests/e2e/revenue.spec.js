const { test, expect } = require("@playwright/test");
const fs = require("node:fs/promises");

test("example is isolated, scales by share and fits a narrow viewport", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 1440, height: 980 });
  await page.goto("/");
  await info.attach("catalog-workspace", { body: await page.screenshot(), contentType: "image/png" });
  await page.locator("#run-demo").click();
  await expect(page.locator("#demo-banner")).toBeVisible();
  const amount = page.locator("#impact-total");
  await expect(amount).toHaveText(/19\s?800/);
  await info.attach("demo-result", {
    body: await page.locator("#result").screenshot(), contentType: "image/png"
  });
  await page.locator(".share-options label").nth(1).click();
  await expect(amount).toHaveText(/9\s?900/);
  await page.locator('[data-language="en"]').click();
  await expect(amount).toHaveText("RUB 9,900 less");
  await page.setViewportSize({ width: 360, height: 780 });
  await expect(page.locator('[data-language="ru"]')).toBeVisible();
  await page.locator('[data-language="ru"]').click();
  await expect(amount).toHaveText(/9\s?900/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  const pending = page.waitForEvent("download");
  await page.locator("#download-excel").click();
  const file = await pending;
  expect(file.suggestedFilename()).toBe("fluxus-lima-demo.xlsx");
  expect(await file.failure()).toBeNull();
  await page.locator("#compare-own").click();
  await expect(page.locator("#impact")).toBeHidden();
  await expect(page.locator("#revenue-rub")).not.toBeChecked();
  await expect(page.locator("#baseline-file")).toBeFocused();
});

test("customer estimates require opt-in and never enter a JSON download", async ({ page }) => {
  await page.goto("/");
  await page.locator('.task-card[data-mode="compare"]').click();
  const upload = (side, price) => page.locator("#" + side + "-file").setInputFiles({
    name: side + ".csv", mimeType: "text/csv",
    buffer: Buffer.from("SKU;Price;Stock\nP1;" + price + ";50\n")
  });
  await upload("baseline", 4990);
  await upload("candidate", 499);
  await expect(page.locator("#compare-mapping-fields select").first()).toBeAttached();
  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#impact")).toBeHidden();
  await page.locator("#revenue-rub").check();
  await page.locator("#run-button").click();
  await expect(page.locator("#impact-total")).toHaveText(/224\s?550/);
  const pending = page.waitForEvent("download");
  await page.locator("#download-report").click();
  const json = await fs.readFile(await (await pending).path(), "utf8");
  expect(json).not.toContain("224550");
  expect(json).not.toContain("amounts_rub");
  await upload("candidate", 400);
  await expect(page.locator("#impact")).toBeHidden();
  await expect(page.locator("#revenue-rub")).not.toBeChecked();
});
