"""Record the page into animated WebP. usage: record.py URL OUTDIR CLIP..."""
import io, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

url, out = sys.argv[1], Path(sys.argv[2]); W, H = 1200, 675
SECT = "document.querySelectorAll('main>section')"
CLIPS = {"journey": (0, 9, 150), "calendar": (0, 1, 44), "ledger": (1, 2, 44), "balance": (2, 3, 44), "flock": (5, 5, 40), "game": (6, 6, 44), "decide": (7, 7, 44), "plan": (8, 8, 36)}
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-angle=d3d11", "--ignore-gpu-blocklist"])
    for name in sys.argv[3:]:
        a, z, n = CLIPS[name]
        g = b.new_page(viewport={"width": W, "height": H}); g.goto(url); g.wait_for_selector("html[data-ready]", timeout=60000)
        g.evaluate("document.documentElement.style.scrollBehavior='auto'")
        y0, y1 = (g.evaluate(f"{SECT}[{k}].offsetTop+10") for k in (a, z)); g.evaluate(f"scrollTo(0,{y0})"); g.wait_for_timeout(1800)
        if name == "game": g.click("[data-mode=ledger]")
        frames = []
        for i in range(n):
            u = i / (n - 1)
            if a != z: g.evaluate(f"scrollTo(0,{y0 + (y1 - y0) * u})")
            if name == "flock" and i in (12, 34): g.click("[data-flock=own]" if i == 12 else "[data-flock=shared]")
            if name == "game" and 4 <= i < 36 and i % 2 == 0 and g.is_enabled("#burn"): g.click("#burn" if i % 6 == 0 else "#wait")
            if name == "decide": g.evaluate(f"(()=>{{const t=Math.sin({u}*Math.PI*2);const c=document.querySelector('#cut'),q=document.querySelector('#pool');c.value=Math.round(8+7*t);q.value=Math.round(9+7*Math.cos({u}*Math.PI*2));c.dispatchEvent(new Event('input'))}})()")
            if name == "plan" and i == 8: g.click("#make")
            g.wait_for_timeout(45); frames.append(Image.open(io.BytesIO(g.screenshot(type="jpeg", quality=92))))
        frames[0].save(out / f"{name}.webp", save_all=True, append_images=frames[1:], duration=85, loop=0, quality=62, method=4)
        frames[len(frames) // 2].save(out / f"{name}.jpg", quality=86)
        print(name, (out / f"{name}.webp").stat().st_size // 1024, "KB"); g.close()
