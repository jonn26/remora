"""Build a single-file viewer with Three.js 0.161.0 and esbuild on NODE_PATH."""

import base64
import os
import subprocess
from pathlib import Path

folder = Path(__file__).resolve().parent
js = subprocess.check_output(
    [
        Path(os.environ["NODE_PATH"]) / ".bin/esbuild",
        folder / "viewer.js",
        "--bundle",
        "--minify",
        "--legal-comments=inline",
    ]
).decode()
data = base64.b64encode((folder / "Twin.glb").read_bytes()).decode()
license = (folder.parents[1] / "LICENSES/Three-license.txt").read_text()
html = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Remora · Twin station A0</title>
<style>*{box-sizing:border-box}body{margin:0;display:flex;flex-direction:column;height:100dvh;color:#11373c;background:#fff;font:15px/1.45 system-ui}header,footer{padding:14px 3%;display:flex;gap:12px;justify-content:space-between;flex-wrap:wrap;align-items:center}strong{font-size:19px}nav{display:flex;flex-wrap:wrap;gap:4px}button{font:inherit;background:white;padding:7px 11px;color:#215157;border:1px solid #c4d6d5;border-radius:6px;cursor:pointer}button[aria-pressed=true]{background:#185956;color:white}main{position:relative;background:radial-gradient(ellipse,#ffffff,#dde9e7);flex:1;min-height:240px}canvas{position:absolute;width:100%;height:100%;touch-action:none}small{color:#486064}footer{min-height:77px}@media(max-width:520px){button{font-size:13px;padding:6px 9px}footer{min-height:120px}}</style>
<header><strong>Remora · Twin station A0</strong><nav id="tabs" aria-label="Assembly views"></nav></header>
<main id="view"><canvas id="model" aria-label="Nominal three dimensional fit of the Remora twin"></canvas></main>
<footer><span id="caption">Loading geometry…</span><small>Drag to rotate · Scroll or pinch to zoom · Right drag to pan · Unqualified prototype</small></footer>"""
html += (
    "<!--"
    + license
    + "-->\n<script>window.twin='"
    + data
    + "'</script><script>"
    + js.replace("</script>", "<\\/script>")
    + "</script></html>"
)
(folder / "Twin.html").write_text(html)
