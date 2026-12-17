# GitHub Copilot instructions

Follow the repository-root [AGENTS.md](../AGENTS.md) for project invariants, architecture, and change workflow. Read [docs/development.md](../docs/development.md) before adding a validation rule, workflow, or correction.

Key requirements:

- Keep catalog processing local and preserve privacy-safe report defaults.
- Never overwrite an input catalog; corrections require preview, explicit selection, source revalidation, and a separate output.
- Keep domain logic in the Python core and reuse it from CLI and web UI.
- Add synthetic regression tests for behavior changes and update [report contracts](../docs/report-contracts.md) if a serialized report shape or privacy behavior changes.
- Keep the web server loopback-only, uploads bounded and temporary, and render untrusted values as text.
- Do not claim a heuristic predicts marketplace acceptance.

- Treat the optional Team API as a separate deployment boundary. Never route local-edition files automatically to it; preserve OIDC, workspace scoping, temporary-upload cleanup, retention and report-redaction invariants.
- Keep desktop as a thin local pywebview shell over the authenticated loopback server; no remote upload or Python-JavaScript bridge.
