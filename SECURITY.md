# Security policy

Fluxus Lima is a local-first catalog inspection tool.

## Reporting a vulnerability

Please do not publish secrets, private catalog files, or exploit details in a public issue. Use GitHub's private vulnerability reporting for this repository when available, or contact the maintainer through the GitHub profile.

## Data handling

- Do not submit customer catalog exports or seller-account tokens in public issues.
- The CLI does not make network requests or connect to marketplace accounts.
- Source files are read-only and are not intentionally modified.
- Audit reports omit raw cell values.
- Comparison reports omit SKU identifiers and raw values unless `--include-values` is explicitly selected.
- Users are responsible for storing and sharing reports according to their data-handling obligations.

Please use synthetic or fully anonymized examples for bug reports.
