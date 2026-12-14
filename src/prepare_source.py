"""Join the public sample database tables into one order-level analysis CSV."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "sourced"
OUTPUT = ROOT / "data" / "interim" / "food_delivery_orders.csv"

def main() -> None:
    orders = pd.read_csv(SOURCE / "orders.csv").rename(columns={"id": "order_id"})
    deliveries = pd.read_csv(SOURCE / "deliveries.csv")
    reviews = pd.read_csv(SOURCE / "reviews.csv")
    restaurants = pd.read_csv(SOURCE / "restaurants.csv")
    tickets = pd.read_csv(SOURCE / "support_tickets.csv")
    addresses = pd.read_csv(SOURCE / "addresses.csv")
    cities = pd.read_csv(SOURCE / "cities.csv")
    cuisines = pd.read_csv(SOURCE / "restaurant_cuisines.csv").merge(
        pd.read_csv(SOURCE / "cuisine_types.csv"), left_on="cuisine_type_id", right_on="id", suffixes=("", "_type")
    ).groupby("restaurant_id", as_index=False)["name"].agg(lambda values: ", ".join(sorted(set(values))))
    cuisines = cuisines.rename(columns={"name": "cuisine"})
    data = orders.merge(deliveries[["order_id", "picked_up_at", "delivered_at", "status"]], on="order_id", how="left", suffixes=("_order", "_delivery"))
    data = data.merge(reviews[["order_id", "rating"]], on="order_id", how="left")
    data = data.merge(tickets[["order_id", "subject"]], on="order_id", how="left")
    data = data.merge(restaurants[["id", "name"]].rename(columns={"id": "restaurant_row_id", "name": "restaurant_name"}), left_on="restaurant_id", right_on="restaurant_row_id", how="left").drop(columns="restaurant_row_id")
    data = data.merge(cuisines, on="restaurant_id", how="left")
    data = data.merge(addresses[["id", "city_id"]].rename(columns={"id": "address_row_id"}), left_on="address_id", right_on="address_row_id", how="left").drop(columns="address_row_id")
    data = data.merge(cities[["id", "name"]].rename(columns={"id": "city_row_id", "name": "city_name"}), left_on="city_id", right_on="city_row_id", how="left").drop(columns=["city_row_id", "city_id"])
    data["delivery_time_min"] = (
        pd.to_datetime(data["delivered_at"], errors="coerce") - pd.to_datetime(data["picked_up_at"], errors="coerce")
    ).dt.total_seconds() / 60
    out = pd.DataFrame({
        "order_id": data["order_id"].astype("string"),
        "restaurant": data["restaurant_name"],
        "order_date": pd.to_datetime(data["created_at"], errors="coerce").dt.strftime("%Y-%m-%d"),
        "delivery_time_min": data["delivery_time_min"],
        "rating": data["rating"],
        "city": data["city_name"],
        "cuisine": data["cuisine"],
        "support_issue": data["subject"],
    })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUTPUT, index=False)
    print(f"Joined {len(out)} source orders into {OUTPUT}")

if __name__ == "__main__":
    main()
