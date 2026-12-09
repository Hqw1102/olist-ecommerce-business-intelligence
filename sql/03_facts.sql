-- 一单只保留最新一条评价
CREATE OR REPLACE TABLE fact_reviews AS
WITH ranked_reviews AS (
    SELECT
        review_id,
        order_id,
        review_score,
        review_comment_title,
        review_comment_message,
        review_creation_date,
        review_answer_timestamp,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY
                review_answer_timestamp DESC NULLS LAST,
                review_creation_date DESC NULLS LAST,
                review_id DESC
        ) AS review_rank
    FROM stg_reviews
)
SELECT
    review_id,
    order_id,
    review_score,
    review_comment_title,
    review_comment_message,
    review_creation_date,
    review_answer_timestamp,
    CASE WHEN review_score <= 2 THEN 1 ELSE 0 END AS is_low_score
FROM ranked_reviews
WHERE review_rank = 1;

-- 订单商品事实表：一行是一个订单商品
CREATE OR REPLACE TABLE fact_order_items AS
SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    o.customer_id,
    c.customer_unique_id,
    p.product_category,
    c.customer_state,
    s.seller_state,
    o.order_status,
    CAST(o.order_purchase_timestamp AS DATE) AS purchase_date,
    CAST(DATE_TRUNC('month', o.order_purchase_timestamp) AS DATE) AS order_month,
    o.order_purchase_timestamp,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    i.price AS item_gmv,
    i.freight_value,
    i.price + i.freight_value AS item_total,
    DATE_DIFF(
        'day',
        o.order_purchase_timestamp,
        o.order_delivered_customer_date
    ) AS delivery_days,
    CASE
        WHEN o.order_status = 'delivered' THEN 1
        ELSE 0
    END AS is_delivered,
    CASE
        WHEN o.order_status = 'delivered'
            AND o.order_delivered_customer_date IS NOT NULL
            AND CAST(o.order_delivered_customer_date AS DATE)
                > CAST(o.order_estimated_delivery_date AS DATE)
        THEN 1
        ELSE 0
    END AS is_late
FROM stg_order_items AS i
INNER JOIN stg_orders AS o
    ON i.order_id = o.order_id
LEFT JOIN dim_customers AS c
    ON o.customer_id = c.customer_id
LEFT JOIN dim_products AS p
    ON i.product_id = p.product_id
LEFT JOIN dim_sellers AS s
    ON i.seller_id = s.seller_id;

-- 先把商品和支付汇总到订单粒度，避免多表直接 JOIN 放大金额
CREATE OR REPLACE TABLE fact_orders AS
WITH item_summary AS (
    SELECT
        order_id,
        COUNT(*) AS item_lines,
        COUNT(DISTINCT product_id) AS sku_count,
        COUNT(DISTINCT seller_id) AS seller_count,
        SUM(price) AS gmv,
        SUM(freight_value) AS freight_total,
        SUM(price + freight_value) AS order_total
    FROM stg_order_items
    GROUP BY order_id
),
payment_summary AS (
    SELECT
        order_id,
        COUNT(*) AS payment_record_count,
        SUM(payment_value) AS payment_total,
        STRING_AGG(DISTINCT payment_type, ', ') AS payment_types
    FROM stg_payments
    GROUP BY order_id
),
order_base AS (
    SELECT
        o.*,
        c.customer_unique_id,
        c.customer_city,
        c.customer_state
    FROM stg_orders AS o
    LEFT JOIN dim_customers AS c
        ON o.customer_id = c.customer_id
)
SELECT
    o.order_id,
    o.customer_id,
    o.customer_unique_id,
    o.customer_city,
    o.customer_state,
    o.order_status,
    CAST(o.order_purchase_timestamp AS DATE) AS purchase_date,
    CAST(DATE_TRUNC('month', o.order_purchase_timestamp) AS DATE) AS order_month,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,

    COALESCE(i.item_lines, 0) AS item_lines,
    COALESCE(i.sku_count, 0) AS sku_count,
    COALESCE(i.seller_count, 0) AS seller_count,
    COALESCE(i.gmv, 0) AS gmv,
    COALESCE(i.freight_total, 0) AS freight_total,
    COALESCE(i.order_total, 0) AS order_total,

    COALESCE(p.payment_record_count, 0) AS payment_record_count,
    COALESCE(p.payment_total, 0) AS payment_total,
    p.payment_types,

    r.review_id,
    r.review_score,
    r.review_comment_title,
    r.review_comment_message,
    r.is_low_score,

    CASE
        WHEN i.order_id IS NOT NULL THEN 1
        ELSE 0
    END AS has_items,

    CASE
        WHEN o.order_status = 'delivered' THEN 1
        ELSE 0
    END AS is_delivered,

    DATE_DIFF(
        'day',
        o.order_purchase_timestamp,
        o.order_delivered_customer_date
    ) AS delivery_days,

    DATE_DIFF(
        'day',
        o.order_purchase_timestamp,
        o.order_estimated_delivery_date
    ) AS estimated_delivery_days,

    DATE_DIFF(
        'day',
        o.order_estimated_delivery_date,
        o.order_delivered_customer_date
    ) AS delivery_vs_estimate_days,

    CASE
        WHEN o.order_status = 'delivered'
            AND o.order_delivered_customer_date IS NOT NULL
            AND CAST(o.order_delivered_customer_date AS DATE)
                > CAST(o.order_estimated_delivery_date AS DATE)
        THEN 1
        ELSE 0
    END AS is_late,

    COALESCE(i.order_total, 0) - COALESCE(p.payment_total, 0)
        AS payment_difference
FROM order_base AS o
LEFT JOIN item_summary AS i
    ON o.order_id = i.order_id
LEFT JOIN payment_summary AS p
    ON o.order_id = p.order_id
LEFT JOIN fact_reviews AS r
    ON o.order_id = r.order_id;