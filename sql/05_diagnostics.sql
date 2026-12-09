-- 品类经营表现
CREATE OR REPLACE TABLE mart_category_performance AS
WITH category_summary AS (
    SELECT
        product_category,
        COUNT(DISTINCT order_id) AS delivered_orders,
        COUNT(*) AS item_lines,
        COUNT(DISTINCT seller_id) AS seller_count,
        SUM(item_gmv) AS delivered_gmv,
        SUM(freight_value) AS freight_revenue
    FROM fact_order_items
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY product_category
)
SELECT
    product_category,
    delivered_orders,
    item_lines,
    seller_count,
    ROUND(delivered_gmv, 2) AS delivered_gmv,
    ROUND(freight_revenue, 2) AS freight_revenue,
    ROUND(delivered_gmv / NULLIF(delivered_orders, 0), 2)
        AS gmv_per_order,
    ROUND(
        delivered_gmv / NULLIF(SUM(delivered_gmv) OVER (), 0),
        4
    ) AS gmv_share,
    DENSE_RANK() OVER (ORDER BY delivered_gmv DESC) AS gmv_rank
FROM category_summary;

-- 州级经营与配送表现
CREATE OR REPLACE TABLE mart_state_performance AS
SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    COUNT(DISTINCT customer_unique_id) AS delivered_customers,
    ROUND(SUM(gmv), 2) AS delivered_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value,
    ROUND(
        AVG(delivery_days) FILTER (
            WHERE order_delivered_customer_date IS NOT NULL
        ),
        2
    ) AS average_delivery_days,
    ROUND(
        SUM(is_late) FILTER (
            WHERE order_delivered_customer_date IS NOT NULL
        )::DOUBLE
        /
        NULLIF(
            COUNT(*) FILTER (
                WHERE order_delivered_customer_date IS NOT NULL
            ),
            0
        ),
        4
    ) AS late_delivery_rate,
    ROUND(
        AVG(review_score) FILTER (WHERE review_score IS NOT NULL),
        2
    ) AS average_review_score,
    ROUND(
        SUM(is_low_score) FILTER (
            WHERE review_score IS NOT NULL
        )::DOUBLE
        /
        NULLIF(
            COUNT(*) FILTER (WHERE review_score IS NOT NULL),
            0
        ),
        4
    ) AS low_review_rate
FROM fact_orders
WHERE is_delivered = 1
  AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
GROUP BY customer_state;

-- 卖家表现
CREATE OR REPLACE TABLE mart_seller_performance AS
WITH seller_summary AS (
    SELECT
        seller_id,
        seller_state,
        COUNT(DISTINCT order_id) AS delivered_orders,
        COUNT(DISTINCT product_id) AS product_count,
        COUNT(*) AS item_lines,
        SUM(item_gmv) AS delivered_gmv,
        SUM(freight_value) AS freight_revenue,
        AVG(item_gmv) AS average_item_price
    FROM fact_order_items
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY seller_id, seller_state
)
SELECT
    *,
    ROUND(delivered_gmv / NULLIF(delivered_orders, 0), 2)
        AS gmv_per_order,
    ROUND(
        delivered_gmv / NULLIF(SUM(delivered_gmv) OVER (), 0),
        4
    ) AS gmv_share,
    DENSE_RANK() OVER (ORDER BY delivered_gmv DESC) AS gmv_rank
FROM seller_summary;

-- 延迟送达对评价的影响
CREATE OR REPLACE TABLE mart_delivery_sla_impact AS
WITH bucketed AS (
    SELECT
        review_score,
        is_low_score,
        CASE
            WHEN delivery_vs_estimate_days <= 0
                THEN '0 On time or early'
            WHEN delivery_vs_estimate_days <= 3
                THEN '1 Late 1-3 days'
            WHEN delivery_vs_estimate_days <= 7
                THEN '2 Late 4-7 days'
            ELSE '3 Late 8+ days'
        END AS delivery_status,
        CASE
            WHEN delivery_vs_estimate_days <= 0 THEN 0
            WHEN delivery_vs_estimate_days <= 3 THEN 1
            WHEN delivery_vs_estimate_days <= 7 THEN 2
            ELSE 3
        END AS sort_order
    FROM fact_orders
    WHERE is_delivered = 1
      AND order_delivered_customer_date IS NOT NULL
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
)
SELECT
    delivery_status,
    sort_order,
    COUNT(*) AS delivered_orders,
    ROUND(
        COUNT(*)::DOUBLE / SUM(COUNT(*)) OVER (),
        4
    ) AS order_share,
    ROUND(
        AVG(review_score) FILTER (WHERE review_score IS NOT NULL),
        2
    ) AS average_review_score,
    ROUND(
        SUM(is_low_score) FILTER (
            WHERE review_score IS NOT NULL
        )::DOUBLE
        /
        NULLIF(
            COUNT(*) FILTER (WHERE review_score IS NOT NULL),
            0
        ),
        4
    ) AS low_review_rate
FROM bucketed
GROUP BY delivery_status, sort_order
ORDER BY sort_order;

-- 与分析窗口一致的订单状态分布
CREATE OR REPLACE TABLE mart_order_status_summary_window AS
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(
        COUNT(*)::DOUBLE / SUM(COUNT(*)) OVER (),
        4
    ) AS order_share
FROM fact_orders
WHERE order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
GROUP BY order_status
ORDER BY order_count DESC;