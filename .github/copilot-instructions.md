# GitHub Copilot instructions

The repository-root [AGENTS.md](../AGENTS.md) is authoritative for all coding-agent work. Read it before editing.

For every non-trivial task, also read:

- [Development control center](../docs/DEVELOPMENT_CONTROL_CENTER_RU.md)
- [Safe change protocol](../docs/SAFE_CHANGE_PROTOCOL_RU.md)
- [Roadmap to 8/10](../docs/ROADMAP_8_OF_10_RU.md)
- [Quality gates](../docs/QUALITY_GATES_RU.md)
- [Developer guide](../docs/development.md)

Non-negotiable requirements:

- Preserve source catalogs byte-for-byte. Corrections are opt-in, preview-first and written to a separate copy.
- Never mutate the user's local SQLite history without explicit scope, a verified SQLite online backup, a disposable migration test and a restore plan.
- Never use destructive Git commands, force push, broad deletion or history rewriting. Respect the main-branch workflow and expected SHA.
- Keep local workflows loopback-only and offline with respect to marketplace accounts. No telemetry, automatic upload or silent sync.
- Do not expose product values, SKUs, filenames, secrets or customer data in ordinary reports, logs, tests or CI.
- Treat all uploaded content as untrusted; render as text and preserve formula-injection and XLSX formula protections.
- Make the smallest coherent change, add synthetic regression tests, preserve profile/report/CLI compatibility and update CHANGELOG/docs.
- Never claim a test, manual check, audit or release passed unless evidence exists.
- Do not advance to a subsequent roadmap item without user approval when working step-by-step.
