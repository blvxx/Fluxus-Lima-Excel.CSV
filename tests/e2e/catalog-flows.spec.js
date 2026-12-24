const path = require("node:path");
const fs = require("node:fs/promises");
const { test, expect } = require("@playwright/test");
const { AxeBuilder } = require("@axe-core/playwright");

const fixtures = path.join(process.cwd(), "test-results", "e2e-fixtures");

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test("first-run guide, keyboard navigation, language labels and missing-file recovery", async ({ page }) => {
  const skipLink = page.locator(".skip-link");
  await page.keyboard.press("Tab");
  await expect(skipLink).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("#main-content")).toBeFocused();

  const guide = page.locator(".first-run-guide");
  await guide.locator("summary").click();
  await expect(guide).toHaveAttribute("open", "");
  await expect(guide).toContainText("Выберите сценарий");
  await expect(guide).toContainText("Добавьте файлы");

  await page.locator('[data-language="en"]').click();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(guide).toContainText("Choose a workflow");
  await page.locator('[data-language="ru"]').click();

  await page.setViewportSize({ width: 390, height: 844 });
  const horizontalOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth
  );
  expect(horizontalOverflow).toBe(false);

  await page.locator("#run-button").click();
  await expect(page.locator("#error-box")).toBeVisible();
  await expect(page.locator("#error-message")).toContainText("Выберите файл");
  await expect(page.locator("#audit-file")).toBeFocused();
});

test("catalog audit uploads a CSV, displays findings and keeps cell values private", async ({ page }) => {
  await page.locator("#audit-file").setInputFiles(path.join(fixtures, "audit.csv"));
  await expect(page.locator("#mapping-panel")).toBeVisible();

  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#result-description")).toHaveText("Проверка одного каталога");
  await expect(page.locator("#findings-list")).toContainText("Цена указана не числом.");

  const reportText = await page.locator("#result").innerText();
  expect(reportText).not.toContain("E2E-PRIVATE-AUDIT-SKU");
  expect(reportText).not.toContain("E2E Private Audit Item");
});

test("untrusted CSV column markup is rendered as text, never executed", async ({ page }) => {
  const maliciousHeader = "<img src=x onerror='window.__fluxusXssExecuted=true'>";
  const content = [
    "SKU;Price;" + maliciousHeader + ";" + maliciousHeader,
    "A-1;not-a-price;one;two"
  ].join("\n") + "\n";
  await page.evaluate(() => { window.__fluxusXssExecuted = false; });
  await page.locator("#audit-file").setInputFiles({
    name: "untrusted-header.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(content, "utf8")
  });
  await expect(page.locator("#mapping-panel")).toBeVisible();
  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#findings-list")).toContainText(maliciousHeader);
  expect(await page.locator("#findings-list img").count()).toBe(0);
  expect(await page.evaluate(() => window.__fluxusXssExecuted)).toBe(false);
});

test("ambiguous numeric separators are reported until the profile declares their meaning", async ({ page }) => {
  await page.locator("#audit-file").setInputFiles(path.join(fixtures, "numeric-ambiguous.csv"));
  await expect(page.locator("#mapping-panel")).toBeVisible();

  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#findings-list")).toContainText(
    "Не удалось однозначно определить десятичный и тысячный разделители."
  );
  await expect(page.locator("#findings-list")).toContainText(
    "В дополнительных параметрах профиля явно выберите десятичный и тысячный разделители"
  );

  await page.locator("#visual-rules > summary").click();
  await page.locator(".builder-advanced > summary").click();
  await page.locator("#builder-decimal-separator").selectOption(",");
  await page.locator("#builder-group-separator").selectOption(".");

  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#findings-list")).not.toContainText(
    "Не удалось однозначно определить десятичный и тысячный разделители."
  );
});

test("snapshot comparison uploads two exports and detects a material price drop", async ({ page }) => {
  await page.locator('.task-card[data-mode="compare"]').click();
  await page.locator("#baseline-file").setInputFiles(path.join(fixtures, "before.csv"));
  await page.locator("#candidate-file").setInputFiles(path.join(fixtures, "after.csv"));
  await expect(page.locator("#compare-mapping-panel")).toBeVisible();

  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#result-description")).toHaveText("Сравнение двух выгрузок");
  await expect(page.locator("#findings-list")).toContainText(
    "Цена снизилась на установленный порог или больше."
  );

  const reportText = await page.locator("#result").innerText();
  expect(reportText).not.toContain("E2E-PRIVATE-COMPARE-SKU");
  expect(reportText).not.toContain("E2E Private Compare Item");
});

test("template preflight uploads two XLSX workbooks and reports a changed column order", async ({ page }) => {
  await page.locator('.task-card[data-mode="template"]').click();
  await page.locator("#template-file").setInputFiles(path.join(fixtures, "template-original.xlsx"));
  await page.locator("#filled-file").setInputFiles(path.join(fixtures, "template-filled.xlsx"));

  await page.locator("#run-button").click();
  await expect(page.locator("#result")).toBeVisible();
  await expect(page.locator("#result-description")).toHaveText("Проверка заполненного шаблона");
  await expect(page.locator("#findings-list")).toContainText(
    "Порядок столбцов отличается от оригинального шаблона."
  );

  const reportText = await page.locator("#result").innerText();
  expect(reportText).not.toContain("E2E-PRIVATE-TEMPLATE-SKU");
  expect(reportText).not.toContain("SYNTHETIC-BARCODE");
});

test("local server connection loss provides an actionable restart and reload action", async ({ page }) => {
  await page.locator("#audit-file").setInputFiles(path.join(fixtures, "audit.csv"));
  await expect(page.locator("#mapping-panel")).toBeVisible();

  await page.evaluate(() => {
    const originalFetch = window.fetch.bind(window);
    window.fetch = (input, init) => {
      const url = typeof input === "string" ? input : input.url;
      if (url === "/api/audit") {
        return Promise.reject(new TypeError("Failed to fetch"));
      }
      return originalFetch(input, init);
    };
  });

  await page.locator("#run-button").click();
  await expect(page.locator("#error-box")).toBeVisible();
  await expect(page.locator("#error-message")).toContainText("Запустите Fluxus Lima снова");
  await expect(page.locator("#reload-page")).toBeVisible();
});



test("initial workspace passes automated WCAG 2.1 AA checks", async ({ page }) => {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();

  const violations = results.violations.map((violation) => ({
    id: violation.id,
    impact: violation.impact,
    description: violation.description,
    nodes: violation.nodes.map((node) => ({
      target: node.target,
      summary: node.failureSummary,
    })),
  }));

  expect(violations, JSON.stringify(violations, null, 2)).toEqual([]);
});



test("rule builder and alternate workflow panels pass WCAG 2.1 AA checks", async ({ page }) => {
  const scanVisiblePage = async (label) => {
    const results = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .analyze();
    const violations = results.violations.map((violation) => ({
      id: violation.id,
      impact: violation.impact,
      targets: violation.nodes.map((node) => node.target),
    }));
    expect(violations, label + ": " + JSON.stringify(violations, null, 2)).toEqual([]);
  };

  await page.locator("#visual-rules > summary").click();
  await expect(page.locator("#visual-rules")).toHaveAttribute("open", "");
  await scanVisiblePage("expanded visual rules");

  await page.locator('.task-card[data-mode="compare"]').click();
  await scanVisiblePage("comparison workflow");

  await page.locator('.task-card[data-mode="template"]').click();
  await scanVisiblePage("template workflow");
});



test("profile import protects unsaved settings and exports a validated version-2 numeric-format round trip", async ({ page }) => {
  await page.locator("#visual-rules > summary").click();
  await expect(page.locator("#visual-rules")).toHaveAttribute("open", "");

  const importProfile = page.locator("#profile-import-file");
  await importProfile.setInputFiles(path.join(fixtures, "profile-v1.toml"));
  await expect(page.locator("#profile-import-status")).toContainText("Профиль загружен");
  await expect(page.locator("#builder-required-columns")).toHaveValue("Название\nКатегория");
  await expect(page.locator("#builder-category-column")).toHaveValue("Категория");

  await page.locator(".builder-advanced > summary").click();
  await expect(page.locator("#builder-price-threshold")).toHaveValue("35");
  await expect(page.locator("#builder-stock-threshold")).toHaveValue("60");
  await expect(page.locator("#builder-sheet-name")).toHaveValue("Товары");
  await expect(page.locator("#builder-brand-name")).toHaveValue("Demo Agency");
  await expect(page.locator("#builder-accent-color")).toHaveValue("#123ABC");
  await expect(page.locator("#allowed-rules-list .allowed-rule-row")).toHaveCount(1);
  await expect(page.locator("#category-rules-list .category-rule-row")).toHaveCount(1);

  await page.locator("#builder-required-columns").fill("Локальное несохранённое правило");
  page.once("dialog", async (dialog) => {
    expect(dialog.message()).toContain("Сопоставления столбцов");
    expect(dialog.message()).toContain("Артикул");
    expect(dialog.message()).toContain("Обязательные поля");
    expect(dialog.message()).toContain("Поставщик");
    expect(dialog.message()).toContain("«Артикул» → «Новый артикул»");
    await dialog.dismiss();
  });
  await importProfile.setInputFiles(path.join(fixtures, "profile-v1-replacement.toml"));
  await expect(page.locator("#profile-import-status")).toContainText("Импорт отменён");
  await expect(page.locator("#builder-required-columns")).toHaveValue("Локальное несохранённое правило");

  page.once("dialog", (dialog) => dialog.accept());
  await importProfile.setInputFiles(path.join(fixtures, "profile-v1-replacement.toml"));
  await expect(page.locator("#profile-import-status")).toContainText("Профиль загружен");
  await expect(page.locator("#builder-required-columns")).toHaveValue("Название\nПоставщик");
  await expect(page.locator("#builder-category-column")).toHaveValue("");

  await page.locator("#builder-decimal-separator").selectOption(",");
  await page.locator("#builder-group-separator").selectOption(".");

  const downloadPromise = page.waitForEvent("download");
  await page.locator("#download-profile").click();
  const download = await downloadPromise;
  const exportedPath = path.join(fixtures, "profile-exported.toml");
  await download.saveAs(exportedPath);
  const exported = await fs.readFile(exportedPath, "utf-8");
  expect(exported).toContain("version = 2");
  expect(exported).toContain("[numbers]");
  expect(exported).toContain('decimal_separator = ","');
  expect(exported).toContain('group_separator = "."');
  expect(exported).toContain('sku = "Новый артикул"');
  expect(exported).toContain('required = ["Название", "Поставщик"]');

  page.once("dialog", (dialog) => dialog.accept());
  await importProfile.setInputFiles(exportedPath);
  await expect(page.locator("#profile-import-status")).toContainText("Профиль загружен");
  await expect(page.locator("#builder-decimal-separator")).toHaveValue(",");
  await expect(page.locator("#builder-group-separator")).toHaveValue(".");

  await importProfile.setInputFiles(path.join(fixtures, "profile-future-version.toml"));
  await expect(page.locator("#error-box")).toBeVisible();
  await expect(page.locator("#error-message")).toContainText("Profile version must be 1");
  await expect(page.locator("#builder-required-columns")).toHaveValue("Название\nПоставщик");
});
