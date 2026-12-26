"""Fill the tables from results, join the theory and print the PDF."""
import json, re, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent; R = HERE.parent / "results"; L = lambda n: json.load(open(R / f"{n}.json"))
t, d, p = L("test"), L("diagnosis"), L("pooling"); six = {r["label"]: r["rows"] for r in t["transported"] if r["every"] == 6}
us, uk, bj = six.values(); name = {"stratified": "One random day per block", "coin": "Plain coin"}
word = {"0.25": "quarter", "0.5": "half", "0.75": "three quarter"}
label = lambda k: name.get(k) or f"{'Ledger' if k[0] == 'l' else 'Capped coin'}, {word[k.split()[1]]} floor"
order = ["ledger 0.25", "stratified", "cap 0.25", "ledger 0.5", "cap 0.5", "ledger 0.75", "cap 0.75", "coin"]
ci = lambda r: f"{r['ratio']:.3f} ({r['lo']:.2f} to {r['hi']:.2f})"
fill = {"TABLE": [f"| {label(k)} | {us[k]['pred_ratio']:.3f} | {ci(us[k])} | {ci(uk[k])} | {ci(bj[k])} |" for k in order],
        "POOL": [f"| {k.replace('1-1', '1').replace('20-200', '20 or more').replace('-', ' to ')} | {v['state_years']} | " + " | ".join(f"{v[c]['rmse_pct']:.2f}" for c in ("shared calendar", "staggered calendar", "ledger 0.5")) + " |" for k, v in p.items()],
        "TIP": [f"| {100 * float(c):.1f} percent | {v['sealed']:.0f} | {v['leaked']:.0f} |" for c, v in d["tipping_site_years"]["United States 2013 to 2025"].items()],
        "ADV": [f"| {n} | {100 * a['seen_on_safest_fifth']:.1f}% | {100 * a['never_caught_in_5']:.0f}% | {f} |" for n, k, f in (("Calendar", "calendar", "0"), ("One random day per block", "stratified", "0"), ("Ledger, half floor", "ledger", "8.3%"), ("Plain coin", "coin", "16.7%")) for a in [L(f"adversary_{k}")]]}
back = (HERE / "back.md").read_text(encoding="utf8")
for k, v in fill.items(): back = back.replace(f"@@{k}@@", "\n".join(v))
theory = (HERE.parent / "THEORY.md").read_text(encoding="utf8").split("\n", 1)[1]
theory = re.sub(r"\\tag\{(\d)\}", r"\\qquad\\qquad (\1)", theory)
(HERE / "all.md").write_text((HERE / "front.md").read_text(encoding="utf8") + "\n## The model {-}\n" + theory + back, encoding="utf8")
css = """<style>@font-face{font-family:Fr;src:url(../docs/vendor/fonts/fraunces.woff2);font-weight:100 900}@page{size:A4;margin:21mm 20mm}
body{font:10.6pt/1.5 Georgia,serif;color:#1c141c;max-width:none;margin:0;padding:0}h1,h2,.subtitle{font-family:Fr,serif;font-weight:420;line-height:1.12}h1.title{font-size:42pt;margin:0;letter-spacing:-.02em}.subtitle{font-size:16pt;margin:.2em 0 1em;color:#a34a1c}.author,.date{margin:0;font-size:10pt}
h2{font-size:15.5pt;margin:1.5em 0 .4em;break-after:avoid}header{margin-bottom:2em;border-bottom:1px solid #a34a1c;padding-bottom:1em;text-align:left}table{border-collapse:collapse;width:100%;font-size:9.2pt;margin:1em 0;break-inside:avoid}th{text-align:left;border-bottom:1.2px solid #1c141c;font-weight:600}td,th{padding:4px 9px 4px 0;vertical-align:top}td{border-bottom:.5px solid #d8cbc4}p{margin:0 0 .75em}math{font-size:1.02em}a{color:#a34a1c}</style>"""
(HERE / "head.html").write_text(css, encoding="utf8")
subprocess.run(["pandoc", "all.md", "-s", "--mathml", "-f", "markdown", "-H", "head.html", "-o", "all.html", "--metadata", "lang=en"], cwd=HERE, check=True)
with sync_playwright() as w:
    b = w.chromium.launch(channel="chrome"); g = b.new_page(); g.goto((HERE / "all.html").as_uri()); g.wait_for_timeout(600)
    g.pdf(path=HERE / "unannounced.pdf", prefer_css_page_size=True, display_header_footer=True, header_template="<i></i>", footer_template="<div style='font:8pt Georgia;width:100%;text-align:center;color:#777'><span class='pageNumber'></span></div>")
for f in ("all.md", "all.html", "head.html"): (HERE / f).unlink()
