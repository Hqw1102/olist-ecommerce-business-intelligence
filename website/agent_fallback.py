import re
from typing import Any

from agent_tools import call_tool


SUPPORTED_EXAMPLES = [
    "整体经营表现怎么样？",
    "2018年3月 GMV 是多少？",
    "哪个州延迟率最高？",
    "高价值新客有多少客户？",
    "信用卡支付占比是多少？",
    "延迟 8 天以上的低分率是多少？",
    "查询订单 f175d67589e059cbbda956f10f0702e6",
]

METRIC_LABELS = {
    "gmv": "已送达 GMV",
    "orders": "已送达订单数",
    "aov": "平均客单价",
    "review_score": "平均评价分数",
    "low_review_rate": "低分评价率",
    "delivery_days": "平均配送天数",
    "late_delivery_rate": "延迟送达率",
}

PAYMENT_ALIASES = {
    "credit_card": "credit_card",
    "credit card": "credit_card",
    "信用卡": "credit_card",
    "boleto": "boleto",
    "票据": "boleto",
    "voucher": "voucher",
    "代金券": "voucher",
    "debit_card": "debit_card",
    "debit card": "debit_card",
    "借记卡": "debit_card",
}


def brl(value: float, compact: bool = True) -> str:
    if compact and abs(value) >= 1_000_000:
        return f"R$ {value / 1_000_000:.2f}M"
    if compact and abs(value) >= 1_000:
        return f"R$ {value / 1_000:.1f}K"
    return f"R$ {value:,.2f}"


def pct(value: float) -> str:
    return f"{value:.1%}"


def integer(value: float) -> str:
    return f"{int(value):,}"


def extract_month(question: str) -> tuple[int, int] | None:
    patterns = [
        r"(20\d{2})\s*[年./-]\s*(\d{1,2})\s*月?",
        r"(20\d{2})-(\d{1,2})",
    ]
    for pattern in patterns:
        match = re.search(pattern, question)
        if match:
            year = int(match.group(1))
            month = int(match.group(2))
            if 1 <= month <= 12:
                return year, month
    return None


def infer_metric(question: str) -> str | None:
    text = question.lower()
    if any(word in text for word in ["销售额", "成交额", "gmv"]):
        return "gmv"
    if any(word in text for word in ["客单价", "aov", "平均每单"]):
        return "aov"
    if any(word in text for word in ["延迟率", "迟到率", "超期率"]):
        return "late_delivery_rate"
    if any(word in text for word in ["低分率", "差评率", "低评分率"]):
        return "low_review_rate"
    if any(word in text for word in ["配送天数", "配送时间", "送达时间"]):
        return "delivery_days"
    if any(word in text for word in ["评分", "评价分数"]):
        return "review_score"
    if any(word in text for word in ["订单数", "订单量"]):
        return "orders"
    return None


def format_metric(metric: str, value: float) -> str:
    if metric in {"gmv", "aov"}:
        return brl(value, compact=metric == "gmv")
    if metric in {"low_review_rate", "late_delivery_rate"}:
        return pct(value)
    if metric == "orders":
        return integer(value)
    if metric == "delivery_days":
        return f"{value:.2f} 天"
    return f"{value:.2f}"


def fallback_result(
    intent: str,
    answer: str,
    tool_result: dict[str, Any],
    *,
    used_tools: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "mode": "fallback",
        "intent": intent,
        "answer": answer,
        "tool_result": tool_result,
        "used_tools": used_tools or [tool_result.get("tool", "")],
        "suggestions": SUPPORTED_EXAMPLES,
    }


def unsupported(question: str) -> dict[str, Any]:
    return {
        "mode": "fallback",
        "intent": "unsupported",
        "answer": (
            "当前问答支持经营 KPI、月度指标、客户分层、品类、卖家、"
            "州级配送、支付方式、延迟分桶、模型摘要和订单 ID 查询。"
            "请换一种更具体的问法。"
        ),
        "tool_result": None,
        "used_tools": [],
        "suggestions": SUPPORTED_EXAMPLES,
    }


def answer_without_llm(question: str) -> dict[str, Any]:
    text = question.strip()
    if not text:
        return unsupported(question)

    # 1. Exact order lookup must run before general analytics matching.
    order_match = re.search(r"\b([a-fA-F0-9]{32})\b", text)
    if order_match:
        tool_result = call_tool(
            "get_order_by_id",
            {"order_id": order_match.group(1).lower()},
        )
        if tool_result["ok"]:
            row = tool_result["rows"][0]
            late_text = "延迟" if row["is_late"] == 1 else "未延迟"
            risk_text = row.get("risk_band") or "无风险评分"
            answer = (
                f"订单 {row['order_id'][:8]}… 的购买日期为 "
                f"{row['purchase_date']}，订单状态为 {row['order_status']}。"
                f"商品 GMV 为 {brl(row['gmv'], compact=False)}，"
                f"实际配送 {row['delivery_days']} 天，结果为{late_text}；"
                f"风险等级为 {risk_text}。"
            )
            if row.get("primary_risk_reason"):
                answer += f" 主要风险因素：{row['primary_risk_reason']}。"
            return fallback_result("order_lookup", answer, tool_result)
        return fallback_result("order_lookup", tool_result["error"], tool_result)

    lowered = text.lower()

    # 2. Model summary.
    if any(
        word in lowered
        for word in ["模型", "roc-auc", "roc", "pr-auc", "lift", "召回率", "精准率"]
    ):
        tool_result = call_tool("get_model_summary", {})
        values = {
            row["metric"]: row["value"]
            for row in tool_result["rows"]
        }
        answer = (
            f"延迟风险模型的测试集 ROC-AUC 为 {values['roc_auc']:.3f}，"
            f"PR-AUC 为 {values['pr_auc']:.3f}。"
            f"前 10% 风险订单的 Recall 为 {values['top10_recall']:.1%}，"
            f"Precision 为 {values['top10_precision']:.1%}，"
            f"Lift 为 {values['top10_lift']:.2f}。"
            "模型适合辅助排序，不适合自动决策。"
        )
        return fallback_result("model_summary", answer, tool_result)

    # 3. Delivery bucket impact.
    if (
        ("延迟" in text or "晚" in text)
        and ("8" in text or "低分" in text or "差评" in text)
        and "州" not in text
    ):
        tool_result = call_tool("get_delivery_bucket_impact", {})
        rows = tool_result["rows"]
        target = next(
            (
                row
                for row in rows
                if "8" in row["delivery_label"]
            ),
            rows[-1],
        )
        answer = (
            f"{target['delivery_label']}的订单低分率为 "
            f"{target['low_review_rate']:.1%}，"
            f"平均评分为 {target['average_review_score']:.2f}。"
            "延迟越长，低分率越高；但这是关联关系，不代表严格因果。"
        )
        return fallback_result("delivery_impact", answer, tool_result)

    # 4. Payment questions.
    if "支付" in text or "分期" in text:
        payment_type = "all"
        for alias, code in PAYMENT_ALIASES.items():
            if alias in lowered:
                payment_type = code
                break
        tool_result = call_tool(
            "get_payment_performance",
            {"payment_type": payment_type},
        )
        rows = tool_result["rows"]
        if payment_type == "all":
            top = rows[0]
            answer = (
                f"已送达支付金额中，{top['payment_type_label']}占比最高，"
                f"约 {top['payment_share']:.1%}；"
                f"平均每单支付 {brl(top['average_order_payment'], compact=False)}，"
                f"平均分期 {top['average_installments']:.2f} 期。"
            )
        else:
            row = rows[0]
            answer = (
                f"{row['payment_type_label']}占已送达支付金额的 "
                f"{row['payment_share']:.1%}，"
                f"平均每单支付 {brl(row['average_order_payment'], compact=False)}，"
                f"平均分期 {row['average_installments']:.2f} 期。"
            )
        return fallback_result("payment", answer, tool_result)

    # 5. Customer segment questions.
    segment_terms = [
        ("高价值新客", "高价值新客"),
        ("高价值沉睡", "高价值沉睡客户"),
        ("低价值沉睡", "低价值沉睡客户"),
        ("高价值客户", "High-value new"),
        ("核心客户", "Champions"),
        ("忠诚客户", "Loyal / potential loyal"),
        ("流失风险", "At-risk repeat"),
        ("客户", "all"),
    ]
    if "客户" in text or "复购" in text:
        segment = "all"
        for phrase, alias in segment_terms:
            if phrase in text:
                segment = alias
                break
        tool_result = call_tool(
            "get_customer_segment",
            {"segment": segment},
        )
        rows = tool_result["rows"]
        if segment == "all":
            answer = (
                f"当前共有 {integer(sum(row['customers'] for row in rows))} 个"
                "已送达客户。高价值新客与高价值沉睡客户分别贡献 "
                f"{pct(next(row['gmv_share'] for row in rows if row['rfm_segment'] == 'High-value new'))} "
                f"和 {pct(next(row['gmv_share'] for row in rows if row['rfm_segment'] == 'Dormant high-value'))} "
                "的历史 GMV。"
            )
        else:
            row = rows[0]
            answer = (
                f"{row['rfm_segment']}共有 {integer(row['customers'])} 个客户，"
                f"占客户数 {row['customer_share']:.1%}，"
                f"贡献历史 GMV {row['gmv_share']:.1%}。"
                f"平均最近购买间隔 {row['average_recency_days']:.1f} 天。"
                f"建议动作：{row['recommended_action']}。"
            )
        return fallback_result("customer_segment", answer, tool_result)

    # 6. Sellers.
    if "卖家" in text or "seller" in lowered:
        state_match = re.search(r"\b(AC|AL|AM|AP|BA|CE|DF|ES|GO|MA|MG|MS|MT|PA|PB|PE|PI|PR|RJ|RN|RO|RR|RS|SC|SE|SP|TO)\b", text.upper())
        seller_state = state_match.group(1) if state_match else "all"
        tool_result = call_tool(
            "get_top_sellers",
            {"seller_state": seller_state, "top_n": 10},
        )
        top = tool_result["rows"][0]
        answer = (
            f"当前范围内 GMV 最高的卖家为 {top['seller_short_id']}"
            f"（{top['seller_state']}），"
            f"商品 GMV 为 {brl(top['delivered_gmv'])}，"
            f"占全平台 {top['gmv_share']:.2%}。"
            "卖家整体集中度较低，Top 10 卖家仅贡献约 13.3% GMV。"
        )
        return fallback_result("seller", answer, tool_result)

    # 7. State-level delivery and business metrics.
    state_match = re.search(
        r"\b(AC|AL|AM|AP|BA|CE|DF|ES|GO|MA|MG|MS|MT|PA|PB|PE|PI|PR|RJ|RN|RO|RR|RS|SC|SE|SP|TO)\b",
        text.upper(),
    )
    if "州" in text or state_match:
        state = state_match.group(1) if state_match else "all"
        if any(word in text for word in ["低分", "差评"]):
            sort_by = "low_review_rate"
        elif any(word in text for word in ["订单", "单量"]):
            sort_by = "orders"
        elif any(word in text for word in ["gmv", "销售额", "成交额"]):
            sort_by = "gmv"
        elif any(word in text for word in ["配送天数", "配送时间"]):
            sort_by = "delivery_days"
        else:
            sort_by = "late_rate"
        tool_result = call_tool(
            "get_state_performance",
            {
                "state": state,
                "sort_by": sort_by,
                "top_n": 10,
                "min_orders": (
                    500
                    if state == "all"
                    and sort_by
                    in {
                        "late_rate",
                        "low_review_rate",
                        "delivery_days",
                    }
                    else 0
                ),
            },
        )
        top = tool_result["rows"][0]
        if state == "all":
            label = {
                "late_rate": "延迟率最高",
                "low_review_rate": "低分率最高",
                "orders": "订单量最高",
                "gmv": "GMV 最高",
                "delivery_days": "平均配送天数最长",
            }[sort_by]
            answer = (
                f"{label}的州是 {top['customer_state']}："
                f"已送达订单 {integer(top['delivered_orders'])} 单，"
                f"GMV {brl(top['delivered_gmv'])}，"
                f"延迟率 {top['late_delivery_rate']:.1%}，"
                f"低分率 {top['low_review_rate']:.1%}。"
            )
            if sort_by in {
                "late_rate",
                "low_review_rate",
                "delivery_days",
            }:
                answer += " 排名仅包含至少 500 单的州，以减少小样本波动。"
        else:
            answer = (
                f"{top['customer_state']} 州已送达订单 "
                f"{integer(top['delivered_orders'])} 单，"
                f"平均配送 {top['average_delivery_days']:.2f} 天，"
                f"延迟率 {top['late_delivery_rate']:.1%}，"
                f"低分率 {top['low_review_rate']:.1%}。"
            )
        return fallback_result("state", answer, tool_result)

    # 8. Category questions.
    if any(word in text for word in ["品类", "类目", "category"]):
        tool_result = call_tool(
            "get_category_performance",
            {"category": "all", "top_n": 10},
        )
        top = tool_result["rows"][0]
        answer = (
            f"GMV 最高的品类是 {top['product_category']}，"
            f"已送达商品 GMV 为 {brl(top['delivered_gmv'])}，"
            f"占全部品类 {top['gmv_share']:.1%}。"
            "Top 10 品类合计贡献约 62.5% GMV。"
        )
        return fallback_result("category", answer, tool_result)

    # 9. Monthly comparison question.
    month = extract_month(text)
    metric = infer_metric(text)
    if metric and any(word in text for word in ["哪个月", "月度", "趋势", "每月"]):
        tool_result = call_tool(
            "get_monthly_metric",
            {"metric": metric},
        )
        rows = tool_result["rows"]
        if any(word in text for word in ["最高", "最大"]):
            target = max(rows, key=lambda row: row[metric])
            comparison = "最高"
        elif any(word in text for word in ["最低", "最小"]):
            target = min(rows, key=lambda row: row[metric])
            comparison = "最低"
        else:
            target = rows[-1]
            comparison = "最新月份"
        answer = (
            f"{METRIC_LABELS[metric]}的{comparison}月份是 "
            f"{target['order_month'][:7]}，数值为 "
            f"{format_metric(metric, target[metric])}。"
        )
        return fallback_result("monthly_trend", answer, tool_result)

    # 10. Explicit month + metric question.
    if month and metric:
        tool_result = call_tool(
            "get_monthly_metric",
            {"metric": metric},
        )
        year, month_number = month
        month_key = f"{year:04d}-{month_number:02d}"
        matched = [
            row
            for row in tool_result["rows"]
            if str(row["order_month"]).startswith(month_key)
        ]
        if not matched:
            return unsupported(question)
        row = matched[0]
        value = row[metric]
        tool_result["rows"] = [row]
        tool_result["row_count"] = 1
        tool_result["display_hint"] = "kpi"
        answer = (
            f"{year}年{month_number}月的{METRIC_LABELS[metric]}为 "
            f"{format_metric(metric, value)}。"
        )
        return fallback_result("monthly_metric", answer, tool_result)

    # 11. General overall question.
    if metric or any(
        word in text
        for word in ["整体", "经营", "kpi", "表现", "复购", "延迟", "低分"]
    ):
        tool_result = call_tool("get_overall_kpis", {})
        row = tool_result["rows"][0]
        if metric:
            answer = (
                f"分析期内{METRIC_LABELS[metric]}为 "
                f"{format_metric(metric, row[metric])}。"
            )
        else:
            answer = (
                f"分析期内已送达 GMV 为 {brl(row['delivered_gmv'])}，"
                f"已送达订单 {integer(row['delivered_orders'])} 单，"
                f"AOV 为 {brl(row['average_order_value'], compact=False)}，"
                f"复购客户率 {row['repeat_customer_rate']:.1%}，"
                f"延迟率 {row['late_delivery_rate']:.1%}，"
                f"低分率 {row['low_review_rate']:.1%}。"
            )
        return fallback_result("overall", answer, tool_result)

    return unsupported(question)


if __name__ == "__main__":
    for question in [
        "整体经营表现怎么样？",
        "2018年3月 GMV 是多少？",
        "哪个州延迟率最高？",
        "高价值新客有多少客户？",
        "信用卡支付占比是多少？",
        "延迟 8 天以上的低分率是多少？",
        "查询订单 f175d67589e059cbbda956f10f0702e6",
    ]:
        output = answer_without_llm(question)
        print(question, "=>", output["intent"], output["answer"])
