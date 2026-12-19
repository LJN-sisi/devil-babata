# -*- coding: utf-8 -*-
"""Command line entry point: `babata [options] <command>`."""
from __future__ import annotations

import argparse
import sys

from . import drill, report
from .config import load


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="babata",
        description="Was this number produced by a real run? Evidence, hash chain and claim->run binding.",
    )
    ap.add_argument("-c", "--config", default="audit.toml", help="path to audit.toml")
    ap.add_argument("--version", action="version", version="devil-babata 0.1.0")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="run the five source checks")
    sub.add_parser("drill", help="break a copy on purpose and assert that a check catches it")
    rp = sub.add_parser("report", help="write the Audit Passport (REPORT.html, REPORT.md, report.json)")
    rp.add_argument("--out", default=None, help="output directory (default: reports/)")

    args = ap.parse_args(argv)
    cfg = load(args.config)

    if args.cmd == "check":
        res = report.run_checks(cfg)
        print(report.render(res))
        return 0 if report.all_ok(res) else 1

    if args.cmd == "report":
        out = report.write_report(cfg, args.out)
        print("%s | report sha256 %s" % (out["verdict"].upper(), out["sha"][:16]))
        print("wrote", out["dir"], "(REPORT.html, REPORT.md, report.json)")
        return 0 if out["verdict"] == "pass" else 1

    if args.cmd == "drill":
        res = drill.run(cfg)
        bad = [r for r in res if not r["caught"]]
        for r in res:
            mark = "ok" if r["caught"] else "MISS"
            print(f"[{mark}] drill {r['name']}: expected `{r['expect']}` to fire")
        print(f"drills caught: {len(res) - len(bad)} / {len(res)}")
        return 0 if not bad else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
