# Desktop bundle builds

The desktop executable is a thin native pywebview window around the same loopback-only local assistant.

## Local build

Build only on the matching operating system (Windows or macOS), with Python 3.11+:

- Windows PowerShell: `./scripts/build-desktop-windows.ps1`
- macOS: `bash scripts/build-desktop-macos.sh`

Each script installs the optional `desktop` and `desktop-build` extras, builds the onedir package, and verifies that the expected executable exists. The Windows result is in `dist/FluxusLima/`; the macOS result is `dist/FluxusLima.app`.

## Automated builds

Run **Desktop bundles** from GitHub Actions, or let the workflow run after a desktop-related change is pushed to `main`. It builds on native Windows and macOS runners and uploads short-lived workflow artifacts. It does not publish a GitHub Release.

## Platform requirements and trust

- Windows: Microsoft Edge WebView2 Runtime must be installed. The Evergreen Runtime is preferred.
- macOS: the app uses the system WKWebView.
- Initial pilot bundles are unsigned and not notarized. Do not treat them as production installers. Public distribution should add Windows code signing and Apple Developer ID signing/notarization, plus published checksums and a release verification procedure.
- Keep the local server bound to `127.0.0.1`; do not change it to a LAN/public address.
