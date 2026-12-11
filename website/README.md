# Olist Commerce Lens

Interactive Streamlit version of the Olist ecommerce analytics project.

## Pages

- Executive overview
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
