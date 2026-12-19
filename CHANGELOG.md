# Changelog

## v0.1.0 — 2026-12-20

First public release of **devil-babata** (command: `babata`), an execution-evidence auditor.

- `babata check` — five checks: `evidence`, `recompute`, `spec`, `conservation`, `kinds`
- `babata drill` — breaks a copy five ways and asserts the right check fires (5 / 5)
- `babata report [--out DIR]` — the Audit Passport: single-file `REPORT.html`, `REPORT.md`, `report.json`
- `babata.evidence.record_run` — manifest + hash chain + `HEAD`
- runnable example under `examples/mini_project/`, 7 tests, GitHub Actions CI
