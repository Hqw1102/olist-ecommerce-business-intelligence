# Power BI Build Guide

> Current target: five-page business dashboard  
> Report status: `v0.1-preview`

## Scope

Visible report pages:

1. 经营总览
2. 客户价值
3. 商品与卖家
4. 配送与满意度
5. 支付方式

Out of scope for the current PBIX:

- Standalone late-delivery model page
- Live ML scoring inside Power BI
- Text sentiment dashboard

The delivery risk model is documented in:

- `notebooks/01_delivery_model_visuals.ipynb`
- `docs/model_card.md`
- `reports/`

## Imported Tables

Power BI imports these files from `data/powerbi`:

```text
dim_date.parquet
dim_customer_profile.parquet
dim_products.parquet
dim_sellers.parquet
dim_payment_type.parquet
fact_orders.parquet
fact_order_items.parquet
fact_payments.parquet
model_late_delivery_scores.parquet
```

`model_late_delivery_scores` is optional when the model page is removed. It can remain in the semantic model without a report page.

## Model Relationships

| One side | Many side |
|---|---|
| `dim_date[date_day]` | `fact_orders[purchase_date]` |
| `dim_date[date_day]` | `fact_order_items[purchase_date]` |
| `dim_date[date_day]` | `fact_payments[purchase_date]` |
| `dim_customer_profile[customer_unique_id]` | `fact_orders[customer_unique_id]` |
| `dim_customer_profile[customer_unique_id]` | `fact_order_items[customer_unique_id]` |
| `dim_customer_profile[customer_unique_id]` | `fact_payments[customer_unique_id]` |
| `dim_products[product_id]` | `fact_order_items[product_id]` |
| `dim_sellers[seller_id]` | `fact_order_items[seller_id]` |
| `dim_payment_type[payment_type_key]` | `fact_payments[payment_type_key]` |

Relationship configuration:

- Active
- One-to-many
- Single-direction filtering from dimension to fact
- Do not create direct fact-to-fact relationships unless a dedicated analysis requires them

## Date and Status Conventions

`dim_date` must be marked as the report date table using:

```text
dim_date[date_day]
```

Default analysis date range:

```text
2017-01-01 to 2018-08-31
```

Order-level business metrics use:

```text
fact_orders[is_delivered] = 1
```

Payment metrics separately use:

```text
fact_payments[is_delivered] = 1
```

## Page 1: 经营总览

Recommended visuals:

- Delivered GMV
- Delivered Orders
- Average Order Value
- Repeat Customer Rate
- Low Review Rate
- Late Delivery Rate
- Monthly GMV trend
- Monthly order trend
- Order status distribution
- Category GMV Top 10

Primary conclusion:

> Growth remained positive, but repeat purchasing is low and delivery quality is a major customer-experience constraint.

## Page 2: 客户价值

Use the fixed RFM snapshot:

```text
2018-08-31
```

Recommended visuals:

- Customer count
- Repeat customer rate
- Average customer GMV
- High-value new customer count
- Dormant high-value customer count
- Customer-share versus GMV-share bubble chart
- Customer segment action table
- Recency distribution

Primary conclusion:

> High-value new and dormant high-value customers together account for about 71% of historical GMV.

## Page 3: 商品与卖家

Recommended visuals:

- Delivered Item GMV
- Active sellers
- Average item price
- Top 10 category GMV share
- Top 10 seller GMV share
- Category GMV Top 10
- Seller-state GMV Top 10
- Top seller table

Primary conclusion:

> Categories are moderately concentrated, sellers are highly diversified, and seller supply is geographically concentrated in SP.

## Page 4: 配送与满意度

Recommended visuals:

- Average delivery days
- Late delivery rate
- Average review score
- Low review rate
- Low-review rate by delay bucket
- Monthly late-rate and low-review-rate trend
- State delivery and satisfaction table

Primary conclusion:

> Delays longer than seven days are strongly associated with low customer reviews.

Do not describe this relationship as causal.

## Page 5: 支付方式

Recommended visuals:

- Delivered payment amount
- Delivered payment orders
- Average payment per order
- Credit-card payment share
- Payment value mix
- Average payment per order by payment type
- Payment-method detail table

Primary conclusion:

> Credit cards dominate delivered payment value, while Boleto remains a material alternative payment channel.

## Known DAX Fixes

### Category share

If the category visual groups by a calculated label column, `REMOVEFILTERS` must remove the axis field actually used by the visual.

Preferred approach:

```text
Use dim_products[product_category] as the visual axis.
```

Measure:

```DAX
Category GMV Share =
DIVIDE (
    [Delivered Item GMV],
    CALCULATE (
        [Delivered Item GMV],
        REMOVEFILTERS ( dim_products[product_category] )
    )
)
```

### Seller share

For a global platform share, remove all seller-table filters in the denominator:

```DAX
Seller GMV Share =
DIVIDE (
    [Delivered Item GMV],
    CALCULATE (
        [Delivered Item GMV],
        REMOVEFILTERS ( dim_sellers )
    )
)
```

For a seller's share within its state:

```DAX
Seller GMV Share Within State =
DIVIDE (
    [Delivered Item GMV],
    CALCULATE (
        [Delivered Item GMV],
        REMOVEFILTERS (
            dim_sellers[seller_id],
            dim_sellers[Seller Short ID]
        )
    )
)
```

### State filters

Every state row must display a different order count. If all states show the same total:

1. Prefer using `fact_orders[customer_state]` for order-level visuals.
2. Verify the `dim_customer_profile → fact_orders` relationship.
3. Apply the fixed date-range page filter.

### Delivery bucket sorting

The sort column must not reference the text bucket column to avoid a circular dependency:

```DAX
Delivery Delay Sort =
VAR DelayDays = fact_orders[delivery_vs_estimate_days]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( fact_orders[order_delivered_customer_date] ), 5,
        fact_orders[is_late] = 0, 1,
        DelayDays <= 3, 2,
        DelayDays <= 7, 3,
        4
    )
```

## Report Acceptance Checklist

### Global

- All pages use the same canvas size and background.
- Date filter is consistent across pages.
- Numbers use consistent currency and percent formats.
- Technical IDs are hidden from report view.
- Navigation buttons work.

### Data correctness

- Delivered orders show approximately 96,211 in the analysis window.
- Category shares sum to approximately 100%.
- Seller global shares sum to approximately 100% when all sellers are visible.
- State-level order counts are not identical across states.
- Payment amount uses the correct delivered-status filter.
- Review metrics use only orders with reviews.

### Visual quality

- No horizontal scrollbars inside cards.
- No labels overlap.
- No more than three primary visuals per page.
- Risk or exception colors are reserved for actual exceptions.
- Every page has one concise business conclusion.

## Screenshot Plan

After the PBIX is finalized, export:

```text
powerbi/screenshots/01-overview.png
powerbi/screenshots/02-customers.png
powerbi/screenshots/03-products-sellers.png
powerbi/screenshots/04-delivery-satisfaction.png
powerbi/screenshots/05-payments.png
```

Use a consistent aspect ratio and resolution.

## Refresh Workflow

1. Rebuild `data/olist.duckdb`.
2. Run `scripts/12_export_powerbi.py`.
3. Open the PBIX.
4. Refresh imported Parquet queries.
5. Validate the current date range and delivered-status filters.
6. Save the PBIX and update dashboard screenshots.
