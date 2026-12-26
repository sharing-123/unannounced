
## 8. Data and test

We used every site-year with at least 347 of 365 daily readings and a mean of at least 2 ug/m3. Complete years let us hide days from ourselves and know the answer. The development set is American data from 2000 to 2012. The test sets are American data from 2013 to 2025, the British network from 2012 to 2025 and twelve Beijing stations from 2014 to 2016, together 5,940 site-years and 2.12 million days. Each schedule was drawn 600 times, and predictions used separate draws. Predictions, thresholds and exclusions were committed before the test files were parsed. The British source was changed to the network's own daily files before analysis, and it agrees with 33,475 days of hourly records to a mean difference of 0.002 ug/m3.

The price of a schedule is its root mean square relative error divided by that of the calendar.

| Schedule at one in six | US predicted | US observed | UK observed | Beijing observed |
|---|---|---|---|---|
@@TABLE@@

Of thirteen verdicts written in advance, ten held. The two misses in Beijing and the narrow miss in Britain concern the price of the ledger and not its rank. It beat the plain coin in all three sets, by 19, 19 and 13 percent, and at quarter floor it was at least as accurate as one random day per block, which leaves days with no risk.

Beijing has three independent years because its stations move together, with a median correlation of 0.96. Its pollution also forgets faster. Correlation at two days is 0.20 there and 0.36 in the development data. Feeding Beijing's own curve to the same formula gives 1.661 against 1.675 observed. The formula held and the borrowed curve did not.

### The second test

After the misses we changed the method and locked a second protocol. Each network now estimates its own curve from early years and picks the largest floor with a predicted price of at most 1.20. The test covers 13,307 later site-years and 4.77 million days of PM10, NO2 and ozone, none of them read before.

| Later years | Site-years | Half floor predicted | Observed | Worst miss | Error against a coin | Price at the chosen floor |
|---|---|---|---|---|---|---|
| United States, PM10 | 2,985 | 1.032 | 1.100 | 12.6% | 0.84 to 0.87 | 1.24 |
| United States, NO2 | 2,488 | 1.171 | 1.142 | 3.6% | 0.78 to 0.80 | 1.16 |
| United States, ozone | 5,633 | 1.177 | 1.116 | 8.5% | 0.70 to 0.71 | 1.14 |
| United Kingdom, PM10 | 529 | 1.379 | 1.271 | 13.7% | 0.81 to 0.82 | 1.12 |
| United Kingdom, NO2 | 1,095 | 1.191 | 1.084 | 13.0% | 0.84 to 0.86 | 1.09 |
| United Kingdom, ozone | 577 | 1.123 | 1.269 | 15.0% | 0.71 to 0.72 | 1.35 |

Thirteen of eighteen verdicts held. The ledger beat the coin in all six sets. The chosen floor stayed within its 25 percent limit in five and reached 1.35 for British ozone. The predicted price was within 10 percent for all eight schedules in only two sets, and the worst miss was 15.0 percent. The two tests are kept apart and neither replaces the other.

Afterwards we asked whether the formula or the curve had failed. With the curve of the test years themselves the formula is within 1.4 percent for every schedule in every set. That check uses the same data twice, so it confirms the formula and the code and says nothing about forecasting. What moves is the pollution, and a price should be read as good to about 15 percent.

## 9. Many sites on one calendar

This analysis was not planned. American sites on the one in six schedule share their dates. Between 83 and 93 percent of their filters fall on the same day of the cycle. A day that is unusually clean is clean across a state, so the errors do not cancel.

| Sites in the state | State-years | Shared calendar | Shifted calendars | One ledger per site |
|---|---|---|---|---|
@@POOL@@

Entries are the error of the state mean in percent, with the ledger at half floor. A second program written without the first gave a ratio of 0.43 for ten to nineteen sites on 57 state-years, against 0.46 on all 158. National means in Britain improve from 4.3 to 1.3 percent, in each of 14 years, and the Beijing mean improves from 4.8 to 2.6 percent. Shifting the calendar between sites gains slightly more accuracy than the ledger and leaves each site readable. Shared dates do have a use, since they let maps compare sites on the same day, and an agency that needs such maps would lose it.

## 10. What would change the recommendation

Against calendars that are already shifted, the ledger must earn its extra noise by removing bias. The table gives the number of pooled site-years at which the half floor ledger becomes the more accurate choice, by equation (6).

| Cut on a known sampling day | Log sealed | Log leaked |
|---|---|---|
@@TIP@@

The middle row is the satellite estimate of Zou (2021), applied to PM2.5 as an assumption. Raising the floor from one quarter to three quarters of the rate moves the price at a single American site from 1.08 to 1.30. The best floor for 20 pooled site-years at a 1.6 percent cut is 0.6, and total error changes by less than 2 percent anywhere between 0.3 and 0.7, so the exact floor matters little. A price that is wrong by 15 percent, the worst miss of the second test, moves the 13 site-years of the middle row to 1 or to 27. The advice for a state that shares one calendar is firmer. It would turn only if the ledger's error were 2.15 times what we measured.

A recurrent network was trained to forecast inspections from the full record. The table shows how often the inspector came on the fifth of days the network called safest, and how often it hid five dirty days in a row. The bound for the ledger is 0.647.

| Schedule | Seen on safest days | Five days hidden | Floor |
|---|---|---|---|
@@ADV@@

## 11. Limits

No agency has run this schedule. The polluter in section 5 is a model with a fixed reaction, and a real one may adapt. If the log leaks, 55 percent of the calendar's bias survives at half floor. Zou (2021) notes that random dates strain filter crews and that a list drawn in advance may leak through local government. The first cost is not counted here and the second is the leaked column of section 10. Site-years are treated as independent in section 10, which flatters both schedules. The sites with complete daily data are not a random sample of all sites. The model would mislead for a pollutant with a strong weekly cycle that the borrowed curve does not contain, and it would mislead anyone who used a price from one climate in another, as Beijing shows.

## Assistance {-}

Claude, an AI model by Anthropic, helped substantially with the literature search, the proofs, the code, the figures and the text. The optimality result was checked against an exact dynamic program for sixteen combinations of rate and floor, closed forms were checked against simulation, the multi site result was reproduced by a second implementation, and the spreadsheet was recalculated in Excel.

## References {-}

Chen S. Beijing Multi-Site Air Quality. UCI Machine Learning Repository, dataset 501. CC BY 4.0.

Defra. UK-AIR, automatic urban and rural network. Open Government Licence v3.0.

US Environmental Protection Agency. Air Quality System, daily summary files, parameter 88101.

Varas F, Marinovic I, Skrzypacz A. Random inspections and periodic reviews. Optimal dynamic monitoring. *Review of Economic Studies* 2020, 87(6), 2893 to 2937. doi 10.1093/restud/rdaa012

Zou E Y. Unwatched pollution. The effect of intermittent monitoring on air quality. *American Economic Review* 2021, 111(7), 2101 to 2126. doi 10.1257/aer.20181346
