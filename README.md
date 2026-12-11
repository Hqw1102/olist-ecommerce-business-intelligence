# Olist E-commerce Business Intelligence

> 基于 Olist 巴西电商公开数据的经营分析、客户分层与配送风险项目。
>
> **当前版本：`v0.1-preview`**  
> Power BI 报告为初版预览，页面结构、DAX、视觉布局与数据刷新方式仍会继续调整。

## Project Overview

本项目使用 DuckDB、SQL、Python 和 Power BI，对约 10 万条电商订单进行分析，覆盖：

- 经营表现与月度趋势
- 客户 RFM 分层
- 品类与卖家结构
- 配送时效与客户满意度
- 支付方式分析
- 延迟配送风险排序模型

项目目标是展示从数据清洗、数据建模、指标定义到商业洞察和可视化交付的完整分析流程，而不只是完成一次 EDA。

## Dashboard Preview

Power BI 初版文件：

```text
powerbi/olist_ecommerce_analytics.pbix
```

![Current Power BI dashboard preview](powerbi/screenshots/00-dashboard-grid.png)

> 截图对应当前 `v0.1-preview`。页面布局、指标口径和视觉细节仍会继续调整。

Individual screenshots:

- [经营总览](powerbi/screenshots/01-overview.png)
- [客户价值](powerbi/screenshots/02-customers.png)
- [商品与卖家](powerbi/screenshots/03-products-sellers.png)
- [配送与满意度](powerbi/screenshots/04-delivery-satisfaction.png)
- [支付方式](powerbi/screenshots/05-payments.png)
- [PDF 导出](powerbi/olist_ecommerce_analytics.pdf)

当前规划的正式页面：

1. 经营总览
2. 客户价值
3. 商品与卖家
4. 配送与满意度
5. 支付方式

当前 Power BI 不包含独立的延迟风险页面。模型结果保留在 Notebook、模型卡和 `reports/` 目录中，作为项目的技术附录。

> 当前 PBIX 仍在迭代。看板截图、页面布局和最终 DAX 会在后续版本中补充和统一。

详细页面、关系和验收清单见 [Power BI build guide](docs/powerbi_build_guide.md)。

## Interactive Streamlit Website

An interactive website is available in:

```text
website/app.py
```

The site includes:

- Executive overview
- Ask Olist natural-language analytics
- Customer RFM value map
- Product and seller structure
- Delivery and satisfaction diagnostics
- Payment behavior
- Methodology and model notes

Run locally:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run website\app.py
```

The website reads small aggregated files from `website/data` and does not require the raw Olist CSV files or DuckDB database at runtime.

For Streamlit Community Cloud, use `website/app.py` as the entry point.

### Ask Olist No-Key Fallback

The website currently includes a deterministic local fallback, so the Agent page
works without an API key:

```text
natural-language question
-> local intent recognition
-> fixed read-only analytics tool
-> concise answer
-> chart or table evidence
```

Supported areas include overall KPIs, monthly metrics, customer segments,
categories, sellers, state delivery performance, payment methods, delivery
buckets, model limitations, and exact 32-character order-ID lookup. The fallback
does not execute arbitrary SQL and does not generate unsupported numbers.

Run the automated checks:

```powershell
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -v
```

## Key Findings

### Business Performance

| Metric | Value |
|---|---:|
| Delivered GMV | R$ 13,181,027.13 |
| Delivered Orders | 96,211 |
| Average Order Value | R$ 137.00 |
| Delivered Customers | 93,104 |
| Repeat Customer Rate | 3.0% |
| Average Review Score | 4.16 |
| Low Review Rate | 12.8% |
| Average Delivery Days | 12.48 |
| Late Delivery Rate | 6.79% |

主要观察：

- GMV 继续增长，但后期增速逐步放缓。
- AOV 整体稳定，增长主要来自订单量。
- 复购率很低，客户运营重点是推动第二次购买。
- 配送异常与低分评价高度相关。

### Customer Segmentation

RFM 快照日期：

```text
2018-08-31
```

| Segment | Customers | Customer Share | Historical GMV Share |
|---|---:|---:|---:|
| Champions | 51 | 0.05% | 0.22% |
| Loyal / potential loyal | 1,166 | 1.25% | 2.27% |
| High-value new | 14,592 | 15.67% | 29.65% |
| Recent promising | 10,699 | 11.49% | 4.49% |
| Needs attention | 11,274 | 12.11% | 4.79% |
| At-risk repeat | 1,572 | 1.69% | 3.01% |
| Dormant high-value | 20,307 | 21.81% | 41.39% |
| Dormant low-value | 33,443 | 35.92% | 14.17% |

主要结论：

- `High-value new` 只购买一次，却贡献约 29.7% GMV，是推动第二次购买的核心人群。
- `Dormant high-value` 贡献约 41.4% 历史 GMV，但平均超过一年未购买。
- `Dormant low-value` 人数最多，但 GMV 贡献有限，应控制触达成本。

### Product and Seller Structure

- Top 10 品类贡献约 **62.5% GMV**。
- Top 10 卖家仅贡献约 **13.3% GMV**。
- SP 州卖家贡献约 **64.4% GMV**。

解释：

> 品类存在一定集中，卖家之间较分散，但卖家供给在地理上高度集中于 SP。

### Delivery and Satisfaction

| Delivery Status | Low Review Rate |
|---|---:|
| On time or early | 9.25% |
| Late 1-3 days | 32.14% |
| Late 4-7 days | 67.68% |
| Late 8+ days | 79.27% |

重点地区包括 MA、CE、BA、RJ 和 PA。其中 RJ 订单规模最大，同时延迟率和低分率较高，应优先治理。

### Payment Mix

对已送达订单：

| Payment Type | Payment Value Share | Average Installments |
|---|---:|---:|
| Credit card | 78.45% | 3.50 |
| Boleto | 17.97% | 1.00 |
| Voucher | 2.23% | 1.00 |
| Debit card | 1.35% | 1.00 |

## Data Source

Dataset:

- [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

License:

```text
CC BY-NC-SA 4.0
```

原始数据不提交到 Git。请将 9 个 CSV 放入：

```text
data/raw/olist/
```

需要文件：

```text
olist_customers_dataset.csv
olist_geolocation_dataset.csv
olist_order_items_dataset.csv
olist_order_payments_dataset.csv
olist_order_reviews_dataset.csv
olist_orders_dataset.csv
olist_products_dataset.csv
olist_sellers_dataset.csv
product_category_name_translation.csv
```

## Architecture

```mermaid
flowchart LR
    CSV[Olist CSV] --> STG[DuckDB Staging]
    STG --> DIM[Dimensions]
    STG --> FACT[Facts]
    DIM --> MART[Business Marts]
    FACT --> MART
    MART --> RFM[RFM Segmentation]
    FACT --> MODEL[Delivery Risk Model]
    MODEL --> SCORE[Risk Scores]
    FACT --> PBI[Power BI Parquet Layer]
    DIM --> PBI
    RFM --> PBI
    SCORE --> PBI
    PBI --> DASH[Power BI Report]
```

## Data Model

Core dimensions:

```text
dim_date
dim_customers
dim_products
dim_sellers
dim_geolocation
dim_payment_type
dim_customer_profile
```

Core facts:

```text
fact_orders
fact_order_items
fact_payments
fact_reviews
fact_customer_snapshot
model_late_delivery_scores
```

Important grains:

- `fact_orders`: one row per order
- `fact_order_items`: one row per order item
- `fact_payments`: one row per payment record
- `fact_reviews`: one row per order after retaining the latest review
- `fact_customer_snapshot`: one row per `customer_unique_id`

## Metric Definitions

### Delivered GMV

```text
SUM(item price) for delivered orders
```

Freight is excluded from GMV.

### Average Order Value

```text
Delivered GMV / Delivered Orders
```

### Repeat Customer Rate

```text
Customers with at least two delivered orders
/ Customers with at least one delivered order
```

Repurchase uses `customer_unique_id`, not `customer_id`.

### Late Delivery

```text
Actual delivery date > Estimated delivery date
```

An order delivered on the estimated date is counted as on time.

### Low Review

```text
Review score in (1, 2)
```

## Delivery Risk Model

### Objective

Predict whether a delivered order will arrive later than the estimated delivery date, using only information available at order time.

### Time Split

| Dataset | Period | Orders |
|---|---|---:|
| Train | 2017-01-05 to 2017-12-31 | 43,426 |
| Validation | 2018-01-01 to 2018-03-31 | 20,627 |
| Test | 2018-04-01 to 2018-08-29 | 32,150 |

### Models Compared

- Logistic Regression with core features
- Logistic Regression with time-safe route, seller, category and distance features
- HistGradientBoosting
- LightGBM
- CatBoost
- Sigmoid probability calibration

### Selected Model

```text
Enhanced Logistic Regression
```

Test metrics:

| Metric | Value |
|---|---:|
| ROC-AUC | 0.6864 |
| PR-AUC | 0.1078 |
| Random PR-AUC baseline | 0.0442 |
| Top 10% Recall | 28.36% |
| Top 10% Precision | 12.53% |
| Top 10% Lift | 2.84 |

Risk-band actual late rates:

| Risk Band | Actual Late Rate |
|---|---:|
| Extreme | 15.11% |
| High | 9.96% |
| Medium | 6.31% |
| Low | 3.17% |

### Model Limitations

- The model supports risk prioritization, not automatic decision-making.
- Raw predicted values should not be presented as true delay probabilities.
- The test period has a lower late rate than the validation period, showing temporal distribution shift.
- Public data does not include carrier, route distance by road, warehouse congestion, weather, or delivery attempts.
- Further model work should use a fresh out-of-time dataset after the current test set has been used.

## Repository Structure

```text
.
├── data/
│   ├── raw/                  # not committed
│   ├── powerbi/              # generated Parquet files, not committed
│   └── olist.duckdb          # local generated database, not committed
├── models/                   # saved model artifacts
├── notebooks/
│   └── 01_delivery_model_visuals.ipynb
├── powerbi/
│   ├── olist_ecommerce_analytics.pbix
│   └── theme/
│       ├── olist-fresh-commerce.json
│       └── README.md
├── reports/                  # KPI, validation and model result CSV files
├── scripts/                  # data validation, database build, export and model scripts
├── sql/                      # staging, dimensions, facts, marts and model features
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Create the environment

```powershell
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
```

If the system does not expose a `python` command, use the Python installation available on the machine to create the virtual environment.

### 2. Add the raw data

Download the Olist dataset and place the CSV files in:

```text
data/raw/olist/
```

### 3. Build the DuckDB database

```powershell
& ".\.venv\Scripts\python.exe" scripts\03_build_db.py
```

### 4. Validate the analysis layers

```powershell
& ".\.venv\Scripts\python.exe" scripts\04_show_kpis.py
& ".\.venv\Scripts\python.exe" scripts\05_show_diagnostics.py
& ".\.venv\Scripts\python.exe" scripts\08_validate_customer_rfm.py
& ".\.venv\Scripts\python.exe" scripts\09_validate_delivery_features.py
```

### 5. Export Power BI files

```powershell
& ".\.venv\Scripts\python.exe" scripts\12_export_powerbi.py
```

### 6. Open the report

Open:

```text
powerbi/olist_ecommerce_analytics.pbix
```

The current PBIX is an initial preview. Data paths, DAX, page layout and final screenshots will be revised in later versions.

## Analytical Decisions

### Grain-aware aggregation

Order counts use `DISTINCTCOUNT(order_id)`, not row count, because `fact_order_items` contains multiple rows per order.

### Customer identity

`customer_id` is an order-level customer surrogate. `customer_unique_id` is used for repurchase and customer-level analysis.

### Time-safe historical features

Historical route and seller performance only uses deliveries completed before the current order's purchase date.

### Time-based validation

The model uses chronological train, validation and test periods rather than a random split, because delivery performance changes over time.

### Payment scope

`fact_payments` contains all order statuses. Delivered payment metrics are calculated with an explicit `is_delivered = 1` filter.

## Documentation

- [Metric dictionary](docs/metric_dictionary.md)
- [Business analysis report](docs/business_report.md)
- [Delivery risk model card](docs/model_card.md)
- [Portfolio interview guide](docs/portfolio_interview_guide.md)
- [Streamlit website](website/app.py)

## Roadmap

### v0.1 Preview — Current

- Complete DuckDB data model
- Complete customer RFM segmentation
- Complete first Power BI report draft
- Complete delivery model experiments
- Generate Power BI Parquet layer and theme

### v0.2 Report Polish

- Finalize Power BI page layouts
- Fix DAX share and relationship edge cases
- Add report screenshots
- Add executive summary and methodology pages
- Validate all page-level filters and metric definitions

### v0.3 Documentation

- Add metric dictionary
- Add business report
- Add model card
- Add dashboard PDF export

### v1.0 Portfolio Release

- Final README and screenshots
- Reproducible pipeline
- Streamlit web application
- Resume and interview talking points

## License and Attribution

The source dataset is provided by Olist and distributed under CC BY-NC-SA 4.0.

This repository is intended for learning and portfolio demonstration. Any reused dataset material must retain attribution and follow the source license.
