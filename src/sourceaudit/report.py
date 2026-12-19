# -*- coding: utf-8 -*-
"""Run the five checks and write one page: reports/REPORT.md."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import evidence as _ev
from .checks import CHECKS, Finding
from .config import Config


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


def report(cfg: Config) -> str:
    results = run_checks(cfg)
    recs = _ev.read_index(cfg.runs)
    head = ""
    h = cfg.runs / "HEAD"
    if h.exists():
        head = h.read_text(encoding="utf-8").strip()
    rows = [f"| {r.name} | {'PASS' if r.ok else 'FAIL'} | {len(r.findings)} |" for r in results]
    rows.append(f"| runs recorded | — | {len(recs)} |")
    rows.append(f"| HEAD | — | `{head[:16]}…` |" if head else "| HEAD | — | (missing) |")
    lines = [
        "# Source audit report",
        "",
        "| item | status | findings |",
        "|---|---|---|",
        *rows,
        "",
        "## Details",
        "",
        render(results) or "(no findings)",
        "",
    ]
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    out = cfg.reports_dir / "REPORT.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return str(out)
