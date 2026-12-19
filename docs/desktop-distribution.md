# Desktop distribution

## Current build output

The optional desktop shell can be built for Windows and macOS from the matching operating system. The **Desktop bundles** GitHub Actions workflow also builds both targets and stores the ZIP archives as short-lived workflow artifacts (7 days). A separate **Desktop release** workflow publishes versioned GitHub Releases when a maintainer pushes a supported `desktop-v*` tag.

- Windows: `FluxusLima-windows-x64.zip`, containing the complete onedir folder.
- macOS: `FluxusLima-macos.zip`, containing the `.app` bundle.

To run the build workflow manually, open the repository's Actions tab, select **Desktop bundles**, and choose **Run workflow**.

To publish a versioned release, first verify that the target commit has passing CI and Windows/macOS desktop bundle checks, then push a tag such as `desktop-v0.1.0`. Alpha/beta/RC tags such as `desktop-v0.1.0a1`, `desktop-v0.1.0b1`, and `desktop-v0.1.0rc1` are marked as pre-releases. The release workflow rebuilds both platform archives and attaches `SHA256SUMS.txt`. It only publishes after both platform builds succeed. Adding this workflow does not itself create a release.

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
4. Push a supported `desktop-vX.Y.Z` tag only after the release gates are complete; the workflow publishes the archives and SHA-256 checksum file.
