# -*- coding: utf-8 -*-
"""The five checks. Each check is a pure function: Config -> list[Finding]."""
from __future__ import annotations

from dataclasses import dataclass

from . import evidence as _ev
from .config import Config
from .util import load_json, read, sha256


@dataclass(frozen=True)
class Finding:
    check: str
    message: str
    where: str = ""
    level: str = "error"


def _claims(cfg: Config) -> list[dict]:
    if not (cfg.claims and cfg.claims.exists()):
        return []
    return load_json(cfg.claims).get("claims", [])


def _manifest(cfg: Config, run: str) -> dict | None:
    p = cfg.runs / run / "manifest.json"
    return load_json(p) if p.exists() else None


# --------------------------------------------------------------------------- #
# 1. evidence: is there a recorded, unchanged run behind each claim?
# --------------------------------------------------------------------------- #
def check_evidence(cfg: Config) -> list[Finding]:
    out = [Finding("evidence", p) for p in _ev.verify_chain(cfg.runs)]
    index = {r.get("run"): r for r in _ev.read_index(cfg.runs)}
    for c in _claims(cfg):
        run = c.get("run")
        cid = c.get("id")
        if run not in index:
            out.append(Finding("evidence", f"claim {cid} has no recorded run ({run})"))
            continue
        m = _manifest(cfg, run)
        if m is None:
            continue  # already reported by verify_chain
        if m.get("status") != "success":
            out.append(Finding("evidence", f"claim {cid} points at a non-success run ({run})"))
        outs = {o["path"]: o["sha256"] for o in m.get("outputs", [])}
        path = c.get("output")
        if path and path not in outs:
            out.append(Finding("evidence", f"claim {cid} output {path} is not declared by the run"))
        elif path and (cfg.root / path).exists() and sha256(cfg.root / path) != outs[path]:
            out.append(Finding("evidence", f"output changed since the run was recorded: {path}"))
    return out


# --------------------------------------------------------------------------- #
# 2. recompute: the value in the document equals what the run output says
# --------------------------------------------------------------------------- #
def _dig(obj, dotted: str):
    for key in dotted.split("."):
        if isinstance(obj, dict) and key in obj:
            obj = obj[key]
        else:
            return None
    return obj


def check_recompute(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for c in _claims(cfg):
        cid, path, jp, val = c.get("id"), c.get("output"), c.get("json_path"), c.get("value")
        if not path or not jp or val is None:
            continue
        if not (cfg.root / path).exists():
            out.append(Finding("recompute", f"claim {cid}: output missing ({path})"))
            continue
        got = _dig(load_json(cfg.root / path), jp)
        if got is None:
            out.append(Finding("recompute", f"claim {cid}: path {jp} not found in {path}"))
            continue
        try:
            if abs(float(got) - float(val)) > 5e-4:
                out.append(Finding("recompute", f"claim {cid}: document says {val}, run output says {got}"))
        except (TypeError, ValueError):
            if str(got) != str(val):
                out.append(Finding("recompute", f"claim {cid}: document says {val}, run output says {got}"))
    return out


# --------------------------------------------------------------------------- #
# 3. spec: the claim was measured under the same definition as its run
# --------------------------------------------------------------------------- #
def check_spec(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    for c in _claims(cfg):
        m = _manifest(cfg, str(c.get("run")))
        if m is None:
            continue
        if c.get("spec_hash") != m.get("spec_hash"):
            out.append(Finding("spec", f"claim {c.get('id')} was measured under a different "
                                       f"definition than run {c.get('run')}"))
    return out


# --------------------------------------------------------------------------- #
# 4. conservation: total == used + sum(excluded), per run
# --------------------------------------------------------------------------- #
def check_conservation(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    if not cfg.runs.exists():
        return out
    for mpath in sorted(cfg.runs.glob("*/manifest.json")):
        m = load_json(mpath)
        counts = m.get("counts") or {}
        if not counts:
            continue
        total = int(counts.get("total", 0))
        used = int(counts.get("used", 0))
        excluded = counts.get("excluded") or {}
        n_ex = sum(int(v) for v in excluded.values())
        if total != used + n_ex:
            out.append(Finding("conservation", f"run {m.get('run_id')}: total {total} != "
                                               f"used {used} + excluded {n_ex}"))
    return out


# --------------------------------------------------------------------------- #
# 5. kinds: measured / derived / assumed; assumed never reaches a published file
# --------------------------------------------------------------------------- #
def check_kinds(cfg: Config) -> list[Finding]:
    out: list[Finding] = []
    published = "\n".join(read(p) for p in cfg.documents if p.exists())
    for c in _claims(cfg):
        kind = c.get("kind")
        if kind not in ("measured", "derived", "assumed"):
            out.append(Finding("kinds", f"claim {c.get('id')}: unknown kind {kind!r}"))
            continue
        if kind == "assumed" and str(c.get("value")) in published:
            out.append(Finding("kinds", f"assumed claim {c.get('id')} ({c.get('value')}) "
                                        "appears in a published document"))
    return out


CHECKS: list[tuple[str, object]] = [
    ("evidence", check_evidence),
    ("recompute", check_recompute),
    ("spec", check_spec),
    ("conservation", check_conservation),
    ("kinds", check_kinds),
]


def check_map() -> dict[str, object]:
    return dict(CHECKS)
