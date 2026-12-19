# -*- coding: utf-8 -*-
"""Small helpers shared by checks and the runner."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def read(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


def sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_json(path: str | Path):
    return json.loads(read(path))
