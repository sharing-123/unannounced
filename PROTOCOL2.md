# Second protocol, written after the first test and before its own data were read

The first test held ten of thirteen verdicts. All three misses came from carrying an American curve to another climate. The method was changed for that reason, and the first result stands as it was.

## What changed

A network no longer borrows a curve. It estimates its own from early years and uses it for later ones. The floor is no longer fixed at half the rate. It is the largest share, in steps of 0.05, whose predicted price is at most 1.20.

## Data

| Network | Pollutants | Calibration | Test |
|---|---|---|---|
| United States, EPA daily files 81102, 42602, 44201 | PM10, NO2, ozone | 2010 to 2014 | 2015 to 2024 |
| United Kingdom, annual daily files | PM10, NO2, ozone | 2012 to 2016 | 2017 to 2025 |

The test years were downloaded when this was written. None of their values for these pollutants had been parsed or summarised. The British files had been opened in the first test, for PM2.5 only. Site-years enter by the rules of the first protocol, with ozone in parts per billion in the United States.

The curves, the predicted prices and the chosen floors are in `results/second_lock.json`.

## Predictions that can fail, one each for six sets

- Q1. At one in six, the predicted price is within 10 percent of the observed price for every schedule. This is the limit used in the first test.
- Q2. The ledger at half floor is more accurate than the coin, with the interval for the ratio below one.
- Q3. The ledger at the chosen floor costs at most 25 percent more error than the calendar.

## What a rehearsal showed

Inside the calibration years, the first three years were used to predict the rest. The worst gap was 12.7 percent for American PM10 and 14.2 percent for British PM10, which has only 72 calibration site-years. The other four stayed within 9 percent. Failures of Q1 are therefore expected to be possible, and the limit was not loosened. A version with each site-year standardised did no better overall and was dropped.

The test is run once. All eighteen verdicts will be reported.
