"""Download monthly adjusted closes for 9 sector ETFs and save them to prices.db.

Usage:  .venv/bin/python get_data.py
Needs a file called .env next to this script containing:
    ALPHAVANTAGE_API_KEY=your_key_here
"""

import os
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import requests
from dotenv import load_dotenv

# The 9 original SPDR Select Sector ETFs.
TICKERS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]

URL = "https://www.alphavantage.co/query"
SERIES_KEY = "Monthly Adjusted Time Series"
PAUSE_SECONDS = 15
TIMEOUT_SECONDS = 30

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "prices.db"


# Replace the API key with *** in a piece of text so it is never shown on screen.
def hide_key(text, api_key):
    if not api_key:
        return text
    return text.replace(api_key, "***")


# Print an error message (with the key hidden) and end the whole program.
def stop(message, api_key):
    sys.exit("ERROR: " + hide_key(message, api_key))


# Download one ticker from Alpha Vantage and return a list of (date, ticker, adj_close) rows.
def fetch_monthly(ticker, api_key):
    params = {
        "function": "TIME_SERIES_MONTHLY_ADJUSTED",
        "symbol": ticker,
        "apikey": api_key,
    }
    try:
        response = requests.get(URL, params=params, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        # Network errors include the full URL, which includes the key.
        stop(f"request for {ticker} failed: {e}", api_key)
    except ValueError:
        stop(f"reply for {ticker} was not JSON: {response.text[:500]}", api_key)

    series = None
    if isinstance(data, dict):
        series = data.get(SERIES_KEY)

    if not series:
        # No prices: show whatever Alpha Vantage said instead.
        if isinstance(data, dict):
            message = (
                data.get("Error Message")
                or data.get("Information")
                or data.get("Note")
                or str(data)
            )
        else:
            message = str(data)
        stop(f"no price data for {ticker}. Alpha Vantage said: {message}", api_key)

    rows = []
    for day, values in series.items():
        adj_close = float(values["5. adjusted close"])
        rows.append((day, ticker, adj_close))
    return rows


# Remove rows from this calendar month, because the month has not finished yet.
def drop_current_month(rows):
    this_month = date.today().strftime("%Y-%m")
    kept = []
    for row in rows:
        row_date = row[0]
        if not row_date.startswith(this_month):
            kept.append(row)
    return kept


# Return the earliest and latest date in a list of rows.
def date_range(rows):
    dates = []
    for row in rows:
        dates.append(row[0])
    return min(dates), max(dates)


# Tell sort() to order rows by ticker first, then by date.
def ticker_then_date(row):
    return (row[1], row[0])


# Replace the prices table in one transaction, so it saves all of the rows or none of them.
def save(rows):
    # autocommit=False: every statement, including DROP/CREATE, is inside one
    # transaction that `with con:` commits on success or rolls back on error.
    con = sqlite3.connect(DB_PATH, autocommit=False)
    try:
        with con:
            con.execute("DROP TABLE IF EXISTS prices")
            con.execute(
                """CREATE TABLE prices (
                       date      TEXT NOT NULL,
                       ticker    TEXT NOT NULL,
                       adj_close REAL NOT NULL,
                       PRIMARY KEY (ticker, date)
                   )"""
            )
            con.executemany("INSERT INTO prices VALUES (?, ?, ?)", rows)
    finally:
        con.close()


# Load the key, download all 9 tickers, and save them only if every download worked.
def main():
    load_dotenv(HERE / ".env")
    api_key = os.getenv("ALPHAVANTAGE_API_KEY", "").strip()
    if not api_key:
        sys.exit("ERROR: ALPHAVANTAGE_API_KEY not found. Put it in a .env file next to get_data.py.")

    all_rows = []
    for i, ticker in enumerate(TICKERS):
        if i > 0:
            time.sleep(PAUSE_SECONDS)  # free plan rate limit
        print(f"[{i + 1}/{len(TICKERS)}] downloading {ticker}...")
        rows = drop_current_month(fetch_monthly(ticker, api_key))
        if rows:
            first_date, last_date = date_range(rows)
            print(f"    {len(rows)} months, {first_date} to {last_date}")
        else:
            print("    0 months")
        all_rows.extend(rows)

    # Only reached if all 9 downloads succeeded (any failure exits above).
    all_rows.sort(key=ticker_then_date)
    save(all_rows)
    print(f"Saved {len(all_rows)} rows for {len(TICKERS)} tickers to {DB_PATH.name} (table: prices).")


if __name__ == "__main__":
    main()
