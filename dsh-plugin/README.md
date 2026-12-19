# babata-dsh

DeepSeek Harness plugin for [devil-babata](../../README.md) — an **execution-evidence auditor**.

Registers two model tools that shell out to the `babata` CLI:

| tool | parameters | what it does |
|---|---|---|
| `babata_check` | `config?` | runs `babata -c <config> check` and returns each check's status plus findings (read-only) |
| `babata_report` | `config?` | runs `babata -c <config> report` and returns the verdict, the report fingerprint, the output directory and the files written |

It also ships a matching agent skill: [`skills/babata-audit/SKILL.md`](skills/babata-audit/SKILL.md).

## Configuration

The plugin reads these fields from the row's `config` object (edit the row in the profile's `cordis.patch.yml`, or pass `config` on each call); it exports no settings schema.

| field | default | meaning |
|---|---|---|
| `config` | empty | default path to the project's `audit.toml` |
| `command` | `babata` | the CLI executable (set `python` with `args: ["-m", "babata.cli"]` if the console script is not on PATH) |
| `args` | `[]` | arguments prepended before `-c <config> <verb>` |
| `timeoutMs` | `60000` | per-call subprocess timeout |

## Install

1. Install the CLI: `python -m pip install -e <devil-babata checkout>`.
2. Add this directory as a plugin: **Plugins → Add plugin** (or `dsh plugin --profile <profile> add ./dsh-plugin`).
3. Copy `skills/babata-audit/` to `~/.dsh/skills/` so the skill enters the agent skill catalog.

## Limits

- The tools are a thin wrapper: every judgement comes from the `babata` CLI and its five checks.
- `babata_report` writes three files into the project's reports directory.
- MCP is not part of this plugin; it registers native DSH tools.
