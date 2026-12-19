# -*- coding: utf-8 -*-
"""Tests for source-audit. No third-party dependencies."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "mini_project"
CONFIG = EXAMPLE / "audit.toml"
sys.path.insert(0, str(ROOT / "src"))

from sourceaudit.evidence import record_run, spec_hash, verify_chain  # noqa: E402


def run(*args, config=CONFIG):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "sourceaudit.cli", "-c", str(config), *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )


class TestSourceAudit(unittest.TestCase):
    def test_1_check(self):
        r = run("check")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.count("[PASS]"), 5, r.stdout)

    def test_2_drill(self):
        r = run("drill")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("5 / 5", r.stdout)

    def test_3_chain_tamper_is_caught(self):
        tmp = Path(tempfile.mkdtemp(prefix="sourceaudit-test-"))
        try:
            dest = tmp / "proj"
            shutil.copytree(EXAMPLE, dest)
            idx = dest / "runs" / "index.jsonl"
            rec = json.loads(idx.read_text(encoding="utf-8").splitlines()[0])
            rec["prev"] = "0" * 64
            idx.write_text(json.dumps(rec, ensure_ascii=False, sort_keys=True,
                                      separators=(",", ":")) + "\n", encoding="utf-8")
            r = run("check", config=dest / "audit.toml")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("evidence", r.stdout)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_4_record_run_and_chain(self):
        tmp = Path(tempfile.mkdtemp(prefix="sourceaudit-rec-"))
        try:
            (tmp / "data").mkdir()
            (tmp / "data" / "in.csv").write_text("x\n1\n", encoding="utf-8")
            (tmp / "out.json").write_text('{"v": 1}', encoding="utf-8")
            spec = {"judge": "v1"}
            record_run(tmp, "r1", spec, inputs=["data/in.csv"], outputs=["out.json"],
                       counts={"total": 1, "used": 1, "excluded": {}})
            self.assertEqual(verify_chain(tmp / "runs"), [])
            record_run(tmp, "r2", spec, inputs=["data/in.csv"], outputs=["out.json"],
                       counts={"total": 1, "used": 1, "excluded": {}})
            self.assertEqual(verify_chain(tmp / "runs"), [])
            self.assertEqual(len((tmp / "runs" / "index.jsonl").read_text().splitlines()), 2)
            m = json.loads((tmp / "runs" / "r1" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m["spec_hash"], spec_hash(spec))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
