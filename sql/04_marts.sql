-- 月度经营 KPI，经营金额只统计已送达订单
CREATE OR REPLACE TABLE mart_monthly_kpis AS
SELECT
    order_month,
    COUNT(*) FILTER (WHERE is_delivered = 1) AS delivered_orders,
    ROUND(
        SUM(gmv) FILTER (WHERE is_delivered = 1),
        2
    ) AS delivered_gmv,
    ROUND(
        SUM(freight_total) FILTER (WHERE is_delivered = 1),
        2
    ) AS freight_revenue,
    ROUND(
        AVG(gmv) FILTER (WHERE is_delivered = 1),
        2
    ) AS average_order_value,
    COUNT(DISTINCT customer_unique_id)
        FILTER (WHERE is_delivered = 1) AS active_customers,
    SUM(item_lines) FILTER (WHERE is_delivered = 1) AS item_lines,
    ROUND(
        AVG(review_score) FILTER (
            WHERE is_delivered = 1
              AND review_score IS NOT NULL
        ),
        2
    ) AS average_review_score,
    ROUND(
        SUM(is_low_score) FILTER (
            WHERE is_delivered = 1
              AND review_score IS NOT NULL
        )::DOUBLE
        /
        NULLIF(
            COUNT(*) FILTER (
                WHERE is_delivered = 1
                  AND review_score IS NOT NULL
            ),
            0
        ),
        4
    ) AS low_review_rate,
    ROUND(
        AVG(delivery_days) FILTER (
            WHERE is_delivered = 1
              AND order_delivered_customer_date IS NOT NULL
        ),
        2
    ) AS average_delivery_days,
    ROUND(
        (
            SUM(is_late) FILTER (
                WHERE is_delivered = 1
                  AND order_delivered_customer_date IS NOT NULL
            )::DOUBLE
            /
            NULLIF(
                COUNT(*) FILTER (
                    WHERE is_delivered = 1
                      AND order_delivered_customer_date IS NOT NULL
                ),
                0
            )
        ),
        4
    ) AS late_delivery_rate
FROM fact_orders
WHERE order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
GROUP BY order_month
ORDER BY order_month;

-- 整体经营 KPI
CREATE OR REPLACE TABLE mart_overall_kpis AS
WITH delivered_customers AS (
    SELECT
        customer_unique_id,
        COUNT(*) AS delivered_orders
    FROM fact_orders
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY customer_unique_id
)
SELECT
    MIN(order_month) FILTER (WHERE is_delivered = 1) AS first_delivered_month,
    MAX(order_month) FILTER (WHERE is_delivered = 1) AS last_delivered_month,
    COUNT(*) AS total_orders,
    SUM(is_delivered) AS delivered_orders,
    SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END)
        AS canceled_orders,
    ROUND(SUM(is_delivered)::DOUBLE / COUNT(*), 4)
        AS delivered_order_rate,
    ROUND(SUM(gmv) FILTER (WHERE is_delivered = 1), 2)
        AS delivered_gmv,
    ROUND(SUM(freight_total) FILTER (WHERE is_delivered = 1), 2)
        AS freight_revenue,
    ROUND(AVG(gmv) FILTER (WHERE is_delivered = 1), 2)
        AS average_order_value,
    (SELECT COUNT(*) FROM delivered_customers)
        AS delivered_customers,
    (
        SELECT COUNT(*)
        FROM delivered_customers
        WHERE delivered_orders > 1
    ) AS repeat_customers,
    (
        SELECT COUNT(*)
        FROM delivered_customers
        WHERE delivered_orders > 1
    )::DOUBLE
    /
    NULLIF((SELECT COUNT(*) FROM delivered_customers), 0)
        AS repeat_customer_rate,
    ROUND(
        AVG(review_score) FILTER (
            WHERE is_delivered = 1
              AND review_score IS NOT NULL
        ),
        2
    ) AS average_review_score,
    ROUND(
        SUM(is_low_score) FILTER (
            WHERE is_delivered = 1
              AND review_score IS NOT NULL
        )::DOUBLE
        /
        NULLIF(
            COUNT(*) FILTER (
                WHERE is_delivered = 1
                  AND review_score IS NOT NULL
            ),
            0
        ),
        4
    ) AS low_review_rate,
    ROUND(
        AVG(delivery_days) FILTER (
            WHERE is_delivered = 1
              AND order_delivered_customer_date IS NOT NULL
        ),
        2
    ) AS average_delivery_days,
    ROUND(
        (
            SUM(is_late) FILTER (
                WHERE is_delivered = 1
                  AND order_delivered_customer_date IS NOT NULL
            )::DOUBLE
            /
            NULLIF(
                COUNT(*) FILTER (
                    WHERE is_delivered = 1
                      AND order_delivered_customer_date IS NOT NULL
                ),
                0
            )
        ),
        4
    ) AS late_delivery_rate
FROM fact_orders
WHERE order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01';

-- 全部订单状态分布
CREATE OR REPLACE TABLE mart_order_status_summary AS
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(
        COUNT(*)::DOUBLE / SUM(COUNT(*)) OVER (),
        4
    ) AS order_share
FROM fact_orders
GROUP BY order_status
ORDER BY order_count DESC;