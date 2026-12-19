"""Spark MLlib repurchase models with time-based train / validation / test cutoffs."""
import pandas as pd
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier
from pyspark.ml.feature import VectorAssembler, StandardScaler
from pyspark.ml.functions import vector_to_array
from pyspark.sql import functions as F
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)
from .config import FEATURES, TRAIN_CUTOFFS, VALID_CUTOFF, TEST_CUTOFF, window_end
from .rfm import labelled


def _data(sales, cutoff):
    df = labelled(sales, cutoff, window_end(cutoff))
    for c in FEATURES:
        if c != "recency":
            df = df.withColumn(c, F.log1p(c))
    return df


def _pipeline(kind):
    stages = [VectorAssembler(inputCols=FEATURES, outputCol="raw"),
              StandardScaler(inputCol="raw", outputCol="features", withMean=True)]
    if kind == "logistic_regression":
        stages.append(LogisticRegression(labelCol="repurchased", regParam=0.01, maxIter=100))
    else:
        stages.append(RandomForestClassifier(labelCol="repurchased", numTrees=100, maxDepth=6, seed=42))
    return Pipeline(stages=stages)


def _ranking_metrics(p):
    if p.empty or p.repurchased.nunique() != 2:
        raise ValueError("Model evaluation requires a non-empty dataset containing both target classes.")
    labels = p.repurchased.astype(int)
    scores = p.score.astype(float)
    top = p.assign(score=scores).sort_values(
        ["score", "customer_id"], ascending=[False, True]).head(int(len(p) * 0.2))
    return {"roc_auc": roc_auc_score(labels, scores),
            "pr_auc": average_precision_score(labels, scores),
            "precision_top20": top.repurchased.mean(),
            "recall_top20": top.repurchased.sum() / labels.sum()}


def _metrics(p):
    labels = p.repurchased.astype(int)
    scores = p.score.astype(float)
    predicted = (scores >= 0.5).astype(int)
    out = _ranking_metrics(p)
    out.update({
        "accuracy": accuracy_score(labels, predicted),
        "precision": precision_score(labels, predicted, zero_division=0),
        "recall": recall_score(labels, predicted, zero_division=0),
        "f1": f1_score(labels, predicted, zero_division=0),
        "confusion_matrix": confusion_matrix(labels, predicted, labels=[0, 1]).tolist(),
    })
    if scores.between(0, 1).all():
        out["brier"] = brier_score_loss(labels, scores)
    return {k: [[int(x) for x in row] for row in v] if k == "confusion_matrix"
            else round(float(v), 4) for k, v in out.items()}


def _class_distribution(df):
    counts = {int(row["repurchased"]): int(row["count"]) for row in
              df.groupBy("repurchased").count().collect()}
    total = sum(counts.values())
    return {"negative": counts.get(0, 0), "positive": counts.get(1, 0),
            "positive_rate": round(counts.get(1, 0) / total, 4)}


def _score(model, df):
    return (model.transform(df).select("customer_id", "repurchased",
            vector_to_array("probability")[1].alias("score")).toPandas())


def _baseline(df):
    return df.select("customer_id", "repurchased", (-F.col("recency")).alias("score")).toPandas()


def train_and_evaluate(sales):
    train = [_data(sales, c) for c in TRAIN_CUTOFFS]
    fit = train[0].unionByName(train[1]).unionByName(train[2]).cache()
    valid, test = _data(sales, VALID_CUTOFF).cache(), _data(sales, TEST_CUTOFF).cache()
    kinds = ["logistic_regression", "random_forest"]
    val = {k: _metrics(_score(_pipeline(k).fit(fit), valid)) for k in kinds}
    val["recency_baseline"] = _ranking_metrics(_baseline(valid))
    chosen = max(kinds, key=lambda k: val[k]["roc_auc"])  # selected on validation only
    final = fit.unionByName(valid)
    models = {k: _pipeline(k).fit(final) for k in kinds}
    preds = {k: _score(m, test) for k, m in models.items()}
    tst = {k: _metrics(p) for k, p in preds.items()}
    tst["recency_baseline"] = _ranking_metrics(_baseline(test))
    all_predictions = pd.concat(
        [preds[k].assign(model=k) for k in kinds], ignore_index=True)
    last = models[chosen].stages[-1]
    weights = last.coefficients if chosen == "logistic_regression" else last.featureImportances
    importance = pd.DataFrame({"feature": FEATURES, "weight": [float(x) for x in weights.toArray()]})
    result = {"chosen": chosen, "validation": val, "test": tst,
              "train_rows": fit.count(), "valid_rows": valid.count(), "test_rows": test.count(),
              "decision_threshold": 0.5,
              "class_distribution": {
                  "train": _class_distribution(fit),
                  "validation": _class_distribution(valid),
                  "test": _class_distribution(test),
              }}
    return result, preds[chosen], importance, all_predictions
