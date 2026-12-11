# Olist Commerce Lens

Interactive Streamlit version of the Olist ecommerce analytics project.

## Pages

- Executive overview
- Ask Olist natural-language analytics
- Customer RFM segments
- Product and seller structure
- Delivery and satisfaction
- Payment behavior
- Methodology and model notes

## Run Locally

From the project root:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run website\app.py
```

The app reads small aggregated CSV files from `website/data`.

## Ask Olist

The current release includes a deterministic no-key fallback:

```text
question
-> local intent recognition
-> fixed read-only analytics tool
-> concise answer
-> chart or table evidence
```

It supports overall KPIs, monthly metrics, customer segments, categories,
sellers, state delivery performance, payment methods, delay buckets, model
summary questions, and exact 32-character order-ID lookup.

The fallback never executes arbitrary SQL and never invents a metric. When a
question is unsupported, it explains the current scope and returns example
questions. API-key based LLM understanding can be added later without changing
the analytics tools.

Run the automated checks:

```powershell
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -v
```

Regenerate them from DuckDB:

```powershell
& ".\.venv\Scripts\python.exe" scripts\13_export_website_data.py
```

## Deployment

For Streamlit Community Cloud:

1. Publish the repository to GitHub.
2. Select `website/app.py` as the entry point.
3. Keep `requirements.txt` at the repository root.
4. Ensure the `website/data` and `powerbi/screenshots` directories are present.

The raw CSV files and DuckDB database are not required at runtime.
