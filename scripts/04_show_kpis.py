from pathlib import Path
import duckdb
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)

connection = duckdb.connect("data/olist.duckdb", read_only=False)

overall = connection.execute(
    "SELECT * FROM mart_overall_kpis"
).df()
monthly = connection.execute(
    "SELECT * FROM mart_monthly_kpis ORDER BY order_month"
).df()
status = connection.execute(
    "SELECT * FROM mart_order_status_summary"
).df()

print("\n整体 KPI")
print(overall.T.to_string(header=False))

print("\n月度 KPI")
print(monthly.to_string(index=False))

print("\n订单状态分布")
print(status.to_string(index=False))

reports_dir = Path("reports")
reports_dir.mkdir(exist_ok=True)
overall.to_csv(reports_dir / "overall_kpis.csv", index=False)
monthly.to_csv(reports_dir / "monthly_kpis.csv", index=False)
status.to_csv(reports_dir / "order_status_summary.csv", index=False)

connection.close()
print("\nCSV 已导出到 reports 目录")