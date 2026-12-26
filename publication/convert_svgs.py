#!/usr/bin/env python3
"""将 plots/ 下全部 SVG 用 Chromium 精确渲染为 publication/plots_png/ 高分辨率 PNG。"""
import os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "plots"
OUT = Path(__file__).resolve().parent / "plots_png"
OUT.mkdir(parents=True, exist_ok=True)

svgs = sorted(SRC.glob("*.svg"))
if len(sys.argv) > 1:
    svgs = svgs[:int(sys.argv[1])]

t0 = time.time()
with sync_playwright() as p:
    exe = os.environ.get("CHROMIUM_BIN")
    if not exe and Path("/usr/local/bin/chromium").exists():
        exe = "/usr/local/bin/chromium"
    browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else p.chromium.launch(args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, device_scale_factor=3)
    page = ctx.new_page()
    done = 0
    for svg in svgs:
        png = OUT / (svg.stem + ".png")
        if png.exists() and png.stat().st_size > 5000:
            done += 1
            continue
        page.goto(svg.as_uri(), wait_until="load")
        loc = page.locator("svg").first
        loc.screenshot(path=str(png), omit_background=False)
        done += 1
        if done % 10 == 0:
            print(f"{done}/{len(svgs)} {time.time()-t0:.1f}s", flush=True)
    browser.close()
print(f"done {done}/{len(svgs)} in {time.time()-t0:.1f}s")
