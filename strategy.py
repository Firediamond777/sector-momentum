"""Sector momentum strategy: returns, signal, weights and monthly results.

All data stays in long format: one row per (date, ticker).
Dates are kept as text like "2026-11-30". Text in year-month-day order sorts
the same way as real dates, so sorting and comparing still work.
"""

import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "prices.db"

TOP_N = 3
COST_RATE = 0.001  # 0.10% of the value traded


# Read the prices table from prices.db into a long DataFrame sorted by ticker and date.
def load_prices():
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        df = pd.read_sql_query(
            "SELECT date, ticker, adj_close FROM prices ORDER BY ticker, date", con
        )
    finally:
        con.close()
    return df


# Add each ETF's return for the month: this month's price / last month's price - 1.
def add_returns(df):
    df = df.sort_values(["ticker", "date"]).copy()
    df["prev_close"] = df.groupby("ticker")["adj_close"].shift(1)
    df["monthly_return"] = df["adj_close"] / df["prev_close"] - 1
    return df


# Add the momentum signal for each month, using only prices up to the end of the month before.
def add_signal(df, lookback):
    df = df.sort_values(["ticker", "date"]).copy()
    # End of last month (t-1).
    df["price_last_month"] = df.groupby("ticker")["adj_close"].shift(1)
    # End of the month 'lookback' months before that (t-1-lookback).
    df["price_lookback_start"] = df.groupby("ticker")["adj_close"].shift(1 + lookback)
    df["signal"] = df["price_last_month"] / df["price_lookback_start"] - 1
    return df


# Return 1/3 for a top-3 rank and 0 for every other rank.
def weight_from_rank(rank):
    if rank <= TOP_N:
        return 1 / TOP_N
    return 0.0


# Give the top 3 ETFs by signal a weight of 1/3 each month, and every other ETF a weight of 0.
def add_weights(df):
    df = df.copy()
    n_tickers = df["ticker"].nunique()

    # Skip months where the signal is missing: keep a month only if every ETF has a signal.
    df = df[df["signal"].notna()].copy()
    df["n_signals"] = df.groupby("date")["signal"].transform("count")
    df = df[df["n_signals"] == n_tickers].copy()

    # Within each date, the highest signal gets rank 1. method="first" breaks ties
    # by order, so exactly 3 ETFs can be in the top 3.
    df["rank"] = df.groupby("date")["signal"].rank(ascending=False, method="first")

    df["weight"] = df["rank"].apply(weight_from_rank)
    return df


# Turn the weights into one row per month: return before costs, amount traded, cost, return after costs, benchmark.
def monthly_results(df):
    df = df.sort_values(["ticker", "date"]).copy()

    # Last month's target weight for the same ETF. In the first month we start
    # from cash, so the previous weight is 0.
    df["prev_weight"] = df.groupby("ticker")["weight"].shift(1)
    df["prev_weight"] = df["prev_weight"].fillna(0)

    # How much of the portfolio was bought or sold in this ETF.
    df["traded"] = (df["weight"] - df["prev_weight"]).abs()

    # This ETF's contribution to the strategy's return this month.
    df["weighted_return"] = df["weight"] * df["monthly_return"]

    results = (
        df.groupby("date")
        .agg(
            gross_return=("weighted_return", "sum"),
            turnover=("traded", "sum"),
            benchmark_return=("monthly_return", "mean"),
        )
        .reset_index()
    )
    results["cost"] = COST_RATE * results["turnover"]
    results["net_return"] = results["gross_return"] - results["cost"]

    columns = [
        "date",
        "gross_return",
        "turnover",
        "cost",
        "net_return",
        "benchmark_return",
    ]
    return results[columns]
