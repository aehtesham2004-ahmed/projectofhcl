"""Clean and summarize food delivery orders. Demo data is explicitly synthetic."""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

EXPECTED = ["order_id", "restaurant", "order_date", "delivery_time_min", "rating", "city", "cuisine", "support_issue"]

def analyze(input_path: Path, output_dir: Path) -> dict[str, pd.DataFrame]:
    output_dir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(input_path, dtype={"order_id": "string", "restaurant": "string"})
    missing_cols = {"order_id", "restaurant", "delivery_time_min"} - set(raw.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing_cols))}")
    for col in EXPECTED:
        if col not in raw:
            raw[col] = pd.NA
    raw["order_id"] = raw["order_id"].astype("string").str.strip()
    raw["restaurant"] = raw["restaurant"].astype("string").str.strip()
    raw["order_date"] = pd.to_datetime(raw["order_date"], errors="coerce").dt.date
    raw["delivery_time_min"] = pd.to_numeric(raw["delivery_time_min"], errors="coerce")
    raw["rating"] = pd.to_numeric(raw["rating"], errors="coerce")
    missing_rating_count = int(raw["rating"].isna().sum())
    raw["rating_out_of_range"] = raw["rating"].notna() & ~raw["rating"].between(1, 5)
    raw.loc[raw["rating_out_of_range"], "rating"] = pd.NA
    duplicate_id_rows = int(raw["order_id"].duplicated(keep="first").sum())
    duplicate_exact_rows = int(raw.duplicated().sum())
    raw = raw.drop_duplicates(keep="first").drop_duplicates(subset=["order_id"], keep="first")
    required_missing = raw["order_id"].isna() | raw["order_id"].eq("") | raw["restaurant"].isna() | raw["restaurant"].eq("")
    required_missing_count = int(required_missing.sum())
    raw = raw.loc[~required_missing].copy()
    raw["duration_invalid"] = raw["delivery_time_min"].isna() | (raw["delivery_time_min"] <= 0)
    raw["duration_extreme"] = raw["delivery_time_min"] > 180
    raw["duration_valid"] = ~raw["duration_invalid"] & ~raw["duration_extreme"]
    raw["is_long_delivery"] = raw["duration_valid"] & (raw["delivery_time_min"] > 60)
    valid = raw.loc[raw["duration_valid"]].copy()
    valid["support_issue"] = valid["support_issue"].fillna("").astype("string").str.strip().replace("", "No ticket")
    restaurant = valid.groupby("restaurant", dropna=False).agg(
        order_count=("order_id", "nunique"), avg_delivery_time_min=("delivery_time_min", "mean"),
        rating_count=("rating", "count"), avg_rating=("rating", "mean"),
        long_delivery_count=("is_long_delivery", "sum")
    ).reset_index()
    restaurant["avg_delivery_time_min"] = restaurant["avg_delivery_time_min"].round(2)
    restaurant["avg_rating"] = restaurant["avg_rating"].round(2)
    restaurant["rating_rank"] = restaurant["avg_rating"].rank(method="min", ascending=False).astype("Int64")
    top10 = restaurant.loc[restaurant["rating_count"] > 0].sort_values(
        ["avg_rating", "rating_count", "restaurant"], ascending=[False, False, True]
    ).head(10).copy()
    delay = valid.groupby("support_issue", dropna=False).agg(order_count=("order_id", "nunique"), avg_delivery_time_min=("delivery_time_min", "mean")).reset_index()
    delay["avg_delivery_time_min"] = delay["avg_delivery_time_min"].round(2)
    raw.to_csv(output_dir / "clean_orders.csv", index=False)
    restaurant.sort_values("restaurant").to_csv(output_dir / "restaurant_summary.csv", index=False)
    top10.to_csv(output_dir / "top_10_restaurants.csv", index=False)
    delay.sort_values("order_count", ascending=False).to_csv(output_dir / "support_issues.csv", index=False)
    report = [
        "FOOD DELIVERY DATA QUALITY REPORT", f"Input: {input_path.name}", "Data provenance: generated CC0 Food Delivery Sample Database; not company operational data.",
        f"Input rows: {len(pd.read_csv(input_path))}", f"Exact duplicate rows detected: {duplicate_exact_rows}",
        f"Repeated order IDs removed after first occurrence: {duplicate_id_rows}", f"Rows missing required ID/restaurant removed: {required_missing_count}",
        f"Rows retained after deduplication and required-field checks: {len(raw)}", f"Source-missing ratings retained (not imputed): {missing_rating_count}",
        f"Out-of-range ratings converted to null: {int(raw['rating_out_of_range'].sum())}", f"Invalid/nonpositive duration rows: {int(raw['duration_invalid'].sum())}",
        f"Extreme duration rows (>180 min), excluded from KPI: {int(raw['duration_extreme'].sum())}",
        f"Valid duration rows used in KPIs: {len(valid)}", f"Long deliveries (>60 min): {int(valid['is_long_delivery'].sum())}",
        f"Overall average valid delivery time (min): {valid['delivery_time_min'].mean():.2f}" if len(valid) else "Overall average valid delivery time (min): N/A",
        f"Overall average rating (valid ratings): {valid['rating'].mean():.2f}" if valid['rating'].notna().any() else "Overall average rating (valid ratings): N/A",
        "Top 10 eligibility: at least 1 valid review rating; rating counts are shown because sample sizes are sparse. Ties use rating count then restaurant name.",
        f"Orders with linked support ticket: {int(valid['support_issue'].ne('No ticket').sum())}; ticket subjects are customer-reported issues, not verified delay causes.",
    ]
    (output_dir / "data_quality_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return {"clean": raw, "restaurants": restaurant, "top10": top10, "delays": delay}

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    result = analyze(args.input, args.output)
    print(f"Processed {len(result['clean'])} retained orders; wrote outputs to {args.output}")

if __name__ == "__main__":
    main()
