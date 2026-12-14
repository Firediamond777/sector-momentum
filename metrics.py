"""Performance metrics calculated from monthly returns.

Returns are decimals: 0.02 means +2% for the month.
Sharpe ratio uses a 0% risk-free rate. This is a simplification.
"""

import math

import pandas as pd

MONTHS_PER_YEAR = 12


# Compound the monthly returns and turn the total growth into a yearly rate.
def annual_return(returns):
    returns = pd.Series(returns)
    growth = 1.0
    for r in returns:
        growth = growth * (1 + r)
    years = len(returns) / MONTHS_PER_YEAR
    return growth ** (1 / years) - 1


# Measure how much monthly returns bounce around, scaled up to a yearly number.
def volatility(returns):
    returns = pd.Series(returns)
    monthly_std = returns.std()  # sample standard deviation (divides by n - 1)
    return monthly_std * math.sqrt(MONTHS_PER_YEAR)


# Divide the yearly average return by the yearly volatility, with a 0% risk-free rate.
def sharpe_ratio(returns):
    returns = pd.Series(returns)
    yearly_average = returns.mean() * MONTHS_PER_YEAR
    return yearly_average / volatility(returns)


# Find the biggest fall from a high point to a later low point, counting the starting value as the first high point.
def max_drawdown(returns):
    returns = pd.Series(returns)
    value = 1.0
    peak = 1.0  # the starting value counts as the first high point
    worst = 0.0
    for r in returns:
        value = value * (1 + r)
        if value > peak:
            peak = value
        drawdown = value / peak - 1
        if drawdown < worst:
            worst = drawdown
    return worst


# Test whether the average monthly gap between strategy and benchmark is far from zero.
def t_statistic(strategy_returns, benchmark_returns):
    strategy_returns = pd.Series(strategy_returns).reset_index(drop=True)
    benchmark_returns = pd.Series(benchmark_returns).reset_index(drop=True)
    gap = strategy_returns - benchmark_returns
    n_months = len(gap)
    standard_error = gap.std() / math.sqrt(n_months)
    return gap.mean() / standard_error
