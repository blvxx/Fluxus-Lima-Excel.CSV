# Политика зависимостей и цепочки поставки Fluxus Lima

**Область действия:** локальные CLI/browser/desktop-компоненты и optional extras репозитория. Team API остаётся отдельной alpha-частью и не становится production-ready из-за прохождения этого аудита.

## 1. Автоматический контроль зависимостей

Workflow `.github/workflows/supply-chain.yml` запускается при push в `main`, pull request, вручную и еженедельно.

**Python**
- Проверяются все extras проекта: `dev`, `cloud`, `desktop`, `desktop-build`.
- Сканируется фактически установленное изолированное окружение, включая транзитивные зависимости, а не только прямые строки в `pyproject.toml`.
- После генерации общего SBOM локальный дистрибутив `fluxus-lima` удаляется из временного venv; `pip-audit` проверяет внешние установленные библиотеки, а не пытается искать приватный локальный пакет в публичном PyPI.
- `pip-audit --strict` проваливает job при найденной advisory или ошибке аудита.
- Генерируются две CycloneDX 1.6 SBOM: общее окружение всех extras и отдельное окружение `.[desktop,desktop-build]`, совпадающее с extras в реальных Windows/macOS build scripts.
- Текущий результат: 72 Python dependencies в all-extras окружении, 0 известных уязвимостей; отдельная desktop build SBOM содержит 12 компонентов.

**Node**
- Проверяются зависимости Playwright/axe для Browser E2E.
- Установка выполняется с `npm install --ignore-scripts`; затем `npm audit --audit-level=high` блокирует High/Critical advisory.
- В проверенном запуске npm audit отчёт показал 0 уязвимостей всех уровней: info, low, moderate, high и critical.
- В репозитории пока нет коммитнутого `package-lock.json`. CI создаёт временное дерево зависимостей и проверяет именно его; между запусками разрешённые транзитивные версии могут изменяться. Это полезный текущий аудит, но не полностью воспроизводимая фиксация Node dependency tree.

Инструменты аудита Python закреплены по версиям: `pip-audit==2.10.1`, `cyclonedx-bom==7.6.0`. Обновления приложения или автоматический merge Dependabot PR не выполняются.

## 2. Политика устранения уязвимостей

1. Любой Critical/High advisory блокирует соответствующую проверку и слияние изменений, затрагивающих эту зависимость, пока риск не устранён или не оформлено отдельное обоснованное исключение.
2. Medium/Low advisory обязательно разбираются: определить затронутый компонент, доступный путь выполнения, наличие исправления и влияние на поддерживаемые workflow.
3. Предпочитать минимальное исправление в пределах совместимых версий; не обновлять весь стек без необходимости.
4. После обновления выполнить полный применимый CI, focused regression tests и Browser E2E, если затронут browser workflow.
5. Не игнорировать advisory молча. Исключение должно содержать идентификатор CVE/GHSA/OSV, затронутую версию, обоснование, компенсирующую меру, владельца и дату повторной проверки.
6. Dependabot создаёт PR-предложения; автоматического слияния нет. Каждый PR проверяется CI и человеком.

## 3. GitHub Actions и разрешения

- На текущем checkpoint все внешние `uses:` во всех пяти workflow закреплены полным 40-символьным commit SHA; плавающих тегов не осталось.
- Используются актуальные Node 24 runtime поколения Actions: checkout v6, setup-python v6, setup-node v7, upload-artifact v6 и download-artifact v7. Читаемая версия указана в комментарии рядом с SHA.
- Dependabot еженедельно проверяет pip, npm, GitHub Actions и Docker references.
- Базовые test/build/audit workflows получают только `contents: read`.
- `contents: write` остаётся только в отдельном publish job workflow релиза, где это право нужно для публикации. Supply-chain и secret-scan jobs write-доступ не получают.
- Checkout использует `persist-credentials: false`, когда шагам не нужен Git write.
- Обновление Actions выполняется через PR Dependabot и обычный CI; новый плавающий тег не добавляется.

## 4. Секреты и Git-история

- Gitleaks запускается из официального контейнера, закреплённого по image digest.
- Проверяется доступная полная Git-история (`--all`) и актуальное дерево файлов.
- Репозиторий монтируется read-only; контейнер сканирования запускается без сети и без GitHub token/других credentials.
- В артефакт и workflow output попадают только метаданные возможной находки (rule ID, путь, commit и строка), без секрета или совпавшего фрагмента.
- На проверочном SHA Gitleaks просканировал 760 коммитов и текущее дерево: `no leaks found`; redacted summary-файлы пустые.
- Исторический тест содержал демонстрационный 32-символьный hex sentinel для `TEAM_FILE_FINGERPRINT_SECRET`, не связанный с реальной учётной записью. Текущий тест заменён на низкоэнтропийное фиктивное значение (`"x" * 40`). Узкое исключение в `.gitleaks.toml` действует только при одновременном совпадении прежнего точного значения и пути `tests/test_cloud_settings.py`; другие значения, файлы и правила оно не исключает.
- Если новая находка похожа на действующий ключ, считать его скомпрометированным: владелец отзывает/ротирует ключ и проверяет его использование. Удаление из Git history — отдельная согласованная операция, не обычный cleanup commit.
- Gitleaks не сканирует архивы старых GitHub Actions logs, внешние системы хранения и артефакты, которые не входят в Git-историю. Для них остаётся отдельная административная проверка.

## 5. SBOM и лицензии desktop

Состав артефактов текущего supply-chain run:
- Общая SBOM всех extras: 72 компонента. В неё входят зависимости optional extra `cloud` и инструменты разработки.
- Отдельная SBOM desktop build environment: 12 компонентов, установленных ровно из `.[desktop,desktop-build]`, как в `scripts/build-desktop-windows.ps1` и `scripts/build-desktop-macos.sh`.
- `psycopg` и `psycopg-binary` с metadata `LGPL-3.0-only` присутствуют в общей SBOM из-за extra `cloud`, но отсутствуют в отдельной desktop build SBOM. Их не следует автоматически считать компонентами local desktop build.
- `docutils` находится в dev/build окружении, но не в desktop build SBOM. Upstream указывает, что большинство файлов Docutils находятся в public domain, с перечисленными исключениями, включая BSD-2-Clause и GPL-3.0-or-later файлы.
- `pyinstaller` 6.22.3 имеет metadata `GPL-2.0-only`. Официальная документация PyInstaller описывает исключение, позволяющее упаковывать коммерческие приложения из собственного исходного кода; готовый bundle может распространяться под лицензией приложения при соблюдении лицензий его зависимостей. Изменённые исходники самого PyInstaller остаются под GPL.
- `pyinstaller-hooks-contrib` 2026.11 имеет смешанную лицензионную картину: стандартные hooks/files — GPL-2.0-or-later, runtime hooks в `_pyinstaller_hooks_contrib/rthooks` — Apache-2.0. Исключение PyInstaller нельзя автоматически распространять на все hooks. Перед релизом нужно установить, какие конкретные hooks/файлы вошли в фактический Windows/macOS bundle.
- Остальные metadata в desktop SBOM включают MIT, BSD, Apache-2.0, PSF-2.0 и dual-license варианты; каждую фактически включённую библиотеку нужно сверить с её лицензией и обязательствами по notice/source.
- SBOM виртуального окружения показывает build-time dependency tree, но не является полным SBOM готового архива: она не охватывает автоматически все системные библиотеки ОС, WebView/frameworks, bootloader, runtime hooks и реально скопированные файлы.

**Обязательный pre-release gate:** для каждого фактического Windows/macOS desktop archive сформировать inventory/SBOM, определить реально включённые hooks и бинарные компоненты, проверить LICENSE/NOTICE/attribution/source obligations и только после этого утверждать условия распространения. Наличие CycloneDX-файла само по себе не является юридическим одобрением. Это инженерная инвентаризация, не юридическое заключение.

Upstream references:
- [PyInstaller license and commercial bundling exception](https://www.pyinstaller.org/en/stable/license.html)
- [pyinstaller-hooks-contrib license details](https://github.com/pyinstaller/pyinstaller-hooks-contrib/blob/master/LICENSE)
- [pyinstaller-hooks-contrib license headers](https://github.com/pyinstaller/pyinstaller-hooks-contrib/blob/master/README.md)
- [Psycopg 3.3.11 on PyPI](https://pypi.org/project/psycopg/)
- [psycopg-binary on PyPI](https://pypi.org/project/psycopg-binary/)
- [Docutils COPYING](https://docutils.sourceforge.io/COPYING.html)

## 6. Ограничения текущей настройки

- Нет коммитнутого `package-lock.json`; Node dependency resolution пока не полностью воспроизводим.
- Не проверены ретроспективные архивы GitHub Actions logs и внешних хранилищ.
- Аудит macOS Python CI на финальном SHA ещё не завершён: runner оставался в очереди; это не считается успешным запуском.
- macOS desktop bundle также остаётся отдельным неподтверждённым пунктом P1.4.
- SBOM build environments не заменяет проверку фактических Windows/macOS архивов и их license/notice obligations.
