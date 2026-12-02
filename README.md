# Revenue Growth Decomposer

Where does growth come from: price, volume, new customers or expansion?

This project splits one year of revenue growth at a real UK online retailer into its drivers, exactly and with no residual. The data is UCI Online Retail II. Revenue from December 2010 to November 2011 is compared with December 2009 to November 2010 (twelve full months each), for the whole business and for the UK and international markets.

All numbers come from `outputs/metrics.json`.

![Waterfall](outputs/charts/growth_waterfall.png)

## Key results

Revenue grew by **£174k (+1.9%)**, from £9.16m to £9.33m. The flat headline hides large movements in opposite directions.

| Driver | £ |
|---|---|
| New customers (1,585) | +1.45m |
| Churned customers (1,531) | -1.05m |
| Price (same products, retained customers) | -0.20m |
| Volume (same products, retained customers) | -1.60m |
| Mix (toward dearer items) | +0.31m |
| New products bought by retained customers | +1.53m |
| Products retained customers stopped buying | -0.54m |
| Returns | -0.06m |
| Sales with no customer ID | +0.34m |

**The growth came from new customers, and from existing customers switching to new products.**
- Customer turnover added £0.39m net (new minus churned).
- The 2,708 retained customers bought 24% fewer units of the products they already bought, at slightly lower prices (-£0.20m).
- They made up for it with the retailer's new products (+£1.53m).
- Overall, retained customers spent £0.50m less than the year before.
- Price did not drive growth: on the same items it was a small drag.

**By market.**
- **United Kingdom:** flat (-£5k). New customers just offset churn plus lower volumes.
- **International:** +14% (+£179k), driven by new customers and new products.

![By market](outputs/charts/growth_waterfall_by_market.png)

![Monthly](outputs/charts/monthly_drivers.png)

![3D](outputs/charts/products_3d.png)

## Method

- **Cleaning.** Exact duplicates, non-product codes (postage, adjustments, bank charges, fees, samples) and zero prices are removed. Returns (credit notes) are kept as their own driver.
- **Customers.**
  - New: bought in period 2 but not in period 1.
  - Churned: bought in period 1 but not in period 2.
  - Retained: bought in both periods.
- **Retained customers, product by product.** Prices are average selling prices per product (revenue / units) in each period.
  - Price = sum of (p2 - p1) x q2 over products bought in both periods.
  - Volume = (Q2 - Q1) x the average period-1 price of those products.
  - Mix = sum of p1 x q2 - average p1 x Q2.

  These three add up exactly to the change in revenue on shared products. New products and discontinued products capture the rest.
- **Returns and unidentified sales.** Returns is the change in the value of credit notes. Unidentified is the change in sales with no customer ID.
- **The steps add up exactly to the revenue change.** It is tested; the residual is below 1e-9.

## Files

| Path | What it is |
|---|---|
| `data/raw/online_retail_ii.csv.gz` | The UCI dataset |
| `data/retained_products_<market>.csv` | Product-level units and revenue of retained customers |
| `src/model.py` | The bridge for each market and for each month against the same month a year earlier |
| `src/build_excel.py` | `excel/RevenueBridge_<market>.xlsx`: product table with price-effect formulas and a bridge sheet whose price, volume, mix and product steps are formulas, checked against the total |
| `src/charts.py` | Plotly waterfalls, monthly drivers, 3D product view, and `dashboard.html` (pick a market; the effects are recomputed in the browser from the product data) |
| `tests/` | Tests, Excel parity, dashboard parity |

## Reproduce

```
pip install -r requirements.txt
python src/model.py && python src/build_excel.py && python src/charts.py
pytest -q tests/test_bridge.py
python tests/parity.py        # after recalculating the workbooks (LibreOffice)
node tests/dashboard_test.js  # Playwright
```

## Verification

- **7 tests pass.** They cover:
  - every market's bridge is exact;
  - UK plus international equals the total;
  - the retained-customer effects equal the retained revenue change;
  - a hand-built six-line example matches every driver.
- **Excel vs Python:** 21 values match, worst gap 2.5e-15, and every workbook's check cell is TRUE.
- **Dashboard vs Python:** 18 values match, worst gap 2.9e-14, and the steps add to the change in every market.

![Dashboard](outputs/dashboard_screenshot.png)

## Limitations

- **Simple price measure.** Average selling price per product mixes list-price changes with discounts and pack sizes.
- **Customers only, not orders.** New versus retained is defined by customer, not by order frequency. Expansion is therefore measured as the change in what retained customers spent, split by driver.
- **Unidentified sales.** Sales with no customer ID (about a fifth of lines) cannot be classified as new or retained, so they get their own bar.
- **Olist not used.** The brief suggests Olist. I used the UCI dataset instead: it is real transactional data with price, quantity, product and customer on every line, and it does not need a Kaggle account to download.

## Sources

- Chen, D. (2019), [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), UCI Machine Learning Repository (CC BY 4.0).

## Development process and use of AI

I chose the question, the drivers and the comparison periods. I built this with Claude (Anthropic) as a coding assistant. Claude wrote the decomposition, the Excel bridge, the charts, the dashboard and the tests.

The design goal was an exact bridge: each definition was chosen so the drivers add up to the revenue change with no "other" bar, and a hand-built example checks each one.
