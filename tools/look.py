"""Contact sheet of every section. usage: look.py URL OUT WIDTH HEIGHT"""
import sys, time
from playwright.sync_api import sync_playwright
url, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=d3d11", "--ignore-gpu-blocklist"])
    g = b.new_page(viewport={"width": w, "height": h}); log = []
    g.on("console", lambda m: log.append(m.text) if m.type in ("error", "warning") else None); g.on("pageerror", lambda e: log.append(str(e)))
    g.goto(url); g.wait_for_selector("html[data-ready]", timeout=60000)
    n = g.evaluate("document.querySelectorAll('main>section').length")
    for i in range(n):
        g.evaluate(f"document.documentElement.style.scrollBehavior='auto';scrollTo(0,document.querySelectorAll('main>section')[{i}].offsetTop+20)")
        g.wait_for_timeout(1800); g.screenshot(path=f"{out}_{i}.jpg", type="jpeg", quality=82)
    print("overflow", g.evaluate("document.documentElement.scrollWidth-innerWidth"), "log", log[:6])
