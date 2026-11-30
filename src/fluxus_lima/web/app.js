(() => {
  "use strict";

  const token = document.querySelector('meta[name="fluxus-token"]')?.content || "";
  const form = document.getElementById("work-form");
  const progress = document.getElementById("progress");
  const resultSection = document.getElementById("result");
  const errorBox = document.getElementById("error-box");
  const runButton = document.getElementById("run-button");
  const findingsList = document.getElementById("findings-list");
  const summaryGrid = document.getElementById("summary-grid");
  const findingCount = document.getElementById("finding-count");
  const emptyState = document.getElementById("empty-state");
  const languageButtons = document.querySelectorAll("[data-language]");
  const modeButtons = document.querySelectorAll("[data-mode]");
  let language = "ru";
  let mode = "audit";
  let latestReport = null;

  const messages = {
    ru: {
      localStatus: "Файлы остаются на компьютере", workspace: "РАБОЧЕЕ ПРОСТРАНСТВО",
      navAudit: "Проверить каталог", navCompare: "Сравнить выгрузки", navTemplate: "Проверить шаблон",
      privateTitle: "Ваши данные под контролем", privateText: "Файлы не отправляются в облако и удаляются после проверки.",
      breadcrumbHome: "Главная", breadcrumbTask: "Работа с каталогом", connected: "Локально подключено",
      eyebrow: "ПРОВЕРКА КАЧЕСТВА ДАННЫХ", headline: "Каталоги товаров —<br>без неприятных сюрпризов.",
      introCopy: "Выберите задачу и добавьте файлы. Fluxus Lima проверит данные и объяснит, что стоит исправить.",
      chooseTask: "Что будем делать?", chooseTaskHint: "Начните с одного из трёх сценариев.", stepOne: "ШАГ 1 ИЗ 2",
      auditCopy: "Найти пустые поля, повторы и некорректные значения.",
      compareCopy: "Увидеть, что изменилось между двумя файлами.",
      templateCopy: "Сверить заполненный Excel с оригинальным шаблоном.",
      addFiles: "Добавьте файлы", addFilesHint: "Поддерживаются CSV и XLSX. Исходники не изменяются.",
      dropFile: "Перетащите файл сюда", orBrowse: "или нажмите, чтобы выбрать на компьютере",
      fileTypes: "CSV или Excel · до 25 МБ", oldFile: "Старая выгрузка", oldFileHint: "Файл, с которым сравниваем",
      newFile: "Новая выгрузка", newFileHint: "Файл, который нужно проверить",
      originalTemplate: "Оригинальный шаблон", originalTemplateHint: "Пустой XLSX из кабинета продавца",
      filledTemplate: "Заполненный файл", filledTemplateHint: "Файл, который подготовили к загрузке",
      xlsxOnly: "Только XLSX · до 25 МБ", alsoAudit: "Дополнительно проверить данные товаров",
      sheetName: "Лист (необязательно)", headerRow: "Строка заголовков (необязательно)",
      advanced: "Дополнительные правила (необязательно)", optional: "необязательно",
      profileHint: "Загрузите TOML-профиль, если у вас уже настроены свои столбцы, справочники и правила по категориям. Для обычной проверки это не требуется.",
      chooseProfile: "Выбрать профиль .toml", localOnly: "Обработка выполняется на этом компьютере",
      runCheck: "Начать проверку", processing: "Анализируем файл…",
      processingHint: "Не закрывайте вкладку. Файлы обрабатываются локально.",
      resultLabel: "РЕЗУЛЬТАТ", reportTitle: "Отчёт о проверке", downloadReport: "Скачать отчёт",
      findings: "Что требует внимания", findingsHint: "Ниже — список найденных замечаний.",
      allGood: "Замечаний не найдено", allGoodHint: "По включённым проверкам файл выглядит хорошо.",
      reportPrivacy: "Отчёт не содержит артикулы и значения ячеек товаров.",
      localAssistant: "Локальный помощник",
      notOfficial: "Проверки помогают найти проблемы, но не гарантируют приём файла маркетплейсом.",
      errors: "Ошибки", warnings: "Предупреждения", checkedRows: "Проверено строк", totalIssues: "Всего замечаний",
      beforeRows: "Строк до", afterRows: "Строк после", added: "Добавлено", removed: "Удалено",
      updated: "Изменено", unchanged: "Без изменений", structure: "Структура шаблона",
      matches: "Совпадает", notMatches: "Есть отличия", findingAt: "Строка", column: "Столбец",
      worksheet: "Лист", error: "Ошибка", warning: "Предупреждение", info: "Информация",
      sourceTemplate: "Структура шаблона", sourceCatalog: "Данные товаров",
      noFile: "Выберите файл для продолжения.", twoFiles: "Выберите оба файла для продолжения.",
      templateFiles: "Выберите оригинальный шаблон и заполненный XLSX-файл.",
      fileTooBig: "Файл превышает лимит 25 МБ.", invalidProfile: "Профиль должен быть файлом .toml.",
      loadFailed: "Не удалось выполнить проверку.", serverUnavailable: "Не удалось связаться с локальным приложением. Перезагрузите страницу.",
      invalidPrice: "Цена указана не числом.", negativePrice: "Цена не может быть отрицательной.",
      invalidStock: "Остаток указан не числом.", negativeStock: "Остаток не может быть отрицательным.",
      fractionalStock: "Остаток содержит дробное значение.", emptySku: "Не заполнен артикул товара.",
      duplicateSku: "Артикул повторяется в каталоге.", duplicateBarcode: "Штрихкод повторяется.",
      missingRequired: "Не заполнено обязательное поле.", missingRequiredColumn: "Не найден обязательный столбец.",
      invalidAllowed: "Значение отсутствует в настроенном справочнике.",
      missingAllowedColumn: "Не найден столбец для проверки по справочнику.",
      missingCategory: "Для товара не указана категория.", missingCategoryColumn: "Не найден столбец категории.",
      missingCategoryField: "Для этой категории не найден обязательный столбец.",
      missingCategoryValue: "Не заполнена характеристика, обязательная для этой категории.",
      invalidGtin: "Контрольная цифра штрихкода некорректна.",
      duplicateHeader: "В таблице повторяется название столбца.",
      invalidHeader: "Проверьте строку заголовков таблицы.",
      rowMismatch: "В строке отличается количество ячеек от заголовка.",
      missingWorksheet: "В книге отсутствует обязательный лист.",
      missingHeader: "Не удалось найти строку заголовков.",
      genericIssue: "Найдено замечание, которое требует проверки.",
      priceZero: "Цена товара стала нулевой.", largePriceDrop: "Цена снизилась на установленный порог или больше.",
      stockZero: "Остаток товара стал нулевым.", largeStockDrop: "Остаток снизился на установленный порог или больше.",
      barcodeChanged: "Штрихкод товара изменился.", barcodeRemoved: "Штрихкод был удалён.",
      barcodeAdded: "Добавлен новый штрихкод.", productNameCleared: "Очищено название товара.",
      massProductRemoval: "Из новой выгрузки исчезла большая доля товаров.",
      priceColumnRemoved: "В новой выгрузке отсутствует столбец цены.",
      stockColumnRemoved: "В новой выгрузке отсутствует столбец остатков.",
      affected: "Затронуто товаров",
      emptyHeaderName: "У столбца отсутствует название.", ambiguousSemanticHeader: "Несколько столбцов выглядят как одно и то же поле.",
      missingSkuColumn: "Не найден столбец с артикулом товара.", missingGtinColumn: "Для проверки штрихкода не найден столбец.",
      missingColumn: "Не найден настроенный столбец.", unrecognizedGtin: "Формат штрихкода не распознан как поддерживаемый GTIN/EAN.",
      missingWorksheet: "В книге отсутствует обязательный лист.", unexpectedWorksheet: "В книге есть дополнительный лист.",
      worksheetOrder: "Порядок листов отличается от оригинального шаблона.", visibilityChanged: "Изменена видимость листа.",
      selectedWorksheetMissing: "Не найден выбранный лист книги.",
      dataWorksheetNotDetected: "Не удалось определить лист с товарами.",
      templateHeader: "Не удалось определить строку заголовков в оригинальном шаблоне.",
      candidateHeader: "Не удалось определить строку заголовков в заполненном файле.",
      headerRowChanged: "Строка заголовков расположена иначе, чем в оригинальном шаблоне.",
      worksheetColumns: "Набор столбцов отличается от оригинального шаблона.",
      worksheetColumnOrder: "Порядок столбцов отличается от оригинального шаблона.",
      reportAudit: "Проверка одного каталога", reportCompare: "Сравнение двух выгрузок",
      reportTemplate: "Проверка заполненного шаблона"
    },
    en: {
      localStatus: "Files stay on this computer", workspace: "WORKSPACE",
      navAudit: "Check a catalog", navCompare: "Compare exports", navTemplate: "Check a template",
      privateTitle: "Your data stays private", privateText: "Files are not uploaded to the cloud and are deleted after processing.",
      breadcrumbHome: "Home", breadcrumbTask: "Catalog workspace", connected: "Connected locally",
      eyebrow: "DATA QUALITY CHECKS", headline: "Product catalogs —<br>without unpleasant surprises.",
      introCopy: "Choose a task and add your files. Fluxus Lima checks the data and explains what needs attention.",
      chooseTask: "What would you like to do?", chooseTaskHint: "Start with one of these three workflows.", stepOne: "STEP 1 OF 2",
      auditCopy: "Find empty fields, duplicates, and invalid values.",
      compareCopy: "See what changed between two files.",
      templateCopy: "Compare a completed Excel file with its original template.",
      addFiles: "Add your files", addFilesHint: "CSV and XLSX are supported. Original files are never modified.",
      dropFile: "Drop a file here", orBrowse: "or click to choose a file from your computer",
      fileTypes: "CSV or Excel · up to 25 MB", oldFile: "Older export", oldFileHint: "The file to compare from",
      newFile: "New export", newFileHint: "The file to check", originalTemplate: "Original template",
      originalTemplateHint: "Blank XLSX downloaded from the seller account",
      filledTemplate: "Completed file", filledTemplateHint: "The file prepared for upload",
      xlsxOnly: "XLSX only · up to 25 MB", alsoAudit: "Also check product data",
      sheetName: "Worksheet (optional)", headerRow: "Header row (optional)",
      advanced: "Additional rules (optional)", optional: "optional",
      profileHint: "Upload a TOML profile if you already have custom column mappings, dictionaries, and category rules. This is not required for a basic check.",
      chooseProfile: "Choose a .toml profile", localOnly: "Processing runs on this computer",
      runCheck: "Start checking", processing: "Checking your file…",
      processingHint: "Keep this tab open. Files are processed locally.",
      resultLabel: "RESULT", reportTitle: "Check report", downloadReport: "Download report",
      findings: "Items to review", findingsHint: "Here are the findings from this check.",
      allGood: "No issues found", allGoodHint: "The file looks good based on the enabled checks.",
      reportPrivacy: "The report does not include product SKUs or cell values.",
      localAssistant: "Local assistant",
      notOfficial: "Checks help find problems but do not guarantee marketplace acceptance.",
      errors: "Errors", warnings: "Warnings", checkedRows: "Rows checked", totalIssues: "Total findings",
      beforeRows: "Rows before", afterRows: "Rows after", added: "Added", removed: "Removed",
      updated: "Updated", unchanged: "Unchanged", structure: "Template structure",
      matches: "Matches", notMatches: "Differences found", findingAt: "Row", column: "Column",
      worksheet: "Worksheet", error: "Error", warning: "Warning", info: "Info",
      sourceTemplate: "Template structure", sourceCatalog: "Product data",
      noFile: "Choose a file to continue.", twoFiles: "Choose both files to continue.",
      templateFiles: "Choose the original template and the completed XLSX file.",
      fileTooBig: "A file exceeds the 25 MB limit.", invalidProfile: "The profile must be a .toml file.",
      loadFailed: "The check could not be completed.",
      serverUnavailable: "Could not reach the local app. Reload the page.",
      invalidPrice: "Price is not a valid number.", negativePrice: "Price cannot be negative.",
      invalidStock: "Stock is not a valid number.", negativeStock: "Stock cannot be negative.",
      fractionalStock: "Stock contains a fractional value.", emptySku: "Product SKU is empty.",
      duplicateSku: "A SKU appears more than once in the catalog.", duplicateBarcode: "A barcode is duplicated.",
      missingRequired: "A required field is empty.", missingRequiredColumn: "A required column was not found.",
      invalidAllowed: "The value is not in the configured dictionary.",
      missingAllowedColumn: "The dictionary column was not found.",
      missingCategory: "The product category is missing.", missingCategoryColumn: "The category column was not found.",
      missingCategoryField: "A required column for this category was not found.",
      missingCategoryValue: "A field required for this product category is empty.",
      invalidGtin: "The barcode check digit is invalid.", duplicateHeader: "A column name is duplicated.",
      invalidHeader: "Check the table header row.", rowMismatch: "This row has a different number of cells than the header.",
      missingWorksheet: "A required worksheet is missing.", missingHeader: "The header row could not be detected.",
      genericIssue: "A finding needs review.", priceZero: "A product price changed to zero.",
      largePriceDrop: "A product price dropped by the configured threshold or more.",
      stockZero: "A product stock value changed to zero.",
      largeStockDrop: "A product stock value dropped by the configured threshold or more.",
      barcodeChanged: "A product barcode changed.", barcodeRemoved: "A product barcode was removed.",
      barcodeAdded: "A new product barcode was added.", productNameCleared: "A product name was cleared.",
      massProductRemoval: "A large share of products disappeared from the new export.",
      priceColumnRemoved: "The price column is missing from the new export.",
      stockColumnRemoved: "The stock column is missing from the new export.",
      affected: "Affected products", emptyHeaderName: "A column has no name.",
      ambiguousSemanticHeader: "Multiple columns appear to represent the same field.",
      missingSkuColumn: "The product SKU column was not found.", missingGtinColumn: "The barcode column required for GTIN checking was not found.",
      missingColumn: "A configured column was not found.", unrecognizedGtin: "The barcode format is not a supported GTIN/EAN length.",
      missingWorksheet: "A required worksheet is missing.", unexpectedWorksheet: "The workbook contains an extra worksheet.",
      worksheetOrder: "Worksheet order differs from the original template.", visibilityChanged: "Worksheet visibility has changed.",
      selectedWorksheetMissing: "The selected worksheet was not found.",
      dataWorksheetNotDetected: "The product worksheet could not be identified.",
      templateHeader: "The header row could not be detected in the original template.",
      candidateHeader: "The header row could not be detected in the completed workbook.",
      headerRowChanged: "The header row is in a different position than in the original template.",
      worksheetColumns: "The set of columns differs from the original template.",
      worksheetColumnOrder: "The column order differs from the original template.",
      reportAudit: "Single catalog check",
      reportCompare: "Catalog comparison", reportTemplate: "Template preflight"
    }
  };

  const issueTranslations = {
    empty_sku: "emptySku", duplicate_sku: "duplicateSku", duplicate_barcode: "duplicateBarcode",
    invalid_price: "invalidPrice", negative_price: "negativePrice", invalid_stock: "invalidStock",
    negative_stock: "negativeStock", fractional_stock: "fractionalStock",
    missing_required_value: "missingRequired", missing_required_column: "missingRequiredColumn",
    invalid_allowed_value: "invalidAllowed", missing_allowed_values_column: "missingAllowedColumn",
    missing_category_value: "missingCategory", missing_category_column: "missingCategoryColumn",
    missing_category_required_column: "missingCategoryField",
    missing_category_required_value: "missingCategoryValue",
    empty_header_name: "emptyHeaderName", duplicate_header: "duplicateHeader",
    ambiguous_semantic_header: "ambiguousSemanticHeader",
    missing_sku_column: "missingSkuColumn", missing_gtin_column: "missingGtinColumn",
    missing_column: "missingColumn", unrecognized_gtin_format: "unrecognizedGtin",
    invalid_gtin_checksum: "invalidGtin", row_column_count_mismatch: "rowMismatch",
    price_became_zero: "priceZero", large_price_drop: "largePriceDrop",
    stock_zeroed: "stockZero", large_stock_drop: "largeStockDrop",
    barcode_changed: "barcodeChanged", barcode_removed: "barcodeRemoved",
    barcode_added: "barcodeAdded", product_name_cleared: "productNameCleared",
    mass_product_removal: "massProductRemoval", price_column_removed: "priceColumnRemoved",
    stock_column_removed: "stockColumnRemoved",
    missing_worksheet: "missingWorksheet", unexpected_worksheet: "unexpectedWorksheet",
    selected_worksheet_missing: "selectedWorksheetMissing",
    data_worksheet_not_detected: "dataWorksheetNotDetected",
    worksheet_order_changed: "worksheetOrder", worksheet_visibility_changed: "visibilityChanged",
    template_header_not_detected: "templateHeader", candidate_header_not_detected: "candidateHeader",
    header_row_changed: "headerRowChanged", worksheet_columns_changed: "worksheetColumns",
    worksheet_column_order_changed: "worksheetColumnOrder",
    audit_worksheet_missing: "missingWorksheet", audit_header_not_detected: "missingHeader"
  };

  function t(key) { return messages[language][key] || key; }

  function setLanguage(next) {
    language = next;
    document.documentElement.lang = next;
    document.querySelectorAll("[data-i18n]").forEach((element) => {
      const key = element.dataset.i18n;
      const value = t(key);
      if (value.includes("<br>")) element.innerHTML = value;
      else element.textContent = value;
    });
    languageButtons.forEach((button) => {
      const selected = button.dataset.language === language;
      button.classList.toggle("selected", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
    if (latestReport) renderReport(latestReport);
  }

  function setMode(next) {
    mode = next;
    document.querySelectorAll("[data-panel]").forEach((panel) => {
      panel.classList.toggle("hidden", panel.dataset.panel !== mode);
    });
    modeButtons.forEach((button) => {
      const selected = button.dataset.mode === mode;
      button.classList.toggle("active", selected);
      button.classList.toggle("selected", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
    document.querySelector('[data-i18n="breadcrumbTask"]').textContent = t(
      mode === "audit" ? "navAudit" : mode === "compare" ? "navCompare" : "navTemplate"
    );
    errorBox.classList.add("hidden");
    resultSection.classList.add("hidden");
  }

  function updateFileLabel(input) {
    const target = document.querySelector('[data-file-label="' + input.id + '"]');
    if (target) target.textContent = input.files?.[0]?.name || "";
    if (input.id === "profile-file") {
      document.getElementById("profile-name").textContent = input.files?.[0]?.name || "";
    }
  }

  function bindFileInputs() {
    document.querySelectorAll('input[type="file"]').forEach((input) => {
      input.addEventListener("change", () => updateFileLabel(input));
      const zone = input.closest(".upload-zone");
      if (!zone) return;
      ["dragenter", "dragover"].forEach((eventName) => {
        zone.addEventListener(eventName, (event) => {
          event.preventDefault();
          zone.classList.add("dragging");
        });
      });
      ["dragleave", "drop"].forEach((eventName) => {
        zone.addEventListener(eventName, (event) => {
          event.preventDefault();
          zone.classList.remove("dragging");
        });
      });
      zone.addEventListener("drop", (event) => {
        const files = event.dataTransfer?.files;
        if (!files || !files.length) return;
        const transfer = new DataTransfer();
        transfer.items.add(files[0]);
        input.files = transfer.files;
        updateFileLabel(input);
      });
    });
  }

  function showError(text) {
    errorBox.textContent = text;
    errorBox.classList.remove("hidden");
    errorBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function requiredFilesPresent() {
    const ids = mode === "audit"
      ? ["audit-file"]
      : mode === "compare"
        ? ["baseline-file", "candidate-file"]
        : ["template-file", "filled-file"];
    for (const id of ids) {
      const input = document.getElementById(id);
      if (!input.files || !input.files.length) {
        showError(mode === "audit" ? t("noFile") : mode === "compare" ? t("twoFiles") : t("templateFiles"));
        return false;
      }
    }
    const selected = ids.map((id) => document.getElementById(id).files[0]);
    if (selected.some((file) => file.size > 25 * 1024 * 1024)) {
      showError(t("fileTooBig"));
      return false;
    }
    const profile = document.getElementById("profile-file").files[0];
    if (profile && (!profile.name.toLowerCase().endsWith(".toml") || profile.size > 256 * 1024)) {
      showError(t("invalidProfile"));
      return false;
    }
    return true;
  }

  function summaryItems(report) {
    const summary = report.summary || {};
    if (report.mode === "audit") {
      return [
        ["checkedRows", summary.rows_checked ?? 0, "blue"],
        ["errors", summary.errors ?? 0, "red"],
        ["warnings", summary.warnings ?? 0, "amber"],
        ["totalIssues", summary.total_issues ?? 0, "blue"]
      ];
    }
    if (report.mode === "comparison") {
      return [
        ["beforeRows", summary.baseline_rows ?? 0, "blue"],
        ["afterRows", summary.candidate_rows ?? 0, "blue"],
        ["added", summary.added ?? 0, "green"],
        ["removed", summary.removed ?? 0, "amber"],
        ["updated", summary.updated ?? 0, "blue"],
        ["errors", summary.errors ?? 0, "red"],
        ["warnings", summary.warnings ?? 0, "amber"]
      ];
    }
    const result = [
      ["errors", summary.errors ?? ((summary.template_errors || 0) + (summary.catalog_errors || 0)), "red"],
      ["warnings", summary.warnings ?? ((summary.template_warnings || 0) + (summary.catalog_warnings || 0)), "amber"]
    ];
    if (summary.structure_matches !== undefined) {
      result.push(["structure", summary.structure_matches ? t("matches") : t("notMatches"), summary.structure_matches ? "green" : "red"]);
    }
    if (summary.rows_checked !== undefined) result.unshift(["checkedRows", summary.rows_checked, "blue"]);
    return result;
  }

  function metaItem(label, value) {
    const item = document.createElement("span");
    item.textContent = label ? label + ": " + value : String(value);
    return item;
  }

  function renderReport(report) {
    latestReport = report;
    summaryGrid.replaceChildren();
    summaryItems(report).forEach(([label, value, color]) => {
      const tile = document.createElement("div");
      tile.className = "summary-tile " + color;
      const caption = document.createElement("span");
      caption.textContent = typeof label === "string" ? t(label) : label;
      const number = document.createElement("strong");
      number.textContent = String(value);
      tile.append(caption, number);
      summaryGrid.append(tile);
    });

    findingsList.replaceChildren();
    const issues = Array.isArray(report.issues) ? report.issues : [];
    findingCount.textContent = String(issues.length);
    emptyState.classList.toggle("hidden", issues.length > 0);
    findingsList.classList.toggle("hidden", issues.length === 0);
    issues.slice(0, 500).forEach((issue) => {
      const severity = issue.severity === "error" ? "error" : issue.severity === "warning" ? "warning" : "info";
      const card = document.createElement("article");
      card.className = "finding " + severity;
      const mark = document.createElement("span");
      mark.className = "finding-mark";
      mark.textContent = severity === "error" ? "!" : severity === "warning" ? "△" : "i";
      const body = document.createElement("div");
      body.className = "finding-body";
      const title = document.createElement("strong");
      const translationKey = issueTranslations[issue.code];
      title.textContent = translationKey ? t(translationKey) : (issue.message || t("genericIssue"));
      body.append(title);
      if (!translationKey && issue.message && issue.message !== title.textContent) {
        const message = document.createElement("p");
        message.textContent = issue.message;
        body.append(message);
      }
      const meta = document.createElement("div");
      meta.className = "finding-meta";
      const tag = document.createElement("span");
      tag.className = "severity-tag";
      tag.textContent = t(severity);
      meta.append(tag);
      if (issue.row) meta.append(metaItem(t("findingAt"), issue.row));
      if (issue.column) meta.append(metaItem(t("column"), issue.column));
      if (issue.sheet) meta.append(metaItem(t("worksheet"), issue.sheet));
      if (issue.source) meta.append(metaItem("", issue.source === "template" ? t("sourceTemplate") : t("sourceCatalog")));
      if (issue.affected) meta.append(metaItem(t("affected"), issue.affected));
      body.append(meta);
      card.append(mark, body);
      findingsList.append(card);
    });
    document.getElementById("result-description").textContent =
      t(report.mode === "audit" ? "reportAudit" : report.mode === "comparison" ? "reportCompare" : "reportTemplate");
    resultSection.classList.remove("hidden");
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function submitForm(event) {
    event.preventDefault();
    errorBox.classList.add("hidden");
    if (!requiredFilesPresent()) return;
    const endpoint = mode === "audit" ? "/api/audit" : mode === "compare" ? "/api/compare" : "/api/template";
    const data = new FormData();
    const activeInputs = mode === "audit"
      ? [["file", "audit-file"]]
      : mode === "compare"
        ? [["baseline", "baseline-file"], ["candidate", "candidate-file"]]
        : [["template", "template-file"], ["candidate", "filled-file"]];
    activeInputs.forEach(([field, id]) => data.append(field, document.getElementById(id).files[0]));
    const selectedProfile = document.getElementById("profile-file").files[0];
    if (selectedProfile) data.append("profile", selectedProfile);
    if (mode === "template") {
      data.append("audit_data", form.querySelector('input[name="audit_data"]').checked ? "true" : "false");
      data.append("sheet_name", form.querySelector('input[name="sheet_name"]').value);
      data.append("header_row", form.querySelector('input[name="header_row"]').value);
    }
    progress.classList.remove("hidden");
    resultSection.classList.add("hidden");
    runButton.disabled = true;
    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      const payload = await response.json();
      if (!response.ok || !payload.ok) throw new Error(payload.error || t("loadFailed"));
      renderReport(payload.result);
    } catch (error) {
      showError(error instanceof TypeError ? t("serverUnavailable") : (error.message || t("loadFailed")));
    } finally {
      progress.classList.add("hidden");
      runButton.disabled = false;
    }
  }

  function downloadReport() {
    if (!latestReport || !latestReport.payload) return;
    const blob = new Blob([JSON.stringify(latestReport.payload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "fluxus-lima-" + latestReport.mode + "-report.json";
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  languageButtons.forEach((button) => button.addEventListener("click", () => setLanguage(button.dataset.language)));
  modeButtons.forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));
  document.getElementById("download-report").addEventListener("click", downloadReport);
  form.addEventListener("submit", submitForm);
  bindFileInputs();
  setLanguage("ru");
  setMode("audit");
})();
