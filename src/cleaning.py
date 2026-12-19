from pyspark.sql import functions as F


def merge_sheets(s1, s2):
    """The two sheets overlap (1-9 Dec 2010). Drop sheet 1's copy after proving it is identical."""
    start2 = s2.agg(F.date_format(F.min("invoice_ts"), "yyyy-MM-dd HH:mm:ss")).first()[0]
    end1 = s1.agg(F.date_format(F.max("invoice_ts"), "yyyy-MM-dd HH:mm:ss")).first()[0]
    start_bound = F.to_timestamp(F.lit(start2), "yyyy-MM-dd HH:mm:ss")
    end_bound = F.to_timestamp(F.lit(end1), "yyyy-MM-dd HH:mm:ss")
    old = s1.filter(F.col("invoice_ts") >= start_bound)
    new = s2.filter(F.col("invoice_ts") <= end_bound)
    stats = {"overlap_start": start2, "overlap_end": end1, "overlap_rows_removed": old.count(),
             "overlap_only_in_sheet1": old.exceptAll(new).count(),
             "overlap_only_in_sheet2": new.exceptAll(old).count()}
    if stats["overlap_only_in_sheet1"]:
        raise ValueError(f"Overlap rows would be lost: {stats}")
    return s1.filter(F.col("invoice_ts") < start_bound).unionByName(s2), stats


def classify(df):
    """Assign each line one disposition; rules apply in order."""
    code = F.upper(F.trim("stock_code"))
    return df.withColumn("disposition",
        F.when(F.col("invoice").startswith("C") | (F.col("quantity") < 0), "cancellation_or_return")
         .when((F.col("quantity") == 0) | (F.col("price") <= 0), "zero_or_nonpositive")
         .when(F.col("invoice").startswith("A"), "accounting_adjustment")
         .when(~code.rlike(r"^[0-9]{5}"), "non_merchandise")
         .otherwise("sale")
    ).withColumn("amount", F.round(F.col("quantity") * F.col("price"), 4)
    ).withColumn("date", F.to_date("invoice_ts"))
