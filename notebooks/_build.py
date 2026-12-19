"""Regenerate and execute the notebooks: python notebooks/_build.py"""
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).parent
SETUP = """import sys, json
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent))
import pandas as pd, matplotlib.pyplot as plt
from pyspark.sql import functions as F
from src.config import *
from src.ingest import ingest
from src.spark_utils import get_spark, read_sheet
from src.cleaning import merge_sheets, classify
from src.rfm import features, segment
spark = get_spark()
meta = ingest()
s1, s2 = read_sheet(spark, 1), read_sheet(spark, 2)
merged, overlap = merge_sheets(s1, s2)
clean = classify(merged.dropDuplicates()).cache()
sales = clean.filter("disposition = 'sale'").cache()"""
M, C = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
BOOKS = {
 "01_ingestion_and_cleaning": [
  M("# 1. Ingestion and cleaning\nSource: Chen, D. (2012). *Online Retail II*. UCI. DOI 10.24432/C5CG6D (CC BY 4.0).\n"
    "Columns in this release are `Invoice`, `Price` and `Customer ID` (InvoiceNo, UnitPrice and CustomerID elsewhere)."), C(SETUP),
  C("print(meta['sheets']); merged.printSchema(); merged.show(5, False)"),
  M("## Sheet overlap\nBoth sheets contain 1-9 December 2010. The copy is removed once, after `exceptAll` shows it is identical."),
  C("overlap"), M("## Missing values\nRows without a customer ID stay in sales totals and are left out of customer analysis. "
    "A missing description does not affect any measure. No values are imputed."),
  C("merged.select([F.sum(F.col(c).isNull().cast('int')).alias(c) for c in merged.columns]).toPandas().T"),
  M("## Line dispositions (applied in order, after exact-duplicate removal)\nCancellation/return; zero or nonpositive; "
    "accounting adjustment (`A` invoice); non-merchandise (stock code without five leading digits); sale."),
  C("clean.groupBy('disposition').agg(F.count('*').alias('rows'), F.round(F.sum('amount'),2).alias('GBP')).show()"),
  C("clean.filter(\"disposition='non_merchandise'\").groupBy('stock_code').count().orderBy(F.desc('count')).show(15)"),
  C("spark.stop()")],
 "02_exploratory_analysis": [
  M("# 2. Exploratory analysis with Spark DataFrames and Spark SQL"), C(SETUP + "\nsales.createOrReplaceTempView('sales')"),
  C("m = spark.sql(\"SELECT date_format(date,'yyyy-MM') month, SUM(amount) revenue FROM sales GROUP BY 1 ORDER BY 1\").toPandas()\n"
    "m.plot(x='month', y='revenue', figsize=(10,4), marker='o', title='Monthly gross sales (GBP)'); plt.show()"),
  M("December 2011 is partial (to the 9th), so it must not be compared with full months."),
  C("sales.groupBy('country').agg(F.sum('amount').alias('revenue')).orderBy(F.desc('revenue')).limit(8).toPandas()"
    ".plot.barh(x='country', y='revenue', title='Top countries'); plt.gca().invert_yaxis(); plt.show()"),
  C("sales.groupBy('stock_code').agg(F.first('description').alias('description'), F.sum('amount').alias('revenue'))"
    ".orderBy(F.desc('revenue')).show(10, False)"),
  C("sales.groupBy(F.hour('invoice_ts').alias('hour')).agg(F.sum('amount').alias('revenue')).orderBy('hour')"
    ".toPandas().plot.bar(x='hour', y='revenue', title='Sales by hour'); plt.show()"),
  M("## Join\nA broadcast join adds a region to each line."),
  C("r = spark.createDataFrame([('United Kingdom','UK')], 'country string, region string')\n"
    "sales.join(F.broadcast(r), 'country', 'left').fillna({'region':'International'})"
    ".groupBy('region').agg(F.round(F.sum('amount'),2).alias('revenue')).show()"),
  C("spark.stop()")],
 "03_rfm_repurchase_and_models": [
  M("# 3. RFM, 60-day repurchase and models\nRecency = days since last purchase; frequency = distinct invoices; "
    "monetary = gross merchandise spend. Each gets a 1-5 score from its cumulative distribution (ties share a score).\n\n"
    "Features use dates strictly before a cutoff. The label is 1 if the customer buys in the 60 days starting at the cutoff."),
  C(SETUP + "\nfrom src.rfm import labelled\nfrom src.model import train_and_evaluate"),
  C("snap = segment(features(sales, TEST_CUTOFF)).join(labelled(sales, TEST_CUTOFF, window_end(TEST_CUTOFF))"
    ".select('customer_id','repurchased'), 'customer_id')\n"
    "t = snap.groupBy('segment').agg(F.count('*').alias('customers'), F.sum('repurchased').alias('returned'), "
    "F.avg('repurchased').alias('rate')).orderBy(F.desc('rate')).toPandas(); t"),
  C("t.plot.barh(x='segment', y='rate', legend=False, title='60-day repurchase rate'); plt.gca().invert_yaxis(); plt.show()"),
  M("## Models\nTraining cutoffs: 2010-10-11, 2011-04-11, 2011-06-11. Validation: 2011-08-11 (model choice). "
    "Test: 2011-10-11. Every training window closes before the next stage starts. The baseline ranks by recency only."),
  C("result, preds, weights, all_preds = train_and_evaluate(sales)\nprint('Chosen on validation:', result['chosen'])\n"
    "print('Class distribution:'); display(pd.DataFrame(result['class_distribution']).T)\n"
    "print('Validation metrics:'); display(pd.DataFrame(result['validation']).T)\n"
    "print('Held-out test metrics:'); display(pd.DataFrame(result['test']).T)\n"
    "print('Selected-model confusion matrix:', result['test'][result['chosen']]['confusion_matrix'])\n"
    "display(weights); display(all_preds.head())"),
  C("spark.stop()")]}
for name, cells in BOOKS.items():
    nb = nbf.v4.new_notebook(cells=cells)
    NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    nbf.write(nb, HERE / f"{name}.ipynb")
    print("executed", name, flush=True)
