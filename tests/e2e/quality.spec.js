const { test, expect } = require("@playwright/test");
const fs = require("node:fs/promises");

test("preview, opt in to title cleanup, keep selection across translation and recheck", async ({page}) => {
  await page.goto("/");
  await page.locator("#audit-file").setInputFiles({
    name: "example.csv", mimeType: "text/csv",
    buffer: Buffer.from("SKU;Name;Price\nA;Blue  sky;2\nB;Red rose;bad\n")
  });
  await expect(page.locator("#mapping-fields select").first()).toBeAttached();
  await page.locator("#run-button").click();
  await expect(page.locator("#quality-score")).toHaveText("50");
  await page.locator("#name-spaces").check();
  await page.locator("#preview-fixes").click();
  const choice = page.locator(".fix-choice");
  await expect(choice).toBeVisible();
  await expect(choice).not.toBeChecked();
  await expect(page.locator("#apply-fixes")).toBeDisabled();
  await choice.check();
  await page.locator('[data-language="en"]').click();
  await expect(choice).toBeChecked();
  const download = page.waitForEvent("download");
  const recheck = page.waitForResponse(response => response.url().endsWith("/api/audit"));
  await page.locator("#apply-fixes").click();
  const file = await download;
  expect(await fs.readFile(await file.path(), "utf8")).toContain("A;Blue sky;2");
  expect((await recheck).ok()).toBeTruthy();
});

test("catalog presets are editable and the demo score stays separate", async ({page}, info) => {
  await page.goto("/");
  await page.locator('[data-preset="wb"]').click();
  await expect(page.locator("#builder-required-columns")).toHaveValue(/Артикул продавца/);
  await expect(page.locator("#builder-price-threshold")).toHaveValue("30");
  page.once("dialog", dialog => dialog.accept());
  await page.locator('[data-preset="ozon"]').click();
  await expect(page.locator("#builder-required-columns")).toHaveValue(/Название товара/);
  await page.locator("#run-demo").click();
  await expect(page.locator("#quality-score")).toHaveText("75");
  await expect(page.locator("#quality-detail")).toContainText("6 из 8");
  await info.attach("demo-quality", {
    body: await page.locator("#result").screenshot(), contentType: "image/png"
  });
});
