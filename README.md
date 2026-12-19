# Online Retail II: Sales and Customer Behaviour

PySpark pipeline, three notebooks, Streamlit dashboard, report and slides.

## Requirements
- Windows: Python 3.12.7 is the verified interpreter; the dashboard typically needs about 4 GB RAM.
  Python 3.15 is not supported in this project environment; its pandas build crashed natively.
- The verified environment uses Streamlit 1.68.0, Tornado 6.6.2, PyArrow 26.0.1, Pandas 2.2.3,
  NumPy 2.2.6, Plotly 7.2.0 and PySpark 3.5.10. `requirements.txt` pins the direct dependencies.
- Java 11 is needed only when running the Spark pipeline. The dashboard reads processed Parquet
  files and does not start Spark.

## Run
Windows (PowerShell, from the project folder). To preserve the existing `.venv`, launch it directly:

    .\.venv\Scripts\python.exe -m streamlit run dashboard\app.py --server.port 8502

Alternatively, double-click `start_dashboard.bat`; it uses `.venv`, checks Python 3.12, required
packages and all processed outputs, and starts Streamlit on port 8502. It will not rebuild data or
initialize Spark. `run_windows.bat` remains an alias for this launcher.

For a fresh setup only (when `.venv` does not already exist):

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

To explicitly rebuild processed results (requires Java 11):

    .\.venv\Scripts\python.exe -m src.pipeline

Verification:

    .\.venv\Scripts\python.exe -m pip check
    .\.venv\Scripts\python.exe -m pytest -q
    .\.venv\Scripts\python.exe notebooks\_build.py

Linux / macOS:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m src.pipeline
    .venv/bin/python -m streamlit run dashboard/app.py
    .venv/bin/python -m pytest -q
    .venv/bin/python notebooks/_build.py

The submission ZIP contains processed results, so the dashboard starts without rerunning Spark.
After capturing the dashboard screenshots, generate the academic artifacts from the Windows
project folder with:

    .\.venv\Scripts\python.exe docs\build_diagrams.py
    .\.venv\Scripts\python.exe docs\build_proposal.py
    .\.venv\Scripts\python.exe report\build_report.py
    .\.venv\Scripts\python.exe presentation\export_data.py

The presentation build requires Node.js. Install its locked dependency once, then build:

    Push-Location presentation
    npm ci
    npm run build
    Pop-Location

## Dataset
Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. DOI 10.24432/C5CG6D. CC BY 4.0.
https://archive.ics.uci.edu/dataset/502/online+retail+ii

The untouched workbook is in `data/raw/`. If it is missing, the pipeline downloads it; if that fails, download
https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip and extract `online_retail_II.xlsx` there.
Columns are Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country.

## Layout
`src/` pipeline (ingest, cleaning, rfm, model) · `notebooks/` · `dashboard/` · `tests/` · `report/` ·
`presentation/` · `docs/` requirements audit · `data/`

## Interpreting results
Sales are gross merchandise sales. Cancelled orders are not netted off (see the report, section 5).
