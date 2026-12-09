# Portfolio and Interview Guide

## Project Positioning

Recommended project title:

```text
Olist E-commerce Business Intelligence and Customer Retention Analysis
```

Chinese title:

```text
Olist 电商经营分析、客户分层与配送体验项目
```

One-sentence summary:

> Built an end-to-end e-commerce analytics project using DuckDB, SQL, Python and Power BI to analyze commercial performance, customer value, product and seller structure, delivery experience and payment behavior.

## 30-Second Introduction

> 我使用 Olist 约 10 万条电商订单数据完成了一个端到端商业分析项目。先用 DuckDB 和 SQL 建立订单、商品、客户、支付和配送数据模型，再通过 Power BI 分析经营表现、客户分层、商品与卖家结构、配送满意度和支付方式。项目中最主要的发现是复购率只有约 3%，而延迟 8 天以上的订单低分率接近 80%。所以我把业务重点放在高价值新客转化、高价值沉睡客户召回和配送长尾治理，而不是只做 GMV 描述。

## Two-Minute Walkthrough

### 1. Business problem

The dataset contains transactional ecommerce data but no ready-made business conclusions. The project focuses on three practical questions:

1. Why is customer value not translating into repeat purchasing?
2. Which categories and sellers create the commercial base?
3. How does delivery performance affect customer satisfaction?

### 2. Data preparation

Key steps:

- Checked primary keys, foreign keys, missing values and date ranges.
- Identified that `fact_order_items` is at order-item grain.
- Selected `customer_unique_id` as the customer identity.
- Deduplicated reviews to one latest review per order.
- Corrected late-delivery labeling to use calendar dates rather than timestamps.
- Excluded non-delivered orders from delivered GMV and satisfaction-rate denominators.

### 3. Analysis

Main results:

- Delivered GMV: R$ 13.18M
- Delivered orders: 96,211
- AOV: R$ 137
- Repeat customer rate: 3.0%
- Late-delivery rate: 6.79%
- Low-review rate: 12.8%

Customer finding:

> High-value new customers represent 15.7% of customers but 29.7% of historical GMV. Dormant high-value customers represent 21.8% of customers but 41.4% of historical GMV.

Delivery finding:

> Low-review rates rise from 9.25% for on-time orders to 32.14%, 67.68% and 79.27% for delays of 1-3, 4-7 and 8+ days.

### 4. Recommendation

1. Convert high-value new customers through second-purchase campaigns.
2. Use personalized win-back for dormant high-value customers.
3. Control marketing cost for dormant low-value customers.
4. Prioritize RJ, BA, CE and MA for delivery review.
5. Track long-tail delays separately from average delivery time.

### 5. Model extension

I also built an out-of-time late-delivery risk model. Logistic Regression with time-safe route and seller-history features performed better than HGB, LightGBM and CatBoost on ranking metrics. At a 10% alert capacity, the model captured 28.36% of late orders, with a 12.53% precision and 2.84x lift. Because discrimination remained moderate, I positioned the model as an operational prioritization tool rather than an automatic decision engine.

## Resume Bullets

### Chinese

- 基于 Olist 约 10 万笔电商订单，使用 DuckDB/SQL 构建订单、商品、客户、支付和配送数据模型，并通过数据质量检查解决订单多商品粒度、复购身份和延迟标签口径问题。
- 使用 Power BI/DAX 搭建经营总览、客户价值、商品与卖家、配送满意度和支付方式分析，识别复购率低至约 3%、高价值新客贡献约 29.7% GMV 等关键问题。
- 通过 RFM 将 9.3 万客户划分为八组，发现历史高价值沉睡客户贡献约 41.4% GMV，并提出差异化召回与低成本触达策略。
- 构建时间外验证的延迟风险排序模型，比较 Logistic Regression、LightGBM 和 CatBoost；前 10% 风险订单延迟捕获率 28.36%，Lift 为 2.84。

### English

- Built an end-to-end ecommerce analytics project on approximately 100K Olist orders using DuckDB and SQL, covering order, product, customer, payment and delivery data models.
- Developed a five-page Power BI/DAX dashboard for commercial performance, customer value, product and seller structure, delivery satisfaction and payment behavior.
- Segmented 93K customers with RFM analysis, identifying high-value new and dormant high-value segments that represented approximately 71% of historical GMV.
- Developed an out-of-time late-delivery ranking model and compared Logistic Regression, LightGBM and CatBoost; the top 10% risk group captured 28.36% of late orders with 2.84x lift.

## STAR Story

### Situation

Olist has substantial transaction volume, but the raw data does not provide a clear view of customer retention or service-quality risk.

### Task

Build a business analysis that connects growth, customer value and delivery experience, rather than stopping at exploratory charts.

### Action

- Modeled multiple order grains in DuckDB.
- Defined repeat purchase using `customer_unique_id`.
- Used delivered-order GMV for commercial metrics.
- Built RFM segments and business actions.
- Analyzed category and seller concentration.
- Quantified the relationship between delay length and low reviews.
- Used time-based validation for a delivery risk model.

### Result

- Identified a 3% repeat customer rate and two high-value customer groups representing about 71% of historical GMV.
- Found that delays over seven days had low-review rates above two-thirds.
- Produced a risk-ranking model with 2.84x lift at a 10% alert capacity.

## Key Analytical Decisions

### Why use `customer_unique_id`?

`customer_id` changes by order context, while `customer_unique_id` identifies the person across orders. Using `customer_id` would understate repeat purchasing.

### Why separate `fact_orders` and `fact_order_items`?

The order table is one row per order, while the item table can contain multiple rows per order. Keeping both grains prevents double counting.

### Why use delivered orders for GMV?

Canceled and unavailable orders do not represent realized commercial activity. Order-status analysis still retains all orders separately.

### Why calendar-date late delivery?

The estimated delivery field represents a date, not a time. Comparing a delivery timestamp to midnight would incorrectly classify many on-time, same-day deliveries as late.

### Why use time-based validation?

Logistics behavior changes across periods. Random splitting would allow future patterns to influence the model and create overly optimistic results.

### Why not select the most complex model?

The business objective is risk ranking. HGB, LightGBM and CatBoost had lower validation ranking performance than enhanced Logistic Regression. The simpler model was both more stable and easier to explain.

## Likely Interview Questions

### 1. Why did you choose this dataset?

Answer:

> It is relational and contains orders, payments, products, customers, sellers, reviews and delivery outcomes. It allows SQL modeling, customer analysis, BI dashboards and a prediction extension in one project.

### 2. What was the hardest data issue?

Answer:

> The biggest issue was grain. An order can contain multiple items and payment records, so summing or joining without respecting grain would inflate GMV and order counts. I kept separate fact tables and used distinct order counts.

### 3. Why is your repeat rate so low?

Answer:

> The dataset is dominated by one-time customers. I avoided hiding this by using `customer_unique_id`, and made second-purchase conversion a business recommendation rather than changing the metric definition.

### 4. Why did you change the late-delivery definition?

Answer:

> The estimated delivery field is a date. Comparing it to a timestamp marked same-day deliveries after midnight as late. I changed the target to actual calendar date greater than estimated calendar date.

### 5. Is delay causing low reviews?

Answer:

> The data shows a strong association, but not a causal effect. A controlled operational intervention would be needed to measure causality. I describe the result as association and use it to prioritize investigation.

### 6. Why does the model have low precision?

Answer:

> Late delivery is rare and depends on operational variables not present in the data. At a 10% alert capacity, precision is 12.5%, so the model narrows the search but cannot be used for automatic decisions.

### 7. Why did Logistic Regression beat the tree models?

Answer:

> The predictive signal is concentrated in historical route and seller behavior plus categorical geography. Tree models overfit the anomaly-heavy validation period and did not generalize better. Simpler regularization worked better.

### 8. What would you do with more data?

Answer:

> Add carrier, service level, road distance, pickup time, warehouse delay, delivery attempts and current operational data. I would also establish a fresh out-of-time test set because the current test set has already been used.

### 9. What business action would you take first?

Answer:

> I would run a second-purchase campaign for high-value new customers and a targeted investigation of long-tail delays in RJ and BA. The first action addresses customer value; the second addresses the strongest satisfaction problem.

### 10. What are the limitations of the dashboard?

Answer:

> Product costs, margins, discounts and promotional exposure are unavailable. The waterfall from revenue to profit cannot be built. The Power BI version is also an initial preview, and some DAX and visual layouts will be revised.

## What Not to Claim

Do not say:

- “The model accurately predicts late delivery.”
- “Late delivery definitely causes bad reviews.”
- “GMV equals revenue or profit.”
- “High-value dormant customers will provide R$ 5.46M in future revenue.”
- “The seller market is concentrated in a few sellers.”

Say instead:

- “The model supports risk prioritization.”
- “Delay is strongly associated with low reviews.”
- “GMV is the value of delivered merchandise.”
- “Dormant high-value customers represent a large historical revenue pool.”
- “Seller supply is geographically concentrated, but individual seller concentration is low.”

## Live Demo Sequence

Recommended order:

1. Start with the executive overview and the low repeat rate.
2. Show the RFM bubble chart.
3. Explain High-value new and Dormant high-value.
4. Show category and seller concentration.
5. Show the delay-to-low-review chart.
6. Finish with recommendations and model limitations.

Do not start with the model. Start with the business problem and evidence.

