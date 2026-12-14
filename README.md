# Project 19 — Food Delivery Analysis

## Data source and limitations
The included CSV tables come from the [Food Delivery Sample Database](https://databasesample.com/datasets/food-delivery-sample-database), version 2, licensed CC0 1.0. The database describes a generated sample marketplace, not actual company operations. The source page reports 400 orders, 400 deliveries, 100 restaurant reviews, and 10 support tickets in this bundle. Results should be described as findings from a public sample dataset, not claims about a real company.

The project calculates pickup-to-delivered duration from linked timestamps and uses customer restaurant reviews for restaurant ratings. A ticket subject is a customer-reported support issue; it cannot prove the root cause of a delay. Rating data is sparse, so restaurant review counts are shown with averages.

## Run
Requires Python 3.10+ and pandas. From this folder:

```bash
python -m pip install -r requirements.txt
python src/prepare_source.py
python src/analyze.py --input data/interim/food_delivery_orders.csv --output outputs
```

Outputs include cleaned orders, average delivery time and rating by restaurant, a top ten of restaurants with available reviews, support issue counts, and a data quality report. Durations over 180 minutes are flagged as extreme; missing ratings stay null.

## KPI definitions
- **Average delivery time:** mean pickup-to-delivered duration in minutes, valid values from 0 to 180.
- **Average restaurant rating:** mean of linked customer reviews rated 1–5. Show rating count; do not impute.
- **Top 10 restaurants:** average review rating among restaurants with at least one review, then rating count and restaurant name as tie breakers. Coverage is sparse; use the count to interpret the rank.
- **Long delivery:** over 60 minutes. This sample may have no orders over the threshold.
- **Support issue:** linked support ticket subject. It is a reported issue, not a verified delay cause.

## Files
- `data/raw/sourced/` — downloaded source tables, retained unchanged.
- `data/interim/food_delivery_orders.csv` — joined order-level input created by `src/prepare_source.py`.
- `src/analyze.py` — validation, KPI aggregation, outputs and quality report.
- `notebooks/food_delivery_analysis.ipynb` — analysis walkthrough.
- `sql/` — Oracle schema and queries.
- `powerbi/POWER_BI_GUIDE.md` — Power BI model, measures, pages and acceptance checks.
- `docs/` — problem statement, data dictionary and demo insights.
- `outputs/` — generated analysis results.

## Oracle and Power BI
Import the cleaned order-level file into Oracle staging, then use the provided DDL and queries. In Power BI Desktop, import the clean orders and summary outputs and follow the build guide. The `.pbix` file must be saved from Power BI Desktop.

## Submission report
The generated report is available at `outputs/Food_Delivery_Analysis_Submission.pdf` and `outputs/Food_Delivery_Analysis_Submission.html`. It includes the project findings, charts, data-quality notes, Power BI design, and source-code appendices. The HTML report can be regenerated with:

```bash
python src/make_submission_report.py --github-url https://github.com/aehtesham2004-ahmed/projectofhcl
```

The PDF is a static report; use the included PBIP project in Power BI Desktop for interactive exploration. Temporary browser profiles used to render the PDF are excluded from version control.

## Submission checklist
1. Confirm a public sample database is acceptable for your assignment; this source is CC0 and generated.
2. Add your name/course details and cite the source in any report.
3. Run the two commands above and review the generated quality report.
4. Create and save a `.pbix` in Power BI Desktop if the portal requires it.
