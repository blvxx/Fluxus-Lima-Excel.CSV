# Desktop bundle builds

The desktop executable is a thin native pywebview window around the same loopback-only local assistant.

## Local build

On Windows or macOS with Python 3.11+:

    python -m pip install ".[desktop,desktop-build]"
    python -m PyInstaller --noconfirm --clean --windowed --name FluxusLima --collect-all webview --collect-data fluxus_lima packaging/desktop/launcher.py

The result is in `dist/FluxusLima/` on Windows and `dist/FluxusLima.app` on macOS. Zip the generated folder or app bundle for distribution.

## Automated builds

Run **Build desktop bundles** from GitHub Actions, or push a `desktop-v*` tag. The workflow builds on native Windows and macOS runners and uploads short-lived workflow artifacts. It does not publish a GitHub Release automatically.

## Platform requirements and trust

- Windows: Microsoft Edge WebView2 Runtime must be installed. The Evergreen Runtime is preferred.
- macOS: the app uses the system WKWebView.
- Initial pilot bundles are not code-signed or notarized. Do not treat them as production installers. Public distribution should add Windows code signing and Apple Developer ID signing/notarization, plus published checksums and a release verification procedure.
- Keep the local server bound to `127.0.0.1`; do not change it to a LAN/public address.
