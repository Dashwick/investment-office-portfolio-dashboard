# Investment Office Portfolio Dashboard

A single-file asset allocation dashboard for a fictional $10.0B foundation, plus the Python scripts that generate every number in it.

**Live demo:** https://dashwick.github.io/investment-office-portfolio-dashboard/

![Dashboard overview](docs/screenshot.png)

> **Synthetic data. Not investment advice.** Every fund, manager, entity, account, holding, amount and return in this project is invented and generated from fixed random seeds. Public tickers, index names and corporate bond issuers appear only as labels. Nothing here describes a real portfolio, and nothing here is a recommendation to buy, sell or hold anything.

## What it shows

The portfolio is split between two fictional entities, **Foundation A (FA)** and **Trust B (TB)**, which can be viewed combined or on their own. It has 145 daily snapshots from April 30 to November 24, 2026.

| Tab | Contents |
|---|---|
| Overview | Allocation vs policy target (editable), history by asset class, active weights |
| Category / Daily View | Sub-class breakdown and day-over-day changes |
| Equity | ETF and single-stock holdings, look-through top names and sectors, ETF overlap |
| Fixed Income | Core, Core Plus and Short Duration sleeves, duration, income and maturity schedules |
| Alternatives | Commitments, called and uncalled capital, co-investment terms, and a look-through holdings explorer (PE, real estate, private credit, infrastructure, hedge funds, sector, geography) |
| Cash & Equivalents | Money market fund, T-bills and operating cash |
| Reports | Investment committee, board and executive summaries |
| Tools | Yield, correlation matrix (public-index proxies) and a fee calculator |

The page is one self-contained `index.html` (Chart.js loaded from a CDN). No server and no build step are needed to view it. A matching synthetic custodian export is in `docs/sample_custodian_feed.xlsx`.

## Rebuild

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python build.py
```

This regenerates `docs/index.html` and `docs/sample_custodian_feed.xlsx`. The output is deterministic: the same seeds give the same portfolio, and the latest combined total is pinned to exactly $10,000,000,000.

## Layout

```
build.py                    entry point
build/
  gen_dates.py              snapshot calendar (US business days)
  gen_portfolio.py          holdings, prices, flows, daily blocks for each view
  gen_alts.py               look-through holdings for the alternatives explorer
  gen_tools.py              yield, correlation and fee tool pages
  build_dashboard.py        fills the dashboard template
  make_sample_feed.py       synthetic custodian feed (xlsx)
templates/                  data-free HTML templates with @@SLOT@@ placeholders
docs/                       built site (served by GitHub Pages)
```

## Author

Dashwick

## License

MIT. See [LICENSE](LICENSE).
