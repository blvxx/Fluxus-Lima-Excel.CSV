# Desktop distribution

## What gets published

Pushing a version tag in the form `desktop-vMAJOR.MINOR.PATCH` starts the desktop release workflow. It builds the existing PyInstaller onedir application on Windows and macOS, packages each output as a ZIP archive, and attaches both archives to a GitHub Release.

- `FluxusLima-windows-x64.zip` contains the complete Windows onedir folder.
- `FluxusLima-macos.zip` contains the macOS `.app` bundle built on the macOS hosted runner.
- `SHA256SUMS.txt` contains SHA-256 checksums for both archives.

Tags ending in an alpha, beta, or release-candidate suffix (for example, `desktop-v0.1.0a1`) are published as prereleases. A plain version tag is published as a regular release.

Downloads are published at [GitHub Releases](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/releases). The workflow verifies that the tag already exists and does not create or move tags.

## Instructions for users

1. Open the [Releases page](https://github.com/blvxx/Fluxus-Lima-Excel.CSV/releases) and choose a version.
2. Download the archive for your operating system.
3. On Windows, extract the entire ZIP folder and start `FluxusLima.exe` from inside `FluxusLima/`. Do not move the executable out of its folder. The WebView2 Runtime is required.
4. On macOS, extract the ZIP and move `FluxusLima.app` to Applications.
5. Download `SHA256SUMS.txt` alongside your archive. On macOS, verify the macOS archive with `grep 'FluxusLima-macos.zip' SHA256SUMS.txt | shasum -a 256 -c -`. On Linux, replace the filename with the archive you downloaded and pipe the matching line to `sha256sum -c -`. On Windows, run `Get-FileHash .\\FluxusLima-windows-x64.zip -Algorithm SHA256` and compare the `Hash` value with the Windows line in `SHA256SUMS.txt`.

The application continues to process files locally through its loopback-only server. Publishing a desktop archive does not enable accounts, telemetry, cloud upload, or synchronization.

## Current limitations

The first archives are unsigned and not notarized. They are portable onedir bundles, not setup installers. Depending on operating-system security settings, users may see a warning before opening them. There is no automatic updater. OS compatibility testing, code signing, notarization, installer UX, and update delivery remain separate release gates.

## Maintainer release procedure

1. Ensure the intended commit has passing CI and passing Windows/macOS desktop bundle jobs.
2. Create and push an annotated tag from that exact commit, for example:

   ```bash
   git tag -a desktop-v0.1.0a2 -m "Fluxus Lima desktop v0.1.0a2" <commit>
   git push origin desktop-v0.1.0a2
   ```

3. Confirm that the **Desktop release** workflow builds both archives and creates the GitHub Release.
4. Verify the published assets and release notes from the Releases page.

A release tag is immutable for this workflow: if a release already exists or an asset build fails, fix the issue and publish a new version tag rather than replacing an existing release.
