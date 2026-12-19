# -*- coding: utf-8 -*-
"""Configuration: every project-specific path lives in audit.toml."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    path: Path
    root: Path
    runs: Path
    claims: Path
    documents: tuple[Path, ...]
    reports_dir: Path


def _p(root: Path, value: str | None) -> Path | None:
    if not value:
        return None
    q = Path(value)
    return q if q.is_absolute() else (root / q)


def load(config_path: str | os.PathLike = "audit.toml") -> Config:
    """Read audit.toml. All relative paths resolve against the config's directory."""
    path = Path(config_path).resolve()
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    root = path.parent
    p = data.get("paths", {})
    s = data.get("state", {})
    return Config(
        path=path,
        root=root,
        runs=_p(root, p.get("runs", "runs")),
        claims=_p(root, p.get("claims", "claims.json")),
        documents=tuple(_p(root, v) for v in p.get("documents", [])),
        reports_dir=_p(root, s.get("reports", "reports")),
    )
