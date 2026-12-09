-- ============================================================
-- 客户快照、RFM 评分、八组客户分层
-- 分析期间：2017-01-01 至 2018-08-31
-- 客户粒度：customer_unique_id
-- 金额口径：已送达订单的商品 GMV
-- ============================================================

DROP TABLE IF EXISTS mart_customer_segment_summary;
DROP TABLE IF EXISTS mart_customer_rfm;
DROP TABLE IF EXISTS fact_customer_snapshot;


-- ------------------------------------------------------------
-- 1. 客户快照
-- 一行代表一个独立客户
-- ------------------------------------------------------------
CREATE TABLE fact_customer_snapshot AS
WITH customer_orders AS (
    SELECT
        customer_unique_id,

        COUNT(DISTINCT order_id) AS frequency,
        SUM(gmv) AS monetary,
        AVG(gmv) AS average_order_value,
        SUM(item_lines) AS item_lines,

        MIN(purchase_date) AS first_order_date,
        MAX(purchase_date) AS last_order_date,

        AVG(is_late) AS late_delivery_rate,
        AVG(review_score) AS average_review_score,
        AVG(is_low_score) AS low_review_rate,

        COUNT(DISTINCT customer_state) AS state_count,

        CASE
            WHEN COUNT(DISTINCT customer_state) > 1 THEN 'MULTI'
            ELSE MAX(customer_state)
        END AS customer_state

    FROM fact_orders
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY customer_unique_id
),

customer_items AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT seller_id) AS seller_count,
        COUNT(DISTINCT product_category) AS category_count
    FROM fact_order_items
    WHERE is_delivered = 1
      AND order_month BETWEEN DATE '2017-01-01' AND DATE '2018-08-01'
    GROUP BY customer_unique_id
)

SELECT
    o.customer_unique_id,
    o.customer_state,

    o.frequency,
    ROUND(o.monetary, 2) AS monetary,
    ROUND(o.average_order_value, 2) AS average_order_value,
    o.item_lines,

    i.seller_count,
    i.category_count,

    o.first_order_date,
    o.last_order_date,

    CAST(
        DATE_TRUNC('month', o.first_order_date) AS DATE
    ) AS first_order_month,

    DATE_DIFF(
        'day',
        o.last_order_date,
        DATE '2018-08-31'
    ) AS recency_days,

    DATE_DIFF(
        'day',
        o.first_order_date,
        o.last_order_date
    ) AS tenure_days,

    ROUND(o.average_review_score, 2) AS average_review_score,
    ROUND(o.low_review_rate, 4) AS low_review_rate,
    ROUND(o.late_delivery_rate, 4) AS late_delivery_rate,

    CASE
        WHEN o.frequency > 1 THEN 1
        ELSE 0
    END AS is_repeat_customer,

    DATE '2018-08-31' AS snapshot_date

FROM customer_orders AS o
LEFT JOIN customer_items AS i
    ON o.customer_unique_id = i.customer_unique_id;


-- ------------------------------------------------------------
-- 2. RFM 评分和八组客户分层
--
-- R：
--   30 天以内 = 5
--   31—90 天 = 4
--   91—180 天 = 3
--   181—365 天 = 2
--   365 天以上 = 1
--
-- F：
--   1、2、3、4、5 次以上分别对应 1—5 分
--
-- M：
--   按客户累计 GMV 的百分位分为 1—5 分
-- ------------------------------------------------------------
CREATE TABLE mart_customer_rfm AS
WITH base_scores AS (
    SELECT
        *,

        CASE
            WHEN recency_days <= 30 THEN 5
            WHEN recency_days <= 90 THEN 4
            WHEN recency_days <= 180 THEN 3
            WHEN recency_days <= 365 THEN 2
            ELSE 1
        END AS recency_score,

        CASE
            WHEN frequency >= 5 THEN 5
            WHEN frequency = 4 THEN 4
            WHEN frequency = 3 THEN 3
            WHEN frequency = 2 THEN 2
            ELSE 1
        END AS frequency_score,

        CASE
            WHEN PERCENT_RANK() OVER (
                ORDER BY monetary
            ) >= 0.80 THEN 5
            WHEN PERCENT_RANK() OVER (
                ORDER BY monetary
            ) >= 0.60 THEN 4
            WHEN PERCENT_RANK() OVER (
                ORDER BY monetary
            ) >= 0.40 THEN 3
            WHEN PERCENT_RANK() OVER (
                ORDER BY monetary
            ) >= 0.20 THEN 2
            ELSE 1
        END AS monetary_score

    FROM fact_customer_snapshot
),

segmented AS (
    SELECT
        *,

        CONCAT(
            CAST(recency_score AS VARCHAR),
            CAST(frequency_score AS VARCHAR),
            CAST(monetary_score AS VARCHAR)
        ) AS rfm_code,

        recency_score
            + frequency_score
            + monetary_score AS rfm_total_score,

        CASE
            -- 高价值、近期、多次购买
            WHEN recency_score >= 4
             AND frequency_score >= 3
             AND monetary_score >= 4
                THEN 'Champions'

            -- 有复购基础，但尚未达到 Champions
            WHEN recency_score >= 3
             AND frequency_score >= 2
                THEN 'Loyal / potential loyal'

            -- 最近购买、只买一次、但金额较高
            WHEN recency_score >= 3
             AND frequency_score = 1
             AND monetary_score >= 4
                THEN 'High-value new'

            -- 最近购买、只买一次、金额较低
            WHEN recency_score >= 4
             AND frequency_score = 1
             AND monetary_score <= 3
                THEN 'Recent promising'

            -- 较久未购、只买一次、金额较低
            WHEN recency_score = 3
             AND frequency_score = 1
             AND monetary_score <= 3
                THEN 'Needs attention'

            -- 曾复购，但最近购买较久
            WHEN recency_score <= 2
             AND frequency_score >= 2
                THEN 'At-risk repeat'

            -- 长期未购、只买一次、但历史金额较高
            WHEN recency_score <= 2
             AND frequency_score = 1
             AND monetary_score >= 4
                THEN 'Dormant high-value'

            -- 长期未购、只买一次、历史金额较低
            WHEN recency_score <= 2
             AND frequency_score = 1
             AND monetary_score <= 3
                THEN 'Dormant low-value'

            -- 防御性兜底，正常情况下应为 0
            ELSE 'Unclassified'
        END AS rfm_segment,

        CASE
            WHEN recency_score >= 4
             AND frequency_score >= 3
             AND monetary_score >= 4 THEN 1

            WHEN recency_score >= 3
             AND frequency_score >= 2 THEN 2

            WHEN recency_score >= 3
             AND frequency_score = 1
             AND monetary_score >= 4 THEN 3

            WHEN recency_score >= 4
             AND frequency_score = 1
             AND monetary_score <= 3 THEN 4

            WHEN recency_score = 3
             AND frequency_score = 1
             AND monetary_score <= 3 THEN 5

            WHEN recency_score <= 2
             AND frequency_score >= 2 THEN 6

            WHEN recency_score <= 2
             AND frequency_score = 1
             AND monetary_score >= 4 THEN 7

            WHEN recency_score <= 2
             AND frequency_score = 1
             AND monetary_score <= 3 THEN 8

            ELSE 9
        END AS segment_priority

    FROM base_scores
)

SELECT
    *,

    CASE rfm_segment
        WHEN 'Champions'
            THEN '维护关系，促进复购和转介绍'

        WHEN 'Loyal / potential loyal'
            THEN '交叉销售，提高购买频次和客单价'

        WHEN 'High-value new'
            THEN '重点承接新客，推动第二次购买'

        WHEN 'Recent promising'
            THEN '低成本培育，第二次购买是关键'

        WHEN 'Needs attention'
            THEN '针对性召回，并观察近期活跃度'

        WHEN 'At-risk repeat'
            THEN '高优先流失预警和复购激励'

        WHEN 'Dormant high-value'
            THEN '一对一精准召回，优先调查流失原因'

        WHEN 'Dormant low-value'
            THEN '低成本批量唤醒，严格控制营销成本'

        ELSE '检查异常客户记录'
    END AS recommended_action

FROM segmented;


-- ------------------------------------------------------------
-- 3. 八组客户分层汇总
-- ------------------------------------------------------------
CREATE TABLE mart_customer_segment_summary AS
SELECT
    segment_priority,
    rfm_segment,
    recommended_action,

    COUNT(*) AS customers,

    ROUND(
        COUNT(*)::DOUBLE
        / SUM(COUNT(*)) OVER (),
        4
    ) AS customer_share,

    ROUND(SUM(monetary), 2) AS segment_gmv,

    ROUND(
        SUM(monetary)
        / SUM(SUM(monetary)) OVER (),
        4
    ) AS gmv_share,

    ROUND(
        AVG(frequency),
        2
    ) AS average_frequency,

    ROUND(
        AVG(recency_days),
        1
    ) AS average_recency_days,

    ROUND(
        AVG(monetary),
        2
    ) AS average_customer_gmv,

    ROUND(
        AVG(is_repeat_customer),
        4
    ) AS repeat_customer_rate,

    ROUND(
        AVG(average_review_score),
        2
    ) AS average_review_score,

    ROUND(
        AVG(low_review_rate),
        4
    ) AS average_low_review_rate,

    ROUND(
        AVG(late_delivery_rate),
        4
    ) AS average_late_delivery_rate,

    ROUND(
        AVG(category_count),
        2
    ) AS average_category_count

FROM mart_customer_rfm
GROUP BY
    segment_priority,
    rfm_segment,
    recommended_action

ORDER BY segment_priority;