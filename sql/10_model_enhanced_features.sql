-- ============================================================
-- 延迟配送模型增强特征
-- 防止时间泄漏：
-- 历史订单必须在下单日期之前已经完成配送
-- ============================================================

DROP TABLE IF EXISTS model_order_features_v2;
DROP TABLE IF EXISTS model_order_base;

DROP TABLE IF EXISTS tmp_route_delivery_daily;
DROP TABLE IF EXISTS tmp_seller_delivery_daily;
DROP TABLE IF EXISTS tmp_state_delivery_daily;
DROP TABLE IF EXISTS tmp_category_delivery_daily;

DROP TABLE IF EXISTS tmp_route_history_features;
DROP TABLE IF EXISTS tmp_seller_history_features;
DROP TABLE IF EXISTS tmp_state_history_features;
DROP TABLE IF EXISTS tmp_category_history_features;


-- ------------------------------------------------------------
-- 1. 订单静态底表
-- 包括主要卖家、客户位置、卖家位置和距离
-- ------------------------------------------------------------
CREATE TABLE model_order_base AS
WITH seller_rank AS (
    SELECT
        order_id,
        seller_id,
        seller_state,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY SUM(item_gmv) DESC, seller_id
        ) AS seller_rank
    FROM fact_order_items
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY
        order_id,
        seller_id,
        seller_state
),

customer_geo AS (
    SELECT
        c.customer_id,
        c.customer_zip_code,
        g.average_latitude AS customer_latitude,
        g.average_longitude AS customer_longitude
    FROM dim_customers AS c
    LEFT JOIN dim_geolocation AS g
        ON c.customer_zip_code = g.zip_code
),

seller_geo AS (
    SELECT
        s.seller_id,
        s.seller_zip_code,
        g.average_latitude AS seller_latitude,
        g.average_longitude AS seller_longitude
    FROM dim_sellers AS s
    LEFT JOIN dim_geolocation AS g
        ON s.seller_zip_code = g.zip_code
)

SELECT
    v.*,

    o.customer_id,
    o.order_delivered_customer_date AS actual_delivery_timestamp,
    CAST(o.order_delivered_customer_date AS DATE) AS actual_delivery_date,

    sr.seller_id AS dominant_seller_id,

    cg.customer_zip_code,
    cg.customer_latitude,
    cg.customer_longitude,

    sg.seller_zip_code,
    sg.seller_latitude,
    sg.seller_longitude,

    CONCAT(
        v.customer_state,
        '-',
        v.dominant_seller_state
    ) AS route_key,

    CASE
        WHEN cg.customer_latitude IS NOT NULL
         AND cg.customer_longitude IS NOT NULL
         AND sg.seller_latitude IS NOT NULL
         AND sg.seller_longitude IS NOT NULL
        THEN ROUND(
            6371.0
            * 2
            * ASIN(
                SQRT(
                    POWER(
                        SIN(
                            RADIANS(
                                sg.seller_latitude
                                - cg.customer_latitude
                            ) / 2
                        ),
                        2
                    )
                    +
                    COS(RADIANS(cg.customer_latitude))
                    * COS(RADIANS(sg.seller_latitude))
                    * POWER(
                        SIN(
                            RADIANS(
                                sg.seller_longitude
                                - cg.customer_longitude
                            ) / 2
                        ),
                        2
                    )
                )
            ),
            2
        )
        ELSE NULL
    END AS customer_seller_distance_km

FROM vw_late_delivery_features_split AS v
INNER JOIN fact_orders AS o
    ON v.order_id = o.order_id
LEFT JOIN seller_rank AS sr
    ON v.order_id = sr.order_id
   AND sr.seller_rank = 1
LEFT JOIN customer_geo AS cg
    ON o.customer_id = cg.customer_id
LEFT JOIN seller_geo AS sg
    ON sr.seller_id = sg.seller_id;


-- ------------------------------------------------------------
-- 2. 历史配送结果按日聚合
-- 只用作后续范围 JOIN，不直接给模型使用
-- ------------------------------------------------------------
CREATE TEMP TABLE tmp_route_delivery_daily AS
SELECT
    route_key,
    actual_delivery_date,
    COUNT(*) AS delivered_orders,
    SUM(target_is_late) AS late_orders,
    SUM(actual_delivery_days) AS delivery_days_sum
FROM model_order_base
GROUP BY route_key, actual_delivery_date;

CREATE TEMP TABLE tmp_seller_delivery_daily AS
SELECT
    dominant_seller_id,
    actual_delivery_date,
    COUNT(*) AS delivered_orders,
    SUM(target_is_late) AS late_orders,
    SUM(actual_delivery_days) AS delivery_days_sum
FROM model_order_base
GROUP BY dominant_seller_id, actual_delivery_date;

CREATE TEMP TABLE tmp_state_delivery_daily AS
SELECT
    customer_state,
    actual_delivery_date,
    COUNT(*) AS delivered_orders,
    SUM(target_is_late) AS late_orders,
    SUM(actual_delivery_days) AS delivery_days_sum
FROM model_order_base
GROUP BY customer_state, actual_delivery_date;

CREATE TEMP TABLE tmp_category_delivery_daily AS
SELECT
    dominant_product_category,
    actual_delivery_date,
    COUNT(*) AS delivered_orders,
    SUM(target_is_late) AS late_orders,
    SUM(actual_delivery_days) AS delivery_days_sum
FROM model_order_base
GROUP BY dominant_product_category, actual_delivery_date;


-- ------------------------------------------------------------
-- 3. 路线历史特征
-- 只使用实际配送日期严格早于当前订单下单日期的数据
-- ------------------------------------------------------------
CREATE TEMP TABLE tmp_route_history_features AS
SELECT
    b.order_id,

    COALESCE(SUM(h.delivered_orders), 0)
        AS route_orders_90d,

    COALESCE(SUM(h.late_orders), 0)
        AS route_late_orders_90d,

    CASE
        WHEN SUM(h.delivered_orders) > 0
        THEN SUM(h.late_orders)::DOUBLE
             / SUM(h.delivered_orders)
        ELSE NULL
    END AS route_late_rate_90d,

    CASE
        WHEN SUM(h.delivered_orders) > 0
        THEN SUM(h.delivery_days_sum)::DOUBLE
             / SUM(h.delivered_orders)
        ELSE NULL
    END AS route_avg_delivery_days_90d,

    COALESCE(
        SUM(h.delivered_orders) FILTER (
            WHERE h.actual_delivery_date >=
                CAST(b.purchase_date - INTERVAL '30 days' AS DATE)
        ),
        0
    ) AS route_orders_30d,

    COALESCE(
        SUM(h.late_orders) FILTER (
            WHERE h.actual_delivery_date >=
                CAST(b.purchase_date - INTERVAL '30 days' AS DATE)
        ),
        0
    ) AS route_late_orders_30d,

    CASE
        WHEN SUM(h.delivered_orders) FILTER (
            WHERE h.actual_delivery_date >=
                CAST(b.purchase_date - INTERVAL '30 days' AS DATE)
        ) > 0
        THEN
            SUM(h.late_orders) FILTER (
                WHERE h.actual_delivery_date >=
                    CAST(b.purchase_date - INTERVAL '30 days' AS DATE)
            )::DOUBLE
            /
            SUM(h.delivered_orders) FILTER (
                WHERE h.actual_delivery_date >=
                    CAST(b.purchase_date - INTERVAL '30 days' AS DATE)
            )
        ELSE NULL
    END AS route_late_rate_30d,

    CASE
        WHEN COALESCE(SUM(h.delivered_orders), 0) > 0
            THEN 1
        ELSE 0
    END AS has_route_history,

    MAX(h.actual_delivery_date)
        AS route_history_last_delivery_date

FROM model_order_base AS b
LEFT JOIN tmp_route_delivery_daily AS h
    ON h.route_key = b.route_key
   AND h.actual_delivery_date < b.purchase_date
   AND h.actual_delivery_date >=
       CAST(b.purchase_date - INTERVAL '90 days' AS DATE)
GROUP BY b.order_id;


-- ------------------------------------------------------------
-- 4. 卖家历史特征
-- ------------------------------------------------------------
CREATE TEMP TABLE tmp_seller_history_features AS
SELECT
    b.order_id,

    COALESCE(SUM(h.delivered_orders), 0)
        AS seller_orders_90d,

    COALESCE(SUM(h.late_orders), 0)
        AS seller_late_orders_90d,

    CASE
        WHEN SUM(h.delivered_orders) > 0
        THEN SUM(h.late_orders)::DOUBLE
             / SUM(h.delivered_orders)
        ELSE NULL
    END AS seller_late_rate_90d,

    CASE
        WHEN SUM(h.delivered_orders) > 0
        THEN SUM(h.delivery_days_sum)::DOUBLE
             / SUM(h.delivered_orders)
        ELSE NULL
    END AS seller_avg_delivery_days_90d,

    CASE
        WHEN COALESCE(SUM(h.delivered_orders), 0) > 0
            THEN 1
        ELSE 0
    END AS has_seller_history,

    MAX(h.actual_delivery_date)
        AS seller_history_last_delivery_date

FROM model_order_base AS b
LEFT JOIN tmp_seller_delivery_daily AS h
    ON h.dominant_seller_id = b.dominant_seller_id
   AND h.actual_delivery_date < b.purchase_date
   AND h.actual_delivery_date >=
       CAST(b.purchase_date - INTERVAL '90 days' AS DATE)
GROUP BY b.order_id;


-- ------------------------------------------------------------
-- 5. 客户州历史特征
-- ------------------------------------------------------------
CREATE TEMP TABLE tmp_state_history_features AS
SELECT
    b.order_id,

    COALESCE(SUM(h.delivered_orders), 0)
        AS state_orders_90d,

    COALESCE(
        SUM(h.late_orders)::DOUBLE
        / NULLIF(SUM(h.delivered_orders), 0),
        NULL
    ) AS state_late_rate_90d,

    CASE
        WHEN SUM(h.delivered_orders) > 0
        THEN SUM(h.delivery_days_sum)::DOUBLE
             / SUM(h.delivered_orders)
        ELSE NULL
    END AS state_avg_delivery_days_90d,

    MAX(h.actual_delivery_date)
        AS state_history_last_delivery_date

FROM model_order_base AS b
LEFT JOIN tmp_state_delivery_daily AS h
    ON h.customer_state = b.customer_state
   AND h.actual_delivery_date < b.purchase_date
   AND h.actual_delivery_date >=
       CAST(b.purchase_date - INTERVAL '90 days' AS DATE)
GROUP BY b.order_id;


-- ------------------------------------------------------------
-- 6. 品类历史特征
-- ------------------------------------------------------------
CREATE TEMP TABLE tmp_category_history_features AS
SELECT
    b.order_id,

    COALESCE(SUM(h.delivered_orders), 0)
        AS category_orders_90d,

    COALESCE(
        SUM(h.late_orders)::DOUBLE
        / NULLIF(SUM(h.delivered_orders), 0),
        NULL
    ) AS category_late_rate_90d,

    CASE
        WHEN SUM(h.delivered_orders) > 0
        THEN SUM(h.delivery_days_sum)::DOUBLE
             / SUM(h.delivered_orders)
        ELSE NULL
    END AS category_avg_delivery_days_90d,

    MAX(h.actual_delivery_date)
        AS category_history_last_delivery_date

FROM model_order_base AS b
LEFT JOIN tmp_category_delivery_daily AS h
    ON h.dominant_product_category = b.dominant_product_category
   AND h.actual_delivery_date < b.purchase_date
   AND h.actual_delivery_date >=
       CAST(b.purchase_date - INTERVAL '90 days' AS DATE)
GROUP BY b.order_id;


-- ------------------------------------------------------------
-- 7. 合并最终模型特征
-- ------------------------------------------------------------
CREATE TABLE model_order_features_v2 AS
SELECT
    b.*,

    rh.* EXCLUDE (order_id),
    sh.* EXCLUDE (order_id),
    sth.* EXCLUDE (order_id),
    ch.* EXCLUDE (order_id),

    COALESCE(
        rh.route_late_rate_90d,
        sh.seller_late_rate_90d,
        sth.state_late_rate_90d,
        ch.category_late_rate_90d
    ) AS late_rate_fallback_90d,

    CASE
        WHEN b.customer_seller_distance_km IS NULL
            THEN 1
        ELSE 0
    END AS missing_distance

FROM model_order_base AS b
LEFT JOIN tmp_route_history_features AS rh
    ON b.order_id = rh.order_id
LEFT JOIN tmp_seller_history_features AS sh
    ON b.order_id = sh.order_id
LEFT JOIN tmp_state_history_features AS sth
    ON b.order_id = sth.order_id
LEFT JOIN tmp_category_history_features AS ch
    ON b.order_id = ch.order_id;