from pyspark.sql import functions as F, Window


def features(sales, cutoff):
    """Customer features from purchases strictly BEFORE cutoff (no future information)."""
    c = F.lit(cutoff)
    h = sales.filter(F.col("customer_id").isNotNull() & (F.col("date") < c))
    return h.groupBy("customer_id").agg(
        F.datediff(c, F.max("date")).alias("recency"),
        F.countDistinct("invoice").alias("frequency"),
        F.round(F.sum("amount"), 2).alias("monetary"),
        F.datediff(c, F.min("date")).alias("tenure"),
        F.countDistinct("stock_code").alias("products"),
        F.countDistinct(F.when(F.datediff(c, F.col("date")) <= 90, F.col("invoice"))).alias("orders_90d"),
    ).withColumn("avg_order_value", F.round(F.col("monetary") / F.col("frequency"), 2))


def segment(feats):
    """Quintile scores (ties share a score) followed by ordered business rules."""
    def score(col, ascending=True):
        order = F.col(col).asc() if ascending else F.col(col).desc()
        return F.ceil(F.cume_dist().over(Window.orderBy(order)) * 5).cast("int")
    s = (feats.withColumn("r", score("recency", False)).withColumn("f", score("frequency"))
         .withColumn("m", score("monetary")))
    fm = (F.col("f") + F.col("m")) / 2
    return s.withColumn("segment",
        F.when((F.col("r") >= 4) & (fm >= 4), "Champions")
         .when((F.col("r") >= 3) & (fm >= 3), "Loyal")
         .when(F.col("r") >= 4, "Recent / developing")
         .when((F.col("r") <= 2) & (fm >= 3), "At risk")
         .when(F.col("r") <= 2, "Hibernating")
         .otherwise("Needs attention"))


def labelled(sales, cutoff, end):
    buyers = sales.filter((F.col("date") >= F.lit(cutoff)) & (F.col("date") <= F.lit(end))
                          & F.col("customer_id").isNotNull()).select("customer_id").distinct()
    return (features(sales, cutoff).join(buyers.withColumn("repurchased", F.lit(1)), "customer_id", "left")
            .fillna({"repurchased": 0}))
