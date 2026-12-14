# Sector Momentum Backtest

I tested whether holding the 3 sector ETFs that rose most over the past 3 months beats splitting my money equally across all 9. From January 2016 to November 2026, it did not: my strategy returned 11.7% a year vs 13.0% for the benchmark, and the gap could easily be luck.

![Growth of $1 invested in January 2016: momentum strategy vs equal-weight benchmark](results/growth.png)

## Results: January 2016 to November 2026 (131 months)

| Measure | Strategy (after costs) | Benchmark |
|---|---|---|
| Annual return | 11.7% | 13.0% |
| Volatility | 15.6% | 14.6% |
| Sharpe ratio (0% risk-free rate) | 0.79 | 0.92 |
| Worst drop (max drawdown) | −18.7% | −23.6% |
| Average monthly gap vs benchmark | −0.09% | |
| t-statistic of the gap | −0.45 | |
| Average monthly turnover | 77% | |
| Total trading costs | 10.1% | |

From 2016 onward, my strategy fell behind the benchmark: 11.7% a year vs 13.0%, and a Sharpe ratio of 0.79 vs 0.92. Its worst drop was smaller (−18.7% vs −23.6%), but that happened in one crash, so I don't treat it as proof.

My t-statistic was −0.45, which is well within −2 to 2. So the gap between my strategy and the benchmark could easily be luck.

I wouldn't recommend this to a portfolio manager. It underperformed simply holding all 9 ETFs, and before trading costs it was roughly a tie, so the extra trading was what made it fall behind. Trading costs averaged about 0.08% a month, which is almost the whole 0.09% monthly gap.

## How it works

It might work because investors can be slow to react to news, so sectors that are rising may keep rising for a while.

1. Download monthly adjusted closing prices for 9 US sector ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) and drop the current month if it is not finished.
2. At the start of each month, rank the 9 ETFs by how much they rose over the lookback period, using only prices up to the end of the previous month.
3. Hold the top 3, one third each, and charge 0.10% of the value traded whenever the target weights change.
4. Try lookbacks of 3, 6 and 12 months on January 2005 to December 2015, and pick the one with the highest Sharpe ratio (3 months).
5. Test only that lookback on January 2016 onward, against a benchmark that holds all 9 ETFs in equal weight each month with no costs.

## What the skeptic agent found and how I responded

I asked a separate Claude Code agent to review the project for mistakes and weak claims. Its full review is in [critique.md](critique.md).

**1. Look-ahead bias: OK.** The signal only uses prices up to the end of the previous month. It warned that a missing month would quietly stretch the lookback.
*My response:* I agree. I made sure there were no missing months with the checks, and all 9 ETFs were there from 2003 onward, so it shouldn't be a problem.

**2. Overfitting: OK, with a small concern.** The 3-month lookback beat the benchmark in 2005–2015 with a t-statistic of only 0.11.
*My response:* I agree. In 2005–2015, the period I used to choose, the 3-month lookback beat the benchmark by so little (t-stat 0.11) that it could easily have been luck. That helps explain why it didn't hold up from 2016 onward.

**3. Costs: OK.** The costs match my rules, but they leave out the bid-ask spread and market impact.
*My response:* I agree. 0.10% is reasonable for these ETFs. Real costs would be a bit higher, which would only make my strategy look worse.

**4. Benchmark: OK.** Charging the benchmark no costs slightly favours it.
*My response:* I agree. Not charging the benchmark makes my test slightly tougher, but the gap is small, so it doesn't change my conclusion.

**5. Luck: PROBLEM for any claim that the strategy wins.** The strategy trailed the benchmark, and the gap was not statistically meaningful.
*My response:* I agree. I didn't say the strategy wins, as it trailed the benchmark in growth and Sharpe ratio. Additionally, the t-stat of −0.45 meant that the gap could have just been luck. The smaller worst drop happened once, so it's more of an observation.

**6. Data: CONCERN.** The 9 ETFs leave out XLRE and XLC, XLK was held in 58% of test months, and the prices come from one source.
*My response:* XLRE and XLC were added too late for my data, and I couldn't account for big tech names moving from XLK to XLC. XLK did account for a lot of my holdings, so my results did lean heavily on a single sector. I checked XLK's prices against Yahoo Finance, and the returns matched. I made sure no months were missing with SQL, and none were found. 

## Limitations

- **0% risk-free rate.** The Sharpe ratio uses a 0% risk-free rate as a simplification.
- **Simple trading costs.** Costs are a flat 0.10% of the value traded, with no bid-ask spread or market impact.
- **No costs on the benchmark.** The benchmark rebalances to equal weight every month but pays nothing for it.
- **Only 9 US sector ETFs.** The results don't say anything about other markets, other sectors or individual stocks.
- **One test period.** January 2016 to November 2026 is a single stretch of history, and a different period could give a different answer.

Next, I would test momentum on hundreds of individual stocks. With more choices, there may be more real winners to find, but trading costs would matter even more.

## How to run it

You need Python 3 and your own free API key from [Alpha Vantage](https://www.alphavantage.co/support/#api-key). The key is not included in this project.

1. Set up the environment:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install pandas matplotlib requests python-dotenv
   ```
2. Create a file called `.env` in the project folder containing:
   ```
   ALPHAVANTAGE_API_KEY=your_key_here
   ```
3. Download the prices into `prices.db` (this pauses 15 seconds between ETFs because of the free plan's rate limit):
   ```
   python get_data.py
   ```
4. Check the data, then run the backtest and its checks:
   ```
   python check_data.py
   python main.py
   python check_strategy.py
   ```

`main.py` saves the CSV tables and `growth.png` to the `results` folder.

---

I built this project with Claude Code.
