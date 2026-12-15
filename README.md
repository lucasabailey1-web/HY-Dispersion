# HY-Dispersion

> **I did this research with Claude; Claude didn't do it for me.** I chose the question, set the rules before any data came in, decided what the numbers could and couldn't support, and changed direction when the data proved my first idea wrong. Claude was my research assistant: it pulled the data, wrote the scripts and ran the checks I asked for. The section "How I worked with Claude" lists the calls I made.

This is a study of rating-tier decompression in US high yield, using published data only. The company-level credit work is still ahead of me.

## Why I started

I had a call with a high yield credit sales desk that got cut short when they had to go work a trade. I came off it with terms I didn't know, and with a question I couldn't shake: what could I actually do with what I'd just heard? The market gets summed up with one number, the high yield index spread. I wanted to know what that number hides.

## How I worked with Claude

Claude pulled the data, wrote the scripts and ran the checks. I set the question, the rules and the calls on what could be claimed, and I changed course when the data pushed back.

- **Rules first.** Before any data came in, I set the rules: published values and simple arithmetic only, no estimating index weights, no forecasts, no causal claims, and if the data contradicted my starting idea, show me.
- **My first idea was wrong.** I expected BB to sit still while CCC blew out. BB widened too. Instead of forcing the original story, I reframed the work around the gradient across ratings.
- **Attacking the results.** I had Claude run a validation pass, which caught a wrong claim about how the CCC/BB ratio behaves, and a red-team pass. The red team raised rating migration (bonds moving between bands), which I now treat as the biggest limit on all of this.
- **Cutting what couldn't fail.** I dropped an ETF price check once it was clear that rising Treasury yields would push ETF prices down whether or not spreads widened, so it couldn't confirm anything.
- **Respecting the data's terms.** ICE restricts redistribution of its index data, so no raw series or holdings rows are in this repo or on my dashboard, only derived numbers.
- **Picking sources on purpose.** For defaults I used Fitch alone, since agencies count defaults differently. I kept HYG's holdings in a separate layer because HYG tracks a different index (iBoxx) from the spread series (ICE BofA).

## What the spread data shows (as of 2026-12-08)

| Band | OAS 2025-12-08 | OAS 2026-12-08 | Change |
|---|---|---|---|
| BB | 1.76% | 2.14% | +38bp |
| Single-B | 3.00% | 3.97% | +97bp |
| CCC & lower | 8.71% | 13.59% | +488bp |
| Broad index | 2.89% | 3.60% | +71bp |

Every band widened, and each step down the ladder widened more than the one above it. The index's +71bp lands between BB and single-B, so on its own it hides the decompression. The shape holds for all 64 start dates I tested within 45 days either side of the comparison date.

## What decompression can't explain

Spread data tells you where in the rating stack the market is asking for more pay. It doesn't tell you why, and it can't tell you which companies. A CCC spread is an average over issuers in very different situations.

- **Defaults don't cover it.** Fitch (2026-12-06) expects the 2027 US high yield default rate to rise 40 to 90bp. Expected loss moves less than the default rate, and CCC spreads moved +488bp, so most of that move is something else: more pay demanded for the same risk, liquidity, positioning, or which bonds happen to be rated CCC now. Spread data can't separate those.
- **Ratings migrate.** The CCC group a year ago and the CCC group today aren't the same bonds, and without constituent data I can't split repricing from migration.
- **The tail is concentrated.** In HYG's holdings on 2026-12-09, 3.99% of bond market value was priced below 80. Communications and healthcare were over-represented. Grouping those bonds roughly by issuer name, one issuer made up most of the healthcare part, and a few cable and telecom names made up a large share of communications. So part of what looks like a market-wide CCC story may be a handful of capital structures.

## What's not done yet: the company work

Explaining the tail means doing credit work on individual issuers, and none of it is in this repo yet:

- free cash flow against interest, capex and upcoming maturities
- customer retention and revenue durability, for example subscriber trends at the cable and telecom names in the tail
- leverage, liquidity, covenants and likely recoveries
- the maturity wall and refinancing needs

The next step is to take the issuers concentrated in the sub-80 bucket one at a time, and ask whether their fundamentals explain their prices or whether the market is paying up beyond them. That is the question I'd want to talk through with a desk.

## Files

| File | What it does |
|---|---|
| `refresh.py` | Downloads the four FRED series and the HYG holdings CSV, saves a dated holdings snapshot, and runs the three scripts below |
| `derive.py` | Levels, 12-month changes, 3-year ranges, CCC/BB ratio, rebased series, robustness check, Treasury context |
| `hyg_derive.py` | HYG price buckets, sub-80 sector mix, coupon and yield-to-worst comparison |
| `allin.py` | 5-year Treasury plus OAS per band |

## Run it

Python 3 standard library only, no installs. `curl` must be on the path.

```bash
python3 refresh.py
```

This writes outputs to `derived/`. Treasury yields refresh only if `ALPHAVANTAGE_API_KEY` is set. `--publish` republishes my own dashboard through Claude Code and won't work for anyone else.

## Data

None of the source data is in this repo. `refresh.py` downloads it from the public pages:

- [BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2), [BAMLH0A1HYBB](https://fred.stlouisfed.org/series/BAMLH0A1HYBB), [BAMLH0A2HYB](https://fred.stlouisfed.org/series/BAMLH0A2HYB), [BAMLH0A3HYC](https://fred.stlouisfed.org/series/BAMLH0A3HYC): ICE Data Indices, LLC, via FRED
- [iShares HYG](https://www.ishares.com/us/products/239565/ishares-iboxx-high-yield-corporate-bond-etf) fund holdings
- Alpha Vantage `TREASURY_YIELD`, 5-year and 10-year

FRED keeps three years of these series, so every high, low and range means within those three years. There's no history before December 2023 and no proxy series. The Fitch figures are cited, not downloaded.
