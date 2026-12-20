# Changelog

## Unreleased

- DeepSeek Harness AI plugin under `dsh-plugin/`: bundle `babata-dsh` registering the model tools `babata_check` and `babata_report`, plus the agent skill `babata-audit`.
- `dsh-plugin`: right-sidebar page tab **Audit passport (source)** (client.js) that shows `REPORT.html` from `/babata/api/passport`; the palette follows the host theme.
- HTML passport restyled in a Chinese classical look (rice paper, cinnabar seal, vertical title strip, corner ornaments); a failing check tile now lists its findings (message and `where`) in place; palette vars for the sidebar host theme were updated to match.
- HTML passport: trimmed explanatory copy — per-check rule sentences, redundant count/ident/brand labels, command comments, and the long footer are gone; the summary and limits are shorter.
- README: added the Audit Passport preview image (`docs/preview.png`).
- Documentation: rewrote README and `docs/*.md` for clarity (task-oriented README; accurate reference in `checks.md`; corrected exit codes and plugin install notes).
- `report`: documents referenced by absolute path outside the project root no longer fail `found_at`/path computation.

## v0.1.0 — 2026-12-20

First public release of **devil-babata** (command: `babata`), an execution-evidence auditor.

- `babata check` — five checks: `evidence`, `recompute`, `spec`, `conservation`, `kinds`
- `babata drill` — breaks a copy five ways and asserts the right check fires (5 / 5)
- `babata report [--out DIR]` — the Audit Passport: single-file `REPORT.html`, `REPORT.md`, `report.json`
- `babata.evidence.record_run` — manifest + hash chain + `HEAD`
- runnable example under `examples/mini_project/`, 7 tests, GitHub Actions CI
