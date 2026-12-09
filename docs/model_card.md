# Delivery Risk Model Card

## Model Overview

Model name:

```text
Enhanced Logistic Regression Delivery Risk Model
```

Version:

```text
v0.1-preview
```

Objective:

> Estimate the relative priority of an order for late-delivery review using information available at or before order creation.

The model is a risk-ranking tool. It is not an automatic delivery promise, cancellation system, refund system, or causal model.

## Prediction Target

```text
is_late = 1
```

when:

```text
actual delivery date > estimated delivery date
```

Otherwise:

```text
is_late = 0
```

Orders without an actual delivery date are excluded from training and evaluation.

## Dataset Split

| Dataset | Period | Orders |
|---|---|---:|
| Train | 2017-01-05 to 2017-12-31 | 43,426 |
| Validation | 2018-01-01 to 2018-03-31 | 20,627 |
| Test | 2018-04-01 to 2018-08-29 | 32,150 |

Chronological splitting is used instead of random splitting to simulate future deployment and detect temporal distribution shift.

## Input Features

Order and product:

- estimated delivery days
- item lines
- SKU count
- seller count
- category count
- product GMV
- freight value and freight ratio
- average item price
- product weight and volume
- missing product dimension flags

Geography and route:

- customer state
- dominant seller state
- cross-state delivery indicator
- cross-state item share
- straight-line customer-to-seller distance

Time:

- purchase month
- purchase day of week
- purchase hour
- weekend indicator

Time-safe historical behavior:

- route orders in the previous 30 and 90 days
- route late-delivery rate in the previous 30 and 90 days
- route average delivery days in the previous 90 days
- seller orders and late-delivery rate in the previous 90 days
- seller average delivery days in the previous 90 days
- customer-state orders, late rate and average delivery days in the previous 90 days
- product-category orders, late rate and average delivery days in the previous 90 days
- hierarchical fallback late-rate feature

## Leakage Controls

Historical features use only orders whose actual delivery timestamp/date is strictly before the current order's purchase date.

Validation confirmed:

```text
route_history_leakage = 0
seller_history_leakage = 0
state_history_leakage = 0
category_history_leakage = 0
```

Actual delivery date, actual delay days, review score and low-review flags are not model inputs.

## Models Compared

| Model | Validation ROC-AUC | Validation PR-AUC |
|---|---:|---:|
| Enhanced Logistic Regression | 0.7223 | 0.2994 |
| LightGBM | 0.6971 | 0.2863 |
| CatBoost | 0.6895 | 0.2348 |
| HistGradientBoosting | 0.6732 | 0.2160 |

The enhanced logistic regression was selected because the main operational objective is risk ranking and it performed best on validation ranking metrics.

## Final Test Performance

| Metric | Value |
|---|---:|
| Test orders | 32,150 |
| Actual late orders | 1,421 |
| Actual late rate | 4.42% |
| ROC-AUC | 0.6864 |
| PR-AUC | 0.1078 |
| Random PR-AUC baseline | 0.0442 |
| PR-AUC lift over random | 2.44x |
| Brier Score | 0.0415 |
| Log Loss | 0.1771 |

Alert-capacity results:

| Capacity | Flagged Orders | Late Orders Caught | Precision | Recall | Lift |
|---|---:|---:|---:|---:|---:|
| Top 5% | 1,608 | 243 | 15.11% | 17.10% | 3.42 |
| Top 10% | 3,215 | 403 | 12.53% | 28.36% | 2.84 |
| Top 20% | 6,430 | 606 | 9.42% | 42.65% | 2.13 |
| Top 30% | 9,645 | 778 | 8.07% | 54.75% | 1.83 |

## Risk Bands

Risk bands are calculated within each chronological data split using risk rank.

| Band | Definition |
|---|---|
| Extreme | Top 5% risk rank |
| High | Next 5% |
| Medium | Next 10% |
| Low | Remaining 80% |

Test-set actual late rates:

| Band | Orders | Actual Late Rate |
|---|---:|---:|
| Extreme | 1,608 | 15.11% |
| High | 1,607 | 9.96% |
| Medium | 3,215 | 6.31% |
| Low | 25,720 | 3.17% |

The monotonic risk gradient supports the model as a prioritization tool.

## Intended Use

Appropriate uses:

- Rank orders for manual logistics review.
- Identify states, routes and sellers with elevated risk.
- Allocate limited customer-service capacity.
- Support scenario analysis and operational diagnostics.
- Demonstrate time-aware predictive modeling in a portfolio.

## Not Intended For

Do not use the model to:

- Guarantee that an individual order will arrive late.
- Cancel orders automatically.
- Promise refunds or compensation.
- Replace carrier or warehouse tracking.
- Claim causality between historical features and delivery outcomes.
- Make high-impact decisions without human review.

## Limitations

- Test ROC-AUC is below 0.70, indicating limited discrimination.
- Top 10% alert precision is only about 12.5%, so most flagged orders will not be late.
- The validation period had a substantially higher late rate than the test period.
- The dataset ends in 2018 and does not represent current logistics conditions.
- Straight-line distance is not road distance.
- Location is aggregated primarily at state and ZIP-prefix level.
- Carrier, route congestion, weather, warehouse processing and delivery attempts are unavailable.
- Product-level review attribution is unreliable because reviews are attached to orders.
- The model has been evaluated on the existing test set; further model selection requires a fresh out-of-time holdout.

## Probability Interpretation

The score can be displayed as a relative risk score and percentile.

For business dashboards, prefer:

```text
Risk percentile
Risk band
Alert priority
Primary contributing factors
```

Avoid presenting the raw score as:

```text
This order has a 12% chance of being late
```

without rolling calibration and base-rate monitoring.

## Reproducibility

Model input table:

```text
model_order_features_v2
```

Model output table:

```text
model_late_delivery_scores
```

Primary model artifact:

```text
models/late_delivery_logistic_enhanced.joblib
```

Calibration artifact:

```text
models/late_delivery_platt_calibrator.joblib
```

Training and comparison code is documented in:

```text
notebooks/01_delivery_model_visuals.ipynb
scripts/10_train_logistic_delivery.py
```

## Version History

### v0.1-preview

- Initial time-based validation
- Core and enhanced feature comparison
- Logistic Regression, HGB, LightGBM and CatBoost comparison
- Final test evaluation
- Risk-band scoring and Power BI export

## Ownership and Data Use

Dataset:

```text
Brazilian E-Commerce Public Dataset by Olist
```

License:

```text
CC BY-NC-SA 4.0
```

The model is intended for learning and portfolio demonstration. Any real-world reuse requires updated data, operational validation, monitoring and human oversight.
