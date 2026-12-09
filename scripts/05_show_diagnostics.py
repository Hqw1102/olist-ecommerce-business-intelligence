from pathlib import Path
import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)

connection = duckdb.connect("data/olist.duckdb", read_only=True)

queries = {
    "品类 GMV Top 12": """
        SELECT
            gmv_rank,
            product_category,
            delivered_orders,
            delivered_gmv,
            gmv_share,
            seller_count
        FROM mart_category_performance
        ORDER BY delivered_gmv DESC
        LIMIT 12
    """,
    "订单数至少 500 且延迟率最高的州": """
        SELECT
            customer_state,
            delivered_orders,
            delivered_gmv,
            average_delivery_days,
            late_delivery_rate,
            average_review_score,
            low_review_rate
        FROM mart_state_performance
        WHERE delivered_orders >= 500
        ORDER BY late_delivery_rate DESC
        LIMIT 10
    """,
    "卖家 GMV Top 10": """
        SELECT
            gmv_rank,
            seller_id,
            seller_state,
            delivered_orders,
            delivered_gmv,
            gmv_share,
            product_count
        FROM mart_seller_performance
        ORDER BY delivered_gmv DESC
        LIMIT 10
    """,
    "卖家集中度": """
        SELECT
            COUNT(*) AS seller_count,
            ROUND(
                SUM(CASE WHEN gmv_rank = 1 THEN delivered_gmv ELSE 0 END)
                / SUM(delivered_gmv),
                4
            ) AS top1_gmv_share,
            ROUND(
                SUM(
                    CASE WHEN gmv_rank <= 10 THEN delivered_gmv ELSE 0 END
                ) / SUM(delivered_gmv),
                4
            ) AS top10_gmv_share
        FROM mart_seller_performance
    """,
    "延迟送达与评价": """
        SELECT
            delivery_status,
            delivered_orders,
            order_share,
            average_review_score,
            low_review_rate
        FROM mart_delivery_sla_impact
        ORDER BY sort_order
    """,
    "分析窗口订单状态": """
        SELECT *
        FROM mart_order_status_summary_window
    """,
}

reports_dir = Path("reports")
reports_dir.mkdir(exist_ok=True)

for title, query in queries.items():
    result = connection.execute(query).df()
    print(f"\n=== {title} ===")
    print(result.to_string(index=False))

connection.close()