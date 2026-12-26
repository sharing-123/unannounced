"""The page and the package must agree to the last digit."""
import json, shutil, subprocess
from pathlib import Path

import numpy as np
import pytest

import unannounced as u

DOCS = Path(__file__).resolve().parents[1] / "docs"
node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def js(body):
    code = f"import * as M from '{(DOCS / 'math.js').as_uri()}'\n{body}"
    return json.loads(subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True).stdout)


@node
def test_seal_is_identical():
    plan = ["2027-01-04", "2027-01-09"]
    assert js(f"console.log(JSON.stringify(await M.seal({json.dumps(plan)},'k')))") == u.commit(plan, "k")


@node
def test_bias_and_escape_agree():
    got = js("console.log(JSON.stringify([M.leakBias(1,1/6,1/12),M.escape(1/12,5)]))")
    assert got == pytest.approx([u.leak_bias(1, 1 / 6, 1 / 12), u.escape_probability(1 / 12, 5)])


@node
def test_page_ledger_keeps_the_budget_the_floor_and_the_law():
    got = js("""const r=M.rng(3);let n=0,s=0,f=0,fn=0;const N=3000,h=Array(60).fill(0)
      for(let k=0;k<N;k++){const x=M.ledger(300,6,1/12,r);x.hits.forEach((v,t)=>{n+=v;if(!x.certain[t]){fn++;f+=v};h[Math.min(59,Math.round((x.balance[t]+1/6)*6))]++})}
      console.log(JSON.stringify({rate:n/N/300,free:f/fn,h:h.map(v=>v/N/300)}))""")
    assert got["rate"] == pytest.approx(1 / 6, abs=0.001)
    assert got["free"] == pytest.approx(1 / 12, abs=0.001)
    a, p = u.ledger_balance_law(6, 1 / 12)
    law = np.bincount(np.minimum(np.round((a - a.min()) * 6).astype(int), 59), p, 60)
    # The page records the evening balance, one day's debt below the morning one.
    assert np.abs(np.array(got["h"])[1:36] - law[5:40]).max() < 0.004


@node
def test_page_advice_matches_the_package():
    d = json.loads((DOCS / "data.json").read_text())["floor"]
    for cut in (0.004, 0.016, 0.05):
        for pool in (1, 10, 60, 400):
            k = js(f"console.log(M.bestShare({cut},{pool},{json.dumps(d['shares'])},{json.dumps(d['mse'])},1/6,true))")
            best, total = u.best_floor(cut, pool, d["shares"], d["mse"], 1 / 6)
            assert abs(k - best) <= 0.1 + 1e-9


def test_formulas_survive_github_markdown():
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for name in ("README.md", "THEORY.md"):
        text = (root / name).read_text(encoding="utf8")
        for f in re.findall(r"\$\$.+?\$\$|\$[^$\n]+\$", text, flags=re.S):
            assert "*" not in f and not re.search(r"\\operatorname|\\tag|\\[^A-Za-z\s]", f), f
