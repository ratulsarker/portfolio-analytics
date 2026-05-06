import json
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler

TRADING_DAYS = 252

def calculate_metrics(portfolio_returns, benchmark_returns, weights, tickers, prices):
    """Calculate all portfolio metrics."""
    # Cumulative returns
    cum_portfolio = (1 + portfolio_returns).cumprod()
    cum_benchmark = (1 + benchmark_returns).cumprod()

    total_return = float(cum_portfolio.iloc[-1] - 1)
    benchmark_total_return = float(cum_benchmark.iloc[-1] - 1)

    # CAGR
    n_years = len(portfolio_returns) / TRADING_DAYS
    cagr = float((cum_portfolio.iloc[-1]) ** (1 / n_years) - 1) if n_years > 0 else 0

    # Volatility (annualized)
    volatility = float(portfolio_returns.std() * np.sqrt(TRADING_DAYS))

    # Sharpe Ratio (risk-free rate ~4.5% annualized)
    risk_free_daily = 0.045 / TRADING_DAYS
    excess_returns = portfolio_returns - risk_free_daily
    sharpe = float(excess_returns.mean() / portfolio_returns.std() * np.sqrt(TRADING_DAYS)) if portfolio_returns.std() > 0 else 0

    # Sortino Ratio
    downside = portfolio_returns[portfolio_returns < risk_free_daily]
    downside_std = float(downside.std() * np.sqrt(TRADING_DAYS)) if len(downside) > 0 else 0
    sortino = float(excess_returns.mean() * TRADING_DAYS / (downside_std)) if downside_std > 0 else 0

    # Max Drawdown
    rolling_max = cum_portfolio.cummax()
    drawdown_series = (cum_portfolio - rolling_max) / rolling_max
    max_drawdown = float(drawdown_series.min())
    max_drawdown_date = str(drawdown_series.idxmin().date()) if not drawdown_series.empty else ""

    # Beta vs benchmark
    cov_matrix = np.cov(portfolio_returns.values, benchmark_returns.values)
    beta = float(cov_matrix[0, 1] / cov_matrix[1, 1]) if cov_matrix[1, 1] != 0 else 1.0

    # Current value of $10,000
    final_value = float(10000 * cum_portfolio.iloc[-1])

    # Individual holdings
    holdings = []
    for i, ticker in enumerate(tickers):
        if ticker in prices.columns:
            ticker_returns = prices[ticker].pct_change().dropna()
            ticker_cum = (1 + ticker_returns).cumprod()
            ticker_total_return = float(ticker_cum.iloc[-1] - 1) if not ticker_cum.empty else 0
            contribution = ticker_total_return * weights[i]
            holdings.append({
                "ticker": ticker,
                "weight": weights[i],
                "total_return": ticker_total_return,
                "contribution": contribution,
                "current_price": float(prices[ticker].iloc[-1]) if not prices[ticker].empty else 0,
                "annualized_vol": float(ticker_returns.std() * np.sqrt(TRADING_DAYS)) if not ticker_returns.empty else 0,
            })

    # Cumulative returns series (sampled for chart)
    dates = [str(d.date()) for d in cum_portfolio.index]
    port_vals = [round(v, 6) for v in cum_portfolio.values.tolist()]
    bench_vals = [round(v, 6) for v in cum_benchmark.values.tolist()]
    dd_vals = [round(v, 6) for v in drawdown_series.values.tolist()]

    # Sample to ~500 points for performance
    if len(dates) > 500:
        step = len(dates) // 500
        dates = dates[::step]
        port_vals = port_vals[::step]
        bench_vals = bench_vals[::step]
        dd_vals = dd_vals[::step]

    # Rolling 30-day volatility
    rolling_vol = portfolio_returns.rolling(30).std() * np.sqrt(TRADING_DAYS)
    rolling_vol = rolling_vol.dropna()
    rv_dates = [str(d.date()) for d in rolling_vol.index]
    rv_vals = [round(v, 6) for v in rolling_vol.values.tolist()]
    if len(rv_dates) > 500:
        step = len(rv_dates) // 500
        rv_dates = rv_dates[::step]
        rv_vals = rv_vals[::step]

    # Correlation matrix
    returns_df = pd.DataFrame()
    valid_tickers = []
    for ticker in tickers:
        if ticker in prices.columns:
            r = prices[ticker].pct_change().dropna()
            returns_df[ticker] = r
            valid_tickers.append(ticker)
    
    corr_matrix = []
    if len(valid_tickers) > 1:
        corr = returns_df[valid_tickers].corr()
        for row_ticker in valid_tickers:
            for col_ticker in valid_tickers:
                corr_matrix.append({
                    "x": col_ticker,
                    "y": row_ticker,
                    "v": round(float(corr.loc[row_ticker, col_ticker]), 4)
                })

    return {
        "metrics": {
            "total_return": round(total_return, 4),
            "benchmark_total_return": round(benchmark_total_return, 4),
            "cagr": round(cagr, 4),
            "volatility": round(volatility, 4),
            "sharpe_ratio": round(sharpe, 4),
            "sortino_ratio": round(sortino, 4),
            "max_drawdown": round(max_drawdown, 4),
            "max_drawdown_date": max_drawdown_date,
            "beta": round(beta, 4),
            "final_value": round(final_value, 2),
            "n_years": round(n_years, 2),
        },
        "cumulative_returns": {
            "dates": dates,
            "portfolio": port_vals,
            "benchmark": bench_vals,
        },
        "drawdown": {
            "dates": dates,
            "values": dd_vals,
        },
        "rolling_volatility": {
            "dates": rv_dates,
            "values": rv_vals,
        },
        "correlation": {
            "tickers": valid_tickers,
            "matrix": corr_matrix,
        },
        "holdings": holdings,
    }


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            data = json.loads(body)

            tickers = data.get("tickers", ["VTI", "BND"])
            weights = data.get("weights", [0.6, 0.4])
            period = data.get("period", "5y")
            benchmark = data.get("benchmark", "SPY")

            # Validate
            if len(tickers) != len(weights):
                raise ValueError("Tickers and weights must have same length")
            if abs(sum(weights) - 1.0) > 0.01:
                raise ValueError("Weights must sum to 1.0")
            if not tickers:
                raise ValueError("At least one ticker required")

            # Map period to yfinance period
            period_map = {
                "1y": "1y",
                "3y": "3y",
                "5y": "5y",
                "10y": "10y",
                "ytd": "ytd",
            }
            yf_period = period_map.get(period, "5y")

            # Download data
            all_tickers = list(set(tickers + [benchmark]))
            raw = yf.download(all_tickers, period=yf_period, auto_adjust=True, progress=False)

            # Handle single vs multi-ticker
            if "Close" in raw.columns:
                prices = raw["Close"]
            else:
                prices = raw

            if isinstance(prices, pd.Series):
                prices = prices.to_frame(name=tickers[0])

            prices = prices.dropna(how="all")

            # Validate tickers exist
            missing = [t for t in tickers if t not in prices.columns]
            if missing:
                raise ValueError(f"Could not find data for: {', '.join(missing)}")

            # Portfolio returns (daily)
            returns = prices[tickers].pct_change().dropna()
            weights_arr = np.array(weights)
            portfolio_returns = returns.dot(weights_arr)

            benchmark_returns = prices[benchmark].pct_change().dropna()

            # Align
            common_idx = portfolio_returns.index.intersection(benchmark_returns.index)
            portfolio_returns = portfolio_returns.loc[common_idx]
            benchmark_returns = benchmark_returns.loc[common_idx]

            if len(portfolio_returns) < 20:
                raise ValueError("Not enough data for selected period")

            result = calculate_metrics(
                portfolio_returns,
                benchmark_returns,
                weights,
                tickers,
                prices.loc[common_idx]
            )

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

        except ValueError as e:
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"error": f"Server error: {str(e)}"}).encode())

    def log_message(self, format, *args):
        pass
