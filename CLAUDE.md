# Project: sector momentum backtest

## About me
I am a sophomore applying for analyst internships at quant firms and hedge funds.
I know pandas: filtering, groupby, agg, transform, merge, pivot_table, melt,
apply and for loops. I know basic SQL.
I have NOT learned dates in pandas, NumPy, matplotlib, APIs or SQLite in Python.
Explain those in plain English the first time they appear.

## How to work with me
- Build only the file I ask for, then stop.
- Use simple functions. No classes and no clever one-liners.
- Put a one-sentence plain English comment above each function.
- After each file, explain it step by step, then ask me 3 questions about it.
  Wait for my answers and correct me.
- Never open, print or copy the .env file.
- Never make up a price or a result. If something fails, tell me.

## Strategy rules (do not change without asking me)
- ETFs: XLB XLE XLF XLI XLK XLP XLU XLV XLY
- Monthly adjusted closing prices
- Signal for month t uses prices up to the end of month t-1 only
- Hold the top 3, one third each
- Cost: 0.10% of the value traded, based on changes in target weights
- Benchmark: all 9 ETFs, equal weight each month, no costs
- Lookbacks to try: 3, 6 and 12 months
- Choose using Jan 2005 to Dec 2015. Test on Jan 2016 onward.
- Drop the current month if it is not finished
- Sharpe ratio uses a 0% risk-free rate, stated as a simplification