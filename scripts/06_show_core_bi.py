from pathlib import Path
import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)

connection = duckdb.connect("data/olist.duckdb", read_only=True)

queries = {
    "日期维度": """
        SELECT
            COUNT(*) AS date_rows,
            MIN(date_day) AS first_date,
            MAX(date_day) AS last_date
        FROM dim_date
    """,
    "地理维度覆盖": """
        SELECT
            COUNT(*) AS geolocation_rows,
            COUNT(DISTINCT c.customer_zip_code) AS customer_zip_codes,
            COUNT(DISTINCT CASE
                WHEN g.zip_code IS NOT NULL THEN c.customer_zip_code
            END) AS matched_customer_zip_codes,
            ROUND(
                COUNT(DISTINCT CASE
                    WHEN g.zip_code IS NOT NULL THEN c.customer_zip_code
                END)::DOUBLE
                / NULLIF(COUNT(DISTINCT c.customer_zip_code), 0),
                4
            ) AS customer_zip_match_rate
        FROM dim_customers AS c
        LEFT JOIN dim_geolocation AS g
            ON c.customer_zip_code = g.zip_code
    """,
    "支付方式维度": """
        SELECT *
        FROM dim_payment_type
        ORDER BY payment_type_key
    """,
    "支付事实表概况": """
        SELECT
            COUNT(*) AS payment_records,
            COUNT(DISTINCT order_id) AS orders,
            ROUND(SUM(payment_value), 2) AS payment_value,
            ROUND(AVG(payment_value), 2) AS average_payment_value,
            ROUND(AVG(payment_installments), 2) AS average_installments
        FROM fact_payments
    """,
    "支付方式表现": """
        SELECT
            payment_type_code,
            payment_type_label,
            COUNT(*) AS payment_records,
            COUNT(DISTINCT order_id) AS orders,
            ROUND(SUM(payment_value), 2) AS payment_value,
            ROUND(AVG(payment_value), 2) AS average_payment_value,
            ROUND(
                SUM(payment_value) / SUM(SUM(payment_value)) OVER (),
                4
            ) AS payment_value_share,
            ROUND(AVG(payment_installments), 2) AS average_installments
        FROM fact_payments
        GROUP BY payment_type_code, payment_type_label
        ORDER BY payment_value DESC
    """,
}

reports_dir = Path("reports")
reports_dir.mkdir(exist_ok=True)

for title, query in queries.items():
    result = connection.execute(query).df()
    print(f"\n=== {title} ===")
    print(result.to_string(index=False))

connection.close()