# babata — an execution-evidence auditor

**Was this number produced by a real run?**

`devil-babata` (command: `babata`) is an execution-evidence auditor for research claims.
A paper can agree with itself and still be wrong at the root: a number that never came
from a run, an output edited after the run, the same symbol measured under two different
instruments, four failed samples quietly dropped from a denominator.

`babata` checks that layer. It binds every number in your document to a
**recorded run**, fingerprints the measurement definition, enforces
`total == used + excluded`, and keeps the records in an append-only hash chain.

> This is one of two sibling projects:
> - **devil-babata** (this repository, CLI `babata`) — was the number produced by a real run?
> - [`luban-master`](https://github.com/LJN-sisi/luban-master) — does the document agree with itself?
>
> They are independent on purpose: no shared package, no runtime dependency. Use one or both.

## The five checks

| check | rule | what it catches |
|---|---|---|
| `evidence` | the hash chain verifies; every claim's run exists, succeeded, and its output still hashes to what the run recorded | a number with no run behind it; an output edited afterwards |
| `recompute` | the value in the document equals the value extracted from the run's output (`json_path`) | a number that changed after the run |
| `spec` | the claim was measured under the same definition as its run (`spec_hash` = fingerprint of judge / anchor / seed / prompt set) | same name, different instrument |
| `conservation` | every run: `total == used + sum(excluded)` | silently dropped failures, selective reporting |
| `kinds` | every claim is `measured` / `derived` / `assumed`; an `assumed` value never enters a published document | invented numbers |

## Quick start

```bash
python -m pip install -e .          # Python >= 3.11, no dependencies outside the standard library

cd examples/mini_project
babata check                   # five checks
babata drill                   # 5 / 5 checks fire when provoked
babata report                  # -> reports/REPORT.md
```

Expected:

```
[PASS] evidence  (0 finding(s))
[PASS] recompute  (0 finding(s))
[PASS] spec  (0 finding(s))
[PASS] conservation  (0 finding(s))
[PASS] kinds  (0 finding(s))
```

## Recording a run

`run.py` in the example is the whole workflow: compute, write the output, record the run.

```python
from babata.evidence import record_run, spec_hash

# ... your analysis writes runs/r_auc/out.json ...
record_run(".", "r_auc", spec={"judge": "rule-v1", "anchor": "prompt_end", "seed": 0},
           inputs=["data/results.csv"],
           outputs=["runs/r_auc/out.json"],
           counts={"total": 40, "used": 36, "excluded": {"truncated": 4}})
```

`record_run` is the single writer: it hashes inputs and outputs, writes
`runs/<run_id>/manifest.json`, appends a record to `runs/index.jsonl` (each record
carries the hash of the previous one and of its manifest), and moves `runs/HEAD`.

Then `meta/claims.json` binds each number to its run:

```json
{"claims": [{"id": "slope", "value": "0.042", "kind": "derived", "run": "r_auc",
             "output": "runs/r_auc/out.json", "json_path": "slope",
             "spec_hash": "d8a2f52d…"}]}
```

| manifest field | meaning |
|---|---|
| `run_id`, `ts`, `argv` | identity, UTC time, the command that ran |
| `spec` / `spec_hash` | the measurement definition and its fingerprint |
| `inputs`, `outputs` | path + sha256 for each file |
| `counts` | `{total, used, excluded: {reason: n}}` |
| `status`, `exit_code` | whether the run succeeded |

## Configuration

An *audit project* is any directory with an `audit.toml`:

```toml
[paths]
runs = "runs"                     # manifests + hash-chained index + HEAD
claims = "meta/claims.json"       # number -> run binding
documents = ["published/paper.md"]  # text that must never contain an assumed value

[state]
reports = "reports"
```

Paths resolve against the directory holding `audit.toml`, so the project is relocatable.

## Commands

| command | effect |
|---|---|
| `babata check` | run the five checks on the current project |
| `babata drill` | break a throw-away copy five ways and assert the right check fires |
| `babata report [--out DIR]` | write the Audit Passport (see below) |

## What you get: the Audit Passport

`babata report` writes three files to `reports/` (or `--out DIR`):

| file | for | content |
|---|---|---|
| `REPORT.html` | the reader | a single-file **Audit Passport**: verdict, 中文摘要, the five checks, the claim→evidence table, the chain, verify-it-yourself commands, and what the audit does *not* establish |
| `REPORT.md` | terminal / GitHub | the same content as plain Markdown |
| `report.json` | machines | `schema: audit-report/1` — verdict, checks, claims, runs, chain, findings, `report_sha256` |

Open [`docs/sample/REPORT.html`](docs/sample/REPORT.html) to see one (generated from `examples/mini_project`).
The report's own sha256 is computed over the canonical JSON without `generated`, so the same project state always yields the same fingerprint.

## AI plugin (DeepSeek Harness)

`dsh-plugin/` ships a DeepSeek Harness bundle, **babata-dsh**, that registers two model tools —
`babata_check` and `babata_report` — plus a matching skill, `babata-audit`:

```
dsh-plugin/
  package.json  cordis.patch.yml  index.js  client.js  icon.svg  locale/{en,zh}.json  README.md
  skills/babata-audit/SKILL.md
```

Install: `dsh plugin --profile <profile> add ./dsh-plugin` (or **Plugins → Add plugin** → this
directory), then copy `dsh-plugin/skills/babata-audit/` to `~/.dsh/skills/`.
Configure `config` (path to `audit.toml`) in the plugin settings, or pass `{"config": "..."}` on
each call. The plugin needs the `babata` CLI installed (`pip install -e .`).

In the Web GUI the bundle also adds a right-sidebar tab, **Audit passport (source)** (guide page
entry): it shows `REPORT.html` from the most recent `babata_report`, with a small bar to enter the
`audit.toml` path and refresh. Light/dark follows the host theme.

## Tamper evidence, not tamper proof

Everything lives in one folder. Someone who can rewrite the whole folder can also
recompute the chain. What this buys is that edits are *visible*: a changed output, a
changed manifest or a broken link is caught by `evidence`.

To raise the bar, anchor `runs/HEAD` outside the folder: commit `runs/` to a remote,
tag a release, or timestamp the head. A stronger option — spot re-running a sample of
runs in a pinned environment — is deliberately out of scope here (cost).

## What this is not

- Not a statistics checker: it never re-derives a p-value. `recompute` compares a
  declared number against the run's own output, not against the world.
- Not a substitute for pre-registration: `spec_hash` fingerprints a definition; it
  cannot tell whether the definition was written before looking at the data.
- Not tamper proof (see above).

## Why two repositories

A paper-audit pipeline already checks that a document agrees with itself (numbers,
tables, figures, two language versions, byte-identical builds). That layer cannot
tell whether the numbers came from a real run — so the source layer lives apart,
with its own schema, its own example and its own CI.

Design notes and the full rule list are in Chinese: [`docs/architecture.md`](docs/architecture.md), [`docs/checks.md`](docs/checks.md).

## Layout

```
src/babata/
  config.py     audit.toml loader
  util.py       small helpers
  evidence.py   record_run / read_index / verify_chain / spec_hash
  checks.py     the five checks; CHECKS is the registry
  report.py     collect() -> report.json / REPORT.md / REPORT.html
  html_report.py  the Audit Passport HTML (inline CSS, SVG, no assets)
  drill.py      mutations + expected failing check
  cli.py        the `babata` command
examples/mini_project/   runnable example (data -> run -> claims -> documents)
tests/         7 tests (stdlib unittest)
docs/           design notes (Chinese), report guide, sample passport
```

## License

Apache-2.0 — see [`LICENSE`](LICENSE).
