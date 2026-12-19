@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul || goto :python_missing
    py -3.12 -m venv ".venv" || goto :setup_failed
)

call ".venv\Scripts\activate.bat" || goto :setup_failed
python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)"
if errorlevel 1 goto :python_version

python -c "import streamlit, pandas, pyarrow, plotly, sklearn" >nul 2>nul
if errorlevel 1 (
    python -m pip install -r requirements.txt || goto :setup_failed
)

for %%F in (
    "data\processed\summary.json"
    "data\processed\daily_country.parquet"
    "data\processed\daily_product.parquet"
    "data\processed\monthly.parquet"
    "data\processed\countries.parquet"
    "data\processed\hourly.parquet"
    "data\processed\returns_monthly.parquet"
    "data\processed\top_products.parquet"
    "data\processed\customers.parquet"
    "data\processed\snapshot.parquet"
    "data\processed\test_predictions.parquet"
    "data\processed\test_predictions_all.parquet"
    "data\processed\feature_weights.parquet"
) do if not exist "%%~F" (
    echo Required processed file is missing: %%~F
    echo Restore the processed results or run "python -m src.pipeline" explicitly.
    exit /b 1
)

python -m streamlit run dashboard\app.py --server.port 8502
exit /b %errorlevel%

:python_missing
echo Python Launcher was not found. Install Python 3.12 and ensure "py -3.12" works.
exit /b 1

:python_version
echo The .venv must use Python 3.12. Recreate it with "py -3.12 -m venv .venv".
exit /b 1

:setup_failed
echo Dashboard setup failed. See the error above.
exit /b 1
