# Protocol, written before the test data were read

Development used United States PM2.5 for 2000 to 2012 and nothing else. The autocorrelation curve from those years is stored in `results/gamma_dev.npy` and is not refitted. The files for 2013 onward, for the United Kingdom and for Beijing had been requested or downloaded when this was written, but no concentration in them had been parsed or summarised.

## Test sets

1. United States, 2013 to 2025, EPA daily files for parameter 88101.
2. United Kingdom, 2009 to 2025, automatic urban and rural network, days with at least 18 valid hours.
3. Beijing, twelve stations, 2014 to 2016, UCI dataset 501, days with at least 18 valid hours.

A site-year enters with at least 347 of 365 days and a mean of at least 2 ug/m3. Both limits were fixed on the development years.

## Schedules

One in six and one in three, each as the published calendar, one random day per block, an independent coin, the ledger, and the coin with a cap. The last two run at floors of one quarter, one half and three quarters of the sampling rate. Each has 600 draws with the seeds in `scripts/evaluate.py`.

## Outcome

Relative error of the annual mean, pooled as a root mean square over site-years. The price of a schedule is its error divided by the error of the calendar. Intervals resample sites.

## Predictions that can fail

- P1. At one in six, the price predicted from the development curve is within 10 percent of the observed price for every schedule in every test set.
- P2. In every test set the ledger at half floor is more accurate than the coin, with the interval for the ratio below one.
- P3. In every test set the ledger at half floor costs at most 25 percent more error than the calendar.
- P4. In every test set the ledger at quarter floor is no less accurate than one random day per block, although the block design leaves days with no risk of inspection and the ledger leaves none.
- P5. A recurrent network trained to forecast inspections cannot push the inspection rate on the days it calls safest below the floor by more than sampling noise.

Failures will be reported next to the successes.

## Corrections after locking

The starting age of the coin with a cap was not randomised, which left its phase shared between draws when the floor is zero. The locked runs use positive floors and 400 days of burn in. The start is now random. This was found by a unit test before any test set was read.

The hourly UK files, one per station and year, were arriving too slowly to finish. They were replaced by the network's own annual files of daily means, which come from the same instruments and are rounded to whole ug/m3. The change was made before any UK concentration was analysed. The hourly files that had arrived are used only to check the daily ones.

The annual files begin in 2012, so the UK set covers 2012 to 2025.
