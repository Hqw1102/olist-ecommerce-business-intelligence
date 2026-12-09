from pathlib import Path
import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)

connection = duckdb.connect("data/olist.duckdb", read_only=True)


def show_section(title, query):
    print(f"\n=== {title} ===")
    result = connection.execute(query).df()
    print(result.to_string(index=False))


show_section(
    "1. 客户快照与整体 KPI 核对",
    """
    WITH snapshot AS (
        SELECT
            COUNT(*) AS customer_rows,
            COUNT(DISTINCT customer_unique_id) AS unique_customers,
            SUM(frequency) AS total_frequency,
            ROUND(SUM(monetary), 2) AS total_gmv
        FROM fact_customer_snapshot
    ),
    kpi AS (
        SELECT
            delivered_customers,
            delivered_orders,
            delivered_gmv
        FROM mart_overall_kpis
    )
    SELECT
        s.customer_rows,
        s.unique_customers,
        k.delivered_customers,
        s.customer_rows - k.delivered_customers AS customer_difference,
        s.total_frequency,
        k.delivered_orders,
        s.total_frequency - k.delivered_orders AS order_difference,
        s.total_gmv,
        k.delivered_gmv,
        ROUND(s.total_gmv - k.delivered_gmv, 2) AS gmv_difference
    FROM snapshot AS s
    CROSS JOIN kpi AS k
    """,
)

show_section(
    "2. RFM 表主键与客户覆盖率",
    """
    WITH snapshot_keys AS (
        SELECT customer_unique_id
        FROM fact_customer_snapshot
    ),
    rfm_keys AS (
        SELECT customer_unique_id
        FROM mart_customer_rfm
    )
    SELECT
        (SELECT COUNT(*) FROM snapshot_keys)
            AS snapshot_customers,
        (SELECT COUNT(*) FROM rfm_keys)
            AS rfm_customers,
        (
            SELECT COUNT(*)
            FROM (
                SELECT customer_unique_id FROM snapshot_keys
                EXCEPT
                SELECT customer_unique_id FROM rfm_keys
            )
        ) AS missing_in_rfm,
        (
            SELECT COUNT(*)
            FROM (
                SELECT customer_unique_id FROM rfm_keys
                EXCEPT
                SELECT customer_unique_id FROM snapshot_keys
            )
        ) AS extra_in_rfm,
        (
            SELECT COUNT(*) - COUNT(DISTINCT customer_unique_id)
            FROM mart_customer_rfm
        ) AS duplicate_customers
    """,
)

show_section(
    "3. RFM 分数合法性",
    """
    SELECT
        MIN(recency_score) AS min_r,
        MAX(recency_score) AS max_r,
        MIN(frequency_score) AS min_f,
        MAX(frequency_score) AS max_f,
        MIN(monetary_score) AS min_m,
        MAX(monetary_score) AS max_m,
        MIN(rfm_total_score) AS min_total,
        MAX(rfm_total_score) AS max_total,
        COUNT(*) FILTER (
            WHERE recency_score IS NULL
               OR frequency_score IS NULL
               OR monetary_score IS NULL
        ) AS null_score_rows,
        COUNT(*) FILTER (
            WHERE recency_score NOT BETWEEN 1 AND 5
               OR frequency_score NOT BETWEEN 1 AND 5
               OR monetary_score NOT BETWEEN 1 AND 5
        ) AS invalid_score_rows,
        COUNT(*) FILTER (
            WHERE rfm_total_score NOT BETWEEN 3 AND 15
        ) AS invalid_total_rows,
        COUNT(*) FILTER (
            WHERE LENGTH(rfm_code) <> 3
        ) AS invalid_code_rows,
        COUNT(*) FILTER (
            WHERE rfm_segment IS NULL
        ) AS null_segment_rows
    FROM mart_customer_rfm
    """,
)

show_section(
    "4. 客户分层汇总与明细核对",
    """
    WITH detail AS (
        SELECT
            COUNT(*) AS customer_rows,
            ROUND(SUM(monetary), 2) AS total_gmv
        FROM mart_customer_rfm
    ),
    summary AS (
        SELECT
            COUNT(*) AS segment_groups,
            SUM(customers) AS summarized_customers,
            ROUND(SUM(segment_gmv), 2) AS summarized_gmv,
            ROUND(SUM(customer_share), 4) AS customer_share_sum,
            ROUND(SUM(gmv_share), 4) AS gmv_share_sum
        FROM mart_customer_segment_summary
    )
    SELECT
        d.customer_rows,
        s.summarized_customers,
        s.summarized_customers - d.customer_rows AS customer_difference,
        d.total_gmv,
        s.summarized_gmv,
        ROUND(s.summarized_gmv - d.total_gmv, 2) AS gmv_difference,
        s.segment_groups,
        s.customer_share_sum,
        s.gmv_share_sum
    FROM detail AS d
    CROSS JOIN summary AS s
    """,
)

show_section(
    "5. 客户分层分布",
    """
    SELECT
        segment_priority,
        rfm_segment,
        customers,
        customer_share,
        segment_gmv,
        gmv_share,
        average_frequency,
        average_recency_days,
        average_customer_gmv,
        repeat_customer_rate,
        recommended_action
    FROM mart_customer_segment_summary
    ORDER BY segment_priority
    """,
)

show_section(
    "6. 异常记录检查",
    """
    SELECT
        COUNT(*) FILTER (
            WHERE recency_days < 0
        ) AS negative_recency,
        COUNT(*) FILTER (
            WHERE frequency <= 0
        ) AS invalid_frequency,
        COUNT(*) FILTER (
            WHERE monetary <= 0
        ) AS invalid_monetary,
        COUNT(*) FILTER (
            WHERE is_repeat_customer <>
                CASE WHEN frequency > 1 THEN 1 ELSE 0 END
        ) AS repeat_flag_mismatch
    FROM fact_customer_snapshot
    """,
)

connection.close()