# Dataset source and provenance

- **Dataset:** Food Delivery Sample Database, version 2, 1K CSV bundle.
- **Publisher:** Database Sample / Zontroy Yazılım A.Ş.
- **Landing page:** https://databasesample.com/datasets/food-delivery-sample-database
- **License:** CC0 1.0 Public Domain, as identified on the dataset page.
- **Retrieved:** 7 December 2026.
- **Source bundle:** `data/raw/public_dataset.zip`; extracted source tables are preserved in `data/raw/sourced/`.
- **Tables used:** `orders.csv`, `deliveries.csv`, `reviews.csv`, `restaurants.csv`, `restaurant_cuisines.csv`, `cuisine_types.csv`, `addresses.csv`, `cities.csv`, `support_tickets.csv`.
- **Join path:** orders → deliveries, reviews, support tickets, restaurants; orders.address_id → addresses.city_id → cities; restaurants → restaurant_cuisines → cuisine_types.
- **Measure:** delivery duration is `delivered_at - picked_up_at` in minutes. The source describes this as the courier pickup-to-delivered interval.
- **Rating:** `reviews.rating` is the customer rating of the restaurant. Ratings are sparse: 100 of 400 order rows have a linked restaurant review.
- **Support issue:** `support_tickets.subject` is joined by order ID. It records the subject selected for a ticket; it is not a verified cause of the delivery duration.

The publisher describes the dataset as generated. The values are plausible sample records and must not be presented as observations from an actual food delivery business. The dataset page describes 400 orders and 400 deliveries in the 1K bundle. The zipped full bundle also contains other relational tables not used in this project.
