# Official Big Data Project Requirements Audit

**Rubric source:** [Big_Data_Project_Requirements_Phase_Deliverables.pdf](Big_Data_Project_Requirements_Phase_Deliverables.pdf).  
**Project dataset:** UCI Online Retail II (2012), not the separate, older UCI Online Retail dataset used in the supplied reference report. Results in this audit come from this workspace's processed outputs, not the reference report.

Status meanings: **Met** is supported by inspected source, generated artifacts, or an executed check; **Partial** means the technical work is present but an explicit human/course requirement remains; **Not met** means the requirement is not currently evidenced.

## Phase 1 — Team and dataset selection

| Requirement | Status | Implementation / evidence |
|---|---|---|
| Team of 5–7 students with names/IDs | **Partial** | `docs/Project_Proposal.md`, `report/Project_Report.pdf`, and `presentation/Project_Presentation.pptx` deliberately use placeholders. The team must provide and verify the real roster; no names or IDs have been invented. |
| Select and describe a relevant dataset from an approved/recommended source | **Met** | `data/raw/online_retail_II.xlsx`, `docs/DATASET.md`, `src/config.py`; UCI dataset DOI 10.24432/C5CG6D, CC BY 4.0. |
| Proposal includes source/link, attribution, problem, questions, and approach | **Met** | `docs/Project_Proposal.md` and `docs/Project_Proposal.pdf`. |

## Phase 2 — Data preprocessing and Spark processing

| Requirement | Status | Implementation / evidence |
|---|---|---|
| Preserve and inspect both source sheets and document schema | **Met** | `src/ingest.py`, `data/processed/summary.json`; Year 2009–2010 has 525,461 rows and Year 2010–2011 has 541,910 rows. The workbook contains 1,067,371 rows and eight documented fields. |
| Measure missing values and apply explicit data-quality rules | **Met** | `src/cleaning.py`, `notebooks/01_ingestion_and_cleaning.ipynb`; 235,287 missing customer IDs and 4,275 missing descriptions are measured. No customer IDs are imputed. Invalid/non-sale, returns/cancellations, non-merchandise and accounting adjustments are separately classified. |
| Check overlapping records and remove exact duplicates | **Met** | `src/cleaning.py`, `data/processed/summary.json`; 22,523 overlap rows were identical in both directions across the two sheets; 11,812 exact duplicates were removed. |
| Use meaningful Apache Spark processing rather than a Pandas replacement | **Met** | `src/pipeline.py`, `src/cleaning.py`, `src/rfm.py`, `src/model.py`; the pipeline uses Spark DataFrames, explicit schemas, transformations, `exceptAll`, joins, aggregations, Spark SQL, window functions, and Spark MLlib. Pandas is used for compact reporting/dashboard artifacts, not as the main processing engine. |
| Materialize reproducible processed outputs | **Met** | `data/processed/*.parquet` and `data/processed/summary.json`; final pipeline execution completed successfully on Windows. The dashboard reads these outputs and does not initialize Spark. |
| Demonstrate processing in executed notebook(s) | **Met** | `notebooks/01_ingestion_and_cleaning.ipynb`, `notebooks/02_exploratory_analysis.ipynb`, and `notebooks/03_rfm_repurchase_and_models.ipynb`; all 19 code cells across the three notebooks executed with zero notebook error outputs. |

## Phase 3 — EDA and project-specific analysis

| Requirement | Status | Implementation / evidence |
|---|---|---|
| Explore sales by time, country, product, and other relevant dimensions | **Met** | `notebooks/02_exploratory_analysis.ipynb`, `data/processed/monthly.parquet`, `countries.parquet`, `top_products.parquet`, `hourly.parquet`, `daily_product.parquet`. |
| Perform a project-specific customer/repurchase analysis | **Met** | `src/rfm.py`, `notebooks/03_rfm_repurchase_and_models.ipynb`; 60-day window is 2011-10-11 through 2011-12-09 inclusive; 2,020 of 5,498 eligible customers returned (36.74%). |
| Evaluate predictive models with appropriate metrics | **Met** | `src/model.py`, `data/processed/summary.json`, `test_predictions_all.parquet`, and notebook 03; chronological train/validation/test splits, Logistic Regression, Random Forest and recency baseline; accuracy, precision, recall, F1, ROC AUC, PR AUC, confusion matrices and curves are produced from held-out predictions. |
| Report model trade-offs without overstating results | **Met** | Validation ROC AUC selects Random Forest (0.8147 vs 0.8136). On test, Random Forest ROC AUC is 0.7893 and PR AUC 0.7178; Logistic Regression test F1 is higher (0.5633 vs 0.5547). The report and presentation distinguish validation selection from test evaluation. |

## Phase 4 — Interactive dashboard

| Requirement | Status | Implementation / evidence |
|---|---|---|
| Dashboard has a clear title, description, relevant KPIs and visualizations | **Met** | `dashboard/app.py`; real processed outputs, seven sections, Plotly charts and KPI cards. |
| Provide relevant filters and selections | **Met** | `dashboard/app.py`; date and country filters, product filters where applicable, customer-segment and model selectors, reset control, and CSV export controls. Section captions explain filter scope. |
| Communicate meaningful business findings and model results | **Met** | `dashboard/app.py`; business signals and model metrics are calculated from processed data/predictions, not hardcoded. |
| Keep dashboard responsive and avoid unnecessary pipeline work at startup | **Met** | `dashboard/data_access.py`, `dashboard/app.py`, `start_dashboard.bat`; cached Parquet loading; no Spark startup or pipeline execution when outputs exist. |
| Verify all pages and browser connection | **Met** | Real browser check on port 8502: all seven sections rendered; chart counts were 2, 3, 2, 3, 1, 4, and 1; each section had one export button; browser console/page errors were absent and `ws://localhost:8502/_stcore/stream` opened. |

## Phase 5 — Integration and presentation

| Requirement | Status | Implementation / evidence |
|---|---|---|
| Submit source code, notebooks, dataset attribution, and reproducible setup instructions | **Met** | `src/`, `dashboard/`, `notebooks/`, `tests/`, `docs/DATASET.md`, `README.md`, `requirements.txt`, and `start_dashboard.bat`. |
| Provide a concise report with method, results, limitations, and dashboard evidence | **Met** | `report/Project_Report.pdf` and its data-driven source `report/build_report.py`; contains real dashboard screenshots and results from `data/processed/summary.json`. |
| Provide presentation/demo materials with actual results and dashboard evidence | **Met** | `presentation/Project_Presentation.pptx`, `presentation/build_deck.js`, and `presentation/export_data.py`. |
| Provide architecture and processing-flow diagrams | **Met** | `docs/project_architecture.png` / `.svg` and `docs/data_processing_flow.png` / `.svg`, generated by `docs/build_diagrams.py`. |
| Provide requirements audit and final verification record | **Met** | This checklist and root-level `FINAL_VERIFICATION.md`. |
| Complete final team identity and confirm university submission details | **Partial** | Replace the roster placeholders with the actual 5–7 student names/IDs, confirm any cover-page/course metadata, and obtain any required instructor sign-off. |

## Verified dataset results

- 1,067,371 original rows; 22,523 verified overlap rows; 11,812 exact duplicate rows removed; 1,033,036 rows after de-duplication.
- 1,003,214 classified sale lines; £19,642,692.15 gross sales; 39,516 orders; 11,187,774 units; 5,852 customers with usable IDs.
- Returns/cancellations are reported separately and are not netted from gross merchandise sales.
- Full source metrics and model results are in `data/processed/summary.json`; processed Parquet artifacts are in `data/processed/`.

The supplied reference report describes a different UCI dataset. Its metrics and analytical conclusions have not been used as evidence for this project.
