from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parent
DATA_DIR = APP_DIR / "data"
ASSETS_DIR = APP_DIR / "assets"
PDF_PATH = PROJECT_ROOT / "powerbi/olist_ecommerce_analytics.pdf"

COLORS = {
    "teal": "#0F766E",
    "blue": "#4B9CC4",
    "mint": "#6CC5B0",
    "coral": "#E8836B",
    "amber": "#D9AC5A",
    "purple": "#8C82C9",
    "slate": "#61736D",
    "gray": "#B7C5C0",
}

SEGMENT_LABELS = {
    "Champions": "核心客户",
    "Loyal / potential loyal": "忠诚/潜力客户",
    "High-value new": "高价值新客",
    "Recent promising": "近期潜力客户",
    "Needs attention": "需关注客户",
    "At-risk repeat": "流失风险复购客",
    "Dormant high-value": "高价值沉睡客户",
    "Dormant low-value": "低价值沉睡客户",
}

DELIVERY_LABELS = {
    "0 On time or early": "按时或提前",
    "1 Late 1-3 days": "延迟 1—3 天",
    "2 Late 4-7 days": "延迟 4—7 天",
    "3 Late 8+ days": "延迟 8 天以上",
}


st.set_page_config(
    page_title="Olist Commerce Lens",
    page_icon="O",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    f"<style>{(ASSETS_DIR / 'style.css').read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)


@st.cache_data
def read_csv(name: str) -> pd.DataFrame:
    path = DATA_DIR / name
    if not path.exists():
        raise FileNotFoundError(
            f"缺少网站数据文件：{path}. "
            "请先运行 python scripts/13_export_website_data.py"
        )
    return pd.read_csv(path)


@st.cache_data
def overall_kpis() -> pd.Series:
    return read_csv("overall_kpis.csv").iloc[0]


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


def render_kpis(items: list[tuple[str, str, str]]) -> None:
    cards = "".join(
        (
            '<div class="olist-kpi">'
            f'<div class="olist-kpi-label">{escape(label)}</div>'
            f'<div class="olist-kpi-value">{escape(value)}</div>'
            f'<div class="olist-kpi-note">{escape(note)}</div>'
            "</div>"
        )
        for label, value, note in items
    )
    st.markdown(
        f'<div class="olist-kpi-grid">{cards}</div>',
        unsafe_allow_html=True,
    )


def page_intro(title: str, subtitle: str) -> None:
    st.markdown(
        (
            '<div class="olist-page-intro">'
            f"<h2>{escape(title)}</h2>"
            f"<p>{escape(subtitle)}</p>"
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def insight(text: str) -> None:
    st.markdown(
        f'<div class="olist-insight">{text}</div>',
        unsafe_allow_html=True,
    )


def section_title(text: str) -> None:
    st.markdown(
        f'<div class="olist-section-title">{escape(text)}</div>',
        unsafe_allow_html=True,
    )


def polish_figure(
    figure: go.Figure,
    height: int = 360,
    show_legend: bool = False,
) -> go.Figure:
    figure.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=36, b=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Segoe UI, Microsoft YaHei",
            color=COLORS["slate"],
            size=12,
        ),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            title=None,
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#DDE9E5",
            font=dict(color="#243731"),
        ),
    )
    figure.update_xaxes(
        showgrid=False,
        linecolor="#DDE9E5",
        tickfont=dict(color=COLORS["slate"]),
    )
    figure.update_yaxes(
        gridcolor="#E8F0ED",
        zeroline=False,
        linecolor="#DDE9E5",
        tickfont=dict(color=COLORS["slate"]),
    )
    return figure


def monthly_kpis_frame() -> pd.DataFrame:
    frame = read_csv("monthly_kpis.csv")
    frame["order_month"] = pd.to_datetime(frame["order_month"])
    return frame


def page_overview() -> None:
    kpis = overall_kpis()
    monthly = monthly_kpis_frame()
    categories = read_csv("category_performance.csv").head(10)
    statuses = read_csv("order_status_summary.csv")
    states = read_csv("state_performance.csv").head(10)

    st.markdown(
        """
        <div class="olist-hero">
          <div class="olist-eyebrow">Olist Commerce Lens</div>
          <h1>从交易数据，看懂增长与客户体验。</h1>
          <p>
            基于约 10 万笔巴西电商订单，连接经营表现、客户价值、商品供给、
            配送体验与支付行为。
          </p>
          <div class="olist-badge-row">
            <span class="olist-badge">DuckDB + SQL</span>
            <span class="olist-badge">RFM</span>
            <span class="olist-badge">Power BI 风格</span>
            <span class="olist-badge">2017—2018</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_kpis(
        [
            ("已送达 GMV", brl(kpis["delivered_gmv"]), "不含运费"),
            ("已送达订单", integer(kpis["delivered_orders"]), "分析期订单"),
            ("平均客单价", brl(kpis["average_order_value"]), "AOV"),
            ("复购客户率", pct(kpis["repeat_customer_rate"]), "客户留存是主要机会"),
            ("低分评价率", pct(kpis["low_review_rate"]), "1—2 星"),
            ("延迟送达率", pct(kpis["late_delivery_rate"]), "按预计送达日期"),
        ]
    )

    left, right = st.columns(2, gap="large")
    with left:
        section_title("月度 GMV 趋势")
        gmv_figure = go.Figure(
            go.Scatter(
                x=monthly["order_month"],
                y=monthly["delivered_gmv"],
                mode="lines",
                line=dict(color=COLORS["teal"], width=3),
                fill="tozeroy",
                fillcolor="rgba(15,118,110,0.08)",
                hovertemplate="%{x|%Y-%m}<br>GMV：R$ %{y:,.0f}<extra></extra>",
            )
        )
        gmv_figure.update_yaxes(tickprefix="R$ ", tickformat="~s")
        st.plotly_chart(
            polish_figure(gmv_figure, height=340),
            width="stretch",
            config={"displayModeBar": False},
        )

    with right:
        section_title("月度订单趋势")
        orders_figure = go.Figure(
            go.Scatter(
                x=monthly["order_month"],
                y=monthly["delivered_orders"],
                mode="lines",
                line=dict(color=COLORS["blue"], width=3),
                fill="tozeroy",
                fillcolor="rgba(75,156,196,0.08)",
                hovertemplate="%{x|%Y-%m}<br>订单：%{y:,.0f}<extra></extra>",
            )
        )
        st.plotly_chart(
            polish_figure(orders_figure, height=340),
            width="stretch",
            config={"displayModeBar": False},
        )

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        section_title("品类 GMV Top 10")
        category_figure = px.bar(
            categories.sort_values("delivered_gmv"),
            x="delivered_gmv",
            y="product_category",
            orientation="h",
            color_discrete_sequence=[COLORS["teal"]],
            labels={
                "delivered_gmv": "已送达 GMV",
                "product_category": "",
            },
            hover_data={
                "gmv_share": ":.1%",
                "delivered_orders": ":,.0f",
            },
        )
        category_figure.update_traces(
            hovertemplate=(
                "%{y}<br>GMV：R$ %{x:,.0f}<br>"
                "GMV 占比：%{customdata[0]:.1%}<br>"
                "订单：%{customdata[1]:,.0f}<extra></extra>"
            )
        )
        category_figure.update_xaxes(tickprefix="R$ ", tickformat="~s")
        st.plotly_chart(
            polish_figure(category_figure, height=390),
            width="stretch",
            config={"displayModeBar": False},
        )

    with right:
        section_title("订单状态")
        status_figure = px.pie(
            statuses,
            names="order_status",
            values="order_count",
            hole=0.62,
            color_discrete_sequence=[
                COLORS["teal"],
                COLORS["blue"],
                COLORS["mint"],
                COLORS["coral"],
                COLORS["amber"],
                COLORS["purple"],
                COLORS["slate"],
                COLORS["gray"],
            ],
        )
        status_figure.update_traces(
            textinfo="percent",
            textposition="inside",
            hovertemplate="%{label}<br>%{value:,.0f} 单<extra></extra>",
        )
        st.plotly_chart(
            polish_figure(status_figure, height=390, show_legend=True),
            width="stretch",
            config={"displayModeBar": False},
        )

    section_title("州级经营表现")
    state_display = states[
        [
            "customer_state",
            "delivered_orders",
            "delivered_gmv",
            "average_order_value",
            "late_delivery_rate",
            "low_review_rate",
        ]
    ].copy()
    state_display.columns = [
        "州",
        "已送达订单",
        "GMV",
        "AOV",
        "延迟率",
        "低分率",
    ]
    state_display["延迟率"] = state_display["延迟率"] * 100
    state_display["低分率"] = state_display["低分率"] * 100
    st.dataframe(
        state_display,
        hide_index=True,
        width="stretch",
        column_config={
            "GMV": st.column_config.NumberColumn(format="R$ %.0f"),
            "AOV": st.column_config.NumberColumn(format="R$ %.2f"),
            "延迟率": st.column_config.ProgressColumn(
                min_value=0,
                max_value=25,
                format="%.1f%%",
            ),
            "低分率": st.column_config.ProgressColumn(
                min_value=0,
                max_value=25,
                format="%.1f%%",
            ),
        },
    )

    insight(
        "<strong>经营判断：</strong>"
        "订单规模持续增长，但复购率只有约 3%。"
        "客户留存和配送体验，是比单纯扩大订单量更重要的下一阶段增长杠杆。"
    )


def page_customers() -> None:
    segments = read_csv("customer_segments.csv")
    segments["segment_label"] = segments["rfm_segment"].map(SEGMENT_LABELS)
    kpis = overall_kpis()

    page_intro(
        "客户价值",
        "基于 2018-08-31 固定快照的 RFM 分层，观察客户人数、历史 GMV 贡献和运营优先级。",
    )

    high_value_new = segments.loc[
        segments["rfm_segment"] == "High-value new"
    ].iloc[0]
    dormant_high = segments.loc[
        segments["rfm_segment"] == "Dormant high-value"
    ].iloc[0]

    render_kpis(
        [
            ("RFM 客户数", integer(segments["customers"].sum()), "已送达客户快照"),
            ("复购客户率", pct(kpis["repeat_customer_rate"]), "仅约 3%"),
            ("高价值新客", integer(high_value_new["customers"]), pct(high_value_new["gmv_share"]) + " GMV"),
            ("高价值沉睡", integer(dormant_high["customers"]), pct(dormant_high["gmv_share"]) + " GMV"),
        ]
    )

    section_title("客户价值气泡图")
    bubble = px.scatter(
        segments,
        x="customer_share",
        y="gmv_share",
        size="customers",
        color="segment_label",
        text="segment_label",
        hover_name="segment_label",
        hover_data={
            "customers": ":,.0f",
            "customer_share": ":.1%",
            "gmv_share": ":.1%",
            "average_customer_gmv": ":.2f",
            "average_recency_days": ":.1f",
            "repeat_customer_rate": ":.1%",
            "segment_label": False,
        },
        color_discrete_sequence=[
            COLORS["teal"],
            COLORS["mint"],
            COLORS["blue"],
            COLORS["purple"],
            COLORS["amber"],
            COLORS["coral"],
            "#D95F5F",
            COLORS["gray"],
        ],
        size_max=55,
    )
    bubble.update_traces(
        textposition="top center",
        marker=dict(line=dict(color="#FFFFFF", width=1)),
    )
    bubble.update_xaxes(tickformat=".0%", title="客户人数占比")
    bubble.update_yaxes(tickformat=".0%", title="历史 GMV 占比")
    st.plotly_chart(
        polish_figure(bubble, height=500),
        width="stretch",
        config={"displayModeBar": False},
    )

    left, right = st.columns(2, gap="large")
    with left:
        section_title("客户分层 GMV 贡献")
        gmv_bar = px.bar(
            segments.sort_values("gmv_share"),
            x="gmv_share",
            y="segment_label",
            orientation="h",
            color_discrete_sequence=[COLORS["teal"]],
        )
        gmv_bar.update_traces(
            hovertemplate="%{y}<br>GMV 占比：%{x:.1%}<extra></extra>"
        )
        gmv_bar.update_xaxes(tickformat=".0%", title="GMV 占比")
        gmv_bar.update_yaxes(title="")
        st.plotly_chart(
            polish_figure(gmv_bar, height=410),
            width="stretch",
            config={"displayModeBar": False},
        )
    with right:
        section_title("客户分层人数")
        customer_bar = px.bar(
            segments.sort_values("customer_share"),
            x="customer_share",
            y="segment_label",
            orientation="h",
            color_discrete_sequence=[COLORS["blue"]],
        )
        customer_bar.update_traces(
            hovertemplate="%{y}<br>客户占比：%{x:.1%}<extra></extra>"
        )
        customer_bar.update_xaxes(tickformat=".0%", title="客户占比")
        customer_bar.update_yaxes(title="")
        st.plotly_chart(
            polish_figure(customer_bar, height=410),
            width="stretch",
            config={"displayModeBar": False},
        )

    section_title("客户分层与行动建议")
    customer_table = segments[
        [
            "segment_label",
            "customers",
            "customer_share",
            "gmv_share",
            "average_recency_days",
            "repeat_customer_rate",
            "recommended_action",
        ]
    ].copy()
    customer_table.columns = [
        "客户分层",
        "客户数",
        "客户占比",
        "GMV 占比",
        "平均 Recency（天）",
        "复购率",
        "建议动作",
    ]
    customer_table["客户占比"] = customer_table["客户占比"] * 100
    customer_table["GMV 占比"] = customer_table["GMV 占比"] * 100
    customer_table["复购率"] = customer_table["复购率"] * 100
    st.dataframe(
        customer_table,
        hide_index=True,
        width="stretch",
        column_config={
            "客户占比": st.column_config.ProgressColumn(
                min_value=0,
                max_value=40,
                format="%.1f%%",
            ),
            "GMV 占比": st.column_config.ProgressColumn(
                min_value=0,
                max_value=45,
                format="%.1f%%",
            ),
            "复购率": st.column_config.NumberColumn(format="%.0f%%"),
            "平均 Recency（天）": st.column_config.NumberColumn(format="%.1f"),
        },
    )

    insight(
        "<strong>关键机会：</strong>"
        "高价值新客占客户数约 15.7%，却贡献 29.7% 历史 GMV；"
        "高价值沉睡客户贡献 41.4% 历史 GMV。"
        "前者需要第二次购买转化，后者需要精准召回。"
    )


def page_products_sellers() -> None:
    kpis = read_csv("product_seller_kpis.csv").iloc[0]
    categories = read_csv("category_performance.csv").head(15)
    seller_states = read_csv("seller_state_performance.csv").head(10)
    sellers = read_csv("top_sellers.csv").head(12)

    page_intro(
        "商品与卖家",
        "从品类、卖家州和头部卖家三个角度理解供给结构。商品金额不含运费。",
    )

    render_kpis(
        [
            ("商品成交 GMV", brl(kpis["delivered_item_gmv"]), "不含运费"),
            ("商品明细行", integer(kpis["delivered_item_lines"]), "一行一个订单商品"),
            ("活跃商品", integer(kpis["active_products"]), "已送达订单中"),
            ("活跃卖家", integer(kpis["active_sellers"]), "已送达订单中"),
            ("平均商品价格", brl(kpis["average_item_price"], compact=False), "单商品价格"),
            ("Top 10 卖家占比", pct(kpis["top10_seller_gmv_share"]), "供给高度分散"),
        ]
    )

    left, right = st.columns([1.4, 1], gap="large")
    with left:
        section_title("品类 GMV Top 15")
        category_bar = px.bar(
            categories.sort_values("delivered_gmv"),
            x="delivered_gmv",
            y="product_category",
            orientation="h",
            color_discrete_sequence=[COLORS["teal"]],
        )
        category_bar.update_traces(
            hovertemplate=(
                "%{y}<br>GMV：R$ %{x:,.0f}"
                "<br>订单：%{customdata[0]:,.0f}"
                "<br>GMV 占比：%{customdata[1]:.1%}<extra></extra>"
            ),
            customdata=categories.sort_values("delivered_gmv")[
                ["delivered_orders", "gmv_share"]
            ].to_numpy(),
        )
        category_bar.update_xaxes(tickprefix="R$ ", tickformat="~s", title="")
        category_bar.update_yaxes(title="")
        st.plotly_chart(
            polish_figure(category_bar, height=520),
            width="stretch",
            config={"displayModeBar": False},
        )
    with right:
        section_title("卖家州 GMV")
        state_bar = px.bar(
            seller_states.sort_values("delivered_gmv"),
            x="delivered_gmv",
            y="seller_state",
            orientation="h",
            color_discrete_sequence=[COLORS["blue"]],
        )
        state_bar.update_traces(
            hovertemplate=(
                "%{y}<br>GMV：R$ %{x:,.0f}"
                "<br>GMV 占比：%{customdata[0]:.1%}"
                "<br>活跃卖家：%{customdata[1]:,.0f}<extra></extra>"
            ),
            customdata=seller_states.sort_values("delivered_gmv")[
                ["gmv_share", "active_sellers"]
            ].to_numpy(),
        )
        state_bar.update_xaxes(tickprefix="R$ ", tickformat="~s", title="")
        state_bar.update_yaxes(title="")
        st.plotly_chart(
            polish_figure(state_bar, height=520),
            width="stretch",
            config={"displayModeBar": False},
        )

    section_title("Top 12 卖家")
    seller_table = sellers[
        [
            "seller_short_id",
            "seller_state",
            "delivered_orders",
            "active_products",
            "delivered_gmv",
            "gmv_share",
        ]
    ].copy()
    seller_table.columns = [
        "卖家",
        "州",
        "订单数",
        "商品数",
        "GMV",
        "GMV 占比",
    ]
    seller_table["GMV 占比"] = seller_table["GMV 占比"] * 100
    st.dataframe(
        seller_table,
        hide_index=True,
        width="stretch",
        column_config={
            "GMV": st.column_config.NumberColumn(format="R$ %.0f"),
            "GMV 占比": st.column_config.ProgressColumn(
                min_value=0,
                max_value=2,
                format="%.2f%%",
            ),
        },
    )

    insight(
        "<strong>供给结构：</strong>"
        "Top 10 品类贡献约 62.5% GMV，卖家之间却非常分散："
        "Top 10 卖家仅贡献约 13.3%。SP 州卖家贡献约 64.4% GMV，"
        "体现的是地域集中，而不是少数卖家垄断。"
    )


def page_delivery() -> None:
    monthly = monthly_kpis_frame()
    impact = read_csv("delivery_sla_impact.csv")
    impact["delivery_label"] = impact["delivery_status"].map(DELIVERY_LABELS)
    kpis = overall_kpis()
    states = read_csv("state_performance.csv").sort_values(
        "delivered_orders",
        ascending=False,
    ).head(12)

    page_intro(
        "配送与满意度",
        "比较配送时效与低分评价。数据展示关联关系，不代表严格的因果关系。",
    )

    render_kpis(
        [
            ("平均配送天数", f"{kpis['average_delivery_days']:.2f}", "下单至签收"),
            ("延迟送达率", pct(kpis["late_delivery_rate"]), "按预计日期"),
            ("平均评价分数", f"{kpis['average_review_score']:.2f}", "满分 5 分"),
            ("低分评价率", pct(kpis["low_review_rate"]), "1—2 星"),
        ]
    )

    left, right = st.columns([1, 1.25], gap="large")
    with left:
        section_title("不同延迟时长的低分率")
        impact_figure = px.bar(
            impact,
            x="low_review_rate",
            y="delivery_label",
            orientation="h",
            color="low_review_rate",
            color_continuous_scale=[
                [0, COLORS["mint"]],
                [0.45, COLORS["amber"]],
                [1, "#D95F5F"],
            ],
            text="low_review_rate",
        )
        impact_figure.update_traces(
            texttemplate="%{text:.1%}",
            textposition="outside",
            hovertemplate=(
                "%{y}<br>低分率：%{x:.1%}"
                "<br>订单：%{customdata[0]:,.0f}<extra></extra>"
            ),
            customdata=impact[["delivered_orders"]].to_numpy(),
        )
        impact_figure.update_xaxes(tickformat=".0%", range=[0, 0.9], title="")
        impact_figure.update_yaxes(title="")
        impact_figure.update_coloraxes(showscale=False)
        st.plotly_chart(
            polish_figure(impact_figure, height=420),
            width="stretch",
            config={"displayModeBar": False},
        )

    with right:
        section_title("月度延迟率与低分率")
        trend = go.Figure()
        trend.add_trace(
            go.Scatter(
                x=monthly["order_month"],
                y=monthly["late_delivery_rate"],
                mode="lines+markers",
                name="延迟率",
                line=dict(color=COLORS["coral"], width=2.5),
                marker=dict(size=5),
                hovertemplate="%{x|%Y-%m}<br>延迟率：%{y:.1%}<extra></extra>",
            )
        )
        trend.add_trace(
            go.Scatter(
                x=monthly["order_month"],
                y=monthly["low_review_rate"],
                mode="lines+markers",
                name="低分率",
                line=dict(color=COLORS["purple"], width=2.5),
                marker=dict(size=5),
                hovertemplate="%{x|%Y-%m}<br>低分率：%{y:.1%}<extra></extra>",
            )
        )
        trend.update_yaxes(tickformat=".0%", title="")
        trend.update_xaxes(title="")
        st.plotly_chart(
            polish_figure(trend, height=420, show_legend=True),
            width="stretch",
            config={"displayModeBar": False},
        )

    section_title("高订单量州的配送表现")
    state_table = states[
        [
            "customer_state",
            "delivered_orders",
            "average_delivery_days",
            "late_delivery_rate",
            "average_review_score",
            "low_review_rate",
        ]
    ].copy()
    state_table.columns = [
        "州",
        "已送达订单",
        "平均配送天数",
        "延迟率",
        "平均评分",
        "低分率",
    ]
    state_table["延迟率"] = state_table["延迟率"] * 100
    state_table["低分率"] = state_table["低分率"] * 100
    st.dataframe(
        state_table,
        hide_index=True,
        width="stretch",
        column_config={
            "平均配送天数": st.column_config.NumberColumn(format="%.2f"),
            "平均评分": st.column_config.NumberColumn(format="%.2f"),
            "延迟率": st.column_config.ProgressColumn(
                min_value=0,
                max_value=20,
                format="%.1f%%",
            ),
            "低分率": st.column_config.ProgressColumn(
                min_value=0,
                max_value=22,
                format="%.1f%%",
            ),
        },
    )

    insight(
        "<strong>配送洞察：</strong>"
        "延迟 8 天以上的订单低分率接近 80%，平均评分约 1.70。"
        "运营上应把 8 天以上长尾延迟作为独立监控指标，并优先排查 RJ、BA、CE 和 MA。"
    )


def page_payments() -> None:
    payment = read_csv("payment_performance.csv")
    payment_kpis = read_csv("payment_kpis.csv").iloc[0]
    total_value = payment_kpis["delivered_payment_value"]
    total_orders = payment_kpis["delivered_payment_orders"]
    credit_share = payment.loc[
        payment["payment_type_code"] == "credit_card",
        "payment_share",
    ].iloc[0]

    page_intro(
        "支付方式",
        "仅统计已送达订单。支付金额包含商品金额与运费，不等同于 GMV。",
    )

    render_kpis(
        [
            ("已送达支付额", brl(total_value), "含运费"),
            ("支付订单", integer(total_orders), "不同订单数"),
            ("平均每单支付", brl(total_value / total_orders, compact=False), "按订单汇总"),
            ("信用卡占比", pct(credit_share), "支付金额口径"),
            ("平均分期数", f"{payment_kpis['average_installments']:.2f}", "全部支付记录"),
        ]
    )

    left, right = st.columns([1, 1.25], gap="large")
    with left:
        section_title("支付金额结构")
        pie = px.pie(
            payment,
            names="payment_type_label",
            values="payment_value",
            hole=0.65,
            color="payment_type_code",
            color_discrete_map={
                "credit_card": COLORS["teal"],
                "boleto": COLORS["blue"],
                "voucher": COLORS["mint"],
                "debit_card": COLORS["amber"],
            },
        )
        pie.update_traces(
            textinfo="percent",
            textposition="inside",
            hovertemplate="%{label}<br>R$ %{value:,.0f}<extra></extra>",
        )
        pie.add_annotation(
            text=f"<b>{brl(total_value)}</b><br><span style='font-size:11px'>支付金额</span>",
            showarrow=False,
            font=dict(color=COLORS["text"] if "text" in COLORS else "#243731", size=15),
        )
        st.plotly_chart(
            polish_figure(pie, height=420, show_legend=True),
            width="stretch",
            config={"displayModeBar": False},
        )

    with right:
        section_title("各支付方式平均每单支付")
        bar = px.bar(
            payment.sort_values("average_order_payment"),
            x="average_order_payment",
            y="payment_type_label",
            orientation="h",
            color_discrete_sequence=[COLORS["teal"]],
        )
        bar.update_traces(
            hovertemplate=(
                "%{y}<br>平均每单：R$ %{x:,.2f}"
                "<br>平均分期：%{customdata[0]:.2f}<extra></extra>"
            ),
            customdata=payment.sort_values("average_order_payment")[
                ["average_installments"]
            ].to_numpy(),
        )
        bar.update_xaxes(tickprefix="R$ ", title="")
        bar.update_yaxes(title="")
        st.plotly_chart(
            polish_figure(bar, height=420),
            width="stretch",
            config={"displayModeBar": False},
        )

    section_title("支付方式明细")
    table = payment[
        [
            "payment_type_label",
            "payment_orders",
            "payment_records",
            "payment_value",
            "payment_share",
            "average_order_payment",
            "average_installments",
        ]
    ].copy()
    table.columns = [
        "支付方式",
        "支付订单",
        "支付记录",
        "支付金额",
        "金额占比",
        "平均每单支付",
        "平均分期数",
    ]
    table["金额占比"] = table["金额占比"] * 100
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "支付金额": st.column_config.NumberColumn(format="R$ %.0f"),
            "金额占比": st.column_config.ProgressColumn(
                min_value=0,
                max_value=80,
                format="%.1f%%",
            ),
            "平均每单支付": st.column_config.NumberColumn(format="R$ %.2f"),
            "平均分期数": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    insight(
        "<strong>支付洞察：</strong>"
        "信用卡贡献约 78.5% 的已送达支付金额，平均分期约 3.5 期。"
        "Boleto 仍占约 18%，代金券订单则经常与其他支付方式组合使用。"
    )


def page_method() -> None:
    page_intro(
        "方法与说明",
        "这里说明数据口径、模型验证和项目限制。详细定义可查看项目文档。",
    )

    model_metrics = read_csv("model_test_metrics.csv").set_index("metric")["value"]
    model_capacity = read_csv("model_test_capacity.csv")
    top10_capacity = model_capacity.loc[
        (model_capacity["alert_rate"] - 0.10).abs() < 1e-9
    ].iloc[0]

    render_kpis(
        [
            ("模型 ROC-AUC", f"{model_metrics['roc_auc']:.3f}", "测试集"),
            ("PR-AUC", f"{model_metrics['pr_auc']:.3f}", "随机基线约 4.4%"),
            ("Top 10% Recall", pct(top10_capacity["recall"]), "风险排序能力"),
            ("1—2 星", pct(0.128), "有评价订单"),
        ]
    )

    formula_rows = [
        ("GMV", "已送达订单的商品价格之和，不含运费"),
        ("AOV", "已送达 GMV / 已送达订单数"),
        ("复购率", "至少购买两次的 customer_unique_id / 有购买客户数"),
        ("延迟", "实际送达日期晚于预计送达日期"),
        ("低分评价", "评分 1—2 星"),
    ]
    section_title("关键口径")
    st.dataframe(
        pd.DataFrame(formula_rows, columns=["指标", "定义"]),
        hide_index=True,
        width="stretch",
    )

    section_title("延迟模型对比")
    validation = read_csv("model_validation_comparison.csv")
    enhanced = validation[
        (validation["dataset"] == "validation")
        & (validation["feature_set"].str.contains("增强", na=False))
    ].iloc[0]
    comparison = pd.DataFrame(
        [
            {"模型": "增强逻辑回归", "ROC-AUC": enhanced["roc_auc"], "PR-AUC": enhanced["pr_auc"]},
        ]
    )
    st.dataframe(
        comparison.round(4),
        hide_index=True,
        width="stretch",
    )

    section_title("Top 10% 预警容量")
    capacity_display = model_capacity.rename(
        columns={
            "alert_rate": "排查比例",
            "flagged_orders": "排查订单",
            "true_positive": "抓到延迟",
            "precision": "精确率",
            "recall": "召回率",
            "lift": "Lift",
        }
    )[
        [
            "排查比例",
            "排查订单",
            "抓到延迟",
            "精确率",
            "召回率",
            "Lift",
        ]
    ]
    capacity_display["排查比例"] = capacity_display["排查比例"] * 100
    capacity_display["精确率"] = capacity_display["精确率"] * 100
    capacity_display["召回率"] = capacity_display["召回率"] * 100
    st.dataframe(
        capacity_display,
        hide_index=True,
        width="stretch",
        column_config={
            "排查比例": st.column_config.NumberColumn(format="%.0f%%"),
            "精确率": st.column_config.NumberColumn(format="%.1f%%"),
            "召回率": st.column_config.NumberColumn(format="%.1f%%"),
            "Lift": st.column_config.NumberColumn(format="%.2f"),
        },
    )

    insight(
        "<strong>模型边界：</strong>"
        "模型用于把延迟风险集中到待排查订单，不适合自动取消、退款或承诺送达。"
        "当前测试集 ROC-AUC 约 0.686，前 10% 风险组 Lift 约 2.84，"
        "说明有排序价值但仍存在较多误报。"
    )

    section_title("项目文件")
    col1, col2 = st.columns(2)
    with col1:
        if PDF_PATH.exists():
            pdf_bytes = PDF_PATH.read_bytes()
            st.download_button(
                "下载 Power BI PDF 报告",
                pdf_bytes,
                file_name="olist_ecommerce_analytics.pdf",
                mime="application/pdf",
                width="stretch",
            )
    with col2:
        st.caption("GitHub README 中包含数据、模型和运行方式说明。")

    st.caption(
        "数据来源：Brazilian E-Commerce Public Dataset by Olist · CC BY-NC-SA 4.0"
    )


with st.sidebar:
    st.markdown(
        """
        <div class="olist-brand">
          <div class="olist-brand-mark">OL</div>
          <div>
            <div class="olist-brand-name">Commerce Lens</div>
            <div class="olist-brand-caption">Olist 电商经营分析</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.radio(
        "页面",
        [
            "经营总览",
            "客户价值",
            "商品与卖家",
            "配送与满意度",
            "支付方式",
            "方法与说明",
        ],
        label_visibility="collapsed",
    )

    st.markdown(
        """
        <div class="olist-sidebar-note">
          分析期 2017-01 至 2018-08<br>
          客户快照 2018-08-31<br>
          交易金额使用已送达口径
        </div>
        """,
        unsafe_allow_html=True,
    )


if page == "经营总览":
    page_overview()
elif page == "客户价值":
    page_customers()
elif page == "商品与卖家":
    page_products_sellers()
elif page == "配送与满意度":
    page_delivery()
elif page == "支付方式":
    page_payments()
else:
    page_method()

st.markdown(
    """
    <div class="olist-footer">
      Olist Commerce Lens · DuckDB + SQL + Python + Streamlit
    </div>
    """,
    unsafe_allow_html=True,
)

