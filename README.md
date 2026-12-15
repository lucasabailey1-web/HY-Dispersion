# US high yield: rating-tier dispersion

The high yield index spread is one number, but it averages bonds with very different risk. This project splits the last 12 months of US high yield spreads by credit rating (BB, single-B, CCC & lower) to see what the average hides.

## What it found (as of 2026-12-08)

Every rating band widened, and each step down the rating ladder widened more than the one above it:

| Band | OAS 2025-12-08 | OAS 2026-12-08 | Change |
|---|---|---|---|
| BB | 1.76% | 2.14% | +38bp |
| Single-B | 3.00% | 3.97% | +97bp |
| CCC & lower | 8.71% | 13.59% | +488bp |
| Broad index | 2.89% | 3.60% | +71bp |

The broad index's move sits between BB and single-B, so on its own it doesn't show the decompression underneath. The shape holds for all 64 start dates tested within 45 days either side of the comparison date.

Context layers:
- **Defaults.** Fitch (2026-12-06) forecasts the 2027 US high yield default rate rising 40 to 90bp from the trailing rate. That's far less than CCC's widening, so most of the CCC move isn't expected loss. The data can't say which of the other candidates (risk premium, liquidity, positioning, composition) explains it.
- **Holdings.** In HYG's holdings (iBoxx, a different index from ICE BofA), 3.99% of bond market value was priced below 80 on 2026-12-09. Communications and healthcare were over-represented in that group.
- **Yield.** Treasury yield plus spread, per band, to show how much of each band's yield is rate and how much is credit.

## Rules

- Only published values and simple arithmetic. No smoothing, fitting, models or forecasts.
- No index constituent weights, so the index move is not split by band, and no weights are estimated.
- No causal claims.
- FRED keeps three years of these series, so every high, low and range means within those three years.

## Files

| File | What it does |
|---|---|
| `refresh.py` | Downloads the four FRED series and the HYG holdings CSV, saves a dated holdings snapshot, and runs the three scripts below |
| `derive.py` | Levels, 12-month changes, 3-year ranges, CCC/BB ratio, rebased series, robustness check, Treasury context |
| `hyg_derive.py` | HYG price buckets, sub-80 sector mix, coupon and yield-to-worst comparison |
| `allin.py` | 5-year Treasury + OAS per band |

## Run it

Python 3 standard library only, no installs. `curl` must be on the path.

```bash
python3 refresh.py
```

This writes outputs to `derived/`. Treasury yields refresh only if `ALPHAVANTAGE_API_KEY` is set. `--publish` republishes the author's own dashboard through Claude Code and won't work for anyone else.

## Data

None of the source data is in this repo. ICE BofA index data on FRED is copyrighted, and fund holdings belong to iShares. `refresh.py` downloads them from the public pages:

- [BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2), [BAMLH0A1HYBB](https://fred.stlouisfed.org/series/BAMLH0A1HYBB), [BAMLH0A2HYB](https://fred.stlouisfed.org/series/BAMLH0A2HYB), [BAMLH0A3HYC](https://fred.stlouisfed.org/series/BAMLH0A3HYC): ICE Data Indices, LLC, via FRED
- [iShares HYG](https://www.ishares.com/us/products/239565/ishares-iboxx-high-yield-corporate-bond-etf) fund holdings
- Alpha Vantage `TREASURY_YIELD`, 5-year and 10-year

## Limits

- Bonds move between rating bands through upgrades, downgrades, defaults and maturities, so a band a year ago and today aren't the same bonds. Without constituent data, a band's change can't be split into repricing and migration.
- No history before December 2023, and no proxy series.
- The Fitch figures are cited, not downloaded.
