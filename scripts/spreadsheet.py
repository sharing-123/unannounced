"""Write model.xlsx, the whole model as live formulas on one real year."""
import json
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from evaluate import ROOT, u

d = json.load(open(ROOT / "docs" / "data.json")); x = d["year"]["x"]; mse = d["floor"]["mse"]; sh = d["floor"]["shares"]
wb = Workbook(); s = wb.active; s.title = "Ledger"; head, inp = Font(bold=True), PatternFill("solid", fgColor="FFE3CC")
rows = [("Sampling rate r (samples per day)", "=1/6"), ("Floor as a share of r", 0.5), ("Floor m", "=B1*B2"), ("Samples taken", "=SUM(F12:F376)"), ("True annual mean (ug/m3)", "=AVERAGE(B12:B376)"), ("Ledger mean (ug/m3)", "=SUMPRODUCT(B12:B376,F12:F376)/B4"), ("Ledger error (percent)", "=100*(B6/B5-1)"), ("Calendar mean, day 1 start (ug/m3)", "=SUMPRODUCT(B12:B376,G12:G376)/SUM(G12:G376)"), ("Calendar error (percent)", "=100*(B8/B5-1)")]
for i, (a, b) in enumerate(rows, 1): s.cell(i, 1, a); s.cell(i, 2, b)
s["B1"].fill = s["B2"].fill = inp; s["C1"] = "Shaded cells are inputs. Replace column C with =RAND() for a new year."
for j, h in enumerate(("Day", "PM2.5 (ug/m3)", "Uniform draw", "Balance before (samples)", "Certain day", "Sample taken", "Calendar"), 1): s.cell(11, j, h).font = head
U = np.random.default_rng(2027).random(365)
for t in range(365):
    r = t + 12
    s.cell(r, 1, t + 1); s.cell(r, 2, x[t]); s.cell(r, 3, round(float(U[t]), 6))
    s.cell(r, 4, "=0" if t == 0 else f"=D{r-1}+F{r-1}-$B$1"); s.cell(r, 5, f"=IF(D{r}<=0.000001,1,0)"); s.cell(r, 6, f"=IF(OR(E{r}=1,C{r}<$B$3),1,0)"); s.cell(r, 7, f"=IF(MOD(A{r}-1,6)=0,1,0)")
q = wb.create_sheet("Decision")
q["A1"], q["B1"], q["A2"], q["B2"], q["A3"], q["B3"] = "Cut on a day known to be sampled (share)", 0.016, "Site-years pooled", 20, "Sampling rate", "=1/6"
for c in ("B1", "B2"): q[c].fill = inp
for j, h in enumerate(("Floor share", "Squared error of one site-year", "Floor m", "Certain days", "Bias if the log leaks", "Total error (percent)", "Overtakes the calendar at (site-years)"), 1): q.cell(5, j, h).font = head
for i, (a, m) in enumerate(zip(sh, mse)):
    r = 6 + i
    q.cell(r, 1, a); q.cell(r, 2, m); q.cell(r, 3, f"=A{r}*$B$3"); q.cell(r, 4, f"=($B$3-C{r})/(1-C{r})"); q.cell(r, 5, f"=$B$1*D{r}*(1/$B$3-1)"); q.cell(r, 6, f"=100*SQRT(B{r}/$B$2+E{r}^2)")
    if i: q.cell(r, 7, f"=(B{r}-B$6)/(E$6^2-E{r}^2)")
q["A19"], q["B19"] = "Best floor share", "=INDEX(A6:A16,MATCH(MIN(F6:F16),F6:F16,0))"
for w in (s, q):
    w.column_dimensions["A"].width = 40
    for c in "BCDEFG": w.column_dimensions[c].width = 24
wb.save(ROOT / "model.xlsx")
# The same sheet in plain code, so the reported cells can be checked.
b, hit = 0.0, []
for t in range(365):
    h = b <= 1e-6 or round(float(U[t]), 6) < 1 / 12; hit.append(h); b += h - 1 / 6
hit = np.array(hit); X = np.array(x); print("samples", hit.sum(), "true", X.mean().round(4), "ledger", X[hit].mean().round(4), "err%", (100 * (X[hit].mean() / X.mean() - 1)).round(3), "cal err%", (100 * (X[::6].mean() / X.mean() - 1)).round(3))
