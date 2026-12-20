# -*- coding: utf-8 -*-
"""Tests for devil-babata. No third-party dependencies."""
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

from babata.evidence import record_run, spec_hash, verify_chain  # noqa: E402


def run(*args, config=CONFIG):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "babata.cli", "-c", str(config), *args],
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
        tmp = Path(tempfile.mkdtemp(prefix="babata-test-"))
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
        tmp = Path(tempfile.mkdtemp(prefix="babata-rec-"))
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

    def test_5_report_writes_three_files(self):
        tmp = Path(tempfile.mkdtemp(prefix="babata-rep-"))
        try:
            r = run("report", "--out", str(tmp))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for name in ("REPORT.html", "REPORT.md", "report.json"):
                self.assertTrue((tmp / name).exists(), name)
            d = json.loads((tmp / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(d["schema"], "audit-report/1")
            self.assertEqual(d["verdict"], "pass")
            self.assertEqual(d["summary"]["checks"], 5)
            self.assertEqual(len(d["checks"]), 5)
            self.assertTrue(d["report_sha256"])
            h = (tmp / "REPORT.html").read_text(encoding="utf-8")
            self.assertIn("<!doctype html>", h)
            self.assertIn("AUDITED", h)
            self.assertIn("中文摘要", h)
            self.assertIn("What this does not establish", h)
            self.assertNotIn("http://", h)
            self.assertNotIn("https://", h)
            self.assertNotIn("src=", h)
            self.assertNotIn("<link", h)
            self.assertLess(len(h), 200_000)
            self.assertIn("class='seal pass'", h)
            self.assertIn("核查", h)
            self.assertNotIn("class='issues'", h)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_6_report_fingerprint_is_deterministic(self):
        tmp = Path(tempfile.mkdtemp(prefix="babata-det-"))
        try:
            (tmp / "a").mkdir()
            (tmp / "b").mkdir()
            self.assertEqual(run("report", "--out", str(tmp / "a")).returncode, 0)
            self.assertEqual(run("report", "--out", str(tmp / "b")).returncode, 0)
            a = json.loads((tmp / "a" / "report.json").read_text(encoding="utf-8"))
            b = json.loads((tmp / "b" / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(a["report_sha256"], b["report_sha256"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_7_failed_report_is_red(self):
        tmp = Path(tempfile.mkdtemp(prefix="babata-fail-"))
        try:
            dest = tmp / "proj"
            shutil.copytree(EXAMPLE, dest)
            claims = dest / "meta" / "claims.json"
            d = json.loads(claims.read_text(encoding="utf-8"))
            d["claims"][0]["value"] = "0.999"
            claims.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            out = tmp / "rep"
            r = run("report", "--out", str(out), config=dest / "audit.toml")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(rep["verdict"], "fail")
            self.assertTrue(rep["findings"])
            h = (out / "REPORT.html").read_text(encoding="utf-8")
            self.assertIn("FAILED", h)
            self.assertIn("Findings", h)
            self.assertIn("class='issues'", h)
            self.assertIn("claim slope", h)
            self.assertIn("run output says 0.042", h)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_8_report_with_external_document(self):
        tmp = Path(tempfile.mkdtemp(prefix="babata-ext-"))
        try:
            dest = tmp / "proj"
            shutil.copytree(EXAMPLE, dest)
            (tmp / "paper.md").write_text("slope 0.042 and intercept 0.931.\n", encoding="utf-8")
            cfg = dest / "audit.toml"
            text = cfg.read_text(encoding="utf-8").replace(
                'documents = ["published/paper.md"]', 'documents = ["../paper.md"]')
            cfg.write_text(text, encoding="utf-8")
            out = tmp / "rep"
            r = run("report", "--out", str(out), config=cfg)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            d = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(d["verdict"], "pass")
            self.assertTrue(d["documents"][0]["path"].endswith("paper.md"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
