# Предварительная инвентаризация desktop bundle — Windows

**Дата осмотра:** 24.12.2026
**Repository:** blvxx/Fluxus-Lima-Excel.CSV
**Commit, из которого собран sample:** 87e15bfc9f4352fdb72dd666f2ac8fd5535e1d2f
**GitHub Actions run:** Desktop build 51620539849
**Artifact:** fluxus-lima-Windows, внутренний архив FluxusLima-windows-x64.zip.

## Что проверено

Внутренний zip содержит 175 файлов и каталогов. Это осмотр реального CI-артефакта, а не вывод только из pyproject.toml.

Обнаружены:
- Исполняемый файл FluxusLima.exe.
- Пакетные каталоги pythonnet и clr_loader.
- Python 3.12 runtime и модули стандартной библиотеки.
- Windows runtime/API DLL, включая python312.dll, libssl-3.dll, libcrypto-3.dll, libffi-8.dll, sqlite и другие platform components.

License-like files внутри архива обнаружены для:
- Bottle 0.13.5 — bottle-0.13.5.dist-info/licenses/LICENSE.
- PyWebView 6.2.1 — pywebview-6.2.1.dist-info/licenses/LICENSE.
- Vendored importlib_metadata внутри setuptools — отдельный LICENSE path.

В просмотренном архиве не найдены отдельные license/notice files для модулей Python.NET и clr_loader, хотя сами модули присутствуют. Это не утверждение об отсутствии у них лицензии: upstream указывает MIT для Python.NET, а исходный LICENSE тега clr_loader 0.3.1 содержит MIT. Обе MIT-лицензии требуют сохранять copyright и permission notices:
- Python.NET LICENSE: https://github.com/pythonnet/pythonnet/blob/master/LICENSE
- clr_loader 0.3.1 LICENSE: https://github.com/pythonnet/clr-loader/blob/v0.3.1/LICENSE

## Что это значит для релиза

1. Не выпускать текущий sample как юридически проверенный комплект. До распространения нужно обеспечить включение необходимых copyright/license notices как минимум для Python.NET и clr_loader и перепроверить результат в собранном архиве.
2. Составить inventory всех реально bundled Python packages, native DLL, runtime components и WebView/framework files для Windows и macOS.
3. Проверить license/NOTICE/attribution/source obligations каждого реально включённого компонента; build-time dependency list не равен runtime archive contents.
4. Отдельно проверить, какие PyInstaller hooks действительно попали в каждый bundle. PyInstaller Community Hooks использует GPL-2.0-or-later для стандартных hooks/files и Apache-2.0 для runtime hooks; не распространять PyInstaller exception на чужие hook files автоматически.
5. Повторить такой же осмотр для macOS .app после успешной сборки; macOS build/SBOM job пока не завершилась и не даёт подтверждённого результата.

## Границы проверки

- Это один Windows artifact с конкретного run/commit, не гарантия состава будущих релизов.
- Проверялись имена файлов и наличие license-like files; не выполнялся полный юридический анализ всех DLL, системных runtime и системных компонентов.
- Наличие MIT/GPL/Apache metadata в SBOM не заменяет license file и проверку того, какие компоненты реально попали в архив.
- Этот документ — техническая инвентаризация, не юридическое заключение и не разрешение на распространение.


## Повторная проверка архивов после исправления — 24.12.2026

**Кодовый checkpoint:** `f34ff483710838e3bb8a85bb5717856dff99dfd4`  
**GitHub Actions — Desktop bundles:** [run 51644083192](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51644083192), обе platform jobs завершились успешно.  
**Windows artifact:** `fluxus-lima-Windows`, artifact ID `17791748536`; вложенный `FluxusLima-windows-x64.zip` содержит 176 entries.

Внутри Windows ZIP подтверждено наличие `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt`:
- размер — 3 468 байт;
- SHA-256 — `E62128410F13A1563042CCBA38F0FDF5449C39C590444EE7D71D919786042BE2`;
- присутствуют тексты MIT и copyright notices для Python.NET 3.2.1 и clr_loader 0.3.1.

Windows build script проверяет точные версии этих двух установленных пакетов, копирует notice в bundle и сравнивает SHA-256 исходного и скопированного файла. Шаг сборки и последующая упаковка Windows ZIP завершились успешно. Это подтверждает доставку этих двух уведомлений в конкретном CI-артефакте, но не полный legal review всего приложения.

**macOS artifact:** `fluxus-lima-macOS`, artifact ID `17792421082`; вложенный `FluxusLima-macos.zip` содержит 305 entries. В этом архиве не обнаружены Python.NET и clr_loader, поэтому два вышеуказанных notice для него не требуются. Найдены license paths для PyWebView, Bottle и vendored importlib_metadata.

**Оставшиеся границы проверки:**
- полный inventory всех Python packages, native DLL, OS/runtime и WebView/framework components для обоих архивов;
- проверка licenses/NOTICE/attribution/source obligations каждого реально включённого компонента и фактических PyInstaller hooks;
- macOS SBOM/audit и macOS Python CI на новом commit остаются queued в проверочных runs;
- не проводились полноценные clean-device install/use/uninstall испытания и юридическое заключение.

Следовательно, замечание о недостающих Python.NET/clr_loader notices в исправленном Windows ZIP закрыто. Критерий полного Windows/macOS archive inventory остаётся открытым до завершения перечисленных проверок.


## Последний Windows notice checkpoint — run 51646215976

**Code SHA:** `6ee5e14cc34737ca51d5d5b4e2f8cbda4af2c560`. Windows desktop build/package job завершился success.

- Artifact `17792419063`, inner archive содержит 177 entries.
- `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt`: 30 750 bytes, SHA-256 `dd2c15d1e324ed384a94354b2211236f91285031933cf327b25a0f5d36de4163`; внутри CPython 3.12, OpenSSL 3.0.16, Python.NET 3.2.1, clr_loader 0.3.1, CFFI 2.1.1 и SQLite 3.49.1 notices.
- `FluxusLima/licenses/MICROSOFT_WEBVIEW2_LICENSE.txt`: 1 514 bytes, Microsoft redistribution notice.
- Оба файла проверены после скачивания и распаковки именно финального uploaded ZIP. Desktop job log подтверждает успешное прохождение Windows version guards и packaging.
- Mac runner в run 51646215976 остаётся queued; новый macOS archive с `THIRD_PARTY_NOTICES_MACOS.txt` и WebView2 license пока не получен. Предыдущий Mac archive из run 51644083192 (305 entries) служит только инвентаризационной выборкой, а не доказательством нового notice-кода.

Полный system/native/PYZ/PyInstaller-hook license inventory остаётся открытым. Версия libffi для `libffi-8.dll` отдельно не установлена; selected notices не являются юридическим заключением.


## Windows archive verification — CPython 3.12.10 and PyInstaller notices

**Desktop workflow run:** [51647607213](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607213)  
**Build code checkpoint:** `d859e6ce966c8e94346c0453d868ca3a697dc408`  
**Windows artifact:** `fluxus-lima-Windows`, artifact ID `17793342763`. The downloaded artifact contains one nested `FluxusLima-windows-x64.zip`; the inner archive contains **178 entries**.

The final nested archive was extracted and the following files were verified:

| Path inside archive | Size | SHA-256 |
|---|---:|---|
| `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt` | 48,325 bytes | `37ad28bf1e2bd73fe835fd0dea84f3e84af9b47464050ef71fead44360acfe25` |
| `FluxusLima/licenses/MICROSOFT_WEBVIEW2_LICENSE.txt` | 1,514 bytes | `96873c140aefa71292889a6ce833cff5ac3f44473a153945bbf5a75d3a35708f` |
| `FluxusLima/licenses/PYINSTALLER_COPYING.txt` | 33,252 bytes | `2f71515511f67e3102ae9ba0d3ec0d3a513295262dec1fa0ab0bb2e23e9f2a77` |

The Windows script completed successfully with exact CPython **3.12.10** and pinned dependency checks. It asserts the presence of one `libffi-8.dll`, copies notices with SHA-256 verification, and the final ZIP job checks the required paths and contents. The PyInstaller file in the uploaded archive contains both **Bootloader Exception** and **Apache License** text. Bottle, PyWebView and vendored `importlib_metadata` license files also remain in their package locations.

This closes the narrow Windows archive-notice checkpoint for the selected components. It does **not** close the full legal/native inventory: exact libffi DLL build provenance, Windows VC++/UCRT redistribution terms, complete PYZ/frozen-module inventory and all runtime-hook origins still require review.

The macOS bundle job in run 51647607213 completed successfully; its fresh artifact 17792614996 has now been downloaded and inspected. The selected macOS notices, Microsoft WebView2 license and full PyInstaller COPYING are present in the final 309-entry ZIP. Full native/runtime and hook inventory remains open.


## macOS archive verification — CPython 3.12.10 and PyInstaller notices

**Desktop workflow run:** [51647607213](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51647607213)  
**Build code checkpoint:** `d859e6ce966c8e94346c0453d868ca3a697dc408`  
**macOS job:** `159645352510` — success.  
**macOS artifact:** `fluxus-lima-macOS`, artifact ID `17792614996`. The downloaded artifact contains one nested `FluxusLima-macos.zip`; the inner archive contains **309 entries** and `ZipFile.testzip()` reported no corrupt entry. Inner ZIP SHA-256: `7746422940de7637ba4374f95c336edc831df6b03319dd434168740a8e5ef79a`.

The final nested archive was extracted and the following files were verified:

| Path inside archive | Size | SHA-256 |
|---|---:|---|
| `FluxusLima.app/Contents/Resources/licenses/THIRD_PARTY_NOTICES_MACOS.txt` | 39,312 bytes | `8452cb39ab618ec063c75bd3626d1cb308d4cbb87d279b8b3eeb6c932b4f58ed` |
| `FluxusLima.app/Contents/Resources/licenses/MICROSOFT_WEBVIEW2_LICENSE.txt` | 1,487 bytes | `b536eb907403edf38a02fa2954a005d0adbc339c8e505149165fb25a8e40407d` |
| `FluxusLima.app/Contents/Resources/licenses/PYINSTALLER_COPYING.txt` | 32,604 bytes | `0598064c7d2718e38d7914a7d08343b2fa008e3bea9ebba2aa7a6ffa5900dd64` |

The Mac notices contain the selected CPython 3.12.10/PSF, OpenSSL 3.0.16, PyObjC 13.1/MIT, Expat, bzip2, zlib, XZ/liblzma, libmpdec, openpyxl, et-xmlfile and proxy_tools notices. The Microsoft notice is present for the WebView2 SDK redistributable files (version 1.0.3856.49). The PyInstaller COPYING file contains both **Bootloader Exception** and **Apache License** text.

The archive metadata confirms PyObjC core 13.1, PyWebView 6.2.1, Bottle 0.13.5 and vendored importlib_metadata 8.7.1. Their package license files remain present for PyWebView, Bottle and vendored importlib_metadata. The bundled PyWebView `webview/lib` tree also contains WebView2Loader DLL variants, Microsoft WebView2 assemblies, WebBrowserInterop DLLs and an Android JAR; the separate Microsoft notice is therefore retained in the Mac app bundle as well.

The app contains CPython extension modules `_bz2`, `_lzma`, `zlib`, `pyexpat`, `_decimal` and `_sqlite3`, plus bundled `libssl.3.dylib` and `libcrypto.3.dylib`. A separate Mach-O load-command inspection is recorded below: it identifies OS-provided `libbz2`, `libffi` and `libz` dependencies, but cannot attribute code that may be statically linked into extensions.

This closes the narrow macOS selected-notice and PyInstaller-COPYING archive checkpoint for this artifact. It does **not** close the full legal/native inventory: exact PYZ/frozen-module membership, all PyInstaller runtime-hook origins, dynamic/system library linkage, clean-device install/use/uninstall and legal review remain open. No legal sign-off is implied.


## macOS Mach-O load-command inventory

**Source:** the same final nested archive, artifact `17792614996`; SHA-256 `7746422940de7637ba4374f95c336edc831df6b03319dd434168740a8e5ef79a`.  
**Method:** extract native entries and parse Mach-O load commands and build-version headers with `llvm-objdump --macho --dylibs-used` and `--private-headers`; 66 real Mach-O binaries were parsed, with no parser failures.

Observed binary layout:
- 1 arm64 executable, 62 arm64 bundles and 3 arm64 dynamic libraries;
- every one of the 66 binaries declares platform `macos` and minimum OS `11.0`;
- 57 binaries declare SDK `12.1`, while 9 declare SDK `27.2`;
- no x86_64 slice or universal/fat binary was found in the inspected native set.

Recorded non-system bundle dependencies are `@rpath/Python`, `@rpath/libssl.3.dylib` and `@rpath/libcrypto.3.dylib`. The `_ssl` extension records `@loader_path/../..` as an rpath, consistent with the bundled OpenSSL dylibs under `Contents/Frameworks`.

Recorded OS-provided frameworks:
- AppKit;
- ApplicationServices;
- Carbon;
- CoreFoundation;
- CoreServices;
- Foundation;
- SystemConfiguration;
- WebKit.

Recorded OS-provided `/usr/lib` libraries:
- `libSystem.B.dylib`;
- `libbz2.1.0.dylib`;
- `libedit.3.dylib`;
- `libffi.dylib`;
- `libobjc.A.dylib`;
- `libz.1.dylib`.

This corrects the earlier uncertainty about compression/FFI linkage: the inspected Mach-O load commands explicitly reference the macOS system `libbz2`, `libffi` and `libz` libraries rather than separate copies in the app archive. No direct load command for external `liblzma` or `libsqlite3` dylibs was found. That absence does not prove which source version was statically linked into an extension; a full linker map/symbol-level provenance is still required.

**Compatibility implication:** the inspected macOS artifact is arm64-only. Do not claim Intel Mac support from this ZIP; an x86_64 or universal build would need a separate build and verification. The declared minimum target is macOS 11.0, but clean-device runtime behavior, signing/notarization and actual loader resolution were not exercised here.

This is static binary metadata inspection, not a legal review or a substitute for launch/use tests on supported macOS hardware.


## Windows runtime PYZ and WebView packaging checkpoint — 25.12.2026

**Desktop workflow:** [run 51755269475](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51755269475), job `159997435152` — success.  
**Code checkpoint:** `572c389eb492996f0202e0232e3defa6d39aada2`.  
**Artifact:** `fluxus-lima-Windows`, artifact ID `17836117386`; outer artifact size 14,679,283 bytes, digest `sha256:8e168c5250c43816538750a07772f87124e77b7f6a4f828552c6f689f95e11ec`.  
**Inner archive:** `FluxusLima-windows-x64.zip`, 14,721,599 bytes, SHA-256 `241e3c58b1722786cb6032713f99a9ff6786ea733782b23a9197968353d52312`; ZIP integrity check passed; **119 entries**.

The build stopped using `--collect-all webview` and now relies on PyWebView's platform hook. The final Windows ZIP was downloaded and inspected:

- No loose `webview/__pyinstaller` package or hook files remain.
- No loose PyInstaller, altgraph, macholib, pefile or pyinstaller-hooks-contrib package directories were found.
- The build-time verifier found **673 PYZ modules** and **4 CArchive runtime hooks**. The four runtime hooks are `pyi_rth_inspect`, `pyi_rth_pkgutil`, `pyi_rth_multiprocessing` and `pyi_rth_setuptools`; they remain present intentionally.
- The archive still contains the Windows WebView2 SDK assemblies `Microsoft.Web.WebView2.Core.dll` and `Microsoft.Web.WebView2.WinForms.dll`, plus WebView2Loader DLLs for arm64/x64/x86. The package hook continues to collect the Windows resources required by PyWebView.
- The same upstream hook's `collect_data_files(webview/lib)` also carries the Android JAR and WebBrowserInterop DLLs into this Windows archive. These appear to be platform-extraneous, but were not removed in this checkpoint.

The selected notice files in this new final archive are:

| Path inside archive | Size | SHA-256 |
|---|---:|---|
| `FluxusLima/licenses/THIRD_PARTY_NOTICES.txt` | 49,564 bytes | `d686a474c5d4f5462adeffd521186966c94baee86bd4dcadea0d40ac91c96218` |
| `FluxusLima/licenses/MICROSOFT_WEBVIEW2_LICENSE.txt` | 1,514 bytes | `96873c140aefa71292889a6ce833cff5ac3f44473a153945bbf5a75d3a35708f` |
| `FluxusLima/licenses/PYINSTALLER_COPYING.txt` | 33,252 bytes | `2f71515511f67e3102ae9ba0d3ec0d3a513295262dec1fa0ab0bb2e23e9f2a77` |

The Windows notices now include the MIT license for the actually bundled `setuptools 84.2.1`, which is required by the retained `pyi_rth_setuptools` runtime hook. The build script checks that exact setuptools version before packaging. The Microsoft notice remains bundled for the WebView2 SDK files. PyInstaller COPYING still contains Bootloader Exception and Apache License text.

This closes the narrow Windows PYZ/build-hook pruning checkpoint. It does not complete the entire archive license inventory: the Windows VC++/UCRT redistribution terms, exact `libffi-8.dll` binary provenance, full native/runtime mapping and third-party obligations of every remaining asset still require separate review.

**macOS status:** the new build script now relies on PyWebView's native platform hook and explicitly rejects a macOS `webview/lib` directory (Windows WebView2 redistributables). The updated macOS build has not yet completed; the prior Mac artifact is not evidence for this new packaging rule. Its next fresh ZIP must be checked for absence of WebView2 DLL/JAR files, presence of the macOS notice and PyInstaller COPYING, and the same PYZ/runtime-hook verifier.


## Platform-specific runtime verifier retry — 25.12.2026

**Code checkpoint:** `d7fa672f853bbc554028003cf0d920e1b45786a4`.  
**Desktop workflow:** [run 51756210454](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210454), Windows job `160000466504` — success; macOS job `160000465709` — queued at the last status check.  
**Windows artifact:** `17836714274`, outer size 14,676,215 bytes, SHA-256 `12773b7b6c84a7c2a8bfad549c47077acce95371fc6fd2b11fa6a820dba70040`. Nested `FluxusLima-windows-x64.zip`: 14,718,097 bytes, **112 entries**, SHA-256 `920a19f6e9b8d0e8efb8409937c888cee7d77827595b2885cdce2ddde7c76084`; ZIP integrity validation passed.

The current Windows build verifier reported **673 PYZ modules and 4 runtime hooks**. Manual inspection of the freshly downloaded nested ZIP found no runtime directories for PyInstaller, altgraph, macholib, pefile or pyinstaller-hooks-contrib. The build command now uses `--hidden-import bottle` instead of `--collect-all bottle`; the final archive keeps Bottle and the PyWebView-required JavaScript/WebView2 resources. Windows `THIRD_PARTY_NOTICES.txt` remains 49,564 bytes (SHA-256 `d686a474c5d4f5462adeffd521186966c94baee86bd4dcadea0d40ac91c96218`) and includes the MIT notice for the bundled `setuptools 84.2.1`; Windows still includes the fourth `pyi_rth_setuptools` runtime hook.

**macOS attempt and correction:** desktop run [51755269475](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51755269475), job `159997435597`, created the macOS app and passed the earlier WebView/notices/build steps, but exited at the archive verifier with `Expected runtime modules are missing from the PYZ: setuptools`. The build log showed only the three common runtime hooks (`pyi_rth_inspect`, `pyi_rth_pkgutil`, `pyi_rth_multiprocessing`); the current macOS bundle did not include setuptools. This was an incorrect cross-platform verifier assumption, not an app build failure.

Commit `d7fa672f853bbc554028003cf0d920e1b45786a4` corrects the verifier: Windows requires setuptools and `pyi_rth_setuptools`, while macOS requires neither; both require the three common hooks. The macOS third-party notice no longer lists setuptools because it is not part of this runtime. A new macOS job `160000465709` in run `51756210454` is queued; **no final ZIP from the corrected macOS build is available yet**. The previously inspected macOS artifact and earlier macOS SBOM do not verify this revised packaging rule.

**Remaining boundary:** no clean-device macOS launch, signing/notarization or Intel/universal Mac build is established. Windows VC++/UCRT, exact libffi DLL provenance, static-linked macOS component provenance, full frozen-module/hook licensing and legal review remain open.


## Corrected macOS archive verification — 25.12.2026

**This section supersedes the earlier queued-status note above.** The corrected platform-specific verifier was rerun and the final uploaded archive was downloaded and inspected.

- **Code checkpoint:** `d7fa672f853bbc554028003cf0d920e1b45786a4`.
- **Desktop workflow:** [run 51756210454](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756210454), macOS job `160017651665` — success; Windows job `160000466504` — success.
- **Artifact:** `fluxus-lima-macOS`, artifact ID `17837939968`, 12,010,221 bytes; SHA-256 `b5c2e95e1efe51fc87dd6012daf6acf1c2ba0fcc44a3df02867e4fa5a319c673`.
- **Nested ZIP:** `FluxusLima-macos.zip`, 12,116,002 bytes, **204 entries**, SHA-256 `5a37cfa4651f406644bff501e6715aab0bb30bdc9e93109b5f45d17e706b2ba5`. Outer and inner ZIP integrity checks passed.
- The executable `FluxusLima.app/Contents/MacOS/FluxusLima` is present (4,304,672 bytes, executable mode). The app includes the macOS PyWebView JavaScript resources and both required notice files.

Selected files checked in the downloaded inner archive:

| Path inside archive | Size | SHA-256 |
|---|---:|---|
| `FluxusLima.app/Contents/Resources/licenses/THIRD_PARTY_NOTICES_MACOS.txt` | 39,311 bytes | `659bd55b6dd060bfe02aa968159c5b63c7de2004a050fb450f36cedd80011250` |
| `FluxusLima.app/Contents/Resources/licenses/PYINSTALLER_COPYING.txt` | 32,604 bytes | `0598064c7d2718e38d7914a7d08343b2fa008e3bea9ebba2aa7a6ffa5900dd64` |

The macOS notice contains the selected PyObjC 13.1, OpenSSL 3.0.16, SQLite and liblzma notices; it correctly does not list setuptools as a macOS runtime component. The PyInstaller COPYING contains the Apache License text. No Microsoft WebView2 DLLs, WebView2Loader, Android JAR, WebBrowserInterop DLLs or `webview/lib` directory were found in this macOS archive. The selected JavaScript resources under `webview/js` are present.

The build-time verifier reported **533 PYZ modules and 3 runtime hooks** (`pyi_rth_inspect`, `pyi_rth_pkgutil`, `pyi_rth_multiprocessing`); the platform-specific checks passed without requiring setuptools on macOS.

### Native architecture inspection

The downloaded app contains **65 Mach-O files**. All 65 have the arm64 CPU type and macOS platform load-command metadata; no x86_64 slice or universal/fat binary was found. All declare minimum macOS **11.0**: 56 use SDK 12.1 and 9 use SDK 27.2. The GitHub macOS runner used CPython 3.12.10 arm64.

This confirms the artifact is **arm64-only**; do not claim Intel Mac support from this ZIP. No clean-device launch/use/uninstall test was performed. The workflow did not run Developer ID signing or notarization; the presence of a `_CodeSignature/CodeResources` file alone is not proof of a trusted Developer ID signature or notarization.

### macOS CI and SBOM evidence

- CI run [51756665483](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756665483): macOS Python 3.12 job `160017658640` succeeded; **335 tests passed**, with one Starlette/httpx deprecation warning. The Linux Python 3.11–3.14 and Windows Python 3.12 jobs and Windows Sales Demo also passed.
- Supply-chain run [51756665492](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756665492): macOS desktop SBOM/audit job `160017666079` succeeded; artifact `17838983028`. The downloaded CycloneDX 1.6 SBOM contains **19 components and 20 dependency relationships**. The accompanying pip-audit report checks **19 dependencies with zero known vulnerabilities**.
- The same supply-chain run's Python audit/SBOM, Windows desktop SBOM, Node audit and Gitleaks jobs all succeeded. Browser E2E run [51756665486](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51756665486) passed **10 tests**.

This closes the narrow corrected macOS packaging, selected-notice, PYZ/runtime-hook, macOS Python CI and macOS desktop SBOM/audit checkpoints for these exact runs and artifacts. It does **not** close the full legal/native inventory or release-readiness gate: Windows VC++/UCRT terms and exact libffi DLL provenance, complete native/static-linked component provenance, full licensing review, historical Actions log archives, committed Node lockfile, clean-device acceptance and macOS signing/notarization remain open. No legal sign-off is implied.


## Fresh native/runtime provenance checkpoint — 25.12.2026

**This section supersedes earlier queued-status notes for the desktop build and the earlier statement that the Windows libffi/OpenSSL binary origin was unknown.** It records the two artifacts created after the new native-hash and macOS platform guards were committed.

### Final Windows archive

- **Code checkpoint:** `33d711d103b613cb07e1a5ffb0239792bc8a2391`.
- **Desktop workflow:** [run 51767283969](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51767283969), Windows job `160036121315` — success.
- **Artifact:** `fluxus-lima-Windows`, ID `17839924858`; outer ZIP 14,674,615 bytes, SHA-256 `ce7c02705c29317f7c6d375344418d09dfa18999b26305484de0e705937da142`.
- **Nested ZIP:** `FluxusLima-windows-x64.zip`, 14,716,830 bytes, **112 entries**, SHA-256 `0c604099658e998fcdeb072a73587c394235ffd91fbbb61303682990274e79d6`. Both ZIP integrity checks passed.
- The archive contains 80 PE binaries: **60 DLL, 19 PYD and 1 EXE**. The build verifier reports **673 PYZ modules and 4 runtime hooks**. The Windows build's new native SHA-256 guards passed before archive packaging.

Verified native payloads in the downloaded inner ZIP:

| File | Size | SHA-256 | Upstream binary source |
|---|---:|---|---|
| `libffi-8.dll` | 39,696 | `eff52743773eb550fcc6ce3efc37c85724502233b6b002a35496d828bd7b280a` | `python/cpython-bin-deps`, tag `libffi-3.4.4`, `amd64/libffi-8.dll` |
| `libcrypto-3.dll` | 5,231,472 | `ccfffddcd3defb8d899026298af9af43bc186130f8483d77e97c93233d5f27d7` | `python/cpython-bin-deps`, tag `openssl-bin-3.0.16.2`, `amd64/libcrypto-3.dll` |
| `libssl-3.dll` | 794,992 | `007142039f04d04e0ed607bda53de095e5bc6a8a10d26ecedde94ea7d2d7eefe` | Same OpenSSL binary tag, `amd64/libssl-3.dll` |

The downloaded binaries matched the corresponding upstream Git objects byte-for-byte; the Windows build script now pins these three SHA-256 values and rejects unexpected replacements. The upstream libffi 3.4.4 MIT permission/copyright notice has been added to the Windows `THIRD_PARTY_NOTICES.txt`. In the final archive, that notice is **51,776 bytes**, SHA-256 `4a24f95176d2abdd37077711eef9d92643a90f8c8a70214a1791d2142e434844`. The Microsoft WebView2 license (1,514 bytes) and PyInstaller COPYING (33,252 bytes) also remain present.

Upstream source references:
- [CPython binary dependencies — libffi 3.4.4](https://github.com/python/cpython-bin-deps/tree/libffi-3.4.4/amd64)
- [CPython binary dependencies — OpenSSL 3.0.16.2](https://github.com/python/cpython-bin-deps/tree/openssl-bin-3.0.16.2/amd64)
- [libffi 3.4.4 MIT license](https://raw.githubusercontent.com/python/cpython-bin-deps/libffi-3.4.4/LICENSE)
- [CPython 3.12.10 Windows external dependency pins](https://github.com/python/cpython/blob/v3.12.10/PCbuild/get_externals.bat)

### Windows UCRT and VC runtime — still a release blocker

The same archive includes `ucrtbase.dll`, **42 app-local API-set forwarder DLLs** (29 `api-ms-win-core-*`, 13 `api-ms-win-crt-*`) and two Visual C++ runtime DLLs (`VCRUNTIME140.dll`, `VCRUNTIME140_1.dll`). The observed file metadata includes UCRT product version `10.0.26100.1742` and VC runtime product version `14.42.34438.0`.

The PE headers in the same archive report linker minor versions 14.43 for `python312.dll`, `_ctypes.pyd`, `_sqlite3.pyd` and `_ssl.pyd`; `FluxusLima.exe` reports 14.51. The app-local VCRUNTIME files report linker minor 14.42. **This is a compatibility/provenance warning, not proof by itself that the application fails at runtime:** a PE linker field is not a complete record of the precise toolset/Redistributable relationship for every binary. Nevertheless, Microsoft's rule is that the VC++ Redistributable supplied with an app must be the same or newer than the actual MSVC Build Tools used to create it. Microsoft also identifies the 14.42 Redistributable branch as ending on **14 July 2026**; the inspected runtime is from that 14.42 branch. This makes the runtime source, servicing status and per-binary toolset relationship a mandatory follow-up before distribution:
- [Microsoft: determine which DLLs to redistribute](https://learn.microsoft.com/en-us/cpp/windows/determining-which-dlls-to-redistribute?view=msvc-170)
- [Microsoft C++ runtime lifecycle table](https://learn.microsoft.com/en-us/lifecycle/faq/visual-c-faq)

The app-local UCRT should also not be treated as a completed redistribution solution. Microsoft documents that the UCRT is an OS component on Windows 10/11, that those operating systems always use the system-directory UCRT even if the app contains local copies, and that app-local UCRT deployment is supported but not recommended. The exact intended minimum Windows version and the need for any legacy Windows support must be explicit before deciding whether to retain or remove these payloads:
- [Microsoft: Universal CRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170)
- [Microsoft: latest supported VC++ Redistributable downloads and license/redistribution terms](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-180)

The exact Microsoft SDK/Visual Studio Redist source package and redistribution terms for the bundled UCRT/API-set/VC runtime files have **not** yet been verified. No Microsoft redistribution permission is inferred solely from the presence of the DLLs or their file version resources.

### Final macOS archive

- **Desktop workflow:** the same [run 51767283969](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51767283969), macOS job `160036121818` — success.
- **Artifact:** `fluxus-lima-macOS`, ID `17840949994`; outer ZIP 12,010,456 bytes, SHA-256 `b3343b0c95a358560eb3c4096578f46782745297ecaf3e5286c719c2769fb87b`.
- **Nested ZIP:** `FluxusLima-macos.zip`, 12,116,809 bytes, **204 entries**, SHA-256 `fc119ad28ccc076dcb9647f56e131f1b7b821e0c6e14eb3f852f52024a0307c0`. Both ZIP integrity checks passed.
- The corrected macOS verifier reports **533 PYZ modules and 3 runtime hooks**. The final archive contains the app executable, JavaScript resources and corrected Mac notices. It contains no `webview/lib`, Microsoft WebView2 Core/WinForms DLLs, WebView2Loader, WebBrowserInterop DLLs, Android JAR or Microsoft WebView2 license file.
- `THIRD_PARTY_NOTICES_MACOS.txt`: **40,746 bytes**, SHA-256 `23f28306a725c4ee21fae0233f21ad6288006bac4323610ac68a0867c6368fb4`. `PYINSTALLER_COPYING.txt`: 32,604 bytes, SHA-256 `0598064c7d2718e38d7914a7d08343b2fa008e3bea9ebba2aa7a6ffa5900dd64`.
- The stale notice claim that macOS ships Microsoft WebView2 redistributables was removed. The macOS script now pins SQLite runtime `3.49.1`, checks that the Windows/Android WebView payload is absent, and rejects a stale WebView2 inclusion claim in the Mac notice. The final ZIP package step repeats the platform-exclusion check.

### macOS native linkage from the final archive

The downloaded archive contains **65 actual Mach-O binaries**. All 65 have CPU type ARM64, platform `macos` and minimum OS **11.0**. SDK metadata: 56 binaries report SDK 12.1; 9 report SDK 27.2. No x86_64 or universal/fat slice was found.

Recorded dynamic dependencies include:
- OS-provided `/usr/lib/libSystem.B.dylib`, `libbz2.1.0.dylib`, `libedit.3.dylib`, `libffi.dylib`, `libobjc.A.dylib` and `libz.1.dylib`.
- Apple system frameworks AppKit, ApplicationServices, Carbon, CoreFoundation, CoreServices, Foundation, SystemConfiguration and WebKit.
- App-local OpenSSL `libssl.3.dylib` and `libcrypto.3.dylib` (3.0.16) under the application Frameworks resources.

`_sqlite3` has no external SQLite dylib load command; the binary contains the SQLite 3.49.1 version string and the build verifies `sqlite3.sqlite_version == "3.49.1"`. This does not independently establish the exact SQLite source tree or prove that the linked implementation was built reproducibly. `_lzma` has no external liblzma dylib load command; the exact liblzma source revision statically incorporated in the hosted CPython build remains unverified. CPython embeds Expat and libmpdec. A source-level/build-link map is still required to close these static-link provenance points.

### Current verification status on code checkpoint

- CI [run 51767284140](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51767284140): all eight jobs succeeded — Python 3.11–3.14 on Linux, Python 3.12 on Windows and macOS, Windows Sales Demo and Team container. macOS Python 3.12: **335 passed**, one Starlette/httpx deprecation warning.
- Browser E2E [run 51767283863](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51767283863): **10 passed**.
- Supply chain [run 51767284064](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51767284064): Windows desktop SBOM/audit, Python audit/SBOM, Node audit and Gitleaks passed. The macOS desktop SBOM job `160036160624` is still queued; do not mark the latest macOS SBOM job passed from this run. An earlier separate macOS SBOM checkpoint is recorded above.
- Desktop Windows/macOS build guards both passed and both final uploaded archives were downloaded and inspected.

**Remaining release boundary:** source/build provenance and Microsoft redistribution terms for app-local Windows UCRT/API-set and VC runtime DLLs; actual per-binary MSVC toolset-to-Redistributable compatibility (including the 14.42 versus linker 14.43/14.51 observation); full PYZ/runtime-hook license/provenance inventory; exact macOS static SQLite/liblzma provenance; clean-device installation/use/uninstall; macOS Developer ID signing/notarization; historical Actions log archives; and committed Node lockfile. No full legal review or legal sign-off is implied.


## Windows supported VC runtime checkpoint — 25.12.2026

**This section supersedes the earlier Windows runtime warning about VCRUNTIME 14.42.34438.0.** Windows desktop now uses CPython 3.14.11 x64 from the official Python distribution. macOS remains on CPython 3.12.10; no macOS runtime change is implied.

- **Code commit:** `bd293d061873fdd1b62629067c383a73c5c08704`.
- **Desktop workflow:** [run 51773719026](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51773719026), Windows job `160056959754` — success.
- **Artifact:** `fluxus-lima-Windows`, ID `17843717566`, outer ZIP 16,213,496 bytes, SHA-256 `1b0d0741ca7d4432e54830c3869cbf0ba07b218e19ca39842c40506e58c5345c`.
- **Inner ZIP:** `FluxusLima-windows-x64.zip`, 16,248,113 bytes, 113 entries, SHA-256 `1127ebffc7ab1a3da13f4ac61facfaa711b4582c8dc5f5d66ee98531ff775683`; ZIP integrity check passed.
- Archive inventory: 60 DLL, 20 PYD and 1 EXE. The frozen archive verifier reports **712 PYZ modules and 4 runtime hooks**, with build-only PyInstaller/hook packages excluded.
- Build notices and pinned runtime checks passed before packaging. The final archive contains the app executable, JavaScript resources, selected notices, Microsoft WebView2 license and full PyInstaller COPYING.

### Python and native runtime versions

The Windows CI probe and the final uploaded archive agree on these exact versions/hashes:

| Component | Version / SHA-256 |
|---|---|
| CPython | 3.14.11 x64; `python314.dll` SHA-256 `b197419fe856549a3615d2040de386aca089b8c4a76905079dd2fed2bad528b4` |
| `VCRUNTIME140.dll` | 14.51.36247.0; SHA-256 `d1f4225df2cd877dbf130d5668a021dce3f94118455ff5ec952061c30afc9ce7` |
| `VCRUNTIME140_1.dll` | 14.51.36247.0; SHA-256 `a7146c08f89fe5b04541ab507cdb59ff7b44534d4ba3c668a426c6450a03434e` |
| `libcrypto-3.dll` | OpenSSL 3.5.10; SHA-256 `2e9c9fc7863e9eeb8bc5a75b6e149425fe89e55bd6215928daeedba495baa01a` |
| `libssl-3.dll` | OpenSSL 3.5.10; SHA-256 `bb341d208efc9bd568ee39200c7fe590057a4ffc08f1553978e11cd740e0caa9` |
| `libffi-8.dll` | libffi 3.4.4; SHA-256 `eff52743773eb550fcc6ce3efc37c85724502233b6b002a35496d828bd7b280a` |

The CI probe also confirmed `sqlite3.sqlite_version == 3.50.4` and `ssl.OPENSSL_VERSION == "OpenSSL 3.5.10 1 Dec 2026"`. CPython 3.14.11's `PCbuild/get_externals.bat` pins bzip2 1.0.8, libffi 3.4.4, OpenSSL 3.5.10, SQLite 3.50.4.0, XZ Utils 5.2.5, zlib-ng 2.2.5, mpdecimal 4.0.0 and zstd 1.6.0. The Windows notice now identifies these inputs and includes Zstandard BSD and zlib-ng license text.

### VC toolset compatibility — previous mismatch resolved

PE headers in the final archive report linker version 14.44 for `python314.dll`, `_ctypes.pyd`, `_sqlite3.pyd` and `_ssl.pyd`; `FluxusLima.exe` reports 14.51. Both app-local VCRUNTIME DLLs have product version 14.51.36247.0. The Windows build script checks the exact VCRUNTIME version and SHA-256, and the final artifact contains those exact files. Therefore the previously observed 14.42 runtime / 14.43 and 14.51 linker mismatch is no longer present in this build. Microsoft's current guidance requires the installed Redistributable to be at least as recent as the MSVC Build Tools used and recommends the latest supported v14 runtime:
- [Microsoft: latest supported Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-180)
- [Microsoft: determine which DLLs to redistribute](https://learn.microsoft.com/en-us/cpp/windows/determining-which-dlls-to-redistribute?view=msvc-170)

This closes the narrow version-compatibility check for the observed CPython/launcher binaries. It does **not** close the separate Microsoft redistribution-license review for the VCRUNTIME files.

### Remaining Windows system-runtime question

The archive still contains `ucrtbase.dll` and 42 app-local API-set forwarder DLLs (29 `api-ms-win-core-*`, 13 `api-ms-win-crt-*`). Their exact source package and redistribution path remain to be documented. Microsoft states that Windows 10/11 use the system-directory UCRT even if an app-local copy is present, and that app-local UCRT deployment is supported but not recommended:
- [Microsoft: Universal CRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170)

Do not remove these files without a dependency/launch check on a clean Windows 10/11 device. Conversely, do not treat their presence as proof of a supported redistribution path. The current gate remains open for UCRT/API-set provenance, redistribution terms and a decision on whether those local copies are needed.

### Verification on this code checkpoint

- CI [run 51773719014](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51773719014): Windows Python 3.14.11 job `160056959646` passed **335 tests**, one Starlette/httpx deprecation warning; Windows Python 3.12, Linux Python 3.11–3.14 and Windows Sales Demo also passed. macOS Python 3.12 job `160056959727` was still queued at the last status check.
- Browser E2E [run 51773719008](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51773719008): **10 passed**.
- Supply chain [run 51773719054](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51773719054): Windows/macOS desktop SBOM/audit, Python audit/SBOM, Node audit and Gitleaks all succeeded.
- Windows desktop build and final uploaded ZIP were independently inspected; the macOS desktop job in the same desktop run remained queued at last check. The previously inspected macOS 3.12.10 artifact remains the accepted Mac evidence until this run's Mac job completes.

No customer/source CSV/XLSX catalogs, customer files, profiles or local SQLite history were changed.


## Final Windows archive checkpoint — 25.12.2026

- Source commit: `b6dcc6b7c1654c43860696aba41570e71fbd0e0b`; Desktop workflow [51774548748](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548748), Windows job `160059572146` succeeded (build, PyInstaller verifier, ZIP packaging and upload).
- Artifact `17844303015`, outer ZIP SHA-256 `d4738a20c279da7c94e14a042cf5c53941122cb2b212700a282abc08ece6b091`; inner `FluxusLima-windows-x64.zip` SHA-256 `2a05b495bb99031d11376fe81e3e6a5bcc8cd800ec3db740cd65f8de7792b891`. Both ZIP integrity checks passed; inner archive has 113 entries: 60 DLL, 20 PYD and 1 EXE. Build verifier reports 712 PYZ modules and 4 runtime hooks; build-only hook packages excluded.
- VCRUNTIME 14.51.36247.0 pins passed: `VCRUNTIME140.dll` SHA-256 `d1f4225df2cd877dbf130d5668a021dce3f94118455ff5ec952061c30afc9ce7`; `VCRUNTIME140_1.dll` SHA-256 `a7146c08f89fe5b04541ab507cdb59ff7b44534d4ba3c668a426c6450a03434e`. Notice names the official CPython 3.14.11 Windows x64 distribution.
- UCRT payload inventory: `ucrtbase.dll` SHA-256 `2e5fb14b7bf8540278f3614a12f0226e56a7cc9e64b81cbd976c6fcf2f71cbfb`, file version `10.0.26100.1742`; 42 `api-ms-win-*.dll` files are present. All 43 inspected binaries expose version `10.0.26100.1742`; API-set stubs identify as Microsoft Corporation / ApiSet Stub DLL. This strongly points to the Windows SDK UCRT local-deployment payload, but the exact source path and matching SDK redistribution terms have not yet been verified against the files on the runner.
- Microsoft documents the SDK source directory as `Windows Kits\\10\\Redist\\ucrt\\DLLs\\<architecture>`, says local UCRT deployment is supported but not recommended, and states Windows 10/11 always use the system-directory UCRT even if an app-local copy is present. API-set names are contracts resolved through the OS schema, not necessarily physical files. References: [UCRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170), [Windows API sets](https://learn.microsoft.com/en-us/windows/win32/apiindex/windows-apisets), [API-set loader](https://learn.microsoft.com/en-us/windows/win32/apiindex/api-set-loader-operation), [Windows 2025 runner image](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-Readme.md).
- Decision: do not remove the UCRT/API-set payload until a controlled clean Windows 10/11 launch test and exact source/hash comparison are completed. Do not treat this inventory as legal approval.
- On this same source SHA, Browser E2E [51774548713](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548713) and Supply chain [51774548824](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548824) succeeded; CI [51774548699](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51774548699) and the macOS desktop job in Desktop workflow 51774548748 were still queued at the last status check.

No customer/source CSV/XLSX catalogs, customer files, profiles or local SQLite history were changed.


## Windows PE inventory checkpoint — 25.12.2026

**Desktop workflow:** [run 51814606963](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51814606963), Windows job `160187267025` — success.  
**Code checkpoint:** `fe7acfe951d7a986c5a6b198928eb1fa1b2627db`.  
**Artifact:** `fluxus-lima-Windows`, artifact ID `17860250381`; nested `FluxusLima-windows-x64.zip` contains 114 entries. The generated `metadata/windows-runtime-inventory.json` is 37,390 bytes, schema 1.

The manifest inventories **61 PE files**: 53 x64, 7 I386/x86 headers and 1 ARM64. Authenticode status: 55 `Valid`, 6 `NotSigned`; no unknown PE machine values were found. The six unsigned files are the FluxusLima.exe pilot executable, two clr_loader ClrLoader binaries, Python.Runtime.dll and two WebBrowserInterop assemblies. Unsigned status is not by itself evidence of tampering; these files require component/hash/source review, and the app itself still needs production code signing.

The I386 PE header count must not be interpreted as seven native x86-only dependencies. CLR metadata inspection of the artifact shows `Python.Runtime.dll`, both WebView2 managed assemblies and both `WebBrowserInterop` assemblies are IL-only and do not set the 32-bit-required flag (AnyCPU-compatible). The x86 `ClrLoader.dll` explicitly sets 32-bit-required; its x64 counterpart is a separate x64 binary. WebView2Loader native binaries for x64, x86 and ARM64 are present in the package.

**Important UCRT finding:** the bundle contains `FluxusLima/_internal/ucrtbase.dll`, signed by Microsoft, ProductVersion `10.0.26100.1742`. Separately, CPython 3.14.11 and 3.12 process-module inspection in CI showed the running Python process loading `C:\\Windows\\System32\\ucrtbase.dll`. The current CI provenance scan found Windows System32 UCRT `10.0.26100.34029` and Windows SDK UCRT Redist `10.0.26100.9457`; neither has the bundled file's version. Therefore the loaded system runtime does **not** establish the origin or necessity of the private bundled copy. The source of the bundled `10.0.26100.1742` file remains unresolved. Do not remove, replace or redistribute it as a separately approved component until a hash-matched source and applicable Microsoft redistribution terms are verified.

The archive also contains Microsoft-signed API-set DLLs under `_internal`, mostly version `10.0.26100.1742`. These are inventoried as bundled PE files; the earlier CI scan found only single SDK-side copies for many API-set names, so their individual source provenance is not established by that scan.

Other packaging observations: `WebBrowserInterop.x64.dll` and `.x86.dll` are both IL-only AnyCPU managed assemblies; the WebView package's Android JAR is not represented in the PE inventory and remains a platform-extraneous candidate. No deletion was performed.

**Next diagnostic:** the Windows build will record candidate source paths and SHA-256 matches for the bundled UCRT, including Windows WinSxS, System32/SysWOW64, the active Python installation and Windows SDK Redist. This is read-only. The macOS desktop and SBOM jobs in the same workflow family remain queued at this checkpoint, so no new macOS result is claimed.

## Windows UCRT source-hash checkpoint — 25.12.2026

**Diagnostic build:** [Desktop workflow run 51815352878](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51815352878), Windows job `160189641207` — success; macOS job `160189641445` — success.  
**Build script commit:** `81a7dd849ed8aa9bbab7054c63bb0063491deeb1`.  
**Windows artifact:** `fluxus-lima-Windows`, artifact ID `17859744850`; downloaded outer ZIP contains the nested `FluxusLima-windows-x64.zip` and schema-1 PE inventory.

The read-only source scan found one bundled UCRT copy:

- Bundle path: `_internal\ucrtbase.dll`
- ProductVersion: `10.0.26100.1742`
- SHA-256: `2E5FB14B7BF8540278F3614A12F0226E56A7CC9E64B81CBD976C6FCF2F71CBFB`

It compared this file against **12 source candidates** on the Windows runner: Windows System32/SysWOW64, WinSxS, the active Python installation and Windows SDK UCRT Redist. **No candidate matched the bundled SHA-256.** The inspected candidates included Windows System32/WinSxS UCRT `10.0.26100.34029`, SDK Redist `10.0.26100.9457`, and older SDK Redist `10.0.10240.16384`. The inventory records all candidate paths, versions and hashes; `MatchingSourceCandidates` is empty.

This result narrows the search but does not establish that the private UCRT is unnecessary, modified, or unsafe. The separately observed CPython process loading `C:\Windows\System32\ucrtbase.dll` proves only which runtime that CI process loaded; it does not identify the source of the private bundled copy. **Do not remove, replace or redistribute the bundled UCRT on this evidence.** Its exact source package and applicable Microsoft redistribution terms remain unresolved.

The corrected desktop workflow and the subsequent validation workflow both succeeded on Windows and macOS. On the latest validation commit `1303815827ccf6bd563409026ebe8af411fdb262`, CI [run 51815387620](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51815387620), Browser E2E [run 51815387511](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51815387511) and Desktop bundles [run 51815387541](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51815387541) succeeded. Supply-chain [run 51815387587](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51815387587) had its macOS desktop SBOM job cancelled; Windows SBOM/audit, Python and Node audits, and Gitleaks succeeded. The overall supply-chain run is therefore not marked successful.

**Next safe investigation:** identify the exact distribution/build source of the `10.0.26100.1742` payload and verify its redistribution terms before any packaging decision. No DLL was deleted, replaced or modified by this checkpoint.


## Windows UCRT provenance confirmed by PyInstaller — 25.12.2026

**Diagnostic workflow:** [Desktop bundles run 51822791603](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51822791603), Windows job `160213395441` — success; macOS job `160213396064` — success.  
**Code checkpoint:** `89b7e04306f47cfd3e215283b4d6219244755e2c`.  
**Windows artifact:** `fluxus-lima-Windows`, artifact ID `17862658288`; the downloaded outer artifact contains `FluxusLima-windows-x64.zip` (114 entries). The uploaded artifact digest is `sha256:26d16470d2ff9337a121f6d05f9ec2b1e02ab1d72528a86c6d88ef2e0d29275c`.

The PyInstaller DEBUG dependency log records the resolved source path:

`C:\\hostedtoolcache\\windows\\Java_Temurin-Hotspot_jdk\\17.0.21-100000002\\x64\\bin\\ucrtbase.dll`

The downloaded archive's `metadata/windows-runtime-inventory.json` confirms an exact SHA-256 match between this source and the single bundled copy:

- Bundle path: `_internal\\ucrtbase.dll`
- ProductVersion: `10.0.26100.1742`
- SHA-256 (both source and bundle): `2E5FB14B7BF8540278F3614A12F0226E56A7CC9E64B81CBD976C6FCF2F71CBFB`
- Matching source candidates: **1** (the Temurin JDK path above).
- The other 12 scanned System32/SysWOW64, WinSxS, Python and Windows SDK candidates do not match.

This closes the technical question of which file PyInstaller selected for this specific build: the bundled UCRT is byte-identical to the UCRT file in the hosted Temurin JDK 17 toolcache. It does **not** prove that the JDK is the original publisher/source of that Microsoft binary, nor that the JDK's redistribution terms authorize copying this file into Fluxus Lima. The prior CI process-module inspection still shows CPython loading `C:\\Windows\\System32\\ucrtbase.dll`; this remains distinct from the private copy collected by PyInstaller.

**Decision:** keep the bundled DLL unchanged for now. Before deciding whether to retain or exclude it, verify the Temurin distribution's packaging/provenance and the applicable Microsoft redistribution terms, then run a clean Windows 10/11 launch test with a controlled comparison. No DLL was removed, replaced or modified.



## UCRT upstream SDK provenance and redistribution boundary — 25.12.2026

The Temurin path identified by the PyInstaller log is a staging location, not evidence that Eclipse Adoptium authored the Microsoft runtime. Adoptium's published Windows ReDist DevKit documentation identifies its UCRT payload as coming from **Windows 11 SDK 10.0.26100.1742**:

- The Temurin Windows toolchain/Redist matrix explicitly lists UCRT DLLs from Windows 11 SDK 10.0.26100.1742: https://github.com/adoptium/temurin-build/wiki/Eclipse-Temurin-Windows-Visual-Studio,-Toolset,-SDK-and-ReDist-versions
- The reproducible DevKit guide names the same SDK version and describes installing that SDK, copying its UCRT Redist tree into the DevKit, and publishing the resulting archive: https://github.com/adoptium/temurin-build/wiki/Temurin-reproducible-verification-instructions-for-building-current-Windows-ReDist-DevKit-DLL-package-(vs2022_redist_14.40.33807_10.0.26100.1742)
- Microsoft's UCRT deployment documentation says app-local deployment is supported, though not recommended, and identifies the Windows SDK `Windows Kits\\10\\Redist\\ucrt\\DLLs` tree as the source for local-deployment DLLs: https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment?view=msvc-170
- Microsoft's redistribution guidance says only files included in `Redist.txt` or the applicable online REDIST list may be redistributed; it also recommends central deployment where practical: https://learn.microsoft.com/en-us/cpp/windows/determining-which-dlls-to-redistribute?view=msvc-180

**Assessment:** the exact bundled version and Adoptium's documented DevKit recipe strongly corroborate that this file belongs to the Windows 11 SDK 10.0.26100.1742 UCRT payload. The Temurin JDK directory is the immediate file path consumed by PyInstaller; it is not the ultimate Microsoft source package.

**Still not a legal sign-off:** the current CI runner's installed SDK candidate was version 10.0.26100.9457 and did not hash-match. The exact original SDK Redist file for 10.0.26100.1742 has not yet been downloaded and independently compared byte-for-byte, and the applicable SDK license/REDIST list for this exact component has not yet been retained in the repository. The Microsoft documentation confirms that app-local deployment is supported in principle, but the applicable redistribution list and license terms still govern the exact file and distribution.

**Decision remains unchanged:** no UCRT or API-set DLL is removed, replaced or approved for release by this finding. The next verification should obtain the exact 10.0.26100.1742 SDK/DevKit payload from its documented source, compare hashes for the complete UCRT/API-set set, and retain the relevant Microsoft redistribution terms alongside the evidence.


## Windows UCRT/API-set source hash checkpoint — 25.12.2026

**Code checkpoint:** `7ad260a8740d506c7bcaed4f422135f60f97ef84` (`Fix Windows API-set provenance audit script`).  
**Desktop workflow:** [run 51837831566](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51837831566) — Windows and macOS jobs both succeeded.  
**Windows artifact:** `fluxus-lima-Windows`, artifact ID `17867634410`; uploaded artifact SHA-256 `e8bc22ebbdfa674e410d30e635e7aa4e790a6e6575c2c8d05dbd697d9724055d`. Downloaded archive was independently hashed and inspected. Outer artifact contains one nested Windows ZIP; nested ZIP has 114 entries and passed Python ZIP integrity/read checks. The archived `metadata/windows-runtime-inventory.json` was parsed directly.

### Verified result

- PyInstaller-resolved UCRT source: `C:\\hostedtoolcache\\windows\\Java_Temurin-Hotspot_jdk\\17.0.21-100000002\\x64\\bin\\ucrtbase.dll`.
- Bundled UCRT: one copy; exact source SHA-256 match: one candidate.
- ProductVersion: `10.0.26100.1742`.
- Bundled API-set DLLs: **42**.
- Same-name source DLLs found beside the resolved UCRT: **42**.
- Exact SHA-256 matches: **42 of 42**.
- Hash mismatches: **0**; missing source candidates: **0**.
- Windows PE inventory: **61** files; schema version 1.

This establishes that, for this CI build, the bundled UCRT and all 42 bundled API-set DLLs are byte-identical to the corresponding files in the same Temurin JDK toolcache directory used by PyInstaller. It is a reproducible build-path/hash finding, not proof that Temurin authored the Microsoft binaries or that copying the files into a separately distributed application is permitted.

The Adoptium documentation cited in the preceding section identifies the corresponding UCRT payload as originating from Windows 11 SDK 10.0.26100.1742. The exact SDK Redist package has **not** yet been independently downloaded and hash-compared against all 43 files, and the applicable Microsoft SDK REDIST list/license has not yet been retained as release evidence. Therefore the legal redistribution gate remains open.

**Decision:** no UCRT or API-set DLL was removed, replaced or modified. Do not mark the Windows runtime/legal packaging gate complete until the exact SDK payload and redistribution terms are verified and a clean Windows 10/11 acceptance test informs the packaging decision.


## Preliminary Microsoft REDIST list cross-check — 25.12.2026

The current Microsoft online Windows SDK REDIST page states that it was updated on **2024-10-21** and that unmodified object-code files listed there may be redistributed only subject to the applicable SDK license terms and additional conditions. Its x64 UCRT section explicitly lists `ucrtbase.dll` and 38 API-set DLL names. Comparing that published x64 filename list with the 42 API-set DLLs in the inspected Fluxus archive gives:

- Listed by the current online x64 UCRT REDIST list: **38/42** API-set filenames.
- Not found by filename in that online list: **4/42**:
  - `api-ms-win-core-fibers-l1-1-0.dll`
  - `api-ms-win-core-fibers-l1-1-1.dll`
  - `api-ms-win-core-kernel32-legacy-l1-1-1.dll`
  - `api-ms-win-core-sysinfo-l1-2-0.dll`
- `ucrtbase.dll` itself is explicitly present in the x64 UCRT section.

Official references:
- Microsoft Windows SDK REDIST.TXT list (page states updated 2024-10-21): https://learn.microsoft.com/en-us/legal/windows-sdk/redist
- Microsoft Windows SDK license terms, section 2(a), including the REDIST.TXT/online-list distribution grant and conditions: https://learn.microsoft.com/en-us/legal/windows-sdk/license
- Microsoft UCRT deployment guidance: https://learn.microsoft.com/en-us/cpp/porting/upgrade-your-code-to-the-universal-crt

**Important limitation:** this is a filename comparison against the currently published online list, not yet a definitive license determination for SDK 10.0.26100.1742. The exact SDK installation's version-specific `Redist.txt` (if present/applicable), SDK license payload, and any separate terms governing these four files have not yet been obtained and reviewed. The online page's 2024 update date predates the SDK/DevKit version identified by Adoptium. Therefore the four names are **unresolved licensing exceptions**, not a conclusion that redistribution is prohibited or permitted.

**Release decision:** do not approve the current 42-file app-local API-set payload for redistribution yet. Obtain the exact SDK 10.0.26100.1742 installer/package contents and its applicable REDIST/license files; verify whether the four exceptions are included in a version-specific redistribution grant or otherwise covered. Do not delete or replace any of the four files until the build/runtime dependency and clean Windows behavior are tested.


## Exact Windows SDK UCRT payload and REDIST review — 26.12.2026

**Exact source package:** Windows SDK for Windows 11 10.0.26100.1742, released September 2024. Microsoft archive entry: https://learn.microsoft.com/en-us/windows/apps/windows-sdk/downloads-archive. Adoptium's reproducible Windows ReDist DevKit guide identifies the same SDK version and UCRT Redist tree.

**Audit workflow:** [Windows SDK REDIST audit run 51902359523](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51902359523), job 160468536943 — success.  
**Audit code checkpoint:** aca0b68094a295cb7b2ca7b7c609de6b0c27b7bf.  
**Audit artifact:** [windows-sdk-redist-audit, artifact 17894715404](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/51902359523/artifacts/17894715404), digest sha256:81a9ab82000f066ce0677ad663ece42373b650ff2d4c6efd9ddbce67e6636f97.

### Exact binary provenance — confirmed

The Microsoft bootstrapper was downloaded from the SDK archive's installer URL and verified:
- ProductVersion/FileVersion: 10.1.26100.1742
- Authenticode: Valid, signer Microsoft Corporation
- Bootstrapper SHA-256: A8E6B6CC2DCEC9FDD4C35553A4CBF288C9CE5E4761D7A2762F06A3A95F1E530D

A full offline layout was downloaded without installing or changing the runner's existing Visual Studio/SDK: 291 files, 93 MSI packages, 195 CABs, total 1,139,753,059 bytes. The SDK's Universal CRT Redistributable-x86_en-us.msi was verified by SHA-256 1D79F5C134FD2A802D79459F7AC4D84DC40E6DB48C8C3CAE7175E595838C9BDB and administratively extracted (msiexec /a, exit code 0; no feature installation). Its extracted tree contains the official UCRT path Windows Kits/10/Redist/10.0.26100.0/ucrt/DLLs/x64.

The direct comparison between that extracted SDK payload and the Windows bundle produced:
- Expected files: **43** (one ucrtbase.dll + 42 API-set DLLs).
- Exact SHA-256 matches: **43/43**.
- Hash mismatches: **0**.
- Missing source files: **0**.
- ProductVersion for every matched file: 10.0.26100.1742.

This closes the source-provenance question for the current bundle: the DLLs staged in the hosted Temurin JDK directory and collected by PyInstaller are byte-identical to the files in Microsoft's SDK 10.0.26100.1742 UCRT Redistributable MSI. The exact x64 ucrtbase.dll hash remains 2E5FB14B7BF8540278F3614A12F0226E56A7CC9E64B81CBD976C6FCF2F71CBFB.

### Redistribution review — four API-set files remain unapproved

The extracted SDK offline layout and the three administratively extracted MSI package trees did not contain a separate Redist.txt or license/notice text file. Microsoft's published Windows SDK license terms say distributable object code is the code listed in REDIST.TXT files / the REDIST.TXT list, and impose additional distribution requirements: https://learn.microsoft.com/en-us/legal/windows-sdk/license.

The current Microsoft online SDK REDIST list states it was updated **2024-10-21** and explicitly enumerates the redistributable x64 UCRT filenames: https://learn.microsoft.com/en-us/legal/windows-sdk/redist. It includes ucrtbase.dll and **38 of the 42** API-set filenames in our bundle. It does not list these four files:

1. api-ms-win-core-fibers-l1-1-0.dll
2. api-ms-win-core-fibers-l1-1-1.dll
3. api-ms-win-core-kernel32-legacy-l1-1-1.dll
4. api-ms-win-core-sysinfo-l1-2-0.dll

The exact SDK MSI proves these four are included in the SDK's UCRT payload and their product version/hash match the bundled files; **that fact alone does not grant redistribution rights**. The public license grant and current REDIST list do not provide an affirmative listing for those four names. This is a release/legal blocker, not a finding that the files are modified or unsafe. The other 38 API-set names and ucrtbase.dll are explicitly present in the published x64 list, subject to all conditions in the SDK license.

**Decision:** mark exact source provenance as confirmed, but keep app-local runtime redistribution **not approved** until Microsoft gives written clarification or an applicable version-specific redistribution grant for the four unlisted files. Do not delete, replace or alter any DLL as part of this audit. Before any packaging change, test the actual runtime dependency set and clean Windows 10/11 launch behavior. This checkpoint does not change any of the six project readiness scores.


## Isolated UCRT pruning smoke test — 27.12.2026

**Workflow:** [Desktop bundles run 52074215058](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52074215058), Windows job 161015733492 — success.  
**Audit artifact:** [windows-ucrt-pruning-audit, artifact 17961836238](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52074215058/artifacts/17961836238).  
**Audit script:** scripts/audit-windows-ucrt-pruning.py.

### Static PE import graph

The script inspected all 61 EXE/DLL files in the newly built Windows bundle. The four unlisted API-set DLLs have exactly one importer each: _internal/ucrtbase.dll. No other bundled PE imports those four files directly. No bundled PE directly imports ucrtbase.dll.

### Isolated copy experiment

The test ran the baseline executable, then copied the entire bundle to a temporary directory and removed only these five files from the temporary copy:
- _internal/ucrtbase.dll
- _internal/api-ms-win-core-fibers-l1-1-0.dll
- _internal/api-ms-win-core-fibers-l1-1-1.dll
- _internal/api-ms-win-core-kernel32-legacy-l1-1-1.dll
- _internal/api-ms-win-core-sysinfo-l1-2-0.dll

Results:
- Baseline FluxusLima.exe --version: exit 0.
- Baseline FluxusLima.exe --help: exit 0.
- Temporary copy without the five files, --version: exit 0.
- Temporary copy without the five files, --help: exit 0.
- Exactly the five expected files were removed from the temporary copy.
- Original build bundle modified: **false**.
- Overall diagnostic: **success**.

This demonstrates that the current frozen executable can complete its command-line startup/help path on the current GitHub-hosted Windows runner without the app-local UCRT binary and the four DLLs that it imports. It is consistent with Microsoft's deployment guidance that Windows 10/11 always use the system-directory UCRT, even when an app-local copy is present: https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment.

### Scope and release gate

This is a focused loader/CLI smoke test, **not** a full GUI/WebView acceptance test and **not** a clean Windows 10/11 device matrix. It does not by itself authorize a release packaging change. The five files remain in the committed build configuration and release archive. Next validation should start the actual desktop process from the pruned copy, check the loopback UI endpoint, and perform clean Windows 10/11 acceptance before changing the production bundle. The audit report is retained as a CI artifact.


### Full desktop process and loopback UI test — 27.12.2026

The follow-up audit now starts the real frozen desktop process from both the original bundle and the isolated pruned copy, requests the local UI over loopback, and inspects the loaded UCRT module path.

**Workflow:** [Desktop bundles run 52074471856](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52074471856), Windows job 161016540239 — audit step succeeded.  
**Audit artifact:** [windows-ucrt-pruning-audit, artifact 17961502611](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52074471856/artifacts/17961502611).

| Test | Original bundle | Temporary copy without five files |
|---|---:|---:|
| CLI --version / --help | pass | pass |
| Desktop process stayed alive | pass | pass |
| GET http://127.0.0.1:<port>/ | HTTP 200 | HTTP 200 |
| Content type | text/html | text/html |
| Loaded ucrtbase.dll | C:\Windows\System32\ucrtbase.dll | C:\Windows\System32\ucrtbase.dll |

Both launches returned the actual Fluxus Lima UI page, and the process remained alive after the HTTP request. The runtime inspection confirmed that both processes loaded UCRT from the Windows System32 directory, not from the application bundle. The only files removed in the pruned experiment were the app-local ucrtbase.dll and the four disputed API-set DLLs. The original bundle remained unchanged.

**Interpretation:** on the tested hosted Windows runner, the application starts its real desktop process and serves its loopback UI with the five files absent. This is strong evidence that the five-file app-local UCRT set is unnecessary for this runtime path. Microsoft's UCRT deployment documentation states that Windows 10/11 always use the system-directory UCRT even when an app-local copy is present.

**Remaining limitation:** the runner is not a clean consumer Windows 10/11 device matrix. Do not remove the files from the production packaging configuration yet. The next acceptance gate is a clean Windows 10 and Windows 11 test on target devices/builds, followed by review of the final release archive. The current evidence is diagnostic, not legal advice or a blanket redistribution approval.

## Full desktop UCRT pruning audit and current archive verification — 27.12.2026

**Code checkpoint:** 950bfa6c4e4980d5408943420b289344b5c252d4.
**Desktop workflow:** [52088698891](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891), Windows job 161062066972 — success.
**Audit artifact:** [17967960774](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891/artifacts/17967960774) — downloaded and inspected.
**Windows release artifact:** [17967382340](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/actions/runs/52088698891/artifacts/17967382340) — downloaded and inspected.

The updated audit inspected 61 PE files with no import errors. The four disputed API-set files are imported only by the app-local ucrtbase.dll; no bundled PE directly imports ucrtbase.dll.

Both the original bundle and a temporary copy with only the following five files removed passed CLI checks (--version, --help) and the real desktop process/loopback UI check:
- ucrtbase.dll
- api-ms-win-core-fibers-l1-1-0.dll
- api-ms-win-core-fibers-l1-1-1.dll
- api-ms-win-core-kernel32-legacy-l1-1-1.dll
- api-ms-win-core-sysinfo-l1-2-0.dll

Both processes stayed alive and served HTTP 200 with text/html. Runtime inspection reported C:\Windows\System32\ucrtbase.dll for both. The audit JSON confirms the only removed files were the expected five and originalBundleModified was false.

The current Windows release artifact's outer ZIP SHA-256 is 7148fd4a6b7a0ac08cf650098bfbfd47dd94786fd7859829b7878fba2fcd21f3; its nested FluxusLima-windows-x64.zip SHA-256 is 4439a18ab3caf919ad7a203f065f79991984a4290c136db9b705c40853fe6f6c. Both ZIP integrity checks passed; the inner archive contains 114 entries. **All five app-local files are still present in the production archive.** No packaging removal has been made.

**Conclusion:** strong technical evidence on the current GitHub-hosted Windows runner supports removing this app-local five-file set from a future test build, because the tested desktop process uses the OS UCRT. This does not substitute for clean consumer Windows 10/11 acceptance, final archive review, or legal review. Keep the Windows redistribution gate and P1.5 open until those checks are complete.
