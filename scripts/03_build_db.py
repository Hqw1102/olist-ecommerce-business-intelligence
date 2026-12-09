from pathlib import Path
import duckdb

DB_PATH = Path("data/olist.duckdb")
SQL_FILES = [
    Path("sql/01_staging.sql"),
    Path("sql/02_dimensions.sql"),
    Path("sql/03_facts.sql"),
    Path("sql/04_marts.sql"),
    Path("sql/05_diagnostics.sql"),
    Path("sql/06_core_bi.sql"),
    Path("sql/07_customer_rfm.sql"),
    Path("sql/08_delivery_features.sql"),
    Path("sql/09_model_validation_split.sql"),
    Path("sql/10_model_enhanced_features.sql"),
]
connection = duckdb.connect(str(DB_PATH))

for sql_file in SQL_FILES:
    print(f"执行 {sql_file} ...")
    connection.execute(sql_file.read_text(encoding="utf-8"))

print("\n已创建的表：")
tables = connection.execute("SHOW TABLES").fetchall()
for (table_name,) in tables:
    count = connection.execute(
        f'SELECT COUNT(*) FROM "{table_name}"'
    ).fetchone()[0]
    print(f"{table_name:<35} {count:>10,} 行")

connection.close()
print(f"\n数据库位置：{DB_PATH.resolve()}")