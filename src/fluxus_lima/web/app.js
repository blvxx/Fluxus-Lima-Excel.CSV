(() => {
  "use strict";

  const token = document.querySelector('meta[name="fluxus-token"]')?.content || "";
  const form = document.getElementById("work-form");
  const progress = document.getElementById("progress");
  const resultSection = document.getElementById("result");
  const errorBox = document.getElementById("error-box");
  const errorMessage = document.getElementById("error-message");
  const reloadPageButton = document.getElementById("reload-page");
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
  const demoButton = document.getElementById("run-demo");
  const impact = document.getElementById("impact");
  const revenueOption = document.getElementById("revenue-rub");
  let reportGeneration = 0;
  let excelRequest = null;
  const excelButton = document.getElementById("download-excel");
  const excelStatus = document.getElementById("excel-status");
  const excelMime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
  let latestAuditFile = null;
  let latestProfileFile = null;
  let latestRulesJson = null;
  let categoryColumnManuallySet = false;
  let latestFixPreview = null;
  let latestFixReplacements = [];
  let latestColumnInspection = null;
  let selectedColumnMappings = {};
  let importedProfileColumns = {};
  let latestCompareInspection = null;
  let compareColumnMappings = { baseline: {}, candidate: {} };
  let inspectSequence = 0;
  let compareInspectSequence = 0;
  let latestHistoryRecords = [];
  let historyEnabled = false;
  let historyRecordCount = 0;

  const messages = {
    ru: {
      localStatus: "Файлы остаются на компьютере", workspace: "РАБОЧЕЕ ПРОСТРАНСТВО",
      mainNavigation: "Основная навигация", languageSelection: "Выбор языка",
      skipToContent: "Перейти к основному содержимому",
      presetTitle: "Быстрые настройки для каталога",
      presetHint: "Это примеры для таблиц с одной строкой заголовков. Проверьте названия полей перед запуском.",
      qualityAudit: "Качество каталога",
      qualityCompare: "Качество новой выгрузки",
      qualityHint: "Без замечаний — {clean} из {rows} строк по выбранным правилам.",
      qualityDisclaimer: " Изменения между файлами оцениваются отдельно.",
      qualityEmpty: "В таблице нет строк с товарами. Оценка недоступна.",
      qualityStructure: "Проверьте заголовки и выбранные правила. До устранения проблем оценка недоступна.",
      nameSpaces: "Убрать повторные и неразрывные пробелы в названиях товаров",
      nameSpacesKind: "Пробелы в названии",
      demoLabel: "Запустить демо",
      demoHint: "8 товаров · Без своих файлов",
      demoNotice: "Демо на вымышленных данных. Ваши файлы не участвовали в расчёте.",
      compareOwn: "Сравнить свои файлы",
      estimate: "Оценить разницу в выручке и добавить итог в Excel",
      estimateHint: "Цены в обоих файлах должны быть в рублях, остатки в новой выгрузке — в штуках. Все четыре сценария попадут в Excel.",
      impactTitle: "Разница в выручке при снижении цен",
      impactMethod: "Сумма снижений цен с учётом нового остатка и доли продаж. Повышения цен исключены.",
      impactHint: "Сравниваем одинаковый объём продаж по старым и новым ценам. Фактический спрос и затраты неизвестны.",
      impactShare: "Доля проданного остатка",
      impactMissing: "Проверьте столбцы цен в обеих выгрузках и остатка в новой. Для артикула, цены и остатка нужны разные столбцы.",
      impactEmpty: "Нет совпадений по уникальным артикулам с подходящими данными. Проверьте цены и остатки.",
      impactCoverage: "Совпало по артикулу — {matched}. Пригодно для расчёта — {eligible}. Снижений с остатком — {reductions}.",
      impactSkipped: " Пропущены строки с пустыми, отрицательными или неподходящими значениями. Проверьте формат чисел.",
      impactNone: "Оценка недоступна",
      impactAmount: "На {amount} ₽ меньше",
      impactZero: "0 ₽",
      firstRunSummary: "Как начать проверку",
      firstRunStepOne: "Выберите сценарий",
      firstRunStepOneHint: "Для одной таблицы выберите «Проверить каталог».",
      firstRunStepTwo: "Добавьте файлы",
      firstRunStepTwoHint: "Для сравнения нужны старая и новая выгрузки; для шаблона — исходная пустая и заполненная книги.",
      firstRunStepThree: "Запустите проверку",
      firstRunStepThreeHint: "Начните без дополнительных правил. Их можно настроить позже.",
      firstRunPrivacy: "Поддерживаются CSV и XLSX до 25 МБ. Исходные файлы не перезаписываются.",
      reloadPage: "Перезагрузить страницу",
      navAudit: "Проверить каталог", navCompare: "Сравнить выгрузки", navTemplate: "Проверить шаблон",
      privateTitle: "Ваши данные под контролем", privateText: "Временные копии удаляются после проверки. Исходные файлы сохраняются.",
      breadcrumbHome: "Главная", breadcrumbTask: "Работа с каталогом", connected: "На этом компьютере",
      eyebrow: "FLUXUS LIMA  /  КОНТРОЛЬ ДАННЫХ", headline: "Проверка товарных каталогов",
      introCopy: "Проверьте цены, остатки и артикулы перед загрузкой. Сравните две выгрузки, чтобы оценить влияние снижения цен.",
      chooseTask: "Выберите задачу", chooseTaskHint: "Для оценки выручки выберите сравнение выгрузок.", stepOne: "ШАГ 1 ИЗ 2",
      auditCopy: "Найти пустые поля, повторы и некорректные значения.",
      compareCopy: "Найти изменения цен и остатков, оценить разницу в выручке.",
      templateCopy: "Сверить заполненный Excel с оригинальным шаблоном.",
      addFiles: "Добавьте файлы", addFilesHint: "Поддерживаются CSV и XLSX. Исходники не изменяются.",
      dropFile: "Перетащите файл сюда", orBrowse: "или нажмите, чтобы выбрать на компьютере",
      fileTypes: "CSV или Excel · до 25 МБ", oldFile: "Старая выгрузка", oldFileHint: "Файл, с которым сравниваем",
      newFile: "Новая выгрузка", newFileHint: "Файл, который нужно проверить",
      originalTemplate: "Оригинальный шаблон", originalTemplateHint: "Пустой XLSX из кабинета продавца",
      filledTemplate: "Заполненный файл", filledTemplateHint: "Файл, который подготовили к загрузке",
      xlsxOnly: "Только XLSX · до 25 МБ", alsoAudit: "Дополнительно проверить данные товаров",
      sheetName: "Лист (необязательно)", headerRow: "Строка заголовков (необязательно)",
      advanced: "Готовый профиль TOML", optional: "необязательно",
      profileHint: "Загрузите TOML-профиль, если у вас уже настроены свои столбцы, справочники и правила по категориям. Для обычной проверки это не требуется.",
      chooseProfile: "Выбрать профиль .toml", localOnly: "Обработка выполняется на этом компьютере",
      runCheck: "Начать проверку", processing: "Анализируем файл…",
      processingHint: "Не закрывайте вкладку. Файлы обрабатываются локально.",
      excelLabel: "Скачать Excel", excelBusy: "Повторно проверяем исходные файлы на этом компьютере…",
      excelError: "Не удалось создать Excel. Проверьте доступ к файлам и повторите проверку.",
      reviewErrors: "До загрузки устраните ошибки и повторите проверку. В Excel указаны номера строк и следующие действия.",
      reviewWarnings: "Перед загрузкой сверьте предупреждения с исходными данными.",
      reviewChanges: "Сверьте изменённые позиции на листе «Изменения». По включённым правилам замечаний нет.",
      reviewClear: "По включённым правилам замечаний нет. Приёмку файла определяет площадка.",
      resultLabel: "РЕЗУЛЬТАТ", reportTitle: "Отчёт о проверке", downloadReport: "Скачать отчёт",
      findings: "Что требует внимания", findingsHint: "Ниже — список найденных замечаний.",
      allGood: "Замечаний не найдено", allGoodHint: "По включённым проверкам файл выглядит хорошо.",
      reportPrivacy: "Отчёт не содержит артикулы и значения ячеек товаров.",
      historyTitle: "История проверок",
      historyHint: "Сохраняются только даты и числовые сводки. Файлы, их названия, артикулы и значения ячеек не сохраняются.",
      historyEnable: "Сохранять историю на этом компьютере",
      historyEnabledStatus: "История включена. Новые сводки будут сохраняться локально.",
      historyDisabledStatus: "История выключена. Новые проверки не сохраняются.",
      historyDisabledWithRecords: "Сохранение выключено. Старые записи остаются, пока вы не очистите историю.",
      historyEmpty: "Пока нет сохранённых проверок.",
      historyRefresh: "Обновить", historyClear: "Очистить историю",
      historyClearConfirm: "Удалить все сохранённые записи истории? Это нельзя отменить.",
      historyLoadError: "Не удалось получить доступ к локальной истории.",
      historyAudit: "Проверка каталога", historyComparison: "Сравнение выгрузок", historyTemplate: "Проверка шаблона",
      historyProfileUsed: "Использовался пользовательский профиль",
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
      loadFailed: "Не удалось выполнить проверку.", serverUnavailable: "Локальное приложение не отвечает. Запустите Fluxus Lima снова через батник или терминал, затем перезагрузите страницу.",
      invalidPrice: "Цена указана не числом.",
      ambiguousNumericFormat: "Не удалось однозначно определить десятичный и тысячный разделители.",
      negativePrice: "Цена не может быть отрицательной.",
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
      affected: "Затронуто товаров", expected: "Ожидалось", actual: "Получено",
      helpInvalidPrice: "Укажите числовую цену. Уберите символы валюты и проверьте разделитель дробной части.",
      helpAmbiguousNumericFormat: "Значение вроде 1,234 может быть дробным числом или тысячным разделителем. В дополнительных параметрах профиля явно выберите десятичный и тысячный разделители, затем повторите проверку.",
      helpNegativePrice: "Проверьте цену и исправьте отрицательное значение, если это не предусмотренная скидка или служебное значение.",
      helpInvalidStock: "Укажите количество числом. Проверьте разделитель и посторонние символы.",
      helpNegativeStock: "Проверьте остаток по данным склада и исправьте отрицательное значение.",
      helpFractionalStock: "Уточните, допускает ли ваша система дробные остатки для этого товара.",
      helpEmptySku: "Заполните артикул товара. У каждого товара должен быть свой идентификатор.",
      helpDuplicateSku: "Сравните строки с одинаковым артикулом. Оставьте одну корректную запись или задайте разные артикулы вариантам товара.",
      helpDuplicateBarcode: "Сверьте штрихкоды с упаковкой. Один и тот же штрихкод у разных товаров требует проверки.",
      helpMissingRequired: "Заполните пустую ячейку в указанном столбце.",
      helpMissingRequiredColumn: "Добавьте отсутствующий столбец или поправьте список обязательных полей в профиле.",
      helpInvalidAllowed: "Выберите значение из настроенного справочника. Если значение допустимо, добавьте его в профиль.",
      helpMissingCategory: "Укажите категорию товара. Проверьте также, что выбрана правильная колонка категории.",
      helpMissingCategoryField: "Добавьте обязательный для этой категории столбец или проверьте правило в профиле.",
      helpMissingCategoryValue: "Заполните характеристику, обязательную для этой категории, например материал или цвет.",
      helpInvalidGtin: "Сверьте штрихкод с этикеткой товара или данными поставщика. Не подбирайте контрольную цифру вручную.",
      helpDuplicateHeader: "Переименуйте повторяющийся заголовок так, чтобы у каждого столбца было уникальное название.",
      helpAmbiguousHeader: "Оставьте одно однозначное поле для артикула, цены или другого распознанного атрибута.",
      helpRowMismatch: "Проверьте разделитель CSV и кавычки в строке. В XLSX проверьте лишние или объединённые ячейки.",
      helpMassRemoval: "Проверьте фильтры экспорта и количество товаров. Убедитесь, что удаление действительно планировалось.",
      helpPriceZero: "Убедитесь, что нулевая цена задана намеренно, а не появилась из-за ошибки выгрузки.",
      helpLargePriceDrop: "Проверьте изменение цены, скидки и акции до загрузки новой выгрузки.",
      helpStockZero: "Сверьте нулевой остаток с данными склада и проверьте, не пропал ли склад из выгрузки.",
      helpLargeStockDrop: "Проверьте синхронизацию склада и причину резкого снижения количества.",
      helpBarcodeChanged: "Убедитесь, что новый штрихкод соответствует товару и его упаковке.",
      helpBarcodeRemoved: "Проверьте, не был ли штрихкод случайно очищен в новой выгрузке.",
      helpProductNameCleared: "Восстановите название товара или подтвердите, что его удаление было намеренным.",
      helpPriceColumnRemoved: "Проверьте структуру новой выгрузки и настройку столбца цены.",
      helpStockColumnRemoved: "Проверьте структуру новой выгрузки и настройку столбца остатков.",
      helpMissingWorksheet: "Верните лист из оригинального шаблона и не меняйте его название.",
      helpUnexpectedWorksheet: "Сверьте дополнительные листы с оригинальным шаблоном перед загрузкой.",
      helpWorksheetOrder: "Восстановите порядок листов по оригинальному шаблону.",
      helpTemplateHeader: "Выберите строку, в которой находятся названия столбцов, или проверьте файл шаблона.",
      helpCandidateHeader: "Проверьте заполненный файл и при необходимости укажите строку заголовков в дополнительных настройках.",
      helpHeaderRowChanged: "Верните заголовки на исходную строку или укажите правильную строку в настройках.",
      helpWorksheetColumns: "Сравните столбцы с оригинальным шаблоном и восстановите недостающие или удалённые поля.",
      helpWorksheetColumnOrder: "Верните столбцы в том же порядке, что и в оригинальном шаблоне.",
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
      reportTemplate: "Проверка заполненного шаблона",
      replacementEditorTitle: "Заменить значения по своему словарю",
      replacementEditorHint: "Только точные совпадения. Каждую ячейку можно проверить и отметить отдельно.",
      addReplacementRule: "＋ Добавить замену",
      replacementColumn: "Столбец",
      replacementFrom: "Найти точное значение",
      replacementTo: "Заменить на",
      replacementColumnPlaceholder: "Например: Цвет",
      replacementFromPlaceholder: "Например: Blu",
      replacementToPlaceholder: "Например: Blue",
      replacementIncomplete: "Заполните столбец, исходное и новое значение или удалите пустое правило.",
      replacementType: "Замена по словарю",
      fixesEyebrow: "БЕЗОПАСНЫЕ ИСПРАВЛЕНИЯ", fixesTitle: "Можно аккуратно исправить",
      fixesIntro: "Можно убрать случайные пробелы по краям ячеек или заменить значения по точному словарю. Сначала посмотрите каждое изменение.",
      previewFixes: "Посмотреть варианты", fixesProcessing: "Ищем безопасные исправления…",
      fixPreviewTitle: "Предлагаемые изменения", fixesSummary: "Найдено изменений: {count}",
      selectAllFixes: "Выбрать все", fixesPrivacy: "Значения показаны только для локального просмотра. Исходный файл не изменяется.",
      applyFixes: "Применить выбранное и скачать копию", fixesNone: "Безопасные исправления не нужны",
      fixesNoneHint: "По выбранным правилам безопасных изменений не найдено.", fixesTruncated: "Показаны первые 500 предложений.",
      reviewedTextCells: "Текстовых ячеек проверено: {count}",
      unchangedTextCells: "без изменений: {count}",
      formulaCellsSkipped: "формульных значений оставлено без изменения: {count}",
      oversizedTextCellsSkipped: "слишком длинных значений пропущено: {count}",
      fixesSelectOne: "Отметьте хотя бы одно изменение.", fixesApplying: "Создаём отдельную копию и проверяем её…",
      fixesUnavailable: "Предпросмотр исправлений доступен после обычной проверки одного каталога.",
      fixesEyebrow: "БЕЗОПАСНЫЕ ИСПРАВЛЕНИЯ", fixesTitle: "Можно аккуратно исправить",
      fixesIntro: "Можно убрать случайные пробелы по краям текстовых ячеек. Сначала посмотрите изменения.",
      previewFixes: "Посмотреть варианты", fixesProcessing: "Ищем безопасные исправления…",
      fixPreviewTitle: "Предлагаемые изменения", fixesSummary: "Найдено изменений: {count}",
      selectAllFixes: "Выбрать все", fixesPrivacy: "Значения показаны только для локального просмотра. Исходный файл не изменяется.",
      applyFixes: "Применить выбранное и скачать копию", fixesNone: "Безопасные исправления не нужны",
      fixesNoneHint: "Не нашли лишних пробелов по краям ячеек.", fixesTruncated: "Показаны первые 500 предложений.",
      fixesSelectOne: "Отметьте хотя бы одно изменение.", fixesApplied: "Создана отдельная копия. Проверяем её ещё раз…",
      fixesUnavailable: "Предпросмотр исправлений доступен после обычной проверки одного каталога.",
      importProfile: "Загрузить существующий TOML-профиль",
      profileImported: "Профиль загружен. Проверьте правила и при необходимости измените их.",
      profileReplaceConfirm: "В редакторе уже есть свои настройки. Импорт заменит их. Сводка отличий:\n{changes}\n\nЗаменить текущие настройки выбранным профилем?",
      profileImportCancelled: "Импорт отменён. Текущие настройки сохранены.",
      profileDiffColumns: "Сопоставления столбцов",
      profileDiffRequired: "Обязательные поля",
      profileDiffAllowed: "Справочники допустимых значений",
      profileDiffCategories: "Правила по категориям",
      profileDiffCategoryColumn: "Столбец категории",
      profileDiffGtin: "Проверка контрольной цифры",
      profileDiffDecimal: "Десятичный разделитель",
      profileDiffGroup: "Разделитель тысяч",
      profileDiffPrice: "Порог снижения цены",
      profileDiffStock: "Порог снижения остатка",
      profileDiffSheet: "Лист Excel",
      profileDiffBrand: "Название в отчёте",
      profileDiffAccent: "Цвет отчёта",
      profileDiffEnabled: "включена",
      profileDiffDisabled: "выключена",
      profileDiffUnset: "не задано",
      profileDiffNoChanges: "Отличий в настройках профиля не обнаружено.",
      profileDiffMore: "и ещё разделов: {count}",
      profileColumnSku: "артикул",
      profileColumnBarcode: "штрихкод",
      profileColumnPrice: "цена",
      profileColumnStock: "остаток",
      profileColumnCategory: "категория",
      profileImportFailed: "Не удалось импортировать профиль.",
      profileAdvancedSettings: "Дополнительные параметры профиля",
      decimalSeparatorLabel: "Десятичный разделитель",
      groupSeparatorLabel: "Разделитель тысяч",
      separatorAuto: "Автоматически — неоднозначные значения не угадывать",
      decimalSeparatorComma: "Запятая (,)",
      decimalSeparatorDot: "Точка (.)",
      groupSeparatorNone: "Не использовать",
      groupSeparatorSpace: "Пробел",
      groupSeparatorComma: "Запятая (,)",
      groupSeparatorDot: "Точка (.)",
      groupSeparatorApostrophe: "Апостроф (\u0027)",
      validateGtinLabel: "Проверять контрольную цифру GTIN/EAN",
      sheetNameLabel: "Рабочий лист Excel",
      sheetNamePlaceholder: "Например: Товары",
      priceDropLabel: "Порог снижения цены (%)",
      stockDropLabel: "Порог снижения остатка (%)",
      brandNameLabel: "Название агентства для отчёта",
      brandNamePlaceholder: "Например: Example Agency",
      accentColorLabel: "Цвет отчёта (#RRGGBB)",
      fuzzyConfirmHint: "Есть подсказки по сходству названия — проверьте их перед запуском.",
      fuzzyMatchTitle: "Предложение по сходству названия · уверенность {confidence}%",
      compareMappingTitle: "Сопоставление столбцов в двух файлах",
      compareMappingHint: "Проверьте, где находятся одинаковые поля в старой и новой выгрузке.",
      baselineMappingTitle: "Старая выгрузка",
      candidateMappingTitle: "Новая выгрузка",
      mappingSkuShort: "Артикул",
      mappingBarcodeShort: "Штрихкод",
      mappingPriceShort: "Цена",
      mappingStockShort: "Остаток",
      mappingCategoryShort: "Категория",
      compareInspecting: "Сопоставляем заголовки двух файлов…",
      compareMappingUnavailable: "Не удалось сопоставить столбцы двух файлов. Проверьте файлы и повторите попытку.",
      autoSuggested: "Автоматическое распознавание",
      noSemanticMatch: "Не найдено — выберите вручную",
      visualRulesTitle: "Настроить свои правила",
      visualRulesSubtitle: "Без кода и файлов настроек — только простые поля",
      visualRulesIntro: "Можно оставить всё пустым: Fluxus Lima выполнит базовую проверку автоматически.",
      requiredColumnsLabel: "Какие столбцы всегда должны быть заполнены?",
      requiredColumnsPlaceholder: "Например: Название товара\\nПроизводитель",
      oneColumnPerLine: "Укажите название каждого столбца с новой строки.",
      allowedValuesTitle: "Списки допустимых значений",
      allowedValuesHint: "Например, для цвета, статуса или категории.",
      categoryRulesTitle: "Обязательные поля по категориям",
      categoryRulesHint: "Например, для мебели обязательны материал и цвет.",
      categoryColumnLabel: "В каком столбце указана категория?",
      categoryColumnPlaceholder: "Например: Категория",
      addRule: "＋ Добавить",
      addCategoryRule: "＋ Добавить категорию",
      ruleColumnLabel: "Столбец",
      ruleColumnPlaceholder: "Например: Цвет",
      ruleValuesLabel: "Допустимые значения — по одному на строку",
      ruleValuesPlaceholder: "Белый\\nЧёрный\\nСерый",
      ruleCategoryLabel: "Название категории",
      ruleCategoryPlaceholder: "Например: Мебель",
      ruleFieldsLabel: "Обязательные характеристики — по одной на строку",
      ruleFieldsPlaceholder: "Материал\\nЦвет",
      removeRule: "Удалить",
      downloadProfile: "Скачать профиль для повторного использования",
      profileDownloaded: "Профиль сохранён. Его можно загрузить в дополнительных правилах.",
      profileExportFailed: "Не удалось создать профиль.",
      incompleteRule: "Заполните все поля правила или удалите пустую строку.",
      invalidThreshold: "Порог должен быть числом больше 0 и не больше 100.",
      invalidThreshold: "Порог должен быть числом больше 0 и не больше 100.",
      chooseCategoryColumn: "Выберите или укажите столбец с категорией товара.",
      rulesLocalNote: "Правила применяются только к этой проверке, пока вы не сохраните профиль.",
      visualProfileConflict: "Сначала уберите загруженный TOML-профиль или очистите визуальные правила — смешивать два набора настроек нельзя.",
      profileEmpty: "Добавьте хотя бы одно правило перед скачиванием профиля.",
      mappingTitle: "Распознавание столбцов",
      mappingSummary: "Проверьте, правильно ли Fluxus Lima сопоставил названия столбцов. При необходимости выберите нужное поле вручную.",
      mappingSku: "Артикул товара", mappingBarcode: "Штрихкод", mappingPrice: "Цена",
      mappingStock: "Остаток", mappingCategory: "Категория",
      autoDetect: "Автоматически", notSelected: "Не найдено — выберите вручную",
      columnsFound: "Найдено столбцов: {count}. В сопоставлении показываются только заголовки, не значения товаров.",
      mappingScanning: "Изучаем названия столбцов…", mappingHeaderRows: "Строк с данными: {count}"
    },
    en: {
      localStatus: "Files stay on this computer", workspace: "WORKSPACE",
      mainNavigation: "Main navigation", languageSelection: "Language selection",
      skipToContent: "Skip to main content",
      presetTitle: "Catalog presets",
      presetHint: "Examples for single-header catalogs. Check the field names before running.",
      qualityAudit: "Catalog quality",
      qualityCompare: "New export quality",
      qualityHint: "{clean} of {rows} rows have no findings under the selected rules.",
      qualityDisclaimer: " Changes between files are assessed separately.",
      qualityEmpty: "No product rows. Score unavailable.",
      qualityStructure: "Check headers and rules before scoring the catalog.",
      nameSpaces: "Normalize repeated and non-breaking spaces in product names",
      nameSpacesKind: "Name spacing",
      demoLabel: "Run demo",
      demoHint: "8 products · No files needed",
      demoNotice: "Sample data only. Your files were not used.",
      compareOwn: "Compare my files",
      estimate: "Estimate revenue difference and include totals in Excel",
      estimateHint: "Use RUB prices in both files and whole units in the newer one. Excel will include all four scenarios.",
      impactTitle: "Revenue difference from price cuts",
      impactMethod: "Each price reduction × current stock × share sold. Price increases are excluded.",
      impactHint: "Both prices assume the same sales volume. Actual demand and costs are unknown.",
      impactShare: "Share of stock sold",
      impactMissing: "Check price columns in both files and stock in the newer one. Use distinct columns for ID, price and stock.",
      impactEmpty: "No unique product matches with usable prices and stock. Check both exports.",
      impactCoverage: "Matched IDs — {matched}. Eligible — {eligible}. Price cuts with stock — {reductions}.",
      impactSkipped: " Rows with missing, negative or unsupported values were skipped. Review number formats.",
      impactNone: "Estimate unavailable",
      impactAmount: "RUB {amount} less",
      impactZero: "RUB 0",
      firstRunSummary: "How to get started",
      firstRunStepOne: "Choose a workflow",
      firstRunStepOneHint: "For one table, start with “Check a catalog”.",
      firstRunStepTwo: "Add your files",
      firstRunStepTwoHint: "Comparison needs an older and a newer export; template check needs the original blank and completed workbooks.",
      firstRunStepThree: "Run the check",
      firstRunStepThreeHint: "Start without custom rules. You can configure them later.",
      firstRunPrivacy: "CSV and XLSX files up to 25 MB are supported. Original files are never overwritten.",
      reloadPage: "Reload page",
      navAudit: "Check a catalog", navCompare: "Compare exports", navTemplate: "Check a template",
      privateTitle: "Your data stays private", privateText: "Temporary copies are removed after checks. Originals stay intact.",
      breadcrumbHome: "Home", breadcrumbTask: "Catalog workspace", connected: "On this computer",
      eyebrow: "FLUXUS LIMA  /  DATA QUALITY", headline: "Catalog checks",
      introCopy: "Check prices, stock and product IDs before uploading. Compare two exports to see the impact of price cuts.",
      chooseTask: "Choose a task", chooseTaskHint: "Use comparison to estimate revenue changes.", stepOne: "STEP 1 OF 2",
      auditCopy: "Find empty fields, duplicates, and invalid values.",
      compareCopy: "Review price and stock changes and estimate the revenue difference.",
      templateCopy: "Compare a completed Excel file with its original template.",
      addFiles: "Add your files", addFilesHint: "CSV and XLSX are supported. Original files are never modified.",
      dropFile: "Drop a file here", orBrowse: "or click to choose a file from your computer",
      fileTypes: "CSV or Excel · up to 25 MB", oldFile: "Older export", oldFileHint: "The file to compare from",
      newFile: "New export", newFileHint: "The file to check", originalTemplate: "Original template",
      originalTemplateHint: "Blank XLSX downloaded from the seller account",
      filledTemplate: "Completed file", filledTemplateHint: "The file prepared for upload",
      xlsxOnly: "XLSX only · up to 25 MB", alsoAudit: "Also check product data",
      sheetName: "Worksheet (optional)", headerRow: "Header row (optional)",
      advanced: "Existing TOML profile", optional: "optional",
      profileHint: "Upload a TOML profile if you already have custom column mappings, dictionaries, and category rules. This is not required for a basic check.",
      chooseProfile: "Choose a .toml profile", localOnly: "Processing runs on this computer",
      runCheck: "Start checking", processing: "Checking your file…",
      processingHint: "Keep this tab open. Files are processed locally.",
      excelLabel: "Download Excel (RU)", excelBusy: "Rechecking the original files on this computer…",
      excelError: "Excel export failed. Check file access and run the check again.",
      reviewErrors: "Resolve errors and check again before uploading. Use the workbook for row references and next steps.",
      reviewWarnings: "Review warnings against the source data before uploading.",
      reviewChanges: "Review changed products on the Изменения sheet. No findings under enabled rules.",
      reviewClear: "No findings under enabled rules. Marketplace acceptance is not guaranteed.",
      resultLabel: "RESULT", reportTitle: "Check report", downloadReport: "Download report",
      findings: "Items to review", findingsHint: "Here are the findings from this check.",
      allGood: "No issues found", allGoodHint: "The file looks good based on the enabled checks.",
      reportPrivacy: "The report does not include product SKUs or cell values.",
      historyTitle: "Check history",
      historyHint: "Only dates and numeric summaries are saved. Files, filenames, SKUs, and cell values are never stored.",
      historyEnable: "Save check history on this computer",
      historyEnabledStatus: "History is on. New summaries will be saved locally.",
      historyDisabledStatus: "History is off. New checks are not saved.",
      historyDisabledWithRecords: "Saving is off. Existing entries remain until you clear the history.",
      historyEmpty: "No saved checks yet.",
      historyRefresh: "Refresh", historyClear: "Clear history",
      historyClearConfirm: "Delete all saved history entries? This cannot be undone.",
      historyLoadError: "Could not access local history.",
      historyAudit: "Catalog check", historyComparison: "Export comparison", historyTemplate: "Template check",
      historyProfileUsed: "Custom profile used",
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
      serverUnavailable: "The local app is not responding. Restart Fluxus Lima from its launcher or terminal, then reload this page.",
      invalidPrice: "Price is not a valid number.",
      ambiguousNumericFormat: "The decimal and thousands separators are ambiguous.",
      negativePrice: "Price cannot be negative.",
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
      affected: "Affected products", expected: "Expected", actual: "Actual",
      helpInvalidPrice: "Enter a numeric price. Remove currency symbols and check the decimal separator.",
      helpAmbiguousNumericFormat: "A value such as 1,234 can mean a decimal or a thousands group. Set the decimal and thousands separators in the profile settings, then run the check again.",
      helpNegativePrice: "Verify the price and correct negative values unless they are an intentional business value.",
      helpInvalidStock: "Enter stock as a number. Check the decimal separator and remove unrelated characters.",
      helpNegativeStock: "Check the warehouse data and correct the negative stock value.",
      helpFractionalStock: "Confirm whether your workflow allows fractional stock quantities for this product.",
      helpEmptySku: "Enter a product SKU. Each product needs its own identifier.",
      helpDuplicateSku: "Compare rows with the same SKU. Keep one correct row or assign distinct identifiers to product variants.",
      helpDuplicateBarcode: "Check the barcode against the product packaging. A barcode shared by different products needs review.",
      helpMissingRequired: "Fill in the empty cell in the column shown.",
      helpMissingRequiredColumn: "Add the missing column or update the required-field list in your profile.",
      helpInvalidAllowed: "Choose a value from the configured dictionary. If the value is valid, add it to your profile.",
      helpMissingCategory: "Choose the product category and confirm that the correct category column is mapped.",
      helpMissingCategoryField: "Add the column required by this category or review the rule in your profile.",
      helpMissingCategoryValue: "Fill in the attribute required for this category, such as material or color.",
      helpInvalidGtin: "Verify the barcode against the product label or supplier data. Do not guess the check digit.",
      helpDuplicateHeader: "Rename the repeated heading so every column has a unique name.",
      helpAmbiguousHeader: "Keep one unambiguous field for SKU, price, or another recognized attribute.",
      helpRowMismatch: "Check the CSV delimiter and quotes in this row. In XLSX, inspect extra or merged cells.",
      helpMassRemoval: "Check export filters and product counts. Confirm that the removal was intentional.",
      helpPriceZero: "Confirm that the zero price is intentional and was not caused by an export issue.",
      helpLargePriceDrop: "Review the price change, discounts, and promotions before uploading the new export.",
      helpStockZero: "Compare the zero stock with warehouse data and check whether a warehouse was omitted.",
      helpLargeStockDrop: "Check warehouse synchronization and the reason for the large quantity decrease.",
      helpBarcodeChanged: "Confirm that the new barcode belongs to this product and its packaging.",
      helpBarcodeRemoved: "Check whether the barcode was accidentally cleared in the new export.",
      helpProductNameCleared: "Restore the product name or confirm that clearing it was intentional.",
      helpPriceColumnRemoved: "Check the new export structure and the configured price-column mapping.",
      helpStockColumnRemoved: "Check the new export structure and the configured stock-column mapping.",
      helpMissingWorksheet: "Restore the worksheet from the original template and keep its expected name.",
      helpUnexpectedWorksheet: "Compare extra worksheets with the original template before uploading.",
      helpWorksheetOrder: "Restore the worksheet order from the original template.",
      helpTemplateHeader: "Choose the row containing column names or check the original template file.",
      helpCandidateHeader: "Check the completed file and set the header row in advanced settings if needed.",
      helpHeaderRowChanged: "Move the headers back to the original row or select the correct row in settings.",
      helpWorksheetColumns: "Compare the columns with the original template and restore missing or removed fields.",
      helpWorksheetColumnOrder: "Restore the column order from the original template.",
      emptyHeaderName: "A column has no name.",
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
      reportCompare: "Catalog comparison", reportTemplate: "Template preflight",
      replacementEditorTitle: "Replace values using your own dictionary",
      replacementEditorHint: "Exact matches only. Review and select each affected cell individually.",
      addReplacementRule: "＋ Add replacement",
      replacementColumn: "Column",
      replacementFrom: "Exact value to find",
      replacementTo: "Replace with",
      replacementColumnPlaceholder: "For example: Color",
      replacementFromPlaceholder: "For example: Blu",
      replacementToPlaceholder: "For example: Blue",
      replacementIncomplete: "Complete the column, source, and new value, or remove the empty rule.",
      replacementType: "Dictionary replacement",
      fixesEyebrow: "SAFE CORRECTIONS", fixesTitle: "Some items can be cleaned up",
      fixesIntro: "Fluxus Lima can trim accidental spaces or replace exact values from your dictionary. Review every proposed change first.",
      previewFixes: "Preview suggestions", fixesProcessing: "Looking for safe corrections…",
      fixPreviewTitle: "Proposed changes", fixesSummary: "Changes found: {count}",
      selectAllFixes: "Select all", fixesPrivacy: "Values are shown only for local review. The source file is not modified.",
      applyFixes: "Apply selected changes and download a copy", fixesNone: "No safe corrections needed",
      fixesNoneHint: "No safe changes were found for the selected rules.", fixesTruncated: "Showing the first 500 suggestions.",
      reviewedTextCells: "Text cells reviewed: {count}",
      unchangedTextCells: "unchanged: {count}",
      formulaCellsSkipped: "formula-like values left unchanged: {count}",
      oversizedTextCellsSkipped: "oversized values skipped: {count}",
      fixesSelectOne: "Select at least one change.", fixesApplying: "Creating a separate copy and checking it again…",
      fixesUnavailable: "Fix previews are available after checking a single catalog.",
      fixesEyebrow: "SAFE CORRECTIONS", fixesTitle: "Some items can be cleaned up",
      fixesIntro: "Fluxus Lima can remove accidental spaces around text-cell values. Review every proposed change first.",
      previewFixes: "Preview suggestions", fixesProcessing: "Looking for safe corrections…",
      fixPreviewTitle: "Proposed changes", fixesSummary: "Changes found: {count}",
      selectAllFixes: "Select all", fixesPrivacy: "Values are shown only for local review. The source file is not modified.",
      applyFixes: "Apply selected changes and download a copy", fixesNone: "No safe corrections needed",
      fixesNoneHint: "No extra spaces around cell values were found.", fixesTruncated: "Showing the first 500 suggestions.",
      fixesSelectOne: "Select at least one change.", fixesApplied: "A separate copy was created. Checking it again…",
      fixesUnavailable: "Fix previews are available after checking a single catalog.",
      importProfile: "Import an existing TOML profile",
      profileImported: "Profile imported. Review the rules and edit them if needed.",
      profileReplaceConfirm: "Your editor already has custom settings. Importing will replace them. Change summary:\n{changes}\n\nReplace your current settings with this profile?",
      profileImportCancelled: "Import cancelled. Your current settings were kept.",
      profileDiffColumns: "Column mappings",
      profileDiffRequired: "Required columns",
      profileDiffAllowed: "Allowed-value dictionaries",
      profileDiffCategories: "Category rules",
      profileDiffCategoryColumn: "Category column",
      profileDiffGtin: "GTIN/EAN check digits",
      profileDiffDecimal: "Decimal separator",
      profileDiffGroup: "Thousands separator",
      profileDiffPrice: "Price-drop threshold",
      profileDiffStock: "Stock-drop threshold",
      profileDiffSheet: "Excel worksheet",
      profileDiffBrand: "Report name",
      profileDiffAccent: "Report color",
      profileDiffEnabled: "enabled",
      profileDiffDisabled: "disabled",
      profileDiffUnset: "not set",
      profileDiffNoChanges: "No profile setting differences were found.",
      profileDiffMore: "and {count} more sections",
      profileColumnSku: "SKU",
      profileColumnBarcode: "barcode",
      profileColumnPrice: "price",
      profileColumnStock: "stock",
      profileColumnCategory: "category",
      profileImportFailed: "The profile could not be imported.",
      profileAdvancedSettings: "Additional profile settings",
      decimalSeparatorLabel: "Decimal separator",
      groupSeparatorLabel: "Thousands separator",
      separatorAuto: "Automatic — ambiguous values are not guessed",
      decimalSeparatorComma: "Comma (,)",
      decimalSeparatorDot: "Period (.)",
      groupSeparatorNone: "Do not use",
      groupSeparatorSpace: "Space",
      groupSeparatorComma: "Comma (,)",
      groupSeparatorDot: "Period (.)",
      groupSeparatorApostrophe: "Apostrophe (\u0027)",
      validateGtinLabel: "Validate GTIN/EAN check digits",
      sheetNameLabel: "Excel worksheet",
      sheetNamePlaceholder: "For example: Products",
      priceDropLabel: "Price-drop alert threshold (%)",
      stockDropLabel: "Stock-drop alert threshold (%)",
      brandNameLabel: "Agency name shown in reports",
      brandNamePlaceholder: "For example: Example Agency",
      accentColorLabel: "Report accent color (#RRGGBB)",
      fuzzyConfirmHint: "Some fields were suggested by name similarity — review them before running.",
      fuzzyMatchTitle: "Suggested by name similarity · {confidence}% confidence",
      compareMappingTitle: "Map columns across both files",
      compareMappingHint: "Confirm where the same fields are located in the old and new exports.",
      baselineMappingTitle: "Older export",
      candidateMappingTitle: "Newer export",
      mappingSkuShort: "Product SKU",
      mappingBarcodeShort: "Barcode",
      mappingPriceShort: "Price",
      mappingStockShort: "Stock",
      mappingCategoryShort: "Category",
      compareInspecting: "Comparing column headings in both files…",
      compareMappingUnavailable: "Could not map columns in both files. Check the files and try again.",
      autoSuggested: "Automatic detection",
      noSemanticMatch: "Not detected — choose manually",
      visualRulesTitle: "Set up your own checks",
      visualRulesSubtitle: "No code or configuration files — just simple fields",
      visualRulesIntro: "You can leave everything empty. Fluxus Lima will run its standard checks automatically.",
      requiredColumnsLabel: "Which columns must always contain a value?",
      requiredColumnsPlaceholder: "For example: Product name\\nManufacturer",
      oneColumnPerLine: "Enter one column name per line.",
      allowedValuesTitle: "Allowed-value lists",
      allowedValuesHint: "For example, for color, status, or category.",
      categoryRulesTitle: "Required fields by category",
      categoryRulesHint: "For example, furniture may require material and color.",
      categoryColumnLabel: "Which column contains the product category?",
      categoryColumnPlaceholder: "For example: Category",
      addRule: "＋ Add",
      addCategoryRule: "＋ Add category",
      ruleColumnLabel: "Column",
      ruleColumnPlaceholder: "For example: Color",
      ruleValuesLabel: "Allowed values — one per line",
      ruleValuesPlaceholder: "White\\nBlack\\nGrey",
      ruleCategoryLabel: "Category name",
      ruleCategoryPlaceholder: "For example: Furniture",
      ruleFieldsLabel: "Required attributes — one per line",
      ruleFieldsPlaceholder: "Material\\nColor",
      removeRule: "Remove",
      downloadProfile: "Download profile for reuse",
      profileDownloaded: "Profile saved. Upload it later in additional rules.",
      profileExportFailed: "The profile could not be created.",
      incompleteRule: "Complete every field in the rule or remove the empty row.",
      invalidThreshold: "The threshold must be a number greater than 0 and no more than 100.",
      invalidThreshold: "The threshold must be a number greater than 0 and no more than 100.",
      chooseCategoryColumn: "Choose or enter the column that contains product categories.",
      rulesLocalNote: "Rules apply to this check unless you save the profile.",
      visualProfileConflict: "Remove the uploaded TOML profile or clear the visual rules first. The two settings sources cannot be combined.",
      profileEmpty: "Add at least one rule before downloading a profile.",
      mappingTitle: "Column mapping",
      mappingSummary: "Check whether Fluxus Lima matched the column names correctly. Choose a field manually when needed.",
      mappingSku: "Product SKU", mappingBarcode: "Barcode", mappingPrice: "Price",
      mappingStock: "Stock", mappingCategory: "Category",
      autoDetect: "Automatic", notSelected: "Not detected — choose manually",
      columnsFound: "Columns found: {count}. Only column headings are shown; product values are not displayed.",
      mappingScanning: "Inspecting column names…", mappingHeaderRows: "Data rows: {count}"
    }
  };

  const issueTranslations = {
    empty_sku: "emptySku", duplicate_sku: "duplicateSku", duplicate_barcode: "duplicateBarcode",
    invalid_price: "invalidPrice", ambiguous_numeric_format: "ambiguousNumericFormat",
    negative_price: "negativePrice", invalid_stock: "invalidStock",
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

  const issueGuidance = {
    invalid_price: "helpInvalidPrice", ambiguous_numeric_format: "helpAmbiguousNumericFormat",
    negative_price: "helpNegativePrice",
    invalid_stock: "helpInvalidStock", negative_stock: "helpNegativeStock",
    fractional_stock: "helpFractionalStock", empty_sku: "helpEmptySku",
    duplicate_sku: "helpDuplicateSku", duplicate_barcode: "helpDuplicateBarcode",
    missing_required_value: "helpMissingRequired", missing_required_column: "helpMissingRequiredColumn",
    invalid_allowed_value: "helpInvalidAllowed", missing_category_value: "helpMissingCategory",
    missing_category_required_column: "helpMissingCategoryField",
    missing_category_required_value: "helpMissingCategoryValue",
    invalid_gtin_checksum: "helpInvalidGtin", duplicate_header: "helpDuplicateHeader",
    ambiguous_semantic_header: "helpAmbiguousHeader", row_column_count_mismatch: "helpRowMismatch",
    mass_product_removal: "helpMassRemoval", price_became_zero: "helpPriceZero",
    large_price_drop: "helpLargePriceDrop", stock_zeroed: "helpStockZero",
    large_stock_drop: "helpLargeStockDrop", barcode_changed: "helpBarcodeChanged",
    barcode_removed: "helpBarcodeRemoved", product_name_cleared: "helpProductNameCleared",
    price_column_removed: "helpPriceColumnRemoved", stock_column_removed: "helpStockColumnRemoved",
    missing_worksheet: "helpMissingWorksheet", unexpected_worksheet: "helpUnexpectedWorksheet",
    worksheet_order_changed: "helpWorksheetOrder", template_header_not_detected: "helpTemplateHeader",
    candidate_header_not_detected: "helpCandidateHeader", header_row_changed: "helpHeaderRowChanged",
    worksheet_columns_changed: "helpWorksheetColumns", worksheet_column_order_changed: "helpWorksheetColumnOrder"
  };


  function t(key) { return messages[language][key] || key; }

  async function historyRequest(route, options = {}) {
    const response = await fetch(route, {
      ...options,
      headers: { "X-Fluxus-Token": token, ...(options.headers || {}) }
    });
    let payload;
    try { payload = await response.json(); }
    catch (_error) { throw new Error(t("historyLoadError")); }
    if (!response.ok || !payload.ok) throw new Error(payload.error || t("historyLoadError"));
    return payload.result;
  }

  function renderHistory() {
    const list = document.getElementById("history-list");
    const clearButton = document.getElementById("history-clear");
    if (!list || !clearButton) return;
    list.replaceChildren();
    clearButton.disabled = historyRecordCount === 0;
    if (!historyEnabled || latestHistoryRecords.length === 0) {
      const note = document.createElement("p");
      note.className = "history-empty";
      note.textContent = !historyEnabled && historyRecordCount > 0
        ? t("historyDisabledWithRecords") : t("historyEmpty");
      list.append(note);
      return;
    }
    const summaryLabels = {
      errors: "errors", warnings: "warnings", rows_checked: "checkedRows",
      added: "added", removed: "removed", updated: "updated", unchanged: "unchanged",
      before_rows: "beforeRows", after_rows: "afterRows"
    };
    latestHistoryRecords.forEach((record) => {
      const item = document.createElement("article");
      item.className = "history-item";
      const heading = document.createElement("div");
      heading.className = "history-item-heading";
      const modeLabel = document.createElement("strong");
      modeLabel.textContent = t(
        record.mode === "comparison" ? "historyComparison"
          : record.mode === "template" ? "historyTemplate" : "historyAudit"
      );
      const date = document.createElement("time");
      date.className = "history-date";
      const parsedDate = new Date(record.created_at);
      date.dateTime = Number.isNaN(parsedDate.getTime()) ? "" : parsedDate.toISOString();
      date.textContent = Number.isNaN(parsedDate.getTime()) ? record.created_at
        : parsedDate.toLocaleString(language === "ru" ? "ru-RU" : "en-US", {dateStyle:"medium",timeStyle:"short"});
      heading.append(modeLabel, date);
      const metadata = document.createElement("div");
      metadata.className = "history-meta";
      const summary = record.summary || {};
      Object.entries(summaryLabels).forEach(([key, label]) => {
        if (typeof summary[key] !== "number" || !Number.isFinite(summary[key])) return;
        const value = document.createElement("span");
        value.textContent = t(label) + ": " + String(summary[key]);
        metadata.append(value);
      });
      if (Array.isArray(record.file_types) && record.file_types.length) {
        const formats = document.createElement("span");
        formats.textContent = record.file_types.map(value=>value.replace(".", "").toUpperCase()).join(" · ");
        metadata.append(formats);
      }
      if (record.profile_used) {
        const profile = document.createElement("span");
        profile.textContent = t("historyProfileUsed");
        metadata.append(profile);
      }
      item.append(heading, metadata);
      list.append(item);
    });
  }

  async function refreshHistory() {
    const status = document.getElementById("history-status");
    try {
      const payload = await historyRequest("/api/history");
      historyEnabled = Boolean(payload.enabled);
      historyRecordCount = Number(payload.records_count) || 0;
      latestHistoryRecords = Array.isArray(payload.records) ? payload.records : [];
      document.getElementById("history-enabled").checked = historyEnabled;
      status.textContent = historyEnabled ? t("historyEnabledStatus")
        : historyRecordCount > 0 ? t("historyDisabledWithRecords") : t("historyDisabledStatus");
      renderHistory();
    } catch (_error) { status.textContent = t("historyLoadError"); }
  }

  async function setHistoryEnabled(event) {
    const checkbox = event.currentTarget;
    checkbox.disabled = true;
    const data = new FormData();
    data.append("enabled", String(checkbox.checked));
    try {
      await historyRequest("/api/history/settings", {method:"POST",body:data});
      await refreshHistory();
    } catch (_error) {
      checkbox.checked = historyEnabled;
      document.getElementById("history-status").textContent = t("historyLoadError");
    } finally { checkbox.disabled = false; }
  }

  async function clearHistory() {
    if (historyRecordCount === 0 || !window.confirm(t("historyClearConfirm"))) return;
    const data = new FormData();
    data.append("clear_history", "true");
    try {
      await historyRequest("/api/history/clear", {method:"POST",body:data});
      await refreshHistory();
    } catch (_error) { document.getElementById("history-status").textContent = t("historyLoadError"); }
  }

  function setTranslatedContent(element, value) {
    const parts = value.split("<br>");
    if (parts.length === 1) {
      element.textContent = value;
      return;
    }
    const nodes = [];
    parts.forEach((part, index) => {
      if (index > 0) nodes.push(document.createElement("br"));
      nodes.push(document.createTextNode(part));
    });
    element.replaceChildren(...nodes);
  }

  function setLanguage(next) {
    language = next;
    document.documentElement.lang = next;
    document.querySelectorAll("[data-i18n]").forEach((element) => {
      const key = element.dataset.i18n;
      const value = t(key);
      setTranslatedContent(element, value);
    });
    document.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
      element.setAttribute("aria-label", t(element.dataset.i18nAriaLabel));
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
      element.placeholder = t(element.dataset.i18nPlaceholder);
    });
    languageButtons.forEach((button) => {
      const selected = button.dataset.language === language;
      button.classList.toggle("selected", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
    const pendingFixPreview = latestFixPreview;
    const pendingSelection = new Set(
      [...document.querySelectorAll(".fix-choice:checked")].map((choice) => choice.value)
    );
    if (latestReport && !resultSection.classList.contains("hidden")) {
      renderReport(latestReport, false);
    }
    if (latestColumnInspection) renderColumnMappings(latestColumnInspection);
    if (latestCompareInspection) renderCompareMappings(latestCompareInspection);
    if (pendingFixPreview && !resultSection.classList.contains("hidden")) {
      renderFixPreview(pendingFixPreview, pendingSelection);
    }
    renderHistory();
    const historyStatus = document.getElementById("history-status");
    if (historyStatus) historyStatus.textContent = historyEnabled
      ? t("historyEnabledStatus")
      : historyRecordCount > 0 ? t("historyDisabledWithRecords") : t("historyDisabledStatus");
  }

  function clearResults() {
    reportGeneration += 1;
    excelRequest = null;
    latestReport = null;
    document.getElementById("impact-total").textContent = "";
    resultSection.classList.add("hidden");
    document.getElementById("fixes-section").classList.add("hidden");
  }

  function setMode(next) {
    clearResults();
    mode = next;
    document.getElementById("starter-profiles").classList.toggle("hidden", mode === "template");
    if (mode !== "audit" && !categoryColumnManuallySet) {
      document.getElementById("builder-category-column").value = "";
    } else if (mode === "audit" && !categoryColumnManuallySet) {
      document.getElementById("builder-category-column").value =
        selectedColumnMappings.category || "";
    }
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
    clearError();
    document.getElementById("mapping-panel").classList.toggle(
      "hidden",
      mode !== "audit" || !latestColumnInspection
    );
    document.getElementById("compare-mapping-panel").classList.toggle(
      "hidden",
      mode !== "compare" || !latestCompareInspection
    );
    if (mode === "compare") inspectCompareColumns();
  }

  const mappingFields = [
    ["sku", "mappingSku"],
    ["barcode", "mappingBarcode"],
    ["price", "mappingPrice"],
    ["stock", "mappingStock"],
    ["category", "mappingCategory"]
  ];


  function addBuilderField(labelKey, placeholderKey, type, className) {
    const label = document.createElement("label");
    label.className = "builder-rule-field";
    const caption = document.createElement("span");
    caption.dataset.i18n = labelKey;
    caption.textContent = t(labelKey);
    const input = document.createElement(type);
    input.className = className;
    input.dataset.i18nPlaceholder = placeholderKey;
    input.placeholder = t(placeholderKey);
    label.append(caption, input);
    return { label, input };
  }

  function addAllowedRuleRow(initial = {}) {
    const row = document.createElement("div");
    row.className = "builder-rule-row allowed-rule-row";
    const column = addBuilderField(
      "ruleColumnLabel", "ruleColumnPlaceholder", "input", "builder-rule-column"
    );
    const values = addBuilderField(
      "ruleValuesLabel", "ruleValuesPlaceholder", "textarea", "builder-rule-values"
    );
    column.input.value = initial.column || "";
    values.input.value = (initial.values || []).join("\n");
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-rule-button";
    remove.dataset.i18n = "removeRule";
    remove.textContent = t("removeRule");
    remove.addEventListener("click", () => row.remove());
    row.append(column.label, values.label, remove);
    document.getElementById("allowed-rules-list").append(row);
  }

  function addCategoryRuleRow(initial = {}) {
    const row = document.createElement("div");
    row.className = "builder-rule-row category-rule category-rule-row";
    const category = addBuilderField(
      "ruleCategoryLabel", "ruleCategoryPlaceholder", "input", "builder-rule-category"
    );
    const fields = addBuilderField(
      "ruleFieldsLabel", "ruleFieldsPlaceholder", "textarea", "builder-rule-fields"
    );
    category.input.value = initial.category || "";
    fields.input.value = (initial.required_fields || []).join("\n");
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-rule-button";
    remove.dataset.i18n = "removeRule";
    remove.textContent = t("removeRule");
    remove.addEventListener("click", () => row.remove());
    row.append(category.label, fields.label, remove);
    document.getElementById("category-rules-list").append(row);
  }

  function splitBuilderLines(value) {
    return value.split(/\r?\n/).map((item) => item.trim()).filter(Boolean);
  }

  function collectVisualSettings() {
    const columns = { ...importedProfileColumns };
    if (mode === "audit") {
      ["sku", "barcode", "price", "stock"].forEach((kind) => {
        const selected = document.querySelector('select[name="' + kind + '_column"]')?.value
          || selectedColumnMappings[kind]
          || "";
        if (selected.trim()) columns[kind] = selected.trim();
      });
    }

    const requiredColumns = splitBuilderLines(
      document.getElementById("builder-required-columns").value
    );
    const allowedValues = [];
    document.querySelectorAll(".allowed-rule-row").forEach((row) => {
      const column = row.querySelector(".builder-rule-column").value.trim();
      const values = splitBuilderLines(row.querySelector(".builder-rule-values").value);
      if (!column && values.length === 0) return;
      if (!column || values.length === 0) throw new Error(t("incompleteRule"));
      allowedValues.push({ column, values });
    });

    const categoryRules = [];
    document.querySelectorAll(".category-rule-row").forEach((row) => {
      const category = row.querySelector(".builder-rule-category").value.trim();
      const fields = splitBuilderLines(row.querySelector(".builder-rule-fields").value);
      if (!category && fields.length === 0) return;
      if (!category || fields.length === 0) throw new Error(t("incompleteRule"));
      categoryRules.push({ category, required_fields: fields });
    });

    const categoryColumn = document.getElementById("builder-category-column").value.trim()
      || (mode === "audit"
        ? (document.querySelector('select[name="category_column"]')?.value
          || selectedColumnMappings.category
          || "")
        : "");
    if (categoryRules.length && !categoryColumn) throw new Error(t("chooseCategoryColumn"));

    return {
      columns,
      required_columns: requiredColumns,
      allowed_values: allowedValues,
      category_column: categoryRules.length ? categoryColumn : "",
      category_rules: categoryRules,
      validate_gtin: document.getElementById("builder-validate-gtin").checked,
      price_drop_threshold: optionalNumber("builder-price-threshold"),
      stock_drop_threshold: optionalNumber("builder-stock-threshold"),
      sheet_name: document.getElementById("builder-sheet-name").value.trim(),
      brand_name: document.getElementById("builder-brand-name").value.trim(),
      accent_color: document.getElementById("builder-accent-color").value.trim(),
      decimal_separator: document.getElementById("builder-decimal-separator").value,
      group_separator: document.getElementById("builder-group-separator").value
    };
  }

  function optionalNumber(id) {
    const raw = document.getElementById(id).value.trim();
    if (!raw) return null;
    const value = Number(raw);
    if (!Number.isFinite(value) || value <= 0 || value > 100) {
      throw new Error(t("invalidThreshold"));
    }
    return value;
  }

  function hasVisualCustomRules(settings) {
    return settings.required_columns.length > 0
      || settings.allowed_values.length > 0
      || settings.category_rules.length > 0
      || settings.validate_gtin
      || settings.price_drop_threshold !== null
      || settings.stock_drop_threshold !== null
      || (settings.decimal_separator || "auto") !== "auto"
      || (settings.group_separator || "auto") !== "auto"
      || Boolean(settings.sheet_name || settings.brand_name || settings.accent_color);
  }

  function profileDiffNames(items) {
    const visible = items.slice(0, 3).join(", ");
    return items.length > 3 ? `${visible} +${items.length - 3}` : visible;
  }

  function profileDiffValue(value) {
    if (value == null || String(value).trim() === "") return t("profileDiffUnset");
    const text = String(value).replace(/\s+/g, " ").trim();
    return `«${text.slice(0, 48)}${text.length > 48 ? "…" : ""}»`;
  }

  function profileDiffChangedKeys(before, after, normalize = (value) => value) {
    const oldValues = before || {};
    const newValues = after || {};
    return [...new Set([...Object.keys(oldValues), ...Object.keys(newValues)])]
      .filter((key) => JSON.stringify(normalize(oldValues[key])) !== JSON.stringify(normalize(newValues[key])));
  }

  function profileDiffSetDelta(before, after) {
    const oldValues = new Set((before || []).map((value) => String(value)));
    const newValues = new Set((after || []).map((value) => String(value)));
    const added = [...newValues].filter((value) => !oldValues.has(value));
    const removed = [...oldValues].filter((value) => !newValues.has(value));
    const parts = [];
    if (added.length) parts.push(`+ ${profileDiffNames(added)}`);
    if (removed.length) parts.push(`− ${profileDiffNames(removed)}`);
    return parts.join("; ");
  }

  function profileDiffRows(rows, key, values) {
    return Object.fromEntries((Array.isArray(rows) ? rows : []).map((row) => [
      row[key],
      values(row)
    ]));
  }

  function describeProfileChanges(current, incoming) {
    const changes = [];
    const beforeColumns = current.columns || {};
    const afterColumns = incoming.columns || {};
    const columnLabels = {
      sku: t("profileColumnSku"),
      barcode: t("profileColumnBarcode"),
      price: t("profileColumnPrice"),
      stock: t("profileColumnStock"),
      category: t("profileColumnCategory")
    };
    const changedColumns = profileDiffChangedKeys(beforeColumns, afterColumns);
    if (changedColumns.length) {
      const details = changedColumns.slice(0, 3).map((key) =>
        `${columnLabels[key] || key}: ${profileDiffValue(beforeColumns[key])} → ${profileDiffValue(afterColumns[key])}`
      );
      if (changedColumns.length > 3) details.push(`+${changedColumns.length - 3}`);
      changes.push(`${t("profileDiffColumns")}: ${details.join("; ")}`);
    }

    const requiredDelta = profileDiffSetDelta(current.required_columns, incoming.required_columns);
    if (requiredDelta) changes.push(`${t("profileDiffRequired")}: ${requiredDelta}`);

    const beforeAllowed = profileDiffRows(current.allowed_values, "column", (row) =>
      (row.values || []).map(String).sort()
    );
    const afterAllowed = profileDiffRows(incoming.allowed_values, "column", (row) =>
      (row.values || []).map(String).sort()
    );
    const changedAllowed = profileDiffChangedKeys(beforeAllowed, afterAllowed);
    if (changedAllowed.length) {
      changes.push(`${t("profileDiffAllowed")}: ${profileDiffNames(changedAllowed)}`);
    }

    const beforeCategories = profileDiffRows(current.category_rules, "category", (row) =>
      (row.required_fields || []).map(String).sort()
    );
    const afterCategories = profileDiffRows(incoming.category_rules, "category", (row) =>
      (row.required_fields || []).map(String).sort()
    );
    const changedCategories = profileDiffChangedKeys(beforeCategories, afterCategories);
    if (changedCategories.length) {
      changes.push(`${t("profileDiffCategories")}: ${profileDiffNames(changedCategories)}`);
    }

    if ((current.category_column || "") !== (incoming.category_column || "")) {
      changes.push(`${t("profileDiffCategoryColumn")}: ${profileDiffValue(current.category_column)} → ${profileDiffValue(incoming.category_column)}`);
    }

    if (Boolean(current.validate_gtin) !== Boolean(incoming.validate_gtin)) {
      changes.push(`${t("profileDiffGtin")}: ${current.validate_gtin ? t("profileDiffEnabled") : t("profileDiffDisabled")} → ${incoming.validate_gtin ? t("profileDiffEnabled") : t("profileDiffDisabled")}`);
    }

    const scalarSettings = [
      ["price_drop_threshold", "profileDiffPrice", (value) => value == null ? t("profileDiffUnset") : `${value}%`],
      ["stock_drop_threshold", "profileDiffStock", (value) => value == null ? t("profileDiffUnset") : `${value}%`],
      ["decimal_separator", "profileDiffDecimal", profileDiffValue],
      ["group_separator", "profileDiffGroup", profileDiffValue],
      ["sheet_name", "profileDiffSheet", profileDiffValue],
      ["brand_name", "profileDiffBrand", profileDiffValue],
      ["accent_color", "profileDiffAccent", profileDiffValue]
    ];
    scalarSettings.forEach(([key, label, format]) => {
      const before = current[key] == null || current[key] === "" ? null : current[key];
      const after = incoming[key] == null || incoming[key] === "" ? null : incoming[key];
      if (before !== after) changes.push(`${t(label)}: ${format(before)} → ${format(after)}`);
    });

    if (!changes.length) return t("profileDiffNoChanges");
    const visible = changes.slice(0, 8).map((change) => `• ${change}`);
    if (changes.length > visible.length) {
      visible.push(t("profileDiffMore").replace("{count}", String(changes.length - visible.length)));
    }
    return visible.join("\n");
  }

  function hasVisualProfileSettings(settings) {
    return hasVisualCustomRules(settings) || Object.keys(settings.columns).length > 0;
  }

  function appendVisualSettings(data, settingsJson = latestRulesJson) {
    if (settingsJson) data.append("rules", settingsJson);
  }


  function applyImportedProfile(settings) {
    document.getElementById("builder-required-columns").value =
      (settings.required_columns || []).join("\n");
    document.getElementById("allowed-rules-list").replaceChildren();
    (settings.allowed_values || []).forEach(addAllowedRuleRow);
    document.getElementById("category-rules-list").replaceChildren();
    (settings.category_rules || []).forEach(addCategoryRuleRow);

    document.getElementById("builder-category-column").value = settings.category_column || "";
    categoryColumnManuallySet = Boolean(settings.category_column);
    document.getElementById("builder-validate-gtin").checked = Boolean(settings.validate_gtin);
    document.getElementById("builder-price-threshold").value =
      settings.price_drop_threshold == null ? "" : String(settings.price_drop_threshold);
    document.getElementById("builder-stock-threshold").value =
      settings.stock_drop_threshold == null ? "" : String(settings.stock_drop_threshold);
    document.getElementById("builder-sheet-name").value = settings.sheet_name || "";
    document.getElementById("builder-brand-name").value = settings.brand_name || "";
    document.getElementById("builder-accent-color").value = settings.accent_color || "";
    document.getElementById("builder-decimal-separator").value = settings.decimal_separator || "auto";
    document.getElementById("builder-group-separator").value = settings.group_separator || "auto";

    importedProfileColumns = { ...(settings.columns || {}) };
    selectedColumnMappings = { ...importedProfileColumns };
    if (settings.category_column) selectedColumnMappings.category = settings.category_column;
    const profileInput = document.getElementById("profile-file");
    profileInput.value = "";
    document.getElementById("profile-name").textContent = "";
    if (latestColumnInspection) renderColumnMappings(latestColumnInspection);
    if (mode === "compare") {
      latestCompareInspection = null;
      compareColumnMappings = { baseline: {}, candidate: {} };
      inspectCompareColumns();
    }
  }

  async function importVisualProfile(file, preset = "") {
    const status = document.getElementById("profile-import-status");
    const input = document.getElementById("profile-import-file");
    status.textContent = "";
    if (preset && document.getElementById("profile-file").files?.length) {
      showError(t("visualProfileConflict"));
      return;
    }
    if (!file && !preset) return;
    if (!preset && (!file.name.toLowerCase().endsWith(".toml") || file.size > 256 * 1024)) {
      showError(t("invalidProfile"));
      input.value = "";
      return;
    }
    const data = new FormData();
    if (preset) data.append("preset", preset);
    else data.append("profile", file);
    try {
      const response = await fetch(preset ? "/api/profile/preset" : "/api/profile/import", {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      const payload = await response.json();
      if (!response.ok || !payload.ok || !payload.result?.settings) {
        throw new Error(payload.error || t("profileImportFailed"));
      }

      const currentSettings = collectVisualSettings();
      const hasExistingProfile = hasVisualCustomRules(currentSettings)
        || Object.keys(importedProfileColumns).length > 0;
      if (hasExistingProfile) {
        const changes = describeProfileChanges(currentSettings, payload.result.settings);
        const prompt = t("profileReplaceConfirm").replace("{changes}", changes);
        if (!window.confirm(prompt)) {
          status.textContent = t("profileImportCancelled");
          return;
        }
      }

      clearError();
      clearResults();
      applyImportedProfile(payload.result.settings);
      document.getElementById("profile-import-name").textContent =
        preset ? (preset === "wb" ? "Wildberries" : "Ozon") : file.name;
      status.textContent = t("profileImported");
      document.getElementById("visual-rules").open = true;
    } catch (error) {
      status.textContent = t("profileImportFailed");
      showRequestError(error, "profileImportFailed");
    } finally {
      input.value = "";
    }
  }

  async function downloadVisualProfile() {
    const status = document.getElementById("profile-export-status");
    status.textContent = "";
    try {
      if (document.getElementById("profile-file").files?.[0]) {
        throw new Error(t("visualProfileConflict"));
      }
      const settings = collectVisualSettings();
      if (!hasVisualProfileSettings(settings)) throw new Error(t("profileEmpty"));
      const data = new FormData();
      data.append("rules", JSON.stringify(settings));
      const response = await fetch("/api/profile/export", {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.error || t("profileExportFailed"));
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "fluxus-lima-profile.toml";
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = t("profileDownloaded");
    } catch (error) {
      showRequestError(error, "profileExportFailed");
    }
  }


  const compareMappingFields = [
    ["sku", "mappingSkuShort"],
    ["barcode", "mappingBarcodeShort"],
    ["price", "mappingPriceShort"],
    ["stock", "mappingStockShort"],
    ["category", "mappingCategoryShort"]
  ];

  function renderCompareMappings(info) {
    const panel = document.getElementById("compare-mapping-panel");
    const fields = document.getElementById("compare-mapping-fields");
    fields.replaceChildren();
    const hasFuzzySuggestion = ["baseline", "candidate"].some((side) =>
      Object.values(info[side].suggestion_details || {})
        .some((suggestion) => suggestion.method === "similar_name")
    );
    document.getElementById("compare-mapping-summary").textContent =
      t("compareMappingHint") + " " +
      t("mappingHeaderRows").replace(
        "{count}",
        String(info.baseline.rows_detected || 0) + " / " + String(info.candidate.rows_detected || 0)
      ) +
      (hasFuzzySuggestion ? " " + t("fuzzyConfirmHint") : "");

    compareMappingFields.forEach(([kind, labelKey]) => {
      const row = document.createElement("div");
      row.className = "compare-map-row";
      const label = document.createElement("span");
      label.className = "compare-map-label";
      label.textContent = t(labelKey);
      row.append(label);

      ["baseline", "candidate"].forEach((side) => {
        const select = document.createElement("select");
        select.dataset.side = side;
        select.dataset.kind = kind;
        const suggested = info[side].suggested_mappings?.[kind] || "";
        const current = Object.prototype.hasOwnProperty.call(compareColumnMappings[side], kind)
          ? compareColumnMappings[side][kind]
          : suggested;
        const automatic = document.createElement("option");
        automatic.value = "";
        automatic.textContent = suggested ? t("autoSuggested") : t("noSemanticMatch");
        select.append(automatic);
        (info[side].columns || []).filter(Boolean).forEach((header) => {
          const option = document.createElement("option");
          option.value = header;
          option.textContent = header;
          select.append(option);
        });
        select.value = current;
        const suggestion = info[side].suggestion_details?.[kind];
        if (suggestion?.method === "similar_name") {
          select.title = t("fuzzyMatchTitle").replace(
            "{confidence}",
            String(Math.round(suggestion.confidence * 100))
          );
        }
        if (select.value !== current) {
          select.selectedIndex = 0;
          compareColumnMappings[side][kind] = "";
        } else {
          compareColumnMappings[side][kind] = current;
        }
        select.setAttribute(
          "aria-label",
          (side === "baseline" ? t("baselineMappingTitle") : t("candidateMappingTitle"))
          + " · " + t(labelKey)
        );
        select.addEventListener("change", () => {
          compareColumnMappings[side][kind] = select.value;
          clearResults();
        });
        row.append(select);
      });
      fields.append(row);
    });
    panel.classList.remove("hidden");
  }

  async function inspectCompareColumns() {
    const baseline = document.getElementById("baseline-file").files?.[0];
    const candidate = document.getElementById("candidate-file").files?.[0];
    const panel = document.getElementById("compare-mapping-panel");
    if (!baseline || !candidate) {
      latestCompareInspection = null;
      compareColumnMappings = { baseline: {}, candidate: {} };
      panel.classList.add("hidden");
      return;
    }
    const requestId = ++compareInspectSequence;
    panel.classList.remove("hidden");
    document.getElementById("compare-mapping-summary").textContent = t("compareInspecting");
    document.getElementById("compare-mapping-fields").replaceChildren();
    const data = new FormData();
    data.append("baseline", baseline);
    data.append("candidate", candidate);
    const profile = document.getElementById("profile-file").files?.[0];
    if (profile) {
      data.append("profile", profile);
    } else {
      try {
        const settings = collectVisualSettings();
        if (hasVisualProfileSettings(settings)) data.append("rules", JSON.stringify(settings));
      } catch {
        // An incomplete visual rule should not block header inspection.
      }
    }
    try {
      const response = await fetch("/api/inspect-compare", {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      const payload = await response.json();
      if (requestId !== compareInspectSequence) return;
      if (!response.ok || !payload.ok) throw new Error(payload.error || t("loadFailed"));
      latestCompareInspection = payload.result;
      compareColumnMappings = {
        baseline: { ...(payload.result.baseline.suggested_mappings || {}) },
        candidate: { ...(payload.result.candidate.suggested_mappings || {}) }
      };
      renderCompareMappings(payload.result);
    } catch (error) {
      if (requestId === compareInspectSequence) {
        panel.classList.add("hidden");
        showRequestError(error, "loadFailed");
      }
    }
  }

  function renderColumnMappings(info) {
    const panel = document.getElementById("mapping-panel");
    const fields = document.getElementById("mapping-fields");
    fields.replaceChildren();
    selectedColumnMappings = { ...selectedColumnMappings };
    const headers = Array.isArray(info.columns) ? info.columns : [];
    const columnOptions = document.getElementById("builder-column-options");
    columnOptions.replaceChildren();
    headers.filter(Boolean).forEach((header) => {
      const option = document.createElement("option");
      option.value = header;
      columnOptions.append(option);
    });
    const hasFuzzySuggestion = Object.values(info.suggestion_details || {})
      .some((suggestion) => suggestion.method === "similar_name");
    document.getElementById("mapping-summary").textContent =
      t("columnsFound").replace("{count}", String(headers.length)) +
      " " + t("mappingHeaderRows").replace("{count}", String(info.rows_detected || 0)) +
      (hasFuzzySuggestion ? " " + t("fuzzyConfirmHint") : "");

    mappingFields.forEach(([kind, labelKey]) => {
      const label = document.createElement("label");
      label.className = "mapping-field";
      const caption = document.createElement("span");
      caption.textContent = t(labelKey);
      const select = document.createElement("select");
      select.name = kind + "_column";
      select.className = "mapping-select";
      const suggested = info.suggested_mappings?.[kind] || "";
      const current = Object.prototype.hasOwnProperty.call(selectedColumnMappings, kind)
        ? selectedColumnMappings[kind]
        : suggested;
      const automatic = document.createElement("option");
      automatic.value = "";
      automatic.textContent = suggested ? t("autoDetect") : t("notSelected");
      select.append(automatic);
      headers.forEach((header) => {
        if (!header) return;
        const option = document.createElement("option");
        option.value = header;
        option.textContent = header;
        select.append(option);
      });
      select.value = current;
      const suggestion = info.suggestion_details?.[kind];
      if (suggestion?.method === "similar_name") {
        select.title = t("fuzzyMatchTitle").replace(
          "{confidence}",
          String(Math.round(suggestion.confidence * 100))
        );
      }
      if (select.value !== current) {
        select.selectedIndex = 0;
        selectedColumnMappings[kind] = "";
      } else {
        selectedColumnMappings[kind] = current;
      }
      select.addEventListener("change", () => {
        selectedColumnMappings[kind] = select.value;
        if (kind === "category" && !categoryColumnManuallySet) {
          document.getElementById("builder-category-column").value = select.value;
        }
      });
      label.append(caption, select);
      fields.append(label);
    });
    if (!categoryColumnManuallySet) {
      document.getElementById("builder-category-column").value =
        selectedColumnMappings.category || "";
    }
    panel.classList.toggle("hidden", mode !== "audit");
  }

  async function inspectAuditColumns() {
    const input = document.getElementById("audit-file");
    const file = input.files?.[0];
    const panel = document.getElementById("mapping-panel");
    if (!file) {
      latestColumnInspection = null;
      selectedColumnMappings = {};
      document.getElementById("builder-column-options").replaceChildren();
      if (!categoryColumnManuallySet) {
        document.getElementById("builder-category-column").value = "";
      }
      panel.classList.add("hidden");
      return;
    }
    const requestId = ++inspectSequence;
    panel.classList.remove("hidden");
    document.getElementById("mapping-summary").textContent = t("mappingScanning");
    document.getElementById("mapping-fields").replaceChildren();
    const data = new FormData();
    data.append("file", file);
    const profile = document.getElementById("profile-file").files?.[0];
    if (profile) data.append("profile", profile);
    try {
      const response = await fetch("/api/inspect", {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      const payload = await response.json();
      if (requestId !== inspectSequence) return;
      if (!response.ok || !payload.ok) throw new Error(payload.error || t("loadFailed"));
      latestColumnInspection = payload.result;
      selectedColumnMappings = { ...(payload.result.suggested_mappings || {}) };
      renderColumnMappings(payload.result);
    } catch (error) {
      if (requestId === inspectSequence) {
        panel.classList.add("hidden");
        showRequestError(error, "loadFailed");
      }
    }
  }

  function updateFileLabel(input, inspect = true) {
    const target = document.querySelector('[data-file-label="' + input.id + '"]');
    if (target) target.textContent = input.files?.[0]?.name || "";
    input.removeAttribute("aria-invalid");
    if (input.files?.length) clearError();
    if (inspect && ["candidate-file", "baseline-file", "profile-file"].includes(input.id)) {
      if (input.dataset.hasSource) revenueOption.checked = false;
      input.dataset.hasSource = input.files?.length ? "yes" : "";
      clearResults();
    }
    if (inspect && (latestReport?.demo || input.id === "audit-file")) clearResults();
    if (input.id === "profile-file") {
      document.getElementById("profile-name").textContent = input.files?.[0]?.name || "";
    }
    if (inspect && (input.id === "audit-file" || input.id === "profile-file")) {
      latestColumnInspection = null;
      selectedColumnMappings = { ...importedProfileColumns };
      inspectAuditColumns();
    }
    if (inspect && (
      input.id === "baseline-file"
      || input.id === "candidate-file"
      || input.id === "profile-file"
    )) {
      latestCompareInspection = null;
      compareColumnMappings = { baseline: {}, candidate: {} };
      inspectCompareColumns();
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

  function showError(text, { focusId = null, reload = false } = {}) {
    errorMessage.textContent = text;
    reloadPageButton.classList.toggle("hidden", !reload);
    errorBox.classList.remove("hidden");
    if (focusId) {
      const target = document.getElementById(focusId);
      const parentDetails = target?.closest("details");
      if (parentDetails) parentDetails.open = true;
      if (target) {
        target.setAttribute("aria-invalid", "true");
        target.focus({ preventScroll: true });
      } else {
        errorBox.focus({ preventScroll: true });
      }
    } else {
      errorBox.focus({ preventScroll: true });
    }
    errorBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function clearError() {
    errorBox.classList.add("hidden");
    errorMessage.textContent = "";
    reloadPageButton.classList.add("hidden");
  }

  function showRequestError(error, fallbackKey = "loadFailed") {
    const unavailable = error instanceof TypeError;
    showError(
      unavailable ? t("serverUnavailable") : (error.message || t(fallbackKey)),
      { reload: unavailable }
    );
  }

  function requiredFilesPresent() {
    const ids = mode === "audit"
      ? ["audit-file"]
      : mode === "compare"
        ? ["baseline-file", "candidate-file"]
        : ["template-file", "filled-file"];
    const missingId = ids.find((id) => {
      const input = document.getElementById(id);
      return !input.files || !input.files.length;
    });
    if (missingId) {
      showError(
        mode === "audit" ? t("noFile") : mode === "compare" ? t("twoFiles") : t("templateFiles"),
        { focusId: missingId }
      );
      return false;
    }
    const oversizedId = ids.find((id) => document.getElementById(id).files[0].size > 25 * 1024 * 1024);
    if (oversizedId) {
      showError(t("fileTooBig"), { focusId: oversizedId });
      return false;
    }
    const profileInput = document.getElementById("profile-file");
    const profile = profileInput.files[0];
    if (profile && (!profile.name.toLowerCase().endsWith(".toml") || profile.size > 256 * 1024)) {
      showError(t("invalidProfile"), { focusId: "profile-file" });
      return false;
    }
    return true;
  }

  function updateFixSelection() {
    const choices = [...document.querySelectorAll(".fix-choice")];
    const selected = choices.filter((choice) => choice.checked).length;
    document.getElementById("apply-fixes").disabled = selected === 0;
    document.getElementById("select-all-fixes").checked =
      choices.length > 0 && selected === choices.length;
  }


  function invalidateFixPreviewForRuleChange() {
    if (!latestFixPreview) return;
    latestFixPreview = null;
    latestFixReplacements = [];
    document.getElementById("fix-preview-area").classList.add("hidden");
    document.getElementById("fixes-empty").classList.add("hidden");
    document.getElementById("apply-fixes").disabled = true;
  }

  function addReplacementRuleRow(initial = {}) {
    const row = document.createElement("div");
    row.className = "replacement-rule-row";
    const column = addBuilderField(
      "replacementColumn", "replacementColumnPlaceholder", "input", "replacement-column"
    );
    const from = addBuilderField(
      "replacementFrom", "replacementFromPlaceholder", "input", "replacement-from"
    );
    const to = addBuilderField(
      "replacementTo", "replacementToPlaceholder", "input", "replacement-to"
    );
    column.input.value = initial.column || "";
    from.input.value = initial.from_value || "";
    to.input.value = initial.to_value || "";
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-rule-button";
    remove.dataset.i18n = "removeRule";
    remove.textContent = t("removeRule");
    remove.addEventListener("click", () => {
      row.remove();
      invalidateFixPreviewForRuleChange();
    });
    [column.input, from.input, to.input].forEach((input) => {
      input.addEventListener("input", invalidateFixPreviewForRuleChange);
    });
    row.append(column.label, from.label, to.label, remove);
    document.getElementById("replacement-rules-list").append(row);
    invalidateFixPreviewForRuleChange();
  }

  function collectReplacementRules() {
    const replacements = [];
    document.querySelectorAll(".replacement-rule-row").forEach((row) => {
      const column = row.querySelector(".replacement-column").value.trim();
      const fromValue = row.querySelector(".replacement-from").value;
      const toValue = row.querySelector(".replacement-to").value;
      if (!column && !fromValue && !toValue) return;
      if (!column || !fromValue.trim() || !toValue.trim()) {
        throw new Error(t("replacementIncomplete"));
      }
      replacements.push({
        column,
        from_value: fromValue,
        to_value: toValue
      });
    });
    return replacements;
  }

  function renderFixPreview(preview, selection = null) {
    latestFixPreview = preview;
    const area = document.getElementById("fix-preview-area");
    const empty = document.getElementById("fixes-empty");
    const list = document.getElementById("fix-list");
    const applyButton = document.getElementById("apply-fixes");
    const reviewDetails = document.getElementById("fix-review-details");
    list.replaceChildren();
    const review = preview.review_summary || {};
    const reviewCount = (key) => String(Number(review[key] || 0));
    reviewDetails.textContent = [
      t("reviewedTextCells").replace("{count}", reviewCount("text_cells_reviewed")),
      t("unchangedTextCells").replace("{count}", reviewCount("unchanged_cells")),
      t("formulaCellsSkipped").replace("{count}", reviewCount("formula_like_cells_skipped")),
      t("oversizedTextCellsSkipped").replace("{count}", reviewCount("oversized_text_cells_skipped"))
    ].join(" · ");
    reviewDetails.classList.remove("hidden");
    if (!preview.fixes || preview.fixes.length === 0) {
      area.classList.add("hidden");
      empty.classList.remove("hidden");
      applyButton.disabled = true;
      return;
    }
    empty.classList.add("hidden");
    area.classList.remove("hidden");
    document.getElementById("fix-preview-summary").textContent =
      t("fixesSummary").replace("{count}", String(preview.total_fixes)) +
      (preview.truncated ? " " + t("fixesTruncated") : "");

    preview.fixes.forEach((fix) => {
      const item = document.createElement("label");
      item.className = "fix-item";
      const choice = document.createElement("input");
      choice.type = "checkbox";
      choice.className = "fix-choice";
      choice.value = fix.fix_id;
      choice.checked = selection ? selection.has(fix.fix_id) : fix.kind !== "name";
      choice.addEventListener("change", updateFixSelection);

      const description = document.createElement("span");
      description.className = "fix-description";
      const meta = document.createElement("span");
      meta.className = "fix-meta";
      meta.textContent = (fix.kind === "name" ? t("nameSpacesKind") + " · " :
        fix.kind === "replace" ? t("replacementType") + " · " : "")
        + t("findingAt") + " " + fix.row + " · " + t("column") + ": " + fix.column
        + (preview.sheet ? " · " + t("worksheet") + ": " + preview.sheet : "");
      const values = document.createElement("span");
      values.className = "fix-values";
      const before = document.createElement("span");
      before.className = "fix-before";
      before.textContent = fix.before;
      const arrow = document.createElement("span");
      arrow.className = "fix-arrow";
      arrow.textContent = "→";
      const after = document.createElement("span");
      after.className = "fix-after";
      after.textContent = fix.after;
      values.append(before, arrow, after);
      description.append(meta, values);
      item.append(choice, description);
      list.append(item);
    });
    applyButton.disabled = false;
    updateFixSelection();
  }

  async function previewFixes() {
    if (mode !== "audit" || !latestAuditFile) {
      showError(t("fixesUnavailable"));
      return;
    }
    let replacements;
    try {
      replacements = collectReplacementRules();
    } catch (error) {
      showError(error.message || t("replacementIncomplete"));
      return;
    }
    const progressBlock = document.getElementById("fixes-progress");
    const previewArea = document.getElementById("fix-preview-area");
    const empty = document.getElementById("fixes-empty");
    const previewButton = document.getElementById("preview-fixes");
    latestFixPreview = null;
    document.getElementById("apply-fixes").disabled = true;
    latestFixReplacements = replacements;
    const nameSpaces = document.getElementById("name-spaces").checked;
    const generation = reportGeneration;
    progressBlock.classList.remove("hidden");
    progressBlock.querySelector("span[data-i18n]").textContent = t("fixesProcessing");
    previewArea.classList.add("hidden");
    empty.classList.add("hidden");
    previewButton.disabled = true;
    const data = new FormData();
    data.append("file", latestAuditFile);
    if (latestProfileFile) data.append("profile", latestProfileFile);
    if (nameSpaces) data.append("name_spaces", "on");
    if (replacements.length) data.append("replacements", JSON.stringify(replacements));
    appendVisualSettings(data);
    try {
      const response = await fetch("/api/fixes/preview", {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      const payload = await response.json();
      if (!response.ok || !payload.ok) throw new Error(payload.error || t("loadFailed"));
      if (generation !== reportGeneration ||
          nameSpaces !== document.getElementById("name-spaces").checked) return;
      renderFixPreview({ ...payload.result, nameSpaces });
    } catch (error) {
      showRequestError(error, "loadFailed");
    } finally {
      progressBlock.classList.add("hidden");
      previewButton.disabled = false;
    }
  }

  async function applySelectedFixes() {
    if (!latestAuditFile || !latestFixPreview) {
      showError(t("fixesUnavailable"));
      return;
    }
    const selected = [...document.querySelectorAll(".fix-choice:checked")]
      .map((choice) => choice.value);
    if (selected.length === 0) {
      showError(t("fixesSelectOne"));
      return;
    }
    const applyButton = document.getElementById("apply-fixes");
    const progressBlock = document.getElementById("fixes-progress");
    applyButton.disabled = true;
    progressBlock.classList.remove("hidden");
    progressBlock.querySelector("span[data-i18n]").textContent = t("fixesApplying");
    try {
      const data = new FormData();
      data.append("file", latestAuditFile);
      data.append("selected", JSON.stringify(selected));
      data.append("source_hash", latestFixPreview.source_hash);
      if (latestFixPreview.nameSpaces) data.append("name_spaces", "on");
      if (latestProfileFile) data.append("profile", latestProfileFile);
      if (latestFixReplacements.length) {
        data.append("replacements", JSON.stringify(latestFixReplacements));
      }
      appendVisualSettings(data);
      const response = await fetch("/api/fixes/apply", {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.error || t("loadFailed"));
      }
      const blob = await response.blob();
      const suffix = latestAuditFile.name.toLowerCase().endsWith(".xlsx") ? ".xlsx" : ".csv";
      const correctedName = "fluxus-lima-corrected" + suffix;
      const correctedFile = new File([blob], correctedName, { type: blob.type });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = correctedName;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);

      const input = document.getElementById("audit-file");
      const transfer = new DataTransfer();
      transfer.items.add(correctedFile);
      input.files = transfer.files;
      updateFileLabel(input, false);
      latestAuditFile = correctedFile;
      latestFixPreview = null;
      document.getElementById("fix-preview-area").classList.add("hidden");
      form.requestSubmit();
    } catch (error) {
      showRequestError(error, "loadFailed");
      applyButton.disabled = false;
    } finally {
      progressBlock.classList.add("hidden");
    }
  }

  function summaryItems(report) {
    const summary = report.summary || {};
    if (report.mode === "audit") {
      return [
        ["checkedRows", summary.rows_checked ?? report.payload?.rows_checked ?? 0, "blue"],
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
        ["unchanged", summary.unchanged ?? 0, "blue"],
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

  function showImpact() {
    const estimate = latestReport?.revenue;
    impact.classList.toggle("hidden", !estimate);
    if (!estimate) return;
    const share = impact.querySelector("input:checked").value;
    const amount = estimate.amounts_rub[share];
    const output = document.getElementById("impact-total");
    const coverage = document.getElementById("impact-coverage");
    document.getElementById("impact-controls").classList.toggle("hidden", !amount);
    document.getElementById("impact-method").classList.toggle("hidden", !amount);
    if (!amount) {
      output.textContent = t("impactNone");
      coverage.textContent = t(estimate.columns_ready ? "impactEmpty" : "impactMissing");
      return;
    }
    const [whole, fraction] = amount.split(".");
    const formatted = BigInt(whole).toLocaleString(language === "ru" ? "ru-RU" : "en-US")
      + (fraction === "00" ? "" : (language === "ru" ? "," : ".") + fraction);
    output.textContent = amount === "0.00" ? t("impactZero") :
      t("impactAmount").replace("{amount}", formatted);
    coverage.textContent = t("impactCoverage")
      .replace("{matched}", estimate.matched)
      .replace("{eligible}", estimate.eligible)
      .replace("{reductions}", estimate.reductions)
      + (estimate.eligible < estimate.matched ? t("impactSkipped") : "");
  }

  impact.addEventListener("change", showImpact);
  revenueOption.addEventListener("change", clearResults);

  function showQuality(report) {
    const quality = report.quality;
    const panel = document.getElementById("quality");
    panel.classList.toggle("hidden", !quality);
    if (!quality) return;
    const compare = report.mode === "comparison";
    const bar = document.getElementById("quality-bar");
    const scored = Number.isInteger(quality.score);
    document.getElementById("quality-label").textContent =
      t(compare ? "qualityCompare" : "qualityAudit");
    document.getElementById("quality-score").textContent = scored ? String(quality.score) : "—";
    bar.classList.toggle("hidden", !scored);
    bar.value = scored ? quality.score : 0;
    document.getElementById("quality-detail").textContent = scored
      ? t("qualityHint").replace("{clean}", quality.clean).replace("{rows}", quality.rows)
        + (compare ? t("qualityDisclaimer") : "")
      : t(quality.reason === "empty" ? "qualityEmpty" : "qualityStructure");
  }

  function renderReport(report, focus = true) {
    latestReport = report;
    document.getElementById("demo-banner").classList.toggle("hidden", !report.demo);
    if (focus) impact.querySelector('[value="100"]').checked = true;
    showImpact();
    showQuality(report);
    const decision = document.getElementById("review-decision");
    const totals = report.summary || {};
    const available = Boolean(excelRequest);
    excelButton.classList.toggle("hidden", !available);
    decision.className = "review-decision" + (!available ? " hidden" :
      totals.errors ? " error" : totals.warnings || totals.changed_rows ? " warning" : "");
    const noRows = report.quality?.reason === "empty";
    if (noRows) decision.className = "review-decision warning";
    decision.textContent = noRows ? t("qualityEmpty") : available ? t(totals.errors ? "reviewErrors" :
      totals.warnings ? "reviewWarnings" : totals.changed_rows ? "reviewChanges" : "reviewClear") : "";
    const fixesSection = document.getElementById("fixes-section");
    fixesSection.classList.toggle("hidden", report.mode !== "audit");
    latestFixPreview = null;
    document.getElementById("fix-preview-area").classList.add("hidden");
    document.getElementById("fixes-empty").classList.add("hidden");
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
    emptyState.classList.toggle("hidden", noRows || issues.length > 0);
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
      const guidanceKey = issueGuidance[issue.code];
      const detailText = guidanceKey ? t(guidanceKey) : (!translationKey ? (issue.message || "") : "");
      if (detailText) {
        const message = document.createElement("p");
        message.textContent = detailText;
        body.append(message);
      }
      if (Array.isArray(issue.expected) || Array.isArray(issue.actual)) {
        const structure = document.createElement("p");
        const expected = Array.isArray(issue.expected) ? issue.expected.join(", ") : "—";
        const actual = Array.isArray(issue.actual) ? issue.actual.join(", ") : "—";
        structure.textContent = t("expected") + ": " + expected + " · " + t("actual") + ": " + actual;
        body.append(structure);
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
    if (!focus) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    resultSection.scrollIntoView({ behavior: reduced ? "instant" : "smooth", block: "start" });
    resultSection.querySelector("h2")?.focus({ preventScroll: true });
  }

  async function submitForm(event) {
    event.preventDefault();
    clearError();
    if (!requiredFilesPresent()) return;
    if (mode === "compare" && !latestCompareInspection) {
      await inspectCompareColumns();
      if (!latestCompareInspection) {
        showError(t("compareMappingUnavailable"));
        return;
      }
    }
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
    if (mode === "audit") {
      mappingFields.forEach(([kind]) => {
        const selectedColumn = document.querySelector('select[name="' + kind + '_column"]')?.value || "";
        if (selectedColumn) data.append(kind + "_column", selectedColumn);
      });
    }
    if (mode === "template") {
      data.append("audit_data", form.querySelector('input[name="audit_data"]').checked ? "true" : "false");
      data.append("sheet_name", form.querySelector('input[name="sheet_name"]').value);
      data.append("header_row", form.querySelector('input[name="header_row"]').value);
    }
    if (mode === "compare") {
      if (revenueOption.checked) data.append("revenue_rub", "on");
      ["baseline", "candidate"].forEach((side) => {
        compareMappingFields.forEach(([kind]) => {
          const selected = document.querySelector(
            'select[data-side="' + side + '"][data-kind="' + kind + '"]'
          )?.value || compareColumnMappings[side][kind] || "";
          if (selected) data.append(side + "_" + kind + "_column", selected);
        });
      });
    }
    let visualSettings;
    try {
      visualSettings = collectVisualSettings();
      if (selectedProfile && hasVisualCustomRules(visualSettings)) {
        throw new Error(t("visualProfileConflict"));
      }
    } catch (error) {
      showError(error.message || t("incompleteRule"));
      return;
    }
    const visualRules = !selectedProfile && hasVisualProfileSettings(visualSettings)
      ? JSON.stringify(visualSettings)
      : null;
    if (visualRules) data.append("rules", visualRules);

    latestAuditFile = mode === "audit" ? document.getElementById("audit-file").files[0] : null;
    latestProfileFile = mode === "audit" ? selectedProfile : null;
    latestRulesJson = mode === "audit" ? visualRules : null;
    await requestReport(endpoint, data);
  }

  demoButton.addEventListener("click", () => {
    clearError();
    const data = new FormData();
    data.append("demo", "compare");
    requestReport("/api/demo/compare", data);
  });

  document.getElementById("compare-own").addEventListener("click", () => {
    setMode("compare");
    document.getElementById("baseline-file").focus();
  });

  async function requestReport(endpoint, data) {
    if (runButton.disabled) return;
    clearResults();
    const generation = reportGeneration;
    progress.setAttribute("aria-busy", "true");
    progress.classList.remove("hidden");
    demoButton.disabled = true;
    runButton.disabled = true;
    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "X-Fluxus-Token": token },
        body: data
      });
      const payload = await response.json();
      if (!response.ok || !payload.ok) throw new Error(payload.error || t("loadFailed"));
      if (generation !== reportGeneration) return;
      // Retain the submitted File objects and settings, never rebuild from edited controls.
      excelRequest = endpoint === "/api/template" ? null : { endpoint, data };
      excelStatus.textContent = "";
      renderReport(payload.result);
      if (!payload.result.demo) await refreshHistory();
    } catch (error) {
      if (generation === reportGeneration) showRequestError(error, "loadFailed");
    } finally {
      progress.classList.add("hidden");
      progress.setAttribute("aria-busy", "false");
      runButton.disabled = false;
      demoButton.disabled = false;
    }
  }

  async function downloadExcel() {
    const snapshot = excelRequest;
    if (!snapshot || excelButton.disabled) return;
    excelButton.disabled = true;
    excelStatus.textContent = t("excelBusy");
    try {
      const response = await fetch(snapshot.endpoint, {
        method: "POST",
        headers: { "X-Fluxus-Token": token, Accept: excelMime },
        body: snapshot.data
      });
      if (!response.ok || response.headers.get("Content-Type") !== excelMime) {
        throw new Error("Excel export failed");
      }
      const blob = await response.blob();
      if (snapshot !== excelRequest) return;
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = latestReport.demo ? "fluxus-lima-demo.xlsx" :
        "fluxus-lima-" + latestReport.mode + "-report.xlsx";
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      excelStatus.textContent = "";
    } catch {
      if (snapshot === excelRequest) excelStatus.textContent = t("excelError");
    } finally {
      excelButton.disabled = false;
    }
  }

  excelButton.addEventListener("click", downloadExcel);

  function downloadReport() {
    if (!latestReport || !latestReport.payload) return;
    const blob = new Blob([JSON.stringify(latestReport.payload, null, 2)], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = latestReport.demo ? "fluxus-lima-demo.json" :
      "fluxus-lima-" + latestReport.mode + "-report.json";
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  languageButtons.forEach((button) => button.addEventListener("click", () => setLanguage(button.dataset.language)));
  modeButtons.forEach((button) => button.addEventListener("click", () => setMode(button.dataset.mode)));
  document.getElementById("download-report").addEventListener("click", downloadReport);
  document.getElementById("history-enabled").addEventListener("change", setHistoryEnabled);
  document.getElementById("history-refresh").addEventListener("click", refreshHistory);
  document.getElementById("history-clear").addEventListener("click", clearHistory);
  document.getElementById("add-allowed-rule").addEventListener("click", () => addAllowedRuleRow());
  document.getElementById("add-category-rule").addEventListener("click", () => addCategoryRuleRow());
  document.getElementById("download-profile").addEventListener("click", downloadVisualProfile);
  document.getElementById("profile-import-file").addEventListener("change", (event) => {
    importVisualProfile(event.target.files?.[0]);
  });
  document.getElementById("builder-category-column").addEventListener("input", () => {
    categoryColumnManuallySet = true;
  });
  document.getElementById("add-replacement-rule").addEventListener("click", () => addReplacementRuleRow());
  document.querySelectorAll("[data-preset]").forEach((button) => {
    button.addEventListener("click", () => importVisualProfile(null, button.dataset.preset));
  });
  document.getElementById("name-spaces").addEventListener("change", () => {
    latestFixPreview = null;
    document.getElementById("apply-fixes").disabled = true;
    ["fix-preview-area", "fixes-empty", "fix-review-details"].forEach((id) =>
      document.getElementById(id).classList.add("hidden"));
  });
  document.getElementById("preview-fixes").addEventListener("click", previewFixes);
  document.getElementById("apply-fixes").addEventListener("click", applySelectedFixes);
  document.getElementById("select-all-fixes").addEventListener("change", (event) => {
    document.querySelectorAll(".fix-choice").forEach((choice) => {
      choice.checked = event.target.checked;
    });
    updateFixSelection();
  });
  reloadPageButton.addEventListener("click", () => window.location.reload());
  form.addEventListener("submit", submitForm);
  bindFileInputs();
  setLanguage("ru");
  setMode("audit");
  refreshHistory();
})();
