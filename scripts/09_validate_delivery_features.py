from pathlib import Path
import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)

connection = duckdb.connect("data/olist.duckdb", read_only=True)


def show_section(title, query):
    print(f"\n=== {title} ===")
    result = connection.execute(query).df()
    print(result.to_string(index=False))


show_section(
    "1. 特征视图基本检查",
    """
    SELECT
        COUNT(*) AS rows,
        COUNT(DISTINCT order_id) AS unique_orders,
        MIN(purchase_date) AS first_purchase_date,
        MAX(purchase_date) AS last_purchase_date,
        SUM(target_is_late) AS late_orders,
        ROUND(AVG(target_is_late), 4) AS late_delivery_rate,
        COUNT(*) FILTER (
            WHERE target_is_late <>
                CASE
                    WHEN actual_delivery_days >
                         estimated_delivery_days
                        THEN 1
                    ELSE 0
                END
        ) AS target_mismatch
    FROM vw_late_delivery_features
    """,
)

show_section(
    "2. 训练集与测试集",
    """
    SELECT
        dataset_split,
        COUNT(*) AS orders,
        MIN(purchase_date) AS first_date,
        MAX(purchase_date) AS last_date,
        SUM(target_is_late) AS late_orders,
        ROUND(AVG(target_is_late), 4) AS late_delivery_rate
    FROM vw_late_delivery_features
    GROUP BY dataset_split
    ORDER BY dataset_split
    """,
)

show_section(
    "3. 关键特征缺失与异常",
    """
    SELECT
        COUNT(*) FILTER (
            WHERE customer_state IS NULL
        ) AS missing_customer_state,
        COUNT(*) FILTER (
            WHERE dominant_seller_state IS NULL
        ) AS missing_seller_state,
        COUNT(*) FILTER (
            WHERE dominant_product_category IS NULL
        ) AS missing_product_category,
        COUNT(*) FILTER (
            WHERE estimated_delivery_days IS NULL
        ) AS missing_estimated_days,
        COUNT(*) FILTER (
            WHERE product_gmv IS NULL
               OR product_gmv <= 0
        ) AS invalid_product_gmv,
        COUNT(*) FILTER (
            WHERE item_lines IS NULL
               OR item_lines <= 0
        ) AS invalid_item_lines,
        COUNT(*) FILTER (
            WHERE total_product_weight_g <= 0
        ) AS zero_weight_orders,
        COUNT(*) FILTER (
            WHERE total_product_volume_cm3 <= 0
        ) AS zero_volume_orders,
        ROUND(AVG(missing_dimension_item_lines), 2)
            AS average_missing_dimension_lines
    FROM vw_late_delivery_features
    """,
)

show_section(
    "4. 数值特征分布",
    """
    SELECT
        ROUND(QUANTILE_CONT(estimated_delivery_days, 0.50), 1)
            AS estimated_days_p50,
        ROUND(QUANTILE_CONT(estimated_delivery_days, 0.90), 1)
            AS estimated_days_p90,
        ROUND(QUANTILE_CONT(item_lines, 0.50), 1)
            AS item_lines_p50,
        ROUND(QUANTILE_CONT(item_lines, 0.90), 1)
            AS item_lines_p90,
        ROUND(QUANTILE_CONT(product_gmv, 0.50), 2)
            AS product_gmv_p50,
        ROUND(QUANTILE_CONT(product_gmv, 0.90), 2)
            AS product_gmv_p90,
        ROUND(QUANTILE_CONT(freight_ratio, 0.50), 4)
            AS freight_ratio_p50,
        ROUND(QUANTILE_CONT(freight_ratio, 0.90), 4)
            AS freight_ratio_p90,
        ROUND(QUANTILE_CONT(total_product_weight_g, 0.50), 1)
            AS weight_p50,
        ROUND(QUANTILE_CONT(total_product_weight_g, 0.90), 1)
            AS weight_p90
    FROM vw_late_delivery_features
    """,
)

show_section(
    "5. 类别特征检查",
    """
    SELECT
        COUNT(DISTINCT customer_state)
            AS customer_states,
        COUNT(DISTINCT dominant_seller_state)
            AS seller_states,
        COUNT(DISTINCT dominant_product_category)
            AS product_categories,
        MIN(purchase_month) AS min_purchase_month,
        MAX(purchase_month) AS max_purchase_month,
        MIN(purchase_hour) AS min_purchase_hour,
        MAX(purchase_hour) AS max_purchase_hour
    FROM vw_late_delivery_features
    """,
)

show_section(
    "6. 特征样例",
    """
    SELECT
        order_id,
        dataset_split,
        customer_state,
        dominant_seller_state,
        dominant_product_category,
        estimated_delivery_days,
        item_lines,
        seller_count,
        product_gmv,
        freight_ratio,
        target_is_late
    FROM vw_late_delivery_features
    ORDER BY purchase_date
    LIMIT 10
    """,
)

connection.close()