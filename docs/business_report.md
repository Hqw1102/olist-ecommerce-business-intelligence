# Olist E-commerce Business Analysis Report

> Version: `v0.1-preview`  
> Analysis window: `2017-01-01` to `2018-08-31`  
> Dataset: Brazilian E-Commerce Public Dataset by Olist  
> Report status: portfolio draft; Power BI pages and model details will continue to change.

## 1. Executive Summary

This project analyzes approximately 100,000 Olist marketplace orders to understand commercial growth, customer value, seller concentration, delivery performance, customer satisfaction and payment behavior.

Core results:

| Metric | Result |
|---|---:|
| Delivered GMV | R$ 13,181,027.13 |
| Delivered orders | 96,211 |
| Delivered customers | 93,104 |
| Average order value | R$ 137.00 |
| Repeat customer rate | 3.0% |
| Average review score | 4.16 |
| Low review rate | 12.8% |
| Average delivery time | 12.48 days |
| Late delivery rate | 6.79% |

Main conclusion:

> The platform generates substantial order volume, but low repeat purchasing and delivery-related dissatisfaction limit customer value. Customer conversion and logistics improvement should receive greater attention than further seller expansion alone.

Three priority findings:

1. High-value new customers contribute 29.7% of historical GMV but have not made a second purchase.
2. Dormant high-value customers contribute 41.4% of historical GMV but have been inactive for an average of more than one year.
3. Late delivery has a strong association with low reviews:
   - on-time or early: 9.25% low-review rate
   - late 1-3 days: 32.14%
   - late 4-7 days: 67.68%
   - late 8+ days: 79.27%

## 2. Business Questions

The analysis addresses five questions:

1. How is commercial performance changing over time?
2. Which customers create current and historical value?
3. Is the marketplace concentrated in a few categories or sellers?
4. Which delivery problems are associated with customer dissatisfaction?
5. How concentrated is the payment mix, and how does installment usage differ?

## 3. Data Scope and Quality

### Source tables

The dataset contains:

| Table | Rows |
|---|---:|
| Orders | 99,441 |
| Order items | 112,650 |
| Payments | 103,886 |
| Reviews | 99,224 |
| Customers | 99,441 |
| Products | 32,951 |
| Sellers | 3,095 |
| Geolocation | 1,000,163 |

### Order coverage

- 98,666 orders contain at least one item row.
- 775 orders do not contain item rows.
- Orders without item rows are concentrated in `unavailable`, `canceled` and `created` statuses.
- Delivered orders are used for commercial GMV and customer value analysis.

### Customer identity

`customer_id` is an order-level customer surrogate. It is almost always unique per order.

`customer_unique_id` identifies the actual customer across orders. It is used for:

- Repeat customer rate
- RFM
- Customer value
- Customer behavior

### Date coverage

Purchase dates range from:

```text
2016-09-04 to 2018-10-17
```

The main analysis window begins in 2017 to avoid the platform's early ramp-up period. August 2018 may have some delivery-outcome censoring because the dataset ends later in 2018.

### Payment reconciliation

Most order item totals reconcile with payment totals. 382 orders differ by more than R$ 0.01, while the median difference is R$ 0.00.

Decision:

- GMV is calculated from order item price.
- Payment amount is analyzed separately.
- Delivered payment amount includes freight and multiple payment records.

### Review deduplication

The review table contains more rows than unique orders. For order-level satisfaction metrics, the latest review per order is retained.

Result:

```text
99,224 review rows
98,673 unique orders with a retained review
```

## 4. Commercial Performance

### Overall performance

| Metric | Result |
|---|---:|
| Delivered GMV | R$ 13,181,027.13 |
| Delivered orders | 96,211 |
| Average order value | R$ 137.00 |
| Delivered order rate | 97.09% |
| Freight revenue | R$ 2,192,092.88 |

### Monthly growth

GMV grew strongly from 2017 into 2018, but year-over-year growth slowed in the later months of the analysis window.

Approximate year-over-year GMV growth:

| Month | 2018 GMV growth vs 2017 |
|---|---:|
| April | 185.8% |
| May | 99.8% |
| June | 102.9% |
| July | 80.2% |
| August | 51.2% |

AOV remained broadly stable, suggesting that order volume rather than larger order value drove most growth.

### Operational incidents

Two periods stand out:

- November 2017
- February-March 2018

During these periods, late delivery and low review rates rose together.

Business interpretation:

> Growth remained positive, but delivery capacity and service quality became increasingly important constraints.

## 5. Customer Value Analysis

RFM snapshot:

```text
2018-08-31
```

Customer base:

```text
93,104 delivered customers
```

### Segment summary

| Segment | Customers | Customer share | Historical GMV share | Repeat rate |
|---|---:|---:|---:|---:|
| Champions | 51 | 0.05% | 0.22% | 100% |
| Loyal / potential loyal | 1,166 | 1.25% | 2.27% | 100% |
| High-value new | 14,592 | 15.67% | 29.65% | 0% |
| Recent promising | 10,699 | 11.49% | 4.49% | 0% |
| Needs attention | 11,274 | 12.11% | 4.79% | 0% |
| At-risk repeat | 1,572 | 1.69% | 3.01% | 100% |
| Dormant high-value | 20,307 | 21.81% | 41.39% | 0% |
| Dormant low-value | 33,443 | 35.92% | 14.17% | 0% |

### High-value new

Characteristics:

- 14,592 customers
- 15.7% of customers
- 29.7% of historical GMV
- One purchase only
- Average customer GMV: R$ 267.79
- Average recency at snapshot: 94.2 days

Recommendation:

> Build a second-purchase program focused on high-value new customers. Prioritize relevant cross-category recommendations, time-limited incentives and onboarding communication.

Important:

- Do not discount indiscriminately.
- Use margin-safe offers because the dataset does not contain product cost.
- Measure campaign uplift rather than raw repeat rate after launch.

### Dormant high-value

Characteristics:

- 20,307 customers
- 21.8% of customers
- 41.4% of historical GMV
- Average customer GMV: R$ 268.66
- Average recency at snapshot: 337.1 days

Recommendation:

> Use personalized win-back campaigns and investigate why these customers stopped purchasing. Because this group is large and historically valuable, avoid treating them as ordinary dormant users.

Potential reasons to investigate:

- Delivery experience
- Product availability
- Price changes
- Competitor alternatives
- Customer-service issues

### Dormant low-value

Characteristics:

- 33,443 customers
- 35.9% of customers
- 14.2% of historical GMV
- Average customer GMV: R$ 55.87

Recommendation:

> Use low-cost automated reactivation. Avoid expensive discounts or one-to-one outreach unless future value prediction identifies a promising subgroup.

### At-risk repeat

Characteristics:

- 1,572 customers
- 1.7% of customers
- 3.0% of historical GMV
- Previous repeat purchasers with low recency scores

Recommendation:

> Prioritize retention alerts and personalized reminders. These customers have already demonstrated repeat behavior.

## 6. Product and Seller Structure

### Category concentration

Top 10 categories contribute approximately:

```text
62.5% of GMV
```

Largest categories:

1. Health and beauty
2. Watches and gifts
3. Bed, bath and table
4. Sports and leisure
5. Computers and accessories

The largest category contributes approximately 9.3% of GMV. The category structure is moderately concentrated.

Recommendation:

> Maintain category breadth while prioritizing cross-category customer development. No single category creates excessive dependency.

### Seller concentration

Top 10 sellers contribute approximately:

```text
13.3% of GMV
```

The largest seller contributes approximately:

```text
1.7% of GMV
```

The seller base is highly diversified.

Recommendation:

> Seller concentration is not an immediate commercial dependency risk. Focus on seller quality, fulfillment consistency and long-tail seller support rather than reducing concentration.

### Seller geography

Seller-state GMV share:

| State | Seller GMV Share |
|---|---:|
| SP | 64.39% |
| PR | 9.30% |
| MG | 7.40% |
| RJ | 6.17% |
| SC | 4.65% |

Interpretation:

> Seller supply is geographically concentrated even though no individual seller dominates.

Potential risk:

- Regional logistics disruption in SP can affect a large share of marketplace supply.
- Long-distance routes may create delivery variability.

### Multi-seller orders

Approximately:

```text
1.32% of delivered orders contain multiple sellers
```

This is low. Most orders can be attributed to a single seller for operational analysis, but multi-seller orders still require careful treatment when assigning reviews or delivery outcomes.

## 7. Delivery and Customer Satisfaction

### Delivery KPIs

| Metric | Result |
|---|---:|
| Average delivery time | 12.48 days |
| Late delivery rate | 6.79% |
| Delivered orders with actual delivery date | 96,203 |
| Late delivered orders | 6,531 |

### Delay and review relationship

| Delivery result | Delivered orders | Reviewed orders | Low reviews | Low review rate | Average review |
|---|---:|---:|---:|---:|---:|
| On time or early | 89,672 | 89,182 | 8,247 | 9.25% | 4.29 |
| Late 1-3 days | 1,869 | 1,851 | 595 | 32.14% | 3.29 |
| Late 4-7 days | 1,802 | 1,748 | 1,183 | 67.68% | 2.10 |
| Late 8+ days | 2,860 | 2,779 | 2,203 | 79.27% | 1.70 |

Interpretation:

> Delivery lateness is strongly associated with low customer reviews. The relationship becomes especially severe for delays longer than seven days.

This is an association, not a causal estimate. A controlled experiment or operational intervention would be required to estimate the causal effect of reducing delays.

### Geographic priorities

States with high late-delivery and low-review rates:

| State | Delivered orders | Late rate | Average delivery days | Low review rate |
|---|---:|---:|---:|---:|
| MA | 713 | 17.53% | 21.47 | 20.03% |
| CE | 1,273 | 13.83% | 21.17 | 17.21% |
| BA | 3,253 | 12.17% | 19.28 | 17.02% |
| RJ | 12,310 | 12.14% | 15.22 | 18.33% |
| PA | 942 | 11.25% | 23.71 | 17.98% |

RJ is the highest-priority market because it combines:

- Large order volume
- High late-delivery rate
- High low-review rate

Recommended operational actions:

1. Prioritize RJ for carrier and route review.
2. Analyze BA, CE and MA by route and seller.
3. Correct estimated delivery dates for long-tail routes.
4. Monitor the 8+ day delay tail separately.
5. Improve customer communication for orders at risk of long delays.

## 8. Payment Behavior

Delivered-order payment summary:

| Payment type | Payment orders | Payment value | Value share | Average order payment | Average installments |
|---|---:|---:|---:|---:|---:|
| Credit card | 74,095 | R$ 12.06M | 78.45% | R$ 162.81 | 3.50 |
| Boleto | 19,140 | R$ 2.76M | 17.97% | R$ 144.32 | 1.00 |
| Voucher | 3,670 | R$ 0.34M | 2.23% | R$ 93.27 | 1.00 |
| Debit card | 1,483 | R$ 0.21M | 1.35% | R$ 140.38 | 1.00 |

Findings:

- Credit cards dominate payment value.
- Credit-card orders have the highest average payment amount and installment usage.
- Voucher orders contain more payment records than orders, indicating frequent combination with other payment methods.

Recommendations:

1. Ensure a reliable and transparent installment experience for credit-card users.
2. Keep Boleto support because it represents a substantial customer segment.
3. Analyze voucher usage together with promotion cost and conversion, which are not available in the current data.

## 9. Delivery Risk Model

### Objective

Rank orders by the likelihood of arriving after the estimated delivery date using only information available at order creation.

### Validation design

| Dataset | Period | Orders |
|---|---|---:|
| Train | 2017 | 43,426 |
| Validation | 2018-01 to 2018-03 | 20,627 |
| Test | 2018-04 to 2018-08 | 32,150 |

### Selected model

Enhanced Logistic Regression with:

- Order characteristics
- Product weight and volume
- Customer and seller states
- Straight-line distance
- Time-safe route and seller history
- Customer-state and category history

### Test performance

| Metric | Value |
|---|---:|
| ROC-AUC | 0.6864 |
| PR-AUC | 0.1078 |
| Random PR-AUC | 0.0442 |
| Top 10% Precision | 12.53% |
| Top 10% Recall | 28.36% |
| Top 10% Lift | 2.84 |

### Risk-band result

| Risk band | Actual late rate |
|---|---:|
| Extreme | 15.11% |
| High | 9.96% |
| Medium | 6.31% |
| Low | 3.17% |

The risk bands create a monotonic gradient, supporting the model as a prioritization tool.

### Model conclusion

The model is useful for concentrating risk but not strong enough for automatic decisions:

- More than 70% of actual late orders are not captured at a 10% alert capacity.
- Most flagged orders will not be late.
- Temporal distribution shift affects probability calibration.

## 10. Prioritized Recommendations

### Immediate actions

1. Launch a second-purchase program for High-value new customers.
2. Prioritize personalized win-back for Dormant high-value customers.
3. Investigate long-tail delivery delays in RJ, BA, CE and MA.
4. Monitor deliveries exceeding the estimated date by more than seven days.
5. Use low-cost automated campaigns for Dormant low-value customers.

### Medium-term actions

1. Build route-level delivery SLAs.
2. Improve estimated delivery dates for difficult routes.
3. Create seller scorecards covering volume, defects and delivery consistency.
4. Add controlled experiments for customer reactivation and delivery interventions.
5. Track payment method performance after delivering faster or more predictable service.

### Data improvements

1. Add carrier and service-level identifiers.
2. Add road distance and route quality.
3. Add warehouse processing timestamps.
4. Add delivery attempts and failure reasons.
5. Add promotion, discount and product-cost data.
6. Add post-2018 operational data before production model development.

## 11. Risks and Limitations

### Analytical limitations

- Profit and margin cannot be calculated.
- Discount and promotion effectiveness cannot be measured directly.
- Product-level review attribution is unreliable.
- Seller delivery performance is difficult to attribute for multi-seller orders.
- Review text coverage is incomplete.

### Model limitations

- ROC-AUC remains below 0.70.
- Probability calibration is affected by distribution shift.
- The model has already used the existing test set; further development needs a fresh holdout.
- Correlation should not be presented as causal impact.

### Operational limitations

- The data is historical and does not represent current Olist conditions.
- Regional and carrier structures may have changed.
- Estimated delivery dates may reflect business rules unavailable in the data.

## 12. Conclusion

Olist demonstrates substantial marketplace scale and category breadth, but future value creation is constrained by two issues:

1. Customers rarely repurchase.
2. Delivery delays substantially reduce customer satisfaction.

The recommended business focus is therefore:

```text
Convert high-value new customers
Recover dormant high-value customers
Reduce long-tail delivery delays
Control reactivation cost for low-value customers
```

The project should be presented as an end-to-end business analytics case with evidence and limitations, not as a production-ready predictive system.

## 13. Appendix

- [Metric dictionary](metric_dictionary.md)
- [Delivery risk model card](model_card.md)
- [Project README](../README.md)

