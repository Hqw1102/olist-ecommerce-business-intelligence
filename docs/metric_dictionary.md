# Metric Dictionary

本文件统一定义项目中的核心指标、统计粒度、筛选条件和解释边界。

## Scope

除非特别说明，经营分析窗口为：

```text
2017-01-01 to 2018-08-31
```

主要事实表：

```text
fact_orders
fact_order_items
fact_payments
fact_reviews
fact_customer_snapshot
model_late_delivery_scores
```

## Grain Rules

| Table | Grain | Unique Key |
|---|---|---|
| `fact_orders` | 一单一行 | `order_id` |
| `fact_order_items` | 一个订单商品一行 | `order_id + order_item_id` |
| `fact_payments` | 一条支付记录一行 | `order_id + payment_sequential` |
| `fact_reviews` | 一单一条最新评价 | `order_id` |
| `fact_customer_snapshot` | 一个独立客户一行 | `customer_unique_id` |
| `model_late_delivery_scores` | 一个订单一行 | `order_id` |

重要原则：

- 计算订单数必须使用 `DISTINCTCOUNT(order_id)`。
- `fact_order_items` 不能直接统计订单数。
- 复购和客户生命周期必须使用 `customer_unique_id`。
- `customer_id` 是订单客户身份，不适合作为客户唯一身份。

## Revenue Metrics

### Delivered GMV

```text
SUM(item price) for delivered orders
```

用途：

- 商品成交规模
- 品类、卖家、州和客户分析

说明：

- 不包含运费。
- 不包含成本、折扣和利润信息。
- 不能等价解释为会计收入或利润。

### Freight Revenue

```text
SUM(freight_value) for delivered orders
```

### Gross Transaction Value

```text
Delivered GMV + Freight Revenue
```

### Average Order Value (AOV)

```text
Delivered GMV / Delivered Orders
```

当前分析窗口约为：

```text
R$ 137.00
```

## Order Metrics

### Total Orders

```text
DISTINCTCOUNT(order_id)
```

### Delivered Orders

```text
COUNT(DISTINCT order_id)
WHERE order_status = 'delivered'
```

### Delivered Order Rate

```text
Delivered Orders / Total Orders
```

### Canceled Orders

```text
COUNT(DISTINCT order_id)
WHERE order_status = 'canceled'
```

## Customer Metrics

Customer snapshot date:

```text
2018-08-31
```

### Delivered Customers

```text
DISTINCTCOUNT(customer_unique_id)
WHERE order_status = 'delivered'
```

### Repeat Customers

```text
Customers with at least 2 delivered orders
```

### Repeat Customer Rate

```text
Repeat Customers / Delivered Customers
```

当前约为：

```text
3.0%
```

### Customer Monetary

```text
SUM(delivered GMV) by customer_unique_id
```

### Customer Recency

```text
Snapshot Date - Customer Last Purchase Date
```

### Customer Frequency

```text
DISTINCTCOUNT(order_id) by customer_unique_id
```

### RFM Scores

Recency:

```text
<= 30 days          5
31-90 days          4
91-180 days         3
181-365 days        2
> 365 days          1
```

Frequency:

```text
5+ orders           5
4 orders            4
3 orders            3
2 orders            2
1 order             1
```

Monetary:

```text
Percentile rank of customer lifetime GMV, scored from 1 to 5
```

### RFM Segments

| Segment | Definition |
|---|---|
| Champions | High recency, repeat purchase and high value |
| Loyal / potential loyal | Recent with repeat purchase history |
| High-value new | Recent one-time customer with high historical value |
| Recent promising | Recent one-time customer with lower historical value |
| Needs attention | Last purchase 91-180 days ago, one purchase, lower value |
| At-risk repeat | Repeat customer with recency score 1-2 |
| Dormant high-value | One-time customer, recency score 1-2, high monetary score |
| Dormant low-value | One-time customer, recency score 1-2, lower monetary score |

## Delivery Metrics

### Delivery Days

```text
Actual delivery timestamp - Purchase timestamp
```

### Estimated Delivery Days

```text
Estimated delivery date - Purchase timestamp
```

### Actual Delay vs Estimate

```text
Actual delivery date - Estimated delivery date
```

### Late Delivery

```text
Actual delivery date > Estimated delivery date
```

Important:

- Orders delivered on the estimated calendar date are on time.
- Delivered orders without an actual delivery date are excluded from delivery-rate denominators.

### Late Delivery Rate

```text
Late Delivered Orders
/ Delivered Orders with an actual delivery date
```

当前约为：

```text
6.79%
```

### Average Delivery Days

```text
AVG(Delivery Days)
WHERE order_status = 'delivered'
  AND actual delivery date is not null
```

当前约为：

```text
12.48 days
```

### Delivery Delay Buckets

```text
On time or early
Late 1-3 days
Late 4-7 days
Late 8+ days
```

## Review Metrics

### Average Review Score

```text
AVG(review_score)
WHERE a review exists
```

当前约为：

```text
4.16
```

### Low Review

```text
review_score IN (1, 2)
```

当前约为：

```text
12.8%
```

### Low Review Rate

```text
Low Review Orders / Orders with a review
```

Orders without a review are not treated as satisfied or dissatisfied.

## Product and Seller Metrics

### Delivered Item GMV

```text
SUM(item_gmv)
WHERE order_status = 'delivered'
```

### Delivered Item Lines

```text
COUNT(order item rows)
WHERE order_status = 'delivered'
```

### Active Products

```text
DISTINCTCOUNT(product_id) among delivered item rows
```

### Active Sellers

```text
DISTINCTCOUNT(seller_id) among delivered item rows
```

### Category GMV Share

```text
Category GMV / Total GMV under the same non-category filters
```

### Seller GMV Share

```text
Seller GMV / Platform GMV under the same non-seller filters
```

### Top 10 Seller GMV Share

```text
GMV from the top 10 sellers / Total seller GMV
```

当前约为：

```text
13.3%
```

### Top 10 Category GMV Share

```text
GMV from the top 10 categories / Total category GMV
```

当前约为：

```text
62.5%
```

### Multi-Seller Order Share

```text
Delivered orders containing more than one distinct seller
/ Delivered orders
```

当前约为：

```text
1.32%
```

## Payment Metrics

### Payment Amount

```text
SUM(payment_value)
```

Payment amount may include multiple records for one order and must not be summed with GMV in the same visual.

### Delivered Payment Amount

```text
SUM(payment_value)
WHERE order_status = 'delivered'
```

### Delivered Payment Orders

```text
DISTINCTCOUNT(order_id)
WHERE order_status = 'delivered'
```

### Average Payment per Order

```text
Delivered Payment Amount / Delivered Payment Orders
```

This is not AOV because payment amount includes freight and may include mixed payment records.

### Payment Type Value Share

```text
Payment type amount / Total delivered payment amount
```

### Average Installments

```text
AVG(payment_installments)
```

## Risk Model Metrics

### Late Delivery Risk Label

```text
1 if actual delivery date > estimated delivery date
0 otherwise
```

### ROC-AUC

Probability that a randomly selected late order receives a higher risk score than a randomly selected on-time order.

Current test value:

```text
0.6864
```

### PR-AUC

Area under the precision-recall curve. More informative than ROC-AUC when the positive class is rare.

Current test value:

```text
0.1078
```

### Precision

```text
True Positives / (True Positives + False Positives)
```

Business meaning:

> Among flagged high-risk orders, what proportion actually arrive late?

### Recall

```text
True Positives / (True Positives + False Negatives)
```

Business meaning:

> Among all late orders, what proportion is captured by the alert list?

### Lift

```text
Late rate among flagged orders / Overall late rate
```

### Brier Score

```text
Average[(predicted probability - actual 0/1 outcome)^2]
```

Lower is better.

### Log Loss

Average negative log-likelihood of the observed labels. Confident but incorrect probabilities receive large penalties.

## Reference Values

| Metric | Value |
|---|---:|
| Delivered GMV | R$ 13,181,027.13 |
| Delivered Orders | 96,211 |
| Delivered Customers | 93,104 |
| AOV | R$ 137.00 |
| Repeat Customer Rate | 3.0% |
| Average Review Score | 4.16 |
| Low Review Rate | 12.8% |
| Average Delivery Days | 12.48 |
| Late Delivery Rate | 6.79% |
| Test ROC-AUC | 0.6864 |
| Test PR-AUC | 0.1078 |
| Top 10% Recall | 28.36% |
| Top 10% Precision | 12.53% |
| Top 10% Lift | 2.84 |
