# -*- coding: utf-8 -*-
"""Run the five checks and write the reader-facing report.

  reports/REPORT.html   single-file "audit passport" (open in a browser)
  reports/REPORT.md     text twin (terminal / GitHub)
  reports/report.json   machine-readable data (schema audit-report/1)

`collect(cfg)` is the single source of truth; all renderers read its dict.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import evidence as _ev
from .checks import CHECKS, Finding
from .config import Config
from .util import load_json, read, sha256

SCHEMA = "audit-report/1"

RULE = {
    "evidence": "the hash chain verifies; every claim's run succeeded and its output still hashes to what the run recorded",
    "recompute": "the value in the document equals the value extracted from the run's output",
    "spec": "the claim was measured under the same definition as its run",
    "conservation": "every run: total == used + sum(excluded)",
    "kinds": "assumed values never reach a published document",
}


@dataclass
class CheckResult:
    name: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(f.level == "error" for f in self.findings)


def run_checks(cfg: Config, only: list[str] | None = None) -> list[CheckResult]:
    out = []
    for name, fn in CHECKS:
        if only and name not in only:
            continue
        out.append(CheckResult(name, fn(cfg)))
    return out


def render(results: list[CheckResult]) -> str:
    lines = []
    for r in results:
        mark = "PASS" if r.ok else "FAIL"
        lines.append(f"[{mark}] {r.name}  ({len(r.findings)} finding(s))")
        for f in r.findings[:8]:
            lines.append(f"        - {f.message}  {f.where}")
        if len(r.findings) > 8:
            lines.append(f"        ... and {len(r.findings) - 8} more")
    return "\n".join(lines)


def all_ok(results: list[CheckResult]) -> bool:
    return all(r.ok for r in results)


# --------------------------------------------------------------------------- #
# collect
# --------------------------------------------------------------------------- #
def _claims(cfg: Config) -> list[dict]:
    if not (cfg.claims and cfg.claims.exists()):
        return []
    return load_json(cfg.claims).get("claims", [])


def _dig(obj, dotted: str):
    for key in dotted.split("."):
        if isinstance(obj, dict) and key in obj:
            obj = obj[key]
        else:
            return None
    return obj


def _rel(cfg: Config, path: Path) -> str:
    """A display path: project-relative when possible, absolute for external documents."""
    try:
        return path.relative_to(cfg.root).as_posix()
    except ValueError:
        return path.as_posix()


def _found_at(cfg: Config, value: str) -> str:
    for d in cfg.documents:
        if not d.exists():
            continue
        for i, line in enumerate(read(d).splitlines(), 1):
            if value in line:
                return f"{_rel(cfg, d)}:{i}"
    return ""


def _claim_ok(cfg: Config, c: dict, chain_ok: bool) -> bool:
    run = c.get("run")
    m = cfg.runs / str(run) / "manifest.json"
    if not m.exists():
        return False
    man = load_json(m)
    if man.get("status") != "success":
        return False
    outs = {o["path"]: o["sha256"] for o in man.get("outputs", [])}
    path = c.get("output", "")
    if path not in outs:
        return False
    if not (cfg.root / path).exists() or sha256(cfg.root / path) != outs[path]:
        return False
    got = _dig(load_json(cfg.root / path), c.get("json_path", ""))
    try:
        if got is None or abs(float(got) - float(c.get("value"))) > 5e-4:
            return False
    except (TypeError, ValueError):
        return str(got) == str(c.get("value"))
    if c.get("spec_hash") != man.get("spec_hash"):
        return False
    kind = c.get("kind")
    if kind not in ("measured", "derived", "assumed"):
        return False
    if kind == "assumed":
        published = "\n".join(read(d) for d in cfg.documents if d.exists())
        if str(c.get("value")) in published:
            return False
    return True


def _report_sha(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k not in ("generated", "report_sha256")}
    blob = json.dumps(body, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def collect(cfg: Config) -> dict:
    results = run_checks(cfg)
    recs = _ev.read_index(cfg.runs)
    problems = _ev.verify_chain(cfg.runs)
    head = ""
    h = cfg.runs / "HEAD"
    if h.exists():
        head = h.read_text(encoding="utf-8").strip()

    index = {r.get("run"): r for r in recs}
    claims = []
    for c in _claims(cfg):
        run = str(c.get("run"))
        man_sha = (index.get(run) or {}).get("manifest_sha256", "")
        mp = cfg.runs / run / "manifest.json"
        man = load_json(mp) if mp.exists() else {}
        outs = {o["path"]: o["sha256"] for o in man.get("outputs", [])}
        claims.append({
            "id": c.get("id"),
            "value": str(c.get("value")),
            "kind": c.get("kind"),
            "run": run,
            "json_path": c.get("json_path"),
            "spec_hash": c.get("spec_hash", ""),
            "output": c.get("output"),
            "output_sha": outs.get(c.get("output", ""), ""),
            "manifest_sha": man_sha,
            "found_at": _found_at(cfg, str(c.get("value"))),
            "ok": _claim_ok(cfg, c, not problems),
        })

    runs = []
    for r in recs:
        rid = r.get("run")
        mp = cfg.runs / str(rid) / "manifest.json"
        man = load_json(mp) if mp.exists() else {}
        runs.append({
            "id": rid,
            "ts": man.get("ts", ""),
            "status": man.get("status", ""),
            "spec_hash": man.get("spec_hash", ""),
            "counts": man.get("counts", {}),
            "manifest_sha": r.get("manifest_sha256", ""),
            "seq": r.get("seq"),
        })

    documents = []
    for d in cfg.documents:
        if d.exists():
            txt = read(d)
            documents.append({
                "path": _rel(cfg, d),
                "sha256": sha256(d),
                "lines": len(txt.splitlines()),
            })

    findings = [{"check": r.name, "message": f.message, "where": f.where}
                for r in results for f in r.findings if f.level == "error"]

    checks = [{"name": r.name, "ok": r.ok, "findings": len(r.findings),
               "rule": RULE.get(r.name, "")} for r in results]

    data = {
        "schema": SCHEMA,
        "tool": {"name": "babata", "version": "0.1.0", "repo": "devil-babata"},
        "project": cfg.root.name,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "verdict": "pass" if all(r.ok for r in results) else "fail",
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for c in checks if c["ok"]),
            "failed": sum(1 for c in checks if not c["ok"]),
            "claims": len(claims),
            "runs": len(runs),
            "documents": len(documents),
        },
        "checks": checks,
        "claims": claims,
        "runs": runs,
        "chain": {"records": len(recs), "head": head, "verified": not problems},
        "documents": documents,
        "findings": findings,
        "report_sha256": "",
    }
    data["report_sha256"] = _report_sha(data)
    return data


# --------------------------------------------------------------------------- #
# markdown
# --------------------------------------------------------------------------- #
def render_markdown(d: dict) -> str:
    s = d["summary"]
    verdict = "AUDITED" if d["verdict"] == "pass" else "FAILED"
    lines = [
        "# Audit Passport — %s" % d["project"],
        "",
        "**%s** — %d/%d checks passed · %d claims · %d recorded run(s) · chain head `%s`"
        % (verdict, s["passed"], s["checks"], s["claims"], s["runs"], (d["chain"]["head"] or "—")[:12]),
        "",
        "> Generated by %s %s · report sha256 `%s`"
        % (d["tool"]["name"], d["tool"]["version"], d["report_sha256"][:16]),
        "",
        "## 中文摘要",
        "",
    ]
    if d["verdict"] == "pass":
        lines.append("- %d 条检查全部通过；%d 个数字都绑定到已记录的运行。" % (s["checks"], s["claims"]))
        lines.append("- 哈希链完整，链头 `%s`。" % (d["chain"]["head"] or "—")[:16])
        lines.append("- 无 `assumed` 值进入发表文本。")
    else:
        lines.append("- **%d 条检查报告了问题**，见下文 Findings。" % s["failed"])
    lines += ["", "## Checks", "", "| check | status | rule |", "|---|---|---|"]
    for c in d["checks"]:
        lines.append("| %s | %s | %s |" % (c["name"], "PASS" if c["ok"] else "FAIL", c["rule"]))
    lines += ["", "## Claims → evidence", "",
              "| claim | value | kind | run | json_path | output sha | spec sha | found at |", "|---|---|---|---|---|---|---|---|"]
    for c in d["claims"]:
        lines.append("| %s | `%s` | %s | %s | %s | `%s` | `%s` | %s |"
                     % (c["id"], c["value"], c["kind"], c["run"], c["json_path"],
                        (c["output_sha"] or "")[:10], (c["spec_hash"] or "")[:10],
                        ("`" + c["found_at"] + "`") if c["found_at"] else "—"))
    lines += ["", "## The chain", ""]
    for r in d["runs"]:
        cnt = r.get("counts") or {}
        lines.append("- run `%s` of %s · manifest `%s` · counts %s"
                     % (r["id"], r["ts"], (r["manifest_sha"] or "")[:12], json.dumps(cnt, ensure_ascii=False)))
    lines.append("- chain verified: **%s** · head `%s`" % ("yes" if d["chain"]["verified"] else "NO",
                                                           d["chain"]["head"] or "—"))
    lines += ["", "## Verify it yourself", "", "```", "babata check", "```", ""]
    if d["findings"]:
        lines += ["## Findings", ""]
        for f in d["findings"]:
            lines.append("- **%s** — %s (%s)" % (f["check"], f["message"], f["where"] or "—"))
        lines.append("")
    lines += ["## What this does not establish", "",
              "- tamper-evident, not tamper-proof",
              "- it checks agreement with the run, not whether the run is right",
              "- `recompute` compares the document with the run output, not with the world",
              "- it cannot replace pre-registration, and it does not re-run anything", ""]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# write
# --------------------------------------------------------------------------- #
def write_report(cfg: Config, out_dir: str | Path | None = None) -> dict:
    from . import html_report

    data = collect(cfg)
    out = Path(out_dir) if out_dir else cfg.reports_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    (out / "REPORT.md").write_text(render_markdown(data), encoding="utf-8")
    (out / "REPORT.html").write_text(html_report.render_html(data), encoding="utf-8")
    return {"dir": str(out), "verdict": data["verdict"], "sha": data["report_sha256"]}
