from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path.cwd()
DB_PATH = ROOT / "data/olist.duckdb"
OUTPUT_DIR = ROOT / "website/data"
REPORTS_DIR = ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

connection = duckdb.connect(str(DB_PATH), read_only=True)


def export_query(filename: str, query: str) -> pd.DataFrame:
    frame = connection.execute(query).df()
    frame.to_csv(
        OUTPUT_DIR / filename,
        index=False,
        encoding="utf-8-sig",
    )
    print(f"{filename:<36} {len(frame):>8,} rows")
    return frame


export_query(
    "overall_kpis.csv",
    """
    SELECT *
    FROM mart_overall_kpis
    """,
)

export_query(
    "monthly_kpis.csv",
    """
    SELECT
        order_month,
        delivered_orders,
        delivered_gmv,
        freight_revenue,
        average_order_value,
        active_customers,
        item_lines,
        average_review_score,
        low_review_rate,
        average_delivery_days,
        late_delivery_rate
    FROM mart_monthly_kpis
    ORDER BY order_month
    """,
)

export_query(
    "category_performance.csv",
    """
    SELECT
        gmv_rank,
        product_category,
        delivered_orders,
        item_lines,
        seller_count,
        delivered_gmv,
        gmv_per_order,
        gmv_share
    FROM mart_category_performance
    ORDER BY gmv_rank
    """,
)

export_query(
    "product_seller_kpis.csv",
    """
    WITH items AS (
        SELECT *
        FROM fact_order_items
        WHERE is_delivered = 1
          AND order_month BETWEEN
              DATE '2017-01-01' AND DATE '2018-08-01'
    ),
    seller_gmv AS (
        SELECT seller_id, SUM(item_gmv) AS gmv
        FROM items
        GROUP BY seller_id
    ),
    category_gmv AS (
        SELECT product_category, SUM(item_gmv) AS gmv
        FROM items
        GROUP BY product_category
    ),
    order_sellers AS (
        SELECT order_id, COUNT(DISTINCT seller_id) AS seller_count
        FROM items
        GROUP BY order_id
    )
    SELECT
        ROUND(SUM(item_gmv), 2) AS delivered_item_gmv,
        COUNT(*) AS delivered_item_lines,
        COUNT(DISTINCT product_id) AS active_products,
        COUNT(DISTINCT seller_id) AS active_sellers,
        ROUND(AVG(item_gmv), 2) AS average_item_price,
        (
            SELECT SUM(gmv)
            FROM (
                SELECT gmv
                FROM seller_gmv
                ORDER BY gmv DESC
                LIMIT 10
            )
        ) / (SELECT SUM(gmv) FROM seller_gmv) AS top10_seller_gmv_share,
        (
            SELECT SUM(gmv)
            FROM (
                SELECT gmv
                FROM category_gmv
                ORDER BY gmv DESC
                LIMIT 10
            )
        ) / (SELECT SUM(gmv) FROM category_gmv) AS top10_category_gmv_share,
        (
            SELECT AVG(
                CASE WHEN seller_count > 1 THEN 1.0 ELSE 0.0 END
            )
            FROM order_sellers
        ) AS multi_seller_order_share
    FROM items
    """,
)

seller_state = export_query(
    "seller_state_performance.csv",
    """
    WITH seller_state AS (
        SELECT
            seller_state,
            COUNT(DISTINCT order_id) AS delivered_orders,
            COUNT(*) AS item_lines,
            COUNT(DISTINCT seller_id) AS active_sellers,
            SUM(item_gmv) AS delivered_gmv
        FROM fact_order_items
        WHERE is_delivered = 1
          AND order_month BETWEEN
              DATE '2017-01-01' AND DATE '2018-08-01'
        GROUP BY seller_state
    )
    SELECT
        seller_state,
        delivered_orders,
        item_lines,
        active_sellers,
        ROUND(delivered_gmv, 2) AS delivered_gmv,
        ROUND(
            delivered_gmv / SUM(delivered_gmv) OVER (),
            4
        ) AS gmv_share
    FROM seller_state
    ORDER BY delivered_gmv DESC
    """,
)

top_sellers = export_query(
    "top_sellers.csv",
    """
    WITH seller_summary AS (
        SELECT
            seller_id,
            seller_state,
            COUNT(DISTINCT order_id) AS delivered_orders,
            COUNT(DISTINCT product_id) AS active_products,
            COUNT(*) AS item_lines,
            SUM(item_gmv) AS delivered_gmv
        FROM fact_order_items
        WHERE is_delivered = 1
          AND order_month BETWEEN
              DATE '2017-01-01' AND DATE '2018-08-01'
        GROUP BY seller_id, seller_state
    )
    SELECT
        seller_id,
        seller_state,
        delivered_orders,
        active_products,
        item_lines,
        ROUND(delivered_gmv, 2) AS delivered_gmv,
        ROUND(
            delivered_gmv / SUM(delivered_gmv) OVER (),
            4
        ) AS gmv_share
    FROM seller_summary
    ORDER BY delivered_gmv DESC
    LIMIT 50
    """,
)

top_sellers.insert(
    loc=0,
    column="seller_short_id",
    value="S-" + top_sellers["seller_id"].str[:8],
)
top_sellers.to_csv(
    OUTPUT_DIR / "top_sellers.csv",
    index=False,
    encoding="utf-8-sig",
)

export_query(
    "customer_segments.csv",
    """
    SELECT *
    FROM mart_customer_segment_summary
    ORDER BY segment_priority
    """,
)

export_query(
    "delivery_sla_impact.csv",
    """
    SELECT
        delivery_status,
        sort_order,
        delivered_orders,
        order_share,
        average_review_score,
        low_review_rate
    FROM mart_delivery_sla_impact
    ORDER BY sort_order
    """,
)

export_query(
    "state_performance.csv",
    """
    SELECT *
    FROM mart_state_performance
    ORDER BY delivered_orders DESC
    """,
)

export_query(
    "payment_kpis.csv",
    """
    WITH payments AS (
        SELECT *
        FROM fact_payments
        WHERE is_delivered = 1
          AND order_month BETWEEN
              DATE '2017-01-01' AND DATE '2018-08-01'
    )
    SELECT
        ROUND(SUM(payment_value), 2) AS delivered_payment_value,
        COUNT(DISTINCT order_id) AS delivered_payment_orders,
        COUNT(*) AS delivered_payment_records,
        ROUND(
            SUM(payment_value) / COUNT(DISTINCT order_id),
            2
        ) AS average_payment_per_order,
        ROUND(AVG(payment_installments), 2) AS average_installments
    FROM payments
    """,
)

export_query(
    "payment_performance.csv",
    """
    WITH payments AS (
        SELECT *
        FROM fact_payments
        WHERE is_delivered = 1
          AND order_month BETWEEN
              DATE '2017-01-01' AND DATE '2018-08-01'
    )
    SELECT
        payment_type_code,
        payment_type_label,
        COUNT(*) AS payment_records,
        COUNT(DISTINCT order_id) AS payment_orders,
        ROUND(SUM(payment_value), 2) AS payment_value,
        ROUND(
            SUM(payment_value) / SUM(SUM(payment_value)) OVER (),
            4
        ) AS payment_share,
        ROUND(
            SUM(payment_value) / COUNT(DISTINCT order_id),
            2
        ) AS average_order_payment,
        ROUND(AVG(payment_installments), 2) AS average_installments
    FROM payments
    GROUP BY payment_type_code, payment_type_label
    ORDER BY payment_value DESC
    """,
)

export_query(
    "order_status_summary.csv",
    """
    SELECT *
    FROM mart_order_status_summary_window
    ORDER BY order_count DESC
    """,
)

connection.close()

for source_name, target_name in [
    ("final_test_metrics.csv", "model_test_metrics.csv"),
    ("final_test_capacity.csv", "model_test_capacity.csv"),
    ("validation_model_comparison.csv", "model_validation_comparison.csv"),
]:
    source = REPORTS_DIR / source_name
    if source.exists():
        pd.read_csv(source).to_csv(
            OUTPUT_DIR / target_name,
            index=False,
            encoding="utf-8-sig",
        )
        print(f"{target_name:<36} copied")

order_agent_path = OUTPUT_DIR / "order_agent.parquet"
connection = duckdb.connect(str(DB_PATH), read_only=True)
connection.execute(
    f"""
    COPY (
        SELECT
            o.order_id,
            o.purchase_date,
            o.order_status,
            o.customer_state,
            o.gmv,
            o.freight_total,
            o.item_lines,
            o.review_score,
            ROUND(o.delivery_days, 2) AS delivery_days,
            o.estimated_delivery_days,
            o.delivery_vs_estimate_days,
            o.is_late,
            s.dominant_seller_state,
            s.dominant_product_category,
            s.route_late_rate_90d,
            s.seller_late_rate_90d,
            s.customer_seller_distance_km,
            s.risk_band,
            s.risk_percentile,
            s.primary_risk_reason
        FROM fact_orders AS o
        LEFT JOIN model_late_delivery_scores AS s
            ON o.order_id = s.order_id
        WHERE o.is_delivered = 1
          AND o.order_month BETWEEN
              DATE '2017-01-01' AND DATE '2018-08-01'
    )
    TO '{order_agent_path.as_posix()}'
    (FORMAT PARQUET)
    """
)
connection.close()
print(f"{'order_agent.parquet':<36} exported")

print(f"\nWebsite data written to: {OUTPUT_DIR.resolve()}")
