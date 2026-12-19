"""Run: python -m src.pipeline"""
import json
from datetime import timedelta
from pyspark.sql import functions as F
from .config import OUT, TEST_CUTOFF, window_end
from .ingest import ingest
from .spark_utils import SCHEMA, get_spark, read_sheet, save
from .cleaning import merge_sheets, classify
from .rfm import features, segment, labelled
from .model import train_and_evaluate

REGIONS = {"United Kingdom": "United Kingdom", "EIRE": "Europe", "Netherlands": "Europe", "Germany": "Europe",
           "France": "Europe", "Spain": "Europe", "Belgium": "Europe", "Switzerland": "Europe",
           "Portugal": "Europe", "Sweden": "Europe", "Italy": "Europe", "Norway": "Europe", "Denmark": "Europe",
           "Finland": "Europe", "Austria": "Europe", "Poland": "Europe", "Greece": "Europe", "Iceland": "Europe",
           "Malta": "Europe", "Lithuania": "Europe", "Cyprus": "Europe", "Channel Islands": "Europe",
           "Czech Republic": "Europe", "European Community": "Europe", "USA": "Americas", "Canada": "Americas",
           "Brazil": "Americas", "Bermuda": "Americas", "West Indies": "Americas", "Australia": "Asia-Pacific",
           "Japan": "Asia-Pacific", "Singapore": "Asia-Pacific", "Hong Kong": "Asia-Pacific",
           "Thailand": "Asia-Pacific", "Korea": "Asia-Pacific"}


def run():
    meta = ingest()
    spark = get_spark()
    s1, s2 = read_sheet(spark, 1), read_sheet(spark, 2)
    counts = [s1.count(), s2.count()]
    assert counts == list(meta["sheets"].values()), f"Row mismatch {counts} vs {meta['sheets']}"
    merged, overlap = merge_sheets(s1, s2)
    missing = {c: int(v) for c, v in merged.select(
        [F.sum(F.col(c).isNull().cast("int")).alias(c) for c in merged.columns]).first().asDict().items()}
    before = merged.count()
    dedup = merged.dropDuplicates().cache()
    clean = classify(dedup).cache()
    after = clean.count()
    disposition = {r["disposition"]: {"rows": r["n"], "amount": round(r["a"], 2)} for r in
                   clean.groupBy("disposition").agg(F.count("*").alias("n"), F.sum("amount").alias("a")).collect()}
    sales = clean.filter("disposition = 'sale'").cache()
    sales.createOrReplaceTempView("sales")

    # Join: broadcast a small country -> region reference table.
    region = spark.createDataFrame(list(REGIONS.items()), "country string, region string")
    daily = (sales.groupBy("date", "country").agg(F.round(F.sum("amount"), 2).alias("revenue"),
             F.countDistinct("invoice").alias("orders"), F.sum("quantity").alias("units"))
             .join(F.broadcast(region), "country", "left").fillna({"region": "Other / unspecified"}))
    daily = save(daily.orderBy("date", "country"), "daily_country")
    multi = sales.groupBy("invoice").agg(F.countDistinct("date", "country").alias("k")).filter("k > 1").count()

    save(sales.groupBy("date", "country", "stock_code").agg(F.first("description", True).alias("description"),
         F.round(F.sum("amount"), 2).alias("revenue"), F.sum("quantity").alias("units")), "daily_product")

    # Spark SQL
    monthly = save(spark.sql("""SELECT date_format(date,'yyyy-MM') AS month, ROUND(SUM(amount),2) AS revenue,
        COUNT(DISTINCT invoice) AS orders, COUNT(DISTINCT customer_id) AS customers
        FROM sales GROUP BY 1 ORDER BY 1"""), "monthly")
    countries = save(spark.sql("""SELECT country, ROUND(SUM(amount),2) AS revenue,
        COUNT(DISTINCT invoice) AS orders FROM sales GROUP BY country ORDER BY revenue DESC"""), "countries")
    hourly = save(spark.sql("""SELECT dayofweek(invoice_ts) AS weekday, hour(invoice_ts) AS hour,
        ROUND(SUM(amount),2) AS revenue FROM sales GROUP BY 1,2 ORDER BY 1,2"""), "hourly")
    products = save(sales.groupBy("stock_code").agg(F.first("description", True).alias("description"),
        F.round(F.sum("amount"), 2).alias("revenue"), F.sum("quantity").alias("units"))
        .orderBy(F.desc("revenue")).limit(20), "top_products")
    returns = save(clean.filter("disposition = 'cancellation_or_return'")
        .groupBy(F.date_format("date", "yyyy-MM").alias("month"))
        .agg(F.round(F.abs(F.sum("amount")), 2).alias("value"), F.countDistinct("invoice").alias("invoices"))
        .orderBy("month"), "returns_monthly")

    last = sales.agg(F.max("date"), F.min("date")).first()
    assert last[0] == window_end(TEST_CUTOFF), "Observation window must end on the last data date"
    full_end = last[0] + timedelta(days=1)
    customers = save(segment(features(sales, full_end)).orderBy("customer_id"), "customers")

    lab = labelled(sales, TEST_CUTOFF, window_end(TEST_CUTOFF))
    snap = segment(features(sales, TEST_CUTOFF)).join(lab.select("customer_id", "repurchased"), "customer_id")
    snapshot = save(snap.orderBy("customer_id"), "snapshot")

    merch_returns = -clean.filter((F.col("disposition") == "cancellation_or_return")
                                  & F.upper("stock_code").rlike("^[0-9]{5}")).agg(F.sum("amount")).first()[0]
    clean.filter("stock_code = '23843'").select("invoice", "quantity", "amount", "date").show()
    result, preds, importance, all_preds = train_and_evaluate(sales)
    save(preds, "test_predictions")
    save(all_preds, "test_predictions_all")
    save(importance, "feature_weights")

    ident = sales.filter("customer_id IS NOT NULL").agg(F.sum("amount")).first()[0]
    revenue = float(daily.revenue.sum())
    summary = {
        "dataset": {
            "name": "Online Retail II",
            "source": "UCI Machine Learning Repository",
            "citation": "Chen, D. (2012). Online Retail II. DOI 10.24432/C5CG6D.",
            "license": "CC BY 4.0",
            "url": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
        },
        "schema": [{"column": field.name, "spark_type": field.dataType.simpleString(),
                    "nullable": field.nullable} for field in SCHEMA.fields],
        "sheets": meta["sheets"], "sha256": meta["sha256"], "raw_rows": sum(counts), **overlap,
        "missing_after_merge": missing, "exact_duplicates_removed": before - after, "rows_after_dedup": after,
        "disposition": disposition, "first_date": str(last[1]), "last_date": str(last[0]),
        "revenue": round(revenue, 2), "orders": int(daily.orders.sum()), "units": int(daily.units.sum()),
        "customers": len(customers), "merchandise_return_value": round(merch_returns, 2), "identified_revenue_share": round(ident / revenue, 4),
        "multi_date_country_invoices": multi,
        "test_cutoff": str(TEST_CUTOFF), "window_end": str(window_end(TEST_CUTOFF)),
        "eligible": len(snapshot), "repurchasers": int(snapshot.repurchased.sum()),
        "repurchase_rate": round(float(snapshot.repurchased.mean()), 4), "model": result}
    assert after == sum(v["rows"] for v in disposition.values())
    assert multi == 0, "Order counts would not be additive"
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    spark.stop()
    return summary


if __name__ == "__main__":
    run()
