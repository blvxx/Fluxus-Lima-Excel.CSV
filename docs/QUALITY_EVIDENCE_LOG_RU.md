# Fluxus Lima — журнал доказательств качества

Этот файл хранит не обещания, а проверяемую историю готовности. Обновляйте его после контрольных аудитов и крупных checkpoints.

## Предварительная базовая оценка

Дата: 2026-12-24.  
Источник: экспертный обзор репозитория и доступных документов/CI.  
Статус: ориентировочные оценки, не независимая сертификация.

| Направление | Стартовая оценка | Цель | Статус подтверждения |
|---|---:|---:|---|
| Архитектура и качество кода | 8/10 | ≥8/10 | Требуется повторная оценка по критериям |
| Безопасность локальной обработки | 8/10 | ≥8/10 | Требуется повторная оценка и закрытие privacy gaps |
| Автоматические тесты и CI | 9/10 | ≥8/10 | Последние доступные CI/E2E были зелёными; повторить на актуальном SHA |
| Удобство обычного пользователя | 6/10 | ≥8/10 | Требуются ручные и независимые usability sessions |
| Готовность к пилотам | 7/10 | ≥8/10 | Требуется clean-device acceptance и готовый demo package |
| Коммерческая готовность | 4/10 | ≥8/10 | Требуется завершённая упаковка предложения и процесса обслуживания |

Последний проверенный в предварительном аудите main commit: b05481b291c839f73314b23bd2809e9f481133af. Перед использованием этого значения как baseline проверить актуальный main.

## Журнал контрольных аудитов

Добавляйте строку на каждый новый полный аудит.

| Дата | Main commit SHA | Направление | Оценка | Доказательства / CI URL | Недостающие критерии | Reviewer |
|---|---|---|---:|---|---|---|
| 2026-12-24 | b05481b291c839f73314b23bd2809e9f481133af | Первичная оценка всех направлений | См. таблицу выше | Репозиторий, docs/PROJECT_AUDIT.md, CI run 51087078176, Browser E2E run 51087078117 | См. ROADMAP_8_OF_10_RU.md | Предварительный экспертный обзор |
| 2026-12-24 | 0bda7cc7593b1d850366f2d36ae1b91766b20509 | P1.1 — обезличивание имён файлов и путей в отчётах/ошибках | Checkpoint пройден; общий балл безопасности не пересчитывался | [CI run 51591992213 — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51591992213); [Browser E2E 51591992134 — success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51591992134); filename-canary regression tests | P1.2 — числовые форматы и локаль; остальные пункты безопасности остаются в roadmap | Ревью изменения + автоматические проверки |
| 2026-12-24 | 54b623ca88ad731dddb00efc234781764c8edcf1 | P1.2 — детерминированная интерпретация чисел и локаль | Функциональный checkpoint пройден; общие шесть оценок не пересчитывались | Feature SHA `de8fe415b9da6a8f4ad48dae5304632d9a287c17`: [полный CI success, включая macOS](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092120), [Browser E2E success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51599092015). Follow-up SHA `54b623ca88ad731dddb00efc234781764c8edcf1`: [Linux Python 3.11–3.14, Windows Python 3.12 и Windows demo success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737103), [Browser E2E success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51600737063); повторный macOS job отменён до выполнения шагов. Follow-up SHA изменил только тесты и документацию, не функциональный код | Общий CI baseline на одном актуальном SHA остаётся отдельной задачей этапа 4; не выдавать отменённую macOS job за успешную | Ревью изменения + автоматические проверки |
| 2026-12-24 | 696a3e747d021d922c6fab6ff9918fc2bda3ddd3 | P1.3 — file boundaries and temporary upload safety | Implementation complete; awaiting current-SHA macOS job | [CI run 51611032996](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51611032996): Linux Python 3.11–3.14, Windows Python 3.12 and Windows sales demo success; Python 3.14: 325 passed, Ruff all checks passed. [Browser E2E 51611032894 success](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51611032894). macOS job queued, not a pass. Regression coverage: malformed CSV, worksheet relationship traversal, shared strings limit, extreme row/column dimensions, temp-dir cleanup on success/error/KeyboardInterrupt, upload filename isolation, unchanged source bytes | macOS current-SHA CI not yet executed; abrupt OS-level kill may prevent process cleanup callbacks and is not claimed as guaranteed cleanup | Review + automated tests |
| 2026-12-24 | a46109b85579813bc8484e8b1a4445f3bf2ff0fe | P1.3 follow-up + P1.4 — graceful upload shutdown and local HTTP/browser boundary | Implemented; all executed Linux/Windows and browser checks passed; macOS pending | [CI 51614836410](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51614836410): Linux Python 3.11–3.14, Windows Python 3.12 and Windows demo success; Python 3.14: 334 passed, Ruff all checks passed. [Browser E2E 51614836285](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51614836285): 10 passed including malicious CSV-header DOM-XSS regression and axe scans. [Desktop 51614836496](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51614836496): Windows bundle success; macOS bundle queued. CI Mac job also queued. | Current-SHA Mac CI and Mac bundle not executed; no public/LAN API; POST without same-origin Origin is now rejected; forced OS kill/power failure cannot guarantee cleanup | Review + automated tests |
| 2026-12-24 | 5b9b17815e0238119e2acf01c7ae37bef1a36fa3 | P1.3/P1.4 final test-only follow-up — duplicate Host/Origin/token headers | Linux/Windows CI and Browser E2E pass; macOS pending | [CI 51615861029](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615861029): Linux Python 3.11–3.14 and Windows Python 3.12 plus Windows demo success; Python 3.14 335 passed, Ruff pass. [Browser E2E 51615860973](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51615860973): 10 passed. Duplicate Host/Origin/token header raw-HTTP tests included in the 335 Python tests. macOS CI queued; macOS bundle remains queued from run 51614836496. | macOS current SHA and macOS desktop artifact still not executed; no queued status counted as success | Review + automated tests |

## Журнал изменений, влияющих на качество

| Дата | Commit SHA | Изменение | Какие критерии затронуты | Тесты | Итог / rollback |
|---|---|---|---|---|---|
| 2026-12-24 | 0bda7cc7593b1d850366f2d36ae1b91766b20509 | Стандартные отчёты и file-validation errors больше не раскрывают оригинальные имена файлов/локальные пути; добавлены canary-тесты и privacy contracts | Приватность, report contract, обработка ошибок | CI: 7/7 jobs success (Python 3.11–3.14 Linux, Python 3.12 Windows/macOS, Windows demo, Team container); Browser E2E success | Публикаций релизов не было; исходные каталоги и локальная история не затрагивались | Откат — только отдельными revert commits, не переписыванием истории |
| 2026-12-24 | 54b623ca88ad731dddb00efc234781764c8edcf1 (feature baseline: de8fe415b9da6a8f4ad48dae5304632d9a287c17) | Добавлены безопасный Decimal parser, неоднозначность числовых строк, настройки разделителей в профиле v2, совместимость с v1 и расширенная матрица регрессионных тестов | Корректность чисел, совместимость профилей, audit/comparison/template report contracts | Feature baseline: полный CI и Browser E2E success, включая macOS. Follow-up: расширенные Linux/Windows тесты и Browser E2E success; macOS job отменена до шагов. Ссылки указаны в журнале контрольных аудитов выше | Исходные CSV/XLSX и локальная история не изменялись; миграций persistent data нет; полный CI baseline на одном SHA остаётся в этапе 4 | Откат — только отдельными revert commits, не переписыванием истории |
| 2026-12-24 | 696a3e747d021d922c6fab6ff9918fc2bda3ddd3 (feature start: c45f758c9fb16456c0bcf7c88028ad8e9ab3c44d) | Включён strict CSV parsing; установлен per-part cap для xl/sharedStrings.xml; ранний guard declared worksheet max_row; per-request TemporaryDirectory выделен в lifecycle helper | Malformed input, ZIP/resource limits, archive path boundaries, source immutability, upload isolation and temporary cleanup | Current SHA CI: Linux Python 3.11–3.14 and Windows Python 3.12 plus Windows demo success; Browser E2E success. macOS remains queued. See audit row above for links and exact limitations | Никакие пользовательские файлы, SQLite history или профили не менялись; принудительное завершение ОС не даёт гарантии выполнения cleanup callbacks | Откат — только отдельными revert commits, не переписыванием истории |
| 2026-12-24 | a46109b85579813bc8484e8b1a4445f3bf2ff0fe | Graceful local server shutdown drains active request workers; POST requires single same-origin Origin and session token; rejects ambiguous Host/Content-Length and Transfer-Encoding; removes final HTML insertion sink; aligns response security headers | Request boundary, CSRF, HTTP framing, DOM-XSS, response headers, log privacy, graceful temp cleanup | CI 51614836410: Linux Python 3.11–3.14, Windows Python 3.12 and Windows demo success; 334 tests on Python 3.14; Ruff pass. Browser E2E 51614836285: 10 passed including XSS and axe checks. Windows desktop bundle 51614836496 success. macOS checks remain queued. | User CSV/XLSX and persistent history untouched. POST without Origin is intentionally no longer supported; API stays loopback-only and UI-internal. | Rollback only by revert commit; no history rewrite |
| 2026-12-24 | 5b9b17815e0238119e2acf01c7ae37bef1a36fa3 | Добавлены raw-HTTP регрессии на дублирующиеся Host, Origin и session token заголовки | Защита HTTP parser boundary and anti-spoofing | CI 51615861029: 335 passed on Python 3.14; Linux 3.11–3.14, Windows 3.12 and Windows demo green. Browser E2E 51615860973 10 passed. macOS still queued. | Test-only change; no user/persistent data changed | Rollback only by revert commit |

## Правила ведения

- Не менять старые записи задним числом; добавлять новую строку аудита.
- Не ставить оценку на основании количества функций или одного успешного CI run.
- Ссылка должна вести на конкретный commit, run, test report или протокол ручной проверки.
- Для ручной проверки указывать ОС, браузер, версию приложения, сценарий и результат.
- Если критерий не проверен, писать «не подтверждено».
- Финальный Partner Ready gate фиксировать отдельной записью со всеми шестью оценками и reviewer.
