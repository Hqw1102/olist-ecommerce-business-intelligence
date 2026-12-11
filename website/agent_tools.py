import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data"

SEGMENT_ALIASES = {
    "champions": "Champions",
    "核心客户": "Champions",
    "loyal": "Loyal / potential loyal",
    "loyal / potential loyal": "Loyal / potential loyal",
    "忠诚/潜力客户": "Loyal / potential loyal",
    "potential loyalist": "Loyal / potential loyal",
    "high-value new": "High-value new",
    "high value new": "High-value new",
    "高价值新客": "High-value new",
    "recent promising": "Recent promising",
    "近期潜力客户": "Recent promising",
    "needs attention": "Needs attention",
    "需关注客户": "Needs attention",
    "at-risk repeat": "At-risk repeat",
    "at risk repeat": "At-risk repeat",
    "流失风险复购客": "At-risk repeat",
    "dormant high-value": "Dormant high-value",
    "dormant high value": "Dormant high-value",
    "高价值沉睡客户": "Dormant high-value",
    "dormant low-value": "Dormant low-value",
    "dormant low value": "Dormant low-value",
    "低价值沉睡客户": "Dormant low-value",
}

MONTHLY_METRICS = {
    "gmv": "delivered_gmv",
    "orders": "delivered_orders",
    "aov": "average_order_value",
    "review_score": "average_review_score",
    "low_review_rate": "low_review_rate",
    "delivery_days": "average_delivery_days",
    "late_delivery_rate": "late_delivery_rate",
}

STATE_SORT_COLUMNS = {
    "orders": "delivered_orders",
    "gmv": "delivered_gmv",
    "late_rate": "late_delivery_rate",
    "low_review_rate": "low_review_rate",
    "delivery_days": "average_delivery_days",
}


@lru_cache(maxsize=None)
def read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name)


@lru_cache(maxsize=1)
def order_data() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "order_agent.parquet")


def clamp_integer(value: Any, default: int = 10, maximum: int = 20) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return min(max(number, 1), maximum)


def records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(
        frame.to_json(
            orient="records",
            date_format="iso",
            force_ascii=False,
        )
    )


def result(
    tool: str,
    title: str,
    frame: pd.DataFrame,
    *,
    display_hint: str = "table",
    notes: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "ok": True,
        "tool": tool,
        "title": title,
        "display_hint": display_hint,
        "row_count": len(frame),
        "rows": records(frame),
        "notes": notes or [],
    }


def error(tool: str, message: str) -> dict[str, Any]:
    return {
        "ok": False,
        "tool": tool,
        "error": message,
    }


def get_overall_kpis() -> dict[str, Any]:
    frame = read_csv("overall_kpis.csv").copy()
    columns = [
        "delivered_gmv",
        "delivered_orders",
        "delivered_customers",
        "repeat_customers",
        "repeat_customer_rate",
        "average_order_value",
        "average_review_score",
        "low_review_rate",
        "average_delivery_days",
        "late_delivery_rate",
    ]
    return result(
        "get_overall_kpis",
        "整体经营指标",
        frame[columns],
        display_hint="kpi",
        notes=[
            "分析期为 2017-01 至 2018-08。",
            "GMV 和订单指标使用已送达口径。",
        ],
    )


def get_monthly_metric(metric: str) -> dict[str, Any]:
    metric_key = MONTHLY_METRICS.get(str(metric).strip().lower())
    if metric_key is None:
        return error(
            "get_monthly_metric",
            "Unsupported metric. Use one of: "
            + ", ".join(MONTHLY_METRICS),
        )

    frame = read_csv("monthly_kpis.csv")[["order_month", metric_key]].copy()
    frame = frame.rename(columns={metric_key: metric})
    return result(
        "get_monthly_metric",
        f"月度指标：{metric}",
        frame,
        display_hint="line",
        notes=["2018 年 8 月的配送结果可能受到数据截止影响。"],
    )


def get_customer_segment(segment: str) -> dict[str, Any]:
    frame = read_csv("customer_segments.csv").copy()
    normalized = str(segment).strip().lower()

    if normalized not in {"all", "全部", "全部客户"}:
        canonical = SEGMENT_ALIASES.get(normalized)
        if canonical is None:
            matches = frame[
                frame["rfm_segment"].str.lower() == normalized
            ]
            if matches.empty:
                return error(
                    "get_customer_segment",
                    "Unknown customer segment. Use an RFM segment name or 'all'.",
                )
        else:
            frame = frame[frame["rfm_segment"] == canonical]

    columns = [
        "rfm_segment",
        "customers",
        "customer_share",
        "segment_gmv",
        "gmv_share",
        "average_frequency",
        "average_recency_days",
        "average_customer_gmv",
        "repeat_customer_rate",
        "recommended_action",
    ]
    return result(
        "get_customer_segment",
        "客户分层",
        frame[columns],
        display_hint="table",
        notes=["客户快照日期为 2018-08-31。"],
    )


def get_category_performance(category: str, top_n: int = 10) -> dict[str, Any]:
    top_n = clamp_integer(top_n)
    frame = read_csv("category_performance.csv").copy()
    category_text = str(category).strip()

    if category_text.lower() not in {"all", "全部", "全部品类"}:
        frame = frame[
            frame["product_category"].str.contains(
                re.escape(category_text),
                case=False,
                na=False,
            )
        ]
        if frame.empty:
            return error(
                "get_category_performance",
                f"No category matched '{category_text}'.",
            )

    frame = frame.sort_values("delivered_gmv", ascending=False).head(top_n)
    columns = [
        "product_category",
        "delivered_orders",
        "item_lines",
        "seller_count",
        "delivered_gmv",
        "gmv_per_order",
        "gmv_share",
    ]
    return result(
        "get_category_performance",
        "品类表现",
        frame[columns],
        display_hint="bar",
        notes=["商品金额不含运费。"],
    )


def get_state_performance(
    state: str,
    sort_by: str = "late_rate",
    top_n: int = 10,
    min_orders: int = 0,
) -> dict[str, Any]:
    top_n = clamp_integer(top_n)
    try:
        min_orders = max(int(min_orders), 0)
    except (TypeError, ValueError):
        min_orders = 0
    sort_key = STATE_SORT_COLUMNS.get(str(sort_by).strip().lower())
    if sort_key is None:
        return error(
            "get_state_performance",
            "Unsupported sort_by. Use one of: "
            + ", ".join(STATE_SORT_COLUMNS),
        )

    frame = read_csv("state_performance.csv").copy()
    state_text = str(state).strip().upper()
    is_all_states = state_text in {"ALL", "全部", "全部州"}
    if is_all_states:
        frame = frame[frame["delivered_orders"] >= min_orders]
    else:
        frame = frame[frame["customer_state"] == state_text]
        if frame.empty:
            return error(
                "get_state_performance",
                f"No state matched '{state_text}'.",
            )

    frame = frame.sort_values(sort_key, ascending=False).head(top_n)
    columns = [
        "customer_state",
        "delivered_orders",
        "delivered_customers",
        "delivered_gmv",
        "average_order_value",
        "average_delivery_days",
        "late_delivery_rate",
        "average_review_score",
        "low_review_rate",
    ]
    return result(
        "get_state_performance",
        "州级经营与配送表现",
        frame[columns],
        display_hint="table",
        notes=[
            "州级指标使用客户收货州。",
            "低订单量州的比率可能波动较大。",
            (
                f"本次排名只比较至少 {min_orders:,} 单的州。"
                if is_all_states and min_orders > 0
                else "本次未设置州级最小订单量门槛。"
            ),
        ],
    )


def get_payment_performance(payment_type: str) -> dict[str, Any]:
    frame = read_csv("payment_performance.csv").copy()
    payment_text = str(payment_type).strip()

    if payment_text.lower() not in {"all", "全部", "全部支付方式"}:
        mask = (
            frame["payment_type_code"].str.contains(
                re.escape(payment_text),
                case=False,
                na=False,
            )
            | frame["payment_type_label"].str.contains(
                re.escape(payment_text),
                case=False,
                na=False,
            )
        )
        frame = frame[mask]
        if frame.empty:
            return error(
                "get_payment_performance",
                f"No payment type matched '{payment_text}'.",
            )

    frame = frame.sort_values("payment_value", ascending=False)
    columns = [
        "payment_type_code",
        "payment_type_label",
        "payment_records",
        "payment_orders",
        "payment_value",
        "payment_share",
        "average_order_payment",
        "average_installments",
    ]
    return result(
        "get_payment_performance",
        "支付方式表现",
        frame[columns],
        display_hint="table",
        notes=[
            "仅统计已送达订单。",
            "支付金额包含商品金额和运费，不等同于 GMV。",
        ],
    )


def get_delivery_bucket_impact() -> dict[str, Any]:
    frame = read_csv("delivery_sla_impact.csv").copy()
    labels = {
        "0 On time or early": "按时或提前",
        "1 Late 1-3 days": "延迟 1-3 天",
        "2 Late 4-7 days": "延迟 4-7 天",
        "3 Late 8+ days": "延迟 8 天以上",
    }
    frame["delivery_label"] = frame["delivery_status"].map(labels)
    columns = [
        "delivery_label",
        "delivered_orders",
        "order_share",
        "average_review_score",
        "low_review_rate",
    ]
    return result(
        "get_delivery_bucket_impact",
        "不同延迟时长的评价影响",
        frame[columns],
        display_hint="bar",
        notes=[
            "该结果展示关联关系，不代表严格的因果关系。",
            "低分指 1-2 星。",
        ],
    )


def get_top_sellers(seller_state: str, top_n: int = 10) -> dict[str, Any]:
    top_n = clamp_integer(top_n)
    frame = read_csv("top_sellers.csv").copy()
    state_text = str(seller_state).strip().upper()

    if state_text not in {"ALL", "全部", "全部州"}:
        frame = frame[frame["seller_state"] == state_text]
        if frame.empty:
            return error(
                "get_top_sellers",
                f"No seller state matched '{state_text}'.",
            )

    frame = frame.sort_values("delivered_gmv", ascending=False).head(top_n)
    columns = [
        "seller_short_id",
        "seller_state",
        "delivered_orders",
        "active_products",
        "item_lines",
        "delivered_gmv",
        "gmv_share",
    ]
    return result(
        "get_top_sellers",
        "Top 卖家",
        frame[columns],
        display_hint="table",
        notes=["卖家 ID 已在网站数据层中缩短展示。"],
    )


def get_order_by_id(order_id: str) -> dict[str, Any]:
    normalized = str(order_id).strip().lower()
    if not re.fullmatch(r"[a-f0-9]{32}", normalized):
        return error(
            "get_order_by_id",
            "Order ID must be a complete 32-character hexadecimal ID.",
        )

    frame = order_data()
    matched = frame[frame["order_id"] == normalized]
    if matched.empty:
        return error(
            "get_order_by_id",
            "Order was not found in the delivered-order analysis window.",
        )

    columns = [
        "order_id",
        "purchase_date",
        "order_status",
        "customer_state",
        "dominant_seller_state",
        "dominant_product_category",
        "gmv",
        "freight_total",
        "item_lines",
        "review_score",
        "delivery_days",
        "estimated_delivery_days",
        "delivery_vs_estimate_days",
        "is_late",
        "risk_band",
        "risk_percentile",
        "primary_risk_reason",
    ]
    return result(
        "get_order_by_id",
        "订单详情",
        matched[columns],
        display_hint="order",
        notes=["只返回脱敏订单数据，不返回客户姓名或联系方式。"],
    )


def get_model_summary() -> dict[str, Any]:
    metrics = read_csv("model_test_metrics.csv").set_index("metric")["value"]
    capacity = read_csv("model_test_capacity.csv")
    top_10 = capacity[
        (capacity["alert_rate"] - 0.10).abs() < 1e-9
    ].iloc[0]

    frame = pd.DataFrame(
        [
            {"metric": "test_orders", "value": metrics["test_orders"]},
            {"metric": "test_late_rate", "value": metrics["test_late_rate"]},
            {"metric": "roc_auc", "value": metrics["roc_auc"]},
            {"metric": "pr_auc", "value": metrics["pr_auc"]},
            {"metric": "top10_recall", "value": top_10["recall"]},
            {"metric": "top10_precision", "value": top_10["precision"]},
            {"metric": "top10_lift", "value": top_10["lift"]},
        ]
    )
    return result(
        "get_model_summary",
        "延迟风险模型摘要",
        frame,
        display_hint="kpi",
        notes=[
            "模型仅用于风险排序和人工排查。",
            "不能将原始分数解释为真实延迟概率。",
        ],
    )


TOOL_FUNCTIONS = {
    "get_overall_kpis": get_overall_kpis,
    "get_monthly_metric": get_monthly_metric,
    "get_customer_segment": get_customer_segment,
    "get_category_performance": get_category_performance,
    "get_state_performance": get_state_performance,
    "get_payment_performance": get_payment_performance,
    "get_delivery_bucket_impact": get_delivery_bucket_impact,
    "get_top_sellers": get_top_sellers,
    "get_order_by_id": get_order_by_id,
    "get_model_summary": get_model_summary,
}


def object_schema(
    properties: dict[str, Any],
) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


TOOL_SPECS = [
    {
        "type": "function",
        "name": "get_overall_kpis",
        "description": (
            "Return overall delivered GMV, order, customer, review and "
            "delivery KPIs for the fixed analysis period."
        ),
        "strict": True,
        "parameters": object_schema({}),
    },
    {
        "type": "function",
        "name": "get_monthly_metric",
        "description": (
            "Return a monthly time series for one supported ecommerce KPI."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "metric": {
                    "type": "string",
                    "enum": list(MONTHLY_METRICS),
                    "description": "The KPI to return by month.",
                }
            }
        ),
    },
    {
        "type": "function",
        "name": "get_customer_segment",
        "description": (
            "Return RFM customer segment size, historical GMV contribution, "
            "recency and recommended action."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "segment": {
                    "type": "string",
                    "description": (
                        "RFM segment name, Chinese segment label, or 'all'."
                    ),
                }
            }
        ),
    },
    {
        "type": "function",
        "name": "get_category_performance",
        "description": (
            "Return delivered item GMV, orders and share for product "
            "categories."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "category": {
                    "type": "string",
                    "description": "Category text to match, or 'all'.",
                },
                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Maximum number of rows.",
                },
                "min_orders": {
                    "type": "integer",
                    "minimum": 0,
                    "description": (
                        "Minimum delivered orders required when ranking "
                        "states. Use 0 for no threshold."
                    ),
                },
            }
        ),
    },
    {
        "type": "function",
        "name": "get_state_performance",
        "description": (
            "Return order, GMV, delivery and review metrics by Brazilian "
            "customer state."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "state": {
                    "type": "string",
                    "description": "Two-letter state code, or 'all'.",
                },
                "sort_by": {
                    "type": "string",
                    "enum": list(STATE_SORT_COLUMNS),
                    "description": "Metric used for descending sorting.",
                },
                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Maximum number of rows.",
                },
            }
        ),
    },
    {
        "type": "function",
        "name": "get_payment_performance",
        "description": (
            "Return delivered-order payment value, installment and order "
            "metrics by payment type."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "payment_type": {
                    "type": "string",
                    "description": (
                        "Payment code or label such as credit_card, "
                        "boleto, voucher, debit_card, or 'all'."
                    ),
                }
            }
        ),
    },
    {
        "type": "function",
        "name": "get_delivery_bucket_impact",
        "description": (
            "Return order counts, average review scores and low-review "
            "rates by delivery delay bucket."
        ),
        "strict": True,
        "parameters": object_schema({}),
    },
    {
        "type": "function",
        "name": "get_top_sellers",
        "description": (
            "Return top sellers by delivered item GMV, optionally filtered "
            "by seller state."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "seller_state": {
                    "type": "string",
                    "description": "Two-letter state code, or 'all'.",
                },
                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Maximum number of rows.",
                },
            }
        ),
    },
    {
        "type": "function",
        "name": "get_order_by_id",
        "description": (
            "Return one anonymized order by its complete 32-character "
            "hexadecimal order ID."
        ),
        "strict": True,
        "parameters": object_schema(
            {
                "order_id": {
                    "type": "string",
                    "description": "Complete 32-character order ID.",
                }
            }
        ),
    },
    {
        "type": "function",
        "name": "get_model_summary",
        "description": (
            "Return late-delivery model test metrics and top-decile "
            "alert-capacity results."
        ),
        "strict": True,
        "parameters": object_schema({}),
    },
]


def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    function = TOOL_FUNCTIONS.get(name)
    if function is None:
        return error(name, "Unknown tool.")

    try:
        return function(**arguments)
    except TypeError as exc:
        return error(name, f"Invalid tool arguments: {exc}")
    except Exception as exc:
        return error(name, f"Tool execution failed: {exc}")


if __name__ == "__main__":
    examples = [
        ("get_overall_kpis", {}),
        ("get_monthly_metric", {"metric": "late_delivery_rate"}),
        ("get_customer_segment", {"segment": "高价值新客"}),
        (
            "get_category_performance",
            {"category": "health", "top_n": 3},
        ),
        (
            "get_state_performance",
            {
                "state": "all",
                "sort_by": "late_rate",
                "top_n": 5,
                "min_orders": 500,
            },
        ),
        ("get_payment_performance", {"payment_type": "all"}),
        (
            "get_top_sellers",
            {"seller_state": "SP", "top_n": 3},
        ),
        (
            "get_order_by_id",
            {
                "order_id": (
                    "f175d67589e059cbbda956f10f0702e6"
                )
            },
        ),
        ("get_model_summary", {}),
    ]

    for tool_name, tool_args in examples:
        output = call_tool(tool_name, tool_args)
        print(
            tool_name,
            "ok=",
            output["ok"],
            "rows=",
            output.get("row_count", 0),
        )
