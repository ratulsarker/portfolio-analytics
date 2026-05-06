# 📊 Portfolio Analytics Dashboard

> A live portfolio analytics tool for analyzing any combination of stocks and ETFs with real market data.

![Portfolio Analytics Dashboard](https://via.placeholder.com/1200x630/0a0a0f/4d9fff?text=Portfolio+Analytics+Dashboard)

**Live Demo:** [portfolio-analytics.vercel.app](https://portfolio-analytics.vercel.app)

---

## What It Does

Input any combination of tickers and weights, pick a time period, and get institutional-grade portfolio analytics instantly — no account, no API key, no cost.

### Key Features

- **Portfolio Input** — Enter any stock/ETF tickers with custom weights
- **Pre-loaded Examples** — 60/40 Classic, Ray Dalio's All-Weather, Tech Growth, Dividend
- **Live Market Data** — Pulled in real-time from Yahoo Finance
- **8 Performance Metrics** — Total return, CAGR, Sharpe, Sortino, drawdown, beta, and more
- **4 Interactive Charts** — Cumulative returns, drawdown, rolling volatility, allocation pie
- **Correlation Heatmap** — See how your holdings move together
- **Holdings Breakdown** — Return, contribution, and volatility per holding

---

## How to Use

1. **Choose a preset** or enter your own tickers + weights
2. **Weights must sum to 1.0** (the UI tells you)
3. **Select a time period** — 1Y, 3Y, 5Y, 10Y, or YTD
4. **Choose a benchmark** — SPY, QQQ, AGG, or VT
5. Click **Analyze Portfolio** (or press `Cmd/Ctrl + Enter`)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML + Tailwind CSS + Chart.js |
| Backend | Python serverless (Vercel Functions) |
| Data | `yfinance` — free, no API key |
| Hosting | Vercel |
| Font | Inter + JetBrains Mono |

No database. No auth. Just clean, fast analytics.

---

## Metrics Explained

### Total Return
The simple percentage gain or loss over the selected period. If your portfolio went from $10,000 to $13,500, total return = 35%.

### CAGR (Compound Annual Growth Rate)
Annualized return if you held for the entire period. Smooths out volatility for apples-to-apples comparison.

> Formula: `(End Value / Start Value)^(1/Years) - 1`

### Annualized Volatility
Standard deviation of daily returns, scaled to a year. Higher volatility = more risk. Think of it as "how wild the ride is."

- **< 10%**: Low (bond-like)
- **10–20%**: Moderate (typical diversified portfolio)
- **> 20%**: High (concentrated equity)

### Sharpe Ratio
Return per unit of **total** risk, adjusted for the risk-free rate (~4.5%).

> Formula: `(Portfolio Return - Risk-Free Rate) / Volatility`

- **> 1.0**: Good — you're being compensated for risk
- **0.5–1.0**: Acceptable
- **< 0.5**: Poor risk-adjusted return

### Sortino Ratio
Like Sharpe, but only penalizes **downside** volatility. Considered a better measure because investors don't actually mind upside volatility.

> Formula: `(Portfolio Return - Risk-Free Rate) / Downside Deviation`

### Max Drawdown
The largest peak-to-trough decline. If a portfolio hit $15,000 then fell to $9,000, max drawdown = −40%.

**Why it matters:** Institutional investors and allocators care deeply about drawdown. A portfolio that drops 50% needs to gain 100% just to break even.

### Beta
Sensitivity to benchmark movements. Calculated via covariance of portfolio vs benchmark returns.

- **Beta = 1.0**: Moves 1:1 with the market
- **Beta = 1.3**: If market drops 10%, expect ~13% drop
- **Beta = 0.7**: Lower market sensitivity (defensive)

### $10K Value
Answers the simple question: "If I invested $10,000 on day one, what is it worth today?"

---

## Project Structure

```
portfolio-analytics/
├── api/
│   └── analyze.py          # Serverless function — all analytics logic
├── public/
│   └── index.html          # Single-page frontend
├── vercel.json             # Deployment config
├── requirements.txt        # Python deps (yfinance, pandas, numpy)
└── README.md
```

---

## Interview Talking Points

**"Walk me through the architecture."**
> Single-page frontend calls a Python serverless function on Vercel. The function uses `yfinance` to pull historical OHLCV data, computes all metrics with `pandas`/`numpy`, and returns JSON. The frontend renders everything with Chart.js. No database, no auth — stateless by design.

**"How did you calculate the Sharpe ratio?"**
> `(mean_daily_excess_returns / std_daily_returns) × √252`. I used a 4.5% annual risk-free rate (approximate T-bill rate), converted to daily.

**"Why yfinance?"**
> It's free, no API key needed, and wraps Yahoo Finance's adjusted price data. For a demo project it's ideal — in production I'd use a paid provider like Polygon.io or Refinitiv for reliability and rate limits.

**"How would you scale this?"**
> Add Redis caching for repeated ticker/period combos, move to a proper time-series DB (TimescaleDB or InfluxDB) for historical data, implement rate limiting, and add user portfolios with persistence.

**"What finance concepts does this demonstrate?"**
> Modern Portfolio Theory (diversification + correlation), risk-adjusted returns (Sharpe/Sortino), downside risk (max drawdown), CAPM (beta), and CAGR. This covers roughly Level I CFA quantitative methods and portfolio management.

---

## Local Development

```bash
# Install Python deps
pip install yfinance pandas numpy

# Run locally with Vercel CLI
npm i -g vercel
vercel dev

# Or test the API directly
curl -X POST http://localhost:3000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"tickers":["VTI","BND"],"weights":[0.6,0.4],"period":"5y","benchmark":"SPY"}'
```

---

## License

MIT — use it, fork it, show it in interviews.

---

*Built by Ratul Sarker | MMA Candidate, Wilfrid Laurier University | CFA Level I*
