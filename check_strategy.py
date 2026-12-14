"""Three checks on strategy.py. Prints PASS, FAIL or WAITING for each.

Usage:  source .venv/bin/activate
        python check_strategy.py
"""

import random

import pandas as pd

import strategy

LOOKBACKS = [3, 6, 12]
TEST_START = "2016-01-01"  # prices from this date onward get scrambled
LAST_SAFE_DATE = "2016-01-31"  # holdings up to here must not change
SEED = 42  # makes the "random" changes the same every run

# Check 3: made-up prices for 4 ETFs over 5 months (test inputs, not real prices).
TINY_DATES = ["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30", "2024-05-31"]
TINY_PRICES = {
    "AAA": [100, 110, 99, 108.9, 100],
    "BBB": [100, 95, 104.5, 94.05, 100],
    "CCC": [100, 105, 110.25, 110.25, 100],
    "DDD": [100, 102, 102, 107.1, 100],
}
TINY_LOOKBACK = 1

# Your hand-worked answer for check 3: the ETFs held in each month.
# None means "not answered yet". Write [] for a month where nothing is held.
MY_ANSWER = {
    "2024-01-31": [],
    "2024-02-29": [],
    "2024-03-31": ["AAA", "CCC", "DDD"],
    "2024-04-30": ["BBB", "CCC", "DDD"],
    "2024-05-31": ["AAA", "CCC", "DDD"],
}


# Run returns, signal and weights for one lookback and return the weights table.
def run_strategy(prices, lookback):
    df = strategy.add_returns(prices)
    df = strategy.add_signal(df, lookback)
    df = strategy.add_weights(df)
    return df


# Return the (date, ticker) that have a weight above 0, sorted, as a small table.
def holdings(weights):
    held = weights[weights["weight"] > 0]
    held = held[["date", "ticker"]].sort_values(["date", "ticker"])
    return held.reset_index(drop=True)


# Check 1: every month holds exactly 3 ETFs and the weights add up to 1.
def check_three_held(prices):
    passed = True
    for lookback in LOOKBACKS:
        weights = run_strategy(prices, lookback)
        weights["is_held"] = weights["weight"] > 0
        per_month = weights.groupby("date").agg(
            n_held=("is_held", "sum"),
            total_weight=("weight", "sum"),
        )
        bad_count = per_month[per_month["n_held"] != 3]
        bad_total = per_month[(per_month["total_weight"] - 1).abs() > 1e-9]
        print(
            f"    lookback {lookback}: {len(per_month)} months, "
            f"{len(bad_count)} with the wrong number held, "
            f"{len(bad_total)} with weights not adding to 1"
        )
        if len(bad_count) > 0 or len(bad_total) > 0:
            passed = False
    return passed


# Copy the prices and multiply every price from TEST_START onward by a random number between 0.5 and 1.5.
def scramble_future(prices):
    fake = prices.copy()
    rng = random.Random(SEED)
    is_future = fake["date"] >= TEST_START
    factors = []
    for i in range(is_future.sum()):
        factors.append(rng.uniform(0.5, 1.5))
    fake.loc[is_future, "adj_close"] = fake.loc[is_future, "adj_close"] * factors
    return fake


# Check 2: scrambling prices from Jan 2016 onward must not change any holding up to Jan 2016.
def check_look_ahead(prices):
    fake = scramble_future(prices)
    passed = True
    for lookback in LOOKBACKS:
        real_held = holdings(run_strategy(prices, lookback))
        fake_held = holdings(run_strategy(fake, lookback))

        real_early = real_held[real_held["date"] <= LAST_SAFE_DATE].reset_index(
            drop=True
        )
        fake_early = fake_held[fake_held["date"] <= LAST_SAFE_DATE].reset_index(
            drop=True
        )
        real_late = real_held[real_held["date"] > LAST_SAFE_DATE].reset_index(drop=True)
        fake_late = fake_held[fake_held["date"] > LAST_SAFE_DATE].reset_index(drop=True)

        early_same = real_early.equals(fake_early)
        late_changed = not real_late.equals(fake_late)
        last_early_date = real_early["date"].max()

        print(
            f"    lookback {lookback}: holdings up to {last_early_date} the same: {early_same}; "
            f"holdings after that changed: {late_changed}"
        )
        if not early_same:
            passed = False
        if not late_changed:
            # If nothing changed later either, the scramble did nothing and the test proves nothing.
            passed = False
        if not last_early_date.startswith("2016-01"):
            passed = False
    return passed


# Build the tiny made-up price table in long format: one row per (date, ticker).
def make_tiny_prices():
    rows = []
    for ticker, prices in TINY_PRICES.items():
        for i in range(len(TINY_DATES)):
            rows.append(
                {"date": TINY_DATES[i], "ticker": ticker, "adj_close": prices[i]}
            )
    return pd.DataFrame(rows)


# Print the tiny prices as a table with one row per month and one column per ETF.
def show_tiny_prices(tiny):
    wide = tiny.pivot_table(index="date", columns="ticker", values="adj_close")
    print(wide.to_string())


# Check 3: compare your hand-worked top 3 with the code's top 3 on the tiny example.
def check_tiny_example():
    tiny = make_tiny_prices()
    print(f"    Made-up prices, lookback = {TINY_LOOKBACK} month:")
    show_tiny_prices(tiny)

    for date in TINY_DATES:
        if MY_ANSWER[date] is None:
            print(
                "    Fill in MY_ANSWER at the top of check_strategy.py, then run again."
            )
            return "WAITING"

    held = holdings(run_strategy(tiny, TINY_LOOKBACK))
    passed = True
    for date in TINY_DATES:
        code_tickers = sorted(held[held["date"] == date]["ticker"])
        my_tickers = sorted(MY_ANSWER[date])
        if code_tickers == my_tickers:
            result = "match"
        else:
            result = "DIFFERENT"
            passed = False
        print(f"    {date}: you {my_tickers}, code {code_tickers} -> {result}")
    if passed:
        return "PASS"
    return "FAIL"


# Print PASS or FAIL for a True/False result.
def pass_or_fail(passed):
    if passed:
        return "PASS"
    return "FAIL"


# Load the real prices, run the three checks and print the result of each.
def main():
    prices = strategy.load_prices()

    print("Check 1: exactly 3 ETFs held each month, weights add up to 1")
    print("  -> " + pass_or_fail(check_three_held(prices)))

    print("\nCheck 2: look-ahead test (scramble prices from Jan 2016 onward)")
    print("  -> " + pass_or_fail(check_look_ahead(prices)))

    print("\nCheck 3: tiny example worked by hand")
    print("  -> " + check_tiny_example())


if __name__ == "__main__":
    main()
