-- ============================================================
-- 延迟配送风险模型特征
-- 一行一个已送达订单
-- 仅使用下单时或下单前可获得的信息作为模型特征
-- ============================================================

CREATE OR REPLACE VIEW vw_late_delivery_features AS
WITH order_base AS (
    SELECT
        order_id,
        customer_unique_id,
        customer_state,
        order_month,
        purchase_date,
        order_purchase_timestamp,
        estimated_delivery_days,
        delivery_days,
        delivery_vs_estimate_days,
        is_late
    FROM fact_orders
    WHERE is_delivered = 1
      AND order_delivered_customer_date IS NOT NULL
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
),

item_rollup AS (
    SELECT
        i.order_id,

        COUNT(*) AS item_lines,
        COUNT(DISTINCT i.product_id) AS sku_count,
        COUNT(DISTINCT i.seller_id) AS seller_count,
        COUNT(DISTINCT i.product_category) AS category_count,
        COUNT(DISTINCT i.seller_state) AS seller_state_count,

        ROUND(SUM(i.item_gmv), 2) AS product_gmv,
        ROUND(SUM(i.freight_value), 2) AS freight_value,
        ROUND(AVG(i.item_gmv), 2) AS average_item_price,

        ROUND(
            SUM(COALESCE(p.product_weight_g, 0)),
            2
        ) AS total_product_weight_g,

        ROUND(
            SUM(
                COALESCE(
                    p.product_length_cm
                    * p.product_height_cm
                    * p.product_width_cm,
                    0
                )
            ),
            2
        ) AS total_product_volume_cm3,

        COUNT(*) FILTER (
            WHERE p.product_weight_g IS NULL
               OR p.product_length_cm IS NULL
               OR p.product_height_cm IS NULL
               OR p.product_width_cm IS NULL
        ) AS missing_dimension_item_lines,

        MAX(
            CASE
                WHEN i.seller_state <> i.customer_state THEN 1
                ELSE 0
            END
        ) AS is_cross_state_order,

        ROUND(
            AVG(
                CASE
                    WHEN i.seller_state <> i.customer_state THEN 1.0
                    ELSE 0.0
                END
            ),
            4
        ) AS cross_state_item_share

    FROM fact_order_items AS i
    LEFT JOIN dim_products AS p
        ON i.product_id = p.product_id
    WHERE i.is_delivered = 1
      AND i.order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY i.order_id
),

category_rank AS (
    SELECT
        order_id,
        product_category,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY SUM(item_gmv) DESC, product_category
        ) AS category_rank
    FROM fact_order_items
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY order_id, product_category
),

seller_state_rank AS (
    SELECT
        order_id,
        seller_state,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY SUM(item_gmv) DESC, seller_state
        ) AS state_rank
    FROM fact_order_items
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY order_id, seller_state
)

SELECT
    o.order_id,
    o.customer_unique_id,
    o.order_month,
    o.purchase_date,
    o.order_purchase_timestamp,

    o.customer_state,
    s.seller_state AS dominant_seller_state,
    c.product_category AS dominant_product_category,

    o.estimated_delivery_days,

    i.item_lines,
    i.sku_count,
    i.seller_count,
    i.category_count,
    i.seller_state_count,

    i.product_gmv,
    i.freight_value,
    ROUND(
        i.freight_value / NULLIF(i.product_gmv, 0),
        4
    ) AS freight_ratio,
    i.average_item_price,

    i.total_product_weight_g,
    i.total_product_volume_cm3,
    i.missing_dimension_item_lines,

    i.is_cross_state_order,
    i.cross_state_item_share,

    EXTRACT(month FROM o.order_purchase_timestamp)
        AS purchase_month,
    EXTRACT(dow FROM o.order_purchase_timestamp)
        AS purchase_day_of_week,
    EXTRACT(hour FROM o.order_purchase_timestamp)
        AS purchase_hour,
    CASE
        WHEN EXTRACT(dow FROM o.order_purchase_timestamp) IN (0, 6)
            THEN 1
        ELSE 0
    END AS is_weekend,

    CASE
        WHEN o.purchase_date < DATE '2018-04-01' THEN 'train'
        ELSE 'test'
    END AS dataset_split,

    -- 以下字段只用于评估，不能作为模型输入
    o.delivery_days AS actual_delivery_days,
    o.delivery_vs_estimate_days AS actual_delay_vs_estimate_days,
    o.is_late AS target_is_late

FROM order_base AS o
LEFT JOIN item_rollup AS i
    ON o.order_id = i.order_id
LEFT JOIN category_rank AS c
    ON o.order_id = c.order_id
   AND c.category_rank = 1
LEFT JOIN seller_state_rank AS s
    ON o.order_id = s.order_id
   AND s.state_rank = 1;