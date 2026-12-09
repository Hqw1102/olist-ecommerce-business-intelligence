import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)

connection = duckdb.connect(
    "data/olist.duckdb",
    read_only=True,
)

split_summary = connection.execute(
    """
    SELECT
        dataset_split,
        COUNT(*) AS orders,
        MIN(purchase_date) AS first_date,
        MAX(purchase_date) AS last_date,
        SUM(target_is_late) AS late_orders,
        ROUND(AVG(target_is_late), 4) AS late_delivery_rate
    FROM vw_late_delivery_features_split
    GROUP BY dataset_split
    ORDER BY
        CASE dataset_split
            WHEN 'train' THEN 1
            WHEN 'validation' THEN 2
            ELSE 3
        END
    """
).df()

split_monthly = connection.execute(
    """
    SELECT
        dataset_split,
        CAST(
            DATE_TRUNC('month', purchase_date) AS DATE
        ) AS purchase_month,
        COUNT(*) AS orders,
        SUM(target_is_late) AS late_orders,
        ROUND(AVG(target_is_late), 4) AS late_delivery_rate
    FROM vw_late_delivery_features_split
    GROUP BY
        dataset_split,
        CAST(
            DATE_TRUNC('month', purchase_date) AS DATE
        )
    ORDER BY purchase_month
    """
).df()

print("=== 时间划分汇总 ===")
print(split_summary.to_string(index=False))

print("\n=== 各月延迟率 ===")
print(split_monthly.to_string(index=False))

connection.close()