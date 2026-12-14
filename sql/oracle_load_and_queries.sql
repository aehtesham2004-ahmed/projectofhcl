-- Load clean_orders.csv columns into STG_FOOD_ORDERS using SQL Developer import.
-- Keep rows with duration_valid = True and exclude duration_extreme = True before import.
-- Ensure order_date is loaded as text matching YYYY-MM-DD.
MERGE INTO dim_restaurant d USING (
  SELECT DISTINCT TRIM(restaurant) restaurant, MAX(cuisine) cuisine
  FROM stg_food_orders GROUP BY TRIM(restaurant)
) s ON (d.restaurant_name = s.restaurant)
WHEN NOT MATCHED THEN INSERT (restaurant_name,cuisine) VALUES (s.restaurant,s.cuisine);

MERGE INTO dim_city d USING (SELECT DISTINCT TRIM(city) city FROM stg_food_orders WHERE city IS NOT NULL) s
ON (d.city_name=s.city) WHEN NOT MATCHED THEN INSERT (city_name) VALUES (s.city);
MERGE INTO dim_support_issue d USING (
 SELECT DISTINCT NVL(NULLIF(TRIM(support_issue),''),'No ticket') issue FROM stg_food_orders
) s ON (d.issue_name=s.issue)
WHEN NOT MATCHED THEN INSERT (issue_name) VALUES (s.issue);
MERGE INTO dim_date d USING (
 SELECT DISTINCT TO_DATE(order_date,'YYYY-MM-DD') dt FROM stg_food_orders
 WHERE REGEXP_LIKE(order_date,'^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
) s ON (d.calendar_date=s.dt)
WHEN NOT MATCHED THEN INSERT (date_key,calendar_date,year_no,quarter_no,month_no,month_name)
VALUES (TO_NUMBER(TO_CHAR(s.dt,'YYYYMMDD')),s.dt,EXTRACT(YEAR FROM s.dt),TO_NUMBER(TO_CHAR(s.dt,'Q')),
        EXTRACT(MONTH FROM s.dt),TO_CHAR(s.dt,'Month','NLS_DATE_LANGUAGE=English'));

INSERT INTO fact_delivery_order(order_id,restaurant_key,date_key,city_key,support_issue_key,delivery_time_min,rating,is_long_delivery)
SELECT s.order_id,r.restaurant_key,dt.date_key,c.city_key,si.support_issue_key,s.delivery_time_min,
       CASE WHEN s.rating BETWEEN 1 AND 5 THEN s.rating END,
       CASE WHEN s.delivery_time_min > 60 THEN 1 ELSE 0 END
FROM stg_food_orders s
JOIN dim_restaurant r ON r.restaurant_name=TRIM(s.restaurant)
LEFT JOIN dim_date dt ON dt.calendar_date=TO_DATE(s.order_date,'YYYY-MM-DD')
LEFT JOIN dim_city c ON c.city_name=TRIM(s.city)
JOIN dim_support_issue si ON si.issue_name=NVL(NULLIF(TRIM(s.support_issue),''),'No ticket')
WHERE s.delivery_time_min > 0 AND s.delivery_time_min <= 180
  AND NOT EXISTS (SELECT 1 FROM fact_delivery_order f WHERE f.order_id=s.order_id);
COMMIT;

CREATE OR REPLACE VIEW vw_restaurant_performance AS
SELECT r.restaurant_name, COUNT(*) order_count, ROUND(AVG(f.delivery_time_min),2) avg_delivery_time_min,
       COUNT(f.rating) rating_count, ROUND(AVG(f.rating),2) avg_rating,
       SUM(f.is_long_delivery) long_delivery_count
FROM fact_delivery_order f JOIN dim_restaurant r USING (restaurant_key)
GROUP BY r.restaurant_name;

-- Average delivery time and rating per restaurant.
SELECT * FROM vw_restaurant_performance ORDER BY avg_rating DESC NULLS LAST, rating_count DESC, restaurant_name;

-- Top 10 among restaurants with at least one review; show count because coverage is sparse.
SELECT restaurant_name, order_count, rating_count, avg_rating, avg_delivery_time_min
FROM (SELECT v.*, ROW_NUMBER() OVER(ORDER BY avg_rating DESC, rating_count DESC, restaurant_name) rn
      FROM vw_restaurant_performance v WHERE rating_count >= 1 AND avg_rating IS NOT NULL)
WHERE rn <= 10 ORDER BY rn;

-- Support ticket issue frequency and mean valid delivery time; subjects are not verified delay causes.
SELECT si.issue_name, COUNT(*) order_count, ROUND(AVG(f.delivery_time_min),2) avg_delivery_time_min
FROM fact_delivery_order f JOIN dim_support_issue si USING (support_issue_key)
GROUP BY si.issue_name ORDER BY order_count DESC, si.issue_name;

-- Explicit validation checks.
SELECT COUNT(*) duplicate_order_ids FROM (SELECT order_id FROM fact_delivery_order GROUP BY order_id HAVING COUNT(*)>1);
SELECT COUNT(*) invalid_ratings FROM fact_delivery_order WHERE rating IS NOT NULL AND rating NOT BETWEEN 1 AND 5;
SELECT COUNT(*) invalid_durations FROM fact_delivery_order WHERE delivery_time_min <= 0 OR delivery_time_min > 180;
