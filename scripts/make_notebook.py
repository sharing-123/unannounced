"""Build the Colab notebook. Execute it afterwards with nbconvert."""
import nbformat as nbf

RAW = "https://raw.githubusercontent.com/sharing-123/unannounced/main/assets/"
SITE = "https://sharing-123.github.io/unannounced/"
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip("\n"))); py = lambda s: C.append(nbf.v4.new_code_cell(s.strip("\n")))
md(f'''<a href="{SITE}"><img src="{RAW}journey.webp" width="100%"></a>

# Unannounced

The price of an inspection calendar nobody can predict. Run everything from the top. It takes about two minutes, needs no key and downloads nothing beyond the repository. [Open the page]({SITE}) for the version with moving parts.''')
py('''import os, sys
if not os.path.exists("src/unannounced"):
    !git clone -q --depth 1 https://github.com/sharing-123/unannounced
    os.chdir("unannounced")
sys.path[:0] = ["src", "scripts"]
import json, numpy as np, matplotlib.pyplot as plt
import unannounced as u, evaluate as ev
INK, BONE, EMBER, BLOOD, ICE, ASH = "#0c0810", "#f1e7e1", "#ffa866", "#c4384a", "#9fb2e6", "#8d7f8b"
plt.rcParams.update({"figure.facecolor": INK, "axes.facecolor": INK, "savefig.facecolor": INK, "text.color": BONE, "axes.labelcolor": BONE, "xtick.color": ASH, "ytick.color": ASH, "axes.edgecolor": "#3a2f3f", "axes.spines.top": False, "axes.spines.right": False, "font.size": 11, "figure.dpi": 120, "axes.titlelocation": "left"})
print("ready")''')
md(f'''## A year folded six days wide

Every square is a real day at one American site in 2024. Amber squares are sampled. Change the floor and run the cell again. At zero the ledger is the calendar.

<img src="{RAW}flock.webp" width="70%">''')
py('''floor_share = 0.5  #@param {type:"slider", min:0, max:0.95, step:0.05}
year = np.array(json.load(open("docs/data.json"))["year"]["x"])
plans = {"Published calendar": u.calendar(365, 6, 1, 1)[0], f"Ledger, floor {floor_share:.2f} of the rate": u.ledger(365, 1/6, floor_share/6, 1, 4)[0]}
fig, ax = plt.subplots(2, 1, figsize=(12, 3.9))
for a, (name, hit) in zip(ax, plans.items()):
    t = np.arange(365); a.scatter(t // 6, t % 6, c=np.where(hit, EMBER, "#3a2f3f"), s=np.where(hit, 46, 8 + 3 * year), marker="s")
    a.set_title(f"{name}, {hit.sum()} filters, sampled mean {year[hit].mean():.2f} against {year.mean():.2f} ug/m3"); a.set_yticks([]); a.invert_yaxis()
ax[1].set_xlabel("block of six days"); plt.tight_layout(); plt.show()''')
md('''## Theorem 2 against an exact solver

The ledger should have the smallest spread of the balance among all schedules that respect the floor. The solver knows nothing about ledgers. It searches every policy with a floor by value iteration.''')
py('''print("every  floor/rate   ledger    optimum   difference")
for every in (3, 6, 12):
    for share in (0.25, 0.5, 0.7):
        a, p = u.ledger_balance_law(every, share / every); var = p @ a**2 - (p @ a)**2
        best = u.optimal_ledger_dp(every, share / every, centres=p @ a + np.linspace(-1.5, 1.5, 49))[0]
        print(f"{every:4d} {share:10.2f} {var:11.5f} {best:10.5f} {best - var:11.5f}")''')
md("## Could a cleverer schedule do better\n\nReal air is not perfectly persistent, so the theorem alone does not settle it. This computes a lower bound on the error of every schedule with the same budget and floor, whatever it remembers.")
py('''!python scripts/certificate.py | tail -7
c = json.load(open("results/certificate.json"))["curves"]
fig, ax = plt.subplots(figsize=(12, 3.4)); v = [100 * c[k]["0.5"]["gap"] for k in c]
ax.barh(range(len(c)), v, color=EMBER, height=.5); ax.set_yticks(range(len(c)), list(c)); ax.invert_yaxis()
for i, q in enumerate(v): ax.text(q + .08, i, f"{q:.1f}", va="center")
ax.axvline(8.0, color=BLOOD, lw=1); ax.set(xlabel="percent above the least error of any schedule", title="Room left for improvement at half floor. The red line is the worst case for any mixture of decays."); plt.show()''')
md("## The count that comes back\n\nA plain coin and a ledger over ten years with the same budget. Sampling error for a slow pollutant is the spread of these lines.")
py('''days = 3650; t = np.arange(days) / 365; owed = np.arange(1, days + 1) / 6
fig, ax = plt.subplots(figsize=(12, 4))
for c in np.cumsum(u.coin(days, 1/6, 25, 2), 1) - owed: ax.plot(t, c, color=ICE, lw=.6, alpha=.4)
for c in np.cumsum(u.ledger(days, 1/6, 1/12, 25, 3), 1) - owed: ax.plot(t, c, color=EMBER, lw=.6, alpha=.6)
ax.set(xlabel="years", ylabel="samples ahead or behind", title="Blue wanders without limit. Amber is pulled back."); plt.show()''')
md("## The locked test\n\nThe curve comes from 2000 to 2012. Nothing below was used to fit it. The predictions are in `PROTOCOL.md` and the misses are printed with the hits.")
py('''!python scripts/final_test.py
t = json.load(open("results/test.json"))
order = ["ledger 0.25", "stratified", "cap 0.25", "ledger 0.5", "cap 0.5", "ledger 0.75", "cap 0.75", "coin"]
fig, ax = plt.subplots(figsize=(12, 4.8))
for j, (r, c) in enumerate(zip([r for r in t["transported"] if r["every"] == 6], (EMBER, BONE, ICE))):
    y = np.arange(8) + (j - 1) * .22; v = [r["rows"][k] for k in order]
    ax.hlines(y, [q["lo"] for q in v], [q["hi"] for q in v], color=c, alpha=.5); ax.scatter([q["ratio"] for q in v], y, color=c, s=26, label=r["label"]); ax.scatter([q["pred_ratio"] for q in v], y, facecolors="none", edgecolors=c, s=70)
ax.set_yticks(range(8), order); ax.invert_yaxis(); ax.axvline(1, color=ASH, lw=.8); ax.set_xlabel("error relative to the calendar"); ax.set_title("Hollow, predicted. Solid, observed."); ax.legend(frameon=False, labelcolor=BONE); plt.show()''')
md("## The second locked test\n\nAfter the misses each network got its own curve, from early years. These are six later sets that nobody had read. Five of eighteen verdicts failed and they are printed too.")
py('''!python scripts/second.py test
s = json.load(open("results/second.json")); fig, ax = plt.subplots(figsize=(12, 3.8))
for i, r in enumerate(s):
    v = r["rows"]["ledger 0.5"]; w = r["rows"]["coin"]
    for q, c in ((v, EMBER), (w, ICE)):
        ax.hlines(i, *q["ci"], color=c, lw=3, alpha=.6); ax.scatter(q["ratio"], i, color=c, s=40, zorder=3); ax.scatter(q["predicted"], i, facecolors="none", edgecolors=c, s=80, zorder=3)
ax.set_yticks(range(6), [r["network"].upper() + " " + r["pollutant"] for r in s]); ax.invert_yaxis(); ax.axvline(1, color=ASH, lw=.8)
ax.set(xlabel="error relative to the calendar", title="Amber, ledger at half floor. Blue, plain coin. Hollow, predicted."); plt.show()''')
md("## Many sites on one calendar\n\nThis was found after the locked test. When all sites go out on the same day they share the same mistake.")
py('''p = json.load(open("results/pooling.json")); names = ["1", "2 to 4", "5 to 9", "10 to 19", "20 or more"]
fig, ax = plt.subplots(figsize=(12, 4))
for i, v in enumerate(p.values()):
    a, b = v["shared calendar"]["rmse_pct"], v["ledger 0.5"]["rmse_pct"]
    ax.hlines(i, min(a, b), max(a, b), color=EMBER if b < a else BLOOD, lw=3, alpha=.6); ax.scatter([a], [i], color=ASH, s=80, zorder=3); ax.scatter([b], [i], color=EMBER, s=80, zorder=3)
ax.set_yticks(range(5), names); ax.invert_yaxis(); ax.set(xlabel="error of the state mean, percent", ylabel="sites", title="Grey, one shared calendar. Amber, one ledger per site, same number of filters."); plt.show()''')
md(f'''## Your own agency

Set the size of the reaction you fear and the number of site-years behind the decision.

<img src="{RAW}decide.webp" width="70%">''')
py('''cut_percent = 1.6  #@param {type:"number"}
site_years = 20  #@param {type:"integer"}
log_leaks = True  #@param {type:"boolean"}
f = t["floor_curve"]; mse = f["mse"]["United States 2013 to 2025"]
best, total = u.best_floor(cut_percent / 100, site_years, f["shares"], mse, 1/6, log_leaks)
print(f"best floor is {best:.1f} of the sampling rate, error {100*np.sqrt(total.min()):.2f} percent, the calendar gives {100*np.sqrt(total[0]):.2f} percent")''')
md("## A sealed plan\n\nPublish the seal, keep the key, and open both at the end of the year.")
py('''import secrets, datetime as dt
start = dt.date(2027, 1, 1)
plan = [(start + dt.timedelta(int(k))).isoformat() for k in np.flatnonzero(u.ledger(365, 1/6, 1/12, 1, 2027)[0])]
key = "0" * 32  # use secrets.token_hex(16) and no seed for a real plan
seal = u.commit(plan, key)
print(len(plan), "days, first three", plan[:3]); print("seal", seal); print("opens", u.verify(plan, key, seal), "  after moving one day", u.verify(plan[:-1] + ["2027-12-31x"], key, seal))''')
nb = nbf.v4.new_notebook(cells=C, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}, "colab": {"name": "unannounced.ipynb"}, "language_info": {"name": "python"}})
nbf.write(nb, "unannounced.ipynb")
