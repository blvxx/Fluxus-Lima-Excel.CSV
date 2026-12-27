# Fluxus Lima — дорожная карта до 8/10

**Цель:** подготовить локальный продукт к качественным пилотам и поиску коммерческих партнёров.  
**Правило допуска:** каждый из шести показателей должен иметь подтверждённую оценку не ниже 8/10. Усреднять показатели нельзя.

Эта дорожная карта задаёт актуальный порядок работ. Все пункты начинаются со статуса «не выполнено» и отмечаются только после проверки на актуальном main.

## Исходная оценка

На 24 декабря 2026 года получены предварительные экспертные оценки по состоянию публичного репозитория:

| Направление | Исходная оценка | Цель |
|---|---:|---:|
| Архитектура и качество кода | 8/10 | ≥8/10 |
| Безопасность локальной обработки | 8/10 | ≥8/10 |
| Автоматические тесты и CI | 9/10 | ≥8/10 |
| Удобство обычного пользователя | 6/10 | ≥8/10 |
| Готовность к пилотам | 7/10 | ≥8/10 |
| Коммерческая готовность | 4/10 | ≥8/10 |

Это ориентиры, а не измерения. Пересчитать оценки по критериям из QUALITY_GATES_RU.md и заполнить QUALITY_EVIDENCE_LOG_RU.md. Технические баллы не заменяют пользовательских испытаний и доказательств.

---

## Этап 0. Инженерная подготовка и сохранность

**Цель:** создать безопасные правила выполнения всех последующих работ.

- [ ] Утвердить AGENTS.md как обязательный источник правил для AI-агентов.
- [ ] Утвердить безопасный протокол изменений и backup/restore.
- [ ] Утвердить критерии качества и журнал доказательств.
- [ ] Проверить, что локальная история и клиентские файлы не входят в Git.
- [ ] Проверить текущий main SHA, структуру тестов и актуальный CI.
- [ ] Для будущих persistent-data изменений определить процедуру backup и восстановления до изменения кода.

**Выход этапа:** каждое следующее изменение имеет план, тесты, границы данных и rollback.  
**Статус:** подготовительные документы добавляются этим комплектом; остальные пункты требуют отдельной проверки.

## Этап 1. Точность и приватность отчётов — P1

### 1.1 Обезличивание имён файлов

- [x] Убрать оригинальные имена файлов из стандартных audit, comparison и template HTML/JSON/Markdown отчётов.
- [x] Использовать стабильные нейтральные метки по умолчанию: `Catalog input`, `Baseline catalog`, `Candidate catalog`, `Original template`, `Filled workbook`.
- [x] Проверить, что имена файлов не попадают в обычные browser reports, ошибки, историю, логи и скачиваемые отчёты.
- [x] Сохранить полезность диагностики через нейтральные роли источников, имена листов и номера строк.
- [x] Добавить регрессионные тесты с уникальными filename-canary для JSON, Markdown, HTML, комбинированного XLSX-отчёта, header inspection и ошибок загрузки/обработки.
- [x] Обновить report contracts и CHANGELOG.

**Критерий:** исходное имя файла и локальный путь отсутствуют в стандартных отчётах и пользовательских ошибках; история и серверные логи не сохраняют имена; роль каждого источника остаётся понятной. Подтверждено regression tests и успешными CI/Browser E2E на одном commit SHA.

**Evidence:** commit `0bda7cc7593b1d850366f2d36ae1b91766b20509`; [CI — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51591992213); [Browser E2E — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51591992134).

### 1.2 Корректная интерпретация чисел и локали

- [x] Описать неоднозначные форматы десятичного и группирующего разделителей.
- [x] Не угадывать значение строки вида 1,234 без контекста: показывать неоднозначность или требовать настройку формата.
- [x] Добавить явную настройку локали/числового формата в профиль, сохраняя обратную совместимость.
- [x] Проверить форматы 1 234,56; 1.234,56; 1,234.56; 1234; 1,234; 1.234; отрицательные, нулевые и некорректные значения.
- [x] Проверить одинаковую интерпретацию в audit и comparison.
- [x] Обновить профильную схему только с версионированием и тестами старой версии.
- [x] Добавить объяснение выбранного формата в документацию и отчёт там, где это полезно.

**Критерий:** ни одно неоднозначное значение не превращается молча в неверную цену или остаток; поведение детерминировано и протестировано.

**Evidence / статус закрытия:** P1.2 функционально закрыт на основании двух последовательных checkpoints:

- Feature commit `de8fe415b9da6a8f4ad48dae5304632d9a287c17`: полный CI, включая Python 3.12 на macOS, завершился успешно; Browser E2E также успешен ([CI 51599092120](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092120), [Browser E2E 51599092015](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092015)).
- Дополнительные регрессионные тесты и уточнения документации внесены в `54b623ca88ad731dddb00efc234781764c8edcf1`. На этом SHA успешно прошли Linux Python 3.11–3.14, Windows Python 3.12, Windows sales demo и Browser E2E ([CI 51600737103](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737103), [Browser E2E 51600737063](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737063)). Повторная macOS job была отменена до выполнения шагов; при этом follow-up commit затронул только тесты и документацию, функциональный код остался тем же, который прошёл macOS в предыдущем полном CI.

Это закрывает функциональный checkpoint P1.2, но не заменяет будущую проверку полного CI на одном SHA в общем этапе 4. Отменённый macOS rerun не трактуется как успешный запуск.

## Этап 2. Безопасность и устойчивость локального режима — P1

### 2.1 Файлы и временное хранение

- [x] Повторно проверить лимиты входного файла, строк, колонок, ячеек и XLSX ZIP.
- [x] Проверить malformed CSV/XLSX, archive traversal, большие shared strings, экстремальные worksheet dimensions и ZIP-бомбы.
- [x] Проверить очистку временных файлов при успехе, исключении, отмене и остановке процесса.
- [x] Проверить, что имена пользовательских файлов не используются как пути хранения.
- [x] Проверить, что исходники не меняются при любой ошибке.


**Evidence / закрытие (24.12.2026):** реализация и регрессионные проверки включают commits `c45f758`, `7858ece`, `696a3e7`, graceful-shutdown improvement `3b5cd41`, lint fix `75dee550`, интеграционный тест `bbfa37f` и тесты дублирующихся HTTP security headers в `5b9b17815e0238119e2acf01c7ae37bef1a36fa3`. На проверочном SHA `5b9b17815e0238119e2acf01c7ae37bef1a36fa3` успешно завершились Linux Python 3.11–3.14, Windows Python 3.12, Windows sales demo и macOS Python 3.12; Python 3.14 сообщает `335 passed`, Ruff — `All checks passed`. Browser E2E также успешно: 10 тестов ([CI run 51615861029](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615861029), [Browser E2E 51615860973](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615860973)). macOS job `159539264728` завершилась со статусом success. P1.3 закрыт по проверенным критериям. Graceful shutdown проверен интеграционным тестом; после принудительного завершения ОС или потери питания выполнение Python cleanup не гарантируется.

### 2.2 Локальный HTTP и browser boundary

- [x] Проверить loopback-only binding и отказ от публичных bind-адресов.
- [x] Проверить Host, Origin, токен сессии, отсутствие токена в URL и referrer.
- [x] Проверить request body limits до чтения больших тел.
- [x] Проверить CSRF/запросы с постороннего origin и запросы без токена.
- [x] Проверить безопасное отображение untrusted text; не использовать innerHTML для данных пользователя.
- [x] Проверить Content Security Policy и security headers на всех типах ответов.
- [x] Проверить, что имена и содержимое файлов не попадают в серверные логи.

**Evidence / закрытие P1.4 (24.12.2026):** local HTTP/browser boundary реализован в `a46109b85579813bc8484e8b1a4445f3bf2ff0fe`; duplicate Host/Origin/session-token regressions добавлены в `5b9b17815e0238119e2acf01c7ae37bef1a36fa3`. Python CI на SHA `5b9b178` прошёл на Linux Python 3.11–3.14, Windows Python 3.12 и macOS Python 3.12; Python 3.14 — `335 passed`, Ruff — `All checks passed`. Chromium E2E — `10 passed`, включая DOM-XSS и axe проверки ([CI 51615861029](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615861029), [Browser E2E 51615860973](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615860973)). Desktop bundles run `51644083192` завершил сборку и упаковку Windows и macOS на code checkpoint `f34ff483710838e3bb8a85bb5717856dff99dfd4`; обе platform jobs success ([Desktop bundles 51644083192](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083192)). P1.4 закрыт по техническим build/CI/browser критериям. Это не заменяет clean-device install, macOS signing/notarization или ручную GUI-проверку — они остаются в этапе пилотной готовности.
 
### 2.3 Зависимости и supply chain

- [x] Добавить автоматический Python/Node dependency audit и документированную политику устранения уязвимостей.
- [x] Закрепить все внешние GitHub Actions во всех workflow полными commit SHA и проверить минимальные permissions.
- [x] Просканировать актуальное дерево и доступную Git-историю на секреты с помощью Gitleaks.
- [ ] Проверить архивы исторических GitHub Actions logs и внешние хранилища на секреты.
- [x] Сформировать CycloneDX SBOM all-extras и отдельную Windows desktop build SBOM.
- [x] Завершить macOS desktop SBOM/audit: run 51647613319, job `159987583814`, artifact 17835823632 — 19 компонентов, 19 зависимостей, 0 известных уязвимостей.
- [ ] Закрепить Node dependency tree коммитнутым package-lock.json после выбора воспроизводимой схемы для Browser E2E.
- [ ] Завершить inventory фактических Windows/macOS archives и license/notice review всех bundled Python/native components до распространения.

**Evidence / статус P1.5 (24.12.2026):** основной кодовый checkpoint — 27561f48b93102eb8792393e507b2f39d80e4d56. Supply chain run 51626132227: Python all-extras audit — 72 внешние зависимости, 0 известных уязвимостей; Node audit — 5 dependencies, 0 уязвимостей всех уровней; Gitleaks — 764 коммита и текущее дерево, no leaks found; Windows desktop SBOM — 18 компонентов, Windows pip-audit — 18 зависимостей и 0 известных уязвимостей. macOS desktop SBOM/audit подтверждён: run 51647613319, artifact 17835823632, 19 компонентов, 0 известных уязвимостей. Browser E2E 51626132361 — success. CI 51626132362 — Linux Python 3.11–3.14, Windows Python 3.12 и Windows demo success; macOS Python job queued. Все внешние uses: в пяти workflow закреплены full SHA; test/build/audit workflows имеют contents: read, contents: write остаётся только у release publish job.

**Windows archive observation:** первоначальный sample из run 51620539849 имел 175 entries. Новый notice checkpoint `d859e6ce966c8e94346c0453d868ca3a697dc408` успешно собрал Windows bundle в run 51647607213. В реальном uploaded Windows archive artifact 17793342763 внутренний ZIP содержит 178 entries; подтверждены `THIRD_PARTY_NOTICES.txt` (48 325 bytes), `MICROSOFT_WEBVIEW2_LICENSE.txt` (1 514 bytes) и полный `PYINSTALLER_COPYING.txt` (33 252 bytes, Bootloader Exception + Apache License). Сборка закрепляет CPython 3.12.10, версии выбранных зависимостей и проверяет наличие `libffi-8.dll`; хеши copied notices проверяются на этапе сборки, а финальные пути/содержимое — в ZIP job. Browser E2E 51647607292 успешен. Mac desktop job `159645352510` в том же run завершился success. Свежий macOS artifact `17792614996` содержит 309 entries; проверены `THIRD_PARTY_NOTICES_MACOS.txt` (39 312 bytes), `MICROSOFT_WEBVIEW2_LICENSE.txt` (1 487 bytes) и `PYINSTALLER_COPYING.txt` (32 604 bytes, Bootloader Exception + Apache License). Выбранные notice checkpoints теперь проверены в обоих загруженных ZIP; полный inventory native/PYZ/frozen modules, PyInstaller hooks, macOS dynamic linkage и Windows VC++/UCRT runtime остаётся открытым. Подробности и ограничения — docs/DESKTOP_BUNDLE_INVENTORY_RU.md. Критерий полного inventory остаётся открытым.

**macOS static-linkage and CI boundary:** 66 Mach-O binaries in artifact 17792614996 were parsed: arm64 only, minimum macOS 11.0. Load commands identify OS-provided `libbz2`, `libffi`, `libz` and system frameworks, plus bundled Python/OpenSSL rpaths; no x86_64 slice was found. This is static metadata, not clean-device runtime validation or a full link map. Supply-chain run 51647613319 Mac SBOM/audit succeeded (19 components, 0 known vulnerabilities); the only outstanding job in CI run 51647607283 is targeted macOS Python retry `159986740404`, still queued. PYZ/frozen modules, runtime-hook provenance, static-linked component provenance, historical Actions logs and npm lockfile remain open.

**Windows PYZ/WebView follow-up (25.12.2026):** Desktop run 51755269475, job 159997435152, completed successfully on commit `572c389eb492996f0202e0232e3defa6d39aada2`. The freshly uploaded Windows archive (artifact 17836117386) contains 119 entries; ZIP integrity passed. PyInstaller verifier reported 673 PYZ modules and 4 runtime hooks. Manual inspection found no runtime copies of `webview/__pyinstaller`, PyInstaller, altgraph, macholib, pefile or pyinstaller-hooks-contrib. WebView2 assemblies and architecture loaders remain present, and the Windows third-party notice includes the MIT license for bundled setuptools 84.2.1. Browser E2E, Linux Python 3.11–3.14, Windows Python 3.12 and Sales Demo, Node/Python audits, Gitleaks and Windows desktop SBOM/audit passed. The updated macOS desktop job, macOS Python CI and macOS desktop SBOM/audit are queued; the current macOS packaging change is not yet verified in a final archive. Full native/runtime, frozen-module/hook, static-linked provenance, clean-device, historical log and npm lockfile gates remain open.


**Platform-specific verifier retry (25.12.2026):** commit `d7fa672f853bbc554028003cf0d920e1b45786a4` makes the runtime verifier reflect the actual frozen dependency set: Windows requires setuptools and its runtime hook; macOS does not. The first Mac app build reached the verifier but failed because the old shared check incorrectly required setuptools. The corrected desktop run 51756210454 has Windows success (artifact 17836714274; 112-entry inner ZIP, integrity pass, 673 PYZ modules and 4 Windows runtime hooks) while the corrected Mac job 160000465709 remains queued. CI run 51756210407 Linux/Windows matrix and Windows demo succeeded; Mac Python remains queued. Browser E2E 51756210448 succeeded. Supply-chain 51756210335 Node/Python/Gitleaks/Windows audit succeeded; Mac SBOM remains queued. **Do not mark Mac packaging complete until the updated archive is uploaded and inspected.**


### 2.4 Локальная история и Team API

- [ ] Проверить opt-in, metadata-only схему и запрет хранения filenames/SKU/cell values в локальной истории.
- [ ] Добавить backup/restore regression checks для любых будущих миграций.
- [ ] Не менять реальные базы пользователей в тестах.
- [ ] Team API держать отдельной alpha-веткой продукта: независимый multi-tenant security review, rate limits, backup/restore, monitoring, invitation delivery и retention jobs обязательны до реальных данных.

**Критерий:** нет открытых критических/высоких дефектов в поддерживаемом local workflow; все перечисленные границы имеют тесты или документированное ручное подтверждение. Team API оценивается отдельно.

## Этап 3. Архитектура и качество кода — поддерживать минимум 8/10

- [ ] Повторно построить карту зависимостей core → application → CLI/web/desktop → reports.
- [ ] Найти дублирование бизнес-логики и исправлять только подтверждённые случаи.
- [ ] Проверить границы модулей, ответственность функций, обработку исключений и типизацию.
- [ ] Проверить публичные функции, CLI options, exit codes, TOML profiles и report contracts.
- [ ] Проверить отсутствие циклических зависимостей между core/UI/Team API.
- [ ] Проверить install/build вне исходного checkout.
- [ ] Удалять устаревший код только после поиска всех ссылок и теста поведения.
- [ ] Не проводить массовый рефакторинг без отдельного плана, baseline тестов и небольших checkpoints.

**Критерий:** нет необъяснимого дублирования критической логики; архитектурные границы понятны; изменения малы, обратимо интегрируются и не ломают публичные контракты.

## Этап 4. Тестовая система и CI — поддерживать минимум 8/10

- [ ] Зафиксировать baseline полного CI и браузерного E2E на одном SHA.
- [ ] Добавить coverage reporting для критических модулей и установить реалистичный порог после измерения baseline; не подменять качество одной цифрой покрытия.
- [ ] Проверить ветви отказа: malformed input, size limits, ambiguous mapping, stale preview, formula cells, source mutation и cleanup.
- [ ] Для общих правил покрыть CSV и XLSX.
- [ ] Проверить повторяемость тестов и устранить flaky tests.
- [ ] Добавить тесты report contracts и privacy canaries.
- [ ] Проверить wheel, sdist, clean install, CLI, web app и опциональные extras.
- [ ] Настроить обязательные статус-проверки для main после проверки доступных GitHub настроек.
- [ ] Документировать исключения, если платформа или тест временно недоступны; не маскировать их.

**Критерий:** все обязательные jobs зелёные на актуальном main; высокорисковые ветви имеют регрессионные тесты; test coverage виден и объясним.

## Этап 5. Удобство пользователя — поднять до 8/10

### 5.1 Первый запуск и основные workflow

- [ ] Проверить установку/запуск на чистой Windows-системе.
- [ ] Проверить установку/запуск на чистой поддерживаемой macOS.
- [ ] Сократить количество решений, которые пользователь должен принять до первой проверки.
- [ ] Сделать назначение трёх workflow очевидным: аудит каталога, сравнение версий, проверка XLSX-шаблона.
- [ ] Объяснять каждую ошибку простым языком: что произошло, почему, что делать дальше.
- [ ] Сохранить возможность продвинутой настройки профилей, не перегружая начальный сценарий.

### 5.2 Доступность и реальные устройства

- [ ] Выполнить ручную keyboard-only проверку основных сценариев.
- [ ] Выполнить ручную screen-reader проверку на поддерживаемом браузере/ОС.
- [ ] Проверить узкие окна и touch-устройства.
- [ ] Подтвердить фокус, live-region, заголовки, labels, контраст и порядок tab.
- [ ] Сохранить автоматические axe проверки.

### 5.3 Наблюдение за пользователями

- [ ] Провести usability sessions с пятью независимыми тестировщиками, не превращая их в коммерческое предложение.
- [ ] Дать им выполнить основной workflow без пошаговой помощи.
- [ ] Измерить время до первого корректно понятого отчёта.
- [ ] Зафиксировать ошибки, остановки, непонятные сообщения и неверную интерпретацию результатов.
- [ ] Повторить критические сценарии после исправлений.

**Критерий:** минимум четыре из пяти тестировщиков самостоятельно завершают основной сценарий и правильно понимают ограничения результата; нет нерешённых критических блокеров.

## Этап 6. Распространение и готовность к пилотам — поднять до 8/10

- [ ] Создать reproducible Windows и macOS bundles из чистого commit.
- [ ] Проверить архивы на чистых системах, включая запуск, закрытие, повторный запуск и удаление.
- [ ] Проверить fallback через локальный browser launcher.
- [ ] Подготовить понятную инструкцию установки, обновления, диагностики и удаления.
- [ ] Определить формат пилотной версии и не называть unsigned bundle полноценным production installer.
- [ ] Добавить checksums к распространяемым артефактам.
- [ ] Подготовить воспроизводимый demo dataset и expected-results manifest.
- [ ] Подготовить образцы отчётов без клиентских данных.
- [ ] Подготовить FAQ, known limitations и security/data-handling notes.
- [ ] Обновить пилотный runbook и scorecard под фактическую версию.

**Критерий:** демонстрация повторяется из чистого checkout; установка проверена на чистых ОС; пакет артефактов и инструкции соответствуют действительному состоянию.

## Этап 7. Коммерческая готовность — поднять до 8/10

- [ ] Зафиксировать основной сегмент: агентства маркетплейсов и команды, регулярно работающие с несколькими каталогами.
- [ ] Описать покупателя, пользователя, момент возникновения проблемы и текущий альтернативный процесс.
- [ ] Сформировать одно главное обещание продукта, не обещая marketplace certification или гарантированное предотвращение ошибок.
- [ ] Разделить разовую проверку, настройку профилей, внедрение и сопровождение.
- [ ] Подготовить ценовые гипотезы и калькулятор себестоимости; не выдавать гипотезу цены за рыночную цену.
- [ ] Определить объём работ, сроки, результат, исключения и ответственность для каждого предложения.
- [ ] Подготовить шаблон коммерческого предложения и клиентского результата.
- [ ] Подготовить процедуру согласия на обработку данных, передачи/удаления файлов и безопасного канала обмена.
- [ ] Подготовить поддержку: приём проблемы, воспроизведение на synthetic fixture, исправление, выпуск и rollback.
- [ ] Проверить применимые юридические, налоговые и платёжные условия перед продажей в выбранной юрисдикции.
- [ ] Подготовить публичную страницу/витрину, screenshot/video demo и contact flow.
- [ ] Проверить, что MIT-лицензия не создаёт ложного обещания эксклюзивности кода: коммерческая ценность должна быть в услуге, профилях, внедрении, сопровождении и качестве процесса.

**Критерий:** можно принять запрос, квалифицировать задачу, рассчитать объём, письменно согласовать обработку данных, выполнить работу и передать понятный результат. Это готовность тестировать оплату, а не доказанный product-market fit.

## Этап 8. Финальный контрольный допуск

- [ ] Повторно провести аудит на актуальном main.
- [ ] Пересчитать все шесть оценок по QUALITY_GATES_RU.md.
- [ ] Заполнить evidence log: commit SHA, тесты, CI URLs, ручные проверки и reviewer.
- [ ] Подтвердить, что по каждому направлению оценка ≥8/10.
- [ ] Убедиться, что нет открытых P0/P1 проблем с потерей данных, безопасностью и корректностью результатов.
- [ ] Убедиться, что Team API не включён в обещания локального продукта.
- [ ] Получить отдельное подтверждение пользователя на переход к поиску партнёров.

**Только после этого начинается следующий этап: поиск 15–20 подходящих организаций и отбор трёх пилотных команд.**

## Правила изменения roadmap

- Не отмечать пункт выполненным до наличия воспроизводимого доказательства.
- Один логический change checkpoint за раз.
- Не менять приоритет ради новой идеи без фиксации причины.
- Если найден дефект сохранности или безопасности, остановить текущий этап и устранить его первым.
- После каждого checkpoint показать diff, тесты и остаточные риски; при пошаговом режиме ждать пользовательского «ок».


## Supply-chain evidence update — 25.12.2026

The corrected macOS packaging gate now has a fresh, downloaded and inspected artifact: desktop run [51756210454](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210454), artifact `17837939968`. The nested ZIP has 204 entries and passed integrity checks; the platform verifier reports 533 PYZ modules and 3 runtime hooks. Manual inspection confirms macOS WebView JS resources and notices are present, Windows WebView2/JAR resources are absent, and all 65 Mach-O files are arm64 with minimum macOS 11.0. The archive is not an Intel/universal build, and clean-device launch, Developer ID signing and notarization are not established.

The macOS Python CI retry passed 335 tests with one Starlette/httpx deprecation warning (CI run 51756665483). The macOS desktop CycloneDX SBOM/audit passed (supply run 51756665492): 19 components, 20 dependency relationships, 19 pip-audit dependencies and zero known vulnerabilities. The same run passed Python audit/SBOM, Windows desktop SBOM, Node audit and Gitleaks; Browser E2E run 51756665486 passed 10 tests. Linux Python 3.11–3.14, Windows Python 3.12 and Windows Sales Demo passed.

**Priority decision:** close only the targeted corrected macOS build/verifier/selected-notice and current CI/SBOM sub-gates. Do not mark the overall P1.5 supply-chain milestone, full archive/legal inventory, clean-device acceptance or Stage 6 distribution readiness as complete. Remaining P1.5 work includes full native/runtime/PYZ/hook provenance and licensing, Windows VC++/UCRT and exact libffi provenance, macOS static-linked component provenance, historical Actions log/archive coverage and the Node lockfile. Release readiness additionally requires clean Windows/macOS device checks and proper macOS signing/notarization.

The automated build/test/artifact process and documentation update did not alter customer/source CSV/XLSX files, profiles or local SQLite history. No legal sign-off is implied.


## Native/runtime provenance checkpoint — 25.12.2026

On code checkpoint `33d711d103b613cb07e1a5ffb0239792bc8a2391`, both platform desktop builds and their final archive checks passed. Fresh artifacts were downloaded and inspected:
- Windows artifact `17839924858`: inner ZIP 112 entries; 60 DLL, 19 PYD and 1 EXE. The three CPython binary-dependency files `libffi-8.dll`, `libcrypto-3.dll` and `libssl-3.dll` now have pinned SHA-256 values matched to the upstream CPython binary-dependency tags; libffi MIT text is included in the final Windows notice.
- macOS artifact `17840949994`: inner ZIP 204 entries; 65 Mach-O files, all arm64, minimum macOS 11.0. The macOS notice no longer claims WebView2 is bundled, and the final ZIP contains no Windows/Android WebView payload.

Current CI run 51767284140: all eight jobs passed; macOS Python CI had 335 passed and one Starlette/httpx deprecation warning. Browser E2E run 51767283863: 10 passed. Supply run 51767284064: Windows desktop SBOM/audit, Python audit/SBOM, Node audit and Gitleaks passed; macOS desktop SBOM job `160036160624` remains queued.

**New release blocker:** the Windows archive contains `ucrtbase.dll`, 42 app-local API-set forwarders and `VCRUNTIME140.dll` / `VCRUNTIME140_1.dll`. File metadata shows VCRUNTIME product version 14.42.34438.0; PE linker minor versions are 14.43 for `python312.dll` and several extensions, and 14.51 for `FluxusLima.exe`. The PE linker field does not prove which toolset version produced each binary, but the relationship must be verified against Microsoft's rule that the deployed VC++ Redistributable be at least as new as the actual build tools. Microsoft also lists the 14.42 branch support end date as 14 July 2026. Do not mark the Windows runtime/legal packaging gate closed until the exact build provenance, servicing status and redistribution rights are checked. The Microsoft UCRT guidance also says Windows 10/11 use the system UCRT even when an app-local copy is present, and that local deployment is not recommended.

Remaining P1.5 work: Windows UCRT/API-set/VC runtime source and licensed redistribution path; validate toolset/runtime compatibility; full native/PYZ/hook licensing and provenance; macOS static-linked SQLite/liblzma source provenance; historical GitHub Actions log archives; Node lockfile. Distribution readiness still additionally needs clean Windows/macOS device checks and proper macOS Developer ID signing/notarization.

Detailed evidence and official Microsoft references are recorded in [DESKTOP_BUNDLE_INVENTORY_RU.md](DESKTOP_BUNDLE_INVENTORY_RU.md) and [CHANGE_PLAN_P1_5_SUPPLY_CHAIN_RU.md](CHANGE_PLAN_P1_5_SUPPLY_CHAIN_RU.md). P1.5 remains open; quality scores are not raised by this packaging checkpoint alone.


## Windows VC runtime remediation — 25.12.2026

Windows desktop now builds with CPython 3.14.11 x64; macOS remains on CPython 3.12.10. The new Windows archive [artifact 17843717566](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51773719026) was downloaded and inspected: outer ZIP SHA-256 `1b0d0741ca7d4432e54830c3869cbf0ba07b218e19ca39842c40506e58c5345c`, inner ZIP SHA-256 `1127ebffc7ab1a3da13f4ac61facfaa711b4582c8dc5f5d66ee98531ff775683`, 113 entries, ZIP integrity passed. Frozen verifier: 712 PYZ modules and 4 runtime hooks.

The prior runtime mismatch is technically resolved for the inspected Windows binaries: the Python runtime and native extensions report PE linker 14.44, the Fluxus Lima launcher reports 14.51, and both app-local VCRUNTIME DLLs are version 14.51.36247.0 with exact SHA-256 pins in the CI probe and build script. Python 3.14.11 uses OpenSSL 3.5.10 and SQLite 3.50.4; the notice also includes zlib-ng 2.2.5 and zstd 1.6.0 licensing. The official Microsoft guidance requires a v14 Redistributable at least as recent as the MSVC Build Tools used and recommends the latest supported v14 runtime.

Current CI run 51773719014: Windows Python 3.14.11 passed 335 tests with one Starlette/httpx deprecation warning; Windows Python 3.12 and Linux Python 3.11–3.14 passed. The Mac Python 3.12 job was queued at the last status check. Browser E2E run 51773719008 passed 10 tests. Supply run 51773719054 passed both Windows/macOS desktop SBOM/audits, Python audit/SBOM, Node audit and Gitleaks.

**Remaining Windows blocker:** the final ZIP still contains `ucrtbase.dll` and 42 app-local API-set forwarder DLLs. Their exact source and redistribution rights must be established, and the project must decide whether to remove local UCRT/API-set payloads after a clean Windows 10/11 launch check. Microsoft's documentation says Windows 10/11 use the system UCRT even when an app-local copy exists and that app-local deployment is not recommended. The VCRUNTIME redistribution terms also require review. P1.5 remains open for these legal/provenance checks, complete native/PYZ/hook inventory, macOS static-link provenance, historical Actions log archives, Node lockfile, clean-device acceptance and macOS signing/notarization.

Detailed evidence is in [DESKTOP_BUNDLE_INVENTORY_RU.md](DESKTOP_BUNDLE_INVENTORY_RU.md) and [CHANGE_PLAN_P1_5_SUPPLY_CHAIN_RU.md](CHANGE_PLAN_P1_5_SUPPLY_CHAIN_RU.md). Do not raise quality scores or mark partner readiness on the basis of this runtime checkpoint alone.


## Контрольная точка 25.12.2026 — Windows desktop runtime

- [x] Исправленный Windows desktop archive собран, загружен, скачан и проверен по SHA-256; ZIP integrity passed.
- [x] PyInstaller verifier: 712 PYZ modules, 4 runtime hooks; build-only hook packages excluded.
- [x] CPython 3.14.11 / VCRUNTIME 14.51.36247.0 и связанные notice guards прошли Windows build.
- [ ] UCRT/API-set provenance and redistribution terms: still open. The archive contains `ucrtbase.dll` version 10.0.26100.1742 and 42 Microsoft ApiSet Stub DLLs of the same version; exact source path not yet proven.
- [ ] Run clean Windows 10/11 install/launch/use/uninstall acceptance before deciding whether local UCRT/API-set files can be removed.
- [ ] Wait for current-SHA macOS desktop and CI jobs; do not mark them successful while queued.

Evidence: [Desktop 51774548748](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548748), artifact 17844303015. Full hashes and remaining limits are recorded in [DESKTOP_BUNDLE_INVENTORY_RU.md](DESKTOP_BUNDLE_INVENTORY_RU.md) and [CHANGE_PLAN_P1_5_SUPPLY_CHAIN_RU.md](CHANGE_PLAN_P1_5_SUPPLY_CHAIN_RU.md). This checkpoint does not change any of the six 8/10 readiness scores.


## Windows UCRT/API-set source hash checkpoint — 25.12.2026

On code checkpoint `7ad260a8740d506c7bcaed4f422135f60f97ef84`, Desktop bundles [run 51837831566](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51837831566) completed successfully on both Windows and macOS. The Windows artifact `17867634410` was downloaded and inspected: the nested ZIP contains 114 entries, and the archived runtime inventory was parsed and verified.

The PyInstaller-resolved UCRT source is the Temurin JDK toolcache path. The UCRT source SHA-256 matches the bundled UCRT. The new API-set audit found **42/42** same-name source files beside that UCRT and verified exact SHA-256 equality for all 42; there are no missing candidates or hash mismatches. The Windows inventory contains 61 PE files. No runtime files were removed or replaced.

This closes the immediate CI source-directory/hash-comparison sub-checkpoint. It does **not** close the legal redistribution gate: exact Windows SDK 10.0.26100.1742 Redist files have not yet been independently downloaded and hash-compared, and the applicable Microsoft REDIST/license terms have not yet been retained. A clean Windows 10/11 acceptance test is also still required before deciding whether app-local UCRT/API-set files should remain.

On the same SHA, CI [run 51837831552](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51837831552) and Browser E2E [run 51837831545](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51837831545) succeeded. Supply-chain [run 51837831689](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51837831689) was still queued at the last status check and is not counted as passed.

**P1.5 remains open.** Continue with exact SDK/REDIST provenance and licensing, then the remaining native/PYZ/runtime-hook and macOS static-link provenance, historical Actions log coverage, and Node lockfile. No six-dimension quality score is changed by this checkpoint.


## Preliminary Microsoft REDIST filename cross-check — 25.12.2026

A comparison of the 42 API-set DLL filenames in the inspected Windows archive against Microsoft's currently published x64 UCRT REDIST list (the page says it was updated 2024-10-21) found **38 listed names and 4 names not present in that online list**: `api-ms-win-core-fibers-l1-1-0.dll`, `api-ms-win-core-fibers-l1-1-1.dll`, `api-ms-win-core-kernel32-legacy-l1-1-1.dll`, and `api-ms-win-core-sysinfo-l1-2-0.dll`. The bundled `ucrtbase.dll` filename is present in the published x64 UCRT list. Microsoft's SDK license terms make redistribution subject to the applicable REDIST list and license conditions.

This is a **preliminary filename-only cross-check**, not a legal conclusion: the public list predates the identified SDK/DevKit version. The exact SDK 10.0.26100.1742 installer/package contents and applicable version-specific `Redist.txt`/license terms still need to be obtained and checked, especially for the four exceptions. Do not remove or approve any DLL based on this comparison alone.

References: [Microsoft Windows SDK REDIST list](https://learn.microsoft.com/en-us/legal/windows-sdk/redist), [Windows SDK license terms](https://learn.microsoft.com/en-us/legal/windows-sdk/license), and [UCRT deployment guidance](https://learn.microsoft.com/en-us/cpp/porting/upgrade-your-code-to-the-universal-crt).

**P1.5 remains open.** The next subtask is to inspect the exact SDK 10.0.26100.1742 package and its own redistribution metadata, then decide the compliant packaging strategy. No product files were changed by this audit.


## Exact Windows SDK UCRT provenance and REDIST review — 26.12.2026

Windows SDK 10.0.26100.1742 was downloaded from the Microsoft archive using its versioned installer. The bootstrapper signature is valid and the signer is Microsoft Corporation. A full offline layout (291 files, 93 MSI, 195 CAB) was created on a disposable GitHub runner without installing/upgrading the runner's existing SDK. The UCRT Redistributable MSI was administratively extracted without installing product features.

The exact extracted x64 UCRT payload is byte-identical to the files in the Fluxus Windows bundle:
- 43 expected files (ucrtbase.dll + 42 API-set DLLs).
- 43/43 SHA-256 matches; zero mismatches; zero missing files.
- All extracted files report ProductVersion 10.0.26100.1742.

Evidence: [Windows SDK REDIST audit run 51902359523](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51902359523), artifact [17894715404](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51902359523/artifacts/17894715404), code checkpoint aca0b68094a295cb7b2ca7b7c609de6b0c27b7bf. Detailed hashes and extraction metadata are in DESKTOP_BUNDLE_INVENTORY_RU.md.

**Technical source-provenance sub-checkpoint: closed.** The Temurin JDK directory was the immediate staging location used by PyInstaller; the actual binary content matches the corresponding Microsoft SDK UCRT Redist MSI.

**Legal redistribution sub-checkpoint: still open.** No separate Redist.txt or license/notice document was found in the SDK offline layout or the three extracted MSI trees. Microsoft's published SDK license terms grant redistribution for code listed in REDIST.TXT / the published REDIST list and impose additional conditions: https://learn.microsoft.com/en-us/legal/windows-sdk/license. The current published x64 UCRT REDIST list (updated 2024-10-21) includes ucrtbase.dll and 38/42 API-set names, but omits four bundled names: api-ms-win-core-fibers-l1-1-0.dll, api-ms-win-core-fibers-l1-1-1.dll, api-ms-win-core-kernel32-legacy-l1-1-1.dll, api-ms-win-core-sysinfo-l1-2-0.dll. These files are present in the exact SDK MSI and hash-match the bundle, but their presence alone is not redistribution permission.

**Decision:** do not approve release of the full app-local UCRT/API-set payload until Microsoft provides written clarification or an applicable version-specific redistribution grant for the four unlisted API-set DLLs. Do not remove or replace files before dependency review and clean Windows 10/11 acceptance tests. No runtime files were changed and none of the six readiness scores is raised by this checkpoint.


### Isolated UCRT pruning smoke — 27.12.2026

A diagnostic now inspects PE import tables and tests an isolated temporary copy of the Windows bundle. In run 52074215058 (Windows job 161015733492), all 61 PE files were inspected. The four API-set DLLs without a public REDIST listing are imported only by the bundled ucrtbase.dll; no other PE directly imports them and no bundled PE directly imports ucrtbase.dll.

A temporary copy of the bundle was made, and only ucrtbase.dll plus the four disputed API-set DLLs were removed from that copy. Both baseline and pruned copies passed FluxusLima.exe --version and --help (exit code 0). The original bundle was not modified. The diagnostic artifact is 17961836238.

**Interpretation:** this supports the hypothesis that the app-local UCRT copy and its four disputed forwarders are unnecessary for the tested command-line startup on the current GitHub-hosted Windows runner. Microsoft's documentation also states that Windows 10/11 always use the system-directory UCRT, even if an app-local copy is present: https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment.

**Still open:** this was not a full GUI/WebView launch and not a clean Windows 10/11 device matrix. Do not remove files from the production bundle yet. Next checkpoint: run the actual desktop process from the pruned temporary copy and verify the loopback UI endpoint; then obtain clean Windows 10/11 acceptance evidence before changing the release package. No readiness score changes.


### Full desktop process test with the five-file UCRT set absent — 27.12.2026

The audit was extended beyond CLI startup. In [Desktop bundles run 52074471856](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52074471856), Windows job 161016540239, the real frozen desktop process was launched from both the original bundle and a temporary copy with app-local ucrtbase.dll plus the four disputed API-set DLLs removed.

Both runs:
- passed --version and --help;
- kept the desktop process alive;
- served the actual local UI at 127.0.0.1 with HTTP 200 and text/html;
- loaded ucrtbase.dll from C:\Windows\System32\ucrtbase.dll.

Static PE import analysis of all 61 bundled EXE/DLL files also confirmed that the four disputed DLLs are imported only by the bundled ucrtbase.dll. The original bundle was not modified. Evidence artifact: [17961502611](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52074471856/artifacts/17961502611).

**Assessment:** the five-file app-local UCRT set is not needed for the tested full desktop startup/UI path on the hosted Windows runner. This aligns with Microsoft's documented behavior that Windows 10/11 always use system UCRT, even if an app-local copy is present.

**Still open:** no clean consumer Windows 10/11 device matrix has been run. Keep the current production bundle unchanged until acceptance on clean Windows 10 and Windows 11 devices/builds and final archive review. Do not mark the licensing exception as legally resolved; the safer route may be to stop redistributing the entire app-local UCRT set rather than attempt to redistribute the four unlisted files. No readiness score changes.

### Desktop UCRT pruning follow-up — 27.12.2026 (commit 950bfa6)

The audit now covers the full frozen desktop process, not only CLI startup. Desktop workflow [52088698891](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891), Windows job 161062066972, completed successfully. Audit artifact [17967960774](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891/artifacts/17967960774) was downloaded and inspected.

- Static PE import analysis: 61 files, no import errors. The four disputed API-set DLLs are imported only by _internal/ucrtbase.dll; no bundled PE directly imports ucrtbase.dll.
- Baseline bundle and isolated temporary copy without the five-file UCRT set both passed --version and --help.
- Both actual desktop processes stayed alive and served the loopback UI with HTTP 200 (text/html).
- Both processes loaded ucrtbase.dll from C:\Windows\System32\ucrtbase.dll.
- Only the five expected files were removed from the temporary copy; the original build bundle was not modified.

The current Windows release artifact [17967382340](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891/artifacts/17967382340) was also downloaded and inspected: nested ZIP has 114 entries, ZIP integrity passes, and all five app-local UCRT/API-set files remain present. Thus the production packaging is unchanged.

**Interpretation and boundary:** this is strong hosted-runner evidence that the five-file app-local set is unnecessary for the tested desktop startup/UI path. It is not a clean consumer Windows 10/11 device matrix and is not legal approval. Do not remove the files from production packaging until clean-device acceptance and final archive review.

Current-SHA checks: Browser E2E [52088698944](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698944) succeeded. Windows CI jobs, Windows desktop bundle, Windows/Python/Node SBOM audits and Gitleaks succeeded. macOS Python CI, macOS desktop bundle and macOS SBOM remain queued at this checkpoint; the overall workflows are not marked complete. The prior CI Ruff failure was ISC004 in the new audit script and was corrected in commit 950bfa6.

No customer/source CSV/XLSX files, profiles or local SQLite history were changed.
