# Desktop distribution

## Current build output

The optional desktop shell can be built for Windows and macOS from the matching operating system. The **Desktop bundles** GitHub Actions workflow also builds both targets and stores the ZIP archives as short-lived workflow artifacts (7 days). It does not publish a GitHub Release or create a public installer.

- Windows: `FluxusLima-windows-x64.zip`, containing the complete onedir folder.
- macOS: `FluxusLima-macos.zip`, containing the `.app` bundle.

To run the workflow manually, open the repository's Actions tab, select **Desktop bundles**, and choose **Run workflow**.

## Instructions for pilot users

1. Download the matching artifact from a successful Desktop bundles workflow run.
2. On Windows, extract the complete ZIP folder and start `FluxusLima.exe` from inside `FluxusLima/`. Do not move the executable out of its folder. The WebView2 Runtime is required.
3. On macOS, extract the ZIP and open `FluxusLima.app`. The app uses the system WKWebView.

The application continues to process files locally through its loopback-only server. Building a desktop archive does not enable accounts, telemetry, cloud upload, or synchronization.

## Current limitations

The first bundles are unsigned and not notarized. They are pilot artifacts, not production installers. Depending on operating-system security settings, users may see a warning before opening them. There is no automatic updater. OS compatibility testing, code signing, notarization, installer UX, and update delivery remain separate release gates.

## Maintainer release checklist

1. Ensure the intended commit has passing CI and passing Windows/macOS desktop bundle jobs.
2. Verify each archive contains the correct executable and opens on a clean supported OS.
3. Before public distribution, add Windows code signing and Apple Developer ID signing/notarization.
4. Publish versioned release notes and checksums only after the release gates are complete.
