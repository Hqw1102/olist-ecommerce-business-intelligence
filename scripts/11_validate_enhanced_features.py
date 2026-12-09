import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)

connection = duckdb.connect(
    "data/olist.duckdb",
    read_only=True,
)


def show_section(title, query):
    print(f"\n=== {title} ===")
    result = connection.execute(query).df()
    print(result.to_string(index=False))


show_section(
    "1. 行数、主键和时间划分",
    """
    SELECT
        COUNT(*) AS rows,
        COUNT(DISTINCT order_id) AS unique_orders,
        MIN(purchase_date) AS first_purchase_date,
        MAX(purchase_date) AS last_purchase_date,
        COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_orders
    FROM model_order_features_v2
    """,
)

show_section(
    "2. 三段时间划分",
    """
    SELECT
        dataset_split,
        COUNT(*) AS orders,
        MIN(purchase_date) AS first_date,
        MAX(purchase_date) AS last_date,
        SUM(target_is_late) AS late_orders,
        ROUND(AVG(target_is_late), 4) AS late_delivery_rate
    FROM model_order_features_v2
    GROUP BY dataset_split
    ORDER BY
        CASE dataset_split
            WHEN 'train' THEN 1
            WHEN 'validation' THEN 2
            ELSE 3
        END
    """,
)

show_section(
    "3. 历史特征和距离覆盖率",
    """
    SELECT
        dataset_split,
        COUNT(*) AS orders,
        ROUND(AVG(has_route_history), 4)
            AS route_history_coverage,
        ROUND(AVG(has_seller_history), 4)
            AS seller_history_coverage,
        ROUND(
            AVG(
                CASE
                    WHEN customer_seller_distance_km IS NOT NULL
                        THEN 1.0
                    ELSE 0.0
                END
            ),
            4
        ) AS distance_coverage,
        ROUND(
            AVG(
                CASE
                    WHEN route_late_rate_90d IS NOT NULL
                        THEN 1.0
                    ELSE 0.0
                END
            ),
            4
        ) AS route_rate_coverage
    FROM model_order_features_v2
    GROUP BY dataset_split
    ORDER BY
        CASE dataset_split
            WHEN 'train' THEN 1
            WHEN 'validation' THEN 2
            ELSE 3
        END
    """,
)

show_section(
    "4. 时间泄漏检查",
    """
    SELECT
        COUNT(*) FILTER (
            WHERE route_history_last_delivery_date >= purchase_date
        ) AS route_history_leakage,
        COUNT(*) FILTER (
            WHERE seller_history_last_delivery_date >= purchase_date
        ) AS seller_history_leakage,
        COUNT(*) FILTER (
            WHERE state_history_last_delivery_date >= purchase_date
        ) AS state_history_leakage,
        COUNT(*) FILTER (
            WHERE category_history_last_delivery_date >= purchase_date
        ) AS category_history_leakage,
        COUNT(*) FILTER (
            WHERE actual_delivery_date < purchase_date
        ) AS invalid_actual_delivery
    FROM model_order_features_v2
    """,
)

show_section(
    "5. 主要增强特征分布",
    """
    SELECT
        ROUND(QUANTILE_CONT(customer_seller_distance_km, 0.50), 1)
            AS distance_p50_km,
        ROUND(QUANTILE_CONT(customer_seller_distance_km, 0.90), 1)
            AS distance_p90_km,
        ROUND(QUANTILE_CONT(route_orders_90d, 0.50), 1)
            AS route_orders_p50,
        ROUND(QUANTILE_CONT(route_orders_90d, 0.90), 1)
            AS route_orders_p90,
        ROUND(QUANTILE_CONT(route_late_rate_90d, 0.50), 4)
            AS route_late_rate_p50,
        ROUND(QUANTILE_CONT(route_late_rate_90d, 0.90), 4)
            AS route_late_rate_p90,
        ROUND(QUANTILE_CONT(seller_orders_90d, 0.50), 1)
            AS seller_orders_p50,
        ROUND(QUANTILE_CONT(seller_orders_90d, 0.90), 1)
            AS seller_orders_p90,
        ROUND(QUANTILE_CONT(seller_late_rate_90d, 0.50), 4)
            AS seller_late_rate_p50,
        ROUND(QUANTILE_CONT(seller_late_rate_90d, 0.90), 4)
            AS seller_late_rate_p90
    FROM model_order_features_v2
    """,
)

show_section(
    "6. 缺失值检查",
    """
    SELECT
        COUNT(*) FILTER (
            WHERE dominant_seller_id IS NULL
        ) AS missing_dominant_seller,
        COUNT(*) FILTER (
            WHERE dominant_product_category IS NULL
        ) AS missing_category,
        COUNT(*) FILTER (
            WHERE customer_seller_distance_km IS NULL
        ) AS missing_distance,
        COUNT(*) FILTER (
            WHERE route_late_rate_90d IS NULL
        ) AS missing_route_rate,
        COUNT(*) FILTER (
            WHERE seller_late_rate_90d IS NULL
        ) AS missing_seller_rate,
        COUNT(*) FILTER (
            WHERE late_rate_fallback_90d IS NULL
        ) AS missing_all_fallback_rates
    FROM model_order_features_v2
    """,
)

connection.close()