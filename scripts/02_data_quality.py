from pathlib import Path
import pandas as pd

root = Path("data/raw/olist")

orders = pd.read_csv(
    root / "olist_orders_dataset.csv",
    parse_dates=[
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
)
items = pd.read_csv(root / "olist_order_items_dataset.csv")
payments = pd.read_csv(root / "olist_order_payments_dataset.csv")
reviews = pd.read_csv(root / "olist_order_reviews_dataset.csv")
customers = pd.read_csv(root / "olist_customers_dataset.csv")
products = pd.read_csv(root / "olist_products_dataset.csv")
sellers = pd.read_csv(root / "olist_sellers_dataset.csv")

print("\n1. 主键重复检查")
key_checks = {
    "orders.order_id": orders.duplicated("order_id").sum(),
    "items.(order_id, order_item_id)": items.duplicated(
        ["order_id", "order_item_id"]
    ).sum(),
    "payments.(order_id, payment_sequential)": payments.duplicated(
        ["order_id", "payment_sequential"]
    ).sum(),
    "customers.customer_id": customers.duplicated("customer_id").sum(),
    "products.product_id": products.duplicated("product_id").sum(),
    "sellers.seller_id": sellers.duplicated("seller_id").sum(),
}
for name, count in key_checks.items():
    print(f"{name:<45} {count}")

print("\n2. 关键字段缺失")
print("orders.order_id 缺失:", orders["order_id"].isna().sum())
print("orders.customer_id 缺失:", orders["customer_id"].isna().sum())
print("items.order_id 缺失:", items["order_id"].isna().sum())
print("items.product_id 缺失:", items["product_id"].isna().sum())
print("items.seller_id 缺失:", items["seller_id"].isna().sum())

print("\n3. 外键覆盖率")
foreign_keys = {
    "items.order_id -> orders": items["order_id"].isin(orders["order_id"]).mean(),
    "items.product_id -> products": items["product_id"].isin(
        products["product_id"]
    ).mean(),
    "items.seller_id -> sellers": items["seller_id"].isin(
        sellers["seller_id"]
    ).mean(),
    "orders.customer_id -> customers": orders["customer_id"].isin(
        customers["customer_id"]
    ).mean(),
    "payments.order_id -> orders": payments["order_id"].isin(
        orders["order_id"]
    ).mean(),
}
for name, rate in foreign_keys.items():
    print(f"{name:<45} {rate:.4%}")

print("\n4. 无商品明细的订单")
without_items = orders.loc[~orders["order_id"].isin(items["order_id"])]
print("订单数:", len(without_items))
print(without_items["order_status"].value_counts().to_string())

print("\n5. 商品明细对应订单状态")
item_orders = (
    items[["order_id"]]
    .drop_duplicates()
    .merge(orders[["order_id", "order_status"]], on="order_id", how="left")
)
print(item_orders["order_status"].value_counts(dropna=False).to_string())

print("\n6. 各状态的配送日期完整性")
delivery_check = orders.groupby("order_status").agg(
    order_count=("order_id", "nunique"),
    missing_delivered=(
        "order_delivered_customer_date",
        lambda series: series.isna().sum(),
    ),
    earliest_purchase=("order_purchase_timestamp", "min"),
    latest_purchase=("order_purchase_timestamp", "max"),
)
print(delivery_check.to_string())

print("\n7. 金额有效性")
print("price <= 0 行数:", (items["price"] <= 0).sum())
print("freight_value < 0 行数:", (items["freight_value"] < 0).sum())

item_total = (
    items.assign(line_total=items["price"] + items["freight_value"])
    .groupby("order_id", as_index=False)["line_total"]
    .sum()
)
payment_total = (
    payments.groupby("order_id", as_index=False)["payment_value"]
    .sum()
)
recon = item_total.merge(payment_total, on="order_id", how="inner")
recon["difference"] = (recon["line_total"] - recon["payment_value"]).abs()
print("可对账订单数:", len(recon))
print("差异大于 0.01 的订单数:", (recon["difference"] > 0.01).sum())
print("差异中位数:", round(recon["difference"].median(), 4))

print("\n8. 客户身份映射")
customer_links = customers.groupby("customer_id")["customer_unique_id"].nunique()
print("一个 customer_id 对应多个 customer_unique_id 的数量:", (customer_links > 1).sum())
print("customer_unique_id 平均订单数:", round(len(customers) / customers["customer_unique_id"].nunique(), 3))

print("\n9. 评价粒度")
print("review_id 重复行数:", reviews["review_id"].duplicated().sum())
print("order_id 重复行数:", reviews["order_id"].duplicated().sum())
print("每个订单的评价记录数分布:")
print(reviews.groupby("order_id").size().value_counts().head(10).to_string())