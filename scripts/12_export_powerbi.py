from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path.cwd()
DB_PATH = ROOT / "data/olist.duckdb"
EXPORT_DIR = ROOT / "data/powerbi"
REPORTS_DIR = ROOT / "reports"

EXPORT_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

connection = duckdb.connect(
    str(DB_PATH),
    read_only=False,
)

# 建立客户画像维度，一行一个独立客户
connection.execute(
    """
    CREATE OR REPLACE TABLE dim_customer_profile AS
    SELECT
        customer_unique_id,
        customer_state,
        rfm_segment,
        rfm_code,
        rfm_total_score,
        recommended_action,
        frequency,
        monetary,
        average_order_value,
        recency_days,
        first_order_date,
        last_order_date,
        is_repeat_customer,
        average_review_score,
        low_review_rate,
        late_delivery_rate
    FROM mart_customer_rfm
    """
)

exports = {
    "dim_date": "dim_date.parquet",
    "dim_customer_profile": "dim_customer_profile.parquet",
    "dim_products": "dim_products.parquet",
    "dim_sellers": "dim_sellers.parquet",
    "dim_payment_type": "dim_payment_type.parquet",
    "fact_orders": "fact_orders.parquet",
    "fact_order_items": "fact_order_items.parquet",
    "fact_payments": "fact_payments.parquet",
    "model_late_delivery_scores": "model_late_delivery_scores.parquet",
}

manifest_rows = []

for table_name, filename in exports.items():
    destination = EXPORT_DIR / filename
    destination_sql = destination.as_posix()

    print(f"导出 {table_name} -> {destination}")

    connection.execute(
        f"""
        COPY (
            SELECT *
            FROM {table_name}
        )
        TO '{destination_sql}'
        (FORMAT PARQUET)
        """
    )

    row_count = connection.execute(
        f"SELECT COUNT(*) FROM {table_name}"
    ).fetchone()[0]

    manifest_rows.append(
        {
            "table_name": table_name,
            "file_name": filename,
            "rows": row_count,
            "size_mb": round(
                destination.stat().st_size / 1024 / 1024,
                2,
            ),
        }
    )

manifest = pd.DataFrame(manifest_rows)

manifest.to_csv(
    REPORTS_DIR / "powerbi_export_manifest.csv",
    index=False,
    encoding="utf-8-sig",
)

connection.close()

print("\n=== Power BI 导出清单 ===")
print(manifest.to_string(index=False))

print(f"\n导出目录：{EXPORT_DIR.resolve()}")