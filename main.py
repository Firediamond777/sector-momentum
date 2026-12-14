"""Run the sector momentum backtest: choose a lookback on 2005-2015, test it on 2016 onward.

Usage:  source .venv/bin/activate
        python main.py

Writes CSV tables and growth.png to the results folder.
Sharpe ratios use a 0% risk-free rate. This is a simplification.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw charts straight to files, without opening a window

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

import metrics
import strategy

LOOKBACKS = [3, 6, 12]
CHOOSE_START = "2005-01-01"
CHOOSE_END = "2015-12-31"
TEST_START = "2016-01-01"
TEST_END = "9999-12-31"  # no end date: use every month available

HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "results"

STRATEGY_COLOR = "#257de0"   # blue
BENCHMARK_COLOR = "#f47230"  # orange
GRID_COLOR = "#e7e7e7"
TEXT_COLOR = "#191919"


# Run one lookback on the full price history, then keep only the months between start and end.
def run_period(prices, lookback, start, end):
    df = strategy.add_returns(prices)
    df = strategy.add_signal(df, lookback)
    df = strategy.add_weights(df)
    # Signals were built from the full history first, so the first month of the
    # period still uses earlier prices. Cutting the weights here means the period
    # starts from cash: the first month buys the 3 ETFs and pays for it.
    in_period = (df["date"] >= start) & (df["date"] <= end)
    weights = df[in_period].copy()
    results = strategy.monthly_results(weights)
    return weights, results


# Calculate annual return, volatility, Sharpe ratio and max drawdown for one series of monthly returns.
def basic_measures(returns):
    return {
        "annual_return_%": metrics.annual_return(returns) * 100,
        "volatility_%": metrics.volatility(returns) * 100,
        "sharpe": metrics.sharpe_ratio(returns),
        "max_drawdown_%": metrics.max_drawdown(returns) * 100,
    }


# Build the 2005-2015 table: one row per lookback (after costs), plus the benchmark.
def choose_period_table(prices):
    rows = []
    benchmark_returns = None
    for lookback in LOOKBACKS:
        weights, results = run_period(prices, lookback, CHOOSE_START, CHOOSE_END)
        row = {"portfolio": f"{lookback}-month lookback", "lookback": lookback}
        row.update(basic_measures(results["net_return"]))
        row["t_stat_vs_benchmark"] = metrics.t_statistic(
            results["net_return"], results["benchmark_return"]
        )
        row["avg_monthly_turnover"] = results["turnover"].mean()
        row["months"] = len(results)
        rows.append(row)
        benchmark_returns = results["benchmark_return"]

    # The benchmark is the same for every lookback, so use the last one.
    benchmark_row = {"portfolio": "benchmark", "lookback": None}
    benchmark_row.update(basic_measures(benchmark_returns))
    benchmark_row["months"] = len(benchmark_returns)
    rows.append(benchmark_row)
    return pd.DataFrame(rows)


# Return the lookback with the highest Sharpe ratio in the choosing-period table.
def pick_best_lookback(table):
    best_lookback = None
    best_sharpe = None
    for i in range(len(table)):
        row = table.iloc[i]
        if row["portfolio"] == "benchmark":
            continue
        if best_sharpe is None or row["sharpe"] > best_sharpe:
            best_sharpe = row["sharpe"]
            best_lookback = int(row["lookback"])
    return best_lookback


# Build the 2016-onward table: each measure for the strategy (after costs) next to the benchmark.
def test_period_table(results):
    strategy_measures = basic_measures(results["net_return"])
    benchmark_measures = basic_measures(results["benchmark_return"])

    rows = []
    for measure in strategy_measures:
        rows.append({
            "measure": measure,
            "strategy": strategy_measures[measure],
            "benchmark": benchmark_measures[measure],
        })

    gap = results["net_return"] - results["benchmark_return"]
    rows.append({"measure": "avg_monthly_gap_%", "strategy": gap.mean() * 100, "benchmark": None})
    rows.append({
        "measure": "t_stat_vs_benchmark",
        "strategy": metrics.t_statistic(results["net_return"], results["benchmark_return"]),
        "benchmark": None,
    })
    rows.append({"measure": "avg_monthly_turnover", "strategy": results["turnover"].mean(), "benchmark": None})
    rows.append({"measure": "total_cost_%", "strategy": results["cost"].sum() * 100, "benchmark": None})
    rows.append({"measure": "months", "strategy": len(results), "benchmark": len(results)})
    return pd.DataFrame(rows)


# Count how many months each of the 9 ETFs was held, and what share of all months that is.
def holdings_table(weights):
    held = weights[weights["weight"] > 0]
    n_months = weights["date"].nunique()
    rows = []
    for ticker in sorted(weights["ticker"].unique()):
        months_held = len(held[held["ticker"] == ticker])
        rows.append({
            "ticker": ticker,
            "months_held": months_held,
            "share_of_months_%": months_held / n_months * 100,
        })
    table = pd.DataFrame(rows)
    return table.sort_values("months_held", ascending=False).reset_index(drop=True)


# Turn monthly returns into the value of $1 at the end of each month, starting with the $1 itself.
def growth_of_one_dollar(returns):
    values = [1.0]
    value = 1.0
    for r in returns:
        value = value * (1 + r)
        values.append(value)
    return values


# Draw the growth of $1 for the strategy and the benchmark and save it as a PNG file.
def save_growth_chart(results, start_date, lookback, path):
    # The first point is the $1 at the end of Dec 2015, before any test-month return.
    text_dates = [start_date] + list(results["date"])
    dates = pd.to_datetime(text_dates)
    strategy_values = growth_of_one_dollar(results["net_return"])
    benchmark_values = growth_of_one_dollar(results["benchmark_return"])
    last_month = dates[-1].strftime("%b %Y")

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(
        dates, strategy_values,
        color=STRATEGY_COLOR, linewidth=2,
        label=f"Momentum strategy, {lookback}-month lookback (after 0.10% costs)",
    )
    ax.plot(
        dates, benchmark_values,
        color=BENCHMARK_COLOR, linewidth=2, linestyle="--",
        label="Benchmark: all 9 sector ETFs, equal weight (no costs)",
    )
    ax.axhline(1.0, color="#c2c2c2", linewidth=1)
    ax.set_title(f"Growth of $1 invested in January 2016, to {last_month}", color=TEXT_COLOR)
    ax.set_xlabel("Month end", color=TEXT_COLOR)
    ax.set_ylabel("Value of $1 invested (US dollars)", color=TEXT_COLOR)
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:.2f}"))
    ax.grid(True, color=GRID_COLOR, linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# Print a table with a heading and rounded numbers.
def show(title, table):
    print(f"\n=== {title} ===")
    print(table.round(3).to_string(index=False))


# Run the whole backtest: choose on 2005-2015, test on 2016 onward, print and save everything.
def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    prices = strategy.load_prices()

    # Steps 2 and 3: compare the lookbacks on 2005-2015 and pick the best Sharpe ratio.
    choose = choose_period_table(prices)
    show("Jan 2005 - Dec 2015, after costs", choose.drop(columns=["lookback"]))
    best = pick_best_lookback(choose)
    print(f"\nChosen lookback (highest Sharpe ratio, 2005-2015): {best} months")

    # Step 4: run only the chosen lookback on 2016 onward.
    weights, results = run_period(prices, best, TEST_START, TEST_END)
    first_month = results["date"].iloc[0]
    last_month = results["date"].iloc[-1]
    test = test_period_table(results)
    show(f"Test period {first_month} to {last_month}: {best}-month lookback vs benchmark", test)

    # Step 5: how often each sector was held.
    held = holdings_table(weights)
    show("How often each sector was held, 2016 onward", held)

    # Step 6: save the tables.
    choose.to_csv(RESULTS_DIR / "choose_period.csv", index=False)
    test.to_csv(RESULTS_DIR / "test_period.csv", index=False)
    held.to_csv(RESULTS_DIR / "test_holdings.csv", index=False)
    results.to_csv(RESULTS_DIR / "test_monthly_returns.csv", index=False)

    # Step 7: the growth chart. It starts at the last month end before the test period.
    before_test = prices[prices["date"] < TEST_START]
    start_date = before_test["date"].max()
    save_growth_chart(results, start_date, best, RESULTS_DIR / "growth.png")

    print(f"\nSaved 4 CSV files and growth.png to {RESULTS_DIR.name}/")


if __name__ == "__main__":
    main()
