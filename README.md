# WealthLens

Advisor-grade investment research portal for Indian mutual fund distributors and stock market advisors.

**Live:** https://yelchurisaimanoj.github.io/wealthlens/

- **Stock screener** — ~90 NSE large caps scored on momentum, quality (ROE, margins, debt), value and trend. Adjustable factor presets.
- **Fund rankings** — Direct-plan mutual funds ranked on risk-adjusted returns (Sharpe/Sortino), rolling-return consistency, drawdown control and capture ratios, not just past returns.
- **Sector outlook** — sector indices scored on momentum, relative strength vs Nifty, trend and news tone.
- **Portfolio review** — true XIRR from cash flows, allocation check.
- **Goal planner** — inflation-adjusted goal cost and required SIP with step-up.
- **News** — tagged market news from public RSS feeds with sentiment tone.

## Data & updates

- Mutual fund NAVs: AMFI via [MFAPI.in](https://www.mfapi.in) (free, updated 6x daily). Fund pages also refresh the latest NAV live in the browser.
- Stocks & sector indices: Yahoo Finance NSE end-of-day data (unofficial free source).
- News: public RSS feeds (Economic Times, Moneycontrol, Mint).
- A scheduled GitHub Action rebuilds all data daily (`.github/workflows/daily-data.yml`).

## Methodology

Full scoring formulas, data sources, assumptions and disclaimers: see the Methodology page in the app. Research tool, not investment advice.

## Dev

Static site, no build step. `pipeline/` holds the Python data pipeline (fetch + compute + verification). Site math is unit-tested in `tests/test_math.mjs`.
