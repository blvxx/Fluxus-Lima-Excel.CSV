# Политика зависимостей и цепочки поставки Fluxus Lima

**Область действия:** локальные CLI/browser/desktop-компоненты и optional extras репозитория. Team API остаётся отдельной alpha-частью и не становится production-ready из-за прохождения этого аудита.

## 1. Автоматический контроль зависимостей

Workflow .github/workflows/supply-chain.yml запускается при push в main, pull request, вручную и еженедельно.

**Python — все extras**
- Проверяются dev, cloud, desktop и desktop-build в отдельном виртуальном окружении; в проверенном запуске pip-audit обработал 72 внешние зависимости и сообщил No known vulnerabilities found.
- CycloneDX 1.6 SBOM all-extras содержит 72 компонента.
- Локальный дистрибутив fluxus-lima удаляется из временного окружения только после генерации SBOM; поэтому приватный проект не отправляется на поиск в публичном PyPI и не исключаются его сторонние зависимости.
- pip-audit --strict проваливает job при известной advisory или ошибке аудита.
- Версии installer tooling закреплены: pip 26.3.1, pip-audit 2.10.1, cyclonedx-bom 7.6.0. Pip закрепляется как в base runner, так и в каждом venv. Это устраняет расхождение, обнаруженное на Windows: встроенный в runner pip 25.0.1 сам содержал 12 advisory-записей; после обновления временного окружения до 26.3.1 desktop audit прошёл без известных уязвимостей.
- Отдельный Windows desktop build audit на SHA 27561f48b93102eb8792393e507b2f39d80e4d56 проверил 18 пакетов из desktop extras, 0 известных уязвимостей. SBOM Windows содержит 18 компонентов.
- macOS desktop build audit запускается отдельной matrix job с теми же extras, но job на момент записи остаётся в очереди; macOS результат не подтверждён.

**Node — Browser E2E**
- Проверяются разрешённые npm-зависимости Playwright/axe.
- Установка выполняется с npm install --ignore-scripts; затем npm audit --audit-level=high блокирует High/Critical advisory.
- На проверенном запуске npm audit отчёт содержит 5 зависимостей и 0 уязвимостей всех уровней: info, low, moderate, high и critical.
- В репозитории пока нет коммитнутого package-lock.json. CI создаёт временное дерево зависимостей и проверяет именно его; между запусками разрешённые транзитивные версии могут изменяться. Это полезный текущий аудит, но не полностью воспроизводимая фиксация Node dependency tree.

## 2. Политика устранения уязвимостей

1. Любой Critical/High advisory блокирует соответствующую проверку и слияние изменений, затрагивающих эту зависимость, пока риск не устранён или не оформлено отдельное обоснованное исключение.
2. Medium/Low advisory обязательно разбираются: определить затронутый компонент, доступный путь выполнения, наличие исправления и влияние на поддерживаемые workflow.
3. Предпочитать минимальное исправление в пределах совместимых версий; не обновлять весь стек без необходимости.
4. После обновления выполнить полный применимый CI, focused regression tests и Browser E2E, если затронут browser workflow.
5. Не игнорировать advisory молча. Исключение должно содержать идентификатор CVE/GHSA/OSV, затронутую версию, обоснование, компенсирующую меру, владельца и дату повторной проверки.
6. Dependabot создаёт PR-предложения; автоматического слияния нет. Каждый PR проверяется CI и человеком.

## 3. GitHub Actions и разрешения

- На SHA 27561f48b93102eb8792393e507b2f39d80e4d56 все внешние uses: во всех пяти workflow закреплены полным 40-символьным commit SHA; плавающих тегов не осталось.
- Используются Actions на Node 24 runtime: checkout v6, setup-python v6, setup-node v7, upload-artifact v6 и download-artifact v7. Читаемая версия указана в комментарии рядом с SHA.
- Dependabot еженедельно проверяет pip, npm, GitHub Actions и Docker references.
- Базовые test/build/audit workflows получают только contents: read.
- contents: write остаётся только в отдельном publish job workflow релиза, где это право нужно для публикации. Supply-chain и secret-scan jobs write-доступ не получают.
- Checkout использует persist-credentials: false, когда шагам не нужен Git write.
- Обновление Actions выполняется через PR Dependabot и обычный CI; новый плавающий тег не добавляется.

## 4. Секреты и Git-история

- Gitleaks запускается из официального контейнера, закреплённого по image digest.
- Проверяется доступная полная Git-история (--all) и актуальное дерево файлов.
- Репозиторий монтируется read-only; контейнер сканирования запускается без сети и без GitHub token/других credentials.
- В артефакт и workflow output попадают только метаданные возможной находки (rule ID, путь, commit и строка), без секрета или совпавшего фрагмента.
- На SHA 27561f48b93102eb8792393e507b2f39d80e4d56 Gitleaks просканировал 764 коммита и текущее дерево: no leaks found; оба redacted summary-файла пустые.
- Исторический тест содержал демонстрационный 32-символьный hex sentinel для TEAM_FILE_FINGERPRINT_SECRET, не связанный с реальной учётной записью. Текущий тест заменён на низкоэнтропийное фиктивное значение ("x" * 40). Узкое исключение в .gitleaks.toml действует только при одновременном совпадении прежнего точного значения и пути tests/test_cloud_settings.py; другие значения, файлы и правила оно не исключает.
- Если новая находка похожа на действующий ключ, считать его скомпрометированным: владелец отзывает/ротирует ключ и проверяет его использование. Удаление из Git history — отдельная согласованная операция, не обычный cleanup commit.
- Gitleaks не сканирует архивы старых GitHub Actions logs, внешние системы хранения и артефакты, которые не входят в Git-историю. Для них остаётся отдельная административная проверка.

## 5. SBOM, Windows archive inventory и лицензии desktop

### 5.1 SBOM окружения сборки

- Общая CycloneDX SBOM all-extras содержит 72 компонента; в неё входят зависимости optional extra cloud и инструменты разработки.
- Отдельная Windows desktop build SBOM содержит 18 компонентов из desktop extras; отдельный Windows pip-audit проверил 18 пакетов и не нашёл известных уязвимостей.
- Отдельная macOS desktop build SBOM и audit настроены в matrix job, но её runner остаётся queued. macOS package list и audit status пока не подтверждены.
- psycopg и psycopg-binary с metadata LGPL-3.0-only присутствуют в общей SBOM из-за extra cloud, но отсутствуют в Windows desktop build SBOM. Их не следует автоматически считать компонентами local desktop build.

### 5.2 Фактические desktop bundles Windows/macOS и выбранные notices

- Проверен sample artifact fluxus-lima-Windows из Desktop build run 51620539849, commit сборки 87e15bfc9f4352fdb72dd666f2ac8fd5535e1d2f. Внутренний FluxusLima-windows-x64.zip содержит 175 entries.
- В bundle присутствуют каталоги модулей pythonnet и clr_loader, Python 3.12 runtime, libssl-3.dll, libcrypto-3.dll, libffi-8.dll, sqlite и Windows runtime/API DLL.
- License-like files обнаружены для Bottle 0.13.5, PyWebView 6.2.1 и vendored importlib_metadata внутри setuptools. Отдельных license/notice files для Python.NET и clr_loader в inspected archive не обнаружено, хотя сами модули присутствуют.
- Python.NET 3.2.1 — MIT; upstream license прямо требует включать copyright notice и permission notice. clr_loader 0.3.1 не содержит SPDX license string в SBOM, но исходный LICENSE upstream tag v0.3.1 содержит MIT и также требует сохранять notices.
- Это предварительная инвентаризация одного Windows artifact, не полная SBOM архива и не legal sign-off. Отдельно требуется проверить license/notice obligations системных и native components и фактический macOS artifact.
- Подробная запись осмотра: docs/DESKTOP_BUNDLE_INVENTORY_RU.md.

### 5.3 Build tools и license metadata

- PyInstaller 6.22.3 имеет metadata GPL-2.0-only. Официальная документация PyInstaller описывает exception, позволяющее упаковывать коммерческие приложения из собственного исходного кода; готовый bundle может распространяться под лицензией приложения при соблюдении лицензий его зависимостей. Изменённые исходники самого PyInstaller остаются под GPL.
- pyinstaller-hooks-contrib 2026.11 имеет смешанную лицензионную картину: стандартные hooks/files — GPL-2.0-or-later, runtime hooks в _pyinstaller_hooks_contrib/rthooks — Apache-2.0. Exception PyInstaller нельзя автоматически распространять на все hooks. Перед релизом нужно установить, какие конкретные hooks/files вошли в фактический Windows/macOS bundle.
- docutils находится в dev/build окружении, но не в Windows desktop build SBOM; его upstream сообщает, что большинство файлов Docutils находится в public domain, с перечисленными исключениями.
- Наличие SPDX/CycloneDX строки в metadata не является юридическим одобрением. PyPI metadata может быть неполной; сверять с upstream LICENSE/COPYING.
- Upstream references:
  - PyInstaller license and commercial bundling exception: https://pyinstaller.org/en/stable/license.html
  - pyinstaller-hooks-contrib license details: https://github.com/pyinstaller/pyinstaller-hooks-contrib/blob/master/LICENSE
  - Python.NET MIT license: https://github.com/pythonnet/pythonnet/blob/master/LICENSE
  - clr_loader 0.3.1 MIT license: https://github.com/pythonnet/clr-loader/blob/v0.3.1/LICENSE
  - Psycopg 3 on PyPI: https://pypi.org/project/psycopg/
  - Docutils COPYING: https://docutils.sourceforge.io/COPYING.html



**Follow-up, 24.12.2026:** Desktop build code SHA `f34ff483` successfully produced Windows/macOS archives ([run 51644083192](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083192)). Newer notice checkpoint `6ee5e14` is under verification: Windows job completed successfully and its uploaded archive (run 51646215976, artifact 17792419063) was inspected. It contains selected CPython/OpenSSL/Python.NET/clr_loader/CFFI/SQLite notices and separate Microsoft WebView2 license; the build job checked package versions and the SDK binary version. The macOS build and macOS SBOM/CI jobs remain queued, so no current-SHA Mac archive notice pass is claimed. Previous Mac archive showed PyObjC 13.1, CPython 3.12.10, OpenSSL 3.0.16 and copied WebView2 binaries, but it predates the new notice logic.

The selected Mac notice set is prepared for CPython 3.12, OpenSSL 3.0.16 and PyObjC 13.1, with the shared WebView2 SDK 1.0.3856.49 license. Do not mark it verified until the fresh Mac archive contains the expected Resources/licenses paths. Full inventory of libffi, OS/system DLLs, all files inside PyInstaller PYZ and hooks remains a separate release gate.

**Обязательный pre-release gate:** для каждого фактического Windows/macOS desktop archive сформировать inventory/SBOM, определить реально включённые hooks и бинарные компоненты, проверить LICENSE/NOTICE/attribution/source obligations и только после этого утверждать условия распространения. Наличие CycloneDX-файла само по себе не является юридическим одобрением. Это инженерная инвентаризация, не юридическое заключение.

## 6. Ограничения текущей настройки

- Нет коммитнутого package-lock.json; Node dependency resolution пока не полностью воспроизводим.
- Не проверены ретроспективные архивы GitHub Actions logs и внешних хранилищ.
- macOS Python CI job на текущем полном CI run остаётся в очереди; это не считается успешным запуском.
- macOS desktop SBOM job также остаётся queued; macOS package list и audit result не подтверждены.
- Предварительный Windows artifact inventory не закрывает license/notice review native components и не заменяет SBOM/inventory итоговых Windows/macOS release archives.
