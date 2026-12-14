"""Run three sanity checks on the prices table in prices.db.

Usage:  .venv/bin/python check_data.py
Run get_data.py first so that prices.db exists.

Table: prices
    date      TEXT  (like "2026-11-28")
    ticker    TEXT  (like "XLK")
    adj_close REAL  (adjusted closing price)
"""

import sqlite3
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "prices.db"


# Check 1: one row per ticker, with how many rows it has and its first and last date.
ROWS_PER_TICKER_SQL = """
SELECT ticker,
       COUNT(*)    AS n_rows,
       MIN(date) AS first_date,
       MAX(date) AS last_date
FROM prices
GROUP BY ticker
ORDER BY ticker;
"""

# Check 2: every row where adj_close is missing, zero or negative.
BAD_PRICES_SQL = """
SELECT date, ticker, adj_close
FROM prices
WHERE adj_close IS NULL OR adj_close <= 0;
"""

# Check 3: every (ticker, date) pair that appears more than once, and how many times.
DUPLICATES_SQL = """
SELECT ticker, date, COUNT(*) AS times
FROM prices
GROUP BY ticker, date
HAVING COUNT(*) > 1;
"""


# Stop with a clear message if prices.db has not been created yet.
def check_db_exists():
    if not DB_PATH.exists():
        sys.exit(f"ERROR: {DB_PATH.name} not found. Run get_data.py first.")


# Run one query and print its result as a table, or say that it is not written yet.
def run_check(con, title, sql):
    print(f"\n=== {title} ===")
    if "TODO" in sql:
        print("Not written yet (the query still has its TODO).")
        return
    result = pd.read_sql_query(sql, con)
    if len(result) == 0:
        print("No rows returned.")
    else:
        print(result.to_string(index=False))


# Open the database read-only, run the three checks, then close it.
def main():
    check_db_exists()
    # mode=ro opens the file read-only, so a mistake in a query cannot change the data.
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        run_check(
            con, "1. Rows, first date and last date per ticker", ROWS_PER_TICKER_SQL
        )
        run_check(con, "2. Missing or non-positive adj_close", BAD_PRICES_SQL)
        run_check(con, "3. Duplicate (ticker, date) pairs", DUPLICATES_SQL)
    finally:
        con.close()


if __name__ == "__main__":
    main()
