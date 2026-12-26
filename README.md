<p align="center"><a href="https://sharing-123.github.io/unannounced/"><img src="assets/journey.webp" width="100%" alt="365 blocks, one per day of a real year of air pollution, change from a ring into a calendar, a ledger and a decision map"></a></p>

# Unannounced

An inspection calendar nobody can predict, with a proof of what it costs and a test on 2.12 million days of real air.

[Open the page](https://sharing-123.github.io/unannounced/) &nbsp; [Run the notebook](https://colab.research.google.com/github/sharing-123/unannounced/blob/main/unannounced.ipynb) &nbsp; [Read the paper](paper/unannounced.pdf) &nbsp; [Open the spreadsheet](model.xlsx) &nbsp; [Check the proofs](THEORY.md)

![tests](https://github.com/sharing-123/unannounced/actions/workflows/test.yml/badge.svg) ![license](https://img.shields.io/badge/license-MIT-ffa866) ![python](https://img.shields.io/badge/python-3.11%2B-c4384a)

Many air monitors in the United States take one filter every sixth day, on dates published a year ahead. [Zou (2021)](https://doi.org/10.1257/aer.20181346) found hazier skies over those sites on the days nobody samples. An agency could pick days at random instead, but plain randomness is wasteful, and we could find no published figure for the waste.

The rule here fits on a card. Every morning flip a weighted coin. If it lands, take a sample. If it does not, take one only when you have fallen behind your quota. The filter budget stays the same and no day is ever free.

<table>
<tr><td width="50%"><img src="assets/calendar.webp" alt="The year folded six days wide, one lit lane and five dark ones"></td><td width="50%"><img src="assets/ledger.webp" alt="The same year under the ledger, lit days in every lane"></td></tr>
<tr><td>Fold the year into rows of six days and the calendar is one lit lane. The other five are open road.</td><td>Under the ledger the same number of filters lands in every lane.</td></tr>
</table>

## What came out

A state with ten to nineteen monitors estimates its annual mean with an error of 4.5 percent on the shared national calendar. With one ledger per site the error is 2.1 percent, using the same filters and assuming no cheating at all. A shared calendar sends every site out on the same day, so they all make the same mistake. The effect also appears in the United Kingdom, where 4.3 percent becomes 1.3, and in Beijing, where 4.8 becomes 2.6.

<p align="center"><img src="assets/flock.webp" width="86%" alt="Thirteen sites sampled together on one calendar, then on their own ledgers"></p>

At a single site the ledger does cost something. The table gives its error relative to the calendar at half floor, where every day has at least an 8.3 percent chance of being sampled. The prediction uses one correlation curve taken from 2000 to 2012 and never refitted.

| Test set | Site-years | Predicted | Observed | 95% interval | Worst miss over eight schedules |
|---|---|---|---|---|---|
| United States, 2013 to 2025 | 5,299 | 1.195 | 1.179 | 1.163 to 1.195 | 3.0% |
| United Kingdom, 2012 to 2025 | 607 | 1.195 | 1.274 | 1.248 to 1.300 | 7.5% |
| Beijing, 2014 to 2016 | 34 | 1.195 | 1.675 | 1.609 to 1.751 | 32% |

Beijing is a miss. Its pollution forgets faster than American air, and twelve stations in one city amount to three independent years. With Beijing's own curve the formula gives 1.661. The lesson is to estimate the curve locally before trusting a borrowed price.

Of the thirteen verdicts written down before the test data were read, ten held. The accuracy bound failed in Beijing, and the limit of 25 percent extra error failed in Beijing and by two points in the United Kingdom. [PROTOCOL.md](PROTOCOL.md) has the predictions and [results/test.json](results/test.json) has the scores. The result for state means was found afterwards and was not one of them.

## Why it works

Count samples taken minus samples owed and call it the balance. For pollution with daily persistence φ, the variance of the sampling error per day is exactly

$$\sigma^2(\varphi^{-2}-1)\,E[a_t^2]$$

where $a_t$ is the balance with a slow leak. The statistics of a schedule reduce to how far its count strays. A coin strays without limit. The ledger is pulled back, and when pollution is persistent it has the smallest spread of any schedule that respects the floor, including schedules that remember everything. The proof is by dynamic programming, and the test suite confirms it against an exact solver for sixteen combinations of rate and floor, and agrees to five decimals.

<p align="center"><img src="assets/balance.webp" width="86%" alt="The balance of the ledger over a year beside the wandering balance of a plain coin"></p>

Someone who knows the rule, the whole record and any forecast built from it hides $V$ dirty days with probability at most $(1-m)^V$. We trained a recurrent network to beat that. On the fifth of days it called safest, the calendar sampled it 0.0 percent of the time and the ledger 8.3 percent, which is the floor. One random day per block, a common compromise, let it hide five days in a row in 89 percent of attempts.

<table>
<tr><td width="50%"><img src="assets/game.webp" alt="Playing the polluter against the ledger"></td><td width="50%"><img src="assets/decide.webp" alt="The decision map with two sliders"></td></tr>
<tr><td>Try it. You have five dirty days to hide in sixty.</td><td>The best floor for a given reaction and a given amount of pooling.</td></tr>
</table>

## When to switch

If the agency reports a mean over two or more sites that now share a calendar, switch. Accuracy alone pays for it.

If the calendars are already shifted between sites, the answer depends on gaming. With the 1.6 percent reaction in the satellite study, treated as a cut in the pollutant itself, the ledger overtakes the calendar after about 13 pooled site-years when the log leaks and 9 when it stays sealed. With half that reaction it takes 52 and 37. For one site with honest neighbours, keep the calendar.

## Run it

```bash
git clone https://github.com/sharing-123/unannounced && cd unannounced
pip install -r requirements.txt
python scripts/evaluate.py dev      # the curve from 2000 to 2012
python scripts/final_test.py        # the locked test, under a minute
pytest -q
```

The processed years are in `data/daily`, so nothing has to be downloaded. To start from the raw files, run `scripts/fetch.py`, `scripts/fetch_uk.py`, `scripts/prepare.py` with the years as arguments and `scripts/prepare_abroad.py`. One number to check first is the observed price of the half floor ledger in the United States, 1.179. Seeds are fixed in the scripts. The reported run used Python 3.12, NumPy 2.5 and SciPy 1.18.

To draw a schedule of your own

```python
import unannounced as u

days = u.ledger(365, rate=1/6, floor=1/12, rng=None)[0]
```

or use the planner on the page. It works without a connection after the first visit, exports a calendar file and prints a SHA-256 seal, so an agency can publish the seal in January and prove in December that no date was moved.

## Limits

No agency has run this. The accuracy figures come from real air and the polluter is a model with a fixed reaction. If the log leaks, a polluter can still clean up on days that are certain to be sampled, and at half floor that keeps 55 percent of the bias the calendar has. Crews would need short notice, a cost that is not counted, and Zou warns that a random list drawn in advance can leak through local government. The leak figures above are there for that reason. The satellite figure is for optical haze and PM2.5 may respond by a different amount. The sites with daily data that make this test possible are not a random draw of all sites.

The idea that random inspection needs a constant hazard and a deadline is due to [Varas, Marinovic and Skrzypacz (2020)](https://doi.org/10.1093/restud/rdaa012), for a different objective. What is new here, as far as a literature search could tell, is the link from sampling error to the balance, the optimality of the ledger with unrestricted memory, and the measured price.

## Data, credit and assistance

US EPA Air Quality System daily files, public domain. UK-AIR, © Crown copyright Defra, Open Government Licence v3.0. Beijing Multi-Site Air Quality, S. Chen, UCI 501, CC BY 4.0. The page uses three.js and the Fraunces, Hanken Grotesk and Spline Sans Mono typefaces.

Claude, an AI model by Anthropic, helped substantially with the literature search, the proofs, the code, the page and the text. The proofs were checked against an exact solver and closed forms against simulation, a second implementation reproduced the state result, the spreadsheet was recalculated in Excel, and predictions were committed before the test data were read. Written by Muhammad Allam Rafi for the Global Mathematical Modeling & Innovation Challenge, December 2026. Code is under the MIT license.
