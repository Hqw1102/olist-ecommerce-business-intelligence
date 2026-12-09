from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)


# ------------------------------------------------------------
# 1. 读取特征
# ------------------------------------------------------------
connection = duckdb.connect("data/olist.duckdb", read_only=True)
data = connection.execute(
    """
    SELECT *
    FROM vw_late_delivery_features
    ORDER BY purchase_date, order_id
    """
).df()
connection.close()

train = data[data["dataset_split"] == "train"].copy()
test = data[data["dataset_split"] == "test"].copy()

target = "target_is_late"

categorical_features = [
    "customer_state",
    "dominant_seller_state",
    "dominant_product_category",
    "purchase_month",
    "purchase_day_of_week",
]

numeric_features = [
    "estimated_delivery_days",
    "item_lines",
    "sku_count",
    "seller_count",
    "category_count",
    "seller_state_count",
    "product_gmv",
    "freight_value",
    "freight_ratio",
    "average_item_price",
    "total_product_weight_g",
    "total_product_volume_cm3",
    "missing_dimension_item_lines",
    "is_cross_state_order",
    "cross_state_item_share",
    "purchase_hour",
    "is_weekend",
]

model_features = categorical_features + numeric_features

# 明确排除所有结果字段和标识字段
X_train = train[model_features]
y_train = train[target].astype(int)

X_test = test[model_features]
y_test = test[target].astype(int)


# ------------------------------------------------------------
# 2. 数据预处理
# ------------------------------------------------------------
numeric_transformer = Pipeline(
    steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]
)

categorical_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="constant", fill_value="Unknown"),
        ),
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=True,
            ),
        ),
    ]
)

preprocessor = ColumnTransformer(
    transformers=[
        ("numeric", numeric_transformer, numeric_features),
        ("categorical", categorical_transformer, categorical_features),
    ]
)


# ------------------------------------------------------------
# 3. 逻辑回归
# ------------------------------------------------------------
model = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "model",
            LogisticRegression(
                solver="lbfgs",
                max_iter=2000,
                class_weight=None,
                random_state=42,
            ),
        ),
    ]
)

model.fit(X_train, y_train)

test_probability = model.predict_proba(X_test)[:, 1]


# ------------------------------------------------------------
# 4. 模型整体指标
# ------------------------------------------------------------
roc_auc = roc_auc_score(y_test, test_probability)
pr_auc = average_precision_score(y_test, test_probability)
brier = brier_score_loss(y_test, test_probability)
test_log_loss = log_loss(y_test, test_probability)

metrics = pd.DataFrame(
    [
        ("train_orders", len(train)),
        ("test_orders", len(test)),
        ("train_late_rate", y_train.mean()),
        ("test_late_rate", y_test.mean()),
        ("roc_auc", roc_auc),
        ("pr_auc", pr_auc),
        ("brier_score", brier),
        ("log_loss", test_log_loss),
    ],
    columns=["metric", "value"],
)

print("\n=== 模型整体指标 ===")
print(metrics.to_string(index=False))


# ------------------------------------------------------------
# 5. 按业务干预容量评估
# ------------------------------------------------------------
def evaluate_capacity(alert_rate):
    threshold = np.quantile(
        test_probability,
        1 - alert_rate,
    )
    flagged = test_probability >= threshold

    flagged_count = int(flagged.sum())
    true_positive = int((flagged & (y_test == 1)).sum())
    false_positive = int((flagged & (y_test == 0)).sum())

    precision = (
        true_positive / flagged_count
        if flagged_count > 0
        else 0
    )
    recall = (
        true_positive / int(y_test.sum())
        if y_test.sum() > 0
        else 0
    )
    flagged_late_rate = (
        y_test[flagged].mean()
        if flagged_count > 0
        else 0
    )
    lift = (
        flagged_late_rate / y_test.mean()
        if y_test.mean() > 0
        else 0
    )

    return {
        "alert_rate": alert_rate,
        "threshold": threshold,
        "flagged_orders": flagged_count,
        "true_positive": true_positive,
        "false_positive": false_positive,
        "precision": precision,
        "recall": recall,
        "flagged_late_rate": flagged_late_rate,
        "lift": lift,
    }


capacity_results = pd.DataFrame(
    [
        evaluate_capacity(rate)
        for rate in [0.05, 0.10, 0.20, 0.30]
    ]
)

print("\n=== 按预警容量评估 ===")
print(capacity_results.round(4).to_string(index=False))


# ------------------------------------------------------------
# 6. 逻辑回归系数
# ------------------------------------------------------------
feature_names = (
    model.named_steps["preprocessor"]
    .get_feature_names_out()
)

coefficients = model.named_steps["model"].coef_[0]

coefficient_table = pd.DataFrame(
    {
        "feature": feature_names,
        "coefficient": coefficients,
    }
)

print("\n=== 增加延迟风险的 Top 20 特征 ===")
print(
    coefficient_table
    .sort_values("coefficient", ascending=False)
    .head(20)
    .round(4)
    .to_string(index=False)
)

print("\n=== 降低延迟风险的 Top 20 特征 ===")
print(
    coefficient_table
    .sort_values("coefficient", ascending=True)
    .head(20)
    .round(4)
    .to_string(index=False)
)


# ------------------------------------------------------------
# 7. 导出模型和评估结果
# ------------------------------------------------------------
models_dir = Path("models")
reports_dir = Path("reports")
models_dir.mkdir(exist_ok=True)
reports_dir.mkdir(exist_ok=True)

joblib.dump(
    model,
    models_dir / "late_delivery_logistic.joblib",
)

test_predictions = test[
    [
        "order_id",
        "dataset_split",
        "purchase_date",
        "customer_state",
        "dominant_seller_state",
        "dominant_product_category",
        "estimated_delivery_days",
        "target_is_late",
    ]
].copy()

test_predictions["late_delivery_probability"] = test_probability

metrics.to_csv(
    reports_dir / "logistic_delivery_metrics.csv",
    index=False,
    encoding="utf-8-sig",
)
capacity_results.to_csv(
    reports_dir / "logistic_delivery_capacity.csv",
    index=False,
    encoding="utf-8-sig",
)
coefficient_table.to_csv(
    reports_dir / "logistic_delivery_coefficients.csv",
    index=False,
    encoding="utf-8-sig",
)
test_predictions.to_csv(
    reports_dir / "logistic_delivery_test_predictions.csv",
    index=False,
    encoding="utf-8-sig",
)

print("\n模型已保存：models/late_delivery_logistic.joblib")
print("评估结果已保存到 reports 目录")