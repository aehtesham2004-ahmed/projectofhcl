# Power BI dashboard build guide

## Import and model
In Power BI Desktop, import `outputs/clean_orders.csv`. Filter `duration_valid = TRUE` and `duration_extreme = FALSE` for KPI visuals. Set order_date to Date; rating and delivery_time_min to Decimal Number. Use a single fact table for the demo. For a fuller star model, use the keys and dimensions in `sql/oracle_schema.sql`. Configure one-to-many dimension-to-fact relationships and single-direction filtering.

The included PBIP semantic model currently points to CSV files using absolute paths from the authoring workspace. After cloning or moving the project, update the `File.Contents` paths in `FoodDeliveryAnalysis.SemanticModel/definition/tables/Orders.tmdl` and `TopRestaurants.tmdl` to the local `outputs` folder, then refresh the model in Power BI Desktop. The PBIP project is included; a `.pbix` file has not been saved.

## DAX measures
```DAX
Valid Orders = DISTINCTCOUNT(clean_orders[order_id])
Average Delivery (min) = AVERAGE(clean_orders[delivery_time_min])
Rated Orders = CALCULATE([Valid Orders], NOT ISBLANK(clean_orders[rating]))
Average Rating = AVERAGE(clean_orders[rating])
Long Deliveries = CALCULATE([Valid Orders], clean_orders[is_long_delivery] = TRUE())
Long Delivery Rate = DIVIDE([Long Deliveries], [Valid Orders])
```
The pipeline's clean file contains retained rows plus flags. Build KPI measures with a page or visual filter `duration_valid = TRUE` and `duration_extreme = FALSE`. Ratings are intentionally blank when not supplied.

## Pages and interactions
1. **Overview:** cards for valid orders, average delivery minutes, average rating, long-delivery rate; line chart by date; bar chart of support issue counts.
2. **Restaurant ranking:** horizontal bar chart by average review rating; show review count and average delivery time in tooltips. Add a Top N 10 filter with rating descending; use prepared `top_10_restaurants.csv` for deterministic ranking. Rating coverage is sparse in this sample.
3. **Support issues:** count linked support ticket subjects and compare their order delivery durations. Label these as reported issues, not verified delay causes.
4. **Data quality:** cards/tables from the data quality report: missing ratings, duplicate IDs, invalid durations, extreme durations.

Add slicers for order date, city, cuisine and restaurant. Enable cross-filtering; add drill-through from ranking to a restaurant detail page with daily volume, average time, average rating and review count. Include units, data source/provenance note, last refresh date and sparse-rating limitation on the report canvas.

## Acceptance checks
- Match `restaurant_summary.csv` averages at two decimal places with identical valid-row filters.
- Match `top_10_restaurants.csv` ordering and display at most ten eligible restaurants.
- Match `support_issues.csv` counts; distinguish no ticket from no reported issue.
- Missing ratings remain blank; no rating is fabricated.
