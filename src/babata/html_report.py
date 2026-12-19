# -*- coding: utf-8 -*-
"""Single-file HTML renderer for the Audit Passport (babata theme: ink + vermilion)."""
from __future__ import annotations

import hashlib
import html

CSS = """
:root{
 --ink:#181818; --paper:#f7f3ea; --panel:#fffdf7; --muted:#6f675c; --rule:#d9d2c2;
 --accent:#c0392b; --ok:#1e7a4c; --bad:#b3261e;
 --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Cascadia Mono", monospace;
 --sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
 --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, "Songti SC", "SimSun", serif;
}
@media (prefers-color-scheme: dark){
 :root{--ink:#ece7db; --paper:#111110; --panel:#181614; --muted:#9b937f; --rule:#2e2b25;
       --accent:#ff6a5a; --ok:#4ec27f; --bad:#ff6a5a;}
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--paper); color:var(--ink); font-family:var(--sans); line-height:1.5; font-size:15px}
.sheet{max-width:1000px; margin:0 auto; padding:36px 42px 56px}
.masthead{display:flex; justify-content:space-between; align-items:baseline; border-bottom:1px solid var(--rule); padding-bottom:10px}
.brand{font-family:var(--serif); font-size:17px; letter-spacing:.02em}
.brand b{font-weight:700}
.brand .dot{display:inline-block; width:9px; height:9px; border-radius:50%; background:var(--accent); margin-right:8px; vertical-align:1px}
.meta{font-family:var(--mono); font-size:12px; color:var(--muted)}
.hero{display:flex; gap:28px; align-items:flex-start; padding:34px 0 18px}
.hero-main{flex:1}
.status{font-family:var(--serif); font-size:clamp(44px,7vw,72px); line-height:1.0; letter-spacing:.01em; margin:0}
.status.fail{color:var(--bad)}
.oneline{font-size:18px; margin:14px 0 18px; max-width:620px}
.counts{display:flex; gap:26px; flex-wrap:wrap}
.counts div{min-width:78px}
.counts b{display:block; font-family:var(--serif); font-size:30px; line-height:1.05}
.counts span{font-size:11px; text-transform:uppercase; letter-spacing:.12em; color:var(--muted)}
.ident{text-align:right; min-width:150px}
.ident svg{width:132px; height:132px; border:1px solid var(--rule); background:var(--panel); border-radius:6px; color:var(--accent)}
.ident .sha{font-family:var(--mono); font-size:11px; color:var(--muted); margin-top:6px; word-break:break-all}
.zh{background:var(--panel); border:1px solid var(--rule); border-left:4px solid var(--accent); padding:12px 16px; font-size:14px}
.zh h2{font-size:12px; text-transform:uppercase; letter-spacing:.12em; color:var(--muted); margin:0 0 6px}
.zh ul{margin:0; padding-left:18px}
h2.sec{font-family:var(--serif); font-size:22px; margin:38px 0 12px; padding-bottom:6px; border-bottom:1px solid var(--rule)}
.tiles{display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px}
.tile{border:1px solid var(--rule); background:var(--panel); padding:10px 12px; border-radius:4px}
.tile .row{display:flex; justify-content:space-between; align-items:center}
.tile .nm{font-family:var(--mono); font-size:13px}
.tile .ok{color:var(--ok); font-weight:700}
.tile .bad{color:var(--bad); font-weight:700}
.tile p{font-size:12px; color:var(--muted); margin:6px 0 0}
table{width:100%; border-collapse:collapse; font-size:13px}
th{text-align:left; font-size:10px; text-transform:uppercase; letter-spacing:.1em; color:var(--muted); border-bottom:1px solid var(--rule); padding:6px 8px}
td{padding:7px 8px; border-bottom:1px solid var(--rule); vertical-align:top}
td.mono, code{font-family:var(--mono)}
code{font-size:12px}
.pill{display:inline-block; font-size:10px; padding:1px 7px; border:1px solid var(--rule); border-radius:99px; color:var(--muted)}
.chain{display:flex; align-items:center; flex-wrap:wrap; gap:8px; font-family:var(--mono); font-size:12px}
.block{border:1px solid var(--rule); background:var(--panel); padding:8px 10px; border-radius:4px}
.block b{display:block; font-size:13px; margin-bottom:2px}
.link{color:var(--muted)}
.head{border:1px solid var(--accent); color:var(--accent); padding:8px 10px; border-radius:4px; font-weight:700}
pre{background:var(--panel); border:1px solid var(--rule); padding:12px 14px; overflow:auto; font-family:var(--mono); font-size:12px; border-radius:4px}
.finding{border-left:4px solid var(--bad); background:var(--panel); padding:10px 14px; margin:8px 0}
.finding .ck{font-family:var(--mono); font-size:12px; color:var(--bad)}
.limits ul{margin:0; padding-left:18px; font-size:13px}
.limits li{margin:4px 0}
footer{margin-top:40px; border-top:1px solid var(--rule); padding-top:10px; font-family:var(--mono); font-size:11px; color:var(--muted)}
a{color:var(--accent)}
@media print{
 :root{--ink:#000; --paper:#fff; --panel:#fff; --muted:#555; --rule:#bbb; --accent:#a00; --ok:#0a5; --bad:#a00}
 body{font-size:11px}
 .sheet{padding:0}
 h2.sec{page-break-after:avoid}
 .tile,tr,.finding,pre{page-break-inside:avoid}
}
"""


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def identicon(seed: str, size: int = 9, cell: int = 8) -> str:
    """Deterministic 9x9 mirrored grid from a hex digest (no external assets)."""
    h = hashlib.sha256(seed.encode()).digest()
    half = (size + 1) // 2
    rects = []
    for y in range(size):
        for x in range(half):
            if h[(y * half + x) % len(h)] % 3 == 0:
                for mx in {x, size - 1 - x}:
                    rects.append('<rect x="%d" y="%d" width="%d" height="%d" rx="1.4"/>'
                                 % (mx * cell, y * cell, cell - 1, cell - 1))
    return ('<svg viewBox="0 0 %d %d" role="img" aria-label="chain fingerprint" fill="currentColor">'
            % (size * cell, size * cell) + "".join(rects) + "</svg>")


def _chain_html(d) -> str:
    parts = []
    for i, r in enumerate(d["runs"]):
        if i:
            parts.append('<span class="link">prev →</span>')
        cnt = r.get("counts") or {}
        extra = ""
        if cnt:
            extra = "counts %s" % _e("%s = %s + %s" % (
                cnt.get("total"), cnt.get("used"),
                sum(int(v) for v in (cnt.get("excluded") or {}).values())))
        parts.append('<div class="block"><b>%s</b>manifest <code>%s</code><br>%s</div>'
                     % (_e(r["id"]), _e((r["manifest_sha"] or "")[:12]), _e(extra)))
    head = d["chain"]["head"]
    parts.append('<div class="head">HEAD %s</div>' % _e(head[:16] + "…" if head else "—"))
    return '<div class="chain">' + "".join(parts) + "</div>"


def render_html(d: dict) -> str:
    s = d["summary"]
    ok = d["verdict"] == "pass"
    head = d["chain"].get("head") or d["report_sha256"]
    rows = []
    for c in d["claims"]:
        found = ("<code>%s</code>" % _e(c["found_at"])) if c.get("found_at") else "—"
        rows.append(
            "<tr><td>%s</td><td class='mono'><b>%s</b></td><td><span class='pill'>%s</span></td>"
            "<td class='mono'>%s</td><td class='mono'>%s</td><td class='mono'>%s</td>"
            "<td class='mono'>%s</td><td>%s</td><td>%s</td></tr>"
            % (_e(c["id"]), _e(c["value"]), _e(c["kind"]), _e(c["run"]), _e(c["json_path"]),
               "<code>%s</code>" % _e((c["output_sha"] or "")[:10]),
               "<code>%s</code>" % _e((c["spec_hash"] or "")[:10]),
               found, "✓" if c["ok"] else "✗"))
    tiles = []
    for ck in d["checks"]:
        mark = "<span class='ok'>✓ PASS</span>" if ck["ok"] else "<span class='bad'>✗ FAIL</span>"
        tiles.append("<div class='tile'><div class='row'><span class='nm'>%s</span>%s</div><p>%s</p></div>"
                     % (_e(ck["name"]), mark, _e(ck["rule"])))
    finding_html = ""
    if d["findings"]:
        cards = "".join(
            "<div class='finding'><span class='ck'>%s</span> — %s %s</div>"
            % (_e(f["check"]), _e(f["message"]),
               ("<code>%s</code>" % _e(f["where"])) if f.get("where") else "")
            for f in d["findings"])
        finding_html = "<h2 class='sec'>Findings</h2>" + cards

    if ok:
        zh = ["%d 条检查全部通过；%d 个数字都绑定到已记录的运行。" % (s["checks"], s["claims"]),
              "哈希链完整，链头 <code>%s</code>。" % _e((d["chain"]["head"] or "—")[:16]),
              "无 <code>assumed</code> 值进入发表文本。"]
    else:
        zh = ["<b>%d 条检查报告了问题</b>，见 Findings。" % s["failed"],
              "哈希链仍记录在 <code>%s</code>。" % _e((d["chain"]["head"] or "—")[:16])]
    zh_html = "<div class='zh'><h2>中文摘要</h2><ul>" + "".join("<li>%s</li>" % z for z in zh) + "</ul></div>"

    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Audit Passport — %(project)s — %(verdict)s</title>
<style>%(css)s</style>
</head>
<body>
<main class="sheet">
<header class="masthead">
  <div class="brand"><span class="dot"></span><b>babata</b> · execution-evidence audit</div>
  <div class="meta">%(tool)s %(ver)s · devil-babata</div>
</header>

<section class="hero">
  <div class="hero-main">
    <p class="status%(badcls)s">%(status)s</p>
    <p class="oneline">%(oneline)s</p>
    <div class="counts">
      <div><b>%(nclaims)d</b><span>claims</span></div>
      <div><b>%(nruns)d</b><span>runs</span></div>
      <div><b>%(ndocs)d</b><span>documents</span></div>
      <div><b>%(passed)d/%(checks)d</b><span>checks pass</span></div>
    </div>
  </div>
  <div class="ident">%(ident)s<div class="sha">report sha256<br>%(rsha)s</div></div>
</section>

%(zh)s

<h2 class="sec">Checks</h2>
<div class="tiles">%(tiles)s</div>

<h2 class="sec">Claims → evidence</h2>
<table>
<thead><tr><th>claim</th><th>value</th><th>kind</th><th>run</th><th>json_path</th>
<th>output sha</th><th>spec sha</th><th>found at</th><th></th></tr></thead>
<tbody>%(rows)s</tbody>
</table>

<h2 class="sec">The chain</h2>
%(chain)s

<h2 class="sec">Verify it yourself</h2>
<pre id="cmds">babata check                      # expect %(checks)d PASS
sha256sum runs/%(firstrun)s/out.json   # compare with the output sha above</pre>

%(findings)s

<h2 class="sec">What this does not establish</h2>
<div class="limits"><ul>
<li><b>tamper-evident, not tamper-proof</b> — anyone who can rewrite the whole folder can recompute the chain; anchor <code>runs/HEAD</code> elsewhere if you need more.</li>
<li>it checks agreement with the run, not whether the run itself is right.</li>
<li><code>recompute</code> compares the document with the run output, not with the world.</li>
<li>it cannot replace pre-registration, and it does not re-run anything.</li>
</ul></div>

<footer>Generated by %(tool)s %(ver)s on %(gen)s · config: audit.toml · report sha256 %(rsha16)s</footer>
</main>
</body>
</html>
""" % {
        "project": _e(d["project"]),
        "verdict": "PASS" if ok else "FAIL",
        "css": CSS,
        "tool": _e(d["tool"]["name"]),
        "ver": _e(d["tool"]["version"]),
        "badcls": "" if ok else " fail",
        "status": "AUDITED" if ok else "FAILED",
        "oneline": _e(
            ("All %d checks passed on %d claims, %d recorded run(s); chain head %s."
             % (s["checks"], s["claims"], s["runs"], (d["chain"]["head"] or "—")[:12])) if ok else
            ("%d of %d checks reported findings; see Findings below." % (s["failed"], s["checks"]))),
        "nclaims": s["claims"], "nruns": s["runs"], "ndocs": s["documents"],
        "passed": s["passed"], "checks": s["checks"],
        "ident": identicon(head),
        "rsha": _e(d["report_sha256"]),
        "rsha16": _e(d["report_sha256"][:16]),
        "zh": zh_html,
        "tiles": "".join(tiles),
        "rows": "".join(rows),
        "chain": _chain_html(d),
        "firstrun": _e(d["runs"][0]["id"]) if d["runs"] else "r_auc",
        "findings": finding_html,
        "gen": _e(d["generated"]),
    }
