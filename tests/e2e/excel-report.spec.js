const { test, expect } = require("@playwright/test");
const fs = require("node:fs/promises");

test("local audit shows the row count and downloads both workbook and JSON", async ({ page }) => {
  await page.goto("/");
  await page.locator("#audit-file").setInputFiles({
    name: "synthetic.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("SKU;Price;Stock\nA;bad;1\nB;300;2\n")
  });
  await expect(page.locator('#mapping-fields select').first()).toBeAttached();
  await page.locator("#run-button").click();
  await expect(page.locator("#summary-grid strong").first()).toHaveText("2");
  await expect(page.locator("#review-decision")).toHaveClass(/error/);
  for (const [selector, extension] of [["#download-excel", "xlsx"], ["#download-report", "json"]]) {
    const pending = page.waitForEvent("download");
    await page.locator(selector).click();
    const download = await pending;
    expect(download.suggestedFilename()).toBe("fluxus-lima-audit-report." + extension);
    const bytes = await fs.readFile(await download.path());
    if (extension === "xlsx") {
      expect(bytes.subarray(0, 4)).toEqual(Buffer.from([80, 75, 3, 4]));
    } else {
      expect(JSON.parse(bytes.toString()).rows_checked).toBe(2);
    }
  }
});
