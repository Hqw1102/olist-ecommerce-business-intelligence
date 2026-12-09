# Power BI Screenshots

These screenshots represent the current `v0.1-preview` Power BI report.

The dashboard layout, DAX definitions and page styling may change in later versions.

## Files

| File | Report page |
|---|---|
| `00-dashboard-grid.png` | Five-page overview |
| `01-overview.png` | 经营总览 |
| `02-customers.png` | 客户价值 |
| `03-products-sellers.png` | 商品与卖家 |
| `04-delivery-satisfaction.png` | 配送与满意度 |
| `05-payments.png` | 支付方式 |

The hidden tooltip page is intentionally excluded.

## Re-export Workflow

1. Save the latest PBIX.
2. In Power BI Desktop select:

```text
File
→ Export
→ Export to PDF
```

3. Replace:

```text
powerbi/olist_ecommerce_analytics.pdf
```

4. Render PDF pages to PNG:

```powershell
pdftoppm -png -r 100 powerbi\olist_ecommerce_analytics.pdf powerbi\screenshots\page
```

5. Rename pages in report order:

```text
page-1.png → 01-overview.png
page-2.png → 02-customers.png
page-3.png → 03-products-sellers.png
page-4.png → 04-delivery-satisfaction.png
page-5.png → 05-payments.png
```

6. Recreate the five-page contact sheet and update this README if page order changes.

## Quality Checklist

- Date and delivered-status filters match the analytical definitions.
- No visual is clipped or blank.
- Text remains legible at browser display size.
- No hidden tooltip or development page is included.
- Seller and category shares sum correctly.
- All five pages use the same visual theme.
