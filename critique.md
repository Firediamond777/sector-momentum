I couldn't open prices.db because I had no tool that runs code. So I reviewed the code and the four CSVs only. I left .env unopened.

**1. Look-ahead bias: OK**
- In `/Users/hitansh/Documents/sector-momentum/strategy.py`, `add_signal` (lines 44–47) builds the signal from `shift(1)` and `shift(1 + lookback)`. So month t only sees prices up to the end of t-1. The return being earned is month t's own return (`add_returns`, line 36).
- `check_look_ahead` in `/Users/hitansh/Documents/sector-momentum/check_strategy.py` scrambles prices from 2016 onward and confirms holdings before that date don't change. That's a good test.
- `drop_current_month` in `/Users/hitansh/Documents/sector-momentum/get_data.py` (lines 84–91) removes the unfinished month. The last row in the results is 2026-11-30.
- Small risk: `shift` counts rows, not calendar months. A missing month in the data would quietly stretch the lookback. `check_data.py` doesn't look for gaps.

**2. Overfitting: OK, with a small concern**
- The lookback was picked only on 2005–2015 (`pick_best_lookback`, `main.py` lines 87–97), and only 3 options were tried.
- The winner was the 3-month lookback, with a Sharpe of 0.634 against the benchmark's 0.595. Its t-stat against the benchmark was only 0.115 (`choose_period.csv`). So it "won" by noise.
- The 6- and 12-month lookbacks did worse than the benchmark (t-stats of -0.753 and -0.541). Even in the period used to choose, there was little sign the idea works.

**3. Costs: OK**
- `monthly_results` (`strategy.py` lines 82–101) charges 0.10% on the total change in target weights. The first month starts from cash (turnover 1.0 on 2016-01-29), and a full swap counts as 2.0. This matches CLAUDE.md.
- Over the test, turnover averaged 0.771 a month and total costs came to 10.1% (`test_period.csv`).
- 0.10% is reasonable for very liquid ETFs. It leaves out bid-ask spread and market impact, and it never charges for selling at the end.

**4. Benchmark: OK**
- The benchmark is the plain average of the 9 ETFs' returns each month, with no costs (`strategy.py` line 96). That's what CLAUDE.md asks for.
- It covers exactly the same months: 131 in the test and 132 in the choosing period.
- Charging the benchmark nothing slightly favours it, so the comparison is conservative.

**5. Luck: PROBLEM for any claim that the strategy wins**
Over the test period (`test_period.csv`):

| Measure | Strategy (after costs) | Benchmark |
|---|---|---|
| Yearly return | 11.73% | 13.05% |
| Sharpe ratio | 0.790 | 0.919 |
| Average monthly gap | -0.086% | |
| t-stat of the gap | -0.446 | |

- The strategy did worse, and not by a statistically meaningful amount. The numbers support "no difference from equal weight", not an edge.
- The smaller worst fall (-18.66% against -23.57%) comes from one path through the data. It shouldn't be presented as a strength.
- The Sharpe ratio uses a 0% risk-free rate, and that is stated in `metrics.py` line 4 and `main.py` line 7.

**6. Data: CONCERN**
- **Fixed set of 9 ETFs.** The newer XLRE and XLC funds are left out. In 2018 the sector reshuffle moved big tech names out of XLK and into XLC, which changes what the "Technology" and "Consumer" funds actually hold during the test period.
- **XLK dominates.** It was held in 58.0% of test months (`test_holdings.csv`), so results lean heavily on one sector.
- **Data source.** All prices come from Alpha Vantage's free monthly adjusted series. I couldn't compare them with a second source.
- **Weak data checks.** `check_data.py` only looks for missing, non-positive or duplicate prices. It doesn't check for missing months or for all 9 tickers sharing the same dates.
- **Silently dropped months.** `add_weights` (`strategy.py` lines 64–66) drops any month where an ETF lacks a signal. That can hide a gap without any warning.

**Minor:** the comment on line 47 of `check_strategy.py` has stray text pasted into it ("rowspython check_strategy.py").

**Most important weakness:** the evidence. The code is mostly clean, but the chosen rule only beat the benchmark by noise in the choosing period (t-stat 0.115). It then lost in the test period (t-stat -0.446). Any write-up should say plainly that monthly top-3 sector momentum showed no edge over equal weight after costs.
