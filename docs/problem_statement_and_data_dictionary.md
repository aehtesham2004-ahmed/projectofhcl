# Problem statement and data dictionary

## Problem statement
Food delivery operations need a consistent view of restaurant-level speed and customer ratings. This project validates order records, measures pickup-to-delivered duration and customer review ratings by restaurant, ranks restaurants with available reviews, and summarizes linked support ticket subjects. Ticket subjects are not verified causes of delivery duration. The source is a generated CC0 sample database, not company operating data.

## Questions
1. What are the average valid delivery time and rating by restaurant?
2. Which ten restaurants have the highest average review rating, and how many reviews support each average?
3. Which support issue subjects are linked to orders?
4. How many rows were missing ratings, duplicated, invalid, or unusually long?

## Data dictionary

| Field | Type | Meaning / rule |
|---|---|---|
| order_id | string | Unique order key; repeated IDs are duplicates and only first retained |
| restaurant | string | Restaurant display name; required |
| order_date | date | Calendar date, ISO `YYYY-MM-DD` |
| delivery_time_min | decimal | End-to-end delivery duration in minutes; 0–180 accepted for KPI |
| rating | decimal | Customer rating, 1–5; missing retained as null |
| city | string | Delivery city; optional |
| cuisine | string | Restaurant cuisine label; optional |
| support_issue | string | Subject of linked support ticket; not a verified delay cause |

## Quality rules
Required order ID and restaurant. Exact duplicate rows are dropped; repeated order IDs keep the first occurrence and are reported. Negative, zero, nonnumeric and over-180 durations are invalid for KPI calculation. Missing ratings remain missing. Out-of-range ratings are nullified and reported. A duration above 60 minutes is a long delivery; above 180 minutes is extreme and excluded from KPI summaries.

## ER / star schema
```mermaid
erDiagram
  DIM_RESTAURANT ||--o{ FACT_DELIVERY_ORDER : receives
  DIM_DATE ||--o{ FACT_DELIVERY_ORDER : dates
  DIM_CITY ||--o{ FACT_DELIVERY_ORDER : serves
  DIM_SUPPORT_ISSUE ||--o{ FACT_DELIVERY_ORDER : records
  DIM_RESTAURANT { NUMBER restaurant_key PK VARCHAR2 restaurant_name }
  DIM_DATE { NUMBER date_key PK DATE calendar_date }
  DIM_CITY { NUMBER city_key PK VARCHAR2 city_name }
  DIM_SUPPORT_ISSUE { NUMBER support_issue_key PK VARCHAR2 issue_name }
  FACT_DELIVERY_ORDER { VARCHAR2 order_id PK NUMBER restaurant_key FK NUMBER date_key FK NUMBER city_key FK NUMBER support_issue_key FK NUMBER delivery_time_min NUMBER rating }
```

## Interpretation limits
Demo data is synthetic. Real-data conclusions depend on source coverage, rating collection, and the platform's delivery-time definition. Ratings with small sample sizes are unstable; hence the top-10 minimum sample rule.
