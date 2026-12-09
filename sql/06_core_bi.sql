-- 日期维度：覆盖数据前后，便于 Power BI 时间筛选
CREATE OR REPLACE TABLE dim_date AS
WITH date_series AS (
    SELECT CAST(date_day AS DATE) AS date_day
    FROM generate_series(
        DATE '2016-01-01',
        DATE '2019-12-31',
        INTERVAL '1 day'
    ) AS t(date_day)
)
SELECT
    CAST(STRFTIME(date_day, '%Y%m%d') AS INTEGER) AS date_key,
    date_day,
    EXTRACT(year FROM date_day) AS year_number,
    EXTRACT(quarter FROM date_day) AS quarter_number,
    EXTRACT(month FROM date_day) AS month_number,
    STRFTIME(date_day, '%Y-%m') AS year_month,
    STRFTIME(date_day, '%Y-Q') ||
        CAST(EXTRACT(quarter FROM date_day) AS VARCHAR)
        AS year_quarter,
    STRFTIME(date_day, '%B') AS month_name,
    EXTRACT(day FROM date_day) AS day_of_month,
    EXTRACT(dow FROM date_day) AS day_of_week_number,
    STRFTIME(date_day, '%A') AS day_name,
    CASE
        WHEN EXTRACT(dow FROM date_day) IN (0, 6) THEN 1
        ELSE 0
    END AS is_weekend,
    CAST(DATE_TRUNC('week', date_day) AS DATE) AS week_start,
    CAST(DATE_TRUNC('month', date_day) AS DATE) AS month_start
FROM date_series;

-- 邮编位置维度：同一邮编聚合为一个中心点
CREATE OR REPLACE TABLE dim_geolocation AS
WITH zip_centers AS (
    SELECT
        CAST(zip_code AS BIGINT) AS zip_code,
        ROUND(AVG(latitude), 6) AS average_latitude,
        ROUND(AVG(longitude), 6) AS average_longitude,
        COUNT(*) AS source_location_rows
    FROM stg_geolocation
    WHERE zip_code IS NOT NULL
    GROUP BY CAST(zip_code AS BIGINT)
),
ranked_city AS (
    SELECT
        CAST(zip_code AS BIGINT) AS zip_code,
        city,
        state,
        COUNT(*) AS city_row_count,
        ROW_NUMBER() OVER (
            PARTITION BY CAST(zip_code AS BIGINT)
            ORDER BY COUNT(*) DESC, city, state
        ) AS city_rank
    FROM stg_geolocation
    WHERE zip_code IS NOT NULL
    GROUP BY CAST(zip_code AS BIGINT), city, state
)
SELECT
    z.zip_code,
    z.average_latitude,
    z.average_longitude,
    c.city,
    c.state,
    z.source_location_rows
FROM zip_centers AS z
LEFT JOIN ranked_city AS c
    ON z.zip_code = c.zip_code
   AND c.city_rank = 1;

-- 支付方式维度
CREATE OR REPLACE TABLE dim_payment_type AS
WITH payment_types AS (
    SELECT DISTINCT payment_type
    FROM stg_payments
    WHERE payment_type IS NOT NULL
)
SELECT
    ROW_NUMBER() OVER (ORDER BY payment_type) AS payment_type_key,
    payment_type,
    CASE payment_type
        WHEN 'credit_card' THEN '信用卡'
        WHEN 'boleto' THEN 'Boleto 票据'
        WHEN 'voucher' THEN '代金券'
        WHEN 'debit_card' THEN '借记卡'
        WHEN 'not_defined' THEN '未定义'
        ELSE payment_type
    END AS payment_type_label
FROM payment_types;

-- 支付事实表：一行一条支付记录
CREATE OR REPLACE TABLE fact_payments AS
SELECT
    p.payment_type_key,
    p.payment_type AS payment_type_code,
    p.payment_type_label,
    s.order_id,
    s.payment_sequential,
    s.payment_installments,
    s.payment_value,
    o.customer_id,
    c.customer_unique_id,
    o.order_status,
    CAST(o.order_purchase_timestamp AS DATE) AS purchase_date,
    CAST(DATE_TRUNC('month', o.order_purchase_timestamp) AS DATE)
        AS order_month,
    CASE
        WHEN o.order_status = 'delivered' THEN 1
        ELSE 0
    END AS is_delivered
FROM stg_payments AS s
LEFT JOIN stg_orders AS o
    ON s.order_id = o.order_id
LEFT JOIN dim_customers AS c
    ON o.customer_id = c.customer_id
LEFT JOIN dim_payment_type AS p
    ON s.payment_type = p.payment_type;