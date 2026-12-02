# Working Capital: Cash Conversion Cycle and Cash Need Forecast

How much cash will each company need, and where does it get trapped?

For my 85-company universe, this project uses receivables, inventory and payables from four years of real annual statements to measure the cash conversion cycle (CCC). It splits the change in working capital into growth and efficiency, and forecasts how much cash working capital will absorb over the next three years under three scenarios.

All numbers come from `outputs/metrics.json`.

![NVIDIA cycle](outputs/charts/featured_ccc.png)

## Key results

**NVIDIA (featured company).**
- **Growth trapped the cash.** Operating working capital rose from $7.8bn (FY2023) to $50.1bn (FY2026). Growth explains +$44.2bn of the change; faster or slower days explain -$1.9bn.
- **Inventory is where the cash sits.** The cycle is 133 days, mostly 125 days of inventory, partly offset by 57 days of payables.
- **Next three years.** Holding last year's days, working capital will absorb **$47.7bn** at 25% revenue growth a year (the growth cap; recent growth was about 100% a year).
- **Upside from better days.** Back at its best days of the last four years, the need halves to $23.9bn; at its peer group's median, $23.3bn.

![Forecast](outputs/charts/featured_forecast.png)

**Across 56 operating companies.**
- The median cash conversion cycle is 18 days.
- **20 companies run a negative cycle:** they collect from customers before paying suppliers, so suppliers finance their growth. Examples include Apple, Microsoft, Amazon, Meta, Coca-Cola, Inditex, L'Oréal and the oil majors.
- **Where the cash gets trapped:** inventory for 30 companies (pharma, semiconductors, luxury, aerospace) and receivables for 26.
- **Longest cycles:**

  | Company | Cycle (days) |
  |---|---|
  | ASML | 221 |
  | LVMH | 213 |
  | Pfizer | 192 |
  | SK Hynix | 177 |
  | AstraZeneca | 158 |

- **What drove working capital.** Over the four years, growth added about $92bn of working capital, while better days released about $46bn. The cycle still worsened at 28 of the 56 companies.
- **Forecast.** Holding today's days, working capital absorbs $141bn over three years across the universe. Returning each company to its own best days of the last four years would release about $346bn against that path.

![Universe](outputs/charts/ccc_universe.png)

![3D](outputs/charts/days_3d.png)

## Method

- **Cash conversion cycle.**
  - DSO = receivables / revenue x 365.
  - DIO = inventory / cost of revenue x 365.
  - DPO = payables / cost of revenue x 365.
  - CCC = DSO + DIO - DPO, using year-end balances.

  Operating working capital = receivables + inventory - payables.
- **Bridge.** Working capital = revenue x DSO/365 + cost of revenue x (DIO - DPO)/365. Each component's change from the first to the last year splits exactly into:
  - **growth:** the change in sales at the old days;
  - **days:** the change in days on the new sales.
- **Forecast (3 years).**
  - Revenue grows at the company's growth over the four years, capped at -10% to +25%.
  - Cost of revenue stays at its last share of revenue.
  - The days follow one of three scenarios:
    - **Hold:** last year's days.
    - **Best:** each component at its best of the four years (lowest DSO and DIO, highest DPO).
    - **Peer:** the median of the company's peer group.
  - Cash need = the yearly increase in working capital.

## Coverage

56 of 85 companies are analysed. The other 29, each with its reason in its own file:
- 26 banks and insurers, where receivables and payables are not an operating cycle;
- 3 companies without at least two years of the needed items: Alibaba, e& and IHC.

Companies that report no inventory (some software and services firms) get zero inventory, and their file says so.

## Files

| Path | What it is |
|---|---|
| `data/raw/balances/` | Yahoo Finance annual series per company |
| `data/raw/bajar_balances.ps1` | The script I used to download them |
| `src/model.py` | Cycle, bridge, scenarios and forecast |
| `src/build_excel.py` | One workbook per company plus `excel/WorkingCapital_Database.xlsx` |
| `src/charts.py` | Charts and `dashboard.html` (pick a company, move growth and target days, and see the three-year cash need) |
| `tests/` | Model tests, Excel parity and dashboard parity |

Each company workbook (`excel/WorkingCapital_<ticker>.xlsx`) has three sheets:

| Sheet | Contents |
|---|---|
| Statements | The reported balances (inputs) |
| Cycle | DSO, DIO, DPO, CCC and the growth-vs-days bridge (formulas, with a check that they add up) |
| Forecast | Growth, cost ratio and target days for each scenario (inputs) and the cash need (formulas) |

## Reproduce

```
pip install -r requirements.txt
python src/model.py && python src/build_excel.py && python src/charts.py
pytest -q tests/test_wc.py
python tests/parity.py        # after recalculating the workbooks (LibreOffice)
node tests/dashboard_test.js  # Playwright
```

## Verification

- **61 tests pass.** They cover:
  - the cycle identity;
  - the exact growth-vs-days bridge for every company;
  - forecast algebra;
  - zero growth at held days needs no cash;
  - the best scenario never needs more cash than holding.
- **Excel vs Python:** 338 values match, worst gap 2.9e-14, and every bridge check is TRUE.
- **Dashboard vs Python:** 504 values match exactly.

![Dashboard](outputs/dashboard_screenshot.png)

## Limitations

- **Year-end balances.** Averages would lose a year, and companies with seasonal or quarter-end-managed balances (window dressing) can look better than they are.
- **Gross vs net.** Yahoo's receivables and payables can include non-trade items, so days are indicative.
- **The best scenario is an upper bound.** It combines each component's best year, which may never have happened together.
- **Simple revenue forecast.** The growth path is a capped historical growth rate; my DCF project has company-specific forecasts.

## Sources

- Yahoo Finance annual fundamentals (fundamentals-timeseries), downloaded 2 December 2026 with `data/raw/bajar_balances.ps1`.

## Development process and use of AI

I chose the question, the scenarios and the universe. I built this with Claude (Anthropic) as a coding assistant. Claude wrote the model, the Excel workbooks, the dashboard and the tests. Yahoo Finance was blocked in Claude's environment, so I downloaded the balances with a script it prepared.

NVIDIA's historical growth (about 100% a year) would have produced an absurd forecast. That is why growth is capped at 25% and the cap is stated.
