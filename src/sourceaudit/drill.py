# -*- coding: utf-8 -*-
"""Drills: break a throw-away copy of the project on purpose and assert that the
expected check reports an error."""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from .checks import check_map
from .config import load

IGNORE = {"reports", "__pycache__", ".git", ".venv"}


def _copy_project(root: Path, dest: Path) -> None:
    def ignore(_dir, names):
        return [n for n in names if n in IGNORE]

    shutil.copytree(root, dest, ignore=ignore, dirs_exist_ok=True)


def _claims_edit(root: Path, fn) -> None:
    p = root / "meta/claims.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _m_evidence(root: Path) -> None:
    p = root / "runs/r_auc/out.json"
    p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")


def _m_recompute(root: Path) -> None:
    def fn(d):
        d["claims"][0]["value"] = "0.999"
    _claims_edit(root, fn)


def _m_spec(root: Path) -> None:
    def fn(d):
        d["claims"][0]["spec_hash"] = "0" * 64
    _claims_edit(root, fn)


def _m_conservation(root: Path) -> None:
    p = root / "runs/r_auc/manifest.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["counts"]["total"] = int(d["counts"]["total"]) + 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def _m_kinds(root: Path) -> None:
    def fn(d):
        d["claims"][0]["kind"] = "assumed"
    _claims_edit(root, fn)


DRILLS = [
    ("evidence: output changed after the run", _m_evidence, "evidence"),
    ("recompute: document value differs from the run output", _m_recompute, "recompute"),
    ("spec: claim measured under another definition", _m_spec, "spec"),
    ("conservation: used + excluded != total", _m_conservation, "conservation"),
    ("kinds: assumed value appears in a published document", _m_kinds, "kinds"),
]


def run(cfg) -> list[dict]:
    out = []
    for name, mutate, target in DRILLS:
        tmp = Path(tempfile.mkdtemp(prefix="sourceaudit-drill-"))
        try:
            _copy_project(cfg.root, tmp)
            mutate(tmp)
            tcfg = load(tmp / cfg.path.name)
            findings = check_map()[target](tcfg)
            out.append({"name": name, "expect": target,
                        "caught": any(f.level == "error" for f in findings)})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return out
