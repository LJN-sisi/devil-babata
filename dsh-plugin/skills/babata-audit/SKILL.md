---
name: babata-audit
description: Audit whether a reported number was produced by a recorded run — the execution-evidence auditor babata. Use the tools babata_check and babata_report to verify claims against run manifests, a hash chain, measurement-definition fingerprints, sample conservation and measured/derived/assumed kinds.
---

# Babata — execution-evidence audit

## When to use

- The user asks whether some numbers in a paper or report were really produced by a run, whether outputs were edited afterwards, or whether a claim can be traced to its evidence.
- The user wants an audit passport for a project that has an `audit.toml` (with `runs/`, `claims.json`, and the published documents).
- The user asks for a "source audit", "provenance check", "是不是真跑出来的", "源头审查".

Not for: whether the statistics are *correct* (babata compares a document against a run output, not against the world), or for document self-consistency (that is the `auditpipe` / `auditpipe-audit` skill).

## Tools

- `babata_check({"config": "<abs path to audit.toml>"})` — runs the five checks and returns
  `{ok, total, passed, failed, checks: [{name, ok, findings}], findings: [...]}`.
  Read-only. `ok: false` means at least one check reported findings.
- `babata_report({"config": "<abs path to audit.toml>"})` — writes the Audit Passport and returns
  `{ok, verdict, report_sha256, dir, files, summary}`. `dir/REPORT.html` is the reader-facing passport.

`config` may be omitted only when the plugin has a configured default path. If the tools are not
available, run the same commands in the shell: `babata -c <audit.toml> check` / `... report`.

## Reading the result

| check | what a failure means |
|---|---|
| `evidence` | the hash chain is broken, a manifest changed, a run is missing/failed, or an output changed after the run |
| `recompute` | the document's value differs from the value the run's output holds for that claim |
| `spec` | the claim was measured under a different definition (`spec_hash`) than its run |
| `conservation` | a run's `total` is not `used + sum(excluded)` (dropped samples) |
| `kinds` | an `assumed` value reached a published document |

A claim's `value` should be a 3-digit string; `json_path` points into the run's output JSON.

## Boundaries

- **tamper-evident, not tamper-proof**: whoever can rewrite the whole project folder can recompute the chain; anchor `runs/HEAD` elsewhere for more.
- It does not re-derive statistics and does not replace pre-registration.
- It never re-runs anything; spot re-running is out of scope.

## Reporting back

State the verdict, which check failed (if any), the exact finding messages, and the report path.
Do not invent a pass: quote the tool's `checks`/`findings`.
